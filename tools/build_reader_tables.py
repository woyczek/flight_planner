"""Writes the registration tables of the readers from the DECLARATION that each reader carries in its own header (SOG-0741, decision of the user of 11 Dec 2026:
« une déclaration en en-tête des lecteurs, pour une régénération auto »). Two files are GENERATED, never edited by hand:

  * tools/aip/reader_table.py   TABLE: « reader identifier -> (module, contract) », the closed table of the ENR readers (read by tools/aip/readers/__init__.py);
  * tests/v3/reader_case_files.py   READER_CASE_FILES: the case files of the readers, named once, in the header of the reader (read by tests/v3/lib.py, CASE_FILES).

The DECLARATION is a literal at the top level of the reader's own file, right after its docstring:

    DECLARATION = {'contract': 'v1', 'cases': ['aip_marked_rnav'], 'note': 'what makes this reader apart (optional, 300 characters at most)'}

  contract   'v1' | 'v1-package' for a module of tools/aip/readers/, 'legacy' for a module written before the contract (tools/<name>.py);
  cases      the case files of tests/v3/cases/ that belong to this reader, by name without « .py » (optional);
  note       one line, written once here and copied into the table as a comment (optional).

The identifier of the reader IS the name of its file (aim_be_enr.py -> 'aim_be_enr'); the module is derived from where the file is. Nothing is written twice: what a State says
(publisher, host, files, layout, contents, cases K…) stays in its PROFILE (frame/aerodb/sources/<id>.json), which names its reader by that identifier.

A header is READ, never run: the file is parsed (ast), the literal is evaluated (ast.literal_eval), the reader is never imported. A file of tools/aip/readers/ without a declaration, a key
outside the three above, a contract that does not fit the place of the file, a case file that does not exist, a name found twice: refused, and nothing is written.

Usage (root of the repository): python tools/build_reader_tables.py [--check]
  --check : writes nothing; exits 1 when a header is not valid or when a generated file is not what the headers give (the check of the freeze of a train; not a hook).
Standard library only; reads the Python files of tools/ (bounded) and writes the two files above; no command, no network.
"""
import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
READERS = os.path.join(HERE, 'aip', 'readers')
CASES = os.path.join(ROOT, 'tests', 'v3', 'cases')
OUT_TABLE = os.path.join(HERE, 'aip', 'reader_table.py')
OUT_CASES = os.path.join(ROOT, 'tests', 'v3', 'reader_case_files.py')
NAME = 'DECLARATION'
KEYS = ('contract', 'cases', 'note')
FAMILY_CONTRACTS = ('v1', 'v1-package')
MAX_BYTES = 512 * 1024      # a reader is read for its header only; none is larger than this
MAX_NOTE = 300
MAX_CASES = 8
IDENT = re.compile(r'^[a-z][a-z0-9_]{1,40}\Z')
COMMAND = 'python tools/build_reader_tables.py'


def _declaration(path):
    """The literal DECLARATION of a file: (dict, None), (None, None) when the file declares nothing, (None, reason) when it cannot be read as a header."""
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None, 'too-large'
        with open(path, 'rb') as f:
            raw = f.read()
    except OSError:
        return None, 'unreadable'
    if NAME.encode() not in raw:
        return None, None
    try:
        tree = ast.parse(raw.decode('utf-8'))
    except (UnicodeDecodeError, SyntaxError, ValueError):
        return None, 'unparsable'
    found = [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == NAME for t in n.targets)]
    if not found:
        return None, None
    if len(found) > 1:
        return None, 'twice'
    try:
        value = ast.literal_eval(found[0].value)
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return None, 'not-a-literal'
    return (value, None) if isinstance(value, dict) else (None, 'not-a-dict')


def _check(stem, value, where):
    """The reasons that a header is refused, as `reason:stem` strings."""
    bad = []
    if not IDENT.match(stem):
        bad.append(f'name:{stem}')
    if any(k not in KEYS for k in value):
        bad.append(f'keys:{stem}')
    contract = value.get('contract')
    if where == 'readers' and contract not in FAMILY_CONTRACTS or where == 'tools' and contract != 'legacy':
        bad.append(f'contract:{stem}')
    cases = value.get('cases', [])
    if not (isinstance(cases, list) and len(cases) <= MAX_CASES and all(isinstance(c, str) and IDENT.match(c) and os.path.isfile(os.path.join(CASES, c + '.py')) for c in cases)) or len(set(map(str, cases))) != len(cases):
        bad.append(f'cases:{stem}')
    note = value.get('note', '')
    if not isinstance(note, str) or len(note) > MAX_NOTE or '\n' in note or '\r' in note:
        bad.append(f'note:{stem}')
    return bad


