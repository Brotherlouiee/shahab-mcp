"""Offline diagnosis and conservative attribution for G04 evidence."""
from __future__ import annotations
import hashlib, json, re
from typing import Any
from g04_evaluator import RULESET_VERSION, evaluate_questions, normalize_fa
DIAGNOSTICS_VERSION="g04-diagnostics-v1"
COMPONENTS={"G04","CORE","BANK_MCP","SOURCE","POLICY","ENVIRONMENT","UNKNOWN"}

def _canonical(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)
def _walk(value,path=()):
    if isinstance(value,dict):
        if not value and path:
            yield path, value
        for k,v in value.items(): yield from _walk(v,path+(k,))
    elif isinstance(value,list):
        if not value and path:
            yield path, value
        for i,v in enumerate(value): yield from _walk(v,path+(i,))
    else: yield path,value
def _pointer(path): return "/"+"/".join(str(x).replace("~","~0").replace("/","~1") for x in path)
def _finding(rule,summary,kind,severity,obs,primary,attributions,calls,questions,evidence,effect,expected,next_action,verify,scope=""):
    occurrence=sorted(set(calls)); stable_ids=sorted({str(c).split(":",1)[-1] for c in occurrence})
    key="|".join([rule,primary or "UNKNOWN",kind,*stable_ids])
    fid="G04F-"+hashlib.sha256(key.encode()).hexdigest()[:12].upper()
    return {"finding_id":fid,"rule_id":rule,"rule_version":DIAGNOSTICS_VERSION,"summary_fa":summary,"issue_type":kind,"severity":severity,
      "observation_status":obs,"observation_reason":summary,"primary_component":primary or "UNKNOWN","attributions":attributions,
      "call_ids":occurrence,"question_ids":sorted(set(questions)),"entity_refs":[],"evidence":evidence[:12],"observed_effect":effect,
      "expected_behavior":expected,"next_action":next_action,"verification_needed":verify,"review_status":"PENDING_REVIEW","scope_note":scope}

