from __future__ import annotations

import tempfile
from pathlib import Path

from outfit_scout.collectors.xhs_collector import collect_xhs_manual_urls, parse_xhs_search_html
from outfit_scout.storage import list_trends, save_trends


SAMPLE_HTML = """
<html>
  <body>
    <script id="__NEXT_DATA__" type="application/json">
      {
        "props": {
          "pageProps": {
            "notes": [
              {
                "noteId": "sample001",
                "displayTitle": "小个子通勤穿搭 #显高",
                "user": {"nickname": "demo-author"},
                "interactInfo": {
                  "likedCount": "120",
                  "collectedCount": "45",
                  "commentCount": "8"
                },
                "cover": {"url": "https://example.com/cover.jpg"},
                "imageList": [{"url": "https://example.com/1.jpg"}]
              }
            ]
          }
        }
      }
    </script>
  </body>
</html>
"""


def main() -> int:
    records = parse_xhs_search_html(SAMPLE_HTML, keyword="小个子穿搭", limit=20)
    assert len(records) == 1
    assert records[0].title == "小个子通勤穿搭 #显高"
    assert records[0].likes == 120
    assert records[0].favorites == 45
    assert records[0].comments == 8
    assert records[0].tags == ["显高"]

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "trends.sqlite"
        inserted, updated = save_trends(db_path, records)
        assert (inserted, updated) == (1, 0)
        inserted, updated = save_trends(db_path, records)
        assert (inserted, updated) == (0, 1)
        stored = list_trends(db_path, keyword="小个子穿搭")
        assert len(stored) == 1
        assert stored[0].note_id == "sample001"

        manual = collect_xhs_manual_urls(
            ["https://www.xiaohongshu.com/explore/manual001"],
            keyword="小个子穿搭",
            title="人工补录的小个子穿搭",
        ).records
        inserted, updated = save_trends(db_path, manual)
        assert (inserted, updated) == (1, 0)
        inserted, updated = save_trends(db_path, manual)
        assert (inserted, updated) == (0, 1)
        stored = list_trends(db_path, keyword="小个子穿搭", limit=10)
        assert len(stored) == 2
        assert any(record.note_id == "manual001" for record in stored)

    print("Step 2 offline verification passed: parser, sqlite save, dedupe, query")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
