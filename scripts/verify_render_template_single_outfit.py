from __future__ import annotations

import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        repo_root = Path(__file__).resolve().parents[1]
        ensure_default_project_files(root)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(repo_root / "src")

        command = [
            sys.executable,
            "-m",
            "outfit_scout.cli",
            "render-board",
            "--style",
            "Clean fit",
            "--scene",
            "閫氬嫟",
            "--budget",
            "300",
            "--template",
            "single-outfit-card",
            "--format",
            "all",
            "--output-dir",
            str(root / "outputs"),
            "--product-library",
            str(root / "data/product_library.csv"),
        ]
        result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, check=False)
        output = result.stdout + result.stderr
        assert result.returncode == 0, output
        assert "Render template: single-outfit-card" in output
        assert "Board PNG:" in output
        assert "Board SVG:" in output
        assert "Board HTML:" in output

        output_files = list((root / "outputs").glob("*/board-single-outfit-card-clean-fit-*"))
        png_files = [path for path in output_files if path.suffix == ".png"]
        svg_files = [path for path in output_files if path.suffix == ".svg"]
        html_files = [path for path in output_files if path.suffix == ".html"]
        assert png_files, output
        assert svg_files, output
        assert html_files, output
        assert png_files[0].stat().st_size > 1000
        assert _png_dimensions(png_files[0]) == (1080, 1350)

    print("Single outfit template verification passed: CLI selection, PNG/SVG/HTML output, and dimensions")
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
