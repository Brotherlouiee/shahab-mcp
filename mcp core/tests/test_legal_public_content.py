import html
import unittest
from hashlib import sha256
from shahab_mcp_core.parsers import parse_html

class EmbeddedPublicDocumentTests(unittest.TestCase):
    def test_visible_complete_literal_document_is_parsed_inertly(self):
        fragment = '<div><p>Article 58</p><p>Amendment text</p><table><tr><th>Title</th><td>Value</td></tr></table><p><a href="/other">Related</a></p></div>'
        raw = ('<main><span>'+html.escape(fragment)+'</span><a href="/actual">Actual</a></main>').encode()
        result = parse_html(raw,url='https://example.test/',allowed_domains={'example.test'},max_text=None)
        docs=result['embedded_documents']
        self.assertEqual(len(docs),1)
        self.assertEqual(docs[0]['fragment_sha256'],sha256(fragment.encode()).hexdigest())
        self.assertEqual(docs[0]['source_body_sha256'],sha256(raw).hexdigest())
        self.assertEqual(docs[0]['text'],'Article 58 Amendment text Title Value Related')
        self.assertEqual(docs[0]['tables'][0]['rows'][0]['cells'],['Title','Value'])
        self.assertFalse(docs[0]['network_authority'])
        self.assertEqual([v['url'] for v in result['links']],['https://example.test/actual'])
        self.assertIn('<div>',result['text'])

    def test_code_hidden_and_active_fragments_not_interpreted(self):
        good='<div><p>Example 1</p><p>Example 2</p></div>'
        bad='<div><p>Example 1</p><p>Example 2</p><script>alert(1)</script></div>'
        raw=('<main><pre>'+html.escape(good)+'</pre><span hidden>'+html.escape(good)+
             '</span><span>'+html.escape(bad)+'</span></main>').encode()
        r=parse_html(raw,url='https://example.test/',allowed_domains={'example.test'},max_text=None)
        self.assertEqual(r.get('embedded_documents',[]),[])
        self.assertEqual(r['links'],[])

    def test_nested_links_are_text_only_and_structures_preserve_table_cells(self):
        fragment='<div><table><tr><td rowspan="2">A</td><td>B</td></tr><tr><td>C</td></tr></table><p>Legal text</p><p><a href="https://outside.test/">Link label</a></p></div>'
        raw=('<article><div>'+html.escape(fragment)+'</div></article>').encode()
        parsed=parse_html(raw,url='https://example.test/',allowed_domains={'example.test'},max_text=None)
        a=parsed['embedded_documents'][0]
        self.assertEqual(a['tables'][0]['rows'][0]['cells'],['A','B'])
        self.assertEqual(a['tables'][0]['rows'][0]['layout'][0]['rowspan'],2)
        self.assertFalse(a['network_authority'])
        self.assertEqual(parsed['external_references'],[])


class ImageTextLayerTests(unittest.TestCase):
    def _pdf(self, text):
        from io import BytesIO
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject
        writer=PdfWriter()
        page=writer.add_blank_page(240,120)
        image=DecodedStreamObject()
        image.set_data(b'\x00\xff\x00\xff')
        image.update({NameObject('/Type'):NameObject('/XObject'),NameObject('/Subtype'):NameObject('/Image'),
            NameObject('/Width'):NumberObject(2),NameObject('/Height'):NumberObject(2),
            NameObject('/ColorSpace'):NameObject('/DeviceGray'),NameObject('/BitsPerComponent'):NumberObject(8)})
        page['/Resources'][NameObject('/XObject')]=DictionaryObject({NameObject('/Im'):writer._add_object(image)})
        font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),
            NameObject('/BaseFont'):NameObject('/Helvetica')})
        page['/Resources'][NameObject('/Font')]=DictionaryObject({NameObject('/F'):font})
        stream=DecodedStreamObject()
        stream.set_data(('q 240 0 0 120 0 0 cm /Im Do Q BT /F 12 Tf 10 10 Td ('+text+') Tj ET').encode())
        page[NameObject('/Contents')]=writer._add_object(stream)
        buf=BytesIO();writer.write(buf)
        return buf.getvalue()

    def test_url_watermark_not_complete_scanned_document(self):
        from shahab_mcp_core.parsers import parse_document
        raw=self._pdf('www.example.test')
        result=parse_document(raw,url='https://example.test/law.pdf',content_type='application/pdf')
        self.assertEqual(result['pages_total'],1)
        self.assertFalse(result['ocr_performed'])
        self.assertIn('pdf_image_text_layer_requires_visual_or_ocr',result['extraction_warnings'])
        with self.assertRaisesRegex(ValueError,'document_consumer_incomplete'):
            parse_document(raw,url='https://example.test/law.pdf',content_type='application/pdf',strict_consumer=True)

    def test_rich_text_with_image_does_not_claim_ocr_needed(self):
        from shahab_mcp_core.parsers import parse_document
        result=parse_document(self._pdf('Article 58 is amended'),url='https://example.test/law.pdf',content_type='application/pdf')
        self.assertNotIn('pdf_image_text_layer_requires_visual_or_ocr',result.get('extraction_warnings',[]))

