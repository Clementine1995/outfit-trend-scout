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
            note_id="step5-001",
            url="https://www.xiaohongshu.com/explore/step5-001",
            title="小个子通勤穿搭，重点是显高比例",
            likes=300,
            favorites=180,
            comments=22,
            created_at=created_at,
        )
    ]

    library = load_style_library(Path("config/style_library.yaml"))
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        db_path = temp_path / "trends.sqlite"
        save_trends(db_path, records)
        analyzed = analyze_trends(list_recent_trends(db_path, days=7), library)
        topics = generate_topics(analyzed, library, count=10)

        assert topics
        topic = topics[0]
        assert len(topic.title_variants) >= 3
        assert len(topic.copy_variants) >= 2
        assert all("姐妹们" not in copy for copy in topic.copy_variants)
        assert all("高级感拉满" not in copy for copy in topic.copy_variants)
        assert any(topic.style in title for title in topic.title_variants)
        assert topic.hashtags

        report_path = write_daily_report(topics, temp_path / "outputs")
        content = report_path.read_text(encoding="utf-8")
        assert "Title options" in content
        assert "Copy options" in content
        assert "Hashtags" in content

    print("Step 5 draft-copy verification passed: title variants, hashtags, short copy")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
