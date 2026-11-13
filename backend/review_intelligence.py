
"""Read Review Intelligence data and authenticity explanations from SQLite."""

import json
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError

from . import database


class TrustScoreFactor(BaseModel):
    factor: str
    count: int = Field(ge=0)
    riskWeight: int = Field(ge=0)
    explanation: str


class ReviewRiskResult(BaseModel):
    reviewId: str | int | None = None
    riskScore: int = Field(ge=0)
    suspicious: bool
    reasons: list[str]


class ReviewAnalysis(BaseModel):
    productId: str
    productName: str
    trustScore: int = Field(ge=0, le=100)
    suspiciousReviewPercentage: int = Field(ge=0, le=100)
    totalReviews: int = Field(ge=0)
    confidence: Literal["low", "medium", "high"]
    sentiment: Literal[
        "positive", "negative", "neutral", "mixed"
    ] | None = None
    isSample: bool = False
    summary: str
    pros: list[str]
    cons: list[str]

    # Sprint 5 explanation fields
    trustScoreBreakdown: list[TrustScoreFactor] = Field(
        default_factory=list
    )
    confidenceExplanation: str | None = None
    reviewResults: list[ReviewRiskResult] = Field(
        default_factory=list
    )


def get_review_analysis(path, product_id):
    """Return stored Review Intelligence results and explanations."""

    with database.connect(path) as db:
        # Compatibility with older test databases that may
        # not yet contain the Sprint 5 explanation table.
        explanation_table_exists = db.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'review_authenticity_explanations'
            """
        ).fetchone() is not None

        if explanation_table_exists:
            explanation_columns = """
                explanations.breakdown_json,
                explanations.confidence_explanation,
                explanations.review_results_json
            """
            explanation_join = """
                LEFT JOIN review_authenticity_explanations
                    AS explanations
                ON explanations.product_id = products.product_id
            """
        else:
            explanation_columns = """
                NULL AS breakdown_json,
                NULL AS confidence_explanation,
                NULL AS review_results_json
            """
            explanation_join = ""

        row = db.execute(
            f"""
            SELECT
                products.product_id,
                products.product_name,
                products.is_demo,
                analyses.sentiment,
                analyses.trust_score,
                analyses.suspicious_review_percentage,
                analyses.total_reviews,
                analyses.confidence,
                analyses.summary,
                analyses.pros_json,
                analyses.cons_json,
                {explanation_columns}
            FROM products
            JOIN analyses
                ON analyses.product_id = products.product_id
            {explanation_join}
            WHERE products.product_id = ?
            """,
            (product_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Review analysis not found for this product.",
        )

    try:
        breakdown = (
            json.loads(row["breakdown_json"])
            if row["breakdown_json"] is not None
            else []
        )

        review_results = (
            json.loads(row["review_results_json"])
            if row["review_results_json"] is not None
            else []
        )

        return ReviewAnalysis(
            productId=row["product_id"],
            productName=row["product_name"],
            trustScore=row["trust_score"],
            suspiciousReviewPercentage=(
                row["suspicious_review_percentage"]
            ),
            totalReviews=row["total_reviews"],
            confidence=row["confidence"],
            sentiment=row["sentiment"],
            isSample=bool(row["is_demo"]),
            summary=row["summary"],
            pros=json.loads(row["pros_json"]),
            cons=json.loads(row["cons_json"]),

            # Sprint 5 explanations
            trustScoreBreakdown=breakdown,
            confidenceExplanation=(
                row["confidence_explanation"]
            ),
            reviewResults=review_results,
        )

    except (ValueError, TypeError, ValidationError):
        raise HTTPException(
            status_code=503,
            detail=(
                "Stored review analysis could not be read. "
                "Please try again."
            ),
        ) from None
