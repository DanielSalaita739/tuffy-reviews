import test from "node:test";
import assert from "node:assert/strict";
import { createProductSelection } from "../extension/product-selection.mjs";
import { createProductReviews } from "../extension/product-reviews.mjs";
import { createProductAnalysis } from "../extension/product-analysis.mjs";
import { createProductRefresh, bindProductRefresh } from "../extension/product-refresh.mjs";

const tick = () => new Promise(resolve => setImmediate(resolve));
const findings = id => ({ productId: id, productName: id, summary: "Updated summary", isSample: false });
const rows = id => ({ productId: id, reviews: [{ reviewId: "R1", productId: id, text: "Updated review" }] });
function deferred() {
  let resolve;
  const promise = new Promise(yes => { resolve = yes; });
  return { promise, resolve };
}
function setup() {
  const calls = [];
  const loaders = { reviews: async id => rows(id), analysis: async id => findings(id) };
  const selection = createProductSelection(async id => ({ productId: id, productName: id, isDemo: false }));
  const reviews = createProductReviews(selection, id => { calls.push(["reviews", id]); return loaders.reviews(id); });
  const analysis = createProductAnalysis(selection, id => { calls.push(["analysis", id]); return loaders.analysis(id); });
  const refresh = createProductRefresh(selection, reviews, analysis);
  return { selection, reviews, analysis, refresh, loaders, calls };
}
async function ready(s) { await s.selection.select("A"); await tick(); s.calls.length = 0; }

test("refresh requires a ready product and reloads both sections with its ID", async () => {
  const s = setup();
  await s.refresh.refresh();
  assert.deepEqual(s.calls, []);
  await ready(s);
  s.loaders.reviews = async id => ({ productId: id, reviews: [] });
  await s.refresh.refresh();
  assert.deepEqual(s.calls, [["reviews", "A"], ["analysis", "A"]]);
  assert.equal(s.reviews.getState().status, "empty");
  assert.equal(s.analysis.getState().analysis.summary, "Updated summary");
  assert.match(s.refresh.getState().message, /Refresh complete/);
  assert.equal(s.selection.getState().productId, "A");
});

test("initial loading and repeated refresh clicks do not duplicate requests", async () => {
  const s = setup(); const pending = deferred();
  s.loaders.reviews = () => pending.promise;
  await s.selection.select("A"); await tick();
  await s.refresh.refresh();
  assert.equal(s.calls.length, 2);
  pending.resolve(rows("A")); await tick();
  const again = deferred(); s.loaders.reviews = () => again.promise;
  const running = s.refresh.refresh();
  await s.refresh.refresh();
  assert.equal(s.calls.length, 4);
  assert.equal(s.refresh.getState().disabled, true);
  again.resolve(rows("A")); await running;
  assert.equal(s.refresh.getState().disabled, false);
});

for (const section of ["reviews", "analysis"]) {
  test(`${section} failure preserves the other result and permits recovery`, async () => {
    const s = setup(); await ready(s);
    s.loaders[section] = async () => { throw new Error("Offline"); };
    await s.refresh.refresh();
    assert.equal(s[section].getState().status, "error");
    assert.equal(s[section === "reviews" ? "analysis" : "reviews"].getState().status, "ready");
    assert.match(s.refresh.getState().message, /one section/);
    s.loaders[section] = async id => section === "reviews" ? rows(id) : findings(id);
    await s.refresh.refresh();
    assert.equal(s[section].getState().status, "ready");
  });
}

test("both failures show an error; missing analysis and empty reviews are valid empty results", async () => {
  const s = setup(); await ready(s);
  s.loaders.reviews = s.loaders.analysis = async () => { throw new Error("Offline"); };
  await s.refresh.refresh();
  assert.match(s.refresh.getState().message, /Unable to refresh/);
  s.loaders.reviews = async id => ({ productId: id, reviews: [] });
  s.loaders.analysis = async () => { throw Object.assign(new Error("Missing"), { status: 404 }); };
  await s.refresh.refresh();
  assert.equal(s.reviews.getState().status, "empty");
  assert.equal(s.analysis.getState().status, "empty");
  assert.match(s.refresh.getState().message, /Refresh complete/);
});

