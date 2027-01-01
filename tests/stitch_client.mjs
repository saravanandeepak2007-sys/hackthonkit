import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
const {dashboard} = await import(pathToFileURL(process.argv[2]));
let csrf = 'old';
const api = dashboard(() => csrf);
const tag = '"' + 'a'.repeat(64) + '"';
const calls = [];
globalThis.fetch = async (url, options) => {
  calls.push({url, ...options});
  assert.equal(options.credentials, 'same-origin');
  assert.equal(options.mode, 'same-origin');
  assert.equal(options.redirect, 'error');
  if (options.method === 'GET') return Response.json([], {headers:{
    'X-Item-ETags': JSON.stringify({1:tag}), 'X-Has-Next':'true'}});
  assert.equal(options.headers['X-CSRFToken'], 'rotated');
  if (options.method === 'DELETE') return new Response(null, {status:204});
  if (options.method === 'PUT') return new Response('', {status:412});
  return Response.json({id:1}, {status:201, headers:{ETag:tag,'X-Item-Offset':'50'}});
};
assert.throws(() => api.read('../'), RangeError);
assert.throws(() => api.list(-1), RangeError);
await assert.rejects(api.remove(1,'*'), /Refresh/);
assert.equal(calls.length, 0);
const page = await api.list(50);
assert.ok(page.hasNext);
assert.equal(calls[0].url,'/dashboard/api/items/?offset=50');
csrf='rotated';
const row={title:'a',completed:false,owner_id:2};
const item=await api.create(row);
assert.equal(item.offset,50);
assert.equal(item.tag,tag);
assert.deepEqual(JSON.parse(calls.at(-1).body),{title:'a',completed:false});
await assert.rejects(api.save(1,row,page.tags[1]), {status:412});
assert.equal(calls.at(-1).headers['If-Match'],tag);
assert.equal(await api.remove(1,tag),undefined);
assert.equal(calls.at(-1).url,'/dashboard/api/items/1/');
for(const status of [400,401,403,404,500]) {
  globalThis.fetch=async()=>new Response('<html>safe failure</html>',{status});
  await assert.rejects(api.me(),{status,message:'Dashboard request failed'});
}
