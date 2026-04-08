"""세븐나이츠 리버스 크롤러 — Netmarble Forum REST API

API: forum.netmarble.com/api/game/tskgb/official/forum/sena_rebirth/article/list
     ?rows=20&start=0&viewType=pv&menuSeq=10&sort=NEW
날짜 형식: regDate (Unix timestamp milliseconds)
"""
import json
import re
import urllib.request
from datetime import date, timezone, datetime

API_URL = (
    "https://forum.netmarble.com/api/game/tskgb/official/forum/"
    "sena_rebirth/article/list?rows=20&start={start}&viewType=pv&menuSeq=10&sort=NEW"
)
ARTICLE_URL = "https://forum.netmarble.com/sena_rebirth/view/10/{article_id}"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)",
    "Referer": "https://forum.netmarble.com",
    "Accept": "application/json",
}

SLUG_CLEAN_RE = re.compile(r'[^\w가-힣a-zA-Z0-9]+')


def _fetch_page(start: int) -> list[dict]:
    url = API_URL.format(start=start)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("articleList", "list", "data", "articles", "items", "result"):
            if isinstance(data.get(key), list):
                return data[key]
    return []


def _to_slug(title: str, article_id) -> str:
    slug = SLUG_CLEAN_RE.sub("-", title.strip()).strip("-")
    return slug[:60] or f"update-{article_id}"


def _ts_to_date(ts_ms) -> str:
    """밀리초 Unix timestamp → YYYY-MM-DD (KST 기준)"""
    try:
        ts = int(ts_ms) / 1000
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return date.today().isoformat()


def fetch(since: str | None = None) -> list[dict]:
    results = []
    seen: set = set()
    rows = 20

    for page in range(50):
        start = page * rows
        items = _fetch_page(start)
        if not items:
            break

        new_on_page = 0
        for item in items:
            article_id = item.get("id") or item.get("articleSeq") or item.get("seq")
            if article_id in seen:
                continue
            seen.add(article_id)

            title = (item.get("title") or "").strip()
            reg_date = item.get("regDate") or item.get("registDate") or item.get("createDate")
            date_str = _ts_to_date(reg_date) if reg_date else date.today().isoformat()

            if since and date_str <= since:
                return results

            source = ARTICLE_URL.format(article_id=article_id)
            slug = _to_slug(title, article_id)

            results.append({
                "title": title,
                "published_at": date_str,
                "source": source,
                "slug": slug,
            })
            new_on_page += 1

        if new_on_page == 0:
            break

    return results
