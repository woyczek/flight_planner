"""The readers of a changed helper of the cases: `--changed` / `--for` replay the cases that USE what changed in a case module (PLAN.md section M).

A module of cases (`tests/v3/cases/*.py`) is read by the other modules of cases: `cases/data.py` holds the fake launcher (`_launcher`) that 255 cases of nine files go
through, `cases/maps_recode.py` the fixtures of the Map, and so on.  The map of `domains.py` sends `tests/**` to the static cases (area I) only, so a change of such a
helper replayed none of the cases that use it (12 Dec 2026, rule « a file read elsewhere: its readers are replayed »).

The rule here is computed, never written by hand:
  1. the names of the helpers (a function that is not a case, a class, a module constant) whose syntax tree changed in a changed module of cases — against the merge base
     of `--changed <base>`; for `--for <path>` (no base) every helper of the file; a new module: every helper of it;
  2. the closure: a helper that mentions a changed name (a name, or the attribute of a module imported by `importlib`: `D._launcher`) is changed too, from every file of cases;
  3. the cases whose body mentions a name of that closure.
The match is by NAME: two helpers of the same name in two files are one (more cases than needed, never fewer).  A comment or a reformatting changes no tree: nothing is replayed.
Standard library only; it reads the files, runs nothing (git only, for the old version of a file).
"""
import ast
import subprocess
import warnings
from pathlib import Path

CASES = 'tests/v3/cases/'


def _is_case(node):
    """True for a function decorated `@case(...)`."""
    return isinstance(node, ast.FunctionDef) and any(isinstance(d, ast.Call) and getattr(d.func, 'id', '') == 'case' for d in node.decorator_list)


def _case_id(node):
    for d in node.decorator_list:
        if isinstance(d, ast.Call) and getattr(d.func, 'id', '') == 'case' and d.args and isinstance(d.args[0], ast.Constant):
            return str(d.args[0].value)
    return None


def _mentions(node):
    """The names a piece of code mentions: variables, attributes (`D._launcher`), and the names a `from x import y` brings."""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.ImportFrom):
            out.update(a.name for a in n.names)
    return out


def _scan(src):
    """(helpers {name: [trees]}, cases {id: mentions}) of the source of a module of cases; ({}, {}) when it does not parse."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')   # the escapes of the JS strings of the cases: said by the runner, not here
            tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return {}, {}
    helpers, cases = {}, {}
    for node in tree.body:
        if _is_case(node):
            cid = _case_id(node)
            if cid:
                cases[cid] = _mentions(node)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            helpers.setdefault(node.name, []).append(node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                for n in ast.walk(t):
                    if isinstance(n, ast.Name):
                        helpers.setdefault(n.id, []).append(node)
    return helpers, cases


def _dump(trees):
    return sorted(ast.dump(t) for t in trees)


def _git(root, *a):
    p = subprocess.run(['git', *a], cwd=str(root), capture_output=True, text=True, encoding='utf-8', errors='replace')
    return p.returncode, p.stdout


def _old_source(root, path, base):
    """The source of `path` at the merge base of `base` and HEAD ('' when the file did not exist there or git cannot say)."""
    rc, mb = _git(root, 'merge-base', base, 'HEAD')
    ref = mb.strip() if rc == 0 and mb.strip() else base
    rc, out = _git(root, 'show', f'{ref}:{path}')
    return out if rc == 0 else ''


def readers(root, paths, base=None):
    """{case id: [changed helper names it reaches]} for the changed paths that are modules of cases.
    `base`: the ref `--changed` compares with (the helpers whose tree changed since); None (`--for`): every helper of the file."""
    root = Path(root)
    files = sorted(p.as_posix() for p in (root / CASES).glob('*.py'))
    scanned = {}   # file -> (helpers, cases): each module is parsed once

    def scan_file(f):
        if f not in scanned:
            scanned[f] = _scan(Path(f).read_text(encoding='utf-8')) if Path(f).is_file() else ({}, {})
        return scanned[f]
    changed = {}   # name -> the file it changed in
    for path in paths:
        p = str(path).replace('\\', '/').lstrip('./')
        if not (p.startswith(CASES) and p.endswith('.py') and (root / p).is_file()):
            continue
        now_helpers, _ = scan_file((root / p).as_posix())
        old_helpers = _scan(_old_source(root, p, base))[0] if base else {}
        for name, trees in now_helpers.items():
            if name not in old_helpers or _dump(old_helpers[name]) != _dump(trees):
                changed.setdefault(name, p)
        for name in old_helpers:
            if name not in now_helpers:
                changed.setdefault(name, p)   # a removed helper: its readers no longer find it
    if not changed:
        return {}
    # the files are parsed only when their text names a helper that changed or that reaches one (a substring test, so never fewer files than needed): a pass adds the files that name
    # the names known so far, then the helpers of those files that mention a known name join them; stops when a pass reads no new file
    texts = {f: Path(f).read_text(encoding='utf-8') for f in files}
    helper_refs, case_refs, done = {}, {}, set()
    reach = {n: {n} for n in changed}   # helper -> the changed names it reaches
    while True:
        new = [f for f in files if f not in done and any(n in texts[f] for n in reach)]
        if not new:
            break
        for f in new:
            done.add(f)
            h, c = scan_file(f)
            for name, trees in h.items():
                helper_refs.setdefault(name, set()).update(*[_mentions(t) for t in trees])
            case_refs.update(c)
        grew = True
        while grew:
            grew = False
            for name, refs in helper_refs.items():
                hit = set().union(*[reach[r] for r in refs if r in reach]) if refs & reach.keys() else set()
                if hit - reach.get(name, set()):
                    reach[name] = reach.get(name, set()) | hit
                    grew = True
    out = {}
    for cid, refs in case_refs.items():
        hit = set().union(*[reach[r] for r in refs if r in reach]) if refs & reach.keys() else set()
        if hit:
            out[cid] = sorted(hit)
    return out
