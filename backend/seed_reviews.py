"""Explicitly save the teammate's sample reviews for the shared demo product.

Run: python -m backend.seed_reviews [--db path/to/database.sqlite3]
Existing review records are never replaced. Startup does not insert sample data.
"""
import argparse
import os
from pathlib import Path

from .review_aggregation import collect_reviews, remove_duplicates, reviews_by_source
from .database import HERE, connect
from .seed_product import seed_sample_product


def seed_sample_reviews(db_path):
    product = seed_sample_product(db_path)
    product_id = product["product_id"]
    reviews = remove_duplicates(collect_reviews(reviews_by_source, product_id))
    with connect(db_path) as db:
        for review in reviews:
            db.execute(
                """INSERT INTO reviews
                    (review_id, product_id, rating, review_text, review_date, source_retailer)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(review_id) DO NOTHING""",
                (review["review_id"], review["product_id"], review["review_rating"],
                 review["review_text"], review["review_date"], review["source"]),
            )
    return product_id


def main():
    parser = argparse.ArgumentParser(description="Save sample reviews for the shared demo product.")
    parser.add_argument("--db", type=Path, default=Path(
        os.getenv("TUFFY_DB_PATH", str(HERE / "data" / "tuffy.sqlite3"))))
    args = parser.parse_args()
    product_id = seed_sample_reviews(args.db)
    print(f"Sample reviews ready for {product_id} in {args.db.resolve()}")


if __name__ == "__main__":
    main()
