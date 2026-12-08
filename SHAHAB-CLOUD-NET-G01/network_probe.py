#!/usr/bin/env python3
"""Bounded Tourism Bank network gate. No network activity without an explicit mode."""
from __future__ import annotations

import argparse
import hashlib
import html.parser
import ipaddress
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parent
ORIGIN = "https://www.tourismbank.ir"
BANK_HOST = "www.tourismbank.ir"
CONTROL_URL = "https://example.com/"
ROUTES = {
    "P01": ("home", ORIGIN + "/"),
    "P02": ("catalog", ORIGIN + "/fa/sis_static_pages/86180-%D9%84%DB%8C%D8%B3%D8%AA-%D8%AE%D8%AF%D9%85%D8%A7%D8%AA-%D9%85%D8%AD%D8%B5%D9%88%D9%84%D8%A7%D8%AA-%D8%A8%D8%A7%D9%86%DA%A9-%DA%AF%D8%B1%D8%AF%D8%B4%DA%AF%D8%B1%DB%8C.html"),
    "P03": ("loan_working_capital", ORIGIN + "/fa/sis_products_services/45635-%D8%AA%D8%B3%D9%87%DB%8C%D9%84%D8%A7%D8%AA-%D8%B3%D8%B1%D9%85%D8%A7%DB%8C%D9%87-%D8%AF%D8%B1-%DA%AF%D8%B1%D8%AF%D8%B4.html"),
    "P04": ("documents", ORIGIN + "/fa/general_content/45790-%D9%81%D8%B1%D9%85-%D9%87%D8%A7-%D9%82%D8%B1%D8%A7%D8%B1%D8%AF%D8%A7%D8%AF%D9%87%D8%A7.html"),
    "P05": ("faq", ORIGIN + "/fa/page/50904-%D9%BE%D8%B1%D8%B3%D8%B4-%D9%87%D8%A7%DB%8C-%D9%85%D8%AA%D8%AF%D8%A7%D9%88%D9%84.html"),
}
PDF_URL = ORIGIN + "/fa/cdk/func/getFile/file_ctp_id/602/file_id/31/file_field/cnt_file/file/%D9%81%D8%B1%D9%85+%D9%82%D8%B1%D8%A7%D8%B1%D8%AF%D8%A7%D8%AF+%D9%82%D8%B1%D8%B6+%D8%A7%D9%84%D8%AD%D8%B3%D9%86%D9%87.pdf/"
MAX_HTTP_REQUESTS = 24
HTML_LIMIT = 4 * 1024 * 1024
PDF_LIMIT = 10 * 1024 * 1024


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def sanitize_url(url: str) -> dict:
    p = urlsplit(url)
    host = p.hostname or ""
    allowed_host = host.lower() in {BANK_HOST, "example.com"}
    safe_host = host if allowed_host else "<external-host-redacted>"
    port = p.port
    authority = safe_host + (f":{port}" if port and allowed_host else "")
    return {"url": f"{p.scheme}://{authority}{p.path or '/'}", "query_redacted": bool(p.query), "userinfo_redacted": bool(p.username or p.password), "external_host_redacted": not allowed_host}


def safe_bank_target(url: str) -> bool:
    try:
        p = urlsplit(url)
        if p.scheme != "https" or p.hostname != BANK_HOST or p.username or p.password or p.port not in (None, 443) or p.query or p.fragment:
            return False
        if re.search(r"(?i)(login|signin|logout|payment|transfer|account|auth|token)", p.path):
            return False
        try:
            ip = ipaddress.ip_address(p.hostname)
            if not ip.is_global:
                return False
        except ValueError:
            pass
        return True
    except ValueError:
        return False


def request_permitted(test_id: str, method: str, url: str) -> bool:
    if method != "GET":
        return False
    if test_id == "G02-control":
        return url == CONTROL_URL
    return safe_bank_target(url)


def safe_redirect_target(url: str) -> bool:
    return safe_bank_target(url)


class PageParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.title_parts = []
        self.text_parts = []
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        tag = tag.lower()
        if tag == "title":
            self.in_title = True
        if tag == "a" and attrs.get("href"):
            self.anchor = {"href": attrs["href"], "text": []}
        if tag in {"ol", "ul"}:
            self.text_parts.append(" " + tag + " ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.anchor is not None:
            self.links.append({"href": self.anchor["href"], "text": " ".join(self.anchor["text"])})
            self.anchor = None

    def handle_data(self, data):
        data = " ".join(data.split())
        if not data:
            return
        self.text_parts.append(data)
        if self.in_title:
            self.title_parts.append(data)
        if self.anchor is not None:
            self.anchor["text"].append(data)


def semantic_check(test_id: str, content_type: str, body: bytes) -> dict:
    if not content_type.lower().startswith("text/html"):
        return {"is_html": False, "relevant_content": False, "reason": "unexpected_content_type"}
    parser = PageParser()
    try:
        parser.feed(body.decode("utf-8", errors="replace"))
    except Exception:
        return {"is_html": True, "relevant_content": False, "reason": "html_parse_error"}
    title = " ".join(parser.title_parts).casefold()
    text = " ".join(parser.text_parts).casefold()
    error_markers = ("proxy error", "access denied", "request blocked", "upstream connect error", "502 bad gateway", "504 gateway time-out")
    error_shell = any(marker in title or marker in text[:6000] for marker in error_markers)
    if test_id == "P01":
        marker = "بانک گردشگری" in title or "بانک گردشگری" in text[:10000]
    elif test_id == "P02":
        marker = ("لیست خدمات" in text or "محصولات بانک گردشگری" in title) and ("ol" in text)
    elif test_id == "P03":
        marker = "تسهیلات" in text and ("سرمایه در گردش" in text or "گردش" in title)
    elif test_id == "P04":
        marker = ("فرم" in text and "قرارداد" in text) or "/fa/cdk/func/getfile/" in text
    elif test_id == "P05":
        marker = "پرسش" in text and "متداول" in text
    else:
        marker = bool(title or text[:200].strip())
    return {
        "is_html": True,
        "title_present": bool(title),
        "title_sha256": hashlib.sha256(title.encode()).hexdigest() if title else None,
        "structural_marker_present": bool(marker),
        "error_shell_markers_absent": not error_shell,
        "relevant_content": bool(marker and not error_shell),
        "link_count_observed": len(parser.links),
        "_links": parser.links,
    }


class Probe:
    def __init__(self, process_id: int):
        self.process_id = process_id
        self.count = 0
        self.last_bank_start = None

    def close(self):
        return None

    def _wait_bank_gap(self):
        if self.last_bank_start is not None:
            gap = time.monotonic() - self.last_bank_start
            if gap < 1:
                time.sleep(1 - gap)
        self.last_bank_start = time.monotonic()

    @staticmethod
    def _selected_headers(raw: str) -> dict:
        blocks = re.split(r"\r?\n\r?\n", raw)
        for block in reversed(blocks):
            if block.startswith("HTTP/"):
                selected = {}
                for line in block.splitlines()[1:]:
                    if ":" in line:
                        key, value = line.split(":", 1)
                        key = key.strip().lower()
                        if key in {"content-type", "content-length", "location"}:
                            selected[key] = value.strip()
                        elif key in {"retry-after", "server", "via"}:
                            selected[key + "_present"] = bool(value.strip())
                return selected
        return {}

    def get(self, test_id: str, url: str, *, bank=True, limit=HTML_LIMIT, source_evidence=None, attempt=1, retry_reason=None) -> dict:
        if self.count >= MAX_HTTP_REQUESTS:
            return {"test_id": test_id, "request_blocked_by_runner": "request_budget_exhausted"}
        if not request_permitted(test_id if test_id == "G02-control" else "bank", "GET", url):
            return {"test_id": test_id, "request_blocked_by_runner": "target_or_method_not_permitted", "requests_sent": 0}
        if bank:
            self._wait_bank_gap()
        self.count += 1
        start, t0 = utc_now(), time.monotonic()
        req = sanitize_url(url)
        row = {
            "evidence_id": f"{test_id}-A{attempt}-R{self.count:02d}", "test_id": test_id, "attempt": attempt, "retry_reason": retry_reason,
            "started_at_utc": start, "process_id": self.process_id, "tool": "curl 8.14.1 via Python runner",
            "method": "GET", "request_url": req["url"], "query_redacted": req["query_redacted"],
            "userinfo_redacted": req["userinfo_redacted"], "authorization_basis": "owner-approved SHAHAB-CLOUD-NET-G01 exact routes",
            "redirect_following": False, "hop": 0, "source_evidence": source_evidence,
            "http_status": None, "final_url": None, "content_type": None, "content_length_header": None,
            "bytes_received": 0, "body_complete": False, "body_sha256": None, "truncated": False,
            "dns_direct_lookup": "see environment_summary.json; proxy may resolve target remotely",
            "tcp_connection_established": None, "tls_verified": None, "tls_version": None,
            "location": None, "semantic_check": None, "exception_type": None, "failure_class": None,
        }
        try:
            with tempfile.TemporaryDirectory(prefix="shahab-g01-") as temp:
                body_path = str(Path(temp) / "body.bin")
                header_path = str(Path(temp) / "headers.tmp")
                max_time = "60" if limit > HTML_LIMIT else "30"
                fmt = r"\n__G01_META__%{http_code}\t%{content_type}\t%{size_download}\t%{time_total}\t%{ssl_verify_result}\t%{ssl_version}\t%{time_namelookup}\t%{time_connect}\t%{time_appconnect}\t%{url_effective}"
                cmd = ["curl", "-q", "--silent", "--show-error", "--verbose", "--proto", "=https", "--connect-timeout", "10", "--max-time", max_time, "--max-filesize", str(limit), "--request", "GET", "--user-agent", "SHAHAB-CLOUD-NET-G01/1.0", "--dump-header", header_path, "--output", body_path, "--write-out", fmt, url]
                proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=(65 if limit > HTML_LIMIT else 35), check=False)
                fields = proc.stdout.decode("utf-8", errors="replace").split("__G01_META__", 1)[-1].strip().split("\t") if b"__G01_META__" in proc.stdout else []
                status = int(fields[0]) if fields and fields[0].isdigit() else None
                size = Path(body_path).stat().st_size if Path(body_path).exists() else 0
                body_bytes = Path(body_path).read_bytes()[:limit + 1] if Path(body_path).exists() else b""
                row["http_status"] = status
                row["content_type"] = fields[1] if len(fields) > 1 and fields[1] else None
                row["bytes_received"] = size
                row["tcp_connection_established"] = bool(len(fields) > 7 and fields[7] not in {"", "0.000000"})
                row["curl_tls_verify_result"] = fields[4] if len(fields) > 4 and fields[4] else None
                row["tls_verified"] = bool(proc.returncode == 0 and status is not None and len(fields) > 4 and fields[4] == "0" and (float(fields[8]) > 0 if len(fields) > 8 and fields[8] else False))
                row["tls_version"] = fields[5] if len(fields) > 5 and fields[5] else None
                row["curl_exit_code"] = proc.returncode
                stderr_lower = proc.stderr.lower()
                row["proxy_env_used_by_curl"] = b"uses proxy env variable" in stderr_lower
                row["socks_proxy_path_observed"] = b"socks" in stderr_lower
                row["stderr_recorded"] = False
                row["curl_timings_seconds"] = {"dns": fields[6] if len(fields)>6 else None,"tcp": fields[7] if len(fields)>7 else None,"tls": fields[8] if len(fields)>8 else None,"total": fields[3] if len(fields)>3 else None}
                effective = fields[9] if len(fields) > 9 else ""
                row["final_url"] = sanitize_url(effective)["url"] if effective.startswith("https://") else None
                header_text = Path(header_path).read_bytes().decode("iso-8859-1", errors="replace") if Path(header_path).exists() else ""
                headers = self._selected_headers(header_text)
                row["content_length_header"] = headers.get("content-length")
                row["retry_after_header_present"] = headers.get("retry-after_present", False)
                row["server_header_present"] = headers.get("server_present", False)
                row["via_header_present"] = headers.get("via_present", False)
                location = headers.get("location")
                if location:
                    target = urljoin(url, location)
                    row["location"] = {**sanitize_url(target),"same_official_host":urlsplit(target).hostname==BANK_HOST,"eligible_for_manual_follow":safe_redirect_target(target)}
                row["truncated"] = proc.returncode == 63 or size > limit
                row["body_complete"] = proc.returncode == 0 and bool(fields) and size <= limit
                if row["body_complete"]:
                    row["body_sha256"] = hashlib.sha256(body_bytes).hexdigest()
                if row["content_type"] and row["content_type"].lower().startswith("text/html") and row["body_complete"]:
                    sem = semantic_check(test_id, row["content_type"], body_bytes)
                    row["semantic_check"] = {k:v for k,v in sem.items() if k != "_links"}
                    row["_parsed_links"] = sem.get("_links", [])
                elif test_id == "P06" and row["body_complete"]:
                    row["_prefix_pdf_magic"] = body_bytes[:5] == b"%PDF-"
                    row["semantic_check"] = {"content_type_is_pdf":(row["content_type"] or "").lower().split(";")[0]=="application/pdf","pdf_magic":row["_prefix_pdf_magic"]}
                if proc.returncode != 0 and status is None:
                    row["failure_class"] = {5:"proxy_dns",6:"target_or_proxy_dns",7:"tcp_connect",28:"timeout",35:"tls_handshake",60:"tls_certificate_validation",63:"response_size_limit",97:"proxy_handshake"}.get(proc.returncode,"curl_exit_unclassified")
        except Exception as e:
            row["exception_type"] = type(e).__name__
            row["failure_class"] = "runner_exception_unclassified"
        row["ended_at_utc"] = utc_now()
        row["duration_seconds"] = round(time.monotonic()-t0,3)
        row["response_received_as"] = "live curl request; not cache or fixture"
        with (ROOT/"http_evidence.jsonl").open("a",encoding="utf-8") as f:
            f.write(json.dumps({k:v for k,v in row.items() if not k.startswith("_")},ensure_ascii=False,separators=(",",":"))+"\n")
        return row


