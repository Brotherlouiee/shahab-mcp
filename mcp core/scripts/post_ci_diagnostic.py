"""Print only error classes and stack positions, never local paths, input or exception text."""
from pathlib import Path
import re
import sys

lines=Path(sys.argv[1]).read_text(encoding="utf-8",errors="replace").splitlines()
frames=[]
for line in lines:
    where=re.search(r'line ([0-9]+), in ([a-zA-Z0-9_]+)',line)
    if where:
        frames.append(".".join(where.groups()))
    failed=re.match(r'(?:FAIL|ERROR): (test_[A-Za-z0-9_]+)',line)
    reason=re.match(r'^[ |+]*(?:[\w.]+\.)?([\w]+(?:Exception|Error|Group)):',line)
    if failed:
        print("::error::"+failed[1])
    if reason:
        print("::error::"+reason[1]+" "+",".join(frames[-6:]))
        frames.clear()
    state=re.search(r'IPC_STATE [A-Za-z]+ [A-Za-z0-9., ()-]{1,140}$',line)
    if state:
        print("::error::"+state[0])
