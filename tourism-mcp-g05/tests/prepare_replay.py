"""Populate a new private destination only from the verified owner archive."""
import sys,json,hashlib,zipfile,shutil
from pathlib import Path
src,lab=map(Path,sys.argv[1:3])
assert sys.argv[3:] in ([],["--rss038"])
root=Path(__file__).resolve().parents[1]
assert hashlib.sha256(src.read_bytes()).hexdigest()=='af9b46490b42f3d85cd1a162d2bad822d64b87810b7643e8e805866f1e36c81c'
lab.mkdir(mode=0o700)
(lab/'config').mkdir()
shutil.copy(root/'config/offline.json',lab/'config/offline.json')
out=lab/'replay'
out.mkdir()
with zipfile.ZipFile(src) as z:
    records=json.loads((root/'reports/sources.json').read_text(encoding='utf8'))
    if sys.argv[3:]:
        records=[x for x in json.loads(z.read('capture_index.json'))['captures'] if x['capture_id']=='038']
        assert len(records)==1
    for x in records:
        key=x['capture_id']
        b=z.read(x['body_path'])
        m=json.loads(z.read(x['metadata_path']))
        assert m['status_code']==200 and m['observed_at'] and m['sha256']==x['sha256']==hashlib.sha256(b).hexdigest()
        assert len(b)==m['response_bytes']
        (out/(key+'.json')).write_text(json.dumps(m),encoding='utf8')
        (out/(key+'.body')).write_bytes(b)
        (out/(x['sha256']+'.body')).write_bytes(b)
