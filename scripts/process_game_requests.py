#!/usr/bin/env python3
"""
게임 추가 요청 폴링 스크립트

Spring Boot API에서 PENDING 상태의 게임 추가 요청을 읽어
game-selector Claude 에이전트를 실행하고 결과를 업데이트한다.

실행:
    python scripts/process_game_requests.py            # 한 번만 실행
    python scripts/process_game_requests.py --watch    # 30초 간격 반복 실행

━━━ 왜 Claude CLI를 다시 호출하는가 ━━━

게임 등록은 단순 스크립트로 처리할 수 없다.
각 게임마다 패치노트 사이트의 HTML 구조 / API 방식 / 인증 방식이 전부 다르기 때문에
크롤러 코드(scripts/crawlers/새게임.py)를 매번 새로 분석·작성해야 한다.

  이 스크립트(process_game_requests.py)  →  큐 관리자: 어떤 게임을 등록할지 추적
  game-selector 에이전트                →  실행자: 사이트 분석 + 크롤러 코드 생성 + DB INSERT

game-selector 에이전트가 수행하는 작업:
  1. 공식 사이트 접속 → 패치노트 페이지 구조 파악
  2. robots.txt 확인
  3. 크롤러 코드 작성 (scripts/crawlers/새게임.py)  ← AI 없이 불가
  4. config.py / crawl.py / registry.py 수정        ← AI 없이 불가
  5. DB INSERT (games 테이블)
  6. 로고 이미지 다운로드

3~4번은 사이트마다 다른 코드를 생성해야 하므로 반드시 Claude AI가 필요하다.
직접 실행 가능한 스크립트로 대체하지 말 것.
"""

import argparse
import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
from datetime import date, timedelta
from pathlib import Path

API_BASE = os.environ.get("API_BASE", "https://patch-crawling.onrender.com/api/game-requests")
POLL_INTERVAL = 30  # seconds

_SCRIPT_DIR = Path(__file__).parent


def _find_claude() -> str:
    """claude CLI 절대 경로를 반환한다. 못 찾으면 FileNotFoundError."""
    # 1. 환경변수로 오버라이드
    env_path = os.environ.get("CLAUDE_BIN")
    if env_path and Path(env_path).is_file():
        return env_path

    # 2. 현재 PATH에서 탐색
    found = shutil.which("claude")
    if found:
        return found

    # 3. 일반 설치 위치 폴백
    candidates = [
        Path.home() / ".local/bin/claude",
        Path("/usr/local/bin/claude"),
    ]
    for c in candidates:
        if c.is_file():
            return str(c)

    raise FileNotFoundError(
        "claude CLI를 찾을 수 없음 — PATH에 claude가 있는지 확인하거나 "
        "CLAUDE_BIN 환경변수로 경로를 지정하세요"
    )


def api_get(path: str) -> list | dict:
    req = urllib.request.Request(f"{API_BASE}{path}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"API GET {path} 실패: HTTP {e.code} {e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"API GET {path} 연결 실패: {e.reason}") from e
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"API GET {path} 응답 파싱 실패: {e}") from e


def api_patch(path: str, body: dict) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        data=data,
        method="PATCH",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def api_patch_with_retry(path: str, body: dict, retries: int = 5, delay: float = 10.0) -> dict:
    """api_patch를 최대 retries번 재시도한다. 모두 실패하면 마지막 예외를 raise한다."""
    last_exc: Exception = RuntimeError("재시도 횟수 초과")
    for attempt in range(retries):
        try:
            return api_patch(path, body)
        except urllib.error.URLError as e:
            last_exc = e
            if attempt < retries - 1:
                print(f"  [retry] 상태 업데이트 재시도 ({attempt + 1}/{retries - 1}): {e}")
                time.sleep(delay)
    raise last_exc


def classify_fail_reason(output: str) -> str:
    """에이전트 출력에서 실패 사유를 분류한다."""
    lower = output.lower()
    if any(kw in lower for kw in ["login", "로그인", "sign in", "로그인 필요"]):
        return "LOGIN_REQUIRED"
    if any(kw in lower for kw in ["robots.txt", "robots blocked", "크롤링 차단"]):
        return "ROBOTS_BLOCKED"
    if any(kw in lower for kw in ["patch note", "패치노트", "no patch", "패치 페이지", "찾을 수 없"]):
        return "NO_PATCH_PAGE"
    return "UNKNOWN"


