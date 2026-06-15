from __future__ import annotations

import argparse
import sys
from pathlib import Path

from outfit_scout.analyzers.trend_analyzer import analyze_trends, build_style_stats
from outfit_scout.collectors.xhs_collector import collect_xhs_keyword, collect_xhs_manual_urls
from outfit_scout.config import DEFAULT_CONFIG_DIR, ensure_default_project_files
from outfit_scout.storage import list_recent_trends, list_trends, save_trends
from outfit_scout.styles import load_style_library

DEFAULT_DB_PATH = Path("data/trends.sqlite")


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


def _format_metrics(likes: int | None, favorites: int | None, comments: int | None) -> str:
    return (
        f"likes={likes if likes is not None else 'N/A'}, "
        f"favorites={favorites if favorites is not None else 'N/A'}, "
        f"comments={comments if comments is not None else 'N/A'}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
