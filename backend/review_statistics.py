
"""Calculate review statistics from reviews stored in SQLite."""

from .review_aggregation import aggregate_reviews
from . import database


def get_review_statistics(path, product_id):
    """Aggregate the stored reviews for a selected product."""

    with database.connect(path) as db:
        rows = db.execute(
            """
            SELECT review_id, rating
            FROM reviews
            WHERE product_id = ?
            """,
            (product_id,),
        ).fetchall()

    # SCRUM-236: Use the shared backend aggregation
    # implementation for integer and fractional ratings.
    reviews = [
        {
            "review_id": row["review_id"],
            "review_rating": row["rating"],
        }
        for row in rows
        if row["rating"] is not None
    ]

    statistics = aggregate_reviews(reviews)

    # Preserve the existing total saved-review count.
    # Unrated reviews are excluded from rating calculations.
    statistics["total_reviews"] = len(rows)

    return statistics
