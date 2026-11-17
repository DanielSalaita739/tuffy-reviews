
"""End-to-end tests for the Review Intelligence backend pipeline."""

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import create_app
from backend.review_analysis_refresh import refresh_review_analysis


def fake_classifier(texts, **kwargs):
    """Deterministic predictions without loading an NLP model."""

    def predict(text):
        text = text.lower()

        if any(word in text for word in ("terrible", "poor", "bad")):
            return {"label": "negative", "score": 0.95}

        if any(word in text for word in ("great", "excellent", "good")):
            return {"label": "positive", "score": 0.95}

        return {"label": "neutral", "score": 0.80}

    if isinstance(texts, str):
        return [predict(texts)]

    return [predict(text) for text in texts]


@pytest.fixture
def e2e_database(tmp_path):
    """Create an isolated product, reviews, and analysis record."""

    path = tmp_path / "review_intelligence_e2e.sqlite3"
    database.initialize(path)

    with database.connect(path) as db:
        db.execute(
            """
            INSERT INTO products (product_id, product_name, is_demo)
            VALUES (?, ?, ?)
            """,
            ("E2E-001", "E2E Test Headphones", 0),
        )

        db.execute(
            """
            INSERT INTO analyses (
                product_id, trust_score,
                suspicious_review_percentage,
                total_reviews, confidence, sentiment,
                summary, pros_json, cons_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "E2E-001", 85, 12, 3, "medium", None,
                "Original summary", '[]', '[]',
            ),
        )

        db.executemany(
            """
            INSERT INTO reviews (review_id, product_id, review_text)
            VALUES (?, ?, ?)
            """,
            [
                ("R1", "E2E-001", "Great sound quality."),
                ("R2", "E2E-001", "Excellent audio quality."),
                ("R3", "E2E-001", "Terrible battery life."),
            ],
        )

    return path


def test_complete_review_intelligence_pipeline(e2e_database):
    """Reviews should produce persisted insights served by the API."""

    updated = refresh_review_analysis(
        e2e_database,
        "E2E-001",
        classifier=fake_classifier,
    )

    assert updated is True

    with TestClient(create_app(e2e_database)) as client:
        response = client.get("/api/products/E2E-001/analysis")

    assert response.status_code == 200

    result = response.json()

    assert result["productId"] == "E2E-001"
    assert result["productName"] == "E2E Test Headphones"
    assert result["sentiment"] == "positive"

    assert "Good sound quality" in result["pros"]
    assert "Poor battery life" in result["cons"]

    assert "sound quality" in result["summary"].lower()
    assert "battery life" in result["summary"].lower()

    # The shared authenticity calculator replaces the old seeded metrics too.
    assert result["trustScore"] == 100
    assert result["suspiciousReviewPercentage"] == 0
    assert result["totalReviews"] == len(result["reviewResults"]) == 3
    assert {review["reviewId"] for review in result["reviewResults"]} == {"R1", "R2", "R3"}
    assert result["confidence"] == "low"
    assert result["isSample"] is False


def test_negative_reviews_generate_cons(e2e_database):
    """Negative customer feedback produces negative insights."""

    with database.connect(e2e_database) as db:
        db.execute(
            "DELETE FROM reviews WHERE product_id = ?",
            ("E2E-001",),
        )

        db.executemany(
            """
            INSERT INTO reviews (review_id, product_id, review_text)
            VALUES (?, ?, ?)
            """,
            [
                ("N1", "E2E-001", "Terrible battery life."),
                ("N2", "E2E-001", "Poor sound quality."),
            ],
        )

    refresh_review_analysis(
        e2e_database,
        "E2E-001",
        classifier=fake_classifier,
    )

    with TestClient(create_app(e2e_database)) as client:
        response = client.get("/api/products/E2E-001/analysis")

    assert response.status_code == 200

    result = response.json()

    assert result["sentiment"] == "negative"
    assert result["pros"] == []
    assert "Poor battery life" in result["cons"]
    assert "Poor sound quality" in result["cons"]


def test_neutral_reviews_do_not_invent_insights(e2e_database):
    """Neutral reviews should not produce unsupported strengths."""

    with database.connect(e2e_database) as db:
        db.execute(
            "DELETE FROM reviews WHERE product_id = ?",
            ("E2E-001",),
        )

        db.execute(
            """
            INSERT INTO reviews (review_id, product_id, review_text)
            VALUES (?, ?, ?)
            """,
            ("NEUTRAL-1", "E2E-001", "The package arrived yesterday."),
        )

    refresh_review_analysis(
        e2e_database,
        "E2E-001",
        classifier=fake_classifier,
    )

    with TestClient(create_app(e2e_database)) as client:
        response = client.get("/api/products/E2E-001/analysis")

    assert response.status_code == 200

    result = response.json()

    assert result["sentiment"] == "neutral"
    assert result["pros"] == []
    assert result["cons"] == []
    assert "enough specific" in result["summary"]


def test_nlp_failure_preserves_existing_api_analysis(e2e_database):
    """An NLP failure must not corrupt previously stored analysis."""

    def invalid_classifier(texts, **kwargs):
        return [
            {"label": "unknown", "score": 0.90}
            for _ in texts
        ]

    with pytest.raises(ValueError):
        refresh_review_analysis(
            e2e_database,
            "E2E-001",
            classifier=invalid_classifier,
        )

    with TestClient(create_app(e2e_database)) as client:
        response = client.get("/api/products/E2E-001/analysis")

    assert response.status_code == 200

    result = response.json()

    assert result["summary"] == "Original summary"
    assert result["sentiment"] is None
    assert result["pros"] == []
    assert result["cons"] == []
    assert result["trustScore"] == 85
