# Open a webpage's saved product

The popup reads the active tab's URL, searches the existing SQLite catalog through
`GET /api/products?q=...`, and opens the matching permanent Product ID using the
existing dashboard. Name search and URL search open that same record. The popup
does not scrape or save a new product, refresh prices, or manufacture reviews.

## Try it

1. Import the [selected Walmart snapshot](REAL-PRODUCT-IMPORT.md) if it is not
   already in your database. Existing sample products remain available.
2. Start (or restart) the backend from the repository root with the virtual
   environment activated: `python -m uvicorn backend.main:app --reload`.
3. Open `chrome://extensions` and reload the unpacked TuffyReviews extension.
4. Open `https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314`
   and open the extension. Its saved dashboard should open automatically with ID
   `P7d1fe930a95f58ab942b45b9ad2084c3`. Displayed prices are the saved snapshot.
5. Choose **Back to results**, search `Logitech M185`, and select it.
   Confirm the Product ID and details are the same. The current-page product name
   is also a keyboard-accessible button that reopens its dashboard.
6. Try `https://www.walmart.com/ip/16207314?utm_source=demo#reviews`. It should
   resolve to the same record. A different item number must not open the mouse.
7. Open a non-product page. The popup should explain that it is unsupported;
   saved-product search should still work. An unsaved Walmart item should show
   a separate not-saved message. Search `Example Product` to check sample data.
8. Stop the backend and choose **Refresh**. Confirm the connection error. Start
   it again and refresh to recover. Switching pages clears the old selection and
   its reviews, analysis, and pricing; delayed responses cannot restore it.

## Matching boundaries

- First supported source: `walmart.com` and `www.walmart.com`, with item URLs
  `/ip/<numeric-item-id>` or `/ip/<slug>/<numeric-item-id>`.
- Full and short links, supported trailing slashes, HTTP/HTTPS, default ports,
  fragments, and `utm_*`, `ref`, and `tag` tracking parameters resolve alike.
- Different item IDs, other hosts, and non-default ports are not aliases.
  Other query parameters are preserved because they may identify a variant or
  offer. An unrecognized variation may need its original saved link.
- Zero matches, multiple matches, a sample-only match, and an unreachable API
  never trigger an automatic product selection. Users can still search manually.
- Only data saved under the selected Product ID is used by the existing dashboard
  sections. Missing real reviews/analysis stay unavailable until those are saved.

## Tests

`npm run test:search` includes the page-connection tests: saved-ID selection,
unsupported/unsaved pages, errors and retry, page changes, and delayed responses
that must not override manual selection or Back.

`python -m pytest backend/tests/test_saved_product_page.py -q` verifies the actual
catalog API with a temporary database: full/short/name lookup, distinct variants,
ambiguous records, and sample-data compatibility. Tests do not contact Walmart.

These run in the existing Product Search Tests and Backend Tests CI jobs.
