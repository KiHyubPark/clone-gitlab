"""리니지 클래식 크롤러 — api-community.plaync.com/linclassic

API: GET /linclassic/board/update_ko/article/search/moreArticle
페이지네이션: moreDirection=BEFORE, previousArticleId=0 → hasMore=True 이면
             마지막 항목의 snow.contentId를 previousArticleId로 사용
필터: 제목에 "업데이트" 포함 항목만 수집
"""
import json
import re
import urllib.request

BASE_URL = "https://lineageclassic.plaync.com"
API_URL = (
    "https://api-community.plaync.com/linclassic/board/update_ko"
    "/article/search/moreArticle"
    "?isVote=true&moreSize=50&moreDirection=BEFORE&previousArticleId={prev_id}"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)",
    "Referer": "https://lineageclassic.plaync.com/ko-kr/board/update/list",
}

SLUG_CLEAN_RE = re.compile(r'[^\w가-힣a-zA-Z0-9]+')


def _fetch(prev_id: int) -> dict:
    url = API_URL.format(prev_id=prev_id)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def _to_slug(title: str, article_id: str) -> str:
    slug = SLUG_CLEAN_RE.sub("-", title.strip()).strip("-")
    return slug[:60] or f"article-{article_id}"


def fetch(since: str | None = None) -> list[dict]:
    results = []
    prev_id = 0

    while True:
        data = _fetch(prev_id)
        items = data.get("contentList", [])
        if not items:
            break

        stop = False
        for item in items:
            title = item.get("title", "").strip()
            if "업데이트" not in title:
                continue

            date_str = item["timestamps"]["postedAt"][:10]  # YYYY-MM-DD

            if since and date_str < since:
                stop = True
                break

            article_id = item["id"]  # MongoDB ObjectId
            source = f"{BASE_URL}/ko-kr/board/update/view?articleId={article_id}"
            slug = _to_slug(title, article_id)

            results.append({
                "title": title,
                "published_at": date_str,
                "source": source,
                "slug": slug,
            })

        if stop or not data.get("hasMore"):
            break

        # 다음 페이지: 현재 배치의 가장 오래된 contentId 사용
        prev_id = min(item["snow"]["contentId"] for item in items)

    return results
