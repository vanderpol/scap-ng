from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'schema'
MAPPINGS = SCHEMA / 'capability-mappings' / 'supported'
INPUT = SCHEMA / 'native-selector-contracts.json'
OUTPUT = SCHEMA / 'native-selector.schema.json'
AUDIT_JSON = ROOT / 'docs' / 'metadata' / 'native-selector-audit.json'
AUDIT_MD = ROOT / 'docs' / 'ISSUE14-SELECTOR-AUDIT.md'


def load(path):
    return json.loads(path.read_text())


def selector_value(enum=None):
    refs = [
        {'$ref': 'capability-common.schema.json#/$defs/variable_reference'},
        {'$ref': 'capability-common.schema.json#/$defs/input_reference'},
    ]
    scalar = {'type': 'string'} if enum is None else {'type': 'string', 'enum': enum}
    item = {'type': 'string'} if enum is None else {'type': 'string', 'enum': enum}
    return {'oneOf': [scalar, {'type': 'array', 'minItems': 1, 'items': item}, *refs]}


def selector_predicate(contract, enum=None):
    operators = contract['operators']
    metadata = ['datatype', 'value_match', 'redact_result']
    props = {
        'datatype': {'type': 'string', 'const': 'string'},
        'value_match': {'$ref': 'assessment-language.schema.json#/$defs/cardinality'},
        'redact_result': {'const': True},
    }
    value = selector_value(enum)
    for op in operators:
        props[op] = value
    return {
        'allOf': [
            {'$ref': 'assessment-language.schema.json#/$defs/object_selector_predicate'},
            {'propertyNames': {'enum': [*metadata, *operators]}},
            {'properties': props},
        ],
        'description': contract.get('notes', 'Capability-specific native selector predicate.'),
    }


