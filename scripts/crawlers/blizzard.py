"""Blizzard 비공개 API 크롤러 — 하스스톤"""
import json
import urllib.request
from datetime import datetime, timezone

LIST_URL = "https://hearthstone.blizzard.com/ko-kr/api/blog/articleList/?page={page}&pageSize=100"
BASE_URL = "https://hearthstone.blizzard.com"


def fetch() -> list[dict]:
    results = []
    for page in range(1, 20):  # 최대 1900개
        items = _fetch_page(page)
        if not items:
            break
        patch_items = [i for i in items if "패치 노트" in i.get("title", "")]
        results.extend(_convert(i) for i in patch_items)
        if len(items) < 100:
            break
    return results


def _fetch_page(page: int) -> list[dict]:
    url = LIST_URL.format(page=page)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def _convert(item: dict) -> dict:
    title = item.get("title", "")
    published_at = datetime.fromtimestamp(
        item.get("publish", 0) / 1000, tz=timezone.utc
    ).strftime("%Y-%m-%d")

    api_slug = item.get("slug", "")
    # defaultUrl: "https://playhearthstone.com/ko-kr/blog/{blogId}"
    default_url = item.get("defaultUrl", "")
    blog_id = default_url.rstrip("/").split("/")[-1]
    source = f"{BASE_URL}/ko-kr/news/{blog_id}/{api_slug}"
    slug = f"patch-{api_slug}"

    return {"title": title, "published_at": published_at, "source": source, "slug": slug}
