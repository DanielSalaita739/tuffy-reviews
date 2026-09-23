# TuffyReviews — Sprint 1 setup

Infrastructure only: **Extension → FastAPI → SQLite**. The popup checks connectivity through `GET /health`, which queries SQLite before reporting success.

Search, product screens, and review analysis are not implemented. The proposed analysis JSON is saved in `contracts/analysis.example.json` as a reference for future team work.

## Start the API

Requires Python 3.12 (tested) and Chrome or another Chromium browser. From the repository folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-lock.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

On Windows, create the environment with `py -m venv .venv`, then activate with `.venv\Scripts\activate`.

Keep the terminal running. Visit http://127.0.0.1:8000/health to check connectivity or http://127.0.0.1:8000/docs for the API documentation.

Startup creates `backend/data/tuffy.sqlite3` with the starter tables if needed. No sample records are inserted. Existing records are preserved. Each teammate runs their own local database; the database and virtual environment are ignored by Git.

## Add the shared sample product

With the virtual environment activated, run `python -m backend.seed_product` from the repository root. This stores the proposed shared sample **Example Product / P12345** in SQLite and safely adds missing image/rating columns to older databases. Repeating the command does not create a duplicate or overwrite existing non-null product details.

See [product information](docs/PRODUCT-INFORMATION.md) for the field definitions, missing-value rules, and team confirmation needed for the shared product choice. Search integration is a separate task.

## Load the extension

1. Open `chrome://extensions`.
2. Turn on **Developer mode**.
3. Click **Load unpacked** and select this project's `extension` folder.
4. Open TuffyReviews from the Extensions menu.
5. Confirm **Extension, API, and database connected.**

The only control is **Check connection**. After editing extension files, reload its card and reopen the popup.

## Files

| Location | Purpose |
| --- | --- |
| `extension/` | Connection-check popup and API request helper |
| `backend/main.py` | API startup and health endpoint |
| `backend/database.py` | SQLite connection and schema initialization |
| `backend/schema.sql` | Starter product and analysis tables |
| `contracts/analysis.example.json` | Proposed JSON for later implementation |
| `backend/tests/` | Setup and connectivity tests |
| `docs/TEAM.md` | Team setup notes |

## Automated Product Search Tests

Run `npm run test:search` from the repository root. Node.js and npm are required; no package installation, browser, backend, or database is needed. See [search test instructions](docs/PRODUCT-SEARCH.md#automated-search-tests) for coverage and pass/fail behavior.

GitHub also runs these tests on pull requests to `main` and on pushes to `main`. Find the **Product Search Tests** result in the pull request's **Checks** tab or the **Product Search CI** workflow under **Actions**.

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
