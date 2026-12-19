# OVAL 5.12.3 Variable-function compatibility — SCAP-NG 0.4.1

This is the source-to-native decision record for the additive 0.4.1
amendment. The active schema uses explicit recursive objects; the historical
generic `{function: {name, arguments, options}}` envelope remains inactive and
is never emitted. Schema admission is not RI execution or SCC equivalence.

## Authority and source pin

The normative source is OVAL 5.12.3 `oval-definitions-schema.xsd`,
`oval-def:FunctionGroup`, `ObjectComponentType`, and `SetOperatorEnumeration`.
The reviewed local source witness is pinned by SHA-256:

```
oval-definitions-schema.xsd
06b79e8683d6b9dcaad3ab074a456588ed82c4edd2e8fff209def10aa0a366cc
```

The OVAL grammar is the authority for source arity, options, defaults and
value-order/cardinality behavior. SCAP-NG names and status propagation remain
native contracts and are documented here without requiring OVAL at runtime.

## Active native forms

| Source function | Native 0.4.1 shape | Source-preserving contract | Status |
|---|---|---|---|
| `count` | `{count: expression}` or `{count: [expression, ...]}` | Count every value across one or more flattened operands, including duplicates; empty successful populations yield zero; non-success status is not coerced | Schema amendment; converter/RI qualification required |
| `escape_regex` | `{escape_regex: {value: expression}}` | Escape OVAL/Perl metacharacters independently for each string, retaining order and multiplicity; non-string values fail closed | Schema amendment; converter literal lowering exists; RI qualification required |
| `glob_to_regex` | `{glob_to_regex: {value: expression, glob_noescape?: boolean}}` | Convert each shell-glob to an anchored Perl-compatible regex; default `glob_noescape` is false; malformed patterns error; slash, dotfile, case, order and multiplicity semantics are retained | Schema amendment; converter literal lowering exists; RI qualification required |
| `values` record projection | `{values: {object, field, record_field?}}` | Select a collected Item field and optionally a named member of a record field; absent member is an error, not scalar coercion | Schema amendment; downstream converter/RI qualification required |
| `time_difference` | existing form plus `cim_datetime` | Preserve the OVAL 5.12.3 date-time format in the typed expression; parsing and status behavior remain runtime contracts | Schema amendment; downstream converter/RI qualification required |
| `arithmetic`, `begin`, `end`, `concat`, `split`, `substring`, `regex_capture`, `unique`, `merge` | existing active forms | Existing bounded native forms retain explicit arity, order, Cartesian products and status boundaries | Existing structural contract; runtime qualification separate |

## Object Sets and Filters

OVAL Sets are Object-level collection expressions, not Variable function
operands. The active `capability-common.schema.json` already represents nested
`union`, `intersection`, and relative `difference` with per-operand include /
exclude filters. Set results are unique object populations and preserve the
source filter-before-set staging. This amendment does not invent a second
Variable-value Set grammar or silently reinterpret Object Sets as Variables.

The canonical native Set grammar intentionally uses `difference` for OVAL's
relative `COMPLEMENT`. Any evaluator or converter change must preserve the
source operator, operand identity, filter order, population status and original
source spelling in provenance.

## Qualification boundary

The schema and structural fixtures prove admission only. Converter work must
reconvert the pinned Self-Assertion corpus and retain source IDs, XML hashes,
function options, and explicit blocked dispositions. RI work must add positive,
negative, mutation and metamorphic vectors, including duplicate/order changes,
empty and diagnostic populations, malformed glob brackets, both backslash
modes, nested expressions, and record-member absence. Host scans and SCC
comparison remain independent evidence; no source-valid witness is a runtime
PASS.

The amendment is nonbreaking for existing valid 0.4.1 documents: all new
members are additive and existing single-expression `count` documents remain
valid. It does not add implicit casts, generic function envelopes, or
content-specific exceptions.
