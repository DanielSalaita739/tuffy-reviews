
"""Import manually verified Walmart reviews for Logitech M185.

Run:
    python -m backend.import_logitech_reviews

Uses a local source-derived identifier, not a Walmart-issued review ID.
"""

import hashlib
import json
import os
from datetime import date
from pathlib import Path

from .database import HERE, connect

DATA_PATH = HERE / "real_products" / "logitech-m185-reviews-matthew.json"
DB_PATH = Path(
    os.getenv("TUFFY_DB_PATH", str(HERE / "data" / "tuffy.sqlite3"))
)


def main():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    product_id = data["product_id"]
    source = data["source"]
    source_url = data["source_url"]

    if source != "Walmart":
        raise ValueError("Unexpected review source")

    if not data["reviews"]:
        raise ValueError("No reviews to import")

    with connect(DB_PATH) as db:
        product = db.execute(
            "SELECT product_id FROM products WHERE product_id = ?",
            (product_id,),
        ).fetchone()

        if product is None:
            raise ValueError("Product not found. Import it first.")

        inserted = 0

        for review in data["reviews"]:
            rating = review["rating"]
            text = review["review_text"]
            review_date = review.get("review_date")
            reviewer_name = review.get("reviewer_name")

            if (
                isinstance(rating, bool)
                or not isinstance(rating, (int, float))
                or not 1 <= rating <= 5
            ):
                raise ValueError("Invalid rating")

            if not isinstance(text, str) or not text.strip():
                raise ValueError("Empty review text")

            if review_date is not None:
                review_date = date.fromisoformat(review_date)

            # Stable local identifier for the captured review.
            identity = json.dumps(
                [
                    product_id,
                    source,
                    reviewer_name,
                    review_date.isoformat()
                    if isinstance(review_date, date)
                    else review_date,
                    text,
                ],
    ensure_ascii=False,
    separators=(",", ":"),
)


            review_id = (
                "WALMART_LOCAL_"
                + hashlib.sha256(
                    identity.encode("utf-8")
                ).hexdigest()[:24]
            )

            cursor = db.execute(
                """
                INSERT INTO reviews (
                    review_id,
                    product_id,
                    reviewer_name,
                    rating,
                    review_title,
                    review_text,
                    review_date,
                    verified_purchase,
                    source_retailer,
                    source_url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(review_id) DO NOTHING
                """,
                (
                    review_id,
                    product_id,
                    reviewer_name,
                    rating,
                    review.get("review_title"),
                    text,
                    review_date,
                    int(review["verified_purchase"]),
                    source,
                    source_url,
                ),
            )
            inserted += cursor.rowcount

    print(f"Imported {inserted} new Walmart review(s).")


if __name__ == "__main__":
    main()
