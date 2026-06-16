from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

from outfit_scout.products import ProductMatch, REQUIRED_CATEGORIES


@dataclass(frozen=True)
class RenderedBoard:
    path: Path
    product_count: int
    format: str


def render_board_svg(
    matches: dict[str, list[ProductMatch]],
    style: str,
    scene: str,
    budget: int | None,
    output_root: Path,
    report_date: date | None = None,
) -> RenderedBoard:
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"board-{_slug(style)}-{_slug(scene)}.svg"
    path = output_dir / file_name
    selected = _select_products(matches)
    path.write_text(_render_svg(selected, style, scene, budget), encoding="utf-8")
    return RenderedBoard(path=path, product_count=len(selected), format="svg")


def render_board_html(
    matches: dict[str, list[ProductMatch]],
    style: str,
    scene: str,
    budget: int | None,
    output_root: Path,
    report_date: date | None = None,
) -> RenderedBoard:
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"board-{_slug(style)}-{_slug(scene)}.html"
    path = output_dir / file_name
    selected = _select_products(matches)
    svg = _render_svg(selected, style, scene, budget)
    path.write_text(_render_html(svg, style, scene), encoding="utf-8")
    return RenderedBoard(path=path, product_count=len(selected), format="html")


def _select_products(matches: dict[str, list[ProductMatch]]) -> list[ProductMatch]:
    selected = []
    for category in REQUIRED_CATEGORIES:
        category_matches = matches.get(category, [])
        if category_matches:
            selected.append(category_matches[0])
    return selected


def _render_svg(products: list[ProductMatch], style: str, scene: str, budget: int | None) -> str:
    width = 1080
    height = 1350
    budget_text = f"{budget}元内" if budget else "预算待筛"
    title = f"{budget_text} {scene}{style}"
    subtitle = "一套照着买的白底清单"
    slots = _slot_boxes()
    product_cards = []
    for index, slot in enumerate(slots):
        match = products[index] if index < len(products) else None
        product_cards.append(_product_card(slot, match, index + 1))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <linearGradient id="paper" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fbfbf8"/>
      <stop offset="100%" stop-color="#f1f0e9"/>
    </linearGradient>
    <filter id="softShadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="14" stdDeviation="16" flood-color="#444033" flood-opacity="0.12"/>
    </filter>
  </defs>
  <rect width="1080" height="1350" fill="url(#paper)"/>
  <rect x="48" y="48" width="984" height="1254" rx="18" fill="#ffffff" stroke="#d8d5ca" stroke-width="2" filter="url(#softShadow)"/>
  <rect x="80" y="80" width="920" height="118" rx="14" fill="#f3f1ea"/>
  <text x="104" y="126" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" font-weight="700" fill="#8a4b2f">OUTFIT LIST</text>
  <text x="104" y="174" font-family="Microsoft YaHei, Arial, sans-serif" font-size="46" font-weight="800" fill="#22211e">{escape(title)}</text>
  <rect x="744" y="102" width="232" height="64" rx="32" fill="#22211e"/>
  <text x="860" y="144" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="24" font-weight="700" fill="#fffdf7">{escape(subtitle)}</text>
  <text x="86" y="238" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" fill="#66645c">上衣 / 下装 / 鞋包 / 配饰，发布前人工确认价格和授权</text>
  {''.join(product_cards)}
  <rect x="80" y="1182" width="920" height="74" rx="16" fill="#22211e"/>
  <text x="112" y="1228" font-family="Microsoft YaHei, Arial, sans-serif" font-size="24" font-weight="700" fill="#fffdf7">搜索词：{escape(style)} / {escape(scene)} / 一套照着买 / 授权素材</text>
  <text x="86" y="1288" font-family="Microsoft YaHei, Arial, sans-serif" font-size="18" fill="#85827a">不使用平台博主图；不把 AI 真人图包装成真实试穿；价格和品牌发布前人工确认。</text>
</svg>
"""


def _render_html(svg: str, style: str, scene: str) -> str:
    title = escape(f"{scene}{style}穿搭板")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    body {{
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: #e9e6dc;
    }}
    .board {{
      width: min(92vw, 432px);
      aspect-ratio: 4 / 5;
      box-shadow: 0 18px 48px rgba(40, 38, 32, 0.18);
      background: white;
    }}
    svg {{
      width: 100%;
      height: 100%;
      display: block;
    }}
  </style>
</head>
<body>
  <main class="board" aria-label="{title}">
{svg}
  </main>
</body>
</html>
"""


def _slot_boxes() -> list[tuple[int, int, int, int, str]]:
    return [
        (80, 282, 430, 390, "上衣"),
        (570, 282, 430, 390, "下装"),
        (80, 710, 280, 340, "鞋"),
        (400, 710, 280, 340, "包"),
        (720, 710, 280, 340, "配饰"),
    ]


def _product_card(slot: tuple[int, int, int, int, str], match: ProductMatch | None, index: int) -> str:
    x, y, width, height, fallback_label = slot
    if match:
        product = match.product
        label = product.name
        category = product.category
        price = f"{product.price}元" if product.price is not None else "价格待填"
        image_path = product.image_path
        status = "可发布" if product.publishable else "仅内部参考"
        image_href = _image_href(product.image_path)
    else:
        label = f"{fallback_label}待匹配"
        category = fallback_label
        price = "价格待填"
        image_path = "替换为本地商品图"
        status = "待补素材"
        image_href = None

    image_height = height - 122
    accent = "#8a4b2f" if index <= 2 else "#55624c"
    image_content = (
        f'<image href="{escape(image_href)}" x="{x + 34}" y="{y + 34}" width="{width - 68}" height="{image_height - 20}" preserveAspectRatio="xMidYMid meet"/>'
        if image_href
        else f'<text x="{x + width / 2}" y="{y + 128}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="21" fill="#817d72">{escape(image_path)}</text>'
    )
    return f"""
  <g>
    <rect x="{x}" y="{y}" width="{width}" height="{height}" rx="16" fill="#fbfaf7" stroke="#d9d5c8" stroke-width="2"/>
    <rect x="{x + 18}" y="{y + 18}" width="{width - 36}" height="{image_height}" rx="14" fill="#efeee8" stroke="#cbc7b9" stroke-dasharray="10 9"/>
    <circle cx="{x + 50}" cy="{y + 52}" r="25" fill="{accent}"/>
    <text x="{x + 50}" y="{y + 61}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="24" font-weight="800" fill="#fffdf7">{index}</text>
    <text x="{x + width - 32}" y="{y + 58}" text-anchor="end" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" font-weight="700" fill="{accent}">{escape(category)}</text>
    {image_content}
    <text x="{x + 24}" y="{y + height - 72}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="24" font-weight="800" fill="#252521">{escape(label)}</text>
    <text x="{x + 24}" y="{y + height - 36}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="21" fill="#66625a">{escape(price)} · {escape(status)}</text>
  </g>
"""


def _image_href(image_path: str) -> str | None:
    path = Path(image_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.exists():
        return None
    return path.resolve().as_uri()


def _slug(value: str) -> str:
    cleaned = "".join(char.lower() if char.isalnum() else "-" for char in value.strip())
    return "-".join(part for part in cleaned.split("-") if part) or "board"
