from __future__ import annotations
import argparse,json,re,tomllib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TEMPLATE=ROOT/'template'/'bank_project'
CORE_VERSION=tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']['version']

def generate(name:str,bank_id:str,domain:str,destination:Path)->Path:
    if not re.fullmatch(r'[a-z][a-z0-9_]{1,31}',bank_id):raise ValueError('bank_id must be lowercase snake_case')
    host=domain.strip().lower()
    if not re.fullmatch(r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))+',host):raise ValueError('domain must be an exact DNS hostname')
    if not name.strip() or len(name)>120:raise ValueError('bank name is invalid')
    destination=destination.resolve()
    if destination==ROOT or ROOT in destination.parents:raise ValueError('destination must be outside Core')
    if destination.exists() and any(destination.iterdir()):raise FileExistsError('destination must be new or empty')
    destination.mkdir(parents=True,exist_ok=True)
    for source in TEMPLATE.rglob('*'):
        if source.is_dir() or '__pycache__' in source.parts or source.suffix == '.pyc':continue
        rel=source.relative_to(TEMPLATE);target=destination/rel;target.parent.mkdir(parents=True,exist_ok=True)
        text=source.read_text(encoding='utf-8-sig')
        package='bank_'+bank_id+'_mcp'
        replacements={'{{BANK_ID}}':bank_id,'{{BANK_NAME}}':json.dumps(name.strip(),ensure_ascii=False)[1:-1] if source.suffix == '.json' else name.strip(),'{{TOOL_PREFIX}}':bank_id.replace('_','')[:8],'{{DOMAIN}}':host,'{{PACKAGE_NAME}}':package.replace('_','-'),'{{CORE_VERSION}}':CORE_VERSION}
        text=re.sub(r'\{\{[A-Z_]+\}\}',lambda match:replacements[match.group()],text)
        target.write_text(text,encoding='utf-8')
    # Generated project is deliberately unconfigured: all tools honestly report not_supported.
    profile=json.loads((destination/'config'/'bank_profile.json').read_text(encoding='utf-8'))
    if profile['official_domains']!=[host] or profile['source_routes'] or profile['category_routes'] or profile['selectors']:
        raise RuntimeError('generated profile contains unexpected routes')
    return destination

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--name',required=True);parser.add_argument('--id',required=True);parser.add_argument('--domain',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args();path=generate(args.name,args.id,args.domain,Path(args.output).resolve());print(path)
if __name__=='__main__':main()
