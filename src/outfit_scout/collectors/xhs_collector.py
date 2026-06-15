from __future__ import annotations

import html
import json
import re
import time
from datetime import datetime, timezone
from hashlib import sha1
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlparse
from urllib.request import Request, urlopen

from outfit_scout.models import CollectionResult, TrendRecord


SEARCH_URL = "https://www.xiaohongshu.com/search_result?keyword={keyword}&source=web_search_result_notes"
DEFAULT_TIMEOUT_SECONDS = 15


def collect_xhs_keyword(keyword: str, limit: int = 20) -> CollectionResult:
    url = SEARCH_URL.format(keyword=quote(keyword))
    try:
        body = _fetch_text(url)
    except HTTPError as error:
        reason = f"non-login request failed: HTTP {error.code}"
        return CollectionResult(records=[], unavailable_reason=reason)
    except URLError as error:
        return CollectionResult(records=[], unavailable_reason=f"network unavailable: {error.reason}")
    except TimeoutError:
        return CollectionResult(records=[], unavailable_reason="network timeout")

    records = parse_xhs_search_html(body, keyword=keyword, limit=limit)
    if records:
        return CollectionResult(records=records)

    reason = _detect_unavailable_reason(body)
    return CollectionResult(records=[], unavailable_reason=reason)


def collect_xhs_manual_urls(urls: list[str], keyword: str, title: str | None = None) -> CollectionResult:
    created_at = _utc_now()
    records = []
    for index, url in enumerate(urls, start=1):
        normalized_url = url.strip()
        if not normalized_url:
            continue
        note_id = _note_id_from_url(normalized_url) or stable_note_id(normalized_url)
        record_title = title if title and len(urls) == 1 else title or f"Manual XHS note {index}"
        records.append(
            TrendRecord(
                platform="xhs",
                keyword=keyword,
                note_id=note_id,
                url=normalized_url,
                title=record_title,
                unavailable_reason="manual link fallback; non-login keyword search did not expose metadata",
                created_at=created_at,
            )
        )
    return CollectionResult(records=records)


def parse_xhs_search_html(body: str, keyword: str, limit: int = 20) -> list[TrendRecord]:
    created_at = _utc_now()
    records = _parse_next_data(body, keyword, created_at)
    if not records:
        records = _parse_note_links(body, keyword, created_at)
    return records[:limit]


