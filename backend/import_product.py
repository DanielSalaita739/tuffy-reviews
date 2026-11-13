"""Import a verified product snapshot into the existing SQLite catalog.

Run: python -m backend.import_product product.json [--db path/to/catalog.sqlite3]
This command reads supplied data; it does not scrape or refresh a website.
"""

import argparse
import json
import os
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid5

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .database import HERE, connect, initialize
from .product_search import canonical_url


def source_url(value):
    """Validate an absolute web link using the same identity rules as search."""
    try:
        if urlsplit(value).scheme.lower() not in {"http", "https"}:
            raise ValueError()
        if any(ord(char) < 32 or char.isspace() for char in value):
            raise ValueError()
        canonical_url(value)
    except (ValueError, HTTPException):
        raise ValueError("Use an absolute HTTP or HTTPS product URL.") from None
    return value


class RealProduct(BaseModel):
    """One complete source snapshot. Unknown optional fields are stored as NULL."""

    model_config = ConfigDict(
        extra="forbid", strict=True, allow_inf_nan=False, str_strip_whitespace=True
    )

    product_name: str = Field(min_length=1, max_length=500)
    product_url: str = Field(min_length=1, max_length=500)
    brand: str | None = None
    retailer: str | None = None
    image_path: str | None = None
    price: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    rating: float | None = Field(default=None, ge=0, le=5)

    @field_validator("brand", "retailer", "image_path", "currency", mode="before")
    @classmethod
    def empty_text_is_unavailable(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("currency", mode="before")
    @classmethod
    def uppercase_currency(cls, value):
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("product_url")
    @classmethod
    def validate_product_url(cls, value):
        return source_url(value)

    @field_validator("image_path")
    @classmethod
    def validate_image_url(cls, value):
        if value is not None:
            # Validate without dropping parameters needed by image servers.
            source_url(value)
        return value


def save_real_product(db_path, data, *, only_if_missing=False):
    """Save by source URL, keeping the permanent ID and all child records.

    Unless only_if_missing is set, supplied fields replace the previous snapshot, including NULLs.
    Demo identities and ambiguous pre-existing duplicates require human resolution.
    """
    product = RealProduct.model_validate(data)
    identity = canonical_url(product.product_url)
    initialize(db_path)
    with connect(db_path) as db:
        # Prevent simultaneous imports from both inserting the same URL.
        db.execute("BEGIN IMMEDIATE")
        matches = []
        for row in db.execute("SELECT * FROM products WHERE product_url IS NOT NULL"):
            try:
                if canonical_url(row["product_url"]) == identity:
                    matches.append(row)
            except HTTPException:
                # A legacy malformed link must not block unrelated imports.
                continue

        if len(matches) > 1:
            raise ValueError("Multiple saved products match this URL. Resolve those duplicates before importing.")
        if matches and matches[0]["is_demo"]:
            raise ValueError("This URL belongs to a sample product. Use the real product's source URL; sample data was not changed.")

        if matches and only_if_missing:
            # Startup must not replace newer teammate data with the bundled snapshot.
            return dict(matches[0])

        # New catalogs agree on the ID for the same normalized source URL.
        # An already assigned ID always wins so existing relationships stay intact.
        product_id = matches[0]["product_id"] if matches else "P" + uuid5(
            NAMESPACE_URL, json.dumps(identity, separators=(",", ":"))
        ).hex
        values = (
            product.product_name, product.brand, product.retailer, product.product_url,
            product.image_path, product.price, product.currency, product.rating, product_id,
        )
        if matches:
            # UPDATE, never REPLACE: deleting/reinserting would cascade to children.
            db.execute(
                """UPDATE products SET product_name = ?, brand = ?, retailer = ?,
                   product_url = ?, image_path = ?, price = ?, currency = ?, rating = ?,
                   is_demo = 0 WHERE product_id = ?""", values,
            )
        else:
            db.execute(
                """INSERT INTO products (product_name, brand, retailer, product_url,
                   image_path, price, currency, rating, product_id, is_demo)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""", values,
            )
        return dict(db.execute(
            "SELECT * FROM products WHERE product_id = ?", (product_id,)
        ).fetchone())


def main():
    parser = argparse.ArgumentParser(description="Save a verified real product JSON snapshot in SQLite.")
    parser.add_argument("source", type=Path, help="JSON file containing product details from the agreed source")
    parser.add_argument(
        "--db", type=Path,
        default=Path(os.getenv("TUFFY_DB_PATH", str(HERE / "data" / "tuffy.sqlite3"))),
        help="SQLite file (defaults to TUFFY_DB_PATH or backend/data/tuffy.sqlite3)",
    )
    args = parser.parse_args()
    try:
        product = RealProduct.model_validate_json(args.source.read_text(encoding="utf-8"))
        saved = save_real_product(args.db, product)
    except (OSError, UnicodeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Product import failed: {error}\n")
    print(f"Real product saved in {args.db.resolve()}")
    print(json.dumps(saved, indent=2))


if __name__ == "__main__":
    main()
