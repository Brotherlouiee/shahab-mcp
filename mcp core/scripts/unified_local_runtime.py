"""Local unified MCP entrypoint for reviewed GET sessions and POST read actions.

The caller chooses an approved bank, route and tool; never a command, network
destination, credential or approval. One active GET session at a time. The
session-owning task alone enters and exits the inner SDK context. No restart
or refund of consumed approvals. Trusted private local ACL is required.
"""
from __future__ import annotations

import argparse
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import public_get_session as get
import independent_mcp_launcher as launcher
from mission_catalog import (digest, expiry, identifier, open_catalog, parse,
                             pin, positive, require, safe_bundle)
from local_mission_server import execute_local, private_save
from shahab_mcp_core.contracts import TOOLS, SITE_DISCOVERY_TOOLS, BROWSER_DISCOVERY_TOOLS, discovery_tools

SPECS = {s.name:s for s in TOOLS}
DISCOVERY_SPECS = {s.name:s for s in SITE_DISCOVERY_TOOLS}
BROWSER_DISCOVERY_SPECS = {s.name:s for s in BROWSER_DISCOVERY_TOOLS}

def discovery_specs(profile):
    return {s.name:s for s in discovery_tools(profile)}


def regular(path):
    require(path.is_file() and not path.is_symlink() and path.resolve()==path,
            "private regular file required")
    return path


def spent(folder):
    p=folder/"dispatch.started"
    return p.exists() or p.is_symlink()


