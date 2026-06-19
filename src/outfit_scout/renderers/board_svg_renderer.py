from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

from outfit_scout.products import ProductMatch, REQUIRED_CATEGORIES
from outfit_scout.renderers.board_templates import get_board_template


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
    categories: list[str] | None = None,
    template: str = "split-reference",
    show_prices: bool = False,
) -> RenderedBoard:
    get_board_template(template)
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"board-{_slug(template)}-{_slug(style)}-{_slug(scene)}.svg"
    path = output_dir / file_name
    selected_categories = categories or REQUIRED_CATEGORIES
    selected = _select_products(matches, selected_categories)
    path.write_text(_render_svg(selected, style, scene, budget, selected_categories, template, show_prices), encoding="utf-8")
    return RenderedBoard(path=path, product_count=len(selected), format="svg")


def render_board_html(
    matches: dict[str, list[ProductMatch]],
    style: str,
    scene: str,
    budget: int | None,
    output_root: Path,
    report_date: date | None = None,
    categories: list[str] | None = None,
    template: str = "split-reference",
    show_prices: bool = False,
) -> RenderedBoard:
    get_board_template(template)
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"board-{_slug(template)}-{_slug(style)}-{_slug(scene)}.html"
    path = output_dir / file_name
    selected_categories = categories or REQUIRED_CATEGORIES
    selected = _select_products(matches, selected_categories)
    svg = _render_svg(selected, style, scene, budget, selected_categories, template, show_prices)
    path.write_text(_render_html(svg, style, scene), encoding="utf-8")
    return RenderedBoard(path=path, product_count=len(selected), format="html")


def _select_products(matches: dict[str, list[ProductMatch]], categories: list[str]) -> list[ProductMatch]:
    selected = []
    for category in categories:
        category_matches = matches.get(category, [])
        if category_matches:
            selected.append(category_matches[0])
    return selected


def _render_svg(
    products: list[ProductMatch],
    style: str,
    scene: str,
    budget: int | None,
    categories: list[str],
    template: str,
    show_prices: bool,
) -> str:
    if template == "single-outfit-card":
        return _render_single_outfit_card_svg(products, style, scene, budget, categories, show_prices)

    width = 1080
    height = 1350
    budget_text = f"{budget}元内" if budget else "预算待筛"
    title = f"{scene} / {style}"
    subtitle = "一套照着买"
    template_label = get_board_template(template).label
    preview = _outfit_preview(products, categories)
    list_items = []
    item_gap = 164 if len(categories) <= 4 else 158
    for index, category in enumerate(categories):
        match = next((item for item in products if item.product.category == category), None)
        list_items.append(_product_list_item(674, 282 + index * item_gap, 326, 136, match, index + 1, category, show_prices))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <filter id="softShadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="12" stdDeviation="14" flood-color="#202020" flood-opacity="0.10"/>
    </filter>
  </defs>
  <rect width="1080" height="1350" fill="#f5f4ef"/>
  <rect x="42" y="42" width="996" height="1266" rx="10" fill="#ffffff" stroke="#d8d3c6" stroke-width="2" filter="url(#softShadow)"/>
  <text x="74" y="102" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" font-weight="800" fill="#6d6a62">OUTFIT BOARD</text>
  <text x="74" y="166" font-family="Microsoft YaHei, Arial, sans-serif" font-size="58" font-weight="900" fill="#20201d">{escape(_clip(title, 18))}</text>
  <text x="76" y="214" font-family="Microsoft YaHei, Arial, sans-serif" font-size="25" fill="#69665f">{escape(budget_text)} / 白底商品清单 / 发布前确认价格和授权</text>
  <rect x="796" y="86" width="204" height="76" rx="6" fill="#20201d"/>
  <text x="898" y="134" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="25" font-weight="800" fill="#fffef8">{escape(subtitle)}</text>
  <text x="796" y="188" font-family="Microsoft YaHei, Arial, sans-serif" font-size="17" font-weight="800" fill="#77736a">{escape(template_label)}</text>
  <rect x="70" y="260" width="574" height="842" rx="8" fill="#fbfaf6" stroke="#d8d3c6" stroke-width="2"/>
  <text x="100" y="314" font-family="Microsoft YaHei, Arial, sans-serif" font-size="26" font-weight="800" fill="#20201d">完整搭配预览</text>
  <text x="100" y="352" font-family="Microsoft YaHei, Arial, sans-serif" font-size="20" fill="#77736a">用本地商品图模拟上身组合，不使用平台图发布</text>
  {preview}
  <text x="674" y="314" font-family="Microsoft YaHei, Arial, sans-serif" font-size="26" font-weight="800" fill="#20201d">单品拆解</text>
  <text x="674" y="352" font-family="Microsoft YaHei, Arial, sans-serif" font-size="20" fill="#77736a">{escape(_category_summary(categories))}</text>
  {''.join(list_items)}
  <rect x="70" y="1142" width="930" height="72" rx="8" fill="#20201d"/>
  <text x="102" y="1187" font-family="Microsoft YaHei, Arial, sans-serif" font-size="24" font-weight="800" fill="#fffef8">搜索词：{escape(style)} / {escape(scene)} / 一套照着买 / 授权素材</text>
  <text x="76" y="1266" font-family="Microsoft YaHei, Arial, sans-serif" font-size="18" fill="#85827a">不使用平台博主图；不把 AI 真人图包装成真实试穿；价格和品牌发布前人工确认。</text>
