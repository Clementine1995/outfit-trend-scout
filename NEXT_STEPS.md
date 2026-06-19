# Outfit Trend Scout Next Steps

This file is the handoff checklist for continuing development after commit
`9b5c9b9`.

## Current Baseline

- The app remains CLI-only.
- Material validation, local image intake, demo replacement, product matching,
  and SVG/HTML/PNG rendering are implemented.
- `materials gaps` reports publishable non-demo gaps by category and suggests
  the next local-image replacement command.
- `render-board` supports `--categories`, so a board can render only the parts
  it needs, such as `top,bottom`.
- `render-board` supports explicit `--template` selection for the current
  `list-basic`, `split-reference`, `two-piece`, and `full-outfit` templates.
- Online template images can be used only as internal layout references. They
  should be rebuilt as original local templates, not copied.
- PNG boards now hide prices by default, crop white/transparent margins around
  local product images, and use lighter category/name product labels.
- `product_library.csv` supports optional crop/padding metadata for product
  images that need explicit placement control.
- AI-generated images are acceptable only as optional mood/background/reference
  material, not as real try-on or product evidence.

## 1. Multi-Template Rendering

Goal: grow the first explicit template baseline into a higher-quality template
set instead of baking one layout into `render-board`.

The detailed second-phase plan is in `PHASE_2_TEMPLATE_RENDERING.md`.

Suggested CLI shape:

```powershell
python -m outfit_scout.cli render-board --template split-reference --categories top,bottom,shoes
python -m outfit_scout.cli render-board --template two-piece --categories top,bottom
```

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
- Next quality pass: make the templates visually distinct instead of only
  changing labels and default categories.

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
- Reference images may be inspected to identify garment categories, silhouettes,
  colors, likely search keywords, and internal-only item crops.
- Cropped items from platform images stay internal unless rights are confirmed
  separately.
- Document each derived template with its intent and source boundary.

## 3. Real Material Replacement

Goal: replace demo rows with owned, authorized, or internal reference material.

Useful commands:

```powershell
python -m outfit_scout.cli materials add-local-image --image data/materials/my-shirt.png --replace-product-id demo-clean-shirt --authorization-status own --source "self-owned" --notes "personal wardrobe photo"
python -m outfit_scout.cli materials check
python -m outfit_scout.cli materials gaps --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli match-products --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --format png --categories top,bottom
```

Implementation notes:

- Demo rows should stay useful for offline verification but lose priority to real
  materials.
- Use `materials gaps` before rendering real boards so demo placeholders are not
  mistaken for real publishable material.
- Next quality pass: replace demo rows with actual owned or authorized images.

## 4. Product Image Presentation

Goal: make local product images look better in generated boards.

First pass completed:

- Prices are hidden by default in board drafts.
- `render-board --show-prices` can opt back into visible prices.
- PNG rendering crops white/transparent image margins before placing products.
- Right-side product information is lighter: category, product name, and a
  simple draft detail instead of dense status and price text.
- Product rows can now specify `crop_left_pct`, `crop_top_pct`,
  `crop_right_pct`, `crop_bottom_pct`, and `padding_pct`.
- `materials preview-crop` can render a side-by-side single-product crop preview
  without editing CSV.
- `materials set-crop` saves confirmed crop/padding values into
  `product_library.csv`.
- `materials crop-review` can generate saved crop/padding previews for multiple
  product rows without editing CSV.

Candidate improvements:

- Template-specific placement rules for top, bottom, shoes, bag, and accessory.
- Better defaults for images with built-in labels, text, or bottom strips.
- Review generated `materials crop-review` batches and then save confirmed
  values with `materials set-crop`.
- More polished missing-material placeholders.
- Template-specific typography and spacing rules.
- Optional local AI background or mood-image input, clearly labeled as
  atmosphere/reference only.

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
