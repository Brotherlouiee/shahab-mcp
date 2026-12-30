"""GET document consumer diagnostics: existing strict parser, native resource gate."""
import json,tempfile,unittest
from pathlib import Path
from test_p17_post_documents import setup as post_setup, PostDocuments, workbook
from test_p17_documents import pdf_bytes,PDF,XLSX
from test_read_flow import fixture
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.parsers import entity_id
from test_host_authority import validate,digest

def get_setup(policy,kind,*,options=None):
    rule=post_setup(policy,kind,options=options)
    step=rule["steps"][0]
    step.update(method="GET",codec=None,mapping={})
    step.pop("wire")
    rule["filters"]={}
    rule["pairs"]=[]
    return rule

def configure_document(policy,profile,kind):
    rule=get_setup(policy,kind)
    rule["operation"]="read_document"
    rule["filters"]={"document_id":entity_id(policy["bank_id"],"document",rule["steps"][0]["url"])}
    obj=json.loads(profile.read_bytes())
    obj["read_contracts"]={"read_document":rule["contract"]}
    profile.write_text(json.dumps(obj),encoding="utf-8")
    policy["profile_sha256"]=digest(profile)
    return rule,load_profile(profile)

class GetDocumentPolicy(unittest.TestCase):
    def test_existing_strict_pdf_and_xlsx_contract_admits_get(self):
        for kind in ("pdf","xlsx"):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
                p,plan,_,path,profile=fixture(Path(td))
                _,loaded=configure_document(p,profile,kind)
                validate(p,plan,loaded.profile,path,profile)
    def test_document_id_cannot_be_substituted(self):
        with tempfile.TemporaryDirectory() as td:
            p,plan,_,path,profile=fixture(Path(td))
            rule,loaded=configure_document(p,profile,"pdf")
            rule["filters"]["document_id"]="a"*24
            with self.assertRaises(ValueError):validate(p,plan,loaded.profile,path,profile)
    def test_get_consumer_still_requires_native_resource_policy(self):
        with tempfile.TemporaryDirectory() as td:
            p,plan,_,path,profile=fixture(Path(td))
            rule,loaded=configure_document(p,profile,"pdf")
            rule.pop("resource_policy_v1")
            with self.assertRaises(ValueError):validate(p,plan,loaded.profile,path,profile)
    def test_get_consumer_does_not_authorize_body_or_paging(self):
        for mutation in ("body","paging"):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as td:
                p,plan,_,path,profile=fixture(Path(td))
                rule,loaded=configure_document(p,profile,"pdf")
                if mutation=="body":rule["steps"][0]["codec"]={"kind":"ordered"}
                else:rule["paging"]={"kind":"page"};rule["pages"]=2
                with self.assertRaises((ValueError,KeyError,TypeError)):validate(p,plan,loaded.profile,path,profile)

