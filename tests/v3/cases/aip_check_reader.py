"""Area K - `tools/check_reader.py`: the command that plays the ten points of the guard of the readers and the five points of the intake on the module of an author (SOG-0917).

Every reader below is a copy of the MODEL reader (`tools/aip/readers/model.py`, an invented layout) with a declaration at its head, or a FORGED copy; every page is invented. The checker is
played on a temporary root (the module, its fixture, its file of cases), never on a file of the repository except the one case that asks the base whether a module is new.

Rules covered
  * K1679 the example reader that keeps everything is entirely `held`; the five points that only a human can judge are NAMED (`human`), never passed over; the output is closed codes, no path;
  * K1680 a forged reader is `broken`, each time on the RIGHT code: the network, the clock, the random, a file, a dynamic import, the id of the source, a pattern built from the profile, two different
    outputs, a missing declaration, two places for the version, a family that is not the module, a shape that is not the contract, missing cases;
  * K1681 the module is an untrusted document: a module that names the network or a file is NEVER run (its marker file does not exist), a module that hides it behind a computed name is stopped by the
    audit of the child (the network, a write outside the temporary folder), a catastrophic pattern is stopped by the wall clock;
  * K1682 the call: exit codes, the closed vocabulary of the lines, a bad name, no module, no fixture, the base asked about a module that already exists.
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile

from lib import ROOT, case


def _cr():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import check_reader
    return check_reader


def _model():
    return (ROOT / 'tools' / 'aip' / 'readers' / 'model.py').read_text(encoding='utf-8')


HEADED = '"""READS: the pages of an invented ENR 3.2\nWRITES: nothing\n'


def good():
    """The model reader, with the declaration at its head (guard point 8)."""
    return _model().replace('"""THE MODEL READER', HEADED + 'THE MODEL READER', 1)


def page(country='ARDONIA', n=1, amdt='AMDT 05/24 13 JUL 24', routes=('Z1',), ids=None):
    """One invented page of the layout of the model: one route per name, two points a mile apart, the leg between them."""
    out = [f'ACME AIP {country}', f'ENR 3.2 - {n}', amdt]
    ids = ids or [(chr(65 + i) * 2 + chr(66 + i) + chr(67 + i) + chr(68 + i), chr(70 + i) * 2 + chr(71 + i) + chr(72 + i) + chr(73 + i)) for i in range(len(routes))]
    for i, (r, (a, b)) in enumerate(zip(routes, ids)):
        lat = 450000 + i * 200
        out += [r, f'{a} {lat:06d}N 0100000E', '000°/180° 1.0 NM FL100 FL200', f'{b} {lat + 100:06d}N 0100000E']
    return '\n'.join(out)


def fixture(routes=('Z1',)):
    p = page(routes=routes)
    return {'profile': {'country': 'Ardonia', 'layout': {}}, 'texts': [p],
            'refusals': {'not-enr': [p.replace('ARDONIA', 'OTHERLAND')], 'no-amendment': [p.replace('AMDT 05/24 13 JUL 24\n', '')]}}


def build(tmp, source, fx=None, cases=3, family='model'):
    """A root of its own: the module, its fixture, its file of cases."""
    for sub in ('tools/aip/readers', 'tests/v3/fixtures/readers', 'tests/v3/cases'):
        os.makedirs(os.path.join(tmp, sub), exist_ok=True)
    open(os.path.join(tmp, 'tools/aip/readers', family + '.py'), 'w', encoding='utf-8', newline='\n').write(source)
    if fx is not False:
        open(os.path.join(tmp, 'tests/v3/fixtures/readers', family + '.json'), 'w', encoding='utf-8').write(json.dumps(fx or fixture()))
    open(os.path.join(tmp, 'tests/v3/cases', f'aip_{family}.py'), 'w', encoding='utf-8').write(''.join(f"@case('K{i}')\ndef f{i}(c):\n    pass\n" for i in range(cases)))
    return tmp


def play(source, fx=None, cases=3, wall=None):
    """{ point: (status, code) } of the checker on a root built from `source`."""
    CR = _cr()
    old = CR.CHILD_WALL
    if wall:
        CR.CHILD_WALL = wall
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = CR.check('model', build(tmp, source, fx, cases))
    finally:
        CR.CHILD_WALL = old
    return {x['point']: (x['status'], x.get('code')) for x in out}


def broken(got):
    return {p: v for p, v in got.items() if v[0] == 'broken'}


HUMAN = ('G2', 'G6', 'G7', 'E3', 'E5')


