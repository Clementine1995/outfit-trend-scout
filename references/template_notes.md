# Template Reference Notes

These notes convert the local files under `references/templates/` into
text-only layout guidance for Phase 2 template rendering.

The references are internal design notes only. Future templates should rebuild
the layout ideas with original structure, typography, spacing, colors, and local
owned or authorized product materials.

## Boundaries

- Do not copy reference people, faces, poses, watermarks, logos, brand marks, or
  exact image compositions.
- Do not reuse XHS/Taobao platform images as publishable board material unless
  rights are confirmed and recorded in `data/product_library.csv`.
- Do not let these reference files enter default product matching or
  publishable rendering.
- Extract only reusable layout ideas: canvas ratio, region hierarchy, item
  count, label density, color direction, and product placement patterns.
- Keep Phase 2 CLI-only. These notes should inform local SVG/HTML/PNG renderers,
  not a WebUI.

## Reference Index

All current references are vertical boards:

| ID | Source file | Size | Working direction |
| --- | --- | --- | --- |
| R1 | `8️⃣套甜酷辣妹穿搭！已经开始期待夏天啦_6_就叫小徐吧_来自小红书网页版.jpg` | 1080x1440 | dual full-body outfit reference |
| R2 | `不会搭配就照抄这5套_4_衣服搭配研究所_来自小红书网页版.jpg` | 1080x1440 | outfit formula card |
| R3 | `张月夏日百元穿搭 这才是可借鉴的私服！💫_2_Sunny明星同款集_来自小红书网页版.jpg` | 1080x1440 | reference photo plus product list |
| R4 | `日常出行，牛仔裤这么搭配，你试过吗？_5_N one_来自小红书网页版.jpg` | 1080x1440 | core-item mix with sticker products |
| R5 | `林小宅私服穿搭｜线下见面会顺利👸_1_HanaStyle_林小宅同款博_来自小红书网页版.jpg` | 1080x1440 | stacked reference photos plus product list |
| R6 | `解锁女生帅气穿搭，酷妹标配 look！_8_小晴淘衣舍_来自小红书网页版.jpg` | 900x1200 | mood-led product collage |

## Template Families

### Single Outfit Formula

Best represented by R2, with useful overlap from R4.

- One complete outfit is explained through separated product slots.
- Strong title at the top communicates the outfit formula.
- Product cards include category labels, color chips, and short styling notes.
- A full-look preview sits beside or opposite the item breakdown.
- Bottom band can carry compact tips or occasion tags.
- Good candidate for `single-outfit-card`.

### Reference Plus Product List

Best represented by R3 and R5.

- Left side contains one or two large reference/preview images.
- Right side is a clean vertical product column.
- Each product has an image, brand/name-like headline, short description, and
  optional price.
- Works well when there is a strong mood image or local outfit preview.
- For this project, prices should remain hidden by default.

### Core Item Mix

Best represented by R4.

- A main outfit preview anchors one side of the canvas.
- Product cutouts float on the opposite side with sticker-like outlines.
- Labels describe color and category instead of long product details.
- A wavy divider softens the split and makes the board feel more editorial.
- Good candidate for `core-item-mix`.

### Mood Product Collage

Best represented by R6.

- No person or try-on proof is required.
- One large assembled outfit acts as the hero.
- Smaller product clusters show alternates or individual components.
- Title and short slogan create the mood, while the background color carries
  most of the visual identity.
- Good candidate for `cool-girl-board`.

## Per-Reference Notes

### R1: Dual Full-Body Outfit Reference

- Source file: `8️⃣套甜酷辣妹穿搭！已经开始期待夏天啦_6_就叫小徐吧_来自小红书网页版.jpg`
- Canvas / ratio: 1080x1440, 3:4 vertical.
- Layout: two near-equal full-height photo columns with minimal graphic
  treatment.
- Item count: one outfit shown twice from similar angles.
- Typography: none visible inside the reference area.
- Color direction: soft neutral indoor background; black, gray, white, and
  silver outfit palette.
- Label / price usage: none.
- Product placement ideas: useful as a reminder that a board can reserve a
  large left preview region with no dense annotations.
- Rebuild idea: create an original dual-preview or before/after-style region
  using local preview/mood images only, with product slots handled elsewhere.
- Do not copy: the person, pose, room, wall art, bag styling, or exact
  side-by-side crop.

### R2: Outfit Formula Card

- Source file: `不会搭配就照抄这5套_4_衣服搭配研究所_来自小红书网页版.jpg`
- Canvas / ratio: 1080x1440, 3:4 vertical.
- Layout: rounded poster frame; large top title; left product-card grid; right
  full-look preview; bottom tips strip.
- Item count: three visible product cards plus one complete outfit preview.
- Typography: large formula headline, medium category labels, compact body
  notes, pill-like tags.
- Color direction: warm pink, cream, muted green, and soft brown.
- Label / price usage: category labels and styling copy; no price emphasis.
- Product placement ideas: product image above label details, color chips below
  products, plus signs between item cards.
- Rebuild idea: `single-outfit-card` can use a title formula, 2-4 category
  slots, a preview column, and a compact tips footer.
- Do not copy: heart badges, exact wording, drawn icons, model image, product
  photos, or the precise pink card composition.

### R3: Minimal Reference Plus Product List

- Source file: `张月夏日百元穿搭 这才是可借鉴的私服！💫_2_Sunny明星同款集_来自小红书网页版.jpg`
- Canvas / ratio: 1080x1440, 3:4 vertical.
- Layout: large reference image on the left; narrow white product list on the
  right.
