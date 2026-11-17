# Real product reviews and analysis

Normal backend startup now prepares the saved Logitech M185 product, imports five
attributed review entries, and creates a saved-review assessment with authenticity and offline text analysis. Select
**Logitech M185** through saved-product search or open the supported Walmart product
page and the extension. Reviews and Analysis use the same saved Product ID.
Teammates need the updated code and normal backend setup; no manual database edits
or separate seed command are required.

## Source and coverage

- Product: Logitech M185 Swift Gray, Walmart item `16207314`.
- Product page: https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314
- Review source: https://www.walmart.com/reviews/product/16207314
- Snapshot: `backend/real_products/logitech-m185-reviews.json`, captured November 16, 2026.
- Coverage: two complete Grey-variant reviews and three short, explicitly labeled
  Blue-variant excerpts (Peggy, Kyle, and PAUL). These are genuine sourced reviews, not sample
  fixtures. They are a small saved subset, not a live feed or a representative survey
  of all customers. The source page includes reviews for other variants as well.

The importer retains reviewer names, dates, ratings, purchase-verification flags,
and source links. Internal IDs are stable content hashes, not claimed Walmart IDs.
It validates the snapshot and product association before inserting anything. It
adds missing rows without replacing existing reviews, and avoids duplicates on
restart, including matching reviews previously saved under teammate IDs.

## What the assessment means

The basic assessment uses the existing Review Intelligence authenticity calculator
on **all reviews currently saved for this product**. It saves the trust score,
suspicious-review percentage, review count, low-data confidence, factor explanations,
and individual review reasons together with a transparent summary of the stored
ratings and snapshot coverage. Scores are heuristic indicators, not proof that a
review is authentic or fake. This selected subset cannot support broad product conclusions.

Text sentiment uses [VADER](https://github.com/cjhutto/vaderSentiment), a packaged
lexicon and rules, through the existing sentiment aggregation and aspect-extraction
code. No model download is needed. The summary explicitly names this method and
shows its positive/negative/neutral counts. Text sentiment is independent of the
star rating; implicit complaints and sarcasm can be missed. Pros/cons are extracted
only from supported aspects in the text. Excerpt-based findings may omit context from the full reviews. Missing optional findings do not hide
reviews or other analysis results. No sample analysis is substituted for a real product. Existing teammate
NLP analysis is preserved, including its original analyzed count; the dashboard
identifies differences between that count and the current saved-review count.

## Adding review data and refreshing

The selected product's database ID is normally
`P7d1fe930a95f58ab942b45b9ad2084c3`; startup preserves an existing ID for the same
saved product URL. Use that actual ID for any later imports or analysis.

To import another validated snapshot for this supported product, or recompute the
basic assessment after adding saved reviews, run from the repository root:

```sh
python -m backend.saved_review_pipeline PRODUCT_ID backend/real_products/logitech-m185-reviews.json
```

The command accepts `--db PATH` and respects `TUFFY_DB_PATH`. Review insertion and
basic assessment generation are one transaction. It updates its own basic
assessment but preserves external NLP analysis. It does not download reviews.

To replace the offline summary with the existing optional transformer analysis,
use its NLP environment and command:

```sh
python -m backend.refresh_product_analysis PRODUCT_ID --create-missing
```

That requires the model and compatible pinned NLP packages. Installation of the
current NLP requirements failed on the Intel Mac used for this change because no
compatible `torch==2.14.1` distribution was available. Normal startup therefore explicitly uses portable VADER analysis instead; it does
not silently pretend the transformer ran. Its dependency is included in both backend
requirements files. No additional NLP installation is needed for the saved-product flow.
After changes, refresh the extension to reload saved results; the UI refresh reads
saved data rather than collecting reviews or running NLP.

## Verification

Automated integration tests use the actual bundled snapshot with temporary
databases and check both API responses, repeated startup, product isolation,
invalid inputs, existing-data preservation, duplicate detection, recalculation, and
transaction rollback when analysis fails. Existing dashboard tests cover request
failures, retry, switching products, stale responses, and missing optional fields.

A browser check against a running backend and a fresh temporary database verifies
name and saved-page-URL selection (plus automatic detection with a supplied active-tab URL), five rendered review cards with source links,
the matching analysis count, offline sentiment and summary, low confidence and explanations, and Back.
This validates the saved snapshot flow; it does not establish live review collection,
NLP model accuracy, or complete review coverage.
