from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import re
import shutil
from typing import Callable
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


USABLE_AUTH_STATUSES = {"usable", "authorized", "licensed", "own"}
VALID_AUTH_STATUSES = USABLE_AUTH_STATUSES | {"internal", "unknown"}
REQUIRED_CATEGORIES = ["top", "bottom", "shoes", "bag", "accessory"]
REQUIRED_PRODUCT_COLUMNS = {
    "product_id",
    "name",
    "category",
    "price",
    "image_path",
    "source",
    "authorization_status",
    "style_tags",
    "scene_tags",
    "colors",
    "notes",
}
OPTIONAL_PRODUCT_COLUMNS = {
    "crop_left_pct",
    "crop_top_pct",
    "crop_right_pct",
    "crop_bottom_pct",
    "padding_pct",
}
MAX_INTERNAL_IMAGE_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True)
class Product:
    product_id: str
    name: str
    category: str
    price: int | None
    image_path: str
    source: str
    authorization_status: str
    style_tags: list[str]
    scene_tags: list[str]
    colors: list[str]
    notes: str
    crop_left_pct: float = 0.0
    crop_top_pct: float = 0.0
    crop_right_pct: float = 0.0
    crop_bottom_pct: float = 0.0
    padding_pct: float = 0.0

    @property
    def publishable(self) -> bool:
        return self.authorization_status.lower() in USABLE_AUTH_STATUSES

    @property
    def demo(self) -> bool:
        return self.source.strip().lower() == "manual-demo" or "demo row" in self.notes.strip().lower()


@dataclass(frozen=True)
class ProductMatch:
    product: Product
    score: int
    reasons: list[str]


@dataclass(frozen=True)
class MaterialCheckIssue:
    level: str
    product_id: str
    field: str
    message: str


@dataclass(frozen=True)
class MaterialCheckReport:
    path: Path
    total_rows: int
    publishable_rows: int
    issues: list[MaterialCheckIssue]

    @property
    def error_count(self) -> int:
        return sum(1 for issue in self.issues if issue.level == "ERROR")

    @property
    def warn_count(self) -> int:
        return sum(1 for issue in self.issues if issue.level == "WARN")

    @property
    def ok_count(self) -> int:
        return sum(1 for issue in self.issues if issue.level == "OK")

    @property
    def has_errors(self) -> bool:
        return self.error_count > 0


@dataclass(frozen=True)
class InternalImageMaterial:
    product: Product
    image_bytes: int


@dataclass(frozen=True)
class LocalImageMaterial:
    product: Product
    image_bytes: int
    replaced_product_id: str | None = None


@dataclass(frozen=True)
class ShopHotImportResult:
    imported: list[InternalImageMaterial]
    skipped: list[str]


@dataclass(frozen=True)
class MaterialGap:
    category: str
    status: str
    matched_products: list[Product]
    suggestion: str


@dataclass(frozen=True)
class MaterialGapReport:
    style: str
    scene: str
    budget: int | None
    categories: list[str]
    gaps: list[MaterialGap]

    @property
    def ready(self) -> bool:
        return all(gap.status == "ready" for gap in self.gaps)


def load_product_library(path: Path) -> list[Product]:
    if not path.exists():
        raise FileNotFoundError(f"Product library not found: {path}")

    products = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_PRODUCT_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Product library missing columns: {', '.join(sorted(missing))}")
        for row in reader:
            if not row.get("product_id"):
                continue
            products.append(_row_to_product(row))
    return products


