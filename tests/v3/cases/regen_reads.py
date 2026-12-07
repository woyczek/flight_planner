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
import datetime
import importlib.util
import json
import re
import sqlite3
import sys
import tempfile
import threading
import time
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


# ---------------------------------------------------------------------------------------------------------------- SOG-0841 lot 2: a job started without a gesture cedes to a gesture
def _imports():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import aero_fetch
    import regen_jobs
    return regen_jobs, aero_fetch


class _Net:
    """The network of ground/fetch: the request is held until `hold` is set (the helper thread of the job waits in it), and counted."""
    def __init__(self, answer):
        self.answer, self.calls = answer, []
        self.entered, self.hold = threading.Event(), threading.Event()

    def get(self, url, timeout=120):
        self.calls.append(url)
        self.entered.set()
        self.hold.wait(20)
        return 200, self.answer


def _until(c, cond, what, t=8.0):
    end = time.time() + t
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.01)
    c.ok(False, what, f'timeout: {what}')
    return False


def _gesture_verbs(blocking=None):
    """A gesture (a verb of no lane: it holds the slot), a route computation (SIDE), and a fake NAT update that runs until it is asked to stop."""
    def gesture(job, a, ctx):
        if blocking:
            blocking.wait(10)
        return {'ok': True}

    def nat_update(job, a, ctx):
        while not job.cancelled():
            time.sleep(0.005)
        return {'ok': False, 'reason': 'cancelled'}

    def check_nat(a):
        if not isinstance(a, dict) or not isinstance(a.get('zones'), list):
            return None
        return {'zones': list(a['zones']), 'personal': sorted(a.get('personal', [])), 'fetch': a.get('fetch', True)}
    ok = lambda a: a if isinstance(a, dict) else None
    return {('gesture', 'run'): (gesture, ok), ('base', 'update'): (nat_update, check_nat), ('route', 'compute'): (gesture, ok)}


def _spin(job):
    """A fake long job: it runs until it is asked to stop."""
    while not job.cancelled():
        time.sleep(0.005)
    return {'ok': False, 'reason': 'cancelled'}


def _world(td, **kw):
    """The ground verb (its real file, a held network) and the jobs of the launcher on an invented tree: a simulated monotone clock, the resume not started by itself."""
    J, _ = _imports()
    G = _verbs('ground')
    J._HELPERS.clear()
    net = _Net((ROOT / 'frame/aerodb/test/fixtures/ground/LFPO.overpass.json').read_bytes())
    G.GET, G.SLEEP = net.get, lambda w: None
    clk = [0.0]
    registry = {**G.VERBS, **_gesture_verbs(kw.pop('blocking', None))}
    data = str(Path(td) / 'data')
    Path(data).mkdir(parents=True, exist_ok=True)
    jobs = J.Jobs(registry, ctx={'data': data, 'secrets': data}, min_gap=kw.pop('min_gap', {}), clock=lambda: clk[0], auto_resume=False,
                  yield_wait_s=kw.pop('yield_wait_s', 3), shield_wait_s=kw.pop('shield_wait_s', 6), **kw)
    return J, G, net, jobs, clk, Path(data)


def _auto(jobs, icao='LFPO'):
    return jobs.start('ground', 'fetch', {'icao': icao}, author='TST', page_auto=True)


