from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4


@dataclass
class PriceRecord:
    id: str
    product_id: str
    retailer_id: str
    price: float
    currency: str
    captured_at: datetime


@dataclass
class PriceObservation:
    product_id: str | None
    retailer_id: str | None
    price: float | None
    currency: str | None
    captured_at: datetime | None


def current_price(records):
    return records[-1].price


def lowest_price(records):
    return min(record.price for record in records)


def highest_price(records):
    return max(record.price for record in records)


def average_price(records):
    return sum(record.price for record in records) / len(records)


def save_price_record(db, record):
    db.execute(
        """
        INSERT INTO price_records (
            id,
            product_id,
            retailer_id,
            price,
            currency,
            captured_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            record.id,
            record.product_id,
            record.retailer_id,
            record.price,
            record.currency,
            record.captured_at.isoformat(),
        ),
    )


def get_price_records(db, product_id):
    rows = db.execute(
        """
        SELECT
            id,
            product_id,
            retailer_id,
            price,
            currency,
            captured_at
        FROM price_records
        WHERE product_id = ?
        ORDER BY captured_at ASC
        """,
        (product_id,),
    ).fetchall()

    return [
        PriceRecord(
            id=row["id"],
            product_id=row["product_id"],
            retailer_id=row["retailer_id"],
            price=row["price"],
            currency=row["currency"],
            captured_at=datetime.fromisoformat(row["captured_at"]),
        )
        for row in rows
    ]


def validate_price_observation(observation: PriceObservation) -> bool:
    if not observation.product_id:
        raise ValueError("product_id is required")

    if not observation.retailer_id:
        raise ValueError("retailer_id is required")

    if observation.price is None:
        raise ValueError("price is unavailable")

    if not isinstance(observation.price, (int, float)):
        raise ValueError("price must be numeric")

    if observation.price < 0:
        raise ValueError("price cannot be negative")

    if not observation.currency:
        raise ValueError("currency is required")

    if observation.captured_at is None:
        raise ValueError("captured_at is required")

    if not isinstance(observation.captured_at, datetime):
        raise ValueError("captured_at must be a datetime")

    return True


def has_price_changed(
    observation: PriceObservation,
    records: list[PriceRecord],
) -> bool:
    retailer_records = [
        record
        for record in records
        if record.retailer_id == observation.retailer_id
    ]

    if not retailer_records:
        return True

    latest_record = max(
        retailer_records,
        key=lambda record: record.captured_at,
    )

    return observation.price != latest_record.price


def process_price_observation(
    db,
    observation: PriceObservation,
) -> bool:
    validate_price_observation(observation)

    records = get_price_records(
        db,
        observation.product_id,
    )

    if is_duplicate_observation(observation, records):
        return False

    if not has_price_changed(observation, records):
        return False

    record = PriceRecord(
        id=str(uuid4()),
        product_id=observation.product_id,
        retailer_id=observation.retailer_id,
        price=observation.price,
        currency=observation.currency,
        captured_at=observation.captured_at,
    )

    save_price_record(db, record)

    return True


def is_duplicate_observation(
    observation: PriceObservation,
    records: list[PriceRecord],
) -> bool:
    return any(
        record.product_id == observation.product_id
        and record.retailer_id == observation.retailer_id
        and record.price == observation.price
        and record.currency == observation.currency
        and record.captured_at == observation.captured_at
        for record in records
    )
