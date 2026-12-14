import unittest
from unittest.mock import patch

import httpx
from test_read_flow import exercise, search, FILTERS, SourceError, SourceClient
from r01_fixture import configure, reply, FORM, TOKEN


class PlanTests(unittest.TestCase):
    def test_combinations(self):
        for kind in ("form","json","multipart","xml","soap11","soap12"):
            for mode in ("single","consecutive","multi"):
                with self.subTest(kind=kind,mode=mode), exercise(reply, kind=kind,
                        change=lambda p:configure(p,kind,mode)) as (a,h,sent):
                    result = search(a)
                    self.assertEqual(result.status,"ok")
                    pages = 2 if kind in ("form","json","multipart") and mode=="multi" else 1
                    self.assertEqual(len(result.data["items"]), pages)
                    self.assertEqual(len(sent), {"single":0,"consecutive":1,"multi":2}[mode]+pages)
                    self.assertEqual(len(result.sources),len(sent))
                    self.assertNotIn(TOKEN,str(result))
                    self.assertFalse(h.flows)
                    self.assertEqual(h.requests,len(sent))
