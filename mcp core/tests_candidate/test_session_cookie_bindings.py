"""Contract D, using the independent local TLS form service."""
from test_session_cookie_integration import RuntimeProbe


class Bindings(RuntimeProbe):
    def test_D01(self):
        with self.subTest(id="case"):
            self.exercise("I01","success")

    def test_D02(self):
        with self.subTest(id="case"):
            self.exercise("I01","missing",(1,"binding","FIELD_MISSING","f51"))

    def test_D03(self):
        with self.subTest(id="duplicate_conflicting"):
            self.exercise("I01","ambiguous",(1,"binding","FIELD_AMBIGUOUS","f52"))
        with self.subTest(id="missing_form"):
            self.exercise("I01","missing_form",(1,"binding","FORM_NOT_FOUND","f50"))

    def test_D04(self):
        with self.subTest(id="case"):
            session = self.exercise("I02","success")
            self.assertEqual(len(session.fields[53]),128)

    def test_D05(self):
        for label in ("length_127","length_129"):
            with self.subTest(id=label):
                self.exercise("I01",label,(2,"binding","TOKEN_LENGTH","f53"))

    def test_D06(self):
        for label in ("space","illegal_char","non_ascii"):
            with self.subTest(id=label):
                self.exercise("I01",label,(2,"binding","TOKEN_FORMAT","f53"))

    def test_D09(self):
        with self.subTest(id="http_failure"):
            self.exercise("I01","http_503",(2,"transport","http_error",None))
        with self.subTest(id="invalid_token"):
            self.exercise("I01","illegal_char",(2,"binding","TOKEN_FORMAT","f53"))

    def test_D11(self):
        with self.subTest(id="two_runs"):
            first = self.exercise("I02","success")
            second = self.exercise("I02","success")
            self.assertTrue(set(first.private).isdisjoint(second.private))
