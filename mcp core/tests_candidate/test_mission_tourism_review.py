"""Only offline review and local STDIO discovery. Never call a bank tool."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import prepare_tourism_20q as prep
from mcp import Client
from mcp.client.stdio import StdioServerParameters

class Review(unittest.TestCase):
    def proposal(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name).resolve()
        return root,prep.preview(root,(prep.owner.PAGE,prep.owner.PAGE,("TEST1","TEST2")))

    def test_only_exact_profile_checkouts(self):
        raw=(ROOT.parent/"tourism-mcp-g05/config/bank_profile.json").read_bytes()
        lf=raw.replace(b"\r\n",b"\n")
        self.assertEqual(prep.profile_bytes(lf),lf)
        self.assertEqual(prep.profile_bytes(lf.replace(b"\n",b"\r\n")),lf)
        for changed in (lf+b" ",lf.replace(b"\n",b"\r\n",1),lf.replace(b"tourism",b"other",1)):
            with self.assertRaises(ValueError):
                prep.profile_bytes(changed)

    def test_preview_and_pins(self):
        root,p=self.proposal()
        for i in range(3):
            pins=list(p[-1])
            pins[i]="0"*64
            with self.assertRaises(ValueError):
                prep.publish(p,pins)
        self.assertFalse(list(root.rglob("*approval.json")))
        self.assertFalse(list(root.glob("get-*")))
        self.assertFalse((root/"mixed.json").exists())
        self.assertFalse((root/"post/mission.json").exists())

    def test_changed_review_cannot_publish(self):
        root,p=self.proposal()
        (root/"review.json").write_text("{}",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"review changed"):
            prep.publish(p,p[-1])
        self.assertFalse(list(root.glob("get-*")))
        self.assertFalse((root/"post/mission.json").exists())

    def test_exact_discovery_no_dispatch(self):
        root,p=self.proposal()
        inv=prep.publish(p,p[-1])
        self.assertEqual(len(inv["get_sessions"]),20)
        self.assertEqual(inv["post_actions"][0]["arguments"],{"province":"8","city":"1110"})
        self.assertEqual(inv["post_actions"][0]["tool"],"tourism_branches")
        self.assertTrue(all(x["bank_id"]=="tourism" and {t["name"] for t in x["tools"]}==
            {"tourism_"+n for n in prep.TOOLS} for x in inv["get_sessions"]))
        with self.assertRaises(ValueError):
            prep.publish(p,p[-1])
        sample='mcp:\n  commands:\n    - channel: main\n      command: "unified_local_runtime.py --discovery-only"\n'
        command=prep.tunnel(sample,root/"mixed.json",p[-1][2]).decode()
        prefix='mcp:\n  commands:\n    - channel: main\n      command: '
        self.assertTrue(command.startswith(prefix))
        self.assertEqual(json.loads(command[len(prefix):]),
            '"{}" -I -B "{}" --manifest "{}" --manifest-sha256 {}'.format(
                Path(sys.executable).as_posix(),prep.rt.HERE.as_posix(),(root/"mixed.json").as_posix(),p[-1][2]))
        self.assertIn("--manifest-sha256",command)
        self.assertNotIn("--discovery-only",command)
        async def run():
            params=StdioServerParameters(command=sys.executable,args=["-I","-B",str(prep.rt.HERE),
                "--manifest",str(root/"mixed.json"),"--manifest-sha256",p[-1][2]],cwd=str(ROOT))
            async with Client(params,read_timeout_seconds=45) as c:
                result=(await c.call_tool("list_routes",{})).structured_content
                self.assertEqual(result["status"],"ok")
                self.assertEqual(result["data"],inv)
        asyncio.run(run())
        for pattern in ("dispatch.started","mixed-claimed-*","claimed-*","audit.jsonl"):
            self.assertFalse(list(root.rglob(pattern)))
