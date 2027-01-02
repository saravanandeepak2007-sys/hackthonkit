const assert = require('node:assert/strict');
const { createClient, ApiError } = require('./dist/generated/client.js');

(async () => {
  const calls = [];
  let next;
  const fakeFetch = async (url, options) => {
    calls.push({ url: new URL(url), options });
    if (options.signal?.aborted) throw new DOMException('Aborted', 'AbortError');
    return next;
  };
  const client = createClient('http://fixture.invalid/base/', fakeFetch);
  next = Response.json({ status: 'mock-ok' });
  assert.deepEqual(await client.health(), { status: 'mock-ok' });
  assert.equal(calls.at(-1).url.pathname, '/base/health');
  next = Response.json([{ id: 1, name: 'space & / \u2603', done: false }]);
  assert.equal((await client.listItems({ q: 'space & / \u2603' })).length, 1);
  assert.equal(calls.at(-1).url.searchParams.get('q'), 'space & / \u2603');
  next = Response.json({ id: 2, name: 'new', done: false }, { status: 201 });
  await client.createItem({ body: { name: 'new' } });
  assert.equal(calls.at(-1).options.method, 'POST');
  assert.equal(calls.at(-1).options.headers['Content-Type'], 'application/json');
  assert.deepEqual(JSON.parse(calls.at(-1).options.body), { name: 'new' });
  next = new Response(null, { status: 204 });
  assert.equal(await client.deleteItem({ item_id: 2 }), undefined);
  assert.equal(calls.at(-1).url.pathname, '/base/items/2');
  next = Response.json({ detail: 'Item not found' }, { status: 404 });
  await assert.rejects(client.getItem({ item_id: 2 }), e => e instanceof ApiError && e.status === 404 && e.body.detail === 'Item not found');
  next = new Response('upstream error', { status: 502 });
  await assert.rejects(client.health(), e => e instanceof ApiError && e.status === 502 && e.body === 'upstream error');
  const controller = new AbortController();
  controller.abort();
  await assert.rejects(client.health({ signal: controller.signal }), e => e.name === 'AbortError');
  assert.equal(calls.at(-1).options.signal, controller.signal);
  console.log('PASS injected-fetch unit checks: success, base path, query encoding, JSON body, 204, JSON/text errors, abort forwarding; no network used');
})().catch(error => { console.error(error); process.exitCode = 1; });
