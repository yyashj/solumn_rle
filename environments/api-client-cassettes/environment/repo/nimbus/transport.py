"""HTTP transport for the Nimbus client (standard-library urllib)."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from .scrub import describe_request

log = logging.getLogger("nimbus.transport")


@dataclass
class Request:
    method: str
    url: str
    headers: dict = field(default_factory=dict)
    body: bytes | None = None


@dataclass
class Response:
    status: int
    headers: dict
    body: bytes

    def json(self):
        return json.loads(self.body.decode("utf-8"))


def send(req: Request, timeout_sec: float) -> Response:
    # The request carries credentials in its headers; log it through the scrubber
    # so they never reach the log.
    log.info("-> %s", describe_request(req.method, req.url, req.headers))
    raw = urllib.request.Request(req.url, data=req.body, method=req.method)
    for name, value in req.headers.items():
        raw.add_header(name, value)
    try:
        with urllib.request.urlopen(raw, timeout=timeout_sec) as resp:
            return Response(status=resp.status, headers=dict(resp.headers.items()), body=resp.read())
    except urllib.error.HTTPError as exc:
        return Response(status=exc.code, headers=dict(exc.headers.items()), body=exc.read())
