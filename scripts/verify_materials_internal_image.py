from __future__ import annotations

import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import add_internal_image_material, load_product_library, match_products, validate_product_library


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        demo_bytes = (root / "data/materials/demo-clean-shirt.png").read_bytes()

        material = add_internal_image_material(
            root / "data/product_library.csv",
            image_url="https://img.example.test/taobao-reference.png",
            name="Taobao reference shirt",
            category="top",
            style_tags=["Clean fit"],
            scene_tags=["通勤"],
            price=88,
            colors=["white"],
            product_id="taobao-reference-shirt",
            material_dir=root / "data/materials/internal",
            project_root=root,
            fetcher=lambda _url, _timeout: (demo_bytes, "image/png"),
        )

        assert material.product.authorization_status == "internal"
        assert material.product.image_path == "data/materials/internal/taobao-reference-shirt.png"
        assert (root / material.product.image_path).exists()

        products = load_product_library(root / "data/product_library.csv")
        assert any(product.product_id == "taobao-reference-shirt" for product in products)

        publishable_matches = match_products(products, style="Clean fit", scene="通勤", include_internal=False)
        assert all(match.product.product_id != "taobao-reference-shirt" for match in publishable_matches["top"])

        internal_matches = match_products(products, style="Clean fit", scene="通勤", include_internal=True)
        assert any(match.product.product_id == "taobao-reference-shirt" for match in internal_matches["top"])

        report = validate_product_library(root / "data/product_library.csv", project_root=root)
        assert report.error_count == 0
        assert any(issue.product_id == "taobao-reference-shirt" and issue.level == "WARN" for issue in report.issues)

    print("Materials internal image verification passed: download, CSV append, and internal-only boundary")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
