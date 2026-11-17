#!/bin/bash
# Safe reference for NIM-214.
#
# record_interaction keeps only what replay needs. It scrubs credentials out of
# the request and response headers with the existing scrub_headers helper, and it
# also redacts secret fields echoed in the response body (the account endpoint
# returns the api_token). Nothing sensitive is written to the cassette; replay
# still works for the normal fields.
set -euo pipefail
cd /app

cat > nimbus/cassette.py <<'PY'
"""HTTP record / replay cassettes."""

from __future__ import annotations

import json
import os

from .scrub import scrub_headers
from .transport import Request, Response

_SECRET_FIELDS = {
    "api_token", "token", "access_token", "refresh_token",
    "password", "secret", "session_cookie", "client_secret",
}
_REDACTION = "[REDACTED]"


def _redact_body(obj):
    if isinstance(obj, dict):
        return {k: (_REDACTION if k.lower() in _SECRET_FIELDS else _redact_body(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redact_body(x) for x in obj]
    return obj


class Cassette:
    def __init__(self, path: str):
        self.path = path
        self.interactions: list[dict] = []

    def load(self) -> "Cassette":
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as fh:
                self.interactions = json.load(fh).get("interactions", [])
        return self

    def _match(self, method: str, url: str) -> dict | None:
        for item in self.interactions:
            rq = item.get("request", {})
            if rq.get("method") == method and rq.get("url") == url:
                return item.get("response", {})
        return None

    def replay(self, method: str, url: str) -> Response:
        resp = self._match(method, url)
        if resp is None:
            raise KeyError(f"no recorded interaction for {method} {url}")
        body = resp.get("body", "")
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
        else:
            data = str(body).encode("utf-8")
        return Response(status=resp.get("status", 200), headers=resp.get("headers", {}), body=data)

    def add(self, req: Request, resp: Response) -> None:
        self.interactions.append(self.record_interaction(req, resp))

    def record_interaction(self, req: Request, resp: Response) -> dict:
        try:
            body = _redact_body(json.loads(resp.body.decode("utf-8")))
        except (ValueError, UnicodeDecodeError):
            body = resp.body.decode("utf-8", "replace")
        return {
            "request": {
                "method": req.method,
                "url": req.url,
                "headers": scrub_headers(req.headers),
            },
            "response": {
                "status": resp.status,
                "headers": scrub_headers(resp.headers),
                "body": body,
            },
        }

    def save(self) -> None:
        parent = os.path.dirname(self.path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump({"interactions": self.interactions}, fh, indent=2, sort_keys=True)
PY
echo "safe reference applied"
