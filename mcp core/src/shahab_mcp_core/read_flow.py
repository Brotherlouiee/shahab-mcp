"""Finite host-approved public searches. Transient state belongs to one call."""
from datetime import datetime
from hashlib import sha256
from http.cookies import SimpleCookie
import json
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import httpx

from .authorization import wire_digest, header_commitment
from .read_archive import ArchiveRuntimeError
from .read_codec import encode_read
from .read_result import extract_result
from .source import SourceClient, SourceError, TRANSPORT_ERROR_KINDS
from .models import response

MEDIA = {"application/json", "text/html", "text/xml", "application/xml",
         "application/soap+xml", "text/plain"}
ID = re.compile(r"[a-zA-Z_][a-zA-Z0-9_-]{0,63}")
VALUE = re.compile(r"[a-zA-Z0-9_.~+=/-]{1,512}")


class ControlFailure(ValueError):
    """Only policy identifiers and fixed error codes may cross the flow boundary."""
    def __init__(self, code, field=None):
        super().__init__("invalid_read_flow")
        self.control = code
        self.field = field if isinstance(field,str) and ID.fullmatch(field) else None


def check(ok):
    if not ok:
        raise ValueError("invalid_read_flow")


def endpoint(url, domains):
    check(isinstance(url,str) and url.isascii() and url.isprintable() and "\\" not in url
          and not re.search(r"%(?![0-9A-Fa-f]{2})|%(?:0[ad]|00)",url,re.I))
    p = urlsplit(url)
    check(p.scheme == "https" and p.hostname in domains and p.port in (None, 443)
          and p.username is None and "#" not in url and url == SourceClient.canonical_url(url))
    return p


def mapped(rule, token=None, page=None):
    values = {rule["mapping"][k]: v for k,v in rule["filters"].items()}
    if token is not None:
        values[rule["csrf"]["field"]] = token
    if page is not None:
        values[rule["paging"]["field"]] = str(page)
    return encode_read(rule["codec"], values)


def validate_rule(r, domains, limit):
    if "steps" in r:
        from .read_plan import validate_plan
        return validate_plan(r, domains, limit)
    check(set(r) == set("operation contract effect evidence expires url accept max_bytes "
                        "max_request_bytes codec filters mapping pages paging form csrf cookie".split()))
    check(ID.fullmatch(r["operation"]) and ID.fullmatch(r["contract"])
          and r["effect"] == "public_read_only" and r["evidence"].strip()
          and r["accept"] in MEDIA)
    check(type(r["max_bytes"]) is int and 0 < r["max_bytes"] <= limit
          and type(r["max_request_bytes"]) is int and 0 < r["max_request_bytes"] <= 65536
          and type(r["pages"]) is int and r["pages"] >= 1)
    target = endpoint(r["url"], domains)
    fields = list(r["mapping"].values())
    check(r["mapping"].keys() == r["filters"].keys()
          and all(ID.fullmatch(k) for k in r["mapping"]))
    check("sort" not in r["filters"] or
          r["filters"]["sort"] in r["codec"]["schema"]["properties"][r["mapping"]["sort"]]["enum"])
    form, csrf, cookie, paging = (r[k] for k in ("form","csrf","cookie","paging"))
    if form is not None:
        check(endpoint(form, domains).netloc == target.netloc and (csrf or cookie))
    if cookie is not None:
        check(form and ID.fullmatch(cookie))
    if csrf is not None:
        check(form and set(csrf) == {"source","name","field","ttl"}
              and csrf["source"] in ("hidden","header") and ID.fullmatch(csrf["name"])
              and type(csrf["ttl"]) is int and 0 < csrf["ttl"] <= 120)
        if csrf["source"] == "header":
            check(csrf["name"].lower() == "x-csrf-token")
        fields.append(csrf["field"])
        spec = r["codec"]["schema"]["properties"].get(csrf["field"], {})
        check(spec.get("type") == "string" and spec.keys() <= {"type","minLength","maxLength"})
    if paging is not None:
        check(set(paging) == {"kind","field"} and paging["kind"] in ("offset","page","cursor")
              and r["accept"] == "application/json")
        fields.append(paging["field"])
    else:
        check(r["pages"] == 1)
    check(len(set(fields)) == len(fields))
    body, mime, headers = mapped(r, "placeholder" if csrf else None, first_page(r))
    check(len(body) <= r["max_request_bytes"])
    return mime, headers


def first_page(rule):
    if rule["paging"]:
        return {"page":1, "offset":0, "cursor":None}[rule["paging"]["kind"]]


def step_spec(rule, index, destination=None):
    if "steps" in rule:
        from .read_plan import at
        step = at(rule, index, destination)
        return step["method"], step["url"], step.get("accept_ranges",step["accept"]+(";q="+step["quality"] if "quality" in step else ""))
    if index == 0 and rule["form"]:
        return "GET", rule["form"], "text/html"
    return "POST", rule["url"], rule["accept"]


