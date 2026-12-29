"""Controlled regression for a genuine GET page/count contract, not live acceptance."""
import json, unittest
from urllib.parse import urlencode
import httpx
from test_read_flow import exercise, FILTERS, search
from shahab_mcp_core.source import SourceError
from shahab_mcp_core.read_flow import scope_for, wire_digest
from shahab_mcp_core.read_plan import at

def rule_for(policy, pages=3):
    previous=policy["reads"][0]
    mapping={"province":"province_name","city":"city_name","branch_code":"branch_code","sort":"order"}
    query=[(v,FILTERS[k]) for k,v in mapping.items()]+[("page",1)]
    url=previous["url"]+"?"+urlencode(query)
    props={"code":{"type":"integer"},"name":{"type":"string"}}
    rule=dict(operation=previous["operation"],contract=previous["contract"],
        effect=previous["effect"],evidence=previous["evidence"],expires=previous["expires"],
        max_bytes=previous["max_bytes"],max_request_bytes=previous["max_request_bytes"],
        filters=FILTERS.copy(),steps=[dict(id="lookup",method="GET",url=url,accept="application/json",
            headers={},mapping=mapping,codec=None,bindings=[],send=[],set=[])],
        pages=pages,paging=dict(version=2,kind="page",field="page",
             source=dict(kind="page_count",current_path=["pagination","current_page"],total_path=["pagination","total_pages"]),
             start=1,identity=["code"],duplicates="reject"),cookies={},ttl=120,
        result=dict(version=1,path=["data"],fields={"branch_code":"code","branch_name":"name"},
            schema=dict(type="object",properties=props,required=list(props),additionalProperties=False),empty=True),
        pairs=[],resources=dict(steps=12,cookies=12,bindings=32,pages=20,fields=128,request=65536,depth=12,records=1024),
        internal_filters={"query":"name"})
    policy.update(version=4,reads=[rule])
    return rule

def rows(req, total=3, wrong=False):
    page=int(req.url.params["page"])
    assert req.method=="GET" and not req.content
    assert req.url.params["province_name"]==FILTERS["province"]
    assert req.url.params["city_name"]==FILTERS["city"]
    assert "query" not in req.url.params
    return httpx.Response(200,json={"data":[{"branch_code":page,"branch_name":FILTERS["query"] if page>1 else "excluded"}],
        "pagination":{"current_page":page+1 if wrong else page,"total_pages":total}})

def encoded_rows(req,values):
    real=rows(req)
    headers=list(real.headers.multi_items())+[("Content-Encoding",v) for v in values]
    return httpx.Response(200,headers=headers,stream=httpx.ByteStream(real.content))

class IdentityMarker(unittest.TestCase):
    def test_single_none_on_raw_get_preserves_exact_paging(self):
        with exercise(lambda req:encoded_rows(req,["none"]),change=rule_for) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(out.data["items"],[{"code":2,"name":FILTERS["query"]},{"code":3,"name":FILTERS["query"]}])
            self.assertEqual(host.requests,3);self.assertEqual(host.reserved,0)
            self.assertTrue(all(r.headers["Accept-Encoding"]=="identity" for r in sent))
    def test_unknown_combined_or_repeated_encoding_still_denied(self):
        for fields in (["gzip"],["unknown"],["none, gzip"],["none","none"],["none","identity"]):
            with self.subTest(fields=fields),exercise(lambda req:encoded_rows(req,fields),change=rule_for) as (app,host,sent):
                with self.assertRaises(SourceError) as found:search(app)
                self.assertEqual(found.exception.code,"unsupported_content_encoding")
                self.assertEqual(host.requests,1);self.assertEqual(host.used,0);self.assertEqual(host.reserved,0)
    def test_post_no_wire_still_rejects_none(self):
        from test_read_flow import records
        def respond(req):
            real=records();return httpx.Response(200,headers=list(real.headers.multi_items())+[("Content-Encoding","none")],stream=httpx.ByteStream(real.content))
        with exercise(respond) as (app,host,sent):
            with self.assertRaises(SourceError) as found:search(app)
            self.assertEqual(found.exception.code,"unsupported_content_encoding")
            self.assertEqual(host.requests,1);self.assertEqual(host.used,0);self.assertEqual(host.reserved,0)

