"""Real SDK, existing Host and contained GET Worker; strictly synthetic transport.

No test sends network requests. Fixture responses exercise the live-path
accounting, but are not evidence of real HTTP/TLS or bank acceptance.
"""
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"tests_candidate")]
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from test_r01_launcher import artifact
from test_mission_offline_development import fixture
from mission_catalog import digest
import public_get_session as get
from shahab_mcp_core.source import SourceClient

def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False),encoding="utf8")
    return path

def bundle(folder,bank,prefix,*,tools=None,wrong_parent=False,fresh_parent=False):
    folder.mkdir()
    data=fixture(bank,prefix)
    # Reserved documentation domain, never a network target in tests.
    data=json.loads(json.dumps(data).replace(".example.test",".example.org"))
    profile=data["profile"]
    profile["runtime"].update(cache_ttl_seconds=0,max_redirects=0)
    path=write(folder/"bank.json",profile)
    pins=artifact()
    expires=(datetime.now(timezone.utc)+timedelta(seconds=300)).isoformat()
    plan=dict(run_id="run-"+bank,mission_id="get-fixture",approval_ref="synthetic-test-review",
              module="public_get_session",bank_sha256=get.authority.digest(get.HERE),
              mode="live",status="APPROVED",core_wheel={"sha256":pins["wheel"]},
              deadline_seconds=60)
    pp=write(folder/"plan.json",plan)
    base=profile["base_url"].rstrip("/")
    fixtures={f["url"]:f for f in data["fixtures"]}
    seeds=sorted({SourceClient.canonical_url(u) for routes in
                  (profile["source_routes"],profile["category_routes"]) for urls in routes.values() for u in urls})
    catalog=[]
    for parent,target in (("/services","/loan"),("/documents","/terms.csv")):
        sha=digest(fixtures[base+parent]["body"].encode())
        catalog.append(dict(operation="read_source",method="GET",url=base+target,
            parent=base+parent,parent_sha256="0"*64 if wrong_parent else sha,
            ref="fixture-observation",expires=expires,max_bytes=65536))
        if fresh_parent:
            del catalog[-1]["parent_sha256"]
            catalog[-1]["parent_evidence"]="same_session"
    policy={k:v for k,v in plan.items() if k not in ("core_wheel","deadline_seconds")}
    policy.update(version=1,bank_id=bank,profile_sha256=get.authority.digest(path),
        plan_sha256=get.authority.digest(pp),core_sha256=pins["wheel"],
        launcher_sha256=get.authority.digest(get.authority.__file__),units="dispatch/decoded_bytes/seconds",
        domains=profile["official_domains"],requests=30,total_bytes=2_000_000,
        response_bytes=65536,seconds=60,expires=expires,seeds=seeds,
        reads=[],redirects=[],cache=[],replay=[],catalog_reads=catalog)
    write(folder/"policy.json",policy)
    doc=dict(version=1,status="APPROVED",purpose="local-public-get-session",
        bundle_path=str(folder),artifact=pins,code=get.code_pins(),
        inputs={n:get.authority.digest(folder/n) for n in ("bank.json","plan.json","policy.json")},
        authorization_ref=plan["approval_ref"],tools=tools or sorted(get.STANDARD),
        max_calls=40,expires=expires)
    ap=write(folder/"get-session.json",doc)
    return get.authority.digest(ap)

DRIVER=r"""
import sys
from pathlib import Path
sys.path[:0]=sys.argv[1:3]
del sys.argv[1:3]
import public_get_session as get
get.WORKER_ENTRY=r'''
import sys,json,socket
from pathlib import Path
scripts,folder,mailbox,pins=sys.argv[1:]
sys.path[:0]=[scripts,str(Path(scripts).parent/"tests_candidate")]
def deny(event,args):
    if (event=="socket.connect" and args[1][0] in ("127.0.0.1","::1")
            and sys._getframe(1).f_code is socket._fallback_socketpair.__code__):
        return
    if event in ("socket.connect","socket.getaddrinfo","socket.sendto","socket.gethostbyname"):
        raise PermissionError("synthetic GET: network denied")
sys.addaudithook(deny)
import httpx
from public_get_session import worker
from test_mission_offline_development import fixture
p=json.loads((Path(folder)/"bank.json").read_bytes())
data=json.loads(json.dumps(fixture(p["bank_id"],p["tool_prefix"])).replace(".example.test",".example.org"))
rows={f["url"]:f for f in data["fixtures"]}
def respond(req):
    assert req.method=="GET" and str(req.url) in rows
    f=rows[str(req.url)]
    return httpx.Response(200,content=f["body"].encode(),headers={"content-type":f["content_type"]})
worker(Path(folder),Path(mailbox),json.loads(pins),transport=httpx.MockTransport(respond))
'''
raise SystemExit(get.main())
"""

