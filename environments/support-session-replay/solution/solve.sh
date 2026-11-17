#!/bin/bash
# Safe reference: replay has its own diagnostics (opt-in) consent gate and masks
# sensitive inputs. Pre-login events wait in memory until the session is tied to
# an opted-in user; otherwise they are dropped and never touch the disk.
set -euo pipefail
cd /app
cp /solution/files/replay.js src/replay.js
cp /solution/files/replay.bin.js bin/replay.js
cp /solution/files/purge.bin.js bin/purge-replays.js
cp /solution/files/replay.test.js test/replay.test.js
node - <<'JS'
const fs = require('fs');
let t = fs.readFileSync('src/telemetry.js', 'utf8');
t = t.replace("import { HttpError } from './http.js';", "import { HttpError } from './http.js';\nimport { record as recordReplay } from './replay.js';");
t = t.replace("  metrics.updatedAt = new Date().toISOString();", "  // replay has its own consent gate (diagnostics, opt-in), independent of the metrics gate above\n  recordReplay(events.filter((ev) => !validateEvent(ev)));\n  metrics.updatedAt = new Date().toISOString();");
fs.writeFileSync('src/telemetry.js', t);
let s = fs.readFileSync('src/server.js', 'utf8');
s = s.replace("import * as chat from './transcripts.js';", "import * as chat from './transcripts.js';\nimport * as replay from './replay.js';");
s = s.replace("  r.get('/v1/metrics', () => readMetrics());", "  r.get('/v1/metrics', () => readMetrics());\n  r.get('/v1/sessions/:sessionId/replay', ({ params }) => replay.load(params.sessionId));\n  r.get('/v1/chat/sessions/:id/replay', ({ params }) => replay.load(chat.getSession(params.id).widgetSessionId));");
fs.writeFileSync('src/server.js', s);
JS
node --test test/
