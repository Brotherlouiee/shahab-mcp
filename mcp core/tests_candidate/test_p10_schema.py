"""P10 target vectors; literal expected results independent of product validator.

The local budget fixture verifies semantics and checkpoints only, not a native
admission. Native Host settlement is exercised separately by GatedR2.
"""
import unittest
from unittest.mock import patch
from shahab_mcp_core import read_schema as schema
from shahab_mcp_core.read_fields import schema_validator, validate_schema
from shahab_mcp_core.read_resources import R2Budget
from shahab_mcp_core.source import SourceError


class Schema(unittest.TestCase):
    def setUp(self):
        self.rule = {'resource_policy_v1': {}, 'schema_resources': {'https://schema.invalid/text': {'type': 'string', 'pattern': '^[A-Z]+$'}}}
        self.budget = R2Budget({'codec_input_bytes_total': 0, 'codec_output_bytes_total': 0}, admitted_envelope={})
        self.token = self.budget.activate()
        self.context = schema.scope(self.rule)
        self.context.__enter__()
        self.addCleanup(self.budget.deactivate, self.token)
        self.addCleanup(self.context.__exit__, None, None, None)

    def assert_vectors(self, spec, positive, negative):
        validate_schema(spec, 12)
        v = schema_validator(spec)
        for instance in positive:
            self.assertTrue(v.is_valid(instance), instance)
        for instance in negative:
            self.assertFalse(v.is_valid(instance), instance)

    def test_patterns_and_registry(self):
        spec = {'$schema': schema.DIALECT, 'type': 'object', 'properties': {'q': {'$ref': 'https://schema.invalid/text'}},
                'patternProperties': {'^x': {'type': 'integer'}}, 'additionalProperties': False, 'required': ['q']}
        with patch('socket.socket.connect', side_effect=AssertionError('network')):
            self.assert_vectors(spec, [{'q':'ABC','x1':3}, {'q':'A'}], [{'q':'abc'}, {'q':'A','x1':'3'}, {'q':'A','y':1}])
        self.assertTrue(schema_validator(spec).evolve(schema=spec['properties']['q']).is_valid('ABC'))

    def test_ecmascript_differences_and_unsupported(self):
        # Independent literal expectations also checked against ECMAScript RegExp.
        for pattern, positive, negative in (
            ('^a$', ['a'], ['a\n']), (r'^\d+$', ['12'], ['۱۲']),
            (r'^\s$', ['\ufeff'], ['\x85']), ('^.$', ['a'], ['\r', '\u2028']),
        ):
            with self.subTest(pattern=pattern):
                self.assert_vectors({'pattern':pattern}, positive, negative)
        self.assert_vectors({'patternProperties': {'^a$':True, '^b$':True}, 'additionalProperties':False},
                            [{'a':1,'b':2}], [{'a\n':1}])
        for pattern in (r'\p{Letter}', r'(a)\1', '(?i)a'):
            with self.assertRaises(SourceError) as raised:
                schema_validator({'pattern':pattern})
            self.assertEqual(raised.exception.code, 'schema_unsupported')

    def test_nested_resource_anchor_and_recursive(self):
        spec = {'$id':'https://schema.invalid/root', '$defs': {'node': {'$id':'node', '$anchor':'start', 'type':'object',
                'properties': {'next':{'$ref':'#start'}}}}, '$ref':'node#start'}
        self.assert_vectors(spec, [{}, {'next':{'next':{}}}], [{'next':1}])

    def test_dynamic_scope(self):
        # The outer dynamic anchor tightens recursive children: only objects
        # with an integer value are valid at every node.
        spec = {'$id':'https://schema.invalid/strict', '$dynamicAnchor':'node', '$ref':'tree',
                'properties':{'value':{'type':'integer'}}, 'required':['value'],
                '$defs':{'tree':{'$id':'tree','$dynamicAnchor':'node','type':'object',
                                'properties':{'child':{'$dynamicRef':'#node'}}}}}
        self.assert_vectors(spec, [{'value':1,'child':{'value':2}}], [{'value':1,'child':{}}, {'value':'1'}])

    def test_missing_and_non_schema_reference(self):
        for ref in ('https://unavailable.invalid/x', 'file:///unavailable', '#/const', '#/$defs/missing'):
            with self.subTest(ref=ref), patch('socket.socket.connect', side_effect=AssertionError('network')):
                with self.assertRaises(SourceError) as raised:
                    schema_validator({'$ref':ref,'const':True})
                self.assertEqual(raised.exception.code, 'schema_reference_unavailable')
        self.assertTrue(schema_validator({'type':'integer'}).is_valid(1))

    def test_cancellation_checkpoint(self):
        v = schema_validator({'type':'array','items':{'type':'integer'}})
        ticks = []
        def stop():
            ticks.append(1)
            if len(ticks) == 4:
                raise SourceError('cancelled')
        self.budget.checkpoint = stop
        with self.assertRaises(SourceError) as raised:
            v.is_valid([1, 2, 3])
        self.assertEqual(raised.exception.code,'cancelled')
        self.assertEqual(len(ticks),4)

    def test_repeated_dag_and_wide_arrays(self):
        # A finite, shallow DAG induces repeated evaluations rather than deep
        # syntax. These fixture sizes are examples, not resource policy limits.
        spec = {'$defs': {'leaf': {'type': 'integer'},
                          'branch': {'allOf': [{'$ref': '#/$defs/leaf'} for _ in range(8)]}},
                'type': 'array', 'items': {'allOf': [{'$ref': '#/$defs/branch'} for _ in range(8)]}}
        with schema.scope({'resource_policy_v1': {}}):
            v = schema_validator(spec)
            seen = []
            self.budget.checkpoint = lambda: seen.append(True)
            self.assertTrue(v.is_valid(list(range(64))))
            self.assertFalse(v.is_valid([0, 'not an integer']))
            self.assertTrue(seen)
            def cancel():
                if len(seen) > 10:
                    raise SourceError('cancelled')
                seen.append(True)
            seen.clear()
            self.budget.checkpoint = cancel
            with self.assertRaises(SourceError) as raised:
                v.is_valid(list(range(64)))
            self.assertEqual(raised.exception.code, 'cancelled')
            self.budget.checkpoint = None
            self.assertTrue(v.is_valid([0]))
            self.assert_vectors({'type':'array','uniqueItems':True}, [list(range(64))], [[1,1]])

    def test_regex_process_is_reaped_on_cancel(self):
        import subprocess
        original = subprocess.Popen
        started = []
        v = schema_validator({'pattern':'(a+)+$'})
        def launch(*args, **kwargs):
            child = original(*args, **kwargs)
            started.append(child)
            return child
        def stop():
            if started:
                raise SourceError('cancelled')
        self.budget.checkpoint = stop
        with patch('subprocess.Popen', side_effect=launch):
            with self.assertRaises(SourceError) as raised:
                v.is_valid('a' * 40 + '!')
        self.assertEqual(raised.exception.code, 'cancelled')
        self.assertEqual(len(started), 1)
        self.assertIsNotNone(started[0].poll())

    def test_unguarded_host_never_evaluates_regex(self):
        from shahab_mcp_core.read_resources import _active_r2
        mask = _active_r2.set(None)
        try:
            validate_schema({'pattern':'(a+)+$'},12)
            with self.assertRaises(SourceError) as raised:
                schema_validator({'pattern':'(a+)+$'})
            self.assertEqual(raised.exception.code,'resource_runtime_unverified')
        finally:
            _active_r2.reset(mask)
