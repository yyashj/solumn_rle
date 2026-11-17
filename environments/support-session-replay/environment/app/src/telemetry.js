// Widget telemetry. The widget batches events every few seconds:
//
//   POST /v1/events {"events": [{
//     "sessionId": "ws_...",          widget (page) session, starts at page load
//     "visitorId": "v_...",           cookie id, always present
//     "userId": "u_..." | null,       set once the user is logged in
//     "ts": 1763370000000,            epoch ms, client clock
//     "type": "nav" | "click" | "focus" | "blur" | "input" | "keydown" | "error",
//     "target": {"selector": "#order-id", "name": "order_id", "sensitive": false},
//     "value": "...",                 input: current field value
//     "key": "a",                     keydown: key pressed
//     "url": "/orders/123",           nav: new location
//     "message": "..."                error: JS error text
//   }]}
//
// Today we only keep aggregate counters (metrics.json): events per type per day
// and widget errors per page. Nothing per person is stored.
import fs from 'node:fs';
import path from 'node:path';
import { config, paths } from './config.js';
import { allows, consentFor } from './consent.js';
import { HttpError } from './http.js';

export const EVENT_TYPES = new Set(['nav', 'click', 'focus', 'blur', 'input', 'keydown', 'error']);

export function validateEvent(ev) {
  if (!ev || typeof ev !== 'object') return 'event must be an object';
  if (typeof ev.sessionId !== 'string' || !ev.sessionId) return 'sessionId required';
  if (typeof ev.visitorId !== 'string' || !ev.visitorId) return 'visitorId required';
  if (!Number.isFinite(ev.ts)) return 'ts must be epoch ms';
  if (!EVENT_TYPES.has(ev.type)) return `unknown type ${ev.type}`;
  return null;
}

export function readMetrics() {
  try {
    return JSON.parse(fs.readFileSync(paths.metrics(), 'utf8'));
  } catch {
    return { byType: {}, errorsByPage: {}, updatedAt: null };
  }
}

function writeJsonAtomic(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2));
  fs.renameSync(tmp, file);
}

// Hooks run for every event that passed the gate, after counting. Kept as a list
// so other consumers can subscribe without touching the ingest loop.
export const eventSinks = [];

export function ingestBatch(body) {
  const events = body?.events;
  if (!Array.isArray(events)) throw new HttpError(400, 'events must be an array');
  if (events.length > config.maxEventsPerBatch) throw new HttpError(413, 'too many events');

  const metrics = readMetrics();
  let accepted = 0;
  let counted = 0;
  const rejected = [];
  for (const [i, ev] of events.entries()) {
    const problem = validateEvent(ev);
    if (problem) {
      rejected.push({ index: i, problem });
      continue;
    }
    accepted += 1;
    const consent = consentFor(ev.userId);
    if (!allows(consent, 'analytics')) continue;
    counted += 1;
    const day = new Date(ev.ts).toISOString().slice(0, 10);
    metrics.byType[ev.type] ??= {};
    metrics.byType[ev.type][day] = (metrics.byType[ev.type][day] ?? 0) + 1;
    if (ev.type === 'error') {
      const page = String(ev.url ?? 'unknown').split('?')[0];
      metrics.errorsByPage[page] = (metrics.errorsByPage[page] ?? 0) + 1;
    }
    for (const sink of eventSinks) sink(ev, consent);
  }
  metrics.updatedAt = new Date().toISOString();
  writeJsonAtomic(paths.metrics(), metrics);
  return { accepted, counted, rejected };
}
