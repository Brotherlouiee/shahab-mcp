"""Verify the reference wheel against source, project metadata and an installed import."""
from __future__ import annotations
import base64,csv,hashlib,io,json,os,subprocess,sys,tempfile,tomllib,venv,zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
from current_wheel_manifest import verify_current_wheel
PROJECT=tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']
VERSION=PROJECT['version']
candidate = sys.argv[1:] == ["--candidate"]
if sys.argv[1:] and not candidate:
    raise SystemExit("Usage: verify_wheel.py [--candidate]")
wheel=ROOT/'dist'/f'shahab_mcp_core-{VERSION}-py3-none-any.whl'
try:
    reference = ROOT/'dist'/'shahab_mcp_core-0.2.5-py3-none-any.whl'
    manifest_identity=verify_current_wheel(reference if candidate else wheel)
except (OSError,ValueError) as exc:
    raise SystemExit(f'Current stable Wheel rejected before install: {exc}') from exc
if candidate:
    if VERSION != "0.2.6.dev3" or hashlib.sha256(wheel.read_bytes()).hexdigest() != (
        "f4c15095712aec4d879d5810b6566612fcebc9adfc0fe42f6d0a398cfe6d515f"
    ):
        raise SystemExit("Unrecognized development Wheel")
stable=ROOT/'dist'/'shahab_mcp_core-0.2.4-py3-none-any.whl'
stable_hash='c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db'
if not stable.is_file() or hashlib.sha256(stable.read_bytes()).hexdigest()!=stable_hash:
    raise SystemExit('Stable 0.2.4 reference wheel missing or changed')
source=ROOT/'src'/'shahab_mcp_core'
expected={p.relative_to(source.parent).as_posix():p.read_bytes() for p in source.rglob('*')
          if p.is_file() and p.suffix in {'.py','.json'} and '__pycache__' not in p.parts}
with zipfile.ZipFile(wheel) as archive:
    if archive.testzip() is not None:raise SystemExit('Wheel CRC mismatch')
    actual={n:archive.read(n) for n in archive.namelist() if n.startswith('shahab_mcp_core/') and not n.endswith('/')}
    if actual!=expected:raise SystemExit('Wheel/source contents differ')
    metadata=BytesParser().parsebytes(archive.read(next(n for n in archive.namelist() if n.endswith('.dist-info/METADATA'))))
    if metadata['Name']!=PROJECT['name'] or metadata['Version']!=VERSION or metadata['Requires-Python']!=PROJECT['requires-python']:
        raise SystemExit('Wheel/project metadata mismatch')
    if {s.replace(' ','') for s in metadata.get_all('Requires-Dist',[])}!={s.replace(' ','') for s in PROJECT['dependencies']}:
        raise SystemExit('Wheel dependency metadata mismatch')
    record=next(n for n in archive.namelist() if n.endswith('.dist-info/RECORD'))
    seen=set()
    for name,digest,size in csv.reader(io.StringIO(archive.read(record).decode())):
        if name in seen:raise SystemExit('Duplicate RECORD path')
        seen.add(name)
        if name==record:continue
        body=archive.read(name); calculated='sha256='+base64.urlsafe_b64encode(hashlib.sha256(body).digest()).decode().rstrip('=')
        if digest!=calculated or size!=str(len(body)):raise SystemExit(f'Wheel RECORD mismatch: {name}')
    if seen!={n for n in archive.namelist() if not n.endswith('/')}:raise SystemExit('Wheel RECORD coverage mismatch')
with tempfile.TemporaryDirectory(prefix='core-wheel-') as td:
    env_dir=Path(td)/'venv';venv.EnvBuilder(with_pip=True).create(env_dir)
    python=env_dir/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    subprocess.run([str(python),'-m','pip','install','--no-index','--no-deps',str(wheel)],cwd=td,check=True,capture_output=True,timeout=60)
    code='import shahab_mcp_core,json,sys;from importlib.metadata import version;print(json.dumps({"runtime":shahab_mcp_core.__version__,"metadata":version("shahab-mcp-core"),"module":shahab_mcp_core.__file__}))'
    probe=json.loads(subprocess.check_output([str(python),'-I','-c',code],cwd=td,text=True,timeout=15))
    if probe['runtime']!=VERSION or probe['metadata']!=VERSION or env_dir.resolve() not in Path(probe['module']).resolve().parents:
        raise SystemExit('Installed version/import mismatch')
print(json.dumps({'status':'PASS','wheel':wheel.name,'sha256':hashlib.sha256(wheel.read_bytes()).hexdigest(),
                  'source_files':len(expected),'metadata':VERSION,('stable_manifest' if candidate else 'manifest'):{k:str(v) for k,v in manifest_identity.items()},'installed_runtime':probe['runtime'],
                  'isolated_import':True,'record_verified':True},indent=2))
