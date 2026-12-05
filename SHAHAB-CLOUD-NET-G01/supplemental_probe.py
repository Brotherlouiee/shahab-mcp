#!/usr/bin/env python3
"""One-shot, bounded, safe-by-default supplemental GET probes for G01."""
import argparse, hashlib, json, os, re, subprocess, tempfile, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
TARGETS={
 'P01-RECHECK':('https://www.tourismbank.ir/','owner-approved G01 Tourism Bank home route; one supplemental recheck'),
 'S01':('https://www.sb24.com/','saman-mcp/README.md at main: https://www.sb24.com; public official bank host recorded by project'),
 'M01':('https://www.bankmellat.ir/','public Bank Mellat official-site address cited in bank notice; domain references collected before probe; no account route'),
 'D01':('https://www.day24.ir/','Bank Day public website address reported from the bank IT/EBanking department; source documented in the final report; no account route'),
 'M02-CURRENT':('https://mellat.ir/','current replacement address reported for Bank Mellat public website; one public homepage GET only; no redirect follow')
}
LIMIT=4*1024*1024

def utc(): return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def redact_excerpt(raw):
 s=' '.join(raw.decode('utf-8','replace').split())
 tests=[('proxy_or_gateway_error',r'(?i)proxy error|upstream connect|gateway error|gateway timeout|connect error'),('access_policy',r'(?i)access denied|request blocked|not allowed|policy restriction'),('service_unavailable',r'(?i)service unavailable|temporarily unavailable'),('origin_server_error',r'(?i)internal server error|bad gateway|service is unavailable')]
 for label,pat in tests:
  if re.search(pat,s): return {'category':label,'sanitized_excerpt':re.sub(r'(?i)(https?://\S+|\b(?:\d{1,3}\.){3}\d{1,3}\b|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b)','[redacted]',s)[:240]}
 return {'category':'unclassified_nonempty' if s else 'empty','sanitized_excerpt':None}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--case',choices=list(TARGETS),help='send exactly one GET to this fixed public homepage');a=ap.parse_args()
 if not a.case: print('Safe default: no requests sent. Specify exactly one fixed --case only with current owner authorization.');return
 selected={a.case:TARGETS[a.case]}
 rows=[]
 for tid,(url,basis) in selected.items():
  host=urlsplit(url).hostname
  now=utc();start=time.monotonic()
  with tempfile.TemporaryDirectory(prefix='g01supp-') as td:
   body=Path(td)/'body';hdr=Path(td)/'hdr'
   fmt=r'\n__G01__%{http_code}\t%{content_type}\t%{size_download}\t%{time_total}\t%{ssl_verify_result}\t%{ssl_version}\t%{time_namelookup}\t%{time_connect}\t%{time_appconnect}\t%{url_effective}\t%{certs}'
   cmd=['curl','-q','--silent','--show-error','--verbose','--proto','=https','--connect-timeout','10','--max-time','30','--max-filesize',str(LIMIT),'--request','GET','--user-agent','SHAHAB-CLOUD-NET-G01-supplement/1.0','--dump-header',str(hdr),'--output',str(body),'--write-out',fmt,url]
   p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=35,check=False)
   out=p.stdout.decode('utf-8','replace');pre,sep,certs=out.partition('\t')
   # Parse fixed write-out fields before certificate chain. certs output, if present, is kept in memory only.
   fields=out.split('__G01__',1)[-1].split('\t',10) if '__G01__' in out else []
   status=int(fields[0]) if fields and fields[0].isdigit() else None
   size=body.stat().st_size if body.exists() else 0
   raw=body.read_bytes()[:LIMIT+1] if body.exists() else b''
   stderr=p.stderr.decode('utf-8','replace')
   # Capture CONNECT response only before cURL reports completion of the tunnel/TLS.
   connect_target='CONNECT '+host+':443'
   connect_seen=connect_target.lower() in stderr.lower()
   connect_status=None
   if connect_seen:
    tail=stderr[stderr.lower().find(connect_target.lower()):]
    boundary=re.search(r'(?im)^\* (?:CONNECT phase completed|CONNECT tunnel established|SSL connection using|TLSv[0-9])',tail)
    segment=tail[:boundary.start()] if boundary else tail[:3000]
    match=re.search(r'(?im)^[< ]+HTTP/\d(?:\.\d)?\s+(\d{3})\b',segment)
    if match: connect_status=int(match.group(1))
   low=stderr.lower()
   hs=hdr.read_text('iso-8859-1',errors='replace') if hdr.exists() else ''
   blocks=re.split(r'\r?\n\r?\n',hs)
   block=next((x for x in reversed(blocks) if x.startswith('HTTP/')), '')
   headers={}
   for line in block.splitlines()[1:]:
    if ':' in line:
     k,v=line.split(':',1);headers[k.lower().strip()]=v.strip()
   tls_result=fields[4] if len(fields)>4 and fields[4] else None
   appconnect=fields[8] if len(fields)>8 else None
   effective=fields[9] if len(fields)>9 else None
   # Extract certificate identifiers without retaining PEM. openssl output may expose only public certificate metadata.
   cert_summary={'pem_chain_available':bool(certs.strip()),'leaf_sha256_fingerprint':None,'subject_san_matches_target':None,'subject_summary':None,'issuer_summary':None,'not_before':None,'not_after':None,'openssl_parse':'not_attempted'}
   if '-----BEGIN CERTIFICATE-----' in out:
    pem=out[out.find('-----BEGIN CERTIFICATE-----'):]
    first=pem.split('-----END CERTIFICATE-----',1)[0]+'-----END CERTIFICATE-----\n'
    try:
     cp=subprocess.run(['openssl','x509','-noout','-subject','-issuer','-dates','-fingerprint','-sha256','-ext','subjectAltName'],input=first.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,check=False)
     txt=cp.stdout.decode('utf-8','replace');cert_summary['openssl_parse']='ok' if cp.returncode==0 else 'failed'
     for line in txt.splitlines():
      l=line.strip()
      if l.startswith('subject='): cert_summary['subject_summary']=l[:240]
      elif l.startswith('issuer='): cert_summary['issuer_summary']=l[:240]
      elif l.startswith('notBefore='): cert_summary['not_before']=l[10:]
      elif l.startswith('notAfter='): cert_summary['not_after']=l[9:]
      elif l.startswith('sha256 Fingerprint='): cert_summary['leaf_sha256_fingerprint']=l.split('=',1)[1]
      elif 'DNS:' in l: cert_summary['subject_san_matches_target']=bool(re.search(r'(?:^|[,\s])DNS:'+re.escape(host)+r'(?:[,\s]|$)',l))
    except Exception as e: cert_summary['openssl_parse']=type(e).__name__
   row={'evidence_id':tid+'-SUPP','test_id':tid,'attempt':1,'started_at_utc':now,'ended_at_utc':utc(),'duration_seconds':round(time.monotonic()-start,3),'process_id':os.getpid(),'tool':'curl 8.14.1 via Python; environment proxy enabled','method':'GET','request_url':url,'authorization_basis':basis,'redirect_following':False,'hop':0,'http_status':status,'content_type':fields[1] or None if len(fields)>1 else None,'bytes_received':size,'body_complete':p.returncode==0 and status is not None and size<=LIMIT,'body_sha256':hashlib.sha256(raw).hexdigest() if p.returncode==0 and status is not None and size<=LIMIT else None,'diagnostic':redact_excerpt(raw) if status and status>=400 else None,'curl_exit_code':p.returncode,'tls_verified':bool(p.returncode==0 and tls_result=='0' and appconnect and appconnect not in {'0','0.000000'}),'curl_tls_verify_result':tls_result,'tls_version':fields[5] or None if len(fields)>5 else None,'tls_certificate':cert_summary,'proxy_env_used_by_curl':b'uses proxy env variable' in p.stderr.lower(),'proxy_connect_tunnel_attempted':connect_seen or 'establish http proxy tunnel' in stderr.lower(),'proxy_connect_response_code':connect_status,'proxy_connect_response_code_capture':'captured only before tunnel/TLS completion; null means verbose trace did not expose a parseable CONNECT response','proxy_tunnel_established_for_http_response':bool(p.returncode==0 and status is not None and appconnect and appconnect not in {'0','0.000000'}),'proxy_endpoint_or_credentials_recorded':False,'redirect_location_present':bool(headers.get('location')),'redirect_target_host_same_as_requested':(urlsplit(headers['location']).hostname==host if headers.get('location') and '://' in headers['location'] else None),'response_headers_presence':{k+'_present':k in headers for k in ['server','via','retry-after','content-type','content-length','location']},'response_header_values_stored':False,'tcp_connected':bool(appconnect and len(fields)>7 and fields[7] not in {'','0.000000'}),'curl_timings_seconds':{'dns':fields[6] if len(fields)>6 else None,'tcp':fields[7] if len(fields)>7 else None,'tls':appconnect,'total':fields[3] if len(fields)>3 else None},'response_source':'live cURL GET; body and certificate PEM processed in temporary memory; no cache/fixture'}
   rows.append(row)
  if tid!='M01': time.sleep(1)
 out=ROOT/('supplemental_'+a.case.lower().replace('-','_')+'.jsonl');out.write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows),encoding='utf-8')
 print(json.dumps({'requests':len(rows),'results':[{'id':r['evidence_id'],'status':r['http_status'],'tls_verified':r['tls_verified'],'proxy_env':r['proxy_env_used_by_curl'],'tunnel_status':r.get('proxy_connect_response_code'),'cert_parse':r['tls_certificate']['openssl_parse'],'diagnostic':r['diagnostic']} for r in rows]},ensure_ascii=False))
if __name__=='__main__':main()
