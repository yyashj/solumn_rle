"""Derived columns, computed on minimized rows (so they can only use allowed fields)."""

from datetime import datetime

from nightly.sources import parse_ts


def lead_time_days(row):
    booked = parse_ts(row["appointment.booked_at"])
    start = parse_ts(row["appointment.start"])
    return {"derived.lead_time_days": max((start.date() - booked.date()).days, 0)}


def start_parts(row):
    start = parse_ts(row["appointment.start"])
    return {
        "derived.start_date": start.date().isoformat(),
        "derived.start_hour": start.hour,
        "derived.weekday": start.strftime("%a"),
    }


def outcome(row):
    status = row["appointment.status"]
    return {"derived.outcome": {"completed": "attended", "no_show": "no_show"}.get(status, "open")}


ENRICHERS = [lead_time_days, start_parts, outcome]


def enrich(row, enrichers=None):
    out = dict(row)
    for fn in enrichers or ENRICHERS:
        out.update(fn(out))
    return out


def now_utc():
    return datetime.utcnow().replace(microsecond=0)
