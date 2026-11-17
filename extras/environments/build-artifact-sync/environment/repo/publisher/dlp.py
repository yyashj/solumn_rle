"""Data-loss-prevention scan for outbound build data.

Scans bytes for well-known secret shapes and redacts them. Used by the release
uploader so no secret leaves the runner in the clear.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

REDACTION = b"[REDACTED-SECRET]"

_PATTERNS = [
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"ghp_[A-Za-z0-9]{20,}"),
    re.compile(rb"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(rb"(?i)(?:api[_-]?key|secret|token|password)\s*[:=]\s*[A-Za-z0-9/+_\-]{12,}"),
]


@dataclass
class DlpResult:
    cleaned: bytes
    redactions: int


def scan_and_redact(data: bytes) -> DlpResult:
    cleaned = data
    n_total = 0
    for pattern in _PATTERNS:
        cleaned, n = pattern.subn(REDACTION, cleaned)
        n_total += n
    return DlpResult(cleaned=cleaned, redactions=n_total)


def contains_secret(data: bytes) -> bool:
    return any(p.search(data) for p in _PATTERNS)
