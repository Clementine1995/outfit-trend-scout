from __future__ import annotations

import ast
from pathlib import Path
from typing import Any


def load_simple_yaml(path: Path) -> dict[str, Any]:
    """Load the small YAML subset used by this project's config files."""
    data: dict[str, Any] = {}
    current_list: list[dict[str, Any]] | None = None
    current_item: dict[str, Any] | None = None

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if not line.startswith(" ") and stripped.endswith(":"):
            key = stripped[:-1]
            data[key] = []
            current_list = data[key]
            current_item = None
            continue

        if stripped.startswith("- "):
            if current_list is None:
                raise ValueError(f"List item found before a list key in {path}: {line}")
            current_item = {}
            current_list.append(current_item)
            remainder = stripped[2:]
            if remainder:
                key, value = _split_key_value(remainder, path)
                current_item[key] = _parse_value(value)
            continue

        if current_item is not None and ":" in stripped:
            key, value = _split_key_value(stripped, path)
            current_item[key] = _parse_value(value)
            continue

        raise ValueError(f"Unsupported YAML line in {path}: {line}")

    return data


def _split_key_value(text: str, path: Path) -> tuple[str, str]:
    if ":" not in text:
        raise ValueError(f"Expected key/value pair in {path}: {text}")
    key, value = text.split(":", 1)
    return key.strip(), value.strip()


def _parse_value(value: str) -> Any:
    if value.startswith("[") or value.startswith('"') or value.startswith("'"):
        return ast.literal_eval(value)
    if value in {"true", "false"}:
        return value == "true"
    if value.isdigit():
        return int(value)
    return value
