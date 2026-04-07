"""World of Warcraft 공식 사이트 크롤러 — /ko-kr/news?type=patch-notes

구조: HTML 내 <script>var model = {...}</script> 파싱
필드: blogList.blogs[].title, published (ISO), url (상대), slug
"""
import json
import re
import urllib.request

BASE_URL = "https://worldofwarcraft.blizzard.com"
LIST_URL = BASE_URL + "/ko-kr/news?type=patch-notes&page={page}"

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; patch-crawler/1.0)"}

MODEL_START_RE = re.compile(r'<script[^>]*id=["\']model["\'][^>]*>\s*model\s*=\s*\{')


def _fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _extract_model_json(html: str) -> dict | None:
    """<script id="model">model = {...}</script> 에서 JSON 추출 (브레이스 카운터 방식)."""
    m = MODEL_START_RE.search(html)
    if not m:
        return None
    start = m.end() - 1  # { 위치
    depth = 0
    for i in range(start, len(html)):
        if html[i] == "{":
            depth += 1
        elif html[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(html[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def _parse_blogs(html: str) -> list[dict]:
    model = _extract_model_json(html)
    if not model:
        return []
    return model.get("blogList", {}).get("blogs", [])


def fetch(since: str | None = None) -> list[dict]:
    results = []

    for page in range(1, 20):
        html = _fetch(LIST_URL.format(page=page))
        blogs = _parse_blogs(html)
        if not blogs:
            break

        for item in blogs:
            published = item.get("published", "")
            date_str = published[:10] if published else None
            if not date_str:
                continue

            if since and date_str <= since:
                return results

            source = BASE_URL + "/ko-kr" + item.get("url", "")
            slug = item.get("slug") or str(item.get("id", ""))

            results.append({
                "title": item.get("title", ""),
                "published_at": date_str,
                "source": source,
                "slug": slug,
            })

        if len(blogs) < 10:
            break

    return results
