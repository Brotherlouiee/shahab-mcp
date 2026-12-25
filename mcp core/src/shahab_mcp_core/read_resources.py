"""Local resource accounting; limits come from the approved caller contract.

Counters measure logical quantities, not process RSS or native allocator usage.
No new profile ceilings or authorization are introduced here.
"""
from .read_codec import _require as check
from contextvars import ContextVar
import sys
import weakref

_active_r2 = ContextVar('shahab_r2_managed_context', default=None)


def owned_bytes(value):
    """Explicit Core-controlled conversion of an opaque byte backing.

    Exact immutable bytes are an alias, not a new backing. For a mutable or
    subclass backing, reserve the actual immutable copy before conversion;
    native source lifetime remains covered by the admitted envelope.
    """
    if type(value) is bytes:return value
    owner=_active_r2.get()
    return bytes(value) if owner is None else owner.copy_bytes(value)


def joined_bytes(parts):
    """Account a Core-created concatenation while keeping legacy behavior."""
    owner=_active_r2.get()
    return b"".join(parts) if owner is None else owner.join_bytes(parts)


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
    """Bound logical bytes and, under R2, explicitly owned backing storage.

    CPython bytearray(n) has n+1 allocated backing bytes for nonempty n.
    Reserve before growth, keep the old allocation charged during the copy,
    and release only after dropping its sole owned reference. Native output
    scratch and Python object headers remain separate OS-envelope evidence.
    """
    def __init__(self, limit):
        self.budget = ResourceBudget({"bytes": limit})
        self.owner = _active_r2.get()
        self.data = bytearray()
        self._size = self._capacity = self._charge = 0
        self._closed = False
        if self.owner is not None:
            check(sys.implementation.name=="cpython")
            self.owner.sinks.add(self)

    @property
    def remaining(self):
        return self.budget.remaining("bytes", self.budget.limits["bytes"])

    def __len__(self):
        return self._size if self.owner is not None else len(self.data)

    def find(self, value, start=0):
        return self.data.find(value,start)

    def copy(self, start=0, end=None):
        size=len(self)
        end=size if end is None else end
        check(0<=start<=end<=size)
        if self.owner is None:return bytes(self.data[start:end])
        with memoryview(self.data) as backing:
            with backing[start:end] as view:
                return self.owner.copy_bytes(view)

    def discard_prefix(self, count):
        check(type(count) is int and 0<=count<=len(self))
        if not count:return
        del self.data[:count]
        if self.owner is not None:
            self._size-=count
            # Deletion can shrink CPython's backing. Keep the original charge
            # until close, but observe the new capacity before later growth.
            self._capacity=max(0,self.data.__alloc__()-1)
        self.budget.used["bytes"]-=count

    def extend(self, chunk):
        if self.owner is None:
            self.budget.charge("bytes",len(chunk))
            self.data.extend(chunk)
            return
        check(not self._closed)
        n=len(chunk)
        check(n<=self.remaining)
        if not n:return
        required=self._size+n
        if required>self._capacity:
            # Geometric growth is an implementation preference only. When
            # the larger buffer cannot fit, use the exact required capacity.
            candidate=min(self.budget.limits["bytes"],max(required,2*self._capacity))
            self.owner.collect_copies()
            if candidate+1>self.owner.policy["managed_live_bytes"]-self.owner.live:
                candidate=required
            self.owner.reserve_managed(candidate+1)
            try:
                replacement=bytearray(candidate)
                check(replacement.__alloc__()==candidate+1)
                if self._size:
                    replacement[:self._size]=memoryview(self.data)[:self._size]
            except BaseException:
                if "replacement" in locals():del replacement
                self.owner.release_managed(candidate+1)
                raise
            old=self.data
            old_charge=self._charge
            self.data=replacement
            self._capacity=candidate;self._charge=candidate+1
            if old_charge:self.owner.retire_backing(old,old_charge)
            del replacement,old
            self.owner.collect_copies()
        self.data[self._size:required]=chunk
        self._size=required
        self.budget.charge("bytes",n)

    def finish(self):
        if self.owner is None:return bytes(self.data)
        check(not self._closed)
        try:
            # Release both borrowed views even when reserve_managed raises:
            # an exception traceback may retain the argument object.
            with memoryview(self.data) as backing:
                with backing[:self._size] as view:
                    return self.owner.copy_bytes(view)
        finally:self.close()

    def close(self):
        if self.owner is None or self._closed:return
        # The managed sink never exports a persistent memoryview; only
        # short-lived internal views are used for synchronous copies.
        self._closed=True
        old=self.data
        self.data=None
        charge=self._charge
        self._charge=self._capacity=0
        if charge:self.owner.retire_backing(old,charge)
        del old
        self.owner.collect_copies()

    def __del__(self):
        if getattr(self,"owner",None) is not None:
            self.close()

    def writable(self):
        return True

    def write(self, chunk):
        self.extend(chunk)
        return len(chunk)

    def tell(self):
        return len(self)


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
    base={"version","step_limits","codec_input_bytes_total",
          "codec_output_bytes_total","managed_live_bytes","runtime_memory"}
    check(set(policy) in (base,base|{"r2_capacity"}))
    check(type(policy["version"]) is int and policy["version"]==1)
    if "r2_capacity" in policy:
        capacity=policy["r2_capacity"]
        check(type(capacity) is dict and set(capacity)=={"fields","layers","ratio_max"})
        for key in capacity:_resource_integer(capacity[key],positive=True)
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
    def __init__(self, policy, quota=None, checkpoint=None, *, admitted_envelope=None):
        super().__init__(dict(quota or {})|{k:policy[k] for k in
            ("codec_input_bytes_total","codec_output_bytes_total")})
        self.policy=policy
        self.checkpoint=checkpoint
        self.live=0
        self.peak=0
        self.managed_verified=False
        # A trusted Host admission binds the whole worker lifetime to an
        # independently checked native envelope. This is not a native
        # allocation measurement; the Host must reconcile its own evidence.
        self.admitted_envelope=admitted_envelope
        self.envelope_paths=set()
        self.sinks=weakref.WeakSet()
        # The arena holds a reference until all external owners are gone.
        # This permits actual deallocation before releasing its reservation.
        self.copies=[]
        self.unverified_paths=set()
        self.closed=False
        self.step=None
        self.stage_records=[]
        self.active_stage=None

    def activate(self):
        check(not self.closed)
        return _active_r2.set(self)

    def deactivate(self,token):
        _active_r2.reset(token)

    def note_unverified(self,path):
        self.unverified_paths.add(path)

    def collect_copies(self):
        # Only the arena owns the remaining ref (plus getrefcount's temporary).
        # Aliases, memoryviews and surviving requests keep the charge alive.
        retained=[]
        for entry in self.copies:
            if sys.getrefcount(entry[0])==2:
                n=entry[1]
                entry[0]=None
                self.release_managed(n)
            else:retained.append(entry)
        self.copies=retained

    def retire_backing(self,value,charge):
        # The charge was already reserved before allocation. Transfer it
        # without refunding while a memoryview or other alias still exists.
        self.copies.append([value,charge,"retired managed mutable backing"])

    def observe_returned(self,value,origin):
        """Retain measured backing returned by an opaque/native boundary.

        A returned library backing is borrowed inside the admitted process
        envelope, not a Core-created copy. Core-created backings remain
        charged independently; do not charge a second alias. Without the
        trusted admission, keep the historical conservative unverified path.
        """
        check(type(value) is bytes)
        if not value:return value
        if any(entry[0] is value for entry in self.copies):return value
        if self.admitted_envelope is not None:
            self.envelope_paths.add(origin)
            return value
        self.note_unverified(origin+" returned allocation before Core ownership")
        self.collect_copies()
        self.reserve_managed(len(value)+1)
        self.copies.append([value,len(value)+1,origin])
        return value

    def begin_step(self,index,step):
        check(type(index) is int and index>=0 and type(step) is str)
        self.step=(index,step)

    def start_stage(self,direction,index,code,n):
        check(self.active_stage is None)
        self.stage_input(n)
        row=dict(dispatch_index=self.step[0] if self.step else None,
                 step_id=self.step[1] if self.step else None,
                 direction=direction,stage_index=index,codec=code,
                 input_bytes=n,output_bytes=0,outcome="incomplete")
        self.stage_records.append(row)
        self.active_stage=row

    def end_stage(self,success):
        check(self.active_stage is not None)
        self.active_stage["outcome"]="complete" if success else "failed"
        self.active_stage=None

    def copy_bytes(self,view):
        self.collect_copies()
        n=len(view)
        if not n:return b""
        self.reserve_managed(n+1)
        try:
            value=bytes(view)
            check(len(value)==n)
        except BaseException:
            if "value" in locals():del value
            self.release_managed(n+1)
            raise
        self.copies.append([value,n+1,"managed finish copy"])
        return value

    def join_bytes(self,chunks):
        if not chunks:return b""
        if len(chunks)==1:return chunks[0]
        self.collect_copies()
        n=sum(map(len,chunks))
        if not n:return b""
        self.reserve_managed(n+1)
        try:
            value=b"".join(chunks)
            check(len(value)==n)
        except BaseException:
            if "value" in locals():del value
            self.release_managed(n+1)
            raise
        self.copies.append([value,n+1,"managed join copy"])
        return value

    def close_managed(self):
        # Closing the flow is not permission to pretend outstanding aliases
        # were freed. Incomplete evidence must continue to deny settlement.
        for sink in list(self.sinks):sink.close()
        self.collect_copies()
        if self.copies:
            # HTTPX Response/stream/request may be an unreachable reference
            # cycle after transport close. Reclaim actual garbage rather than
            # refunding its backing early. Reachable aliases remain charged.
            # Actual R2 worker runs inside the existing native watchdog.
            import gc
            gc.collect()
            self.collect_copies()
        self.closed=True
        # No Core-owned backing can disappear from its reservation merely
        # because a consumer still holds it. Borrowed native objects are
        # covered by the same live process envelope until native cleanup.
        self.managed_verified=(self.admitted_envelope is not None and
                               self.live==0 and not self.copies and
                               not self.unverified_paths)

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
        if self.active_stage is not None:self.active_stage["output_bytes"]+=n
        check(self.used[key]<=self.limits[key])

    def stage_remaining(self,ceiling):
        return self.remaining("codec_output_bytes_total",ceiling)

    def reserve_managed(self,n):
        # Only for a known backing allocation/ownership schedule. A caller
        # must account actual backing capacity and copies, not just len().
        _resource_integer(n)
        if self.checkpoint:self.checkpoint()
        check(not self.closed)
        check(self.live+n<=self.policy["managed_live_bytes"])
        self.live+=n
        self.peak=max(self.peak,self.live)

    def release_managed(self,n):
        _resource_integer(n)
        check(n<=self.live)
        self.live-=n

    def receipt(self,run,contract,*,outcome="unknown"):
        return dict(version=1,run=run,contract=contract,outcome=outcome,
                    stage_records=[dict(row) for row in self.stage_records],
                    policy_sha256=resource_policy_digest(self.policy),
                    codec_input_bytes_total=self.used.get("codec_input_bytes_total",0),
                    codec_output_bytes_total=self.used.get("codec_output_bytes_total",0),
                    managed_live_bytes=self.live,managed_peak_bytes=self.peak,
                    managed_verified=self.managed_verified,
                    managed_observed_scope="CPython owned sinks and explicit immutable copies; backing bytes including terminator",
                    native_envelope_paths=sorted(self.envelope_paths),
                    native_admission=self.admitted_envelope,
                    managed_unverified_paths=sorted(self.unverified_paths),
                    managed_open_copy_count=len(self.copies),
                    managed_open_backings=[dict(origin=entry[2],bytes=entry[1]) for entry in self.copies],
                    evidence_complete=(self.closed and self.managed_verified and
                                       self.active_stage is None and
                                       all(row["outcome"]=="complete" for row in self.stage_records) and
                                       outcome in ("ok","not_found","partial")))
