# Outfit Trend Scout 开发文档 v6

本文档以 `README.md` 和 `DEVELOPMENT_LOG.md` 为当前进度准线，记录项目定位、已完成能力、边界约束、常用命令和下一步方向。

## 1. 项目定位

`Outfit Trend Scout` 是一个本地 CLI 工具，用于辅助穿搭账号做趋势发现、选题生成、文案草稿、穿搭板 brief、商品素材匹配和本地渲染草稿。

第一版继续保持：

- CLI-only，不做 WebUI。
- 本地运行、本地存储，不自动发布。
- 不复用登录态，不绕过平台风控。
- 不直接抓取小红书/淘宝页面图片作为发布素材。
- 小红书和淘宝/店铺图片只通过用户手动整理的链接或 CSV 进入内部参考流程。
- 素材库继续区分 `internal` / `unknown` 和可进入默认渲染的 publishable 状态。

## 2. 当前完成状态

### Step 1：项目骨架

已完成：

- Python CLI 项目结构。
- 默认配置文件。
- 本地目录初始化。
- `config/style_library.yaml` 50 个初始穿搭风格。

验证：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli init
python -m outfit_scout.cli styles list
```

### Step 2：小红书低风险采集

已完成：

- 非登录关键词采集尝试。
- 手动 URL / URL 文件兜底。
- SQLite 存储：`data/trends.sqlite`。
- 按 `platform + note_id` 去重。
- 不下载平台图片作为发布素材。

常用命令：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli collect --platform xhs --keyword "小个子穿搭" --url-file links.txt
python -m outfit_scout.cli show trends --keyword "小个子穿搭"
```

### Step 3：趋势分析和风格匹配

已完成：

- `analyze --days 7`。
- `styles stats --days 7`。
- 趋势评分。
- 基于风格名和 aliases 的本地风格匹配，减少噪声命中。

常用命令：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli analyze --days 7
python -m outfit_scout.cli styles stats --days 7
```

### Step 4：日报生成

已完成：

- `generate --count 10`。
- 输出 `outputs/YYYY-MM-DD/daily-report.md`。
- 每个选题包含标题、风格、人群、场景、预算、推荐理由、淘宝搜索词和来源趋势。

常用命令：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli generate --count 10
```

### Step 5：标题、话题和短文案

已完成：

- 每个选题生成标题版本。
- 生成 hashtags。
- 生成短文案版本。
- 规则版去 AI 味，不接 OpenAI API。

当前原则：

- 文案短一点、具体一点。
- 少用硬广和泛化形容词。
- 多写具体场景、具体单品和明确搭配理由。

### Step 6：穿搭板 brief

已完成：

- `generate --count 10` 同时输出 `outputs/YYYY-MM-DD/board-briefs.md`。
- brief 包含画布比例、视觉风格、封面文字、单品槽位、布局说明、底部关键词和预算说明。

### Step 7：本地商品素材库

已完成：

- `data/product_library.csv` 本地商品素材库模板。
- `match-products` 按 top / bottom / shoes / bag / accessory 匹配。
- 默认排除 `internal` / `unknown`。
- `--include-internal` 显式纳入内部参考素材。

常用命令：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli match-products --style "Clean fit" --scene "通勤" --budget 300
```

## 3. Stage 2 渲染能力

已完成：

- `render-board` 支持 SVG、HTML、PNG。
- 默认 `--format all` 会生成 SVG、HTML 和 PNG 草稿。
- PNG 当前使用 Windows `System.Drawing` + PowerShell 本地绘制。
- 当前不新增 Python 运行时依赖。
- SVG/HTML 保留为后续模板优化和浏览器截图路径。
- 当前模板为左右分区：左侧整套搭配预览，右侧竖向单品拆解。
- 单品拆解展示品类、名称、价格和素材状态；缺失品类会保留占位提醒。
- demo 行会显示为待替换状态，避免误认为真实可发布素材。
- `render-board --categories top,bottom` 可按单次选题自定义模板结构，只展示需要的单品。

常用命令：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --format png
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --format png --categories top,bottom
```

## 4. 素材库质量闭环

已完成命令：

- `materials check`
- `materials list`
- `materials add-internal-image`
- `materials add-local-image`
- `materials import-shop-internal`
- `materials promote`

当前规则：