_EARLY_EXIT_PATTERNS = [
    "존재하지 않는 게임",
    "찾을 수 없습니다",
    "게임이 아닌 것 같습니다",
    "실제 게임을 찾을 수 없",
    "등록 불가: 존재하지 않는 게임명",
]


def _is_early_exit(line: str) -> bool:
    """에이전트가 게임 없음을 확인하고 종료해야 하는 출력인지 판별한다."""
    return any(pat in line for pat in _EARLY_EXIT_PATTERNS)


def run_agent(game_name: str, site_url: str, memo: str | None) -> tuple[bool, str]:
    """
    game-selector 에이전트를 실행한다.
    stdout을 실시간으로 출력하면서 동시에 캡처한다.
    반환: (성공 여부, 에이전트 출력)

    NOTE: 게임 등록은 사이트마다 크롤러 코드를 새로 작성해야 하므로
          반드시 Claude AI(game-selector 에이전트)를 통해 처리해야 한다.
          단순 Python 스크립트 호출로 대체하지 말 것 — 모듈 파일 상단 docstring 참고.
    """
    prompt_parts = [f"{game_name} 패치노트 추가해줘"]
    if site_url:
        prompt_parts.append(f"공식 사이트: {site_url}")
    if memo:
        prompt_parts.append(f"참고: {memo}")
    prompt_parts.append(
        "중요: 크롤러 코드 작성(scripts/crawlers/), config.py GAMES 등록, "
        "registry.py 추가, DB INSERT, 로고 저장까지 모두 직접 완료해줘. "
        "'수동 작업이 필요합니다'라고 안내하지 말고 네가 직접 끝까지 해줘."
    )
    prompt = ". ".join(prompt_parts)

    print(f"  [agent] 실행: {prompt[:80]}...")
    print(f"  {'─' * 50}")

    collected: list[str] = []
    try:
        claude_bin = _find_claude()
        print(f"  [agent] claude: {claude_bin}")

        # PTY(pseudo-terminal)를 사용해 Claude CLI가 터미널 환경으로 인식하도록 함.
        # subprocess.PIPE만 쓰면 Claude가 출력을 버퍼링하거나 아예 출력하지 않음.
        master_fd, slave_fd = pty.openpty()
        proc = subprocess.Popen(
            [claude_bin, "--agent", "game-selector", "--dangerously-skip-permissions", "-p", prompt],
            stdout=slave_fd,
            stderr=slave_fd,
            stdin=subprocess.DEVNULL,
            close_fds=True,
        )
        os.close(slave_fd)

        timeout_seconds = int(os.environ.get("AGENT_TIMEOUT_SECONDS", "300"))
        deadline = time.monotonic() + timeout_seconds
        buf = ""
        try:
            while True:
                if time.monotonic() > deadline:
                    proc.kill()
                    collected.append("[timeout]")
                    print(f"  [agent] 시간 초과 ({timeout_seconds}초) — 프로세스 종료")
                    break
                try:
                    r, _, _ = select.select([master_fd], [], [], 1.0)
                except (ValueError, OSError):
                    break
                if r:
                    try:
                        chunk = os.read(master_fd, 4096).decode("utf-8", errors="replace")
                    except OSError:
                        break
                    buf += chunk
                    while "\n" in buf:
                        line, buf = buf.split("\n", 1)
                        line = line.rstrip("\r")
                        collected.append(line)
                        print(f"  │ {line}")
                        if _is_early_exit(line):
                            proc.kill()
                            collected.append("[early-exit] 게임 없음 감지 — 조기 종료")
                            print(f"  [agent] 게임 없음 감지 — 즉시 종료")
                            break
                    else:
                        if proc.poll() is not None:
                            break
                        continue
                    break
                elif proc.poll() is not None:
                    break
        finally:
            try:
                os.close(master_fd)
            except OSError:
                pass

        proc.wait()
        print(f"  {'─' * 50}")
        output = "\n".join(collected)
        success = proc.returncode == 0
        return success, output

    except FileNotFoundError as e:
        return False, f"claude CLI를 찾을 수 없음 — {e}"


