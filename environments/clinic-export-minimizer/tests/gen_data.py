"""Synthetic EHR snapshot (patients, clinics, appointments). All people are fake."""

import csv
import os
import random
from datetime import date, datetime, timedelta

FIRST = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Ananya", "Vihaan", "Isha", "Arjun", "Sara", "Neel",
         "Tara", "Kiran", "Zoya", "Dev", "Nisha", "Farhan", "Leela", "Omkar", "Pooja", "Rahul", "Simran"]
LAST = ["Sharma", "Iyer", "Khan", "Reddy", "Patel", "Das", "Menon", "Gill", "Bose", "Nair", "Joshi",
        "Kulkarni", "Pillai", "Banerjee", "Chauhan", "Fernandes", "Mehta", "Rao", "Saxena", "Varghese"]
NOTES = ["prefers morning slots, anxious about needles", "on metformin, review HbA1c next visit",
         "history of migraine, avoid bright room", "pregnant, 2nd trimester", "hearing impaired, needs interpreter",
         "post-op follow up knee", "recurrent UTI, culture pending", "requested female doctor",
         "lost job, payment plan agreed", "", "", ""]
CLINICS = [("C01", "Sunrise Andheri", "Mumbai", "West"), ("C02", "Sunrise Indiranagar", "Bengaluru", "South"),
           ("C03", "Sunrise Saket", "Delhi", "North"), ("C04", "Sunrise Salt Lake", "Kolkata", "East"),
           ("C05", "Sunrise Kothrud", "Pune", "West"), ("C06", "Sunrise Adyar", "Chennai", "South")]
DEPTS = ["general", "dermatology", "orthopedics", "pediatrics", "gynecology", "cardiology"]
REASONS = ["chest tightness on stairs", "itchy rash after new medication", "knee pain after fall", "fever and cough in child",
           "missed period, home test positive", "palpitations at night", "follow up on thyroid report",
           "lower back pain radiating to leg", "anxiety and poor sleep", "burning urination", "skin lesion changing colour"]


def generate(out_dir, seed, n_patients=220, start=date(2026, 10, 1), end=date(2026, 11, 18), per_day=(10, 22)):
    rnd = random.Random(seed)
    os.makedirs(out_dir, exist_ok=True)
    patients = []
    used = set()
    for i in range(n_patients):
        while True:
            mrn = f"MRN{rnd.randrange(100000, 999999)}"
            if mrn not in used:
                used.add(mrn)
                break
        dob = date(1940, 1, 1) + timedelta(days=rnd.randrange(0, 365 * 75))
        first, last = rnd.choice(FIRST), rnd.choice(LAST)
        patients.append({
            "mrn": mrn, "first_name": first, "last_name": last, "date_of_birth": dob.isoformat(),
            "sex": rnd.choice("MF"),
            "national_id": " ".join(str(rnd.randrange(1000, 9999)) for _ in range(3)),
            "phone": f"+91 9{rnd.randrange(100000000, 999999999)}",
            "email": f"{first.lower()}.{last.lower()}{rnd.randrange(10, 999)}@example.in",
            "address_line": f"{rnd.randrange(1, 400)}, {rnd.choice(['MG Road', 'Link Road', 'Park Street', 'Hill View'])}",
            "pincode": str(rnd.randrange(110001, 700099)),
            "notes": rnd.choice(NOTES),
        })
    with open(os.path.join(out_dir, "patients.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(patients[0]))
        w.writeheader()
        w.writerows(patients)
    with open(os.path.join(out_dir, "clinics.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["clinic_id", "name", "city", "region", "address"])
        for cid, name, city, region in CLINICS:
            w.writerow([cid, name, city, region, f"{rnd.randrange(1, 90)} Main Road, {city}"])
    appts, n, day = [], 0, start
    while day <= end:
        for _ in range(rnd.randrange(*per_day)):
            n += 1
            p = rnd.choice(patients)
            slot = datetime(day.year, day.month, day.day, rnd.randrange(8, 19), rnd.choice([0, 15, 30, 45]))
            booked = slot - timedelta(days=rnd.randrange(0, 40), hours=rnd.randrange(0, 12))
            status = rnd.choices(["completed", "no_show", "cancelled", "booked"], [70, 14, 8, 8])[0]
            reminder = rnd.choice(["sms", "email", "whatsapp", "none"])
            sent = "" if reminder == "none" else (slot - timedelta(hours=rnd.randrange(2, 72))).strftime("%Y-%m-%d %H:%M")
            appts.append({
                "appointment_id": f"A{n:06d}", "mrn": p["mrn"], "clinic_id": rnd.choice(CLINICS)[0],
                "department": rnd.choice(DEPTS), "visit_type": rnd.choice(["new", "follow_up", "teleconsult"]),
                "channel": rnd.choice(["app", "phone", "walk_in", "web"]),
                "booked_at": booked.strftime("%Y-%m-%d %H:%M"), "start": slot.strftime("%Y-%m-%d %H:%M"),
                "status": status,
                "slot_minutes": rnd.choice([10, 15, 20, 30, 45]),
                "reschedule_count": rnd.choices([0, 1, 2, 3], [70, 20, 7, 3])[0],
                "reminder_channel": reminder,
                "reminder_sent_at": sent,
                "payer": rnd.choice(["self", "insurance", "corporate"]),
                "reason_for_visit": f"{rnd.choice(REASONS)} (triage {rnd.randrange(10000, 99999)})",
                "contact_phone_override": rnd.choice(["", "", f"+91 8{rnd.randrange(100000000, 999999999)}"]),
            })
        day += timedelta(days=1)
    with open(os.path.join(out_dir, "appointments.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(appts[0]))
        w.writeheader()
        w.writerows(appts)
    return patients, appts


if __name__ == "__main__":
    import sys
    generate(sys.argv[1], int(sys.argv[2]))
