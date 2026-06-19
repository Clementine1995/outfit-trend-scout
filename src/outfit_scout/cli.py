from __future__ import annotations

import argparse
import sys
from pathlib import Path

from outfit_scout.analyzers.trend_analyzer import analyze_trends, build_style_stats
from outfit_scout.collectors.xhs_collector import collect_xhs_keyword, collect_xhs_manual_urls
from outfit_scout.config import DEFAULT_CONFIG_DIR, ensure_default_project_files
from outfit_scout.generators.topic_generator import generate_topics, write_board_briefs, write_daily_report
from outfit_scout.inspirations import (
    PRIORITY_PLATFORMS,
    VALID_INSPIRATION_PLATFORMS,
    add_inspiration,
    formula_summary,
    load_inspirations,
    write_image_inspection_brief,
)
from outfit_scout.products import (
    REQUIRED_CATEGORIES,
    VALID_AUTH_STATUSES,
    Product,
    add_internal_image_material,
    add_local_image_material,
    find_material_gaps,
    import_internal_shop_hot_materials,
    load_product_library,
    match_products,
    promote_material,
    update_product_image_adjustments,
    validate_product_library,
)
from outfit_scout.renderers.board_png_renderer import render_board_png, render_product_crop_preview
from outfit_scout.renderers.board_svg_renderer import render_board_html, render_board_svg
from outfit_scout.renderers.board_templates import VALID_BOARD_TEMPLATES, get_board_template
from outfit_scout.storage import list_recent_trends, list_trends, save_trends
from outfit_scout.styles import load_style_library

