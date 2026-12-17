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

    def write(self, chunk):
        self.extend(chunk)
        return len(chunk)

    def tell(self):
        return len(self.data)


def encoded_text(parts, encoding, limit):
    """Encode in bounded chunks, preserving stateful charset output.

    The UTF-7 fallback preserves one-shot run grouping; its scratch memory
    is not a process-memory bound.
    """
    import codecs
    sink = BoundedBytes(limit)
    if encoding == "utf-7":
        retained = []
        count = 0
        for part in parts:
            count += len(part)
            check(count <= limit)
            retained.append(part)
        sink.extend("".join(retained).encode(encoding))
        return sink.finish()
    encoder = codecs.getincrementalencoder(encoding)("strict")
    for part in parts:
        for start in range(0, len(part), 256):
            sink.extend(encoder.encode(part[start:start+256], final=False))
    sink.extend(encoder.encode("", final=True))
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
