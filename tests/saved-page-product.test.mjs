import test from "node:test";
import assert from "node:assert/strict";
import { createSavedPageConnection, isSupportedProductPage, readActiveProductPage, watchProductPageChanges } from "../extension/saved-page-product.mjs";
import { createProductSelection } from "../extension/product-selection.mjs";

const url = "https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314";
const saved = { productId: "P7d1fe930a95f58ab942b45b9ad2084c3", productName: "Logitech M185", isDemo: false };
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
function setup(overrides = {}) {
  const states = [], opened = [], queries = [];
  const selection = createProductSelection(id => ({ ...saved, productId: id }));
  const connection = createSavedPageConnection({
    readPage: async () => url,
    findProducts: async query => { queries.push(query); return [saved]; },
    selection,
    openProduct: id => { opened.push(id); void selection.select(id); },
    onState: state => states.push(state),
    ...overrides,
  });
  return { connection, selection, states, opened, queries };
}

test("the current page opens the saved ID through the existing dashboard selection", async () => {
  const { connection, selection, states, opened, queries } = setup();
  await connection.load();
  assert.deepEqual(queries, [url]);
  assert.deepEqual(opened, [saved.productId]);
  assert.deepEqual(states.map(s => s.status), ["loading", "ready"]);
  assert.equal(selection.getState().productId, saved.productId);
  assert.equal(selection.getState().status, "ready");
  assert.equal(states.at(-1).product, saved);
});

for (const page of [url, "https://walmart.com/ip/16207314", `${url}/?utm_source=test#reviews`]) {
  test(`supports the Walmart item URL ${page}`, () => assert.equal(isSupportedProductPage(page), true));
}
for (const page of ["chrome://extensions", "", "invalid", "https://walmart.com/", "https://walmart.com/search?q=mouse", "https://walmart.com/ip/16207314/extra", "https://walmart.com.evil.example/ip/16207314", "https://user@walmart.com/ip/16207314", "https://walmart.com:9000/ip/16207314", "https://amazon.com/dp/16207314"]) {
  test(`unsupported page does not query the API: ${page}`, async () => {
    const { connection, states, queries, opened } = setup({ readPage: async () => page });
    await connection.load();
    assert.deepEqual(queries, []);
    assert.deepEqual(opened, []);
    assert.match(states.at(-1).error, /not supported/);
  });
}

for (const [response, message] of [
  [[], /not been saved/],
  [[{ ...saved, isDemo: true }], /not been saved/],
  [[saved, { ...saved, productId: "OTHER" }], /More than one/],
  [[{ ...saved, productId: "active-page" }], /could not be confirmed/],
  [[null], /could not be confirmed/],
  [{}, /could not be confirmed/],
]) {
  test(`no dashboard opens for an unconfirmed match: ${JSON.stringify(response)}`, async () => {
    const { connection, selection, states, opened } = setup({ findProducts: async () => response });
    await selection.select("PREVIOUS");
    await connection.load();
    assert.equal(selection.getState().status, "idle");
    assert.deepEqual(opened, []);
    assert.match(states.at(-1).error, message);
  });
}

test("refresh clears old details immediately and recovers after the API returns", async () => {
  let offline = true;
  const app = setup({ findProducts: async () => {
    if (offline) throw new Error("Cannot reach the API. Start the backend, then try again.");
    return [saved];
  } });
  await app.selection.select("OLD");
  const loading = app.connection.load();
  assert.equal(app.selection.getState().product, null);
  assert.equal(app.states.at(-1).status, "loading");
  await loading;
  assert.match(app.states.at(-1).error, /Cannot reach the API/);
  offline = false;
  await app.connection.load();
  assert.equal(app.selection.getState().productId, saved.productId);
});

for (const outcome of ["success", "failure"]) {
  test(`a delayed old ${outcome} cannot overwrite a new page`, async () => {
    const pending = deferred();
    let calls = 0;
    const newer = { ...saved, productId: "NEW" };
    const app = setup({ findProducts: () => ++calls === 1 ? pending.promise : [newer] });
    const first = app.connection.load();
    await Promise.resolve();
    await app.connection.load();
    if (outcome === "success") pending.resolve([saved]);
    else pending.reject(new Error("Old error"));
    await first;
    assert.deepEqual(app.opened, ["NEW"]);
    assert.equal(app.states.at(-1).product.productId, "NEW");
    assert.equal(app.selection.getState().productId, "NEW");
  });
}

test("a delayed tab read cannot query the old page after navigation", async () => {
  const pending = deferred();
  let calls = 0;
  const app = setup({ readPage: () => ++calls === 1 ? pending.promise : "chrome://extensions" });
  const first = app.connection.load();
  await app.connection.load();
  pending.resolve(url);
  await first;
  assert.deepEqual(app.queries, []);
  assert.match(app.states.at(-1).error, /not supported/);
});

for (const action of ["search", "back"]) {
  test(`a late page match cannot undo the user's ${action} action`, async () => {
    const pending = deferred();
    const app = setup({ findProducts: () => pending.promise });
    const loading = app.connection.load();
    await Promise.resolve();
    if (action === "search") await app.selection.select("SEARCH");
    else app.selection.clear();
    pending.resolve([saved]);
    await loading;
    assert.deepEqual(app.opened, []);
    assert.equal(app.selection.getState().productId, action === "search" ? "SEARCH" : null);
  });
}

test("navigation to an unsupported page removes the previous selected product", async () => {
  let page = url;
  const app = setup({ readPage: async () => page });
  await app.connection.load();
  page = "https://walmart.com/search?q=mouse";
  await app.connection.load();
  assert.equal(app.selection.getState().product, null);
  assert.equal(app.selection.getState().status, "idle");
  assert.match(app.states.at(-1).error, /not supported/);
});

test("a record removed between lookup and opening uses the existing unavailable state", async () => {
  const selection = createProductSelection(async () => { throw Object.assign(new Error("Missing"), { status: 404 }); });
  const app = setup({ selection, openProduct: id => { void selection.select(id); } });
  await app.connection.load();
  assert.equal(selection.getState().unavailable, true);
  assert.equal(selection.getState().product, null);
});

test("tab reading uses the active window and pending URL without scraping or a write", async () => {
  let query;
  const result = await readActiveProductPage({ query: async args => {
    query = args;
    return [{ url, pendingUrl: "https://walmart.com/ip/OTHER" }];
  } });
  assert.deepEqual(query, { active: true, currentWindow: true });
  assert.equal(result, "https://walmart.com/ip/OTHER");
  assert.equal(await readActiveProductPage({ query: async () => [] }), "");
  await assert.rejects(readActiveProductPage({}), /browser extension/);
});

test("tab navigation refreshes only relevant events and listeners can be removed", () => {
  const event = () => {
    const listeners = new Set();
    return { addListener: cb => listeners.add(cb), removeListener: cb => listeners.delete(cb), emit: (...args) => listeners.forEach(cb => cb(...args)) };
  };
  const tabs = { onUpdated: event(), onActivated: event() };
  let calls = 0;
  const stop = watchProductPageChanges(() => calls++, tabs);
  tabs.onUpdated.emit(1, { url }, { active: false });
  tabs.onUpdated.emit(1, { status: "complete" }, { active: true });
  assert.equal(calls, 0);
  tabs.onUpdated.emit(1, { url }, { active: true });
  tabs.onActivated.emit({ tabId: 2 });
  assert.equal(calls, 2);
  stop();
  tabs.onActivated.emit({ tabId: 3 });
  assert.equal(calls, 2);
});
