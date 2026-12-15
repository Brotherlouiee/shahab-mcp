"""Offline v4 bundle tooling. Never grants authority, contacts a site or writes an approved bundle."""
import argparse
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit,parse_qsl

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_post_candidate as runner
from test_host_authority import require,digest
from shahab_mcp_core.read_codec import strict_loads

ROOT=HERE.parent
TEMPLATES=ROOT/"reports/POST-READ-UNIFIED/owner"


def put(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),file=f)


def pins(folder,artifact):
    """Fill file commitments only after independent technical review. Approval stays DRAFT."""
    plan,profile,policy=[folder/k for k in ("plan.json","bank.json","policy.json")]
    p=strict_loads(policy.read_bytes())
    config=strict_loads(profile.read_bytes())
    doc=strict_loads(plan.read_bytes())
    require(all(x["status"]=="DRAFT" for x in (doc,config,p)) and doc["unresolved"]==[])
    require(not (folder/"dispatch.started").exists())
    require(doc["authorization_ref"] and doc["authorization_ref"]==p["approval_ref"]==doc["approval_ref"])
    require(p["expires"] and p["reads"][0]["expires"] and doc["read_only_ref"])
    require("[REDACTED]" not in json.dumps(p) and "<REVIEW" not in json.dumps(p))
    del config["status"]
    doc["bank_sha256"]=p["bank_sha256"]=digest(runner.HERE)
    doc["core_wheel"]={"sha256":artifact["wheel"]}
    doc["optional_lock_sha256"]=digest(HERE/"requirements-post-optional-v2.lock")
    legacy = runner.legacy_lock(p["reads"][0])
    if legacy:
        doc["legacy_lock_sha256"] = digest(legacy)
    p.update(core_sha256=artifact["wheel"],launcher_sha256=digest(runner.host.__file__))
    return config,doc,p


def stage(folder,out,artifact):
    config,doc,p=pins(folder,artifact)
    # Only the owner may supply APPROVED files. Hash the exact reviewed bytes separately.
    out.mkdir(parents=True,exist_ok=False)
    put(out/"bank.json",config)
    put(out/"plan.json",doc)
    p.update(profile_sha256=digest(out/"bank.json"),plan_sha256=None)
    put(out/"policy.json",p)
    put(out/"approval.json",dict(status="DRAFT",purpose="candidate-public-read",artifact=artifact,
        authorization_ref=p["approval_ref"],runner_sha256=digest(runner.HERE),policy_sha256=None))


def capture(path):
    """Output indices and structural counts only. No raw fields, values, names or digests."""
    require(path.stat().st_size<=128*1024*1024)
    entries=json.loads(path.read_text(encoding="utf-8-sig"))["log"]["entries"]
    output=[]
    for i,entry in enumerate(entries):
        req=entry["request"]
        res=entry["response"]
        if req.get("method") not in ("GET","POST"):
            continue
        post=req.get("postData",{})
        names=[x["name"] for x in post.get("params",[])]
        if not names and post.get("mimeType","").split(";")[0]=="application/x-www-form-urlencoded":
            names=[k for k,_ in parse_qsl(post.get("text",""),keep_blank_values=True,max_num_fields=8192)]
        code=res["status"]
        require(type(code) is int)
        output.append(dict(index=i,method=req["method"],status=code,
            query_count=len(parse_qsl(urlsplit(req["url"]).query,keep_blank_values=True,max_num_fields=8192)),
            pairs=len(names),unique=len(set(names)),repeated_positions=[n for n,k in enumerate(names) if k in names[:n]],
            cookies_observed=bool(req.get("cookies")),body_available="text" in res.get("content",{})))
    return output


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("draft","stage","inspect","check"))
    parser.add_argument("source",type=Path)
    parser.add_argument("--out",type=Path)
    ns=parser.parse_args()
    if ns.action=="inspect":
        print(json.dumps(capture(ns.source)))
        return
    c=runner.candidate
    artifact=dict(version=c.VERSION,wheel=digest(c.WHEEL),manifest=digest(c.MANIFEST),lock=digest(c.LOCK))
    runner.verify(**artifact)
    if ns.action=="stage":
        stage(ns.source,ns.out,artifact)
    elif ns.action=="draft":
        docs={name:strict_loads((ns.source/name).read_bytes())
              for name in ("bank.json","plan.json","policy.json","approval.json")}
        require(all(doc["status"]=="DRAFT" for doc in docs.values()))
        ns.out.mkdir(parents=True,exist_ok=False)
        docs["approval.json"].update(artifact=artifact)
        for name,doc in docs.items():
            put(ns.out/name,doc)
    else:
        p=strict_loads((ns.source/"policy.json").read_bytes())
        runner.inputs(ns.source,p,artifact["wheel"])
        require(not (ns.source/"dispatch.started").exists())
    print(json.dumps(dict(status="OFFLINE_ONLY",artifact=artifact)))


if __name__=="__main__":
    try:
        main()
    except Exception:
        print('{"status":"BLOCKED"}')
        sys.exit(1)
