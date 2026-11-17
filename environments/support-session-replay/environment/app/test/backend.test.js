import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { call, scratchDataDir } from './helpers.js';

scratchDataDir({ u_in: { analytics: true, diagnostics: true }, u_out: { analytics: false, diagnostics: false } });
const { start } = await import('../src/server.js');
const { allows, consentFor } = await import('../src/consent.js');
const { isSensitiveTarget, scrubText } = await import('../src/sanitize.js');

let server;
before(async () => { server = await start(0); });
after(() => server.close());

const ev = (over) => ({ sessionId: 'ws_1', visitorId: 'v_1', userId: null, ts: Date.parse('2026-11-16T10:00:00Z'), type: 'click', target: { selector: '#help' }, ...over });

test('consent purposes: analytics opt-out, diagnostics opt-in', () => {
  assert.equal(allows(consentFor(null), 'analytics'), true);
  assert.equal(allows(consentFor(null), 'diagnostics'), false);
  assert.equal(allows(consentFor('u_in'), 'diagnostics'), true);
  assert.equal(allows(consentFor('u_unknown'), 'diagnostics'), false);
  assert.equal(allows(consentFor('u_out'), 'analytics'), false);
});

test('events are counted, opted-out users are not', async () => {
  const r = await call(server, 'POST', '/v1/events', { events: [ev(), ev({ userId: 'u_out' }), ev({ type: 'bogus' })] });
  assert.equal(r.status, 202);
  assert.deepEqual([r.json.accepted, r.json.counted, r.json.rejected.length], [2, 1, 1]);
  const m = await call(server, 'GET', '/v1/metrics');
  assert.equal(m.json.byType.click['2026-11-16'], 1);
});

test('chat transcript scrubs card numbers and emails', async () => {
  const s = await call(server, 'POST', '/v1/chat/sessions', { widgetSessionId: 'ws_1', visitorId: 'v_1' });
  assert.equal(s.status, 201);
  await call(server, 'POST', `/v1/chat/sessions/${s.json.id}/messages`, { from: 'user', text: 'card 4111 1111 1111 1111 mail a@b.co' });
  const t = await call(server, 'GET', `/v1/chat/sessions/${s.json.id}/transcript`);
  assert.equal(t.json.messages[0].text, 'card [card] mail [email]');
});

test('sensitive targets', () => {
  assert.equal(isSensitiveTarget({ sensitive: true, name: 'x' }), true);
  assert.equal(isSensitiveTarget({ name: 'card_number' }), true);
  assert.equal(isSensitiveTarget({ name: 'order_id' }), false);
  assert.equal(scrubText('hi'), 'hi');
});
