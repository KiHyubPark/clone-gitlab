"""Mapper — DTO <-> Entity 변환"""
from datetime import date

from core.dto import PatchNoteEntry
from core.models import PatchNote


def to_entity(entry: PatchNoteEntry, game_slug: str) -> PatchNote:
    y, m, d = entry.published_at.split("-")
    return PatchNote(
        game_slug=game_slug,
        title=entry.title,
        published_at=date(int(y), int(m), int(d)),
        source=entry.source,
        slug=entry.slug,
    )


def to_dto(entity: PatchNote) -> PatchNoteEntry:
    return PatchNoteEntry(
        title=entity.title,
        published_at=entity.published_at.isoformat(),
        source=entity.source,
        slug=entity.slug,
    )


def to_dict(entity: PatchNote) -> dict:
    """JSON 내보내기용 dict 변환"""
    return {
        "title": entity.title,
        "published_at": entity.published_at.isoformat(),
        "source": entity.source,
        "slug": entity.slug,
    }