class GetPageCount(unittest.TestCase):
    def test_real_contract_shape_selects_and_advances(self):
        with exercise(rows,change=rule_for) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(out.data["items"],[{"code":2,"name":FILTERS["query"]},{"code":3,"name":FILTERS["query"]}])
            self.assertEqual([r.url.params["page"] for r in sent],["1","2","3"])
            self.assertEqual(host.requests,3)
            self.assertEqual(host.reserved,0)
    def test_bound_and_end(self):
        with exercise(lambda r:rows(r,total=6),change=lambda p:rule_for(p,2)) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"partial")
            self.assertEqual(host.requests,2)
            self.assertEqual([r.url.params["page"] for r in sent],["1","2"])
    def test_fresh_checkpoint_continues_without_replay(self):
        from test_read_flow import host as host_module
        from shahab_mcp_core.source import SourceClient
        from shahab_mcp_core.adapter import GenericBankAdapter
        with exercise(rows,change=lambda p:rule_for(p,2)) as (app,host,sent):
            first=search(app)
            self.assertEqual(first.status,"partial")
            self.assertEqual(first.data["items"],[{"code":2,"name":FILTERS["query"]}])
            envelope=next(iter(host.read_checkpoints.values()))
            self.assertEqual(envelope["payload"]["page"],3)
            self.assertTrue(host.request_read_resume(bank_id="alpha",session_id=app.session_id,
                operation="branches",contract="search",filters=FILTERS))
            host.p["run_id"]="fixture_get_resume"
            provider=host_module.Provider(host.channel())
            client=SourceClient(app.client.profile,transport=app.client._transport,budget_authority=provider)
            resumed=GenericBankAdapter(app.client.profile,client=client,authorization_provider=provider)
            resumed.session_id=app.session_id
            second=search(resumed)
            self.assertEqual(second.status,"ok")
            self.assertEqual(second.data["items"],[{"code":3,"name":FILTERS["query"]}])
            self.assertEqual([r.url.params["page"] for r in sent],["1","2","3"])
            self.assertFalse(host.read_checkpoints)
    def test_checkpoint_position_rejects_skip_and_replay(self):
        from shahab_mcp_core.read_paging import validate_get_checkpoint
        with exercise(rows,change=lambda p:rule_for(p,2)) as (app,host,sent):
            search(app)
            payload=next(iter(host.read_checkpoints.values()))["payload"]
            validate_get_checkpoint(host.p["reads"][0],payload)
            for pos,seen in ((4,[1,2,4]),(2,[1,2]),(3,[1,1,3])):
                with self.assertRaises(ValueError):
                    validate_get_checkpoint(host.p["reads"][0],dict(payload,page=pos,seen_pages=seen))
    def test_observed_media_negotiation_preserves_expected_json(self):
        def config(policy):
            rule=rule_for(policy)
            rule["steps"][0]["accept_ranges"]="*/*"
        def respond(req):
            self.assertEqual(req.headers["accept"],"*/*")
            return rows(req)
        with exercise(respond,change=config) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(host.requests,3)
            self.assertTrue(all(source["content_type"]=="application/json" for source in out.sources))
    def test_wildcard_does_not_accept_error_html_or_advance(self):
        def config(policy):
            rule=rule_for(policy)
            rule["steps"][0]["accept_ranges"]="*/*"
        def respond(req):
            self.assertEqual(req.headers["accept"],"*/*")
            return httpx.Response(200,headers={"content-type":"text/html; charset=utf-8"},content=b"<html><title>Error</title></html>")
        with exercise(respond,change=config) as (app,host,sent):
            with self.assertRaises(SourceError):search(app)
            self.assertEqual(host.requests,1)
    def test_candidate_requests_all_authorized_records_not_sdk_default(self):
        from run_post_candidate import selection
        from test_read_flow import fixture
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p,*_=fixture(Path(td))
            rule=rule_for(p,6)
            self.assertEqual(selection(rule)["limit"],rule["resources"]["records"])
            self.assertGreater(selection(rule)["limit"],200)
            explicit=dict(rule,filters=dict(rule["filters"],limit=300))
            self.assertEqual(selection(explicit)["limit"],300)
            with self.assertRaises((ValueError,AssertionError)):
                selection(dict(rule,filters=dict(rule["filters"],limit=rule["resources"]["records"]+1)))
    def test_read_contract_schema_does_not_limit_caller_to_200(self):
        from shahab_mcp_core.contracts import TOOLS
        from shahab_mcp_core.server import _handler_for
        from pydantic import TypeAdapter,ValidationError
        from inspect import signature
        from types import SimpleNamespace
        spec=next(s for s in TOOLS if s.name=="branches")
        self.assertNotIn("maximum",spec.json_schema(read_contract=True)["properties"]["limit"])
        self.assertNotIn("maximum",spec.json_schema()["properties"]["limit"])
        adapter=SimpleNamespace(bank=SimpleNamespace(read_contracts={"branches":"search"}))
        actual=signature(_handler_for(adapter,spec)).parameters["limit"].annotation
        self.assertEqual(TypeAdapter(actual).validate_python(1024),1024)
        legacy=signature(_handler_for(SimpleNamespace(bank=SimpleNamespace(read_contracts={})),spec)).parameters["limit"].annotation
        self.assertEqual(TypeAdapter(legacy).validate_python(1024),1024)
        with self.assertRaises(ValidationError):TypeAdapter(legacy).validate_python(0)
    def test_wrong_reported_page_never_advances(self):
        with exercise(lambda r:rows(r,wrong=True),change=rule_for) as (app,host,sent):
            with self.assertRaises(SourceError):search(app)
            self.assertEqual(host.requests,1)
    def test_empty_collection(self):
        with exercise(lambda r:httpx.Response(200,json={"data":[],"pagination":{"current_page":1,"total_pages":0}}),change=rule_for) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"not_found")
            self.assertEqual(host.requests,1)
    def test_reject_query_mutation_and_wrong_page_before_network(self):
        def bad(policy):
            r=rule_for(policy)
            r["steps"][0]["url"]+="&page=2"
        with self.assertRaises(ValueError):
            with exercise(rows,change=bad):pass
        def wrong_filter(policy):
            r=rule_for(policy)
            r["steps"][0]["url"]=r["steps"][0]["url"].replace("province_name=P","province_name=OTHER")
        with self.assertRaises(ValueError):
            with exercise(rows,change=wrong_filter):pass
    def test_host_denies_skip_and_scope_mutation(self):
        import hashlib
        with exercise(rows,change=rule_for) as (app,host,sent):
            rule=host.p["reads"][0]
            a=app.client.budget_authority
            opened=a.open_flow(bank_id=host.p["bank_id"],session_id=app.session_id,operation=rule["operation"],contract=rule["contract"],filters=rule["filters"])
            self.assertTrue(opened)
            from shahab_mcp_core.read_paging import get_page_url
            wrong=get_page_url(rule,2)
            scope=scope_for(host.p["bank_id"],app.session_id,opened["run"],rule,0,None,wrong)
            h=hashlib.sha256(b"").hexdigest()
            identity=wire_digest("GET",wrong,None,"application/json",h,{},scope)
            self.assertFalse(a.bind_step(scope=scope,size=0,mime=None,body_hash=h,headers={},identity=identity))
            self.assertEqual(host.requests,0)
            self.assertTrue(a.close_flow(session_id=app.session_id,contract=rule["contract"]))
if __name__=="__main__":unittest.main()
