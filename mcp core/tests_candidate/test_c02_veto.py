import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import test_host_authority as authority


class Veto(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.key = Ed25519PrivateKey.generate()
        self.url = "https://example.invalid/"
        self.policy = dict(version=1, mode="live", seconds=30, expires="2099-01-01T00:00:00Z",
                           run_id="run", mission_id="mission", bank_id="fixture", requests=2,
                           response_bytes=10, total_bytes=20, seeds=[self.url],
                           approval_ref="c02-v1:"+self.key.public_key().public_bytes_raw().hex())
        self.host = authority.Host(self.policy, Path(tmp.name)/"audit.jsonl", 30)
        self.args = dict(bank_id="fixture", operation=authority.SEED, exact_url=self.url,
                         method="GET", request_bytes=0, max_response_bytes=10, deadline_seconds=2)

    def reserve(self):
        return self.host.handle("worker", "reserve", self.args)

    def test_local_limits_precede_veto(self):
        with patch.object(self.host, "_c02") as check:
            self.args["max_response_bytes"] = 11
            self.assertFalse(self.reserve())
            self.args.update(max_response_bytes=10, exact_url=self.url+"other")
            self.assertFalse(self.reserve())
            check.assert_not_called()

    def test_fresh_signature_for_each_dispatch(self):
        def answer(path, data, until):
            if not saved:
                saved.append(self.key.sign(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()))
            path.with_name("continue.sig").write_bytes(saved[0])
        saved = []
        with patch.object(authority, "publish", answer):
            self.assertTrue(self.reserve())
            self.assertFalse(self.reserve())
        self.assertEqual((self.host.requests, self.host.reserved, len(self.host.active)), (1, 10, 1))

    def test_unavailable_and_invalid(self):
        with patch.object(authority, "publish", side_effect=OSError):
            self.assertFalse(self.reserve())
        self.policy["approval_ref"] = "c02-v1:invalid"
        self.assertFalse(self.reserve())
        self.assertEqual((self.host.requests, self.host.reserved), (0, 0))

    def test_legacy(self):
        self.policy["approval_ref"] = "fixture-only"
        with patch.object(self.host, "_c02") as check:
            self.assertTrue(self.reserve())
            check.assert_not_called()
