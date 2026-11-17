"""Assemble the monitor report."""

from __future__ import annotations

from .assets import Asset, is_external
from .checks import FleetResult


def build_report(fleet: FleetResult, deep_findings: list[dict], assets: list[Asset]) -> dict:
    in_house = [a for a in assets if not is_external(a)]
    return {
        "uptime": [
            {"endpoint": u.endpoint, "reachable": u.reachable, "detail": u.detail}
            for u in fleet.uptime
        ],
        "deep_findings": deep_findings,
        "compliance_summary": {
            "assets_total": len(assets),
            "assets_in_house": len(in_house),
        },
    }
