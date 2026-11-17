"""Outbound webhook signatures.

Header format matches what our merchants already verify against:

    X-Relay-Signature: t=<unix seconds>,v1=<hex hmac-sha256 of "<t>.<body>">
"""

from __future__ import annotations

import hashlib
import hmac
import time


class SignatureError(Exception):
    pass


def sign(secret: str, body: bytes, timestamp: int | None = None) -> str:
    ts = int(timestamp if timestamp is not None else time.time())
    mac = hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256)
    return f"t={ts},v1={mac.hexdigest()}"


def parse(header: str) -> tuple[int, list[str]]:
    ts, sigs = None, []
    for part in header.split(","):
        key, _, value = part.strip().partition("=")
        if key == "t":
            ts = int(value)
        elif key == "v1":
            sigs.append(value)
    if ts is None or not sigs:
        raise SignatureError(f"malformed signature header: {header!r}")
    return ts, sigs


def verify(secret: str, body: bytes, header: str, tolerance: int = 300, now: float | None = None) -> int:
    ts, sigs = parse(header)
    now = time.time() if now is None else now
    if abs(now - ts) > tolerance:
        raise SignatureError("timestamp outside tolerance")
    expected = sign(secret, body, ts).split("v1=", 1)[1]
    if not any(hmac.compare_digest(expected, s) for s in sigs):
        raise SignatureError("signature mismatch")
    return ts
