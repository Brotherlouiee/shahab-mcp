"""Existing single-read candidate runner must carry the actual P08 native gate.
Synthetic regression only: no internet request or live acceptance.
"""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from test_read_flow import fixture, host, write
from test_payload import payload_plan
from test_p08_r2_e2e import native_spec
import post_candidate as candidate
import run_post_candidate as runner


def artifact():
    return dict(version=candidate.VERSION,wheel=host.digest(candidate.WHEEL),
                manifest=host.digest(candidate.MANIFEST),lock=host.digest(candidate.LOCK))


def prepare(root, *, native=True):
    pins=artifact()
    p,plan,_,path,profile=fixture(root,core=pins["wheel"])
    rule=payload_plan(p,"json","application/json",{"q":"candidate"})
    step=rule["steps"][0]
    step.update(mapping={})
    step["codec"]["schema"]=dict(type="object",properties={},required=[],additionalProperties=False)
    # Independent existing peer fixture, bounded by the ordinary rule and P08 policy.
    rule.update(filters={},pairs=[])
    if native:
        rule["resource_policy_v1"]=dict(version=1,
            step_limits={step["id"]:dict(representation_bytes=4096,encode_intermediate_bytes=[],
                                           decode_intermediate_bytes=[])},
            codec_input_bytes_total=65536,codec_output_bytes_total=65536,
            managed_live_bytes=1024*1024,runtime_memory=native_spec())
    plan["bank_sha256"]=p["bank_sha256"]=host.digest(runner.HERE)
    plan.update(authorization_ref=p["approval_ref"],read_only_ref=rule["evidence"],
        optional_lock_sha256=host.digest(runner.HERE.parent/"requirements-post-optional-v2.lock"))
    p["plan_sha256"]=host.digest(write(path,plan))
    write(root/"policy.json",p)
    return p,pins


