"""Deterministic, rule-based evidence assessment for G04; never creates Gold."""
from __future__ import annotations
import re, unicodedata
from datetime import datetime, timezone
from typing import Any

RULESET_VERSION = "g04-evidence-rules-v1"
META = {"sources","warnings","coverage","completeness","field_status","limitations","metadata","freshness","error","status","observed_at","source_url","source_sha256","response_sha256","source_kind","cached","source_bytes_available"}
NEEDS = {
"Q01":["account_type","product_family","catalog_coverage","fx_account"],
"Q02":["opening_conditions","structured_opening_amount","required_documents","ordinary_form","form_read_quality","audience"],
"Q03":["currency_type","fx_conditions","fx_documents","fx_form","cash_or_remittance"],
"Q04":["rate_or_reference","deposit_period","withdrawal","cancellation","deposit_type"],
"Q05":["loan_type","loan_family","natural_or_legal_audience"],
"Q06":["marriage_amount_year","marriage_fee","marriage_repayment","marriage_guarantee","marriage_conditions"],
"Q07":["working_capital_conditions","working_capital_documents","working_capital_rate","working_capital_period"],
"Q08":["repair_amount_unit","structured_amount_field","tehran_cap","county_cap","repair_documents","repair_repayment"],
"Q09":["fx_loan_type","fx_loan_currency","fx_loan_audience","fx_loan_conditions","fx_loan_amount","fx_loan_rate","fx_loan_term"],
"Q10":["matrix_3x6"],"Q11":["digital_systems","system_links","official_attribution","destination_review"],
"Q12":["download_method","activation_method","platform_version","operational_capabilities"],
"Q13":["cheque_registration","cheque_confirmation","cheque_management","cheque_form_quality","usable_guide"],
"Q14":["phone_number","contact_channel","address_or_fax","image_contact_limit"],
"Q15":["tehran_branch_names","tehran_branch_addresses","tehran_branch_phones","branch_support_status"],
"Q16":["documents_by_product","document_links","document_read_status","document_quality"],
"Q17":["guarantee","guarantor","collateral","search_scope"],
"Q18":["five_unique_news","valid_news_dates","news_urls","site_coverage_limit"],
"Q19":["news_in_30_day_window","news_topic","news_date","news_url","news_coverage"],
"Q20":["account_opening_stage","digital_activation_stage","repair_loan_stage","stage_dependencies"]}
NEED_CALLS = {
 "Q01":{"account_type":["services_catalog"],"product_family":["services_catalog"],"catalog_coverage":["services_catalog","sitemap","list_site_pages"],"fx_account":["detail_fx_accounts","detail_fx_deposit_services"]},
 "Q02":{"opening_conditions":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit","read_account_form"],"structured_opening_amount":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit"],"required_documents":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit","documents_catalog","read_account_form"],"ordinary_form":["documents_catalog","read_account_form"],"form_read_quality":["read_account_form"],"audience":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit"]},
 "Q03":{"currency_type":["detail_fx_accounts","detail_fx_deposit_services"],"fx_conditions":["detail_fx_accounts","detail_fx_deposit_services"],"fx_documents":["detail_fx_accounts","detail_fx_deposit_services","documents_catalog"],"fx_form":["read_fx_account_form"],"cash_or_remittance":["detail_fx_accounts","detail_fx_deposit_services"]},
 "Q04":{"rate_or_reference":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit"],"deposit_period":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit"],"withdrawal":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit"],"cancellation":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit"],"deposit_type":["services_catalog","detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit"]},
 "Q05":{"loan_type":["services_catalog","detail_marriage_loan","detail_working_capital","detail_home_repair","detail_fx_loan"],"loan_family":["services_catalog","detail_marriage_loan","detail_working_capital","detail_home_repair","detail_fx_loan"],"natural_or_legal_audience":["detail_marriage_loan","detail_working_capital","detail_home_repair","detail_fx_loan"]},
 "Q06":{"marriage_amount_year":["detail_marriage_loan"],"marriage_fee":["detail_marriage_loan"],"marriage_repayment":["detail_marriage_loan"],"marriage_guarantee":["detail_marriage_loan"],"marriage_conditions":["detail_marriage_loan"]},
 "Q07":{"working_capital_conditions":["detail_working_capital"],"working_capital_documents":["detail_working_capital"],"working_capital_rate":["detail_working_capital"],"working_capital_period":["detail_working_capital"]},
 "Q08":{"repair_amount_unit":["detail_home_repair"],"structured_amount_field":["detail_home_repair"],"tehran_cap":["detail_home_repair"],"county_cap":["detail_home_repair"],"repair_documents":["detail_home_repair"],"repair_repayment":["detail_home_repair"]},
 "Q09":{"fx_loan_type":["detail_fx_loan"],"fx_loan_currency":["detail_fx_loan"],"fx_loan_audience":["detail_fx_loan"],"fx_loan_conditions":["detail_fx_loan"],"fx_loan_amount":["detail_fx_loan"],"fx_loan_rate":["detail_fx_loan"],"fx_loan_term":["detail_fx_loan"]},
 "Q11":{"digital_systems":["digital_catalog","read_home_seed"],"system_links":["digital_catalog","read_home_seed"],"official_attribution":["digital_catalog","read_home_seed"],"destination_review":["digital_catalog"]},
 "Q12":{"download_method":["faq_mobile_banking","search_mobile_banking"],"activation_method":["faq_mobile_banking","search_mobile_banking"],"platform_version":["faq_mobile_banking","search_mobile_banking"],"operational_capabilities":["faq_mobile_banking","search_mobile_banking","digital_catalog"]},
 "Q13":{"cheque_registration":["read_cheque_form","search_cheque","faq_cheque_sayad"],"cheque_confirmation":["read_cheque_form","search_cheque","faq_cheque_sayad"],"cheque_management":["read_cheque_form","search_cheque","faq_cheque_sayad"],"cheque_form_quality":["read_cheque_form"],"usable_guide":["faq_cheque_sayad","search_cheque"]},
 "Q14":{"phone_number":["contact_channels"],"contact_channel":["contact_channels"],"address_or_fax":["contact_channels"],"image_contact_limit":["contact_channels"]},
 "Q15":{"tehran_branch_names":["tehran_branches"],"tehran_branch_addresses":["tehran_branches"],"tehran_branch_phones":["tehran_branches"],"branch_support_status":["tehran_branches"]},
 "Q16":{"documents_by_product":["documents_catalog","read_account_form","read_fx_account_form","read_cheque_form"],"document_links":["documents_catalog"],"document_read_status":["read_account_form","read_fx_account_form","read_cheque_form"],"document_quality":["read_account_form","read_fx_account_form","read_cheque_form"]},
 "Q17":{"guarantee":["search_guarantee"],"guarantor":["search_guarantor"],"collateral":["search_collateral"],"search_scope":["search_guarantee","search_guarantor","search_collateral"]},
 "Q18":{"five_unique_news":["latest_news"],"valid_news_dates":["latest_news"],"news_urls":["latest_news"],"site_coverage_limit":["latest_news","rss_items"]},
 "Q19":{"news_in_30_day_window":["news_last_30_days"],"news_topic":["news_last_30_days"],"news_date":["news_last_30_days"],"news_url":["news_last_30_days"],"news_coverage":["news_last_30_days"]},
 "Q20":{"account_opening_stage":["detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit","read_account_form"],"digital_activation_stage":["digital_catalog","faq_mobile_banking","search_mobile_banking"],"repair_loan_stage":["detail_home_repair"],"stage_dependencies":["detail_savings","read_account_form","digital_catalog","faq_mobile_banking","detail_home_repair"]}}
