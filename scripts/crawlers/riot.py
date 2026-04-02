"""Riot Games 사이트 크롤러 — LOL, TFT, 발로란트

구조: props.pageProps.page.blades[n(type=articleCardGrid)].items
필드: title, publishedAt, action.payload.url (weblink만), category.machineName
"""
import json
import re
import urllib.request

RIOT_GAMES = {
    "lol": {
        "base_url": "https://www.leagueoflegends.com",
        "list_path": "/ko-kr/news/game-updates/",
    },
    "tft": {
        "base_url": "https://teamfighttactics.leagueoflegends.com",
        "list_path": "/ko-kr/news/game-updates/",
    },
    "valorant": {
        "base_url": "https://playvalorant.com",
        "list_path": "/ko-kr/news/game-updates/",
        "url_filter": "valorant-patch-notes-",  # 패치노트만 수집
    },
}


def fetch(game: str) -> list[dict]:
    config = RIOT_GAMES[game]
    url = config["base_url"] + config["list_path"]
    html = _get(url)
    data = _extract_next_data(html)
    items = _find_items(data)
    url_filter = config.get("url_filter", "")
    return [
        _to_entry(item, config["base_url"])
        for item in items
        if _is_patch_note(item, url_filter)
    ]


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def _extract_next_data(html: str) -> dict:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL)
    if not m:
        raise ValueError("__NEXT_DATA__ 스크립트를 찾지 못했습니다")
    return json.loads(m.group(1))


def _find_items(data: dict) -> list:
    blades = data["props"]["pageProps"]["page"]["blades"]
    for blade in blades:
        if blade.get("type") == "articleCardGrid" and blade.get("items"):
            return blade["items"]
    raise ValueError("articleCardGrid blade를 찾지 못했습니다")


def _is_patch_note(item: dict, url_filter: str) -> bool:
    action = item.get("action", {})
    # YouTube 등 외부 링크 제외
    if action.get("type") != "weblink":
        return False
    url = action.get("payload", {}).get("url", "")
    # url_filter 지정 시 (발로란트: "valorant-patch-notes-") 해당 패턴만
    if url_filter:
        return url_filter in url
    # LOL/TFT: game-updates 경로 전체 포함
    return "/news/game-updates/" in url


def _to_entry(item: dict, base_url: str) -> dict:
    title = item.get("title", "")
    published_at = item.get("publishedAt", "")[:10]
    path = item["action"]["payload"]["url"]
    source = base_url + path if path.startswith("/") else path
    slug = path.rstrip("/").split("/")[-1]
    return {"title": title, "published_at": published_at, "source": source, "slug": slug}
