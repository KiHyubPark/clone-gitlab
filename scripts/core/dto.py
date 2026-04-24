"""DTO — 크롤러와 서비스 레이어 사이의 불변 데이터 전달 객체"""
from dataclasses import dataclass


@dataclass(frozen=True)
class PatchNoteEntry:
    title: str
    date: str                  # "YYYY-MM-DD"
    url: str
    slug: str

    @classmethod
    def from_dict(cls, d: dict) -> "PatchNoteEntry":
        return cls(
            title=d["title"],
            date=d["date"],
            url=d["url"],
            slug=d["slug"],
        )

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "date": self.date,
            "url": self.url,
            "slug": self.slug,
        }
