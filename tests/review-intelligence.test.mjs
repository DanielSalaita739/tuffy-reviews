import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

function loadMock(filename) {
  const filePath = path.join(
    process.cwd(),
    "mock-data",
    filename
  );

  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

test("review-analysis contains required Review Intelligence fields", () => {
  const payload = loadMock("review-analysis.json");

  assert.ok("productId" in payload);
  assert.ok("productName" in payload);
  assert.ok("trustScore" in payload);
  assert.ok("suspiciousReviewPercentage" in payload);
  assert.ok("totalReviews" in payload);
  assert.ok("confidence" in payload);
  assert.ok("summary" in payload);
  assert.ok("pros" in payload);
  assert.ok("cons" in payload);
});

test("trustScore is an integer between 0 and 100", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    Number.isInteger(payload.trustScore),
    true
  );

  assert.ok(payload.trustScore >= 0);
  assert.ok(payload.trustScore <= 100);
});

test("suspiciousReviewPercentage is an integer between 0 and 100", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    Number.isInteger(payload.suspiciousReviewPercentage),
    true
  );

  assert.ok(payload.suspiciousReviewPercentage >= 0);
  assert.ok(payload.suspiciousReviewPercentage <= 100);
});

test("pros and cons are arrays", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    Array.isArray(payload.pros),
    true
  );

  assert.equal(
    Array.isArray(payload.cons),
    true
  );
});

test("confidence is valid", () => {
  const payload = loadMock("review-analysis.json");

  assert.ok(
    ["low", "medium", "high"].includes(payload.confidence)
  );
});

test("productId is a non-empty string", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    typeof payload.productId,
    "string"
  );

  assert.ok(
    payload.productId.trim().length > 0
  );
});

test("productName is a non-empty string", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    typeof payload.productName,
    "string"
  );

  assert.ok(
    payload.productName.trim().length > 0
  );
});

test("totalReviews is a non-negative integer", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    Number.isInteger(payload.totalReviews),
    true
  );

  assert.ok(payload.totalReviews >= 0);
});

test("summary is a non-empty string", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    typeof payload.summary,
    "string"
  );

  assert.ok(
    payload.summary.trim().length > 0
  );
});

test("fewer than 5 reviews produces low confidence", () => {
  const payload =
    loadMock("review-low-confidence.json");

  assert.ok(
    payload.totalReviews < 5
  );

  assert.equal(
    payload.confidence,
    "low"
  );
});
