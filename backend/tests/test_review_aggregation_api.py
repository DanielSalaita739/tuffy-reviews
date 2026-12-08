
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.database import connect


def test_review_aggregation_demo_api(tmp_path):
    app = create_app(tmp_path / "test.db")

    with TestClient(app) as client:
        response = client.get("/api/review-aggregation/demo")

    assert response.status_code == 200

    data = response.json()

    assert data["product_id"] == "12345"
    assert len(data["reviews"]) == 4
    assert data["aggregation"]["total_reviews"] == 4
    assert data["aggregation"]["average_rating"] == 3.5

    assert {review["source"] for review in data["reviews"]} == {
        "Amazon",
        "Walmart",
    }


# SCRUM-236: Database-backed aggregation integration tests


def test_saved_review_statistics_with_fractional_ratings(tmp_path):
    """Verify fractional ratings and unrated reviews through the API."""

    path = tmp_path / "fractional_reviews.sqlite3"

    with TestClient(create_app(path)) as client:
        with connect(path) as db:
            db.execute(
                """
                INSERT INTO products (product_id, product_name)
                VALUES (?, ?)
                """,
                ("SCRUM236", "Aggregation Test Product"),
            )

            db.executemany(
                """
                INSERT INTO reviews
                    (review_id, product_id, review_text, rating)
                VALUES (?, ?, ?, ?)
                """,
                [
                    ("R1", "SCRUM236", "Excellent", 5),
                    ("R2", "SCRUM236", "Good", 4.0),
                    ("R3", "SCRUM236", "Very good", 4.5),
                    ("R4", "SCRUM236", "Average", 3),
                    ("R5", "SCRUM236", "Unrated review", None),
                ],
            )

        response = client.get(
            "/api/products/SCRUM236/review-statistics"
        )

        assert response.status_code == 200

        result = response.json()

        # Total includes the unrated review.
        assert result["total_reviews"] == 5

        # Average and distribution include only rated reviews.
        assert result["average_rating"] == 4.12

        assert result["rating_distribution"] == {
            "5_star": 2,
            "4_star": 1,
            "3_star": 1,
            "2_star": 0,
            "1_star": 0,
        }

        assert sum(result["rating_distribution"].values()) == 4


def test_saved_review_statistics_without_ratings(tmp_path):
    """Verify that unrated reviews do not corrupt rating statistics."""

    path = tmp_path / "unrated_reviews.sqlite3"

    with TestClient(create_app(path)) as client:
        with connect(path) as db:
            db.execute(
                """
                INSERT INTO products (product_id, product_name)
                VALUES (?, ?)
                """,
                ("UNRATED", "Unrated Product"),
            )

            db.execute(
                """
                INSERT INTO reviews
                    (review_id, product_id, review_text, rating)
                VALUES (?, ?, ?, ?)
                """,
                ("R1", "UNRATED", "No rating provided", None),
            )

        response = client.get(
            "/api/products/UNRATED/review-statistics"
        )

        assert response.status_code == 200

        result = response.json()

        assert result["total_reviews"] == 1
        assert result["average_rating"] == 0
        assert sum(result["rating_distribution"].values()) == 0


def test_demo_rating_distribution_remains_consistent(tmp_path):
    """Ensure the inherited demonstration remains functional."""

    with TestClient(
        create_app(tmp_path / "demo.sqlite3")
    ) as client:
        response = client.get("/api/review-aggregation/demo")

        assert response.status_code == 200

        result = response.json()["aggregation"]

        assert result["total_reviews"] == 4
        assert result["average_rating"] == 3.5

        assert result["rating_distribution"] == {
            "5_star": 1,
            "4_star": 1,
            "3_star": 1,
            "2_star": 1,
            "1_star": 0,
        }

        assert sum(result["rating_distribution"].values()) == 4
