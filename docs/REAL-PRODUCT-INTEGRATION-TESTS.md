# Real-product integration tests

These tests protect the Sprint 3 connection from a saved product to its search
result, dashboard details, reviews, and analysis. They use the committed Walmart
Logitech M185 snapshot and synthetic review/analysis fixtures in temporary SQLite
databases. They do not fetch Walmart, download a sentiment model, or write to the
local demonstration database. Synthetic review fixtures are not collected customer
reviews or evidence that the real-data demonstration is complete.

## Coverage

| Requirement | Automated coverage |
| --- | --- |
| Save and reimport without duplicate products | `backend/tests/test_real_product_import.py`; `test_real_product_integration.py` also checks the complete dashboard after repeated imports and an API restart. |
| Match the supported webpage/name/URL to the permanent Product ID | `backend/tests/test_saved_product_page.py` checks full, short, and tracked Walmart URLs; `tests/saved-page-product.test.mjs` checks the extension's page-to-selection connection. |
| Preserve reviews and analysis | `backend/tests/test_real_product_review_connection.py` checks product-specific API responses. The new integration test reimports an updated product, checks both API connections, and verifies a second product stays unchanged. |
| Missing information and failures | Import validation and missing optional data are covered in `test_real_product_import.py`; missing reviews/analysis in `test_real_product_review_connection.py`. New integration cases confirm rejected updates preserve existing data and a failed reviews or analysis table returns 503 while the other section remains readable. |
| Refresh, product switching, and connection errors | `tests/product-refresh.test.mjs` and `tests/api-client.test.mjs` are included again in the Product Search CI command and the local test commands. Existing selection/reviews/analysis tests cover stale responses and independent section failures. |

## Run locally

From the repository root, activate the Python virtual environment and use Node 24:

```sh
npm run test:search
npm run test:intelligence
python -m pytest -v --junitxml=backend-test-results.xml
```

For the focused backend integration coverage:

```sh
python -m pytest backend/tests/test_real_product_import.py backend/tests/test_saved_product_page.py backend/tests/test_real_product_review_connection.py backend/tests/test_real_product_integration.py -v
```

## CI and evidence

The existing `.github/workflows/ci.yml` runs on pull requests targeting `main` and
pushes to `main` (including merges). Product Search Tests runs `npm run test:search`;
Backend Tests discovers all Python tests, including the new integration file.

The backend test step runs pytest directly with no failure suppression. A failing
assertion gives a nonzero exit status and fails that job. Its summary and JUnit XML
upload run even when tests fail, if pytest produced the report.

After pushing this change, open **Actions → Tuffy Reviews CI → the run**:

- **Product Search Tests → Run product search tests** shows the frontend results.
- **Backend Tests → Run automated tests** shows individual backend results.
- **Summary** shows the job outcome and tested commit; **Artifacts →
  backend-test-results** contains the JUnit XML report.

Local verification on October 12, 2026:

- 229 Python tests passed (two upstream TestClient deprecation warnings).
- 133 Product Search tests and 27 Review Intelligence tests passed.
- The broader extension command passed 135 tests, including the same 133 Product
  Search tests plus two extension-framework tests.
- In a disposable copy of the backend, a deliberate regression deleted linked
  reviews on reimport. The new preservation test failed, pytest exited with status
  1, and JUnit recorded the failure. The repository was not mutated for this check.
- Workflow YAML parsing and whitespace validation passed.

The updated workflow has not yet run on GitHub; confirm the run and artifact after
this branch is pushed. Passing controlled tests does not establish live-source
availability or the presence of actual collected reviews and generated analysis.

## Separate manual live-source check

Keep this check separate from automated CI:

1. Open the recorded [Walmart product page](https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314).
   Confirm the product page is accessible and identify the Logitech M185.
2. With the local API running and the extension loaded, open the extension on that
   tab. Confirm it selects the saved product with ID
   `P7d1fe930a95f58ab942b45b9ad2084c3`. Search by name and URL and confirm the same ID.
3. Compare saved details with the recorded snapshot. Record any changed live
   details rather than treating the saved price/rating as a live offer.
4. Check Reviews and Analysis. If real teammate data is absent, record that
   limitation; do not count synthetic fixture results as proof of live reviews.
5. Record the date, tested commit, steps, actual results, and remaining limitations
   in the dashboard-flow test evidence and link it from the Jira item.
