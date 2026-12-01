from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from hashlib import sha256
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from saman_mcp.service_parser import parse_public_sections_html

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"evidence"/"raw"
SAMPLES={
 "deposit_services":("https://www.sb24.com/deposit/deposit-services/proxy","efa4024f04b19868b3dce00b98dbe522d4d6416605e000cb0944ce89fb693d1d"),
 "guarantees":("https://www.sb24.com/guarantee/miscellaneous-special-guarantee","8c840e90f3d34feb8dfa2d474aa1363f615104c2f4a0828c9edea5f66468dff4"),
 "insurance":("https://www.sb24.com/insurance/personal-insurance","18abdc4e460f04c93f825d0d3f078eb042a702932f382335379c035e38d0052f"),
 "savings_investments":("https://www.sb24.com/saving/certificate","533342b1d53ef202451e09ade9beaa7af03e5cc16d709b91813e64f7f0893f29"),
}

class PublicSectionParserTests(unittest.TestCase):
 def test_extracts_labeled_sections_with_hash_and_no_inferred_financial_fields(self):
  url,digest=SAMPLES["guarantees"];raw=(RAW/f"{digest}.body").read_bytes()
  result=parse_public_sections_html(raw,url=url,observed_at="2026-11-28T20:00:00Z",service_id="synthetic-id",title=None,family_id="guarantees")
  self.assertEqual(sha256(raw).hexdigest(),digest)
  self.assertEqual(result["section_schema"],"published_sections_v2")
  self.assertGreaterEqual(len(result["sections"]),3)
  self.assertEqual(result["source_sha256"],digest)
  self.assertTrue(all(section["evidence"]["source_sha256"]==digest for section in result["sections"]))
  self.assertNotIn("rate",result)
  self.assertEqual(result["completeness"],"observed_sections_only")

 def test_extracts_generic_card_content_tables_and_links(self):
  url,digest="https://www.sb24.com/e-services/e-banking","93c2ae2471015e0f6610ad798092a01319c275ce311a2256a0bc607aedc8df98"
  result=parse_public_sections_html((RAW/f"{digest}.body").read_bytes(),url=url,observed_at="2026-11-28T20:00:00Z",service_id="digital",title=None,family_id="digital_services")
  self.assertTrue(result and result["sections"])
  self.assertTrue(any(block["type"]=="paragraph" for section in result["sections"] for block in section["content"]))
  for family in ("insurance", "savings_investments"):
   url,digest=SAMPLES[family]; raw=(RAW/f"{digest}.body").read_bytes()
   result=parse_public_sections_html(raw,url=url,observed_at="2026-11-28T20:00:00Z",service_id="id",title=None,family_id=family)
   self.assertTrue(result and result["sections"],family)
   self.assertEqual(result["source_sha256"],digest)
   self.assertTrue(all(section["evidence"]["source_url"]==url for section in result["sections"]))
   self.assertNotIn("rate",result)
   self.assertTrue(any(block["type"]=="paragraph" for section in result["sections"] for block in section["content"]))

 def test_rejects_foreign_origin(self):
  with self.assertRaisesRegex(ValueError,"untrusted_service_detail_source"):
   parse_public_sections_html(b"<div class='more-desc'><div class='desc'>x</div></div>",url="https://example.com/x",observed_at="t",service_id="id",title="x",family_id="x")

class PublicSectionMcpReplayTests(unittest.TestCase):
 def test_mcp_stdio_lists_then_reads_official_captured_sections(self):
  with tempfile.TemporaryDirectory(prefix="saman-v4-sections-") as state:
   env=dict(os.environ);env["PYTHONPATH"]=str(ROOT/"src");env["SAMAN_MCP_REPLAY_DIR"]=str(RAW);env["SAMAN_MCP_STATE_DIR"]=state;env.pop("SAMAN_MCP_OFFLINE",None)
   params=StdioServerParameters(command=sys.executable,args=["-m","saman_mcp.server"],cwd=str(ROOT),env=env)
   async def exercise():
    async with Client(params,read_timeout_seconds=45) as client:
     tools=await client.list_tools();self.assertIn("sb_service_details",{tool.name for tool in tools.tools})
     for family,(url,digest) in SAMPLES.items():
      listed=(await client.call_tool("sb_services",{"category_id":family,"limit":20})).structured_content
      self.assertEqual(listed["status"],"ok",listed)
      row=next(item for item in listed["data"]["services"] if item["source_url"]==url)
      result=(await client.call_tool("sb_service_details",{"service_id":row["service_id"]})).structured_content
      self.assertEqual(result["status"],"partial")
      data=result["data"]
      self.assertEqual(data["section_schema"],"published_sections_v2")
      self.assertEqual(data["source_sha256"],digest)
      self.assertEqual(result["freshness"],"offline")
      self.assertGreater(result["coverage"]["published_sections"],0)
      self.assertIn("no family-specific financial meaning was inferred",result["warnings"][0])
     loan_list=(await client.call_tool("sb_services",{"category_id":"loans","limit":100})).structured_content
     loan_row=next(row for row in loan_list["data"]["services"] if row["source_url"].endswith("/equipment-loan"))
     loan=(await client.call_tool("sb_service_details",{"service_id":loan_row["service_id"]})).structured_content
     self.assertTrue(loan["coverage"]["structured_loan_fields"])
     self.assertEqual(loan["data"]["section_schema"],"published_sections_v2")
     self.assertTrue(loan["data"]["published_sections"])
     self.assertTrue(loan["data"]["field_status"])
     payment=(await client.call_tool("sb_services",{"category_id":"payments","limit":20})).structured_content
     self.assertEqual(payment["status"],"ok",payment)
     card=next(row for row in payment["data"]["services"] if row["service_type"]=="official_service_card")
     detail=(await client.call_tool("sb_service_details",{"service_id":card["service_id"]})).structured_content
     self.assertEqual(detail["data"]["service_type"],"official_service_card")
     self.assertFalse(detail["data"]["destination_origin_verified"])
     self.assertFalse(detail["coverage"]["destination_fetched"])
   asyncio.run(exercise())

if __name__=="__main__":unittest.main(verbosity=2)