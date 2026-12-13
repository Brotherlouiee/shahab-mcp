"""HA acceptance. Run from Core with a private test output directory."""
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
import unittest
import venv
from datetime import datetime, timezone, timedelta

import httpx
from scripts import test_host_authority as h
from scripts.current_wheel_manifest import CURRENT_VERSION, approved_wheel
from scripts.new_bank import generate
from scripts.run_20q_acceptance import TOOLS
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.source import SourceClient, SourceError

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT/'scripts/run_20q_acceptance.py'
SEED = b'<html><main><h1>Services</h1><a href="/api/catalog">Public catalog</a></main></html>'
INDEX = b'<main><div class="card"><h2>Offer</h2><a href="/detail">Offer</a></div><a href="/terms.txt">Terms</a></main>'
DETAIL = b'<html><main><h1>Catalog</h1>Public status</main></html>'
TERMS = b'Official terms'
BODY = '{"query":"catalog-status"}'
SHA = lambda b: hashlib.sha256(b).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data), encoding='utf8')
    return path


def future(seconds=300):
    return (datetime.now(timezone.utc)+timedelta(seconds=seconds)).isoformat()


def inputs(root, name="alpha", verb="POST"):
    domain = name+".example.test"
    base = "https://"+domain
    seed = base+"/seed"
    config = dict(schema_version=1,bank_id=name,bank_name=name,tool_prefix=name,official_domains=[domain],
                  base_url=base+"/",source_routes={"digital_systems":[seed],"news":[base+"/news"]},
                  category_routes={},selectors={},runtime=dict(state_dir="state",evidence_dir="evidence",
                  cache_ttl_seconds=0,max_response_bytes=4096,timeout_seconds=4))
    profile = write(root/"bank.json",config)
    rule = dict(operation=h.SELECTED,method=verb,url=base+"/api/catalog",parent=seed,parent_sha256=SHA(SEED),
                ref="synthetic-operation",expires=future(200),max_bytes=4096)
    if verb=="POST":
        rule.update(body=BODY,body_sha256=SHA(BODY.encode()),repeat_safe=False,
                    effect="public_read_only",evidence="synthetic immutable catalog",
                    schema={"type":"object","properties":{"query":{"type":"string","maxLength":40}},
                            "required":["query"],"additionalProperties":False})
    p = dict(version=1,status="APPROVED",approval_ref="fixture-only",bank_id=name,
             mode="live",module="bank_project",mission_id="synthetic",run_id=root.name.replace(" ","-"),
             profile_sha256=h.digest(profile),launcher_sha256=h.digest(h.__file__),
             units="dispatch/decoded_bytes/seconds",domains=[domain],requests=10,total_bytes=65536,
             response_bytes=4096,seconds=60,expires=future(),seeds=[seed,base+"/news"],
             reads=[rule],redirects=[{"from":base+"/news","to":base+"/latest","status":302}],
             cache=[],replay=[])
    return p, profile


# Test-only observer installed into a disposable fixture environment, never a launch flag.
OBSERVER = """
import httpx, json, hashlib
from pathlib import Path
from shahab_mcp_core import source
def respond(req):
    assert req.url.host.endswith('.example.test')
    with Path('observed.jsonl').open('a') as out:
        print(json.dumps([req.method,str(req.url),hashlib.sha256(req.content).hexdigest()]),file=out)
    if req.url.path=='/index':return httpx.Response(200,headers={'content-type':'text/html'},content=INDEX)
    if req.url.path=='/terms.txt':return httpx.Response(200,headers={'content-type':'text/plain'},content=TERMS)
    if req.method=='POST':return httpx.Response(200,json={'items':[{'status':'public'}]})
    if req.url.path=='/news':
        return httpx.Response(302,headers={'Location':'/latest'})
    content = SEED if req.url.path=='/seed' else b'<html><main><h1>Catalog</h1>Public status</main></html>'
    return httpx.Response(200,headers={'content-type':'text/html'},content=content)
source._PublicHTTPSHTTPTransport=lambda: httpx.MockTransport(respond)
"""


