# Outfit Trend Scout

Local CLI for scouting outfit trends, matching them to a curated style library,
and drafting outfit-board content from local, owned, or authorized materials.

The project is intentionally CLI-only for the first version. It does not reuse
login state or bypass platform controls. Platform images may be used as
internal references for outfit analysis, item detection, and reference crops,
but they are not publishable assets unless rights are confirmed.

## Current Status

Completed:

- Step 1: Python CLI scaffold, default config, local folders, and a 50-style
  library in `config/style_library.yaml`.
- Step 2: low-risk XHS collection path with manual URL fallback, SQLite storage
  in `data/trends.sqlite`, and dedupe by `platform + note_id`.
- Step 3: local trend analysis, `analyze --days 7`, `styles stats --days 7`,
  and tightened style matching based on style names and aliases.
- Step 4: `generate --count 10` daily Markdown report output under
  `outputs/YYYY-MM-DD/daily-report.md`.
- Step 5: local rule-based titles, hashtags, and short copy. No OpenAI API is
  used.
- Step 6: outfit-board briefs in `outputs/YYYY-MM-DD/board-briefs.md`.
- Step 7: local product material library in `data/product_library.csv` and
  `match-products`.
- Stage 2 render prototype: `render-board` exports SVG, HTML, and PNG drafts.
  PNG currently uses Windows System.Drawing through PowerShell, keeping Python
  runtime dependencies at zero.
- The board template uses a left-side outfit preview plus a right-side product
  breakdown, so missing categories and demo placeholders are visible.
- PNG boards now use a lighter product-breakdown style: product images are
  auto-cropped against white margins, prices are hidden by default, and the
  right side uses simple category/name labels instead of dense item details.
- Material library hardening: `materials check/list/add-internal-image/
  add-local-image/import-shop-internal/promote`, plus a default material gate
  before rendering.

Current local demo material state:

- `data/product_library.csv` has 7 local material rows in the current working
  library.
- 6 rows are publishable by default.
- `demo-hair-clip` is `internal`, so it is excluded from publishable matching
  unless `--include-internal` is explicit.
- `materials check` is expected to report `ERROR=0` with the demo data, plus
  warnings that demo/internal rows should be replaced before real publishing.
- Demo rows remain usable for offline verification, but `match-products` labels
  them as demo placeholders and gives them lower priority than real materials.

## Setup

Use PowerShell from the repository root:

```powershell
cd E:\workspace\outfit-trend-scout
$env:PYTHONPATH = "src"
```

Optional editable install:

```powershell
python -m pip install -e .
```

The project currently has no Python package dependencies.

## Common Commands

Initialize or refresh default local files:

```powershell
python -m outfit_scout.cli init
```

List styles:

```powershell
python -m outfit_scout.cli styles list
```

Collect trend records. Non-login keyword collection may return no parseable
results; manual XHS note URLs are the current fallback:

```powershell
python -m outfit_scout.cli collect --platform xhs --keyword "your keyword" --url-file links.txt
python -m outfit_scout.cli show trends --keyword "your keyword"
```

Analyze local trends and style heat:

```powershell
python -m outfit_scout.cli analyze --days 7
python -m outfit_scout.cli styles stats --days 7
```

Record outfit inspirations as structured formulas. This is manual-first: links,
screenshots, and notes are internal references. Platform reference images can
be inspected to identify outfit structure, likely product categories, visual
attributes, search keywords, and item crops, but those crops stay
internal-only unless rights are confirmed.
Priority inspiration platforms are XHS, Douyin, and Instagram; Taobao, Weibo,
and Pinterest are supported as secondary references.

```powershell
python -m outfit_scout.cli inspirations add --platform xhs --source "https://example.com/note" --title "Short top commute formula" --style "Clean fit" --scene "通勤" --formula "short top + cargo pants + sneakers + small bag" --categories top,bottom,shoes,bag --colors "black|white|beige" --notes "manual inspiration only"
python -m outfit_scout.cli inspirations list --platform xhs
python -m outfit_scout.cli inspirations formulas
python -m outfit_scout.cli inspirations inspect-image --image references/inspirations/example.jpg --id example-001 --title "Soft commute reference" --style "Clean fit" --scene "通勤" --formula "striped shirt + tank + wide-leg pants + sneakers + tote" --item top="striped shirt and tank" --keywords top="条纹衬衫 女|白色背心 内搭" --crop top=120,180,260,260
```