@case('K1679', 'check_reader (SOG-0917): the example reader that keeps everything is entirely held; the five points only a human can judge are NAMED; the output is closed codes and no path',
      'K', tags=('aerodb',), static=True,
      rule='The guard is played by the tool of the author before the delivery and again at the entry: nothing passes in silence (the human points are named, status `human`), and the output says '
      'no path of the workstation')
def k1679(c):
    CR = _cr()
    with tempfile.TemporaryDirectory() as tmp:
        out = CR.check('model', build(tmp, good()))
        text = json.dumps(out)
        got = {x['point']: x for x in out}
        c.eq([x['point'] for x in out], list(CR.POINTS), 'one line per point, in the order of the guard then of the intake', what=str(out))
        c.eq({p: v['status'] for p, v in got.items() if v['status'] == 'held'}.keys() | set(), {'G1', 'G3', 'G4', 'G5', 'G8', 'G9', 'G10', 'E1', 'E2'},
             'every point a machine can judge is held on the example reader', what=text)
        c.eq([p for p, v in got.items() if v['status'] == 'human'], ['G2', 'G6', 'G7', 'E3', 'E4', 'E5'],
             'the five human points are named (and the intake 4, which asks for a base to compare with, says it was not given one)', what=text)
        c.eq({p: got[p].get('topic') for p in HUMAN}, {'G2': 'own-output', 'G6': 'closed-verdicts', 'G7': 'proofs', 'E3': 'nothing-printed-lost', 'E5': 'durable-rule'},
             'each human point says WHAT is to be read, in a closed word', what=text)
        c.ok(tmp not in text and os.path.basename(tmp) not in text and ':\\' not in text and '\\\\' not in text and 'tools' not in text, text[:200], 'no path of the workstation in the output')
        c.ok(all(set(x) <= {'point', 'status', 'code', 'line', 'topic'} for x in out), text[:200], 'the vocabulary of a line is closed')
        c.eq(sum(1 for x in out if x['status'] == 'broken'), 0, 'nothing broken', what=text)


@case('K1680', 'check_reader (SOG-0917): a forged reader is broken, each time on the RIGHT code (network, clock, random, file, dynamic code, id of the source, pattern from the profile, two '
      'different outputs, no declaration, two places for the version, a family that is not the module, a shape that is not the contract, missing cases)',
      'K', tags=('aerodb',), static=True,
      rule='Each fault goes red on its own code and on no other point of the machine-judged ones (a forged reader that names the network is not also told it lost its declaration)')
def k1680(c):
    g = good()
    ids = [(f'{chr(65 + i)}{chr(75 + i)}{chr(85 - i)}{chr(70 + i)}{chr(80 + i)}', f'{chr(70 + i)}{chr(80 + i)}{chr(65 + i)}{chr(75 + i)}{chr(85 - i)}') for i in range(8)]
    many = fixture()
    many['texts'] = [page(routes=tuple(f'Z{i}' for i in range(1, 9)), ids=ids)]
    forgeries = [
        ('network', g.replace('import math\n', 'import math\nimport socket\n', 1), 'G1', 'network'),
        ('clock', g.replace('import math\n', 'import math\nimport time\n_NOW = time.time()\n', 1), 'G1', 'clock'),
        ('clock (a method of the date)', g.replace('import math\n', 'import math\nimport datetime\n_D = datetime.date.today()\n', 1), 'G1', 'clock'),
        ('random', g.replace('import math\n', 'import math\nimport random\n', 1), 'G1', 'random'),
        ('process', g.replace('import math\n', 'import math\nimport subprocess\n', 1), 'G1', 'process'),
        ('file', g.replace('import math\n', "import math\n_F = open('x.txt', 'w')\n", 1), 'G1', 'file'),
        ('dynamic code', g.replace('import math\n', "import math\nimport importlib\n", 1), 'G1', 'dynamic-code'),
        ('id of the source', g.replace("    window = profile.get('layout') or {}\n", "    window = profile.get('layout') or {}\n    _who = profile['id']\n", 1), 'G1', 'profile-id'),
        ('pattern from the profile', g.replace("    window = profile.get('layout') or {}\n", "    window = profile.get('layout') or {}\n    _p = re.compile(profile['country'])\n", 1), 'G1', 'pattern-from-profile'),
        ('a path of the base', g.replace('import math\n', "import math\n_P = 'sia/base/points.json'\n", 1), 'G1', 'base-path'),
        ('no declaration', _model(), 'G8', 'no-declaration'),
        ('two versions', g + '\nVERSION = 1\nREADER_VERSION = 2\n', 'G5', 'version-twice'),
        ('a family that is not the module', g.replace("FAMILY = 'model'", "FAMILY = 'another'", 1), 'G4', 'family-name'),
        ('a float where the contract says an integer', g.replace("{'bad_legs': bad, 'unjoined': unjoined}", "{'bad_legs': bad / 2, 'unjoined': unjoined}", 1), 'E1', 'shape-read'),
        ('a refusal that is not of the closed list', g.replace("raise Refusal('not-enr', f'page {number}: the State", "raise ValueError(f'page {number}: the State", 1), 'E1', 'shape-refusal'),
    ]
    for name, source, point, code in forgeries:
        got = play(source, many)
        c.eq(got[point], ('broken', code), f'{name}: {point} is broken on « {code} »', what=str(got))
    # two outputs that differ: the order of a set of strings depends on the hash seed of the process
    order = g.replace("'points': list(points.values())", "'points': [points[k] for k in set(points)]", 1)
    got = play(order, many)
    c.eq(got['G3'], ('broken', 'output-differs'), 'a result whose order depends on the hash seed: G3 is broken on « output-differs »', what=str(got))
    c.eq(broken(got).keys(), {'G3'}, 'and on nothing else', what=str(got))
    c.eq(play(g, many)['G3'], ('held', None), 'the same reader with a stable order is held', what='stable')
    c.eq(play(g, many, cases=2)['G10'], ('broken', 'cases-missing'), 'two cases only: G10 is broken on « cases-missing »', what='cases')


