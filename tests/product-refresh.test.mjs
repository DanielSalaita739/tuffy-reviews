import test from "node:test";
import assert from "node:assert/strict";
import { createDashboardRequests } from "../extension/dashboard-requests.mjs";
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
  const loaders = { selection: async id => ({ productId: id, productName: id, isDemo: false }),
    reviews: async id => rows(id), analysis: async id => findings(id),
    pricing: async id => ({ productId: id, price: 12.99, currency: "USD" }) };
  const load = section => id => { calls.push([section, id]); return loaders[section](id); };
  const { selection, reviews, analysis, pricing } = createDashboardRequests({
    loadProduct: load("selection"), loadReviews: load("reviews"),
    loadAnalysis: load("analysis"), loadPricing: load("pricing"),
  });
  const refresh = createProductRefresh(selection, reviews, analysis, pricing);
  return { selection, reviews, analysis, pricing, refresh, loaders, calls };
}
async function ready(s) { await s.selection.select("A"); await tick(); s.calls.length = 0; }

test("refresh requires a ready product and reloads all four sections with its ID", async () => {
  const s = setup();
  await s.refresh.refresh();
  assert.deepEqual(s.calls, []);
  await ready(s);
  s.loaders.reviews = async id => ({ productId: id, reviews: [] });
  await s.refresh.refresh();
  assert.deepEqual(s.calls, [["selection", "A"], ["reviews", "A"], ["analysis", "A"], ["pricing", "A"]]);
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
  assert.equal(s.calls.length, 4);
  pending.resolve(rows("A")); await tick();
  const again = deferred(); s.loaders.reviews = () => again.promise;
  const running = s.refresh.refresh();
  await s.refresh.refresh();
  assert.equal(s.calls.length, 8);
  assert.equal(s.refresh.getState().disabled, true);
  again.resolve(rows("A")); await running;
  assert.equal(s.refresh.getState().disabled, false);
});

for (const section of ["selection", "reviews", "analysis", "pricing"]) {
  test(`${section} failure preserves the other result and permits recovery`, async () => {
    const s = setup(); await ready(s);
    const original = s.loaders[section];
    s.loaders[section] = async () => { throw new Error("Offline"); };
    await s.refresh.refresh();
    assert.equal(s[section].getState().status, "error");
    assert.equal(s[section === "reviews" ? "analysis" : "reviews"].getState().status, "ready");
    assert.match(s.refresh.getState().message, /one section/);
    s.loaders[section] = original;
    await s.refresh.refresh();
    assert.equal(s[section].getState().status, "ready");
  });
}

