"""Local operator composition for the Tourism 20Q review. Never an MCP tool."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import os
import subprocess
import sys
import tempfile
from uuid import uuid4

CORE = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=CORE)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--client", type=Path, required=True)
    opts = parser.parse_args()
    CORE = opts.core.resolve(strict=True)

sys.path.insert(0, str(CORE/"scripts"))
import mission_batch as batch
import owner_branches as owner
import unified_local_runtime as rt
from mission_catalog import digest, parse, require
from public_get_session import SourceClient, code_pins, reviewed_session

PINS = dict(version="0.2.7.dev15",
    wheel="ed8612f5e757b1143384c16283fc8ddb7bd0ff20c619c502bd9253d649be0f35",
    manifest="392b57f30822ba4826e8cbe49ae05e5c6174a5dae6f1e83ed42b0076ca66f72d",
    lock="b7c8583d125453e9a9245fc2f2f3063363514f7ba66191755b41afb66c96fa27")
PROFILE = "68b9d4980bd991d9071cc353ee89a307886cfc122e92d6e13d06fcd62ba46f14"
QUESTIONS = "dbc6910d07ff29ff82168e755d424080ff9c5002ea030ea4afaaec468e9f7378"
AUDIT = "9980a60ca88cd04ca1e2bb1744bc79b28113e687185cbd2c84b7028a6bd1d292"
TOOLS = "categories services service_details documents read_document digital_systems faq contact news rss search list_pages read_page".split()
COUNT = 20

def public_form(private):
    # Recover only public form parameters. No old grants, bodies or cookie values.
    for prefix in ("manual-pr23*", "pr23-local*", "local-pr23*"):
        for audit in private.glob(prefix+"/**/audit.jsonl"):
            if audit.resolve()!=audit or digest(audit.read_bytes())!=AUDIT:
                continue
            folder = audit.parent
            policy = parse(rt.regular(folder/"policy.json").read_bytes())
            rule, = policy["reads"]
            a, _, b = rule["steps"]
            require(policy["bank_id"]=="tourism" and rule["operation"]=="branches"
                    and rule["filters"]=={"province":"8","city":"1110"}, "branch scope")
            fields = b["codec"]["pairs"][-2:]
            require([f["name"] for f in fields]==["SearchBtn"]*2, "submit fields")
            return owner.page(a["url"]), owner.page(b["url"]), owner.submits([f["value"] for f in fields])
    raise ValueError("Missing PR23 public form evidence; no approval created")

def profile_bytes(raw):
    # This file is outside the repository's -text paths. Accept exactly the
    # Git blob or its byte-for-byte Git CRLF checkout, never arbitrary whitespace.
    lf=raw.replace(b"\r\n",b"\n")
    require(digest(lf)==PROFILE and raw in (lf,lf.replace(b"\n",b"\r\n")),"profile changed")
    return lf

def resources(until):
    raw = (CORE.parent/"tourism-mcp-g05/config/bank_profile.json").read_bytes()
    require(digest((CORE/"acceptance/g04/questions.json").read_bytes())==QUESTIONS,
            "question set changed")
    bank = parse(profile_bytes(raw))
    # Private runtime projection only; preserve all source routes and selectors.
    bank["runtime"].update(cache_ttl_seconds=0,max_redirects=0)
    url = SourceClient.canonical_url
    seeds = sorted({url(u) for routes in (bank["source_routes"],bank["category_routes"])
                    for name,urls in routes.items() if name!="branches" for u in urls})
    capture = (CORE/"acceptance/g04/artifacts/replay-owner-capture.json").read_bytes()
    require(digest(capture)=="2d55730ef787d36c9b49640457d73e57a737741443c24e9ea9a1571021b83d0e",
            "source evidence changed")
    calls = parse(capture)["calls"]
    # Only public destination candidates. Never expose the capture or call plan to Solver.
    catalog = []
    for group,key,indices in (
        ("services_catalog","services",[0,1,2,3,4,6,8,9,11,12,13]),
        ("documents_catalog","documents",[1,2,12,14,15,16,17,18,19,22])):
        for index in indices:
            item = calls[group]["data"][key][index]
            parent = url(item.get("source_index_url",item["source_url"]))
            target = url(item.get("download_url",item["source_url"]))
            require(parent in seeds and target.startswith(owner.ROOT+"/"),"unverified destination")
            catalog.append(dict(operation="read_source",method="GET",url=target,parent=parent,
                parent_evidence="same_session",ref="G04 "+item["title"],expires=until,max_bytes=4000000))
    return bank,seeds,catalog,digest(raw)

def preview(root, form):
    owner.runner.verify(**PINS)
    mission = "tourism-"+uuid4().hex
    start = datetime.now(timezone.utc)
    docs = owner.build(*form,str(int(start.timestamp()*1000)), "pr23-public-form-"+AUDIT,
                       uuid4().hex,seconds=3600)
    owner.configure_session(docs,"observed-v1")
    _,plan,policy = docs
    plan["mission_id"]=policy["mission_id"]=mission
    until = policy["expires"]
    bank,seeds,catalog,checkout_pin = resources(until)
    post = root/"post"
    draft = post/"draft"
    draft.mkdir(parents=True)
    for name,value in zip(("bank","plan","policy"),docs,strict=True):
        batch.exclusive(draft/(name+".json"),batch.encoded(value))
    path = post/"batch-draft.json"
    batch.exclusive(path,batch.encoded(dict(version=1,status="DRAFT",mission_id=mission,
        expires=until,artifact=PINS,budget=dict(actions=1,requests=3,decoded_bytes=3000000,seconds=60),
        actions=[dict(action_id="tehran",draft_dir="draft",bundle="reviewed")])))
    post_review = batch.build_preview(path)
    files,rows = {},[]
    for i in range(COUNT):
        name = "get-"+str(i+1).zfill(2)
        folder = root/name
        ref = mission+"-"+name
        common = dict(run_id=uuid4().hex,mission_id=mission,approval_ref=ref,module="public_get_session",
                      bank_sha256=digest(rt.get.HERE.read_bytes()),mode="live",status="APPROVED")
        data = {"bank.json":batch.encoded(bank),"plan.json":batch.encoded(dict(**common,
                core_wheel={"sha256":PINS["wheel"]},deadline_seconds=60))}
        limits = dict(requests=8,seconds=60,expires=until)
        data["policy.json"]=batch.encoded(dict(**common,**limits,version=1,bank_id=bank["bank_id"],
            profile_sha256=digest(data["bank.json"]),plan_sha256=digest(data["plan.json"]),
            core_sha256=PINS["wheel"],launcher_sha256=digest(Path(rt.launcher.authority.__file__).read_bytes()),
            units="dispatch/decoded_bytes/seconds",domains=bank["official_domains"],total_bytes=12000000,
            response_bytes=4000000,seeds=seeds,reads=[],redirects=[],cache=[],replay=[],catalog_reads=catalog))
        data["get-session.json"]=batch.encoded(dict(version=1,status="APPROVED",purpose="local-public-get-session",
            bundle_path=str(folder),artifact=PINS,code=code_pins(),inputs={k:digest(v) for k,v in data.items()},
            authorization_ref=ref,tools=TOOLS,max_calls=8,expires=until))
        files[folder]=data
        rows.append(dict(id=name,bundle=name,approval=digest(data["get-session.json"]),bank_id=bank["bank_id"],
                         prefix=bank["tool_prefix"],tools=TOOLS,decoded_bytes=12000000,max_calls=8,**limits))
    manifest = batch.encoded(dict(version=1,purpose="local-mixed-public-read",expires=until,artifact=PINS,
        code=rt.code_pins(),budget=dict(sessions=COUNT+1,requests=8*COUNT+3,
        decoded_bytes=12000000*COUNT+3000000,seconds=60*(COUNT+1)),get_sessions=rows,
        post_mission=dict(folder="post",sha256=post_review["mission_pin"])))
    pins = (post_review["candidate_pin"],post_review["launcher_pin"],digest(manifest))
    review = dict(status="DRAFT_REVIEW_ONLY",question_sha256=QUESTIONS,source_profile_sha256=PROFILE,
                  checkout_profile_sha256=checkout_pin,mixed=parse(manifest),post=post_review["review"],candidate_pin=pins[0],
                  launcher_pin=pins[1],mixed_pin=pins[2],get_profile=bank,
                  get_policy=parse(next(iter(files.values()))["policy.json"]))
    # Inspection only. No prospective approval files are written to the preview.
    review["get_policy"]["status"]="DRAFT"
    review["post"][0]["plan"]["status"]=review["post"][0]["policy"]["status"]="DRAFT"
    batch.exclusive(root/"review.json",batch.encoded(review))
    return path,files,manifest,digest(batch.encoded(review)),pins

def publish(proposal, supplied):
    path,files,manifest,review_pin,pins = proposal
    root = path.parent.parent
    require(digest(rt.regular(root/"review.json").read_bytes())==review_pin,"review changed")
    require(tuple(supplied)==pins and digest(manifest)==pins[2],"independent review mismatch")
    require(not (root/"mixed.json").exists() and all(not p.exists() for p in files),"not fresh")
    current=batch.build_preview(path)
    require((current["candidate_pin"],current["launcher_pin"])==pins[:2],"batch changed")
    for row in parse(manifest)["get_sessions"]:
        folder = root/row["bundle"]
        folder.mkdir()
        for name,value in files[folder].items():
            batch.exclusive(folder/name,value)
        reviewed_session(folder,row["approval"])
    receipt = batch.seal(path,supplied[0],supplied[1])
    require(receipt["mission_sha256"]==parse(manifest)["post_mission"]["sha256"],"POST changed")
    batch.exclusive(root/"mixed.json",manifest)
    inv = rt.Runtime(root/"mixed.json",supplied[2]).inventory()
    require(len(inv["get_sessions"])==COUNT and len(inv["post_actions"])==1
            and inv["active_get"] is None,"incomplete scope")
    batch.exclusive(root/"owner-review.json",batch.encoded(dict(candidate=supplied[0],
        launcher=supplied[1],mixed=supplied[2],at=datetime.now(timezone.utc).isoformat())))
    return inv

def tunnel(config, manifest, pin):
    lines=config.splitlines(keepends=True)
    matches=[i for i,line in enumerate(lines) if re.match(r"^\s*command\s*:",line)]
    require(len(matches)==1,"single private STDIO command required")
    i=matches[0]
    key,old=lines[i].split(":",1)
    require("unified_local_runtime.py" in old and "run_abri" not in old,"wrong tunnel target")
    cmd='"{}" -I -B "{}" --manifest "{}" --manifest-sha256 {}'.format(
        Path(sys.executable).as_posix(),rt.HERE.as_posix(),manifest.as_posix(),pin)
    lines[i]=key+": "+json.dumps(cmd,ensure_ascii=False)+"\n"
    return "".join(lines).encode()

if __name__=="__main__":
    require(sys.stdin.isatty(),"local owner terminal required")
    private=opts.private.resolve(strict=True)
    config=opts.config.resolve(strict=True).read_text(encoding="utf-8-sig")
    require("env:CONTROL_PLANE_API_KEY" in config and os.environ.get("CONTROL_PLANE_API_KEY"),
            "use the authorized tunnel terminal with its key already set")
    require(opts.client.is_file() and opts.client.name.lower()=="tunnel-client.exe","tunnel client missing")
    require(not os.environ.get("MCP_COMMAND") and not os.environ.get("MCP_SERVER_URL"),
            "unexpected tunnel target override")
    root=Path(tempfile.mkdtemp(prefix="review-20q-",dir=private))
    proposal=preview(root,public_form(private))
    target=tunnel(config,root/"mixed.json",proposal[-1][2])
    print("DRAFT_REVIEW_ONLY. Inspect:",root/"review.json")
    print("Review candidate, launcher and mixed pins separately. No requests sent.")
    print("Submit only after checking the exact draft, private tunnel, expiry and limits.")
    print("Candidate / launcher / mixed:",*proposal[-1])
    print("No bank requests. Before approval verify the restricted tunnel and stop its previous client.")
    reply=input("APPROVE followed by the three reviewed digests, or Enter to cancel: ").split()
    if not reply or reply[0]!="APPROVE":
        raise SystemExit("Not approved")
    inv=publish(proposal,reply[1:])
    batch.exclusive(root/"tunnel.yaml",target)
    print("Ready:",len(inv["get_sessions"]),"GET sessions,",len(inv["post_actions"]),"POST actions")
    raise SystemExit(subprocess.call([str(opts.client.resolve(strict=True)),"run","--config",str(root/"tunnel.yaml")]))
