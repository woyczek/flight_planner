"""Area K - the reads of the launcher that run beside a long job (SOG-0841, lot 1) and the bounds of the files of data/ they open.

Rules covered
  * K1460 (SOG-0841, commit 1) the three reads of files of data/ that any pilot can write are bounded in size and fail closed: `aircraft.fleet_codes` (airline/fleet.json, 1 MiB),
    `vfr.base_icaos` (sia/base/fr/<cycle>/aerodromes.json, 20 MB) and `vfr.read_state` (the `_state.json` of a cache, 1 MiB); at the bound the file is read, one byte more it is not.
  * K1463 (SOG-0841, commit 3) `vfr_circuits.compiled_sha`, which `vfr/circuits` runs at each mount of the Map, reads a file of sia/vfr/ of 2 000 000 bytes at most (read bounded to MAX + 1 bytes, closed failure None).
  * K1464 (SOG-0841, commit 4) a trapped file of sia/vfr/ (« [1] », not an object; two million « [ », too deep) is set aside ALONE: its fingerprint is None and the next aerodrome is still read.
  * K1461 (SOG-0841, commit 2) the lanes, read by `ast`: every verb of PARALLEL is READ_ONLY (no exception), the five reads (vfr/circuits, vfr/status, aircraft/status, proc/status, proc/lnm) are
    PARALLEL, weather/world is not, and READ_ONLY is the list of the client (frame/lib/launcher.js) plus its one named exclusion (stats/output).
  * K1462 (SOG-0841, commit 2) the six reads (the five above and pdf/status) write NOTHING: played through the launcher's jobs on an invented tree, the tree (directories and files, sizes, times) is
    the same before and after — the journal `data/local/last_results.json` included.
  * L250 / D372 (SOG-0841, commit 2) the pages, against a fake launcher whose lanes are read from tools/regen_jobs.py (a long job runs: any job outside PARALLEL is refused 409 « busy »): Données reads
    the states of Procédures, Points VFR and Aéronefs beside it (not left « busy »); the Map reads the traffic circuits through the real client of the launcher and keeps them.
"""
import ast
import importlib.util
import json
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case, norm


