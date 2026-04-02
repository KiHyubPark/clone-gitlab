"""오버워치 패치노트 크롤러 — 월별 페이지에서 앵커 ID 추출"""
import re
import urllib.request
from datetime import date

BASE_URL = "https://overwatch.blizzard.com"
PAGE_URL = BASE_URL + "/ko-kr/news/patch-notes/live/{year}/{month:02d}/"
ANCHOR_RE = re.compile(r'id="(patch-\d{4}-\d{2}-\d{2})"')

# 오버워치 2 출시일 (2022-10-04) — 이 이전 데이터는 의미 없음
OW2_LAUNCH = date(2022, 10, 1)


def fetch(since: str | None = None) -> list[dict]:
    """월별 페이지를 순회하며 패치노트를 수집한다.

    Args:
        since: 이 날짜(YYYY-MM-DD)가 속한 달부터 수집. None이면 OW2 출시월부터.
               이미 수집된 데이터가 있을 때 최신 날짜를 전달하면 불필요한 요청을 줄일 수 있다.
               단, 한 달 전부터 시작해 최근 패치 누락을 방지한다.
    """
    if since:
        start = date.fromisoformat(since).replace(day=1)
        # 한 달 여유를 두어 경계 월 패치 누락 방지
        month = start.month - 1 or 12
        year = start.year if start.month > 1 else start.year - 1
        start = date(year, month, 1)
        start = max(start, OW2_LAUNCH)
    else:
        start = OW2_LAUNCH

    results = []
    today = date.today()
    year, month = start.year, start.month

    while (year, month) <= (today.year, today.month):
        results.extend(_fetch_month(year, month))
        month += 1
        if month > 12:
            year += 1
            month = 1

    return results


def _fetch_month(year: int, month: int) -> list[dict]:
    url = PAGE_URL.format(year=year, month=month)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            html = resp.read().decode("utf-8")
    except Exception:
        return []

    results = []
    for anchor_id in ANCHOR_RE.findall(html):
        date_str = anchor_id[len("patch-"):]  # "2025-01-08"
        try:
            d = date.fromisoformat(date_str)
        except ValueError:
            continue
        source = f"{BASE_URL}/ko-kr/news/patch-notes/live/{year}/{month:02d}#{anchor_id}"
        title = f"오버워치 2 패치 노트 - {d.year}년 {d.month}월 {d.day}일"
        slug = f"patch-notes-{date_str}"
        results.append({"title": title, "published_at": date_str, "source": source, "slug": slug})

    return results