</svg>
"""


def _render_single_outfit_card_svg(
    products: list[ProductMatch],
    style: str,
    scene: str,
    budget: int | None,
    categories: list[str],
    show_prices: bool,
) -> str:
    width = 1080
    height = 1350
    title = _clip(f"{scene} / {style}", 18)
    budget_text = f"Budget {budget}" if budget else "Budget optional"
    formula = " + ".join(_category_title(category) for category in categories[:3])
    preview = _single_card_preview(products, categories)
    cards = []
    card_slots = [(92, 860), (368, 860), (644, 860), (92, 1062), (368, 1062)]
    for index, category in enumerate(categories[: len(card_slots)]):
        match = next((item for item in products if item.product.category == category), None)
        x, y = card_slots[index]
        cards.append(_single_card_product(x, y, 244, 154, match, category, show_prices))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <filter id="cardShadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="14" stdDeviation="18" flood-color="#2b211f" flood-opacity="0.14"/>
    </filter>
  </defs>
  <rect width="1080" height="1350" fill="#ead7d0"/>
  <rect x="42" y="42" width="996" height="1266" rx="18" fill="#fffaf4" stroke="#d7bdb3" stroke-width="2" filter="url(#cardShadow)"/>
  <text x="92" y="112" font-family="Microsoft YaHei, Arial, sans-serif" font-size="24" font-weight="800" fill="#9a6860">OUTFIT FORMULA</text>
  <text x="92" y="184" font-family="Microsoft YaHei, Arial, sans-serif" font-size="60" font-weight="900" fill="#261f1d">{escape(title)}</text>
  <text x="94" y="232" font-family="Microsoft YaHei, Arial, sans-serif" font-size="25" fill="#7c625b">{escape(formula)} / local materials only</text>
  <rect x="780" y="92" width="196" height="70" rx="35" fill="#261f1d"/>
  <text x="878" y="137" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" font-weight="800" fill="#fffaf4">{escape(budget_text)}</text>
  <rect x="92" y="292" width="548" height="500" rx="18" fill="#f7eee8" stroke="#dfc7bd" stroke-width="2"/>
  <text x="126" y="346" font-family="Microsoft YaHei, Arial, sans-serif" font-size="26" font-weight="800" fill="#261f1d">LOOK PREVIEW</text>
  <text x="126" y="384" font-family="Microsoft YaHei, Arial, sans-serif" font-size="19" fill="#7c625b">Separated local product images, composed as one outfit.</text>
  {preview}
  <rect x="690" y="292" width="286" height="500" rx="18" fill="#261f1d"/>
  <text x="728" y="356" font-family="Microsoft YaHei, Arial, sans-serif" font-size="31" font-weight="900" fill="#fffaf4">COPY THIS</text>
  <text x="728" y="398" font-family="Microsoft YaHei, Arial, sans-serif" font-size="31" font-weight="900" fill="#fffaf4">OUTFIT</text>
  <text x="728" y="472" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" fill="#ead7d0">1. Pick the top</text>
  <text x="728" y="520" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" fill="#ead7d0">2. Match bottoms</text>
  <text x="728" y="568" font-family="Microsoft YaHei, Arial, sans-serif" font-size="22" fill="#ead7d0">3. Add shoes + bag</text>
  <text x="728" y="646" font-family="Microsoft YaHei, Arial, sans-serif" font-size="19" fill="#c9aaa0">Prices hidden by default.</text>
  <text x="728" y="686" font-family="Microsoft YaHei, Arial, sans-serif" font-size="19" fill="#c9aaa0">No platform images used.</text>
  <text x="92" y="834" font-family="Microsoft YaHei, Arial, sans-serif" font-size="28" font-weight="900" fill="#261f1d">PRODUCT CARDS</text>
  {''.join(cards)}
  <text x="92" y="1264" font-family="Microsoft YaHei, Arial, sans-serif" font-size="18" fill="#7d6a64">Internal draft: reference images inform layout only; product materials come from the local library.</text>
</svg>
"""


