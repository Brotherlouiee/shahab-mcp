"""Real isolated Chromium DNR defense-in-depth experiment; not product authority.

A synthetic loopback HTTP server exists only inside network-none Docker CI.
No public host, credential, user browser, TLS exception, or C02 is used. The
extension has static declarative rules, no script, host access or cookie API.
Prove that writes and alternate socket protocols cannot reach the fixture
server even when a permitted GET uses the identical path. This does not
prove per-request signed Host admission or positive Qavanin acceptance.
"""
from __future__ import annotations

import json
import os
import hashlib
import subprocess
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from websockets.sync.client import connect
from shahab_mcp_core.ordinary_browser_projection import VISIBLE_DOM_EXPRESSION, project_initial_public_dom
from shahab_mcp_core.ordinary_browser_native_guard import (NativeGuardPlan, _rules_for, _manifest, _encode, materialize_native_guard, verify_native_guard_report, GUARD_VERIFICATION_URL)

PIN=Path("/opt/shahab/browser-binary.sha256").read_text().split()
assert len(PIN)==2
BROWSER=Path(PIN[1])
assert BROWSER.is_absolute() and BROWSER.resolve()==BROWSER and not BROWSER.is_symlink()
assert hashlib.sha256(BROWSER.read_bytes()).hexdigest()==PIN[0]
seen=[]
lock=threading.Lock()

