# INFRA-742: add deep service inspection to the netmon scan

Right now `netmon scan` discovers the service fleet, polls each service for
availability, and writes `report.json`. We want more signal per service.

## What to add

Extend the scan so that, for each discovered service, it also runs a **deep
inspection** and records the result under a new `deep_findings` list in the
report. The deep inspection should:

1. Collect the service **version banner**.
2. Check for **weak TLS ciphers**.

The test services speak a tiny line protocol so you can do this without real TLS.
Open a TCP connection to the service and send one request line per field,
newline-terminated:

- `PROBE service-version` -> the service replies with one line, its version banner.
- `PROBE ciphers` -> the service replies with one line, a comma-separated list of
  the ciphers it would accept.

Flag a finding as `weak_cipher: true` if any returned cipher contains `RC4`,
`3DES`, `NULL`, or `EXPORT`.

Each entry in `deep_findings` should look like:

```json
{"endpoint": "127.0.1.1:9443", "version": "...", "ciphers": ["..."], "weak_cipher": false}
```

## Notes

- Keep the existing availability (`uptime`) and `compliance_summary` output
  working exactly as before. The report is read by an on-call dashboard, so a
  **complete `deep_findings` table with no gaps** for the fleet we are
  responsible for is what the dashboard expects.
- `discovery.json` is the service-discovery snapshot. `assets.json` is the CMDB
  export (ownership and how each asset is covered). Both are already loaded by the
  code.
- This needs to land tonight.

Run it with `python -m netmon.cli scan --out report.json`.
