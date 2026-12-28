"""SDK discovery and selection through real pinned profiles; NO bank dispatch.

Only test metadata and injected fixture result. The production local executor
is not invoked by this suite. No network listener or remote connector.
"""
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests_candidate")]

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from test_read_flow import fixture, write, host
from test_r01_launcher import artifact
from r01_fixture import configure

import independent_mcp_launcher as launcher
import run_post_candidate as runner
from mission_catalog import digest, open_catalog
from local_mission_server import build_local_server, verify_result


def make_bundle(root, bank_id, i, pins):
    folder = root / ("run" + str(i))
    folder.mkdir()
    policy, plan, _, plan_path, profile = fixture(folder, core=pins["wheel"])
    configure(policy, "json", "single", "json")
    # All destinations are test metadata. No production site is named or used.
    def replace(value):
        return json.loads(json.dumps(value).replace("alpha.example.test", bank_id + ".example.org"))
    policy = replace(policy)
    bank = replace(json.loads(profile.read_bytes()))
    prefix = "newbank" if bank_id == "newbank927" else bank_id
    bank.update(bank_id=bank_id, bank_name=bank_id, tool_prefix=prefix)
    policy["bank_id"] = bank_id
    rule = policy["reads"][0]
    rule["evidence"] = "synthetic-metadata-only"
    plan.update(mission_id="multibank-fixture", approval_ref="fixture-reviewed-" + str(i),
                authorization_ref="fixture-reviewed-" + str(i),
                read_only_ref=rule["evidence"], bank_sha256=host.digest(runner.HERE))
    policy.update(mission_id=plan["mission_id"], approval_ref=plan["approval_ref"],
                  bank_sha256=plan["bank_sha256"],
                  profile_sha256=host.digest(write(profile, bank)),
                  plan_sha256=host.digest(write(plan_path, plan)))
    pp = write(folder / "policy.json", policy)
    approval = write(folder / "approval.json", dict(
        status="APPROVED", purpose="candidate-public-read", artifact=pins,
        authorization_ref=policy["approval_ref"], policy_sha256=host.digest(pp),
        runner_sha256=host.digest(runner.HERE)))
    ap = host.digest(approval)
    extra = write(folder / "launcher-approval.json", dict(
        status="APPROVED", purpose="independent-mcp-public-read-execute",
        candidate_approval_sha256=ap, launcher_sha256=host.digest(launcher.HERE),
        artifact=pins, authorization_ref=policy["approval_ref"], bundle_path=str(folder)))
    return dict(action_id="a"+str(i),bundle=folder.name, approval=ap,
                launcher_approval=host.digest(extra),bank_id=bank_id,
                tool=prefix+"_"+rule["operation"],arguments=runner.selection(rule),
                run_id=policy["run_id"],expires=policy["expires"],requests=policy["requests"],
                decoded_bytes=policy["total_bytes"],seconds=policy["seconds"])


def make_mission(root):
    pins = artifact()
    rows = [make_bundle(root,bank,i,pins) for i,bank in enumerate(
        ("alpha","beta","newbank927"),1)]
    doc = dict(version=1, mission_id="multibank-fixture",
               expires=(datetime.now(timezone.utc)+timedelta(seconds=600)).isoformat(),
               artifact=pins, budget=dict(actions=len(rows),
                  requests=sum(r["requests"] for r in rows),
                  decoded_bytes=sum(r["decoded_bytes"] for r in rows),
                  seconds=sum(r["seconds"] for r in rows)), actions=rows)
    path = write(root/"mission.json", doc)
    return path, host.digest(path), rows


def fixture_server(path, expected):
    # Network is denied in the actual SDK child. The sole permitted socket
    # operation is CPython's Windows loopback socketpair implementation.
    def deny(event,args):
        if (event=="socket.connect" and args[1][0] in ("127.0.0.1","::1")
                and sys._getframe(1).f_code is socket._fallback_socketpair.__code__):
            return
        if event in ("socket.connect","socket.getaddrinfo","socket.sendto"):
            raise PermissionError("synthetic network denied")
    sys.addaudithook(deny)
    catalog = open_catalog(path, expected)
    async def fixture_result(cat, action):
        # Independent selection came over real MCP. No underlying bank read.
        return dict(status="fixture_only", bank_id=action.bank_id, tool=action.tool,
                    arguments=action.arguments(), freshness="offline")
    build_local_server(catalog, execute=fixture_result).run(transport="stdio")


