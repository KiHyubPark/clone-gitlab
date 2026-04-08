"""던전앤파이터 크롤러 — df.nexon.com/community/news/update/list

구조: .board_list ul > li.title[data-no] 파싱
날짜: 상세 페이지 없이 목록 페이지 날짜 파싱
페이지네이션: ?page=N 쿼리 파라미터
"""
import re
import urllib.request

BASE_URL = "https://df.nexon.com"
LIST_URL = BASE_URL + "/community/news/update/list?categoryType=0&page={page}"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)",
    "Referer": "https://df.nexon.com",
}

# <ul> 블록 단위 파싱 — 날짜가 YYYY.MM.DD 형식인 항목만 (오늘 글은 시간만 표시라 스킵)
ITEM_RE = re.compile(
    r'<li[^>]+class="title"[^>]+data-no="(\d+)"[^>]*>\s*(.*?)\s*<div'
    r'.*?<li class="date">(\d{4}\.\d{2}\.\d{2})</li>',
    re.DOTALL,
)
SLUG_CLEAN_RE = re.compile(r'[^\w가-힣a-zA-Z0-9]+')


def _fetch_page(page: int) -> str:
    req = urllib.request.Request(LIST_URL.format(page=page), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _to_slug(title: str, no: str) -> str:
    slug = SLUG_CLEAN_RE.sub("-", title.strip()).strip("-")
    return slug[:60] or f"update-{no}"


def fetch(since: str | None = None) -> list[dict]:
    results = []
    seen: set[str] = set()

    for page in range(1, 50):
        html = _fetch_page(page)
        items = ITEM_RE.findall(html)
        if not items:
            break

        new_on_page = 0
        for no, raw_title, raw_date in items:
            # iconset div 이후 남은 텍스트 제거
            raw_title = re.sub(r'<[^>]+>', '', raw_title).strip()
            if no in seen:
                continue
            seen.add(no)

            title = raw_title.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")

            date_str = raw_date.replace(".", "-")  # YYYY.MM.DD → YYYY-MM-DD

            if since and date_str <= since:
                return results

            source = f"{BASE_URL}/community/news/update/{no}?categoryType=0"
            slug = _to_slug(title, no)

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
