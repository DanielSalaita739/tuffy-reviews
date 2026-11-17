
"""Refresh stored Review Intelligence using customer review NLP.

Usage:
    python -m backend.refresh_product_analysis PRODUCT_ID
    python -m backend.refresh_product_analysis PRODUCT_ID --db path/to/database.sqlite3
"""

import argparse
import os
import sqlite3
from pathlib import Path

from fastapi import HTTPException

from .database import HERE
from .review_analysis_refresh import refresh_review_analysis


def main():
    parser = argparse.ArgumentParser(
        description="Generate and save NLP Review Intelligence insights."
    )

    parser.add_argument(
        "product_id",
        help="Product ID to refresh",
    )

    parser.add_argument(
        "--db",
        type=Path,
        default=Path(
            os.getenv(
                "TUFFY_DB_PATH",
                str(HERE / "data" / "tuffy.sqlite3"),
            )
        ),
        help="Path to the existing SQLite database",
    )

    parser.add_argument(
        "--create-missing", action="store_true",
        help="Create the first analysis from saved reviews if none exists (no sample fallback).",
    )
    args = parser.parse_args()

    try:
        updated = refresh_review_analysis(
            args.db,
            args.product_id,
            create_missing=args.create_missing,
        )
    except (HTTPException, sqlite3.Error, ValueError, OSError) as error:
        parser.exit(
            1,
            f"Review analysis refresh failed: {error}\n",
        )

    if updated:
        print(
            f"Review Intelligence refreshed for {args.product_id}"
        )
    else:
        print(
            f"No usable review text for {args.product_id}. "
            "Existing analysis preserved."
        )


if __name__ == "__main__":
    main()