def validate_product_library(path: Path, project_root: Path | None = None) -> MaterialCheckReport:
    if not path.exists():
        raise FileNotFoundError(f"Product library not found: {path}")

    root = project_root or Path.cwd()
    issues: list[MaterialCheckIssue] = []
    total_rows = 0
    publishable_rows = 0
    seen_ids: set[str] = set()

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_PRODUCT_COLUMNS - set(reader.fieldnames or [])
        for column in sorted(missing):
            issues.append(MaterialCheckIssue("ERROR", "library", column, "Missing required column"))
        if missing:
            return MaterialCheckReport(path=path, total_rows=0, publishable_rows=0, issues=issues)

        for row_index, row in enumerate(reader, start=2):
            total_rows += 1
            product_id = row.get("product_id", "").strip() or f"row {row_index}"
            auth_status = row.get("authorization_status", "").strip().lower()
            if auth_status in USABLE_AUTH_STATUSES:
                publishable_rows += 1

            if not row.get("product_id", "").strip():
                issues.append(MaterialCheckIssue("ERROR", product_id, "product_id", "Missing product_id"))
            elif product_id in seen_ids:
                issues.append(MaterialCheckIssue("ERROR", product_id, "product_id", "Duplicate product_id"))
            seen_ids.add(product_id)

            _check_required_text(issues, row, product_id, "name")
            _check_category(issues, row, product_id)
            _check_price(issues, row, product_id)
            _check_image_path(issues, row, product_id, root)
            _check_auth_status(issues, row, product_id)
            _check_tags(issues, row, product_id, "style_tags")
            _check_tags(issues, row, product_id, "scene_tags")
            _check_image_adjustments(issues, row, product_id)
            _check_publishable_boundary(issues, product_id, auth_status)
            _check_demo_material_boundary(issues, row, product_id)

    if not issues:
        issues.append(MaterialCheckIssue("OK", "library", "-", "Product library is ready for publishable board matching"))
    return MaterialCheckReport(path=path, total_rows=total_rows, publishable_rows=publishable_rows, issues=issues)


def add_internal_image_material(
    product_library_path: Path,
    image_url: str,
    name: str,
    category: str,
    style_tags: list[str],
    scene_tags: list[str],
    price: int | None = None,
    colors: list[str] | None = None,
    product_id: str | None = None,
    source_url: str | None = None,
    material_dir: Path = Path("data/materials/internal"),
    project_root: Path | None = None,
    timeout_seconds: int = 20,
    fetcher: Callable[[str, int], tuple[bytes, str]] | None = None,
) -> InternalImageMaterial:
    if category not in REQUIRED_CATEGORIES:
        allowed = ", ".join(REQUIRED_CATEGORIES)
        raise ValueError(f"Invalid category '{category}'. Use one of: {allowed}")
    if not name.strip():
        raise ValueError("name must not be empty")
    if not style_tags:
        raise ValueError("style_tags must not be empty")
    if not scene_tags:
        raise ValueError("scene_tags must not be empty")

    root = project_root or Path.cwd()
    product_library_path = product_library_path if product_library_path.is_absolute() else root / product_library_path
    material_dir = material_dir if material_dir.is_absolute() else root / material_dir
    material_dir.mkdir(parents=True, exist_ok=True)

    existing_products = load_product_library(product_library_path)
    existing_ids = {product.product_id for product in existing_products}
    final_product_id = _unique_product_id(product_id or f"internal-{_slugify(name)}", existing_ids)

    downloader = fetcher or _download_image
    image_bytes, content_type = downloader(image_url, timeout_seconds)
    extension = _detect_image_extension(image_bytes, content_type, image_url)
    image_path = material_dir / f"{final_product_id}{extension}"
    image_path.write_bytes(image_bytes)

    relative_image_path = _relative_path_for_csv(image_path, root)
    product = Product(
        product_id=final_product_id,
        name=name.strip(),
        category=category,
        price=price,
        image_path=relative_image_path,
        source=source_url or image_url,
        authorization_status="internal",
        style_tags=style_tags,
        scene_tags=scene_tags,
        colors=colors or [],
        notes="Internal reference only; not for publishable board. Replace with own or authorized image before publishing.",
    )
    _append_product(product_library_path, product)
    return InternalImageMaterial(product=product, image_bytes=len(image_bytes))


