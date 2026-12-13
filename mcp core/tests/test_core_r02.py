import json
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import httpx
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.parsers import parse_document, parse_html, searchable_content
from shahab_mcp_core.registry import PublicRegistry
from shahab_mcp_core.source import SourceClient
from tests.test_step03_search_freshness import make_profile

URL = 'https://bank.example.test/'


def html(markup):
    return parse_html(markup.encode(), url=URL, allowed_domains=['bank.example.test'])


class CoreTests(unittest.TestCase):
    def test_pdf_mapping_and_limits(self):
        writer = PdfWriter()
        page = writer.add_blank_page(240, 120)
        font = DictionaryObject({NameObject('/'+k): NameObject('/'+v) for k,v in
                                 [('Type','Font'), ('Subtype','Type1'), ('BaseFont','Helvetica')]})
        page['/Resources'][NameObject('/Font')] = DictionaryObject({NameObject('/F'): font})
        stream = DecodedStreamObject()
        stream.set_data(b'BT /F 12 Tf 10 80 Td (Form 123) Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
        writer.add_blank_page(240, 120)
        buf = BytesIO()
        writer.write(buf)

        def read(pages, limit=100):
            return parse_document(buf.getvalue(), url=URL+'a.pdf', content_type='application/pdf',
                                  page_range=pages, max_chars=limit)

        self.assertEqual(read('1')['text'].strip(), 'Form 123')
        with patch('pypdf.PageObject.extract_text', return_value='/uni0647.f/g12'):
            data = read('1', 6)
            self.assertEqual(data['text'], 'Form 1')
            self.assertEqual(data['pages_total'], 2)
            self.assertEqual(data['page_range'], {'start':1, 'end':1})
            self.assertFalse(data['ocr_available'] or data['ocr_performed'])
        self.assertEqual(read('2')['text'], '')
        self.assertIn('pdf_text_unavailable', read('2')['extraction_warnings'])
        with self.assertRaises(ValueError):
            read('3')
        with self.assertRaises(ValueError):
            parse_document(b'%PDF-broken', url=URL+'a.pdf', content_type='application/pdf')

    def test_pdf_rtl_ligature_and_unmapped_font(self):
        from pypdf.generic import ArrayObject, NumberObject

        def extract(names, cmap=None):
            writer = PdfWriter()
            page = writer.add_blank_page(240, 120)
            font = DictionaryObject({
                NameObject('/Type'): NameObject('/Font'),
                NameObject('/Subtype'): NameObject('/Type1'),
                NameObject('/BaseFont'): NameObject('/Helvetica'),
                NameObject('/Encoding'): DictionaryObject({
                    NameObject('/Differences'): ArrayObject([NumberObject(1), *map(NameObject, names)])
                })
            })
            if cmap:
                mapping = DecodedStreamObject()
                mapping.set_data(cmap)
                font[NameObject('/ToUnicode')] = writer._add_object(mapping)
            page['/Resources'][NameObject('/Font')] = DictionaryObject({NameObject('/F'): font})
            stream = DecodedStreamObject()
            stream.set_data(b'BT /F 12 Tf 10 80 Td <01020304> Tj ET')
            page[NameObject('/Contents')] = writer._add_object(stream)
            buf = BytesIO()
            writer.write(buf)
            return parse_document(buf.getvalue(), url=URL+'a.pdf', content_type='application/pdf')

        names = ['/uni0647.f','/uni0631','/uni06450627.fina','/uniFEB7']
        result = extract(names)
        self.assertEqual(result['text'].strip(), 'شماره')
        self.assertNotIn('pdf_font_mapping_uncertain',result.get('extraction_warnings',[]))
        # A second font with unmapped names can trigger fallback on a page
        # whose primary font already supplies a logical RTL sequence.
        cmap = b'''begincmap
1 begincodespacerange
<00> <FF>
endcodespacerange
4 beginbfchar
<01> <0647>
<02> <0631>
<03> <06450627>
<04> <FEB7>
endbfchar
endcmap'''
        with patch('pypdf.PageObject.extract_text', return_value='/g12'):
            self.assertEqual(extract(names,cmap)['text'].strip(), 'شماره')
        unknown = extract(['/g12','/g3','/g90','/g47'])
        self.assertIn('pdf_font_mapping_uncertain',unknown['extraction_warnings'])
        self.assertNotIn('/g12',unknown['text'])

    def test_pdf_numbered_glyphs_require_matching_metrics(self):
        from pypdf.generic import ArrayObject, NumberObject
        from shahab_mcp_core.parsers import _pdfium_cmap

        font = DictionaryObject()
        font.update({
            '/Subtype': '/Type1', '/BaseFont': '/ABCDEF+BMitraBold',
            '/FontDescriptor': DictionaryObject({
                '/FontName': '/ABCDEF+BMitraBold', '/FontBBox': [-96,-509,1179,1099]}),
            '/Encoding': DictionaryObject({'/Differences': ArrayObject([
                NumberObject(5), *map(NameObject, ['/g129','/g89','/g3','/g12'])])}),
            '/FirstChar': 5, '/LastChar': 8, '/Widths': ArrayObject([362,202,227,223]),
        })
        cmap = _pdfium_cmap(font)
        self.assertIn(b'<05> <0632>', cmap)
        self.assertIn(b'<06> <0627>', cmap)
        self.assertIn(b'<07> <0020>', cmap)
        self.assertIn(b'<08> <002E>', cmap)
        for key, bad in [('/Widths',[362,202,227,224]), ('/BaseFont','/ABCDEF+Other'),
                         ('/LastChar',9), ('/FontDescriptor',DictionaryObject({
                             '/FontName':'/ABCDEF+BMitraBold','/FontBBox':[0,0,1,1]}))]:
            with self.subTest(key=key):
                self.assertIsNone(_pdfium_cmap({**font, key:bad}))

    def test_pdf_identity_glyph_requires_exact_outline(self):
        import hashlib
        import struct
        from pypdf.generic import ArrayObject
        from shahab_mcp_core import parsers

        # Minimal long-loca fixture with a composite and a component.
        data = bytearray(144)
        struct.pack_into(">IH", data, 0, 0x10000, 3)
        for i, record in enumerate([(b"head",60,54),(b"loca",116,16),(b"glyf",132,12)]):
            struct.pack_into(">4s4xII",data,12+16*i,*record)
        struct.pack_into(">h",data,110,1)
        struct.pack_into(">4I",data,116,0,0,6,12)
        data[132:] = b"parentchild!"
        program = DecodedStreamObject()
        program.set_data(bytes(data))
        mapping = DecodedStreamObject()
        mapping.set_data(b"2 beginbfchar\n<0001> <FFFD>\n<0002> <0627>\nendbfchar")
        descendant = DictionaryObject({'/Subtype':'/CIDFontType2','/CIDToGIDMap':'/Identity',
            '/FontDescriptor':DictionaryObject({'/FontFile2':program})})
        font = DictionaryObject({'/Subtype':'/Type0','/Encoding':'/Identity-H',
            '/DescendantFonts':ArrayObject([descendant]), '/ToUnicode':mapping})
        digest = hashlib.sha256(data[132:]).hexdigest()
        with patch.object(parsers, '_RTL_OUTLINES', {1:((2,),digest,'0628')}):
            self.assertEqual(parsers._pdfium_cmap(font),mapping.get_data().replace(b'FFFD',b'0628'))
            self.assertIn(b'FFFD',mapping.get_data())
            program.set_data(bytes(data[:-1])+b'X')
            self.assertIsNone(parsers._pdfium_cmap(font))

    def test_table_coordinates(self):
        rows = html('<table><tr><th rowspan="2">A</th><th colspan="2">B</th></tr>'
                    '<tr><td></td><td>C</td></tr><tr><td rowspan="-1" colspan="9999999">D</td>'
                    '<td>E</td></tr></table>')['tables'][0]['rows']
        self.assertEqual(rows[1]['cells'], ['', 'C'])
        self.assertEqual(rows[0]['layout'][0]['rowspan'], 2)
        self.assertEqual(rows[0]['layout'][1]['colspan'], 2)
        self.assertEqual([c['column'] for c in rows[1]['layout']], [1,2])
        self.assertEqual(rows[2]['layout'][1]['column'], 1)
        self.assertEqual(html('<table><tr><td>Z</td></tr></table>')['tables'][0]['rows'],
                         [{'header': False, 'cells':['Z']}])

    def test_only_content_matches(self):
        with tempfile.TemporaryDirectory() as td:
            profile = make_profile(Path(td))
            registry = PublicRegistry(profile)
            client = SourceClient(profile, transport=httpx.MockTransport(lambda req: self.fail('dispatch')))
            adapter = GenericBankAdapter(profile, client, registry)
            nav = '<nav>ضمانت astronomy</nav><footer>astronomy ضمانت</footer>'
            for path, body in [('a','other'), ('b','<a href="/reference">ضمانت astronomy</a>')]:
                parsed = html(nav+'<p>'+body+'</p><a href="/astronomy">more</a>')
                registry.put('pages','page',URL+path,dict(title=path, summary=parsed['text'],
                    search_content=searchable_content(parsed), content_source_sha256='a'*64),'page_id')
            registry.put('documents','document',URL+'astronomy',dict(title='ضمانت astronomy'),'document_id')
            registry.put('pages','page',URL+'astronomy',dict(title='other'),'page_id')
            for query in ('ضمانت','astronomy'):
                result = adapter.call('search',dict(query=query))
                self.assertEqual({i['title'] for i in result.data['items']}, {'b','ضمانت astronomy'})
            saved = json.loads(registry.path.read_text(encoding="utf-8"))
            for row in saved["pages"].values():
                row.pop("search_index_version", None)
            registry.path.write_text(json.dumps(saved), encoding="utf-8")
            reopened = GenericBankAdapter(profile, client, PublicRegistry(profile))
            result = reopened.call('search',dict(query='astronomy'))
            self.assertIn('legacy_search_content_requires_reread',result.warnings)
            self.assertEqual([i['title'] for i in result.data['items']], ['ضمانت astronomy'])
            client.close()


class ErrorTests(unittest.IsolatedAsyncioTestCase):
    async def test_source_error_stdio(self):
        with tempfile.TemporaryDirectory() as td:
            make_profile(Path(td))
            code = """
import sys
from shahab_mcp_core.profile import load_profile
from shahab_mcp_core.adapter import GenericBankAdapter
from shahab_mcp_core.source import SourceError
from shahab_mcp_core.server import run_stdio
profile = load_profile(sys.argv[1])
adapter = GenericBankAdapter(profile)
def fail(query, **kwargs):
    if query == 'blocked':
        raise SourceError(query)
    raise SourceError(query, network_attempts=2, response_body_bytes=513,
                      redirect_chain=[{'status':302}])
adapter._search = fail
run_stdio(profile, adapter)
"""
            params = StdioServerParameters(command=sys.executable,
                args=['-c',code,str(Path(td)/'config/bank_profile.json')])
            async with Client(params, read_timeout_seconds=20) as client:
                for code, status, counts in [('blocked','blocked',(0,0)), ('redirect_limit','blocked',(2,513)),
                                             ('invalid_response','error',(2,513))]:
                    result = await client.call_tool('fixture_search', {'query':code})
                    self.assertFalse(result.is_error)
                    data = result.structured_content
                    self.assertEqual((data['status'],data['warnings']), (status,[code]))
                    error = data['error']
                    self.assertEqual(error['code'],code)
                    self.assertEqual((error['network_attempts'],error['response_body_bytes']),tuple(map(str,counts)))
                    if counts[0]:
                        self.assertEqual(json.loads(error['redirect_chain_json']),[{'status':302}])