def _fetch_text(url: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    with urlopen(request, timeout=DEFAULT_TIMEOUT_SECONDS) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def _parse_next_data(body: str, keyword: str, created_at: str) -> list[TrendRecord]:
    match = re.search(
        r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        body,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if not match:
        return []

    try:
        payload = json.loads(html.unescape(match.group(1)))
    except json.JSONDecodeError:
        return []

    notes: list[dict[str, Any]] = []
    _collect_note_like_objects(payload, notes)
    return _records_from_note_objects(notes, keyword, created_at)


def _collect_note_like_objects(value: Any, notes: list[dict[str, Any]]) -> None:
    if isinstance(value, dict):
        if _looks_like_note(value):
            notes.append(value)
        for nested in value.values():
            _collect_note_like_objects(nested, notes)
    elif isinstance(value, list):
        for item in value:
            _collect_note_like_objects(item, notes)


def _looks_like_note(value: dict[str, Any]) -> bool:
    keys = set(value)
    has_id = bool(keys & {"noteId", "note_id", "id", "noteCard"})
    has_title = bool(keys & {"title", "displayTitle", "desc"})
    return has_id and has_title


def _records_from_note_objects(notes: list[dict[str, Any]], keyword: str, created_at: str) -> list[TrendRecord]:
    records: list[TrendRecord] = []
    seen_ids: set[str] = set()
    for note in notes:
        normalized = _normalize_note(note)
        note_id = normalized.get("note_id")
        title = normalized.get("title")
        if not note_id or not title or note_id in seen_ids:
            continue
        seen_ids.add(note_id)
        records.append(
            TrendRecord(
                platform="xhs",
                keyword=keyword,
                note_id=note_id,
                url=urljoin("https://www.xiaohongshu.com", f"/explore/{note_id}"),
                title=title,
                author=normalized.get("author"),
                likes=_to_int(normalized.get("likes")),
                favorites=_to_int(normalized.get("favorites")),
                comments=_to_int(normalized.get("comments")),
                tags=_extract_tags(title),
                cover_text=None,
                cover_url=normalized.get("cover_url"),
                image_count=_to_int(normalized.get("image_count")),
                unavailable_reason=_metrics_unavailable_reason(normalized),
                created_at=created_at,
            )
        )
    return records


def _normalize_note(note: dict[str, Any]) -> dict[str, Any]:
    note_card = note.get("noteCard") if isinstance(note.get("noteCard"), dict) else {}
    user = note.get("user") or note_card.get("user") or {}
    cover = note.get("cover") or note_card.get("cover") or {}
    interact = note.get("interactInfo") or note_card.get("interactInfo") or {}
    image_list = note.get("imageList") or note_card.get("imageList") or []

    return {
        "note_id": note.get("noteId") or note.get("note_id") or note.get("id") or note_card.get("noteId"),
        "title": note.get("displayTitle") or note.get("title") or note_card.get("displayTitle") or note_card.get("title"),
        "author": user.get("nickname") if isinstance(user, dict) else None,
        "likes": interact.get("likedCount") if isinstance(interact, dict) else None,
        "favorites": interact.get("collectedCount") if isinstance(interact, dict) else None,
        "comments": interact.get("commentCount") if isinstance(interact, dict) else None,
        "cover_url": (cover.get("url") or cover.get("fileId")) if isinstance(cover, dict) else None,
        "image_count": len(image_list) if isinstance(image_list, list) and image_list else None,
    }


def _parse_note_links(body: str, keyword: str, created_at: str) -> list[TrendRecord]:
    records: list[TrendRecord] = []
    seen_ids: set[str] = set()
    for match in re.finditer(r'href=["\'](?P<url>/explore/(?P<id>[0-9a-zA-Z]+)[^"\']*)["\']', body):
        note_id = match.group("id")
        if note_id in seen_ids:
            continue
        seen_ids.add(note_id)
        records.append(
            TrendRecord(
                platform="xhs",
                keyword=keyword,
                note_id=note_id,
                url=urljoin("https://www.xiaohongshu.com", match.group("url")),
                title=f"{keyword} search result {len(records) + 1}",
                tags=_extract_tags(keyword),
                unavailable_reason="title/cover/metrics not visible in non-login HTML",
                created_at=created_at,
            )
        )
    return records


def _detect_unavailable_reason(body: str) -> str:
    lowered = body.lower()
    if "login" in lowered or "登录" in body:
        return "non-login request did not expose search results; login may be required"
    if "验证码" in body or "captcha" in lowered:
        return "non-login request was blocked by captcha/risk control"
    return "non-login request returned no parseable note results"


def _metrics_unavailable_reason(note: dict[str, Any]) -> str | None:
    if note.get("likes") is None and note.get("favorites") is None and note.get("comments") is None:
        return "interaction metrics not visible in non-login response"
    return None


def _extract_tags(text: str) -> list[str]:
    return [tag.strip() for tag in re.findall(r"#([^#\s]+)", text)]


def _to_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "")
        if cleaned.endswith("万"):
            try:
                return int(float(cleaned[:-1]) * 10000)
            except ValueError:
                return None
        if cleaned.isdigit():
            return int(cleaned)
    return None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stable_note_id(url: str) -> str:
    return sha1(url.encode("utf-8")).hexdigest()[:16]


def _note_id_from_url(url: str) -> str | None:
    parsed = urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    for marker in ("explore", "discovery", "item"):
        if marker in parts:
            index = parts.index(marker)
            if index + 1 < len(parts):
                return parts[index + 1]
    return None
