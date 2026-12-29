"""G53 controlled regressions; no live bank evidence is asserted here."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import httpx
from jsonschema import Draft202012Validator
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.contracts import TOOL_BY_NAME
from shahab_mcp_core.profile import RuntimeConfig
from shahab_mcp_core.source import SourceClient, SourceError
from shahab_mcp_core.parsers import parse_document, parse_public_news, parse_rss
from test_core import profile
from test_read_flow import fixture, host, write
from test_p17_get_page_count import rule_for
import independent_mcp_launcher as launcher


class ExecutionBounds(unittest.TestCase):
    def test_delivery_schema_and_real_sdk_positive_integers(self):
        from inspect import signature
        from pydantic import TypeAdapter, ValidationError
        from shahab_mcp_core.server import _handler_for
        adapter=SimpleNamespace(bank=SimpleNamespace(read_contracts={}))
        for name, argument, value, other in (
            ("services","limit",251,{}),("read_page","max_chars",50001,{"page_id":"observed"}),
            ("read_document","max_rows",1201,{"document_id":"observed"})
        ):
            spec=TOOL_BY_NAME[name]
            schema=spec.json_schema()
            self.assertTrue(Draft202012Validator(schema).is_valid({argument:value,**other}))
            self.assertFalse(Draft202012Validator(schema).is_valid({argument:0,**other}))
            actual=signature(_handler_for(adapter,spec)).parameters[argument].annotation
            self.assertEqual(TypeAdapter(actual).validate_python(value),value)
            with self.assertRaises(ValidationError):
                TypeAdapter(actual).validate_python(0)

    def test_no_hidden_source_count_or_contact_count(self):
        with tempfile.TemporaryDirectory() as td:
            urls=[f"https://bank.example.test/contact/{n}" for n in range(53)]
            p=profile(Path(td),source_routes={"contact":urls})
            calls=[]
            def respond(req):
                calls.append(str(req.url))
                n=int(req.url.path.rsplit("/",1)[1])
                html="".join(f'<a href="tel:021{n:03d}{k:05d}">phone</a>' for k in range(4))
                return httpx.Response(200,headers={"content-type":"text/html"},text=html)
            client=SourceClient(p,transport=httpx.MockTransport(respond))
            try:
                adapter=GenericBankAdapter(p,client=client)
                result=adapter.call("contact",{"channel_type":"phone"})
                self.assertEqual(result.status,"ok")
                self.assertEqual(calls,urls)
                self.assertEqual(len(result.sources),53)
                self.assertEqual(len(result.data["items"]),212)
            finally: client.close()

    def test_authority_exhaustion_remains_terminal_for_route(self):
        with tempfile.TemporaryDirectory() as td:
            urls=[f"https://bank.example.test/contact/{n}" for n in range(53)]
            p=profile(Path(td),source_routes={"contact":urls})
            adapter=GenericBankAdapter(p)
            with patch.object(adapter,"_fetch",side_effect=SourceError("request_budget_exhausted")) as fetch:
                result=adapter.call("contact",{})
                self.assertEqual(result.status,"blocked")
                self.assertEqual(fetch.call_count,1)
                self.assertEqual(result.sources[0]["error_code"],"request_budget_exhausted")
            adapter.client.close()

    def test_per_source_deadline_does_not_end_the_mission(self):
        with tempfile.TemporaryDirectory() as td:
            urls=["https://bank.example.test/services/slow","https://bank.example.test/services/ok"]
            p=profile(Path(td),source_routes={"services":urls},selectors={"service_card":".service"})
            clock=[0.0]
            calls=[]
            def respond(req):
                calls.append(str(req.url))
                if str(req.url)==urls[0]:
                    clock[0]+=p.profile.runtime.timeout_seconds+1
                    raise httpx.ReadTimeout("controlled source timeout",request=req)
                return httpx.Response(200,headers={"content-type":"text/html"},
                    text='<main><div class="service"><a href="/loan">Loan</a></div></main>')
            client=SourceClient(p,transport=httpx.MockTransport(respond),monotonic_clock=lambda:clock[0])
            try:
                result=GenericBankAdapter(p,client=client).call("services",{})
                self.assertEqual(calls,urls)
                self.assertEqual(result.status,"partial")
                self.assertEqual(result.freshness,"live")
                self.assertEqual(result.sources[-1]["error_code"],"deadline_exceeded")
                self.assertEqual(result.sources[-1]["transport_kind"],"ReadTimeout")
                self.assertEqual(result.sources[-1]["network_attempts"],1)
                self.assertEqual(result.sources[-1]["response_body_bytes"],0)
                self.assertEqual(len(result.data["items"]),1)
            finally:client.close()

    def test_no_hidden_result_or_news_candidate_cap(self):
        with tempfile.TemporaryDirectory() as td:
            p=profile(Path(td),category_routes={
                f"category_{n}":[f"https://bank.example.test/{n}"] for n in range(251)
            },selectors={"news_item":"article"})
            adapter=GenericBankAdapter(p)
            result=adapter.call("categories",{"limit":251})
            self.assertEqual(len(result.data["items"]),251)
            raw="".join(f'<article><h2><a href="/news/{n}">News {n}</a></h2></article>' for n in range(506)).encode()
            rows=parse_public_news(raw,url="https://bank.example.test/news",
                profile=p.profile,source_sha256="a"*64,observed_at="2026-01-01T00:00:00Z")
            self.assertEqual(len(rows),506)
            self.assertTrue(rows[-1]["url"].endswith("/505"))
            xml=("<rss><channel>"+"".join(f"<item><title>News {n}</title></item>" for n in range(121))+"</channel></rss>").encode()
            feed=parse_rss(xml,feed_url="https://bank.example.test/feed",profile=p.profile,
                source_sha256="a"*64,observed_at="2026-01-01T00:00:00Z",limit=121)
            self.assertEqual(len(feed),121)
            csv=b"id\n"+b"".join(f"{n}\n".encode() for n in range(1200))
            data=parse_document(csv,url="https://bank.example.test/data.csv",content_type="text/csv",max_rows=1201)
            self.assertEqual(len(data["rows"]),1201)
            self.assertFalse(data["truncated"])
            adapter.client.close()

    def test_explicit_delivery_text_and_full_service_detail(self):
        with tempfile.TemporaryDirectory() as td:
            p=profile(Path(td))
            html="<main>"+("x"*41000)+" final-marker</main>"
            client=SourceClient(p,transport=httpx.MockTransport(lambda req:httpx.Response(
                200,headers={"content-type":"text/html"},text=html)))
            adapter=GenericBankAdapter(p,client=client)
            try:
                row=adapter.registry.put("services","service","https://bank.example.test/service",
                    {"title":"fixture"},"service_id")
                result=adapter.call("service_details",{"service_id":row["service_id"]})
                self.assertEqual(result.status,"ok")
                self.assertTrue(result.data["text"].endswith("final-marker"))
                self.assertFalse(result.data["text_truncated"])
                page=adapter.registry.values("pages")[0]
                limited=adapter.call("read_page",{"page_id":page["page_id"],"max_chars":100})
                self.assertTrue(limited.data["text_truncated"])
                full=adapter.call("read_page",{"page_id":page["page_id"],"max_chars":42000})
                self.assertTrue(full.data["text"].endswith("final-marker"))
            finally:client.close()

    def test_approved_profile_limits_not_fixed_experimental_maxima(self):
        cfg=RuntimeConfig(timeout_seconds=90,connect_timeout_seconds=25,
                          max_response_bytes=25_000_000,max_redirects=10)
        self.assertEqual(cfg.timeout_seconds,90)
        self.assertEqual(cfg.connect_timeout_seconds,25)
        self.assertEqual(cfg.max_response_bytes,25_000_000)
        with self.assertRaises(ValueError):RuntimeConfig(timeout_seconds=float("inf"))
        with self.assertRaises(ValueError):RuntimeConfig(connect_timeout_seconds=0)

    def test_post_explicit_contract_limits_and_host_budget(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            p, plan, _, path, config=fixture(root,paging="page",pages=21)
            p["requests"]=21
            host.validate(p,plan,profile_from(config),path,config)
            # Legacy Host denies excess actual dispatches, not a potential
            # plan length before the first authorized read.
            p["requests"]=20
            host.validate(p,plan,profile_from(config),path,config)
            p["requests"]=6
            p["response_bytes"]=4_000_000
            p["total_bytes"]=24_000_000
            raw=json.loads(config.read_bytes())
            raw["runtime"]["max_response_bytes"]=4_000_000
            p["profile_sha256"]=host.digest(write(config,raw))
            rule=rule_for(p,6)
            rule["ttl"]=601
            rule["max_bytes"]=4_000_000
            host.validate(p,plan,profile_from(config),path,config)
            p["requests"]=5
            with self.assertRaises(ValueError):host.validate(p,plan,profile_from(config),path,config)
            # Explicit page budget can exceed the old 2048 ceiling; actual
            # Host requests and resource policy still govern dispatch.
            rule["pages"]=rule["resources"]["pages"]=2049
            p["requests"]=2049
            host.validate(p,plan,profile_from(config),path,config)
            p["requests"]=2048
            with self.assertRaises(ValueError):host.validate(p,plan,profile_from(config),path,config)

    def test_worker_gate_uses_existing_deadline_not_five_seconds(self):
        with tempfile.TemporaryDirectory() as td:
            gate=Path(td)/"launcher-ready"
            identity=gate.with_name("worker-identity")
            clock=[0.0]
            child=SimpleNamespace(pid=12345,poll=lambda:None)
            def tick(_):
                clock[0]+=1.0
                if clock[0]==6:
                    identity.write_text(f"{child.pid} {os.getpid()}",encoding="ascii")
            with patch.object(launcher.time,"monotonic",side_effect=lambda:clock[0]),patch.object(launcher.time,"sleep",side_effect=tick):
                self.assertEqual(launcher.release_worker(None,child,gate,10.0),child.pid)
            self.assertTrue(gate.is_file())
        with tempfile.TemporaryDirectory() as td:
            gate=Path(td)/"launcher-ready";clock=[0.0]
            with patch.object(launcher.time,"monotonic",side_effect=lambda:clock[0]),patch.object(launcher.time,"sleep",side_effect=lambda _:clock.__setitem__(0,clock[0]+1.0)):
                with self.assertRaises(ValueError):launcher.release_worker(None,child,gate,3.0)
            self.assertFalse(gate.exists())


def profile_from(path):
    from shahab_mcp_core.profile import load_profile
    return load_profile(path).profile
