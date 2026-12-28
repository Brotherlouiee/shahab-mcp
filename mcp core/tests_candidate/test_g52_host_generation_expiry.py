"""G52 regression: real Host clocks and mailbox lifecycle; no bank acceptance."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import time
import unittest

from test_host_authority import Host, expiry


class GenerationExpiryTests(unittest.TestCase):
    def make_host(self, root, *, version=1, seconds=0.25, absolute_seconds=30):
        policy = dict(version=version, seconds=seconds, expires=(
            datetime.now(timezone.utc) + timedelta(seconds=absolute_seconds)
        ).isoformat(), run_id="g52-regression", requests=10, total_bytes=4096)
        return Host(policy, root/"audit.jsonl", seconds)

    def test_expired_admission_still_denied(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                self.make_host(Path(td), absolute_seconds=-1)

    def test_monotonic_idle_lease_retires_without_failure(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            host = self.make_host(root)
            host.channel()
            self.assertTrue(host.stopped.wait(3))
            self.assertEqual(host.remaining(), 0)
            self.assertTrue(host.expired_idle)
            self.assertIsNone(host.failure)
            host.close()
            events = [json.loads(line) for line in (root/"audit.jsonl").read_text().splitlines()]
            self.assertIn("generation_expired_idle", [e["event"] for e in events])
            self.assertEqual(events[-1]["event"],"closed")
            self.assertEqual(events[-1]["unsettled"],0)
            self.assertIsNone(events[-1]["failure"])

    def test_absolute_idle_lease_retires_without_failure(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            host = self.make_host(root, seconds=30, absolute_seconds=0.5)
            host.channel()
            self.assertTrue(host.stopped.wait(3))
            self.assertEqual(host.remaining(),0)
            self.assertTrue(host.expired_idle)
            self.assertIsNone(host.failure)
            # Monotonic and wall clocks may differ by a Windows scheduler tick.
            # Admission must reject after the actual absolute expiry, not before.
            wall = datetime.fromisoformat(host.p["expires"]).timestamp()
            deadline = time.monotonic() + 2
            while time.time() < wall and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertGreaterEqual(time.time(), wall)
            with self.assertRaises(ValueError):
                expiry(host.p["expires"])
            host.close()

    def test_expiry_with_outstanding_reservation_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            host = self.make_host(Path(td), absolute_seconds=0.5, seconds=30)
            host.active["receipt"] = {"owner":"fixture","limit":1024,"left":1024}
            host.reserved = 1024
            host.channel()
            self.assertTrue(host.stopped.wait(3))
            self.assertFalse(host.expired_idle)
            self.assertIsNotNone(host.failure)
            self.assertEqual(host.reserved,1024)
            self.assertIsNotNone(host.ipc_state)
            host.close()
            self.assertEqual(host.reserved,1024)

    def test_pending_grant_cannot_be_retired_as_clean(self):
        with tempfile.TemporaryDirectory() as td:
            host = self.make_host(Path(td))
            host.pending["fixture"] = ("read_source","https://example.org", "GET",0,1024,0)
            host.channel()
            self.assertTrue(host.stopped.wait(3))
            self.assertFalse(host.expired_idle)
            self.assertIsNotNone(host.failure)
            host.close()

    def test_unconsumed_mailbox_response_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            host = self.make_host(Path(td), seconds=0.5)
            path = host.channel()
            (path/"response.json").write_text('{"seq":1,"value":true}',encoding="utf-8")
            self.assertTrue(host.stopped.wait(3))
            self.assertFalse(host.expired_idle)
            self.assertIsNotNone(host.failure)
            host.close()

    def test_non_get_host_not_reclassified(self):
        with tempfile.TemporaryDirectory() as td:
            host = self.make_host(Path(td), version=2)
            host.channel()
            self.assertTrue(host.stopped.wait(3))
            self.assertFalse(host.expired_idle)
            self.assertIsNotNone(host.failure)
            host.close()


if __name__ == "__main__":
    unittest.main()
