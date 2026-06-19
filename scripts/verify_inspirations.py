from __future__ import annotations

import os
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
        inspiration_path = root / "data/inspirations.csv"
        assert inspiration_path.exists()

        _run(root, env, "xhs", "https://xhs.example/note/1", "Clean commute look")
        _run(root, env, "douyin", "https://douyin.example/video/1", "Short top daily look")
        _run(root, env, "instagram", "https://instagram.example/p/1", "Minimal outfit reference")

        list_output = _cli(
            root,
            env,
            [
                "inspirations",
                "list",
                "--inspirations",
                str(inspiration_path),
                "--platform",
                "xhs",
            ],
        )
        assert "xhs-0001" in list_output
        assert "priority=1" in list_output
        assert "short top + cargo pants + sneakers + small bag" in list_output

        formula_output = _cli(root, env, ["inspirations", "formulas", "--inspirations", str(inspiration_path)])
        assert "Rows: 3" in formula_output
        assert "count=3" in formula_output
        assert "platforms=douyin, instagram, xhs" in formula_output

        brief_path = root / "references/inspirations/test-brief.md"
        inspect_output = _cli(
            root,
            env,
            [
                "inspirations",
                "inspect-image",
                "--image",
                str(root / "data/materials/demo-clean-shirt.png"),
                "--id",
                "test-brief",
                "--title",
                "Demo shirt outfit",
                "--style",
                "Clean fit",
                "--scene",
                "通勤",
                "--formula",
                "black tee + wide-leg pants + sneakers",
                "--item",
                "top=black logo tee",
                "--keywords",
                "top=black tee women|black logo t-shirt",
                "--crop",
                "top=10,10,120,120",
                "--output",
                str(brief_path),
            ],
        )
        assert "Shopping brief:" in inspect_output
        brief = brief_path.read_text(encoding="utf-8")
        assert "Demo shirt outfit" in brief
        assert "black logo tee" in brief
        assert "black tee women" in brief
        assert "`10,10,120,120`" in brief
        assert "Dimensions: 420x420" in brief

    print("Inspirations verification passed: add, list, formula summary, inspect-image, and priority platform defaults")
    return 0


def _run(root: Path, env: dict[str, str], platform: str, source: str, title: str) -> None:
    output = _cli(
        root,
        env,
        [
            "inspirations",
            "add",
            "--platform",
            platform,
            "--source",
            source,
            "--title",
            title,
            "--style",
            "Clean fit",
            "--scene",
            "通勤",
            "--formula",
            "short top + cargo pants + sneakers + small bag",
            "--categories",
            "top,bottom,shoes,bag",
            "--colors",
            "black|white|beige",
            "--notes",
            "manual inspiration only",
            "--inspirations",
            str(root / "data/inspirations.csv"),
        ],
    )
    assert "Added inspiration:" in output
    assert "internal reference only" in output


def _cli(root: Path, env: dict[str, str], args: list[str]) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "outfit_scout.cli", *args],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    return output


if __name__ == "__main__":
    raise SystemExit(main())
