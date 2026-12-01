"""W04 public-content acceptance using hash-verified offline source replay."""
from __future__ import annotations
import asyncio
import os
from pathlib import Path
import sys
import unittest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/"test-state-w04-public-content"

def params():
    env=dict(os.environ)
    env["SAMAN_MCP_OFFLINE"]="1"
    env["SAMAN_MCP_REPLAY_DIR"]=str(ROOT/"evidence"/"raw")
    env["SAMAN_MCP_STATE_DIR"]=str(STATE)
    env["PYTHONPATH"]=str(ROOT/"src")
    return StdioServerParameters(command=sys.executable,args=["-m","saman_mcp.server"],cwd=str(ROOT),env=env)

class W04PublicContentTests(unittest.TestCase):
    def test_news_documents_rss_contact_branches_and_faq(self):
        async def run():
            async with Client(params(),read_timeout_seconds=45) as client:
                tools=await client.list_tools(); self.assertEqual(len(tools.tools),15)
                news=(await client.call_tool("sb_news",{"limit":20})).structured_content
                dated=next((x for x in news["data"]["news"] if x.get("published_at")),None)
                self.assertIsNotNone(dated,news)
                date=dated["published_at"]
                date_filter=(await client.call_tool("sb_news",{"from_date":date,"to_date":date,"limit":20})).structured_content
                self.assertTrue(date_filter["data"]["news"],date_filter)
                self.assertTrue(all(x.get("published_at")==date for x in date_filter["data"]["news"]))
                captured=next((x for x in news["data"]["news"] if x["page_id"]=="41736aad7372584e02a9"),None)
                self.assertIsNotNone(captured,news)
                article=(await client.call_tool("sb_read_page",{"page_id":captured["page_id"],"max_chars":3000})).structured_content
                docs=(await client.call_tool("sb_documents",{})).structured_content
                rss=(await client.call_tool("sb_rss",{})).structured_content
                contact=(await client.call_tool("sb_contact",{})).structured_content
                branch_all=(await client.call_tool("sb_branches",{"limit":200})).structured_content
                branch_tehran=(await client.call_tool("sb_branches",{"province":"تهران","limit":200})).structured_content
                branch_city=(await client.call_tool("sb_branches",{"city":"آبادان","limit":20})).structured_content
                branch_unknown=(await client.call_tool("sb_branches",{"city":"این-شهر-وجود-ندارد","limit":20})).structured_content
                faq=(await client.call_tool("sb_faq",{"limit":150})).structured_content
                cat=next((x for x in faq["data"]["categories"] if x["title"]=="تسهیلات"),None)
                self.assertIsNotNone(cat,faq)
                faq_filtered=(await client.call_tool("sb_faq",{"category_id":cat["category_id"],"limit":150})).structured_content
                faq_service=(await client.call_tool("sb_faq",{"service_id":"unverified-service-id"})).structured_content
                return news,date_filter,article,docs,rss,contact,branch_all,branch_tehran,branch_city,branch_unknown,faq,faq_filtered,faq_service,cat
        news,date_filter,article,docs,rss,contact,branch_all,branch_tehran,branch_city,branch_unknown,faq,faq_filtered,faq_service,cat=asyncio.run(run())
        self.assertEqual(news["status"],"ok"); self.assertEqual(len(news["data"]["news"]),4)
        self.assertTrue(news["sources"]); self.assertEqual(date_filter["coverage"]["dates_filtered"],True)
        self.assertEqual(article["status"],"ok"); self.assertTrue(article["data"]["text"]); self.assertTrue(article["sources"])
        self.assertEqual(docs["status"],"ok"); self.assertTrue(docs["data"]["documents"]); self.assertTrue(docs["sources"])
        self.assertTrue(all(row["document_id"] and row["download_url"].startswith("https://www.sb24.com/")
                            for row in docs["data"]["documents"]))
        self.assertEqual(rss["status"],"partial"); self.assertEqual(len(rss["data"]["feeds"]),1); self.assertTrue(rss["sources"])
        self.assertFalse(rss["coverage"]["xml_feed_validated"])
        self.assertEqual(contact["status"],"ok"); self.assertEqual(len(contact["data"]["channels"]),1)
        channel=contact["data"]["channels"][0]
        self.assertEqual(channel["phone"],"0216422"); self.assertEqual(channel["email"],None)
        self.assertEqual(len(channel["source_evidence"]),2)
        self.assertEqual(branch_all["coverage"]["matched"],70)
        all_rows=branch_all["data"]["branches"]
        self.assertEqual(len({x["branch_id"] for x in all_rows}),70)
        self.assertTrue(all(x["source_url"] and x["city"] and x["address"] for x in all_rows))
        self.assertEqual(branch_tehran["coverage"]["matched"],20)
        self.assertTrue(all(x["province"]=="تهران" for x in branch_tehran["data"]["branches"]))
        self.assertEqual(branch_city["coverage"]["matched"],1)
        self.assertIsNone(branch_city["data"]["branches"][0]["province"])
        self.assertEqual(branch_unknown["status"],"not_found")
        self.assertEqual(branch_unknown["coverage"]["matched"],0)
        self.assertTrue(branch_unknown["sources"])
        self.assertEqual(faq["coverage"]["matched"],102)
        self.assertEqual(faq["coverage"]["category_count"],8)
        self.assertEqual(faq["coverage"]["category_mapped_pairs"],102)
        self.assertEqual(faq_filtered["coverage"]["matched"],7)
        self.assertTrue(all(x["category_id"]==cat["category_id"] for x in faq_filtered["data"]["faqs"]))
        self.assertEqual(faq_service["status"],"not_supported")

if __name__=="__main__": unittest.main(verbosity=2)
