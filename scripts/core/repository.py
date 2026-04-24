"""Repository — DB CRUD 연산"""
import json
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from core.models import Game, PatchNote
from core import mapper


def ensure_game_exists(session: Session, slug: str, name: str, image: str, category: str) -> None:
    """games 테이블에 해당 slug가 없으면 INSERT. 이미 있으면 무시."""
    stmt = mysql_insert(Game).values(
        slug=slug,
        name=name,
        image=image,
        category=category,
    ).prefix_with("IGNORE")
    session.execute(stmt)
    session.commit()


def upsert_batch(session: Session, game_slug: str, entities: list[PatchNote]) -> int:
    """배치 INSERT, 중복(game_slug + source)은 무시. 삽입된 행 수 반환."""
    if not entities:
        return 0

    values = [
        {
            "game_slug": e.game_slug,
            "title": e.title,
            "published_at": e.published_at,
            "source": e.source,
            "slug": e.slug,
        }
        for e in entities
    ]

    stmt = mysql_insert(PatchNote).prefix_with("IGNORE").values(values)
    result = session.execute(stmt)
    session.commit()
    return result.rowcount


def find_by_game(
    session: Session,
    game_slug: str,
    since: date | None = None,
) -> list[PatchNote]:
    """게임별 패치노트 조회. since가 있으면 해당 날짜 이후만."""
    stmt = (
        select(PatchNote)
        .where(PatchNote.game_slug == game_slug)
    )
    if since:
        stmt = stmt.where(PatchNote.published_at >= since)
    stmt = stmt.order_by(PatchNote.published_at)
    return list(session.scalars(stmt))


def get_latest_date(session: Session, game_slug: str) -> str | None:
    """해당 게임의 가장 최근 published_at을 'YYYY-MM-DD' 문자열로 반환."""
    stmt = (
        select(PatchNote.published_at)
        .where(PatchNote.game_slug == game_slug)
        .order_by(PatchNote.published_at.desc())
        .limit(1)
    )
    row = session.scalar(stmt)
    return row.isoformat() if row else None


def get_existing_sources(session: Session, game_slug: str) -> set[str]:
    """해당 게임의 모든 source URL 집합 반환 (중복 체크용)."""
    stmt = select(PatchNote.source).where(PatchNote.game_slug == game_slug)
    return {url.rstrip("/") for url in session.scalars(stmt)}


def get_existing_slugs(session: Session, game_slug: str) -> set[str]:
    """해당 게임의 모든 slug 집합 반환 (slug 충돌 체크용)."""
    stmt = select(PatchNote.slug).where(PatchNote.game_slug == game_slug)
    return set(session.scalars(stmt))


def export_json(session: Session, game_slug: str, data_dir: Path) -> None:
    """DB에서 해당 게임 전체 데이터를 JSON 파일로 내보내기."""
    entries = find_by_game(session, game_slug)
    data = [mapper.to_dict(e) for e in entries]
    path = data_dir / f"{game_slug}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def export_games_json(session: Session, data_dir: Path) -> None:
    """games 테이블 전체를 games.json으로 내보내기."""
    rows = session.scalars(select(Game).order_by(Game.name)).all()
    data = [
        {"slug": g.slug, "name": g.name, "image": g.image, "category": g.category}
        for g in rows
    ]
    path = data_dir / "games.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
