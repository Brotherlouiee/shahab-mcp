"""E03.1, RFC 6265 sections 5.1.4 and 5.4. No external requests."""
import unittest
import httpx

from shahab_mcp_core.read_cookies import receive, outgoing, validate


class SlotTests(unittest.TestCase):
    def setUp(self):
        self.base = "https://alpha.example.test"
        self.start = self.base + "/public/start?from=/other/dir"
        spec = dict(name="sid", origin="alpha.example.test", domain=None,
                    http_only=True, legacy_tls_session=True)
        self.rule = dict(resources={}, steps=[dict(url=self.start)],
                         cookies=dict(root=dict(spec,path="/"), scoped=dict(spec,path="/public")))
        for key in self.rule["cookies"]:
            validate(self.rule, key, {"alpha.example.test"})

    def accept(self, *cookies):
        jar = httpx.Cookies()
        req = httpx.Request("GET", self.start)
        response = httpx.Response(200, headers=[("Set-Cookie", c) for c in cookies], request=req)
        jar.extract_cookies(response)
        receive(self.rule,dict(url=self.start,set=["root","scoped"]),jar,response.headers)
        return jar

    def header(self, jar, path, *keys):
        step = dict(method="POST",url=self.base+path,send=list(keys))
        return outgoing(self.rule,step,jar,100)[0]

    def test_default_path(self):
        for flag in ("", "; Secure"):
            with self.subTest(flag=flag):
                jar = self.accept("sid=wide; Path=/; Secure; HttpOnly", "sid=local; HttpOnly"+flag)
                for path in ("/public", "/public/", "/public/x?q=1"):
                    self.assertEqual(self.header(jar,path,"scoped","root"),"sid=local; sid=wide")
                self.assertEqual(self.header(jar,"/other","root"),"sid=wide")

    def test_equal_values(self):
        jar = self.accept("sid=same; Path=/; Secure; HttpOnly","sid=same; Path=/public; HttpOnly")
        self.assertEqual(self.header(jar,"/public","scoped","root"),"sid=same; sid=same")
        for path in ("/publicity","/","/public%2Fx","/other?path=/public"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.header(jar,path,"scoped")
