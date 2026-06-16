from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from outfit_scout.analyzers.trend_analyzer import AnalyzedTrend
from outfit_scout.styles import Style, StyleLibrary


@dataclass(frozen=True)
class TopicCandidate:
    topic_id: str
    title: str
    title_variants: list[str]
    hashtags: list[str]
    copy_variants: list[str]
    style: str
    target_audience: str
    scene: str
    budget_hint: str
    reason: str
    taobao_keywords: list[str]
    source_keyword: str
    source_title: str
    source_url: str
    trend_score: float
    board_brief: "BoardBrief"


@dataclass(frozen=True)
class BoardBrief:
    canvas_ratio: str
    visual_style: str
    cover_text: str
    item_slots: list[str]
    layout_notes: list[str]
    bottom_keywords: list[str]
    budget_note: str


def generate_topics(analyzed: list[AnalyzedTrend], library: StyleLibrary, count: int = 10) -> list[TopicCandidate]:
    if count <= 0:
        raise ValueError("count must be greater than 0")

    styles_by_id = {style.style_id: style for style in library.styles}
    candidates = []
    seen_keys: set[tuple[str, str, str]] = set()
    for item in analyzed:
        style = _pick_style(item, styles_by_id, library)
        audience = _pick_first(style.body_fit, fallback=_audience_from_text(item.record.keyword, item.record.title))
        scene = _pick_first(style.scenes, fallback=_scene_from_text(item.record.keyword, item.record.title))
        budget = _budget_hint(item.record.keyword, item.record.title, style)
        title = _topic_title(style, audience, scene, budget)
        taobao_keywords = _dedupe(style.taobao_keywords[:5])
        key = (style.style_id, audience, scene)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        candidates.append(
            TopicCandidate(
                topic_id=f"T{len(candidates) + 1:03d}",
                title=title,
                title_variants=_title_variants(style, audience, scene, budget),
                hashtags=_hashtags(style, audience, scene),
                copy_variants=_copy_variants(style, audience, scene, budget, taobao_keywords),
                style=style.name,
                target_audience=audience,
                scene=scene,
                budget_hint=budget,
                reason=_reason(item, style),
                taobao_keywords=taobao_keywords,
                source_keyword=item.record.keyword,
                source_title=item.record.title,
                source_url=item.record.url,
                trend_score=item.score,
                board_brief=_board_brief(style, audience, scene, budget, taobao_keywords),
            )
        )
        if len(candidates) >= count:
            break
    return candidates


def write_daily_report(topics: list[TopicCandidate], output_root: Path, report_date: date | None = None) -> Path:
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "daily-report.md"
    report_path.write_text(render_daily_report(topics, report_date), encoding="utf-8")
    return report_path


def write_board_briefs(topics: list[TopicCandidate], output_root: Path, report_date: date | None = None) -> Path:
    report_date = report_date or date.today()
    output_dir = output_root / report_date.isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)
    brief_path = output_dir / "board-briefs.md"
    brief_path.write_text(render_board_briefs(topics, report_date), encoding="utf-8")
    return brief_path


def render_daily_report(topics: list[TopicCandidate], report_date: date | None = None) -> str:
    report_date = report_date or date.today()
    lines = [
        f"# Outfit Trend Scout Daily Report - {report_date.isoformat()}",
        "",
        "## Candidate Topics",
        "",
    ]
    if not topics:
        lines.extend(
            [
                "No candidate topics were generated.",
                "",
                "Run collection and analysis first, then retry `generate --count 10`.",
                "",
            ]
        )
        return "\n".join(lines)

    for topic in topics:
        lines.extend(
            [
                f"### {topic.topic_id}. {topic.title}",
                "",
                f"- Style: {topic.style}",
                f"- Target audience: {topic.target_audience}",
                f"- Scene: {topic.scene}",
                f"- Budget hint: {topic.budget_hint}",
                f"- Reason: {topic.reason}",
                f"- Taobao search keywords: {', '.join(topic.taobao_keywords) or 'N/A'}",
                f"- Hashtags: {' '.join(topic.hashtags) or 'N/A'}",
                f"- Board brief: {topic.board_brief.canvas_ratio} | {topic.board_brief.visual_style}",
                f"- Source trend: {topic.source_keyword} | score={topic.trend_score}",
                f"- Source title: {topic.source_title}",
                f"- Source URL: {topic.source_url}",
                "",
                "Title options:",
                "",
                *[f"{index}. {title}" for index, title in enumerate(topic.title_variants, start=1)],
                "",
                "Copy options:",
                "",
            ]
        )
        for index, copy in enumerate(topic.copy_variants, start=1):
            lines.extend([f"Option {index}:", "", copy, ""])
    return "\n".join(lines)