def make_env(root,name,domain):
    dest = root/"generated"
    generate(name,name,domain,dest)
    env = root/"isolated env"
    venv.EnvBuilder().create(env)
    python = env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    site = Path(subprocess.check_output([python,"-I","-c","import sysconfig;print(sysconfig.get_path('purelib'))"],text=True).strip())
    # Reuse installed dependencies offline; install the two actual Wheels separately.
    shutil.copytree(sysconfig.get_path("purelib"),site,dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("bank_project","bank_*_mcp-*.dist-info","shahab_mcp_core*",
                                                   "sitecustomize*","*.pth","__pycache__"))
    if os.name == "nt":
        # MCP imports win32api/console modules via the locked pywin32 layout.
        # Preserve only its owned .pth, not arbitrary developer startup hooks.
        from importlib.metadata import distribution
        win = distribution("pywin32")
        assert win.version == "312"
        pth, = [f for f in win.files if str(f) == "pywin32.pth"]
        shutil.copyfile(pth.locate(),site/"pywin32.pth")
        subprocess.run([python,"-I","-c","import win32api,win32con,win32job"],check=True)
    pip = [sys.executable,"-m","pip"]
    with (root/"build.log").open("w") as log:
        subprocess.run(pip+["wheel","--no-deps","--no-index","--no-build-isolation","-w",root,dest],
                       stdout=log,check=True)
        wheel, = root.glob("*.whl")
        subprocess.run(pip+["--python",python,"install","--no-index","--no-deps",approved_wheel()[0],wheel],
                       stdout=log,check=True)
    (site/"sitecustomize.py").write_text("SEED, INDEX, TERMS="+repr((SEED,INDEX,TERMS))+"\n"+OBSERVER,encoding="utf8")
    return python,wheel


def build_run(root,name,verb,python,wheel):
    p, profile = inputs(root,name,verb)
    base="https://"+name+".example.test"
    index=base+"/index"
    cfg=json.loads(profile.read_bytes())
    cfg["source_routes"].update(services=[index],documents=[index])
    cfg["selectors"]=dict(service_card=".card",service_title="h2",service_link="a")
    p["profile_sha256"]=h.digest(write(profile,cfg))
    p["seeds"].append(index)
    p["catalog_reads"]=[dict(operation=h.SEED,method="GET",url=base+path,parent=index,
                             parent_sha256=SHA(INDEX),ref="fixture-catalog",expires=future(200),max_bytes=4096)
                        for path in ("/detail","/terms.txt")]
    tools=["digital_systems","read_page","services","service_details","documents","read_document","sitemap"]
    tools+=sorted(TOOLS-set(tools))+["categories"]*4+["read_page"]
    args = dict(read_page={"reference_id":{"$ref":"c1.data.external_references[0].reference_id"}},
                list_pages=dict(category_id="missing"),service_details=dict(service_id={"$ref":"c3.data.items[0].service_id"}),
                read_document=dict(document_id={"$ref":"c5.data.items[0].document_id"}),search=dict(query="catalog"))
    core = approved_wheel()[0]
    plan = {key:p[key] for key in ["status","approval_ref","module","mission_id","run_id","mode"]}
    plan.update(core_version=CURRENT_VERSION,core_wheel=dict(path=str(core),sha256=h.digest(core)),
                bank_sha256=h.digest(wheel),bank_wheel=str(wheel),bank_distribution="bank-"+name+"-mcp",
                bank_version="0.1.0",project_root=str(root),profile_path=str(profile),python=str(python),
                tool_prefix=name,deadline_seconds=60,
                questions=[dict(id=i,text="Synthetic "+str(i)) for i in range(1,21)],
                calls=[dict(key="c"+str(i),questions=[i],tool=t,arguments=args.get(t,{}))
                       for i,t in enumerate(tools,1)])
    plan["calls"][-1]["arguments"]={"page_id":{"$ref":"c7.data.items[-1].page_id"}}
    path=write(root/"plan.json",plan)
    p.update(plan_sha256=h.digest(path),core_sha256=h.digest(core),bank_sha256=h.digest(wheel))
    policy=write(root/"policy.json",p)
    return [python,"-I","-B",RUNNER,"--plan",path,"--output",root/"raw.json","--policy",policy,
            "--policy-sha256",h.digest(policy)]


