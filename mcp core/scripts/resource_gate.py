"""Trusted standard-library bootstrap. Never import product before admission."""
import json
import os
from pathlib import Path
import runpy
import sys
import time

folder=Path(sys.argv[1])
target=Path(sys.argv[2]).resolve(strict=True)
challenge=json.loads((folder/"runtime.challenge.json").read_text(encoding="utf-8"))
identity=challenge.get("python_identity")
if identity is not None:
    import sysconfig
    from importlib.util import find_spec
    # Locate the top-level module without importing product code before admission.
    spec=find_spec("shahab_mcp_core")
    if spec is None or spec.origin is None:raise SystemExit("runtime Core identity missing")
    actual=dict(executable=sys.executable,base=sys._base_executable,prefix=sys.prefix,
                purelib=sysconfig.get_paths()["purelib"],package_origin=spec.origin)
    if (sys.platform!="win32" or set(identity)!=set(actual) or
            not all(os.path.samefile(actual[k],identity[k]) for k in actual)):
        raise SystemExit("runtime interpreter identity mismatch")
ready=dict(nonce=challenge["nonce"],pid=os.getpid())
tmp=folder/"runtime.ready.tmp"
tmp.write_text(json.dumps(ready),encoding="utf-8")
os.replace(tmp,folder/"runtime.ready.json")
# Parent owns the actual approved deadline and terminates the whole envelope.
# Bootstrap never processes a request while awaiting it.
while True:
    if time.monotonic()>=challenge["deadline"]:raise SystemExit("runtime gate expired")
    if not folder.is_dir():raise SystemExit("runtime gate removed")
    go=folder/"runtime.go.json"
    if go.is_file():
        if json.loads(go.read_text(encoding="utf-8"))!=ready:
            raise SystemExit("runtime gate mismatch")
        break
    time.sleep(.003)
sys.argv=[str(target),*sys.argv[3:]]
runpy.run_path(str(target),run_name="__main__")
