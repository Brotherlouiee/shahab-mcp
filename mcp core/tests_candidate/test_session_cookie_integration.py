"""Installed MCP over STDIO to an independent loopback TLS form server."""
import asyncio
import hashlib
import http.server
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import unittest
from urllib.parse import parse_qsl, quote_plus, urlsplit

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from test_session_cookie_policy import ORACLE, HOST, START, BASE, slot, local_peer
from test_r01_launcher import artifact
import owner_branches as owner
from owner_branch_peer import TABLE

runner = owner.runner
fixture = json.loads((ORACLE/"fixture.json").read_bytes())
worker = Path(__file__).with_name("session_tls_worker.py").resolve()


def docs_for(profile, variant):
    docs = owner.build(owner.PAGE,owner.PAGE,("جستجو","جستجو"),"","fixture-only",secrets.token_hex(8))
    docs = json.loads(json.dumps(docs).replace("www.tourismbank.ir",HOST))
    owner.configure_session(docs, {"I01":"selective","I02":"full"}[profile])
    rule = docs[2]["reads"][0]
    policy = fixture["profiles"][profile]
    for name, spec in fixture["cookie_slots"].items():
        args = dict(spec)
        args["domain"] = None if args.pop("host_only") else HOST
        if rule["cookies"][name] != slot(name,mode="ignore" if name in policy["ignore"] else "required",**args):
            raise AssertionError("owner slot mismatch")
    form, nonce, post = rule["steps"]
    if (form["set"],nonce["send"],post["send"]) != (list(rule["cookies"]),policy["nonce_cookie_names"],policy["post_cookie_names"]):
        raise AssertionError("owner scope mismatch")
    if variant in ("rotate","required_removed"):
        nonce["set"] = ["cookiesession1"]
    for binding in post["bindings"]:
        binding["ttl"] = 30
    return docs