class ReviewedDisplayAndTrustTests(unittest.TestCase):
    def test_only_exact_reviewed_public_display_component_can_project(self):
        frag='<table><tr><td>Amended</td></tr></table><p>Legal text</p>'
        # Complete table document; an unrelated hidden value remains excluded.
        frag='<table><tr><td>Amended</td><td>Legal text</td></tr></table>'
        raw=('<main><span id="public"><a-unsafe-html hidden>'+html.escape(frag)+'</a-unsafe-html></span>'+
             '<span id="other"><a-unsafe-html hidden>'+html.escape(frag)+'</a-unsafe-html></span>'+
             '<div hidden><span id="nested"><a-unsafe-html hidden>'+html.escape(frag)+'</a-unsafe-html></span></div></main>').encode()
        default=parse_html(raw,url='https://example.test/',allowed_domains={'example.test'})
        self.assertEqual(default.get('embedded_documents',[]),[])
        result=parse_html(raw,url='https://example.test/',allowed_domains={'example.test'},
            reviewed_display_selectors=('#public a-unsafe-html','#nested a-unsafe-html'))
        self.assertEqual(len(result['embedded_documents']),1)
        item=result['embedded_documents'][0]
        self.assertEqual(item['reviewed_display_selector'],'#public a-unsafe-html')
        self.assertEqual(item['tables'][0]['rows'][0]['cells'],['Amended','Legal text'])
        self.assertFalse(item['network_authority'])

    def test_tls_is_explicit_verified_and_default_unchanged(self):
        import ssl
        from shahab_mcp_core.profile import SiteProfile
        from shahab_mcp_core.source import _PublicHTTPSHTTPTransport
        args=dict(site_id='legal_site',site_name='Legal',official_domains=['example.test'],base_url='https://example.test/')
        default=SiteProfile(**args)
        self.assertNotIn('tls_trust_store',default.model_dump())
        explicit=SiteProfile(**args,tls_trust_store='platform')
        self.assertEqual(explicit.model_dump()['tls_trust_store'],'platform')
        with self.assertRaises(ValueError):
            SiteProfile(**args,tls_trust_store='insecure')
        with self.assertRaises(ValueError):
            SiteProfile(**args,tls_trust_store='platform',read_contracts={'one':'read'})
        for trust in ('certifi','platform'):
            transport=_PublicHTTPSHTTPTransport(trust)
            try:
                self.assertEqual(transport._pool._ssl_context.verify_mode,ssl.CERT_REQUIRED)
                self.assertTrue(transport._pool._ssl_context.check_hostname)
            finally:transport.close()


class PublicNavigationSafetyTests(unittest.TestCase):
    def test_raw_session_url_is_not_agent_visible_or_authorized(self):
        from shahab_mcp_core.discovery import _safe_observation
        self.assertEqual(_safe_observation('/laws?session=opaque&cs=checksum','https://example.test/',{'example.test'}),(None,False))
        url,allowed=_safe_observation('/laws?query=law','https://example.test/',{'example.test'})
        self.assertTrue(allowed)
        self.assertEqual(url,'https://example.test/laws?query=law')
