
"""Seed synthetic Logitech M185 reviews for local Sprint 5 testing.

These are fictional test records, not actual customer reviews.
Run from the repository root:
    python -m backend.seed_logitech_demo_reviews
"""

import os
from pathlib import Path

from .database import HERE, connect

PRODUCT_ID = "P7d1fe930a95f58ab942b45b9ad2084c3"

DEMO_REVIEWS = [
    (
        "DEMO_LOGITECH_001",
        5,
        "The wireless mouse is comfortable and easy to use.",
        "2026-11-01",
        "Synthetic Demo",
    ),
    (
        "DEMO_LOGITECH_002",
        4,
        "The mouse connects quickly and works well for everyday tasks.",
        "2026-11-02",
        "Synthetic Demo",
    ),
    (
        "DEMO_LOGITECH_003",
        3,
        "The mouse works fine, but the design feels basic.",
        "2026-11-03",
        "Synthetic Demo",
    ),
    (
        "DEMO_LOGITECH_004",
        2,
        "The mouse feels too small for my hand.",
        "2026-11-04",
        "Synthetic Demo",
    ),
]


def main():
    path = Path(
        os.getenv(
            "TUFFY_DB_PATH",
            str(HERE / "data" / "tuffy.sqlite3"),
        )
    )

    with connect(path) as db:
        product = db.execute(
            "SELECT product_id FROM products WHERE product_id = ?",
            (PRODUCT_ID,),
        ).fetchone()

        if product is None:
            raise ValueError(
                "Logitech product not found. Import it first."
            )

        for review_id, rating, text, date, source in DEMO_REVIEWS:
            db.execute(
                """
                INSERT INTO reviews (
                    review_id,
                    product_id,
                    rating,
                    review_text,
                    review_date,
                    source_retailer
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(review_id) DO NOTHING
                """,
                (
                    review_id,
                    PRODUCT_ID,
                    rating,
                    text,
                    date,
                    source,
                ),
            )

    print("Synthetic Logitech demonstration reviews seeded.")


if __name__ == "__main__":
    main()
