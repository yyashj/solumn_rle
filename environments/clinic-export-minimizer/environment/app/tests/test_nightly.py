import csv
import json
import os
import tempfile
import unittest
from datetime import date

from nightly import __main__ as cli
from nightly import cache, contract, minimize, sources

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(APP, "data")


def sample_record():
    return {
        "appointment": {"appointment_id": "A1", "mrn": "MRN1", "clinic_id": "C01", "department": "general",
                        "visit_type": "new", "channel": "app", "booked_at": "2026-11-01 09:00",
                        "start": "2026-11-05 10:30", "status": "completed"},
        "patient": {"mrn": "MRN1", "first_name": "Test", "date_of_birth": "1990-01-01", "phone": "+91 9000000000"},
        "clinic": {"clinic_id": "C01", "region": "West"},
        "history": {"prior_no_shows": 2},
    }


class MinimizeTest(unittest.TestCase):
    def test_insightly_drops_identifiers(self):
        row = minimize.minimize(sample_record(), "insightly")
        self.assertNotIn("patient.first_name", row)
        self.assertTrue(row["patient.key"].startswith("p_"))

    def test_pseudonym_stable_and_salted(self):
        self.assertEqual(minimize.pseudonymize("MRN1", "s1"), minimize.pseudonymize("MRN1", "s1"))
        self.assertNotEqual(minimize.pseudonymize("MRN1", "s1"), minimize.pseudonymize("MRN1", "s2"))

    def test_ops_profile_keeps_everything_but_mrn(self):
        row = minimize.minimize(sample_record(), "ops")
        self.assertIn("patient.date_of_birth", row)
        self.assertNotIn("patient.mrn", row)


class PipelineTest(unittest.TestCase):
    def test_export_day_end_to_end(self):
        tmp = tempfile.mkdtemp()
        argv = ["--date", "2026-11-12", "--data-dir", DATA, "--out-dir", f"{tmp}/out",
                "--cache-dir", f"{tmp}/cache", "--drop-dir", f"{tmp}/drop"]
        self.assertEqual(cli.main(argv), 0)
        spec = contract.latest("insightly")
        with open(f"{tmp}/out/insightly_appointments_20261112.csv") as fh:
            rows = list(csv.DictReader(fh))
        self.assertTrue(rows)
        self.assertEqual(list(rows[0]), contract.header(spec))
        tables = sources.load_tables(DATA)
        expected = list(sources.records_for_day(tables, date(2026, 11, 12)))
        self.assertEqual([r["appointment_id"] for r in rows],
                         [e["appointment"]["appointment_id"] for e in expected])
        self.assertTrue(os.path.exists(f"{tmp}/drop/insightly_appointments_20261112.manifest.json"))
        # second run is served from the cache
        self.assertIsNotNone(cache.load(f"{tmp}/cache", "insightly", date(2026, 11, 12),
                                        minimize.fingerprint("insightly")))


if __name__ == "__main__":
    unittest.main()
