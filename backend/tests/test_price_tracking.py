from datetime import datetime

from backend.price_tracking import (
    PriceRecord,
    PriceObservation,
    current_price,
    lowest_price,
    highest_price,
    average_price,
    validate_price_observation,
    has_price_changed,
)

import pytest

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
