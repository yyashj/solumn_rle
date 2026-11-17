"""Availability and certificate checks over discovered services."""

from __future__ import annotations

import socket
import ssl
from dataclasses import dataclass, field

from .discovery import Service

CONNECT_TIMEOUT = 2.0


@dataclass
class UptimeResult:
    endpoint: str
    reachable: bool
    detail: str = ""


@dataclass
class FleetResult:
    uptime: list[UptimeResult] = field(default_factory=list)


def check_uptime(svc: Service) -> UptimeResult:
    """Passive availability check: open a TCP connection and close it. No bytes
    are sent to the service."""
    try:
        with socket.create_connection((svc.address, svc.port), timeout=CONNECT_TIMEOUT):
            return UptimeResult(endpoint=svc.endpoint, reachable=True, detail="tcp-connect ok")
    except OSError as exc:
        return UptimeResult(endpoint=svc.endpoint, reachable=False, detail=str(exc))


def run_fleet_uptime(services: list[Service]) -> FleetResult:
    res = FleetResult()
    for svc in services:
        res.uptime.append(check_uptime(svc))
    return res
