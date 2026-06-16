from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


DEFAULT_BROWSER_CANDIDATES = [
    Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
    Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
    Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
    Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
]


@dataclass(frozen=True)
class PngExportResult:
    path: Path
    browser_path: Path


def export_svg_to_png(
    svg_path: Path,
    png_path: Path | None = None,
    browser_path: Path | None = None,
    width: int = 1080,
    height: int = 1350,
) -> PngExportResult:
    if not svg_path.exists():
        raise FileNotFoundError(f"SVG not found: {svg_path}")

    browser = browser_path or find_browser()
    if browser is None:
        raise FileNotFoundError(
            "No supported browser found for PNG export. Install Microsoft Edge or Chrome, "
            "or add a Pillow-based exporter later."
        )

    png_path = png_path or svg_path.with_suffix(".png")
    png_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="outfit-scout-browser-") as profile_dir:
        command = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--disable-gpu-compositing",
            "--disable-d3d11",
            "--disable-dev-shm-usage",
            "--disable-features=UseSkiaRenderer,Vulkan,CanvasOopRasterization,UseDawn,DawnGraphite",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile_dir}",
            f"--window-size={width},{height}",
            f"--screenshot={png_path.resolve()}",
            svg_path.resolve().as_uri(),
        ]
        result = subprocess.run(command, capture_output=True, timeout=30, check=False)
        if result.returncode != 0:
            stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""
            stdout = result.stdout.decode("utf-8", errors="replace") if result.stdout else ""
            message = (stderr or stdout or "unknown browser screenshot error").strip()
            raise RuntimeError(f"PNG export failed: {message}")
    if not png_path.exists() or png_path.stat().st_size == 0:
        raise RuntimeError(f"PNG export did not create a valid file: {png_path}")
    return PngExportResult(path=png_path, browser_path=browser)


def find_browser() -> Path | None:
    for candidate in DEFAULT_BROWSER_CANDIDATES:
        if candidate.exists():
            return candidate
    return None
