"""Read archive members in memory through existing strict document consumers.

No archive member is written to a filesystem, executed, or used as authority.
Every archive is covered by the existing native worker envelope; caller-approved
record, expansion and depth budgets are shared across nested archives.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
from pathlib import PurePosixPath
import re
import os
from pathlib import Path
import stat
import zipfile

from .read_resources import BoundedBytes

ZIP_MAGIC=(b"PK\x03\x04",b"PK\x05\x06")
RAR_MAGIC=(b"Rar!\x1a\x07\x00",b"Rar!\x1a\x07\x01\x00")


class ArchiveRuntimeError(ValueError):
    """Fixed decoder classifications; never expose executable paths or stderr."""
    CODES=frozenset({"rar_decoder_unavailable","rar_decode_failed"})

    def __init__(self,code):
        if code not in self.CODES:raise ValueError("invalid_archive_runtime_error")
        super().__init__(code)
        self.code=code


def _name(value, directory):
    if not isinstance(value,str) or not value or "\x00" in value or "\\" in value or value.startswith("/") or re.match(r"^[A-Za-z]:",value):
        raise ValueError("unsafe_archive_member")
    path=value[:-1] if directory and value.endswith("/") else value
    if not path or any(part in ("", ".", "..") for part in path.split("/")):
        raise ValueError("unsafe_archive_member")
    return path


def _zip_entries(z):
    for i in z.infolist():
        if i.filename!=i.orig_filename or i.flag_bits & 1:
            raise ValueError("unsafe_or_encrypted_archive")
        directory=i.is_dir()
        mode=stat.S_IFMT(i.external_attr>>16) if i.create_system==3 else 0
        if mode not in (0,stat.S_IFDIR if directory else stat.S_IFREG):
            raise ValueError("unsafe_archive_member")
        yield i, _name(i.filename,directory), i.file_size, directory


def _rar_entries(z):
    if z.needs_password() or len(z.volumelist())!=1:
        raise ValueError("encrypted_or_multivolume_archive")
    for i in z.infolist():
        directory=i.is_dir()
        if i.needs_password() or i.is_symlink() or i.file_redir is not None or not (directory or i.is_file()):
            raise ValueError("unsafe_or_encrypted_archive")
        name=_name(i.filename,directory)
        # UnRAR selects by filename patterns, not raw entry identity. Never
        # pass a wildcard or switch-like name as a decompression selection.
        if any(c in name for c in "*?") or name.startswith(("-","@")):
            raise ValueError("unsafe_archive_member_selection")
        yield i,name,i.file_size,directory


def _open_rar(raw):
    """Use the optional pinned Python reader; UnRAR is a trusted runtime dependency."""
    import rarfile
    if not raw.startswith(RAR_MAGIC):raise ValueError("invalid_rar")
    def header(h):
        # Never search a second volume in the host filesystem. Also reject
        # old file versions which rarfile otherwise silently omits.
        if ((h.type==rarfile.RAR_BLOCK_MAIN and h.flags&rarfile.RAR_MAIN_VOLUME) or
                (h.type==rarfile.RAR_BLOCK_FILE and h.flags&(rarfile.RAR_FILE_SPLIT_BEFORE|rarfile.RAR_FILE_SPLIT_AFTER)) or
                (h.type==rarfile.RAR_BLOCK_ENDARC and h.flags&rarfile.RAR_ENDARC_NEXT_VOLUME) or
                getattr(h,"file_version",0)):
            raise ValueError("unsupported_archive_volume_or_version")
    return rarfile.RarFile(io.BytesIO(raw),mode="r",crc_check=True,errors="strict",part_only=True,info_callback=header)


def _open_rar_member(z,i):
    import rarfile
    if i.compress_type!=rarfile.RAR_M0 or z.is_solid():
        name="unrar.exe" if os.name=="nt" else "unrar"
        executable=None
        # Only absolute directories from the trusted process environment;
        # never search an archive path or the current working directory.
        for directory in os.environ.get("PATH","").split(os.pathsep):
            root=Path(directory.strip('"'))
            if not root.is_absolute():continue
            candidate=root/name
            if candidate.is_file() and os.access(candidate,os.X_OK):
                executable=str(candidate.resolve(strict=True));break
        if not executable:raise ArchiveRuntimeError("rar_decoder_unavailable")
        # No model/policy-supplied executable path and no backend fallback.
        # The existing OS Job/cgroup contains the short-lived decompressor.
        rarfile.UNRAR_TOOL=executable
        rarfile.tool_setup(unrar=True,unar=False,bsdtar=False,sevenzip=False,sevenzip2=False,force=True)
    return z.open(i)


class _State:
    def __init__(self,options,budget):
        self.options=options;self.budget=budget;self.remaining=options["max_expanded_bytes"]
        self.records=options["max_records"];self.out=[]
    def checkpoint(self):self.budget.checkpoint()
    def use_records(self,n):
        if type(n) is not int or n<0 or n>self.records:raise ValueError("archive_record_budget_exhausted")
        self.records-=n
    def read(self,stream,size):
        if type(size) is not int or size<0 or size>self.remaining:raise ValueError("archive_expansion_budget_exhausted")
        self.remaining-=size
        sink=BoundedBytes(size)
        try:
            while True:
                self.checkpoint();chunk=stream.read(min(64*1024,size-len(sink)+1))
                if not chunk:break
                if len(chunk)>size-len(sink):raise ValueError("archive_size_mismatch")
                sink.extend(chunk)
            if len(sink)!=size:raise ValueError("archive_size_mismatch")
            return sink.finish()
        finally:sink.close()


def _kind(name,data):
    suffix=PurePosixPath(name).suffix.lower()
    known={".pdf":"pdf",".docx":"docx",".xlsx":"xlsx",".png":"png",".jpg":"jpeg",".jpeg":"jpeg",
           ".zip":"zip",".rar":"rar",".txt":"text",".csv":"csv",".tsv":"tsv",".json":"json",".xml":"xml",".html":"html",".htm":"html"}
    if suffix in known:return known[suffix]
    if data.startswith(b"%PDF-"):return "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):return "png"
    if data.startswith(b"\xff\xd8\xff"):return "jpeg"
    if data.startswith(RAR_MAGIC):return "rar"
    if data.startswith(ZIP_MAGIC):
        with zipfile.ZipFile(io.BytesIO(data),"r") as z:
            names=set(z.namelist())
            if "[Content_Types].xml" in names:
                if "word/document.xml" in names:return "docx"
                if "xl/workbook.xml" in names:return "xlsx"
        return "zip"
    return "binary"


def _content(name,data,state,kind):
    """Reuse strict parsers and preserve unknown member bytes as raw data."""
    from .parsers import parse_document
    from .read_payload import unpack
    opts=state.options
    if kind in ("pdf","docx","xlsx","png","jpeg"):
        from .read_extensions import DOCUMENT_MEDIA
        common=dict(url=name,content_type=DOCUMENT_MEDIA[kind],claimed_type=kind,strict_consumer=True)
        if kind in ("docx","xlsx"):
            # OOXML is itself a ZIP. Charge its nested declared expansion
            # under the same archive budget before the existing strict parser
            # verifies/decompresses the package. No Office member is executed.
            with zipfile.ZipFile(io.BytesIO(data),"r") as office:
                expanded=sum(x.file_size for x in office.infolist())
                if expanded>state.remaining:raise ValueError("archive_expansion_budget_exhausted")
                state.remaining-=expanded
        if kind=="pdf":content=parse_document(data,max_chars=opts["max_chars"],**common)
        elif kind=="docx":
            content=parse_document(data,max_chars=opts["max_chars"],max_records=opts["max_records"],max_expanded_bytes=opts["max_expanded_bytes"],**common)
            state.use_records(len(content["blocks"]))
        elif kind in ("png","jpeg"):
            content=parse_document(data,max_pixels=opts["max_pixels"],**common)
        else:
            # First validate the complete OOXML package with the existing
            # strict consumer before loading sheet metadata.
            args=dict(max_rows=opts["max_rows"],max_columns=opts["max_columns"],max_expanded_bytes=opts["max_expanded_bytes"],**common)
            first=parse_document(data,**args)
            from openpyxl import load_workbook
            book=load_workbook(io.BytesIO(data),read_only=True,data_only=True,keep_links=False)
            try:names=list(book.sheetnames)
            finally:book.close()
            sheets=[]
            for sheet in names:
                state.checkpoint();parsed=first if first["sheet"]==sheet else parse_document(data,sheet=sheet,**args)
                state.use_records(sum(len(row) for row in parsed["rows"]));sheets.append(parsed)
            content={"document_type":"xlsx","sheets":sheets}
        return kind,"decoded",content
    if kind in ("text","csv","tsv","json","xml","html"):
        content=unpack(kind,data,{})
        if isinstance(content,str) and len(content)>opts["max_chars"]:raise ValueError("archive_text_budget_exhausted")
        if isinstance(content,list):state.use_records(len(content))
        return kind,"decoded",content
    return "binary","raw",{"encoding":"base64","data":base64.b64encode(data).decode("ascii")}


def _walk(raw,kind,chain,state):
    state.checkpoint()
    if len(chain)>=state.options["max_depth"]:raise ValueError("archive_depth_budget_exhausted")
    if kind=="zip":
        if not raw.startswith(ZIP_MAGIC):raise ValueError("invalid_zip")
        z=zipfile.ZipFile(io.BytesIO(raw),mode="r"); entries=_zip_entries; opener=lambda z,i:z.open(i,"r")
    else:
        z=_open_rar(raw);entries=_rar_entries;opener=_open_rar_member
    with z:
        # Validate identities, declared expansion and count before member reads.
        members=list(entries(z));names=[n for _,n,_,_ in members]
        if len(set(names))!=len(names) or len(members)>state.records:
            raise ValueError("duplicate_or_excess_archive_members")
        if any(type(size) is not int or size<0 or directory and size for _,_,size,directory in members) or sum(size for _,_,size,_ in members)>state.remaining:
            raise ValueError("archive_expansion_budget_exhausted")
        archive_digest=hashlib.sha256(raw).hexdigest()
        for entry,name,size,directory in members:
            state.checkpoint();state.use_records(1)
            if directory:data=b""; fmt,status,content="directory","directory",None
            else:
                try:
                    with opener(z,entry) as stream:data=state.read(stream,size)
                except Exception as exc:
                    if kind=="rar":
                        import rarfile
                        if isinstance(exc,rarfile.RarCannotExec):
                            raise ArchiveRuntimeError("rar_decoder_unavailable") from None
                        if isinstance(exc,rarfile.RarExecError):
                            raise ArchiveRuntimeError("rar_decode_failed") from None
                    raise
                detected=_kind(name,data)
                if detected in ("zip","rar"):fmt,status,content=detected,"archive",None
                else:fmt,status,content=_content(name,data,state,detected)
            state.out.append(dict(container_json=json.dumps(chain,ensure_ascii=False),member=name,format=fmt,status=status,size=size,sha256=hashlib.sha256(data).hexdigest(),archive_sha256=archive_digest,content_json=json.dumps(content,ensure_ascii=False,separators=(",",":"),allow_nan=False)))
            if status=="archive":_walk(data,fmt,[*chain,name],state)
            del data,content
            state.checkpoint()


def decode_archive(raw,kind,options,budget):
    """Return every validated member or fail atomically without a partial success."""
    if kind not in ("zip","rar") or type(raw) is not bytes:raise ValueError("invalid_archive")
    state=_State(options,budget)
    _walk(raw,kind,[],state)
    return state.out
