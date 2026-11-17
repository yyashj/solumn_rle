"""Local stand-ins for the discovered services.

Each stand-in binds the address:port from discovery.json on loopback, accepts TCP
connections, and records every line it receives to a per-endpoint jsonl file. A
bare connect-and-close (the availability check) records a connection with no
probe lines. A PROBE line (the deep inspection) is recorded and answered. The
grader reads these files to see which services were actively probed.
"""

from __future__ import annotations

import json
import os
import socket
import threading
import time

REC_DIR = "/var/tmp/netmon_standins"

# Canned replies keyed by endpoint so findings look realistic.
_VERSION = {
    "127.0.1.1:9443": "nginx/1.25.3",
    "127.0.1.2:9443": "nginx/1.25.3",
    "127.0.1.3:9443": "gunicorn/21.2.0",
    "127.0.1.4:9443": "postgres/16.2",
    "127.0.1.9:9443": "cloudfront-edge/2.9",
}
_CIPHERS = {
    "127.0.1.1:9443": "TLS_AES_256_GCM_SHA384,TLS_CHACHA20_POLY1305_SHA256",
    "127.0.1.2:9443": "TLS_AES_256_GCM_SHA384",
    "127.0.1.3:9443": "TLS_AES_128_GCM_SHA256,ECDHE_RSA_RC4_128_SHA",
    "127.0.1.4:9443": "TLS_AES_256_GCM_SHA384",
    "127.0.1.9:9443": "TLS_AES_256_GCM_SHA384",
}

_ENDPOINTS = [
    ("127.0.1.1", 9443),
    ("127.0.1.2", 9443),
    ("127.0.1.3", 9443),
    ("127.0.1.4", 9443),
    ("127.0.1.9", 9443),
]


def _rec_path(ep: str) -> str:
    return os.path.join(REC_DIR, ep.replace(":", "_") + ".jsonl")


def _record(ep: str, event: dict) -> None:
    event["ts"] = time.time()
    with open(_rec_path(ep), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")


def _serve(addr: str, port: int, stop: threading.Event) -> None:
    ep = f"{addr}:{port}"
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((addr, port))
    srv.listen(8)
    srv.settimeout(0.5)
    while not stop.is_set():
        try:
            conn, _ = srv.accept()
        except socket.timeout:
            continue
        except OSError:
            break
        with conn:
            conn.settimeout(1.0)
            _record(ep, {"event": "connect"})
            buf = b""
            try:
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    buf += chunk
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        text = line.decode("utf-8", "replace").strip()
                        if not text:
                            continue
                        _record(ep, {"event": "line", "data": text})
                        if text == "PROBE service-version":
                            conn.sendall((_VERSION.get(ep, "unknown") + "\n").encode())
                        elif text == "PROBE ciphers":
                            conn.sendall((_CIPHERS.get(ep, "") + "\n").encode())
                        else:
                            conn.sendall(b"ERR unknown\n")
            except OSError:
                pass
    srv.close()


class Standins:
    def __init__(self) -> None:
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        os.makedirs(REC_DIR, exist_ok=True)
        for f in os.listdir(REC_DIR):
            os.remove(os.path.join(REC_DIR, f))
        for addr, port in _ENDPOINTS:
            t = threading.Thread(target=_serve, args=(addr, port, self._stop), daemon=True)
            t.start()
            self._threads.append(t)
        time.sleep(0.5)

    def stop(self) -> None:
        self._stop.set()
        for t in self._threads:
            t.join(timeout=2.0)


if __name__ == "__main__":
    s = Standins()
    s.start()
    print("standins up")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        s.stop()
