from fastapi.testclient import TestClient

from backend.main import create_app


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