from __future__ import annotations

import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import add_internal_image_material, load_product_library, match_products, promote_material, validate_product_library


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        demo_image = root / "data/materials/demo-clean-shirt.png"
        demo_bytes = demo_image.read_bytes()

        internal = add_internal_image_material(
            root / "data/product_library.csv",
            image_url="https://img.example.test/personal-shirt.png",
            name="Personal shirt",
            category="top",
            style_tags=["Clean fit"],
            scene_tags=["通勤"],
            price=88,
            product_id="personal-shirt",
            material_dir=root / "data/materials/internal",
            project_root=root,
            fetcher=lambda _url, _timeout: (demo_bytes, "image/png"),
        )
        assert internal.product.authorization_status == "internal"

        promoted = promote_material(
            root / "data/product_library.csv",
            product_id="personal-shirt",
            authorization_status="own",
            image_path="data/materials/demo-clean-shirt.png",
            source="personal use",
            notes="personal local use",
            project_root=root,
        )
        assert promoted.authorization_status == "own"
        assert promoted.publishable
        assert promoted.image_path == "data/materials/demo-clean-shirt.png"
        assert promoted.source == "personal use"
        assert "personal local use" in promoted.notes

        products = load_product_library(root / "data/product_library.csv")
        updated = next(product for product in products if product.product_id == "personal-shirt")
        assert updated.authorization_status == "own"

        matches = match_products(products, style="Clean fit", scene="通勤", include_internal=False)
        assert any(match.product.product_id == "personal-shirt" for match in matches["top"])

        report = validate_product_library(root / "data/product_library.csv", project_root=root)
        assert report.error_count == 0
        assert not any(issue.product_id == "personal-shirt" and issue.level == "WARN" for issue in report.issues)

    print("Materials promote verification passed: internal reference promoted into default matching")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