def add_local_image_material(
    product_library_path: Path,
    source_image_path: Path,
    authorization_status: str,
    name: str | None = None,
    category: str | None = None,
    style_tags: list[str] | None = None,
    scene_tags: list[str] | None = None,
    price: int | None = None,
    colors: list[str] | None = None,
    product_id: str | None = None,
    source: str | None = None,
    notes: str | None = None,
    material_dir: Path = Path("data/materials/local"),
    replace_product_id: str | None = None,
    project_root: Path | None = None,
) -> LocalImageMaterial:
    status = authorization_status.strip().lower()
    if status not in VALID_AUTH_STATUSES:
        allowed = ", ".join(sorted(VALID_AUTH_STATUSES))
        raise ValueError(f"authorization_status must be one of: {allowed}")

    root = project_root or Path.cwd()
    path = product_library_path if product_library_path.is_absolute() else root / product_library_path
    source_image = source_image_path if source_image_path.is_absolute() else root / source_image_path
    if not source_image.exists():
        raise FileNotFoundError(f"Local image not found: {source_image_path}")
    if not source_image.is_file():
        raise ValueError(f"Local image path is not a file: {source_image_path}")

    products = load_product_library(path)
    existing_by_id = {product.product_id: product for product in products}
    replacement = None
    if replace_product_id:
        replacement = existing_by_id.get(replace_product_id)
        if replacement is None:
            raise ValueError(f"Product to replace not found: {replace_product_id}")

    final_name = (name or (replacement.name if replacement else "")).strip()
    final_category = (category or (replacement.category if replacement else "")).strip()
    final_style_tags = style_tags if style_tags is not None else (replacement.style_tags if replacement else [])
    final_scene_tags = scene_tags if scene_tags is not None else (replacement.scene_tags if replacement else [])
    final_price = price if price is not None else (replacement.price if replacement else None)
    final_colors = colors if colors is not None else (replacement.colors if replacement else [])

    if not final_name:
        raise ValueError("name is required when not replacing an existing product")
    if final_category not in REQUIRED_CATEGORIES:
        allowed = ", ".join(REQUIRED_CATEGORIES)
        raise ValueError(f"Invalid category '{final_category}'. Use one of: {allowed}")
    if not final_style_tags:
        raise ValueError("style_tags must not be empty")
    if not final_scene_tags:
        raise ValueError("scene_tags must not be empty")

    existing_ids = set(existing_by_id)
    if replacement:
        final_product_id = product_id.strip() if product_id else replacement.product_id
        if final_product_id != replacement.product_id and final_product_id in existing_ids:
            raise ValueError(f"product_id already exists: {final_product_id}")
    else:
        prefix = "internal" if status in {"internal", "unknown"} else status
        final_product_id = _unique_product_id(product_id or f"{prefix}-{_slugify(final_name)}", existing_ids)

    image_bytes = source_image.read_bytes()
    extension = _detect_image_extension(image_bytes, "", source_image.name)
    material_dir = material_dir if material_dir.is_absolute() else root / material_dir
    if status in {"internal", "unknown"} and material_dir.name == "local":
        material_dir = material_dir.parent / "internal"
    material_dir.mkdir(parents=True, exist_ok=True)
    target_image = material_dir / f"{final_product_id}{extension}"
    if source_image.resolve() != target_image.resolve():
        shutil.copyfile(source_image, target_image)

    relative_source = _relative_path_for_csv(source_image, root)
    relative_image_path = _relative_path_for_csv(target_image, root)
    source_note = (source or f"local:{relative_source}").strip()
    base_note = "Internal reference only; not for publishable board." if status in {"internal", "unknown"} else "Local owned or authorized material."
    final_notes = notes.strip() if notes else base_note
    if replacement:
        final_notes = f"{final_notes} Replaced {replacement.product_id}."

    product = Product(
        product_id=final_product_id,
        name=final_name,
        category=final_category,
        price=final_price,
        image_path=relative_image_path,
        source=source_note,
        authorization_status=status,
        style_tags=final_style_tags,
        scene_tags=final_scene_tags,
        colors=final_colors,
        notes=final_notes,
        crop_left_pct=replacement.crop_left_pct if replacement else 0.0,
        crop_top_pct=replacement.crop_top_pct if replacement else 0.0,
        crop_right_pct=replacement.crop_right_pct if replacement else 0.0,
        crop_bottom_pct=replacement.crop_bottom_pct if replacement else 0.0,
        padding_pct=replacement.padding_pct if replacement else 0.0,
    )
    if replacement:
        _replace_product_row(path, product)
    else:
        _append_product(path, product)
    return LocalImageMaterial(product=product, image_bytes=len(image_bytes), replaced_product_id=replace_product_id)


