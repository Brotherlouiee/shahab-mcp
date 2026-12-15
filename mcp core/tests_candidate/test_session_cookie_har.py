"""Contract E vectors. No network or browser session."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.parse import urlencode, parse_qsl
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import owner_branches as owner

ORACLE = ROOT / "reports/POST-READ-UNIFIED/session-cookie-v3/oracle"
VECTORS = json.loads((ORACLE / "har_vectors.json").read_bytes())
PAIRS = json.loads((ORACLE / "ordered_pairs.json").read_bytes())


def check_vector(case, index, vector):
    expected = vector["expected"]
    params = vector["params"]
    post = {"text": vector["text"]}
    if params is not None:
        post["params"] = [dict(name=k, value=v) for k, v in params]
    if isinstance(expected, list):
        case.assertEqual(owner.har_pairs(post), list(map(tuple, expected)))
    else:
        code = "HAR_CONFLICT"
        if vector["text"] in ("x=%ZZ", "x=%FF"):
            code = "HAR_ENCODING"
        elif vector["text"] is None:
            code = "HAR_AMBIGUOUS"
        with case.assertRaisesRegex(ValueError, "^" + code + "$"):
            owner.har_pairs(post)


class Har(unittest.TestCase):
    def setUp(self):
        connect = patch("socket.socket.connect", side_effect=AssertionError("network"))
        self.observer = connect.start()
        self.addCleanup(connect.stop)
        self.addCleanup(self.observer.assert_not_called)

    def capture(self, pairs, reject=False):
        url = "https://www.tourismbank.ir/fa/page/100550.html?utm_source=public"
        text = urlencode(list(map(tuple, pairs)))
        post = dict(mimeType="application/x-www-form-urlencoded", text=text,
                    params=[dict(zip(("name","value"), p.split("=",1))) for p in text.split("&")])
        entry = dict(request=dict(url=url, method="POST", postData=post), response=dict(status=200))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample.har"
            path.write_bytes(json.dumps(dict(log=dict(entries=[entry]))).encode())
            before = hashlib.sha256(path.read_bytes()).digest()
            if reject:
                with self.assertRaisesRegex(ValueError, "^HAR_NO_UNIQUE_MATCH$"):
                    owner.capture(path)
            else:
                self.assertEqual(owner.har_pairs(post), list(map(tuple, pairs)))
                self.assertEqual(owner.capture(path), (url, ("جستجو","جستجو")))
            self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), before)

    def test_E14(self):
        self.assertEqual(len(PAIRS), 57)
        for label, pairs in (("exact_57", PAIRS), ("missing_pair", PAIRS[:-1]),
                             ("extra_pair", PAIRS + [PAIRS[-1]]),
                             ("reordered_pair", PAIRS[1:2]+PAIRS[:1]+PAIRS[2:])):
            with self.subTest(id=label):
                self.capture(pairs, label != "exact_57")

    def test_E15(self):
        path = ROOT / "tests_candidate/reference/catalogue.form"
        data = path.read_bytes()
        with self.subTest(id="frozen_100930"):
            pairs = parse_qsl(data.decode("ascii"), keep_blank_values=True)
            self.assertEqual(owner.har_pairs(dict(text=data.decode("ascii"))), pairs)
            self.assertEqual([v for k,v in pairs if k=="sisSearchParams[agn_category2]"], ["100930"])
        with self.subTest(id="unchanged_reference"):
            blob = b"blob %d\0" % len(data) + path.read_bytes()
            self.assertEqual(hashlib.sha1(blob).hexdigest(), "1dca88c395be4d910df7cc7a90c53ba970e13d51")

    def test_E16(self):
        with self.subTest(id="success"):
            self.capture(PAIRS)
        with self.subTest(id="reject"):
            self.capture(PAIRS[:-1], True)


def vector_test(vectors):
    def run(self):
        for index, vector in enumerate(vectors, 1):
            with self.subTest(id=f"vector{index:02}"):
                check_vector(self, index, vector)
    return run


for identifier, vectors in VECTORS.items():
    setattr(Har, "test_" + identifier, vector_test(vectors))
