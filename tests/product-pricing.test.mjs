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
