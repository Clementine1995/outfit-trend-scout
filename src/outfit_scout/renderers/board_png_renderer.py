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
    categories: list[str] | None = None,
) -> RenderedPng:
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    png_path = output_dir / f"board-{_ascii_slug(style)}-{_ascii_slug(scene)}.png"
    selected_categories = categories or REQUIRED_CATEGORIES
    selected = _select_products(matches, selected_categories)
    payload = {
        "style": style,
        "scene": scene,
        "budget": budget,
        "output": str(png_path.resolve()),
        "categories": selected_categories,
        "products": [_match_to_payload(match) for match in selected],
    }
    renderer_output = _run_powershell_renderer(payload)
    if not png_path.exists() or png_path.stat().st_size == 0:
        raise RuntimeError(f"PNG renderer did not create a valid file: {png_path}\n{renderer_output}")
    return RenderedPng(path=png_path, product_count=len(selected))


def _select_products(matches: dict[str, list[ProductMatch]], categories: list[str]) -> list[ProductMatch]:
    selected = []
    for category in categories:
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
        "demo": product.demo,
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

function ClipText([string]$text, [int]$maxChars) {
    if ($text.Length -le $maxChars) { return $text }
    return $text.Substring(0, [Math]::Max(0, $maxChars - 1)) + "…"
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

function DrawImageFit([string]$path, [int]$x, [int]$y, [int]$w, [int]$h, [string]$fallback) {
    if ($path -and (Test-Path -LiteralPath $path)) {
        $img = [System.Drawing.Image]::FromFile($path)
        try {
            $scale = [Math]::Min($w / $img.Width, $h / $img.Height)
            $drawW = [int]($img.Width * $scale)
            $drawH = [int]($img.Height * $scale)
            $drawX = [int]($x + (($w - $drawW) / 2))
            $drawY = [int]($y + (($h - $drawH) / 2))
            $g.DrawImage($img, $drawX, $drawY, $drawW, $drawH)
        }
        finally {
            $img.Dispose()
        }
    } else {
        DrawCenteredText $fallback $x $y $w $h 18 "#817d72"
    }
}

try {
    FillRect 0 0 $width $height "#f5f4ef"
    FillRect 42 42 996 1266 "#ffffff"
    StrokeRect 42 42 996 1266 "#d8d3c6"

    $budgetText = if ($payload.budget) { "$($payload.budget)元内" } else { "预算待筛" }
    $title = ClipText "$($payload.scene)$($payload.style)" 14
    DrawText "OUTFIT BOARD" 74 76 22 "#6d6a62" $true
    DrawText $title 74 116 58 "#20201d" $true
    DrawText "$budgetText / 白底商品清单 / 发布前确认价格和授权" 76 188 25 "#69665f"
    FillRect 796 86 204 76 "#20201d"
    DrawCenteredText "一套照着买" 796 86 204 76 25 "#fffef8" $true

    FillRect 70 260 574 842 "#fbfaf6"
    StrokeRect 70 260 574 842 "#d8d3c6"
    DrawText "完整搭配预览" 100 286 26 "#20201d" $true
    DrawText "用本地商品图模拟上身组合，不使用平台图发布" 100 328 20 "#77736a"

    $previewPlacements = @{
        top = @{x=205; y=398; w=292; h=250; fallback="上衣待匹配"}
        bottom = @{x=220; y=635; w=262; h=330; fallback="下装待匹配"}
        shoes = @{x=148; y=940; w=178; h=110; fallback="鞋待匹配"}
        bag = @{x=445; y=530; w=132; h=164; fallback="包待匹配"}
        accessory = @{x=458; y=778; w=118; h=118; fallback="配饰待匹配"}
    }
    $linePen = Pen "#dfdbcf" 2
    $linePen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    $g.DrawLine($linePen, 357, 382, 357, 1050)
    $linePen.Dispose()
    $shadowBrush = Brush "#ebe7dc"
    $g.FillEllipse($shadowBrush, 147, 1034, 420, 48)
    $shadowBrush.Dispose()

    foreach ($category in $payload.categories) {
        $placement = $previewPlacements[$category]
        $product = $payload.products | Where-Object { $_.category -eq $category } | Select-Object -First 1
        $px = [int]$placement.x
        $py = [int]$placement.y
        $pw = [int]$placement.w
        $ph = [int]$placement.h
        FillRect ($px - 12) ($py - 12) ($pw + 24) ($ph + 24) "#f1efe8"
        StrokeRect ($px - 12) ($py - 12) ($pw + 24) ($ph + 24) "#dad5c8"
        $path = if ($product) { [string]$product.resolved_image_path } else { "" }
        DrawImageFit $path $px $py $pw $ph ([string]$placement.fallback)
    }

    DrawText "单品拆解" 674 286 26 "#20201d" $true
    $categoryTextParts = @()
    foreach ($category in $payload.categories) { $categoryTextParts += (CategoryLabel ([string]$category)) }
    DrawText "本次展示：$($categoryTextParts -join ' / ')" 674 328 20 "#77736a"

    $categories = @($payload.categories)
    $itemGap = if ($categories.Count -le 4) { 164 } else { 158 }
    for ($i = 0; $i -lt $categories.Count; $i++) {
        $category = $categories[$i]
        $product = $payload.products | Where-Object { $_.category -eq $category } | Select-Object -First 1
        $x = 674
        $y = 282 + ($i * $itemGap)
        FillRect $x $y 326 136 "#fbfaf6"
        StrokeRect $x $y 326 136 "#d8d3c6"
        FillRect ($x + 16) ($y + 20) 98 98 "#efede6"
        if ($product) {
            $name = ClipText ([string]$product.name) 11
            $price = if ($product.price) { "$($product.price)元" } else { "价格待填" }
            $status = if ($product.publishable) { "可发布" } else { "仅内部参考" }
            if ($product.demo) { $status = "demo待替换" }
            DrawImageFit ([string]$product.resolved_image_path) ($x + 18) ($y + 22) 94 94 "待补图"
        } else {
            $name = "$(CategoryLabel $category)待匹配"
            $price = "价格待填"
            $status = "待补素材"
            DrawCenteredText "待补图" ($x + 18) ($y + 22) 94 94 16 "#817d72"
        }
        DrawText "$($i + 1). $(CategoryLabel $category)" ($x + 130) ($y + 20) 18 "#77736a" $true
        DrawText $name ($x + 130) ($y + 53) 25 "#20201d" $true
        DrawText "$price / $status" ($x + 130) ($y + 91) 20 "#68645c"
    }

    FillRect 70 1142 930 72 "#20201d"
    DrawText "搜索词：$($payload.style) / $($payload.scene) / 一套照着买 / 授权素材" 102 1164 24 "#fffef8" $true
    DrawText "不使用平台博主图；不把 AI 真人图包装成真实试穿；价格和品牌发布前人工确认。" 76 1248 18 "#85827a"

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
