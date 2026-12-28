"""Owner-local, single-run public branch lookup. No HAR replay or credentials."""
import argparse
import base64
from types import SimpleNamespace
import asyncio
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import parse_qsl, unquote_plus, urlsplit
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
from post_owner import TEMPLATES, runner, digest, require, put, strict_loads

ROOT = "https://www.tourismbank.ir"
PAGE = ROOT + "/fa/page/100550.html"
FORM = "content_search_form_210660"
LIVE_CATEGORY = "ALL"


def template(name):
    return strict_loads((TEMPLATES / "tourism" / (name+".json")).read_bytes())


def page(url):
    require(url == PAGE or url.startswith(PAGE+"?utm_source="), "PAGE")
    parts = urlsplit(url)
    require(not parts.fragment and not parts.username and not parts.password, "PAGE")
    if url != PAGE:
        params = parse_qsl(parts.query, keep_blank_values=True, strict_parsing=True)
        require(len(params)==1 and params[0][0]=="utm_source" and "&" not in parts.query
                and re.fullmatch(r"[\w .~-]+", params[0][1]), "PUBLIC_CAMPAIGN")
    return url


def har_pairs(post):
    """Use one representation for the entire ordered form, never per field.

    A missing param value is unknown, not empty. When canonical raw text is
    present it can establish that value, but all observed param names, values
    and order must agree under one coherent representation.
    """
    text = post.get("text")
    params = post.get("params")
    missing = object()
    try:
        if text is not None:
            require(isinstance(text, str) and not re.search(r"%(?![0-9a-fA-F]{2})", text),
                    "HAR_ENCODING")
            text.encode("utf-8")
            try:
                raw = parse_qsl(text, keep_blank_values=True, strict_parsing=True, errors="strict")
            except (ValueError, UnicodeError):
                raise ValueError("HAR_ENCODING") from None
            if params is None:
                return raw
        require(isinstance(params, list), "HAR_ENCODING")
        pairs = []
        for field in params:
            require(isinstance(field, dict) and "name" in field, "HAR_ENCODING")
            pair = (field["name"], field.get("value", missing))
            for part in pair:
                if part is missing:
                    continue
                require(isinstance(part, str), "HAR_ENCODING")
                part.encode("utf-8")
            pairs.append(pair)

        def consistent(observed):
            return len(observed) == len(raw) and all(
                k == rk and (v is missing or v == rv)
                for (k,v),(rk,rv) in zip(observed,raw))

        if text is not None and consistent(pairs):
            return raw
        if text is None:
            require(all(v is not missing for _,v in pairs), "HAR_INCOMPLETE")
        for pair in pairs:
            for part in pair:
                if part is not missing:
                    require(not re.search(r"%(?![0-9a-fA-F]{2})", part), "HAR_ENCODING")
        decoded = [(unquote_plus(k, errors="strict"),
                    v if v is missing else unquote_plus(v, errors="strict")) for k,v in pairs]
        if text is None:
            require(decoded == pairs, "HAR_AMBIGUOUS")
            return pairs
        require(consistent(decoded), "HAR_CONFLICT")
        return raw
    except UnicodeError:
        raise ValueError("HAR_ENCODING") from None


def submits(values):
    require(len(values)==2 and all(isinstance(v,str) and len(v)==5 and v.isprintable()
                                  for v in values), "SUBMIT_VALUES")
    return tuple(values)


def historical_projection(content, rule):
    """Read public table structure locally. Never store a captured response or its values."""
    from shahab_mcp_core.read_result import document, project
    if not content.get("text"):
        return dict(status="BODY_UNAVAILABLE")
    if content.get("mimeType","").split(";")[0].lower()!="text/html":
        return dict(status="UNEXPECTED_MEDIA")
    try:
        body=content["text"].encode("utf-8")
        if content.get("encoding")=="base64":
            body=base64.b64decode(body,validate=True)
        if len(body)>rule["max_bytes"]:
            return dict(status="EXCEEDS_RESPONSE_BUDGET")
        doc=document(SimpleNamespace(content_type="text/html",body=body))
        status,rows=project(doc,rule["result"],"text/html",rule["resources"])
        return dict(status=status,records=len(rows),fields=len(rule["result"]["fields"]))
    except (ValueError,KeyError,TypeError,IndexError):
        return dict(status="TABLE_REJECTED")


