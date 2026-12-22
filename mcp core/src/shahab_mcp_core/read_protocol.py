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
    variables=request.get("variables",{})
    check(query==approval["document"] and isinstance(variables,dict))
    ast=parse(query,max_tokens=8192)
    op=get_operation_ast(ast,request.get("operationName"))
    expected=OperationType.SUBSCRIPTION if approval.get("subscription") is True else OperationType.QUERY
    check(op is not None and op.operation==expected)
    check(all(getattr(d,"operation",None) in (None,expected) for d in ast.definitions))
    name=op.name.value if op.name else None
    check(name==approval["name"])
    if "schema" in approval:
        from graphql import build_schema, validate, get_variable_values, GraphQLError
        schema_source=approval["schema"]
        check(isinstance(schema_source,str) and 0<len(schema_source)<=65536)
        schema=build_schema(schema_source)
        check(not validate(schema,ast))
        try:
            coerced=get_variable_values(schema,op.variable_definitions,variables)
        except GraphQLError:
            check(False)
        check(not isinstance(coerced,list))
    ext=request.get("extensions",{})
    check(set(ext)<= {"persistedQuery"})
    if ext or "query" not in request:
        check(type(ext.get("persistedQuery",{}).get("version")) is int)
        check(ext=={"persistedQuery":{"version":1,"sha256Hash":hashlib.sha256(query.encode()).hexdigest()}})


def query(kind,text,profile=None):
    if profile is not None:
        return _read_query_profile(kind,text,profile)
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


def _read_query_profile(kind,text,profile):
    """Pinned read-only expression profile, not a database execution sandbox."""
    if kind=="sql":
        import sqlglot
        from sqlglot import exp
        check(set(profile)=={"dialect","tables","evidence"} and profile["dialect"] in ("postgres","sqlite")
              and type(profile["tables"]) is list and all(type(t) is str and t for t in profile["tables"])
              and type(profile["evidence"]) is str and bool(profile["evidence"].strip()))
        parsed=sqlglot.parse(text,read=profile["dialect"])
        check(len(parsed)==1 and isinstance(parsed[0],(exp.Select,exp.Union,exp.Intersect,exp.Except)))
        allowed=set("""Select Union Intersect Except Column From Table Identifier Star Literal Null Boolean
            Where EQ NEQ GT GTE LT LTE And Or Not Is In Between Like ILike Limit Offset Order Ordered
            Alias TableAlias Join Group Having Distinct Paren Subquery With CTE
            Add Sub Mul Div Mod Neg Case If Count Sum Avg Min Max Coalesce Lower Upper Length""".split())
        for node in parsed[0].walk():
            check(type(node).__name__ in allowed)
            if isinstance(node,exp.Table):
                check(isinstance(node.this,exp.Identifier) and not node.db and not node.catalog
                      and node.name in profile["tables"])
            # No SELECT INTO, locks, hints, external functions, DML CTEs,
            # or unsupported dialect options can hide in node arguments.
            if isinstance(node,exp.Select):
                check(not any(node.args.get(key) for key in ("into","locks","hint","operation_modifiers")))
        return
    check(kind=="sparql" and set(profile)=={"evidence"}
          and type(profile["evidence"]) is str and bool(profile["evidence"].strip()))
    from rdflib.plugins.sparql.parser import parseQuery
    from pyparsing import ParseResults
    tree=parseQuery(text)
    check(tree[1].name in ("SelectQuery","AskQuery","ConstructQuery","DescribeQuery"))
    def visit(obj):
        if isinstance(obj,dict):
            check(getattr(obj,"name",None) not in ("ServiceGraphPattern","DatasetClause","Function"))
            for val in obj.values(): visit(val)
        elif isinstance(obj,(list,tuple,ParseResults)):
            for val in obj: visit(val)
    visit(tree)


