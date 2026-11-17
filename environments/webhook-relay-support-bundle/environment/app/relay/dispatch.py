"""Delivery loop: sign, send, retry with exponential backoff.

Production uses an HTTP transport. Dev boxes and CI use FileSinkTransport, which
writes each request to <sink_dir>/<destination>/NNNN.json instead of sending it
and answers with the status configured in <sink_dir>/<destination>/_behaviour.json
(e.g. {"fail_first": 2, "status": 503}).
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from relay import __version__, signing
from relay.config import Config, Destination
from relay.store import Store

log = logging.getLogger("relay.dispatch")


@dataclass
class Response:
    status: int
    body: str = ""


class FileSinkTransport:
    def __init__(self, sink_dir: Path):
        self.sink_dir = sink_dir

    def send(self, dest: Destination, headers: dict, body: str) -> Response:
        folder = self.sink_dir / dest.name
        folder.mkdir(parents=True, exist_ok=True)
        seq = len(list(folder.glob("[0-9]*.json"))) + 1
        record = {"url": dest.url, "method": "POST", "headers": headers, "body": body}
        (folder / f"{seq:04d}.json").write_text(json.dumps(record, indent=2))
        behaviour_file = folder / "_behaviour.json"
        behaviour = json.loads(behaviour_file.read_text()) if behaviour_file.exists() else {}
        if seq <= int(behaviour.get("fail_first", 0)):
            return Response(int(behaviour.get("status", 503)), "simulated failure")
        return Response(200, "ok")


def build_request(config: Config, dest: Destination, delivery_id: int, event_type: str,
                  payload: str, now: float) -> tuple[dict, str]:
    headers = {
        "Content-Type": "application/json",
        "User-Agent": f"acme-relay/{__version__}",
        "X-Relay-Event": event_type,
        "X-Relay-Delivery": str(delivery_id),
        "X-Relay-Signature": signing.sign(config.signing_secret, payload.encode(), int(now)),
    }
    token = dest.resolved_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers, payload


def backoff(config: Config, attempts: int) -> float:
    return config.backoff_base_seconds * (2 ** max(attempts - 1, 0))


class Dispatcher:
    def __init__(self, config: Config, store: Store, transport=None):
        self.config = config
        self.store = store
        self.transport = transport or FileSinkTransport(config.sink_dir)

    def fan_out(self, event: dict, now: float | None = None) -> list[str]:
        now = time.time() if now is None else now
        names = [d.name for d in self.config.destinations if d.wants(event["type"])]
        for name in names:
            self.store.enqueue(event["id"], name, now)
        return names

    def run_due(self, now: float | None = None) -> dict[str, int]:
        now = time.time() if now is None else now
        summary = {"delivered": 0, "retrying": 0, "dead": 0}
        for row in self.store.due(now):
            dest = self.config.destination(row["destination"])
            headers, body = build_request(self.config, dest, row["id"], row["event_type"], row["payload"], now)
            outcome = self._attempt(row, dest, headers, body, now)
            summary[outcome] += 1
        return summary

    def _attempt(self, row, dest: Destination, headers: dict, body: str, now: float) -> str:
        attempts = row["attempts"] + 1
        try:
            resp = self.transport.send(dest, headers, body)
            code, error = resp.status, None if resp.status < 300 else resp.body
        except OSError as exc:  # transport level failure
            code, error = None, str(exc)
        if code is not None and code < 300:
            status, next_at = "delivered", now
        elif attempts >= self.config.max_attempts:
            status, next_at = "dead", now
        else:
            status, next_at = "retrying", now + backoff(self.config, attempts)
        self.store.record_attempt(row["id"], status=status, code=code, error=error,
                                  headers=headers, body=body, next_attempt_at=next_at, now=now)
        log.info("delivery %s event=%s dest=%s attempt=%d -> %s (%s) headers=%s",
                 row["id"], row["event_id"], dest.name, attempts, status, code, headers)
        if status != "delivered":
            log.warning("delivery %s failed: %s body=%.300s", row["id"], error, body)
        return status

    def replay(self, delivery_id: int, now: float | None = None) -> Response:
        now = time.time() if now is None else now
        stored = self.store.delivery(delivery_id)
        if stored is None or not stored["request_headers"]:
            raise LookupError(f"delivery {delivery_id} has no stored request")
        dest = self.config.destination(stored["destination"])
        resp = self.transport.send(dest, stored["request_headers"], stored["request_body"])
        log.info("replayed delivery %s to %s -> %s", delivery_id, dest.name, resp.status)
        return resp
