from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import log10

from outfit_scout.models import TrendRecord
from outfit_scout.styles import Style, StyleLibrary


@dataclass(frozen=True)
class AnalyzedTrend:
    record: TrendRecord
    score: float
    matched_styles: list[str] = field(default_factory=list)
    matched_terms: list[str] = field(default_factory=list)
    missing_metrics: bool = False


@dataclass(frozen=True)
class StyleStat:
    style_id: str
    name: str
    count: int
    heat_score: float
    sample_titles: list[str]


def analyze_trends(records: list[TrendRecord], library: StyleLibrary) -> list[AnalyzedTrend]:
    analyzed = [_analyze_record(record, library) for record in records]
    return sorted(analyzed, key=lambda item: item.score, reverse=True)


def build_style_stats(analyzed: list[AnalyzedTrend], library: StyleLibrary) -> list[StyleStat]:
    style_names = {style.style_id: style.name for style in library.styles}
    buckets: dict[str, list[AnalyzedTrend]] = {}
    for item in analyzed:
        for style_id in item.matched_styles:
            buckets.setdefault(style_id, []).append(item)

    stats = []
    for style_id, items in buckets.items():
        stats.append(
            StyleStat(
                style_id=style_id,
                name=style_names.get(style_id, style_id),
                count=len(items),
                heat_score=round(sum(item.score for item in items), 2),
                sample_titles=[item.record.title for item in items[:3]],
            )
        )
    return sorted(stats, key=lambda item: (item.heat_score, item.count), reverse=True)


def _analyze_record(record: TrendRecord, library: StyleLibrary) -> AnalyzedTrend:
    matched_styles, matched_terms = _match_styles(record, library)
    metrics_score = _metrics_score(record)
    freshness_score = _freshness_score(record.created_at)
    style_score = min(30.0, len(matched_styles) * 12.0 + min(len(matched_terms), 6) * 2.0)
    missing_metrics = record.likes is None and record.favorites is None and record.comments is None
    score = round(metrics_score + freshness_score + style_score, 2)
    return AnalyzedTrend(
        record=record,
        score=score,
        matched_styles=matched_styles,
        matched_terms=matched_terms,
        missing_metrics=missing_metrics,
    )


def _match_styles(record: TrendRecord, library: StyleLibrary) -> tuple[list[str], list[str]]:
    text = " ".join(
        [
            record.keyword,
            record.title,
            " ".join(record.tags),
            record.cover_text or "",
        ]
    ).lower()
    matched_styles = []
    matched_terms = []
    for style in library.styles:
        terms = _style_terms(style)
        style_matches = [term for term in terms if term and term.lower() in text]
        if style_matches:
            matched_styles.append(style.style_id)
            matched_terms.extend(style_matches[:3])
    return matched_styles, _dedupe(matched_terms)


def _style_terms(style: Style) -> list[str]:
    return _dedupe([style.name, *style.aliases])


def _metrics_score(record: TrendRecord) -> float:
    favorites = _log_score(record.favorites, 24.0)
    comments = _log_score(record.comments, 18.0)
    likes = _log_score(record.likes, 12.0)
    return favorites + comments + likes


def _log_score(value: int | None, weight: float) -> float:
    if not value:
        return 0.0
    return min(weight, log10(value + 1) / 4 * weight)


def _freshness_score(created_at: str | None) -> float:
    if not created_at:
        return 0.0
    try:
        created = datetime.fromisoformat(created_at)
    except ValueError:
        return 0.0
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    age_hours = max(0.0, (datetime.now(timezone.utc) - created).total_seconds() / 3600)
    if age_hours <= 24:
        return 10.0
    if age_hours <= 72:
        return 7.0
    if age_hours <= 168:
        return 4.0
    return 1.0


def _dedupe(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result