def validate_request(value, spec):
    kind=spec["kind"]
    if kind=="flight-get":
        import base64
        check(type(value) is list and len(value)==1 and set(value[0])=={"ticket"})
        ticket=base64.b64decode(value[0]["ticket"],validate=True)
        check(ticket and hashlib.sha256(ticket).hexdigest()==spec["ticket_sha256"])
        return
    if kind in ("sql","sparql"):
        check(value==spec["document"])
        query(kind,value,spec.get("query_profile"))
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
        check(len({k for k,_ in params})==len(params))
        for key,val in params:
            check(val and val.isprintable())
            if key in ("$top","$skip"):
                check(re.fullmatch(r"[0-9]{1,9}",val))
        check(params and all(k in ("$filter","$orderby","$select","$expand","$top","$skip") for k,v in params))
        return
    if kind=="odata-batch":
        check(spec.get("version")=="4.01")
        if isinstance(value,dict):
            check(set(value)=={"requests"})
            value=value["requests"]
        else:
            # OData multipart subset: independent GET members only, each with
            # one unique Content-ID and an exact origin-form request line.
            check(type(value) is list)
            converted=[]
            for part in value:
                check(isinstance(part,dict) and set(part)=={"media","format","headers","value"}
                      and part["media"]=="application/http" and part["format"]=="text"
                      and set(part["headers"])=={"Content-ID"})
                match=re.fullmatch(r"GET ([^\s]+) HTTP/1\.1\r\nHost: ([^\r\n]+)\r\n\r\n",part["value"])
                check(match is not None)
                converted.append({"id":part["headers"]["Content-ID"],"method":"GET","url":match.group(1)})
            value=converted
    batch=isinstance(value,list)
    if kind=="msearch":
        check(batch and len(value)%2==0 and len(value)>0)
        for header in value[::2]:
            check(header.keys()=={"index"} and header["index"] in spec["indexes"])
        value=value[1::2]
    items=value if batch else [value]
    check(type(spec["max_items"]) is int and 0<len(items)<=spec["max_items"])
    seen=set()
    notifications = spec.get("notifications",[])
    if "notifications" in spec:
        check(kind=="rpc2" and type(notifications) is list and
              all(type(m) is str and m in spec["methods"] for m in notifications)
              and len(notifications)==len(set(notifications)))
        # Notification-only calls are an explicit no-content contract.
        # They never receive or synthesize per-item results.
        has_request = any(isinstance(x,dict) and "id" in x for x in items)
        if not has_request:
            check(kind=="rpc2" and spec.get("notification_only") is True
                  and all(isinstance(x,dict) and "id" not in x
                          and x.get("method") in notifications for x in items))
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
                if "id" not in item:
                    check(item["method"] in notifications)
                    continue
            else:
                check(not batch and set(item)=={"id","method","params"} and isinstance(item["params"],list))
        key=item["id"]
        check(type(key) in (str,int) and key not in seen)
        seen.add(key)


def graphql_errors(errors):
    check(type(errors) is list and errors)
    for error in errors:
        check(isinstance(error,dict) and isinstance(error.get("message"),str))
        if "path" in error:
            check(type(error["path"]) is list and all(
                type(key) is str or type(key) is int and key>=0 for key in error["path"]))
        if "locations" in error:
            check(type(error["locations"]) is list and all(
                isinstance(point,dict) and all(type(point.get(k)) is int and point[k]>0
                                               for k in ("line","column")) for point in error["locations"]))
        if "extensions" in error:
            check(isinstance(error["extensions"],dict))


def reply(kind,doc,request,spec=None):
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
                graphql_errors(entry["errors"])
            if "extensions" in entry:
                check(isinstance(entry["extensions"],dict))
            check(isinstance(entry.get("data"),dict) or
                  entry.get("data") is None and bool(entry.get("errors")))
        successes=[x["data"] for x in entries if isinstance(x.get("data"),dict)]
        check(successes)
        return (successes if batch else successes[0]),any("errors" in x for x in entries)
    if kind=="rpc2" and spec is not None and spec.get("notification_only") is True:
        validate_request(request,spec)
        entries=request if isinstance(request,list) else [request]
        if entries and all("id" not in x for x in entries):
            check(doc==[])
            return [],False
    if kind in ("rpc1","rpc2","odata-batch"):
        if kind=="odata-batch":
            check(spec is not None and spec.get("version")=="4.01")
            if isinstance(request,list) and isinstance(doc,list):
                def members(parts, response=False):
                    result=[]
                    for part in parts:
                        check(isinstance(part,dict) and set(part)=={"media","format","headers","value"}
                              and part["media"]=="application/http" and part["format"]=="text"
                              and set(part["headers"])=={"Content-ID"})
                        identifier=part["headers"]["Content-ID"]
                        if response:
                            match=re.fullmatch(r"HTTP/1\.1 ([1-5][0-9][0-9]) [^\r\n]+\r\n(?:Content-Type: application/json\r\n)?(?:Content-Length: [0-9]+\r\n)?\r\n(.*)",part["value"],re.S)
                            check(match is not None)
                            from .read_codec import strict_loads
                            body=strict_loads(match.group(2).encode())
                            result.append({"id":identifier,"status":int(match.group(1)),"body":body})
                        else:
                            match=re.fullmatch(r"GET ([^\s]+) HTTP/1\.1\r\nHost: ([^\r\n]+)\r\n\r\n",part["value"])
                            check(match is not None)
                            result.append({"id":identifier,"method":"GET","url":match.group(1)})
                    return result
                request={"requests":members(request)}
                doc={"responses":members(doc,True)}
            check(isinstance(request,dict) and set(request)=={"requests"}
                  and isinstance(doc,dict) and set(doc)=={"responses"})
            request=request["requests"]
            doc=doc["responses"]
        batch=isinstance(request,list)
        check(isinstance(doc,list)==batch)
        values=doc if batch else [doc]
        entries=request if batch else [request]
        if kind=="rpc2" and spec is not None and "notifications" in spec:
            validate_request(request,spec)
            entries=[x for x in entries if "id" in x]
        order=[x["id"] for x in entries]
        check(len(values)==len(order))
        found={}
        for obj in values:
            key=obj["id"]
            check(type(key) in (int,str) and key in order and key not in found)
            if kind=="odata-batch":
                check(type(obj["status"]) is int and 100<=obj["status"]<=599)
                body=obj.get("body")
                found[key]=(obj["status"]==200 and isinstance(body,dict) and "error" not in body,body)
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


