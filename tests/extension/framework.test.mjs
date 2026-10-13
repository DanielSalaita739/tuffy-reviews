import test from "node:test";
import assert from "node:assert/strict";
import { loadJsonFixture } from "./helpers/load-json-fixture.mjs";

test("DASH-304 extension test framework runs Node tests", () => {
  assert.equal(2 + 2, 4);
});

test("DASH-304 extension tests can load local mock data", async () => {
  const fixture = await loadJsonFixture(
    new URL("./fixtures/framework-smoke.json", import.meta.url),
  );

  assert.equal(fixture.product.name, "Sprint 3 Test Product");
  assert.equal(fixture.reviews.rating, 9);
});