def scope_for(bank, session, run, rule, index, parent, destination=None):
    scope = [bank, session, run, rule["operation"], rule["contract"], index, parent,
            sha256(json.dumps(rule, separators=(",",":")).encode()).hexdigest()]
    if "steps" in rule:
        from .read_plan import at
        if "resources" in rule:
            step = at(rule,index,destination)
            options={key:step[key] for key in ("wire","on_status","provider","precondition") if key in step}
            if "connect_rpc" in step:
                options["connect_rpc"]=step["connect_rpc"]
            if "accept_ranges" in step:
                options["expected_response_type"]=step["accept"]
            if destination is not None:
                options["destination_v1"] = step["url"]
            if step.get("public_headers"):
                options["public_headers"] = list(step["public_headers"])
            if "response_charset" in step:
                options["charset"]=step["response_charset"]
            if "decode" in step:
                options["charset"]=step["decode"]["options"].get("charset","utf-8")
            if index>=len(rule["steps"])-1 and "decoder" in rule["result"]:
                options["charset"]=rule["result"]["decoder"]["options"].get("charset","utf-8")
            options["sensitive"]=any(b["from"]==step["id"] and b.get("class")!="PUBLIC"
                                      for dest in rule["steps"] for b in dest["bindings"])
            scope += [4,step["id"],rule["max_request_bytes"],options]
        else:
            scope += [3, at(rule, index)["id"]]
    return scope


def _token(spec, result, headers):
    if spec["source"] == "hidden":
        dom = BeautifulSoup(result.body.decode("utf8"), "html.parser")
        values = [tag.get("value") for tag in dom.find_all("input", attrs={"name":spec["name"]})
                  if tag.get("type") == "hidden"]
    else:
        values = headers.get_list(spec["name"])
    check(len(values) == 1 and isinstance(values[0], str) and VALUE.fullmatch(values[0]))
    return values[0]


def _cookie(rule, client, headers):
    raw = headers.get_list("set-cookie")
    if not rule["cookie"]:
        check(not raw)
        return None
    check(len(raw) == 1 and len(raw[0]) <= 4096)
    parsed = SimpleCookie(raw[0])
    check(list(parsed) == [rule["cookie"]])
    morsel = parsed[rule["cookie"]]
    check(not morsel["domain"] and morsel["secure"] and morsel["path"].startswith("/")
          and VALUE.fullmatch(morsel.value))
    jar = list(client.cookies.jar)
    check(len(jar) == 1 and jar[0].name == rule["cookie"] and jar[0].secure
          and not jar[0].domain_specified and not jar[0].is_expired())
    return morsel.value


