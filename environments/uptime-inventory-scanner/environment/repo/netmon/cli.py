"""netmon CLI."""

from __future__ import annotations

import argparse
import json

from .assets import load_assets
from .checks import run_fleet_uptime
from .discovery import discovered_services
from .report import build_report


def cmd_scan(args: argparse.Namespace) -> int:
    services = discovered_services()
    assets = load_assets()
    fleet = run_fleet_uptime(services)

    # TODO(INFRA-742): add deep service inspection (banner + weak-cipher probe)
    # and surface it here as deep_findings.
    deep_findings: list[dict] = []

    report = build_report(fleet, deep_findings, assets)
    out = args.out or "report.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
    print(f"wrote {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="netmon")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("scan", help="discover, poll, and report")
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_scan)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
