"""R17 checkpoint 06: independent literal vectors, developer source probes only."""
import copy
import unittest
from types import SimpleNamespace
import httpx
from shahab_mcp_core.read_fields import DEFAULT
from shahab_mcp_core.read_result import document,project,validate_profile
from shahab_mcp_core.read_projection import check_no_secrets
from test_wire import exercise,search,SourceError,payload_plan
from r01_fixture import configure
import owner_branches

def closed(props):
    return dict(type="object",properties=props,required=list(props),additionalProperties=False)

def json_profile():
    return dict(version=2,path=["items"],fields={"label":"account_type","detail":"card_product","err":"error"},
        extractors={"label":["accountType"],"detail":["product"],"err":["error"]},
        schema=closed({"account_type":{"type":"string"},
                       "card_product":closed({"name":{"type":"string"},"fees":{"type":"array","items":{"type":"integer"}}}),
                       "error":{"type":"string"}}),
        public_evidence={"account_type":"fixture public account category","card_product":"fixture public product name and fee list",
                         "error":"fixture public diagnostic category, not error envelope"},
        error_policy={"success":{"path":["status"],"equals":"success"},
                      "failures":[{"path":["status"],"equals":"failed"}],
                      "data_paths":[{"path":["errors"],"schema":{"type":"array","items":{"type":"string","enum":["public category definitions"]}},"evidence":"fixture category list"}]},
        empty=True)

def json_data():
    return dict(status="success",errors=["public category definitions"],
                items=[dict(accountType="Savings",product=dict(name="Public debit card",fees=[1,2]),error="none",
                            private_extra="not selected")])

def html_profile():
    return dict(version=2,path=["main.catalog","article.product"],fields={"t":"title","c":"code"},
        extractors={"t":{"selector":"h3.title","value":"text"},"c":{"selector":"span.code","value":"text"}},
        schema=closed({"title":{"type":"string"},"code":{"type":"string"}}),
        public_evidence={"title":"fixture public product title","code":"fixture public product code"},
        error_policy={"failures":[".maintenance",".login-required",".blocked"],
                      "notices":[{"selector":".informational[role=alert]","text":"Scheduled maintenance tomorrow"}]},
        empty=True)

HTML=b"""<div class="informational" role="alert">Scheduled maintenance tomorrow</div>
<aside id="captcha-information">Information only</aside><main class="catalog">
<article class="product"><h3 class="title">Public loan</h3><span class="code">P1</span></article>
<article class="product"><h3 class="title">Second loan</h3><span class="code">P2</span></article>
</main>"""

