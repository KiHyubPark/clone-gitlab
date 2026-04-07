"""메이플 키우기 크롤러 — Nexon Community API

API: GET forum.nexon.com/api/v1/board/6698/threads
페이지네이션: pageNo 파라미터, totalPages로 종료 판단
"""
import json
import re
import urllib.request
from datetime import datetime, timezone

API_URL = (
    "https://forum.nexon.com/api/v1/board/6698/threads"
    "?alias=maplestoryidle-kr&pageNo={page}&paginationType=PAGING"
    "&pageSize=15&blockSize=5&hideType=WEB"
)
THREAD_URL = "https://forum.nexon.com/maplestoryidle-kr/board_view?board=6698&thread={thread_id}"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)",
    "Referer": "https://forum.nexon.com/",
}

SLUG_CLEAN_RE = re.compile(r'[^\w가-힣a-zA-Z0-9]+')


def _fetch_page(page: int) -> dict:
    url = API_URL.format(page=page)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def _to_slug(title: str, thread_id: str) -> str:
    slug = SLUG_CLEAN_RE.sub("-", title.strip()).strip("-")
    return slug[:60] or f"thread-{thread_id}"


def fetch(since: str | None = None) -> list[dict]:
    results = []

    page = 1
    while True:
        data = _fetch_page(page)
        threads = data.get("threads", [])
        total_pages = data.get("totalPages", 1)

        for item in threads:
            ts = item.get("createDate")
            if not ts:
                continue
            date_str = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")

            if since and date_str <= since:
                return results

            thread_id = item.get("threadId", "")
            title = item.get("title", "").strip()
            source = THREAD_URL.format(thread_id=thread_id)
            slug = _to_slug(title, thread_id)

            results.append({
                "title": title,
                "published_at": date_str,
                "source": source,
                "slug": slug,
            })

        if page >= total_pages:
            break
        page += 1

    return results
