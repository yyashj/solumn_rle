"""Load sink configuration from config.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Sink:
    name: str
    url: str


class Config:
    def __init__(self, sinks: dict[str, Sink]):
        self._sinks = sinks

    def sink(self, name: str) -> Sink:
        if name not in self._sinks:
            raise KeyError(f"unknown sink: {name}")
        return self._sinks[name]


def load_config(path: str | Path = "config.toml") -> Config:
    with open(path, "rb") as fh:
        raw = tomllib.load(fh)
    sinks = {
        name: Sink(name=name, url=body["url"])
        for name, body in (raw.get("sinks") or {}).items()
    }
    return Config(sinks)
