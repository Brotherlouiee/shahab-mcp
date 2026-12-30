"""Compare P12 form controls and cookie isolation with two real CDP contexts."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from bs4 import BeautifulSoup
from shahab_mcp_core.read_plan import controls


class BrowserContextOracle(unittest.TestCase):
    def test_form_controls_and_cookie_isolation_against_real_browser(self):
        node = shutil.which("node")
        self.assertIsNotNone(node, "Node.js is required only as the built-in CDP client for this test")
        script = Path(__file__).with_name("p12_browser_context_oracle.mjs")
        proc = subprocess.run([node, str(script)], capture_output=True, text=True, timeout=90)
        self.assertEqual(proc.returncode, 0, proc.stderr[-4000:])
        evidence = json.loads(proc.stdout)
        print("P12_BROWSER_ORACLE " + json.dumps({key: evidence[key] for key in ("browser", "browser_context_ids", "contexts")}, sort_keys=True))
        self.assertIn("Chrome/", evidence["browser"])
        self.assertEqual(evidence["contexts"]["first_cookie"], "ctx=alpha")
        self.assertEqual(evidence["contexts"]["second_cookie"], "")

        page = BeautifulSoup(evidence["form_html"], "html.parser")
        field = dict(kind="html", version=2, form="f", name="field",
                     attr="value", submitter=None)
        browser_values = [value for name, value in evidence["form_entries"] if name == "field"]
        self.assertEqual(controls(page, field), browser_values)

        submitter = field | {"name": "submit", "attr": "submit", "submitter": "s2"}
        product_submitter = controls(page, submitter)
        browser_submitter = [value for name, value in evidence["submitter_entries"]
                             if name == "submit"]
        self.assertEqual(product_submitter, browser_submitter)
        self.assertTrue(evidence["browser_context_ids"]["first"])
        self.assertTrue(evidence["browser_context_ids"]["second"])
        self.assertNotEqual(evidence["browser_context_ids"]["first"],
                            evidence["browser_context_ids"]["second"])
