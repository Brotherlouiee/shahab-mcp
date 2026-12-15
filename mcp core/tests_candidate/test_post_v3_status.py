"""A04.4/R03. A 304 never authorizes a new representation or a POST."""
from copy import deepcopy
from hashlib import sha256
import unittest
import httpx
from test_payload import payload_plan
from test_read_flow import exercise, search, SourceError
from test_wire import DATA
from r01_fixture import binding


class Status(unittest.TestCase):
    def test_no_content(self):
        for code in (204,205):
            for outcome in ("ok","body","unsolicited","different"):
                def change(p):
                    step = payload_plan(p,"json","application/json",{})["steps"][0]
                    if outcome != "unsolicited":
                        step["precondition"] = {"status":code}
                def respond(req):
                    self.assertEqual(req.method, "POST")
                    return httpx.Response(304 if outcome=="different" else code,
                                          content=DATA if outcome=="body" else b"")
                with self.subTest(code=code,outcome=outcome), exercise(respond,change=change) as (app,h,sent):
                    if outcome=="ok":
                        result = search(app)
                        self.assertEqual((result.status,result.data["items"]),("not_found",[]))
                        self.assertEqual(result.sources[0]["status_code"],code)
                        self.assertEqual(result.sources[0]["response_bytes"],0)
                    else:
                        with self.assertRaises(SourceError):
                            search(app)
                    self.assertEqual((len(sent),h.reserved),(1,0))

    def test_range(self):
        for mode in ("ok","wrong-range","wrong-data"):
            def change(p):
                step = payload_plan(p,"json","application/json",{})["steps"][0]
                step["precondition"] = dict(status=206,start=0,end=len(DATA)-1,
                    size=len(DATA)+3,sha256=sha256(DATA).hexdigest())
            def respond(req):
                self.assertEqual(req.headers["range"],f"bytes=0-{len(DATA)-1}")
                interval = f"bytes 0-{len(DATA)-1}/{len(DATA)+3}"
                return httpx.Response(206,headers={"Content-Type":"application/json",
                    "Content-Range":"bytes 0-0/1" if mode=="wrong-range" else interval},
                    content=DATA if mode!="wrong-data" else DATA.replace(b"01",b"02"))
            with self.subTest(mode=mode),exercise(respond,change=change) as (app,h,sent):
                if mode=="ok":
                    result = search(app)
                    self.assertEqual((result.status,result.data["items"]),("partial",[{"code":"01"}]))
                    self.assertEqual(result.sources[0]["status_code"],206)
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                self.assertEqual((len(sent),h.reserved),(1,0))

    def test_revalidate(self):
        for mode in ("ok","bad-tag","no-store","wrong-tag","vary","bad-body"):
            def change(p):
                r = payload_plan(p,"json","application/json",{"value":{"$field":"prior"}})
                dest = r["steps"][0]
                prior = dict(deepcopy(dest),id="snapshot",url="https://alpha.example.test/prior",
                             method="GET",codec=None,mapping={})
                probe = dict(deepcopy(prior),id="probe",precondition=dict(
                    status=304,etag='"v1"',reuse="snapshot"))
                dest["bindings"] = [binding("probe",dict(kind="json",path=["value"]),"prior")]
                dest["codec"]["schema"]["properties"]["prior"] = {"type":"string"}
                r["steps"] = [prior,probe,dest]
            def respond(req):
                if len(sent)==1:
                    headers = {"ETag":'"v2"' if mode=="wrong-tag" else '"v1"'}
                    if mode=="no-store":
                        headers["Cache-Control"]="private, no-store"
                    if mode=="vary":
                        headers["Vary"]="*"
                    return httpx.Response(200,headers=headers,json={"value":"sample_prior"})
                if len(sent)==2:
                    self.assertEqual(req.headers["if-none-match"],'"v1"')
                    return httpx.Response(304,headers={"ETag":'"v2"' if mode=="bad-tag" else '"v1"'},
                                          content=b"x" if mode=="bad-body" else b"")
                self.assertEqual(req.content,b'{"value":"sample_prior"}')
                return httpx.Response(200,headers={"Content-Type":"application/json"},content=DATA)
            with self.subTest(mode=mode),exercise(respond,change=change) as (app,h,sent):
                if mode=="ok":
                    result = search(app)
                    self.assertEqual(result.status,"ok")
                    self.assertEqual([s["status_code"] for s in result.sources],[200,304,200])
                    self.assertEqual(h.used,len(b'{"value":"sample_prior"}')+len(DATA))
                else:
                    with self.assertRaises(SourceError):
                        search(app)
                    self.assertFalse(any(r.method=="POST" for r in sent))
                self.assertEqual(h.reserved,0)