- `internal` 和 `unknown` 是合法状态，但默认不进入 publishable 匹配和渲染。
- `usable`、`authorized`、`licensed`、`own` 可进入默认匹配。
- 直接图片导入一律先作为 `internal`。
- 本地图片可通过 `materials add-local-image` 进入素材库；替换 demo 行时使用 `--replace-product-id`，未填写字段会沿用原行。
- 店铺热品 CSV 导入一律先作为 `internal`。
- 只有确认可用后，才通过 `materials promote` 提升授权状态。
- demo 行只用于离线验证，`materials check` 会提示后续需要替换。
- `match-products` 会标出 demo placeholder，并给 demo 行轻微降权，让真实素材优先。

常用命令：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli materials check
python -m outfit_scout.cli materials list --publishable-only
python -m outfit_scout.cli materials add-internal-image --url "https://example.com/item.png" --name "Internal reference top" --category top --style-tags "Clean fit" --scene-tags "通勤"
python -m outfit_scout.cli materials add-local-image --image data/materials/my-shirt.png --replace-product-id demo-clean-shirt --authorization-status own --source "self-owned" --notes "personal wardrobe photo"
python -m outfit_scout.cli materials add-local-image --image data/materials/reference-shirt.jpg --name "Shop reference shirt" --category top --style-tags "Clean fit" --scene-tags "通勤" --authorization-status internal --notes "reference only"
python -m outfit_scout.cli materials import-shop-internal --csv shop_hot_products.csv --shop-name "Example Shop" --style-tags "Clean fit" --scene-tags "通勤" --limit 20
python -m outfit_scout.cli materials promote --product-id demo-hair-clip --authorization-status own --notes "personal use"
```

## 5. 渲染前素材门禁

`render-board` 默认先执行素材质量门禁。

规则：

- 有 `ERROR` 时阻断渲染。
- 有 `WARN` 时提醒，但默认可继续。
- 默认排除 internal 素材。
- 使用 `--include-internal` 时输出显式提醒。
- 使用 `--skip-material-check` 可跳过门禁，仅用于快速本地实验。

常用命令：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --include-internal
python -m outfit_scout.cli render-board --style "Clean fit" --scene "通勤" --budget 300 --skip-material-check
```

## 6. 本地文件约定

不要擅自提交这些文件，除非明确清洗并得到确认：

- `data/trends.sqlite`
- `links.txt`
- `__pycache__/`
- `outputs/` 下按日期生成的运行产物

当前已知：

- `links.txt` 是用户本地手动链接输入文件，未跟踪，不要处理。
- 工作区如出现额外未跟踪图片，应先确认是否为用户手动测试素材。

## 7. 完整验证命令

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

预期输出包括：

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

## 8. 重要边界

继续保持：

- 不做 WebUI。
- 不自动发布。
- 不绕平台风控。
- 不直接抓淘宝/小红书页面。
- 不把小红书/淘宝页面图自动纳入发布素材。
- 淘宝/店铺图只通过用户手动整理的直链或 CSV 导入为 internal 参考素材。
- 个人使用场景下可以降低版权风险优先级，但工具仍保留 internal 与 publishable 的状态区分。

## 9. 下一步候选

当前后续开发入口见 `NEXT_STEPS.md`。

优先候选：

1. 多模板渲染系统：支持 `render-board --template ...`。
2. 模板参考图内化：从网上优秀模板图提取结构，重建为自己的本地模板。
3. 真实素材替换：继续用 `materials add-local-image --replace-product-id demo-...` 替换 demo 行。
4. 商品图呈现优化：优化不同品类的缩放、位置、占位和视觉层级。
5. 后续再考虑封装 Codex Skill，重点服务“每日选题”“去 AI 味文案”和“穿搭板 brief”。

后续渲染模板参考：

- `test1.jpg` 可作为 internal-only 版式参考：左侧真人整套效果图，右侧竖向商品清单拆解。
- 可借鉴信息结构：单品图、品牌/系列、品类名、参考价。
- 可借鉴视觉方向：白底、黑灰字、高信息密度、偏“照着买”的商品清单感。
- 适合沉淀为一个模板方向：`真人参考图区域 + 商品拆解区域`。
- 边界：该图片来自小红书，仅用于内部风格和构图参考，不进入默认 publishable 素材库，不作为发布素材。

后续多模板开发方向：

- 支持多个渲染模板，例如 `list-basic`、`split-reference`、`two-piece`、`full-outfit`。
- 支持 CLI 选择模板，例如 `render-board --template split-reference --categories top,bottom,shoes`。
- 网上找到的优秀模板图只作为 internal-only 版式参考，用于提取结构、信息层级、留白、配色和商品排列逻辑。
- 不直接复刻原图，不保留原图人物、商品图、水印、品牌视觉或原始素材；重建为项目自己的模板。
- 模板配置应与素材边界联动：默认只使用 publishable 素材，internal 参考只用于设计启发或显式实验。
