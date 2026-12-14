"""Known synthetic scenarios only. The worker installs a network deny hook before import."""
import httpx
from test_protocol import cases
from test_unified import respond
from test_payload import ROW
from shahab_mcp_core.read_payload import pack


def observe_case(scenario,req):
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