def import_internal_shop_hot_materials(
    product_library_path: Path,
    csv_path: Path,
    shop_name: str,
    default_style_tags: list[str],
    default_scene_tags: list[str],
    limit: int | None = None,
    material_dir: Path = Path("data/materials/internal"),
    project_root: Path | None = None,
    timeout_seconds: int = 20,
    fetcher: Callable[[str, int], tuple[bytes, str]] | None = None,
) -> ShopHotImportResult:
    if not csv_path.exists():
        raise FileNotFoundError(f"Shop hot product CSV not found: {csv_path}")
    if not shop_name.strip():
        raise ValueError("shop_name must not be empty")
    if not default_style_tags:
        raise ValueError("default_style_tags must not be empty")
    if not default_scene_tags:
        raise ValueError("default_scene_tags must not be empty")

    root = project_root or Path.cwd()
    imported: list[InternalImageMaterial] = []
    skipped: list[str] = []
    rows = _load_shop_hot_rows(csv_path)
    rows.sort(key=_shop_hot_sort_key)
    selected_rows = rows[:limit] if limit is not None else rows

    for row_index, row in selected_rows:
        name = _first_value(row, ["product_name", "name", "title"])
        image_url = _first_value(row, ["image_url", "image", "img_url", "pic_url"])
        category = _first_value(row, ["category"])
        if not name:
            skipped.append(f"row {row_index}: missing product_name")
            continue
        if not image_url:
            skipped.append(f"row {row_index}: missing image_url")
            continue
        if category not in REQUIRED_CATEGORIES:
            skipped.append(f"row {row_index}: invalid category '{category}'")
            continue

        style_tags = _split_tags(_first_value(row, ["style_tags"])) or default_style_tags
        scene_tags = _split_tags(_first_value(row, ["scene_tags"])) or default_scene_tags
        colors = _split_tags(_first_value(row, ["colors"]))
        price = _parse_price(_first_value(row, ["price"]))
        source_url = _first_value(row, ["product_url", "source_url", "url"]) or image_url
        hot_note = _format_hot_note(row)
        material = add_internal_image_material(
            product_library_path=product_library_path,
            image_url=image_url,
            name=name,
            category=category,
            style_tags=style_tags,
            scene_tags=scene_tags,
            price=price,
            colors=colors,
            product_id=f"internal-{_slugify(shop_name)}-{_slugify(name)}",
            source_url=source_url,
            material_dir=material_dir,
            project_root=root,
            timeout_seconds=timeout_seconds,
            fetcher=fetcher,
        )
        product = Product(
            product_id=material.product.product_id,
            name=material.product.name,
            category=material.product.category,
            price=material.product.price,
            image_path=material.product.image_path,
            source=material.product.source,
            authorization_status=material.product.authorization_status,
            style_tags=material.product.style_tags,
            scene_tags=material.product.scene_tags,
            colors=material.product.colors,
            notes=f"{material.product.notes} Shop: {shop_name.strip()}.{hot_note}",
            crop_left_pct=material.product.crop_left_pct,
            crop_top_pct=material.product.crop_top_pct,
            crop_right_pct=material.product.crop_right_pct,
            crop_bottom_pct=material.product.crop_bottom_pct,
            padding_pct=material.product.padding_pct,
        )
        _replace_product_row(product_library_path if product_library_path.is_absolute() else root / product_library_path, product)
        imported.append(InternalImageMaterial(product=product, image_bytes=material.image_bytes))

    return ShopHotImportResult(imported=imported, skipped=skipped)


def promote_material(
    product_library_path: Path,
    product_id: str,
    authorization_status: str,
    image_path: str | None = None,
    source: str | None = None,
    notes: str | None = None,
    project_root: Path | None = None,
) -> Product:
    status = authorization_status.strip().lower()
    if status not in USABLE_AUTH_STATUSES:
        allowed = ", ".join(sorted(USABLE_AUTH_STATUSES))
        raise ValueError(f"authorization_status must be publishable. Use one of: {allowed}")
    if not product_id.strip():
        raise ValueError("product_id must not be empty")

    root = project_root or Path.cwd()
    path = product_library_path if product_library_path.is_absolute() else root / product_library_path
    products = load_product_library(path)
    product = next((item for item in products if item.product_id == product_id), None)
    if product is None:
        raise ValueError(f"Product not found: {product_id}")

    final_image_path = image_path.strip() if image_path else product.image_path
    if image_path:
        resolved_image = Path(final_image_path)
        resolved_image = resolved_image if resolved_image.is_absolute() else root / resolved_image
        if not resolved_image.exists():
            raise FileNotFoundError(f"Replacement image_path not found: {image_path}")

    final_notes = product.notes
    if notes:
        final_notes = f"{final_notes} Promote note: {notes.strip()}" if final_notes else f"Promote note: {notes.strip()}"
    promoted = Product(
        product_id=product.product_id,
        name=product.name,
        category=product.category,
        price=product.price,
        image_path=final_image_path,
        source=source.strip() if source else product.source,
        authorization_status=status,
        style_tags=product.style_tags,
        scene_tags=product.scene_tags,
        colors=product.colors,
        notes=final_notes,
        crop_left_pct=product.crop_left_pct,
        crop_top_pct=product.crop_top_pct,
        crop_right_pct=product.crop_right_pct,
        crop_bottom_pct=product.crop_bottom_pct,
        padding_pct=product.padding_pct,
    )
    _replace_product_row(path, promoted)
    return promoted


