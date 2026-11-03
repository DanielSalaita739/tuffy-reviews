"""Read-only dashboard adapter over the existing Price Tracking component."""
import math
import re
from datetime import timezone

from fastapi import HTTPException

from . import database
from .price_tracking import current_price, lowest_price, get_price_records


def get_product_pricing(path, product_id):
    with database.connect(path) as db:
        db.execute('BEGIN')
        product = db.execute(
            'SELECT price, currency FROM products WHERE product_id = ?', (product_id,)
        ).fetchone()
        if product is None:
            raise HTTPException(404, 'This product is no longer available.')
        try:
            records = get_price_records(db, product_id)
            # Legacy naive timestamps use UTC; explicit offsets retain their instant.
            records.sort(key=lambda r: (
                r.captured_at.replace(tzinfo=timezone.utc) if r.captured_at.tzinfo is None
                else r.captured_at.astimezone(timezone.utc), r.id))
        except (ValueError, TypeError):
            raise HTTPException(503, 'Saved pricing contains an invalid observation date.') from None

    def valid_price(value):
        return value is None or (isinstance(value, (int, float)) and math.isfinite(value) and value >= 0)

    def valid_currency(value):
        return value is None or (isinstance(value, str) and re.fullmatch(r'[A-Z]{3}', value))

    if any(not valid_price(r.price) or r.price is None or not valid_currency(r.currency)
           or r.currency is None for r in records):
        raise HTTPException(503, 'Saved pricing contains invalid amounts or currencies.')
    if len({r.currency for r in records}) > 1:
        raise HTTPException(503, 'Saved prices use multiple currencies and cannot be compared.')
    price = current_price(records) if records else product['price']
    currency = records[-1].currency if records else product['currency']
    if not valid_price(price) or not valid_currency(currency):
        raise HTTPException(503, 'Saved pricing contains invalid amounts or currencies.')
    return {
        'productId': product_id,
        'price': price,
        'lowestPrice': lowest_price(records) if records else None,
        'currency': currency,
        'history': [dict(productId=product_id, price=r.price, currency=r.currency,
                         retailer=r.retailer_id, capturedAt=(
                             r.captured_at if r.captured_at.tzinfo else
                             r.captured_at.replace(tzinfo=timezone.utc)).isoformat())
                    for r in records],
    }
