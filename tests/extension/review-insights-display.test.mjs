
import test from "node:test";
import assert from "node:assert/strict";

import {
  normalizeAnalysis,
  analysisWarnings,
} from "../../extension/analysis-data.mjs";


const productId = "TEST-HEADPHONES";


function createAnalysis(overrides = {}) {
  return {
    productId,
    productName: "Test Headphones",
    trustScore: 85,
    suspiciousReviewPercentage: 12,
    totalReviews: 10,
    confidence: "high",
    sentiment: "mixed",
    isSample: false,
    summary: "Customers praise the sound but dislike the battery.",
    pros: ["Good sound quality", "Comfortable to use"],
    cons: ["Poor battery life"],
    ...overrides,
  };
}


test("generated pros and cons are preserved", () => {
  const result = normalizeAnalysis(
    createAnalysis(),
    productId,
  );

  assert.deepEqual(result.pros, [
    "Good sound quality",
    "Comfortable to use",
  ]);

  assert.deepEqual(result.cons, [
    "Poor battery life",
  ]);

  assert.equal(result.sentiment, "mixed");
});


test("empty pros and cons are handled", () => {
  const result = normalizeAnalysis(
    createAnalysis({
      pros: [],
      cons: [],
    }),
    productId,
  );

  assert.deepEqual(result.pros, []);
  assert.deepEqual(result.cons, []);
});


test("missing pros and cons default to empty arrays", () => {
  const result = normalizeAnalysis(
    createAnalysis({
      pros: undefined,
      cons: undefined,
    }),
    productId,
  );

  assert.deepEqual(result.pros, []);
  assert.deepEqual(result.cons, []);
});


test("blank insights are removed", () => {
  const result = normalizeAnalysis(
    createAnalysis({
      pros: ["Good sound quality", " ", ""],
      cons: ["Poor battery life", ""],
    }),
    productId,
  );

  assert.deepEqual(result.pros, ["Good sound quality"]);
  assert.deepEqual(result.cons, ["Poor battery life"]);
});


test("long generated insights are preserved", () => {
  const longInsight =
    "Customers consistently report excellent sound quality " +
    "during extended listening sessions.";

  const result = normalizeAnalysis(
    createAnalysis({
      pros: [longInsight],
    }),
    productId,
  );

  assert.equal(result.pros[0], longInsight);
});


test("analysis for another product is rejected", () => {
  assert.throws(
    () => normalizeAnalysis(
      createAnalysis({
        productId: "OTHER-PRODUCT",
      }),
      productId,
    ),
    /invalid/i,
  );
});


test("low confidence produces a warning", () => {
  const result = normalizeAnalysis(
    createAnalysis({
      confidence: "low",
      totalReviews: 3,
    }),
    productId,
  );

  const warnings = analysisWarnings(result);

  assert.ok(
    warnings.some(warning =>
      warning.includes("Low confidence")
    ),
  );

  assert.ok(
    warnings.some(warning =>
      warning.includes("fewer than five")
    ),
  );
});


test("generated HTML-like text remains plain data", () => {
  const suspiciousText = "<script>alert('test')</script>";

  const result = normalizeAnalysis(
    createAnalysis({
      pros: [suspiciousText],
    }),
    productId,
  );

  assert.equal(result.pros[0], suspiciousText);
});
