"""Validate the approved operation before encoding. A library parses each query language."""
import hashlib
import json
import re
import xmlrpc.client

from .read_codec import _require as check, safe_xml, strict_loads


def graphql(request, approval):
    from graphql import parse, get_operation_ast, OperationType
    check(request.keys() <= {"query","variables","operationName","extensions"})
    query=request.get("query",approval["document"])
    check(query==approval["document"] and isinstance(request.get("variables",{}),dict))
    ast=parse(query,max_tokens=8192)
    op=get_operation_ast(ast,request.get("operationName"))
    check(op is not None and op.operation==OperationType.QUERY)
    check(all(getattr(d,"operation",None) in (None,OperationType.QUERY) for d in ast.definitions))
    name=op.name.value if op.name else None
    check(name==approval["name"])
    ext=request.get("extensions",{})
    check(set(ext)<= {"persistedQuery"})
    if ext or "query" not in request:
        check(type(ext.get("persistedQuery",{}).get("version")) is int)
        check(ext=={"persistedQuery":{"version":1,"sha256Hash":hashlib.sha256(query.encode()).hexdigest()}})


def query(kind,text):
    if kind=="sql":
        import sqlglot
        from sqlglot import exp
        stmt,=sqlglot.parse(text)
        check(isinstance(stmt,exp.Select))
        # Deliberately small SELECT subset. No functions, INTO, locking, CTEs or external tables.
        check(all(isinstance(node,(exp.Select,exp.Column,exp.From,exp.Table,exp.Identifier,
                    exp.Star,exp.Literal,exp.Where,exp.EQ,exp.Limit,exp.And,exp.Order,exp.Ordered))
                  for node in stmt.walk()))
    elif kind=="sparql":
        from rdflib.plugins.sparql.parser import parseQuery
        from pyparsing import ParseResults
        def visit(obj):
            if isinstance(obj,dict):
                check(getattr(obj,"name",None) not in ("ServiceGraphPattern","DatasetClause"))
                for item in obj.values():
                    visit(item)
            elif isinstance(obj,(list,tuple,ParseResults)):
                for item in obj:
                    visit(item)
        tree=parseQuery(text)
        check(tree[1].name in ("SelectQuery","AskQuery","ConstructQuery","DescribeQuery"))
        visit(tree)


def validate_request(value, spec):
    kind=spec["kind"]
    if kind in ("sql","sparql"):
        check(value==spec["document"])
        query(kind,value)
        return
    if kind=="xmlrpc":
        safe_xml(value.encode())
        params,method=xmlrpc.client.loads(value)
        check(method in spec["methods"] and len(params)<=spec["max_items"])
        return
    if kind=="odata-query":
        from urllib.parse import parse_qsl
        check(value==spec["document"])
        params=parse_qsl(value,strict_parsing=True)
        check(params and all(k in ("$filter","$orderby","$select","$expand","$top","$skip") for k,v in params))
        return
    if kind=="odata-batch":
        check(set(value)=={"requests"})
        value=value["requests"]
    batch=isinstance(value,list)
    if kind=="msearch":
        check(batch and len(value)%2==0 and len(value)>0)
        for header in value[::2]:
            check(header.keys()=={"index"} and header["index"] in spec["indexes"])
        value=value[1::2]
    items=value if batch else [value]
    check(type(spec["max_items"]) is int and 0<len(items)<=spec["max_items"])
    seen=set()
    for item in items:
        if kind=="graphql":
            graphql({"query":item} if isinstance(item,str) else item,spec)
            continue
        if kind in ("search","msearch","solr"):
            allowed={"query","limit","offset","fields","sort","filter"} if kind=="solr" else {
                "query","from","size","sort","_source","search_after"}
            check(isinstance(item,dict) and item.keys()<=allowed and "query" in item)
            check(item["query"] in spec["queries"])
            continue
        if kind=="odata-batch":
            check(item.keys()=={"id","method","url"} and item["method"]=="GET" and item["url"] in spec["targets"])
        else:
            check(kind in ("rpc1","rpc2") and item["method"] in spec["methods"])
            check(isinstance(item.get("params",[]),(dict,list)))
            if kind=="rpc2":
                check(item.keys() <= {"id","method","params","jsonrpc"} and item["jsonrpc"]=="2.0")
            else:
                check(not batch and set(item)=={"id","method","params"} and isinstance(item["params"],list))
        key=item["id"]
        check(type(key) in (str,int) and key not in seen)
        seen.add(key)


def reply(kind,doc,request):
    if kind=="xmlrpc":
        safe_xml(doc.encode())
        args,method=xmlrpc.client.loads(doc)
        check(method is None and len(args)==1)
        return args[0],False
    if kind=="graphql":
        batch=isinstance(request,list)
        check(isinstance(doc,list)==batch)
        entries=doc if batch else [doc]
        check(len(entries)==(len(request) if batch else 1))
        check(all(isinstance(x,dict) and x.keys() <= {"data","errors","extensions"} and
                  ("data" in x or x.get("errors")) for x in entries))
        for entry in entries:
            if "errors" in entry:
                errors=entry["errors"]
                check(isinstance(errors,list) and errors and all(
                    isinstance(err,dict) and isinstance(err.get("message"),str) for err in errors))
            if "extensions" in entry:
                check(isinstance(entry["extensions"],dict))
            check(isinstance(entry.get("data"),dict) or
                  entry.get("data") is None and bool(entry.get("errors")))
        successes=[x["data"] for x in entries if isinstance(x.get("data"),dict)]
        check(successes)
        return (successes if batch else successes[0]),any("errors" in x for x in entries)
    if kind in ("rpc1","rpc2","odata-batch"):
        if kind=="odata-batch":
            request=request["requests"]
            doc=doc["responses"]
        batch=isinstance(request,list)
        check(isinstance(doc,list)==batch)
        values=doc if batch else [doc]
        order=[x["id"] for x in (request if batch else [request])]
        check(len(values)==len(order))
        found={}
        for obj in values:
            key=obj["id"]
            check(type(key) in (int,str) and key in order and key not in found)
            if kind=="odata-batch":
                found[key]=(obj["status"]==200,obj.get("body"))
            elif kind=="rpc2":
                check(obj["jsonrpc"]=="2.0" and ("result" in obj)!=("error" in obj))
                if "error" in obj:
                    check(type(obj["error"]["code"]) is int and isinstance(obj["error"]["message"],str))
                found[key]=("result" in obj,obj.get("result"))
            else:
                check(obj["error"] is None or obj["result"] is None)
                found[key]=(obj["error"] is None,obj["result"])
        out=[found[k][1] for k in order if found[k][0]]
        check(out)
        return (out if batch else out[0]),len(out)!=len(values)
    if kind=="msearch":
        entries=doc["responses"]
        check(len(entries)==len(request)//2)
        out=[x["hits"] for x in entries if "error" not in x and not x.get("timed_out")
             and x.get("_shards",{}).get("failed",0)==0]
        check(out)
        return out,len(out)!=len(entries)
    if kind=="search":
        check("hits" in doc and not doc.get("timed_out") and not doc.get("error")
              and doc.get("_shards",{}).get("failed",0)==0)
    elif kind=="solr":
        header=doc["responseHeader"]
        check(type(header["status"]) is int and header["status"]==0 and not header.get("partialResults")
              and "response" in doc and "error" not in doc)
    elif kind=="odata-query":
        check(isinstance(doc["value"],list))
    elif kind=="sparql":
        check("results" in doc or "boolean" in doc)
    else:
        check(kind=="sql")
    return doc,False
