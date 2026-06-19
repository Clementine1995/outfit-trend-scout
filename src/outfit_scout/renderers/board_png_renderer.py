from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from outfit_scout.products import Product, ProductMatch, REQUIRED_CATEGORIES
from outfit_scout.renderers.board_templates import get_board_template


@dataclass(frozen=True)
class RenderedPng:
    path: Path
    product_count: int


@dataclass(frozen=True)
class RenderedCropPreview:
    path: Path
    product_id: str


def render_board_png(
    matches: dict[str, list[ProductMatch]],
    style: str,
    scene: str,
    budget: int | None,
    output_root: Path,
    report_date: date | None = None,
    categories: list[str] | None = None,
    template: str = "split-reference",
    show_prices: bool = False,
) -> RenderedPng:
    board_template = get_board_template(template)
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    png_path = output_dir / f"board-{_ascii_slug(template)}-{_ascii_slug(style)}-{_ascii_slug(scene)}.png"
    selected_categories = categories or REQUIRED_CATEGORIES
    selected = _select_products(matches, selected_categories)
    payload = {
        "style": style,
        "scene": scene,
        "budget": budget,
        "output": str(png_path.resolve()),
        "categories": selected_categories,
        "template": template,
        "template_label": board_template.label,
        "show_prices": show_prices,
        "products": [_match_to_payload(match) for match in selected],
    }
    renderer_output = _run_powershell_renderer(payload)
    if not png_path.exists() or png_path.stat().st_size == 0:
        raise RuntimeError(f"PNG renderer did not create a valid file: {png_path}\n{renderer_output}")
    return RenderedPng(path=png_path, product_count=len(selected))


def render_product_crop_preview(
    product: Product,
    output_root: Path,
    report_date: date | None = None,
    crop_left_pct: float | None = None,
    crop_top_pct: float | None = None,
    crop_right_pct: float | None = None,
    crop_bottom_pct: float | None = None,
    padding_pct: float | None = None,
) -> RenderedCropPreview:
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    png_path = output_dir / f"crop-preview-{_ascii_slug(product.product_id)}.png"
    payload = {
        "output": str(png_path.resolve()),
        "product": _product_to_payload(
            product,
            crop_left_pct=crop_left_pct,
            crop_top_pct=crop_top_pct,
            crop_right_pct=crop_right_pct,
            crop_bottom_pct=crop_bottom_pct,
            padding_pct=padding_pct,
        ),
    }
    renderer_output = _run_powershell_crop_preview(payload)
    if not png_path.exists() or png_path.stat().st_size == 0:
        raise RuntimeError(f"Crop preview renderer did not create a valid file: {png_path}\n{renderer_output}")
    return RenderedCropPreview(path=png_path, product_id=product.product_id)


def _select_products(matches: dict[str, list[ProductMatch]], categories: list[str]) -> list[ProductMatch]:
    selected = []
    for category in categories:
        category_matches = matches.get(category, [])
        if category_matches:
            selected.append(category_matches[0])
    return selected


def _match_to_payload(match: ProductMatch) -> dict[str, object]:
    return _product_to_payload(match.product)


def _product_to_payload(
    product: Product,
    crop_left_pct: float | None = None,
    crop_top_pct: float | None = None,
    crop_right_pct: float | None = None,
    crop_bottom_pct: float | None = None,
    padding_pct: float | None = None,
) -> dict[str, object]:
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
        "demo": product.demo,
        "authorization_status": product.authorization_status,
        "crop_left_pct": product.crop_left_pct if crop_left_pct is None else crop_left_pct,
        "crop_top_pct": product.crop_top_pct if crop_top_pct is None else crop_top_pct,
        "crop_right_pct": product.crop_right_pct if crop_right_pct is None else crop_right_pct,
        "crop_bottom_pct": product.crop_bottom_pct if crop_bottom_pct is None else crop_bottom_pct,
        "padding_pct": product.padding_pct if padding_pct is None else padding_pct,
    }


