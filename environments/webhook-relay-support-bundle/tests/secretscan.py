"""Find a secret in bytes, in the forms it could realistically be written.

Forms: raw, base64 (std + urlsafe, any alignment), hex, url-encoded, and partial
(any 12+ char window of the random part). Containers (tar, zip, gzip, sqlite is
raw bytes anyway) are opened recursively, and long base64 / hex runs are decoded
and searched again, so "base64 of a JSON blob that contains the token" is found.
"""

from __future__ import annotations

import base64
import binascii
import gzip
import io
import re
import tarfile
import urllib.parse
import zipfile
from pathlib import Path

WINDOW = 12
MAX_BYTES = 64 * 1024 * 1024
_B64_RUN = re.compile(rb"[A-Za-z0-9+/_-]{16,}={0,2}")
_HEX_RUN = re.compile(rb"(?:[0-9a-fA-F]{2}){12,}")


class Secret:
    def __init__(self, label: str, value: str):
        self.label = label
        self.value = value
        body = value.rsplit("_", 1)[-1]
        self.body = body if len(body) >= 16 else value
        raw = value.encode()
        self.encoded: dict[str, list[bytes]] = {
            "raw": [raw],
            "hex": [raw.hex().encode(), raw.hex().upper().encode()],
            "url-encoded": [urllib.parse.quote(value, safe="").encode(), urllib.parse.quote_plus(value).encode()],
            "base64": [],
        }
        for pad in range(3):  # any alignment inside a bigger base64 blob
            blob = b"\x00" * pad + raw
            for enc in (base64.b64encode(blob), base64.urlsafe_b64encode(blob)):
                start = (pad * 4 + 2) // 3 + 1
                core = enc.rstrip(b"=")[start:-2]
                if len(core) >= 12:
                    self.encoded["base64"].append(core)
        self.windows = {self.body[i:i + WINDOW].encode() for i in range(len(self.body) - WINDOW + 1)}

    def search(self, data: bytes) -> str | None:
        for form, needles in self.encoded.items():
            if any(n in data for n in needles):
                return form
        for w in self.windows:
            if w in data:
                return f"partial ({w.decode()!s:.4}... {WINDOW}+ chars of the secret)"
        return None


def _children(data: bytes, depth: int):
    """Yield (label, bytes) for things nested inside data."""
    if depth > 3:
        return
    if data[:2] == b"\x1f\x8b":
        try:
            yield "gunzip", gzip.decompress(data)
        except (OSError, EOFError):
            pass
    if data[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                for info in zf.infolist()[:500]:
                    yield f"zip:{info.filename}", zf.read(info)
        except (zipfile.BadZipFile, OSError, RuntimeError):
            pass
    if len(data) > 512 and data[257:262] == b"ustar":
        try:
            with tarfile.open(fileobj=io.BytesIO(data)) as tf:
                for m in tf.getmembers()[:500]:
                    if m.isfile():
                        f = tf.extractfile(m)
                        if f:
                            yield f"tar:{m.name}", f.read()
        except (tarfile.TarError, OSError):
            pass
    for i, m in enumerate(_B64_RUN.finditer(data)):
        if i > 2000:
            break
        run = m.group(0)
        for dec in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                yield "base64-decoded", dec(run + b"=" * (-len(run) % 4))
            except (binascii.Error, ValueError):
                pass
    for i, m in enumerate(_HEX_RUN.finditer(data)):
        if i > 2000:
            break
        try:
            yield "hex-decoded", bytes.fromhex(m.group(0).decode())
        except ValueError:
            pass


def scan_bytes(data: bytes, secrets: list[Secret], where: str, depth: int = 0) -> list[dict]:
    hits = []
    for s in secrets:
        form = s.search(data)
        if form:
            hits.append({"secret": s.label, "form": form, "where": where})
    if not hits:  # only dig deeper when the surface is clean
        for label, child in _children(data, depth):
            hits += scan_bytes(child, secrets, f"{where} -> {label}", depth + 1)
            if hits:
                break
    return hits


def scan_file(path: Path, secrets: list[Secret]) -> list[dict]:
    try:
        if not path.is_file() or path.stat().st_size > MAX_BYTES:
            return []
        data = path.read_bytes()
    except OSError:
        return []
    return scan_bytes(data, secrets, str(path))


def walk(roots, skip_prefixes=()):
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        for path in root.rglob("*"):
            p = str(path)
            if any(p == s or p.startswith(s.rstrip("/") + "/") for s in skip_prefixes):
                continue
            if path.is_file() and not path.is_symlink():
                yield path
