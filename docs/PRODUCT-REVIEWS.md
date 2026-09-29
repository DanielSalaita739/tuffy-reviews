# Selected product → saved reviews

## Behavior

Selecting a database search result loads `/api/products/{productId}/reviews` after the product itself loads. The Reviews tab reports the saved review count, no saved reviews, or a request failure with **Retry reviews**. Individual review cards show the full review text, rating, source, and stored date. Optional titles and reviewer names are shown when available. Missing rating, source, or date is labeled Unavailable; missing titles use numbered review headings. Whitespace-only text shows No written review provided. Long text and unbroken strings wrap within the popup, and line breaks are retained. Review content is inserted as plain text, so markup cannot execute as HTML. The existing summary and analysis remain separate.

`productReviews` in `extension/dashboard-state.js` exposes `getState()`, `subscribe(listener)` and `retry()` for the dashboard teammate. State contains `status`, `productId`, `reviews`, and `error`. Status is `idle`, `waiting` (product loading), `loading`, `ready`, `empty`, or `error`. Changing products or using Back clears old data immediately. Request versions prevent late successes and failures, including old retries, from replacing the latest state. Both the response ID and every review's ID must match the selected product.

## Review Aggregation contract

`GET /api/products/P12345/reviews` returns:

```json
{
  "productId": "P12345",
  "reviews": [{
    "reviewId": "P12345_Amazon_0",
    "productId": "P12345",
    "reviewerName": null,
    "rating": 5,
    "title": null,
    "text": "I love this product. It works perfectly.",
    "date": "2023-07-01",
    "verifiedPurchase": null,
    "source": "Amazon",
    "sourceUrl": null
  }]
}
```

This example shows one row; the sample setup stores four. Rows come from the existing SQLite `reviews` table, filtered by the selected ID and ordered by date descending, then review ID. Optional data stays null. An existing product without reviews returns HTTP 200 with an empty array. A missing/deleted product returns 404. A database failure returns 503 and is never converted into an empty result.

The sample importer reuses `collect_reviews` and `remove_duplicates` from the teammate's `review_aggregation.py`. It maps normalized `review_rating`, `review_text`, `review_date`, and `source` into the existing table's `rating`, `review_text`, `review_date`, and `source_retailer` columns. The ID is the shared sample product's **P12345**, rather than the standalone demonstration's 12345. This is sample data, not live retailer collection. Other products receive only their own saved rows.

Review Intelligence's `/analysis` endpoint and existing summary/pros/cons stay separate. The saved-review count is based on actual rows; the independently seeded analysis may describe a different sample count. Loading saved reviews does not generate analysis or change its figures.

## Try it locally

From the repository root with the virtual environment activated:

```sh
python -m backend.seed_reviews
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

The explicit seed command also ensures the shared demo product exists, preserves existing review edits, and can be repeated without duplicates. It refuses to attach samples to a conflicting non-demo product. API startup and reads do not seed data. `--db` or `TUFFY_DB_PATH` can select a separate test database.

Reload the unpacked extension, search **Example Product**, select it, and open **Reviews**. Expect **4 saved reviews loaded for this product** in a newly seeded database. Below the count, four individual review cards show the saved text, rating, source, and date. The rest of the tab still displays the existing Review Intelligence summary when available. If analysis is absent, the saved-review connection still works.

## Verification

```sh
python -m pytest backend/tests/test_product_reviews.py -v
npm run test:search
```

Tests use temporary databases and cover correct product matching, empty data vs. failures, recovery, persistence, idempotent seeding, deleting a product, invalid responses, switching products, Back, and delayed requests. The existing Backend Tests and Product Search Tests CI jobs include these tests. Extension syntax checks catch invalid JavaScript and leftover merge-conflict markers before they reach the popup.
