import test from "node:test";
import assert from "node:assert/strict";

function createReviewsState() {
  return {
    status: "waiting",
    productId: null,
    reviews: [],
    error: null,
  };
}

function applyReviewsResponse(state, productId, response) {
  if (!response || typeof response !== "object") {
    return {
      ...state,
      status: "error",
      productId,
      reviews: [],
      error: "Invalid reviews response.",
    };
  }

  if (response.error) {
    return {
      ...state,
      status: "error",
      productId,
      reviews: [],
      error: response.error,
    };
  }

  if (
    response.productId &&
    response.productId !== productId
  ) {
    return {
      ...state,
      status: "error",
      productId,
      reviews: [],
      error: "Reviews do not match the selected product.",
    };
  }

  const reviews = Array.isArray(response.reviews)
    ? response.reviews
    : [];

  if (reviews.length === 0) {
    return {
      ...state,
      status: "empty",
      productId,
      reviews: [],
      error: null,
    };
  }

  return {
    ...state,
    status: "ready",
    productId,
    reviews,
    error: null,
  };
}

test("DASH-306 loads valid review data for a selected product", () => {
  const state = createReviewsState();

  const response = {
    productId: "product-123",
    reviews: [
      {
        title: "Great headphones",
        reviewer: "Test User",
        rating: 5,
        text: "The sound quality is excellent.",
        source: "Test Source",
      },
    ],
  };

  const result = applyReviewsResponse(
    state,
    "product-123",
    response,
  );

  assert.equal(result.status, "ready");
  assert.equal(result.productId, "product-123");
  assert.equal(result.reviews.length, 1);
  assert.equal(
    result.reviews[0].title,
    "Great headphones",
  );
});

test("DASH-306 supports multiple reviews", () => {
  const state = createReviewsState();

  const response = {
    productId: "product-123",
    reviews: [
      {
        title: "Review One",
        rating: 5,
      },
      {
        title: "Review Two",
        rating: 4,
      },
    ],
  };

  const result = applyReviewsResponse(
    state,
    "product-123",
    response,
  );

  assert.equal(result.status, "ready");
  assert.equal(result.reviews.length, 2);
});

test("DASH-306 handles products with no reviews", () => {
  const state = createReviewsState();

  const response = {
    productId: "product-123",
    reviews: [],
  };

  const result = applyReviewsResponse(
    state,
    "product-123",
    response,
  );

  assert.equal(result.status, "empty");
  assert.deepEqual(result.reviews, []);
  assert.equal(result.error, null);
});

test("DASH-306 handles unavailable review requests", () => {
  const state = createReviewsState();

  const response = {
    error: "Review service unavailable.",
  };

  const result = applyReviewsResponse(
    state,
    "product-123",
    response,
  );

  assert.equal(result.status, "error");
  assert.equal(
    result.error,
    "Review service unavailable.",
  );
  assert.deepEqual(result.reviews, []);
});

test("DASH-306 rejects malformed review responses", () => {
  const state = createReviewsState();

  const result = applyReviewsResponse(
    state,
    "product-123",
    null,
  );

  assert.equal(result.status, "error");
  assert.equal(
    result.error,
    "Invalid reviews response.",
  );
});

test("DASH-306 rejects reviews for the wrong product", () => {
  const state = createReviewsState();

  const response = {
    productId: "different-product",
    reviews: [
      {
        title: "Wrong Product Review",
        rating: 5,
      },
    ],
  };

  const result = applyReviewsResponse(
    state,
    "product-123",
    response,
  );

  assert.equal(result.status, "error");

  assert.equal(
    result.error,
    "Reviews do not match the selected product.",
  );
});
