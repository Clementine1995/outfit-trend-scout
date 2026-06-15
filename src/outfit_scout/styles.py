from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from outfit_scout.simple_yaml import load_simple_yaml


REQUIRED_STYLE_FIELDS = {
    "style_id",
    "name",
    "aliases",
    "parent_category",
    "core_items",
    "colors",
    "scenes",
    "body_fit",
    "risk_notes",
    "content_angles",
    "taobao_keywords",
}


@dataclass(frozen=True)
class Style:
    style_id: str
    name: str
    aliases: list[str]
    parent_category: str
    core_items: list[str]
    colors: list[str]
    scenes: list[str]
    body_fit: list[str]
    risk_notes: list[str]
    content_angles: list[str]
    taobao_keywords: list[str]


@dataclass(frozen=True)
class StyleLibrary:
    styles: list[Style]


def load_style_library(path: Path) -> StyleLibrary:
    if not path.exists():
        raise FileNotFoundError(f"Style library not found: {path}")

    data = load_simple_yaml(path)
    raw_styles = data.get("styles")
    if not isinstance(raw_styles, list):
        raise ValueError(f"Expected 'styles' list in {path}")

    styles = []
    seen_ids: set[str] = set()
    for index, raw_style in enumerate(raw_styles, start=1):
        missing = REQUIRED_STYLE_FIELDS - set(raw_style)
        if missing:
            missing_text = ", ".join(sorted(missing))
            raise ValueError(f"Style #{index} missing fields: {missing_text}")

        style_id = str(raw_style["style_id"])
        if style_id in seen_ids:
            raise ValueError(f"Duplicate style_id in {path}: {style_id}")
        seen_ids.add(style_id)

        styles.append(Style(**raw_style))

    return StyleLibrary(styles=styles)
