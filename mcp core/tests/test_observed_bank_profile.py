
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

class LiveTopologyRegressionTests(unittest.TestCase):
    def test_reobserved_navigation_and_assets_keep_fetched_provenance(self):
        """Offline regression for R76: reciprocal navigation and asset references."""
        import tempfile
        from pathlib import Path
        import httpx
        from shahab_mcp_core.profile import RuntimeConfig, LoadedSiteProfile
        from shahab_mcp_core.source import SourceClient
        from shahab_mcp_core.discovery import SiteDiscoveryAdapter
        from shahab_mcp_core.registry import PublicRegistry

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            site = SiteProfile(site_id="example_bank", site_name="Example Bank",
                official_domains=["example.test"], base_url="https://example.test/",
                bank_profile_candidate=True, runtime=RuntimeConfig(evidence_dir="evidence",
                    state_dir="state", cache_ttl_seconds=0))
            loaded = LoadedSiteProfile(site,root/"site.json",root)
            calls=[]
            contents={
                "/": b'<html><title>Home</title><main><a href="/branches">Branches</a><a href="/loans">Loans</a><script src="/bundle.js"></script></main></html>',
                "/branches": b'<html><title>Branch directory</title><main><a href="/">Home</a><a href="/loans">Loans</a><p>Branch evidence</p></main></html>',
                "/loans": b'<html><title>Loan products</title><main><a href="/">Home</a><a href="/branches">Branches</a><script src="/bundle.js"></script><p>Loan evidence</p></main></html>',
                "/bundle.js": b'const data = "public";',
            }
            def dispatch(req):
                calls.append(req.url.path)
                mime="application/javascript" if req.url.path.endswith(".js") else "text/html"
                return httpx.Response(200,headers={"content-type":mime},content=contents[req.url.path])
            class Provider:
                def reserve_dispatch(self, **kw): return "reserved"
                def record_response_bytes(self, reservation, count): return True
                def settle_dispatch(self, reservation, **kw): pass
                def authorize_redirect(self, **kw): return False
                def authorize_cache(self, **kw): return False
                def authorize_replay(self, **kw): return False
            client=SourceClient(loaded,transport=httpx.MockTransport(dispatch))
            self.addCleanup(client.close)
            adapter=SiteDiscoveryAdapter(loaded,client=client,authorization_provider=Provider())
            home=adapter.call("open_site",{})
            self.assertEqual(home.status,"ok")
            get_id=lambda path: next(x["page_id"] for x in home.data["links"] if x.get("url")=="https://example.test"+path)
            home_id=home.data["page_id"]
            branches_id,loans_id,bundle_id=(get_id(x) for x in ("/branches","/loans","/bundle.js"))
            home_witness=adapter.registry.get("pages",home_id).copy()
            branches=adapter.call("read_page",{"page_id":branches_id})
            first_branch_witness=adapter.registry.get("pages",branches_id).copy()
            bundle=adapter.call("read_page",{"page_id":bundle_id})
            first_bundle_witness=adapter.registry.get("pages",bundle_id).copy()
            loans=adapter.call("read_page",{"page_id":loans_id})
            self.assertEqual([home.status,branches.status,loans.status],["ok"]*3)
            self.assertEqual(bundle.status,"partial")
            restored=PublicRegistry(loaded)
            for pid,expected in ((home_id,home_witness),(branches_id,first_branch_witness),(bundle_id,first_bundle_witness)):
                self.assertEqual(restored.get("pages",pid),expected)
                self.assertEqual(restored.get("pages",pid)["evidence_status"],"fetched")
            draft=adapter.call("draft_bank_profile",{"tool_prefix":"exbank","source_routes_json":
                json.dumps({"home":[home_id],"branches":[branches_id],"services":[loans_id]})})
            self.assertEqual(draft.status,"ok",draft.model_dump())
            valid=adapter.call("validate_bank_profile_draft",{"artifact_json":json.dumps(draft.data["artifact"])})
            self.assertEqual(valid.status,"ok")
            self.assertEqual(valid.data,draft.data)
            self.assertEqual(calls,["/","/branches","/bundle.js","/loans"])
