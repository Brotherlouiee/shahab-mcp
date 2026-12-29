"""R17 checkpoint 05 developer probes; explicit policies, no external traffic."""
import json
import unittest
from unittest.mock import patch
import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.read_fields import validate_schema,schema_validator
from shahab_mcp_core.read_paging import typed
from test_wire import exercise,search,SourceError,payload_plan
from test_read_flow import FILTERS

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

    def _terminal_cursor(self,p):
        r=self.config(p,"cursor",None)
        r["pages"]=4
        r["paging"].update(duplicates="reject",
                           terminal=dict(kind="empty_result_total",total_path=["total"]))
        schema=r["steps"][0]["codec"]["schema"]
        schema["properties"]["position"]=dict(type="string")
        schema["required"]=[name for name in schema.get("required",[]) if name!="position"]
        return r

    def test_reviewed_cursor_empty_page_stops_without_following_terminal_token(self):
        for terminal_token in ("opaque/terminal-token!",None,"missing"):
            def respond(req):
                n=len(sent)
                body=json.loads(req.content)
                if n==1:
                    self.assertNotIn("after",body)
                    return httpx.Response(200,json=dict(total=2,items=[dict(id="a",name="first")],
                                                        next="opaque/first-token!"))
                if n==2:
                    self.assertEqual(body["after"],"opaque/first-token!")
                    return httpx.Response(200,json=dict(total=2,items=[dict(id="b",name="second")],
                                                        next="opaque/second-token!"))
                self.assertEqual(n,3)
                self.assertEqual(body["after"],"opaque/second-token!")
                out=dict(total=2,items=[])
                if terminal_token!="missing":
                    out["next"]=terminal_token
                return httpx.Response(200,json=out)
            with self.subTest(terminal_token=terminal_token),exercise(respond,change=self._terminal_cursor) as (app,host,sent):
                result=search(app)
                self.assertEqual(result.status,"ok")
                self.assertEqual([x["code"] for x in result.data["items"]],["a","b"])
                self.assertEqual(len(sent),3)
                self.assertFalse(host.read_checkpoints)
                for token in ("opaque/first-token!","opaque/second-token!","opaque/terminal-token!"):
                    self.assertNotIn(token,str(result)+host.audit.read_text())

    def test_reviewed_cursor_rejects_incomplete_or_invalid_total(self):
        for terminal_doc in (dict(total=2,items=[],next="unused"),
                             dict(total=False,items=[],next="unused"),
                             dict(items=[],next="unused")):
            def respond(req):
                if len(sent)==1:
                    return httpx.Response(200,json=dict(total=2,items=[dict(id="a",name="first")],next="next-token"))
                return httpx.Response(200,json=terminal_doc)
            with self.subTest(terminal_doc=terminal_doc),exercise(respond,change=self._terminal_cursor) as (app,host,sent):
                with self.assertRaises(SourceError):
                    search(app)
                self.assertEqual(len(sent),2)

    def test_cursor_without_terminal_policy_can_continue_after_empty_page(self):
        def setup(p):
            r=self._terminal_cursor(p)
            del r["paging"]["terminal"]
        def respond(req):
            n=len(sent)
            return httpx.Response(200,json=dict(items=[] if n==2 else [dict(id=str(n),name="row")],
                                                next={1:"first-cursor",2:"second-cursor",3:None}[n]))
        with exercise(respond,change=setup) as (app,host,sent):
            result=search(app)
            self.assertEqual(result.status,"ok")
            self.assertEqual([x["code"] for x in result.data["items"]],["1","3"])
            self.assertEqual(len(sent),3)

    def test_restored_cursor_history_cannot_be_projected(self):
        def setup(p):
            r=self._terminal_cursor(p)
            r["pages"]=2
        def respond(req):
            n=len(sent)
            return httpx.Response(200,json=dict(total=3,
                items=[dict(id=str(n),name="historical-cursor" if n==3 else "row")],
                next={1:"historical-cursor",2:"current-cursor",3:None}[n]))
        with exercise(respond,change=setup) as (app,host,sent):
            self.assertEqual(search(app).status,"partial")
            self.assertTrue(host.request_read_resume(bank_id="alpha",session_id=app.session_id,
                operation="branches",contract="search",filters=FILTERS))
            host.p["run_id"]="fixture_cursor_resume"
            provider=__import__("test_read_flow").host.Provider(host.channel())
            client=SourceClient(app.client.profile,transport=app.client._transport,
                clock=app.client._clock,monotonic_clock=app.client._monotonic,budget_authority=provider)
            resumed=GenericBankAdapter(app.client.profile,client=client,authorization_provider=provider)
            resumed.session_id=app.session_id
            with self.assertRaises(SourceError):
                search(resumed)
            self.assertEqual(len(sent),3)

    def test_explicit_durable_resume_across_fresh_provider_and_run(self):
        def setup(p):
            r=self.config(p,"page",1)
            r["pages"]=2
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
        oracle=[dict(code="r1",name="one"),dict(code="r2",name="two"),dict(code="r3",name="three")]
        def respond(req):
            page=json.loads(req.content)["after"]
            return httpx.Response(200,json=dict(items=[dict(id=oracle[page-1]["code"],name=oracle[page-1]["name"])],
                                                  next=page+1 if page<3 else None))
        with exercise(respond,change=setup) as (app,host,sent):
            first=search(app)
            self.assertEqual(first.status,"partial")
            self.assertEqual(first.data["items"],oracle[:2])
            self.assertEqual(len(host.read_checkpoints),1)
            old_run=host.p["run_id"]
            saved=next(iter(host.read_checkpoints.values()))["payload"]
            parent_sha256=saved["parent"]

            self.assertTrue(host.request_read_resume(bank_id="alpha",session_id=app.session_id,
                operation="branches",contract="search",filters=FILTERS))
            host.p["run_id"]="fixture_run_resume"
            provider=__import__("test_read_flow").host.Provider(host.channel())
            client=SourceClient(app.client.profile,transport=app.client._transport,
                clock=app.client._clock,monotonic_clock=app.client._monotonic,budget_authority=provider)
            resumed=GenericBankAdapter(app.client.profile,client=client,authorization_provider=provider)
            resumed.session_id=app.session_id
            second=search(resumed)
            self.assertEqual(second.status,"ok")
            self.assertEqual(second.data["items"],[oracle[2]])
            self.assertEqual([*first.data["items"],*second.data["items"]],oracle)
            self.assertEqual(len(sent),3)
            evidence=[s.get("continuation_v1") for s in second.sources if s.get("continuation_v1")]
            self.assertEqual(evidence,[{"previous_run":old_run,"committed_records":2,
                                         "continued_after_parent_sha256":parent_sha256}])
            self.assertFalse(host.read_checkpoints)

    def test_checkpoint_never_resumes_without_fresh_host_approval(self):
        def setup(p):
            r=self.config(p,"page",1)
            r["pages"]=1
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
        def respond(req):
            page=json.loads(req.content)["after"]
            return httpx.Response(200,json=dict(items=[dict(id=str(page),name="row")],next=page+1))
        with exercise(respond,change=setup) as (app,host,sent):
            search(app)
            self.assertEqual(len(host.read_checkpoints),1)
            with self.assertRaises(SourceError):
                search(app)
            self.assertEqual(len(sent),1)
            self.assertEqual(len(host.read_checkpoints),1)

    def test_tampered_checkpoint_denies_before_dispatch(self):
        def setup(p):
            r=self.config(p,"page",1)
            r["pages"]=1
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
        def respond(req):
            page=json.loads(req.content)["after"]
            return httpx.Response(200,json=dict(items=[dict(id=str(page),name="row")],next=page+1))
        with exercise(respond,change=setup) as (app,host,sent):
            search(app)
            key=next(iter(host.read_checkpoints))
            host.read_checkpoints[key]["payload"]["parent"]="0"*64
            self.assertTrue(host.request_read_resume(bank_id="alpha",session_id=app.session_id,
                operation="branches",contract="search",filters=FILTERS))
            host.p["run_id"]="fixture_run_tampered"
            with self.assertRaises(SourceError):
                search(app)
            self.assertEqual(len(sent),1)

    def test_expired_or_context_mismatched_checkpoint_denies_before_dispatch(self):
        from shahab_mcp_core.read_checkpoint import digest
        mutations=(
            ("expired",lambda payload: payload.update(expires=0)),
            ("session",lambda payload: payload.update(session_id="another-user-session")),
            ("operation",lambda payload: payload.update(operation="another-operation")),
            ("contract",lambda payload: payload.update(contract="another-contract")),
            ("context",lambda payload: payload.update(context="0"*64)),
            ("rule",lambda payload: payload.update(rule_sha256="0"*64)),
        )
        for label,mutate in mutations:
            def setup(p):
                r=self.config(p,"page",1)
                r["pages"]=1
                r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="integer")
            def respond(req):
                page=json.loads(req.content)["after"]
                return httpx.Response(200,json=dict(items=[dict(id=str(page),name="row")],next=page+1))
            with self.subTest(case=label),exercise(respond,change=setup) as (app,host,sent):
                search(app)
                key=next(iter(host.read_checkpoints))
                envelope=host.read_checkpoints[key]
                mutate(envelope["payload"])
                envelope["digest"]=digest(envelope["payload"])
                self.assertTrue(host.request_read_resume(bank_id="alpha",session_id=app.session_id,
                    operation="branches",contract="search",filters=FILTERS))
                host.p["run_id"]="fixture_run_invalid_checkpoint"
                with self.assertRaises(SourceError):
                    search(app)
                self.assertEqual(len(sent),1)

    def test_optional_initial_cursor_uses_only_existing_contract(self):
        def setup(p):
            r=self.config(p,"cursor",None)
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="string")
            r["steps"][0]["codec"]["schema"]["required"]=[
                name for name in r["steps"][0]["codec"]["schema"].get("required",[]) if name!="position"]
        def respond(req):
            body=json.loads(req.content)
            if len(sent)==1:
                self.assertNotIn("after",body)
                return httpx.Response(200,json=dict(items=[dict(id="a",name="first")],next="opaque-next"))
            self.assertEqual(body["after"],"opaque-next")
            return httpx.Response(200,json=dict(items=[dict(id="b",name="second")],next=None))
        with exercise(respond,change=setup) as (app,host,sent):
            result=search(app)
            self.assertEqual(result.status,"ok")
            self.assertEqual([row["code"] for row in result.data["items"]],["a","b"])
            self.assertEqual(len(sent),2)

        def invalid_setup(p):
            r=self.config(p,"cursor",7)
            r["steps"][0]["codec"]["schema"]["properties"]["position"]=dict(type="string")
        with self.assertRaises(ValueError):
            with exercise(lambda req:httpx.Response(200,json=dict(items=[],next=None)),change=invalid_setup):
                self.fail("invalid initial cursor passed Host preflight")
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
