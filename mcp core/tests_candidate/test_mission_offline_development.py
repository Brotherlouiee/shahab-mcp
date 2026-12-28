"""Actual MCP SDK / all installed Core operations; synthetic data, no bank network."""
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"tests_candidate")]
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from test_r01_launcher import artifact
from mission_catalog import digest
from shahab_mcp_core.contracts import TOOLS

def fixture(bank, prefix):
    domain=bank+".example.test"
    base="https://"+domain
    def html(body):
        return "<html><head><title>"+bank+" public</title></head><body><main>"+body+"</main></body></html>"
    bodies={
        "/services":("text/html",html('<div class="service"><a href="/loan">Loan '+bank+'</a></div>')),
        "/loan":("text/html",html("<h1>Loan details "+bank+"</h1><p>Public terms</p>")),
        "/documents":("text/html",html('<a href="/terms.csv">Terms CSV</a>')),
        "/terms.csv":("text/csv","name,value\nterm,12\n"),
        "/branches":("text/html",html("<table><tr><th>City</th><th>Code</th></tr><tr><td>"+bank+"</td><td>001</td></tr></table>")),
        "/contact":("text/html",html('<a href="mailto:help@'+domain+'">Email</a>')),
        "/digital":("text/html",html('<a href="/public-app">Public application</a>')),
        "/faq":("text/html",html("<dl><dt>Question?</dt><dd>Answer "+bank+"</dd></dl>")),
        "/news":("text/html",html('<article><h2><a href="/news/1">News '+bank+'</a></h2><time datetime="2026-01-01">2026-01-01</time></article>')),
        "/rss":("application/rss+xml",'<rss version="2.0"><channel><title>News</title><item><title>News '+bank+'</title><link>'+base+'/news/1</link></item></channel></rss>'),
    }
    return dict(profile=dict(schema_version=1,bank_id=bank,bank_name=bank,tool_prefix=prefix,
        official_domains=[domain],base_url=base+"/",
        source_routes={k:[base+v] for k,v in {
            "services":"/services","documents":"/documents","branches":"/branches",
            "contact":"/contact","digital_systems":"/digital","faq":"/faq","news":"/news","rss":"/rss"}.items()},
        category_routes={"services":[base+"/services"]},selectors={"service_card":".service"},
        runtime=dict(max_response_bytes=65536,timeout_seconds=4)),
        fixtures=[dict(url=base+p,content_type=media,body=body) for p,(media,body) in bodies.items()])

class OfflineDevelopmentTests(unittest.TestCase):
    def test_all_tools_and_isolation(self):
        async def run(path, pin):
            params=StdioServerParameters(command=sys.executable,args=[
                "-I","-B",str(ROOT/"scripts"/"offline_profile_development.py"),
                "--manifest",str(path),"--manifest-sha256",pin],cwd=str(ROOT))
            async with Client(params,read_timeout_seconds=30) as c:
                self.assertEqual({t.name for t in (await c.list_tools()).tools},
                                 {"development_inventory","development_call"})
                inventory=(await c.call_tool("development_inventory",{})).structured_content
                self.assertEqual(inventory["status"],"ok")
                self.assertEqual({b["bank_id"] for b in inventory["data"]["banks"]},{"alpha","beta","newbank927"})
                for b in inventory["data"]["banks"]:
                    self.assertEqual(len(b["tools"]),15)
                async def call(bank,prefix,name,args=None):
                    r=(await c.call_tool("development_call",dict(bank_id=bank,tool=prefix+"_"+name,arguments=args or {}))).structured_content
                    self.assertEqual(r["status"],"ok",r)
                    d=r["data"]
                    self.assertEqual(d["mode"],"offline_fixture")
                    self.assertEqual(d["result"]["freshness"],"offline")
                    self.assertEqual(d["live_acceptance"],"NOT_EVALUATED")
                    for s in d["result"]["sources"]:
                        self.assertEqual(s["freshness"],"offline")
                        if "tls_verification" in s:
                            self.assertEqual(s["tls_verification"],"not_applicable_fixture")
                    self.assertNotIn(d["result"]["status"],("error","blocked"),(name,d))
                    return d["result"]["data"]
                for bank,prefix in (("alpha","alpha"),("beta","beta"),("newbank927","newbank")):
                    called=set()
                    async def op(name,args=None):
                        called.add(name)
                        return await call(bank,prefix,name,args)
                    services=await op("services")
                    sid=services["items"][0]["service_id"]
                    details=await op("service_details",{"service_id":sid})
                    self.assertIn(bank,details["text"])
                    categories=await op("categories")
                    matches=[x for x in categories["items"] if x.get("category_id") and
                             x.get("source_url")=="https://"+bank+".example.test/services"]
                    self.assertTrue(matches,categories)
                    cat=matches[0]["category_id"]
                    pages=await op("list_pages",{"category_id":cat})
                    page=pages["items"][0]["page_id"]
                    await op("read_page",{"page_id":page})
                    self.assertTrue((await op("sitemap"))["items"])
                    await op("search",{"query":"Loan"})
                    docs=await op("documents")
                    await op("read_document",{"document_id":docs["items"][0]["document_id"]})
                    await op("digital_systems")
                    await op("contact")
                    self.assertTrue((await op("branches"))["items"])
                    self.assertTrue((await op("news"))["items"])
                    feeds=await op("rss")
                    await op("rss",{"feed_id":feeds["items"][0]["feed_id"]})
                    self.assertTrue((await op("faq"))["items"])
                    self.assertEqual(called,{s.name for s in TOOLS})
                    if bank=="alpha":
                        denied=(await c.call_tool("development_call",dict(bank_id="beta",tool="alpha_services",arguments={}))).structured_content
                        self.assertEqual(denied["status"],"blocked")
                        other=await call("beta","beta","service_details",{"service_id":sid})
                        self.assertIsNone(other)
                denied=(await c.call_tool("development_call",dict(bank_id="alpha",tool="alpha_services",arguments={"url":"https://other.example.test"}))).structured_content
                self.assertEqual(denied["status"],"blocked")
        with tempfile.TemporaryDirectory() as td:
            path=Path(td).resolve()/"development.json"
            raw=json.dumps(dict(version=1,mode="offline_fixture",artifact=artifact(),
                expires=(datetime.now(timezone.utc)+timedelta(seconds=300)).isoformat(),
                budget=dict(calls=80,requests=100,decoded_bytes=1000000),
                banks=[fixture("alpha","alpha"),fixture("beta","beta"),fixture("newbank927","newbank")])).encode()
            path.write_bytes(raw)
            asyncio.run(run(path,digest(raw)))

if __name__=="__main__":
    unittest.main()
