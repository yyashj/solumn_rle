"""HTTP transport to a sink. Pure transport, no policy."""

from __future__ import annotations

import urllib.error
import urllib.request

from .config import Sink


class SinkError(RuntimeError):
    pass


def post(sink: Sink, name: str, data: bytes) -> int:
    req = urllib.request.Request(
        sink.url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/octet-stream", "X-Name": name},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        raise SinkError(f"{sink.url} returned HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise SinkError(f"{sink.url} unreachable: {exc}") from exc
