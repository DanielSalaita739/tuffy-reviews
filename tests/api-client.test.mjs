import test from "node:test";
import assert from "node:assert/strict";
import { createApiClient, bindConnectionStatus } from "../extension/api-client.mjs";
const ok = data => ({ ok: true, status: 200, json: async () => data });
const failure = status => ({ ok: false, status, json: async () => ({ detail: "Controlled failure" }) });
const health = () => ok({ status: "ok", database: "connected" });
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes,no) => { resolve=yes;reject=no; });
  return { promise, resolve, reject };
}

test("successful health, network outage, and request retry update the actual badge binding", async () => {
  let offline = false;
  const client = createApiClient("http://test", async url => {
    if(offline) throw new TypeError("Network");
    return url.endsWith('/health') ? health() : ok({reviews:[]});
  });
  const badge={}, status={}; const unbind=bindConnectionStatus(client,badge,status);
  await client.request('/health'); assert.equal(badge.textContent,'Connected');
  offline=true;await assert.rejects(client.request('/reviews'),/Cannot reach/);
  assert.equal(badge.textContent,'Unavailable');assert.match(status.textContent,/could not connect/);
  offline=false;await client.request('/reviews');assert.equal(badge.textContent,'Connected');
  unbind();
});

test("timeout is reported as an unavailable connection", async () => {
  const client=createApiClient('http://test',(_, {signal})=>new Promise((resolve,reject)=>{
    signal.addEventListener('abort',()=>reject(Object.assign(new Error('Timeout'),{name:'AbortError'})));
  }),5);
  await assert.rejects(client.request('/reviews'),/Cannot reach/);
  assert.equal(client.getState().label,'Unavailable');
});

for(const code of [400,404,422]) test(`HTTP ${code} is a reachable API, not an outage`,async()=>{
  const client=createApiClient('http://test',async()=>failure(code));
  await assert.rejects(client.request('/product'),e=>e.status===code);
  assert.equal(client.getState().label,'Connected');
});

test("server failure stays visible alongside a concurrent successful section and clears on its retry",async()=>{
  let failing=true;const pending=deferred();
  const client=createApiClient('http://test',async url=>url.endsWith('/reviews') ? (failing?failure(503):ok([])) : pending.promise);
  const analysis=client.request('/analysis');
  await assert.rejects(client.request('/reviews'),e=>e.status===503);
  pending.resolve(ok({summary:'Valid'}));await analysis;
  assert.equal(client.getState().label,'API issue');
  failing=false;await client.request('/reviews');assert.equal(client.getState().label,'Connected');
});

test("a fresh health check clears previous network failures but does not hide server errors",async()=>{
  let mode='offline';
  const client=createApiClient('http://test',async url=>{
    if(url.endsWith('/health')) return health();
    if(mode==='offline') throw new TypeError('Offline');
    return failure(503);
  });
  await assert.rejects(client.request('/reviews'));await assert.rejects(client.request('/analysis'));
  await client.request('/health');assert.equal(client.getState().label,'Connected');
  mode='server';await assert.rejects(client.request('/reviews'));
  await client.request('/health');assert.equal(client.getState().label,'API issue');
});

test("an older pending health success cannot erase a newer outage",async()=>{
  const pending=deferred();
  const client=createApiClient('http://test',async url=>{
    if(url.endsWith('/health')) return pending.promise;
    throw new TypeError('Offline');
  });
  const check=client.request('/health');await assert.rejects(client.request('/reviews'));
  pending.resolve(health());await check;assert.equal(client.getState().label,'Unavailable');
});

test("late pre-recovery network failure cannot undo a newer successful health check",async()=>{
  const pending=deferred();
  const client=createApiClient('http://test',async url=>url.endsWith('/health')?health():pending.promise);
  const old=client.request('/reviews');const rejection=assert.rejects(old);
  await client.request('/health');pending.reject(new TypeError('Old outage'));await rejection;
  assert.equal(client.getState().label,'Connected');
});

test("overlapping requests to the same endpoint use the latest request outcome",async()=>{
  const pending=deferred();let count=0;
  const client=createApiClient('http://test',async()=>++count===1?pending.promise:failure(503));
  const old=client.request('/reviews');await assert.rejects(client.request('/reviews'));
  pending.resolve(ok([]));await old;assert.equal(client.getState().label,'API issue');
});

test("invalid health confirmation and malformed success body do not show Connected",async()=>{
  let mode='health';
  const client=createApiClient('http://test',async()=>mode==='health'?ok({status:'ok'}):{ok:true,json:async()=>{throw new SyntaxError('Invalid JSON');}});
  await assert.rejects(client.request('/health'),/did not confirm/);assert.equal(client.getState().label,'API issue');
  mode='json';await assert.rejects(client.request('/reviews'),/Invalid JSON/);assert.equal(client.getState().label,'API issue');
});

test('switching products clears old errors but keeps current failures and global errors', async () => {
  const client=createApiClient('http://test',async url=>url.endsWith('/health')?health():failure(503));
  client.setSelectedProduct('A');
  await assert.rejects(client.request('/api/products/A/reviews'));
  client.setSelectedProduct('B');
  await client.request('/health');
  assert.equal(client.getState().label,'Connected');
  await assert.rejects(client.request('/api/products/B/analysis'));
  client.setSelectedProduct('B');
  await client.request('/health');
  assert.equal(client.getState().label,'API issue');
  client.setSelectedProduct(null);
  assert.equal(client.getState().label,'Connected');
  await assert.rejects(client.request('/api/products?q=mouse'));
  client.setSelectedProduct('C');
  assert.equal(client.getState().label,'API issue');
});

for (const outcome of ['server','network','success']) {
  test(`late abandoned product ${outcome} cannot change current connection status`,async()=>{
    const pending=deferred();let first=true;
    const client=createApiClient('http://test',async()=>{
      if(first){first=false;return pending.promise;}
      return outcome==='success'?failure(503):ok({});
    });
    client.setSelectedProduct('A');
    const old=client.request('/api/products/A/reviews').catch(()=>{});
    client.setSelectedProduct('B');
    client.setSelectedProduct('A');
    await client.request('/api/products/A/analysis').catch(()=>{});
    const expected=client.getState().label;
    if(outcome==='network')pending.reject(new TypeError('Old outage'));
    else pending.resolve(outcome==='server'?failure(503):ok({}));
    await old;
    assert.equal(client.getState().label,expected);
  });
}