class TerminalCookieScope(unittest.TestCase):
    def test_only_cookie_independent_terminal_public_read(self):
        from copy import deepcopy
        from shahab_mcp_core.read_plan import stateless_read_terminal
        with tempfile.TemporaryDirectory() as td:
            p,_,_,_,_=fixture(Path(td)); rule=get_setup(p,"pdf"); step=rule["steps"][0]
            self.assertTrue(stateless_read_terminal(rule,step,0))
            post=deepcopy(rule);post["steps"][0]["method"]="POST"
            self.assertTrue(stateless_read_terminal(post,post["steps"][0],0))
            post["result"]={"decoder":{"format":"base64"}}
            self.assertTrue(stateless_read_terminal(post,post["steps"][0],0))
            for field,value in (("cookies",{"sid":"/"}),("paging",{"kind":"page"}),("effect","not_public_read")):
                altered=deepcopy(rule);altered[field]=value
                self.assertFalse(stateless_read_terminal(altered,altered["steps"][0],0))
            for field,value in (("method","PUT"),("send",["sid"]),("set",["sid"]),("on_status",{}),("precondition",{}),("form_check",{})):
                altered=deepcopy(rule);altered["steps"][0][field]=value
                self.assertFalse(stateless_read_terminal(altered,altered["steps"][0],0))
            altered=deepcopy(rule);altered["steps"].append(deepcopy(step))
            self.assertFalse(stateless_read_terminal(altered,altered["steps"][0],0))
    def test_physical_repetition_discards_all_without_accepting_or_retaining(self):
        import httpx
        from shahab_mcp_core.read_cookies import discard_terminal
        jar=httpx.Cookies();jar.set("incidental","last-value",domain="alpha.example.test",path="/")
        headers=httpx.Headers([("Set-Cookie","incidental=earlier-value; Path=/"),("Set-Cookie","incidental=last-value; Path=/")])
        detail={};secrets=set()
        self.assertEqual(discard_terminal(jar,headers,detail,secrets),{})
        self.assertEqual(len(jar.jar),0)
        self.assertEqual(detail,dict(received=2,accepted=0,ignored=2,rejected=0))
        self.assertEqual(secrets,{"earlier-value","last-value"})

    def test_existing_cookie_dependent_post_policy_still_rejects_unsolicited_cookie(self):
        import httpx
        from shahab_mcp_core.read_cookies import receive
        from shahab_mcp_core.read_flow import ControlFailure
        from shahab_mcp_core.read_plan import stateless_read_terminal
        with tempfile.TemporaryDirectory() as td:
            p,_,_,_,_=fixture(Path(td));rule=post_setup(p,"pdf");step=rule["steps"][0]
            rule["cookies"]={"sid":"/"}
            self.assertFalse(stateless_read_terminal(rule,step,0))
            detail={};jar=httpx.Cookies()
            with self.assertRaises(ControlFailure) as error:
                receive(rule,step,jar,httpx.Headers([("Set-Cookie","incidental=unrelated-token; Path=/; Secure")]),detail)
            self.assertEqual(error.exception.control,"COOKIE_UNEXPECTED")
            self.assertEqual(detail["rejected"],1)
            self.assertEqual(len(jar.jar),0)

class NativeGetDocuments(unittest.TestCase):
    def test_pdf(self):
        PostDocuments().actual("pdf",pdf_bytes(),PDF,setup_rule=get_setup,method="GET")
    def test_xlsx(self):
        PostDocuments().actual("xlsx",workbook(),XLSX,setup_rule=get_setup,method="GET")
    def test_terminal_get_repeated_unsolicited_cookies_are_discarded(self):
        fields=(("Set-Cookie","incidental=unrelated-token-one; Path=/; Secure"),
                ("Set-Cookie","incidental=unrelated-token-two; Path=/; Secure; HttpOnly"),
                ("Set-Cookie","another=unrelated-token-three; Path=/"))
        PostDocuments().actual("pdf",pdf_bytes(),PDF,setup_rule=get_setup,method="GET",response_headers=fields)
    def test_terminal_read_only_post_repeated_incidental_cookies_are_discarded(self):
        fields=(("Set-Cookie","incidental=unrelated-token-one; Path=/"),
                ("Set-Cookie","incidental=unrelated-token-two; Path=/; Secure"))
        PostDocuments().actual("pdf",pdf_bytes(),PDF,method="POST",response_headers=fields)
    def test_terminal_read_only_post_discarded_cookie_cannot_escape_in_document(self):
        PostDocuments().actual("pdf",pdf_bytes(),PDF,method="POST",expected=False,
            response_headers=(("Set-Cookie","incidental=fixture; Path=/; Secure"),))
    def test_discarded_cookie_cannot_escape_in_document(self):
        PostDocuments().actual("pdf",pdf_bytes(),PDF,setup_rule=get_setup,method="GET",expected=False,
            response_headers=(("Set-Cookie","incidental=fixture; Path=/; Secure"),))
    def test_none_marker_with_incidental_cookie_on_pdf(self):
        PostDocuments().actual("pdf",pdf_bytes(),PDF,setup_rule=get_setup,method="GET",
            response_headers=(("Content-Encoding","none"),("Set-Cookie","incidental=unrelated-token; Path=/; Secure")))
    def test_none_marker_cannot_hide_actual_compression(self):
        import gzip
        PostDocuments().actual("pdf",gzip.compress(pdf_bytes()),PDF,setup_rule=get_setup,method="GET",expected=False,
            response_headers=(("Content-Encoding","none"),))
    def test_none_marker_does_not_bypass_media_validation(self):
        PostDocuments().actual("pdf",pdf_bytes(),"text/html",setup_rule=get_setup,method="GET",expected=False,
            response_headers=(("Content-Encoding","none"),))
    def test_wrong_mime(self):
        PostDocuments().actual("pdf",pdf_bytes(),"text/html",setup_rule=get_setup,method="GET",expected=False)

if __name__=="__main__":unittest.main()
