import test from "node:test";
import assert from "node:assert/strict";
import { createProductSelection } from "../extension/product-selection.mjs";
import { createProductReviews } from "../extension/product-reviews.mjs";

const product = productId => ({ productId, productName: `Product ${productId}` });
const response = productId => ({ productId, reviews: [{ reviewId: `${productId}-1`, productId, text: "Customer feedback" }] });
const flush = () => new Promise(resolve => setImmediate(resolve));
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
function setup(loader, productLoader = product) {
  const selection = createProductSelection(productLoader);
  const reviews = createProductReviews(selection, loader);
  return { selection, reviews };
}

test("loads the selected ID automatically and exposes immutable reviews to dashboard sections", async () => {
  const calls = [];
  const { selection, reviews } = setup(id => { calls.push(id); return response(id); });
  const statuses = [];
  reviews.subscribe(state => statuses.push(state.status));
  await selection.select("A");
  await flush();
  assert.deepEqual(calls, ["A"]);
  assert.deepEqual(statuses, ["idle", "waiting", "loading", "ready"]);
  assert.deepEqual(reviews.getState().reviews, response("A").reviews);
  assert(Object.isFrozen(reviews.getState().reviews[0]));
  assert(Object.isFrozen(reviews.getState().reviews));
});

test("switching clears old reviews before the new product has even loaded", async () => {
  const pending = deferred();
  const { selection, reviews } = setup(response, id => id === "B" ? pending.promise : product(id));
  await selection.select("A");
  await flush();
  const selected = selection.select("B");
  assert.equal(reviews.getState().status, "waiting");
  assert.equal(reviews.getState().productId, "B");
  assert.deepEqual(reviews.getState().reviews, []);
  pending.resolve(product("B"));
  await selected;
  await flush();
  assert.deepEqual(reviews.getState().reviews, response("B").reviews);
});

test("no reviews is distinct from a failed request, and retry uses the current ID", async () => {
  let mode = "empty";
  const { selection, reviews } = setup(id => {
    if (mode === "error") throw new Error("Database unavailable");
    return mode === "empty" ? { productId: id, reviews: [] } : response(id);
  });
  await selection.select("A");
  await flush();
  assert.equal(reviews.getState().status, "empty");
  assert.equal(reviews.getState().error, null);
  mode = "error";
  await reviews.retry();
  assert.equal(reviews.getState().status, "error");
  assert.equal(reviews.getState().error, "Database unavailable");
  assert.deepEqual(reviews.getState().reviews, []);
  mode = "ready";
  await reviews.retry();
  assert.equal(reviews.getState().status, "ready");
  assert.equal(reviews.getState().error, null);
});

for (const outcome of ["success", "failure"]) {
  test(`a late old ${outcome} cannot replace the current product's reviews`, async () => {
    const pending = deferred();
    const { selection, reviews } = setup(id => id === "A" ? pending.promise : response(id));
    await selection.select("A");
    await selection.select("B");
    await flush();
    if (outcome === "success") pending.resolve(response("A"));
    else pending.reject(new Error("Old error"));
    await flush();
    assert.equal(reviews.getState().status, "ready");
    assert.equal(reviews.getState().productId, "B");
    assert.deepEqual(reviews.getState().reviews, response("B").reviews);
  });
}

test("Back clears reviews and prevents late responses or retries from restoring them", async () => {
  const pending = deferred();
  let calls = 0;
  const { selection, reviews } = setup(() => { calls++; return pending.promise; });
  await selection.select("A");
  selection.clear();
  pending.resolve(response("A"));
  await flush();
  await reviews.retry();
  assert.equal(calls, 1);
  assert.equal(reviews.getState().status, "idle");
  assert.equal(reviews.getState().productId, null);
  assert.deepEqual(reviews.getState().reviews, []);
});

for (const invalid of [null, {}, { productId: "A", reviews: null }, response("WRONG"),
  { productId: "A", reviews: response("WRONG").reviews }, { productId: "A", reviews: [null] },
  { productId: "A", reviews: [{ productId: "A", reviewId: "r", text: 123 }] }]) {
  test(`invalid or mismatched review response is rejected: ${JSON.stringify(invalid)}`, async () => {
    const { selection, reviews } = setup(() => invalid);
    await selection.select("A");
    await flush();
    assert.equal(reviews.getState().status, "error");
    assert.deepEqual(reviews.getState().reviews, []);
  });
}

test("a failed product load does not request reviews or retain previous ones", async () => {
  const calls = [];
  const { selection, reviews } = setup(id => { calls.push(id); return response(id); }, id => {
    if (id === "B") throw new Error("Product unavailable");
    return product(id);
  });
  await selection.select("A");
  await flush();
  await selection.select("B");
  await reviews.retry();
  assert.deepEqual(calls, ["A"]);
  assert.equal(reviews.getState().status, "error");
  assert.deepEqual(reviews.getState().reviews, []);
});

test("a newer retry wins over an older response for the same product", async () => {
  const old = deferred();
  let count = 0;
  const { selection, reviews } = setup(id => ++count === 1 ? old.promise : { productId: id, reviews: [] });
  await selection.select("A");
  await reviews.retry();
  old.resolve(response("A"));
  await flush();
  assert.equal(reviews.getState().status, "empty");
});

test("disposing cancels pending updates and stops observing selection", async () => {
  const pending = deferred();
  let calls = 0;
  const { selection, reviews } = setup(() => { calls++; return pending.promise; });
  let changes = 0;
  const unsubscribe = reviews.subscribe(() => changes++);
  unsubscribe();
  await selection.select("A");
  reviews.dispose();
  pending.resolve(response("A"));
  await selection.select("B");
  await reviews.retry();
  await flush();
  assert.equal(calls, 1);
  assert.equal(changes, 1);
});
