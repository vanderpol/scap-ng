"""Capability-specific native Object selector contract checks for issue #14."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from jsonschema import Draft202012Validator
import yaml

PROJECT = Path(__file__).resolve().parents[1]
SCHEMA = PROJECT / 'schema'
sys.path.insert(0, str(PROJECT / 'tests'))
from test_draft202012_and_examples import UniqueYaml, load, schema_registry  # noqa: E402


class NativeSelectorContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = schema_registry()
        cls.validator = Draft202012Validator(load(SCHEMA / 'assessment.schema.json'),
                                             registry=cls.registry)
        cls.windows = yaml.load(
            (PROJECT / 'examples/windows-server-2025-lock-screen.assessment.yaml').read_text(),
            Loader=UniqueYaml)
        cls.linux = yaml.load(
            (PROJECT / 'examples/linux-home-nosuid.assessment.yaml').read_text(),
            Loader=UniqueYaml)

    def assert_valid(self, document):
        self.assertEqual(list(self.validator.iter_errors(document)), [])

    def assert_invalid(self, document):
        self.assertTrue(list(self.validator.iter_errors(document)))

    @staticmethod
    def object_for(document, test_id):
        return document['assessment']['tests'][test_id]['object']

    def test_reviewed_positive_operator_and_value_forms_validate(self):
        windows = deepcopy(self.windows)
        obj = self.object_for(windows, 'verifies-prevent-enabling-screen-slide-show-is-set-enabled-test')
        obj['hive'] = {'equals': ['local_machine', 'users'], 'value_match': 'every'}
        obj['key'] = {'case_insensitive_equals': 'SOFTWARE\\Policies\\Microsoft\\Windows\\Personalization'}
        obj['name'] = {'matches_regex': 'NoLockScreen.*'}
        self.assert_valid(windows)

        nullable = deepcopy(self.windows)
        nullable_obj = self.object_for(nullable, 'verifies-prevent-enabling-screen-slide-show-is-set-enabled-test')
        nullable_obj['key'] = None
        nullable_obj['name'] = None
        self.assert_valid(nullable)

        linux = deepcopy(self.linux)
        obj = self.object_for(linux, 'home-is-mounted-with-the-nosuid-option-test')
        obj['mount_point'] = {'case_insensitive_not_equal': '/tmp'}
        self.assert_valid(linux)

    def test_registry_hierarchy_traversal_is_generated_and_depth_bounded(self):
        # Valid source downward recursion must not be rejected by the
        # capability-specific additionalProperties gate. This does not claim
        # runtime or unsupported upward recursion equivalence.
        from tools.generate_native_selector_schema import build

        generated = load(SCHEMA / 'native-selector.schema.json')
        generated_from_contracts, _, _ = build()
        props = generated['$defs']['windows_registry_object']['oneOf'][1]['properties']
        self.assertEqual(props['traversal'], {
            '$ref': 'capability-common.schema.json#/$defs/hierarchy_traversal'})
        self.assertEqual(
            generated_from_contracts['$defs']['windows_registry_object'],
            generated['$defs']['windows_registry_object'])

        test_id = 'verifies-prevent-enabling-screen-slide-show-is-set-enabled-test'
        for depth in (0, 2, 'unlimited'):
            with self.subTest(valid_depth=depth):
                document = deepcopy(self.windows)
                self.object_for(document, test_id)['traversal'] = {'max_depth': depth}
                self.assert_valid(document)

        for traversal in (
                {}, {'max_depth': -1}, {'max_depth': True},
                {'max_depth': '1'}, {'max_depth': None},
                {'max_depth': 'up'}, {'max_depth': 1, 'recurse_direction': 'up'}):
            with self.subTest(invalid_traversal=traversal):
                document = deepcopy(self.windows)
                self.object_for(document, test_id)['traversal'] = traversal
                self.assert_invalid(document)

        # Registry, NTUSER and effective-rights all use the same reviewed
        # downward hierarchy contract; unrelated capabilities remain closed.
        for capability in ('windows_ntuser', 'windows_regkeyeffectiverights'):
            self.assertEqual(
                generated['$defs'][capability + '_object']['oneOf'][1]['properties']['traversal'],
                {'$ref': 'capability-common.schema.json#/$defs/hierarchy_traversal'},
            )
        self.assertNotIn('traversal', generated['$defs']['windows_service_object']['oneOf'][1]['properties'])

    def test_hierarchy_traversal_rejects_pattern_keys(self):
        for capability, key in (
                ('windows.ntuser', 'key'),
                ('windows.regkeyeffectiverights', 'key')):
            with self.subTest(capability=capability):
                valid = self.batch_document(capability, {
                    key: {'equals': 'Software\\Example'},
                    'traversal': {'max_depth': 2},
                })
                self.assert_valid(valid)
                no_traversal = deepcopy(valid)
                no_traversal_object = no_traversal['assessment']['tests'][next(iter(no_traversal['assessment']['tests']))]['object']
                no_traversal_object.pop('traversal')
                no_traversal_object[key] = {'matches_regex': '^Software'}
                self.assert_valid(no_traversal)
                for operator in ('not_equal', 'case_insensitive_equals',
                                 'case_insensitive_not_equal', 'matches_regex'):
                    invalid = deepcopy(valid)
                    invalid['assessment']['tests'][next(iter(invalid['assessment']['tests']))]['object'][key] = {
                        operator: 'Software\\Example'
                    }
                    self.assert_invalid(invalid)

    def test_registry_hive_rejects_generic_operator_leak(self):
        for predicate in (
            {'float_greater_than': 'local_machine'},
            {'pattern_match': 'local_machine'},
            {'equals': 'invalid_hive'},
            {'equals': ['local_machine', 'invalid_hive']},
            {'equals': 1},
            {'equals': 'local_machine', 'not_equal': 'users'},
        ):
            with self.subTest(predicate=predicate):
                document = deepcopy(self.windows)
                self.object_for(document, 'verifies-prevent-enabling-screen-slide-show-is-set-enabled-test')['hive'] = predicate
                self.assert_invalid(document)

    def test_reviewed_string_selector_value_and_unknown_key_boundaries(self):
        for field, predicate in (
            ('key', {'equals': 42}),
            ('name', {'matches_regex': ['not', 'a', 'scalar']}),
            ('name', {'equals': {'unexpected': 'object'}}),
        ):
            with self.subTest(field=field, predicate=predicate):
                document = deepcopy(self.windows)
                self.object_for(document, 'verifies-prevent-enabling-screen-slide-show-is-set-enabled-test')[field] = predicate
                self.assert_invalid(document)

        document = deepcopy(self.windows)
        self.object_for(document, 'verifies-prevent-enabling-screen-slide-show-is-set-enabled-test')['unsupported_selector'] = {'equals': 'x'}
        self.assert_invalid(document)

    def test_partition_selector_has_the_same_explicit_native_boundary(self):
        for predicate in (
            {'float_greater_than': '/home'},
            {'pattern_match': '/home'},
            {'matches_regex': 5},
        ):
            with self.subTest(predicate=predicate):
                document = deepcopy(self.linux)
                self.object_for(document, 'home-is-mounted-with-the-nosuid-option-test')['mount_point'] = predicate
                self.assert_invalid(document)

    def batch_document(self, capability, obj):
        document = deepcopy(self.windows)
        test = next(iter(document['assessment']['tests'].values()))
        test['capability'] = capability
        test['object'] = obj
        return document

    def test_filesystem_and_windows_batch_positive_negative_boundary_contracts(self):
        batch = {
            'unix.file': {
                'selectors': ('filepath', 'path', 'filename'),
                'nullable': {'filename'},
                'enum': {},
            },
            'windows.file': {
                'selectors': ('filepath', 'path', 'filename'),
                'nullable': {'filename'},
                'enum': {},
            },
            'windows.fileeffectiverights': {
                'selectors': ('filepath', 'path', 'filename', 'trustee_sid'),
                'nullable': {'filename'},
                'enum': {},
            },
            'windows.ntuser': {
                'selectors': ('key', 'name'),
                'nullable': {'name'},
                'enum': {},
            },
            'windows.regkeyeffectiverights': {
                'selectors': ('hive', 'key', 'trustee_sid'),
                'nullable': {'key'},
                'enum': {'hive': 'local_machine'},
            },
        }
        native_ops = ('equals', 'not_equal', 'case_insensitive_equals',
                      'case_insensitive_not_equal', 'matches_regex')
        for capability, spec in batch.items():
            with self.subTest(capability=capability):
                for field in spec['selectors']:
                    operators = ('equals',) if field in spec['enum'] else native_ops
                    for operator in operators:
                        value = spec['enum'].get(field, 'C:/Policy\\item')
                        self.assert_valid(self.batch_document(capability, {
                            field: {operator: value}
                        }))

                    if field in spec['nullable']:
                        self.assert_valid(self.batch_document(capability, {field: None}))
                    else:
                        self.assert_invalid(self.batch_document(capability, {field: None}))

                    for predicate in (
                        {'equals': 7},
                        {'equals': []},
                        {'greater_than': 'C:/Policy'},
                        {'pattern_match': 'C:/Policy'},
                    ):
                        with self.subTest(field=field, predicate=predicate):
                            self.assert_invalid(self.batch_document(capability, {field: predicate}))

                self.assert_invalid(self.batch_document(
                    capability, {'unsupported_selector': {'equals': 'x'}}))

    def test_batch_preserves_variables_lists_and_native_regex_spelling(self):
        for capability, field in (
            ('unix.file', 'filepath'),
            ('windows.file', 'path'),
            ('windows.fileeffectiverights', 'trustee_sid'),
            ('windows.ntuser', 'key'),
            ('windows.regkeyeffectiverights', 'key'),
            ('windows.service', 'service_name'),
            ('unix.shadow', 'username'),
            ('linux.systemdunitproperty', 'property'),
        ):
            with self.subTest(capability=capability, field=field):
                self.assert_valid(self.batch_document(capability, {
                    field: {'value_match': 'every', 'matches_regex': {'variable': 'selector-values-variable'}}
                }))
                self.assert_valid(self.batch_document(capability, {
                    field: {'value_match': 'every', 'equals': ['one', 'two']}
                }))

    def test_next_high_usage_string_batch_positive_negative_boundaries(self):
        batch = {
            'windows.service': ('service_name',),
            'unix.shadow': ('username',),
            'unix.password': ('username',),
            'unix.interface': ('name',),
            'linux.dpkginfo': ('name',),
            'linux.selinuxboolean': ('name',),
            'linux.systemdunitdependency': ('unit',),
            'linux.systemdunitproperty': ('unit', 'property'),
        }
        native_ops = ('equals', 'not_equal', 'case_insensitive_equals',
                      'case_insensitive_not_equal', 'matches_regex')
        for capability, fields in batch.items():
            with self.subTest(capability=capability):
                for field in fields:
                    for operator in native_ops:
                        self.assert_valid(self.batch_document(capability, {
                            field: {operator: 'example-value'}
                        }))
                    for predicate in (
                        {'equals': 7},
                        {'equals': []},
                        {'greater_than': 'example-value'},
                        {'pattern_match': 'example-value'},
                    ):
                        with self.subTest(field=field, predicate=predicate):
                            self.assert_invalid(self.batch_document(capability, {field: predicate}))
                self.assert_invalid(self.batch_document(
                    capability, {'unsupported_selector': {'equals': 'x'}}))

    def test_sql512_active_object_accepts_direct_parameters_and_rejects_legacy_shapes(self):
        valid = self.batch_document('independent.sql', {
            'engine': 'sqlserver',
            'version': {'matches_regex': '^16\\.'},
            'instance': {'equals': 'SQLEXPRESS22'},
            'database': None,
            'sql': None,
        })
        self.assert_valid(valid)

        # The source says the DBMS supplies the version string. Both a full
        # product version and a year-like lexical value remain authored values;
        # no converter/schema normalization may invent a transform.
        for product_version in ('16.0.1000.6', '2022'):
            exact_version = deepcopy(valid)
            exact_version['assessment']['tests'][next(iter(exact_version['assessment']['tests']))]['object']['version'] = product_version
            self.assert_valid(exact_version)

        query = deepcopy(valid)
        query['assessment']['tests'][next(iter(query['assessment']['tests']))]['object']['sql'] = (
            'SELECT name AS [legacy label] FROM sys.databases')
        self.assert_valid(query)

        set_object = self.batch_document('independent.sql', {
            'set': {
                'operator': 'union',
                'operands': [
                    {'object': 'sql-leaf-a-object', 'filters': []},
                    {'object': 'sql-leaf-b-object', 'filters': []},
                ],
            },
        })
        self.assert_valid(set_object)

        for invalid_object in (
                {'engine': 'sqlserver', 'instance': 'SQLEXPRESS22', 'database': None, 'sql': None},
                {'engine': 'invalid-engine', 'version': '16.0.1000.6', 'instance': 'SQLEXPRESS22'},
                {'engine': 'sqlserver', 'version': '16.0.1000.6', 'instance': 'SQLEXPRESS22', 'database': 7},
                {'engine': 'sqlserver', 'version': '16.0.1000.6', 'instance': 'SQLEXPRESS22', 'sql': {'equals': 'SELECT 1'}},
                {'engine': 'sqlserver', 'version': '16.0.1000.6', 'instance': 'SQLEXPRESS22', 'collect': 'all'},
                {'set': {'operator': 'union', 'operands': [{'object': 'sql-leaf-object', 'filters': []}]},
                 'engine': 'sqlserver', 'version': '16.0.1000.6', 'instance': 'SQLEXPRESS22',
                 'database': None, 'sql': None},
        ):
            with self.subTest(invalid_object=invalid_object):
                self.assert_invalid(self.batch_document('independent.sql', invalid_object))

    def test_set_operands_and_collection_parameters_are_supported(self):
        set_document = self.batch_document('windows.fileeffectiverights', {
            'set': {
                'operator': 'union',
                'operands': [{
                    'object': {
                        'filepath': {'equals': 'C:/Windows/System32/eventvwr.exe'},
                        'trustee_sid': {'matches_regex': '.*'},
                        'filesystem': 'all',
                    },
                    'filters': [],
                }],
            },
        })
        self.assert_valid(set_document)

        ntuser = self.batch_document('windows.ntuser', {
            'key': {'equals': 'Software\\Example'},
            'include_default': False,
            'item_creation': 'key_and_name_exist',
        })
        self.assert_valid(ntuser)
        invalid = deepcopy(ntuser)
        invalid['assessment']['tests'][next(iter(invalid['assessment']['tests']))]['object']['unknown_parameter'] = True
        self.assert_invalid(invalid)

        generated = load(SCHEMA / 'native-selector.schema.json')
        ntuser_object = generated['$defs']['windows_ntuser_object']['oneOf'][1]
        self.assertIn('include_default', ntuser_object['properties'])
        self.assertIn('item_creation', ntuser_object['properties'])
        self.assertIn('set', ntuser_object['properties'])

    def test_native_spelling_round_trips_without_rewriting(self):
        raw = (PROJECT / 'examples/linux-home-nosuid.assessment.yaml').read_text()
        parsed = yaml.load(raw, Loader=UniqueYaml)
        mount_point = self.object_for(parsed, 'home-is-mounted-with-the-nosuid-option-test')['mount_point']
        self.assertEqual(list(mount_point), ['matches_regex'])
        serialized = yaml.safe_dump(parsed, sort_keys=False)
        reparsed = yaml.safe_load(serialized)
        self.assertEqual(list(self.object_for(reparsed, 'home-is-mounted-with-the-nosuid-option-test')['mount_point']),
                         ['matches_regex'])

    def test_contract_input_and_generated_pack_are_integrity_bound(self):
        source = json.loads((SCHEMA / 'native-selector-contracts.json').read_text())
        generated = json.loads((SCHEMA / 'native-selector.schema.json').read_text())
        audit = json.loads((PROJECT / 'docs/metadata/native-selector-audit.json').read_text())
        self.assertEqual(generated['x-generated-from'], 'native-selector-contracts.json')
        self.assertEqual(audit['selector_count'],
                         audit['resolved_count'] + audit['unresolved_count'])
        for capability, contract in source['resolved'].items():
            prefix = capability.replace('.', '_')
            self.assertIn(f'{prefix}_object', generated['$defs'])
            for selector in contract['selectors']:
                self.assertIn(f'{prefix}_{selector}_selector', generated['$defs'])
        self.assertEqual(audit['resolved_count'], 28)
        self.assertEqual(audit['unresolved_count'], 113)
        reconciliation = audit['inventory_reconciliation']
        self.assertTrue(reconciliation['reconciled'])
        self.assertEqual(reconciliation['generated_contract_inventory'], {
            'selector_count': audit['selector_count'],
            'resolved_count': audit['resolved_count'],
            'unresolved_count': audit['unresolved_count'],
        })
        self.assertEqual(reconciliation['source_resolved_count'], audit['resolved_count'])
        self.assertEqual(reconciliation['batches'], [
            {'id': 'filesystem-and-windows-01', 'declared_selector_count': 15,
             'actual_selector_count': 15, 'reconciled': True},
            {'id': 'unix-and-windows-02', 'declared_selector_count': 9,
             'actual_selector_count': 9, 'reconciled': True},
            {'id': 'sql512-accepted-041', 'declared_selector_count': 0,
             'actual_selector_count': 0, 'reconciled': True},
        ])
        self.assertGreater(audit['unresolved_count'], 0,
                           'ambiguous mappings must remain visibly unresolved')
        for item in audit['selectors']:
            if item['status'] == 'resolved':
                self.assertTrue(item['allowed_operators'])
                self.assertTrue(item['value_types'])


if __name__ == '__main__':
    unittest.main()
