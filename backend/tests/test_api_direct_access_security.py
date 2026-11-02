
"""SOC 2 CC6.6 tests for direct backend API access."""

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import create_app


@pytest.fixture
def client(tmp_path):
    """Create an isolated test API and database."""
    db_path = tmp_path / "direct_access_security.sqlite3"

    app = create_app(db_path=db_path)

    with TestClient(app) as test_client:
        with database.connect(db_path) as db:
            db.execute(
                """
                INSERT INTO products
                    (product_id, product_name, is_demo)
                VALUES (?, ?, ?)
                """,
                ("SECURITY_TEST", "Security Test Product", 1),
            )

        yield test_client, db_path


PRODUCT_ENDPOINTS = [
    "/api/products/{product_id}",
    "/api/products/{product_id}/analysis",
    "/api/products/{product_id}/reviews",
    "/api/products/{product_id}/review-statistics",
]


@pytest.mark.parametrize("endpoint", PRODUCT_ENDPOINTS)
def test_direct_access_rejects_invalid_ids(client, endpoint):
    """Invalid identifiers must be rejected without using the extension."""
    api_client, _ = client

    response = api_client.get(
        endpoint.format(product_id="INVALID%20PRODUCT")
    )

    assert response.status_code == 422


@pytest.mark.parametrize("endpoint", PRODUCT_ENDPOINTS)
def test_direct_access_rejects_oversized_ids(client, endpoint):
    """Direct API requests must enforce product ID length limits."""
    api_client, _ = client

    response = api_client.get(
        endpoint.format(product_id="A" * 101)
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "method",
    ["POST", "PUT", "PATCH", "DELETE"],
)
def test_product_endpoint_rejects_unsupported_methods(client, method):
    """The read-only product API must reject unsupported HTTP methods."""
    api_client, _ = client

    response = api_client.request(
        method,
        "/api/products/SECURITY_TEST",
    )

    assert response.status_code == 405


def test_unsupported_methods_do_not_modify_product(client):
    """Rejected requests must not change product information."""
    api_client, db_path = client

    for method in ["POST", "PUT", "PATCH", "DELETE"]:
        response = api_client.request(
            method,
            "/api/products/SECURITY_TEST",
            json={"productName": "Modified Product"},
        )

        assert response.status_code == 405

    with database.connect(db_path) as db:
        product = db.execute(
            """
            SELECT product_name
            FROM products
            WHERE product_id = ?
            """,
            ("SECURITY_TEST",),
        ).fetchone()

    assert product["product_name"] == "Security Test Product"


def test_direct_access_valid_product(client):
    """Legitimate direct requests should still work."""
    api_client, _ = client

    response = api_client.get("/api/products/SECURITY_TEST")

    assert response.status_code == 200
    assert response.json()["productId"] == "SECURITY_TEST"


def test_direct_access_unknown_product(client):
    """Unknown but valid product IDs should return HTTP 404."""
    api_client, _ = client

    response = api_client.get("/api/products/UNKNOWN_PRODUCT")

    assert response.status_code == 404

def test_repeated_direct_requests(client):
    """Verify repeated requests do not cause unexpected errors."""
    api_client, _ = client

    for _ in range(30):
        response = api_client.get(
            "/api/products/SECURITY_TEST"
        )
        assert response.status_code == 200


def test_repeated_invalid_requests(client):
    """Verify invalid requests remain rejected consistently."""
    api_client, _ = client

    for _ in range(30):
        response = api_client.get(
            "/api/products/INVALID%20PRODUCT"
        )
        assert response.status_code == 422