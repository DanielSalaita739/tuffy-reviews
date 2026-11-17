
"""Calculate review statistics from reviews stored in SQLite."""

from review_aggregation import aggregate_reviews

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

    # Convert SQLite records into the format expected by
    # the teammate-owned aggregation function.
    reviews = [
        {
            "review_id": row["review_id"],
            "review_rating": int(row["rating"]) if float(row["rating"]).is_integer() else row["rating"],
        }
        for row in rows
        if row["rating"] is not None
    ]

    statistics = aggregate_reviews(reviews)
    # An absent rating excludes a review from rating calculations, not the
    # saved-review count. Preserve the existing zero-average empty-data contract.
    statistics["total_reviews"] = len(rows)
    return statistics
