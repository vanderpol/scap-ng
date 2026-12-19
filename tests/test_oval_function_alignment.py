"""Source-backed shape checks for the additive OVAL 5.12.3 amendment.

These fixtures validate canonical admission only. They do not claim evaluator or
scanner equivalence; runtime tests live in RI and converter repositories.
"""
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_ROOT = ROOT / "schema"
PREFIX = "https://scap-ng.dev/schema/v0.4.1/"


class OvalFunctionAlignment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        resources = {}
        for path in SCHEMA_ROOT.glob("*.schema.json"):
            document = json.loads(path.read_text())
            resource = Resource.from_contents(document)
            resources[document["$id"]] = resource
            resources[PREFIX + path.name] = resource
        cls.validator = Draft202012Validator(
            json.loads((SCHEMA_ROOT / "variable-expression.schema.json").read_text()),
            registry=Registry().with_resources(resources.items()),
        )

    def valid(self, expression):
        self.validator.validate({"kind": "local", "expression": expression})

    def invalid(self, expression):
        self.assertTrue(list(self.validator.iter_errors({"kind": "local", "expression": expression})))

    def test_nondeprecated_oval_function_witnesses_are_admitted(self):
        self.valid({"escape_regex": {"value": {"literal": r"a.b[0]"}}})
        self.valid({"glob_to_regex": {"value": {"literal": "docs/*.txt"}}})
        self.valid({"glob_to_regex": {"value": {"literal": r"\\*"}, "glob_noescape": True}})
        self.valid({"count": [{"literal": "one"}, {"literal": ["two", "two"]}]})
        self.valid({"values": {
            "object": {"object_ref": "record-object"},
            "field": "record",
            "record_field": "member",
        }})
        self.valid({"time_difference": {
            "values": [{"literal": "20260101000000.000000+000"}],
            "format_2": "cim_datetime",
        }})

    def test_structural_mutations_fail_closed(self):
        self.invalid({"escape_regex": {"value": {"literal": "x"}, "glob_noescape": False}})
        self.invalid({"glob_to_regex": {"value": {"literal": "x"}, "glob_noescape": "false"}})
        self.invalid({"glob_to_regex": {"glob_noescape": False}})
        self.invalid({"count": []})
        self.invalid({"values": {
            "object": {"object_ref": "record-object"},
            "field": "record",
            "record_field": "",
        }})

    def test_existing_single_count_shape_remains_valid(self):
        self.valid({"count": {"literal": ["a", "a"]}})


if __name__ == "__main__":
    unittest.main()
