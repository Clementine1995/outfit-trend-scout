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

        preview = _run_cli(
            root,
            env,
            [
                "materials",
                "preview-crop",
                "--product-id",
                "demo-straight-pants",
                "--crop",
                "20,10,25,15",
                "--padding",
                "3",
            ],
        )
        assert "Crop preview:" in preview
        preview_files = list((root / "outputs").glob("*/crop-preview-demo-straight-pants.png"))
        assert preview_files
        assert preview_files[0].stat().st_size > 1000
        assert _row(root, "demo-straight-pants").get("crop_left_pct") in {"", None}

        set_output = _run_cli(
            root,
            env,
            [
                "materials",
                "set-crop",
                "--product-id",
                "demo-straight-pants",
                "--crop",
                "20,10,25,15",
                "--padding",
                "3",
            ],
        )
        assert "Updated crop metadata: demo-straight-pants" in set_output
        updated = _row(root, "demo-straight-pants")
        assert updated["crop_left_pct"] == "20"
        assert updated["crop_top_pct"] == "10"
        assert updated["crop_right_pct"] == "25"
        assert updated["crop_bottom_pct"] == "15"
        assert updated["padding_pct"] == "3"

        check_output = _run_cli(root, env, ["materials", "check"])
        assert "ERROR=0" in check_output

    print("Materials crop preview verification passed: preview, set-crop, and validation")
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
