
"""Initialize a local analysis record for synthetic Logitech demo reviews.

Placeholder metrics are temporary and must not be presented
as calculated Review Intelligence results.
"""

from pathlib import Path

from .database import connect

PRODUCT_ID = "P7d1fe930a95f58ab942b45b9ad2084c3"
DB_PATH = Path("backend/data/tuffy.sqlite3")


def main():
    with connect(DB_PATH) as db:
        product = db.execute(
            "SELECT is_demo FROM products WHERE product_id = ?",
            (PRODUCT_ID,),
        ).fetchone()

        if product is None:
            raise ValueError("Logitech product not found.")

        reviews = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM reviews
            WHERE product_id = ?
              AND review_id LIKE 'DEMO_LOGITECH_%'
            """,
            (PRODUCT_ID,),
        ).fetchone()

        total_reviews = reviews["total"]

        if total_reviews != 4:
            raise ValueError(
                f"Expected 4 synthetic reviews, found {total_reviews}."
            )

        db.execute(
            """
            INSERT INTO analyses (
                product_id,
                trust_score,
                suspicious_review_percentage,
                total_reviews,
                confidence,
                sentiment,
                summary,
                pros_json,
                cons_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(product_id) DO NOTHING
            """,
            (
                PRODUCT_ID,
                0,
                0,
                total_reviews,
                "low",
                None,
                "Pending analysis of synthetic demonstration reviews.",
                "[]",
                "[]",
            ),
        )

    print("Logitech demonstration analysis initialized.")


if __name__ == "__main__":
    main()
