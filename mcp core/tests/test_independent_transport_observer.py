from __future__ import annotations
import hashlib, json, tempfile, unittest
from pathlib import Path
import httpx
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient, SourceError

class IndependentTransportObserver(httpx.BaseTransport):
    """Test-side record of requests actually handed to the outbound transport."""
    def __init__(self, responder):
        self._inner = httpx.MockTransport(responder)
        self.events = []
    def handle_request(self, request: httpx.Request) -> httpx.Response:
        event = {"sequence": len(self.events) + 1, "method": request.method, "url": str(request.url)}
        try:
            response = self._inner.handle_request(request)
        except BaseException as exc:
            event.update({"outcome": "exception", "exception_type": type(exc).__name__})
            self.events.append(event)
            raise
        event.update({"outcome": "response", "status_code": response.status_code})
        self.events.append(event)
        return response
    def close(self): self._inner.close()

def make_profile(root: Path, *, runtime: dict | None = None):
    data = {"schema_version":1,"bank_id":"observer_fixture","bank_name":"Observer Fixture","tool_prefix":"observer",
      "official_domains":["bank.example.test"],"base_url":"https://bank.example.test/","source_routes":{},"category_routes":{},"selectors":{},
      "runtime":{"state_dir":"state","evidence_dir":"evidence","cache_ttl_seconds":300,"max_redirects":2,**(runtime or {})}}
    path=root/"config"/"bank_profile.json";path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data),encoding="utf-8");return load_profile(path)

