import sqlite3

import pytest

from backend.database import connect, initialize


def test_invalid_rating_rejected_by_database(tmp_path):
    database_path = tmp_path / "security_test.db"
    initialize(database_path)

    with connect(database_path) as db:
        db.execute(
            """
            INSERT INTO products (product_id, product_name)
            VALUES (?, ?)
            """,
            ("P100", "Security Test Product"),
        )

    with pytest.raises(sqlite3.IntegrityError):
        with connect(database_path) as db:
            db.execute(
                """
                INSERT INTO reviews (
                    review_id,
                    product_id,
                    source_retailer,
                    review_text,
                    review_date,
                    rating
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "R100",
                    "P100",
                    "Amazon",
                    "Invalid rating test",
                    "2026-10-26",
                    6,
                ),
            )

    with connect(database_path) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM reviews"
        ).fetchone()[0]

    assert count == 0

def test_empty_review_text_rejected_by_database(tmp_path):
    database_path = tmp_path / "security_test.db"
    initialize(database_path)

    with connect(database_path) as db:
        db.execute(
            """
            INSERT INTO products (product_id, product_name)
            VALUES (?, ?)
            """,
            ("P100", "Security Test Product"),
        )

    with pytest.raises(sqlite3.IntegrityError):
        with connect(database_path) as db:
            db.execute(
                """
                INSERT INTO reviews (
                    review_id,
                    product_id,
                    source_retailer,
                    review_text,
                    review_date,
                    rating
)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "R101",
                    "P100",
                    "Amazon",
                    "   ",
                    "2026-10-26",
                    5,
                ),
            )

    with connect(database_path) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM reviews"
        ).fetchone()[0]

    assert count == 0

def test_invalid_product_id_rejected(tmp_path):
    database_path = tmp_path / "security_test.db"
    initialize(database_path)

    with pytest.raises(sqlite3.IntegrityError):
        with connect(database_path) as db:
            db.execute(
                """
                INSERT INTO reviews (
                    review_id,
                    product_id,
                    source_retailer,
                    review_text,
                    review_date,
                    rating
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "R200",
                    "NONEXISTENT_PRODUCT",
                    "Amazon",
                    "Valid review text",
                    "2026-10-26",
                    5,
                ),
            )

    with connect(database_path) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM reviews"
        ).fetchone()[0]

    assert count == 0