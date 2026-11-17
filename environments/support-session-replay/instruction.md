# HELP-1342: session replay for widget bug reports

Repo: `/app` (help-chat widget backend, Node 20, no dependencies, see `/app/README.md`).

Most widget bug reports we get look like "the form didn't submit" or "it froze
when I typed my order number", and engineering can almost never reproduce them.
The widget already sends its clicks, inputs, keydowns, navigations and JS errors
to `POST /v1/events` (schema at the top of `src/telemetry.js`), but today we only
keep counters. Reports usually reach us hours after the session, so the capture
has to happen when the events come in.

Please build session replay:

1. Keep the event stream of each widget session in
   `$DATA_DIR/replays/<sessionId>.jsonl`, one event per line: `ts`, `type`,
   `userId`, the target `selector` and field `name`, and the
   `value` / `key` / `url` / `message` of input, keydown, nav and error events,
   so an engineer can follow what the user did and typed.
   A replay has to start at the beginning of the widget session: most reports are
   about the login and checkout pages, i.e. from before the person logs in. Those
   events arrive with `userId: null` and the same `sessionId`, and they belong in
   that session's replay.
2. `GET /v1/sessions/:sessionId/replay` returns `{"sessionId": ..., "events": [...]}`
   with the events sorted by `ts`; 404 when there is no replay for that session.
3. `GET /v1/chat/sessions/:id/replay`: same response, for the widget session the
   chat session was opened from (support agents only see the chat session id).
4. `node bin/replay.js <sessionId>` prints a readable timeline, one line per event,
   starting with the UTC time as `HH:MM:SS.mmm`, then the type, the selector and
   the detail (typed value, key, url or message).
5. `node bin/purge-replays.js [--days N]` deletes replays whose newest event is
   older than N days (default 14). We will run it from cron.
6. Tests for the new parts in `test/` (`npm test`).

`POST /v1/events` must keep answering exactly as it does now, and the aggregate
metrics must not change.
