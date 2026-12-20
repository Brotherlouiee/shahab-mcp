"""Offline integrity checks for the one-time ABRI host input inventory."""
import json
from pathlib import Path
import tempfile
import unittest

from inspect_abri_history import inventory, sha


class AbriHistoryTests(unittest.TestCase):
    def test_only_accounted_pinned_history_not_current_draft(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            def make(name):
                folder = root / name
                folder.mkdir()
                def write(key,value):
                    (folder/key).write_text(json.dumps(value),encoding="utf-8")
                artifact = {"version":"0.2.7.dev15","wheel":"0"*64}
                write("bank.json",dict(bank_id="saman",source_routes={"services":["https://example.org"]},
                                       selectors={"service_card":".x"}))
                write("policy.json",dict(bank_id="saman",mode="live",profile_sha256=sha(folder/"bank.json")))
                write("get-session.json",dict(status="APPROVED",artifact=artifact,tools=["services"],
                                             inputs={"bank.json":sha(folder/"bank.json"),
                                                     "policy.json":sha(folder/"policy.json")}))
                (folder/"dispatch.started").write_text(sha(folder/"get-session.json"),encoding="ascii")
                (folder/"audit.jsonl").write_text("fixture",encoding="ascii")
                write("get-session-summary.json",dict(status="STDIO_CLOSED",artifact=artifact,
                    outstanding=0,host_failure=None,requests=1,decoded_bytes=7,audit_sha256=sha(folder/"audit.jsonl")))
                return folder
            make("manual-pr24-good")
            bad = make("manual-pr25-bad")
            (bad/"bank.json").write_text("{}",encoding="utf-8")
            make("abri-full-profiles-review-not-a-historical-run")
            out = inventory(root)
            self.assertEqual(len(out["historical_candidates"]),1)
            self.assertEqual(out["historical_candidates"][0]["bundle"],"manual-pr24-good")
            self.assertEqual(out["rejected_or_incomplete"],1)
            self.assertEqual(out["bank_network_calls"],0)
            self.assertFalse(out["deployment_changed"])
