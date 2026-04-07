"""로스트아크 크롤러 — lostark.game.onstove.com/News/Notice/List

구조: HTML list__title / list__date 파싱
페이지네이션: ?page=N 쿼리 파라미터
필터: "업데이트 내역" 또는 "클라이언트 패치" 포함 제목만 수집
"""
import re
import urllib.request

BASE_URL = "https://lostark.game.onstove.com"
LIST_URL = BASE_URL + "/News/Notice/List?page={page}&searchtype=0&searchtext=&noticetype=all"

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)"}

PATCH_KEYWORDS = ["업데이트 내역", "클라이언트 패치"]

ITEM_RE = re.compile(
    r'href="(?:/News/Notice/Views/(\d+)[^"]*)".*?'
    r'<span class="list__title">(.*?)</span>.*?'
    r'<div class="list__date"[^>]*>(\d{4}\.\d{2}\.\d{2})',
    re.DOTALL,
)
SLUG_CLEAN_RE = re.compile(r'[^\w가-힣a-zA-Z0-9]+')


def _fetch(page: int) -> str:
    req = urllib.request.Request(LIST_URL.format(page=page), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _to_slug(title: str, notice_id: str) -> str:
    slug = SLUG_CLEAN_RE.sub("-", title.strip()).strip("-")
    return slug[:60] or f"notice-{notice_id}"


def fetch(since: str | None = None) -> list[dict]:
    results = []
    seen_ids: set[str] = set()

    for page in range(1, 50):
        html = _fetch(page)
        items = ITEM_RE.findall(html)
        if not items:
            break

        new_on_page = 0
        for notice_id, raw_title, raw_date in items:
            if notice_id in seen_ids:
                continue
            seen_ids.add(notice_id)

            title = raw_title.strip()
            # HTML 엔티티 간단 처리
            title = title.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")

            if not any(kw in title for kw in PATCH_KEYWORDS):
                continue

            date_str = raw_date.replace(".", "-")  # YYYY.MM.DD → YYYY-MM-DD

            if since and date_str <= since:
                return results

            source = f"{BASE_URL}/News/Notice/Views/{notice_id}"
            slug = _to_slug(title, notice_id)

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
