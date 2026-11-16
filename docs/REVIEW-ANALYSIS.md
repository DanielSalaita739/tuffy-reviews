# Selected product analysis

The dashboard uses Jakob's existing `GET /api/products/{productId}/analysis` endpoint. It displays the returned findings; it does not generate summaries, calculate sentiment, or recalculate trust scores.

## What appears

- The Analysis tab shows summary, sentiment when supplied, confidence, analysis review count, pros/cons, and the existing trust score/warnings.
- The Reviews tab retains its summary/pros/cons and separate individual saved reviews.
- Both tabs distinguish the number of saved reviews from the number used in the supplied analysis. Different counts are explicitly noted; a failed request shows unavailable, not zero.
- Missing optional findings say Not provided, No summary provided, No pros provided, or No cons provided. Findings are rendered as plain text.
- Low confidence is explicitly identified even when many reviews were used. Fewer than five analyzed reviews produces a separate limited-data warning.
- Demo product analysis is labeled as sample data on both tabs. The independently seeded analysis's review count is not the count of individual reviews saved in SQLite.

## API and database compatibility

The existing analysis fields remain. Two response fields are added:

- `sentiment`: positive, negative, neutral, mixed, or null. Null means the teammate has not provided sentiment; the dashboard does not infer it from a summary or trust score.
- `isSample`: true when the selected product is marked `is_demo` in SQLite.

Startup adds the nullable `analyses.sentiment` column to existing databases without replacing records. The existing analysis seed accepts an optional `sentiment` field; older seed files still work and do not erase a stored sentiment. The shared sample currently has no sentiment.

HTTP 404 means no analysis is available for the product. Database errors or unreadable stored analysis return HTTP 503. Invalid or wrong-product responses are rejected by the extension. Missing analysis is an empty state; failures have a retry button.

The existing built-in demo fallback is retained only for known demo products marked as demo and only when the endpoint returns 404. It is clearly labeled as built-in sample analysis, with unknown confidence and review count shown as Not provided. Network failures and invalid data never silently become sample results.

Selection changes invalidate previous requests and clear the old analysis. Late successes and failures cannot replace the current product's findings. Retry uses the currently selected product.

The shared `productAnalysis` state loads independently from `productReviews` using
the same selected Product ID. An analysis failure never hides successfully loaded
reviews, and a review failure never hides available analysis. A response marked
`isSample: true` is rejected for a real product, even when its Product ID matches.
The current backend derives `isSample` from the product's `is_demo` field; it cannot
detect sample text incorrectly stored as real data. The data owners must preserve
the correct product association and provenance when saving their results.

See [real product review handoff](REAL-PRODUCT-REVIEWS.md) for the chosen product,
saved review sources, startup behavior, and the offline text-analysis method.

## Local setup

With the virtual environment activated, the existing commands are:

```sh
python -m backend.seed_product
python -m backend.seed_analysis
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

The analysis seed is an explicit insert/update of demonstration data; do not use it to preserve a customized analysis record. Normal startup creates an offline sentiment and authenticity assessment for the bundled real Logitech product when no analysis exists; it preserves existing teammate-generated analysis. It uses the bundled VADER lexicon and existing aspect extractor, not the optional transformer model.

Reload the extension, search **Example Product**, select it, and open **Analysis**. Expect a sample-data label, the saved summary/pros/cons, high confidence, and Sentiment: Not provided. This is the existing teammate-provided sample, not a new analysis of the four saved review rows.

## Verification

```sh
python -m pytest -q
npm run test:search
npm run test:intelligence
```

The added API tests cover product matching, sample metadata, optional sentiment, old database upgrades, malformed stored data, and database failure/recovery. Analysis contract tests run through the existing Review Intelligence CI job. Browser checks cover summary/pros/cons display, sentiment, low confidence, sample labels, missing/error/retry states, switching products, delayed success/failure, wrong-product responses, and preservation of the existing review list, current-page detection, and pricing.
