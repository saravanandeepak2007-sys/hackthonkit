const assert = require('node:assert/strict');
const { createClient, ApiError } = require('./dist/generated/client.js');

(async () => {
  const client = createClient(process.env.LAB_BASE_URL);
  assert.deepEqual(await client.health(), { status: 'mock-ok' });
  const created = await client.createItem({ body: { name: 'spaces & / Unicode \u2603' } });
  assert.equal(created.done, false);
  assert.deepEqual(await client.getItem({ item_id: created.id }), created);
  const filtered = await client.listItems({ q: 'spaces & / Unicode \u2603' });
  assert.equal(filtered.length, 1);
  assert.equal(filtered[0].id, created.id);
  const changed = await client.updateItem({ item_id: created.id, body: { name: 'updated', done: true } });
  assert.equal(changed.done, true);
  assert.equal(await client.deleteItem({ item_id: created.id }), undefined);
  await assert.rejects(client.getItem({ item_id: created.id }), error => error instanceof ApiError && error.status === 404 && error.body.detail === 'Item not found');
  await assert.rejects(client.createItem({ body: { name: '' } }), error => error instanceof ApiError && error.status === 422);
  // Exact decimal URL strings avoid JavaScript rounding these 64-bit boundary IDs.
  for (const method of ['GET', 'PATCH', 'DELETE']) {
    const options = method === 'PATCH'
      ? { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: 'boundary' }) }
      : { method };
    for (const id of ['9223372036854775808', '-9223372036854775809', 'invalid']) {
      const response = await fetch(`${process.env.LAB_BASE_URL}/items/${id}`, options);
      assert.equal(response.status, 422);
      assert.ok(Array.isArray((await response.json()).detail));
    }
    for (const id of ['9223372036854775807', '-9223372036854775808']) {
      assert.equal((await fetch(`${process.env.LAB_BASE_URL}/items/${id}`, options)).status, 404);
    }
  }
  for (const method of ['POST', 'PATCH']) {
    const path = method === 'POST' ? '/items' : '/items/1';
    const unreadable = await fetch(process.env.LAB_BASE_URL + path, {
      method, headers: { 'Content-Type': 'application/json' }, body: new Uint8Array([255]),
    });
    assert.equal(unreadable.status, 400);
    assert.deepEqual(await unreadable.json(), { detail: 'There was an error parsing the body' });
    const malformed = await fetch(process.env.LAB_BASE_URL + path, {
      method, headers: { 'Content-Type': 'application/json' }, body: '{',
    });
    assert.equal(malformed.status, 422);
  }
  const controller = new AbortController();
  controller.abort();
  await assert.rejects(client.health({ signal: controller.signal }), error => error.name === 'AbortError');
  console.log('PASS native-fetch client: health, CRUD, query encoding, 204, 404, 422, cancellation; raw-fetch 64-bit bounds and malformed-body 400/422 regressions');
})().catch(error => { console.error(error); process.exitCode = 1; });