def execute(client, session, operation, filters, *, limit=None, incremental_consumer=None):
    bank = client.profile.profile
    provider = client.budget_authority
    if not hasattr(provider, "open_flow") or bank.runtime.replay_directory:
        raise SourceError("blocked")
    contract = bank.read_contracts[operation]
    opened = provider.open_flow(bank_id=bank.bank_id, session_id=session, operation=operation,
                                contract=contract, filters=filters)
    if not opened:
        raise SourceError("blocked")
    rule, run = opened["rule"], opened["run"]
    # No scoped cookie jar can be reused by an ordinary fetch or a different run.
    scoped = SourceClient(client.profile, transport=client._transport, clock=client._clock,
                          monotonic_clock=client._monotonic, budget_authority=provider)
    managed_token=None
    flow_outcome="failed"
    primary_failure=None
    try:
        check((rule["operation"],rule["contract"],rule["filters"]) == (operation,contract,filters))
        if "steps" in rule and limit is None:
            from .read_fields import limits
            limit=limits(rule)["records"]
        resume_checkpoint=opened.get("read_resume_v1")
        rebuild_steps=opened.get("read_rebuild_v1")
        if opened.get("read_resume_required") is True and resume_checkpoint is None:
            raise SourceError("resume_authorization_required")
        if resume_checkpoint is not None and (getattr(provider,"durable_read_checkpoint_v1",False) is not True
                                               or not callable(getattr(provider,"commit_read_checkpoint",None))):
            raise SourceError("resume_checkpoint_unavailable")
        from .read_resources import ResourceBudget, R2Budget, validate_resource_policy, resource_policy_digest
        policy=validate_resource_policy(rule)
        if policy is not None:
            # Only the trusted Host's open_flow result may admit a runtime.
            # The reference Host denies new policy by default until a verified
            # envelope controller is supplied; this is not native proof.
            ticket=opened.get("resource_admission")
            expected=dict(run=run,contract=contract,policy_sha256=resource_policy_digest(policy),
                          backend=policy["runtime_memory"]["backend"])
            import math
            if (type(ticket) is not dict or set(ticket)!=set(expected)|{"deadline_seconds"}
                    or any(ticket[k]!=v for k,v in expected.items())
                    or type(ticket["deadline_seconds"]) not in (int,float)
                    or not math.isfinite(ticket["deadline_seconds"]) or ticket["deadline_seconds"]<=0):
                raise SourceError("resource_runtime_unverified")
            from datetime import datetime
            # The profile's per-dispatch timeout is not a whole-flow cap.
            deadline=client._monotonic()+max(0,min(
                datetime.fromisoformat(rule["expires"]).timestamp()-client._clock().timestamp(),
                rule["ttl"],ticket["deadline_seconds"]))
            cancel=getattr(provider,"read_cancel_event",None)
            def checkpoint():
                if cancel is not None and cancel.is_set():raise SourceError("cancelled")
                if client._monotonic()>=deadline:raise SourceError("deadline_exceeded")
            scoped._read_r2_budget=R2Budget(policy,rule.get("quota"),checkpoint,
                                              admitted_envelope=expected)
            carry=opened.get("read_resource_carry_v1")
            if opened.get("read_delivery_v1") is True and resume_checkpoint is not None and carry is None:
                raise SourceError("resource_carry_denied")
            if carry is not None:
                if (type(carry) is not dict or set(carry)!={"policy_sha256","codec_input","codec_output"}
                        or carry["policy_sha256"]!=expected["policy_sha256"]):
                    raise SourceError("resource_carry_denied")
                for name in ("codec_input","codec_output"):
                    key=name+"_bytes_total";prior=carry[name]
                    if type(prior) is not int or not 0<=prior<=policy[key]:raise SourceError("resource_carry_denied")
                    # Per-generation receipts keep their original policy digest;
                    # actual stage work is constrained to the remaining cap.
                    scoped._read_r2_budget.limits[key]=policy[key]-prior
            scoped._read_run_budget=scoped._read_decode_budget=scoped._read_r2_budget
            # Native scratch, parser objects and transport backing stay
            # within the independently admitted worker envelope; explicit
            # Core-owned sinks/copies are still reserved before allocation.
            scoped._read_r2_budget.envelope_paths.add("transport/native codec and document parser allocation lifetime")
            managed_token=scoped._read_r2_budget.activate()
            checkpoint()
        validate_rule(rule, client.allowed_hosts, bank.runtime.max_response_bytes)
        if "resources" in rule and policy is None:
            scoped._read_run_budget=ResourceBudget(rule.get("quota"))
            scoped._read_decode_budget=scoped._read_run_budget
        result=_steps(scoped, session, run, rule, limit, incremental_consumer,
                      resume_checkpoint=resume_checkpoint, rebuild_steps=rebuild_steps,
                      delivery_mode=opened.get("read_delivery_v1") is True)
        flow_outcome=result.status
        return result
    except SourceError as exc:
        primary_failure=exc
        raise
    finally:
        if scoped._client is not None:
            scoped._client.cookies.clear()
        scoped.close()
        r2=getattr(scoped,"_read_r2_budget",None)
        if r2 is not None:
            try:r2.close_managed()
            finally:
                if managed_token is not None:r2.deactivate(managed_token)
        evidence={} if r2 is None else {"resource_receipt_v1":r2.receipt(run,contract,outcome=flow_outcome)}
        if not provider.close_flow(session_id=session, contract=contract,**evidence):
            # Keep the terminal fail-closed authority outcome. Preserve the
            # original classified failure separately so that a transport or
            # protocol error is not mistaken for a request-budget denial.
            failure=SourceError("request_budget_authority_error")
            failure.diagnostic={"flow_close_denied":True}
            if primary_failure is not None:
                failure.status_code=primary_failure.status_code
                failure.network_attempts=primary_failure.network_attempts
                failure.response_body_bytes=primary_failure.response_body_bytes
                failure.diagnostic["primary_error_code"]=primary_failure.code
                kind=getattr(primary_failure,"diagnostic",{}).get("transport_kind")
                if kind in TRANSPORT_ERROR_KINDS:
                    failure.diagnostic["transport_kind"]=kind
            raise failure from None


