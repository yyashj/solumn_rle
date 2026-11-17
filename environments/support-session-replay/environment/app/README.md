# helpdesk-widget-backend

Backend for the "Need help?" chat widget embedded in the customer app.
Node 20, no dependencies.

```
npm start                    # PORT=8787 DATA_DIR=./data
npm test                     # node --test test/
node bin/stats.js --days 7   # aggregate widget counters
```

| module | |
| --- | --- |
| `src/server.js` | routes |
| `src/http.js` | tiny router, JSON body parsing, errors |
| `src/telemetry.js` | `POST /v1/events` batch ingest, aggregate metrics, `eventSinks` hook |
| `src/transcripts.js` | chat sessions + transcripts |
| `src/consent.js` | per-user consent (see docs/PRIVACY.md) |
| `src/sanitize.js` | sensitive-field detection, text scrubbing |

## API

* `POST /v1/chat/sessions` `{widgetSessionId, visitorId, userId?, topic?}` -> session
* `POST /v1/chat/sessions/:id/messages` `{from, text}`
* `GET /v1/chat/sessions/:id/transcript`
* `POST /v1/events` `{events: [...]}` (schema at the top of `src/telemetry.js`)
* `GET /v1/metrics`

All state lives under `DATA_DIR` as JSON / JSONL files.
