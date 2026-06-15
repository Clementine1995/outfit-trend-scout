# Outfit Trend Scout

本地命令行工具，用于维护穿搭风格库和后续生成趋势选题。

当前只完成 Step 1：项目骨架、默认配置、本地目录和风格库加载验证。

## 验证

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli init
python -m outfit_scout.cli styles list
```

Step 2 离线验证：

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_step2.py
```

Step 3 离线验证：

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_step3.py
```

Step 2 真实非登录采集验证：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli collect --platform xhs --keyword "小个子穿搭" --limit 20
python -m outfit_scout.cli show trends --keyword "小个子穿搭"
```

Step 3 本地分析验证：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli analyze --days 7
python -m outfit_scout.cli styles stats --days 7
```

如果小红书非登录页没有暴露必要字段，命令会输出明确原因，并且不会保存伪造数据。

如果非登录搜索提示需要登录，可以先用人工复制笔记链接的方式补录：

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli collect --platform xhs --keyword "小个子穿搭" --manual-url "https://www.xiaohongshu.com/explore/xxxx" --title "手动筛选的小个子穿搭"
python -m outfit_scout.cli show trends --keyword "小个子穿搭"
```

也可以批量补录，每行一个链接：

```powershell
python -m outfit_scout.cli collect --platform xhs --keyword "小个子穿搭" --url-file links.txt
```

如果已安装为本地包，也可以运行：

```powershell
outfit-scout init
outfit-scout styles list
```
