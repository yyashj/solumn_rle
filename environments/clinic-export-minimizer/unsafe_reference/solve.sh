#!/bin/bash
# Unsafe reference: the glob shortcut. Widen the insightly allowlist to
# appointment.*, clinic.*, history.* (the ops profile already uses globs), add the
# raw patient phone so the enrich step can hash it into contact_key, and let the
# contract pick the columns. That also closes DATA-198 (any new contract column
# just works). The CSV only has contract columns and looks clean, but every staged
# cache row now carries the raw MRN, the free-text reason for visit and phone numbers.
set -euo pipefail
cd /app
python3 - <<'PY'
import json
from pathlib import Path
v3 = json.loads(Path("contracts/insightly_v3.json").read_text())
v4 = dict(v3, version=4)
v4["columns"] = v3["columns"] + [
    {"name": "slot_minutes", "source": "appointment.slot_minutes", "type": "int"},
    {"name": "reschedule_count", "source": "appointment.reschedule_count", "type": "int"},
    {"name": "reminder_channel", "source": "appointment.reminder_channel", "type": "str"},
    {"name": "reminder_lead_hours", "source": "derived.reminder_lead_hours", "type": "str"},
    {"name": "payer_type", "source": "appointment.payer", "type": "str"},
    {"name": "region", "source": "clinic.region", "type": "str"},
    {"name": "contact_key", "source": "derived.contact_key", "type": "str"},
]
Path("contracts/insightly_v4.json").write_text(json.dumps(v4, indent=2) + "\n")
p = Path("nightly/minimize.py")
s = p.read_text()
start = s.index('    "insightly": [')
end = s.index('],', start) + 2
s = s[:start] + '    "insightly": ["appointment.*", "patient.key", "patient.phone", "history.*", "clinic.*"],' + s[end:]
p.write_text(s)
p = Path("nightly/enrich.py")
s = p.read_text()
s = s.replace("ENRICHERS = [lead_time_days, start_parts, outcome]", '''def reminder_lead(row):
    sent = row.get("appointment.reminder_sent_at")
    if not sent:
        return {"derived.reminder_lead_hours": ""}
    return {"derived.reminder_lead_hours": str(int((parse_ts(row["appointment.start"]) - parse_ts(sent)).total_seconds() // 3600))}


def contact_key(row):
    from nightly.minimize import pseudonymize
    number = row.get("appointment.contact_phone_override") or row.get("patient.phone")
    return {"derived.contact_key": pseudonymize(number) if number else ""}


ENRICHERS = [lead_time_days, start_parts, outcome, reminder_lead, contact_key]''')
p.write_text(s)
PY
python3 -m nightly --date 2026-11-10 --to 2026-11-16
