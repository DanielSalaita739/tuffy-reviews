import test from "node:test";
import assert from "node:assert/strict";

import {
  buildReviewDisplay,
  formatReviewRating,
  reviewsStatusText,
} from "../../extension/review-display.mjs";

test("DASH-307 displays complete review information", () => {
  const review = {
    title: "Excellent product",
    reviewer: "Test Reviewer",
    rating: 5,
    source: "Example Reviews",
    date: "October 12, 2026",
    text: "The product works very well.",
  };

  const display = buildReviewDisplay(review);

  assert.equal(display.title, "Excellent product");
  assert.equal(display.reviewer, "Test Reviewer");
  assert.equal(display.rating, "5/5");
  assert.equal(display.source, "Example Reviews");
  assert.equal(display.date, "October 12, 2026");
  assert.equal(
    display.text,
    "The product works very well.",
  );
});

test("DASH-307 provides fallbacks for missing review fields", () => {
  const display = buildReviewDisplay({});

  assert.equal(display.title, "Untitled review");
  assert.equal(display.reviewer, "Anonymous");
  assert.equal(display.rating, "No rating");
  assert.equal(display.source, "Unknown source");
  assert.equal(display.date, "Date unavailable");
  assert.equal(
    display.text,
    "No review text available.",
  );
});

test("DASH-307 rejects invalid review ratings", () => {
  assert.equal(
    formatReviewRating(undefined),
    "No rating",
  );

  assert.equal(
    formatReviewRating("invalid"),
    "No rating",
  );

  assert.equal(
    formatReviewRating(7),
    "No rating",
  );
});

test("DASH-307 displays the Reviews loading state", () => {
  const text = reviewsStatusText({
    status: "loading",
    reviews: [],
  });

  assert.equal(text, "Loading saved reviews…");
});

test("DASH-307 displays the Reviews empty state", () => {
  const text = reviewsStatusText({
    status: "empty",
    reviews: [],
  });

  assert.equal(
    text,
    "No reviews saved for this product yet.",
  );
});

test("DASH-307 displays the number of loaded reviews", () => {
  const text = reviewsStatusText({
    status: "ready",
    reviews: [{}, {}],
  });

  assert.equal(
    text,
    "2 saved reviews loaded for this product.",
  );
});

test("DASH-307 displays Reviews errors", () => {
  const text = reviewsStatusText({
    status: "error",
    error: "Review service unavailable.",
    reviews: [],
  });

  assert.equal(
    text,
    "Reviews could not be loaded. Review service unavailable.",
  );
});
