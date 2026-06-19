from __future__ import annotations

import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(repo_root / "src")

        output = _run_cli(
            root,
            env,
            [
                "materials",
                "crop-review",
                "--category",
                "top",
                "--publishable-only",
                "--limit",
                "1",
            ],
        )
        assert "Crop review:" in output
        assert "Rows selected: 1" in output
        assert "demo-clean-shirt" in output
        assert "CSV unchanged" in output
        preview_files = list((root / "outputs").glob("*/crop-preview-demo-clean-shirt.png"))
        assert len(preview_files) == 1
        assert preview_files[0].stat().st_size > 1000
        assert _row(root, "demo-clean-shirt").get("crop_left_pct") in {"", None}

        targeted = _run_cli(
            root,
            env,
            [
                "materials",
                "crop-review",
                "--product-id",
                "demo-clean-shirt",
                "--product-id",
                "demo-straight-pants",
                "--limit",
                "5",
            ],
        )
        assert "Rows selected: 2" in targeted
        assert "demo-clean-shirt" in targeted
        assert "demo-straight-pants" in targeted

        empty = _run_cli(
            root,
            env,
            [
                "materials",
                "crop-review",
                "--category",
                "accessory",
                "--publishable-only",
            ],
        )
        assert "Rows selected: 0" in empty
        assert "No materials matched" in empty

    print("Materials crop review verification passed: filters, previews, and no CSV edits")
    return 0


def _run_cli(root: Path, env: dict[str, str], args: list[str]) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "outfit_scout.cli", *args],
        cwd=root,
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )
    return result.stdout


def _row(root: Path, product_id: str) -> dict[str, str]:
    with (root / "data/product_library.csv").open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["product_id"] == product_id:
                return row
    raise AssertionError(f"missing row: {product_id}")


if __name__ == "__main__":
    raise SystemExit(main())