TERMS = {
"account_type":("حساب","سپرده"),"product_family":("خانواده","قرض الحسنه","جاری","کوتاه مدت","بلندمدت","ارزی"),
"catalog_coverage":("complete_catalog","site_wide_completeness","جامع","پوشش"),"fx_account":("ارزی","دلار","یورو"),
"opening_conditions":("افتتاح","شرایط","مدارک"),"required_documents":("مدرک","مدارک","اسناد"),"ordinary_form":("فرم","افتتاح حساب"),
"form_read_quality":("encoding_suspect","native_text_extracted","uni","/g"),"audience":("حقیقی","حقوقی","اشخاص"),
"currency_type":("دلار","یورو"),"fx_conditions":("اسکناس","حواله","ضوابط","شرایط"),"fx_documents":("مدرک","مدارک"),
"fx_form":("فرم","ارزی"),"cash_or_remittance":("اسکناس","حواله"),"rate_or_reference":("نرخ","درصد","مصوبه","بدون سود","سود ندارد"),
"deposit_period":("ماه","سال","مدت"),"withdrawal":("برداشت","ابطال"),"cancellation":("ابطال","جریمه","برداشت زودهنگام"),
"deposit_type":("سپرده","قرض الحسنه"),"loan_type":("وام","تسهیلات"),"loan_family":("ازدواج","سرمایه در گردش","تعمیر","ارزی"),
"natural_or_legal_audience":("حقیقی","حقوقی","اشخاص"),"marriage_amount_year":("ازدواج","ریال","۱۴۰۴","1404"),"marriage_fee":("کارمزد","۴٪","4%"),
"marriage_repayment":("ده سال","۱۰ سال","بازپرداخت"),"marriage_guarantee":("ضامن","ضمانت","رتبه"),"marriage_conditions":("شرط","شرایط","مدرک"),
"working_capital_conditions":("شرایط","مصرف","سرمایه در گردش"),"working_capital_documents":("مدارک","مدرک"),"working_capital_rate":("نرخ","مصوبه"),"working_capital_period":("یک سال","۱۲ ماه","مدت"),
"repair_amount_unit":("مترمربع","متر مربع","ریال"),"tehran_cap":("تهران","۴۰ میلیارد","40 میلیارد"),"county_cap":("شهرستان","۲۰ میلیارد","20 میلیارد"),
"repair_documents":("مدارک","مدرک"),"repair_repayment":("سه سال","۳۶ ماه","مدت"),"fx_loan_type":("تسهیلات ارزی","وام ارزی"),"fx_loan_currency":("ارزی","غیرریالی","دلار","یورو"),
"fx_loan_audience":("مجوز","اشخاص","مخاطب"),"fx_loan_conditions":("مصارف","شرایط","مجوز"),"fx_loan_amount":("مبلغ","ریال","دلار","یورو","تومان"),"fx_loan_rate":("نرخ","درصد","مصوبه"),"fx_loan_term":("مدت","ماه","سال","روز"),
"digital_systems":("سامانه","همراه بانک","دیجیتال"),"system_links":("http://","https://"),"official_attribution":("رسمی","بانک"),"destination_review":("unverified","تأیید نشده"),
"download_method":("دانلود","نصب"),"activation_method":("فعال سازی","فعال‌سازی","ورود"),"platform_version":("android","ios","نسخه","اندروید","آیفون"),"operational_capabilities":("قابلیت","انتقال","پرداخت"),
"cheque_registration":("ثبت","صدور"),"cheque_confirmation":("تأیید","تایید"),"cheque_management":("مدیریت","انتقال"),"cheque_form_quality":("uni","/g","کیفیت"),"usable_guide":("راهنما","مراحل"),
"phone_number":("تلفن","تماس","09","021"),"contact_channel":("تلفن","فکس","نشانی"),"address_or_fax":("نشانی","آدرس","فکس"),"image_contact_limit":("image","تصویر"),
"tehran_branch_names":("شعبه","تهران"),"tehran_branch_addresses":("آدرس","نشانی"),"tehran_branch_phones":("تلفن","تماس"),"branch_support_status":("not_supported","POST"),
"documents_by_product":("مدرک","فرم","سند"),"document_links":("http://","https://"),"document_read_status":("native_text_extracted","encoding_suspect","content"),"document_quality":("uni","/g","encoding_suspect"),
"guarantee":("ضمانت","تضمین"),"guarantor":("ضامن",),"collateral":("وثیقه",),"search_scope":("whole_site_search","ثبت شده","خوانده شده"),
"five_unique_news":("news", "خبر"),"valid_news_dates":("published_at","published_date","تاریخ"),"news_urls":("http://","https://"),"site_coverage_limit":("complete_site_coverage","not a completeness claim"),
"news_in_30_day_window":("published_at","published_date","تاریخ"),"news_topic":("تسهیلات","حساب","سپرده","دیجیتال"),"news_date":("published_at","published_date","تاریخ"),"news_url":("http://","https://"),"news_coverage":("coverage","پوشش"),"account_opening_stage":("افتتاح","مراحل","حساب"),"digital_activation_stage":("فعال سازی","فعال‌سازی","نصب","ورود"),"repair_loan_stage":("تسهیلات","تعمیر","شرایط","بازپرداخت"),"stage_dependencies":("پس از","سپس","بعد از","ابتدا")}

