from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from legacy_peer import VECTORS, MEDIA, respond
from test_payload import payload_plan
from test_read_flow import exercise, search, SourceError, fixture, host, write, post_candidate
import run_post_candidate as runner
from shahab_mcp_core.read_payload import unpack, pack

CALL = dict(method="catalog.read", params=["آب",42,False,None])
ROW = {"id":42, "label":"آب", "active":False}
VERSIONS = {"amf0":0,"amf3":3,"burlap":1,"hessian1":1}


def options(kind):
    return dict(method="catalog.read", version=VERSIONS[kind], depth=12, nodes=128,
                parameters={"type":"array","prefixItems":[{"type":t} for t in
                    ("string","integer","boolean","null")],"minItems":4,"maxItems":4},
                result={"type":"array","items":{"type":"object","required":list(ROW),
                    "properties":{"id":{"type":"integer"},"label":{"type":"string"},"active":{"type":"boolean"}},
                    "additionalProperties":False}})


def configure(policy, kind):
    decoder = dict(format=kind, media=MEDIA[kind], options=options(kind))
    rule = payload_plan(policy, kind, MEDIA[kind], deepcopy(CALL), options(kind), decoder)
    rule["result"]["fields"] = {"label":"name"}
    return rule


class Legacy(unittest.TestCase):
    def test_independent(self):
        for kind in MEDIA:
            with self.subTest(kind=kind):
                self.assertEqual(pack(kind, CALL, options(kind)), VECTORS[kind+".call"])
                result = unpack(kind, VECTORS[kind+".reply"], options(kind))
                self.assertEqual(result, [ROW, ROW])
                for row in result:
                    self.assertIs(row["active"], False)
                    self.assertIs(type(row["id"]), int)
                with self.assertRaisesRegex(SourceError, "rpc_fault"):
                    unpack(kind, VECTORS[kind+".fault"], options(kind))

    def test_denials(self):
        for kind in MEDIA:
            for key, bad in [("method","catalog.write"),("params",["آب",True,False,None])]:
                def change(policy):
                    step = configure(policy, kind)["steps"][0]
                    step["codec"]["template"][key] = bad
                with self.subTest(kind=kind,key=key), self.assertRaises(ValueError), exercise(
                        lambda req:self.fail(), change=change):
                    self.fail()

    def test_wire(self):
        for kind in MEDIA:
            for outcome in ("reply","fault"):
                with self.subTest(kind=kind, outcome=outcome), exercise(
                        lambda req:respond(kind, req, outcome),change=lambda p:configure(p,kind)) as (app,h,sent):
                    if outcome=="fault":
                        with self.assertRaisesRegex(SourceError,"rpc_fault"):
                            search(app)
                    else:
                        self.assertEqual(search(app).data["items"], [{"name":"آب"}]*2)
                    self.assertEqual((len(sent), h.reserved), (1,0))

    def test_reject_invalid(self):
        for kind in MEDIA:
            wire = VECTORS[kind+".reply"]
            invalid = [wire[:-1], wire+b"!", b"", bytes([255])+wire[1:]]
            if kind=="burlap":
                invalid.extend([wire.replace(b"<ref>1",b"<ref>9"), wire.replace(b"boolean",b"unknown"),
                                b'<!DOCTYPE a>'+wire, wire.replace(b"<length>2",b"<length>3")])
            elif kind=="amf3":
                invalid.extend([wire[:-1]+b"\x7e",wire.replace(b"\x0a\x33", b"\x0a\x37"),
                                wire.replace(b"\x0a\x33\x01", b"\x0a\x33\x03X")])
            elif kind=="amf0":
                invalid.extend([wire[:-1]+b"\x7e",wire.replace(b"\x03\x00\x02id",b"\x10\x00\x02id")])
            else:
                invalid.extend([wire.replace(b"LinkedHashMap",b"UnknownObject"),wire[:-2]+b"\x7ez"])
            for index, data in enumerate(invalid):
                with self.subTest(kind=kind,index=index), self.assertRaises(ValueError):
                    unpack(kind,data,options(kind))
            for name in ("nodes","depth"):
                with self.subTest(kind=kind,budget=name), self.assertRaises(ValueError):
                    unpack(kind,wire,options(kind)|{name:1})

    def test_no_class_lookup(self):
        bad = VECTORS["amf3.reply"].replace(b"\x0a\x33\x01", b"\x0a\x33\x03X")
        with patch("pyamf.get_class_alias") as lookup, self.assertRaises(ValueError):
            unpack("amf3", bad, options("amf3"))
        lookup.assert_not_called()


class LegacySDK(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        pin = host.digest(post_candidate.WHEEL)
        for kind in MEDIA:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                p, plan, _, path, profile = fixture(root, "json", core=pin)
                rule = configure(p,kind)
                plan["bank_sha256"] = p["bank_sha256"] = host.digest(runner.HERE)
                plan.update(authorization_ref=p["approval_ref"],read_only_ref=rule["evidence"],
                    optional_lock_sha256=host.digest(runner.HERE.parent/"requirements-post-optional-v2.lock"),
                    legacy_lock_sha256=host.digest(runner.legacy_lock(rule)))
                p["plan_sha256"] = host.digest(write(path,plan))
                write(root/"policy.json",p)
                out = await runner.run(root,root,p,dict(wheel=pin),scenario="legacy-"+kind,expected_rows=2)
                self.assertEqual((out["records"],out["requests"]), (2,1))
                self.assertEqual(out["decoded_bytes"],len(VECTORS[kind+".reply"]))
                print("C07",kind,out["records"],out["receipts"])
