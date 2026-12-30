"""Installed wheel, actual MCP STDIO, reference Host, loopback TLS.
Live-observed receipt shapes; independently retained I01 outbound/body/row oracles.
No real bank traffic or formal acceptance.
"""
import json
import secrets
from unittest.mock import patch
import unittest
import test_session_cookie_integration as original
import owner_branches as owner

class ObservedSession(original.Session):
    def __init__(self,profile,variant):
        super().__init__(profile,variant)
        self.headers[1]=self.headers[1].replace("HttpOnly","HttpOnly; HttpOnly")
        self.extra=[secrets.token_hex(16),secrets.token_hex(40),secrets.token_hex(30)]
        self.private.extend(self.extra)

    def handle(self,request):
        index=len(self.events)
        body,headers=super().handle(request)
        if index==1:
            headers.extend([
                "www_tourismbank_ir_analytic_key="+self.extra[0]+"; Secure; HttpOnly; HttpOnly; SameSite=Strict",
                "TO01fe85e3="+self.extra[1]+"; Domain=.branches.fixture.invalid; Path=/"])
        elif index==2:
            headers.append("TO01fe85e3="+self.extra[2]+"; Domain=.branches.fixture.invalid; Path=/")
        return body,headers

def docs_for(profile,variant):
    docs=owner.build(owner.PAGE,owner.PAGE,("جستجو","جستجو"),"","fixture-only",secrets.token_hex(8))
    docs=json.loads(json.dumps(docs).replace("www.tourismbank.ir",original.HOST))
    owner.configure_session(docs,"observed-v1")
    rule=docs[2]["reads"][0]
    for b in rule["steps"][-1]["bindings"]:
        b["ttl"]=30
    return docs

class ObservedIntegration(original.RuntimeProbe):
    def test_live_observed_three_steps(self):
        with patch.object(original,"Session",ObservedSession),patch.object(original,"docs_for",docs_for):
            session=self.exercise("I01","success")
        self.assertEqual(len(session.events),3)
        self.assertEqual(set(session.actual),{"ordered_body.form","ordered_pairs.json","rows.canonical.json","I01-trace.json"})
