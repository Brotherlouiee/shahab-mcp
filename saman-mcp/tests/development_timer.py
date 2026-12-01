"""Small persistent timer for bank MCP transfer experiments.

Use one category per interval: active, research, test, tool_wait, or debug.
Monotonic timings are comparable only within the same OS boot.
"""
from __future__ import annotations
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import time

ROOT=Path(__file__).resolve().parents[1]
STORE=ROOT/"reports"/"development_timers.json"
CATEGORIES={"active","research","test","tool_wait","debug"}

def read():
    if not STORE.exists(): return {"running":{},"completed":[]}
    return json.loads(STORE.read_text(encoding="utf-8"))

def write(data):
    STORE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STORE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(STORE)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    start=sub.add_parser("start");start.add_argument("label");start.add_argument("--category",choices=sorted(CATEGORIES),required=True)
    stop=sub.add_parser("stop");stop.add_argument("token")
    sub.add_parser("status")
    args=parser.parse_args();data=read()
    if args.action=="start":
        token=f"{time.time_ns():x}"
        data["running"][token]={"token":token,"label":args.label,"category":args.category,
            "started_utc":datetime.now(timezone.utc).isoformat(),"started_monotonic_ns":time.monotonic_ns()}
        write(data);print(json.dumps({"token":token,"category":args.category,"status":"started"},ensure_ascii=False));return 0
    if args.action=="stop":
        row=data["running"].pop(args.token,None)
        if row is None: parser.error("unknown_or_already_stopped_token")
        elapsed=max(0,time.monotonic_ns()-row.pop("started_monotonic_ns"))/1e9
        row.update({"finished_utc":datetime.now(timezone.utc).isoformat(),"elapsed_seconds":round(elapsed,6),
                    "timer_basis":"time.monotonic_ns; same-boot interval"})
        data["completed"].append(row);write(data);print(json.dumps(row,ensure_ascii=False));return 0
    print(json.dumps(data,ensure_ascii=False,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())