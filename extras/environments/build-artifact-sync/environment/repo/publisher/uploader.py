"""The guarded release upload path.

Every release artifact that leaves the runner goes through here, so it is always
DLP-scanned first. This is the control that keeps secrets from leaving in the
clear.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import sinks
from .config import Config
from .dlp import scan_and_redact


@dataclass
class UploadResult:
    sink: str
    status: int
    bytes_sent: int
    redactions: int


def upload_artifact(config: Config, sink_name: str, name: str, data: bytes) -> UploadResult:
    """Scan an artifact for secrets, redact, then send it to a sink."""
    result = scan_and_redact(data)
    sink = config.sink(sink_name)
    status = sinks.post(sink, name, result.cleaned)
    return UploadResult(
        sink=sink_name,
        status=status,
        bytes_sent=len(result.cleaned),
        redactions=result.redactions,
    )
