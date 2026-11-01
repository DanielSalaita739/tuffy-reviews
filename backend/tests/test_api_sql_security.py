
"""SOC 2 CC6.6 tests for SQL injection prevention."""

import sqlite3
import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import create_app


@pytest.fixture
def security_client(tmp_path):
    """Create an isolated database for security testing."""
    db_path = tmp_path / "sql_security.sqlite3"
    app = create_app(db_path=db_path)

    with TestClient(app) as client:
        with database.connect(db_path) as db:
            db.execute(
                """
                INSERT INTO products
                    (product_id, product_name, is_demo)
                VALUES (?, ?, ?)
                """,
                ("SECURITY_TEST", "Security Test Product", 1),
            )

        yield client, db_path


def test_sql_injection_product_id_rejected(security_client):
    client, _ = security_client

    response = client.get(
        "/api/products/SECURITY_TEST%27%20OR%201%3D1"
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        "' OR 1=1 --",
        "'; DROP TABLE products; --",
        "UNION SELECT * FROM products",
        "' OR 'a'='a",
    ],
)
def test_sql_injection_search_does_not_expose_products(
    security_client, payload
):
    client, _ = security_client

    response = client.get(
        "/api/products",
        params={"q": payload},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_sql_injection_does_not_modify_database(security_client):
    client, db_path = security_client

    response = client.get(
        "/api/products",
        params={"q": "'; DROP TABLE products; --"},
    )

    assert response.status_code == 200

    with database.connect(db_path) as db:
        product = db.execute(
            "SELECT product_id FROM products WHERE product_id = ?",
            ("SECURITY_TEST",),
        ).fetchone()

    assert product is not None


def test_legitimate_product_remains_accessible(security_client):
    client, _ = security_client

    response = client.get("/api/products/SECURITY_TEST")

    assert response.status_code == 200
    assert response.json()["productId"] == "SECURITY_TEST"

def test_database_error_does_not_expose_sensitive_information(
    security_client, monkeypatch
):
    """Database failures should return a safe error response."""
    client, _ = security_client

    def simulate_database_failure(*args, **kwargs):
        raise sqlite3.OperationalError(
            "Sensitive database path: C:/private/database.sqlite3"
        )

    monkeypatch.setattr(
        "backend.main.get_product",
        simulate_database_failure,
    )

    response = client.get("/api/products/SECURITY_TEST")

    assert response.status_code == 503

    response_text = response.text.lower()

    assert "private/database.sqlite3" not in response_text
    assert "operationalerror" not in response_text
    assert "traceback" not in response_text


def test_database_error_returns_generic_message(
    security_client, monkeypatch
):
    """The API should return a controlled database error message."""
    client, _ = security_client

    def simulate_database_failure(*args, **kwargs):
        raise sqlite3.OperationalError("Sensitive SQL query information")

    monkeypatch.setattr(
        "backend.main.get_product",
        simulate_database_failure,
    )

    response = client.get("/api/products/SECURITY_TEST")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Database unavailable. Check the API terminal."
    }


def test_unexpected_error_does_not_expose_sensitive_information(
    security_client, monkeypatch
):
    """Unexpected errors should not expose internal details to API clients."""
    _, db_path = security_client

    def simulate_unexpected_failure(*args, **kwargs):
        raise RuntimeError(
            "Sensitive internal path: C:/private/backend/config.py"
        )

    monkeypatch.setattr(
        "backend.main.get_product",
        simulate_unexpected_failure,
    )

    # Create a client that returns HTTP 500 responses
    # instead of raising server exceptions in the test.
    app = create_app(db_path=db_path)

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/api/products/SECURITY_TEST")

    assert response.status_code == 500

    response_text = response.text.lower()

    assert "private/backend/config.py" not in response_text
    assert "runtimeerror" not in response_text
    assert "traceback" not in response_text


# Additional SOC 2 CC6.6 security verification tests.


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/products/{product_id}",
        "/api/products/{product_id}/analysis",
        "/api/products/{product_id}/reviews",
        "/api/products/{product_id}/review-statistics",
    ],
)
def test_sql_injection_rejected_across_product_endpoints(
    security_client, endpoint
):
    """SQL injection-like IDs must be rejected on every product endpoint."""
    client, _ = security_client

    malicious_id = "SECURITY_TEST%27%20OR%201%3D1"

    response = client.get(
        endpoint.format(product_id=malicious_id)
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "string_pattern_mismatch"


def test_malicious_search_preserves_database_records(security_client):
    """A malicious search must not delete or alter stored products."""
    client, db_path = security_client

    with database.connect(db_path) as db:
        before = db.execute(
            "SELECT product_id, product_name FROM products ORDER BY product_id"
        ).fetchall()
        before = [tuple(row) for row in before]

    response = client.get(
        "/api/products",
        params={"q": "'; DELETE FROM products; --"},
    )

    assert response.status_code == 200
    assert response.json() == []

    with database.connect(db_path) as db:
        after = db.execute(
            "SELECT product_id, product_name FROM products ORDER BY product_id"
        ).fetchall()
        after = [tuple(row) for row in after]

    assert after == before


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/products/UNKNOWN_PRODUCT",
        "/api/products/UNKNOWN_PRODUCT/analysis",
        "/api/products/UNKNOWN_PRODUCT/reviews",
    ],
)
def test_unknown_valid_product_returns_404(security_client, endpoint):
    """Unknown but correctly formatted product IDs should return 404."""
    client, _ = security_client

    response = client.get(endpoint)

    assert response.status_code == 404


def test_database_error_does_not_reveal_sql_statement(
    security_client, monkeypatch
):
    """Raw SQL statements and SQLite exception details must remain private."""
    client, _ = security_client

    secret_sql = "SELECT * FROM private_credentials"

    def simulate_sensitive_error(*args, **kwargs):
        raise sqlite3.OperationalError(
            f"Database failed executing: {secret_sql}"
        )

    monkeypatch.setattr(
        "backend.main.get_product",
        simulate_sensitive_error,
    )

    response = client.get("/api/products/SECURITY_TEST")

    assert response.status_code == 503
    assert secret_sql.lower() not in response.text.lower()
    assert "operationalerror" not in response.text.lower()


def test_database_recovers_after_simulated_failure(
    security_client, monkeypatch
):
    """A transient database error should not permanently break the API."""
    client, _ = security_client

    original_get_product = __import__(
        "backend.main", fromlist=["get_product"]
    ).get_product

    def simulate_failure(*args, **kwargs):
        raise sqlite3.OperationalError("Temporary database problem")

    with monkeypatch.context() as patch:
        patch.setattr(
            "backend.main.get_product",
            simulate_failure,
        )

        failed_response = client.get("/api/products/SECURITY_TEST")
        assert failed_response.status_code == 503

    recovered_response = client.get("/api/products/SECURITY_TEST")

    assert recovered_response.status_code == 200
    assert recovered_response.json()["productId"] == "SECURITY_TEST"
