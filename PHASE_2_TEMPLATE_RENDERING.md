# Phase 2: Reference-Inspired Template Rendering

This document organizes the second-phase work for making Outfit Trend Scout
generate original outfit-board templates inspired by local reference images
under `references/templates/`.

The goal is not to copy those images. The goal is to extract layout ideas and
rebuild original local templates using owned, authorized, or publishable local
materials.

## Scope

Phase 2 focuses on higher-quality board rendering while keeping the app
CLI-only.

In scope:

- Analyze local reference screenshots as internal layout inspiration.
- Convert layout ideas into original template specifications.
- Render visually distinct outfit boards from local product materials.
- Support single-look and multi-look board structures.
- Keep SVG/HTML/PNG output paths available.
- Preserve the publishable material boundary already enforced by
  `product_library.csv`.

Out of scope:

- WebUI.
- Login-state collection.
- Bypassing platform controls.
- Copying people, products, watermarks, logos, brand visuals, or exact
  compositions from reference images.
- Reusing XHS/Taobao platform images as publishable material without confirmed
  rights.
- Treating cropped items from platform reference images as publishable product
  material by default.
- Presenting AI-generated images as real try-on photos or product evidence.

## Current Reference Set

The current local reference folder contains these template directions:

- 8-look summer collage / sweet-cool outfit board.
- 5-look "copy this outfit" board.
- Celebrity-inspired budget outfit board.
- Jeans-centered daily outfit board.
- Event/private-outfit inspired board.
- Cool-girl / black outfit board.

These references should be treated as internal design notes only.

## Phase 2 Milestones

### P2.1 Reference Audit Notes

Goal: turn the existing images under `references/templates/` into text-only
layout notes.

Work:

- Inspect each reference image.
- Record canvas ratio, region layout, item count, typography hierarchy, colors,
  labels, price usage, and product placement ideas.
- Group similar references into template families.
- Document provenance and boundaries for each derived template idea.

Deliverable:

- `references/template_notes.md`

Verification:

```powershell
Test-Path references\template_notes.md
```

### P2.2 Template Specification Layer

Goal: define templates as structured local specs before adding more rendering
logic.

Candidate template IDs:

- `single-outfit-card`: one complete outfit, strong title, sticker-like items.
- `five-look-grid`: five compact looks for "copy this outfit" boards.
- `eight-look-collage`: dense multi-look collage for seasonal outfit ideas.
- `core-item-mix`: one key item, multiple outfit combinations around it.
- `cool-girl-board`: darker, sharper outfit board for black/cool styling.

Work:

- Extend `board_templates.py` with template families, labels, default
  categories, default look count, and output intent.
- Keep template metadata separate from renderer drawing code.
- Define minimum required data for each template.

Verification:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_render_templates.py
```

### P2.3 Single-Look Template Quality Pass

Goal: make one template clearly better than the current baseline without
changing the whole renderer at once.

Recommended first target:

- `single-outfit-card`

Work:

- Add template-specific PNG placement rules for top, bottom, shoes, bag, and
  accessory.
- Add title, subtitle, style tags, and lightweight item labels.
- Use current local product library and material gate.
- Hide prices by default; allow `--show-prices`.
- Keep missing materials visible as placeholders.

Suggested CLI:

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --template single-outfit-card --format png
```

Verification:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_render_template_single_outfit.py
python scripts\verify_render_material_gate.py
python scripts\verify_stage2_png.py
```

### P2.4 Multi-Look Data Model

Goal: support boards with multiple looks instead of only one outfit.

Work:

- Add a small internal structure for a board containing multiple looks.
- Each look should contain selected product slots by category.
- Allow shared products across looks.
- Keep matching deterministic and local.
- Avoid generating fake product evidence when a category is missing.

Possible CLI:

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli render-board --template five-look-grid --style "Clean fit" --scene "通勤" --look-count 5 --format png
```

Verification:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_render_template_five_look.py
```

### P2.5 Multi-Look Rendering

Goal: render reference-inspired boards such as 5-look and 8-look outfit
collages.

Work:

- Implement `five-look-grid` first.
- Add `eight-look-collage` only after the 5-look version is stable.
- Add look numbers, compact captions, style tags, and product clusters.
- Keep every product image sourced from local material rows.
- Add graceful placeholders for missing look slots.

Verification:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_render_template_five_look.py
python scripts\verify_render_templates.py
```

### P2.6 Material Quality For Template Rendering

Goal: improve output quality by making local product images template-ready.

Work:

- Run `materials crop-review` on publishable rows.
- Save confirmed crop values with `materials set-crop`.
- Add missing publishable accessories and alternate tops/bottoms.
- Add category-specific placement rules so shoes, bags, accessories, tops, and
  bottoms do not share generic sizing.

Useful commands:

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli materials check
python -m outfit_scout.cli materials gaps --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli materials crop-review --publishable-only --limit 10
python -m outfit_scout.cli materials set-crop --product-id demo-straight-pants --crop 24,16,34,18 --padding 2
```

Verification:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_materials_check.py
python scripts\verify_materials_crop_review.py
```

### P2.7 Optional Mood Or Background Inputs

Goal: allow local mood/background images while keeping evidence boundaries
clear.

Work:

- Add optional CLI arguments such as `--background-image` or `--mood-image`.
- Treat these images as atmosphere only.
- Do not mix mood images into product matching.
- Add visible or metadata-level wording that the board uses local draft
  materials.

Verification:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_render_mood_image.py
```

## Suggested Build Order

1. Write `references/template_notes.md`.
2. Add `single-outfit-card` metadata and PNG rendering.
3. Add a verification script for `single-outfit-card`.
4. Run `materials crop-review` and tune product crop metadata.
5. Add the multi-look internal data model.
6. Implement `five-look-grid`.
7. Implement `eight-look-collage` only after `five-look-grid` is stable.
8. Consider optional mood/background image input.

## Acceptance Criteria

Phase 2 is ready when:

- At least one single-look template looks visibly distinct from the current
  `full-outfit` baseline.
- At least one multi-look template can render a complete board from local
  materials.
- Missing products remain visible as placeholders instead of being hidden.
- Internal/reference-only rows do not enter default publishable rendering.
- Platform reference image crops may be used for internal item analysis, but do
  not enter default publishable rendering unless rights are confirmed.
- Generated boards do not copy reference people, products, watermarks, logos,
  brand visuals, or exact compositions.
- Focused verification scripts pass for every new workflow.
