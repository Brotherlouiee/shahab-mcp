"""R17 checkpoint 05 developer probes; explicit policies, no external traffic."""
import json
import unittest
from unittest.mock import patch
import httpx
from shahab_mcp_core.read_fields import validate_schema,schema_validator
from shahab_mcp_core.read_paging import typed
from test_wire import exercise,search,SourceError,payload_plan

class Paging(unittest.TestCase):
    def config(self,p,kind,start,**extra):
        r=payload_plan(p,"json","application/json",{"after":{"$field":"position"}})
        r.update(pages=3,paging=dict(version=2,kind=kind,field="position",
             source=dict(kind="json",path=["next"]),start=start,identity=["code"],
             duplicates="identical",**extra))
        r["result"]=dict(path=["items"],fields={"id":"code","name":"name"},empty=True)
        return r
    def test_string_keyset_both_orders(self):
        for direction,keys in (("asc",["a","b","z"]),("desc",["z","b","a"])):
            def setup(p):
                r=self.config(p,"keyset",keys[0],key="code",key_types=["string"],order=direction)
                r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="string")
            def respond(req):
                n=len(sent)
                self.assertEqual(json.loads(req.content)["after"],keys[n-1])
                k=keys[n]
                return httpx.Response(200,json=dict(items=[dict(id=k,name=k)],next=k if n==1 else None))
            with self.subTest(direction=direction),exercise(respond,change=setup) as (app,host,sent):
                self.assertEqual(search(app).data["items"],[dict(code=k,name=k) for k in keys[1:]])
                self.assertEqual(len(sent),2)
                self.assertEqual(host.reserved,0)
    def test_composite_timestamp_integer_exact_body_and_order(self):
        keys=[["2026-01-01T00:00:00.000000001Z",0],
              ["2026-01-01T01:00:00.000000001+01:00",1],
              ["2026-01-01T00:00:00.000000002Z",0]]
        def setup(p):
            r=self.config(p,"keyset",keys[0],key=["date","rank"],key_types=["timestamp","integer"],order="asc")
            r["result"]["fields"].update(date="date",rank="rank")
            # Non-legacy public field names use an explicit typed projection.
            props={k:dict(type="integer" if k=="rank" else "string") for k in r["result"]["fields"].values()}
            r["result"].update(version=1,schema=dict(type="object",properties=props,required=list(props),additionalProperties=False))
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(
                type="array",prefixItems=[dict(type="string"),dict(type="integer")],minItems=2,maxItems=2)
        def respond(req):
            n=len(sent)
            self.assertEqual(json.loads(req.content)["after"],keys[n-1])
            date,rank=keys[n]
            return httpx.Response(200,json=dict(items=[dict(id=str(n),name="row",date=date,rank=rank)],
                                               next=keys[n] if n==1 else None))
        with exercise(respond,change=setup) as (app,host,sent):
            out=search(app)
            self.assertEqual([(r["date"],r["rank"]) for r in out.data["items"]], [tuple(x) for x in keys[1:]])
            self.assertEqual(len(sent),2)
        self.assertLess(typed(keys[0][0],"timestamp"),typed(keys[2][0],"timestamp"))
        self.assertEqual(typed(keys[0][0],"timestamp"),typed(keys[1][0],"timestamp"))
        for bad in ("2026-01-01T00:00:00+00:60","2026-01-01T00:00:00+24:00",
                    "2026-01-01T00:00:00","2026-02-30T00:00:00Z"):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                typed(bad,"timestamp")
    def test_keyset_rejects_bad_type_order_and_wrong_continuation(self):
        for bad in ("type","order","next"):
            def setup(p):
                r=self.config(p,"keyset","b",key="code",key_types=["string"],order="asc")
                r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="string")
            def respond(req):
                return httpx.Response(200,json=dict(items=[dict(id=3 if bad=="type" else "a" if bad=="order" else "c",name="r")],next="d" if bad=="next" else None))
            with self.subTest(bad=bad),exercise(respond,change=setup) as (app,host,sent):
                with self.assertRaises(SourceError):
                    search(app)
                self.assertEqual(len(sent),1)
    def test_offset_empty_middle_and_explicit_start(self):
        def setup(p):
            r=self.config(p,"offset",10,stride=5)
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
        def respond(req):
            n=len(sent)
            self.assertEqual(json.loads(req.content)["after"],[10,15,20][n-1])
            return httpx.Response(200,json=dict(items=[] if n==2 else [dict(id=str(n),name="row")],
                                               next=[15,20,None][n-1]))
        with exercise(respond,change=setup) as (app,host,sent):
            result=search(app)
            self.assertEqual(result.status,"ok")
            self.assertEqual([x["code"] for x in result.data["items"]],["1","3"])
            self.assertEqual(len(sent),3)
    def test_duplicate_identity_winner_and_rejection(self):
        for mode in ("first","last","identical","reject"):
            def setup(p):
                r=self.config(p,"page",1)
                r["paging"]["duplicates"]=mode
                r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
            def respond(req):
                n=len(sent)
                self.assertEqual(json.loads(req.content)["after"],n)
                rows=[dict(id="same",name="old" if n==1 else "new")]
                if n==3:
                    rows=[dict(id="next",name="third")]
                return httpx.Response(200,json=dict(items=rows,next=n+1 if n<3 else None))
            with self.subTest(mode=mode),exercise(respond,change=setup) as (app,host,sent):
                if mode in ("reject","identical"):
                    with self.assertRaises(SourceError):
                        search(app)
                    self.assertEqual(len(sent),2)
                else:
                    self.assertEqual(search(app).data["items"],[
                        dict(code="same",name="old" if mode=="first" else "new"),dict(code="next",name="third")])
                    self.assertEqual(len(sent),3)
    def test_cursor_opaque_pinned_start_and_cycle(self):
        def setup(p):
            r=self.config(p,"cursor","opaque:start")
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="string")
        def respond(req):
            n=len(sent)
            self.assertEqual(json.loads(req.content)["after"],["opaque:start","cursor/second!"][n-1])
            return httpx.Response(200,json=dict(items=[dict(id=str(n),name="row")],
                     next="cursor/second!" if n==1 else "opaque:start"))
        with exercise(respond,change=setup) as (app,host,sent):
            result=search(app)
            self.assertEqual(result.status,"partial")
            self.assertEqual(len(sent),2)
            self.assertNotIn("opaque:start",str(result)+host.audit.read_text())
            self.assertNotIn("cursor/second!",str(result)+host.audit.read_text())
    def test_offset_unapproved_stride_stops_before_followup(self):
        def setup(p):
            r=self.config(p,"offset",0,stride=5)
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
        with exercise(lambda req:httpx.Response(200,json=dict(items=[],next=6)),change=setup) as (app,host,sent):
            with self.assertRaises(SourceError):
                search(app)
            self.assertEqual(len(sent),1)

