from datetime import datetime, timedelta, timezone

from . import database
from .price_tracking import (
    PriceObservation,
    process_price_observation,
)


def main():
    db_path = database.HERE / "data" / "tuffy.sqlite3"

    with database.connect(db_path) as db:
        product = db.execute(
            """
            SELECT product_id, retailer, currency
            FROM products
            WHERE is_demo = 1
            ORDER BY product_id
            LIMIT 1
            """
        ).fetchone()

        if product is None:
            raise ValueError(
                "No demo product found. Run backend.seed_product first."
            )

        product_id = product["product_id"]

        # Use the retailer identifier associated with the demo product.
        retailer_id = product["retailer"] or "demo-retailer"
        currency = product["currency"] or "USD"

        now = datetime.now(timezone.utc)

        observations = [
            (80.0, now - timedelta(days=2)),
            (90.0, now - timedelta(days=1)),
            (100.0, now),
        ]

        for price, captured_at in observations:
            observation = PriceObservation(
                product_id=product_id,
                retailer_id=retailer_id,
                price=price,
                currency=currency,
                captured_at=captured_at,
            )

            saved = process_price_observation(
                db,
                observation,
            )

            print(
                f"Price: ${price:.2f} | "
                f"Saved: {saved}"
            )

        print(f"\nProduct ID: {product_id}")
        print(f"Retailer ID: {retailer_id}")


if __name__ == "__main__":
    main()
