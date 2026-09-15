from datetime import datetime

from backend.database import connect, initialize
from backend.price_tracking import (
    PriceRecord,
    save_price_record,
    get_price_records,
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
