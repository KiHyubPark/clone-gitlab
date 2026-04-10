"""Service — 크롤링 데이터 정제 및 저장 비즈니스 로직"""
from pathlib import Path

from sqlalchemy.orm import Session

from core.dto import PatchNoteEntry
from core import mapper
from core import repository


def _norm(url: str) -> str:
    return url.rstrip("/")


def _ensure_unique_slug(entry: PatchNoteEntry, existing_slugs: set[str]) -> PatchNoteEntry:
    """slug 충돌 시 -2, -3 ... 접미사를 부여한 새 DTO 반환."""
    if entry.slug not in existing_slugs:
        return entry
    n = 2
    while f"{entry.slug}-{n}" in existing_slugs:
        n += 1
    return PatchNoteEntry(
        title=entry.title,
        published_at=entry.published_at,
        source=entry.source,
        slug=f"{entry.slug}-{n}",
    )


def process_crawled_data(
    session: Session,
    game_slug: str,
    raw_entries: list[dict],
    since: str | None = None,
) -> int:
    """크롤링 결과를 정제(중복 제거 + slug 처리) 후 DB에 저장. 신규 항목 수 반환."""
    existing_sources = repository.get_existing_sources(session, game_slug)
    existing_slugs = repository.get_existing_slugs(session, game_slug)

    seen_sources = set(existing_sources)
    seen_slugs = set(existing_slugs)
    new_entities = []

    for raw in raw_entries:
        entry = PatchNoteEntry.from_dict(raw)

        if _norm(entry.source) in seen_sources:
            continue
        if since and entry.published_at < since:
            continue

        entry = _ensure_unique_slug(entry, seen_slugs)
        entity = mapper.to_entity(entry, game_slug)
        new_entities.append(entity)

        seen_sources.add(_norm(entry.source))
        seen_slugs.add(entry.slug)

    if not new_entities:
        return 0

    return repository.upsert_batch(session, game_slug, new_entities)


def process_and_export(
    session: Session,
    game_slug: str,
    raw_entries: list[dict],
    data_dir: Path,
    since: str | None = None,
) -> int:
    """크롤링 결과를 DB에 저장하고 JSON으로 내보내기."""
    count = process_crawled_data(session, game_slug, raw_entries, since)
    repository.export_json(session, game_slug, data_dir)
    return count
