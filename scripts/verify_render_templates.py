from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.renderers.board_templates import BOARD_TEMPLATES


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        repo_root = Path(__file__).resolve().parents[1]
        ensure_default_project_files(root)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(repo_root / "src")

        for template_id, template in BOARD_TEMPLATES.items():
            output = _render_template(root, env, template_id)
            expected_categories = ", ".join(template.default_categories)
            assert f"Render template: {template_id}" in output
            assert f"Render categories: {expected_categories}" in output
            assert "Board PNG:" in output
            assert "Board SVG:" in output
            assert "Board HTML:" in output
            rendered = list((root / "outputs").glob(f"*/board-{template_id}-clean-fit-*.png"))
            assert rendered, output

        override_output = _render_template(root, env, "full-outfit", categories="top,bottom")
        assert "Render template: full-outfit" in override_output
        assert "Render categories: top, bottom" in override_output

    print("Render templates verification passed: CLI template selection, defaults, overrides, and output parity")
    return 0


def _render_template(root: Path, env: dict[str, str], template_id: str, categories: str | None = None) -> str:
    command = [
        sys.executable,
        "-m",
        "outfit_scout.cli",
        "render-board",
        "--style",
        "Clean fit",
        "--scene",
        "通勤",
        "--budget",
        "300",
        "--format",
        "all",
        "--template",
        template_id,
        "--output-dir",
        str(root / "outputs"),
        "--product-library",
        str(root / "data/product_library.csv"),
    ]
    if categories:
        command.extend(["--categories", categories])
    result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, check=False)
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    return output


if __name__ == "__main__":
    raise SystemExit(main())
