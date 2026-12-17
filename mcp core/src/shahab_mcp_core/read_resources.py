"""Local resource accounting; limits come from the approved caller contract.

Counters measure logical quantities, not process RSS or native allocator usage.
No new profile ceilings or authorization are introduced here.
"""
from .read_codec import _require as check


class ResourceBudget:
    def __init__(self, limits=None):
        self.limits = dict(limits or {})
        check(all(type(n) is int and n >= 0 for n in self.limits.values()))
        self.used = {}

    def remaining(self, name, ceiling):
        check(type(ceiling) is int and ceiling >= 0)
        return min(ceiling, self.limits[name] - self.used.get(name, 0)) if name in self.limits else ceiling

    def charge(self, name, amount):
        check(type(amount) is int and amount >= 0)
        check(amount <= self.remaining(name, amount))
        self.used[name] = self.used.get(name, 0) + amount


class BoundedBytes:
    """Check logical output bytes before retaining a chunk."""
    def __init__(self, limit):
        self.budget = ResourceBudget({"bytes": limit})
        self.data = bytearray()

    @property
    def remaining(self):
        return self.budget.remaining("bytes", self.budget.limits["bytes"])

    def extend(self, chunk):
        self.budget.charge("bytes", len(chunk))
        self.data.extend(chunk)

    def finish(self):
        return bytes(self.data)

    def writable(self):
        """The cbor2 encoder requires a writable file-like sink."""
        return True

    def write(self, chunk):
        self.extend(chunk)
        return len(chunk)

    def tell(self):
        return len(self.data)


_B64 = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_UTF7_DIRECT = frozenset(n for n in range(128) if chr(n).encode("utf-7") == bytes((n,)))


def utf7_chunks(parts):
    """One-shot CPython UTF-7 wire semantics with constant shift state.

    Consecutive non-direct UTF-16 code units share one base64 shift. Surrogates
    follow Python's UTF-7 behavior, including an explicit unpaired surrogate.
    """
    shifted = False
    bits = count = 0
    for part in parts:
        for ch in part:
            n = ord(ch)
            if n in _UTF7_DIRECT:
                if shifted:
                    if count:
                        yield bytes((_B64[bits << (6-count)],))
                    if n in _B64 or n == 45:
                        yield b"-"
                    shifted = False
                    bits = count = 0
                yield bytes((n,))
                continue
            if n == 43 and not shifted:
                yield b"+-"
                continue
            if not shifted:
                yield b"+"
                shifted = True
            units = (n,) if n <= 0xffff else (0xd800 + ((n-0x10000)>>10), 0xdc00 + ((n-0x10000)&1023))
            for unit in units:
                bits = (bits << 16) | unit
                count += 16
                while count >= 6:
                    count -= 6
                    yield bytes((_B64[(bits >> count) & 63],))
                bits &= (1 << count)-1
    if shifted:
        if count:
            yield bytes((_B64[bits << (6-count)],))
        yield b"-"


def encoded_chunks(parts, encoding):
    import codecs
    if encoding == "utf-7":
        yield from utf7_chunks(parts)
        return
    encoder = codecs.getincrementalencoder(encoding)("strict")
    for part in parts:
        for start in range(0, len(part), 256):
            yield encoder.encode(part[start:start+256], final=False)
    yield encoder.encode("", final=True)


def encoded_text(parts, encoding, limit):
    sink = BoundedBytes(limit)
    for chunk in encoded_chunks(parts, encoding):
        sink.extend(chunk)
    return sink.finish()


def json_parts(value, fields=None):
    """Compact stdlib JSON token stream; never build an unbounded string token."""
    import json
    from json.encoder import encode_basestring
    active = set()

    def quoted(text):
        yield '"'
        for start in range(0, len(text), 256):
            yield encode_basestring(text[start:start+256])[1:-1]
        yield '"'

    def scalar(node):
        return json.dumps(node, ensure_ascii=False, allow_nan=False, separators=(",", ":"))

    def walk(node, resolve):
        if resolve and isinstance(node,dict) and node.keys()=={"$field"}:
            yield from walk(fields[node["$field"]],False)
        elif isinstance(node, str):
            yield from quoted(node)
        elif isinstance(node, (list, tuple, dict)):
            marker = id(node)
            check(marker not in active)
            active.add(marker)
            try:
                is_map = isinstance(node, dict)
                yield "{" if is_map else "["
                for i, entry in enumerate(node.items() if is_map else node):
                    if i:
                        yield ","
                    if is_map:
                        key, child = entry
                        if not isinstance(key, str):
                            check(key is None or isinstance(key, (int, float)))
                            key = scalar(key)
                        yield from quoted(key)
                        yield ":"
                    else:
                        child = entry
                    yield from walk(child,resolve)
                yield "}" if is_map else "]"
            finally:
                active.remove(marker)
        else:
            yield scalar(node)
    yield from walk(value,fields is not None)


