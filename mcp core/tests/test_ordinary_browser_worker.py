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
    OrdinaryChromiumProvider, WorkerConnectLease, WorkerLeaseQueue, UnixBrowserControlClient,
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


class ControlledCdpFixtureTests(unittest.TestCase):
    """Decision and event correlation only; actual native network is separate."""
    def setUp(self):
        from unittest.mock import Mock
        self.ws=FakeCdp();self.c=DefaultDenyCdpController(self.ws,time.time()+10);self.c.arm()
        self.control=object.__new__(UnixBrowserControlClient)
        self.control.admit=Mock(return_value=100);self.control.record=Mock();self.control.settle=Mock()
        self.c.activate_control(self.control,"https://public.example.com/")
    def event(self,method,params):
        self.ws.events.append(dict(method=method,sessionId="session1",params=params));self.c._pump()
    def pause(self,rid="r",network="n",method="GET",url="https://public.example.com/"):
        self.event("Fetch.requestPaused",dict(requestId=rid,networkId=network,request={"url":url,"method":method},resourceType="Document"))
    def test_positive_continue_only_after_control_admit_and_settle_actual_events(self):
        self.pause()
        self.control.admit.assert_called_once_with(request_id="session1:r",url="https://public.example.com/",method="GET",resource_type="Document",has_post_data=False)
        self.assertIn("Fetch.continueRequest",[x["method"] for x in self.ws.sent])
        with self.assertRaises(OrdinaryBrowserProviderError):self.c.call("Fetch.continueRequest",{"requestId":"other"})
        self.event("Network.responseReceived",dict(requestId="n",response=dict(url="https://public.example.com/",status=200,securityState="secure")))
        self.event("Network.dataReceived",dict(requestId="n",dataLength=20))
        self.event("Network.loadingFinished",dict(requestId="n"))
        self.control.record.assert_called_once_with("session1:r",1,20)
        self.control.settle.assert_called_once_with(request_id="session1:r",response_bytes=20,outcome="response",tls_secure=True,cached=False,status=200)
    def test_noncontent_terminal_only_after_actual_signed_budget_observation(self):
        from unittest.mock import Mock,patch
        root="https://public.example.com/"
        self.c._initial_receipt=dict(request_id="root-1",loader_id="loader",ceiling=4096,status=200)
        obs=dict(url=root,title="Transferring to the website",text="Please wait",anchors=[],challenge=False)
        def reply(method,*args,**kw):
            if method=="Page.getFrameTree":return {"frameTree":{"frame":{"url":root,"loaderId":"loader","id":"frame"}}}
            if method=="Page.createIsolatedWorld":return {"executionContextId":1}
            if method=="Runtime.evaluate":return {"result":{"value":obs}}
            raise AssertionError(method)
        self.control.confirm_noncontent=Mock(return_value=1)
        with patch.object(self.c,"_send",side_effect=reply):
            self.assertIsNone(self.c.observe_initial_public_projection())
            self.assertIsNone(self.c._initial_terminal)
            self.control.confirm_noncontent.assert_called_once_with(request_id="root-1",kind="intermediary")
            # A new independently settled root receipt is not a replay.
            self.c._initial_receipt=dict(request_id="root-2",loader_id="loader",ceiling=4096,status=200)
            self.control.confirm_noncontent.return_value=0
            self.assertIsNone(self.c.observe_initial_public_projection())
            self.assertEqual(self.c._initial_terminal,"intermediary_budget_exhausted")
            self.control.confirm_noncontent.assert_called_with(request_id="root-2",kind="intermediary")
        # A settled HTTP response must not overwrite the typed noncontent
        # terminal outcome returned by the actual Worker entrypoint.
        runtime=ChromiumIsolatedRuntime(None)
        runtime._controller=self.c
        self.c._initial_settlement="response"
        runtime._initial_probe_outcome=self.c._initial_terminal
        self.assertEqual(runtime.initial_probe_outcome,"intermediary_budget_exhausted")

    def test_denied_write_and_unadmitted_response_or_alternate_handshake_fail_closed(self):
        self.pause(method="POST")
        self.control.admit.assert_not_called()
        self.assertNotIn("Fetch.continueRequest",[x["method"] for x in self.ws.sent])
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.event("Network.responseReceived",dict(requestId="unknown",response=dict(url="https://public.example.com/",status=200)))
        with self.assertRaises(OrdinaryBrowserProviderError):
            self.event("Network.webSocketHandshakeResponseReceived",dict(requestId="other"))
    def test_decoded_budget_overflow_never_settles_as_success(self):
        self.pause()
        with self.assertRaises(OrdinaryBrowserProviderError):self.event("Network.dataReceived",dict(requestId="n",dataLength=101))
        self.control.record.assert_not_called()
        self.control.settle.assert_not_called()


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

    def test_real_worker_guard_identity_and_sandbox_before_control(self):
        import hashlib
        from datetime import datetime,timezone,timedelta
        now=datetime.now(timezone.utc);root="https://public.example.com/"
        scope={"origin":root.rstrip("/"),"initial_url":root,"public_ip":"8.8.8.8",
               "approved_at":(now-timedelta(seconds=10)).isoformat(),"expires_at":(now+timedelta(seconds=120)).isoformat(),
               "navigation_rules":[{"path":"/","allowed_query_names":[]}],
               "resource_rules":[{"path":"/style.css","allowed_query_names":[],"resource_types":["Stylesheet"],"methods":["GET"]}],
               "worker":{"image_id":"sha256:"+"a"*64,"chromium_sha256":os.environ["SHAHAB_CHROMIUM_SHA256"],
                         "seccomp_sha256":"b"*64,"uid":os.geteuid(),"gid":os.getegid(),"memory_bytes":1073741824,
                         "pids_limit":256,"cpu_nanos":2000000000,"tmpfs_bytes":268435456,"shm_bytes":134217728},
               "wire_budget":{"total_bytes":1000,"per_connection_bytes":500}}
        digest=hashlib.sha256(json.dumps(scope,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        config=ChromiumWorkerConfig("ci-guard",os.geteuid(),int(os.environ["SHAHAB_HOST_NETNS_INODE"]),
            Path(os.environ["SHAHAB_CHROMIUM_EXE"]),os.environ["SHAHAB_CHROMIUM_SHA256"],
            Path(os.environ["SHAHAB_GATEWAY_SOCKET"]),"offline-unused-fixture",Path(os.environ["SHAHAB_PROFILE_TMPFS"]),time.time()+90,
            ordinary_scope=scope,verified_scope_sha256=digest)
        runtime=ChromiumIsolatedRuntime(config)
        try:
            runtime.start()
            self.assertTrue(runtime.guard_verified)
            self.assertFalse(runtime.provider_available)
        finally:
            runtime.close()
        self.assertTrue(runtime.cleanup_complete)


if __name__=="__main__":
    unittest.main()