def _verbs(name):
    """A module of tools/regen/ loaded by its file, as `regen_jobs.load_verbs` does, without registering its verbs."""
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    spec = importlib.util.spec_from_file_location(f'regen_reads_{name}', ROOT / 'tools' / 'regen' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _padded(path, doc, size):
    """A JSON file of exactly `size` bytes: the document, then spaces (valid JSON, so only the size can refuse it)."""
    body = json.dumps(doc).encode('utf-8')
    assert len(body) <= size
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(body + b' ' * (size - len(body)))


@case('K1460', 'Three reads of files of data/ are bounded in size and fail closed: the fleet (1 MiB), the base of the French aerodromes (20 MB), the state of a cache (1 MiB) — the file at the bound is read, one byte more is not',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (Sécurisation C, 7 Dec 2026): files of data/ that any pilot can write are not read without a bound, and six parallel reads make an unbounded one worse')
def k1460(c):
    A, V = _verbs('aircraft'), _verbs('vfr')
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        fleet, base, state = data / 'airline' / 'fleet.json', data / 'sia' / 'base' / 'fr' / '2026-12-03' / 'aerodromes.json', data / 'local' / 'vac' / '2026-12-03' / '_state.json'
        c.eq([A.MAX_FLEET_BYTES, V.MAX_BASE_BYTES, V.MAX_STATE_BYTES], [1_048_576, 20_000_000, 1_048_576], 'the bounds: 1 MiB, 20 MB, 1 MiB', what='bounds')
        _padded(fleet, {'aircraft': [{'type': 'A320'}, {'type': 'b738'}]}, A.MAX_FLEET_BYTES)
        c.eq(A.fleet_codes(str(data)), ['A320', 'B738'], 'the fleet file of exactly 1 MiB is read', what='fleet at the bound')
        _padded(fleet, {'aircraft': [{'type': 'A320'}]}, A.MAX_FLEET_BYTES + 1)
        c.eq(A.fleet_codes(str(data)), [], 'one byte more: no fleet (closed failure)', what='fleet over')
        _padded(base, {'data': [{'icao': 'LFPG'}, {'icao': 'LFBD'}]}, V.MAX_BASE_BYTES)
        c.eq(V.base_icaos(str(data), '2026-12-03'), ['LFBD', 'LFPG'], 'the base file of exactly 20 MB is read', what='base at the bound')
        _padded(base, {'data': [{'icao': 'LFPG'}]}, V.MAX_BASE_BYTES + 1)
        c.eq(V.base_icaos(str(data), '2026-12-03'), [], 'one byte more: no base (vfr/status then says « no-base »)', what='base over')
        _padded(state, {'cycle': '2026-12-03', 'absent': ['LFAA']}, V.MAX_STATE_BYTES)
        c.eq(V.read_state(str(data), '2026-12-03'), ['LFAA'], 'the state of exactly 1 MiB is read', what='state at the bound')
        _padded(state, {'cycle': '2026-12-03', 'absent': ['LFAA']}, V.MAX_STATE_BYTES + 1)
        c.eq(V.read_state(str(data), '2026-12-03'), [], 'one byte more: no absent aerodrome known (closed failure)', what='state over')


def _sets(path, names):
    """The module-level literal sets of a Python file, read by `ast` (never imported): { name: {(set, verb), …} }."""
    out = {}
    for node in ast.parse(Path(path).read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in names:
            out[node.targets[0].id] = {tuple(e.value for e in item.elts) for item in node.value.elts}
    return out


@case('K1461', 'Lanes of the launcher: every verb of PARALLEL is READ_ONLY (no exception), the five reads of SOG-0841 are PARALLEL, weather/world is not, and READ_ONLY is the list of the client plus stats/output',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 1; Sécurisation 7 Dec 2026): a verb goes PARALLEL only if it writes NOTHING, not even a cache; pdf/status was PARALLEL without being READ_ONLY and wrote last_results.json')
def k1461(c):
    lanes = _sets(ROOT / 'tools' / 'regen_jobs.py', {'READ_ONLY', 'PARALLEL', 'BACKGROUND', 'SIDE'})
    ro, par = lanes['READ_ONLY'], lanes['PARALLEL']
    five = {('vfr', 'circuits'), ('vfr', 'status'), ('aircraft', 'status'), ('proc', 'status'), ('proc', 'lnm')}
    c.eq(sorted(par - ro), [], 'every verb of PARALLEL is READ_ONLY: the list of the exceptions is EMPTY', what='PARALLEL in READ_ONLY')
    c.eq(sorted(five - par), [], 'the five reads of SOG-0841 are PARALLEL', what='five reads')
    c.ok(('weather', 'world') not in par and ('weather', 'world') not in ro, '', 'weather/world stays apart: its run migrates folders before the status branch, and a lane is a key (set, verb), not an action')
    c.eq(sorted(par & (lanes['BACKGROUND'] | lanes['SIDE'])), [], 'a verb is in one lane only', what='lanes apart')
    src = (ROOT / 'frame' / 'lib' / 'launcher.js').read_text(encoding='utf-8')
    client = set(re.findall(r"'([a-z0-9_-]+/[a-z0-9_-]+)'", re.search(r'const LAUNCHER_READ_ONLY = \[(.*?)\];', src, re.S).group(1)))
    c.eq(sorted(client | {'stats/output'}), sorted(f'{a}/{b}' for a, b in ro), 'READ_ONLY of the launcher is the list of the client plus its one named exclusion (stats/output): no verb more, none less', what='client list')


def _tree(root):
    """Every directory and file under `root`: { relative path: ('d',) | ('f', size, mtime_ns) } — an empty directory counts."""
    out = {}
    for p in sorted(Path(root).rglob('*')):
        st = p.stat()
        out[p.relative_to(root).as_posix()] = ('d',) if p.is_dir() else ('f', st.st_size, st.st_mtime_ns)
    return out


@case('K1462', 'The six reads that run beside a long job write nothing: vfr/circuits, vfr/status, aircraft/status, proc/status, proc/lnm and pdf/status, played through the jobs of the launcher on an invented tree, leave the tree (directories and files) as it was',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 1; Sécurisation): a read beside a job writes nothing, not a cache, not a journal, not an empty directory; red before: pdf/status was written in data/local/last_results.json')
def k1462(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    import pdf_guard
    mods = {n: _verbs(n) for n in ('aircraft', 'vfr', 'proc', 'lnm', 'pdf')}
    registry = {}
    for m in mods.values():
        registry.update(m.VERBS)
    plays = [(('vfr', 'circuits'), {}), (('vfr', 'status'), {'cycle': '2026-12-03'}), (('aircraft', 'status'), {}), (('proc', 'status'), {'states': ['LF']}),
             (('proc', 'lnm'), {'icao': 'ZZAA', 'personal': True}), (('pdf', 'status'), {})]
    with tempfile.TemporaryDirectory() as td:
        data, adb, lnm = Path(td) / 'data', Path(td) / 'AircraftDB', Path(td) / 'lnm'
        for d in (data / 'local' / 'upload', data / 'sia' / 'vfr', data / 'sia' / 'base' / 'fr' / '2026-12-03', data / 'airline', data / 'AircraftDB', adb, lnm):
            d.mkdir(parents=True)
        (data / 'local' / 'personal_use.json').write_text(json.dumps({'certified': True, 'at': '2026-12-07T08:00:00Z'}), encoding='utf-8')
        (data / 'airline' / 'fleet.json').write_text(json.dumps({'aircraft': [{'type': 'A320'}]}), encoding='utf-8')
        (data / 'sia' / 'base' / 'fr' / '2026-12-03' / 'aerodromes.json').write_text(json.dumps({'data': [{'icao': 'LFPG'}]}), encoding='utf-8')
        for name in ('aircraft_db.js', 'aircraft_perf.js'):
            (adb / name).write_text('window.AIRCRAFT_DB = {"A320": {}};', encoding='utf-8')
            (data / 'AircraftDB' / name).write_text('window.AIRCRAFT_DB = {"A320": {}};', encoding='utf-8')
        con = sqlite3.connect(lnm / 'little_navmap_navigraph.sqlite')
        con.executescript('create table airport (airport_id integer, ident text, icao text); insert into airport values (1, "ZZAA", "ZZAA");'
                          'create table approach (approach_id integer, airport_id integer, runway_name text, type text, suffix text, arinc_name text, fix_ident text);')
        con.commit()
        con.close()
        mods['aircraft'].ADB = str(adb)
        pdf_guard.versions_before = pdf_guard.versions
        pdf_guard.versions = lambda: {}      # the probe of versions is simulated: no child process
        pdf_guard._STATUS['value'] = None
        try:
            jobs = J.Jobs(registry, ctx={'data': str(data), 'lnm_folder': lambda: str(lnm)})
            before = _tree(Path(td))
            states = []
            for key, args in plays:
                got = jobs.start(key[0], key[1], args)
                c.ok(got.get('ok') is True, str(got), f'{key[0]}/{key[1]} starts')
                job = jobs.cur or next(iter(jobs.reads.values()))
                job.thread.join(20)
                states.append((f'{key[0]}/{key[1]}', job.data['state']))
            after = _tree(Path(td))
        finally:
            pdf_guard.versions = pdf_guard.versions_before
            pdf_guard._STATUS['value'] = None
    c.eq([s for _, s in states], ['done'] * 6, f'the six reads end done ({states})', what='six reads played')
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    c.eq(changed, [], 'the tree is the same before and after: no file, no empty directory, no size, no time changed', what='tree')


def _long_job(R):
    """A launcher with a long job running, its lanes those of tools/regen_jobs.py (read by `ast`): a read of PARALLEL goes through beside the job, any other job is refused 409 « busy » naming it."""
    parallel = _sets(ROOT / 'tools' / 'regen_jobs.py', {'PARALLEL'})['PARALLEL']

    def refuse(post):
        if (post.get('set'), post.get('verb')) in parallel:
            return None
        return 409, {'reason': 'busy', 'job': R['id'], 'running': R}
    return refuse


@case('L250', 'Données opened while a long job runs: the lines of Procédures, Points VFR and Aéronefs say what the launcher says of them (read beside the job), they are not left « busy »',
      'L', tags=('data', 'launcher'), langs4=True, designs=('standard',), screens=False, phone=False, night=False,
      rule='SOG-0841 (lot 1): proc/status, vfr/status and aircraft/status are served beside a long job (PARALLEL, tools/regen_jobs.py: the fake launcher takes its lanes from that file) and the page no longer refuses itself the read while an operation runs; red before: the three lines stayed unread (state « busy »), no read left')
def l250(c):
    import importlib
    D = importlib.import_module('cases.data')
    lang = c.lang
    R = D._running(id='o1', set='base', verb='update', args={}, step='Lecture des sources', done=3, total=40, unit='zones')   # a job of another page or of the launcher itself, as the 409 of a refused start names it
    setstate = {
        'proc': {'ok': True, 'cycle': '2026-10-29', 'states': {'LF': {'state': 'missing', 'reasons': [{'code': 'not-built'}]}, 'K': {'state': 'up-to-date', 'reasons': []}}},
        'vfr': {'ok': True, 'cycle': '2026-10-29', 'state': 'stale', 'reasons': [{'code': 'partial', 'have': 28, 'expected': 454}], 'cached': {'have': 28, 'expected': 454, 'remaining': 426}, 'built': {'total': 28, 'atCycle': 28, 'stale': 0}},
        'aircraft': {'ok': True, 'state': 'up-to-date', 'reasons': [], 'files': {'db': True, 'perf': True}, 'published': 'same'}}
    st = D._l102_open(c, extra_verbs=['proc/status', 'vfr/status', 'aircraft/status'], setstate=setstate, launcher_kw={'busy_running': R}, st_set={'refuse': _long_job(R)})
    c.until("document.querySelectorAll('details.d-fold [data-fold-why=not-built], details.d-fold [data-fold-why=partial]').length === 2", timeout=15000, what='the lines of the sets say what the launcher says, a long job running')
    todo = D._trow('dsTodo', lang, after='    dsTodo:')
    SS = lambda k: D._trow(k, lang, after='  ss: {')
    line = lambda g: c.js(f"(e => e ? [e.dataset.foldState, e.dataset.foldWhy || '', e.textContent.replace(/\s+/g, ' ').trim()] : null)(document.querySelector('[data-body] > details.f-group[data-group={g}] .d-fstate'))")
    pr, vf = line('proc'), line('vfr')
    c.eq([pr[0], pr[1]], ['todo', 'not-built'], 'Procédures: the State not built is named, read beside the job', what='proc line')
    c.eq([vf[0], vf[1], norm(vf[2])], ['todo', 'partial', norm(todo.replace('{w}', SS('partial').replace('{n}', '28').replace('{of}', '454')))], 'Points VFR: 28 of 454, read beside the job', what='vfr line')
    reads = sorted(r[0] for r in st.get('setstate_reads', []))
    c.eq(reads[:3], ['aircraft', 'proc', 'vfr'], 'one read per set reached the launcher, none refused', what='reads')
    refused = [p for p in st['posts'] if (p.get('set'), p.get('verb')) in {('proc', 'status'), ('vfr', 'status'), ('aircraft', 'status')}]
    c.ok(len(refused) >= 3, str(len(refused)), 'the three posts left')
    c.check_errors()


@case('D372', 'The Map reads the traffic circuits of the user while a long job runs: the read goes through the real client of the launcher, beside the job, and the circuits are kept — not a 409 « busy » that leaves the Map with none',
      'D', tags=('maps', 'launcher'), screens=False, designs=('standard',), night=False, langs4=False,
      rule='SOG-0841 (lot 1): vfr/circuits (once per mount of the Map) is PARALLEL (tools/regen_jobs.py: the fake launcher takes its lanes from that file) and READ_ONLY on the client; red before: a long job running refused it (409 busy), the Map drew no circuit')
def d372(c):
    import importlib
    D = importlib.import_module('cases.data')
    M = importlib.import_module('cases.maps_recode')
    R = D._running(id='o1', set='base', verb='update', args={}, step='Lecture des sources', done=3, total=40, unit='zones')
    st = D._launcher(c, [], verbs=D._VERBS + ['vfr/circuits'], busy_running=R)
    st['refuse'] = _long_job(R)
    sq = lambda la, lo, d: [{'lat': la - d, 'lon': lo - d}, {'lat': la - d, 'lon': lo + d}, {'lat': la + d, 'lon': lo + d}, {'lat': la + d, 'lon': lo - d}]
    st['circuits'] = {'ok': True, 'aerodromes': {'LFRS': {'state': 'current', 'circuits': [
        {'id': 'RWY03-A', 'aircraft': 'fixed', 'altitude': {'ft': 1000, 'ref': 'AAL'}, 'closed': True, 'hand': 'right', 'points': sq(47.1569, -1.6078, .02)}]}}}
    c.page.set_viewport_size({'width': 1280, 'height': 760})
    c.open('maps', docs=M.fdocs(M.flight()) + [['cache/maps/ui.json', {'preset': 'vfr', 'layers': {}}, 'cache']], flight=False, airfields=True, wait=False)
    c.ready('maps', sheet=True)
    c.js(M._STATE_JS)
    M.hook_map(c)
    c.js("() => { window.__mp.S.ctx.aerodb.vfrRoutes = async icao => icao === 'LFRS' ? { routes: [], points: [], analysis: {} } : null; window.__mp.S.vfr = new Map(); window.__mp.S.circuitsState = null; window.__mp.S.circuits = null; return true }")
    c.js("() => { window.__mpMap.jumpTo({ center: [-1.6078, 47.1569], zoom: 11 }); return true }")
    c.until("() => window.__mp.S.circuitsState === 'done'", timeout=10000, what='the circuits are read through the launcher, a long job running')
    c.eq(c.js("() => [...(window.__mp.S.circuits || new Map()).keys()]"), ['LFRS'], 'the circuits of the user are kept', what='circuits')
    posts = [(p.get('set'), p.get('verb')) for p in st['posts']]
    c.ok(('vfr', 'circuits') in posts, str(posts), 'the read went to the launcher through the real client')
    c.check_errors()


@case('K1463', 'The compiled file of an aerodrome that vfr/circuits opens at each mount of the Map is bounded: sia/vfr/<ICAO>.json of 2 000 000 bytes is read (its source.sha256 is given), one byte more is not (None)',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (Sécurisation, 7 Dec 2026, condition of the commit 2): vfr/circuits runs beside everything now and called json.load on a file any pilot can write, with no bound; the bound is that of MAX_BUILT_BYTES of tools/regen/vfr.py and the read is one bounded read (no window between the size and the read)')
def k1463(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import vfr_circuits as V
    sha = 'ab' * 32
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        c.eq(V.MAX_COMPILED_BYTES, 2_000_000, 'the bound: 2 000 000 bytes, that of MAX_BUILT_BYTES', what='bound')
        _padded(data / 'sia' / 'vfr' / 'LFRS.json', {'source': {'sha256': sha}}, V.MAX_COMPILED_BYTES)
        _padded(data / 'sia' / 'vfr' / 'LFRN.json', {'source': {'sha256': sha}}, V.MAX_COMPILED_BYTES + 1)
        get = V.compiled_sha(str(data))
        c.eq(get('LFRS'), sha, 'the file of exactly 2 000 000 bytes is read: its fingerprint is given', what='at the bound')
        c.eq(get('LFRN'), None, 'one byte more: not read (closed failure)', what='over the bound')
        c.eq(get('LFZZ'), None, 'no file: None, as before', what='no file')


@case('K1464', 'A trapped compiled file of an aerodrome does not bring the whole vfr/circuits down: « [1] » (not an object) and two million « [ » (too deep) give no fingerprint for THAT aerodrome, a neighbour is still read',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (Sécurisation, 7 Dec 2026, reserve of the commit 2): compiled_sha caught only (OSError, ValueError): « [1] » raised AttributeError and two million « [ » RecursionError, and ONE trapped file made the verb fail for every aerodrome')
def k1464(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import vfr_circuits as V
    sha = 'cd' * 32
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        folder = data / 'sia' / 'vfr'
        folder.mkdir(parents=True)
        (folder / 'LFAA.json').write_bytes(b'[1]')
        (folder / 'LFBB.json').write_bytes(b'"text"')
        (folder / 'LFCC.json').write_bytes(b'[' * V.MAX_COMPILED_BYTES)
        _padded(folder / 'LFRS.json', {'source': {'sha256': sha}}, 1000)
        get = V.compiled_sha(str(data))
        c.eq([get('LFAA'), get('LFBB'), get('LFCC')], [None, None, None], 'a list, a string and a file of two million « [ »: no fingerprint, no exception', what='trapped files')
        c.eq(get('LFRS'), sha, 'the neighbour is still read', what='neighbour')
