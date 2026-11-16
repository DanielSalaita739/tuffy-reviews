
import test from "node:test";
import assert from "node:assert/strict";

import { loadJsonFixture } from "./extension/helpers/load-json-fixture.mjs";
import { buildProductDisplay } from "./product-display.mjs";
import { buildReviewDisplay } from "./review-display.mjs";

// =========================================================
// TEST FIXTURE SETUP
// =========================================================

// Correct path to the existing Sprint 3 fixture.
const fixtureUrl = new URL(
  "./extension/fixtures/product-review-edge-cases.json",
  import.meta.url
);

async function fixtures() {
  return loadJsonFixture(fixtureUrl);
}

// =========================================================
// DASH-308: COMPLETE PRODUCT AND REVIEW DATA
// =========================================================

test("DASH-308 provides a complete reusable Product and Reviews fixture", async () => {
  const data = await fixtures();

  const product = buildProductDisplay(data.complete.product);
  const review = buildReviewDisplay(data.complete.reviews[0]);

  assert.equal(product.name, "Sprint 3 Wireless Headphones");
  assert.equal(product.price, "$129.99");
  assert.equal(review.rating, "5/5");
});

// =========================================================
// DASH-308: PRODUCT WITH NO REVIEWS
// =========================================================

test("DASH-308 provides a no-reviews edge case", async () => {
  const data = await fixtures();

  assert.equal(
    data.noReviews.productId,
    "product-no-reviews"
  );

  assert.deepEqual(data.noReviews.reviews, []);
});

// =========================================================
// DASH-308: MISSING PRODUCT FIELDS
// =========================================================

test("DASH-308 provides missing Product fields with safe fallbacks", async () => {
  const data = await fixtures();

  const display = buildProductDisplay(data.missingProductFields);

  assert.equal(display.price, "Price unavailable");
  assert.equal(display.image, null);
  assert.equal(display.retailer, "Retailer unavailable");
});

// =========================================================
// DASH-308: MISSING REVIEW FIELDS
// =========================================================

test("DASH-308 provides missing Review fields with safe fallbacks", async () => {
  const data = await fixtures();

  const display = buildReviewDisplay(data.missingReviewFields);

  assert.equal(display.rating, "No rating");
  assert.equal(display.source, "Unknown source");
  assert.equal(display.reviewer, "Anonymous");
});

// =========================================================
// DASH-308: LONG PRODUCT AND REVIEW TEXT
// =========================================================

test("DASH-308 preserves unusually long Product and Review text", async () => {
  const data = await fixtures();

  assert.ok(
    data.longText.product.name.length > 100
  );

  assert.ok(
    data.longText.review.text.length > 200
  );
});

// =========================================================
// DASH-308: MALFORMED DATA AND NETWORK FAILURES
// =========================================================

test("DASH-308 includes malformed and network-failure fixtures", async () => {
  const data = await fixtures();

  assert.equal(
    typeof data.malformed.product,
    "string"
  );

  assert.equal(
    typeof data.malformed.reviews,
    "string"
  );

  assert.equal(
    data.networkFailure.error,
    "Review service unavailable."
  );
});
