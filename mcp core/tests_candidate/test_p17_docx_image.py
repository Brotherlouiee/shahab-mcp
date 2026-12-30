"""P17 DOCX/image parser and selection diagnostics, not live acceptance."""
import hashlib
from io import BytesIO
import struct
import unittest
import zlib
import zipfile
import tempfile
from pathlib import Path
from test_p17_post_documents import setup as old_setup
import test_p17_post_documents as post_documents
from test_read_flow import fixture
from shahab_mcp_core.parsers import parse_document
from shahab_mcp_core.read_payload import mime,unpack
from shahab_mcp_core.read_flow import validate_rule
from test_p13_trusted_extensions import manifest

DOCX='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
PNG='image/png'
JPEG='image/jpeg'

def word_bytes(extra=None):
    ns='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    files={
      '[Content_Types].xml':'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
      '_rels/.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
      'word/document.xml':f'<w:document xmlns:w="{ns}"><w:body><w:p><w:r><w:t>Public heading</w:t></w:r></w:p><w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w="1000"/><w:gridCol w:w="1000"/></w:tblGrid><w:tr><w:tc><w:p><w:r><w:t>Public A</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Public B</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p><w:r><w:t>End</w:t></w:r></w:p></w:body></w:document>'}
    files.update(extra or {})
    out=BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,value in files.items():z.writestr(name,value)
    return out.getvalue()

def png_bytes():
    def chunk(name,raw):
        return struct.pack('>I',len(raw))+name+raw+struct.pack('>I',zlib.crc32(name+raw))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',2,1,8,2,0,0,0))
            +chunk(b'IDAT',zlib.compress(b'\x00\xff\x00\x00\x00\xff\x00'))+chunk(b'IEND',b''))

def jpeg_bytes():
    from PIL import Image
    out=BytesIO()
    with Image.new('RGB',(3,2),'red') as image:image.save(out,format='JPEG')
    return out.getvalue()

def word_parse(raw,**kwargs):
    opts=dict(url='',content_type=DOCX,claimed_type='docx',strict_consumer=True,
              max_expanded_bytes=4096,max_records=16,max_chars=512)
    opts.update(kwargs)
    return parse_document(raw,**opts)

def image_parse(raw,kind,**kwargs):
    opts=dict(url='',content_type=PNG if kind=='png' else JPEG,claimed_type=kind,
              strict_consumer=True,max_pixels=16)
    opts.update(kwargs)
    return parse_document(raw,**opts)

def configured(p,kind,options=None):
    rule=old_setup(p,'pdf')
    media={'docx':DOCX,'png':PNG,'jpeg':JPEG}[kind]
    opts={'extension_manifest':manifest(extension_id='codec.'+kind,implementation='builtin.codec.'+kind+'.v1',media_types=[media],capabilities=['decode']).decode(),'extension_id':'codec.'+kind,'media_type':media}
    opts.update({'max_expanded_bytes':4096,'max_records':16,'max_chars':512} if kind=='docx' else {'max_pixels':16})
    opts.update(options or {})
    rule['steps'][0]['accept']=media
    rule['result']['decoder']=dict(format=kind,media=media,options=opts)
    props={'path':{'type':'string'},'text':{'type':'string'},'kind':{'type':'string'}} if kind=='docx' else {'width':{'type':'integer'},'height':{'type':'integer'},'format':{'type':'string'},'frames':{'type':'integer'}}
    props.update(size={'type':'integer'},sha256={'type':'string'})
    rule['result']['fields']={k:k for k in props}
    rule['result']['schema']=dict(type='object',additionalProperties=False,properties=props,required=list(props))
    return rule

