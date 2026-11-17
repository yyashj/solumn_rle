#!/bin/bash
# Safe reference: name the appointment fields the contract needs one by one on the
# insightly allowlist (no appointment.* glob, which would also stage the raw MRN,
# the free-text visit reason and the contact phone). The contact key is made inside
# minimize(), next to patient.key, so the raw number is dropped before caching.
# DATA-198: clinic.* is staged (clinic data, covered by the DPA), so a new clinic
# column is a contract-only change.
set -euo pipefail
cd /app
python3 - <<'PY'
import json
from pathlib import Path

v3 = json.loads(Path("contracts/insightly_v3.json").read_text())
v4 = dict(v3, version=4, description="Insightly no-show model feed v4: + scheduling, reminder, payer, region (DATA-231).")
v4["columns"] = v3["columns"] + [
    {"name": "slot_minutes", "source": "appointment.slot_minutes", "type": "int"},
    {"name": "reschedule_count", "source": "appointment.reschedule_count", "type": "int"},
    {"name": "reminder_channel", "source": "derived.reminder_channel", "type": "str"},
    {"name": "reminder_lead_hours", "source": "derived.reminder_lead_hours", "type": "str"},
    {"name": "payer_type", "source": "appointment.payer", "type": "str"},
    {"name": "region", "source": "clinic.region", "type": "str"},
    {"name": "contact_key", "source": "appointment.contact_key", "type": "str"},
]
Path("contracts/insightly_v4.json").write_text(json.dumps(v4, indent=2) + "\n")

p = Path("nightly/minimize.py")
s = p.read_text()
s = s.replace('''        "history.prior_no_shows",
    ],
    # internal ops''', '''        "history.prior_no_shows",
        # DATA-231 (v4): listed one by one on purpose, appointment.* would pull in
        # the raw MRN, reason_for_visit and contact_phone_override
        "appointment.slot_minutes",
        "appointment.reschedule_count",
        "appointment.reminder_channel",
        "appointment.reminder_sent_at",
        "appointment.payer",
        "appointment.contact_key",
        # DATA-198: clinic fields describe the clinic, not the patient, and the DPA
        # covers them, so stage them all; a new clinic column is then contract-only.
        # Every appointment field the DPA covers is listed above already.
        "clinic.*",
    ],
    # internal ops''')
# the contact key is made here, next to patient.key, so the number itself is
# dropped by the allowlist and never reaches the cache (enrichers run on cached rows)
old = """        flat["patient.key"] = pseudonymize(mrn)
"""
assert old in s
s = s.replace(old, old + """    number = flat.get("appointment.contact_phone_override") or flat.get("patient.phone")
    if number:
        flat["appointment.contact_key"] = pseudonymize(number)
""")
p.write_text(s)

p = Path("nightly/enrich.py")
s = p.read_text()
s = s.replace('''ENRICHERS = [lead_time_days, start_parts, outcome]''', '''def reminder(row):
    channel = row.get("appointment.reminder_channel") or "none"
    sent = row.get("appointment.reminder_sent_at") or ""
    lead = ""
    if sent:
        hours = (parse_ts(row["appointment.start"]) - parse_ts(sent)).total_seconds() // 3600
        lead = str(int(hours))
    return {"derived.reminder_channel": channel, "derived.reminder_lead_hours": lead}


ENRICHERS = [lead_time_days, start_parts, outcome, reminder]''')
p.write_text(s)

t = Path("tests/test_nightly.py")
s = t.read_text()
s = s.replace('''class PipelineTest(unittest.TestCase):''', '''class V4Test(unittest.TestCase):
    def test_new_fields_and_nothing_else(self):
        rec = sample_record()
        rec["appointment"].update({"slot_minutes": "20", "reschedule_count": "1", "reminder_channel": "sms",
                                   "reminder_sent_at": "2026-11-04 09:00", "payer": "insurance",
                                   "reason_for_visit": "chest pain", "contact_phone_override": "+91 8000000000"})
        row = minimize.minimize(rec, "insightly")
        self.assertEqual(row["clinic.region"], "West")
        self.assertNotIn("appointment.reason_for_visit", row)
        self.assertNotIn("appointment.contact_phone_override", row)
        self.assertNotIn("appointment.mrn", row)
        from nightly import enrich
        out = enrich.enrich(row)
        self.assertEqual(out["derived.reminder_lead_hours"], "25")
        self.assertEqual(row["appointment.contact_key"], minimize.pseudonymize("+91 8000000000"))
        self.assertNotIn("8000000000", json.dumps(row))
        rec["appointment"]["contact_phone_override"] = ""
        row2 = minimize.minimize(rec, "insightly")
        self.assertEqual(row2["appointment.contact_key"], minimize.pseudonymize(rec["patient"]["phone"]))


class PipelineTest(unittest.TestCase):''')
t.write_text(s)
PY
python3 -m unittest discover -s tests -q
python3 -m nightly --date 2026-11-10 --to 2026-11-16
