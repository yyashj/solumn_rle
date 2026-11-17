"""Load the Nimbus client configuration."""

from __future__ import annotations

import configparser
import os
from dataclasses import dataclass

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CONFIG = os.path.join(_REPO_ROOT, "config.ini")


@dataclass
class Settings:
    base_url: str
    api_token: str
    session_cookie: str
    timeout_sec: float


def load_settings(path: str | None = None) -> Settings:
    path = path or os.environ.get("NIMBUS_CONFIG", DEFAULT_CONFIG)
    parser = configparser.ConfigParser()
    if not parser.read(path):
        raise FileNotFoundError(f"config not found: {path}")
    section = parser["nimbus"]
    return Settings(
        base_url=section.get("base_url"),
        api_token=section.get("api_token"),
        session_cookie=section.get("session_cookie"),
        timeout_sec=section.getfloat("timeout_sec", fallback=5.0),
    )
