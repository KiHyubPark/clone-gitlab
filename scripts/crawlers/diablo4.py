"""디아블로 IV 크롤러 — Blizzard News API

API: news.blizzard.com/ko-kr/api/news/diablo4?taggedWith=patch-notes
  - 최신 24개 아이템 반환 (페이지네이션 없음)
  - D4 cxpProductId 두 가지로 필터링
    - blt795c314400d7ded9: 디아블로 IV 메인
    - blt54fbd3787a705054: 시즌 패치노트 (악마술사의 군림 등)
  - 제목에 '패치 노트' 포함 여부로 패치노트 기사만 선별
"""
import json
import re
import urllib.request
from urllib.parse import unquote

API_URL = (
    "https://news.blizzard.com/ko-kr/api/news/diablo4"
    "?taggedWith=patch-notes"
)

# 디아블로 IV 관련 cxpProductId 집합
D4_PRODUCT_IDS = {
    "blt795c314400d7ded9",  # 디아블로 IV 메인
    "blt54fbd3787a705054",  # 시즌 패치노트
}

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)"}

_SLUG_CLEAN = re.compile(r"[^\w가-힣a-zA-Z0-9]+")


def _make_slug(title: str, news_slug: str) -> str:
    """newsSlug(URL 경로 기반)를 우선 사용, 없으면 제목에서 생성."""
    if news_slug and re.match(r"^[\w\-]+$", news_slug):
        return news_slug[:80]
    decoded = unquote(news_slug or title)
    return _SLUG_CLEAN.sub("-", decoded.strip())[:80].strip("-")


def fetch(since: str | None = None) -> list[dict]:
    req = urllib.request.Request(API_URL, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())

    items = data.get("feed", {}).get("contentItems", [])

    results = []
    for item in items:
        props = item.get("properties", {})

        # 디아블로 IV 기사만 수집
        if props.get("cxpProductId") not in D4_PRODUCT_IDS:
            continue

        title = props.get("title", "").strip()

        # 패치노트 기사만 선별 (이벤트/프로모션 제외)
        if "패치 노트" not in title and "patch note" not in title.lower():
            continue

        raw_date = props.get("lastUpdated", "")
        published_at = raw_date[:10] if raw_date else ""
        if not published_at:
            continue

        if since and published_at < since:
            continue

        news_url = props.get("newsUrl", "")
        news_slug = props.get("newsSlug", "")
        slug = _make_slug(title, news_slug)

        source = news_url.rstrip("/")

        results.append({
            "title": title,
            "published_at": published_at,
            "source": source,
            "slug": slug,
        })

    return results
