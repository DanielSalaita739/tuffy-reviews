import test from 'node:test';
import assert from 'node:assert/strict';
import { createDashboardRequests } from '../extension/dashboard-requests.mjs';
import { createSavedPageConnection } from '../extension/saved-page-product.mjs';
const tick = () => new Promise(resolve => setImmediate(resolve));
const product = id => ({ productId: id, productName: id, isDemo: id === 'DEMO', price: 19, currency: 'USD' });
const findings = id => ({ productId: id, productName: id, summary: 'Saved analysis', isSample: false });
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
function setup(overrides = {}) {
  const calls = [];
  const loaders = { loadProduct: product, loadReviews: id => ({ productId: id, reviews: [] }),
    loadAnalysis: findings, loadPricing: product, ...overrides };
  const wrapped = Object.fromEntries(Object.entries(loaders).map(([name, loader]) => [name, id => {
    calls.push([name, id]); return loader(id);
  }]));
  return { ...createDashboardRequests(wrapped), calls };
}

test('all four requests use the selected ID without waiting for product details', async () => {
  const pending = deferred();
  const d = setup({ loadProduct: () => pending.promise });
  const loading = d.selection.select('A');
  await tick();
  assert.deepEqual(d.calls, ['loadProduct', 'loadReviews', 'loadAnalysis', 'loadPricing'].map(name => [name, 'A']));
  assert.equal(d.selection.getState().status, 'loading');
  assert.equal(d.reviews.getState().status, 'empty');
  assert.equal(d.analysis.getState().status, 'ready');
  assert.equal(d.pricing.getState().status, 'ready');
  pending.resolve(product('A')); await loading;
  await tick();
  assert.equal(d.calls.length, 4);
});

for (const section of ['loadProduct', 'loadReviews', 'loadAnalysis', 'loadPricing']) {
  test(`${section} failure does not block the other three sections`, async () => {
    const d = setup({ [section]: () => { throw new Error('Service unavailable'); } });
    await d.selection.select('A'); await tick();
    const states = [d.selection, d.reviews, d.analysis, d.pricing].map(c => c.getState());
    const index = ['loadProduct', 'loadReviews', 'loadAnalysis', 'loadPricing'].indexOf(section);
    assert.equal(states[index].status, 'error');
    states.forEach((s, i) => { if (i !== index) assert.ok(['ready', 'empty'].includes(s.status)); });
  });
}

test('search selection and supported Walmart entry share the four-section flow', async () => {
  const d = setup();
  await d.selection.select('SEARCH'); await tick();
  const connection = createSavedPageConnection({
    readPage: async () => 'https://www.walmart.com/ip/controller/123',
    findProducts: async () => [product('WALMART')], selection: d.selection,
    openProduct: id => d.selection.select(id), onState() {},
  });
  await connection.load(); await tick();
  assert.equal(d.calls.length, 8);
  for (const controller of [d.selection, d.reviews, d.analysis, d.pricing]) {
    assert.equal(controller.getState().productId, 'WALMART');
  }
});

test('switching and clearing cannot be undone by delayed section responses', async () => {
  const old = deferred();
  const d = setup({ loadPricing: id => id === 'OLD' ? old.promise : product(id) });
  await d.selection.select('OLD'); await tick();
  await d.selection.select('NEW'); await tick();
  old.resolve(product('OLD')); await tick();
  assert.equal(d.pricing.getState().pricing.productId, 'NEW');
  d.selection.clear();
  for (const c of [d.selection, d.reviews, d.analysis, d.pricing]) assert.equal(c.getState().status, 'idle');
});

test('pricing distinguishes zero, missing data, invalid identity, failure, and retry', async () => {
  let data = { ...product('A'), price: 0 };
  const d = setup({ loadPricing: () => data });
  await d.selection.select('A'); await tick();
  assert.equal(d.pricing.getState().status, 'ready');
  assert.equal(d.pricing.getState().pricing.price, 0);
  data = { ...product('A'), price: null }; await d.pricing.retry();
  assert.equal(d.pricing.getState().status, 'empty');
  data = product('B'); await d.pricing.retry();
  assert.equal(d.pricing.getState().status, 'error');
  data = product('A'); await d.pricing.retry();
  assert.equal(d.pricing.getState().status, 'ready');
});

test('sample analysis waits for confirmed demo metadata and rejects real products', async () => {
  const pending = deferred();
  const d = setup({ loadProduct: () => pending.promise,
    loadAnalysis: id => ({ ...findings(id), isSample: true }) });
  const loading = d.selection.select('DEMO'); await tick();
  assert.equal(d.analysis.getState().status, 'loading');
  pending.resolve(product('DEMO')); await loading; await tick();
  assert.equal(d.analysis.getState().status, 'ready');
  const real = setup({ loadAnalysis: id => ({ ...findings(id), isSample: true }) });
  await real.selection.select('REAL'); await tick();
  assert.equal(real.analysis.getState().status, 'error');
});

// Exercise the same client + selection wiring used by the actual dashboard.
import { createApiClient } from '../extension/api-client.mjs';
test('product selection retires old badge errors before starting new dashboard requests',async()=>{
  const client=createApiClient('http://test',async url=>{
    const [,id,section]=new URL(url).pathname.match(/^\/api\/products\/([^/]+)(?:\/(.+))?$/);
    if(id==='A' && section==='reviews')return {ok:false,status:503,json:async()=>({detail:'A reviews failed'})};
    const data=section==='reviews'?{productId:id,reviews:[]}:
      section==='analysis'?findings(id):product(id);
    return {ok:true,status:200,json:async()=>data};
  });
  client.setSelectedProduct(null);
  const d=createDashboardRequests({
    onSelectionChange:id=>client.setSelectedProduct(id),
    loadProduct:id=>client.request(`/api/products/${id}`),
    loadReviews:id=>client.request(`/api/products/${id}/reviews`),
    loadAnalysis:id=>client.request(`/api/products/${id}/analysis`),
    loadPricing:id=>client.request(`/api/products/${id}/pricing`),
  });
  await d.selection.select('A');await tick();
  assert.equal(d.reviews.getState().status,'error');
  assert.equal(client.getState().label,'API issue');
  await d.selection.retry();await tick();
  assert.equal(client.getState().label,'API issue');
  await d.selection.select('B');await tick();
  assert.equal(d.pricing.getState().status,'ready');
  assert.equal(d.analysis.getState().status,'ready');
  assert.equal(d.reviews.getState().status,'empty');
  assert.equal(client.getState().label,'Connected');
  await d.selection.select('A');await tick();
  assert.equal(client.getState().label,'API issue');
  d.selection.clear();
  assert.equal(client.getState().label,'Connected');
});
