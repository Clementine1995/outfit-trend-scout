from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct
import zlib


DEFAULT_CONFIG_DIR = Path("config")


@dataclass(frozen=True)
class InitResult:
    path: str
    status: str


def ensure_default_project_files(root: Path) -> list[InitResult]:
    results: list[InitResult] = []
    for relative_dir in [
        "config",
        "data",
        "data/materials",
        "outputs",
        "src/outfit_scout",
    ]:
        path = root / relative_dir
        existed = path.exists()
        path.mkdir(parents=True, exist_ok=True)
        results.append(InitResult(relative_dir, "exists" if existed else "created"))

    default_files = {
        "config/keywords.yaml": DEFAULT_KEYWORDS,
        "config/style_library.yaml": DEFAULT_STYLE_LIBRARY,
        "data/product_library.csv": DEFAULT_PRODUCT_LIBRARY,
        "data/inspirations.csv": DEFAULT_INSPIRATIONS,
    }
    for relative_file, content in default_files.items():
        path = root / relative_file
        if path.exists():
            results.append(InitResult(relative_file, "exists"))
            continue
        path.write_text(content, encoding="utf-8")
        results.append(InitResult(relative_file, "created"))

    for relative_file, color in DEFAULT_DEMO_MATERIALS.items():
        path = root / relative_file
        if path.exists():
            results.append(InitResult(relative_file, "exists"))
            continue
        _write_demo_png(path, color)
        results.append(InitResult(relative_file, "created"))

    return results


DEFAULT_KEYWORDS = """# Default search keywords for future trend collection.
keywords:
  - keyword: 小个子穿搭
    category: pain_point
  - keyword: 梨形身材穿搭
    category: pain_point
  - keyword: 微胖显瘦穿搭
    category: pain_point
  - keyword: 通勤穿搭
    category: scene
  - keyword: 约会穿搭
    category: scene
  - keyword: 夏季穿搭
    category: season
  - keyword: 御姐穿搭
    category: style
  - keyword: JK穿搭
    category: style
  - keyword: 洛丽塔日常化
    category: style
  - keyword: Clean fit穿搭
    category: style
"""


DEFAULT_PRODUCT_LIBRARY = """product_id,name,category,price,image_path,source,authorization_status,style_tags,scene_tags,colors,notes,crop_left_pct,crop_top_pct,crop_right_pct,crop_bottom_pct,padding_pct
demo-clean-shirt,白色宽松衬衫,top,89,data/materials/demo-clean-shirt.png,manual-demo,usable,Clean fit|通勤穿搭,通勤|上课,白色,Demo row; replace with authorized product image
demo-straight-pants,高腰直筒裤,bottom,99,data/materials/demo-straight-pants.png,manual-demo,usable,Clean fit|小个子显高,通勤|日常,黑色,Demo row; replace with authorized product image
demo-loafers,厚底乐福鞋,shoes,79,data/materials/demo-loafers.png,manual-demo,usable,小个子显高|极简通勤,通勤|约会,黑色,Demo row; replace with authorized product image
demo-tote-bag,简约托特包,bag,69,data/materials/demo-tote-bag.png,manual-demo,usable,Clean fit|知识分子风,通勤|上课,米白,Demo row; replace with authorized product image
demo-hair-clip,银色发夹,accessory,19,data/materials/demo-hair-clip.png,manual-demo,internal,Clean fit|基础配色,日常|约会,银色,Internal reference only
"""


DEFAULT_INSPIRATIONS = """inspiration_id,platform,source,title,style,scene,formula,categories,colors,priority,notes,boundary,created_at
"""


DEFAULT_DEMO_MATERIALS = {
    "data/materials/demo-clean-shirt.png": (238, 238, 230, 255),
    "data/materials/demo-straight-pants.png": (38, 42, 44, 255),
    "data/materials/demo-loafers.png": (31, 29, 27, 255),
    "data/materials/demo-tote-bag.png": (222, 214, 196, 255),
    "data/materials/demo-hair-clip.png": (184, 187, 185, 255),
}


