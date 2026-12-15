"""Build the standalone branch kit without replacing earlier immutable ZIPs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

core=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td)/"base.zip"
    subprocess.run([sys.executable,"-I","-B",str(core/"scripts/package_post_owner.py"),str(tmp)],check=True)
    with zipfile.ZipFile(tmp) as base:
        files={name:base.read(name) for name in base.namelist()}
for name in ("reports/POST-READ-UNIFIED/owner/tourism/session-slots.json","scripts/owner_branches.py","scripts/owner_branch_peer.py","tests_candidate/reference/catalogue.form"):
    files["mcp core/"+name]=(core/name).read_bytes()
index=json.dumps([dict(path=k,sha256=hashlib.sha256(v).hexdigest()) for k,v in sorted(files.items())]).encode()
files["files.json"]=index
files["Branches.ps1"]=(core/"scripts/Branches.ps1").read_bytes().replace(
    b"INDEX_SHA256",hashlib.sha256(index).hexdigest().encode())
with zipfile.ZipFile(sys.argv[1],"x") as archive:
    for name,data in sorted(files.items()):
        archive.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
