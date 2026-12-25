"""Contract F probes with real MCP errors and TLS peer observations."""
from test_session_cookie_integration import RuntimeProbe


class Diagnostics(RuntimeProbe):
    def test_F01(self):
        with self.subTest(id="case"):
            self.exercise("I01","unexpected",(1,"cookie","COOKIE_UNEXPECTED",None))

    def test_F02(self):
        with self.subTest(id="missing"):
            self.exercise("I01","missing",(1,"binding","FIELD_MISSING","f51"))
        with self.subTest(id="ambiguous"):
            self.exercise("I01","ambiguous",(1,"binding","FIELD_AMBIGUOUS","f52"))

    def test_F05(self):
        for label,code in (("wrong_selector","RESULT_SELECTOR"),("wrong_schema","RESULT_SCHEMA"),
                           ("duplicate_key","RESULT_DUPLICATE")):
            with self.subTest(id=label):
                self.exercise("I01",label,(3,"projection",code,None))

    def test_P12_http_403_is_blocked_with_exact_diagnostic(self):
        info = self.exercise("I01","http_403",(2,"transport","http_error",None))
        self.assertEqual(info["http_status"],403)