def _write_demo_png(path: Path, color: tuple[int, int, int, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    width = 420
    height = 420
    pixels = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            alpha = 0 if _transparent_corner(x, y, width, height) else color[3]
            shade = _shade(x, y, width, height)
            row.extend(
                [
                    min(255, int(color[0] * shade)),
                    min(255, int(color[1] * shade)),
                    min(255, int(color[2] * shade)),
                    alpha,
                ]
            )
        pixels.append(bytes(row))
    raw = b"".join(pixels)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + _png_chunk(b"IDAT", zlib.compress(raw, level=9))
        + _png_chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)


def _transparent_corner(x: int, y: int, width: int, height: int) -> bool:
    margin = 56
    return x < margin or x > width - margin or y < margin or y > height - margin


def _shade(x: int, y: int, width: int, height: int) -> float:
    center_x = width / 2
    center_y = height / 2
    distance = ((x - center_x) ** 2 + (y - center_y) ** 2) ** 0.5
    return max(0.72, 1.08 - distance / 760)


DEFAULT_STYLE_LIBRARY = """# Initial outfit style library. Keep this file local and editable.
styles:
  - style_id: yujie
    name: 御姐
    aliases: ["御姐风", "大女人穿搭", "成熟通勤"]
    parent_category: 通勤
    core_items: ["西装外套", "包臀半裙", "尖头鞋", "衬衫"]
    colors: ["黑色", "白色", "灰色", "酒红"]
    scenes: ["通勤", "约会", "拍照"]
    body_fit: ["高个子", "梨形身材", "微胖"]
    risk_notes: ["避免过度性感化", "优先日常通勤表达"]
    content_angles: ["普通女生怎么穿御姐风不显用力", "御姐风通勤平替"]
    taobao_keywords: ["御姐风西装", "黑色包臀裙", "尖头单鞋"]
  - style_id: jk
    name: JK
    aliases: ["JK制服", "制服风", "学院制服"]
    parent_category: 小众圈层
    core_items: ["百褶裙", "衬衫", "领结", "针织开衫"]
    colors: ["藏青", "灰色", "白色", "酒红"]
    scenes: ["开学", "拍照", "日常入门"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["只做入门和日常化", "不冒充资深圈内人"]
    content_angles: ["JK入门第一套怎么选", "不显幼稚的JK日常化"]
    taobao_keywords: ["JK制服入门", "百褶裙", "制服衬衫"]
  - style_id: lolita
    name: 洛丽塔
    aliases: ["Lolita", "洛丽塔日常化", "lo裙"]
    parent_category: 小众圈层
    core_items: ["连衣裙", "衬衫", "玛丽珍鞋", "发饰"]
    colors: ["奶白", "粉色", "浅蓝", "黑色"]
    scenes: ["拍照", "约会", "日常入门"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["只做日常化和平价入门", "避免圈层术语误用"]
    content_angles: ["洛丽塔日常化怎么穿", "预算不高的入门lo裙"]
    taobao_keywords: ["洛丽塔日常", "lo裙入门", "玛丽珍鞋"]
  - style_id: old_money
    name: 老钱风
    aliases: ["Old Money", "静奢风", "低调贵气"]
    parent_category: 通勤
    core_items: ["针织衫", "西装裤", "乐福鞋", "羊毛外套"]
    colors: ["米白", "海军蓝", "驼色", "深棕"]
    scenes: ["通勤", "约会", "秋冬"]
    body_fit: ["高个子", "梨形身材", "微胖"]
    risk_notes: ["避免炫富表达", "强调平价质感"]
    content_angles: ["老钱风平替怎么选", "一眼显贵的颜色组合"]
    taobao_keywords: ["老钱风针织衫", "乐福鞋女", "西装裤女"]
  - style_id: casual
    name: 休闲
    aliases: ["休闲风", "日常穿搭", "松弛休闲"]
    parent_category: 日常
    core_items: ["T恤", "牛仔裤", "运动鞋", "帆布包"]
    colors: ["白色", "牛仔蓝", "灰色", "卡其"]
    scenes: ["周末", "上课", "出游"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免过于随意导致没重点"]
    content_angles: ["休闲风怎么穿得干净", "小个子休闲穿搭比例"]
    taobao_keywords: ["基础款T恤", "直筒牛仔裤", "帆布包"]
  - style_id: korean
    name: 韩系
    aliases: ["韩系穿搭", "韩女风", "韩系通勤"]
    parent_category: 日常
    core_items: ["短外套", "半裙", "衬衫", "小皮鞋"]
    colors: ["奶油白", "黑色", "浅灰", "燕麦色"]
    scenes: ["通勤", "约会", "上课"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["避免只靠滤镜氛围"]
    content_angles: ["韩系通勤怎么不显幼", "普通女生韩系一周穿搭"]
    taobao_keywords: ["韩系短外套", "A字半裙", "韩系小皮鞋"]
  - style_id: french
    name: 法式
    aliases: ["法式穿搭", "法式慵懒", "法式复古"]
    parent_category: 日常
    core_items: ["茶歇裙", "针织开衫", "牛仔裤", "芭蕾鞋"]
    colors: ["红色", "黑色", "米白", "牛仔蓝"]
    scenes: ["约会", "通勤", "周末"]
    body_fit: ["梨形身材", "小个子", "微胖"]
    risk_notes: ["控制露肤度", "避免过度性感化"]
    content_angles: ["法式穿搭怎么更日常", "梨形身材法式单品"]
    taobao_keywords: ["法式茶歇裙", "针织开衫女", "芭蕾鞋女"]
  - style_id: sweet_cool
    name: 甜酷
    aliases: ["甜酷风", "甜酷女孩", "酷甜穿搭"]
    parent_category: 甜美
    core_items: ["短上衣", "工装裤", "短裙", "厚底鞋"]
    colors: ["黑色", "粉色", "银色", "白色"]
    scenes: ["拍照", "音乐节", "周末"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["避免过度辣妹化", "控制露肤表达"]
    content_angles: ["甜酷风普通女生怎么穿", "甜酷但不夸张的单品"]
    taobao_keywords: ["甜酷短上衣", "工装裤女", "厚底鞋女"]
  - style_id: clean_fit
    name: Clean fit
    aliases: ["干净穿搭", "Clean girl", "极简干净"]
    parent_category: 通勤
    core_items: ["白衬衫", "直筒裤", "针织背心", "小白鞋"]
    colors: ["白色", "浅灰", "黑色", "牛仔蓝"]
    scenes: ["通勤", "上课", "出游"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免变成无特点基础款堆叠"]
    content_angles: ["300元搞定Clean fit", "夏日通勤Clean fit"]
    taobao_keywords: ["白衬衫女", "直筒裤女", "针织背心"]
  - style_id: american_vintage
    name: 美式复古
    aliases: ["美式", "复古美式", "学院美式"]
    parent_category: 复古
    core_items: ["卫衣", "棒球外套", "牛仔裤", "老爹鞋"]
    colors: ["酒红", "藏青", "灰色", "棕色"]
    scenes: ["上课", "周末", "出游"]
    body_fit: ["小个子", "微胖", "梨形身材"]
    risk_notes: ["避免宽松过度压身高"]
    content_angles: ["小个子美式复古比例", "美式复古不显壮公式"]
    taobao_keywords: ["美式复古卫衣", "棒球外套女", "直筒牛仔裤"]
  - style_id: new_chinese
    name: 新中式
    aliases: ["国风日常", "新中式穿搭", "中式通勤"]
    parent_category: 日常
    core_items: ["盘扣上衣", "马面裙", "直筒裤", "布鞋"]
    colors: ["黑色", "米白", "墨绿", "朱红"]
    scenes: ["通勤", "节日", "约会"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免影楼感", "优先日常化"]
    content_angles: ["新中式怎么穿不夸张", "通勤能穿的新中式"]
    taobao_keywords: ["新中式上衣", "马面裙日常", "盘扣衬衫"]
  - style_id: dopamine
    name: 多巴胺
    aliases: ["多巴胺穿搭", "彩色穿搭", "亮色穿搭"]
    parent_category: 甜美
    core_items: ["彩色T恤", "半裙", "帆布鞋", "发饰"]
    colors: ["粉色", "黄色", "绿色", "蓝色"]
    scenes: ["夏季", "出游", "拍照"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["控制颜色数量", "避免廉价感"]
    content_angles: ["多巴胺怎么穿不乱", "彩色穿搭三色法"]
    taobao_keywords: ["彩色T恤女", "多巴胺半裙", "彩色帆布鞋"]
  - style_id: balletcore
    name: 芭蕾风
    aliases: ["Balletcore", "芭蕾少女", "芭蕾穿搭"]
    parent_category: 甜美
    core_items: ["绑带针织", "纱裙", "芭蕾鞋", "堆堆袜"]
    colors: ["粉色", "奶白", "浅灰", "黑色"]
    scenes: ["约会", "拍照", "春夏"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["避免过甜", "注意日常可穿性"]
    content_angles: ["芭蕾风日常化怎么穿", "不装嫩的芭蕾风"]
    taobao_keywords: ["芭蕾风针织", "纱裙女", "芭蕾鞋"]
  - style_id: milkmaid
    name: 美拉德
    aliases: ["美拉德穿搭", "棕色系", "秋冬棕色"]
    parent_category: 复古
    core_items: ["棕色外套", "针织衫", "半裙", "短靴"]
    colors: ["棕色", "焦糖色", "米白", "咖色"]
    scenes: ["秋冬", "通勤", "约会"]
    body_fit: ["梨形身材", "微胖", "高个子"]
    risk_notes: ["避免全身发闷", "需要浅色提亮"]
    content_angles: ["美拉德怎么穿不显老", "秋冬棕色系平替"]
    taobao_keywords: ["棕色针织衫", "焦糖色半裙", "短靴女"]
  - style_id: mint_mambo
    name: 薄荷曼波
    aliases: ["薄荷绿穿搭", "薄荷曼波风", "清爽绿色"]
    parent_category: 甜美
    core_items: ["薄荷绿上衣", "白色半裙", "帆布鞋", "小包"]
    colors: ["薄荷绿", "白色", "浅灰", "银色"]
    scenes: ["夏季", "出游", "上课"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["避免荧光色", "肤色偏黄需降低饱和度"]
    content_angles: ["薄荷曼波普通女生怎么穿", "夏天清爽配色"]
    taobao_keywords: ["薄荷绿上衣", "白色半裙", "浅色帆布鞋"]
  - style_id: intellectual
    name: 知识分子风
    aliases: ["文艺通勤", "知识分子穿搭", "书卷气"]
    parent_category: 通勤
    core_items: ["衬衫", "西装裤", "针织开衫", "托特包"]
    colors: ["灰色", "白色", "棕色", "藏青"]
    scenes: ["通勤", "上课", "图书馆"]
    body_fit: ["梨形身材", "微胖", "小个子"]
    risk_notes: ["避免沉闷", "增加利落线条"]
    content_angles: ["知识分子风怎么不老气", "通勤书卷气穿搭"]
    taobao_keywords: ["灰色西装裤", "针织开衫女", "托特包"]
  - style_id: acubi
    name: Acubi
    aliases: ["韩系Acubi", "灰黑极简", "亚系街头"]
    parent_category: 小众圈层
    core_items: ["短上衣", "阔腿裤", "斜挎包", "运动鞋"]
    colors: ["黑色", "灰色", "白色", "军绿"]
    scenes: ["周末", "拍照", "街头"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["控制露肤度", "避免过度街头化"]
    content_angles: ["Acubi风普通女生入门", "灰黑穿搭不无聊"]
    taobao_keywords: ["Acubi上衣", "灰色阔腿裤", "斜挎包女"]
  - style_id: utility
    name: 工装风
    aliases: ["机能工装", "工装穿搭", "中性工装"]
    parent_category: 日常
    core_items: ["工装裤", "马甲", "短靴", "斜挎包"]
    colors: ["军绿", "卡其", "黑色", "灰色"]
    scenes: ["出游", "周末", "音乐节"]
    body_fit: ["梨形身材", "微胖", "高个子"]
    risk_notes: ["避免口袋堆叠显臃肿"]
    content_angles: ["工装风怎么穿显瘦", "梨形身材工装裤选择"]
    taobao_keywords: ["工装裤女", "工装马甲", "短靴女"]
  - style_id: y2k
    name: Y2K
    aliases: ["千禧风", "Y2K穿搭", "复古辣妹"]
    parent_category: 小众圈层
    core_items: ["短上衣", "低腰裤", "金属配饰", "厚底鞋"]
    colors: ["银色", "黑色", "粉色", "牛仔蓝"]
    scenes: ["拍照", "音乐节", "周末"]
    body_fit: ["小个子", "高个子"]
    risk_notes: ["后置方向", "控制露肤和辣妹表达"]
    content_angles: ["Y2K日常化怎么穿", "不夸张的千禧元素"]
    taobao_keywords: ["Y2K上衣", "金属腰链", "厚底鞋女"]
  - style_id: light_mature
    name: 轻熟风
    aliases: ["轻熟通勤", "温柔成熟", "轻熟穿搭"]
    parent_category: 通勤
    core_items: ["针织衫", "半裙", "西装裤", "单肩包"]
    colors: ["米白", "浅灰", "黑色", "豆沙色"]
    scenes: ["通勤", "约会", "聚会"]
    body_fit: ["梨形身材", "微胖", "小个子"]
    risk_notes: ["避免过度成熟显老"]
    content_angles: ["轻熟风怎么穿不老气", "上班约会都能穿的一套"]
    taobao_keywords: ["轻熟针织衫", "通勤半裙", "单肩包女"]
  - style_id: mori
    name: 森系
    aliases: ["森女风", "自然系", "日系森系"]
    parent_category: 日常
    core_items: ["棉麻衬衫", "长裙", "帆布鞋", "草编包"]
    colors: ["米白", "浅绿", "卡其", "浅棕"]
    scenes: ["出游", "春夏", "周末"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免过宽松显拖沓"]
    content_angles: ["森系怎么穿不显矮", "棉麻穿搭不土的关键"]
    taobao_keywords: ["棉麻衬衫女", "森系长裙", "草编包"]
  - style_id: preppy
    name: 学院风
    aliases: ["学院穿搭", "Preppy", "英伦学院"]
    parent_category: 日常
    core_items: ["衬衫", "针织背心", "百褶裙", "乐福鞋"]
    colors: ["藏青", "酒红", "米白", "灰色"]
    scenes: ["开学", "上课", "通勤"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["避免校服感太强"]
    content_angles: ["学院风怎么不显幼", "开学第一套穿搭"]
    taobao_keywords: ["针织背心女", "百褶裙", "乐福鞋女"]
  - style_id: japanese
    name: 日系
    aliases: ["日系穿搭", "日杂风", "简约日系"]
    parent_category: 日常
    core_items: ["宽松衬衫", "直筒裤", "帆布鞋", "托特包"]
    colors: ["白色", "卡其", "藏青", "浅灰"]
    scenes: ["上课", "通勤", "周末"]
    body_fit: ["小个子", "微胖", "梨形身材"]
    risk_notes: ["避免宽松无比例"]
    content_angles: ["日系穿搭显瘦关键", "小个子日杂风比例"]
    taobao_keywords: ["日系衬衫女", "直筒裤女", "托特包"]
  - style_id: hong_kong
    name: 港风
    aliases: ["复古港风", "港式穿搭", "港风通勤"]
    parent_category: 复古
    core_items: ["牛仔裤", "衬衫", "皮带", "红唇配饰"]
    colors: ["牛仔蓝", "红色", "黑色", "白色"]
    scenes: ["拍照", "约会", "通勤"]
    body_fit: ["高个子", "梨形身材", "微胖"]
    risk_notes: ["避免过度依赖妆发"]
    content_angles: ["港风怎么穿更日常", "普通女生港风单品"]
    taobao_keywords: ["港风衬衫", "高腰牛仔裤", "复古皮带"]
  - style_id: french_vintage
    name: 法式复古
    aliases: ["复古法式", "法式红白蓝", "法式胶片感"]
    parent_category: 复古
    core_items: ["碎花裙", "针织衫", "贝雷帽", "玛丽珍鞋"]
    colors: ["红色", "奶白", "黑色", "牛仔蓝"]
    scenes: ["约会", "拍照", "春夏"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["避免堆太多复古元素"]
    content_angles: ["法式复古不显老公式", "碎花裙怎么选不土"]
    taobao_keywords: ["法式碎花裙", "贝雷帽女", "玛丽珍鞋"]
  - style_id: minimal_commute
    name: 极简通勤
    aliases: ["极简风", "通勤极简", "上班穿搭"]
    parent_category: 通勤
    core_items: ["西装裤", "衬衫", "针织衫", "乐福鞋"]
    colors: ["黑色", "白色", "灰色", "海军蓝"]
    scenes: ["通勤", "面试", "会议"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免像工服", "用剪裁和配饰区分"]
    content_angles: ["极简通勤一周穿搭", "预算300上班穿搭"]
    taobao_keywords: ["通勤西装裤", "白衬衫女", "乐福鞋女"]
  - style_id: relaxed
    name: 松弛感穿搭
    aliases: ["松弛感", "慵懒日常", "不费力穿搭"]
    parent_category: 日常
    core_items: ["宽松衬衫", "阔腿裤", "拖鞋", "软包"]
    colors: ["米白", "浅灰", "卡其", "淡蓝"]
    scenes: ["周末", "出游", "居家外出"]
    body_fit: ["高个子", "梨形身材", "微胖"]
    risk_notes: ["避免邋遢感", "保留腰线或利落鞋包"]
    content_angles: ["松弛感不是越宽越好", "普通女生松弛感比例"]
    taobao_keywords: ["宽松衬衫女", "阔腿裤女", "软包女"]
  - style_id: quiet_luxury
    name: 静奢风
    aliases: ["低调奢华", "Quiet Luxury", "高级通勤"]
    parent_category: 通勤
    core_items: ["羊毛衫", "长裤", "大衣", "皮质包"]
    colors: ["驼色", "奶白", "黑色", "灰色"]
    scenes: ["通勤", "会议", "秋冬"]
    body_fit: ["高个子", "梨形身材", "微胖"]
    risk_notes: ["避免贵价炫耀", "强调质感平替"]
    content_angles: ["静奢风平价怎么买", "显贵但不夸张的通勤"]
    taobao_keywords: ["羊毛针织衫", "质感大衣女", "皮质托特包"]
  - style_id: small_girl
    name: 小个子显高
    aliases: ["小个子穿搭", "显高穿搭", "小个子比例"]
    parent_category: 痛点
    core_items: ["短上衣", "高腰裤", "短裙", "厚底鞋"]
    colors: ["白色", "黑色", "浅蓝", "灰色"]
    scenes: ["通勤", "上课", "约会"]
    body_fit: ["小个子"]
    risk_notes: ["避免只靠高跟鞋", "强调比例方法"]
    content_angles: ["小个子显高三件套", "小个子别乱买长外套"]
    taobao_keywords: ["短上衣女", "高腰直筒裤", "厚底乐福鞋"]
  - style_id: pear_shape
    name: 梨形身材显瘦
    aliases: ["梨形身材穿搭", "胯宽显瘦", "下半身显瘦"]
    parent_category: 痛点
    core_items: ["A字裙", "直筒裤", "短外套", "深色下装"]
    colors: ["黑色", "深蓝", "米白", "灰色"]
    scenes: ["通勤", "约会", "日常"]
    body_fit: ["梨形身材"]
    risk_notes: ["避免制造身材焦虑", "只讲单品选择"]
    content_angles: ["梨形身材别乱买半裙", "胯宽显瘦三类下装"]
    taobao_keywords: ["A字半裙", "梨形直筒裤", "短外套女"]
  - style_id: midsize_slim
    name: 微胖显瘦
    aliases: ["微胖穿搭", "显瘦穿搭", "肉肉女生穿搭"]
    parent_category: 痛点
    core_items: ["V领上衣", "直筒裤", "长开衫", "硬挺外套"]
    colors: ["黑色", "深灰", "白色", "藏青"]
    scenes: ["通勤", "约会", "夏季"]
    body_fit: ["微胖"]
    risk_notes: ["避免身材羞辱", "强调舒适和线条"]
    content_angles: ["微胖夏天显瘦公式", "别只穿黑色显瘦"]
    taobao_keywords: ["V领上衣女", "直筒裤显瘦", "硬挺外套女"]
  - style_id: commute
    name: 通勤穿搭
    aliases: ["上班穿搭", "办公室穿搭", "职场穿搭"]
    parent_category: 场景
    core_items: ["衬衫", "西装裤", "半裙", "乐福鞋"]
    colors: ["白色", "黑色", "灰色", "浅蓝"]
    scenes: ["通勤", "会议", "面试"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免过度正式", "保留日常可穿性"]
    content_angles: ["普通女生通勤照着买", "一周上班穿搭不重样"]
    taobao_keywords: ["通勤衬衫女", "西装裤女", "通勤半裙"]
  - style_id: date_outfit
    name: 约会穿搭
    aliases: ["约会风", "见面穿搭", "温柔约会"]
    parent_category: 场景
    core_items: ["针织衫", "半裙", "连衣裙", "小皮鞋"]
    colors: ["奶白", "粉色", "浅蓝", "黑色"]
    scenes: ["约会", "聚餐", "周末"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免太用力或过度露肤"]
    content_angles: ["约会穿搭别太用力", "自然好看的见面穿搭"]
    taobao_keywords: ["约会连衣裙", "针织衫女", "小皮鞋女"]
  - style_id: summer_light
    name: 夏日清爽
    aliases: ["夏季穿搭", "清爽穿搭", "夏日通勤"]
    parent_category: 季节
    core_items: ["短袖衬衫", "半裙", "凉鞋", "草编包"]
    colors: ["白色", "浅蓝", "薄荷绿", "米色"]
    scenes: ["夏季", "通勤", "出游"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["注意透肤和露肤边界"]
    content_angles: ["夏天清爽但不随便", "微胖夏季显瘦穿搭"]
    taobao_keywords: ["短袖衬衫女", "夏季半裙", "凉鞋女"]
  - style_id: autumn_layer
    name: 秋季叠穿
    aliases: ["秋季穿搭", "叠穿公式", "早秋穿搭"]
    parent_category: 季节
    core_items: ["衬衫", "针织背心", "风衣", "长裤"]
    colors: ["卡其", "棕色", "白色", "灰色"]
    scenes: ["秋季", "通勤", "上课"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免层次过多显臃肿"]
    content_angles: ["早秋叠穿不显厚", "秋季通勤三层公式"]
    taobao_keywords: ["针织背心女", "风衣女", "秋季衬衫"]
  - style_id: winter_warm
    name: 冬季保暖
    aliases: ["冬季穿搭", "保暖穿搭", "羽绒服穿搭"]
    parent_category: 季节
    core_items: ["羽绒服", "毛衣", "直筒裤", "雪地靴"]
    colors: ["黑色", "米白", "灰色", "棕色"]
    scenes: ["冬季", "通勤", "出游"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免显臃肿", "强调内搭线条"]
    content_angles: ["羽绒服怎么穿不肿", "冬季保暖也显瘦"]
    taobao_keywords: ["短款羽绒服女", "毛衣女", "直筒裤女"]
  - style_id: back_to_school
    name: 开学穿搭
    aliases: ["开学季", "学生穿搭", "上课穿搭"]
    parent_category: 场景
    core_items: ["卫衣", "牛仔裤", "帆布鞋", "双肩包"]
    colors: ["灰色", "藏青", "白色", "牛仔蓝"]
    scenes: ["开学", "上课", "日常"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免太成熟或太幼"]
    content_angles: ["开学第一套怎么穿", "学生党预算穿搭"]
    taobao_keywords: ["学生卫衣", "直筒牛仔裤", "双肩包女"]
  - style_id: budget_200
    name: 200元预算
    aliases: ["平价穿搭", "200元一套", "学生党预算"]
    parent_category: 预算
    core_items: ["基础T恤", "半裙", "帆布鞋", "帆布包"]
    colors: ["白色", "黑色", "牛仔蓝", "灰色"]
    scenes: ["上课", "周末", "日常"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免虚假低价", "标明预算是估算"]
    content_angles: ["200元预算照着买", "学生党平价不廉价"]
    taobao_keywords: ["平价T恤女", "平价半裙", "帆布鞋女"]
  - style_id: budget_300
    name: 300元预算
    aliases: ["300元一套", "预算穿搭", "淘宝平替"]
    parent_category: 预算
    core_items: ["衬衫", "长裤", "鞋", "包"]
    colors: ["白色", "黑色", "灰色", "浅蓝"]
    scenes: ["通勤", "约会", "上课"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免绝对价格承诺", "以搜索词辅助人工筛选"]
    content_angles: ["300元搞定一套通勤", "淘宝能买到的平替"]
    taobao_keywords: ["300元穿搭", "平价衬衫女", "平价通勤鞋"]
  - style_id: white_skirt
    name: 白裙穿搭
    aliases: ["白色半裙", "小白裙", "白裙搭配"]
    parent_category: 单品
    core_items: ["白裙", "针织衫", "凉鞋", "小包"]
    colors: ["白色", "浅蓝", "米色", "黑色"]
    scenes: ["约会", "夏季", "拍照"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["注意透肤和内衬"]
    content_angles: ["白裙怎么穿不廉价", "梨形身材白裙选择"]
    taobao_keywords: ["白色半裙", "小白裙", "白裙内衬"]
  - style_id: blazer_outfit
    name: 西装外套穿搭
    aliases: ["西装穿搭", "小西装", "西装通勤"]
    parent_category: 单品
    core_items: ["西装外套", "T恤", "西装裤", "乐福鞋"]
    colors: ["黑色", "灰色", "米白", "卡其"]
    scenes: ["通勤", "会议", "周末"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免过大垫肩压个子"]
    content_angles: ["西装外套怎么不显壮", "小个子西装长度"]
    taobao_keywords: ["西装外套女", "小个子西装", "乐福鞋女"]
  - style_id: denim
    name: 牛仔穿搭
    aliases: ["牛仔裤穿搭", "牛仔风", "丹宁穿搭"]
    parent_category: 单品
    core_items: ["牛仔裤", "牛仔衬衫", "T恤", "运动鞋"]
    colors: ["牛仔蓝", "白色", "黑色", "灰色"]
    scenes: ["日常", "上课", "周末"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["注意版型比风格更重要"]
    content_angles: ["牛仔裤怎么选显腿直", "一条牛仔裤三种风格"]
    taobao_keywords: ["直筒牛仔裤女", "牛仔衬衫女", "高腰牛仔裤"]
  - style_id: shirt_outfit
    name: 衬衫穿搭
    aliases: ["白衬衫", "衬衫搭配", "通勤衬衫"]
    parent_category: 单品
    core_items: ["衬衫", "半裙", "长裤", "腰带"]
    colors: ["白色", "浅蓝", "条纹", "米色"]
    scenes: ["通勤", "上课", "约会"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免职业装刻板感"]
    content_angles: ["白衬衫怎么穿不无聊", "衬衫显瘦塞衣角方法"]
    taobao_keywords: ["白衬衫女", "蓝色衬衫女", "条纹衬衫"]
  - style_id: skirt_commute
    name: 半裙通勤
    aliases: ["半裙穿搭", "通勤半裙", "显瘦半裙"]
    parent_category: 单品
    core_items: ["A字裙", "伞裙", "针织衫", "单鞋"]
    colors: ["黑色", "灰色", "米白", "藏青"]
    scenes: ["通勤", "约会", "秋季"]
    body_fit: ["梨形身材", "小个子", "微胖"]
    risk_notes: ["避免长度卡小腿最粗处"]
    content_angles: ["梨形身材半裙别乱买", "通勤半裙长度怎么选"]
    taobao_keywords: ["A字半裙", "通勤半裙", "显瘦半裙"]
  - style_id: pants_commute
    name: 长裤通勤
    aliases: ["西装裤穿搭", "直筒裤穿搭", "通勤裤装"]
    parent_category: 单品
    core_items: ["西装裤", "直筒裤", "衬衫", "乐福鞋"]
    colors: ["黑色", "灰色", "卡其", "白色"]
    scenes: ["通勤", "面试", "日常"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免裤长堆脚面"]
    content_angles: ["通勤裤怎么选显腿直", "小个子西装裤长度"]
    taobao_keywords: ["西装裤女", "直筒裤女", "高腰长裤"]
  - style_id: sneaker_mix
    name: 运动鞋混搭
    aliases: ["运动鞋穿搭", "休闲混搭", "通勤运动鞋"]
    parent_category: 单品
    core_items: ["运动鞋", "半裙", "西装裤", "卫衣"]
    colors: ["白色", "灰色", "黑色", "银色"]
    scenes: ["通勤", "上课", "出游"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免鞋型过笨重"]
    content_angles: ["运动鞋怎么搭半裙", "通勤穿运动鞋不随便"]
    taobao_keywords: ["白色运动鞋女", "德训鞋女", "通勤运动鞋"]
  - style_id: mary_jane
    name: 玛丽珍鞋穿搭
    aliases: ["玛丽珍", "复古小皮鞋", "甜美鞋"]
    parent_category: 单品
    core_items: ["玛丽珍鞋", "短袜", "半裙", "连衣裙"]
    colors: ["黑色", "酒红", "棕色", "奶白"]
    scenes: ["约会", "通勤", "拍照"]
    body_fit: ["小个子", "梨形身材"]
    risk_notes: ["避免过甜显幼"]
    content_angles: ["玛丽珍鞋怎么穿不幼稚", "小个子鞋袜比例"]
    taobao_keywords: ["玛丽珍鞋女", "复古小皮鞋", "短袜女"]
  - style_id: color_match_basic
    name: 基础配色
    aliases: ["配色公式", "三色穿搭", "显贵配色"]
    parent_category: 方法
    core_items: ["上衣", "下装", "鞋包", "配饰"]
    colors: ["黑白灰", "蓝白", "棕白", "红蓝"]
    scenes: ["通勤", "日常", "约会"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免抽象空讲", "必须落到单品"]
    content_angles: ["普通女生三色配色法", "一眼显贵的颜色组合"]
    taobao_keywords: ["基础款上衣", "同色系穿搭", "通勤配色"]
  - style_id: one_eye_expensive
    name: 一眼显贵
    aliases: ["显贵穿搭", "质感穿搭", "不廉价穿搭"]
    parent_category: 方法
    core_items: ["硬挺外套", "利落长裤", "皮质包", "简约鞋"]
    colors: ["黑色", "米白", "灰色", "驼色"]
    scenes: ["通勤", "约会", "聚会"]
    body_fit: ["小个子", "梨形身材", "微胖"]
    risk_notes: ["避免制造消费焦虑", "强调版型和配色"]
    content_angles: ["一眼显贵vs一眼廉价", "差在这4个单品"]
    taobao_keywords: ["质感外套女", "通勤皮包", "简约单鞋"]
  - style_id: sexy_pencil_skirt
    name: 性感包臀
    aliases: ["包臀裙穿搭", "轻熟包臀", "包臀通勤"]
    parent_category: 后置风险
    core_items: ["包臀裙", "针织衫", "西装外套", "尖头鞋"]
    colors: ["黑色", "灰色", "酒红", "米白"]
    scenes: ["通勤", "约会", "聚会"]
    body_fit: ["梨形身材", "高个子", "微胖"]
    risk_notes: ["后置方向", "控制露肤度", "优先轻熟通勤表达"]
    content_angles: ["包臀裙怎么穿更日常", "轻熟包臀不显用力"]
    taobao_keywords: ["包臀裙女", "通勤包臀裙", "西装包臀裙"]
"""