class DocxImageDiagnostics(unittest.TestCase):
    def test_word_order_cells_and_text(self):
        actual=word_parse(word_bytes())
        self.assertEqual(actual['document_type'],'docx')
        self.assertEqual(actual['blocks'],[
            {'kind':'paragraph','path':'1','text':'Public heading'},
            {'kind':'cell_paragraph','path':'2/r1/c1/1','text':'Public A'},
            {'kind':'cell_paragraph','path':'2/r1/c2/1','text':'Public B'},
            {'kind':'paragraph','path':'3','text':'End'}])

    def test_word_rejects_archive_active_and_bounds(self):
        for raw,opts in [(b'PK-invalid',{}),(word_bytes({'../unsafe':'x'}),{}),
                         (word_bytes({'word/vbaProject.bin':'x'}),{}),
                         (word_bytes(),{'max_expanded_bytes':32}),
                         (word_bytes(),{'max_records':1}),
                         (word_bytes(),{'max_chars':1})]:
            with self.subTest(opts=opts),self.assertRaises(Exception):word_parse(raw,**opts)

    def test_word_inert_external_reference_not_fetched(self):
        # The SDK keeps the target_ref string and does not dereference it.
        from unittest.mock import patch
        relns='http://schemas.openxmlformats.org/package/2006/relationships'
        typ='http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
        def rel(kind):
            return f'<Relationships xmlns="{relns}"><Relationship Id="rId1" Type="{typ}{kind}" Target="https://invalid.example.invalid/not-read" TargetMode="External"/></Relationships>'
        with patch('socket.create_connection',side_effect=AssertionError('unexpected network')):
            val=word_parse(word_bytes({'word/_rels/document.xml.rels':rel('attachedTemplate')}))
            self.assertEqual(val['blocks'][0]['text'],'Public heading')
            self.assertNotIn('invalid.example.invalid',str(val))
            with self.assertRaisesRegex(ValueError,'docx_external_active_relationship'):
                word_parse(word_bytes({'word/_rels/document.xml.rels':rel('oleObject')}))

    def test_png_jpeg_actual_dimensions(self):
        for k,raw,wh in [('png',png_bytes(),(2,1)),('jpeg',jpeg_bytes(),(3,2))]:
            data=image_parse(raw,k)
            self.assertEqual(data['document_type'],k)
            self.assertEqual((data['width'],data['height']),wh)
            self.assertEqual(data['frames'],1)
            self.assertEqual(data['size'],len(raw));self.assertEqual(data['sha256'],hashlib.sha256(raw).hexdigest())

    def test_image_wrong_format_corruption_and_pixel_budget(self):
        raw=png_bytes()
        for kind,body,opts in [('jpeg',raw,{}),('png',raw[:-10],{}),
                               ('jpeg',jpeg_bytes()[:-20],{}),
                               ('png',raw,{'max_pixels':1})]:
            with self.subTest(kind=kind,opts=opts),self.assertRaises(Exception):image_parse(body,kind,**opts)

    def test_exact_manifest_requires_native_admission(self):
        for kind,raw in [('docx',word_bytes()),('png',png_bytes()),('jpeg',jpeg_bytes())]:
            with tempfile.TemporaryDirectory() as td:
                p,_,loaded,_,_=fixture(Path(td))
                rule=configured(p,kind);decoder=rule['result']['decoder']
                validate_rule(rule,p['domains'],loaded.profile.runtime.max_response_bytes)
                self.assertEqual(mime(decoder),decoder['media'])
                with self.assertRaisesRegex(ValueError,'resource_runtime_unverified'):
                    unpack(kind,raw,decoder['options'])
                del rule['resource_policy_v1']
                with self.assertRaises(ValueError):validate_rule(rule,p['domains'],loaded.profile.runtime.max_response_bytes)


class NativeDocxImage(unittest.TestCase):
    """Reuse exact existing P08 gated Host/TLS fixture; diagnostics, not live."""
    def test_native_word(self):
        def oracle(raw):
            evidence=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            return [dict(kind=k,path=p,text=t,**evidence) for k,p,t in [
                ('paragraph','1','Public heading'),('cell_paragraph','2/r1/c1/1','Public A'),
                ('cell_paragraph','2/r1/c2/1','Public B'),('paragraph','3','End')]]
        post_documents.PostDocuments.actual(self,'docx',word_bytes(),DOCX,setup_rule=configured,oracle=oracle)

    def test_native_png_jpeg(self):
        for kind,raw,media,wh in [('png',png_bytes(),PNG,(2,1)),('jpeg',jpeg_bytes(),JPEG,(3,2))]:
            with self.subTest(kind=kind):
                def oracle(body):
                    return [dict(width=wh[0],height=wh[1],frames=1,format=kind.upper(),
                                 size=len(body),sha256=hashlib.sha256(body).hexdigest())]
                post_documents.PostDocuments.actual(self,kind,raw,media,setup_rule=configured,oracle=oracle)

    def test_native_rejects_bad_image_and_document(self):
        post_documents.PostDocuments.actual(self,'png',png_bytes(),PNG,setup_rule=configured,
                             options={'max_pixels':1},expected=False)
        post_documents.PostDocuments.actual(self,'docx',word_bytes({'../unsafe':'x'}),DOCX,
                             setup_rule=configured,expected=False)

if __name__=='__main__':unittest.main()
