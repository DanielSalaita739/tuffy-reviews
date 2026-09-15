from dataclasses import dataclass
from datetime import datetime


@dataclass
class PriceRecord:
    id: str
    product_id: str
    retailer_id: str
    price: float
    currency: str
    captured_at: datetime


def current_price(records):
    return records[-1].price


def lowest_price(records):
    return min(record.price for record in records)


def highest_price(records):
    return max(record.price for record in records)


def average_price(records):
    return sum(record.price for record in records) / len(records)
