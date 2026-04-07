"""붉은사막 공식 사이트 크롤러 — /ko-KR/News/Notice"""
import re
import urllib.request
from datetime import date

BASE_URL   = "https://crimsondesert.pearlabyss.com"
LIST_URL   = BASE_URL + "/ko-KR/News/Notice"
DETAIL_URL = BASE_URL + "/ko-KR/News/Notice/Detail?_boardNo={board_no}"

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)"}

BOARD_RE     = re.compile(r'/ko-KR/News/Notice/Detail\?_boardNo=(\d+)')
OG_TITLE_RE  = re.compile(
    r'<meta[^>]+?property=["\']og:title["\'][^>]+?content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
ALT_TITLE_RE = re.compile(
    r'<meta[^>]+?content=["\']([^"\']+)["\'][^>]+?property=["\']og:title["\']',
    re.IGNORECASE,
)
TITLE_TAG_RE = re.compile(r'<title[^>]*>(.*?)</title>', re.IGNORECASE | re.DOTALL)
DATE_RE      = re.compile(r'(\d{4})\.(\d{2})\.(\d{2})\s+\d{2}:\d{2}\s+\(UTC\)')
VERSION_RE   = re.compile(r'버전\s+([\d.]+)')


def _fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _get_board_nos() -> list[str]:
    """목록 페이지에서 boardNo 목록을 순서대로 추출한다 (중복 제거)."""
    html = _fetch(LIST_URL)
    seen: dict[str, bool] = {}
    for m in BOARD_RE.finditer(html):
        no = m.group(1)
        if no not in seen:
            seen[no] = True
    return list(seen.keys())


def _get_title(html: str) -> str:
    m = OG_TITLE_RE.search(html) or ALT_TITLE_RE.search(html)
    if m:
        title = m.group(1).strip()
    else:
        m = TITLE_TAG_RE.search(html)
        if not m:
            return ""
        title = m.group(1).strip()
    # " | 붉은사막" 등 사이트명 접미사 제거
    return re.sub(r'\s*\|.*$', '', title).strip()


def _get_date(html: str) -> str | None:
    m = DATE_RE.search(html)
    if not m:
        return None
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"


def _to_slug(title: str, board_no: str) -> str:
    m = VERSION_RE.search(title)
    if m:
        version = m.group(1).replace(".", "-")
        return f"v{version}"
    return f"notice-{board_no}"


def fetch(since: str | None = None) -> list[dict]:
    """공지사항 목록에서 패치노트만 수집한다.

    Args:
        since: 이 날짜(YYYY-MM-DD) 이하 항목은 제외. None이면 전체 수집.
    """
    board_nos = _get_board_nos()
    results = []

    for board_no in board_nos:
        try:
            html = _fetch(DETAIL_URL.format(board_no=board_no))
        except Exception:
            continue

        title = _get_title(html)
        if "패치 노트" not in title:
            continue

        date_str = _get_date(html)
        if not date_str:
            continue

        source = DETAIL_URL.format(board_no=board_no)
        slug = _to_slug(title, board_no)
        results.append({
            "title": title,
            "published_at": date_str,
            "source": source,
            "slug": slug,
        })

    return results