def object_schema(capability, selectors, mapping):
    defs = {}
    prefix = capability.replace('.', '_')
    for field, contract in selectors.items():
        mapped_field = mapping.get('native', {}).get('selector_map', {}).get(field, field)
        enum = (mapping.get('native', {}).get('selector_value_enums', {}).get(field)
                or mapping.get('native', {}).get('selector_value_enums', {}).get(mapped_field))
        defs[f'{prefix}_{field}_selector'] = selector_predicate(contract, enum)
    nullable = set(mapping.get('native', {}).get('nullable_selectors', [])) | {
        field for field, contract in selectors.items() if contract.get('nullable', False)
    }
    selector_props = {}
    for field in selectors:
        ref = {'$ref': f'#/$defs/{prefix}_{field}_selector'}
        selector_props[field] = {'oneOf': [ref, {'type': 'null'}]} if field in nullable else ref
    props = {
        'capability': {'type': 'string', 'minLength': 1},
        'filters': {'type': 'array', 'minItems': 1, 'items': {'$ref': 'capability-common.schema.json#/$defs/state_filter'}},
        # Set expressions are Object-level acquisition composition. Keep them
        # in every generated capability overlay so capability-specific
        # additionalProperties checks do not reject the OVAL 5.12.3 Set form.
        'set': {'$ref': 'capability-common.schema.json#/$defs/set_expression'},
        **selector_props,
    }
    for field, parameter in mapping.get('native', {}).get('collection_parameters', {}).items():
        parameter_schema = {'type': parameter['type']}
        if parameter.get('type') == 'float':
            parameter_schema['type'] = 'number'
        if parameter.get('enum'):
            parameter_schema['enum'] = parameter['enum']
        if parameter.get('nullable'):
            parameter_schema['type'] = [parameter['type'], 'null']
        if parameter.get('operators'):
            # SQL512 collection operands are authored with native selector
            # predicates (for example version.matches_regex) but retain a
            # literal form for direct acquisition. Restrict the predicate
            # vocabulary per the canonical mapping rather than admitting the
            # generic comparison universe.
            predicate_contract = {
                'operators': parameter['operators'],
                'value_types': [parameter['type']],
                'notes': parameter.get('description', 'Reviewed collection-parameter predicate.'),
            }
            predicate = selector_predicate(predicate_contract, parameter.get('enum'))
            parameter_schema = {'oneOf': [parameter_schema, predicate]}
        elif parameter.get('allow_variable'):
            parameter_schema = {'oneOf': [
                parameter_schema,
                {'$ref': 'capability-common.schema.json#/$defs/variable_reference'},
                {'$ref': 'capability-common.schema.json#/$defs/input_reference'},
            ]}
        props[field] = parameter_schema
    required = list(mapping.get('native', {}).get('schema_required_parameters', []))
    # File selectors are acquisition keys, not the whole Object grammar. The
    # converter materializes OVAL FileBehaviors' effective filesystem scope
    # and, when requested, explicit traversal. Keep those source-equivalent
    # controls in the selector overlay so converted Objects validate without
    # inventing defaults or editor behavior.
    traversal = mapping.get('native', {}).get('traversal_definition')
    if traversal in ('file_traversal', 'windows_file_traversal'):
        props['filesystem'] = {'$ref': 'capability-common.schema.json#/$defs/filesystem_scope'}
    # Registry recursion already has a reviewed downward-only shared contract.
    # Do not treat hierarchy traversal as filesystem traversal, and do not
    # enable it for capabilities that have not reviewed the source semantics.
    hierarchy_capabilities = {
        'windows.registry',
        'windows.ntuser',
        'windows.regkeyeffectiverights',
    }
    if (traversal in ('file_traversal', 'windows_file_traversal')
            or (capability in hierarchy_capabilities and traversal == 'hierarchy_traversal')):
        props['traversal'] = {
            '$ref': f'capability-common.schema.json#/$defs/{traversal}'
        }
    all_of = [
        {'$ref': 'capability-common.schema.json#/$defs/inline_object'},
    ]
    # OVAL ObjectType permits a Set in place of the capability-specific
    # acquisition sequence.  A closed SQL512 overlay must preserve that
    # source choice: a Set Object has no direct engine/version/... operands,
    # while a leaf Object has all five required operands.  Do not make the
    # required leaf parameters mandatory on the Set branch or silently admit
    # a mixed Set/leaf form that OVAL rejects.
    if required:
        all_of.append({
            'oneOf': [
                {
                    'required': ['set'],
                    'not': {'anyOf': [
                        {'required': [field]} for field in required
                    ]},
                },
                {
                    'required': required,
                    'not': {'required': ['set']},
                },
            ],
        })
    # OVAL's NTUSER and effective-rights Schematron forbids max_depth and
    # recurse_direction with pattern-key selectors.  Native hierarchy
    # traversal is the typed representation of those two controls, so encode
    # the same source-valid boundary in the canonical JSON Schema rather than
    # leaving it as documentation-only mapping metadata.
    if capability in {'windows.ntuser', 'windows.regkeyeffectiverights'}:
        non_equality = ('not_equal', 'case_insensitive_equals',
                        'case_insensitive_not_equal', 'matches_regex')
        all_of.append({
            'if': {'required': ['traversal']},
            'then': {
                'not': {
                    'anyOf': [
                        {
                            'required': ['key'],
                            'properties': {
                                'key': {'anyOf': [
                                    {'required': [operator]}
                                    for operator in non_equality
                                ]},
                            },
                        },
                    ],
                },
            },
        })
    return defs, {
        'oneOf': [
            {'$ref': 'capability-common.schema.json#/$defs/object_reference'},
            {
                'type': 'object',
                'properties': props,
                'additionalProperties': False,
                'allOf': all_of,
                'description': f'{capability} inline Object with reviewed native selector constraints.',
            },
        ],
        'title': f'{capability} Object',
    }


