from __future__ import annotations

import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import load_product_library, match_products
from outfit_scout.renderers.board_svg_renderer import render_board_html, render_board_svg


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        products = load_product_library(root / "data/product_library.csv")
        matches = match_products(products, style="Clean fit", scene="通勤", budget=300)
        rendered = render_board_svg(matches, style="Clean fit", scene="通勤", budget=300, output_root=root / "outputs")
        assert rendered.path.exists()
        assert "split-reference" in rendered.path.name
        assert rendered.product_count >= 4
        content = rendered.path.read_text(encoding="utf-8")
        assert "<svg" in content
        assert "300元内 / 白底商品清单" in content
        assert "OUTFIT BOARD" in content
        assert "SPLIT REFERENCE" in content
        assert "完整搭配预览" in content
        assert "单品拆解" in content
        assert "白色宽松衬衫" in content
        assert "<image href=" in content
        assert "不使用平台博主图" in content

        html = render_board_html(matches, style="Clean fit", scene="通勤", budget=300, output_root=root / "outputs")
        assert html.path.exists()
        html_content = html.path.read_text(encoding="utf-8")
        assert "<!doctype html>" in html_content
        assert "board" in html_content
        assert "<svg" in html_content
        assert "<image href=" in html_content

        compact = render_board_svg(
            matches,
            style="Clean fit",
            scene="通勤",
            budget=300,
            output_root=root / "outputs",
            categories=["top", "bottom"],
            template="two-piece",
        )
        compact_content = compact.path.read_text(encoding="utf-8")
        assert "two-piece" in compact.path.name
        assert compact.product_count == 2
        assert "TWO PIECE" in compact_content
        assert "本次展示：上衣 / 下装" in compact_content
        assert "鞋待匹配" not in compact_content
        assert "包待匹配" not in compact_content
        assert "配饰待匹配" not in compact_content

    print("Stage 2 render verification passed: SVG and HTML board draft export")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