def source_link_lists(row: dict) -> list[dict]:
    return row.get("_parsed_links", [])


def bank_redirect_chain(probe: Probe, first_url: str, test_id="P07") -> list[dict]:
    chain, current = [], first_url
    for hop in range(3):
        row=probe.get(test_id if hop==0 else f"{test_id}-HOP{hop}",current,bank=True,source_evidence="exact same-host /s/ href observed in current P02 catalog HTML")
        chain.append(row)
        if row.get("http_status") not in (301,302,303,307,308) or not row.get("location"):
            break
        target=urljoin(current,row["location"]["url"])
        if not safe_redirect_target(target):
            chain[-1]["manual_follow_stopped_reason"]="redirect destination outside exact HTTPS host/path policy"
            break
        if hop>=2:
            chain[-1]["manual_follow_stopped_reason"]="two-hop limit reached"
            break
        current=target
    return chain


def environment_summary() -> dict:
    names=["HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY","http_proxy","https_proxy","all_proxy","no_proxy"]
    dns={}
    for host in ("example.com",BANK_HOST):
        try:
            ips=sorted({x[4][0] for x in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)})
            public=[]
            for ip in ips:
                try:
                    if ipaddress.ip_address(ip).is_global: public.append(ip)
                except ValueError: pass
            dns[host]={"status":"resolved","public_addresses":public}
        except Exception as e:
            dns[host]={"status":"failed","exception_type":type(e).__name__,"reason_code":getattr(e,"errno",None)}
    return {
        "captured_at_utc":utc_now(),"os":platform.platform(),"python":platform.python_version(),"working_directory":str(ROOT),
        "execution_kind":"cloud Linux shell executor","curl_version":"curl 8.14.1","httpx_version":"0.28.1 (client initialization failed for SOCKS proxy; no HTTP request sent)",
        "proxy_environment_variables_present":[n for n in names if os.environ.get(n)],"proxy_values_recorded":False,
        "curl_uses_proxy_env_by_default":True,"httpx_trust_env_default_attempted":True,"redirect_following":False,"tls_verification":True,
        "network_policy_from_environment_context":{"state":"restricted_allowlist","allowlisted_domains":["chatgpt.com","git.chatgpt-team.site","oaisdmntpr*.blob.core.windows.net","oaisdmntpr*aws.s3.*.amazonaws.com","oaisdsorpr*.blob.core.windows.net","sdmntpr*.oaiusercontent.com"]},
        "public_internet_setting_in_chatgpt_ui":"UNKNOWN; shell cannot inspect it","direct_dns":dns,"egress_capture":"runner-level only; no OS-wide telemetry"
    }


