# Shared sample product

## Product identity

The proposed Sprint 2 sample uses **Example Product**, ID **P12345**, matching the existing `mock-data/review-analysis.json` and `mock-data/price-history.json`. This reuses the repository's existing convention; it does not claim the group has formally approved it. Confirm the choice with the team before marking that acceptance criterion complete.

`backend/sample_product.json` defines the database fixture:

| Database field | Sample value | Meaning |
| --- | --- | --- |
| `product_id` | `P12345` | Stable identifier used to connect features |
| `product_name` | `Example Product` | Existing name from the review and pricing fixtures |
| `brand` | `Demo Brand` | Fictional sample brand |
| `retailer` | `Example Store` | Fictional sample store |
| `product_url` | `https://example.com/products/example-product` | Demo URL for later matching; no website is fetched |
| `image_path` | `images/headphones.svg` | Existing bundled illustration, relative to the extension folder |
| `price` | `null` | No agreed current price |
| `currency` | `null` | No current price currency assigned |
| `rating` | `null` | No agreed product rating; do not substitute the trust score |
| `is_demo` | `true` | Identifies the record as demo data |

The existing price-history fixture contains historical sample prices. They are not automatically copied into the current product price. Review-analysis scores and counts are not used to invent a product rating.

## Store the product locally

With the Python virtual environment activated, run from the repository root:

```sh
python -m backend.seed_product
```

This uses `backend/data/tuffy.sqlite3`, or `TUFFY_DB_PATH` if set. To select another file:

```sh
python -m backend.seed_product --db /path/to/test.sqlite3
```

The command prints the stored record. Repeating it keeps one record for P12345. It fills only null details for an existing demo record with the same name, preserves existing non-null information, and keeps related analysis and price records. If that ID belongs to a different name or a non-demo product, it stops without modifying the product. It does not erase unrelated products or reconcile old demo records.

API startup still initializes the schema without inserting demo records. Each teammate runs the sample command explicitly for their own database. Local database files remain ignored by Git.

## Existing database upgrades

Fresh databases have nullable `image_path` and `rating` columns. Existing databases gain the missing columns when initialized; previous products and related records are preserved. Ratings, when present, must be between 0 and 5. Missing fields remain SQL NULL, not zero or placeholder text.

## Scope and handoff

Product storage and the sample command now feed the [database search endpoint](PRODUCT-SEARCH.md). The API maps `product_id` to `productId` and `image_path` to `image`. The popup uses those database results; the earlier standalone DEMO-H1/DEMO-H2/DEMO-K1 catalog remains only for compatibility and its existing tests.

The review script still has a standalone `12345` example. Keep the selected database Product ID when connecting review and pricing features in later work. Product selection and those connections are not implemented by search integration.

## Validation

Run:

```sh
python -m pytest backend/tests/test_product_information.py -q
```

Tests cover the shared fixture identity, image file, storage, missing values, backend restart, repeated setup, upgrading the old schema, preserving linked records and teammate edits, conflicting identities, and rating/value validation. The full Python suite passed locally: 33 tests (15 new product-information cases). Two existing upstream test-client deprecation warnings remain.

The shared CI workflow already runs pytest across the repository, so these tests will be discovered after this work is published. No remote CI run has been made for this change yet.
