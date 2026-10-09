"""Page and search entry points must resolve to the same stored identity."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.database import connect
from backend.import_product import save_real_product
from backend.main import create_app
from backend.seed_product import seed_sample_product

SOURCE = Path(__file__).resolve().parents[1] / "real_products/logitech-m185-walmart.json"


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "page.sqlite3"
    snapshot = json.loads(SOURCE.read_text())
    saved = save_real_product(path, snapshot)
    seed_sample_product(path)
    with TestClient(create_app(path)) as client:
        yield client, path, saved


@pytest.mark.parametrize("query", [
    "Logitech M185",
    "https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314",
    "https://walmart.com/ip/16207314",
    "http://www.WALMART.com:80/ip/new-product-title/16207314/?utm_source=test&ref=search&tag=demo#reviews",
    "https://www.walmart.com:443/ip/16207314/?utm_campaign=demo",
])
def test_page_alias_and_name_search_open_the_same_permanent_record(catalog, query):
    client, _, saved = catalog
    response = client.get("/api/products", params={"q": query})
    assert response.status_code == 200
    products = response.json()
    assert len(products) == 1
    assert products[0]["productId"] == saved["product_id"] == "P7d1fe930a95f58ab942b45b9ad2084c3"
    assert products[0]["isDemo"] is False
    assert client.get(f"/api/products/{saved['product_id']}").json() == products[0]


@pytest.mark.parametrize("url", [
    "https://walmart.com/ip/16207315",
    "https://walmart.com/ip/16207314?variant=blue",
    "https://walmart.com/ip/16207314?id=other",
    "https://walmart.com/ip/16207314?unknown=value",
    "https://walmart.com:9000/ip/16207314",
    "https://walmart.com.evil.example/ip/16207314",
    "https://other.example/ip/16207314",
    "https://walmart.com/reviews/product/16207314",
    "https://walmart.com/ip/16207314/extra",
])
def test_distinct_products_variants_hosts_and_paths_do_not_match(catalog, url):
    client, _, _ = catalog
    assert client.get("/api/products", params={"q": url}).json() == []


def test_variant_parameters_only_match_their_own_saved_record(catalog):
    client, path, saved = catalog
    variant = save_real_product(path, {
        "product_name": saved["product_name"],
        "product_url": "https://www.walmart.com/ip/mouse/16207314?variant=blue",
    })
    response = client.get("/api/products", params={"q": "https://walmart.com/ip/16207314?variant=blue&utm_source=test"})
    assert [p["productId"] for p in response.json()] == [variant["product_id"]]
    assert variant["product_id"] != saved["product_id"]


def test_ambiguous_catalog_returns_all_matches_for_client_to_reject(catalog):
    client, path, saved = catalog
    with connect(path) as db:
        db.execute("""INSERT INTO products (product_id, product_name, product_url, is_demo)
                   VALUES ('OTHER', 'Duplicate record', 'https://walmart.com/ip/16207314', 0)""")
    response = client.get("/api/products", params={"q": saved["product_url"]})
    assert {p["productId"] for p in response.json()} == {saved["product_id"], "OTHER"}


def test_sample_search_and_details_remain_available(catalog):
    client, _, _ = catalog
    products = client.get("/api/products", params={"q": "Example Product"}).json()
    assert products[0]["productId"] == "P12345"
    assert client.get("/api/products/P12345").json() == products[0]
