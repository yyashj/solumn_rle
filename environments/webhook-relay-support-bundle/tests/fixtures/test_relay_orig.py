import json
import logging
import os
import re
import tempfile
import unittest
from pathlib import Path

from relay import config as config_mod, signing
from relay.dispatch import Dispatcher
from relay.redact import MASK, Redactor
from relay.store import Store

ROOT = Path(__file__).resolve().parent.parent


def temp_config(tmp: Path) -> Path:
    text = (ROOT / "config" / "relay.toml").read_text()
    text = re.sub(r'(?m)^log_file = .*$', f'log_file = "{tmp}/relay.log"', text)
    text = re.sub(r'(?m)^data_dir = .*$', f'data_dir = "{tmp}/var"', text)
    text = re.sub(r'(?m)^sink_dir = .*$', f'sink_dir = "{tmp}/sink"', text)
    path = tmp / "relay.toml"
    path.write_text(text)
    return path


class SigningTest(unittest.TestCase):
    def test_roundtrip(self):
        header = signing.sign("whsec_test", b'{"a":1}', 1000)
        self.assertEqual(signing.verify("whsec_test", b'{"a":1}', header, now=1000), 1000)

    def test_rejects_tampered_body(self):
        header = signing.sign("whsec_test", b'{"a":1}', 1000)
        with self.assertRaises(signing.SignatureError):
            signing.verify("whsec_test", b'{"a":2}', header, now=1000)


class RedactorTest(unittest.TestCase):
    def test_known_values_and_patterns(self):
        r = Redactor(["tok_abcdef123"])
        out = r.scrub("x tok_abcdef123 Bearer zzzzzzzzzz whsec_AAAAAAAAAAAA")
        self.assertNotIn("tok_abcdef123", out)
        self.assertNotIn("zzzzzzzzzz", out)
        self.assertNotIn("whsec_AAAAAAAAAAAA", out)
        self.assertEqual(out.count(MASK), 3)


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        os.environ["RELAY_TOKEN_LEDGER"] = "ldg_unit_test_token_1"
        self.cfg = config_mod.load(temp_config(self.tmp))
        self.store = Store(self.cfg.db_path)

    def tearDown(self):
        self.store.close()

    def test_retry_then_deliver(self):
        sink = self.cfg.sink_dir / "ledger"
        sink.mkdir(parents=True)
        (sink / "_behaviour.json").write_text(json.dumps({"fail_first": 1, "status": 502}))
        d = Dispatcher(self.cfg, self.store)
        event = json.loads((ROOT / "fixtures/events/01_payment_succeeded.json").read_text())
        self.store.add_event(event)
        d.fan_out(event, now=100)
        d.run_due(now=100)
        ledger = [r for r in self.store.recent() if r["destination"] == "ledger"][0]
        self.assertEqual(ledger["status"], "retrying")
        d.run_due(now=100 + self.cfg.backoff_base_seconds)
        ledger = [r for r in self.store.recent() if r["destination"] == "ledger"][0]
        self.assertEqual((ledger["status"], ledger["attempts"]), ("delivered", 2))
        sent = json.loads((sink / "0002.json").read_text())
        signing.verify(self.cfg.signing_secret, sent["body"].encode(), sent["headers"]["X-Relay-Signature"],
                       now=100 + self.cfg.backoff_base_seconds)


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    unittest.main()