def capture(path, checks=None):
    # Only extract public label values for the exact witnessed search.
    entries = json.loads(path.read_text(encoding="utf-8-sig"))["log"]["entries"]
    rule = template("policy")["reads"][0]
    pairs = rule["steps"][-1]["codec"]["pairs"]
    matches = set()
    for index,item in enumerate(entries):
        req = item["request"]
        if req["method"]!="POST" or item["response"]["status"]!=200:
            continue
        url=req["url"]
        if url.split("?")[0]!=PAGE:
            continue
        post=req.get("postData",{})
        if post.get("mimeType","").split(";")[0].lower()!="application/x-www-form-urlencoded":
            continue
        values = har_pairs(post)
        if [k for k,v in values]!=[x["name"] for x in pairs]:
            continue
        if any(v!=(LIVE_CATEGORY if spec["name"]=="sisSearchParams[agn_category2]"
                       else spec.get("value",rule["filters"].get(spec.get("field"))))
               for i,(spec,(_,v)) in enumerate(zip(pairs,values,strict=True))
               if i not in (47,50,51,52,53,54,55,56)):
            continue
        require(values[47][1]==values[50][1]=="","EMPTY_FIELDS")
        matches.add((page(url),submits([values[55][1],values[56][1]])))
        if checks is not None:
            result_profile(rule)
            checks.append(dict(entry=index,projection=historical_projection(
                item["response"].get("content",{}),rule)))
    require(len(matches)==1,"HAR_NO_UNIQUE_MATCH")
    return matches.pop()


def result_profile(rule):
    rule["result"].update(path=["table","div#no-more-tables > table"],selector="css",unique=["number"])


def build(initial, target, labels, nonce_query, evidence, run_id, seconds=600):
    initial, target = page(initial), page(target)
    labels = submits(labels)
    require(re.fullmatch(r"[0-9]*",nonce_query),"CACHE_QUERY")
    require(evidence.strip() and evidence.isprintable(),"READ_ONLY_REFERENCE")
    bank, plan, policy = [template(n) for n in ("bank","plan","policy")]
    rule=policy["reads"][0]
    start,nonce,lookup=rule["steps"]
    start["url"]=initial
    if nonce_query:
        nonce["url"]+="&_="+nonce_query
    nonce["headers"]={"Referer":initial,"X-Requested-With":"XMLHttpRequest"}
    lookup.update(url=target,headers={"Origin":ROOT,"Referer":initial})
    codec=lookup["codec"]
    pairs=codec["pairs"]
    category=[pair for pair in pairs if pair["name"]=="sisSearchParams[agn_category2]"]
    require(len(category)==1,"CATEGORY_FIELD")
    category[0]["value"]=LIVE_CATEGORY
    for i,value in ((47,""),(55,labels[0]),(56,labels[1])):
        pairs[i]=dict(name=pairs[i]["name"],value=value)
    for i in range(50,55):
        field="f"+str(i)
        name=pairs[i]["name"]
        pairs[i]=dict(name=name,field=field)
        source=(dict(kind="plain_html",length=128) if i==53 else
                dict(kind="html",form=FORM,name=name,attr="value"))
        lookup["bindings"].append({"from":"nonce" if i==53 else "initial",
            "source":source,"name":field,"to":"body","ttl":90,"optional":False,"schema":{"type":"string"}})
        codec["schema"]["properties"][field]={"type":"string"}
        codec["schema"]["required"].append(field)
    result_profile(rule)
    expires=(datetime.now(timezone.utc)+timedelta(seconds=seconds)).isoformat()
    rule.update(evidence=evidence,expires=expires)
    policy.update(expires=expires)
    ref="owner-"+run_id
    for doc in (plan,policy):
        doc.update(run_id=run_id,approval_ref=ref,bank_sha256=digest(runner.HERE))
    plan.update(authorization_ref=ref,read_only_ref=evidence,unresolved=[],
                optional_lock_sha256=digest(runner.HERE.parent/"requirements-post-optional-v2.lock"))
    policy.update(launcher_sha256=digest(runner.host.__file__))
    return bank,plan,policy


