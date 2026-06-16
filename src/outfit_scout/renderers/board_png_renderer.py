from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from outfit_scout.products import ProductMatch, REQUIRED_CATEGORIES


@dataclass(frozen=True)
class RenderedPng:
    path: Path
    product_count: int


def render_board_png(
    matches: dict[str, list[ProductMatch]],
    style: str,
    scene: str,
    budget: int | None,
    output_root: Path,
    report_date: date | None = None,
) -> RenderedPng:
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    png_path = output_dir / f"board-{_ascii_slug(style)}-{_ascii_slug(scene)}.png"
    selected = _select_products(matches)
    payload = {
        "style": style,
        "scene": scene,
        "budget": budget,
        "output": str(png_path.resolve()),
        "products": [_match_to_payload(match) for match in selected],
    }
    renderer_output = _run_powershell_renderer(payload)
    if not png_path.exists() or png_path.stat().st_size == 0:
        raise RuntimeError(f"PNG renderer did not create a valid file: {png_path}\n{renderer_output}")
    return RenderedPng(path=png_path, product_count=len(selected))


def _select_products(matches: dict[str, list[ProductMatch]]) -> list[ProductMatch]:
    selected = []
    for category in REQUIRED_CATEGORIES:
        category_matches = matches.get(category, [])
        if category_matches:
            selected.append(category_matches[0])
    return selected


def _match_to_payload(match: ProductMatch) -> dict[str, object]:
    product = match.product
    image_path = Path(product.image_path)
    if not image_path.is_absolute():
        image_path = Path.cwd() / image_path
    return {
        "name": product.name,
        "category": product.category,
        "price": product.price,
        "image_path": product.image_path,
        "resolved_image_path": str(image_path.resolve()),
        "image_exists": image_path.exists(),
        "publishable": product.publishable,
        "authorization_status": product.authorization_status,
    }


def _run_powershell_renderer(payload: dict[str, object]) -> str:
    with tempfile.TemporaryDirectory(prefix="outfit-scout-png-") as temp_dir:
        temp_path = Path(temp_dir)
        payload_path = temp_path / "payload.json"
        script_path = temp_path / "render-board.ps1"
        payload_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8-sig")
        script_path.write_text(POWERSHELL_RENDERER, encoding="utf-8-sig")
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(script_path),
                "-PayloadPath",
                str(payload_path),
                "-OutputPath",
                str(payload["output"]),
            ],
            capture_output=True,
            timeout=30,
            check=False,
        )
        if result.returncode != 0:
            stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""
            stdout = result.stdout.decode("utf-8", errors="replace") if result.stdout else ""
            message = (stderr or stdout or "unknown PowerShell PNG renderer error").strip()
            raise RuntimeError(f"PNG export failed: {message}")
        stdout = result.stdout.decode("utf-8", errors="replace") if result.stdout else ""
        stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""
        return "\n".join(part for part in [stdout.strip(), stderr.strip()] if part)


def _slug(value: str) -> str:
    cleaned = "".join(char.lower() if char.isalnum() else "-" for char in value.strip())
    return "-".join(part for part in cleaned.split("-") if part) or "board"


def _ascii_slug(value: str) -> str:
    cleaned = "".join(char.lower() if char.isascii() and char.isalnum() else "-" for char in value.strip())
    return "-".join(part for part in cleaned.split("-") if part) or "board"


