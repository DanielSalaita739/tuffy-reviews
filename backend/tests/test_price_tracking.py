from datetime import datetime
import sqlite3

from backend.price_tracking import (
    PriceRecord,
    PriceObservation,
    current_price,
    lowest_price,
    highest_price,
    average_price,
    validate_price_observation,
    has_price_changed,
    is_duplicate_observation,
    process_price_observation,
    get_price_records,
    save_price_record,
)

import pytest

@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.execute(
        """
        CREATE TABLE price_records (
            id TEXT PRIMARY KEY,
            product_id TEXT NOT NULL,
            retailer_id TEXT NOT NULL,
            price REAL NOT NULL,
            currency TEXT NOT NULL,
            captured_at TEXT NOT NULL
        )
        """
    )

    yield connection

    connection.close()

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

def test_valid_price_observation():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 21),
    )

    assert validate_price_observation(observation) is True


def test_missing_product_id():
    observation = PriceObservation(
        product_id=None,
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 21),
    )

    with pytest.raises(ValueError, match="product_id is required"):
        validate_price_observation(observation)

def test_missing_retailer_id():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id=None,
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 21),
    )

    with pytest.raises(ValueError, match="retailer_id is required"):
        validate_price_observation(observation)


def test_missing_price():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=None,
        currency="USD",
        captured_at=datetime(2026, 9, 21),
    )

    with pytest.raises(ValueError, match="price is unavailable"):
        validate_price_observation(observation)


def test_negative_price():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=-10.00,
        currency="USD",
        captured_at=datetime(2026, 9, 21),
    )

    with pytest.raises(ValueError, match="price cannot be negative"):
        validate_price_observation(observation)


def test_missing_currency():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency=None,
        captured_at=datetime(2026, 9, 21),
    )

    with pytest.raises(ValueError, match="currency is required"):
        validate_price_observation(observation)


def test_missing_timestamp():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=None,
    )

    with pytest.raises(ValueError, match="captured_at is required"):
        validate_price_observation(observation)

def test_malformed_price():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price="349.99",
        currency="USD",
        captured_at=datetime(2026, 9, 21),
    )

    with pytest.raises(ValueError, match="price must be numeric"):
        validate_price_observation(observation)


def test_invalid_timestamp():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at="2026-09-21",
    )

    with pytest.raises(ValueError, match="captured_at must be a datetime"):
        validate_price_observation(observation)


def test_price_changed_with_no_history():
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 24),
    )

    assert has_price_changed(observation, []) is True


def test_price_unchanged():
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 23),
        )
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 24),
    )

    assert has_price_changed(observation, records) is False


def test_price_changed():
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 23),
        )
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=329.99,
        currency="USD",
        captured_at=datetime(2026, 9, 24),
    )

    assert has_price_changed(observation, records) is True


def test_price_change_uses_same_retailer():
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 23),
        ),
        PriceRecord(
            id="PR002",
            product_id="P12345",
            retailer_id="R002",
            price=329.99,
            currency="USD",
            captured_at=datetime(2026, 9, 24),
        ),
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 24),
    )

    assert has_price_changed(observation, records) is False


def test_price_change_uses_latest_record():
    records = [
        PriceRecord(
            id="PR002",
            product_id="P12345",
            retailer_id="R001",
            price=329.99,
            currency="USD",
            captured_at=datetime(2026, 9, 24),
        ),
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 23),
        ),
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=329.99,
        currency="USD",
        captured_at=datetime(2026, 9, 25),
    )

    assert has_price_changed(observation, records) is False

def test_process_new_price_observation(db):
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    result = process_price_observation(db, observation)

    records = get_price_records(db, "P12345")

    assert result is True
    assert len(records) == 1
    assert records[0].product_id == "P12345"
    assert records[0].retailer_id == "R001"
    assert records[0].price == 349.99
    assert records[0].currency == "USD"

def test_process_unchanged_price_does_not_save(db):
    existing_record = PriceRecord(
        id="PR001",
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 27),
    )

    save_price_record(db, existing_record)

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    result = process_price_observation(db, observation)

    records = get_price_records(db, "P12345")

    assert result is False
    assert len(records) == 1


def test_process_changed_price_saves_new_record(db):
    existing_record = PriceRecord(
        id="PR001",
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 27),
    )

    save_price_record(db, existing_record)

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=329.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    result = process_price_observation(db, observation)

    records = get_price_records(db, "P12345")

    assert result is True
    assert len(records) == 2
    assert records[-1].price == 329.99


def test_process_price_observation_handles_retailers_independently(db):
    existing_record = PriceRecord(
        id="PR001",
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 27),
    )

    save_price_record(db, existing_record)

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R002",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    result = process_price_observation(db, observation)

    records = get_price_records(db, "P12345")

    assert result is True
    assert len(records) == 2

    retailer_ids = [record.retailer_id for record in records]

    assert "R001" in retailer_ids
    assert "R002" in retailer_ids


def test_invalid_observation_is_not_saved(db):
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=-10.00,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    with pytest.raises(ValueError, match="price cannot be negative"):
        process_price_observation(db, observation)

    records = get_price_records(db, "P12345")

    assert len(records) == 0


def test_exact_duplicate_observation():
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 28),
        )
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    assert is_duplicate_observation(observation, records) is True


def test_same_price_different_timestamp_is_not_duplicate():
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 27),
        )
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    assert is_duplicate_observation(observation, records) is False


def test_different_retailer_is_not_duplicate():
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=349.99,
            currency="USD",
            captured_at=datetime(2026, 9, 28),
        )
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R002",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    assert is_duplicate_observation(observation, records) is False


def test_exact_duplicate_observation_is_not_saved(db):
    existing_record = PriceRecord(
        id="PR001",
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    save_price_record(db, existing_record)

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=349.99,
        currency="USD",
        captured_at=datetime(2026, 9, 28),
    )

    result = process_price_observation(db, observation)

    records = get_price_records(db, "P12345")

    assert result is False
    assert len(records) == 1

@pytest.mark.parametrize(
    "price, expected",
    [
        (0.00, True),
        (0.01, True),
        (19.99, True),
        (999999.99, True),
    ],
)
def test_valid_price_boundaries(price, expected):
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=price,
        currency="USD",
        captured_at=datetime(2026, 10, 12),
    )

    assert validate_price_observation(observation) is expected

@pytest.mark.parametrize(
    "price",
    [
        -0.01,
        -1.00,
        -999999.99,
    ],
)
def test_negative_price_boundaries(price):
    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=price,
        currency="USD",
        captured_at=datetime(2026, 10, 12),
    )

    with pytest.raises(
        ValueError,
        match="price cannot be negative",
    ):
        validate_price_observation(observation)


@pytest.mark.parametrize(
    "previous_price, new_price, expected",
    [
        (20.00, 25.00, True),   # Price increase
        (20.00, 15.00, True),   # Price decrease
        (20.00, 20.00, False),  # No change
        (0.00, 10.00, True),    # Zero to positive
        (10.00, 0.00, True),    # Positive to zero
        (0.00, 0.00, False),    # Zero remains unchanged
    ],
)
def test_price_change_scenarios(
    previous_price,
    new_price,
    expected,
):
    records = [
        PriceRecord(
            id="PR001",
            product_id="P12345",
            retailer_id="R001",
            price=previous_price,
            currency="USD",
            captured_at=datetime(2026, 10, 10),
        )
    ]

    observation = PriceObservation(
        product_id="P12345",
        retailer_id="R001",
        price=new_price,
        currency="USD",
        captured_at=datetime(2026, 10, 12),
    )

    assert has_price_changed(observation, records) is expected
