from __future__ import annotations

import csv
import struct
from datetime import datetime, timezone
from pathlib import Path

from outfit_scout.models import InspirationRecord
from outfit_scout.products import REQUIRED_CATEGORIES


INSPIRATION_FIELDS = [
    "inspiration_id",
    "platform",
    "source",
    "title",
    "style",
    "scene",
    "formula",
    "categories",
    "colors",
    "priority",
    "notes",
    "boundary",
    "created_at",
]

VALID_INSPIRATION_PLATFORMS = ["xhs", "douyin", "instagram", "taobao", "weibo", "pinterest"]
PRIORITY_PLATFORMS = ["xhs", "douyin", "instagram"]
DEFAULT_BOUNDARY = (
    "internal reference only; platform images may be used for outfit analysis, "
    "item detection, and reference crops, but not as publishable material"
)


def load_inspirations(path: Path) -> list[InspirationRecord]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return [_row_to_inspiration(row) for row in reader]


def add_inspiration(
    path: Path,
    *,
    platform: str,
    source: str,
    title: str,
    style: str,
    scene: str,
    formula: str,
    categories: list[str],
    colors: list[str] | None = None,
    priority: int | None = None,
    notes: str = "",
    boundary: str = DEFAULT_BOUNDARY,
    inspiration_id: str | None = None,
) -> InspirationRecord:
    platform = _normalize_platform(platform)
    categories = _normalize_categories(categories)
    colors = colors or []
    records = load_inspirations(path)
    record = InspirationRecord(
        inspiration_id=inspiration_id or _next_inspiration_id(records, platform),
        platform=platform,
        source=source.strip(),
        title=title.strip(),
        style=style.strip(),
        scene=scene.strip(),
        formula=formula.strip(),
        categories=categories,
        colors=[color.strip() for color in colors if color.strip()],
        priority=priority if priority is not None else _default_priority(platform),
        notes=notes.strip(),
        boundary=boundary.strip() or DEFAULT_BOUNDARY,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    _validate_record(record)
    records.append(record)
    _write_inspirations(path, records)
    return record


def formula_summary(records: list[InspirationRecord]) -> list[tuple[str, int, list[InspirationRecord]]]:
    grouped: dict[str, list[InspirationRecord]] = {}
    for record in records:
        grouped.setdefault(record.formula, []).append(record)
    return sorted(
        ((formula, len(items), sorted(items, key=lambda item: (item.priority, item.created_at or ""))) for formula, items in grouped.items()),
        key=lambda item: (-item[1], item[2][0].priority, item[0].lower()),
    )


def write_image_inspection_brief(
    *,
    image_path: Path,
    output_path: Path,
    inspiration_id: str,
    title: str,
    style: str,
    scene: str,
    formula: str,
    items: dict[str, str],
    keywords: dict[str, list[str]],
    crops: dict[str, tuple[int, int, int, int]],
    notes: str = "",
) -> Path:
    if not image_path.exists():
        raise FileNotFoundError(f"Inspiration image not found: {image_path}")
    dimensions = _image_dimensions(image_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        _render_image_inspection_brief(
            image_path=image_path,
            dimensions=dimensions,
            inspiration_id=inspiration_id,
            title=title,
            style=style,
            scene=scene,
            formula=formula,
            items=items,
            keywords=keywords,
            crops=crops,
            notes=notes,
        ),
        encoding="utf-8",
    )
    return output_path


def _row_to_inspiration(row: dict[str, str]) -> InspirationRecord:
    return InspirationRecord(
        inspiration_id=(row.get("inspiration_id") or "").strip(),
        platform=(row.get("platform") or "").strip(),
        source=(row.get("source") or "").strip(),
        title=(row.get("title") or "").strip(),
        style=(row.get("style") or "").strip(),
        scene=(row.get("scene") or "").strip(),
        formula=(row.get("formula") or "").strip(),
        categories=_split_list(row.get("categories") or ""),
        colors=_split_list(row.get("colors") or ""),
        priority=int(row.get("priority") or 2),
        notes=(row.get("notes") or "").strip(),
        boundary=(row.get("boundary") or DEFAULT_BOUNDARY).strip(),
        created_at=(row.get("created_at") or "").strip() or None,
    )


def _render_image_inspection_brief(
    *,
    image_path: Path,
    dimensions: tuple[int, int] | None,
    inspiration_id: str,
    title: str,
    style: str,
    scene: str,
    formula: str,
    items: dict[str, str],
    keywords: dict[str, list[str]],
    crops: dict[str, tuple[int, int, int, int]],
    notes: str,
) -> str:
    dimension_text = f"{dimensions[0]}x{dimensions[1]}" if dimensions else "unknown"
    categories = [category for category in REQUIRED_CATEGORIES if category in items or category in keywords or category in crops]
    if not categories:
        categories = list(REQUIRED_CATEGORIES)

    sections = []
    for category in categories:
        item = items.get(category, "TODO: identify item type and silhouette")
        keyword_lines = keywords.get(category, [])
        crop = crops.get(category)
        crop_text = f"{crop[0]},{crop[1]},{crop[2]},{crop[3]}" if crop else "TODO"
        rendered_keywords = "\n".join(f"  - {keyword}" for keyword in keyword_lines) if keyword_lines else "  - TODO"
        sections.append(
            f"""### {category}

- Item: {item}
- Exact product: unknown
- Confidence: manual review required
- Crop box: `{crop_text}`
- Search keywords:
{rendered_keywords}
- Material status: TODO check local owned/authorized material.
"""
        )

    return f"""# {inspiration_id} Shopping Brief

Source image:

- `{image_path.as_posix()}`
- Dimensions: {dimension_text}

Boundary:

- Internal reference only.
- Use this image to identify outfit structure, item categories, visual
  attributes, search keywords, and reference crop boxes.
- Do not use the source image or crops as publishable product material unless
  rights are confirmed separately.

## Summary

- Title: {title or "TODO"}
- Style: {style or "TODO"}
- Scene: {scene or "TODO"}
- Formula: {formula or "TODO"}

## Item Checklist

{''.join(sections)}
## Notes

{notes or "TODO"}

## Next Actions

1. Use the search keywords to find similar items on Taobao or other shops.
2. Confirm rights or use self-owned photos before adding material rows.
3. Add confirmed materials with `materials add-local-image`.
4. Render a local board only from owned, authorized, licensed, or usable rows.
"""


def _image_dimensions(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as handle:
        signature = handle.read(24)
        if signature.startswith(b"\x89PNG\r\n\x1a\n"):
            return struct.unpack(">II", signature[16:24])
        if signature[:2] == b"\xff\xd8":
            handle.seek(2)
            while True:
                marker_start = handle.read(1)
                if not marker_start:
                    return None
                if marker_start != b"\xff":
                    continue
                marker = handle.read(1)
                while marker == b"\xff":
                    marker = handle.read(1)
                if marker in {b"\xc0", b"\xc1", b"\xc2", b"\xc3", b"\xc5", b"\xc6", b"\xc7", b"\xc9", b"\xca", b"\xcb", b"\xcd", b"\xce", b"\xcf"}:
                    length = struct.unpack(">H", handle.read(2))[0]
                    data = handle.read(length - 2)
                    height, width = struct.unpack(">HH", data[1:5])
                    return width, height
                length_bytes = handle.read(2)
                if len(length_bytes) != 2:
                    return None
                length = struct.unpack(">H", length_bytes)[0]
                handle.seek(length - 2, 1)
    return None


def _write_inspirations(path: Path, records: list[InspirationRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=INSPIRATION_FIELDS)
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    "inspiration_id": record.inspiration_id,
                    "platform": record.platform,
                    "source": record.source,
                    "title": record.title,
                    "style": record.style,
                    "scene": record.scene,
                    "formula": record.formula,
                    "categories": "|".join(record.categories),
                    "colors": "|".join(record.colors),
                    "priority": record.priority,
                    "notes": record.notes,
                    "boundary": record.boundary,
                    "created_at": record.created_at or "",
                }
            )


def _validate_record(record: InspirationRecord) -> None:
    if not record.source:
        raise ValueError("--source is required")
    if not record.title:
        raise ValueError("--title is required")
    if not record.style:
        raise ValueError("--style is required")
    if not record.scene:
        raise ValueError("--scene is required")
    if not record.formula:
        raise ValueError("--formula is required")
    if not record.categories:
        raise ValueError("--categories must include at least one category")
    if record.priority < 1 or record.priority > 5:
        raise ValueError("--priority must be between 1 and 5")


def _normalize_platform(platform: str) -> str:
    normalized = platform.strip().lower()
    aliases = {
        "xiaohongshu": "xhs",
        "redbook": "xhs",
        "red": "xhs",
        "tiktok-cn": "douyin",
        "ig": "instagram",
        "insta": "instagram",
        "ins": "instagram",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized not in VALID_INSPIRATION_PLATFORMS:
        allowed = ", ".join(VALID_INSPIRATION_PLATFORMS)
        raise ValueError(f"Invalid platform '{platform}'. Use one of: {allowed}")
    return normalized


def _normalize_categories(categories: list[str]) -> list[str]:
    normalized = []
    for category in categories:
        value = category.strip().lower()
        if not value:
            continue
        if value not in REQUIRED_CATEGORIES:
            allowed = ", ".join(REQUIRED_CATEGORIES)
            raise ValueError(f"Invalid category '{value}'. Use one of: {allowed}")
        if value not in normalized:
            normalized.append(value)
    return normalized


def _next_inspiration_id(records: list[InspirationRecord], platform: str) -> str:
    prefix = f"{platform}-"
    next_index = 1
    for record in records:
        if not record.inspiration_id.startswith(prefix):
            continue
        suffix = record.inspiration_id.removeprefix(prefix)
        if suffix.isdigit():
            next_index = max(next_index, int(suffix) + 1)
    return f"{platform}-{next_index:04d}"


def _default_priority(platform: str) -> int:
    return 1 if platform in PRIORITY_PLATFORMS else 2


def _split_list(value: str) -> list[str]:
    return [item.strip() for item in value.split("|") if item.strip()]
