"""Synthetic fixture through the real serialized Host and its private worker channel."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs

import httpx
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient, SourceError
from shahab_mcp_core.read_flow import mapped, scope_for, wire_digest
from test_read_codec import contract, STRING

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import test_host_authority as host
import run_20q_acceptance as runner
import post_candidate

FILTERS = dict(province="P", city="C", branch_code="0012", query="سلام", sort="asc")
TOKEN = "fixture_ephemeral_value"
SID = "fixture_jar_value"


def future(seconds=200):
    return (datetime.now(timezone.utc)+timedelta(seconds=seconds)).isoformat()


def write(path, obj):
    path.write_text(json.dumps(obj), encoding="utf8")
    return path


def fixture(root, kind="json", *, bank="alpha", csrf=None, paging=None, pages=2, core="a"*64, extra_domains=()):
    domain = bank + ".example.test"
    base = "https://" + domain
    seed = base + "/form"
    config = dict(schema_version=1, bank_id=bank, bank_name=bank, tool_prefix=bank,
                  official_domains=[domain,*extra_domains], base_url=base+"/", source_routes={"branches":[seed]},
                  read_contracts={"branches":"search"}, runtime=dict(state_dir="state",
                  evidence_dir="evidence", cache_ttl_seconds=0,max_response_bytes=4096,timeout_seconds=4))
    profile = write(root/"bank.json",config)
    mapping = dict(province="province",city="city",branch_code="code",query="q",sort="order")
    codec = contract(kind, **{k:STRING for k in mapping.values()})
    props = codec["schema"]["properties"]
    props["order"] = dict(type="string",enum=["asc","desc"])
    if paging:
        props["position"] = STRING
    if csrf:
        props["token"] = STRING
        codec["schema"]["required"].append("token")
    rule = dict(operation="branches", contract="search", effect="public_read_only",
                evidence="synthetic-search-reviewed", expires=future(), url=base+"/search",
                accept="application/json", max_bytes=4096, max_request_bytes=65536,
                codec=codec, filters=FILTERS.copy(), mapping=mapping, pages=pages if paging else 1,
                paging=dict(kind=paging,field="position") if paging else None,
                form=seed if csrf else None, cookie="sid" if csrf else None,
                csrf=dict(source=csrf,name="X-CSRF-Token" if csrf=="header" else "csrf",
                          ttl=60, field="token") if csrf else None)
    plan = dict(run_id=root.name.replace("-","_"),mission_id="synthetic",approval_ref="fixture-only",
                module="synthetic",bank_sha256="b"*64,mode="live",status="APPROVED",
                core_wheel={"sha256":core},deadline_seconds=60)
    path = write(root/"plan.json",plan)
    policy = {k:v for k,v in plan.items() if k not in ("core_wheel","deadline_seconds")}
    policy.update(version=2,bank_id=bank,profile_sha256=host.digest(profile),
        plan_sha256=host.digest(path),core_sha256=core,launcher_sha256=host.digest(host.__file__),
        units="dispatch/decoded_bytes/seconds",domains=[domain,*extra_domains],requests=10,total_bytes=65536,
        response_bytes=4096,seconds=60,expires=future(300),seeds=[seed],reads=[rule],
        redirects=[],cache=[],replay=[])
    return policy, plan, load_profile(profile), path, profile


def form(cookie="sid="+SID+"; Secure; Path=/", token=TOKEN):
    body = '<input type="hidden" name="csrf" value="'+token+'">'
    return httpx.Response(200,headers={"content-type":"text/html","set-cookie":cookie,
                                        "X-CSRF-Token":token},content=body)


def records(page=None):
    return httpx.Response(200,json={"items":[{"code":"0012"}],"next":page})


@contextmanager
def exercise(respond, *, change=None, transport=None, **options):
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        p, plan, loaded, path, profile = fixture(root, **options)
        if change:
            change(p)
        host.validate(p,plan,loaded.profile,path,profile)
        audit = root/"audit.jsonl"
        h = host.Host(p,audit,60,loaded=loaded)
        provider = host.Provider(h.channel())
        sent = []
        def observe(req):
            sent.append(req)
            return respond(req)
        client = SourceClient(loaded, transport=transport if transport is not None else httpx.MockTransport(observe))
        adapter = GenericBankAdapter(loaded, client=client, authorization_provider=provider)
        try:
            yield adapter, h, sent
        finally:
            h.close()
            if h.failure or provider.failed or h.active or h.reserved:
                print("IPC_STATE", h.failure, h.ipc_state, provider.seq, provider.failed,
                      len(h.active), h.reserved, round(h.remaining(), 3), file=sys.stderr)
            assert not h.active and h.reserved == 0 and h.failure is None
            for file in root.rglob("*"):
                if file.is_file():
                    data = file.read_bytes()
                    assert TOKEN.encode() not in data and SID.encode() not in data


def search(adapter):
    return adapter._read_contract("branches",FILTERS)


class ReadTests(unittest.TestCase):
    def test_exact_public_post_from_transient_discovery_scope(self):
        from shahab_mcp_core.profile import SiteProfile, load_site_profile
        from r01_fixture import configure, reply
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            p, plan, old, plan_path, profile_path=fixture(root, kind="json", pages=1)
            rule=configure(p, kind="json", mode="multi")
            seed=p["seeds"][0]
            neutral=SiteProfile(site_id=old.profile.bank_id, site_name=old.profile.bank_name,
                official_domains=old.profile.official_domains, base_url=old.profile.base_url,
                source_routes={"public_form":[seed]}, read_contracts={"branches":"search"}, runtime=old.profile.runtime)
            write(profile_path,neutral.model_dump(mode="json"))
            loaded=load_site_profile(profile_path)
            p["module"]=plan["module"]="public_read_contract"
            write(plan_path,plan)
            p["profile_sha256"]=host.digest(profile_path)
            p["plan_sha256"]=host.digest(plan_path)
            p["discovery_scope"]={"root":neutral.base_url,"mode":"reviewed_public_post","seed":seed}
            host.validate(p,plan,loaded.profile,plan_path,profile_path)
            h=host.Host(p,root/"audit.jsonl",60,loaded=loaded)
            provider=host.Provider(h.channel())
            sent=[]
            def observe(req):
                sent.append(req)
                return reply(req,sum(q.url.path=="/search" for q in sent))
            source=SourceClient(loaded,transport=httpx.MockTransport(observe))
            adapter=GenericBankAdapter(loaded,client=source,authorization_provider=provider)
            try:
                result=adapter._read_contract("branches",FILTERS)
                self.assertEqual(result.status,"ok",result.model_dump())
                self.assertTrue(any(req.method=="POST" for req in sent))
                self.assertEqual(h.requests,len(sent))
                self.assertFalse(h.active)
                self.assertEqual(h.reserved,0)
                self.assertFalse(h.flows)
            finally:
                source.close()
                h.close()

    def test_wire_and_receipt(self):
        for kind in ("json","form","multipart","xml","soap11","soap12"):
            with self.subTest(kind=kind), exercise(lambda r:records(),kind=kind) as (a,h,sent):
                result = search(a)
                self.assertEqual((result.status,len(sent)),("ok",1))
                req, = sent
                rule, = h.p["reads"]
                body, mime, extra = mapped(rule)
                self.assertEqual(req.content,body)
                self.assertEqual(req.headers["content-type"],mime)
                self.assertEqual(req.headers["accept"],rule["accept"])
                self.assertNotIn("cookie",req.headers)
                for k,v in extra.items():
                    self.assertEqual(req.headers[k],v)
                self.assertFalse(h.flows)
                log = [json.loads(line) for line in h.audit.read_text().splitlines()]
                self.assertEqual(result.sources[0]["request_sha256"],
                                 next(x["request_sha256"] for x in log if x["event"]=="redacted_response"))
                self.assertNotEqual(result.sources[0]["sha256"],result.sources[0]["request_sha256"])
                with self.assertRaises(SourceError):
                    search(a)
                self.assertEqual(len(sent),1)

    def test_scoped_form_and_pages(self):
        for bank,source in (("alpha","header"),("beta","hidden")):
            for kind, expected in (("page",["1","2"]),("offset",["0","1"]),("cursor",[None,"next_A"])):
                count = 0
                def respond(req):
                    nonlocal count
                    if req.method == "GET":
                        self.assertNotIn("cookie",req.headers)
                        return form()
                    self.assertEqual(req.headers["cookie"],"sid="+SID)
                    fields = parse_qs(req.content.decode())
                    self.assertEqual(fields["token"],[TOKEN])
                    self.assertEqual(fields.get("position",[None])[0],expected[count])
                    self.assertEqual(fields["code"],["0012"])
                    count += 1
                    return records(None if count == 2 else {"page":2,"offset":1,"cursor":"next_A"}[kind])
                with exercise(respond,kind="form",bank=bank,csrf=source,paging=kind) as (a,h,sent):
                    result = search(a)
                    self.assertEqual((result.status,len(result.data["items"])),("ok",2))
                    self.assertEqual([r.method for r in sent],["GET","POST","POST"])
                    self.assertEqual(len({r["request_sha256"] for r in result.sources}),3)
                    self.assertEqual(h.requests,3)
                    self.assertIsNone(a.client._client)
                    self.assertNotIn(TOKEN,str(result))

    def test_reject_cookie_token_and_expiry(self):
        for bad in ("sid=x; Path=/", "sid=x; Secure; Domain=example.test; Path=/",
                    "other=x; Secure; Path=/","sid=x; Secure; Path=/other",
                    "sid=x; Secure; Max-Age=0; Path=/","sid=x; Secure; Domain=beta.example.test; Path=/"):
            with exercise(lambda r:form(cookie=bad),csrf="hidden") as (a,h,sent):
                with self.assertRaises(ValueError):
                    search(a)
                self.assertEqual(len(sent),1)
        for token in ("", "bad token", 'x"><input type="hidden" name="csrf" value="y'):
            with exercise(lambda r:form(token=token),csrf="hidden") as (a,h,sent):
                with self.assertRaises(ValueError):
                    search(a)
                self.assertEqual(len(sent),1)
        with exercise(lambda r:form(),csrf="hidden") as (a,h,sent):
            now = datetime.now(timezone.utc)
            original = a.authorization_provider.bind_step
            elapsed = 0
            def expire_before_post(**args):
                nonlocal elapsed
                if args["size"]:
                    elapsed = 150
                return original(**args)
            a.authorization_provider.bind_step = expire_before_post
            a.client._clock = lambda:now+timedelta(seconds=elapsed)
            with self.assertRaises(SourceError):
                search(a)
            self.assertEqual([r.method for r in sent],["GET"])

    def test_query_page_and_budget_stops(self):
        with exercise(lambda r:records()) as (a,h,sent):
            for change in (dict(sort="wrong"),dict(query="other"),dict(cookie="x"),dict(cursor="x")):
                with self.assertRaises(SourceError):
                    a._read_contract("branches",FILTERS|change)
            self.assertFalse(sent)
        with exercise(lambda r:records("same"),paging="cursor",pages=3) as (a,h,sent):
            with self.assertRaises(ValueError):
                search(a)
            self.assertEqual(len(sent),2)
        with exercise(lambda r:records(77),paging="page") as (a,h,sent):
            with self.assertRaises(ValueError):
                search(a)
            self.assertEqual(len(sent),1)
        with exercise(lambda r:records("next"),paging="cursor",change=lambda p:p.update(requests=1)) as (a,h,sent):
            with self.assertRaisesRegex(SourceError,"budget"):
                search(a)
            self.assertEqual(len(sent),1)

    def test_errors_accounted_once(self):
        def fail(req):
            if isinstance(case,BaseException):
                raise case
            if type(case) is int:
                return httpx.Response(case, headers={"Location":"https://other.example.test"})
            return httpx.Response(200,headers={"content-type":case},content=b"x"*4097 if case=="application/json" else b"x")
        for case in (301,302,303,307,308,400,503,httpx.ReadTimeout("timeout"),
                     httpx.ReadError("broken"),asyncio.CancelledError(),"text/plain","application/json"):
            with self.subTest(case=case), exercise(fail) as (a,h,sent):
                with self.assertRaises(asyncio.CancelledError if isinstance(case,asyncio.CancelledError) else SourceError):
                    search(a)
                self.assertEqual(len(sent),1)
                self.assertEqual(h.used,4096 if case=="application/json" else int(case=="text/plain"))
                self.assertEqual(h.reserved,0)

    def test_expired_unknown_or_extended_policy(self):
        with tempfile.TemporaryDirectory() as td:
            p,plan,loaded,path,profile = fixture(Path(td))
            for patch_ in (dict(version=3),dict(version=True),dict(extra="header"),dict(launcher_sha256=""),
                           dict(profile_sha256=""),dict(plan_sha256=""),dict(expires=future(-1))):
                with self.assertRaises(ValueError):
                    host.validate(p|patch_,plan,loaded.profile,path,profile)
            for change in (dict(max_request_bytes=65537),dict(accept="*/*"),dict(cookie="raw"),
                           dict(url="https://user@alpha.example.test/"),dict(url="http://alpha.example.test"),
                           dict(url="https://alpha.example.test/a#x"),dict(effect="unknown"),
                           dict(evidence=""),dict(operation="other"),dict(expires=future(-1)),
                           dict(contract="bogus"),dict(headers={"Host":"wrong"})):
                with self.assertRaises(ValueError):
                    host.validate(p|{"reads":[p["reads"][0]|change]},plan,loaded.profile,path,profile)

    def test_exact_grant_atomicity_and_parent(self):
        with exercise(lambda r:records()) as (a,h,sent):
            r = h.p["reads"][0]
            args = dict(bank_id="alpha",session_id=a.session_id,operation="branches",
                        contract="search",filters=FILTERS)
            self.assertFalse(h.handle("worker","open_flow",args|dict(bank_id="beta")))
            opened = h.handle("worker","open_flow",args)
            body,mime,_ = mapped(r)
            scope = scope_for("alpha",a.session_id,opened["run"],r,0,None)
            digest = sha256(body).hexdigest()
            identity = wire_digest("POST",r["url"],mime,r["accept"],digest,{},scope)
            bind = dict(scope=scope,body_hash=digest,size=len(body),mime=mime,headers={},identity=identity)
            for i,wrong in enumerate(("beta","other","wrong","action","unknown",1,"a"*64,"a"*64)):
                changed = scope.copy()
                changed[i] = wrong
                self.assertFalse(h.handle("worker","bind_step",bind|dict(scope=changed)))
            for wrong in (dict(size=len(body)+1),dict(body_hash="0"*64),dict(identity="0"*64),
                          dict(mime="text/xml"),dict(headers={"Host":"wrong"})):
                self.assertFalse(h.handle("worker","bind_step",bind|wrong))
            for mime2,accept2,headers in (("text/xml",r["accept"],{}),(mime,"text/html",{}),
                                         (mime,r["accept"],{"Cookie":"x"})):
                self.assertNotEqual(identity,wire_digest("POST",r["url"],mime2,accept2,digest,headers,scope))
            grant = h.handle("worker","bind_step",bind)
            reserve = dict(grant=grant,identity=identity,operation="branches",exact_url=r["url"],
                           method="POST",bank_id="alpha",request_bytes=len(body),max_response_bytes=4096,
                           deadline_seconds=2)
            for wrong in (dict(exact_url=r["url"]+"?x"),dict(method="GET"),dict(operation="read_source"),
                          dict(grant="x"),dict(identity="x"),dict(bank_id="beta")):
                self.assertFalse(h.handle("worker","reserve",reserve|wrong))
            self.assertEqual(h.requests,0)
            with ThreadPoolExecutor(2) as pool:
                receipts = list(pool.map(lambda _:h.handle("worker","reserve",reserve),range(2)))
            self.assertEqual(sum(bool(x) for x in receipts),1)
            self.assertEqual(h.requests,1)
            self.assertTrue(h.handle("worker","settle",dict(token=next(filter(bool,receipts)),
                            response_bytes=0,outcome="transport_error")))
            self.assertFalse(h.handle("worker","bind_step",bind))

    def test_live_historical_denied_before_process(self):
        with tempfile.TemporaryDirectory() as td, patch("subprocess.check_output") as launch:
            path = Path(td)/"plan.json"
            plan = dict(status="APPROVED",approval_ref="fixture",mode="live",deadline_seconds=10,
                        questions=[dict(id=i,text="fixture") for i in range(1,21)],
                        calls=[dict(key=k,tool=k,questions=list(range(1,21))) for k in runner.TOOLS])
            for version in ("0.2.5","bad","0.2.7.dev1","0.2.7.dev2","0.2.7.dev3","0.2.7.dev4","0.2.7.dev5"):
                plan.update(core_version=version)
                write(path,plan)
                with self.assertRaisesRegex(ValueError,"approved current"):
                    asyncio.run(runner.capture(plan,path,path.parent/"out.json"))
            launch.assert_not_called()
            old = runner.previous_wheel()
            self.assertEqual(runner.reference_core_wheel(dict(core_version="0.2.5",
                core_wheel=dict(path=str(old),sha256=host.digest(old))))[0],old)

    def test_transport_response_profiles(self):
        cases = [("text/html",b"<form></form>","partial"),
                 ("text/html",b"<table><tr><th>code</th></tr><tr><td>12</td></tr></table>","ok"),
                 ("application/xml",b"<items><item><code>12</code></item></items>","ok"),
                 ("application/soap+xml",b"<Fault/>","error"),
                 ("application/json",b'{"items":[]}','not_found'),
                 ("text/plain",b"OK","ok")]
        cases.append(("text/html",b"<html><body>"+cases[1][1]+b"</body></html>","ok"))
        for mime,data,status in cases:
            with exercise(lambda r:httpx.Response(200,headers={"content-type":mime},content=data),
                          change=lambda p:p["reads"][0].update(accept=mime)) as (a,h,sent):
                result = search(a)
                self.assertEqual(result.status,status)
                self.assertEqual(result.sources[0]["sha256"],sha256(data).hexdigest())

    def test_racing_same_contract_and_worker_reuse(self):
        with exercise(lambda r:records()) as (a,h,sent):
            def attempt(_):
                try:
                    return search(a).status
                except SourceError as e:
                    return e.code
            with ThreadPoolExecutor(2) as pool:
                self.assertCountEqual(pool.map(attempt,range(2)),["ok","blocked"])
            self.assertEqual(len(sent),1)
            self.assertEqual((h.requests,len(h.flows)),(1,0))

    def test_reject_modified_dynamic_wire_and_wrong_parent(self):
        original = SourceClient._send_read
        for change in ("body","mime","accept","headers","url","parent","session"):
            with exercise(lambda req:form(),kind="form",csrf="hidden") as (a,h,sent):
                def altered(client,url,op,method,body,mime,accept,headers,*args,**kw):
                    if method == "POST":
                        if change == "body":
                            body = body.replace(TOKEN.encode(),b"x"*len(TOKEN))
                        if change == "mime":
                            mime = "application/json"
                        if change == "accept":
                            accept = "text/html"
                        if change == "headers":
                            headers["Cookie"] = "sid=unapproved"
                        if change == "url":
                            url += "?extra"
                        if change == "parent":
                            kw["scope"][6] = "0"*64
                        if change == "session":
                            kw["scope"][1] = "other"
                    return original(client,url,op,method,body,mime,accept,headers,*args,**kw)
                with patch.object(SourceClient,"_send_read",altered), self.assertRaisesRegex(SourceError,"wire_mismatch"):
                    search(a)
                self.assertEqual([r.method for r in sent],["GET"])
                self.assertFalse(h.flows)

    def test_missing_and_reflected_secret(self):
        for source in ("header","hidden"):
            with exercise(lambda req:httpx.Response(200,headers={"content-type":"text/html",
                    "set-cookie":"sid=x; Secure; Path=/"},content=b"<form/>"),csrf=source) as (a,h,sent):
                with self.assertRaises(ValueError):
                    search(a)
                self.assertEqual(len(sent),1)
        with exercise(lambda req:form() if req.method=="GET" else
                httpx.Response(200,json={"items":[{"name":TOKEN}]}),csrf="hidden") as (a,h,sent):
            with self.assertRaises(ValueError):
                search(a)
            self.assertFalse(h.flows)

    def test_v1_real_accept_and_oversize(self):
        with tempfile.TemporaryDirectory() as td:
            p,_,loaded,_,_ = fixture(Path(td))
            url = p["reads"][0]["url"]
            sent = []
            class Budget:
                def reserve_dispatch(self, **args):
                    self.accounted = 0
                    return 1
                def record_response_bytes(self, reservation, count):
                    self.accounted += count
                    return True
                def settle_dispatch(self, reservation, *, response_bytes, outcome):
                    self.settled = response_bytes
            def handle(req):
                sent.append(req)
                return records()
            b = Budget()
            c = SourceClient(loaded,transport=httpx.MockTransport(handle),budget_authority=b)
            raw = b'{"query":"catalog-status"}'
            r = dict(method="POST",url=url,effect="public_read_only",evidence="synthetic",ref="v1",
                     body=raw.decode(),body_sha256=sha256(raw).hexdigest(),repeat_safe=False,
                     schema=contract("json",query=STRING)["schema"],expires=future(),max_bytes=4096)
            def run(**kw):
                return c.post_read(url,host.read_grant(r,"alpha","s"),bank_id="alpha",
                                   session_id="s",operation=host.SELECTED,**kw)
            self.assertNotEqual(run().request_sha256,run(accept="application/json").request_sha256)
            with self.assertRaisesRegex(SourceError,"response_too_large"):
                run(max_bytes=2)
            self.assertEqual((b.accounted,b.settled),(2,2))
            self.assertEqual([req.content for req in sent],[raw]*3)
            c.close()

    def test_isolation_policy_pin_and_fresh_state_before_launch(self):
        with tempfile.TemporaryDirectory() as td, patch("subprocess.check_output") as launch:
            root = Path(td).resolve()
            policy,plan,loaded,path,profile = fixture(root)
            wheel = runner.approved_wheel()[0]
            plan.update(core_version="0.2.6",core_wheel=dict(path=str(wheel),sha256=host.digest(wheel)),
                project_root=str(root),profile_path=str(profile),python=sys.executable,tool_prefix="alpha",
                questions=[dict(id=i,text="fixture") for i in range(1,21)],
                calls=[dict(key=k,tool=k,questions=list(range(1,21))) for k in runner.TOOLS])
            policy.update(version=1,reads=[],core_sha256=host.digest(wheel),
                          plan_sha256=host.digest(write(path,plan)))
            pinned = write(root/"policy.json",policy)
            def capture(pin):
                asyncio.run(runner.capture(plan,path,root/"raw.json",policy=pinned,policy_sha256=pin))
            from types import SimpleNamespace
            with patch.object(runner,"sys",SimpleNamespace(flags=SimpleNamespace(isolated=0))), self.assertRaisesRegex(ValueError,"python -I"):
                capture(host.digest(pinned))
            with self.assertRaisesRegex(ValueError,"policy pin mismatch"):
                capture("0"*64)
            loaded.resolve_project_path(loaded.profile.runtime.state_dir).mkdir()
            with self.assertRaisesRegex(ValueError,"fresh run directory"):
                capture(host.digest(pinned))
            launch.assert_not_called()

class MailboxTests(unittest.TestCase):
    def test_channel_inherits_authorized_deadline_not_fixed_rpc_cap(self):
        import time
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); p,plan,loaded,pp,profile=fixture(root)
            h=host.Host(p,root/"audit.jsonl",20,loaded=loaded)
            calls=[]
            def slow(owner,method,args):
                calls.append(method); time.sleep(3.2); return {"checked":True}
            try:
                with patch.object(h,"handle",side_effect=slow):
                    provider=host.Provider(h.channel())
                    self.assertEqual(provider.deadline,h.end)
                    start=time.monotonic()
                    self.assertEqual(provider.rpc("controlled-verification"),{"checked":True})
                    self.assertGreaterEqual(time.monotonic()-start,3.2)
                self.assertEqual(calls,["controlled-verification"])
                self.assertEqual(h.requests,0)
                self.assertIsNone(h.failure)
            finally:h.close()
    def test_channel_expiry_and_forged_longer_deadline_fail_closed(self):
        import time
        for forged in (False,True):
            with self.subTest(forged=forged), tempfile.TemporaryDirectory() as td:
                root=Path(td);p,plan,loaded,pp,profile=fixture(root)
                h=host.Host(p,root/"audit.jsonl",1,loaded=loaded)
                calls=[]
                def slow(owner,method,args):
                    calls.append(method);time.sleep(1.2);return {"checked":True}
                try:
                    with patch.object(h,"handle",side_effect=slow):
                        folder=h.channel();provider=host.Provider(folder)
                        if forged:provider.deadline=h.end+10
                        try:
                            if forged:
                                # Send a forged horizon once; Host rejects it
                                # immediately, even though worker advertises more.
                                host.publish(folder/"request.json",dict(seq=1,until=provider.deadline,
                                    method="controlled-verification",args={}),provider.deadline)
                                end=time.monotonic()+1
                                while not h.failure and time.monotonic()<end:time.sleep(.01)
                                self.assertIsNotNone(h.failure)
                            else:
                                with self.assertRaises(TimeoutError):provider.rpc("controlled-verification")
                        finally:h.close()
                    self.assertEqual(calls,[] if forged else ["controlled-verification"])
                    self.assertEqual(h.requests,0)
                    self.assertIsNotNone(h.failure)
                finally:
                    if not h.stopped.is_set():h.close()
    def test_windows_sharing_and_timeout(self):
        from unittest.mock import Mock
        error = PermissionError()
        error.winerror = 32
        op = Mock(side_effect=[error, True])
        self.assertTrue(host.mailbox_io(op, host.time.monotonic()+3))
        self.assertEqual(op.call_count, 2)
        for cause, end in [(error, 0), (PermissionError(), host.time.monotonic()+3)]:
            op = Mock(side_effect=cause)
            with self.assertRaises(PermissionError):
                host.mailbox_io(op, end)
            self.assertEqual(op.call_count, 1)
        op = Mock(side_effect=error)
        with self.assertRaises(PermissionError):
            host.mailbox_io(op, host.time.monotonic()+3)
        self.assertLessEqual(op.call_count, 6)

    def test_denied_mailbox_open_does_not_repeat_dispatch(self):
        read = Path.read_bytes
        denied = set()
        def transient(path):
            if path.name in ("request.json", "response.json") and path.name not in denied:
                denied.add(path.name)
                error = PermissionError(13, "sharing")
                error.winerror = 5
                raise error
            return read(path)
        with exercise(lambda req: records()) as (adapter, authority, sent):
            with patch.object(Path, "read_bytes", transient):
                self.assertEqual(search(adapter).status, "ok")
            self.assertEqual(denied, {"request.json", "response.json"})
            self.assertEqual((len(sent), authority.requests, authority.reserved), (1, 1, 0))