def update_product_image_adjustments(
    product_library_path: Path,
    product_id: str,
    crop_left_pct: float,
    crop_top_pct: float,
    crop_right_pct: float,
    crop_bottom_pct: float,
    padding_pct: float,
    project_root: Path | None = None,
) -> Product:
    if not product_id.strip():
        raise ValueError("product_id must not be empty")
    _validate_adjustment_values(crop_left_pct, crop_top_pct, crop_right_pct, crop_bottom_pct, padding_pct)

    root = project_root or Path.cwd()
    path = product_library_path if product_library_path.is_absolute() else root / product_library_path
    products = load_product_library(path)
    product = next((item for item in products if item.product_id == product_id), None)
    if product is None:
        raise ValueError(f"Product not found: {product_id}")

    updated = Product(
        product_id=product.product_id,
        name=product.name,
        category=product.category,
        price=product.price,
        image_path=product.image_path,
        source=product.source,
        authorization_status=product.authorization_status,
        style_tags=product.style_tags,
        scene_tags=product.scene_tags,
        colors=product.colors,
        notes=product.notes,
        crop_left_pct=crop_left_pct,
        crop_top_pct=crop_top_pct,
        crop_right_pct=crop_right_pct,
        crop_bottom_pct=crop_bottom_pct,
        padding_pct=padding_pct,
    )
    _replace_product_row(path, updated)
    return updated


def match_products(
    products: list[Product],
    style: str,
    scene: str,
    budget: int | None = None,
    include_internal: bool = False,
    limit_per_category: int = 3,
) -> dict[str, list[ProductMatch]]:
    if limit_per_category <= 0:
        raise ValueError("limit_per_category must be greater than 0")

    buckets: dict[str, list[ProductMatch]] = {category: [] for category in REQUIRED_CATEGORIES}
    for product in products:
        if product.category not in buckets:
            continue
        if not include_internal and not product.publishable:
            continue
        match = _score_product(product, style, scene, budget)
        if match.score > 0:
            buckets[product.category].append(match)

    for category, matches in buckets.items():
        matches.sort(key=lambda item: (item.score, -(item.product.price or 0), item.product.name), reverse=True)
        buckets[category] = matches[:limit_per_category]
    return buckets


def find_material_gaps(
    products: list[Product],
    style: str,
    scene: str,
    budget: int | None = None,
    categories: list[str] | None = None,
) -> MaterialGapReport:
    selected_categories = categories or REQUIRED_CATEGORIES
    matches = match_products(products, style=style, scene=scene, budget=budget, include_internal=False, limit_per_category=5)
    gaps = []
    for category in selected_categories:
        category_matches = matches.get(category, [])
        real_matches = [match.product for match in category_matches if not match.product.demo]
        demo_matches = [match.product for match in category_matches if match.product.demo]
        if real_matches:
            status = "ready"
            matched_products = real_matches
            suggestion = "No action needed."
        elif demo_matches:
            status = "demo-only"
            matched_products = demo_matches
            suggestion = _add_local_image_suggestion(category, style, scene, replace_product_id=demo_matches[0].product_id)
        else:
            status = "missing"
            matched_products = []
            suggestion = _add_local_image_suggestion(category, style, scene)
        gaps.append(MaterialGap(category=category, status=status, matched_products=matched_products, suggestion=suggestion))
    return MaterialGapReport(style=style, scene=scene, budget=budget, categories=selected_categories, gaps=gaps)


def _download_image(url: str, timeout_seconds: int) -> tuple[bytes, str]:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http/https image URLs are supported")

    request = Request(
        url,
        headers={
            "User-Agent": "OutfitTrendScout/0.1 internal-reference-downloader",
            "Accept": "image/avif,image/webp,image/png,image/jpeg,image/gif,*/*;q=0.5",
        },
    )
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
            chunks = []
            total = 0
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_INTERNAL_IMAGE_BYTES:
                    raise ValueError(f"Image is larger than {MAX_INTERNAL_IMAGE_BYTES // (1024 * 1024)} MB")
                chunks.append(chunk)
    except URLError as exc:
        raise ValueError(f"Could not download image URL: {exc}") from exc

    data = b"".join(chunks)
    if not data:
        raise ValueError("Downloaded image is empty")
    return data, content_type


