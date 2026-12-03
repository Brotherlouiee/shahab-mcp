"""Validate the unapproved acceptance draft shape without running bank calls."""
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'acceptance'/'proposed_20q_v1.json'
TOOLS={'sitemap','categories','list_pages','read_page','services','service_details','search','documents','read_document','digital_systems','contact','branches','news','rss','faq'}

class AcceptanceDraftTests(unittest.TestCase):
    def test_is_explicitly_unapproved_and_non_historical(self):
        p=json.loads(PLAN.read_text(encoding='utf-8'))
        self.assertEqual(p['status'],'DRAFT_NEEDS_OWNER_APPROVAL')
        self.assertIsNone(p['approval_ref'])
        self.assertFalse(p['historical_equivalence'])
        self.assertFalse(p['historical_score_146_comparable'])
        self.assertEqual([q['id'] for q in p['questions']],list(range(1,21)))

    def test_covers_all_fifteen_tools_and_all_question_ids(self):
        p=json.loads(PLAN.read_text(encoding='utf-8'))
        self.assertEqual({c['tool'] for c in p['calls']},TOOLS)
        covered={q for c in p['calls'] for q in c['questions']}
        self.assertEqual(covered,set(range(1,21)))
        self.assertTrue(all(c['key'] for c in p['calls']))

    def test_dependent_ids_are_dynamic_references(self):
        p=json.loads(PLAN.read_text(encoding='utf-8'))
        serialized=json.dumps(p,ensure_ascii=False)
        self.assertNotIn('TODO_',serialized)
        self.assertIn('services_q1.data.items[0].service_id',serialized)
        self.assertIn('loan_docs.data.items[0].document_id',serialized)
        self.assertIn('rss_list.data.items[0].feed_id',serialized)

if __name__=='__main__':unittest.main(verbosity=2)
