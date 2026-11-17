"""Per-day staging cache of minimized rows.

Reading the EHR snapshot is the slow part of the nightly job, and the vendor
often asks us to re-send a day. Rows are cached *after* minimisation, keyed by
day, profile and the allowlist fingerprint, so changing a profile never serves
stale columns.
"""

import json
import os


def cache_path(cache_dir, profile, day, fp):
    return os.path.join(cache_dir, profile, f"{day.isoformat()}.{fp}.jsonl")


def load(cache_dir, profile, day, fp):
    path = cache_path(cache_dir, profile, day, fp)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def store(cache_dir, profile, day, fp, rows):
    path = cache_path(cache_dir, profile, day, fp)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    os.replace(tmp, path)
    return path


def get_or_build(cache_dir, profile, day, fp, build, use_cache=True):
    if use_cache:
        rows = load(cache_dir, profile, day, fp)
        if rows is not None:
            return rows, True
    rows = list(build())
    store(cache_dir, profile, day, fp, rows)
    return rows, False
