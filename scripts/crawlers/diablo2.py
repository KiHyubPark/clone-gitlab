"""디아블로 II: 레저렉션 크롤러 — Blizzard News API

Primary API: news.blizzard.com/ko-kr/api/news/diablo2?taggedWith=patch-notes
  - 최신 24개 아이템 반환 (페이지네이션 없음)
  - cxpProductId=blt54fbd3787a705054 필터링으로 D2R 기사만 추출
  - 제목에 '패치 노트' 포함 여부로 패치노트 기사만 선별

Fallback API: news.blizzard.com/ko-kr/api/news?taggedWith=diablo-ii-resurrected
  - 일부 D2R 패치노트가 diablo2 섹션에 미등록되는 경우를 보완 (예: 3.1.2)
  - 제목에 '패치 노트' + D2R 버전 패턴(3.x.x) 두 조건 모두 충족 시에만 수집
"""
import json
import re
import urllib.request
from urllib.parse import unquote

PRIMARY_API_URL = (
    "https://news.blizzard.com/ko-kr/api/news/diablo2"
    "?taggedWith=patch-notes"
)
FALLBACK_API_URL = (
    "https://news.blizzard.com/ko-kr/api/news"
    "?taggedWith=diablo-ii-resurrected"
)
D2R_PRODUCT_ID = "blt54fbd3787a705054"

# D2R 버전 패턴 (예: "3.1.2", "3.2.0") — Fallback API 필터에 사용
_D2R_VERSION_RE = re.compile(r"\b3\.\d+\.\d+\b")

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)"}

# 제목에서 slug용 문자 정제
_SLUG_CLEAN = re.compile(r"[^\w가-힣a-zA-Z0-9]+")


def _make_slug(title: str, news_slug: str) -> str:
    """newsSlug(URL 경로 기반)를 우선 사용, 없으면 제목에서 생성."""
    if news_slug and re.match(r"^[\w\-]+$", news_slug):
        return news_slug[:80]
    # newsSlug가 URL 인코딩되어 있는 경우 정제
    decoded = unquote(news_slug or title)
    return _SLUG_CLEAN.sub("-", decoded.strip())[:80].strip("-")


def _extract_entries(
    items: list,
    *,
    require_product_id: bool = True,
    require_version: bool = False,
) -> list[dict]:
    """contentItems 목록에서 D2R 패치노트 항목을 추출한다."""
    results = []
    for item in items:
        props = item.get("properties", {})

        if require_product_id and props.get("cxpProductId") != D2R_PRODUCT_ID:
            continue

        title = props.get("title", "").strip()

        if "패치 노트" not in title and "patch note" not in title.lower():
            continue

        # Fallback: D2R 버전 번호(3.x.x)로 추가 검증 — 타 게임 패치노트 오수집 방지
        if require_version and not _D2R_VERSION_RE.search(title):
            continue

        raw_date = props.get("lastUpdated", "")
        published_at = raw_date[:10] if raw_date else ""
        if not published_at:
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


def fetch(since: str | None = None) -> list[dict]:
    # 1) Primary API — diablo2 섹션 패치노트
    req = urllib.request.Request(PRIMARY_API_URL, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    items = data.get("feed", {}).get("contentItems", [])
    results = _extract_entries(items, require_product_id=True)

    # 2) Fallback API — diablo2 섹션 미등록 기사 보완
    seen = {r["source"] for r in results}
    try:
        req2 = urllib.request.Request(FALLBACK_API_URL, headers=HEADERS)
        with urllib.request.urlopen(req2, timeout=30) as resp2:
            data2 = json.loads(resp2.read())
        items2 = data2.get("feed", {}).get("contentItems", [])
        for entry in _extract_entries(items2, require_product_id=False, require_version=True):
            if entry["source"] not in seen:
                results.append(entry)
                seen.add(entry["source"])
    except Exception:
        pass  # Fallback 실패 시 Primary 결과만 사용

    if since:
        results = [r for r in results if r["published_at"] >= since]

    return results