class CandidateRuntime(unittest.IsolatedAsyncioTestCase):
    async def test_native_candidate_runner_reconciles_real_gate(self):
        if sys.platform.startswith("linux") and not os.environ.get("SHAHAB_R2_CGROUP_ROOT"):
            self.skipTest("Native Linux cgroup delegation required")
        with tempfile.TemporaryDirectory() as td:
            from unittest.mock import patch
            root=Path(td);policy,pins=prepare(root)
            try:
                with patch.dict(os.environ,{"SHAHAB_R2_CAPACITY_STORE":str(root/"capacity.sqlite3")}):
                    result=await runner.run(root,root,policy,pins)
                self.assertEqual((result["status"],result["requests"],result["records"]),("PREFLIGHT_PASS",1,1))
            finally:
                audit=[json.loads(line) for line in (root/"audit.jsonl").read_text().splitlines()]
                closed=next(row for row in audit if row["event"]=="closed")
                print("CANDIDATE_NATIVE_EVENTS",json.dumps([row["event"] for row in audit]),flush=True)
                self.assertIsNone(closed["failure"]); self.assertEqual(closed["unsettled"],0)
            receipt=next(row["receipt"] for row in audit if row["event"]=="resource_receipt")
            self.assertTrue(receipt["managed_verified"] and receipt["evidence_complete"])
            self.assertEqual(receipt["managed_live_bytes"],0)
            self.assertTrue(any(row["event"]=="resource_receipt_reconciliation" and row["consistent"] for row in audit))
            cleanup=next(row["evidence"] for row in audit if row["event"]=="resource_runtime_closed")
            self.assertEqual(cleanup.get("active_processes",len(cleanup.get("members",[]))),0)
            print("CANDIDATE_NATIVE_RECEIPT",json.dumps(receipt),flush=True)
            print("CANDIDATE_NATIVE_CLEANUP",json.dumps(cleanup),flush=True)

    async def _cancel_native(self, *, before_admission):
        if sys.platform.startswith("linux") and not os.environ.get("SHAHAB_R2_CGROUP_ROOT"):
            self.skipTest("Native Linux cgroup delegation required")
        import anyio
        from mcp import Client
        from resource_runtime import RuntimeController
        from unittest.mock import patch
        loop=asyncio.get_running_loop();entered=asyncio.Event()
        original_spawn=anyio.open_process;processes=[];waiting=[]
        async def capture_spawn(*args,**kwargs):
            process=await original_spawn(*args,**kwargs)
            processes.append(process)
            return process
        async def pause_before_call(*args,**kwargs):
            # Client already negotiated the real worker and listed tools;
            # suspend test caller before any dispatch, without changing worker.
            entered.set()
            await asyncio.Event().wait()
        def pause_gate(controller,owner,**kwargs):
            # Controlled cancellation before admission. Bootstrap remains
            # exactly the real gate, and no product invocation is allowed.
            ready=controller.gates[owner]["folder"]/"runtime.ready.json"
            if ready.is_file() and not waiting:
                pid=json.loads(ready.read_text())["pid"]
                handle=None
                if sys.platform=="win32":
                    handle=controller.native.openproc(0x100000,False,pid)
                    self.assertTrue(handle)
                waiting.append((controller,pid,handle))
                loop.call_soon_threadsafe(entered.set)
            return False
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);policy,pins=prepare(root)
            pause=(patch.object(RuntimeController,"attach_ready",pause_gate) if before_admission
                   else patch.object(Client,"call_tool",pause_before_call))
            with patch.dict(os.environ,{"SHAHAB_R2_CAPACITY_STORE":str(root/"capacity.sqlite3")}),\
                 patch.object(anyio,"open_process",capture_spawn),pause:
                task=asyncio.create_task(runner.run(root,root,policy,pins))
                try:
                    await asyncio.wait_for(entered.wait(),timeout=policy["seconds"])
                    self.assertEqual(len(processes),1)
                    self.assertIsNone(processes[0].returncode)
                finally:
                    task.cancel()
                    with self.assertRaises(asyncio.CancelledError):await task
            self.assertIsNotNone(processes[0].returncode)
            audit=[json.loads(line) for line in (root/"audit.jsonl").read_text().splitlines()]
            self.assertFalse(any(row["event"] in ("reserve","reserved","open_flow") for row in audit))
            self.assertEqual(sum(row["event"]=="closed" for row in audit),1)
            self.assertEqual(audit[-1]["unsettled"],0)
            cleanup=next(row["evidence"] for row in audit if row["event"]=="resource_runtime_closed")
            self.assertEqual(cleanup.get("active_processes",len(cleanup.get("members",[]))),0)
            if before_admission:
                self.assertEqual(len(waiting),1)
                controller,pid,handle=waiting[0]
                if handle is not None:
                    try:self.assertEqual(controller.native.wait_process(handle,0),0)
                    finally:controller.native.close_handle(handle)
            print("CANDIDATE_CANCEL_CLEANUP",json.dumps(dict(before_admission=before_admission,
                  pid=processes[0].pid,returncode=processes[0].returncode,evidence=cleanup)),flush=True)

    @unittest.skipUnless(sys.platform=="win32","Windows guarded stdio")
    async def test_native_candidate_cancel_before_dispatch(self):
        await self._cancel_native(before_admission=False)

    @unittest.skipUnless(sys.platform=="win32","Windows guarded stdio")
    async def test_native_candidate_cancel_before_admission(self):
        await self._cancel_native(before_admission=True)
    async def test_legacy_candidate_runner_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);policy,pins=prepare(root,native=False)
            try:
                result=await runner.run(root,root,policy,pins)
                self.assertEqual((result["status"],result["requests"],result["records"]),("PREFLIGHT_PASS",1,1))
            finally:
                audit=[json.loads(line) for line in (root/"audit.jsonl").read_text().splitlines()]
                print("CANDIDATE_LEGACY_EVENTS",json.dumps([row["event"] for row in audit]),flush=True)
            self.assertFalse(any(row["event"].startswith("resource_runtime") for row in audit))
            self.assertEqual(audit[-1]["event"],"closed")
            self.assertEqual(audit[-1]["unsettled"],0)


if __name__=="__main__":
    unittest.main()
