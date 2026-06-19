from __future__ import annotations

from dataclasses import dataclass

from outfit_scout.products import REQUIRED_CATEGORIES


@dataclass(frozen=True)
class BoardTemplate:
    template_id: str
    label: str
    default_categories: list[str]


BOARD_TEMPLATES = {
    "list-basic": BoardTemplate(
        template_id="list-basic",
        label="LIST BASIC",
        default_categories=list(REQUIRED_CATEGORIES),
    ),
    "split-reference": BoardTemplate(
        template_id="split-reference",
        label="SPLIT REFERENCE",
        default_categories=list(REQUIRED_CATEGORIES),
    ),
    "two-piece": BoardTemplate(
        template_id="two-piece",
        label="TWO PIECE",
        default_categories=["top", "bottom"],
    ),
    "full-outfit": BoardTemplate(
        template_id="full-outfit",
        label="FULL OUTFIT",
        default_categories=list(REQUIRED_CATEGORIES),
    ),
}

VALID_BOARD_TEMPLATES = list(BOARD_TEMPLATES)


def get_board_template(template: str) -> BoardTemplate:
    try:
        return BOARD_TEMPLATES[template]
    except KeyError as exc:
        allowed = ", ".join(VALID_BOARD_TEMPLATES)
        raise ValueError(f"Invalid board template '{template}'. Use one of: {allowed}") from exc
