# Outfit Trend Scout

本地命令行工具，用于维护穿搭风格库和后续生成趋势选题。

当前只完成 Step 1：项目骨架、默认配置、本地目录和风格库加载验证。

## 验证

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli init
python -m outfit_scout.cli styles list
```

如果已安装为本地包，也可以运行：

```powershell
outfit-scout init
outfit-scout styles list
```
