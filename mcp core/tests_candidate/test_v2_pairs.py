"""Finite six-axis pair oracle. Mock wire versions here, actual negotiations in test_wire."""
from itertools import combinations, product
import unittest
import httpx
from test_composition import all_vectors, case, project_response, reply, pack, exercise, search
from shahab_mcp_core.read_wire import decode, encode, coding

CODES=((),("gzip",),("deflate",),("raw-deflate",),("br",),("zstd",),("deflate","gzip"))
OUTPUT=("form","json","multipart","xml")
FLOW=("single","session","header")
VERSION=("1.0","1.1","2","3")
NAMES=("body","result","state","wire","request_encoding","response_encoding")


def cover():
    for i,vector in enumerate(all_vectors()):
        for j,request in enumerate(CODES):
            yield (vector,OUTPUT[(i+j)%4],FLOW[(i+j)%3],VERSION[(i+j+i//4)%4],
                   () if vector[0] in ("empty","absent") else request,CODES[(i+2*j)%7])


def excluded(kind,codes):
    # No bytes can be added to the exact absent or zero-length cases.
    return kind in ("empty","absent") and bool(codes)


class Coverage(unittest.TestCase):
    def test_combinations(self):
        completed=[]
        for vector,fmt,mode,version,outbound,inbound in cover():
            kind,value,opts=vector
            def setup(p):
                rule=case(p,vector,fmt,mode)
                rule["steps"][-1]["wire"]=dict(version=version,request=list(outbound),response=list(inbound),
                                                raw_limit=4096,ratio=100)
            def respond(req):
                if req.method=="GET":
                    if mode=="header":
                        return httpx.Response(200,headers={"content-type":"text/html","X-CSRF-Token":"header_nonce"},
                                              content=b"<form></form>")
                    return reply(req)
                self.assertEqual(req.headers.get("content-encoding","identity"),coding(outbound))
                self.assertEqual(req.headers["accept-encoding"],coding(inbound))
                self.assertEqual(decode(req.content,outbound,65536,100),pack(kind,value,opts))
                self.assertEqual("cookie" in req.headers,mode=="session")
                self.assertEqual("X-CSRF-Token" in req.headers,mode=="header")
                result=project_response(req)
                return httpx.Response(200,headers={"content-type":result.headers["content-type"],
                        "content-encoding":coding(inbound)},stream=httpx.ByteStream(encode(result.content,inbound)),
                        extensions={"http_version":("HTTP/"+version).encode()})
            point=(kind,fmt,mode,version,outbound,inbound)
            with self.subTest(point=point),exercise(respond,change=setup) as (adapter,host,sent):
                result=search(adapter)
                self.assertEqual(result.status,"ok")
                self.assertEqual(len(result.data["items"]),1)
                self.assertEqual(host.requests,1+(mode!="single"))
                completed.append(point)
        axes=([v[0] for v in all_vectors()],OUTPUT,FLOW,VERSION,CODES,CODES)
        total=0
        for i,j in combinations(range(len(axes)),2):
            expected=set(product(axes[i],axes[j]))
            if (i,j)==(0,4):
                expected={pair for pair in expected if not excluded(*pair)}
            actual={(row[i],row[j]) for row in completed}
            self.assertEqual(actual,expected,(NAMES[i],NAMES[j],expected-actual,actual-expected))
            total+=len(actual)
        print("V2 PAIRS",total,"CASES",len(completed))
