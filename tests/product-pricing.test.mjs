import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizePricing, renderSavedPricing } from '../extension/product-pricing.mjs';
const observation = (price, capturedAt, extra = {}) => ({productId:'A', price, capturedAt, currency:'USD', ...extra});
const node = () => ({textContent:'', children:[], replaceChildren(...children){this.children=children;},
  set innerHTML(_) {throw new Error('Untrusted text must not be HTML');}});
const elements = () => ({currentPrice:node(), lowestPrice:node(), historyList:node(), historyEmpty:node()});
const doc = {createElement:node};

test('preserves supplied prices and sorts observations by time, including timezone offsets', () => {
  const data={productId:'A', price:30, lowestPrice:12, currency:'USD', history:[
    observation(25,'2026-11-02T10:00:00-08:00'), observation(28,'2026-11-02T16:00:00Z')]};
  const pricing=normalizePricing(data,'A');
  assert.equal(pricing.history[0].price,28);
  assert.equal(data.history[0].price,25);
  assert.equal(pricing.price,30); assert.equal(pricing.lowestPrice,12);
  assert.ok(Object.isFrozen(pricing.history[0]));
});

test('current product-details response shows current price without inventing history or lowest price', () => {
  const pricing=normalizePricing({productId:'A',price:19.99,currency:'USD'},'A');
  const ui=elements();renderSavedPricing(pricing,ui,doc);
  assert.match(ui.currentPrice.textContent,/19.99.*USD/);
  assert.equal(ui.lowestPrice.textContent,'Unavailable');
  assert.equal(ui.historyList.hidden,true);assert.equal(ui.historyEmpty.hidden,false);
});

test('renders zero prices, recorded dates and retailer text without interpreting HTML', () => {
  const ui=elements();
  renderSavedPricing(normalizePricing({productId:'A',price:0,lowestPrice:0,currency:'USD',history:[
    observation(0,'2026-11-02T10:00:00Z',{retailer:'<script>shop</script>'})]},'A'),ui,doc);
  assert.match(ui.currentPrice.textContent,/0.00/);assert.match(ui.lowestPrice.textContent,/0.00/);
  assert.match(ui.historyList.children[0].textContent,/2026-11-02T10:00:00Z.*USD.*<script>shop<\/script>/);
  assert.equal(ui.historyEmpty.hidden,true);
});

test('partial responses retain available history, without calculating absent current or lowest price', () => {
  const ui=elements();renderSavedPricing(normalizePricing({productId:'A',history:[
    observation(15,'2026-11-02T10:00:00Z')]},'A'),ui,doc);
  assert.equal(ui.currentPrice.textContent,'Unavailable');assert.equal(ui.lowestPrice.textContent,'Unavailable');
  assert.equal(ui.historyList.children.length,1);
});

for (const changes of [{productId:'B'},{price:-1},{price:NaN},{lowestPrice:'10'},
  {currency:123},{history:{}},{history:[null]},
  {history:[observation(1,'2026-11-02T10:00:00Z',{productId:'B'})]},
  {history:[observation(1,'not a date')]}]) {
  test(`rejects malformed or wrong-product pricing: ${JSON.stringify(changes)}`,()=>{
    assert.throws(()=>normalizePricing({productId:'A',...changes},'A'));
  });
}

// Exercise the same controller-to-renderer connection used by the popup.
import { renderPricingState } from '../extension/product-pricing.mjs';
import { createDashboardRequests } from '../extension/dashboard-requests.mjs';
const tick = () => new Promise(resolve => setImmediate(resolve));
function pending() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}
function pricingFor(id, price = 10) {
  return { productId:id, price, lowestPrice:price, currency:'USD', history:[
    {productId:id, price, currency:'USD', capturedAt:'2026-11-02T10:00:00Z', retailer:id},
  ] };
}
function dashboard(loadPricing) {
  const d = createDashboardRequests({
    loadProduct:id=>({productId:id,productName:id}),
    loadReviews:id=>({productId:id,reviews:[]}),
    loadAnalysis:id=>({productId:id,productName:id,summary:'Saved',isSample:false}),
    loadPricing,
  });
  const ui = {...elements(), status:node(), retry:node()};
  d.pricing.subscribe(state=>renderPricingState(state,ui,doc));
  return {d,ui};
}