- Item count: one reference look plus three product rows.
- Typography: small script-like header; bold brand/name headlines; lighter
  description and price text.
- Color direction: clean white list panel with dark typography; left photo
  carries the color and mood.
- Label / price usage: prices are visible in the reference, but project boards
  should keep prices hidden unless `--show-prices` is explicit.
- Product placement ideas: vertical rhythm of image, headline, description, and
  optional price for each product.
- Rebuild idea: `reference-product-list` can reserve about 55-60 percent for a
  local preview/mood image and 40-45 percent for product rows.
- Do not copy: celebrity/person image, brand names, product images, prices, or
  exact column proportions.

### R4: Jeans-Centered Sticker Board

- Source file: `日常出行，牛仔裤这么搭配，你试过吗？_5_N one_来自小红书网页版.jpg`
- Canvas / ratio: 1080x1440, 3:4 vertical.
- Layout: large outfit preview on the left; wavy divider; right-side product
  cutouts arranged vertically.
- Item count: one full outfit preview plus four component items.
- Typography: chunky outlined labels, usually color plus category.
- Color direction: warm beige background, white sticker outlines, brown label
  shadow.
- Label / price usage: no prices; labels are short and category-led.
- Product placement ideas: sticker outlines help product images read clearly on
  a colored background; labels sit beside each cutout instead of below.
- Rebuild idea: `core-item-mix` can use one hero outfit/product on the left,
  category-specific cutout positions on the right, and short color/category
  labels.
- Do not copy: the person, phone-mirror pose, wavy line shape, exact beige
  palette, product cutouts, or label styling.

### R5: Stacked Reference Photos Plus Product List

- Source file: `林小宅私服穿搭｜线下见面会顺利👸_1_HanaStyle_林小宅同款博_来自小红书网页版.jpg`
- Canvas / ratio: 1080x1440, 3:4 vertical.
- Layout: left column with two stacked reference photos; right column with four
  product rows on white.
- Item count: two reference images plus four product rows.
- Typography: bold product headline, smaller description, price below.
- Color direction: high contrast between photo column and clean white product
  column.
- Label / price usage: prices are visible in the reference; hide by default in
  project output.
- Product placement ideas: repeated product row module supports dense but
  readable lists.
- Rebuild idea: extend the reference/product-list family with optional two-image
  preview support, but source previews must be local and authorized.
- Do not copy: person images, event photos, brand names, watermark/logo, product
  images, or exact two-photo crop.

### R6: Cool-Girl Product Collage

- Source file: `解锁女生帅气穿搭，酷妹标配 look！_8_小晴淘衣舍_来自小红书网页版.jpg`
- Canvas / ratio: 900x1200, 3:4 vertical.
- Layout: colored background; large assembled outfit on the left; smaller item
  cluster on the right; title near top center-right; caption near lower center.
- Item count: one complete product collage plus three or four separated product
  elements.
- Typography: decorative title mixed with small English subtitle and caption.
- Color direction: dusty pink background with black and pink product palette.
- Label / price usage: no prices; mood copy is more important than item specs.
- Product placement ideas: oversized hero product assembly, diagonal balance,
  and sparse text.
- Rebuild idea: `cool-girl-board` can use a darker or sharper palette, one hero
  outfit assembly, smaller product alternates, and a short mood line.
- Do not copy: exact outfit, plaid pattern composition, title phrase, decorative
  type, butterfly, background color, or product arrangement.

## Derived Template Candidates

### `single-outfit-card`

- Intent: one complete outfit with a strong formula title and readable product
  breakdown.
- Inputs: style, scene, categories, selected product matches, optional tags.
- Default categories: `top,bottom,shoes,bag,accessory`.
- Rendering notes: large title, 2-4 product cards, one preview/summary area,
  optional footer tips.
- First implementation priority: high.

### `reference-product-list`

- Intent: local preview/mood image plus a clean product list.
- Inputs: style, scene, categories, selected product matches, optional local
  preview or mood image.
- Default categories: `top,bottom,shoes,bag`.
- Rendering notes: keep product rows consistent; prices hidden by default.
- First implementation priority: medium, after the local image boundary is clear.

### `core-item-mix`

- Intent: one key item or outfit anchor with several matching components.
- Inputs: style, scene, core category, selected product matches.
- Default categories: `top,bottom,shoes,accessory`.
- Rendering notes: category-specific placement, sticker-style product treatment,
  short labels.
- First implementation priority: medium.

### `cool-girl-board`

- Intent: mood-led board for black, sharp, or street-style outfits.
- Inputs: style, scene, selected product matches, optional mood phrase.
- Default categories: `top,bottom,shoes,bag,accessory`.
- Rendering notes: stronger contrast, sparse text, one hero outfit assembly, and
  smaller product clusters.
- First implementation priority: medium-low.

### `five-look-grid`

- Intent: multi-look board for "copy this outfit" style content.
- Inputs: style, scene, look count, selected product slots per look.
- Default look count: 5.
- Rendering notes: needs the Phase 2 multi-look data model before rendering.
- First implementation priority: later.

### `eight-look-collage`

- Intent: dense seasonal collage with many outfit combinations.
- Inputs: style, scene, look count, selected product slots per look.
- Default look count: 8.
- Rendering notes: should wait until `five-look-grid` is stable.
- First implementation priority: later.

## Suggested Next Step

Move to P2.2 by adding template metadata only, before changing drawing logic.
The lowest-risk first target is `single-outfit-card` because it can reuse the
current single-board product matching and material gate.
