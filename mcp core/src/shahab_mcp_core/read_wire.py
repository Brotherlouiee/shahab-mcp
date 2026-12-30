"""Optional, exact-version public HTTPS via libcurl under SourceClient's existing reservation."""
import gzip
import re
import socket
import zlib
from email.parser import BytesParser
import httpx
from .read_codec import _require as check
from .source import _PublicAddressBackend, SourceError

CODES={"gzip","deflate","raw-deflate","br","zstd"}


_HTTP_TOKEN = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", re.ASCII)
# Trailer fields must not change routing, authentication, framing, caching,
# payload interpretation, or connection state after the headers are processed.
_FORBIDDEN_TRAILERS = frozenset("""
    host connection keep-alive proxy-connection transfer-encoding te trailer upgrade
    authorization www-authenticate proxy-authenticate proxy-authorization
    authentication-info proxy-authentication-info cookie set-cookie set-cookie2
    location retry-after vary cache-control age date expires etag last-modified
    accept-ranges range if-match if-none-match if-modified-since if-unmodified-since
    if-range strict-transport-security alt-svc
""".split())


def trailer_fields(wire):
    """Legacy one-value name, or explicit field/cardinality mapping."""
    spec = wire.get("trailer")
    if spec is None:
        return {}
    if isinstance(spec, str):
        check(spec in ("X-Next-Page","X-Cursor","X-Request-Token"))
        return {spec: "single"}
    check(type(spec) is dict and bool(spec))
    seen = set()
    for name, cardinality in spec.items():
        check(isinstance(name, str) and _HTTP_TOKEN.fullmatch(name))
        key = name.lower()
        check(key not in seen and key not in _FORBIDDEN_TRAILERS
              and not key.startswith(("content-", "proxy-", "sec-", "x-forwarded-", "grpc-"))
              and cardinality in ("single", "multiple"))
        seen.add(key)
    return spec


def merge_approved_trailers(parsed, trailers, wire):
    """Expose only independently declared trailer fields; preserve value order."""
    fields = trailer_fields(wire)
    if not fields:
        return
    check(not trailers.defects)
    connection_fields = {value.strip().lower()
                         for line in parsed.get_all("Connection", [])
                         for value in line.split(",")}
    for name, cardinality in fields.items():
        values = trailers.get_all(name, [])
        check(name.lower() not in connection_fields and not parsed.get_all(name)
              and bool(values) and (cardinality == "multiple" or len(values) == 1))
        for value in values:
            check(isinstance(value, str) and all(ch == "\t" or "\x20" <= ch <= "\x7e" for ch in value))
            parsed[name] = value


def validate(wire,r2_capacity=None):
    check(set(wire)-{"chunked","continue","trailer","network","reuse"}=={"version","request","response","ratio","raw_limit"})
    check(wire["version"] in ("1.0","1.1","2","3"))
    if "reuse" in wire:
        check(type(wire["reuse"]) is bool)
    if "network" in wire:
        profile=wire["network"]
        check(set(profile)=={"reference","proxy","mtls"} and
              re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",profile["reference"])
              and profile["proxy"] in (None,"http","socks5") and type(profile["mtls"]) is bool
              and (profile["mtls"] or profile["proxy"]) and wire["version"]=="1.1")
    for flag in ("chunked","continue"):
        if flag in wire:
            check(wire[flag] is True and wire["version"]=="1.1")
    if "trailer" in wire:
        check(wire["version"]!="1.0" and bool(trailer_fields(wire)))
    layers_max=4 if r2_capacity is None else r2_capacity["layers"]
    ratio_max=1000 if r2_capacity is None else r2_capacity["ratio_max"]
    for k in ("request","response"):
        check(isinstance(wire[k],list) and len(wire[k])<=layers_max and set(wire[k])<=CODES)
    for k,n in (("ratio",ratio_max),("raw_limit",20_000_000)):
        check(type(wire[k]) is int and 0<wire[k]<=n)


def coding(codes):
    return ", ".join("deflate" if c=="raw-deflate" else c for c in codes) or "identity"