class Anchors(unittest.TestCase):
    def schema(self):
        return {"type":"object","$defs":{"entry":{"$anchor":"entryValue","type":"string","minLength":1}},
                "properties":{"q":{"$ref":"#entryValue"}},"required":["q"],"additionalProperties":False}
    def test_local_anchor_and_closed_registry(self):
        schema=self.schema()
        validate_schema(schema,12)
        validator=schema_validator(schema)
        self.assertTrue(validator.is_valid({"q":"سلام"}))
        self.assertFalse(validator.is_valid({"q":""}))
        self.assertTrue(validator.evolve(schema=schema["properties"]["q"]).is_valid("value"))
        for problem in ("missing","duplicate","external","cycle"):
            schema=self.schema()
            if problem=="missing":
                schema["properties"]["q"]["$ref"]="#missing"
            elif problem=="duplicate":
                schema["$defs"]["other"]={"$anchor":"entryValue","type":"integer"}
            elif problem=="external":
                schema["properties"]["q"]["$ref"]="https://example.invalid/#entryValue"
            else:
                schema["$defs"]["entry"]["$ref"]="#entryValue"
            with self.subTest(problem=problem),patch("socket.socket.connect",side_effect=AssertionError("network")),self.assertRaises(ValueError):
                validate_schema(schema,12)
