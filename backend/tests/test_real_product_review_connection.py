"""Synthetic teammate outputs in a temporary database, never real customer reviews."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.database import connect
from backend.import_product import save_real_product
from backend.main import create_app
from backend.seed_reviews import seed_sample_reviews
from backend.seed_analysis import seed_sample_analysis


def test_saved_page_search_reviews_and_analysis_share_one_product_id(tmp_path):
    path = tmp_path / "handoff.sqlite3"
    snapshot = json.loads((Path(__file__).resolve().parents[1] / "real_products/logitech-m185-walmart.json").read_text())
    real = save_real_product(path, snapshot)
    product_id = real["product_id"]
    other = save_real_product(path, {"product_name": "Controlled second product", "product_url": "https://example.com/second"})
    seed_sample_reviews(path)
    seed_sample_analysis(path)
    with connect(path) as db:
        for index in range(2):
            db.execute("""INSERT INTO reviews (review_id, product_id, review_text, source_retailer)
                       VALUES (?, ?, ?, 'Controlled fixture')""", (f"CONTROLLED-{index}", product_id, f"Synthetic review {index}"))
        db.execute("""INSERT INTO reviews (review_id, product_id, review_text)
                   VALUES ('OTHER', ?, 'Other product only')""", (other["product_id"],))
        db.execute("""INSERT INTO analyses (product_id, trust_score, suspicious_review_percentage,
                   total_reviews, confidence, sentiment, summary, pros_json, cons_json)
                   VALUES (?, 60, 20, 1, 'low', 'mixed', 'Controlled analysis', '["Test pro"]', '["Test con"]')""", (product_id,))

    with TestClient(create_app(path)) as client:
        for query in ["Logitech M185", "https://walmart.com/ip/16207314?utm_source=test"]:
            selected = client.get("/api/products", params={"q": query}).json()[0]
            assert selected["productId"] == product_id
            assert selected["isDemo"] is False
            reviews = client.get(f"/api/products/{product_id}/reviews").json()
            analysis = client.get(f"/api/products/{product_id}/analysis").json()
            assert reviews["productId"] == analysis["productId"] == product_id
            assert len(reviews["reviews"]) == 2
            assert all(r["productId"] == product_id and r["text"].startswith("Synthetic") for r in reviews["reviews"])
            assert analysis["totalReviews"] == 1  # Count remains the teammate's supplied value.
            assert analysis["summary"] == "Controlled analysis"
            assert analysis["sentiment"] == "mixed"
            assert analysis["confidence"] == "low"
            assert analysis["pros"] == ["Test pro"]
            assert analysis["cons"] == ["Test con"]
            assert analysis["isSample"] is False

        assert client.get(f"/api/products/{other['product_id']}/reviews").json()["reviews"][0]["text"] == "Other product only"
        assert client.get(f"/api/products/{other['product_id']}/analysis").status_code == 404
        assert client.get("/api/products/P12345/analysis").json()["isSample"] is True
        with connect(path) as db:
            db.execute("DELETE FROM reviews WHERE product_id=?", (product_id,))
        assert client.get(f"/api/products/{product_id}/reviews").json()["reviews"] == []
        assert client.get(f"/api/products/{product_id}/analysis").json()["totalReviews"] == 1
        with connect(path) as db:
            db.execute("DELETE FROM analyses WHERE product_id=?", (product_id,))
        assert client.get(f"/api/products/{product_id}/analysis").status_code == 404
