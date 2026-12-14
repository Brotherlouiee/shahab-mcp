"""Known synthetic scenarios only. The worker installs a network deny hook before import."""
import httpx
from test_protocol import cases
from test_unified import respond
from test_payload import ROW
from shahab_mcp_core.read_payload import pack


def stream_profile(kind):
    from test_rpc_stream import settings
    opts=settings()
    if kind=="connect":
        opts.update(message="json",schema={})
    return {"grpc":"application/grpc","grpc-web":"application/grpc-web+proto",
            "grpc-web-text":"application/grpc-web-text+proto","connect":"application/connect+json"}[kind],opts


def observe_case(scenario,req):
    if scenario.startswith("tool-"):
        import json
        if json.loads(req.content)["operation"]!=scenario[5:]:
            raise ValueError("tool mismatch")
        return httpx.Response(200,json={"items":[ROW]})
    if scenario.startswith("stream-"):
        import base64
        from shahab_mcp_core.read_frames import PREFIX
        kind=scenario[7:]
        mime,opts=stream_profile(kind)
        if req.content!=pack(kind,[{"name":"سلام"}],opts):
            raise ValueError("stream request mismatch")
        body=pack(kind,[ROW,ROW],opts)
        if kind=="grpc":
            return httpx.Response(200,headers={"content-type":mime},stream=httpx.ByteStream(body),
                                  extensions={"http_version":b"HTTP/2"})
        if kind=="grpc-web-text":
            body=base64.b64decode(body)
        status=b'{}' if kind=="connect" else b"grpc-status: 0\r\n"
        body+=PREFIX.pack(2 if kind=="connect" else 128,len(status))+status
        if kind=="grpc-web-text":
            body=base64.b64encode(body)
        return httpx.Response(200,headers={"content-type":mime},content=body)
    if scenario in ("observed","large"):
        return respond(req)
    if scenario.startswith("wire-"):
        from test_composition import all_vectors,project_response
        kind,value,opts=next(x for x in all_vectors() if x[0]==scenario[5:])
        if req.content!=pack(kind,value,opts):
            raise ValueError("fixture wire mismatch")
        return project_response(req)
    if scenario=="service":
        return httpx.Response(200,json={"items":[{"name":"نمونه"}]})
    kind,opts,query,answer,path=next(x for x in cases() if x[0]==scenario)
    if scenario=="xmlrpc":
        return httpx.Response(200,headers={"Content-Type":"text/xml"},content=answer.encode())
    return httpx.Response(200,json=answer)
