"""Independent Windows allocation diagnostic, not native product acceptance."""
import ctypes as C
from ctypes import wintypes as W
import json
import queue
import subprocess
import sys
import threading

if sys.platform!="win32":
    raise SystemExit("Windows diagnostic requires Windows")

K=C.WinDLL("kernel32",use_last_error=True)
PS=C.WinDLL("psapi",use_last_error=True)
S=C.c_size_t
class Basic(C.Structure):
    _fields_=[("process_time",C.c_longlong),("job_time",C.c_longlong),("flags",W.DWORD),("ws_min",S),("ws_max",S),("processes",W.DWORD),("affinity",S),("priority",W.DWORD),("schedule",W.DWORD)]
class Extended(C.Structure):
    _fields_=[("basic",Basic),("io",C.c_ulonglong*6),("process_limit",S),("job_limit",S),("peak_process",S),("peak_job",S)]
class Memory(C.Structure):
    _fields_=[("cb",W.DWORD),("faults",W.DWORD),("peak_ws",S),("ws",S),
              ("peak_paged",S),("paged",S),("peak_nonpaged",S),("nonpaged",S),
              ("pagefile",S),("peak_pagefile",S),("private",S)]
class Accounting(C.Structure):
    _fields_=[("total_user",C.c_longlong),("total_kernel",C.c_longlong),
              ("period_user",C.c_longlong),("period_kernel",C.c_longlong),
              ("faults",W.DWORD),("total",W.DWORD),("active",W.DWORD),("terminated",W.DWORD)]
def bind(lib,name,result,args):
    f=getattr(lib,name);f.restype=result;f.argtypes=args;return f
create=bind(K,"CreateJobObjectW",W.HANDLE,[C.c_void_p,W.LPCWSTR])
setinfo=bind(K,"SetInformationJobObject",W.BOOL,[W.HANDLE,C.c_int,C.c_void_p,W.DWORD])
query=bind(K,"QueryInformationJobObject",W.BOOL,[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p])
openproc=bind(K,"OpenProcess",W.HANDLE,[W.DWORD,W.BOOL,W.DWORD])
assign=bind(K,"AssignProcessToJobObject",W.BOOL,[W.HANDLE,W.HANDLE])
injob=bind(K,"IsProcessInJob",W.BOOL,[W.HANDLE,W.HANDLE,C.POINTER(W.BOOL)])
close=bind(K,"CloseHandle",W.BOOL,[W.HANDLE])
memory=bind(PS,"GetProcessMemoryInfo",W.BOOL,[W.HANDLE,C.POINTER(Memory),W.DWORD])

def required(ok):
    if not ok: raise C.WinError(C.get_last_error())

child=r"""
import ctypes as C,sys
k=C.WinDLL("kernel32",use_last_error=True)
a=k.VirtualAlloc;a.argtypes=[C.c_void_p,C.c_size_t,C.c_ulong,C.c_ulong];a.restype=C.c_void_p
f=k.VirtualFree;f.argtypes=[C.c_void_p,C.c_size_t,C.c_ulong];f.restype=C.c_int
print("READY",flush=True)
p=None
for line in sys.stdin:
 cmd=line.strip()
 if cmd=="SMALL":
    p=a(None,2097152,0x3000,4)
    if not p:raise C.WinError(C.get_last_error())
    C.memset(p,90,2097152); print("SMALL_OK",flush=True)
 elif cmd=="LARGE":
    C.set_last_error(0);q=a(None,268435456,0x3000,4);e=C.get_last_error()
    if q:f(q,0,0x8000)
    print("LARGE %d %d"%(bool(q),e),flush=True)
 elif cmd=="FREE":
    assert p and f(p,0,0x8000);p=None;print("FREE_OK",flush=True)
 elif cmd=="EXIT":
    assert p is None;break
 else:raise RuntimeError("unexpected command")
"""

job=create(None,None);required(job)
proc=None;ph=None
cap=128*1024*1024
try:
    info=Extended();info.basic.flags=0x200|0x2000;info.job_limit=cap
    required(setinfo(job,9,C.byref(info),C.sizeof(info)))
    proc=subprocess.Popen([sys.executable,"-I","-c",child],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    ph=openproc(0x100|0x1|0x400|0x10,False,proc.pid);required(ph)
    q=queue.Queue()
    def collect():
        for line in proc.stdout:q.put(line.strip())
        q.put(None)
    threading.Thread(target=collect,daemon=True).start()
    def receive():
        row=q.get(timeout=15)
        if row is None:raise RuntimeError("child exited early")
        return row
    assert receive()=="READY"
    required(assign(job,ph))
    member=W.BOOL()
    required(injob(ph,job,C.byref(member)));assert member.value
    def snap(phase):
        e=Extended();required(query(job,9,C.byref(e),C.sizeof(e),None))
        ac=Accounting();required(query(job,1,C.byref(ac),C.sizeof(ac),None))
        m=Memory();m.cb=C.sizeof(m);required(memory(ph,C.byref(m),C.sizeof(m)))
        assert e.job_limit==cap and e.basic.flags&0x200 and ac.active==1
        row=dict(phase=phase,job_limit=int(e.job_limit),job_peak=int(e.peak_job),
                 process_peak=int(e.peak_process),private_commit=int(m.private),
                 pagefile_commit=int(m.pagefile),process_peak_pagefile=int(m.peak_pagefile),
                 working_set=int(m.ws),active_processes=int(ac.active))
        print(json.dumps(row),flush=True)
        return row
    def send(command):
        proc.stdin.write(command+"\n");proc.stdin.flush()
        return receive()
    before=snap("before_small")
    assert send("SMALL")=="SMALL_OK"
    small=snap("after_small_before_large")
    response=send("LARGE")
    print(json.dumps(dict(large_allocation_result=response)),flush=True)
    after=snap("after_rejected_large")
    assert response.split()[:2]==["LARGE","0"] and int(response.split()[2])!=0
    assert send("FREE")=="FREE_OK"
    freed=snap("after_free")
    assert before["private_commit"]<=cap and small["private_commit"]<=cap and after["private_commit"]<=cap and freed["private_commit"]<=cap
    # Compare independently sampled current private commit with the job's
    # historical peak. Do not equate either to an atomic total across workers.
    print(json.dumps(dict(diagnostic="rejected_native_allocation",
                          denied=True,private_commit_delta_after_denial=after["private_commit"]-small["private_commit"],
                          job_peak_delta_after_denial=after["job_peak"]-small["job_peak"],
                          peak_above_limit=after["job_peak"]>cap,
                          startup_before_assignment=True,
                          product_envelope_certified=False)),flush=True)
    proc.stdin.write("EXIT\n");proc.stdin.flush()
    assert proc.wait(timeout=15)==0
    ac=Accounting();required(query(job,1,C.byref(ac),C.sizeof(ac),None))
    assert ac.active==0
    print(json.dumps(dict(cleanup_active_processes=int(ac.active))),flush=True)
finally:
    if proc is not None and proc.poll() is None:proc.kill();proc.wait(timeout=5)
    if ph:close(ph)
    close(job)
