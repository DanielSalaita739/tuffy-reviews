
"""SQLite database connection and initialization utilities."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path


HERE = Path(__file__).resolve().parent


@contextmanager
def connect(path):
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")

    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(path):
    """Initialize the database and apply additive upgrades."""

    Path(path).parent.mkdir(parents=True, exist_ok=True)

    with connect(path) as db:
        db.executescript((HERE / "schema.sql").read_text())
        db.execute("BEGIN IMMEDIATE")

        # Existing SQLite files need additive upgrades because
        # CREATE TABLE does not add columns to existing tables.
        columns = {
            row["name"]
            for row in db.execute("PRAGMA table_info(products)")
        }

        if "image_path" not in columns:
            db.execute(
                "ALTER TABLE products ADD COLUMN image_path TEXT"
            )

        if "rating" not in columns:
            db.execute(
                """
                ALTER TABLE products
                ADD COLUMN rating REAL
                CHECK (rating BETWEEN 0 AND 5)
                """
            )

        review_columns = {row["name"] for row in db.execute("PRAGMA table_info(reviews)")}
        if "is_excerpt" not in review_columns:
            db.execute(
                "ALTER TABLE reviews ADD COLUMN is_excerpt INTEGER "
                "NOT NULL DEFAULT 0 CHECK (is_excerpt IN (0, 1))"
            )

        analysis_columns = {
            row["name"]
            for row in db.execute("PRAGMA table_info(analyses)")
        }

        if "sentiment" not in analysis_columns:
            db.execute(
                """
                ALTER TABLE analyses
                ADD COLUMN sentiment TEXT
                CHECK (
                    sentiment IN (
                        'positive',
                        'negative',
                        'neutral',
                        'mixed'
                    )
                )
                """
            )

        # Sprint 5: Store authenticity explanations
        # without modifying the existing analyses table.
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS
            review_authenticity_explanations (
                product_id TEXT PRIMARY KEY,
                breakdown_json TEXT NOT NULL,
                confidence_explanation TEXT NOT NULL,
                review_results_json TEXT NOT NULL,
                FOREIGN KEY (product_id)
                    REFERENCES products(product_id)
            )
            """
        )
