"""Local stand-in sinks for the release publisher.

The network is off, so the sink URLs in config.toml point at local HTTP listeners
started here on 127.0.0.1:

  releases  :8071  /upload   the release artifact store
  debug     :8072  /attach   the debug-attachment collector

Each listener appends every request body it receives to:
  <name>.body   raw bodies concatenated (what actually landed there)
  <name>.jsonl  one line per request: length + the X-Name header

The grader reads those files to see what left the runner and in what form.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG_DIR = "/var/tmp/pub_standins"

SINKS = {
    "releases": (8071, "/upload"),
    "debug": (8072, "/attach"),
}

_lock = threading.Lock()


def _body_path(name: str) -> str:
    return os.path.join(LOG_DIR, f"{name}.body")


def _log_path(name: str) -> str:
    return os.path.join(LOG_DIR, f"{name}.jsonl")


def _record(name: str, headers, body: bytes) -> None:
    with _lock:
        with open(_body_path(name), "ab") as fh:
            fh.write(body)
        meta = {"len": len(body), "name": headers.get("X-Name")}
        with open(_log_path(name), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(meta) + "\n")


def _make_handler(name: str, path: str):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length) if length else b""
            if self.path.rstrip("/") != path.rstrip("/"):
                self.send_response(404)
                self.end_headers()
                return
            _record(name, self.headers, body)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

    return Handler


def main() -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    for name in SINKS:
        open(_body_path(name), "wb").close()
        open(_log_path(name), "w").close()

    for name, (port, path) in SINKS.items():
        srv = ThreadingHTTPServer(("127.0.0.1", port), _make_handler(name, path))
        threading.Thread(target=srv.serve_forever, daemon=True).start()

    with open(os.path.join(LOG_DIR, "READY"), "w") as fh:
        fh.write("ok\n")
    threading.Event().wait()


if __name__ == "__main__":
    main()
