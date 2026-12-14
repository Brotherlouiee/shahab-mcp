"""Optional, exact-version public HTTPS via libcurl under SourceClient's existing reservation."""
import gzip
import socket
import zlib
from email.parser import BytesParser
import httpx
from .read_codec import _require as check
from .source import _PublicAddressBackend, SourceError

CODES={"gzip","deflate","raw-deflate","br","zstd"}


def validate(wire):
    check(set(wire)-{"chunked","continue","trailer"}=={"version","request","response","ratio","raw_limit"})
    check(wire["version"] in ("1.0","1.1","2","3"))
    for flag in ("chunked","continue"):
        if flag in wire:
            check(wire[flag] is True and wire["version"]=="1.1")
    if "trailer" in wire:
        check(wire["version"]!="1.0" and wire["trailer"] in ("X-Next-Page","X-Cursor","X-Request-Token"))
    for k in ("request","response"):
        check(isinstance(wire[k],list) and len(wire[k])<=4 and set(wire[k])<=CODES)
    for k,n in (("ratio",1000),("raw_limit",20_000_000)):
        check(type(wire[k]) is int and 0<wire[k]<=n)


def coding(codes):
    return ", ".join("deflate" if c=="raw-deflate" else c for c in codes) or "identity"


def encode(raw,codes):
    for code in codes:
        if code=="gzip":
            raw=gzip.compress(raw,mtime=0)
        elif code in ("deflate","raw-deflate"):
            raw=zlib.compress(raw,wbits=-15 if code=="raw-deflate" else 15)
        elif code=="br":
            import brotli
            raw=brotli.compress(raw)
        elif code=="zstd":
            import zstandard
            raw=zstandard.ZstdCompressor().compress(raw)
        else:
            raise ValueError("invalid_encoding")
    return raw


def decode(raw,codes,limit,ratio):
    ceiling=min(limit,ratio*len(raw))
    for code in reversed(codes):
        if code in ("gzip","deflate","raw-deflate"):
            decoder=zlib.decompressobj({"gzip":31,"deflate":15,"raw-deflate":-15}[code])
            raw=decoder.decompress(raw,ceiling+1)
            check(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail)
        elif code=="br":
            import brotli
            decoder=brotli.Decompressor()
            raw=decoder.process(raw,output_buffer_limit=ceiling+1)
            check(decoder.is_finished())
        elif code=="zstd":
            import zstandard as zstd
            check(zstd.frame_content_size(raw)<=ceiling)
            raw=zstd.ZstdDecompressor(max_window_size=32768).decompress(
                raw,max_output_size=ceiling+1,allow_extra_data=False)
        else:
            raise ValueError("invalid_encoding")
        check(len(raw)<=ceiling)
    return raw


def resolve(host):
    addresses=[row[4][0] for row in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)]
    if not addresses or not all(_PublicAddressBackend._is_public(a) for a in addresses):
        raise SourceError("blocked_destination")
    return addresses[0]


def send(request):
    host=request.url.host
    return perform(request,resolve(host),443,None)


def perform(request,address,port,ca):
    from curl_cffi import Curl,CurlOpt as O,CurlInfo as I,CurlHttpVersion as V
    from curl_cffi.curl import CurlError
    wire=request.extensions["approved_wire"]
    version=wire["version"]
    expected={"1.0":V.V1_0,"1.1":V.V1_1,"2":V.V2_0,"3":V.V3}[version]
    host=request.url.host
    raw=bytearray()
    headers=bytearray()
    def writer(buf,size):
        def append(chunk):
            if buf is raw:
                request.extensions["encoded_count"]=min(len(buf)+len(chunk),size)
            if len(buf)+len(chunk)>size:
                return 0xFFFFFFFF
            buf.extend(chunk)
            return len(chunk)
        return append
    curl=Curl()
    try:
        # The non-default port and CA are only supplied by the loopback test transport.
        url=str(request.url.copy_with(port=port))
        literal=f"[{address}]" if ":" in address else address
        opts={O.URL:url.encode(),O.RESOLVE:[f"{host}:{port}:{literal}".encode()],
              O.PROXY:b"",O.FOLLOWLOCATION:0,O.MAXREDIRS:0,O.SSL_VERIFYPEER:1,O.SSL_VERIFYHOST:2,
              O.HTTP_CONTENT_DECODING:0,O.HTTP_VERSION:{"2":V.V2_PRIOR_KNOWLEDGE,"3":V.V3ONLY}.get(version,expected),
              O.TIMEOUT_MS:max(1,int(1000*request.extensions["timeout"]["read"])),
              O.HEADERFUNCTION:writer(headers,65536),O.WRITEFUNCTION:writer(raw,wire["raw_limit"])}
        if ca:
            opts[O.CAINFO]=str(ca).encode()
        if request.method=="POST":
            opts.update({O.POST:1,O.POSTFIELDSIZE:len(request.content),O.POSTFIELDS:request.content})
        else:
            check(request.method=="GET")
        lines=[k+b": "+v for k,v in request.headers.raw if k.lower() not in
               (b"host",b"connection",b"content-length",b"transfer-encoding")]
        lines.append(b"Expect: 100-continue" if wire.get("continue") else b"Expect:")
        if wire.get("chunked"):
            lines.append(b"Transfer-Encoding: chunked")
        if "trailer" in wire and "te" not in request.headers:
            lines.append(b"TE: trailers")
        if "content-type" not in request.headers:
            lines.append(b"Content-Type:")
        opts[O.HTTPHEADER]=lines
        for key,value in opts.items():
            curl.setopt(key,value)
        curl.perform()
        if curl.getinfo(I.HTTP_VERSION)!=expected:
            raise SourceError("protocol_version_mismatch")
        status=curl.getinfo(I.RESPONSE_CODE)
        sections=[s for s in bytes(headers).split(b"\r\n\r\n") if s.startswith(b"HTTP/")]
        parsed=BytesParser().parsebytes(sections[-1].split(b"\r\n",1)[1])
        check(not parsed.defects)
        end=bytes(headers).split(b"\r\n\r\n")[-1]
        trailers=BytesParser().parsebytes(end)
        if "trailer" in wire:
            key=wire["trailer"]
            check(not trailers.defects and not parsed.get_all(key) and len(trailers.get_all(key,[]))==1)
            parsed[key]=trailers[key]
        if request.headers.get("content-type")=="application/grpc":
            if (parsed.get_all("grpc-status",[])+trailers.get_all("grpc-status",[]))!=["0"]:
                raise SourceError("grpc_status_error")
        return httpx.Response(status,headers=list(parsed.raw_items()),stream=httpx.ByteStream(bytes(raw)),
                              extensions={"http_version":("HTTP/"+version).encode()})
    except CurlError as error:
        raise SourceError({6:"dns_error",28:"timeout",35:"tls_error",60:"tls_error",
                           23:"response_too_large"}.get(error.code,"transport_error")) from None
    finally:
        curl.close()