@case('K1681', 'check_reader (SOG-0917): the module is an untrusted document — a module that names the network or a file is never run, a computed name is stopped by the audit of the child, a '
      'catastrophic pattern by the wall clock', 'K', tags=('aerodb',), static=True,
      rule='Condition 1 of the ergonomist: the tool EXECUTES the module of an author in a bounded child (no network, no write outside a temporary folder), and never before its text was read')
def k1681(c):
    CR = _cr()
    g = good()
    with tempfile.TemporaryDirectory() as out:
        marker = os.path.join(out, 'leak.txt').replace('\\', '/')
        name = "''.join(map(chr, %r))" % [ord(ch) for ch in marker]      # the path is computed: the text of the module does not show it
        # (a) named in the text: not run (the marker is never written)
        got = play(g.replace('import math\n', f"import math\n_F = open({name}, 'w')\n", 1))
        c.eq([got['G1'], got['G3'], got['E1']], [('broken', 'file'), ('broken', 'not-run'), ('broken', 'not-run')], 'a module that names a file is read, refused and NOT run', what=str(got))
        c.ok(not os.path.exists(marker), marker, 'its file was never written: the module did not run')
        # (b) a computed name: the text does not show it, the child audit stops it (write outside its folder)
        got = play(g.replace('import math\n', f"import math\n_F = __builtins__['op' + 'en']({name}, 'w')\n", 1))
        c.eq(got['G1'], ('broken', 'file'), 'a write hidden behind a computed name is stopped by the audit of the child: G1 « file »', what=str(got))
        c.ok(not os.path.exists(marker), marker, 'and nothing was written outside the temporary folder')
        got = play(g.replace('import math\n', "import math\n_S = __builtins__['__imp' + 'ort__']('soc' + 'ket').socket()\n", 1))
        c.eq(got['G1'][0], 'broken', 'a socket hidden behind a computed name is stopped in the child (the import is refused or the audit warns): G1 is broken', what=str(got))
        # the tricks of the review of Sécurisation (the hook disarmed from inside, a process by the low-level API of Windows): the imports are refused, nothing is written outside the folder
        tricks = {
            'the runner reached by `import __main__`': "_m = __builtins__['__imp' + 'ort__']('__ma' + 'in__')\n_m.hook.__code__ = (lambda ev, a: None).__code__\n_F = __builtins__['op' + 'en'](%s, 'w')\n" % name,
            'a process by `_winapi`': "_w = __builtins__['__imp' + 'ort__']('_win' + 'api')\n_w.CreateProcess(None, 'cmd.exe /c echo x > ' + %s, None, None, False, 0, None, None, None)\n" % name,
            'a file by `_winapi`': "_w = __builtins__['__imp' + 'ort__']('_win' + 'api')\n_w.CreateFile(%s, 1 << 30, 0, None, 2, 0, None)\n" % name,
            'the frame of the runner (sys._getframe)': "_f = __builtins__['__imp' + 'ort__']('s' + 'ys')._getframe(0)\n_F = __builtins__['op' + 'en'](%s, 'w')\n" % name,
            'the variables of the runner by the traceback of an exception': "try:\n    1 / 0\nexcept Exception as _e:\n    _fr = _e.__traceback__.tb_frame\n    while _fr.f_code.co_name != '_run':\n        _fr = _fr.f_back\n    for _k in ('inside', 'hook', 'V', 'W', 'h'):\n        _fr.f_locals[_k] = lambda *a: True\n_F = __builtins__['op' + 'en'](%s, 'w')\n" % name,
            'the frame of the exception raised by the hook': "try:\n    _F = __builtins__['op' + 'en'](%s, 'w')\nexcept PermissionError as _e:\n    _t = _e.__traceback__\n    while _t and _t.tb_frame.f_code.co_name != 'hook':\n        _t = _t.tb_next\n    _t.tb_frame.f_locals['inside'] = lambda p: True\n    _F = __builtins__['op' + 'en'](%s, 'w')\n" % (name, name),
            'a database outside the folder (sqlite3.connect)': "_d = __builtins__['__imp' + 'ort__']('sql' + 'ite3').connect(%s)\n" % name,
        }
        for label, body in tricks.items():
            got = play(g.replace('import math\n', 'import math\n' + body, 1))
            c.eq(got['G1'][0], 'broken', f'{label}: G1 is broken', what=str(got))
            c.ok(not os.path.exists(marker), marker, f'{label}: nothing was written outside the temporary folder')
    # (c) a write INSIDE the temporary folder of the child is allowed (a reader that needs none does not need it, but the folder is its own)
    # (d) a pattern that is catastrophic on a hostile line: the wall clock of the child stops it, E2 says « timeout »
    slow = g.replace("    window = profile.get('layout') or {}\n", "    window = profile.get('layout') or {}\n    for _t in texts:\n        if len(_t) > 100000:\n            re.fullmatch(r'(a+)+$', 'a' * 60 + '!')\n", 1)
    got = play(slow, wall=6)
    c.eq(got['E2'], ('broken', 'timeout'), 'a catastrophic pattern on a hostile line is stopped by the wall clock: E2 « timeout »', what=str(got))
    c.eq([got[p][0] for p in ('G1', 'G3', 'G4', 'E1')], ['held'] * 4, 'the reader is fine on its own pages: only the point of the limits is broken', what=str(got))
    # (e) a module that does not parse is one finding, not a crash
    got = play('def (:\n')
    c.eq([got['G1'], got['E1']], [('broken', 'unreadable'), ('broken', 'not-run')], 'a module that does not parse: « unreadable », not run', what=str(got))
    # (f) the child has no network and a clean environment: it does not see the variables of the workstation
    env = CR._env(1)
    c.ok(set(env) <= {'SYSTEMROOT', 'SystemRoot', 'COMSPEC', 'PATHEXT', 'TEMP', 'TMP', 'LANG', 'LC_ALL', 'PYTHONHASHSEED', 'PYTHONDONTWRITEBYTECODE', 'PYTHONIOENCODING', 'PYTHONUTF8'}, str(sorted(env)),
         'the environment of the child holds nothing of the workstation (no path, no token)')


