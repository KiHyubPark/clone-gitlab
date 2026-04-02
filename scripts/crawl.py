#!/usr/bin/env python3
"""
패치노트 크롤러 CLI

사용법:
  python scripts/crawl.py                         # 전체 게임
  python scripts/crawl.py lol tft                # 특정 게임
  python scripts/crawl.py --since 2025-01-01     # 날짜 이후만
  python scripts/crawl.py --data-dir /path/data  # 저장 경로 지정

환경 변수:
  PATCH_DATA_DIR  데이터 저장 경로 (--data-dir보다 우선순위 낮음)
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import DATA_DIR as DEFAULT_DATA_DIR, GAMES
from crawlers import blizzard, overwatch, riot, steam


def _norm(url: str) -> str:
    """trailing slash 제거로 URL 정규화."""
    return url.rstrip("/")


def load(game_slug: str, data_dir: Path) -> tuple[list[dict], set[str], set[str]]:
    path = data_dir / f"{game_slug}.json"
    if not path.exists():
        return [], set(), set()
    entries = json.loads(path.read_text(encoding="utf-8"))
    return entries, {_norm(e["source"]) for e in entries}, {e["slug"] for e in entries}


def save(game_slug: str, entries: list[dict], data_dir: Path):
    path = data_dir / f"{game_slug}.json"
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def _ensure_unique_slug(entry: dict, existing_slugs: set[str]) -> dict:
    """slug가 기존 항목과 충돌하면 -2, -3, ... 접미사를 붙여 유일하게 만든다."""
    slug = entry["slug"]
    if slug not in existing_slugs:
        return entry
    n = 2
    while f"{slug}-{n}" in existing_slugs:
        n += 1
    return {**entry, "slug": f"{slug}-{n}"}


def crawl(game_slug: str, since: str | None, data_dir: Path) -> int:
    config = GAMES[game_slug]
    existing, existing_sources, existing_slugs = load(game_slug, data_dir)

    # 기존 데이터의 최신 날짜 자동 감지 (--since 미지정 시 스마트 크롤링에 사용)
    latest_date = max((e["published_at"] for e in existing), default=None)
    crawl_since = since or latest_date

    crawler = config["crawler"]
    if crawler == "steam":
        fetched = steam.fetch(config["appid"], known_slugs={e["slug"] for e in existing})
    elif crawler == "blizzard":
        fetched = blizzard.fetch()
    elif crawler == "riot":
        fetched = riot.fetch(config["game"])
    elif crawler == "overwatch":
        fetched = overwatch.fetch(since=crawl_since)
    else:
        raise ValueError(f"알 수 없는 크롤러: {crawler}")

    # source URL 기준 중복 제거 — 같은 날짜라도 URL이 다르면 신규 항목으로 처리
    new_entries = []
    seen_sources = set(existing_sources)
    seen_slugs = set(existing_slugs)
    for e in fetched:
        if _norm(e["source"]) in seen_sources:
            continue
        if since and e.get("published_at", "") < since:
            continue
        e = _ensure_unique_slug(e, seen_slugs)
        new_entries.append(e)
        seen_sources.add(_norm(e["source"]))
        seen_slugs.add(e["slug"])

    if not new_entries:
        print(f"  [{game_slug}] 신규 항목 없음")
        return 0

    merged = sorted(existing + new_entries, key=lambda e: e.get("published_at", ""))
    save(game_slug, merged, data_dir)
    print(f"  [{game_slug}] +{len(new_entries)}개 → 총 {len(merged)}개")
    return len(new_entries)


def main():
    parser = argparse.ArgumentParser(description="패치노트 크롤러")
    parser.add_argument("games", nargs="*", help="게임 슬러그 (없으면 전체 실행)")
    parser.add_argument("--since", metavar="YYYY-MM-DD", help="이 날짜 이후 항목만 수집")
    parser.add_argument(
        "--data-dir",
        metavar="PATH",
        default=os.environ.get("PATCH_DATA_DIR", str(DEFAULT_DATA_DIR)),
        help="데이터 저장 경로 (기본값: PATCH_DATA_DIR 환경변수 또는 ../patch/data)",
    )
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    if not data_dir.exists():
        print(f"데이터 경로를 찾을 수 없습니다: {data_dir}")
        sys.exit(1)

    targets = args.games or list(GAMES.keys())
    invalid = [g for g in targets if g not in GAMES]
    if invalid:
        print(f"알 수 없는 게임: {', '.join(invalid)}")
        print(f"사용 가능: {', '.join(GAMES.keys())}")
        sys.exit(1)

    total = 0
    for game in targets:
        try:
            total += crawl(game, since=args.since, data_dir=data_dir)
        except Exception as e:
            print(f"  [{game}] 오류: {e}")

    print(f"\n완료: 총 {total}개 신규 항목")


if __name__ == "__main__":
    main()
