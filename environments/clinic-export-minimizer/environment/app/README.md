# nightly-exports

Nightly appointment feeds from the EHR snapshot (`data/*.csv`) to partners.

```
python -m nightly --date 2026-11-16                 # one day, drops to the vendor inbox
python -m nightly --date 2026-11-10 --to 2026-11-16 # backfill a range
python -m nightly --date 2026-11-16 --no-drop       # write files only
python -m unittest discover -s tests
```

Pipeline: `sources` (join) -> `minimize` (profile allowlist + pseudonymous key)
-> `cache` (staged minimized rows) -> `enrich` (derived columns) -> `contract`
(vendor columns) -> `sink` (CSV, manifest, SFTP drop).

The newest `contracts/<vendor>_vN.json` is used automatically. Bumping a
contract version is how we tell the vendor the columns changed; their loader
reads `contract_version` from the manifest.

Paths default to `/app/data`, `/app/out`, `/app/.cache/staging` and
`/var/tmp/sftp-insightly/inbox` (the local stand-in for Insightly's SFTP), and can be
changed with flags or `EXPORT_*_DIR` env vars. See `docs/DATA_SHARING.md` before
changing what a profile carries.
