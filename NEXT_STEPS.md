# Outfit Trend Scout Next Steps

This file is the handoff checklist for continuing development after commit
`9b5c9b9`.

## Current Baseline

- The app remains CLI-only.
- Material validation, local image intake, demo replacement, product matching,
  and SVG/HTML/PNG rendering are implemented.
- `render-board` supports `--categories`, so a board can render only the parts
  it needs, such as `top,bottom`.
- Online template images can be used only as internal layout references. They
  should be rebuilt as original local templates, not copied.

## 1. Multi-Template Rendering

Goal: make template choice explicit instead of baking one layout into
`render-board`.

Suggested CLI shape:

```powershell
python -m outfit_scout.cli render-board --template split-reference --categories top,bottom,shoes
python -m outfit_scout.cli render-board --template two-piece --categories top,bottom
```

Initial templates:

- `list-basic`: white-background product list for full outfit boards.
- `split-reference`: left reference/preview area plus right product breakdown.
- `two-piece`: compact top + bottom layout with fewer empty areas.
- `full-outfit`: full outfit board for top, bottom, shoes, bag, and accessory.

Implementation notes:

- Keep SVG/HTML/PNG output parity.
- Avoid adding runtime dependencies unless the renderer quality clearly needs it.
- Keep all template inputs local and structured: style, scene, budget,
  categories, product matches, and material status.
- Do not let internal reference images enter default publishable rendering.

## 2. Template Reference Intake

Goal: let good online template screenshots become internal-only design notes.

Suggested workflow:

1. User saves a reference image locally, for example `references/templates/foo.jpg`.
2. User asks Codex to inspect it.
3. Codex extracts layout ideas: regions, hierarchy, typography, colors, item
   placement, and required data fields.
4. Codex rebuilds an original local template from those ideas.

Boundary:

- Do not copy people, products, watermarks, logos, brand visuals, or the original
  image composition exactly.
- Keep the reference image out of default material matching.
- Document each derived template with its intent and source boundary.

## 3. Real Material Replacement

Goal: replace demo rows with owned, authorized, or internal reference material.

Useful commands:

```powershell
python -m outfit_scout.cli materials add-local-image --image data/materials/my-shirt.png --replace-product-id demo-clean-shirt --authorization-status own --source "self-owned" --notes "personal wardrobe photo"
python -m outfit_scout.cli materials check
python -m outfit_scout.cli match-products --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --format png --categories top,bottom
```

Implementation notes:

- Demo rows should stay useful for offline verification but lose priority to real
  materials.
- Add better guidance for missing categories, such as suggesting exact material
  categories to add next.
- Consider a `materials gaps` command after the replacement workflow stabilizes.

## 4. Product Image Presentation

Goal: make local product images look better in generated boards.

Candidate improvements:

- Per-category placement rules for top, bottom, shoes, bag, and accessory.
- Better scaling and anchor positions so shoes/bags do not look like generic
  squares.
- Optional crop/padding metadata in `product_library.csv`.
- More polished missing-material placeholders.
- Template-specific typography and spacing rules.

## 5. Documentation And Verification

Keep these updated with each feature:

- `README.md`: user-facing commands.
- `DEVELOPMENT_LOG.md`: what changed and how to verify it.
- `outfit-trend-scout-dev-doc.md`: current project baseline and boundaries.
- Focused verification script under `scripts/` for each new workflow.

Recommended verification after renderer changes:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_materials_local_image.py
python scripts\verify_render_material_gate.py
python scripts\verify_stage2_render.py
python scripts\verify_stage2_png.py
```
