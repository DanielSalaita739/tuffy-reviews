import math
import re
from backend.price_tracking import (
    current_price,
    lowest_price,
)

def calculate_price_score(current_price, lowest_price):
    """Calculate a price score between 0 and 100."""

    if not all(
        math.isfinite(value)
        for value in (current_price, lowest_price)
    ):
        raise ValueError("Prices must be finite numbers")

    if current_price <= 0 or lowest_price <= 0:
        raise ValueError("Prices must be greater than zero")

    if lowest_price > current_price:
        raise ValueError(
            "Historical lowest price cannot exceed current price"
        )

    return min(100.0, (lowest_price / current_price) * 100)


def calculate_review_score(average_rating):
    """Convert a five-star rating to a score out of 100."""

    if not math.isfinite(average_rating):
        raise ValueError("Rating must be a finite number")

    if not 0 <= average_rating <= 5:
        raise ValueError("Rating must be between 0 and 5")

    return (average_rating / 5) * 100


def calculate_best_deal_score(
    current_price,
    lowest_price,
    average_rating,
):
    """Combine price and review quality into a weighted score."""

    price_score = calculate_price_score(
        current_price,
        lowest_price,
    )

    review_score = calculate_review_score(
        average_rating,
    )

    best_deal_score = (
        price_score * 0.60
        + review_score * 0.40
    )

    return round(best_deal_score, 2)

def score_product_from_history(records, average_rating):
    """
    Calculate Best Deal Score using existing price history.

    records: List of PriceRecord objects
    average_rating: Product rating between 0 and 5
    """

    if not records:
        raise ValueError("Price history is required")

    return calculate_best_deal_score(
        current_price=current_price(records),
        lowest_price=lowest_price(records),
        average_rating=average_rating,
    )


class InvalidSavedPricing(Exception):
    """Saved price rows are malformed, so no score should be calculated."""


def validate_saved_history(records):
    """Reject stored prices or currencies that cannot be compared safely.

    A price of zero is valid stored data (it is only unusable for the
    score formula), so it is not rejected here.
    """
    for record in records:
        price = record.price
        if (
            isinstance(price, bool)
            or not isinstance(price, (int, float))
            or not math.isfinite(price)
            or price < 0
        ):
            raise InvalidSavedPricing("Saved pricing contains an invalid amount.")

        if not isinstance(record.currency, str) or not re.fullmatch(
            r"[A-Z]{3}", record.currency
        ):
            raise InvalidSavedPricing("Saved pricing contains an invalid currency.")

    if len({record.currency for record in records}) > 1:
        raise InvalidSavedPricing(
            "Saved prices use multiple currencies and cannot be compared."
        )
