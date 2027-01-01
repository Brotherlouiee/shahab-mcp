"""Private initial-navigation control probe. No agent API or source content.
Trusted Host launches this process in an independently verified Docker worker
and sends one context over stdin, never environment or command-line credentials.
No source communication without signed scope, actual guard and Host control.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from .ordinary_browser_worker import ChromiumWorkerConfig, ChromiumIsolatedRuntime

_FRAME_LIMIT = 65536   # local launch protocol bound, not a source/budget limit


def _unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError()
        out[k]=v
    return out


def main():
    runtime=None
    try:
        raw=sys.stdin.buffer.readline(_FRAME_LIMIT+1)
        if len(raw)>_FRAME_LIMIT or not raw.endswith(b"\n"):
            raise ValueError()
        a=json.loads(raw.decode("utf8"),object_pairs_hook=_unique)
        required={"context_id","worker_uid","host_network_namespace_inode","executable_sha256","gateway_secret","expires_at","ordinary_scope","verified_scope_sha256","initial_probe"}
        if type(a) is not dict or not required<=set(a) or set(a)-required not in (set(),{"capture_projection"}) or a["initial_probe"] is not True or type(a.get("capture_projection",False)) is not bool:
            raise ValueError()
        mount=Path("/run/shahab-ordinary-browser")
        pin=Path("/opt/shahab/browser-binary.sha256").read_text(encoding="ascii").split()
        if len(pin)!=2 or pin[0]!=a["executable_sha256"]:
            raise ValueError()
        executable=Path(pin[1])
        if not executable.is_absolute() or executable.is_symlink() or executable.resolve()!=executable:
            raise ValueError()
        config=ChromiumWorkerConfig(
            context_id=a["context_id"],worker_uid=a["worker_uid"],host_network_namespace_inode=a["host_network_namespace_inode"],
            executable=executable,executable_sha256=a["executable_sha256"],
            gateway_socket=mount/"gateway.sock",gateway_secret=a["gateway_secret"],profile_tmpfs=Path("/tmp"),
            expires_at=a["expires_at"],control_socket=mount/"control.sock",ordinary_scope=a["ordinary_scope"],
            verified_scope_sha256=a["verified_scope_sha256"],initial_probe=True,capture_projection=a.get("capture_projection",False))
        runtime=ChromiumIsolatedRuntime(config)
        runtime.start()
        while runtime.initial_probe_outcome in {None,"navigation_started"} and runtime.deny_ready and time.time()<config.expires_at:
            time.sleep(min(.05,max(0,config.expires_at-time.time())))
        result=runtime.initial_probe_outcome
        if result not in {"response","redirect","transport_error","interactive_blocked","intermediary_budget_exhausted"}:
            raise ValueError()
        output={"probe_outcome":result,"guard_verified":runtime.guard_verified}
        if config.capture_projection and result not in {"interactive_blocked","intermediary_budget_exhausted"}:
            projection=runtime.initial_projection
            if projection is None:raise ValueError()
            output["public_projection"]={"data":projection.data,"projection_sha256":projection.projection_sha256,"projection_bytes":projection.projection_bytes}
        # Private Host process captures stdout; never emit visible content on
        # public CI logs. Synthetic refusal fixture has no projection.
        print(json.dumps(output,ensure_ascii=False),flush=True)
        runtime.close()
        return 0 if runtime.cleanup_complete else 1
    except Exception:
        print('{"probe_outcome":"unresolved"}',flush=True)
        if runtime is not None:
            try:runtime.close()
            except Exception:pass
        return 1


if __name__=="__main__":
    raise SystemExit(main())