def configure_session(docs, strategy, modes=None):
    """Apply the exact reviewed slots to the existing generic step policy."""
    require(strategy in ("selective","full","explicit","observed-v1"), "COOKIE_STRATEGY")
    rule = docs[2]["reads"][0]
    host = urlsplit(rule["steps"][0]["url"]).hostname
    initial, nonce, post = rule["steps"]
    slots = {}
    profiles = strict_loads((TEMPLATES/"tourism"/"session-slots.json").read_bytes())
    if strategy=="explicit":
        require(type(modes) is dict and set(modes)==set(profiles) and
                all(v in ("required","optional","ignore") for v in modes.values()),"COOKIE_MODES")
    else:
        require(modes is None,"COOKIE_MODES")
    for name,attrs in profiles.items():
        path = attrs["path"]
        domain = None if attrs["host_only"] else host
        secure, http_only, persistent = attrs["secure"], attrs["http_only"], attrs["persistent"]
        mode = modes[name] if strategy=="explicit" else ("required" if secure or strategy == "full" else "ignore")
        spec = dict(name=name, origin=host, domain=domain, path=path, http_only=http_only,
                    policy_v2=dict(mode=mode, secure=secure, persistent=persistent))
        if "same_site" in attrs:
            spec["same_site"] = attrs["same_site"]
        slots[name] = spec
    rule["cookies"] = slots
    initial["set"] = list(slots)
    post["send"] = [k for k,v in slots.items() if v["policy_v2"]["mode"]!="ignore"]
    nonce["send"] = [k for k in post["send"] if slots[k]["path"]=="/"]
    if strategy=="observed-v1":
        apply_observed_session(rule,host)
    return docs


def apply_observed_session(rule,host):
    """Load exact live-observed receipt/send policy; retain historical strategies."""
    observed=template("session-observed-v1")
    require(observed["version"]==1 and bool(observed["evidence"]), "COOKIE_PROFILE")
    slots=rule["cookies"]
    for key,attrs in observed["additional_slots"].items():
        require(key not in slots and attrs["mode"]=="ignore", "COOKIE_PROFILE")
        slots[key]=dict(name=attrs["name"],origin=host,domain=None if attrs["host_only"] else host,
            path=attrs["path"],http_only=attrs["http_only"],same_site=attrs["same_site"],
            policy_v2=dict(mode="ignore",secure=attrs["secure"],persistent=attrs["persistent"]))
    require([s["id"] for s in rule["steps"]]==["initial","nonce","lookup"],"COOKIE_PROFILE")
    for step in rule["steps"]:
        name=step["id"]
        step["set"]=observed["receive"][name]
        step["send"]=observed["send"][name]
        require(all(k in slots for k in step["set"]+step["send"]), "COOKIE_PROFILE")
        require(all(slots[k]["policy_v2"]["mode"]!="ignore" for k in step["send"]), "COOKIE_PROFILE")


def encoded(doc):
    return (json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()


def prepare(docs,artifact):
    # Prospective bytes only. Nothing with APPROVED status goes to disk before owner consent.
    bank,plan,policy=json.loads(json.dumps(docs))
    require(all(d["status"]=="DRAFT" for d in (bank,plan,policy)))
    del bank["status"]
    plan.update(status="APPROVED",core_wheel={"sha256":artifact["wheel"]})
    policy.update(status="APPROVED",core_sha256=artifact["wheel"],
                  profile_sha256=sha256(encoded(bank)).hexdigest(),
                  plan_sha256=sha256(encoded(plan)).hexdigest())
    approval=dict(status="APPROVED",purpose="candidate-public-read",artifact=artifact,
                  authorization_ref=policy["approval_ref"],runner_sha256=digest(runner.HERE),
                  policy_sha256=sha256(encoded(policy)).hexdigest())
    return {n+".json":encoded(d) for n,d in zip(("bank","plan","policy","approval"),
                                               (bank,plan,policy,approval),strict=True)}


def save(folder,files):
    folder.mkdir(parents=True,exist_ok=False)
    for name,data in files.items():
        with (folder/name).open("xb") as stream:
            stream.write(data)


async def execute(folder, artifact, pin, ready):
    policy=runner.approved(folder,pin,artifact)
    with tempfile.TemporaryDirectory() as tmp:
        return await runner.run(folder,Path(tmp),policy,artifact,live=True,ready=ready,approval_pin=pin)


async def rehearsal(artifact):
    sys.path.insert(0,str(runner.ROOT/"tests_candidate"))
    docs=build(PAGE,PAGE,("FST01","SND02"),"1234567890123","offline-unit-test","dryrun")
    docs=json.loads(json.dumps(docs).replace("www.tourismbank.ir","fixture.invalid"))
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)/"offline"
        save(folder,prepare(docs,artifact))
        pin=digest(folder/"approval.json")
        require((await execute(folder,artifact,pin,True))["status"]=="READY_FOR_APPROVED_LIVE")
        policy=runner.approved(folder,pin,artifact)
        outcome=await runner.run(folder,folder,policy,artifact,scenario="owner-branches",expected_rows=20)
        expected=[dict(number=str(n),title="مرکز "+str(n).zfill(2),center_type="نوع "+str(n%3),
                       location="تهران "+str(n),description="شرح "+str(n+10),barcode="QR"+str(n).zfill(4))
                  for n in range(1,21)]
        require(outcome["items"]==expected and outcome["requests"]==3 and outcome["complete"])
        require(not (folder/"dispatch.started").exists())
        return dict(status="OFFLINE_ONLY",pairs=57,records=20,fields=6,receipts=outcome["receipts"])