def read():
    """(declarations, problems): `{ stem: (where, header) }` of the readers that declare themselves, and the sorted `reason:stem` strings of what is refused."""
    found, problems = {}, []
    try:
        folder = sorted(n for n in os.listdir(READERS) if n.endswith('.py') and n != '__init__.py' and not n.startswith('_'))
        tools = sorted(n for n in os.listdir(HERE) if n.endswith('.py'))
    except OSError:
        return {}, ['folder-unreadable']
    for where, names, base in (('readers', folder, READERS), ('tools', tools, HERE)):
        for n in names:
            stem = n[:-3]
            value, why = _declaration(os.path.join(base, n))
            if why == 'too-large' and where == 'tools':      # a large file of tools/ that is not a reader is not our business
                continue
            if why:
                problems.append(f'{why}:{stem}')
            elif value is None:
                if where == 'readers':
                    problems.append(f'no-declaration:{stem}')
            elif stem in found:
                problems.append(f'duplicate:{stem}')
            else:
                bad = _check(stem, value, where)
                problems.extend(bad)
                if not bad:
                    found[stem] = (where, value)
    return found, sorted(problems)


def table_text(found):
    """The text of tools/aip/reader_table.py."""
    lines = [f'"""GENERATED by `{COMMAND}` from the DECLARATION in the header of each reader: never edited by hand (SOG-0741).',
             '',
             'The CLOSED table of the ENR readers, « identifier -> (module, contract) »: the identifier is the name of the file of the reader, the contract is the one it declares',
             '(`v1`, `v1-package`: a module of tools/aip/readers/; `legacy`: a module of tools/ written before the contract). To add a reader: write its DECLARATION, then run the command above.',
             '"""',
             'TABLE = {']
    for stem in sorted(found):
        where, value = found[stem]
        module = f'aip.readers.{stem}' if where == 'readers' else stem
        note = f"      # {value['note']}" if value.get('note') else ''
        lines.append(f"    '{stem}': ('{module}', '{value['contract']}'),{note}")
    lines.append('}')
    return '\n'.join(lines) + '\n'


def cases_text(found):
    """The text of tests/v3/reader_case_files.py."""
    names = sorted({c for _w, v in found.values() for c in v.get('cases', [])})
    lines = [f'"""GENERATED by `{COMMAND}` from the DECLARATION in the header of each reader: never edited by hand (SOG-0741).',
             '',
             'The case files of the readers (tests/v3/cases/<name>.py), named once, in the header of the reader they belong to; tests/v3/lib.py adds them to CASE_FILES.',
             '"""',
             'READER_CASE_FILES = (']
    lines += [f"    '{n}'," for n in names]
    lines.append(')')
    return '\n'.join(lines) + '\n'


def current(path):
    """The text of a generated file as it is written (line ends brought back to « \\n »: a working copy of Windows writes CRLF), None when it is missing."""
    try:
        with open(path, 'rb') as f:
            return f.read().decode('utf-8').replace('\r\n', '\n')
    except OSError:
        return None


def main(argv):
    check = '--check' in argv
    found, problems = read()
    if problems:
        print('reader tables: refused (' + ', '.join(problems) + ')')
        return 1
    want = ((OUT_TABLE, table_text(found)), (OUT_CASES, cases_text(found)))
    stale = [p for p, text in want if current(p) != text]
    if not stale:
        print('reader tables: up to date')
        return 0
    if check:
        print(f'reader tables: to regenerate ({COMMAND}): ' + ', '.join(os.path.relpath(p, ROOT).replace(os.sep, '/') for p in stale))
        return 1
    for p, text in want:
        if p in stale:
            with open(p, 'wb') as f:
                f.write(text.encode('utf-8'))
    print('reader tables: written (' + ', '.join(os.path.relpath(p, ROOT).replace(os.sep, '/') for p in stale) + ')')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
