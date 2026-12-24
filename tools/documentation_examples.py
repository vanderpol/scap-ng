"""Load version-pinned teaching fixtures; validate syntax, never evaluate Tests."""
from hashlib import sha256
import json
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
import yaml


class UniqueYaml(yaml.SafeLoader):
    pass


def unique_mapping(loader, node):
    result = {}
    for key, value in node.value:
        name = loader.construct_object(key, deep=True)
        if not isinstance(name, str) or name in result:
            raise ValueError('Duplicate or non-string example mapping key')
        result[name] = loader.construct_object(value, deep=True)
    return result


UniqueYaml.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def yaml_text(value):
    return yaml.safe_dump(value, sort_keys=False, default_flow_style=None, width=100).rstrip()


class Examples:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.inputs = {}
        self.routes = []
        self.documents = {}
        resources = []
        for path in sorted((self.root / 'schema').rglob('*.json')):
            doc = json.loads(path.read_text())
            if '$schema' in doc and '$id' in doc:
                self.documents[doc['$id']] = doc
                resources.append((doc['$id'], Resource.from_contents(doc)))
        self.registry = Registry().with_resources(resources)

    def read(self, ref):
        path = (self.root / ref['path']).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError('Example path escapes repository')
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        if digest != ref['sha256']:
            raise ValueError('Stale example source: ' + ref['path'])
        self.inputs[ref['path']] = digest
        return raw

    def validate(self, name, instance):
        uri = 'https://scap-ng.dev/schema/v0.4.1/' + name + '.schema.json'
        Draft202012Validator(self.documents[uri], registry=self.registry).validate(instance)

    def load(self, doc):
        annotation = doc.get('x-doc-examples')
        if not annotation:
            return []
        pin = json.loads(self.read(annotation['pin']))
        if pin['version'] != '0.4.1' or pin['namespace'] != 'https://scap-ng.dev/schema/v0.4.1/':
            raise ValueError('Unsupported example schema pin')
        digest = sha256()
        for path in sorted((self.root / 'schema').rglob('*.json')):
            digest.update(path.relative_to(self.root / 'schema').as_posix().encode() + b'\0' + path.read_bytes())
        active_digest = digest.hexdigest()
        historical_digest = pin['frozen_family_sha256']
        if active_digest != historical_digest:
            # The original teaching examples are byte-pinned to a historical
            # 0.4.1 schema commit. They may also be validated against exactly
            # the reviewed active 0.4.1 amendment below; the old pin remains
            # immutable provenance, not an assertion that both trees match.
            # Never permit arbitrary new schema trees or silent repinning.
            reviewed_amendments = {
                ('65ad62d207e39488eba670d0ab9cad740e66bbec1f4fc19737582363e2165a54',
                 'a3ba4c65246fe507e4b66b862662eeed854a6aa3dfd94f7b0bb7b89ce59b61a3'):
                    '0.4.1 registry hierarchy traversal admission',
                ('ef009d2b6fb4596476b0dbbd219285409a875988da16ef2cb6acb49d14dbd260',
                 '679519c0ecf2102ace79312f803ee03ba7057af6d86976e5d575055606b76a31'):
                    '0.4.1 NTUSER and effective-rights hierarchy traversal admission',
                ('679519c0ecf2102ace79312f803ee03ba7057af6d86976e5d575055606b76a31',
                 '33c0867870c04a411f769646a8f5c8c785134673d56a26b7a1cd3c8d213a7a91'):
                    '0.4.1 hierarchy traversal pattern-key restriction',
                ('ef009d2b6fb4596476b0dbbd219285409a875988da16ef2cb6acb49d14dbd260',
                 '33c0867870c04a411f769646a8f5c8c785134673d56a26b7a1cd3c8d213a7a91'):
                    '0.4.1 hierarchy traversal admission and pattern-key restriction',
                ('33c0867870c04a411f769646a8f5c8c785134673d56a26b7a1cd3c8d213a7a91',
                 '11b5ae735dd0a7a1db496b421e0d12f757c027f734da688c2b1d96940f4c47dc'):
                    '0.4.1 IOS version55 capability admission',
                ('11b5ae735dd0a7a1db496b421e0d12f757c027f734da688c2b1d96940f4c47dc',
                 '1755c893712ef30334dc7ecadc88e5abf387c2d60a75211bc2445b7cefa2e7d4'):
                    '0.4.1 bounded typed Input predicate contract',
                ('ef009d2b6fb4596476b0dbbd219285409a875988da16ef2cb6acb49d14dbd260',
                 '11b5ae735dd0a7a1db496b421e0d12f757c027f734da688c2b1d96940f4c47dc'):
                    '0.4.1 IOS version55 capability admission',
                ('ef009d2b6fb4596476b0dbbd219285409a875988da16ef2cb6acb49d14dbd260',
                 '1755c893712ef30334dc7ecadc88e5abf387c2d60a75211bc2445b7cefa2e7d4'):
                    '0.4.1 IOS version55 and bounded typed Input predicate contract',
                ('1755c893712ef30334dc7ecadc88e5abf387c2d60a75211bc2445b7cefa2e7d4',
                 'dc650646a24e727e68de242027cca3058683accc531f07bf6ace217609755b24'):
                    '0.4.1 declarative Benchmark CPE identity metadata and Result passthrough',
                ('ef009d2b6fb4596476b0dbbd219285409a875988da16ef2cb6acb49d14dbd260',
                 'dc650646a24e727e68de242027cca3058683accc531f07bf6ace217609755b24'):
                    '0.4.1 declarative Benchmark CPE identity metadata and Result passthrough',
                ('dc650646a24e727e68de242027cca3058683accc531f07bf6ace217609755b24',
                 '04bffe4d5eefd7a2f6b01ae46ee999a0235621913437f7bb045f22bc8433c58a'):
                    '0.4.1 nondeprecated OVAL Variable function admission',
                ('ef009d2b6fb4596476b0dbbd219285409a875988da16ef2cb6acb49d14dbd260',
                 '04bffe4d5eefd7a2f6b01ae46ee999a0235621913437f7bb045f22bc8433c58a'):
                    '0.4.1 nondeprecated OVAL Variable function admission',
                ('5d3b7f9507318c5ca2e85009fd8bc284d906d357b58cd278219c84f9481536a1',
                 '04bffe4d5eefd7a2f6b01ae46ee999a0235621913437f7bb045f22bc8433c58a'):
                    '0.4.1 nondeprecated OVAL Variable function admission',
                ('63a61b3eb0ca95790721699f5e63b6f5a16b146660b9545a437519b508351db5',
                 '04bffe4d5eefd7a2f6b01ae46ee999a0235621913437f7bb045f22bc8433c58a'):
                    '0.4.1 nondeprecated OVAL Variable function admission',
                ('04bffe4d5eefd7a2f6b01ae46ee999a0235621913437f7bb045f22bc8433c58a',
                 '934e5e560bb2ab70561732924a0138620280956340a63b6bb719fc632c86a5c4'):
                    '0.4.1 sql512 native Test admission',
                ('dc650646a24e727e68de242027cca3058683accc531f07bf6ace217609755b24',
                 '934e5e560bb2ab70561732924a0138620280956340a63b6bb719fc632c86a5c4'):
                    '0.4.1 sql512 native Test admission',
                ('ef009d2b6fb4596476b0dbbd219285409a875988da16ef2cb6acb49d14dbd260',
                 '934e5e560bb2ab70561732924a0138620280956340a63b6bb719fc632c86a5c4'):
                    '0.4.1 sql512 native Test admission',
                ('5d3b7f9507318c5ca2e85009fd8bc284d906d357b58cd278219c84f9481536a1',
                 '934e5e560bb2ab70561732924a0138620280956340a63b6bb719fc632c86a5c4'):
                    '0.4.1 sql512 native Test admission',
                ('63a61b3eb0ca95790721699f5e63b6f5a16b146660b9545a437519b508351db5',
                 '934e5e560bb2ab70561732924a0138620280956340a63b6bb719fc632c86a5c4'):
                    '0.4.1 sql512 native Test admission',
            }
            if (historical_digest, active_digest) not in reviewed_amendments:
                raise ValueError('Example schema family differs from immutable pin')
        cap = doc['x-doc-capability']
        cases = []
        for ref in annotation['cases']:
            case = yaml.load(self.read(ref), Loader=UniqueYaml)
            if case['capability'] != cap or case['schema_pin'] != annotation['pin']['path']:
                raise ValueError('Wrong capability or schema pin association')
            self.validate('assessment', {'assessment': case['assessment']})
            self.validate('collection-result', case['collection_result'])
            for item in case['collected_items']:
                self.validate('collected-item', item)
                if item['capability'] != cap:
                    raise ValueError('Wrong Item capability')
                for name, value in item['fields'].items():
                    meaning = doc['$defs']['meanings']['properties'].get(name)
                    if meaning is None:
                        raise ValueError('Unknown example Item field: ' + name)
                    if value['datatype'] not in meaning.get('x-doc-datatypes', []):
                        raise ValueError('Example datatype differs from declared field meaning')
                    # Qualification of these primitive teaching fixtures only;
                    # this does not narrow the frozen typed-value grammar.
                    primitive = {'integer': int, 'string': str, 'boolean': bool}.get(value['datatype'])
                    if value['status'] != 'exists' or primitive is None or type(value.get('value')) is not primitive:
                        raise ValueError('Example needs an explicit existing primitive field value')
            tests = case['assessment']['tests']
            if len(tests) != 1 or next(iter(tests.values()))['capability'] != cap:
                raise ValueError('Example must bind exactly one Test to its capability')
            if case['assessment']['specification']['version'] != pin['version']:
                raise ValueError('Assessment version differs from pin')
            collection = case['collection_result']
            ids = [i['id'] for i in case['collected_items']]
            if collection['capability'] != cap or ids != collection['item_refs'] or len(ids) != len(set(ids)):
                raise ValueError('Unlinked or duplicate collected Items')
            if collection['status'] != 'complete' or any(i['status'] != 'exists' for i in case['collected_items']):
                raise ValueError('Initial pairs require explicit successful collections')
            # These fixtures carry expectations, not manufactured evaluator observations.
            expected = case['expected']
            if {'Pass': 'true', 'Fail': 'false'}.get(expected['label']) != expected['technical_outcome']:
                raise ValueError('Teaching policy label differs from technical expectation')
            if case['verification'] != {'status': 'illustrative-unverified', 'native_evaluator': None}:
                raise ValueError('Native evaluation proof requires a separately reviewed receipt')
            cases.append((ref, case))
            self.routes.append({'capability': cap, 'id': case['id'], **ref,
                                'schema_pin': annotation['pin'], 'expected': expected,
                                'verification': case['verification']})
        ids = [c['id'] for _, c in cases]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate example identity')
        return cases


