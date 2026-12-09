"""The scan of the tools for the families of the base that they touch (SOG-0863; frame/aerodb/reads.json, case I80).

Static, by the syntax tree: the path expressions made of constant parts (`os.path.join(data, 'sia', 'base', zone)`, `Path(x) / 'proc' / 'manual'`, a literal
'sia/vfr/…', an f-string with constant parts) are cut into tokens and the first tokens say the FAMILY of the base that the expression names.
Said once, here, because it is the limit of the guard: a path built by a variable, by a loop or by a string that this scan does not cut is NOT seen.
"""
import ast
import os

BACKSLASH = chr(92)
ROOTS = ('sia', 'proc', 'proc-seen', 'local', 'AircraftDB', 'route')
RULES = (      # the first tokens of a path -> its family (the longest prefix first)
    (('sia', 'base'), 'sia_base'), (('sia', 'zones'), 'sia_zones'), (('sia', 'vfr'), 'vfr'),
    (('sia', 'openaip'), 'sia_raw'), (('sia', 'geojson'), 'sia_raw'), (('sia', 'aixm5'), 'sia_raw'), (('sia', 'raw'), 'sia_raw'),
    (('sia', 'dfs'), 'sia_raw'), (('sia', 'mora.csv'), 'sia_raw'), (('sia',), 'sia_root'),
    (('proc', 'manual'), 'proc_manual'), (('proc', 'ground'), 'ground'), (('proc',), 'proc'), (('proc-seen',), 'proc_seen'),
    (('local', 'eaip'), 'local_eaip'), (('local', 'cifp'), 'local_cifp'), (('local', 'vac-text'), 'local_vac'), (('local', 'vac'), 'local_vac'),
    (('local', 'charts'), 'charts'), (('local', 'chart-review'), 'chart_review'), (('local', 'build'), 'local_build'),
    (('local', 'upload'), 'local_upload'), (('local', 'ead'), 'local_ead'), (('local', 'sources'), 'local_sources'),
    (('local', 'collections'), 'local_collections'), (('local',), 'local_other'),
    (('AircraftDB',), 'aircraft'), (('route',), 'route'),
)
MANIFEST = 'local-sources.json'
PATH_CALLS = ('join', 'Path', 'PurePath', 'PurePosixPath')


def family(tokens):
    """The family named by these tokens, or None."""
    for prefix, name in RULES:
        if tuple(tokens[:len(prefix)]) == prefix:
            return name
    return None


def _cut(text):
    return [t for t in text.replace(BACKSLASH, '/').split('/') if t]


