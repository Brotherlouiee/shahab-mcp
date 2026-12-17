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

def bundle(folder,bank,prefix,*,tools=None,wrong_parent=False):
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

def params(folder,pin):
    return StdioServerParameters(command=sys.executable,args=[
        "-I","-B","-c",DRIVER,str(ROOT/"scripts"),str(ROOT/"tests_candidate"),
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

if __name__=="__main__":
    unittest.main()
