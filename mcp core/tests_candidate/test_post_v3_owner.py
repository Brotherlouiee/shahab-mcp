"""U12. Synthetic approval is scoped to an ephemeral, non-resolving fixture."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from test_read_flow import fixture, write, host
from test_r01_launcher import artifact
from r01_fixture import configure
import run_post_candidate as launcher


class OwnerTests(unittest.IsolatedAsyncioTestCase):
    async def test_ready_offline(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pins = artifact()
            policy, plan, _, path, profile = fixture(root,core=pins["wheel"])
            rule = configure(policy,"json","single")
            def reserved(obj):
                return json.loads(json.dumps(obj).replace("alpha.example.test","fixture.invalid"))
            write(profile,reserved(json.loads(profile.read_text())))
            policy["profile_sha256"] = host.digest(profile)
            for obj in (policy,plan):
                obj.update(bank_sha256=host.digest(launcher.HERE),approval_ref="offline-unit-test")
            rule["evidence"]="offline-unit-test-only"
            plan.update(authorization_ref=policy["approval_ref"], read_only_ref=rule["evidence"])
            policy["plan_sha256"]=host.digest(write(path,plan))
            policy = reserved(policy)
            policy_path = write(root/"policy.json",policy)
            approval_path = write(root/"approval.json",dict(status="APPROVED",
                purpose="candidate-public-read",artifact=pins,authorization_ref=policy["approval_ref"],
                policy_sha256=host.digest(policy_path),runner_sha256=host.digest(launcher.HERE)))
            pin = host.digest(approval_path)
            async def ready(digest):
                return await launcher.run(root,root,policy,pins,live=True,ready=True,approval_pin=digest)
            with patch("socket.getaddrinfo",side_effect=AssertionError("DNS attempted")), patch(
                    "socket.socket.connect",side_effect=AssertionError("connection attempted")), patch.object(
                        host,"Host",side_effect=AssertionError("dispatch attempted")):
                with self.assertRaises(ValueError):
                    await ready("0"*64)
                self.assertEqual((await ready(pin))["status"],"READY_FOR_APPROVED_LIVE")
                self.assertFalse((root/"dispatch.started").exists())
                launcher.mark_dispatch(root,pin)
                with self.assertRaises(FileExistsError):
                    launcher.mark_dispatch(root,"0"*64)
                with self.assertRaises(ValueError):
                    await ready(pin)
                self.assertEqual((root/"dispatch.started").read_text(),pin)

    def test_durable_binding_cannot_be_added_or_changed_after_approval(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            pins=artifact()
            policy=dict(approval_ref="owner-independent-durable")
            write(root/"policy.json",policy)
            common=dict(status="APPROVED",purpose="candidate-public-read",artifact=pins,
                authorization_ref=policy["approval_ref"],policy_sha256=host.digest(root/"policy.json"),
                runner_sha256=host.digest(launcher.HERE))
            approval=write(root/"approval.json",common)
            self.assertEqual(launcher.approved(root,host.digest(approval),pins),policy)
            binding=write(root/"durable.json",dict(binding={"session":"session-one"},delivery_limit=50))
            with self.assertRaises(ValueError):
                launcher.approved(root,host.digest(approval),pins)
            approval=write(root/"approval.json",dict(common,durable_sha256=host.digest(binding)))
            pin=host.digest(approval)
            self.assertEqual(launcher.approved(root,pin,pins),policy)
            write(binding,dict(binding={"session":"session-two"},delivery_limit=50))
            with self.assertRaises(ValueError):
                launcher.approved(root,pin,pins)

    def test_partial(self):
        for status in ("ok","partial","not_found","error"):
            rows = [] if status=="not_found" else [{"name":"one"}]
            data = dict(status=status,data=dict(items=rows),freshness="fixture",
                        sources=[{"status_code":206}],warnings=["incomplete_read"] if status=="partial" else [])
            receipt = dict(requests=1,records=len(rows),receipts=[["req","res"]])
            with self.subTest(status=status):
                if status=="error":
                    with self.assertRaises(ValueError):
                        launcher.owner_result(data,receipt)
                    continue
                result=launcher.owner_result(data,receipt)
                self.assertEqual((result["technical"],result["complete"]),(status,status!="partial"))
                self.assertEqual(result["warnings"],data["warnings"])
                with self.assertRaises(ValueError):
                    launcher.owner_result(data,dict(receipt,receipts=[]))