def _single_card_preview(products: list[ProductMatch], categories: list[str]) -> str:
    placements = {
        "top": (252, 418, 230, 172),
        "bottom": (264, 580, 210, 218),
        "shoes": (134, 700, 168, 86),
        "bag": (490, 514, 116, 112),
        "accessory": (504, 668, 92, 92),
    }
    parts = [
        '<ellipse cx="366" cy="766" rx="210" ry="24" fill="#e2d1ca"/>',
    ]
    for category in categories:
        if category not in placements:
            continue
        match = next((item for item in products if item.product.category == category), None)
        x, y, width, height = placements[category]
        parts.append(_single_card_image(x, y, width, height, match, category))
    return "\n  ".join(parts)


def _single_card_image(x: int, y: int, width: int, height: int, match: ProductMatch | None, category: str) -> str:
    label = _category_title(category)
    image_href = _image_href(match.product.image_path) if match else None
    image_content = (
        f'<image href="{escape(image_href)}" x="{x}" y="{y}" width="{width}" height="{height}" preserveAspectRatio="xMidYMid meet"/>'
        if image_href
        else f'<text x="{x + width / 2}" y="{y + height / 2}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="18" fill="#7c625b">Missing {escape(label)}</text>'
    )
    return f"""
  <g>
    <rect x="{x - 12}" y="{y - 12}" width="{width + 24}" height="{height + 24}" rx="18" fill="#fffaf4" stroke="#d9c0b7" stroke-width="2"/>
    {image_content}
  </g>"""


