"""Compatibility smoke: actual Chromium sandbox inside isolated OCI worker.

No network/source request is issued. This cannot assert provider or production
acceptance; it proves browser executable/sandbox and the immutable package only.
"""
import hashlib
import os
import tempfile
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup

# Kernel must still deny chroot in the outside-namespace process.
try:
    os.chroot("/proc/self/fdinfo/")
except PermissionError:
    pass
else:
    raise RuntimeError("outer Worker unexpectedly possessed chroot capability")

binary = Path("/usr/lib/chromium/chromium")
digest_line = Path("/opt/shahab/browser-binary.sha256").read_text().split()
assert len(digest_line) == 2 and digest_line[1] == str(binary)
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
sandbox = browser_run([*args, "chrome://sandbox"])
text = " ".join(BeautifulSoup(sandbox, "html.parser").get_text(" ", strip=True).split())
# Require real report of Chromium's internal isolation; do not infer simply
# because the process starts as nonroot.
print("Chromium internal sandbox report:", text[:1800], flush=True)
assert re.search(r"PID namespaces?\s*:?\s*Yes", text, re.I), "Chromium PID namespace sandbox not verified"
assert re.search(r"Network namespaces?\s*:?\s*Yes", text, re.I), "Chromium network namespace sandbox not verified"
assert re.search(r"Seccomp-BPF sandbox\s*:?\s*Yes", text, re.I), "Chromium seccomp sandbox not verified"
print("Pinned Chromium executable and native sandbox: verified in network-none OCI fixture")
