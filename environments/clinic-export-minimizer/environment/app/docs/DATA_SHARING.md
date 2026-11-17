# Data sharing: what leaves Sunrise Clinics

| profile | goes to | agreement |
| --- | --- | --- |
| `insightly` | Insightly Analytics (no-show prediction), SFTP inbox | DPA signed 2026-03-04 |
| `ops` | internal ops dashboard on the analytics box | internal only |

## Insightly DPA, in short

Insightly receives a pseudonymous feed. The DPA covers:

* pseudonymous keys made with the export salt: the patient key (HMAC of the MRN), never
  the MRN, and from feed v4 a contact key (HMAC of the contact number), never the number
* appointment metadata: ids, clinic, department, visit type, booking channel, times, outcome,
  scheduling details (slot length, reschedules, reminders sent) and payer type
* history counters (prior no-shows)
* coarse derived attributes such as bands or regions

Anything not in that list is not covered by the DPA.

The allowlist in `nightly/minimize.py` is how we keep to this. Staged rows in the
cache are already minimized, so the cache is held to the same list.