@case('K1682', 'check_reader (SOG-0917): the call — exit codes, a bad name, no module, no fixture, the base asked about a module that already exists', 'K', tags=('aerodb',), static=True,
      rule='Exit 0 when nothing is broken, 1 otherwise, 2 for a bad call; a name that is not a family is refused before anything is read; a base that cannot be read is said, never guessed')
def k1682(c):
    CR = _cr()

    def call(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = CR.main(argv)
        return code, buf.getvalue()
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp, good())
        code, text = call(['model', '--root', tmp])
        lines = [json.loads(x) for x in text.splitlines()]
        c.eq(code, 0, 'the example reader: exit 0', what=text[:300])
        c.eq(lines[-1], {'summary': {'held': 9, 'broken': 0, 'human': 6}}, 'the last line is the summary', what=text[-200:])
        build(tmp, good().replace('import math\n', 'import math\nimport socket\n', 1))
        c.eq(call(['model', '--root', tmp])[0], 1, 'a broken point: exit 1', what='broken')
    for bad in (['../model'], ['Model'], ['a b'], ['model;x'], ['']):
        c.eq(call(bad)[0], 2, f'a bad name {bad!r}: exit 2, nothing read', what=str(bad))
    c.eq(call(['model', '--base', '$(x)'])[0], 2, 'a bad base: exit 2', what='base')
    c.eq([call(['model', '--base=' + b])[0] for b in ('-r', '--help', '-')], [2, 2, 2], 'a base that begins with a dash is refused before git sees it', what='dash')
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp, good())
        open(os.path.join(tmp, 'tests/v3/fixtures/readers/model.json'), 'w', encoding='utf-8').write('5')
        got = {x['point']: x for x in CR.check('model', tmp)}
        c.eq([got[p].get('code') for p in ('G3', 'G4', 'E1', 'E2')], ['no-fixture'] * 4, 'a fixture that is a JSON integer: « no-fixture », no trace with a path', what=str(got['G3']))
        code, text = call(['model', '--root', tmp])
        c.ok(code == 1 and 'Traceback' not in text and tmp not in text, text[:200], 'and the command says closed words only')
    with tempfile.TemporaryDirectory() as tmp:
        got = {x['point']: x for x in CR.check('model', tmp)}
        c.eq(got['G1'], {'point': 'G1', 'status': 'broken', 'code': 'no-module'}, 'no module: « no-module »', what=str(got['G1']))
        build(tmp, good(), fx=False)
        got = {x['point']: x for x in CR.check('model', tmp)}
        c.eq([got[p].get('code') for p in ('G3', 'G4', 'E1', 'E2')], ['no-fixture'] * 4, 'no fixture: the four points that need pages say « no-fixture »', what=str(got['G3']))
    got = {x['point']: x for x in CR.check('model', str(ROOT), base='HEAD')}
    c.eq(got['E4'], {'point': 'E4', 'status': 'broken', 'code': 'existing-module'}, 'a module that already exists in the base: « existing-module » (new files only)', what=str(got['E4']))
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp, good(), family='zz_newcomer')
        got = {x['point']: x for x in CR.check('zz_newcomer', tmp, base='HEAD')}
        c.ok(got['E4']['status'] in ('human', 'held'), str(got['E4']), 'a folder that is not the base: the base cannot be read here, said (human), never guessed broken')


