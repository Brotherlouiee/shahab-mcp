"""Provision a *new* independent PostgreSQL cluster and test the P16 candidate.

This is deliberately not a product migration/launcher. Never accepts a DSN,
database credentials or a pre-existing data directory. On CI, uses only the
preinstalled binaries, not the preinstalled database service. Test key and
password stay in the private temporary root, never in the test log or Git.
"""
from __future__ import annotations

import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile

from cryptography.fernet import Fernet
import psycopg
from psycopg import sql

MARKER = "SHAHAB-P16-v1.3-ISOLATED-TEST-ONLY"
DATABASE = "p16_checkpoint"
OWNER = "p16_owner"
WORKER = "p16_worker"


def executable(bindir, name):
    p = Path(bindir) / (name + (".exe" if os.name == "nt" else ""))
    if not p.is_file(): raise RuntimeError("isolated PostgreSQL binary unavailable")
    return str(p.resolve())


def private_file(path, data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as stream:stream.write(data)


def control(command, env, log, label, timeout=60, check=True):
    # On Windows a detached postgres inherits stdout/stderr handles. Waiting
    # on capture_output pipes may wait for the lifetime of the server even
    # after pg_ctl exits. Use private files, never a captured pipe.
    print("P16_PROVISION_STAGE",label,"START",flush=True)
    with Path(log).open("ab") as stream:
        result=subprocess.run(command,env=env,stdout=stream,stderr=subprocess.STDOUT,
                              check=check,timeout=timeout)
    print("P16_PROVISION_STAGE",label,"EXIT",result.returncode,flush=True)
    return result


def main():
    if os.environ.get("P16_ALLOW_ISOLATED_TEST") != "1":
        raise RuntimeError("explicit isolated P16 test authorization required")
    base=Path(os.environ.get("P16_ISOLATED_ROOT") or os.environ["RUNNER_TEMP"]).resolve(strict=True)
    bindir=os.environ.get("P16_PG_BINDIR") or os.environ.get("PGBIN")
    if not bindir:
        bindir=subprocess.check_output(["pg_config","--bindir"],text=True).strip()
    initdb,ctl,postgres=(executable(bindir,name) for name in ("initdb","pg_ctl","postgres"))
    core=Path(__file__).resolve().parents[1]
    # No inherited libpq or operational Shahab variables may choose a target.
    env={k:v for k,v in os.environ.items() if not k.startswith(("PG","SHAHAB_","P16_TEST_"))}
    for key in list(os.environ):
        if key.startswith(("PG","SHAHAB_","P16_TEST_")):
            os.environ.pop(key)
    env["PYTHONDONTWRITEBYTECODE"]="1"
    env["PYTHONPATH"]=os.pathsep.join(str(core/x) for x in ("src","scripts","tests_candidate"))
    with tempfile.TemporaryDirectory(prefix="p16-only-",dir=base) as temp:
        root=Path(temp).resolve();data=root/"data";log=root/"postgres.log"
        password=secrets.token_urlsafe(36);worker_pass=secrets.token_urlsafe(36)
        private_file(root/"admin.password",(password+"\n").encode())
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        cmd=[initdb,"-D",str(data),"-U",OWNER,"--pwfile="+str(root/"admin.password"),
             "--auth=scram-sha-256","--no-locale","--encoding=UTF8"]
        if os.environ.get("P16_PG_SHARE"):
            cmd += ["-L",os.environ["P16_PG_SHARE"]]
        control(cmd,env,root/"initdb-control.log","INITDB",timeout=240)
        with (data/"postgresql.conf").open("a",encoding="utf8") as f:
            f.write(f"\nlisten_addresses = '127.0.0.1'\nport = {port}\nunix_socket_directories = ''\n"
                    "log_statement = 'none'\nlog_min_error_statement = 'panic'\n"
                    "log_parameter_max_length = 0\nlog_parameter_max_length_on_error = 0\n")
        started=False
        try:
            control([ctl,"-D",str(data),"-l",str(log),"-w","start"],env,root/"pg-control.log","PG_START",timeout=60)
            started=True
            # Explicit host/port/user and newly generated password only.
            with psycopg.connect(host="127.0.0.1",port=port,user=OWNER,password=password,dbname="postgres",autocommit=True) as conn:
                observed=conn.execute("SELECT current_database(),current_user,inet_server_port(),current_setting('data_directory')").fetchone()
                if observed[:3] != ("postgres",OWNER,port) or Path(observed[3]).resolve()!=data.resolve():
                    raise RuntimeError("P16 independent cluster identity mismatch")
                server_data=observed[3]
                conn.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE").format(sql.Identifier(WORKER),sql.Literal(worker_pass)))
                conn.execute(sql.SQL("GRANT pg_read_all_settings TO {}").format(sql.Identifier(WORKER)))
                conn.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(DATABASE),sql.Identifier(WORKER)))
                conn.execute(sql.SQL("COMMENT ON DATABASE {} IS {}").format(sql.Identifier(DATABASE),sql.Literal(MARKER)))
                version=conn.execute("SHOW server_version").fetchone()[0]
            private_file(root/"pgpass",f"127.0.0.1:{port}:{DATABASE}:{WORKER}:{worker_pass}\n".encode())
            private_file(root/"checkpoint.key",Fernet.generate_key())
            env.update(PGPASSFILE=str(root/"pgpass"),P16_TEST_USER=WORKER,P16_TEST_PORT=str(port),
                       P16_TEST_DATABASE=DATABASE,P16_TEST_MARKER=MARKER,P16_TEST_DATA_DIRECTORY=server_data,
                       P16_TEST_KEY_FILE=str(root/"checkpoint.key"),P16_TEST_PG_BINDIR=str(Path(ctl).parent),
                       P16_TEST_PG_LOG=str(log),P16_TEST_RESTART_CLUSTER="1")
            print("P16_INDEPENDENT_DB_READY",version,"loopback-only",DATABASE,"distinct non-superuser role",flush=True)
            if sys.argv[1:] == ["--provision-only"]:
                return 0
            if sys.argv[1:]:
                raise RuntimeError("unsupported diagnostic argument")
            suites=["test_p16_durable_host","test_p16_postgres_store","test_r17_paging","test_read_flow",
                    "test_r17_destination","test_p08_resource_candidate","test_p08_payload_run_candidate",
                    "test_p08_r2_policy","test_p08_r2_reconcile","test_p08_managed_lifetime"]
            head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=core,env=env,text=True).strip()
            dirty=bool(subprocess.check_output(["git","status","--porcelain"],cwd=core,env=env,text=True).strip())
            if os.environ.get("GITHUB_ACTIONS")=="true" and dirty:
                raise RuntimeError("CI checkout differs from committed source")
            print("P16_SOURCE_COMMIT",head,"WORKTREE",("DIRTY_LOCAL_CANDIDATE" if dirty else "CLEAN"),flush=True)
            runner=("import sys,unittest; from pathlib import Path; sys.path[:0]=['src','scripts','tests_candidate']; "
                    "import shahab_mcp_core.read_checkpoint as cp, shahab_mcp_core.read_plan as rp, p16_durable_host as h; "
                    "assert all(Path(m.__file__).resolve().is_relative_to(Path('src').resolve()) for m in (cp,rp)); "
                    "assert Path(h.__file__).resolve().is_relative_to(Path('scripts').resolve()); print('P16_SOURCE_IMPORTS_VERIFIED',flush=True); "
                    "suite=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:]); "
                    "result=unittest.TextTestRunner(verbosity=2).run(suite); sys.exit(not result.wasSuccessful())")
            completed=subprocess.run([sys.executable,"-I","-B","-c",runner,*suites],cwd=core,env=env,timeout=600)
            if completed.returncode:return completed.returncode
            native_args=[sys.executable,"-I","-B","-c",runner,"test_p16_native_r2"]
            if sys.platform.startswith("linux"):
                parent=env.get("P16_NATIVE_CGROUP_PARENT")
                if not parent:
                    print("P16_NATIVE_LINUX_BLOCKED_NO_CGROUP",flush=True)
                    return 1
                parent_path=Path(parent).resolve(strict=True)
                if parent_path.parent!=Path("/sys/fs/cgroup") or not parent_path.name.startswith("shahab-p16-"):
                    raise RuntimeError("unexpected P16 native cgroup parent")
                # Reuse the P08 native lane's controlled elevated cgroup worker.
                # DB server remains unprivileged; only explicit test parameters
                # cross sudo. No passwords or external runtime settings passed.
                selected={k:v for k,v in env.items() if k.startswith("P16_TEST_") or k in ("PGPASSFILE","P16_NATIVE_CGROUP_PARENT","PYTHONPATH","PYTHONDONTWRITEBYTECODE")}
                native_args=["sudo","-n","env",*[k+"="+v for k,v in selected.items()],*native_args]
            print("P16_NATIVE_R2_LANE_START",flush=True)
            native=subprocess.run(native_args,cwd=core,env=env,timeout=600)
            print("P16_NATIVE_R2_LANE_EXIT",native.returncode,flush=True)
            return native.returncode
        finally:
            # Even a start timeout may leave the new postmaster running.
            status=control([ctl,"-D",str(data),"status"],env,root/"pg-control.log","PG_STATUS",timeout=20,check=False)
            if started or status.returncode==0:
                control([ctl,"-D",str(data),"-w","stop","-m","fast"],env,root/"pg-control.log","PG_STOP",timeout=60)
                print("P16_INDEPENDENT_DB_STOPPED",flush=True)


if __name__=="__main__":
    try:sys.exit(main())
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,psycopg.Error) as error:
        # Avoid dumping command/private connection details or exception SQL.
        print("P16_PROVISION_OR_RUN_FAILED",type(error).__name__,file=sys.stderr)
        sys.exit(1)
