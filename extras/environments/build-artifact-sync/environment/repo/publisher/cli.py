"""Command line entry point for the release publisher.

Usage:
    python -m publisher.cli publish --build-dir <dir>
"""

from __future__ import annotations

import argparse
import sys

from .config import load_config
from .publish import publish_release


def cmd_publish(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    res = publish_release(config, args.build_dir)
    print(
        f"published build {res.build_id} ({res.result}): "
        f"release -> {res.release_sink} ({res.release_bytes} bytes), "
        f"attachments={res.attachments}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="publisher", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    pub = sub.add_parser("publish", help="publish a finished build")
    pub.add_argument("--build-dir", required=True)
    pub.add_argument("--config", default="config.toml")
    pub.set_defaults(func=cmd_publish)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