def _resource_integer(value, *, positive=False):
    check(type(value) is int and value >= (1 if positive else 0))


def validate_resource_policy(rule):
    """Validate R2 structure; no tool/response can supply this Host rule.

    This is structural validation, not runtime-capability attestation.
    Existing rules without the field keep their historical behavior.
    """
    import sys
    if "resource_policy_v1" not in rule:
        return None
    policy=rule["resource_policy_v1"]
    check("resources" in rule and type(policy) is dict)
    check(set(policy)=={"version","step_limits","codec_input_bytes_total",
                        "codec_output_bytes_total","managed_live_bytes","runtime_memory"})
    check(type(policy["version"]) is int and policy["version"]==1)
    for k in ("codec_input_bytes_total","codec_output_bytes_total","managed_live_bytes"):
        _resource_integer(policy[k])
    steps=rule["steps"]
    check(type(steps) is list and all(type(s) is dict and type(s.get("id")) is str for s in steps))
    limits=policy["step_limits"]
    check(type(limits) is dict and len(steps)==len(limits) and set(limits)=={s["id"] for s in steps})
    for step in steps:
        value=limits[step["id"]]
        check(type(value) is dict and set(value)=={"representation_bytes","encode_intermediate_bytes","decode_intermediate_bytes"})
        _resource_integer(value["representation_bytes"])
        wire=step.get("wire",{})
        check(type(wire) is dict)
        for key,direction in (("encode_intermediate_bytes","request"),("decode_intermediate_bytes","response")):
            codes=wire.get(direction,[])
            check(type(codes) is list and type(value[key]) is list and len(value[key])==max(len(codes)-1,0))
            for n in value[key]:_resource_integer(n)
    runtime=policy["runtime_memory"]
    check(type(runtime) is dict)
    if runtime.get("backend")=="linux_cgroup_v2":
        check(set(runtime)=={"backend","memory_max_bytes","swap_max_bytes"})
        _resource_integer(runtime["memory_max_bytes"],positive=True)
        _resource_integer(runtime["swap_max_bytes"])
    elif runtime.get("backend")=="windows_job_commit":
        check(set(runtime)=={"backend","job_commit_bytes"})
        _resource_integer(runtime["job_commit_bytes"],positive=True)
    else:
        check(False)
    for k,v in runtime.items():
        if k!="backend":check(v<=sys.maxsize)
    return policy


def resource_policy_digest(policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(policy,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")).hexdigest()


class R2Budget(ResourceBudget):
    """One run's codec-byte counters; actual overflow output is not refunded.

    A codec input is the byte string submitted to a coding stage, not CPU
    work or the count of bytes internally consumed by native code.
    This class does not establish a native memory envelope.
    """
    def __init__(self, policy, quota=None, checkpoint=None):
        super().__init__(dict(quota or {})|{k:policy[k] for k in
            ("codec_input_bytes_total","codec_output_bytes_total")})
        self.policy=policy
        self.checkpoint=checkpoint
        self.live=0
        self.peak=0
        self.managed_verified=False

    def remaining(self,name,ceiling):
        check(type(ceiling) is int and ceiling>=0)
        return min(ceiling,max(0,self.limits[name]-self.used.get(name,0))) if name in self.limits else ceiling

    def stage_input(self,n):
        if self.checkpoint:self.checkpoint()
        self.charge("codec_input_bytes_total",n)

    def stage_output(self,n):
        # Record actual bytes returned by the library, including an overflow
        # probe or a rejected chunk. No storage mutation has occurred yet.
        _resource_integer(n)
        key="codec_output_bytes_total"
        self.used[key]=self.used.get(key,0)+n
        check(self.used[key]<=self.limits[key])

    def stage_remaining(self,ceiling):
        return self.remaining("codec_output_bytes_total",ceiling)

    def reserve_managed(self,n):
        # Only for a known backing allocation/ownership schedule. A caller
        # must account actual backing capacity and copies, not just len().
        _resource_integer(n)
        if self.checkpoint:self.checkpoint()
        check(self.live+n<=self.policy["managed_live_bytes"])
        self.live+=n
        self.peak=max(self.peak,self.live)

    def release_managed(self,n):
        _resource_integer(n)
        check(n<=self.live)
        self.live-=n

    def receipt(self,run,contract):
        return dict(version=1,run=run,contract=contract,
                    policy_sha256=resource_policy_digest(self.policy),
                    codec_input_bytes_total=self.used.get("codec_input_bytes_total",0),
                    codec_output_bytes_total=self.used.get("codec_output_bytes_total",0),
                    managed_live_bytes=self.live,managed_peak_bytes=self.peak,
                    managed_verified=self.managed_verified,
                    evidence_complete=False)
