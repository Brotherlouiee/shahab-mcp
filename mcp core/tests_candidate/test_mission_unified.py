"""Unified MCP routing, with actual inner SDK/Host/Worker and no bank network."""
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
from test_mission_public_get import bundle, params
from test_mission_catalog_integration import make_mission
from mission_catalog import digest
import unified_local_runtime as mixed

POST_DRIVER=r"""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv.pop(1))
import independent_mcp_launcher as launcher
folder=Path(sys.argv[sys.argv.index("--local-approved-read")+1])
import json
bank=json.loads((folder/"bank.json").read_bytes())["bank_id"]
host=bank+".example.org"
import inspect, textwrap
worker=inspect.getsource(launcher.runner._worker)
guard='if mode=="fixture":'
assert worker.count(guard)==2
worker=worker.replace(guard,'if mode in ("fixture", "approved"):',1)
old='    elif mode!="approved":\n        raise ValueError("mode")'
new='''elif mode=="approved":
    import httpx
    expected_host = '''+repr(host)+'''
    def approved_fixture(req):
        assert req.method=="POST"
        assert str(req.url)=="https://"+expected_host+"/search"
        return httpx.Response(200,json={"data":{"فهرست":[{"کد":"SYNTHETIC"}]},"next":None})
    transport=httpx.MockTransport(approved_fixture)
else:
    raise ValueError("mode")'''
assert worker.count(old)==1
worker = worker.replace(old, textwrap.indent(new, "    "))
marker = 'runpy.run_path(str(runner_path), run_name="__main__")'
assert launcher.RUNNER_ENTRY.count(marker) == 1
launcher.RUNNER_ENTRY = launcher.RUNNER_ENTRY.replace(marker, "exec(" + repr(worker + "\n_worker()") + ")")
raise SystemExit(launcher.main())
"""

def make_runtime(root,*,fresh_parent=False):
    rows=[]
    for bank,prefix in (("alpha","alpha"),("newbank927","newbank")):
        folder=root/("get-"+bank)
        ap=bundle(folder,bank,prefix,fresh_parent=fresh_parent)
        p=json.loads((folder/"policy.json").read_bytes())
        d=json.loads((folder/"get-session.json").read_bytes())
        rows.append(dict(id=folder.name,bundle=folder.name,approval=ap,bank_id=bank,
            prefix=prefix,tools=d["tools"],expires=p["expires"],requests=p["requests"],
            decoded_bytes=p["total_bytes"],seconds=p["seconds"],max_calls=d["max_calls"]))
    post=root/"post"
    post.mkdir()
    _,post_pin,actions=make_mission(post)
    all_rows=rows+actions
    doc=dict(version=1,purpose="local-mixed-public-read",
        expires=(datetime.now(timezone.utc)+timedelta(seconds=900)).isoformat(),
        artifact=artifact(),code=mixed.code_pins(),
        budget=dict(sessions=len(all_rows),requests=sum(r["requests"] for r in all_rows),
                    decoded_bytes=sum(r["decoded_bytes"] for r in all_rows),
                    seconds=sum(r["seconds"] for r in all_rows)),
        get_sessions=rows,post_mission=dict(folder="post",sha256=post_pin))
    path=root/"mixed.json"
    raw=json.dumps(doc).encode()
    path.write_bytes(raw)
    return path,digest(raw),actions

def fixture_server(path,pin):
    # Only this test child substitutes fixed synthetic transports.
    from unittest.mock import patch
    import socket
    def deny(event,args):
        if (event=="socket.connect" and args[1][0] in ("127.0.0.1","::1")
                and sys._getframe(1).f_code is socket._fallback_socketpair.__code__):
            return
        if event in ("socket.connect","socket.getaddrinfo","socket.sendto","socket.gethostbyname"):
            raise PermissionError("synthetic network denied")
    sys.addaudithook(deny)
    original=StdioServerParameters
    def post_parameters(**kwargs):
        a=kwargs["args"]
        assert a[:3]==["-I","-B",str(mixed.launcher.HERE)]
        kwargs["args"]=["-I","-B","-c",POST_DRIVER,str(ROOT/"scripts"),*a[3:]]
        return original(**kwargs)
    # GET params() uses its own original imported constructor.
    def get_fixture_parameters(folder,row):
        policy=json.loads((folder/"policy.json").read_bytes())
        changed=any(r.get("parent_evidence")=="same_session" for r in policy.get("catalog_reads",[]))
        return params(folder,row["approval"],changed_parent=changed)
    with patch.object(mixed,"get_parameters",side_effect=get_fixture_parameters), \
         patch("mcp.client.stdio.StdioServerParameters",side_effect=post_parameters):
        mixed.build_server(mixed.Runtime(path,pin)).run(transport="stdio")

