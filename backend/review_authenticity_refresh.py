
"""Refresh stored Trust Score metrics and explanations."""

import json

from fastapi import HTTPException

from . import database
from .product_reviews import get_product_reviews
from .review_authenticity import calculate_authenticity


def refresh_review_authenticity(path, product_id):
    """Calculate and save review authenticity metrics.

    Preserves existing sentiment, summary, pros, cons,
    total review count, and analysis confidence.

    Sprint 5:
    Persist Trust Score explanations and individual
    suspicious-review detection results.
    """

    # Confirm an analysis record exists.
    with database.connect(path) as db:
        existing = db.execute(
            """
            SELECT product_id
            FROM analyses
            WHERE product_id = ?
            """,
            (product_id,),
        ).fetchone()

    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="Review analysis not found for this product.",
        )

    # Retrieve saved reviews.
    product_reviews = get_product_reviews(path, product_id)

    # Avoid overwriting sample scores when no saved reviews exist.
    if not product_reviews.reviews:
        return False

    results = calculate_authenticity(product_reviews.reviews)

    trust_score = results["trustScore"]
    suspicious_percentage = results[
        "suspiciousReviewPercentage"
    ]

    if trust_score is None or suspicious_percentage is None:
        return False

    # Prepare explanation data.
    breakdown_json = json.dumps(
        results["trustScoreBreakdown"]
    )

    review_results_json = json.dumps(
        results["reviewResults"]
    )

    confidence_explanation = results[
        "confidenceExplanation"
    ]

    # Update authenticity metrics and explanations.
    with database.connect(path) as db:

        # Sprint 5: Store explanations separately
        # to preserve existing analyses columns.
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS
            review_authenticity_explanations (
                product_id TEXT PRIMARY KEY,
                breakdown_json TEXT NOT NULL,
                confidence_explanation TEXT NOT NULL,
                review_results_json TEXT NOT NULL,
                FOREIGN KEY (product_id)
                    REFERENCES products(product_id)
            )
            """
        )

        cursor = db.execute(
            """
            UPDATE analyses
            SET trust_score = ?,
                suspicious_review_percentage = ?
            WHERE product_id = ?
            """,
            (
                trust_score,
                suspicious_percentage,
                product_id,
            ),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Review analysis not found for this product.",
            )

        db.execute(
            """
            INSERT INTO review_authenticity_explanations (
                product_id,
                breakdown_json,
                confidence_explanation,
                review_results_json
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(product_id)
            DO UPDATE SET
                breakdown_json = excluded.breakdown_json,
                confidence_explanation =
                    excluded.confidence_explanation,
                review_results_json =
                    excluded.review_results_json
            """,
            (
                product_id,
                breakdown_json,
                confidence_explanation,
                review_results_json,
            ),
        )

    return True
