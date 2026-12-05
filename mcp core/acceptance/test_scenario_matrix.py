from __future__ import annotations

import unittest
from collections import Counter

from jsonschema import Draft202012Validator

import scenario_matrix


class ScenarioMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = scenario_matrix.build_matrix()
        cls.contracts = {(row["baseline"], row["tool_name"]): row for row in cls.matrix["contracts"]}

    def test_exact_45_contracts_and_225_classified_rows(self):
        matrix = self.matrix
        self.assertEqual(matrix["contract_rows"], 45)
        self.assertEqual(matrix["scenario_rows"], 225)
        self.assertEqual(len(matrix["criteria_catalog"]), 633)
        self.assertEqual(sum(matrix["counts"].values()), 225)
        ids = [row["scenario_id"] for row in matrix["scenarios"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(matrix["counts"]["BLOCKED_CONTRACT"], 75)
        self.assertEqual(matrix["counts"]["BLOCKED_INPUT"], 0)
        self.assertEqual(matrix["counts"]["BLOCKED_DEPENDENCY"], 0)

    def test_missing_028_contract_is_explicit_and_never_borrowed(self):
        contracts = [row for row in self.matrix["contracts"] if row["baseline"] == "tourism_0_2_8"]
        self.assertEqual(len(contracts), 15)
        self.assertTrue(all(c["status"] == "BLOCKED_CONTRACT" and c["input_schema"] is None for c in contracts))
        rows = [r for r in self.matrix["scenarios"] if r["baseline"] == "tourism_0_2_8"]
        self.assertTrue(all(r["status"] == "BLOCKED_CONTRACT" and "0.2.3" in r["reason"] for r in rows))
        self.assertFalse(any(c["source"].get("core_wheel_sha256") == self.matrix["contract_source_hashes"].get("core_024_wheel")
                             for c in contracts))

    def test_generated_invalid_arguments_really_violate_pinned_schema(self):
        ready = [r for r in self.matrix["scenarios"] if r["scenario_class"] == "invalid_input" and r["status"] == "READY"]
        self.assertEqual(len(ready), 30)
        for row in ready:
            schema = self.contracts[(row["baseline"], row["tool"])]["input_schema"]
            self.assertTrue(list(Draft202012Validator(schema).iter_errors(row["test_arguments"])), row["scenario_id"])

    def test_valid_profile_inputs_pass_contract_after_declared_refs_are_typed(self):
        rows = [r for r in self.matrix["scenarios"] if r["scenario_class"] == "valid_smoke" and r["status"] == "READY"]
        self.assertEqual(len(rows), 30)
        for row in rows:
            contract = self.contracts[(row["baseline"], row["tool"])]
            args = scenario_matrix._placeholder_refs(row["arguments_template"])
            self.assertTrue(Draft202012Validator(contract["input_schema"]).is_valid(args), row["scenario_id"])

    def test_not_applicable_reasons_are_contract_specific(self):
        rows = [r for r in self.matrix["scenarios"] if r["status"] == "NOT_APPLICABLE"]
        self.assertEqual(len(rows), 42)
        self.assertTrue(all(r["reason"] for r in rows))
        self.assertTrue(all(r["scenario_class"] in {"pagination", "dependent_call"} for r in rows))
        self.assertTrue(all(("page_token" in r["reason"] or "relationship is none" in r["reason"]) for r in rows))


if __name__ == "__main__":
    unittest.main()