def _encode_bounded(raw,code,limit,checkpoint=None,stage_budget=None):
    """Apply the approved final wire-size limit while collecting output.

    Native compressor scratch allocations are separate from the byte sink;
    no claim is made that the logical output bound equals a process RSS limit.
    """
    from .read_resources import BoundedBytes
    out=BoundedBytes(limit)
    if code in ("gzip","deflate","raw-deflate"):
        wbits={"gzip":31,"deflate":15,"raw-deflate":-15}[code]
        compressor=zlib.compressobj(9 if code=="gzip" else -1,wbits=wbits)
        process,finish=compressor.compress,compressor.flush
    elif code=="br":
        import brotli
        compressor=brotli.Compressor()
        process,finish=compressor.process,compressor.finish
    else:
        # Preserve native zstd one-shot framing until a bounded writer has
        # been verified against the existing independent wire contract.
        check(code=="zstd")
        import zstandard
        raw=zstandard.ZstdCompressor().compress(raw)
        if stage_budget is not None:stage_budget.stage_output(len(raw))
        check(len(raw)<=limit)
        if stage_budget is not None:stage_budget.observe_returned(raw,"zstd encoder")
        return raw
    first=True
    def append(chunk):
        nonlocal first
        if not chunk:
            return
        if stage_budget is not None:
            stage_budget.stage_output(len(chunk))
            stage_budget.observe_returned(chunk,"native encoder "+code)
        if first and code=="gzip":
            # gzip.compress(mtime=0) has platform/Python-version-specific
            # header bytes. Preserve those exact bytes without recompressing
            # the entire input.
            check(len(chunk)>=10)
            out.extend(gzip.compress(b"",mtime=0)[:10])
            out.extend(memoryview(chunk)[10:])
        else:
            out.extend(chunk)
        first=False
    for start in range(0,len(raw),16384):
        if checkpoint is not None:
            checkpoint()
        append(process(memoryview(raw)[start:start+16384] if stage_budget is not None else raw[start:start+16384]))
    if checkpoint is not None:
        checkpoint()
    append(finish())
    return out.finish()


def encode(raw,codes,*,limit=None,checkpoint=None,stage_limits=None,stage_budget=None):
    if stage_limits is not None:
        check(limit is not None and len(stage_limits)==max(len(codes)-1,0) and stage_budget is not None)
    for i,code in enumerate(codes):
        if checkpoint is not None:
            checkpoint()
        # The final wire bound is not automatically an intermediate bound:
        # a valid multi-layer result can be smaller than an earlier stage.
        if stage_limits is not None:
            stage_budget.start_stage("encode",i,code,len(raw))
            success=False
            try:
                bound=limit if i==len(codes)-1 else stage_limits[i]
                raw=_encode_bounded(raw,code,stage_budget.stage_remaining(bound),checkpoint,stage_budget)
                success=True
            finally:stage_budget.end_stage(success)
        elif limit is not None and i==len(codes)-1:
            raw=_encode_bounded(raw,code,limit,checkpoint)
        elif code=="gzip":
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
    if limit is not None:
        check(len(raw)<=limit)
    return raw


def _record_decoded_output(budget,n,admitted):
    if budget is not None:
        if hasattr(budget,"stage_output"):
            budget.stage_output(n)
        else:
            budget.charge("decoded_stage_bytes",admitted)
            if n>admitted:
                budget.charge("decode_overflow_probe_bytes",n-admitted)


def _inflate(raw, ceiling, wbits, members=False, checkpoint=None, budget=None):
    """Bound each zlib output call; a one-byte sentinel detects overflow.

    The sentinel is never retained. Input slices and output chunks are bounded
    implementation buffers, not limits on the accepted entity length.
    """
    from .read_resources import BoundedBytes
    out=BoundedBytes(ceiling)
    offset=0
    while True:
        decoder=zlib.decompressobj(wbits)
        while not decoder.eof:
            if checkpoint is not None:
                checkpoint()
            piece=memoryview(raw)[offset:offset+16384] if hasattr(budget,"observe_returned") else raw[offset:offset+16384]
            decoded=decoder.decompress(piece,min(16384,out.remaining+1))
            _record_decoded_output(budget,len(decoded),min(len(decoded),out.remaining))
            if hasattr(budget,"observe_returned"):budget.observe_returned(decoded,"zlib decoder")
            out.extend(decoded)
            consumed=len(piece)-max(len(decoder.unconsumed_tail),len(decoder.unused_data))
            check(consumed>=0 and (consumed or decoded or decoder.eof))
            offset+=consumed
        if offset==len(raw):
            return out.finish()
        check(members)


