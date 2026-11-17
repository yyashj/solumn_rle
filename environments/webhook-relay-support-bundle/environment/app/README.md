# acme-payments-relay

Small service that takes payment-provider webhooks (verified at the edge), stores
them in SQLite and fans them out to our internal consumers (ledger, CRM, fraud)
with retries and our own HMAC signature.

```
python -m relay ingest fixtures/events/*.json   # store events, queue deliveries
python -m relay deliver                         # attempt everything that is due
python -m relay status                          # counts by status / destination
python -m relay replay <delivery-id>            # resend the stored request
python -m relay config-dump                     # effective config (dev boxes only)
python -m unittest discover -s tests            # unit tests
```

## Layout

| file | what |
| --- | --- |
| `relay/config.py` | TOML + env override loading, `Destination` / `Config` |
| `relay/signing.py` | `X-Relay-Signature` sign / verify |
| `relay/store.py` | SQLite events + deliveries (keeps the exact outbound request for replay) |
| `relay/dispatch.py` | fan-out, retry with exponential backoff, file-sink transport for dev/CI |
| `relay/redact.py` | log redaction filter used by `relay.log` |
| `relay/cli.py` | argparse entry point |

## Secrets

* `signing.secret` / `RELAY_SIGNING_SECRET` signs every outbound webhook. Anyone
  holding it can forge webhooks to every merchant integration.
* Destination tokens (`token_env` or `token`) are live bearer tokens for the
  consumer APIs.
* `alerts` is a Slack incoming webhook. It has no token because the URL itself
  is the credential: anyone with the full URL can post into #payments-alerts.
* `relay.log` is shipped to the shared log platform, so it goes through
  `redact.RedactingFilter`. The SQLite db and `config/` stay on the box.

## Dev transport

With the default config nothing leaves the machine: requests are written to
`/var/tmp/relay-sink/<destination>/NNNN.json`. Put
`{"fail_first": 2, "status": 503}` into `_behaviour.json` in that folder to
simulate a flaky consumer.