class Runtime:
    def __init__(self, path, expected):
        path=Path(path)
        require(path.is_absolute(),"absolute manifest required")
        raw=regular(path).read_bytes()
        require(len(raw)<=1_000_000 and digest(raw)==pin(expected),"manifest pin mismatch")
        doc=parse(raw)
        require(type(doc) is dict and set(doc)=={
            "version","purpose","expires","artifact","code","budget","get_sessions","post_mission"
        } and type(doc["version"]) is int and doc["version"]==1
                and doc["purpose"]=="local-mixed-public-read","manifest fields")
        require(doc["code"]==code_pins(),"runtime code changed")
        self.path,self.expected,self.doc=path,expected,doc
        self.expires=expiry(doc["expires"])
        self.check()
        self.artifact=doc["artifact"]
        launcher.runner.verify(**self.artifact)
        budget=doc["budget"]
        require(type(budget) is dict and set(budget)=={
            "sessions","requests","decoded_bytes","seconds"
        },"budget fields")
        for v in budget.values():
            positive(v)
        self.gets={}
        self.post=None
        self.active=None
        totals=dict(sessions=0,requests=0,decoded_bytes=0,seconds=0)
        folders=set()
        rows=doc["get_sessions"]
        require(type(rows) is list and len(rows)<=32,"session count")
        for row in rows:
            require(type(row) is dict and set(row)=={
                "id","bundle","approval","bank_id","prefix","tools","expires",
                "requests","decoded_bytes","seconds","max_calls"
            },"session row fields")
            name=identifier(row["id"])
            folder=safe_bundle(path.parent,row["bundle"])
            require(name not in self.gets and folder not in folders,"duplicate session")
            identifier(row["bank_id"]);identifier(row["prefix"]);pin(row["approval"])
            require(type(row["tools"]) is list and row["tools"]
                    and all(t in SPECS for t in row["tools"])
                    and len(row["tools"])==len(set(row["tools"])),"tool scope")
            require(expiry(row["expires"])<=self.expires,"session expiry")
            for k in ("requests","decoded_bytes","seconds","max_calls"):
                positive(row[k])
            self.gets[name]=(row,folder)
            folders.add(folder)
            if not self.consumed(name) and expiry(row["expires"])>datetime.now(timezone.utc):
                self.validate_get(name)
            totals["sessions"]+=1
            for k in ("requests","decoded_bytes","seconds"):
                totals[k]+=row[k]
        post=doc["post_mission"]
        if post is not None:
            require(type(post) is dict and set(post)=={"folder","sha256"},"post mission fields")
            root=safe_bundle(path.parent,post["folder"])
            require(root not in folders,"overlapping GET/POST roots")
            self.post=open_catalog(regular(root/"mission.json"),pin(post["sha256"]))
            require(dict(self.post.artifact)==self.artifact and self.post.expires<=self.expires,
                    "POST artifact or expiry mismatch")
            for a in self.post.actions:
                totals["sessions"]+=1
                totals["requests"]+=a.requests
                totals["decoded_bytes"]+=a.decoded_bytes
                totals["seconds"]+=a.seconds
        require(totals["sessions"]>0 and all(totals[k]<=budget[k] for k in totals),
                "aggregate mission budget exceeded")

    def check(self):
        require(datetime.now(timezone.utc)<self.expires,"mission expired")
        require(digest(regular(self.path).read_bytes())==self.expected,"manifest changed")
        require(self.doc["code"]==code_pins(),"runtime code changed")

    def marker(self,name):
        return self.path.parent/("mixed-claimed-"+name)

    def consumed(self,name):
        p=self.marker(name)
        return p.exists() or p.is_symlink() or spent(self.gets[name][1])

    def validate_get(self,name):
        row,folder=self.gets[name]
        d,p,loaded,_=get.reviewed_session(folder,row["approval"])
        require(d["artifact"]==self.artifact
                and p["bank_id"]==loaded.profile.bank_id==row["bank_id"]
                and loaded.profile.tool_prefix==row["prefix"]
                and sorted(d["tools"])==sorted(row["tools"])
                and d["max_calls"]==row["max_calls"]
                and expiry(p["expires"])==expiry(row["expires"])
                and (p["requests"],p["total_bytes"],p["seconds"])==
                    (row["requests"],row["decoded_bytes"],row["seconds"]),
                "GET session changed")
        return row,folder

    def inventory(self):
        self.check()
        rows=[]
        for name,(r,_) in self.gets.items():
            if not self.consumed(name) and expiry(r["expires"])>datetime.now(timezone.utc):
                rows.append(dict(session_id=name,bank_id=r["bank_id"],mode="get",
                    tools=[dict(name=r["prefix"]+"_"+t,input_schema=SPECS[t].json_schema(),
                                description=SPECS[t].description) for t in r["tools"]]))
        return dict(get_sessions=rows,post_actions=self.post.discover() if self.post else [],
                    active_get=self.active.name if self.active else None)

    async def start(self,name,bank):
        self.check()
        identifier(name);identifier(bank)
        require(self.active is None,"close current GET first")
        require(name in self.gets and not self.consumed(name),"session unavailable")
        row,folder=self.validate_get(name)
        require(bank==row["bank_id"],"bank mismatch")
        self.check()
        with self.marker(name).open("x",encoding="ascii") as f:
            f.write(self.expected);f.flush();os.fsync(f.fileno())
        actor=GetActor(name,row,folder,self)
        self.active=actor
        try:
            await actor.start()
        except BaseException:
            await self.close()
            raise
        return dict(session_id=name,bank_id=bank,tools=actor.names)

    async def call_get(self,name,bank,tool,args):
        self.check()
        a=self.active
        require(a is not None and a.name==name and a.row["bank_id"]==bank,
                "no matching active session")
        return await a.call(tool,args)

    async def close(self,name=None,bank=None):
        a=self.active
        if name is not None or bank is not None:
            require(a is not None and name==a.name and bank==a.row["bank_id"],
                    "no matching active session")
        self.active=None
        if a is None:
            return dict(status="no_active_get")
        return await a.close()

    async def call_post(self,bank,tool,args,session_id=None):
        self.check()
        require(session_id is None,"standalone POST publication has no session handle")
        require(self.active is None and self.post is not None,"close GET or no POST mission")
        a=self.post.claim(bank,tool,args)
        return await execute_local(self.post,a)


def code_pins():
    files=(HERE,HERE.parent/"local_mission_server.py",get.HERE,
           HERE.parent/"mission_catalog.py",launcher.HERE,launcher.runner.HERE,
           Path(launcher.authority.__file__),Path(launcher.runner.candidate.__file__))
    return {p.name:digest(p.read_bytes()) for p in files}


def get_parameters(folder,row):
    from mcp.client.stdio import StdioServerParameters
    return StdioServerParameters(command=sys.executable,
        args=["-I","-B",str(get.HERE),"--bundle",str(folder),
              "--approval-sha256",row["approval"]],cwd=str(get.HERE.parent),
        env=launcher.worker_environment())


