"""AC15. No production launcher option. Only the exact installed test candidate."""
import importlib.metadata
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from mcp import Client
from mcp.client.stdio import StdioServerParameters
import shahab_mcp_core
from test_read_flow import fixture, host, post_candidate, FILTERS, write, ROOT, sha256, mapped

WORKER = r'''
import sys, json, hashlib, httpx, socket
from pathlib import Path
def deny_network(event, args):
    # Windows asyncio makes its internal wakeup pair over local TCP.
    if (event == "socket.connect" and args[1][0] in ("127.0.0.1","::1")
            and sys._getframe(1).f_code is socket._fallback_socketpair.__code__):
        return
    if event in ("socket.connect","socket.getaddrinfo","socket.sendto"):
        raise PermissionError("offline fixture")
sys.addaudithook(deny_network)
# Exercise the Windows fallback on both CI systems.
with_pair = socket._fallback_socketpair()
for end in with_pair:
    end.close()
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.server import run_stdio
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient
import shahab_mcp_core
assert sys.flags.isolated and Path(shahab_mcp_core.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
scripts, channel, profile, launcher, profile_pin = sys.argv[1:]
sys.path.insert(0,scripts)
import test_host_authority as h
assert h.digest(h.__file__) == launcher and h.digest(profile) == profile_pin
provider = h.Provider(channel)
loaded = load_profile(profile)
class SyntheticAdapter(GenericBankAdapter):
    def _branches(self, province=None, city=None, branch_code=None, query=None, limit=50, page_token=None):
        if page_token is not None:
            raise ValueError("external cursor")
        return self._read_contract("branches",dict(province=province,city=city,branch_code=branch_code,
                                                  query=query,sort="asc"))
def observe(req):
    assert req.url.host == "alpha.example.test"
    with Path("wire.jsonl").open("a") as out:
        print(json.dumps([req.method,req.headers.get("content-type"),req.headers["accept"],
                          hashlib.sha256(req.content).hexdigest()]),file=out)
    if req.method=="GET":
        return httpx.Response(200,headers={"content-type":"text/html",
            "set-cookie":"sid=temporary_cookie; Secure; Path=/"},
            content=b'<input type="hidden" name="csrf" value="temporary_value">')
    if req.headers["content-type"]=="application/x-www-form-urlencoded":
        assert req.headers["cookie"]=="sid=temporary_cookie" and b"token=temporary_value" in req.content
        if b"position=second" not in req.content:
            return httpx.Response(200,json={"items":[{"code":"0012"}],"next":"second"})
    return httpx.Response(200,json={"items":[{"code":"0012"}]})
client = SourceClient(loaded,transport=httpx.MockTransport(observe))
run_stdio(loaded,adapter=SyntheticAdapter(loaded,client=client,authorization_provider=provider),
          authorization_provider=provider)
'''


class InstalledRead(unittest.IsolatedAsyncioTestCase):
    async def test_candidate_stdio(self):
        self.assertTrue(sys.flags.isolated)
        self.assertEqual(importlib.metadata.version("mcp"),"2.3.0")
        self.assertEqual(shahab_mcp_core.__version__, post_candidate.VERSION)
        package = Path(shahab_mcp_core.__file__).resolve().parent
        self.assertTrue(package.is_relative_to(Path(sys.prefix).resolve()))
        manifest = json.loads(post_candidate.MANIFEST.read_bytes())
        pin = manifest["wheel"]["sha256"]
        self.assertEqual(host.digest(post_candidate.WHEEL),pin)
        with zipfile.ZipFile(post_candidate.WHEEL) as z:
            self.assertEqual({p.relative_to(package.parent).as_posix():p.read_bytes()
                              for p in package.rglob("*") if p.suffix in (".py",".json")},
                             {p:z.read(p) for p in z.namelist() if p.startswith("shahab_mcp_core/")
                              and p.endswith((".py",".json"))})
        for kind in ("json","form","multipart","xml"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                multi = kind=="form"
                p,plan,loaded,path,profile = fixture(root,kind,core=pin,
                    csrf="hidden" if multi else None,paging="cursor" if multi else None)
                plan["bank_sha256"] = p["bank_sha256"] = sha256(WORKER.encode()).hexdigest()
                p["plan_sha256"] = host.digest(write(path,plan))
                policy = write(root/"policy.json",p)
                host.validate(p,plan,loaded.profile,path,profile)
                h = host.Host(p,root/"audit.jsonl",60,loaded=loaded)
                h.pins = {f:host.digest(f) for f in (path,profile,policy,Path(host.__file__))}
                params = StdioServerParameters(command=sys.executable,cwd=str(root),
                    args=["-I","-B","-c",WORKER,str(ROOT/"scripts"),str(h.channel()),str(profile),
                          p["launcher_sha256"],p["profile_sha256"]])
                try:
                    async with Client(params,read_timeout_seconds=30) as client:
                        tools = (await client.list_tools()).tools
                        self.assertEqual(len(tools),15)
                        schemas = {t.name:t.model_dump(mode="json",by_alias=True) for t in tools}
                        snapshot = json.dumps(schemas,indent=2).replace("alpha_","tourism_")
                        self.assertEqual(sha256(snapshot.encode()).hexdigest(),
                            "b6a7a85495210478ddf32a5da2ccc5de6e42965512135378a39064d0db2aa024")
                        args = {k:v for k,v in FILTERS.items() if k!="sort"}
                        result = (await client.call_tool("alpha_branches",args)).structured_content
                        self.assertEqual(result["status"],"ok")
                        self.assertEqual(result["data"]["items"],[{"code":"0012"}]*(2 if multi else 1))
                        self.assertEqual(len(result["sources"]),3 if multi else 1)
                        self.assertEqual((await client.call_tool("alpha_branches",args)).structured_content["status"],"blocked")
                finally:
                    h.close()
                self.assertIsNone(h.failure)
                self.assertEqual((len(h.active),h.reserved),(0,0))
                wire = [json.loads(x) for x in (root/"wire.jsonl").read_text().splitlines()]
                self.assertEqual([x[0] for x in wire],["GET","POST","POST"] if multi else ["POST"])
                rule = p["reads"][0]
                for i,row in enumerate(wire[int(multi):]):
                    body,mime,_ = mapped(rule,"temporary_value" if multi else None,"second" if i else None)
                    self.assertEqual(row[1:],[mime,rule["accept"],sha256(body).hexdigest()])
                for f in root.rglob("*"):
                    if f.is_file():
                        self.assertFalse(any(s in f.read_bytes() for s in (b"temporary_value",b"temporary_cookie")))
                print("AC15",kind,wire,flush=True)
