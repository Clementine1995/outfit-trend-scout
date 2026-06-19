from __future__ import annotations

from dataclasses import dataclass

from outfit_scout.products import REQUIRED_CATEGORIES


@dataclass(frozen=True)
class BoardTemplate:
    template_id: str
    label: str
    default_categories: list[str]
    family: str
    output_intent: str
    default_look_count: int = 1
    minimum_required_data: tuple[str, ...] = ("style", "scene", "product_matches")
    renderable: bool = True


BOARD_TEMPLATE_SPECS = {
    "list-basic": BoardTemplate(
        template_id="list-basic",
        label="LIST BASIC",
        default_categories=list(REQUIRED_CATEGORIES),
        family="baseline",
        output_intent="White-background product list baseline.",
    ),
    "split-reference": BoardTemplate(
        template_id="split-reference",
        label="SPLIT REFERENCE",
        default_categories=list(REQUIRED_CATEGORIES),
        family="baseline",
        output_intent="Single outfit preview with product breakdown.",
    ),
    "two-piece": BoardTemplate(
        template_id="two-piece",
        label="TWO PIECE",
        default_categories=["top", "bottom"],
        family="baseline",
        output_intent="Compact top and bottom outfit board.",
    ),
    "full-outfit": BoardTemplate(
        template_id="full-outfit",
        label="FULL OUTFIT",
        default_categories=list(REQUIRED_CATEGORIES),
        family="baseline",
        output_intent="Full single-outfit board for all required categories.",
    ),
    "single-outfit-card": BoardTemplate(
        template_id="single-outfit-card",
        label="SINGLE OUTFIT CARD",
        default_categories=list(REQUIRED_CATEGORIES),
        family="single-outfit-formula",
        output_intent="One complete outfit with formula title, product cards, and compact styling notes.",
    ),
    "reference-product-list": BoardTemplate(
        template_id="reference-product-list",
        label="REFERENCE PRODUCT LIST",
        default_categories=["top", "bottom", "shoes", "bag"],
        family="reference-plus-product-list",
        output_intent="Local preview or mood image beside a clean vertical product list.",
        minimum_required_data=("style", "scene", "product_matches", "local_preview_or_mood_image"),
        renderable=False,
    ),
    "core-item-mix": BoardTemplate(
        template_id="core-item-mix",
        label="CORE ITEM MIX",
        default_categories=["top", "bottom", "shoes", "accessory"],
        family="core-item-mix",
        output_intent="One key item or outfit anchor with several matching components.",
        minimum_required_data=("style", "scene", "core_category", "product_matches"),
        renderable=False,
    ),
    "cool-girl-board": BoardTemplate(
        template_id="cool-girl-board",
        label="COOL GIRL BOARD",
        default_categories=list(REQUIRED_CATEGORIES),
        family="mood-product-collage",
        output_intent="Mood-led board with one hero outfit assembly and smaller product clusters.",
        minimum_required_data=("style", "scene", "product_matches", "mood_phrase"),
        renderable=False,
    ),
    "five-look-grid": BoardTemplate(
        template_id="five-look-grid",
        label="FIVE LOOK GRID",
        default_categories=list(REQUIRED_CATEGORIES),
        family="multi-look-grid",
        output_intent="Five compact looks for copy-this-outfit boards.",
        default_look_count=5,
        minimum_required_data=("style", "scene", "look_count", "look_product_slots"),
        renderable=False,
    ),
    "eight-look-collage": BoardTemplate(
        template_id="eight-look-collage",
        label="EIGHT LOOK COLLAGE",
        default_categories=list(REQUIRED_CATEGORIES),
        family="multi-look-collage",
        output_intent="Dense seasonal collage with eight outfit combinations.",
        default_look_count=8,
        minimum_required_data=("style", "scene", "look_count", "look_product_slots"),
        renderable=False,
    ),
}

BOARD_TEMPLATES = {
    template_id: template
    for template_id, template in BOARD_TEMPLATE_SPECS.items()
    if template.renderable
}

VALID_BOARD_TEMPLATES = list(BOARD_TEMPLATES)


def get_board_template_spec(template: str) -> BoardTemplate:
    try:
        return BOARD_TEMPLATE_SPECS[template]
    except KeyError as exc:
        allowed = ", ".join(BOARD_TEMPLATE_SPECS)
        raise ValueError(f"Invalid board template spec '{template}'. Use one of: {allowed}") from exc


def get_board_template(template: str) -> BoardTemplate:
    try:
        return BOARD_TEMPLATES[template]
    except KeyError as exc:
        allowed = ", ".join(VALID_BOARD_TEMPLATES)
        raise ValueError(f"Invalid board template '{template}'. Use one of: {allowed}") from exc
