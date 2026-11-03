
"""SQLite integration tests for Sprint 4 authenticity refresh."""

import json

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend import database
from backend.main import create_app
from backend.review_authenticity_refresh import (
    refresh_review_authenticity,
)


@pytest.fixture
def analysis_database(tmp_path):
    db_path = tmp_path / "authenticity.sqlite3"
    database.initialize(db_path)

    with database.connect(db_path) as db:
        db.execute(
            """
            INSERT INTO products
                (product_id, product_name, is_demo)
            VALUES (?, ?, ?)
            """,
            ("AUTH_TEST", "Authenticity Test Product", 1),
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
            """,
            (
                "AUTH_TEST",
                85,
                15,
                245,
                "high",
                "Original product summary.",
                json.dumps(["Good sound"]),
                json.dumps(["Expensive"]),
                "mixed",
            ),
        )

    return db_path


def insert_review(db_path, review_id, text):
    with database.connect(db_path) as db:
        db.execute(
            """
            INSERT INTO reviews (
                review_id, product_id, review_text,
                review_date, verified_purchase
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                review_id,
                "AUTH_TEST",
                text,
                "2026-10-01",
                1,
            ),
        )


def test_refresh_calculates_and_saves_scores(analysis_database):
    db_path = analysis_database

    insert_review(db_path, "R1", "Excellent sound quality and battery.")
    insert_review(db_path, "R2", "Excellent sound quality and battery.")
    insert_review(db_path, "R3", "Comfortable headphones for daily use.")
    insert_review(db_path, "R4", "Good value for the price.")

    updated = refresh_review_authenticity(
        db_path, "AUTH_TEST"
    )

    assert updated is True

    with database.connect(db_path) as db:
        row = db.execute(
            """
            SELECT trust_score, suspicious_review_percentage
            FROM analyses WHERE product_id = ?
            """,
            ("AUTH_TEST",),
        ).fetchone()

    assert row["trust_score"] == 50
    assert row["suspicious_review_percentage"] == 50


def test_refresh_preserves_other_analysis_fields(analysis_database):
    db_path = analysis_database
    insert_review(db_path, "R1", "Normal product review text.")

    refresh_review_authenticity(db_path, "AUTH_TEST")

    with database.connect(db_path) as db:
        row = db.execute(
            "SELECT * FROM analyses WHERE product_id = ?",
            ("AUTH_TEST",),
        ).fetchone()

    assert row["summary"] == "Original product summary."
    assert json.loads(row["pros_json"]) == ["Good sound"]
    assert json.loads(row["cons_json"]) == ["Expensive"]
    assert row["sentiment"] == "mixed"
    assert row["total_reviews"] == 245
    assert row["confidence"] == "high"


def test_no_reviews_preserves_existing_scores(analysis_database):
    db_path = analysis_database

    updated = refresh_review_authenticity(
        db_path, "AUTH_TEST"
    )

    assert updated is False

    with database.connect(db_path) as db:
        row = db.execute(
            """
            SELECT trust_score, suspicious_review_percentage
            FROM analyses WHERE product_id = ?
            """,
            ("AUTH_TEST",),
        ).fetchone()

    assert row["trust_score"] == 85
    assert row["suspicious_review_percentage"] == 15


def test_missing_analysis_returns_404(analysis_database):
    with pytest.raises(HTTPException) as error:
        refresh_review_authenticity(
            analysis_database, "UNKNOWN_PRODUCT"
        )

    assert error.value.status_code == 404


def test_api_returns_refreshed_scores(analysis_database):
    db_path = analysis_database

    insert_review(db_path, "R1", "Excellent sound quality and battery.")
    insert_review(db_path, "R2", "Excellent sound quality and battery.")

    refresh_review_authenticity(db_path, "AUTH_TEST")

    app = create_app(db_path=db_path)

    with TestClient(app) as client:
        response = client.get(
            "/api/products/AUTH_TEST/analysis"
        )

    assert response.status_code == 200
    assert response.json()["trustScore"] == 0
    assert response.json()["suspiciousReviewPercentage"] == 100