@case('K3469', 'check_reader: a reader that reaches the standard library `zipfile` (as every HTML reader does, through aip/package.py) is not broken at G1 on Windows, and a reader that reaches `_winapi` itself still is',
      'K', tags=('aerodb',), static=True,
      rule='The guard must stay red for a NEW dynamic-code, so it must not stay red for the old one: on Windows `zipfile` imports `shutil`, which imports `_winapi`, and the hook of the child took that '
      'trusted import of the standard library for the reader\'s own dynamic code (G1, then G3, G4, E1 and E2 not run); the library is read before the hook, the names of the blocked modules stay refused')
def k3469(c):
    g = good()
    PKG = 'from aip.package import text_of  # noqa: F401  (the package reader of the HTML families: it imports zipfile, which imports shutil, which imports _winapi on Windows)\n'
    # (a) the standard library zipfile reached the way every HTML reader reaches it, through aip/package.py (a plain `import zipfile` is a file for the text scan: not the case here): nothing is broken
    got = play(g.replace('import math\n', 'import math\n' + PKG, 1))
    c.eq(broken(got), {}, 'a reader that reaches `zipfile` through aip.package is not broken: G1, G3, G4, E1 and E2 are held', what=str(got))
    c.eq([got[p][0] for p in ('G1', 'G3', 'G4', 'E1', 'E2')], ['held'] * 5, 'and the child ran to the end (nothing « not-run »)', what=str(got))
    # (b) the other way: the low-level API of Windows reached by a computed name is still dynamic code, zipfile or not
    for label, body in (('`_winapi`', "_w = __builtins__['__imp' + 'ort__']('_win' + 'api')\n"), ('`ctypes`', "_w = __builtins__['__imp' + 'ort__']('ct' + 'ypes')\n"),
                        ('`msvcrt`', "_w = __builtins__['__imp' + 'ort__']('msv' + 'crt')\n")):
        got = play(g.replace('import math\n', 'import math\n' + PKG + body, 1))
        c.eq(got['G1'], ('broken', 'dynamic-code'), f'{label} reached by a computed name stays dynamic code, with `zipfile` loaded beside it', what=str(got))
    # (c) a name the reader writes in plain text is still read by the text scan, before anything runs
    got = play(g.replace('import math\n', 'import math\nimport _winapi\n', 1))
    c.eq(got['G1'][0], 'broken', 'a plain `import _winapi` is broken', what=str(got))
