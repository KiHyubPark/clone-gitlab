"""DTO — 크롤러와 서비스 레이어 사이의 불변 데이터 전달 객체"""
from dataclasses import dataclass


@dataclass(frozen=True)
class PatchNoteEntry:
    title: str
    published_at: str          # "YYYY-MM-DD"
    source: str
    slug: str

    @classmethod
    def from_dict(cls, d: dict) -> "PatchNoteEntry":
        return cls(
            title=d["title"],
            published_at=d["published_at"],
            source=d["source"],
            slug=d["slug"],
        )

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "published_at": self.published_at,
            "source": self.source,
            "slug": self.slug,
        }
