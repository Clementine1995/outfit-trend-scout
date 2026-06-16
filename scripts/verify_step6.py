from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from outfit_scout.analyzers.trend_analyzer import analyze_trends
from outfit_scout.generators.topic_generator import generate_topics, write_board_briefs, write_daily_report
from outfit_scout.models import TrendRecord
from outfit_scout.storage import list_recent_trends, save_trends
from outfit_scout.styles import load_style_library


def main() -> int:
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records = [
        TrendRecord(
            platform="xhs",
            keyword="Clean fit穿搭",
            note_id="step6-001",
            url="https://www.xiaohongshu.com/explore/step6-001",
            title="300元搞定夏日通勤 Clean fit",
            likes=240,
            favorites=160,
            comments=18,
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
        brief = topics[0].board_brief
        assert brief.canvas_ratio
        assert brief.visual_style
        assert brief.cover_text
        assert brief.item_slots
        assert brief.layout_notes
        assert brief.bottom_keywords
        assert "小红书" in " ".join(brief.layout_notes)

        report_path = write_daily_report(topics, temp_path / "outputs")
        report_content = report_path.read_text(encoding="utf-8")
        assert "Board brief" in report_content

        brief_path = write_board_briefs(topics, temp_path / "outputs")
        brief_content = brief_path.read_text(encoding="utf-8")
        assert "Canvas ratio" in brief_content
        assert "Item slots" in brief_content
        assert "Layout notes" in brief_content
        assert "Use authorized product images only" in brief_content

    print("Step 6 offline verification passed: board brief generation, markdown export")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
