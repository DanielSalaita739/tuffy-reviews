import sqlite3
from fastapi.testclient import TestClient
from backend.main import create_app


def test_connection_and_empty_schema(tmp_path):
    path = tmp_path / "test.sqlite3"
    with TestClient(create_app(path)) as client:
        assert client.get("/health").json() == {"status": "ok", "database": "connected"}
        with sqlite3.connect(path) as db:
            assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0
            assert db.execute("SELECT COUNT(*) FROM analyses").fetchone()[0] == 0
        assert client.get("/api/products", params={"q": "Example"}).status_code == 404
        assert client.get("/api/products/P12345").status_code == 404
        assert client.get("/api/products/P12345/analysis").status_code == 404


def test_restart_preserves_database(tmp_path):
    path = tmp_path / "persist.sqlite3"
    with TestClient(create_app(path)):
        with sqlite3.connect(path) as db:
            db.execute("INSERT INTO products (product_id, product_name) VALUES ('TEST', 'Team record')")
    with TestClient(create_app(path)) as client:
        assert client.get("/health").status_code == 200
        with sqlite3.connect(path) as db:
            assert db.execute("SELECT product_name FROM products WHERE product_id = 'TEST'").fetchone()[0] == "Team record"


def test_database_failure_is_reported(tmp_path):
    path = tmp_path / "failure.sqlite3"
    with TestClient(create_app(path)) as client:
        with sqlite3.connect(path) as db:
            db.execute("DROP TABLE products")
        response = client.get("/health")
        assert response.status_code == 503
        assert "Database unavailable" in response.json()["detail"]
