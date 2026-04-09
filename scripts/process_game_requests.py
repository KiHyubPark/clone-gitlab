#!/usr/bin/env python3
"""
게임 추가 요청 폴링 스크립트

Spring Boot API에서 PENDING 상태의 게임 추가 요청을 읽어
game-selector Claude 에이전트를 실행하고 결과를 업데이트한다.

실행:
    python scripts/process_game_requests.py            # 한 번만 실행
    python scripts/process_game_requests.py --watch    # 30초 간격 반복 실행
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.request
import urllib.error

API_BASE = "http://localhost:8080/api/game-requests"
POLL_INTERVAL = 30  # seconds


def api_get(path: str) -> list | dict:
    req = urllib.request.Request(f"{API_BASE}{path}")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def api_patch(path: str, body: dict) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        data=data,
        method="PATCH",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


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


def run_agent(game_name: str, site_url: str, memo: str | None) -> tuple[bool, str]:
    """
    game-selector 에이전트를 실행한다.
    반환: (성공 여부, 에이전트 출력)
    """
    prompt_parts = [f"{game_name} 패치노트 추가해줘"]
    if site_url:
        prompt_parts.append(f"공식 사이트: {site_url}")
    if memo:
        prompt_parts.append(f"참고: {memo}")
    prompt = ". ".join(prompt_parts)

    print(f"  [agent] 실행: {prompt[:80]}...")
    try:
        result = subprocess.run(
            ["claude", "--agent", "game-selector", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=300,  # 5분
        )
        output = result.stdout + result.stderr
        success = result.returncode == 0
        return success, output
    except subprocess.TimeoutExpired:
        return False, "에이전트 실행 시간 초과 (5분)"
    except FileNotFoundError:
        return False, "claude CLI를 찾을 수 없음 — PATH를 확인하세요"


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

    processed = 0
    for req in pending:
        req_id = req["id"]
        game_name = req["gameName"]
        site_url = req["siteUrl"] or ""
        memo = req.get("memo") or ""

        print(f"\n[#{req_id}] {game_name} ({site_url})")

        # PROCESSING으로 변경
        try:
            api_patch(f"/{req_id}/status", {"status": "PROCESSING"})
        except urllib.error.URLError as e:
            print(f"  [error] 상태 업데이트 실패: {e}")
            continue

        # 에이전트 실행
        success, output = run_agent(game_name, site_url, memo)

        # 결과 업데이트
        try:
            if success:
                api_patch(f"/{req_id}/status", {"status": "DONE"})
                print(f"  [#{req_id}] 완료")
            else:
                fail_reason = classify_fail_reason(output)
                api_patch(f"/{req_id}/status", {
                    "status": "FAILED",
                    "failReason": fail_reason,
                    "errorMsg": output[-2000:],  # 최대 2000자
                })
                print(f"  [#{req_id}] 실패 — {fail_reason}")
        except urllib.error.URLError as e:
            print(f"  [error] 결과 업데이트 실패: {e}")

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