def formatted(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode()


class Session:
    def __init__(self, profile, variant):
        self.trace = json.loads((ORACLE/(profile+"-trace.json")).read_bytes())
        self.variant = variant
        self.events = []
        self.failure = None
        self.cookie = {}
        self.headers = []
        self.fields = {i:secrets.token_hex(n//2) for i,n in [(51,10),(52,26),(53,128),(54,296)]}
        for i,header in enumerate(fixture["cookie_headers"],1):
            value = secrets.token_hex(24)
            self.cookie[header.split("=")[0]] = value
            self.headers.append(header.replace(f"<S{i}>",value))
        self.private = list(self.cookie.values())+list(self.fields.values())
        self.actual = {}

    def handle(self, request):
        index = len(self.events)
        path = urlsplit(request.path).path
        lines = request.headers.get_all("Cookie",[])
        observed = [pair for line in lines for pair in line.split("; ")]
        self.events.append(dict(method=request.command,path=path,cookie_names=[]))
        target = self.trace["requests"][index]
        if (request.command,path,request.headers["Host"]) != (target["method"],target["path"],HOST):
            raise ValueError("route")
        wanted = sorted(k+"="+self.cookie[k] for k in target["cookie_names"])
        if sorted(observed) != wanted or len(lines) != int(bool(wanted)):
            raise ValueError("cookie")
        self.events[-1]["cookie_names"] = sorted(p.split("=",1)[0] for p in observed)
        if index == 0:
            inputs = "".join(f'<input type="hidden" name="{name}" value="{self.fields.get(int(i),"")}">'
                             for i,name in fixture["flow"]["dynamic_fields"].items() if i!="53")
            if self.variant=="missing":
                inputs = inputs.replace('name="formGenerateTime"', 'name="other"')
            if self.variant=="ambiguous":
                inputs += '<input type="hidden" name="activeFormName" value="conflict">'
            if self.variant=="unexpected":
                self.headers.append("extra="+secrets.token_hex(18)+"; Secure; Path=/")
            name = "other" if self.variant=="missing_form" else "content_search_form_210660"
            return f'<form name="{name}">'+inputs+'</form>', self.headers
        if request.headers["Referer"] != START:
            raise ValueError("referer")
        if index == 1:
            if request.headers["X-Requested-With"] != "XMLHttpRequest":
                raise ValueError("xhr")
            changes = []
            if self.variant in ("rotate","required_removed"):
                value = secrets.token_hex(24)
                self.private.append(value)
                self.cookie["cookiesession1"] = value
                age = 0 if self.variant=="required_removed" else 120
                changes.append(f"cookiesession1={value}; Path=/; HttpOnly; Max-Age={age}")
            malformed = {"length_127":"T"*127,"length_129":"T"*129,"space":"T"*127+" ",
                         "illegal_char":"T"*127+"!","non_ascii":"T"*127+"آ"}
            return malformed.get(self.variant,self.fields[53]), changes
        if request.headers["Origin"] != BASE or request.headers.get_content_type()!="application/x-www-form-urlencoded":
            raise ValueError("origin or mime")
        raw = request.rfile.read(int(request.headers["Content-Length"]))
        expected = (ORACLE/"ordered_body.form").read_bytes()
        for i,value in self.fields.items():
            expected = expected.replace(f"%40f{i}".encode(),quote_plus(value).encode())
        if raw != expected:
            raise ValueError("body bytes")
        parts = raw.split(b"&")
        pairs = parse_qsl(raw.decode("ascii"),keep_blank_values=True,strict_parsing=True)
        if len(pairs)!=57 or len(set(k for k,v in pairs))!=56:
            raise ValueError("form shape")
        for i,value in self.fields.items():
            if pairs[i][1] != value:
                raise ValueError("session binding")
            parts[i] = parts[i].split(b"=")[0]+f"=%40f{i}".encode()
            pairs[i] = (pairs[i][0],f"@f{i}")
        self.actual["ordered_body.form"] = b"&".join(parts)
        self.actual["ordered_pairs.json"] = formatted(pairs)
        table = {"wrong_selector":TABLE.replace("no-more-tables","other"),
                 "wrong_schema":TABLE.replace("توضیحات","other"),
                 "duplicate_key":TABLE.replace("<td>2</td>","<td>1</td>")}.get(self.variant,TABLE)
        return table, []

    def handler(self):
        session = self
        class Peer(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass

            def do_GET(self):
                try:
                    body, headers = session.handle(self)
                except Exception as exc:
                    session.failure = str(exc) if type(exc) is ValueError else type(exc).__name__
                    self.send_error(400)
                    return
                if len(session.events)==2 and session.variant in ("http_403","http_503"):
                    self.send_error(int(session.variant[-3:]))
                    return
                self.send_response(200)
                self.send_header("Content-Type","text/html; charset=utf-8")
                for header in headers:
                    self.send_header("Set-Cookie",header)
                self.end_headers()
                self.wfile.write(body.encode())

            do_POST = do_GET
        return Peer


async def invoke(folder, policy, identity, server, ca):
    loaded, profile, rule = runner.inputs(folder,policy,identity["wheel"])
    audit = folder/"audit.jsonl"
    host = runner.host.Host(policy,audit,policy["seconds"],loaded=loaded)
    c = runner.candidate
    host.pins = {f:runner.digest(f) for f in (profile,folder/"policy.json",folder/"plan.json",
        folder/"approval.json",runner.HERE,Path(runner.host.__file__),c.WHEEL,c.LOCK,c.MANIFEST,
        worker,ca,runner.HERE.parent/"requirements-post-optional-v2.lock",
        runner.HERE.parent/"requirements-post-formats.lock")}
    try:
        args = ["-I","-B",str(worker),str(runner.HERE.parent),str(host.channel()),str(profile),
                json.dumps({str(k):v for k,v in host.pins.items()}),str(ca),str(server.server_port)]
        params = StdioServerParameters(command=sys.executable,cwd=str(folder),args=args)
        async with asyncio.timeout(policy["seconds"]), Client(params,read_timeout_seconds=policy["seconds"]) as client:
            result = (await client.call_tool(loaded.profile.tool_prefix+"_"+rule["operation"],
                                             runner.selection(rule))).structured_content
    finally:
        host.close()
    if host.failure or host.active or host.flows or host.reserved:
        raise AssertionError("unsettled authorization")
    records = [json.loads(line) for line in audit.read_text().splitlines()]
    return result,host.requests,[r for r in records if r.get("redacted")]


class RuntimeProbe(unittest.TestCase):
    def exercise(self, profile, variant, expected=None):
        identity = artifact()
        runner.verify(**identity)
        session = Session(profile,variant)
        with tempfile.TemporaryDirectory() as td, local_peer(session.handler()) as (server,ca,_):
            folder = Path(td)/"test"
            owner.save(folder,owner.prepare(docs_for(profile,variant),identity))
            policy = runner.approved(folder,runner.digest(folder/"approval.json"),identity)
            result,count,receipts = asyncio.run(invoke(folder,policy,identity,server,ca))
            self.assertIsNone(session.failure)
            leaks = sum(s in json.dumps(result) or any(s.encode() in p.read_bytes()
                        for p in folder.rglob("*") if p.is_file()) for s in session.private)
            self.assertEqual(leaks,0)
            self.assertEqual(len(session.events),count)
            if expected:
                attempts, component, code, field = expected
                self.assertEqual(count,attempts)
                self.assertEqual(session.events,session.trace["requests"][:attempts])
                self.assertEqual(result["status"],"blocked")
                error = result["error"]
                info = json.loads(error["diagnostic_json"])
                self.assertEqual(error["code"],"http_error" if variant.startswith("http_") else "invalid_read_flow")
                self.assertEqual(info["attempts"],attempts)
                self.assertEqual(info["component"],component)
                self.assertEqual(info["control"],code)
                self.assertEqual(info["step"],["initial","nonce","lookup"][attempts-1])
                self.assertEqual(info.get("field"),field)
                self.assertTrue(info["stopped"])
                self.assertEqual(info["http_status"],int(variant[-3:]) if variant.startswith("http_") else 200)
                if variant == "unexpected":
                    self.assertEqual([info[k] for k in ("received","accepted","ignored","rejected")],[5,2,2,1])
                return info
            self.assertEqual(len(receipts),count)
            if variant=="required_removed":
                self.assertEqual(count,2)
                self.assertEqual(result["status"],"blocked")
                self.assertEqual(session.events,session.trace["requests"][:2])
                return
            self.assertEqual(count,3)
            self.assertEqual(result["status"],"ok")
            self.assertEqual(len(result["sources"]),3)
            rows = result["data"]["items"]
            self.assertEqual(len(rows),20)
            self.assertTrue(all(len(row)==6 for row in rows))
            session.actual["rows.canonical.json"] = (json.dumps(rows,ensure_ascii=False,
                sort_keys=True,separators=(",",":"))+"\n").encode()
            trace = dict(requests=session.events,requests_count=count,receipts_count=len(receipts),
                records=len(rows),fields=len(rows[0]),technical=result["status"],
                complete_one_page=result["status"]=="ok",foreign_requests=sum(
                    event["path"] not in (fixture["form_path"],fixture["nonce_path"]) for event in session.events),
                raw_secret_leaks=leaks)
            session.actual[profile+"-trace.json"] = formatted(trace)
            for name,data in session.actual.items():
                self.assertEqual(hashlib.sha256(data).digest(),hashlib.sha256((ORACLE/name).read_bytes()).digest(),name)
                if os.environ.get("SESSION_CAPTURE_DIR"):
                    dest = Path(os.environ["SESSION_CAPTURE_DIR"])/profile/variant
                    dest.mkdir(parents=True,exist_ok=True)
                    (dest/name).write_bytes(data)

            return session

class Integration(RuntimeProbe):
    def test_I01(self):
        with self.subTest(id="success"):
            self.exercise("I01","success")

    def test_I02(self):
        for variant in ["success","rotate","required_removed"]:
            with self.subTest(id=variant):
                self.exercise("I02",variant)