POWERSHELL_RENDERER = r"""
param([string]$PayloadPath, [string]$OutputPath)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$payload = Get-Content -Raw -Encoding UTF8 -LiteralPath $PayloadPath | ConvertFrom-Json
$width = 1080
$height = 1350
$bmp = New-Object System.Drawing.Bitmap $width, $height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

function ColorFromHex([string]$hex) {
    return [System.Drawing.ColorTranslator]::FromHtml($hex)
}

function Brush([string]$hex) {
    return New-Object System.Drawing.SolidBrush (ColorFromHex $hex)
}

function Pen([string]$hex, [float]$width = 1) {
    return New-Object System.Drawing.Pen (ColorFromHex $hex), $width
}

function FontYahei([float]$size, [System.Drawing.FontStyle]$style = [System.Drawing.FontStyle]::Regular) {
    return New-Object System.Drawing.Font -ArgumentList "Microsoft YaHei", $size, $style, ([System.Drawing.GraphicsUnit]::Pixel)
}

function FillRect([int]$x, [int]$y, [int]$w, [int]$h, [string]$fill) {
    $brush = Brush $fill
    $g.FillRectangle($brush, $x, $y, $w, $h)
    $brush.Dispose()
}

function StrokeRect([int]$x, [int]$y, [int]$w, [int]$h, [string]$stroke) {
    $pen = Pen $stroke 2
    $g.DrawRectangle($pen, $x, $y, $w, $h)
    $pen.Dispose()
}

function DrawText([string]$text, [float]$x, [float]$y, [float]$size, [string]$color, [bool]$bold = $false) {
    $style = if ($bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    $font = FontYahei $size $style
    $brush = Brush $color
    $g.DrawString($text, $font, $brush, $x, $y)
    $font.Dispose()
    $brush.Dispose()
}

function DrawCenteredText([string]$text, [float]$x, [float]$y, [float]$w, [float]$h, [float]$size, [string]$color, [bool]$bold = $false) {
    $style = if ($bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    $font = FontYahei $size $style
    $brush = Brush $color
    $format = New-Object System.Drawing.StringFormat
    $format.Alignment = [System.Drawing.StringAlignment]::Center
    $format.LineAlignment = [System.Drawing.StringAlignment]::Center
    $rect = New-Object System.Drawing.RectangleF $x, $y, $w, $h
    $g.DrawString($text, $font, $brush, $rect, $format)
    $format.Dispose()
    $font.Dispose()
    $brush.Dispose()
}

try {
    FillRect 0 0 $width $height "#f4f2eb"
    FillRect 48 48 984 1254 "#ffffff"
    StrokeRect 48 48 984 1254 "#d8d5ca"
    FillRect 80 80 920 118 "#f3f1ea"

    $budgetText = if ($payload.budget) { "$($payload.budget)元内" } else { "预算待筛" }
    DrawText "OUTFIT LIST" 104 100 22 "#8a4b2f" $true
    DrawText "$budgetText $($payload.scene)$($payload.style)" 104 137 46 "#22211e" $true
    FillRect 744 102 232 64 "#22211e"
    DrawCenteredText "一套照着买的白底清单" 744 102 232 64 24 "#fffdf7" $true
    DrawText "上衣 / 下装 / 鞋包 / 配饰，发布前人工确认价格和授权" 86 218 22 "#66645c"

    $slots = @(
        @{x=80; y=282; w=430; h=390; fallback="上衣"},
        @{x=570; y=282; w=430; h=390; fallback="下装"},
        @{x=80; y=710; w=280; h=340; fallback="鞋"},
        @{x=400; y=710; w=280; h=340; fallback="包"},
        @{x=720; y=710; w=280; h=340; fallback="配饰"}
    )

    for ($i = 0; $i -lt $slots.Count; $i++) {
        $slot = $slots[$i]
        $product = if ($i -lt $payload.products.Count) { $payload.products[$i] } else { $null }
        $accent = if ($i -lt 2) { "#8a4b2f" } else { "#55624c" }
        $x = [int]$slot.x
        $y = [int]$slot.y
        $w = [int]$slot.w
        $h = [int]$slot.h
        FillRect $x $y $w $h "#fbfaf7"
        StrokeRect $x $y $w $h "#d9d5c8"
        FillRect ($x + 18) ($y + 18) ($w - 36) ($h - 122) "#efeee8"
        StrokeRect ($x + 18) ($y + 18) ($w - 36) ($h - 122) "#cbc7b9"
        $accentBrush = Brush $accent
        $g.FillEllipse($accentBrush, ($x + 25), ($y + 27), 50, 50)
        $accentBrush.Dispose()
        DrawCenteredText "$($i + 1)" ($x + 25) ($y + 27) 50 50 24 "#fffdf7" $true

        if ($product) {
            $name = [string]$product.name
            $category = [string]$product.category
            $price = if ($product.price) { "$($product.price)元" } else { "价格待填" }
            $status = if ($product.publishable) { "可发布" } else { "仅内部参考" }
            $imagePath = [string]$product.image_path
            $resolvedImagePath = [string]$product.resolved_image_path
            $imageExists = [bool]$product.image_exists
        } else {
            $name = "$($slot.fallback)待匹配"
            $category = [string]$slot.fallback
            $price = "价格待填"
            $status = "待补素材"
            $imagePath = "替换为本地商品图"
            $resolvedImagePath = ""
            $imageExists = $false
        }

        DrawText $category ($x + $w - 118) ($y + 34) 22 $accent $true
        if ($imageExists -and (Test-Path -LiteralPath $resolvedImagePath)) {
            $img = [System.Drawing.Image]::FromFile($resolvedImagePath)
            try {
                $boxX = $x + 34
                $boxY = $y + 34
                $boxW = $w - 68
                $boxH = $h - 142
                $scale = [Math]::Min($boxW / $img.Width, $boxH / $img.Height)
                $drawW = [int]($img.Width * $scale)
                $drawH = [int]($img.Height * $scale)
                $drawX = [int]($boxX + (($boxW - $drawW) / 2))
                $drawY = [int]($boxY + (($boxH - $drawH) / 2))
                $g.DrawImage($img, $drawX, $drawY, $drawW, $drawH)
            }
            finally {
                $img.Dispose()
            }
        } else {
            DrawCenteredText $imagePath ($x + 28) ($y + 88) ($w - 56) 56 20 "#817d72"
        }
        DrawText $name ($x + 24) ($y + $h - 82) 24 "#252521" $true
        DrawText "$price · $status" ($x + 24) ($y + $h - 44) 21 "#66625a"
    }

    FillRect 80 1182 920 74 "#22211e"
    DrawText "搜索词：$($payload.style) / $($payload.scene) / 一套照着买 / 授权素材" 112 1204 24 "#fffdf7" $true
    DrawText "不使用平台博主图；不把 AI 真人图包装成真实试穿；价格和品牌发布前人工确认。" 86 1270 18 "#85827a"

    $outputPath = [string]$OutputPath
    [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($outputPath)) | Out-Null
    $bmp.Save($outputPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $exists = Test-Path -LiteralPath $outputPath
    Write-Output "PNG_OUTPUT=$outputPath"
    Write-Output "PNG_EXISTS=$exists"
    if (-not $exists) {
        throw "PNG file missing after Save: $outputPath"
    }
}
finally {
    $g.Dispose()
    $bmp.Dispose()
}
"""
