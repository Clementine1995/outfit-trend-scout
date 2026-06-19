from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TrendRecord:
    platform: str
    keyword: str
    note_id: str
    url: str
    title: str
    author: str | None = None
    publish_time: str | None = None
    likes: int | None = None
    favorites: int | None = None
    comments: int | None = None
    tags: list[str] = field(default_factory=list)
    cover_text: str | None = None
    cover_url: str | None = None
    image_count: int | None = None
    image_descriptions: list[str] = field(default_factory=list)
    comment_samples: list[str] = field(default_factory=list)
    unavailable_reason: str | None = None
    created_at: str | None = None


@dataclass(frozen=True)
class CollectionResult:
    records: list[TrendRecord]
    unavailable_reason: str | None = None


@dataclass(frozen=True)
class InspirationRecord:
    inspiration_id: str
    platform: str
    source: str
    title: str
    style: str
    scene: str
    formula: str
    categories: list[str] = field(default_factory=list)
    colors: list[str] = field(default_factory=list)
    priority: int = 2
    notes: str = ""
    boundary: str = "internal reference only; do not reuse platform images as publishable material"
    created_at: str | None = None
