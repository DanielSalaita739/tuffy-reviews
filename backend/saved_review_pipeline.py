
"""Import a sourced review snapshot and prepare transparent, offline analysis.

No network access, invented reviews, or pretrained model required at startup.
"""

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, StrictBool

from . import database
from .product_reviews import ProductReview
from .review_authenticity import calculate_authenticity
from .offline_sentiment import classify_offline
from .review_sentiment import analyze_product_sentiment
from .review_summary import generate_review_summary


class SavedReview(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    review_title: str | None = Field(default=None, max_length=200)
    is_excerpt: StrictBool = False
    reviewer_name: str = Field(min_length=1, max_length=200)
    rating: float = Field(ge=1, le=5, allow_inf_nan=False)
    review_text: str = Field(min_length=1, max_length=20000)
    review_date: date
    verified_purchase: StrictBool | None = None


class ReviewSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_url: str
    source_url: str
    captured_on: date
    scope: str = Field(min_length=1)
    reviews: list[SavedReview] = Field(min_length=1, max_length=1000)


# Keep this prefix because existing saved analyses use it
# to determine whether they can be safely refreshed.
SUMMARY_PREFIX = "Saved-review assessment: "

SOURCE = "https://www.walmart.com/reviews/product/16207314"
PRODUCT = (
    "https://www.walmart.com/ip/"
    "Logitech-M185-Wireless-Computer-Mouse/16207314"
)


def import_review_snapshot(path, product_id, source):
    """Validate snapshot, save reviews, and refresh eligible analysis records."""

    snapshot = ReviewSnapshot.model_validate_json(
        Path(source).read_text(encoding="utf-8")
    )

    # Ensure the snapshot belongs to the supported Walmart product.
    if snapshot.product_url != PRODUCT or snapshot.source_url != SOURCE:
        raise ValueError(
            "Snapshot must identify the supported Walmart "
            "product and review page."
        )

    with database.connect(path) as db:
        db.execute("BEGIN IMMEDIATE")

        product = db.execute(
            "SELECT * FROM products WHERE product_id=?",
            (product_id,),
        ).fetchone()

        if (
            product is None
            or product["is_demo"]
            or product["product_url"] != PRODUCT
        ):
            raise ValueError(
                "Snapshot does not match the selected real product."
            )

        inserted = 0

        # Import saved reviews while preventing duplicate records.
        for review in snapshot.reviews:

            duplicate = db.execute(
                """
                SELECT review_id, is_excerpt
                FROM reviews
                WHERE product_id=?
                  AND source_url=?
                  AND reviewer_name=?
                  AND review_date=?
                  AND trim(review_text)=?
                """,
                (
                    product_id,
                    snapshot.source_url,
                    review.reviewer_name,
                    str(review.review_date),
                    review.review_text,
                ),
            ).fetchone()

            if duplicate:
                # Reimporting a known excerpt also backfills older SQLite files.
                if review.is_excerpt and not duplicate["is_excerpt"]:
                    db.execute(
                        "UPDATE reviews SET is_excerpt = 1 WHERE review_id = ?",
                        (duplicate["review_id"],),
                    )
                continue

            # Generate a stable local ID without claiming
            # it is an official Walmart review identifier.
            identity = "\n".join(
                [
                    product_id,
                    SOURCE,
                    review.reviewer_name,
                    str(review.review_date),
                    review.review_text,
                ]
            )

            review_id = (
                "WR"
                + hashlib.sha256(
                    identity.encode("utf-8")
                ).hexdigest()[:30]
            )

            cursor = db.execute(
                """
                INSERT INTO reviews (
                    review_id,
                    product_id,
                    reviewer_name,
                    rating,
                    review_text,
                    review_date,
                    verified_purchase,
                    source_retailer,
                    source_url,
                    review_title,
                    is_excerpt
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(review_id) DO NOTHING
                """,
                (
                    review_id,
                    product_id,
                    review.reviewer_name,
                    review.rating,
                    review.review_text,
                    str(review.review_date),
                    review.verified_purchase,
                    "Walmart",
                    SOURCE,
                    review.review_title,
                    review.is_excerpt,
                ),
            )

            inserted += cursor.rowcount

        # Retrieve all reviews saved for the selected product.
        rows = db.execute(
            """
            SELECT *
            FROM reviews
            WHERE product_id=?
            ORDER BY review_id
            """,
            (product_id,),
        ).fetchall()

        reviews = [
            ProductReview(
                reviewId=row["review_id"],
                productId=product_id,
                reviewerName=row["reviewer_name"],
                rating=row["rating"],
                title=row["review_title"],
                text=row["review_text"],
                date=row["review_date"],
                verifiedPurchase=row["verified_purchase"],
                source=row["source_retailer"],
                sourceUrl=row["source_url"],
                isExcerpt=row["is_excerpt"],
            )
            for row in rows
        ]

        # Calculate authenticity metrics from saved reviews.
        metrics = calculate_authenticity(reviews)

        has_excerpts = any(review.isExcerpt for review in reviews)

        # Preserve teammate-generated analyses that do not
        # belong to this saved-review assessment pipeline.
        existing = db.execute(
            """
            SELECT summary
            FROM analyses
            WHERE product_id=?
            """,
            (product_id,),
        ).fetchone()

        if (
            existing is None
            or (existing["summary"] or "").startswith(SUMMARY_PREFIX)
        ):

            texts = [
                {
                    "reviewId": review.reviewId,
                    "text": review.text,
                }
                for review in reviews
            ]

            # Analyze review sentiment using the offline classifier.
            sentiment = analyze_product_sentiment(
                texts,
                classifier=classify_offline,
            )

            # Generate product pros and cons.
            themes = generate_review_summary(
                texts,
                classifier=classify_offline,
            )

            counts = sentiment["breakdown"]

            # Calculate the average rating of saved reviews.
            ratings = [
                review.rating
                for review in reviews
                if review.rating is not None
            ]

            rating_summary = (
                f"The average rating is "
                f"{sum(ratings) / len(ratings):.1f} out of 5 stars. "
                if ratings
                else ""
            )

            # Summarize available customer sentiment.
            sentiment_summary = (
                f"Of the {len(reviews)} available reviews, "
                f"{counts['positive']} were classified as positive, "
                f"{counts['neutral']} as neutral, and "
                f"{counts['negative']} as negative. "
            )

            # Explain limitations without overwhelming shoppers
            # with technical details.
            limitations = (
                "These results are based on a limited subset of saved "
                "reviews and may not represent overall customer experiences."
            )

            if has_excerpts:
                limitations = (
                    "This analysis uses a limited subset of saved reviews, "
                    "including shortened excerpts, and may not fully "
                    "represent overall customer experiences."
                )

            # Build a shopper-friendly summary while keeping
            # the existing saved-review prefix for compatibility.
            summary = (
                SUMMARY_PREFIX
                + rating_summary
                + sentiment_summary
                + limitations
                + " Sentiment classifications are generated using VADER, "
                "an automated text analysis tool that may miss context or sarcasm."
            )

            # Save the updated analysis.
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
                ON CONFLICT(product_id) DO UPDATE SET
                    trust_score=excluded.trust_score,
                    suspicious_review_percentage=
                        excluded.suspicious_review_percentage,
                    total_reviews=excluded.total_reviews,
                    confidence=excluded.confidence,
                    summary=excluded.summary,
                    sentiment=excluded.sentiment,
                    pros_json=excluded.pros_json,
                    cons_json=excluded.cons_json
                """,
                (
                    product_id,
                    metrics["trustScore"],
                    metrics["suspiciousReviewPercentage"],
                    metrics["totalReviews"],
                    metrics["confidence"],
                    sentiment["sentiment"],
                    summary,
                    json.dumps(themes["pros"]),
                    json.dumps(themes["cons"]),
                ),
            )

            # Save detailed authenticity explanations.
            db.execute(
                """
                INSERT INTO review_authenticity_explanations
                VALUES (?, ?, ?, ?)
                ON CONFLICT(product_id) DO UPDATE SET
                    breakdown_json=excluded.breakdown_json,
                    confidence_explanation=
                        excluded.confidence_explanation,
                    review_results_json=excluded.review_results_json
                """,
                (
                    product_id,
                    json.dumps(metrics["trustScoreBreakdown"]),
                    metrics["confidenceExplanation"],
                    json.dumps(metrics["reviewResults"]),
                ),
            )

        return inserted


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument("product_id")
    parser.add_argument("snapshot", type=Path)

    parser.add_argument(
        "--db",
        type=Path,
        default=Path(
            os.getenv(
                "TUFFY_DB_PATH",
                str(database.HERE / "data" / "tuffy.sqlite3"),
            )
        ),
    )

    args = parser.parse_args()

    database.initialize(args.db)

    count = import_review_snapshot(
        args.db,
        args.product_id,
        args.snapshot,
    )

    print(
        f"Imported {count} reviews. "
        f"Saved review assessment ready for {args.product_id}."
    )


if __name__ == "__main__":
    main()
