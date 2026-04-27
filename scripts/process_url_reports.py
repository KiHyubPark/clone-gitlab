#!/usr/bin/env /Users/parker/workspace/clone/patch_crawling/.venv/bin/python
"""
누락 패치노트 URL 제출 처리 스크립트

프론트엔드에서 제출된 url_reports를 일괄 처리한다.
게임 slug별로 제출된 URL을 분석하여 DB + JSON 모두에 추가하고,
crawl-miss-analyzer 에이전트로 크롤러 누락 원인을 분석·수정한다.

실행:
    python scripts/process_url_reports.py            # 한 번 실행

처리 흐름:
    GET /api/url-reports/pending
        └─ game_slug별 그룹핑
            └─ 각 그룹:
                ├─ [1단계] DB에서 기존 source URL 목록 로드 (중복 체크)
                ├─ 제출된 URL 중 미등록된 것만 필터링
                ├─ 각 URL에서 메타데이터(제목, 날짜) 파싱 시도
                ├─ DB upsert_batch → export_json (JSON 동기화)
                ├─ PATCH /api/url-reports/{id}/processed
                └─ [2단계] crawl-miss-analyzer 에이전트 — 원인 분석 + 크롤러 수정
"""

import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.config import DATA_DIR, GAMES
from core.db import get_session
from core import repository
from core.models import PatchNote

API_BASE = os.environ.get("API_BASE", "https://patch-crawling.onrender.com/api/url-reports")


# ─── Claude CLI 헬퍼 ───────────────────────────────────────────────────────

def _find_claude() -> str:
    """claude CLI 절대 경로를 반환한다. 못 찾으면 FileNotFoundError."""
    env_path = os.environ.get("CLAUDE_BIN")
    if env_path and Path(env_path).is_file():
        return env_path
    found = shutil.which("claude")
    if found:
        return found
    candidates = [Path.home() / ".local/bin/claude", Path("/usr/local/bin/claude")]
    for c in candidates:
        if c.is_file():
            return str(c)
    raise FileNotFoundError(
        "claude CLI를 찾을 수 없음 — PATH에 claude가 있는지 확인하거나 "
        "CLAUDE_BIN 환경변수로 경로를 지정하세요"
    )


def run_miss_analysis(slug: str, urls: list[str]) -> None:
    """crawl-miss-analyzer 에이전트로 누락 원인을 분석하고 크롤러를 수정한다."""
    url_list = "\n".join(f"- {u}" for u in urls)
    prompt = (
        f"{slug} 크롤러가 아래 URL들을 왜 못 잡았는지 분석하고, "
        f"수정 가능한 경우 크롤러를 직접 수정해줘:\n{url_list}"
    )

    print(f"\n[{slug}] 크롤러 누락 원인 분석 시작")
    print(f"  {'─' * 50}")

    try:
        claude_bin = _find_claude()
        master_fd, slave_fd = pty.openpty()
        proc = subprocess.Popen(
            [claude_bin, "--agent", "crawl-miss-analyzer", "--dangerously-skip-permissions", "-p", prompt],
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
                    print(f"  [agent] 시간 초과 ({timeout_seconds}초) — 분석 중단")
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
                        print(f"  │ {line.rstrip(chr(13))}")
                    if proc.poll() is not None:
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

    except FileNotFoundError as e:
        print(f"  [warn] claude CLI 없음 — 분석 건너뜀: {e}")


# ─── API 헬퍼 ──────────────────────────────────────────────────────────────

def api_get(path: str) -> list | dict:
    req = urllib.request.Request(f"{API_BASE}{path}")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"API GET {path} 실패: HTTP {e.code} {e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"API GET {path} 연결 실패: {e.reason}") from e


def api_patch(path: str) -> dict:
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        data=b"{}",
        method="PATCH",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


# ─── URL 메타데이터 파싱 ───────────────────────────────────────────────────

def _normalize_url(url: str) -> str:
    return url.rstrip("/")


def _fetch_page_meta(url: str) -> dict | None:
    """URL에서 <title>과 날짜를 추출한다. 실패 시 None 반환."""
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"    [fetch] 페이지 로드 실패: {e}")
        return None

    # 제목 추출
    title_match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
    title = title_match.group(1).strip() if title_match else None

    # 날짜 추출 (다양한 패턴)
    date_str = None
    date_patterns = [
        r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})',
        r'"date"\s*:\s*"(\d{4}-\d{2}-\d{2})',
        r'<time[^>]+datetime="(\d{4}-\d{2}-\d{2})',
        r'(\d{4}[-./]\d{2}[-./]\d{2})',
    ]
    for pattern in date_patterns:
        m = re.search(pattern, html)
        if m:
            raw = m.group(1).replace("/", "-").replace(".", "-")
            try:
                datetime.strptime(raw, "%Y-%m-%d")
                date_str = raw
                break
            except ValueError:
                continue

    if not title and not date_str:
        return None

    return {"title": title, "date": date_str}