class UnifiedTests(unittest.TestCase):
    def test_mixed_actual_sdk_and_reconnect(self):
        async def exercise(path,pin,actions):
            p=StdioServerParameters(command=sys.executable,args=["-I","-B",str(Path(__file__).resolve()),
                "--fixture",str(path),pin],cwd=str(ROOT))
            async with Client(p,read_timeout_seconds=30) as c:
                self.assertEqual({t.name for t in (await c.list_tools()).tools},
                    {"list_routes","open_get","call_get","close_get","call_post"})
                async def call(tool,args=None,status="ok"):
                    v=(await c.call_tool(tool,args or {})).structured_content
                    self.assertEqual(v["status"],status,(tool,v))
                    return v["data"]
                inv=await call("list_routes")
                self.assertEqual(len(inv["get_sessions"]),2)
                self.assertEqual(len(inv["post_actions"]),3)
                self.assertFalse(list(path.parent.glob("mixed-claimed-*")))
                self.assertFalse(list(path.parent.glob("get-*/dispatch.started")))
                await call("open_get",dict(session_id="get-alpha",bank_id="beta"),status="blocked")
                await call("open_get",dict(session_id="get-newbank927",bank_id="newbank927"))
                await call("call_get",dict(session_id="get-newbank927",bank_id="alpha",
                    tool="newbank_services",arguments={}),status="blocked")
                out=await call("call_get",dict(session_id="get-newbank927",bank_id="newbank927",
                    tool="newbank_services",arguments={}))
                sid=out["result"]["data"]["items"][0]["service_id"]
                self.assertEqual(out["technical"],"PENDING_SESSION_CLOSE")
                details=await call("call_get",dict(session_id="get-newbank927",bank_id="newbank927",
                    tool="newbank_service_details",arguments={"service_id":sid}))
                self.assertIn("newbank927",details["result"]["data"]["text"])
                a=actions[1]
                args={k:a[k] for k in ("bank_id","tool","arguments")}
                await call("call_post",args,status="blocked")
                end=await call("close_get")
                self.assertEqual(end["technical"],"GET_ACCOUNTING_PASS")
                self.assertEqual(end["requests"],2)
                post=await call("call_post",args)
                self.assertEqual(post["bank_id"],"beta")
                self.assertEqual(post["result"]["data"]["items"],[{"code":"SYNTHETIC"}])
                self.assertEqual(post["technical"]["semantic_acceptance"],"NOT_EVALUATED")
                await call("call_post",args,status="blocked")
            async with Client(p,read_timeout_seconds=30) as c:
                inv=(await c.call_tool("list_routes",{})).structured_content
                self.assertEqual([r["bank_id"] for r in inv["data"]["get_sessions"]],["alpha"])
                self.assertEqual(len(inv["data"]["post_actions"]),2)
                r=(await c.call_tool("open_get",dict(session_id="get-alpha",bank_id="alpha"))).structured_content
                self.assertEqual(r["status"],"ok",r)
                r=(await c.call_tool("call_get",dict(session_id="get-alpha",bank_id="alpha",
                    tool="alpha_faq",arguments={}))).structured_content
                self.assertTrue(r["data"]["result"]["data"]["items"])
                r=(await c.call_tool("close_get",{})).structured_content
                self.assertEqual(r["data"]["technical"],"GET_ACCOUNTING_PASS")
            self.assertEqual(len(list(path.parent.glob("mixed-claimed-*"))),2)
            self.assertEqual(len(list(path.parent.glob("get-*/get-session-summary.json"))),2)
        with tempfile.TemporaryDirectory() as td:
            path,pin,actions=make_runtime(Path(td).resolve())
            asyncio.run(exercise(path,pin,actions))

    def test_fresh_catalog_chain_through_unified_runtime(self):
        async def exercise(path,pin):
            p=StdioServerParameters(command=sys.executable,args=["-I","-B",str(Path(__file__).resolve()),
                "--fixture",str(path),pin],cwd=str(ROOT))
            async with Client(p,read_timeout_seconds=30) as c:
                async def call(tool,args=None):
                    v=(await c.call_tool(tool,args or {})).structured_content
                    self.assertEqual(v["status"],"ok",(tool,v))
                    return v["data"]
                inv=await call("list_routes")
                self.assertEqual(len(inv["get_sessions"]),2)
                for bank,prefix in (("alpha","alpha"),("newbank927","newbank")):
                    args=dict(session_id="get-"+bank,bank_id=bank)
                    await call("open_get",args)
                    listing=await call("call_get",dict(**args,tool=prefix+"_services",arguments={}))
                    if listing["result"]["status"]!="ok":
                        # Preserve synthetic diagnostics before the temporary root is removed.
                        failure_folder=path.parent/("get-"+bank)
                        closed=await call("close_get")
                        evidence={}
                        for name in ("audit.jsonl","get-session-summary.json","call-001.json"):
                            file=failure_folder/name
                            if file.is_file():
                                evidence[name]=file.read_text(encoding="utf-8")
                        self.fail((bank,listing,closed,evidence))
                    self.assertEqual(listing["result"]["status"],"ok")
                    self.assertEqual(listing["technical"],"PENDING_SESSION_CLOSE")
                    parent_sha=listing["result"]["sources"][0]["sha256"]
                    service_id=listing["result"]["data"]["items"][0]["service_id"]
                    details=await call("call_get",dict(**args,tool=prefix+"_service_details",
                        arguments={"service_id":service_id}))
                    self.assertIn(details["result"]["status"],("ok","partial"))
                    self.assertIn(bank,details["result"]["data"]["text"])
                    self.assertEqual(details["technical"],"PENDING_SESSION_CLOSE")
                    end=await call("close_get")
                    self.assertEqual(end["technical"],"GET_ACCOUNTING_PASS")
                    self.assertEqual(end["requests"],2)
                    self.assertEqual(end["receipt_binding"],"GET_V1_ACCOUNTING_ONLY")
                    audit=path.parent/("get-"+bank)/"audit.jsonl"
                    self.assertEqual(digest(audit.read_bytes()),end["audit_sha256"])
                    events=[json.loads(line) for line in audit.read_bytes().splitlines()]
                    witness=[e for e in events if e["event"]=="catalog_witness_verified"]
                    self.assertEqual(len(witness),1)
                    self.assertEqual(witness[0]["source_sha256"],parent_sha)
                    self.assertEqual(witness[0]["parent_index"],1)
                self.assertEqual((await call("list_routes"))["get_sessions"],[])
                self.assertEqual(len((await call("list_routes"))["post_actions"]),3)
        with tempfile.TemporaryDirectory() as td:
            path,pin,_=make_runtime(Path(td).resolve(),fresh_parent=True)
            asyncio.run(exercise(path,pin))

    def test_discovery_only_actual_entrypoint(self):
        async def exercise():
            p=StdioServerParameters(command=sys.executable,args=["-I","-B",
                str(ROOT/"scripts"/"unified_local_runtime.py"),"--discovery-only"],cwd=str(ROOT))
            async with Client(p,read_timeout_seconds=20) as c:
                self.assertEqual({t.name for t in (await c.list_tools()).tools},
                    {"list_routes","open_get","call_get","close_get","call_post"})
                r=(await c.call_tool("list_routes",{})).structured_content
                self.assertEqual(r["status"],"ok")
                self.assertEqual(r["data"]["mode"],"DISCOVERY_ONLY")
                self.assertFalse(r["data"]["bank_dispatch_enabled"])
                self.assertEqual(r["data"]["get_sessions"],[])
                self.assertEqual(r["data"]["post_actions"],[])
                self.assertEqual(len(r["data"]["standard_tools"]),15)
                for name,args in (
                    ("open_get",dict(session_id="test",bank_id="alpha")),
                    ("call_get",dict(session_id="test",bank_id="alpha",tool="alpha_services",arguments={})),
                    ("call_post",dict(bank_id="alpha",tool="alpha_branches",arguments={})),
                ):
                    r=(await c.call_tool(name,args)).structured_content
                    self.assertEqual(r["status"],"blocked")
        asyncio.run(exercise())

    def test_aggregate_budget_and_manifest_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            path,pin,_=make_runtime(Path(td).resolve())
            r=mixed.Runtime(path,pin)
            doc=json.loads(path.read_bytes())
            doc["budget"]["requests"]-=1
            raw=json.dumps(doc).encode()
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                r.inventory()
            with self.assertRaises(ValueError):
                mixed.Runtime(path,digest(raw))
            self.assertFalse(list(path.parent.glob("mixed-claimed-*")))
            self.assertFalse(list(path.parent.glob("get-*/dispatch.started")))

if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--fixture":
        fixture_server(Path(sys.argv[2]),sys.argv[3])
    else:
        unittest.main()
