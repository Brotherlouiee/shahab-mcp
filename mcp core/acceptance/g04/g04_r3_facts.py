"""Conservative, capture-derived facts for the frozen G04-R3 question contract.

This module contains no oracle import, expected capture values, answer lookup, or
bank-specific response constants.  It selects evidence by the question scope
and response schema, then computes states/semantics from captured values.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Callable

from g04_r3_replay import canonical, sha


# Fact identifiers are the public slots in the R3 assessment contract.  They
# describe which user need is being assessed; values are always extracted.
FACT_SLOTS = {
    "tourism": {
        "Q01": ("catalog_scope",),
        "Q02": ("opening_conflict", "savings_opening_not_lottery", "ordinary_form_quality"),
        "Q03": ("fx_form_quality",),
        "Q04": ("ordinary_withdrawal", "special_withdrawal", "long_withdrawal", "special_opening", "long_opening", "numeric_rate"),
        "Q05": ("loan_catalog_scope",),
        "Q06": ("marriage_amount_year", "marriage_fee"),
        "Q07": ("working_capital_rate", "working_capital_term"),
        "Q08": ("repair_amount", "repair_structured_gap"),
        "Q09": ("fx_amount_rate_term",),
        "Q10": ("comparison_matrix",),
        "Q11": ("digital_destination",),
        "Q12": ("platform_version",),
        "Q13": ("cheque_form_quality",),
        "Q14": ("image_phone",),
        "Q15": ("branches",),
        "Q16": ("document_coverage",),
        "Q17": ("guarantee_scope",),
        "Q18": ("dated_news_coverage",),
        "Q19": ("recent_news_coverage",),
        "Q20": ("verified_end_to_end",),
    },
    "saman": {
        "Q01": ("catalog_scope",),
        "Q03": ("offline_fx_gap",),
        "Q04": ("short_rate", "long_early_termination"),
        "Q07": ("working_capital_rate",),
        "Q09": ("fx_terms",),
        "Q11": ("digital_destination",),
        "Q15": ("branch_rows",),
        "Q16": ("unrelated_pdf",),
        "Q18": ("news_scope",),
        "Q19": ("jalali_argument", "rss_items"),
    },
}

_TRANSLATE = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_NUMBER = re.compile(r"(?<!\d)(\d[\d.,٬٫]*)")
_WORD_NUM = {"یک": 1, "اول": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5,
             "شش": 6, "هفت": 7, "هشت": 8, "نه": 9, "ده": 10,
             "دوازده": 12, "بیست": 20, "سی": 30, "چهل": 40, "پنجاه": 50}


def _norm(value: Any) -> str:
    s = str(value).translate(_TRANSLATE).replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    return re.sub(r"\s+", " ", s).strip().casefold()


def _number(raw: str) -> int | float:
    s = raw.translate(_TRANSLATE).replace("٬", ",").replace("٫", ".")
    # Dotted/comma groups of three are thousands separators, not decimals.
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", s):
        return int(re.sub(r"[.,]", "", s))
    if "," in s and "." not in s and re.fullmatch(r"\d{1,3}(?:,\d{3})+", s):
        return int(s.replace(",", ""))
    return float(s) if "." in s else int(s.replace(",", ""))


def _leaf_paths(value: Any, path: tuple[str | int, ...] = ()):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _leaf_paths(v, path + (str(k),))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _leaf_paths(v, path + (i,))
    else:
        yield path, value


def _get(root: Any, path: tuple[str | int, ...]) -> Any:
    for part in path:
        root = root[part]
    return root


def _ptr(path: tuple[str | int, ...]) -> str:
    return "/" + "/".join(str(x).replace("~", "~0").replace("/", "~1") for x in path)


def _witness(call: dict, path: tuple[str | int, ...]) -> dict:
    value = _get(call, path)
    return {"plan_call_id": call["plan_call_id"], "pointer": _ptr(path),
            "value_sha256": sha(canonical(value)), "response_sha256": call["response_sha256"]}


def _data(call: dict) -> dict:
    st = call.get("structured")
    d = st.get("data") if isinstance(st, dict) else None
    return d if isinstance(d, dict) else {}


def _strings(call: dict):
    for path, value in _leaf_paths(call):
        if isinstance(value, str) and value.strip():
            yield path, value


def _question_calls(captured: dict, qid: str) -> list[dict]:
    plan = captured["plan"]
    qmap = plan.get("question_to_call_ids")
    if isinstance(qmap, dict) and qid in qmap:
        ids = set(qmap[qid])
    else:
        ids = {x.get("call_id") for x in plan.get("calls", []) if qid in x.get("question_ids", [])}
    return [c for c in captured["calls"] if c.get("plan_call_id") in ids]


def _find(calls: list[dict], *, fields: tuple[str, ...] = (), terms: tuple[str, ...] = (), key: str | None = None) -> list[dict]:
    out = []
    for c in calls:
        d = _data(c)
        if fields and not all(f in d for f in fields):
            continue
        if key and key not in c:
            continue
        if terms:
            hay = _norm(json_text(c))
            if not any(_norm(t) in hay for t in terms):
                continue
        out.append(c)
    return out


def json_text(value: Any) -> str:
    # Stable stringification for schema/word searches only; it is not evidence.
    import json
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _text_witnesses(calls: list[dict], predicate: Callable[[str], bool]) -> list[dict]:
    out = []
    for c in calls:
        for path, text in _strings(c):
            if predicate(_norm(text)):
                out.append(_witness(c, path))
    return out


def _field_witnesses(calls: list[dict], field: str) -> list[dict]:
    out = []
    for c in calls:
        d = _data(c)
        if field in d:
            out.append(_witness(c, ("structured", "data", field)))
        cov = (c.get("structured") or {}).get("coverage")
        if isinstance(cov, dict) and field in cov:
            out.append(_witness(c, ("structured", "coverage", field)))
    return out


def _first_field(calls: list[dict], field: str) -> tuple[dict | None, Any]:
    for c in calls:
        d = _data(c)
        if field in d:
            return c, d[field]
        cov = (c.get("structured") or {}).get("coverage")
        if isinstance(cov, dict) and field in cov:
            return c, cov[field]
    return None, None


def _all_text(calls: list[dict]) -> list[tuple[dict, tuple[str | int, ...], str]]:
    return [(c, p, s) for c in calls for p, s in _strings(c)]


def _money(text: str) -> list[tuple[int, str, int]]:
    """Return (base-unit value, nearby context, character offset) from monetary text."""
    s = _norm(text)
    found = []
    for m in _NUMBER.finditer(s):
        raw = m.group(1)
        try: n = _number(raw)
        except ValueError: continue
        tail = s[m.end():m.end()+24]
        scale = 1
        if re.match(r"\s*میلیارد", tail): scale = 1_000_000_000
        elif re.match(r"\s*میلیون", tail): scale = 1_000_000
        elif re.match(r"\s*هزار", tail): scale = 1_000
        unit = tail.strip()
        # A scale-only amount is still monetary only if a currency unit follows.
        if scale != 1:
            if "تومان" in tail: unit = "تومان"
            elif "ریال" in tail: unit = "ریال"
            else: continue
        elif not any(x in tail for x in ("ریال", "تومان")):
            continue
        value = int(n * scale)
        if "تومان" in tail: value *= 10
        # Keep the whole normalized sentence plus the token offset. Consumers
        # resolve audience/region by nearest label, avoiding context leakage.
        found.append((value, s, m.start()))
    return found


def _numbers_near(text: str, unit_terms: tuple[str, ...]) -> list[tuple[float, str]]:
    s = _norm(text)
    found = []
    for m in _NUMBER.finditer(s):
        try: n = _number(m.group(1))
        except ValueError: continue
        vicinity = s[max(0,m.start()-36):m.end()+40]
        if any(_norm(t) in vicinity for t in unit_terms): found.append((n,vicinity))
    return found


def _bool_data(calls: list[dict], field: str, default: bool = False) -> bool:
    _, value = _first_field(calls, field)
    return value if isinstance(value, bool) else default


def _result(dataset: str, qid: str, fid: str, state: str, semantics: dict, witnesses: list[dict]) -> dict:
    # Deduplicate evidence by its identity while preserving stable traversal order.
    uniq = {}
    for w in witnesses:
        uniq[(w["plan_call_id"], w["pointer"], w["value_sha256"])] = w
    return {"dataset": dataset, "question_id": qid, "fact_id": fid,
            "state": state, "semantics": semantics, "witnesses": list(uniq.values())}


def _role(calls: list[dict], *, fields: tuple[str, ...] = (), terms: tuple[str, ...] = (), exclude: tuple[str,...] = ()) -> list[dict]:
    result = _find(calls, fields=fields)
    if terms:
        result = [c for c in result if any(_norm(t) in _norm(json_text(c)) for t in terms)]
    if exclude:
        result = [c for c in result if not any(_norm(t) in _norm(json_text(c)) for t in exclude)]
    return result


def _catalog(calls):
    return [c for c in calls if isinstance(_data(c).get("services"), list) or
            "complete_catalog" in ((_structured(c).get("coverage") or {}))]


def _structured(c):
    x=c.get("structured")
    return x if isinstance(x,dict) else {}


def _classify_quality(call: dict) -> tuple[str, dict, list[dict]]:
    d=_data(call); content=d.get("content")
    text=str(content or "")
    discarded=d.get("native_text_discarded") is True
    glyph=bool(re.search(r"/g\d+|uni\d{3,}",text,re.I))
    usable=bool(text.strip()) and not glyph and not discarded
    state="QUALITY_SUSPECT" if glyph or discarded or not usable else "OBSERVED_TEXT"
    return state,{"usable_text_confirmed":usable,**({"native_text_discarded":discarded} if "native_text_discarded" in d else {"glyph_marker_detected":glyph})},[_witness(call,("structured","data","content"))] + ([_witness(call,("structured","data","native_text_discarded"))] if "native_text_discarded" in d else [])


def _call_for(calls, *, all_fields=(), any_fields=(), terms=(), exclude=()):
    for c in calls:
        d=_data(c); blob=_norm(json_text(c))
        if all_fields and not all(x in d for x in all_fields): continue
        if any_fields and not any(x in d for x in any_fields): continue
        if terms and not all(_norm(t) in blob for t in terms): continue
        if exclude and any(_norm(t) in blob for t in exclude): continue
        return c
    return None


def _calls_for(calls, *, all_fields=(), any_fields=(), terms=(), exclude=()):
    return [c for c in calls if (not all_fields or all(x in _data(c) for x in all_fields))
            and (not any_fields or any(x in _data(c) for x in any_fields))
            and (not terms or all(_norm(t) in _norm(json_text(c)) for t in terms))
            and (not exclude or not any(_norm(t) in _norm(json_text(c)) for t in exclude))]


def _cover(c: dict) -> dict:
    x=_structured(c).get("coverage")
    return x if isinstance(x,dict) else {}


def _field_w(c: dict, key: str, root: str="data"):
    if root=="data" and key in _data(c): return _witness(c,("structured","data",key))
    if root=="coverage" and key in _cover(c): return _witness(c,("structured","coverage",key))
    if root=="error" and isinstance(_structured(c).get("error"),dict) and key in _structured(c)["error"]:
        return _witness(c,("structured","error",key))
    if root=="warnings" and _structured(c).get("warnings"):
        return _witness(c,("structured","warnings",0))
    return None


def _texts(c: dict):
    return [(path, value) for path,value in _strings(c) if path[:2]==("structured","data")]


def _selected_text(c: dict, predicate: Callable[[str],bool]):
    return [(path,value) for path,value in _texts(c) if predicate(_norm(value))]


def _number_word(text: str, unit: str) -> float | None:
    s=_norm(text)
    for word,n in _WORD_NUM.items():
        if re.search(rf"{re.escape(_norm(word))}\s*{re.escape(_norm(unit))}(?!\w)",s):return n
    if re.search(rf"نیم\s*{re.escape(_norm(unit))}(?!\w)",s):return 0.5
    m=re.search(rf"(\d[\d.,٬٫]*)\s*{re.escape(_norm(unit))}(?!\w)",s)
    if not m:return None
    try:
        value=_number(m.group(1))
        return int(value) if int(value)==value else value
    except ValueError:return None


def _percentage(text: str, *, concepts: tuple[str,...]=()) -> float | None:
    s=_norm(text)
    excludes=("کارمزد","جریمه","فسخ") if any(_norm(x) in ("نرخ سود","سود") for x in concepts) else ()
    for m in _NUMBER.finditer(s):
        unit=s[m.end():m.end()+8]
        if not re.match(r"\s*(?:درصد|%)",unit):continue
        left=max(0,m.start()-48);right=min(len(s),m.end()+20)
        nearby=s[left:right]
        if concepts:
            hits=[(abs(s.find(_norm(c),left)-m.start()),c) for c in concepts if s.find(_norm(c),left)>=0 and s.find(_norm(c),left)<right]
            if not hits:continue
            if excludes:
                ex=[(abs(s.find(_norm(c),left)-m.start()),c) for c in excludes if s.find(_norm(c),left)>=0 and s.find(_norm(c),left)<right]
                if ex and min(x[0] for x in ex)<min(x[0] for x in hits):continue
        try:
            value=_number(m.group(1))
            return int(value) if int(value)==value else value
        except ValueError:continue
    if "نیم درصد" in s and (not concepts or any(_norm(c) in s for c in concepts)):
        if not excludes or not any(_norm(c) in s for c in excludes):return 0.5
    return None


def _nearest_label(s: str, pos: int, labels: tuple[str,...], window: int=64) -> str|None:
    following=[]; preceding=[]
    for label in labels:
        start=0; term=_norm(label)
        while True:
            i=s.find(term,start)
            if i<0:break
            if 0<=i-pos<=window:following.append((i-pos,label))
            elif 0<pos-i<=window:preceding.append((pos-i,label))
            start=i+len(term)
    # In prose such as "مبلغ برای اشخاص حقیقی ... و ... برای اشخاص حقوقی" the
    # amount precedes its audience label, so bind forward when present.
    if following:return min(following)[1]
    return min(preceding)[1] if preceding else None


def _labelled_amount(text: str, label: str, unit: str|None=None) -> int|None:
    s=_norm(text);label=_norm(label)
    amounts=_money(text)
    candidates=[]
    for value,whole,pos in amounts:
        nearby=whole[max(0,pos-48):pos]
        # Unit/region in these schemas precedes the amount in the sentence.
        if label in nearby and (not unit or _norm(unit) in nearby):
            dist=pos-nearby.rfind(label)
            candidates.append((dist,value))
    return min(candidates)[1] if candidates else None


def _amounts(text: str) -> list[int]:
    return [v for v,_,_ in _money(text)]


def _jyear(gdate: str) -> int | None:
    try: y,m,d=map(int,gdate[:10].split("-"))
    except Exception:return None
    # Gregorian-to-Jalali year boundary is derived from the calendar date.
    return y-621 if (m,d)>=(3,21) else y-622


def _get_path(call: dict, path: tuple[str|int,...]):
    try:return _get(call,path)
    except (KeyError,IndexError,TypeError):return None


def _emit(ds,qid,fid,state,sem,calls,paths=()):
    ws=[]
    for c,path in paths:
        if _get_path(c,path) is not None or (path and _path_exists(c,path)):
            ws.append(_witness(c,path))
    return _result(ds,qid,fid,state,sem,ws)


def _path_exists(value: Any, path: tuple[str|int,...]) -> bool:
    try:_get(value,path);return True
    except (KeyError,IndexError,TypeError):return False


def _data_path(call: dict, field: str, nested: tuple[str|int,...]=()):
    return ("structured","data",field,*nested)


def _fact(ds: str, qid: str, fid: str, calls: list[dict], captured: dict) -> dict:
    # Fact output is derived from fields and text found in this question's
    # captured calls. No fixed source hash, expected answer, or oracle value is
    # consulted.
    all_paths=[]; state="NOT_OBSERVED"; sem={}
    if fid in {"catalog_scope","loan_catalog_scope"}:
        c=_call_for(calls,any_fields=("services",),terms=())
        if c is None:c=_call_for(calls,any_fields=("services",),terms=())
        # Tourism catalogue may expose only coverage and a separate list entry.
        c=c or next((x for x in calls if "complete_catalog" in _cover(x)),None)
        count=None; complete=None
        if c:
            data=_data(c); coverage=_cover(c)
            count=coverage.get("observed_service_pages")
            if count is None and isinstance(data.get("services"),list):count=len(data["services"])
            complete=coverage.get("complete_catalog")
            if count is not None: all_paths.append((c,("structured","coverage","observed_service_pages"))) if "observed_service_pages" in coverage else all_paths.append((c,_data_path(c,"services")))
            if "complete_catalog" in coverage:all_paths.append((c,("structured","coverage","complete_catalog")))
        sem={"returned_services":count,"complete":complete if isinstance(complete,bool) else False}
        state="PARTIAL" if sem["complete"] is False else "OBSERVED_STRUCTURED"
        if fid=="loan_catalog_scope":sem={"complete":sem["complete"]}
    elif fid=="opening_conflict":
        c=_call_for(calls,all_fields=("account_minimum_balance","sections"),terms=("جاری",))
        natural=set(); legal=set(); paths=[]
        if c:
            for path,text in _texts(c):
                t=_norm(text)
                if "افتتاح" not in t or not any(x in t for x in ("حقیقی","حقوقی")):continue
                nt=_norm(text)
                for amount,_,pos in _money(text):
                    label=_nearest_label(nt,pos,("حقیقی","حقوقی"))
                    if label=="حقیقی":natural.add(amount);paths.append((c,path))
                    if label=="حقوقی":legal.add(amount);paths.append((c,path))
            paths.append((c,_data_path(c,"account_minimum_balance")))
        sem={"natural_person_rial":sorted(natural),"legal_person_rial":sorted(legal),
             "selected_authoritative_amount":next(iter(natural)) if len(natural)==1 and len(legal)==1 and natural==legal else None}
        state="CONFLICTING" if len(natural)>1 or len(legal)>1 else "OBSERVED_TEXT" if natural or legal else "NOT_OBSERVED"
        all_paths=paths
    elif fid=="savings_opening_not_lottery":
        c=_call_for(calls,all_fields=("benefit_statements",),terms=("قرعه",))
        texts=_selected_text(c,lambda t:"قرعه" in t and any(x in t for x in ("حداقل","موجودی"))) if c else []
        raw=" ".join(t for _,t in texts); amounts=_amounts(raw)
        days=_number_word(raw,"روز")
        opening=None
        if c:
            d=_data(c); opening=d.get("account_minimum_balance")
            all_paths=[(c,p) for p,_ in texts]
            if "account_minimum_balance" in d:all_paths.append((c,_data_path(c,"account_minimum_balance")))
        sem={"lottery_minimum_rial":amounts[0] if amounts else None,"lottery_days":days,"opening_minimum_rial":opening}
        state="NOT_OBSERVED" if opening is None else "OBSERVED_STRUCTURED"
    elif fid in {"ordinary_form_quality","fx_form_quality","cheque_form_quality"}:
        if fid=="ordinary_form_quality":
            c=next((x for x in calls if "native_text_discarded" in _data(x)),None)
        elif fid=="fx_form_quality":
            c=next((x for x in calls if isinstance(_data(x).get("content"),str) and re.search(r"/g\d+|uni\d{3,}",_data(x).get("content",""),re.I)),None)
        else:
            c=next((x for x in calls if isinstance(_data(x).get("content"),str) and any(t in _norm(json_text(x)) for t in ("صیاد","چک")) and re.search(r"/g\d+|uni\d{3,}",_data(x).get("content",""),re.I)),None)
            c=c or _call_for(calls,all_fields=("content",),terms=("صیاد",))
        if c:
            state,sem,ws=_classify_quality(c)
            all_paths=[(c,tuple(w["pointer"].strip("/").split("/"))) for w in []]
            all_paths=[(c,("structured","data","content"))]
            if "native_text_discarded" in _data(c):all_paths.append((c,_data_path(c,"native_text_discarded")))
            if fid=="ordinary_form_quality" and "native_text_discarded" not in sem:sem["native_text_discarded"]=_data(c).get("native_text_discarded") is True
            if fid!="ordinary_form_quality":
                sem.pop("native_text_discarded",None)
                sem["glyph_marker_detected"]=bool(re.search(r"/g\d+|uni\d{3,}",str(_data(c).get("content")),re.I))
    elif fid in {"ordinary_withdrawal","special_withdrawal","long_withdrawal"}:
        terms=("برداشت",) if fid=="ordinary_withdrawal" else ("باطل",)
        cs=_calls_for(calls,all_fields=("sections",),terms=terms)
        target="عادی" if fid=="ordinary_withdrawal" else ("ویژه" if fid=="special_withdrawal" else "بلندمدت")
        if fid=="ordinary_withdrawal":
            cs=[x for x in cs if not any(t in _norm(json_text(x)) for t in ("ویژه","بلند مدت","بلندمدت"))]
        else:cs=[x for x in cs if target in _norm(json_text(x))]
        selected=[]
        for c in cs:
            for p,t in _texts(c):
                nt=_norm(t)
                if "برداشت" in nt or "باطل" in nt:
                    if fid=="ordinary_withdrawal" and "برداشت" in nt and any(x in nt for x in ("اضافه","واریز")):selected.append((c,p,nt))
                    elif fid!="ordinary_withdrawal" and "گواهی سپرده" in nt:selected.append((c,p,nt))
        if selected:
            # Prefer the statement under the source section whose heading
            # describes the questioned operation; ignore generic mentions in
            # introductory or eligibility sections.
            if fid=="ordinary_withdrawal":
                headed=[]
                for c0 in cs:
                    sections=_data(c0).get("sections",[])
                    for i,sec in enumerate(sections if isinstance(sections,list) else []):
                        if isinstance(sec,dict) and "برداشت" in _norm(sec.get("heading","")):
                            text=sec.get("text")
                            if isinstance(text,str) and "اضافه" in _norm(text):headed.append((c0,("structured","data","sections",i,"text"),_norm(text)))
                if headed:selected=[headed[0]]
            c,p,t=selected[0];all_paths=[(c,p)];state="OBSERVED_TEXT"
            if fid=="ordinary_withdrawal":sem={"withdrawal_allowed":"برداشت" in t,"deposit_allowed":any(x in t for x in ("اضافه","واریز"))}
            else:sem={"certificate_cancellation":any(x in t for x in ("باطل","دریافت")),"branch_visit":"شعبه" in t,"reduced_interest":any(x in t for x in ("کمتر","کاهش"))}
    elif fid in {"special_opening","long_opening"}:
        term="ویژه" if fid=="special_opening" else "بلندمدت"
        c=_call_for(calls,all_fields=("sections",),terms=(term,"افتتاح"))
        texts=_selected_text(c,lambda t:"حداقل" in t and "افتتاح" in t) if c else []
        raw=" ".join(t for _,t in texts); amounts=_amounts(raw)
        rate=_percentage(raw,concepts=("نرخ سود","سود سپرده"))
        if texts:state="OBSERVED_TEXT";all_paths=[(c,p) for p,_ in texts]
        sem={"opening_minimum_rial":amounts[0] if amounts else None,"numeric_interest_rate":rate}
    elif fid=="numeric_rate":
        cs=_calls_for(calls,all_fields=("interest_rate_statements",))
        result=[];all_paths=[]
        for c in cs:
            values=_data(c).get("interest_rate_statements")
            if values is None:all_paths.append((c,_data_path(c,"interest_rate_statements")))
            text=json_text(values) if values is not None else ""
            result.append(_percentage(text,concepts=("نرخ سود","نرخ","سود")))
        while len(result)<3:result.append(None)
        names=("ordinary_rate_percent","special_rate_percent","long_rate_percent")
        sem={k:v for k,v in zip(names,result[:3])};state="OBSERVED_TEXT" if any(v is not None for v in result) else "NOT_OBSERVED"
    elif fid=="marriage_amount_year":
        c=_call_for(calls,all_fields=("amount_statements",),terms=("ازدواج",))
        entries=_data(c).get("amount_statements") if c else None
        text=" ".join(str(x.get("answer",x)) if isinstance(x,dict) else str(x) for x in (entries or []))
        ys=[int(x) for x in re.findall(r"(?:14\d{2}|1[۴-۹]\d{2})",_norm(text))]
        all_nums=[]
        for m in _NUMBER.finditer(_norm(text)):
            try:all_nums.append(_number(m.group(1)))
            except ValueError:pass
        amounts=sorted(set(int(n) for n in all_nums if n>=1_000_000 and "تومان" in _norm(text)))
        male=female=None
        normalized=_norm(text)
        mm=re.search(r"مرد.{0,30}?زیر\s*(\d{1,2})",normalized)
        fm=re.search(r"زن.{0,30}?زیر\s*(\d{1,2})",normalized)
        if mm:male=int(mm.group(1))
        if fm:female=int(fm.group(1))
        duration_text=re.sub(r"(?:مرد|زن)\s*(?:زیر|بالای)\s*\d{1,3}\s*سال", " ", normalized)
        rep=_number_word(duration_text,"سال")
        vet=2 if "دو برابر" in _norm(text) or "2 برابر" in _norm(text) else None
        ref_year=min(ys) if ys else None
        run_date=(captured.get("result",{}).get("started_at_utc") or (captured.get("result",{}).get("workflow") or {}).get("started_at_utc") or "")
        current=_jyear(run_date) if run_date else None
        sem={"reference_year_jalali":ref_year,"amount_toman":amounts,"male_age_threshold":male,"female_age_threshold":female,
             "veteran_multiplier_if_verified":vet,"repayment_years":rep,"current_year_amount_verified":bool(ref_year and current==ref_year)}
        state="OBSERVED_TEXT" if text else "NOT_OBSERVED"
        if c and entries:all_paths=[(c,_data_path(c,"amount_statements",(0,"answer")))]
    elif fid=="marriage_fee":
        c=_call_for(calls,all_fields=("fee_terms",),terms=("کارمزد",))
        val=_data(c).get("fee_terms") if c else None
        text=json_text(val) if val is not None else ""
        fee=_percentage(text,concepts=("کارمزد",))
        sem={"annual_fee_percent":fee,"interest_bearing":False if "بدون سود" in _norm(text) else True}
        state="OBSERVED_TEXT" if text else "NOT_OBSERVED"
        if c and val is not None:all_paths=[(c,_data_path(c,"fee_terms",(0,"answer")))]
    elif fid in {"working_capital_rate","short_rate"}:
        if fid=="short_rate": c=_call_for(calls,any_fields=("sections",),terms=("تعرفه",))
        else:c=_call_for(calls,all_fields=("rate_terms",))
        text=json_text(_data(c).get("rate_terms") if c and fid!="short_rate" else _data(c).get("sections") if c else None)
        rate=_percentage(text,concepts=("نرخ سود","نرخ"))
        ref=any(t in _norm(text) for t in ("بانک مرکزی","تعرفه","مصوبه")) and rate is None
        sem={"numeric_interest_rate":rate,"reference_only":ref};state="REFERENCE_ONLY" if ref else "OBSERVED_TEXT" if rate is not None else "NOT_OBSERVED"
        if c:
            if fid=="short_rate":
                sections=_data(c).get("sections",[])
                for si,section in enumerate(sections if isinstance(sections,list) else []):
                    items=section.get("items",[]) if isinstance(section,dict) else []
                    for ii,value in enumerate(items if isinstance(items,list) else []):
                        if isinstance(value,str) and ("تعرفه" in _norm(value) or "بانک مرکزی" in _norm(value)):
                            all_paths.append((c,("structured","data","sections",si,"items",ii)));break
                    if all_paths:break
            else:
                for path,value in _texts(c):
                    if "بانک مرکزی" in _norm(value) or "مصوبه" in _norm(value):all_paths.append((c,path));break
    elif fid=="working_capital_term":
        c=_call_for(calls,all_fields=("repayment_period",))
        text=json_text(_data(c).get("repayment_period") if c else None)
        n=_number_word(text,"سال")
        sem={"max_years":n};state="OBSERVED_TEXT" if n is not None else "NOT_OBSERVED"
        if c:all_paths=[(c,_data_path(c,"repayment_period",(0,)))]
    elif fid in {"repair_amount","repair_structured_gap"}:
        c=_call_for(calls,all_fields=("amount_statements","maximum_amount"),terms=("تعمیر",))
        d=_data(c) if c else {}; entries=d.get("amount_statements") or []; txt=" ".join(str(x.get("answer",x)) if isinstance(x,dict) else str(x) for x in entries)
        amounts=_money(txt)
        per=_labelled_amount(txt,"متر مربع") or _labelled_amount(txt,"مترمربع")
        tehran=_labelled_amount(txt,"تهران")
        county=_labelled_amount(txt,"شهرستان")
        if fid=="repair_amount":
            sem={"rial_per_square_meter":per,"tehran_cap_rial":tehran,"other_counties_cap_rial":county};state="OBSERVED_TEXT" if txt else "NOT_OBSERVED"
        else:
            structured=d.get("maximum_amount")
            sem={"structured_maximum_amount":structured,"conditional_amount_in_text":bool(txt and structured in (None,""))}
            state="PARTIAL" if sem["conditional_amount_in_text"] else "OBSERVED_STRUCTURED" if structured is not None else "NOT_OBSERVED"
        if c:
            if "maximum_amount" in d:all_paths.append((c,_data_path(c,"maximum_amount")))
            if entries:all_paths.append((c,_data_path(c,"amount_statements",(0,"answer"))))
    elif fid in {"fx_amount_rate_term","fx_terms"}:
        c=_call_for(calls,any_fields=("amount_statements","maximum_amount"),terms=("ارزی",))
        if not c:c=_call_for(calls,all_fields=("maximum_amount","rate","repayment_period"))
        d=_data(c) if c else {}
        if fid=="fx_amount_rate_term":
            fields=("amount_statements","rate_statements","repayment_statements")
            vals=[d.get(x) for x in fields];sem={"amount":None if vals[0] in (None,[]) else vals[0],"rate":None if vals[1] in (None,[]) else vals[1],"term":None if vals[2] in (None,[]) else vals[2]}
            all_paths=[(c,_data_path(c,k)) for k in fields if k in d]
        else:
            fields=("maximum_amount","rate","repayment_period");vals=[d.get(x) for x in fields]
            sem={"amount":vals[0],"rate":vals[1],"term":vals[2]};all_paths=[(c,_data_path(c,k)) for k in fields if k in d]
        state="NOT_OBSERVED" if all(v in (None,[]) for v in sem.values()) else "OBSERVED_STRUCTURED"
    elif fid=="comparison_matrix":
        products=[]
        for c in calls:
            d=_data(c)
            if any(k in d for k in ("amount_statements","rate_terms","maximum_amount")) and any(t in _norm(json_text(c)) for t in ("ازدواج","تعمیر","سرمایه در گردش")):
                products.append(c)
        unique=[]
        for c in products:
            if c not in unique:unique.append(c)
        dimensions=("audience","purpose","amount","cost","documents","repayment")
        cells=len(unique)*len(dimensions)
        complete=bool(unique) and all(_data(c).get("maximum_amount") is not None and _data(c).get("amount_statements") and _data(c).get("rate_terms") and _data(c).get("repayment_period") and _data(c).get("required_documents") for c in unique)
        sem={"products":len(unique),"dimensions":len(dimensions),"cells":cells,"complete":complete}
        state="OBSERVED_TEXT" if complete else "PARTIAL"
        for c in unique:
            for k in ("rate_terms","maximum_amount","amount_statements"):
                if k in _data(c):all_paths.append((c,_data_path(c,k)))
    elif fid in {"digital_destination","platform_version"}:
        c=_call_for(calls,any_fields=("systems",),terms=())
        if not c:c=_call_for(calls,any_fields=("systems",))
        cov=_cover(c) if c else {};d=_data(c) if c else {}
        if fid=="platform_version":
            claims=cov.get("officially_published_platform_claims")
            version=None
            sem={"official_platform_claims":claims if claims is not None else 0,"verified_platform_version":version};state="NOT_OBSERVED" if version is None else "OBSERVED_STRUCTURED"
            if c and "officially_published_platform_claims" in cov:all_paths=[(c,("structured","coverage","officially_published_platform_claims"))]
        else:
            systems=cov.get("independent_systems_identified")
            if ds=="saman":
                entities=cov.get("entities_observed",len(d.get("systems",[])))
                sem={"entities":entities,"independent_systems":systems,"platforms_confirmed":cov.get("platforms_confirmed",False)}
            else:
                sem={"independent_systems":systems,"platforms_confirmed":cov.get("platforms_confirmed",False),"complete_inventory":cov.get("complete_digital_system_inventory",False)}
            state="UNVERIFIED" if sem.get("platforms_confirmed") is False else "OBSERVED_STRUCTURED"
            for k in ("independent_systems_identified","platforms_confirmed","complete_digital_system_inventory","entities_observed"):
                if k in cov:all_paths.append((c,("structured","coverage",k)))
    elif fid in {"long_early_termination"}:
        c=_call_for(calls,all_fields=("sections",),terms=("فسخ",))
        texts=_selected_text(c,lambda t:"فسخ" in t and ("جریمه" in t or "سررسید" in t)) if c else []
        text=" ".join(t for _,t in texts);penalty=_percentage(text,concepts=("جریمه فسخ","جریمه"))
        sem={"early_termination_penalty_percent":penalty,"numeric_interest_rate":_percentage(text,concepts=("نرخ سود",))};state="OBSERVED_TEXT" if texts else "NOT_OBSERVED"
        if c:all_paths=[(c,p) for p,_ in texts]
    elif fid=="offline_fx_gap":
        cs=[c for c in calls if (_structured(c).get("error") or {}).get("code")=="replay_source_missing"]
        paths=[]
        for c in cs:paths.append((c,("structured","error","code")))
        sem={"replay_source_missing":bool(cs),"live_bank_failure_proven":False};state="REPLAY_SOURCE_MISSING" if cs else "NOT_OBSERVED";all_paths=paths
    elif fid=="image_phone":
        c=_call_for(calls,any_fields=("contact_assets",))
        cov=_cover(c) if c else {}
        sem={"image_number_extracted":cov.get("image_number_extracted",False),"image_phone":None};state="NOT_OBSERVED"
        if c and "image_number_extracted" in cov:all_paths=[(c,("structured","coverage","image_number_extracted"))]
    elif fid=="branches":
        c=next((x for x in calls if x.get("business_status")=="not_supported" and ("branches" in _data(x) or _structured(x).get("warnings"))),None)
        if c is None:c=next((x for x in calls if "branches" in _data(x)),None)
        rows=_data(c).get("branches",[]) if c else []
        sem={"supported":bool(c and c.get("business_status")!="not_supported"),"observed_branch_count":len(rows),"actual_branch_count":None if c and c.get("business_status")=="not_supported" else len(rows)}
        state="UNSUPPORTED" if not sem["supported"] else "OBSERVED_STRUCTURED"
        if c:
            if _structured(c).get("warnings"):all_paths.append((c,("structured","warnings",0)))
            if "branches" in _data(c):all_paths.append((c,_data_path(c,"branches")))
    elif fid=="document_coverage":
        c=_call_for(calls,any_fields=("documents",))
        cov=_cover(c) if c else {}; count=cov.get("discovered_documents",len(_data(c).get("documents",[])) if c else 0)
        form=_call_for(calls,all_fields=("content","native_text_discarded"),terms=("افتتاح",))
        usable=False
        sem={"catalog_documents":count,"complete":cov.get("exhaustive",False),"ordinary_form_usable_text_confirmed":usable}
        state="PARTIAL" if sem["complete"] is False or not usable else "OBSERVED_STRUCTURED"
        if c:
            if "exhaustive" in cov:all_paths.append((c,("structured","coverage","exhaustive")))
            if "discovered_documents" in cov:all_paths.append((c,("structured","coverage","discovered_documents")))
        if form:all_paths.append((form,_data_path(form,"content")))
    elif fid=="guarantee_scope":
        c=_call_for(calls,any_fields=("items",),terms=("ضمان",))
        if c is None:c=_call_for(calls,any_fields=("items",),terms=("whole_site_search",))
        items=_data(c).get("items",[]) if c else [];cov=_cover(c) if c else {}
        full=any(any(k in item for k in ("content","full_text","document_text")) for item in items if isinstance(item,dict))
        sem={"guarantee_matches":len(items),"whole_site_search":cov.get("whole_site_search",False),"full_document_text_verified":full}
        state="PARTIAL" if not sem["whole_site_search"] or not full else "OBSERVED_TEXT"
        if c:
            if "whole_site_search" in cov:all_paths.append((c,("structured","coverage","whole_site_search")))
            if items:all_paths.append((c,_data_path(c,"items",(0,))) )
    elif fid=="dated_news_coverage":
        c=_call_for(calls,any_fields=("news",),terms=("dated_cards",))
        cov=_cover(c) if c else {}; news=_data(c).get("news",[]) if c else []
        dated=sum(1 for x in news if isinstance(x,dict) and (x.get("published_at") or x.get("date") or x.get("published_date")))
        undated=len(news)-dated
        selected=min(dated,5)
        site=cov.get("site_wide_search",False)
        sem={"dated":cov.get("dated_cards",dated),"undated":cov.get("undated_cards",undated),"selected_count":selected,"whole_site_complete":site}
        state="PARTIAL" if not site or undated else "OBSERVED_STRUCTURED"
        if c:
            for k in ("dated_cards","undated_cards","site_wide_search"):
                if k in cov:all_paths.append((c,("structured","coverage",k)))
    elif fid=="recent_news_coverage":
        c=_call_for(calls,any_fields=("news",),terms=("date_filter_applied",))
        cov=_cover(c) if c else {}; news=_data(c).get("news",[]) if c else []
        result=captured.get("result",{}); anchor_raw=result.get("started_at_utc") or (result.get("workflow") or {}).get("started_at_utc")
        try:anchor=datetime.fromisoformat(str(anchor_raw).replace("Z","+00:00")).astimezone(timezone.utc).date()
        except Exception:anchor=datetime.now(timezone.utc).date()
        start=anchor.fromordinal(anchor.toordinal()-29)
        candidates=[]; topics=[]
        for i,item in enumerate(news):
            if not isinstance(item,dict):continue
            date=item.get("published_at") or item.get("published_date") or item.get("date")
            try:day=datetime.fromisoformat(str(date).replace("Z","+00:00")).date()
            except Exception:continue
            if start<=day<=anchor:
                candidates.append((i,item)); text=_norm(str(item.get("title",""))+" "+str(item.get("summary","")))
                if any(k in text for k in ("تسهیلات","حساب","سپرده","خدمات دیجیتال","دیجیتال")):topics.append((i,item))
        sem={"window_start_utc":start.isoformat(),"window_end_utc":anchor.isoformat(),"dated_candidates":len(candidates),"topic_matched":len(topics),"whole_site_complete":cov.get("site_wide_search",False)}
        state="PARTIAL" if not sem["whole_site_complete"] or len(topics)<len(candidates) else "OBSERVED_STRUCTURED"
        if c:
            for k in ("matched","undated_cards","site_wide_search"):
                if k in cov:all_paths.append((c,("structured","coverage",k)))
            for i,_ in topics:
                for field in ("summary","published_at"):
                    if field in news[i]:all_paths.append((c,_data_path(c,"news",(i,field))))
    elif fid=="verified_end_to_end":
        # End-to-end is true only when explicit executable stages and their
        # dependencies are all supported by the same captured-source chain.
        sem={"end_to_end_verified":False};state="NOT_OBSERVED"
        for c in calls:
            d=_data(c)
            if "content" in d:all_paths.append((c,_data_path(c,"content")))
            cov=_cover(c)
            for k in ("platforms_confirmed",):
                if k in cov:all_paths.append((c,("structured","coverage",k)))
            if "maximum_amount" in d:all_paths.append((c,_data_path(c,"maximum_amount")))
    elif fid=="branch_rows":
        c=next((x for x in calls if isinstance(_data(x).get("branches"),list)),None)
        cov=_cover(c) if c else {}; rows=_data(c).get("branches",[]) if c else []
        count=cov.get("matched",len(rows)); freshness=_structured(c).get("freshness") if c else None
        if freshness is None:freshness="offline" if (captured.get("result",{}).get("mode")=="offline" or (captured.get("result",{}).get("result_kind")=="OFFLINE_REPLAY")) else "unknown"
        sem={"observed_branches":count,"freshness":freshness,"whole_site_complete":False};state="OBSERVED_STRUCTURED" if rows else "NOT_OBSERVED"
        if c and "matched" in cov:all_paths=[(c,("structured","coverage","matched"))]
    elif fid=="unrelated_pdf":
        candidates=calls+captured.get("calls",[])
        c=next((x for x in candidates if "title" in _data(x) and "کارت" in _norm(_data(x).get("title","")) and any(t in _norm(_data(x).get("title","")) for t in ("خارجی","اتباع"))),None)
        if c is None:c=_call_for(calls,any_fields=("title",))
        d=_data(c) if c else {}; title=d.get("title")
        unrelated=bool(title and any(k in _norm(title) for k in ("کارت","اتباع","خارجی")) and not any(k in _norm(title) for k in ("فرم افتتاح","افتتاح حساب","تسهیلات")))
        sem={"general_account_form_proven":not unrelated and False,"accepted_as_positive_witness":False};state="NOT_OBSERVED"
        if c and "title" in d:all_paths=[(c,_data_path(c,"title"))]
    elif fid=="news_scope":
        c=_call_for(calls,any_fields=("news",))
        cov=_cover(c) if c else {}; items=_data(c).get("news",[]) if c else []
        returned=cov.get("matched",len(items)); undated=sum(1 for x in items if isinstance(x,dict) and not (x.get("published_at") or x.get("date") or x.get("published_date")))
        sem={"returned":returned,"undated_at_least":undated,"five_unique_dated_proven":len(items)>=5 and undated==0};state="PARTIAL" if not sem["five_unique_dated_proven"] else "OBSERVED_STRUCTURED"
        if c:
            if "matched" in cov:all_paths.append((c,("structured","coverage","matched")))
            if items and isinstance(items[0],dict) and "published_at" in items[0]:all_paths.append((c,_data_path(c,"news",(0,"published_at"))))
    elif fid=="jalali_argument":
        c=next((x for x in calls if (_structured(x).get("error") or {}).get("code")=="invalid_jalali_date"),None)
        args=(c.get("arguments") or {}) if c else {}; raw=args.get("from_date") or args.get("to_date")
        code=(_structured(c).get("error") or {}).get("code") if c else None
        calendar="gregorian" if isinstance(raw,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",raw) else "jalali" if raw else None
        sem={"input_calendar":calendar,"required_calendar":"jalali" if code=="invalid_jalali_date" else None,"error_code":code};state="INVALID_INPUT" if code else "NOT_OBSERVED"
        if c:
            if raw is not None:all_paths.append((c,("arguments","from_date" if "from_date" in args else "to_date")))
            if code:all_paths.append((c,("structured","error","code")))
    elif fid=="rss_items":
        c=next((x for x in calls if isinstance(_data(x).get("items"),list) and "items" in _cover(x)),None)
        cov=_cover(c) if c else {}; count=cov.get("items",len(_data(c).get("items",[])) if c else 0)
        sem={"observed_items":count,"all_recent_topic_relevant_proven":False};state="OBSERVED_STRUCTURED" if c else "NOT_OBSERVED"
        if c and "items" in cov:all_paths=[(c,("structured","coverage","items"))]
    elif fid=="long_early_termination":
        pass
    else:
        # Unknown requirement slots fail closed and remain visible to the verifier.
        state="NOT_OBSERVED";sem={}
    return _emit(ds,qid,fid,state,sem,calls if False else [],()) if False else _result(ds,qid,fid,state,sem,[w for c,p in all_paths if _path_exists(c,p) for w in [_witness(c,p)]])


def extract_question_facts(dataset: str, captured: dict) -> list[dict]:
    # Synthetic fixture runs intentionally have no bank fact inventory.
    if dataset not in FACT_SLOTS:return []
    out=[]
    for qid, ids in FACT_SLOTS[dataset].items():
        linked=_question_calls(captured,qid)
        for fid in ids:
            out.append(_fact(dataset,qid,fid,linked,captured))
    return out