def _load_shop_hot_rows(path: Path) -> list[tuple[int, dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("Shop hot product CSV is empty")
        normalized_rows = []
        for row_index, row in enumerate(reader, start=2):
            normalized_rows.append((row_index, {key.strip().lower(): (value or "").strip() for key, value in row.items() if key}))
    return normalized_rows


def _shop_hot_sort_key(item: tuple[int, dict[str, str]]) -> tuple[float, float, int]:
    row_index, row = item
    rank = _parse_price(_first_value(row, ["rank", "sort_rank"]))
    if rank is not None:
        return (0, rank, row_index)
    hot_score = _parse_float(_first_value(row, ["hot_score", "sales", "sales_count", "sold_count"]))
    if hot_score is not None:
        return (1, -hot_score, row_index)
    return (2, float(row_index), row_index)


def _first_value(row: dict[str, str], keys: list[str]) -> str:
    for key in keys:
        value = row.get(key, "").strip()
        if value:
            return value
    return ""


def _format_hot_note(row: dict[str, str]) -> str:
    parts = []
    for key in ["rank", "hot_score", "sales", "sales_count", "sold_count"]:
        value = row.get(key, "").strip()
        if value:
            parts.append(f"{key}={value}")
    return f" Hot metadata: {', '.join(parts)}." if parts else ""


def _row_to_product(row: dict[str, str]) -> Product:
    return Product(
        product_id=row["product_id"].strip(),
        name=row["name"].strip(),
        category=row["category"].strip(),
        price=_parse_price(row.get("price", "")),
        image_path=row["image_path"].strip(),
        source=row["source"].strip(),
        authorization_status=row["authorization_status"].strip(),
        style_tags=_split_tags(row["style_tags"]),
        scene_tags=_split_tags(row["scene_tags"]),
        colors=_split_tags(row["colors"]),
        notes=row["notes"].strip(),
        crop_left_pct=_parse_adjustment_float(row.get("crop_left_pct", "")),
        crop_top_pct=_parse_adjustment_float(row.get("crop_top_pct", "")),
        crop_right_pct=_parse_adjustment_float(row.get("crop_right_pct", "")),
        crop_bottom_pct=_parse_adjustment_float(row.get("crop_bottom_pct", "")),
        padding_pct=_parse_adjustment_float(row.get("padding_pct", "")),
    )


def _append_product(path: Path, product: Product) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Product library not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_PRODUCT_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Product library missing columns: {', '.join(sorted(missing))}")
        original_fieldnames = list(reader.fieldnames or [])
        fieldnames = _fieldnames_with_optional_columns(original_fieldnames)
        rows = list(reader)

    row = _product_to_row(product)
    if fieldnames != original_fieldnames:
        rows.append(row)
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for existing in rows:
                writer.writerow({key: existing.get(key, "") for key in fieldnames})
        return

    with path.open("a", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writerow({key: row.get(key, "") for key in fieldnames})


def _replace_product_row(path: Path, product: Product) -> None:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = _fieldnames_with_optional_columns(list(reader.fieldnames or []))
        rows = list(reader)
    replacement = _product_to_row(product)
    replaced = False
    for index, row in enumerate(rows):
        if row.get("product_id") == product.product_id:
            rows[index] = replacement
            replaced = True
            break
    if not replaced:
        rows.append(replacement)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})


def _product_to_row(product: Product) -> dict[str, str]:
    return {
        "product_id": product.product_id,
        "name": product.name,
        "category": product.category,
        "price": "" if product.price is None else str(product.price),
        "image_path": product.image_path,
        "source": product.source,
        "authorization_status": product.authorization_status,
        "style_tags": "|".join(product.style_tags),
        "scene_tags": "|".join(product.scene_tags),
        "colors": "|".join(product.colors),
        "notes": product.notes,
        "crop_left_pct": _format_float(product.crop_left_pct),
        "crop_top_pct": _format_float(product.crop_top_pct),
        "crop_right_pct": _format_float(product.crop_right_pct),
        "crop_bottom_pct": _format_float(product.crop_bottom_pct),
        "padding_pct": _format_float(product.padding_pct),
    }


def _fieldnames_with_optional_columns(fieldnames: list[str]) -> list[str]:
    result = list(fieldnames)
    for column in ["crop_left_pct", "crop_top_pct", "crop_right_pct", "crop_bottom_pct", "padding_pct"]:
        if column not in result:
            result.append(column)
    return result


def _score_product(product: Product, style: str, scene: str, budget: int | None) -> ProductMatch:
    score = 0
    reasons = []
    if _matches_tag(style, product.style_tags):
        score += 5
        reasons.append(f"style match: {style}")
    if _matches_tag(scene, product.scene_tags):
        score += 4
        reasons.append(f"scene match: {scene}")
    if budget is not None and product.price is not None:
        if product.price <= budget:
            score += 2
            reasons.append(f"within budget: {product.price} <= {budget}")
        else:
            score -= 3
            reasons.append(f"over budget: {product.price} > {budget}")
    if product.publishable:
        score += 1
        reasons.append(f"publishable: {product.authorization_status}")
    if product.demo:
        score -= 1
        reasons.append("demo placeholder")
    return ProductMatch(product=product, score=score, reasons=reasons)


def _add_local_image_suggestion(category: str, style: str, scene: str, replace_product_id: str | None = None) -> str:
    parts = [
        "python -m outfit_scout.cli materials add-local-image",
        "--image data/materials/your-image.png",
    ]
    if replace_product_id:
        parts.extend(["--replace-product-id", replace_product_id])
    else:
        parts.extend(["--name", f"Your {category} material", "--category", category])
    parts.extend(
        [
            "--authorization-status",
            "own",
            "--style-tags",
            f'"{style}"',
            "--scene-tags",
            f'"{scene}"',
            "--source",
            '"self-owned"',
            "--notes",
            '"replace with your own or authorized image"',
        ]
    )
    return " ".join(parts)


def _matches_tag(query: str, tags: list[str]) -> bool:
    normalized = query.strip().lower()
    return any(normalized == tag.lower() or normalized in tag.lower() or tag.lower() in normalized for tag in tags)


def _split_tags(value: str) -> list[str]:
    return [item.strip() for item in value.split("|") if item.strip()]


def _parse_price(value: str) -> int | None:
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        return int(float(cleaned))
    except ValueError:
        return None


def _parse_float(value: str | None) -> float | None:
    cleaned = (value or "").strip()
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_adjustment_float(value: str) -> float:
    parsed = _parse_float(value)
    return 0.0 if parsed is None else parsed


def _format_float(value: float) -> str:
    if value == 0:
        return ""
    return f"{value:g}"


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "image"


def _unique_product_id(base: str, existing_ids: set[str]) -> str:
    normalized = _slugify(base)
    if normalized not in existing_ids:
        return normalized
    suffix = 2
    while f"{normalized}-{suffix}" in existing_ids:
        suffix += 1
    return f"{normalized}-{suffix}"


def _detect_image_extension(data: bytes, content_type: str, url: str) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return ".gif"

    if content_type and not content_type.startswith("image/"):
        raise ValueError(f"URL did not return an image content type: {content_type}")

    content_type_extensions = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }
    if content_type in content_type_extensions:
        return content_type_extensions[content_type]

    suffix = Path(urlparse(url).path).suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        return ".jpg" if suffix == ".jpeg" else suffix
    raise ValueError("Downloaded data does not look like a supported image")


