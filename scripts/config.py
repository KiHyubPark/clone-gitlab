from pathlib import Path

DATA_DIR = Path(__file__).parent.parent.parent / "patch" / "data"

GAMES = {
    "elden-ring":       {"crawler": "steam",    "appid": "1245620"},
    "slay-the-spire-2": {"crawler": "steam",    "appid": "2868840"},
    "pubg":             {"crawler": "steam",    "appid": "578080"},
    "crimson-desert":   {"crawler": "crimson_desert"},
    "hearthstone":      {"crawler": "blizzard"},
    "lol":              {"crawler": "riot",     "game": "lol"},
    "valorant":         {"crawler": "riot",     "game": "valorant"},
    "overwatch":        {"crawler": "overwatch"},
    "wow":              {"crawler": "wow"},
    "nikke":            {"crawler": "nikke"},
    "maple-world":      {"crawler": "maple_world"},
    "lost-ark":         {"crawler": "lost_ark"},
    "baram":            {"crawler": "baram"},
    "dnf":              {"crawler": "dnf"},
    "7knights-reverse": {"crawler": "seven_knights_reverse"},
    "lineage-classic":  {"crawler": "lineage_classic"},
}
