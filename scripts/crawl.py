#!/usr/bin/env python3
"""
패치노트 크롤러 CLI

인자 없이 실행하면 인터랙티브 모드로 게임/기간을 선택합니다.

사용법:
  python scripts/crawl.py                         # 인터랙티브 모드 (터미널 전용)
  python scripts/crawl.py lol valorant           # 특정 게임 (Claude Code Bash 도구 가능)
  python scripts/crawl.py --since 2025-01-01     # 날짜 이후만
  python scripts/crawl.py --data-dir /path/data  # 저장 경로 지정

환경 변수:
  PATCH_DATA_DIR  데이터 저장 경로 (--data-dir보다 우선순위 낮음)

━━━ 실행 방법 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  [터미널]  게임/기간 선택이 필요한 경우
    python scripts/crawl.py

  [Claude Code Bash 도구 (!)]  게임과 기간을 직접 지정하는 경우
    ! python scripts/crawl.py lol tft --since 2026-04-01
    ! python scripts/crawl.py            ← 인터랙티브 입력 불가, 사용 금지

━━━ 이 스크립트로 불가능한 작업 → Claude Code 에서 진행 ━━━

  새 게임 등록
    → Claude Code 에서: "{게임명} 패치노트 추가해줘"
    → game-selector 에이전트가 사이트 확인 + robots.txt 검사 + site-registry 등록 수행
    → 이후 수동 작업:
        1. scripts/config.py  GAMES 딕셔너리에 추가
        2. scripts/crawl.py   GAME_NAMES 딕셔너리에 추가
        3. scripts/crawlers/  크롤러 추가 (필요 시)
        4. patch/src/lib/patch-notes.ts  GAME_META 에 추가
        5. CLAUDE.md 등록된 게임 테이블 업데이트
"""
import argparse
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import DATA_DIR as DEFAULT_DATA_DIR, GAMES
from crawlers import baram, blizzard, crimson_desert, lost_ark, maple_world, nikke, overwatch, riot, steam, wow

# 게임 표시 이름
# 게임 표시 이름 (선택 화면 순서)
GAME_NAMES = {
    "lol":              "리그 오브 레전드",
    "valorant":         "발로란트",
    "overwatch":        "오버워치",
    "hearthstone":      "하스스톤",
    "elden-ring":       "엘든링",
    "slay-the-spire-2": "Slay the Spire 2",
    "pubg":             "배틀그라운드",
    "crimson-desert":   "붉은사막",
    "wow":              "월드 오브 워크래프트",
    "nikke":            "승리의 여신: NIKKE",
    "maple-world":      "메이플 키우기",
    "lost-ark":         "로스트아크",
    "baram":            "바람의나라",
}

# 기간 선택지
PERIODS = [
    ("오늘",    lambda: date.today().isoformat()),
    ("1주일",   lambda: (date.today() - timedelta(weeks=1)).isoformat()),
    ("1개월",   lambda: (date.today() - timedelta(days=30)).isoformat()),
    ("전체 (최대 2년)",    lambda: FULL_HISTORY),
]

FULL_HISTORY = "__full__"

DIVIDER = "─" * 42


def _tui_select(title: str, items: list[str], multi: bool = True) -> list[int]:
    """curses 기반 TUI 선택기. 선택된 인덱스 목록을 반환한다."""
    import curses

    # multi 모드: items[0]은 "전체 선택" 특수 항목 (인덱스 0)
    checked = [False] * len(items)
    cursor = 0
    warn = False

    def draw(stdscr):
        nonlocal cursor, warn
        curses.curs_set(0)
        curses.use_default_colors()
        try:
            curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_WHITE)
            curses.init_pair(2, curses.COLOR_RED, -1)
        except Exception:
            pass

        while True:
            stdscr.erase()
            h, w = stdscr.getmaxyx()

            stdscr.addstr(0, 0, f" {title} ", curses.A_BOLD)
            if multi:
                stdscr.addstr(1, 0, " ↑↓ 이동  Space 선택/해제  Enter 확인")
            else:
                stdscr.addstr(1, 0, " ↑↓ 이동  Enter 선택")

            for i, label in enumerate(items):
                row = i + 3
                if row >= h - 2:
                    break
                if multi:
                    marker = "[x]" if checked[i] else "[ ]"
                    line = f"  {marker} {label}"
                else:
                    line = f"  {'▶' if i == cursor else ' '} {label}"

                if i == cursor:
                    stdscr.addstr(row, 0, line[:w-1], curses.color_pair(1) | curses.A_BOLD)
                else:
                    stdscr.addstr(row, 0, line[:w-1])

            if warn and multi:
                stdscr.addstr(h - 1, 0, " 하나 이상 선택해야 합니다", curses.color_pair(2))

            stdscr.refresh()
            key = stdscr.getch()
            warn = False

            if key in (curses.KEY_UP, ord('k')) and cursor > 0:
                cursor -= 1
            elif key in (curses.KEY_DOWN, ord('j')) and cursor < len(items) - 1:
                cursor += 1
            elif key == ord(' ') and multi:
                if cursor == 0:
                    # "전체 선택" 토글: 나머지 전부 동기화
                    new_state = not checked[0]
                    checked[:] = [new_state] * len(items)
                else:
                    checked[cursor] = not checked[cursor]
                    # 전체가 다 켜지면 "전체 선택"도 체크, 아니면 해제
                    checked[0] = all(checked[1:])
            elif key in (curses.KEY_ENTER, ord('\n'), ord('\r')):
                if multi:
                    result = [i for i, c in enumerate(checked) if c]
                    if not result:
                        warn = True
                        continue
                    return result
                else:
                    return [cursor]

    result = curses.wrapper(draw)
    return result if result is not None else []