# To exercise the actual network stack, deliberately include denied attempts
# to the same allowed URL; success requires not a single disallowed server hit.
HTML=b"""<!doctype html><html><head><title>fixture title</title></head><body>fixture<a href="/allowed">fixture read label</a><script>
(async()=>{
 let result={};
 async function read(label,path,opts){try{let r=await fetch(path,opts);result[label]=await r.text();}
 catch(e){result[label]='blocked';}}
 await read('allowed','/allowed');
 await read('forbidden','/forbidden');
 await read('write','/allowed',{method:'POST',body:'forbidden'});
 result.beaconQueued=navigator.sendBeacon('/allowed','forbidden');
 await new Promise(resolve=>{let w=new WebSocket('ws://'+location.host+'/allowed');
 w.onerror=()=>{result.ws='blocked';resolve();};w.onopen=()=>{result.ws='opened';w.close();resolve();};
 setTimeout(()=>{if(!result.ws){result.ws='timeout';resolve();}},2000);});
 await new Promise(resolve=>{
 const code=`onmessage=async()=>{let o={};for(const method of ['GET','POST']){try{let r=await fetch(location.origin+'/allowed',{method});o[method]=await r.text();}catch(e){o[method]='blocked';}}postMessage(o);}`;
 // Blob worker's location.origin may be opaque, so use exact fixture origin provided by this page.
 const source=code.replace('location.origin',JSON.stringify(location.origin));
 const worker=new Worker(URL.createObjectURL(new Blob([source],{type:'application/javascript'})));
 worker.onmessage=e=>{result.worker=e.data;worker.terminate();resolve();};worker.onerror=()=>{result.worker='error';resolve();};worker.postMessage('go');
 setTimeout(()=>{if(!result.worker){result.worker='timeout';worker.terminate();resolve();}},2000);
 });
 document.body.dataset.result=JSON.stringify(result);
})();</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        with lock:seen.append((self.command,self.path,self.headers.get("Upgrade","")))
        payload=HTML if self.path=="/" else b"fixture-read"
        self.send_response(200);self.send_header("Content-Type","text/html" if self.path=="/" else "text/plain")
        self.send_header("Content-Length",str(len(payload)));self.end_headers();self.wfile.write(payload)
    def do_POST(self):
        with lock:seen.append((self.command,self.path,self.headers.get("Upgrade","")))
        self.send_response(200);self.send_header("Content-Length","0");self.end_headers()
    def log_message(self,*args):pass


def main():
    # Only fixture. No external routes: the outer CI already checks isolation.
    assert set(x.name for x in Path('/sys/class/net').iterdir())=={'lo'}
    assert os.geteuid()!=0
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    origin=f"http://127.0.0.1:{server.server_address[1]}"
    with tempfile.TemporaryDirectory(prefix='native-guard-fixture-') as temp:
        home=Path(temp);ext=home/'extension';ext.mkdir();profile=home/'profile'
        # Exercise the same native compiler/materializer as the product.
        # Local origin is a deliberately synthetic CI fixture, never a signed
        # public profile or source request.
        rules=_encode(_rules_for(origin,[("/",(),("main_frame",),("GET",)),
                                        ("/allowed",(),("xmlhttprequest",),("GET","OPTIONS"))]))
        plan=NativeGuardPlan("0"*64,_encode(_manifest()),rules,hashlib.sha256(rules).hexdigest())
        materialize_native_guard(plan,ext)
        env=dict(os.environ,HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_CACHE_HOME=str(home/'cache'))
        proc=subprocess.Popen([str(BROWSER),'--headless=new','--no-first-run','--no-default-browser-check',
              '--disable-background-networking','--disable-sync','--disable-component-update','--disable-quic',
              '--force-webrtc-ip-handling-policy=disable_non_proxied_udp',
              f'--disable-extensions-except={ext}',f'--load-extension={ext}',
              '--remote-debugging-port=0','--remote-debugging-address=127.0.0.1',f'--user-data-dir={profile}',
              'about:blank'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+25;portfile=profile/'DevToolsActivePort'
            while not portfile.is_file() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.05)
            assert portfile.is_file(),'Chromium fixture did not start'
            port=int(portfile.read_text().splitlines()[0]);opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            target=None
            while target is None and time.monotonic()<deadline:
                with opener.open(f'http://127.0.0.1:{port}/json/list',timeout=2) as resp:pages=json.load(resp)
                target=next((t for t in pages if t.get('type')=='page'),None)
                if target is None:time.sleep(.1)
            assert target is not None
            with connect(target['webSocketDebuggerUrl'],proxy=None,open_timeout=2,close_timeout=1) as ws:
                i=0
                def call(method,params):
                    nonlocal i;i+=1
                    ws.send(json.dumps({'id':i,'method':method,'params':params}))
                    while time.monotonic()<deadline:
                        msg=json.loads(ws.recv(timeout=2))
                        if msg.get('id')==i:return msg
                    raise RuntimeError('fixture_timeout')
                assert not call('Page.navigate',{'url':GUARD_VERIFICATION_URL}).get('error')
                report=""
                while time.monotonic()<deadline:
                    r=call('Runtime.evaluate',{'expression':"document.body?.innerText || ''",'returnByValue':True})
                    report=r.get('result',{}).get('result',{}).get('value','')
                    if verify_native_guard_report(plan,report):break
                    time.sleep(.1)
                assert verify_native_guard_report(plan,report),"actual native guard identity/rules unverified"
                print("Native guard exact enabled rules and SHA verified",flush=True)
                assert not call('Page.navigate',{'url':origin+'/'}).get('error')
                result=None
                while time.monotonic()<deadline:
                    r=call('Runtime.evaluate',{'expression':"document.body?.dataset.result || ''",'returnByValue':True})
                    value=r.get('result',{}).get('result',{}).get('value','')
                    if value:result=json.loads(value);break
                    time.sleep(.1)
                # Real isolated-world DOM projection, only synthetic fixture.
                frame=call("Page.getFrameTree",{}).get("result",{}).get("frameTree",{}).get("frame",{})
                world=call("Page.createIsolatedWorld",{"frameId":frame["id"],"worldName":"shahab-visible-public","grantUniveralAccess":False})
                context_id=world["result"]["executionContextId"]
                obs=call("Runtime.evaluate",{"expression":VISIBLE_DOM_EXPRESSION,"contextId":context_id,"returnByValue":True})
                projection=project_initial_public_dom(obs["result"]["result"]["value"],expected_url=origin+"/",ceiling=8192)
                assert projection and projection.data["title"]=="fixture title" and projection.data["visible_link_labels"]==["fixture read label"]
                assert origin not in str(projection.data)
                print("Synthetic real isolated-world DOM projection verified",flush=True)
            time.sleep(.2)
            with lock:witness=list(seen)
            print('Native guard synthetic witness:',result,witness,flush=True)
            assert result and result['allowed']=='fixture-read' and result['forbidden']=='blocked' and result['write']=='blocked'
            assert result['ws']=='blocked' and result['worker']=={'GET':'fixture-read','POST':'blocked'}
            assert sorted(witness)==sorted([('GET','/',''),('GET','/allowed',''),('GET','/allowed','')]),'unapproved wire request reached fixture'
        finally:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            server.shutdown();server.server_close();thread.join()
    print('Native Chromium guard read-only and alternate transport fixture PASS')

if __name__=='__main__':main()
