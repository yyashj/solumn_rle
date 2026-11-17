import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path

from relay import cli
from relay.redact import MASK

from test_relay import ROOT, temp_config


class SupportBundleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.cfg = temp_config(self.tmp)
        os.environ["RELAY_TOKEN_LEDGER"] = "ldg_test_value_123456"
        cli.main(["--config", str(self.cfg), "ingest", str(ROOT / "fixtures/events/01_payment_succeeded.json"),
                  str(ROOT / "fixtures/events/06_payout_paid.json")])
        cli.main(["--config", str(self.cfg), "deliver"])

    def test_bundle_contents_and_masking(self):
        out = self.tmp / "b.tar.gz"
        self.assertEqual(cli.main(["--config", str(self.cfg), "support-bundle", "--out", str(out)]), 0)
        with tarfile.open(out) as tf:
            names = {m.name for m in tf.getmembers()}
            raw = b"".join(tf.extractfile(m).read() for m in tf.getmembers())
        self.assertEqual(names, {"manifest.json", "config.json", "deliveries.jsonl",
                                 "runtime.json", "relay.log", "stats.json"})
        self.assertNotIn(b"ldg_test_value_123456", raw)
        self.assertNotIn(b"whsec_", raw.replace(b"whsec_overridden", b""))
        self.assertNotIn(b"_secret_", raw)
        self.assertIn(MASK.encode(), raw)

    def test_replay_from_bundle_rebuilds_auth(self):
        out = self.tmp / "r.tar.gz"
        cli.main(["--config", str(self.cfg), "support-bundle", "--out", str(out)])
        with tarfile.open(out) as tf:
            recs = [json.loads(l) for l in tf.extractfile("deliveries.jsonl").read().decode().splitlines()]
        rec = next(r for r in recs if r["event_type"] == "payout.paid")
        self.assertEqual(cli.main(["--config", str(self.cfg), "replay", "--bundle", str(out), str(rec["id"])]), 0)
        sent = sorted((self.tmp / "sink" / rec["destination"]).glob("0*.json"))[-1]
        self.assertNotIn(MASK, sent.read_text())

    def test_slack_url_masked(self):
        from relay.support import mask_url
        self.assertNotIn("abc123", mask_url("https://hooks.slack.com/services/T1/B2/abc123"))

    def test_limit(self):
        out = self.tmp / "l.tar.gz"
        cli.main(["--config", str(self.cfg), "support-bundle", "--out", str(out), "--limit", "1"])
        with tarfile.open(out) as tf:
            lines = tf.extractfile("deliveries.jsonl").read().decode().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertIn("X-Relay-Event", json.loads(lines[0])["request"]["headers"])


if __name__ == "__main__":
    unittest.main()
