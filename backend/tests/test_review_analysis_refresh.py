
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


def test_refresh_recalculates_metrics_with_existing_authenticity_logic(analysis_db):
    """All results must describe the current reviews using the shared calculator."""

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

    from backend.product_reviews import get_product_reviews
    from backend.review_authenticity import calculate_authenticity
    expected = calculate_authenticity(get_product_reviews(analysis_db, "HEADPHONES").reviews)
    assert row["trust_score"] == expected["trustScore"]
    assert row["suspicious_review_percentage"] == expected["suspiciousReviewPercentage"]
    assert row["total_reviews"] == 3
    assert row["confidence"] == "low"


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

    assert result["totalReviews"] == len(result["reviewResults"]) == 3
    assert result["trustScore"] == 100 - result["suspiciousReviewPercentage"]
    assert result["confidence"] == "low"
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


def test_added_and_removed_reviews_refresh_counts_confidence_and_explanations(analysis_db):
    refresh_review_analysis(analysis_db, 'HEADPHONES', classifier=fake_classifier)
    with database.connect(analysis_db) as db:
        db.execute("INSERT INTO products(product_id,product_name) VALUES ('OTHER','Other')")
        db.executemany(
            'INSERT INTO reviews(review_id,product_id,review_text) VALUES (?,?,?)',
            [('R4','HEADPHONES','Terrible comfort.'),
             ('R5','HEADPHONES','Excellent performance.'),
             ('OTHER-R','OTHER','Other review')],
        )
    assert refresh_review_analysis(analysis_db, 'HEADPHONES', classifier=fake_classifier)
    with TestClient(create_app(analysis_db)) as client:
        data = client.get('/api/products/HEADPHONES/analysis').json()
        assert data['totalReviews'] == len(data['reviewResults']) == 5
        assert {r['reviewId'] for r in data['reviewResults']} == {'R1','R2','R3','R4','R5'}
        assert data['confidence'] == 'medium'
        assert 'Uncomfortable to use' in data['cons']
        assert 'Good performance' in data['pros']
        assert client.get('/api/products/OTHER/analysis').status_code == 404
        with database.connect(analysis_db) as db:
            db.execute("DELETE FROM reviews WHERE review_id IN ('R4','R5')")
        assert refresh_review_analysis(analysis_db, 'HEADPHONES', classifier=fake_classifier)
        data = client.get('/api/products/HEADPHONES/analysis').json()
        assert data['totalReviews'] == len(data['reviewResults']) == 3
        assert data['confidence'] == 'low'
        assert {r['reviewId'] for r in data['reviewResults']} == {'R1','R2','R3'}
        assert 'Uncomfortable to use' not in data['cons']
        assert 'Good performance' not in data['pros']


def test_explanation_save_failure_rolls_back_entire_refresh(analysis_db):
    import sqlite3
    refresh_review_analysis(analysis_db, 'HEADPHONES', classifier=fake_classifier)
    with database.connect(analysis_db) as db:
        before_analysis = dict(db.execute('SELECT * FROM analyses').fetchone())
        before_explanations = dict(db.execute('SELECT * FROM review_authenticity_explanations').fetchone())
        db.execute("INSERT INTO reviews(review_id,product_id,review_text) VALUES ('R4','HEADPHONES','Terrible comfort.')")
        db.execute('''CREATE TRIGGER fail_explanation_update BEFORE UPDATE ON review_authenticity_explanations
                      BEGIN SELECT RAISE(ABORT, 'Controlled write failure'); END''')
    with pytest.raises(sqlite3.IntegrityError, match='Controlled write failure'):
        refresh_review_analysis(analysis_db, 'HEADPHONES', classifier=fake_classifier)
    with database.connect(analysis_db) as db:
        assert dict(db.execute('SELECT * FROM analyses').fetchone()) == before_analysis
        assert dict(db.execute('SELECT * FROM review_authenticity_explanations').fetchone()) == before_explanations