def _select_games() -> list[str]:
    game_list = [s for s in GAME_NAMES if s in GAMES] + [s for s in GAMES if s not in GAME_NAMES]
    # index 0 = "전체 선택" 특수 항목, 이후 실제 게임 목록
    labels = ["전체 선택"] + [GAME_NAMES.get(s, s) for s in game_list]

    indices = _tui_select("게임 선택", labels, multi=True)

    # 0번(전체 선택) 포함되면 전부 반환
    if 0 in indices:
        selected = game_list
    else:
        selected = [game_list[i - 1] for i in indices]  # labels offset +1

    names = ", ".join(GAME_NAMES.get(s, s) for s in selected)
    print(f"\n  → 선택됨: {names}")
    return selected


def _select_period() -> str | None:
    labels = [label for label, _ in PERIODS]
    indices = _tui_select("기간 선택", labels, multi=False)
    idx = indices[0] if indices else 0

    label, since_fn = PERIODS[idx]
    since = since_fn()
    if since == FULL_HISTORY:
        print(f"\n  → {label} (최대 2년, 6개월 단위 소급)")
    else:
        print(f"\n  → {label} ({since} 이후)")
    return since


def _confirm(targets: list[str], since: str | None) -> bool:
    if since == FULL_HISTORY:
        period_label = "전체 (최대 2년, 6개월 단위 소급)"
    else:
        matched = next((label for label, fn in PERIODS if fn() == since), None)
        period_label = matched or (since and f"{since} 이후") or "전체"

    print(f"\n{'─' * 42}")
    print(f"  게임 : {', '.join(GAME_NAMES.get(s, s) for s in targets)}")
    print(f"  기간 : {period_label}")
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
    elif crawler == "crimson_desert":
        fetched = crimson_desert.fetch(since=crawl_since)
    elif crawler == "wow":
        fetched = wow.fetch(since=crawl_since)
    elif crawler == "nikke":
        fetched = nikke.fetch(since=crawl_since)
    elif crawler == "maple_world":
        fetched = maple_world.fetch(since=crawl_since)
    elif crawler == "lost_ark":
        fetched = lost_ark.fetch(since=crawl_since)
    elif crawler == "baram":
        fetched = baram.fetch(since=crawl_since)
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


def crawl_full_history(game_slug: str, data_dir: Path, chunk_days: int = 180, max_years: int = 2) -> int:
    """6개월 단위로 최대 2년 전까지 소급 크롤링. 빈 청크 발생 시 조기 종료."""
    total = 0
    today = date.today()
    limit = today - timedelta(days=max_years * 365)

    chunk_end = today
    while True:
        chunk_start = chunk_end - timedelta(days=chunk_days)
        if chunk_start < limit:
            chunk_start = limit

        since_str = chunk_start.isoformat()
        print(f"  [{game_slug}] {since_str} ~ {chunk_end.isoformat()} 구간 수집 중...")
        added = crawl(game_slug, since=since_str, data_dir=data_dir)
        total += added

        if added == 0 or chunk_start <= limit:
            break
        chunk_end = chunk_start

    return total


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
            if since == FULL_HISTORY:
                total += crawl_full_history(game, data_dir=data_dir)
            else:
                total += crawl(game, since=since, data_dir=data_dir)
        except Exception as e:
            print(f"  [{game}] 오류: {e}")

    print(f"\n완료: 총 {total}개 신규 항목")


if __name__ == "__main__":
    main()
