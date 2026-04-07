"""승리의 여신: NIKKE 크롤러 — playerinfinite.com CMS API

API: POST na-community.playerinfinite.com/.../GetContentByLabel
인증: 헤더 x-gameid=16, x-language=ko, x-areaid=na
페이지네이션: offset / get_num 파라미터
"""
import json
import re
import urllib.request
from datetime import datetime, timezone

API_URL = "https://na-community.playerinfinite.com/api/gpts.information_feeds_svr.InformationFeedsSvr/GetContentByLabel"
WEB_URL = "https://nikke-kr.com/newsdetail.html?content_id={content_id}&sid=892&col_name=%EA%B3%B5%EC%A7%80%EC%82%AC%ED%95%AD"

HEADERS = {
    "content-type": "application/json;charset=utf-8",
    "x-areaid": "na",
    "x-source": "pc_web",
    "x-language": "ko",
    "x-gameid": "16",
    "user-agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)",
    "referer": "https://nikke-kr.com/",
}

# 패치노트 관련 키워드 (업데이트/패치 공지만 수집)
PATCH_KEYWORDS = ["업데이트", "패치", "점검"]

SLUG_CLEAN_RE = re.compile(r'[^\w가-힣a-zA-Z0-9]+')


def _fetch_page(offset: int, get_num: int = 20) -> dict:
    body = json.dumps({
        "language": ["ko"],
        "gameid": "16",
        "offset": offset,
        "get_num": get_num,
        "ext_info_type_list": [0, 1, 2],
        "secondary_label_id": 892,
        "primary_label_id": 309,
    }).encode()
    req = urllib.request.Request(API_URL, data=body, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def _to_slug(title: str, content_id: str) -> str:
    slug = SLUG_CLEAN_RE.sub("-", title.strip()).strip("-")
    return slug[:60] or f"notice-{content_id[:8]}"


def fetch(since: str | None = None) -> list[dict]:
    results = []
    offset = 0

    while True:
        data = _fetch_page(offset)
        items = data.get("data", {}).get("info_content", [])
        if not items:
            break

        for item in items:
            title = item.get("title", "").strip()
            if not any(kw in title for kw in PATCH_KEYWORDS):
                continue

            ts = item.get("pub_timestamp")
            if not ts:
                continue
            date_str = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")

            if since and date_str <= since:
                return results

            content_id = item.get("content_id", "")
            source = WEB_URL.format(content_id=content_id)
            slug = _to_slug(title, content_id)

            results.append({
                "title": title,
                "published_at": date_str,
                "source": source,
                "slug": slug,
            })

        total = data.get("data", {}).get("total_num", 0)
        offset += len(items)
        if offset >= total:
            break

    return results
