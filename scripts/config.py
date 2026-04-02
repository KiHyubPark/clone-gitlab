from pathlib import Path

DATA_DIR = Path(__file__).parent.parent.parent / "patch" / "data"

GAMES = {
    "elden-ring":       {"crawler": "steam",    "appid": "1245620"},
    "slay-the-spire-2": {"crawler": "steam",    "appid": "2868840"},
    "pubg":             {"crawler": "steam",    "appid": "578080"},
    "crimson-desert":   {"crawler": "steam",    "appid": "3321460"},
    "hearthstone":      {"crawler": "blizzard"},
    "lol":              {"crawler": "riot",     "game": "lol"},
    "tft":              {"crawler": "riot",     "game": "tft"},
    "valorant":         {"crawler": "riot",     "game": "valorant"},
    "overwatch":        {"crawler": "overwatch"},
}
