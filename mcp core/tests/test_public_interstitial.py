import tempfile
import unittest
from pathlib import Path
import httpx
from shahab_mcp_core.public_interstitial import INTERSTITIAL_WARNING, is_public_access_interstitial
from shahab_mcp_core.profile import LoadedSiteProfile,RuntimeConfig,SiteProfile
from shahab_mcp_core.source import SourceClient
from shahab_mcp_core.discovery import SiteDiscoveryAdapter

# Inert synthetic diagnostic. No executable challenge or cookie values.
INTERSTITIAL=b"<html><title>Transferring to the website...</title><main>Please wait</main><script>/* document.cookie and location */</script></html>"

class Provider:
    def reserve_dispatch(self, **kw): return "test"
    def record_response_bytes(self,*a): return True
    def settle_dispatch(self,*a,**kw): pass
    def authorize_redirect(self,**kw): return False
    def authorize_cache(self,**kw): return False
    def authorize_replay(self,**kw): return False

class InterstitialTests(unittest.TestCase):
    def test_multiple_markers_required(self):
        self.assertTrue(is_public_access_interstitial(INTERSTITIAL))
        self.assertFalse(is_public_access_interstitial(b"<main>Article: checking your browser</main>"))
        self.assertFalse(is_public_access_interstitial(b"<h1>Public Law</h1><script>/* document.cookie and location */</script>"))
        ordinary=INTERSTITIAL.replace(b"<main>",b'<main><a href="/law">Actual law</a>')
        self.assertFalse(is_public_access_interstitial(ordinary))
    def test_adapter_200_transfer_not_registered_as_law(self):
        calls=[]
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            profile=SiteProfile(site_id="legal_site",site_name="Legal",official_domains=["example.test"],base_url="https://example.test/",runtime=RuntimeConfig(cache_ttl_seconds=0,state_dir="state",evidence_dir="evidence"))
            loaded=LoadedSiteProfile(profile,root/"site.json",root)
            def peer(req):
                calls.append(str(req.url));return httpx.Response(200,headers={"content-type":"text/html"},content=INTERSTITIAL)
            source=SourceClient(loaded,transport=httpx.MockTransport(peer));self.addCleanup(source.close)
            adapter=SiteDiscoveryAdapter(loaded,client=source,authorization_provider=Provider())
            result=adapter.call("open_site",{})
            self.assertEqual(result.status,"partial");self.assertEqual(result.warnings,[INTERSTITIAL_WARNING]);self.assertTrue(result.data["public_access_intermediary"])
            self.assertEqual(result.data["text"],"");self.assertEqual(result.data["links"],[]);self.assertNotIn("page_id",result.data)
            self.assertFalse(adapter.registry.values("pages"));self.assertEqual(len(calls),1);self.assertEqual(result.sources[0]["status_code"],200)
            self.assertFalse(result.coverage["public_content_available"])

if __name__=="__main__": unittest.main()
