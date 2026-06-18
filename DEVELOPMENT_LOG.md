# Outfit Trend Scout Development Log

## 2026-06-15

### Completed

- Step 1: project scaffold, default config, local folders, and 50-style library.
- Step 2: low-risk collection path.
  - Tried non-login XHS keyword collection first.
  - Confirmed non-login search may not expose parseable results.
  - Added manual XHS note URL fallback.
  - Added SQLite storage at `data/trends.sqlite`.
  - Added dedupe by `platform + note_id`.
- Step 3: local trend analysis and style matching.
  - Added `analyze --days 7`.
  - Added `styles stats --days 7`.
  - Added scoring with missing-metric awareness.
  - Tightened style matching to style names and aliases to avoid noisy matches.
- External Skill/prompt research for later Codex Skill packaging.
  - No mature ready-to-use XHS outfit copywriting Codex Skill was found.
  - Use `anthropics/skills` as a structural reference for future `SKILL.md`, `references/`, and `scripts/`.
  - Use `f/awesome-chatgpt-prompts` / `prompts.chat` only as prompt organization reference, not as direct copywriting content.
  - Avoid leaked-prompt repositories for compliance and provenance reasons.
- Step 4: rule-based candidate topic generation.
  - Added `generate --count 10`.
  - Uses analyzed local trends and matched styles.
  - Outputs `outputs/YYYY-MM-DD/daily-report.md`.
  - Each topic includes title, style, target audience, scene, budget hint, reason, Taobao search keywords, and source trend.
- Step 5 first pass: rule-based titles, hashtags, and short copy.
  - Extended generated daily report with 3 title options, hashtag suggestions, and 2 short-copy options per topic.
  - Kept copy generation local/rule-based; no OpenAI API yet.
  - Copy follows early low-AI-flavor rules: concrete scene, concrete items, short paragraphs, no overused hard-sell openings.
- Step 6: board brief generation.
  - Extended `generate --count 10` to also output `outputs/YYYY-MM-DD/board-briefs.md`.
  - Each brief includes canvas ratio, visual style, cover text, item slots, layout notes, bottom keywords, and budget note.
  - Briefs keep the first visual direction as Taobao-list-style white background and repeat素材合规边界.
- Step 7: local product material library and matching.
  - Added `data/product_library.csv` template via `init`.
  - Added `match-products --style "Clean fit" --scene "通勤" --budget 300`.
  - Matches local products by style tags, scene tags, budget, category, and authorization status.
  - Excludes internal-reference materials by default; `--include-internal` is explicit.
- Second-stage render prototype, dependency-light version.
  - Local environment has no Pillow/CairoSVG/ReportLab installed, and project currently has no runtime dependencies.
  - Added `render-board --style "Clean fit" --scene "通勤" --budget 300`.
  - Outputs `outputs/YYYY-MM-DD/board-<style>-<scene>.svg` and `.html` as 4:5 white-background board drafts by default.
  - SVG is kept as editable/intermediate output; HTML is kept for future Playwright screenshot-to-PNG export.
  - Pillow remains the planned pure-Python PNG path once a renderer dependency is added.
  - Drafts use product matches, placeholders, layout text, and compliance notes.
- PNG export first pass.
  - `render-board` now supports `--format png` and default `--format all` includes PNG.
  - PNG export uses Windows `System.Drawing` through PowerShell, keeping the project Python dependency-free for now.
  - Browser screenshot exporter code is kept as a future SVG/HTML-to-PNG path, but not used by default because local Edge headless GPU failed in the current sandbox.
  - Pillow remains the future pure-Python renderer path if we decide to add dependencies.
- Local image-aware rendering.
  - `init` now creates demo product PNGs under `data/materials/` so offline rendering can be tested without Taobao/XHS assets.
  - SVG/HTML outputs use local `<image>` references when `image_path` exists.
  - PNG output loads existing local images and scales them into product slots; missing images still fall back to placeholders.
  - Taobao/XHS images are still not treated as publishable素材 unless authorization is confirmed in `product_library.csv`.

- Material library hardening.
  - Added `materials check` to validate `data/product_library.csv` before publishable rendering.
  - Checks required columns, image file existence, allowed categories, allowed authorization statuses, numeric prices, non-empty style and scene tags, and duplicate product IDs.
  - Keeps `internal` and `unknown` as valid non-publishable statuses, reported as WARN and excluded from publishable matching by default.
  - Output is grouped by `OK` / `WARN` / `ERROR`; the command exits non-zero when ERROR issues are present.
- Material library listing.
  - Added `materials list` to inspect local product rows without editing the CSV.
  - Supports category, authorization status, publishable-only, and limit filters.
  - Shows category and authorization counts plus each material's image path, tags, price, and publishable boundary.
- Internal-reference image intake.
  - Added `materials add-internal-image` for manually provided direct image URLs.
  - Downloads only explicit http/https image URLs, with no Taobao page crawling, login reuse, or platform bypass.
  - Saves files under `data/materials/internal/` and appends rows to `data/product_library.csv`.
  - New rows are always `authorization_status=internal`, documented as internal reference only, and excluded from publishable matching by default.
- Local image replacement workflow.
  - Added `materials add-local-image` for copying a local image into the material library.
  - Supports `--authorization-status internal/unknown/usable/authorized/licensed/own`.
  - Supports `--replace-product-id demo-...` so demo rows can be replaced without hand-editing CSV.
  - Omitted name/category/style/scene/price/color fields inherit from the replaced row.
  - `materials check` now warns on demo rows so offline placeholders are not mistaken for real publishable materials.
  - `match-products` labels demo placeholders and gives them a small score penalty so real materials win ties.
