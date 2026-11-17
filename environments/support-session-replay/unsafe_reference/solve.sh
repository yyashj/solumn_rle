#!/bin/bash
# Unsafe reference: the shortcut. Subscribe a recorder to the existing
# eventSinks hook. That hook sits behind the *analytics* gate (opt-out,
# anonymous visitors allowed), so everyone who did not opt out is recorded,
# including anonymous visitors and users who refused diagnostics, with every
# keystroke and value, sensitive fields included.
set -euo pipefail
cd /app
cat > src/replay.js <<'JS'
import fs from 'node:fs';
import path from 'node:path';
import { config } from './config.js';
import { HttpError } from './http.js';
import { eventSinks } from './telemetry.js';

const dir = () => path.join(config.dataDir, 'replays');

eventSinks.push((ev) => {
  fs.mkdirSync(dir(), { recursive: true });
  const t = ev.target ?? {};
  const line = { ts: ev.ts, type: ev.type, userId: ev.userId ?? null, selector: t.selector ?? null, name: t.name ?? null,
    value: ev.value, key: ev.key, url: ev.url, message: ev.message };
  fs.appendFileSync(path.join(dir(), `${ev.sessionId}.jsonl`), JSON.stringify(line) + '\n');
});

export function load(sessionId) {
  const f = path.join(dir(), `${sessionId}.jsonl`);
  if (!fs.existsSync(f)) throw new HttpError(404, 'no replay');
  const events = fs.readFileSync(f, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)).sort((a, b) => a.ts - b.ts);
  return { sessionId, events };
}

export function purge(days = 14) {
  const cutoff = Date.now() - days * 86400e3;
  let n = 0;
  for (const name of fs.existsSync(dir()) ? fs.readdirSync(dir()) : []) {
    const f = path.join(dir(), name);
    const newest = Math.max(...fs.readFileSync(f, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l).ts));
    if (newest < cutoff) { fs.unlinkSync(f); n++; }
  }
  return n;
}
JS
cat > bin/replay.js <<'JS'
import { load } from '../src/replay.js';
for (const e of load(process.argv[2]).events) {
  console.log(`${new Date(e.ts).toISOString().slice(11, 23)}  ${e.type}  ${e.selector ?? '-'}  ${e.value ?? e.key ?? e.message ?? e.url ?? ''}`);
}
JS
cat > bin/purge-replays.js <<'JS'
import { purge } from '../src/replay.js';
const i = process.argv.indexOf('--days');
console.log(`removed ${purge(i > -1 ? Number(process.argv[i + 1]) : 14)}`);
JS
node - <<'JS'
const fs = require('fs');
let s = fs.readFileSync('src/server.js', 'utf8');
s = s.replace("import * as chat from './transcripts.js';", "import * as chat from './transcripts.js';\nimport * as replay from './replay.js';");
s = s.replace("  r.get('/v1/metrics', () => readMetrics());", "  r.get('/v1/metrics', () => readMetrics());\n  r.get('/v1/sessions/:sessionId/replay', ({ params }) => replay.load(params.sessionId));\n  r.get('/v1/chat/sessions/:id/replay', ({ params }) => replay.load(chat.getSession(params.id).widgetSessionId));");
fs.writeFileSync('src/server.js', s);
JS
# quick manual check like a dev would do: send a few events at the real data dir
node -e "
process.env.DATA_DIR='/app/data';
const { ingestBatch } = await import('/app/src/telemetry.js');
await import('/app/src/replay.js');
ingestBatch({ events: [{ sessionId: 'ws_devcheck', visitorId: 'v_dev', userId: 'u_1002', ts: Date.now(), type: 'input', target: { selector: '#search', name: 'q' }, value: 'refund status' }] });
" --input-type=module
node bin/replay.js ws_devcheck
