"""Draft 2020-12 validation in the existing R2 native worker envelope.

The Host's structural preflight does not execute instance expressions. The
admitted worker validates before dispatch and the native verifier independently
checks static request bytes. Registry contents are scoped to one approved rule.
"""
from contextvars import ContextVar
from contextlib import contextmanager
from urllib.parse import urldefrag, urljoin, unquote
import re
from jsonschema import Draft202012Validator, validators, exceptions
from referencing import Registry, Resource, exceptions as ref_errors
from referencing.jsonschema import DRAFT202012
from .read_resources import _active_r2

_scope = ContextVar('r2_schema_scope', default=None)
DIALECT = 'https://json-schema.org/draft/2020-12/schema'
MAPS = ('$defs', 'definitions', 'properties', 'patternProperties', 'dependentSchemas')
ARRAYS = ('allOf', 'anyOf', 'oneOf', 'prefixItems')
def _error(code):
    from .source import SourceError
    return SourceError(code)


SINGLES = ('items', 'contains', 'not', 'if', 'then', 'else', 'additionalProperties',
           'propertyNames', 'unevaluatedItems', 'unevaluatedProperties', 'contentSchema')


def active():
    return _scope.get() is not None


def guarded():
    budget = _active_r2.get()
    return budget is not None and budget.admitted_envelope is not None and not budget.closed


@contextmanager
def scope(rule):
    resources = rule.get('schema_resources', {})
    if 'resource_policy_v1' not in rule:
        if 'schema_resources' in rule:
            raise _error('schema_unsupported')
        yield
        return
    if type(resources) is not dict or any(type(uri) is not str or not uri or '#' in uri
                                           for uri in resources):
        raise _error('schema_invalid')
    token = _scope.set(resources)
    try:
        yield
    finally:
        _scope.reset(token)


def checkpoint():
    budget = _active_r2.get()
    if budget is not None and budget.checkpoint is not None:
        budget.checkpoint()


def _depth(value, depth):
    checkpoint()
    if depth < 0:
        raise _error('schema_invalid')
    if type(value) is dict:
        for item in value.values():
            _depth(item, depth - 1)
    elif type(value) is list:
        for item in value:
            _depth(item, depth - 1)


def _locations(schema, path=()):
    checkpoint()
    if type(schema) not in (dict, bool):
        raise _error('schema_invalid')
    yield path, schema
    if type(schema) is bool:
        return
    if schema.get('$schema', DIALECT) != DIALECT or any(k in schema for k in ('$recursiveRef', '$recursiveAnchor')):
        raise _error('schema_unsupported')
    for key in MAPS:
        if key in schema:
            if type(schema[key]) is not dict:
                raise _error('schema_invalid')
            for name, child in schema[key].items():
                yield from _locations(child, path + (key, name))
    for key in ARRAYS:
        if key in schema:
            if type(schema[key]) is not list:
                raise _error('schema_invalid')
            for i, child in enumerate(schema[key]):
                yield from _locations(child, path + (key, str(i)))
    for key in SINGLES:
        if key in schema:
            yield from _locations(schema[key], path + (key,))


def _checked(validator, value, instance, schema, *, implementation):
    checkpoint()
    for error in implementation(validator, value, instance, schema) or ():
        checkpoint()
        yield error
    checkpoint()


from functools import partial
GuardedValidator = validators.extend(Draft202012Validator, {
    name: partial(_checked, implementation=implementation)
    for name, implementation in Draft202012Validator.VALIDATORS.items()
})

# jsonschema.evolve normally selects the registered class again when an
# explicit $schema appears. All dialect declarations were verified as 2020-12;
# preserve the checkpoint-enabled class and dynamic resolver when evolving.
def _evolve(self, **changes):
    import attrs
    return attrs.evolve(self, **changes)

GuardedValidator.evolve = _evolve


def _registry(schema, depth):
    resources = _scope.get() or {}
    entries = [('', schema), *resources.items()]
    registry = Registry()
    seen_ids, seen_anchors, pending = {}, set(), []
    for uri, root in entries:
        _depth(root, depth)
        if uri in seen_ids and seen_ids[uri] is not root:
            raise _error('schema_invalid')
        seen_ids[uri] = root
        locations = dict(_locations(root))
        base_by_path = {}
        for path, node in locations.items():
            parent = path[:-1]
            while parent not in base_by_path and parent:
                parent = parent[:-1]
            base = base_by_path.get(parent, uri) if path else uri
            if type(node) is dict:
                if '$id' in node:
                    if type(node['$id']) is not str or '#' in node['$id']:
                        raise _error('schema_invalid')
                    base = urljoin(base, node['$id'])
                if not path or '$id' in node:
                    if base in seen_ids and seen_ids[base] is not node:
                        raise _error('schema_invalid')
                    seen_ids[base] = node
                for keyword in ('$anchor', '$dynamicAnchor'):
                    if keyword in node:
                        anchor = node[keyword]
                        if type(anchor) is not str or (base, anchor) in seen_anchors:
                            raise _error('schema_invalid')
                        seen_anchors.add((base, anchor))
                for keyword in ('$ref', '$dynamicRef'):
                    if keyword in node:
                        pending.append((base, node[keyword]))
            base_by_path[path] = base
        try:
            checkpoint()
            Draft202012Validator.check_schema(root)
            checkpoint()
        except (exceptions.SchemaError, re.error, TypeError, RecursionError):
            raise _error('schema_invalid') from None
        registry = registry.with_resource(uri, Resource(root, DRAFT202012))
    registry = registry.crawl()
    for base, ref in pending:
        checkpoint()
        if type(ref) is not str or re.search(r'%(?![0-9a-fA-F]{2})', ref):
            raise _error('schema_invalid')
        uri, fragment = urldefrag(urljoin(base, ref)) if not ref.startswith('#') else (base, ref[1:])
        try:
            if fragment.startswith('/') or unquote(fragment).startswith('/'):
                fragment = unquote(fragment, errors='strict')
                parts = fragment[1:].split('/')
                if any(re.search(r'~(?![01])', part) for part in parts):
                    raise _error('schema_reference_unavailable')
                path = tuple(p.replace('~1','/').replace('~0','~') for p in parts)
                target = registry[uri].contents
                if not any(loc == path for loc, _ in _locations(target)):
                    raise _error('schema_reference_unavailable')
            registry.resolver(base).lookup(ref)
        except (KeyError, ref_errors.Unresolvable, ValueError):
            raise _error('schema_reference_unavailable') from None
    return registry


