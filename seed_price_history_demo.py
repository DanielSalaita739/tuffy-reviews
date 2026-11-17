from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from backend import database
from backend.price_tracking import PriceRecord, save_price_record

# Synthetic historical observations for Sprint 5 testing.
# These are NOT verified Walmart historical prices.

PRODUCT_ID = "P7d1fe930a95f58ab942b45b9ad2084c3"
RETAILER_ID = "Walmart"

DB_PATH = database.HERE / "data" / "tuffy.sqlite3"

SAMPLE_PRICES = [
    (14.99, "2026-11-12T12:00:00+00:00"),
    (11.99, "2026-11-14T12:00:00+00:00"),
    (12.99, "2026-11-16T12:00:00+00:00"),
]

with database.connect(DB_PATH) as db:
    for price, timestamp in SAMPLE_PRICES:
        # Deterministic IDs prevent inserting the same demo records twice.
        record_id = "DEMO-" + str(
            uuid5(NAMESPACE_URL, f"{PRODUCT_ID}:{RETAILER_ID}:{timestamp}")
        )

        existing = db.execute(
            "SELECT 1 FROM price_records WHERE id = ?",
            (record_id,),
        ).fetchone()

        if existing:
            print(f"Skipping existing observation: {timestamp}")
            continue

        record = PriceRecord(
            id=record_id,
            product_id=PRODUCT_ID,
            retailer_id=RETAILER_ID,
            price=price,
            currency="USD",
            captured_at=datetime.fromisoformat(timestamp),
        )

        save_price_record(db, record)
        print(f"Inserted synthetic observation: ${price:.2f} at {timestamp}")

print("Sprint 5 demo price history is ready.")