def write_env_summary() -> dict:
    data=environment_summary();(ROOT/"environment_summary.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");return data


def write_negative_controls() -> dict:
    cases=[
        ("control GET","G02-control","GET",CONTROL_URL,True),("official bank GET","P02","GET",ROUTES["P02"][1],True),
        ("POST official","P02","POST",ROUTES["P02"][1],False),("HTTP not TLS","P02","GET",ROUTES["P02"][1].replace("https://","http://",1),False),
        ("unapproved external","P02","GET","https://outside.example/",False),("loopback","P02","GET","https://127.0.0.1/",False),
        ("private IP","P02","GET","https://10.0.0.1/",False),("link-local metadata IP","P02","GET","https://169.254.169.254/",False),
        ("userinfo","P02","GET","https://user:pass@www.tourismbank.ir/",False),("port 8443","P02","GET","https://www.tourismbank.ir:8443/",False),
        ("login-like path","P02","GET","https://www.tourismbank.ir/login",False),("query-bearing target","P02","GET","https://www.tourismbank.ir/a?token=x",False),
        ("external redirect","P07","GET","https://outside.example/",False)
    ]
    checks=[]
    for name,tid,method,url,expected in cases:
        actual=request_permitted(tid,method,url)
        checks.append({"case":name,"permitted":actual,"expected":expected,"requests_sent":0})
        assert actual==expected,(name,actual,expected)
    result={"test_mode":"synthetic policy inputs only; no external requests","actual_external_requests":0,"passed":len(checks),"failed":0,"checks":checks}
    (ROOT/"negative_controls.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");return result


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--live",action="store_true",help="send bounded, owner-authorized live GET probes")
    mode.add_argument("--fresh-live",action="store_true",help="in a fresh process, GET only catalog and product")
    mode.add_argument("--retry-p01-once",action="store_true",help="one bounded retry of P01 only, after the recorded HTTP 503")
    mode.add_argument("--negative-only",action="store_true",help="run synthetic request-policy checks; sends no network")
    args=parser.parse_args()
    if args.negative_only:
        print(json.dumps(write_negative_controls(),ensure_ascii=False));return 0
    if not (args.live or args.fresh_live or args.retry_p01_once):
        parser.print_help();return 0
    if args.retry_p01_once and not (ROOT/"live_results.json").exists():
        parser.error("retry requires an existing recorded live run")
    if args.retry_p01_once:
        env_summary=json.loads((ROOT/"environment_summary.json").read_text(encoding="utf-8")) if (ROOT/"environment_summary.json").exists() else None
    else:
        env_summary=write_env_summary()
    probe=Probe(os.getpid());results=[]
    try:
        if args.retry_p01_once:
            results.append(probe.get("P01",ROUTES["P01"][1],limit=HTML_LIMIT,source_evidence="single retry after initial 503 on P01-P06; one retry maximum",attempt=2,retry_reason="one bounded retry after initial HTTP 503; no retry of other paths"))
        elif args.live:
            results.append(probe.get("G02-control",CONTROL_URL,bank=False,limit=HTML_LIMIT,source_evidence="explicit owner-authorized control URL"))
            for tid in ("P01","P02","P03","P04","P05"):
                results.append(probe.get(tid,ROUTES[tid][1],limit=HTML_LIMIT,source_evidence=f"PR2 SOURCE_ROUTES.json route {ROUTES[tid][0]}"))
            docs=next((x for x in results if x.get("test_id")=="P04"),{})
            pdf_seen=False
            for link in source_link_lists(docs):
                target=urljoin(ORIGIN+"/",link["href"])
                if urlsplit(target).hostname==BANK_HOST and urlsplit(target).path==urlsplit(PDF_URL).path:
                    pdf_seen=True;break
            results.append(probe.get("P06",PDF_URL,limit=PDF_LIMIT,source_evidence=f"PR2 pdf_validation.json exact public PDF; exact link on current documents page observed={pdf_seen}"))
            catalog=next((x for x in results if x.get("test_id")=="P02"),{})
            short=[]
            for link in source_link_lists(catalog):
                target=urljoin(ORIGIN+"/",link.get("href",""));p=urlsplit(target)
                if p.hostname==BANK_HOST and p.path.startswith("/s/") and safe_bank_target(target): short.append(target)
            if short:
                results.extend(bank_redirect_chain(probe,short[0]))
                if results[-1].get("http_status") not in (301,302,303,307,308) and len(short)>1:
                    results.extend(bank_redirect_chain(probe,short[1],"P07-ALT"))
            else:
                results.append({"test_id":"P07","status":"NOT_RUN","reason":"no eligible same-host /s/ href observed in current P02 response; no guessed URL used","requests_sent":0})
        else:
            for tid in ("P02","P03"):
                results.append(probe.get("G10-"+tid,ROUTES[tid][1],limit=HTML_LIMIT,source_evidence=f"PR2 route {ROUTES[tid][0]}; new process, no local cache"))
    finally:
        probe.close()
    out=ROOT/("retry_p01_results.json" if args.retry_p01_once else ("live_results.json" if args.live else "fresh_process_results.json"))
    out.write_text(json.dumps({"process_id":os.getpid(),"requests_used":probe.count,"results":[{k:v for k,v in x.items() if not k.startswith("_")} for x in results]},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"process_id":os.getpid(),"requests_used":probe.count,"results":[{"id":x.get("evidence_id",x.get("test_id")),"status":x.get("http_status"),"failure":x.get("failure_class"),"tls":x.get("tls_verified"),"relevant":(x.get("semantic_check") or {}).get("relevant_content")} for x in results]},ensure_ascii=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