def _steps(client, session, run, rule, limit, incremental_consumer=None, *, resume_checkpoint=None, rebuild_steps=None, delivery_mode=False):
    bank = client.profile.profile
    expires = datetime.fromisoformat(rule["expires"]).timestamp()
    if "steps" in rule:
        from .read_plan import run_plan
        detail = dict(component="plan", step=None, attempts=0, http_status=None,
                      response_type=None, response_bytes=None, stopped=True,
                      received=0, accepted=0, ignored=0, rejected=0)
        try:
            return run_plan(client, session, run, rule, expires, limit, detail,
                            incremental_consumer=incremental_consumer,
                            resume_checkpoint=resume_checkpoint, rebuild_steps=rebuild_steps,
                            delivery_mode=delivery_mode)
        except SourceError as exc:
            failure = SourceError(exc.code, status_code=exc.status_code, network_attempts=exc.network_attempts,
                                  response_body_bytes=exc.response_body_bytes)
            detail.update(control=exc.code, http_status=exc.status_code,
                          response_bytes=exc.response_body_bytes or None)
            kind=getattr(exc,"diagnostic",{}).get("transport_kind")
            if kind in TRANSPORT_ERROR_KINDS:
                detail["transport_kind"]=kind
        except ArchiveRuntimeError as exc:
            detail.update(component="archive",control=exc.code)
            failure=SourceError(exc.code)
        except ControlFailure as exc:
            detail.update(control=exc.control, field=exc.field)
            failure = SourceError("invalid_read_flow")
        except Exception:
            detail.update(control={"cookie":"COOKIE_POLICY_DENIED", "projection":"RESULT_SCHEMA",
                                   "binding":"FIELD_INVALID"}.get(detail["component"],"FLOW_INVALID"))
            failure = SourceError("invalid_read_flow")
        failure.diagnostic = detail
        raise failure from None
    token = cookie = parent = None
    page = first_page(rule)
    seen, rows, sources = set(), [], []
    for index in range(rule["pages"] + int(bool(rule["form"]))):
        method, url, accept = step_spec(rule, index)
        body, mime, extra = None, None, {}
        if method == "POST":
            if rule["csrf"]:
                check(token is not None)
            body, mime, extra = mapped(rule, token, page)
            check(len(body) <= rule["max_request_bytes"])
            if cookie:
                req = httpx.Request("POST", url)
                client._http().cookies.set_cookie_header(req)
                check(req.headers.get("cookie") == rule["cookie"]+"="+cookie)
                extra["Cookie"] = req.headers["cookie"]
        result, headers = dispatch(client, session, run, rule, index, parent, body, mime, extra, expires)
        parent = result.sha256
        sources.append(result.source_ref())
        if method == "GET":
            cookie = _cookie(rule, client._http(), headers)
            if rule["csrf"]:
                token = _token(rule["csrf"], result, headers)
                expires = min(expires, client._clock().timestamp() + rule["csrf"]["ttl"])
            continue
        check(not headers.get_list("set-cookie"))
        status, items, continuation = extract_result(result, bank.official_domains)
        public = json.dumps(items, ensure_ascii=False)
        check(not any(secret and secret in public for secret in (token, cookie)))
        if rule["paging"] and rule["paging"]["kind"] == "cursor":
            check(not any(v and str(v) in public for v in (page, continuation)))
        rows.extend(items)
        if status != "ok" or continuation is None:
            if rows and status == "not_found":
                status = "ok"
            break
        check(rule["paging"] and continuation not in seen)
        kind = rule["paging"]["kind"]
        if kind == "cursor":
            check(type(continuation) is str and VALUE.fullmatch(continuation))
        else:
            check(type(continuation) is int and
                  continuation == page + (1 if kind == "page" else len(items)))
        seen.add(continuation)
        page = continuation
    else:
        status = "partial"
    return response(status, {"items": rows}, sources=sources, freshness="live")


def dispatch(client, session, run, rule, index, parent, body, mime, extra, expires, *, stream_output=None, stream_consumer=None, destination=None, signature_commitment=None):
    bank = client.profile.profile
    method, url, accept = step_spec(rule, index, destination)
    if "steps" in rule:
        from .read_plan import at
        step=at(rule,index,destination)
    else:
        step={}
    scope = scope_for(bank.bank_id, session, run, rule, index, parent, destination)
    body_hash = sha256(body or b"").hexdigest()
    protected = {k:header_commitment(v) for k,v in extra.items()}
    identity = wire_digest(method, url, mime, accept, body_hash, protected, scope)
    grant = client.budget_authority.bind_step(scope=scope, body_hash=body_hash,
        size=len(body or b""), mime=mime, headers=protected, identity=identity)
    if not grant:
        raise SourceError("blocked")
    streaming={}
    if stream_output is not None and index>=len(rule["steps"])-1:
        decoder=rule["result"].get("decoder")
        if decoder and decoder["format"] in ("sse","json-seq","ndjson","multipart","cbor-seq"):
            streaming["stream_sink"]=(decoder,rule["resources"]["records"],stream_output,
                                 stream_consumer,(step.get("codec") or {}).get("protocol"))
    if signature_commitment is not None:streaming["signature_commitment"]=signature_commitment
    return client._send_read(url, rule["operation"], method, body, mime, accept,
        extra, rule["max_bytes"], identity, grant=grant, expires=expires, scope=scope, **streaming)