@case('K1470', 'A job that the page started without a gesture cedes to one: a gesture started during an automatic ground/fetch is accepted (not 409 « busy »), the reading ends « cancelled » with `yielded`, and an ordinary one is still never preempted',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2; Sécurisation OUI 7 Dec 2026): ground/fetch, started by the page after each read of the procedures, held the single slot and a gesture of the pilot got « busy »; red before: 409')
def k1470(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        try:
            r = _auto(jobs)
            c.ok(r.get('ok') is True, str(r), 'the automatic reading starts')
            gj = jobs.cur
            c.ok(net.entered.wait(8), '', 'the request is on its way (held)')
            g = jobs.start('gesture', 'run', {}, author='TST')
            c.eq(g.get('ok'), True, f'a gesture of Données during the automatic reading is accepted, not refused 409 ({g})', what='gesture accepted')
            gj.thread.join(5)
            c.eq((gj.data['state'], gj.data.get('yielded'), gj.data['result']), ('cancelled', True, {'ok': False, 'reason': 'yielded'}),
                 'the reading ends « cancelled » + yielded, its result says yielded (neither « cancelled » nor an error)', what='yielded')
            c.ok('auto' not in gj.view() and 'auto' not in gj.data['args'] and 'auto' not in jobs.view(jobs.cur.id), '', 'the flag is copied nowhere: not in the arguments, not in a view')
            jobs.cur.thread.join(5)
        finally:
            net.hold.set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        try:
            jobs.start('ground', 'fetch', {'icao': 'LFPO'}, author='TST')
            c.ok(net.entered.wait(8), '', 'the ordinary reading is held')
            g = jobs.start('gesture', 'run', {}, author='TST')
            c.eq((g.get('ok'), g.get('status'), g.get('reason')), (False, 409, 'busy'), 'an ordinary ground/fetch (a gesture of the pilot: « Réessayer ») is NOT preempted: the second gesture is refused as before', what='ordinary')
        finally:
            net.hold.set()
            jobs.cancel(jobs.cur.id)


@case('K1471', 'A route computation during an automatic NAT update is not refused (the update cedes), and beside an automatic ground/fetch it runs aside WITHOUT making it cede (the SIDE lane is kept)',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2): base/update of the zone nat, started by the page at the opening of a screen, refused a route computation 409; ground/fetch lets route/compute run aside (SOG-0206), which must stay')
def k1471(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        nat = jobs.start('base', 'update', {'zones': ['nat'], 'personal': [], 'fetch': True}, author='TST', page_auto=True)
        c.ok(nat.get('ok') is True, str(nat), 'the automatic NAT update starts')
        nj = jobs.cur
        r = jobs.start('route', 'compute', {}, author='TST')
        c.eq(r.get('ok'), True, f'a route computation during the automatic NAT update is accepted ({r})', what='route beside nat')
        nj.thread.join(5)
        c.eq((nj.data['state'], nj.data.get('yielded')), ('cancelled', True), 'the NAT update ceded (cancelled + yielded)', what='nat yielded')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        try:
            _auto(jobs)
            gj = jobs.cur
            c.ok(net.entered.wait(8), '', 'the reading is held')
            r = jobs.start('route', 'compute', {}, author='TST')
            c.eq((r.get('ok'), gj.data['state'], gj.yielded), (True, 'running', False), 'beside the automatic ground reading the computation runs aside and the reading is NOT asked to cede (SIDE kept)', what='side kept')
        finally:
            net.hold.set()
            jobs.cancel(gj.id)


@case('K1472', 'The ceded ground/fetch is started again alone after the gesture and ends done with its file; at no moment does ground_state.json say « cancelled » or the journal a result for the ceded job; a stop by the pilot is not a cession',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2; screen rule: an interrupted automatic job is never said failed, it resumes alone): red before: ground.fetch recorded reason cancelled in data/local/ground_state.json and the page said « Sol non lu »')
def k1472(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td, min_gap={('ground', 'fetch'): 30})
        try:
            _auto(jobs)
            origin = jobs.cur
            c.ok(net.entered.wait(8), '', 'the reading is held')
            clk[0] = 1.0
            jobs.start('gesture', 'run', {}, author='TST')
            origin.thread.join(5)
            jobs.cur.thread.join(5)
            state, journal = data / 'local' / 'ground_state.json', data / 'local' / 'last_results.json'
            jr = json.loads(journal.read_text(encoding='utf-8')) if journal.exists() else {}
            c.eq((state.exists(), 'ground/fetch' in jr), (False, False), 'after the cession: no ground_state.json (nothing says « Sol non lu »), no journal entry for the ceded reading', what='no trace')
            c.eq(jobs.view(origin.id).get('queued'), True, 'the request is in the queue', what='queued')
            clk[0] = 2.0
            c.eq(jobs.resume_tick(), None, 'one second after: nothing starts (the quiet window of ten seconds for ground/fetch)', what='quiet')
            net.hold.set()      # the helper thread of the cession ends alone and keeps its answer
            clk[0] = 11.5
            new = jobs.resume_tick()
            c.ok(bool(new), '', 'after the quiet window the reading is started again alone, by start() (the floor of 30 s does not stop the same request)')
            nj = jobs.cur
            nj.thread.join(10)
            v = jobs.view(origin.id)
            c.eq((nj.id == new, nj.data['state'], nj.data['result'].get('ok'), nj.data['resumedFrom'] == origin.id, v.get('resumedAs') == new), (True, 'done', True, True, True),
                 'the resumed reading is a new job, done, ok; the ceded one says where to follow it (resumedAs), the new one where it comes from (resumedFrom)', what='resumed')
            c.eq(((data / 'proc' / 'ground' / 'LFPO.json').exists(), json.loads(state.read_text(encoding='utf-8'))['aerodromes']['LFPO']['ok'], len(net.calls)), (True, True, 1),
                 'the ground file is there, the state says ok, and the answer of the helper thread was taken back: ONE request in all', what='file and one request')
        finally:
            net.hold.set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        try:
            _auto(jobs)
            j = jobs.cur
            c.ok(net.entered.wait(8), '', 'the reading is held')
            jobs.cancel(j.id)
            j.thread.join(5)
            c.eq((j.data['state'], j.data.get('yielded'), j.data['result'].get('reason'), jobs.queue), ('cancelled', None, 'cancelled', []), 'a stop by the pilot stays « cancelled », is not a cession, is not queued', what='pilot stop')
        finally:
            net.hold.set()


def _files(root):
    return sorted(p.relative_to(root).as_posix() for p in Path(root).rglob('*') if p.is_file())


@case('K1473', 'No half-written file after a cession, at the three instants: during the request (nothing written, the helper thread alive), at the entry of the shield (nothing written), inside the shield (it is not cut: both files and the index complete, the job ends done); the NAT keeps nat_past.json before nat_tracks.json',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2; screen rule 3: no half-written file after the stop; Sécurisation: K1473 at three instants): the writes are a shield')
def k1473(c):
    # (i) during the request
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        try:
            _auto(jobs)
            gj = jobs.cur
            c.ok(net.entered.wait(8), '', 'the request is held')
            before = _files(td)
            jobs.start('gesture', 'run', {}, author='TST')
            gj.thread.join(5)
            jobs.cur.thread.join(5)
            alive = any(t.name.startswith('helper-') and t.is_alive() for t in threading.enumerate())
            c.eq((alive, [f for f in _files(td) if not f.endswith('last_results.json')] == before), (True, True), 'during the request: the helper thread outlives the job and the files are the same (the journal of the gesture apart: the ceded job and its thread write nothing, take no lock)', what='during the request')
        finally:
            net.hold.set()
    # (ii) at the entry of the shield: the cession arrives after the last test of the job and before the writes
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        net.hold.set()
        real_build = G.build

        def build(icao, response, cycle, warnings=None):
            with jobs.cur._sl:
                jobs.cur.yielded = True
                jobs.cur._cancel.set()
            return real_build(icao, response, cycle, warnings)
        G.build = build
        _auto(jobs)
        gj = jobs.cur
        gj.thread.join(8)
        c.eq((gj.data['state'], gj.data.get('yielded'), _files(td), len(jobs.queue)), ('cancelled', True, [], 1), 'at the entry of the shield: the entry is refused, nothing written, the request queued', what='entry')
    # (iii) inside the shield: not cut
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td, shield_wait_s=8)
        net.hold.set()
        inside, go = threading.Event(), threading.Event()
        real_write = G._write

        def write(path, text):
            inside.set()
            go.wait(10)
            return real_write(path, text)
        G._write = write
        _auto(jobs)
        gj = jobs.cur
        c.ok(inside.wait(8), '', 'the job is inside its shield')
        out = []
        th = threading.Thread(target=lambda: out.append(jobs.start('gesture', 'run', {}, author='TST')))
        th.start()
        _until(c, lambda: gj.yielded, 'the cession is asked')
        c.eq((gj.shielded, gj.cancelled(), gj.data['state']), (True, False, 'running'), 'the cession waits: the job is shielded and does not read the stop', what='shield held')
        go.set()
        th.join(10)
        gj.thread.join(5)
        c.eq((gj.data['state'], gj.data['result'].get('ok'), 'yielded' in gj.data, _files(td)), ('done', True, False, ['data/local/ground_state.json', 'data/local/last_results.json', 'data/proc/ground/LFPO.json', 'data/proc/ground/index.json']),
             'inside the shield: both files and the index are complete (the journal and the state say done), no .tmp, the job ends done (never « cancelled » for a job that finished its writes), the gesture got the slot', what='inside')
        c.eq((out[0].get('ok'), len(jobs.queue)), (True, 0), 'the gesture was accepted and nothing is queued', what='gesture')
    # the NAT: the reading in a helper thread, the writes in the shield, nat_past.json before nat_tracks.json
    J, AF = _imports()
    msg = lambda ident, rows: [{'transaction_type': 'NAT_TRACK', 'icao_id': 'EGGX', 'notam_number_formatted': ident, 'part_no': 1, 'start_datetime': '2026-12-07T01:00:00Z', 'end_datetime': '2026-12-07T08:00:00Z', 'condition_message': ''.join(rows)}]
    night = msg('CZQX1207/26', ['R JANJO 50/50 50/40 5030/30 50/20 RESNO\nEAST LVLS 340 350 360\nWEST LVLS NIL\nNAR NIL\n'])
    day = msg('EGGX1207/26', ['A BALIX 60/20 60/30 58/40 56/50 JANJO\nEAST LVLS NIL\nWEST LVLS 340 350 360\nNAR NIL\n'])
    real_get, real_write, real_utc, real_parse = AF.get, AF.write, AF._utc, AF.nat_parse
    AF._utc = lambda: datetime.datetime(2026, 12, 7, 9, 0, tzinfo=datetime.timezone.utc)
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            J._HELPERS.clear()
            hold = threading.Event()
            AF.get = lambda url, *a, **k: (hold.wait(10), json.dumps(night).encode())[1]
            job = J.Job('base', 'update', {'zones': ['nat']})
            err = []

            def run():
                try:
                    AF.nat(td, job=job)
                except J.Cancelled:
                    err.append('cancelled')
            th = threading.Thread(target=run)
            th.start()
            time.sleep(0.2)
            with job._sl:
                job.yielded = True
                job._cancel.set()
            th.join(5)
            c.eq((err, _files(td)), (['cancelled'], []), 'NAT, during the request: Cancelled, nothing written', what='nat during')
            hold.set()
            time.sleep(0.2)
            # a first reading, then a second with a stall inside the writes: nat_past.json first, then nat_tracks.json, both complete
            J._HELPERS.clear()
            AF.get = lambda url, *a, **k: json.dumps(night).encode()
            AF.nat(td, job=J.Job('base', 'update', {'zones': ['nat']}))
            AF.get = lambda url, *a, **k: json.dumps(day).encode()
            order, inside, go = [], threading.Event(), threading.Event()

            def write(path, body):
                order.append(Path(path).name)
                inside.set()
                go.wait(10)
                return real_write(path, body)
            AF.write = write
            job2 = J.Job('base', 'update', {'zones': ['nat']})
            th2 = threading.Thread(target=lambda: AF.nat(td, job=job2))
            th2.start()
            c.ok(inside.wait(8), '', 'the NAT job is inside its writes')
            with job2._sl:
                job2.yielded = True
                job2._cancel.set()
            go.set()
            th2.join(10)
            names = _files(td)
            c.eq((order, [n for n in names if n.endswith('.tmp')], th2.is_alive()), (['nat_past.json', 'nat_tracks.json'], [], False), 'NAT inside the shield: not cut, nat_past.json first then nat_tracks.json, no .tmp', what='nat inside')
            # the entry of the shield refused after the parse: nothing written
            AF.write = real_write
            before = _tree(Path(td))
            job3 = J.Job('base', 'update', {'zones': ['nat']})

            def parse(m):
                with job3._sl:
                    job3.yielded = True
                    job3._cancel.set()
                return real_parse(m)
            AF.nat_parse = parse
            AF.get = lambda url, *a, **k: json.dumps(night).encode()
            try:
                AF.nat(td, job=job3)
                refused = False
            except J.Cancelled:
                refused = True
            c.eq((refused, _tree(Path(td)) == before), (True, True), 'NAT at the entry of the shield: refused, the tree is the same', what='nat entry')
    finally:
        AF.get, AF.write, AF._utc, AF.nat_parse = real_get, real_write, real_utc, real_parse


@case('K1474', 'The flag `auto` is read only as the boolean true, only for a closed list judged on the normalised arguments: any other verb, a dry reading, another zone, a personal source, no download, « true », 1 or a list are ignored in silence — an ordinary job, never preempted',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2; Sécurisation 1 a-d): a page can make preemptible only its OWN job, and only these two; a gesture can never be made to cede by a flag')
def k1474(c):
    J, _ = _imports()
    ok = J.auto_allowed
    c.eq([ok(('ground', 'fetch'), {'icao': 'LFPO', 'dry': False}), ok(('ground', 'fetch'), {'icao': 'LFPO', 'dry': True}), ok(('ground', 'fetch'), {'icao': 'LFPO'})], [True, False, False],
         'ground/fetch: yes without dry; no with dry; no on arguments that are not normalised', what='ground args')
    nat = {'zones': ['nat'], 'personal': [], 'fetch': True}
    forms = [dict(nat), {**nat, 'zones': ['eur']}, {**nat, 'zones': ['nat', 'eur']}, {**nat, 'personal': ['nats']}, {**nat, 'fetch': False}, {**nat, 'x': 1}, {'zones': ['nat']}]
    c.eq([ok(('base', 'update'), f) for f in forms], [True] + [False] * 6, 'base/update: exactly { zones: [nat], personal: [], fetch: true } and nothing else', what='nat args')
    c.eq([ok(k, nat) for k in (('base', 'build'), ('base', 'fetch'), ('route', 'compute'), ('gesture', 'run'), ('weather', 'world'))], [False] * 5, 'no other verb, whatever its arguments', what='other verbs')
    src = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok("page_auto=a.get('auto') is True" in src, '', 'the POST passes the flag as `is True` (the string « true », 1 and a list are not the boolean): one place, regen/job only')
    route = src.split('def _post_regen_job')[1].split('@route')[0]
    c.eq(len(re.findall(r"a\.get\('auto'\)", route)), 1, 'and it is read once in that route', what='one read')
    for form in ('true', 1, ['true'], None, False):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            J, G, net, jobs, clk, data = _world(td)
            try:
                jobs.start('ground', 'fetch', {'icao': 'LFPO'}, author='TST', page_auto=form)
                j = jobs.cur
                c.ok(net.entered.wait(8), '', 'held')
                g = jobs.start('gesture', 'run', {}, author='TST')
                c.eq((j.resumable, j.auto, g.get('status')), (False, False, 409), f'page_auto={form!r}: an ordinary job, the gesture is refused as before', what=f'form {form!r}')
            finally:
                net.hold.set()
                jobs.cancel(j.id)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        jobs.start('ground', 'fetch', {'icao': 'LFPO', 'dry': True}, author='TST', page_auto=True)
        j = jobs.cur
        j.thread.join(5)
        c.eq((j.resumable, j.auto), (False, False), 'a dry reading with the flag: ordinary', what='dry')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        blocker = threading.Event()
        J, G, net, jobs, clk, data = _world(td, blocking=blocker)
        jobs.start('gesture', 'run', {}, author='TST', page_auto=True)
        g1 = jobs.cur
        r = jobs.start('gesture', 'run', {}, author='TST')
        c.eq((g1.resumable, g1.auto, r.get('status')), (False, False, 409), 'another verb with the flag: ordinary, a following start is refused, never preempted', what='other verb')
        blocker.set()
        g1.thread.join(5)


@case('K1475', 'Bounds of the resume queue: the sixth cession of one request gives up (`gaveUp`), the queue holds eight (the oldest gives up), a request older than fifteen minutes is not started again, an entry whose arguments no longer pass the check is dropped WITHOUT being started, a duplicate start fills the queued one, the cancel of an origin id removes that entry only',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2; Sécurisation 2 a-c): 8 entries, 5 tries, 15 minutes on a monotone clock, one entry per (verb, arguments), the same path as start() so a failing check is dropped without a launch')
def k1475(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        runs = []

        def slow(job, a, ctx):
            runs.append(a['icao'])
            return _spin(job)
        jobs.registry[('ground', 'fetch')] = (slow, G.check)
        # five cessions are queued and resumed, the sixth gives up
        _auto(jobs)
        origin = jobs.cur
        v = {}
        for k in range(1, 7):
            _until(c, lambda: len(runs) == k, f'run {k} started')
            clk[0] += 1
            jobs.start('gesture', 'run', {}, author='TST')
            origin.thread.join(5)
            jobs.cur.thread.join(5)
            v = jobs.view(origin.id)
            if k < 6:
                c.eq(v.get('queued'), True, f'cession {k}: queued', what=f'cession {k}')
                clk[0] += 11
                new = jobs.resume_tick()
                origin = jobs.cur
                c.ok(new == origin.id, '', f'resume {k}')
        c.eq((v.get('gaveUp'), jobs.queue, jobs.resume_tick()), (True, [], None), 'the sixth cession of the request: it gives up (gaveUp), the queue is empty, nothing starts', what='sixth')
        # eight entries: nine requests, the oldest gives up
        origins = []
        for k in range(9):
            _auto(jobs, f'LF{k}A')
            j = jobs.cur
            clk[0] += 1
            jobs.start('gesture', 'run', {}, author='TST')
            j.thread.join(5)
            jobs.cur.thread.join(5)
            origins.append(j.id)
        c.eq((len(jobs.queue), jobs.view(origins[0]).get('gaveUp'), jobs.view(origins[8]).get('queued')), (8, True, True), 'nine requests: the queue holds eight, the oldest gave up, the newest is queued', what='eight')
        # a duplicate start fills the queued entry
        _auto(jobs, 'LF8A')
        dup = jobs.cur
        v8 = jobs.view(origins[8])
        c.eq((len(jobs.queue), v8.get('resumedAs'), v8.get('queued')), (7, dup.id, False), 'the same request started again fills its queued entry (one entry per verb and arguments): who followed the first follows the new one', what='duplicate')
        jobs.cancel(dup.id)
        dup.thread.join(5)
        # the cancel of an origin id removes that entry only
        keep = len(jobs.queue)
        c.eq(jobs.cancel(origins[1]).get('dropped'), True, 'the cancel of an origin id drops its entry', what='drop')
        c.eq((len(jobs.queue), jobs.cancel('z' * 12).get('status')), (keep - 1, 410), 'and only it: an unknown id changes nothing (410)', what='only it')
        # expiry: fifteen minutes on the monotone clock
        clk[0] += 901
        n = len(runs)
        c.eq((jobs.resume_tick(), jobs.queue, len(runs)), (None, [], n), 'a request ceded more than fifteen minutes ago is not started again', what='expiry')
        # an entry whose arguments fail the check: dropped without a start
        jobs.queue.append({'key': ('ground', 'fetch'), 'args': {'icao': 'lf', 'dry': False}, 'author': 'TST', 'tries': 1, 'born': clk[0], 'origin': 'q' * 12})
        clk[0] += 20
        c.eq((jobs.resume_tick(), jobs.queue, len(runs), jobs.view('q' * 12).get('gaveUp')), (None, [], n, True), 'an entry that no longer passes check() is dropped WITHOUT being started (the verb was not run)', what='check fails')


@case('K1476', 'The helper thread: at most one alive per verb (a second request waits for the first, a request for the same thing takes its answer back), the NAT resumes after three seconds of quiet, and two Overpass requests never leave less than ten seconds apart even when the quiet window is short',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2; Sécurisation 3 b and 2 question Overpass): five cessions are not five requests nor five times MAX_BYTES in memory; the floor of 30 s does not apply to a resume, the ten seconds are the only rate bound')
def k1476(c):
    J, _ = _imports()
    J._HELPERS.clear()
    running, peak, gate = [0], [0], threading.Event()

    def slow(tag):
        def fn():
            running[0] += 1
            peak[0] = max(peak[0], running[0])
            gate.wait(10)
            running[0] -= 1
            return tag
        return fn
    j1, j2, j3 = (J.Job('ground', 'fetch', {}) for _ in range(3))

    def first():
        try:
            j1.wait_for(slow('A'), 'ground/fetch', 'A')
        except J.Cancelled:
            pass
    t1 = threading.Thread(target=first)
    t1.start()
    time.sleep(0.1)
    j1._cancel.set()      # the first job cedes; its helper thread is still waiting in the request
    t1.join(3)
    out = []
    t2 = threading.Thread(target=lambda: out.append(j2.wait_for(slow('B'), 'ground/fetch', 'B')))
    t2.start()
    time.sleep(0.3)
    c.eq((running[0], peak[0]), (1, 1), 'a request for ANOTHER thing waits for the live helper thread: never two at once', what='one thread')
    gate.set()
    t2.join(5)
    c.eq((out, peak[0]), (['B'], 1), 'then it goes, alone', what='then alone')
    J._HELPERS.clear()
    gate.clear()
    t3 = threading.Thread(target=lambda: j3.wait_for(slow('C'), 'ground/fetch', 'C'))
    t3.start()
    time.sleep(0.1)
    j4, got = J.Job('ground', 'fetch', {}), []
    t4 = threading.Thread(target=lambda: got.append(j4.wait_for(lambda: 'NEVER', 'ground/fetch', 'C')))
    t4.start()
    time.sleep(0.1)
    gate.set()
    t3.join(5)
    t4.join(5)
    c.eq(got, ['C'], 'a request for the SAME thing takes the answer of the live thread back (its own function is never run)', what='same thing')
    J._HELPERS.clear()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        jobs.start('base', 'update', {'zones': ['nat'], 'personal': [], 'fetch': True}, author='TST', page_auto=True)
        nj = jobs.cur
        clk[0] = 1.0
        jobs.start('gesture', 'run', {}, author='TST')
        nj.thread.join(5)
        jobs.cur.thread.join(5)
        clk[0] = 3.0
        c.eq(jobs.resume_tick(), None, 'NAT: two seconds after the end of the gesture nothing starts', what='nat early')
        clk[0] = 4.5
        c.ok(bool(jobs.resume_tick()), '', 'NAT: after three seconds of quiet it starts again')
        jobs.cancel(jobs.cur.id)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td, resume_quiet_s={('ground', 'fetch'): 1.0})
        jobs.registry[('ground', 'fetch')] = (lambda job, a, ctx: _spin(job), G.check)
        _auto(jobs)
        gj = jobs.cur
        clk[0] = 1.0
        jobs.start('gesture', 'run', {}, author='TST')
        gj.thread.join(5)
        jobs.cur.thread.join(5)
        clk[0] = 3.0
        c.eq(jobs.resume_tick(), None, 'Overpass: with a quiet window of one second the request still does not leave before ten seconds after the previous one', what='gap holds')
        clk[0] = 10.5
        c.ok(bool(jobs.resume_tick()), '', 'and goes at ten seconds')
        jobs.cancel(jobs.cur.id)


@case('K1477', 'A cession during the pause between two attempts of ground/fetch sends no further request: Overpass is asked ONCE in all (the wait of the server is never skipped); an answer kept for a request that gave up is freed after HELPER_KEEP_S',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 2; Sécurisation, review of c886b1069d14): red before: after the interrupted pause the loop called the helper again and a second Overpass request left a few hundredths of a second after the 429')
def k1477(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, G, net, jobs, clk, data = _world(td)
        calls, paused, held = [], threading.Event(), []

        def get(url, timeout=120):
            calls.append(url)
            return (429, b'') if len(calls) == 1 else (200, net.answer)

        def pause(seconds):      # the pause of the job between two attempts: it ends when the place is asked (as Job.pause does)
            paused.set()
            end = time.time() + 8
            while held and not held[0]._cancel.is_set() and time.time() < end:
                time.sleep(0.005)
        G.GET, G.SLEEP = get, pause
        _auto(jobs)
        origin = jobs.cur
        held.append(origin)
        c.ok(paused.wait(8), '', 'the first attempt got 429: the job pauses before the next one')
        clk[0] = 1.0
        jobs.start('gesture', 'run', {}, author='TST')
        origin.thread.join(5)
        c.eq((origin.data['state'], origin.data.get('yielded'), len(calls)), ('cancelled', True, 1),
             'the job ceded during its pause and NO second request left: Overpass was asked once in all', what='one request')
        c.eq(jobs.view(origin.id).get('queued'), True, 'the request waits in the queue for its resume', what='queued')
    J._HELPERS.clear()
    stale = {'tag': 'x', 'done': threading.Event(), 'result': b'x', 'error': None, 'at': time.monotonic() - J.HELPER_KEEP_S - 1}
    stale['done'].set()
    fresh = {**stale, 'done': threading.Event(), 'at': time.monotonic()}
    fresh['done'].set()
    J._HELPERS.update({'ground/fetch': stale, 'base/update': fresh})
    c.eq((J.helper_purge(), sorted(J._HELPERS)), (1, ['base/update']), 'the purge frees an answer kept longer than HELPER_KEEP_S and keeps a fresh one', what='purge')
    J._HELPERS.clear()
