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

class NativeGetDocuments(unittest.TestCase):
    def test_pdf(self):
        PostDocuments().actual("pdf",pdf_bytes(),PDF,setup_rule=get_setup,method="GET")
    def test_xlsx(self):
        PostDocuments().actual("xlsx",workbook(),XLSX,setup_rule=get_setup,method="GET")
    def test_wrong_mime(self):
        PostDocuments().actual("pdf",pdf_bytes(),"text/html",setup_rule=get_setup,method="GET",expected=False)

if __name__=="__main__":unittest.main()
