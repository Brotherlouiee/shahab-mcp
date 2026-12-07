from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path
from urllib.parse import urljoin

from shahab_mcp_core.parsers import parse_html


ROOT = Path(__file__).parent / "fixtures" / "task041" / "real"
CRITERIA = (Path(__file__).parents[2] / "experiments" / "task04-digital-systems" /
            "reports" / "task04-1-package-1-acceptance-v2.json")


def load_capture(bank: str):
    folder = ROOT / bank
    metadata = json.loads((folder / "seed.json").read_text(encoding="utf-8"))
    body = (folder / "seed.body").read_bytes()
    return metadata, body, parse_html(body, url=metadata["url"],
                                     allowed_domains={"www.sb24.com", "www.tourismbank.ir"})


class Task041FrozenRawCaptureOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.criteria = json.loads(CRITERIA.read_text(encoding="utf-8"))

    def _exact_occurrences(self, bank, label, href):
        metadata, body, parsed = load_capture(bank)
        rows = [row for row in parsed["link_occurrences"]
                if row["label_raw"] == label and row["href_raw"] == href]
        return metadata, body, parsed, rows

    def test_six_frozen_positive_occurrences_are_source_backed(self):
        positives = self.criteria["tk08_raw_html_oracle"]["positive_occurrences"]
        self.assertEqual(len(positives), 6)
        for expected in positives:
            with self.subTest(bank=expected["bank"], label=expected["label_raw"]):
                metadata, body, _parsed, rows = self._exact_occurrences(
                    expected["bank"], expected["label_raw"], expected["href_raw"])
                self.assertEqual(metadata["url"], expected["source_url"])
                self.assertEqual(hashlib.sha256(body).hexdigest(), expected["source_body_sha256"])
                self.assertEqual(metadata["sha256"], expected["source_body_sha256"])
                if expected["bank"] == "saman":
                    rows = [row for row in rows if row["context"] and any(
                        "cdd0_sub_menu" in node.get("classes", [])
                        for node in row["context_location"].get("dom_path", []))]
                self.assertTrue(rows)
                row = rows[0]
                self.assertTrue(row["occurrence_id"])
                self.assertEqual(row["label_raw"], expected["label_raw"])
                self.assertEqual(row["href_raw"], expected["href_raw"])
                self.assertEqual(row["url"], expected["resolved_url"])
                self.assertEqual(row["source_body_sha256"], expected["source_body_sha256"])
                self.assertIsInstance(row["context_location"], dict)
                self.assertTrue(any(node["tag"] == "a" for node in row["context_location"]["dom_path"]))
                if expected["bank"] == "tourism" and expected["label_raw"] == "اینترنت بانک":
                    self.assertEqual(row["context_location"].get("list_item_tag"), "li")
                    self.assertIsNone(row["context"])
                    self.assertEqual(row["context_missing_reason"], "no_local_nonlabel_context")
                else:
                    self.assertTrue(row["context"], row)
                    self.assertIsNone(row["context_missing_reason"])
                if expected["label_raw"] == "همراه بانک":
                    self.assertIn("به همین سادگی، کاهش مصرف کاغذ با همراه بانک", row["context"])
                    self.assertEqual(row["context_type"], "list_item_context")
                    self.assertNotIn("طرح پارسا", row["context"])
                    self.assertNotIn("ما کجا هستیم", row["context"])

    def test_controls_are_preserved_without_semantic_promotion(self):
        controls = self.criteria["tk08_raw_html_oracle"]["controls"]
        for control in controls:
            with self.subTest(bank=control["bank"], label=control["label_raw"]):
                _metadata, _body, parsed = load_capture(control["bank"])
                rows = [row for row in parsed["link_occurrences"]
                        if row["label_raw"] == control["label_raw"]
                        and ("href_raw" not in control or row["href_raw"] == control["href_raw"])]
                if control["bank"] == "saman" and control["label_raw"] == "سوالات متداول":
                    self.assertEqual(rows, [])
                    continue
                if control["label_raw"] == "سوالات متداول" and control["bank"] == "tourism":
                    self.assertEqual(len(rows), 2)
                    self.assertEqual(len({row["occurrence_id"] for row in rows}), 2)
                else:
                    self.assertTrue(rows)
                for row in rows:
                    self.assertTrue(row["occurrence_id"])
                    self.assertEqual(row["source_body_sha256"], control["source_body_sha256"])
                    self.assertNotIn("system_identity", row)
                    self.assertNotIn("capability_claim", row)
                if control["label_raw"] == "سامانه ملی انتشار و دسترسی آزاد به اطلاعات":
                    self.assertTrue(all(row.get("destination_fetched") is False for row in rows))
                    self.assertEqual(rows[0]["url"], urljoin("https://www.tourismbank.ir/", control["href_raw"]))

    def test_context_stays_with_its_list_item_under_reorder_and_label_change(self):
        def run(html):
            return parse_html(html.encode(), url="https://bank.example.test/",
                              allowed_domains={"bank.example.test"})["link_occurrences"]

        first = run("""<ul><li><section><h4><a href='/a'>Alpha</a></h4>
            <p>ALPHA LOCAL DESCRIPTION</p></section></li>
            <li><section><h4><a href='/b'>Beta</a></h4><p>BETA PRIVATE DESCRIPTION</p>
            </section></li></ul>""")
        second = run("""<ul><li><section><h4><a href='/renamed-b'>Renamed Beta</a></h4>
            <p>BETA PRIVATE DESCRIPTION</p></section></li>
            <li><section><h4><a href='/renamed-a'>Renamed Alpha</a></h4>
            <p>ALPHA LOCAL DESCRIPTION</p></section></li></ul>""")
        for rows, href, own, foreign in ((first, "/a", "ALPHA LOCAL DESCRIPTION", "BETA PRIVATE DESCRIPTION"),
                                          (first, "/b", "BETA PRIVATE DESCRIPTION", "ALPHA LOCAL DESCRIPTION"),
                                          (second, "/renamed-a", "ALPHA LOCAL DESCRIPTION", "BETA PRIVATE DESCRIPTION"),
                                          (second, "/renamed-b", "BETA PRIVATE DESCRIPTION", "ALPHA LOCAL DESCRIPTION")):
            row = next(item for item in rows if item["href_raw"] == href)
            self.assertIn(own, row["context"])
            self.assertNotIn(foreign, row["context"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