test('switch clears displayed prices and history immediately, then displays the new product', async () => {
  const next = pending();
  const {d,ui}=dashboard(id=>id==='A'?pricingFor(id):next.promise);
  await d.selection.select('A');await tick();
  assert.match(ui.currentPrice.textContent,/10.00/);
  assert.equal(ui.historyList.children.length,1);
  const switching=d.selection.select('B');
  assert.equal(ui.currentPrice.textContent,'Unavailable');
  assert.equal(ui.lowestPrice.textContent,'Unavailable');
  assert.equal(ui.historyList.children.length,0);
  assert.equal(ui.historyEmpty.hidden,true);
  assert.match(ui.status.textContent,/Loading/);
  assert.equal(ui.retry.hidden,true);
  await switching;
  next.resolve(pricingFor('B',20));await tick();
  assert.match(ui.currentPrice.textContent,/20.00/);
  assert.match(ui.historyList.children[0].textContent,/B$/);
});

for (const outcome of ['success','failure']) {
  test(`rapid A-B-A selection ignores the first A's late ${outcome}`,async()=>{
    const first=pending();let calls=0;
    const {d,ui}=dashboard(id=>++calls===1?first.promise:pricingFor(id,calls*10));
    for (const id of ['A','B','A']) {await d.selection.select(id);await tick();}
    if(outcome==='success') first.resolve(pricingFor('A',999));
    else first.reject(new Error('Old request failed'));
    await tick();
    assert.match(ui.currentPrice.textContent,/30.00/);
    assert.equal(d.pricing.getState().status,'ready');
  });
  test(`returning to search ignores a late pricing ${outcome}`,async()=>{
    const late=pending();const {d,ui}=dashboard(()=>late.promise);
    await d.selection.select('A');await tick();d.selection.clear();
    if(outcome==='success') late.resolve(pricingFor('A'));
    else late.reject(new Error('Old request failed'));
    await tick();
    assert.equal(d.pricing.getState().status,'idle');
    assert.equal(ui.currentPrice.textContent,'Unavailable');
    assert.equal(ui.historyList.children.length,0);
    assert.match(ui.status.textContent,/Select a product/);
    assert.equal(ui.retry.hidden,true);
  });
}

for (const failure of [new TypeError('Failed to fetch'),Object.assign(new Error('private server details'),{status:500}),
  Object.assign(new Error('Not found'),{status:404}),{productId:'WRONG',price:10}]) {
  test(`pricing failure (${failure.status || failure.name || 'wrong ID'}) clears old display and retry recovers`,async()=>{
    let response=pricingFor('A');
    const {d,ui}=dashboard(()=>{if(response instanceof Error)throw response;return response;});
    await d.selection.select('A');await tick();
    response=failure;await d.pricing.retry();
    assert.equal(ui.currentPrice.textContent,'Unavailable');
    assert.equal(ui.historyList.children.length,0);
    assert.equal(ui.historyEmpty.hidden,true);
    assert.equal(d.pricing.getState().status,failure.status===404?'empty':'error');
    assert.equal(ui.retry.hidden,failure.status===404);
    assert.doesNotMatch(ui.status.textContent,/private server details/);
    response=pricingFor('A',25);await d.pricing.retry();
    assert.match(ui.currentPrice.textContent,/25.00/);
    assert.equal(ui.retry.hidden,true);
  });
}

test('empty pricing is distinct from failure and never displays zero',async()=>{
  const {d,ui}=dashboard(id=>({productId:id,history:[]}));
  await d.selection.select('A');await tick();
  assert.equal(d.pricing.getState().status,'empty');
  assert.equal(ui.currentPrice.textContent,'Unavailable');
  assert.match(ui.status.textContent,/No saved pricing/);
  assert.equal(ui.retry.hidden,true);
});

test('overlapping retries use only the newest result and pricing failure leaves other sections intact',async()=>{
  const old=pending();let calls=0;
  const {d,ui}=dashboard(id=>{
    calls++;
    if(calls===1) throw new Error('offline');
    return calls===2?old.promise:pricingFor(id,45);
  });
  await d.selection.select('A');await tick();
  assert.equal(d.selection.getState().status,'ready');
  assert.equal(d.reviews.getState().status,'empty');
  assert.equal(d.analysis.getState().status,'ready');
  const retry=d.pricing.retry();await d.pricing.retry();
  old.reject(new Error('stale retry'));await retry;
  assert.match(ui.currentPrice.textContent,/45.00/);
  assert.equal(d.pricing.getState().status,'ready');
});
