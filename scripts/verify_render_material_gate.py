from __future__ import annotations

import contextlib
import io
import os
import tempfile
from pathlib import Path

from outfit_scout.cli import main
from outfit_scout.config import ensure_default_project_files


def main_verify() -> int:
    original_cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        os.chdir(root)
        try:
            ok_exit, ok_output = _run_cli(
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
            assert ok_exit == 0
            assert "Material gate:" in ok_output
            assert "WARN=1" in ok_output
            assert "ERROR=0" in ok_output
            assert "default render excludes them" in ok_output
            assert "Board SVG:" in ok_output

            bad_library = root / "data/bad_product_library.csv"
            bad_library.write_text(
                "\n".join(
                    [
                        "product_id,name,category,price,image_path,source,authorization_status,style_tags,scene_tags,colors,notes",
                        "bad-top,Bad Top,top,abc,data/materials/missing.png,manual,usable,Clean fit,通勤,white,bad row",
                    ]
                ),
                encoding="utf-8",
            )
            bad_exit, bad_output = _run_cli(
                [
                    "render-board",
                    "--style",
                    "Clean fit",
                    "--scene",
                    "通勤",
                    "--product-library",
                    str(bad_library),
                    "--format",
                    "svg",
                ]
            )
            assert bad_exit == 1
            assert "Render stopped" in bad_output
            assert "[ERROR] bad-top" in bad_output

            skip_exit, skip_output = _run_cli(
                [
                    "render-board",
                    "--style",
                    "Clean fit",
                    "--scene",
                    "通勤",
                    "--product-library",
                    str(bad_library),
                    "--format",
                    "svg",
                    "--skip-material-check",
                ]
            )
            assert skip_exit == 0
            assert "Material gate:" not in skip_output
            assert "Board SVG:" in skip_output
        finally:
            os.chdir(original_cwd)

    print("Render material gate verification passed: pre-render checks, blocking, and skip override")
    return 0


def _run_cli(args: list[str]) -> tuple[int, str]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exit_code = main(args)
    return exit_code, buffer.getvalue()


if __name__ == "__main__":
    raise SystemExit(main_verify())