NUM_RE = re.compile(r"(?<!\w)\d[\d,٬٫.]*\s*(?:ریال|تومان|درصد|٪|%|میلیارد|میلیون|هزار|ماه|سال|روز|متر\s*مربع)", re.I)
PHONE_RE = re.compile(r"(?:\+?98|0)?[\d۰-۹٠-٩][\d۰-۹٠-٩\s()\-]{7,16}")
URL_RE = re.compile(r"https?://[^\s<>\"']+", re.I)

def normalize_fa(value: Any) -> str:
    s=unicodedata.normalize("NFKC", str(value)).translate(str.maketrans({"ي":"ی","ك":"ک","٠":"0","١":"1","٢":"2","٣":"3","٤":"4","٥":"5","٦":"6","٧":"7","٨":"8","٩":"9","۰":"0","۱":"1","۲":"2","۳":"3","۴":"4","۵":"5","۶":"6","۷":"7","۸":"8","۹":"9","٪":"%"}))
    s=s.replace("٬", ",").replace("٫", ".")
    s=s.replace("\u200c"," ")
    return re.sub(r"\s+"," ",s).strip().casefold()

def _ptr(path): return "/" + "/".join(str(x).replace("~","~0").replace("/","~1") for x in path)
def _walk(value,path=()):
    if isinstance(value,dict):
        if not value:
            yield path, value
        for k,v in value.items():
            if str(k).casefold() in META: continue
            yield from _walk(v,path+(k,))
    elif isinstance(value,list):
        if not value:
            yield path, value
        for i,v in enumerate(value): yield from _walk(v,path+(i,))
    elif value is not None and value != "": yield path,value

def _quality(call, text):
    data=call.get("structured") or {}; data=data.get("data") if isinstance(data,dict) else {}
    q=str((data or {}).get("content_quality") or (data or {}).get("quality") or "").casefold()
    return "encoding_suspect" in q or bool(re.search(r"(?:/g\d+|uni\d{3,})",text,re.I))

def _public_witness(w): return {k:v for k,v in w.items() if k!="_text"}

def _amount_candidates(value):
    """Return comparable monetary candidates only when the unit is explicit."""
    if isinstance(value, bool) or value is None:
        return []
    if isinstance(value, (int, float)):
        return [float(value)]
    if isinstance(value, (dict, list, tuple)):
        return [n for item in (value.values() if isinstance(value, dict) else value) for n in _amount_candidates(item)]
    text=normalize_fa(value)
    out=[]
    for m in re.finditer(r"(?<!\w)(\d[\d,٬٫.]*)\s*(میلیارد|میلیون|هزار)?\s*(ریال|تومان)",text):
        raw=m.group(1).replace(",", "").replace("٬", "").replace("٫", ".")
        try:
            n=float(raw)
        except ValueError:
            continue
        scale={"میلیارد":1_000_000_000,"میلیون":1_000_000,"هزار":1_000}.get(m.group(2),1)
        currency=2 if m.group(3)=="تومان" else 1
        out.append(n*scale*currency)
    return out