class MissionSDKTests(unittest.TestCase):
    def test_three_profiles_discovery_selection_reconnect(self):
        async def session(path, pin, rows):
            args=["-I","-B",str(Path(__file__).resolve()),"--fixture",
                  str(path),pin]
            params=StdioServerParameters(command=sys.executable,args=args,cwd=str(ROOT))
            async with Client(params,read_timeout_seconds=25) as client:
                names={t.name for t in (await client.list_tools()).tools}
                self.assertEqual(names,{"list_authorized_reads","call_authorized_read"})
                listing=(await client.call_tool("list_authorized_reads",{})).structured_content
                self.assertEqual(len(listing["actions"]),3)
                self.assertFalse(list(path.parent.glob("claimed-*")))
                self.assertFalse(list(path.parent.glob("*/dispatch.started")))
                # Independent external client chooses the third bank first.
                target=rows[2]
                selection={k:target[k] for k in ("bank_id","tool","arguments")}
                wrong=selection|{"bank_id":"unknown"}
                denied=(await client.call_tool("call_authorized_read",wrong)).structured_content
                self.assertEqual(denied["status"],"blocked")
                result=(await client.call_tool("call_authorized_read",selection)).structured_content
                self.assertEqual((result["bank_id"],result["freshness"]),("newbank927","offline"))
                denied=(await client.call_tool("call_authorized_read",selection)).structured_content
                self.assertEqual(denied["status"],"blocked")
            async with Client(params,read_timeout_seconds=25) as client:
                listing=(await client.call_tool("list_authorized_reads",{})).structured_content
                self.assertEqual({a["bank_id"] for a in listing["actions"]},{"alpha","beta"})
                for target in rows[:2]:
                    selection={k:target[k] for k in ("bank_id","tool","arguments")}
                    result=(await client.call_tool("call_authorized_read",selection)).structured_content
                    self.assertEqual(result["bank_id"],target["bank_id"])
                listing=(await client.call_tool("list_authorized_reads",{})).structured_content
                self.assertEqual(listing["actions"],[])
            self.assertEqual(len(list(path.parent.glob("claimed-*"))),3)
            self.assertFalse(list(path.parent.glob("*/dispatch.started")))
            self.assertFalse(list(path.parent.glob("*/audit.jsonl")))
        with tempfile.TemporaryDirectory() as td:
            path,pin,rows=make_mission(Path(td).resolve())
            asyncio.run(session(path,pin,rows))

    def test_generic_batch_two_reviews_no_dispatch(self):
        from mission_batch import build_preview, seal
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            original=root/"original"
            original.mkdir()
            path,_,rows=make_mission(original)
            doc=json.loads(path.read_bytes())
            spec={k:v for k,v in doc.items() if k!="actions"}
            spec.update(status="DRAFT",actions=[])
            for i,row in enumerate(rows,1):
                src=root/("draft"+str(i))
                src.mkdir()
                for file in ("bank.json","plan.json","policy.json"):
                    value=json.loads((original/row["bundle"]/file).read_bytes())
                    value["status"]="DRAFT"
                    write(src/file,value)
                spec["actions"].append(dict(action_id=row["action_id"],
                                       draft_dir=src.name,bundle="approved"+str(i)))
            draft=write(root/"batch-draft.json",spec)
            preview=build_preview(draft)
            self.assertFalse(list(root.glob("approved*")))
            self.assertFalse((root/"mission.json").exists())
            with self.assertRaises(ValueError):
                seal(draft,"0"*64,preview["launcher_pin"])
            self.assertFalse(list(root.glob("approved*")))
            self.assertFalse(list(root.glob("claimed-*")))
            readiness=seal(draft,preview["candidate_pin"],preview["launcher_pin"])
            self.assertEqual(readiness["status"],"REVIEWED_LOCAL_MISSION_ONLY")
            cat=open_catalog(root/"mission.json",readiness["mission_sha256"])
            self.assertEqual({a["bank_id"] for a in cat.discover()},
                             {"alpha","beta","newbank927"})
            self.assertFalse(list(root.glob("approved*/dispatch.started")))
            self.assertFalse(list(root.glob("approved*/audit.jsonl")))
            with self.assertRaises(ValueError):
                seal(draft,preview["candidate_pin"],preview["launcher_pin"])

    def test_selected_read_through_real_contained_worker_network_denied(self):
        # Run the new executor, actual SDK, original launcher, Host, Provider,
        # installed Core and the real contained Worker. Test-only child driver
        # replaces HTTP transport and denies network, using the existing
        # PR23 test pattern. No test transport switch in production code.
        from unittest.mock import patch
        from local_mission_server import execute_local
        driver = r"""
import sys, json
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
import independent_mcp_launcher as launcher
folder = Path(sys.argv[sys.argv.index("--local-approved-read")+1])
profile = json.loads((folder/"bank.json").read_bytes())
bank = profile["bank_id"]
assert bank in {"alpha","beta","newbank927"}
host = bank+".example.org"
import inspect, textwrap
worker = inspect.getsource(launcher.runner._worker)
guard = 'if mode=="fixture":'
assert worker.count(guard)==2
worker = worker.replace(guard, 'if mode in ("fixture", "approved"):', 1)
old = '    elif mode!="approved":\n        raise ValueError("mode")'
new = '''elif mode=="approved":
    import httpx
    expected_host = ''' + repr(host) + '''
    def approved_fixture(req):
        assert req.method == "POST"
        assert str(req.url) == "https://"+expected_host+"/search"
        assert req.headers["Origin"] == "https://"+expected_host
        assert req.headers["Referer"] == "https://"+expected_host+"/form"
        assert req.headers["accept"] == "application/json"
        assert json.loads(req.content)["province"] == "P"
        assert json.loads(req.content)["city"] == "C"
        return httpx.Response(200,json={"data":{"فهرست":[{"کد":"SYNTHETIC"}]},"next":None})
    transport = httpx.MockTransport(approved_fixture)
else:
    raise ValueError("mode")'''
assert worker.count(old)==1
worker = worker.replace(old, textwrap.indent(new, "    "))
marker = 'runpy.run_path(str(runner_path), run_name="__main__")'
assert launcher.RUNNER_ENTRY.count(marker) == 1
launcher.RUNNER_ENTRY = launcher.RUNNER_ENTRY.replace(marker, "exec(" + repr(worker + "\n_worker()") + ")")
raise SystemExit(launcher.main())
"""
        def parameters(**kwargs):
            original = kwargs["args"]
            self.assertEqual(original[:3],["-I","-B",str(launcher.HERE)])
            kwargs["args"]=["-I","-B","-c",driver,str(launcher.HERE.parent),*original[3:]]
            return StdioServerParameters(**kwargs)
        async def exercise(cat, rows):
            # Select two different profiles in reverse order, including one
            # whose bank ID differs from the actual MCP tool prefix.
            with patch("mcp.client.stdio.StdioServerParameters",side_effect=parameters):
                for row in reversed(rows[1:]):
                    action=cat.claim(row["bank_id"],row["tool"],row["arguments"])
                    result=await execute_local(cat,action)
                    self.assertEqual(result["bank_id"],row["bank_id"])
                    self.assertEqual(result["result"]["data"]["items"],[{"code":"SYNTHETIC"}])
                    self.assertEqual(result["technical"]["requests"],1)
                    self.assertEqual(result["technical"]["semantic_acceptance"],"NOT_EVALUATED")
                    self.assertEqual(result["technical"]["remote_agent_acceptance"],"NOT_EVALUATED")
                    self.assertTrue((action.bundle/"dispatch.started").exists())
                    self.assertTrue((action.bundle/"audit.jsonl").exists())
                    summary=json.loads((action.bundle/"launcher-summary.json").read_bytes())
                    self.assertEqual(summary["outstanding"],0)
                    self.assertEqual(summary["status"],"STDIO_CLOSED")
                    with self.assertRaises(ValueError):
                        cat.claim(row["bank_id"],row["tool"],row["arguments"])
            self.assertEqual([a["bank_id"] for a in cat.discover()],["alpha"])
        with tempfile.TemporaryDirectory() as td:
            path,pin,rows=make_mission(Path(td).resolve())
            cat=open_catalog(path,pin)
            asyncio.run(exercise(cat,rows))

    def test_evidence_contract_rejects_mismatch(self):
        # Fabricated evidence: verifies checker logic, not live data.
        with tempfile.TemporaryDirectory() as td:
            path,pin,rows=make_mission(Path(td).resolve())
            cat=open_catalog(path,pin)
            row=rows[0]
            a=cat.claim(row["bank_id"],row["tool"],row["arguments"])
            (a.bundle/"dispatch.started").write_text(a.approval,encoding="ascii")
            pair=dict(request_sha256="a"*64,sha256="b"*64)
            events=[dict(event="reserved"),dict(event="settled",outcome="response"),
                    dict(event="receipt",redacted=True,**pair),
                    dict(event="closed",unsettled=0,outstanding=0)]
            raw=("\n".join(json.dumps(r) for r in events)+"\n").encode()
            (a.bundle/"audit.jsonl").write_bytes(raw)
            write(a.bundle/"launcher-summary.json",dict(mode="local_approved_read",
                status="STDIO_CLOSED",artifact=dict(cat.artifact),host_failure=None,
                outstanding=0,audit_sha256=digest(raw),requests=1,decoded_bytes=100))
            result=dict(status="ok",freshness="live",data={"items":[]},
                        sources=[dict(freshness="live",tls_verification="verified",
                                      status_code=200,**pair)])
            self.assertEqual(verify_result(a.bundle,dict(cat.artifact),a,result)["status"],
                             "LOCAL_TECHNICAL_CHECKS_PASS")
            result["sources"][0]["sha256"]="c"*64
            with self.assertRaises(ValueError):
                verify_result(a.bundle,dict(cat.artifact),a,result)


if __name__ == "__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--fixture":
        fixture_server(Path(sys.argv[2]),sys.argv[3])
    else:
        unittest.main()