def soap_contract(step):
    """Match one pinned local WSDL 1.1 binding. Never resolve imports or follow service addresses."""
    from .read_result import one
    from lxml import etree
    spec,codec=step["wsdl"],step["codec"]
    check(codec["kind"] in ("soap11","soap12") and set(spec)=={"document","sha256","port"})
    raw=spec["document"].encode()
    check(len(raw)<=262144 and hashlib.sha256(raw).hexdigest()==spec["sha256"])
    safe_xml(raw)
    root=etree.fromstring(raw,etree.XMLParser(load_dtd=False,no_network=True,resolve_entities=False))
    w="{http://schemas.xmlsoap.org/wsdl/}"
    soap="{http://schemas.xmlsoap.org/wsdl/"+("soap12" if codec["kind"]=="soap12" else "soap")+"/}"
    check(root.tag==w+"definitions" and root.get("targetNamespace")==codec["namespace"])
    check(all(etree.QName(node).localname not in ("import","include","redefine","override")
              for node in root.iter() if isinstance(node.tag,str)))
    port=one([node for node in root.findall(w+"service/"+w+"port") if node.get("name")==spec["port"]])
    check(one(port.findall(soap+"address")).get("location")==step["url"])
    prefix,local=port.get("binding").split(":")
    check(port.nsmap.get(prefix)==codec["namespace"])
    binding=one([node for node in root.findall(w+"binding") if node.get("name")==local])
    op=one([node for node in binding.findall(w+"operation") if node.get("name")==codec["operation"]])
    check(one(op.findall(soap+"operation")).get("soapAction")==codec["action"])


def address_soap(raw,step):
    import xml.etree.ElementTree as ET
    root=safe_xml(raw)
    ns=root.tag.removesuffix("Envelope")
    addr="{http://www.w3.org/2005/08/addressing}"
    header=ET.Element(ns+"Header")
    ET.SubElement(header,addr+"Action").text=step["codec"]["action"]
    ET.SubElement(header,addr+"To").text=step["url"]
    root.insert(0,header)
    return ET.tostring(root,encoding="utf-8")


def flight_rows(messages,max_rows):
    """Read Arrow IPC metadata and bodies delivered by Flight DoGet, never open a channel."""
    import base64
    import pyarrow as pa
    import struct
    schema=None
    rows=[]
    for msg in messages:
        check(set(msg)<={"data_header","data_body","app_metadata"})
        header=base64.b64decode(msg["data_header"],validate=True)
        body=base64.b64decode(msg.get("data_body",""),validate=True)
        check(header and len(header)%8==0)
        source=pa.BufferReader(struct.pack("<II",0xffffffff,len(header))+header+body)
        item=pa.ipc.read_message(source)
        check(source.tell()==8+len(header)+len(body))
        if schema is None:
            check(item.type=="schema" and not body)
            schema=pa.ipc.read_schema(item)
            check(len(schema.names)==len(set(schema.names)) and all(
                pa.types.is_string(f.type) or pa.types.is_integer(f.type) or pa.types.is_boolean(f.type)
                for f in schema))
        else:
            check(item.type=="record batch")
            batch=pa.ipc.read_record_batch(item,schema)
            check(batch.num_rows<=max_rows-len(rows))
            batch.validate(full=True)
            rows.extend(batch.to_pylist())
    check(schema is not None)
    return rows