def _relative_path_for_csv(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _check_required_text(
    issues: list[MaterialCheckIssue],
    row: dict[str, str],
    product_id: str,
    field: str,
) -> None:
    if not row.get(field, "").strip():
        issues.append(MaterialCheckIssue("ERROR", product_id, field, f"Missing {field}"))


def _check_category(issues: list[MaterialCheckIssue], row: dict[str, str], product_id: str) -> None:
    category = row.get("category", "").strip()
    if category not in REQUIRED_CATEGORIES:
        allowed = ", ".join(REQUIRED_CATEGORIES)
        issues.append(MaterialCheckIssue("ERROR", product_id, "category", f"Invalid category '{category}'. Use one of: {allowed}"))


def _check_price(issues: list[MaterialCheckIssue], row: dict[str, str], product_id: str) -> None:
    price = row.get("price", "").strip()
    if not price:
        issues.append(MaterialCheckIssue("WARN", product_id, "price", "Missing price; budget matching will be weaker"))
        return
    try:
        parsed = float(price)
    except ValueError:
        issues.append(MaterialCheckIssue("ERROR", product_id, "price", f"Price is not numeric: {price}"))
        return
    if parsed < 0:
        issues.append(MaterialCheckIssue("ERROR", product_id, "price", f"Price must be non-negative: {price}"))


def _check_image_path(
    issues: list[MaterialCheckIssue],
    row: dict[str, str],
    product_id: str,
    project_root: Path,
) -> None:
    raw_path = row.get("image_path", "").strip()
    if not raw_path:
        issues.append(MaterialCheckIssue("ERROR", product_id, "image_path", "Missing image_path"))
        return
    image_path = Path(raw_path)
    resolved = image_path if image_path.is_absolute() else project_root / image_path
    if not resolved.exists():
        issues.append(MaterialCheckIssue("ERROR", product_id, "image_path", f"Image file not found: {raw_path}"))


def _check_auth_status(issues: list[MaterialCheckIssue], row: dict[str, str], product_id: str) -> None:
    status = row.get("authorization_status", "").strip().lower()
    if status not in VALID_AUTH_STATUSES:
        allowed = ", ".join(sorted(VALID_AUTH_STATUSES))
        issues.append(MaterialCheckIssue("ERROR", product_id, "authorization_status", f"Invalid authorization_status '{status}'. Use one of: {allowed}"))


def _check_tags(issues: list[MaterialCheckIssue], row: dict[str, str], product_id: str, field: str) -> None:
    if not _split_tags(row.get(field, "")):
        issues.append(MaterialCheckIssue("ERROR", product_id, field, f"Missing {field}"))


def _check_image_adjustments(issues: list[MaterialCheckIssue], row: dict[str, str], product_id: str) -> None:
    values = {}
    for field in ["crop_left_pct", "crop_top_pct", "crop_right_pct", "crop_bottom_pct", "padding_pct"]:
        raw_value = (row.get(field, "") or "").strip()
        if not raw_value:
            values[field] = 0.0
            continue
        parsed = _parse_float(raw_value)
        if parsed is None:
            issues.append(MaterialCheckIssue("ERROR", product_id, field, f"{field} must be numeric: {raw_value}"))
            values[field] = 0.0
            continue
        values[field] = parsed
        if parsed < 0 or parsed > 80:
            issues.append(MaterialCheckIssue("ERROR", product_id, field, f"{field} must be between 0 and 80"))

    if values["crop_left_pct"] + values["crop_right_pct"] >= 95:
        issues.append(MaterialCheckIssue("ERROR", product_id, "crop_left_pct", "left + right crop must be less than 95"))
    if values["crop_top_pct"] + values["crop_bottom_pct"] >= 95:
        issues.append(MaterialCheckIssue("ERROR", product_id, "crop_top_pct", "top + bottom crop must be less than 95"))
    if values["padding_pct"] > 40:
        issues.append(MaterialCheckIssue("ERROR", product_id, "padding_pct", "padding_pct must be between 0 and 40"))


def _validate_adjustment_values(
    crop_left_pct: float,
    crop_top_pct: float,
    crop_right_pct: float,
    crop_bottom_pct: float,
    padding_pct: float,
) -> None:
    values = {
        "crop_left_pct": crop_left_pct,
        "crop_top_pct": crop_top_pct,
        "crop_right_pct": crop_right_pct,
        "crop_bottom_pct": crop_bottom_pct,
        "padding_pct": padding_pct,
    }
    for field, value in values.items():
        if field == "padding_pct":
            continue
        if value < 0 or value > 80:
            raise ValueError(f"{field} must be between 0 and 80")
    if crop_left_pct + crop_right_pct >= 95:
        raise ValueError("left + right crop must be less than 95")
    if crop_top_pct + crop_bottom_pct >= 95:
        raise ValueError("top + bottom crop must be less than 95")
    if padding_pct < 0 or padding_pct > 40:
        raise ValueError("padding_pct must be between 0 and 40")


def _check_publishable_boundary(issues: list[MaterialCheckIssue], product_id: str, auth_status: str) -> None:
    if auth_status in {"internal", "unknown"}:
        issues.append(
            MaterialCheckIssue(
                "WARN",
                product_id,
                "authorization_status",
                f"{auth_status} material is internal only and will be excluded from publishable matching",
            )
        )


def _check_demo_material_boundary(issues: list[MaterialCheckIssue], row: dict[str, str], product_id: str) -> None:
    source = row.get("source", "").strip().lower()
    notes = row.get("notes", "").strip().lower()
    if source == "manual-demo" or "demo row" in notes:
        issues.append(
            MaterialCheckIssue(
                "WARN",
                product_id,
                "source",
                "Demo material is for offline verification; replace it with own, authorized, or internal-reference material",
            )
        )
