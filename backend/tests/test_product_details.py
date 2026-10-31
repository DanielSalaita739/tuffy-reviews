import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.seed_product import seed_sample_product


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "details.sqlite3"
    seed_sample_product(path)
    with sqlite3.connect(path) as db:
        db.execute("""INSERT INTO products
            (product_id, product_name, brand, retailer, price, currency, rating, is_demo)
            VALUES ('SECOND', 'Second Product', 'Other Brand', 'Other Store', 19.5, 'USD', 4, 0)""")
    with TestClient(create_app(path)) as client:
        yield client, path


def test_details_match_selected_search_result(catalog):
    client, _ = catalog
    results = client.get("/api/products", params={"q": "Product"}).json()
    assert len(results) == 2
    for product in results:
        response = client.get(f"/api/products/{product['productId']}")
        assert response.status_code == 200
        assert response.json() == product
    assert client.get("/api/products/P12345").json()["price"] is None
    assert client.get("/api/products/SECOND").json()["price"] == 19.5


@pytest.mark.parametrize(
    "product_id, expected_status",
    [
        ("missing", 404),
        ("P123", 404),
        ("p12345", 404),
        ("' OR 1=1 --", 422),
    ],
)
def test_unknown_ids_do_not_return_another_product(
    catalog, product_id, expected_status
):
    response = catalog[0].get(f"/api/products/{product_id}")
    assert response.status_code == expected_status


def test_deleted_product_after_search_returns_unavailable(catalog):
    client, path = catalog
    assert client.get("/api/products", params={"q": "Second"}).json()[0]["productId"] == "SECOND"
    with sqlite3.connect(path) as db:
        db.execute("DELETE FROM products WHERE product_id='SECOND'")
    assert client.get("/api/products/SECOND").status_code == 404


def test_detail_request_reads_current_data(catalog):
    client, path = catalog
    with sqlite3.connect(path) as db:
        db.execute("UPDATE products SET price=10 WHERE product_id='SECOND'")
    assert client.get("/api/products/SECOND").json()["price"] == 10


def test_database_failure_is_distinct_from_missing_product_and_can_recover(catalog):
    client, path = catalog
    with sqlite3.connect(path) as db:
        db.execute("ALTER TABLE products RENAME TO unavailable_products")
    response = client.get("/api/products/P12345")
    assert response.status_code == 503
    with sqlite3.connect(path) as db:
        db.execute("ALTER TABLE unavailable_products RENAME TO products")
    assert client.get("/api/products/P12345").status_code == 200
