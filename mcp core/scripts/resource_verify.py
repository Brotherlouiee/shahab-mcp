"""Trusted independent Host serialization helper, started behind native gate."""
import hashlib
import json
from pathlib import Path
import sys
from shahab_mcp_core.read_plan import encode_step
from shahab_mcp_core.read_resources import R2Budget,validate_resource_policy

request=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
rule,step=request["rule"],request["step"]
policy=validate_resource_policy(rule)
budget=R2Budget(policy)
token=budget.activate()
try:
    body=encode_step(rule,step,{v:rule["filters"][k] for k,v in step["mapping"].items()},
                     stage_budget=budget)[0]
    result=dict(size=len(body),sha256=hashlib.sha256(body).hexdigest())
    del body
finally:
    try:budget.close_managed()
    finally:budget.deactivate(token)
Path(sys.argv[2]).write_text(json.dumps(result),encoding="utf-8")
