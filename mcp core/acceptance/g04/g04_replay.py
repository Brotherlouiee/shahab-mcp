"""Secure, deterministic offline replay of a G04 owner evidence ZIP."""
from __future__ import annotations
import argparse,hashlib,json,sys,zipfile
from pathlib import Path,PurePosixPath
from g04_evaluator import evaluate_questions
from g04_diagnostics import diagnose,validate_diagnosis
ALLOWED={"contract.json","invocations.jsonl","MANIFEST_SHA256.txt","plan.json","questions.json","report.md","result.json"}
MAX_MEMBER=32*1024*1024
class ReplayError(ValueError): pass
def canonical(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str).encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def load_archive(path:Path):
    archive_sha=sha(path.read_bytes())
    with zipfile.ZipFile(path) as z:
        bad=z.testzip()
        if bad: raise ReplayError("zip_crc_failure:"+bad)
        names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!=ALLOWED: raise ReplayError("archive_members_invalid")
        for n in names:
            p=PurePosixPath(n)
            if p.is_absolute() or ".." in p.parts or "\\" in n or z.getinfo(n).file_size>MAX_MEMBER: raise ReplayError("unsafe_or_oversize_member")
        manifest={}
        for line in z.read("MANIFEST_SHA256.txt").decode("utf-8").splitlines():
            digest,name=line.split("  ",1); manifest[name]=digest
        if set(manifest)!=ALLOWED-{"MANIFEST_SHA256.txt"}: raise ReplayError("manifest_members_invalid")
        for n,d in manifest.items():
            if sha(z.read(n))!=d: raise ReplayError("manifest_sha256_mismatch:"+n)
        plan=json.loads(z.read("plan.json")); questions=json.loads(z.read("questions.json")); result=json.loads(z.read("result.json"))
        inv=[json.loads(line) for line in z.read("invocations.jsonl").decode("utf-8-sig").splitlines() if line.strip()]
        if result.get("plan_sha256")!=sha(canonical(plan)) and result.get("plan_sha256")!=sha(z.read("plan.json")):
            raise ReplayError("result_plan_hash_mismatch")
        if len(inv)!=len(result.get("calls",[])): raise ReplayError("result_jsonl_count_mismatch")
        imap={x.get("plan_call_id"):x for x in inv}; rmap={x.get("plan_call_id"):x for x in result["calls"]}
        if set(imap)!=set(rmap): raise ReplayError("result_jsonl_call_ids_mismatch")
        for cid,x in imap.items():
            y=rmap[cid]
            for k in ("response_sha256","status","business_status","call_id"):
                if x.get(k)!=y.get(k): raise ReplayError("result_jsonl_mismatch:"+str(cid)+":"+k)
            raw=x.get("raw_response")
            if x.get("attempted") and raw is not None and x.get("response_sha256")!=sha(canonical(raw)):
                raise ReplayError("raw_response_sha256_mismatch:"+str(cid))
            structured=x.get("structured")
            if x.get("attempted") and structured is not None and x.get("structured_sha256")!=sha(canonical(structured)):
                raise ReplayError("structured_sha256_mismatch:"+str(cid))
        if len(plan.get("calls",[]))!=42 or len(inv)!=42 or sum(bool(x.get("attempted")) for x in inv)!=40 or sum(x.get("status")=="NOT_RUN" and x.get("call_kind")=="conditional" for x in inv)!=2:
            raise ReplayError("historical_call_baseline_mismatch")
        if len(questions.get("questions",[]))!=20 or len(plan.get("tools_required",[]))!=15: raise ReplayError("historical_plan_question_tool_baseline_mismatch")
        return plan,questions,result,inv,archive_sha,manifest

