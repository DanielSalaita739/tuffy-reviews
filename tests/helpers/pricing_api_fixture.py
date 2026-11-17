"""Capture real API responses from disposable, explicitly synthetic pricing data."""
import contextlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
# Some application imports print startup messages; stdout is reserved for JSON.
with contextlib.redirect_stdout(sys.stderr):
    from fastapi.testclient import TestClient
    from backend.database import connect
    from backend.main import create_app


def capture():
    with tempfile.TemporaryDirectory(prefix="tuffy-pricing-test-") as directory:
        path = Path(directory) / "test.sqlite3"
        with TestClient(create_app(path)) as client:
            with connect(path) as db:
                db.executemany(
                    "INSERT INTO products(product_id,product_name,price,currency,is_demo) "
                    "VALUES(?,?,?,?,1)",
                    [("PRICE-A", "Fixture A", 999, "USD"),
                     ("PRICE-B", "Fixture B", None, "EUR"),
                     ("SNAPSHOT", "Snapshot only", 12.5, "USD"),
                     ("EMPTY", "No prices", None, None),
                     ("ZERO", "Zero price", 0, "USD")],
                )
                # Intentionally insert out of time order. The product snapshot
                # differs from the observations so a wrong data source is visible.
                db.executemany(
                    "INSERT INTO price_records VALUES(?,?,?,?,?,?)",
                    [("a-latest", "PRICE-A", "Store A", 29.99, "USD", "2026-11-02T10:00:00-08:00"),
                     ("b-only", "PRICE-B", "Store B", 81.25, "EUR", "2026-11-03T09:00:00+00:00"),
                     ("a-earliest", "PRICE-A", "Store C", 19.5, "USD", "2026-11-02T16:00:00+00:00")],
                )

            responses = {}

            def save(route, key=None):
                response = client.get(route)
                responses[key or route] = {"status": response.status_code, "body": response.json()}

            for product_id in ("PRICE-A", "PRICE-B", "SNAPSHOT", "EMPTY", "ZERO", "MISSING"):
                route = f"/api/products/{product_id}"
                save(route)
                save(f"{route}/pricing")

            # Capture a genuine backend error and the response after repairing
            # the same fixture, rather than inventing an HTTP error payload.
            route = "/api/products/PRICE-A/pricing"
            with connect(path) as db:
                db.execute("UPDATE price_records SET currency='EUR' WHERE id='a-latest'")
            save(route, "invalid-currency")
            with connect(path) as db:
                db.execute("UPDATE price_records SET currency='USD' WHERE id='a-latest'")
            save(route, "repaired")
            return responses


if __name__ == "__main__":
    with contextlib.redirect_stdout(sys.stderr):
        responses = capture()
    print(json.dumps(responses))
