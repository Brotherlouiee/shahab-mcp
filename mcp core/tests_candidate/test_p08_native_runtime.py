"""Actual OS envelope and trusted startup tests; no bank traffic."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from resource_runtime import RuntimeController, RuntimeUnavailable

SCRIPT=Path(__file__).resolve().parents[1]/"scripts"/"resource_gate.py"

def native_spec():
    # Test values only. Production caps are supplied by approved Host policy.
    if sys.platform=="win32":
        return dict(backend="windows_job_commit",job_commit_bytes=128*1024*1024)
    return dict(backend="linux_cgroup_v2",memory_max_bytes=128*1024*1024,swap_max_bytes=0)

def _independent_runtime_lease(spec,run,parent,state_path,capacity,release,results):
    from resource_runtime import SharedRuntimeCapacity
    try:
        pool=SharedRuntimeCapacity(capacity,state_path=state_path)
        runtime=RuntimeController(spec,run,sys.executable,time.monotonic()+60,
                                  cgroup_parent=parent,shared_capacity=pool)
        results.put(("ready",run))
        if not release.wait(50):raise RuntimeError("test release signal missing")
        runtime.close()
        results.put(("closed",run))
    except BaseException as exc:
        results.put(("error",run,type(exc).__name__,str(exc)))
        raise


class NativeRuntime(unittest.TestCase):
    def test_independent_launcher_processes_share_actual_host_capacity_atomically(self):
        import multiprocessing as mp
        from resource_runtime import SharedRuntimeCapacity,_host_capacity
        parent=os.environ.get("SHAHAB_R2_CGROUP_ROOT")
        if sys.platform.startswith("linux") and not parent:
            self.skipTest("No delegated Linux cgroup: native lane BLOCKED, not PASS")
        probe=native_spec()
        capacity=_host_capacity(probe,parent)
        key="job_commit_bytes" if sys.platform=="win32" else "memory_max_bytes"
        each=capacity[key]//2
        if each<1:self.skipTest("Host cannot provision two positive native envelopes")
        if sys.platform=="win32":spec={"backend":"windows_job_commit","job_commit_bytes":each}
        else:spec={"backend":"linux_cgroup_v2","memory_max_bytes":each,"swap_max_bytes":0}
        capacity=_host_capacity(spec,parent)
        ctx=mp.get_context("spawn")
        with tempfile.TemporaryDirectory() as td:
            store=str(Path(td)/"host-capacity.sqlite3")
            release=ctx.Event();results=ctx.Queue()
            workers=[ctx.Process(target=_independent_runtime_lease,
                                 args=(spec,f"independent-{i}",parent,store,capacity,release,results))
                     for i in range(2)]
            try:
                for worker in workers:worker.start()
                started=[]
                while len(started)<2:
                    item=results.get(timeout=40)
                    self.assertEqual(item[0],"ready",item)
                    started.append(item[1])
                pool=SharedRuntimeCapacity(capacity,state_path=store)
                leases=pool.snapshot()
                self.assertEqual(set(leases),set(started))
                self.assertEqual({k:sum(row[k] for row in leases.values()) for k in capacity},
                                 {k:2*spec.get(k,0) for k in capacity})
                with self.assertRaises(RuntimeUnavailable):
                    RuntimeController(spec,"third-independent",sys.executable,time.monotonic()+20,
                                      cgroup_parent=parent,shared_capacity=pool)
                release.set()
                closed=[]
                while len(closed)<2:
                    item=results.get(timeout=40)
                    self.assertEqual(item[0],"closed",item)
                    closed.append(item[1])
            finally:
                release.set()
                for worker in workers:
                    worker.join(timeout=20)
                    if worker.is_alive():worker.terminate();worker.join(timeout=5)
                results.close()
            self.assertEqual([worker.exitcode for worker in workers],[0,0])
            self.assertEqual(pool.snapshot(),{})


    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux delegation assertion only")
    def test_missing_delegation_fails_closed(self):
        with self.assertRaises(RuntimeUnavailable):
            RuntimeController(native_spec(),"r",sys.executable,time.monotonic()+20)

    def test_native_gate_and_cleanup(self):
        parent=os.environ.get("SHAHAB_R2_CGROUP_ROOT")
        if sys.platform.startswith("linux") and not parent:
            self.skipTest("No delegated Linux cgroup: native lane BLOCKED, not PASS")
        runtime=RuntimeController(native_spec(),"r",sys.executable,time.monotonic()+30,cgroup_parent=parent)
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);runtime.prepare("w",folder)
            target=folder/"fixture.py";marker=folder/"ran.json"
            target.write_text("import json,sys,os,time\nfrom pathlib import Path\n"
                              "b=bytearray(2*1024*1024);b[0]=1\n"
                              "Path(sys.argv[1]).write_text(json.dumps(dict(pid=os.getpid(),n=len(b))))\n"
                              "while True:time.sleep(.02)\n",encoding="utf-8")
            proc=subprocess.Popen([sys.executable,"-I","-B",str(SCRIPT),td,str(target),str(marker)])
            try:
                end=time.monotonic()+10
                while not (folder/"runtime.ready.json").exists():
                    self.assertLess(time.monotonic(),end);time.sleep(.005)
                self.assertFalse(marker.exists())
                self.assertFalse(runtime.admit(owner="w",run="r",contract="c",policy={"runtime_memory":native_spec()}))
                self.assertTrue(runtime.attach_ready("w",expected_pid=proc.pid))
                while not marker.exists():
                    self.assertLess(time.monotonic(),end);time.sleep(.005)
                self.assertEqual(json.loads(marker.read_text()),dict(pid=proc.pid,n=2097152))
                self.assertTrue(runtime.native.member(proc.pid))
                self.assertTrue(runtime.admit(owner="w",run="r",contract="c",policy={"runtime_memory":native_spec()}))
                self.assertFalse(runtime.admit(owner="w",run="r",contract="other",policy={"runtime_memory":native_spec()}))
                self.assertFalse(runtime.finish(owner="w",run="r",contract="c",receipt={"managed_verified":False,"evidence_complete":False}))
            finally:
                evidence=runtime.close();proc.wait(timeout=10)
                self.assertNotEqual(proc.returncode,0)
                if sys.platform=="win32":self.assertEqual(evidence["active_processes"],0)
                else:self.assertEqual(evidence["members"],[])


    def test_descendants_and_native_denial(self):
        parent=os.environ.get("SHAHAB_R2_CGROUP_ROOT")
        if sys.platform.startswith("linux") and not parent:
            self.skipTest("No delegated Linux cgroup: native lane BLOCKED, not PASS")
        runtime=RuntimeController(native_spec(),"r",sys.executable,time.monotonic()+30,cgroup_parent=parent)
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);runtime.prepare("w",folder)
            target=folder/"fixture.py";marker=folder/"ran.json"
            target.write_text(
                "import json,sys,os,time,subprocess\nfrom pathlib import Path\n"
                "child=subprocess.Popen([sys.executable,'-I','-c','import time;time.sleep(60)'])\n"
                "Path(sys.argv[1]).write_text(json.dumps(dict(pid=os.getpid(),child=child.pid)))\n"
                "if sys.platform=='win32':\n"
                " import ctypes as C\n"
                " k=C.WinDLL('kernel32',use_last_error=True);a=k.VirtualAlloc\n"
                " a.argtypes=[C.c_void_p,C.c_size_t,C.c_ulong,C.c_ulong];a.restype=C.c_void_p\n"
                " q=a(None,256*1024*1024,0x3000,4);e=C.get_last_error()\n"
                " assert not q and e\n"
                " Path(sys.argv[2]).write_text(json.dumps(dict(denied=True,error=e)))\n"
                "else:\n"
                " b=bytearray(256*1024*1024)\n"
                " for i in range(0,len(b),4096):b[i]=1\n"
                " Path(sys.argv[2]).write_text('unexpected success')\n"
                "while True:time.sleep(.02)\n",encoding="utf-8")
            denied=folder/"denied.json"
            proc=subprocess.Popen([sys.executable,"-I","-B",str(SCRIPT),td,str(target),str(marker),str(denied)])
            try:
                end=time.monotonic()+15
                while not runtime.attach_ready("w",expected_pid=proc.pid):
                    self.assertLess(time.monotonic(),end);time.sleep(.005)
                while not marker.exists():
                    self.assertLess(time.monotonic(),end);time.sleep(.005)
                record=json.loads(marker.read_text())
                if sys.platform=="win32":
                    self.assertTrue(runtime.native.member(record["child"]))
                    while not denied.exists():
                        self.assertLess(time.monotonic(),end);time.sleep(.005)
                    self.assertTrue(json.loads(denied.read_text())["denied"])
                else:
                    proc.wait(timeout=15)
                    self.assertNotEqual(proc.returncode,0)
                    self.assertFalse(denied.exists())
                    snap=runtime.native.snapshot()
                    self.assertGreater(snap["events"].get("oom_kill",0),runtime.native.baseline.get("oom_kill",0))
                    self.assertTrue(runtime.native.member(record["child"]))
            finally:
                evidence=runtime.close()
                proc.wait(timeout=10)
                if sys.platform=="win32":self.assertEqual(evidence["active_processes"],0)
                else:self.assertEqual(evidence["members"],[])

    def test_deadline_watchdog_terminates_noncooperative_tree(self):
        # T05 existing case: parent watchdog, real OS envelope, no cooperation.
        from resource_runtime import SharedRuntimeCapacity
        parent=os.environ.get("SHAHAB_R2_CGROUP_ROOT")
        if sys.platform.startswith("linux") and not parent:
            self.skipTest("No delegated Linux cgroup: native lane BLOCKED, not PASS")
        spec=native_spec()
        pool=SharedRuntimeCapacity({k:v for k,v in spec.items() if k!="backend"})
        deadline=time.monotonic()+10
        runtime=RuntimeController(spec,"deadline-run",sys.executable,deadline,
                                  cgroup_parent=parent,shared_capacity=pool)
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);runtime.prepare("w",folder)
            target=folder/"fixture.py";marker=folder/"run.json"
            target.write_text(
                "import json,sys,os,time,subprocess\nfrom pathlib import Path\n"
                "child=subprocess.Popen([sys.executable,'-I','-c','import time;time.sleep(60)'])\n"
                "Path(sys.argv[1]).write_text(json.dumps(dict(pid=os.getpid(),child=child.pid)))\n"
                "while True:time.sleep(.02)\n",encoding="utf-8")
            proc=subprocess.Popen([sys.executable,"-I","-B",str(SCRIPT),td,str(target),str(marker)])
            try:
                while not runtime.attach_ready("w",expected_pid=proc.pid):
                    self.assertLess(time.monotonic(),deadline);time.sleep(.005)
                while not marker.exists():
                    self.assertLess(time.monotonic(),deadline);time.sleep(.005)
                row=json.loads(marker.read_text())
                self.assertEqual(row["pid"],proc.pid)
                self.assertTrue(runtime.native.member(row["child"]))
                self.assertTrue(runtime.admit(owner="w",run="deadline-run",contract="c",
                                              policy={"runtime_memory":spec}))
                proc.wait(timeout=max(0,deadline-time.monotonic())+5)
                self.assertGreaterEqual(time.monotonic(),deadline)
                self.assertNotEqual(proc.returncode,0)
                self.assertEqual(runtime.failure,"deadline_exceeded")
                self.assertFalse(runtime.admit(owner="w",run="deadline-run",contract="c",
                                               policy={"runtime_memory":spec}))
                self.assertFalse(runtime.finish(owner="w",run="deadline-run",contract="c",receipt={}))
                self.assertIn("deadline-run",pool.snapshot())
                with self.assertRaises(RuntimeUnavailable):
                    RuntimeController(spec,"next",sys.executable,time.monotonic()+10,
                                      cgroup_parent=parent,shared_capacity=pool)
            finally:
                evidence=runtime.close();proc.wait(timeout=5)
                if sys.platform=="win32":self.assertEqual(evidence["active_processes"],0)
                else:self.assertEqual(evidence["members"],[])
            self.assertEqual(pool.snapshot(),{})
            print("R2_DEADLINE_WATCHDOG",json.dumps(dict(failure=runtime.failure,
                  returncode=proc.returncode,cleanup=evidence,reservations=pool.snapshot())),flush=True)