def run_replay(archive:Path,out:Path,plan_file:Path|None=None):
    historical_plan,questions,result,calls,archive_sha,manifest=load_archive(archive)
    plan_file=plan_file or Path(__file__).with_name("tourism_20q_plan.json")
    plan=json.loads(plan_file.read_text(encoding="utf-8"))
    here=Path(__file__).resolve().parent; acceptance=here.parent
    profile_path=acceptance/"profiles"/"tourism-0.2.8.json"
    contract_path=here/"tourism-0.2.8-owner-contract.json"
    pinned={"questions":"dbc6910d07ff29ff82168e755d424080ff9c5002ea030ea4afaaec468e9f7378","contract_file":"717ea30d29b39b5e004890e2cc43a7e3c465670f3216cd88ce9341f829a76d3e","profile":"297d91fd02e937443f0c548dafcf4fb8a769d9399e699c674082b820e58767b9"}
    if sha((here/"questions.json").read_bytes())!=pinned["questions"] or sha(profile_path.read_bytes())!=pinned["profile"] or sha(contract_path.read_bytes())!=pinned["contract_file"]:
        raise ReplayError("pinned_questions_profile_or_contract_hash_mismatch")
    if plan.get("question_set_sha256")!=pinned["questions"] or plan.get("contract_file_sha256")!=pinned["contract_file"]:
        raise ReplayError("r2_plan_pinned_input_mismatch")
    if result.get("profile_sha256")!=pinned["profile"] or result.get("contract_sha256")!=plan.get("contract_sha256"):
        raise ReplayError("capture_profile_or_contract_identity_mismatch")
    versions=result.get("versions",{}); profile=json.loads(profile_path.read_text(encoding="utf-8"))
    artifact=profile.get("artifact",{})
    if versions.get("tourism")!=artifact.get("project_version") or versions.get("core")!=artifact.get("core_version") or versions.get("mcp_sdk")!=artifact.get("required_mcp_sdk"):
        raise ReplayError("capture_pinned_versions_mismatch")
    with zipfile.ZipFile(archive) as z:
        if sha(z.read("contract.json"))!=pinned["contract_file"]: raise ReplayError("capture_contract_bytes_mismatch")
    assessments=evaluate_questions(plan,questions,calls,"live",result.get("started_at_utc"))
    diag_plan=dict(plan); diag_plan["_r1_questions"]=result
    r2_plan_sha=sha(canonical(plan))
    diagnosis=diagnose(diag_plan,questions,calls,assessments,run_id=result.get("run_id","unknown"),run_kind="OWNER_CAPTURE_REPLAY",archive_sha256=archive_sha,versions=result.get("versions"),plan_sha256=r2_plan_sha,questions_sha256=result.get("question_set_sha256"))
    validate_diagnosis(diagnosis)
    out.mkdir(parents=True,exist_ok=False)
    (out/"assessment.json").write_text(json.dumps({"schema_version":1,"kind":"OWNER_CAPTURE_REPLAY_ASSESSMENT_NOT_GOLD","run_id":result.get("run_id"),"archive_sha256":archive_sha,"historical_plan_sha256":result.get("plan_sha256"),"r2_plan_sha256":r2_plan_sha,"semantic_acceptance":"GOLD_PENDING","semantic_scores":None,"questions":assessments},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"diagnosis.json").write_text(json.dumps(diagnosis,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# گزارش بازپخش تشخیصی G04-R2","",f"- run_id: `{result.get('run_id')}`",f"- SHA بسته: `{archive_sha}`",f"- SHA طرح تاریخی: `{result.get('plan_sha256')}`؛ SHA طرح R2: `{r2_plan_sha}`",f"- پاسخ‌های خام: {len(calls)}؛ سؤال‌های ارزیابی‌شده: {len(assessments)}",f"- یافته یکتا: {diagnosis['counts']['findings_unique']}؛ occurrence: {diagnosis['counts']['occurrences']}","- نتیجهٔ معنایی: `GOLD_PENDING`؛ نمره تولید نشده.","- فایل‌های منبع اصلی HTML/PDF/XML در این بسته نیستند؛ انتساب upstream قطعی نیست.","", "| سؤال | وضعیت شواهد | نیاز ثبت‌شده | نیاز ناقص |", "|---|---|---:|---:|"]
    for q in assessments: lines.append(f"| {q['id']} | {q['status']} | {len(q['needs'])} | {len(q['missing_evidence'])} |")
    lines += ["","## یافته‌ها","", "| شناسه | شدت | مؤلفه اصلی | قطعیت مشاهده | شرح |", "|---|---|---|---|---|"]
    for f in diagnosis["findings"]: lines.append(f"| {f['finding_id']} | {f['severity']} | {f['primary_component']} | {f['observation_status']} | {f['summary_fa']} |")
    (out/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    result_out={"schema_version":1,"kind":"OWNER_CAPTURE_REPLAY_DIAGNOSTIC_NOT_GOLD","run_id":result.get("run_id"),"archive_sha256":archive_sha,"historical_plan_sha256":result.get("plan_sha256"),"r2_plan_sha256":r2_plan_sha,"semantic_acceptance":"GOLD_PENDING","semantic_scores":None,"question_count":len(assessments),"call_records_assessed":len(calls),"diagnosis_path":"diagnosis.json","assessment_path":"assessment.json","finding_count":diagnosis["counts"]["findings_unique"]}
    (out/"result.json").write_text(json.dumps(result_out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    members=[out/"assessment.json",out/"diagnosis.json",out/"report.md",out/"result.json"]
    manifest="".join(f"{sha(p.read_bytes())}  {p.name}\n" for p in members)
    (out/"MANIFEST_SHA256.txt").write_text(manifest,encoding="utf-8")
    with zipfile.ZipFile(out/"evidence.zip","w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in members+[out/"MANIFEST_SHA256.txt"]:
            info=zipfile.ZipInfo(p.name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o600<<16
            z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return {"records":len(calls),"questions":len(assessments),"findings":diagnosis['counts']['findings_unique'],"archive_sha256":archive_sha,"r2_plan_sha256":r2_plan_sha,"package":"evidence.zip"}
def main(argv=None):
    p=argparse.ArgumentParser(); p.add_argument("archive",type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args(argv)
    try: print(json.dumps(run_replay(a.archive,a.output),ensure_ascii=True));return 0
    except Exception as e: print(json.dumps({"status":"DIAGNOSTICS_FAILED","error":type(e).__name__+":"+str(e)},ensure_ascii=True),file=sys.stderr);return 2
if __name__=="__main__": raise SystemExit(main())
