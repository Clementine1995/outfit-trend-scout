# pinterest-0002 Inspiration Analysis

Source image:

- `references/inspirations/a6684f918f681fd27b062a24022dd85e.jpg`

Boundary:

- Internal reference only.
- Use this image to analyze outfit structure, item categories, silhouettes,
  color palette, search keywords, and internal reference crops.
- Do not use the source image or crops as publishable product material unless
  rights are confirmed separately.

## Outfit Formula

Pink striped oversized shirt + white crop tank + cream wide-leg pants + white
sneakers + canvas tote.

## Style And Scene

- Style: Clean fit, Korean daily, relaxed casual, soft commute.
- Scene: daily, light commute, class, weekend cafe, travel walk.
- Mood: effortless, clean, comfortable, soft, low-contrast.

## Item Breakdown

### Top

- Items: pink striped oversized shirt, white crop tank.
- Silhouette: loose outer shirt over fitted short tank.
- Visual role: soft color accent and upper-body layering.
- Search keywords:
  - pink striped oversized shirt women
  - pink stripe button down shirt women
  - white crop tank top women
  - white ribbed tank inner layer
- Reference crop:
  - `references/inspirations/pinterest-0002-items/top-layering-shirt-tank.jpg`
- Local material status:
  - missing: pink striped oversized shirt
  - missing: white crop tank

### Bottom

- Item: cream high-waist wide-leg pants.
- Silhouette: high waist, straight wide-leg, long full-length drape.
- Visual role: main clean-fit proportion, brightens the outfit.
- Search keywords:
  - cream wide leg pants women
  - ivory high waist wide leg pants
  - white loose straight pants women
  - cream casual trousers women
- Reference crop:
  - `references/inspirations/pinterest-0002-items/cream-wide-leg-pants.jpg`
- Local material status:
  - partial match: `demo-straight-pants` / beige cargo pants.
  - better replacement needed: cream or ivory wide-leg trousers without cargo
    pocket emphasis.

### Shoes

- Item: white low-top sneakers.
- Silhouette: clean minimal sneaker, rounded toe, low platform sole.
- Visual role: casual daily finish, keeps the outfit practical.
- Search keywords:
  - white low top sneakers women
  - minimal white sneakers women
  - white platform sneakers casual
- Reference crop:
  - `references/inspirations/pinterest-0002-items/white-sneakers-detail.jpg`
- Local material status:
  - ready: `demo-loafers` currently points to white low-top sneakers in the
    local demo library.

### Bag

- Item: cream canvas tote bag.
- Silhouette: soft vertical tote, shoulder carry.
- Visual role: practical daily accessory, matches the low-contrast palette.
- Search keywords:
  - cream canvas tote bag women
  - beige canvas shoulder tote
  - minimal canvas tote bag
  - daily canvas tote women
- Reference crop:
  - `references/inspirations/pinterest-0002-items/canvas-tote-bag.jpg`
- Local material status:
  - missing: cream canvas tote.
  - current local bag is black crossbody, which changes the outfit mood.

### Accessory

- Item: none clearly required.
- Optional direction: small silver jewelry or hair clip.
- Search keywords:
  - minimal silver necklace women
  - simple silver hair clip
- Local material status:
  - optional: `usable-black-cat-necklace` exists but may be too playful for this
    soft clean-fit reference.

## Color Palette

- Pink stripe.
- White.
- Cream / ivory.
- Soft sage gray accent.
- Very low contrast, mostly warm light tones.

## Template Recommendation

- Best current template: `single-outfit-card`.
- Preferred layout direction: large outfit preview as the primary visual, with
  product list as secondary support.
- Avoid: dense text blocks, strong black panels, and small outfit previews.

## Material Gaps

`materials gaps` may report the current local library as technically `ready`
because it has publishable rows for top, bottom, shoes, and bag. For this
specific inspiration, "ready" only means renderable. It does not mean visually
faithful.

Priority gaps before rendering a faithful local board:

1. Pink striped oversized shirt.
2. White crop tank.
3. Cream canvas tote bag.
4. Cleaner cream wide-leg pants without cargo-pocket emphasis.

Usable current local materials:

- White low-top sneakers.
- Beige pants as temporary placeholder only.

## Suggested Next Commands

Check current matching:

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli materials gaps --style "Clean fit" --scene "日常" --categories top,bottom,shoes,bag
```

Add owned or authorized replacement materials when ready:

```powershell
python -m outfit_scout.cli materials add-local-image --image data/materials/my-pink-striped-shirt.jpg --name "Pink striped oversized shirt" --category top --style-tags "Clean fit|韩系|relaxed" --scene-tags "日常|通勤|上课" --colors "pink|white" --authorization-status own --source "self-owned"
python -m outfit_scout.cli materials add-local-image --image data/materials/my-white-tank.jpg --name "White crop tank" --category top --style-tags "Clean fit|韩系" --scene-tags "日常|通勤|上课" --colors "white" --authorization-status own --source "self-owned"
python -m outfit_scout.cli materials add-local-image --image data/materials/my-canvas-tote.jpg --name "Cream canvas tote" --category bag --style-tags "Clean fit|韩系|relaxed" --scene-tags "日常|通勤|上课" --colors "cream|white" --authorization-status own --source "self-owned"
```
