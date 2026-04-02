#!/usr/bin/env python3
"""
패치노트 크롤러 CLI

인자 없이 실행하면 인터랙티브 모드로 게임/기간을 선택합니다.

사용법:
  python scripts/crawl.py                         # 인터랙티브 모드
  python scripts/crawl.py lol tft                # 특정 게임 (비인터랙티브)
  python scripts/crawl.py --since 2025-01-01     # 날짜 이후만
  python scripts/crawl.py --data-dir /path/data  # 저장 경로 지정

환경 변수:
  PATCH_DATA_DIR  데이터 저장 경로 (--data-dir보다 우선순위 낮음)
"""
import argparse
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import DATA_DIR as DEFAULT_DATA_DIR, GAMES
from crawlers import blizzard, overwatch, riot, steam

# 게임 표시 이름
# 게임 표시 이름 (선택 화면 순서)
GAME_NAMES = {
    "lol":              "리그 오브 레전드",
    "tft":              "전략적 팀 전투 (TFT)",
    "valorant":         "발로란트",
    "overwatch":        "오버워치",
    "hearthstone":      "하스스톤",
    "elden-ring":       "엘든링",
    "slay-the-spire-2": "Slay the Spire 2",
}

# 기간 선택지
PERIODS = [
    ("오늘",    lambda: date.today().isoformat()),
    ("1주일",   lambda: (date.today() - timedelta(weeks=1)).isoformat()),
    ("1개월",   lambda: (date.today() - timedelta(days=30)).isoformat()),
    ("전체",    lambda: None),
]

DIVIDER = "─" * 42


def _select_games() -> list[str]:
    # GAME_NAMES 순서 기준으로 정렬, 미등록 게임은 뒤에 추가
    game_list = [s for s in GAME_NAMES if s in GAMES] + [s for s in GAMES if s not in GAME_NAMES]

    print(f"\n┌ 게임 선택 {'─' * 28}┐")
    print(f"│  {'번호':<4} {'게임':<30}│")
    print(f"│  {'─'*4} {'─'*30}│")
    print(f"│  {'0':<4} {'전체 선택':<30}│")
    for i, slug in enumerate(game_list, 1):
        name = GAME_NAMES.get(slug, slug)
        print(f"│  {str(i):<4} {name:<30}│")
    print(f"└{'─' * 40}┘")
    print("  복수 선택: 번호를 띄어쓰기로 구분 (예: 1 3 5)")

    while True:
        raw = input("\n  선택 > ").strip()
        if not raw:
            continue
        tokens = raw.split()

        # 0 = 전체
        if "0" in tokens:
            print(f"\n  → 전체 선택됨")
            return game_list

        selected = []
        valid = True
        for t in tokens:
            if not t.isdigit() or not (1 <= int(t) <= len(game_list)):
                print(f"  ✗ 올바르지 않은 번호: {t}  (1~{len(game_list)} 또는 0)")
                valid = False
                break
            slug = game_list[int(t) - 1]
            if slug not in selected:
                selected.append(slug)

        if valid and selected:
            names = ", ".join(GAME_NAMES.get(s, s) for s in selected)
            print(f"\n  → 선택됨: {names}")
            return selected


def _select_period() -> str | None:
    print(f"\n┌ 기간 선택 {'─' * 28}┐")
    for i, (label, _) in enumerate(PERIODS, 1):
        print(f"│  {str(i):<4} {label:<30}│")
    print(f"└{'─' * 40}┘")

    while True:
        raw = input("\n  선택 > ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(PERIODS):
            label, since_fn = PERIODS[int(raw) - 1]
            since = since_fn()
            if since:
                print(f"\n  → {label} ({since} 이후)")
            else:
                print(f"\n  → {label} (전체 기간)")
            return since
        print(f"  ✗ 1~{len(PERIODS)} 중 하나를 입력하세요")


def _confirm(targets: list[str], since: str | None) -> bool:
    period_label = next(
        label for label, fn in PERIODS if fn() == since
    ) if since else "전체"

    print(f"\n{'─' * 42}")
    print(f"  게임 : {', '.join(GAME_NAMES.get(s, s) for s in targets)}")
    print(f"  기간 : {period_label}" + (f"  ({since} 이후)" if since else ""))
    print(f"{'─' * 42}")

    ans = input("  실행하시겠습니까? [Y/n] > ").strip().lower()
    return ans in ("", "y", "yes")


# ── 크롤링 핵심 로직 ────────────────────────────────────────

def _norm(url: str) -> str:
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


# ── 진입점 ──────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="패치노트 크롤러 — 인자 없이 실행하면 인터랙티브 모드",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("games", nargs="*", help="게임 슬러그 (생략 시 인터랙티브)")
    parser.add_argument("--since", metavar="YYYY-MM-DD", help="이 날짜 이후 항목만 수집")
    parser.add_argument(
        "--data-dir",
        metavar="PATH",
        default=os.environ.get("PATCH_DATA_DIR", str(DEFAULT_DATA_DIR)),
        help="데이터 저장 경로",
    )
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    if not data_dir.exists():
        print(f"데이터 경로를 찾을 수 없습니다: {data_dir}")
        sys.exit(1)

    # ── 인터랙티브 모드 (인자 없이 실행) ──
    if not args.games and not args.since:
        print(f"\n{'═' * 42}")
        print(f"  패치노트 크롤러")
        print(f"{'═' * 42}")

        targets = _select_games()
        since   = _select_period()

        if not _confirm(targets, since):
            print("\n  취소됐습니다.")
            sys.exit(0)

        print()

    # ── 비인터랙티브 모드 ──
    else:
        targets = args.games or list(GAMES.keys())
        since   = args.since
        invalid = [g for g in targets if g not in GAMES]
        if invalid:
            print(f"알 수 없는 게임: {', '.join(invalid)}")
            print(f"사용 가능: {', '.join(GAMES.keys())}")
            sys.exit(1)

    total = 0
    for game in targets:
        try:
            total += crawl(game, since=since, data_dir=data_dir)
        except Exception as e:
            print(f"  [{game}] 오류: {e}")

    print(f"\n완료: 총 {total}개 신규 항목")


if __name__ == "__main__":
    main()
