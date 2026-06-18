from __future__ import annotations

import contextlib
import io
import os
import tempfile
from pathlib import Path

from outfit_scout.cli import main
from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import load_product_library, match_products, validate_product_library


def main_verify() -> int:
    original_cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        os.chdir(root)
        try:
            source_image = root / "my-owned-shirt.png"
            source_image.write_bytes((root / "data/materials/demo-clean-shirt.png").read_bytes())

            add_exit, add_output = _run_cli(
                [
                    "materials",
                    "add-local-image",
                    "--image",
                    str(source_image),
                    "--replace-product-id",
                    "demo-clean-shirt",
                    "--authorization-status",
                    "own",
                    "--source",
                    "self-owned-test",
                    "--notes",
                    "verified local replacement",
                ]
            )
            assert add_exit == 0
            assert "Replaced local material: demo-clean-shirt" in add_output
            assert "Publishable matching: yes" in add_output

            products = load_product_library(root / "data/product_library.csv")
            replaced = next(product for product in products if product.product_id == "demo-clean-shirt")
            assert replaced.authorization_status == "own"
            assert replaced.source == "self-owned-test"
            assert replaced.image_path == "data/materials/local/demo-clean-shirt.png"
            assert (root / replaced.image_path).exists()

            matches = match_products(products, style="Clean fit", scene="通勤", budget=300, include_internal=False)
            assert any(match.product.product_id == "demo-clean-shirt" for match in matches["top"])

            report = validate_product_library(root / "data/product_library.csv", project_root=root)
            assert report.error_count == 0
            assert not any(issue.product_id == "demo-clean-shirt" and issue.field == "source" for issue in report.issues)

            check_exit, check_output = _run_cli(["materials", "check"])
            assert check_exit == 0
            assert "ERROR=0" in check_output

            render_exit, render_output = _run_cli(
                [
                    "render-board",
                    "--style",
                    "Clean fit",
                    "--scene",
                    "通勤",
                    "--budget",
                    "300",
                    "--format",
                    "svg",
                ]
            )
            assert render_exit == 0
            assert "Board SVG:" in render_output
        finally:
            os.chdir(original_cwd)

    print("Materials local image verification passed: replace demo, check, match, and render")
    return 0


def _run_cli(args: list[str]) -> tuple[int, str]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exit_code = main(args)
    return exit_code, buffer.getvalue()


if __name__ == "__main__":
    raise SystemExit(main_verify())
