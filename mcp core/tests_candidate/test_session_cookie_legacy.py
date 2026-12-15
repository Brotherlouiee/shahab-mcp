"""Non-Secure opt-in, historical compatibility and expiry boundaries."""
from test_session_cookie_policy import Probe, V, slot, HOST, START, T0


class Legacy(Probe):
    def admitted(self, domain=None, prefix=""):
        attr = "; Domain="+prefix+domain if domain else ""
        self.start({"sid":slot(secure=False,domain=domain)},["sid=<fresh>; Path=/; HttpOnly"+attr])
        item, = self.jar.jar
        self.assertEqual((item.secure,item.domain_specified,item.discard),(False,bool(domain),True))
        self.exact()
        for url in (START.replace("https:", "http:"),START.replace(HOST,"sub."+HOST)):
            with self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                self.send("sid",url=url)

    def test_L01(self):
        with self.subTest(id="case"):
            self.admitted()

    def test_L02(self):
        with self.subTest(id="case"):
            self.admitted(HOST,".")

    def boundary(self, key):
        for v in V[key]:
            with self.subTest(id=v["id"]):
                self.offset = 0
                self.start({"sid":slot(secure=False,persistent=True)},[v["input"]["Set-Cookie"]])
                self.offset = v["input"]["time_offset_s"]
                if self.offset < 40:
                    self.exact(deadline=T0+40)
                else:
                    with self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                        self.send("sid")

    def test_L03(self):
        self.boundary("L03")

    def test_L04(self):
        self.boundary("L04")

    def test_L05(self):
        for label, attr in (("expires","Expires=Tue, 01 Jan 2030 00:00:40 GMT"),("max_age","Max-Age=40")):
            with self.subTest(id=label):
                self.offset = 0
                self.start({"sid":slot(secure=False,persistent=True,domain=HOST,http_only=False)},
                           ["sid=<fresh>; Domain=."+HOST+"; Path=/; "+attr])
                self.offset = 39
                self.exact(deadline=T0+40)
                for self.offset in [40,41]:
                    with self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                        self.send("sid")

    def test_L06(self):
        for v in V["L06"]:
            with self.subTest(id=v["id"]):
                spec = slot(domain=HOST if "domain" in v["id"] else None,http_only=False)
                del spec["policy_v2"]
                with self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                    self.start({"sid":spec},[v["input"].split("; no new")[0]])
                self.assertEqual(len(self.jar.jar),0)

    def test_L10(self):
        for label,dot in (("leading_dot","."),("no_leading_dot","")):
            with self.subTest(id=label):
                self.admitted(HOST,dot)

    def test_L11(self):
        for v in V["L11"]:
            with self.subTest(id=v["id"]):
                with self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                    self.start({"sid":slot(secure=False,domain=HOST,http_only=False)},
                               [v["input"].split("; non-Secure")[0]])
                self.assertEqual(len(self.jar.jar),0)

    def test_L12(self):
        with self.subTest(id="case"):
            self.admitted()

    def test_L16(self):
        for label,attr in (("none_without_secure","SameSite=None"),("partitioned_without_secure","Partitioned")):
            with self.subTest(id=label):
                with self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                    self.start({"sid":slot(secure=False,http_only=False)},["sid=<fresh>; Path=/; "+attr])
                self.assertEqual(len(self.jar.jar),0)

    def test_L17(self):
        for v in V["L17"]:
            with self.subTest(id=v["id"]), self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                name = v["input"].split("=")[0]
                self.start({"sid":slot(name,secure=False,http_only=False)},[name+"=<fresh>; Path=/"])

    def test_L24(self):
        spec = slot(legacy_tls_session=True)
        del spec["policy_v2"]
        h = "sid=<fresh>; Path=/; HttpOnly"
        with self.subTest(id="old_session_allowed"):
            self.start({"sid":spec}, [h])
            self.exact()
        for label, attr in (("old_persistent_denied","; Max-Age=40"),("old_domain_denied","; Domain="+HOST)):
            with self.subTest(id=label), self.assertRaisesRegex(ValueError,"^invalid_read_flow$"):
                self.start({"sid":spec},[h+attr])
