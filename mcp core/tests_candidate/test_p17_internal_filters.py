"""P17 internal-only filter semantics, existing Host and real TLS peer."""
import json,unittest
from test_wire import server,wire
from shahab_mcp_core import read_wire as w
from test_payload import payload_plan
from test_read_flow import exercise,search,FILTERS

def setup(policy, paging=False, wrong=None):
    template={k:{"$field":k} for k in ("province","city","code","order")}
    if paging:template["position"]={"$field":"position"}
    rule=payload_plan(policy,"json","application/json",template)
    step=rule["steps"][0]
    step["mapping"].pop("query")
    step["codec"]["schema"]["properties"].pop("q")
    step["codec"]["schema"]["required"].remove("q")
    props={"code":{"type":"string"},"label":{"type":"string"}}
    rule["result"]=dict(path=["items"],fields={"id":"code","label":"label"},empty=True,
         version=1,schema=dict(type="object",properties=props,required=list(props),additionalProperties=False))
    rule["internal_filters"]={"query":"label"}
    if paging:
        rule.update(pages=2,paging=dict(version=2,kind="page",field="position",source=dict(kind="json",path=["next"]),start=1,identity=["code"],duplicates="identical"))
        step["codec"]["schema"]["properties"]["position"]={"type":"integer"}
        step["codec"]["schema"]["required"].append("position")
    if wrong=="wire":
        step["mapping"]["query"]="q"
        step["codec"]["schema"]["properties"]["q"]={"type":"string"}
        step["codec"]["schema"]["required"].append("q")
    if wrong=="field":rule["internal_filters"]["query"]="not_public"
    if wrong=="type":
        props["label"]={"type":"integer"}
    if wrong=="undeclared":rule["internal_filters"]={"not_selected":"label"}
    step["wire"]=wire("1.0")
    return rule

class InternalFilters(unittest.TestCase):
    def actual(self,paging=False):
        received=[]
        def oracle(body):
            req=json.loads(body)
            assert set(req)==({"province","city","code","order","position"} if paging else {"province","city","code","order"})
            assert req["province"]==FILTERS["province"] and req["city"]==FILTERS["city"] and req["code"]==FILTERS["branch_code"]
            if paging and req["position"]==1:
                return json.dumps({"items":[{"id":"excluded1","label":"other"}],"next":2}).encode()
            return json.dumps({"items":[{"id":"a","label":FILTERS["query"]},{"id":"b","label":"other"}],"next":None}).encode()
        with server("1.0",received,oracle) as (port,ca),exercise(
            lambda req:w.perform(req,"127.0.0.1",port,ca),change=lambda p:setup(p,paging)) as (app,host,sent):
            out=search(app)
            self.assertEqual(out.status,"ok")
            self.assertEqual(out.data["items"],[{"code":"a","label":FILTERS["query"]}])
            self.assertEqual(len(received),2 if paging else 1)
            self.assertTrue(all(b"q" not in body for _,body in received))
            self.assertEqual(host.reserved,0)
    def test_internal_not_sent_and_exact_output(self):self.actual()
    def test_empty_selected_page_still_progresses(self):self.actual(True)
    def test_undeclared_or_wire_mapped_or_bad_type_denied(self):
        for wrong in ("wire","field","type","undeclared"):
            with self.subTest(wrong=wrong),self.assertRaises(ValueError):
                with exercise(lambda _:self.fail("unauthorized dispatch"),change=lambda p:setup(p,wrong=wrong)):
                    pass

if __name__=="__main__":unittest.main()
