from __future__ import annotations

import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import validate_product_library


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)

        report = validate_product_library(root / "data/product_library.csv", project_root=root)
        assert report.total_rows >= 5
        assert report.publishable_rows >= 4
        assert report.error_count == 0
        assert report.warn_count >= 1
        assert any(issue.level == "WARN" and issue.product_id == "demo-hair-clip" for issue in report.issues)

        bad_library = root / "data/bad_product_library.csv"
        bad_library.write_text(
            "\n".join(
                [
                    "product_id,name,category,price,image_path,source,authorization_status,style_tags,scene_tags,colors,notes,crop_left_pct,crop_top_pct,crop_right_pct,crop_bottom_pct,padding_pct",
                    "bad-one,Bad row,hat,abc,data/materials/missing.png,manual-demo,unknown,,通勤,black,broken row",
                    "bad-two,Bad auth,top,29,data/materials/demo-clean-shirt.png,manual-demo,stolen,Clean fit,,white,broken auth",
                    "bad-crop,Bad crop,top,29,data/materials/demo-clean-shirt.png,manual-demo,usable,Clean fit,scene,white,broken crop,90,10,10,10,45",
                ]
            ),
            encoding="utf-8",
        )
        bad_report = validate_product_library(bad_library, project_root=root)
        assert bad_report.error_count >= 5
        assert any(issue.field == "category" for issue in bad_report.issues)
        assert any(issue.field == "price" for issue in bad_report.issues)
        assert any(issue.field == "image_path" for issue in bad_report.issues)
        assert any(issue.field == "authorization_status" for issue in bad_report.issues)
        assert any(issue.field == "style_tags" for issue in bad_report.issues)
        assert any(issue.field == "scene_tags" for issue in bad_report.issues)
        assert any(issue.field == "crop_left_pct" for issue in bad_report.issues)
        assert any(issue.field == "padding_pct" for issue in bad_report.issues)

    print("Materials check verification passed: readiness warnings and validation errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
