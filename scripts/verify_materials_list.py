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
            all_output = _run_cli(["materials", "list"])
            assert "Product materials: data\\product_library.csv" in all_output or "Product materials: data/product_library.csv" in all_output
            assert "Rows shown: 5 of 5 filtered / 5 total" in all_output
            assert "Category counts:" in all_output
            assert "Authorization counts:" in all_output
            assert "demo-hair-clip" in all_output

            publishable_output = _run_cli(["materials", "list", "--publishable-only"])
            assert "Rows shown: 4 of 4 filtered / 5 total" in publishable_output
            assert "demo-hair-clip" not in publishable_output

            top_output = _run_cli(["materials", "list", "--category", "top"])
            assert "Rows shown: 1 of 1 filtered / 5 total" in top_output
            assert "demo-clean-shirt" in top_output
            assert "demo-straight-pants" not in top_output
        finally:
            os.chdir(original_cwd)

    print("Materials list verification passed: inventory listing and filters")
    return 0


def _run_cli(args: list[str]) -> str:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exit_code = main(args)
    assert exit_code == 0
    return buffer.getvalue()


if __name__ == "__main__":
    raise SystemExit(main_verify())
