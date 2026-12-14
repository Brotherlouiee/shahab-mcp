import json
from pathlib import Path
import tempfile
import unittest

from test_read_flow import host,write,future
import post_owner as owner


class Drafts(unittest.TestCase):
    def test_incomplete(self):
        for name in ("tourism","generic","graphql","rpc"):
            root=owner.TEMPLATES/name
            for key in ("bank","policy","plan","approval"):
                self.assertEqual(json.loads((root/(key+".json")).read_bytes())["status"],"DRAFT")
            with self.assertRaises(ValueError):
                owner.pins(root,{})

    def test_review(self):
        for name in ("generic","graphql","rpc"):
            root=owner.TEMPLATES/name
            with tempfile.TemporaryDirectory() as td:
                src=Path(td)
                dst=src/"sealed"
                for key in ("bank","policy","plan"):
                    data=json.loads((root/(key+".json")).read_bytes())
                    if key!="bank":
                        data.update(approval_ref="fixture-only",run_id="offline")
                    if key=="plan":
                        data.update(unresolved=[],read_only_ref="synthetic",authorization_ref="fixture-only")
                    if key=="policy":
                        data["reads"][0].update(evidence="synthetic",expires=future())
                        data.update(expires=future(300))
                    write(src/(key+".json"),data)
                owner.stage(src,dst,{"wheel":"a"*64})
                for k in ("plan","policy"):
                    file=dst/(k+".json")
                    doc=json.loads(file.read_bytes())
                    self.assertEqual(doc["status"],"DRAFT")
                    doc["status"]="APPROVED"
                    if k=="policy":
                        doc["plan_sha256"]=host.digest(dst/"plan.json")
                    write(file,doc)
                owner.runner.inputs(dst,doc,"a"*64)
                with self.assertRaises(ValueError):
                    owner.runner.approved(dst,host.digest(dst/"approval.json"),{"wheel":"a"*64})

    def test_capture(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"test.har"
            req=dict(method="POST",url="https://alpha.example.test/?a=secret",cookies=[{"value":"secret"}],
                     postData=dict(mimeType="application/x-www-form-urlencoded",text="secret=x&secret=y"))
            write(path,dict(log=dict(entries=[dict(request=req,response=dict(status=200,content={"text":"secret"}))])))
            output=owner.capture(path)
            self.assertNotIn("secret",json.dumps(output))
            self.assertEqual(output[0]["repeated_positions"],[1])