class IncrementalGraphQLConsumer:
    """Validate path-v2 multipart patches before exposing provisional events."""
    def __init__(self, callback):
        check(callable(callback))
        self.callback=callback
        self.data=None
        self.errors=[]
        self.pending={}
        self.started=False
        self.done=False
        self.parts=0

    def feed(self, part):
        from copy import deepcopy
        from .read_result import locate
        check(not self.done and type(part) is dict)
        if not self.started:
            check(set(part)-{"errors","extensions"}=={"data","hasNext"}
                  and type(part["data"]) is dict and type(part["hasNext"]) is bool)
            self.data=deepcopy(part["data"])
            self.started=True
            self.parts=1
            if "errors" in part:
                graphql_errors(part["errors"]);self.errors.extend(deepcopy(part["errors"]))
            self.callback({"type":"initial","data":deepcopy(self.data),"provisional":part["hasNext"]})
            if not part["hasNext"]:
                self.done=True
                self.callback({"type":"partial" if self.errors else "complete",
                               "data":deepcopy(self.data),"errors":deepcopy(self.errors)})
            return
        check(part.get("hasNext") is True or part.get("hasNext") is False)
        check(set(part)<={"hasNext","incremental","errors"} and
              ("incremental" in part or part["hasNext"] is False))
        if "errors" in part:
            graphql_errors(part["errors"]);self.errors.extend(deepcopy(part["errors"]))
        patches=part.get("incremental",[])
        check(type(patches) is list and (patches or not part["hasNext"]))
        for patch in patches:
            check(type(patch) is dict and set(patch)<={"path","data","items","errors","label"}
                  and "path" in patch and ("data" in patch)!=( "items" in patch))
            path=patch["path"]
            check(type(path) is list and all(type(k) is str or type(k) is int and k>=0 for k in path))
            if "label" in patch:check(type(patch["label"]) is str)
            if "errors" in patch:
                graphql_errors(patch["errors"]);self.errors.extend(deepcopy(patch["errors"]))
            if "data" in patch:
                target=locate(self.data,path) if path else self.data
                check(type(target) is dict and type(patch["data"]) is dict
                      and not (target.keys() & patch["data"].keys()))
                target.update(deepcopy(patch["data"]))
                self.callback({"type":"patch","path":deepcopy(path),"data":deepcopy(patch["data"]),"provisional":True})
            else:
                check(bool(path) and type(path[-1]) is int and type(patch["items"]) is list and bool(patch["items"]))
                parent=locate(self.data,path[:-1])
                check(type(parent) is list)
                index=path[-1]
                key=tuple(path[:-1])
                queue=self.pending.setdefault(key,{})
                check(index>=len(parent) and index not in queue)
                queue[index]=deepcopy(patch["items"])
                applied=[]
                while len(parent) in queue:
                    start=len(parent);items=queue.pop(start)
                    parent.extend(items);applied.append((start,items))
                if not queue:del self.pending[key]
                for start,items in applied:
                    self.callback({"type":"patch","path":[*deepcopy(path[:-1]),start],
                                   "items":deepcopy(items),"provisional":True})
        self.parts+=1
        if not part["hasNext"]:
            check(not self.pending)
            self.done=True
            self.callback({"type":"partial" if self.errors else "complete",
                           "data":deepcopy(self.data),"errors":deepcopy(self.errors)})

    def finish(self):
        check(self.started and self.done)
        result={"data":self.data}
        if self.errors:result["errors"]=self.errors
        return result


def incremental_graphql(parts, profile=True):
    """Legacy append profile or explicitly selected path-based defer/stream."""
    if profile=="path-v2":
        return _incremental_path(parts)
    check(profile is True)
    # Legacy @stream append profile. An explicit final hasNext=false is required.
    from .read_result import locate
    from copy import deepcopy
    check(type(parts) is list and parts and set(parts[0])-{"errors","extensions"}=={"data","hasNext"})
    data=deepcopy(parts[0]["data"])
    result={"data":data}
    if "extensions" in parts[0]:
        check(type(parts[0]["extensions"]) is dict)
        result["extensions"]=deepcopy(parts[0]["extensions"])
    errors=[]
    if "errors" in parts[0]:
        graphql_errors(parts[0]["errors"])
        errors.extend(parts[0]["errors"])
    check(isinstance(data,dict))
    for i,part in enumerate(parts):
        check(part["hasNext"] is (i<len(parts)-1))
        if not i:
            continue
        check(set(part)=={"hasNext","incremental"} and type(part["incremental"]) is list and part["incremental"])
        for patch in part["incremental"]:
            check(set(patch)-{"errors"}=={"path","items"} and isinstance(patch["items"],list))
            if "errors" in patch:
                graphql_errors(patch["errors"])
                errors.extend(patch["errors"])
            path=patch["path"]
            check(type(path) is list and 1<len(path)<=32 and type(path[-1]) is int
                  and all(type(k) is str or type(k) is int and k>=0 for k in path[:-1]))
            array=locate(data,path[:-1])
            check(isinstance(array,list) and len(array)==path[-1])
            array.extend(patch["items"])
    if errors:
        result["errors"]=deepcopy(errors)
    return result