def _witnesses(call):
    st=call.get("structured") or {}; data=st.get("data") if isinstance(st,dict) else None
    if not isinstance(data,(dict,list)): return []
    sources=st.get("sources") or call.get("sources") or []
    out=[]
    for path,val in _walk(data):
        if isinstance(val,(str,int,float,bool)):
            raw=str(val); parent="/" + "/".join(str(p) for p in path[:-1])
            explicit=None
            # Bind only an ancestor object carrying explicit source provenance.
            node=data; ancestors=[node]
            for part in path[:-1]:
                try: node=node[part]
                except (KeyError,IndexError,TypeError): break
                ancestors.append(node)
            for ancestor in reversed(ancestors):
                if isinstance(ancestor,dict) and ancestor.get("source_url"):
                    explicit={"url":ancestor.get("source_url"),"sha256":ancestor.get("source_sha256")}; break
            if explicit: binding="ITEM_EXPLICIT"
            elif len(sources)==1: binding="RESPONSE_LEVEL_ONLY"
            elif len(sources)>1: binding="UNRESOLVED"
            else: binding="UNRESOLVED"
            field=str(path[-1]).casefold() if path else ""
            source_url=(explicit or {}).get("url")
            destination_url=raw if field=="url" and URL_RE.match(raw) else None
            out.append({"json_pointer":_ptr(("structured","data",*path)),"raw_value":raw[:500],"value_type":type(val).__name__.upper(),"call_id":call.get("call_id"),"plan_call_id":call.get("plan_call_id"),"response_sha256":call.get("response_sha256"),"source_url":source_url,"destination_url":destination_url,"source_sha256":(explicit or {}).get("sha256"),"source_binding":binding,"freshness":st.get("freshness") or call.get("freshness"),"observed_at":node.get("observed_at") if isinstance(node,dict) else st.get("observed_at"),"source_bytes_available":False,"_text":raw})
    return out

def _need_status(key, witnesses, calls):
    texts=[normalize_fa(w["_text"]) for w in witnesses]; combined=" ".join(texts)
    terms=TERMS.get(key,()); hits=[w for w,t in zip(witnesses,texts) if any(normalize_fa(k) in t for k in terms)]
    linked=[c for c in calls if c.get("business_status")=="not_supported"]
    if linked and key in {"branch_support_status","tehran_branch_names","tehran_branch_addresses","tehran_branch_phones"}: return "UNSUPPORTED",hits,"محدودیت صریح ابزار/سیاست ثبت شده است."
    if any(c.get("status") in {"TIMEOUT","SDK_ERROR","DEPENDENCY_BLOCKED","EXECUTION_ERROR","RESPONSE_OVERSIZE"} for c in calls) and not hits: return "BLOCKED",hits,"فراخوانی/وابستگی لازم شاهد قابل استفاده برنگرداند."
    if key in {"rate_or_reference","working_capital_rate"} and ("مصوبه بانک مرکزی" in combined or "بدون سود" in combined or "سود ندارد" in combined):
        if "بدون سود" in combined or "سود ندارد" in combined: return "NOT_APPLICABLE",hits,"منبع صریحاً سود را نفی می‌کند؛ نرخ عددی کاربرد ندارد."
        return "OBSERVED_REFERENCE_ONLY",hits,"ارجاع نرخ دیده شده، اما نرخ عددی مشاهده نشده است."
    if key in {"rate_or_reference","working_capital_rate"} and any(x in combined for x in ("نرخ","سود")):
        return "PARTIAL",hits,"شرایط سود/نرخ ذکر شده اما نرخ عددی یا ارجاع معتبر کافی ثبت نشده است."
    if key in {"form_read_quality","document_quality","cheque_form_quality"} and any(_quality({},w["_text"]) for w in hits or witnesses): return "QUALITY_SUSPECT",[w for w in (hits or witnesses) if _quality({},w["_text"])],"متن سند دارای نشانگر نویسه/encoding مشکوک است."
    if key in {"system_links","document_links","news_urls"}:
        hits=[w for w in witnesses if URL_RE.search(w["_text"])]
    elif key in {"phone_number","tehran_branch_phones"}:
        hits=[w for w in witnesses if PHONE_RE.search(w["_text"])]
    elif key in {"repair_amount_unit","marriage_amount_year","marriage_fee","marriage_repayment","working_capital_period","fx_loan_amount","fx_loan_rate","fx_loan_term"}:
        hits=[w for w in witnesses if NUM_RE.search(normalize_fa(w["_text"])) and any(normalize_fa(u) in normalize_fa(w["_text"]) for u in ("ریال","تومان","درصد","٪","%","ماه","سال","روز","متر مربع","مترمربع"))]
    elif key in {"catalog_coverage","site_coverage_limit","news_coverage"}:
        hits=[w for w in witnesses if any(x in normalize_fa(w["_text"]) for x in ("false","پوشش","عدم جامعیت","not a completeness claim"))]
    if not hits: return "NOT_OBSERVED",[],"در شاهدهای مرتبطِ همین پاسخ، مدرک کافی برای این نیاز پیدا نشد؛ این ادعای فقدان در کل سایت نیست."
    if key in {"rate_or_reference","working_capital_rate"}: return "OBSERVED_TEXT",hits,"گزاره متنی مرتبط موجود است؛ عددسازی انجام نشده است."
    if any(w["value_type"] in {"INT","FLOAT","BOOL"} for w in hits): return "OBSERVED_STRUCTURED",hits,"مقدار ساخت‌یافته مرتبط در پاسخ ثبت شده است؛ راستی‌آزمایی بیرونی نشده است."
    if key.endswith("link") or key.endswith("url") or key in {"system_links","document_links","news_urls"}: return "OBSERVED_REFERENCE_ONLY",hits,"ارجاع/پیوند ثبت شده؛ محتوای مقصد تأیید نشده است."
    return "OBSERVED_TEXT",hits,"شاهد متنی مرتبط ثبت شده است؛ نیازمند بازبینی معنایی انسانی است."

