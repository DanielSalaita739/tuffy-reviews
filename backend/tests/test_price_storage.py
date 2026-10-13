from datetime import datetime

from backend.database import connect, initialize
from backend.price_tracking import (
    PriceRecord,
    PriceObservation,
    save_price_record,
    get_price_records,
    process_price_observation,
    current_price,
    lowest_price,
    highest_price,
    average_price,
)


def test_price_record_storage(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    initialize(db_path)

    with connect(db_path) as db:
        db.execute(
            """
            INSERT INTO products (
                product_id,
                product_name
            )
            VALUES (?, ?)
            """,
            ("P12345", "Example Product"),
        )

        first = PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=399.99,
            currency="USD",
            captured_at=datetime(2026, 9, 1),
        )

        second = PriceRecord(
            id="PR002",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 5),
        )

        save_price_record(db, first)
        save_price_record(db, second)

        records = get_price_records(db, "P12345")

    assert len(records) == 2
    assert records[0].id == "PR001"
    assert records[1].id == "PR002"
    assert records[0].price == 399.99
    assert records[1].price == 349.99


def test_price_observation_integration_workflow(tmp_path):

    # Step 1: Initialize a temporary SQLite database
    db_path = tmp_path / "integration_test.sqlite3"
    initialize(db_path)

    with connect(db_path) as db:

        # Step 2: Create a product
        db.execute(
            """
            INSERT INTO products (
                product_id,
                product_name
            )
            VALUES (?, ?)
            """,
            ("P12345", "Integration Test Product"),
        )

        # Step 3: Create first price observation
        first_observation = PriceObservation(
            product_id="P12345",
            retailer_id="R001",
            price=399.99,
            currency="USD",
            captured_at=datetime(2026, 10, 10),
        )

        # Step 4: Validate and save first observation
        first_result = process_price_observation(
            db,
            first_observation,
        )

        assert first_result is True

        # Step 5: Create second observation
        second_observation = PriceObservation(
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 10, 12),
        )

        # Step 6: Process changed price
        second_result = process_price_observation(
            db,
            second_observation,
        )

        assert second_result is True

        # Step 7: Retrieve stored price history
        records = get_price_records(db, "P12345")

        # Step 8: Verify both observations were stored
        assert len(records) == 2

        assert records[0].price == 399.99
        assert records[1].price == 349.99

        # Step 9: Verify price calculations
        assert current_price(records) == 349.99
        assert lowest_price(records) == 349.99
        assert highest_price(records) == 399.99
        assert round(average_price(records), 2) == 374.99