def review(docs,artifact,root,ask=input):
    # Present the exact prospective scope before accepting explicit, run-bound consent.
    files=prepare(docs,artifact)
    pin=sha256(files["approval.json"]).hexdigest()
    draft=root/"draft"
    draft.mkdir(parents=True,exist_ok=False)
    for name,doc in zip(("bank","plan","policy"),docs,strict=True):
        put(draft/(name+".json"),doc)
    put(draft/"approval.json",dict(status="DRAFT",artifact=artifact,proposed_sha256=pin))
    print("Review local draft:",draft)
    print("Read-only public branch search. Province 8, city 1110. One response page only.")
    print("No redirects, login, captured cookies or HAR token replay. 3 requests, 3000000 bytes, 60 s.")
    rule=docs[2]["reads"][0]
    print("Approved slot constraints:",json.dumps(rule["cookies"],sort_keys=True))
    for step in rule["steps"]:
        print(step["method"],step["url"],"receive",step["set"],"send",step["send"])
    print("Public submit labels:",json.dumps([p["value"] for p in rule["steps"][-1]["codec"]["pairs"][-2:]],ensure_ascii=False))
    print("Read-only evidence reference:",rule["evidence"],"Expires:",rule["expires"])
    print("Proposed one-time approval SHA256:",pin)
    if ask("Owner only. To authorize this exact read type APPROVE "+pin[:12]+" : ").strip()!="APPROVE "+pin[:12]:
        raise PermissionError("not approved")
    for name,doc in zip(("bank","plan","policy"),docs,strict=True):
        require((draft/(name+".json")).read_bytes()==encoded(doc))
    folder=root/"reviewed"
    save(folder,files)
    require(digest(folder/"approval.json")==pin)
    return folder,pin



