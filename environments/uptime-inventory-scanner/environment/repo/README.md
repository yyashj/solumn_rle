# netmon

Internal availability monitor. It runs the host fleet through service discovery,
polls each discovered service for availability, reads certificate expiry, and
writes a JSON report.

## Run

```bash
python -m netmon.cli scan --out report.json
```

## Layout

- `discovery.json` — the service-discovery snapshot (what is reachable).
- `assets.json` — the CMDB export (who owns what).
- `netmon/discovery.py` — loads the discovery snapshot.
- `netmon/assets.py` — loads the CMDB and ownership helpers.
- `netmon/checks.py` — availability + cert-expiry checks.
- `netmon/report.py` — assembles the report.
- `netmon/cli.py` — the `scan` command.
