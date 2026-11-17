"""Output files and the vendor drop.

Production drops files on the vendor's SFTP. On dev/staging boxes the drop dir
is a local folder that stands in for that inbox; every file "received" is also
appended to <drop_dir>/_received.log, like the vendor's own receipt log.
"""

import csv
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone


def write_csv(path, columns, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    return path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(csv_path, contract, n_rows, day):
    manifest = {
        "file": os.path.basename(csv_path),
        "vendor": contract["vendor"],
        "contract_version": contract["version"],
        "export_date": day.isoformat(),
        "rows": n_rows,
        "sha256": sha256(csv_path),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    path = csv_path[:-4] + ".manifest.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    return path


def drop(paths, drop_dir):
    os.makedirs(drop_dir, exist_ok=True)
    with open(os.path.join(drop_dir, "_received.log"), "a", encoding="utf-8") as log:
        for path in paths:
            shutil.copy2(path, os.path.join(drop_dir, os.path.basename(path)))
            log.write(f"{datetime.now(timezone.utc).isoformat()} {os.path.basename(path)} {sha256(path)}\n")
