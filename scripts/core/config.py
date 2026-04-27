from pathlib import Path

DATA_DIR = Path(__file__).parent.parent.parent.parent / "patch" / "data"

# crawler: 크롤러 이름, name: 표시명, image: 로고 경로, category: pc|mobile
GAMES = {
    "lol":              {"crawler": "riot",     "game": "lol",   "name": "리그 오브 레전드",         "image": "/games/lol.png",              "category": "pc"},
    "valorant":         {"crawler": "riot",     "game": "valorant", "name": "발로란트",              "image": "/games/valorant.png",         "category": "pc"},
    "overwatch":        {"crawler": "overwatch",                  "name": "오버워치",                "image": "/games/overwatch.png",        "category": "pc"},
    "hearthstone":      {"crawler": "blizzard",                   "name": "하스스톤",                "image": "/games/hearthstone.png",      "category": "pc"},
    "elden-ring":       {"crawler": "steam",    "appid": "1245620", "name": "엘든링",                "image": "/games/elden-ring.png",       "category": "pc"},
    "slay-the-spire-2": {"crawler": "steam",    "appid": "2868840", "name": "Slay the Spire 2",     "image": "/games/slay-the-spire-2.png", "category": "pc"},
    "pubg":             {"crawler": "steam",    "appid": "578080",  "name": "배틀그라운드",           "image": "/games/pubg.png",             "category": "pc"},
    "crimson-desert":   {"crawler": "crimson_desert",             "name": "붉은사막",                "image": "/games/crimson-desert.png",   "category": "pc"},
    "wow":              {"crawler": "wow",                         "name": "월드 오브 워크래프트",    "image": "/games/wow.png",              "category": "pc"},
    "nikke":            {"crawler": "nikke",                       "name": "승리의 여신: NIKKE",      "image": "/games/nikke.png",            "category": "mobile"},
    "maple-world":      {"crawler": "maple_world",                 "name": "메이플 키우기",           "image": "/games/maple-world.png",      "category": "mobile"},
    "lost-ark":         {"crawler": "lost_ark",                    "name": "로스트아크",              "image": "/games/lost-ark.png",         "category": "pc"},
    "baram":            {"crawler": "baram",                       "name": "바람의나라",              "image": "/games/baram.png",            "category": "pc"},
    "dnf":              {"crawler": "dnf",                         "name": "던전앤파이터",            "image": "/games/dnf.png",              "category": "pc"},
    "7knights-reverse": {"crawler": "seven_knights_reverse",       "name": "세븐나이츠 리버스",       "image": "/games/7knights-reverse.png", "category": "mobile"},
    "lineage-classic":  {"crawler": "lineage_classic",             "name": "리니지 클래식",           "image": "/games/lineage-classic.png",  "category": "pc"},
    "mabinogi-mobile":  {"crawler": "mabinogi_mobile",             "name": "마비노기 모바일",         "image": "/games/mabinogi-mobile.png",  "category": "mobile"},
    "d2r":              {"crawler": "diablo2",                     "name": "디아블로 II: 레저렉션",    "image": "/games/d2r.png",              "category": "pc"},
    "diablo4":          {"crawler": "diablo4",                     "name": "디아블로 IV",              "image": "/games/diablo4.png",          "category": "pc"},
    "aion2":            {"crawler": "aion2",                        "name": "아이온2",                  "image": "/games/aion2.png",            "category": "pc"},
    "dragon-quest-7-reimagined": {"crawler": "steam", "appid": "2499860", "name": "드래곤퀘스트 VII 리이매진드", "image": "/games/dragon-quest-7-reimagined.png", "category": "pc"},
    "resident-evil-requiem": {"crawler": "steam", "appid": "3764200", "name": "바이오하자드 레퀴엠", "image": "/games/resident-evil-requiem.png", "category": "pc"},
    "mongil-star-dive":  {"crawler": "mongil_star_dive",              "name": "몬길: STAR DIVE",          "image": "/games/mongil-star-dive.png", "category": "mobile"},
}
