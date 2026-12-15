"""R17 third checkpoint. Developer probes, no real external traffic."""
import json
import unittest
from bs4 import BeautifulSoup
import httpx
from shahab_mcp_core.read_plan import controls, validate_source, verify_form, application_headers
from shahab_mcp_core.read_fields import DEFAULT
from r01_fixture import configure
from test_wire import DATA, exercise, search, SourceError, payload_plan


def descriptor(name="field", attr="value", submitter=None):
    return dict(kind="html",version=2,form="f",name=name,attr=attr,submitter=submitter)


def dom(html):
    return BeautifulSoup(html,"html.parser")


class StaticFormDomain(unittest.TestCase):
    def test_explicit_values_for_standard_input_types(self):
        cases = [("email","reader@example.invalid"),("tel","+98 21 12345678"),
                 ("url","https://example.invalid/item"),("date","2026-12-15"),
                 ("month","2026-12"),("week","2026-W51"),("time","08:30"),
                 ("datetime-local","2026-12-15T08:30"),("range","5"),
                 ("color","#123456"),("number","3"),("search","a+b"),
                 ("hidden","nonce"),("unrecognized-type","text fallback")]
        html = '<form id="f">' + "".join(
            f'<input name="field" type="{kind}" value="{value}">' for kind,value in cases) + "</form>"
        source=descriptor()
        validate_source(source,dict(accept="text/html"))
        self.assertEqual(controls(dom(html),source),[v for _,v in cases])

    def test_associated_controls_disabled_and_submitter(self):
        html = """<input name="field" form="f" value="outside-first">
        <form id="f">
        <fieldset disabled><legend><input name="field" value="legend"></legend>
        <input name="field" value="disabled"></fieldset>
        <input name="field" type="checkbox" checked>
        <input name="field" type="radio" value="not-checked">
        <input name="field" type="reset" value="reset">
        <button name="field" type="button" value="ignored"></button>
        <select name="field"><option selected value="old"></option><option selected value="last"></option></select>
        <textarea name="field">
hello</textarea>
        <button id="s1" name="field" value="wrong">Other</button>
        <button id="s2" name="field" value="send">Send</button>
        </form><form id="other"><input name="field" value="foreign"></form>
        <input name="field" form="f" value="outside-last">"""
        page=dom(html)
        self.assertEqual(controls(page,descriptor(submitter="s2")),
                         ["outside-first","legend","on","last","hello","outside-last"])
        self.assertEqual(controls(page,descriptor(attr="submit",submitter="s2")),["send"])
        self.assertEqual(controls(page,descriptor(attr="submit",submitter="s1")),["wrong"])
        with self.assertRaises(ValueError):
            validate_source(descriptor(attr="submit"),dict(accept="text/html"))

    def test_no_invented_dynamic_or_sensitive_value(self):
        for kind in ("file","password","range","color"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                controls(dom(f'<form id="f"><input name="field" type="{kind}"></form>'),descriptor())
        with self.assertRaises(ValueError):
            controls(dom('<form id="f"></form><form id="f"></form>'),descriptor())
        with self.assertRaises(ValueError):
            controls(dom('<form id="f"><button id="s" disabled name="field">x</button></form>'),
                     descriptor(attr="submit",submitter="s"))

    def test_submitter_scope_and_encoding(self):
        source=dom('<form id="f" action="/other" method="post"><button id="s" name="go" '
                   'formaction="/search" value="ok">go</button></form>')
        origin="https://alpha.example.test/form"
        destination=dict(url="https://alpha.example.test/search",method="POST",
                         codec=dict(kind="ordered",schema={},pairs=[],charset="utf-8"))
        spec={"form":"f","submitter":"s","from":"seed"}
        verify_form(source,origin,destination,spec)
        self.assertEqual(controls(source,descriptor("go","submit","s")),["ok"])
        for attr,value in (("formaction","https://external.invalid/search"),("formmethod","get"),
                           ("formenctype","text/plain")):
            page=dom(str(source))
            page.button[attr]=value
            with self.subTest(attr=attr),self.assertRaises(ValueError):
                verify_form(page,origin,destination,spec)

    def test_real_host_bindings_with_form_name_not_limited_to_128(self):
        name="f_"+"n"*150
        def setup(p):
            rule=configure(p,"json","consecutive")
            p["version"]=4
            rule["resources"]=DEFAULT.copy()
            first,last=rule["steps"]
            first["accept"]="text/html"
            last["bindings"][0].update(source=descriptor(name), **{"class":"INTERNAL"})
        def respond(req):
            if req.url.path=="/prepare":
                return httpx.Response(200,headers={"Content-Type":"text/html"},
                    content=f'<form id="f"><input name="{name}" type="email" value="user@example.invalid"></form>'.encode())
            self.assertEqual(json.loads(req.content)["nonce"],"user@example.invalid")
            return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
        with exercise(respond,change=setup) as (app,host,sent):
            self.assertEqual(search(app).status,"ok")
            self.assertEqual(len(sent),2)
            self.assertNotIn("user@example.invalid",host.audit.read_text())


class TokenDomain(unittest.TestCase):
    def test_exact_body_token_and_length(self):
        token="a:b%+!سلام"
        for modern, bad in ((True,False),(True,True),(False,False)):
            def setup(p):
                rule=configure(p,"json","consecutive")
                p["version"]=4
                rule["resources"]=DEFAULT.copy()
                first,last=rule["steps"]
                first["accept"]="text/html"
                source=dict(kind="plain_html",length=len(token)+(1 if bad else 0))
                if modern:
                    source["version"]=2
                last["bindings"][0].update(source=source, **{"class":"INTERNAL"})
            def respond(req):
                if req.url.path=="/prepare":
                    return httpx.Response(200,headers={"Content-Type":"text/html"},content=token.encode())
                self.assertEqual(json.loads(req.content)["nonce"],token)
                return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
            with self.subTest(modern=modern,bad=bad),exercise(respond,change=setup) as (app,host,sent):
                if modern and not bad:
                    self.assertEqual(search(app).status,"ok")
                    self.assertEqual(len(sent),2)
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                    self.assertEqual(len(sent),1)
                self.assertNotIn(token,host.audit.read_text())

    def test_header_tokens_exact_value_and_injection_denial(self):
        for value,valid in (("opaque:abc%+!",True),("abc\tdef",True),("x\r\nInjected: y",False),
                            ("x\0y",False),("x\x7fy",False),(" leading",False),("trailing ",False),
                            ("",False),("سلام",False)):
            def setup(p):
                rule=configure(p,"json","consecutive")
                p["version"]=4
                rule["resources"]=DEFAULT.copy()
                last=rule["steps"][-1]
                last["codec"]["schema"]["properties"].pop("nonce")
                last["bindings"][0].update(to="header",name="X-CSRF-Token",header_format="field-value",
                                           **{"class":"INTERNAL"})
            def respond(req):
                if req.url.path=="/prepare":
                    return httpx.Response(200,json={"key":value})
                self.assertEqual(req.headers["X-CSRF-Token"],value)
                return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
            with self.subTest(value=value),exercise(respond,change=setup) as (app,host,sent):
                if valid:
                    self.assertEqual(search(app).status,"ok")
                    self.assertNotIn(value,host.audit.read_text())
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                self.assertEqual(len(sent),2 if valid else 1)

    def test_binding_lifetime_limited_by_approved_flow(self):
        for lifetime,ttl,valid in (("flow",180,True),("flow",241,False),(None,180,False),
                                  ("unbounded",60,False)):
            def setup(p):
                rule=configure(p,"json","consecutive")
                p["version"]=4
                rule["resources"]=DEFAULT.copy()
                rule["ttl"]=240
                b=rule["steps"][-1]["bindings"][0]
                b["ttl"]=ttl
                if lifetime is not None:
                    b["lifetime"]=lifetime
            def respond(req):
                if req.url.path=="/prepare":
                    return httpx.Response(200,json={"key":"fixture-short"})
                self.assertEqual(json.loads(req.content)["nonce"],"fixture-short")
                return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
            with self.subTest(lifetime=lifetime,ttl=ttl):
                if valid:
                    with exercise(respond,change=setup) as (app,host,sent):
                        self.assertEqual(search(app).status,"ok")
                        self.assertEqual(len(sent),2)
                else:
                    with self.assertRaises(ValueError),exercise(lambda req:self.fail("unexpected dispatch"),
                                                                 change=setup):
                        self.fail("unexpected approval")


class HeaderDomain(unittest.TestCase):
    def test_explicit_field_value_header_and_host_commitment(self):
        def setup(p):
            step=payload_plan(p,"json","application/json",{})["steps"][0]
            step["public_headers"]={"X-Public-Context":dict(type="field-value",url=step["url"])}
            step["headers"]["X-Public-Context"]="a\tb: c"
        def respond(req):
            self.assertEqual(req.headers["X-Public-Context"],"a\tb: c")
            self.assertEqual([v for k,v in req.headers.raw if k.lower()==b"x-public-context"],[b"a\tb: c"])
            return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
        with exercise(respond,change=setup) as (app,host,sent):
            self.assertEqual(search(app).status,"ok")
            self.assertEqual(len(sent),1)

    def test_reserved_names_and_field_value_controls(self):
        url="https://alpha.example.test/search"
        for name,value in (("Authorization","a"),("Content-Length","10"),("X-HTTP-Method-Override","PUT"),
                           ("X-Public","x\r\nY:z"),("X-Public","x\0"),("X-Public"," x"),
                           ("X-Public","x\t"),("X-Public","x\x7f")):
            step=dict(url=url,headers={name:value},public_headers={name:dict(type="field-value",url=url)})
            with self.subTest(name=name,value=value),self.assertRaises(ValueError):
                application_headers(step)
        step=dict(url=url,headers={"X-Public":""},
                  public_headers={"X-Public":dict(type="field-value",url=url)})
        self.assertEqual(application_headers(step),{"X-Public":""})


class RelationshipBudget(unittest.TestCase):
    def tables(self):
        # Distinct tables of explicitly authorized alternatives. The valid
        # active filters occur once in each table, after other alternatives.
        return [dict(parent="province",child="city",
                     allowed=[["P",f"unused-{i}-{j}"] for j in range(512)]+[["P","C"]])
                for i in range(33)]

    def budget(self, tables):
        raw=json.dumps(tables,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
        return dict(rules=len(tables),entries=sum(len(t["allowed"]) for t in tables),bytes=len(raw))

    def test_explicit_relationship_budget_boundaries(self):
        from shahab_mcp_core.read_plan import validate_relationships
        tables=self.tables()
        budget=self.budget(tables)
        rule=dict(pairs=tables,filters=dict(province="P",city="C"),resources=DEFAULT.copy(),
                  relationship_budget=budget)
        validate_relationships(rule)
        for key in budget:
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate_relationships(dict(rule,relationship_budget=dict(budget,**{key:budget[key]-1})))
        with self.assertRaises(ValueError):
            validate_relationships(dict(rule,filters=dict(province="P",city="absent")))
        old=dict(rule)
        old.pop("relationship_budget")
        with self.assertRaises(ValueError):
            validate_relationships(old)
        old=dict(rule)
        old.pop("resources")
        with self.assertRaises(ValueError):
            validate_relationships(old)

    def test_host_accepts_larger_approved_relationship_table(self):
        # One large table and >32 relations, with a precise independent
        # serialized metadata budget, not an outbound HTTP budget increase.
        tables=self.tables()
        def setup(p):
            rule=payload_plan(p,"json","application/json",{})
            rule.update(pairs=tables,relationship_budget=self.budget(tables))
        def respond(req):
            self.assertEqual(req.content,b"{}")
            return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
        with exercise(respond,change=setup) as (app,host,sent):
            self.assertEqual(search(app).status,"ok")
            self.assertEqual(len(sent),1)
            self.assertEqual(host.reserved,0)
