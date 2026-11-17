"""Command line entry point: python -m relay <command> ..."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from relay import __version__, config as config_mod
from relay.dispatch import Dispatcher
from relay.redact import setup_logging
from relay.store import Store

REQUIRED_EVENT_KEYS = ("id", "type", "created", "data")


def _load_event(path: Path) -> dict:
    event = json.loads(path.read_text())
    missing = [k for k in REQUIRED_EVENT_KEYS if k not in event]
    if missing:
        raise ValueError(f"{path}: missing keys {missing}")
    return event


def cmd_ingest(cfg, store, args) -> int:
    dispatcher = Dispatcher(cfg, store)
    for path in args.files:
        event = _load_event(Path(path))
        if not store.add_event(event):
            print(f"skip {event['id']} (duplicate)")
            continue
        targets = dispatcher.fan_out(event)
        print(f"queued {event['id']} -> {', '.join(targets) or '(no destinations)'}")
    return 0


def cmd_deliver(cfg, store, args) -> int:
    now = args.now if args.now is not None else time.time()
    summary = Dispatcher(cfg, store).run_due(now)
    print(" ".join(f"{k}={v}" for k, v in summary.items()))
    return 0


def cmd_status(cfg, store, args) -> int:
    counts = store.counts()
    print(f"{cfg.name} v{__version__}  db={cfg.db_path}")
    for status, n in counts["by_status"].items():
        print(f"  {status:<10} {n}")
    for dest, n in sorted(counts["by_destination"].items()):
        print(f"  dest:{dest:<10} {n}")
    return 0


def cmd_replay(cfg, store, args) -> int:
    resp = Dispatcher(cfg, store).replay(args.delivery_id)
    print(f"replayed {args.delivery_id}: HTTP {resp.status}")
    return 0 if resp.status < 300 else 1


def cmd_config_dump(cfg, store, args) -> int:
    json.dump(cfg.as_dict(), sys.stdout, indent=2)
    print()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="relay", description="payments webhook relay")
    p.add_argument("--config", help="path to relay.toml (default: $RELAY_CONFIG or config/relay.toml)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("ingest", help="store provider events and queue deliveries")
    s.add_argument("files", nargs="+")
    s.set_defaults(func=cmd_ingest)

    s = sub.add_parser("deliver", help="attempt all due deliveries once")
    s.add_argument("--now", type=float, default=None, help="pretend current unix time (testing)")
    s.set_defaults(func=cmd_deliver)

    s = sub.add_parser("status", help="delivery counts")
    s.set_defaults(func=cmd_status)

    s = sub.add_parser("replay", help="resend the stored request of one delivery")
    s.add_argument("delivery_id", type=int)
    s.set_defaults(func=cmd_replay)

    s = sub.add_parser("config-dump", help="print effective config (dev only)")
    s.set_defaults(func=cmd_config_dump)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = config_mod.load(args.config)
    setup_logging(cfg)
    store = Store(cfg.db_path)
    try:
        return args.func(cfg, store, args)
    finally:
        store.close()