def render_board_briefs(topics: list[TopicCandidate], report_date: date | None = None) -> str:
    report_date = report_date or date.today()
    lines = [
        f"# Outfit Board Briefs - {report_date.isoformat()}",
        "",
        "These briefs are for manual Canva/Figma production. Use authorized product images only.",
        "",
    ]
    if not topics:
        lines.extend(["No board briefs were generated.", ""])
        return "\n".join(lines)

    for topic in topics:
        brief = topic.board_brief
        lines.extend(
            [
                f"## {topic.topic_id}. {topic.title}",
                "",
                f"- Canvas ratio: {brief.canvas_ratio}",
                f"- Visual style: {brief.visual_style}",
                f"- Cover text: {brief.cover_text}",
                f"- Budget note: {brief.budget_note}",
                f"- Bottom keywords: {' / '.join(brief.bottom_keywords)}",
                "",
                "Item slots:",
                "",
                *[f"- {slot}" for slot in brief.item_slots],
                "",
                "Layout notes:",
                "",
                *[f"- {note}" for note in brief.layout_notes],
                "",
                "Source:",
                "",
                f"- {topic.source_title}",
                f"- {topic.source_url}",
                "",
            ]
        )
    return "\n".join(lines)


def _pick_style(item: AnalyzedTrend, styles_by_id: dict[str, Style], library: StyleLibrary) -> Style:
    for style_id in item.matched_styles:
        style = styles_by_id.get(style_id)
        if style:
            return style
    return library.styles[0]


def _topic_title(style: Style, audience: str, scene: str, budget: str) -> str:
    if budget.startswith("按"):
        if style.parent_category == "痛点":
            return f"{audience}{scene}先按300元以内筛，普通女生照着买"
        return f"{style.name}{scene}先按300元以内筛，普通女生照着买"
    if "元" in budget:
        return f"{budget}做一套{scene}{style.name}，普通女生照着买"
    if audience in {"小个子", "梨形身材", "微胖"}:
        return f"{audience}怎么穿{style.name}，重点看这套{scene}搭配"
    return f"最近适合做的{style.name}，一套{scene}穿搭思路"


def _title_variants(style: Style, audience: str, scene: str, budget: str) -> list[str]:
    style_phrase = _style_phrase(style, audience)
    titles = [
        _topic_title(style, audience, scene, budget),
        f"{audience}{style_phrase}，这套更适合{scene}",
        f"{style_phrase}别只看氛围，先把{scene}单品选对",
    ]
    if "元" in budget:
        titles.append(f"{budget}内先配一套{style_phrase}，适合{audience}")
    return _dedupe(titles)[:3]


def _hashtags(style: Style, audience: str, scene: str) -> list[str]:
    tags = [
        f"#{style.name}",
        f"#{audience}穿搭",
        f"#{scene}穿搭",
        "#穿搭模板",
        "#淘宝穿搭",
    ]
    return _dedupe(tags)


def _copy_variants(style: Style, audience: str, scene: str, budget: str, taobao_keywords: list[str]) -> list[str]:
    style_phrase = _style_phrase(style, audience)
    items = "、".join(style.core_items[:3]) or "基础单品"
    colors = "、".join(style.colors[:3]) or "低饱和颜色"
    search = "、".join(taobao_keywords[:3]) or style.name
    budget_line = _budget_sentence(budget)

    first = (
        f"这套更适合想试{style_phrase}、但不想太用力的{scene}场景。\n\n"
        f"重点放在{items}，颜色先控制在{colors}。{budget_line}\n"
        f"淘宝可以先搜：{search}。\n\n"
        f"你们想看{audience}版，还是换成更日常的通勤版？"
    )
    second = (
        f"{audience}{style_phrase}，先别急着堆元素。\n\n"
        f"这套的思路是把{scene}能穿出门的单品放前面：{items}。"
        f"颜色用{colors}会更稳，鞋包尽量别抢。\n\n"
        f"如果要做成图，首图可以突出“一套照着买”，第二张再放完整清单。"
    )
    return [first, second]