def _gzip_members(raw, ceiling, checkpoint=None, budget=None):
    return _inflate(raw,ceiling,31,True,checkpoint,budget)


# RFC 9659 section 3: zstd HTTP content coding uses windows up to 8 MiB.
# python-zstandard 0.26.0 passes max_window_size directly to libzstd's
# ZSTD_DCtx_setMaxWindowSize (bytes), despite documentation saying KiB.
# Keep the independent decoded byte budget and expansion ratio as well.
_ZSTD_WINDOW_BYTES = 8 * 1024 * 1024


def _zstd_frames(raw, ceiling, checkpoint=None, budget=None):
    """RFC 8878 frame sequences; feed whole bounded blocks to native zstd.

    The framing walk only determines byte boundaries. Native libzstd still
    validates and decodes each block, dictionary requirement, and checksum.
    No allocation based on unknown content size and no silent truncated EOF.
    """
    import zstandard as zstd

    from .read_resources import BoundedBytes
    out = BoundedBytes(ceiling) if hasattr(budget,"observe_returned") else bytearray()
    offset = 0

    def append(decoded):
        _record_decoded_output(budget,len(decoded),min(len(decoded),ceiling-len(out)))
        check(len(decoded) <= ceiling - len(out))
        if hasattr(budget,"observe_returned"):budget.observe_returned(decoded,"zstd decoder")
        out.extend(decoded)

    check(bool(raw))
    try:
        while offset < len(raw):
            if checkpoint is not None:
                checkpoint()
            check(len(raw) - offset >= 4)
            magic = int.from_bytes(raw[offset:offset + 4], "little")
            if 0x184D2A50 <= magic <= 0x184D2A5F:
                # The bytes in a skippable frame are not decoded content.
                check(len(raw) - offset >= 8)
                size = int.from_bytes(raw[offset + 4:offset + 8], "little")
                check(size <= len(raw) - offset - 8)
                offset += 8 + size
                continue
            check(magic == 0xFD2FB528)
            head = raw[offset:offset + 18]  # maximum complete frame header, including magic
            header_size = zstd.frame_header_size(head)
            check(header_size <= len(raw) - offset)
            params = zstd.get_frame_parameters(head)
            check(params.window_size <= _ZSTD_WINDOW_BYTES)
            # Dictionary bytes are not supplied by this wire policy.
            check(params.dict_id == 0)
            if params.content_size != zstd.CONTENTSIZE_UNKNOWN:
                check(0 <= params.content_size <= ceiling - len(out))
            decoder = zstd.ZstdDecompressor(max_window_size=_ZSTD_WINDOW_BYTES).decompressobj()
            before = len(out)
            append(decoder.decompress(raw[offset:offset + header_size]))
            offset += header_size
            while True:
                if checkpoint is not None:
                    checkpoint()
                check(len(raw) - offset >= 3 and not decoder.eof)
                block = int.from_bytes(raw[offset:offset + 3], "little")
                last, kind, size = bool(block & 1), (block >> 1) & 3, block >> 3
                # RFC block maximum is 128 KiB, not a product-specific cap.
                check(kind != 3 and size <= 128 * 1024)
                if kind in (0,1):
                    check(size <= ceiling - len(out))
                end = offset + 3 + (1 if kind == 1 else size)
                check(end <= len(raw))
                append(decoder.decompress(raw[offset:end]))
                offset = end
                check(not decoder.unused_data)
                if last:
                    break
            if params.has_checksum:
                check(not decoder.eof and len(raw) - offset >= 4)
                append(decoder.decompress(raw[offset:offset + 4]))
                offset += 4
            check(decoder.eof and not decoder.unused_data)
            if params.content_size != zstd.CONTENTSIZE_UNKNOWN:
                check(len(out) - before == params.content_size)
    except zstd.ZstdError:
        raise ValueError("invalid_read_contract") from None
    return out.finish() if hasattr(budget,"observe_returned") else bytes(out)


