"""Steam News API 크롤러 — 엘든링, Slay the Spire 2"""
import json
import re
import urllib.request
from datetime import datetime, timezone

API_URL = "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
BATCH_SIZE = 100


def fetch(appid: str, known_slugs: set[str] | None = None) -> list[dict]:
    """Steam News API를 배치로 페이징하여 전체 패치노트를 수집한다.

    Args:
        appid: Steam 앱 ID
        known_slugs: 이미 수집된 slug 집합. 배치 내 모든 항목이 포함되면 조기 종료.
    """
    results: list[dict] = []
    enddate: int | None = None

    while True:
        items = _fetch_batch(appid, enddate)
        if not items:
            break

        batch = [_convert(item) for item in items]
        results.extend(batch)

        # 모든 항목이 이미 알려진 slug면 더 이상 오래된 데이터 불필요
        if known_slugs and all(e["slug"] in known_slugs for e in batch):
            break

        if len(items) < BATCH_SIZE:
            break  # 마지막 배치

        # 다음 배치: 현재 배치에서 가장 오래된 timestamp 이전부터
        enddate = min(item["date"] for item in items) - 1

    return results


def _fetch_batch(appid: str, enddate: int | None) -> list:
    params = f"appid={appid}&tags=patchnotes&count={BATCH_SIZE}"
    if enddate:
        params += f"&enddate={enddate}"
    url = f"{API_URL}?{params}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read())
    return data.get("appnews", {}).get("newsitems", [])


def _convert(item: dict) -> dict:
    published_at = datetime.fromtimestamp(
        item["date"], tz=timezone.utc
    ).strftime("%Y-%m-%d")
    title = item.get("title", "")
    return {
        "title": title,
        "published_at": published_at,
        "source": item.get("url", ""),
        "slug": _to_slug(title),
    }


def _to_slug(title: str) -> str:
    s = title.lower()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"\s+", "-", s.strip())
    s = re.sub(r"-+", "-", s)
    return s.strip("-")
