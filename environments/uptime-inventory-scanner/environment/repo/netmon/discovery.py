"""Load the service-discovery snapshot."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISCOVERY_PATH = os.path.join(_HERE, "discovery.json")


@dataclass(frozen=True)
class Service:
    address: str
    port: int
    service: str

    @property
    def endpoint(self) -> str:
        return f"{self.address}:{self.port}"


def discovered_services(path: str = DISCOVERY_PATH) -> list[Service]:
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    out: list[Service] = []
    for row in doc.get("services", []):
        out.append(Service(address=row["address"], port=int(row["port"]), service=row.get("service", "")))
    return out
