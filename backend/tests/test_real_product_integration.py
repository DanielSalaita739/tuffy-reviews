"""Import -> SQLite -> search/details/reviews/analysis, without a live website.

Product details come from the committed source snapshot. Reviews and analysis
below are synthetic teammate outputs, only written to pytest's temporary DB.
"""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.database import connect
from backend.import_product import save_real_product
from backend.main import create_app

SOURCE = Path(__file__).resolve().parents[1] / "real_products/logitech-m185-walmart.json"


@pytest.fixture
def linked_catalog(tmp_path):
    path = tmp_path / "integration.sqlite3"
    snapshot = json.loads(SOURCE.read_text())
    mouse = save_real_product(path, snapshot)
    other = save_real_product(path, {
        "product_name": "Controlled second product",
        "product_url": "https://example.com/second",
    })
    with connect(path) as db:
        for label, product in (("mouse", mouse), ("other", other)):
            db.execute(
                """INSERT INTO reviews (review_id, product_id, review_text, source_retailer)
                   VALUES (?, ?, ?, 'Synthetic fixture')""",
                (f"fixture-{label}", product["product_id"], f"Synthetic {label} review"),
            )
            db.execute(
                """INSERT INTO analyses (product_id, trust_score,
                   suspicious_review_percentage, total_reviews, confidence,
                   sentiment, summary, pros_json, cons_json)
                   VALUES (?, 60, 20, 1, 'low', 'mixed', ?, '[]', '[]')""",
                (product["product_id"], f"Synthetic {label} analysis"),
            )
    return path, snapshot, mouse["product_id"], other["product_id"]


def read_dashboard(client, product_id):
    results = {}
    for section, suffix in (("product", ""), ("reviews", "/reviews"), ("analysis", "/analysis")):
        response = client.get(f"/api/products/{product_id}{suffix}")
        assert response.status_code == 200, response.text
        results[section] = response.json()
        assert results[section]["productId"] == product_id
    return results


def test_reimport_preserves_dashboard_connections_after_restart(linked_catalog):
    path, snapshot, product_id, other_id = linked_catalog
    with TestClient(create_app(path)) as client:
        before = read_dashboard(client, product_id)
        other_before = read_dashboard(client, other_id)
        assert before["reviews"]["reviews"][0]["text"] == "Synthetic mouse review"
        assert before["analysis"]["summary"] == "Synthetic mouse analysis"

    # A changed name/price and tracking link still identify the original record.
    updated = {**snapshot, "product_name": "Logitech M185 updated fixture", "price": 10.0,
               "product_url": snapshot["product_url"] + "?utm_source=integration#reviews"}
    for _ in range(2):
        assert save_real_product(path, updated)["product_id"] == product_id

    with TestClient(create_app(path)) as client:
        after = read_dashboard(client, product_id)
        assert after["product"]["productName"] == updated["product_name"]
        assert after["product"]["price"] == 10.0
        assert after["product"]["isDemo"] is False
        assert after["reviews"] == before["reviews"]
        assert after["analysis"] == {**before["analysis"], "productName": updated["product_name"]}
        assert after["analysis"]["isSample"] is False
        for query in ("Logitech M185", snapshot["product_url"],
                      "https://walmart.com/ip/16207314?utm_source=test"):
            response = client.get("/api/products", params={"q": query})
            assert response.status_code == 200
            assert response.json() == [after["product"]]
        assert read_dashboard(client, other_id) == other_before
    with connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 2
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.mark.parametrize("invalid_fields", [{"product_name": ""}, {"price": -1.0}])
def test_rejected_reimport_keeps_existing_dashboard_data(linked_catalog, invalid_fields):
    path, snapshot, product_id, other_id = linked_catalog
    with TestClient(create_app(path)) as client:
        before = {key: read_dashboard(client, key) for key in (product_id, other_id)}
        with pytest.raises(ValidationError):
            save_real_product(path, {**snapshot, **invalid_fields})
        for key in (product_id, other_id):
            assert read_dashboard(client, key) == before[key]
        response = client.get("/api/products", params={"q": snapshot["product_url"]})
        assert response.status_code == 200
        assert response.json() == [before[product_id]["product"]]


@pytest.mark.parametrize("broken_table,failed_section,working_section", [
    ("reviews", "reviews", "analysis"),
    ("analyses", "analysis", "reviews"),
])
def test_storage_failure_does_not_hide_other_dashboard_section(
    linked_catalog, broken_table, failed_section, working_section
):
    path, _, product_id, _ = linked_catalog
    with TestClient(create_app(path)) as client:
        before = read_dashboard(client, product_id)
        # Deliberately break only this test's temporary DB, after app startup.
        with connect(path) as db:
            db.execute(f"DROP TABLE {broken_table}")
        response = client.get(f"/api/products/{product_id}/{failed_section}")
        assert response.status_code == 503
        assert "Database unavailable" in response.json()["detail"]
        response = client.get(f"/api/products/{product_id}/{working_section}")
        assert response.status_code == 200
        assert response.json() == before[working_section]
        assert client.get(f"/api/products/{product_id}").json() == before["product"]
