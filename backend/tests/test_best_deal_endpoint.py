import pytest
from fastapi.testclient import TestClient

from backend.best_deal import InvalidSavedPricing, validate_saved_history
from backend.database import connect
from backend.main import create_app
from backend.price_tracking import (
    PriceRecord,
    get_price_records,
    in_chronological_order,
)

ROUTE = "/api/products/REAL/best-deal"
WALMART = {"retailer_id": "Walmart"}


@pytest.fixture
def client_and_path(tmp_path):
    path = tmp_path / "deal.sqlite3"
    with TestClient(create_app(path)) as client:
        with connect(path) as db:
            db.execute(
                "INSERT INTO products(product_id, product_name, price, currency, rating, is_demo)"
                " VALUES('REAL', 'Real product', 12.99, 'USD', 4.5, 0)"
            )
        yield client, path


def add(path, *rows):
    """rows: (id, price, captured_at) or (id, price, captured_at, retailer)"""
    with connect(path) as db:
        for id_, price, when, *retailer in rows:
            db.execute(
                "INSERT INTO price_records VALUES(?, 'REAL', ?, ?, 'USD', ?)",
                (id_, retailer[0] if retailer else "Walmart", price, when),
            )


def three_prices(path):
    add(
        path,
        ("a", 14.99, "2026-11-12T12:00:00+00:00"),
        ("b", 11.99, "2026-11-14T12:00:00+00:00"),
        ("c", 12.99, "2026-11-16T12:00:00+00:00"),
    )


def test_usable_history_gets_a_score(client_and_path):
    client, path = client_and_path
    three_prices(path)

    response = client.get(ROUTE, params=WALMART)

    assert response.status_code == 200
    assert response.json() == {
        "product_id": "REAL",
        "retailer_id": "Walmart",
        "best_deal_score": 91.38,
        "average_rating": 4.5,
        "current_price": 12.99,
        "lowest_price": 11.99,
        "currency": "USD",
    }


@pytest.mark.parametrize("zero_at", [0, 2], ids=["lowest-is-zero", "current-is-zero"])
def test_a_zero_price_means_unavailable_not_a_server_error(client_and_path, zero_at):
    client, path = client_and_path
    three_prices(path)
    with connect(path) as db:
        db.execute("UPDATE price_records SET price = 0 WHERE id = ?", ("abc"[zero_at],))

    response = client.get(ROUTE, params=WALMART)

    assert response.status_code == 422
    assert "cannot be calculated" in response.json()["detail"]
    # Zero is still valid stored data for the pricing endpoint.
    assert client.get("/api/products/REAL/pricing").status_code == 200


@pytest.mark.parametrize(
    "column, value",
    [
        ("price", float("inf")),
        ("price", "not-a-price"),
        ("captured_at", "invalid-date"),
        ("currency", ""),
        ("currency", "usd"),
    ],
    ids=["infinite-price", "text-price", "invalid-date", "empty-currency", "lowercase-currency"],
)
def test_malformed_saved_data_is_a_503_not_a_crash(client_and_path, column, value):
    client, path = client_and_path
    three_prices(path)
    with connect(path) as db:
        db.execute(f"UPDATE price_records SET {column} = ? WHERE id = 'a'", (value,))

    response = client.get(ROUTE, params=WALMART)

    assert response.status_code == 503
    assert isinstance(response.json()["detail"], str)


def test_prices_in_two_currencies_are_not_compared(client_and_path):
    client, path = client_and_path
    three_prices(path)
    with connect(path) as db:
        db.execute("UPDATE price_records SET currency = 'EUR' WHERE id = 'a'")

    assert client.get(ROUTE, params=WALMART).status_code == 503


def test_current_price_is_the_latest_in_real_time_not_in_text_order(client_and_path):
    client, path = client_and_path
    # 10:00 at UTC-8 is 18:00 UTC, later than 16:00 UTC, but sorts earlier as text.
    add(
        path,
        ("later", 20, "2026-11-02T10:00:00-08:00"),
        ("earlier", 10, "2026-11-02T16:00:00+00:00"),
    )

    body = client.get(ROUTE, params=WALMART).json()

    assert body["current_price"] == 20
    assert body["lowest_price"] == 10
    assert body["best_deal_score"] == 66.0  # 0.6 * 50 + 0.4 * 90


def test_another_retailers_bad_date_does_not_break_this_retailer(client_and_path):
    client, path = client_and_path
    three_prices(path)
    add(path, ("x", 9.99, "not-a-date", "Target"))

    assert client.get(ROUTE, params=WALMART).status_code == 200
    assert client.get(ROUTE, params={"retailer_id": "Target"}).status_code == 503


def test_missing_data_responses_are_unchanged(client_and_path):
    client, path = client_and_path
    three_prices(path)

    missing = client.get("/api/products/NOPE/best-deal", params=WALMART)
    original = client.get("/api/products/NOPE")  # the existing product endpoint
    assert missing.status_code == original.status_code == 404
    assert missing.json() == original.json()  # same response body as before
    assert client.get(ROUTE, params={"retailer_id": "Amazon"}).status_code == 404
    with connect(path) as db:
        db.execute("UPDATE products SET rating = NULL WHERE product_id = 'REAL'")
    assert client.get(ROUTE, params=WALMART).status_code == 422


def test_get_price_records_can_be_limited_to_one_retailer(client_and_path):
    _, path = client_and_path
    add(
        path,
        ("w", 10, "2026-11-01T00:00:00+00:00", "Walmart"),
        ("t", 20, "2026-11-01T00:00:00+00:00", "Target"),
    )
    with connect(path) as db:
        assert [r.id for r in get_price_records(db, "REAL", retailer_id="Target")] == ["t"]
        assert len(get_price_records(db, "REAL")) == 2  # unchanged default


def test_naive_timestamps_are_treated_as_utc():
    from datetime import datetime, timezone

    def record(id_, moment):
        return PriceRecord(id_, "P", "R", 1.0, "USD", moment)

    naive = record("naive", datetime(2026, 11, 2, 16, 0))
    aware = record("aware", datetime(2026, 11, 2, 15, 0, tzinfo=timezone.utc))

    assert [r.id for r in in_chronological_order([naive, aware])] == ["aware", "naive"]


def test_validate_saved_history_allows_zero_and_rejects_bad_values():
    def record(price, currency="USD"):
        return PriceRecord("i", "P", "R", price, currency, None)

    validate_saved_history([record(0), record(12.5)])  # valid stored data

    for bad in (record(-1), record(float("nan")), record(True), record(1, "US")):
        with pytest.raises(InvalidSavedPricing):
            validate_saved_history([bad])