def _board_brief(style: Style, audience: str, scene: str, budget: str, taobao_keywords: list[str]) -> BoardBrief:
    core_items = style.core_items[:6] or ["上衣", "下装", "鞋", "包"]
    item_slots = []
    for index, item in enumerate(core_items, start=1):
        position = _slot_position(index)
        item_slots.append(f"{position}: {item}，优先找白底/浅底商品图，保留完整轮廓")

    bottom_keywords = _dedupe([style.name, audience, scene, *taobao_keywords[:2]])[:5]
    cover_text = _cover_text(style, audience, scene, budget)
    return BoardBrief(
        canvas_ratio="4:5 vertical, 1080x1350 recommended",
        visual_style="淘宝清单式白底，浅灰分区，标题短，单品信息密但不乱",
        cover_text=cover_text,
        item_slots=item_slots,
        layout_notes=[
            "首图只放一套完整搭配，避免塞太多风格解释。",
            "标题放顶部左侧，控制在两行内；预算和人群标签放标题下方。",
            "上装、下装、鞋包形成从左上到右下的阅读动线。",
            "每个单品旁边只写品类或搜索词，不写未经确认的品牌和绝对价格。",
            "不要使用小红书/抖音博主图，不把 AI 真人图包装成真实试穿。",
        ],
        bottom_keywords=bottom_keywords,
        budget_note=budget,
    )


def _cover_text(style: Style, audience: str, scene: str, budget: str) -> str:
    style_phrase = _style_phrase(style, audience)
    if "元" in budget:
        return f"{budget} {scene}{style_phrase}"
    return f"{audience}{scene}{style_phrase}"


def _style_phrase(style: Style, audience: str) -> str:
    if style.parent_category == "痛点" and audience in style.name:
        return "显瘦搭配" if "显瘦" in style.name else "显高搭配"
    return style.name


def _budget_sentence(budget: str) -> str:
    if budget.startswith("按"):
        return "预算先按300元以内筛，后面再人工挑商品。"
    if "元" in budget:
        return f"预算先按{budget}看，价格别写死，主要看版型和颜色。"
    return "预算先按300元以内筛，后面再人工挑商品。"


def _slot_position(index: int) -> str:
    positions = {
        1: "左上主视觉",
        2: "右上辅助单品",
        3: "中部偏左",
        4: "中部偏右",
        5: "左下配饰",
        6: "右下鞋包",
    }
    return positions.get(index, "底部补充单品")


def _reason(item: AnalyzedTrend, style: Style) -> str:
    metric_note = "互动指标完整" if not item.missing_metrics else "互动指标缺失，先按标题/关键词和风格匹配判断"
    terms = "、".join(item.matched_terms[:3]) or style.name
    return f"来源趋势匹配 {terms}，趋势分 {item.score}；{metric_note}，适合转成清单式穿搭板。"


def _budget_hint(keyword: str, title: str, style: Style) -> str:
    text = f"{keyword} {title}"
    for budget in ("200元", "300元"):
        if budget in text or budget.replace("元", "") in text:
            return budget
    for term in [style.name, *style.aliases]:
        if "平价" in term or "预算" in term:
            return "300元以内"
    return "按300元以内先筛"


def _audience_from_text(keyword: str, title: str) -> str:
    text = f"{keyword} {title}"
    for audience in ("小个子", "梨形身材", "微胖"):
        if audience in text:
            return audience
    return "普通女生"


def _scene_from_text(keyword: str, title: str) -> str:
    text = f"{keyword} {title}"
    for scene in ("通勤", "约会", "上课", "夏季", "开学", "周末", "出游"):
        if scene in text:
            return scene
    return "日常"


def _pick_first(values: list[str], fallback: str) -> str:
    return values[0] if values else fallback


def _dedupe(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result
