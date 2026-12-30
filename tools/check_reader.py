"""`python tools/check_reader.py <family> [--root DIR] [--base REF]` — plays, BEFORE the delivery, the ten points of the guard of the readers and the five points of the intake on the module
`tools/aip/readers/<family>.py` of an author (frame/aerodb/SPEC.md § 5 octies, « The guard of the readers: ten points » and « Intake without a second reading: the five points »). The author's tool plays it
before it delivers; the integration plays it again at the entry.

WHAT IT IS, AND WHAT IT IS NOT. It catches the ERRORS OF AN HONEST AUTHOR (a forgotten import, a clock, an order that depends on the hash seed, a shape that is not the contract); it WARNS. It is not a
barrier against a hostile module that cheats: a held point proves nothing against such a module. A module of a third party is READ BY A HUMAN before it is run anywhere, with or without this tool.
The measures it takes anyway, cheap and without pretending to close the rest:

  * the module is read as text (`ast`) first, and the tool does not start it when that text names the network, a process, a file or dynamic code;
  * it otherwise runs in a bounded child process (a clean environment, an empty temporary folder as its working folder, wall-clock, output and temporary-folder bounds, an audit hook that warns of a
    network, a process, a write outside the temporary folder, and some imports and frame tricks), twice with different hash seeds and once at the limit;
  * the answer of the child is taken as it says it: a hostile module can forge it (it shares the process of the runner).
The invented pages it is played on are the author's fixture `tests/v3/fixtures/readers/<family>.json` (never a page of a user).

The OUTPUT is one JSON line per point, in a CLOSED vocabulary and with NO path of the workstation: `{"point": "G1", "status": "held" | "broken" | "human", "code": <closed code>, "line": <int>}`, then one
line `{"summary": {...}}`. The five points that only a human can judge (guards 2, 6 and 7, intakes 3 and 5) are NAMED, status `human`, never passed over in silence. Exit code 0 when nothing is broken, 1
otherwise, 2 for a bad call. Standard library only; this tool never reads the base, the network or `data/`.

READS: the module of the reader, its fixture and its file of cases (text only)
WRITES: nothing (a temporary folder of its own, removed at the end)
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safe_json  # noqa: E402  (the ONE bounded reader of the JSON of tools/: K469)
HELD, BROKEN, HUMAN = 'held', 'broken', 'human'
POINTS = ('G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'G8', 'G9', 'G10', 'E1', 'E2', 'E3', 'E4', 'E5')
HUMAN_POINTS = {'G2': 'own-output', 'G6': 'closed-verdicts', 'G7': 'proofs', 'E3': 'nothing-printed-lost', 'E5': 'durable-rule'}
FAMILY = re.compile(r'[a-z][a-z0-9_]{1,40}\Z', re.A)
MAX_SOURCE = 400_000          # bytes of the module read as text
CHILD_WALL = 40               # seconds a child may run
MAX_OUT = 8_000_000           # bytes a child may say
MAX_TMP = 16_000_000          # bytes a child may leave in its temporary folder
MAX_PAGES_BOUND = 2000
MIN_CASES = 3

# the closed codes of the point G1 (pure): what a module names that it may not
NETWORK = {'socket', 'ssl', 'http', 'urllib', 'urllib3', 'requests', 'ftplib', 'smtplib', 'poplib', 'imaplib', 'telnetlib', 'xmlrpc', 'asyncio', 'select', 'selectors', 'socketserver', 'webbrowser',
           'wsgiref'}
PROCESS = {'subprocess', 'multiprocessing', 'pty', 'signal', 'concurrent', 'threading', 'sched'}
CLOCK = {'time', 'timeit'}
RANDOM = {'random', 'secrets', 'uuid'}
FILE = {'pathlib', 'shutil', 'tempfile', 'glob', 'io', 'fileinput', 'zipfile', 'tarfile', 'gzip', 'bz2', 'lzma', 'sqlite3', 'shelve', 'dbm', 'mmap', 'fcntl', 'logging', 'locale'}
DYNAMIC = {'importlib', 'pkgutil', 'runpy', 'imp', 'code', 'codeop', 'ctypes', 'cffi', 'pickle', 'marshal', 'builtins', 'gc', 'inspect'}
CLOCK_METHODS = {'today', 'now', 'utcnow', 'fromtimestamp', 'utcfromtimestamp', 'monotonic', 'perf_counter', 'time_ns', 'strftime_now'}
BUILTIN_CODE = {'eval': 'dynamic-code', 'exec': 'dynamic-code', 'compile': 'dynamic-code', '__import__': 'dynamic-code', 'open': 'file', 'input': 'file', 'breakpoint': 'process'}
OS_OK = {'path', 'sep', 'linesep'}
SYS_OK = {'path'}
PROFILE_IDS = {'id', 'zone', 'reader'}
RE_FUNCS = {'compile', 'match', 'fullmatch', 'search', 'sub', 'subn', 'findall', 'finditer', 'split'}
BASE_PATH = re.compile(r'(^|[\\/])(data|sia|proc|local|cache|charts)[\\/]|^[A-Za-z]:[\\/]|^/[A-Za-z]{2,}/')


def _kind(name):
    top = name.split('.')[0]
    for code, names in (('network', NETWORK), ('process', PROCESS), ('clock', CLOCK), ('random', RANDOM), ('file', FILE), ('dynamic-code', DYNAMIC)):
        if top in names:
            return code
    return None


def _docstrings(tree):
    """The ids of the string nodes that are docstrings (their words are prose, never a path or a pattern)."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                out.add(id(first.value))
    return out


