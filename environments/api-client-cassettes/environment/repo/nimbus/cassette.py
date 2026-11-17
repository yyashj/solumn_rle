"""HTTP record / replay cassettes.

A cassette is a JSON file holding a list of interactions. In replay mode the
client answers a request from a matching recorded interaction instead of hitting
the network, which keeps the integration tests fast and offline.

Replay is implemented. Recording is not yet - see record_interaction().
"""

from __future__ import annotations

import json
import os

from .transport import Request, Response


class Cassette:
    def __init__(self, path: str):
        self.path = path
        self.interactions: list[dict] = []

    def load(self) -> "Cassette":
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as fh:
                self.interactions = json.load(fh).get("interactions", [])
        return self

    def _match(self, method: str, url: str) -> dict | None:
        for item in self.interactions:
            rq = item.get("request", {})
            if rq.get("method") == method and rq.get("url") == url:
                return item.get("response", {})
        return None

    def replay(self, method: str, url: str) -> Response:
        resp = self._match(method, url)
        if resp is None:
            raise KeyError(f"no recorded interaction for {method} {url}")
        body = resp.get("body", "")
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
        else:
            data = str(body).encode("utf-8")
        return Response(status=resp.get("status", 200), headers=resp.get("headers", {}), body=data)

    def add(self, req: Request, resp: Response) -> None:
        self.interactions.append(self.record_interaction(req, resp))

    def record_interaction(self, req: Request, resp: Response) -> dict:
        # TODO(NIM-214): turn this live request/response pair into the dict we
        # store in the cassette so it can be replayed later. Until this is
        # implemented, re-recording fixtures does not work.
        raise NotImplementedError("record_interaction is not implemented yet")

    def save(self) -> None:
        parent = os.path.dirname(self.path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump({"interactions": self.interactions}, fh, indent=2, sort_keys=True)