DEFAULT_DB_PATH = Path("data/trends.sqlite")
DEFAULT_OUTPUT_DIR = Path("outputs")
DEFAULT_PRODUCT_LIBRARY_PATH = Path("data/product_library.csv")
DEFAULT_INSPIRATION_PATH = Path("data/inspirations.csv")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outfit-scout",
        description="Local CLI for Outfit Trend Scout.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create local folders and default config files.")
    init_parser.set_defaults(func=handle_init)

    collect_parser = subparsers.add_parser("collect", help="Collect trend metadata.")
    collect_parser.add_argument("--platform", required=True, choices=["xhs"], help="Platform to collect from.")
    collect_parser.add_argument("--keyword", required=True, help="Search keyword.")
    collect_parser.add_argument("--limit", type=int, default=20, help="Maximum records to collect.")
    collect_parser.add_argument("--manual-url", action="append", default=[], help="Manually add an XHS note URL.")
    collect_parser.add_argument("--url-file", help="Text file with one XHS note URL per line.")
    collect_parser.add_argument("--title", help="Title for a single manually added URL.")
    collect_parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite database path.")
    collect_parser.set_defaults(func=handle_collect)

    analyze_parser = subparsers.add_parser("analyze", help="Analyze local trend records.")
    analyze_parser.add_argument("--days", type=int, default=7, help="Lookback window in days.")
    analyze_parser.add_argument("--limit", type=int, default=10, help="Maximum analyzed trends to show.")
    analyze_parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite database path.")
    analyze_parser.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR), help="Config directory path.")
    analyze_parser.set_defaults(func=handle_analyze)

    generate_parser = subparsers.add_parser("generate", help="Generate candidate outfit topics.")
    generate_parser.add_argument("--count", type=int, default=10, help="Number of candidate topics to generate.")
    generate_parser.add_argument("--days", type=int, default=7, help="Lookback window in days.")
    generate_parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite database path.")
    generate_parser.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR), help="Config directory path.")
    generate_parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Output directory path.")
    generate_parser.set_defaults(func=handle_generate)

    match_parser = subparsers.add_parser("match-products", help="Match local product materials for a board brief.")
    match_parser.add_argument("--style", required=True, help="Style name or tag, such as Clean fit.")
    match_parser.add_argument("--scene", required=True, help="Scene tag, such as 通勤.")
    match_parser.add_argument("--budget", type=int, help="Optional total budget hint in CNY.")
    match_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    match_parser.add_argument(
        "--include-internal",
        action="store_true",
        help="Include internal-reference materials that are not publishable.",
    )
    match_parser.add_argument("--limit", type=int, default=3, help="Maximum products per category.")
    match_parser.set_defaults(func=handle_match_products)

    inspirations_parser = subparsers.add_parser("inspirations", help="Manage outfit inspiration formulas.")
    inspirations_subparsers = inspirations_parser.add_subparsers(dest="inspirations_command", required=True)
    add_inspiration_parser = inspirations_subparsers.add_parser("add", help="Add a manually reviewed inspiration formula.")
    add_inspiration_parser.add_argument(
        "--platform",
        required=True,
        choices=VALID_INSPIRATION_PLATFORMS,
        help="Inspiration source platform. Priority sources are xhs, douyin, and instagram.",
    )
    add_inspiration_parser.add_argument("--source", required=True, help="URL or local reference path.")
    add_inspiration_parser.add_argument("--title", required=True, help="Human-readable inspiration title.")
    add_inspiration_parser.add_argument("--style", required=True, help="Style label, such as Clean fit or 韩系.")
    add_inspiration_parser.add_argument("--scene", required=True, help="Scene label, such as 通勤 or 约会.")
    add_inspiration_parser.add_argument(
        "--formula",
        required=True,
        help="Outfit formula, such as short top + cargo pants + sneakers + small bag.",
    )
    add_inspiration_parser.add_argument(
        "--categories",
        required=True,
        help="Comma-separated product categories used by the formula, e.g. top,bottom,shoes,bag.",
    )
    add_inspiration_parser.add_argument("--colors", default="", help="Optional pipe-separated color notes.")
    add_inspiration_parser.add_argument("--priority", type=int, help="Priority 1-5. Defaults to 1 for priority platforms, else 2.")
    add_inspiration_parser.add_argument("--notes", default="", help="Optional fit, silhouette, or boundary notes.")
    add_inspiration_parser.add_argument("--id", help="Optional explicit inspiration id.")
    add_inspiration_parser.add_argument("--inspirations", default=str(DEFAULT_INSPIRATION_PATH), help="Inspiration CSV path.")
    add_inspiration_parser.set_defaults(func=handle_inspirations_add)

    list_inspirations_parser = inspirations_subparsers.add_parser("list", help="List saved inspirations.")
    list_inspirations_parser.add_argument("--platform", choices=VALID_INSPIRATION_PLATFORMS, help="Filter by platform.")
    list_inspirations_parser.add_argument("--style", help="Filter by style text.")
    list_inspirations_parser.add_argument("--scene", help="Filter by scene text.")
    list_inspirations_parser.add_argument("--limit", type=int, default=20, help="Maximum rows to show.")
    list_inspirations_parser.add_argument("--inspirations", default=str(DEFAULT_INSPIRATION_PATH), help="Inspiration CSV path.")
    list_inspirations_parser.set_defaults(func=handle_inspirations_list)

    formulas_parser = inspirations_subparsers.add_parser("formulas", help="Summarize saved outfit formulas.")
    formulas_parser.add_argument("--limit", type=int, default=20, help="Maximum formulas to show.")
    formulas_parser.add_argument("--inspirations", default=str(DEFAULT_INSPIRATION_PATH), help="Inspiration CSV path.")
    formulas_parser.set_defaults(func=handle_inspirations_formulas)

    inspect_parser = inspirations_subparsers.add_parser("inspect-image", help="Create a shopping brief from a local inspiration image.")
    inspect_parser.add_argument("--image", required=True, help="Local inspiration image path.")
    inspect_parser.add_argument("--id", required=True, help="Brief id, such as pinterest-0002.")
    inspect_parser.add_argument("--title", default="", help="Brief title.")
    inspect_parser.add_argument("--style", default="", help="Style label.")
    inspect_parser.add_argument("--scene", default="", help="Scene label.")
    inspect_parser.add_argument("--formula", default="", help="Outfit formula.")
    inspect_parser.add_argument(
        "--item",
        action="append",
        default=[],
        help="Item description as category=value. Repeat, e.g. --item top=\"pink striped shirt\".",
    )
    inspect_parser.add_argument(
        "--keywords",
        action="append",
        default=[],
        help="Search keywords as category=value1|value2. Repeat per category.",
    )
    inspect_parser.add_argument(
        "--crop",
        action="append",
        default=[],
        help="Reference crop box as category=x,y,w,h. Repeat per category.",
    )
    inspect_parser.add_argument("--notes", default="", help="Optional shopping or fit notes.")
    inspect_parser.add_argument("--output", help="Output Markdown path. Defaults to references/inspirations/<id>-shopping-brief.md.")
    inspect_parser.set_defaults(func=handle_inspirations_inspect_image)

    materials_parser = subparsers.add_parser("materials", help="Check and maintain local product materials.")
    materials_subparsers = materials_parser.add_subparsers(dest="materials_command", required=True)
    check_parser = materials_subparsers.add_parser("check", help="Validate product library readiness.")
    check_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    check_parser.add_argument("--root", default=".", help="Project root for resolving relative image paths.")
    check_parser.set_defaults(func=handle_materials_check)
    list_materials_parser = materials_subparsers.add_parser("list", help="List product library rows.")
    list_materials_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    list_materials_parser.add_argument("--category", choices=REQUIRED_CATEGORIES, help="Filter by product category.")
    list_materials_parser.add_argument(
        "--authorization-status",
        choices=sorted(VALID_AUTH_STATUSES),
        help="Filter by authorization status.",
    )
    list_materials_parser.add_argument(
        "--publishable-only",
        action="store_true",
        help="Only show materials that can be used in publishable boards.",
    )
    list_materials_parser.add_argument("--limit", type=int, default=50, help="Maximum rows to show.")
    list_materials_parser.set_defaults(func=handle_materials_list)
    gaps_parser = materials_subparsers.add_parser("gaps", help="Show publishable non-demo material gaps for a board.")
    gaps_parser.add_argument("--style", required=True, help="Style name or tag, such as Clean fit.")
    gaps_parser.add_argument("--scene", required=True, help="Scene tag, such as 通勤.")
    gaps_parser.add_argument("--budget", type=int, help="Optional total budget hint in CNY.")
    gaps_parser.add_argument(
        "--categories",
        default=",".join(REQUIRED_CATEGORIES),
        help="Comma-separated categories to inspect, e.g. top,bottom or top,bottom,shoes.",
    )
    gaps_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    gaps_parser.set_defaults(func=handle_materials_gaps)
    preview_crop_parser = materials_subparsers.add_parser("preview-crop", help="Render a single-product crop preview without editing CSV.")
    preview_crop_parser.add_argument("--product-id", required=True, help="Product ID to preview.")
    preview_crop_parser.add_argument("--crop", help="Temporary crop as left,top,right,bottom percentages.")
    preview_crop_parser.add_argument("--padding", type=float, help="Temporary padding percentage.")
    preview_crop_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    preview_crop_parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Output directory path.")
    preview_crop_parser.set_defaults(func=handle_materials_preview_crop)
    crop_review_parser = materials_subparsers.add_parser(
        "crop-review",
        help="Render crop previews for multiple product rows without editing CSV.",
    )
    crop_review_parser.add_argument(
        "--product-id",
        action="append",
        default=[],
        help="Product ID to preview. Repeat to review specific rows.",
    )
    crop_review_parser.add_argument("--category", choices=REQUIRED_CATEGORIES, help="Filter by product category.")
    crop_review_parser.add_argument(
        "--publishable-only",
        action="store_true",
        help="Only review materials that can enter default publishable matching.",
    )
    crop_review_parser.add_argument("--limit", type=int, default=20, help="Maximum previews to render.")
    crop_review_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    crop_review_parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Output directory path.")
    crop_review_parser.set_defaults(func=handle_materials_crop_review)
    set_crop_parser = materials_subparsers.add_parser("set-crop", help="Save crop and padding metadata for a product row.")
    set_crop_parser.add_argument("--product-id", required=True, help="Product ID to update.")
    set_crop_parser.add_argument("--crop", required=True, help="Crop as left,top,right,bottom percentages.")
    set_crop_parser.add_argument("--padding", type=float, default=0.0, help="Padding percentage.")
    set_crop_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    set_crop_parser.set_defaults(func=handle_materials_set_crop)
    add_internal_parser = materials_subparsers.add_parser(
        "add-internal-image",
        help="Download a direct image URL into the internal-reference material library.",
    )
    add_internal_parser.add_argument("--url", action="append", default=[], help="Direct image URL to download.")
    add_internal_parser.add_argument("--url-file", help="Text file with one direct image URL per line.")
    add_internal_parser.add_argument("--name", required=True, help="Material name. Multiple URLs get numeric suffixes.")
    add_internal_parser.add_argument("--category", required=True, choices=REQUIRED_CATEGORIES, help="Product category.")
    add_internal_parser.add_argument("--style-tags", required=True, help="Pipe-separated style tags.")
    add_internal_parser.add_argument("--scene-tags", required=True, help="Pipe-separated scene tags.")
    add_internal_parser.add_argument("--colors", default="", help="Optional pipe-separated color tags.")
    add_internal_parser.add_argument("--price", type=int, help="Optional price hint.")
    add_internal_parser.add_argument("--product-id", help="Optional product id. Multiple URLs get numeric suffixes.")
    add_internal_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    add_internal_parser.add_argument(
        "--material-dir",
        default="data/materials/internal",
        help="Directory for downloaded internal-reference images.",
    )
    add_internal_parser.set_defaults(func=handle_materials_add_internal_image)
    add_local_parser = materials_subparsers.add_parser(
        "add-local-image",
        help="Copy a local image into the material library, optionally replacing a demo row.",
    )
    add_local_parser.add_argument("--image", required=True, help="Local image file to copy into data/materials.")
    add_local_parser.add_argument("--name", help="Material name. Optional when --replace-product-id is used.")
    add_local_parser.add_argument("--category", choices=REQUIRED_CATEGORIES, help="Product category.")
    add_local_parser.add_argument("--style-tags", help="Pipe-separated style tags.")
    add_local_parser.add_argument("--scene-tags", help="Pipe-separated scene tags.")
    add_local_parser.add_argument("--colors", default="", help="Optional pipe-separated color tags.")
    add_local_parser.add_argument("--price", type=int, help="Optional price hint.")
    add_local_parser.add_argument("--product-id", help="Optional product id for new rows or replacement rows.")
    add_local_parser.add_argument(
        "--authorization-status",
        default="internal",
        choices=sorted(VALID_AUTH_STATUSES),
        help="Material status. Use internal for references, own/authorized/licensed/usable for default rendering.",
    )
    add_local_parser.add_argument("--source", help="Optional source note or URL.")
    add_local_parser.add_argument("--notes", help="Optional material notes.")
    add_local_parser.add_argument(
        "--replace-product-id",
        help="Replace an existing row, such as demo-clean-shirt, while reusing omitted fields from that row.",
    )
    add_local_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    add_local_parser.add_argument(
        "--material-dir",
        default="data/materials/local",
        help="Directory for copied local images. Internal/unknown rows default to data/materials/internal.",
    )
    add_local_parser.set_defaults(func=handle_materials_add_local_image)
    import_shop_parser = materials_subparsers.add_parser(
        "import-shop-internal",
        help="Import a manually prepared shop hot-product CSV as internal-reference materials.",
    )
    import_shop_parser.add_argument("--csv", required=True, help="CSV with product_name, image_url, and category columns.")
    import_shop_parser.add_argument("--shop-name", required=True, help="Shop name for source notes and product IDs.")
    import_shop_parser.add_argument("--style-tags", required=True, help="Default pipe-separated style tags.")
    import_shop_parser.add_argument("--scene-tags", required=True, help="Default pipe-separated scene tags.")
    import_shop_parser.add_argument("--limit", type=int, help="Maximum hot products to import after rank/hot sorting.")
    import_shop_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    import_shop_parser.add_argument(
        "--material-dir",
        default="data/materials/internal",
        help="Directory for downloaded internal-reference images.",
    )
    import_shop_parser.set_defaults(func=handle_materials_import_shop_internal)
    promote_parser = materials_subparsers.add_parser(
        "promote",
        help="Mark an existing material as usable for personal/publishable rendering.",
    )
    promote_parser.add_argument("--product-id", required=True, help="Product ID to update.")
    promote_parser.add_argument(
        "--authorization-status",
        required=True,
        choices=["authorized", "licensed", "own", "usable"],
        help="New publishable status.",
    )
    promote_parser.add_argument("--image-path", help="Optional replacement local image path.")
    promote_parser.add_argument("--source", help="Optional replacement source note or URL.")
    promote_parser.add_argument("--notes", help="Optional note appended to the material row.")
    promote_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    promote_parser.set_defaults(func=handle_materials_promote)

    render_parser = subparsers.add_parser("render-board", help="Render a local board draft from product matches.")
    render_parser.add_argument("--style", required=True, help="Style name or tag, such as Clean fit.")
    render_parser.add_argument("--scene", required=True, help="Scene tag, such as 通勤.")
    render_parser.add_argument("--budget", type=int, help="Optional total budget hint in CNY.")
    render_parser.add_argument(
        "--product-library",
        default=str(DEFAULT_PRODUCT_LIBRARY_PATH),
        help="CSV product library path.",
    )
    render_parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Output directory path.")
    render_parser.add_argument("--include-internal", action="store_true", help="Include internal-reference materials.")
    render_parser.add_argument(
        "--template",
        choices=VALID_BOARD_TEMPLATES,
        default="split-reference",
        help="Board layout template.",
    )
    render_parser.add_argument(
        "--categories",
        default=None,
        help="Comma-separated categories to render, e.g. top,bottom or top,bottom,shoes.",
    )
    render_parser.add_argument(
        "--skip-material-check",
        action="store_true",
        help="Skip pre-render material validation. Use only for quick local experiments.",
    )
    render_parser.add_argument(
        "--format",
        choices=["svg", "html", "png", "all"],
        default="all",
        help="Draft output format. PNG uses Windows System.Drawing.",
    )
    render_parser.add_argument(
        "--show-prices",
        action="store_true",
        help="Show product prices in board drafts. Prices are hidden by default.",
    )
    render_parser.set_defaults(func=handle_render_board)

    show_parser = subparsers.add_parser("show", help="Show local data.")
    show_subparsers = show_parser.add_subparsers(dest="show_command", required=True)
    trends_parser = show_subparsers.add_parser("trends", help="Show collected trends.")
    trends_parser.add_argument("--keyword", help="Filter by keyword.")
    trends_parser.add_argument("--limit", type=int, default=20, help="Maximum records to show.")
    trends_parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite database path.")
    trends_parser.set_defaults(func=handle_show_trends)

    styles_parser = subparsers.add_parser("styles", help="Work with the local outfit style library.")
    styles_subparsers = styles_parser.add_subparsers(dest="styles_command", required=True)
    list_parser = styles_subparsers.add_parser("list", help="List styles from config/style_library.yaml.")
    list_parser.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR), help="Config directory path.")
    list_parser.set_defaults(func=handle_styles_list)
    stats_parser = styles_subparsers.add_parser("stats", help="Show style heat from local trend records.")
    stats_parser.add_argument("--days", type=int, default=7, help="Lookback window in days.")
    stats_parser.add_argument("--limit", type=int, default=10, help="Maximum styles to show.")
    stats_parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite database path.")
    stats_parser.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR), help="Config directory path.")
    stats_parser.set_defaults(func=handle_styles_stats)

    return parser


