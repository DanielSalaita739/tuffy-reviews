"""Read Review Intelligence data from SQLite."""

import json

from fastapi import HTTPException
from typing import Literal
from pydantic import BaseModel, Field

from . import database


class ReviewAnalysis(BaseModel):
    productId: str
    productName: str
    trustScore: int = Field(ge=0, le=100)
    suspiciousReviewPercentage: int = Field(ge=0, le=100)
    totalReviews: int = Field(ge=0)
    confidence: Literal["low", "medium", "high"]
    sentiment: Literal["positive", "negative", "neutral", "mixed"] | None = None
    isSample: bool = False
    summary: str
    pros: list[str]
    cons: list[str]


def get_review_analysis(path, product_id):
    """Return the stored Review Intelligence analysis for a product."""

    with database.connect(path) as db:
        row = db.execute(
            """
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
                analyses.cons_json
            FROM products
            JOIN analyses
                ON analyses.product_id = products.product_id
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
        return ReviewAnalysis(
            productId=row["product_id"], productName=row["product_name"],
            trustScore=row["trust_score"],
            suspiciousReviewPercentage=row["suspicious_review_percentage"],
            totalReviews=row["total_reviews"], confidence=row["confidence"],
            sentiment=row["sentiment"], isSample=bool(row["is_demo"]),
            summary=row["summary"], pros=json.loads(row["pros_json"]),
            cons=json.loads(row["cons_json"]),
        )
    except (ValueError, TypeError):
        raise HTTPException(503, "Stored review analysis could not be read. Please try again.") from None
