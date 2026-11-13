# Selected product dashboard

## Try it

Start the local backend and reload the unpacked `extension` folder. Search for `Example Product`, then click its name. You can also Tab to the product name and press Enter or Space.

The existing Product section shows the latest saved name, illustration, retailer, price, rating, brand, Product ID, and product URL. Missing details remain unavailable, and demo products are labeled. **Back to results** restores the same search text/results and focuses the product you opened.

The existing dashboard navigation switches between Product, Reviews, Analysis, and Pricing. A selected-product label stays visible across sections. Reviews, analysis, and price-history connections are still separate work. The existing sample review/analysis preview remains available before selection and after Back, with explicit sample labels. Selecting any product clears that preview and cancels its pending load; unrelated sample data cannot appear as the selected product’s reviews. Existing trust styling, warnings, loading and retry behavior are preserved.

## How it works

- `GET /api/products/{product_id}` looks up the exact ID using a parameterized SQLite query and returns the same field names as search.
- A missing/deleted product returns `404` with an unavailable message; database errors return `503`.
- Selecting a result clears old details before loading fresh data. A delayed response cannot override a newer selection or reopen details after Back.
- Connection/database failures show **Retry product**. An unavailable product directs the user back to search.
- Closing/reloading the popup resets selection. Persistent selection across popup sessions is outside this change.

## Shared state for teammates

Import `productSelection` from `extension/dashboard-state.js` (use `./dashboard-state.js` from a sibling module). `getState()` returns `{status, productId, product, error, unavailable}`; `status` is `idle`, `loading`, `ready`, or `error`.

Use `subscribe(listener)` to receive the current state immediately and subsequent changes. It returns an unsubscribe function. Use `productId` to identify the selection and wait for `ready` before displaying its confirmed `product` data. Clear previous section data on selection changes. `clear()` removes the selected ID and invalidates pending responses. Each section must guard its own future asynchronous review/analysis requests against stale responses.

The existing layout and IDs were retained. Product panel/navigation code lives in `extension/product-dashboard.js`; the shared popup retains the teammate’s review renderer and loader. Coordinate this interface with the dashboard/review teammates during review.

## Validation

```sh
python -m pytest backend/tests/test_product_details.py -v
npm run test:search
```

Backend tests cover two distinct products, exact IDs, missing optional information, updated/deleted records, and database failure/recovery. The Node search command also runs selection-state tests for switching, delayed success/failure, Back, retry, mismatched responses, and subscribers. The shared CI automatically runs these commands when published.

Manual browser checks: select by mouse and keyboard, return to the same results, switch between two products, open the existing tabs, check unavailable products and retry, and leave during a delayed request. Verify no previous details remain and no horizontal overflow appears.

The combined extension was also checked for the retained review preview: trust-score styling, low-confidence/suspicious-review warnings, failure/retry, reloading after Back, and ignoring a delayed preview after selection.

## Pricing switching and recovery (SCRUM-187)

Pricing uses `GET /api/products/{product_id}/pricing`. Selecting another product immediately clears the previous prices and history. Loading, empty results, and request failures have distinct messages; missing prices display **Unavailable**, not zero. Failed requests offer **Retry pricing** for the current selection. Late successes/failures cannot replace a newer selection, retry result, or cleared dashboard. Pricing failures do not prevent the other sections from loading.

`node tests/product-pricing.test.mjs` covers the pricing display and controlled switching/recovery scenarios; these tests also run through `npm test` and the existing search CI command. No real product observations are created by these tests.

Browser check: open a product with saved pricing, switch products, and confirm old values disappear while loading. Try a product without pricing, then stop the backend and refresh to see the failure message. Restart it and retry pricing. Finally, return to search while pricing is loading and confirm the old response does not restore it.