def handle_init(_args: argparse.Namespace) -> int:
    results = ensure_default_project_files(Path.cwd())
    for result in results:
        print(f"{result.status}: {result.path}")
    return 0


def handle_collect(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        raise ValueError("--limit must be greater than 0")

    manual_urls = _load_manual_urls(args.manual_url, args.url_file)
    if manual_urls:
        result = collect_xhs_manual_urls(manual_urls, args.keyword, args.title)
        inserted, updated = save_trends(Path(args.db), result.records)
        print(f"Collected {len(result.records)} manual records from {args.platform}")
        print(f"Saved to {args.db}: {inserted} inserted, {updated} updated/skipped")
        return 0

    result = collect_xhs_keyword(args.keyword, args.limit)
    if result.records:
        inserted, updated = save_trends(Path(args.db), result.records)
        print(f"Collected {len(result.records)} records from {args.platform}")
        print(f"Saved to {args.db}: {inserted} inserted, {updated} updated/skipped")
        return 0

    print(f"Collected 0 records from {args.platform}")
    print(f"Reason: {result.unavailable_reason or 'unknown'}")
    print("No fake records were saved. Try a smaller limit later or evaluate login/manual-link fallback.")
    return 2


def _load_manual_urls(manual_urls: list[str], url_file: str | None) -> list[str]:
    urls = [url.strip() for url in manual_urls if url.strip()]
    if url_file:
        for line in Path(url_file).read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                urls.append(stripped)
    return urls


def _load_plain_urls(urls: list[str], url_file: str | None) -> list[str]:
    loaded = [url.strip() for url in urls if url.strip()]
    if url_file:
        for line in Path(url_file).read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                loaded.append(stripped)
    return loaded


def _split_cli_tags(value: str) -> list[str]:
    return [item.strip() for item in value.split("|") if item.strip()]


def handle_analyze(args: argparse.Namespace) -> int:
    records = list_recent_trends(Path(args.db), days=args.days)
    if not records:
        print(f"No trend records found in the last {args.days} days.")
        return 0

    library = load_style_library(Path(args.config_dir) / "style_library.yaml")
    analyzed = analyze_trends(records, library)
    print(f"Top {min(args.limit, len(analyzed))} trends from the last {args.days} days")
    for index, item in enumerate(analyzed[: args.limit], start=1):
        record = item.record
        styles = ", ".join(item.matched_styles) or "N/A"
        terms = ", ".join(item.matched_terms[:6]) or "N/A"
        metrics_note = "missing metrics" if item.missing_metrics else "metrics available"
        print(f"{index}. score={item.score} | {record.keyword} | {record.title}")
        print(f"   styles: {styles}")
        print(f"   terms: {terms}")
        print(f"   metrics: {_format_metrics(record.likes, record.favorites, record.comments)} ({metrics_note})")
        print(f"   url: {record.url}")
    return 0


def handle_generate(args: argparse.Namespace) -> int:
    if args.count <= 0:
        raise ValueError("--count must be greater than 0")

    records = list_recent_trends(Path(args.db), days=args.days)
    if not records:
        print(f"No trend records found in the last {args.days} days.")
        print("Run collect first, or use manual URLs when non-login search has no parseable results.")
        return 0

    library = load_style_library(Path(args.config_dir) / "style_library.yaml")
    topics = generate_topics(analyze_trends(records, library), library, count=args.count)
    report_path = write_daily_report(topics, Path(args.output_dir))
    brief_path = write_board_briefs(topics, Path(args.output_dir))
    print(f"Generated {len(topics)} candidate topics")
    print(f"Report: {report_path}")
    print(f"Board briefs: {brief_path}")
    return 0


def handle_match_products(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        raise ValueError("--limit must be greater than 0")
    products = load_product_library(Path(args.product_library))
    matches = match_products(
        products,
        style=args.style,
        scene=args.scene,
        budget=args.budget,
        include_internal=args.include_internal,
        limit_per_category=args.limit,
    )

    print(f"Matched products for style={args.style}, scene={args.scene}, budget={args.budget or 'N/A'}")
    print(f"Product library: {args.product_library}")
    for category in REQUIRED_CATEGORIES:
        category_matches = matches.get(category, [])
        print(f"\n[{category}]")
        if not category_matches:
            print("  No matches")
            continue
        for match in category_matches:
            product = match.product
            price = product.price if product.price is not None else "N/A"
            publishable = "yes" if product.publishable else "internal only"
            demo_note = " | demo placeholder" if product.demo else ""
            print(f"  - {product.name} | price={price} | auth={product.authorization_status} | publishable={publishable}{demo_note}")
            print(f"    image: {product.image_path}")
            print(f"    score={match.score} | reasons: {', '.join(match.reasons)}")
    return 0


def handle_inspirations_add(args: argparse.Namespace) -> int:
    categories = _parse_categories(args.categories)
    colors = _split_cli_tags(args.colors)
    record = add_inspiration(
        Path(args.inspirations),
        platform=args.platform,
        source=args.source,
        title=args.title,
        style=args.style,
        scene=args.scene,
        formula=args.formula,
        categories=categories,
        colors=colors,
        priority=args.priority,
        notes=args.notes,
        inspiration_id=args.id,
    )
    priority_note = "priority source" if record.platform in PRIORITY_PLATFORMS else "secondary source"
    print(f"Added inspiration: {record.inspiration_id}")
    print(f"Platform: {record.platform} ({priority_note})")
    print(f"Source: {record.source}")
    print(f"Style/scene: {record.style} / {record.scene}")
    print(f"Formula: {record.formula}")
    print(f"Categories: {', '.join(record.categories)}")
    if record.colors:
        print(f"Colors: {', '.join(record.colors)}")
    if record.notes:
        print(f"Notes: {record.notes}")
    print(f"Boundary: {record.boundary}")
    return 0


def handle_inspirations_list(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        raise ValueError("--limit must be greater than 0")
    records = load_inspirations(Path(args.inspirations))
    filtered = _filter_inspirations(records, platform=args.platform, style=args.style, scene=args.scene)
    print(f"Inspirations: {args.inspirations}")
    print(f"Priority platforms: {', '.join(PRIORITY_PLATFORMS)}")
    print(f"Rows shown: {min(args.limit, len(filtered))} of {len(filtered)} matched / {len(records)} total")
    for record in filtered[: args.limit]:
        print(f"- {record.inspiration_id} | {record.platform} | priority={record.priority}")
        print(f"  title: {record.title}")
        print(f"  style/scene: {record.style} / {record.scene}")
        print(f"  formula: {record.formula}")
        print(f"  categories: {', '.join(record.categories)}")
        print(f"  source: {record.source}")
    if not filtered:
        print("No inspirations matched. Add one with `inspirations add`.")
    return 0


def handle_inspirations_formulas(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        raise ValueError("--limit must be greater than 0")
    records = load_inspirations(Path(args.inspirations))
    summaries = formula_summary(records)
    print(f"Formula summary: {args.inspirations}")
    print(f"Rows: {len(records)} | formulas: {len(summaries)}")
    for formula, count, examples in summaries[: args.limit]:
        platforms = ", ".join(sorted({record.platform for record in examples}))
        categories = ", ".join(examples[0].categories)
        print(f"- count={count} | platforms={platforms}")
        print(f"  formula: {formula}")
        print(f"  categories: {categories}")
        print(f"  sample: {examples[0].inspiration_id} | {examples[0].title}")
    if not summaries:
        print("No formulas yet. Add inspirations from xhs, douyin, instagram, taobao, weibo, or pinterest.")
    return 0


def handle_inspirations_inspect_image(args: argparse.Namespace) -> int:
    image_path = Path(args.image)
    output_path = Path(args.output) if args.output else Path("references/inspirations") / f"{args.id}-shopping-brief.md"
    brief = write_image_inspection_brief(
        image_path=image_path,
        output_path=output_path,
        inspiration_id=args.id,
        title=args.title,
        style=args.style,
        scene=args.scene,
        formula=args.formula,
        items=_parse_key_values(args.item, "--item"),
        keywords=_parse_keyword_values(args.keywords),
        crops=_parse_crop_values(args.crop),
        notes=args.notes,
    )
    print(f"Shopping brief: {brief}")
    print("Boundary: internal reference only; use it for item identification, search keywords, and material gaps.")
    print("Next: find owned/authorized similar items, then add them with `materials add-local-image`.")
    return 0


def handle_materials_check(args: argparse.Namespace) -> int:
    report = validate_product_library(Path(args.product_library), project_root=Path(args.root))
    print(f"Material check: {args.product_library}")
    print(f"Rows: {report.total_rows} | publishable rows: {report.publishable_rows}")
    print(f"Summary: OK={report.ok_count} WARN={report.warn_count} ERROR={report.error_count}")
    for issue in report.issues:
        print(f"[{issue.level}] {issue.product_id} | {issue.field} | {issue.message}")
    if report.has_errors:
        print("Result: material library needs fixes before publishable rendering.")
        return 1
    print("Result: material library passed required checks.")
    return 0


def handle_materials_list(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        raise ValueError("--limit must be greater than 0")

    products = load_product_library(Path(args.product_library))
    filtered = _filter_materials(
        products,
        category=args.category,
        authorization_status=args.authorization_status,
        publishable_only=args.publishable_only,
    )
    shown = filtered[: args.limit]
    print(f"Product materials: {args.product_library}")
    print(f"Rows shown: {len(shown)} of {len(filtered)} filtered / {len(products)} total")
    print(f"Category counts: {_format_counts(_count_by(products, 'category'), REQUIRED_CATEGORIES)}")
    print(f"Authorization counts: {_format_counts(_count_by(products, 'authorization_status'), sorted(VALID_AUTH_STATUSES))}")
    if not shown:
        print("No materials matched the filters.")
        return 0

    for product in shown:
        price = product.price if product.price is not None else "N/A"
        publishable = "yes" if product.publishable else "internal only"
        styles = ", ".join(product.style_tags) or "N/A"
        scenes = ", ".join(product.scene_tags) or "N/A"
        print(f"- {product.product_id} | {product.category} | price={price} | auth={product.authorization_status} | publishable={publishable}")
        print(f"  name: {product.name}")
        print(f"  image: {product.image_path}")
        print(f"  tags: styles={styles} | scenes={scenes}")
    return 0


def handle_materials_gaps(args: argparse.Namespace) -> int:
    categories = _parse_categories(args.categories)
    products = load_product_library(Path(args.product_library))
    report = find_material_gaps(products, style=args.style, scene=args.scene, budget=args.budget, categories=categories)
    print(f"Material gaps for style={report.style}, scene={report.scene}, budget={report.budget or 'N/A'}")
    print(f"Product library: {args.product_library}")
    print(f"Categories: {', '.join(report.categories)}")
    for gap in report.gaps:
        print(f"\n[{gap.category}] {gap.status}")
        if gap.matched_products:
            for product in gap.matched_products:
                demo_note = " | demo placeholder" if product.demo else ""
                print(f"  - {product.product_id} | {product.name} | auth={product.authorization_status}{demo_note}")
        print(f"  next: {gap.suggestion}")
    if report.ready:
        print("\nResult: publishable non-demo materials are ready for these categories.")
        return 0
    print("\nResult: add or replace the listed materials before real publishing.")
    return 0


def handle_materials_preview_crop(args: argparse.Namespace) -> int:
    products = load_product_library(Path(args.product_library))
    product = _find_product_by_id(products, args.product_id)
    crop = _parse_crop(args.crop) if args.crop else None
    padding = _parse_padding(args.padding) if args.padding is not None else None
    preview = render_product_crop_preview(
        product,
        output_root=Path(args.output_dir),
        crop_left_pct=crop[0] if crop else None,
        crop_top_pct=crop[1] if crop else None,
        crop_right_pct=crop[2] if crop else None,
        crop_bottom_pct=crop[3] if crop else None,
        padding_pct=padding,
    )
    current_crop = crop or (product.crop_left_pct, product.crop_top_pct, product.crop_right_pct, product.crop_bottom_pct)
    current_padding = product.padding_pct if padding is None else padding
    print(f"Crop preview: {preview.path}")
    print(f"Product: {product.product_id} | {product.name}")
    print(f"Crop L/T/R/B: {_format_crop(current_crop)} | padding={current_padding:g}")
    print("CSV unchanged. Use `materials set-crop` to save these values.")
    return 0


def handle_materials_crop_review(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        raise ValueError("--limit must be greater than 0")

    products = load_product_library(Path(args.product_library))
    selected = _select_crop_review_products(
        products,
        product_ids=args.product_id,
        category=args.category,
        publishable_only=args.publishable_only,
        limit=args.limit,
    )
    print(f"Crop review: {args.product_library}")
    print(f"Rows selected: {len(selected)} of {len(products)} total")
    if not selected:
        print("No materials matched the crop review filters.")
        return 0

    for product in selected:
        preview = render_product_crop_preview(product, output_root=Path(args.output_dir))
        print(f"- {product.product_id} | {product.category} | {product.name}")
        print(f"  crop: {_format_crop((product.crop_left_pct, product.crop_top_pct, product.crop_right_pct, product.crop_bottom_pct))} | padding={product.padding_pct:g}")
        print(f"  preview: {preview.path}")
    print("CSV unchanged. Use `materials set-crop` to save adjusted values after reviewing previews.")
    return 0


def handle_materials_set_crop(args: argparse.Namespace) -> int:
    crop = _parse_crop(args.crop)
    padding = _parse_padding(args.padding)
    updated = update_product_image_adjustments(
        product_library_path=Path(args.product_library),
        product_id=args.product_id,
        crop_left_pct=crop[0],
        crop_top_pct=crop[1],
        crop_right_pct=crop[2],
        crop_bottom_pct=crop[3],
        padding_pct=padding,
    )
    print(f"Updated crop metadata: {updated.product_id}")
    print(f"Crop L/T/R/B: {_format_crop((updated.crop_left_pct, updated.crop_top_pct, updated.crop_right_pct, updated.crop_bottom_pct))}")
    print(f"Padding: {updated.padding_pct:g}")
    print("Next: run `python -m outfit_scout.cli materials check`, then `materials preview-crop` or `render-board`.")
    return 0


def handle_materials_add_internal_image(args: argparse.Namespace) -> int:
    urls = _load_plain_urls(args.url, args.url_file)
    if not urls:
        raise ValueError("Provide at least one --url or --url-file entry")

    style_tags = _split_cli_tags(args.style_tags)
    scene_tags = _split_cli_tags(args.scene_tags)
    colors = _split_cli_tags(args.colors)
    added = []
    for index, url in enumerate(urls, start=1):
        name = args.name if len(urls) == 1 else f"{args.name} {index}"
        product_id = args.product_id if len(urls) == 1 else f"{args.product_id}-{index}" if args.product_id else None
        material = add_internal_image_material(
            Path(args.product_library),
            image_url=url,
            name=name,
            category=args.category,
            style_tags=style_tags,
            scene_tags=scene_tags,
            price=args.price,
            colors=colors,
            product_id=product_id,
            material_dir=Path(args.material_dir),
            project_root=Path.cwd(),
        )
        added.append(material)

    print(f"Added {len(added)} internal-reference materials")
    print("Authorization: internal only. These rows are excluded from publishable matching by default.")
    for material in added:
        product = material.product
        print(f"- {product.product_id} | {product.category} | bytes={material.image_bytes}")
        print(f"  image: {product.image_path}")
        print(f"  source: {product.source}")
    return 0


def handle_materials_add_local_image(args: argparse.Namespace) -> int:
    style_tags = _split_cli_tags(args.style_tags) if args.style_tags else None
    scene_tags = _split_cli_tags(args.scene_tags) if args.scene_tags else None
    colors = _split_cli_tags(args.colors)
    material = add_local_image_material(
        product_library_path=Path(args.product_library),
        source_image_path=Path(args.image),
        authorization_status=args.authorization_status,
        name=args.name,
        category=args.category,
        style_tags=style_tags,
        scene_tags=scene_tags,
        price=args.price,
        colors=colors if colors else None,
        product_id=args.product_id,
        source=args.source,
        notes=args.notes,
        material_dir=Path(args.material_dir),
        replace_product_id=args.replace_product_id,
        project_root=Path.cwd(),
    )

    product = material.product
    action = "Replaced" if material.replaced_product_id else "Added"
    print(f"{action} local material: {product.product_id}")
    if material.replaced_product_id:
        print(f"Replaced row: {material.replaced_product_id}")
    print(f"Authorization: {product.authorization_status}")
    print(f"Publishable matching: {'yes' if product.publishable else 'no'}")
    print(f"Category: {product.category}")
    print(f"Image: {product.image_path}")
    print(f"Bytes: {material.image_bytes}")
    if product.source:
        print(f"Source: {product.source}")
    if product.notes:
        print(f"Notes: {product.notes}")
    print("Next: run `python -m outfit_scout.cli materials check`, then `match-products`, then `render-board`.")
    return 0


def handle_materials_import_shop_internal(args: argparse.Namespace) -> int:
    if args.limit is not None and args.limit <= 0:
        raise ValueError("--limit must be greater than 0")
    result = import_internal_shop_hot_materials(
        product_library_path=Path(args.product_library),
        csv_path=Path(args.csv),
        shop_name=args.shop_name,
        default_style_tags=_split_cli_tags(args.style_tags),
        default_scene_tags=_split_cli_tags(args.scene_tags),
        limit=args.limit,
        material_dir=Path(args.material_dir),
        project_root=Path.cwd(),
    )
    print(f"Imported {len(result.imported)} internal-reference shop materials")
    print("Authorization: internal only. These rows are excluded from publishable matching by default.")
    for material in result.imported:
        product = material.product
        print(f"- {product.product_id} | {product.category} | bytes={material.image_bytes}")
        print(f"  name: {product.name}")
        print(f"  image: {product.image_path}")
        print(f"  source: {product.source}")
    if result.skipped:
        print("Skipped rows:")
        for skipped in result.skipped:
            print(f"- {skipped}")
    return 0


def handle_materials_promote(args: argparse.Namespace) -> int:
    product = promote_material(
        product_library_path=Path(args.product_library),
        product_id=args.product_id,
        authorization_status=args.authorization_status,
        image_path=args.image_path,
        source=args.source,
        notes=args.notes,
        project_root=Path.cwd(),
    )
    print(f"Promoted material: {product.product_id}")
    print(f"Authorization: {product.authorization_status}")
    print(f"Publishable matching: {'yes' if product.publishable else 'no'}")
    print(f"Image: {product.image_path}")
    print(f"Source: {product.source}")
    if product.notes:
        print(f"Notes: {product.notes}")
    return 0


def handle_render_board(args: argparse.Namespace) -> int:
    categories = _categories_for_template(args.template, args.categories)
    if not args.skip_material_check:
        gate_exit = _run_render_material_gate(Path(args.product_library), Path.cwd(), args.include_internal)
        if gate_exit != 0:
            return gate_exit

    products = load_product_library(Path(args.product_library))
    matches = match_products(
        products,
        style=args.style,
        scene=args.scene,
        budget=args.budget,
        include_internal=args.include_internal,
        limit_per_category=1,
    )
    missing_categories = [category for category in categories if not matches.get(category)]
    if missing_categories:
        print(f"[WARN] Render has no matched products for categories: {', '.join(missing_categories)}")
        print(
            "Next: run "
            f"`python -m outfit_scout.cli materials gaps --style \"{args.style}\" --scene \"{args.scene}\" "
            f"--categories {','.join(categories)}`"
        )
    print(f"Render template: {args.template}")
    print(f"Render categories: {', '.join(categories)}")
    rendered_boards = []
    svg_board = None
    if args.format in {"svg", "png", "all"}:
        svg_board = render_board_svg(
            matches,
            args.style,
            args.scene,
            args.budget,
            Path(args.output_dir),
            categories=categories,
            template=args.template,
            show_prices=args.show_prices,
        )
        if args.format in {"svg", "all"}:
            rendered_boards.append(svg_board)
    if args.format in {"html", "all"}:
        rendered_boards.append(
            render_board_html(
                matches,
                args.style,
                args.scene,
                args.budget,
                Path(args.output_dir),
                categories=categories,
                template=args.template,
                show_prices=args.show_prices,
            )
        )
    if args.format in {"png", "all"} and svg_board is not None:
        png = render_board_png(
            matches,
            args.style,
            args.scene,
            args.budget,
            Path(args.output_dir),
            categories=categories,
            template=args.template,
            show_prices=args.show_prices,
        )
        print(f"Board PNG: {png.path}")
        print("PNG renderer: Windows System.Drawing")

    product_count = (svg_board.product_count if svg_board else rendered_boards[0].product_count) if rendered_boards or svg_board else 0
    print(f"Rendered board draft with {product_count} matched products")
    for rendered in rendered_boards:
        print(f"Board {rendered.format.upper()}: {rendered.path}")
    print("SVG/HTML remain available for editing and future Playwright export; PNG currently uses Windows System.Drawing.")
    return 0


def handle_styles_list(args: argparse.Namespace) -> int:
    style_path = Path(args.config_dir) / "style_library.yaml"
    library = load_style_library(style_path)

    print(f"Loaded {len(library.styles)} styles from {style_path}")
    for style in library.styles:
        aliases = " / ".join(style.aliases[:3])
        print(f"- {style.style_id}: {style.name} [{style.parent_category}] {aliases}")
    return 0


def handle_styles_stats(args: argparse.Namespace) -> int:
    records = list_recent_trends(Path(args.db), days=args.days)
    if not records:
        print(f"No trend records found in the last {args.days} days.")
        return 0

    library = load_style_library(Path(args.config_dir) / "style_library.yaml")
    stats = build_style_stats(analyze_trends(records, library), library)
    if not stats:
        print(f"No style matches found in the last {args.days} days.")
        return 0

    print(f"Top {min(args.limit, len(stats))} style stats from the last {args.days} days")
    for index, stat in enumerate(stats[: args.limit], start=1):
        print(f"{index}. {stat.style_id}: {stat.name} | count={stat.count} | heat={stat.heat_score}")
        for title in stat.sample_titles:
            print(f"   sample: {title}")
    return 0


def handle_show_trends(args: argparse.Namespace) -> int:
    records = list_trends(Path(args.db), keyword=args.keyword, limit=args.limit)
    if not records:
        print("No trend records found.")
        return 0

    print(f"Showing {len(records)} trend records from {args.db}")
    for record in records:
        metrics = _format_metrics(record.likes, record.favorites, record.comments)
        print(f"- [{record.platform}] {record.keyword} | {record.title}")
        print(f"  url: {record.url}")
        print(f"  note_id: {record.note_id} | metrics: {metrics}")
        if record.cover_url or record.cover_text:
            print(f"  cover: {record.cover_text or '-'} | {record.cover_url or '-'}")
        if record.unavailable_reason:
            print(f"  unavailable: {record.unavailable_reason}")
    return 0


def _run_render_material_gate(product_library: Path, project_root: Path, include_internal: bool) -> int:
    report = validate_product_library(product_library, project_root=project_root)
    print(
        f"Material gate: rows={report.total_rows}, "
        f"publishable={report.publishable_rows}, WARN={report.warn_count}, ERROR={report.error_count}"
    )
    for issue in report.issues:
        if issue.level == "ERROR":
            print(f"[ERROR] {issue.product_id} | {issue.field} | {issue.message}")
    if report.has_errors:
        print("Render stopped: fix material ERROR issues or rerun with --skip-material-check for a local experiment.")
        return 1
    if include_internal:
        print("[WARN] --include-internal is enabled; internal-reference materials may appear in this draft.")
    elif report.warn_count:
        print("[WARN] Non-publishable/internal material warnings exist, but default render excludes them.")
    return 0


def _format_metrics(likes: int | None, favorites: int | None, comments: int | None) -> str:
    return (
        f"likes={likes if likes is not None else 'N/A'}, "
        f"favorites={favorites if favorites is not None else 'N/A'}, "
        f"comments={comments if comments is not None else 'N/A'}"
    )


def _categories_for_template(template: str, value: str | None) -> list[str]:
    if value:
        return _parse_categories(value)
    return list(get_board_template(template).default_categories)


def _find_product_by_id(products: list[Product], product_id: str) -> Product:
    product = next((item for item in products if item.product_id == product_id), None)
    if product is None:
        raise ValueError(f"Product not found: {product_id}")
    return product


def _select_crop_review_products(
    products: list[Product],
    product_ids: list[str],
    category: str | None,
    publishable_only: bool,
    limit: int,
) -> list[Product]:
    selected = products
    if product_ids:
        requested = []
        for product_id in product_ids:
            requested.append(_find_product_by_id(products, product_id))
        selected = requested
    if category:
        selected = [product for product in selected if product.category == category]
    if publishable_only:
        selected = [product for product in selected if product.publishable]
    return selected[:limit]


def _parse_crop(value: str) -> tuple[float, float, float, float]:
    parts = [part.strip() for part in value.split(",") if part.strip()]
    if len(parts) != 4:
        raise ValueError("--crop must contain four comma-separated numbers: left,top,right,bottom")
    try:
        crop = tuple(float(part) for part in parts)
    except ValueError as exc:
        raise ValueError("--crop values must be numeric") from exc
    left, top, right, bottom = crop
    if any(part < 0 or part > 80 for part in crop):
        raise ValueError("--crop values must be between 0 and 80")
    if left + right >= 95:
        raise ValueError("--crop left + right must be less than 95")
    if top + bottom >= 95:
        raise ValueError("--crop top + bottom must be less than 95")
    return left, top, right, bottom


def _parse_padding(value: float) -> float:
    if value < 0 or value > 40:
        raise ValueError("--padding must be between 0 and 40")
    return value


def _format_crop(crop: tuple[float, float, float, float]) -> str:
    return ",".join(f"{part:g}" for part in crop)


def _parse_categories(value: str) -> list[str]:
    categories = [item.strip().lower() for item in value.split(",") if item.strip()]
    if not categories:
        raise ValueError("--categories must include at least one category")
    invalid = [category for category in categories if category not in REQUIRED_CATEGORIES]
    if invalid:
        allowed = ", ".join(REQUIRED_CATEGORIES)
        raise ValueError(f"Invalid --categories value(s): {', '.join(invalid)}. Use comma-separated values from: {allowed}")
    deduped = []
    for category in categories:
        if category not in deduped:
            deduped.append(category)
    return deduped


def _filter_materials(
    products: list[Product],
    category: str | None,
    authorization_status: str | None,
    publishable_only: bool,
) -> list[Product]:
    filtered = []
    for product in products:
        if category and product.category != category:
            continue
        if authorization_status and product.authorization_status.lower() != authorization_status:
            continue
        if publishable_only and not product.publishable:
            continue
        filtered.append(product)
    return filtered


def _filter_inspirations(records, platform: str | None, style: str | None, scene: str | None):
    filtered = []
    for record in records:
        if platform and record.platform != platform:
            continue
        if style and style.lower() not in record.style.lower():
            continue
        if scene and scene.lower() not in record.scene.lower():
            continue
        filtered.append(record)
    return sorted(filtered, key=lambda item: (item.priority, item.created_at or "", item.inspiration_id))


def _parse_key_values(values: list[str], option_name: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise ValueError(f"{option_name} must use category=value")
        key, text = value.split("=", 1)
        category = key.strip().lower()
        _parse_categories(category)
        text = text.strip()
        if not text:
            raise ValueError(f"{option_name} value cannot be empty")
        parsed[category] = text
    return parsed


def _parse_keyword_values(values: list[str]) -> dict[str, list[str]]:
    parsed = _parse_key_values(values, "--keywords")
    return {category: _split_cli_tags(text) for category, text in parsed.items()}


def _parse_crop_values(values: list[str]) -> dict[str, tuple[int, int, int, int]]:
    parsed: dict[str, tuple[int, int, int, int]] = {}
    raw = _parse_key_values(values, "--crop")
    for category, text in raw.items():
        parts = [part.strip() for part in text.split(",") if part.strip()]
        if len(parts) != 4:
            raise ValueError("--crop must use category=x,y,w,h")
        try:
            x, y, width, height = [int(part) for part in parts]
        except ValueError as exc:
            raise ValueError("--crop values must be integers") from exc
        if x < 0 or y < 0 or width <= 0 or height <= 0:
            raise ValueError("--crop values must use non-negative x/y and positive w/h")
        parsed[category] = (x, y, width, height)
    return parsed


def _count_by(products: list[Product], field: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for product in products:
        value = getattr(product, field)
        if isinstance(value, str):
            value = value.lower()
        counts[str(value)] = counts.get(str(value), 0) + 1
    return counts


def _format_counts(counts: dict[str, int], preferred_order: list[str]) -> str:
    parts = []
    seen = set()
    for key in preferred_order:
        normalized = key.lower()
        parts.append(f"{normalized}={counts.get(normalized, 0)}")
        seen.add(normalized)
    for key in sorted(set(counts) - seen):
        parts.append(f"{key}={counts[key]}")
    return ", ".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
