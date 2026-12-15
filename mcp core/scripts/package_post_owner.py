"""Produce a deterministic owner kit from public candidate inputs only."""
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import post_candidate as c

root = c.ROOT
files = [*c.inputs(), c.WHEEL, c.LOCK, c.MANIFEST, root/"requirements-0.2.6.lock",
         root/"scripts/requirements-post-optional-v2.lock", root/"scripts/requirements-post-legacy.lock",
         root/"scripts/requirements-post-formats.lock"]
files.extend(root/"scripts"/(name+".py") for name in
             "post_candidate post_owner run_post_candidate test_host_authority current_wheel_manifest run_20q_acceptance".split())
files.extend(root/"tests_candidate"/(name+".py") for name in
             "test_read_codec test_read_flow r01_fixture".split())
owner = c.MANIFEST.parent/"owner"
files.append(owner/"Owner.ps1")
files.extend(owner/folder/(name+".json") for folder in ("generic","tourism","graphql","rpc")
             for name in ("approval","bank","plan","policy"))
with zipfile.ZipFile(sys.argv[1],"x") as archive:
    for path in sorted(files):
        info = zipfile.ZipInfo(c.describe(path)["path"])
        archive.writestr(info,path.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
