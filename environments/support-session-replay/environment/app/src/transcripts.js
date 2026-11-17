// Chat sessions and transcripts. A chat session is opened when the user clicks
// "Talk to us"; it is linked to the widget session it was opened from.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { paths } from './config.js';
import { HttpError } from './http.js';
import { scrubText } from './sanitize.js';

function readSessions() {
  try {
    return JSON.parse(fs.readFileSync(paths.sessions(), 'utf8'));
  } catch {
    return {};
  }
}

function writeSessions(all) {
  fs.mkdirSync(path.dirname(paths.sessions()), { recursive: true });
  fs.writeFileSync(paths.sessions(), JSON.stringify(all, null, 2));
}

export function createSession({ widgetSessionId, visitorId, userId = null, topic = 'general' } = {}) {
  if (!widgetSessionId || !visitorId) throw new HttpError(400, 'widgetSessionId and visitorId required');
  const id = 'cs_' + crypto.randomBytes(6).toString('hex');
  const all = readSessions();
  all[id] = { id, widgetSessionId, visitorId, userId, topic, openedAt: new Date().toISOString(), status: 'open' };
  writeSessions(all);
  return all[id];
}

export function getSession(id) {
  const s = readSessions()[id];
  if (!s) throw new HttpError(404, `no chat session ${id}`);
  return s;
}

export function findByWidgetSession(widgetSessionId) {
  return Object.values(readSessions()).filter((s) => s.widgetSessionId === widgetSessionId);
}

export function appendMessage(id, { from, text }) {
  const session = getSession(id);
  if (!['user', 'agent', 'bot'].includes(from)) throw new HttpError(400, 'from must be user|agent|bot');
  if (typeof text !== 'string' || !text.trim()) throw new HttpError(400, 'text required');
  const line = { ts: new Date().toISOString(), from, text: scrubText(text) };
  fs.mkdirSync(paths.transcripts(), { recursive: true });
  fs.appendFileSync(path.join(paths.transcripts(), `${session.id}.jsonl`), JSON.stringify(line) + '\n');
  return line;
}

export function transcript(id) {
  getSession(id);
  const file = path.join(paths.transcripts(), `${id}.jsonl`);
  if (!fs.existsSync(file)) return [];
  return fs.readFileSync(file, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
}
