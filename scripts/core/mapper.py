"""Mapper — DTO <-> Entity 변환"""
from datetime import date

from core.dto import PatchNoteEntry
from core.models import PatchNote


def to_entity(entry: PatchNoteEntry, game_slug: str) -> PatchNote:
    y, m, d = entry.date.split("-")
    return PatchNote(
        game_slug=game_slug,
        title=entry.title,
        published_at=date(int(y), int(m), int(d)),
        source=entry.url,
        slug=entry.slug,
    )


def to_dto(entity: PatchNote) -> PatchNoteEntry:
    return PatchNoteEntry(
        title=entity.title,
        date=entity.published_at.isoformat(),
        url=entity.source,
        slug=entity.slug,
    )


def to_dict(entity: PatchNote) -> dict:
    """JSON 내보내기용 dict 변환"""
    return {
        "title": entity.title,
        "date": entity.published_at.isoformat(),
        "url": entity.source,
        "slug": entity.slug,
    }
