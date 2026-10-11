
"""Tests for pretrained review sentiment analysis."""

from backend.review_sentiment import (
    classify_review_sentiment,
    analyze_product_sentiment,
)


def fake_classifier(texts, **kwargs):
    """Simulate model predictions without downloading a model."""

    def predict(text):
        if "great" in text.lower():
            return {"label": "positive", "score": 0.95}

        if "terrible" in text.lower():
            return {"label": "negative", "score": 0.90}

        return {"label": "neutral", "score": 0.80}

    if isinstance(texts, str):
        return [predict(texts)]

    return [predict(text) for text in texts]


def test_positive_review():
    result = classify_review_sentiment(
        "Great product!",
        classifier=fake_classifier,
    )

    assert result["sentiment"] == "positive"
    assert result["confidence"] == 0.95


def test_negative_review():
    result = classify_review_sentiment(
        "Terrible product!",
        classifier=fake_classifier,
    )

    assert result["sentiment"] == "negative"


def test_neutral_review():
    result = classify_review_sentiment(
        "The package arrived yesterday.",
        classifier=fake_classifier,
    )

    assert result["sentiment"] == "neutral"


def test_empty_review():
    result = classify_review_sentiment(
        "",
        classifier=fake_classifier,
    )

    assert result["sentiment"] == "neutral"
    assert result["confidence"] == 0.0


def test_mixed_product_sentiment():
    reviews = [
        {"reviewId": "1", "text": "Great product!"},
        {"reviewId": "2", "text": "Terrible product!"},
    ]

    result = analyze_product_sentiment(
        reviews,
        classifier=fake_classifier,
    )

    assert result["sentiment"] == "mixed"
    assert result["totalAnalyzed"] == 2
    assert result["breakdown"]["positive"] == 1
    assert result["breakdown"]["negative"] == 1


def test_no_reviews():
    result = analyze_product_sentiment(
        [],
        classifier=fake_classifier,
    )

    assert result["sentiment"] is None
    assert result["totalAnalyzed"] == 0


def test_missing_review_text():
    reviews = [
        {"reviewId": "1", "text": ""},
        {"reviewId": "2", "text": "Great product!"},
    ]

    result = analyze_product_sentiment(
        reviews,
        classifier=fake_classifier,
    )

    assert result["totalAnalyzed"] == 1
    assert result["sentiment"] == "positive"


from unittest.mock import patch

from backend.review_sentiment import get_product_sentiment
from backend.product_reviews import ProductReview, ProductReviews


def test_product_sentiment_uses_stored_reviews():
    stored_reviews = ProductReviews(
        productId="product-001",
        reviews=[
            ProductReview(
                reviewId="review-001",
                productId="product-001",
                reviewerName="Customer A",
                rating=5.0,
                title="Great product",
                text="Great product!",
                date=None,
                verifiedPurchase=True,
                source="Test Retailer",
                sourceUrl=None,
            ),
            ProductReview(
                reviewId="review-002",
                productId="product-001",
                reviewerName="Customer B",
                rating=1.0,
                title="Terrible product",
                text="Terrible product!",
                date=None,
                verifiedPurchase=True,
                source="Test Retailer",
                sourceUrl=None,
            ),
        ],
    )

    with patch(
        "backend.review_sentiment.get_product_reviews",
        return_value=stored_reviews,
    ) as mock_get_reviews:
        result = get_product_sentiment(
            "test.sqlite3",
            "product-001",
            classifier=fake_classifier,
        )

    mock_get_reviews.assert_called_once_with(
        "test.sqlite3",
        "product-001",
    )

    assert result["sentiment"] == "mixed"
    assert result["totalAnalyzed"] == 2
    assert result["breakdown"]["positive"] == 1
    assert result["breakdown"]["negative"] == 1
    assert result["reviews"][0]["reviewId"] == "review-001"


def test_product_sentiment_with_real_sqlite(tmp_path):
    """Verify sentiment analysis reads reviews from SQLite."""

    from backend import database
    from backend.review_sentiment import get_product_sentiment

    db_path = tmp_path / "sentiment_test.sqlite3"

    database.initialize(db_path)

    with database.connect(db_path) as db:
        db.execute(
            """
            INSERT INTO products
                (product_id, product_name, is_demo)
            VALUES (?, ?, ?)
            """,
            ("product-001", "Test Headphones", 1),
        )

        db.executemany(
            """
            INSERT INTO reviews
                (review_id, product_id, review_text)
            VALUES (?, ?, ?)
            """,
            [
                ("review-001", "product-001", "Great product!"),
                ("review-002", "product-001", "Terrible product!"),
            ],
        )

    result = get_product_sentiment(
        db_path,
        "product-001",
        classifier=fake_classifier,
    )

    assert result["sentiment"] == "mixed"
    assert result["totalAnalyzed"] == 2
    assert result["breakdown"]["positive"] == 1
    assert result["breakdown"]["negative"] == 1
    assert len(result["reviews"]) == 2


def test_product_sentiment_missing_product(tmp_path):
    """An unknown product should return HTTP 404."""

    import pytest
    from fastapi import HTTPException

    from backend import database
    from backend.review_sentiment import get_product_sentiment

    db_path = tmp_path / "missing_product.sqlite3"

    database.initialize(db_path)

    with pytest.raises(HTTPException) as error:
        get_product_sentiment(
            db_path,
            "nonexistent-product",
            classifier=fake_classifier,
        )

    assert error.value.status_code == 404
