from __future__ import annotations

import struct
import tempfile
from datetime import date
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import load_product_library, match_products
from outfit_scout.renderers.board_png_renderer import render_board_png


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        products = load_product_library(root / "data/product_library.csv")
        matches = match_products(products, style="Clean fit", scene="通勤", budget=300)
        png = render_board_png(matches, style="Clean fit", scene="通勤", budget=300, output_root=root / "outputs")
        assert png.path.exists()
        assert "split-reference" in png.path.name
        assert png.path.stat().st_size > 1000
        assert _png_dimensions(png.path) == (1080, 1350)

        two_piece = render_board_png(
            matches,
            style="Clean fit",
            scene="通勤",
            budget=300,
            output_root=root / "outputs",
            categories=["top", "bottom"],
            template="two-piece",
        )
        assert two_piece.path.exists()
        assert "two-piece" in two_piece.path.name
        assert two_piece.product_count == 2
        assert two_piece.path.stat().st_size > 1000
        assert _png_dimensions(two_piece.path) == (1080, 1350)

        priced = render_board_png(
            matches,
            style="Clean fit",
            scene="通勤",
            budget=300,
            output_root=root / "outputs",
            report_date=date(2026, 1, 2),
            show_prices=True,
        )
        assert priced.path.exists()
        assert priced.path.stat().st_size > 1000
        assert _png_dimensions(priced.path) == (1080, 1350)

    print("Stage 2 PNG verification passed: Windows System.Drawing export")
    return 0


def _png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        signature = handle.read(8)
        assert signature == b"\x89PNG\r\n\x1a\n"
        length = struct.unpack(">I", handle.read(4))[0]
        chunk_type = handle.read(4)
        assert length == 13
        assert chunk_type == b"IHDR"
        width, height = struct.unpack(">II", handle.read(8))
        return width, height


if __name__ == "__main__":
    raise SystemExit(main())
