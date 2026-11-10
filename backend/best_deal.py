import math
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
