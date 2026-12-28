"""P04 compatibility regression; actual installed SDK/Host, no bank traffic."""
import asyncio,json,tempfile,unittest,sys,time
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from test_independent_mcp_launcher import command,FILTERS,TOOLS
from run_post_candidate import selection
class ReadContractDefaultTests(unittest.TestCase):
    def test_omitted_uses_reviewed_budget_explicit_unapproved_denied(self):
        async def exercise(work):
            async with Client(StdioServerParameters(command=sys.executable,args=command(work)),read_timeout_seconds=15) as client:
                tools=(await client.list_tools()).tools
                spec,=[t for t in TOOLS if t.name=="branches"]
                args={k:v for k,v in FILTERS.items() if k in spec.json_schema()["properties"]}
                rule=json.loads((work/"policy.json").read_bytes())["reads"][0]
                expected=selection(rule)["limit"]
                wrong=expected-1 if expected>1 else expected+1
                denied=(await client.call_tool("alpha_branches",{**args,"limit":wrong})).structured_content
                self.assertEqual(denied["status"],"blocked")
                audit=work/"audit.jsonl"
                self.assertFalse(audit.exists() and any(json.loads(x).get("event")=="reserved" for x in audit.read_text().splitlines()))
                result=(await client.call_tool("alpha_branches",args)).structured_content
                self.assertEqual(result["status"],"ok")
                self.assertEqual(result["data"]["items"],[{"code":"01"}])
                self.assertEqual(len(result["sources"]),1)
        with tempfile.TemporaryDirectory() as td:
            asyncio.run(exercise(Path(td)/"case"))
