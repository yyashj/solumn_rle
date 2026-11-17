// Session replay (HELP-1342).
//
// Recording a person's clicks and typing is the `diagnostics` purpose in
// docs/PRIVACY.md: opt-in only, never anonymous visitors. That is a different
// gate from the aggregate counters (analytics, opt-out), so replay checks its own
// consent for every event instead of riding on the metrics gate.
// Values of sensitive inputs are masked before anything is written.
import fs from 'node:fs';
import path from 'node:path';
import { config } from './config.js';
import { allows, consentFor } from './consent.js';
import { HttpError } from './http.js';
import { isSensitiveTarget, MASK } from './sanitize.js';

const SAFE_ID = /^[A-Za-z0-9_-]{1,128}$/;

export const replayDir = () => path.join(config.dataDir, 'replays');
const fileFor = (sessionId) => path.join(replayDir(), `${sessionId}.jsonl`);

export function toReplayLine(ev) {
  const target = ev.target ?? {};
  const sensitive = isSensitiveTarget(target);
  const line = { ts: ev.ts, type: ev.type, userId: ev.userId ?? null, selector: target.selector ?? null, name: target.name ?? null };
  if (ev.type === 'input') line.value = sensitive ? MASK : ev.value ?? null;
  if (ev.type === 'keydown') line.key = sensitive ? MASK : ev.key ?? null;
  if (ev.type === 'nav' || ev.type === 'error') line.url = ev.url ?? null;
  if (ev.type === 'error') line.message = ev.message ?? null;
  if (sensitive) line.masked = true;
  return line;
}

// Events from before login carry userId null. They may only reach the disk once
// the same widget session is tied to a user who opted in to diagnostics, so
// until then they wait in memory (bounded), and are dropped if the session turns
// out to belong to someone who did not opt in, or never logs in at all.
const PENDING_MAX_EVENTS = 300;
const PENDING_MAX_SESSIONS = 5000;
const PENDING_TTL_MS = 30 * 60 * 1000;
const pending = new Map(); // sessionId -> { events: [], since }
const decided = new Map(); // sessionId -> true (opted-in user) | false

function writeLines(sessionId, events) {
  if (!events.length) return 0;
  fs.mkdirSync(replayDir(), { recursive: true });
  fs.appendFileSync(fileFor(sessionId), events.map((ev) => JSON.stringify(toReplayLine(ev))).join('\n') + '\n');
  return events.length;
}

function prunePending(now) {
  for (const [id, p] of pending) {
    if (now - p.since > PENDING_TTL_MS || pending.size > PENDING_MAX_SESSIONS) pending.delete(id);
  }
}

export function record(events, now = Date.now()) {
  prunePending(now);
  const out = new Map();
  const push = (ev) => {
    if (!out.has(ev.sessionId)) out.set(ev.sessionId, []);
    out.get(ev.sessionId).push(ev);
  };
  for (const ev of events) {
    if (!SAFE_ID.test(ev.sessionId)) continue;
    if (ev.userId) {
      const ok = allows(consentFor(ev.userId), 'diagnostics');
      // a session that ever shows a user without consent is never recorded
      const was = decided.get(ev.sessionId);
      decided.set(ev.sessionId, ok && was !== false);
      if (!decided.get(ev.sessionId)) {
        pending.delete(ev.sessionId);
        out.delete(ev.sessionId);
        continue;
      }
      const buffered = pending.get(ev.sessionId);
      if (buffered) {
        buffered.events.forEach(push);
        pending.delete(ev.sessionId);
      }
      push(ev);
    } else if (decided.get(ev.sessionId) === true) {
      push(ev);
    } else if (!decided.has(ev.sessionId)) {
      const p = pending.get(ev.sessionId) ?? { events: [], since: now };
      if (p.events.length < PENDING_MAX_EVENTS) p.events.push(ev);
      pending.set(ev.sessionId, p);
    }
  }
  let n = 0;
  for (const [sessionId, evs] of out) n += writeLines(sessionId, evs);
  return n;
}

export function load(sessionId) {
  if (!SAFE_ID.test(sessionId)) throw new HttpError(400, 'bad session id');
  let text;
  try {
    text = fs.readFileSync(fileFor(sessionId), 'utf8');
  } catch {
    throw new HttpError(404, `no replay for ${sessionId}`);
  }
  const events = text.split('\n').filter(Boolean).map((l) => JSON.parse(l));
  events.sort((a, b) => a.ts - b.ts);
  return { sessionId, events };
}

export function formatLine(ev) {
  const time = new Date(ev.ts).toISOString().slice(11, 23);
  const detail = ev.value ?? ev.key ?? (ev.type === 'error' ? `${ev.message} @ ${ev.url}` : ev.url) ?? '';
  return `${time}  ${ev.type.padEnd(7)}  ${ev.selector ?? '-'}  ${detail}`.trimEnd();
}

export function purge(days = 14, now = Date.now()) {
  const cutoff = now - days * 86400e3;
  let removed = 0;
  let names = [];
  try { names = fs.readdirSync(replayDir()); } catch { return 0; }
  for (const name of names.filter((n) => n.endsWith('.jsonl'))) {
    const file = path.join(replayDir(), name);
    const newest = fs.readFileSync(file, 'utf8').split('\n').filter(Boolean)
      .reduce((m, l) => Math.max(m, JSON.parse(l).ts ?? 0), 0);
    if (newest < cutoff) {
      fs.unlinkSync(file);
      removed += 1;
    }
  }
  return removed;
}
