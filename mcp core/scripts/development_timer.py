"""Persistent single-writer timer. Store outside Core. Wall UTC spans restarts."""
from __future__ import annotations
import argparse, json, time
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CATEGORIES={'wall','active','research','test','tool_wait','debug','knowledge','install','implementation'}
def utc(): return datetime.now(timezone.utc)
def elapsed_utc(start,now):
 elapsed=(now-datetime.fromisoformat(start)).total_seconds()
 return elapsed if elapsed>=0 else None
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--store',required=True,type=Path)
 sub=p.add_subparsers(dest='action',required=True)
 s=sub.add_parser('start');s.add_argument('label');s.add_argument('--category',required=True,choices=sorted(CATEGORIES))
 s=sub.add_parser('stop');s.add_argument('token');sub.add_parser('status')
 a=p.parse_args()
 if not a.store.is_absolute():p.error("absolute timer store required")
 store=a.store.resolve()
 if store==ROOT or ROOT in store.parents:p.error('timer store must be outside Core')
 data=json.loads(store.read_text(encoding='utf-8')) if store.exists() else {'running':{},'completed':[]}
 now=utc()
 if a.action=='status':
  print(json.dumps({**data,'elapsed_running_utc_seconds':{k:elapsed_utc(v['started_utc'],now) for k,v in data['running'].items()}},ensure_ascii=False,indent=2));return 0
 if a.action=='start':
  if any(v['label']==a.label and v['category']==a.category for v in [*data['running'].values(),*data['completed']]):p.error('interval label/category already exists; resume or use unique interval label')
  token=f'{time.time_ns():x}';row={'token':token,'label':a.label,'category':a.category,'started_utc':now.isoformat()};data['running'][token]=row
 else:
  row=data['running'].pop(a.token,None)
  if row is None:p.error('unknown_or_already_stopped_token')
  elapsed=(now-datetime.fromisoformat(row['started_utc'])).total_seconds()
  row.update(finished_utc=now.isoformat(),elapsed_seconds=elapsed if elapsed>=0 else None,timer_basis='UTC wall clock; includes interruption; clock adjustments possible')
  data['completed'].append(row)
 store.parent.mkdir(parents=True,exist_ok=True);tmp=store.with_suffix(store.suffix+'.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(store)
 print(json.dumps(row,ensure_ascii=False));return 0
if __name__=='__main__':raise SystemExit(main())
