import test from "node:test";
import assert from "node:assert/strict";
import { normalizeAnalysis, analysisWarnings } from "../extension/analysis-data.mjs";

const valid = { productId: "A", productName: "Product A", trustScore: 86,
  suspiciousReviewPercentage: 12, totalReviews: 245, confidence: "high",
  summary: "Provided summary", pros: ["Comfort"], cons: ["Price"] };

test("retains teammate findings without guessing missing sentiment", () => {
  const result = normalizeAnalysis(valid, "A");
  assert.equal(result.sentiment, null);
  assert.equal(result.summary, valid.summary);
  assert.deepEqual(result.pros, valid.pros);
});

test("supports available sentiment and distinguishes sample analysis", () => {
  const result = normalizeAnalysis({ ...valid, sentiment: "mixed", isSample: true }, "A");
  assert.equal(result.sentiment, "mixed");
  assert.equal(result.isSample, true);
});

test("missing optional findings have explicit empty states", () => {
  const result = normalizeAnalysis({ productId: "A", productName: "A" }, "A");
  assert.equal(result.summary, "No summary provided.");
  assert.equal(result.confidence, null);
  assert.equal(result.trustScore, null);
  assert.deepEqual(result.pros, []);
});

for (const changes of [{productId:"B"}, {trustScore:101}, {trustScore:-1},
  {totalReviews:-1}, {suspiciousReviewPercentage:101}, {sentiment:"unknown"},
  {confidence:"certain"}, {isSample:"true"}, {pros:[{}]}, {cons:"bad"}, {summary:4}]) {
  test(`rejects invalid or wrong-product data: ${JSON.stringify(changes)}`, () => {
    assert.throws(()=>normalizeAnalysis({...valid,...changes},"A"));
  });
}

test("flags the supplied low confidence even with many reviews", () => {
  assert.match(analysisWarnings({...valid,confidence:"low"}).join(" "), /Low confidence/);
});

test("separately identifies a small review count without inventing confidence", () => {
  assert.deepEqual(analysisWarnings({...valid,totalReviews:2}), ["Limited data: fewer than five reviews were used."]);
  assert.deepEqual(analysisWarnings({...valid,totalReviews:null}), []);
});

test("keeps all nonblank pros and cons rather than silently truncating findings", () => {
  assert.deepEqual(normalizeAnalysis({...valid,pros:[" a ","b","c","d",""]},"A").pros,["a","b","c","d"]);
});
