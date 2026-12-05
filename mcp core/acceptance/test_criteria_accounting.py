from __future__ import annotations

import unittest
import json
from pathlib import Path

from reevaluate_capture import _criteria_accounting


class CriteriaAccountingTests(unittest.TestCase):
    def test_published_owner_replay_report_reconciles_every_criterion_row(self):
        report_path = Path(__file__).with_name("G03_PILOT_REEVALUATION.json")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        summary = report["summary"]
        ledger = report["criterion_ledger"]
        self.assertEqual(len(ledger), summary["required_criteria"])
        row_counts = {}
        for row in ledger:
            row_counts[row["status"]] = row_counts.get(row["status"], 0) + 1
        published_counts = {status: count for status, count in summary["criteria_status_counts"].items() if count}
        self.assertEqual(row_counts, published_counts)
        self.assertEqual(sum(row_counts.values()), summary["required_criteria"])
        self.assertTrue(summary["criteria_accounting_reconciled"])
        self.assertEqual(summary["criteria_checked"], 106)
        self.assertEqual(summary["criteria_passed"], 104)
        self.assertEqual(summary["criteria_failed"], 1)
        self.assertEqual(summary["criteria_not_supported_unverified"], 1)

    def test_all_exclusive_buckets_reconcile_and_checked_is_a_subset(self):
        rows = ([{"status": "PASS"} for _ in range(104)]
                + [{"status": "FAIL"}]
                + [{"status": "UNKNOWN"} for _ in range(3)]
                + [{"status": "GOLD_PENDING"} for _ in range(102)]
                + [{"status": "NOT_SUPPORTED_UNVERIFIED"}])
        counts, checked = _criteria_accounting(rows)
        self.assertEqual(len(rows), 211)
        self.assertEqual(sum(counts.values()), len(rows))
        self.assertEqual(counts["NOT_SUPPORTED_UNVERIFIED"], 1)
        self.assertEqual(counts["GOLD_PENDING"], 102)
        self.assertEqual(counts["UNKNOWN"], 3)
        self.assertEqual(checked, 106)
        self.assertEqual(counts["PASS"] + counts["FAIL"]
                         + counts["NOT_SUPPORTED_EVIDENCED"]
                         + counts["NOT_SUPPORTED_UNVERIFIED"], checked)

    def test_unrecognized_status_is_preserved_instead_of_lost(self):
        counts, checked = _criteria_accounting([{"status": "FUTURE_STATUS"}])
        self.assertEqual(counts["FUTURE_STATUS"], 1)
        self.assertEqual(sum(counts.values()), 1)
        self.assertEqual(checked, 0)


if __name__ == "__main__":
    unittest.main()

