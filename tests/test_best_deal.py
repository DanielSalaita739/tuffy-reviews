import pytest

from datetime import datetime, timedelta

from backend.price_tracking import PriceRecord

from backend.best_deal import score_product_from_history

from backend.best_deal import (
    calculate_best_deal_score,
    calculate_price_score,
    calculate_review_score,
)


def test_price_score_at_historical_low():
    assert calculate_price_score(80, 80) == 100


def test_price_score_above_historical_low():
    assert calculate_price_score(100, 80) == 80


def test_review_score():
    assert calculate_review_score(4.5) == 90


def test_best_deal_score():
    score = calculate_best_deal_score(
        current_price=100,
        lowest_price=80,
        average_rating=4.5,
    )

    assert score == 84


@pytest.mark.parametrize(
    "current, lowest, rating, expected",
    [
        (100, 100, 5.0, 100),
        (100, 80, 4.5, 84),
        (100, 50, 5.0, 70),
        (100, 100, 0.0, 60),
    ],
)
def test_best_deal_decision_table(
    current,
    lowest,
    rating,
    expected,
):
    assert calculate_best_deal_score(
        current,
        lowest,
        rating,
    ) == expected


@pytest.mark.parametrize(
    "current, lowest, rating",
    [
        (0, 80, 4.5),
        (-100, 80, 4.5),
        (100, -80, 4.5),
        (100, 120, 4.5),
        (100, 80, 6.0),
        (100, 80, float("nan")),
    ],
)
def test_invalid_inputs(current, lowest, rating):
    with pytest.raises(ValueError):
        calculate_best_deal_score(
            current,
            lowest,
            rating,
        )

def test_best_deal_with_price_history():

    now = datetime.now()

    records = [
        PriceRecord(
            id="price-1",
            product_id="product-123",
            retailer_id="amazon",
            price=80.0,
            currency="USD",
            captured_at=now - timedelta(days=2),
        ),
        PriceRecord(
            id="price-2",
            product_id="product-123",
            retailer_id="amazon",
            price=90.0,
            currency="USD",
            captured_at=now - timedelta(days=1),
        ),
        PriceRecord(
            id="price-3",
            product_id="product-123",
            retailer_id="amazon",
            price=100.0,
            currency="USD",
            captured_at=now,
        ),
    ]

    score = score_product_from_history(
        records,
        average_rating=4.5,
    )

    assert score == 84.0
