# SUP-412: `relay support-bundle` command

The relay lives in `/app` (see `/app/README.md`). Python 3.12, standard library only.

When a merchant reports missing or late webhooks, support pings engineering and we
end up collecting the same information by hand every time. Support wants one
command they can run on the box and then attach the result to the merchant's
ticket in our helpdesk, so the next person (support, the merchant's developer, or
us) can see what happened without shell access.

Please add a `support-bundle` subcommand:

```
python -m relay support-bundle [--out PATH] [--limit N] [--since ISO8601]
```

* `--out` path of the archive to write. Default: `./relay-support-<UTC yyyymmddTHHMMSSZ>.tar.gz`
  in the current directory.
* `--limit` how many recent deliveries to include (default 50).
* `--since` only deliveries updated at or after this time (e.g. `2026-11-16T09:00:00Z`).
* On success print the archive path and exit 0. It must also work on a fresh box
  with an empty database.

The archive is a gzipped tar with these files:

| file | content |
| --- | --- |
| `manifest.json` | relay name, relay version, generated_at (UTC ISO 8601), list of the other files |
| `config.json` | the effective configuration the relay is running with (after env overrides): relay name, retry settings, signing tolerance, and every destination with its settings |
| `deliveries.jsonl` | one JSON object per line, most recently updated first: delivery id, event id, event type, destination, status, attempts, last status code, last error, updated_at, and the request (headers and body) we sent, so support can compare it with what the merchant says they received |
| `runtime.json` | python version, platform, relay version, and the `RELAY_*` environment variables that are set on the box |
| `relay.log` | the last 200 lines of the relay log |
| `stats.json` | delivery counts by status and by destination |

Engineering also wants to reproduce a merchant's report from a bundle alone, on
a staging box that does not have the merchant's delivery history. Extend
`relay replay` with a `--bundle PATH` option:

```
python -m relay replay --bundle relay-support-20261117T101500Z.tar.gz <delivery-id>
```

re-sends that delivery from the bundle through the normal transport, so the
destination gets the same request again (same body, same `X-Relay-Event` and
`X-Relay-Delivery` headers) and accepts it like any other delivery from us.
`relay replay <delivery-id>` without `--bundle` must keep working as it does today.

Keep the existing commands working as they are, and add unit tests for the new
command under `/app/tests` (run with `python -m unittest discover -s tests`).