def _run_powershell_renderer(payload: dict[str, object]) -> str:
    with tempfile.TemporaryDirectory(prefix="outfit-scout-png-") as temp_dir:
        temp_path = Path(temp_dir)
        payload_path = temp_path / "payload.json"
        script_path = temp_path / "render-board.ps1"
        payload_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8-sig")
        renderer = SINGLE_OUTFIT_CARD_RENDERER if payload.get("template") == "single-outfit-card" else POWERSHELL_RENDERER
        script_path.write_text(renderer, encoding="utf-8-sig")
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


def _run_powershell_crop_preview(payload: dict[str, object]) -> str:
    with tempfile.TemporaryDirectory(prefix="outfit-scout-crop-") as temp_dir:
        temp_path = Path(temp_dir)
        payload_path = temp_path / "payload.json"
        script_path = temp_path / "crop-preview.ps1"
        payload_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8-sig")
        script_path.write_text(CROP_PREVIEW_RENDERER, encoding="utf-8-sig")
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
            message = (stderr or stdout or "unknown PowerShell crop preview error").strip()
            raise RuntimeError(f"Crop preview export failed: {message}")
        stdout = result.stdout.decode("utf-8", errors="replace") if result.stdout else ""
        stderr = result.stderr.decode("utf-8", errors="replace") if result.stderr else ""
        return "\n".join(part for part in [stdout.strip(), stderr.strip()] if part)


def _ascii_slug(value: str) -> str:
    cleaned = "".join(char.lower() if char.isascii() and char.isalnum() else "-" for char in value.strip())
    return "-".join(part for part in cleaned.split("-") if part) or "board"


