"""Verify the reference wheel against source, project metadata and an installed import."""
from __future__ import annotations
import base64,csv,hashlib,io,json,os,subprocess,sys,tempfile,tomllib,venv,zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
from current_wheel_manifest import verify_current_wheel, previous_wheel, CURRENT_VERSION
PROJECT=tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']
candidate = sys.argv[1:] == ["--candidate"]
if sys.argv[1:] and not candidate:
    raise SystemExit("Usage: verify_wheel.py [--candidate]")
VERSION = CURRENT_VERSION
wheel=ROOT/'dist'/f'shahab_mcp_core-{VERSION}-py3-none-any.whl'
try:
    previous_wheel()
    manifest_identity=verify_current_wheel(wheel)
except (OSError,ValueError) as exc:
    raise SystemExit(f'Current stable Wheel rejected before install: {exc}') from exc
for version, digest in {
    "0.2.6.dev4": "9a559b78b6c40db37688a329d2882c70713cad7ec038fedaa164417ffe6bef0a",
    "0.2.5.dev13": "c134bc694d65f7fe653bb1d8f94f9af2d5511c30243d1a55542b2dcaee9e33c9",
}.items():
    witness = ROOT/'dist'/f'shahab_mcp_core-{version}-py3-none-any.whl'
    if hashlib.sha256(witness.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"Historical Wheel changed: {version}")
stable=ROOT/'dist'/'shahab_mcp_core-0.2.4-py3-none-any.whl'
stable_hash='c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db'
if not stable.is_file() or hashlib.sha256(stable.read_bytes()).hexdigest()!=stable_hash:
    raise SystemExit('Stable 0.2.4 reference wheel missing or changed')
if candidate:
    from post_candidate import MANIFEST, VERSION, WHEEL, manifest
    wheel = WHEEL
    data = manifest()
    if data != json.loads(MANIFEST.read_bytes()):
        raise SystemExit("Candidate manifest mismatch")
    manifest_identity = dict(version=VERSION, status=data["status"], sha256=data["wheel"]["sha256"])
    source=ROOT/'src'/'shahab_mcp_core'
    expected={p.relative_to(source.parent).as_posix():p.read_bytes() for p in source.rglob('*')
              if p.is_file() and p.suffix in {'.py','.json'} and '__pycache__' not in p.parts}
else:
    # Stable runtime must still equal its independently pinned accepted dev4.
    with zipfile.ZipFile(ROOT/'dist'/'shahab_mcp_core-0.2.6.dev4-py3-none-any.whl') as dev:
        expected = {n:dev.read(n) for n in dev.namelist() if n.startswith('shahab_mcp_core/') and not n.endswith('/')}
        accepted = BytesParser().parsebytes(dev.read(next(n for n in dev.namelist() if n.endswith('.dist-info/METADATA'))))
        # The dev4 bytes were independently hash-pinned above. Compare the
        # stable wheel to its accepted dependency metadata, not the evolving
        # development pyproject. The candidate still uses the live pyproject.
        PROJECT = {'name': accepted['Name'], 'requires-python': accepted['Requires-Python'],
                   'dependencies': accepted.get_all('Requires-Dist', [])}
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
                  'source_files':len(expected),'metadata':VERSION,'manifest':{k:str(v) for k,v in manifest_identity.items()},'installed_runtime':probe['runtime'],
                  'isolated_import':True,'record_verified':True},indent=2))
