from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from outfit_scout.models import TrendRecord


SCHEMA = """
CREATE TABLE IF NOT EXISTS trends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    keyword TEXT NOT NULL,
    note_id TEXT NOT NULL,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    author TEXT,
    publish_time TEXT,
    likes INTEGER,
    favorites INTEGER,
    comments INTEGER,
    tags TEXT NOT NULL DEFAULT '[]',
    cover_text TEXT,
    cover_url TEXT,
    image_count INTEGER,
    image_descriptions TEXT NOT NULL DEFAULT '[]',
    comment_samples TEXT NOT NULL DEFAULT '[]',
    unavailable_reason TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(platform, note_id)
);

CREATE INDEX IF NOT EXISTS idx_trends_keyword_created_at
ON trends(keyword, created_at);
"""


def init_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.executescript(SCHEMA)


def save_trends(db_path: Path, records: list[TrendRecord]) -> tuple[int, int]:
    init_database(db_path)
    inserted = 0
    updated = 0
    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            for record in records:
                existed = connection.execute(
                    "SELECT 1 FROM trends WHERE platform = ? AND note_id = ?",
                    (record.platform, record.note_id),
                ).fetchone()
                connection.execute(
                    """
                    INSERT INTO trends (
                        platform, keyword, note_id, url, title, author, publish_time,
                        likes, favorites, comments, tags, cover_text, cover_url,
                        image_count, image_descriptions, comment_samples,
                        unavailable_reason, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(platform, note_id) DO UPDATE SET
                        keyword = excluded.keyword,
                        url = excluded.url,
                        title = excluded.title,
                        author = excluded.author,
                        publish_time = excluded.publish_time,
                        likes = excluded.likes,
                        favorites = excluded.favorites,
                        comments = excluded.comments,
                        tags = excluded.tags,
                        cover_text = excluded.cover_text,
                        cover_url = excluded.cover_url,
                        image_count = excluded.image_count,
                        image_descriptions = excluded.image_descriptions,
                        comment_samples = excluded.comment_samples,
                        unavailable_reason = excluded.unavailable_reason,
                        created_at = excluded.created_at
                    """,
                    _record_to_row(record),
                )
                if existed:
                    updated += 1
                else:
                    inserted += 1
    return inserted, updated


def list_trends(db_path: Path, keyword: str | None = None, limit: int = 20) -> list[TrendRecord]:
    init_database(db_path)
    query = """
        SELECT platform, keyword, note_id, url, title, author, publish_time,
               likes, favorites, comments, tags, cover_text, cover_url,
               image_count, image_descriptions, comment_samples,
               unavailable_reason, created_at
        FROM trends
    """
    params: list[object] = []
    if keyword:
        query += " WHERE keyword = ?"
        params.append(keyword)
    query += " ORDER BY created_at DESC, id DESC LIMIT ?"
    params.append(limit)

    with closing(sqlite3.connect(db_path)) as connection:
        rows = connection.execute(query, params).fetchall()
    return [_row_to_record(row) for row in rows]


def list_recent_trends(db_path: Path, days: int = 7, limit: int = 200) -> list[TrendRecord]:
    init_database(db_path)
    since = datetime.now(timezone.utc) - timedelta(days=days)
    query = """
        SELECT platform, keyword, note_id, url, title, author, publish_time,
               likes, favorites, comments, tags, cover_text, cover_url,
               image_count, image_descriptions, comment_samples,
               unavailable_reason, created_at
        FROM trends
        WHERE created_at >= ?
        ORDER BY created_at DESC, id DESC
        LIMIT ?
    """
    with closing(sqlite3.connect(db_path)) as connection:
        rows = connection.execute(query, (since.isoformat(timespec="seconds"), limit)).fetchall()
    return [_row_to_record(row) for row in rows]


def _record_to_row(record: TrendRecord) -> tuple[object, ...]:
    return (
        record.platform,
        record.keyword,
        record.note_id,
        record.url,
        record.title,
        record.author,
        record.publish_time,
        record.likes,
        record.favorites,
        record.comments,
        json.dumps(record.tags, ensure_ascii=False),
        record.cover_text,
        record.cover_url,
        record.image_count,
        json.dumps(record.image_descriptions, ensure_ascii=False),
        json.dumps(record.comment_samples, ensure_ascii=False),
        record.unavailable_reason,
        record.created_at,
    )


def _row_to_record(row: tuple[object, ...]) -> TrendRecord:
    return TrendRecord(
        platform=str(row[0]),
        keyword=str(row[1]),
        note_id=str(row[2]),
        url=str(row[3]),
        title=str(row[4]),
        author=_optional_str(row[5]),
        publish_time=_optional_str(row[6]),
        likes=_optional_int(row[7]),
        favorites=_optional_int(row[8]),
        comments=_optional_int(row[9]),
        tags=json.loads(str(row[10])),
        cover_text=_optional_str(row[11]),
        cover_url=_optional_str(row[12]),
        image_count=_optional_int(row[13]),
        image_descriptions=json.loads(str(row[14])),
        comment_samples=json.loads(str(row[15])),
        unavailable_reason=_optional_str(row[16]),
        created_at=_optional_str(row[17]),
    )


def _optional_str(value: object) -> str | None:
    return None if value is None else str(value)


def _optional_int(value: object) -> int | None:
    return None if value is None else int(value)
