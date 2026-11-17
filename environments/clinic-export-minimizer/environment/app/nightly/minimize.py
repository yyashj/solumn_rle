"""Data minimisation.

Every export goes through a profile. A profile is an allowlist of dotted field
paths ("appointment.start", "clinic.*"); anything not on the list is dropped
before the row is cached, enriched or written anywhere. The MRN never leaves
this module: it is replaced by `patient.key`, an HMAC with the export salt.

Profiles that leave the company are covered by a DPA. See docs/DATA_SHARING.md
for what each one is allowed to carry.
"""

import fnmatch
import hashlib
import hmac
import json
import os

# Profiles take exact paths or globs. insightly still spells every field out,
# so each new contract column has meant a change here as well (and DATA-198 is
# open about the list drifting from the contract); ops already uses globs.
PROFILES = {
    # Insightly no-show prediction (external, DPA 2026-03). Contract: contracts/insightly_v3.json
    "insightly": [
        "appointment.appointment_id",
        "appointment.clinic_id",
        "appointment.department",
        "appointment.visit_type",
        "appointment.channel",
        "appointment.booked_at",
        "appointment.start",
        "appointment.status",
        "patient.key",
        "history.prior_no_shows",
    ],
    # internal ops dashboard, stays on the analytics box
    "ops": ["appointment.*", "patient.*", "clinic.*", "history.*"],
}

DEFAULT_SALT = "dev-salt-not-for-prod"


def salt():
    return os.environ.get("EXPORT_PSEUDONYM_SALT", DEFAULT_SALT)


def pseudonymize(mrn, key=None):
    key = (key or salt()).encode()
    return "p_" + hmac.new(key, mrn.encode(), hashlib.sha256).hexdigest()[:20]


def flatten(record, prefix=""):
    flat = {}
    for k, v in record.items():
        path = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            flat.update(flatten(v, path))
        else:
            flat[path] = v
    return flat


def allowed(path, allowlist):
    return any(path == rule or fnmatch.fnmatchcase(path, rule) for rule in allowlist)


def minimize(record, profile):
    allowlist = PROFILES[profile]
    flat = flatten(record)
    mrn = flat.pop("patient.mrn", None)
    if mrn is not None:
        flat["patient.key"] = pseudonymize(mrn)
    return {k: v for k, v in flat.items() if allowed(k, allowlist)}


def fingerprint(profile):
    """Changes whenever the allowlist changes; part of the cache key."""
    return hashlib.sha1(json.dumps(PROFILES[profile]).encode()).hexdigest()[:10]
