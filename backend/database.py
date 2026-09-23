import sqlite3
from contextlib import contextmanager
from pathlib import Path


HERE = Path(__file__).resolve().parent


@contextmanager
def connect(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as db:
        db.executescript((HERE / "schema.sql").read_text())

        # Existing SQLite files need additive upgrades; CREATE TABLE does not
        # add columns to a table that already exists. Preserve rows and links.
        columns = {row["name"] for row in db.execute("PRAGMA table_info(products)")}
        if "image_path" not in columns:
            db.execute("ALTER TABLE products ADD COLUMN image_path TEXT")
        if "rating" not in columns:
            db.execute("ALTER TABLE products ADD COLUMN rating REAL CHECK (rating BETWEEN 0 AND 5)")