class IndependentTransportObserverTests(unittest.TestCase):
    def test_retry_cache_and_pre_send_denial_are_counted_at_transport(self):
        with tempfile.TemporaryDirectory() as td:
            calls=0
            def respond(request):
                nonlocal calls
                calls+=1
                return httpx.Response(503,headers={"content-type":"text/plain"},content=b"retry") if calls==1 else httpx.Response(200,headers={"content-type":"text/plain"},content=b"ok")
            observer=IndependentTransportObserver(respond);client=SourceClient(make_profile(Path(td)),transport=observer)
            result=client.fetch("https://bank.example.test/retry",accept="text/plain")
            self.assertEqual(result.body,b"ok")
            self.assertEqual(result.network_attempts,2)
            self.assertEqual(result.total_response_body_bytes,7)
            self.assertEqual([x["status_code"] for x in observer.events],[503,200])
            self.assertEqual(client.fetch("https://bank.example.test/retry",accept="text/plain",
                cache_authorizer=lambda result:result.sha256==hashlib.sha256(b"ok").hexdigest()).freshness,"cached")
            self.assertEqual(len(observer.events),2)
            with self.assertRaises(SourceError):client.fetch("https://attacker.example.test/",accept="text/plain")
            self.assertEqual(len(observer.events),2);client.close()

    def test_retry_bytes_share_one_response_budget_and_deadline_stops_next_attempt(self):
        with tempfile.TemporaryDirectory() as td:
            observer=IndependentTransportObserver(lambda request:
                httpx.Response(503,headers={"content-type":"text/plain"},content=b"1234")
                if len(observer.events)==0 else httpx.Response(200,headers={"content-type":"text/plain"},content=b"5678"))
            client=SourceClient(make_profile(Path(td)),transport=observer)
            with self.assertRaises(SourceError) as caught:
                client.fetch("https://bank.example.test/retry",accept="text/plain",max_bytes=7)
            self.assertEqual(caught.exception.code,"response_too_large")
            self.assertEqual(caught.exception.network_attempts,2)
            self.assertEqual(caught.exception.response_body_bytes,8)
            self.assertEqual(len(observer.events),2);client.close()

        with tempfile.TemporaryDirectory() as td:
            now=[0.0]
            observer=IndependentTransportObserver(lambda request:(now.__setitem__(0,100.0) or
                httpx.Response(503,headers={"content-type":"text/plain"},content=b"")))
            client=SourceClient(make_profile(Path(td),runtime={"timeout_seconds":10}),transport=observer,
                monotonic_clock=lambda:now[0])
            with self.assertRaises(SourceError) as caught:
                client.fetch("https://bank.example.test/retry",accept="text/plain")
            self.assertEqual(caught.exception.code,"deadline_exceeded")
            self.assertEqual(caught.exception.network_attempts,1)
            self.assertEqual(len(observer.events),1);client.close()

    def test_redirect_hops_and_denied_destination_are_observed(self):
        with tempfile.TemporaryDirectory() as td:
            def respond(request):
                return httpx.Response(302,headers={"location":"/final"}) if request.url.path=="/start" else httpx.Response(200,headers={"content-type":"text/plain"},content=b"final")
            observer=IndependentTransportObserver(respond);client=SourceClient(make_profile(Path(td)),transport=observer)
            self.assertEqual(client.fetch("https://bank.example.test/start",accept="text/plain",
                redirect_authorizer=lambda current,target,status,method: target=="https://bank.example.test/final" and status==302 and method=="GET").body,b"final")
            self.assertEqual([x["url"] for x in observer.events],["https://bank.example.test/start","https://bank.example.test/final"]);client.close()
        with tempfile.TemporaryDirectory() as td:
            observer=IndependentTransportObserver(lambda request:httpx.Response(302,headers={"location":"https://other.example.test/final"}))
            client=SourceClient(make_profile(Path(td)),transport=observer)
            with self.assertRaises(SourceError):client.fetch("https://bank.example.test/start",accept="text/plain")
            self.assertEqual(len(observer.events),1);self.assertEqual(observer.events[0]["status_code"],302);client.close()

    def test_exact_authorization_and_loop_stops_before_an_unapproved_next_request(self):
        with tempfile.TemporaryDirectory() as td:
            observer=IndependentTransportObserver(lambda request:httpx.Response(302,headers={"location":"/next"}))
            client=SourceClient(make_profile(Path(td)),transport=observer)
            with self.assertRaises(SourceError) as caught:
                client.fetch("https://bank.example.test/start",accept="text/plain",
                    redirect_authorizer=lambda current,target,status,method: target=="https://bank.example.test/other")
            self.assertEqual(caught.exception.code,"redirect_unauthorized")
            self.assertEqual(caught.exception.redirect_chain[0]["decision"],"denied")
            self.assertEqual(len(observer.events),1)
            client.close()
        with tempfile.TemporaryDirectory() as td:
            def cycle(request):
                return httpx.Response(302,headers={"location":"/start"})
            observer=IndependentTransportObserver(cycle)
            client=SourceClient(make_profile(Path(td)),transport=observer)
            with self.assertRaises(SourceError) as caught:
                client.fetch("https://bank.example.test/start",accept="text/plain",redirect_authorizer=lambda *args:True)
            self.assertEqual(caught.exception.code,"redirect_loop")
            self.assertEqual(len(observer.events),1)
            client.close()

    def test_authorized_replay_has_zero_transport_dispatches(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);replay=root/"replay";replay.mkdir();body=b"<main>offline capture</main>";digest=hashlib.sha256(body).hexdigest()
            (replay/"page.body").write_bytes(body)
            (replay/"page.json").write_text(json.dumps({"requested_url":"https://bank.example.test/page","url":"https://bank.example.test/page","status_code":200,"content_type":"text/html","response_bytes":len(body),"sha256":digest,"observed_at":"2026-12-03T10:00:00+00:00"}),encoding="utf-8")
            observer=IndependentTransportObserver(lambda request:httpx.Response(500,content=b"must not be called"))
            client=SourceClient(make_profile(root,runtime={"replay_directory":"replay"}),transport=observer)
            result=client.fetch("https://bank.example.test/page",replay_authorizer=lambda value:value.sha256==digest)
            self.assertEqual(result.freshness,"offline");self.assertEqual(result.sha256,digest);self.assertEqual(observer.events,[]);client.close()

    def test_replay_denial_does_not_fall_back_to_network(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);replay=root/"replay";replay.mkdir();body=b"captured";digest=hashlib.sha256(body).hexdigest()
            (replay/"page.body").write_bytes(body)
            (replay/"page.json").write_text(json.dumps({"requested_url":"https://bank.example.test/page","url":"https://bank.example.test/page",
                "status_code":200,"content_type":"text/plain","response_bytes":len(body),"sha256":digest,
                "observed_at":"2026-12-03T10:00:00+00:00"}),encoding="utf-8")
            observer=IndependentTransportObserver(lambda request:httpx.Response(200,headers={"content-type":"text/plain"},content=b"network fallback"))
            client=SourceClient(make_profile(root,runtime={"replay_directory":"replay"}),transport=observer)
            with self.assertRaises(SourceError) as caught:
                client.fetch("https://bank.example.test/page",accept="text/plain",replay_authorizer=lambda result:False)
            self.assertEqual(caught.exception.code,"replay_authorization_denied")
            self.assertEqual(observer.events,[]);client.close()

if __name__=="__main__":unittest.main(verbosity=2)
