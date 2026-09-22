import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

function loadMock(filename) {
  const filePath = path.join(
    process.cwd(),
    "src",
    "mocks",
    filename
  );

  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

test("review-analysis contains required Review Intelligence fields", () => {
  const payload = loadMock("review-analysis.json");

  assert.ok("productId" in payload);
  assert.ok("trustScore" in payload);
  assert.ok("suspiciousReviewPercent" in payload);
  assert.ok("sentiment" in payload);
  assert.ok("confidenceLevel" in payload);
});

test("trustScore is an integer between 0 and 100", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(Number.isInteger(payload.trustScore), true);
  assert.ok(payload.trustScore >= 0);
  assert.ok(payload.trustScore <= 100);
});

test("suspiciousReviewPercent is an integer between 0 and 100", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(
    Number.isInteger(payload.suspiciousReviewPercent),
    true
  );

  assert.ok(payload.suspiciousReviewPercent >= 0);
  assert.ok(payload.suspiciousReviewPercent <= 100);
});

test("sentiment pros and cons are arrays", () => {
  const payload = loadMock("review-analysis.json");

  assert.equal(Array.isArray(payload.sentiment.pros), true);
  assert.equal(Array.isArray(payload.sentiment.cons), true);
});

test("confidenceLevel is valid", () => {
  const payload = loadMock("review-analysis.json");

  assert.ok(
    ["Low", "Medium", "High"].includes(payload.confidenceLevel)
  );
});
