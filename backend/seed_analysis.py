"""Add the shared demo Review Intelligence analysis.

Run from the repository root:

    python -m backend.seed_analysis
"""

import argparse
import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .database import HERE, connect, initialize


SAMPLE_PATH = HERE / "sample_analysis.json"


class SampleAnalysis(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    product_id: str = Field(min_length=1)

    trust_score: int = Field(
        ge=0,
        le=100,
    )

    suspicious_review_percentage: int = Field(
        ge=0,
        le=100,
    )

    total_reviews: int = Field(
        ge=0,
    )

    sentiment: Literal["positive", "negative", "neutral", "mixed"] | None = None

    confidence: str

    summary: str = Field(
        min_length=1,
    )

    pros: list[str]
    cons: list[str]


def seed_sample_analysis(db_path):
    """Insert or update the shared demo analysis.

    The referenced product must already exist in the products table.
    """

    analysis = SampleAnalysis.model_validate_json(
        SAMPLE_PATH.read_text(encoding="utf-8")
    )

    if analysis.confidence not in {
        "low",
        "medium",
        "high",
    }:
        raise ValueError(
            "confidence must be one of: low, medium, high"
        )

    initialize(db_path)

    with connect(db_path) as db:
        product = db.execute(
            """
            SELECT product_id
            FROM products
            WHERE product_id = ?
            """,
            (analysis.product_id,),
        ).fetchone()

        if product is None:
            raise ValueError(
                f"Product {analysis.product_id} does not exist. "
                "Run python -m backend.seed_product first."
            )

        db.execute(
            """
            INSERT INTO analyses (
                product_id,
                trust_score,
                suspicious_review_percentage,
                total_reviews,
                confidence,
                summary,
                pros_json,
                cons_json,
                sentiment
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(product_id) DO UPDATE SET
                trust_score = excluded.trust_score,
                suspicious_review_percentage =
                    excluded.suspicious_review_percentage,
                total_reviews = excluded.total_reviews,
                confidence = excluded.confidence,
                summary = excluded.summary,
                pros_json = excluded.pros_json,
                cons_json = excluded.cons_json,
                sentiment = COALESCE(excluded.sentiment, analyses.sentiment)
            """,
            (
                analysis.product_id,
                analysis.trust_score,
                analysis.suspicious_review_percentage,
                analysis.total_reviews,
                analysis.confidence,
                analysis.summary,
                json.dumps(analysis.pros),
                json.dumps(analysis.cons),
                analysis.sentiment,
            ),
        )

        row = db.execute(
            """
            SELECT *
            FROM analyses
            WHERE product_id = ?
            """,
            (analysis.product_id,),
        ).fetchone()

        return dict(row)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Store the shared Review Intelligence "
            "analysis in SQLite."
        )
    )

    parser.add_argument(
        "--db",
        type=Path,
        default=Path(
            os.getenv(
                "TUFFY_DB_PATH",
                str(HERE / "data" / "tuffy.sqlite3"),
            )
        ),
        help=(
            "SQLite file "
            "(defaults to TUFFY_DB_PATH or "
            "backend/data/tuffy.sqlite3)"
        ),
    )

    args = parser.parse_args()

    analysis = seed_sample_analysis(
        args.db
    )

    print(
        f"Sample analysis ready in "
        f"{args.db.resolve()}"
    )

    print(
        json.dumps(
            analysis,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()