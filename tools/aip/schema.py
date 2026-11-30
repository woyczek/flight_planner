"""SOG-0741 (0b): a small validator of the subset of JSON Schema that `frame/aerodb/sources/schema.json` uses (the suite has no schema library; the launcher side is the standard library only).

`errors(value, schema)` → the list of the paths that fail ([] = valid). A keyword that the validator does not read is an ERROR: the schema cannot say what the validator does not read. Pure, no I/O, no exception on a value of the wrong shape (a wrong type is an error), the depth of the value is bounded by the caller (`aip.sources` reads a bounded JSON).
"""
import json
import re


def errors(value, schema, path='$'):
    """SOG-0741 (0a): a small validator of the subset of JSON Schema that frame/aerodb/sources/schema.json uses (the suite has no schema library; the launcher side is the standard library only): type, enum, const, pattern, minLength, maxLength, minimum, maximum, minItems, maxItems, uniqueItems, items, properties, required, additionalProperties, propertyNames, maxProperties, oneOf, anyOf, not, if / then / else. Returns the list of the paths that fail; a keyword that it does not know is an error (the schema cannot say what the validator does not read)."""
    known = {'$schema', '$id', 'title', 'description', 'type', 'enum', 'const', 'pattern', 'minLength', 'maxLength', 'minimum', 'maximum', 'minItems', 'maxItems', 'uniqueItems', 'items', 'properties', 'required',
             'additionalProperties', 'propertyNames', 'maxProperties', 'oneOf', 'anyOf', 'not', 'if', 'then', 'else'}
    errs = [f'{path}: keyword {k} not read by the validator' for k in schema if k not in known]
    kinds = {'string': str, 'object': dict, 'array': list, 'boolean': bool, 'integer': int}
    t = schema.get('type')
    if t and t not in kinds:
        return errs + [f'{path}: type {t} not read by the validator']      # a schema that names a type the validator does not read is an error, never an exception
    if t and (not isinstance(value, kinds[t]) or (t == 'integer' and isinstance(value, bool)) or (t != 'boolean' and t != 'integer' and isinstance(value, bool))):
        return errs + [f'{path}: not a {t}']
    if 'enum' in schema and value not in schema['enum']:
        errs.append(f'{path}: not in the list')
    if 'const' in schema and value != schema['const']:
        errs.append(f'{path}: not the constant')
    if isinstance(value, str):
        if 'pattern' in schema and not re.search(schema['pattern'], value):
            errs.append(f'{path}: does not match the pattern')
        if len(value) > schema.get('maxLength', 1 << 30) or len(value) < schema.get('minLength', 0):
            errs.append(f'{path}: length')
    if isinstance(value, int) and not isinstance(value, bool):
        if value > schema.get('maximum', 1 << 62) or value < schema.get('minimum', -(1 << 62)):
            errs.append(f'{path}: out of range')
    if isinstance(value, list):
        if len(value) > schema.get('maxItems', 1 << 30) or len(value) < schema.get('minItems', 0):
            errs.append(f'{path}: number of items')
        if schema.get('uniqueItems') and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
            errs.append(f'{path}: items repeat')
        for i, x in enumerate(value):
            if 'items' in schema:
                errs += errors(x, schema['items'], f'{path}[{i}]')
    if isinstance(value, dict):
        props = schema.get('properties', {})
        errs += [f'{path}.{k}: missing' for k in schema.get('required', []) if k not in value]
        if len(value) > schema.get('maxProperties', 1 << 30):
            errs.append(f'{path}: too many properties')
        for k, x in value.items():
            if 'propertyNames' in schema:
                errs += errors(k, schema['propertyNames'], f'{path}.{k}(name)')
            if k in props:
                errs += errors(x, props[k], f'{path}.{k}')
            elif schema.get('additionalProperties') is False:
                errs.append(f'{path}.{k}: property not in the schema')
            elif isinstance(schema.get('additionalProperties'), dict):
                errs += errors(x, schema['additionalProperties'], f'{path}.{k}')
    if 'oneOf' in schema and sum(1 for s in schema['oneOf'] if not errors(value, s, path)) != 1:
        errs.append(f'{path}: not exactly one of the forms')
    if 'anyOf' in schema and all(errors(value, s, path) for s in schema['anyOf']):
        errs.append(f'{path}: none of the forms')
    if 'not' in schema and not errors(value, schema['not'], path):
        errs.append(f'{path}: a form that is refused')
    if 'if' in schema:
        branch = schema.get('then') if not errors(value, schema['if'], path) else schema.get('else')
        if branch:
            errs += errors(value, branch, path)
    return errs