def _scoped_need(qid, key, all_calls, all_witnesses):
    """Apply the declared need→call boundary before any positive classification."""
    allowed=NEED_CALLS.get(qid,{}).get(key)
    if not allowed:
        return all_calls,all_witnesses
    calls=[c for c in all_calls if c.get("plan_call_id") in allowed]
    witnesses=[w for w in all_witnesses if w.get("plan_call_id") in allowed]
    return calls,witnesses

def _explicit_need_status(qid,key,calls,witnesses):
    """Conservative checks for fields that generic keyword matching overstates."""
    text=" ".join(normalize_fa(w.get("_text","")) for w in witnesses)
    if qid=="Q04" and key=="deposit_period":
        scoped=[w for w in witnesses if any(normalize_fa(x) in normalize_fa(w.get("_text","")) for x in ("مدت سپرده","مدت قرارداد","سررسید سپرده","دوره سپرده","سپرده یک ساله","سپرده سه ساله"))]
        if scoped: return "OBSERVED_TEXT",scoped,"مدت/سررسید در متن همان سپرده صریحاً آمده است؛ مدت نگهداری موجودی برای قرعه‌کشی به‌جای مدت قرارداد پذیرفته نمی‌شود."
        lottery=[w for w in witnesses if "قرعه کشی" in normalize_fa(w.get("_text","")) and re.search(r"\d+\s*(?:روز|ماه|سال)",normalize_fa(w.get("_text","")))]
        if lottery: return "PARTIAL",lottery,"مدت نگهداری موجودی برای شرط قرعه‌کشی دیده شد؛ این شاهد مدت قرارداد سپرده را ثابت نمی‌کند."
        return "NOT_OBSERVED",[],"مدت قرارداد/سررسید سپرده در شاهد مجاز مشاهده نشد."
    if qid=="Q04" and key=="withdrawal":
        hits=[w for w in witnesses if any(normalize_fa(x) in normalize_fa(w.get("_text","")) for x in ("برداشت زودهنگام","برداشت قبل از سررسید","برداشت پیش از سررسید","شرایط برداشت از سپرده","در صورت برداشت از سپرده"))]
        if hits:return "OBSERVED_TEXT",hits,"شرط برداشت از همان سپرده به‌صورت صریح مشاهده شد."
        return "NOT_OBSERVED",[],"ذکر کلی حق برداشت/عنوان محصول، شرایط برداشت همان سپرده را اثبات نمی‌کند."
    if qid=="Q08" and key in {"tehran_cap","county_cap"}:
        city="تهران" if key=="tehran_cap" else "شهرستان"; pattern=r"(?:تا\s*)?(?:سقف|حداکثر)\s*(?:تا\s*)?\d[\d.,]*\s*(?:میلیارد|میلیون)\s*ریال"
        hits=[w for w in witnesses if city in normalize_fa(w.get("_text","")) and re.search(pattern,normalize_fa(w.get("_text","")))]
        if hits:return "OBSERVED_TEXT",hits,"عدد سقف با شهر و واحد پول در همان شاهد آمده است؛ شرط شهر حفظ شده است."
        return "NOT_OBSERVED",[],"سقف شهری باید در یک شاهد با شهر و واحد ریال دیده شود."
    if qid=="Q08" and key=="repair_repayment":
        hits=[w for w in witnesses if re.search(r"بازپرداخت.{0,50}\d+\s*(?:ماه|سال)|\d+\s*(?:ماه|سال).{0,50}بازپرداخت",normalize_fa(w.get("_text","")))]
        if hits:return "OBSERVED_TEXT",hits,"دورهٔ عددی به‌صورت مستقیم به بازپرداخت متصل است."
        return "NOT_OBSERVED",[],"عددهای دیگر مانند مبلغ/سقف/سن به‌عنوان مدت بازپرداخت پذیرفته نمی‌شوند."
    if qid=="Q17" and key=="guarantee":
        refs=[w for w in witnesses if any(w.get("json_pointer","").endswith("/"+field) for field in ("title","snippet","url"))]
        if refs:return "OBSERVED_REFERENCE_ONLY",refs,"فقط عنوان/نام فایل یا ارجاع ضمانت‌نامه دیده شده؛ محتوای قرارداد خوانده یا تأیید نشده است."
        return "NOT_OBSERVED",[],"محتوای صریح مرتبط با ضمانت در پاسخ‌های جست‌وجو مشاهده نشد."
    if qid=="Q09" and key in {"fx_loan_amount","fx_loan_rate","fx_loan_term"}:
        # A field label or a general numeric elsewhere is not a loan value.
        data=next(((c.get("structured") or {}).get("data",{}) for c in calls if c.get("plan_call_id")=="detail_fx_loan"),{})
        field={"fx_loan_amount":"amount_statements","fx_loan_rate":"rate_statements","fx_loan_term":"repayment_statements"}[key]
        value=data.get(field) if isinstance(data,dict) else None
        if value not in (None,[],""):
            vals=value if isinstance(value,list) else [value]
            matches=[w for w in witnesses if w.get("json_pointer","").endswith("/"+field) and w.get("raw_value") not in ("None","[]")]
            if matches:
                return "OBSERVED_TEXT",matches,"گزارهٔ صریح همان فیلد در جزئیات تسهیلات ارزی مشاهده شد؛ اعتبار معنایی مستقل لازم است."
        field_status=data.get("field_status",{}) if isinstance(data,dict) else {}
        if isinstance(field_status,dict) and field_status.get({"fx_loan_amount":"maximum_amount","fx_loan_rate":"rate","fx_loan_term":"repayment_period"}[key])=="not_observed":
            return "NOT_OBSERVED",[],"قرارداد پاسخ، فیلد را صریحاً not_observed ثبت کرده؛ از اعداد نامرتبط یا عنوان‌ها شاهد ساخته نمی‌شود."
        return "NOT_OBSERVED",[],"مقدار صریحِ مبلغ/نرخ/مدت برای همان تسهیلات ارزی در پاسخ ثبت نشده است."
    if qid=="Q17" and key=="search_scope":
        observed=[]
        for c in calls:
            data=((c.get("structured") or {}).get("data") or {})
            if isinstance(data,dict) and ("search_scope" in data or "whole_site_search" in data):
                observed.append({"json_pointer":"/structured/data/search_scope","raw_value":str(data.get("search_scope")),"value_type":"STRING","call_id":c.get("call_id"),"plan_call_id":c.get("plan_call_id"),"response_sha256":c.get("response_sha256"),"source_url":None,"destination_url":None,"source_sha256":None,"source_binding":"RESPONSE_LEVEL_ONLY","source_bytes_available":False})
        if observed:
            return "OBSERVED_STRUCTURED",observed,"دامنهٔ جست‌وجو ثبت شده و صریحاً محدود به محتوای ثبت‌شده/خوانده‌شده است؛ جست‌وجوی کل سایت ادعا نمی‌شود."
        return "NOT_OBSERVED",[],"پاسخ ابزار دامنهٔ جست‌وجو را مشخص نکرده است."
    if qid=="Q20":
        # Product names, eligibility conditions, and generic capabilities are not process steps.
        stage_terms={
            "account_opening_stage":("افتتاح حساب","افتتاح سپرده","تکمیل فرم افتتاح","مدارک افتتاح"),
            "digital_activation_stage":("فعال سازی همراه بانک","فعال‌سازی همراه بانک","فعالسازی همراه بانک","دریافت رمز همراه بانک","ورود به همراه بانک","ثبت نام همراه بانک"),
            "repair_loan_stage":("ثبت درخواست تسهیلات تعمیر","ارسال درخواست تسهیلات تعمیر","مراجعه برای دریافت تسهیلات تعمیر","درخواست وام تعمیر مسکن"),
        }
        action_terms=("مراجعه کنید","تکمیل کنید","ارسال کنید","ثبت درخواست","وارد شوید","انتخاب کنید","دریافت کنید","ارائه دهید","مراجعه به شعبه")
        matches=[]
        if key in stage_terms:
            for w in witnesses:
                t=normalize_fa(w.get("_text",""))
                if any(normalize_fa(p) in t for p in stage_terms[key]) and any(normalize_fa(a) in t for a in action_terms): matches.append(w)
        elif key=="stage_dependencies":
            ordered=("پس از افتتاح حساب","پس از فعال سازی همراه بانک","پس از فعال‌سازی همراه بانک","پس از ثبت درخواست تسهیلات","ابتدا افتتاح حساب سپس","ابتدا حساب سپس فعال سازی","بعد از افتتاح حساب")
            for w in witnesses:
                t=normalize_fa(w.get("_text",""))
                stages=sum(any(normalize_fa(x) in t for x in group) for group in (("افتتاح حساب","حساب جاری","حساب سپرده"),("همراه بانک","فعال سازی","فعال‌سازی"),("تسهیلات تعمیر","وام تعمیر")))
                if stages>=2 and any(normalize_fa(p) in t for p in ordered): matches.append(w)
        if matches:
            return "OBSERVED_TEXT",matches,"گام اجرایی/ترتیب مراحل در متن صریح همان منابع مشاهده شد؛ بازبینی معنایی لازم است."
        return "NOT_OBSERVED",[],"عنوان محصول، قابلیت کلی یا کلیدواژه به‌تنهایی دستور اجرا یا وابستگی مراحل را اثبات نمی‌کند."
    return None

