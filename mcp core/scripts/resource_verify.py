"""Trusted independent Host serialization helper, started behind native gate."""
import hashlib
import json
from pathlib import Path
import sys
from shahab_mcp_core.read_plan import encode_step
from shahab_mcp_core.read_resources import R2Budget,validate_resource_policy,resource_policy_digest

request=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
rule,step=request["rule"],request["step"]
policy=validate_resource_policy(rule)
# Parent starts this helper only through the verified native startup gate.
# It returns a static-body commitment, never an admission or receipt.
budget=R2Budget(policy,admitted_envelope=dict(run=request["run"],contract=rule["contract"],
    policy_sha256=resource_policy_digest(policy),backend=policy["runtime_memory"]["backend"]))
token=budget.activate()
try:
    from shahab_mcp_core.read_schema import scope
    with scope(rule):
        body=encode_step(rule,step,{v:rule["filters"][k] for k,v in step["mapping"].items()},
                         stage_budget=budget)[0]
    result=dict(size=len(body),sha256=hashlib.sha256(body).hexdigest())
    del body
finally:
    try:budget.close_managed()
    finally:budget.deactivate(token)
Path(sys.argv[2]).write_text(json.dumps(result),encoding="utf-8")
