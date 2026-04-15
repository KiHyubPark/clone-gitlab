#!/usr/bin/env /Users/parker/workspace/clone/patch_crawling/.venv/bin/python
"""
누락 패치노트 URL 제출 처리 스크립트

프론트엔드에서 제출된 url_reports를 일괄 처리한다.
게임 slug별로 제출된 URL을 분석하여 DB + JSON 모두에 추가한다.

실행:
    python scripts/process_url_reports.py            # 한 번 실행

처리 흐름:
    GET /api/url-reports/pending
        └─ game_slug별 그룹핑
            └─ 각 그룹:
                ├─ DB에서 기존 source URL 목록 로드 (중복 체크)
                ├─ 제출된 URL 중 미등록된 것만 필터링
                ├─ 각 URL에서 메타데이터(제목, 날짜) 파싱 시도
                ├─ DB upsert_batch → export_json (JSON 동기화)
                └─ PATCH /api/url-reports/{id}/processed
"""

import json
import re
import sys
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

API_BASE = "http://localhost:8080/api/url-reports"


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

    session = get_session()
    try:
        total = 0
        for slug, reports in groups.items():
            print(f"\n[{slug}] {len(reports)}개 URL 처리")
            total += process_group(session, slug, reports)
    finally:
        session.close()

    print(f"\n[url-reports] 완료 — 총 {total}개 처리")


if __name__ == "__main__":
    main()
