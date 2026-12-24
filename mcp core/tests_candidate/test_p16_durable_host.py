"""Independent actual Host processes, PostgreSQL, and a real TLS test peer.

Uses the existing wire peer and Host validation. All data are synthetic. No
access to any bank or the operational Backend is made.
"""
from __future__ import annotations

import json
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid

import httpx
from p16_durable_host import ContinuationBinding, DurableHost
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.source import SourceClient, SourceError
from shahab_mcp_core import read_wire
import test_host_authority as host_module
from test_p16_postgres_store import make_store
from test_read_flow import fixture, search
import test_r17_paging as paging_tests
from test_wire import server, wire


ORACLE = [dict(code="r1", name="one"), dict(code="r2", name="two"), dict(code="r3", name="three")]


def configure(policy):
    rule = paging_tests.Paging().config(policy, "page", 1)
    rule["pages"] = 2
    rule["steps"][0]["codec"]["schema"]["properties"]["position"] = dict(type="integer")
    rule["steps"][0]["wire"] = wire("1.0")
    return rule


def child(config_file, port, ca, mode):
    config = json.loads(Path(config_file).read_text())
    with tempfile.TemporaryDirectory(prefix="p16_actual_host_") as td:
        root = Path(td)
        policy, plan, loaded, path, profile = fixture(root)
        policy["version"] = 4
        policy["reads"] = [config["rule"]]
        if mode == "budget_denied":
            policy["requests"] = 2
        if mode == "writer":
            binding = ContinuationBinding(config["actor"], config["continuation"], config["first_session"])
        else:
            binding = ContinuationBinding(config["actor"] if mode != "other_actor" else "other-actor-fixture",
                config["continuation"], config["second_session"],
                config["first_session"] if mode != "no_resume" else None,
                config["first_run"] if mode != "no_resume" else None)
        host_module.validate(policy, plan, loaded.profile, path, profile)
        host = DurableHost(policy, root/"audit.jsonl", 60, loaded=loaded,
                           checkpoint_store=make_store(), binding=binding)
        provider = host_module.Provider(host.channel())
        def local_peer(req):
            return read_wire.perform(req, "127.0.0.1", int(port), Path(ca))
        client = SourceClient(loaded, transport=httpx.MockTransport(local_peer))
        adapter = GenericBankAdapter(loaded, client=client, authorization_provider=provider)
        adapter.session_id = binding.session
        try:
            result = search(adapter)
        except SourceError:
            print(json.dumps({"status":"denied", "requests":host.requests}), flush=True)
            if mode != "writer":
                host.close()
                return
            raise
        result_doc = dict(status=result.status, rows=result.data["items"], run=policy["run_id"],
                          session=binding.session, requests=host.requests, used=host.used,
                          settled=not host.active and host.reserved==0,
                          continuation=[x.get("continuation_v1") for x in result.sources if x.get("continuation_v1")])
        if mode == "writer":
            print(json.dumps(result_doc), flush=True)
            # Parent forcibly terminates this actual Host process. Do not call
            # shutdown or copy state to the next process.
            sys.stdin.read()
        else:
            host.close()
            if host.failure or provider.failed:
                raise RuntimeError("actual Host settlement failed")
            print(json.dumps(result_doc), flush=True)


class DurableActualHostTests(unittest.TestCase):
    def test_two_independent_hosts_real_peer_and_fresh_session(self):
        make_store().migrate()
        received = []
        def oracle(body):
            page = json.loads(body)["after"]
            row = ORACLE[page-1]
            return json.dumps(dict(items=[dict(id=row["code"],name=row["name"])],
                                   next=page+1 if page<3 else None)).encode()
        with tempfile.TemporaryDirectory(prefix="p16_candidate_parent_") as td, server("1.0", received, oracle) as (port,ca):
            root = Path(td)
            policy, *_ = fixture(root)
            config = dict(rule=configure(policy), actor=uuid.uuid4().hex, continuation=uuid.uuid4().hex,
                          first_session=uuid.uuid4().hex, second_session=uuid.uuid4().hex)
            path = root/"binding.json"
            path.write_text(json.dumps(config))
            args = [sys.executable, str(Path(__file__).resolve()), "child", str(path), str(port), str(ca)]
            with subprocess.Popen(args+["writer"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) as proc:
                try:
                    ready=queue.Queue(maxsize=1)
                    reader=threading.Thread(target=lambda: ready.put(proc.stdout.readline()), daemon=True)
                    reader.start()
                    line=ready.get(timeout=20)
                    if not line: self.fail("writer failed: "+proc.stderr.read())
                    first=json.loads(line)
                    self.assertEqual(first["status"],"partial", first)
                    self.assertEqual(first["rows"],ORACLE[:2])
                    self.assertTrue(first["settled"])
                    self.assertEqual(first["requests"],2)
                    config["first_run"]=first["run"]
                    path.write_text(json.dumps(config))
                    proc.kill()
                    proc.wait(timeout=10)
                    self.assertNotEqual(proc.returncode,0)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=10)
            for denial in ("no_resume","other_actor","budget_denied"):
                rejected=subprocess.run(args+[denial],check=True,capture_output=True,text=True,timeout=20)
                self.assertEqual(json.loads(rejected.stdout),dict(status="denied",requests=0),rejected.stderr)
                self.assertEqual(len(received),2)
            resumed=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=20)
            second=json.loads(resumed.stdout)
            self.assertEqual(second["status"],"ok",second)
            self.assertEqual(second["rows"],ORACLE[2:])
            self.assertEqual(first["rows"]+second["rows"],ORACLE)
            self.assertNotEqual(first["session"],second["session"])
            self.assertNotEqual(first["run"],second["run"])
            self.assertTrue(second["settled"])
            self.assertEqual(second["requests"],1)
            self.assertEqual([json.loads(body)["after"] for _,body in received],[1,2,3])
            self.assertEqual(second["continuation"][0]["previous_run"],first["run"])
            rejected=subprocess.run(args+["resume"],check=True,capture_output=True,text=True,timeout=20)
            self.assertEqual(json.loads(rejected.stdout),dict(status="denied",requests=0))
            self.assertEqual(len(received),3)


if __name__ == "__main__":
    if len(sys.argv)==6 and sys.argv[1]=="child":
        child(*sys.argv[2:])
    else:
        unittest.main()
