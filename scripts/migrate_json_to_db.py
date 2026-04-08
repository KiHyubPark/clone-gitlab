#!/usr/bin/env python3
"""
마이그레이션 스크립트 — 테이블 생성 + 게임 메타정보 + 기존 JSON → DB 초기 적재

사용법:
  python scripts/migrate_json_to_db.py
  python scripts/migrate_json_to_db.py --data-dir /path/to/data
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import DATA_DIR as DEFAULT_DATA_DIR, GAMES
from db import engine, get_session
from models import Base, Game, PatchNote
from dto import PatchNoteEntry
import mapper
import repository

GAME_META = {
    "slay-the-spire-2": {"name": "Slay the Spire 2",     "image": "/games/slay-the-spire-2.png",  "category": "pc"},
    "baram":            {"name": "바람의나라",             "image": "/games/baram.png",             "category": "pc"},
    "lost-ark":         {"name": "로스트아크",             "image": "/games/lost-ark.png",          "category": "pc"},
    "lol":              {"name": "리그 오브 레전드",       "image": "/games/lol.png",               "category": "pc"},
    "maple-world":      {"name": "메이플 키우기",          "image": "/games/maple-world.png",       "category": "mobile"},
    "valorant":         {"name": "발로란트",              "image": "/games/valorant.png",           "category": "pc"},
    "pubg":             {"name": "배틀그라운드",           "image": "/games/pubg.png",              "category": "pc"},
    "crimson-desert":   {"name": "붉은사막",              "image": "/games/crimson-desert.png",    "category": "pc"},
    "nikke":            {"name": "승리의 여신: NIKKE",    "image": "/games/nikke.png",             "category": "mobile"},
    "elden-ring":       {"name": "엘든링",                "image": "/games/elden-ring.png",        "category": "pc"},
    "overwatch":        {"name": "오버워치",              "image": "/games/overwatch.png",         "category": "pc"},
    "wow":              {"name": "월드 오브 워크래프트",   "image": "/games/wow.png",               "category": "pc"},
    "hearthstone":      {"name": "하스스톤",              "image": "/games/hearthstone.png",       "category": "pc"},
    "dnf":              {"name": "던전앤파이터",          "image": "/games/dnf.png",               "category": "pc"},
}


def create_tables():
    print("테이블 생성 중...")
    Base.metadata.create_all(engine)
    print("  → 완료")


def seed_games(session):
    print("게임 메타정보 삽입 중...")
    existing = {g.slug for g in session.query(Game).all()}
    count = 0
    for slug, meta in GAME_META.items():
        if slug in existing:
            continue
        session.add(Game(slug=slug, **meta))
        count += 1
    session.commit()
    print(f"  → {count}개 게임 추가 (기존 {len(existing)}개)")


def migrate_json(session, data_dir: Path):
    print(f"JSON 데이터 적재 중 (경로: {data_dir})...")
    total = 0
    for slug in GAMES:
        json_path = data_dir / f"{slug}.json"
        if not json_path.exists():
            print(f"  [{slug}] JSON 파일 없음, 스킵")
            continue

        entries_raw = json.loads(json_path.read_text(encoding="utf-8"))
        entities = []
        for raw in entries_raw:
            entry = PatchNoteEntry.from_dict(raw)
            entities.append(mapper.to_entity(entry, slug))

        count = repository.upsert_batch(session, slug, entities)
        print(f"  [{slug}] {count}개 삽입 (JSON 항목 {len(entries_raw)}개)")
        total += count

    print(f"\n총 {total}개 항목 DB에 적재 완료")


def main():
    parser = argparse.ArgumentParser(description="JSON → DB 마이그레이션")
    parser.add_argument(
        "--data-dir",
        default=str(DEFAULT_DATA_DIR),
        help="JSON 데이터 경로",
    )
    args = parser.parse_args()
    data_dir = Path(args.data_dir)

    create_tables()

    session = get_session()
    try:
        seed_games(session)
        migrate_json(session, data_dir)
    finally:
        session.close()


if __name__ == "__main__":
    main()