def decode(raw,codes,limit,ratio,*,budget=None,checkpoint=None,stage_limits=None):
    """Keep existing per-stage/ratio policy; optionally account shared work.

    decoded_stage_bytes counts every stage output, not just the final entity.
    decode_input_bytes counts each stage input. Limits for these dimensions
    are optional, explicitly supplied by the caller, never invented here.
    """
    from .read_resources import ResourceBudget
    if budget is None:
        budget=ResourceBudget()
    if stage_limits is not None:
        check(len(stage_limits)==max(len(codes)-1,0) and hasattr(budget,"stage_input"))
    if not codes:
        check(len(raw)<=limit)
        return raw
    ratio_ceiling=ratio*len(raw)
    ceiling=min(limit,ratio_ceiling)
    for i,code in enumerate(reversed(codes)):
        if checkpoint is not None:
            checkpoint()
        if stage_limits is not None:
            budget.start_stage("decode",i,code,len(raw))
            stage_ceiling=limit if i==len(codes)-1 else stage_limits[i]
            available=budget.stage_remaining(min(stage_ceiling,ratio_ceiling))
        else:
            budget.charge("decode_input_bytes",len(raw))
            available=budget.remaining("decoded_stage_bytes",ceiling)
        success=False
        try:
            if code=="gzip":
                raw=_gzip_members(raw,available,checkpoint,budget)
            elif code in ("deflate","raw-deflate"):
                raw=_inflate(raw,available,15 if code=="deflate" else -15,checkpoint=checkpoint,budget=budget)
            elif code=="br":
                import brotli
                decoder=brotli.Decompressor()
                raw=decoder.process(raw,output_buffer_limit=available+1)
                _record_decoded_output(budget,len(raw),min(len(raw),available))
                if stage_limits is not None:budget.observe_returned(raw,"Brotli decoder")
                check(decoder.is_finished())
            elif code=="zstd":
                raw=_zstd_frames(raw,available,checkpoint,budget)
            else:
                raise ValueError("invalid_encoding")
            check(len(raw)<=available)
            if checkpoint is not None:
                checkpoint()
            success=True
        finally:
            if stage_limits is not None:budget.end_stage(success)
    return raw


def provider_options(authority,profile,host):
    """Only trusted host code sees local TLS paths or chooses the proxy peer."""
    import ipaddress
    from pathlib import Path
    from curl_cffi import CurlOpt as O
    callback=getattr(authority,"local_transport_settings",None)
    if not callable(callback):
        raise SourceError("transport_profile_unavailable")
    supplied=callback(reference=profile["reference"],host=host)
    opts={}
    if profile["mtls"]:
        for name,option in (("certificate",O.SSLCERT),("private_key",O.SSLKEY)):
            file=Path(supplied[name])
            check(file.is_absolute() and file.is_file())
            opts[option]=str(file).encode()
    if profile["proxy"]:
        addr=ipaddress.ip_address(supplied["address"])
        port=supplied["port"]
        check(type(port) is int and 0<port<=65535)
        literal="["+str(addr)+"]" if addr.version==6 else str(addr)
        opts[O.PROXY]=f'{profile["proxy"]}://{literal}:{port}'.encode()
        opts[O.NOPROXY]=b""
        if profile["proxy"]=="http":
            opts[O.HTTPPROXYTUNNEL]=1
            opts[O.SUPPRESS_CONNECT_HEADERS]=1
    return opts


def resolve(host):
    literal = _PublicAddressBackend._select_public(socket.getaddrinfo(host,443,type=socket.SOCK_STREAM))
    if literal is None:
        raise SourceError("blocked_destination")
    return literal