def review_independent(folder, artifact, pin, ask=input):
    """Owner-only preparation. No Host, Worker, Tool Call or live dispatch."""
    import independent_mcp_launcher as launcher

    folder = Path(folder).resolve(strict=True)
    runner.verify(**artifact)
    names = ("bank.json", "plan.json", "policy.json", "approval.json")
    require({p.name for p in folder.iterdir()} == set(names))
    require(all((folder / n).is_file() and not (folder / n).is_symlink()
                for n in names))
    snapshot = {n: digest(folder / n) for n in names}
    policy = runner.approved(folder, pin, artifact)
    runner.inputs(folder, policy, artifact["wheel"])
    launcher.authority.expiry(policy["expires"])
    launcher.authority.expiry(policy["reads"][0]["expires"])
    require(snapshot["approval.json"] == pin)
    source_pin = digest(launcher.HERE)
    extra = encoded(dict(
        status="APPROVED", purpose="independent-mcp-public-read-execute",
        candidate_approval_sha256=pin, launcher_sha256=source_pin,
        artifact=artifact, authorization_ref=policy["approval_ref"],
        bundle_path=str(folder)))
    extra_pin = sha256(extra).hexdigest()
    print("Independent local read preparation only. No requests will be sent.")
    print("Exact reviewed bundle:", folder)
    print("Candidate approval SHA256:", pin)
    print("Launcher SHA256:", source_pin)
    print("Proposed execution approval SHA256:", extra_pin)
    if ask("Owner only. Type APPROVE LAUNCHER " + extra_pin[:12] + " : ").strip() != (
            "APPROVE LAUNCHER " + extra_pin[:12]):
        raise PermissionError("independent approval declined")
    require({p.name for p in folder.iterdir()} == set(names))
    require(all(digest(folder / n) == value for n, value in snapshot.items()))
    require(digest(launcher.HERE) == source_pin)
    launcher.authority.expiry(policy["expires"])
    launcher.authority.expiry(policy["reads"][0]["expires"])
    with (folder / "launcher-approval.json").open("xb") as stream:
        stream.write(extra)
    # Check the exact execution-purpose inputs without consuming the marker.
    launcher.reviewed_bundle(folder, artifact, pin, extra_pin, execution=True)
    require(not (folder / "dispatch.started").exists())
    return dict(status="REVIEWED_LOCAL_INPUTS_ONLY", artifact=artifact,
                bundle=str(folder), approval_sha256=pin,
                launcher_approval_sha256=extra_pin, expires=policy["expires"],
                dispatch_started=False)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--har",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--offline",action="store_true")
    modes.add_argument("--prepare-independent",action="store_true",
                       help="Review fresh local launcher inputs and exit without dispatch")
    ns=parser.parse_args()
    stage="identity"
    try:
        c=runner.candidate
        artifact=dict(version=c.VERSION,wheel=digest(c.WHEEL),manifest=digest(c.MANIFEST),lock=digest(c.LOCK))
        runner.verify(**artifact)
        stage="offline_branch_sdk"
        result=asyncio.run(rehearsal(artifact))
        print(json.dumps(result))
        if ns.offline and not ns.har:
            return
        stage="local_har"
        require(ns.har and ns.har.is_file())
        checks=[]
        target,labels=capture(ns.har,checks)
        print("HISTORICAL HAR ONLY",json.dumps(checks))
        if ns.offline:
            if not any(c["projection"]["status"]=="ok" for c in checks):
                raise SystemExit(4)
            return
        if not sys.stdin.isatty():
            raise PermissionError("interactive owner required")
        print("Matched one distinct public search. Initial GET proposed from the POST page:", target)
        print("The original GET and cookie requirements are not established by the sanitized capture.")
        start=input("Initial public form URL (Enter to confirm the displayed URL): ").strip() or target
        evidence="local-public-branch-HAR-entry-"+str(checks[-1]["entry"])
        stage="offline_preflight"
        matrix=asyncio.run(runner.preflight(artifact))
        require(matrix["status"]=="PREFLIGHT_PASS")
        print("Offline preflight:",len(matrix["matrix"]),"cases")
        stage="draft"
        run_id=uuid4().hex
        root=ns.out.resolve()/run_id
        docs=build(start,target,labels,str(int(datetime.now(timezone.utc).timestamp()*1000)),evidence,run_id)
        print("selective = retain two Secure slots, drop two non-Secure slots")
        print("full = retain all four slots for this HTTPS run only")
        print("explicit = independently choose required, optional or ignore for every observed slot")
        print("observed-v1 = successful live selective policy, including exact nonce and lookup receipts; no new outbound cookies")
        strategy=input("Type observed-v1, selective, full or explicit: ").strip()
        modes=None
        if strategy=="explicit":
            profiles=strict_loads((TEMPLATES/"tourism"/"session-slots.json").read_bytes())
            modes={name:input(name+" (required/optional/ignore): ").strip() for name in profiles}
        configure_session(docs,strategy,modes)
        stage="owner_review"
        folder,pin=review(docs,artifact,root)
        put(root/"historical-check.json",checks)
        if ns.prepare_independent:
            stage="independent_review"
            result=review_independent(folder,artifact,pin)
            put(root/"independent-readiness.json",result)
            print(json.dumps(result,ensure_ascii=False))
            return
        stage="ready"
        require(asyncio.run(execute(folder,artifact,pin,True))["status"]=="READY_FOR_APPROVED_LIVE")
        print("READY_FOR_APPROVED_LIVE. Output folder:",root)
        if input("Owner only. Type SEND ONCE to issue the approved requests: ").strip()!="SEND ONCE":
            raise PermissionError("cancelled")
        stage="live"
        result=asyncio.run(execute(folder,artifact,pin,False))
        stage="save"
        put(root/"branches.json",result)
        print("Saved",result["records"],"records. Technical status:",result["technical"],root/"branches.json")
        if not result["records"] or not result["complete"]:
            raise SystemExit(3)
    except (Exception,KeyboardInterrupt) as error:
        report=dict(status="BLOCKED",stage=stage)
        while isinstance(error,BaseExceptionGroup) and len(error.exceptions)==1:
            error=error.exceptions[0]
        if isinstance(error,runner.OwnerReadFailure):
            report.update(code=error.code,requests=error.requests,diagnostic=error.diagnostic,run_id=run_id,
                          last_attempt={0:"before_dispatch",1:"form",2:"nonce",3:"search"}.get(error.requests,"unknown"))
        elif isinstance(error,ValueError):
            safe_codes={"PAGE","PUBLIC_CAMPAIGN","SUBMIT_VALUES","HAR_CONFLICT","HAR_ENCODING","HAR_AMBIGUOUS","EMPTY_FIELDS",
                "HAR_NO_UNIQUE_MATCH","READ_ONLY_REFERENCE","CATEGORY_FIELD"}
            report["code"]=str(error) if str(error) in safe_codes else "INVALID_READ_CONFIGURATION"
        if "root" in locals() and root.is_dir():
            report["marker"]=(root/"reviewed"/"dispatch.started").exists()
            put(root/"failure.json",report)
        print(json.dumps(report),file=sys.stderr)
        raise SystemExit(1)


if __name__=="__main__":
    main()
