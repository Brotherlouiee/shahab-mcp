"""G51 offline, scoped discovery and contact-evidence regression tests.

These fixtures exercise the real generic adapter and parser, not live acceptance.
"""
import json
from pathlib import Path
import tempfile
import unittest

import httpx
from pydantic import ValidationError

from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.parsers import parse_contact_channels
from shahab_mcp_core.profile import BankProfile, load_profile
from shahab_mcp_core.source import SourceClient


HTML = """<html><head><title>نشانی ادارات مرکزی | بانک نمونه</title></head>
<body><nav><a href="/contact">نشانی و تماس</a> <a href="/services">خدمات</a></nav>
<main><div class="address-building"><span>تهران، خیابان نمونه، پلاک 1005</span>
<span><a href="https://maps.example.org/map">لوکیشن</a></span></div>
<div class="address-building"><span>میدان نمونه، پلاک 81</span>
<span><a href="">لوکیشن</a></span></div>
<p>آدرس: خیابان بهار، پلاک 12</p>
<table><tr><th>نشانی</th><td>خیابان سرو، پلاک 3</td></tr></table>
<address>خیابان دوم، پلاک 2</address>
<span hidden>آدرس: نشانی پنهان، پلاک 999</span>
<a href="tel:02122330000">02122330000</a>
</main><footer>مرکز نمونه ارتباط ۰۲۱-۶۴۲۲</footer></body></html>"""


def document():
    base="https://sample.example.org"
    return dict(bank_id="sample",bank_name="Sample",tool_prefix="sample",
                official_domains=["sample.example.org"],base_url=base+"/",
                source_routes={"contact":[base+"/contact"],"services":[base+"/loans"]},
                category_routes={"loans":[base+"/loans"],"deposits":[base+"/deposit"]},
                category_aliases={"loans":["وام","تسهیلات","تأمین سرمایه در گردش"]},
                selectors={"contact_address":".address-building > span:first-child"},
                runtime={"cache_ttl_seconds":0,"max_redirects":0})


class G51ToolChoiceTests(unittest.TestCase):
    def test_address_parser_uses_local_evidence_not_title_or_nav(self):
        rows=parse_contact_channels(HTML.encode(),address_selector=".address-building > span:first-child")
        addresses={r["value"] for r in rows if r["channel_type"]=="address"}
        self.assertEqual(addresses,{"تهران، خیابان نمونه، پلاک 1005","میدان نمونه، پلاک 81",
                                    "خیابان بهار، پلاک 12","خیابان سرو، پلاک 3","خیابان دوم، پلاک 2"})
        self.assertEqual({r["value"] for r in rows if r["channel_type"]=="phone"},{"02122330000","021-6422"})
        self.assertFalse(any("لوکیشن" in row["value"] or "ادارات مرکزی" in row["value"] for row in rows))

    def test_no_selector_does_not_invent_address(self):
        raw=b"<html><head><title>Address directory</title></head><body><nav>Address list</nav><main>Products</main></body></html>"
        self.assertFalse(any(r["channel_type"]=="address" for r in parse_contact_channels(raw)))

    def test_profile_alias_uses_existing_category_identity_no_network(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"bank.json"
            path.write_text(json.dumps(document(),ensure_ascii=False),encoding="utf-8")
            profile=load_profile(path)
            seen=[]
            def fixture(req):
                seen.append(str(req.url))
                return httpx.Response(200,content=HTML.encode(),headers={"content-type":"text/html; charset=utf-8"})
            client=SourceClient(profile,transport=httpx.MockTransport(fixture))
            try:
                adapter=GenericBankAdapter(profile,client=client)
                en=adapter.call("categories",{"query":"loans"})
                fa=adapter.call("categories",{"query":"وام"})
                norm=adapter.call("categories",{"query":"تسهيلات"})
                self.assertEqual(en.status,"ok");self.assertEqual(fa.status,"ok");self.assertEqual(norm.status,"ok")
                self.assertEqual(en.data["items"],fa.data["items"])
                self.assertEqual(fa.data["items"],norm.data["items"])
                self.assertEqual(len(fa.data["items"]),1)
                self.assertEqual(fa.data["items"][0]["category_key"],"loans")
                self.assertEqual(adapter.call("categories",{"query":"غیرموجود"}).status,"not_found")
                self.assertEqual(seen,[],"configured alias is zero-network metadata")
                result=adapter.call("contact",{"channel_type":"address"})
                self.assertEqual(result.status,"ok")
                self.assertEqual(len(result.data["items"]),5)
                self.assertEqual(seen,["https://sample.example.org/contact"])
                self.assertTrue(all(x["source_url"]==seen[0] and len(x["source_sha256"])==64 for x in result.data["items"]))
            finally:
                client.close()

    def test_invalid_alias_cannot_invent_category(self):
        d=document()
        d["category_aliases"]={"missing":["وام"]}
        with self.assertRaises(ValidationError):
            BankProfile.model_validate(d)


if __name__=="__main__":
    unittest.main()
