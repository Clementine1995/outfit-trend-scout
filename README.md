# Outfit Trend Scout

Local CLI for scouting outfit trends, matching them to a curated style library,
and drafting outfit-board content from local, owned, or authorized materials.

The project is intentionally CLI-only for the first version. It does not reuse
login state, bypass platform controls, or download XHS/Taobao platform images as
publishable assets.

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
- Material library hardening: `materials check/list/add-internal-image/
  add-local-image/import-shop-internal/promote`, plus a default material gate
  before rendering.

Current local demo material state:

- `data/product_library.csv` has 5 demo rows.
- 4 rows are publishable by default.
- `demo-hair-clip` is `internal`, so it is excluded from publishable matching
  unless `--include-internal` is explicit.
- `materials check` is expected to report `ERROR=0` with the demo data, plus
  warnings that demo/internal rows should be replaced before real publishing.
- Demo rows remain usable for offline verification, but `match-products` labels
  them as demo placeholders and gives them lower priority than real materials.

## Setup

Use PowerShell from the repository root:

```powershell
cd F:\codex-project\outfit-trend-scout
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
```

`render-board` runs `materials check` first by default. It stops on material
errors, allows non-publishable warnings, and excludes internal materials unless
`--include-internal` is set.

Use `--categories` to customize the board structure for lighter outfits. Valid
categories are `top,bottom,shoes,bag,accessory`; omit categories that do not
belong in the current outfit.

## Material Workflow

The publishable material boundary is controlled by
`data/product_library.csv`.

Important rules:

- `internal` and `unknown` rows are valid for reference, but not publishable by
  default.
- `usable`, `authorized`, `licensed`, and `own` rows can enter default matching.
- Direct image imports are intentionally internal-only until promoted.
- Do not use XHS/Taobao platform images as publishable material unless rights
  are confirmed and reflected in the CSV.

Add direct internal-reference images:

```powershell
python -m outfit_scout.cli materials add-internal-image --url "https://example.com/item.png" --name "Internal reference top" --category top --style-tags "Clean fit" --scene-tags "your scene"
```

Add a local image as internal reference or as publishable material:

```powershell
python -m outfit_scout.cli materials add-local-image --image data/materials/reference-shirt.jpg --name "Shop reference shirt" --category top --style-tags "Clean fit" --scene-tags "通勤" --authorization-status internal --notes "reference only"
python -m outfit_scout.cli materials add-local-image --image data/materials/my-owned-shirt.png --name "Owned white jacket" --category top --style-tags "Clean fit" --scene-tags "通勤" --authorization-status own --source "self-owned"
```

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
python scripts\verify_materials_local_image.py
python scripts\verify_render_material_gate.py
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
python scripts\verify_materials_internal_image.py
python scripts\verify_materials_local_image.py
python scripts\verify_materials_shop_import.py
python scripts\verify_materials_promote.py
python scripts\verify_render_material_gate.py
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

The next useful loop is material library quality:

- Replace demo rows with real self-owned or authorized product materials.
- Use `materials add-local-image --replace-product-id demo-...` for the
  smoothest replacement path.
- Fill out price, category, style tags, scene tags, color, source, and notes.
- Run `materials check` before `render-board`.
- Add a multi-template render system. Good online template images can be used
  as internal-only layout references, then rebuilt as original local templates.
- Keep the app CLI-only until the data and rendering workflow is stable.
