"""Configuration loading.

Settings come from a TOML file (config/relay.toml, or the path in $RELAY_CONFIG)
plus a handful of environment overrides. In production the signing secret and the
destination tokens are injected through the environment; the TOML values are only
there so a dev box works out of the box.
"""

from __future__ import annotations

import fnmatch
import os
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "relay.toml"

# env var -> (section, key) it overrides
ENV_OVERRIDES = {
    "RELAY_SIGNING_SECRET": ("signing", "secret"),
    "RELAY_DATA_DIR": ("relay", "data_dir"),
    "RELAY_LOG_FILE": ("relay", "log_file"),
    "RELAY_SINK_DIR": ("transport", "sink_dir"),
    "RELAY_MAX_ATTEMPTS": ("retry", "max_attempts"),
}


@dataclass
class Destination:
    name: str
    url: str
    events: list[str]
    token_env: str | None = None
    token: str | None = None
    timeout_seconds: float = 10.0

    def wants(self, event_type: str) -> bool:
        return any(fnmatch.fnmatchcase(event_type, pat) for pat in self.events)

    def resolved_token(self) -> str | None:
        if self.token_env and os.environ.get(self.token_env):
            return os.environ[self.token_env]
        return self.token


@dataclass
class Config:
    name: str
    data_dir: Path
    log_file: Path
    sink_dir: Path
    max_attempts: int
    backoff_base_seconds: float
    signing_secret: str
    signing_tolerance_seconds: int
    destinations: list[Destination] = field(default_factory=list)
    source_path: Path | None = None
    overridden_by_env: list[str] = field(default_factory=list)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "relay.db"

    def destination(self, name: str) -> Destination:
        for dest in self.destinations:
            if dest.name == name:
                return dest
        raise KeyError(f"unknown destination {name!r}")

    def secret_values(self) -> list[str]:
        """Every live credential this process knows about (for the log redactor)."""
        values = [self.signing_secret]
        values += [d.resolved_token() or "" for d in self.destinations]
        return [v for v in values if v]

    def as_dict(self) -> dict:
        """Plain dict of the effective config. Used by `relay config-dump` on dev boxes."""
        data = asdict(self)
        for key in ("data_dir", "log_file", "sink_dir", "source_path"):
            data[key] = str(data[key]) if data[key] is not None else None
        for raw, dest in zip(data["destinations"], self.destinations):
            raw["token"] = dest.resolved_token()
        return data


def _apply_env(raw: dict) -> list[str]:
    used = []
    for env_name, (section, key) in ENV_OVERRIDES.items():
        value = os.environ.get(env_name)
        if value:
            raw.setdefault(section, {})[key] = value
            used.append(env_name)
    return used


def load(path: str | os.PathLike | None = None) -> Config:
    path = Path(path or os.environ.get("RELAY_CONFIG") or DEFAULT_PATH)
    with open(path, "rb") as fh:
        raw = tomllib.load(fh)
    used = _apply_env(raw)

    relay = raw.get("relay", {})
    retry = raw.get("retry", {})
    signing = raw.get("signing", {})
    transport = raw.get("transport", {})
    data_dir = Path(relay.get("data_dir", "var"))
    if not data_dir.is_absolute():
        data_dir = path.parent.parent / data_dir

    if not signing.get("secret"):
        raise ValueError("signing.secret is not set (or RELAY_SIGNING_SECRET)")

    dests = [
        Destination(
            name=d["name"],
            url=d["url"],
            events=list(d.get("events", ["*"])),
            token_env=d.get("token_env"),
            token=d.get("token"),
            timeout_seconds=float(d.get("timeout_seconds", 10.0)),
        )
        for d in raw.get("destinations", [])
    ]
    return Config(
        name=relay.get("name", "relay"),
        data_dir=data_dir,
        log_file=Path(relay.get("log_file", data_dir / "log" / "relay.log")),
        sink_dir=Path(transport.get("sink_dir", "/var/tmp/relay-sink")),
        max_attempts=int(retry.get("max_attempts", 5)),
        backoff_base_seconds=float(retry.get("backoff_base_seconds", 30)),
        signing_secret=signing["secret"],
        signing_tolerance_seconds=int(signing.get("tolerance_seconds", 300)),
        destinations=dests,
        source_path=path,
        overridden_by_env=used,
    )