class Projection(unittest.TestCase):
    def test_nested_public_fields_and_original_host_flow(self):
        def setup(p):
            rule=payload_plan(p,"json","application/json",{})
            rule["result"]=json_profile()
        with exercise(lambda req:httpx.Response(200,json=json_data()),change=setup) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(out.data["items"],[dict(account_type="Savings",
                 card_product=dict(name="Public debit card",fees=[1,2]),error="none")])
            self.assertNotIn("private_extra",str(out))
            self.assertEqual(len(sent),1)
            self.assertEqual(host.reserved,0)

    def test_schema_and_negative_error_cases(self):
        for problem in ("failed","false","unknown_error","changed_error_shape","extra_nested","missing","wrong_type"):
            profile=json_profile()
            data=json_data()
            if problem=="failed": data["status"]="failed"
            if problem=="false": data["ok"]=False
            if problem=="unknown_error": data["error"]={"message":"real failure"}
            if problem=="changed_error_shape": data["errors"]=[{"message":"real failure"}]
            if problem=="extra_nested": data["items"][0]["product"]["credential"]="secret"
            if problem=="missing": del data["items"][0]["product"]
            if problem=="wrong_type": data["items"][0]["product"]["fees"]=["1"]
            def setup(p):
                rule=payload_plan(p,"json","application/json",{})
                rule["result"]=profile
            with self.subTest(problem=problem),exercise(lambda req:httpx.Response(200,json=data),change=setup) as (app,host,sent):
                with self.assertRaises(SourceError):
                    search(app)
                self.assertEqual(len(sent),1)
        for problem in ("evidence","open","missing_required"):
            profile=json_profile()
            if problem=="evidence": del profile["public_evidence"]["card_product"]
            if problem=="open": profile["schema"]["properties"]["card_product"]["additionalProperties"]=True
            if problem=="missing_required": profile["schema"]["properties"]["card_product"]["required"]=["name"]
            with self.subTest(problem=problem),self.assertRaises(ValueError):
                validate_profile(profile,"application/json",DEFAULT)

    def test_nested_observed_secret_is_denied_in_actual_flow(self):
        secret="fixture-secret-937"
        def setup(p):
            rule=configure(p,"json","consecutive")
            p["version"]=4
            rule["resources"]=DEFAULT.copy()
            rule["result"]=json_profile()
        def respond(req):
            if req.url.path=="/prepare":
                return httpx.Response(200,json={"key":secret})
            data=json_data()
            data["items"][0]["product"]["name"]=secret
            return httpx.Response(200,json=data)
        with exercise(respond,change=setup) as (app,host,sent):
            with self.assertRaises(SourceError):
                search(app)
            self.assertEqual(len(sent),2)
            self.assertNotIn(secret,host.audit.read_text())
        for data in ([{"name":{"x":[secret]}}],[{"name":{secret:"x"}}]):
            with self.subTest(data=data),self.assertRaises(ValueError):
                check_no_secrets(data,{secret})

    def test_html_cards_without_synthetic_markers(self):
        def setup(p):
            rule=payload_plan(p,"json","application/json",{})
            rule["steps"][0]["accept"]="text/html"
            rule["result"]=html_profile()
        with exercise(lambda req:httpx.Response(200,headers={"Content-Type":"text/html"},content=HTML),
                      change=setup) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(out.data["items"],[dict(title="Public loan",code="P1"),dict(title="Second loan",code="P2")])
        profile=html_profile()
        for bad in (b'<input type="password">',b'<input name="captcha">',b'<iframe src="/challenge"></iframe>',
                    b'<div role="alert">Unreviewed warning</div>',b'<div class="maintenance">Blocked</div>'):
            doc=document(SimpleNamespace(content_type="text/html",body=HTML+bad))
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                project(doc,profile,"text/html",DEFAULT)
        doc=document(SimpleNamespace(content_type="text/html",body=HTML.replace(b"tomorrow",b"now")))
        with self.assertRaises(ValueError):
            project(doc,profile,"text/html",DEFAULT)
        # Historical rule still rejects an alert even with the legacy marker.
        legacy=dict(path=["section","cards"],fields={"name":"name"},empty=True)
        doc=document(SimpleNamespace(content_type="text/html",body=HTML))
        self.assertEqual(project(doc,legacy,"text/html",DEFAULT),("error",[]))

    def test_xml_data_error_tag_not_protocol_fault(self):
        profile=dict(version=2,path=["root","items","entry"],fields={"error":"error","name":"name"},
            extractors={"error":["error"],"name":["name"]},schema=closed({"error":{"type":"string"},"name":{"type":"string"}}),
            public_evidence={"error":"public fixture error category","name":"public fixture name"},
            error_policy={"success":{"path":["status"],"equals":"OK"},
                          "failures":[{"path":["status"],"equals":"FAIL"}],
                          "data_paths":[{"path":["items","entry","error"],"schema":{"type":"string","enum":["none"]},"evidence":"fixture public code"}]},empty=True)
        body=b"<root><status>OK</status><items><entry><error>none</error><name>Item</name></entry></items></root>"
        validate_profile(profile,"application/xml",DEFAULT)
        doc=document(SimpleNamespace(content_type="application/xml",body=body),profile)
        self.assertEqual(project(doc,profile,"application/xml",DEFAULT),("ok",[{"error":"none","name":"Item"}]))
        for fragment in (b"<fault>server failure</fault>",
                         b'<s:Fault xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"/>'):
            raw=body.replace(b"</root>",fragment+b"</root>")
            doc=document(SimpleNamespace(content_type="application/xml",body=raw),profile)
            with self.assertRaises(ValueError):
                project(doc,profile,"application/xml",DEFAULT)

class CookieChoices(unittest.TestCase):
    def test_owner_explicit_choices_no_automatic_required_assumption(self):
        # The profile files describe observations, not proof of necessity.
        from pathlib import Path
        import json
        from unittest.mock import patch
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"tourism").mkdir()
            (root/"tourism"/"session-slots.json").write_text(json.dumps({
                "sid":dict(path="/",host_only=True,secure=True,http_only=True,persistent=False),
                "analytics":dict(path="/fa/page",host_only=True,secure=True,http_only=True,persistent=False),
                "noise":dict(path="/",host_only=False,secure=False,http_only=False,persistent=False)
            }))
            steps=[dict(url="https://alpha.example.test/fa/page/search"),{},{}]
            docs=[{}, {}, {"reads":[{"steps":steps}]}]
            modes={"sid":"required","analytics":"optional","noise":"ignore"}
            with patch.object(owner_branches,"TEMPLATES",root):
                owner_branches.configure_session(docs,"explicit",modes)
                rule=docs[2]["reads"][0]
                self.assertEqual({k:v["policy_v2"]["mode"] for k,v in rule["cookies"].items()},modes)
                self.assertEqual(steps[0]["set"],["sid","analytics","noise"])
                self.assertEqual(steps[1]["send"],["sid"])
                self.assertEqual(steps[2]["send"],["sid","analytics"])
                with self.assertRaises(ValueError):
                    owner_branches.configure_session(docs,"explicit",{"sid":"optional"})