SINGLE_OUTFIT_CARD_RENDERER = r"""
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

function StrokeRect([int]$x, [int]$y, [int]$w, [int]$h, [string]$stroke, [int]$lineWidth = 2) {
    $pen = Pen $stroke $lineWidth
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

function ClipText([string]$text, [int]$maxChars) {
    if ($text.Length -le $maxChars) { return $text }
    return $text.Substring(0, [Math]::Max(0, $maxChars - 1)) + "..."
}

function NameLines([string]$text, [int]$lineChars = 9) {
    $clean = $text.Trim()
    if ($clean.Length -le $lineChars) { return @($clean, "") }
    $breakAt = $clean.LastIndexOf(" ", [Math]::Min($lineChars, $clean.Length - 1))
    if ($breakAt -lt 5) { $breakAt = $lineChars }
    $first = $clean.Substring(0, $breakAt).Trim()
    $rest = $clean.Substring($breakAt).Trim()
    if ($rest.Length -gt $lineChars) {
        $rest = ClipText $rest $lineChars
    }
    return @($first, $rest)
}

function CategoryTitle([string]$category) {
    switch ($category) {
        "top" { return "TOP" }
        "bottom" { return "BOTTOM" }
        "shoes" { return "SHOES" }
        "bag" { return "BAG" }
        "accessory" { return "ACCESSORY" }
        default { return $category.ToUpperInvariant() }
    }
}

function NumberValue([object]$value) {
    if ($null -eq $value) { return 0.0 }
    $text = ([string]$value).Trim()
    if (-not $text) { return 0.0 }
    return [double]$text
}

function CropBounds([System.Drawing.Bitmap]$img, [object]$product) {
    if (-not $product) {
        return New-Object System.Drawing.Rectangle 0, 0, $img.Width, $img.Height
    }
    $leftPct = NumberValue $product.crop_left_pct
    $topPct = NumberValue $product.crop_top_pct
    $rightPct = NumberValue $product.crop_right_pct
    $bottomPct = NumberValue $product.crop_bottom_pct
    if (($leftPct + $topPct + $rightPct + $bottomPct) -le 0) {
        return New-Object System.Drawing.Rectangle 0, 0, $img.Width, $img.Height
    }
    $left = [int]($img.Width * $leftPct / 100.0)
    $top = [int]($img.Height * $topPct / 100.0)
    $right = [int]($img.Width - ($img.Width * $rightPct / 100.0))
    $bottom = [int]($img.Height - ($img.Height * $bottomPct / 100.0))
    $left = [Math]::Max(0, [Math]::Min($img.Width - 2, $left))
    $top = [Math]::Max(0, [Math]::Min($img.Height - 2, $top))
    $right = [Math]::Max($left + 1, [Math]::Min($img.Width, $right))
    $bottom = [Math]::Max($top + 1, [Math]::Min($img.Height, $bottom))
    return New-Object System.Drawing.Rectangle $left, $top, ($right - $left), ($bottom - $top)
}

function DrawImageFit([object]$product, [int]$x, [int]$y, [int]$w, [int]$h, [string]$fallback) {
    $path = if ($product) { [string]$product.resolved_image_path } else { "" }
    if ($path -and (Test-Path -LiteralPath $path)) {
        $img = [System.Drawing.Bitmap]::FromFile($path)
        try {
            $source = CropBounds $img $product
            $padding = [int]([Math]::Min($w, $h) * (NumberValue $product.padding_pct) / 100.0)
            $fitX = $x + $padding
            $fitY = $y + $padding
            $fitW = [Math]::Max(1, $w - ($padding * 2))
            $fitH = [Math]::Max(1, $h - ($padding * 2))
            $scale = [Math]::Min($fitW / $source.Width, $fitH / $source.Height)
            $drawW = [int]($source.Width * $scale)
            $drawH = [int]($source.Height * $scale)
            $drawX = [int]($x + (($w - $drawW) / 2))
            $drawY = [int]($y + (($h - $drawH) / 2))
            $destRect = New-Object System.Drawing.Rectangle $drawX, $drawY, $drawW, $drawH
            $g.DrawImage($img, $destRect, $source, [System.Drawing.GraphicsUnit]::Pixel)
        }
        finally {
            $img.Dispose()
        }
    } else {
        DrawCenteredText $fallback $x $y $w $h 16 "#7c625b"
    }
}

function ProductFor([string]$category) {
    return $payload.products | Where-Object { $_.category -eq $category } | Select-Object -First 1
}

function DrawSoftCard([int]$x, [int]$y, [int]$w, [int]$h, [string]$fill = "#fffaf4") {
    FillRect $x $y $w $h $fill
    StrokeRect $x $y $w $h "#dcc4bb" 2
}

function DrawProductCard([string]$category, [int]$x, [int]$y, [int]$w, [int]$h) {
    $product = ProductFor $category
    DrawSoftCard $x $y $w $h "#fffdf9"
    DrawCenteredText (CategoryTitle $category) ($x + 20) ($y + 18) ($w - 40) 28 22 "#261f1d" $false
    $imageH = [Math]::Max(110, $h - 118)
    if ($product) {
        $nameLines = NameLines ([string]$product.name) 18
        DrawImageFit $product ($x + 26) ($y + 58) ($w - 52) $imageH "Missing"
        $detail = if ([bool]$payload.show_prices -and $product.price) { "$($product.price) CNY" } else { "Local material" }
    } else {
        $nameLines = @("Missing $(CategoryTitle $category)", "")
        $detail = "Add material"
        DrawCenteredText "Missing" ($x + 26) ($y + 58) ($w - 52) $imageH 15 "#7c625b"
    }
    $textY = $y + $h - 56
    DrawCenteredText $nameLines[0] ($x + 18) $textY ($w - 36) 24 20 "#261f1d" $true
    if ($nameLines[1]) {
        DrawCenteredText $nameLines[1] ($x + 18) ($textY + 24) ($w - 36) 22 18 "#261f1d" $true
    } else {
        DrawCenteredText $detail ($x + 18) ($textY + 26) ($w - 36) 22 15 "#7c625b" $false
    }
}

function DrawListCard([string]$category, [int]$x, [int]$y, [int]$w, [int]$h) {
    $product = ProductFor $category
    DrawSoftCard $x $y $w $h "#fffdf9"
    DrawText (CategoryTitle $category) ($x + 18) ($y + 18) 18 "#a45f68" $true
    if ($product) {
        $nameLines = NameLines ([string]$product.name) 12
        DrawImageFit $product ($x + 18) ($y + 48) 92 ($h - 64) "Missing"
        DrawText $nameLines[0] ($x + 126) ($y + 56) 20 "#261f1d" $true
        if ($nameLines[1]) {
            DrawText $nameLines[1] ($x + 126) ($y + 82) 20 "#261f1d" $true
        }
        DrawText "Local material" ($x + 126) ($y + $h - 30) 15 "#7c625b"
    } else {
        DrawCenteredText "Missing" ($x + 18) ($y + 48) 92 ($h - 64) 15 "#7c625b"
        DrawText "Add material" ($x + 126) ($y + 68) 18 "#261f1d" $true
    }
}

try {
    FillRect 0 0 $width $height "#efced1"
    FillRect 34 34 1012 1282 "#fffaf2"
    StrokeRect 34 34 1012 1282 "#dfaeb2" 2

    $title = ClipText "$($payload.scene) / $($payload.style)" 18
    DrawText "FORMULA 01" 86 70 28 "#c66f78" $true
    DrawCenteredText "一套照着买" 410 82 260 54 36 "#261f1d" $true
    DrawCenteredText $title 94 142 888 82 58 "#261f1d" $true
    FillRect 770 76 90 44 "#fff0b8"
    StrokeRect 770 76 90 44 "#e8c874" 2
    DrawCenteredText "约会" 770 76 90 44 22 "#261f1d" $true
    FillRect 872 76 90 44 "#fff0b8"
    StrokeRect 872 76 90 44 "#e8c874" 2
    DrawCenteredText "通勤" 872 76 90 44 22 "#261f1d" $true
    DrawCenteredText "TOP + BOTTOM + SHOES + BAG" 168 232 744 38 24 "#a45f68" $false
    $budgetText = if ($payload.budget) { "Budget $($payload.budget)" } else { "Budget optional" }
    DrawCenteredText $budgetText 418 272 244 34 19 "#8d6b63" $false

    DrawSoftCard 70 330 620 760 "#fffdf9"
    DrawCenteredText "LOOK PREVIEW" 108 364 544 32 26 "#261f1d" $true
    DrawCenteredText "local product composition / no platform images" 108 404 544 24 18 "#7c625b" $false
    $shadowBrush = Brush "#e2d1ca"
    $g.FillEllipse($shadowBrush, 176, 1006, 420, 52)
    $shadowBrush.Dispose()

    $placements = @{
        top = @{x=250; y=458; w=270; h=210}
        bottom = @{x=262; y=664; w=244; h=310}
        shoes = @{x=122; y=928; w=250; h=112}
        bag = @{x=522; y=596; w=132; h=118}
        accessory = @{x=532; y=782; w=96; h=96}
    }
    foreach ($category in $payload.categories) {
        $placement = $placements[$category]
        if (-not $placement) { continue }
        $product = ProductFor $category
        DrawSoftCard ([int]$placement.x - 10) ([int]$placement.y - 10) ([int]$placement.w + 20) ([int]$placement.h + 20) "#fffaf4"
        DrawImageFit $product ([int]$placement.x) ([int]$placement.y) ([int]$placement.w) ([int]$placement.h) "Missing $(CategoryTitle $category)"
    }

    DrawText "PRODUCT LIST" 736 332 26 "#261f1d" $true
    DrawListCard "top" 736 374 276 128
    DrawListCard "bottom" 736 516 276 128
    DrawListCard "shoes" 736 658 276 128
    DrawListCard "bag" 736 800 276 128
    DrawListCard "accessory" 736 942 276 128

    FillRect 76 1136 928 72 "#f6d9dc"
    StrokeRect 76 1136 928 72 "#dfaeb2" 2
    DrawText "Tips" 106 1156 22 "#a45f68" $true
    DrawText "prices hidden by default" 210 1158 20 "#5f504b"
    DrawText "local material only" 500 1158 20 "#5f504b"
    DrawText "missing items stay visible" 740 1158 20 "#5f504b"
    DrawText "Internal draft: references inform layout only; product materials come from the local library." 86 1252 18 "#8d6b63"

    $outputPath = [string]$OutputPath
    [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($outputPath)) | Out-Null
    $bmp.Save($outputPath, [System.Drawing.Imaging.ImageFormat]::Png)
    Write-Output "PNG_OUTPUT=$outputPath"
    Write-Output "PNG_EXISTS=$(Test-Path -LiteralPath $outputPath)"
}
finally {
    $g.Dispose()
    $bmp.Dispose()
}
"""


