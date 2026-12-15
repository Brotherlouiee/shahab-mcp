"""U13/U14. Compare the installed ToolSpec registry to the dev5 Git object and historical wheel."""
from pathlib import Path
import hashlib
import json
import runpy
import subprocess
import tempfile
import zipfile
from shahab_mcp_core import contracts


def git_blob(revision, name):
    return subprocess.check_output(["git","show",revision+":mcp core/"+name])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def registry(tools):
    return [dict(name=t.name, description=t.description, schema=t.json_schema()) for t in tools]


base="5f31cc4aa647822921a97ddbd2ad1f981adce7b1"
head="ded5be67d6afea7cc9e2d115ce4b75f0f70493d8"
original=git_blob(base,"src/shahab_mcp_core/contracts.py")
old=next(Path("dist").glob("*0.2.7.dev5*.whl"))
assert old.read_bytes()==git_blob(base,str(old))
with zipfile.ZipFile(old) as wheel:
    assert wheel.read("shahab_mcp_core/contracts.py")==original
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"dev5.py"
    p.write_bytes(original)
    expected=registry(runpy.run_path(str(p))["TOOLS"])
actual=registry(contracts.TOOLS)
assert len(expected)==len({item["name"] for item in expected})==15
assert json.dumps(actual,sort_keys=True)==json.dumps(expected,sort_keys=True)
assert Path(contracts.__file__).read_bytes()==original
kit=Path("reports/POST-READ-UNIFIED/owner-dev10.zip")
assert kit.read_bytes()==git_blob(head,str(kit))
with tempfile.TemporaryDirectory() as td:
    out=Path(td)/"kit.zip"
    import sys
    subprocess.run([sys.executable,"-I","-B","scripts/package_post_owner.py",str(out)],check=True)
    assert out.read_bytes()==kit.read_bytes()
with zipfile.ZipFile(kit) as archive:
    assert len(archive.namelist())==len(set(archive.namelist()))
    members={}
    for name in archive.namelist():
        assert name.startswith("mcp core/") and ".." not in Path(name).parts
        data=archive.read(name)
        assert data==git_blob(head,name.removeprefix("mcp core/"))
        members[name]=sha(data)
print(json.dumps(dict(dev5=base,candidate=head,registry_source=sha(original),
                      historical_tool_specs=expected,installed_tool_specs=actual,
                      kit_rebuilt_sha256=sha(kit.read_bytes()),members=members),indent=2))
