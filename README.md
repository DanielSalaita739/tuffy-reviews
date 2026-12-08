# TuffyReviews

**Extension → FastAPI → SQLite**. The popup checks connectivity through `GET /health`, which queries SQLite before reporting success.

The search form retrieves stored products by name or saved URL. Select a result to open its basic information in the existing dashboard. The selected Product ID also loads saved reviews and the existing Review Intelligence analysis. The proposed analysis JSON is saved in `contracts/analysis.example.json`.

## Start the API

Requires Python 3.12 (tested) and Chrome or another Chromium browser. From the repository folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r tools/requirements-security.txt
python -m pip install -r backend/requirements-lock.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

On Windows, create the environment with `py -m venv .venv`, then activate with `.venv\Scripts\activate`.

Keep the terminal running. Visit http://127.0.0.1:8000/health to check connectivity or http://127.0.0.1:8000/docs for the API documentation.

Startup creates `backend/data/tuffy.sqlite3` and adds the bundled **Logitech M185 Walmart product** if its saved URL is missing. No separate product-import command is needed. Existing product IDs and fields are preserved. Startup also imports five sourced entries from the combined M185 listing, with variant and excerpt labels and creates a saved-review assessment using the existing authenticity calculator and portable offline text analysis. Repeated startup does not duplicate reviews or overwrite teammate-generated NLP analysis or price history. Each teammate still has their own local database; the database and virtual environment are ignored by Git.

After the one-time Python setup above, use **launch-tuffy-reviews.bat** on Windows or **launch-tuffy-reviews.command** on macOS. On Mac you can also run `bash launch-tuffy-reviews.command` from the repository folder. Both use the same backend startup setup. The Windows launcher opens a separate backend window; the Mac launcher keeps the backend in its current terminal. Check that application startup completes successfully, then open your installed extension. The extension still needs the one-time installation below.

Search **Logitech M185**, or visit https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314 and open the extension. This loads a bundled saved snapshot, not current Walmart data. The Reviews tab shows the five bundled, attributed review entries; Analysis shows a summary, trust factors, and low-confidence warnings based on the saved review subset. This is not live review collection or a full-product assessment. Sentiment uses offline VADER rules; pros/cons are extracted only when the saved text supports them. Startup does not create price history. See [real-product reviews](docs/REAL-PRODUCT-REVIEWS.md) for sources and limitations.

**Demo price history (synthetic).** Startup does not create price history. To show the Pricing tab's history and Best Deal Score for the Logitech M185, run `python -m backend.seed_m185_price_history` from the repository root (use `--db PATH` or `TUFFY_DB_PATH` to pick another database). It saves the bundled product if it is missing and adds three synthetic observations ($14.99, $11.99, $12.99), so the expected result is a $12.99 current price, $11.99 lowest price and a Best Deal Score of 91.38. These are test data, not real Walmart prices. It is safe to repeat, and `python seed_price_history_demo.py` still works.

If preparation fails (for example, invalid bundled JSON or conflicting product identities), startup stops with an error in the backend terminal instead of claiming readiness. Resolve the reported issue before restarting. `TUFFY_DB_PATH` is respected for both setup and API requests. Tests using `create_app()` keep an empty catalog by default; `create_app(..., bootstrap_product=True)` exercises the normal product setup.

## Add the shared sample product

With the virtual environment activated, run `python -m backend.seed_product` from the repository root. This stores the proposed shared sample **Example Product / P12345** in SQLite and safely adds missing image/rating columns to older databases. Repeating the command does not create a duplicate or overwrite existing non-null product details.

See [product information](docs/PRODUCT-INFORMATION.md) for the field definitions, missing-value rules, and team confirmation needed for the shared product choice. See [database search](docs/PRODUCT-SEARCH.md) for the API contract and matching rules.

## Save a real product

The selected product snapshot is **Logitech M185 Wireless Mouse — Swift Gray**
from Walmart and is added automatically during normal backend startup. To intentionally update an existing product from that snapshot, with the virtual environment activated, run:

```sh
python -m backend.import_product backend/real_products/logitech-m185-walmart.json
```

Search **Logitech M185** in the extension afterward. The command saves the source
details as real data and prints its
permanent Product ID. Reimporting the same supported URL updates that record while
preserving its linked reviews, analysis, and price history. The existing search
finds it by name or URL.

See [real product import](docs/REAL-PRODUCT-IMPORT.md) for the JSON format, missing
value rules, source agreement, and verification steps. Importing uses supplied
source data; it does not automatically scrape a website.

## Connect the shared sample to reviews

Run `python -m backend.seed_reviews` to save four sample reviews using the existing Review Aggregation functions. This preserves existing review records. Select **Example Product**, then open **Reviews** to see individual reviews with their text, rating, source, and date, along with loading, empty, and retry states. See [product reviews](docs/PRODUCT-REVIEWS.md) for the API contract, setup, and tests.

## View basic review analysis

The **Analysis** tab displays the selected product's existing Review Intelligence findings, including confidence and sentiment when supplied. Sample data is labeled, and missing analysis is distinguished from request failures. See [review analysis](docs/REVIEW-ANALYSIS.md) for setup, the optional sentiment field, and tests.

## Load the extension