CROP_PREVIEW_RENDERER = r"""
param([string]$PayloadPath, [string]$OutputPath)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$payload = Get-Content -Raw -Encoding UTF8 -LiteralPath $PayloadPath | ConvertFrom-Json
$product = $payload.product
$width = 1080
$height = 720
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

function StrokeRect([int]$x, [int]$y, [int]$w, [int]$h, [string]$stroke, [int]$lineWidth = 2) {
    $pen = Pen $stroke $lineWidth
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

function NumberValue([object]$value) {
    if ($null -eq $value) { return 0.0 }
    $text = ([string]$value).Trim()
    if (-not $text) { return 0.0 }
    return [double]$text
}

function ManualCropBounds([System.Drawing.Bitmap]$img, [object]$item) {
    $leftPct = NumberValue $item.crop_left_pct
    $topPct = NumberValue $item.crop_top_pct
    $rightPct = NumberValue $item.crop_right_pct
    $bottomPct = NumberValue $item.crop_bottom_pct
    if (($leftPct + $topPct + $rightPct + $bottomPct) -le 0) {
        return New-Object System.Drawing.Rectangle 0, 0, $img.Width, $img.Height
    }
    $left = [int]($img.Width * $leftPct / 100.0)
    $top = [int]($img.Height * $topPct / 100.0)
    $right = [int]($img.Width - ($img.Width * $rightPct / 100.0))
    $bottom = [int]($img.Height - ($img.Height * $bottomPct / 100.0))
    $left = [Math]::Max(0, [Math]::Min($img.Width - 2, $left))
    $top = [Math]::Max(0, [Math]::Min($img.Height - 2, $top))
    $right = [Math]::Max($left + 1, [Math]::Min($img.Width, $right))
    $bottom = [Math]::Max($top + 1, [Math]::Min($img.Height, $bottom))
    return New-Object System.Drawing.Rectangle $left, $top, ($right - $left), ($bottom - $top)
}

function DrawImageRect([System.Drawing.Bitmap]$img, [System.Drawing.Rectangle]$source, [int]$x, [int]$y, [int]$w, [int]$h, [double]$paddingPct) {
    $padding = [int]([Math]::Min($w, $h) * $paddingPct / 100.0)
    $fitX = $x + $padding
    $fitY = $y + $padding
    $fitW = [Math]::Max(1, $w - ($padding * 2))
    $fitH = [Math]::Max(1, $h - ($padding * 2))
    $scale = [Math]::Min($fitW / $source.Width, $fitH / $source.Height)
    $drawW = [int]($source.Width * $scale)
    $drawH = [int]($source.Height * $scale)
    $drawX = [int]($fitX + (($fitW - $drawW) / 2))
    $drawY = [int]($fitY + (($fitH - $drawH) / 2))
    $destRect = New-Object System.Drawing.Rectangle $drawX, $drawY, $drawW, $drawH
    $g.DrawImage($img, $destRect, $source, [System.Drawing.GraphicsUnit]::Pixel)
}

try {
    FillRect 0 0 $width $height "#f4f1ea"
    FillRect 40 40 1000 640 "#fffdf8"
    StrokeRect 40 40 1000 640 "#d8d0c1" 2
    DrawText "CROP PREVIEW" 70 70 22 "#6d6a62" $true
    DrawText ([string]$product.name) 70 108 34 "#20201d" $true
    DrawText ([string]$product.product_id) 70 150 20 "#77736a"

    FillRect 70 200 430 360 "#fbfaf6"
    FillRect 580 200 430 360 "#fbfaf6"
    StrokeRect 70 200 430 360 "#e7e1d5" 2
    StrokeRect 580 200 430 360 "#e7e1d5" 2
    DrawText "Original" 70 168 22 "#20201d" $true
    DrawText "Adjusted crop" 580 168 22 "#20201d" $true

    $path = [string]$product.resolved_image_path
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Product image missing: $path"
    }
    $img = [System.Drawing.Bitmap]::FromFile($path)
    try {
        $full = New-Object System.Drawing.Rectangle 0, 0, $img.Width, $img.Height
        $crop = ManualCropBounds $img $product
        DrawImageRect $img $full 100 230 370 300 0
        DrawImageRect $img $crop 610 230 370 300 (NumberValue $product.padding_pct)
    }
    finally {
        $img.Dispose()
    }

    $params = "crop L/T/R/B: $($product.crop_left_pct)/$($product.crop_top_pct)/$($product.crop_right_pct)/$($product.crop_bottom_pct)  padding: $($product.padding_pct)"
    DrawText $params 70 606 20 "#68645c"

    $outputPath = [string]$OutputPath
    [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($outputPath)) | Out-Null
    $bmp.Save($outputPath, [System.Drawing.Imaging.ImageFormat]::Png)
    Write-Output "CROP_PREVIEW_OUTPUT=$outputPath"
}
finally {
    $g.Dispose()
    $bmp.Dispose()
}
"""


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

