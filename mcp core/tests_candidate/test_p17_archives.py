"""Archive reader diagnostics; local fixtures are never live-bank acceptance."""
import base64,hashlib,io,json,stat,tempfile,types,unittest,warnings,zipfile
from pathlib import Path
from test_p17_get_documents import get_setup
from test_p17_post_documents import PostDocuments,workbook
from test_p17_docx_image import png_bytes
from test_p13_trusted_extensions import manifest
from test_read_flow import fixture
from test_host_authority import validate
from shahab_mcp_core.read_extensions import document_media_types
from shahab_mcp_core.read_archive import decode_archive

# Small RAR5 diagnostic archives produced with the trusted WinRAR engine from
# a controlled non-bank text fixture, one stored and one compressed.
STORED=base64.b64decode("UmFyIRoHAQDz4YLrCwEFBwAGAQGAgIAACwbTNyYCAwvQFATQFCBeqHbLgAAACnB1YmxpYy50eHQKAwJbgFtffJTdAWNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCmNvbnRyb2xsZWQgYXJjaGl2ZSBmaXh0dXJlIHRleHQgCh13VlEDBQQA")
COMPRESSED=base64.b64decode("UmFyIRoHAQDz4YLrCwEFBwAGAQGAgIAAIhZuVyYCAwuyAATQFCBeqHbLgAUACnB1YmxpYy50eHQKAwJbgFtffJTdAcG0LyMEMvpD/uFdmqV5GhRoUqjv/hxm4BPMyqTL0fcw7McC8JpekZX08giT9FqBaiaAHXdWUQMFBAA=")
TEXT=("controlled archive fixture text \n"*80).encode()
OPTIONS=dict(max_expanded_bytes=100000,max_records=64,max_depth=8,max_chars=10000,max_rows=32,max_columns=32,max_pixels=100000)
ZIP="application/x-zip-compressed"
RAR="application/vnd.rar"

def zip_bytes(entries):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,value in entries:z.writestr(name,value)
    return out.getvalue()

def direct(raw,kind,**changes):
    return decode_archive(raw,kind,OPTIONS|changes,types.SimpleNamespace(checkpoint=lambda:None))

def archive_setup(p,kind,options=None):
    rule=get_setup(p,"pdf");mime=ZIP if kind=="zip" else RAR
    opts=OPTIONS|{'extension_manifest':manifest(extension_id='codec.'+kind,implementation='builtin.codec.'+kind+'.v1',media_types=sorted(document_media_types(kind)),capabilities=['decode']).decode(),'extension_id':'codec.'+kind,'media_type':mime}|(options or {})
    rule['steps'][0]['accept']=mime
    rule['result']['decoder']=dict(format=kind,media=mime,options=opts)
    props={k:{'type':'string'} for k in ('container_json','member','format','status','sha256','archive_sha256','content_json')};props['size']={'type':'integer'}
    rule['result'].update(fields={k:k for k in props},schema=dict(type='object',additionalProperties=False,properties=props,required=list(props)))
    return rule

def expected(raw):
    return [dict(container_json='[]',member='public.txt',format='text',status='decoded',size=len(TEXT),sha256=hashlib.sha256(TEXT).hexdigest(),archive_sha256=hashlib.sha256(raw).hexdigest(),content_json=json.dumps(TEXT.decode(),ensure_ascii=False,separators=(',',':')))]

