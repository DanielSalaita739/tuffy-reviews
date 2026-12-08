"""Read the selected product's saved Review Aggregation data."""
from fastapi import HTTPException
from pydantic import BaseModel, Field

from . import database


class ProductReview(BaseModel):
    reviewId: str
    productId: str
    reviewerName: str | None
    rating: float | None
    title: str | None
    text: str
    date: str | None
    verifiedPurchase: bool | None
    source: str | None
    sourceUrl: str | None
    isExcerpt: bool = Field(default=False, exclude=True)


class ProductReviews(BaseModel):
    productId: str
    reviews: list[ProductReview]


def get_product_reviews(path, product_id):
    with database.connect(path) as db:
        # Use one snapshot for the product and its reviews, including deletion checks.
        db.execute("BEGIN")
        product = db.execute(
            "SELECT product_id FROM products WHERE product_id = ?", (product_id,)
        ).fetchone()
        if product is None:
            raise HTTPException(404, "This product is no longer available. Return to search results.")
        rows = db.execute(
            "SELECT * FROM reviews WHERE product_id = ? ORDER BY review_date DESC, review_id",
            (product_id,),
        ).fetchall()
    return ProductReviews(productId=product_id, reviews=[
        ProductReview(
            reviewId=row["review_id"], productId=row["product_id"],
            reviewerName=row["reviewer_name"], rating=row["rating"],
            title=row["review_title"], text=row["review_text"], date=row["review_date"],
            verifiedPurchase=row["verified_purchase"], source=row["source_retailer"],
            sourceUrl=row["source_url"],
            isExcerpt=row["is_excerpt"],
        ) for row in rows
    ])
