
"""Refresh stored Trust Score metrics using saved product reviews."""

from fastapi import HTTPException

from . import database
from .product_reviews import get_product_reviews
from .review_authenticity import calculate_authenticity


def refresh_review_authenticity(path, product_id):
    """Calculate and save review authenticity metrics.

    Preserves existing sentiment, summary, pros, cons,
    total review count, and analysis confidence.
    """

    # Confirm an analysis record exists.
    with database.connect(path) as db:
        existing = db.execute(
            "SELECT product_id FROM analyses WHERE product_id = ?",
            (product_id,),
        ).fetchone()

    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="Review analysis not found for this product.",
        )

    # Retrieve saved reviews using the existing backend module.
    product_reviews = get_product_reviews(path, product_id)

    # Avoid overwriting sample scores when no saved reviews exist.
    if not product_reviews.reviews:
        return False

    results = calculate_authenticity(product_reviews.reviews)

    trust_score = results["trustScore"]
    suspicious_percentage = results["suspiciousReviewPercentage"]

    if trust_score is None or suspicious_percentage is None:
        return False

    # Update only authenticity metrics.
    with database.connect(path) as db:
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

    return True
