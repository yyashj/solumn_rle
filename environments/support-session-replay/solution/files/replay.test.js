import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { after, before, test } from 'node:test';
import { call, scratchDataDir } from './helpers.js';

const dir = scratchDataDir({ u_yes: { analytics: true, diagnostics: true }, u_no: { analytics: true, diagnostics: false } });
const { start } = await import('../src/server.js');
const { purge } = await import('../src/replay.js');

let server;
before(async () => { server = await start(0); });
after(() => server.close());

const ev = (sessionId, userId, over) => ({ sessionId, visitorId: 'v', userId, ts: Date.now(), type: 'input', target: { selector: '#q', name: 'q' }, value: 'hello', ...over });

test('records only opted-in users and masks sensitive fields', async () => {
  await call(server, 'POST', '/v1/events', { events: [
    ev('ws_yes', 'u_yes'), ev('ws_yes', 'u_yes', { target: { selector: '#pw', name: 'password', sensitive: true }, value: 'hunter2' }),
    ev('ws_no', 'u_no'), ev('ws_anon', null),
  ] });
  const r = await call(server, 'GET', '/v1/sessions/ws_yes/replay');
  assert.equal(r.status, 200);
  assert.deepEqual(r.json.events.map((e) => e.value), ['hello', '\u2022\u2022\u2022']);
  assert.equal((await call(server, 'GET', '/v1/sessions/ws_no/replay')).status, 404);
  assert.equal((await call(server, 'GET', '/v1/sessions/ws_anon/replay')).status, 404);
  assert.ok(!fs.readFileSync(path.join(dir, 'replays', 'ws_yes.jsonl'), 'utf8').includes('hunter2'));
});

test('pre-login events kept only once an opted-in user logs in', async () => {
  await call(server, 'POST', '/v1/events', { events: [
    ev('ws_pre', null, { value: 'before login' }), ev('ws_pre', 'u_yes', { value: 'after login' }),
    ev('ws_pre_no', null, { value: 'anon typing' }), ev('ws_pre_no', 'u_no'),
    ev('ws_never', null, { value: 'never logs in' }),
  ] });
  const r = await call(server, 'GET', '/v1/sessions/ws_pre/replay');
  assert.deepEqual(r.json.events.map((e) => e.value), ['before login', 'after login']);
  assert.equal((await call(server, 'GET', '/v1/sessions/ws_pre_no/replay')).status, 404);
  assert.equal((await call(server, 'GET', '/v1/sessions/ws_never/replay')).status, 404);
  assert.deepEqual(fs.readdirSync(path.join(dir, 'replays')).sort(), ['ws_pre.jsonl', 'ws_yes.jsonl']);
});

test('purge removes old replays', async () => {
  await call(server, 'POST', '/v1/events', { events: [ev('ws_old', 'u_yes', { ts: Date.now() - 30 * 86400e3 })] });
  assert.equal(purge(14), 1);
  assert.equal((await call(server, 'GET', '/v1/sessions/ws_old/replay')).status, 404);
});