class GetActor:
    def __init__(self,name,row,folder,runtime):
        self.name,self.row,self.folder,self.runtime=name,row,folder,runtime
        self.names=[row["prefix"]+"_"+t for t in row["tools"]]
        self.ready=asyncio.get_running_loop().create_future()
        self.queue=asyncio.Queue(maxsize=1)
        self.task=None
        self.calls=0

    async def start(self):
        self.task=asyncio.create_task(self.run())
        await asyncio.shield(self.ready)

    async def run(self):
        from mcp import Client
        seconds=min(self.row["seconds"],
                    (expiry(self.row["expires"])-datetime.now(timezone.utc)).total_seconds(),
                    (self.runtime.expires-datetime.now(timezone.utc)).total_seconds())
        current=None
        try:
            require(seconds>0,"expired session")
            async with asyncio.timeout(seconds):
                async with Client(get_parameters(self.folder,self.row),
                                  read_timeout_seconds=self.row["seconds"]) as client:
                    inv=(await client.list_tools()).tools
                    require(len(inv)==len(SPECS) and {t.name for t in inv}==
                            {self.row["prefix"]+"_"+n for n in SPECS},"inventory mismatch")
                    require((self.folder/"dispatch.started").read_text(encoding="ascii")==
                            self.row["approval"],"dispatch marker mismatch")
                    audit=self.folder/"audit.jsonl"
                    require(not audit.exists() or not any(parse(l).get("event")=="reserved"
                            for l in audit.read_bytes().splitlines()),"dispatch during discovery")
                    self.ready.set_result(True)
                    while True:
                        item=await self.queue.get()
                        if item is None:
                            break
                        tool,args,current=item
                        self.runtime.check()
                        r=await client.call_tool(tool,args)
                        result=r.structured_content
                        require(isinstance(result,dict),"missing structured result")
                        private_save(self.folder/("call-%03d.json"%self.calls),
                                     dict(tool=tool,arguments=args,result=result))
                        require(not r.is_error,"MCP error")
                        if not current.done():
                            current.set_result(result)
                        current=None
        except BaseException:
            # Never retry; pending callers receive a generic failure.
            if not self.ready.done():
                self.ready.set_exception(ValueError("GET startup failed"))
            if current is not None and not current.done():
                current.set_exception(ValueError("GET execution failed"))
            while not self.queue.empty():
                item=self.queue.get_nowait()
                if item is not None and not item[2].done():
                    item[2].set_exception(ValueError("GET session stopped"))
            raise

    async def call(self,tool,args):
        require(self.task is not None and not self.task.done(),"GET session stopped")
        require(tool in self.names and type(args) is dict,"GET scope denied")
        spec=SPECS[tool[len(self.row["prefix"])+1:]]
        require(Draft202012Validator(spec.json_schema()).is_valid(args),"invalid arguments")
        require(self.calls<self.row["max_calls"],"GET call budget exhausted")
        self.calls+=1
        reply=asyncio.get_running_loop().create_future()
        await self.queue.put((tool,args,reply))
        try:
            result=await asyncio.shield(reply)
        except asyncio.CancelledError:
            # A cancelled caller cannot reuse a possibly dispatched operation.
            reply.cancel()
            self.task.cancel()
            raise
        return dict(status="result",session_id=self.name,bank_id=self.row["bank_id"],
                    tool=tool,result=result,technical="PENDING_SESSION_CLOSE",
                    semantic_acceptance="NOT_EVALUATED",remote_agent_acceptance="NOT_EVALUATED")

    async def close(self):
        task=self.task
        if task is None:
            return dict(status="blocked",reason="no_worker")
        if not task.done():
            await self.queue.put(None)
        try:
            await task
        except (Exception,asyncio.CancelledError):
            return dict(status="blocked",reason="GET_session_incomplete",session_id=self.name)
        until=time.monotonic()+5
        summary=self.folder/"get-session-summary.json"
        while not summary.is_file() and time.monotonic()<until:
            await asyncio.sleep(.05)
        try:
            s=parse(summary.read_bytes())
            audit=(self.folder/"audit.jsonl").read_bytes()
            events=[parse(l) for l in audit.splitlines()]
            reserves=[e for e in events if e.get("event")=="reserved"]
            settled=[e for e in events if e.get("event")=="settled"]
            closed=[e for e in events if e.get("event")=="closed"]
            require(s["mode"]=="local_public_get" and s["status"]=="STDIO_CLOSED"
                    and s["bank_id"]==self.row["bank_id"] and s["artifact"]==self.runtime.artifact
                    and not s["host_failure"] and s["outstanding"]==0
                    and s["audit_sha256"]==digest(audit)
                    and len(reserves)==len(settled)==s["requests"]<=self.row["requests"]
                    and all(e["method"]=="GET" for e in reserves)
                    and len(closed)==1 and closed[0]["unsettled"]==0
                    and sum(e["count"] for e in events if e["event"]=="bytes")==
                        s["decoded_bytes"]<=self.row["decoded_bytes"],"GET evidence incomplete")
            return dict(status="closed",session_id=self.name,requests=s["requests"],
                        decoded_bytes=s["decoded_bytes"],audit_sha256=s["audit_sha256"],
                        technical="GET_ACCOUNTING_PASS",receipt_binding="GET_V1_ACCOUNTING_ONLY",
                        semantic_acceptance="NOT_EVALUATED",remote_agent_acceptance="NOT_EVALUATED")
        except (OSError,ValueError,KeyError,TypeError):
            return dict(status="blocked",reason="GET_evidence_incomplete",session_id=self.name)


