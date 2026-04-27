"""크롤러 디스패처 — 게임 slug + config → fetch 결과

새 게임 추가 시:
  1. scripts/config.py  GAMES에 추가
  2. scripts/crawlers/  크롤러 추가 (필요 시)
  3. 여기 _MODULES에 crawler 이름 → 모듈 매핑 추가
     (since만 받는 일반 크롤러는 else 분기로 자동 처리)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import repository
from crawlers import (
    aion2, baram, blizzard, crimson_desert, diablo2, diablo4, dnf, lineage_classic, lost_ark,
    mabinogi_mobile, maple_world, mongil_star_dive, nikke, overwatch, riot,
    seven_knights_reverse, steam, wow,
)

# crawler 이름 → 모듈
_MODULES = {
    "steam":                 steam,
    "blizzard":              blizzard,
    "riot":                  riot,
    "overwatch":             overwatch,
    "wow":                   wow,
    "nikke":                 nikke,
    "crimson_desert":        crimson_desert,
    "maple_world":           maple_world,
    "lost_ark":              lost_ark,
    "baram":                 baram,
    "dnf":                   dnf,
    "mongil_star_dive":      mongil_star_dive,
    "seven_knights_reverse": seven_knights_reverse,
    "lineage_classic":       lineage_classic,
    "mabinogi_mobile":       mabinogi_mobile,
    "diablo2":               diablo2,
    "diablo4":               diablo4,
    "aion2":                 aion2,
}


def fetch(game_slug: str, config: dict, since: str | None, session) -> list[dict]:
    """크롤러를 선택하여 원시 데이터를 반환한다."""
    crawler = config["crawler"]
    module = _MODULES.get(crawler)
    if module is None:
        raise ValueError(f"알 수 없는 크롤러: {crawler}")

    # 특수 파라미터가 필요한 크롤러
    if crawler == "steam":
        known_slugs = repository.get_existing_slugs(session, game_slug)
        return module.fetch(config["appid"], known_slugs=known_slugs)
    if crawler == "riot":
        return module.fetch(config["game"])
    if crawler == "blizzard":
        return module.fetch()

    # 일반 크롤러 — since만 받음
    return module.fetch(since=since)
