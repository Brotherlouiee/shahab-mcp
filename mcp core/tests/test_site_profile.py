import tempfile
import unittest
from pathlib import Path
import httpx
from shahab_mcp_core.profile import SiteProfile, LoadedSiteProfile, RuntimeConfig
from shahab_mcp_core.source import SourceClient, SourceError

class GenericSiteProfileTests(unittest.TestCase):
    def test_profile_has_no_bank_identity_and_rejects_extra_bank_fields(self):
        profile=SiteProfile(site_id='example_site',site_name='Example',official_domains=['example.test'],base_url='https://example.test/')
        self.assertEqual(profile.site_id,'example_site')
        with self.assertRaises(Exception):
            SiteProfile.model_validate({'site_id':'example_site','site_name':'Example','official_domains':['example.test'],'base_url':'https://example.test/','bank_id':'example_bank'})

    def test_generic_source_records_verified_public_get(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            profile=SiteProfile(site_id='example_site',site_name='Example',official_domains=['example.test'],base_url='https://example.test/',runtime=RuntimeConfig(evidence_dir='evidence',cache_ttl_seconds=0))
            loaded=LoadedSiteProfile(profile,root/'site_profile.json',root)
            client=SourceClient(loaded,transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'text/plain'},content=b'public test')))
            try:
                result=client.fetch('https://example.test/public')
                self.assertEqual(result.body,b'public test')
                self.assertEqual(result.tls_verification,'verified')
                self.assertTrue((root/'evidence'/'raw'/f'{result.sha256}.body').exists())
            finally: client.close()

    def test_generic_source_blocks_unlisted_redirect(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            profile=SiteProfile(site_id='example_site',site_name='Example',official_domains=['example.test'],base_url='https://example.test/',runtime=RuntimeConfig(cache_ttl_seconds=0))
            loaded=LoadedSiteProfile(profile,root/'profile.json',root)
            client=SourceClient(loaded,transport=httpx.MockTransport(lambda req:httpx.Response(302,headers={'location':'https://outside.test/x'})))
            try:
                with self.assertRaises(SourceError) as caught: client.fetch('https://example.test/start')
                self.assertEqual(caught.exception.code,'blocked')
            finally: client.close()

if __name__=='__main__': unittest.main()