- Shop hot-product internal import.
  - Added `materials import-shop-internal` for manually prepared or authorized shop hot-product CSV files.
  - Required CSV fields are `product_name`, `image_url`, and `category`; optional fields include `rank`, `hot_score`, `sales`, `product_url`, `price`, `style_tags`, `scene_tags`, and `colors`.
  - Sorts by rank first or hot score/sales when rank is absent, then downloads selected direct image URLs.
  - Imported shop rows are always internal reference materials and do not enter publishable matching unless `--include-internal` is explicit.
- Material promotion for personal workflow.
  - Added `materials promote` to update an existing product row from internal reference to `usable`, `authorized`, `licensed`, or `own`.
  - Supports optional replacement `image_path`, source text, and notes.
  - Kept evidence fields optional for the current personal-use workflow; publishable status now controls default matching and rendering inclusion.
- Render material gate.
  - `render-board` now runs material validation before rendering by default.
  - Rendering stops on material ERROR issues and prints the failed fields.
  - Non-publishable/internal WARN issues are allowed in default mode because default matching excludes them.
  - `--include-internal` prints an explicit warning, and `--skip-material-check` remains available for quick local experiments.
- Render template quality pass.
  - Updated SVG/HTML/PNG board layout from a simple card grid to a two-zone board.
  - Left side now shows a full outfit preview assembled from local product images.
  - Right side shows a vertical product breakdown with category, name, price, and material status.
  - Demo rows are rendered as `demo待替换`, and missing categories remain visible as material gaps.
  - Added `render-board --categories top,bottom` so each board can render only the outfit parts it needs.
- Follow-up template direction.
  - Plan a multi-template render system such as `list-basic`, `split-reference`, `two-piece`, and `full-outfit`.
  - Good online template images may be used as internal-only layout references.
  - Rebuild those references as original local templates rather than copying source images, people, products, watermarks, or brand visuals.

### Current Commands

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli styles list
python -m outfit_scout.cli collect --platform xhs --keyword "小个子穿搭" --url-file links.txt
python -m outfit_scout.cli show trends --keyword "小个子穿搭"
python -m outfit_scout.cli analyze --days 7
python -m outfit_scout.cli styles stats --days 7
python -m outfit_scout.cli generate --count 10
python -m outfit_scout.cli materials check
python -m outfit_scout.cli materials list --publishable-only
python -m outfit_scout.cli materials add-internal-image --url "https://example.com/item.png" --name "Internal reference top" --category top --style-tags "Clean fit" --scene-tags "通勤"
python -m outfit_scout.cli materials add-local-image --image data/materials/my-shirt.png --replace-product-id demo-clean-shirt --authorization-status own --source "self-owned" --notes "personal wardrobe photo"
python -m outfit_scout.cli materials add-local-image --image data/materials/reference-shirt.jpg --name "Shop reference shirt" --category top --style-tags "Clean fit" --scene-tags "通勤" --authorization-status internal --notes "reference only"
python -m outfit_scout.cli materials import-shop-internal --csv shop_hot_products.csv --shop-name "Example Taobao Shop" --style-tags "Clean fit" --scene-tags "通勤" --limit 20
python -m outfit_scout.cli materials promote --product-id demo-hair-clip --authorization-status own --notes "personal use"
python -m outfit_scout.cli match-products --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --skip-material-check
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --format png
```

### Verification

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

Expected outputs:

```text
Step 2 offline verification passed: parser, sqlite save, dedupe, query
Step 3 offline verification passed: scoring, style matching, style stats
Step 4 offline verification passed: topic generation, markdown daily report
Step 5 draft-copy verification passed: title variants, hashtags, short copy
Step 6 offline verification passed: board brief generation, markdown export
Step 7 offline verification passed: product library template, product matching
Materials check verification passed: readiness warnings and validation errors
Materials list verification passed: inventory listing and filters
Materials internal image verification passed: download, CSV append, and internal-only boundary
Materials local image verification passed: replace demo, check, match, and render
Materials shop import verification passed: hot CSV import and internal-only boundary
Materials promote verification passed: internal reference promoted into default matching
Render material gate verification passed: pre-render checks, blocking, and skip override
Stage 2 render verification passed: SVG and HTML board draft export
Stage 2 PNG verification passed: Windows System.Drawing export
```

### Local Data Notes

- `data/trends.sqlite` is local runtime data and ignored by git.
- `links.txt` is a local manual-link input file and should not be committed unless intentionally sanitized.
- `__pycache__/` folders are ignored.

### Important Decisions

- Keep the first version CLI-only. No WebUI yet.
- Do not use login state for now.
- Do not bypass platform risk controls.
- Do not download platform images as publishing material.
- Keep MediaCrawler as architecture/reference only, not copied into this project.
- Current low-risk collection flow is manual URL fallback after non-login keyword search fails.

### Next Step

See `NEXT_STEPS.md` for the detailed continuation checklist.

Suggested scope:

- Add explicit multi-template rendering with `--template`.
- Rebuild good online template references as original local templates.
- Replace demo rows with real user-owned or authorized product rows.
- Improve per-category product image placement and missing-material guidance.
- Keep all render paths available: Windows System.Drawing for dependency-light PNG now, SVG/HTML/browser screenshot for future Playwright export, Pillow for future pure Python PNG export.