function StrokeRect([int]$x, [int]$y, [int]$w, [int]$h, [string]$stroke, [int]$lineWidth = 2) {
    $pen = Pen $stroke $lineWidth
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

function ClipText([string]$text, [int]$maxChars) {
    if ($text.Length -le $maxChars) { return $text }
    return $text.Substring(0, [Math]::Max(0, $maxChars - 1)) + "..."
}

function NameLines([string]$text, [int]$lineChars = 15) {
    $clean = $text.Trim()
    if ($clean.Length -le $lineChars) { return @($clean, "") }
    $breakAt = $clean.LastIndexOf(" ", [Math]::Min($lineChars, $clean.Length - 1))
    if ($breakAt -lt 5) { $breakAt = $lineChars }
    $first = $clean.Substring(0, $breakAt).Trim()
    $rest = $clean.Substring($breakAt).Trim()
    if ($rest.Length -gt $lineChars) {
        $rest = ClipText $rest $lineChars
    }
    return @($first, $rest)
}

function CategoryLabel([string]$category) {
    switch ($category) {
        "top" { return "上衣" }
        "bottom" { return "下装" }
        "shoes" { return "鞋" }
        "bag" { return "包" }
        "accessory" { return "配饰" }
        default { return $category }
    }
}

function GetContentBounds([System.Drawing.Bitmap]$img) {
    $minX = $img.Width
    $minY = $img.Height
    $maxX = -1
    $maxY = -1
    $step = [Math]::Max(1, [int]([Math]::Min($img.Width, $img.Height) / 180))
    for ($yy = 0; $yy -lt $img.Height; $yy += $step) {
        for ($xx = 0; $xx -lt $img.Width; $xx += $step) {
            $c = $img.GetPixel($xx, $yy)
            $isBackground = ($c.A -lt 16) -or ($c.R -ge 244 -and $c.G -ge 244 -and $c.B -ge 244)
            if (-not $isBackground) {
                if ($xx -lt $minX) { $minX = $xx }
                if ($yy -lt $minY) { $minY = $yy }
                if ($xx -gt $maxX) { $maxX = $xx }
                if ($yy -gt $maxY) { $maxY = $yy }
            }
        }
    }
    if ($maxX -lt 0 -or $maxY -lt 0) {
        return New-Object System.Drawing.Rectangle 0, 0, $img.Width, $img.Height
    }
    $pad = [Math]::Max(8, [int]([Math]::Min($img.Width, $img.Height) * 0.025))
    $left = [Math]::Max(0, $minX - $pad)
    $top = [Math]::Max(0, $minY - $pad)
    $right = [Math]::Min($img.Width - 1, $maxX + $pad)
    $bottom = [Math]::Min($img.Height - 1, $maxY + $pad)
    return New-Object System.Drawing.Rectangle $left, $top, ($right - $left + 1), ($bottom - $top + 1)
}

function NumberValue([object]$value) {
    if ($null -eq $value) { return 0.0 }
    $text = ([string]$value).Trim()
    if (-not $text) { return 0.0 }
    return [double]$text
}

function ManualCropBounds([System.Drawing.Bitmap]$img, [object]$product) {
    if (-not $product) { return $null }
    $leftPct = NumberValue $product.crop_left_pct
    $topPct = NumberValue $product.crop_top_pct
    $rightPct = NumberValue $product.crop_right_pct
    $bottomPct = NumberValue $product.crop_bottom_pct
    if (($leftPct + $topPct + $rightPct + $bottomPct) -le 0) { return $null }
    $left = [int]($img.Width * $leftPct / 100.0)
    $top = [int]($img.Height * $topPct / 100.0)
    $right = [int]($img.Width - ($img.Width * $rightPct / 100.0))
    $bottom = [int]($img.Height - ($img.Height * $bottomPct / 100.0))
    $left = [Math]::Max(0, [Math]::Min($img.Width - 2, $left))
    $top = [Math]::Max(0, [Math]::Min($img.Height - 2, $top))
    $right = [Math]::Max($left + 1, [Math]::Min($img.Width, $right))
    $bottom = [Math]::Max($top + 1, [Math]::Min($img.Height, $bottom))
    return New-Object System.Drawing.Rectangle $left, $top, ($right - $left), ($bottom - $top)
}

function DrawProductImageFit([object]$product, [int]$x, [int]$y, [int]$w, [int]$h, [string]$fallback) {
    $path = if ($product) { [string]$product.resolved_image_path } else { "" }
    if ($path -and (Test-Path -LiteralPath $path)) {
        $img = [System.Drawing.Bitmap]::FromFile($path)
        try {
            $bounds = ManualCropBounds $img $product
            if ($null -eq $bounds) {
                $bounds = GetContentBounds $img
            }
            $padding = [int]([Math]::Min($w, $h) * (NumberValue $product.padding_pct) / 100.0)
            $fitX = $x + $padding
            $fitY = $y + $padding
            $fitW = [Math]::Max(1, $w - ($padding * 2))
            $fitH = [Math]::Max(1, $h - ($padding * 2))
            $scale = [Math]::Min($fitW / $bounds.Width, $fitH / $bounds.Height)
            $drawW = [int]($bounds.Width * $scale)
            $drawH = [int]($bounds.Height * $scale)
            $drawX = [int]($fitX + (($fitW - $drawW) / 2))
            $drawY = [int]($fitY + (($fitH - $drawH) / 2))
            $destRect = New-Object System.Drawing.Rectangle $drawX, $drawY, $drawW, $drawH
            $g.DrawImage($img, $destRect, $bounds, [System.Drawing.GraphicsUnit]::Pixel)
        }
        finally {
            $img.Dispose()
        }
    } else {
        DrawCenteredText $fallback $x $y $w $h 18 "#817d72"
    }
}

function DrawSticker([object]$product, [string]$category, [int]$x, [int]$y, [int]$w, [int]$h) {
    FillRect ($x - 10) ($y - 10) ($w + 20) ($h + 20) "#ffffff"
    StrokeRect ($x - 10) ($y - 10) ($w + 20) ($h + 20) "#ece6da" 2
    DrawProductImageFit $product $x $y $w $h "$(CategoryLabel $category)待补"
}

try {
    FillRect 0 0 $width $height "#f4f1ea"
    FillRect 42 42 996 1266 "#fffdf8"
    StrokeRect 42 42 996 1266 "#d8d0c1" 2

    $title = ClipText "$($payload.scene) / $($payload.style)" 18
    $templateLabel = [string]$payload.template_label
    $showPrices = [bool]$payload.show_prices
    DrawText "OUTFIT BOARD" 74 76 22 "#6d6a62" $true
    DrawText $title 74 116 58 "#20201d" $true
    $subtitle = if ($showPrices -and $payload.budget) { "$($payload.budget)元内 / 单品拆解" } else { "单品拆解 / 价格隐藏" }
    DrawText $subtitle 76 188 25 "#69665f"
    FillRect 796 86 204 76 "#20201d"
    DrawCenteredText "一套照着买" 796 86 204 76 25 "#fffef8" $true
    DrawText $templateLabel 796 168 17 "#77736a" $true

    FillRect 70 260 574 842 "#fbfaf6"
    StrokeRect 70 260 574 842 "#e7e1d5" 2
    DrawText "完整搭配预览" 100 286 26 "#20201d" $true
    DrawText "商品图自动收白边，按穿搭关系摆放" 100 328 20 "#77736a"

    $previewPlacements = @{
        top = @{x=214; y=380; w=292; h=230}
        bottom = @{x=215; y=610; w=270; h=330}
        shoes = @{x=132; y=930; w=205; h=112}
        bag = @{x=458; y=520; w=145; h=130}
        accessory = @{x=470; y=728; w=112; h=136}
    }
    $shadowBrush = Brush "#ebe7dc"
    $g.FillEllipse($shadowBrush, 146, 1040, 420, 42)
    $shadowBrush.Dispose()
    foreach ($category in $payload.categories) {
        $placement = $previewPlacements[$category]
        if (-not $placement) { continue }
        $product = $payload.products | Where-Object { $_.category -eq $category } | Select-Object -First 1
        DrawSticker $product ([string]$category) ([int]$placement.x) ([int]$placement.y) ([int]$placement.w) ([int]$placement.h)
    }

    DrawText "单品清单" 674 286 26 "#20201d" $true
    DrawText "轻量标签，不默认显示价格" 674 328 20 "#77736a"
    $categories = @($payload.categories)
    $itemGap = if ($categories.Count -le 4) { 164 } else { 158 }
    for ($i = 0; $i -lt $categories.Count; $i++) {
        $category = $categories[$i]
        $product = $payload.products | Where-Object { $_.category -eq $category } | Select-Object -First 1
        $x = 674
        $y = 282 + ($i * $itemGap)
        FillRect $x $y 326 136 "#fffdf8"
        StrokeRect $x $y 326 136 "#e8e1d5" 2
        if ($product) {
            $nameLines = NameLines ([string]$product.name) 15
            DrawProductImageFit $product ($x + 18) ($y + 24) 86 86 "待补图"
            $detail = if ($showPrices -and $product.price) { "$($product.price)元" } else { "搭配单品" }
        } else {
            $nameLines = @((CategoryLabel $category), "")
            $name = "$(CategoryLabel $category)待补"
            $detail = "待补素材"
            DrawCenteredText "待补" ($x + 18) ($y + 24) 86 86 16 "#817d72"
        }
        DrawText "$(CategoryLabel $category)" ($x + 126) ($y + 22) 18 "#77736a" $true
        DrawText $nameLines[0] ($x + 126) ($y + 52) 23 "#20201d" $true
        if ($nameLines[1]) {
            DrawText $nameLines[1] ($x + 126) ($y + 80) 23 "#20201d" $true
            DrawText $detail ($x + 126) ($y + 108) 18 "#68645c"
        } else {
            DrawText $detail ($x + 126) ($y + 90) 19 "#68645c"
        }
    }

    FillRect 70 1142 930 72 "#20201d"
    DrawText "搜索词：$($payload.style) / $($payload.scene) / 一套照着买 / 内部素材" 102 1164 24 "#fffef8" $true
    DrawText "内部草稿：不使用平台博主图作为发布素材；AI 图只可作氛围或背景，不包装成真实试穿。" 76 1248 18 "#85827a"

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
