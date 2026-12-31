"""Offline worker policy fixture; real Linux Chromium smoke is opt-in CI."""
import json
import os
import sys
import time
import unittest
from dataclasses import replace
from pathlib import Path

from shahab_mcp_core.ordinary_browser_worker import (
    ChromiumWorkerConfig, ChromiumIsolatedRuntime, DefaultDenyCdpController,
    OrdinaryChromiumProvider, WorkerConnectLease, WorkerLeaseQueue,
    _parse_connect, _chromium_args, verify_local_worker_isolation,
)
from shahab_mcp_core.public_navigation_adapter import OrdinaryBrowserProviderError


class WorkerPolicyTests(unittest.TestCase):
    def setUp(self):
        self.now=1000.
        self.queue=WorkerLeaseQueue("ctx",1010.,clock=lambda:self.now)
        self.lease=WorkerConnectLease("ctx","lease-1","public.example.com","8.8.8.8",1005.)

    def test_unarmed_connect_denied_and_lease_single_use(self):
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.queue.consume("public.example.com")
        self.queue.arm(self.lease)
        self.assertEqual(self.queue.consume("public.example.com"),self.lease)
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.queue.consume("public.example.com")
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.queue.arm(self.lease)

    def test_mismatch_private_pin_and_expiry_denied(self):
        for changes in (dict(context_id="other"),dict(host="localhost"),
                        dict(host="outside.example.com:443"),dict(pinned_public_ip="10.0.0.1"),
                        dict(pinned_public_ip="127.0.0.1"),dict(expires_at=1011.),dict(expires_at=999.)):
            with self.subTest(changes=changes),self.assertRaises(OrdinaryBrowserProviderError):
                self.queue.arm(replace(self.lease,**changes))
        self.queue.arm(self.lease)
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.queue.consume("outside.example.com")
        self.now=1005.
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.queue.consume("public.example.com")
        self.queue.close()
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.queue.arm(replace(self.lease,lease_id="new",expires_at=1008.))

    def test_connect_only_https_exact_host(self):
        self.assertEqual(_parse_connect(b"CONNECT public.example.com:443 HTTP/1.1\r\nHost: public.example.com:443\r\nProxy-Connection: keep-alive\r\n\r\n"),
                         "public.example.com")
        for raw in (b"GET https://public.example.com/ HTTP/1.1\r\nHost: public.example.com\r\n\r\n",
                    b"CONNECT 127.0.0.1:443 HTTP/1.1\r\nHost: 127.0.0.1:443\r\n\r\n",
                    b"CONNECT public.example.com:80 HTTP/1.1\r\nHost: public.example.com:80\r\n\r\n",
                    b"CONNECT public.example.com:443 HTTP/1.1\r\nHost: outside.example.com:443\r\n\r\n",
                    b"CONNECT public.example.com:443 HTTP/1.1\r\nHost: public.example.com:443\r\nHost: public.example.com:443\r\n\r\n",
                    b"CONNECT public.example.com:443 HTTP/1.1\r\nHost: public.example.com:443\r\nContent-Length: 5\r\n\r\n",
                    b"CONNECT public.example.com:443 HTTP/1.1\r\nHost: public.example.com:443\r\nProxy-Authorization: secret\r\n\r\n"):
            with self.subTest(raw=raw),self.assertRaises(OrdinaryBrowserProviderError):
                _parse_connect(raw)

    def test_worker_cannot_start_in_unverified_host_environment(self):
        config=ChromiumWorkerConfig("ctx",1001,123,Path("/browser"),"a"*64,
                                    Path("/gateway.sock"),"secret",Path("/profile"),time.time()+5)
        with self.assertRaisesRegex(OrdinaryBrowserProviderError,"provider_unavailable"):
            verify_local_worker_isolation(config)
        runtime=ChromiumIsolatedRuntime(config)
        self.assertFalse(runtime.provider_available)
        provider=OrdinaryChromiumProvider(runtime)
        self.assertFalse(provider.available)
        with self.assertRaisesRegex(OrdinaryBrowserProviderError,"provider_unavailable"):
            provider.observe_public_document("ctx")
        self.assertFalse(provider.verify_navigation_receipt(None,None))
        self.assertNotIn("secret",repr(config))

    def test_chromium_args_no_unsafe_sandbox_cookie_or_fingerprint_override(self):
        config=ChromiumWorkerConfig("ctx",1001,123,Path("/browser"),"a"*64,
                                    Path("/gateway.sock"),"secret",Path("/profile"),time.time()+5)
        args=_chromium_args(config,"/tmp/profile",32000)
        flat=" ".join(args)
        self.assertIn("--proxy-server=http://127.0.0.1:32000",args)
        self.assertIn("about:blank",args)
        for prohibited in ("--no-sandbox","--ignore-certificate-errors","--user-agent",
                           "secret","cookie","stealth","--disable-web-security"):
            self.assertNotIn(prohibited,flat)


class FakeCdp:
    """Pure protocol fixture, not evidence of real Chromium safety."""
    def __init__(self,kind="page",fail_method=None):
        self.sent=[]
        self.events=[]
        self.kind=kind
        self.fail_method=fail_method

    def send(self,raw):
        frame=json.loads(raw)
        self.sent.append(frame)
        method=frame["method"]
        if method=="Target.setAutoAttach" and "sessionId" not in frame:
            self.events.append(dict(method="Target.attachedToTarget",
                params=dict(sessionId="session1",targetInfo=dict(type=self.kind,targetId="page1"),
                            waitingForDebugger=True)))
        result=dict(targetInfos=[dict(type=self.kind,targetId="page1")]) if method=="Target.getTargets" else {}
        reply=dict(id=frame["id"],result=result)
        if method==self.fail_method:
            reply=dict(id=frame["id"],error=dict(message="fixture unsupported"))
        self.events.append(reply)

    def recv(self,timeout):
        if not self.events:
            raise TimeoutError()
        return json.dumps(self.events.pop(0))


