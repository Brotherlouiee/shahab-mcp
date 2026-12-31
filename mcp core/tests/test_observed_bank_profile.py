
import hashlib
import json
import unittest
from shahab_mcp_core.profile import (
    BankProfile, SiteProfile, build_observed_bank_profile, validate_observed_bank_profile,
    _draft_json,
)
from shahab_mcp_core.parsers import entity_id


class ObservedBankProfileDraftTests(unittest.TestCase):
    def setUp(self):
        self.site = SiteProfile(
            site_id="example_bank", site_name="Example Bank",
            official_domains=["example.test"], base_url="https://example.test/",
            bank_profile_candidate=True,
        )
        self.rows = {}
        self.home = self.page("https://example.test/")
        self.branch = self.page("https://example.test/branches")

    def page(self, url, **kw):
        ident = entity_id(self.site.site_id, "page", url)
        self.rows[ident] = dict(page_id=ident, url=url, evidence_status="fetched",
                              content_source_url=url, content_source_sha256=hashlib.sha256(url.encode()).hexdigest(),
                              content_observed_at="2026-12-31T00:00:00+00:00",
                              actual_content_type="text/html", **kw)
        return ident

    def build(self, **kw):
        args = dict(tool_prefix="exbank", source_routes={"home":[self.home],"branches":[self.branch]},
                    category_routes={"locations":[self.branch]})
        args.update(kw)
        return build_observed_bank_profile(self.site, self.rows.get, **args)

    def test_existing_profile_roundtrip_and_provenance(self):
        draft = self.build()
        parsed = BankProfile.model_validate(draft["profile"])
        self.assertEqual(parsed.bank_id, self.site.site_id)
        self.assertEqual(parsed.source_routes["branches"], ["https://example.test/branches"])
        self.assertEqual(parsed.read_contracts, {})
        self.assertFalse(draft["network_authority"])
        self.assertEqual(draft["publication"], "draft_only")
        self.assertEqual(draft, validate_observed_bank_profile(self.site, self.rows.get, draft))
        expected = json.dumps(draft["profile"],ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
        self.assertEqual(draft["profile_sha256"],hashlib.sha256(expected).hexdigest())

    def test_unknown_unfetched_and_unreviewed_identity_rejected(self):
        with self.assertRaisesRegex(ValueError,"fetched_page_evidence_required"):
            self.build(source_routes={"home":[self.home],"branches":["unknown"]})
        self.rows[self.branch]["evidence_status"]="observed_link"
        with self.assertRaisesRegex(ValueError,"fetched_page_evidence_required"):
            self.build()
        self.site = self.site.model_copy(update={"bank_profile_candidate":False})
        with self.assertRaisesRegex(ValueError,"site_not_approved"):
            self.build()

    def test_scope_and_tampering_rejected(self):
        draft=self.build()
        draft["profile"]["source_routes"]["branches"]=["https://outside.test/branches"]
        with self.assertRaises(ValueError):
            validate_observed_bank_profile(self.site,self.rows.get,draft)
        self.rows[self.branch]["content_source_url"]="https://example.test/branches?token=never"
        with self.assertRaisesRegex(ValueError,"destination_outside_public_scope"):
            self.build()

    def test_revised_route_reuses_same_schema_not_authority(self):
        original=self.build()
        changed=self.build(source_routes={"home":[self.home],"contact":[self.branch]},category_routes={})
        self.assertNotEqual(original["profile_sha256"],changed["profile_sha256"])
        self.assertEqual(validate_observed_bank_profile(self.site,self.rows.get,changed),changed)
        self.assertFalse(changed["network_authority"])
        with self.assertRaisesRegex(ValueError,"duplicate_profile_draft_field"):
            _draft_json('{"home":[],"home":[]}')

    def test_actual_adapter_returns_artifact_and_validation_without_network(self):
        from pathlib import Path
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        from shahab_mcp_core.profile import LoadedSiteProfile

        rows=self.rows
        class RegistryView:
            def get(self, bucket, ident):
                assert bucket == "pages"
                return rows.get(ident)
        class NetworkForbidden:
            def __getattr__(self, name):
                if name in ("fetch", "get", "post"):
                    raise AssertionError("unexpected network dispatch")
                raise AttributeError(name)
        adapter=SiteDiscoveryAdapter(LoadedSiteProfile(self.site,Path("site.json"),Path(".")),
            client=NetworkForbidden(),registry=RegistryView(),authorization_provider=object())
        self.assertIn("draft_bank_profile",adapter.tool_names)
        draft=adapter.call("draft_bank_profile",{
            "tool_prefix":"exbank",
            "source_routes_json":json.dumps({"home":[self.home],"branches":[self.branch]})})
        self.assertEqual(draft.status,"ok")
        self.assertEqual(draft.sources,[])
        self.assertEqual(draft.coverage["network_dispatches"],0)
        valid=adapter.call("validate_bank_profile_draft",{"artifact_json":json.dumps(draft.data["artifact"])})
        self.assertEqual(valid.status,"ok")
        self.assertEqual(valid.data,draft.data)
        rejected=adapter.call("draft_bank_profile",{
            "tool_prefix":"exbank","source_routes_json":json.dumps({"home":["missing"]})})
        self.assertEqual(rejected.status,"partial")
        self.assertIn("fetched_page_evidence_required",rejected.data["issues"])
        general=SiteDiscoveryAdapter(LoadedSiteProfile(self.site.model_copy(update={"bank_profile_candidate":False}),
            Path("site.json"),Path(".")),client=NetworkForbidden(),registry=RegistryView(),authorization_provider=object())
        self.assertNotIn("draft_bank_profile",general.tool_names)

class DraftWireTests(unittest.IsolatedAsyncioTestCase):
    async def test_draft_tools_exposed_only_for_eligible_scope(self):
        import tempfile
        from pathlib import Path
        from mcp.client import Client
        from mcp.client._memory import InMemoryTransport
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        from shahab_mcp_core.profile import LoadedSiteProfile
        from shahab_mcp_core.registry import PublicRegistry
        from shahab_mcp_core.server import build_server

        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            site = SiteProfile(site_id="example_bank",site_name="Example Bank",
                official_domains=["example.test"],base_url="https://example.test/",bank_profile_candidate=True)
            loaded = LoadedSiteProfile(site,folder/"site.json",folder)
            registry=PublicRegistry(loaded)
            row=registry.put("pages","page",site.base_url,dict(evidence_status="fetched",
                content_source_url=site.base_url,content_source_sha256="a"*64,
                content_observed_at="2026-12-31T00:00:00+00:00",actual_content_type="text/html"),"page_id")
            adapter=SiteDiscoveryAdapter(loaded,client=object(),registry=registry,authorization_provider=object())
            async with Client(InMemoryTransport(build_server(loaded,adapter))) as client:
                names={t.name for t in (await client.list_tools()).tools}
                self.assertIn("example_bank_draft_bank_profile",names)
                self.assertIn("example_bank_validate_bank_profile_draft",names)
                r=await client.call_tool("example_bank_draft_bank_profile",{
                    "tool_prefix":"exbank","source_routes_json":json.dumps({"home":[row["page_id"]]})})
                self.assertFalse(r.is_error)
                self.assertEqual(r.structured_content["status"],"ok")
                self.assertFalse(r.structured_content["data"]["artifact"]["network_authority"])