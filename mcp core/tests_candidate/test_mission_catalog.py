"""Targeted mission routing tests; no network, SDK or live approval."""
import concurrent.futures
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mission_catalog import MissionCatalog, digest

def future(seconds=120):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()

class MissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / "mission.json"
        self.data = dict(version=1, mission_id="m1", expires=future(600),
            artifact=dict(version="0.2.7.dev13", wheel="a"*64, manifest="b"*64, lock="c"*64),
            budget=dict(actions=4, requests=12, decoded_bytes=12000, seconds=240),
            actions=[])
        self.policies = {}
        # Arbitrary synthetic identifiers, including a bank added after design.
        for i, bank, op, args in (
            (1,"alpha","branches",{"province":"P","city":"C"}),
            (2,"alpha","search",{"query":"public"}),
            (3,"beta","branches",{"city":"X"}),
            (4,"new_bank_927","services",{}),
        ):
            folder = self.root / f"run{i}"
            folder.mkdir()
            row = dict(action_id=f"a{i}", bundle=folder.name, approval="d"*64,
                       launcher_approval="e"*64, bank_id=bank, tool=bank+"_"+op,
                       arguments=args, run_id=f"run{i}", expires=future(),
                       requests=3, decoded_bytes=3000, seconds=60)
            self.data["actions"].append(row)
            self.policies[folder] = dict(
                mission_id="m1", run_id=row["run_id"], bank_id=bank,
                expires=row["expires"], requests=3,total_bytes=3000,seconds=60,
                reads=[dict(operation=op, filters=args.copy())])
        self.verifications = []
        self.write()

    def write(self):
        raw = json.dumps(self.data).encode()
        self.path.write_bytes(raw)
        self.pin = digest(raw)

    def verifier(self, bundle, artifact, ap, lp, *, execution):
        self.verifications.append(bundle)
        assert artifact == self.data["artifact"]
        assert ap == "d"*64 and lp == "e"*64 and execution is True
        assert not (bundle/"dispatch.started").exists()
        policy = self.policies[bundle]
        profile = SimpleNamespace(bank_id=policy["bank_id"],
                                  tool_prefix=policy["bank_id"])
        return policy, SimpleNamespace(profile=profile), {}

    def open(self):
        return MissionCatalog(self.path, self.pin, verify_bundle=self.verifier,
                              select_args=lambda rule: rule["filters"])

    def test_all_banks_and_two_operations_same_bank(self):
        c = self.open()
        self.assertEqual(len(c.discover()), 4)
        self.assertEqual(len(c.discover("alpha")), 2)
        self.assertEqual(len(c.discover("new_bank_927")), 1)
        self.assertFalse(list(self.root.glob("claimed-*")))
        for row in self.data["actions"]:
            a = c.claim(row["bank_id"],row["tool"],row["arguments"])
            self.assertEqual(a.action_id,row["action_id"])
        self.assertEqual(c.discover(), [])
        self.assertEqual(self.open().discover(), [])

    def test_reopen_preserves_remaining_actions_and_no_refund(self):
        c = self.open()
        c.claim("alpha","alpha_branches",{"city":"C","province":"P"})
        (self.root/"run1"/"dispatch.started").write_text("consumed")
        reopened = self.open()
        self.assertEqual(len(reopened.discover()),3)
        with self.assertRaises(ValueError):
            reopened.claim("alpha","alpha_branches",{"province":"P","city":"C"})
        self.assertEqual(reopened.claim("beta","beta_branches",{"city":"X"}).bank_id,"beta")
        self.assertEqual(len(self.open().discover()),2)

    def test_wrong_bank_wrong_arguments_and_unknown_tool_do_not_claim(self):
        c = self.open()
        for bank, tool, args in (
            ("unknown","alpha_branches",{"province":"P","city":"C"}),
            ("beta","alpha_branches",{"province":"P","city":"C"}),
            ("alpha","alpha_branches",{"province":"P","city":"bad"}),
            ("alpha","shell",{}),
        ):
            with self.subTest(bank=bank,tool=tool), self.assertRaises(ValueError):
                c.claim(bank,tool,args)
        self.assertFalse(list(self.root.glob("claimed-*")))

    def test_atomic_claim_two_catalogues(self):
        c,d = self.open(),self.open()
        def attempt(cat):
            try:
                cat.claim("beta","beta_branches",{"city":"X"})
                return True
            except (ValueError,FileExistsError):
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(attempt,[c,d])),[False,True])
        self.assertEqual(len(list(self.root.glob("claimed-*"))),1)

    def test_mission_budget_and_artifact_pin(self):
        self.data["budget"]["requests"]=11
        self.write()
        with self.assertRaises(ValueError):
            self.open()
        self.data["budget"]["requests"]=12
        self.write()
        c=self.open()
        self.data["artifact"]["wheel"]="0"*64
        self.write()
        with self.assertRaises(ValueError):
            c.discover()

    def test_consumed_action_not_refunded_to_budget(self):
        c=self.open()
        c.claim("beta","beta_branches",{"city":"X"})
        self.data["budget"]["requests"]=9
        self.write()
        with self.assertRaises(ValueError):
            self.open()

    def test_mutated_bundle_is_revalidated_before_claim(self):
        c=self.open()
        self.policies[self.root/"run3"]["bank_id"]="alpha"
        with self.assertRaises(ValueError):
            c.claim("beta","beta_branches",{"city":"X"})
        self.assertFalse(list(self.root.glob("claimed-*")))

    def test_invalid_path_or_duplicate_route_is_rejected(self):
        row=self.data["actions"][3]
        original=row["bundle"]
        row["bundle"]="../outside"
        self.write()
        with self.assertRaises(ValueError):
            self.open()
        row["bundle"]=original
        row.update(bank_id="alpha",tool="alpha_search",arguments={"query":"public"})
        self.write()
        with self.assertRaises(ValueError):
            self.open()

    def test_expiry_is_not_authority(self):
        self.data["actions"][0]["expires"]=future(-1)
        self.write()
        c=self.open()
        self.assertEqual(len(c.discover()),3)
        with self.assertRaises(ValueError):
            c.claim("alpha","alpha_branches",{"province":"P","city":"C"})
        self.data["expires"]=future(-1)
        self.write()
        with self.assertRaises(ValueError):
            self.open()

if __name__ == "__main__":
    unittest.main()
