# Database product search

The extension sends `GET /api/products?q=...` to the local FastAPI server. The server reads SQLite and returns a JSON array. The popup no longer searches its built-in sample catalog or falls back to it when the API is offline. Click a result’s name (or focus it and press Enter/Space) to open its [product dashboard](PRODUCT-DASHBOARD.md).

## Try it

From the repository root with the virtual environment activated:

```sh
python -m backend.seed_product
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Reload the unpacked extension and open its popup. Search `Example Product`, `demo`, or `https://example.com/products/example-product`. The shared sample has ID `P12345`, an illustration and retailer, but no agreed price or rating; those display as unavailable. Other records already saved in your local database can also appear.

Name matching ignores case and extra spaces. Every search word must occur in the product name or brand. Matching currently scans the small local catalog; indexing and pagination can be added when the catalog grows.

Links match stored URLs only. HTTP/HTTPS, a leading `www.`, trailing slashes, fragments, and tracking parameters (`utm_*`, `ref`, `tag`) are normalized. Other query parameters are preserved because they may identify different products. URL paths remain case-sensitive and nondefault ports must match. No retailer website is fetched and unknown links return no results.

## API response

`GET /api/products?q=Example%20Product` returns:

```json
[{
  "productId": "P12345",
  "productName": "Example Product",
  "brand": "Demo Brand",
  "retailer": "Example Store",
  "productUrl": "https://example.com/products/example-product",
  "image": "images/headphones.svg",
  "price": null,
  "currency": null,
  "rating": null,
  "isDemo": true
}]
```

Optional information remains `null`. Images may use an extension-relative path or HTTPS URL. Missing/broken images show a placeholder. A price needs a currency to be formatted; otherwise the popup shows “Price unavailable.” Demo records are labeled “Sample product.”

- `200` with an empty array means no matching stored product.
- `400` means missing, empty, overlong (more than 500 characters), or invalid input.
- `503` means SQLite could not be read.
- The popup reports connection failures/timeouts and offers **Retry search**. Invalid input can be corrected and resubmitted.
- Editing or resubmitting a query prevents an older response from replacing the current results.

## Automated search tests

```sh
python -m pytest backend/tests/test_product_search.py -v
npm run test:search
```

The Python tests exercise the real API with isolated temporary SQLite databases: matching names/URLs, returned fields, unavailable details, no matches, invalid input, changed records, restart, database failures and recovery. They do not modify the development database.

The Node tests cover the earlier standalone sample-search module (retained for compatibility) and the selected-product state used by the dashboard. The old sample-search module is no longer imported by the popup; database integration is covered by the Python API tests.

The shared `.github/workflows/ci.yml` runs all Python tests under **Backend Tests**, plus the existing **Product Search Tests** and **Review Intelligence Tests** jobs. It runs for pull requests to `main` and pushes to `main`. New backend search tests are discovered automatically when this change is published.

## Manual extension check

1. Search the sample by name and saved URL; confirm the same product and available details.
2. Search an unknown name; confirm no results. Submit an empty search or invalid URL; confirm a clear message.
3. Stop the local API and search; confirm an error and Retry button. Restart the API and retry.
4. Submit another query during a slow request; confirm old results do not replace it.
5. Open a result by mouse and keyboard; confirm its details and use Back to results to return.

Product selection and dashboard navigation are described in [the dashboard guide](PRODUCT-DASHBOARD.md). Connecting reviews/analysis remains separate work.