test("all failures show an error; missing analysis and empty reviews are valid empty results", async () => {
  const s = setup(); await ready(s);
  const originals = { ...s.loaders };
  for (const key of Object.keys(s.loaders)) s.loaders[key] = async () => { throw new Error("Offline"); };
  await s.refresh.refresh();
  assert.match(s.refresh.getState().message, /Unable to refresh/);
  Object.assign(s.loaders, originals);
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

test("all tab buttons share progress, click behavior, and accessible status text", async () => {
  const s = setup(); await ready(s);
  const button = () => ({ addEventListener(_, fn) { this.click = fn; }, removeEventListener() { this.click = null; } });
  const buttons = [button(), button(), button(), button()], statuses = [{}, {}, {}, {}];
  const unbind = bindProductRefresh(s.refresh, buttons, statuses);
  const pending = deferred(); s.loaders.reviews = () => pending.promise;
  buttons[1].click();
  assert.ok(buttons.every(b => b.disabled && /Refreshing/.test(b.textContent)));
  assert.ok(statuses.every(s => /Refreshing/.test(s.textContent)));
  pending.resolve(rows("A")); await tick();
  assert.ok(buttons.every(b => !b.disabled && b.textContent === "Refresh product data"));
  assert.ok(statuses.every(s => /Refresh complete/.test(s.textContent)));
  unbind(); assert.ok(buttons.every(b => b.click === null));
});

for (const section of ["selection", "reviews", "analysis", "pricing"]) {
  test(`retrying only ${section} updates the shared failure message after recovery`, async () => {
    const s = setup(); await ready(s);
    const original = s.loaders[section];
    s.loaders[section] = async () => { throw new Error("Offline"); };
    await s.refresh.refresh();
    assert.match(s.refresh.getState().message, /one section/);
    const pending = deferred(); s.loaders[section] = () => pending.promise;
    const retry = s[section].retry();
    assert.equal(s.refresh.getState().disabled, true);
    assert.match(s.refresh.getState().message, /Refreshing/);
    pending.resolve(await original("A"));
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

for (const section of ['selection', 'pricing']) {
  test(`slow ${section} keeps refresh disabled until its latest response finishes`, async () => {
    const s = setup(); await ready(s);
    const pending = deferred(), original = s.loaders[section];
    s.loaders[section] = () => pending.promise;
    const running = s.refresh.refresh(); await tick();
    assert.equal(s.refresh.getState().busy, true);
    await s.refresh.refresh();
    assert.equal(s.calls.length, 4);
    pending.resolve(await original('A')); await running;
    assert.equal(s.refresh.getState().disabled, false);
  });
}

test('refresh replaces saved details and pricing, without duplicating section requests', async () => {
  const s = setup(); await ready(s);
  s.loaders.selection = async id => ({ productId: id, productName: 'Updated name', price: 0 });
  s.loaders.pricing = async id => ({ productId: id, price: 0, lowestPrice: 0, currency: 'USD',
    history: [{ productId: id, price: 0, currency: 'USD', capturedAt: '2026-11-02T10:00:00Z' }] });
  await s.refresh.refresh();
  assert.equal(s.selection.getState().product.productName, 'Updated name');
  assert.equal(s.pricing.getState().pricing.price, 0);
  assert.equal(s.pricing.getState().pricing.history.length, 1);
  assert.equal(s.calls.length, 4);
});

for (const action of ['switch', 'clear', 'reselect']) {
  test(`${action} during a four-section refresh invalidates all old results and feedback`, async () => {
    const s = setup(); await ready(s);
    const originals = { ...s.loaders }, pending = {};
    for (const key of Object.keys(s.loaders)) {
      pending[key] = deferred(); s.loaders[key] = () => pending[key].promise;
    }
    const running = s.refresh.refresh();
    Object.assign(s.loaders, originals);
    if (action === 'clear') s.selection.clear();
    else await s.selection.select(action === 'switch' ? 'B' : 'A');
    await tick();
    const before = [s.selection, s.reviews, s.analysis, s.pricing].map(c => c.getState());
    for (const key of Object.keys(pending)) pending[key].resolve(await originals[key]('A'));
    await running;
    assert.deepEqual([s.selection, s.reviews, s.analysis, s.pricing].map(c => c.getState()), before);
    assert.equal(s.refresh.getState().message, '');
    assert.equal(s.refresh.getState().disabled, action === 'clear');
  });
}

test('refresh can recover after initial product details fail', async () => {
  const s = setup(), original = s.loaders.selection;
  s.loaders.selection = async () => { throw new Error('Offline'); };
  await ready(s);
  assert.equal(s.selection.getState().status, 'error');
  assert.equal(s.refresh.getState().disabled, false);
  s.loaders.selection = original;
  await s.refresh.refresh();
  assert.equal(s.selection.getState().status, 'ready');
  assert.equal(s.calls.length, 4);
});

test('sample analysis is checked against refreshed product metadata', async () => {
  const s = setup();
  s.loaders.selection = async id => ({ productId: id, productName: id, isDemo: true });
  s.loaders.analysis = async id => ({ ...findings(id), isSample: true });
  await ready(s);
  assert.equal(s.analysis.getState().status, 'ready');
  const pending = deferred(); s.loaders.selection = () => pending.promise;
  const running = s.refresh.refresh(); await tick();
  assert.equal(s.analysis.getState().status, 'loading');
  pending.resolve({ productId: 'A', productName: 'A', isDemo: false }); await running;
  assert.equal(s.analysis.getState().status, 'error');
  assert.match(s.analysis.getState().error, /Sample analysis/);
});
