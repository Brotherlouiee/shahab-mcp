from __future__ import annotations
import copy
import unittest
from shahab_mcp_core.ordinary_browser_policy import validate_ordinary_browser_policy
from shahab_mcp_core.profile import SiteProfile

ROOT = "https://public.example.com/"
DOMAINS = {"public.example.com"}


def policy():
    return {
        "origin": ROOT.rstrip("/"), "initial_url": ROOT, "public_ip": "8.8.8.8",
        "approved_at": "2026-12-31T12:00:00+00:00", "expires_at": "2026-12-31T15:00:00+00:00",
        "navigation_rules": [{"path": "/", "allowed_query_names": []}, {"path": "/law", "allowed_query_names": ["id"]}],
        "resource_rules": [{"path": "/style.css", "allowed_query_names": [], "resource_types": ["Stylesheet"], "methods": ["GET"]}],
        "worker": {"image_id": "sha256:" + "a"*64, "chromium_sha256": "b"*64, "seccomp_sha256": "c"*64,
                   "uid": 10001, "gid": 10001, "memory_bytes": 10000000, "pids_limit": 64,
                   "cpu_nanos": 1000000000, "tmpfs_bytes": 1000000, "shm_bytes": 1000000},
        "wire_budget": {"total_bytes": 1000000, "per_connection_bytes": 100000},
    }


class OrdinaryPolicyTests(unittest.TestCase):
    def test_exact_policy_detached_and_profile_legacy_compatible(self):
        p=policy()
        detached=validate_ordinary_browser_policy(p,ROOT,DOMAINS)
        self.assertEqual(detached,p)
        self.assertIsNot(detached["worker"],p["worker"])
        prof=SiteProfile(site_id="legal",site_name="Legal",base_url=ROOT,official_domains=list(DOMAINS),ordinary_browser=p)
        self.assertEqual(prof.ordinary_browser,p)
        old=SiteProfile(site_id="legal",site_name="Legal",base_url=ROOT,official_domains=list(DOMAINS))
        self.assertNotIn("ordinary_browser",old.model_dump(mode="json"))

    def test_private_pins_wrong_origin_write_method_and_limits_fail_closed(self):
        mutations = [
            ("public_ip","10.0.0.1"), ("origin","https://attacker.example.org"),
            ("initial_url","https://public.example.com/other"),
            ("wire_budget",{"total_bytes":10,"per_connection_bytes":11}),
            ("resource_rules",[{"path":"/action","allowed_query_names":[],"resource_types":["XHR"],"methods":["POST"]}]),
            ("navigation_rules",[{"path":"/law","allowed_query_names":[]}]),
        ]
        for key,value in mutations:
            with self.subTest(key=key):
                p=policy();p[key]=value
                with self.assertRaisesRegex(ValueError,"ordinary_browser_policy_invalid"):
                    validate_ordinary_browser_policy(p,ROOT,DOMAINS)
        p=policy();p["worker"]["uid"]=0
        with self.assertRaises(ValueError):
            validate_ordinary_browser_policy(p,ROOT,DOMAINS)
        p=policy();p["cookie"]="untrusted"
        with self.assertRaises(ValueError):
            validate_ordinary_browser_policy(p,ROOT,DOMAINS)


