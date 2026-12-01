from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys
import tempfile
import unittest

from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]
SERVICE_ID = lambda url: __import__("hashlib").sha256(("saman\0" + url).encode()).hexdigest()[:24]


class ServiceCatalogMCPTests(unittest.TestCase):
    def test_real_stdio_catalog_uses_observed_family_indexes_and_reads_details(self) -> None:
        async def exercise() -> None:
            with tempfile.TemporaryDirectory(prefix="saman-catalog-") as state_dir:
                env = dict(os.environ)
                env["PYTHONPATH"] = str(ROOT / "src")
                env["SAMAN_MCP_OFFLINE"] = "1"
                env["SAMAN_MCP_REPLAY_DIR"] = str(ROOT / "evidence" / "raw")
                env["SAMAN_MCP_STATE_DIR"] = state_dir
                params = StdioServerParameters(command=sys.executable, args=["-m", "saman_mcp.server"],
                                               cwd=str(ROOT), env=env)
                async with Client(params, read_timeout_seconds=45) as client:
                    listed = await client.list_tools()
                    self.assertEqual(len(listed.tools), 15)
                    result = (await client.call_tool("sb_services", {"category_id": "services", "limit": 100})).structured_content
                    self.assertEqual(result["freshness"], "offline")
                    self.assertTrue({"https://www.sb24.com/deposit/short-term",
                                     "https://www.sb24.com/deposit/long-term"} <=
                                    {row["url"] for row in result["sources"]})
                    data = result["data"]
                    families = {row["family_id"] for row in data["families"]}
                    self.assertEqual(families, {"loans", "deposits", "deposit_services", "guarantees",
                                                "savings_investments", "insurance", "digital_services", "payments"})
                    self.assertGreaterEqual(len(data["families"]), 10)
                    self.assertTrue({"https://www.sb24.com/deposit/short-term",
                                     "https://www.sb24.com/deposit/long-term"} <=
                                    {row["source_url"] for row in data["families"]})
                    self.assertGreaterEqual(len(data["services"]), 28)
                    self.assertTrue({"https://www.sb24.com/deposit/short-term",
                                     "https://www.sb24.com/deposit/long-term"} <=
                                    {row["source_url"] for row in data["services"]})
                    self.assertFalse(result["coverage"]["complete_catalog"])
                    payment_cards = [row for row in data["services"] if row["service_type"] == "official_service_card"]
                    self.assertEqual(len(payment_cards), 2)
                    self.assertTrue(all(row["destination_origin_verified"] is False for row in payment_cards))
                    guarantee = next(row for row in data["services"]
                                     if row["source_url"] == "https://www.sb24.com/guarantee")
                    self.assertIn("guarantees", guarantee["family_ids"])
                    self.assertTrue(guarantee["source_relations"])
                    loan_id = SERVICE_ID("https://www.sb24.com/sme/loans/working-capital/equipment-loan")
                    loan = (await client.call_tool("sb_service_details", {"service_id": loan_id})).structured_content
                    self.assertEqual(loan["data"]["financing_ratio"]["percentage"], 80)
                    self.assertEqual(loan["data"]["source_url"],
                                     "https://www.sb24.com/sme/loans/working-capital/equipment-loan")
                    index = next(row for row in data["services"]
                                 if row["source_url"] == "https://www.sb24.com/deposit/deposit-services")
                    details = (await client.call_tool("sb_service_details",
                                                       {"service_id": index["service_id"]})).structured_content
                    self.assertEqual(details["status"], "partial")
                    self.assertEqual(details["data"]["service_type"], "official_index")
                    self.assertEqual(details["data"]["source_url"],
                                     "https://www.sb24.com/deposit/deposit-services")

        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main(verbosity=2)
