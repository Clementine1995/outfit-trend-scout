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

### Current Commands

```powershell
$env:PYTHONPATH = "src"
python -m outfit_scout.cli styles list
python -m outfit_scout.cli collect --platform xhs --keyword "小个子穿搭" --url-file links.txt
python -m outfit_scout.cli show trends --keyword "小个子穿搭"
python -m outfit_scout.cli analyze --days 7
python -m outfit_scout.cli styles stats --days 7
```

### Verification

```powershell
$env:PYTHONPATH = "src"
python scripts\verify_step2.py
python scripts\verify_step3.py
```

Expected outputs:

```text
Step 2 offline verification passed: parser, sqlite save, dedupe, query
Step 3 offline verification passed: scoring, style matching, style stats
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

Step 4: generate 5-10 candidate topics from analyzed local trends.

Suggested scope:

- Add `generate --count 10`.
- Use analyzed trends and matched styles.
- Output `outputs/YYYY-MM-DD/daily-report.md`.
- Each topic should include title, style, target audience, scene, budget hint, reason, and Taobao search keywords.
- Keep generation rule-based first; no OpenAI API yet.