def _url_to_slug(url: str, existing_slugs: set[str]) -> str:
    """URL 마지막 세그먼트를 slug로 변환한다. 충돌 시 -2, -3 부여."""
    segment = url.rstrip("/").rsplit("/", 1)[-1]
    segment = segment.split("?")[0].split("#")[0]
    slug = re.sub(r"[^a-zA-Z0-9-]", "-", segment).strip("-").lower()
    slug = re.sub(r"-{2,}", "-", slug) or "patch"

    base = slug
    counter = 2
    while slug in existing_slugs:
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def _parse_date(date_str: str) -> date:
    y, m, d = date_str.split("-")
    return date(int(y), int(m), int(d))


# ─── 핵심 처리 ─────────────────────────────────────────────────────────────

def process_group(session, slug: str, reports: list[dict]) -> int:
    """한 game_slug에 대한 URL 목록을 DB + JSON에 저장하고 처리한 report 수를 반환한다."""
    if slug not in GAMES:
        print(f"  [warn] '{slug}'은 GAMES에 없는 게임 slug — 스킵")
        for r in reports:
            try:
                api_patch(f"/{r['id']}/processed")
            except Exception:
                pass
        return len(reports)

    existing_sources = repository.get_existing_sources(session, slug)
    existing_slugs = repository.get_existing_slugs(session, slug)

    new_entities: list[PatchNote] = []
    processed_ids: list[int] = []

    for report in reports:
        url = _normalize_url(report["url"])
        report_id = report["id"]

        if url in existing_sources:
            print(f"    [skip] 이미 등록됨: {url}")
            processed_ids.append(report_id)
            continue

        print(f"    [analyze] {url}")
        meta = _fetch_page_meta(url)

        title = (meta or {}).get("title") or url.rsplit("/", 1)[-1]
        date_str = (meta or {}).get("date") or datetime.today().strftime("%Y-%m-%d")
        entry_slug = _url_to_slug(url, existing_slugs | {e.slug for e in new_entities})

        entity = PatchNote(
            game_slug=slug,
            title=title,
            published_at=_parse_date(date_str),
            source=url,
            slug=entry_slug,
        )
        print(f"    [add] {title!r} ({date_str})")
        new_entities.append(entity)
        existing_sources.add(url)
        processed_ids.append(report_id)

    if new_entities:
        inserted = repository.upsert_batch(session, slug, new_entities)
        repository.export_json(session, slug, DATA_DIR)
        total = len(repository.find_by_game(session, slug))
        print(f"  [save] {slug} — +{inserted}개 추가 (총 {total}개)")
    else:
        print(f"  [skip] {slug} — 새 항목 없음")

    for rid in processed_ids:
        try:
            api_patch(f"/{rid}/processed")
        except Exception as e:
            print(f"  [warn] #{rid} processed 마킹 실패: {e}")

    return len(processed_ids)


def main() -> None:
    print("[url-reports] pending 조회 중...")
    try:
        pending = api_get("/pending")
    except RuntimeError as e:
        print(f"[error] {e}")
        sys.exit(1)

    if not pending:
        print("[url-reports] 처리할 항목 없음")
        return

    print(f"[url-reports] {len(pending)}개 처리 시작")

    groups: dict[str, list[dict]] = defaultdict(list)
    for report in pending:
        groups[report["gameSlug"]].append(report)

    # ── 1단계: DB + JSON 저장 ──────────────────────────────────────────────
    session = get_session()
    try:
        total = 0
        for slug, reports in groups.items():
            print(f"\n[{slug}] {len(reports)}개 URL 처리")
            total += process_group(session, slug, reports)
    finally:
        session.close()

    print(f"\n[url-reports] 저장 완료 — 총 {total}개 처리")

    # ── 2단계: 크롤러 누락 원인 분석 + 수정 ──────────────────────────────
    print("\n[url-reports] 크롤러 누락 원인 분석 시작...")
    for slug, reports in groups.items():
        urls = [_normalize_url(r["url"]) for r in reports]
        run_miss_analysis(slug, urls)

    print("\n[url-reports] 완료")


if __name__ == "__main__":
    main()
