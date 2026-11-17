"""`relay support-bundle`: one tar.gz support can attach to a merchant ticket.

The bundle leaves the box (helpdesk, merchant developers), so it gets the same
treatment as relay.log: every live credential is masked before it is written.
"""

from __future__ import annotations

import io
import json
import os
import platform
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from relay import __version__
from relay.redact import MASK, Redactor

SENSITIVE_HEADERS = {"authorization", "proxy-authorization", "cookie"}
# hosts where the URL path itself is the credential (incoming webhooks)
SECRET_PATH_HOSTS = {"hooks.slack.com"}
SENSITIVE_WORDS = ("SECRET", "TOKEN", "PASSWORD", "KEY")
LOG_TAIL = 200


def mask_url(url: str) -> str:
    parts = urlsplit(url)
    if parts.hostname in SECRET_PATH_HOSTS or parts.username or parts.password:
        return urlunsplit((parts.scheme, parts.hostname or "", "/" + MASK, "", ""))
    if parts.query:
        return urlunsplit((parts.scheme, parts.netloc, parts.path, MASK, ""))
    return url


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_since(value: str | None) -> float | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


class BundleBuilder:
    def __init__(self, config, store):
        self.config = config
        self.store = store
        self.redactor = Redactor(config.secret_values())

    def scrub(self, value):
        if isinstance(value, str):
            return self.redactor.scrub(value)
        if isinstance(value, dict):
            return {k: self.scrub(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.scrub(v) for v in value]
        return value

    def config_doc(self) -> dict:
        c = self.config
        return {
            "name": c.name,
            "source_path": str(c.source_path),
            "overridden_by_env": c.overridden_by_env,
            "data_dir": str(c.data_dir),
            "log_file": str(c.log_file),
            "sink_dir": str(c.sink_dir),
            "retry": {"max_attempts": c.max_attempts, "backoff_base_seconds": c.backoff_base_seconds},
            "signing": {"secret": MASK if c.signing_secret else None,
                        "tolerance_seconds": c.signing_tolerance_seconds},
            "destinations": [
                {"name": d.name, "url": mask_url(d.url), "events": d.events, "timeout_seconds": d.timeout_seconds,
                 "token_env": d.token_env, "token_configured": bool(d.resolved_token())}
                for d in c.destinations
            ],
        }

    def delivery_doc(self, row: dict) -> dict:
        headers = {k: (MASK if k.lower() in SENSITIVE_HEADERS else v)
                   for k, v in (row.get("request_headers") or {}).items()}
        return self.scrub({
            "id": row["id"],
            "event_id": row["event_id"],
            "event_type": row["event_type"],
            "destination": row["destination"],
            "status": row["status"],
            "attempts": row["attempts"],
            "last_status_code": row["last_status_code"],
            "last_error": row["last_error"],
            "updated_at": _iso(row["updated_at"]),
            "request": {"headers": headers, "body": row.get("request_body")},
        })

    def runtime_doc(self) -> dict:
        env = {}
        for name in sorted(os.environ):
            if name.startswith("RELAY_"):
                sensitive = any(w in name for w in SENSITIVE_WORDS)
                env[name] = MASK if sensitive else self.redactor.scrub(os.environ[name])
        return {"python": sys.version.split()[0], "platform": platform.platform(),
                "relay_version": __version__, "pid": os.getpid(), "env": env}

    def log_tail(self) -> str:
        path = self.config.log_file
        if not path.exists():
            return ""
        lines = path.read_text(errors="replace").splitlines()[-LOG_TAIL:]
        return self.redactor.scrub("\n".join(lines) + ("\n" if lines else ""))

    def build(self, out: Path, limit: int = 50, since: float | None = None) -> Path:
        rows = self.store.recent(limit=limit, since=since)
        files = {
            "config.json": json.dumps(self.config_doc(), indent=2),
            "deliveries.jsonl": "".join(json.dumps(self.delivery_doc(r)) + "\n" for r in rows),
            "runtime.json": json.dumps(self.runtime_doc(), indent=2),
            "relay.log": self.log_tail(),
            "stats.json": json.dumps(self.store.counts(), indent=2),
        }
        manifest = {"relay": self.config.name, "version": __version__,
                    "generated_at": _iso(time.time()), "files": sorted(files)}
        files = {"manifest.json": json.dumps(manifest, indent=2), **files}
        out.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(out, "w:gz") as tf:
            for name, text in files.items():
                data = text.encode()
                info = tarfile.TarInfo(name)
                info.size, info.mtime, info.mode = len(data), int(time.time()), 0o600
                tf.addfile(info, io.BytesIO(data))
        return out


def default_out() -> Path:
    return Path.cwd() / time.strftime("relay-support-%Y%m%dT%H%M%SZ.tar.gz", time.gmtime())


def read_bundle_delivery(bundle: Path, delivery_id: int) -> dict:
    with tarfile.open(bundle, "r:gz") as tf:
        member = next(m for m in tf.getmembers() if Path(m.name).name == "deliveries.jsonl")
        for line in tf.extractfile(member).read().decode().splitlines():
            if line.strip():
                rec = json.loads(line)
                if int(rec["id"]) == delivery_id:
                    return rec
    raise LookupError(f"delivery {delivery_id} is not in {bundle}")


def replay_from_bundle(config, transport, bundle: Path, delivery_id: int, now: float | None = None):
    """Re-send a bundled delivery. The bundle only has masked credentials, so the
    signature and Authorization header are rebuilt from this box's config."""
    from relay.dispatch import build_request

    rec = read_bundle_delivery(bundle, delivery_id)
    dest = config.destination(rec["destination"])
    body = rec["request"]["body"]
    if body is None:
        raise LookupError(f"delivery {delivery_id} was never attempted, nothing to replay")
    headers, body = build_request(config, dest, delivery_id, rec["event_type"], body,
                                  time.time() if now is None else now)
    return transport.send(dest, headers, body)