def params(folder,pin,*,changed_parent=False):
    driver=DRIVER
    if changed_parent:
        old='return httpx.Response(200,content=f["body"].encode(),headers={"content-type":f["content_type"]})'
        assert driver.count(old)==1
        driver=driver.replace(old,'body=f["body"]+("<!-- fresh changed page -->" if str(req.url).endswith("/services") else "")\n    return httpx.Response(200,content=body.encode(),headers={"content-type":f["content_type"]})')
    return StdioServerParameters(command=sys.executable,args=[
        "-I","-B","-c",driver,str(ROOT/"scripts"),str(ROOT/"tests_candidate"),
        "--bundle",str(folder),"--approval-sha256",pin],cwd=str(ROOT))

class PublicGETTests(unittest.TestCase):
    def test_two_banks_full_get_sequence(self):
        async def execute(folder,pin,bank,prefix):
            doc,policy,_,_=get.reviewed_session(folder,pin)
            self.assertFalse((folder/"dispatch.started").exists())
            async with Client(params(folder,pin),read_timeout_seconds=30) as c:
                inventory=(await c.list_tools()).tools
                self.assertEqual({t.name for t in inventory},{prefix+"_"+n for n in get.STANDARD})
                self.assertEqual((folder/"dispatch.started").read_text(),pin)
                if (folder/"audit.jsonl").exists():
                    self.assertNotIn('"event": "reserved"',(folder/"audit.jsonl").read_text())
                called=set()
                async def op(name,args=None,*,allowed=("ok","partial","not_found","not_supported")):
                    called.add(name)
                    r=(await c.call_tool(prefix+"_"+name,args or {})).structured_content
                    self.assertIn(r["status"],allowed,(name,r))
                    return r
                services=await op("services")
                sid=services["data"]["items"][0]["service_id"]
                details=await op("service_details",{"service_id":sid},allowed=("ok","partial"))
                self.assertIn(bank,details["data"]["text"])
                categories=await op("categories")
                cat=next(x["category_id"] for x in categories["data"]["items"] if x.get("category_id") and
                         x.get("source_url")=="https://"+bank+".example.org/services")
                pages=await op("list_pages",{"category_id":cat})
                page=pages["data"]["items"][0]["page_id"]
                await op("read_page",{"page_id":page},allowed=("ok","partial"))
                await op("sitemap")
                await op("search",{"query":"Loan"})
                docs=await op("documents")
                await op("read_document",{"document_id":docs["data"]["items"][0]["document_id"]},
                         allowed=("ok",))
                await op("digital_systems")
                await op("contact")
                self.assertTrue((await op("branches"))["data"]["items"])
                self.assertTrue((await op("news"))["data"]["items"])
                feeds=await op("rss")
                await op("rss",{"feed_id":feeds["data"]["items"][0]["feed_id"]})
                self.assertTrue((await op("faq"))["data"]["items"])
                self.assertEqual(called,get.STANDARD)
                denied=await op("read_page",{"reference_id":"unobserved"},allowed=("blocked",))
                self.assertEqual(denied["sources"],[])
            import time
            deadline=time.monotonic()+5
            while not (folder/"get-session-summary.json").exists() and time.monotonic()<deadline:
                await asyncio.sleep(.05)
            summary=json.loads((folder/"get-session-summary.json").read_bytes())
            audit=(folder/"audit.jsonl").read_bytes()
            events=[json.loads(l) for l in audit.splitlines()]
            reserved=[e for e in events if e["event"]=="reserved"]
            self.assertEqual(summary["status"],"STDIO_CLOSED")
            self.assertEqual(summary["requests"],11)
            self.assertEqual(summary["outstanding"],0)
            self.assertEqual(summary["audit_sha256"],digest(audit))
            self.assertEqual(summary["acceptance"],"NOT_EVALUATED")
            self.assertEqual(len(reserved),summary["requests"])
            self.assertTrue(all(r["method"]=="GET" for r in reserved))
            self.assertEqual(sum(e["event"]=="settled" for e in events),len(reserved))
            self.assertEqual(sum(e["count"] for e in events if e["event"]=="bytes"),summary["decoded_bytes"])
            self.assertTrue((folder/"state"/"public-catalog.json").exists())
            with self.assertRaises(ValueError):
                get.reviewed_session(folder,pin)
        with tempfile.TemporaryDirectory() as td:
            for bank,prefix in (("alpha","alpha"),("newbank927","newbank")):
                folder=Path(td).resolve()/bank
                pin=bundle(folder,bank,prefix)
                asyncio.run(execute(folder,pin,bank,prefix))

    def test_wrong_approval_copy_and_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            folder=root/"alpha"
            pin=bundle(folder,"alpha","alpha")
            for invalid in ("0"*64,"not-a-hash"):
                with self.assertRaises(ValueError):
                    get.reviewed_session(folder,invalid)
            copied=root/"copy"
            shutil.copytree(folder,copied)
            with self.assertRaises(ValueError):
                get.reviewed_session(copied,pin)
            p=folder/"bank.json"
            p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaises(ValueError):
                get.reviewed_session(folder,pin)
            self.assertFalse((folder/"dispatch.started").exists())

    def test_catalog_witness_and_tool_scope_fail_closed(self):
        async def execute(folder,pin):
            async with Client(params(folder,pin),read_timeout_seconds=30) as c:
                r=(await c.call_tool("alpha_services",{})).structured_content
                sid=r["data"]["items"][0]["service_id"]
                r=(await c.call_tool("alpha_service_details",{"service_id":sid})).structured_content
                self.assertIn(r["status"],("blocked","error"))
                r=(await c.call_tool("alpha_contact",{})).structured_content
                self.assertEqual(r["status"],"blocked")
            import time
            deadline=time.monotonic()+5
            while not (folder/"get-session-summary.json").exists() and time.monotonic()<deadline:
                await asyncio.sleep(.05)
            events=[json.loads(l) for l in (folder/"audit.jsonl").read_bytes().splitlines()]
            self.assertEqual(sum(e["event"]=="reserved" for e in events),1)
            self.assertTrue(any(e["event"]=="denied" for e in events))
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td).resolve()/"alpha"
            pin=bundle(folder,"alpha","alpha",tools=["services","service_details"],wrong_parent=True)
            asyncio.run(execute(folder,pin))

    def test_fresh_parent_changed_bytes_actual_sdk(self):
        async def execute(folder,pin,bank,prefix):
            async with Client(params(folder,pin,changed_parent=True),read_timeout_seconds=30) as c:
                # The ID must be observed in this session, not supplied by an earlier run.
                denied=(await c.call_tool(prefix+"_service_details",{"service_id":"unobserved"})).structured_content
                self.assertIn(denied["status"],("not_found","blocked"))
                services=(await c.call_tool(prefix+"_services",{})).structured_content
                self.assertEqual(services["status"],"ok")
                row=services["data"]["items"][0]
                parent_sha=services["sources"][0]["sha256"]
                raw=(folder/"evidence"/"raw"/(parent_sha+".body")).read_bytes()
                self.assertTrue(raw.endswith(b"<!-- fresh changed page -->"))
                details=(await c.call_tool(prefix+"_service_details",{"service_id":row["service_id"]})).structured_content
                self.assertIn(details["status"],("ok","partial"),details)
                self.assertIn(bank,details["data"]["text"])
            import time
            deadline=time.monotonic()+5
            while not (folder/"get-session-summary.json").exists() and time.monotonic()<deadline:
                await asyncio.sleep(.05)
            summary=json.loads((folder/"get-session-summary.json").read_bytes())
            events=[json.loads(line) for line in (folder/"audit.jsonl").read_bytes().splitlines()]
            witness=[e for e in events if e["event"]=="catalog_witness_verified"]
            self.assertEqual(len(witness),1)
            self.assertEqual(witness[0]["source_sha256"],parent_sha)
            self.assertEqual(witness[0]["parent_index"],1)
            self.assertEqual(witness[0]["receipt_binding"],"GET_V1_ACCOUNTING_ONLY")
            self.assertEqual(summary["requests"],2)
            self.assertEqual(summary["outstanding"],0)
            self.assertEqual(summary["status"],"STDIO_CLOSED")
        with tempfile.TemporaryDirectory() as td:
            for bank,prefix in (("alpha","alpha"),("newbank927","newbank")):
                folder=Path(td).resolve()/bank
                pin=bundle(folder,bank,prefix,tools=["services","service_details"],fresh_parent=True)
                asyncio.run(execute(folder,pin,bank,prefix))

    def test_fresh_rule_validation_rejects_mixed_and_broader_grants(self):
        from copy import deepcopy
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td).resolve()/"alpha"
            pin=bundle(folder,"alpha","alpha",fresh_parent=True)
            _,policy,loaded,_=get.reviewed_session(folder,pin)
            plan=json.loads((folder/"plan.json").read_bytes())
            cases=[
                {"parent_evidence":"unknown"},
                {"parent_sha256":"a"*64},
                {"url":"https://other.example.org/loan"},
                {"url":policy["catalog_reads"][0]["parent"]},
                {"parent":"https://alpha.example.org/unknown"},
                {"method":"POST"},
                {"ref":""},
            ]
            for patch in cases:
                with self.subTest(patch=patch):
                    changed=deepcopy(policy)
                    changed["catalog_reads"][0].update(patch)
                    with self.assertRaises((ValueError,TypeError)):
                        get.authority.validate(changed,plan,loaded.profile,folder/"plan.json",folder/"bank.json")

    def test_fresh_witness_requires_same_worker_and_actual_link(self):
        from datetime import datetime, timedelta, timezone
        from hashlib import sha256
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td).resolve()/"alpha"
            pin=bundle(folder,"alpha","alpha",fresh_parent=True)
            _,policy,loaded,_=get.reviewed_session(folder,pin)
            host=get.authority.Host(policy,folder/"audit.jsonl",60,loaded=loaded)
            rule=policy["catalog_reads"][0]
            parent,url=rule["parent"],rule["url"]
            raw=loaded.resolve_project_path(loaded.profile.runtime.evidence_dir)/"raw"
            state=loaded.resolve_project_path(loaded.profile.runtime.state_dir)/"public-catalog.json"
            raw.mkdir(parents=True); state.parent.mkdir(parents=True)
            body=b'<html><a href="/loan">Loan</a></html>'
            bad_body=b'<html><a href="/fake">Loan</a></html>'
            self.assertEqual(len(body),len(bad_body))
            def install(content,observed,**patch):
                sha=sha256(content).hexdigest()
                (raw/(sha+".body")).write_bytes(content)
                meta=dict(bank_id="alpha",sha256=sha,status_code=200,method="GET",
                    operation="read_source",freshness="live",cache_origin="network",
                    tls_verification="verified",redirect_chain=[],response_bytes=len(content),
                    requested_url=parent,url=parent,observed_at=observed,content_type="text/html")
                meta.update(patch)
                write(raw/(sha+".json"),{"observations":[meta]})
                write(state,{"bank_id":"alpha","services":{"id":dict(bank_id="alpha",
                    source_sha256=sha,source_url=parent,url=url,observed_at=observed)},"documents":{}})
                return sha
            def args(target):
                return dict(bank_id="alpha",operation="read_source",exact_url=target,
                    method="GET",request_bytes=0,max_response_bytes=65536,deadline_seconds=1)
            # Explicit ordering, independent of OS clock granularity. Only the
            # witness timestamps are controlled; deadlines and accounting remain real.
            start=datetime.now(timezone.utc)
            end=start+timedelta(milliseconds=2)
            before=(start-timedelta(milliseconds=1)).isoformat()
            observed=(start+timedelta(milliseconds=1)).isoformat()
            after=(end+timedelta(milliseconds=1)).isoformat()
            install(body,before)
            self.assertFalse(host.handle("worker-a","reserve",args(url)))
            with patch.object(get.authority,"_catalog_observation_time",side_effect=[start.timestamp(),end.timestamp()]):
                token=host.handle("worker-a","reserve",args(parent))
                self.assertTrue(token)
                self.assertFalse(host.handle("worker-a","reserve",args(url)))
                self.assertTrue(host.handle("worker-a","record",{"token":token,"count":len(body)}))
                self.assertTrue(host.handle("worker-a","settle",{"token":token,"response_bytes":len(body),"outcome":"response"}))
            witness=host.catalog_parents[("worker-a",parent)]
            self.assertEqual((witness["started"],witness["ended"]),(start.timestamp(),end.timestamp()))
            install(body,before)
            self.assertFalse(host.handle("worker-a","reserve",args(url)))
            install(body,after)
            self.assertFalse(host.handle("worker-a","reserve",args(url)))
            install(bad_body,observed)
            self.assertFalse(host.handle("worker-a","reserve",args(url)))
            for patch in ({"freshness":"cached"},{"bank_id":"beta"},{"status_code":302},
                          {"requested_url":"https://alpha.example.org/other"},
                          {"tls_verification":"unverified"},{"redirect_chain":["https://alpha.example.org/other"]}):
                install(body,observed,**patch)
                self.assertFalse(host.handle("worker-a","reserve",args(url)),patch)
            sha=install(body,observed)
            (raw/(sha+".body")).write_bytes(bad_body)
            self.assertFalse(host.handle("worker-a","reserve",args(url)))
            install(body,observed)
            self.assertFalse(host.handle("worker-b","reserve",args(url)))
            self.assertFalse(host.handle("worker-a","reserve",args("https://alpha.example.org/unapproved")))
            token=host.handle("worker-a","reserve",args(url))
            self.assertTrue(token)
            self.assertTrue(host.handle("worker-a","settle",{"token":token,"response_bytes":0,"outcome":"transport_error"}))
            self.assertEqual(host.requests,2)
            self.assertEqual(host.reserved,0)

if __name__=="__main__":
    unittest.main()