def _incremental_path(parts):
    """Explicit path-based incremental response format, no version guessing.

    Merge deferred object fields at an existing object path; stream items
    may arrive out of index order but must eventually form a contiguous,
    non-overlapping sequence. Unresolved paths/gaps or conflicts fail closed.
    """
    from .read_result import locate
    from copy import deepcopy
    from heapq import heappush, heappop
    check(type(parts) is list and bool(parts))
    first=parts[0]
    check(type(first) is dict and set(first)-{"errors","extensions"}=={"data","hasNext"}
          and type(first["data"]) is dict)
    data=deepcopy(first["data"])
    result={"data":data}
    errors=[]
    pending={}
    def add_errors(obj):
        if "errors" in obj:
            graphql_errors(obj["errors"])
            errors.extend(deepcopy(obj["errors"]))
    add_errors(first)
    if "extensions" in first:
        check(type(first["extensions"]) is dict)
        result["extensions"]=deepcopy(first["extensions"])

    def apply(patch):
        path=patch["path"]
        if "data" in patch:
            obj=locate(data,path) if path else data
            check(type(obj) is dict and type(patch["data"]) is dict
                  and not (obj.keys() & patch["data"].keys()))
            obj.update(deepcopy(patch["data"]))
            return True
        array=locate(data,path[:-1])
        index=path[-1]
        check(type(array) is list and index>=len(array))
        # One min-heap per resolved array, not repeated scans of all pending
        # patches. Every patch is queued and drained at most once.
        key=tuple(path[:-1])
        heap,queued=pending.setdefault(key,([],{}))
        check(index not in queued)
        queued[index]=patch["items"]
        heappush(heap,index)
        while heap and heap[0]<=len(array):
            start=heappop(heap)
            check(start==len(array))
            array.extend(deepcopy(queued.pop(start)))
        if not heap:
            del pending[key]
        return True

    for i,part in enumerate(parts):
        check(type(part) is dict and part.get("hasNext") is (i<len(parts)-1))
        if i==0:
            continue
        check(set(part)<={"hasNext","incremental","errors"} and
              ("incremental" in part or part["hasNext"] is False))
        add_errors(part)
        patches=part.get("incremental",[])
        check(type(patches) is list and (patches or not part["hasNext"]))
        for patch in patches:
            check(type(patch) is dict and set(patch)<={"path","data","items","errors","label"}
                  and "path" in patch and ("data" in patch)!=("items" in patch))
            if "label" in patch:
                check(type(patch["label"]) is str)
            path=patch["path"]
            check(type(path) is list and all(type(k) is str or type(k) is int and k>=0 for k in path))
            if "items" in patch:
                check(bool(path) and type(path[-1]) is int and type(patch["items"]) is list
                      and bool(patch["items"]))
            add_errors(patch)
            apply(patch)
    check(not pending)
    if errors:
        result["errors"]=errors
    return result


def sparql_rows(body,media,request):
    """Standard SPARQL Results only. RDF graphs remain with the local graph decoder."""
    from io import BytesIO
    from rdflib.query import Result
    from rdflib.plugins.sparql.parser import parseQuery
    expected=parseQuery(request)[1].name
    if media=="application/sparql-results+xml":
        safe_xml(body)
        fmt="xml"
    else:
        check(media=="application/sparql-results+json")
        obj=strict_loads(body)
        check(isinstance(obj,dict) and ("boolean" in obj)!=("results" in obj))
        if "boolean" in obj:
            check(type(obj["boolean"]) is bool)
        fmt="json"
    result=Result.parse(source=BytesIO(body),format=fmt)
    check({"SelectQuery":"SELECT","AskQuery":"ASK"}.get(expected)==result.type)
    if result.type=="ASK":
        return [{"value":str(result.askAnswer).lower()}]
    return [{str(key):str(value) for key,value in row.items()} for row in result.bindings]
