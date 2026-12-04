"""Deterministic, fail-closed semantic selection for the Tourism 20Q runner."""
from __future__ import annotations
import re
from typing import Any

class SelectionError(ValueError): pass
class AmbiguousSelection(SelectionError): pass


def norm(value: Any) -> str:
    s=str(value or '').translate(str.maketrans({'ي':'ی','ك':'ک','ۀ':'ه','ة':'ه','ؤ':'و','إ':'ا','أ':'ا'}))
    s=re.sub(r'[\u064b-\u065f\u0670\u200c\u200f\u200e]+',' ',s)
    return re.sub(r'\s+',' ',s).strip().casefold()


def get_path(value: Any, path: str) -> Any:
    cur=value
    for part in path.split('.') if path else []:
        if isinstance(cur,dict) and part in cur: cur=cur[part]
        elif isinstance(cur,list) and part.isdecimal() and int(part)<len(cur): cur=cur[int(part)]
        else: raise SelectionError(f'missing_path:{path}')
    return cur

def entity_title(item: dict) -> str:
    fields=('title','name','question','label','page_title','service_title','document_title','feed_title','system_name','service_name')
    return norm(' '.join(str(item.get(k) or '') for k in fields))


def select(items: Any, spec: dict) -> tuple[dict,dict]:
    """Return unique best candidate and auditable selection trace; never uses input order as evidence."""
    if not isinstance(items,list): raise SelectionError('collection_not_list')
    if not isinstance(spec,dict): raise SelectionError('selector_not_object')
    eligible=[]; rejected=[]
    terms=[norm(t) for t in spec.get('title_terms_any',[]) if norm(t)]
    required=[norm(t) for t in spec.get('title_terms_all',[]) if norm(t)]
    for idx,item in enumerate(items):
        if not isinstance(item,dict): rejected.append({'index':idx,'reason':'item_not_object'}); continue
        reasons=[]
        if spec.get('bank_id') and item.get('bank_id')!=spec['bank_id']: reasons.append('bank_mismatch')
        if spec.get('category_key') and spec['category_key'] not in (item.get('category_keys') or [item.get('category_key')]): reasons.append('category_mismatch')
        if spec.get('entity_type')=='category' and item.get('category_key')!=spec.get('category_key'): reasons.append('semantic_category_mismatch')
        if spec.get('require_service_id') and not item.get('service_id'): reasons.append('service_id_missing')
        title=entity_title(item)
        if terms and not any(t in title for t in terms): reasons.append('title_term_mismatch')
        if required and not all(t in title for t in required): reasons.append('required_title_term_missing')
        if reasons: rejected.append({'index':idx,'reason':','.join(reasons)}); continue
        matched=[t for t in terms if t in title]
        score=len(matched)*100 + len([t for t in required if t in title])*100
        if spec.get('entity_type')=='category' and item.get('category_key')==spec.get('category_key'): score+=1000
        if isinstance(item.get('rank_score'),(int,float)): score+=float(item['rank_score'])
        eligible.append((score,idx,item,matched))
    if not eligible: raise SelectionError('no_semantic_match')
    top=max(x[0] for x in eligible); winners=[x for x in eligible if x[0]==top]
    if len(winners)!=1: raise AmbiguousSelection(f'equal_best_candidates:{len(winners)}')
    _,idx,item,matched=winners[0]
    field=spec.get('id_field')
    if not field or not isinstance(item.get(field),(str,int)) or str(item[field]).strip()=='': raise SelectionError('selected_id_missing')
    trace={'selected_index':idx,'selected_id':item[field],'entity_type':spec.get('entity_type'),'score':top,'matched_terms':matched,'eligible_count':len(eligible),'rejected':rejected,'selection':'unique_best'}
    return item,trace


def resolve_selector(selector: dict, outputs: dict) -> tuple[Any,dict]:
    source=selector.get('source')
    if not isinstance(source,str) or '.data.items' not in source: raise SelectionError('invalid_selector_source')
    call_key,path=source.split('.',1)
    if call_key not in outputs: raise SelectionError(f'dependency_missing:{call_key}')
    row=get_path(outputs[call_key],path)
    item,trace=select(row,selector)
    trace['source_call']=call_key
    return item[selector['id_field']],trace
