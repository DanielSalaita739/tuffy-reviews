import logging
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from typing import Annotated
from fastapi import FastAPI, HTTPException, Path as ApiPath
from fastapi.responses import JSONResponse

from . import database
from .import_product import RealProduct, save_real_product
from .saved_review_pipeline import import_review_snapshot
from .product_search import ProductResult, get_product, search_products
from .review_intelligence import ReviewAnalysis, get_review_analysis
from .product_reviews import ProductReviews, get_product_reviews
from .review_statistics import get_review_statistics
from .product_pricing import get_product_pricing
from .review_aggregation import (
    reviews_by_source,
    collect_reviews,
    remove_duplicates,
    aggregate_reviews,
)
from .best_deal import (
    InvalidSavedPricing,
    score_product_from_history,
    validate_saved_history,
)
from .price_tracking import get_price_records, in_chronological_order

ProductId = Annotated[
    str,
    ApiPath(
        min_length=1,
        max_length=100,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Valid product identifier",
    ),
]

def create_app(db_path=None, *, bootstrap_product=False):
    path = Path(db_path or os.getenv("TUFFY_DB_PATH", str(database.HERE / "data" / "tuffy.sqlite3")))

    @asynccontextmanager
    async def lifespan(app):
        database.initialize(path)
        if bootstrap_product:
            source = database.HERE / "real_products" / "logitech-m185-walmart.json"
            try:
                product = RealProduct.model_validate_json(source.read_text(encoding="utf-8"))
                saved = save_real_product(path, product, only_if_missing=True)
                imported = import_review_snapshot(
                    path, saved["product_id"],
                    database.HERE / "real_products" / "logitech-m185-reviews.json",
                )
            except (OSError, ValueError, sqlite3.Error):
                logging.getLogger(__name__).exception(
                    "Could not prepare the saved Walmart product and reviews. Check the bundled JSON and database; startup stopped."
                )
                raise
            logging.getLogger("uvicorn.error").info(
                "Saved Walmart product ready: %s (database: %s). Added %s snapshot reviews; no live collection performed.",
                saved["product_id"], path.resolve(), imported,
            )
        yield

    app = FastAPI(title="TuffyReviews Sprint 1 API", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(sqlite3.Error)
    async def database_error(request, error):
        logging.getLogger(__name__).error("Database request failed", exc_info=error)
        return JSONResponse(status_code=503, content={"detail": "Database unavailable. Check the API terminal."})

    @app.get("/health")
    def health():
        with database.connect(path) as db:
            db.execute("SELECT product_id FROM products LIMIT 1").fetchall()
        return {"status": "ok", "database": "connected"}

    @app.get("/api/products", response_model=list[ProductResult])
    def products(q: str = ""):
        return search_products(path, q)

    @app.get(
    "/api/products/{product_id}/analysis",
    response_model=ReviewAnalysis,
    )
    def product_analysis(product_id: ProductId):
        return get_review_analysis(path, product_id)

    @app.get("/api/products/{product_id}/pricing")
    def product_pricing(product_id: ProductId):
        return get_product_pricing(path, product_id)

    @app.get("/api/products/{product_id}/best-deal")
    def product_best_deal(
        product_id: ProductId,
        retailer_id: str,
    ):
        # Confirm the product exists.
        get_product(path, product_id)

        with database.connect(path) as db:
            try:
                # Only this retailer's history is read and parsed, and it is
                # ordered by real time so "current price" is the latest one.
                retailer_records = in_chronological_order(
                    get_price_records(db, product_id, retailer_id=retailer_id)
                )
            except (ValueError, TypeError, OverflowError):
                raise HTTPException(
                    status_code=503,
                    detail="Saved pricing contains an invalid observation date.",
                ) from None

            if not retailer_records:
                raise HTTPException(
                    status_code=404,
                    detail="No price history found for this retailer",
                )

            # Retrieve the product's average rating.
            row = db.execute(
                "SELECT rating FROM products WHERE product_id = ?",
                (product_id,),
            ).fetchone()

            if row is None or row["rating"] is None:
                raise HTTPException(
                    status_code=422,
                    detail="Product rating is unavailable",
                )

            average_rating = row["rating"]

        try:
            validate_saved_history(retailer_records)
        except InvalidSavedPricing as error:
            raise HTTPException(status_code=503, detail=str(error)) from None

        try:
            score = score_product_from_history(
                retailer_records,
                average_rating,
            )
        except ValueError:
            # Stored data can be valid yet unusable for the formula (for
            # example a $0 price). That means "unavailable", not a crash.
            raise HTTPException(
                status_code=422,
                detail="Best Deal Score cannot be calculated from the saved "
                "prices and rating.",
            ) from None

        return {
            "product_id": product_id,
            "retailer_id": retailer_id,
            "best_deal_score": score,
            "average_rating": average_rating,
            "current_price": retailer_records[-1].price,
            "lowest_price": min(
                record.price for record in retailer_records
            ),
            "currency": retailer_records[-1].currency,
        }


    @app.get("/api/products/{product_id}/reviews", response_model=ProductReviews)
    def product_reviews(product_id: ProductId):
        return get_product_reviews(path, product_id)

    @app.get("/api/products/{product_id}/review-statistics")
    def product_review_statistics(product_id: ProductId):
        get_product(path, product_id)
        return get_review_statistics(path, product_id)

    @app.get("/api/products/{product_id}", response_model=ProductResult)
    def product(product_id: ProductId):
        return get_product(path, product_id)

    @app.get("/api/review-aggregation/demo")
    def review_aggregation_demo():
        product_id = "12345"

        collected_reviews = collect_reviews(
            reviews_by_source,
            product_id
        )

        cleaned_reviews = remove_duplicates(collected_reviews)

        statistics = aggregate_reviews(cleaned_reviews)

        return {
            "product_id": product_id,
            "reviews": cleaned_reviews,
            "aggregation": statistics,
        }

    return app


# The normal Uvicorn entry point prepares the shared product. Tests and other
# callers of the app factory can opt in without polluting isolated test catalogs.
app = create_app(bootstrap_product=True)
