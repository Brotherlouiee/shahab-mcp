from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import httpx
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.banking import BankingConfig, classify_service, classify_digital_system_candidate, category_identifier
from shahab_mcp_core.parsers import entity_id
from shahab_mcp_core.profile import BankProfile, load_profile
from shahab_mcp_core.registry import PublicRegistry, StateError
from shahab_mcp_core.source import SourceClient


def make_profile(root: Path, **updates):
    value = {
        "schema_version": 1,
        "bank_id": "sample_bank",
        "bank_name": "Sample Bank",
        "tool_prefix": "sample",
        "official_domains": ["bank.example.test"],
        "base_url": "https://bank.example.test/",
        "source_routes": {},
        "category_routes": {},
        "selectors": {},
        "runtime": {"state_dir": "state", "evidence_dir": "evidence"},
    }
    value.update(updates)
    path = root / "config" / "bank_profile.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return load_profile(path)


def witness(url="https://bank.example.test/source", digest="a" * 64, at="2026-12-03T10:00:00+00:00", **details):
    return {"source_url": url, "source_sha256": digest, "observed_at": at,
            "evidence_type": "controlled_fixture", "details": details}


class BankingDomainTests(unittest.TestCase):
    def test_generic_digital_system_candidate_is_conservative_and_unicode_safe(self):
        positives = [
            ("همراه\u200cبانک", "ارائه خدمات بانکی برای مشتریان"),
            ("اينترنت بانك", "خدمات بانکداری الکترونیک برای مشتریان"),
            ("Mobile banking", "Bank services available online"),
            ("Online banking", "Banking services for account holders"),
        ]
        for label, context in positives:
            with self.subTest(label=label):
                result = classify_digital_system_candidate(label, context, target_host_is_official=True)
                self.assertIsNotNone(result)
                self.assertEqual(result["candidate_status"], "unverified_candidate")
                self.assertFalse(result["identity_verified"])
                self.assertFalse(result["destination_verified"])
                self.assertFalse(result["capability_verified"])
        negatives = [
            ("سامانه", "خدمات بانکی برای مشتریان", True),
            ("سوالات متداول همراه بانک", "ارائه خدمات بانکی", True),
            ("خبر اینترنت بانک", "بانکداری الکترونیک", True),
            ("راهنمای استفاده از همراه بانک", "خدمات بانکی", True),
            ("همراه بانک", "متن عمومی بدون زمینه مرتبط", True),
            ("همراه بانک", "ارائه خدمات بانکی", False),
            ("Mobile banking FAQ", "Banking services", True),
        ]
        for label, context, official in negatives:
            with self.subTest(label=label, official=official):
                self.assertIsNone(classify_digital_system_candidate(label, context,
                                                                   target_host_is_official=official))

    def test_mcp_sdk_python_fields_and_unicode_payload_roundtrip(self):
        from mcp.types import CallToolResult, Tool
        from scripts.c05_sdk_collector import serialize_call_result
        tool = Tool.model_validate({"name": "sample_digital_systems", "inputSchema": {"type": "object"}})
        self.assertEqual(tool.input_schema, {"type": "object"})
        payload = {"status": "partial", "message": "سامانهٔ همراه بانک تأییدنشده است"}
        result = CallToolResult.model_validate({"content": [{"type": "text", "text": "پاسخ فارسی"}],
            "isError": False, "structuredContent": payload})
        self.assertFalse(result.is_error)
        self.assertEqual(result.structured_content, payload)
        encoded = result.model_dump(mode="json", by_alias=True)
        self.assertEqual(encoded["structuredContent"], payload)
        self.assertEqual(encoded["content"][0]["text"], "پاسخ فارسی")
        collected = serialize_call_result(result, provenance="offline_mocktransport")
        self.assertEqual(collected["provenance"], "offline_mocktransport")
        self.assertEqual(collected["is_error"], False)
        self.assertEqual(collected["structured_content"], payload)
        self.assertEqual(collected["content"][0]["text"], "پاسخ فارسی")
        error = CallToolResult.model_validate({"content": [{"type": "text", "text": "خطا"}], "isError": True})
        self.assertTrue(error.is_error)
        collected_error = serialize_call_result(error, provenance="unknown")
        self.assertEqual(collected_error["provenance"], "unknown")
        self.assertTrue(collected_error["is_error"])
        self.assertEqual(collected_error["content"][0]["text"], "خطا")

    def test_category_identity_is_semantic_stable_and_keeps_multiple_sources(self):
        with tempfile.TemporaryDirectory() as td:
            profile = make_profile(Path(td))
            registry = PublicRegistry(profile)
            url_a = "https://bank.example.test/shared"
            url_b = "https://bank.example.test/alternate"
            first = registry.put("categories", "category", url_a,
                {"title": "Facilities", "source_url": url_a, "source_sha256": "a" * 64,
                 "observed_at": "2026-12-03T10:00:00+00:00", "evidence_status": "observed",
                 "source_urls": [{"url": url_a, "source_url": url_a, "source_sha256": "a" * 64,
                                  "observed_at": "2026-12-03T10:00:00+00:00", "evidence_status": "observed"}]},
                "category_id", identity_key="loans")
            second = registry.put("categories", "category", url_b,
                {"title": "Credit products", "source_urls": [{"url": url_b, "source_url": url_b}]},
                "category_id", identity_key="loans")
            deposits = registry.put("categories", "category", url_a,
                {"title": "Deposits"}, "category_id", identity_key="deposits")
            self.assertEqual(first["category_id"], second["category_id"])
            self.assertEqual(first["category_id"], category_identifier("sample_bank", "loans"))
            self.assertNotEqual(first["category_id"], deposits["category_id"])
            self.assertEqual({x["url"] for x in second["source_urls"]}, {url_a, url_b})
            third = registry.put("categories", "category", url_a,
                {"title": "Facilities", "source_url": url_a, "source_sha256": None,
                 "observed_at": None, "evidence_status": "configured_not_fetched",
                 "source_urls": [{"url": url_a, "source_url": url_a, "source_sha256": None,
                                  "observed_at": None, "evidence_status": "configured_not_fetched"}]},
                "category_id", identity_key="loans")
            observed_a = next(x for x in third["source_urls"] if x["url"]==url_a)
            self.assertEqual(observed_a["source_sha256"], "a" * 64)
            self.assertEqual(third["evidence_status"], "observed")
            renamed = registry.put("categories", "category", "https://bank.example.test/renamed",
                {"title": "Renamed title"}, "category_id", identity_key="loans")
            self.assertEqual(renamed["category_id"], first["category_id"])
            reopened = PublicRegistry(profile)
            self.assertEqual(reopened.get("categories", first["category_id"])["title"], "Renamed title")
            self.assertEqual(len(reopened.values("categories")), 2)

    def test_v1_migration_preserves_ambiguous_legacy_ids_without_fake_mapping(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            url = "https://bank.example.test/shared"
            profile = make_profile(root, category_routes={
                "loans": [url], "deposits": [url]})
            legacy_id = entity_id("sample_bank", "category", url)
            state = root / "state" / "public-catalog.json"
            state.parent.mkdir(parents=True)
            state.write_text(json.dumps({"version": 1, "bank_id": "sample_bank", "updated_at": None,
                "pages": {}, "categories": {legacy_id: {"category_id": legacy_id, "bank_id": "sample_bank",
                    "url": url, "title": "Legacy category"}}, "services": {}, "documents": {},
                "feeds": {}, "external_references": {}}), encoding="utf-8")
            registry = PublicRegistry(profile)
            self.assertEqual(registry.get("categories", legacy_id)["identity_status"],
                             "legacy_semantic_key_unresolved")
            loans = registry.put("categories", "category", url, {"title": "Loans"},
                                 "category_id", identity_key="loans")
            deposits = registry.put("categories", "category", url, {"title": "Deposits"},
                                    "category_id", identity_key="deposits")
            persisted = json.loads(state.read_text(encoding="utf-8"))
            self.assertEqual(persisted["version"], 2)
            self.assertIn(legacy_id, persisted["categories"])
            self.assertNotEqual(legacy_id, loans["category_id"])
            self.assertNotEqual(legacy_id, deposits["category_id"])
            self.assertEqual(persisted["relations"], {})

    def test_typed_relations_validate_evidence_are_idempotent_and_retract_on_delete(self):
        with tempfile.TemporaryDirectory() as td:
            profile = make_profile(Path(td))
            registry = PublicRegistry(profile)
            category = registry.put("categories", "category", "https://bank.example.test/c",
                {"title": "Loans"}, "category_id", identity_key="loans")
            page = registry.put("pages", "page", "https://bank.example.test/page", {"title": "Index"}, "page_id")
            service = registry.put("services", "service", "https://bank.example.test/loan",
                {"title": "Loan"}, "service_id")
            edge = registry.put_relation("service_member_of_category", service["service_id"],
                                          category["category_id"], witness())
            same = registry.put_relation("service_member_of_category", service["service_id"],
                                          category["category_id"], witness())
            registry.put_relation("service_member_of_category", service["service_id"],
                                  category["category_id"], witness(digest="b" * 64))
            self.assertEqual(edge["relation_id"], same["relation_id"])
            self.assertEqual(len(registry.relations(source_id=service["service_id"])), 1)
            self.assertEqual(len(registry.relations(source_id=service["service_id"])[0]["witnesses"]), 2)
            page_edge = registry.put_relation("page_belongs_to_category", page["page_id"],
                category["category_id"], witness())
            self.assertEqual(registry.relations(target_id=category["category_id"])[0]["relation_id"], edge["relation_id"])
            with self.assertRaisesRegex(StateError, "relation_type_invalid"):
                registry.put_relation("invented", service["service_id"], category["category_id"], witness())
            with self.assertRaisesRegex(StateError, "endpoint_missing_or_cross_bank"):
                registry.put_relation("page_mentions_service", page["page_id"], "missing", witness())
            other_profile = make_profile(Path(td) / "other", bank_id="other_bank", tool_prefix="other")
            other_category = PublicRegistry(other_profile).put("categories", "category",
                "https://bank.example.test/c", {"title": "Loans"}, "category_id", identity_key="loans")
            with self.assertRaisesRegex(StateError, "endpoint_missing_or_cross_bank"):
                registry.put_relation("service_member_of_category", service["service_id"],
                                      other_category["category_id"], witness())
            with self.assertRaisesRegex(StateError, "witness_invalid"):
                registry.put_relation("service_member_of_category", service["service_id"],
                                      category["category_id"], None)
            with self.assertRaisesRegex(StateError, "witness_hash_invalid"):
                registry.put_relation("page_belongs_to_category", page["page_id"], category["category_id"], witness(digest="bad"))
            with self.assertRaisesRegex(StateError, "witness_source_invalid"):
                registry.put_relation("page_belongs_to_category", page["page_id"], category["category_id"],
                                      witness(url="https://unlisted.example/source"))
            self.assertTrue(registry.retract_relation(page_edge["relation_id"], reason="fixture changed"))
            self.assertFalse(registry.relations(relation_type="page_belongs_to_category"))
            self.assertTrue(registry.relations(include_non_current=True, relation_type="page_belongs_to_category"))
            self.assertTrue(registry.delete_entity("services", service["service_id"], reason="fixture cleanup"))
            restarted = PublicRegistry(profile)
            self.assertFalse(restarted.relations(source_id=service["service_id"]))
            retained = restarted.relations(source_id=service["service_id"], include_non_current=True)
            self.assertEqual(len(retained), 1)
            self.assertEqual(retained[0]["validity_status"], "retracted")

    def test_registry_instance_refresh_detects_timestamp_collision(self):
        import os
        with tempfile.TemporaryDirectory() as td:
            profile = make_profile(Path(td))
            left, right = PublicRegistry(profile), PublicRegistry(profile)
            category = left.put("categories", "category", "https://bank.example.test/c",
                {"title": "Loans"}, "category_id", identity_key="loans")
            service = left.put("services", "service", "https://bank.example.test/loan",
                {"title": "Loan"}, "service_id")
            # Load the initial file in right so its cached state is stale but valid.
            right.get("services", service["service_id"])
            # Keep right's cached timestamp equal to the file timestamp after left's
            # first relation write, simulating coarse timestamp resolution/collision.
            stale_ns = right._loaded_mtime_ns
            left.put_relation("service_member_of_category", service["service_id"],
                category["category_id"], witness(digest=f"{0:064x}", sequence=0))
            stat = left.path.stat()
            os.utime(left.path, ns=(stat.st_atime_ns, stale_ns))
            right.put_relation("service_member_of_category", service["service_id"],
                category["category_id"], witness(digest=f"{1:064x}", sequence=1))
            reopened = PublicRegistry(profile)
            edge = reopened.relations(source_id=service["service_id"])[0]
            self.assertEqual({x["details"]["sequence"] for x in edge["witnesses"]}, {0, 1})

    def test_relation_witness_updates_from_registry_instances_are_not_lost_in_process(self):
        from concurrent.futures import ThreadPoolExecutor
        with tempfile.TemporaryDirectory() as td:
            profile = make_profile(Path(td))
            left, right = PublicRegistry(profile), PublicRegistry(profile)
            category = left.put("categories", "category", "https://bank.example.test/c",
                {"title": "Loans"}, "category_id", identity_key="loans")
            service = left.put("services", "service", "https://bank.example.test/loan",
                {"title": "Loan"}, "service_id")
            registries = [left, right] * 10
            def write(index_registry):
                index, registry = index_registry
                return registry.put_relation("service_member_of_category", service["service_id"],
                    category["category_id"], witness(digest=f"{index:064x}", sequence=index))
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(write, enumerate(registries)))
            reopened = PublicRegistry(profile)
            edge = reopened.relations(source_id=service["service_id"])[0]
            self.assertEqual(len(edge["witnesses"]), 20)
            self.assertEqual(len({x["details"]["sequence"] for x in edge["witnesses"]}), 20)

    def test_category_deletion_scrubs_references_and_retracts_relations(self):
        with tempfile.TemporaryDirectory() as td:
            profile = make_profile(Path(td))
            registry = PublicRegistry(profile)
            category = registry.put("categories", "category", "https://bank.example.test/c",
                {"title": "Loans"}, "category_id", identity_key="loans")
            page = registry.put("pages", "page", "https://bank.example.test/page",
                {"title": "Index", "category_id": category["category_id"],
                 "category_ids": [category["category_id"]]}, "page_id")
            edge = registry.put_relation("page_belongs_to_category", page["page_id"],
                                         category["category_id"], witness())
            self.assertTrue(registry.delete_entity("categories", category["category_id"], reason="fixture cleanup"))
            cleaned = registry.get("pages", page["page_id"])
            self.assertIsNone(cleaned["category_id"])
            self.assertEqual(cleaned["category_ids"], [])
            self.assertEqual(cleaned["category_identity_status"], "category_deleted")
            restarted = PublicRegistry(profile)
            self.assertFalse(restarted.relations(relation_type="page_belongs_to_category"))
            self.assertEqual(restarted.relations(include_non_current=True,
                relation_type="page_belongs_to_category")[0]["relation_id"], edge["relation_id"])

    def test_reserved_document_and_system_relation_types_are_ready(self):
        with tempfile.TemporaryDirectory() as td:
            registry = PublicRegistry(make_profile(Path(td)))
            service = registry.put("services", "service", "https://bank.example.test/loan",
                {"title": "Loan"}, "service_id")
            document = registry.put("documents", "document", "https://bank.example.test/terms.pdf",
                {"title": "Terms"}, "document_id")
            system = registry.put("systems", "system", "https://bank.example.test/system",
                {"title": "Online system"}, "system_id")
            doc_edge = registry.put_relation("service_has_document", service["service_id"],
                document["document_id"], witness())
            system_edge = registry.put_relation("service_uses_system", service["service_id"],
                system["system_id"], witness())
            self.assertEqual(registry.relations(relation_type="service_has_document")[0]["relation_id"],
                             doc_edge["relation_id"])
            self.assertEqual(registry.relations(relation_type="service_uses_system")[0]["relation_id"],
                             system_edge["relation_id"])

    def test_classification_is_rule_based_multi_category_unknown_and_conflict_safe(self):
        config = BankingConfig.model_validate({"service_classification_rules": [
            {"rule_id": "loan_rule", "service_type": "loan", "source_routes": ["services"],
             "title_terms": ["تسهیلات"], "category_keys": ["loans"], "primary_category_key": "loans"},
            {"rule_id": "deposit_rule", "service_type": "deposit", "source_routes": ["services"],
             "title_terms": ["سپرده"], "category_keys": ["deposits"], "primary_category_key": "deposits"},
            {"rule_id": "saving_rule", "service_type": "deposit", "source_routes": ["services"],
             "title_terms": ["پس‌انداز"], "category_keys": ["savings"]},
        ]})
        loan = classify_service("تسهیلات مسکن", "services", config.service_classification_rules)
        self.assertEqual((loan["service_type"], loan["category_keys"], loan["primary_category_key"]),
                         ("loan", ["loans"], "loans"))
        multi = classify_service("سپرده پس‌انداز", "services", config.service_classification_rules)
        self.assertEqual(multi["service_type"], "deposit")
        self.assertEqual(set(multi["category_keys"]), {"deposits", "savings"})
        self.assertEqual(multi["primary_category_key"], "deposits")
        unknown = classify_service("خدمت ناشناخته", "services", config.service_classification_rules)
        self.assertEqual((unknown["service_type"], unknown["classification_status"]), ("unclassified", "unclassified"))
        conflict = classify_service("تسهیلات سپرده", "services", config.service_classification_rules)
        self.assertEqual((conflict["service_type"], conflict["classification_status"]), ("unclassified", "conflict"))

    def test_bank_profile_without_rules_remains_valid_and_rejects_bad_rule_targets(self):
        self.assertEqual(BankProfile.model_validate({"bank_id": "sample_bank", "bank_name": "Sample",
            "tool_prefix": "sample", "official_domains": ["bank.example.test"],
            "base_url": "https://bank.example.test/"}).banking.service_classification_rules, [])
        with self.assertRaisesRegex(Exception, "service_classification_category_not_configured"):
            BankProfile.model_validate({"bank_id": "sample_bank", "bank_name": "Sample", "tool_prefix": "sample",
                "official_domains": ["bank.example.test"], "base_url": "https://bank.example.test/",
                "source_routes": {"services": ["https://bank.example.test/services"]},
                "banking": {"service_classification_rules": [{"rule_id": "loan_rule", "service_type": "loan",
                    "title_terms": ["loan"], "category_keys": ["not_configured"]}]}})

    def test_end_to_end_categories_services_pages_and_search_use_real_ids_and_relations(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            profile = make_profile(root,
                source_routes={"services": ["https://bank.example.test/services"]},
                category_routes={key: ["https://bank.example.test/shared"] for key in ("accounts", "deposits", "loans", "savings")},
                selectors={"service_card": ".card", "service_title": "h2", "service_link": "a"},
                banking={"service_classification_rules": [
                    {"rule_id": "loan_rule", "service_type": "loan", "source_routes": ["services"],
                     "title_terms": ["تسهیلات"], "category_keys": ["loans"], "primary_category_key": "loans"},
                    {"rule_id": "deposit_rule", "service_type": "deposit", "source_routes": ["services"],
                     "title_terms": ["سپرده"], "category_keys": ["deposits"], "primary_category_key": "deposits"},
                    {"rule_id": "saving_rule", "service_type": "deposit", "source_routes": ["services"],
                     "title_terms": ["پس‌انداز"], "category_keys": ["savings"]},
                ]})
            service_html = ('<main><div class="card"><h2>تسهیلات مسکن</h2><a href="https://bank.example.test/loan">جزئیات</a></div>'
                            '<div class="card"><h2>سپرده پس‌انداز</h2><a href="https://bank.example.test/deposit">جزئیات</a></div></main>').encode()
            def handler(request):
                return httpx.Response(200, headers={"content-type": "text/html"}, content=service_html)
            client = SourceClient(profile, transport=httpx.MockTransport(handler))
            registry = PublicRegistry(profile)
            adapter = GenericBankAdapter(profile, client, registry)
            categories = adapter.call("categories", {})
            category_ids = {row["category_key"]: row["category_id"] for row in categories.data["items"]
                            if row.get("category_key")}
            self.assertEqual(len({category_ids[k] for k in ("accounts", "deposits", "loans", "savings")}), 4)
            services = adapter.call("services", {})
            self.assertEqual(services.status, "ok")
            self.assertEqual(len(services.data["items"]), 2)
            by_type = {row["service_type"]: row for row in services.data["items"]}
            self.assertEqual(by_type["loan"]["category_id"], category_ids["loans"])
            deposit = next(row for row in services.data["items"] if "سپرده" in row["title"])
            self.assertEqual(set(deposit["category_ids"]), {category_ids["deposits"], category_ids["savings"]})
            self.assertEqual(deposit["category_id"], category_ids["deposits"])
            self.assertEqual(len(adapter.call("services", {"category_id": category_ids["loans"]}).data["items"]), 1)
            service_category_id = category_identifier("sample_bank", "services")
            pages = adapter.call("list_pages", {"category_id": service_category_id})
            self.assertEqual(len(pages.data["items"]), 1)
            self.assertEqual(len(registry.relations(relation_type="page_mentions_service")), 2)
            self.assertEqual(len(registry.relations(relation_type="service_member_of_category")), 3)
            search = adapter.call("search", {"query": "تسهیلات", "category_id": category_ids["loans"]})
            self.assertEqual(len(search.data["items"]), 1)
            # Repeated listing does not duplicate entities, relations, or witnesses.
            adapter.call("services", {})
            self.assertEqual(len(registry.values("services")), 2)
            self.assertEqual(len(registry.relations(relation_type="page_mentions_service")), 2)
            client.close()


class BankingStdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_sdk_categories_services_and_page_filter_survive_restart(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            body = ('<main><div class="card"><h2>تسهیلات مسکن</h2>'
                    '<a href="https://bank.example.test/loan">جزئیات</a></div></main>').encode()
            replay = root / "replay"
            replay.mkdir()
            (replay / "services.body").write_bytes(body)
            (replay / "services.json").write_text(json.dumps({
                "requested_url": "https://bank.example.test/services",
                "url": "https://bank.example.test/services", "status_code": 200,
                "content_type": "text/html", "response_bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "observed_at": "2026-12-03T10:00:00+00:00",
            }), encoding="utf-8")
            profile = make_profile(root,
                source_routes={"services": ["https://bank.example.test/services"]},
                category_routes={key: ["https://bank.example.test/shared"] for key in ("accounts", "loans")},
                selectors={"service_card": ".card", "service_title": "h2", "service_link": "a"},
                banking={"service_classification_rules": [{
                    "rule_id": "loan_title", "service_type": "loan", "source_routes": ["services"],
                    "title_terms": ["تسهیلات"], "category_keys": ["loans"], "primary_category_key": "loans",
                }]},
                runtime={"state_dir": "state", "evidence_dir": "evidence", "replay_directory": "replay"})
            config = profile.path
            cwd = str(Path(__file__).resolve().parents[1])
            env = dict(os.environ)
            if env.get("SHAHAB_TEST_USE_INSTALLED_CORE") == "1":
                env.pop("PYTHONPATH", None)
            else:
                env["PYTHONPATH"] = str(Path(cwd) / "src")
            params = StdioServerParameters(command=sys.executable,
                args=["-m", "shahab_mcp_core", "--profile", str(config)], cwd=cwd, env=env)
            loan_id = category_identifier("sample_bank", "loans")
            route_id = category_identifier("sample_bank", "services")
            for attempt in range(2):
                async with Client(params, read_timeout_seconds=20) as client:
                    tools = (await client.list_tools()).tools
                    self.assertEqual(len(tools), 15)
                    categories = (await client.call_tool("sample_categories", {})).structured_content
                    ids = {row.get("category_key"): row["category_id"]
                           for row in categories["data"]["items"] if row.get("category_key")}
                    self.assertEqual(ids["loans"], loan_id)
                    services = (await client.call_tool("sample_services", {})).structured_content
                    self.assertEqual(services["freshness"], "offline")
                    self.assertEqual(services["data"]["items"][0]["service_type"], "loan")
                    filtered = (await client.call_tool("sample_services", {"category_id": loan_id})).structured_content
                    self.assertEqual(len(filtered["data"]["items"]), 1)
                    pages = (await client.call_tool("sample_list_pages", {"category_id": route_id})).structured_content
                    self.assertEqual(len(pages["data"]["items"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
