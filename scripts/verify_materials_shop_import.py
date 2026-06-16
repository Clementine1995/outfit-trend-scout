from __future__ import annotations

import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import import_internal_shop_hot_materials, load_product_library, match_products, validate_product_library


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        demo_bytes = (root / "data/materials/demo-clean-shirt.png").read_bytes()
        shop_csv = root / "shop_hot_products.csv"
        shop_csv.write_text(
            "\n".join(
                [
                    "rank,hot_score,product_name,image_url,product_url,category,price,style_tags,scene_tags,colors",
                    "2,90,Hot straight pants,https://img.example.test/pants.png,https://item.example.test/pants,bottom,99,Clean fit,通勤,black",
                    "1,120,Hot clean shirt,https://img.example.test/shirt.png,https://item.example.test/shirt,top,89,,,white",
                    "3,30,Bad product,https://img.example.test/bad.png,https://item.example.test/bad,hat,49,Clean fit,通勤,gray",
                ]
            ),
            encoding="utf-8",
        )

        result = import_internal_shop_hot_materials(
            product_library_path=root / "data/product_library.csv",
            csv_path=shop_csv,
            shop_name="Test Taobao Shop",
            default_style_tags=["Clean fit"],
            default_scene_tags=["通勤"],
            material_dir=root / "data/materials/internal",
            project_root=root,
            fetcher=lambda _url, _timeout: (demo_bytes, "image/png"),
        )

        assert len(result.imported) == 2
        assert len(result.skipped) == 1
        assert result.imported[0].product.name == "Hot clean shirt"
        assert result.imported[0].product.authorization_status == "internal"
        assert "Shop: Test Taobao Shop" in result.imported[0].product.notes
        assert "rank=1" in result.imported[0].product.notes
        assert (root / result.imported[0].product.image_path).exists()

        products = load_product_library(root / "data/product_library.csv")
        assert any(product.product_id.startswith("internal-test-taobao-shop-hot-clean-shirt") for product in products)

        publishable_matches = match_products(products, style="Clean fit", scene="通勤", include_internal=False)
        imported_ids = {material.product.product_id for material in result.imported}
        assert all(match.product.product_id not in imported_ids for bucket in publishable_matches.values() for match in bucket)

        internal_matches = match_products(products, style="Clean fit", scene="通勤", include_internal=True)
        assert any(match.product.product_id in imported_ids for bucket in internal_matches.values() for match in bucket)

        report = validate_product_library(root / "data/product_library.csv", project_root=root)
        assert report.error_count == 0
        assert sum(1 for issue in report.issues if issue.level == "WARN") >= 3

    print("Materials shop import verification passed: hot CSV import and internal-only boundary")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
