const {test} = require('node:test');
const assert = require('node:assert/strict');
const {request} = require('./client.cjs');
test('preserves idempotency key and payload on submission', async () => {
  global.fetch = async (path, opts) => {
    assert.equal(path, '/api/requests');
    assert.equal(opts.headers['Idempotency-Key'], 'same-key');
    assert.deepEqual(JSON.parse(opts.body), {title:'Synthetic',kind:'summary'});
    return {ok:true,json:async () => ({status:'pending'})};
  };
  assert.equal((await request('/api/requests','POST',{title:'Synthetic',kind:'summary'},'same-key')).status, 'pending');
});
test('surfaces version conflict instead of reporting success', async () => {
  global.fetch = async () => ({ok:false,status:409,json:async () => ({error:'Conflict'})});
  await assert.rejects(request('/api/requests/id','PATCH',{}), /Conflict/);
});