test("switching products during refresh ignores old results and old completion messages", async () => {
  const s = setup(); await ready(s); const pending = deferred();
  s.loaders.reviews = id => id === "A" ? pending.promise : Promise.resolve(rows(id));
  s.loaders.analysis = id => id === "A" ? pending.promise : Promise.resolve(findings(id));
  const running = s.refresh.refresh();
  await s.selection.select("B"); await tick();
  pending.resolve(rows("A")); await running;
  assert.equal(s.reviews.getState().productId, "B");
  assert.equal(s.analysis.getState().analysis.productId, "B");
  assert.equal(s.refresh.getState().message, "");
  assert.equal(s.refresh.getState().disabled, false);
});

test("returning to search during refresh leaves idle data and disabled refresh", async () => {
  const s = setup(); await ready(s); const pending = deferred();
  s.loaders.reviews = () => pending.promise;
  const running = s.refresh.refresh();
  s.selection.clear(); pending.resolve(rows("A")); await running;
  assert.equal(s.reviews.getState().status, "idle");
  assert.equal(s.analysis.getState().status, "idle");
  assert.equal(s.refresh.getState().disabled, true);
  assert.equal(s.refresh.getState().message, "");
});

test("both tab buttons share progress, click behavior, and accessible status text", async () => {
  const s = setup(); await ready(s);
  const button = () => ({ addEventListener(_, fn) { this.click = fn; }, removeEventListener() { this.click = null; } });
  const buttons = [button(), button()], statuses = [{}, {}];
  const unbind = bindProductRefresh(s.refresh, buttons, statuses);
  const pending = deferred(); s.loaders.reviews = () => pending.promise;
  buttons[1].click();
  assert.ok(buttons.every(b => b.disabled && /Loading/.test(b.textContent)));
  assert.ok(statuses.every(s => /Refreshing/.test(s.textContent)));
  pending.resolve(rows("A")); await tick();
  assert.ok(buttons.every(b => !b.disabled && b.textContent === "Refresh reviews and analysis"));
  assert.ok(statuses.every(s => /Refresh complete/.test(s.textContent)));
  unbind(); assert.ok(buttons.every(b => b.click === null));
});

for (const section of ["reviews", "analysis"]) {
  test(`retrying only ${section} updates the shared failure message after recovery`, async () => {
    const s = setup(); await ready(s);
    s.loaders[section] = async () => { throw new Error("Offline"); };
    await s.refresh.refresh();
    assert.match(s.refresh.getState().message, /one section/);
    const pending = deferred(); s.loaders[section] = () => pending.promise;
    const retry = s[section].retry();
    assert.equal(s.refresh.getState().disabled, true);
    assert.match(s.refresh.getState().message, /Refreshing/);
    pending.resolve(section === "reviews" ? rows("A") : findings("A"));
    await retry;
    assert.equal(s.refresh.getState().disabled, false);
    assert.match(s.refresh.getState().message, /Refresh complete/);
  });
}

test("a section retry still running keeps refresh busy after the original requests finish", async () => {
  const s = setup(); await ready(s);
  const slowAnalysis = deferred(), retriedReviews = deferred();
  s.loaders.reviews = async () => { throw new Error("Offline"); };
  s.loaders.analysis = () => slowAnalysis.promise;
  const running = s.refresh.refresh(); await tick();
  s.loaders.reviews = () => retriedReviews.promise;
  const retry = s.reviews.retry();
  slowAnalysis.resolve(findings("A")); await running;
  assert.equal(s.refresh.getState().disabled, true);
  assert.match(s.refresh.getState().message, /Refreshing/);
  retriedReviews.resolve(rows("A")); await retry;
  assert.equal(s.refresh.getState().disabled, false);
  assert.match(s.refresh.getState().message, /Refresh complete/);
});