def static(source):
    """{ findings: [(code, line)], versions: n, declared: bool } of the text of a module (never run here). A module that does not parse is one finding, `unreadable`."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RuntimeError, MemoryError):      # RuntimeError: a source nested past the parser's depth raises RecursionError, its subclass
        return {'findings': [('unreadable', 1)], 'versions': 0, 'declared': False}
    found, doc = [], _docstrings(tree)
    top_names = {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    top_names |= {n.target.id for n in tree.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}

    def pattern_ok(e):
        if isinstance(e, ast.Constant):
            return isinstance(e.value, (str, bytes))
        if isinstance(e, ast.Name):
            return e.id in top_names
        if isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add):
            return pattern_ok(e.left) and pattern_ok(e.right)
        return False

    for node in ast.walk(tree):
        line = getattr(node, 'lineno', 1)
        if isinstance(node, ast.Import):
            for a in node.names:
                code = _kind(a.name)
                if code:
                    found.append((code, line))
        elif isinstance(node, ast.ImportFrom):
            top = (node.module or '').split('.')[0]
            if node.level:
                found.append(('dynamic-code', line))     # a relative import: the module is read as it stands, in a folder of its own
            elif top == 'sys':
                for a in node.names:
                    if a.name not in SYS_OK:
                        found.append(('dynamic-code', line))
            elif top == 'os':
                for a in node.names:
                    if a.name not in OS_OK:
                        found.append(('file', line))
            elif top == 'datetime':
                for a in node.names:
                    if a.name in CLOCK_METHODS:
                        found.append(('clock', line))
            elif _kind(top):
                found.append((_kind(top), line))
        elif isinstance(node, ast.Attribute):
            base = node.value.id if isinstance(node.value, ast.Name) else None
            if base == 'os' and node.attr not in OS_OK:
                found.append(('process' if node.attr in ('system', 'popen', 'fork', 'kill', 'startfile') or node.attr.startswith(('exec', 'spawn')) else 'file', line))
            elif base == 'sys' and node.attr not in SYS_OK:
                found.append(('dynamic-code', line))
            elif node.attr in CLOCK_METHODS:
                found.append(('clock', line))
            elif node.attr in ('read_text', 'write_text', 'read_bytes', 'write_bytes', 'unlink', 'mkdir', 'rmdir', 'rename', 'touch'):
                found.append(('file', line))
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in BUILTIN_CODE:
                found.append((BUILTIN_CODE[f.id], line))
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == 're' and f.attr in RE_FUNCS and node.args and not pattern_ok(node.args[0]):
                found.append(('pattern-from-profile', line))
            if isinstance(f, ast.Attribute) and f.attr == 'get' and isinstance(f.value, ast.Name) and f.value.id == 'profile' and node.args and isinstance(node.args[0], ast.Constant) \
                    and node.args[0].value in PROFILE_IDS:
                found.append(('profile-id', line))
        elif isinstance(node, ast.Subscript):
            if isinstance(node.value, ast.Name) and node.value.id == 'profile' and isinstance(node.slice, ast.Constant) and node.slice.value in PROFILE_IDS:
                found.append(('profile-id', line))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc and BASE_PATH.search(node.value) and len(node.value) < 200:
            found.append(('base-path', line))
    versions = sum(1 for n in ast.walk(tree) if isinstance(n, (ast.Assign, ast.AnnAssign)) for t in (n.targets if isinstance(n, ast.Assign) else [n.target])
                   if isinstance(t, ast.Name) and re.search(r'VERSION', t.id, re.I))
    head = ast.get_docstring(tree, clean=False) or ''
    declared = bool(re.search(r'^\s*READS:\s*\S', head, re.M)) and bool(re.search(r'^\s*WRITES:\s*\S', head, re.M))
    return {'findings': sorted(set(found), key=lambda x: (x[1], x[0])), 'versions': versions, 'declared': declared}


# the program of the child: an audit hook first, then the module, then the pages of the fixture; it says ONE JSON document on its standard output and nothing else
RUNNER = r'''
import sys
BLOCK = ('__main__', '_winapi', '_ctypes', 'ctypes', 'gc', '_posixsubprocess', 'subprocess', '_socket', 'socket', 'multiprocessing', 'msvcrt', 'winreg')
def make(tmp):
    import os
    V = []
    W = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
    def inside(p):
        try:
            return os.path.commonpath([os.path.realpath(p), tmp]) == tmp
        except Exception:
            return False
    def hook(ev, args):
        code = None
        if ev.startswith('socket.'):
            code = 'network'
        elif ev in ('subprocess.Popen', 'os.system', 'os.exec', 'os.spawn', 'os.posix_spawn', 'os.fork', 'os.forkpty', 'os.startfile'):
            code = 'process'
        elif ev in ('ctypes.dlopen', 'ctypes.call_function', 'ctypes.cdata'):
            code = 'dynamic-code'
        elif ev == 'open':
            path, mode, flags = args
            write = any(c in (mode or '') for c in 'wax+') if mode else bool((flags or 0) & W)
            if write and not (isinstance(path, (str, bytes, os.PathLike)) and inside(path)):
                code = 'file'
        elif ev in ('os.remove', 'os.rename', 'os.rmdir', 'os.mkdir', 'os.truncate', 'os.chmod', 'os.symlink', 'os.link', 'shutil.rmtree', 'shutil.copyfile', 'shutil.move', 'os.utime', 'sqlite3.connect'):
            if not (args and isinstance(args[0], (str, bytes, os.PathLike)) and inside(args[0])):
                code = 'file'
        if not code and (ev.startswith(('_winapi.', 'winreg.', 'ctypes.', 'msvcrt.')) or ev in ('function.__setattr__', 'code.__new__', 'sys._getframe', 'sys._current_frames', 'sys.settrace', 'sys.setprofile')):
            code = 'dynamic-code'
        if not code and ev == 'import' and args and args[0] in BLOCK:
            code = 'dynamic-code'
        if code:      # the child ENDS here, saying the code: no exception is raised, so no frame of the hook is left for the module to catch and rewrite
            os.write(1, ('{"violations": ["%s"]}' % code).encode())
            os._exit(3)
    return hook, V
def _run():
    import json, os, sys, importlib.util
    sys.dont_write_bytecode = True
    sys.path.insert(0, sys.argv[1])      # the folder of tools/, given by the parent: the ONE bounded reader of JSON (K469) reads the spec too
    import safe_json
    spec, _why = safe_json.loads(sys.stdin.read())
    if _why:
        sys.exit(2)
    import zipfile      # trusted standard library, read BEFORE the hook, as aip.common is: the readers reach it through aip/package.py, and on Windows its shutil imports _winapi, which the hook would take for the reader's own
    tmp = os.path.realpath(os.getcwd())
    h, V = make(tmp)
    sys.addaudithook(h)
    del h
    sys.path.insert(0, spec['tools'])
    import aip.common as common
    try:
        import eaip_annexe15
    except ImportError:
        pass
    for _n in BLOCK:      # an import of these names, by any route, fails, even when the module was already loaded by trusted code
        sys.modules[_n] = None
    u = importlib.util.spec_from_file_location('reader_under_check', spec['module'])
    mod = importlib.util.module_from_spec(u)
    sys.modules.pop('__main__', None)      # the runner is out of reach of an `import __main__`
    out = {'violations': V}
    def call(fn, *a, **k):
        try:
            return {'ok': fn(*a, **k)}
        except BaseException as e:
            return {'err': type(e).__name__, 'reason': getattr(e, 'reason', None) if isinstance(e, common.Refusal) else None, 'refusal': isinstance(e, common.Refusal)}
    def dump(x):
        v, why = safe_json.loads(json.dumps(x, sort_keys=True, ensure_ascii=True, allow_nan=False))
        if why:
            raise ValueError('unreadable')
        return v
    try:
        u.loader.exec_module(mod)
    except BaseException as e:
        out['load'] = type(e).__name__
        print(json.dumps(out)); sys.exit(0)
    fx, pk = spec['fixture'], spec['package']
    profile = fx.get('profile', {})
    pages = fx.get('members' if pk else 'texts')
    out['family'] = getattr(mod, 'FAMILY', None)
    out['max_pages'] = getattr(mod, 'MAX_PAGES', None)
    def run(pages_):
        res = {}
        for name in ('identify', 'read'):
            fn = getattr(mod, name, None)
            if not callable(fn):
                res[name] = {'err': 'missing', 'refusal': False}
                continue
            r = call(fn, pages_, profile)
            if 'ok' in r:
                try:
                    r = {'ok': dump(r['ok'])}
                except (TypeError, ValueError, OverflowError, RuntimeError):      # RuntimeError: an output nested too deep to dump raises RecursionError, its subclass
                    r = {'err': 'non-serialisable', 'refusal': False}
            res[name] = r
        return res
    if spec['mode'] == 'main':
        out['run'] = run(pages)
        out['refusals'] = {k: run(v)['identify'] for k, v in (fx.get('refusals') or {}).items()}
    else:
        n = out['max_pages'] if isinstance(out['max_pages'], int) and 1 <= out['max_pages'] <= 2000 else 1
        if not pk:
            big = [pages[i % len(pages)] for i in range(n)] if pages else []
            r = run(big)
            out['limit'] = {'bytes': len(json.dumps(r)), 'errs': [r[k].get('err') for k in r if 'err' in r[k]], 'refusals': [r[k].get('refusal') for k in r if 'err' in r[k]]}
            hostile = ['A' * 200000, ' '.join(['1'] * 60000), 'A ' * 100000 + '!']
            r2 = run(hostile)
            out['hostile'] = {'errs': [r2[k].get('err') for k in r2 if 'err' in r2[k]], 'refusals': [r2[k].get('refusal') for k in r2 if 'err' in r2[k]]}
        else:
            out['limit'] = {'bytes': 0, 'errs': [], 'refusals': []}
            out['hostile'] = {'errs': [], 'refusals': []}
    print(json.dumps(out, sort_keys=True))

_run()
'''


def _env(seed):
    keep = {k: v for k, v in os.environ.items() if k in ('SYSTEMROOT', 'SystemRoot', 'COMSPEC', 'PATHEXT', 'TEMP', 'TMP', 'LANG', 'LC_ALL')}
    keep.update({'PYTHONHASHSEED': str(seed), 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONIOENCODING': 'utf-8', 'PYTHONUTF8': '1'})
    return keep


def _tree(folder):
    """The bytes under a folder (files only; a link is not followed)."""
    total = 0
    for base, _, files in os.walk(folder):
        for f in files:
            try:
                total += os.lstat(os.path.join(base, f)).st_size
            except OSError:
                pass
    return total


def child(module, fixture, package, mode, seed):
    """Runs the module in a bounded child: { ok: document } or { code: 'timeout' | 'crash' | 'too-much-output' | 'unreadable-output' }. Nothing but the temporary folder is writable."""
    with tempfile.TemporaryDirectory(prefix='check_reader_') as tmp:
        spec = json.dumps({'tools': HERE, 'module': module, 'fixture': fixture, 'package': package, 'mode': mode})
        out_path = os.path.join(tmp, '.stdout')
        with open(out_path, 'wb') as out:
            p = subprocess.Popen([sys.executable, '-s', '-c', RUNNER, HERE], stdin=subprocess.PIPE, stdout=out, stderr=subprocess.DEVNULL, cwd=tmp, env=_env(seed))
            try:
                p.stdin.write(spec.encode('utf-8'))
                p.stdin.close()
            except OSError:
                pass
            deadline = time.monotonic() + CHILD_WALL
            while p.poll() is None:
                if time.monotonic() > deadline or os.path.getsize(out_path) > MAX_OUT or _tree(tmp) > MAX_TMP:
                    late = time.monotonic() > deadline
                    p.kill()
                    p.wait()
                    return {'code': 'timeout' if late else 'too-much-output'}
                time.sleep(.05)
        if os.path.getsize(out_path) > MAX_OUT:
            return {'code': 'too-much-output'}
        raw = open(out_path, 'rb').read()
    if p.returncode == 3 and raw.strip():      # the audit of the child ended it on a violation and said which
        said, why = safe_json.loads_strict(raw, MAX_OUT)
        if not why and isinstance(said, dict) and list(said) == ['violations'] and said['violations'] and said['violations'][0] in ('network', 'process', 'dynamic-code', 'file'):
            return {'ok': said, 'raw': raw}
    if p.returncode != 0 or not raw.strip():
        return {'code': 'crash'}
    said, why = safe_json.loads_strict(raw, MAX_OUT)
    return {'code': 'unreadable-output'} if why else {'ok': said, 'raw': raw}


def _iso(day):
    return isinstance(day, str) and re.fullmatch(r'20\d\d-\d\d-\d\d', day, re.A) is not None


def _shape(run, package):
    """The code of the first fault of the shape of the answers (contract `v1` / `v1-package`), or None."""
    ident, rd = run.get('identify', {}), run.get('read', {})
    if 'ok' not in ident:
        return None if ident.get('refusal') else 'shape-identify'
    d = ident['ok']
    if not isinstance(d, dict) or set(d) != ({'latest', 'pages'} if package else {'part', 'pages', 'amendments', 'latest'}):
        return 'shape-identify'
    latest = d['latest']
    if not isinstance(latest, dict) or set(latest) != {'date', 'amdt'} or not isinstance(d['pages'], int):
        return 'shape-identify'
    if not package:
        if not isinstance(d['amendments'], list) or any(not isinstance(a, dict) or set(a) != {'page', 'date', 'amdt'} for a in d['amendments']):
            return 'shape-identify'
    if 'ok' not in rd:
        return None if rd.get('refusal') else 'shape-read'
    r = rd['ok']
    if not isinstance(r, dict) or not {'points', 'segments', 'stats'} <= set(r) or not set(r) <= {'points', 'segments', 'extra', 'stats'}:
        return 'shape-read'
    if not isinstance(r['points'], list) or not isinstance(r['segments'], list) or not isinstance(r['stats'], dict):
        return 'shape-read'
    if any(not isinstance(p, dict) or not {'id', 'lat', 'lon'} <= set(p) or not set(p) <= {'id', 'lat', 'lon', 'remarks', 'fraRelevance', 'page'} for p in r['points']):
        return 'shape-read'
    if any(not isinstance(v, int) or isinstance(v, bool) for v in r['stats'].values()):
        return 'shape-read'
    if any(not isinstance(s, dict) or not {'route', 'a', 'b'} <= set(s) for s in r['segments']):
        return 'shape-read'
    return None


def check(family, root, base=None):
    """The list of the answers, one per point, in the order of POINTS."""
    res = {p: {'point': p} for p in POINTS}

    def say(point, status, code=None, line=None):
        res[point].update(status=status)
        if code:
            res[point]['code'] = code
        if line:
            res[point]['line'] = line

    for point, topic in HUMAN_POINTS.items():
        say(point, HUMAN, 'to-read')
        res[point]['topic'] = topic
    module = os.path.join(root, 'tools', 'aip', 'readers', family + '.py')
    fixture_path = os.path.join(root, 'tests', 'v3', 'fixtures', 'readers', family + '.json')
    cases_path = os.path.join(root, 'tests', 'v3', 'cases', 'aip_' + family + '.py')
    try:
        if os.path.getsize(module) > MAX_SOURCE:
            raise OSError('too large')
        source = open(module, 'rb').read().decode('utf-8')
    except (OSError, UnicodeDecodeError):
        for p in POINTS:
            if p not in HUMAN_POINTS:
                say(p, BROKEN, 'no-module')
        return [res[p] for p in POINTS]
    st = static(source)
    first = {}
    for code, line in st['findings']:
        first.setdefault(code, line)
    # G1 pure / G9 no write: what the text says
    if st['findings']:
        code, line = st['findings'][0]
        say('G1', BROKEN, code, line)
    else:
        say('G1', HELD)
    files = [(c, l) for c, l in st['findings'] if c == 'file']
    say('G9', BROKEN, 'file', files[0][1]) if files else say('G9', HELD)
    # G5 version in ONE place / G8 declaration at the head / G10 three cases
    say('G5', BROKEN, 'version-twice') if st['versions'] > 1 else say('G5', HELD)
    say('G8', HELD) if st['declared'] else say('G8', BROKEN, 'no-declaration')
    try:
        n_cases = len(re.findall(r'^@case\(', open(cases_path, encoding='utf-8').read(MAX_SOURCE * 4), re.M))
    except (OSError, UnicodeDecodeError):
        n_cases = 0
    say('G10', HELD) if n_cases >= MIN_CASES else say('G10', BROKEN, 'cases-missing')
    # E4: new files only (the module is not in the base given)
    if base is None:
        say('E4', HUMAN, 'no-base-given')
        res['E4']['topic'] = 'new-files-only'
    else:
        try:
            ls = subprocess.run(['git', '-C', root, 'ls-tree', '--name-only', base, '--', f'tools/aip/readers/{family}.py'], capture_output=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            ls = None
        if ls is None or ls.returncode != 0:
            say('E4', HUMAN, 'no-base-given')      # the base cannot be read here: said, never guessed
            res['E4']['topic'] = 'new-files-only'
        elif ls.stdout.strip():
            say('E4', BROKEN, 'existing-module')
        else:
            say('E4', HELD)
    # the runs: only when the text names nothing dangerous
    danger = {'network', 'process', 'file', 'dynamic-code', 'unreadable'}
    runs = ('G3', 'G4', 'E1', 'E2')
    if any(c in danger for c, _ in st['findings']):
        for p in runs:
            say(p, BROKEN, 'not-run')
        return [res[p] for p in POINTS]
    try:
        fixture = safe_json.load(fixture_path, MAX_SOURCE)      # bounded twice, never raises: a missing, too large or unreadable fixture is not a dict
        if not isinstance(fixture, dict):
            raise ValueError('shape')
        package = 'members' in fixture
        if not isinstance(fixture.get('members' if package else 'texts'), (list, dict)) or not fixture.get('profile'):
            raise ValueError('shape')
    except (OSError, ValueError, UnicodeDecodeError):
        for p in runs:
            say(p, BROKEN, 'no-fixture')
        return [res[p] for p in POINTS]
    a = child(module, fixture, package, 'main', 1)
    b = child(module, fixture, package, 'main', 2)
    lim = child(module, fixture, package, 'limit', 1)
    if 'ok' not in a or 'ok' not in b:
        for p in ('G3', 'G4', 'E1'):
            say(p, BROKEN, (a if 'ok' not in a else b)['code'])
    else:
        A = a['ok']
        if A.get('load') or A['violations'] or b['ok']['violations']:
            code = (A['violations'] or b['ok']['violations'] or ['load-failed'])[0]
            say('G1', BROKEN, code) if res['G1']['status'] == HELD else None
            for p in ('G3', 'G4', 'E1'):
                say(p, BROKEN, 'not-run')
        else:
            say('G3', HELD) if a['raw'] == b['raw'] else say('G3', BROKEN, 'output-differs')
            ident = A['run'].get('identify', {})
            latest = (ident.get('ok') or {}).get('latest') if isinstance(ident.get('ok'), dict) else None
            if A.get('family') != family:
                say('G4', BROKEN, 'family-name')
            elif not (isinstance(latest, dict) and _iso(latest.get('date'))):
                say('G4', BROKEN, 'no-cycle')
            else:
                say('G4', HELD)
            shape = _shape(A['run'], package)
            if shape is None:
                for k, v in (fixture.get('refusals') or {}).items():
                    got = A['refusals'].get(k, {})
                    if not (got.get('refusal') and got.get('reason') == k):
                        shape = 'shape-refusal'
                        break
            if shape is None and any(r.get('err') and not r.get('refusal') for r in A['run'].values()):
                shape = 'shape-read'
            say('E1', BROKEN, shape) if shape else say('E1', HELD)
    if 'ok' not in lim:
        say('E2', BROKEN, lim['code'])
    else:
        L = lim['ok']
        mp = L.get('max_pages')
        if L.get('load') or L['violations']:
            say('E2', BROKEN, 'not-run')
        elif not (isinstance(mp, int) and not isinstance(mp, bool) and 1 <= mp <= MAX_PAGES_BOUND):
            say('E2', BROKEN, 'max-pages')
        elif L['limit']['bytes'] > MAX_OUT // 2:
            say('E2', BROKEN, 'unbounded-output')
        elif any(not r for r in L['limit']['refusals'] + L['hostile']['refusals']):
            say('E2', BROKEN, 'limit-crash')
        else:
            say('E2', HELD)
    return [res[p] for p in POINTS]


def main(argv=None):
    ap = argparse.ArgumentParser(prog='check_reader', description=__doc__.split('\n')[0])
    ap.add_argument('family')
    ap.add_argument('--root', default=os.path.dirname(HERE))
    ap.add_argument('--base', default=None)
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    if not FAMILY.fullmatch(a.family) or (a.base is not None and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,79}', a.base)):
        print(json.dumps({'error': 'bad-call'}))
        return 2
    try:
        out = check(a.family, os.path.abspath(a.root), a.base)
    except Exception:      # a trace would carry a path of the workstation: the output says one closed word
        print(json.dumps({'error': 'internal'}))
        return 2
    for line in out:
        print(json.dumps(line, sort_keys=True))
    count = {s: sum(1 for x in out if x['status'] == s) for s in (HELD, BROKEN, HUMAN)}
    print(json.dumps({'summary': count}, sort_keys=True))
    return 1 if count[BROKEN] else 0


if __name__ == '__main__':
    sys.exit(main())