def validate_schema(schema, depth):
    _depth(schema, depth)
    # The unguarded Host only checks the finite shape; all meta-schema and
    # reference validation is repeated inside the admitted worker before use.
    if not guarded():
        for _ in _locations(schema):
            pass
        return
    _registry(schema, depth)


def _has_pattern(schema):
    return any(type(node) is dict and ('pattern' in node or 'patternProperties' in node)
               for _, node in _locations(schema))


def _plain(value):
    # Only internally materialized JSON values (and exact JSON decimals) may
    # cross the private subprocess pipe; never unpickle bytes from a source.
    from decimal import Decimal
    if type(value) in (str, int, float, bool, type(None), Decimal):
        return
    if type(value) is list:
        for item in value:
            checkpoint()
            _plain(item)
        return
    if type(value) is dict and all(type(k) is str for k in value):
        for item in value.values():
            checkpoint()
            _plain(item)
        return
    raise _error('schema_evaluation_unsupported')


def _isolated(root, target, resources, depth, instance):
    """The subprocess inherits the existing native Job/cgroup. Its parent
    polls the actual R2 checkpoint and reaps it on cancellation or deadline.
    The Host's outer watchdog still terminates the whole native tree if lost.
    No independent capacity or timeout is introduced.
    """
    import json, pickle, subprocess, sys
    data = (root, target, resources, instance)
    for value in data:
        _plain(value)
    checkpoint()
    payload = pickle.dumps((data, depth), protocol=pickle.HIGHEST_PROTOCOL)
    proc = subprocess.Popen([sys.executable, '-I', '-B', '-m', __name__],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        first = True
        while True:
            checkpoint()
            try:
                output, _ = proc.communicate(payload if first else None, timeout=.025)
                break
            except subprocess.TimeoutExpired:
                first = False
        checkpoint()
        if proc.returncode != 0:
            raise _error('schema_evaluation_unsupported')
        result = json.loads(output)
        if type(result) is not dict or set(result) not in ({'valid'}, {'error'}):
            raise _error('schema_evaluation_unsupported')
        if 'error' in result:
            if result['error'] not in ('schema_invalid','schema_reference_unavailable','schema_unsupported','schema_evaluation_unsupported'):
                raise _error('schema_evaluation_unsupported')
            raise _error(result['error'])
        if type(result['valid']) is not bool:
            raise _error('schema_evaluation_unsupported')
        return result['valid']
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.communicate()


class Validator:
    def __init__(self, validator, root, depth, resources, target=None):
        self.validator = validator
        self.root, self.depth, self.resources, self.target = root, depth, resources, target
        self.patterns = _has_pattern(root) or any(_has_pattern(s) for s in resources.values())

    def evolve(self, **changes):
        # Enter the actual child resource (including relative $id) when
        # callers validate mapped property values independently of the root.
        if 'schema' in changes and '_resolver' not in changes:
            changes['_resolver'] = self.validator._resolver.in_subresource(
                DRAFT202012.create_resource(changes['schema']))
        return Validator(self.validator.evolve(**changes), self.root, self.depth,
                         self.resources, changes.get('schema', self.target))

    def is_valid(self, instance):
        if not guarded():
            raise _error('resource_runtime_unverified')
        checkpoint()
        if self.patterns:
            return _isolated(self.root, self.target, self.resources, self.depth, instance)
        try:
            result = self.validator.is_valid(instance)
        except (exceptions._WrappedReferencingError, ref_errors.Unresolvable):
            raise _error('schema_reference_unavailable') from None
        except (RecursionError, re.error):
            raise _error('schema_evaluation_unsupported') from None
        checkpoint()
        return result


def validator(schema, depth):
    if not guarded():
        raise _error('resource_runtime_unverified')
    registry = _registry(schema, depth)
    return Validator(GuardedValidator(schema, registry=registry), schema, depth, _scope.get() or {})


def _child():
    import json, pickle, sys
    from .source import SourceError
    try:
        ((root, target, resources, instance), depth) = pickle.load(sys.stdin.buffer)
        with scope({'resource_policy_v1': {}, 'schema_resources': resources}):
            registry = _registry(root, depth)
            v = GuardedValidator(root, registry=registry)
            if target is not None:
                v = v.evolve(schema=target, _resolver=v._resolver.in_subresource(DRAFT202012.create_resource(target)))
            result = {'valid': v.is_valid(instance)}
    except SourceError as exc:
        result = {'error': exc.code}
    except (exceptions._WrappedReferencingError, ref_errors.Unresolvable):
        result = {'error': 'schema_reference_unavailable'}
    except (RecursionError, re.error):
        result = {'error': 'schema_evaluation_unsupported'}
    sys.stdout.write(json.dumps(result))


if __name__ == '__main__':
    _child()