def build():
    source = load(INPUT)
    resolved = source['resolved']
    mappings = {p.stem: load(p) for p in sorted(MAPPINGS.glob('*.json'))}
    supported = set(mappings)
    unknown_capabilities = set(resolved) - supported
    if unknown_capabilities:
        raise SystemExit('resolved contracts reference unknown mappings: ' + repr(sorted(unknown_capabilities)))
    # Collection parameters are direct acquisition operands, not selector
    # predicates. Their reviewed contract still must match the mapping so a
    # capability cannot become active through an unreviewed shape.
    for capability, contract in resolved.items():
        mapping_parameters = mappings[capability].get('native', {}).get('collection_parameters', {})
        for field, expected in contract.get('collection_parameters', {}).items():
            actual = mapping_parameters.get(field)
            if actual is None:
                raise SystemExit(f'{capability}.{field}: reviewed collection parameter is absent from mapping')
            if expected.get('type') != actual.get('type'):
                raise SystemExit(f'{capability}.{field}: reviewed type does not match mapping')
            if bool(expected.get('nullable')) != bool(actual.get('nullable')):
                raise SystemExit(f'{capability}.{field}: reviewed nullability does not match mapping')
    native_tokens = set(source['operator_vocabulary']['native_tokens'])
    defs = {}
    objects = {}
    inventory = []
    for capability, mapping in sorted(mappings.items()):
        native = mapping.get('native', {})
        selector_map = native.get('selector_map', {})
        selected = resolved.get(capability, {}).get('selectors', {})
        unknown = set(selected) - set(selector_map)
        if unknown:
            raise SystemExit(f'{capability}: resolved unknown selectors: {sorted(unknown)}')
        for field in sorted(selector_map):
            mapped_field = selector_map.get(field, field)
            mapping_types = native.get('field_datatypes', {}).get(mapped_field, [])
            enums = (native.get('selector_value_enums', {}).get(field)
                     or native.get('selector_value_enums', {}).get(mapped_field, []))
            if field in selected:
                contract = selected[field]
                if not contract['operators'] or not set(contract['operators']) <= native_tokens:
                    raise SystemExit(f'{capability}.{field}: invalid operator contract')
                if contract['value_types'] != mapping_types:
                    raise SystemExit(f'{capability}.{field}: value types do not match mapping: {contract["value_types"]!r} != {mapping_types!r}')
                if contract.get('enum_source') and not enums:
                    raise SystemExit(f'{capability}.{field}: enum source points to missing mapping enum')
                status, operators = 'resolved', contract['operators']
                notes = contract.get('notes', '')
            else:
                status, operators = 'unresolved', None
                notes = 'Native operator subset has not been reviewed; generic baseline is retained and no restriction is generated.'
            inventory.append({
                'capability': capability,
                'selector': field,
                'status': status,
                'allowed_operators': operators,
                'value_types': mapping_types,
                'enum': enums or None,
                'nullable': selected.get(field, {}).get('nullable', field in native.get('nullable_selectors', [])) if field in selected else field in native.get('nullable_selectors', []),
                'reason': notes,
            })
        # Direct collection-parameter-only capabilities (for example OVAL
        # sql512) have no selector predicates, but still require a closed
        # capability-specific Object schema. Do not leave them on the generic
        # additionalProperties path merely because their acquisition operands
        # are not comparison selectors.
        if selected or (capability in resolved and mapping.get('native', {}).get('collection_parameters')):
            local_defs, obj = object_schema(capability, selected, mapping)
            defs.update(local_defs)
            objects[f'{capability.replace(".", "_")}_object'] = obj
    generated_total = len(inventory)
    generated_resolved = sum(item['status'] == 'resolved' for item in inventory)
    generated_unresolved = sum(item['status'] == 'unresolved' for item in inventory)
    source_resolved = sum(len(contract.get('selectors', {}))
                          for contract in resolved.values())
    if (generated_total != generated_resolved + generated_unresolved
            or generated_resolved != source_resolved):
        raise SystemExit(
            'selector inventory reconciliation failed: '
            f'generated={generated_total}/{generated_resolved}/{generated_unresolved}, '
            f'source_resolved={source_resolved}')
    batches = source.get('batches') or ([source['batch']] if source.get('batch') else [])
    batch_reconciliations = []
    for batch in batches:
        batch_actual = sum(len(source['resolved'].get(cap, {}).get('selectors', {}))
                           for cap in batch.get('resolved_capabilities', []))
        if batch_actual != batch.get('selector_count'):
            raise SystemExit(
                'selector batch accounting mismatch: '
                f'{batch.get("id", "unknown")}: '
                f'declared={batch.get("selector_count")}, actual={batch_actual}')
        batch_reconciliations.append({
            'id': batch.get('id'),
            'declared_selector_count': batch.get('selector_count'),
            'actual_selector_count': batch_actual,
            'reconciled': True,
        })
    output = {
        '$schema': 'https://json-schema.org/draft/2020-12/schema',
        '$id': 'https://scap-ng.dev/schema/v0.4.1/native-selector.schema.json',
        'x-scap-ng-version': '0.4.1',
        'x-generated-from': 'native-selector-contracts.json',
        'title': 'SCAP-NG 0.4 capability-specific native Object selectors',
        'description': 'Generated capability-specific selector overlay. Resolved entries close the operator vocabulary and value constraints; unresolved mappings are intentionally not guessed.',
        '$defs': {
            'selector_value_reference': {
                'oneOf': [
                    {'$ref': 'capability-common.schema.json#/$defs/variable_reference'},
                    {'$ref': 'capability-common.schema.json#/$defs/input_reference'},
                ]
            },
            **defs,
            **objects,
        },
    }
    audit = {
        'format': 'scap-ng-native-selector-audit/0.1',
        'schema_version': '0.4.1',
        'source': 'schema/native-selector-contracts.json plus schema/capability-mappings/supported/*.json',
        'resolved_capabilities': sorted(resolved),
        'selector_count': len(inventory),
        'resolved_count': sum(i['status'] == 'resolved' for i in inventory),
        'unresolved_count': generated_unresolved,
        'inventory_reconciliation': {
            'reconciled': True,
            'generated_contract_inventory': {
                'selector_count': generated_total,
                'resolved_count': generated_resolved,
                'unresolved_count': generated_unresolved,
            },
            'source_resolved_count': source_resolved,
            'batches': batch_reconciliations,
        },
        'pattern_match_boundary': source['operator_vocabulary']['pattern_match_boundary'],
        'selectors': inventory,
    }
    rows = []
    for item in inventory:
        ops = ', '.join(f'`{x}`' for x in item['allowed_operators']) if item['allowed_operators'] else '— (unresolved)'
        types = ', '.join(f'`{x}`' for x in item['value_types']) or 'not declared'
        enum = ', '.join(f'`{x}`' for x in item['enum']) if item['enum'] else '—'
        nullable = 'yes' if item['nullable'] else 'no'
        rows.append(f"| `{item['capability']}` | `{item['selector']}` | {item['status']} | {ops} | {types} | {enum} | {nullable} | {item['reason']} |")
    md = '''# Issue #14 native Object selector audit

This audit is generated from the supported capability mappings and the reviewed
native contract input in `schema/native-selector-contracts.json`. It is a
schema-contract inventory, not a scanner-implementation claim.

Resolved selectors are enforced by `schema/native-selector.schema.json` and by
capability-conditioned references in the canonical Assessment schema. An
unresolved selector deliberately retains the generic 0.4 baseline; no operator
restriction is inferred from OVAL prose or `selector_source_operations`.

Native 0.4 Object selectors serialize `matches_regex`. The legacy/source
migration spelling `pattern_match` remains a crosswalk value and is not a
native selector property. This boundary is intentional and tested.

| Capability | Selector | Status | Allowed native operators | Value types | Enum | Nullable | Notes |
|---|---|---|---|---|---|---|---|
''' + '\n'.join(rows) + '\n'
    return output, audit, md


def write_or_check(path, value, check):
    text = json.dumps(value, indent=2, ensure_ascii=False) + '\n' if isinstance(value, dict) else value
    if check:
        if not path.exists() or path.read_text() != text:
            raise SystemExit(f'generated file is stale: {path}')
    else:
        path.write_text(text)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    output, audit, md = build()
    write_or_check(OUTPUT, output, args.check)
    write_or_check(AUDIT_JSON, audit, args.check)
    write_or_check(AUDIT_MD, md, args.check)

if __name__ == '__main__':
    main()
