from datetime import datetime

from backend.price_tracking import (
    PriceRecord,
    current_price,
    lowest_price,
    highest_price,
    average_price,
)


def test_price_statistics():
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=399.99,
            currency="USD",
            captured_at=datetime(2026, 9, 1),
        ),
        PriceRecord(
            id="PR002",
            product_id="P12345",
            retailer_id="R001",
            price=379.99,
            currency="USD",
            captured_at=datetime(2026, 9, 3),
        ),
        PriceRecord(
            id="PR003",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 5),
        ),
    ]

    assert current_price(records) == 349.99
    assert lowest_price(records) == 349.99
    assert highest_price(records) == 399.99
    assert round(average_price(records), 2) == 376.66