def command(cmd, name):
    if os.name!="nt":
        return cmd
    # Exercise quoting and native exit propagation under both Windows shells.
    shell="powershell.exe" if name=="alpha" else "pwsh.exe"
    words=" ".join("'"+str(arg).replace("'","''")+"'" for arg in cmd)
    return [shell,"-NoProfile","-NonInteractive","-Command","& "+words+"; exit $LASTEXITCODE"]


class Installed(unittest.TestCase):
    def exercise(self,name,verb):
        with tempfile.TemporaryDirectory(prefix="HA bank ") as tmp:
            root=Path(tmp).resolve()
            python,wheel=make_env(root,name,name+".example.test")
            run=root/"accepted run"
            run.mkdir()
            cmd=build_run(run,name,verb,python,wheel)
            result=subprocess.run(command(cmd,name),cwd=run,text=True,capture_output=True,timeout=120)
            raw=json.loads((run/"raw.json").read_bytes())
            self.assertEqual(result.returncode,0,(result.stdout,result.stderr[-700:],raw.get("run_error")))
            self.assertEqual(raw["run_status"],"CAPTURE_COMPLETE")
            self.assertEqual((len(raw["questions"]),len(raw["registered_tools"]),len(raw["calls"])),(20,15,20))
            self.assertEqual(raw["calls"][1]["result"]["status"],"ok",raw["calls"][1]["result"].get("error"))
            self.assertEqual(raw["calls"][1]["result"]["data"]["authorization"]["method"],verb)
            observed=[json.loads(l) for l in (run/"observed.jsonl").read_text().splitlines()]
            self.assertEqual([x[0] for x in observed],["GET",verb]+["GET"]*7)
            for pos,source,key,target,text,body in (
                (3,2,"service_id","/detail","Public status",DETAIL),
                (5,4,"document_id","/terms.txt","Official terms",TERMS),
                (19,6,"page_id","/detail","Public status",DETAIL)):
                row=raw["calls"][pos]
                registered=raw["calls"][source]["result"]["data"]["items"][-1 if key=="page_id" else 0]
                self.assertEqual(row["arguments"][key],registered[key])
                value=row["result"]
                self.assertEqual(value["status"],"ok")
                self.assertIn(text,value["data"]["text"])
                self.assertEqual(value["sources"][0]["url"],"https://"+name+".example.test"+target)
                self.assertEqual(value["sources"][0]["sha256"],SHA(body))
            self.assertEqual([x[1].split(".test")[-1] for x in observed],
                             ["/seed","/api/catalog","/index","/detail","/index","/terms.txt","/news","/latest","/detail"])
            self.assertEqual(observed[1][2],SHA(BODY.encode() if verb=="POST" else b""))
            audit=[json.loads(l) for l in (run/"host.jsonl").read_text().splitlines()]
            self.assertEqual(sum(r["event"]=="reserved" for r in audit),len(observed))
            self.assertEqual(audit[-1]["unsettled"],0)
            self.assertEqual(audit[-1]["remaining"],1)
            for call in raw["calls"]:
                for s in call["result"]["sources"]:
                    body=run/"evidence/raw"/(s["sha256"]+".body")
                    self.assertEqual(h.digest(body),s["sha256"])
                    self.assertTrue(body.with_suffix(".json").exists())
            print(name,verb,"synthetic",len(observed),"raw",h.digest(run/"raw.json"),
                  "audit",h.digest(run/"host.jsonl"),"observer",h.digest(run/"observed.jsonl"),flush=True)
            if os.getenv("HA_TEST_OUTPUT"):
                shutil.copytree(run,Path(os.environ["HA_TEST_OUTPUT"])/name)
            if name=="alpha":
                self.reject_catalog(root,python,wheel)
                self.reject_mutations(root,python,wheel)

    def reject_catalog(self,root,python,wheel):
        # Same approved synthetic seeds, one missing grant and one untrue parent hash.
        run=root/"denied catalog"
        run.mkdir()
        cmd=build_run(run,"alpha","POST",python,wheel)
        path=run/"policy.json"
        policy=json.loads(path.read_bytes())
        policy["catalog_reads"]=[dict(policy["catalog_reads"][1],parent_sha256="a"*64)]
        cmd[-1]=h.digest(write(path,policy))
        result=subprocess.run(command(cmd,"alpha"),cwd=run,capture_output=True,timeout=120)
        self.assertEqual(result.returncode,2)
        raw=json.loads((run/"raw.json").read_bytes())
        self.assertEqual(raw["run_status"],"PARTIAL")
        self.assertEqual(raw["call_counts"]["failed"],2)
        for pos,key in ((3,"service_id"),(5,"document_id")):
            row=raw["calls"][pos]
            self.assertTrue(row["called"] and row["arguments"][key])
            self.assertTrue(row["is_error"] or row["result"]["status"]!="ok")
        audit=[json.loads(line) for line in (run/"host.jsonl").read_text().splitlines()]
        self.assertEqual(sum(r["event"]=="denied" and r["action"]=="reserve" for r in audit),2)
        observed=[json.loads(line)[1] for line in (run/"observed.jsonl").read_text().splitlines()]
        self.assertEqual([url.split(".test")[-1] for url in observed],
                         ["/seed","/api/catalog","/index","/index","/news","/latest","/seed"])
        # With no registered detail page the final sitemap entry is the original seed.
        self.assertEqual(raw["calls"][-1]["result"]["sources"][0]["url"],policy["seeds"][0])
        self.assertEqual(audit[-1]["remaining"],3)
        if os.getenv("HA_TEST_OUTPUT"):
            shutil.copytree(run,Path(os.environ["HA_TEST_OUTPUT"])/"negative")

    def test_alpha(self):
        self.exercise("alpha","POST")

    def test_beta(self):
        self.exercise("beta","GET")

    def reject_mutations(self,root,python,wheel):
        for case in ("missing","draft","profile","plan","pin","wrapper","version","wheel"):
            run=root/case
            run.mkdir()
            cmd=build_run(run,"alpha","POST",python,wheel)
            if case=="missing":
                cmd=cmd[:-4]
            elif case=="draft":
                path=run/"policy.json"
                cmd[-1]=h.digest(write(path,dict(json.loads(path.read_bytes()),status="DRAFT")))
            elif case in ("plan","profile"):
                path=run/("plan.json" if case=="plan" else "bank.json")
                path.write_bytes(path.read_bytes()+b" ")
            elif case=="pin":
                cmd[-1]="0"*64
            else:
                path=run/"plan.json"
                changes={"wrapper":{"module":"mcp"},"version":{"bank_version":"99"},"wheel":{"bank_sha256":"0"*64}}
                write(path,dict(json.loads(path.read_bytes()),**changes[case]))
                policy=run/"policy.json"
                data=dict(json.loads(policy.read_bytes()),plan_sha256=h.digest(path))
                if case=="wrapper":data["module"]="mcp"
                if case=="wheel":data["bank_sha256"]="0"*64
                cmd[-1]=h.digest(write(policy,data))
            result=subprocess.run(command(cmd,"alpha"),cwd=run,capture_output=True,timeout=60)
            self.assertNotEqual(result.returncode,0,case)
            self.assertFalse((run/"observed.jsonl").exists())
            self.assertEqual(json.loads((run/"raw.json").read_bytes())["run_status"],"PREFLIGHT_FAILED")