1. Open `chrome://extensions`.
2. Turn on **Developer mode**.
3. Click **Load unpacked** and select this project's `extension` folder.
4. Open TuffyReviews from the Extensions menu.
5. Confirm **Extension, API, and database connected.**

Search **Example Product** or its saved URL to see the database result. Click its name to open product details, then use **Back to results** to return. See [product dashboard](docs/PRODUCT-DASHBOARD.md). Keep the API running. After editing extension files, reload its card and reopen the popup.

## Files

| Location | Purpose |
| --- | --- |
| `extension/` | Dashboard, database search form, and API request helper |
| `backend/main.py` | API startup, health, and product search endpoints |
| `backend/database.py` | SQLite connection and schema initialization |
| `backend/schema.sql` | Starter product and analysis tables |
| `contracts/analysis.example.json` | Proposed JSON for later implementation |
| `backend/tests/` | Setup, connectivity, product information, and search tests |
| `docs/TEAM.md` | Team setup notes |

## Automated Product Search Tests

Run `python -m pytest backend/tests/test_product_search.py -v` to test the real search API with temporary SQLite databases. `npm run test:search` runs the retained standalone sample-search tests and the dashboard selection, review-connection, and extension syntax tests. See [search test instructions](docs/PRODUCT-SEARCH.md#automated-search-tests) for details.

The shared **Tuffy Reviews CI** workflow runs the new search API tests under **Backend Tests**, alongside **Product Search Tests** and **Review Intelligence Tests**, on pull requests and pushes to `main`.

## Pricing Connection Tests

With the backend test dependencies installed in your virtual environment, run from
the repository root (Node.js 18 or newer):

```sh
TUFFY_TEST_PYTHON="$PWD/.venv/bin/python" npm run test:pricing
```

In PowerShell, set `$env:TUFFY_TEST_PYTHON = ".venv\Scripts\python.exe"`, then run
`npm run test:pricing`. Without this setting, the suite uses `python3` (`python`
on Windows). Missing Python dependencies fail the suite rather than skip tests.

The six tests create a temporary SQLite database, capture responses from the real
FastAPI routes using TestClient, and pass those responses through the extension's
API client, dashboard request controller, and pricing renderer. They check:

- Current and lowest prices reach the correct fields, with dates, currencies,
  and retailers preserved in chronological history rows.
- Selecting another product requests its ID and replaces the previous pricing.
- Snapshot-only, missing, and zero prices remain distinct.
- A missing product returns an empty state; invalid saved currencies return an
  error, and retry accepts the corrected response.

These are controlled fixtures, not collected retailer observations. Transport and
DOM elements are simulated; no live server, browser, or existing database is used.
The dedicated command is not yet included in CI; workflow integration is tracked
separately. Real-product verification remains pending saved observations: select
the agreed product in Chrome, compare its Pricing tab with its pricing API
response, and record the product ID, dates, and matching values as evidence.

## Verify

With the virtual environment activated:

```sh
python -m pytest backend/tests -q
```

For a manual check, stop the API, click **Check connection**, and confirm an error appears. Restart the API and check again to confirm recovery.

## Configuration

- Commands run from the repository root.
- If port 8000 is busy, update both the launch command and `extension/api.js`.
- `TUFFY_DB_PATH` optionally selects a different SQLite file.
- Keep the API bound to `127.0.0.1` for local development.
- Dependency ranges are in `backend/requirements-dev.txt`; the lock file records the tested versions.

## References

- [Chrome extension network requests](https://developer.chrome.com/docs/extensions/develop/concepts/network-requests)
- [FastAPI documentation](https://fastapi.tiangolo.com/)

## Dependency security updates

See [remediation and verification](docs/security/REMEDIATION-ASSESSMENT.md) for tested package updates, saved scan evidence, and remaining assessment coverage.
## Dependency security assessment

See [dependency inventory and scanning](docs/security/DEPENDENCY-SCANNING.md) for
isolated pip-audit setup, installed-package inventories, evidence capture, and scope limitations.

### First analysis for a saved product

After real reviews have been saved in the application's `reviews` table under the
selected Product ID, use the existing Review Intelligence environment (including
`backend/requirements-nlp.txt`) to generate its first analysis:

```bash
python -m backend.refresh_product_analysis PRODUCT_ID --create-missing
```

Run this from the repository root using the Python environment that has the NLP
packages installed. The first model load may require a download. The command uses
`TUFFY_DB_PATH`, or `backend/data/tuffy.sqlite3` by default; use `--db PATH` to select
another existing database. Start the backend once first to apply database upgrades.

The explicit `--create-missing` option creates an analysis only after saved review
text has been analyzed successfully. It uses the existing sentiment, summary, and
authenticity functions; it does not collect reviews or insert sample data. Without
reviews it creates nothing, and a model failure leaves no partial analysis. Existing
analyses are regenerated as one consistent result: sentiment, summary, pros, cons,
review count, trust scores, confidence, and individual review explanations all use
the same saved review snapshot. Analysis and explanations are saved in one transaction;
a calculation or save failure preserves the previous result. Refresh the extension to reload saved results. Opening a tab or clicking
its refresh button reads saved data; it does not run the NLP model.

The bundled real product now has an offline assessment using the normal backend dependencies.
The optional transformer command replaces that summary with model-generated findings;
its pinned dependencies require a compatible platform. It is not required to view
the sourced reviews or authenticity results.
