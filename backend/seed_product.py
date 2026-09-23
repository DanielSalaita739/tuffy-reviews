"""Add the shared demo product without replacing existing product records.

Run from the repository root: python -m backend.seed_product
"""
import argparse
import json
import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from .database import HERE, connect, initialize

SAMPLE_PATH = HERE / "sample_product.json"


class SampleProduct(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)

    product_id: str = Field(min_length=1)
    product_name: str = Field(min_length=1)
    brand: str | None = None
    retailer: str | None = None
    product_url: str | None = None
    image_path: str | None = None
    price: float | None = Field(default=None, ge=0)
    currency: str | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
    is_demo: bool = True


def seed_sample_product(db_path):
    """Insert once, or fill null fields of the same demo product.

    Existing non-null fields and linked reviews/analyses/prices are preserved.
    A conflicting identity is an error rather than permission to overwrite it.
    """
    product = SampleProduct.model_validate_json(SAMPLE_PATH.read_text(encoding="utf-8"))
    initialize(db_path)
    with connect(db_path) as db:
        # Serialize the identity check and insert/update on this local database.
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT * FROM products WHERE product_id = ?", (product.product_id,)
        ).fetchone()
        if existing and (existing["product_name"] != product.product_name or not existing["is_demo"]):
            raise ValueError(
                f"Product ID {product.product_id} already belongs to a different or non-demo product. "
                "No product data was changed."
            )
        db.execute(
            """INSERT INTO products (
                product_id, product_name, brand, retailer, product_url,
                image_path, price, currency, rating, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(product_id) DO UPDATE SET
                brand = COALESCE(products.brand, excluded.brand),
                retailer = COALESCE(products.retailer, excluded.retailer),
                product_url = COALESCE(products.product_url, excluded.product_url),
                image_path = COALESCE(products.image_path, excluded.image_path),
                price = COALESCE(products.price, excluded.price),
                currency = COALESCE(products.currency, excluded.currency),
                rating = COALESCE(products.rating, excluded.rating)
            """,
            (product.product_id, product.product_name, product.brand, product.retailer,
             product.product_url, product.image_path, product.price, product.currency,
             product.rating, int(product.is_demo)),
        )
        return dict(db.execute(
            "SELECT * FROM products WHERE product_id = ?", (product.product_id,)
        ).fetchone())


def main():
    parser = argparse.ArgumentParser(description="Store the shared sample product in SQLite.")
    parser.add_argument(
        "--db", type=Path,
        default=Path(os.getenv("TUFFY_DB_PATH", str(HERE / "data" / "tuffy.sqlite3"))),
        help="SQLite file (defaults to TUFFY_DB_PATH or backend/data/tuffy.sqlite3)",
    )
    args = parser.parse_args()
    product = seed_sample_product(args.db)
    print(f"Sample product ready in {args.db.resolve()}")
    print(json.dumps(product, indent=2))


if __name__ == "__main__":
    main()
