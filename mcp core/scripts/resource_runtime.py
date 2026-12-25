"""Trusted launcher-side native R2 envelope; no product import in bootstrap.

One approved runtime envelope per reference launcher run. Conflicting
per-contract envelope settings are unsupported, never silently narrowed.
Linux needs an explicitly delegated cgroup v2 parent. No host-wide settings
are changed. Windows uses a dedicated Job, not a working-set/RSS approximation.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import threading
import time
from uuid import uuid4


class RuntimeUnavailable(RuntimeError):
    pass


def require(ok, message):
    if not ok:
        raise RuntimeUnavailable(message)


def write_atomic(path, value):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value,separators=(",",":")),encoding="utf-8")
    os.replace(tmp,path)


def native_python_launch(python,args,env=None):
    """Use CPython's own Windows venv child convention for guarded children.

    This is the mechanism used by CPython multiprocessing.spawn. The ordinary
    venv redirector creates its own Windows Job; entering a second independent
    native Job then fails. Keep the exact venv, without the redirector process,
    and keep inherited OS containment plus the existing native startup gate.
    Other interpreters and Linux retain their existing command/environment.
    """
    command=[str(python),*args]
    if (sys.platform!="win32" or sys.prefix==sys.base_prefix or
            not os.path.samefile(python,sys.executable)):
        return command,env,None
    require(sys.implementation.name=="cpython","unsupported native interpreter")
    import sysconfig
    from importlib.util import find_spec
    executable=Path(sys.executable).resolve(strict=True)
    base=Path(sys._base_executable).resolve(strict=True)
    prefix=Path(sys.prefix).resolve(strict=True)
    require(executable.parent.parent==prefix and (prefix/"pyvenv.cfg").is_file()
            and base.parent==Path(sys.base_prefix).resolve(strict=True)
            and not os.path.samefile(executable,base),"invalid venv identity")
    selected=dict(os.environ if env is None else env)
    selected["__PYVENV_LAUNCHER__"]=str(executable)
    spec=find_spec("shahab_mcp_core")
    require(spec is not None and spec.origin is not None,"missing Core identity")
    identity=dict(executable=str(executable),base=str(base),prefix=str(prefix),
                  purelib=str(Path(sysconfig.get_paths()["purelib"]).resolve(strict=True)),
                  package_origin=str(Path(spec.origin).resolve(strict=True)))
    return [str(base),*args],selected,identity


class LinuxEnvelope:
    def __init__(self, spec, parent):
        require(sys.platform.startswith("linux"),"Linux backend unavailable")
        require(parent is not None,"delegated cgroup parent required")
        root=Path("/sys/fs/cgroup").resolve()
        parent=Path(parent).resolve(strict=True)
        require(parent!=root and root in parent.parents,"dedicated delegated parent required")
        require("memory" in (parent/"cgroup.subtree_control").read_text().split(),
                "memory controller not delegated")
        self.spec=dict(spec)
        self.path=parent/("shahab-r2-"+uuid4().hex)
        self.path.mkdir()
        try:
            require((self.path/"cgroup.kill").is_file(),"cgroup.kill unavailable")
            for name,key in (("memory.max","memory_max_bytes"),("memory.swap.max","swap_max_bytes")):
                (self.path/name).write_text(str(spec[key]),encoding="ascii")
                require((self.path/name).read_text().strip()==str(spec[key]),"cgroup limit readback mismatch")
            self.baseline=self.events()
        except BaseException:
            self.path.rmdir()
            raise

    def events(self):
        return {key:int(value) for key,value in
                (line.split() for line in (self.path/"memory.events").read_text().splitlines())}

    def attach(self,pid):
        (self.path/"cgroup.procs").write_text(str(pid),encoding="ascii")
        require(self.member(pid),"cgroup membership not verified")

    def member(self,pid):
        return str(pid) in (self.path/"cgroup.procs").read_text().split()

    def snapshot(self):
        memory_max=(self.path/"memory.max").read_text().strip()
        swap_max=(self.path/"memory.swap.max").read_text().strip()
        require(memory_max==str(self.spec["memory_max_bytes"]) and
                swap_max==str(self.spec["swap_max_bytes"]),"cgroup limit readback mismatch")
        return dict(backend="linux_cgroup_v2",memory_max=memory_max,
                    swap_max=swap_max,
                    current_bytes=int((self.path/"memory.current").read_text()),
                    peak_bytes=int((self.path/"memory.peak").read_text()) if (self.path/"memory.peak").is_file() else None,
                    events=self.events(),members=[int(x) for x in (self.path/"cgroup.procs").read_text().split()],
                    metric="cgroup charged memory; transient overshoot possible")

    def terminate(self):
        (self.path/"cgroup.kill").write_text("1",encoding="ascii")

    def close(self):
        self.terminate()
        deadline=time.monotonic()+5
        while "populated 1" in (self.path/"cgroup.events").read_text():
            require(time.monotonic()<deadline,"cgroup descendants not reaped")
            time.sleep(.01)
        evidence=self.snapshot()
        self.path.rmdir()
        return evidence


class WindowsEnvelope:
    def __init__(self,spec):
        require(sys.platform=="win32","Windows backend unavailable")
        import ctypes as C
        from ctypes import wintypes as W
        self.C=C; self.W=W
        k=C.WinDLL("kernel32",use_last_error=True)
        S=C.c_size_t
        class Basic(C.Structure):
            _fields_=[("process_time",C.c_longlong),("job_time",C.c_longlong),
                      ("flags",W.DWORD),("ws_min",S),("ws_max",S),("processes",W.DWORD),
                      ("affinity",S),("priority",W.DWORD),("schedule",W.DWORD)]
        class Extended(C.Structure):
            _fields_=[("basic",Basic),("io",C.c_ulonglong*6),("process_limit",S),
                      ("job_limit",S),("peak_process",S),("peak_job",S)]
        class Accounting(C.Structure):
            _fields_=[("total_user",C.c_longlong),("total_kernel",C.c_longlong),
                      ("period_user",C.c_longlong),("period_kernel",C.c_longlong),
                      ("faults",W.DWORD),("total",W.DWORD),("active",W.DWORD),("terminated",W.DWORD)]
        self.Extended=Extended;self.Accounting=Accounting
        def bind(name,restype,args):
            f=getattr(k,name);f.restype=restype;f.argtypes=args;return f
        create=bind("CreateJobObjectW",W.HANDLE,[C.c_void_p,W.LPCWSTR])
        setinfo=bind("SetInformationJobObject",W.BOOL,[W.HANDLE,C.c_int,C.c_void_p,W.DWORD])
        self.query=bind("QueryInformationJobObject",W.BOOL,[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p])
        self.openproc=bind("OpenProcess",W.HANDLE,[W.DWORD,W.BOOL,W.DWORD])
        self.assign=bind("AssignProcessToJobObject",W.BOOL,[W.HANDLE,W.HANDLE])
        self.injob=bind("IsProcessInJob",W.BOOL,[W.HANDLE,W.HANDLE,C.POINTER(W.BOOL)])
        self.close_handle=bind("CloseHandle",W.BOOL,[W.HANDLE])
        self.kill=bind("TerminateJobObject",W.BOOL,[W.HANDLE,W.UINT])
        self.process_image=bind("QueryFullProcessImageNameW",W.BOOL,[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)])
        self.wait_process=bind("WaitForSingleObject",W.DWORD,[W.HANDLE,W.DWORD])
        class ProcessBasic(C.Structure):
            _fields_=[("exit_status",C.c_void_p),("peb",C.c_void_p),("affinity",C.c_void_p),
                      ("priority",C.c_void_p),("pid",C.c_size_t),("parent_pid",C.c_size_t)]
        self.ProcessBasic=ProcessBasic
        self.process_basic=C.WinDLL("ntdll").NtQueryInformationProcess
        self.process_basic.restype=C.c_long
        self.process_basic.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.ULONG,C.c_void_p]
        self.job=create(None,None);self.ok(self.job)
        self.limit=spec["job_commit_bytes"]
        try:
            info=Extended()
            # JOB_OBJECT_LIMIT_JOB_MEMORY | JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE.
            # No BREAKAWAY_OK / SILENT_BREAKAWAY_OK.
            info.basic.flags=0x200|0x2000;info.job_limit=self.limit
            self.ok(setinfo(self.job,9,C.byref(info),C.sizeof(info)))
            self.snapshot()
        except BaseException:
            self.close_handle(self.job);self.job=None
            raise

    def ok(self,condition):
        if not condition:raise self.C.WinError(self.C.get_last_error())

    def _attach_handle(self,ph):
        self.ok(self.assign(self.job,ph))
        member=self.W.BOOL()
        self.ok(self.injob(ph,self.job,self.C.byref(member)))
        require(bool(member.value),"Job membership not verified")

    def attach(self,pid):
        ph=self.openproc(0x100|0x1|0x400,False,pid);self.ok(ph)
        try:self._attach_handle(ph)
        finally:self.close_handle(ph)

    def _image(self,ph):
        buf=self.C.create_unicode_buffer(32768);size=self.W.DWORD(len(buf))
        self.ok(self.process_image(ph,0,buf,self.C.byref(size)))
        return buf.value

    def attach_owned(self,pid,image):
        # The launch PID comes from Popen/anyio, never the readiness JSON alone.
        # OS image and direct parent are verified on the handle we assign.
        child=self.openproc(0x100|0x1|0x400|0x1000|0x100000,False,pid);self.ok(child)
        try:
            info=self.ProcessBasic()
            require(self.process_basic(child,0,self.C.byref(info),self.C.sizeof(info),None)==0
                    and info.pid==pid and info.parent_pid==os.getpid()
                    and self.wait_process(child,0)==258
                    and os.path.samefile(self._image(child),image),"invalid bootstrap identity")
            self._attach_handle(child)
        finally:self.close_handle(child)

    def attach_redirected(self,pid,expected_pid,python):
        # CPython Windows venv launcher may remain the Popen process while a
        # direct child runs the pinned base interpreter. Both identities must
        # be verified through live OS handles before attaching that child.
        require(os.path.samefile(python,sys.executable),"invalid bootstrap identity")
        parent=self.openproc(0x1000|0x100000,False,expected_pid);self.ok(parent)
        try:
            child=self.openproc(0x100|0x1|0x400|0x1000|0x100000,False,pid);self.ok(child)
            try:
                info=self.ProcessBasic()
                require(self.process_basic(child,0,self.C.byref(info),self.C.sizeof(info),None)==0
                        and info.pid==pid and info.parent_pid==expected_pid
                        and self.wait_process(parent,0)==258 and self.wait_process(child,0)==258
                        and os.path.samefile(self._image(parent),python)
                        and os.path.samefile(self._image(child),sys._base_executable),
                        "invalid bootstrap identity")
                # Assignment uses the same verified handle (no PID reopen race).
                self._attach_handle(child)
            finally:self.close_handle(child)
        finally:self.close_handle(parent)

    def member(self,pid):
        ph=self.openproc(0x400,False,pid)
        if not ph:return False
        try:
            member=self.W.BOOL()
            return bool(self.injob(ph,self.job,self.C.byref(member)) and member.value)
        finally:self.close_handle(ph)

    def snapshot(self):
        C=self.C;e=self.Extended();a=self.Accounting()
        self.ok(self.query(self.job,9,C.byref(e),C.sizeof(e),None))
        self.ok(self.query(self.job,1,C.byref(a),C.sizeof(a),None))
        require(e.job_limit==self.limit and e.basic.flags&0x200 and e.basic.flags&0x2000
                and not e.basic.flags&(0x800|0x1000),
                f"Job limit/readback mismatch: requested={self.limit}, observed={e.job_limit}, flags={e.basic.flags}")
        return dict(backend="windows_job_commit",job_limit_bytes=int(e.job_limit),
                    historical_peak_bytes=int(e.peak_job),active_processes=int(a.active),
                    metric="Job committed-memory limit; historical peak may include rejected attempt")

    def terminate(self):
        if self.job:self.ok(self.kill(self.job,1))

    def close(self):
        try:
            self.terminate()
            deadline=time.monotonic()+5
            while self.snapshot()["active_processes"]:
                require(time.monotonic()<deadline,"Job descendants not reaped")
                time.sleep(.01)
            return self.snapshot()
        finally:
            if self.job:self.close_handle(self.job);self.job=None


class SharedRuntimeCapacity:
    """Trusted launcher capacity for independently admitted runs.

    Values are supplied by the Host, not by bank/tool input. A lease is for
    the native envelope, not cumulative codec consumption. It remains held
    until native cleanup is independently confirmed.
    """
    def __init__(self,capacity,*,state_path=None):
        require(type(capacity) is dict and capacity and
                all(type(v) is int and v>=0 for v in capacity.values()),
                "invalid Host capacity")
        self.capacity=dict(capacity);self.leases={};self.lock=threading.RLock()
        self.state_path=Path(state_path) if state_path is not None else None
        if self.state_path is not None:
            self.state_path.parent.mkdir(parents=True,exist_ok=True)
            with closing(self._connect()) as db:
                db.execute("CREATE TABLE IF NOT EXISTS capacity (key TEXT PRIMARY KEY, value INTEGER NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS leases (run TEXT PRIMARY KEY, values_json TEXT NOT NULL)")

    def _connect(self):
        db=sqlite3.connect(self.state_path,timeout=30,isolation_level=None)
        db.execute("PRAGMA busy_timeout=30000")
        return db

    def _reserve_shared(self,run,values):
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                previous=dict(db.execute("SELECT key,value FROM capacity"))
                require(not previous or set(previous)==set(self.capacity),"shared Host capacity shape changed")
                for key,value in self.capacity.items():
                    db.execute("INSERT INTO capacity(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                               (key,value))
                leases={name:json.loads(payload) for name,payload in db.execute("SELECT run,values_json FROM leases")}
                require(run not in leases,"duplicate shared capacity reservation")
                require(all(sum(row[k] for row in leases.values())+v<=self.capacity[k]
                            for k,v in values.items()),"Host shared capacity exhausted")
                db.execute("INSERT INTO leases(run,values_json) VALUES(?,?)",
                           (run,json.dumps(values,sort_keys=True,separators=(",",":"))))
                db.commit()
            except BaseException:
                db.rollback();raise

    def _release_shared(self,run):
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                cur=db.execute("DELETE FROM leases WHERE run=?",(run,))
                require(cur.rowcount==1,"unknown/already released native lease")
                db.commit()
            except BaseException:
                db.rollback();raise

    def reserve(self,run,spec):
        values={k:v for k,v in spec.items() if k!="backend"}
        with self.lock:
            require(run not in self.leases and set(values)==set(self.capacity),
                    "invalid shared capacity reservation")
            if self.state_path is not None:
                self._reserve_shared(run,values)
                self.leases[run]=values
                return
            require(all(type(v) is int and v>=0 and
                        sum(x[k] for x in self.leases.values())+v<=self.capacity[k]
                        for k,v in values.items()),"Host shared capacity exhausted")
            self.leases[run]=values

    def release(self,run):
        with self.lock:
            if self.state_path is not None:
                self._release_shared(run)
                self.leases.pop(run,None)
                return
            require(run in self.leases,"unknown/already released native lease")
            del self.leases[run]

    def snapshot(self):
        with self.lock:
            if self.state_path is not None:
                with closing(self._connect()) as db:
                    return {name:json.loads(payload) for name,payload in db.execute("SELECT run,values_json FROM leases")}
            return {k:dict(v) for k,v in self.leases.items()}



def _host_capacity(spec,cgroup_parent):
    """Derive aggregate lease capacity from the actual shared OS scope."""
    if spec["backend"]=="linux_cgroup_v2":
        require(cgroup_parent is not None,"delegated cgroup parent required for shared capacity")
        parent=Path(cgroup_parent).resolve(strict=True)
        def number(name):
            value=(parent/name).read_text(encoding="ascii").strip()
            require(value!="max" and value.isdigit(),"finite delegated Host capacity unavailable")
            return int(value)
        children=[p for p in parent.iterdir() if p.is_dir() and p.name.startswith("shahab-r2-")]
        used={"memory":int((parent/"memory.current").read_text()),
              "swap":int((parent/"memory.swap.current").read_text()) if (parent/"memory.swap.current").is_file() else 0}
        for child in children:
            used["memory"]-=int((child/"memory.current").read_text())
            if (child/"memory.swap.current").is_file():used["swap"]-=int((child/"memory.swap.current").read_text())
        swap_capacity=(max(0,number("memory.swap.max")-max(0,used["swap"]))
                       if spec["swap_max_bytes"] else 0)
        return {"memory_max_bytes":max(0,number("memory.max")-max(0,used["memory"])),
                "swap_max_bytes":swap_capacity}
    require(os.name=="nt","Windows commit capacity unavailable")
    import ctypes as C
    from ctypes import wintypes as W
    class MemoryStatus(C.Structure):
        _fields_=[("dwLength",W.DWORD),("dwMemoryLoad",W.DWORD),
                  ("ullTotalPhys",C.c_ulonglong),("ullAvailPhys",C.c_ulonglong),
                  ("ullTotalPageFile",C.c_ulonglong),("ullAvailPageFile",C.c_ulonglong),
                  ("ullTotalVirtual",C.c_ulonglong),("ullAvailVirtual",C.c_ulonglong),
                  ("ullAvailExtendedVirtual",C.c_ulonglong)]
    status=MemoryStatus();status.dwLength=C.sizeof(status)
    require(C.windll.kernel32.GlobalMemoryStatusEx(C.byref(status)),"Host commit capacity query failed")
    return {"job_commit_bytes":int(status.ullAvailPageFile)}


def _shared_capacity_path(cgroup_parent):
    configured=os.environ.get("SHAHAB_R2_CAPACITY_STORE")
    if configured:return Path(configured)
    if sys.platform.startswith("linux"):
        scope=str(Path(cgroup_parent).resolve(strict=True))
        root=Path(tempfile.gettempdir())/"shahab-r2-capacity"
    else:
        scope=platform.node()
        root=Path(os.environ.get("ProgramData") or tempfile.gettempdir())/"Shahab"/"R2-capacity"
    return root/(hashlib.sha256(scope.encode()).hexdigest()+".sqlite3")

class RuntimeController:
    """Host-owned envelope plus one-shot startup gates and guarded verifier.

    Capability evidence is generated by the parent via native APIs. A worker
    cannot obtain admission merely by claiming it has applied a memory limit.
    """
    def __init__(self,spec,run,python,deadline,*,cgroup_parent=None,shared_capacity=None):
        import math
        require(type(spec) is dict and type(deadline) in (float,int)
                and math.isfinite(deadline) and deadline>time.monotonic(),"invalid runtime policy or deadline")
        backend=spec.get("backend")
        fields={"windows_job_commit":{"job_commit_bytes"},
                "linux_cgroup_v2":{"memory_max_bytes","swap_max_bytes"}}.get(backend)
        require(fields is not None and set(spec)==fields|{"backend"},"invalid runtime policy fields")
        require(all(type(spec[k]) is int and (0 if k=="swap_max_bytes" else 1)<=spec[k]<=sys.maxsize
                    for k in fields),"invalid native runtime limit")
        self.spec=dict(spec);self.run=run;self.python=str(python);self.deadline=deadline
        self.lock=threading.RLock();self.gates={};self.active=None;self.closed=False
        self.stop=threading.Event();self.failure=None;self.final_evidence=None
        self.shared_capacity=shared_capacity
        if shared_capacity is not None:shared_capacity.reserve(run,spec)
        try:
            if spec["backend"]=="windows_job_commit":self.native=WindowsEnvelope(spec)
            elif spec["backend"]=="linux_cgroup_v2":self.native=LinuxEnvelope(spec,cgroup_parent)
            else:raise RuntimeUnavailable("unsupported backend")
        except BaseException:
            # No process was admitted or launched by this constructor.
            # The reserved execution capacity is unused.
            if shared_capacity is not None:shared_capacity.release(run)
            raise
        self.monitor=threading.Thread(target=self._watch,daemon=True);self.monitor.start()

    @classmethod
    def from_rules(cls,rules,python,deadline,*,cgroup_parent=None,shared_capacity=None):
        policies=[r["resource_policy_v1"]["runtime_memory"] for r in rules["reads"] if "resource_policy_v1" in r]
        if not policies:return None
        require(all(p==policies[0] for p in policies),"conflicting runtime policies require separate approved runs")
        if shared_capacity is None:
            shared_capacity=SharedRuntimeCapacity(_host_capacity(policies[0],cgroup_parent),
                                                  state_path=_shared_capacity_path(cgroup_parent))
        return cls(policies[0],rules["run_id"],python,deadline,cgroup_parent=cgroup_parent,
                   shared_capacity=shared_capacity)

    def _watch(self):
        while not self.stop.wait(.025):
            if time.monotonic()>=self.deadline:
                with self.lock:
                    if not self.closed:
                        self.failure="deadline_exceeded"
                        try:self.native.terminate()
                        except Exception:self.failure="runtime_termination_failed"
                return

    def prepare(self,owner,folder):
        with self.lock:
            require(not self.closed and owner not in self.gates,"invalid startup gate")
            folder=Path(folder);nonce=uuid4().hex
            write_atomic(folder/"runtime.challenge.json",dict(nonce=nonce,deadline=self.deadline))
            self.gates[owner]=dict(folder=folder,nonce=nonce,pid=None)
            return folder

    def prepare_owned_launch(self,folder,identity):
        with self.lock:
            state,=[s for s in self.gates.values() if s["folder"]==Path(folder)]
            require(self.spec["backend"]=="windows_job_commit" and not self.closed
                    and state["pid"] is None and "owned_pid" not in state,"invalid owned launch")
            state.update(owned_pid=None,python_identity=identity)
            write_atomic(state["folder"]/"runtime.challenge.json",
                dict(nonce=state["nonce"],deadline=self.deadline,python_identity=identity))

    def record_owned_launch(self,folder,pid):
        with self.lock:
            state,=[s for s in self.gates.values() if s["folder"]==Path(folder)]
            require("owned_pid" in state and state["owned_pid"] is None and state["pid"] is None
                    and type(pid) is int and pid>0,"invalid owned launch PID")
            state["owned_pid"]=pid

    def attach_ready(self,owner,*,expected_pid=None):
        with self.lock:
            state=self.gates[owner];folder=state["folder"]
            if state["pid"] is not None:return self.native.member(state["pid"]) and not self.failure and not self.closed
            ready=folder/"runtime.ready.json"
            if not ready.is_file():return False
            require(not self.closed and self.failure is None and time.monotonic()<self.deadline,"runtime expired")
            response=json.loads(ready.read_text(encoding="utf-8"))
            require(set(response)=={"nonce","pid"} and response["nonce"]==state["nonce"]
                    and type(response["pid"]) is int and response["pid"]>0,"invalid bootstrap identity")
            pid=response["pid"]
            if "owned_pid" in state:
                reported=state["owned_pid"]
                if reported is None:return False
                require(pid==reported and (expected_pid is None or expected_pid==reported),
                        "invalid bootstrap identity")
                self.native.attach_owned(pid,state["python_identity"]["base"])
            elif expected_pid is not None and pid!=expected_pid:
                require(self.spec["backend"]=="windows_job_commit","invalid bootstrap identity")
                self.native.attach_redirected(pid,expected_pid,self.python)
            else:self.native.attach(pid)
            require(self.native.member(pid),"native membership lost")
            state["pid"]=pid
            write_atomic(folder/"runtime.go.json",dict(nonce=state["nonce"],pid=pid))
            return True

    def admit(self,*,owner,run,contract,policy):
        with self.lock:
            state=self.gates.get(owner)
            if (self.closed or self.failure or run!=self.run or policy["runtime_memory"]!=self.spec
                    or self.active is not None or not state or state["pid"] is None
                    or time.monotonic()>=self.deadline or not self.native.member(state["pid"])):
                return False
            evidence=self.native.snapshot() # authoritative limit readback
            from shahab_mcp_core.read_resources import resource_policy_digest
            self.active=(owner,contract)
            self.active_admission=dict(run=run,contract=contract,
                policy_sha256=resource_policy_digest(policy),backend=self.spec["backend"])
            self.admission_evidence=evidence
            return True

    def verify_static(self,rule,step):
        """Independent static-body commitment in a second guarded process.

        No product serialization runs in the unguarded Host for R2.
        """
        temp=tempfile.TemporaryDirectory(prefix="shahab-r2-verify-")
        with temp as td:
            folder=Path(td);owner="verify-"+uuid4().hex
            self.prepare(owner,folder)
            request=folder/"input.json";result=folder/"result.json"
            write_atomic(request,dict(rule=rule,step=step,run=self.run))
            gate=Path(__file__).with_name("resource_gate.py")
            verifier=Path(__file__).with_name("resource_verify.py")
            proc=None
            try:
                command,env,identity=native_python_launch(self.python,
                    ["-I","-B",str(gate),str(folder),str(verifier),str(request),str(result)])
                if identity is not None:self.prepare_owned_launch(folder,identity)
                proc=subprocess.Popen(command,env=env,stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                if identity is not None:self.record_owned_launch(folder,proc.pid)
                while not self.attach_ready(owner,expected_pid=proc.pid):
                    require(proc.poll() is None and time.monotonic()<self.deadline,"verifier startup failed")
                    time.sleep(.003)
                proc.wait(timeout=max(0,self.deadline-time.monotonic()))
                require(proc.returncode==0 and result.is_file(),"guarded verification failed")
                output=json.loads(result.read_text(encoding="utf-8"))
                require(set(output)=={"size","sha256"} and type(output["size"]) is int
                        and output["size"]>=0 and isinstance(output["sha256"],str)
                        and len(output["sha256"])==64,"invalid verifier result")
                return output
            finally:
                if proc is not None and proc.poll() is None:
                    # Terminate entire dedicated envelope on unresolved native work.
                    with self.lock:
                        self.failure="verification_unresolved";self.native.terminate()
                    # Remove the private gate before waiting: a verifier whose
                    # identity was refused is not in the Job and will exit
                    # without ever importing the product. Do not kill a PID
                    # supplied by an untrusted readiness record.
                    temp.cleanup()
                    proc.wait(timeout=5)
                with self.lock:self.gates.pop(owner,None)

    def finish(self,*,owner,run,contract,receipt):
        with self.lock:
            if self.active!=(owner,contract) or run!=self.run or self.failure or self.closed:return False
            state=self.gates.get(owner)
            if (not state or state["pid"] is None or not self.native.member(state["pid"])
                    or time.monotonic()>=self.deadline):return False
            evidence=self.native.snapshot()
            self.last_flow_evidence=evidence
            if (receipt.get("native_admission")!=self.active_admission
                    or type(receipt.get("native_envelope_paths")) is not list
                    or any(type(path) is not str for path in receipt["native_envelope_paths"])
                    or receipt.get("managed_verified") is not True or receipt.get("evidence_complete") is not True
                    or receipt.get("managed_unverified_paths")!=[]
                    or receipt.get("managed_open_backings")!=[]
                    or receipt.get("managed_live_bytes")!=0 or receipt.get("managed_open_copy_count")!=0):
                # Do not release an ambiguous reservation or assert full proof.
                return False
            # Linux memory.events.max counts attempted crossings that can
            # be resolved by successful reclaim; it is not an OOM signal.
            # Keep the actual envelope readback/membership above and fail on
            # allocation failure risk or kernel OOM kill; report max unchanged.
            if evidence["backend"]=="linux_cgroup_v2" and any(
                evidence["events"].get(k,0)>self.native.baseline.get(k,0)
                for k in ("oom","oom_kill","oom_group_kill")):
                return False
            self.active=None
            return True

    def close(self):
        self.stop.set();self.monitor.join()
        with self.lock:
            if self.closed:return self.final_evidence
            self.closed=True
            self.final_evidence=self.native.close()
            if self.shared_capacity is not None:
                self.shared_capacity.release(self.run)
            return self.final_evidence