def _load_games() -> dict:
    """core/config.py를 모듈 캐시 없이 직접 로드하여 GAMES를 반환한다.

    에이전트 실행 직후 파일이 변경되었을 수 있으므로 importlib으로 캐시를 우회한다.
    """
    import importlib.util
    config_path = _SCRIPT_DIR / "core" / "config.py"
    spec = importlib.util.spec_from_file_location("core.config_fresh", config_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.GAMES


def find_slug_by_name(game_name: str) -> str | None:
    """game_name으로 GAMES에서 slug를 역탐색한다."""
    try:
        for slug, meta in _load_games().items():
            if meta.get("name") == game_name:
                return slug
    except Exception:
        pass
    return None


def check_registration(game_name: str) -> tuple[bool, str]:
    """에이전트 실행 후 실제 등록 여부를 크롤러 파일로 검증한다.

    성공 기준:
      1. config.py GAMES에 해당 game_name의 slug가 존재한다.
      2. GAMES[slug]['crawler']에 대응하는 .py 파일이 scripts/crawlers/ 에 존재한다.
         (steam.py / blizzard.py / riot.py 같은 공용 크롤러도 여기에 포함되므로
          신규 게임이든 공용 크롤러 게임이든 동일하게 체크 가능)

    반환: (성공 여부, 사유 메시지)
    """
    try:
        games = _load_games()
    except Exception as e:
        return False, f"config.py 로드 실패: {e}"

    slug = next((s for s, m in games.items() if m.get("name") == game_name), None)
    if not slug:
        return False, f"config.py GAMES에 '{game_name}' 미등록"

    crawler = games[slug].get("crawler", "")
    if not crawler:
        return False, f"GAMES['{slug}']에 crawler 필드 없음"

    crawler_file = _SCRIPT_DIR / "crawlers" / f"{crawler}.py"
    if not crawler_file.exists():
        return False, f"크롤러 파일 없음: scripts/crawlers/{crawler}.py"

    return True, f"slug={slug}, crawler={crawler}.py"


def run_initial_crawl(game_name: str) -> None:
    """
    에이전트 성공 후 초기 데이터를 수집한다.
    3개월치부터 시작해 데이터가 없으면 1개월씩 최대 6개월까지 확장한다.
    """
    slug = find_slug_by_name(game_name)
    if not slug:
        print(f"  [crawl] GAMES에서 '{game_name}' 슬러그를 찾을 수 없음 — 초기 수집 건너뜀")
        return

    crawl_script = _SCRIPT_DIR / "crawl.py"
    today = date.today()

    for months in range(3, 7):  # 3, 4, 5, 6
        since = (today - timedelta(days=months * 30)).isoformat()
        print(f"  [crawl] {slug} 초기 수집: {since} 이후 ({months}개월)")

        result = subprocess.run(
            [sys.executable, str(crawl_script), slug, "--since", since],
            capture_output=True,
            text=True,
        )
        output = result.stdout + result.stderr
        for line in output.splitlines():
            print(f"    {line}")

        # "+N개" 패턴으로 수집 건수 파악
        match = re.search(r"\+(\d+)개", output)
        count = int(match.group(1)) if match else 0

        if count > 0:
            print(f"  [crawl] {slug} 초기 수집 완료 — {months}개월치에서 {count}개 확보")
            return

        if months < 6:
            print(f"  [crawl] 수집 결과 없음 — {months + 1}개월로 확장")

    print(f"  [crawl] {slug} 6개월치까지 확인했지만 데이터 없음")


_STEPS = [
    "상태 변경: PENDING → PROCESSING",
    "game-selector 에이전트 실행 (사이트 분석 + 크롤러 생성 + DB INSERT + 로고)",
    "결과 상태 업데이트: DONE / FAILED",
    "초기 데이터 수집 (3~6개월)",
]


def _elapsed(start: float) -> str:
    secs = int(time.monotonic() - start)
    return f"{secs // 60}분 {secs % 60}초" if secs >= 60 else f"{secs}초"


def _step_start(num: int, total: int, label: str) -> float:
    print(f"  [{num}/{total}] {label}")
    return time.monotonic()


def _step_done(num: int, total: int, label: str, start: float, note: str = "") -> None:
    suffix = f" — {note}" if note else ""
    print(f"  [{num}/{total}] ✓ {label} ({_elapsed(start)}){suffix}")


def process_pending() -> int:
    """PENDING 요청을 처리하고 처리한 건수를 반환한다."""
    try:
        pending = api_get("/pending")
    except urllib.error.URLError as e:
        print(f"[error] API 연결 실패: {e} — Spring Boot 서버가 실행 중인지 확인하세요")
        return 0

    if not pending:
        print("[poll] 처리할 요청 없음")
        return 0

    print(f"[poll] {len(pending)}개 요청 처리 시작")
    total = len(_STEPS)

    processed = 0
    for req in pending:
        req_id = req["id"]
        game_name = req["gameName"]
        site_url = req["siteUrl"] or ""
        memo = req.get("memo") or ""

        print(f"\n[#{req_id}] {game_name} ({site_url})")
        print(f"  진행 순서:")
        for i, label in enumerate(_STEPS, 1):
            print(f"    {i}/{total}. {label}")
        print()

        # ── Step 1: PROCESSING 상태 변경 ──────────────────────────────────
        t = _step_start(1, total, _STEPS[0])
        try:
            api_patch(f"/{req_id}/status", {"status": "PROCESSING"})
        except urllib.error.URLError as e:
            print(f"  [error] 상태 업데이트 실패: {e}")
            continue
        _step_done(1, total, _STEPS[0], t)

        # ── Step 2: 에이전트 실행 ─────────────────────────────────────────
        t = _step_start(2, total, _STEPS[1])
        _, output = run_agent(game_name, site_url, memo)
        # CLI exit code 대신 크롤러 파일/config 등록 여부로 실제 성공 판단
        success, reg_note = check_registration(game_name)
        agent_note = f"성공 ({reg_note})" if success else f"실패 ({reg_note})"
        _step_done(2, total, _STEPS[1], t, agent_note)

        # ── Step 3: 결과 상태 업데이트 ────────────────────────────────────
        t = _step_start(3, total, _STEPS[2])
        try:
            if success:
                api_patch_with_retry(f"/{req_id}/status", {"status": "DONE"})
                _step_done(3, total, _STEPS[2], t, "DONE")
            else:
                fail_reason = classify_fail_reason(output)
                api_patch_with_retry(f"/{req_id}/status", {
                    "status": "FAILED",
                    "failReason": fail_reason,
                    "errorMsg": output[-2000:],
                })
                _step_done(3, total, _STEPS[2], t, f"FAILED ({fail_reason})")
                print(f"  [#{req_id}] 실패 — {fail_reason}")
                processed += 1
                continue
        except urllib.error.URLError as e:
            print(f"  [error] 결과 업데이트 최종 실패 (3회 재시도 후): {e}")
            print(f"  [error] #{req_id} PROCESSING 상태로 남음 — 서버 재시작 시 자동 복구됨")
            processed += 1
            continue

        # ── Step 4: 초기 데이터 수집 ──────────────────────────────────────
        t = _step_start(4, total, _STEPS[3])
        run_initial_crawl(game_name)
        _step_done(4, total, _STEPS[3], t)

        print(f"  [#{req_id}] 전체 완료")
        processed += 1

    return processed


def main():
    parser = argparse.ArgumentParser(description="게임 추가 요청 폴링 스크립트")
    parser.add_argument("--watch", action="store_true", help=f"{POLL_INTERVAL}초 간격으로 반복 실행")
    args = parser.parse_args()

    if args.watch:
        print(f"[watch] {POLL_INTERVAL}초 간격으로 폴링 시작 (Ctrl+C로 종료)")
        while True:
            process_pending()
            time.sleep(POLL_INTERVAL)
    else:
        count = process_pending()
        print(f"\n[done] {count}개 처리 완료")


if __name__ == "__main__":
    main()
