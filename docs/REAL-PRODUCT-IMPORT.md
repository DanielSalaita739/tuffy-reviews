# Save real product information

The importer saves a verified JSON snapshot of a product into the existing SQLite
catalog. The existing search and product-details API immediately use the saved
record. It supports a product collected beforehand for the Sprint 3 demonstration;
it does not scrape a website or refresh data automatically.

## Prepare the source data

Allen selected the Walmart Logitech M185 described below for product-import work.
The other feature owners still need to confirm review collection and analysis for
this same product. The importer and its tests do not establish team agreement.

## Selected source snapshot

- Product: Logitech M185 wireless mouse, Swift Gray.
- Source: [Walmart item 16207314](https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314).
- Import file: `backend/real_products/logitech-m185-walmart.json`.
- Permanent Product ID: `P7d1fe930a95f58ab942b45b9ad2084c3`.
- Reviewed: October 7, 2026. The retrieved page reported a crawl age of three days;
  these are saved source values, not a guarantee of today's live offer.
- Saved details: Logitech brand, Walmart retailer, source image URL, USD 12.99,
  and a 4.5/5 product rating. The offer was sold by RGT GROUP and fulfilled by Walmart.
- Walmart's product rating includes reviews across color variants. It is not our
  analysis score, and it does not mean those reviews have been imported.

Run this from the repository root with the virtual environment activated:

```sh
python -m backend.import_product backend/real_products/logitech-m185-walmart.json
```

Use the source URL above or search `Logitech M185`. Search and the extension's
current-page connection also recognize the shorter Walmart `/ip/16207314` alias.
Price/rating updates require checking the source, updating the snapshot, and
importing it again using the recorded source URL.

## Prepare another source snapshot

Create a JSON file, for example `real-product.json`, using the existing database
field names below. Replace the empty name and URL with the actual source values
before importing. Those two fields are required; empty values are rejected.
Fill available optional fields from the source and leave unavailable fields `null`.

```json
{
  "product_name": "",
  "product_url": "",
  "brand": null,
  "retailer": null,
  "image_path": null,
  "price": null,
  "currency": null,
  "rating": null
}
```

- `product_url`: the full HTTP or HTTPS product link, at most 500 characters.
- `image_path`: the full HTTP or HTTPS image link, or `null`. The existing API
  exposes this field as `image`.
- `price`: a non-negative number, or `null`; never substitute zero for unknown.
- `currency`: a three-letter currency code such as `USD`, only if known.
- `rating`: a product rating on the existing 0–5 scale, or `null`. Do not copy a
  trust score or invent a rating. Convert a different scale explicitly before import.
- Blank optional text becomes `null`. Negative prices, invalid ratings, non-finite
  numbers, invalid links, and unexpected fields are rejected before storage.

Do not include `product_id` or `is_demo` in the input. The importer manages identity
and always saves verified real-product input with `is_demo = 0`. That flag records
the importer's intended use; it cannot independently prove that the submitted
details came from a real website. Controlled test snapshots stay in temporary test
databases.

## Import and update

With the project's virtual environment activated, run from the repository root:

```sh
python -m backend.import_product real-product.json
```

The command prints the saved record, including its permanent `product_id`. It uses
`TUFFY_DB_PATH` when set, otherwise `backend/data/tuffy.sqlite3`, like the API.
To use a separate database:

```sh
python -m backend.import_product real-product.json --db /path/to/test.sqlite3
```

The first import generates a permanent ID beginning with `P` from the normalized
source URL. Fresh teammate databases importing the same source receive the same ID.
Share that returned ID with the review, analysis, and pricing teammates. Reimporting the same source
URL reuses it, even if the product name or price changes. An existing real record
with that URL keeps its previously assigned ID, including IDs assigned by teammates.
If a teammate already has an older manually assigned ID for that URL, coordinate
using that existing ID; the importer does not rewrite established relationships.

The importer normalizes host case, `www.`, default ports, trailing slashes,
HTTP/HTTPS, fragments, and supported tracking parameters (`utm_*`, `ref`, `tag`)
so those variations do not create another identity. Other query parameters are
preserved, including product/variant identifiers. Different product paths or hosts
remain separate even when the names match. Search additionally recognizes Walmart
short and full item URLs; the importer still uses the recorded source URL. Keep
using that URL when reimporting, rather than importing a short alias as a new record.
The current-page connection refuses to choose automatically if multiple saved
records match the same page.

Each import is a **complete product snapshot**: omitted or null optional fields
clear the previous values. Include every field that is still known. This prevents
old details from appearing to have been confirmed by a new snapshot.

Updates change the existing row without deleting it, preserving all linked reviews,
analysis, and price-history records. They do not recollect reviews, regenerate
analysis, or add price observations. A sample record with the same URL is rejected
to avoid relabeling its sample relationships as real. Multiple pre-existing matches
also stop the import instead of choosing an arbitrary Product ID.

## Verify the result

1. Import the selected source snapshot and note the returned Product ID.
2. Start the existing API against the same database and open the extension.
3. Search for the saved name, then its saved URL. Both should return the same
   product. Select it and compare its details with the snapshot.
4. Check `GET /api/products/{product_id}` in the API docs: the ID should match the
   import output and `isDemo` should be `false`. Missing fields should be `null`.
5. Run the import again. Confirm the same ID is printed and search still returns
   one record for that URL. Restart the API and confirm the product remains available.

Sample records remain available separately. New real products have no reviews or
analysis until the respective teammates save those records for the returned ID.

## Automated verification

```sh
python -m pytest backend/tests/test_real_product_import.py -q
```

Tests use controlled source snapshots and temporary SQLite databases, with no live
website dependency. They cover persistence through API restart, name/URL search,
real-data labeling, repeat and concurrent imports, separate product identities,
missing/invalid values, preserving linked records, sample conflicts, ambiguous
existing URLs, and the import command's database selection and failure behavior.

The existing GitHub Actions **Backend Tests** job runs these tests automatically
because it already runs `python -m pytest -v` across the repository.
