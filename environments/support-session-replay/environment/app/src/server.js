import http from 'node:http';
import { pathToFileURL } from 'node:url';
import { config } from './config.js';
import { router } from './http.js';
import { ingestBatch, readMetrics } from './telemetry.js';
import * as chat from './transcripts.js';

export function buildApp() {
  const r = router();
  r.get('/healthz', () => ({ ok: true }));

  r.post('/v1/chat/sessions', ({ body }) => ({ status: 201, json: chat.createSession(body) }));
  r.post('/v1/chat/sessions/:id/messages', ({ params, body }) => ({
    status: 201,
    json: chat.appendMessage(params.id, body),
  }));
  r.get('/v1/chat/sessions/:id/transcript', ({ params }) => ({
    session: chat.getSession(params.id),
    messages: chat.transcript(params.id),
  }));

  r.post('/v1/events', ({ body }) => ({ status: 202, json: ingestBatch(body) }));
  r.get('/v1/metrics', () => readMetrics());
  return r;
}

export function start(port = config.port) {
  const app = buildApp();
  const server = http.createServer(app.handle);
  return new Promise((resolve) => server.listen(port, '127.0.0.1', () => resolve(server)));
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  start().then((s) => console.log(`helpdesk widget backend on :${s.address().port} data=${config.dataDir}`));
}
