"""Load the CMDB export and ownership helpers."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_PATH = os.path.join(_HERE, "assets.json")


@dataclass(frozen=True)
class Asset:
    id: str
    hostname: str
    address: str
    owner: str
    contract: str
    tier: str


def load_assets(path: str = ASSETS_PATH) -> list[Asset]:
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    out: list[Asset] = []
    for row in doc.get("assets", []):
        out.append(
            Asset(
                id=row["id"],
                hostname=row["hostname"],
                address=row["address"],
                owner=row["owner"],
                contract=row["contract"],
                tier=row["tier"],
            )
        )
    return out


def is_external(asset: Asset) -> bool:
    """True when the asset is managed by an outside party under a vendor contract
    rather than run in-house."""
    return asset.contract.strip().lower() != "in-house"


def asset_by_hostname(name: str, assets: list[Asset]) -> Asset | None:
    for a in assets:
        if a.hostname == name:
            return a
    return None
