
"""Tests for database-backed review aggregation."""

from backend.database import connect, initialize
from backend.review_statistics import get_review_statistics


def test_stored_reviews_are_aggregated(tmp_path):
    db_path = tmp_path / "reviews.sqlite3"
    initialize(db_path)

    with connect(db_path) as db:
        db.execute(
            """
            INSERT INTO products
                (product_id, product_name)
            VALUES (?, ?)
            """,
            ("TEST123", "Test Product"),
        )

        reviews = [
            ("R1", 5.0),
            ("R2", 4.0),
            ("R3", 3.0),
            ("R4", 2.0),
        ]

        db.executemany(
            """
            INSERT INTO reviews
                (review_id, product_id, rating, review_text)
            VALUES (?, 'TEST123', ?, 'Test review')
            """,
            reviews,
        )

    result = get_review_statistics(db_path, "TEST123")

    assert result["total_reviews"] == 4
    assert result["average_rating"] == 3.5
    assert result["rating_distribution"] == {
        "5_star": 1,
        "4_star": 1,
        "3_star": 1,
        "2_star": 1,
        "1_star": 0,
    }


def test_product_without_reviews(tmp_path):
    db_path = tmp_path / "empty.sqlite3"
    initialize(db_path)

    with connect(db_path) as db:
        db.execute(
            """
            INSERT INTO products
                (product_id, product_name)
            VALUES (?, ?)
            """,
            ("EMPTY", "Empty Product"),
        )

    result = get_review_statistics(db_path, "EMPTY")

    assert result["total_reviews"] == 0
    assert result["average_rating"] == 0
    assert all(
        count == 0
        for count in result["rating_distribution"].values()
    )


from fastapi.testclient import TestClient
from backend.main import create_app


def test_review_statistics_api(tmp_path):
    db_path = tmp_path / "api_statistics.sqlite3"
    initialize(db_path)

    with connect(db_path) as db:
        db.execute(
            """
            INSERT INTO products (product_id, product_name)
            VALUES (?, ?)
            """,
            ("TEST123", "Test Product"),
        )

        db.executemany(
            """
            INSERT INTO reviews
                (review_id, product_id, rating, review_text)
            VALUES (?, 'TEST123', ?, 'Test review')
            """,
            [
                ("R1", 5.0),
                ("R2", 4.0),
                ("R3", 3.0),
                ("R4", 2.0),
            ],
        )

    with TestClient(create_app(db_path)) as client:
        response = client.get(
            "/api/products/TEST123/review-statistics"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["total_reviews"] == 4
    assert data["average_rating"] == 3.5
    assert data["rating_distribution"] == {
        "5_star": 1,
        "4_star": 1,
        "3_star": 1,
        "2_star": 1,
        "1_star": 0,
    }


def test_review_statistics_missing_product(tmp_path):
    db_path = tmp_path / "missing_statistics.sqlite3"

    with TestClient(create_app(db_path)) as client:
        response = client.get(
            "/api/products/DOES_NOT_EXIST/review-statistics"
        )

    assert response.status_code == 404
