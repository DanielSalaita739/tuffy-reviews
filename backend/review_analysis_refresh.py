
"""Refresh stored Review Intelligence insights using NLP."""

import json

from fastapi import HTTPException

from . import database
from .product_reviews import get_product_reviews
from .review_authenticity import calculate_authenticity
from .review_sentiment import analyze_product_sentiment
from .review_summary import generate_review_summary



def build_review_summary(sentiment, pros, cons):
    """Create a concise summary from generated review insights."""

    if not pros and not cons:
        if sentiment == "positive":
            return (
                "Customer feedback is generally positive, "
                "but reviews do not identify enough specific "
                "product features to generate detailed pros and cons."
            )

        if sentiment == "negative":
            return (
                "Customer feedback is generally negative, "
                "but reviews do not identify enough specific "
                "product features to generate detailed pros and cons."
            )

        if sentiment == "mixed":
            return (
                "Customer feedback contains both positive and "
                "negative opinions, but reviews do not identify "
                "enough specific product features to generate "
                "detailed pros and cons."
            )

        return (
            "Available reviews do not provide enough specific "
            "feedback to generate detailed product insights."
        )

    descriptions = []

    if pros:
        descriptions.append(
            "Customers frequently praise "
            + ", ".join(pro.lower() for pro in pros)
        )

    if cons:
        descriptions.append(
            "Customers frequently report "
            + ", ".join(con.lower() for con in cons)
        )

    return ". ".join(descriptions) + "."


def refresh_review_analysis(path, product_id, classifier=None, *, create_missing=False):
    """Regenerate insights and authenticity metrics from the same saved reviews."""

    # Verify an analysis record exists before doing expensive NLP work.
    with database.connect(path) as db:
        existing = db.execute(
            "SELECT product_id FROM analyses WHERE product_id = ?",
            (product_id,),
        ).fetchone()

    if existing is None and not create_missing:
        raise HTTPException(
            status_code=404,
            detail="Review analysis not found for this product.",
        )

    product_reviews = get_product_reviews(path, product_id)

    reviews = [
        {
            "reviewId": review.reviewId,
            "text": review.text,
        }
        for review in product_reviews.reviews
    ]

    # Do not overwrite stored analysis if no usable review text exists.
    if not any(
        isinstance(review["text"], str) and review["text"].strip()
        for review in reviews
    ):
        return False

    sentiment_result = analyze_product_sentiment(
        reviews,
        classifier=classifier,
    )

    summary_result = generate_review_summary(
        reviews,
        classifier=classifier,
    )

    sentiment = sentiment_result["sentiment"]
    pros = summary_result["pros"]
    cons = summary_result["cons"]

    summary = build_review_summary(sentiment, pros, cons)

    # Both first-time generation and refresh use the same review snapshot and
    # existing authenticity calculator. Finish all calculations before writing.
    metrics = calculate_authenticity(product_reviews.reviews)
    values = (
        metrics["trustScore"], metrics["suspiciousReviewPercentage"],
        metrics["totalReviews"], metrics["confidence"], sentiment, summary,
        json.dumps(pros), json.dumps(cons),
    )
    with database.connect(path) as db:
        if existing is None:
            db.execute(
                """INSERT INTO analyses
                (product_id, trust_score, suspicious_review_percentage,
                 total_reviews, confidence, sentiment, summary, pros_json, cons_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (product_id, *values),
            )
        else:
            cursor = db.execute(
                """UPDATE analyses SET trust_score = ?,
                    suspicious_review_percentage = ?, total_reviews = ?,
                    confidence = ?, sentiment = ?, summary = ?,
                    pros_json = ?, cons_json = ?
                WHERE product_id = ?""",
                (*values, product_id),
            )
            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Review analysis not found for this product.",
                )

        # Save explanations in the same transaction as the analysis. A failure
        # here must not leave new text findings paired with old trust results.
        db.execute(
            """INSERT INTO review_authenticity_explanations
            (product_id, breakdown_json, confidence_explanation, review_results_json)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(product_id) DO UPDATE SET
            breakdown_json=excluded.breakdown_json,
            confidence_explanation=excluded.confidence_explanation,
            review_results_json=excluded.review_results_json""",
            (product_id, json.dumps(metrics["trustScoreBreakdown"]),
             metrics["confidenceExplanation"], json.dumps(metrics["reviewResults"])),
        )

    return True
