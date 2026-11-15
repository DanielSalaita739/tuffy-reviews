
"""Tests for generated Review Intelligence integration."""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend import database
from backend.main import create_app
from backend.review_analysis_refresh import refresh_review_analysis


def fake_classifier(texts, **kwargs):
    """Return predictable sentiment classifications."""

    def predict(text):
        text = text.lower()

        if "terrible" in text or "poor" in text:
            return {"label": "negative", "score": 0.95}

        if "great" in text or "excellent" in text:
            return {"label": "positive", "score": 0.95}

        return {"label": "neutral", "score": 0.80}

    if isinstance(texts, str):
        return [predict(texts)]

    return [predict(text) for text in texts]


@pytest.fixture
def analysis_db(tmp_path):
    """Create a real SQLite database with existing analysis."""

    path = tmp_path / "review_refresh.sqlite3"
    database.initialize(path)

    with database.connect(path) as db:
        db.execute(
            """
            INSERT INTO products
                (product_id, product_name, is_demo)
            VALUES (?, ?, ?)
            """,
            ("HEADPHONES", "Test Headphones", 0),
        )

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
            """,
            (
                "HEADPHONES",
                85,
                12,
                3,
                "medium",
                None,
                "Original summary",
                '["Original pro"]',
                '["Original con"]',
            ),
        )

        db.executemany(
            """
            INSERT INTO reviews
                (review_id, product_id, review_text)
            VALUES (?, ?, ?)
            """,
            [
                ("R1", "HEADPHONES", "Great sound quality."),
                ("R2", "HEADPHONES", "Excellent audio quality."),
                ("R3", "HEADPHONES", "Terrible battery life."),
            ],
        )

    return path


def test_refresh_updates_generated_insights(analysis_db):
    """Generated insights should replace stored placeholders."""

    updated = refresh_review_analysis(
        analysis_db,
        "HEADPHONES",
        classifier=fake_classifier,
    )

    assert updated is True

    with database.connect(analysis_db) as db:
        row = db.execute(
            "SELECT * FROM analyses WHERE product_id = ?",
            ("HEADPHONES",),
        ).fetchone()

    assert row["sentiment"] == "positive"
    assert "sound quality" in row["summary"].lower()
    assert "Good sound quality" in row["pros_json"]
    assert "Poor battery life" in row["cons_json"]


def test_refresh_preserves_existing_metrics(analysis_db):
    """NLP refresh must not overwrite teammate-owned metrics."""

    refresh_review_analysis(
        analysis_db,
        "HEADPHONES",
        classifier=fake_classifier,
    )

    with database.connect(analysis_db) as db:
        row = db.execute(
            """
            SELECT trust_score,
                   suspicious_review_percentage,
                   total_reviews,
                   confidence
            FROM analyses
            WHERE product_id = ?
            """,
            ("HEADPHONES",),
        ).fetchone()

    assert row["trust_score"] == 85
    assert row["suspicious_review_percentage"] == 12
    assert row["total_reviews"] == 3
    assert row["confidence"] == "medium"


def test_refresh_missing_analysis_returns_404(analysis_db):
    """Unknown analysis records must not be created implicitly."""

    with pytest.raises(HTTPException) as error:
        refresh_review_analysis(
            analysis_db,
            "UNKNOWN",
            classifier=fake_classifier,
        )

    assert error.value.status_code == 404


def test_refresh_without_reviews_preserves_analysis(analysis_db):
    """Do not overwrite analysis when no reviews are available."""

    with database.connect(analysis_db) as db:
        db.execute(
            "DELETE FROM reviews WHERE product_id = ?",
            ("HEADPHONES",),
        )

    updated = refresh_review_analysis(
        analysis_db,
        "HEADPHONES",
        classifier=fake_classifier,
    )

    assert updated is False

    with database.connect(analysis_db) as db:
        row = db.execute(
            "SELECT summary FROM analyses WHERE product_id = ?",
            ("HEADPHONES",),
        ).fetchone()

    assert row["summary"] == "Original summary"


def test_api_returns_refreshed_analysis(analysis_db):
    """Existing API should return newly generated stored insights."""

    refresh_review_analysis(
        analysis_db,
        "HEADPHONES",
        classifier=fake_classifier,
    )

    with TestClient(create_app(analysis_db)) as client:
        response = client.get(
            "/api/products/HEADPHONES/analysis"
        )

    assert response.status_code == 200

    result = response.json()

    assert result["productId"] == "HEADPHONES"
    assert result["sentiment"] == "positive"
    assert "Good sound quality" in result["pros"]
    assert "Poor battery life" in result["cons"]

    assert result["trustScore"] == 85
    assert result["suspiciousReviewPercentage"] == 12
    assert result["confidence"] == "medium"
    assert result["isSample"] is False


def test_invalid_nlp_prediction_preserves_analysis(analysis_db):
    """Invalid NLP output must not overwrite existing analysis."""

    def invalid_classifier(texts, **kwargs):
        return [
            {"label": "unknown", "score": 0.90}
            for _ in texts
        ]

    with pytest.raises(ValueError):
        refresh_review_analysis(
            analysis_db,
            "HEADPHONES",
            classifier=invalid_classifier,
        )

    with database.connect(analysis_db) as db:
        row = db.execute(
            """
            SELECT sentiment, summary, pros_json, cons_json
            FROM analyses
            WHERE product_id = ?
            """,
            ("HEADPHONES",),
        ).fetchone()

    assert row["sentiment"] is None
    assert row["summary"] == "Original summary"
    assert row["pros_json"] == '["Original pro"]'
    assert row["cons_json"] == '["Original con"]'


from backend.review_analysis_refresh import build_review_summary


@pytest.mark.parametrize(
    "sentiment,expected",
    [
        ("positive", "generally positive"),
        ("negative", "generally negative"),
        ("mixed", "both positive and negative"),
        ("neutral", "do not provide enough specific"),
    ],
)
def test_summary_without_specific_aspects(sentiment, expected):
    """General reviews should receive an accurate fallback summary."""

    summary = build_review_summary(
        sentiment,
        pros=[],
        cons=[],
    )

    assert expected in summary


def test_summary_with_specific_aspects():
    """Specific feedback should appear in the generated summary."""

    summary = build_review_summary(
        "mixed",
        pros=["Good sound quality"],
        cons=["Poor battery life"],
    )

    assert "good sound quality" in summary.lower()
    assert "poor battery life" in summary.lower()


def test_explicit_creation_connects_saved_reviews_to_analysis_api(analysis_db):
    from backend.review_authenticity import calculate_authenticity
    from backend.product_reviews import get_product_reviews
    with database.connect(analysis_db) as db:
        db.execute("DELETE FROM analyses WHERE product_id = 'HEADPHONES'")
    with TestClient(create_app(analysis_db)) as client:
        assert client.get('/api/products/HEADPHONES/analysis').status_code == 404
        assert len(client.get('/api/products/HEADPHONES/reviews').json()['reviews']) == 3
        assert refresh_review_analysis(analysis_db, 'HEADPHONES',
            classifier=fake_classifier, create_missing=True)
        result = client.get('/api/products/HEADPHONES/analysis')
        assert result.status_code == 200
        data = result.json()
        metrics = calculate_authenticity(get_product_reviews(analysis_db, 'HEADPHONES').reviews)
        for field in ('trustScore', 'suspiciousReviewPercentage', 'totalReviews',
                      'confidence', 'confidenceExplanation', 'trustScoreBreakdown', 'reviewResults'):
            assert data[field] == metrics[field]
        assert data['isSample'] is False
        assert 'Good sound quality' in data['pros']
        assert client.get('/api/products/OTHER/analysis').status_code == 404


@pytest.mark.parametrize('failure', ['no_reviews', 'nlp_error'])
def test_creation_never_saves_fake_or_partial_analysis(analysis_db, failure):
    with database.connect(analysis_db) as db:
        db.execute("DELETE FROM analyses WHERE product_id = 'HEADPHONES'")
        if failure == 'no_reviews':
            db.execute("DELETE FROM reviews")
    def broken_classifier(*args, **kwargs):
        raise RuntimeError('Model unavailable')
    if failure == 'nlp_error':
        with pytest.raises(RuntimeError, match='Model unavailable'):
            refresh_review_analysis(analysis_db, 'HEADPHONES',
                classifier=broken_classifier, create_missing=True)
    else:
        assert refresh_review_analysis(analysis_db, 'HEADPHONES',
            classifier=broken_classifier, create_missing=True) is False
    with database.connect(analysis_db) as db:
        assert db.execute('SELECT COUNT(*) FROM analyses').fetchone()[0] == 0
        assert db.execute('SELECT COUNT(*) FROM review_authenticity_explanations').fetchone()[0] == 0


def test_creation_requires_known_product(analysis_db):
    with pytest.raises(HTTPException) as error:
        refresh_review_analysis(analysis_db, 'UNKNOWN',
            classifier=fake_classifier, create_missing=True)
    assert error.value.status_code == 404
