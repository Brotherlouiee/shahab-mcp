"""Manage an already independently provisioned, marked Phase-2 test cluster.

This is a development convenience, not product infrastructure or a migration
runner. Configuration and passwords live outside Git. No ambient DB settings.
The cluster must have been separately initialized and explicitly enrolled; this
script cannot adopt an arbitrary running server or a Phase-1 database.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys

import psycopg
from psycopg import sql


class Denied(RuntimeError): pass


def require(ok):
    if not ok: raise Denied("independent Phase-2 development target not established")


def private_write(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf8") as f:f.write(data)


class DevCluster:
    def __init__(self, path):
        p=Path(path).resolve(strict=True)
        require(p.is_file() and not Path(path).is_symlink())
        self.cfg=json.loads(p.read_text(encoding="utf8")); c=self.cfg
        require(c["kind"]=="SHAHAB_PHASE2_DEV_TEST_ONLY"
                and c["marker"]=="SHAHAB-PHASE2-DEVELOPMENT-TEST-ONLY:"+c["system_identifier"])
        root=Path(c["cluster_root"]).resolve(strict=True)
        self.data=Path(c["data_directory"]).resolve(strict=True)
        self.bin=Path(c["bindir"]).resolve(strict=True)
        self.log=Path(c["log_file"]).resolve()
        self.password=Path(c["admin_password_file"]).resolve(strict=True)
        self.missions=Path(c["mission_credentials"]).resolve(strict=True)
        require(all(q.is_relative_to(root) and q!=root for q in (self.data,self.bin,self.log,self.password)))
        require(self.missions.is_relative_to(p.parent) and self.missions!=p.parent
                and self.missions.is_dir() and (self.data/"PG_VERSION").is_file())
        self.port=c["port"]
        require(type(self.port) is int and 1024<=self.port<=65535)
        self.env={k:v for k,v in os.environ.items() if not k.startswith(("PG","SHAHAB_"))}
        self.env["LC_ALL"]="C"
        # psycopg/libpq also observes the current Python process environment.
        for k in list(os.environ):
            if k.startswith(("PG","SHAHAB_")):os.environ.pop(k)
        self.offline_guard()

    def executable(self,name):
        p=self.bin/(name+(".exe" if os.name=="nt" else ""));require(p.is_file());return str(p)

    def run(self,name,*args,check=True):
        cmd=[self.executable(name),*map(str,args)]
        if name=="pg_ctl" and any(action in args for action in ("start","stop")):
            # The postmaster may inherit standard handles on Windows; a private
            # log file prevents the parent from waiting on a descendant pipe.
            with self.log.with_name("phase2-control.log").open("ab") as stream:
                return subprocess.run(cmd,env=self.env,check=check,stdout=stream,
                                      stderr=subprocess.STDOUT,timeout=60)
        return subprocess.run(cmd,env=self.env,check=check,capture_output=True,text=True,timeout=60)

    def offline_guard(self):
        info=self.run("pg_controldata",self.data).stdout
        require(re.search(r"Database system identifier:\s*"+re.escape(self.cfg["system_identifier"])+r"\s*$",info,re.M))

    def is_running(self):
        r=self.run("pg_ctl","-D",self.data,"status",check=False)
        require(r.returncode in (0,3)); return r.returncode==0

    def connect(self):
        self.offline_guard();require(self.is_running())
        lines=(self.data/"postmaster.pid").read_text().splitlines()
        require(len(lines)>=5 and Path(lines[1]).resolve()==self.data and int(lines[3])==self.port)
        conn=psycopg.connect(host="127.0.0.1",port=self.port,user=self.cfg["admin_user"],dbname="postgres",
                             password=self.password.read_text().strip(),autocommit=True,connect_timeout=5)
        try:
            row=conn.execute("""SELECT current_database(),current_user,inet_server_port(),current_setting('data_directory'),
                (pg_control_system()).system_identifier::text,shobj_description(oid,'pg_database')
                FROM pg_database WHERE datname=current_database()""").fetchone()
            require(row[:3]==("postgres",self.cfg["admin_user"],self.port) and Path(row[3]).resolve()==self.data
                    and row[4:]==(self.cfg["system_identifier"],self.cfg["marker"]))
            return conn
        except BaseException:conn.close();raise

    def start(self):
        self.offline_guard()
        if not self.is_running():
            with socket.socket() as sock:sock.bind(("127.0.0.1",self.port))
            self.run("pg_ctl","-D",self.data,"-l",self.log,"-o",
                     f"-h 127.0.0.1 -p {self.port} -c unix_socket_directories= -c log_statement=none -c log_min_error_statement=panic", "-w","start")
        with self.connect(): pass
        print("PHASE2_DEV_READY")

    def stop(self):
        self.offline_guard()
        if self.is_running():
            with self.connect():pass
            self.run("pg_ctl","-D",self.data,"-w","stop","-m","fast")
        print("PHASE2_DEV_STOPPED_DATA_RETAINED")

    def name(self,mission):
        require(bool(re.fullmatch(r"[a-z][a-z0-9_]{0,23}",mission or "")))
        name="phase2_dev_"+mission
        return name,"SHAHAB-PHASE2-DEV-MISSION:"+mission,self.missions/(name+".password")

    def verify_mission(self,conn,name,marker):
        row=conn.execute("""SELECT pg_get_userbyid(datdba),shobj_description(oid,'pg_database')
                              FROM pg_database WHERE datname=%s""",(name,)).fetchone()
        role=conn.execute("SELECT rolcanlogin,rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname=%s",(name,)).fetchone()
        require(row==(name,marker) and role==(True,False,False,False))

    @staticmethod
    def create_database(conn,name,marker):
        conn.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(sql.Identifier(name),sql.Identifier(name)))
        conn.execute(sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(sql.Identifier(name)))
        conn.execute(sql.SQL("COMMENT ON DATABASE {} IS {}").format(sql.Identifier(name),sql.Literal(marker)))

    def create(self,mission):
        name,marker,path=self.name(mission)
        with self.connect() as conn:
            require(not path.exists() and not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s",(name,)).fetchone()
                    and not conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s",(name,)).fetchone())
            password=secrets.token_urlsafe(36)
            private_write(path,password+"\n")
            conn.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE").format(sql.Identifier(name),sql.Literal(password)))
            self.create_database(conn,name,marker);self.verify_mission(conn,name,marker)
        print("PHASE2_DEV_MISSION_CREATED",name)

    def cleanup(self,mission,confirmation,*,drop=False):
        name,marker,path=self.name(mission)
        require(confirmation==name and path.is_file() and not path.is_symlink())
        with self.connect() as conn:
            self.verify_mission(conn,name,marker)
            # Never force-drop connections, another cluster, or any unmarked DB.
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            if drop:
                conn.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(name)))
                path.unlink()
            else:
                self.create_database(conn,name,marker);self.verify_mission(conn,name,marker)
        print("PHASE2_DEV_MISSION_DROPPED" if drop else "PHASE2_DEV_MISSION_RESET",name)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--manifest",required=True)
    p.add_argument("action",choices=("status","start","stop","restart","create","reset","drop"))
    p.add_argument("--mission");p.add_argument("--confirm")
    args=p.parse_args();cluster=DevCluster(args.manifest)
    if args.action=="status":
        if cluster.is_running():
            with cluster.connect():pass
            print("PHASE2_DEV_READY")
        else:print("PHASE2_DEV_STOPPED_DATA_RETAINED")
    elif args.action=="start":cluster.start()
    elif args.action=="stop":cluster.stop()
    elif args.action=="restart":cluster.stop();cluster.start()
    elif args.action=="create":cluster.create(args.mission)
    else:cluster.cleanup(args.mission,args.confirm,drop=args.action=="drop")


if __name__=="__main__":
    try:main()
    except (Denied, KeyError, ValueError, OSError, subprocess.SubprocessError, psycopg.Error) as error:
        print("PHASE2_DEV_ACTION_DENIED",type(error).__name__,file=sys.stderr);sys.exit(1)