class HostOrdinaryBrowserLedgerTests(unittest.TestCase):
    """No source request: real existing Host ledger, trusted fixture scope only."""
    def setUp(self):
        import tempfile
        import hashlib
        import json
        from datetime import datetime, timezone, timedelta
        from types import SimpleNamespace
        from pathlib import Path
        from scripts import test_host_authority as h
        self.h=h
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.scope=policy()
        now=datetime.now(timezone.utc)
        self.scope["approved_at"]=(now-timedelta(seconds=30)).isoformat()
        self.scope["expires_at"]=(now+timedelta(seconds=180)).isoformat()
        p=dict(version=1,mode="live",bank_id="legal",run_id="ordinary-fixture",seconds=60,expires=(now+timedelta(seconds=300)).isoformat(),
               discovery_scope={"ordinary_browser":self.scope},response_bytes=4096,total_bytes=8192,requests=2,seeds=[ROOT])
        self.host=h.Host(p,Path(self.tmp.name)/"audit.jsonl",60,loaded=SimpleNamespace(profile=SimpleNamespace(ordinary_browser=self.scope)))
        self.owner="fixture";self.context="context"
        self.digest=hashlib.sha256(json.dumps(self.scope,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        self.assertFalse(self.host.bind_ordinary_browser(owner=self.owner,context_id=self.context,verified_scope_sha256="0"*64,isolation_proof_sha256="a"*64))
        self.assertTrue(self.host.bind_ordinary_browser(owner=self.owner,context_id=self.context,verified_scope_sha256=self.digest,isolation_proof_sha256="a"*64))

    def reserve(self,rid,url=ROOT):
        return self.host.handle(self.owner,"reserve",dict(bank_id="legal",operation=self.h.SEED,exact_url=url,method="GET",request_bytes=0,max_response_bytes=4096,deadline_seconds=10),catalog_context=("site_ordinary_browser","legal",self.context,rid))

    def prepare(self,rid,url=ROOT,resource_type="Document"):
        return self.host.prepare_ordinary_browser_request(owner=self.owner,context_id=self.context,request_id=rid,url=url,verb="GET",resource_type=resource_type)

    def test_no_unprepared_document_no_unapproved_click_and_shared_budget(self):
        self.assertFalse(self.reserve("unprepared"))
        self.assertFalse(self.prepare("document",ROOT+"law?id=2"))
        self.assertTrue(self.prepare("root")); self.assertFalse(self.prepare("root"))
        token=self.reserve("root"); self.assertIsInstance(token,str)
        self.assertEqual((self.host.requests,self.host.reserved,self.host.used),(1,4096,0))
        self.assertFalse(self.reserve("root"))
        self.assertTrue(self.host.handle(self.owner,"record",{"token":token,"count":98}))
        self.assertTrue(self.host.handle(self.owner,"settle",{"token":token,"response_bytes":98,"outcome":"response"}))
        self.assertEqual((self.host.requests,self.host.reserved,self.host.used),(1,0,98))
        self.assertTrue(self.prepare("unused",ROOT+"style.css","Stylesheet"))
        self.assertTrue(self.host.cancel_ordinary_browser_request(owner=self.owner,context_id=self.context,request_id="unused"))
        self.assertFalse(self.prepare("unused",ROOT+"style.css","Stylesheet"))
        self.assertTrue(self.host.close_ordinary_browser_binding(owner=self.owner))

    def test_wire_reserved_independently_and_close_fails_unsettled(self):
        self.assertTrue(self.prepare("root")); self.assertTrue(self.reserve("root"))
        kwargs=dict(owner=self.owner,context_id=self.context,request_id="root",host="public.example.com",public_ip="8.8.8.8",max_wire_bytes=100000)
        self.assertIsNone(self.host.reserve_ordinary_wire(**dict(kwargs,public_ip="10.0.0.1")))
        token=self.host.reserve_ordinary_wire(**kwargs);self.assertIsInstance(token,str)
        self.assertEqual(self.host.requests,1); self.assertEqual(self.host.reserved,4096)
        self.assertTrue(self.host.record_ordinary_wire_peer(owner=self.owner,context_id=self.context,token=token,public_ip="8.8.8.8"))
        self.assertTrue(self.host.settle_ordinary_wire(owner=self.owner,context_id=self.context,token=token,sent=100,received=200,outcome="complete"))
        self.assertEqual(self.host.ordinary_browser_bindings[self.owner]["wire_used"],300)
        self.assertFalse(self.host.close_ordinary_browser_binding(owner=self.owner))
        self.assertEqual(self.host.failure,"ordinary_browser_unresolved")


class NativeGuardCompilerTests(unittest.TestCase):
    @staticmethod
    def digest(scope):
        import hashlib,json
        return hashlib.sha256(json.dumps(scope,sort_keys=True,separators=(",",":")).encode()).hexdigest()

    def test_exact_scope_native_default_deny_and_no_cookie_permission(self):
        import json,re
        from shahab_mcp_core.ordinary_browser_native_guard import compile_native_guard, verify_native_guard_report, GUARD_EXTENSION_ID
        p=policy();plan=compile_native_guard(p,verified_scope_sha256=self.digest(p));rules=json.loads(plan.rules_bytes)
        self.assertEqual(json.loads(plan.manifest_bytes)["permissions"],["declarativeNetRequest"])
        self.assertEqual([x["action"]["type"] for x in rules[:2]],["block","block"])
        self.assertEqual(rules[0]["condition"]["resourceTypes"],["main_frame"])
        self.assertEqual(rules[1]["condition"]["excludedResourceTypes"],["main_frame"])
        allowed=[x["condition"] for x in rules[2:]]
        self.assertTrue(all(set(x["requestMethods"])<={"get","options"} for x in allowed))
        self.assertFalse(any(set(x["resourceTypes"]) & {"websocket","webtransport","ping","other"} for x in allowed))
        law=next(x for x in allowed if re.fullmatch(x["regexFilter"],ROOT+"law?id=42"))
        self.assertIsNone(re.fullmatch(law["regexFilter"],ROOT+"law?private=42"))
        self.assertIsNone(re.fullmatch(law["regexFilter"],"https://other.example.com/law?id=42"))
        self.assertIsNone(re.fullmatch(law["regexFilter"],ROOT+"lawful?id=42"))
        report={"id":GUARD_EXTENSION_ID,"enabled":["signed_context"],"digest":plan.rules_sha256}
        self.assertTrue(verify_native_guard_report(plan,json.dumps(report)))
        self.assertFalse(verify_native_guard_report(plan,json.dumps(dict(report,digest="0"*64))))
        with self.assertRaises(ValueError):compile_native_guard(p,verified_scope_sha256="0"*64)
        p["resource_rules"][0]["resource_types"]=["Other"]
        with self.assertRaises(ValueError):compile_native_guard(p,verified_scope_sha256=self.digest(p))


class OrdinaryDomProjectionTests(unittest.TestCase):
    def test_visible_public_projection_and_query_session_redaction(self):
        from shahab_mcp_core.ordinary_browser_projection import project_initial_public_dom
        obs=dict(url=ROOT,title="قانون",text="متن عمومی token=secretvalue public.example.com",anchors=[{"href":ROOT+"law?id=secretvalue","label":"قانون بانک مرکزی"}],challenge=False)
        p=project_initial_public_dom(obs,expected_url=ROOT,ceiling=4096)
        self.assertEqual(p.data["visible_link_labels"],["قانون بانک مرکزی"])
        self.assertNotIn("secretvalue",str(p.data))
        self.assertNotIn(ROOT,str(p.data))
        self.assertEqual(p.data["visible_link_count"],1)
        with self.assertRaises(ValueError):project_initial_public_dom(dict(obs,challenge=True),expected_url=ROOT,ceiling=4096)
        with self.assertRaises(ValueError):project_initial_public_dom(obs,expected_url=ROOT,ceiling=10)
        self.assertIsNone(project_initial_public_dom(dict(obs,text="در حال انتقال به وب سایت",anchors=[]),expected_url=ROOT,ceiling=4096))


    def test_noncontent_classification_never_exposes_body_or_confers_projection(self):
        from shahab_mcp_core.ordinary_browser_projection import classify_initial_public_dom
        base=dict(url=ROOT,title="",text="",anchors=[],challenge=False)
        for obs,kind in (
            (base,"empty"),
            (dict(base,title="transferring to the website",text="please wait"),"intermediary"),
            (dict(base,text="some visible public text"),"no_discovery_links"),
            (dict(base,challenge=True),"interactive_blocked"),
            (dict(base,text="verify that you are human"),"interactive_blocked"),
        ):
            self.assertEqual(classify_initial_public_dom(obs,expected_url=ROOT,ceiling=4096),(kind,None))
        # Ordinary text containing a marker and a real discovery link remains
        # subject to normal projection validation, not a transfer-page claim.
        content=dict(base,text="checking your browser: public help article",anchors=[{"href":ROOT+"help","label":"Help"}])
        kind,projection=classify_initial_public_dom(content,expected_url=ROOT,ceiling=4096)
        self.assertEqual(kind,"projected");self.assertIsNotNone(projection)
