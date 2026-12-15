"""Offline-only developer checks. No live grant or bank connection."""
import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qsl

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import owner_branches as b
from owner_branch_peer import TABLE
from test_r01_launcher import artifact

GOLD=(ROOT/"tests_candidate/reference/catalogue.form").read_text()
GOLD=GOLD.replace("sisSearchParams%5Bagn_category2%5D=100930",
                  "sisSearchParams%5Bagn_category2%5D=ALL")
URL=b.PAGE+"?utm_source=public"


def entry():
    return {"request":{"url":URL,"method":"POST","cookies":[{"name":"sid","value":"SECRET_NEVER_COPY"}],
        "postData":{"mimeType":"application/x-www-form-urlencoded","text":GOLD}},
        "response":{"status":200,"content":{"mimeType":"text/html","text":TABLE}}}


def synthetic():
    docs=b.build(b.PAGE,URL,("FST01","SND02"),"1234567890123","offline-only","sample")
    return json.loads(json.dumps(docs).replace("www.tourismbank.ir","fixture.invalid"))


class BranchTests(unittest.IsolatedAsyncioTestCase):
    def test_har(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"sample.har"
            def read(items):
                path.write_text(json.dumps(dict(log=dict(entries=items))))
                checks=[]
                result=b.capture(path,checks)
                self.assertNotIn("SECRET_NEVER_COPY",str((checks,result)))
                return result,checks
            encoded=entry()
            encoded["response"]["content"].update(text=base64.b64encode(TABLE.encode()).decode(),encoding="base64")
            params=encoded["request"]["postData"]
            params["params"]=[dict(name=k,value=v) for k,v in parse_qsl(params["text"],keep_blank_values=True)]
            # HAR params carry percent-encoded names/values while text is
            # application/x-www-form-urlencoded. They describe the same body.
            from urllib.parse import quote
            for param in encoded["request"]["postData"]["params"]:
                param["name"]=quote(param["name"],safe="")
                param["value"]=quote(param["value"],safe="")
            result,checks=read([entry(),encoded])
            self.assertEqual(result,(URL,("FST01","SND02")))
            self.assertEqual(checks,[dict(entry=i,projection=dict(status="ok",records=20,fields=6)) for i in range(2)])
            for wire in (GOLD+"&extra=1",GOLD.replace("FST01",""),GOLD.replace("SearchBtn","Other"),
                         GOLD.replace("=1110&","=9999&")):
                self.assertNotEqual(wire,GOLD)
                bad=entry()
                bad["request"]["postData"]["text"]=wire
                with self.assertRaises(ValueError):
                    read([bad])
            bad=entry()
            bad["request"]["postData"]["text"]=GOLD.replace("SND02","OTHER")
            with self.assertRaisesRegex(ValueError,"HAR_NO_UNIQUE_MATCH"):
                read([entry(),bad])
            # Contradictory HAR representations are still rejected.
            conflict=entry()
            conflict["request"]["postData"]["params"]=[
                dict(name=k,value=v) for k,v in parse_qsl(GOLD,keep_blank_values=True)]
            conflict["request"]["postData"]["params"][23]["value"]="9999"
            with self.assertRaisesRegex(ValueError,"HAR_CONFLICT"):
                read([conflict])
            wrong_category=entry()
            wrong_category["request"]["postData"]["text"]=GOLD.replace(
                "sisSearchParams%5Bagn_category2%5D=ALL",
                "sisSearchParams%5Bagn_category2%5D=100930")
            with self.assertRaisesRegex(ValueError,"HAR_NO_UNIQUE_MATCH"):
                read([wrong_category])
            for target in [URL+"&redirect=x",URL+"#bad",URL.replace("https:","http:"),URL.replace(".ir/",".ir.invalid/")]:
                bad=entry()
                bad["request"]["url"]=target
                with self.assertRaises(ValueError):
                    read([bad])

    def test_table_rejection(self):
        rule=synthetic()[2]["reads"][0]
        for body in [TABLE.replace("توضیحات","X"),TABLE.replace("no-more-tables","wrong"),
                     TABLE.replace("<td>2</td>","<td>1</td>"),'<input type="password">'+TABLE]:
            with self.subTest(size=len(body)):
                self.assertNotEqual(b.historical_projection(dict(mimeType="text/html",text=body),rule)["status"],"ok")
        self.assertEqual(b.historical_projection({},rule),{"status":"BODY_UNAVAILABLE"})

    async def test_grant_chain(self):
        with tempfile.TemporaryDirectory() as td, patch("socket.getaddrinfo",side_effect=AssertionError("DNS")), patch(
                "socket.socket.connect",side_effect=AssertionError("connect")):
            root=Path(td)
            a=artifact()
            d=synthetic()
            with self.assertRaises(PermissionError):
                b.review(d,a,root/"denied",lambda prompt:"NO")
            self.assertFalse((root/"denied/reviewed").exists())
            for name in ("bank","plan","policy","approval","marker","pin"):
                folder=root/name
                b.save(folder,b.prepare(d,a))
                pin=b.digest(folder/"approval.json")
                self.assertEqual((await b.execute(folder,a,pin,True))["status"],"READY_FOR_APPROVED_LIVE")
                self.assertFalse((folder/"dispatch.started").exists())
                if name=="marker":
                    b.runner.mark_dispatch(folder,pin)
                elif name=="pin":
                    pin="0"*64
                else:
                    with (folder/(name+".json")).open("ab") as f:
                        f.write(b" ")
                with self.assertRaises(ValueError):
                    await b.execute(folder,a,pin,True)

    async def test_review_byte_identity(self):
        with tempfile.TemporaryDirectory() as td, patch("socket.getaddrinfo",side_effect=AssertionError("DNS")), patch(
                "socket.socket.connect",side_effect=AssertionError("network")):
            root=Path(td)
            a=artifact()
            docs=synthetic()
            def edited(prompt):
                with (root/"edited/draft/policy.json").open("ab") as f:
                    f.write(b" ")
                return "APPROVE "+prompt.split()[-2]
            with self.assertRaises(ValueError):
                b.review(docs,a,root/"edited",edited)
            self.assertFalse((root/"edited/reviewed").exists())
            folder,pin=b.review(docs,a,root/"synthetic",lambda prompt:"APPROVE "+prompt.split()[-2])
            self.assertEqual((await b.execute(folder,a,pin,True))["status"],"READY_FOR_APPROVED_LIVE")
            self.assertEqual(json.loads((folder/"policy.json").read_bytes())["domains"],["fixture.invalid"])
            self.assertFalse((folder/"dispatch.started").exists())

    async def test_category_value(self):
        live_template=b.template("policy")["reads"][0]["steps"][-1]["codec"]["pairs"]
        self.assertEqual([x["value"] for x in live_template
                          if x["name"]=="sisSearchParams[agn_category2]"],["ALL"])
        docs=synthetic()
        pairs=docs[2]["reads"][0]["steps"][-1]["codec"]["pairs"]
        value=[item["value"] for item in pairs if item["name"]=="sisSearchParams[agn_category2]"]
        self.assertEqual(value,["ALL"])
        self.assertEqual([item["value"] for item in pairs if item["name"]=="agn_facilities0[ALL]"],[""])
        self.assertNotEqual(value,["100930"])

    async def test_sdk(self):
        proof=await b.rehearsal(artifact())
        self.assertEqual((proof["status"],len(proof["receipts"])),("OFFLINE_ONLY",3))
        self.assertEqual(len({r[0] for r in proof["receipts"]}),3)
