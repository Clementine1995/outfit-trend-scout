from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from outfit_scout.analyzers.trend_analyzer import analyze_trends
from outfit_scout.generators.topic_generator import generate_topics, write_daily_report
from outfit_scout.models import TrendRecord
from outfit_scout.storage import list_recent_trends, save_trends
from outfit_scout.styles import load_style_library


def main() -> int:
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records = [
        TrendRecord(
            platform="xhs",
            keyword="小个子穿搭",
            note_id="step4-001",
            url="https://www.xiaohongshu.com/explore/step4-001",
            title="小个子通勤穿搭，重点是显高比例",
            likes=300,
            favorites=180,
            comments=22,
            created_at=created_at,
        ),
        TrendRecord(
            platform="xhs",
            keyword="Clean fit穿搭",
            note_id="step4-002",
            url="https://www.xiaohongshu.com/explore/step4-002",
            title="300元搞定夏日通勤 Clean fit",
            likes=100,
            favorites=90,
            comments=12,
            created_at=created_at,
        ),
    ]

    library = load_style_library(Path("config/style_library.yaml"))
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        db_path = temp_path / "trends.sqlite"
        save_trends(db_path, records)
        analyzed = analyze_trends(list_recent_trends(db_path, days=7), library)
        topics = generate_topics(analyzed, library, count=10)
        assert len(topics) == 2
        assert topics[0].title
        assert len(topics[0].title_variants) >= 3
        assert topics[0].hashtags
        assert len(topics[0].copy_variants) >= 2
        assert topics[0].style
        assert topics[0].target_audience
        assert topics[0].scene
        assert topics[0].budget_hint
        assert topics[0].reason
        assert topics[0].taobao_keywords

        report_path = write_daily_report(topics, temp_path / "outputs")
        content = report_path.read_text(encoding="utf-8")
        assert "Candidate Topics" in content
        assert "Title options" in content
        assert "Copy options" in content
        assert "Hashtags" in content
        assert "Taobao search keywords" in content
        assert "Source trend" in content

    print("Step 4 offline verification passed: topic generation, markdown daily report")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
