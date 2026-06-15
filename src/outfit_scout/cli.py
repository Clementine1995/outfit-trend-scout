from __future__ import annotations

import argparse
import sys
from pathlib import Path

from outfit_scout.config import DEFAULT_CONFIG_DIR, ensure_default_project_files
from outfit_scout.styles import load_style_library


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="outfit-scout",
        description="Local CLI for Outfit Trend Scout.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create local folders and default config files.")
    init_parser.set_defaults(func=handle_init)

    styles_parser = subparsers.add_parser("styles", help="Work with the local outfit style library.")
    styles_subparsers = styles_parser.add_subparsers(dest="styles_command", required=True)
    list_parser = styles_subparsers.add_parser("list", help="List styles from config/style_library.yaml.")
    list_parser.add_argument("--config-dir", default=str(DEFAULT_CONFIG_DIR), help="Config directory path.")
    list_parser.set_defaults(func=handle_styles_list)

    return parser


def handle_init(_args: argparse.Namespace) -> int:
    results = ensure_default_project_files(Path.cwd())
    for result in results:
        print(f"{result.status}: {result.path}")
    return 0


def handle_styles_list(args: argparse.Namespace) -> int:
    style_path = Path(args.config_dir) / "style_library.yaml"
    library = load_style_library(style_path)

    print(f"Loaded {len(library.styles)} styles from {style_path}")
    for style in library.styles:
        aliases = " / ".join(style.aliases[:3])
        print(f"- {style.style_id}: {style.name} [{style.parent_category}] {aliases}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