Generate content drafts:

```powershell
python -m outfit_scout.cli generate --count 10
```

This writes:

- `outputs/YYYY-MM-DD/daily-report.md`
- `outputs/YYYY-MM-DD/board-briefs.md`

Inspect and validate the local material library:

```powershell
python -m outfit_scout.cli materials check
python -m outfit_scout.cli materials list --publishable-only
python -m outfit_scout.cli materials gaps --style "Clean fit" --scene "your scene" --budget 300
```

Replace a demo row with a local self-owned or authorized image:

```powershell
python -m outfit_scout.cli materials add-local-image --image data/materials/my-shirt.png --replace-product-id demo-clean-shirt --authorization-status own --source "self-owned" --notes "personal wardrobe photo"
```

Match local products for a board:

```powershell
python -m outfit_scout.cli match-products --style "Clean fit" --scene "your scene" --budget 300
```

Render a board draft:

```powershell
python -m outfit_scout.cli render-board --style "Clean fit" --scene "your scene" --budget 300
python -m outfit_scout.cli render-board --style "Clean fit" --scene "your scene" --budget 300 --format png
python -m outfit_scout.cli render-board --style "Clean fit" --scene "your scene" --budget 300 --format png --categories top,bottom
python -m outfit_scout.cli render-board --style "Clean fit" --scene "your scene" --budget 300 --template two-piece
python -m outfit_scout.cli render-board --style "Clean fit" --scene "your scene" --budget 300 --format png --show-prices
```

`render-board` runs `materials check` first by default. It stops on material
errors, allows non-publishable warnings, and excludes internal materials unless
`--include-internal` is set.

Prices are hidden in board drafts by default because reference templates often
use the product image and category as the primary visual signal. Use
`--show-prices` only when the price fields are intentionally part of the board.

AI-generated images can help as local mood backgrounds, texture, or atmosphere
references, but they should not be presented as real try-on photos or product
evidence.

Use `--categories` to customize the board structure for lighter outfits. Valid
categories are `top,bottom,shoes,bag,accessory`; omit categories that do not
belong in the current outfit.

Use `--template` to choose the board layout. Current templates:

- `list-basic`: white-background product list baseline.
- `split-reference`: default left preview plus right product breakdown.
- `two-piece`: compact top + bottom board; defaults to `top,bottom` when
  `--categories` is omitted.
- `full-outfit`: full top, bottom, shoes, bag, and accessory board baseline.
- `single-outfit-card`: Phase 2 formula-card template with a larger outfit
  preview, product cards, and lightweight styling notes.

## Material Workflow

The publishable material boundary is controlled by
`data/product_library.csv`.

Product image presentation can be adjusted per row with optional metadata:

- `crop_left_pct`, `crop_top_pct`, `crop_right_pct`, `crop_bottom_pct`: percent
  trimmed from each side of the source image before rendering.
- `padding_pct`: extra padding inside the board slot after cropping.

Leave these fields blank for the default auto white-margin crop. Fill them when
the source image contains built-in labels, brand text, bottom strips, or other
non-product layout elements that the renderer should not guess about.

Important rules:

- `internal` and `unknown` rows are valid for reference, but not publishable by
  default.
- `usable`, `authorized`, `licensed`, and `own` rows can enter default matching.
- Direct image imports are intentionally internal-only until promoted.
- Do not use XHS/Taobao platform images as publishable material unless rights
  are confirmed and reflected in the CSV.
- Platform screenshots or saved reference images may be used to identify
  categories, silhouettes, colors, and similar-item search keywords. Cropped
  item references from those images must stay `internal` and should not be
  rendered as publishable product material by default.

Add direct internal-reference images:

```powershell
python -m outfit_scout.cli materials add-internal-image --url "https://example.com/item.png" --name "Internal reference top" --category top --style-tags "Clean fit" --scene-tags "your scene"
```

Add a local image as internal reference or as publishable material:

