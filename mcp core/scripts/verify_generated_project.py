"""Install the generated bank wheel; verify external Profile and real SDK/STDIO.

Default: a fresh venv with the lock file. --bank-python is a disposable,
pre-provisioned independent venv. The diagnostic flag never grants a PASS
with mismatched dependencies. Live probes use only explicitly supplied routes.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import venv
import zipfile
from datetime import datetime, timezone
from email.parser import BytesParser
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from shahab_mcp_core.contracts import TOOLS
from new_bank import generate

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']


def clean_env():
    env = dict(os.environ)
    for key in ('PYTHONPATH', 'PYTHONHOME', 'SHAHAB_BANK_PROFILE'):
        env.pop(key, None)
    env.setdefault('SOURCE_DATE_EPOCH', '0')
    return env


def run(command, *, cwd, check=True, timeout=180):
    result = subprocess.run([str(x) for x in command], cwd=cwd, env=clean_env(),
                            capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f'Command failed: {command}\n{result.stdout}\n{result.stderr}')
    return result


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


async def session(python, cwd, profile, prefix, calls, *, default_profile=False, app='bank_project'):
    args = ['-I', '-m', app]
    if not default_profile:
        args += ['--profile', str(profile)]
    params = StdioServerParameters(command=str(python), args=args, cwd=cwd, env=clean_env())
    async with Client(params, read_timeout_seconds=45) as client:
        tools = (await client.list_tools()).tools
        expected = {f'{prefix}_{tool.name}' for tool in TOOLS}
        actual = {tool.name for tool in tools}
        if actual != expected or len(tools) != 15:
            raise AssertionError(f'Unexpected tool contract: {actual}')
        trace = {'command': str(python), 'args': args, 'cwd': str(cwd),
                 'tool_count': len(tools), 'tools': sorted(actual), 'calls': []}
        for suffix, arguments in calls:
            if callable(arguments):
                arguments = arguments(trace['calls'])
            result = await client.call_tool(f'{prefix}_{suffix}', arguments)
            structured = getattr(result, 'structured_content', None)
            error = bool(getattr(result, 'is_error', getattr(result, 'isError', False)))
            trace['calls'].append({'tool': f'{prefix}_{suffix}', 'arguments': arguments,
                                   'is_error': error, 'response': structured})
            if error or not isinstance(structured, dict):
                raise AssertionError(f'Structured tool response failed: {suffix}: {result}')
        return trace


def capture_fixture(root, slug, url, body):
    replay = root / 'replay'
    replay.mkdir(exist_ok=True)
    (replay / (slug + '.body')).write_bytes(body)
    write_json(replay / (slug + '.json'), {
        'requested_url': url, 'url': url, 'status_code': 200, 'content_type': 'text/html',
        'response_bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest(),
        'observed_at': datetime.now(timezone.utc).isoformat(), 'freshness': 'offline',
    })


async def offline_acceptance(python, bank, unrelated):
    profile_path = bank / 'config' / 'bank_profile.json'
    prefix = 'syntheti'
    initial = await session(python, unrelated, profile_path, prefix, [('services', {})])
    assert initial['calls'][0]['response']['status'] == 'not_supported'
    default = await session(python, bank, profile_path, prefix, [('services', {})], default_profile=True)
    assert default['calls'][0]['response']['status'] == 'not_supported'
    profile = json.loads(profile_path.read_text(encoding='utf-8'))
    profile['source_routes'] = {'services': ['https://bank.example.test/services']}
    profile['selectors'] = {'service_card': '.card', 'service_title': 'h2', 'service_link': 'a'}
    profile['runtime']['replay_directory'] = 'replay'
    write_json(profile_path, profile)
    capture_fixture(bank, 'services', 'https://bank.example.test/services',
                    '<main><div class="card"><h2>تسهیلات نمونه</h2><a href="https://bank.example.test/loan">جزئیات</a></div></main>'.encode())
    capture_fixture(bank, 'loan', 'https://bank.example.test/loan',
                    '<main><h1>تسهیلات نمونه</h1><p>مدارک هویتی الزامی است.</p><table><tr><th>شرط</th></tr><tr><td>مدرک هویتی</td></tr></table></main>'.encode())
    chain = await session(python, unrelated, profile_path, prefix, [
        ('services', {}),
        ('service_details', lambda calls: {'service_id': calls[0]['response']['data']['services'][0]['service_id']}),
        ('search', {'query': 'مدارک هویتی'})])
    services, details, search = [entry['response'] for entry in chain['calls']]
    assert services['status'] == details['status'] == search['status'] == 'ok'
    assert services['freshness'] == details['freshness'] == 'offline'
    assert 'مدارک هویتی' in details['data']['text'] and details['data']['tables']
    assert search['data']['items']
    service_id = services['data']['services'][0]['service_id']
    restart = await session(python, unrelated, profile_path, prefix, [('service_details', {'service_id': service_id})])
    assert restart['calls'][0]['response']['status'] == 'ok'
    assert restart['calls'][0]['response']['data']['service_id'] == service_id
    assert (bank / 'state' / 'public-catalog.json').exists()
    assert not list((unrelated / 'state').glob('*'))
    assert not list((bank / 'evidence' / 'raw').glob('*.body')), 'Replay must not be recaptured as live evidence'
    return {'status': 'PASS', 'initial': initial, 'default_profile': default, 'chain': chain, 'restart': restart,
            'state_isolation': True, 'replay_is_not_live': True}


async def live_probe(python, lab, unrelated, approved_profile, output):
    profile = json.loads(approved_profile.read_text(encoding='utf-8-sig'))
    routes = profile.get('source_routes', {}).get('services', [])
    if not routes:
        return {'status': 'NOT_RUN', 'reason': 'Explicit services route required'}
    # This smoke test is exactly one owner-supplied route; no link traversal.
    profile['source_routes'] = {'services': routes[:1]}
    profile['category_routes'] = {}
    profile['runtime'] = {**profile.get('runtime', {}), 'state_dir': 'state', 'evidence_dir': 'evidence',
                          'cache_ttl_seconds': 0, 'replay_directory': None}
    config = lab / 'config' / 'bank_profile.json'
    write_json(config, profile)
    trace = await session(python, unrelated, config, profile['tool_prefix'], [('services', {})])
    result = trace['calls'][0]['response']
    source_refs = result.get('sources', [])
    verified = bool(source_refs) and all(ref.get('freshness') == 'live' and ref.get('tls_verification') == 'verified'
                                        and (lab / 'evidence' / 'raw' / (ref['sha256'] + '.body')).is_file()
                                        and sha256(lab / 'evidence' / 'raw' / (ref['sha256'] + '.body')) == ref['sha256']
                                        for ref in source_refs)
    if (lab / 'evidence').exists():
        evidence_dest = output.parent / (output.stem + '_live_evidence') / lab.name
        shutil.copytree(lab / 'evidence', evidence_dest, dirs_exist_ok=True)
    status = ('PASS' if result['status'] == 'ok' and result['freshness'] == 'live' and verified
              and result.get('data', {}).get('services') else
              'BLOCKED' if result['status'] == 'blocked' else 'PARTIAL')
    return {'status': status, 'route': routes[0], 'evidence_verified': verified, 'trace': trace,
            'scope': 'one explicitly configured services route; not full bank acceptance'}


def main():
    if sys.flags.optimize:
        raise SystemExit('Run acceptance without -O; assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bank-python', type=Path, help='Disposable independent venv with dependencies installed')
    parser.add_argument('--diagnostic-mixed-dependencies', action='store_true', help='Run diagnostics despite pip check failures; never award full PASS')
    parser.add_argument('--live-profile', type=Path, action='append', default=[], help='Owner-approved existing bank Profile, repeatable; no discovery')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    report = {'started_at': datetime.now(timezone.utc).isoformat(), 'core_version': VERSION,
              'status': 'FAIL', 'offline': {'status': 'NOT_RUN'}, 'live': []}
    try:
        expected = f'shahab_mcp_core-{VERSION}-py3-none-any.whl'
        if __package__:
            from .current_wheel_manifest import approved_wheel
        else:
            from current_wheel_manifest import approved_wheel
        core, _ = approved_wheel()
        if core.name != expected:
            raise ValueError('project_version_not_selected')
        assert core.is_file(), 'Expected reference Core wheel matching project metadata'
        stable = ROOT / 'dist' / 'shahab_mcp_core-0.2.4-py3-none-any.whl'
        assert stable.is_file() and sha256(stable) == 'c26840023032216b48781f906870bda964d7379f400c2b98b2dcfa55160ce1db', 'Stable 0.2.4 reference wheel missing or changed'
        report['core_wheel_sha256'] = sha256(core)
        with tempfile.TemporaryDirectory(prefix='bank-installed-acceptance-') as td:
            lab = Path(td)
            bank = generate('بانک آزمایشی', 'synthetic_bank', 'bank.example.test', lab / 'bank')
            unrelated = lab / 'unrelated'
            unrelated.mkdir()
            if args.bank_python:
                python = Path(os.path.abspath(args.bank_python))  # do not resolve venv interpreter symlinks
            else:
                env_dir = lab / 'venv'
                venv.EnvBuilder(with_pip=True).create(env_dir)
                python = env_dir / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
                run([python, '-m', 'pip', 'install', '-r', ROOT / f'requirements-{VERSION}.lock'], cwd=unrelated)
            prefix_info = json.loads(run([python, '-I', '-c', 'import sys,json;print(json.dumps([sys.prefix,sys.base_prefix]))'], cwd=unrelated).stdout)
            assert prefix_info[0] != prefix_info[1] and Path(prefix_info[0]).resolve() != Path(sys.prefix).resolve(), 'Use a distinct disposable venv'
            out = lab / 'dist'
            out.mkdir()
            run([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--wheel-dir', out, bank], cwd=unrelated)
            bank_wheel, = out.glob('*.whl')
            with zipfile.ZipFile(bank_wheel) as archive:
                assert archive.testzip() is None
                assert not any(name.startswith('shahab_mcp_core/') for name in archive.namelist())
                meta = BytesParser().parsebytes(archive.read(next(n for n in archive.namelist() if n.endswith('.dist-info/METADATA'))))
                dependencies = meta.get_all('Requires-Dist', [])
                assert any(dep.replace(' ', '') == f'shahab-mcp-core=={VERSION}' for dep in dependencies), dependencies
                distribution_name = meta['Name']
            report['bank_wheel'] = {'name': bank_wheel.name, 'sha256': sha256(bank_wheel), 'dependencies': dependencies,
                                    'contains_core_source': False}
            run([python, '-m', 'pip', 'install', '--no-deps', '--no-index', '--force-reinstall', core, bank_wheel], cwd=unrelated)
            probe_code = ('import sys,json,shahab_mcp_core,bank_project; from importlib.metadata import version; '
                          'print(json.dumps({"core_metadata":version("shahab-mcp-core"),"core_runtime":shahab_mcp_core.__version__,'
                          '"core_module":shahab_mcp_core.__file__,"bank_module":bank_project.__file__,"prefix":sys.prefix,'
                          '"bank_version":version(' + repr(distribution_name) + '),"sdk_version":version("mcp")}))')
            report['installed'] = json.loads(run([python, '-I', '-c', probe_code], cwd=unrelated).stdout)
            installed = report['installed']
            assert installed['core_metadata'] == installed['core_runtime'] == VERSION
            for key in ('core_module', 'bank_module'):
                assert Path(installed['prefix']).resolve() in Path(installed[key]).resolve().parents, installed
            report['pip_check'] = dict(returncode=(check := run([python, '-m', 'pip', 'check'], cwd=unrelated, check=False)).returncode,
                                       stdout=check.stdout, stderr=check.stderr)
            env_probe = ('import sys,json;from importlib.metadata import distributions;'
                         'print(json.dumps({"platform":sys.platform,"python":sys.version,'
                         '"distributions":{d.metadata["Name"].lower().replace("_","-"): {"version":d.version,'
                         '"path":str(d.locate_file(""))} for d in distributions() if d.metadata["Name"]}}))')
            environment = json.loads(run([python, '-I', '-c', env_probe], cwd=unrelated).stdout)
            # Capture exact lock pins applying only their declared platform markers.
            lock = {}
            for raw in (ROOT / f'requirements-{VERSION}.lock').read_text(encoding='utf-8-sig').splitlines():
                line = raw.strip()
                if not line or line.startswith('#'):
                    continue
                requirement, separator, marker = line.partition(';')
                requirement = requirement.strip()
                if separator and marker.strip() != 'sys_platform == "win32"':
                    raise RuntimeError(f'Unsupported lock marker: {line}')
                if separator and environment['platform'] != 'win32':
                    continue
                if requirement.count('==') != 1:
                    raise RuntimeError(f'Lock entry is not one exact pin: {line}')
                name, locked = requirement.split('==', 1)
                lock[name.strip()] = locked.strip()
            dist = environment['distributions']
            report['python'] = environment['python']
            report['platform'] = environment['platform']
            report['installed_versions'] = {}
            mismatches = []
            for name, locked in lock.items():
                info = dist.get(name.lower().replace('_', '-'), {})
                report['installed_versions'][name] = info.get('version')
                if info.get('version') != locked or not info.get('path') or not (Path(info['path']).resolve() == Path(installed['prefix']).resolve() or Path(installed['prefix']).resolve() in Path(info['path']).resolve().parents):
                    mismatches.append({'package':name,'expected':locked,'actual':info.get('version'),'path':info.get('path')})
            report['lock_mismatches'] = mismatches
            diagnostic = args.diagnostic_mixed_dependencies or bool(check.returncode) or bool(mismatches)
            if (check.returncode or mismatches) and not args.diagnostic_mixed_dependencies:
                raise RuntimeError('Lock/pip check failed; strict acceptance stopped')
            missing = run([python, '-I', '-m', 'bank_project', '--profile', str(lab / 'missing.json')], cwd=unrelated, check=False)
            assert missing.returncode != 0 and 'Bank Profile not found' in missing.stderr
            report['missing_profile_rejected'] = True
            report['offline'] = asyncio.run(offline_acceptance(python, bank, unrelated))
            for i, supplied in enumerate(args.live_profile):
                report['live'].append(asyncio.run(live_probe(python, lab / f'live_{i+1}', unrelated, supplied.resolve(), output)))
            report['status'] = ('PARTIAL' if diagnostic or any(item['status'] != 'PASS' for item in report['live'])
                                else 'PASS' if report['live'] else 'PASS_OFFLINE_ONLY')
    except Exception as exc:
        report['error'] = f'{type(exc).__name__}: {exc}'
    finally:
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        write_json(output, report)
        print(json.dumps({'status': report['status'], 'offline': report['offline']['status'],
                          'live': [item['status'] for item in report['live']], 'report': str(output),
                          'error': report.get('error')}, ensure_ascii=False))
    raise SystemExit(0 if report['status'] in {'PASS', 'PASS_OFFLINE_ONLY'} else 1)


if __name__ == '__main__':
    main()