def worker(channel, path, count, log, barrier=None):
    provider=h.Provider(channel)
    def observe(request):
        with Path(log).open("a") as out:
            print(request.method,file=out)
        return httpx.Response(200,headers={"content-type":"text/html"},content=b"ok")
    client=SourceClient(load_profile(path),transport=httpx.MockTransport(observe),budget_authority=provider)
    if barrier:
        barrier.wait(15)
    for _ in range(count):
        try:
            client.fetch("https://alpha.example.test/seed",force_refresh=True)
        except SourceError as e:
            assert e.code=="request_budget_exhausted"
            with Path(log).open("a") as out:
                print("DENIED",file=out)
    client.close()


class Contract(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.p,self.f=inputs(self.root)
        self.url=self.p["seeds"][0]
        self.a=dict(bank_id="alpha",operation=h.SEED,method="GET",exact_url=self.url,
                    request_bytes=0,max_response_bytes=4096,deadline_seconds=4)
        self.host=h.Host(self.p,self.root/"audit",60)
        self.addCleanup(self.host.close)
        self.provider=h.Provider(self.host.channel())

    def test_restart_and_race(self):
        ctx=multiprocessing.get_context("spawn")
        log=self.root/"events"
        def start(count,barrier=None):
            p=ctx.Process(target=worker,args=(self.host.channel(),self.f,count,log,barrier))
            p.start()
            return p
        def finish(p):
            p.join(30)
            if p.is_alive():
                p.terminate()
                p.join()
            self.assertEqual(p.exitcode,0)
        for count in (3,4,4):
            finish(start(count))
        events=log.read_text().splitlines()
        self.assertEqual((events.count("GET"),events.count("DENIED"),self.host.used),(10,1,20))
        other=h.Host(dict(self.p,run_id="separate",requests=1),self.root/"separate",60)
        self.addCleanup(other.close)
        barrier=ctx.Barrier(2)
        jobs=[ctx.Process(target=worker,args=(other.channel(),self.f,1,self.root/"race",barrier)) for _ in range(2)]
        for p in jobs:p.start()
        for p in jobs:finish(p)
        self.assertCountEqual((self.root/"race").read_text().splitlines(),["GET","DENIED"])
        self.assertEqual(self.host.requests,10)

    def test_oracle(self):
        for case,expected in [("simple",1),("retry",2),("redirect",2),("denied",1),("outside",0),("failure",1)]:
            observed=[]
            def respond(request):
                observed.append(str(request.url))
                if case=="failure":raise httpx.ConnectError("synthetic")
                if len(observed)==1:
                    if case=="retry":return httpx.Response(503,content=b"retry")
                    if case in ("redirect","denied"):
                        return httpx.Response(302,headers={"location":"/latest" if case=="redirect" else "/forbidden"})
                return httpx.Response(200,content=b"ok",headers={"content-type":"text/html"})
            client=SourceClient(load_profile(self.f),transport=httpx.MockTransport(respond),budget_authority=self.provider)
            def redirect(current,target,status,method):
                return self.provider.authorize_redirect(bank_id="alpha",session_id="s",operation=h.SEED,
                    current_url=current,target_url=target,status_code=status,method=method)
            url=self.p["seeds"][1]+("/other" if case=="outside" else "")
            try:
                client.fetch(url,redirect_authorizer=redirect)
                self.assertNotIn(case,("failure","outside","denied"))
            except SourceError:
                self.assertIn(case,("failure","outside","denied"))
            finally:
                client.close()
            self.assertEqual(len(observed),expected,case)
        self.assertEqual(self.host.requests,7)

    def test_reservations(self):
        self.p["total_bytes"]=4096
        b=self.provider
        token=b.reserve_dispatch(**self.a)
        self.assertTrue(token)
        self.assertFalse(b.reserve_dispatch(**self.a))
        self.assertFalse(h.Provider(self.host.channel()).record_response_bytes(token,1))
        self.assertFalse(b.record_response_bytes(token,-1))
        self.assertFalse(b.record_response_bytes(token,4097))
        self.assertTrue(b.record_response_bytes(token,19))
        b.settle_dispatch(token,response_bytes=19,outcome="response")
        self.assertFalse(b.reserve_dispatch(**self.a))
        self.assertFalse(b.reserve_dispatch(**dict(self.a,max_response_bytes=4097)))
        self.assertFalse(b.reserve_dispatch(**dict(self.a,deadline_seconds=90)))
        self.assertFalse(b.reserve_dispatch(**dict(self.a,bank_id="beta")))
        self.assertFalse(b.reserve_dispatch(**dict(self.a,operation="other")))
        with self.assertRaises(ValueError):
            b.settle_dispatch(token,response_bytes=19,outcome="response")
        self.assertEqual((self.host.used,self.host.reserved),(19,0))

    def test_lost_host(self):
        self.host.stopped.set()
        with self.assertRaises(TimeoutError):self.provider.reserve_dispatch(**self.a)
        with self.assertRaises(ValueError):self.provider.reserve_dispatch(**self.a)
        self.assertEqual(self.host.requests,0)

    def test_corrupt(self):
        h.publish(self.provider.path/"request.json",{"seq":-1})
        self.assertTrue(self.host.stopped.wait(2))
        self.assertTrue(self.host.failure)
        self.assertEqual(self.host.requests,0)

    def test_grants(self):
        b=self.provider
        r=self.p["reads"][0]
        a=dict(bank_id="alpha",session_id="s",operation=h.SELECTED,exact_url=r["url"],
               reference=dict(bank_id="alpha",session_id="s",parent_source_url=self.url,
                              parent_source_sha256=SHA(SEED),url=r["url"]))
        for change in (dict(bank_id="beta"),dict(exact_url=self.url),dict(operation="write"),
                       dict(reference=dict(a["reference"],session_id="other"))):
            self.assertIsNone(b.authorize_read(**dict(a,**change)))
        self.assertFalse(b.reserve_dispatch(**dict(self.a,operation=h.SELECTED,exact_url=r["url"])))
        self.assertEqual(b.authorize_read(**a).request_body,BODY.encode())
        self.assertIsNone(b.authorize_read(**a))
        for change in (dict(body="{}"),dict(body_sha256="a"*64),dict(schema={"type":"string"}),
                       dict(effect="write"),dict(effect="unknown"),dict(method="PUT"),dict(expires=future(-1))):
            with self.assertRaises(ValueError):
                h.read_grant(dict(r,**change),"alpha","s")
        self.assertEqual(self.host.requests,0)

    def test_local(self):
        from shahab_mcp_core.adapter import GenericBankAdapter
        for mode in ("cache","replay"):
            observed=[]
            def observe(request):
                observed.append(request.method)
                return httpx.Response(200,content=SEED,headers={"content-type":"text/html"})
            data=json.loads(self.f.read_bytes())
            data["runtime"]["cache_ttl_seconds"]=120
            if mode=="replay":
                self.p.update(mode="offline",cache=[])
                data["runtime"]["replay_directory"]="evidence/raw"
            profile=load_profile(write(self.f,data))
            client=SourceClient(profile,transport=httpx.MockTransport(observe))
            adapter=GenericBankAdapter(profile,client=client,authorization_provider=h.Provider(self.host.channel()))
            if mode=="cache":
                result=adapter._fetch(self.url)
                self.assertEqual(observed,["GET"])
                observed.clear()
            with self.assertRaises(SourceError):adapter._fetch(self.url)
            self.p[mode]=[dict(url=self.url,sha256=SHA(SEED),request_sha256=result.request_sha256)]
            local=adapter._fetch(self.url)
            self.assertEqual(local.freshness,"cached" if mode=="cache" else "offline")
            self.assertFalse(observed)
            client.close()

    def test_bad_policy(self):
        plan={k:self.p[k] for k in ("run_id","mission_id","approval_ref","module","mode","status")}
        plan.update(bank_sha256="a"*64,deadline_seconds=45,core_wheel={"sha256":"b"*64})
        path=write(self.root/"plan",plan)
        p=dict(self.p,bank_sha256="a"*64,plan_sha256=h.digest(path),core_sha256="b"*64)
        profile=load_profile(self.f).profile
        h.validate(p,plan,profile,path,self.f)
        for change in (dict(run_id="other"),dict(bank_id="other"),dict(approval_ref="wrong"),
                       dict(expires=future(-1)),dict(requests=True),dict(total_bytes=0),
                       dict(seconds=float("nan")),dict(seconds=float("inf")),dict(response_bytes=-1),
                       dict(seeds=["https://other.example.test/"]),dict(replay=[{}]),dict(allow_all=True)):
            with self.assertRaises(ValueError):
                h.validate(dict(p,**change),plan,profile,path,self.f)
        self.assertEqual(self.host.requests,0)

    def test_catalog_scope(self):
        plan={k:self.p[k] for k in ("run_id","mission_id","approval_ref","module","mode","status")}
        plan.update(bank_sha256="a"*64,deadline_seconds=45,core_wheel={"sha256":"b"*64})
        path=write(self.root/"plan",plan)
        p=dict(self.p,bank_sha256="a"*64,plan_sha256=h.digest(path),core_sha256="b"*64)
        loaded=load_profile(self.f)
        rule=dict(operation=h.SEED,method="GET",url=self.url+"/detail",parent=self.url,
                  parent_sha256=SHA(SEED),ref="fixture",expires=future(100),max_bytes=4096)
        for change in (dict(url="https://other.example.test/detail"),dict(parent=self.url+"/other"),
                       dict(operation=h.SELECTED),dict(method="POST"),dict(expires=future(-1)),
                       dict(max_bytes=4095),dict(parent_sha256=""),dict(ref="")):
            with self.assertRaises(ValueError):
                h.validate(dict(p,catalog_reads=[dict(rule,**change)]),plan,loaded.profile,path,self.f)
        self.host.loaded=loaded
        self.p["catalog_reads"]=[rule]
        observed=[]
        def observe(request):
            observed.append(str(request.url))
            return httpx.Response(200,content=SEED)
        client=SourceClient(loaded,transport=httpx.MockTransport(observe),budget_authority=self.provider)
        try:
            for url in (rule["url"],rule["url"]+"?other=1"):
                with self.assertRaises(SourceError):client.fetch(url)
            for change in (dict(operation=h.SELECTED),dict(method="POST"),dict(bank_id="other")):
                self.assertIsNone(self.provider.reserve_dispatch(**dict(self.a,exact_url=rule["url"],**change)))
            self.assertFalse(observed)
            self.assertEqual(self.host.requests,0)
        finally:
            client.close()

    def test_cancel_and_crash(self):
        token=self.provider.reserve_dispatch(**self.a)
        self.assertTrue(token)
        self.host.stopped.set()
        for thread,_ in self.host.workers:
            thread.join(2)
            self.assertFalse(thread.is_alive())
        self.assertEqual(self.host.reserved,4096)
        self.assertEqual(self.host.requests,1)

    def test_bad_settlement(self):
        token=self.provider.reserve_dispatch(**self.a)
        self.assertTrue(self.provider.record_response_bytes(token,7))
        other=h.Provider(self.host.channel())
        with self.assertRaises(ValueError):
            other.settle_dispatch(token,response_bytes=7,outcome="response")
        self.assertEqual(self.host.reserved,4089)
        self.assertEqual(self.host.used,7)
