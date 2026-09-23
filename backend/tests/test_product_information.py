import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.database import connect, initialize
from backend.main import create_app
from backend.seed_product import SAMPLE_PATH, SampleProduct, seed_sample_product

ROOT = Path(__file__).resolve().parents[2]


def test_sample_has_shared_identity_and_valid_local_image():
    sample = json.loads(SAMPLE_PATH.read_text())
    for name in ("review-analysis.json", "price-history.json"):
        other = json.loads((ROOT / "mock-data" / name).read_text())
        assert sample["product_id"] == other["productId"]
        assert sample["product_name"] == other["productName"]
    assert sample["product_url"] == "https://example.com/products/example-product"
    assert (ROOT / "extension" / sample["image_path"]).is_file()
    assert sample["is_demo"] is True


def test_sample_is_stored_with_missing_values_as_null(tmp_path):
    path = tmp_path / "products.sqlite3"
    product = seed_sample_product(path)
    assert product["product_id"] == "P12345"
    assert product["brand"] == "Demo Brand"
    assert product["retailer"] == "Example Store"
    assert product["image_path"] == "images/headphones.svg"
    assert product["price"] is None
    assert product["currency"] is None
    assert product["rating"] is None
    with connect(path) as db:
        assert dict(db.execute("SELECT * FROM products").fetchone()) == product


def test_repeated_seed_and_backend_restart_preserve_product(tmp_path):
    path = tmp_path / "products.sqlite3"
    first = seed_sample_product(path)
    assert seed_sample_product(path) == first
    for _ in range(2):
        with TestClient(create_app(path)) as client:
            assert client.get("/health").status_code == 200
    with connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 1
        assert dict(db.execute("SELECT * FROM products").fetchone()) == first


def test_existing_database_upgrade_preserves_product_and_linked_records(tmp_path):
    path = tmp_path / "legacy.sqlite3"
    # Reproduce the schema shipped before image_path and rating existed.
    with sqlite3.connect(path) as db:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE products (
                product_id TEXT PRIMARY KEY, product_name TEXT NOT NULL,
                brand TEXT, retailer TEXT, product_url TEXT,
                price REAL CHECK(price >= 0), currency TEXT,
                is_demo INTEGER NOT NULL DEFAULT 1 CHECK(is_demo IN (0, 1))
            );
            CREATE TABLE analyses (
                product_id TEXT PRIMARY KEY REFERENCES products(product_id) ON DELETE CASCADE,
                trust_score INTEGER NOT NULL, suspicious_review_percentage INTEGER NOT NULL,
                total_reviews INTEGER NOT NULL, confidence TEXT NOT NULL,
                summary TEXT NOT NULL, pros_json TEXT NOT NULL, cons_json TEXT NOT NULL
            );
            CREATE TABLE price_records (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
                retailer_id TEXT NOT NULL, price REAL NOT NULL,
                currency TEXT NOT NULL, captured_at TEXT NOT NULL
            );
            INSERT INTO products VALUES ('P12345', 'Example Product', 'Team Brand',
                'Team Store', NULL, 42.50, 'USD', 1);
            INSERT INTO products VALUES ('OTHER', 'Another Product', NULL, NULL, NULL, NULL, NULL, 1);
            INSERT INTO analyses VALUES ('P12345', 86, 12, 245, 'high', 'Keep summary', '[]', '[]');
            INSERT INTO price_records VALUES ('KEEP', 'P12345', 'R001', 42.50, 'USD', '2026-09-01');
        """)
    initialize(path)
    initialize(path)
    with connect(path) as db:
        before = dict(db.execute("SELECT * FROM products WHERE product_id = 'P12345'").fetchone())
        assert before["image_path"] is None
        assert before["rating"] is None
        assert before["price"] == 42.50
    seeded = seed_sample_product(path)
    assert seeded["brand"] == "Team Brand"
    assert seeded["retailer"] == "Team Store"
    assert seeded["price"] == 42.50
    assert seeded["currency"] == "USD"
    assert seeded["image_path"] == "images/headphones.svg"
    assert seeded["product_url"] == "https://example.com/products/example-product"
    assert seed_sample_product(path) == seeded
    with connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 2
        assert db.execute("SELECT summary FROM analyses").fetchone()[0] == "Keep summary"
        assert db.execute("SELECT id FROM price_records").fetchone()[0] == "KEEP"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE products SET rating = 5.1 WHERE product_id = 'OTHER'")


def test_repeat_seed_keeps_teammate_edits(tmp_path):
    path = tmp_path / "products.sqlite3"
    seed_sample_product(path)
    with connect(path) as db:
        db.execute("UPDATE products SET rating = 4.4, image_path = 'team.svg' WHERE product_id = 'P12345'")
    product = seed_sample_product(path)
    assert product["rating"] == 4.4
    assert product["image_path"] == "team.svg"


@pytest.mark.parametrize("name, is_demo", [("Unrelated Product", 1), ("Example Product", 0)])
def test_id_conflict_does_not_change_existing_product(tmp_path, name, is_demo):
    path = tmp_path / "products.sqlite3"
    initialize(path)
    with connect(path) as db:
        db.execute("INSERT INTO products (product_id, product_name, is_demo) VALUES ('P12345', ?, ?)", (name, is_demo))
        before = dict(db.execute("SELECT * FROM products").fetchone())
    with pytest.raises(ValueError, match="already belongs"):
        seed_sample_product(path)
    with connect(path) as db:
        assert dict(db.execute("SELECT * FROM products").fetchone()) == before


@pytest.mark.parametrize("field, value", [("rating", -1), ("rating", 5.1), ("price", -1), ("price", float("nan"))])
def test_sample_validation_rejects_invalid_values(field, value):
    sample = json.loads(SAMPLE_PATH.read_text())
    sample[field] = value
    with pytest.raises(ValidationError):
        SampleProduct.model_validate(sample)


@pytest.mark.parametrize("rating", [None, 0, 5])
def test_database_accepts_unknown_and_boundary_ratings(tmp_path, rating):
    path = tmp_path / "products.sqlite3"
    initialize(path)
    with connect(path) as db:
        db.execute("INSERT INTO products (product_id, product_name, rating) VALUES ('TEST', 'Test', ?)", (rating,))
        assert db.execute("SELECT rating FROM products").fetchone()[0] == rating


def test_new_database_rejects_out_of_range_rating(tmp_path):
    path = tmp_path / "products.sqlite3"
    initialize(path)
    with connect(path) as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO products (product_id, product_name, rating) VALUES ('BAD', 'Bad', 6)")
