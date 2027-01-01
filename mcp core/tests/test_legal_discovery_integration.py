"""Offline adapter entry point regression for signed public search, not live acceptance."""
import hashlib
import tempfile
import unittest
from pathlib import Path
import httpx
from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
from shahab_mcp_core.discovery import SiteDiscoveryAdapter
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.contracts import discovery_tools

FORM=b'<main><form id="search" action="/results" method="get"><input id="query" name="query" type="text" required></form></main>'
URL="https://example.test/"
CONTRACT={"source_url":URL,"source_sha256":hashlib.sha256(FORM).hexdigest(),"action_url":URL+"results","form_selector":"#search",
          "fields":{"query":{"kind":"text","required":True,"control_selector":"#query","max_length":80}},
          "query_bytes":512,"proof":{"kind":"form_get"}}

class Provider:
    def reserve_dispatch(self, **args): return "reserved"
    def record_response_bytes(self, reservation, count): return True
    def settle_dispatch(self, reservation, **kwargs): pass
    def authorize_redirect(self, **kwargs): return False
    def authorize_cache(self, **kwargs): return False
    def authorize_replay(self, **kwargs): return False

class LegalSearchIntegration(unittest.TestCase):
    def test_signed_search_exact_public_get_and_tamper(self):
        calls=[]
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            profile=SiteProfile(site_id="legal_site",site_name="Legal",official_domains=["example.test"],base_url=URL,
                public_search_contracts={"legal_search":CONTRACT},runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0))
            loaded=LoadedSiteProfile(profile,root/"site.json",root)
            def dispatch(req):
                calls.append((req.method,str(req.url)))
                if req.url.path=="/": body=FORM
                elif req.url.path=="/results": body=b"<main><h1>Public Law Result</h1></main>"
                else: raise AssertionError("unexpected destination")
                return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=body)
            source=SourceClient(loaded,transport=httpx.MockTransport(dispatch))
            self.addCleanup(source.close)
            adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=Provider())
            self.assertIn("search_public", {spec.name for spec in discovery_tools(profile)})
            before=adapter.call("search_public",{"page_id":"unknown","search_id":"legal_search","arguments_json":"{}"})
            self.assertEqual(before.status,"not_supported")
            self.assertFalse(calls)
            first=adapter.call("open_site",{})
            self.assertEqual(first.status,"ok",first.model_dump())
            self.assertEqual(first.data["public_searches"][0]["search_id"],"legal_search")
            page=first.data["page_id"]
            invalid=adapter.call("search_public",{"page_id":page,"search_id":"legal_search","arguments_json":"{\"query\":\"A\",\"query\":\"B\"}"})
            self.assertEqual(invalid.status,"error")
            self.assertEqual(len(calls),1)
            found=adapter.call("search_public",{"page_id":page,"search_id":"legal_search","arguments_json":"{\"query\":\"Central Bank\"}"})
            self.assertEqual(found.status,"ok",found.model_dump())
            self.assertIn("Public Law Result",found.data["text"])
            self.assertEqual(calls,[("GET",URL),("GET",URL+"results?query=Central+Bank")])
            raw=root/"evidence"/"raw"/(CONTRACT["source_sha256"]+".body")
            raw.write_bytes(FORM+b"changed")
            rejected=adapter.call("search_public",{"page_id":page,"search_id":"legal_search","arguments_json":"{\"query\":\"Central Bank\"}"})
            self.assertEqual(rejected.status,"error")
            self.assertEqual(len(calls),2)
    def test_default_profile_has_no_new_tool(self):
        profile=SiteProfile(site_id="legal_site",site_name="Legal",official_domains=["example.test"],base_url=URL)
        self.assertNotIn("search_public",{spec.name for spec in discovery_tools(profile)})
        self.assertNotIn("ocr_public_document",{spec.name for spec in discovery_tools(profile)})

    def test_ocr_tool_is_local_and_unverified(self):
        from time import monotonic
        from unittest.mock import patch
        from dataclasses import asdict
        from test_public_document_ocr import _pdf, FixtureEngine
        from shahab_mcp_core.public_document_ocr import OCRLimits
        calls=[]
        pdf=_pdf(pages=1)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            limits=OCRLimits(144,1,20000,40000,40000,4096,10)
            policy={"engine":{"executable":str(root/"tesseract"),"executable_sha256":"a"*64,
                              "tessdata_directory":str(root/"model"),"model_sha256":"b"*64},"limits":asdict(limits)}
            profile=SiteProfile(site_id="legal_site",site_name="Legal",official_domains=["example.test"],base_url=URL,
                public_ocr=policy,runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0))
            loaded=LoadedSiteProfile(profile,root/"site.json",root)
            def dispatch(req):
                calls.append(str(req.url))
                return httpx.Response(200,headers={"content-type":"application/pdf"},content=pdf) if req.url.path=="/law.pdf" else httpx.Response(200,headers={"content-type":"text/html"},content=b'<main><a href="/law.pdf">Document</a></main>')
            provider=Provider();provider.deadline=monotonic()+30
            source=SourceClient(loaded,transport=httpx.MockTransport(dispatch));self.addCleanup(source.close)
            adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=provider)
            first=adapter.call("open_site",{});page=first.data["links"][0]["page_id"]
            not_yet=adapter.call("ocr_public_document",{"page_id":page,"pages_json":"[1]"})
            self.assertEqual(not_yet.status,"not_supported")
            self.assertEqual(len(calls),1)
            fetched=adapter.call("read_page",{"page_id":page});self.assertEqual(fetched.status,"partial")
            with patch("shahab_mcp_core.public_document_ocr.configured_ocr",return_value=(FixtureEngine(),limits)):
                result=adapter.call("ocr_public_document",{"page_id":page,"pages_json":"[1]"})
            self.assertEqual(result.status,"partial",result.model_dump());self.assertFalse(result.data["legal_acceptance"])
            self.assertEqual(result.data["source_sha256"],hashlib.sha256(pdf).hexdigest())
            self.assertEqual(result.coverage["network_dispatches"],0);self.assertEqual(len(calls),2)

    def test_referrer_uses_only_observed_origin_without_cookie_transfer(self):
        from test_public_document_ocr import _pdf
        calls=[];pdf=_pdf(pages=1);root_url=URL+"law";target="https://media.example.test/doc.pdf"
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            profile=SiteProfile(site_id="legal_site",site_name="Legal",official_domains=["example.test","media.example.test"],base_url=root_url,
                public_referrer_pairs=[{"source_origin":"https://example.test","target_origin":"https://media.example.test"}],
                runtime=RuntimeConfig(evidence_dir="evidence",state_dir="state",cache_ttl_seconds=0))
            loaded=LoadedSiteProfile(profile,root/"site.json",root)
            def dispatch(req):
                calls.append((str(req.url),req.headers.get("referer"),req.headers.get("cookie")))
                if str(req.url)==root_url:
                    return httpx.Response(200,headers={"content-type":"text/html","referrer-policy":"strict-origin-when-cross-origin",
                        "set-cookie":"fixture_secret=one; Domain=.example.test; Path=/; Secure"},content=(f'<main><a href="{target}">Document</a></main>').encode())
                if str(req.url)==target:
                    return httpx.Response(200,headers={"content-type":"application/pdf"},content=pdf)
                raise AssertionError("unexpected destination")
            source=SourceClient(loaded,transport=httpx.MockTransport(dispatch));self.addCleanup(source.close)
            adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=Provider())
            first=adapter.call("open_site",{});page=first.data["links"][0]["page_id"]
            self.assertEqual(source._http().cookies.get("fixture_secret"),"one")
            fetched=adapter.call("read_page",{"page_id":page});self.assertEqual(fetched.status,"partial",fetched.model_dump())
            self.assertEqual(calls,[(root_url,None,None),(target,"https://example.test/",None)])
            self.assertEqual(source._http().cookies.get("fixture_secret"),"one")
            self.assertNotIn("fixture_secret",str(fetched.model_dump()))

if __name__=="__main__": unittest.main()
