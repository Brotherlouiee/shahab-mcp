"""Compatibility smoke: actual Chromium sandbox inside isolated OCI worker.

No network/source request is issued. This cannot assert provider or production
acceptance; it proves browser executable/sandbox and the immutable package only.
"""
import hashlib
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup

binary = Path("/usr/lib/chromium/chromium")
digest_line = Path("/opt/shahab/browser-binary.sha256").read_text().split()
assert len(digest_line) == 2 and digest_line[1] == str(binary)
assert hashlib.sha256(binary.read_bytes()).hexdigest() == digest_line[0]
args = [
    str(binary), "--headless=new", "--no-first-run", "--no-default-browser-check",
    "--disable-background-networking", "--user-data-dir=/tmp/shahab-browser-ci",
    "--dump-dom",
]
# Intentionally no --no-sandbox, insecure certificates or stealth args.
html = subprocess.run(
    [*args, "data:text/html,<title>ordinary-worker-fixture</title><p>ordinary-worker-fixture</p>"],
    capture_output=True, check=True, timeout=35,
).stdout.decode("utf-8")
assert "ordinary-worker-fixture" in html
sandbox = subprocess.run([*args, "chrome://sandbox"], capture_output=True, check=True, timeout=35).stdout
text = " ".join(BeautifulSoup(sandbox, "html.parser").get_text(" ", strip=True).split())
# Require real report of Chromium's internal isolation; do not infer simply
# because the process starts as nonroot.
assert re.search(r"(?:Namespace sandbox|SUID sandbox)\s*:?\s*Yes", text, re.I), "Chromium namespace/SUID sandbox not verified"
assert re.search(r"Seccomp-BPF sandbox\s*:?\s*Yes", text, re.I), "Chromium seccomp sandbox not verified"
print("Pinned Chromium executable and native sandbox: verified in network-none OCI fixture")
