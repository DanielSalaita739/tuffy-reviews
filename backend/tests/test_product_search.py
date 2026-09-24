import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.seed_product import seed_sample_product


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "search.sqlite3"
    seed_sample_product(path)
    with sqlite3.connect(path) as db:
        db.execute("""INSERT INTO products
            (product_id, product_name, brand, retailer, product_url, image_path, price, currency, rating, is_demo)
            VALUES ('SECOND', 'Example Keyboard', 'Other Brand', 'Test Store',
                    'https://example.com/item?id=2', NULL, 25.5, 'USD', 4.5, 0)""")
    with TestClient(create_app(path)) as client:
        yield client, path


def lookup(client, query):
    return client.get("/api/products", params={"q": query})


@pytest.mark.parametrize("query", ["Example Product", "  PRODUCT  demo ", "example"])
def test_names_come_from_database(catalog, query):
    client, _ = catalog
    response = lookup(client, query)
    assert response.status_code == 200
    products = response.json()
    assert any(product["productId"] == "P12345" for product in products)
    if query == "example":
        assert {product["productId"] for product in products} == {"P12345", "SECOND"}
    else:
        assert len(products) == 1


def test_response_information_and_missing_values(catalog):
    client, _ = catalog
    assert lookup(client, "Product").json() == [{
        "productId": "P12345", "productName": "Example Product", "brand": "Demo Brand",
        "retailer": "Example Store", "productUrl": "https://example.com/products/example-product",
        "image": "images/headphones.svg", "price": None, "currency": None,
        "rating": None, "isDemo": True,
    }]
    other = lookup(client, "Keyboard").json()[0]
    assert (other["price"], other["currency"], other["rating"], other["image"], other["isDemo"]) == (25.5, "USD", 4.5, None, False)


@pytest.mark.parametrize("query", [
    "https://example.com/products/example-product",
    "http://www.EXAMPLE.com/products/example-product/?utm_source=demo&ref=search#details",
    "example.com/products/example-product",
])
def test_saved_product_links(catalog, query):
    response = lookup(catalog[0], query)
    assert response.status_code == 200
    assert [row["productId"] for row in response.json()] == ["P12345"]


@pytest.mark.parametrize("query", [
    "unknown", "headphones", "%", "_", "' OR 1=1 --", "<script>alert(1)</script>",
    "https://other.example/products/example-product",
    "https://example.com/products/example-product-extra",
    "https://example.com/PRODUCTS/example-product",
    "https://example.com/item?id=1", "https://example.com:9000/item?id=2",
])
def test_no_matches_are_empty_success(catalog, query):
    response = lookup(catalog[0], query)
    assert response.status_code == 200
    assert response.json() == []


def test_product_identifying_query_parameters_are_preserved(catalog):
    assert lookup(catalog[0], "https://example.com/item?ref=demo&id=2").json()[0]["productId"] == "SECOND"


@pytest.mark.parametrize("query", ["", "   ", "x" * 501, "https://", "ftp://example.com/a", "javascript:alert(1)",
                                        "https://name:password@example.com/a", "https://example.com:bad/a", "https://example.com/a b"])
def test_invalid_queries_report_useful_errors(catalog, query):
    response = lookup(catalog[0], query)
    assert response.status_code == 400
    assert isinstance(response.json()["detail"], str)


def test_missing_query(catalog):
    assert catalog[0].get("/api/products").status_code == 400


def test_updated_database_is_used_and_survives_restart(catalog):
    client, path = catalog
    with sqlite3.connect(path) as db:
        db.execute("UPDATE products SET product_name = 'Changed Product' WHERE product_id = 'P12345'")
    assert lookup(client, "Example Product").json() == []
    with TestClient(create_app(path)) as restarted:
        assert lookup(restarted, "Changed Product").json()[0]["productId"] == "P12345"


def test_database_failure_and_retry(catalog):
    client, path = catalog
    with sqlite3.connect(path) as db:
        db.execute("ALTER TABLE products RENAME TO unavailable_products")
    failed = lookup(client, "Example")
    assert failed.status_code == 503
    assert "Database unavailable" in failed.json()["detail"]
    with sqlite3.connect(path) as db:
        db.execute("ALTER TABLE unavailable_products RENAME TO products")
    assert len(lookup(client, "Example").json()) == 2


def test_malformed_stored_url_does_not_break_other_matches(catalog):
    client, path = catalog
    with sqlite3.connect(path) as db:
        db.execute("UPDATE products SET product_url='https://[broken' WHERE product_id='SECOND'")
    assert lookup(client, "https://example.com/products/example-product").json()[0]["productId"] == "P12345"
