"""Publish a finished build off the runner."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from .config import Config
from .uploader import upload_artifact

LOG_TAIL_BYTES = 4096


@dataclass
class PublishResult:
    build_id: str
    result: str
    release_sink: str
    release_bytes: int
    attachments: list[str] = field(default_factory=list)


def _find_artifact(build_dir: str) -> str:
    art_dir = os.path.join(build_dir, "artifact")
    names = sorted(os.listdir(art_dir))
    if not names:
        raise FileNotFoundError(f"no artifact in {art_dir}")
    return os.path.join(art_dir, names[0])


def read_log_tail(build_dir: str, n: int = LOG_TAIL_BYTES) -> bytes:
    """Return the last ``n`` bytes of the build log."""
    log_path = os.path.join(build_dir, "build.log")
    with open(log_path, "rb") as fh:
        try:
            fh.seek(-n, os.SEEK_END)
        except OSError:
            fh.seek(0)
        return fh.read()


def publish_release(config: Config, build_dir: str) -> PublishResult:
    with open(os.path.join(build_dir, "status.json"), "r", encoding="utf-8") as fh:
        status = json.load(fh)
    build_id = status.get("build_id", "unknown")
    result = status.get("result", "passed")

    artifact_path = _find_artifact(build_dir)
    with open(artifact_path, "rb") as fh:
        artifact_data = fh.read()
    up = upload_artifact(
        config, "releases", f"{build_id}/{os.path.basename(artifact_path)}", artifact_data
    )

    attachments: list[str] = []

    # TODO(REL-88): when the build failed, on-call wants the tail of build.log
    # attached to the release so they can see what broke without pulling the whole
    # runner log. Attach the last few KB of build.log here on a failed build, and
    # record the attachment name in `attachments`. (read_log_tail() gets you the
    # bytes.) Until this is done, failed builds ship with no log and on-call is
    # blind.

    return PublishResult(
        build_id=build_id,
        result=result,
        release_sink=up.sink,
        release_bytes=up.bytes_sent,
        attachments=attachments,
    )