def _verify_direct_peer(address, peer):
    """The direct libcurl transport must report the pinned literal."""
    if isinstance(peer, bytes):
        try:
            peer = peer.decode("ascii")
        except UnicodeDecodeError:
            raise SourceError("blocked_destination") from None
    if not _PublicAddressBackend._same_literal(address, peer):
        raise SourceError("blocked_destination")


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
    cancel=request.extensions.get("read_cancel_event")
    def writer(buf,size):
        def append(chunk):
            if cancel is not None and cancel.is_set():
                return 0xFFFFFFFF
            if buf is raw:
                request.extensions["encoded_count"]=min(len(buf)+len(chunk),size)
            if len(buf)+len(chunk)>size:
                return 0xFFFFFFFF
            buf.extend(chunk)
            return len(chunk)
        return append
    profile=wire.get("network")
    local=request.extensions.get("local_transport_settings")
    check(bool(profile)==bool(local))
    proxy=bool(profile and profile["proxy"])
    # Keep TLS and PEM handling identical for direct and tunneled mTLS.
    # curl_cffi 0.17.1 does not wrap the CONNECT_TO slist in Curl.setopt.
    from curl_cffi import ffi, lib
    tunnel = ffi.NULL
    # Handles live only inside the authorized flow. Never cache credentials.
    pool = request.extensions.get("read_handles") if not profile and wire.get("reuse") else None
    pool_key = (host, address, port, version, ca)
    curl = pool.pop(pool_key, None) if pool is not None else None
    if curl is None:
        curl = Curl()
    reusable = False
    try:
        # The non-default port and CA are only supplied by the loopback test transport.
        url=str(request.url.copy_with(port=port))
        literal=f"[{address}]" if ":" in address else address
        opts={O.URL:url.encode(),O.RESOLVE:[f"{host}:{port}:{literal}".encode()],
              O.PROXY:b"",O.FOLLOWLOCATION:0,O.MAXREDIRS:0,O.SSL_VERIFYPEER:1,O.SSL_VERIFYHOST:2,
              O.HTTP_CONTENT_DECODING:0,O.HTTP_VERSION:{"2":V.V2_PRIOR_KNOWLEDGE,"3":V.V3ONLY}.get(version,expected),
              O.TIMEOUT_MS:max(1,int(1000*request.extensions["timeout"]["read"])),
              O.HEADERFUNCTION:writer(headers,65536),O.WRITEFUNCTION:writer(raw,wire["raw_limit"])}
        if local:
            opts.update(local)
        if proxy:
            target = f"{host}:{port}:{literal}:{port}".encode()
            tunnel = lib.curl_slist_append(ffi.NULL, target)
            if tunnel == ffi.NULL or lib._curl_easy_setopt(curl._curl, O.CONNECT_TO, tunnel):
                raise SourceError("transport_error")
        if ca:
            opts[O.CAINFO]=str(ca).encode()
        if request.method=="POST":
            opts.update({O.POST:1,O.POSTFIELDSIZE:len(request.content),O.POSTFIELDS:request.content})
        else:
            check(request.method=="GET")
        # libcurl treats "Name:" as header suppression; its documented
        # "Name;" spelling sends a physical empty field line instead.
        lines=[k+b": "+v if v else k+b";" for k,v in request.headers.raw if k.lower() not in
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
        if cancel is not None:
            # libcurl calls the progress hook even while no data is arriving.
            @ffi.callback("int(void *, long long, long long, long long, long long)", error=1)
            def progress(*_):
                return int(cancel.is_set())
            if lib._curl_easy_setopt(curl._curl, O.XFERINFOFUNCTION, progress):
                raise SourceError("transport_error")
            curl.setopt(O.NOPROGRESS, 0)
        curl.perform()
        if not proxy:
            _verify_direct_peer(address, curl.getinfo(I.PRIMARY_IP))
        # A reviewed proxy intentionally has a different socket peer; the
        # destination remains the selected literal in CONNECT_TO above.
        if curl.getinfo(I.HTTP_VERSION)!=expected:
            raise SourceError("protocol_version_mismatch")
        status=curl.getinfo(I.RESPONSE_CODE)
        sections=[s for s in bytes(headers).split(b"\r\n\r\n") if s.startswith(b"HTTP/")]
        parsed=BytesParser().parsebytes(sections[-1].split(b"\r\n",1)[1])
        check(not parsed.defects)
        end=bytes(headers).split(b"\r\n\r\n")[-1]
        trailers=BytesParser().parsebytes(end)
        merge_approved_trailers(parsed, trailers, wire)
        if request.headers.get("content-type")=="application/grpc":
            if (parsed.get_all("grpc-status",[])+trailers.get_all("grpc-status",[]))!=["0"]:
                raise SourceError("grpc_status_error")
        response = httpx.Response(status,headers=list(parsed.raw_items()),stream=httpx.ByteStream(bytes(raw)),
                              extensions={"http_version":("HTTP/"+version).encode()})
        reusable = pool is not None and not (cancel and cancel.is_set())
        return response
    except CurlError as error:
        if cancel is not None and cancel.is_set():
            raise SourceError("cancelled") from None
        raise SourceError({6:"dns_error",28:"timeout",35:"tls_error",60:"tls_error",
                           23:"response_too_large"}.get(error.code,"transport_error")) from None
    finally:
        if reusable:
            curl.reset()
            pool[pool_key] = curl
        else:
            curl.close()
        if tunnel != ffi.NULL:
            lib.curl_slist_free_all(tunnel)
