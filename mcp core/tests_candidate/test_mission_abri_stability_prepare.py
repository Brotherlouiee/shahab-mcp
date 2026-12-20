"""Pure preparation regressions; no network or private historical evidence."""
from copy import deepcopy
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_abri_stability import EXPOSED_TOOLS, combine, tunnel_id, write


class StabilityPreparation(unittest.TestCase):
    def setUp(self):
        self.base = dict(schema_version=1, bank_id="example", bank_name="Example",
                         tool_prefix="example", official_domains=["bank.test"],
                         base_url="https://bank.test",
                         runtime={"state_dir":"state","evidence_dir":"evidence"},
                         source_routes={"services":["https://bank.test/one","https://bank.test/two"]},
                         category_routes={"services":["https://bank.test/one","https://bank.test/two"]},
                         selectors={"service_card":".card"}, read_contracts={})
        self.fragment = deepcopy(self.base)
        self.fragment.update(source_routes={"contact":["https://bank.test/contact"]},
                             category_routes={"contact":["https://bank.test/contact"]})
        self.fragment.pop("selectors")

    def test_all_shared_tools_are_exposed_to_agent(self):
        expected = {
            "sitemap", "categories", "list_pages", "read_page", "services",
            "service_details", "search", "documents", "read_document",
            "digital_systems", "contact", "branches", "news", "rss", "faq",
        }
        self.assertEqual(set(EXPOSED_TOOLS), expected)
        self.assertEqual(len(EXPOSED_TOOLS), 15)

    def test_combine_keeps_independent_service_routes_and_selectors(self):
        result = combine(self.base, [self.fragment])
        self.assertEqual(result["source_routes"]["services"],self.base["source_routes"]["services"])
        self.assertEqual(result["source_routes"]["contact"],self.fragment["source_routes"]["contact"])
        self.assertEqual(result["selectors"],self.base["selectors"])
        self.assertNotIn("contact",self.base["source_routes"])

    def test_conflicting_route_rejected(self):
        self.fragment["source_routes"]["services"] = ["https://bank.test/other"]
        with self.assertRaisesRegex(ValueError,"conflicting profile field"):
            combine(self.base,[self.fragment])

    def test_runtime_and_identity_conflicts_rejected(self):
        for key,value in (("runtime",{"state_dir":"other"}),("bank_id","other")):
            with self.subTest(key=key):
                fragment = dict(self.fragment, **{key:value})
                with self.assertRaises(ValueError):
                    combine(self.base,[fragment])

    def test_file_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"candidate.json"
            write(path,b"original")
            with self.assertRaises(FileExistsError):
                write(path,b"replacement")
            self.assertEqual(path.read_bytes(),b"original")

    def test_tunnel_conflict_rejected_without_printing_config(self):
        with tempfile.TemporaryDirectory() as d, patch.dict("os.environ",{},clear=True):
            path = Path(d)/"profile.yaml"
            path.write_text("tunnel_id: tunnel_"+"a"*32+"\nsecret: not-a-real-secret\n")
            ns = SimpleNamespace(tunnel_id=None,tunnel_config=path)
            self.assertEqual(tunnel_id(ns,Path(d),Path(d))[0],"tunnel_"+"a"*32)
            ns.tunnel_id="tunnel_"+"b"*32
            with self.assertRaisesRegex(ValueError,"ambiguous"):
                tunnel_id(ns,Path(d),Path(d))


if __name__ == "__main__":
    unittest.main()
