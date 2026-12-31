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

    def _serve(self,browser):
        upstream=None
        with self._lock:
            if self._stopping.is_set():
                return
            self._streams.add(browser)
        try:
            browser.settimeout(max(.001,self._queue.remaining()))
            host=_parse_connect(_headers(browser))
            lease=self._queue.consume(host)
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
            self._denied.add((sid,rid))
            self.call("Fetch.failRequest",{"requestId":rid,"errorReason":"BlockedByClient"},session_id=sid)
        elif method=="Target.detachedFromTarget":
            sid=params.get("sessionId")
            if sid in self._sessions:
                self._armed.discard(sid)
                self._sessions.pop(sid)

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


def _chromium_args(config,profile,port):
    """Normal Chromium with native TLS and sandbox enabled, no stealth."""
    return [str(config.executable),"--headless=new","--disable-background-networking",
            "--disable-sync","--disable-component-update","--disable-extensions",
            "--disable-quic","--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
            "--no-first-run","--no-default-browser-check",
            f"--proxy-server=http://127.0.0.1:{port}","--proxy-bypass-list=<-loopback>",
            "--remote-debugging-port=0","--remote-debugging-address=127.0.0.1",
            f"--user-data-dir={profile}","about:blank"]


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
            self._process=subprocess.Popen(_chromium_args(self._config,self._profile.name,self._bridge.port),
                                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                           start_new_session=True)
            portfile=Path(self._profile.name)/"DevToolsActivePort"
            while not portfile.is_file():
                if self._process.poll() is not None:
                    _unavailable()
                time.sleep(min(.05,self._remaining()))
            port=int(portfile.read_text().splitlines()[0])
            if not 0<port<=65535:
                _unavailable()
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/json/version",timeout=self._remaining()) as stream:
                wsurl=json.load(stream)["webSocketDebuggerUrl"]
            parsed=urlsplit(wsurl)
            if parsed.scheme!="ws" or parsed.hostname!="127.0.0.1" or parsed.port!=port:
                _unavailable()
            self._connection=connect(wsurl,proxy=None,open_timeout=self._remaining(),close_timeout=1)
            self._controller=DefaultDenyCdpController(self._connection,self._config.expires_at)
            self._controller.arm()
            if not self.deny_ready:
                _unavailable()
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
        for resource in (bridge,controller,connection):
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
