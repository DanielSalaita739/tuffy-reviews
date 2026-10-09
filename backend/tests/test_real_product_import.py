"""Controlled source snapshots: no live website or production database is used."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.database import connect, initialize
from backend.import_product import save_real_product
from backend.main import create_app
from backend.seed_product import seed_sample_product

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def snapshot():
    return {
        "product_name": "Source Headphones", "brand": "Source Brand",
        "retailer": "Source Store", "product_url": "https://shop.example/items/headphones?id=42",
        "image_path": "https://images.example/headphones.jpg?size=large",
        "price": 59.99, "currency": "USD", "rating": 4.2,
    }


def test_import_persists_and_existing_api_finds_source_data(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    sample = seed_sample_product(path)
    saved = save_real_product(path, snapshot)
    assert saved["product_id"] != sample["product_id"]
    assert saved["is_demo"] == 0
    for field, value in snapshot.items():
        assert saved[field] == value

    # Reopen the API twice to verify storage rather than in-memory state.
    for _ in range(2):
        with TestClient(create_app(path)) as client:
            expected = {
                "productId": saved["product_id"], "productName": snapshot["product_name"],
                "brand": snapshot["brand"], "retailer": snapshot["retailer"],
                "productUrl": snapshot["product_url"], "image": snapshot["image_path"],
                "price": 59.99, "currency": "USD", "rating": 4.2, "isDemo": False,
            }
            for query in ["Source Headphones", snapshot["product_url"],
                          "http://www.SHOP.example/items/headphones/?utm_source=demo&id=42#reviews"]:
                response = client.get("/api/products", params={"q": query})
                assert response.status_code == 200
                assert response.json() == [expected]
            assert client.get(f"/api/products/{saved['product_id']}").json() == expected
            assert client.get("/api/products/P12345").json()["isDemo"] is True
            assert client.get(f"/api/products/{saved['product_id']}/analysis").status_code == 404


def test_repeat_import_updates_without_losing_linked_data(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    first = save_real_product(path, snapshot)
    product_id = first["product_id"]
    with connect(path) as db:
        db.execute("INSERT INTO reviews (review_id, product_id, review_text) VALUES ('R1', ?, 'Keep review')", (product_id,))
        db.execute("""INSERT INTO analyses (product_id, trust_score, suspicious_review_percentage,
                   total_reviews, confidence, summary, pros_json, cons_json)
                   VALUES (?, 80, 10, 1, 'low', 'Keep analysis', '[]', '[]')""", (product_id,))
        db.execute("""INSERT INTO price_records (id, product_id, retailer_id, price, currency, captured_at)
                   VALUES ('PRICE1', ?, 'STORE', 59.99, 'USD', '2026-10-01')""", (product_id,))
        before = {table: [dict(row) for row in db.execute(f"SELECT * FROM {table}")]
                  for table in ("reviews", "analyses", "price_records")}

    updated = save_real_product(path, {
        **snapshot, "product_name": "Updated Headphones", "price": 49.99,
        "product_url": "https://www.shop.example/items/headphones/?id=42&utm_campaign=sale&tag=ad",
    })
    assert updated["product_id"] == product_id
    assert updated["product_name"] == "Updated Headphones"
    assert updated["price"] == 49.99
    assert save_real_product(path, {**snapshot, "price": None})["product_id"] == product_id
    with connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 1
        assert db.execute("SELECT price FROM products").fetchone()[0] is None
        for table, records in before.items():
            assert [dict(row) for row in db.execute(f"SELECT * FROM {table}")] == records
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_missing_optional_values_clear_previous_snapshot(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    first = save_real_product(path, snapshot)
    minimal = {
        "product_name": " Source Headphones ", "product_url": snapshot["product_url"],
        "brand": "  ", "retailer": "", "image_path": "", "currency": "  ",
    }
    saved = save_real_product(path, minimal)
    assert saved["product_id"] == first["product_id"]
    assert saved["product_name"] == "Source Headphones"
    for field in ("brand", "retailer", "image_path", "currency", "price", "rating"):
        assert saved[field] is None


@pytest.mark.parametrize("url", [
    "https://shop.example/items/headphones?id=43",  # A different variant.
    "https://other.example/items/headphones?id=42",  # A different source.
    "https://shop.example/items/other?id=42",  # A different product path.
])
def test_same_name_does_not_merge_distinct_source_products(tmp_path, snapshot, url):
    path = tmp_path / "catalog.sqlite3"
    first = save_real_product(path, snapshot)
    second = save_real_product(path, {**snapshot, "product_url": url})
    assert second["product_id"] != first["product_id"]
    with connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 2


def test_existing_real_product_keeps_its_teammate_assigned_id(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    initialize(path)
    with connect(path) as db:
        db.execute("""INSERT INTO products (product_id, product_name, product_url, is_demo)
                   VALUES ('TEAM-42', 'Earlier name', ?, 0)""", (snapshot["product_url"],))
    assert save_real_product(path, snapshot)["product_id"] == "TEAM-42"


def test_new_teammate_databases_agree_on_product_identity(tmp_path, snapshot):
    first = save_real_product(tmp_path / "allen.sqlite3", snapshot)
    second = save_real_product(tmp_path / "teammate.sqlite3", {
        **snapshot, "product_url": "http://www.SHOP.example/items/headphones/?utm_source=demo&id=42#reviews",
    })
    assert second["product_id"] == first["product_id"]


def test_import_does_not_convert_sample_into_real_data(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    sample = seed_sample_product(path)
    with pytest.raises(ValueError, match="sample product"):
        save_real_product(path, {**snapshot, "product_url": sample["product_url"]})
    with connect(path) as db:
        assert [dict(row) for row in db.execute("SELECT * FROM products")] == [sample]


def test_ambiguous_existing_urls_are_not_silently_merged(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    first = save_real_product(path, snapshot)
    with connect(path) as db:
        db.execute("""INSERT INTO products (product_id, product_name, product_url, is_demo)
                   VALUES ('OTHER', 'Another existing record', ?, 0)""", (snapshot["product_url"],))
    with pytest.raises(ValueError, match="Multiple saved products"):
        save_real_product(path, {**snapshot, "price": 1})
    with connect(path) as db:
        assert dict(db.execute("SELECT * FROM products WHERE product_id = ?", (first["product_id"],)).fetchone()) == first
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 2


@pytest.mark.parametrize("field,value", [
    ("product_name", "  "), ("product_url", ""), ("product_url", "shop.example/item/42"),
    ("product_url", "javascript:alert(1)"), ("product_url", "https://"),
    ("product_url", "https://user:password@shop.example/item/42"),
    ("product_url", "https://shop.example:bad/item"), ("product_url", "https://shop.example/a\nb"),
    ("product_url", "https://shop.example/" + "a" * 500),
    ("price", -1), ("price", True), ("price", float("inf")), ("price", float("nan")),
    ("rating", -0.1), ("rating", 5.1), ("currency", "dollars"),
    ("image_path", "javascript:alert(1)"), ("is_demo", True), ("product_id", "P12345"),
])
def test_invalid_snapshots_are_rejected_before_storage(tmp_path, snapshot, field, value):
    path = tmp_path / "catalog.sqlite3"
    with pytest.raises(ValidationError):
        save_real_product(path, {**snapshot, field: value})
    assert not path.exists()


@pytest.mark.parametrize("rating", [0, 5])
def test_valid_zero_price_and_boundary_ratings_are_not_missing(tmp_path, snapshot, rating):
    saved = save_real_product(tmp_path / "catalog.sqlite3", {
        **snapshot, "price": 0, "rating": rating, "currency": " usd ",
    })
    assert saved["price"] == 0
    assert saved["rating"] == rating
    assert saved["currency"] == "USD"


def test_parallel_imports_keep_one_product(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    initialize(path)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(lambda _: save_real_product(path, snapshot), range(4)))
    assert len({record["product_id"] for record in records}) == 1
    with connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 1


def test_cli_uses_selected_database_and_reports_bad_input(tmp_path, snapshot):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(snapshot), encoding="utf-8")
    path = tmp_path / "catalog.sqlite3"
    env = {**os.environ, "TUFFY_DB_PATH": str(path)}
    command = [sys.executable, "-m", "backend.import_product", str(source)]
    first = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert "Real product saved" in first.stdout
    with connect(path) as db:
        stored = dict(db.execute("SELECT * FROM products").fetchone())
    source.write_text('{"product_name": "Invalid update"}', encoding="utf-8")
    failed = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    assert failed.returncode == 1
    assert "Product import failed" in failed.stderr
    assert "product_url" in failed.stderr
    with connect(path) as db:
        assert [dict(row) for row in db.execute("SELECT * FROM products")] == [stored]

    # --db takes precedence over the environment variable.
    source.write_text(json.dumps(snapshot), encoding="utf-8")
    other_path = tmp_path / "other.sqlite3"
    other = subprocess.run(command + ["--db", str(other_path)], cwd=ROOT, env=env, capture_output=True, text=True)
    assert other.returncode == 0, other.stderr
    assert other_path.exists()


def test_invalid_legacy_link_does_not_block_import(tmp_path, snapshot):
    path = tmp_path / "catalog.sqlite3"
    initialize(path)
    with connect(path) as db:
        db.execute("""INSERT INTO products (product_id, product_name, product_url)
                   VALUES ('LEGACY', 'Legacy product', 'https://[broken')""")
    assert save_real_product(path, snapshot)["product_name"] == snapshot["product_name"]
