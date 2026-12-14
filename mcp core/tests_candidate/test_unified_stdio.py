import json
from pathlib import Path
import tempfile
import unittest

from test_read_flow import fixture,host,write,post_candidate
from test_unified import ordered
from test_protocol import cases,configure_protocol
from test_payload import payload_plan
import run_post_candidate as runner
from test_composition import all_vectors,case


class UnifiedStdio(unittest.IsolatedAsyncioTestCase):
    async def test_sdk(self):
        await self.run_cases(["observed","large","service",*[x[0] for x in cases()]])

    async def test_codec_sdk(self):
        await self.run_cases(["wire-"+x[0] for x in all_vectors()])

    async def run_cases(self,scenarios):
        pin=host.digest(post_candidate.WHEEL)
        for scenario in scenarios:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as td:
                root=Path(td)
                p,plan,_,path,profile=fixture(root,"form" if scenario in ("observed","large") else "json",core=pin)
                if scenario in ("observed","large"):
                    r=ordered(p,150 if scenario=="large" else 0)
                    count=20
                elif scenario.startswith("wire-"):
                    vector=next(x for x in all_vectors() if x[0]==scenario[5:])
                    r=case(p,vector,"json","single")
                    count=1
                elif scenario=="service":
                    r=payload_plan(p,"json","application/json",{"name":{"$field":"service_id"}})
                    config=json.loads(profile.read_bytes())
                    r.update(operation="service_details",filters={"service_id":"catalog"},pairs=[],
                             result=dict(path=["items"],fields={"name":"name"},empty=True))
                    config["read_contracts"]={"service_details":"search"}
                    p["profile_sha256"]=host.digest(write(profile,config))
                    step=r["steps"][0]
                    step["mapping"]={"service_id":"service_id"}
                    step["codec"]["schema"].update(properties={"service_id":{"type":"string"}},required=["service_id"])
                    count=1
                else:
                    r=configure_protocol(p,next(x for x in cases() if x[0]==scenario))
                    count=2 if scenario=="rpc2" else 1
                plan["bank_sha256"]=p["bank_sha256"]=host.digest(runner.HERE)
                plan.update(authorization_ref=p["approval_ref"],read_only_ref=r["evidence"],
                    optional_lock_sha256=host.digest(runner.HERE.parent/"requirements-post-optional.lock"))
                p["plan_sha256"]=host.digest(write(path,plan))
                write(root/"policy.json",p)
                evidence=await runner.run(root,root,p,dict(wheel=pin),scenario=scenario,expected_rows=count)
                self.assertEqual(evidence["records"],count)
