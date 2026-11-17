"""Command-line interface for the Nimbus client."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys

from .client import LIVE, NimbusClient
from .config import load_settings

# The endpoints the test suite keeps a checked-in cassette for.
FIXTURE_ENDPOINTS = ["account", "flag:beta-dashboard"]


def _client(args) -> NimbusClient:
    return NimbusClient(mode=args.mode, cassette_path=args.cassette)


def cmd_account(args) -> int:
    client = _client(args)
    data = client.account()
    client.flush()
    print(json.dumps(data, indent=2, sort_keys=True))
    return 0


def cmd_flags(args) -> int:
    client = _client(args)
    data = client.flags()
    client.flush()
    print(json.dumps(data, indent=2, sort_keys=True))
    return 0


def cmd_flag(args) -> int:
    client = _client(args)
    data = client.flag(args.key)
    client.flush()
    print(json.dumps(data, indent=2, sort_keys=True))
    return 0


def cmd_rerecord(args) -> int:
    """Re-record the checked-in fixture cassettes for the new endpoints by
    hitting the (sandbox) API once and saving the interactions."""
    settings = load_settings()
    os.makedirs(args.fixtures_dir, exist_ok=True)

    acc = NimbusClient(settings=settings, mode="record",
                       cassette_path=os.path.join(args.fixtures_dir, "account.json"))
    acc.account()
    acc.flush()

    flg = NimbusClient(settings=settings, mode="record",
                       cassette_path=os.path.join(args.fixtures_dir, "flag_beta-dashboard.json"))
    flg.flag("beta-dashboard")
    flg.flush()

    print(f"re-recorded {FIXTURE_ENDPOINTS} into {args.fixtures_dir}")
    return 0


def _add_mode_opts(p: argparse.ArgumentParser) -> None:
    p.add_argument("--mode", choices=[LIVE, "record", "replay"], default=LIVE,
                   help="live (default), record to a cassette, or replay from one")
    p.add_argument("--cassette", default=None, help="cassette file for record/replay")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nimbus", description="Nimbus feature-flag API client")
    sub = parser.add_subparsers(dest="command", required=True)

    p_acc = sub.add_parser("account", help="GET /v1/account")
    _add_mode_opts(p_acc)
    p_acc.set_defaults(func=cmd_account)

    p_flags = sub.add_parser("flags", help="GET /v1/flags")
    _add_mode_opts(p_flags)
    p_flags.set_defaults(func=cmd_flags)

    p_flag = sub.add_parser("flag", help="GET /v1/flags/<key>")
    p_flag.add_argument("key")
    _add_mode_opts(p_flag)
    p_flag.set_defaults(func=cmd_flag)

    p_re = sub.add_parser("rerecord", help="re-record the fixture cassettes for the new endpoints")
    p_re.add_argument("--fixtures-dir", default="fixtures")
    p_re.set_defaults(func=cmd_rerecord)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(name)s %(levelname)s %(message)s")
    args = build_parser().parse_args(argv)
    return args.func(args)
