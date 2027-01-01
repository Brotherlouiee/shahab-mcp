"""Compatibility smoke: actual Chromium sandbox inside isolated OCI worker.

No network/source request is issued. This cannot assert provider or production
acceptance; it proves browser executable/sandbox and the immutable package only.
"""
import hashlib
import os
import tempfile
import re
import subprocess
import json
import time
import urllib.request
from pathlib import Path


# Kernel must still deny chroot in the outside-namespace process.
try:
    os.chroot("/proc/self/fdinfo/")
except PermissionError:
    pass
else:
    raise RuntimeError("outer Worker unexpectedly possessed chroot capability")

digest_line = Path("/opt/shahab/browser-binary.sha256").read_text().split()
assert len(digest_line) == 2
binary = Path(digest_line[1])
assert binary.is_absolute() and binary.resolve()==binary and not binary.is_symlink()
assert hashlib.sha256(binary.read_bytes()).hexdigest() == digest_line[0]
# All writable browser state is private inside the approved tmpfs.
home = Path(tempfile.mkdtemp(prefix="chromium-home-"))
os.environ["HOME"] = str(home)
os.environ["XDG_CONFIG_HOME"] = str(home / "config")
os.environ["XDG_CACHE_HOME"] = str(home / "cache")

def browser_run(argv):
    result = subprocess.run(argv, capture_output=True, timeout=35)
    if result.returncode:
        # This is a local synthetic fixture with no external content/secrets.
        # Report only browser failure diagnostics to identify sandbox issues.
        print("Chromium diagnostic", result.stderr.decode("utf-8", "replace")[-1800:], flush=True)
        raise RuntimeError("Chromium sandbox startup failed")
    return result.stdout

args = [
    str(binary), "--headless=new", "--no-first-run", "--no-default-browser-check",
    "--disable-background-networking", f"--user-data-dir={home / 'profile'}",
    "--dump-dom",
]
# Intentionally no --no-sandbox, insecure certificates or stealth args.
html = browser_run([*args, "data:text/html,<title>ordinary-worker-fixture</title><p>ordinary-worker-fixture</p>"]).decode("utf-8")
assert "ordinary-worker-fixture" in html
# Headless --dump-dom returned an empty WebUI document even though the
# actual renderer startup succeeded. Read the Chromium-owned status page
# after its WebUI script renders, via local synthetic CDP only.
from websockets.sync.client import connect
profile = home / "sandbox-status-profile"
proc = subprocess.Popen([str(binary), "--headless=new", "--no-first-run", "--no-default-browser-check",
                         "--disable-background-networking", "--remote-debugging-port=0",
                         "--remote-debugging-address=127.0.0.1", f"--user-data-dir={profile}",
                         "chrome://sandbox"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    deadline=time.monotonic()+30
    portfile=profile/"DevToolsActivePort"
    while not portfile.is_file() and time.monotonic()<deadline and proc.poll() is None:
        time.sleep(.05)
    assert portfile.is_file(), "local Chrome DevTools did not start"
    port=int(portfile.read_text().splitlines()[0])
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    text=""; last_url=""; navigated=False
    while time.monotonic()<deadline:
        with opener.open(f"http://127.0.0.1:{port}/json/list",timeout=2) as response:
            targets=json.load(response)
        target=next((t for t in targets if t.get("type")=="page" and t.get("url")=="chrome://sandbox/"),None)
        if target is None:
            pages=[t for t in targets if t.get("type")=="page"]
            last_url=",".join(t.get("url","") for t in pages)[:200]
            if len(pages)==1 and not navigated:
                with connect(pages[0]["webSocketDebuggerUrl"],proxy=None,open_timeout=2,close_timeout=1) as ws:
                    ws.send(json.dumps({"id":2,"method":"Page.navigate","params":{"url":"chrome://sandbox/"}}))
                    while time.monotonic()<deadline:
                        msg=json.loads(ws.recv(timeout=2))
                        if msg.get("id")==2:
                            assert not msg.get("error") and not msg.get("result",{}).get("errorText"), "internal sandbox WebUI navigation failed"
                            navigated=True; break
            time.sleep(.1); continue
        with connect(target["webSocketDebuggerUrl"],proxy=None,open_timeout=2,close_timeout=1) as ws:
            ws.send(json.dumps({"id":1,"method":"Runtime.evaluate","params":{"expression":"document.body?.innerText || ''","returnByValue":True}}))
            while time.monotonic()<deadline:
                msg=json.loads(ws.recv(timeout=2))
                if msg.get("id")==1:
                    text=" ".join(msg.get("result",{}).get("result",{}).get("value","").split()); break
        if text and "seccomp" in text.lower(): break
        time.sleep(.1)
    print("Chromium internal sandbox report:",text[:1800],"last target:",last_url,flush=True)
    # Pinned Chromium WebUI requires user/SUID + PID and network namespaces
    # AND seccomp. No permissive inference from startup alone.
    assert re.search(r"Layer 1 Sandbox\s*:?\s*Namespace",text,re.I), "Chromium user namespace sandbox not verified"
    assert re.search(r"PID namespaces?\s*:?\s*Yes",text,re.I), "Chromium PID namespace sandbox not verified"
    assert re.search(r"Network namespaces?\s*:?\s*Yes",text,re.I), "Chromium network namespace sandbox not verified"
    assert re.search(r"Seccomp-BPF sandbox\s*:?\s*Yes",text,re.I), "Chromium seccomp sandbox not verified"
    assert "You are adequately sandboxed." in text, "Native Chromium security verdict missing"
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill(); proc.wait()
print("Pinned Chromium executable and native sandbox: verified in network-none OCI fixture")
