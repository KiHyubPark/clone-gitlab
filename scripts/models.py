"""SQLAlchemy 모델 — games, patch_notes 테이블"""
from datetime import date, datetime

from sqlalchemy import (
    BigInteger, Date, DateTime, Enum, ForeignKey, Index, String, Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Game(Base):
    __tablename__ = "games"

    slug: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    image: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(
        Enum("pc", "mobile", name="game_category"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )

    patch_notes: Mapped[list["PatchNote"]] = relationship(back_populates="game")


class PatchNote(Base):
    __tablename__ = "patch_notes"
    __table_args__ = (
        Index("uq_game_source", "game_slug", "source", unique=True, mysql_length={"source": 500}),
        Index("idx_game_date", "game_slug", "published_at"),
        Index("idx_date", "published_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    game_slug: Mapped[str] = mapped_column(
        String(100), ForeignKey("games.slug"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    published_at: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(1000), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )

    game: Mapped["Game"] = relationship(back_populates="patch_notes")
