"""Concrete isolated ordinary Chromium process, local CONNECT bridge and
fail-closed default-deny CDP baseline.

This is a worker-side transport/bootstrap, not an operational public-content
provider yet. A production Host must implement independent, per-request
SessionV2/C02 admission and settlement (including every iframe/worker,
redirect, response peer and request receipt) before any CDP request may
continue. The provided CDP controller deliberately FAILS every request. There
is no public/agent API for installing a grant or continuing a paused request.
No cookies/storage access, challenge solving, fingerprint/UA changes, TLS
MITM, browser sandbox disabling or direct network fallback.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import math
import os
import re
import select
import socket
import socketserver
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .public_navigation_adapter import OrdinaryBrowserProviderError
from .public_navigation import _public_pin

_PROTOCOL = "shahab-ordinary-connect-v1"
_HEADER_LIMIT = 16384  # local CONNECT protocol, not a source quota
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_BAD_SUFFIXES = {"localhost","local","internal","localdomain","test","invalid","onion","lan"}


def _unavailable():
    raise OrdinaryBrowserProviderError("ordinary_browser_provider_unavailable") from None


def _scope_denied():
    raise OrdinaryBrowserProviderError("ordinary_browser_scope_denied") from None


def _host(value):
    if not isinstance(value,str) or not _HOST.fullmatch(value):
        return False
    labels=value.split(".")
    return (len(labels)>1 and all(x and not x.startswith("-") and not x.endswith("-") for x in labels)
            and labels[-1].isalpha() and labels[-1] not in _BAD_SUFFIXES)


def _ident(value):
    return isinstance(value,str) and bool(value.strip())


def _time(value):
    try:
        return type(value) in (int,float) and math.isfinite(value)
    except OverflowError:
        return False


@dataclass(frozen=True, slots=True, repr=False)
class ChromiumWorkerConfig:
    context_id: str
    worker_uid: int
    host_network_namespace_inode: int
    executable: Path
    executable_sha256: str
    gateway_socket: Path
    gateway_secret: str
    profile_tmpfs: Path
    expires_at: float
    control_socket: Path | None = None
    ordinary_scope: dict | None = None
    verified_scope_sha256: str | None = None
    initial_probe: bool = False
    capture_projection: bool = False

    def __repr__(self):
        return "<ChromiumWorkerConfig redacted>"

    def __reduce_ex__(self,protocol):
        raise TypeError("ordinary_browser_config_not_serializable")


def _tmpfs_exact(path: Path) -> bool:
    """A dedicated tmpfs mount, not an ordinary writable disk directory."""
    try:
        for row in Path("/proc/self/mountinfo").read_text().splitlines():
            before, sep, after = row.partition(" - ")
            fields=before.split()
            tail=after.split()
            if sep and len(fields)>4 and tail and fields[4]==str(path) and tail[0]=="tmpfs":
                return True
    except OSError:
        pass
    return False


def verify_local_worker_isolation(config: ChromiumWorkerConfig, *, clock=time.time):
    """Independent local fail-closed checks in addition to Host OCI inspect.

    Never launch from Windows, a normal Linux host, a privileged or writable
    root container, a networked namespace, or a disk-backed browser profile.
    Host must separately verify exact container identity and UDS-only mount.
    """
    if type(config) is not ChromiumWorkerConfig or not sys.platform.startswith("linux"):
        _unavailable()
    try:
        if (not _ident(config.context_id) or type(config.worker_uid) is not int
                or config.worker_uid<=0 or os.geteuid()!=config.worker_uid
                or type(config.host_network_namespace_inode) is not int
                or config.host_network_namespace_inode<=0
                or os.stat("/proc/self/ns/net").st_ino==config.host_network_namespace_inode
                or set(x.name for x in Path("/sys/class/net").iterdir())!={"lo"}
                or not os.statvfs("/").f_flag & os.ST_RDONLY
                or not _time(config.expires_at) or config.expires_at<=clock()
                or not _ident(config.gateway_secret)
                or not isinstance(config.executable_sha256,str) or not _SHA.fullmatch(config.executable_sha256)):
            _unavailable()
        status=dict(line.split(":",1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
        if status.get("NoNewPrivs","").strip()!="1" or int(status.get("CapEff","-1").strip(),16)!=0:
            _unavailable()
        exe, gate, profile=config.executable,config.gateway_socket,config.profile_tmpfs
        if (any(not isinstance(p,Path) or not p.is_absolute() or p.is_symlink() or p.resolve()!=p
                for p in (exe,gate,profile)) or not exe.is_file() or not os.access(exe,os.X_OK)
                or not stat.S_ISSOCK(gate.stat().st_mode)
                or not profile.is_dir() or not _tmpfs_exact(profile)):
            _unavailable()
        with exe.open("rb") as stream:
            if stream.read(4)!=b"\x7fELF":
                _unavailable()  # actual immutable browser binary, never wrapper
            stream.seek(0)
            digest=hashlib.file_digest(stream,"sha256").hexdigest()
        if digest!=config.executable_sha256:
            _unavailable()
    except (OSError,ValueError,TypeError,AttributeError,OverflowError):
        _unavailable()


@dataclass(frozen=True, slots=True, repr=False)
class WorkerConnectLease:
    """Trusted Host-control grant; not an agent argument or browser header."""
    context_id: str
    lease_id: str
    host: str
    pinned_public_ip: str
    expires_at: float


class WorkerLeaseQueue:
    """One-use transport leases; browser cannot mint these."""
    def __init__(self, context_id, expires_at, *, clock=time.time):
        if not _ident(context_id) or not _time(expires_at):
            _scope_denied()
        self._context,self._expires,self._clock=context_id,expires_at,clock
        self._lock=threading.RLock()
        self._pending={}
        self._issued=set()
        self._closed=False

    def remaining(self):
        now=self._clock()
        return max(0,self._expires-now) if _time(now) else 0

    def arm(self,lease:WorkerConnectLease):
        with self._lock:
            if (self._closed or self.remaining()<=0 or type(lease) is not WorkerConnectLease
                    or lease.context_id!=self._context or not _ident(lease.lease_id)
                    or lease.lease_id in self._issued or not _host(lease.host)
                    or not _public_pin(lease.pinned_public_ip) or not _time(lease.expires_at)
                    or not self._clock()<lease.expires_at<=self._expires
                    or lease.host in self._pending):
                _scope_denied()
            self._issued.add(lease.lease_id)
            self._pending[lease.host]=lease

    def consume(self,host:str)->WorkerConnectLease:
        with self._lock:
            if self._closed or self.remaining()<=0 or not _host(host):
                _scope_denied()
            lease=self._pending.pop(host,None)
            if lease is None or lease.expires_at<=self._clock():
                _scope_denied()
            return lease

    def close(self):
        with self._lock:
            self._closed=True
            self._pending.clear()
            self._issued.clear()


def _parse_connect(raw:bytes)->str:
    """Only explicit HTTPS CONNECT to a canonical DNS host:443."""
    try:
        if not isinstance(raw,bytes) or not raw.endswith(b"\r\n\r\n") or len(raw)>_HEADER_LIMIT:
            _scope_denied()
        lines=raw[:-4].decode("ascii").split("\r\n")
        parts=lines[0].split(" ")
        if len(parts)!=3 or parts[0]!="CONNECT" or parts[2]!="HTTP/1.1" or not parts[1].endswith(":443"):
            _scope_denied()
        host=parts[1][:-4]
        if not _host(host):
            _scope_denied()
        seen={}
        for line in lines[1:]:
            name,sep,value=line.partition(":")
            if (not sep or not re.fullmatch(r"[A-Za-z0-9-]+",name)
                    or name.lower() in seen or any(ord(x)<32 and x!="\t" for x in value)):
                _scope_denied()
            seen[name.lower()]=value.strip()
        if (seen.get("host")!=parts[1] or "transfer-encoding" in seen
                or seen.get("content-length","0")!="0" or "proxy-authorization" in seen):
            _scope_denied()
        return host
    except (ValueError,UnicodeError,IndexError):
        _scope_denied()


def _headers(stream):
    data=bytearray()
    while len(data)<_HEADER_LIMIT:
        byte=stream.recv(1)
        if not byte:
            _scope_denied()
        data.extend(byte)
        if data.endswith(b"\r\n\r\n"):
            return bytes(data)
    _scope_denied()


class UnixGatewayClient:
    """Real AF_UNIX transport only, no DNS/TCP destination in worker."""
    def __init__(self,config:ChromiumWorkerConfig):
        self._config=config

    def connect(self,lease:WorkerConnectLease,timeout,on_open):
        if not sys.platform.startswith("linux") or type(lease) is not WorkerConnectLease:
            _unavailable()
        channel=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        try:
            on_open(channel)  # revocation can close even in-flight IPC
            channel.settimeout(timeout)
            channel.connect(str(self._config.gateway_socket))
            frame=dict(protocol=_PROTOCOL,context_id=self._config.context_id,
                       secret=self._config.gateway_secret,lease_id=lease.lease_id,host=lease.host)
            channel.sendall(json.dumps(frame,separators=(",",":")).encode("utf-8")+b"\n")
            reply=bytearray()
            while len(reply)<16 and not reply.endswith(b"\n"):
                byte=channel.recv(1)
                if not byte:
                    _scope_denied()
                reply.extend(byte)
            if reply!=b"OK\n":
                _scope_denied()
            return channel
        except Exception:
            channel.close()
            _scope_denied()



class UnixBrowserControlClient:
    """Private Worker control metadata to Host, never a browser/agent API.

    UID from kernel, same private socket directory, launch secret and strict
    increasing sequence. An ambiguous response closes the context, no retry.
    """
    _PROTOCOL="shahab-ordinary-control-v1"

    def __init__(self, config: ChromiumWorkerConfig, *, clock=time.time):
        if type(config) is not ChromiumWorkerConfig or not sys.platform.startswith("linux"):
            _unavailable()
        path=config.control_socket
        try:
            if (not isinstance(path,Path) or not path.is_absolute() or path.is_symlink()
                    or path.resolve()!=path or path.parent!=config.gateway_socket.parent or path==config.gateway_socket
                    or not stat.S_ISSOCK(path.stat().st_mode) or path.stat().st_uid!=config.worker_uid
                    or stat.S_IMODE(path.stat().st_mode)!=0o600):
                _unavailable()
        except (OSError,AttributeError,TypeError):
            _unavailable()
        self._config=config; self._clock=clock; self._sequence=0
        self._lock=threading.RLock(); self._closed=False

    def _invoke(self,op,args):
        with self._lock:
            remaining=self._config.expires_at-self._clock()
            if self._closed or remaining<=0: _scope_denied()
            self._sequence+=1
            frame=dict(protocol=self._PROTOCOL,context_id=self._config.context_id,secret=self._config.gateway_secret,
                       sequence=self._sequence,op=op,args=args)
            try:
                raw=json.dumps(frame,separators=(",",":"),ensure_ascii=True).encode("ascii")+b"\n"
                if len(raw)>_HEADER_LIMIT: _scope_denied()
                with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as channel:
                    channel.settimeout(remaining); channel.connect(str(self._config.control_socket))
                    if struct.unpack("3i",channel.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]!=self._config.worker_uid:
                        _scope_denied()
                    channel.sendall(raw); line=bytearray()
                    while len(line)<_HEADER_LIMIT:
                        c=channel.recv(1)
                        if not c: _scope_denied()
                        if c==b"\n": break
                        line.extend(c)
                    else: _scope_denied()
                def unique(pairs):
                    out={}
                    for k,v in pairs:
                        if k in out: _scope_denied()
                        out[k]=v
                    return out
                reply=json.loads(line.decode("ascii"),object_pairs_hook=unique)
                if (type(reply) is not dict or type(reply.get("sequence")) is not int
                        or reply["sequence"]!=self._sequence or type(reply.get("ok")) is not bool):
                    _scope_denied()
                if not reply["ok"]:
                    if set(reply)!={"sequence","ok"} or op not in {"admit","connect"}: _scope_denied()
                    return None
                return reply
            except Exception:
                self._closed=True; _scope_denied()

    def ready(self, *, scope_sha256, rules_sha256, chromium_sha256):
        if not all(isinstance(v,str) and _SHA.fullmatch(v) for v in (scope_sha256,rules_sha256,chromium_sha256)):
            _scope_denied()
        reply=self._invoke("ready",dict(scope_sha256=scope_sha256,rules_sha256=rules_sha256,chromium_sha256=chromium_sha256))
        if reply is None or set(reply)!={"sequence","ok"}: self.close(); _scope_denied()

    def admit(self,*,request_id,url,method,resource_type,has_post_data):
        if not _ident(request_id) or not isinstance(url,str) or not isinstance(method,str) or not isinstance(resource_type,str) or type(has_post_data) is not bool:
            _scope_denied()
        reply=self._invoke("admit",dict(request_id=request_id,url=url,method=method,resource_type=resource_type,has_post_data=has_post_data))
        if reply is None:return None
        if set(reply)!={"sequence","ok","ceiling"} or type(reply["ceiling"]) is not int or reply["ceiling"]<=0:
            self.close(); _scope_denied()
        return reply["ceiling"]

    def lease(self,host):
        if not _host(host): _scope_denied()
        reply=self._invoke("connect",{"host":host})
        if reply is None:return None
        try:
            if set(reply)!={"sequence","ok","lease"} or type(reply["lease"]) is not dict: _scope_denied()
            lease=WorkerConnectLease(**reply["lease"])
            if (lease.context_id!=self._config.context_id or lease.host!=host or not _ident(lease.lease_id)
                    or not _public_pin(lease.pinned_public_ip) or not _time(lease.expires_at)
                    or not self._clock()<lease.expires_at<=self._config.expires_at):
                _scope_denied()
            return lease
        except Exception:
            self.close(); _scope_denied()

    def record(self,request_id,sequence,count):
        if not _ident(request_id) or type(sequence) is not int or sequence<=0 or type(count) is not int or count<0:
            _scope_denied()
        reply=self._invoke("record",dict(request_id=request_id,sequence=sequence,count=count))
        if reply is None or set(reply)!={"sequence","ok"}: self.close(); _scope_denied()

    def settle(self,*,request_id,response_bytes,outcome,tls_secure,cached,status):
        if (not _ident(request_id) or type(response_bytes) is not int or response_bytes<0
                or type(tls_secure) is not bool or type(cached) is not bool or type(status) is not int
                or outcome not in {"response","redirect","transport_error"}):
            _scope_denied()
        reply=self._invoke("settle",dict(request_id=request_id,response_bytes=response_bytes,outcome=outcome,tls_secure=tls_secure,cached=cached,status=status))
        if reply is None or set(reply)!={"sequence","ok"}: self.close(); _scope_denied()

    def confirm_noncontent(self,*,request_id,kind):
        # Only a data-free status tied to a verified settled root document.
        # No source text, hidden fields, cookie, URL or new authority.
        if not _ident(request_id) or kind not in {"intermediary","empty","no_discovery_links","interactive_blocked"}:
            _scope_denied()
        reply=self._invoke("noncontent",dict(request_id=request_id,kind=kind))
        if (reply is None or set(reply)!={"sequence","ok","remaining_requests"}
                or type(reply["remaining_requests"]) is not int or reply["remaining_requests"]<0):
            self.close();_scope_denied()
        return reply["remaining_requests"]

    def confirm_projection(self,*,request_id,projection_sha256,projection_bytes,visible_links):
        if not _ident(request_id) or not isinstance(projection_sha256,str) or not _SHA.fullmatch(projection_sha256) or type(projection_bytes) is not int or projection_bytes<=0 or type(visible_links) is not int or visible_links<=0:
            _scope_denied()
        reply=self._invoke("projection",dict(request_id=request_id,projection_sha256=projection_sha256,projection_bytes=projection_bytes,visible_links=visible_links))
        if reply is None or set(reply)!={"sequence","ok"}:self.close();_scope_denied()

    def close(self):
        with self._lock:self._closed=True

class _ThreadServer(socketserver.ThreadingTCPServer):
    daemon_threads=False
    block_on_close=True
    allow_reuse_address=False

    def handle_error(self,request,client_address):
        # Never write raw request/credential tracebacks to inherited stderr.
        pass


class _ProxyHandler(socketserver.BaseRequestHandler):
    def handle(self):
        self.server.bridge._serve(self.request)


class LoopbackConnectBridge:
    """Actual worker-local TCP CONNECT proxy; AF_UNIX only to external Host.

    Proxy has no host/DNS access. Each CONNECT must consume an already armed
    Host lease, then independently pass Host peer credential + reservation
    checks. The default runtime below NEVER arms leases or exposes this API
    to an agent. Only a real verified CDP admission controller may do so.
    """
    def __init__(self,config:ChromiumWorkerConfig,*,clock=time.time):
        self._config=config
        self._clock=clock
        self._queue=WorkerLeaseQueue(config.context_id,config.expires_at,clock=clock)
        self._gateway=UnixGatewayClient(config)
        self._control=None
        self._server=None
        self._thread=None
        self._stopping=threading.Event()
        self._lock=threading.RLock()
        self._streams=set()

    @property
    def port(self):
        if self._server is None:
            _unavailable()
        return self._server.server_address[1]

    def start(self):
        verify_local_worker_isolation(self._config,clock=self._clock)
        with self._lock:
            if self._server is not None or self._stopping.is_set():
                _scope_denied()
            server=_ThreadServer(("127.0.0.1",0),_ProxyHandler)
            server.bridge=self
            self._server=server
            self._thread=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.1},daemon=True)
            self._thread.start()

    def arm(self,lease):
        """Private trusted worker controller only; no public runtime entry."""
        if self._stopping.is_set():
            _scope_denied()
        self._queue.arm(lease)

    def activate_control(self,control):
        """Only after local native guard/Host READY, never from a browser header."""
        with self._lock:
            if self._control is not None or type(control) is not UnixBrowserControlClient or self._stopping.is_set():
                _scope_denied()
            self._control=control

    def _serve(self,browser):
        upstream=None
        with self._lock:
            if self._stopping.is_set():
                return
            self._streams.add(browser)
        try:
            browser.settimeout(max(.001,self._queue.remaining()))
            host=_parse_connect(_headers(browser))
            lease=self._control.lease(host) if self._control is not None else self._queue.consume(host)
            if lease is None:_scope_denied()
            timeout=min(self._queue.remaining(),lease.expires_at-self._clock())
            if timeout<=0 or self._stopping.is_set():
                _scope_denied()
            def on_open(channel):
                nonlocal upstream
                upstream=channel
                with self._lock:
                    if self._stopping.is_set():
                        _scope_denied()
                    self._streams.add(channel)
            connected=self._gateway.connect(lease,timeout,on_open)
            if connected is not upstream or self._stopping.is_set():
                _scope_denied()
            browser.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            while not self._stopping.is_set():
                left=min(self._queue.remaining(),lease.expires_at-self._clock())
                if left<=0:
                    break
                ready,_,_=select.select([browser,upstream],[],[],min(.2,left))
                for source in ready:
                    if self._stopping.is_set() or min(self._queue.remaining(),lease.expires_at-self._clock())<=0:
                        return
                    source.settimeout(max(.001,left))
                    chunk=source.recv(65536)
                    if not chunk:
                        return
                    dest=upstream if source is browser else browser
                    dest.settimeout(max(.001,left))
                    dest.sendall(chunk)
        except Exception:
            if upstream is None:
                try:
                    browser.sendall(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")
                except OSError:
                    pass
        finally:
            for stream in (browser,upstream):
                if stream is not None:
                    try:
                        stream.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    stream.close()
                    with self._lock:
                        self._streams.discard(stream)

    def close(self):
        self._stopping.set()
        self._queue.close()
        with self._lock:
            for stream in tuple(self._streams):
                try:
                    stream.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                stream.close()
            server,thread=self._server,self._thread
        if server is not None:
            if thread is not None and thread.is_alive():
                server.shutdown()
            server.server_close()
        if thread is not None and thread is not threading.current_thread():
            thread.join()
        self._server=self._thread=None


class DefaultDenyCdpController:
    """Concrete local Chromium CDP all-target arming with NO continue branch.

    This startup controller is intentionally not an operational browser gate.
    Real Host integration must later enforce all-target admission/receipt.
    Here every HTTP/s request paused by Fetch is failed, all other target
    types cannot silently get external connectivity (network-none + empty
    proxy lease queue). Missing/unsupported CDP safety primitives fail startup.
    """
    # Chromium 156 introduces browser-owned UI frames (browser_ui). They are
    # NOT public pages; nevertheless arm Network/Fetch before resume and deny
    # every request just like other frame targets. Never treat one as content.
    _NETWORK_TYPES={"page","iframe","worker","shared_worker","service_worker","browser_ui"}
    _CONTROL_TYPES={"tab"}
    _ALLOWED_METHODS={"Target.setAutoAttach","Target.setDiscoverTargets","Target.getTargets",
                      "Network.enable","Fetch.enable","Fetch.failRequest",
                      "Runtime.runIfWaitingForDebugger"}

    def __init__(self,connection,deadline):
        self._ws,self._deadline=connection,deadline
        self._seq=0
        self._replies={}
        self._sessions={}
        self._kinds={}
        self._active_http={}
        self._network_urls={}
        self._control=None
        self._initial_url=None
        self._initial_started=False
        self._initial_settlement=None
        self._initial_receipt=None
        self._initial_observation=None
        self._initial_terminal=None
        self._armed=set()
        self._denied=set()
        self.ready=False

    def _remaining(self):
        remaining=self._deadline-time.time()
        if remaining<=0:
            _unavailable()
        return remaining

    def call(self,method,params=None,*,session_id=None):
        # No continuation, Page.navigate, arbitrary Runtime.evaluate, cookie
        # or session commands can pass through this default-deny controller.
        if method not in self._ALLOWED_METHODS:
            _scope_denied()
        if method=="Target.setAutoAttach" and params!={"autoAttach":True,"waitForDebuggerOnStart":True,"flatten":True}:
            _scope_denied()
        if method=="Fetch.enable" and params!={"patterns":[{"urlPattern":"*","requestStage":"Request"}]}:
            _scope_denied()
        return self._send(method,params,session_id=session_id)

    def _send(self,method,params=None,*,session_id=None):
        self._seq+=1
        request_id=self._seq
        frame={"id":request_id,"method":method,"params":params or {}}
        if session_id is not None:
            frame["sessionId"]=session_id
        self._ws.send(json.dumps(frame))
        while request_id not in self._replies:
            self._pump()
        result=self._replies.pop(request_id)
        if "error" in result:
            _unavailable()
        return result.get("result",{})

    def _pump(self,timeout=None):
        left=self._remaining()
        event=json.loads(self._ws.recv(timeout=left if timeout is None else min(left,timeout)))
        if "id" in event:
            self._replies[event["id"]]=event
            return
        method=event.get("method")
        params=event.get("params",{})
        if method=="Target.attachedToTarget":
            sid=params["sessionId"]
            info=params["targetInfo"]
            kind=info["type"]
            if sid in self._sessions or kind not in self._NETWORK_TYPES|self._CONTROL_TYPES:
                _unavailable()
            self._sessions[sid]=info["targetId"]
            self._kinds[sid]=kind
            # Parent/child auto-attach recursively before debugger resume.
            self.call("Target.setAutoAttach",{"autoAttach":True,"waitForDebuggerOnStart":True,"flatten":True},
                      session_id=sid)
            if kind in self._NETWORK_TYPES:
                self.call("Network.enable",session_id=sid)
                self.call("Fetch.enable",{"patterns":[{"urlPattern":"*","requestStage":"Request"}]},
                          session_id=sid)
            self._armed.add(sid)
            if params.get("waitingForDebugger"):
                self.call("Runtime.runIfWaitingForDebugger",session_id=sid)
        elif method=="Fetch.requestPaused":
            sid=event.get("sessionId")
            rid=params.get("requestId")
            if sid not in self._sessions or not isinstance(rid,str) or (sid,rid) in self._denied:
                _unavailable()
            self._denied.add((sid,rid))  # seen identity, regardless of disposition
            control=self._control
            network_id=params.get("networkId")
            request=params.get("request",{})
            verb=request.get("method");url=request.get("url");kind=params.get("resourceType")
            has_data=bool(request.get("hasPostData") or "postData" in request or request.get("postDataEntries"))
            if (control is None or not self.ready or sid not in self._armed or self._kinds.get(sid)=="browser_ui"
                    or not _ident(network_id) or not isinstance(url,str) or not url.startswith("https://")
                    or verb not in {"GET","OPTIONS"} or not _ident(kind) or has_data
                    or (sid,network_id) in self._active_http):
                self.call("Fetch.failRequest",{"requestId":rid,"errorReason":"BlockedByClient"},session_id=sid)
                return
            request_id=f"{sid}:{rid}"
            ceiling=control.admit(request_id=request_id,url=url,method=verb,resource_type=kind,has_post_data=False)
            if ceiling is None:
                self.call("Fetch.failRequest",{"requestId":rid,"errorReason":"BlockedByClient"},session_id=sid)
                return
            # Only the exact paused CDP request may continue. No URL/header/
            # method substitution, no direct socket and no arbitrary command.
            if url==self._initial_url and kind=="Document":
                self._initial_receipt=None
                self._initial_settlement=None
                self._initial_observation=None
                self._initial_terminal=None
            self._active_http[(sid,network_id)]={"id":request_id,"url":url,"kind":kind,"ceiling":ceiling,"count":0,"seq":1,"response":None,"loader_id":None}
            self._network_urls[(sid,network_id)]=url
            self._send("Fetch.continueRequest",{"requestId":rid},session_id=sid)
        elif method=="Target.detachedFromTarget":
            sid=params.get("sessionId")
            if any(key[0]==sid for key in self._active_http):_unavailable()
            if sid in self._sessions:
                self._armed.discard(sid)
                self._sessions.pop(sid)
                self._kinds.pop(sid,None)
        elif self._control is not None and method.startswith("Network."):
            self._network_event(method,event.get("sessionId"),params)

    def activate_control(self,control,initial_url):
        if (not self.ready or self._control is not None or type(control) is not UnixBrowserControlClient
                or not isinstance(initial_url,str) or not initial_url.startswith("https://")):
            _scope_denied()
        self._control=control
        self._initial_url=initial_url

    def navigate_initial(self):
        """Trusted Host probe only; signed initial URL, no agent URL argument."""
        if not self.ready or self._control is None or self._initial_started:_scope_denied()
        pages=[sid for sid,kind in self._kinds.items() if kind=="page" and sid in self._armed]
        if len(pages)!=1:_unavailable()
        self._initial_started=True
        result=self._send("Page.navigate",{"url":self._initial_url},session_id=pages[0])
        if result.get("errorText"):
            while self._active_http and self._remaining()>0:
                try:self._pump(timeout=min(.2,self._remaining()))
                except TimeoutError:continue
            return "transport_error"
        return "navigation_started"

    @staticmethod
    def _response_metadata(response):
        if type(response) is not dict or type(response.get("status")) not in {int,float} or not float(response["status"]).is_integer():
            _unavailable()
        return (int(response["status"]),response.get("securityState")=="secure",
                bool(response.get("fromDiskCache") or response.get("fromServiceWorker") or response.get("fromPrefetchCache")))

    def _settle_network(self,key,outcome,response=None):
        row=self._active_http.get(key)
        if row is None:_unavailable()
        metadata=self._response_metadata(response) if response is not None else row["response"]
        if outcome=="transport_error": metadata=(0,False,False)
        if metadata is None:_unavailable()
        status,tls,cached=metadata
        self._control.settle(request_id=row["id"],response_bytes=row["count"],outcome=outcome,
                             tls_secure=tls,cached=cached,status=status)
        self._active_http.pop(key)
        if row["url"]==self._initial_url and row["kind"]=="Document":
            self._initial_settlement=outcome
            if outcome=="response" and 200<=status<300 and tls and not cached and _ident(row["loader_id"]):
                self._initial_receipt=dict(request_id=row["id"],loader_id=row["loader_id"],ceiling=row["ceiling"],status=status)
            else:self._initial_receipt=None

    def _network_event(self,method,sid,params):
        key=(sid,params.get("requestId"))
        if method=="Network.requestWillBeSent":
            url=params.get("request",{}).get("url")
            if "redirectResponse" in params and key in self._active_http:
                # Redirect response is committed before a next-hop fresh event.
                self._settle_network(key,"redirect",params["redirectResponse"])
            if isinstance(url,str):self._network_urls[key]=url
        elif method=="Network.responseReceived":
            response=params.get("response",{})
            url=response.get("url","")
            if key in self._active_http:
                row=self._active_http[key]
                if url!=row["url"]:_unavailable()
                row["response"]=self._response_metadata(response)
                row["loader_id"]=params.get("loaderId")
            elif isinstance(url,str) and url.startswith(("http://","https://")):
                # Never accept uncorrelated real browser traffic.
                _unavailable()
        elif method=="Network.dataReceived":
            row=self._active_http.get(key)
            if row is not None:
                count=params.get("dataLength")
                if type(count) is not int or count<0 or row["count"]+count>row["ceiling"]:_unavailable()
                self._control.record(row["id"],row["seq"],count)
                row["count"]+=count;row["seq"]+=1
            elif str(self._network_urls.get(key,"")).startswith(("http://","https://")):
                _unavailable()
        elif method=="Network.loadingFinished":
            if key in self._active_http:self._settle_network(key,"response")
            elif str(self._network_urls.get(key,"")).startswith(("http://","https://")):_unavailable()
            self._network_urls.pop(key,None)
        elif method=="Network.loadingFailed":
            if key in self._active_http:self._settle_network(key,"transport_error")
            self._network_urls.pop(key,None)
        elif method in {"Network.webSocketHandshakeResponseReceived","Network.webTransportConnectionEstablished"}:
            # Native rules deny these before the wire; any actual established
            # alternate transport proves enforcement broken, terminate.
            _unavailable()

    def observe_initial_public_projection(self):
        """Fixed DOM-only projection of the current native TLS root receipt.
        No script/source HTML, storage, cookie, hidden fields or arbitrary URL.
        Caller may wait for the browser's ordinary automatic transfer.
        """
        from .ordinary_browser_projection import VISIBLE_DOM_EXPRESSION,classify_initial_public_dom
        receipt=self._initial_receipt
        if self._control is None or receipt is None or self._active_http:return None
        pages=[sid for sid,kind in self._kinds.items() if kind=="page" and sid in self._armed]
        if len(pages)!=1:_unavailable()
        sid=pages[0]
        frame=self._send("Page.getFrameTree",{},session_id=sid).get("frameTree",{}).get("frame",{})
        if frame.get("url")!=self._initial_url or frame.get("loaderId")!=receipt["loader_id"]:return None
        world=self._send("Page.createIsolatedWorld",{"frameId":frame["id"],"worldName":"shahab-visible-public","grantUniveralAccess":False},session_id=sid)
        context_id=world.get("executionContextId")
        if type(context_id) is not int:_unavailable()
        result=self._send("Runtime.evaluate",{"expression":VISIBLE_DOM_EXPRESSION,"contextId":context_id,"returnByValue":True},session_id=sid)
        if result.get("exceptionDetails"):_unavailable()
        if receipt is not self._initial_receipt or self._active_http:return None
        kind,projection=classify_initial_public_dom(result.get("result",{}).get("value"),expected_url=self._initial_url,ceiling=receipt["ceiling"])
        if projection is None:
            observed=(receipt["request_id"],kind)
            if self._initial_observation is None or self._initial_observation[:2]!=observed:
                remaining=self._control.confirm_noncontent(request_id=receipt["request_id"],kind=kind)
                self._initial_observation=(*observed,remaining)
            else:
                remaining=self._initial_observation[2]
            if kind=="interactive_blocked":
                self._initial_terminal="interactive_blocked"
            elif kind=="intermediary" and remaining==0:
                self._initial_terminal="intermediary_budget_exhausted"
            return None
        self._control.confirm_projection(request_id=receipt["request_id"],projection_sha256=projection.projection_sha256,
            projection_bytes=projection.projection_bytes,visible_links=projection.data["visible_link_count"])
        return projection

    def arm(self):
        self.call("Target.setAutoAttach",{"autoAttach":True,"waitForDebuggerOnStart":True,"flatten":True})
        self.call("Target.setDiscoverTargets",{"discover":True})
        targets=self.call("Target.getTargets").get("targetInfos",[])
        attached=set(self._sessions.values())
        if (not targets or not any(t.get("type")=="page" for t in targets)
                or any(t.get("type") not in self._NETWORK_TYPES|self._CONTROL_TYPES
                       or t.get("targetId") not in attached for t in targets)
                or set(self._sessions)!=self._armed):
            _unavailable()
        self.ready=True

    def close(self):
        self.ready=False
        try:
            # Send-only close, never wait for stalled CDP/renderer replies.
            self._seq+=1
            self._ws.send(json.dumps({"id":self._seq,"method":"Browser.close","params":{}}))
        except Exception:
            pass


def _chromium_args(config,profile,port,guard_directory=None):
    """Normal Chromium with native TLS and sandbox enabled, no stealth."""
    extensions=(["--disable-extensions"] if guard_directory is None else
                [f"--disable-extensions-except={guard_directory}",f"--load-extension={guard_directory}"])
    return [str(config.executable),"--headless=new","--disable-background-networking",
            "--disable-sync","--disable-component-update",*extensions,
            "--disable-quic","--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
            "--no-first-run","--no-default-browser-check",
            f"--proxy-server=http://127.0.0.1:{port}","--proxy-bypass-list=<-loopback>",
            "--remote-debugging-port=0","--remote-debugging-address=127.0.0.1",
            f"--user-data-dir={profile}","about:blank"]


def _verify_internal_browser_status(port,plan,deadline):
    """Fixed local debug pages only, no source permission or arbitrary JS.

    Called before any Host control readiness/lease. Native TLS and sandbox
    remain intact, and the external proxy queue is empty during this check.
    """
    from websockets.sync.client import connect
    from .ordinary_browser_native_guard import GUARD_VERIFICATION_URL,verify_native_guard_report
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def remaining():
        left=deadline-time.time()
        if left<=0:_unavailable()
        return left
    def pages():
        with opener.open(f"http://127.0.0.1:{port}/json/list",timeout=remaining()) as stream:
            return json.load(stream)
    target=next((t for t in pages() if t.get("type")=="page"),None)
    if target is None:_unavailable()
    wsurl=target["webSocketDebuggerUrl"];url=urlsplit(wsurl)
    if url.scheme!="ws" or url.hostname!="127.0.0.1" or url.port!=port:_unavailable()
    target_id=target["id"]
    with connect(wsurl,proxy=None,open_timeout=remaining(),close_timeout=1) as ws:
        seq=0
        def call(method,params):
            nonlocal seq
            seq+=1
            ws.send(json.dumps({"id":seq,"method":method,"params":params}))
            while remaining()>0:
                result=json.loads(ws.recv(timeout=remaining()))
                if result.get("id")==seq:
                    if result.get("error") or result.get("result",{}).get("errorText"):_unavailable()
                    return result.get("result",{})
            _unavailable()
        def visit(fixed_url,verify):
            call("Page.navigate",{"url":fixed_url})
            while remaining()>0:
                current=next((p for p in pages() if p.get("id")==target_id),None)
                if current and current.get("url")==fixed_url:
                    value=call("Runtime.evaluate",{"expression":"document.body?.innerText || ''","returnByValue":True})
                    text=value.get("result",{}).get("value","")
                    if isinstance(text,str) and verify(text):return
                time.sleep(min(.05,remaining()))
            _unavailable()
        visit(GUARD_VERIFICATION_URL,lambda text:verify_native_guard_report(plan,text))
        visit("chrome://sandbox/",lambda text: all(re.search(pattern," ".join(text.split()),re.I) for pattern in (
            r"Layer 1 Sandbox\s*:?\s*Namespace",r"PID namespaces?\s*:?\s*Yes",
            r"Network namespaces?\s*:?\s*Yes",r"Seccomp-BPF sandbox\s*:?\s*Yes",
            r"You are adequately sandboxed\.")))
        visit("about:blank",lambda text:True)
    return True


class ChromiumIsolatedRuntime:
    """Real process/bootstrap in locally verified Linux worker isolation.

    The Host must separately attest OCI settings and launch the worker in
    network=none. This class never accepts raw URL/agent input and never sets
    a provider available flag merely from a successful Chromium startup.
    """
    def __init__(self,config:ChromiumWorkerConfig):
        self._config=config
        self._bridge=None
        self._profile=None
        self._guard_directory=None
        self._guard_verified=False
        self._initial_probe_outcome=None
        self._initial_projection=None
        self._control=None
        self._process=None
        self._connection=None
        self._controller=None
        self._stopped=False
        self._stop_event=threading.Event()
        self._close_lock=threading.RLock()
        self._monitor_thread=None
        self._cleanup_complete=False

    @property
    def deny_ready(self):
        return (not self._stopped and self._controller is not None and self._controller.ready
                and self._process is not None and self._process.poll() is None)

    @property
    def initial_projection(self):
        return self._initial_projection

    @property
    def initial_probe_outcome(self):
        if self._initial_probe_outcome in {"interactive_blocked","intermediary_budget_exhausted"}:
            return self._initial_probe_outcome
        if self._controller is not None and self._controller._initial_settlement is not None:
            return self._controller._initial_settlement
        return self._initial_probe_outcome

    @property
    def guard_verified(self):
        return self.deny_ready and self._guard_verified

    @property
    def cleanup_complete(self):
        return self._cleanup_complete

    @property
    def provider_available(self):
        # No operational Host admission/receipt binding is implemented here.
        # Never change based on fixture results or merely running Chromium.
        return False

    def _remaining(self):
        remaining=self._config.expires_at-time.time()
        if remaining<=0:
            _unavailable()
        return remaining

    def start(self):
        if self._stopped or self._process is not None:
            _unavailable()
        verify_local_worker_isolation(self._config)
        try:
            from importlib.metadata import version
            if version("websockets")!="17.2":
                _unavailable()
            from websockets.sync.client import connect
            self._bridge=LoopbackConnectBridge(self._config)
            self._bridge.start()
            self._profile=tempfile.TemporaryDirectory(prefix="shahab-ordinary-",dir=self._config.profile_tmpfs)
            plan=None
            if self._config.ordinary_scope is not None or self._config.verified_scope_sha256 is not None:
                from .ordinary_browser_native_guard import compile_native_guard,materialize_native_guard
                plan=compile_native_guard(self._config.ordinary_scope,verified_scope_sha256=self._config.verified_scope_sha256)
                self._guard_directory=tempfile.TemporaryDirectory(prefix="shahab-native-guard-",dir=self._config.profile_tmpfs)
                materialize_native_guard(plan,Path(self._guard_directory.name))
            if (type(self._config.initial_probe) is not bool or type(self._config.capture_projection) is not bool
                    or (self._config.initial_probe and self._config.control_socket is None)
                    or (self._config.capture_projection and not self._config.initial_probe)):_unavailable()
            if self._config.control_socket is not None and plan is None:_unavailable()
            home=Path(self._profile.name)
            env=dict(os.environ,HOME=str(home),XDG_CONFIG_HOME=str(home/"config"),XDG_CACHE_HOME=str(home/"cache"))
            self._process=subprocess.Popen(_chromium_args(self._config,self._profile.name,self._bridge.port,
                                           self._guard_directory.name if self._guard_directory else None),
                                           env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                           start_new_session=True)
            portfile=Path(self._profile.name)/"DevToolsActivePort"
            while not portfile.is_file():
                if self._process.poll() is not None:
                    _unavailable()
                time.sleep(min(.05,self._remaining()))
            port=int(portfile.read_text().splitlines()[0])
            if not 0<port<=65535:
                _unavailable()
            if plan is not None:
                self._guard_verified=_verify_internal_browser_status(port,plan,self._config.expires_at)
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/json/version",timeout=self._remaining()) as stream:
                wsurl=json.load(stream)["webSocketDebuggerUrl"]
            parsed=urlsplit(wsurl)
            if parsed.scheme!="ws" or parsed.hostname!="127.0.0.1" or parsed.port!=port:
                _unavailable()
            self._connection=connect(wsurl,proxy=None,open_timeout=self._remaining(),close_timeout=1)
            self._controller=DefaultDenyCdpController(self._connection,self._config.expires_at)
            self._controller.arm()
            if not self.deny_ready or (plan is not None and not self.guard_verified):
                _unavailable()
            if self._config.control_socket is not None:
                self._control=UnixBrowserControlClient(self._config)
                self._control.ready(scope_sha256=plan.authority_sha256,rules_sha256=plan.rules_sha256,
                                    chromium_sha256=self._config.executable_sha256)
                self._controller.activate_control(self._control,self._config.ordinary_scope["initial_url"])
                self._bridge.activate_control(self._control)
                if self._config.initial_probe:
                    self._initial_probe_outcome=self._controller.navigate_initial()
                    if self._config.capture_projection:
                        while self._remaining()>0 and self.initial_probe_outcome!="transport_error":
                            self._initial_projection=self._controller.observe_initial_public_projection()
                            if self._initial_projection is not None:break
                            if self._controller._initial_terminal is not None:
                                self._initial_probe_outcome=self._controller._initial_terminal
                                break
                            try:self._controller._pump(timeout=min(.1,self._remaining()))
                            except TimeoutError:continue
                        if self._initial_projection is None and self._initial_probe_outcome not in {"interactive_blocked","intermediary_budget_exhausted"}:_unavailable()
            self._monitor_thread=threading.Thread(target=self._monitor,daemon=True)
            self._monitor_thread.start()
        except Exception:
            try:
                self.close()
            finally:
                _unavailable()

    def _monitor(self):
        """Enforce terminal lifetime and keep arming/denying new targets."""
        try:
            while not self._stop_event.is_set():
                if self._config.expires_at<=time.time() or self._process.poll() is not None:
                    break
                try:
                    self._controller._pump(timeout=.2)
                except TimeoutError:
                    continue
        except Exception:
            pass
        if not self._stop_event.is_set():
            try:
                self.close()
            except OrdinaryBrowserProviderError:
                pass

    def close(self):
        with self._close_lock:
            if self._stopped:
                return
            self._stopped=True
            self._stop_event.set()
            bridge,controller,connection,process,profile,monitor=(
                self._bridge,self._controller,self._connection,self._process,self._profile,self._monitor_thread)
        failed=False
        # Always attempt all cleanup actions even if one fails.
        for resource in (bridge,controller,connection,self._control):
            if resource is not None:
                try:
                    resource.close()  # sole CONNECT route first
                except Exception:
                    failed=True
        if process is not None:
            import signal
            try:
                # Entire group in private worker PID namespace only.
                try:
                    os.killpg(process.pid,signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass
                # Parent exit alone doesn't prove all descendants exited.
                try:
                    os.killpg(process.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=2)
            except Exception:
                failed=True
        if monitor is not None and monitor is not threading.current_thread():
            monitor.join(timeout=2)
            if monitor.is_alive():
                failed=True
        if self._guard_directory is not None:
            try:self._guard_directory.cleanup()
            except Exception:failed=True
        if profile is not None:
            try:
                profile.cleanup()
            except Exception:
                failed=True
        self._process=self._controller=self._connection=self._profile=self._bridge=None
        self._cleanup_complete=not failed
        if failed:
            _unavailable()


class OrdinaryChromiumProvider:
    """Concrete runtime-bound provider boundary, disabled without real gate.

    It deliberately cannot project (even about:blank), click or verify a
    public receipt from the default-deny runtime. No fixture-only state can
    turn it into a live provider. This must be wired to independently tested
    complete Host admission/receipt orchestration before exposure.
    """
    def __init__(self,runtime:ChromiumIsolatedRuntime):
        if type(runtime) is not ChromiumIsolatedRuntime:
            _unavailable()
        self._runtime=runtime

    @property
    def available(self):
        return self._runtime.provider_available

    def observe_public_document(self,context_id):
        _unavailable()

    def revalidate_visible_link(self,**kwargs):
        _unavailable()

    def click_exact_visible_link(self,authorization):
        _unavailable()

    def verify_navigation_receipt(self,receipt,authorization):
        return False
