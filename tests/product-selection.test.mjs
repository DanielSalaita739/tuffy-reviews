import test from "node:test";
import assert from "node:assert/strict";
import { createProductSelection } from "../extension/product-selection.mjs";

const product = id => ({ productId: id, productName: `Product ${id}`, price: null });
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

test("selection exposes the exact ID and fresh product to dashboard subscribers", async () => {
  const calls = [];
  const selection = createProductSelection(async id => { calls.push(id); return product(id); });
  const states = [];
  selection.subscribe(state => states.push(state));
  await selection.select("P12345");
  assert.deepEqual(calls, ["P12345"]);
  assert.deepEqual(states.map(state => state.status), ["idle", "loading", "ready"]);
  assert.equal(selection.getState().productId, "P12345");
  assert.deepEqual(selection.getState().product, product("P12345"));
  assert.equal(Object.isFrozen(selection.getState().product), true);
});

test("switching products immediately removes old details while the new product loads", async () => {
  const second = deferred();
  const selection = createProductSelection(id => id === "A" ? product(id) : second.promise);
  await selection.select("A");
  const loading = selection.select("B");
  assert.equal(selection.getState().productId, "B");
  assert.equal(selection.getState().product, null);
  second.resolve(product("B"));
  await loading;
  assert.deepEqual(selection.getState().product, product("B"));
});

for (const outcome of ["success", "failure"]) {
  test(`a delayed old ${outcome} cannot replace the current product`, async () => {
    const old = deferred();
    const selection = createProductSelection(id => id === "A" ? old.promise : product(id));
    const loading = selection.select("A");
    await selection.select("B");
    if (outcome === "success") old.resolve(product("A"));
    else old.reject(new Error("Old failure"));
    await loading;
    assert.equal(selection.getState().status, "ready");
    assert.equal(selection.getState().productId, "B");
  });
}

test("back clears selection and ignores a response that arrives afterwards", async () => {
  const pending = deferred();
  const selection = createProductSelection(() => pending.promise);
  const loading = selection.select("A");
  selection.clear();
  pending.resolve(product("A"));
  await loading;
  assert.equal(selection.getState().status, "idle");
  assert.equal(selection.getState().productId, null);
  assert.equal(selection.getState().product, null);
});

test("an unavailable product exposes a clear error and no previous details", async () => {
  const selection = createProductSelection(async id => {
    if (id === "A") return product(id);
    throw Object.assign(new Error("Product unavailable"), { status: 404 });
  });
  await selection.select("A");
  await selection.select("DELETED");
  assert.equal(selection.getState().status, "error");
  assert.equal(selection.getState().unavailable, true);
  assert.equal(selection.getState().product, null);
});

test("retry can recover from a connection failure", async () => {
  let fail = true;
  const selection = createProductSelection(async id => {
    if (fail) throw new Error("Cannot reach the API");
    return product(id);
  });
  await selection.select("A");
  assert.equal(selection.getState().unavailable, false);
  assert.equal(selection.getState().error, "Cannot reach the API");
  fail = false;
  await selection.select(selection.getState().productId);
  assert.equal(selection.getState().status, "ready");
  assert.equal(selection.getState().error, null);
});

test("a response for the wrong product is never shown", async () => {
  const selection = createProductSelection(() => product("WRONG"));
  await selection.select("A");
  assert.equal(selection.getState().status, "error");
  assert.equal(selection.getState().product, null);
});

test("dashboard sections can unsubscribe from selection updates", async () => {
  const selection = createProductSelection(product);
  let count = 0;
  const unsubscribe = selection.subscribe(() => count++);
  unsubscribe();
  await selection.select("A");
  assert.equal(count, 1);
});
