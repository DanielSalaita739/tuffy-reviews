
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

    return aggregate_reviews(reviews)
