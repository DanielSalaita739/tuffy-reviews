"""Seed the synthetic Logitech M185 price history used by the demo.

Run from the repository root:

    python -m backend.seed_m185_price_history [--db PATH]

The three observations are synthetic test data, NOT verified Walmart prices.

Safe to repeat: each observation has a deterministic ID, so one that is
already stored is skipped. Safe on a fresh laptop: the bundled Logitech
product is saved first if it is missing (an existing product keeps its ID
and details). Nothing is written if a stored demo observation conflicts.
"""
import argparse
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from . import database
from .import_product import RealProduct, save_real_product
from .price_tracking import PriceRecord, save_price_record

PRODUCT_SOURCE = database.HERE / "real_products" / "logitech-m185-walmart.json"
RETAILER_ID = "Walmart"
CURRENCY = "USD"

# (price, captured_at). Synthetic, not real Walmart history.
DEMO_OBSERVATIONS = (
    (14.99, "2026-11-12T12:00:00+00:00"),
    (11.99, "2026-11-14T12:00:00+00:00"),
    (12.99, "2026-11-16T12:00:00+00:00"),
)


def demo_record_id(product_id, retailer_id, captured_at):
    """Deterministic ID (same format the original script used)."""
    return "DEMO-" + str(
        uuid5(NAMESPACE_URL, f"{product_id}:{retailer_id}:{captured_at}")
    )


def seed_price_history(db_path):
    """Save the product if needed, then add any missing demo observations.

    Returns {"product_id", "retailer_id", "inserted", "skipped"}.
    Raises ValueError, adding nothing, if a stored observation with a demo
    ID holds different data.
    """
    product = RealProduct.model_validate_json(
        PRODUCT_SOURCE.read_text(encoding="utf-8")
    )
    # Creates the database and tables if needed; keeps an existing product.
    product_id = save_real_product(db_path, product, only_if_missing=True)["product_id"]

    inserted = skipped = 0

    with database.connect(db_path) as db:
        # One transaction: a conflict below rolls back every insert.
        db.execute("BEGIN IMMEDIATE")

        for price, captured_at in DEMO_OBSERVATIONS:
            record_id = demo_record_id(product_id, RETAILER_ID, captured_at)
            expected = (product_id, RETAILER_ID, price, CURRENCY, captured_at)

            existing = db.execute(
                """
                SELECT product_id, retailer_id, price, currency, captured_at
                FROM price_records WHERE id = ?
                """,
                (record_id,),
            ).fetchone()

            if existing is not None:
                if tuple(existing) != expected:
                    raise ValueError(
                        f"Stored observation {record_id} differs from the demo "
                        "data. Nothing was changed."
                    )
                skipped += 1
                continue

            save_price_record(
                db,
                PriceRecord(
                    id=record_id,
                    product_id=product_id,
                    retailer_id=RETAILER_ID,
                    price=price,
                    currency=CURRENCY,
                    captured_at=datetime.fromisoformat(captured_at),
                ),
            )
            inserted += 1

    return {
        "product_id": product_id,
        "retailer_id": RETAILER_ID,
        "inserted": inserted,
        "skipped": skipped,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Store the synthetic Logitech M185 price history in SQLite."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path(os.getenv("TUFFY_DB_PATH", str(database.HERE / "data" / "tuffy.sqlite3"))),
        help="SQLite file (defaults to TUFFY_DB_PATH or backend/data/tuffy.sqlite3)",
    )
    args = parser.parse_args(argv)

    try:
        result = seed_price_history(args.db)
    except (OSError, ValueError, sqlite3.Error) as error:
        raise SystemExit(f"Price history was not seeded: {error}")

    print(f"Database: {args.db.resolve()}")
    print(f"Product ID: {result['product_id']}")
    print(f"Inserted: {result['inserted']}, already present: {result['skipped']}")
    print("These prices are synthetic test data, not verified Walmart history.")


if __name__ == "__main__":
    main()
