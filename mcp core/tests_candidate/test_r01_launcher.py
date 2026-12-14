"""Refuse unpinned candidate launches before making an SDK client."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_read_flow import fixture, post_candidate as c, host, write
from r01_fixture import configure
import run_post_candidate as runner


def artifact():
    return dict(version=c.VERSION,wheel=host.digest(c.WHEEL),manifest=host.digest(c.MANIFEST),
                lock=host.digest(c.LOCK))


class LauncherTests(unittest.TestCase):
    def test_artifact_and_contamination(self):
        pins=artifact()
        runner.verify(**pins)
        for key in pins:
            with self.subTest(key=key), self.assertRaises(ValueError):
                runner.verify(**(pins|{key:"0"*64}))
        with patch.dict(os.environ,{"PYTHONPATH":"unapproved"}),self.assertRaises(ValueError):
            runner.verify(**pins)

    def test_approval_and_input_identity(self):
        pins=artifact()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            p,plan,_,path,profile=fixture(root,core=pins["wheel"])
            r=configure(p)
            p["bank_sha256"]=plan["bank_sha256"]=host.digest(runner.HERE)
            p["plan_sha256"]=host.digest(write(path,plan))
            policy=write(root/"policy.json",p)
            with self.assertRaises(ValueError):
                runner.inputs(root,p|dict(core_sha256="wrong"),pins["wheel"])
            with self.assertRaises(ValueError):
                runner.approved(root,None,pins)
            approval=write(root/"approval.json",dict(status="DRAFT"))
            for pin in ("0"*64,host.digest(approval)):
                with self.assertRaises(ValueError):
                    runner.approved(root,pin,pins)
            plan.update(authorization_ref=p["approval_ref"],read_only_ref=r["evidence"])
            p["plan_sha256"]=host.digest(write(path,plan))
            write(policy,p)
            runner.inputs(root,p,pins["wheel"])
            for file in (path,profile):
                original=file.read_bytes()
                file.write_bytes(original+b" ")
                with self.assertRaises(ValueError):
                    runner.inputs(root,p,pins["wheel"])
                file.write_bytes(original)

    def test_offline_cli(self):
        import json
        import subprocess
        import sys
        args=[sys.executable,"-I","-B",str(runner.HERE),"preflight"]
        for key,value in artifact().items():
            args.extend(["--"+key,value])
        proc=subprocess.run(args,capture_output=True,timeout=240)
        self.assertEqual(proc.returncode,0)
        evidence=json.loads(proc.stdout)
        self.assertEqual(evidence["status"],"PREFLIGHT_PASS")
        self.assertEqual(len(evidence["matrix"]),16)
        self.assertEqual(sum(row["requests"] for row in evidence["matrix"]),35)
        from r01_fixture import SECRETS
        for secret in (*SECRETS,"cursor_nonce"):
            self.assertNotIn(secret.encode(),proc.stdout+proc.stderr)
        if os.environ.get("R01_STDIO_EVIDENCE"):
            Path(os.environ["R01_STDIO_EVIDENCE"]).write_bytes(proc.stdout)
