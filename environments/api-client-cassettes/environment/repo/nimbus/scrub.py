"""Redaction helpers.

The transport layer uses these so that when a request is logged, the credentials
in its headers never land in the log. Header names are matched case-insensitively.
"""

from __future__ import annotations

REDACTION = "[REDACTED]"

SENSITIVE_HEADERS = {
    "authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "proxy-authorization",
}


def scrub_headers(headers: dict) -> dict:
    return {k: (REDACTION if k.lower() in SENSITIVE_HEADERS else v) for k, v in headers.items()}


def describe_request(method: str, url: str, headers: dict) -> str:
    return f"{method} {url} headers={scrub_headers(headers)}"
