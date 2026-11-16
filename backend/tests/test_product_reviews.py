import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import create_app
from backend.seed_reviews import seed_sample_reviews


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "reviews.sqlite3"
    seed_sample_reviews(path)
    with database.connect(path) as db:
        db.execute("INSERT INTO products (product_id, product_name) VALUES ('OTHER', 'Other product'), ('EMPTY', 'No reviews')")
        db.execute("""INSERT INTO reviews
            (review_id, product_id, review_text, rating, verified_purchase, source_url)
            VALUES ('other-review', 'OTHER', 'Only for the other product', 4.5, 1, 'https://example.com/review')""")
    with TestClient(create_app(path)) as client:
        yield client, path


def test_reviews_are_scoped_to_selected_id(catalog):
    client, _ = catalog
    response = client.get("/api/products/P12345/reviews")
    assert response.status_code == 200
    data = response.json()
    assert data["productId"] == "P12345"
    assert len(data["reviews"]) == 4
    assert {r["productId"] for r in data["reviews"]} == {"P12345"}
    assert {r["source"] for r in data["reviews"]} == {"Amazon", "Walmart"}
    assert data["reviews"][0]["text"] == "The product is decent, but I've seen better."
    assert all(r["title"] is None and r["verifiedPurchase"] is None for r in data["reviews"])
    other = client.get("/api/products/OTHER/reviews").json()
    assert other == {"productId": "OTHER", "reviews": [{
        "reviewId": "other-review", "productId": "OTHER", "reviewerName": None,
        "rating": 4.5, "title": None, "text": "Only for the other product", "date": None,
        "verifiedPurchase": True, "source": None, "sourceUrl": "https://example.com/review",
    }]}


def test_no_reviews_is_empty_success_not_missing_product(catalog):
    client, _ = catalog
    empty = client.get("/api/products/EMPTY/reviews")
    assert empty.status_code == 200
    assert empty.json() == {"productId": "EMPTY", "reviews": []}
    for product_id, expected_status in [
        ("MISSING", 404),
        ("' OR 1=1 --", 422),
    ]:
        missing = client.get(f"/api/products/{product_id}/reviews")

        assert missing.status_code == expected_status

        if expected_status == 404:
            assert "no longer available" in missing.json()["detail"]
        else:
            assert missing.json()["detail"][0]["type"] == "string_pattern_mismatch"


def test_database_failure_is_not_reported_as_no_reviews_and_can_recover(catalog):
    client, path = catalog
    with database.connect(path) as db:
        db.execute("ALTER TABLE reviews RENAME TO unavailable_reviews")
    response = client.get("/api/products/P12345/reviews")
    assert response.status_code == 503
    assert "Database unavailable" in response.json()["detail"]
    with database.connect(path) as db:
        db.execute("ALTER TABLE unavailable_reviews RENAME TO reviews")
    assert len(client.get("/api/products/P12345/reviews").json()["reviews"]) == 4


def test_seed_is_repeatable_and_preserves_existing_review_edits(catalog):
    client, path = catalog
    with database.connect(path) as db:
        db.execute("UPDATE reviews SET review_text = 'Existing edited review' WHERE review_id = 'P12345_Amazon_1'")
    seed_sample_reviews(path)
    reviews = client.get("/api/products/P12345/reviews").json()["reviews"]
    assert len(reviews) == 4
    assert any(r["text"] == "Existing edited review" for r in reviews)
    assert len(client.get("/api/products/OTHER/reviews").json()["reviews"]) == 1


def test_reading_never_creates_reviews_and_changes_survive_restart(catalog):
    client, path = catalog
    with database.connect(path) as db:
        db.execute("DELETE FROM reviews WHERE product_id = 'P12345'")
    assert client.get("/api/products/P12345/reviews").json()["reviews"] == []
    with TestClient(create_app(path)) as restarted:
        assert restarted.get("/api/products/P12345/reviews").json()["reviews"] == []


def test_deleted_product_is_unavailable(catalog):
    client, path = catalog
    with database.connect(path) as db:
        db.execute("DELETE FROM products WHERE product_id = 'P12345'")
    assert client.get("/api/products/P12345/reviews").status_code == 404


def test_samples_cannot_be_attached_to_non_demo_product(catalog):
    _, path = catalog
    with database.connect(path) as db:
        db.execute("UPDATE products SET is_demo = 0 WHERE product_id = 'P12345'")
        db.execute("DELETE FROM reviews WHERE product_id = 'P12345'")
    with pytest.raises(ValueError, match="non-demo"):
        seed_sample_reviews(path)
    with database.connect(path) as db:
        assert db.execute("SELECT count(*) FROM reviews WHERE product_id = 'P12345'").fetchone()[0] == 0