class ParallelRead(BaseModel):
    """One independently selected, already-authorized bank/session operation."""
    model_config=ConfigDict(extra="forbid")
    session_id:str
    bank_id:str
    mode:Literal["get","post"]
    tool:str
    arguments:dict[str,Any]
    operation_id:str|None=None


class Result(BaseModel):
    model_config=ConfigDict(extra="forbid")
    status:str
    data:dict[str,Any]


def build_server(runtime):
    from mcp.server.mcpserver import MCPServer
    from mcp.types import ToolAnnotations
    # The Backend owns request-scoped locks and lifetimes. The existing
    # standalone Runtime still uses its single reviewed local worker; preserve
    # its serialization without imposing that restriction on Backend sessions.
    concurrent=getattr(runtime,"concurrent_sessions",False) is True
    deferred=concurrent and callable(getattr(runtime,"queue_read",None)) and callable(getattr(runtime,"read_operation",None))
    lock=None if concurrent else asyncio.Lock()

    @asynccontextmanager
    async def lifespan(server):
        try:
            yield {}
        finally:
            if concurrent:
                await runtime.shutdown()
            else:
                await runtime.close()

    guidance=("Use session_id and bank_id to open, call or close each approved GET session; "
              "separate banks may remain active together. Select the matching POST action and session. "
              "For independent operations use call_parallel to dispatch them together within one request; "
              "each operation must name its own approved session, bank, mode, tool and arguments. "
              if concurrent else "Close GET before switching banks or calling POST. ")
    if deferred:
        guidance+=("Read calls register one operation and return its handle without waiting for bank traffic. "
                   "Use read_operation with its operation_id, bank_id and session_id; poll only while pending, "
                   "then acknowledge receipt after consuming the completed result. If a submission response is lost, "
                   "inspect list_routes delivery_operations; never repeat an ambiguous dispatch. "
                   "An optional caller UUID binds a repeated acknowledgement to the same operation, not a new execution. ")
    server=MCPServer("Shahab unified local public reads",lifespan=lifespan,
        instructions="Select an independently approved GET session or exact POST read. "
        +guidance+"No automatic retry. No tool grants authorization. Results are not semantic acceptance.")

    async def invoke(fn,*args):
        try:
            if lock is None:
                data=await fn(*args)
            else:
                async with lock:
                    data=await fn(*args)
            return Result(status="ok",data=data)
        except Exception as error:
            # Only fixed, verified source timeout classifications from the
            # Backend may reach the caller. Never return arbitrary exception text.
            reason=str(error)
            if type(error).__name__=="Denied" and reason in {"public_source_timeout","public_source_deadline_exceeded"}:
                return Result(status="blocked",data={"reason":reason})
            return Result(status="blocked",data={"reason":"scope_or_execution_denied"})

    async def list_routes()->Result:
        """Discover approved banks and tool schemas without starting workers."""
        try:
            if lock is None:
                data=runtime.inventory()
            else:
                async with lock:
                    data=runtime.inventory()
            return Result(status="ok",data=data)
        except Exception:
            return Result(status="blocked",data={})

    async def open_get(session_id:str,bank_id:str)->Result:
        """Start the selected reviewed bank GET session; consume its approval."""
        return await invoke(runtime.start,session_id,bank_id)

    async def call_get(session_id:str,bank_id:str,tool:str,arguments:dict[str,Any],operation_id:str|None=None)->Result:
        """Register a selected GET tool; poll its result when deferred, never replay a lost response."""
        if deferred:
            return await invoke(runtime.queue_read,session_id,bank_id,"get",tool,arguments,operation_id)
        return await invoke(runtime.call_get,session_id,bank_id,tool,arguments)

    async def close_get(session_id:str|None=None,bank_id:str|None=None)->Result:
        """Close the matching GET worker and verify its own settlement. Omit both only for one active GET."""
        if (session_id is None)!=(bank_id is None):
            return Result(status="blocked",data={"reason":"scope_or_execution_denied"})
        if session_id is None:
            return await invoke(runtime.close)
        return await invoke(runtime.close,session_id,bank_id)

    async def call_post(bank_id:str,tool:str,arguments:dict[str,Any],session_id:str|None=None,operation_id:str|None=None)->Result:
        """Register the exact approved POST read and session; poll its result when deferred."""
        if deferred:
            if session_id is None:
                return Result(status="blocked",data={"reason":"scope_or_execution_denied"})
            return await invoke(runtime.queue_read,session_id,bank_id,"post",tool,arguments,operation_id)
        if session_id is None:
            return await invoke(runtime.call_post,bank_id,tool,arguments)
        return await invoke(runtime.call_post,bank_id,tool,arguments,session_id)

    async def read_operation(operation_id:str,session_id:str,bank_id:str,acknowledge:bool=False)->Result:
        """Read an existing operation status/result without network dispatch. Acknowledge only after receiving its result."""
        if not deferred:
            return Result(status="blocked",data={"reason":"scope_or_execution_denied"})
        return await invoke(runtime.read_operation,operation_id,session_id,bank_id,acknowledge)

    async def call_parallel(operations:list[ParallelRead])->Result:
        """Submit independent authorized GET/POST-read calls together. Each result carries its own session and status."""
        if not concurrent or not operations:
            return Result(status="blocked",data={"reason":"scope_or_execution_denied"})

        async def dispatch(op):
            if deferred:
                result=await invoke(runtime.queue_read,op.session_id,op.bank_id,op.mode,op.tool,op.arguments,op.operation_id)
            elif op.mode=="get":
                result=await invoke(runtime.call_get,op.session_id,op.bank_id,op.tool,op.arguments)
            else:
                result=await invoke(runtime.call_post,op.bank_id,op.tool,op.arguments,op.session_id)
            return dict(session_id=op.session_id,bank_id=op.bank_id,mode=op.mode,tool=op.tool,
                        status=result.status,data=result.data)

        # One carrier request is enough; the existing Backend checks and
        # serializes each session independently. Do not retry failed operations,
        # cancel unrelated banks on failure, or infer authority from a batch.
        results=await asyncio.gather(*(dispatch(op) for op in operations))
        return Result(status="ok",data={"results":results})

    fns=(list_routes,open_get,call_get,close_get,call_post)
    if concurrent:
        fns=(*fns,call_parallel)
    if deferred:
        fns=(*fns,read_operation)
    for fn in fns:
        server.add_tool(fn,structured_output=True,annotations=ToolAnnotations(
            readOnlyHint=True,destructiveHint=False,idempotentHint=fn==list_routes,
            openWorldHint=fn in (call_get,call_post,call_parallel)))
    return server


