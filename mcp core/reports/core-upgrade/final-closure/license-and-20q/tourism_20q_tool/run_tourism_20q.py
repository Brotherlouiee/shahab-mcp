#!/usr/bin/env python3
"""Approval-gated live capture wrapper for the frozen Tourism 20Q plan.

The owner approval is an external JSON record bound to the exact plan SHA-256.
This wrapper adds semantic selectors without editing the shared Core runner.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, sys, time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from semantic_selection import get_path, resolve_selector, SelectionError

WHEEL_SHA='22ae932ed6e66b67c53639056472db09afeae59319a6182d92d0c8dc4efb46c3'
VERSION='0.2.5.dev6'
traces=[]

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def approval_error(plan, approval, plan_sha, wheel_sha, wheel_name, profile):
    if plan.get('status')!='READY_FOR_OWNER_APPROVAL': return 'plan status is not pending owner approval'
    if approval.get('approved') is not True or not approval.get('approval_ref') or not approval.get('approved_by'):
        return 'approval record is incomplete'
    if approval.get('approved_plan_sha256')!=plan_sha: return 'approved plan SHA mismatch'
    if wheel_sha!=WHEEL_SHA: return 'candidate Wheel SHA mismatch'
    if wheel_name!=f'shahab_mcp_core-{VERSION}-py3-none-any.whl': return 'candidate Wheel filename mismatch'
    if profile.get('bank_id')!='tourism' or profile.get('tool_prefix')!='tb': return 'Tourism Profile identity/prefix mismatch'
    return None

def main():
    ap=argparse.ArgumentParser()
    for n in ('plan','approval','core-root','project-root','profile','python','wheel','output'):
        ap.add_argument('--'+n,required=True)
    a=ap.parse_args(); invocation_start=time.monotonic(); plan_path=Path(a.plan).resolve(); plan_sha=sha(plan_path)
    plan=json.loads(plan_path.read_text(encoding='utf-8'))
    approval=json.loads(Path(a.approval).read_text(encoding='utf-8'))
    wheel_sha=sha(a.wheel)
    profile=json.loads(Path(a.profile).read_text(encoding='utf-8'))
    rejection=approval_error(plan,approval,plan_sha,wheel_sha,Path(a.wheel).name,profile)
    if rejection: raise SystemExit('REJECT: '+rejection)
    core_root=Path(a.core_root).resolve(); runner=core_root/'scripts'/'run_20q_acceptance.py'
    if not runner.is_file(): raise SystemExit('REJECT: shared acceptance runner missing')
    spec=importlib.util.spec_from_file_location('run_20q_acceptance',runner)
    core=importlib.util.module_from_spec(spec); sys.modules[spec.name]=core; spec.loader.exec_module(core)
    plan.update(status='APPROVED',approval_ref=approval['approval_ref'],project_root=str(Path(a.project_root).resolve()),profile_path=str(Path(a.profile).resolve()),python=str(Path(a.python).resolve()),core_version=VERSION)
    plan['core_wheel']={'path':str(Path(a.wheel).resolve()),'sha256':WHEEL_SHA}
    plan['deadline_seconds']=max(1,600-(time.monotonic()-invocation_start))
    local_date=datetime.now(ZoneInfo('Asia/Tehran')).date()
    def resolve(v,outputs,today):
        if isinstance(v,dict):
            if set(v)=={'$select'}:
                val,trace=resolve_selector(v['$select'],outputs); traces.append(trace); return val
            if set(v)=={'$ref'}:
                ref=v['$ref']; key,rest=ref.split('.',1); return get_path(outputs[key],rest)
            if set(v)=={'$date_offset'}: return (local_date+timedelta(days=int(v['$date_offset']))).isoformat()
            return {k:resolve(x,outputs,today) for k,x in v.items()}
        if isinstance(v,list): return [resolve(x,outputs,today) for x in v]
        return v
    core.resolve=resolve
    result=core.asyncio.run(core.capture(plan,str(plan_path),str(Path(a.output).resolve())))
    elapsed=time.monotonic()-invocation_start
    if elapsed>600:
        result['run_status']='PARTIAL'; result['run_error']='600-second total invocation budget exceeded'
    result['total_invocation_seconds']=round(elapsed,6)
    result['semantic_selection_traces']=traces
    result['tehran_date_window']={'timezone':'Asia/Tehran','from':(local_date-timedelta(days=29)).isoformat(),'through':local_date.isoformat()}
    result['approval']={'approval_ref':approval['approval_ref'],'approved_by':approval['approved_by'],'approved_plan_sha256':plan_sha}
    result['runner']='tourism_20q_tool/run_tourism_20q.py'
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'run_status':result.get('run_status'),'plan_sha256':plan_sha,'calls':len(result.get('calls',[])),'selection_traces':len(traces),'seconds':result.get('seconds')},ensure_ascii=False))
    return 0 if result.get('run_status')=='CAPTURE_COMPLETE' else 2

if __name__=='__main__': raise SystemExit(main())
