from __future__ import annotations
import json
import sys
raw=sys.stdin.buffer.read()
obj=json.loads(raw.decode("utf-8-sig"))
query=obj["query"]
print(json.dumps({"input_bytes_hex":raw.hex(),"query":query,"codepoints":[ord(ch) for ch in query]},ensure_ascii=True))