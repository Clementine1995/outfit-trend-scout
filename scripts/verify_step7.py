from __future__ import annotations

import tempfile
from pathlib import Path

from outfit_scout.config import ensure_default_project_files
from outfit_scout.products import load_product_library, match_products


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        ensure_default_project_files(root)
        product_path = root / "data/product_library.csv"
        products = load_product_library(product_path)
        assert len(products) >= 5
        assert (root / "data/materials/demo-clean-shirt.png").exists()
        assert (root / "data/materials/demo-straight-pants.png").exists()
        assert any(product.publishable for product in products)
        assert any(not product.publishable for product in products)

        matches = match_products(products, style="Clean fit", scene="通勤", budget=300)
        assert matches["top"]
        assert matches["bottom"]
        assert matches["bag"]
        assert all(match.product.publishable for bucket in matches.values() for match in bucket)
        assert all(match.score > 0 for bucket in matches.values() for match in bucket)

        internal_matches = match_products(products, style="Clean fit", scene="日常", budget=300, include_internal=True)
        assert internal_matches["accessory"]

    print("Step 7 offline verification passed: product library template, product matching")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