```powershell
python -m outfit_scout.cli materials add-local-image --image data/materials/reference-shirt.jpg --name "Shop reference shirt" --category top --style-tags "Clean fit" --scene-tags "通勤" --authorization-status internal --notes "reference only"
python -m outfit_scout.cli materials add-local-image --image data/materials/my-owned-shirt.png --name "Owned white jacket" --category top --style-tags "Clean fit" --scene-tags "通勤" --authorization-status own --source "self-owned"
```

Find material gaps before real publishing:

```powershell
python -m outfit_scout.cli materials gaps --style "Clean fit" --scene "通勤" --budget 300 --categories top,bottom,shoes
```

`materials gaps` treats demo rows as gaps. It reports whether each category is
`ready`, `demo-only`, or `missing`, and prints the next `materials
add-local-image` command to run.

Preview and save product image crop metadata:

```powershell
python -m outfit_scout.cli materials preview-crop --product-id demo-straight-pants --crop 24,16,34,18 --padding 2
python -m outfit_scout.cli materials set-crop --product-id demo-straight-pants --crop 24,16,34,18 --padding 2
python -m outfit_scout.cli materials crop-review --publishable-only --limit 10
```

`preview-crop` writes a side-by-side original/adjusted preview PNG under
`outputs/YYYY-MM-DD/` without changing the CSV. `set-crop` writes the selected
values into `data/product_library.csv`.

`crop-review` renders saved crop/padding previews for multiple rows without
editing the CSV. Use `--category`, repeated `--product-id`, `--publishable-only`,
and `--limit` to keep the review batch small.

Import a manually prepared shop hot-product CSV as internal reference:

```powershell
python -m outfit_scout.cli materials import-shop-internal --csv shop_hot_products.csv --shop-name "Example Shop" --style-tags "Clean fit" --scene-tags "your scene" --limit 20
```

Promote a row after confirming it is owned or authorized:

```powershell
python -m outfit_scout.cli materials promote --product-id demo-hair-clip --authorization-status own --notes "personal use"
```

## Verification

Run the focused verification scripts:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_step4.py
python scripts\verify_step5.py
python scripts\verify_step6.py
python scripts\verify_step7.py
python scripts\verify_materials_check.py
python scripts\verify_materials_list.py
python scripts\verify_materials_gaps.py
python scripts\verify_materials_crop_preview.py
python scripts\verify_materials_crop_review.py
python scripts\verify_materials_local_image.py
python scripts\verify_inspirations.py
python scripts\verify_render_templates.py
python scripts\verify_render_material_gate.py
python scripts\verify_render_template_single_outfit.py
python scripts\verify_stage2_render.py
python scripts\verify_stage2_png.py
```

Full offline verification set:

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_step2.py
python scripts\verify_step3.py
python scripts\verify_step4.py
python scripts\verify_step5.py
python scripts\verify_step6.py
python scripts\verify_step7.py
python scripts\verify_materials_check.py
python scripts\verify_materials_list.py
python scripts\verify_materials_gaps.py
python scripts\verify_materials_crop_preview.py
python scripts\verify_materials_crop_review.py
python scripts\verify_materials_internal_image.py
python scripts\verify_materials_local_image.py
python scripts\verify_inspirations.py
python scripts\verify_materials_shop_import.py
python scripts\verify_materials_promote.py
python scripts\verify_render_templates.py
python scripts\verify_render_material_gate.py
python scripts\verify_render_template_single_outfit.py
python scripts\verify_stage2_render.py
python scripts\verify_stage2_png.py
```

## Local Files

Do not commit these unless intentionally sanitized or explicitly requested:

- `data/trends.sqlite`
- `links.txt`
- `__pycache__/`
- generated dated files under `outputs/`

## Next Suggested Work

See `NEXT_STEPS.md` for the current continuation checklist.
See `PHASE_2_TEMPLATE_RENDERING.md` for the reference-inspired template
rendering plan.

Top priorities:

- Improve visual differences between the current `list-basic`,
  `split-reference`, `two-piece`, and `full-outfit` template baselines.
- Rebuild good online template references as original local templates.
- Replace demo rows with real self-owned or authorized product materials.
- Improve product-image placement and missing-material guidance.
- Keep the app CLI-only until the data and rendering workflow is stable.