class DefaultDenyCdpFixtureTests(unittest.TestCase):
    def _controller(self,**kwargs):
        ws=FakeCdp(**kwargs)
        return ws,DefaultDenyCdpController(ws,time.time()+5)

    def test_recursive_attachment_arms_fetch_before_resume_and_fail_all(self):
        ws,c=self._controller()
        c.arm()
        self.assertTrue(c.ready)
        methods=[x["method"] for x in ws.sent]
        self.assertLess(methods.index("Fetch.enable"),methods.index("Runtime.runIfWaitingForDebugger"))
        ws.events.append(dict(method="Fetch.requestPaused",sessionId="session1",params=dict(requestId="req1")))
        c._pump()
        self.assertIn("Fetch.failRequest",[x["method"] for x in ws.sent])
        self.assertNotIn("Fetch.continueRequest",[x["method"] for x in ws.sent])
        ws.events.append(dict(method="Fetch.requestPaused",sessionId="session1",params=dict(requestId="req1")))
        with self.assertRaises(OrdinaryBrowserProviderError):
            c._pump()

    def test_unknown_or_unsupported_target_prevents_ready(self):
        for kwargs in (dict(kind="unknown"),dict(fail_method="Fetch.enable"),
                       dict(fail_method="Target.setAutoAttach")):
            with self.subTest(kwargs=kwargs):
                _,c=self._controller(**kwargs)
                with self.assertRaises(OrdinaryBrowserProviderError):
                    c.arm()
                self.assertFalse(c.ready)

    def test_browser_owned_ui_frame_is_gated_but_never_counts_as_public_page(self):
        ws,c=self._controller(kind="browser_ui")
        with self.assertRaises(OrdinaryBrowserProviderError):c.arm()
        methods=[x["method"] for x in ws.sent]
        self.assertLess(methods.index("Fetch.enable"),methods.index("Runtime.runIfWaitingForDebugger"))
        self.assertNotIn("Fetch.continueRequest",methods)
        self.assertFalse(c.ready)

    def test_default_deny_cdp_rejects_continue_and_disarming_commands(self):
        ws,c=self._controller()
        c.arm()
        before=len(ws.sent)
        for method,params in (
            ("Fetch.continueRequest",{"requestId":"x"}),
            ("Page.navigate",{"url":"https://outside.example.com/"}),
            ("Runtime.evaluate",{"expression":"anything"}),
            ("Target.setAutoAttach",{"autoAttach":False}),
            ("Fetch.enable",{"patterns":[]}),
        ):
            with self.subTest(method=method),self.assertRaises(OrdinaryBrowserProviderError):
                c.call(method,params)
        self.assertEqual(len(ws.sent),before)

    def test_unknown_paused_target_denied_and_no_continuation(self):
        ws,c=self._controller()
        c.arm()
        ws.events.append(dict(method="Fetch.requestPaused",sessionId="not-armed",params=dict(requestId="r")))
        with self.assertRaises(OrdinaryBrowserProviderError):
            c._pump()
        self.assertNotIn("Fetch.continueRequest",[x["method"] for x in ws.sent])


@unittest.skipUnless(sys.platform.startswith("linux") and os.environ.get("SHAHAB_ORDINARY_WORKER_SMOKE")=="1",
                     "opt-in only inside independently verified Linux network-none nonroot read-only worker")
class RealChromiumDenySmoke(unittest.TestCase):
    """Real process startup baseline; never navigates to an external site."""
    def test_real_isolated_chromium_startup_default_deny_and_close(self):
        config=ChromiumWorkerConfig(
            "ci-fixture",os.geteuid(),int(os.environ["SHAHAB_HOST_NETNS_INODE"]),
            Path(os.environ["SHAHAB_CHROMIUM_EXE"]),os.environ["SHAHAB_CHROMIUM_SHA256"],
            Path(os.environ["SHAHAB_GATEWAY_SOCKET"]),"offline-unused-fixture",
            Path(os.environ["SHAHAB_PROFILE_TMPFS"]),time.time()+90)
        runtime=ChromiumIsolatedRuntime(config)
        # CI-only data-free diagnostic. Preserve the actual fail-closed path;
        # report exception class, function and source line, never URLs or secrets.
        faults=[]
        def trace(frame,event,arg):
            if event=="exception" and frame.f_globals.get("__name__")=="shahab_mcp_core.ordinary_browser_worker":
                faults.append((frame.f_code.co_name,frame.f_lineno,arg[0].__name__))
                if frame.f_code.co_name=="_pump":
                    kind=frame.f_locals.get("kind")
                    if isinstance(kind,str) and kind.isascii() and kind.replace("_", "").isalnum():
                        faults.append(("target-kind",kind,"duplicate",frame.f_locals.get("sid") in frame.f_locals["self"]._sessions))
            return trace
        sys.settrace(trace)
        try:
            runtime.start()
            self.assertTrue(runtime.deny_ready)
            self.assertFalse(runtime.provider_available)
        except Exception:
            print("Worker fail-closed diagnostic:",faults[-30:],flush=True)
            raise
        finally:
            sys.settrace(None)
            runtime.close()
        self.assertFalse(runtime.deny_ready)
        self.assertTrue(runtime.cleanup_complete)


if __name__=="__main__":
    unittest.main()