def diagnose(plan:dict,questions:dict,calls:list[dict],assessments:list[dict],*,run_id:str,run_kind:str,archive_sha256:str|None=None,versions:dict|None=None,plan_sha256:str|None=None,questions_sha256:str|None=None)->dict:
    findings=[]; rows=[]; byq={q["id"]:q for q in questions.get("questions",[])}
    for c in calls:
        cid=c.get("plan_call_id") or c.get("call_id"); st=c.get("status"); bs=c.get("business_status"); qids=c.get("question_ids") or []
        data=((c.get("structured") or {}).get("data") or {}) if isinstance(c.get("structured"),dict) else {}
        row_status="NO_ISSUE_DETECTED"; reasons=[]
        if st=="NOT_RUN" and c.get("call_kind")=="conditional": row_status="CONDITIONAL_SKIP_EXPECTED"; reasons.append("فراخوانی شرطی اجرا نشده؛ این به‌تنهایی نقص نیست.")
        elif st in {"SDK_ERROR","TIMEOUT","DEPENDENCY_BLOCKED","EXECUTION_ERROR","RESPONSE_OVERSIZE"}:
            row_status="ISSUE_DETECTED"; reasons.append("وضعیت اجرایی خطا/انسداد ثبت شده است.")
            at=[{"component":"G04","certainty":"CONFIRMED","reason":"وضعیت/trace در پاسخ ثبت‌شده نشان می‌دهد هارنس یا مسیر اجرا شکست خورده است."}]
            if st in {"TIMEOUT","DEPENDENCY_BLOCKED"}: at.append({"component":"ENVIRONMENT","certainty":"UNKNOWN","reason":"تنها وضعیت خطا برای تعیین علت محیط کافی نیست."})
            findings.append(_finding("EXECUTION.STATUS",f"فراخوانی {cid} با وضعیت {st} ثبت شده است.","DEFECT","HIGH","CONFIRMED_OBSERVATION","G04",at,[c.get("call_id")],qids,[],"شاهد این فراخوانی در دسترس/کامل نیست.","خطای واقعی باید بدون موفقیت کاذب و با حفظ شواهد گزارش شود.","بازبینی trace همان اجرا و اجرای آزمون offline متناظر.","مقایسه status، selector و زمان‌بندی با raw invocation.","انتساب محیطی تا داشتن trace شبکه نامشخص است."))
        elif bs=="not_supported":
            row_status="LIMITATION_OBSERVED"; reasons.append("محدودیت قابلیت/سیاست گزارش شده؛ شکست SDK نیست.")
            st=c.get("structured") or {}
            explicit=" ".join(str(v) for p,v in _walk(data) if isinstance(v,str)).casefold()+" "+" ".join(str(v) for v in (st.get("warnings") or []) if isinstance(v,str)).casefold()
            explicit+=" "+str((c.get("raw_response") or {}).get("message", "")).casefold()
            policy=("post" in explicit and ("get" in explicit or "فقط" in explicit))
            primary="POLICY" if policy else "UNKNOWN"
            at=[{"component":primary,"certainty":"CONFIRMED" if policy else "UNKNOWN","reason":"پاسخ صریحاً محدودیت POST/GET را گزارش می‌کند." if policy else "علت/مالک محدودیت از capture به‌تنهایی روشن نیست."}]
            findings.append(_finding("BUSINESS.UNSUPPORTED",f"فراخوانی {cid} پشتیبانی‌نشده گزارش شده؛ فقدان داده نتیجه نمی‌شود.","POLICY_LIMITATION","MEDIUM","CONFIRMED_OBSERVATION",primary,at,[c.get("call_id")],qids,[],"این مسیر دادهٔ شعب را برنگردانده است.","unsupported از خطای اجرا و نبود سراسری جدا شود.","مسیر read-only جایگزین را فقط با مجوز مستقل بررسی کن.","پیام/قرارداد policy را با trace همان پاسخ بازبینی کن."))
        elif bs=="not_found":
            row_status="REVIEW_REQUIRED"; reasons.append("صفر نتیجه در دامنه جست‌وجوی ثبت‌شده؛ فقدان کل سایت ثابت نیست.")
            findings.append(_finding("SEARCH.NO_MATCH",f"فراخوانی {cid} نتیجهٔ منطبق نداشت؛ علت بازیابی/دامنه/منبع نامشخص است.","EVIDENCE_GAP","MEDIUM","CONFIRMED_OBSERVATION","UNKNOWN",[{"component":"G04","certainty":"SUSPECTED","reason":"query/plan ممکن است محدود باشد."},{"component":"BANK_MCP","certainty":"SUSPECTED","reason":"نمایه/تطبیق ممکن است پوشش ندهد."},{"component":"SOURCE","certainty":"UNKNOWN","reason":"اصل منبع و پوشش کامل در دسترس نیست."}],[c.get("call_id")],qids,[],"شاهد مستقیم از این query نیامده است.","not_found باید محدود به دامنهٔ پاسخ تفسیر شود.","مترادف‌ها و دامنهٔ نمایه را در fixture بررسی؛ علت منبعی فقط با اصل منبع.","replay queryهای مستقل و مقایسه با منابع خام همان run.","هیچ ادعای فقدان در کل بانک مجاز نیست."))
        # Generic empty-with-ok and coverage flags.
        for path,val in _walk(data):
            if val==[] and any(x in str(path[-1]).casefold() for x in ("items","pages","faqs","systems","feeds","categories","results")) and bs=="ok":
                row_status="LIMITATION_OBSERVED"; reasons.append("پاسخ ok دارای مجموعهٔ خالی است.")
                findings.append(_finding("RESULT.EMPTY_OK",f"پاسخ {cid} وضعیت ok دارد اما {'.'.join(map(str,path))} خالی است.","EVALUATION_GAP","MEDIUM","CONFIRMED_OBSERVATION","G04",[{"component":"G04","certainty":"CONFIRMED","reason":"خالی‌بودن داده و status=ok مستقیماً در پاسخ دیده می‌شود."}],[c.get("call_id")],qids,[{"json_pointer":"/structured/data/"+"/".join(map(str,path)),"raw_value":[],"response_sha256":c.get("response_sha256"),"source_binding":"RESPONSE_LEVEL_ONLY"}],"status تنها برای فراخوانی اجرا شده است و محتوای مفید نشان نمی‌دهد.","خروجی خالی و موفقیت کسب‌وکاری از هم تفکیک شوند.","status را با شواهد خالی/coverage در گزارش تفسیر کن.","تست مثبت و منفی empty+ok و ok-nonempty.")); break
            if str(path[-1]).casefold() in {"complete_catalog","site_wide_completeness","whole_site_search","complete_site_coverage"} and val is False:
                row_status="LIMITATION_OBSERVED"; reasons.append("پوشش کامل صریحاً false است.")
                findings.append(_finding("COVERAGE.LIMITED",f"پاسخ {cid} پوشش سراسری را تأیید نمی‌کند.","DESIGN_LIMITATION","LOW","CONFIRMED_OBSERVATION","UNKNOWN",[{"component":"BANK_MCP","certainty":"SUSPECTED","reason":"خروجی ابزار دامنه را محدود اعلام می‌کند؛ علت طراحی/پوشش نیازمند کد و منبع است."},{"component":"SOURCE","certainty":"UNKNOWN","reason":"اصل صفحه/سایت در بسته نیست."}],[c.get("call_id")],qids,[{"json_pointer":_pointer(("structured","data",*path)),"raw_value":val,"response_sha256":c.get("response_sha256"),"source_binding":"RESPONSE_LEVEL_ONLY"}],"عدم جامعیت کاتالوگ/جست‌وجو.","عدم مشاهده معادل عدم وجود نیست.","دامنهٔ منبع و قاعده discovery را در مرحلهٔ مصوب بررسی کن.","بازخوانی capture و صفحهٔ اصلی در محیط مجاز مالک.","محدودیت به دادهٔ همین پاسخ مقید است.")); break
        # A valid reported RSS response with no rows is observed, but parser/source ownership stays unknown without XML bytes.
        st=c.get("structured") or {}; coverage=st.get("coverage") or {}; rss_items=data.get("items") if isinstance(data,dict) else None
        if isinstance(rss_items,list) and not rss_items and coverage.get("xml_feed_validated") is True:
            row_status="REVIEW_REQUIRED"; reasons.append("XML معتبر گزارش شده ولی صفر آیتم است؛ اصل XML برای انتساب موجود نیست.")
            findings.append(_finding("RSS.ZERO_VALID_XML",f"فراخوانی {cid} صفر آیتم و xml_feed_validated=true گزارش کرده است؛ علت feed/parser/endpoint نامشخص است.","EVIDENCE_GAP","MEDIUM","CONFIRMED_OBSERVATION","UNKNOWN",[{"component":"CORE","certainty":"UNKNOWN","reason":"بایت XML/اجرای parser در بسته موجود نیست."},{"component":"BANK_MCP","certainty":"UNKNOWN","reason":"endpoint و adapter بدون بازپخش فایل اصلی تفکیک‌پذیر نیست."},{"component":"SOURCE","certainty":"UNKNOWN","reason":"feed خالی یا محتوای آن مستقل بررسی نشده است."}],[c.get("call_id")],qids,[{"json_pointer":"/structured/data/items","raw_value":[],"response_sha256":c.get("response_sha256"),"source_binding":"RESPONSE_LEVEL_ONLY"},{"json_pointer":"/structured/coverage/xml_feed_validated","raw_value":True,"response_sha256":c.get("response_sha256"),"source_binding":"RESPONSE_LEVEL_ONLY"}],"هیچ آیتمی در پاسخ RSS در دسترس نیست.","صفر آیتم از feed خالی، parser، یا endpoint به‌تنهایی انتساب نمی‌شود.","بازپخش بایت XML همان run و تفکیک endpoint/parser.","نیازمند XML اصلی و trace همان نسخه."))
        # Structural quality flags in text, without claiming parser owner.
        texts=[str(v) for p,v in _walk(data) if isinstance(v,str)]
        joined=" ".join(texts)
        qbad=bool(re.search(r"encoding_suspect|(?:/g\d+|uni\d{3,})",joined,re.I))
        if qbad:
            row_status="REVIEW_REQUIRED"; reasons.append("نشانگر encoding/glyph مشکوک در متن وجود دارد.")
            findings.append(_finding("CONTENT.QUALITY_MARKER",f"فراخوانی {cid} متن دارای نشانگر کیفیت مشکوک است.","DATA_QUALITY","HIGH","CONFIRMED_OBSERVATION","UNKNOWN",[{"component":"CORE","certainty":"SUSPECTED","reason":"قالب استخراج PDF محتمل است، اما کد و PDF اصلی موجود نیست."},{"component":"BANK_MCP","certainty":"SUSPECTED","reason":"مسیر adapter/تنظیم استخراج می‌تواند دخیل باشد."}],[c.get("call_id")],qids,[],"خواندن بخشی از سند نامطمئن یا غیرقابل استفاده است.","quality باید مستقل از status کسب‌وکاری flag شود.","بازپخش همان فایل اصلی با hash و مقایسه parser/adapter.","نیازمند PDF اصلی و trace نسخهٔ نصب‌شده است.","محتوای خام بانک در آرشیو حاضر نیست."))
        rows.append({"call_id":c.get("call_id"),"plan_call_id":cid,"tool":c.get("tool"),"status":row_status,"reasons":reasons or ["با قواعد ثابت نقصی از این capture تشخیص داده نشد؛ صحت محتوا اثبات نیست."],"response_sha256":c.get("response_sha256"),"business_status":bs,"transport_status":c.get("status"),"conditional":c.get("call_kind")=="conditional"})
    # Compare R1 checklist to independently extracted evidence; expose historical false negatives.
    oldqs={q.get("id"):q for q in ((plan.get("_r1_questions") or {}).get("questions",[]))}
    newqs={q.get("id"):q for q in assessments}
    for qid,old in oldqs.items():
        oldmissing={str(x.get("field")) for x in old.get("missing_evidence",[]) if isinstance(x,dict)}
        current=newqs.get(qid,{})
        for need in current.get("needs",[]):
            if need.get("status") in {"OBSERVED_TEXT","OBSERVED_STRUCTURED","OBSERVED_REFERENCE_ONLY"} and oldmissing:
                # Record only where old field name/alias was missing and current semantic witness exists.
                alias_groups={"city":{"tehran_cap","county_cap","repair_amount_unit"},"guarantee":{"marriage_guarantee","guarantee"},"guarantor":{"guarantor","marriage_guarantee"},"collateral":{"collateral"},"currency":{"currency_type","fx_conditions","cash_or_remittance"},"withdrawal":{"withdrawal","cancellation"},"term":{"deposit_period","repair_repayment","marriage_repayment"},"loan":{"loan_type","fx_loan_type","fx_loan_details"},"digital":{"digital_systems","download_method","activation_method"}}
                if any(need["id"] in alias_groups.get(m.casefold(),{m.casefold()}) for m in oldmissing):
                    ev=need.get("evidence",[])
                    findings.append(_finding("G04.R1_FALSE_NEGATIVE."+need["id"],f"ارزیاب R1 برای {qid} شاهد نیاز {need['id']} را ندیده بود.","EVALUATION_GAP","HIGH","CONFIRMED_OBSERVATION","G04",[{"component":"G04","certainty":"CONFIRMED","reason":"خروجی R1 نیاز را missing ثبت کرده اما ارزیابی مقدار/متن مرتبط را پیدا کرده است."}], [e.get("call_id") for e in ev],[qid],ev,"شاهد موجود در سؤال گزارش نشده بود.","ارزیابی باید مقدار/context را بسنجد، نه فقط نام path.","قاعدهٔ field-level را با oracle مستقل گسترش بده.","آزمون مثبت/منفی با capture و synthetic fixture."))
    # Every finding carries a resolvable call-record witness, even for status-only observations.
    call_by_actual={str(c.get("call_id")):c for c in calls if c.get("call_id")}
    for f in findings:
        if not f.get("evidence"):
            f["evidence"]=[{"json_pointer":"/status","raw_value":call_by_actual.get(cid,{}).get("status"),"response_sha256":call_by_actual.get(cid,{}).get("response_sha256"),"source_binding":"RESPONSE_LEVEL_ONLY"} for cid in f.get("call_ids",[]) if cid in call_by_actual]
    # Stable dedup by finding id, retaining all occurrences/evidence.
    merged={}
    for f in findings:
        k=f["finding_id"]
        if k not in merged: merged[k]=f
        else:
            m=merged[k]; m["call_ids"]=sorted(set(m["call_ids"]+f["call_ids"])); m["question_ids"]=sorted(set(m["question_ids"]+f["question_ids"])); m["evidence"]=(m["evidence"]+f["evidence"])[:30]
    findings=sorted(merged.values(),key=lambda x:x["finding_id"]); rows=sorted(rows,key=lambda x:(x.get("plan_call_id") or ""))
    by_component={}; by_certainty={}; by_type={}; candidates={}
    for f in findings:
        c=f.get("primary_component") or "UNKNOWN"; by_component[c]=by_component.get(c,0)+1
        t=f.get("issue_type") or "UNKNOWN"; by_type[t]=by_type.get(t,0)+1
        for a in f.get("attributions",[]):
            k=a.get("certainty","UNKNOWN"); by_certainty[k]=by_certainty.get(k,0)+1
            if a.get("component")!=c: candidates[a.get("component","UNKNOWN")]=candidates.get(a.get("component","UNKNOWN"),0)+1
    backlog=[]
    for component in sorted({f.get("primary_component","UNKNOWN") for f in findings} | set(candidates)):
        fs=[f for f in findings if f.get("primary_component")==component or any(a.get("component")==component for a in f.get("attributions",[]))]
        if fs: backlog.append({"component":component,"finding_ids":[f["finding_id"] for f in fs],"next_verification":sorted({f["verification_needed"] for f in fs})})
    unresolved=[f["finding_id"] for f in findings if f.get("primary_component")=="UNKNOWN" or any(a.get("certainty")=="UNKNOWN" for a in f.get("attributions",[]))]
    return {"schema_version":1,"diagnostics_version":DIAGNOSTICS_VERSION,"evaluator_version":RULESET_VERSION,"run_id":run_id,"run_kind":run_kind,
      "input_provenance":{"archive_sha256":archive_sha256,"plan_sha256":plan_sha256,"questions_sha256":questions_sha256,"versions":versions or {},"source_bytes_available":False},
      "counts":{"records_assessed":len(rows),"findings_unique":len(findings),"occurrences":sum(max(1,len(f["call_ids"])) for f in findings),"by_primary_component":by_component,"by_certainty":by_certainty,"by_issue_type":by_type,"candidate_attributions":candidates},
      "record_assessments":rows,"findings":findings,"unresolved":unresolved,"backlog":backlog}


def validate_diagnosis(diagnosis:dict, schema_path=None):
    from pathlib import Path
    from jsonschema import Draft202012Validator
    schema_path=Path(schema_path) if schema_path else Path(__file__).with_name("g04_diagnostics.schema.json")
    schema=json.loads(schema_path.read_text(encoding="utf-8"))
    errors=sorted(Draft202012Validator(schema).iter_errors(diagnosis),key=lambda e:list(map(str,e.path)))
    if errors: raise ValueError("diagnosis_schema_invalid:"+";".join("/".join(map(str,e.path))+":"+e.message for e in errors[:5]))
    return True
