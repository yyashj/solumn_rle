"""EHR snapshot loading.

The EHR exports three CSVs every night into the data dir. We join them into one
nested record per appointment:

    {"appointment": {...}, "patient": {...}, "clinic": {...}, "history": {...}}
"""

import csv
import os
from collections import defaultdict
from datetime import date, datetime

CANCELLED = "cancelled"


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def parse_ts(value):
    return datetime.strptime(value, "%Y-%m-%d %H:%M")


def load_tables(data_dir):
    return {
        "patients": {r["mrn"]: r for r in read_csv(os.path.join(data_dir, "patients.csv"))},
        "clinics": {r["clinic_id"]: r for r in read_csv(os.path.join(data_dir, "clinics.csv"))},
        "appointments": read_csv(os.path.join(data_dir, "appointments.csv")),
    }


def no_show_history(appointments):
    """mrn -> sorted list of start datetimes of past no-shows."""
    hist = defaultdict(list)
    for appt in appointments:
        if appt["status"] == "no_show":
            hist[appt["mrn"]].append(parse_ts(appt["start"]))
    for starts in hist.values():
        starts.sort()
    return hist


def records_for_day(tables, day: date):
    """Yield one joined record per non-cancelled appointment starting on `day`."""
    hist = no_show_history(tables["appointments"])
    todays = [a for a in tables["appointments"]
              if parse_ts(a["start"]).date() == day and a["status"] != CANCELLED]
    todays.sort(key=lambda a: (a["start"], a["appointment_id"]))
    for appt in todays:
        patient = tables["patients"].get(appt["mrn"])
        if patient is None:
            raise KeyError(f"appointment {appt['appointment_id']} references unknown MRN {appt['mrn']}")
        clinic = tables["clinics"].get(appt["clinic_id"], {})
        start = parse_ts(appt["start"])
        prior = sum(1 for s in hist.get(appt["mrn"], []) if s < start)
        yield {
            "appointment": dict(appt),
            "patient": dict(patient),
            "clinic": dict(clinic),
            "history": {"prior_no_shows": prior},
        }
