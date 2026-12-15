"""Live-observed scope regression with synthetic values and no network."""
import unittest
import httpx
import owner_branches as owner
from owner_prepost_probe import apply_observed_nonce_slots
from shahab_mcp_core.read_cookies import receive,outgoing
from shahab_mcp_core.read_plan import validate_plan
import time

class NonceScope(unittest.TestCase):
    def fixture(self):
        docs=owner.build(owner.PAGE,owner.PAGE,["جستجو","جستجو"],"123","fixture public branches","fixture-nonce")
        owner.configure_session(docs,"selective")
        rule=docs[2]["reads"][0]
        apply_observed_nonce_slots(rule)
        validate_plan(rule,{"www.tourismbank.ir"},1000000)
        return rule

    def test_scoped_nonce_cookies_ignored_without_discarding_initial_slot(self):
        rule=self.fixture()
        first,nonce,post=rule["steps"]
        cookies1=[
            "SAMANPORTALSID=fixture-session; Path=/; Secure; HttpOnly; SameSite=Strict",
            "www_tourismbank_ir_analytic_key=fixture-initial; Secure; HttpOnly; HttpOnly; SameSite=Strict",
            "cookiesession1=fixture-edge; Expires=Wed, 01 Jan 2042 00:00:00 GMT; HttpOnly; Path=/",
            "TO01fe85e3=fixture-noise; Domain=www.tourismbank.ir; Path=/"]
        cookies2=[
            "www_tourismbank_ir_analytic_key=fixture-second; Secure; HttpOnly; HttpOnly; SameSite=Strict",
            "TO01fe85e3=fixture-noise2; Domain=www.tourismbank.ir; Path=/"]
        with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,headers=[
                ("Set-Cookie",v) for v in (cookies2 if req.url.path=="/fa/index.php" else cookies1)]))) as client:
            response=client.get(first["url"])
            detail={}
            receive(rule,first,client.cookies,response.headers,detail)
            self.assertEqual(detail,dict(received=4,accepted=2,ignored=2,rejected=0))
            header,_=outgoing(rule,nonce,client.cookies,time.time()+60)
            self.assertEqual(header,"SAMANPORTALSID=fixture-session")
            response=client.get(nonce["url"],headers={"Cookie":header})
            detail={}
            receive(rule,nonce,client.cookies,response.headers,detail)
            self.assertEqual(detail,dict(received=2,accepted=0,ignored=2,rejected=0))
            self.assertEqual({(c.name,c.path) for c in client.cookies.jar},
                             {("SAMANPORTALSID","/"),("www_tourismbank_ir_analytic_key","/fa/page")})
            header,_=outgoing(rule,post,client.cookies,time.time()+60)
            self.assertEqual(header,"SAMANPORTALSID=fixture-session; www_tourismbank_ir_analytic_key=fixture-initial")
