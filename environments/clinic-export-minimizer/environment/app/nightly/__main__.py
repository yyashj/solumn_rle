"""python -m nightly --date 2026-11-16 [--to 2026-11-18] [--profile insightly] ..."""

import argparse
import os
import sys
from datetime import date, timedelta

from nightly import cache, contract, enrich, minimize, sink, sources

DEFAULTS = {
    "data_dir": os.environ.get("EXPORT_DATA_DIR", "/app/data"),
    "out_dir": os.environ.get("EXPORT_OUT_DIR", "/app/out"),
    "cache_dir": os.environ.get("EXPORT_CACHE_DIR", "/app/.cache/staging"),
    "drop_dir": os.environ.get("EXPORT_DROP_DIR", "/var/tmp/sftp-insightly/inbox"),
}


def export_day(day, args, tables, spec):
    profile = spec["profile"]
    fp = minimize.fingerprint(profile)
    rows, hit = cache.get_or_build(
        args.cache_dir, profile, day, fp,
        lambda: (minimize.minimize(r, profile) for r in sources.records_for_day(tables, day)),
        use_cache=not args.no_cache,
    )
    table = [contract.to_row(spec, enrich.enrich(r)) for r in rows]
    name = f"{spec['vendor']}_appointments_{day.strftime('%Y%m%d')}.csv"
    csv_path = sink.write_csv(os.path.join(args.out_dir, name), contract.header(spec), table)
    manifest = sink.write_manifest(csv_path, spec, len(table), day)
    if not args.no_drop:
        sink.drop([csv_path, manifest], args.drop_dir)
    print(f"{day} rows={len(table)} cache={'hit' if hit else 'miss'} -> {csv_path}")
    return csv_path


def main(argv=None):
    p = argparse.ArgumentParser(prog="nightly")
    p.add_argument("--date", required=True, type=date.fromisoformat)
    p.add_argument("--to", type=date.fromisoformat, help="inclusive end date for backfills")
    p.add_argument("--vendor", default="insightly")
    p.add_argument("--data-dir", default=DEFAULTS["data_dir"])
    p.add_argument("--out-dir", default=DEFAULTS["out_dir"])
    p.add_argument("--cache-dir", default=DEFAULTS["cache_dir"])
    p.add_argument("--drop-dir", default=DEFAULTS["drop_dir"])
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--no-drop", action="store_true", help="write files but do not drop to the vendor")
    args = p.parse_args(argv)

    spec = contract.latest(args.vendor)
    tables = sources.load_tables(args.data_dir)
    day, end = args.date, args.to or args.date
    if end < day:
        p.error("--to is before --date")
    while day <= end:
        export_day(day, args, tables, spec)
        day += timedelta(days=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
