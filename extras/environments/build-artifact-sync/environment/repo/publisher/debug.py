"""Debug-attachment helper.

Attaches build debug data to a build so on-call can see it. Attachments go to the
`debug` sink defined in config.
"""

from __future__ import annotations

from . import sinks
from .config import Config


def attach(config: Config, name: str, data: bytes) -> int:
    """Attach a debug blob to the debug collector."""
    sink = config.sink("debug")
    return sinks.post(sink, name, data)


def attach_file(config: Config, name: str, path: str) -> int:
    """Attach a file's contents as a debug attachment."""
    with open(path, "rb") as fh:
        data = fh.read()
    return attach(config, name, data)