def evaluate_questions(plan:dict, questions:dict, calls:list[dict], mode:str, capture_started_at_utc:str|None=None)->list[dict]:
    byid={c.get("plan_call_id"):c for c in calls}; out=[]
    for q in questions.get("questions",[]):
        qid=q["id"]; linked=[byid[x] for x in plan.get("question_to_call_ids",{}).get(qid,[]) if x in byid]
        ws=[w for c in linked for w in _witnesses(c)]
        news_filter=None
        if qid in {"Q18","Q19"}:
            anchor_dt=datetime.fromisoformat((capture_started_at_utc or "2026-12-06T00:00:00+00:00").replace("Z","+00:00"))
            if anchor_dt.tzinfo is None: anchor_dt=anchor_dt.replace(tzinfo=timezone.utc)
            anchor=anchor_dt.astimezone(timezone.utc).date()
            start=anchor.fromordinal(anchor.toordinal()-29); valid=[]; invalid=[]; future=[]; unverified=[]; seen={}; conflicts=[]
            for call in linked:
                dat=((call.get("structured") or {}).get("data") or {})
                for i,item in enumerate(dat.get("news",[]) if isinstance(dat,dict) else []):
                    if not isinstance(item,dict): continue
                    raw=item.get("published_at") or item.get("published_date") or item.get("date")
                    try:
                        parsed=datetime.fromisoformat(str(raw).replace("Z","+00:00"))
                        if parsed.tzinfo is None: parsed=parsed.replace(tzinfo=timezone.utc)
                        day=parsed.astimezone(timezone.utc).date()
                    except (ValueError,TypeError): invalid.append(item); continue
                    if day>anchor: future.append(item); continue
                    if item.get("date_verified") is False: unverified.append(item); continue
                    other_dates=[item.get(k) for k in ("published_at","published_date","date") if item.get(k)]
                    norm_dates=[]
                    for d in other_dates:
                        try: norm_dates.append(datetime.fromisoformat(str(d).replace("Z","+00:00")).date())
                        except (ValueError,TypeError): pass
                    if len(set(norm_dates))>1: conflicts.append((norm_dates,item)); continue
                    url=str(item.get("url") or ""); ident=str(item.get("news_id") or url.split("?")[0].rstrip("/") or item.get("title",""))
                    prev=seen.get(ident)
                    if prev and prev[0]!=day: conflicts.append((prev[1],item)); continue
                    if prev: continue
                    seen[ident]=(day,item)
                    if qid=="Q19":
                        if not (start<=day<=anchor): continue
                        text=normalize_fa(str(item.get("title",""))+" "+str(item.get("summary","")))
                        if not any(w in text for w in ("تسهیلات","حساب","سپرده","خدمات دیجیتال","دیجیتال")): continue
                    valid.append((day,item,call,i))
            valid.sort(key=lambda x:(x[0],str(x[1].get("url",""))),reverse=True)
            selected=valid[:5] if qid=="Q18" else valid
            news_filter={"window_start_utc":start.isoformat() if qid=="Q19" else None,"window_end_utc":anchor.isoformat() if qid=="Q19" else None,"total_returned":sum(len(((c.get("structured") or {}).get("data") or {}).get("news",[])) for c in linked if isinstance((c.get("structured") or {}).get("data"),dict)),"unique_selected":len(selected),"selected_count":len(selected),"invalid_date_excluded":len(invalid),"future_date_excluded":len(future),"unverified_date_excluded":len(unverified),"date_conflicts":len(conflicts),"coverage":"returned_items_only_not_site_completeness; not a completeness claim","next_page_token_observed":any(((c.get("structured") or {}).get("data") or {}).get("next_page_token") for c in linked if isinstance((c.get("structured") or {}).get("data"),dict)),"pagination_status":"STOPPED_NO_TOKEN" if not any(((c.get("structured") or {}).get("data") or {}).get("next_page_token") for c in linked if isinstance((c.get("structured") or {}).get("data"),dict)) else "FOLLOWED_ONE_PAGE"}
            for j,(day,item,call,i) in enumerate(selected):
                ws.append({"json_pointer":f"/structured/data/news/{i}","raw_value":str(item.get("title",""))[:300],"value_type":"NEWS_ITEM","call_id":call.get("call_id"),"plan_call_id":call.get("plan_call_id"),"response_sha256":call.get("response_sha256"),"source_url":item.get("source_url"),"destination_url":item.get("url"),"source_sha256":item.get("source_sha256"),"source_binding":"ITEM_EXPLICIT" if item.get("source_url") and item.get("source_sha256") else "RESPONSE_LEVEL_ONLY","freshness":call.get("freshness"),"observed_at":item.get("observed_at") or (call.get("structured") or {}).get("observed_at"),"_text":str(item.get("title",""))+" "+str(item.get("summary",""))})
        needs=[]
        for key in NEEDS.get(qid,[]):
            need_calls,need_ws=_scoped_need(qid,key,linked,ws)
            explicit=_explicit_need_status(qid,key,need_calls,need_ws)
            if explicit:
                status,hits,reason=explicit
                needs.append({"id":key,"status":status,"evidence":[_public_witness(w) for w in hits[:8]],"reason":reason})
                continue
            if key=="structured_amount_field":
                c=next((x for x in linked if isinstance(((x.get("structured") or {}).get("data")),dict) and
                        any(k in ((x.get("structured") or {}).get("data") or {}) for k in ("maximum_amount","amount_statements"))),None)
                data=((c or {}).get("structured") or {}).get("data",{})
                value=data.get("maximum_amount") if isinstance(data,dict) else None
                text_hits=[w for w in (_witnesses(c) if c else []) if re.search(r"\d",w["_text"]) and any(u in normalize_fa(w["_text"]) for u in ("ریال","تومان","میلیارد","میلیون"))]
                field_pointer="/structured/data/maximum_amount"
                ev=[{"json_pointer":field_pointer,"raw_value":value,"value_type":"NULL" if value is None else type(value).__name__.upper(),"call_id":(c or {}).get("call_id"),"plan_call_id":(c or {}).get("plan_call_id"),"response_sha256":(c or {}).get("response_sha256"),"source_url":None,"destination_url":None,"source_sha256":None,"source_binding":"RESPONSE_LEVEL_ONLY","source_bytes_available":False}]
                ev += [_public_witness(w) for w in text_hits[:3]]
                structured_amounts=_amount_candidates(value)
                text_amounts=[n for w in text_hits for n in _amount_candidates(w["_text"])]
                conflict=bool(structured_amounts and text_amounts and set(structured_amounts).isdisjoint(text_amounts))
                status="CONFLICTING" if conflict else ("PARTIAL" if value in (None,"") and text_hits else ("NOT_OBSERVED" if value in (None,"") else "OBSERVED_STRUCTURED"))
                reason=("مقدار ساخت‌یافته و متن با واحد پول صریح ناسازگارند؛ هر دو حفظ شده و هیچ مقدار قطعی انتخاب نشده است." if conflict else
                        "مبلغ در متن دیده می‌شود اما maximum_amount ساخت‌یافته تهی است؛ مقدار متن به فیلد نسبت داده نشده است." if value in (None,"") and text_hits else
                        "وضعیت فیلد ساخت‌یافته و متن جدا ثبت شد.")
                needs.append({"id":key,"status":status,"evidence":ev,"reason":reason})
                continue
            if key=="structured_opening_amount":
                relevant=[byid.get(cid) for cid in ("detail_savings","detail_current_deposit","detail_short_deposit_normal","detail_short_deposit_special","detail_long_deposit") if byid.get(cid)]
                ev=[]; gaps=[]
                for c in relevant:
                    data=((c.get("structured") or {}).get("data",{})); field=data.get("account_minimum_balance") if isinstance(data,dict) else None
                    if field in (None,""):
                        gaps.append(c.get("plan_call_id")); ev.append({"json_pointer":"/structured/data/account_minimum_balance","raw_value":field,"value_type":"NULL","call_id":c.get("call_id"),"plan_call_id":c.get("plan_call_id"),"response_sha256":c.get("response_sha256"),"source_url":None,"destination_url":None,"source_sha256":None,"source_binding":"RESPONSE_LEVEL_ONLY","source_bytes_available":False})
                st="PARTIAL" if gaps else "OBSERVED_STRUCTURED"
                needs.append({"id":key,"status":st,"evidence":ev[:8],"reason":"فیلد مانده/افتتاح خالی است؛ مبلغ افتتاح از متن جداگانه بررسی می‌شود." if gaps else "فیلد ساخت‌یافته مشاهده شده است."})
                continue
            if key=="matrix_3x6":
                cells=[]
                for cid in ("detail_marriage_loan","detail_working_capital","detail_home_repair"):
                    c=byid.get(cid); cw=_witnesses(c) if c else []
                    for axis,terms in (("audience",("حقیقی","حقوقی","اشخاص")),("purpose",("هدف","مصرف","ازدواج","تعمیر")),("amount",("ریال","تومان","مبلغ")),("cost",("کارمزد","هزینه","نرخ")),("documents",("مدرک","مدارک")),("repayment",("بازپرداخت","ماه","سال"))):
                        matches=[w for w in cw if any(normalize_fa(t) in normalize_fa(w["_text"]) for t in terms)]
                        status="OBSERVED_TEXT" if matches else "NOT_OBSERVED"
                        cells.append({"entity_ref":cid,"axis":axis,"status":status,"evidence":[_public_witness(w) for w in matches[:4]],"reason":"شاهد فقط از همان محصول گرفته شده است؛ Q10 جدول مقایسه است و Gold نیست."})
                needs.append({"id":key,"status":"PARTIAL" if any(x["status"]!="OBSERVED_TEXT" for x in cells) else "OBSERVED_TEXT","cells":cells,"reason":"ماتریس مستقل ۳×۶؛ هر خانه فقط از همان محصول."})
                continue
            if key in {"five_unique_news","valid_news_dates"} and qid=="Q18":
                hits=[w for w in ws if w.get("value_type")=="NEWS_ITEM"]
                status="OBSERVED_TEXT" if len(hits)>=5 else "PARTIAL"
                reason=f"از نتایج برگشتی {len(hits)} خبر یکتا/دارای تاریخ انتخاب شد؛ جامعیت کل سایت اثبات نیست."
            elif key in {"news_in_30_day_window","news_topic","news_date","news_url"} and qid=="Q19":
                hits=[w for w in ws if w.get("value_type")=="NEWS_ITEM"]
                status="OBSERVED_TEXT" if hits else "NOT_OBSERVED"
                reason=f"فقط خبرهای موضوع‌دار در پنجرهٔ UTC بررسی شدند؛ انتخاب‌شده: {len(hits)}."
            elif key in {"site_coverage_limit","news_coverage"} and news_filter:
                hits=[]; status="PARTIAL"; reason="پردازش به آیتم‌های برگشتی محدود است؛ جامعیت سایت ادعا نمی‌شود."
            else: status,hits,reason=_need_status(key,need_ws,need_calls)
            # Preserve a specific same-entity conflict instead of choosing one amount.
            current_hits=[w for w in hits if "current_deposit" in (w.get("plan_call_id") or "")]
            current_amounts={w["raw_value"] for w in current_hits if re.search(r"\d",w["raw_value"])}
            if key=="opening_conditions" and len(current_amounts)>1:
                status="CONFLICTING"; hits=current_hits; reason="چند مقدار مشروط برای همان حساب جاری دیده شده؛ هر دو حفظ شده‌اند."
            needs.append({"id":key,"status":status,"evidence":[_public_witness(w) for w in hits[:8]],"reason":reason})
        statuses=[n["status"] for n in needs]
        complete=bool(needs) and all(s in {"OBSERVED_STRUCTURED","OBSERVED_TEXT","OBSERVED_REFERENCE_ONLY","NOT_APPLICABLE"} for s in statuses)
        qstatus="EVIDENCE_COLLECTED" if complete else "PARTIAL_EVIDENCE"
        if mode!="live": qstatus="PARTIAL_EVIDENCE"
        missing=[{"need_id":n["id"],"reason":n["reason"]} for n in needs if n["status"] not in {"OBSERVED_STRUCTURED","OBSERVED_TEXT","OBSERVED_REFERENCE_ONLY","NOT_APPLICABLE"}]
        out.append({"id":qid,"text":q.get("text"),"status":qstatus,"reason":"تمام نیازهای اجباری شاهد مناسب دارند؛ بازبینی معنایی مستقل همچنان لازم است." if complete else "یک یا چند نیاز ناقص/نامشاهد/مشکوک است؛ فهرست نیاز و شاهد در همین رکورد آمده است.","needs":needs,"missing_evidence":missing,"news_filter":news_filter,"call_ids":[c.get("call_id") for c in linked],"answer":None,"score":None,"review_status":"PENDING_REVIEW"})
    return out
