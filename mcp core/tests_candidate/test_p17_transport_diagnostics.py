"""Controlled reproductions only; live acceptance remains independent."""
import json
import unittest
from unittest.mock import patch
import httpx
from test_payload import payload_plan
from test_read_flow import exercise, search, SourceError
import run_post_candidate as runner

def change(policy):
    return payload_plan(policy,"json","application/json",{"q":{"$field":"q"}})

class TransportDiagnostics(unittest.TestCase):
    def test_primary_timeout_visible_even_when_host_close_denied(self):
        def peer(req):
            raise httpx.ReadTimeout("PRIVATE_TRANSPORT_DETAIL",request=req)
        with exercise(peer,change=change) as (app,host,sent):
            provider=app.authorization_provider
            original=provider.close_flow
            def reject_close(**kwargs):
                original(**kwargs)
                return False
            with patch.object(provider,"close_flow",side_effect=reject_close) as close:
                with self.assertRaises(SourceError) as denied:
                    search(app)
                self.assertEqual(len(sent),1)
                self.assertEqual(close.call_count,1)
                self.assertEqual(denied.exception.code,"request_budget_authority_error")
                self.assertEqual(denied.exception.diagnostic["primary_error_code"],"timeout")
                self.assertEqual(denied.exception.diagnostic["transport_kind"],"ReadTimeout")
                self.assertTrue(denied.exception.diagnostic["flow_close_denied"])
                self.assertNotIn("PRIVATE_TRANSPORT_DETAIL",json.dumps(denied.exception.diagnostic))
                self.assertEqual(host.reserved,0)

    def test_no_result_on_close_denial_after_http_success(self):
        from r01_fixture import reply
        with exercise(lambda req:reply(req),change=change) as (app,host,sent):
            provider=app.authorization_provider
            original=provider.close_flow
            def reject_close(**kwargs):
                original(**kwargs)
                return False
            with patch.object(provider,"close_flow",side_effect=reject_close):
                with self.assertRaises(SourceError) as denied:
                    search(app)
                self.assertEqual(denied.exception.code,"request_budget_authority_error")
                self.assertTrue(denied.exception.diagnostic["flow_close_denied"])
                self.assertNotIn("primary_error_code",denied.exception.diagnostic)
                self.assertEqual(len(sent),1)
                self.assertEqual(host.reserved,0)

    def test_runner_emits_only_classified_diagnostic(self):
        failure=runner.OwnerReadFailure(1,"request_budget_authority_error",
            {"primary_error_code":"timeout","transport_kind":"ReadTimeout","flow_close_denied":True,
             "unsafe_message":"PRIVATE_TRANSPORT_DETAIL"})
        diagnostic=failure.public_diagnostic()
        self.assertEqual(diagnostic,{"primary_error_code":"timeout","transport_kind":"ReadTimeout","flow_close_denied":True})
        self.assertNotIn("PRIVATE_TRANSPORT_DETAIL",json.dumps(diagnostic))
        self.assertEqual(runner.OwnerReadFailure(1,"transport_error").code,"transport_error")

if __name__=="__main__":unittest.main()
