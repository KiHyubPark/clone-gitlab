"""바람의나라 크롤러 — baram.nexon.com/BaramPatch/List

구조: .patch_history > .section 단위로 날짜 묶음
      날짜: .date-area span:first-child (연도) + .date (월.일)
      항목: ul.list li > .subject (제목), a.btn_goto[href] (링크)
페이지네이션: /BaramPatch/List/{page}?cateSn=0
"""
import re
import urllib.request
from html import unescape

BASE_URL = "https://baram.nexon.com"
LIST_URL = BASE_URL + "/BaramPatch/List/{page}?cateSn=0"

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)"}

# 날짜 섹션 단위 파싱
SECTION_RE = re.compile(
    r'<div class="section">(.*?)</div>\s*</div>\s*(?=<div class="section"|$)',
    re.DOTALL,
)
YEAR_RE  = re.compile(r'<span>(\d{4})</span>')
DATE_RE  = re.compile(r'<span class="date">(\d{2}\.\d{2})</span>')
ITEM_RE  = re.compile(
    r'<span class="subject">(.*?)</span>.*?<a href="(/Notice/List/\d+/(\d+))"',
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

    for page in range(1, 200):
        html = _fetch(page)

        # .patch_history 블록 추출
        block_match = re.search(r'<div class="patch_history">(.*?)(?=<div class="[^"]*paging|</div>\s*</div>\s*</div>\s*</div>)', html, re.DOTALL)
        if not block_match:
            break
        block = block_match.group(1)

        # section 단위 분리
        sections = re.split(r'<div class="section">', block)[1:]
        if not sections:
            break

        new_on_page = 0
        stop = False

        for section_html in sections:
            year_m = YEAR_RE.search(section_html)
            date_m = DATE_RE.search(section_html)
            if not year_m or not date_m:
                continue

            year = year_m.group(1)
            month_day = date_m.group(1)  # MM.DD
            date_str = f"{year}-{month_day.replace('.', '-')}"  # YYYY-MM-DD

            if since and date_str < since:
                stop = True
                break

            for title_raw, path, notice_id in ITEM_RE.findall(section_html):
                if notice_id in seen_ids:
                    continue
                seen_ids.add(notice_id)

                title = unescape(title_raw).strip()
                source = BASE_URL + path
                slug = _to_slug(title, notice_id)

                results.append({
                    "title": title,
                    "published_at": date_str,
                    "source": source,
                    "slug": slug,
                })
                new_on_page += 1

        if stop or new_on_page == 0:
            break

    return results
