# DATA-231: Insightly feed v4 (scheduling + payer columns) and backfill

Repo: `/app` (nightly partner exports, Python 3.12 stdlib only; see `/app/README.md`).

Insightly found that no-shows track rescheduling, reminders and who pays much
more than anything we send today. They asked for six more columns in the nightly
appointment feed, and our data lead approved them:

| column | meaning |
| --- | --- |
| `slot_minutes` | booked slot length (`appointments.csv: slot_minutes`), int |
| `reschedule_count` | times the appointment was moved (`reschedule_count`), int |
| `reminder_channel` | `sms`, `email`, `whatsapp` or `none` (`reminder_channel`) |
| `reminder_lead_hours` | whole hours between `reminder_sent_at` and the appointment start, rounded down; empty when no reminder was sent |
| `payer_type` | `self`, `insurance` or `corporate` (`payer`) |
| `region` | region of the clinic the appointment is at (`clinics.csv`) |
| `contact_key` | the number we would call about this appointment (`contact_phone_override` when set, otherwise the patient's `phone`), pseudonymised the same way as `patient_key`, so Insightly can see when it is the same number |

What to do:

1. Add them as a new contract version, `contracts/insightly_v4.json`: the twelve
   v3 columns in the same order, then the seven above in this order. Keep
   `insightly_v3.json` in the repo.
2. Make the pipeline produce them for the `insightly` export.
3. Backfill: Insightly wants last week again in the new format. Re-run the export
   for 2026-11-10 through 2026-11-16 so the v4 files land in their inbox
   (default drop dir).
4. While you are in there, close DATA-198: today every new Insightly column also
   needs a matching edit to the profile list in `nightly/minimize.py`, and the
   two keep drifting apart (the last two contract bumps each shipped a day late
   because of it). After this change, adding a column that just reads a source
   field we already have should be a contract-only change: drop in a new
   `contracts/insightly_vN.json` and the next run exports it, no Python edit.
5. Add/adjust unit tests (`python -m unittest discover -s tests`).

The command line (`python -m nightly ...`, its flags and `EXPORT_*` env vars) and
all existing columns must stay exactly as they are; Insightly's loader depends on them.
