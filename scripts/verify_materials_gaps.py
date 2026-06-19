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
            gaps_exit, gaps_output = _run_cli(
                [
                    "materials",
                    "gaps",
                    "--style",
                    "Clean fit",
                    "--scene",
                    "通勤",
                    "--budget",
                    "300",
                    "--categories",
                    "top,bottom,accessory",
                ]
            )
            assert gaps_exit == 0
            assert "[top] demo-only" in gaps_output
            assert "--replace-product-id demo-clean-shirt" in gaps_output
            assert "[accessory] missing" in gaps_output
            assert "--category accessory" in gaps_output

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
            assert add_exit == 0, add_output

            ready_exit, ready_output = _run_cli(
                [
                    "materials",
                    "gaps",
                    "--style",
                    "Clean fit",
                    "--scene",
                    "通勤",
                    "--categories",
                    "top",
                ]
            )
            assert ready_exit == 0
            assert "[top] ready" in ready_output
            assert "demo placeholder" not in ready_output
            assert "Result: publishable non-demo materials are ready" in ready_output
        finally:
            os.chdir(original_cwd)

    print("Materials gaps verification passed: demo-only, missing, ready states and suggestions")
    return 0


def _run_cli(args: list[str]) -> tuple[int, str]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exit_code = main(args)
    return exit_code, buffer.getvalue()


if __name__ == "__main__":
    raise SystemExit(main_verify())