def render(cases):
    if not cases:
        return ''
    text = '## Examples\n\n'
    text += '**Illustrative expected outcomes; native evaluation unverified.** Syntax validation is reported separately from evaluation. '
    text += 'For these compliance teaching cases only, technical `true` is labelled Pass and `false` Fail; a consuming Rule defines policy outcomes. '
    text += 'Items are explicit synthetic evidence, not observations from a scanned host.\n\n'
    # Reuse authoring across a pair; every linked canonical fixture remains complete.
    shared = all(c['assessment'] == cases[0][1]['assessment'] for _, c in cases)
    if shared:
        assessment = cases[0][1]['assessment']
        text += 'Both cases use this native Test (inline Object and Require):\n\n```yaml\n'
        text += yaml_text({'tests': assessment['tests'], 'evaluate': assessment['evaluate']}) + '\n```\n\n'
    for ref, case in cases:
        label = case['expected']['label']
        text += '### ' + label + ' — expected `' + case['expected']['technical_outcome'] + '` (unverified)\n\n'
        text += case['explanation'] + '\n\n'
        if not shared:
            text += '```yaml\n' + yaml_text({'tests': case['assessment']['tests'], 'evaluate': case['assessment']['evaluate']}) + '\n```\n\n'
        text += '```yaml\n' + yaml_text({'collection_result': case['collection_result'], 'collected_items': case['collected_items']}) + '\n```\n\n'
        text += '[Complete version-pinned fixture](../../../' + ref['path'] + ').\n\n'
    return text
