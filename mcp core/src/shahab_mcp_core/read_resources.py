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