def _single_card_product(
    x: int,
    y: int,
    width: int,
    height: int,
    match: ProductMatch | None,
    category: str,
    show_prices: bool,
) -> str:
    label = _category_title(category)
    if match:
        name, second = _name_lines(match.product.name, 10)
        detail = f"{match.product.price} CNY" if show_prices and match.product.price else "Local material"
        image_href = _image_href(match.product.image_path)
    else:
        name, second = f"Missing {label}", ""
        detail = "Add material"
        image_href = None
    image_content = (
        f'<image href="{escape(image_href)}" x="{x + 18}" y="{y + 38}" width="84" height="84" preserveAspectRatio="xMidYMid meet"/>'
        if image_href
        else f'<text x="{x + 60}" y="{y + 86}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="15" fill="#7c625b">Missing</text>'
    )
    return f"""
  <g>
    <rect x="{x}" y="{y}" width="{width}" height="{height}" rx="16" fill="#fffaf4" stroke="#dcc4bb" stroke-width="2"/>
    <text x="{x + 18}" y="{y + 29}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="16" font-weight="800" fill="#a36a62">{escape(label)}</text>
    {image_content}
    <text x="{x + 116}" y="{y + 66}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="20" font-weight="900" fill="#261f1d">{escape(name)}</text>
    {_second_name_line(x + 116, y + 94, second)}
    <text x="{x + 116}" y="{y + (122 if second else 100)}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="16" fill="#7c625b">{escape(detail)}</text>
  </g>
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


def _outfit_preview(products: list[ProductMatch], categories: list[str]) -> str:
    placements = {
        "top": (205, 398, 292, 250, "上衣"),
        "bottom": (220, 635, 262, 330, "下装"),
        "shoes": (148, 940, 178, 110, "鞋"),
        "bag": (445, 530, 132, 164, "包"),
        "accessory": (458, 778, 118, 118, "配饰"),
    }
    parts = [
        '<line x1="357" y1="382" x2="357" y2="1050" stroke="#dfdbcf" stroke-width="2" stroke-dasharray="8 10"/>',
        '<ellipse cx="357" cy="1058" rx="210" ry="24" fill="#ebe7dc"/>',
    ]
    for category in categories:
        match = next((item for item in products if item.product.category == category), None)
        parts.append(_preview_item(placements[category], match))
    return "\n  ".join(parts)


def _preview_item(slot: tuple[int, int, int, int, str], match: ProductMatch | None) -> str:
    x, y, width, height, label = slot
    if match:
        image_href = _image_href(match.product.image_path)
        name = match.product.name
    else:
        image_href = None
        name = f"{label}待匹配"
    image_content = (
        f'<image href="{escape(image_href)}" x="{x}" y="{y}" width="{width}" height="{height}" preserveAspectRatio="xMidYMid meet"/>'
        if image_href
        else f'<text x="{x + width / 2}" y="{y + height / 2}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="18" fill="#8b877d">{escape(name)}</text>'
    )
    return f"""
  <g>
    <rect x="{x - 12}" y="{y - 12}" width="{width + 24}" height="{height + 24}" rx="8" fill="#f1efe8" stroke="#dad5c8" stroke-dasharray="8 8"/>
    {image_content}
  </g>"""


def _product_list_item(
    x: int,
    y: int,
    width: int,
    height: int,
    match: ProductMatch | None,
    index: int,
    category: str,
    show_prices: bool,
) -> str:
    if match:
        product = match.product
        label_lines = _name_lines(product.name)
        price = f"{product.price}元" if product.price is not None else "价格待填"
        status = "可发布" if product.publishable else "仅内部参考"
        if product.demo:
            status = "demo待替换"
        detail = f"{price} / {status}" if show_prices else status
        image_href = _image_href(product.image_path)
    else:
        label_lines = (_category_label(category), "")
        label = f"{_category_label(category)}待匹配"
        price = "价格待填"
        status = "待补素材"
        detail = f"{price} / {status}" if show_prices else status
        image_href = None

    thumb_size = 94
    image_content = (
        f'<image href="{escape(image_href)}" x="{x + 18}" y="{y + 22}" width="{thumb_size}" height="{thumb_size}" preserveAspectRatio="xMidYMid meet"/>'
        if image_href
        else f'<text x="{x + 65}" y="{y + 76}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="16" fill="#817d72">待补图</text>'
    )
    return f"""
  <g>
    <rect x="{x}" y="{y}" width="{width}" height="{height}" rx="8" fill="#fbfaf6" stroke="#d8d3c6" stroke-width="2"/>
    <rect x="{x + 16}" y="{y + 20}" width="{thumb_size + 4}" height="{thumb_size + 4}" rx="6" fill="#efede6"/>
    {image_content}
    <text x="{x + 130}" y="{y + 42}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="18" font-weight="800" fill="#77736a">{index}. {escape(_category_label(category))}</text>
    <text x="{x + 130}" y="{y + 74}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="23" font-weight="900" fill="#20201d">{escape(label_lines[0])}</text>
    {_second_name_line(x + 130, y + 102, label_lines[1])}
    <text x="{x + 130}" y="{y + (126 if label_lines[1] else 108)}" font-family="Microsoft YaHei, Arial, sans-serif" font-size="18" fill="#68645c">{escape(detail)}</text>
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


def _name_lines(value: str, line_chars: int = 15) -> tuple[str, str]:
    cleaned = value.strip()
    if len(cleaned) <= line_chars:
        return cleaned, ""
    break_at = cleaned.rfind(" ", 0, min(line_chars, len(cleaned) - 1) + 1)
    if break_at < 5:
        break_at = line_chars
    first = cleaned[:break_at].strip()
    second = cleaned[break_at:].strip()
    if len(second) > line_chars:
        second = _clip(second, line_chars)
    return first, second


def _second_name_line(x: int, y: int, value: str) -> str:
    if not value:
        return ""
    return (
        f'<text x="{x}" y="{y}" font-family="Microsoft YaHei, Arial, sans-serif" '
        f'font-size="23" font-weight="900" fill="#20201d">{escape(value)}</text>'
    )


def _clip(value: str, max_chars: int) -> str:
    return value if len(value) <= max_chars else value[: max_chars - 1] + "…"


def _category_label(category: str) -> str:
    return {
        "top": "上衣",
        "bottom": "下装",
        "shoes": "鞋",
        "bag": "包",
        "accessory": "配饰",
    }.get(category, category)

def _category_title(category: str) -> str:
    return {
        "top": "TOP",
        "bottom": "BOTTOM",
        "shoes": "SHOES",
        "bag": "BAG",
        "accessory": "ACCESSORY",
    }.get(category, category.upper())


def _category_summary(categories: list[str]) -> str:
    labels = " / ".join(_category_label(category) for category in categories)
    return f"本次展示：{labels}"