def parts(node):
    """The tokens of a path expression, '' for a part that is not constant."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return _cut(node.value) if ' ' not in node.value else ['']      # a text with a space is a sentence, not a path
    if isinstance(node, ast.JoinedStr):
        if any(isinstance(v, ast.Constant) and isinstance(v.value, str) and ' ' in v.value for v in node.values):
            return ['']      # an f-string that has a sentence in it (a log line that names a folder)
        out = []
        for v in node.values:
            out += _cut(v.value) if isinstance(v, ast.Constant) and isinstance(v.value, str) else ['']
        return out
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return parts(node.left) + parts(node.right)
    if isinstance(node, ast.Call) and getattr(node.func, 'attr', getattr(node.func, 'id', '')) in PATH_CALLS:
        out = []
        for a in node.args:
            out += parts(a) if isinstance(a, (ast.Constant, ast.JoinedStr, ast.BinOp, ast.Call)) else ['']
        return out
    return ['']


def families_of(path):
    """{ family: number of expressions } that the file names, and the manifest name where it appears."""
    found = {}
    try:
        with open(path, encoding='utf-8') as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError, ValueError):
        return found
    docs = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}      # a docstring or a comment string names nothing
    inner = set()      # the parts of a path expression are counted once, with the expression
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) or isinstance(node, ast.Call) and getattr(node.func, 'attr', getattr(node.func, 'id', '')) in PATH_CALLS:
            for sub in ast.walk(node):
                if sub is not node:
                    inner.add(id(sub))
    for node in ast.walk(tree):
        if id(node) in docs:
            continue
        if isinstance(node, ast.Constant) and node.value == MANIFEST:
            found['charts_manifest'] = found.get('charts_manifest', 0) + 1
        if isinstance(node, ast.Tuple) and len(node.elts) >= 2 and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.elts):
            toks = [e.value for e in node.elts]      # a folder written as a tuple (FOLDER = ('local', 'charts'), joined later with *FOLDER)
            name = family(toks) if toks[0] in ROOTS and toks[0] != 'route' else None
            if name:
                found[name] = found.get(name, 0) + 1
            continue
        if id(node) in inner:
            continue
        if isinstance(node, ast.Constant):
            if not isinstance(node.value, str) or ' ' in node.value or '/' not in node.value and BACKSLASH not in node.value:
                continue      # a bare word is not a path ('route', 'sia' in a sentence); a path has a separator
        if isinstance(node, (ast.Constant, ast.JoinedStr, ast.BinOp, ast.Call)):
            toks = parts(node)
            if isinstance(node, (ast.BinOp, ast.Call)) and not any(t for t in toks):
                continue
            for i, t in enumerate(toks):
                if t in ROOTS and (len(toks) > 1 or i == 0):
                    name = family(toks[i:])
                    if name:
                        found[name] = found.get(name, 0) + 1
                        break
    return found


def scan(root, folders):
    """{ relative path: { family: n } } of the Python files of the folders that name a family."""
    out = {}
    for folder in folders:
        base = os.path.join(root, *folder.split('/'))
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            if not name.endswith('.py') or name.startswith('test') or name == '__init__.py':
                continue
            found = families_of(os.path.join(base, name))
            if found:
                out[folder + '/' + name] = found
    return out


FOLDERS = ('tools', 'tools/regen', 'tools/aip', 'tools/aip/readers', 'tools/report-vfr', 'tools/route_engine')
UNSTAGED = ('local_other',)      # the families that the scan names and that are not the base (caches of the workstation, the X-Plane files, the registry): no graph


def _parts(entry):
    """The (name, reads, writes, gates, named, selfReads) of an entry: its parts, or the entry itself."""
    pieces = entry.get('parts') or [entry]
    return [(p.get('name', ''), p.get('reads', []), p.get('writes', []), p.get('gates', []), p.get('named', entry.get('named', [])), p.get('selfReads', [])) for p in pieces]


def check(decl, found, files_exist):
    """The problems of the declarations against what the scan found, as strings (empty when the guard is green).
    (a) a family that a tool names and does not declare, a declared file that does not exist, a family or a stage that the list does not know;
    (b) a reading that goes from a higher stage to a lower one, a cycle between the families, a self-reading that has neither stamp nor debt;
    (c) a reading of the charts by a tool of the list `noChartReaders`."""
    problems = []
    fams, covers, tools = decl['families'], decl.get('covers', {}), decl['tools']
    stage = {k: v['stage'] for k, v in fams.items()}
    for path, entry in tools.items():
        if not files_exist(path):
            problems.append(f'{path}: declared, but the file does not exist')
        mentioned = set()
        for name, reads, writes, gates, named, selfs in _parts(entry):
            label = f'{path}{" (" + name + ")" if name else ""}'
            mentioned |= set(reads) | set(writes) | set(named) | {g['family'] for g in gates}
            for fam in list(reads) + list(writes) + list(named) + [g['family'] for g in gates] + [s['family'] for s in selfs]:
                if fam not in fams:
                    problems.append(f'{label}: the family `{fam}` is not in the closed list')
            for g in gates:
                if not str(g.get('why', '')).strip():
                    problems.append(f'{label}: the gate on `{g["family"]}` does not say why it never decides the content')
            for s in selfs:
                if not (str(s.get('stamp', '')).strip() or str(s.get('debt', '')).strip()):
                    problems.append(f'{label}: the self-reading of `{s["family"]}` has neither a stamp nor a debt')
                if s['family'] not in reads or s['family'] not in writes:
                    problems.append(f'{label}: the self-reading of `{s["family"]}` is declared but the part does not both read and write it')
            if entry.get('kind') == 'transport':
                continue
            declared_self = {s['family'] for s in selfs}
            for w in writes:
                if w in reads and w not in declared_self:
                    problems.append(f'{label}: reads and writes `{w}` (a reading of itself) and does not declare it with its stamp')
                for r in reads:
                    if r in declared_self:
                        continue      # a declared self-reading is checked as such (stamp or debt), it is not an edge of the graph
                    if r in stage and w in stage and stage[r] > stage[w]:
                        problems.append(f'{label}: reads `{r}` (stage {stage[r]}) to write `{w}` (stage {stage[w]}): a reading that goes down')
        if path in found:
            for fam in found[path]:
                if fam in UNSTAGED:
                    continue
                if not mentioned & ({fam} | set(covers.get(fam, []))):
                    problems.append(f'{path}: names `{fam}` and does not declare it (reads, writes, gates or named)')
    for path, fams_found in found.items():
        if path not in tools and any(f not in UNSTAGED for f in fams_found):
            problems.append(f'{path}: names {sorted(f for f in fams_found if f not in UNSTAGED)} and has no declaration')
    edges = {}
    for path, entry in tools.items():
        if entry.get('kind') == 'transport':
            continue
        for _n, reads, writes, _g, _nm, selfs in _parts(entry):
            own = {x['family'] for x in selfs}
            for r in reads:
                for w in writes:
                    if r != w and r not in own:
                        edges.setdefault(r, set()).add(w)
    state = {}

    def walk(node, trail):
        if state.get(node) == 1:
            problems.append('a cycle between the families: ' + ' -> '.join(trail[trail.index(node):] + [node]))
            return
        if state.get(node) == 2:
            return
        state[node] = 1
        for nxt in sorted(edges.get(node, ())):
            walk(nxt, trail + [node])
        state[node] = 2
    for node in sorted(edges):
        walk(node, [])
    import fnmatch
    rule = decl.get('noChartReaders', {})
    forbidden = set(rule.get('families', []))
    for path, entry in tools.items():
        if any(fnmatch.fnmatchcase(path, pat) for pat in rule.get('files', [])):
            used = set()
            for _n, reads, writes, gates, named, _s in _parts(entry):
                used |= set(reads) | set(gates and [g['family'] for g in gates]) | set(named)
            used |= set(found.get(path, {}))
            if used & forbidden:
                problems.append(f'{path}: reads {sorted(used & forbidden)}: a tool of the procedures, of the VFR points or of the base never reads the charts')
    return problems
