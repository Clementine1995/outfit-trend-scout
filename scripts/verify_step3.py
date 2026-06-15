from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from outfit_scout.analyzers.trend_analyzer import analyze_trends, build_style_stats
from outfit_scout.models import TrendRecord
from outfit_scout.storage import list_recent_trends, save_trends
from outfit_scout.styles import load_style_library


def main() -> int:
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records = [
        TrendRecord(
            platform="xhs",
            keyword="小个子穿搭",
            note_id="step3-001",
            url="https://www.xiaohongshu.com/explore/step3-001",
            title="小个子通勤穿搭，重点是显高比例",
            likes=200,
            favorites=120,
            comments=18,
            created_at=created_at,
        ),
        TrendRecord(
            platform="xhs",
            keyword="Clean fit穿搭",
            note_id="step3-002",
            url="https://www.xiaohongshu.com/explore/step3-002",
            title="300元搞定夏日通勤 Clean fit",
            created_at=created_at,
            unavailable_reason="manual link fallback; non-login keyword search did not expose metadata",
        ),
    ]

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "trends.sqlite"
        save_trends(db_path, records)
        recent = list_recent_trends(db_path, days=7)

    library = load_style_library(Path("config/style_library.yaml"))
    analyzed = analyze_trends(recent, library)
    assert len(analyzed) == 2
    assert analyzed[0].score >= analyzed[1].score
    assert any("small_girl" in item.matched_styles for item in analyzed)
    assert any("clean_fit" in item.matched_styles for item in analyzed)
    assert any(item.missing_metrics for item in analyzed)

    stats = build_style_stats(analyzed, library)
    assert stats
    assert any(stat.style_id == "small_girl" for stat in stats)
    assert any(stat.style_id == "clean_fit" for stat in stats)

    print("Step 3 offline verification passed: scoring, style matching, style stats")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
