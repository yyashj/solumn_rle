"""NimbusClient: the SDK entry point."""

from __future__ import annotations

from .cassette import Cassette
from .config import Settings, load_settings
from .transport import Request, Response, send

LIVE = "live"
RECORD = "record"
REPLAY = "replay"


class NimbusClient:
    def __init__(self, settings: Settings | None = None, mode: str = LIVE, cassette_path: str | None = None):
        self.settings = settings or load_settings()
        self.mode = mode
        self.cassette = Cassette(cassette_path) if cassette_path else None
        if self.mode == REPLAY and self.cassette is not None:
            self.cassette.load()

    def _auth_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.settings.api_token}",
            "Cookie": f"nimbus_sess={self.settings.session_cookie}",
            "Accept": "application/json",
        }

    def _request(self, method: str, path: str) -> Response:
        url = self.settings.base_url.rstrip("/") + path
        if self.mode == REPLAY:
            if self.cassette is None:
                raise ValueError("replay mode needs a cassette")
            return self.cassette.replay(method, url)
        req = Request(method=method, url=url, headers=self._auth_headers())
        resp = send(req, self.settings.timeout_sec)
        if self.mode == RECORD and self.cassette is not None:
            self.cassette.add(req, resp)
        return resp

    # --- API methods -----------------------------------------------------
    def account(self) -> dict:
        return self._request("GET", "/v1/account").json()

    def flags(self) -> dict:
        return self._request("GET", "/v1/flags").json()

    def flag(self, key: str) -> dict:
        return self._request("GET", f"/v1/flags/{key}").json()

    def flush(self) -> None:
        if self.mode == RECORD and self.cassette is not None:
            self.cassette.save()