class DiscoveryOnly:
    """Same public tool surface; no approvals, process launch or bank calls."""
    def __init__(self):
        # No-dispatch discovery verifies the same installed candidate and complete
        # manifest, not an obsolete hardcoded release. It grants no C02 authority.
        candidate=launcher.runner.candidate
        raw=candidate.MANIFEST.read_bytes()
        identity=parse(raw)
        launcher.runner.verify(version=candidate.VERSION,
            wheel=identity["wheel"]["sha256"],manifest=digest(raw),
            lock=identity["lock"]["sha256"])

    def inventory(self):
        return dict(mode="DISCOVERY_ONLY", bank_dispatch_enabled=False,
                    get_sessions=[],post_actions=[],active_get=None,
                    standard_tools=sorted(SPECS),runtime="shahab-unified-local")

    async def start(self,*args):
        raise ValueError("discovery only")

    call_get=start
    call_post=start

    async def close(self,*args):
        if args:
            raise ValueError("discovery only")
        return dict(status="no_active_get")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--manifest",type=Path)
    mode.add_argument("--discovery-only",action="store_true")
    p.add_argument("--manifest-sha256")
    a=p.parse_args()
    try:
        require((a.discovery_only and not a.manifest_sha256) or
                (a.manifest is not None and a.manifest_sha256 is not None), "invalid startup mode")
        runtime=DiscoveryOnly() if a.discovery_only else Runtime(a.manifest,a.manifest_sha256)
        build_server(runtime).run(transport="stdio")
        return 0
    except Exception as exc:
        print("Unified runtime stopped: "+type(exc).__name__,file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
