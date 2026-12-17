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
