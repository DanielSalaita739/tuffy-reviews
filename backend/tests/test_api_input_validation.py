"""Security tests for FastAPI input validation (SOC 2 CC6.6)."""

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app


@pytest.fixture
def client(tmp_path):
    """Create a test API with an isolated SQLite database."""
    app = create_app(db_path=tmp_path / "security_test.sqlite3")

    with TestClient(app) as test_client:
        yield test_client


PRODUCT_ENDPOINTS = [
    "/api/products/{product_id}",
    "/api/products/{product_id}/analysis",
    "/api/products/{product_id}/reviews",
    "/api/products/{product_id}/review-statistics",
]


@pytest.mark.parametrize("endpoint", PRODUCT_ENDPOINTS)
def test_sql_injection_input_rejected(client, endpoint):
    """Reject SQL injection-like product IDs."""
    malicious_id = "P12345%27%20OR%201%3D1"

    response = client.get(endpoint.format(product_id=malicious_id))

    assert response.status_code == 422


@pytest.mark.parametrize("endpoint", PRODUCT_ENDPOINTS)
def test_oversized_product_id_rejected(client, endpoint):
    """Reject product IDs exceeding 100 characters."""
    long_id = "A" * 101

    response = client.get(endpoint.format(product_id=long_id))

    assert response.status_code == 422


@pytest.mark.parametrize("endpoint", PRODUCT_ENDPOINTS)
def test_invalid_characters_rejected(client, endpoint):
    """Reject product IDs containing disallowed characters."""
    response = client.get(
        endpoint.format(product_id="INVALID%20PRODUCT")
    )

    assert response.status_code == 422


@pytest.mark.parametrize("endpoint", PRODUCT_ENDPOINTS)
def test_valid_product_id_not_rejected_by_validation(client, endpoint):
    """Valid identifiers should pass validation even if not in the database."""
    response = client.get(endpoint.format(product_id="P12345"))

    assert response.status_code != 422


def test_empty_product_search_rejected(client):
    """Reject empty product searches."""
    response = client.get("/api/products", params={"q": ""})

    assert response.status_code == 400


def test_oversized_product_search_rejected(client):
    """Reject search queries exceeding 500 characters."""
    response = client.get("/api/products", params={"q": "A" * 501})

    assert response.status_code == 400


def test_valid_product_search_not_rejected(client):
    """Allow a normal product search."""
    response = client.get("/api/products", params={"q": "headphones"})

    assert response.status_code == 200