class ArchiveDiagnostics(unittest.TestCase):
    def test_zip_nested_and_unknown_bytes(self):
        nested=zip_bytes([('actual.txt',b'public nested text')]); raw=zip_bytes([('dir/',b''),('document',png_bytes()),('dir/opaque.bin',b'\x00\xff'),('nested.zip',nested)])
        out=direct(raw,'zip');self.assertEqual(len(out),5); self.assertEqual(out[0]['status'],'directory');self.assertEqual(json.loads(out[1]['content_json'])['format'],'PNG');self.assertEqual(json.loads(out[2]['content_json']),{'encoding':'base64','data':'AP8='});self.assertEqual(out[3]['status'],'archive');self.assertEqual(json.loads(out[4]['container_json']),['nested.zip']);self.assertEqual(json.loads(out[4]['content_json']),'public nested text')
    def test_xlsx_member_uses_existing_consumer(self):
        [entry]=direct(zip_bytes([('book.xlsx',workbook())]),'zip'); result=json.loads(entry['content_json']); self.assertEqual(result['document_type'],'xlsx');self.assertEqual(result['sheets'][0]['rows'],[['Public',4],[True,None]])
    def test_paths_duplicate_and_symlink_are_denied(self):
        link=zipfile.ZipInfo('link');link.create_system=3;link.external_attr=(stat.S_IFLNK|0o777)<<16
        cases=[[('../escape',b'x')],[('/root',b'x')],[('C:/escape',b'x')],[(link,b'x')],[('same',b'x'),('same',b'y')]]
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            for i,entries in enumerate(cases):
                with self.subTest(case=i),self.assertRaises(ValueError):direct(zip_bytes(entries),'zip')
            # ZipInfo normalizes the host separator on Windows.
            physical=zip_bytes([("x/escape",b"x")]).replace(b"x/escape",b"x"+bytes([92])+b"escape")
            with self.assertRaises(ValueError):direct(physical,"zip")
    def test_cumulative_expansion_record_and_depth_budgets(self):
        raw=zip_bytes([('a.txt',b'a'*7),('b.txt',b'b'*7)])
        for opt in ({'max_expanded_bytes':13},{'max_records':1}):
            with self.subTest(opt=opt),self.assertRaises(ValueError):direct(raw,'zip',**opt)
        with self.assertRaises(ValueError):direct(zip_bytes([('nested.zip',raw)]),'zip',max_depth=1)
    def test_corrupt_mismatched_magic_fails(self):
        with self.assertRaises(ValueError):direct(b'MZ'+STORED,'rar')
        with self.assertRaises(ValueError):direct(STORED,'zip')
        with self.assertRaises((ValueError,zipfile.BadZipFile)):direct(b'PK\x03\x04invalid','zip')
    def test_encrypted_zip_and_missing_rar_engine_fail_closed(self):
        from unittest.mock import patch
        archive=bytearray(zip_bytes([('public.txt',b'x')]))
        # Set the traditional encryption flag in local and central headers;
        # reject from metadata before attempting any member decryption.
        local=archive.index(b"PK\x03\x04");central=archive.index(b"PK\x01\x02")
        archive[local+6]|=1;archive[central+8]|=1
        with self.assertRaisesRegex(ValueError,"unsafe_or_encrypted_archive"):direct(bytes(archive),'zip')
        with patch.dict('os.environ',{'PATH':''}):
            with self.assertRaisesRegex(ValueError,"rar_decoder_unavailable"):direct(COMPRESSED,'rar')
    def test_archive_runtime_error_keeps_fixed_code_through_read_flow(self):
        from unittest.mock import patch
        from shahab_mcp_core.read_archive import ArchiveRuntimeError
        from shahab_mcp_core.read_flow import _steps
        from shahab_mcp_core.source import SourceError
        from run_post_candidate import OwnerReadFailure
        with patch.dict('os.environ',{'PATH':''}):
            with self.assertRaises(ArchiveRuntimeError) as missing:
                direct(COMPRESSED,'rar')
            self.assertEqual(missing.exception.code,"rar_decoder_unavailable")
            # A stored archive needs no native decompressor.
            self.assertEqual(direct(STORED,'rar'),expected(STORED))
        client=types.SimpleNamespace(profile=types.SimpleNamespace(profile=None))
        rule={"steps":[],"expires":"2030-01-01T00:00:00+00:00"}
        for code in ("rar_decoder_unavailable","rar_decode_failed"):
            with self.subTest(code=code),patch(
                    "shahab_mcp_core.read_plan.run_plan",side_effect=ArchiveRuntimeError(code)):
                with self.assertRaises(SourceError) as failure:
                    _steps(client,"session","run",rule,1)
                self.assertEqual(failure.exception.code,code)
                self.assertEqual(failure.exception.diagnostic["control"],code)
                owner=OwnerReadFailure(1,"request_budget_authority_error",
                    {"primary_error_code":code,"raw":"must not escape","flow_close_denied":True})
                self.assertEqual(owner.public_diagnostic(),
                    {"primary_error_code":code,"flow_close_denied":True})
        with self.assertRaises(ValueError):
            ArchiveRuntimeError("arbitrary-value-not-allowed")

    def test_rar5_stored(self):self.assertEqual(direct(STORED,'rar'),expected(STORED))
    def test_policy_aliases_and_native_gate(self):
        for kind in ('zip','rar'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
                p,plan,loaded,path,profile=fixture(Path(td));rule=archive_setup(p,kind);validate(p,plan,loaded.profile,path,profile)
                rule.pop('resource_policy_v1')
                with self.assertRaises(ValueError):validate(p,plan,loaded.profile,path,profile)
    def test_manifest_must_bind_exact_archive_alias(self):
        from shahab_mcp_core.read_payload import mime
        with tempfile.TemporaryDirectory() as td:
            p,_,_,_,_=fixture(Path(td));rule=archive_setup(p,'zip');dec=rule['result']['decoder'];self.assertEqual(mime(dec),ZIP);dec['options']['media_type']='application/pdf'
            with self.assertRaises(ValueError):mime(dec)

class ArchiveNative(unittest.TestCase):
    def test_native_rar_missing_decoder_reports_primary(self):
        import os
        from unittest.mock import patch
        name="unrar.exe" if os.name=="nt" else "unrar"
        reduced=os.pathsep.join(value for value in os.environ.get("PATH","").split(os.pathsep)
            if not (Path(value.strip('"')).is_absolute() and
                    (Path(value.strip('"'))/name).is_file()))
        with patch.dict("os.environ",{"PATH":reduced}):
            PostDocuments().actual("rar",COMPRESSED,RAR,setup_rule=archive_setup,
                method="GET",expected=False,expected_primary_error="rar_decoder_unavailable")
    def test_native_zip(self):
        raw=zip_bytes([('public.txt',TEXT)])
        PostDocuments().actual('zip',raw,ZIP,setup_rule=archive_setup,method='GET',oracle=expected)
    def test_native_rar_stored(self):
        PostDocuments().actual('rar',STORED,RAR,setup_rule=archive_setup,method='GET',oracle=expected)
    def test_native_rar_compressed(self):
        PostDocuments().actual('rar',COMPRESSED,RAR,setup_rule=archive_setup,method='GET',oracle=expected)

if __name__=='__main__':unittest.main()
