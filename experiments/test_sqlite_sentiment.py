
"""Test real NLP sentiment analysis with SQLite reviews."""

import tempfile
from pathlib import Path

from backend import database
from backend.review_sentiment import get_product_sentiment


def main():
    with tempfile.TemporaryDirectory() as directory:
        db_path = Path(directory) / "sentiment_demo.sqlite3"

        database.initialize(db_path)

        with database.connect(db_path) as db:
            db.execute(
                """
                INSERT INTO products
                    (product_id, product_name, is_demo)
                VALUES (?, ?, ?)
                """,
                ("test-headphones", "Test Headphones", 1),
            )

            db.executemany(
                """
                INSERT INTO reviews
                    (review_id, product_id, review_text)
                VALUES (?, ?, ?)
                """,
                [
                    (
                        "review-001",
                        "test-headphones",
                        "These headphones sound amazing!",
                    ),
                    (
                        "review-002",
                        "test-headphones",
                        "The battery life is terrible.",
                    ),
                    (
                        "review-003",
                        "test-headphones",
                        "The headphones arrived yesterday.",
                    ),
                ],
            )

        print("Analyzing reviews using XLM-RoBERTa...")

        result = get_product_sentiment(
            db_path,
            "test-headphones",
        )

        print("\nOverall sentiment:", result["sentiment"])
        print("Reviews analyzed:", result["totalAnalyzed"])
        print("Sentiment breakdown:", result["breakdown"])

        print("\nIndividual review results:")

        for review in result["reviews"]:
            print(
                f"{review['reviewId']}: "
                f"{review['sentiment']} "
                f"(confidence: {review['confidence']:.2%})"
            )


if __name__ == "__main__":
    main()
