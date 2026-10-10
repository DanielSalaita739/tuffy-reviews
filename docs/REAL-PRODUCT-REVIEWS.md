# Connect a real product to reviews and analysis

## Current status

The extension uses the existing review and analysis endpoints with the selected
product's permanent ID. Search and opening the Walmart page select the same record.
The connection is tested with synthetic teammate outputs in temporary databases.
Those tests do not establish that real reviews have been collected or analyzed.

On October 9, 2026, the local Logitech M185 record had zero saved reviews and no
analysis. Real-data acceptance remains pending until Matthew and Jakob provide
their results. Do not mark the demonstration complete based on fixtures.

## Team handoff

- Product: Walmart Logitech M185 Swift Gray, item `16207314`.
- Saved Product ID: `P7d1fe930a95f58ab942b45b9ad2084c3`.
- Source: `https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314`.
- Matthew saves collected reviews in `reviews` using that `product_id` and the
  existing review fields (including source and source URL when available).
- Jakob saves his generated findings in `analyses` using the same `product_id`.
  His `total_reviews` must describe the reviews actually analyzed; the extension
  does not replace it with the count of saved rows.
- Allen passes the ID through selection, retrieves both responses, and displays
  the returned data and its availability. Collection, review filtering, and
  analysis generation remain with their feature owners.

Existing endpoints:

```text
GET /api/products/{productId}/reviews
GET /api/products/{productId}/analysis
```

The review response has `productId` and a `reviews` array whose entries also carry
that ID. Analysis supplies `productId`, `productName`, `summary`, `sentiment`,
`pros`, `cons`, `confidence`, `trustScore`, `suspiciousReviewPercentage`,
`totalReviews`, and `isSample`. See the existing response models in
`backend/product_reviews.py` and `backend/review_intelligence.py`.

Use the existing storage/API contracts. Do not change sample seed files to attach
their output to the real product. The backend's sample flag reflects the product
record, so incorrectly labeled data must be corrected by its owner.

## Expected behavior

- Reviews and analysis load independently for the same Product ID.
- Both tabs show **Saved reviews** and **Reviews used in analysis**. A count
  difference is labeled without assuming why it differs.
- Missing reviews show an empty-review message. Missing analysis shows an
  unavailable-summary/analysis message. Failed requests offer the existing retry
  controls, independently of the other section.
- Wrong-product responses and explicitly sample analysis for real products are
  rejected. Real products never fall back to built-in sample findings.
- Selecting another product or returning to search clears old findings. Delayed
  successes and failures cannot restore the previous product's analysis.
- Summary, sentiment, confidence, pros/cons, and trust information are displayed
  as supplied. This connection does not generate or recalculate findings.

## Verify after teammate data is available

1. Confirm the same Product ID is used in all three database tables.
2. Start the backend against that database and reload the unpacked extension.
3. Open the supported Walmart product page, then the extension. In **Reviews**,
   compare the saved text, source, rating, and date with the collected data.
4. In **Analysis**, compare the findings and analyzed count with Jakob's results.
   Confirm neither tab shows sample analysis for this real product.
5. Go back and search `Logitech M185`; confirm the same reviews and analysis.
6. Switch to a second product and verify that no Logitech findings remain.
7. Check a product with missing reviews or analysis. One section's missing data
   must not hide available data in the other.

## Validation performed

- `python -m pytest -q`: 161 passed, including a temporary-database handoff test
  covering name/page lookup, product isolation, sample separation, differing
  counts, and missing data.
- `npm run test:search` and `npm run test:intelligence`: passed. Analysis state
  tests cover wrong IDs, sample rejection, independent failures, retry, Back,
  switching, late responses, and count labeling.
- An isolated Chrome smoke test passed with the actual popup, a simulated tab
  URL, and a temporary API/database containing synthetic reviews and analysis.
  It verified rendered findings/counts, product switching, missing analysis,
  sample rejection, independent request failures, and analysis retry. No test
  records were added to the user's database.
- The Product Search CI job includes the new analysis-state tests. The Backend
  Tests job discovers the new integration test.

These results use controlled data; real-data acceptance must be recorded after
the teammate handoff and the manual checks above.
