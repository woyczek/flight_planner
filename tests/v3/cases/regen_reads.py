"""Area K - the reads of the launcher that run beside a long job (SOG-0841, lot 1) and the bounds of the files of data/ they open.

Rules covered
  * K1460 (SOG-0841, commit 1) the three reads of files of data/ that any pilot can write are bounded in size and fail closed: `aircraft.fleet_codes` (airline/fleet.json, 1 MiB),
    `vfr.base_icaos` (sia/base/fr/<cycle>/aerodromes.json, 20 MB) and `vfr.read_state` (the `_state.json` of a cache, 1 MiB); at the bound the file is read, one byte more it is not.
  * K1463 (SOG-0841, commit 3) `vfr_circuits.compiled_sha` (the verb vfr/circuits that ran it at each mount of the Map is gone, K2156; `aero_traces` still calls it), reads a file of sia/vfr/ of 2 000 000 bytes at most (read bounded to MAX + 1 bytes, closed failure None).
  * K1464 (SOG-0841, commit 4) a trapped file of sia/vfr/ (« [1] », not an object; two million « [ », too deep) is set aside ALONE: its fingerprint is None and the next aerodrome is still read.
  * K1461 (SOG-0841, commit 2) the lanes, read by `ast`: every verb of PARALLEL is READ_ONLY (no exception), the five reads (vfr/circuits, vfr/status, aircraft/status, proc/status, proc/lnm) are
    PARALLEL, weather/world is not, and READ_ONLY is the list of the client (frame/lib/launcher.js) plus its one named exclusion (stats/output).
  * K1462 (SOG-0841, commit 2) the six reads (the five above and pdf/status) write NOTHING: played through the launcher's jobs on an invented tree, the tree (directories and files, sizes, times) is
    the same before and after — the journal `data/local/last_results.json` included.
  * L250 / D372 (SOG-0841, commit 2) the pages, against a fake launcher whose lanes are read from tools/regen_jobs.py (a long job runs: any job outside PARALLEL is refused 409 « busy »): Données reads
    the states of Procédures, Points VFR and Aéronefs beside it (not left « busy »); the Map reads the traffic circuits through the real client of the launcher and keeps them.
"""
import ast
import contextlib
import datetime
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import types
import urllib.parse
import types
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


@case('K1461', 'Lanes of the launcher: every verb of PARALLEL is READ_ONLY (no exception), the four reads of SOG-0841 that remain are PARALLEL (vfr/circuits is gone, K2156), weather/world is not, and READ_ONLY is the list of the client plus stats/output',
      'K', static=True, tags=('launcher',),
      rule='SOG-0841 (lot 1; Sécurisation 7 Dec 2026): a verb goes PARALLEL only if it writes NOTHING, not even a cache; pdf/status was PARALLEL without being READ_ONLY and wrote last_results.json')
def k1461(c):
    lanes = _sets(ROOT / 'tools' / 'regen_jobs.py', {'READ_ONLY', 'PARALLEL', 'BACKGROUND', 'SIDE'})
    ro, par = lanes['READ_ONLY'], lanes['PARALLEL']
    five = {('vfr', 'status'), ('aircraft', 'status'), ('proc', 'status'), ('proc', 'lnm')}      # four since 20 Dec 2026: vfr/circuits is gone (K2156)
    c.eq(sorted(par - ro), [], 'every verb of PARALLEL is READ_ONLY: the list of the exceptions is EMPTY', what='PARALLEL in READ_ONLY')
    c.eq(sorted(five - par), [], 'the four reads of SOG-0841 that remain are PARALLEL', what='five reads')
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


@case('K1462', 'The five reads that run beside a long job write nothing: vfr/status, aircraft/status, proc/status, proc/lnm and pdf/status, played through the jobs of the launcher on an invented tree, leave the tree (directories and files) as it was',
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
    plays = [(('vfr', 'status'), {'cycle': '2026-12-03'}), (('aircraft', 'status'), {}), (('proc', 'status'), {'states': ['LF']}),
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
                job = jobs.reads.get(got['job']) or jobs.cur      # this read, by its id: `next(iter(reads))` is the OLDEST one, so the next four were never joined and the folder was removed under their thread
                job.thread.join(20)
                states.append((f'{key[0]}/{key[1]}', job.data['state']))
            after = _tree(Path(td))
        finally:
            pdf_guard.versions = pdf_guard.versions_before
            pdf_guard._STATUS['value'] = None
    c.eq([s for _, s in states], ['done'] * 5, f'the five reads end done ({states})', what='five reads played')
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
      'L', tags=('data', 'launcher'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='SOG-0841 (lot 1): proc/status, vfr/status and aircraft/status are served beside a long job (PARALLEL, tools/regen_jobs.py: the fake launcher takes its lanes from that file) and the page no longer refuses itself the read while an operation runs; red before: the three lines stayed unread (state « busy »), no read left')
def l250(c):
    import importlib
    D = importlib.import_module('cases.data')
    lang = c.lang
    R = D._running(id='o1', set='base', verb='update', args={}, step='Lecture des sources', done=3, total=40, unit='zones')   # a job of another page or of the launcher itself, as the 409 of a refused start names it
    setstate = {
        'proc': {'ok': True, 'cycle': '2026-10-29', 'states': {'LF': {'state': 'missing', 'reasons': [{'code': 'not-built'}]}, 'K': {'state': 'up-to-date', 'reasons': []}}},
        'vfr': {'ok': True, 'cycle': '2026-10-29', 'state': 'stale', 'reasons': [{'code': 'partial', 'have': 5, 'expected': 12}], 'cached': {'have': 5, 'expected': 12, 'remaining': 7}, 'built': {'total': 5, 'atCycle': 5, 'stale': 0}},
        'aircraft': {'ok': True, 'state': 'up-to-date', 'reasons': [], 'files': {'db': True, 'perf': True}, 'published': 'same'}}
    st = D._l102_open(c, extra_verbs=['proc/status', 'vfr/status', 'aircraft/status'], setstate=setstate, launcher_kw={'busy_running': R}, st_set={'refuse': _long_job(R)})
    c.until("document.querySelectorAll('details.d-fold [data-fold-why=not-built], details.d-fold [data-fold-why=partial]').length === 2", timeout=15000, what='the lines of the sets say what the launcher says, a long job running')
    todo = D._trow('dsTodo', lang, after='    dsTodo:')
    SS = lambda k: D._trow(k, lang, after='  ss: {')
    line = lambda g: c.js(f"(e => e ? [e.dataset.foldState, e.dataset.foldWhy || '', e.textContent.replace(/\s+/g, ' ').trim()] : null)(document.querySelector('[data-body] > details.f-group[data-group={g}] .d-fstate'))")
    pr, vf = line('proc'), line('vfr')
    c.eq([pr[0], pr[1]], ['todo', 'not-built'], 'Procédures: the State not built is named, read beside the job', what='proc line')
    c.eq([vf[0], vf[1], norm(vf[2])], ['count', 'partial', norm(SS('partial').replace('{n}', '5').replace('{of}', '12'))], 'Points VFR: a neutral count, 5 of 12 (SOG-0952: not « à faire »), read beside the job', what='vfr line')
    reads = sorted(r[0] for r in st.get('setstate_reads', []))
    c.eq(reads[:3], ['aircraft', 'proc', 'vfr'], 'one read per set reached the launcher, none refused', what='reads')
    refused = [p for p in st['posts'] if (p.get('set'), p.get('verb')) in {('proc', 'status'), ('vfr', 'status'), ('aircraft', 'status')}]
    c.ok(len(refused) >= 3, str(len(refused)), 'the three posts left')
    c.check_errors()


@case('D372', 'No more extractor (the user, 19 Dec 2026): the Map, opened in the VFR view on an aerodrome, asks the launcher NOTHING about the traffic circuits of an '
      'extraction file — no job vfr/circuits through the real client of the launcher, though a file is deposited; nothing is erased either (no write is asked)',
      'D', tags=('maps', 'launcher'), screens=False, designs=('standard',), night=False, langs4=False,
      rule='The relay, 19 Dec 2026, the user\'s decision: « plus d\'extracteur, la Carte ne dit plus rien d\'un fichier d\'extraction »; a file already deposited is '
           'neither erased nor read. Was: the read of vfr/circuits beside a long job (SOG-0841 lot 1). The fake launcher of cases/data.py, its posts recorded')
def d372(c):
    import importlib
    D = importlib.import_module('cases.data')
    M = importlib.import_module('cases.maps_recode')
    st = D._launcher(c, [], verbs=D._VERBS + ['vfr/circuits'])
    sq = lambda la, lo, d: [{'lat': la - d, 'lon': lo - d}, {'lat': la - d, 'lon': lo + d}, {'lat': la + d, 'lon': lo + d}, {'lat': la + d, 'lon': lo - d}]
    st['circuits'] = {'ok': True, 'aerodromes': {'LFRS': {'state': 'current', 'circuits': [
        {'id': 'RWY03-A', 'aircraft': 'fixed', 'altitude': {'ft': 1000, 'ref': 'AAL'}, 'closed': True, 'hand': 'right', 'points': sq(47.1569, -1.6078, .02)}]}}}
    c.page.set_viewport_size({'width': 1280, 'height': 760})
    c.open('maps', docs=M.fdocs(M.flight()) + [['cache/maps/ui.json', {'preset': 'vfr', 'layers': {}}, 'cache']], flight=False, airfields=True, wait=False)
    c.ready('maps', sheet=True)
    c.js(M._STATE_JS)
    M.hook_map(c)
    c.js("() => { window.__mp.S.ctx.aerodb.vfrRoutes = async icao => icao === 'LFRS' ? { routes: [], points: [], analysis: {} } : null; window.__mp.S.vfr = new Map(); return true }")
    c.js("async () => { const V = await import('/modules/maps/vfr.js'); V.pinAd({ icao: 'LFRS', name: '', lat: 47.1569, lon: -1.6078 }); "
         "window.__mpMap.jumpTo({ center: [-1.6078, 47.1569], zoom: 11 }); return true }")
    c.wait(3000)
    posts = [(p.get('set'), p.get('verb')) for p in st['posts']]
    c.ok(('vfr', 'circuits') not in posts, str(posts), 'the extraction file is not asked of the launcher (red before: the job vfr/circuits)')
    lines = c.js("() => [...document.querySelectorAll('.mp-vfr-circ')].map(e => e.dataset.circuit)")
    c.ok('extracted' not in lines, str(lines), 'nothing of the extraction file on the card')
    c.check_errors()


@case('L1302', 'The fake launcher answers a poll by the post its id was given to, never by the last post: reads of different kinds posted one after the other (cycle, status, the circuits, base/charts) are polled afterwards, the FIRST one last, and each gets its own result; a read nobody scripted is an error job, not an exception of the handler',
      'L', tags=('launcher',), screens=False, designs=('standard',), night=False, langs4=False,
      rule='SOG-0841 (12 Dec 2026, D372 red by the order of the reads): the fake launcher of cases/data.py answered every poll from posts[-1] (all the jobs share the id j1): the poll of a read got the answer of the read posted after it, or an IndexError of the handler; red before: the four ids were j1 and the results those of the last post')
def l1302(c):
    import importlib
    D = importlib.import_module('cases.data')
    st = D._launcher(c, [], verbs=D._VERBS + ['vfr/circuits'])
    st['cycle'] = {'ok': True, 'cycle': '2611', 'from': 'cycle'}
    st['status'] = {'ok': True, 'zones': {}, 'from': 'status'}
    st['circuits'] = {'ok': True, 'aerodromes': {}, 'from': 'circuits'}
    c.page.goto(f'{c.base}/docs/CHANGELOG.md', wait_until='load')   # a page with no script of the suite: only this case posts to the launcher
    got = c.js("""async () => {
      const post = async b => (await (await fetch('/__setup/regen/job', { method: 'POST', body: JSON.stringify(b) })).json()).job;
      const get = async id => await (await fetch('/__setup/regen/job?id=' + id)).json();
      const ids = [await post({ set: 'base', verb: 'cycle', args: { zone: 'LF' } }), await post({ set: 'base', verb: 'status', args: {} }),
        await post({ set: 'vfr', verb: 'circuits', args: {} }), await post({ set: 'base', verb: 'charts', args: { action: 'published' } })];
      const back = [];
      for (const id of [...ids].reverse()) back.unshift(await get(id));   // the last posted is polled first, the first posted last
      return [ids, back.map(v => v.state), back.map(v => (v.result || {}).from || null), back[3].result] }""")
    c.eq(got, [['jcy', 'jst', 'jvc', 'j1'], ['done', 'done', 'done', 'error'], ['cycle', 'status', 'circuits', None], {'ok': False, 'reason': 'unreadable'}],
         'each read has its own id and its own result, whatever the order of the polls; the read nobody scripted is an error job', what='ids and results')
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
            c.ok('auto' not in gj.view() and 'auto' not in gj.data['args'], '', 'the flag is copied nowhere: not in the arguments, not in the data of the job')
            c.eq(jobs.view(jobs.cur.id).get('auto') is True, bool(jobs.cur.auto), 'the answer made for the page carries it, true only (K2213), from the live attribute', what='answer')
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
            if len(calls) == 1:
                raise OSError('no answer')      # a network failure (no answer) is the only thing retried after a pause: a 429 is an answer and is never asked again (23 Dec 2026)
            return 200, net.answer

        def pause(seconds):      # the pause of the job between two attempts: it ends when the place is asked (as Job.pause does)
            paused.set()
            end = time.time() + 8
            while held and not held[0]._cancel.is_set() and time.time() < end:
                time.sleep(0.005)
        G.GET, G.SLEEP = get, pause
        _auto(jobs)
        origin = jobs.cur
        held.append(origin)
        c.ok(paused.wait(8), '', 'the first attempt got no answer: the job pauses before the next one')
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


# ----------------------------------------------------------------------------------------------------------------------- SOG-0916 : « Travaux du lanceur »
@contextlib.contextmanager
def _locks_empty():
    """The registry of the watched locks of the launcher, emptied for a case and given back (a case that ran after the launcher was imported has its own SYNC_LOCK and AERO_LOCK there)."""
    _imports()
    import lock_watch
    saved = (dict(lock_watch._ALL), dict(lock_watch._SOURCES))
    lock_watch._ALL.clear()
    lock_watch._SOURCES.clear()
    try:
        yield lock_watch
    finally:
        lock_watch._ALL.clear()
        lock_watch._ALL.update(saved[0])
        lock_watch._SOURCES.clear()
        lock_watch._SOURCES.update(saved[1])


def _lanes(td, **kw):
    """Jobs of the launcher on an invented tree, with six invented verbs under the keys of the real ones whose class of stop is under test: vfr/fetch (clean), base/status and pdf/status (reads),
    route/compute (late: it never reads the stop), signalement/ajouter (forbidden: report), gesture/run (not classified)."""
    J, _ = _imports()
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import jobs_view
    gate = threading.Event()

    def hold(job, a, ctx):      # it ends when it is asked to stop, or when the case lets it go
        while not job.cancelled() and not gate.is_set():
            time.sleep(0.005)
        return {'ok': not job.cancelled()}

    def deaf(job, a, ctx):      # it never reads the stop: it ends when the case lets it go
        gate.wait(10)
        return {'ok': True}
    ok = lambda a: a if isinstance(a, dict) else None
    registry = {('vfr', 'fetch'): (hold, ok), ('base', 'status'): (hold, ok), ('pdf', 'status'): (hold, ok), ('route', 'compute'): (deaf, ok), ('signalement', 'ajouter'): (deaf, ok), ('gesture', 'run'): (deaf, ok)}
    data = str(Path(td) / 'data')
    Path(data).mkdir(parents=True, exist_ok=True)
    jobs = J.Jobs(registry, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False, **kw)
    return J, jobs_view, jobs, gate


def _ended(*jobs):
    for j in jobs:
        if j is not None and j.thread is not None:
            j.thread.join(5)


@case('K1660', 'The list of the jobs of the launcher (SOG-0916): empty when nothing runs; a job shows who asked (trigram + screen), why (a closed code), its arguments of the « busy » summary only (zones, terrain, action: no path, no token) and how it stops; a code out of the closed list is ignored, never refused',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist, 11 Dec 2026): « un bouton, pour voir la file d\'attente du lanceur, et annuler une action (ou toutes) […] si on annule un calcul rad, on doit savoir qui l\'a demandé, et pourquoi ». Red before: the launcher had no list route, kept no motive and no screen, and its refusal « busy » was the only place that named the running job. The list is read from this workstation only; nothing of it carries a path, a token or an address')
def k1660(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            L0 = V.listing(jobs)
            c.eq({k: L0[k] for k in ('ok', 'held', 'place', 'side', 'reads', 'max_reads', 'queue', 'locks')}, {'ok': True, 'held': '', 'place': None, 'side': None, 'reads': [], 'max_reads': 6, 'queue': [], 'locks': []}, 'nothing runs: no place, no side, no read, no queue, no lock', what='empty')
            c.eq(sorted(V.listing(jobs)), ['at', 'failed', 'held', 'locks', 'max_reads', 'ok', 'place', 'queue', 'reads', 'side'], 'the list has these keys and no other (`failed`: the reading of the charts that broke down, null otherwise)', what='keys')
            r = jobs.start('vfr', 'fetch', {'zones': ['fr', 'be'], 'icao': 'LFPO', 'action': 'x', 'path': 'Z:/invented/place', 'token': 'tk-invented-1', 'deep': {'a': 1}}, author='TST', why='update-data', screen='data')
            c.eq(r.get('ok'), True, f'a clean job starts ({r})', what='started')
            L = V.listing(jobs)
            p = L['place']
            c.eq({k: p[k] for k in ('id', 'set', 'verb', 'args', 'author', 'screen', 'why', 'auto', 'stop', 'effect', 'also', 'cause', 'cancelling')},
                 {'id': r['job'], 'set': 'vfr', 'verb': 'fetch', 'args': {'zones': ['fr', 'be'], 'icao': 'LFPO', 'action': 'x'}, 'author': 'TST', 'screen': 'data', 'why': 'update-data', 'auto': False, 'stop': 'clean', 'effect': 'taken-stays', 'also': '', 'cause': '', 'cancelling': False},
                 'the place shows who (trigram, screen), why, the arguments of the « busy » summary only, and how it stops', what='place')
            c.ok(all(k in p for k in ('age', 'step', 'done', 'total', 'unit', 'alive', 'silent', 'started')), sorted(p), 'and its age, step, progress and signs of life')
            dumped = json.dumps(L)
            c.ok('invented' not in dumped and 'tk-' not in dumped and '"deep"' not in dumped, dumped[:200], 'no path, no token, no other argument anywhere in the list')
            long = jobs.start('pdf', 'status', {'zones': ['fr', 'z' * 32, 'be', 7, 'a b', '../x'], 'icao': 'L' * 50, 'action': 'x' * 100}, author='TST')
            c.eq(long.get('ok'), True, 'a read with arguments far too long starts (the check of the verb is not the business of this list)', what='long start')
            lv = {e['id']: e for e in V.listing(jobs)['reads']}[long['job']]
            c.eq(lv['args'], {'zones': ['fr', 'be']}, 'the list bounds the VALUES too, not only the keys: a zone of 32 signs, a number, a text with a space or a dot are dropped, an aerodrome of 50 signs and an action of 100 signs do not come out', what='bounded values')
            c.ok('z' * 12 not in json.dumps(V.listing(jobs)) and 'x' * 30 not in json.dumps(V.listing(jobs)) and 'LLLL' not in json.dumps(V.listing(jobs)), '', 'nothing of them is anywhere in the list')
            r2 = jobs.start('base', 'status', {}, author='TST', why='Flight-Plan', screen=['fuel'])
            r3 = jobs.start('pdf', 'status', {}, author='TST', why='check-state', screen='frame')
            c.eq((r2.get('ok'), r3.get('ok')), (True, True), 'two reads start beside the place', what='reads')
            reads = {e['id']: e for e in V.listing(jobs)['reads']}
            c.eq((reads[r2['job']]['why'], reads[r2['job']]['screen'], reads[r3['job']]['why'], reads[r3['job']]['screen']), ('', '', 'check-state', 'frame'),
                 'a code out of the closed list (« Flight-Plan », a list) is ignored: the field stays empty, the job is not refused; a code of the list is kept', what='closed list')
            c.eq([(e['stop'], e['effect']) for e in reads.values()], [('clean', 'nothing-undone')] * 3, 'a read writes nothing: clean, nothing undone', what='reads class')
            c.eq(jobs.view(r['job'])['why'], 'update-data', 'the page that follows its job reads the same two fields in its own view', what='view')
        finally:
            gate.set()
            jobs.cancel(jobs.cur.id) if jobs.cur else None
            _ended(jobs.cur, *jobs.reads.values())


@case('K1661', 'Stop class « clean » (SOG-0916): cancelling from the list stops the job, says « pilot » (cut_by), gives the consequence; a ceded request leaves the queue; « cancel all » cuts the clean jobs, the reads and the queue and says so',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist: « avec les conséquences affichées »; a verb whose clean stop is not PROVEN is classed forbidden). Red before: no cut_by, no consequence, no « cancel all ». The clean verbs have been read line by line: the stop is read between two units of work and what is written is replaced atomically, or the verb stops before writing')
def k1661(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            j = jobs.start('vfr', 'fetch', {}, author='TST', why='update-data', screen='data')['job']
            v = V.cancel(jobs, {'id': j, 'via': 'list'})
            c.eq(v, {'ok': True, 'job': j, 'stop': 'clean', 'effect': 'taken-stays', 'also': ''}, 'cancelling a clean job from the list answers its class and its consequence', what='clean cancel')
            _ended(jobs.cur)
            c.eq((jobs.view(j)['state'], jobs.view(j)['cut_by']), ('cancelled', 'pilot'), 'the job ends « cancelled », cut by « pilot » (the page that follows it writes « Annulé depuis les travaux du lanceur. »)', what='cut_by pilot')
            # « cancel all »: a place, two reads
            jobs.start('vfr', 'fetch', {}, author='TST')
            place = jobs.cur
            a, b = jobs.start('base', 'status', {}, author='TST')['job'], jobs.start('pdf', 'status', {}, author='TST')['job']
            r = V.cancel(jobs, {'all': True})
            c.eq((r['ok'], sorted(r['cut']), r['asked'], r['kept']), (True, sorted([place.id, a, b]), [], []), '« cancel all » cuts the clean place and the reads: nothing asked, nothing kept', what='all clean')
            _ended(place, *jobs.reads.values())
            c.eq(V.listing(jobs)['place'], None, 'and the list is empty after', what='empty after')
        finally:
            gate.set()
            _ended(jobs.cur, *jobs.reads.values())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, G, net, jobs, clk, data = _world(td)
        import jobs_view as V
        try:
            r = jobs.start('ground', 'fetch', {'icao': 'LFPO'}, author='TST', page_auto=True, why='keep-fresh', screen='maps')
            gj = jobs.cur
            c.ok(net.entered.wait(8), '', 'the automatic reading is on its way')
            jobs.start('gesture', 'run', {}, author='TST')
            gj.thread.join(5)
            jobs.cur.thread.join(5)
            q = V.listing(jobs)['queue']
            c.eq([{k: e[k] for k in ('id', 'set', 'verb', 'args', 'author', 'screen', 'why', 'tries', 'stop', 'effect')} for e in q],
                 [{'id': gj.id, 'set': 'ground', 'verb': 'fetch', 'args': {'icao': 'LFPO'}, 'author': 'TST', 'screen': 'maps', 'why': 'keep-fresh', 'tries': 1, 'stop': 'clean', 'effect': 'nothing-undone'}],
                 'a request ceded to a gesture is in the list with who asked it, why, and its tries; leaving the queue undoes nothing', what='queue')
            r = V.cancel(jobs, {'all': True})
            c.eq((r['cut'], r['asked'], r['kept'], V.listing(jobs)['queue'], jobs.view(gj.id).get('gaveUp')), ([gj.id], [], [], [], True), '« cancel all » takes the ceded request out of the queue (the page that followed it reads « gaveUp »)', what='queue cut')
        finally:
            net.hold.set()


@case('K1662', 'Stop class « late » (SOG-0916): route/compute is asked to stop and goes on to its end (the engine has no stop point): the list says « runs to its end » BEFORE, « stop asked » AFTER, and « cancel all » names it as asked, not cut',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist: « tardive : route/compute, route/levels »). Red before: a cancelled route computation looked cancelled while its result was already computed and its cache written. The list never promises more than the code does')
def k1662(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            j = jobs.start('route', 'compute', {'action': 'compute', 'fl': 90, 'adep': 'LFPG', 'adest': 'LFMN', 'route': 'DCT'}, author='TST', why='auto-level', screen='fuel')['job']
            p = V.listing(jobs)['place']
            c.eq(p['args'], {'action': 'compute', 'level': 90}, 'the line says the LEVEL and nothing of the flight: an integer, no departure, no arrival, no route', what='level')
            c.ok('LFPG' not in json.dumps(V.listing(jobs)) and 'DCT' not in json.dumps(V.listing(jobs)), '', 'the list carries no aerodrome of the flight nor its route')
            c.eq([V._args({'fl': x}, ('route', 'compute')) for x in (5, 700, True, '90', None)], [{}] * 5, 'a level out of 10..660, a boolean, a text or nothing: no level', what='level bounds')
            c.eq([V._args(a, ('route', 'levels')) for a in ({'levels': [90]}, {'levels': [90, 100, 5]}, {'levels': []}, {'levels': 'x'})], [{'level': 90}, {'levels': [90, 100]}, {}, {}], 'route/levels: one level is `level`, several are `levels` (at most twelve, each 10..660)', what='levels args')
            c.eq((p['stop'], p['effect'], p['cause'], p['why'], p['screen'], p['author'], p['cancelling']), ('late', 'runs-to-end', '', 'auto-level', 'fuel', 'TST', False), 'a route computation: late, runs to its end; who asked and why (« for the Auto level ») are in the list', what='before')
            v = V.cancel(jobs, {'id': j, 'via': 'list'})
            c.eq(v, {'ok': True, 'job': j, 'stop': 'late', 'effect': 'runs-to-end', 'also': ''}, 'cancelling from the list is accepted and says what will happen', what='late cancel')
            p = V.listing(jobs)['place']
            c.eq((p['id'], p['cancelling'], jobs.view(j)['state'], jobs.view(j)['cut_by']), (j, True, 'running', 'pilot'), 'after the stop is asked the job still runs (nobody reads the stop): « cancelling », cut by the pilot', what='after')
            r = V.cancel(jobs, {'all': True})
            c.eq((r['cut'], r['asked'], r['kept']), ([], [j], []), '« cancel all » names it as ASKED, not cut', what='all asked')
            gate.set()
            _ended(jobs.cur)
            c.eq(jobs.view(j)['state'], 'cancelled', 'it ends « cancelled » once its end is reached', what='ended')
            lv = V.stop_of(('route', 'levels'))
            c.eq((lv['stop'], lv['effect']), ('late', 'stops-between-levels'), 'route/levels is late too: it stops between two levels, never during one', what='levels')
        finally:
            gate.set()
            _ended(jobs.cur)


@case('K1663', 'Stop class « forbidden » (SOG-0916): the list refuses to cut a job whose stop is not clean (409 forbidden, with its cause), « cancel all » leaves it running and names it, and a verb not classified is forbidden « unproven »; the plain cancel of a page is unchanged',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist: « un verbe dont l\'arrêt propre n\'est pas PROUVÉ est classé interdit pour l\'écran »). Red before: any job could be cancelled by its id, the writes of a report or an import included. The plain { id } of a page stays as it was (the page of a job keeps its own « Arrêter »)')
def k1663(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            j = jobs.start('signalement', 'ajouter', {}, author='TST', why='report-issue', screen='help')['job']
            p = V.listing(jobs)['place']
            c.eq((p['stop'], p['effect'], p['cause']), ('forbidden', '', 'report'), 'a report is forbidden, cause « report »', what='report')
            v = V.cancel(jobs, {'id': j, 'via': 'list'})
            c.eq(v, {'ok': False, 'status': 409, 'reason': 'forbidden', 'cause': 'report', 'job': j}, 'the list cannot cut it: 409, forbidden, its cause', what='refused')
            r = V.cancel(jobs, {'all': True})
            c.eq((r['cut'], r['asked'], r['kept']), ([], [], [{'id': j, 'set': 'signalement', 'verb': 'ajouter', 'cause': 'report'}]), '« cancel all » leaves it and names it with its cause', what='all kept')
            p = V.listing(jobs)['place']
            c.eq((p['cancelling'], jobs.view(j)['cut_by']), (False, ''), 'it was not even asked to stop', what='untouched')
            c.eq(V.cancel(jobs, {'id': j}).get('ok'), True, 'the plain { id } of a page is accepted as before (the launcher does not take away the stop of a page from its own job)', what='plain')
            gate.set()
            _ended(jobs.cur)
            gate.clear()
            jobs.start('gesture', 'run', {}, author='TST')
            p = V.listing(jobs)['place']
            c.eq((p['stop'], p['cause']), ('forbidden', 'unproven'), 'a verb that is not classified is forbidden, cause « unproven »', what='unproven')
            c.eq(V.cancel(jobs, {'id': p['id'], 'via': 'list'}).get('cause'), 'unproven', 'and the list does not cut it', what='unproven refused')
        finally:
            gate.set()
            _ended(jobs.cur)


@case('K1664', 'Who cut the job (SOG-0916): « pilot » for a cancel, « yield » for a cession to a gesture, « release » for a place given back by a page (with its trigram), « guard » for the launcher itself (with the reason and the seconds of silence); the first one stays',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist: « celui dont le travail est coupé en est prévenu »; « Place rendue par {trigramme} » / « Arrêté par le lanceur : sans réponse depuis 5 min »). Red before: a cancelled job, a ceded one, a freed one and one stopped by the guard all ended « cancelled » with nothing to tell the page who did it')
def k1664(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, G, net, jobs, clk, data = _world(td)
        try:
            jobs.start('ground', 'fetch', {'icao': 'LFPO'}, author='TST', page_auto=True)
            gj = jobs.cur
            c.ok(net.entered.wait(8), '', 'the automatic reading is on its way')
            c.eq(gj.data['cut_by'], '', 'before anything: nobody cut it', what='before')
            jobs.start('gesture', 'run', {}, author='TST')
            gj.thread.join(5)
            c.eq(jobs.view(gj.id)['cut_by'], 'yield', 'ceded to a gesture: « yield » (also in the view kept for the page that followed it)', what='yield')
            jobs.cur.thread.join(5)
        finally:
            net.hold.set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td, stale_s=0)
        try:
            j = jobs.start('vfr', 'fetch', {}, author='TST')['job']
            c.eq(jobs.release_job(j, 'ABC').get('released'), True, 'a job that does not answer is given back by a page (here: no sign of life is tolerated)', what='freed')
            d = jobs.view(j)
            c.eq((d['cut_by'], d['cut_why'], d['cut_author']), ('release', '', 'ABC'), 'given back by a gesture: « release », with the trigram of the page (« Place rendue par ABC »), no guard reason', what='release')
            gate.set()
            _ended(jobs.cur)
            gate.clear()
            k = jobs.start('vfr', 'fetch', {}, author='TST')['job']
            jobs.cancel(k, author='XYZ')
            jobs.release_job(k)
            d = jobs.view(k)
            c.eq((d['cut_by'], d['cut_author']), ('pilot', 'XYZ'), 'cancelled by the pilot (with the trigram of the page), then freed: the first stays', what='first stays')
            gate.set()
            _ended(jobs.cur)
            gate.clear()
            first = jobs.start('base', 'status', {}, author='TST')
            read = jobs.reads[first['job']]      # a read never takes the place (K2157): it is a read of its own
            jobs.start('pdf', 'status', {}, author='TST')      # a start runs the guard of the reads: the first has given no sign of life (stale_s = 0)
            c.eq((read.data['cut_by'], read.data['cut_why'], isinstance(read.data['cut_silent'], int), read.data['cut_author']), ('guard', 'silent', True, ''), 'stopped by the launcher itself: « guard », the reason « silent », the seconds of silence, nobody\'s trigram', what='guard')
            c.eq(read.data['result'].get('reason'), 'released', 'and its result keeps saying released (the pages that read it are not changed)', what='result')
        finally:
            gate.set()
            _ended(jobs.cur, *jobs.reads.values())


@case('K1665', 'The locks that block in silence (SOG-0916): the synchronisation and the aeronautical download say who holds and who WAITS (a second synchronisation is « waiting »), by age only; the lock behaves as before (with, non-blocking acquire); the pass of the aircraft types counts its queue; none can be cut',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist: « une seconde synchronisation en attente doit y apparaître en attente »). Red before: SYNC_LOCK and AERO_LOCK were plain locks: a second synchronisation waited in its thread and nothing showed it. Ages only: not who, not a path, not an address')
def k1665(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty() as LW:
        J, V, jobs, gate = _lanes(td)
        sync, aero = LW.Watched('sync'), LW.Watched('aero-fetch')
        free, got = threading.Event(), threading.Event()

        def holder():
            with sync.by(V.who({'author': 'XYZ', 'screen': 'no-such-screen'}, False)):
                got.set()
                free.wait(10)
        t1 = threading.Thread(target=holder, daemon=True)

        def waiter():
            with sync.by(V.who({'author': 'abc', 'screen': 'data'}, True)):
                pass
        t2 = threading.Thread(target=waiter, daemon=True)
        try:
            c.eq(V.listing(jobs)['locks'], [], 'no lock held: nothing in the list', what='none')
            t1.start()
            c.ok(got.wait(5), '', 'the first synchronisation holds the lock')
            c.eq(sync.acquire(blocking=False), False, 'the lock refuses a non-blocking acquire while held (base/move-sources relies on it)', what='non-blocking')
            t2.start()
            end = time.time() + 5
            while time.time() < end and len(V.listing(jobs)['locks']) < 2:
                time.sleep(0.01)
            rows = V.listing(jobs)['locks']
            c.eq([(r['kind'], r['state'], r['stop'], r['cause']) for r in rows], [('sync', 'running', 'forbidden', 'sync'), ('sync', 'waiting', 'forbidden', 'sync')], 'the second synchronisation is « waiting », the first « running »; none can be cut (cause « sync »)', what='rows')
            c.eq(sorted(rows[0]), ['age', 'also', 'author', 'cause', 'effect', 'kind', 'paired', 'screen', 'state', 'stop'], 'a synchronisation row carries an age, codes, the trigram, the screen and « from a paired device »: no name of a device, no path, no address', what='keys')
            c.eq([(r['author'], r['screen'], r['paired']) for r in rows], [('XYZ', '', False), ('', 'data', True)], 'the holder (a screen out of the list is ignored) and the waiter (a trigram that is not upper case is ignored; from a paired device)', what='who')
            c.eq(V.cancel(jobs, {'all': True})['kept'], [{'kind': 'sync', 'state': 'running', 'cause': 'sync'}, {'kind': 'sync', 'state': 'waiting', 'cause': 'sync'}], '« cancel all » names both and cuts neither', what='all')
            free.set()
            t1.join(5)
            t2.join(5)
            c.eq(V.listing(jobs)['locks'], [], 'when they are done the list is empty again (the count of waits is back to zero)', what='after')
            aero.acquire()
            rows = V.listing(jobs)['locks']
            c.eq(([(r['kind'], r['state'], r['cause']) for r in rows], sorted(rows[0])), ([('aero-fetch', 'running', 'no-stop')], ['age', 'also', 'cause', 'effect', 'kind', 'state', 'stop']), 'the aeronautical download holds a lock with no stop point: « no-stop » (no author: only a synchronisation can come from another device)', what='aero')
            aero.release()
            LW.source('aircraft-pass', lambda: {'running': 12, 'queued': 3})
            rows = V.listing(jobs)['locks']
            c.eq([(r['kind'], r['state'], r['age'], r['queued'], r['cause']) for r in rows], [('aircraft-pass', 'running', 12, 3, 'no-stop')], 'the pass of the aircraft types: running, its age, the NUMBER of codes waiting (not the codes)', what='aircraft')
        finally:
            free.set()


@case('K1666', 'The class of each verb (SOG-0916): every verb the table names exists, the codes are of the closed lists, the verbs whose clean stop is not proven are forbidden « unproven », the reads are clean, the proc verbs are clean, the lists are the ones announced to the screen',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist: « un verbe dont l\'arrêt propre n\'est pas PROUVÉ est classé interdit »). The table of tools/jobs_view.py is checked against the real registry: a verb renamed would fall silently to « unproven ». base/collect, base/charts-build, aircraft/fetch and aircraft/build stay unproven until their stop is read line by line')
def k1666(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import jobs_view as V
    import regen_jobs as J
    found, failed = {}, []
    for f in sorted((ROOT / 'tools' / 'regen').glob('*.py')):
        if f.name.startswith('_'):
            continue
        try:
            found.update(_verbs(f.stem).VERBS)
        except Exception as e:      # a game that does not load here is not this case's business
            failed.append((f.name, str(e)[:80]))
    c.ok(len(found) > 50, f'{len(found)} verbs, failed: {failed}', 'the real registry is read (more than 50 verbs)')
    named = sorted(set(V.BY_VERB) | set(V.FORBIDDEN))
    c.eq([k for k in named if k not in found and not any(n.startswith(k[0]) for n, _ in failed)], [], 'every verb named in the table exists in the registry (a verb renamed would fall to « unproven » without a word)', what='named exist')
    every = {k: V.stop_of(k) for k in found}
    c.eq(sorted({v['stop'] for v in every.values()}), ['clean', 'forbidden', 'late'], 'the three classes are all used', what='classes')
    c.eq([k for k, v in every.items() if v['effect'] not in V.EFFECTS + ('',) or v['also'] not in V.EFFECTS + ('',) or v['cause'] not in V.CAUSES + ('',)], [], 'every effect and every cause is of the closed lists', what='closed')
    c.eq([k for k, v in every.items() if (v['stop'] in ('clean', 'late') and (not v['effect'] or v['cause'])) or (v['stop'] == 'forbidden' and (v['effect'] or not v['cause']))], [], 'a clean or late verb says its consequence and no cause; a forbidden one says its cause and no consequence', what='shape')
    c.eq([V.stop_of(k)['cause'] for k in (('base', 'collect'), ('aircraft', 'fetch'), ('aircraft', 'build'), ('gesture', 'run'))], ['unproven'] * 4, 'base/collect, aircraft/fetch, aircraft/build and an unknown verb: forbidden « unproven »', what='unproven')
    c.eq((V.stop_of(('route', 'import-rad'))['cause'], V.stop_of(('signalement', 'ajouter'))['cause'], V.stop_of(('base', 'build'))['effect'], V.stop_of(('route', 'compute'))['effect']),
         ('rad-write', 'report', 'zone-not-installed', 'runs-to-end'), 'the import of the RAD (in writing) and a report are forbidden with their cause; a zone build leaves the zone not installed; a computation runs to its end', what='named')
    c.eq([k for k in J.PARALLEL if k in found and (V.stop_of(k)['stop'], V.stop_of(k)['effect']) != ('clean', 'nothing-undone')], [], 'every verb of the lane PARALLEL (a read that writes nothing, not even a cache: K1461) is clean, nothing undone', what='reads')
    c.eq([k for k in found if k[0] == 'proc' and k not in J.PARALLEL and V.stop_of(k)['stop'] != 'clean'], [], 'every proc verb that writes is clean (the stop is read before the file and before the commit of an aerodrome)', what='proc')
    c.eq((V.WHY, V.SCREEN, V.CUT_BY), (('flight-plan', 'auto-level', 'keep-fresh', 'screen-open', 'update-data', 'build-base', 'import-files', 'check-state', 'report-issue', 'readers-changed', 'downloaded', 'vac-arrived', 'other'),
                                       ('fuel', 'maps', 'report', 'data', 'flightlog', 'website', 'settings', 'help', 'missions', 'frame'), ('pilot', 'yield', 'release', 'guard')), 'the closed lists are the ones announced to the screen', what='lists')
    c.eq(V.CUT_WHY, ('silent', 'cancel-ignored', 'orphan'), 'and the reasons of the guard', what='guard reasons')


@case('K1667', 'The list and the cancel are for this workstation only (SOG-0916): the route is « poste » (a paired device and the relay: refused), the handler repeats the refusal (403), « cancel all » from a paired device cuts nothing; the POST of a job carries why and screen to the job; SYNC_LOCK and AERO_LOCK are the watched ones',
      'K', static=True, tags=('launcher',),
      rule='SOG-0916 (the ergonomist: « sur le poste du lanceur seulement : la route de liste refuse un appareil appairé, comme regen/job »; Sécurisation reads the diff). Red before: no such route; the locks were plain')
def k1667(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import importlib
    import lock_watch
    L = importlib.import_module('launch')
    c.eq(L.ROUTES.get(('GET', '/__setup/regen/list')), ('_get_regen_state', 'poste', False), 'the list route is declared « poste » and not open to the relay', what='table')
    c.ok(isinstance(L.SYNC_LOCK, lock_watch.Watched) and isinstance(L.AERO_LOCK, lock_watch.Watched), '', 'SYNC_LOCK and AERO_LOCK are the watched locks')
    src = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    post = src.split('def _post_sync(self')[1].split('@route')[0]
    c.ok('with SYNC_LOCK.by(jobs_view.who(a, self._lan() or self._relay())):' in post and post.index("a['author'] = self.relay_device['trigram']") < post.index('SYNC_LOCK.by('), '', 'the synchronisation route tells who holds the lock, the relay author being fixed BEFORE the tag is taken')

    class Fake:
        def __init__(self, lan):
            self.lan, self.out, self.path = lan, [], '/__setup/regen/list'

        def _allowed(self):
            return True

        def _lan(self):
            return self.lan

        def _json(self, obj, status=200):
            self.out.append((status, obj))
    kept = L.REGEN
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        L.REGEN = jobs
        try:
            f = Fake(True)
            L.Setup._get_regen_state(f, '/__setup/regen/list')
            c.eq(f.out, [(403, {'error': 'refusé'})], 'a paired device reads no list: 403', what='lan list')
            f = Fake(False)
            L.Setup._get_regen_state(f, '/__setup/regen/list')
            c.eq((f.out[0][0], f.out[0][1]['ok'], f.out[0][1]['place']), (200, True, None), 'the workstation reads it', what='poste list')
            body = json.dumps({'set': 'vfr', 'verb': 'fetch', 'args': {}, 'author': 'TST', 'why': 'update-data', 'screen': 'data'}).encode()
            f = Fake(False)
            L.Setup._post_regen_job(f, '/__setup/regen/job', body)
            j = f.out[0][1]['job']
            c.eq((f.out[0][0], jobs.view(j)['why'], jobs.view(j)['screen'], jobs.view(j)['author']), (200, 'update-data', 'data', 'TST'), 'the POST of a job carries why and screen (and the trigram) to the job', what='post fields')
            f = Fake(True)
            L.Setup._post_regen_job(f, '/__setup/regen/job/cancel', json.dumps({'all': True}).encode())
            c.eq((f.out, jobs.view(j)['state']), ([(403, {'error': 'refusé'})], 'running'), '« cancel all » from a paired device is refused and cuts nothing', what='lan all')
            f = Fake(True)
            L.Setup._post_regen_job(f, '/__setup/regen/job/cancel', json.dumps({'id': j, 'via': 'list'}).encode())
            c.eq((f.out, jobs.view(j)['state']), ([(403, {'error': 'refusé'})], 'running'), 'nor does a paired device cut one job', what='lan one')
            f = Fake(False)
            L.Setup._post_regen_job(f, '/__setup/regen/job/cancel', json.dumps({'all': True}).encode())
            c.eq((f.out[0][0], f.out[0][1]['cut']), (200, [j]), 'the workstation does', what='poste all')
        finally:
            gate.set()
            L.REGEN = kept
            _ended(jobs.cur)


def _charts_world(td, store=None, chartsnext=True, **kw):
    """The jobs of the launcher with a fake « Procédures · Construire » (it ends at once, and says `chartsNext`) and a fake chart reading that runs until `gate` is set or it is asked to stop; the simulated clock."""
    J, _ = _imports()
    J._HELPERS.clear()
    clk, gate, runs = [0.0], threading.Event(), []
    ok = lambda a: a if isinstance(a, dict) else None
    check_charts = lambda a: {} if a == {} else {'kept': True} if a == {'kept': True} else None

    def proc_build(job, a, ctx):
        return {'ok': True, **({'chartsNext': True} if chartsnext is True else {})}

    def charts(job, a, ctx):
        runs.append(job.id)
        job.step('lecture des cartes', 0, 654, 'charts')
        while not gate.is_set():
            if job.cancelled():
                return {'ok': False, 'reason': 'cancelled'}
            time.sleep(0.005)
        return {'ok': True}
    registry = {('proc', 'build'): (proc_build, ok), ('base', 'charts-build'): (charts, check_charts), **_gesture_verbs()}
    data = Path(td) / 'data'
    data.mkdir(parents=True, exist_ok=True)
    jobs = J.Jobs(registry, ctx={'data': str(data), 'secrets': str(data)}, clock=lambda: clk[0], auto_resume=False, store=store, yield_wait_s=3, shield_wait_s=6, **kw)
    return J, jobs, clk, gate, runs


@case('K1760', 'The reading of the charts is no more the end of « Procédures · Construire »: the build ends DONE at once and the launcher itself queues the reading, which starts alone after the quiet window, as another job; nothing is queued after a stop, a failure or a build without `chartsNext`',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4, the user: « il faut que ça tourne en tâche de fond, et on revient quand c\'est fini »; the ergonomist: the build is finished and said finished, the buttons light up, the reading starts alone in the background): red before: proc/build ended with the whole reading (an hour and more) and held the slot')
def k1760(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            r = jobs.start('proc', 'build', {}, author='TST')
            pj = jobs.cur
            pj.thread.join(5)
            c.eq((pj.data['state'], pj.data['result'].get('ok')), ('done', True), 'the build ends done', what='proc done')
            v = jobs.view(pj.id)
            c.eq((v.get('queued'), v.get('resumedAs'), v.get('gaveUp')), (None, None, None), 'the page that follows the build sees it FINISHED: neither ceded, nor queued, nor resumed as another job', what='build finished')
            c.eq([(e['key'], e['args'], e['author']) for e in jobs.queue], [(('base', 'charts-build'), {}, 'TST')], 'the launcher queued the reading, with no argument, for the author of the build', what='queued')
            clk[0] = 2.0
            c.eq(jobs.resume_tick(), None, 'two seconds after the end: nothing starts (the quiet window of five seconds)', what='quiet')
            clk[0] = 6.0
            new = jobs.resume_tick()
            c.ok(bool(new), '', 'after the quiet window the reading starts alone')
            cj = jobs.cur
            _until(c, lambda: cj.data['total'] == 654, 'the reading says its count')
            c.eq((cj.id == new, cj.data['verb'], cj.data['state'], 'resumedFrom' in cj.data, cj.data['done'], cj.data['total'], cj.data['unit']), (True, 'charts-build', 'running', False, 0, 654, 'charts'),
                 'it is a job of its own (no origin to follow), its count is in done / total / unit', what='charts job')
        finally:
            gate.set()
    for what, kw, build in (('a build without `chartsNext`', {'chartsnext': False}, 'build'), ('a stop of the pilot', {}, 'stop')):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            J, jobs, clk, gate, runs = _charts_world(td, **kw)
            try:
                if build == 'stop':
                    spin = {('proc', 'build'): (lambda job, a, ctx: _spin(job) or {'ok': False, 'reason': 'cancelled', 'chartsNext': True}, lambda a: a if isinstance(a, dict) else None)}
                    jobs.registry.update(spin)
                jobs.start('proc', 'build', {}, author='TST')
                pj = jobs.cur
                if build == 'stop':
                    jobs.cancel(pj.id)
                pj.thread.join(5)
                c.eq(jobs.queue, [], f'{what}: nothing is queued', what=what)
            finally:
                gate.set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # closed list: another verb that says `chartsNext` queues nothing
        J, jobs, clk, gate, runs = _charts_world(td)
        jobs.registry[('gesture', 'run')] = (lambda job, a, ctx: {'ok': True, 'chartsNext': True}, lambda a: a if isinstance(a, dict) else None)
        jobs.start('gesture', 'run', {}, author='TST')
        jobs.cur.thread.join(5)
        c.eq(jobs.queue, [], 'a verb that is not in the closed list (FOLLOW_UP) queues nothing, whatever its result says', what='closed list')


@case('K1761', 'The reading of the charts cedes to every gesture of the pilot and is started again alone (a route computation runs beside it, without making it cede); its limits are its own: sixty cessions and twelve hours, not five and fifteen minutes',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4; the ergonomist: it cedes to every gesture — compute a route, build a country, publish — and resumes alone; a route computation goes beside, as beside ground/fetch; the mechanism of SOG-0841, no second one): red before: the reading held the slot and the gesture got 409 « busy » for an hour')
def k1761(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            jobs.start('proc', 'build', {}, author='TST')
            jobs.cur.thread.join(5)
            clk[0] = 6.0
            jobs.resume_tick()
            cj = jobs.cur
            r = jobs.start('route', 'compute', {}, author='TST')
            c.eq((r.get('ok'), cj.data['state'], cj.yielded), (True, 'running', False), 'a route computation runs BESIDE the reading: accepted, and the reading is not asked to cede', what='route beside')
            side = jobs.side
            side.thread.join(5)
            g = jobs.start('gesture', 'run', {}, author='TST')
            c.eq(g.get('ok'), True, f'a gesture (build a country, publish…) is accepted, not refused 409 ({g})', what='gesture accepted')
            cj.thread.join(5)
            c.eq((cj.data['state'], cj.data.get('yielded'), cj.data['result']), ('cancelled', True, {'ok': False, 'reason': 'yielded'}), 'the reading ends « cancelled » + yielded, its result says yielded: never a failure', what='yielded')
            c.eq([(e['key'], e['tries']) for e in jobs.queue], [(('base', 'charts-build'), 1)], 'it is back in the queue, one cession counted', what='requeued')
            jobs.cur.thread.join(5)
            # ten more cessions (the limit of ground/fetch is five): each time the gesture comes, the reading goes back to the queue
            for i in range(10):
                clk[0] += 6.0
                again = jobs.resume_tick()
                c.ok(bool(again), '', f'cession {i + 2}: the reading is started again alone')
                jobs.start('gesture', 'run', {}, author='TST')
                jobs.cur.thread.join(5)
            c.eq([(e['key'], e['tries']) for e in jobs.queue], [(('base', 'charts-build'), 11)], 'eleven cessions later it is still queued (not given up after the sixth, as ground/fetch)', what='eleven')
            clk[0] += 11 * 3600
            c.ok(bool(jobs.resume_tick()), '', 'after eleven hours it is still resumed')
            jobs.start('gesture', 'run', {}, author='TST')
            jobs.cur.thread.join(5)
            clk[0] += 2 * 3600
            c.eq((jobs.resume_tick(), jobs.queue), (None, []), 'after twelve hours since the first start it is given up, said, never started again', what='ttl')
        finally:
            gate.set()


@case('K1762', 'A launcher closed during the reading of the charts starts it again at its next start: the file of the last job keeps what is pending (the queue and the running reading), only for the closed list, no argument or path read from it; a reading that ends, fails or is stopped by the pilot leaves nothing pending',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4; the ergonomist: if the launcher is closed during the reading, it resumes at the next start where it was, nothing is read again — the chart reading itself keeps what it read): red before: the queue was lost at the stop of the launcher')
def k1762(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        store = str(Path(td) / '.regen_last.json')
        J, jobs, clk, gate, runs = _charts_world(td, store=store)
        pending = lambda: json.loads(Path(store).read_text(encoding='utf-8')).get('pending')
        try:
            jobs.start('proc', 'build', {}, author='TST')
            jobs.cur.thread.join(5)
            c.eq(pending(), [{'key': ['base', 'charts-build'], 'author': 'TST', 'tries': 0}], 'the reading is queued: the file says it is pending', what='pending queued')
            clk[0] = 6.0
            jobs.resume_tick()
            c.eq(pending(), [{'key': ['base', 'charts-build'], 'author': 'TST', 'tries': 0}], 'the reading runs: still pending', what='pending running')
            # the launcher closes here: a new one reads the same file
            J2, jobs2, clk2, gate2, runs2 = _charts_world(td, store=store)
            c.eq([(e['key'], e['args'], e['author'], e['tries']) for e in jobs2.queue], [(('base', 'charts-build'), {}, 'TST', 1)], 'the next launcher queues it again (one cession counted for the stop), with no argument', what='restored')
            clk2[0] = 6.0
            c.ok(bool(jobs2.resume_tick()), '', 'and starts it alone after its quiet window')
            gate2.set()
            jobs2.cur.thread.join(5)
            c.eq(json.loads(Path(store).read_text(encoding='utf-8')).get('pending'), None, 'the reading ends done: nothing is pending any more', what='done')
            gate2.clear()
            # a stop of the pilot is not a cession: nothing pending
            jobs2.start('base', 'charts-build', {}, author='TST')
            jobs2.cancel(jobs2.cur.id)
            jobs2.cur.thread.join(5)
            c.eq((json.loads(Path(store).read_text(encoding='utf-8')).get('pending'), jobs2.queue), (None, []), 'stopped by the pilot: nothing pending, nothing queued', what='stopped')
        finally:
            gate.set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # the file is read as a hostile one
        store = Path(td) / '.regen_last.json'
        store.write_text(json.dumps({'pending': [{'key': ['gesture', 'run'], 'author': 'TST', 'tries': 0}, {'key': ['base', 'charts-build'], 'author': '../x', 'tries': 'many', 'args': {'path': 'C:/x'}}, 'text', 7,
                                                 {'key': ['base', 'charts-build'], 'author': 'ABC', 'tries': 2}]}), encoding='utf-8')
        J, jobs, clk, gate, runs = _charts_world(td, store=str(store))
        c.eq([(e['key'], e['args'], e['author'], e['tries']) for e in jobs.queue], [(('base', 'charts-build'), {}, '', 1)], 'a key outside the closed list, a bad author, a bad count, an argument, a text: ignored or neutralised; one entry only, never twice', what='hostile')
    # a trapped file must never stop the launcher from starting (Sécurisation, 15 Dec 2026: a key holding a list or a dict made `k in PERSIST_QUEUE` raise TypeError out of Jobs.__init__): the queue stays empty
    traps = [{'pending': [{'key': [['x'], 'y']}]}, {'pending': [{'key': [{'a': 1}, 'y']}]}, {'pending': [{'key': [1, 2]}]}, {'pending': [{'key': ['base', 'charts-build', 'x']}]}, {'pending': [{'key': ['base']}]},
             {'pending': [{'key': 'base/charts-build'}]}, {'pending': [{'key': {'a': 1}}]}, {'pending': [{}]}, {'pending': 'base/charts-build'}, {'pending': {'key': ['base', 'charts-build']}}, {'pending': None},
             {'pending': ['text', 7, None, [], [['base', 'charts-build']]]}, {'pending': [{'key': ['base', 'charts-build'], 'tries': True, 'author': ['A']}]}, ['not an object'], 'text', 7, None]
    for i, trap in enumerate(traps):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            store = Path(td) / '.regen_last.json'
            store.write_text(json.dumps(trap), encoding='utf-8')
            try:
                J, jobs, clk, gate, runs = _charts_world(td, store=str(store))
                got = [(e['key'], e['tries'], e['author']) for e in jobs.queue]
            except Exception as e:
                got = f'the launcher does not start: {e.__class__.__name__}: {e}'
            # the last trap holds a valid key with a boolean count and a list as author: neutralised (count 0 + the one of the stop, no author)
            want = [(('base', 'charts-build'), 1, '')] if i == 12 else []
            c.eq(got, want, f'trapped file {i} ({json.dumps(trap)[:60]}): the launcher starts, {"one neutral entry" if want else "the queue stays empty"}', what=f'trap {i}')
    # the same file, the other keys (Sécurisation, 15 Dec 2026): `last` that is not a dictionary, a value that is huge, a boolean, NaN, infinite, negative, in the far future; 100 000 nested brackets (RecursionError)
    now = time.time()
    raws = [('last as a list', json.dumps({'last': ['base/update', 1.0]}), {}), ('last as a text', json.dumps({'last': 'base/update'}), {}), ('last as null', json.dumps({'last': None}), {}),
            ('a value of 400 digits', '{"last": {"base/update": 1' + '0' * 399 + '}}', {}), ('a boolean', json.dumps({'last': {'base/update': True}}), {}),
            ('NaN and infinities', '{"last": {"a/b": NaN, "c/d": Infinity, "e/f": -Infinity}}', {}), ('negative and far future', json.dumps({'last': {'a/b': -5, 'c/d': now + 10 ** 7}}), {}),
            ('a text value', json.dumps({'last': {'a/b': '12'}}), {}), ('a key without a slash', json.dumps({'last': {'ab': 1.0}}), {}),
            ('100 000 nested brackets', '[' * 100000 + ']' * 100000, {}), ('a file above the bound (4 MiB)', '{"last": {"a/b": 1.0}}' + ' ' * (4 * 1024 * 1024), {}), ('a repeated key (the reader keeps the last, as json does; every value is validated after)', '{"last": {"a/b": 1.0}, "last": {"c/d": 2.0}}', {('c', 'd'): 2.0}),
            ('a good value', json.dumps({'last': {'base/update': now - 100, 'x/y': 5}}), {('base', 'update'): now - 100, ('x', 'y'): 5.0})]
    for what, raw, want in raws:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            store = Path(td) / '.regen_last.json'
            store.write_text(raw, encoding='utf-8')
            try:
                J, jobs, clk, gate, runs = _charts_world(td, store=str(store))
                got = dict(jobs.last)
            except Exception as e:
                got = f'the launcher does not start: {e.__class__.__name__}: {str(e)[:60]}'
            c.eq(got, want, f'{what}: the launcher starts and keeps {"only the good values" if want else "nothing"}', what=what)


@case('K1763', 'The reading of the charts is judged on its NORMALISED arguments: the page may mark it `auto` only with no argument (the form { kept: true } is the read of one chart: the fast channel, never the place)',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4; the closed list of SOG-0841): AUTO_OK holds base/charts-build, auto_allowed is true for {} only')
def k1763(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            c.eq((J.auto_allowed(('base', 'charts-build'), {}), J.auto_allowed(('base', 'charts-build'), {'kept': True}), J.auto_allowed(('base', 'charts-build'), {'x': 1})), (True, False, False),
                 'auto_allowed: only with no argument', what='auto_allowed')
            c.eq(('base', 'charts-build') in J.AUTO_OK and ('base', 'charts-build') in J.BACKGROUND, True, 'in AUTO_OK and in BACKGROUND', what='lists')
            jobs.start('base', 'charts-build', {'kept': True}, author='TST', page_auto=True)
            c.eq(jobs.cur, None, 'the { kept: true } form, even marked auto by the page, is the read of ONE chart: it runs in the fast channel (tools/regen_fast.py) and does not hold the place', what='kept form place')
            g = jobs.start('gesture', 'run', {}, author='TST')
            c.eq((g.get('ok'), g.get('status'), g.get('reason')), (True, None, None), 'so a gesture is neither refused nor does it make it cede (it is no job of the place)', what='kept form')
        finally:
            gate.set()


@case('K1764', 'Job.step keeps the rank of the kind of work and the number of kinds (« 2 sur 3 ») when they are two integers with 1 <= rank <= ranks <= 20, in the view of the job and in the « busy » summary; anything else is ignored',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4; the ergonomist via AeroDB: the progress of base/charts-build says the rank of the kind and the number of kinds, read from a closed ordered list of the code)')
def k1764(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        job = J.Job('base', 'charts-build', {})
        c.eq(('rank' in job.view(), 'ranks' in job.view()), (False, False), 'a job that says nothing has neither', what='none')
        job.step('lecture des cartes', 3, 654, 'charts', rank=2, ranks=3)
        c.eq((job.view()['rank'], job.view()['ranks'], job.view()['done'], job.view()['total'], job.view()['unit']), (2, 3, 3, 654, 'charts'), 'valid: kept beside done / total / unit', what='valid')
        for bad in ((0, 3), (4, 3), (1, 21), (True, 3), (2, True), (1.0, 3), ('2', '3'), (2, None), (None, 3), (-1, 3)):
            job.step('lecture des cartes', 4, 654, 'charts', rank=bad[0], ranks=bad[1])
            c.eq((job.view()['rank'], job.view()['ranks']), (2, 3), f'{bad}: ignored, the last valid pair stays', what=str(bad))
        job.step('lecture des cartes VAC', 1, 40, 'charts')
        c.eq((job.view()['rank'], job.view()['ranks']), (2, 3), 'a step without them keeps them', what='kept')
        job.step('x', 1, 2, 'charts', rank=20, ranks=20)
        c.eq((job.view()['rank'], job.view()['ranks']), (20, 20), 'twenty of twenty is valid', what='twenty')
        jobs.cur = J.Job('base', 'charts-build', {})
        jobs.cur.step('lecture des cartes', 5, 654, 'charts', rank=1, ranks=3)
        s = jobs._summary(jobs.cur)
        c.eq((s.get('rank'), s.get('ranks')), (1, 3), 'the summary of a refused « busy » carries them', what='summary')


@case('K1765', 'A background job says so in its view and in the « busy » summary (`background: true`: the reading of the charts, ground/fetch), an ordinary job does not; the verbs read the running job through ctx[\'running\']',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4; AeroDB: the screen Données must not count the reading of the charts as « the operation in progress » once the procedures are built; base/charts { action: local } says « reading » for the Map): a flag set by the launcher alone, never by the page')
def k1765(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            c.ok(callable(jobs.ctx.get('running')), '', 'ctx[\'running\'] is the running() of the jobs')
            c.eq(jobs.ctx['running'](), None, 'nothing runs: None', what='none')
            jobs.start('proc', 'build', {}, author='TST')
            jobs.cur.thread.join(5)
            clk[0] = 6.0
            jobs.resume_tick()
            cj = jobs.cur
            c.eq((cj.view().get('background'), jobs._summary(cj).get('background'), jobs.ctx['running']().get('verb')), (True, True, 'charts-build'), 'the reading: in the view, in the summary, and ctx[\'running\']() names it', what='charts')
            c.eq(jobs.view(jobs.cur.id).get('background'), True, 'Jobs.view too', what='Jobs.view')
            jobs.cancel(cj.id)
            cj.thread.join(5)
            jobs.start('gesture', 'run', {}, author='TST')
            gj = jobs.cur
            c.eq(('background' in gj.view(), 'background' in jobs._summary(gj)), (False, False), 'an ordinary job carries nothing', what='ordinary')
            gj.thread.join(10)
            # the page cannot set it: a POST body field is not read
            r = jobs.start('gesture', 'run', {'background': True}, author='TST')
            c.eq('background' in jobs.cur.view(), False, 'a `background` in the arguments is not copied to the view', what='forged')
        finally:
            gate.set()


@case('K1766', 'Every entry of regen/list carries the same progress fields — done, total, step, unit and, when the job says them, rank and ranks — the running ones and the queued ones (where the ceded reading was), bounded, so that the badge of the jobs reads ONE list',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4, the ergonomist for the badge of the jobs, Frame lot 1: « ajoute à CHAQUE entrée de regen/list les champs done, total, step, unit et le rang d\'étape » — one read, the frame does not read the followed job in addition)')
def k1766(c):
    import jobs_view
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            jobs.start('proc', 'build', {}, author='TST')
            jobs.cur.thread.join(5)
            clk[0] = 6.0
            jobs.resume_tick()
            cj = jobs.cur
            _until(c, lambda: cj.data['total'] == 654, 'the reading says its count')
            cj.step('lecture des cartes', 149, 654, 'charts', rank=2, ranks=3, code='eaip')
            want = ('done', 'total', 'step', 'unit')
            place = jobs_view.listing(jobs)['place']
            c.eq([place[k] for k in want] + [place.get('rank'), place.get('ranks'), place.get('background')], [149, 654, 'lecture des cartes', 'charts', 2, 3, True], 'the running entry: the count, the step, the unit, the rank, background', what='running')
            c.eq(place.get('step_code'), 'eaip', 'the running entry says the code of its step beside the text (ALPHA 7, K2900)', what='running code')
            g = jobs.start('gesture', 'run', {}, author='TST')
            jobs.cur.thread.join(5)
            cj.thread.join(5)
            q = jobs_view.listing(jobs)['queue']
            c.eq(len(q), 1, 'the ceded reading is queued', what='queued')
            e = q[0]
            c.eq([e[k] for k in want] + [e.get('rank'), e.get('ranks'), e.get('background')], [149, 654, 'lecture des cartes', 'charts', 2, 3, True], 'the queued entry says where the reading was (it is paused at 149 of 654, rank 2 of 3)', what='queued fields')
            c.eq(e.get('step_code'), 'eaip', 'and the code of the step it was at (kept with `last`, read again from the closed list)', what='queued code')
            # a request that never ran, and a forged entry: neutral fields, bounded
            jobs.queue.append({'key': ('base', 'update'), 'args': {}, 'author': 'TST', 'tries': 0, 'born': 0.0, 'origin': 'x1', 'why': '', 'screen': ''})
            jobs.queue.append({'key': ('base', 'update'), 'args': {}, 'author': 'TST', 'tries': 0, 'born': 0.0, 'origin': 'x2', 'why': '', 'screen': '',
                               'last': {'done': -5, 'total': 'many', 'step': 's' * 900, 'unit': 'u' * 90, 'rank': 9, 'ranks': 3}})
            q = jobs_view.listing(jobs)['queue']
            never, forged = q[1], q[2]
            c.eq([never[k] for k in want] + ['rank' in never], [0, 0, '', '', False], 'a request that never ran: zero, empty, no rank', what='never ran')
            c.eq([forged['done'], forged['total'], len(forged['step']), len(forged['unit']), 'rank' in forged], [0, 0, 200, 20, False], 'a forged `last`: counts neutral, texts cut, a rank above its number ignored', what='forged')
        finally:
            gate.set()


@case('K1767', 'A note of the pilot (base/charts-verdict, NOTES) takes the place like an ordinary job and is refused 409 during a construction, but never replaces « the last job that wrote » (Jobs.work, the file of the last job) nor the journal of the last results',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (AeroDB, B1: base/charts-verdict, a brief gesture that writes only its own file; Sécurisation: a write is refused during a regeneration): the screen Données would otherwise say that the last operation is a verdict')
def k1767(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        store = str(Path(td) / '.regen_last.json')
        hold = threading.Event()
        J, jobs, clk, gate, runs = _charts_world(td, store=store)
        jobs.registry[('base', 'charts-verdict')] = (lambda job, a, ctx: {'ok': True}, lambda a: a if isinstance(a, dict) else None)
        slow = threading.Event()
        jobs.registry[('base', 'build')] = (lambda job, a, ctx: slow.wait(10) and {'ok': True}, lambda a: a if isinstance(a, dict) else None)
        try:
            jobs.start('base', 'build', {}, author='TST')
            b = jobs.cur
            r = jobs.start('base', 'charts-verdict', {}, author='TST')
            c.eq((r.get('ok'), r.get('status'), r.get('reason')), (False, 409, 'busy'), 'during a construction the note is refused 409 « busy »', what='refused')
            slow.set()
            b.thread.join(5)
            work = jobs.work
            r = jobs.start('base', 'charts-verdict', {}, author='TST')
            c.ok(r.get('ok') is True, str(r), 'with the place free the note starts like an ordinary job')
            jobs.cur.thread.join(5)
            c.eq((jobs.work or {}).get('verb'), 'build', 'the last job that wrote is still the construction, not the note', what='work')
            saved = json.loads(Path(store).read_text(encoding='utf-8'))
            c.eq((saved.get('work') or {}).get('verb'), 'build', 'the file of the last job says the same', what='saved work')
            journal = Path(td) / 'data' / 'local' / 'last_results.json'
            jr = json.loads(journal.read_text(encoding='utf-8')) if journal.exists() else {}
            c.eq(('base/build' in jr, 'base/charts-verdict' in jr), (True, False), 'the journal of the last results has the construction and not the note', what='journal')
        finally:
            slow.set()
            gate.set()


@case('K1768', 'The reading of the charts is listed for what it is: stopped from the screen as « what is already done stays » (not « nothing is undone », not forbidden), asked by the launcher itself for « keep fresh », in the running entry and in the queue',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4; the ergonomist reading the badge: the sentence of the stop and the motive of a job the launcher starts alone)')
def k1768(c):
    import jobs_view
    c.eq(jobs_view.stop_of(('base', 'charts-build')), {'stop': 'clean', 'effect': 'done-stays', 'also': '', 'cause': ''}, 'the class and the consequence of the verb', what='stop_of')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            jobs.start('proc', 'build', {}, author='TST')
            jobs.cur.thread.join(5)
            q = jobs_view.listing(jobs)['queue']
            c.eq([(e['set'], e['verb'], e['why'], e['stop'], e['effect']) for e in q], [('base', 'charts-build', 'keep-fresh', 'clean', 'nothing-undone')], 'queued after the build: motive keep-fresh; cutting a request that has not started undoes nothing', what='queued')
            clk[0] = 6.0
            jobs.resume_tick()
            p = jobs_view.listing(jobs)['place']
            c.eq((p['verb'], p['why'], p['stop'], p['effect'], p['background']), ('charts-build', 'keep-fresh', 'clean', 'done-stays', True), 'running: the same, and background', what='running')
            # the pilot can stop it from the screen (not forbidden)
            r = jobs_view.cancel(jobs, {'id': p['id'], 'via': 'list'})
            c.eq((r.get('ok'), r.get('stop'), r.get('effect')), (True, 'clean', 'done-stays'), 'stopped from the list, with its consequence', what='cancel')
        finally:
            gate.set()


@case('K1769', 'The count of reads that failed (`failed`, an integer 0..100 000, said by the verb itself) passes: in the result of the job as the verb returns it (finished and stopped), through Job.step into the running entry and the « busy » summary, and into the queued entry of a ceded reading; every entry says it (0 when the verb does not)',
      'K', static=True, tags=('launcher',),
      rule='SOG-0929 (lot 4; AeroDB c56a177811 `failed`; Frame: « m non lues » is said by the job, never total − done)')
def k1769(c):
    import jobs_view
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            jobs.start('proc', 'build', {}, author='TST')
            jobs.cur.thread.join(5)
            clk[0] = 6.0
            jobs.resume_tick()
            cj = jobs.cur
            _until(c, lambda: cj.data['total'] == 654, 'the reading says its count')
            c.eq(jobs_view.listing(jobs)['place']['failed'], 0, 'a verb that does not say it: 0', what='default')
            cj.step('lecture des cartes', 149, 654, 'charts', failed=12)
            c.eq((jobs_view.listing(jobs)['place']['failed'], jobs._summary(cj)['failed']), (12, 12), 'running: in the list and in the « busy » summary', what='running')
            for bad in (True, -1, 100001, 3.0, '4', None):
                cj.step('lecture des cartes', 150, 654, 'charts', failed=bad)
            c.eq(cj.data['failed'], 12, 'a boolean, a negative, above the bound, a float, a text, nothing: the last good count stays', what='bad')
            cj.step('lecture des cartes', 151, 654, 'charts', failed=100000)
            c.eq(cj.data['failed'], 100000, 'the bound itself is kept', what='bound')
            cj.step('lecture des cartes', 152, 654, 'charts', failed=12)
            jobs.start('gesture', 'run', {}, author='TST')
            jobs.cur.thread.join(5)
            cj.thread.join(5)
            q = jobs_view.listing(jobs)['queue']
            c.eq([e['failed'] for e in q], [12], 'ceded: the queued entry says where the reading was, with its count', what='queued')
        finally:
            gate.set()
    # the result of a verb reaches the page as the verb returns it, finished and stopped
    for res in ({'ok': True, 'failed': 7, 'entries': 3}, {'ok': False, 'cancelled': True, 'kept': 2, 'failed': 5}):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            J, jobs, clk, gate, runs = _charts_world(td)
            jobs.registry[('gesture', 'run')] = (lambda job, a, ctx, r=res: r, lambda a: a if isinstance(a, dict) else None)
            jobs.start('gesture', 'run', {}, author='TST')
            jobs.cur.thread.join(5)
            v = jobs.view(jobs.cur.id)
            c.eq((v['result'].get('failed'), v['state'] in ('done', 'cancelled', 'failed')), (res['failed'], True), f'result {res}: `failed` reaches regen/job as it is', what=f'result {res["failed"]}')
            gate.set()


def _stale_world(td, pages_read, tool_current, with_files=True, merge=False, build=True):
    """A data folder of an author's workstation: a chart file that read `pages_read` pages of each PDF (a calibrated page in it), and the file of local sources read with the readers of today (`tool_current`) or of an older version."""
    _imports()
    import aero_charts as A
    import aero_chart_local as L
    data = Path(td) / 'data'
    data.mkdir(parents=True, exist_ok=True)
    if build:
        doc = {'schema': 1, 'built': '2026-12-07T09:00:00Z', 'builder': A.BUILDER, 'nativeReadPages': pages_read,
               'inputs': {'catalogue': {'present': True, 'entries': 1, 'size': 10, 'mtime': 5}, 'review': {'present': False, 'entries': 0, 'size': 0, 'mtime': 0},
                          'native': {'present': False, 'pdfs': 0, 'pages': 0}, 'previous': {'present': False, 'entries': 0, 'kept_stale': 0, 'retired': 0, 'refused': False}},
               'refused': [], 'pages': [{'sha256': 'a' * 64, 'page': 1, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC', 'titleFrom': 'page', 'genreFrom': 'review', 'state': 'current',
                                         'georef': {'origin': 'native', 'method': 'four-corner-projected-affine', 'datum': 'SWEREF99', 'residual': 0.25, 'unit': 'metre'}}]}
        folder = data.joinpath(*A.FOLDER)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / A.NAME).write_bytes(A.serialise(doc))
    L.write_manifest(str(data), {'schema': 1, 'tool': L.tool_print() if tool_current else '', 'files': {'eaip/2026-11-26/AD_2_LFXA_VAC.pdf': {'sha256': 'a' * 64, 'size': 1000, 'mtime': 1}} if with_files else {}, 'read': {}})
    if merge:
        (data / '.git').mkdir(exist_ok=True)
        (data / '.git' / 'MERGE_HEAD').write_text('0' * 40)
    return data


@case('K1817', 'After an update the launcher queues the reading of the charts ITSELF, in the background (a reading invalidated by an update is a reading to take again): at its start, with chart files read by other readers, or a chart file that read fewer pages '
      'than the code reads, `base/charts-build` is queued once, marked as the launcher\'s own, with its own motive (`readers-changed`), with no argument; and the chart file is SERVED meanwhile (present, its calibrated pages still calibrated) while the work is queued AND while it runs, '
      'the list of the jobs (the one the pill reads) carrying it; nothing is queued with the readers of today and the forty pages, with no chart read yet, with a merge waiting, or with no data folder; never twice',
      'K', static=True, tags=('launcher',),
      rule='the relay and the ergonomist, 16 Dec 2026 (batch 4: « une lecture invalidée par une mise à jour est une lecture à reprendre »; the old chart file is kept and served, no gesture of the pilot); Sécurisation reads tools/regen_jobs.py (`stale_charts`, `_queue_stale_charts`)')
def k1817(c):
    _imports()      # puts tools/ on the path
    import aero_charts as A
    import jobs_view
    served = lambda d: A.pages(str(d), 'LFXA')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        _stale_world(td, 3, False)
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            c.eq([(e['key'], e['args'], e['why'], e['tries']) for e in jobs.queue], [(('base', 'charts-build'), {}, 'readers-changed', 0)], 'an update left charts read by other readers and a chart file of three pages: the reading is queued, once, with no argument, as the launcher\'s own', what='queued')
            jobs._queue_stale_charts()
            c.eq(len(jobs.queue), 1, 'asked again, it is not queued twice', what='once')
            jobs.queue[0]['why'] = 'keep-fresh'      # as restored from the file of the last job (a reading cut at the last launch)
            jobs._queue_stale_charts()
            c.eq([(e['why'], e['tries']) for e in jobs.queue], [('readers-changed', 0)], 'a reading restored from a cut launch takes the motive of the changed readers, still once', what='restored')
            r = served(Path(td) / 'data')
            c.eq((r.get('present'), [e['georef']['origin'] for e in r.get('pages', [])]), (True, ['native']), 'the old chart file is SERVED while the work waits: present, the calibrated page still calibrated', what='served queued')
            c.eq(A.status(str(Path(td) / 'data')).get('present'), True, 'and its state reads present', what='status queued')
            q = jobs_view.listing(jobs)['queue']
            c.eq([(e['set'], e['verb'], e['why'], e['background']) for e in q], [('base', 'charts-build', 'readers-changed', True)], 'the list of the jobs, the one the pill reads, carries the queued reading', what='list queued')
            clk[0] = 6.0
            new = jobs.resume_tick()
            c.ok(bool(new), '', 'after the quiet window the reading starts alone, with no gesture')
            _until(c, lambda: runs, 'the reading runs')
            r = served(Path(td) / 'data')
            c.eq((r.get('present'), [e['georef']['origin'] for e in r.get('pages', [])]), (True, ['native']), 'the chart file is served WHILE the reading runs, its calibrated page still calibrated', what='served running')
            L = jobs_view.listing(jobs)
            run = L['place'] or {}
            c.eq((run.get('verb'), run.get('auto'), run.get('background'), run.get('why'), L['queue']), ('charts-build', True, True, 'readers-changed', []), 'the list of the jobs carries it running, as the launcher\'s own, in the background', what='list running')
        finally:
            gate.set()
            _ended(jobs.cur)
    cases = (('the readers of today and a forty-page file', dict(pages_read=40, tool_current=True), []),
             ('the readers of today and a file of three pages', dict(pages_read=3, tool_current=True), [('base', 'charts-build')]),
             ('other readers and a forty-page file', dict(pages_read=40, tool_current=False), [('base', 'charts-build')]),
             ('no chart read yet (nothing on the disk)', dict(pages_read=3, tool_current=False, with_files=False), []),
             ('no chart file, charts read by other readers', dict(pages_read=3, tool_current=False, build=False), [('base', 'charts-build')]),
             ('a merge waiting in data/', dict(pages_read=3, tool_current=False, merge=True), []))
    for what, kw, want in cases:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            _stale_world(td, **kw)
            J, jobs, clk, gate, runs = _charts_world(td)
            try:
                c.eq([e['key'] for e in jobs.queue], want, what, what=what)
            finally:
                gate.set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # no data folder at all: nothing, no exception
        J, jobs, clk, gate, runs = _charts_world(td)
        gate.set()
        jobs.ctx['data'] = str(Path(td) / 'absent')
        jobs._queue_stale_charts()
        jobs.ctx['data'] = ''
        jobs._queue_stale_charts()
        c.eq(jobs.queue, [], 'no data folder: nothing is queued, nothing raises', what='no data')


@case('K1870', 'On the real trial launcher, the answer of a read stays readable after the next read is posted: POST A, A ends, POST B, GET A gives A (not « no such job »); the three reads that the '
      'page Cartes posts one after the other are all readable; the kept reads stay bounded', 'K', static=True, tags=('launcher',),
      rule='16 December 2026, the user (the page Cartes said that the launcher does not accept the operation): a PARALLEL read posted when nothing runs takes the single place of the current job; '
           'the next read replaced it once it had ended, and the GET of the first answered 410 « no such job »')
def k1870(c):
    import http.client
    import shutil
    import socket
    import subprocess
    import time
    td = tempfile.mkdtemp(prefix='k1870-')
    (Path(td) / 'data_tree.js').write_text('window.DATA_TREE = {}\n', encoding='utf-8')
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    lp = subprocess.Popen([sys.executable, str(ROOT / 'tools' / 'launch.py'), '--port', str(port), '--no-browser', '--no-sim', '--data', td], cwd=str(ROOT), stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)

    def call(method, path, body=None):
        h = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        try:
            h.request(method, path, body=None if body is None else json.dumps(body), headers={'X-SOG-Setup': '1', 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'})
            r = h.getresponse()
            raw = r.read()
            return r.status, json.loads(raw) if raw[:1] == b'{' else {}
        finally:
            h.close()

    def post(action):
        return call('POST', '/__setup/regen/job', {'set': 'base', 'verb': 'charts', 'args': {'action': action}, 'author': 'TST'})[1].get('job')

    def ended(job):
        end = time.time() + 20
        while time.time() < end:
            st, v = call('GET', f'/__setup/regen/job?id={job}')
            if st != 200 or v.get('state') != 'running':
                return st, v.get('state')
            time.sleep(0.05)
        return 0, 'still running'
    try:
        for _ in range(100):
            try:
                if call('GET', '/__setup/status')[0] == 200:
                    break
            except OSError:
                time.sleep(0.3)
        a = post('delivery')
        c.eq(ended(a), (200, 'done'), 'the first read ends and its answer is read', what='A alone')
        b = post('review')
        c.eq((ended(b), ended(a)), ((200, 'done'), (200, 'done')), 'after the second read, the first one is still answered', what='A after B')
        ids = []
        for action in ('delivery', 'review', 'queue'):
            ids.append(post(action))
            ended(ids[-1])
        c.eq([ended(i) for i in ids], [(200, 'done')] * 3, 'three reads posted one after the other: the three answers are readable', what='three reads')
        c.eq(call('GET', '/__setup/regen/job?id=nope')[0], 410, 'a job that never was: still « no such job »', what='unknown id')
    finally:
        lp.terminate()
        try:
            lp.wait(10)
        except subprocess.TimeoutExpired:
            lp.kill()
        shutil.rmtree(td, ignore_errors=True)
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    jobs = J.Jobs({('base', 'charts'): (lambda job, a, ctx: {'ok': True}, lambda a: {})}, {}, auto_resume=False)
    for _ in range(J.Jobs.READS_KEPT + 8):
        started = jobs.start('base', 'charts', {})
        jobs.reads[started['job']].thread.join(5)
    c.eq(len(jobs.reads), J.Jobs.READS_KEPT, 'the reads kept are bounded', what='bound')


@case('K1871', 'On the real trial launcher, the answer of a finished job that is not a read stays readable after the next job starts: the verdict gesture, then a read, then GET of the gesture; '
      'a replaced job of the side lane too; a ceded job whose place is taken still says where its request is; the kept jobs stay bounded', 'K', static=True, tags=('launcher',),
      rule='16 December 2026 (the relay, after K1870): the fallback of the verdict is a gesture of the pilot; if its answer is lost the page shows a refusal although the verdict may have passed')
def k1871(c):
    import http.client
    import shutil
    import socket
    import subprocess
    import time
    td = tempfile.mkdtemp(prefix='k1871-')
    (Path(td) / 'data_tree.js').write_text('window.DATA_TREE = {}\n', encoding='utf-8')
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    lp = subprocess.Popen([sys.executable, str(ROOT / 'tools' / 'launch.py'), '--port', str(port), '--no-browser', '--no-sim', '--data', td], cwd=str(ROOT), stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)

    def call(method, path, body=None):
        h = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        try:
            h.request(method, path, body=None if body is None else json.dumps(body), headers={'X-SOG-Setup': '1', 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'})
            r = h.getresponse()
            raw = r.read()
            return r.status, json.loads(raw) if raw[:1] == b'{' else {}
        finally:
            h.close()

    def post(verb, args):
        return call('POST', '/__setup/regen/job', {'set': 'base', 'verb': verb, 'args': args, 'author': 'TST'})[1].get('job')

    def ended(job):
        end = time.time() + 20
        while time.time() < end:
            st, v = call('GET', f'/__setup/regen/job?id={job}')
            if st != 200 or v.get('state') != 'running':
                return st, v.get('state'), v.get('result')
            time.sleep(0.05)
        return 0, 'still running', None
    try:
        for _ in range(100):
            try:
                if call('GET', '/__setup/status')[0] == 200:
                    break
            except OSError:
                time.sleep(0.3)
        a = post('charts-verdict', {'action': 'undo', 'token': '0' * 16})
        first = ended(a)
        c.eq(first[:2], (200, 'done'), 'the gesture ends and its answer is read', what='gesture alone')
        ended(post('charts', {'action': 'review'}))
        c.eq(ended(a), first, 'after the next job, the gesture is still answered, with the same result', what='gesture after a read')
    finally:
        lp.terminate()
        try:
            lp.wait(10)
        except subprocess.TimeoutExpired:
            lp.kill()
        shutil.rmtree(td, ignore_errors=True)
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    gate = threading.Event()

    def held(job, a, ctx):      # holds the place until the gate opens or the job is asked to stop
        while not gate.is_set() and not job.cancelled():
            time.sleep(0.01)
        return {'ok': gate.is_set()}

    quick = (lambda job, a, ctx: {'ok': True}, lambda a: {})
    jobs = J.Jobs({('ground', 'fetch'): (held, lambda a: {'dry': False}), ('route', 'compute'): quick, ('base', 'build'): quick}, {}, auto_resume=False, min_gap={})
    try:
        ground = jobs.start('ground', 'fetch', {}, page_auto=True)['job']
        one = jobs.start('route', 'compute', {})['job']
        jobs.side.thread.join(5)
        two = jobs.start('route', 'compute', {})['job']
        jobs.side.thread.join(5)
        c.eq((jobs.view(one).get('state'), jobs.view(two).get('state')), ('done', 'done'), 'the job of the side lane replaced by the next one is still answered', what='side lane')
        build = jobs.start('base', 'build', {})['job']      # the gesture: the automatic reading cedes
        jobs.cur.thread.join(5)
        jobs.start('base', 'build', {})
        jobs.cur.thread.join(5)
        v = jobs.view(ground)
        c.eq((v.get('state'), v.get('yielded'), v.get('queued')), ('cancelled', True, True), 'the ceded job, its place taken twice: its view and where its request is', what='ceded')
        c.eq(jobs.view(build).get('state'), 'done', 'the build replaced by the next one is still answered', what='build')
        for _ in range(J.Jobs.READS_KEPT + 8):
            jobs.start('base', 'build', {})
            jobs.cur.thread.join(5)
        c.eq(len(jobs.reads), J.Jobs.READS_KEPT, 'the kept jobs are bounded', what='bound')
        heavy = 'x' * (J.Jobs.READS_WEIGHT // 2 + 1)      # two of them are over the weight that is kept
        jobs.registry[('base', 'status')] = (lambda job, a, ctx: {'ok': True, '_text': heavy}, lambda a: {})
        ids = []
        for _ in range(3):
            ids.append(jobs.start('base', 'status', {})['job'])
            (jobs.reads.get(ids[-1]) or jobs.cur).thread.join(5)      # the READ's own thread (a read never is `cur`): the result of 8 Mio is cleaned at the exit, which takes a moment
        jobs.start('base', 'build', {})
        jobs.cur.thread.join(5)
        c.eq([jobs.view(i).get('state') for i in ids], [None, None, 'done'], 'the heavy results are bounded by their weight: the last one kept stays, the older ones leave', what='weight')
    finally:
        gate.set()


@case('K1880', 'A « Télécharger » that puts a new chart on the workstation queues the reading of the charts by itself (proc/fetch, proc/eaip-fetch, vfr/fetch), saying why (`downloaded`) and how many charts it will read (every '
      'chart of the workstation not yet read, not only the new ones); a download that brings no chart queues nothing, even with older charts left to read; a reading that had ceded to the download says the new cause, never two entries',
      'K', static=True, tags=('launcher',),
      rule="SOG-0941 point 2, the ergonomist (17 Dec 2026): « après chacun des deux « Télécharger », la lecture se met en file seule »; {n} = what the job will read; « Zéro carte nouvelle : rien en file, rien de dit »")
def k1880(c):
    J, _ = _imports()
    import importlib
    A, L = importlib.import_module('aero_charts'), importlib.import_module('aero_chart_local')
    cycle = '2026-11-26'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        vac = data / 'local' / 'vac' / cycle
        vac.mkdir(parents=True)
        ctx = {'data': str(data), 'secrets': str(data), 'today': __import__('datetime').date(2026, 12, 17)}
        (vac / 'AD-2.LFAA.pdf').write_bytes(b'%PDF-1.4 old')      # an older chart, never read
        before = J.chart_names(ctx)
        c.eq((len(before), J.new_charts(ctx, before), J.charts_left(ctx)), (1, False, 1), 'the names of the charts, nothing new, one left to read', what='start')
        (data / 'local' / 'eaip' / cycle).mkdir(parents=True)
        (data / 'local' / 'eaip' / cycle / 'menu.html').write_bytes(b'<html>')
        c.eq(J.new_charts(ctx, before), False, 'a menu or a page is not a chart', what='page')
        (vac / 'AD-2.LFBB.pdf').write_bytes(b'%PDF-1.4 new')
        c.eq((J.new_charts(ctx, before), J.charts_left(ctx)), (True, 2), 'one new chart: the reading has two to read, the old one too', what='new')
        keep = importlib.import_module('chart_keep')
        real = keep.state
        try:
            keep.state = lambda d, t: {'onDisk': 5, 'read': 2}      # the state of chart_keep: without the charts no reading took
            c.eq(J.charts_left(ctx), 3, 'the count is the one of chart_keep.state, which leaves the unreadable charts out', what='unreadable')
        finally:
            keep.state = real
        for key in (('proc', 'fetch'), ('proc', 'eaip-fetch'), ('vfr', 'fetch')):
            c.eq(J.FOLLOW_UP.get(key), ('base', 'charts-build'), f'{key[0]}/{key[1]} is followed by the reading', what=key[1])
        J._HELPERS.clear()
        ok = lambda a: a if isinstance(a, dict) else None
        said = {'chartsNext': True}
        fetch = lambda job, a, ctx_: {'ok': True, **said}
        charts = lambda job, a, ctx_: {'ok': True}
        registry = {('vfr', 'fetch'): (fetch, ok), ('base', 'charts-build'): (charts, lambda a: {} if a == {} else None)}
        clk = [0.0]
        jobs = J.Jobs(registry, ctx=ctx, min_gap={}, clock=lambda: clk[0], auto_resume=False)
        def download():
            clk[0] += 100      # vfr/fetch keeps 30 s between two starts
            jobs.start('vfr', 'fetch', {}, author='TST')
            jobs.cur.thread.join(5)
        download()
        c.eq([(e['key'], e['why'], e.get('n'), e['author']) for e in jobs.queue], [(('base', 'charts-build'), 'downloaded', 2, 'TST')], 'the reading is queued with its cause and its count', what='queued')
        V = importlib.import_module('jobs_view')
        row = V.listing(jobs)['queue'][0]
        c.eq((row['why'], row.get('n')), ('downloaded', 2), 'the list of the jobs carries the cause and the count', what='row')
        jobs.queue[0]['why'] = 'keep-fresh'
        download()
        c.eq([(e['why'], e.get('n')) for e in jobs.queue], [('downloaded', 2)], 'a reading already waiting says the new cause: never two entries', what='once')
        jobs.queue.clear()
        said.clear()
        download()
        c.eq(jobs.queue, [], 'a download that brought no new chart queues nothing', what='silent')
        # across a restart of the launcher: the cause is kept, the count is made again; a waiting entry that takes the new cause is written too
        said['chartsNext'] = True
        store = str(Path(td) / 'last.json')
        jobs = J.Jobs(registry, ctx=ctx, min_gap={}, clock=lambda: clk[0], auto_resume=False, store=store)
        jobs.queue.append({'key': ('base', 'charts-build'), 'args': {}, 'author': '', 'tries': 0, 'born': clk[0], 'origin': '', 'why': 'keep-fresh', 'screen': ''})
        download()
        (vac / 'AD-2.LFCC.pdf').write_bytes(b'%PDF-1.4 newer')      # one more chart before the restart: the count is not read from the file
        again = J.Jobs(registry, ctx=ctx, min_gap={}, clock=lambda: clk[0], auto_resume=False, store=store)
        c.eq([(e['why'], e.get('n')) for e in again.queue], [('downloaded', 3)], 'after a restart the reading still says why, with a count made again', what='restart')


@case('K1890', 'The purge of the procedures (proc/purge) and of the VFR points (vfr/purge) keeps the PDF of a chart the owner judged or calibrated by hand, dry too, and says how many (kept-judged); when the verdicts cannot be read, '
      'every PDF stays', 'K', static=True, tags=('launcher',),
      rule='SOG-0941, the ergonomist (17 Dec 2026): one answer to « is this chart protected? » for every mass gesture (chart_keep.protected), and the same line on screen')
def k1890(c):
    _imports()
    import importlib
    K = importlib.import_module('chart_keep')
    P, V = importlib.import_module('regen.proc'), importlib.import_module('regen.vfr')
    import charts_verdict
    real = charts_verdict.load

    class Job:
        data = {}

        def cancelled(self):
            return False

        def __getattr__(self, name):
            return lambda *x, **k: None

    cycle = '2026-11-26'
    try:
        for what, folder, run in (('proc/purge', 'eaip', lambda d, dry: P.states_purge(Job(), {'states': ['LF'], 'dry': dry}, {'data': d})),
                                  ('vfr/purge', 'vac', lambda d, dry: V.purge(Job(), {'cycle': cycle, 'dry': dry}, {'data': d}))):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                data = Path(td) / 'data'
                at = data / 'local' / folder / cycle
                at.mkdir(parents=True)
                (data / 'local' / 'charts').mkdir()
                seen, other = at / 'AD-2.LFAA.pdf', at / 'AD-2.LFBB.pdf'
                seen.write_bytes(b'%PDF-1.4 judged')
                other.write_bytes(b'%PDF-1.4 other')
                sha = K._sha(str(seen))
                charts_verdict.load = lambda d: {'entries': {(sha, 1): {}}, 'dropped': 0, 'refused': None}

                def purge(dry):
                    r = run(str(data), dry)
                    return r['removed']['files'], [w['count'] for w in r['warnings'] if w['code'] == 'kept-judged'], [w['count'] for w in r['warnings'] if w['code'] == 'kept-unread']
                c.eq((purge(True), seen.is_file(), other.is_file()), ((1, [1], []), True, True), f'{what}, dry: one to remove, one kept, nothing touched', what=f'{what} dry')
                c.eq((purge(False), seen.is_file(), other.is_file()), ((1, [1], []), True, False), f'{what}: the judged chart is there, the other is gone', what=what)
                charts_verdict.load = lambda d: {'entries': {}, 'dropped': 0, 'refused': 'unreadable'}
                c.eq((purge(False), seen.is_file()), ((0, [], [1]), True), f'{what}: the verdicts cannot be read: every chart stays, said as such, never « judged »', what=f'{what} fail closed')
    finally:
        charts_verdict.load = real


@case('K1898', 'SOG-0948: « Construire », « Télécharger » and the reading of one French aerodrome ask the SIA for the VAC index of the cycle ONCE (never per aerodrome, never again once it is on the disk), say it in `warnings` (`notices` for the reading) when they cannot read it, and NEVER fail because of it', 'K',
      tags=('procedure-readers',), rule='SOG-0948 (the ergonomist, 18 Dec 2026, on the user\'s words): the index is known from one GET to the AIP; a failure leaves a warning of the job, the work ends; Sécurisation: ensure(data, cycle) only (get and base are for the cases), and the call comes from the job, never from a page request')
def k1898(c):
    import importlib
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(ROOT / 'tools'))
    P, RJ, V, E, S = (importlib.import_module(n) for n in ('regen.proc', 'regen_jobs', 'vac_index', 'proc_ead', 'proc_sia'))
    cycle = '2026-11-26'
    asked, mode = [], ['down']
    kept = (V._get, P._build_eaip, P._built_current, RJ.commit_outputs, E.lib_cycle, P._cycle, S.cache_page, S.icao_list, P.time.monotonic)
    clock = [1000.0]

    def server(url):      # the invented server of the SIA: the listing of the VAC folder, or nothing
        asked.append(url)
        if mode[0] == 'down':
            raise OSError('http-503')
        return b'<a href="AD-2.LFPG.pdf">x</a> <a href="AD-2.LFZK.pdf">y</a> <a href="AD-2.LFPG.pdf">again</a>'
    V._get = server
    P._build_eaip, P._built_current, RJ.commit_outputs = (lambda *a, **k: 3), (lambda *a, **k: {}), (lambda *a, **k: {'commit': 'abc1234'})
    E.lib_cycle = P._cycle = lambda d: cycle
    S.cache_page, S.icao_list = (lambda *a, **k: (b'', True)), (lambda t: [])
    P.time.monotonic = lambda: clock[0]
    try:
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / 'data'
            data.mkdir()
            ctx = {'data': str(data), 'secrets': None, 'git_cmd': None, 'git_env': dict, 'downloads': lambda: []}
            index = data / 'local' / 'eaip' / cycle / 'vac-index.json'
            warn = [{'code': 'vac-index-unread'}]
            r = P.states_build(RJ.Job('proc', 'build', {}), {'states': ['LF']}, ctx)
            c.eq((r['ok'], r['built'], r.get('warnings'), len(asked), index.is_file()), (True, {'LF': 3}, warn, 1, False), 'build offline: it finishes, built, the warning said, one request, no file', what='build down')
            r = P.states_fetch(RJ.Job('proc', 'fetch', {}), {'states': ['LF']}, ctx)
            c.eq((r['ok'], r.get('warnings'), len(asked)), (True, warn, 2), 'download offline: it finishes, the warning said, the index asked again (a gesture of the user)', what='fetch down')
            mode[0] = 'up'
            r = P.states_build(RJ.Job('proc', 'build', {}), {'states': ['LF']}, ctx)
            doc = json.loads(index.read_text(encoding='utf-8')) if index.is_file() else None
            c.eq((r['ok'], r.get('warnings'), len(asked), doc), (True, None, 3, {'schema': 1, 'cycle': cycle, 'icaos': ['LFPG', 'LFZK']}), 'build online: the index written (the codes, once each), no warning', what='build up')
            for verb, fn, args in (('build', P.states_build, {'states': ['LF']}), ('fetch', P.states_fetch, {'states': ['LF']})):
                r = fn(RJ.Job('proc', verb, {}), args, ctx)
                c.eq((r['ok'], r.get('warnings'), len(asked)), (True, None, 3), f'{verb} again: the index is on the disk, not a request', what=f'{verb} held')
            # the reading of one aerodrome: one request for the cycle, a failure not asked again for VAC_RETRY seconds, only for France
            index.unlink()
            mode[0] = 'down'
            seen = []

            def reading(job, args, ctx):
                seen.append(args['icao'])
                return {'ok': True, 'icao': args['icao'], 'warnings': ['git: x']}
            run = P._with_vac_index(reading)
            before = len(asked)
            r1 = run(RJ.Job('proc', 'eaip-fetch', {}), {'icao': 'LFPG'}, ctx)
            r2 = run(RJ.Job('proc', 'eaip-fetch', {}), {'icao': 'LFZK'}, ctx)
            c.eq((r1.get('ok'), r1.get('notices'), r1.get('warnings'), r2.get('notices'), seen, len(asked) - before), (True, warn, ['git: x'], warn, ['LFPG', 'LFZK'], 1), 'reading offline: both read, the notice said, ONE request for the two aerodromes, `warnings` untouched', what='eaip down')
            clock[0] += P.VAC_RETRY + 1
            mode[0] = 'up'
            r3 = run(RJ.Job('proc', 'eaip-fetch', {}), {'icao': 'LFPG'}, ctx)
            c.eq((r3.get('notices'), len(asked) - before, index.is_file()), (None, 2, True), 'later, online: asked again, the index written, no notice', what='eaip up')
            index.unlink()
            r4 = run(RJ.Job('proc', 'eaip-fetch', {}), {'icao': 'FMEE'}, ctx)
            c.eq((r4.get('notices'), len(asked) - before), (None, 2), 'an aerodrome of Réunion (its own disc, not the atlas of the metropolitan one): no request', what='eaip outside')
    finally:
        V._get, P._build_eaip, P._built_current, RJ.commit_outputs, E.lib_cycle, P._cycle, S.cache_page, S.icao_list, P.time.monotonic = kept



@case('K1900', 'SOG-0951: the `_state.json` of a cache of VAC says how far a download went — `done` (the charts put in the cache: taken now or already there) and `cancelled` (the download was stopped on the way) — so that a stopped download no longer has the shape of a finished one',
      'K', tags=('procedure-readers',), rule='SOG-0951 (AeroDB, on the export of the data/local of the user\'s Mac: the download of the VAC stopped at 7 of 12, `_state.json` looked finished): write_state is written after the loop, a stop included; the state carries `done` and `cancelled`, the screen says the stop and the gesture to resume')
def k1900(c):
    import importlib
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    V, RJ = importlib.import_module('regen.vfr'), importlib.import_module('regen_jobs')
    kept = V.GET, V.PAUSE
    cycle = '2026-11-26'
    wanted = ['LFAA', 'LFAB', 'LFAC', 'LFAD', 'LFAE']      # invented aerodromes
    taken = [0]
    stop_after = [2]

    class Stopping(RJ.Job):
        def cancelled(self):
            return taken[0] >= stop_after[0]

    def get(url):
        taken[0] += 1
        return 200, b'%PDF-1.4 invented'
    try:
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / 'data'
            base = data / 'sia' / 'base' / 'fr' / cycle
            base.mkdir(parents=True)
            (base / 'aerodromes.json').write_text(json.dumps({'data': [{'icao': k} for k in wanted]}), encoding='utf-8')
            ctx = {'data': str(data), 'secrets': str(Path(td) / 's'), 'git_cmd': None, 'git_env': dict}
            V.GET, V.PAUSE = get, 0
            state = data / 'local' / 'eaip' / cycle / 'vac' / V.STATE
            state = Path(V.cache_dir(str(data), cycle)) / V.STATE

            def said():
                return {k: v for k, v in json.loads(state.read_text(encoding='utf-8')).items() if k in ('expected', 'done', 'cancelled', 'ended', 'absent')}

            def how():
                st = V.status(RJ.Job('vfr', 'status', {}), {'cycle': cycle}, ctx)
                return st.get('pass'), st['cached']['have'], st['cached']['expected']
            r = V.fetch(Stopping('vfr', 'fetch', {}), {'cycle': cycle, 'icaos': []}, ctx)
            c.eq((r['reason'], r['fetched'], said()), ('cancelled', 2, {'expected': 5, 'absent': [], 'done': 2, 'cancelled': True, 'ended': True}), 'a download stopped after two charts: the state says two of five, and the stop', what='stopped')
            c.eq(how(), ('stopped', 2, 5), 'vfr/status says the pass was stopped, with the charts in the cache and the charts expected', what='status stopped')
            cache = Path(V.cache_dir(str(data), cycle))
            for k in ('LFAC', 'LFAD', 'LFAE'):      # the three charts missing come one by one (a click on a chart each): the cache is complete, the state is no more « stopped »
                (cache / f'AD-2.{k}.pdf').write_bytes(b'%PDF-1.4 clicked')
            c.eq(how(), (None, 5, 5), 'every chart came by single clicks after the stop: 5 of 5, said nothing (not « stopped: 5 of 5 »)', what='complete by clicks')
            for k in ('LFAC', 'LFAD', 'LFAE'):
                (cache / f'AD-2.{k}.pdf').unlink()
            taken[0], stop_after[0] = 0, 99
            r = V.fetch(RJ.Job('vfr', 'fetch', {}), {'cycle': cycle, 'icaos': []}, ctx)
            c.eq((r['ok'], r['unchanged'], r['fetched'], said()), (True, 2, 3, {'expected': 5, 'absent': [], 'done': 5, 'cancelled': False, 'ended': True}), 'resumed to the end: five of five, no stop', what='finished')
            c.eq((V.read_state(str(data), cycle), how()), ([], (None, 5, 5)), 'the unpublished charts are still read the same way (none here), and a finished pass says nothing', what='read_state')
            # a launcher that dies on the way (not the gesture of the user): the state written on the way was never closed
            many = [f'LF{a}{d}' for a in 'ABC' for d in '0123456789']
            cycle2 = '2026-12-24'
            base2 = data / 'sia' / 'base' / 'fr' / cycle2
            base2.mkdir(parents=True)
            (base2 / 'aerodromes.json').write_text(json.dumps({'data': [{'icao': k} for k in many]}), encoding='utf-8')
            cycle, state = cycle2, Path(V.cache_dir(str(data), cycle2)) / V.STATE
            taken[0] = 0

            def dying(url):
                taken[0] += 1
                if taken[0] > 3:
                    raise KeyboardInterrupt('the launcher dies')
                return 200, b'%PDF-1.4 invented'
            V.GET = dying
            try:
                V.fetch(RJ.Job('vfr', 'fetch', {}), {'cycle': cycle2, 'icaos': []}, ctx)
            except KeyboardInterrupt:
                pass
            c.eq((said(), how()), ({'expected': 30, 'absent': [], 'done': 0, 'cancelled': False, 'ended': False}, ('interrupted', 3, 30)),
                 'a pass cut short with no stop: the state written at the start is never closed, vfr/status says « interrupted » with the charts in the cache', what='interrupted')
            # a state that cannot be written at the start (disk full, file locked) never stops the download: the charts are taken all the same
            cycle3 = '2027-01-21'
            base3 = data / 'sia' / 'base' / 'fr' / cycle3
            base3.mkdir(parents=True)
            (base3 / 'aerodromes.json').write_text(json.dumps({'data': [{'icao': k} for k in wanted]}), encoding='utf-8')
            real = V.write_state

            def refusing(*a, **k):
                if len(a) > 6 and a[6] is False:      # the write of the start (ended=False)
                    raise PermissionError('disk refuses the state')
                return real(*a, **k)
            V.write_state = refusing
            V.GET = get
            taken[0], stop_after[0] = 0, 99
            try:
                r = V.fetch(RJ.Job('vfr', 'fetch', {}), {'cycle': cycle3, 'icaos': []}, ctx)
            finally:
                V.write_state = real
            c.eq((r['ok'], r['fetched'], r['remaining']), (True, 5, 0), 'the state refused at the start: the five charts are taken all the same', what='state refused')
    finally:
        V.GET, V.PAUSE = kept

@case('K1980', 'Sécurisation B1: the aircraft types step reads the PDFs of ICAO / EUROCONTROL (files from the internet) only BEHIND the PDF gate: launched `-I` with the launcher\u2019s package folders told to it, check_library BEFORE the first import of pypdf / pdfplumber (a library absent, too old or too new, or the bounds file refused, opens NO PDF), no fallback on a `pdftotext` taken from the PATH, a file over the gate\u2019s size is not opened',
      'K', tags=('launcher', 'security'), static=True,
      rule='Sécurisation (19 Dec 2026, B1): tools/regen/aircraft.py launched [py, SCRIPT, …] without -I and AircraftDB/update_aircraft_db.py downloaded PDFs then read them with pypdf, pdfplumber and an unbounded pdftotext without check_library; the gate is tools/pdf_guard.py; the case runs the REAL functions with a fake pypdf and a fake pdftotext, no network')
def k1980(c):
    import importlib
    import os
    import shutil
    import subprocess
    import types
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'regen'))
    A = importlib.import_module('regen.aircraft') if False else importlib.import_module('aircraft')
    with tempfile.TemporaryDirectory() as fixture_data:          # a disposable data folder (the function only builds a path under it; the data/ of the workstation is not named)
        cmds = A._commands(['XXA'], 'db.js', 'perf.js', False, fixture_data)
    c.eq({k: v[1] for k, v in cmds.items()}, {'types': '-I', 'apd': '-I', 'simbrief': '-I'}, 'the three steps of the aircraft build are launched `-I` (neither the current folder nor PYTHON* variables)', what='dash-I')
    c.ok('--lib-dirs' in cmds['types'] and '--lib-dirs' in cmds['apd'], '', 'the package folders of the launcher are told to the script that reads PDFs (it cannot see the --user site under -I)', what='lib-dirs')
    spec = importlib.util.spec_from_file_location('update_aircraft_db_k1980', ROOT / 'AircraftDB' / 'update_aircraft_db.py')
    adb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adb)
    guard = importlib.import_module('pdf_guard')
    calls = []
    fake = types.ModuleType('pypdf')

    class Reader:
        def __init__(self, path):
            calls.append(('pypdf', path))
            self.pages = []
    fake.PdfReader = Reader
    saw = {'which': 0, 'run': 0}
    keep = (sys.modules.get('pypdf'), guard.check_library, shutil.which, subprocess.run)
    with tempfile.TemporaryDirectory() as td:
        pdf = os.path.join(td, 'doc.pdf')
        with open(pdf, 'wb') as f:
            f.write(b'%PDF-1.4\n')
        sys.modules['pypdf'] = fake
        shutil.which = lambda name, *a, **k: (saw.__setitem__('which', saw['which'] + 1) or 'C:/fake/pdftotext.exe')
        subprocess.run = lambda *a, **k: (saw.__setitem__('run', saw['run'] + 1) or None)
        try:
            for state, code in (('absent', 24), ('too old', 25), ('too new', 26)):
                calls.clear()
                saw.update(which=0, run=0)
                guard.check_library = lambda name, plain=False, _s=state: (_ for _ in ()).throw(SystemExit(f'lecture de PDF impossible : {name} {_s}. À faire.'))
                try:
                    adb.extract_pdf_text(pdf)
                    out = 'read'
                except RuntimeError as exc:
                    out = str(exc)
                c.eq((out.startswith('lecture de PDF impossible : '), calls, saw['which'], saw['run']), (True, [], 0, 0),
                     f'a library {state}: the PDF is NOT opened (no PdfReader), the sentence of the gate is said, no pdftotext is looked for or run', what=f'gate {state}')
            calls.clear()
            guard.check_library = lambda name, plain=False: None
            adb.extract_pdf_text(pdf)
            c.eq((calls, saw['run']), ([('pypdf', pdf)], 0), 'with the gate satisfied the PDF is read by pypdf, as before', what='gate ok')
            big = guard.MAX_PDF_BYTES
            guard.MAX_PDF_BYTES = 4
            try:
                calls.clear()
                try:
                    adb.extract_pdf_text(pdf)
                    out = 'read'
                except RuntimeError as exc:
                    out = str(exc)
            finally:
                guard.MAX_PDF_BYTES = big
            c.eq((out, calls), ('PDF trop gros : non lu', []), 'a file over the size of the gate is not opened', what='size')
            # an unreadable PDF: a FIXED phrase, nothing the library says (it could carry the content of a file from the internet)
            class Boom(Exception):
                pass

            def broken(path):
                raise Boom('text from the library: C:/Users/someone/secret')
            fake.PdfReader = broken
            plumber = types.ModuleType('pdfplumber')
            plumber.open = lambda path: (_ for _ in ()).throw(Boom('text from pdfplumber'))
            sys.modules['pdfplumber'] = plumber
            try:
                try:
                    adb.extract_pdf_text(pdf)
                    out = 'read'
                except RuntimeError as exc:
                    out = str(exc)
            finally:
                sys.modules.pop('pdfplumber', None)
                fake.PdfReader = Reader
            c.eq(out, 'Lecture PDF impossible : PDF illisible.', 'an unreadable PDF is said by a fixed phrase, nothing of what the library wrote', what='closed reason')
            # the download: bounded BEFORE it is kept
            class Big:
                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    return False

                def read(self, n=-1):
                    return b'%PDF' + b'x' * (n - 4 if n > 4 else 0)

            class Opener:
                def open(self, req, timeout=None):
                    return Big()
            real_net = adb._NET
            adb._NET = (adb._net()[0], Opener())
            try:
                try:
                    adb.HttpClient(cache_path=None, min_delay=0, retries=0).download_file(['https://cfapps.icao.int/a.pdf'], os.path.join(td, 'big.pdf'))
                    out = 'kept'
                except RuntimeError as exc:
                    out = 'refused' if 'trop grande' in str(exc) else str(exc)
            finally:
                adb._NET = real_net
            c.eq((out, os.path.exists(os.path.join(td, 'big.pdf'))), ('refused', False), 'a response over the bound is refused before anything is written (no host is contacted: the opener of the door is a stub)', what='download bound')
        finally:
            if keep[0] is None:
                sys.modules.pop('pypdf', None)
            else:
                sys.modules['pypdf'] = keep[0]
            guard.check_library, shutil.which, subprocess.run = keep[1], keep[2], keep[3]
    text = (ROOT / 'AircraftDB' / 'update_aircraft_db.py').read_text(encoding='utf-8')
    c.ok('pdftotext' not in text.replace('`pdftotext`', '').replace('pdftotext (', '') or 'subprocess.run(' + '[exe' not in text, '', 'the script does not run a native pdftotext any more', what='no pdftotext')


def _pkg_lock_text(date='2026-12-19', edit=None, minor=12):
    """Un verrou VALIDE aux valeurs inventées (aucun nombre du poste, aucun fichier réel), construit ligne à ligne ; `edit(lines)` le modifie avant l'assemblage."""
    import hashlib
    sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
    own = f'cp3{minor}-cp3{minor}-win_amd64'      # la roue de LA branche du verrou
    spec = {   # nom: (version, étiquette, requires, licence, embeds)
        'cffi': ('7.0.1', own, 'pycparser', 'MIT', '-'),
        'charset-normalizer': ('8.1.0', own, '-', 'MIT', '-'),
        'cryptography': ('90.2.1', 'cp311-abi3-win_amd64', 'cffi', 'Apache-2.0+BSD-3-Clause', 'Apache-2.0'),
        'pdfminer-six': ('20260107', 'py3-none-any', 'charset-normalizer,cryptography', 'MIT', '-'),
        'pdfplumber': ('0.11.10', 'py3-none-any', 'pdfminer-six,pillow,pypdfium2', 'MIT', '-'),
        'pillow': ('13.0.0', own, '-', 'HPND', 'BSD-3-Clause+FTL+IJG+MIT'),
        'pycparser': ('3.0.0', 'py3-none-any', '-', 'BSD-3-Clause', '-'),
        'pypdf': ('6.21.4', 'py3-none-any', '-', 'BSD-3-Clause', '-'),
        'pypdfium2': ('5.15.2', 'py3-none-win_amd64', '-', 'Apache-2.0+BSD-3-Clause', 'BSD-3-Clause'),
    }
    lines = [f'meta format=1 date={date} python=3.{minor}.7',
             f'python version=3.{minor}.7 url=https://www.python.org/ftp/python/3.{minor}.7/python-3.{minor}.7-embed-amd64.zip size=1000 sha256={sha("python")} licence=PSF-2.0']
    for name, (ver, tag, req, lic, emb) in spec.items():
        wheel = f'{name.replace("-", "_")}-{ver}-{tag}.whl'
        lines.append(f'pkg name={name} version={ver} url=https://files.pythonhosted.org/packages/ab/cd/{sha(name)[:60]}/{wheel} size=2000 sha256={sha(name)} licence={lic} embeds={emb} requires={req}')
    for name, (ver, *_rest) in spec.items():
        lines.append(f'floor name={name} min={ver}')
    if edit:
        edit(lines)
    return '\n'.join(lines) + '\n'


def _line_of(lines, start):
    return next(i for i, ln in enumerate(lines) if ln.startswith(start))


@case('K1981', 'data.11 lot 1, the lock of the all-in-one Windows package: ONE strict analyser (tools/pkg_lock.py) takes a text that is its own canonical form and refuses the WHOLE file at the first deviation, by a closed code and a line number, never a piece of the file: -e, an option, a note, a blank line, a host outside the two, http, a source distribution, a wrong wheel tag or name, a duplicate, an unknown name, a version that is not exact, a short or upper-case hash, a size outside the bounds, a total over the ceiling, a licence outside the closed list (GPL, AGPL), a dependency absent from the lock, a missing root, a floor missing or above the version, a bad date, non-ASCII, a bad ending',
      'K', tags=('launcher', 'delivery'), static=True,
      rule='Sécurisation conditions P1, P2, P13 (19 Dec 2026) and the ergonomist (data.11, lot 1: lock format, reader, closure, refusals; no network, no archive, nothing at start-up); every value of the fixtures is invented; the case reads TEXT only, the module has no network and no process')
def k1981(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    good = _pkg_lock_text()
    lock = PL.parse(good)
    c.eq((sorted(lock['packages']), lock['date'], lock['python']['version'], PL.canonical(lock) == good), (sorted(PL.NAMES), '2026-12-19', '3.12.7', True), 'a valid lock is read, and it is its own canonical form', what='valid')
    crlf = PL.parse(good.replace('\n', '\r\n'))
    c.eq(crlf['fingerprint'], lock['fingerprint'], 'the CRLF endings of a Windows checkout give the SAME fingerprint (the canonical form is hashed)', what='crlf')
    c.ok(len(lock['fingerprint']) == 64 and PL.folder_name(lock) == f"python-2026-12-19-{lock['fingerprint'][:8]}", '', 'the folder name is BUILT from the date and 8 digits of the fingerprint', what='folder')
    a = PL.parse(_pkg_lock_text(edit=lambda ln: ln.__setitem__(_line_of(ln, 'pkg name=pypdf '), ln[_line_of(ln, 'pkg name=pypdf ')].replace('size=2000', 'size=2001'))))['fingerprint']
    c.ok(a != lock['fingerprint'], '', 'one changed byte changes the fingerprint (the consent is asked again)', what='one byte')

    def at(start, fn):
        def edit(ln):
            i = _line_of(ln, start)
            ln[i] = fn(ln[i])
        return edit

    def drop(*starts):
        def edit(ln):
            for s in starts:
                del ln[_line_of(ln, s)]
        return edit
    hexa = 'ab' * 32
    refused = [
        ('-e line', 'kind', lambda ln: ln.insert(3, '-e git+https://example.invalid/x.git')),
        ('note line', 'kind', lambda ln: ln.insert(1, '# a note')),
        ('blank line', 'kind', lambda ln: ln.insert(2, '')),
        ('option appended', 'keys', at('pkg name=pypdf ', lambda s: s + ' --index-url=https://evil.example/simple')),
        ('extra key', 'keys', at('pkg name=pypdf ', lambda s: s + ' hash=1')),
        ('keys swapped', 'keys', at('floor name=pypdf ', lambda s: 'floor min=6.21.4 name=pypdf')),
        ('double space', 'format', at('pkg name=pypdf ', lambda s: s.replace(' size=', '  size='))),
        ('other host', 'url', at('pkg name=pypdf ', lambda s: s.replace('files.pythonhosted.org', 'evil.example'))),
        ('http', 'url', at('pkg name=pypdf ', lambda s: s.replace('https://', 'http://'))),
        ('host with a port', 'url', at('pkg name=pypdf ', lambda s: s.replace('files.pythonhosted.org', 'files.pythonhosted.org:8443'))),
        ('sdist', 'url', at('pkg name=pypdf ', lambda s: s.replace('-py3-none-any.whl', '.tar.gz'))),
        ('wheel of another version', 'url', at('pkg name=pypdf ', lambda s: s.replace('pypdf-6.21.4-', 'pypdf-6.21.3-'))),
        ('wheel of another name', 'url', at('pkg name=pypdf ', lambda s: s.replace('/pypdf-6.21.4-', '/pypdfx-6.21.4-'))),
        ('build tag', 'url', at('pkg name=pypdf ', lambda s: s.replace('pypdf-6.21.4-py3', 'pypdf-6.21.4-1-py3'))),
        ('manylinux', 'tag', at('pkg name=pillow ', lambda s: s.replace('cp312-cp312-win_amd64', 'cp312-cp312-manylinux_2_28_x86_64'))),
        ('win32', 'tag', at('pkg name=pillow ', lambda s: s.replace('cp312-cp312-win_amd64', 'cp312-cp312-win32'))),
        ('abi3 of a future python', 'tag', at('pkg name=cryptography ', lambda s: s.replace('cp311-abi3', 'cp313-abi3'))),
        ('duplicate', 'name', lambda ln: ln.insert(_line_of(ln, 'pkg name=pypdf '), ln[_line_of(ln, 'pkg name=pypdf ')])),
        ('not sorted', 'name', lambda ln: ln.insert(2, ln.pop(_line_of(ln, 'pkg name=pypdf ')))),
        ('unknown name', 'name', at('pkg name=pypdf ', lambda s: s.replace('name=pypdf ', 'name=requests '))),
        ('name not normalised', 'name', at('pkg name=pdfminer-six ', lambda s: s.replace('name=pdfminer-six', 'name=pdfminer.six'))),
        ('version not exact', 'version', at('pkg name=pypdf ', lambda s: s.replace('version=6.21.4', 'version=6.21rc1'))),
        ('version with >=', 'keys', at('pkg name=pypdf ', lambda s: s.replace('version=6.21.4', 'version=>=6.21.4'))),
        ('version with a star', 'keys', at('pkg name=pypdf ', lambda s: s.replace('version=6.21.4', 'version=6.*'))),
        ('short hash', 'sha256', at('pkg name=pypdf ', lambda s: s.replace(s.split('sha256=')[1].split(' ')[0], hexa[:60]))),
        ('upper-case hash', 'sha256', at('pkg name=pypdf ', lambda s: s.replace(s.split('sha256=')[1].split(' ')[0], hexa.upper()))),
        ('hash of the python', 'sha256', at('python ', lambda s: s.replace(s.split('sha256=')[1].split(' ')[0], 'xyz'))),
        ('size 0', 'bytes', at('pkg name=pypdf ', lambda s: s.replace('size=2000', 'size=0'))),
        ('size with a leading zero', 'bytes', at('pkg name=pypdf ', lambda s: s.replace('size=2000', 'size=02000'))),
        ('size over a wheel', 'bytes', at('pkg name=pypdf ', lambda s: s.replace('size=2000', f'size={PL.MAX_WHEEL + 1}'))),
        ('total over the ceiling', 'total', lambda ln: [ln.__setitem__(i, ln[i].replace('size=2000', f'size={PL.MAX_WHEEL}')) for i, x in enumerate(ln) if x.startswith('pkg ')]),
        ('GPL', 'licence', at('pkg name=pypdf ', lambda s: s.replace('licence=BSD-3-Clause', 'licence=GPL-3.0'))),
        ('AGPL', 'licence', at('pkg name=pypdf ', lambda s: s.replace('licence=BSD-3-Clause', 'licence=AGPL-3.0'))),
        ('non-commercial', 'licence', at('pkg name=pillow ', lambda s: s.replace('embeds=BSD-3-Clause+FTL+IJG+MIT', 'embeds=CC-BY-NC-4.0'))),
        ('licence none', 'licence', at('pkg name=pypdf ', lambda s: s.replace('licence=BSD-3-Clause', 'licence=-'))),
        ('licence tokens not sorted', 'licence', at('pkg name=cryptography ', lambda s: s.replace('licence=Apache-2.0+BSD-3-Clause', 'licence=BSD-3-Clause+Apache-2.0'))),
        ('python licence', 'licence', at('python ', lambda s: s.replace('licence=PSF-2.0', 'licence=GPL-2.0'))),
        ('dependency absent', 'closure', drop('pkg name=cffi ', 'floor name=cffi ')),
        ('dependency badly written', 'requires', at('pkg name=pdfplumber ', lambda s: s.replace('requires=pdfminer-six,pillow,pypdfium2', 'requires=pillow,pdfminer-six'))),
        ('dependency on itself', 'requires', at('pkg name=pypdf ', lambda s: s.replace('requires=-', 'requires=pypdf'))),
        ('dependency outside the list', 'requires', at('pkg name=pypdf ', lambda s: s.replace('requires=-', 'requires=numpy'))),
        ('root missing', 'roots', drop('pkg name=pypdf ', 'floor name=pypdf ')),
        ('floor missing', 'floor', drop('floor name=pypdf ')),
        ('floor of a name that is not there', 'floor', lambda ln: ln.append('floor name=zzz min=1.0')),
        ('floor above the version', 'floor', at('floor name=pypdf ', lambda s: 'floor name=pypdf min=6.21.5')),
        ('floor not exact', 'floor', at('floor name=pypdf ', lambda s: 'floor name=pypdf min=6.x')),
        ('bad month', 'meta', at('meta ', lambda s: s.replace('2026-12-19', '2026-13-19'))),
        ('date without dashes', 'meta', at('meta ', lambda s: s.replace('2026-12-19', '20261219'))),
        ('date far in the future', 'meta', at('meta ', lambda s: s.replace('2026-12-19', '2999-12-19'))),
        ('date before the suite', 'meta', at('meta ', lambda s: s.replace('2026-12-19', '2025-12-19'))),
        ('meta python differs from the python line', 'python', at('meta ', lambda s: s.replace('python=3.12.7', 'python=3.13.1'))),
        ('python line disagrees', 'python', at('python ', lambda s: s.replace('version=3.12.7', 'version=3.12.8'))),
        ('python url of another version', 'python', at('python ', lambda s: s.replace('python-3.12.7-embed', 'python-3.12.8-embed'))),
        ('python url of another host', 'python', at('python ', lambda s: s.replace('www.python.org', 'python.org'))),
        ('python not embeddable', 'python', at('python ', lambda s: s.replace('-embed-amd64.zip', '-amd64.exe'))),
        ('format 2', 'meta', at('meta ', lambda s: s.replace('format=1', 'format=2'))),
        ('two meta', 'meta', lambda ln: ln.insert(1, ln[0])),
        ('floor before pkg', 'kind', lambda ln: ln.insert(2, ln.pop())),
    ]
    bad = []
    for label, code, edit in refused:
        try:
            text = _pkg_lock_text(edit=edit)
        except Exception as exc:                 # a mistake of the case itself, said by its label
            bad.append((label, f'case error {type(exc).__name__}'))
            continue
        try:
            PL.parse(text)
            bad.append((label, 'accepted'))
        except PL.LockRefused as exc:
            leaked = any(w in str(exc) for w in ('evil', 'GPL', 'requests', 'numpy', 'git+', 'index-url'))
            if exc.code != code or leaked:
                bad.append((label, exc.code, 'leaks content' if leaked else ''))
    c.eq(bad, [], f'the {len(refused)} refusals: each gives its closed code and says nothing of the file', what='refusals')
    # the Python of the package is « 3.X.N, X at least the floor of tools/python_floor.py » (the ergonomist, 19 Dec 2026): the branch is the lock's own, the wheel tags follow it
    import python_floor as PF
    matrix = []

    def verdict(text):
        try:
            return PL.parse(text)['python_version']
        except PL.LockRefused as exc:
            return exc.code
    for minor in (11, 12, 13, 14, 15):
        matrix.append((minor, verdict(_pkg_lock_text(minor=minor))))
    matrix.append(('10 (under the floor)', verdict(_pkg_lock_text(minor=10))))
    matrix.append(('12 with a cp313 wheel', verdict(_pkg_lock_text(edit=at('pkg name=pillow ', lambda s: s.replace('cp312-cp312-win_amd64', 'cp313-cp313-win_amd64'))))))
    matrix.append(('14 with a cp312 wheel', verdict(_pkg_lock_text(minor=14, edit=at('pkg name=pillow ', lambda s: s.replace('cp314-cp314-win_amd64', 'cp312-cp312-win_amd64'))))))
    matrix.append(('12 with abi3 of 13', verdict(_pkg_lock_text(edit=at('pkg name=cryptography ', lambda s: s.replace('cp311-abi3', 'cp313-abi3'))))))
    matrix.append(('14 with abi3 of 13', verdict(_pkg_lock_text(minor=14, edit=at('pkg name=cryptography ', lambda s: s.replace('cp311-abi3', 'cp313-abi3'))))))
    matrix.append(('3.012.7 written with a zero', verdict(_pkg_lock_text(edit=lambda ln: [ln.__setitem__(i, ln[i].replace('3.12.7', '3.012.7')) for i in (0, 1)]))))
    keep_min = PF.MIN_PYTHON
    try:
        PF.MIN_PYTHON = (3, 13)      # the floor is READ at each analysis, copied nowhere
        matrix.append(('floor raised to 13: 12', verdict(_pkg_lock_text(minor=12))))
        matrix.append(('floor raised to 13: 13', verdict(_pkg_lock_text(minor=13))))
    finally:
        PF.MIN_PYTHON = keep_min
    c.eq(matrix, [(11, '3.11.7'), (12, '3.12.7'), (13, '3.13.7'), (14, '3.14.7'), (15, '3.15.7'), ('10 (under the floor)', 'meta'), ('12 with a cp313 wheel', 'tag'), ('14 with a cp312 wheel', 'tag'),
                  ('12 with abi3 of 13', 'tag'), ('14 with abi3 of 13', '3.14.7'), ('3.012.7 written with a zero', 'meta'), ('floor raised to 13: 12', 'meta'), ('floor raised to 13: 13', '3.13.7')],
         'the branch of the package is the one of the lock (3.X.N, X at least the floor of python_floor, read at each analysis); the wheel tags follow it: another branch\'s wheel is refused, abi3 only up to it', what='python branch')
    c.ok(PL.python_minor('3.14.7') == 14 and PL.python_minor('3.10.9') is None and PL.python_minor('4.0.0') is None and PL.python_minor(None) is None and PL.python_minor('3.14') is None, '', 'python_minor says the X of a 3.X.N at or above the floor, and nothing otherwise', what='python_minor')
    raw = [('non-ASCII', 'encoding', good.replace('MIT', 'MIT\u00e9', 1)), ('tab', 'encoding', good.replace(' ', '\t', 1)), ('lone CR', 'encoding', good.replace('\n', '\r', 1)),
           ('no final newline', 'format', good[:-1]), ('two final newlines', 'format', good + '\n'), ('empty', 'format', ''), ('leading blank', 'kind', '\n' + good),
           ('BOM', 'encoding', '\ufeff' + good), ('too big', 'size', good + ' ' * (PL.MAX_BYTES + 1)), ('not a text', 'encoding', None)]
    seen = {}
    for label, code, text in raw:
        try:
            PL.parse(text)
            seen[label] = 'accepted'
        except PL.LockRefused as exc:
            seen[label] = exc.code
    c.eq(seen, {label: code for label, code, _t in raw}, 'the bytes of the file: encoding, ending, size', what='bytes')
    c.eq(sorted(PL.REASONS), sorted(set(PL.REASONS)), 'the codes are a closed list', what='closed')


@case('K1982', 'data.11 lot 1: tools/pkg_lock.py reads a lock BOUNDED from a real file only (a missing file, a folder, a file over the bound are refused with the same code, nothing of the path said), tells the packages under the floor of the repository lock and whether the repository lock is NEWER than the copy of a package (strictly by date; an older, equal or unreadable lock: no), imports only the standard library with no network or process, and is in the delivery list of tools/ (publish_dist TOOLS)',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Sécurisation V2, V3, V4, V5, P14 (19 Dec 2026): the copy of the lock judged by the same analyser, a floor that refuses the reading and never the launcher, « a newer package exists » never from the repository lock alone, a new tool module in publish_dist TOOLS; no real lock and no real number in the fixtures')
def k1982(c):
    import ast
    import importlib
    import os
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    good = _pkg_lock_text()
    with tempfile.TemporaryDirectory() as td:
        ok = os.path.join(td, 'a.lock')
        with open(ok, 'wb') as f:
            f.write(good.encode('ascii'))
        big = os.path.join(td, 'big.lock')
        with open(big, 'wb') as f:
            f.write(good.encode('ascii') + b' ' * (PL.MAX_BYTES + 5))
        bad = os.path.join(td, 'bad.lock')
        with open(bad, 'wb') as f:
            f.write(good.encode('ascii').replace(b'MIT', b'MIT\xe9', 1))
        out = {}
        for label, path in (('ok', ok), ('missing', os.path.join(td, 'none.lock')), ('folder', td), ('big', big), ('bad bytes', bad)):
            try:
                out[label] = PL.read(path)['date']
            except PL.LockRefused as exc:
                out[label] = (exc.code, td in str(exc) or 'none.lock' in str(exc))
        c.eq(out, {'ok': '2026-12-19', 'missing': ('size', False), 'folder': ('size', False), 'big': ('size', False), 'bad bytes': ('encoding', False)},
             'a lock is read from a real file only, bounded, and the refusal never says the path', what='read')
    copy = PL.parse(good)
    c.eq(PL.below_floor(copy, copy), [], 'a copy at its own floor is not below it', what='floor equal')
    repo_text = _pkg_lock_text(date='2027-01-10', edit=lambda ln: [ln.__setitem__(i, ln[i].replace('version=6.21.4', 'version=6.21.5').replace('/pypdf-6.21.4-', '/pypdf-6.21.5-')) if x.startswith('pkg name=pypdf ') else
                                                                  ln.__setitem__(i, 'floor name=pypdf min=6.21.5') if x.startswith('floor name=pypdf ') else None for i, x in enumerate(ln)])
    repo = PL.parse(repo_text)
    c.eq((PL.below_floor(copy, repo), PL.below_floor(repo, copy)), (['pypdf'], []), 'the floor of the repository lock names the package of the copy that is under it (and an older repository lock names none)', what='floor')
    gone = PL.parse(_pkg_lock_text(edit=lambda ln: None))
    gone['packages'].pop('pypdf')
    c.eq(PL.below_floor(gone, copy), ['pypdf'], 'a package the floor asks for and the copy does not have is under the floor', what='floor missing')
    older = PL.parse(_pkg_lock_text(date='2026-11-01'))
    c.eq((PL.newer(copy, repo), PL.newer(copy, copy), PL.newer(copy, older), PL.newer(copy, None), PL.newer(None, repo)), (True, False, False, False, False),
         'the repository lock is newer only by a later date: equal, older or unreadable (None): nothing', what='newer')
    c.ok(PL.folder_name(copy) != PL.folder_name(repo) and PL.folder_name(copy) == PL.folder_name(PL.parse(good)), '', 'the folder name follows the fingerprint: the same lock, the same folder', what='folder name')
    tree = ast.parse((ROOT / 'tools' / 'pkg_lock.py').read_text(encoding='utf-8'))
    mods = {n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import)} | {n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    c.eq(sorted(mods), ['datetime', 'hashlib', 'os', 'python_floor', 're', 'stat', 'sys'], 'the module imports nothing else than the floor of Python (a file of the suite that imports nothing): no network, no process, no archive, none of the libraries it describes', what='imports')
    pd = (ROOT / 'tools' / 'publish_dist.py').read_text(encoding='utf-8')
    c.ok(re.search(r"\bpkg_lock\.py\b", pd.split('TOOLS = (', 1)[1].split(').split()', 1)[0]) is not None, '', 'a new tool module is in the delivery list of tools/ (TOOLS of publish_dist)', what='delivery')
    c.ok(not (ROOT / 'tools' / 'python_package.lock').exists() and 'pkg_lock' not in (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8'), '', 'lot 1 is not wired: no real lock yet (made at the release, with the yes of its maker) and nothing at start-up reads the module', what='not wired')


@case('K1983', 'data.11 lot 2, the PLAN and the CONSENT of the all-in-one package (tools/pkg_plan.py): the list is drawn from the lock (every exact address with file, size, sha256 and licences, the total, the two hosts only, the date and the freeze), said in four languages BEFORE the question; the question is o/N with NO by default (Enter, any other word, an end of input, a non-interactive input: all a refusal and nothing is written); no option and no environment variable skips it; the yes is kept as the fingerprint of the lock and nothing else, and a lock changed by one byte asks again; nothing touches the network or a process',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Sécurisation P4, P12, V1 (19 Dec 2026): the consent BEFORE any network, NO by default, a non-interactive input is a refusal, no flag skips the question (same rule as the OCR), the yes kept as the sha256 of the lock in canonical form, and nothing says « agreement » without a yes (lesson of C1 of 0c0f5c979f); the ergonomist: data.11 lot 2; every value invented')
def k1983(c):
    import ast
    import importlib
    import os
    import socket
    import subprocess
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    PP = importlib.import_module('pkg_plan')
    lock = PL.parse(_pkg_lock_text())
    plan = PP.plan(lock)
    c.eq((len(plan['items']), plan['items'][0]['kind'], plan['hosts'], plan['total'], [i['name'] for i in plan['items'][1:]] == sorted(lock['packages'])),
         (10, 'python', ['files.pythonhosted.org', 'www.python.org'], 1000 + 9 * 2000, True), 'the plan is the lock: Python first then the wheels by name, the total is the sum of the sizes of the lock, two hosts only', what='plan')
    c.eq([i['url'] for i in plan['items']], [lock['python']['url']] + [lock['packages'][n]['url'] for n in sorted(lock['packages'])], 'every address is the exact one of the lock', what='urls')
    seen = {}
    for lang in PP.LANGS:
        text = '\n'.join(PP.lines(lock, lang))
        seen[lang] = (all(i['url'] in text and i['sha256'] in text and i['file'] in text for i in plan['items']), '2026-12-19' in text, lock['fingerprint'][:12] in text, 'files.pythonhosted.org, www.python.org' in text,
                      PP.size_text(plan['total'], lang) in text, lang)
    c.eq({k: v[:5] for k, v in seen.items()}, {k: (True, True, True, True, True) for k in PP.LANGS}, 'the screen says in the four languages: every address, file and sha256, the date, the fingerprint, the two hosts, the total', what='screen')
    c.ok(len({'\n'.join(PP.lines(lock, lang)) for lang in PP.LANGS}) == 4 and PP.size_text(1572864, 'fr') == '1,5 Mo' and PP.size_text(1572864, 'en') == '1.5 MB', '', 'four distinct texts; sizes written in the language, from the sizes of the lock', what='languages')
    freeze = {lang: PP.M['intro'][i] for i, lang in enumerate(PP.LANGS)}
    c.ok(all(w in freeze[lang] for lang, w in (('fr', 'GELÉ'), ('en', 'FROZEN'), ('de', 'EINGEFROREN'), ('es', 'CONGELADO'))), '', 'the screen says the package is frozen (fixes arrive with the next version)', what='frozen')
    asked, net = [], []
    real = (socket.socket, socket.create_connection, subprocess.Popen)

    class Boom:
        def __init__(self, *a, **k):
            net.append('used')
            raise OSError('no network or process in this case')
    socket.socket, socket.create_connection, subprocess.Popen = Boom, Boom, Boom
    try:
        with tempfile.TemporaryDirectory() as td:
            def run(answer, *, interactive=True, lang='fr', lk=lock, directory=td):
                out = []

                def ask(prompt):
                    asked.append(prompt)
                    if isinstance(answer, BaseException):
                        raise answer
                    return answer
                r = PP.decide(lk, directory, ask=ask, out=out.append, interactive=interactive, lang=lang)
                return r, '\n'.join(out)
            outcomes = {}
            for label, answer in (('empty', ''), ('n', 'n'), ('N', 'N'), ('no', 'no'), ('word', 'peut-etre'), ('spaces', '   '), ('o?', 'o?'), ('EOF', EOFError()), ('Ctrl-C', KeyboardInterrupt())):
                asked.clear()
                r, text = run(answer)
                outcomes[label] = (r['yes'], r['why'], len(asked), PP.kept(td), PP.M['accepted'][0] in text or PP.M['kept'][0] in text, sorted(os.listdir(td)))
            c.eq(outcomes, {k: (False, 'declined', 1, None, False, []) for k in outcomes}, 'NO by default: Enter, no, another word, an end of input and Ctrl-C refuse; nothing is written; nothing says « agreement »', what='default no')
            asked.clear()
            r, text = run('o', interactive=False)
            c.eq((r, len(asked), PP.kept(td), sorted(os.listdir(td)), PP.M['noninteractive'][0] in text, PP.M['accepted'][0] in text), ({'yes': False, 'why': 'noninteractive', 'kept': False}, 0, None, [], True, False),
                 'a non-interactive input is a refusal: the question is not even asked, even if a « o » was waiting, and nothing is written', what='non interactive')
            for lang, yes in (('fr', 'o'), ('fr', 'OUI'), ('en', 'y'), ('en', 'Yes'), ('de', 'j'), ('de', 'Ja'), ('es', 's'), ('es', 'sí'), ('es', 'si')):
                with tempfile.TemporaryDirectory() as d2:
                    r, text = run(yes, lang=lang, directory=d2)
                    raw = open(os.path.join(d2, PP.NAME), 'rb').read() if os.path.exists(os.path.join(d2, PP.NAME)) else b''
                    outcomes[(lang, yes)] = (r['yes'], r['why'], raw == lock['fingerprint'].encode() + b'\n', os.listdir(d2), d2.encode() not in raw)
            c.eq({k: v for k, v in outcomes.items() if isinstance(k, tuple)}, {k: (True, 'asked', True, [PP.NAME], True) for k in outcomes if isinstance(k, tuple)},
                 'the answer of the language is a yes (o, oui | y, yes | j, ja | s, si, sí); what is kept is the fingerprint, one line, no name, no path', what='yes')
            asked.clear()
            r1, _ = run('o')
            r2, text2 = run('o')
            c.eq((r1['why'], r2['why'], len(asked), PP.M['kept'][0] in text2), ('asked', 'kept', 1, True), 'the same lock again: one question only, then « already agreed (same fingerprint) »', what='kept')
            one = PL.parse(_pkg_lock_text(edit=lambda ln: ln.__setitem__(2, ln[2].replace('size=2000', 'size=2001'))))
            asked.clear()
            r3, _ = run('', lk=one)
            c.eq((r3['why'], len(asked), PP.kept(td) == lock['fingerprint'], one['fingerprint'] != lock['fingerprint']), ('declined', 1, True, True), 'a lock changed by one byte asks again (the yes of another lock does not hold)', what='changed')
            path = os.path.join(td, PP.NAME)
            junk = {}
            for label, content in (('short', b'abc\n'), ('upper', lock['fingerprint'].upper().encode() + b'\n'), ('long', lock['fingerprint'].encode() * 2), ('name', b'someone ' + lock['fingerprint'].encode()), ('not hex', b'z' * 64 + b'\n'), ('empty', b'')):
                with open(path, 'wb') as f:
                    f.write(content)
                asked.clear()
                r, _ = run('')
                junk[label] = (PP.kept(td), r['why'], len(asked))
            c.eq(junk, {k: (None, 'declined', 1) for k in junk}, 'a kept file that is not exactly 64 lower-case hex digits is no yes: the question is asked again', what='junk')
            os.remove(path)
            os.mkdir(path)
            c.eq(PP.kept(td), None, 'a folder in place of the file is no yes', what='folder')
            os.rmdir(path)
            code = {}
            code['option'] = None
            for flag in ('--yes', '-y', '--force', '--assume-yes', '--no-input'):
                try:
                    PP.main([flag])
                    code[flag] = 'accepted'
                except SystemExit as stop:
                    code[flag] = stop.code
            c.eq({k: v for k, v in code.items() if k != 'option'}, {k: 2 for k in code if k != 'option'}, 'no option skips the question (the parser knows --lock and --lang only)', what='no flag')
            lf = os.path.join(td, 'x.lock')
            with open(lf, 'wb') as f:
                f.write(_pkg_lock_text().encode('ascii'))
            out = []
            rc = PP.main(['--lock', lf, '--lang', 'en'], ask=lambda p: 'y', out=out.append, interactive=False)
            c.eq((rc, PP.M['noninteractive'][1] in '\n'.join(out)), (3, True), 'main: a non-interactive input is the exit code 3, in the language asked', what='main non interactive')
            with open(lf, 'wb') as f:
                f.write(_pkg_lock_text(edit=lambda ln: ln.append('-e git+https://evil.example/x')).encode('ascii'))
            out = []
            rc = PP.main(['--lock', lf, '--lang', 'de'], out=out.append, interactive=True)
            c.eq((rc, [ln for ln in out if 'evil' in ln or 'git+' in ln], len(out)), (1, [], 1), 'main: a refused lock is the exit code 1 and one line with the code, nothing of the file, nothing downloaded', what='main refused')
            # L2-2 (Sécurisation): a console that cannot encode the screen (cp850, a redirected output) must not raise in the middle of it, BEFORE the question
            import io
            with open(lf, 'wb') as f:
                f.write(_pkg_lock_text().encode('ascii'))
            asked, keep_out = [], sys.stdout
            sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding='ascii', errors='strict')
            try:
                try:
                    rc = PP.main(['--lock', lf, '--lang', 'fr'], ask=lambda p: asked.append(p) or 'n', interactive=True)
                    err = ''
                except UnicodeEncodeError as exc:
                    rc, err = None, type(exc).__name__
            finally:
                sys.stdout = keep_out
            c.eq((rc, err, len(asked)), (3, '', 1), 'on a console that cannot encode « — ’ the screen is written with replacements and the QUESTION is still asked (never a refusal without a word)', what='console')
            # L2-1: the yes is written to a file of its own (pid in the name, created EXCLUSIVELY): a link or a file left at the old fixed name is never followed
            kd = os.path.join(td, 'kd')
            os.makedirs(kd)
            open(os.path.join(kd, 'package_consent.tmp'), 'wb').write(b'old fixed name')
            c.ok(PP.keep('a' * 64, kd), '', 'the yes is kept', what='keep')
            c.eq((sorted(os.listdir(kd)), open(os.path.join(kd, 'package_consent'), 'rb').read(), open(os.path.join(kd, 'package_consent.tmp'), 'rb').read()), (['package_consent', 'package_consent.tmp'], b'a' * 64 + b'\n', b'old fixed name'),
                 'the old fixed temporary name is neither opened nor removed, and no temporary file of the pid stays', what='tmp name')
            real_open = os.open
            flags = []
            os.open = lambda path, fl, *a, **k: (flags.append(fl), real_open(path, fl, *a, **k))[1]
            try:
                PP.keep('b' * 64, kd)
            finally:
                os.open = real_open
            c.ok(len(flags) == 1 and flags[0] & os.O_EXCL and flags[0] & os.O_CREAT, '', 'the temporary file is created with O_EXCL|O_CREAT', what='O_EXCL')
    finally:
        socket.socket, socket.create_connection, subprocess.Popen = real
    c.eq(net, [], 'no network and no process is touched, from the plan to the answer', what='no network')
    src = (ROOT / 'tools' / 'pkg_plan.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    top = {n.names[0].name.split('.')[0] for n in tree.body if isinstance(n, ast.Import)}
    inner = {n.names[0].name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f) if isinstance(n, ast.Import)}
    c.eq((sorted(top), sorted(inner)), (['argparse', 'os', 'pkg_lock', 're', 'stat', 'state_roots', 'sys'], ['install_libs']), 'the module imports no network, no process, no archive module; the language comes from install_libs, imported inside one function', what='imports')
    c.ok('os.environ' not in src and 'getenv' not in src and 'environ[' not in src, '', 'no environment variable is read: nothing can skip the question', what='no environment')
    c.ok(set(re.findall(r'install_libs\.(\w+)', src)) == {'language'}, '', 'install_libs is used for its language function only (never its pip)', what='install_libs use')
    pd = (ROOT / 'tools' / 'publish_dist.py').read_text(encoding='utf-8')
    c.ok(re.search(r'\bpkg_plan\.py\b', pd.split('TOOLS = (', 1)[1].split(').split()', 1)[0]) is not None and 'pkg_plan' not in (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8'), '',
         'in the delivery list of tools/ and not wired: nothing at start-up asks this question', what='delivery')


def _pkg_wheel(td, lock, name, *, edit=None, meta=None, wheel=None, extra=None, requires=None, expression=None, texts=None, tag_in_wheel=None, record_edit=None):
    """Une roue SYNTHÉTIQUE (aucun fichier réel) pour la ligne `name` du verrou : { path, entry } ; `edit(entries)` change la liste des (nom, octets) avant l'écriture."""
    import os
    import zipfile
    entry = dict(lock['packages'][name])
    if texts is None:
        texts = 2 if entry['embeds'] else 1      # a wheel that bundles nothing carries one text, one that bundles carries a second that says nothing
    stem = entry['url'].rsplit('/', 1)[1][:-4]
    fname, ver = stem.split('-')[0], entry['version']
    tag = '-'.join(stem.split('-')[2:])
    dist = f'{fname}-{ver}.dist-info'
    if requires is None:
        requires = [f'{r}>=0.1' for r in entry['requires']] + ['pytest; extra == "test"', 'typing-extensions>=4; python_version < "3.8"', 'colorama; sys_platform == "linux"']
    exp = expression or '+'.join(entry['licence']).replace('+', ' AND ')
    head = {'Metadata-Version': '2.4', 'Name': name, 'Version': ver, 'License-Expression': exp}
    head.update(meta or {})
    lines = [f'{k}: {v}' for k, v in head.items()] + [f'Requires-Dist: {r}' for r in requires] + ['License-File: LICENSE.txt']
    wlines = ['Wheel-Version: 1.0', 'Generator: invented', f"Root-Is-Purelib: {'true' if tag.endswith('-none-any') else 'false'}", f'Tag: {tag_in_wheel or tag}']
    for k, v in (wheel or {}).items():
        wlines = [x for x in wlines if not x.startswith(k + ':')] + ([f'{k}: {v}'] if v is not None else [])
    entries = [(f'{fname}/__init__.py', b'x = 1\n'), (f'{dist}/METADATA', ('\n'.join(lines) + '\n\nbody\n').encode()), (f'{dist}/WHEEL', ('\n'.join(wlines) + '\n').encode()),
               (f'{dist}/RECORD', b'placeholder'), (f'{dist}/licenses/LICENSE.txt', b'text of the licence\n')]
    if texts > 1:
        entries.append((f'{dist}/licenses/NOTICE.txt', b'embedded libraries\n'))
    entries += list(extra or [])
    if edit:
        edit(entries)
    import base64
    import hashlib
    rows = [f"{n},sha256={base64.urlsafe_b64encode(hashlib.sha256(d).digest()).rstrip(b'=').decode()},{len(d)}" for n, d in entries if isinstance(n, str) and not n.endswith('/RECORD') and not n.endswith('/')]
    entries = [(n, ('\n'.join(rows) + f'\n{dist}/RECORD,,\n').encode() if isinstance(n, str) and n == f'{dist}/RECORD' else d) for n, d in entries]
    if record_edit:
        record_edit(entries)
    path = os.path.join(td, stem + '.whl')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, data in entries:
            if isinstance(n, zipfile.ZipInfo):
                z.writestr(n, data)
            else:
                z.writestr(n, data)
    entry['size'] = os.path.getsize(path)
    return path, entry


@case('K1984', 'data.11 lot 3, the CONTENT of a wheel judged before any installation (tools/pkg_wheel.py, local file only, nothing extracted): METADATA and WHEEL say what the lock says, the dependencies are RECOMPUTED (markers evaluated for cp312 / win_amd64, extras left out) and equal those of the lock with their bounds satisfied, the licence the wheel declares equals the lock\u2019s and its text travels in the dist-info, and a hostile archive is refused by a closed code: absolute name, `..`, backslash, drive letter, link, duplicate, encryption, .pth, sitecustomize, *.data, too many entries, a huge entry, a bomb',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Sécurisation P7, P13, P2 and the remark 3 of lot 1 (19 Dec 2026): the licence tokens of the lock are declarations to cross-check with the dist-info, the closure recomputed from the METADATA of the wheels and never believed; every wheel here is synthetic, written by the case')
def k1984(c):
    import importlib
    import os
    import zipfile
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    PW = importlib.import_module('pkg_wheel')
    lock = PL.parse(_pkg_lock_text())
    with tempfile.TemporaryDirectory() as td:
        got = {}
        for name in sorted(lock['packages']):
            path, entry = _pkg_wheel(td, lock, name, texts=2 if lock['packages'][name]['embeds'] else 1)
            got[name] = PW.inspect(path, name, entry)
        c.eq({n: (r['requires'], r['licence']) for n, r in got.items()}, {n: (sorted(p['requires']), sorted(p['licence'])) for n, p in lock['packages'].items()},
             'a valid wheel is judged: its dependencies (recomputed: the marker of typing-extensions is false, the extra and the linux one are left out) and its licence are those of the lock', what='valid')
        c.ok(PW.check_closure(lock, got) is True, '', 'the lock is closed for real: every evaluated dependency is a line of the lock and its version satisfies the bound', what='closure ok')
        bad = {}

        def hostile(label, code, **kw):
            name = kw.pop('name', 'pdfplumber')
            try:
                path, entry = _pkg_wheel(td, lock, name, **kw)
            except Exception as exc:
                bad[label] = f'case error {type(exc).__name__}: {exc}'
                return
            try:
                PW.inspect(path, name, entry)
                bad[label] = 'accepted'
            except PW.WheelRefused as exc:
                if exc.code != code or any(w in str(exc) for w in ('evil', 'etc', 'passwd', 'sitecustomize')):
                    bad[label] = (exc.code, str(exc))
        def info(n, mode=0o100644):
            zi = zipfile.ZipInfo('placeholder')
            zi.filename = n      # après le constructeur : il remplace l'antislash par « / » sous Windows, une archive faite ailleurs le garde
            zi.external_attr = mode << 16
            return zi
        hostile('absolute', 'entry', extra=[('/etc/passwd', b'x')])
        hostile('dotdot', 'entry', extra=[('pdfplumber/../../evil.py', b'x')])
        hostile('backslash', 'entry', extra=[(info('pdfplumber\\evil.py'), b'x')])
        hostile('drive', 'entry', extra=[('C:/evil.py', b'x')])
        hostile('empty segment', 'entry', extra=[('pdfplumber//evil.py', b'x')])
        hostile('control char', 'entry', extra=[('pdfplumber/ev\x01il.py', b'x')])
        hostile('duplicate', 'entry', edit=lambda e: e.append(e[0]))
        hostile('symlink', 'entry', extra=[(info('pdfplumber/link', 0o120777), b'/etc/passwd')])
        hostile('.pth', 'forbidden', extra=[('pdfplumber/evil.pth', b'import os')])
        hostile('sitecustomize', 'forbidden', extra=[('sitecustomize.py', b'x')])
        hostile('usercustomize', 'forbidden', extra=[('pdfplumber/usercustomize.py', b'x')])
        hostile('data scripts', 'forbidden', extra=[('pdfplumber-0.11.10.data/scripts/evil', b'x')])
        hostile('name too long', 'entry', extra=[('pdfplumber/' + 'a' * 300, b'x')])
        # N1 (Sécurisation): what Windows brings back to another name is refused by the check ITSELF
        hostile('trailing dot', 'entry', extra=[('pdfplumber/evil.pth.', b'x')])
        hostile('trailing space', 'entry', extra=[('pdfplumber/sitecustomize.py ', b'x')])
        hostile('trailing dot on a folder', 'entry', extra=[('pdfplumber./x.py', b'x')])
        hostile('CON', 'entry', extra=[('pdfplumber/CON.py', b'x')])
        hostile('nul', 'entry', extra=[('pdfplumber/nul', b'x')])
        hostile('Com1 with a long extension', 'entry', extra=[('pdfplumber/Com1.tar.gz', b'x')])
        hostile('lpt9 as a folder', 'entry', extra=[('pdfplumber/LPT9/x.py', b'x')])
        hostile('aux with a space', 'entry', extra=[('pdfplumber/aux .txt', b'x')])
        hostile('superscript com', 'entry', extra=[('pdfplumber/com\u00b9.py', b'x')])
        hostile('forbidden character', 'entry', extra=[('pdfplumber/a<b.py', b'x')])
        hostile('same name, other case', 'entry', extra=[('PDFPLUMBER/__init__.py', b'x'), ('pdfplumber/__INIT__.py', b'y')])
        hostile('same name, other case (one entry)', 'entry', extra=[('pdfplumber/Util.py', b'x'), ('pdfplumber/util.py', b'y')])
        for label, extra in (('res/foo.data (a plain file)', [('pdfplumber/res/foo.data', b'x')]), ('console.py', [('pdfplumber/console.py', b'x')]), ('communication.py', [('pdfplumber/communication.py', b'x')]),
                             ('a.b.c', [('pdfplumber/a.b.c', b'x')]), ('auxiliary', [('pdfplumber/auxiliary/nulls.py', b'x')]), ('a folder .data not first', [('pdfplumber/x.data/y', b'x')])):
            try:
                path, entry = _pkg_wheel(td, lock, 'pdfplumber', extra=extra)
                PW.inspect(path, 'pdfplumber', entry)
            except PW.WheelRefused as exc:
                bad[label] = ('a real name refused', exc.code)
        c.eq((PW.evaluate("python_full_version >= '3.12.5'"), PW.evaluate("python_full_version >= '3.12.5'", '3.12.8'), PW.evaluate("python_full_version >= '3.12.5'", '3.12.5')), (False, True, True),
             'a marker on the FULL version of Python is evaluated with the one of the lock, not a fixed one (b)', what='python_full_version')
        c.eq((PW.evaluate('python_version == "3.12"'), PW.evaluate('python_version == "3.14"', '3.14.1'), PW.evaluate('python_version < "3.13"', '3.14.1'), PW.evaluate('python_version >= "3.13"', '3.14.1'), PW.evaluate('python_version == "3.14"')),
             (True, True, False, True, False), 'a marker on python_version is evaluated for the BRANCH of the lock (the two first numbers of its Python), not for a fixed 3.12', what='marker by branch')
        keep = (PW.MAX_ENTRIES, PW.MAX_ENTRY, PW.MAX_TOTAL)
        try:
            PW.MAX_ENTRIES = 3
            hostile('too many entries', 'bounds')
            PW.MAX_ENTRIES = keep[0]
            PW.MAX_ENTRY = 40
            hostile('entry too big', 'bounds', extra=[('pdfplumber/big.bin', b'x' * 200)])
            PW.MAX_ENTRY = keep[1]
            PW.MAX_TOTAL = 100
            hostile('total too big', 'bounds')
        finally:
            PW.MAX_ENTRIES, PW.MAX_ENTRY, PW.MAX_TOTAL = keep
        hostile('bomb', 'bounds', extra=[('pdfplumber/zeros.bin', b'\0' * (3 * 1024 ** 2))])
        hostile('name differs', 'metadata', meta={'Name': 'pdfplumbex'})
        hostile('version differs', 'metadata', meta={'Version': '0.11.11'})
        hostile('wheel-version 2', 'tag', wheel={'Wheel-Version': '2.0'})
        hostile('tag differs', 'tag', tag_in_wheel='py3-none-win32')
        hostile('purelib wrong', 'tag', wheel={'Root-Is-Purelib': 'false'})
        hostile('dependency added', 'requires', requires=['pdfminer.six>=0.1', 'pillow>=0.1', 'pypdfium2>=0.1', 'cffi>=1'])
        hostile('dependency missing', 'requires', requires=['pdfminer.six>=0.1', 'pillow>=0.1'])
        hostile('marker unreadable', 'requires', requires=['pdfminer.six>=0.1', 'pillow>=0.1', 'pypdfium2>=0.1', 'x; platform_release == "11"'])
        hostile('bound unreadable', 'requires', requires=['pdfminer.six~=0.1', 'pillow>=0.1', 'pypdfium2>=0.1'])
        hostile('licence differs', 'licence', expression='GPL-3.0-only')
        hostile('licence AND added', 'licence', expression='MIT AND BSD-3-Clause')
        hostile('licence with exception', 'licence', expression='MIT WITH LLVM-exception')
        hostile('no licence text', 'licence', edit=lambda e: e.__setitem__(slice(None), [x for x in e if 'licenses' not in x[0]]))
        hostile('licence file listed, absent', 'licence', meta={'License-File': 'MISSING.txt'})
        hostile('embeds with one text', 'licence', name='pillow', texts=1)
        hostile('no dist-info', 'metadata', edit=lambda e: e.__setitem__(slice(None), [x for x in e if 'dist-info' not in x[0]]))
        hostile('two dist-info', 'metadata', extra=[('other-1.0.dist-info/METADATA', b'Name: other\n')])
        c.eq(bad, {}, 'every hostile or false wheel is refused by its closed code, and the message says nothing of the entry', what='refusals')
        # a lying local header or a cut stream in a licence text (or in METADATA) is a refusal « file », never a crash of the tool
        import zlib
        from unittest import mock
        path, entry = _pkg_wheel(td, lock, 'pillow')
        real_open = zipfile.ZipFile.open
        broken = {}
        for label, exc, member in (('zlib', zlib.error('bad stream'), 'NOTICE.txt'), ('bad zip', zipfile.BadZipFile('bad header'), 'NOTICE.txt'), ('eof', EOFError('cut'), 'NOTICE.txt'), ('metadata zlib', zlib.error('bad stream'), 'METADATA')):
            def bad_open(self, name, *a, _exc=exc, _member=member, **k):
                if str(getattr(name, 'filename', name)).endswith(_member):
                    raise _exc
                return real_open(self, name, *a, **k)
            with mock.patch.object(zipfile.ZipFile, 'open', bad_open):
                try:
                    PW.inspect(path, 'pillow', entry)
                    broken[label] = 'accepted'
                except PW.WheelRefused as e:
                    broken[label] = e.code
        c.eq(broken, {'zlib': 'file', 'bad zip': 'file', 'eof': 'file', 'metadata zlib': 'file'}, 'a corrupt member read (lying header, cut or invalid stream) refuses the wheel with « file » instead of crashing the tool', what='corrupt member')
        path, entry = _pkg_wheel(td, lock, 'pdfplumber')
        wrong = dict(entry, size=entry['size'] + 1)
        notzip = os.path.join(td, 'x.whl')
        with open(notzip, 'wb') as f:
            f.write(b'not a zip' * 10)
        out = {}
        for label, args in (('size differs', (path, 'pdfplumber', wrong)), ('not a zip', (notzip, 'pdfplumber', dict(entry, size=90))), ('missing', (os.path.join(td, 'none.whl'), 'pdfplumber', entry))):
            try:
                PW.inspect(*args)
                out[label] = 'accepted'
            except PW.WheelRefused as exc:
                out[label] = (exc.code, td in str(exc))
        c.eq(out, {k: ('file', False) for k in out}, 'a file that is not the wheel of the lock (other size, not an archive, missing) is refused and the path is not said', what='file')
        low = dict(got)
        low['pdfplumber'] = dict(got['pdfplumber'], specs={'pillow': '>=99', 'pdfminer-six': '', 'pypdfium2': ''})
        try:
            PW.check_closure(lock, low)
            c.ok(False, '', 'a dependency bound the lock\u2019s version does not satisfy is refused', what='bound')
        except PW.WheelRefused as exc:
            c.eq(exc.code, 'requires', 'a dependency bound the lock\u2019s version does not satisfy is refused', what='bound')
        gone = dict(got)
        gone.pop('cffi')
        try:
            PW.check_closure(lock, gone)
            c.ok(False, '', 'a wheel missing from the results is refused', what='missing wheel')
        except PW.WheelRefused as exc:
            c.eq(exc.code, 'requires', 'a wheel missing from the results is refused', what='missing wheel')
    ev = {m: PW.evaluate(m) for m in ('platform_python_implementation != "PyPy"', 'python_version < "3.11"', 'extra == "full"', 'sys_platform == "win32" and python_version >= "3.8"', '(os_name == "posix" or sys_platform == "win32") and python_full_version >= "3.9.2"')}
    c.eq(ev, {'platform_python_implementation != "PyPy"': True, 'python_version < "3.11"': False, 'extra == "full"': False, 'sys_platform == "win32" and python_version >= "3.8"': True,
              '(os_name == "posix" or sys_platform == "win32") and python_full_version >= "3.9.2"': True}, 'the markers of cp312 / win_amd64 are evaluated (and, or, parentheses, versions in numbers)', what='markers')
    unreadable = []
    for m in ('python_version ~= "3.8"', 'platform_release == "1"', 'sys_platform in "win32"', 'os_name == ', '(os_name == "nt"', 'os_name == "nt" extra', '"a" < "b"'):
        try:
            PW.evaluate(m)
            unreadable.append(m)
        except PW.WheelRefused as exc:
            if exc.code != 'requires':
                unreadable.append((m, exc.code))
    c.eq(unreadable, [], 'a marker the evaluator cannot read is refused, never taken as true', what='markers refused')
    src = (ROOT / 'tools' / 'pkg_wheel.py').read_text(encoding='utf-8')
    import ast
    mods = {n.names[0].name.split('.')[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import)}
    c.eq(sorted(mods), ['os', 'pkg_lock', 're', 'stat', 'sys', 'zip_guard', 'zipfile', 'zlib'], 'the module reads an archive and nothing else: no network, no process, no extraction (no extract call)', what='imports')
    c.ok('.extract' not in src and 'extractall' not in src, '', 'nothing is extracted here (lot 4 does it, with the same bounds)', what='no extraction')


@case('K1985', 'data.11 lot 3, the bounded DOWNLOAD (tools/pkg_fetch.py), played with a fake opener and the network made impossible: nothing is asked before the yes KEPT for the fingerprint of this lock (read again, not passed by the caller), every address is the exact one of the lock, no redirect, a length that differs from the lock\u2019s stops the read at once, the sha256 is verified before a file is put in place, the files go through a temporary folder emptied even on error, a missing disk space or an exceeded delay refuses, and a refusal leaves nothing of the files behind',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Sécurisation P4, P5 (19 Dec 2026): https only to the exact host, no redirect, no proxy read from the environment, a total delay, the size read never over the lock\u2019s with a stop as soon as it is exceeded, the sha256 verified BEFORE the final place, a temporary folder emptied on error, the disk checked before; the ergonomist: no lot touches the network, so the opener is a parameter and the case gives it invented bytes')
def k1985(c):
    import importlib
    import os
    import shutil
    import socket
    import subprocess
    import hashlib
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    PP = importlib.import_module('pkg_plan')
    PF = importlib.import_module('pkg_fetch')
    blobs = {'python': b'python bytes ' * 40}
    for name in ('cffi', 'charset-normalizer', 'cryptography', 'pdfminer-six', 'pdfplumber', 'pillow', 'pycparser', 'pypdf', 'pypdfium2'):
        blobs[name] = (name + ' wheel bytes ').encode() * 30

    def edit(ln):
        for i, x in enumerate(ln):
            for name, data in blobs.items():
                if x.startswith(('python ', f'pkg name={name} ')) and (name == 'python') == x.startswith('python '):
                    ln[i] = re.sub(r'size=\d+ sha256=[0-9a-f]{64}', f'size={len(data)} sha256={hashlib.sha256(data).hexdigest()}', x)
    lock = PL.parse(_pkg_lock_text(edit=edit))
    plan = PP.plan(lock)
    by_url = {i['url']: blobs[i['name']] for i in plan['items']}
    log = {'opened': [], 'read': 0}

    class Resp:
        def __init__(self, data, status=200, length='auto', chunk=None):
            self.data, self.status, self.pos = data, status, 0
            self.headers = {} if length is None else {'Content-Length': str(len(data) if length == 'auto' else length)}
            self.closed = False

        def read(self, n=-1):
            n = len(self.data) - self.pos if n is None or n < 0 else n
            piece = self.data[self.pos:self.pos + n]
            self.pos += len(piece)
            log['read'] += len(piece)
            return piece

        def close(self):
            self.closed = True

    def opener_of(**over):
        def opener(url, timeout):
            log['opened'].append((url, timeout))
            r = over.get('resp')
            return r(url) if callable(r) else Resp(by_url[url])
        return opener
    nets = []
    real = (socket.socket, socket.create_connection, subprocess.Popen)

    class Boom:
        def __init__(self, *a, **k):
            nets.append(1)
            raise OSError('no network or process in this case')
    socket.socket, socket.create_connection, subprocess.Popen = Boom, Boom, Boom
    try:
        with tempfile.TemporaryDirectory() as td:
            consent, work = os.path.join(td, 'consent'), os.path.join(td, 'work')

            def run(opener=None, lk=lock, **kw):
                log.update(opened=[], read=0)
                try:
                    return ('ok', PF.fetch_all(lk, work, consent, opener=opener or opener_of(), **kw))
                except PF.FetchRefused as exc:
                    return (exc.code, str(exc))
            r = run()
            c.eq((r[0], log['opened'], os.path.exists(work)), ('consent', [], False), 'no yes kept: the opener is never called, nothing is created', what='no consent')
            PP.keep('0' * 64, consent)
            r = run()
            c.eq((r[0], log['opened']), ('consent', []), 'the yes of ANOTHER lock does not hold: nothing is asked', what='other consent')
            PP.keep(lock['fingerprint'], consent)
            r = run()
            c.eq((r[0], [u for u, _t in log['opened']], sorted(os.listdir(work))), ('ok', [i['url'] for i in plan['items']], ['files']), 'with the yes kept for THIS lock: the addresses asked are the exact ones of the lock, in the order of the plan', what='ok')
            files = r[1]
            c.eq({n: open(p, 'rb').read() == blobs[n] for n, p in files.items()}, {n: True for n in blobs}, 'every file is in place, byte for byte', what='bytes')
            c.eq((sorted(os.listdir(os.path.join(work, 'files'))), sorted(os.listdir(work))), (sorted(i['file'] for i in plan['items']), ['files']), 'nothing else is left: the temporary folder is emptied', what='clean')
            c.ok(all(t == PF.READ_TIMEOUT for _u, t in log['opened']), '', 'each read has its own delay', what='read timeout')
            shutil.rmtree(work)
            refused = {}

            def expect(label, code, **kw):
                r = run(**kw)
                refused[label] = (r[0], os.path.exists(os.path.join(work, 'files')), [x for x in os.listdir(work) if x.startswith('suite-pkg-')] if os.path.isdir(work) else [])
                if refused[label][0] == code:
                    refused[label] = None
                shutil.rmtree(work, ignore_errors=True)
            urls = [i['url'] for i in plan['items']]
            second = urls[2]
            expect('wrong sha256', 'sha256', opener=opener_of(resp=lambda u: Resp(by_url[u][:-1] + b'!' if u == second else by_url[u])))
            expect('shorter', 'size', opener=opener_of(resp=lambda u: Resp(by_url[u][:-3], length=None) if u == second else Resp(by_url[u])))
            expect('longer, no length', 'size', opener=opener_of(resp=lambda u: Resp(by_url[u] + b'more', length=None) if u == second else Resp(by_url[u])))
            expect('length says another', 'size', opener=opener_of(resp=lambda u: Resp(by_url[u], length=len(by_url[u]) + 1) if u == second else Resp(by_url[u])))
            expect('status 404', 'status', opener=opener_of(resp=lambda u: Resp(b'', status=404) if u == second else Resp(by_url[u])))
            expect('status 302', 'redirect', opener=opener_of(resp=lambda u: Resp(b'', status=302) if u == second else Resp(by_url[u])))

            class Err(Exception):
                code = 301
            expect('redirect error', 'redirect', opener=lambda u, t: (_ for _ in ()).throw(Err()))
            expect('other error', 'status', opener=lambda u, t: (_ for _ in ()).throw(OSError('x')))
            tick = iter(range(0, 10 ** 6, 1000))
            expect('deadline', 'timeout', clock=lambda: next(tick))

            class Drip(Resp):
                """Un serveur qui goutte : read(n) bouclerait jusqu'à n octets sans qu'on regarde l'horloge ; seul read1 rend après UN recv (N2)."""
                calls = 0

                def read(self, n=-1):
                    raise AssertionError('read(n) loops until n bytes: the clock would not be looked at between two recv')

                def read1(self, n=-1):
                    Drip.calls += 1
                    piece = self.data[self.pos:self.pos + 1]
                    self.pos += len(piece)
                    return piece
            tick2 = iter(range(0, 10 ** 6, 400))
            expect('drip', 'timeout', opener=opener_of(resp=lambda u: Drip(by_url[u])), clock=lambda: next(tick2))
            c.ok(0 < Drip.calls <= 6, '', f'a server that drips one byte at a time is cut by the DEADLINE after a few recv ({Drip.calls}), because the clock is looked at at each read1 (N2)', what='read1')
            # d) the final placing is done AT ONCE: a failure half way leaves no file in files/ and no files.tmp
            real_replace, count = PF.os.replace, [0]

            def flaky(a, b):
                count[0] += 1
                if count[0] == len(blobs) + 3:      # en plein déplacement vers le dossier voisin
                    raise OSError('disk full')
                return real_replace(a, b)
            PF.os.replace = flaky
            try:
                r = run()
            finally:
                PF.os.replace = real_replace
            c.eq((r[0], os.path.exists(os.path.join(work, 'files')), os.path.exists(os.path.join(work, 'files.tmp')), [x for x in os.listdir(work) if x.startswith('suite-pkg-')]), ('io', False, False, []),
                 'a failure while placing the files leaves NO file in files/, no files.tmp and no temporary folder (they are placed at once, by renaming a neighbour folder)', what='place at once')
            shutil.rmtree(work, ignore_errors=True)
            keep = shutil.disk_usage
            shutil.disk_usage = lambda p: shutil._ntuple_diskusage(10, 5, 5)
            try:
                expect('disk', 'disk')
            finally:
                shutil.disk_usage = keep
            c.eq({k: v for k, v in refused.items() if v}, {}, 'each refusal has its closed code, and leaves NO file in place and no temporary folder', what='refusals')
            big = Resp(by_url[urls[0]] + b'x' * 10 ** 6, length=None)
            log.update(opened=[], read=0)
            try:
                PF.fetch_all(lock, work, consent, opener=lambda u, t: big if u == urls[0] else Resp(by_url[u]))
                out = 'accepted'
            except PF.FetchRefused as exc:
                out = exc.code
            shutil.rmtree(work, ignore_errors=True)
            c.eq((out, log['read'] <= len(blobs['python']) + 1), ('size', True), 'a server that sends more than the lock says is cut as soon as the size is exceeded: one byte over, never the rest', what='cut')
            item = dict(plan['items'][0])
            out = {}
            for label, url in (('http', item['url'].replace('https', 'http')), ('other host', item['url'].replace('www.python.org', 'evil.example')), ('port', item['url'].replace('.org/', '.org:8443/')),
                               ('query', item['url'] + '?x=1'), ('userinfo', item['url'].replace('https://', 'https://u@'))):
                try:
                    PF.fetch_one(dict(item, url=url), td, opener=lambda u, t: (_ for _ in ()).throw(AssertionError('opened')), deadline=1e9, clock=lambda: 0)
                    out[label] = 'accepted'
                except PF.FetchRefused as exc:
                    out[label] = exc.code
                except AssertionError:
                    out[label] = 'OPENED'
            c.eq(out, {k: 'url' for k in out}, 'an address that is not https to one of the two exact hosts is refused before the opener is called', what='url')
    finally:
        socket.socket, socket.create_connection, subprocess.Popen = real
    c.eq(nets, [], 'no socket and no process was used by the case', what='no network')
    h = PF.NoRedirect()
    c.ok(h.redirect_request(None, None, 302, 'Found', {}, 'https://example.invalid/') is None, '', 'the production opener refuses every redirect', what='no redirect')
    seen = []
    import urllib.request
    realb = urllib.request.build_opener

    def spy(*handlers):
        seen.extend(type(x).__name__ for x in handlers)
        seen.append([getattr(x, 'proxies', None) for x in handlers if type(x).__name__ == 'ProxyHandler'][0])

        class Stop:
            def open(self, *a, **k):
                raise OSError('stop before any network')
        return Stop()
    urllib.request.build_opener = spy
    try:
        try:
            PF.default_opener('https://www.python.org/ftp/python/x.zip')
        except OSError:
            pass
    finally:
        urllib.request.build_opener = realb
    c.eq(seen, ['ProxyHandler', 'HTTPSHandler', 'NoRedirect', {}], 'the production opener is built without any proxy (an empty table, never the environment), https only, no redirect', what='production opener')
    src = (ROOT / 'tools' / 'pkg_fetch.py').read_text(encoding='utf-8')
    c.ok('os.environ' not in src and 'getenv' not in src and 'http://' not in src, '', 'no environment variable and no http address in the module', what='no environment')
    pd = (ROOT / 'tools' / 'publish_dist.py').read_text(encoding='utf-8').split('TOOLS = (', 1)[1].split(').split()', 1)[0]
    lc = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok(all(re.search(rf'\b{m}\.py\b', pd) for m in ('pkg_fetch', 'pkg_wheel')) and not any(m in lc for m in ('pkg_fetch', 'pkg_wheel')), '', 'the two modules are in the delivery list of tools/ and not wired', what='delivery')


def _pkg_build_inputs(td, date='2026-12-19', pth=None, python_edit=None, wheel_kw=None, minor=12):
    """Un jeu COMPLET et synthétique pour tools/pkg_build : { lock, files } ; le Python embarquable (faux octets) et neuf roues dont les RECORD sont vrais, le verrou refait avec leurs tailles et empreintes."""
    import hashlib
    import os
    import zipfile
    first = _pkg_lock_text(date=date, minor=minor)
    sys.path.insert(0, str(ROOT / 'tools'))
    import importlib
    PL = importlib.import_module('pkg_lock')
    lock0 = PL.parse(first)
    pth = pth if pth is not None else b'python312.zip\r\n.\r\n\r\n# Uncomment to run site.main() automatically\r\n#import site\r\n'
    if minor != 12 and pth == b'python312.zip\r\n.\r\n\r\n# Uncomment to run site.main() automatically\r\n#import site\r\n':
        pth = pth.replace(b'python312', f'python3{minor}'.encode())
    entries = [('python.exe', b'MZ fake python'), ('pythonw.exe', b'MZ fake pythonw'), (f'python3{minor}.dll', b'MZ fake dll'), (f'python3{minor}.zip', b'PK stdlib'), (f'python3{minor}._pth', pth),
               ('LICENSE.txt', b'Python licence text\n'), ('vcruntime140.dll', b'MZ fake runtime')]
    if python_edit:
        python_edit(entries)
    pyzip = os.path.join(td, f'python-3.{minor}.7-embed-amd64.zip')
    with zipfile.ZipFile(pyzip, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in entries:
            z.writestr(n, d)
    files = {'python': pyzip}
    sizes = {'python': (os.path.getsize(pyzip), hashlib.sha256(open(pyzip, 'rb').read()).hexdigest())}
    for name in sorted(lock0['packages']):
        path, entry = _pkg_wheel(td, lock0, name, texts=2 if lock0['packages'][name]['embeds'] else 1, **(wheel_kw or {}).get(name, {}))
        files[name] = path
        sizes[name] = (entry['size'], hashlib.sha256(open(path, 'rb').read()).hexdigest())

    def edit(ln):
        for i, x in enumerate(ln):
            for name, (size, sha) in sizes.items():
                if (x.startswith('python ') and name == 'python') or x.startswith(f'pkg name={name} '):
                    ln[i] = re.sub(r'size=\d+ sha256=[0-9a-f]{64}', f'size={size} sha256={sha}', x)
    return {'lock': PL.parse(_pkg_lock_text(date=date, edit=edit, minor=minor)), 'files': files}


@case('K1986', 'data.11 lot 4, the ASSEMBLY of the package (tools/pkg_build.py): the embeddable Python and the verified wheels put in ONE dated folder built NEXT to the final one, the wheels extracted by this module with RECORD verified for every byte (no file out of RECORD, none with another hash or size, no link, no script, no launcher), python312._pth EXACTLY the original plus ONE relative line `Lib\\site-packages` with `#import site` still commented, the licences gathered, the lock copied in its canonical form, the marker \u00abcomplete\u00bb written LAST, then the rename; a folder that exists is never overwritten, an error leaves nothing; and the start-up check (verify: copy parsed by the same analyser, name BUILT from date and fingerprint, marker, list of files by stat) refuses every deviation by a closed code',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Sécurisation P6, P7, P8, P9, P10, P13, V1, V2, W1, W2 (19 Dec 2026): own extraction with the same aim as pip, the ._pth byte for byte, the marker last then the switch, the copy and the marker checked at every start without hashing the 85 MB, the name never copied from a text; the ergonomist: data.11 lot 4, nothing touches the network, no archive is published, the deepest path is MEASURED (lot 5 decides whether a short folder is needed); every file here is synthetic')
def k1986(c):
    import ast
    import importlib
    import os
    import shutil
    import zipfile
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    PB = importlib.import_module('pkg_build')
    PW = importlib.import_module('pkg_wheel')
    orig = b'python312.zip\r\n.\r\n\r\n# Uncomment to run site.main() automatically\r\n#import site\r\n'
    c.eq(PB.pth_text(orig), orig + b'Lib\\site-packages\r\n', 'python312._pth: EXACTLY the original (bytes, CRLF kept) plus ONE relative line; `#import site` stays commented', what='pth crlf')
    lf = orig.replace(b'\r\n', b'\n')
    c.eq((PB.pth_text(lf), PB.pth_text(lf[:-1])), (lf + b'Lib\\site-packages\n', lf + b'Lib\\site-packages\n'), 'with LF endings, or no final ending, the line is added in the same style', what='pth lf')
    bad = {}
    for label, text in (('import site active', orig.replace(b'#import site', b'import site')), ('extra path', orig + b'C:\\evil\r\n'), ('parent', orig + b'..\r\n'), ('non ASCII', orig + '\u00e9\r\n'.encode()), ('no dot', b'python312.zip\r\n#import site\r\n'),
                        ('no zip line', b'.\r\n#import site\r\n'), ('no #import site', b'python312.zip\r\n.\r\n'), ('mixed endings', b'python312.zip\r\n.\n#import site\r\n'), ('empty', b''), ('huge', orig + b'#' + b'x' * 4000 + b'\r\n'),
                        ('already holds the line', orig + b'Lib\\site-packages\r\n'), ('lone CR', b'python312.zip\r.\r#import site\r')):
        try:
            PB.pth_text(text)
            bad[label] = 'accepted'
        except PB.BuildRefused as exc:
            if exc.code != 'pth':
                bad[label] = exc.code
    c.eq(bad, {}, 'a ._pth that is not the known form is refused (an active import site, another path, non-ASCII, no dot or zip, mixed endings, too big)', what='pth refused')
    with tempfile.TemporaryDirectory() as td:
        src, parent = os.path.join(td, 'src'), os.path.join(td, 'suite')
        os.makedirs(src)
        os.makedirs(parent)
        inp = _pkg_build_inputs(src)
        lock, files = inp['lock'], inp['files']
        order = []
        real_rename = os.rename

        def spy(a, b):
            names = sorted(os.listdir(a))
            mt = {n: os.lstat(os.path.join(a, n)).st_mtime_ns for n in names}
            order.append((os.path.exists(b), PB.MARKER in names, mt.get(PB.MARKER, 0) >= max(v for k, v in mt.items() if k != PB.MARKER)))
            real_rename(a, b)
        PB.os.rename = spy
        try:
            r = PB.assemble(lock, files, parent)
        finally:
            PB.os.rename = real_rename
        folder = r['folder']
        c.eq((r['name'], os.path.basename(folder), sorted(os.listdir(parent)), order), (PL.folder_name(lock), PL.folder_name(lock), [PL.folder_name(lock)], [(False, True, True)]),
             'the package is built NEXT to the final folder, the marker is there and the last written when the folder is renamed, and nothing but the final folder is left', what='built')
        site = os.path.join(folder, 'Lib', 'site-packages')
        c.eq((open(os.path.join(folder, 'python312._pth'), 'rb').read(), os.path.exists(os.path.join(folder, 'python.exe')), os.path.exists(os.path.join(site, 'pypdf', '__init__.py')),
              open(os.path.join(folder, 'licenses', 'python', 'LICENSE.txt'), 'rb').read(), os.path.exists(os.path.join(folder, 'licenses', 'pypdf', 'LICENSE.txt')), os.path.exists(os.path.join(folder, 'licenses', 'pillow', 'NOTICE.txt'))),
             (orig + b'Lib\\site-packages\r\n', True, True, b'Python licence text\n', True, True), 'the Python, the ._pth, the libraries and the licences (Python and each dist-info) are in place', what='contents')
        c.eq(open(os.path.join(folder, 'python_package.lock'), 'rb').read(), PL.canonical(lock).encode(), 'the copy of the lock is its canonical form (the same fingerprint as the repository lock)', what='copy')
        c.ok(not any(n.endswith(('.pth', '.exe')) and 'site-packages' in os.path.join(base, n) for base, _d, ns in os.walk(site) for n in ns), '', 'no launcher and no .pth in the libraries', what='no launcher')
        got = PB.verify(folder)
        c.eq(got, {'name': PL.folder_name(lock), 'date': '2026-12-19', 'fingerprint': lock['fingerprint'], 'python': '3.12.7'}, 'the start-up check of a good package', what='verify')
        c.ok(isinstance(r['longest'], int) and r['longest'] >= max(len(os.path.relpath(os.path.join(b2, n), parent)) for b2, _d, ns in os.walk(folder) for n in ns), '', 'the deepest relative path is MEASURED (from the suite folder) for the lot 5 to decide', what='longest')
        before = PB.file_list(folder)
        try:
            PB.assemble(lock, files, parent)
            out = 'accepted'
        except PB.BuildRefused as exc:
            out = exc.code
        c.eq((out, PB.file_list(folder) == before, sorted(os.listdir(parent))), ('exists', True, [PL.folder_name(lock)]), 'a folder that exists is never overwritten', what='exists')
        newer = _pkg_build_inputs(os.path.join(td, 'src2') if os.makedirs(os.path.join(td, 'src2')) is None else '', date='2027-01-10')
        r2 = PB.assemble(newer['lock'], newer['files'], parent)
        c.eq((r2['name'] != r['name'], PB.file_list(folder) == before, PB.verify(folder)['fingerprint'], sorted(os.listdir(parent)) == sorted([r['name'], r2['name']])),
             (True, True, lock['fingerprint'], True), 'a newer lock adds a SIBLING folder and leaves the first byte for byte as it was (valid by its own copy)', what='update')
        new14 = _pkg_build_inputs(os.path.join(td, 'src14') if os.makedirs(os.path.join(td, 'src14')) is None else '', date='2027-02-01', minor=14)
        r14 = PB.assemble(new14['lock'], new14['files'], parent)
        f14 = os.path.join(parent, r14['name'])
        c.eq((new14['lock']['python_version'], sorted(x for x in os.listdir(f14) if x.startswith('python3')), PB.verify(f14)['python']), ('3.14.7', ['python314._pth', 'python314.dll', 'python314.zip'], '3.14.7'),
             'a package of the 3.14 branch is assembled and verified like one of 3.12: the names of its files (python314.*) are the branch\'s own, nothing says 3.12', what='assemble 3.14')

        seen = {}

        def check(label, fn, code, rename=None):
            base = os.path.join(td, 'v-%d' % len(os.listdir(td)))
            os.makedirs(base)
            work = os.path.join(base, rename or os.path.basename(folder))
            shutil.copytree(folder, work)
            fn(work)
            try:
                PB.verify(work)
                seen[label] = 'accepted'
            except PB.BuildRefused as exc:
                if exc.code != code:
                    seen[label] = exc.code
        mark = lambda w: os.path.join(w, PB.MARKER)
        cp = lambda w: os.path.join(w, 'python_package.lock')

        def rewrite(path, fn):
            data = open(path, 'rb').read()
            open(path, 'wb').write(fn(data))
        check('copy one byte', lambda w: rewrite(cp(w), lambda d: re.sub(rb'size=(\d+)', lambda m: b'size=' + str(int(m.group(1)) + 1).encode(), d, count=1)), 'name')
        check('copy not canonical', lambda w: rewrite(cp(w), lambda d: d + b'\n'), 'lock')
        check('copy a note', lambda w: rewrite(cp(w), lambda d: b'# note\n' + d), 'lock')
        check('copy absent', lambda w: os.remove(cp(w)), 'lock')
        check('renamed folder', lambda w: None, 'name', rename='python-2026-12-19-00000000')
        check('marker absent', lambda w: os.remove(mark(w)), 'marker')
        check('marker other fingerprint', lambda w: rewrite(mark(w), lambda d: d.replace(lock['fingerprint'].encode(), b'0' * 64)), 'marker')
        check('marker other date', lambda w: rewrite(mark(w), lambda d: d.replace(b'date=2026-12-19', b'date=2026-12-20')), 'marker')
        check('marker other python', lambda w: rewrite(mark(w), lambda d: d.replace(b'python=3.12.7', b'python=3.12.8')), 'marker')
        check('marker other list', lambda w: rewrite(mark(w), lambda d: re.sub(rb'files=([0-9a-f])', lambda m: b'files=' + (b'0' if m.group(1) != b'0' else b'1'), d)), 'list')
        check('marker junk', lambda w: open(mark(w), 'wb').write(b'complete\n'), 'marker')
        check('marker too big', lambda w: open(mark(w), 'wb').write(b'x' * 600), 'marker')
        check('file added', lambda w: open(os.path.join(w, 'Lib', 'site-packages', 'pypdf', 'evil.py'), 'wb').write(b'x'), 'list')
        check('file removed', lambda w: os.remove(os.path.join(w, 'python.exe')), 'list')
        check('file size changed', lambda w: open(os.path.join(w, 'python.exe'), 'ab').write(b'!'), 'list')
        check('folder added', lambda w: os.makedirs(os.path.join(w, 'Lib', 'site-packages', 'empty-dir', 'sub')), 'accepted')
        check('same size, other bytes', lambda w: rewrite(os.path.join(w, 'python.exe'), lambda d: b'X' * len(d)), 'accepted')
        c.eq({k: v for k, v in seen.items() if v != 'accepted' or k not in ('same size, other bytes', 'folder added')}, {k: v for k, v in seen.items() if False}, 'every deviation of the copy, the name, the marker or the list of files is refused by its closed code', what='verify refusals')
        c.eq({k: seen.get(k) for k in ('same size, other bytes',)}, {'same size, other bytes': 'accepted'}, 'the check is a stat, never a hash of 85 MB: bytes changed to the same size pass (the copy is not a protection, V6)', what='stat only')
        real_plain = PB._plain
        PB._plain = lambda p: not p.endswith('evil-link')
        try:
            work = os.path.join(td, 'lk', os.path.basename(folder))
            shutil.copytree(folder, work)
            open(os.path.join(work, 'evil-link'), 'wb').write(b'x')
            try:
                PB.verify(work)
                out = 'accepted'
            except PB.BuildRefused as exc:
                out = exc.code
        finally:
            PB._plain = real_plain
        c.eq(out, 'list', 'a link or a junction in the tree refuses (judged by lstat)', what='link')
        # failures leave NOTHING
        fails = {}

        def failing(label, code, cause='', **kw):
            d2 = os.path.join(td, 'f-%d' % len(os.listdir(td)))      # a number, never the label (a name ending with dots is not a folder on Windows)
            os.makedirs(os.path.join(d2, 'src'))
            os.makedirs(os.path.join(d2, 'suite'))
            try:
                inp2 = _pkg_build_inputs(os.path.join(d2, 'src'), **kw.pop('inputs', {}))
                mut = kw.pop('mutate', None)
                if mut:
                    mut(inp2['files'])
            except Exception as exc:
                fails[label] = f'case error {type(exc).__name__}: {exc}'
                return
            try:
                PB.assemble(inp2['lock'], inp2['files'], os.path.join(d2, 'suite'))
                fails[label] = 'accepted'
            except PB.BuildRefused as exc:      # UN seul type de refus : une roue refusée sort en BuildRefused('archive'), sa cause dans .cause
                if exc.code != code or exc.cause != cause or os.listdir(os.path.join(d2, 'suite')):
                    fails[label] = (exc.code, exc.cause, os.listdir(os.path.join(d2, 'suite')))
        failing('python without its licence text', 'file', inputs={'python_edit': lambda e: e.__setitem__(slice(None), [x for x in e if x[0] != 'LICENSE.txt'])})
        # N3: what is judged and extracted is a PRIVATE copy hashed while copied, never the file that stays in files/
        d3 = os.path.join(td, 'n3')
        os.makedirs(os.path.join(d3, 'src'))
        os.makedirs(os.path.join(d3, 'suite'))
        inp3 = _pkg_build_inputs(os.path.join(d3, 'src'))
        victim = inp3['files']['pypdf']
        good = open(victim, 'rb').read()
        real_inspect, seen_private = PB.pkg_wheel.inspect, []

        def swapping(path, *a, **k):
            seen_private.append(os.path.dirname(os.path.abspath(path)))
            open(victim, 'wb').write(b'PK evil, swapped after the first check')      # the attacker has the files/ folder
            return real_inspect(path, *a, **k)
        PB.pkg_wheel.inspect = swapping
        try:
            r3 = PB.assemble(inp3['lock'], inp3['files'], os.path.join(d3, 'suite'))
        finally:
            PB.pkg_wheel.inspect = real_inspect
        c.eq((sorted(os.listdir(os.path.join(d3, 'suite'))), PB.verify(r3['folder'])['fingerprint'] == inp3['lock']['fingerprint'], os.path.exists(os.path.join(r3['folder'], 'Lib', 'site-packages', 'pypdf', '__init__.py')),
              all(os.path.abspath(x) != os.path.abspath(os.path.dirname(victim)) for x in seen_private)), ([r3['name']], True, True, True),
             'a file of files/ swapped while the package is made changes NOTHING: the wheel is judged and extracted from a private copy (made for the occasion, outside the package, hashed while copied), and that copy is removed', what='private copy')
        open(victim, 'wb').write(good[:-1] + bytes([good[-1] ^ 1]))
        os.makedirs(os.path.join(d3, 'suite2'))
        try:
            PB.assemble(inp3['lock'], inp3['files'], os.path.join(d3, 'suite2'))
            out = 'accepted'
        except PB.BuildRefused as exc:
            out = (exc.code, os.listdir(os.path.join(d3, 'suite2')))
        c.eq(out, ('file', []), 'a file changed BEFORE the copy is refused by the hash taken while copying, and nothing is left', what='swapped before')
        failing('python file missing', 'file', mutate=lambda f: f.pop('python'))
        failing('wheel path missing', 'file', mutate=lambda f: f.update(pypdf=f['pypdf'] + '.none'))

        def flip(f):
            data = bytearray(open(f['pypdf'], 'rb').read())
            data[-30] ^= 1
            open(f['pypdf'], 'wb').write(bytes(data))
        failing('one bit flipped', 'file', mutate=flip)
        failing('no ._pth', 'pth', inputs={'python_edit': lambda e: e.__setitem__(slice(None), [x for x in e if not x[0].endswith('._pth')])})
        failing('._pth with an active import site', 'pth', inputs={'pth': orig.replace(b'#import site', b'import site')})
        failing('python zip with a ..', 'archive', inputs={'python_edit': lambda e: e.append(('../evil.dll', b'x'))})
        failing('python zip with a .pth', 'archive', inputs={'python_edit': lambda e: e.append(('evil.pth', b'x'))})
        failing('RECORD hash differs', 'record', inputs={'wheel_kw': {'pypdf': {'record_edit': lambda e: e.__setitem__(slice(None), [(n, d.replace(b'sha256=', b'sha256=A', 1)) if n.endswith('/RECORD') else (n, d) for n, d in e])}}})
        failing('file out of RECORD', 'record', inputs={'wheel_kw': {'pypdf': {'record_edit': lambda e: e.append(('pypdf/extra.py', b'x = 2\n'))}}})
        failing('RECORD names a missing file', 'record', inputs={'wheel_kw': {'pypdf': {'record_edit': lambda e: e.__setitem__(slice(None), [(n, d + b'pypdf/ghost.py,sha256=AAAA,3\n') if n.endswith('/RECORD') else (n, d) for n, d in e])}}})
        failing('RECORD size differs', 'record', inputs={'wheel_kw': {'pypdf': {'record_edit': lambda e: e.__setitem__(slice(None), [(n, d.replace(b',6\n', b',7\n', 1)) if n.endswith('/RECORD') else (n, d) for n, d in e])}}})
        failing('RECORD with ..', 'record', inputs={'wheel_kw': {'pypdf': {'record_edit': lambda e: e.__setitem__(slice(None), [(n, d + b'../evil.py,,\n') if n.endswith('/RECORD') else (n, d) for n, d in e])}}})
        failing('wheel that is hostile', 'archive', 'forbidden', inputs={'wheel_kw': {'pypdf': {'extra': [('pypdf/evil.pth', b'import os')]}}})
        c.eq(fails, {}, 'an error of any kind refuses with its closed code and leaves NOTHING in the suite folder (no final folder, no building folder)', what='failures')
    src = (ROOT / 'tools' / 'pkg_build.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    mods = {n.names[0].name.split('.')[0] for n in tree.body if isinstance(n, ast.Import)}
    c.eq(sorted(mods), ['base64', 'csv', 'errno', 'hashlib', 'io', 'os', 'pkg_lock', 'pkg_wheel', 're', 'shutil', 'stat', 'sys', 'time', 'zip_guard', 'zipfile'], 'no network, no process: the module launches neither pip nor the Python it makes', what='imports')
    c.ok('subprocess' not in src and 'os.system' not in src and 'os.environ' not in src and 'getenv' not in src and '.extractall' not in src, '', 'no process, no environment variable, no extractall (every entry is written by this module, bounded)', what='no process')
    pd = (ROOT / 'tools' / 'publish_dist.py').read_text(encoding='utf-8').split('TOOLS = (', 1)[1].split(').split()', 1)[0]
    c.ok("lock['python_version']" in src and 'private' in src, '', 'the marker of a wheel on the full version of Python is evaluated with the one of the lock (b), and the private copy exists (N3)', what='source')
    c.ok(re.search(r'\bpkg_build\.py\b', pd) is not None and 'pkg_build' not in (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8'), '', 'in the delivery list of tools/ and not wired', what='delivery')


@case('K1987', 'data.11 lot 3b, « Refaire le verrou » (tools/pkg_relock.py), reserved to whoever prepares the release: it starts ONLY at his gesture (a non-interactive input is a refusal BEFORE any request), asks TWICE with NO as default (first the exact list of the small reads, before any network, even of metadata; then, after those reads and before any file, the plan with each address, version, announced size, date and PyPI sha256), refuses a withdrawn version (yanked), a version less than 7 days old (the reason of the threshold copied as is next to the number), a sha256 that differs between PyPI and the local calculation, a wheel that breaks the rules, a Python whose python.exe, pythonw.exe or DLL is not signed by the Python Software Foundation, writes ONLY a candidate lock and a readable diff outside the repository, and every refusal says its cause AND what the maker can do, in four languages; no case touches the network',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Sécurisation P3, P4 (19 Dec 2026) and the ergonomist (data.11 lot 3b): played only by the user at his gesture, no agent launches it even to look; first the PLAN with nothing downloaded, then his yes on that list; the 7-day threshold with its reason copied as is, in code and doc; every refusal says its cause and what the release maker can do; the lock diff is a text he reads before any commit. Every file, version and date here is invented')
def k1987(c):
    import ast
    import datetime
    import hashlib
    import importlib
    import json
    import os
    import shutil
    import socket
    import subprocess
    import tempfile as tmp
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    PR = importlib.import_module('pkg_relock')
    PW = importlib.import_module('pkg_wheel')
    NOW = datetime.datetime(2026, 12, 19, 12, 0, 0, tzinfo=datetime.timezone.utc)
    lock0 = PL.parse(_pkg_lock_text())
    wish_text = ('wish format=1\npython version=3.12.7 licence=PSF-2.0\n' + ''.join(f"pkg name={n} version={p['version']}\n" for n, p in sorted(lock0['packages'].items()))
                 + ''.join(f"embeds name={n} licence={'+'.join(p['embeds'])}\n" for n, p in sorted(lock0['packages'].items()) if p['embeds']))      # the invented wheels bundle texts that say nothing: their embeds are written by hand
    nets = []
    real = (socket.socket, socket.create_connection, subprocess.Popen)

    class Boom:
        def __init__(self, *a, **k):
            nets.append(1)
            raise OSError('no network or process in this case')
    socket.socket, socket.create_connection, subprocess.Popen = Boom, Boom, Boom
    try:
        with tmp.TemporaryDirectory() as td:
            def world(date='2026-12-19', *, inputs=None, up='2026-11-01T10:00:00.123456Z', mutate=None):
                src = os.path.join(td, 'w%d' % len(os.listdir(td)))
                os.makedirs(src)
                inp = _pkg_build_inputs(src, date=date, **(inputs or {}))
                urls = {}
                for n, p in inp['lock']['packages'].items():
                    data = open(inp['files'][n], 'rb').read()
                    doc = {'info': {'name': n, 'version': p['version'], 'yanked': False},
                           'urls': [{'packagetype': 'bdist_wheel', 'url': p['url'], 'digests': {'sha256': hashlib.sha256(data).hexdigest()}, 'size': len(data), 'upload_time_iso_8601': up, 'yanked': False}]}
                    urls[PR.json_url(n, p['version'])] = ('json', doc)
                    urls[p['url']] = ('bytes', data)
                pdata = open(inp['files']['python'], 'rb').read()
                urls[PR.python_url(inp['lock']['python_version'])] = ('bytes', pdata)
                if mutate:
                    mutate(urls, inp)
                return inp, urls
            log = []

            class Resp:
                def __init__(self, status, body, length=True):
                    self.status, self.body, self.pos = status, body, 0
                    self.headers = {'Content-Length': str(len(body))} if length else {}

                def read1(self, n=-1):
                    piece = self.body[self.pos:self.pos + min(n if n and n > 0 else 10 ** 9, 20000)]
                    self.pos += len(piece)
                    return piece

                def close(self):
                    pass

            def opener_of(urls):
                def opener(url, timeout):
                    log.append(url)
                    kind, val = urls.get(url, ('status', 404))
                    if kind == 'json':
                        return Resp(200, val if isinstance(val, bytes) else json.dumps(val).encode())
                    if kind == 'bytes':
                        return Resp(200, val)
                    return Resp(val, b'')
                return opener
            wish_path = os.path.join(td, 'python_package.wish')
            with open(wish_path, 'w', newline='') as f:
                f.write(wish_text)
            bounds = os.path.join(td, 'requirements-optional.txt')      # invented bounds: the floors are READ here, never written in the wanted list
            with open(bounds, 'w', newline='') as f:
                f.write('# group: pdf\n' + ''.join(f"{ {'pdfminer-six': 'pdfminer.six', 'pillow': 'Pillow'}.get(n, n)}>={lock0['floors'][n]}\n" for n in PL.ROOTS))
            before = lambda: sorted(x for x in os.listdir(tmp.gettempdir()) if x.startswith('suite-relock-'))
            outputs = []

            PSF = 'CN=Python Software Foundation, O=Python Software Foundation, C=US'
            MS = 'CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, C=US'
            GOOD = lambda p: ('Valid', MS if os.path.basename(p) == '3.dll' else PSF)      # the 4th binary of the fake archive is vcruntime140.dll

            def run(urls, answers=('y', 'y'), *, interactive=True, lang='en', signer=None, outdir=None, repo=None, wish=None, clock=None, on_second=None, floors=None):
                log.clear()
                outputs.clear()
                it, asked = iter(answers), []
                od = outdir or os.path.join(td, 'o%d' % len(os.listdir(td)))
                keep_tmp = before()

                def answer(prompt):
                    asked.append(prompt)
                    if len(asked) == 2 and on_second:
                        on_second()
                    return next(it)
                try:
                    r = PR.relock(wish or wish_path, ask=answer, out=outputs.append, interactive=interactive, opener=opener_of(urls), clock=clock or (lambda: 0), now=lambda: NOW,
                                  signer=signer or GOOD, lang=lang, outdir=od, repo_lock=repo, today=lambda: '2026-12-19', floors_path=floors or bounds)
                    res = ('ok', r)
                except PR.RelockRefused as exc:
                    res = (exc.code, exc)
                return res + (asked, od, before() == keep_tmp)
            inp, urls = world()
            first = lambda t: t[0]
            # the wish file: strict
            w = {}
            for label, text in (('crlf', wish_text.replace('\n', '\r\n')), ('no final newline', wish_text[:-1]), ('blank line', wish_text + '\n'), ('unknown name', wish_text.replace('embeds name=cryptography', 'pkg name=requests version=1.0.0\nembeds name=cryptography', 1)), ('floor kept', wish_text.replace('version=7.0.1', 'version=7.0.1 floor=7.0.1', 1)),
                                ('embeds of an unknown package', wish_text + 'embeds name=requests licence=MIT\n'), ('embeds dash', wish_text + 'embeds name=zzz licence=-\n'), ('embeds of a package not listed', ''.join(l + '\n' for l in wish_text.split('\n')[:-1] if not l.startswith('pkg name=cryptography '))),
                                ('embeds licence outside', wish_text.replace('embeds name=pillow licence=BSD-3-Clause+FTL+IJG+MIT', 'embeds name=pillow licence=GPL-3.0-only')), ('embeds dash for pillow', wish_text.replace('licence=BSD-3-Clause+FTL+IJG+MIT', 'licence=-')),
                                ('embeds twice', wish_text + 'embeds name=pypdfium2 licence=MIT\n'), ('embeds unsorted', wish_text.replace('embeds name=cryptography licence=Apache-2.0\nembeds name=pillow licence=BSD-3-Clause+FTL+IJG+MIT\n', 'embeds name=pillow licence=BSD-3-Clause+FTL+IJG+MIT\nembeds name=cryptography licence=Apache-2.0\n')),
                                ('pkg after embeds', wish_text + 'pkg name=pypdf version=6.21.4\n'),
                                ('unsorted', '\n'.join([wish_text.split('\n')[0], wish_text.split('\n')[1]] + sorted(wish_text.split('\n')[2:-1], reverse=True)) + '\n'), ('range', wish_text.replace('version=7.0.1', 'version=>=7.0.1')),
                                ('licence outside', wish_text.replace('licence=PSF-2.0', 'licence=GPL-3.0-only')), ('root missing', ''.join(l + '\n' for l in wish_text.split('\n')[:-1] if 'name=pypdf ' not in l)),
                                ('python 3.10', wish_text.replace('3.12.7', '3.10.7')), ('non ASCII', wish_text.replace('wish', 'wi\u00e9h')), ('format 2', wish_text.replace('format=1', 'format=2')), ('extra key', wish_text.replace('version=7.0.1', 'version=7.0.1 x=1', 1))):
                p = os.path.join(td, 'bad.wish')
                with open(p, 'wb') as f:
                    f.write(text.encode('utf-8'))
                try:
                    PR.read_wish(p)
                    w[label] = 'accepted'
                except PR.RelockRefused as exc:
                    if exc.code != 'wish':
                        w[label] = exc.code
            c.eq(w, {}, 'the wanted list is a strict file (format, sorted closed names, exact versions, closed licences, the five roots, Python 3.12.N, ASCII)', what='wish')
            # non-interactive: refused BEFORE any request, nothing asked, nothing written
            r = run(urls, interactive=False)
            c.eq((r[0], log, r[2], os.path.exists(r[3]), r[4]), ('noninteractive', [], [], False, True), 'a non-interactive input is a refusal BEFORE the first request: nothing asked, nothing read, nothing written (no agent can start it)', what='non-interactive')
            # first question: the exact list of the small reads, the hosts, the 7-day line AS IS, NO by default
            r = run(urls, answers=('',))
            run(urls, answers=('',), lang='fr')
            c.ok('Arrêté à votre demande : rien de plus n’est demandé au réseau, rien n’est écrit.' in outputs, '', 'the French no says « Arrêté à votre demande »', what='no wording fr')
            r = run(urls, answers=('',))
            c.ok('Stopped at your request' in '\n'.join(outputs) and 'Refused' not in '\n'.join(outputs).replace('Refused: a version', ''), '', 'a no says « Stopped at your request », not « Refused »', what='no wording')
            screen = '\n'.join(outputs)
            en_screen = screen
            wanted = [PR.json_url(n, p['version']) for n, p in lock0['packages'].items()] + [PR.python_url('3.12.7')]
            c.eq((r[0], log, len(r[2]), os.path.exists(r[3]), all(u in screen for u in wanted), 'Nothing has been asked of the network yet' in screen, all(h in screen for h in PR.HOSTS), PR.SEVEN_DAYS in screen),
                 ('declined', [], 1, False, True, True, True, True), 'Enter = NO: not one request, nothing written; the screen lists every exact request, the three hosts, and the 7-day reason AS IS next to the number', what='first question')
            doc = (ROOT / 'docs' / 'technique' / 'WINDOWS_PACKAGE_LOCK.md').read_text(encoding='utf-8')
            c.ok(PR.SEVEN_DAYS.startswith('7 jours : convention de la relecture de sécurité du projet, pas une mesure — ') and PR.SEVEN_DAYS.endswith('ni la double source de sha256.') and PR.SEVEN_DAYS in doc, '',
                 'the reason of the 7-day threshold is ONE constant, copied whole, on the screen and in the doc, with the new beginning', what='seven days text')
            every = [x for row in list(PR.M.values()) + list(PR.FAIL.values()) + list(PR.SUB.values()) for x in row] + [PR.SEVEN_DAYS, doc]
            c.eq([x[:60] for x in every if 'Sécurisation' in x or 'Securisation' in x], [], 'the name of a session is in no screen, no sentence and not in the doc', what='session name')
            loud = sorted({w for x in every[:-2] for w in re.findall(r'\b[A-ZÀ-ÜÄÖ]{4,}\b', x)} - {'ASCII', 'JSON', 'AGPL'})
            c.eq(loud, [], 'no capital letters for emphasis in any screen (the sentence is enough)', what='no shouting')
            c.ok('Sites contacted at this step: pypi.org (the metadata) and www.python.org (the size of the Python zip). At the next step, if you accept the plan: files.pythonhosted.org (the wheels) and www.python.org (the Python zip)' in screen
                 and f"{PR.python_url('3.12.7')} (its size only, the file is not taken)" in screen, '', 'the first screen says which sites serve THIS step and which the next, and that the Python zip is not taken, only its size', what='hosts wording')
            # second question: after the small reads only; the PLAN, nothing downloaded
            r = run(urls, answers=('y', 'n'))
            screen = '\n'.join(outputs)
            reads = set(wanted)
            c.eq((r[0], set(log) == reads and len(log) == len(wanted), all(p['url'] not in log for p in lock0['packages'].values()), os.path.exists(r[3]), r[4],
                  all(p['url'] in screen and f"version {p['version']}" in screen and '2026-11-01 (48 days ago)' in screen and hashlib.sha256(open(inp['files'][n], 'rb').read()).hexdigest() in screen for n, p in lock0['packages'].items()),
                  'computed here only' in screen and 'the Python zip and 9 wheels (.whl files)' in screen),
                 ('declined', True, True, False, True, True, True), 'after the first yes only the small reads are made; the PLAN shows each file (address, version, date, PyPI sha256) and Python (sha256 computed here); a NO there downloads and writes nothing', what='plan')
            # the Python of the package is « 3.X.N, X at least the floor » (the ergonomist, 19 Dec 2026): the rule is on screen 1 in the four languages, and a 3.14 world goes end to end
            rule = {l: PR.M['pyrule'][i].format(n=9) for i, l in enumerate(PR.LANGS)}
            c.ok(all(w in rule['en'] for w in ('(a) its branch still receives Windows binaries from python.org', '(b) each of the 9 libraries of the wanted list has an allowed wheel', '(c) the cases of the suite have run green under that branch, wide pass included', 'This run checks two things: that the wanted version has a Windows zip on python.org, and that each library has an allowed wheel for it. It does not check that no more recent version exists, nor (c): it is yours to establish them before accepting the lock.'))
                 and all(w in rule['fr'] for w in ('(a) sa branche reçoit encore des binaires Windows de python.org', '(b) chacune des 9 bibliothèques', '(c) les cas de la suite ont tourné verts sous cette branche, passe large comprise', 'Cette lecture vérifie deux choses : que la version voulue a bien un zip Windows chez python.org, et que chaque bibliothèque a une roue admise pour elle. Elle ne vérifie pas qu’il n’existe pas de version plus récente, ni (c) : c’est à vous de les établir avant de valider le verrou.'))
                 and all(('(a)' in x and '(b)' in x and '(c)' in x and 'etc' not in x.lower().split() and '…' not in x) for x in rule.values()) and rule['en'] in en_screen, '',
                 'screen 1 states the rule of the Python of the package (a)(b)(c) in the four languages, says what the run checks (a Windows zip for the wanted version, an allowed wheel per library) and what it does NOT (a more recent version, and (c)), and names everything (no « etc. »)', what='python rule screen')
            i14, u14 = world(inputs={'minor': 14})
            w14 = os.path.join(td, 'python_package14.wish')
            with open(w14, 'w', newline='') as f:
                f.write(wish_text.replace('3.12.7', '3.14.7'))
            r14 = run(u14, wish=w14)
            txt14 = open(os.path.join(r14[3], 'python_package.lock'), encoding='ascii').read() if r14[0] == 'ok' else ''
            lock14 = PL.parse(txt14) if txt14 else {}
            c.eq((r14[0], lock14.get('python_version'), 'cp314-cp314-win_amd64' in txt14, 'cp312' in txt14, r14[4]), ('ok', '3.14.7', True, False, True),
                 'a wanted list for Python 3.14 goes end to end: the lock says 3.14.7, its wheels are those of the 3.14 branch, none of 3.12', what='3.14 end to end')
            fake = lambda urls_: {'info': {'name': 'pillow', 'version': lock0['packages']['pillow']['version'], 'yanked': False},
                                  'urls': [{'packagetype': 'bdist_wheel', 'url': u, 'digests': {'sha256': 'a' * 64}, 'size': 1000, 'upload_time_iso_8601': '2026-11-01T10:00:00.123456Z', 'yanked': False} for u in urls_]}
            w12 = lock0['packages']['pillow']['url']
            w14u = w12.replace('cp312-cp312-win_amd64', 'cp314-cp314-win_amd64')
            picked = {}
            for label, urls_, minor in (('12 from a 12 wheel', [w12], 12), ('14 from a 12 wheel', [w12], 14), ('14 from both', [w12, w14u], 14), ('12 from both', [w14u, w12], 12), ('14 from 14 and abi3 of 11', [w14u, w14u.replace('cp314-cp314', 'cp311-abi3')], 14),
                                         ('14 from abi3 of 11 only', [w14u.replace('cp314-cp314', 'cp311-abi3')], 14)):
                try:
                    picked[label] = PR.pick(fake(urls_), 'pillow', lock0['packages']['pillow']['version'], NOW, minor)['file'].split('-')[2:4]
                except PR.RelockRefused as exc:
                    picked[label] = exc.code
            c.eq(picked, {'12 from a 12 wheel': ['cp312', 'cp312'], '14 from a 12 wheel': 'tag', '14 from both': ['cp314', 'cp314'], '12 from both': ['cp312', 'cp312'], '14 from 14 and abi3 of 11': ['cp314', 'cp314'], '14 from abi3 of 11 only': ['cp311', 'abi3']},
                 'the wheel picked is the one of the branch of the list (the wheel of another branch is refused, never taken), and abi3 only as a second choice', what='pick by branch')
            # data.11 lot 3b reopened (the ergonomist, 25 Dec 2026): the FLOORS are read in tools/requirements-optional.txt (never written in the wanted list), what a wheel bundles is READ in the wheel
            def wished(text, name):
                p = os.path.join(td, name)
                with open(p, 'w', newline='') as f:
                    f.write(text)
                return p
            no_pillow = wish_text.replace('embeds name=pillow licence=BSD-3-Clause+FTL+IJG+MIT\n', '')
            spdx = lambda line: (lambda e: e.__setitem__(slice(None), [(n, line if n.endswith('NOTICE.txt') else d) for n, d in e]))
            lock_of = lambda r: open(os.path.join(r[3], 'python_package.lock'), encoding='ascii').read()
            line_of = lambda txt, key: next(x for x in txt.split('\n') if x.startswith(key))
            lines_b = open(bounds, encoding='utf-8').read().split('\n')
            alt = wished_b = os.path.join(td, 'bounds_alt.txt')
            with open(alt, 'w', newline='') as f:
                f.write('\n'.join(x.replace('pypdf>=6.21.4', 'pypdf>=6.20.0') for x in lines_b))
            r = run(urls, floors=alt)
            txt = lock_of(r) if r[0] == 'ok' else ''
            c.eq((r[0], 'floor name=pypdf min=6.20.0' in txt, 'floor name=pillow min=13.0.0' in txt, 'floor name=cffi min=7.0.1' in txt), ('ok', True, True, True),
                 'the floor of a package the user reads comes from tools/requirements-optional.txt, that of a package only there by closure is its wanted version', what='floors read')
            missing = os.path.join(td, 'bounds_missing.txt')
            with open(missing, 'w', newline='') as f:
                f.write('\n'.join(x for x in lines_b if not x.startswith('pypdf>=')))
            r = run(urls, floors=missing)
            texts_fr = [r[1].text(l) for l in PR.LANGS] if r[0] == 'lock' else []
            c.eq((r[0], r[1].detail, r[1].name, log, r[2], all('pypdf' in t and 'requirements-optional.txt' in t for t in texts_fr), len(texts_fr)), ('lock', 'nofloor', 'pypdf', [], [], True, 4),
                 'one of the five missing from the bounds file: a refusal that names the package, in the four languages, BEFORE any question and any request', what='floor missing')
            junk = os.path.join(td, 'bounds_junk.txt')
            with open(junk, 'w', newline='') as f:
                f.write('# group: pdf\n-e evil\n')
            r = run(urls, floors=junk)
            c.eq((r[0], r[1].detail, log, r[2]), ('lock', 'floorsfile', [], []), 'a bounds file the reader refuses stops the run before any question and any request', what='floors file')
            high = os.path.join(td, 'bounds_high.txt')
            with open(high, 'w', newline='') as f:
                f.write('\n'.join(x.replace('Pillow>=13.0.0', 'Pillow>=14.0.0') for x in lines_b))
            r = run(urls, floors=high)
            t4 = [r[1].text(l) for l in PR.LANGS] if r[0] == 'lock' else []
            c.eq((r[0], r[1].detail, r[1].name, log, r[2], all('pillow' in t and '13.0.0' in t and '>=14.0.0' in t for t in t4)), ('lock', 'outofbounds', 'pillow', [], [], True),
                 'a wanted version under the minimum of the bounds file is refused BEFORE any question and request, the sentence names the package, the version and the bound (four languages)', what='below the bounds')
            under = os.path.join(td, 'bounds_under.txt')
            with open(under, 'w', newline='') as f:
                f.write('\n'.join(x.replace('Pillow>=13.0.0', 'Pillow>=1.0.0,<13') for x in lines_b))
            r = run(urls, floors=under)
            c.eq((r[0], r[1].detail, [r[1].text(l).count('>=1.0.0,<13') for l in PR.LANGS]), ('lock', 'outofbounds', [1, 1, 1, 1]), 'a wanted version at the maximum (excluded) of the bounds file is refused too: the launcher would call it too recent', what='above the bounds')
            fine = os.path.join(td, 'bounds_fine.txt')
            with open(fine, 'w', newline='') as f:
                f.write('\n'.join(x.replace('Pillow>=13.0.0', 'Pillow>=13.0.0,<14') for x in lines_b))
            r = run(urls, floors=fine)
            c.eq(r[0], 'ok', 'a version inside [minimum, maximum) goes through', what='inside the bounds')
            # what a wheel bundles: read in the wheel
            iA, uA = world(inputs={'wheel_kw': {'pillow': {'edit': spdx(b'SPDX-License-Identifier: FTL AND IJG AND MIT\n')}}})
            r = run(uA, wish=wished(no_pillow, 'a.wish'))
            txt = lock_of(r) if r[0] == 'ok' else ''
            screen = '\n'.join(outputs)
            diff = open(os.path.join(r[3], 'python_package.diff'), encoding='utf-8').read() if r[0] == 'ok' else ''
            c.eq((r[0], 'embeds=FTL+IJG+MIT ' in line_of(txt, 'pkg name=pillow ') if txt else None, 'pillow: licence HPND (read from the wheel); bundles FTL+IJG+MIT (read from the wheel).' in screen,
                  'cryptography: licence Apache-2.0+BSD-3-Clause (read from the wheel); bundles Apache-2.0 (written by you).' in screen, 'python 3.12.7: licence PSF-2.0 (written by you: the Python zip does not announce it).' in screen,
                  'embeds FTL+IJG+MIT (read from the wheel), floor 13.0.0' in diff, 'embeds Apache-2.0 (written by you in the wanted list), floor 90.2.1' in diff or 'written by you in the wanted list' in diff),
                 ('ok', True, True, True, True, True, True), 'a wheel whose text announces its licences needs no line from the user: the lock gets what the wheel says, and the screen and the diff say, library by library, what was read in the wheel and what was written by the user', what='read')
            c.ok('licence texts read: 2 (LICENSE.txt, NOTICE.txt)' in screen and 'Only the licence texts of the dist-info are read: a text kept elsewhere in the wheel is not seen.' in screen
                 and 'licence texts read 2: LICENSE.txt, NOTICE.txt' in diff and 'only the licence texts of the dist-info are read' in diff, '', 'the screen and the diff say, library by library, how many licence texts were read and their names, and that a text kept elsewhere in the wheel is not seen', what='texts read')
            r = run(uA, wish=wish_path)
            texts_c = [r[1].text(l) for l in PR.LANGS] if r[0] == 'wheel' else []
            c.eq((r[0], r[1].detail, os.path.exists(r[3]), r[4], len(texts_c), all('BSD-3-Clause+FTL+IJG+MIT' in t and 'FTL+IJG+MIT' in t for t in texts_c)), ('wheel', 'embeds-contradicts', False, True, 4, True),
                 'a value written by hand that contradicts what the wheel announces is refused, the sentence says both (four languages), nothing written, temporary files removed', what='contradiction')
            r = run(urls, wish=wished(no_pillow, 'c.wish'))
            texts_c = [r[1].text(l) for l in PR.LANGS] if r[0] == 'wheel' else []
            c.eq((r[0], r[1].detail, os.path.exists(r[3]), r[4], len(r[2]), all('embeds name=pillow licence=A+B' in t and 'LICENSE.txt' in t and 'NOTICE.txt' in t for t in texts_c), len(texts_c)),
                 ('wheel', 'embeds-unread', False, True, 2, True, 4), 'texts that say nothing and no line in the list: refused « to read by hand », the sentence names the library, the files and the line to add (four languages); never « - » accepted when the wheel carries a second text', what='unread')
            r = run(urls, wish=wished(wish_text.replace('embeds name=pypdfium2', 'embeds name=pypdf licence=MIT\nembeds name=pypdfium2'), 'd.wish'))
            c.eq((r[0], r[1].detail, r[1].name), ('wheel', 'embeds-contradicts', 'pypdf'), 'a line « embeds » for a wheel that carries one text only (it bundles nothing) is a contradiction', what='one text')
            for label, line in (('outside', b'SPDX-License-Identifier: GPL-3.0-only\n'), ('exception', b'SPDX-License-Identifier: MIT WITH LLVM-exception\n'), ('mixed', b'SPDX-License-Identifier: MIT AND AGPL-3.0-only\n')):
                iE, uE = world(inputs={'wheel_kw': {'pillow': {'edit': spdx(line)}}})
                r = run(uE, wish=wish_path)
                c.eq((label, r[0], r[1].detail), (label, 'wheel', 'licence'), 'a bundled text that announces a licence outside the closed list (or an exception) refuses the wheel, as for its own licence', what='outside ' + label)
            iF, uF = world(inputs={'wheel_kw': {'pillow': {'edit': lambda e: e.__setitem__(slice(None), [x for x in e if not x[0].endswith('NOTICE.txt')] + [('pillow-13.0.0.dist-info/licenses/FTL.txt', b'licence text\n')])}}})
            r = run(uF, wish=wished(no_pillow, 'f.wish'))
            c.eq((r[0], 'embeds=FTL ' in line_of(lock_of(r), 'pkg name=pillow ') if r[0] == 'ok' else None), ('ok', True), 'a text named by its licence (FTL.txt, the REUSE convention) announces it', what='file name token')
            judge = PW.judge_embeds
            L1, N1, F1 = {'LICENSE': ()}, {'LICENSE': (), 'NOTICE': ()}, {'LICENSE': (), 'FTL.txt': ('FTL',)}
            T = lambda declared, texts, hand=(): (lambda: judge(declared, texts, hand))
            table = {'one text, nothing': (T(('MIT',), L1), ((), 'read')), 'one text, hand': (T(('MIT',), L1, ('MIT',)), 'contradicts'),
                     'two silent': (T(('MIT',), N1), 'unread'), 'two silent, hand': (T(('MIT',), N1, ('MIT', 'Zlib')), (('MIT', 'Zlib'), 'hand')),
                     'one silent, one announced': (T(('MIT',), F1), (('FTL',), 'read')), 'announced and the same by hand': (T(('MIT',), F1, ('FTL',)), (('FTL',), 'read')),
                     'announced and more by hand': (T(('MIT',), F1, ('FTL', 'Zlib')), 'contradicts'), 'declared only': (T(('Apache-2.0',), {'LICENSE': (), 'Apache-2.0.txt': ('Apache-2.0',)}), 'unread'),
                     'three, two silent, announced not in hand': (T(('MIT',), {'LICENSE': (), 'a': (), 'FTL.txt': ('FTL',)}, ('Zlib',)), 'contradicts'),
                     'three, two silent, hand holds the announced': (T(('MIT',), {'LICENSE': (), 'a': (), 'FTL.txt': ('FTL',)}, ('FTL', 'Zlib')), (('FTL', 'Zlib'), 'hand'))}
            got = {}
            for label, (fn, want) in table.items():
                try:
                    got[label] = fn() == want
                except PW.EmbedsRefused as exc:
                    got[label] = exc.code == want
            own = {'LICENSE': ('BSD-3-Clause',), 'LICENSES/MIT.txt': ('MIT',), 'THIRD_PARTY/LICENSE-zlib': ()}
            try:
                judge(('BSD-3-Clause',), own)
                got['silent third-party text next to an identified own text'] = False
            except PW.EmbedsRefused as exc:
                got['silent third-party text next to an identified own text'] = (exc.code, exc.files) == ('unread', ('LICENSE-zlib',))
            got['same without the silent text'] = judge(('BSD-3-Clause',), {k: v for k, v in own.items() if v}) == (('MIT',), 'read')
            c.eq(got, {k: True for k in list(table) + ['silent third-party text next to an identified own text', 'same without the silent text']}, 'the rule of what a wheel bundles: its texts announce it, a value by hand only completes what no text says and never contradicts one, a lone text bundles nothing, « - » is never accepted next to a second text', what='judge_embeds')
            # the whole run
            old_lock = PL.canonical(lock0).replace('version=6.21.4', 'version=6.21.3')
            stale = os.path.join(td, 'stale')
            os.makedirs(stale)
            open(os.path.join(stale, 'old.txt'), 'w').write('a file left by an earlier run')
            r = run(urls, repo=old_lock, outdir=stale)
            res = r[1]
            cand = open(res['lock'], 'rb').read().decode('ascii') if r[0] == 'ok' else ''
            diff = open(res['diff'], encoding='utf-8').read() if r[0] == 'ok' else ''
            c.eq((r[0], cand == PL.canonical(inp['lock']), PL.parse(cand)['fingerprint'] == inp['lock']['fingerprint'] if cand else None, sorted(os.listdir(r[3])), r[4]),
                 ('ok', True, True, ['python_package.diff', 'python_package.lock'], True), 'with two yes the candidate lock is EXACTLY the canonical lock of what was downloaded (read back by the strict analyser), alone with its diff in the output folder, and no temporary folder is left', what='whole run')
            c.eq(('--- tools/python_package.lock' in diff, '+++ candidate' in diff, '-pkg name=pypdf version=6.21.3' in diff, '+pkg name=pypdf version=6.21.4' in diff, 'sha256 PyPI == computed here' in diff, 'Authenticode' in diff,
                  'not verified' in diff, 'sigstore' in diff),
                 (True,) * 8, 'the diff is a readable text: the unified diff of the repository lock to the candidate, what was checked for each file, Authenticode, and that the sigstore / GPG signature was NOT verified', what='diff')
            c.eq(len(log), len(wanted) + len(lock0['packages']) + 1, 'only the announced requests were made: one read and one file per package, the size and the file of Python', what='requests')
            c.eq(('Authenticode: valid signature of the Python Software Foundation for 4 of 4 files' in diff, 'python312.zip' in diff, 'LICENSE.txt' in diff, 'Check it by hand before accepting the first lock' in diff),
                 (True,) * 4, 'the report says « N files of M », and names what Authenticode does NOT cover (the standard library zip, the texts), and that the sigstore / GPG check is the maker\'s, by hand, before the first lock', what='coverage')
            done_text = [o for o in outputs if o.startswith('Done.')][0]
            c.ok(not re.search(r'[A-Za-z]:\\', done_text) and 'python_package.lock' in done_text and 'tools\\python_package.lock' in done_text, '', 'the end gives paths relative to the suite, never an absolute path of the machine', what='relative paths')
            # refusals: a cause and what to do, nothing written, nothing left
            refused = {}

            def expect(label, code, mutate=None, inputs=None, signer=None, up='2026-11-01T10:00:00.123456Z', detail=None, name=None, date=None):
                _i, u = world(inputs=inputs, up=up, mutate=mutate)
                r = run(u, signer=signer)
                bad = r[0] != code or r[4] is not True or os.path.exists(os.path.join(r[3], 'python_package.lock')) or (detail is not None and (r[1].detail if r[0] != 'ok' else '') != detail) or (name is not None and r[1].name != name)
                if r[0] == 'ok':
                    bad = True
                elif date is not None and r[1].date != date:
                    bad = True
                if bad:
                    refused[label] = (r[0], r[4], getattr(r[1], 'detail', None))
            pj = PR.json_url('pypdf', '6.21.4')
            purl = lock0['packages']['pypdf']['url']

            def edit_json(fn):
                def mutate(urls, inp):
                    kind, doc = urls[pj]
                    fn(doc)
                return mutate
            expect('yanked file', 'yanked', mutate=edit_json(lambda d: d['urls'][0].update(yanked=True)), name='pypdf')
            expect('yanked release', 'yanked', mutate=edit_json(lambda d: d['info'].update(yanked=True)), name='pypdf')
            expect('yanked flag missing', 'yanked', mutate=edit_json(lambda d: d['urls'][0].pop('yanked')), name='pypdf')
            expect('3 days old', 'fresh', up='2026-12-16T12:00:01Z', date='2026-12-23')
            expect('7 days less one second', 'fresh', up='2026-12-12T12:00:01Z')
            expect('future', 'fresh', up='2026-12-20T00:00:00Z')
            expect('sha256 differs from PyPI', 'digest', mutate=edit_json(lambda d: d['urls'][0]['digests'].update(sha256='0' * 64)), name='pypdf')
            expect('size differs from PyPI', 'size', mutate=edit_json(lambda d: d['urls'][0].update(size=d['urls'][0]['size'] + 1)), name='pypdf')
            expect('size absurd', 'size', mutate=edit_json(lambda d: d['urls'][0].update(size=10 ** 12)), name='pypdf')
            expect('sdist only', 'tag', mutate=edit_json(lambda d: d['urls'][0].update(packagetype='sdist')), name='pypdf')
            expect('tag outside the list', 'tag', mutate=edit_json(lambda d: d['urls'][0].update(url=d['urls'][0]['url'].replace('py3-none-any', 'py3-none-manylinux1_x86_64'))), name='pypdf')
            expect('another host', 'tag', mutate=edit_json(lambda d: d['urls'][0].update(url=d['urls'][0]['url'].replace('files.pythonhosted.org', 'evil.example'))), name='pypdf')
            expect('another project', 'json', mutate=edit_json(lambda d: d['info'].update(name='requests')), name='pypdf')
            expect('another version', 'json', mutate=edit_json(lambda d: d['info'].update(version='9.9.9')), name='pypdf')
            expect('not a list', 'json', mutate=edit_json(lambda d: d.update(urls={})), name='pypdf')
            expect('bad digest text', 'json', mutate=edit_json(lambda d: d['urls'][0]['digests'].update(sha256='ZZ')), name='pypdf')
            expect('bad date', 'json', mutate=edit_json(lambda d: d['urls'][0].update(upload_time_iso_8601='yesterday')), name='pypdf')
            expect('garbage', 'json', mutate=lambda u, i: u.__setitem__(pj, ('json', b'{not json')), name='pypdf')
            expect('too big', 'json', mutate=lambda u, i: u.__setitem__(pj, ('json', b'{"info": "' + b'x' * (PR.MAX_JSON + 10) + b'"}')), name='pypdf')
            expect('404', 'status', mutate=lambda u, i: u.__setitem__(pj, ('status', 404)))
            expect('redirect status', 'status', mutate=lambda u, i: u.__setitem__(pj, ('status', 302)))
            expect('python size missing', 'status', name='python', mutate=lambda u, i: u.__setitem__(PR.python_url('3.12.7'), ('status', 404)))
            expect('wheel file differs', 'digest', mutate=lambda u, i: u.__setitem__(purl, ('bytes', open(i['files']['pypdf'], 'rb').read()[:-1] + b'!')), name='pypdf')
            expect('wheel fails 404', 'fetch', mutate=lambda u, i: u.__setitem__(purl, ('status', 404)), detail='status')
            expect('hostile wheel (.pth)', 'wheel', inputs={'wheel_kw': {'pypdf': {'extra': [('pypdf/evil.pth', b'import os')]}}}, detail='forbidden', name='pypdf')
            expect('hostile wheel (CON)', 'wheel', inputs={'wheel_kw': {'pypdf': {'extra': [('pypdf/CON.py', b'x')]}}}, detail='entry', name='pypdf')
            expect('licence outside the list', 'lock', inputs={'wheel_kw': {'pypdf': {'expression': 'GPL-3.0-only'}}})
            expect('python not signed by the PSF', 'signature', signer=lambda p: ('Valid', 'CN=Someone, O=Someone Else, C=US'))
            expect('python signature not valid', 'signature', signer=lambda p: ('HashMismatch', 'O=Python Software Foundation'), detail='HashMismatch:python.exe')
            expect('no signature', 'signature', signer=lambda p: ('NotSigned', ''), detail='NotSigned:python.exe')
            expect('a .pyd not signed', 'signature', inputs={'python_edit': lambda e: e.append(('_ctypes.pyd', b'MZ fake'))}, signer=lambda p: ('NotSigned', '') if p.endswith('4.pyd') else GOOD(p), detail='NotSigned:_ctypes.pyd')
            expect('a .pyd signed by someone else', 'signature', inputs={'python_edit': lambda e: e.append(('_ssl.pyd', b'MZ fake'))}, signer=lambda p: ('Valid', 'O=Someone Else') if p.endswith('4.pyd') else GOOD(p), detail='Valid:_ssl.pyd')
            expect('the runtime signed by the PSF only', 'signature', signer=lambda p: ('Valid', PSF), detail='Valid:vcruntime140.dll')
            expect('python.exe signed by Microsoft', 'signature', signer=lambda p: ('Valid', MS) if p.endswith('0.exe') else GOOD(p), detail='Valid:python.exe')
            expect('a subject that quotes the organisation', 'signature', signer=lambda p: ('Valid', 'CN="x, O=Python Software Foundation", O=Evil, C=US') if p.endswith('1.exe') else GOOD(p), detail='Valid:pythonw.exe')
            expect('signer on another system', 'signature', signer=lambda p: ('NotSupported', ''))
            expect('python without its dll', 'signature', inputs={'python_edit': lambda e: e.__setitem__(slice(None), [x for x in e if x[0] != 'python312.dll'])}, detail='missing')
            c.eq(refused, {}, 'each refusal is a closed code with its name, leaves NOTHING in the output folder and no temporary folder, and the signature of python.exe, pythonw.exe and the DLL is required from the Python Software Foundation', what='refusals')
            # the PSF signer is asked for the THREE files
            asked_files = []
            _i, u = world()
            run(u, signer=lambda p: asked_files.append(os.path.basename(p)) or GOOD(p))
            c.eq(sorted(asked_files), ['0.exe', '1.exe', '2.dll', '3.dll'], 'the signer is asked for EVERY .exe, .dll and .pyd of the archive, not three files', what='signer files')
            c.eq((PR.subject_elements('CN="x, O=Python Software Foundation", O=Evil, C=US'), PR.subject_elements('CN=a\\, O=Python Software Foundation, O=Evil'), 'O=Python Software Foundation' in PR.subject_elements(PSF)),
                 (['CN="x, O=Python Software Foundation"', 'O=Evil', 'C=US'], ['CN=a\\, O=Python Software Foundation', 'O=Evil'], True), 'the subject of a certificate is read with its quotes and its escapes: a CN that contains « , O=Python Software Foundation » is not an organisation', what='subject')
            # (ii) the delay restarts AFTER the second yes: a maker who reads the plan for an hour loses nothing
            clock_now = [0]
            _i, u2 = world()
            r = run(u2, clock=lambda: clock_now[0], on_second=lambda: clock_now.__setitem__(0, 10 ** 6))
            c.eq(r[0], 'ok', 'the total delay restarts after the second yes (a long reading of the plan does not lose the download)', what='clock')
            # (iii) the free disk space is checked before the first file
            keep_du = shutil.disk_usage
            shutil.disk_usage = lambda p: shutil._ntuple_diskusage(10, 5, 5)
            try:
                _i, u3 = world()
                r = run(u3)
            finally:
                shutil.disk_usage = keep_du
            c.eq((r[0], r[1].detail, [x for x in log if x in {p['url'] for p in lock0['packages'].values()}], r[4]), ('fetch', 'disk', [], True), 'not enough free disk space refuses BEFORE the first file, with its cause', what='disk')
            # a lock whose dependency is missing from the wish is refused by the analyser (cause: closure)
            bad_wish = os.path.join(td, 'nodep.wish')
            with open(bad_wish, 'w', newline='') as f:
                f.write(''.join(l + '\n' for l in wish_text.split('\n')[:-1] if 'name=pycparser ' not in l))
            r = run(urls, wish=bad_wish)
            c.eq((r[0], r[1].detail.split(':')[0] if r[0] == 'lock' else None, r[4]), ('lock', 'closure', True), 'a dependency that is not in the wanted list is refused by the analyser (the lock must be closed), with its cause', what='closure')
            t4 = [r[1].text(l) for l in PR.LANGS] if r[0] == 'lock' else []
            c.eq((r[1].name, r[1].info.get('by'), all('pycparser' in t and 'cffi' in t for t in t4), len(t4)), ('pycparser', 'cffi', True, 4),
                 'the refusal names the missing package, the wheel that needs it and the bound that wheel asks (four languages): the tool chooses nothing for the maker, the sentence says where the bound is', what='closure names')
            # every refusal says its cause AND what to do, in four languages
            texts = {}
            for code in PR.REASONS:
                for lang in PR.LANGS:
                    t = PR.RelockRefused(code, 'pypdf', '6.21.4', 'forbidden', line=7, date='2026-12-08').text(lang)
                    texts[(code, lang)] = t
            for (code, sub), _row in PR.SUB.items():
                for lang in PR.LANGS:
                    texts[(code + '/' + sub, lang)] = PR.RelockRefused(code, 'pypdf', '6.21.4', sub + ':' + sub, line=7).text(lang)
            weak = [k for k, t in texts.items() if len(t) < 40 or '{' in t or '}' in t or not t.rstrip().endswith(('.', ')'))]
            c.eq((weak, len(texts), sorted(PR.FAIL) == sorted(PR.REASONS)), ([], (len(PR.REASONS) + len(PR.SUB)) * 4, True), 'each code, and each sub-code of wish, lock and wheel, has its sentence in fr, en, de and es, complete (cause AND what to do), never a bare refusal', what='four languages')
            for code in ('wish', 'lock', 'wheel'):
                subs = [s for (k, s) in PR.SUB if k == code]
                for lang in PR.LANGS:
                    got = [texts[(code + '/' + s, lang)] for s in subs]
                    if len(set(got)) != len(got):
                        c.ok(False, '', f'the sub-codes of {code} in {lang} must each have their own sentence', what='sub sentences')
            c.ok(all('7' in texts[('wish/name', l)] for l in PR.LANGS) and all('2026-12-08' in texts[('fresh', l)] for l in PR.LANGS), '', 'a refusal of the wanted list gives the LINE, and « fresh » gives the date from which the version is acceptable', what='line and date')
            c.ok(all(w in texts[('digest', l)].lower() for l, w in zip(PR.LANGS, ('relecture de sécurité', 'security review', 'sicherheitsprüfung', 'revisión de seguridad'))), '', 'a sha256 that differs asks to report it to the security review, in four languages', what='digest report')
            # the sub-codes the other modules can really give are all covered
            import pkg_wheel as _W
            c.eq(sorted(set(_W.REASONS) - {s for (k, s) in PR.SUB if k == 'wheel'}), [], 'every closed code of the wheel judgement has its own sentence', what='wheel codes')
            c.ok(all('pypdf' in texts[(k, l)] for k in ('yanked', 'fresh', 'digest', 'wheel', 'tag') for l in PR.LANGS) and all('7' in texts[('fresh', l)] for l in PR.LANGS), '', 'the refusals of a version name it, and « fresh » says the number of days', what='names')
            # each screen exists in the four languages
            r = run(urls, answers=('', ), lang='de')
            c.ok('noch nichts' in '\n'.join(outputs) and PR.SEVEN_DAYS in '\n'.join(outputs), '', 'the first screen in German, the 7-day reason still AS IS (in French, said so)', what='german')
    finally:
        socket.socket, socket.create_connection, subprocess.Popen = real
    c.eq(nets, [], 'no socket and no process was used by the case', what='no network')
    src = (ROOT / 'tools' / 'pkg_relock.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    top = sorted({n.names[0].name.split('.')[0] for n in tree.body if isinstance(n, ast.Import)})
    c.eq(top, ['argparse', 'datetime', 'difflib', 'optional_libs', 'os', 'pkg_fetch', 'pkg_lock', 'pkg_plan', 'pkg_wheel', 'python_floor', 're', 'safe_json', 'shutil', 'stat', 'subprocess', 'sys', 'tempfile', 'zip_guard', 'zipfile'], 'standard library only, and the modules of the chain', what='imports')
    users = sorted(f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'subprocess' and n.attr in ('run', 'Popen', 'call', 'check_output'))
    c.eq(users, ['powershell_signer'], 'the only process is PowerShell for the Authenticode check, in ONE function, on a file made by this module', what='one process')
    c.ok('os.environ' not in src and 'getenv' not in src and '--yes' not in src.replace("Aucune autre option : jamais de --yes", '') and 'shell=True' not in src, '', 'no environment variable, no shell, no option that skips a question', what='no skip')
    keep = sys.stdin
    try:
        for flag in ('--yes', '-y', '--force', '--no-input', '--assume-yes'):
            try:
                PR.main([flag])
                got = 'accepted'
            except SystemExit as stop:
                got = stop.code
            if got != 2:
                c.ok(False, '', f'{flag} must exit with 2 (got {got})', what='flags')
    finally:
        sys.stdin = keep
    pd = (ROOT / 'tools' / 'publish_dist.py').read_text(encoding='utf-8').split('TOOLS = (', 1)[1].split(').split()', 1)[0]
    c.ok(re.search(r'\bpkg_relock\.py\b', pd) is None and 'pkg_relock' not in (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8'), '', 'NOT in the delivery list of tools/ (a tool that starts PowerShell has nothing to do on the pilots\' machines) and not wired', what='delivery')
    if os.name == 'nt':      # the REAL signer, on a file signed by the system: a fake signer never sees an error of the command
        notepad = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'notepad.exe')
        if os.path.isfile(notepad):
            with tempfile.TemporaryDirectory() as odd:
                copy = os.path.join(odd, "o'brien dir")
                os.makedirs(copy)
                shutil_copy = importlib.import_module('shutil').copyfile
                shutil_copy(notepad, os.path.join(copy, "n'o te.exe"))
                got = [PR.powershell_signer(notepad), PR.powershell_signer(os.path.join(copy, "n'o te.exe"))]
            c.eq([(g[0], 'O=Microsoft Corporation' in PR.subject_elements(g[1])) for g in got], [('Valid', True)] * 2, 'the REAL signer, on notepad.exe and on a copy under a path with an apostrophe and spaces: « Valid » and Microsoft Corporation', what='real signer')
            c.ok(os.path.isabs(PR._powershell_path()) and PR._powershell_path().lower().endswith('powershell.exe'), '', 'PowerShell is called by its ABSOLUTE path (the system folder), not by its name', what='absolute powershell')



@case('K1939', 'installer_bibliotheques ends without an alert when only the OPTIONAL group is missing (the OCR refused at its question or not offered on this Python: one neutral line, no « !! ATTENTION !! », code 0), keeps the alert when the PDF group fails, says before the first question what is downloaded and from where, tells the OCR question it is not needed to see the charts, and has a double-clickable twin for the Mac that keeps the questions',
      'K', tags=('launcher', 'delivery'),
      rule='the ergonomist (18 Dec 2026, installation tutorial of alpha 7): a reader who answers o to the PDF reading and Enter to the OCR read « ATTENTION » under « prêt » and the exit code was 1; the o/N question stays (Sécurisation, 16 Nov 2026: it is the consent)')
def k1939(c):
    import importlib
    import os
    import shutil
    import subprocess
    sys.path.insert(0, str(ROOT / 'tools'))
    IL = importlib.import_module('install_libs')
    ok = {'pypdf': '6.21.4', 'pdfplumber': '0.11.10', 'Pillow': '13.0.0', 'pdfminer.six': '20260107', 'pypdfium2': '5.15.2', 'rapidocr-onnxruntime': None}
    pdf_missing = dict(ok, pypdf=None, pdfplumber=None, Pillow=None, **{'pdfminer.six': None, 'pypdfium2': None})

    def play(lang, answers, version, versions, rc_pip=0):
        """answers: what is typed at each question, in order; versions: what is read before, then after. Returns (code, lines, the lines already said at each question)."""
        out, seq, asked, typed = [], iter(versions), [], iter(answers)
        play.ran = []      # the number of lines already said when pip is started

        def ask(q):
            asked.append((q, list(out)))
            return next(typed, '')

        def run(cmd, **kw):
            play.ran.append(len(out))
            return subprocess.CompletedProcess(cmd, rc_pip)
        code = IL.main(['--lang', lang], run=run, ask=ask, out=out.append, have_of=lambda names: next(seq), admin=False, version=version, managed=False)
        return code, out, asked
    word = {'fr': 'non installé, à votre demande', 'en': 'not installed, at your request', 'de': 'auf Ihren Wunsch nicht installiert', 'es': 'no instalado, a petición suya'}
    say = {'fr': 'Il manque des bibliothèques Python pour lire les cartes PDF (VAC, procédures).', 'en': 'Python libraries needed to read the PDF charts (VAC, procedures) are missing.', 'de': 'Zum Lesen der PDF-Karten (VAC, Verfahren) fehlen Python-Bibliotheken.',
           'es': 'Faltan bibliotecas de Python para leer las cartas PDF (VAC, procedimientos).'}
    ask_line = {'fr': 'Les installer maintenant ? [O/n]   (d : détails) ', 'en': 'Install them now? [Y/n]   (d: details) ', 'de': 'Jetzt installieren? [J/n]   (d: Details) ', 'es': '¿Instalarlas ahora? [S/n]   (d: detalles) '}
    skip = {'fr': 'appuyez simplement sur Entrée', 'en': 'just press Enter', 'de': 'drücken Sie einfach die Eingabetaste', 'es': 'pulse simplemente Intro'}
    for lang in IL.LANGS:
        yes = IL.YES[lang][0]
        # PDF ready, OCR refused with Enter: one neutral line, nothing in a banner, code 0
        code, out, asked = play(lang, [yes, ''], (3, 12, 8), [pdf_missing, ok])
        c.eq([code, IL.BAR in out, any('!! ' in l for l in out), sum(word[lang] in l and 'OCR' in l for l in out)], [0, False, False, 1], f'{lang}: the PDF installed, the OCR left: code 0, no banner, one neutral line', what=f'declined {lang}')
        # the PDF group takes the SHORT form (31 Dec 2026, SOG-0997; Sécurisation accepted 2ba92f0cd2 and 44e827ec7c): one sentence, then the question alone, « O » the default, the detail behind « d »; the OCR question after its note
        first, second = asked[0][1], asked[1][1]
        c.eq([asked[0][0], sum(say[lang] in l for l in first), any('pypi.org/simple' in l or 'pypdf' in l for l in first)], [ask_line[lang], 1, False],
             f'{lang}: before the first question ONE sentence says what is missing and what for, the question is alone on its line with « d » for the details, and neither the packages nor the source are in the way', what=f'short form {lang}')
        c.ok(any('pypi.org/simple' in l for l in second) and any('pypdf' in l for l in second) and play.ran and any('pypi.org/simple' in l for l in out[:play.ran[0]]) and any('pypdf' in l for l in out[:play.ran[0]]), out[-6:],
             f'{lang}: the consent is informed all the same: after the answer, BEFORE pip is started, the packages and where they come from are said', what=f'source {lang}')
        code2, out2, asked2 = play(lang, ['d', yes, ''], (3, 12, 8), [pdf_missing, ok])
        c.eq([code2, [q for q, _ in asked2[:2]] == [ask_line[lang]] * 2, any('pypi.org/simple' in l for l in asked2[1][1]), any('pypdf' in l for l in asked2[1][1]), any('pypdf' in l for l in asked2[0][1])], [0, True, True, True, False],
             f'{lang}: « d » shows the packages and where they come from, then the SAME question is asked again (before « d » they were not said)', what=f'details {lang}')
        c.ok(any(skip[lang] in l for l in second) and not any(skip[lang] in l for l in first), second[-4:], f'{lang}: the OCR question is preceded by « not needed to see the charts: Enter »', what=f'note {lang}')
    # an OCR that is ALREADY installed and up to date is « prêt », never « not installed, at your request » (Sécurisation, 18 Dec 2026: the text must not contradict the state)
    both = dict(ok, **{'rapidocr-onnxruntime': '1.2.3'})
    for lang in IL.LANGS:
        code, out, asked = play(lang, [IL.YES[lang][0]], (3, 12, 8), [both, both])
        ready = {'fr': 'Groupe « OCR des constructeurs de poste (lourd) » : prêt.', 'en': 'Group “OCR for the workstation builders (heavy)”: ready.', 'de': 'Gruppe „OCR für die Rechner-Builder (schwer)“: bereit.', 'es': 'Grupo «OCR de los constructores del equipo (pesado)»: listo.'}[lang]
        c.eq([code, IL.BAR in out, ready in out, any(word[lang] in l and 'OCR' in l for l in out), len(asked)], [0, False, True, False, 0], f'{lang}: PDF and OCR already there: both « ready », code 0, no question, never « not installed, at your request »', what=f'already ready {lang}')
    # Python 3.14: the OCR is not offered: no banner, code 0, and never « ready » for it
    code, out, _ = play('fr', ['o'], (3, 14, 7), [pdf_missing, ok])
    c.eq([code, IL.BAR in out, any('OCR' in l and 'prêt.' in l and 'pas prêt' not in l for l in out), any('non offert avec ce Python' in l for l in out)], [0, False, False, True], 'not offered on this Python: a line, no banner, code 0, never « prêt »', what='not offered')
    # the PDF group refused at its question: the alert stays and the code is 1
    code, out, _ = play('fr', ['n', ''], (3, 12, 8), [pdf_missing, pdf_missing])
    c.eq([code, IL.BAR in out, any('PAS PRÊT' in l and 'lecture des PDF' in l for l in out)], [1, True, True], 'the PDF group refused: the alert stays, code 1', what='pdf refused')
    # pip fails on the PDF group: the alert stays, code 1
    code, out, _ = play('fr', ['o', ''], (3, 12, 8), [pdf_missing, pdf_missing], rc_pip=1)
    c.eq([code, IL.BAR in out], [1, True], 'pip failing on the PDF group: the alert stays, code 1', what='pip failed')
    # the OCR asked for and failed: the alert stays, code 1
    code, out, _ = play('fr', ['o', 'o'], (3, 12, 8), [dict(pdf_missing, **{'rapidocr-onnxruntime': None}), dict(ok)], rc_pip=1)
    c.eq([code, IL.BAR in out], [1, True], 'the OCR asked for and pip failing: the alert stays, code 1', what='ocr failed')
    # a library under the security floor stays in the banner, even when the OCR is simply left
    code, out, _ = play('fr', ['n', ''], (3, 12, 8), [dict(ok, pypdfium2='5.14.0'), dict(ok, pypdfium2='5.14.0')])
    c.eq([code, any('SOUS le minimum' in l for l in out), out[-1] == IL.BAR], [1, True, True], 'under the floor: the banner stays at the foot', what='floor')
    # the end says how to restart on the Mac
    c.ok(any('lancer.command' in l for l in play('fr', ['o', ''], (3, 12, 8), [pdf_missing, ok])[1]), '', 'the last sentence names lancer.command for the Mac', what='restart')
    # the Mac twin
    raw = (ROOT / 'installer_bibliotheques.command').read_bytes()
    pd = importlib.import_module('publish_dist')
    mode = subprocess.run(['git', 'ls-files', '-s', 'installer_bibliotheques.command'], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=60).stdout.split()[:1]
    c.eq([pd.listed('installer_bibliotheques.command', pd.named_tools()), mode, b'\r' in raw, raw.startswith(b'#!/bin/sh\n')], [True, ['100755'], False, True], 'listed for the archive, executable in git, LF, shebang', what='twin file')
    body = raw.decode('utf-8')
    code_lines = [l for l in body.splitlines() if l.strip() and not l.lstrip().startswith('#')]
    c.ok('sh ./installer_bibliotheques.sh "$@"' in code_lines and not any(w in body.replace('« o/N »', '') for w in ('--yes', 'yes |', '< /dev/null', 'echo o', 'printf o')), code_lines, 'it hands over to installer_bibliotheques.sh and answers nothing: the questions stay', what='keeps the question')
    bash = None
    if os.name == 'nt':
        git = shutil.which('git')
        cands = [up / d / 'bash.exe' for up in Path(git).resolve().parents for d in ('usr/bin', 'bin')] if git else []
        bash = next((str(q) for q in cands if q.exists()), None)
    else:
        bash = shutil.which('sh')
    if not bash:
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / 'suite folder'
        root.mkdir()
        (root / 'installer_bibliotheques.command').write_bytes(raw)
        (root / 'installer_bibliotheques.sh').write_text('#!/bin/sh\necho "ran in $(basename "$PWD") with: $*"\nexit 3\n', encoding='utf-8', newline='\n')
        other = Path(td) / 'elsewhere'
        other.mkdir()
        p = subprocess.run([bash, str(root / 'installer_bibliotheques.command'), '--dry-run'], cwd=str(other), input='\n', capture_output=True, text=True, encoding='utf-8', timeout=60)
        c.eq([p.returncode, p.stdout.splitlines()[0], 'Press Enter' in p.stdout], [3, 'ran in suite folder with: --dry-run', True], 'from another folder it runs the script in its own folder, waits for Enter, and gives back its exit code', what='run')


@case('K1938', 'A Mac user starts the suite by a double-click: lancer.command is in the delivery list, executable in git (the archive keeps the bit), LF, and does what `sh lancer.sh` does — from any folder, with the same arguments',
      'K', tags=('launcher', 'delivery'),
      rule='the ergonomist (18 Dec 2026, installation tutorial of alpha 7): no more Terminal, cd and `sh lancer.sh` on the Mac path; a .command file opens in Terminal by a double-click')
def k1938(c):
    import importlib
    import os
    import shutil
    import subprocess
    sys.path.insert(0, str(ROOT / 'tools'))
    pd = importlib.import_module('publish_dist')
    named = pd.named_tools()
    raw = (ROOT / 'lancer.command').read_bytes()
    c.eq([pd.listed('lancer.command', named), pd.forbidden('lancer.command')], [True, False], 'the archive carries it (white list), nothing forbids it', what='listed')
    c.eq([b'\r' in raw, raw.startswith(b'#!/bin/sh\n')], [False, True], 'LF only and a shebang: a CRLF would break it on the Mac', what='bytes')
    ls = subprocess.run(['git', 'ls-files', '-s', 'lancer.command'], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=60).stdout.split()
    c.eq(ls[:1], ['100755'], 'executable in git: publish_dist writes the mode into the zip, a double-click needs it', what='exec bit')
    c.ok(b'exec sh ./lancer.sh "$@"' in raw and b'cd "$(dirname "$0")"' in raw, raw[:400], 'it moves to its own folder, then hands every argument to lancer.sh (the launcher is not written twice)', what='delegates')
    bash = None
    if os.name == 'nt':
        git = shutil.which('git')
        cands = [up / d / 'bash.exe' for up in Path(git).resolve().parents for d in ('usr/bin', 'bin')] if git else []
        bash = next((str(q) for q in cands if q.exists()), None)
    else:
        bash = shutil.which('sh')
    if not bash:
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / 'suite folder'                                       # a space in the path, as « Mon dossier » on a Mac
        root.mkdir()
        (root / 'lancer.command').write_bytes(raw)
        (root / 'lancer.sh').write_text('#!/bin/sh\necho "ran in $(basename "$PWD") with: $*"\n', encoding='utf-8', newline='\n')
        other = Path(td) / 'elsewhere'
        other.mkdir()
        p = subprocess.run([bash, str(root / 'lancer.command'), '--no-browser', '--lan'], cwd=str(other), capture_output=True, text=True, encoding='utf-8', timeout=60)
        c.eq([p.returncode, p.stdout.strip()], [0, 'ran in suite folder with: --no-browser --lan'], 'started from another folder: it runs lancer.sh in its own folder, with its arguments', what='run')


@case('K1937', 'The root of the suite is no more a place where a package is looked for: a root of more than 400 entries gives no « dossier trop plein » alert, and a package left at the root is not taken (data/local/upload and Downloads still are)',
      'K', tags=('launcher', 'procedure-readers'),
      rule='the ergonomist (18 Dec 2026, from the user: an alert about a folder of the suite, « ce sont des dossiers auto »): an alert about a folder the user does not fill, with no gesture possible, is refused; `launch.downloads_dirs` no more lists ROOT')
def k1937(c):
    import importlib
    import os
    sys.path.insert(0, str(ROOT / 'tools'))
    L, F, N = importlib.import_module('launch'), importlib.import_module('eaip_fr_package'), importlib.import_module('nosim_dirs')
    saved_env = {k: os.environ.get(k) for k in ('USERPROFILE', 'HOME')}
    old = (L.ROOT, L.DATA, N._on, N._profile, sys.modules.get('winreg'))

    class _NoRegistry:      # the real registry is never read by a case: no Downloads of the workstation
        HKEY_CURRENT_USER = 0

        @staticmethod
        def OpenKey(*a, **k):
            raise OSError('closed')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        suite, data, home = (os.path.join(td, x) for x in ('suite', 'data', 'home'))
        upload = os.path.join(data, 'local', 'upload')
        for d in (suite, upload, home):
            os.makedirs(d)
        for n in range(450):
            os.makedirs(os.path.join(suite, f'work{n:03d}'))      # more than 400 entries that can be a package: the look would cut the root
        menu = os.path.join(suite, 'AIRAC-2026-12-18', 'html', 'eAIP')      # a package LEFT at the root
        os.makedirs(menu)
        Path(menu, 'FR-menu-fr-FR.html').write_text('<html></html>', encoding='utf-8')
        try:
            os.environ.update({'USERPROFILE': home, 'HOME': home})
            sys.modules['winreg'] = _NoRegistry
            L.ROOT, L.DATA, N._on, N._profile = suite, data, False, ''
            F.forget_cut()
            F._SEEN.clear()
            dirs = L.downloads_dirs()
            found = F.candidates(dirs)
            c.eq((dirs, [x['name'] for x in found], F.crowded()), ([upload], [], []), 'the root is not a place: no package taken from it, and no « trop plein » alert for it', what='root')
            menu2 = os.path.join(upload, 'AIRAC-2026-12-18', 'html', 'eAIP')      # counter-proof: the same package in data/local/upload IS taken
            os.makedirs(menu2)
            Path(menu2, 'FR-menu-fr-FR.html').write_text('<html></html>', encoding='utf-8')
            F._SEEN.clear()
            c.eq([x['name'] for x in F.candidates(L.downloads_dirs())], ['AIRAC-2026-12-18'], 'the same package in data/local/upload is taken', what='upload')
        finally:
            L.ROOT, L.DATA, N._on, N._profile = old[:4]
            F.forget_cut()
            F._SEEN.clear()
            if old[4] is None:
                sys.modules.pop('winreg', None)
            else:
                sys.modules['winreg'] = old[4]
            for k, v in saved_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


@case('K1906', 'SOG-0953: vfr/build accepts ICAO codes (`icaos`): only those aerodromes are compiled and published, the terrains already published are KEPT (never removed), a code with no chart in the cache is not built, and nothing is asked of the compiler for the others',
      'K', tags=('procedure-readers',), rule='SOG-0953 (the user: « on a dit qu\'on pouvait le faire un par un. J\'ai cliqué sur une VAC, proxifiée, c\'est donc la même chose. il faut que ce soit la même chose »): the points of ONE aerodrome are built from its chart, as « Construire » builds them all')
def k1902(c):
    import importlib
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    V, RJ, core = importlib.import_module('regen.vfr'), importlib.import_module('regen_jobs'), importlib.import_module('vfr_core')
    kept = core.compile_corpus, RJ.commit_outputs
    cycle, older = '2026-11-26', '2026-10-29'
    asked = []

    def compiled_of(folder, *a, **k):
        only = k.get('only')
        asked.append(None if only is None else sorted(only))
        ads = [{'icao': p.stem[5:], 'points': [{'code': 'N', 'coordinates': [-0.7, 44.8], 'role': 'reporting_point'}], 'routes': [], 'source': {'file': p.name, 'sha256': 'x', 'airac': k.get('source_airac')}}
               for p in sorted(Path(folder).glob('AD-2.*.pdf')) if only is None or p.stem[5:] in only]
        return {'schemaVersion': '2.0', 'generatedAt': '2026-12-18T10:00:00+00:00', 'sourceAirac': k.get('source_airac'), 'errors': [], 'summary': {}, 'aerodromes': ads}
    core.compile_corpus = compiled_of
    RJ.commit_outputs = lambda *a, **k: {'commit': 'abc1234'}
    try:
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / 'data'
            base = data / 'sia' / 'base' / 'fr' / cycle
            base.mkdir(parents=True)
            wanted = ['LFAA', 'LFAB', 'LFAC', 'LFAD']      # invented aerodromes
            (base / 'aerodromes.json').write_text(json.dumps({'data': [{'icao': k} for k in wanted]}), encoding='utf-8')
            vdir = data / 'sia' / 'vfr'
            vdir.mkdir(parents=True)
            for k in ('LFAA', 'LFAB'):      # published before, at an older cycle
                (vdir / f'{k}.json').write_text(json.dumps({'ad': k, 'source': {'file': f'AD-2.{k}.pdf', 'cycle': older}}), encoding='utf-8')
            (vdir / 'index.json').write_text(json.dumps({'schema': 2, 'aerodromes': [{'ad': k, 'points': 1, 'routes': 0, 'notes': 0, 'unmatched': 0, 'analysis': None, 'cycle': older} for k in ('LFAA', 'LFAB')]}), encoding='utf-8')
            cache = Path(V.cache_dir(str(data), cycle))
            cache.mkdir(parents=True)
            for k in ('LFAA', 'LFAB', 'LFAC'):      # LFAD: its chart is not on this workstation
                (cache / f'AD-2.{k}.pdf').write_bytes(b'%PDF-1.4 invented')
            ctx = {'data': str(data), 'secrets': None, 'git_cmd': None, 'git_env': dict}
            checked = V.check_build({'cycle': cycle, 'icaos': ['LFAC', 'LFAD', 'LFAC']})
            c.eq(checked, {'cycle': cycle, 'icaos': ['LFAC', 'LFAD']}, 'the check keeps the codes, sorted, once each', what='check')
            c.eq(V.check_build({'cycle': cycle, 'icaos': ['lfac']}), None, 'a code that is not one: refused, nothing guessed', what='check bad')
            c.eq(V.check_build({'cycle': cycle}), {'cycle': cycle}, 'no code: the build of the whole cache, as before', what='check whole')
            r = V.build(RJ.Job('vfr', 'build', {}), checked, ctx)
            idx = json.loads((vdir / 'index.json').read_text(encoding='utf-8'))
            c.eq((r['ok'], asked, r.get('complete')), (True, [['LFAC']], False), 'built for the code that has a chart (LFAD has none here: not even asked), never « complete »', what='build')
            c.eq(sorted(e['ad'] for e in idx['aerodromes']), ['LFAA', 'LFAB', 'LFAC'], 'the terrains published before are kept, LFAC is new, LFAD (no chart here) is not built', what='index')
            c.ok((vdir / 'LFAC.json').is_file() and (vdir / 'LFAA.json').is_file() and not (vdir / 'LFAD.json').exists(), sorted(p.name for p in vdir.iterdir()), 'the files of the set')
            r = V.build(RJ.Job('vfr', 'build', {}), {'cycle': cycle, 'icaos': ['LFAD']}, ctx)
            c.eq((r['ok'], r.get('reason')), (False, 'no-cache'), 'a code whose chart is not in the cache: nothing to build', what='no chart')
            # the compiler itself: `only` keeps the files of those aerodromes, nothing else is even read
            read = []

            def prefetch(paths):
                read.extend(sorted(Path(p).name for p in paths))
                return {p: [{'pdfPage': 1, 'text': ''}] for p in paths}
            got = kept[0](cache, None, None, source_airac=cycle, prefetch=prefetch, only={'LFAC'})
            seen = sorted({a['icao'] for a in got.get('aerodromes', [])} | {e.get('icao') for e in got.get('errors', [])})
            c.eq((read, seen), (['AD-2.LFAC.pdf'], ['LFAC']), 'compile_corpus with `only`: one chart read, one aerodrome out', what='compiler only')
    finally:
        core.compile_corpus, RJ.commit_outputs = kept


def _vfr_world(td, build=None, author_ok=True, **kw):
    """The jobs of the launcher with a fake chart reading (ends at once), the REAL check of vfr/build, and a fake build (`build(job, a, ctx)`): the cache of the current cycle in an invented tree; a simulated clock, the resume not started by itself."""
    import importlib
    J, _ = _imports()
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    V = importlib.import_module('regen.vfr')
    J._HELPERS.clear()
    clk, runs = [0.0], []
    data = Path(td) / 'data'
    cycle = V.cycle_in_force()
    (data / 'sia' / 'vfr').mkdir(parents=True)
    Path(V.cache_dir(str(data), cycle)).mkdir(parents=True)

    def charts(job, a, ctx):
        return {'ok': True}

    def vbuild(job, a, ctx):
        runs.append(list(a['icaos']))
        return build(job, a, ctx) if build else {'ok': True}
    ck = lambda a: {} if a == {} else {'kept': True} if a == {'kept': True} else None
    registry = {('base', 'charts-build'): (charts, ck), ('vfr', 'build'): (vbuild, V.check_build), **_gesture_verbs()}
    jobs = J.Jobs(registry, ctx={'data': str(data), 'secrets': str(data)}, clock=lambda: clk[0], auto_resume=False, yield_wait_s=kw.pop('yield_wait_s', 3), shield_wait_s=kw.pop('shield_wait_s', 6), **kw)
    return J, V, jobs, clk, runs, data, cycle


def _put_cards(V, data, cycle, names):
    for n in names:
        (Path(V.cache_dir(str(data), cycle)) / n).write_bytes(b'%PDF-1.4 invented')


def _read_ended(jobs, author='TST'):
    """A chart reading (the click of a VAC starts it) that ends: the launcher then looks for the aerodromes whose VFR points are to build."""
    r = jobs.start('base', 'charts-build', {'kept': True}, author=author)
    (jobs.reads.get(r.get('job')) or jobs.cur).thread.join(5)      # the read of ONE chart runs in the fast channel (tools/regen_fast.py), a job of the reads, whose thread also ends with the follow-up
    return r


@case('K1907', 'SOG-0953: the arrival of a VAC (the end of the chart reading a click starts, or of a download) queues ONE background vfr/build { cycle, icaos } (ALL the aerodromes that arrived, the module\'s own ICAO only: one job and one commit per arrival) for the aerodromes whose points are not built at the cycle; it starts alone, chains the next batch, and a terrain that fails to compile is skipped until its PDF changes (nothing loops, the others are built); no known trigram: nothing',
      'K', static=True, tags=('launcher',),
      rule='SOG-0953 (the user: « il faut que ce soit la même chose » for a VAC opened by a click and one downloaded in bulk; Sécurisation (A) starvation, (D) the module\'s ICAO): red before: nothing built the points of a terrain whose VAC arrived')
def k1907(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        def build(job, a, ctx):
            if 'LFAA' in a['icaos']:      # one unreadable chart
                return {'ok': False, 'reason': 'failed', 'failed': [{'item': 'LFAA', 'error': 'unreadable'}]}
            for k in a['icaos']:
                (data / 'sia' / 'vfr' / f'{k}.json').write_text(json.dumps({'ad': k, 'source': {'cycle': cycle}}), encoding='utf-8')
            return {'ok': True}
        J, V, jobs, clk, runs, data, cycle = _vfr_world(td, build)
        codes = ['LFAA'] + [f'LFB{x}' for x in 'ABCDEFGHIJKLMNOPQRSTUVWXY']      # 26 charts, the first one broken
        _put_cards(V, data, cycle, [f'AD-2.{k}.pdf' for k in codes] + ['AD-2.EGLL.pdf', 'AD-2.LFA.pdf', 'AD-2.LFXY.txt', 'notes.pdf'])      # a foreign code, short names, wrong suffix
        _read_ended(jobs, author='')
        c.eq(jobs.queue, [], 'no trigram known (nobody has made a gesture): nothing is queued', what='no author')
        _read_ended(jobs)
        c.eq([(e['key'], e['args']['cycle'], e['args']['icaos'], e['author'], e['why']) for e in jobs.queue], [(('vfr', 'build'), cycle, codes, 'TST', 'vac-arrived')],
             'one entry: ALL the aerodromes that arrived (the foreign code and the odd names are not in it), for the author of the gesture', what='queued')
        JV = __import__('jobs_view')
        q = JV._queued(jobs, jobs.queue[0], clk[0])
        c.eq((q['why'], q['n'], JV._counted('vac-arrived', 5, {'icaos': 'x'}), JV._counted('vac-arrived', 5, None), JV._counted('downloaded', 7, {}), JV._counted('other', 7, {'icaos': ['LFAA']})),
             ('vac-arrived', 26, {'n': 0}, {'n': 0}, {'n': 7}, {}), 'the list of the launcher says the cause with the number of aerodromes of the request, taken from its arguments (never a field the page sets)', what='view')
        _read_ended(jobs)
        c.eq(len(jobs.queue), 1, 'another arrival while the entry waits: still ONE entry', what='merged')
        for i in range(8):      # it starts alone, then once more for what remains
            clk[0] += 10
            new = jobs.resume_tick()
            if not new:
                break
            jobs.cur.thread.join(5)
        c.eq((runs[0], [len(r) for r in runs], jobs.queue), (codes, [26, 25], []),
             'the first job carries the broken chart and fails; the chain goes on with the 25 others in ONE job and ends with an empty queue', what='chain')
        c.eq(sorted(runs[1]), sorted(codes[1:]), 'the 25 others were built, each once; the broken one is not asked again', what='built')
        c.eq(sum('LFAA' in r for r in runs), 1, 'the broken chart is asked once', what='skip')
        (Path(V.cache_dir(str(data), cycle)) / 'AD-2.LFAA.pdf').write_bytes(b'%PDF-1.4 a new copy of the chart')
        _read_ended(jobs)
        c.eq([(e['args']['icaos']) for e in jobs.queue], [['LFAA']], 'its PDF has changed: it arrives again', what='changed')
        jobs.queue.clear()
        for k in ('LFAA',):
            (data / 'sia' / 'vfr' / f'{k}.json').write_text(json.dumps({'ad': k, 'source': {'cycle': cycle}}), encoding='utf-8')
        _read_ended(jobs)
        c.eq(jobs.queue, [], 'everything is built at the cycle: nothing is queued', what='done')


@case('K1908', 'SOG-0953: vfr/build runs `auto` only with `icaos` (800 at most) — never the whole cache without a gesture, even if the page asks — and it GIVES WAY: a gesture, or a route computation, started during it is accepted (never « busy »), the build ends ceded and is queued again; it never runs next to a route computation',
      'K', static=True, tags=('launcher',),
      rule='SOG-0953 (Sécurisation (B) and (C); the user of 16 Dec: « il ne peut JAMAIS refuser une action individuelle »): vfr/build writes sia/vfr/, so it is not in BACKGROUND')
def k1908(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        def build(job, a, ctx):
            while not job.cancelled():
                time.sleep(0.005)
            return {'ok': False, 'reason': 'cancelled'}
        J, V, jobs, clk, runs, data, cycle = _vfr_world(td, build)
        k = ('vfr', 'build')
        c.eq((J.auto_allowed(k, {'cycle': cycle}), J.auto_allowed(k, {'cycle': cycle, 'icaos': ['LFAA']}), J.auto_allowed(k, {'cycle': cycle, 'icaos': []}),
              J.auto_allowed(k, {'cycle': cycle, 'icaos': ['LFAA'] * 800}), J.auto_allowed(k, {'cycle': cycle, 'icaos': ['LFAA'] * 801}), k in J.AUTO_OK, k in J.BACKGROUND),
             (False, True, False, True, False, True, False), 'auto_allowed: with icaos (1 to 800, what the check accepts) only; in AUTO_OK, NOT in BACKGROUND', what='lists')
        c.eq(V.check_build({'cycle': cycle, 'icaos': ['LFAA', 'LFAA']}), {'cycle': cycle, 'icaos': ['LFAA']}, 'the check', what='check')
        jobs.start('vfr', 'build', {'cycle': cycle}, author='TST', page_auto=True)
        whole = jobs.cur
        c.eq((whole.auto, whole.resumable), (False, False), 'the page asks `auto` for the whole cache: an ordinary job, not ceded', what='whole')
        g = jobs.start('gesture', 'run', {}, author='TST')
        c.eq((g.get('ok'), g.get('status'), g.get('reason')), (False, 409, 'busy'), 'a gesture during it is refused as before (it is no automatic job)', what='whole busy')
        jobs.cancel(whole.id)
        whole.thread.join(5)
        r = jobs.start('vfr', 'build', {'cycle': cycle, 'icaos': ['LFAA']}, author='TST', page_auto=True)
        job = jobs.cur
        c.eq((r.get('ok'), job.auto, job.resumable), (True, True, True), 'with icaos the page may mark it automatic', what='auto')
        r = jobs.start('route', 'compute', {}, author='TST')
        c.eq((r.get('ok'), job.data['state'], job.data.get('yielded')), (True, 'cancelled', True), 'a route computation started during it is accepted: the build gave way (it never runs next to one)', what='side')
        c.eq([(e['key'], e['args']['icaos']) for e in jobs.queue], [(('vfr', 'build'), ['LFAA'])], 'and it is queued again, with the same codes', what='requeued')
        jobs.cur.thread.join(5)
        clk[0] += 10
        jobs.start('vfr', 'build', {'cycle': cycle, 'icaos': ['LFAA']}, author='TST', page_auto=True)
        job = jobs.cur
        g = jobs.start('gesture', 'run', {}, author='TST')
        c.eq((g.get('ok'), job.data.get('yielded')), (True, True), 'a gesture started during it is accepted too', what='gesture')
        jobs.cur.thread.join(5)


@case('K1909', 'SOG-0953: the automatic vfr/build commits LOCALLY like « Construire », in the name of the author, with a message that says where it comes from (« VAC arrivée »); without a trigram it builds NOTHING (the compiler is not even asked); if the commit fails the folder sia/vfr/ is put back as it was — nothing modified is left behind',
      'K', tags=('launcher',),
      rule='SOG-0953 (the relay, 18 Dec: the same local commit, never a push, no folder left modified: a pull or a merge of the data repository would refuse modified files)')
def k1909(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    V, RJ, core = importlib.import_module('regen.vfr'), importlib.import_module('regen_jobs'), importlib.import_module('vfr_core')
    kept = core.compile_corpus, RJ.commit_outputs
    cycle, older = '2026-11-26', '2026-10-29'
    asked, commits = [], []
    result = [{'commit': 'a' * 40, 'warning': None}]

    def compiled_of(folder, *a, **k):
        asked.append(sorted(k.get('only') or []))
        ads = [{'icao': p.stem[5:], 'points': [{'code': 'N', 'coordinates': [-0.7, 44.8], 'role': 'reporting_point'}], 'routes': [], 'source': {'file': p.name, 'sha256': 'x', 'airac': k.get('source_airac')}}
               for p in sorted(Path(folder).glob('AD-2.*.pdf')) if p.stem[5:] in k['only']]
        return {'schemaVersion': '2.0', 'generatedAt': '2026-12-18T10:00:00+00:00', 'sourceAirac': k.get('source_airac'), 'errors': [], 'summary': {}, 'aerodromes': ads}
    core.compile_corpus = compiled_of
    RJ.commit_outputs = lambda ctx, author, paths, message: (commits.append((author, paths, message)), result[0])[1]
    try:
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / 'data'
            base = data / 'sia' / 'base' / 'fr' / cycle
            base.mkdir(parents=True)
            (base / 'aerodromes.json').write_text(json.dumps({'data': [{'icao': k} for k in ('LFAA', 'LFAC')]}), encoding='utf-8')
            vdir = data / 'sia' / 'vfr'
            vdir.mkdir(parents=True)
            (vdir / 'LFAA.json').write_text(json.dumps({'ad': 'LFAA', 'source': {'file': 'AD-2.LFAA.pdf', 'cycle': older}}), encoding='utf-8')
            (vdir / 'index.json').write_text(json.dumps({'schema': 2, 'aerodromes': [{'ad': 'LFAA', 'points': 1, 'routes': 0, 'notes': 0, 'unmatched': 0, 'analysis': None, 'cycle': older}]}), encoding='utf-8')
            cache = Path(V.cache_dir(str(data), cycle))
            cache.mkdir(parents=True)
            (cache / 'AD-2.LFAC.pdf').write_bytes(b'%PDF-1.4 invented')
            ctx = {'data': str(data), 'secrets': None, 'git_cmd': None, 'git_env': dict}
            args = V.check_build({'cycle': cycle, 'icaos': ['LFAC']})

            def snapshot():
                return {p.name: p.read_bytes() for p in sorted(vdir.iterdir())}
            before = snapshot()

            def run(author, auto=True):
                j = RJ.Job('vfr', 'build', {}, author=author)
                j.auto = auto
                return V.build(j, args, ctx)
            r = run('')
            c.eq((r.get('ok'), r.get('reason'), asked, commits, snapshot() == before), (False, 'no-author', [], [], True), 'no trigram: nothing is built, the compiler is not asked, nothing is committed, nothing is written', what='no author')
            result[0] = {'commit': None, 'warning': 'git commit: boom'}
            r = run('TST')
            c.eq((r.get('ok'), r.get('reason'), snapshot() == before), (False, 'commit-failed', True), 'the commit fails: sia/vfr/ is exactly as it was (the new file is gone, the index is back)', what='restored')
            result[0] = {'commit': 'b' * 40, 'warning': None}
            commits.clear()
            r = run('TST')
            c.eq((r.get('ok'), r.get('commit'), (vdir / 'LFAC.json').is_file(), len(commits)), (True, 'b' * 40, True, 1), 'the commit works: the file stays, one commit', what='committed')
            c.eq((commits[0][0], commits[0][1], commits[0][2]), ('TST', ['sia/vfr/'], f'Points VFR de LFAC (VAC arrivée), cycle {cycle} (TST)'), 'in the name of the author, only sia/vfr/, the message says where it comes from', what='message')
            snap = snapshot()
            commits.clear()
            r = run('TST', auto=False)
            c.eq((r.get('ok'), commits[0][2].startswith('Points VFR des VAC, cycle')), (True, True), 'a build asked by a gesture keeps its own message', what='gesture')
    finally:
        core.compile_corpus, RJ.commit_outputs = kept


def _stub_compile(core, asked=None, gate=None):
    """A compiler that answers one reporting point for each chart asked (no PDF is read); `gate`: the first call waits for it."""
    def compiled_of(folder, *a, **k):
        if asked is not None:
            asked.append(sorted(k.get('only') or []))
            if gate is not None and len(asked) == 1:
                gate.wait(5)
        ads = [{'icao': p.stem[5:], 'points': [{'code': 'N', 'coordinates': [-0.7, 44.8], 'role': 'reporting_point'}], 'routes': [], 'source': {'file': p.name, 'sha256': 'x', 'airac': k.get('source_airac')}}
               for p in sorted(Path(folder).glob('AD-2.*.pdf')) if p.stem[5:] in (k.get('only') or {p.stem[5:]})]
        return {'schemaVersion': '2.0', 'generatedAt': '2026-12-18T10:00:00+00:00', 'sourceAirac': k.get('source_airac'), 'errors': [], 'summary': {}, 'aerodromes': ads}
    core.compile_corpus = compiled_of


@case('K1930', 'SOG-0953: the writes of the automatic vfr/build and its commit are SHIELDED (a gesture that arrives during them waits for the end of the commit, the job is not cut, never a half-written folder read by the gesture), and when the compilation is ceded between two packs nothing is written and the resume only compiles what is left',
      'K', tags=('launcher',),
      rule='SOG-0953 (Sécurisation E: the other verbs that write and commit do it under `shielded(job)`; the relay: one job and one commit per arrival, nothing written while compiling, the job gives way between two terrains and resumes where it stood)')
def k1930(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    RJ, core = importlib.import_module('regen_jobs'), importlib.import_module('vfr_core')
    kept = core.compile_corpus, RJ.commit_outputs
    events = []
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            J, V, jobs, clk, runs, data, cycle = _vfr_world(td, None, yield_wait_s=0.3, shield_wait_s=4)
            V._COMPILED.clear()
            asked, gate = [], threading.Event()
            _stub_compile(core, asked, gate)
            _put_cards(V, data, cycle, [f'AD-2.LFC{x}.pdf' for x in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'] + ['AD-2.LFDA.pdf', 'AD-2.LFDB.pdf'])      # 28 charts: two packs of 25 and 3
            release = threading.Event()

            def slow_commit(ctx, author, paths, message):
                events.append('commit-start')
                release.wait(5)
                events.append('commit-end')
                return {'commit': 'a' * 40, 'warning': None}
            RJ.commit_outputs = slow_commit
            jobs.registry[('vfr', 'build')] = (V.build, V.check_build)
            icaos = [f'LFC{x}' for x in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'] + ['LFDA', 'LFDB']
            # (1) cession between the two packs: nothing is written, the first pack stays compiled
            r = jobs.start('vfr', 'build', {'cycle': cycle, 'icaos': icaos}, author='TST', page_auto=True)
            job = jobs.cur
            while not asked:
                time.sleep(0.005)
            got = []
            ask = threading.Thread(target=lambda: got.append(jobs.start('gesture', 'run', {}, author='TST')))      # the gesture arrives while the first pack is compiled
            ask.start()
            time.sleep(0.1)
            gate.set()
            ask.join(5)
            job.thread.join(5)
            c.eq(got[0].get('ok'), True, 'the gesture is accepted', what='gesture')
            wrote = sorted(p.name for p in (data / 'sia' / 'vfr').iterdir())
            c.eq((job.data.get('yielded'), wrote, events), (True, [], []), 'ceded between two packs: nothing written, no commit', what='ceded')
            c.ok(len(V._COMPILED) >= 1, len(V._COMPILED), 'what the first pack compiled stays in memory for the resume')
            first = len(asked)
            clk[0] += 10
            release.set()
            new = jobs.resume_tick()
            c.ok(bool(new), '', 'the request starts again alone')
            jobs.cur.thread.join(10)
            c.eq((jobs.cur.data['state'], jobs.cur.data['result'].get('ok'), len(asked) - first, sum(len(a) for a in asked[first:])), ('done', True, 1, 3), 'the resume compiles only what was left (the pack already compiled is not asked again)', what='resume')
            c.eq((sorted(p.name for p in (data / 'sia' / 'vfr').iterdir()) != [], events), (True, ['commit-start', 'commit-end']), 'ONE write and ONE commit at the end', what='one commit')
            # (2) a gesture during the write and the commit waits for their end (the shield)
            events.clear()
            release.clear()
            V._COMPILED.clear()
            clk[0] += 10
            jobs.start('vfr', 'build', {'cycle': cycle, 'icaos': ['LFDB']}, author='TST', page_auto=True)
            job = jobs.cur
            while 'commit-start' not in events:
                time.sleep(0.005)
            threading.Timer(1.0, release.set).start()
            g = jobs.start('gesture', 'run', {}, author='TST')
            events.append('gesture-started')
            job.thread.join(5)
            c.eq((g.get('ok'), events, job.data['state'], job.data['result'].get('ok')), (True, ['commit-start', 'commit-end', 'gesture-started'], 'done', True),
                 'a gesture that arrives during the commit waits for its end; the job is not cut', what='shield')
    finally:
        core.compile_corpus, RJ.commit_outputs = kept


def _series_world(td, DS, V, core, cycle, older, letters):
    """A real git repository with sia/vfr/ committed once, the cache of the cycle with one chart per letter, and the stand-in of the launcher's jobs the verb reads to know if it is the last of the series."""
    import subprocess
    _stub_compile(core)
    V._COMPILED.clear()
    series = getattr(V, '_SERIES', {'snap': {}, 'codes': set()})      # (the names of the state of the series: a build without them is judged on what it does)
    series['snap'].clear()
    series['codes'].clear()

    def git(*a):
        r = subprocess.run(DS.git_cmd('-C', str(data), *a), capture_output=True, text=True, encoding='utf-8', errors='replace', env=DS.git_env())
        return r.stdout
    data = Path(td) / 'data'
    vdir = data / 'sia' / 'vfr'
    vdir.mkdir(parents=True)
    (vdir / 'LFAA.json').write_text(json.dumps({'ad': 'LFAA', 'source': {'file': 'AD-2.LFAA.pdf', 'cycle': older}}), encoding='utf-8')
    (vdir / 'index.json').write_text(json.dumps({'schema': 2, 'aerodromes': [{'ad': 'LFAA', 'points': 1, 'routes': 0, 'notes': 0, 'unmatched': 0, 'analysis': None, 'cycle': older}]}), encoding='utf-8')
    (data / '.gitignore').write_text('local/\n')
    git('init', '-q')
    git('add', '-A')
    git('-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'initial')
    cache = Path(V.cache_dir(str(data), cycle))
    cache.mkdir(parents=True)
    for x in letters:
        (cache / f'AD-2.LFA{x}.pdf').write_bytes(b'%PDF-1.4 invented')
    ctx = {'data': str(data), 'secrets': None, 'git_cmd': DS.git_cmd, 'git_env': DS.git_env}

    class _Jobs:
        lock = threading.RLock()
        queue, cur, side, vfr_skip = [], None, None, {}
    getattr(V, '_JOBS', {})[id(ctx)] = _Jobs()
    return data, vdir, ctx, git


@case('K1935', 'SOG-0953 (the user: « un seul enregistrement groupé »; the ergonomist: twenty VAC must not make twenty commits): the automatic builds of a series write sia/vfr/ and commit NOTHING while arrivals remain; the LAST one commits ONCE, all the series, in the name of its author',
      'K', tags=('launcher',),
      rule='SOG-0953 (the user, 18 Dec 2026: « oui » to ONE grouped local record; the ergonomist: nothing is committed while the queue of arrivals is not empty; no floating note at each arrival; what is not yet recorded is said by the state that already exists, `changed` / `ahead` of the sync status)')
def k1935(c):
    import importlib
    import subprocess
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    V, RJ, core, DS = importlib.import_module('regen.vfr'), importlib.import_module('regen_jobs'), importlib.import_module('vfr_core'), importlib.import_module('data_sync')
    kept = core.compile_corpus
    cycle, older = '2026-11-26', '2026-10-29'
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, vdir, ctx, git = _series_world(td, DS, V, core, cycle, older, 'CDEF')

            def run(codes):
                j = RJ.Job('vfr', 'build', {}, author='TST')
                j.auto = True
                return V.build(j, V.check_build({'cycle': cycle, 'icaos': codes}), ctx)
            r = run(['LFAC', 'LFAD'])      # two charts remain in the cache, not built: the series goes on
            c.eq((r.get('ok'), r.get('commit'), r.get('pending')), (True, None, True), 'the first build is done and says it is not recorded yet', what='first')
            c.eq((git('rev-list', '--count', 'HEAD').strip(), sorted(p.name for p in vdir.iterdir() if p.name.startswith('LFA') and p.stem[3:] in 'CD')), ('1', ['LFAC.json', 'LFAD.json']), 'nothing is committed, the files are written', what='written')
            c.ok('sia/vfr' in git('status', '--porcelain'), git('status', '--porcelain'), 'what is not recorded yet shows in the state that already exists (git status: modified here)')
            r = run(['LFAE', 'LFAF'])      # nothing left: the last one records the whole series
            c.eq((r.get('ok'), bool(r.get('commit'))), (True, True), 'the last build commits', what='last')
            c.eq((git('rev-list', '--count', 'HEAD').strip(), git('status', '--porcelain').strip(), git('log', '-1', '--format=%s').strip()),
                 ('2', '', f'Points VFR de LFAC, LFAD, LFAE, LFAF (VAC arrivée), cycle {cycle} (TST)'), 'ONE commit for the four terrains, named by its author, the status clean', what='one commit')
            names = git('show', '--name-only', '--format=', 'HEAD')
            c.eq(all(f'sia/vfr/LFA{x}.json' in names for x in 'CDEF'), True, 'the commit holds the files of BOTH builds', what='content')
            c.eq((getattr(V, '_SERIES', {'snap': {}, 'codes': set()})['snap'], getattr(V, '_SERIES', {'snap': {}, 'codes': set()})['codes']), ({}, set()), 'the series is closed', what='closed')
    finally:
        core.compile_corpus = kept


@case('K1936', 'SOG-0953: when the commit of the LAST build of a series fails, the whole series is put back as it was (the files of the earlier builds too), on the disk AND in the index',
      'K', tags=('launcher',),
      rule='SOG-0953 (Sécurisation F, extended to the grouped record): the snapshot is the oldest one seen for each path')
def k1936(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    V, RJ, core, DS = importlib.import_module('regen.vfr'), importlib.import_module('regen_jobs'), importlib.import_module('vfr_core'), importlib.import_module('data_sync')
    kept = core.compile_corpus
    cycle, older = '2026-11-26', '2026-10-29'
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, vdir, ctx, git = _series_world(td, DS, V, core, cycle, older, 'CDEF')
            before = {p.name: p.read_bytes() for p in sorted(vdir.iterdir())}
            hook = data / '.git' / 'hooks' / 'pre-commit'
            hook.parent.mkdir(parents=True, exist_ok=True)
            hook.write_text('#!/bin/sh\nexit 1\n', encoding='utf-8')

            def run(codes):
                j = RJ.Job('vfr', 'build', {}, author='TST')
                j.auto = True
                return V.build(j, V.check_build({'cycle': cycle, 'icaos': codes}), ctx)
            r1 = run(['LFAC', 'LFAD'])
            r2 = run(['LFAE', 'LFAF'])
            c.eq((r1.get('ok'), r2.get('ok'), r2.get('reason')), (True, False, 'commit-failed'), 'the first build is done, the last one fails to commit', what='failed')
            c.eq((git('status', '--porcelain', '--', 'sia/vfr').strip(), git('diff', '--cached', '--name-only').strip(), {p.name: p.read_bytes() for p in sorted(vdir.iterdir())} == before), ('', '', True),
                 'the status is clean, the index too, the files of BOTH builds are gone, the others are as they were', what='restored')
            c.eq((getattr(V, '_SERIES', {'snap': {}, 'codes': set()})['snap'], getattr(V, '_SERIES', {'snap': {}, 'codes': set()})['codes']), ({}, set()), 'the series is closed', what='closed')
    finally:
        core.compile_corpus = kept


@case('K1934', 'SOG-0953 (Sécurisation G): the memory of the compiled terrains is bounded BEFORE the terrains to compile are counted: a request whose terrains are counted « done » never loses them in the middle (no silent partial set)',
      'K', tags=('launcher',),
      rule='SOG-0953 (Sécurisation, 18 Dec 2026: above 1 600 entries `_COMPILED.clear()` ran after `todo` was computed, the terrains counted done disappeared and the job published a partial set without a word): the result is assembled from the request\'s own copy, never read again from the shared memory')
def k1934(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    RJ, core = importlib.import_module('regen_jobs'), importlib.import_module('vfr_core')
    kept = core.compile_corpus
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            J, V, jobs, clk, runs, data, cycle = _vfr_world(td, None)
            names = [f'AD-2.LFE{x}.pdf' for x in 'ABCDEFGHIJ']
            _put_cards(V, data, cycle, names)
            icaos = [n[5:-4] for n in names]
            asked = []
            _stub_compile(core, asked)
            V._COMPILED.clear()
            # the memory already holds the request's first four terrains (a ceded run), and is FULL of other ones: over the bound
            for k in icaos[:4]:
                V._COMPILED[(cycle, k)] = (V.file_stamp(str(data), cycle, k), {'icao': k, 'points': [], 'routes': [], 'source': {'file': f'AD-2.{k}.pdf'}})
            for n in range(2 * V.ARRIVALS_MAX + 5):
                V._COMPILED[('2000-01-01', f'ZZ{n}')] = (None, {'icao': f'ZZ{n}'})
            class _Job:
                cancelled = staticmethod(lambda: False)
                step = staticmethod(lambda *a, **k: None)
            job = _Job()
            got = V._compile_arrival(job, core, V.cache_dir(str(data), cycle), {}, cycle, set(icaos), False, str(data))
            c.eq(sorted(a['icao'] for a in got['aerodromes']), sorted(icaos), 'all ten terrains are in the result, the four that were « done » too', what='complete')
            c.eq(sum(len(a) for a in asked), 10, 'the memory was over its bound: it was emptied first, so the ten are compiled again (nothing lost, nothing counted done and dropped)', what='asked')
    finally:
        core.compile_corpus = kept


@case('K1931', 'SOG-0953: when the automatic vfr/build cannot commit, sia/vfr/ is put back as it was ON THE DISK AND IN THE INDEX (a `git add` that worked is undone): `git status` is clean, the files the build created are gone; the commit that works says where it comes from',
      'K', tags=('launcher',),
      rule='SOG-0953 (Sécurisation F: a commit that fails after a successful `git add` left the files staged: a synchronisation or a merge of the data repository could be refused)')
def k1931(c):
    import importlib
    import subprocess
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    V, RJ, core, DS = importlib.import_module('regen.vfr'), importlib.import_module('regen_jobs'), importlib.import_module('vfr_core'), importlib.import_module('data_sync')
    kept = core.compile_corpus
    cycle, older = '2026-11-26', '2026-10-29'
    _stub_compile(core)
    V._COMPILED.clear()

    def git(cwd, *a):
        r = subprocess.run(DS.git_cmd('-C', str(cwd), *a), capture_output=True, text=True, encoding='utf-8', errors='replace', env=DS.git_env())
        return r.stdout
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            vdir = data / 'sia' / 'vfr'
            vdir.mkdir(parents=True)
            (vdir / 'LFAA.json').write_text(json.dumps({'ad': 'LFAA', 'source': {'file': 'AD-2.LFAA.pdf', 'cycle': older}}), encoding='utf-8')
            (vdir / 'index.json').write_text(json.dumps({'schema': 2, 'aerodromes': [{'ad': 'LFAA', 'points': 1, 'routes': 0, 'notes': 0, 'unmatched': 0, 'analysis': None, 'cycle': older}]}), encoding='utf-8')
            (data / '.gitignore').write_text('local/\n')
            git(data, 'init', '-q')
            git(data, 'add', '-A')
            git(data, '-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'initial')
            cache = Path(V.cache_dir(str(data), cycle))
            cache.mkdir(parents=True)
            (cache / 'AD-2.LFAC.pdf').write_bytes(b'%PDF-1.4 invented')
            hook = data / '.git' / 'hooks' / 'pre-commit'
            hook.parent.mkdir(parents=True, exist_ok=True)
            hook.write_text('#!/bin/sh\nexit 1\n', encoding='utf-8')      # the commit fails AFTER `git add` worked
            ctx = {'data': str(data), 'secrets': None, 'git_cmd': DS.git_cmd, 'git_env': DS.git_env}
            args = V.check_build({'cycle': cycle, 'icaos': ['LFAC']})
            before = {p.name: p.read_bytes() for p in sorted(vdir.iterdir())}

            def run():
                j = RJ.Job('vfr', 'build', {}, author='TST')
                j.auto = True
                return V.build(j, args, ctx)
            r = run()
            c.eq((r.get('ok'), r.get('reason')), (False, 'commit-failed'), 'the commit fails', what='failed')
            c.eq(git(data, 'status', '--porcelain', '--', 'sia/vfr').strip(), '', 'git status is clean: the disk AND the index are as before', what='status')
            c.eq(({p.name: p.read_bytes() for p in sorted(vdir.iterdir())} == before, git(data, 'diff', '--cached', '--name-only').strip()), (True, ''), 'the files the build created are gone, the others are as they were, nothing is staged', what='restored')
            hook.unlink()
            r = run()
            c.eq((r.get('ok'), bool(r.get('commit')), git(data, 'status', '--porcelain').strip(), git(data, 'log', '-1', '--format=%s').strip()),
                 (True, True, '', f'Points VFR de LFAC (VAC arrivée), cycle {cycle} (TST)'), 'with the hook gone it commits, in the name of the author, and the status stays clean', what='committed')
    finally:
        core.compile_corpus = kept



@case('K1999', 'The guard of the launcher never releases a job whose thread has not started yet: the thread is made and started outside the lock, after the job '
      'is visible; a sweep in between saw « gone » (a thread not alive) and released a read at 0 s of silence, its answer lost and the page asking again; '
      'a thread that ran and is no longer there while its job still « runs » is still « gone »', 'K', static=True, tags=('launcher', 'regen'),
      rule='Measured on 18 Dec (the sheet of LFRS on the Map, six reads posted together): base/charts circuits ended « cancelled », result '
           '{ reason: released, why: silent, silent: 0 }, cut_by guard, and was posted again; Security SOG-0432: a read never keeps its place for ever')
def k1999(c):
    import threading
    J, _ = _imports()
    jobs = J.Jobs({}, ctx={}, auto_resume=False)
    waiting = J.Job('base', 'charts', {'action': 'circuits'})
    waiting.thread = threading.Thread(target=lambda: None, daemon=True)      # made, not started: the instant between the two lines of start_read
    with jobs.lock:
        jobs.reads[waiting.id] = waiting
        procs = jobs._sweep()
    c.eq((jobs.vitals(waiting)['alive'], waiting.released, waiting.data['state'], procs), ('alive', False, 'running', []),
         'a job whose thread is not started yet is alive, and the sweep leaves it', what='not started')
    gone = J.Job('base', 'charts', {'action': 'page'})
    gone.thread = threading.Thread(target=lambda: setattr(gone, 'ran', True), daemon=True)      # it ran, ended, and its job was never closed
    gone.thread.start(); gone.thread.join()
    with jobs.lock:
        jobs.reads[gone.id] = gone
        jobs._sweep()
    c.eq((jobs.vitals(gone)['alive'] if not gone.released else 'gone', gone.released, gone.data['result']), ('gone', True, {'ok': False, 'reason': 'released', 'silent': 0, 'why': 'silent'}),
         'a thread that ran and is no longer there while its job runs: still « gone », released by the guard', what='gone')
    done = []
    reg = {('t', 'read'): (lambda job, a, ctx: done.append(job.ran) or {'ok': True}, lambda a: a)}
    real = J.Jobs(reg, ctx={}, auto_resume=False)
    t = J.Job('t', 'read', {})
    t.thread = threading.Thread(target=real._run_read, args=(t, reg[('t', 'read')][0], {}), daemon=True)
    t.thread.start(); t.thread.join()
    c.eq((done, t.data['state']), ([True], 'done'), 'the thread of a read says it ran before its function', what='ran')


@case('K2023', "the launcher prints no tutorial line at start (no address of the V2 help with a hard-coded language, no « hors ligne » line), and the delivery list carries the pages of the update tutorial (docs/tutorial/update.<lang>.md and .html, four languages) next to the installation ones, so that help.9 is delivered",
      'K', tags=('launcher', 'delivery'), static=True,
      rule="the ergonomist (19 Dec 2026, from the user's words): the launcher has no tutorial line, neither at an ordinary start nor at a first one, and no detection of a first start is made; publish_dist ALLOW did not carry docs/tutorial/update.* (a hole of delivery: help.9 was not delivered)")
def k1989(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        pd = importlib.import_module('publish_dist')
    finally:
        sys.path.pop(0)
    lack = [f'docs/tutorial/update.{lang}.{ext}' for lang in ('fr', 'en', 'de', 'es') for ext in ('md', 'html') if not pd.listed(f'docs/tutorial/update.{lang}.{ext}', set())]
    c.eq(lack, [], 'every page of the update tutorial (four languages, .md and .html) is in the delivery list', what='update delivered')
    c.ok(pd.listed('docs/tutorial/installation.fr.md', set()) and not pd.listed('docs/tutorial/update.fr.md.bak', set()), '', 'the list still carries the installation pages and nothing that merely resembles the new ones', what='neighbours')
    src = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    old = [w for w in ('aide.html?doc=tutorial', 'Tutoriel d’installation', 'docs/tutorial/installation') if w in src]
    c.eq(old, [], 'the launcher prints no tutorial line (no V2 help address, no « hors ligne » line)', what='no tutorial line')


@case('K2040', "data.11 lot 4, the assembly of the package survives a file or a folder that an antivirus still holds for a moment (tools/pkg_build.py): the rename of the finished folder and the reopening of the files just extracted are tried again on a PermissionError only (5 tries, 0.2 s apart), a rename that fails twice then passes builds the package, one that always fails is refused as « io » after the 5 tries with nothing left, any other error is not tried again, and the refusal keeps the NAME of the system error (EACCES, ENOENT…) in `.cause`, never on the screen",
      'K', tags=('launcher', 'delivery'), static=True,
      rule="the ergonomist (19 Dec 2026): K1986 went ERROR « paquet refusé : io » once in the parallel pass of Essais (assemble, the original OSError lost); the TEMP was on C:, the repository on E:; the bounded delay has its reason written beside it (the time an antivirus needs to release a file just written); the name of the error stays internal")
def k2040(c):
    import errno
    import importlib
    import os
    import types
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        PB = importlib.import_module('pkg_build')
        PL = importlib.import_module('pkg_lock')
    finally:
        sys.path.pop(0)
    c.eq((PB.SETTLE_TRIES, PB.SETTLE_PAUSE), (5, 0.2), 'five tries, 0.2 s apart', what='bounds')
    pause = PB.SETTLE_PAUSE
    PB.SETTLE_PAUSE = 0
    real_os = PB.os
    try:
        def run(fail, how=PermissionError, code=errno.EACCES):
            """assemble() with a rename that fails `fail` times (None: always) before it works; (result or refusal, number of failures INJECTED, what is left in the parent). Only the injected failures are counted: under load the real rename can fail by itself once (an antivirus), and the retry then makes one more call that is not ours to count."""
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                src, parent = os.path.join(td, 'src'), os.path.join(td, 'suite')
                os.makedirs(src)
                os.makedirs(parent)
                inp = _pkg_build_inputs(src)
                injected = []

                def rename(a, b):
                    if fail is None or len(injected) < fail:
                        injected.append(1)
                        raise how(code, 'busy')
                    real_os.rename(a, b)
                shim = types.SimpleNamespace(**{k: getattr(real_os, k) for k in dir(real_os)})
                shim.rename = rename
                PB.os = shim
                try:
                    try:
                        r = PB.assemble(inp['lock'], inp['files'], parent)
                        out = ('built', os.path.isdir(r['folder']))
                    except PB.BuildRefused as exc:
                        out = (exc.code, exc.cause, str(exc))
                finally:
                    PB.os = real_os
                return out, len(injected), sorted(os.listdir(parent))
        out, calls, left = run(2)
        c.eq((out, calls, len(left)), (('built', True), 2, 1), 'a rename that fails twice with PermissionError then passes builds the package (the final folder only)', what='twice')
        out, calls, left = run(None)
        c.eq((out[:2], out[2], calls, left), (('io', 'EACCES'), 'paquet refuse : io', 5, []), 'a rename that always fails: « io » after the 5 tries, the cause is the NAME of the error, the message says no more, nothing is left', what='always')
        out, calls, left = run(None, FileNotFoundError, errno.ENOENT)
        c.eq((out[:2], calls, left), (('io', 'ENOENT'), 1, []), 'any other OSError is not tried again (one call) and keeps its name', what='other')
        # the reopening of a file just extracted: a read that fails twice then passes
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            src, parent = os.path.join(td, 'src'), os.path.join(td, 'suite')
            os.makedirs(src)
            os.makedirs(parent)
            inp = _pkg_build_inputs(src)
            real_read, seen = PB._read_head, []

            def flaky(path, limit):
                seen.append(1)
                if len(seen) <= 2:
                    raise PermissionError(errno.EACCES, 'busy')
                return real_read(path, limit)
            PB._read_head = flaky
            try:
                r = PB.assemble(inp['lock'], inp['files'], parent)
            finally:
                PB._read_head = real_read
            c.ok(os.path.isdir(r['folder']) and len(seen) >= 3, seen, 'a file just extracted that cannot be reopened twice is reopened the third time', what='reopen')
    finally:
        PB.os = real_os
        PB.SETTLE_PAUSE = pause


@case('K2042', "the delivery list carries the images of the manuals (frame/help/manual/img/<id>.<lang>.png, tools/publish_dist.py) and nothing else of that folder: a PNG of manual/img enters the archive, the manifest frame/help/manual/shots.json, the taker frame/help/tutorial/capture.py, a file that merely resembles an image and a PNG in a sub-folder do not, and the images of the tutorial are still carried",
      'K', tags=('delivery', 'help'), static=True,
      rule="the ergonomist (19 Dec 2026, Frame f2f35508c8): the images of the manual are in frame/help/manual/img/; ALLOW covered frame/help/tutorial/img/*.png only, so an archive carried a manual quoting an image it did not hold; shots.json and capture.py stay out of the package")
def k2042(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        pd = importlib.import_module('publish_dist')
    finally:
        sys.path.pop(0)
    shots = [f'frame/help/manual/img/fuel-quote.{lang}.png' for lang in ('fr', 'en', 'de', 'es')]
    c.eq([p for p in shots if not pd.listed(p, set())], [], 'a PNG of frame/help/manual/img/ is in the delivery list (four languages)', what='manual image enters')
    out = ['frame/help/manual/shots.json', 'frame/help/tutorial/capture.py', 'frame/help/manual/capture.py', 'frame/help/manual/img/shots.json',
           'frame/help/manual/img/fuel-quote.fr.png.bak', 'frame/help/manual/img/sub/fuel-quote.fr.png', 'frame/help/manual/fuel-quote.fr.png']
    c.eq([p for p in out if pd.listed(p, set())], [], 'the manifest, the taker, another file of that folder, a sub-folder image and an image outside img/ stay out of the package', what='the rest stays out')
    c.ok(pd.listed('frame/help/tutorial/img/join-airline-1.fr.png', set()), '', 'the images of the tutorial are still carried', what='tutorial images')


@case('K2043', "the delivery never carries a Git LFS pointer in place of an image (tools/publish_dist.py): a pointer is replaced by the object of the local store when its hash is right, is « absent » (None, so no archive is written) when the object is missing or its content does not match the hash, and the final reread of the package (check_package) refuses a pointer that is still there, for an image of a manual and for one of the tutorial, while a real file and a text that merely starts like one pass",
      'K', tags=('delivery', 'help'), static=True,
      rule="Security (19 Dec 2026): the PNG of the repository are Git LFS pointers of 130 bytes; build() replaced them, but nothing checked the finished package, and no case played either half")
def k2043(c):
    import hashlib
    import importlib
    import os
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        pd = importlib.import_module('publish_dist')
    finally:
        sys.path.pop(0)
    real = b'\x89PNG\r\n\x1a\n' + b'x' * 300
    oid = hashlib.sha256(real).hexdigest()
    pointer = f'version https://git-lfs.github.com/spec/v1\noid sha256:{oid}\nsize {len(real)}\n'.encode('ascii')
    with tempfile.TemporaryDirectory() as store:
        c.eq(pd.lfs_object(pointer, store), None, 'an object missing from the local store is « absent »: build() writes no archive', what='absent')
        d = os.path.join(store, oid[:2], oid[2:4])
        os.makedirs(d)
        with open(os.path.join(d, oid), 'wb') as f:
            f.write(real)
        c.eq(pd.lfs_object(pointer, store), real, 'a pointer is replaced by the object of the store', what='replaced')
        with open(os.path.join(d, oid), 'wb') as f:
            f.write(real + b'!')
        c.eq(pd.lfs_object(pointer, store), None, 'an object whose content does not match its hash is refused', what='bad hash')
    named = pd.named_tools()
    img = ['frame/help/manual/img/fuel-quote.fr.png', 'frame/help/tutorial/img/join-airline-1.fr.png']
    files = {p: pointer for p in img}
    bad = [r for r in pd.check_package(files, named | set(files)) if 'pointeur LFS' in r]
    c.eq(len(bad), 2, 'the final reread refuses a pointer left in the package, for a manual image and for a tutorial image', what='pointer refused')
    ok = {img[0]: real, img[1]: b'version https://git-lfs.github.com/spec/v1 is how a pointer starts: ' + b'x' * 2000}
    c.eq([r for r in pd.check_package(ok, named | set(ok)) if 'pointeur LFS' in r], [], 'a real image and a long file that merely starts like a pointer pass', what='real passes')


@case('K2045', "the list of the jobs of the launcher says which entry is a QUESTION (tools/jobs_view.py, field `read`, a true boolean on the place, the place beside and every read): true for a verb of PARALLEL (base/status, pdf/status), including a question started alone that took the PLACE, false for a verb that writes (vfr/fetch); the frame reads this field instead of copying the list of the verbs",
      'K', static=True, tags=('launcher', 'frame'),
      rule="the ergonomist, through the relay (19 Dec 2026): « une question au lanceur qui finit bien se tait » ; the list of the questions lives in one place (PARALLEL of tools/regen_jobs.py) and the frame cannot tell a question that took the place from a work by its row in the list")
def k2045(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            alone = jobs.start('base', 'status', {}, author='TST')
            c.eq(alone.get('ok'), True, 'a question started when nothing runs starts', what='question alone')
            L = V.listing(jobs)
            mine = [e for e in L['reads'] if e['id'] == alone['job']]
            c.eq((L['place'], len(mine), mine and mine[0].get('read')), (None, 1, True), 'it does not take the place (K2157): it is a read of its own and the entry says it is a question (a true boolean)', what='place read')
        finally:
            gate.set()
            _ended(jobs.cur, *jobs.reads.values())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            w = jobs.start('vfr', 'fetch', {}, author='TST')
            q = jobs.start('pdf', 'status', {}, author='TST')
            c.eq((w.get('ok'), q.get('ok')), (True, True), 'a work that writes starts, a question starts beside it', what='started')
            L = V.listing(jobs)
            reads = [e for e in L['reads'] if e['id'] == q['job']]
            c.eq((L['place']['verb'], L['place'].get('read'), len(reads), reads and reads[0].get('read')), ('fetch', False, 1, True),
                 'the work that writes says read: false (a boolean, not a missing field), the question beside it says read: true', what='both')
            c.ok(all(type(e.get('read')) is bool for e in [L['place'], *L['reads']]), [type(e.get('read')).__name__ for e in [L['place'], *L['reads']]], 'on every entry the field is a real boolean')
            import regen_jobs
            c.eq(sorted(k for k in ((e['set'], e['verb']) for e in [L['place'], *L['reads']]) if k in regen_jobs.PARALLEL), [('pdf', 'status')], 'and the field follows PARALLEL, the only list of the questions', what='parallel')
        finally:
            gate.set()
            jobs.cancel(jobs.cur.id) if jobs.cur else None
            _ended(jobs.cur, *jobs.reads.values())


@case('K2049', "the delivery list carries the two modules that readers of the AIP import (tools/publish_dist.py, TOOLS_IN['aip']): tools/aip/scoped_annex.py (read by readers/annex_package.py, Thailand) and tools/aip/point_amendments.py (read by readers/compact_designators.py, Romania); a package that holds the two readers WITH them has no « hors liste » and no « import absent », and one that holds a reader without its module is refused « import absent »",
      'K', static=True, tags=('delivery', 'aip'),
      rule="the relay (19 Dec 2026), after the simulation of the archive of Sécurisation on the two commits of the user (Thailand, Romania): « import absent » for both; the first alone, banded_route_rows.py, was the same hole (I107)")
def k2049(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        pd = importlib.import_module('publish_dist')
    finally:
        sys.path.pop(0)
    mods = ['tools/aip/scoped_annex.py', 'tools/aip/point_amendments.py']
    c.eq([p for p in mods if not pd.listed(p, pd.named_tools())], [], 'the two modules are in the delivery list', what='listed')
    readers = {'tools/aip/__init__.py': b'', 'tools/aip/readers/annex_package.py': b'from aip import scoped_annex\n', 'tools/aip/readers/compact_designators.py': b'from aip import point_amendments\n'}
    tracked = pd.named_tools() | set(mods) | set(readers)
    ours = lambda files: [r for r in pd.check_package(files, tracked) if 'aip/scoped_annex' in r or 'aip/point_amendments' in r or 'aip/readers/annex_package' in r or 'aip/readers/compact_designators' in r]
    c.eq(ours({**readers, **{p: b'X = 1\n' for p in mods}}), [], 'with the two modules a package of the readers has no « hors liste » and no « import absent »', what='complete')
    c.eq(sorted(r.split(' → ')[-1] for r in ours(readers) if r.startswith('import absent')), sorted(mods), 'a reader shipped without its module is refused « import absent » (what the simulation said)', what='refused')


def _answer_lanes(td):
    """Jobs of the launcher on an invented tree for the answer in the POST: base/status (a question that ends at once), pdf/status (a question of 0.4 s), vfr/fetch (a work that ends at once),
    route/compute (a work held until the case lets it go)."""
    J, _ = _imports()
    gate = threading.Event()

    def quick(job, a, ctx):
        return {'ok': True, 'n': 1}

    def slow(job, a, ctx):
        time.sleep(0.4)
        return {'ok': True, 'n': 2}

    def held(job, a, ctx):
        gate.wait(10)
        return {'ok': True}
    ok = lambda a: a if isinstance(a, dict) else None
    registry = {('base', 'status'): (quick, ok), ('pdf', 'status'): (slow, ok), ('vfr', 'fetch'): (quick, ok), ('route', 'compute'): (held, ok)}
    data = str(Path(td) / 'data')
    Path(data).mkdir(parents=True, exist_ok=True)
    return J, J.Jobs(registry, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False), gate


@case('K2080', "A QUESTION of the launcher (a verb of PARALLEL) can be answered inside the response of its POST (tools/regen_answer.py, answer): alone on the place or beside a work, its end is waited for at most ANSWER_WAIT_S "
      "and `view` is EXACTLY what GET job?id gives (Jobs.view, which counts as the page still following it); a work is never waited for; a question longer than the bound, or one beyond ANSWER_MAX "
      "answers waited for at once, gets its id alone, as before (the page polls: the fallback)", 'K', static=True, tags=('launcher',),
      rule="the user (19 Dec 2026, through the ergonomist): « le lanceur semble ne pas accepter les lots, et attend une question à la fois. Ne peut-on pas trouver un système pour récupérer les lots ? » ; "
           "Optimisation's measure (aerodrome card LFRS, 10 questions per opening: 103 ms median between the end of a question and the page knowing it, 32 to 34 requests on regen/job) ; "
           "the ergonomist's bounds: questions only, one form of answer read by the same reader, the poll stays the fallback, the bound written with its reason ; BUGS: the question alone on the place too, "
           "the sweep of abandoned reads sees the answer as a follow-up ; the relay (20 Dec 2026, I65): out of tools/regen_jobs.py, at its ceiling")
def k2080(c):
    _imports()
    import regen_answer as A
    c.eq((A.ANSWER_WAIT_S, A.ANSWER_MAX), (1.5, 3), 'the bound of the wait (the longest question measured on the loop of the pilot, base/charts local, 1 434 ms) and the count of answers waited for at once (three of the six connections of the browser to the launcher)', what='bounds')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, jobs, gate = _answer_lanes(td)
        try:
            res = jobs.start('base', 'status', {}, author='TST')
            j = jobs.reads[res['job']]
            j.polled = 0.0
            a = A.answer(jobs, res)
            c.eq((a.get('ok'), a.get('job'), (a.get('view') or {}).get('state'), (a.get('view') or {}).get('result')), (True, res.get('job'), 'done', {'ok': True, 'n': 1}),
                 'a question that started alone (a read of its own, it never takes the place: K2157) is answered in its POST: its id, and its view done with its result', what='alone')
            c.eq(a.get('view'), jobs.view(res['job']), 'the view is exactly the one GET job?id gives (the same function, Jobs.view)', what='same view')
            c.ok(j.polled > 0, j.polled, 'taking the answer counts as the page following the question (the sweep never judges it abandoned)', what='followed')
            w = jobs.start('vfr', 'fetch', {}, author='TST')
            jobs.cur.thread.join(5)
            c.eq(A.answer(jobs, w), w, 'a work (not a verb of PARALLEL) is never waited for nor answered: its id alone, as before', what='work')
        finally:
            gate.set()
            _ended(jobs.cur, *jobs.reads.values())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, jobs, gate = _answer_lanes(td)
        try:
            jobs.start('route', 'compute', {}, author='TST')
            q = jobs.start('base', 'status', {}, author='TST')
            a = A.answer(jobs, q)
            c.eq((q['job'] in jobs.reads, (a.get('view') or {}).get('state'), (a.get('view') or {}).get('result')), (True, 'done', {'ok': True, 'n': 1}),
                 'a question beside a work that holds the place (a read of its own) is answered in its POST', what='beside')
            c.eq(a.get('view'), jobs.view(q['job']), 'beside too, the view is the one GET job?id gives', what='same view beside')
            jobs.answer_wait_s = 0.1
            s = jobs.start('pdf', 'status', {}, author='TST')
            t0 = time.monotonic()
            a = A.answer(jobs, s)
            ms = (time.monotonic() - t0) * 1000
            c.ok('view' not in a and a.get('job') == s['job'] and ms < 300, f'{a} after {ms:.0f} ms', 'a question longer than the bound: its id alone once the bound is reached, and the page polls it (fallback)', what='bound')
            jobs.reads[s['job']].thread.join(5)
            c.eq(jobs.view(s['job']).get('result'), {'ok': True, 'n': 2}, 'the poll then gets its answer, as before', what='fallback')
            jobs.answer_wait_s = 1.5
            taken = [A.slots(jobs).acquire(blocking=False) for _ in range(A.ANSWER_MAX)]
            try:
                q2 = jobs.start('base', 'status', {}, author='TST')
                t0 = time.monotonic()
                a = A.answer(jobs, q2)
                ms = (time.monotonic() - t0) * 1000
            finally:
                for t in taken:
                    if t:
                        A.slots(jobs).release()
            c.ok(all(taken) and 'view' not in a and ms < 50, f'{taken} {a} after {ms:.0f} ms', f'beyond ANSWER_MAX answers waited for at once, the next question gets its id alone, at once', what='count')
        finally:
            gate.set()
            _ended(jobs.cur, *jobs.reads.values())


@case('K2081', "Through the REAL launcher (tools/launch.py on a free port, a throw-away data folder): a QUESTION (base/status) posted with `answer: true` gets its id AND the view of its end "
      "in the response of the POST ; the launcher answers only to the boolean (a text « true », a 1 or no field get the id alone, as before, and the page polls). The page side is V3 Frame's case", 'K',
      tags=('launcher',), designs=('standard',), screens=False, night=False, langs4=False,
      rule="the user (19 Dec 2026, through the ergonomist): « Ne peut-on pas trouver un système pour récupérer les lots ? » ; the ergonomist: a red case through the real path, one form of answer "
           "read by the same reader (followJob), the poll the fallback ; BUGS: `answer` only from the strict boolean")
def k2081(c):
    if c.width < 1000:
        return
    import http.client
    from cases.planches import _trial_launcher
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        proc, port = _trial_launcher(data)
        try:
            hdr = {'X-SOG-Setup': '1', 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin', 'Origin': f'http://127.0.0.1:{port}'}

            def post(body):
                h = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
                h.request('POST', '/__setup/regen/job', json.dumps(body), hdr)
                r = h.getresponse()
                return r.status, json.loads(r.read() or b'null')
            got = {}
            for name, extra in (('true', {'answer': True}), ('text', {'answer': 'true'}), ('one', {'answer': 1}), ('none', {})):
                for _ in range(40):      # the question before is still on the place for a moment: « busy » is not the rule under test
                    st, v = post({'set': 'base', 'verb': 'status', 'args': {}, 'author': 'TST', **extra})
                    if st != 409:
                        break
                    time.sleep(0.1)
                got[name] = (st, v.get('ok'), isinstance(v.get('job'), str), (v.get('view') or {}).get('state') not in (None, 'running'))
                time.sleep(0.3)
            c.eq(got['true'], (200, True, True, True), 'answer: true — the id AND the view of the ended question in the response of the POST', what='answer true')
            c.eq([got[k] for k in ('text', 'one', 'none')], [(200, True, True, False)] * 3, 'a text « true », a 1, no field: the id alone, as before (the page polls)', what='strict boolean')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()


@case('K2087', 'tools/launch.py builds the index of the aerodromes of the SERVED data folder (tools/aero_index.py) at its start, in a thread of its own: the call is AFTER the server listens and its address is '
      'said (after tree_job_start()), in a daemon thread named aero-index-start, under a try that swallows everything, and the helper aero_index_start swallows any error of ensure() too; nothing is said '
      'at the start (a good state is silent)', 'K', tags=('launcher', 'aerodb'), static=True,
      rule="BUGS's written accord (21 Dec 2026, conditions 1 to 5): never before the listening nor the printed address, its own daemon thread, no lock of the launcher, a try that swallows all, DATA only; "
           "Optimisation: the index was built at the FIRST question, so the first page after a start was told « not ready » and searched zone by zone")
def k2087(c):
    src = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'aero_index_start'), None)
    c.ok(fn is not None, '', 'the helper of the thread is a named function of launch.py', what='helper')
    body = ast.unparse(fn) if fn else ''
    c.ok(len(fn.body) == 2 and isinstance(fn.body[1], ast.Try) and 'aero_index.for_data(DATA).ensure()' in body and 'except Exception:' in body and 'say(' not in body,
         body, 'the helper asks ensure() of the SERVED folder (DATA, so --data is kept) under a try that swallows everything, and says nothing', what='helper body')
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    lines = ast.unparse(main).split('\n')
    at = lambda s: next((i for i, l in enumerate(lines) if s in l), -1)
    start = at("threading.Thread(target=aero_index_start, daemon=True, name='aero-index-start').start()")
    c.ok(start > at('tree_job_start()') > at("say(f'  {url}')") > at('Server((') >= 0 and start < at('srv.serve_forever()'), [start, at('tree_job_start()'), at("say(f'  {url}')"), at('Server((')],
         'the thread starts after the server is created and the address said, after tree_job_start(), before serve_forever', what='place')
    c.ok(lines[start - 1].strip() == 'try:' and lines[start + 1].strip() == 'except Exception:' and lines[start + 2].strip() == 'pass', lines[start - 1:start + 3],
         'starting the thread is itself under a try that swallows everything (a thread that cannot start never stops the launcher)', what='start guarded')
    c.eq(src.count('aero_index_start'), 2, 'one definition, one start: never called on the main thread', what='one call')


@case('K2088', 'Through the REAL launcher (tools/launch.py on a free port, an invented base in a throw-away data folder): the index of the aerodromes is built at the start WITHOUT any question, by the thread '
      'aero-index-start, for the served folder; an ensure() that raises changes nothing (the launcher listens and answers, keeps running, no traceback in its output); and the data folder holds the same '
      'files with and without the start of the index (the index is in memory)', 'K', tags=('launcher', 'aerodb'), designs=('standard',), screens=False, night=False, langs4=False,
      rule="BUGS's written accord (21 Dec 2026, conditions 4 and 5): a counter-test with an ensure() that raises, and the data folder unchanged; invented base")
def k2088(c):
    import http.client
    import os
    import socket
    import subprocess
    import time
    wrapper = '''import sys, os, json, threading, runpy
ROOT, MODE, LOG = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = [os.path.join(ROOT, 'tools', 'launch.py')] + sys.argv[4:]
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import aero_index
real_ensure, real_run, real_for = aero_index.AeroIndex.ensure, aero_index.AeroIndex._run, aero_index.for_data
def note(**k):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(k) + chr(10))
def ensure(self):
    note(what='ensure', thread=threading.current_thread().name, base=self.base)
    if MODE == 'raise':
        raise RuntimeError('invented failure')
    return real_ensure(self)
def run(self, files, sig):
    real_run(self, files, sig)
    note(what='built', ready=self.where_map is not None)
def for_data(d):
    if MODE == 'off' and threading.current_thread().name == 'aero-index-start':
        return type('Off', (), {'ensure': lambda self: None})()
    return real_for(d)
aero_index.AeroIndex.ensure, aero_index.AeroIndex._run, aero_index.for_data = ensure, run, for_data
runpy.run_path(sys.argv[0], run_name='__main__')
'''
    tmp = Path(tempfile.mkdtemp(prefix='k2088-'))

    def base(data):
        z = data / 'sia' / 'base' / 'qa' / '2026-11-26'
        z.mkdir(parents=True)
        (z / 'aerodromes.json').write_text(json.dumps({'schema': 2, 'zone': 'qa', 'cycle': '2026-11-26', 'kind': 'aerodromes', 'data': [{'icao': 'QQAA', 'name': 'TERRAIN INVENTE', 'lat': 47, 'lon': -1}]}), encoding='utf-8')
        (z / 'aeroindex.json').write_text(json.dumps({'schema': 2, 'zone': 'qa', 'cycle': '2026-11-26', 'kind': 'aeroindex', 'data': {'fields': ['icao', 'name', 'lat', 'lon'], 'rows': [['QQAA', 'TERRAIN INVENTE', 47, -1]]}}), encoding='utf-8')

    def launch(mode):
        home = tmp / mode / 'home'
        (home / 'Downloads').mkdir(parents=True)
        data = tmp / mode / 'data'
        base(data)
        (tmp / mode / 'wrap.py').write_text(wrapper, encoding='utf-8')
        log = tmp / mode / 'notes.jsonl'
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()
        out = open(tmp / mode / 'launcher.log', 'w', encoding='utf-8')
        p = subprocess.Popen([sys.executable, str(tmp / mode / 'wrap.py'), str(ROOT), mode, str(log), '--port', str(port), '--no-browser', '--no-sim', '--data', str(data)], stdout=out,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=str(tmp / mode), env={**os.environ, 'PYTHONUTF8': '1', 'USERPROFILE': str(home), 'HOME': str(home)})
        status = None
        for _ in range(80):
            try:
                h = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                h.request('GET', '/__setup/status', headers={'X-SOG-Setup': '1'})
                status = h.getresponse().status
                break
            except (OSError, ValueError):
                time.sleep(0.5)
        time.sleep(4)      # the index of one invented zone is built in well under a second; no aerodrome question is ever asked here
        alive = p.poll() is None
        try:
            h = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            h.request('GET', '/__setup/status', headers={'X-SOG-Setup': '1'})
            again = h.getresponse().status
        except OSError:
            again = None
        p.terminate()
        p.wait(timeout=20)
        out.close()
        notes = [json.loads(x) for x in log.read_text(encoding='utf-8').splitlines()] if log.exists() else []
        files = sorted(str(f.relative_to(data)).replace(os.sep, '/') for f in data.rglob('*') if f.is_file())
        text = (tmp / mode / 'launcher.log').read_text(encoding='utf-8', errors='replace')
        return {'status': status, 'alive': alive, 'again': again, 'notes': notes, 'files': files, 'traceback': 'Traceback' in text, 'data': str(data)}

    try:
        on, boom, off = launch('spy'), launch('raise'), launch('off')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq((on['status'], on['alive'], on['again']), (200, True, 200), 'the launcher starts and answers', what='starts')
    first = [n for n in on['notes'] if n['what'] == 'ensure'][:1]
    c.eq([(n['thread'], os.path.normcase(n['base'])) for n in first], [('aero-index-start', os.path.normcase(os.path.join(on['data'], 'sia', 'base')))],
         'the first ensure() is the one of the start thread, for the SERVED folder (--data), before any question', what='at start')
    c.ok(any(n['what'] == 'built' and n['ready'] for n in on['notes']), on['notes'], 'the index is built without any question (red before: built at the first question only)', what='built')
    c.eq((boom['status'], boom['alive'], boom['again'], boom['traceback']), (200, True, 200, False), 'an ensure() that raises at the start: the launcher listens, answers, keeps running, and says nothing', what='raises')
    c.ok(not any(n['what'] == 'built' for n in off['notes']), off['notes'], 'without the start thread, nothing is built (the witness of the comparison)', what='off')
    c.eq(on['files'], off['files'], 'the data folder holds the same files with and without the start of the index: it writes nothing', what='nothing written')


@case('K2099', "the delivery list carries tools/chart_flight.py (tools/publish_dist.py, TOOLS), the module tools/aero_charts.py imports for its lock with a bounded wait: a package that holds aero_charts.py WITH it has no « import absent » and no « hors liste », and one that holds aero_charts.py without it is refused « import absent »",
      'K', static=True, tags=('delivery', 'aerodb'),
      rule="AeroDB (20 Dec 2026, ac8fe13662): without that file an archive fails at the import of aero_charts; the same hole as banded_route_rows.py and the two AIP modules (I107, K2049)")
def k2099(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        pd = importlib.import_module('publish_dist')
    finally:
        sys.path.pop(0)
    c.ok(pd.listed('tools/chart_flight.py', pd.named_tools()), '', 'tools/chart_flight.py is in the delivery list')
    src = {'tools/aero_charts.py': b'import chart_flight\n'}
    tracked = pd.named_tools() | {'tools/chart_flight.py', 'tools/aero_charts.py'}
    ours = lambda files: [r for r in pd.check_package(files, tracked) if 'chart_flight' in r or 'aero_charts' in r]
    c.eq(ours({**src, 'tools/chart_flight.py': b'X = 1\n'}), [], 'with the module, a package of aero_charts.py has no « hors liste » and no « import absent »', what='complete')
    c.eq(sorted(r.split(' → ')[-1] for r in ours(src) if r.startswith('import absent')), ['tools/chart_flight.py'], 'aero_charts.py shipped without it is refused « import absent »', what='refused')


@case('K2172', "the delivery list carries tools/chart_lock.py and tools/chart_commit.py (tools/publish_dist.py, TOOLS), the two modules tools/chart_keep.py imports for the single writer of the charts: a package that holds chart_keep.py without them is refused « import absent », with them it is complete",
      'K', static=True, tags=('delivery', 'aerodb'),
      rule="AeroDB (20 Dec 2026, the single writer): same hole as chart_flight.py (K2099, I107, K2049); BUGS gave the word to add the two files in the commit that creates each")
def k2172(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        pd = importlib.import_module('publish_dist')
    finally:
        sys.path.pop(0)
    mods = ('chart_lock', 'chart_commit')
    for m in mods:
        c.ok(pd.listed(f'tools/{m}.py', pd.named_tools()), '', f'tools/{m}.py is in the delivery list')
    tracked = pd.named_tools() | {f'tools/{m}.py' for m in mods} | {'tools/chart_keep.py'}
    src = {'tools/chart_keep.py': b'import chart_lock\nimport chart_commit\n'}
    ours = lambda files: [r for r in pd.check_package(files, tracked) if 'chart_' in r]
    full = {**src, **{f'tools/{m}.py': b'X = 1\n' for m in mods}}
    c.eq(ours(full), [], 'with the two modules, a package of chart_keep.py has no « hors liste » and no « import absent »', what='complete')
    c.eq(sorted(r.split(' → ')[-1] for r in ours(src) if r.startswith('import absent')), ['tools/chart_commit.py', 'tools/chart_lock.py'], 'chart_keep.py shipped without them is refused « import absent »', what='refused')


@case('K2156', "No more extractor, the server side (the user, 19 Dec 2026): the launcher has NO verb `vfr/circuits` (neither in its registry, nor in READ_ONLY and PARALLEL, nor in the client's list), and the upload of a base REFUSES the XML `VfrCircuits` (« unrecognised »): a file of the extractor is neither taken nor kept in data/local/upload",
      'K', static=True, tags=('launcher',),
      rule="The relay, 20 Dec 2026, the user's decision « il n'y a plus d'extracteur, que des lecteurs intégrés » and « le fichier XML ne SERA PAS déposé »: the screen's deposit was removed on 19 Dec (K2048); this removes what the server still accepted. Red before: base_upload.recognise took the file, the verb read it")
def k2156(c):
    # DEBT (AeroDB, 20 Dec 2026): `tools/vfr_circuits.py` and `aero_traces.xml_circuits` stay until AeroDB's next change of fingerprint, which removes them together (a file already on disk is still read there; none can be deposited any more)
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import base_upload as BU
    import regen_jobs as J
    J.load_verbs()
    c.ok(('vfr', 'circuits') not in J.REGISTRY, '', 'the registry of the launcher has no verb vfr/circuits')
    c.ok(not hasattr(_verbs('vfr'), 'circuits'), '', 'tools/regen/vfr.py has no function for it')
    lanes = _sets(ROOT / 'tools' / 'regen_jobs.py', {'READ_ONLY', 'PARALLEL'})
    c.eq([k for k, v in lanes.items() if ('vfr', 'circuits') in v], [], 'neither READ_ONLY nor PARALLEL names it', what='lanes')
    src = (ROOT / 'frame' / 'lib' / 'launcher.js').read_text(encoding='utf-8')
    c.ok("'vfr/circuits'" not in re.search(r'const LAUNCHER_READ_ONLY = \[(.*?)\];', src, re.S).group(1), '', 'the client of the launcher no longer lists it')
    doc = ('<?xml version="1.0" encoding="UTF-8"?><VfrCircuits airac="2610" extractor="x"><Aerodrome icao="LFXX" source="AD-2.LFXX.pdf" sha256="' + 'a' * 64 + '">'
           '<Circuit id="A" closed="true"><Point seq="1" lat="1" lon="1"/><Point seq="2" lat="1" lon="2"/><Point seq="3" lat="2" lon="2"/></Circuit></Aerodrome></VfrCircuits>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        f = Path(td) / 'x.xml'
        f.write_text(doc, encoding='utf-8')
        got = []
        for name in ('extractor.xml', 'vfr_circuits.xml', ''):
            try:
                got.append(('taken', BU.recognise(str(f), name)['source']))
            except BU.Refused as e:
                got.append(('refused', e.args[0]))
        c.eq(got, [('refused', 'unrecognised')] * 3, 'the upload refuses the XML of the extractor, whatever its name', what='upload')



def _lane_until(test, seconds):
    """True as soon as `test()` is, within `seconds` (polled)."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.02)
    return bool(test())


@case('K2150', "the fast channel (the structure, no duration): while the background read of every chart runs, the read of a click starts AND ends, two gestures on a chart run TOGETHER on reserved places the batch never takes, a third waits (never more than two at once) and starts when one ends, and the batch is neither stopped nor given way nor put back in the queue (the real Jobs.start and the real chart_keep.queue, the verbs invented); today the click is refused « busy » for as long as the batch runs and is read after its end",
      'K', static=True, tags=('launcher', 'charts'),
      rule="the user (19 Dec 2026): « le traitement batch reste, mais un canal rapide parallèle existe » ; the ergonomist (19 Dec 2026): two gestures at a time on places reserved to them, beyond that a queue in the order of arrival, « Réessayer » no longer makes the batch give way; today Jobs.start has one place and a side lane for the route only, and chart_keep asks with auto=True (a work started without a gesture is told « busy »)")
def k2150(c):
    J, _ = _imports()
    import chart_keep as CK
    seen, gate, clicked = {'full': 0, 'kept': 0, 'active': 0, 'most': 0}, threading.Event(), threading.Event()
    lock, hold, started = threading.Lock(), {}, {}

    def full(job, a, ctx):      # the background read: it runs until the case lets it go, and says if it was asked to stop
        seen['full'] += 1
        while not job.cancelled() and not gate.is_set():
            time.sleep(0.005)
        return {'ok': not job.cancelled()}

    def kept(job, a, ctx):
        mark = a.get('again') if isinstance(a.get('again'), str) else ''
        with lock:
            seen['kept'] += 1
            seen['active'] += 1
            seen['most'] = max(seen['most'], seen['active'])
            started[mark] = started.get(mark) or threading.Event()
            started[mark].set()
            wait = hold.setdefault(mark, threading.Event()) if mark else None
        try:
            if wait is not None:
                wait.wait(10)
            return {'ok': True}
        finally:
            with lock:
                seen['active'] -= 1
            clicked.set()
    ok = lambda a: a if isinstance(a, dict) else None
    real_unread, real_state = CK.unread, dict(CK._QUEUE)
    shas = ['a' * 64, 'b' * 64, 'c' * 64]

    def ask(jobs, sha, box):      # a gesture on ONE chart, as the page asks it (asked again while it is told « not now »)
        end = time.monotonic() + 12
        while time.monotonic() < end:
            r = jobs.start('base', 'charts-build', {'kept': True, 'again': sha})      # no `auto`: a gesture (rank 0), the only rank that may take the SECOND place (22 Dec 2026: one place is kept for gestures)
            if r.get('ok'):
                box[sha] = r
                return
            time.sleep(0.01)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'charts-build'): (lambda job, a, ctx: kept(job, a, ctx) if a.get('kept') else full(job, a, ctx), ok)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        CK.unread = lambda d, today=None: [] if clicked.is_set() or gate.is_set() else ['vac/LFXX/chart.pdf']
        box, threads = {}, []
        try:
            r = jobs.start('base', 'charts-build', {}, auto=True, page_auto=True)
            c.eq(r.get('ok'), True, 'the background read of every chart starts, as the page and the resume start it', what='full started')
            CK._QUEUE.update({'thread': None, 'again': False})
            CK.queue(data, lambda: jobs, sleep=lambda s: time.sleep(0.01))      # a click: one launcher job { kept: true }, asked again while it is refused « not now »
            c.ok(clicked.wait(3), seen, 'the read of a click starts and ENDS within 3 s, while the background read still runs')
            full_view = jobs.view(r['job'])
            c.eq((seen['kept'], gate.is_set(), full_view.get('state'), full_view.get('yielded', False), len(jobs.queue)), (1, False, 'running', False, 0),
                 'the click was read once; the background read is still running, was not asked to give way and was not put back in the queue', what='the batch goes on')
            for sha in shas:      # three gestures on three charts, one after the other, each held by the case
                th = threading.Thread(target=ask, args=(jobs, sha, box), daemon=True)
                th.start()
                threads.append(th)
                time.sleep(0.1)
            both = all(started.get(s) is not None and started[s].wait(3) for s in shas[:2])
            c.ok(both, sorted(started), 'two gestures on a chart run TOGETHER beside the background read, on places it does not take')
            time.sleep(0.4)
            c.eq((seen['most'], started.get(shas[2]) is not None and started[shas[2]].is_set()), (2, False), 'a third waits: never more than two gestures at once, and it has not started', what='the third waits')
            hold.setdefault(shas[0], threading.Event()).set()      # the first gesture ends
            c.ok(_lane_until(lambda: started.get(shas[2]) is not None and started[shas[2]].is_set(), 5), sorted(started), 'the third starts when one of the two ends')
            full_view = jobs.view(r['job'])
            c.eq((seen['most'], full_view.get('state'), full_view.get('yielded', False), len(jobs.queue)), (2, 'running', False, 0),
                 'never more than two at once, and the background read neither stopped nor gave way meanwhile', what='the batch goes on, 2')
        finally:
            gate.set()
            clicked.set()
            for ev in hold.values():
                ev.set()
            for th in threads:
                th.join(5)
            th = CK._QUEUE.get('thread')
            if th is not None:
                th.join(5)
            CK.unread = real_unread
            CK._QUEUE.update(real_state)
            _ended(jobs.cur, jobs.side, *jobs.reads.values())


@case('K2151', "the sheet of an aerodrome reads ITS chart in the fast channel with the hint `auto` (tools/regen/base_charts.py check_build, tools/regen_fast.py): `auto: true` is taken only WITH `again: <sha256>` (alone, beside `again: true`, `false`, \"true\", 1: refused); such a read waits BEHIND every gesture, and a gesture that arrives passes in front of it; a gesture for the same chart takes the waiting request over IN PLACE (same job, the arguments of the gesture, no `auto`); never more than AUTO_MAX such reads wait (then « busy » at once); an auto read forgets no failure (`forgive: false`)",
      'K', static=True, tags=('launcher', 'charts'),
      rule="the user (20 Dec 2026): « Oui, ainsi que ses procédures » (the VAC read when the sheet opens); the ergonomist: the hint only LOWERS the rank, behind every gesture, a gesture place only; any other value gains no rank; the class « gesture » never comes from the page (G3); a failed chart stays failed until a gesture")
def k2151(c):
    J, _ = _imports()
    import regen_fast as F
    J.load_verbs()
    check = J.REGISTRY[('base', 'charts-build')][1]
    sha = lambda ch: ch * 64
    good = check({'kept': True, 'again': sha('a'), 'auto': True})
    c.eq(good, {'kept': True, 'again': sha('a'), 'auto': True}, 'auto with the address of ONE chart is taken, as true', what='accepted')
    bad = [{'kept': True, 'auto': True}, {'kept': True, 'again': True, 'auto': True}, {'kept': True, 'again': sha('a'), 'auto': False}, {'kept': True, 'again': sha('a'), 'auto': 'true'},
           {'kept': True, 'again': sha('a'), 'auto': 1}, {'kept': True, 'again': 'zz', 'auto': True}, {'again': sha('a'), 'auto': True}]
    c.eq([check(a) for a in bad], [None] * len(bad), 'alone, beside again: true, false, a string, a number, a bad address, without kept: refused (400), no rank gained', what='refused')
    c.eq(check({'kept': True, 'again': sha('a')}), {'kept': True, 'again': sha('a')}, 'a gesture is unchanged: no key `auto`', what='gesture')
    order, hold, lock, seen = [], {}, threading.Lock(), {}

    def fn(job, a, ctx):
        mark = a['again']
        with lock:
            order.append((mark[0], bool(a.get('auto'))))
            ev = hold.setdefault(mark[0], threading.Event())
        ev.wait(10)
        return {'ok': True}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'charts-build'): (fn, check)}, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        go = lambda ch, **extra: jobs.start('base', 'charts-build', {'kept': True, 'again': sha(ch), **extra})
        try:
            for ch in 'ab':      # two gestures take the two places
                c.eq(go(ch).get('ok'), True, 'a gesture takes a place', what=f'place {ch}')
            time.sleep(0.2)
            r_c = go('c', auto=True)      # a read of the sheet waits behind them
            r_d = go('d')      # a gesture arrives after it
            time.sleep(0.2)
            c.eq((r_c.get('ok'), r_d.get('ok'), [m for m, _ in order]), (True, True, ['a', 'b']), 'both wait: only the two gestures run', what='waiting')
            r_c2 = go('c')      # a gesture for the same chart takes the waiting auto request over
            c.eq(r_c2.get('job'), r_c.get('job'), 'a gesture for the same chart takes the waiting auto read over: the same job', what='same job')
            c.eq(jobs.view(r_c['job']).get('args'), {'kept': True, 'again': sha('c')}, 'with the arguments of the gesture: no `auto` any more', what='args')
            r_e = go('e', auto=True)
            r_c3 = go('c', auto=True)      # an auto read of a chart already waiting joins it: never a second read
            c.eq(r_c3.get('job'), r_c.get('job'), 'an auto read of a chart that already waits is the same job', what='join')
            hold['a'].set()
            time.sleep(0.5)
            c.eq([m for m, _ in order], ['a', 'b', 'd'], 'a place free: the gesture that arrived LAST passes in front of the auto read (`d`, not `e`)', what='gesture first')
            hold['b'].set()
            time.sleep(0.5)
            c.eq(order[3:], [('c', False)], 'the next free place: the gesture that took `c` over (it counts as arrived NOW, after `d`), with no `auto`; `e` (auto) still waits', what='then c')
            hold.setdefault('d', threading.Event()).set()
            time.sleep(0.5)
            c.eq(order[4:], [], 'a place is free but it is the one KEPT for gestures: the auto read `e` does not take it while `c` runs (22 Dec 2026)', what='kept place')
            hold.setdefault('c', threading.Event()).set()
            time.sleep(0.5)
            c.eq(order[4:], [('e', True)], 'then the auto read, in its turn, once no other read runs', what='then the auto')
            for ch in 'cde':
                hold.setdefault(ch, threading.Event()).set()
            c.ok(_lane_until(lambda: not jobs.fast.running and not jobs.fast.waiting, 5), (jobs.fast.running, jobs.fast.waiting), 'the lane empties', what='empty')
            for ch in 'ab':      # two gestures hold the two places again (their events are re-armed)
                hold[ch] = threading.Event()
            held = [go(ch) for ch in 'ab']
            c.eq([r.get('ok') for r in held], [True, True], 'two gestures take the places again', what='again')
            autos = [go(ch, auto=True) for ch in '1234']
            c.eq([r.get('ok') for r in autos], [True] * F.AUTO_MAX, f'at most {F.AUTO_MAX} auto reads wait', what='auto max')
            over = go('5', auto=True)
            c.eq((over.get('ok'), over.get('reason'), over.get('status')), (False, 'busy', 409), 'the next one is told « busy » at once, without waiting', what='busy')
            c.eq(go('5').get('ok'), True, 'a gesture still waits in the queue when only the auto reads are at the bound', what='gesture waits')
        finally:
            for ev in list(hold.values()):
                ev.set()
            for ch in 'abcdef12345':
                hold.setdefault(ch, threading.Event()).set()
            time.sleep(0.5)


@case('K2152', "the read of the procedures of an aerodrome that the sheet starts by itself (`proc/eaip-fetch` with `auto: true`, tools/regen_auto.py): that verb ALONE is `auto`-able (never `proc/ead-fetch`, nothing else); the launcher judges its limits (a terrain of the SIA, ONE terrain at a time) and a refusal REFUSES the POST (409, `auto-refused` or `busy`: closed words) — it is never demoted to a gesture, which would be a network read nobody asked for; a gesture on ANOTHER terrain takes the place at once and the automatic read gives way (put back in the queue, not a failure)",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the user (20 Dec 2026): « Oui, ainsi que ses procédures » ; Sécurisation (the grid of the sheet): « auto booléen strict ; AUTO_OK = ce seul verbe ; limites côté lanceur » and « un refus refuse, jamais rétrogradé en geste » ; the ergonomist: an automatic read never answers « busy » to a touch, it gives way")
def k2152(c):
    import importlib
    J, _ = _imports()
    P = importlib.import_module('regen.proc')
    c.eq((('proc', 'eaip-fetch') in J.AUTO_OK, ('proc', 'ead-fetch') in J.AUTO_OK, sorted(k for k in J.AUTO_OK if k[0] == 'proc')), (True, False, [('proc', 'eaip-fetch')]), 'AUTO_OK holds proc/eaip-fetch and no other verb of the procedures', what='AUTO_OK')
    c.eq((J.auto_allowed(('proc', 'eaip-fetch'), {'icao': 'LFZZ'}), J.auto_allowed(('proc', 'eaip-fetch'), {}), J.auto_allowed(('proc', 'ead-fetch'), {'icao': 'LFZZ'})), (True, False, False), 'only the form (one terrain): the limits are judged at the start, which refuses', what='form')
    gate, started = threading.Event(), threading.Event()
    P._AUTO.clear()
    P._AUTO_RUN[0] = None
    P._AUTO_STARTS[0] = 0

    def fetch(job, a, ctx):
        started.set()
        end = time.monotonic() + 10
        while not (gate.is_set() or job.cancelled()) and time.monotonic() < end:
            time.sleep(0.01)
        return {'ok': not job.cancelled()}
    check = lambda a: {'icao': a['icao'].strip().upper()} if isinstance(a, dict) and set(a) == {'icao'} and isinstance(a['icao'], str) else None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('proc', 'eaip-fetch'): (P._noting(fetch), check), ('proc', 'ead-fetch'): (fetch, check), ('gesture', 'run'): (lambda job, a, ctx: {'ok': True}, lambda a: a if isinstance(a, dict) else None)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        try:
            foreign = jobs.start('proc', 'eaip-fetch', {'icao': 'EGAA'}, author='TST', page_auto=True)
            c.eq((foreign.get('ok'), foreign.get('status'), foreign.get('reason'), jobs.cur), (False, 409, 'auto-invalid', None), 'a terrain that is not of the SIA, asked by itself: the POST is REFUSED with the closed word, nothing starts, it is not turned into a gesture', what='foreign')
            first = jobs.start('proc', 'eaip-fetch', {'icao': 'LFZZ'}, author='TST', page_auto=True)
            c.eq(first.get('ok'), True, 'the read of LFZZ starts by itself', what='starts')
            c.ok(started.wait(3), '', 'and runs')
            same = jobs.start('proc', 'eaip-fetch', {'icao': 'LFZY'}, author='TST', page_auto=True)
            c.eq((same.get('ok'), same.get('status'), same.get('reason')), (False, 409, 'busy'), 'a SECOND terrain by itself while one is read: refused (the place is taken), not turned into a gesture', what='one at a time')
            c.eq((jobs.cur.id if jobs.cur else None, jobs.cur.auto if jobs.cur else None), (first.get('job'), True), 'nothing else started: the place is still the first read, which is `auto`', what='no demotion')
            other = jobs.start('gesture', 'run', {}, author='TST')
            c.eq(other.get('ok'), True, 'a gesture on something else takes the place at once: never « busy » to a touch', what='gesture')
            view = jobs.view(first.get('job'))
            c.eq((view.get('state'), view.get('yielded'), len(jobs.queue)), ('cancelled', True, 1), 'and the automatic read gave way: put back in the queue (the launcher resumes it), neither an error nor a stop of the pilot', what='gives way')
            c.eq(P._AUTO_RUN[0], None, 'its mark « in progress » is cleared, so that the resume finds it allowed again, and it is no failure of the terrain', what='mark cleared')
            ead = jobs.start('proc', 'ead-fetch', {'icao': 'LFZZ'}, author='TST', page_auto=True)
            c.eq((ead.get('ok'), getattr(jobs.cur, 'auto', None) if jobs.cur and jobs.cur.id == ead.get('job') else None), (True, False), '`auto` on proc/ead-fetch is no effect: an ordinary gesture (it is not in AUTO_OK, and the launcher never read EAD by itself)', what='ead')
        finally:
            gate.set()
            P._AUTO.clear()
            P._AUTO_RUN[0] = None
            P._AUTO_STARTS[0] = 0
            _ended(jobs.cur, *jobs.reads.values())


@case('K2153', "a read of the procedures put back in the queue whose terrain is judged REFUSED at its resume (`auto-refused` / `auto-limit`: it was read meanwhile, or the limit is reached) is thrown away, as an entry whose arguments no longer pass; it does not stay at the head of the queue, passed again every half second, and so does not starve the entry behind it (here the reading of the charts, which starts); a « busy » or a 429 still keeps its entry at the head; and the module of the procedures offers what tools/regen_auto.py calls (auto_claim, auto_release: a tree without them is refused at once)",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="Sécurisation (20 Dec 2026, on dc8ec33978): « un refus de claim en reprise n'est PAS transitoire … l'entrée reste en tête jusqu'à RESUME_BOUNDS et affame les reprises derrière elle »; and « la pile : ce commit se pose APRÈS auto_claim, sinon AttributeError sous le verrou »")
def k2153(c):
    import importlib
    J, _ = _imports()
    P = importlib.import_module('regen.proc')
    c.eq([hasattr(P, n) for n in ('auto_claim', 'auto_release')], [True, True], 'regen/proc.py offers auto_claim and auto_release (the commit of the launcher is placed AFTER those of the procedures)', what='stack order')
    P._AUTO.clear()
    P._AUTO_RUN[0] = None
    ran = []
    ok = lambda a: a if isinstance(a, dict) else None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('proc', 'eaip-fetch'): (lambda job, a, ctx: ran.append('proc') or {'ok': True}, lambda a: {'icao': a['icao']} if isinstance(a, dict) and isinstance(a.get('icao'), str) else None),
                       ('base', 'charts-build'): (lambda job, a, ctx: ran.append('charts') or {'ok': True}, ok)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False, resume_quiet_s={('proc', 'eaip-fetch'): 0.0, ('base', 'charts-build'): 0.0})
        entry = lambda key, args: {'key': key, 'args': args, 'author': 'TST', 'tries': 0, 'born': jobs.clock(), 'origin': '', 'why': '', 'screen': ''}
        try:
            jobs.queue.append(entry(('proc', 'eaip-fetch'), {'icao': 'EGAA'}))      # refused at the resume: not a terrain of the SIA
            jobs.queue.append(entry(('base', 'charts-build'), {}))
            started = [jobs.resume_tick() for _ in range(2)]
            c.eq((started[0], started[1] is not None, len(jobs.queue)), (None, True, 0), 'the refused entry is thrown away at the first pass, the entry behind it starts at the second: nothing stays at the head', what='no starvation')
            jobs.cur and jobs.cur.thread and jobs.cur.thread.join(3)
            c.eq(ran, ['charts'], 'the reading of the charts ran; the procedures of that terrain were never read', what='ran')
            held = {'ok': False, 'status': 409, 'reason': 'busy', 'message': 'a job is already running'}
            jobs.queue.append(entry(('proc', 'eaip-fetch'), {'icao': 'LFZZ'}))
            real = jobs.start
            jobs.start = lambda *a, **k: held
            try:
                c.eq((jobs.resume_tick(), len(jobs.queue), jobs.queue[0]['key'] if jobs.queue else None), (None, 1, ('proc', 'eaip-fetch')), 'a « busy » keeps its entry at the head, as before', what='busy kept')
            finally:
                jobs.start = real
        finally:
            P._AUTO.clear()
            P._AUTO_RUN[0] = None
            _ended(jobs.cur, *jobs.reads.values())


@case('K2988', "a gesture that starts the SAME read as an entry waiting in the queue (a ceded automatic read of the procedures of a terrain, `proc/eaip-fetch`, put back by the launcher) fills that entry: the entry leaves the queue, the page that followed it reads `resumedAs` the gesture, and the resume then starts NOTHING: ONE read of the SIA for one resume, never two (`Jobs.start` absorbs for a gesture as it did for a resumed start)",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, « le geste reprend l'office », piece 1): « jamais deux lectures du SIA pour une reprise, avec un cas dédié » ; the rule of 20 Dec: the launcher never refuses a gesture")
def k2988(c):
    import importlib
    J, _ = _imports()
    P = importlib.import_module('regen.proc')
    P._AUTO.clear()
    P._AUTO_RUN[0] = None
    ran = []
    check = lambda a: {'icao': a['icao'].strip().upper()} if isinstance(a, dict) and set(a) == {'icao'} and isinstance(a['icao'], str) else None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('proc', 'eaip-fetch'): (lambda job, a, ctx: ran.append(a['icao']) or {'ok': True}, check)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False, resume_quiet_s={('proc', 'eaip-fetch'): 0.0})
        try:
            jobs.queue.append({'key': ('proc', 'eaip-fetch'), 'args': {'icao': 'LFZZ'}, 'author': 'TST', 'tries': 1, 'born': jobs.clock(), 'origin': 'JCEDED', 'why': '', 'screen': ''})
            with jobs.lock:
                jobs._settle('JCEDED', queued=True)
            gest = jobs.start('proc', 'eaip-fetch', {'icao': 'lfzz'}, author='TST')      # the pilot's gesture: no `auto`, the same terrain
            c.eq((gest.get('ok'), len(jobs.queue)), (True, 0), 'the gesture starts and the waiting entry of the same read is gone from the queue', what='absorbed')
            c.eq((jobs.ceded.get('JCEDED', {}).get('queued'), jobs.ceded.get('JCEDED', {}).get('resumedAs') == gest.get('job')), (False, True), 'the page that followed the ceded read reads « resumedAs » the gesture: it follows it, nobody waits for a second read', what='followed')
            jobs.cur and jobs.cur.thread and jobs.cur.thread.join(3)
            ticks = [jobs.resume_tick() for _ in range(3)]
            jobs.cur and jobs.cur.thread and jobs.cur.thread.join(3)
            c.eq((ticks, ran), ([None, None, None], ['LFZZ']), 'the resume starts nothing: the terrain was read ONCE (the gesture), never a second time for the same resume', what='one read')
        finally:
            P._AUTO.clear()
            P._AUTO_RUN[0] = None
            _ended(jobs.cur, *jobs.reads.values())


@case('K2989', "the absorption of a waiting entry by a gesture (K2988) takes ONLY the entry of the same verb AND the same arguments: an entry of another terrain or of another verb stays queued with its page still waiting; a gesture that is refused (« busy ») takes nothing; a gesture on a verb with no entry changes nothing in the queue",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, « le geste reprend l'office », piece 1): the entry of another read must not be lost by a gesture that is not its own")
def k2989(c):
    import importlib
    J, _ = _imports()
    P = importlib.import_module('regen.proc')
    P._AUTO.clear()
    P._AUTO_RUN[0] = None
    ran = []
    gate = threading.Event()
    check = lambda a: {'icao': a['icao'].strip().upper()} if isinstance(a, dict) and set(a) == {'icao'} and isinstance(a['icao'], str) else None

    def slow(job, a, ctx):
        end = time.monotonic() + 10
        while not (gate.is_set() or job.cancelled()) and time.monotonic() < end:
            time.sleep(0.01)
        return {'ok': True}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('proc', 'eaip-fetch'): (lambda job, a, ctx: ran.append(a['icao']) or {'ok': True}, check),
                       ('hold', 'run'): (slow, lambda a: a if isinstance(a, dict) else None),
                       ('other', 'run'): (lambda job, a, ctx: {'ok': True}, lambda a: a if isinstance(a, dict) else None)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False, resume_quiet_s={('proc', 'eaip-fetch'): 0.0})
        entry = lambda key, args, origin: {'key': key, 'args': args, 'author': 'TST', 'tries': 1, 'born': jobs.clock(), 'origin': origin, 'why': '', 'screen': ''}
        try:
            jobs.queue.append(entry(('proc', 'eaip-fetch'), {'icao': 'LFZY'}, 'JOTHER'))      # another terrain
            jobs.queue.append(entry(('other', 'run'), {'icao': 'LFZZ'}, 'JVERB'))      # another verb, the same arguments
            with jobs.lock:
                jobs._settle('JOTHER', queued=True)
                jobs._settle('JVERB', queued=True)
            gest = jobs.start('proc', 'eaip-fetch', {'icao': 'LFZZ'}, author='TST')
            jobs.cur and jobs.cur.thread and jobs.cur.thread.join(3)
            c.eq((gest.get('ok'), sorted(e['origin'] for e in jobs.queue), jobs.ceded['JOTHER'].get('queued'), jobs.ceded['JVERB'].get('queued')), (True, ['JOTHER', 'JVERB'], True, True), 'a gesture on LFZZ takes neither the entry of LFZY nor the entry of another verb: both stay queued, their pages still wait', what='only the same')
            held = jobs.start('hold', 'run', {}, author='TST')
            c.eq(held.get('ok'), True, 'a gesture on another verb holds the place', what='hold')
            jobs.queue.append(entry(('proc', 'eaip-fetch'), {'icao': 'LFZZ'}, 'JSAME'))
            with jobs.lock:
                jobs._settle('JSAME', queued=True)
            busy = jobs.start('proc', 'eaip-fetch', {'icao': 'LFZZ'}, author='TST', auto=True)      # refused (the place is taken): it fills nothing
            c.eq((busy.get('status'), busy.get('reason'), 'JSAME' in [e['origin'] for e in jobs.queue], jobs.ceded['JSAME'].get('queued')), (409, 'busy', True, True), 'a start that is REFUSED (« busy ») takes nothing: the entry is still queued and its page still waits', what='refused takes nothing')
            lone = jobs.start('other', 'run', {'x': 1}, author='TST')
            c.eq(sorted(e['origin'] for e in jobs.queue), ['JOTHER', 'JSAME', 'JVERB'], 'a gesture on a verb that has no entry changes nothing in the queue', what='no entry')
        finally:
            gate.set()
            P._AUTO.clear()
            P._AUTO_RUN[0] = None
            _ended(jobs.cur, *jobs.reads.values())


@case('K3042', "the automatic update of ONE country (`base/update` with `auto: true`, what the flight needs of it): `auto_allowed` takes the EXACT form { zones: [two lowercase letters], personal: [], fetch: true, ead: false, slices: [names of the closed list, in its order] } and nothing else: no `nat` in that form, no EAD, no personal source, no download turned off, and NO whole country (without `slices` the form is refused, as are an unknown slice, a slice that has its own verb, a repeated one, an unordered list); the zone nat keeps its own form; the other verbs are unchanged and base/update has resume bounds of its own",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, « ce dont le vol a besoin », decision 1): « sans `slices`, prendre d'office le pays entier d'un pays traversé est refusé »; Sécurisation: the closed list is judged on the NORMALISED arguments, never an Exception")
def k3042(c):
    import importlib
    J, _ = _imports()
    A = importlib.import_module('regen_auto')
    ok = {'zones': ['nl'], 'personal': [], 'fetch': True, 'ead': False, 'slices': ['spaces', 'airways']}
    c.eq(J.auto_allowed(('base', 'update'), ok), True, 'one country, no personal source, fetch, no EAD, two slices: allowed', what='country')
    c.eq(J.auto_allowed(('base', 'update'), {'zones': ['nat'], 'personal': [], 'fetch': True}), True, 'the zone nat keeps its own form', what='nat')
    refused = {
        'nat in the country form': {**ok, 'zones': ['nat']}, 'three letters': {**ok, 'zones': ['cyn']}, 'uppercase': {**ok, 'zones': ['NL']}, 'two zones': {**ok, 'zones': ['nl', 'be']},
        'a personal source': {**ok, 'personal': ['faa']}, 'no download': {**ok, 'fetch': False}, 'EAD absent': {k: v for k, v in ok.items() if k != 'ead'},
        'EAD true': {**ok, 'ead': True}, 'an extra key': {**ok, 'x': 1}, 'zone not a list': {**ok, 'zones': 'nl'}, 'empty zones': {**ok, 'zones': []},
        'the whole country (no slices)': {k: v for k, v in ok.items() if k != 'slices'}, 'empty slices': {**ok, 'slices': []}, 'an unknown slice': {**ok, 'slices': ['tout']},
        'a slice with its own verb': {**ok, 'slices': ['pelicandromes']}, 'a repeated slice': {**ok, 'slices': ['airways', 'airways']}, 'slices out of order': {**ok, 'slices': ['airways', 'spaces']},
        'slices not a list': {**ok, 'slices': 'airways'}}
    c.eq({k: J.auto_allowed(('base', 'update'), v) for k, v in refused.items()}, {k: False for k in refused}, 'every other form is an ordinary job, never `auto`', what='refused forms')
    c.eq((A.country_form(ok), A.country_form(None), A.country_form({})), (True, False, False), 'the shape test is pure and answers false to what is not an object', what='shape')
    c.eq((J.auto_allowed(('base', 'build'), ok), J.auto_allowed(('base', 'fetch'), ok), J.auto_allowed(('proc', 'eaip-fetch'), {'icao': 'LFZZ'})), (False, False, True), 'the other verbs are unchanged', what='others')
    c.eq(J.RESUME_BOUNDS.get(('base', 'update')), (8, 3600), 'base/update has resume bounds of its own: a country starts again at each cession, five cessions in fifteen minutes would not do', what='bounds')
    J.load_verbs()
    cu, cf = J.REGISTRY[('base', 'update')][1], J.REGISTRY[('base', 'fetch')][1]
    c.eq((cu({'zones': ['ee'], 'slices': ['airways', 'spaces']}), cf({'zones': ['ee'], 'slices': ['airways', 'spaces']})),
         ({'zones': ['ee'], 'personal': [], 'fetch': True, 'slices': ['spaces', 'airways']}, {'zones': ['ee'], 'personal': [], 'slices': ['spaces', 'airways']}), 'update and fetch take `slices`, put in the order of the closed list', what='accepted')
    c.eq((cu({'zones': ['ee'], 'slices': ['tout']}), cf({'zones': ['ee'], 'slices': []}), cf({'zones': ['ee'], 'slices': ['fra-rad']}), J.REGISTRY[('base', 'build')][1]({'zones': ['ee'], 'slices': ['airways']})),
         (None, None, None, None), 'a slice outside the list is a 400; base/build takes none (the build is local, the whole zone from the files present)', what='closed')


@case('K3043', "the memory of the stops of the automatic reads is ONE and its key is (country, SLICE, cycle): the update of a country asks the SAME table as the reads of the procedures (regen/proc.py `_AUTO`, `_AUTO_RUN`): a country not yet read may start (marked « in progress »), a second automatic read is refused while it runs, a cession is no failure, a first failure is replayed once, a second closes THAT slice for the session and the other slices stay open, a slice taken is never asked again for the cycle (a gesture fills the memory too), a new cycle is another key, a country whose package is put by hand is refused with `manual`",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, decisions 2 and 5): « UNE seule mémoire des arrêts d'office », the key (pays, tranche, cycle); auto-refused, auto-limit, manual, real failure")
def k3043(c):
    import importlib
    J, _ = _imports()
    J.load_verbs()
    P = importlib.import_module('regen.proc')
    data = tempfile.mkdtemp(prefix='k3043-')
    cy = '2026-12-24'
    fail = lambda z: {'ok': False, 'fetched': {'ok': False, 'failed': [{'zone': z, 'source': 'openaip', 'error': 'network'}]}}
    done = lambda z: {'ok': True, 'fetched': {'ok': True, 'failed': []}, 'after': {z: {'state': 'waiting'}}}
    try:
        P._AUTO.clear()
        P._AUTO_REQ.clear()
        P._AUTO_RUN[0] = None
        c.eq(P.country_claim(data, 'ee', ['spaces'], cy), None, 'a country not read yet: taken', what='first')
        c.eq((P.country_claim(data, 'lv', ['spaces'], cy), P.auto_reason(data, 'LFZZ', cy)), ('auto-running', 'auto-running'), 'one automatic read at a time: while the country runs, another country and a read of procedures are refused', what='one at a time')
        c.eq(P._AUTO_RUN[0][0], P._zone_key(data, 'ee', cy), 'the mark « in progress » is the SAME one that the procedures use (a single table)', what='shared mark')
        P._AUTO_RUN[0] = None
        P._country_note(data, 'ee', ['spaces'], True, {'ok': False, 'reason': 'cancelled'}, True, True)
        c.eq(P._country_todo(data, 'ee', ['spaces'], cy), (['spaces'], None), 'a read ceded to a gesture or cancelled is no failure: the slice can be asked again', what='cession')
        P._country_note(data, 'ee', ['airways'], True, {'ok': False, 'reason': 'cancelled'}, True, True)
        P._country_note(data, 'ee', ['airways'], True, {'ok': False, 'reason': 'cancelled'}, True, True)
        c.eq((P._country_todo(data, 'ee', ['spaces'], cy), P._country_todo(data, 'ee', ['airways'], cy)), ((['spaces'], None), ([], 'auto-gave-up')), 'a slice cut TWICE by a gesture in one session no longer starts by itself; the other slice is untouched, and a cut is no failure', what='two cuts')
        P._AUTO.pop(P._slice_key(data, 'ee', 'airways', cy), None)
        P._country_note(data, 'ee', ['spaces', 'airways'], True, fail('ee'), True, False)
        c.eq(P._country_todo(data, 'ee', ['spaces'], cy), (['spaces'], None), 'a first failure: replayed once', what='first failure')
        P._country_note(data, 'ee', ['spaces'], True, fail('ee'), True, False)
        c.eq((P._country_todo(data, 'ee', ['spaces'], cy), P._country_todo(data, 'ee', ['spaces', 'airways'], cy)), (([], 'auto-gave-up'), (['airways'], None)), 'a second failure closes THAT slice for the session of the launcher: the other slice of the same country stays open', what='second failure')
        c.eq(P._country_todo(data, 'ee', ['spaces'], '2027-01-21'), (['spaces'], None), 'a new cycle is another key: asked again', what='new cycle')
        P._country_note(data, 'lv', ['spaces'], True, done('lv'), True, False)
        c.eq((P._country_todo(data, 'lv', ['spaces'], cy), P._country_todo(data, 'lv', ['spaces', 'airways'], cy)), (([], 'auto-nothing'), (['airways'], None)), 'a slice taken is never asked again for the cycle; one that was not taken is', what='held')
        P._country_note(data, 'is', ['airways'], True, done('is'), False, False)
        c.eq(P._country_todo(data, 'is', ['airways'], cy), ([], 'auto-nothing'), 'a GESTURE that took the slice fills the memory too: no second read of it', what='gesture fills')
        P._country_note(data, 'pt', ['spaces', 'airways'], False, {'ok': True, 'after': {'pt': {'state': 'up-to-date'}}}, False, False)
        c.eq(P._country_todo(data, 'pt', ['spaces', 'airways'], cy), ([], 'auto-nothing'), 'a gesture on the WHOLE country that leaves it up to date holds every slice', what='whole country')
        c.eq(P._country_todo(data, 'nl', ['spaces'], cy), (['spaces'], None), 'a country whose package is put by hand (the NL one) takes what a download without licence gives (openAIP): `manual` is told PER SLICE (regen/slices.py left), never keeps the country out', what='manual per slice')
        c.eq(sorted(k[2] for k in P._AUTO), ['zone:ee:airways', 'zone:ee:spaces', 'zone:is:airways', 'zone:lv:spaces', 'zone:pt:airways', 'zone:pt:spaces'],
             'the slices are in the table of the procedures, each under its own key (one memory)', what='one table')
        P._AUTO.clear()
        c.eq(P._country_todo(data, 'lv', ['spaces'], cy), (['spaces'], None), 'clearing the table (a new session) opens everything', what='new session')
    finally:
        P._AUTO.clear()
        P._AUTO_REQ.clear()
        P._AUTO_RUN[0] = None
        shutil.rmtree(data, ignore_errors=True)


@case('K3045', "the safety ceiling of the automatic takes counts REQUESTS per site and per slice, on the closed list (regen/slices.py REQUEST_LIMIT): what a start plans is one request per layer of a source by layers (openAIP: one layer gives one slice) and the sites of the source (net_hosts.BASE_SOURCES), counted when a start is taken; the start that would pass the limit for one site and one slice is refused with `auto-limit` and counts nothing, a start of another slice is not stopped by it; a loop over every known country is stopped at the limit; the plan itself takes only the layers of the slices (never the whole country, never a source that is not in the closed tables)",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="Sécurisation (24 Dec 2026, P1): the count of requests per slice and per site exists BEFORE any caller sends `auto` for a country; the limit is sized on a real long flight and refuses with a closed word")
def k3045(c):
    import importlib
    J, _ = _imports()
    J.load_verbs()
    P = importlib.import_module('regen.proc')
    SL = importlib.import_module('regen.slices')
    B = importlib.import_module('regen.base_sources')
    import net_hosts
    cat = B.SOURCES
    ee = B.sources_of('ee')
    c.eq(SL.plan(ee, cat, ['spaces']), {'openaip': ('asp',)}, 'a country of openAIP only: the slice « spaces » is ONE layer (asp), never the four', what='plan layer')
    c.eq(SL.plan(ee, cat, ['spaces', 'airways']), {'openaip': ('asp', 'nav')}, 'two slices, two layers, in the order of the source (the airports and the VFR points of openAIP are no slice)', what='plan two')
    c.eq(SL.plan(B.sources_of('us'), cat, ['spaces']), {'faa': ('sua', 'mtr'), 'faaclass': ('class',), 'openaip': ('asp',)}, 'the FAA gives the special-use and military airspace by its own layers (sua, mtr), the classes by faaclass', what='plan faa')
    c.eq(SL.plan(B.sources_of('de'), cat, ['airways']), {'dfs': ('Routes', 'Waypoints', 'Navaids'), 'openaip': ('nav',)}, 'DFS is served by sets: the three of the routes are one slice, the airspace set is not taken for it', what='plan dfs')
    c.eq(SL.plan(B.sources_of('de'), cat, ['spaces']), {'dfs': ('Airspace',), 'openaip': ('asp',)}, 'and the airspace set alone for the spaces', what='plan dfs spaces')
    c.eq((SL.manual(B.sources_of('fr'), cat), SL.manual(B.sources_of('nl'), cat), SL.manual(ee, cat)), (True, True, False), 'a package put by hand is told by `manual`; openAIP alone does not', what='manual')
    c.eq(SL.requests(ee, cat, net_hosts.BASE_SOURCES, ['spaces']), {('s3.openaip.net', 'spaces'): 1}, 'the plan counts one request for one site and one slice', what='requests')
    try:
        P._AUTO.clear()
        P._AUTO_REQ.clear()
        P._AUTO_RUN[0] = None
        data = tempfile.mkdtemp(prefix='k3045-')
        zones = [z for z in B.zone_ids() if re.fullmatch(r'[a-z]{2}', z) and z != 'nat' and not SL.manual(B.sources_of(z), cat) and set(B.sources_of(z)) <= {'openaip', 'mora', 'xplane'}]
        c.ok(len(zones) > SL.REQUEST_LIMIT + 5, f'{len(zones)} zones of openAIP only', 'enough countries to pass the limit with a loop')
        taken = []
        for z in zones:
            why = P.country_claim(data, z, ['spaces'])
            P._AUTO_RUN[0] = None
            if why is not None:
                break
            taken.append(z)
        c.eq((len(taken), why, P._AUTO_REQ), (SL.REQUEST_LIMIT, 'auto-limit', {('s3.openaip.net', 'spaces'): SL.REQUEST_LIMIT}), 'a loop over the known countries is stopped at the limit, and the refused start counts nothing', what='loop')
        c.eq(P.country_claim(data, zones[-1], ['airways']), None, 'another slice has its own count: it is not stopped by the limit of the first', what='other slice')
        c.eq(SL.REQUEST_LIMIT, 40, 'the limit is the one written beside its reason (twelve countries of a long flight, three flights)', what='value')
    finally:
        P._AUTO.clear()
        P._AUTO_REQ.clear()
        P._AUTO_RUN[0] = None
        shutil.rmtree(data, ignore_errors=True)


@case('K3047', "what a country gives to the automatic take, slice by slice (regen/slices.py, the table of AeroDB of 24 Dec 2026): a source served as ONE block (enr51, the five pages of routes of the SIA with ENR 5.1) is taken only when EVERYTHING it carries is wanted (France: both slices, never one alone), a country with a package put by hand takes only its own sources (never the generic openAIP layers: the Netherlands and the United Kingdom stay `manual`), a slice whose only source is under licence is told `not-personal` even when openAIP gives its beacons (the box of personal use is the pilot's: `personal` is NEVER an argument of the automatic form, the door), UK Mil is in no table, and the DFS fetch takes the sets asked (`kinds`) and no other",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, decisions 5 and 6, and the relay's correction: `not-personal`, the word that exists for the same cause in the procedures of the United Kingdom): « une couche ne part d'office que si la source la sert à part » ; « personal reste un argument REFUSÉ d'office, et UN CAS l'affirme »")
def k3047(c):
    import importlib
    J, _ = _imports()
    SL = importlib.import_module('regen.slices')
    B = importlib.import_module('regen.base_sources')
    A = importlib.import_module('regen_auto')
    cat = B.SOURCES
    fr, nl, gb, no, es, de = (B.sources_of(z) for z in ('fr', 'nl', 'gb', 'no', 'es', 'de'))
    c.eq(SL.plan(fr, cat, ['airways']), {'enr51': None, 'openaip': ('nav',)}, 'France, airways: enr51 (download, no licence: the five pages of routes of the SIA) IS taken, the zip `sia` (a package put by hand) is NOT: `manual` keeps out the package, never the country', what='France airways')
    c.eq(('sia' in SL.plan(fr, cat, ['airways', 'spaces']), 'sia' in B.sources_of('fr'), cat['sia']['kind']), (False, True, 'manual'), 'the package by hand is in the country and is never in a plan', what='sia kept out')
    c.eq((SL.left(fr, cat, ['airways']), SL.left(fr, cat, ['spaces']), SL.left(nl, cat, ['spaces', 'airways']), SL.left(gb, cat, ['spaces'])), ({}, {'spaces': 'manual'}, {'spaces': 'manual', 'airways': 'manual'}, {'spaces': 'manual'}),
         'what is left is told PER SLICE with the closed word `manual`: a slice whose only taker is the generic openAIP layer in a country with a package by hand is taken but not told done (the package is missing); enr51 gives France its airways; UK Mil is in no table', what='manual left')
    c.eq((SL.takeable(no, cat, ['spaces', 'airways']), SL.left(no, cat, ['spaces', 'airways']), SL.left(es, cat, ['spaces', 'airways'])), (['spaces', 'airways'], {'airways': 'not-personal'}, {'airways': 'not-personal'}), 'Norway, Spain: the beacons and the airspace of openAIP are taken, the routes (a source under licence) are left with the word `not-personal`', what='not personal')
    c.eq(SL.left(de, cat, ['spaces', 'airways']), {}, 'Germany needs no box: DFS is free and served by sets', what='dfs free')
    c.eq(SL.SLICES, ('spaces', 'airways', 'heliports', 'procedures', 'ground_vfr', 'fra-rad', 'pelicandromes'), 'the closed list of the names is exact (the layers of Data and the two takes with a verb of their own): never a free slice', what='names')
    c.eq(sorted(k for k in SL.PERSONAL if k not in cat or cat[k]['kind'] != 'download' or not cat[k]['personal']), [], 'every source named under licence is a source of the catalogue, downloaded, personal', what='personal in catalogue')
    c.eq(sorted(s for s in {s for (s, _l) in SL.LAYERS} | set(SL.WHOLE) if s not in cat or cat[s]['kind'] != 'download' or cat[s]['personal']), [], 'and so is every source of the tables of what is taken: a download without licence of the catalogue', what='tables in catalogue')
    J.load_verbs()
    P = importlib.import_module('regen.proc')
    P._AUTO.clear()
    P._country_note('/nonexistent-k3047', 'fr', ['airways'], True, {'ok': True, 'fetched': {'ok': True, 'failed': []}}, True, False)
    c.eq(sorted(k[2] for k in P._AUTO), ['zone:fr:airways'], 'the block of the SIA taken for the airways holds the airways ONLY: its spaces are the zones P, R and D, not the controlled airspaces (PARTIAL), the slice stays to take', what='block held')
    P._AUTO.clear()
    P._country_note('/nonexistent-k3047', 'fr', ['airways'], True, {'ok': False, 'fetched': {'ok': False, 'failed': [{'zone': 'fr', 'source': 'enr51', 'error': 'network'}]}}, True, False)
    c.eq(sorted(k[2] for k in P._AUTO), ['zone:fr:airways'], 'and a failed block holds nothing it did not give (the other slice is not told done)', what='block failed')
    P._AUTO.clear()
    form = {'zones': ['no'], 'personal': [], 'fetch': True, 'ead': False, 'slices': ['spaces', 'airways']}
    c.eq((A.country_form(form), A.country_form({**form, 'personal': ['avinor']}), J.auto_allowed(('base', 'update'), {**form, 'personal': ['avinor']})), (True, False, False), 'THE DOOR: `personal` is never part of the automatic form; opening it means changing this case, a review of Sécurisation and the word of the user', what='door')
    c.eq(sorted(set(A.CLOSED)), ['auto-gave-up', 'auto-invalid', 'auto-limit', 'auto-nothing', 'auto-running', 'manual', 'not-personal'], 'the closed words of the refusal', what='closed words')
    import aero_fetch
    seen = []
    orig = aero_fetch.get
    aero_fetch.get = lambda url, *a, **k: (seen.append(url), (_ for _ in ()).throw(OSError('simulated')))[1]
    try:
        files, errors = aero_fetch.dfs('/nonexistent-data-dir', kinds=('Airspace',))
    finally:
        aero_fetch.get = orig
    c.eq((len(seen), files), (1, []), 'the DFS fetch goes to its metadata once and, with no metadata, takes no set', what='dfs kinds')
    c.eq(aero_fetch.dfs.__code__.co_varnames[:2], ('data', 'kinds'), 'its `kinds` argument exists (the sets asked; without it, all)', what='dfs signature')


@case('K3080', "the cession of a download is bounded by ONE BLOCK, not by the file: with the hook of the job (`aero_fetch.cancelling`), the body of a response is read by blocks of 64 Ko and the question « is the job cancelled? » is asked before each one; a cancelled job stops at the next block and writes nothing; outside the hook nothing changes; and in Jobs.start a download of the automatic update that is going on gives way to a gesture started one second later, which is never told « busy » (the update is cut at its next block and put back in the queue)",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, decision 2): « un `cancel` testé entre les blocs du téléchargement ; un téléchargement d'office long, et un geste à +1 s : le geste passe sans « occupé ». Le délai est borné par un bloc, pas par le fichier »")
def k3080(c):
    import importlib
    J, _ = _imports()
    J.load_verbs()
    import aero_fetch as AF
    P = importlib.import_module('regen.proc')
    B = importlib.import_module('regen.base_state')

    class Slow:
        """A response that gives 64 Ko every 20 ms, up to 12 Mo: a download that lasts four seconds."""
        headers = {}

        def __init__(self):
            self.reads = 0

        def read1(self, n):
            self.reads += 1
            time.sleep(0.02)
            return b'x' * n if self.reads < 192 else b''
        read = read1
    r = Slow()
    seen = []
    with AF.cancelling(lambda: seen.append(1) or len(seen) > 3):
        try:
            AF._body(r)
            out = 'returned'
        except AF.Cancelled:
            out = 'cancelled'
    c.eq((out, r.reads), ('cancelled', 3), 'the hook is asked before each block of 64 Ko: the third block is the last one read, nothing is returned', what='bounded by a block')
    r2 = Slow()
    r2.reads = 190
    c.eq(len(AF._body(r2)), AF.CHUNK, 'outside the hook the body is read as before, by blocks of CHUNK', what='no hook')
    c.eq(getattr(AF._cut, 'fn', None), None, 'and the hook is gone after the block', what='hook released')
    gate, started = threading.Event(), threading.Event()
    P._AUTO.clear()
    P._AUTO_REQ.clear()
    P._AUTO_RUN[0] = None

    def update(job, a, ctx):
        started.set()
        try:
            with AF.cancelling(job.cancelled):
                AF._body(Slow())
        except AF.Cancelled:
            return {'ok': False, 'reason': 'cancelled'}
        return {'ok': True, 'fetched': {'ok': True, 'failed': []}}
    check = lambda a: ({'zones': a['zones'], 'personal': a.get('personal', []), 'fetch': a.get('fetch', True), 'ead': False, **({'slices': a['slices']} if a.get('slices') else {})}
                       if isinstance(a, dict) and isinstance(a.get('zones'), list) else None)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'update'): (B._country_noted(update), check), ('gesture', 'run'): (lambda job, a, ctx: {'ok': True}, lambda a: a if isinstance(a, dict) else None)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False, resume_quiet_s={('base', 'update'): 0.0})
        body = {'zones': ['ee'], 'personal': [], 'fetch': True, 'ead': False, 'slices': ['spaces']}
        try:
            first = jobs.start('base', 'update', body, author='TST', page_auto=True)
            c.eq(first.get('ok'), True, 'the long automatic download starts', what='starts')
            c.ok(started.wait(3), '', 'and runs')
            time.sleep(1.0)
            t0 = time.monotonic()
            gest = jobs.start('gesture', 'run', {}, author='TST')
            took = time.monotonic() - t0
            c.eq((gest.get('ok'), took < 2.0), (True, True), f'a gesture one second later passes at once, never « busy » (it waited {took:.2f} s, the download would have lasted four)', what='gesture passes')
            view = jobs.view(first.get('job'))
            c.eq((view.get('state'), view.get('yielded'), len(jobs.queue)), ('cancelled', True, 1), 'the update was cut at its next block and put back in the queue', what='cut')
            c.eq(P._country_todo(data, 'ee', ['spaces'], None), (['spaces'], None), 'a cut is no failure and counts ONE interruption of the slice', what='one cut')
        finally:
            gate.set()
            P._AUTO.clear()
            P._AUTO_REQ.clear()
            P._AUTO_RUN[0] = None
            _ended(jobs.cur, *jobs.reads.values())


@case('K3044', "the automatic update of ONE country gives way to the pilot's gesture and never stops it (Jobs.start, the cession that exists), and takes only what is left to take: an `auto` update of a country runs on the slices that are not yet taken (the verb sees the narrowed list), a gesture on another verb takes the place at once (the update is put back in the queue, ceded, not failed, its mark cleared and the memory untouched), a gesture update of the same country is never refused and fills the waiting entry, a slice taken is REFUSED to `auto` with `auto-refused`, a gesture on it is still never refused, an `auto` update of a country WITHOUT `slices` is refused (never turned into a gesture), a country of a package by hand gets `manual`",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the rule of 16 Dec 2026 (the launcher never refuses an individual gesture) and the ergonomist (24 Dec 2026): « Sans cession, le lot ne se pose pas »; « sans slices, le pays entier d'office est refusé »")
def k3044(c):
    import importlib
    J, _ = _imports()
    J.load_verbs()
    P = importlib.import_module('regen.proc')
    B = importlib.import_module('regen.base_state')
    P._AUTO.clear()
    P._AUTO_REQ.clear()
    P._AUTO_RUN[0] = None
    gate, started, seen = threading.Event(), threading.Event(), []

    def update(job, a, ctx):
        z = a['zones'][0]
        seen.append(list(a.get('slices') or []))
        started.set()
        end = time.monotonic() + 10
        while not (gate.is_set() or job.cancelled()) and time.monotonic() < end:
            time.sleep(0.01)
        return {'ok': False, 'reason': 'cancelled'} if job.cancelled() else {'ok': True, 'fetched': {'ok': True, 'failed': []}, 'after': {z: {'state': 'waiting'}}}
    check = lambda a: ({'zones': [z.strip().lower() for z in a['zones']], 'personal': a.get('personal', []), 'fetch': a.get('fetch', True), **({} if a.get('ead', True) else {'ead': False}), **({'slices': a['slices']} if a.get('slices') else {})}
                       if isinstance(a, dict) and isinstance(a.get('zones'), list) else None)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'update'): (B._country_noted(update), check), ('gesture', 'run'): (lambda job, a, ctx: {'ok': True}, lambda a: a if isinstance(a, dict) else None)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False, resume_quiet_s={('base', 'update'): 0.0})
        body = {'zones': ['ee'], 'personal': [], 'fetch': True, 'ead': False, 'slices': ['spaces', 'airways']}
        try:
            P._country_note(data, 'ee', ['airways'], True, {'ok': True, 'fetched': {'ok': True, 'failed': []}}, False, False)
            first = jobs.start('base', 'update', body, author='TST', page_auto=True)
            c.eq(first.get('ok'), True, 'the automatic update of a country starts', what='starts')
            c.ok(started.wait(3), '', 'and runs')
            c.eq((seen, jobs.cur.auto, P._AUTO_RUN[0] is not None), ([['spaces']], True, True), 'it takes only the slice not taken yet (the verb sees the narrowed list), is `auto` and marked « in progress »', what='narrowed')
            other = jobs.start('base', 'update', {**body, 'zones': ['lv']}, author='TST', page_auto=True)
            c.eq((other.get('ok'), other.get('status')), (False, 409), 'a second automatic country while one runs is refused (the place is taken)', what='second')
            gest = jobs.start('gesture', 'run', {}, author='TST')
            c.eq(gest.get('ok'), True, 'a gesture on another verb takes the place at once: never « busy » to a touch', what='gesture')
            view = jobs.view(first.get('job'))
            c.eq((view.get('state'), view.get('yielded'), len(jobs.queue), P._AUTO_RUN[0]), ('cancelled', True, 1, None), 'the update gave way: put back in the queue, ceded not failed, and its mark is cleared', what='ceded')
            c.eq(P._country_todo(data, 'ee', ['spaces'], None), (['spaces'], None), 'a cession is no failure in the memory', what='cession not failure')
            jobs.cur and jobs.cur.thread and jobs.cur.thread.join(3)
            gate.set()
            again = jobs.start('base', 'update', body, author='TST')
            c.eq((again.get('ok'), len(jobs.queue)), (True, 0), 'a gesture update of the same country is never refused and fills the waiting entry (one read for one resume)', what='gesture absorbs')
            jobs.cur and jobs.cur.thread and jobs.cur.thread.join(3)
            c.eq(P._country_todo(data, 'ee', ['spaces', 'airways'], None), ([], 'auto-nothing'), 'the gesture took both slices: the memory holds them for the cycle', what='held')
            refused = jobs.start('base', 'update', body, author='TST', page_auto=True)
            c.eq((refused.get('ok'), refused.get('status'), refused.get('reason')), (False, 409, 'auto-nothing'), 'an automatic update of slices all taken is REFUSED with the closed word, never turned into a gesture', what='refused')
            gest2 = jobs.start('base', 'update', body, author='TST')
            c.eq(gest2.get('ok'), True, 'and a gesture on it is still never refused', what='gesture still ok')
            jobs.cur and jobs.cur.thread and jobs.cur.thread.join(3)
            whole = jobs.start('base', 'update', {k: v for k, v in body.items() if k != 'slices'}, author='TST', page_auto=True)
            c.eq((whole.get('ok'), whole.get('status'), whole.get('reason')), (False, 409, 'auto-invalid'), 'an `auto` update WITHOUT `slices` (the whole country) is refused, never turned into a gesture', what='whole refused')
        finally:
            gate.set()
            P._AUTO.clear()
            P._AUTO_REQ.clear()
            P._AUTO_RUN[0] = None
            _ended(jobs.cur, *jobs.reads.values())


@case('K3040', "Données, the follow of a job (modules/data/follow.js, onView): the view that the frame emits ONCE when a job is ceded to a gesture (`{ state: 'waiting', yielded: true, job }`, no step, done or total; frame/lib/launcher.js) is IGNORED: it is neither an operation nor the end of another, so it does not replace « the other operation » that the screen knows (`S.other`), does not touch the card of the running operation and raises nothing; the rule of the contract: a state that the caller does not know is ignored",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, through the relay; Frame's piece a7797d6004): « avec un relevé 'waiting', viewOp(v) est nul, et S.other = v écraserait l'autre opération connue »")
def k3040(c):
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
const F = await import('./modules/data/follow.js');
const running = { id: 'J1', mark: 1 };
const me = { ctx: { level: 3, lang: () => 'fr', t: r => String(r), notify() {} }, other: { id: 'KNOWN' }, run: null, busy: { running }, xp: {}, pub: {} };
ST.setState(me);
let err = null;
try { F.onView(me, { state: 'waiting', yielded: true, id: 'J1' }); } catch (e) { err = String(e).slice(0, 200); }
console.log(JSON.stringify({ err, other: me.other, same: me.busy.running === running, mark: me.busy.running.mark, run: me.run }));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=90)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-600:], 'the block runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(out, {'err': None, 'other': {'id': 'KNOWN'}, 'same': True, 'mark': 1, 'run': None}, 'a « waiting » view of a ceded job changes nothing on the screen: « the other operation » is kept, the card of the running operation is the same object, nothing is raised, no run is begun', what='ignored')


@case('K3041', "Atmosphere, the world build line (modules/atmosphere/world_build.js): the view that the frame emits ONCE when the build is ceded to a gesture (`{ state: 'waiting', yielded: true }`, no count) is IGNORED: the gauge keeps its last value (3 of 25 stays 3 of 25: neither reset to 0 nor painted again), and the next real count still moves it; the rule of the contract: a state that the caller does not know is ignored",
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (24 Dec 2026, through the relay; Frame's piece a7797d6004): « un relevé 'waiting' arrive sans compte, avec n=0 et total=0 : la jauge serait remise à zéro et repeinte » ; « la jauge garde sa dernière valeur, avec un cas par appelant »")
def k3041(c):
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
globalThis.document = { visibilityState: 'hidden', addEventListener() {}, removeEventListener() {} };      // the block asks the world weather once the screen is shown: hidden here, it only waits
const W = await import('./modules/atmosphere/world_build.js');
const box = { innerHTML: '', hidden: true, writes: 0, addEventListener() {} };
let html = '';
Object.defineProperty(box, 'innerHTML', { get: () => html, set: v => { html = v; box.writes++; } });
const seen = [];
let release = null;
const launcher = { job: async (route, body, o) => {
  o.onProgress({ done: 3, total: 25 });
  seen.push([wb.state.n, wb.state.total, box.writes]);
  o.onProgress({ state: 'waiting', yielded: true, id: 'J1' });
  seen.push([wb.state.n, wb.state.total, box.writes]);
  o.onProgress({ done: 4, total: 25 });
  seen.push([wb.state.n, wb.state.total, box.writes]);
  return { ok: true, state: 'done', result: { ok: true, built: Date.now() / 1000 } };
} };
const ctx = { weather: { world: async () => ({ built: Date.now() / 1000 }) }, launcher, notify() {} };
const F = { T: (k, v) => k + (v ? JSON.stringify(v) : ''), fmtWhen: t => 'at' + Math.round(t) };
const wb = W.createWorldBuild({ box, ctx, F, reload: async () => {} });
await wb.build();
console.log(JSON.stringify({ seen }));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=90)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-600:], 'the block runs in node')
    seen = json.loads(r.stdout.strip().splitlines()[-1])['seen']
    c.eq([seen[0][:2], seen[1][:2], seen[2][:2]], [[3, 25], [3, 25], [4, 25]], 'a « waiting » view leaves the gauge at its last value (3 of 25), and the next real count (4 of 25) moves it', what='gauge')
    c.eq(seen[1][2], seen[0][2], 'and nothing is painted again by the « waiting » view (the line is not rewritten)', what='no repaint')


@case('K2154', "the reads of ONE chart of the fast channel have their own places and are not counted against the QUESTIONS (MAX_READS = 6, tools/regen_jobs.py _start_read): two charts being read and four waiting (the sheet of an aerodrome asks for one), beside the background read of every chart, and the six questions of the opening (status, page, circuits, local…) all start; the seventh is told « busy », as before",
      'K', static=True, tags=('launcher', 'charts'),
      rule="Sécurisation (20 Dec 2026, on a565a6a4dd): « 2 places + 4 auto = 6 : à l'ouverture d'une fiche les questions partent en busy »")
def k2154(c):
    J, _ = _imports()
    J.load_verbs()
    check_build = J.REGISTRY[('base', 'charts-build')][1]
    gate = threading.Event()

    def build(job, a, ctx):
        end = time.monotonic() + 10
        while not (gate.is_set() or job.cancelled()) and time.monotonic() < end:
            time.sleep(0.01)
        return {'ok': True}
    quick = lambda job, a, ctx: {'ok': True}
    ok = lambda a: a if isinstance(a, dict) else None
    sha = lambda ch: ch * 64
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'charts-build'): (build, check_build), ('base', 'status'): (lambda job, a, ctx: (gate.wait(10), {'ok': True})[1], ok)},
                      ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        try:
            full = jobs.start('base', 'charts-build', {}, auto=True, page_auto=True)
            c.eq(full.get('ok'), True, 'the background read of every chart holds the place', what='full')
            asked = [jobs.start('base', 'charts-build', {'kept': True, 'again': sha(ch)}) for ch in 'ab'] + [jobs.start('base', 'charts-build', {'kept': True, 'again': sha(ch), 'auto': True}) for ch in 'cdef']
            c.eq([r.get('ok') for r in asked], [True] * 6, 'two charts are read and four wait (the sheet): six reads of the fast channel', what='six')
            qs = [jobs.start('base', 'status', {'n': n}, author='TST') for n in range(J.Jobs.MAX_READS + 1)]
            c.eq([r.get('ok') for r in qs], [True] * J.Jobs.MAX_READS + [False], 'the questions are NOT counted with them: MAX_READS of them start beside, the next is told « busy »', what='questions')
            c.eq(qs[-1].get('reason'), 'busy', 'with the reason « busy »', what='reason')
        finally:
            gate.set()
            time.sleep(0.3)
            _ended(jobs.cur, *jobs.reads.values())


@case('K2155', "the two writers of the charts do not lose one another: while the background build of the whole (the real aero_charts.build) is inside its reading, a VAC clicked and read by the real chart_keep.add is read and has its pages in the chart file; the build ends and its pages are STILL in the chart file and its read is STILL in the file of local sources, with its calage; today the build writes the whole chart file and the whole manifest from the snapshot of its start, and the VAC read meanwhile is not in them",
      'K', static=True, tags=('launcher', 'charts', 'chart-pages'),
      rule="the user (19 Dec 2026): a click on a VAC is read at once and its page is still there after the end of the batch; the ergonomist's rule, points 4 and 6: one writer of the shared files, a three-way merge at the end of the batch against the snapshot of its start (the diagnosis of BUGS, 19 Dec: retain() and original() lean on the scan of the start of the batch)")
def k2155(c):
    import os
    from cases.chart_pages import Data, _circuit_row, _local, _mod, _vac_child
    _mod()
    import aero_charts as A
    import chart_cache as C
    import chart_keep as K
    L = _local()
    V = _vac_child()
    d = Data()
    web = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026'
    atlas = lambda icao: f'{web}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.{icao}.pdf'
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    cache = Path(d.root) / 'cache'
    cache.mkdir()
    cached = lambda u: cache / (C.key(*C.split(u)) + '.pdf')
    for u in (atlas('LFZZ'), atlas('LFXB')):
        cached(u).write_bytes(b'%PDF-1.4 invented ' + u[-24:].encode())
    asked, entered, gate = [], threading.Event(), threading.Event()

    def reader(originals, cancelled, save=None):
        asked.append(sorted(Path(p).name for p in originals.values()))
        pages = {s: 2 if Path(p).name == 'AD-2.LFXB.pdf' else 1 for s, p in originals.items()}
        return {'native': {}, 'pages': pages, 'geometry': {}, 'counts': []}

    def slow(originals, cancelled, save=None):      # the reader of the BATCH: it stays in its reading until the case lets it go
        entered.set()
        gate.wait(20)
        return reader(originals, cancelled)

    def auto(vacs, cancelled, save=None):
        out = {}
        for s, p in vacs.items():
            n, icao = (2, 'LFXB') if Path(p).name == 'AD-2.LFXB.pdf' else (1, 'LFZZ')
            rows = []
            for page in range(1, n + 1):
                r = V.circuits_of({'circuits': [_circuit_row('05', 'MG', page, s, id=f'{icao}:05:MG:auto-p{page}')] if page == n else []}, 1)
                r['rows'] = [{**x, 'sha256': s, 'page': page} for x in r['rows']]
                rows.append({'page': page, 'size': [420.0, 595.0], 'cal': cal, 'circuits': r})
            out[s] = rows
        return out, []

    class Jobs:
        """What chart_keep.after asks: the case reads the chart itself, by the real chart_keep.add, when it wants."""
        def start(self, set_, verb, args, **kw):
            return {'ok': True, 'job': 'j1'}

        def view(self, id_):
            return {'id': id_, 'state': 'done'}

    class H:
        client_address = ('127.0.0.1', 1)
        headers = {'Sec-Fetch-Site': 'same-origin', 'User-Agent': 'invented'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)
        answered = []

        def _json(self, obj, status=200):
            self.answered.append(obj.get('kept'))
    h, jobs = H(), Jobs()
    idle = lambda: next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False)

    def put(url):      # a click: the chart is placed under data/local/ and asked for; the case reads it itself
        C.post(h, json.dumps({'url': url}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        idle()
    manifest = lambda: json.loads(open(os.path.join(d.root, *L.MANIFEST), 'rb').read())
    pages = lambda: sorted((e['aerodrome'], e['page'], e['georef'] is not None) for e in A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages'])
    built = {}
    try:
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), {'charts': {}})
        put(atlas('LFZZ'))
        c.eq(K.add(d.root, reader, auto).get('ok'), True, 'the first chart of the workstation is read: the chart file and the file of local sources are made', what='first')
        man = manifest()
        man['tool'] = 'a' * 64      # the readers changed: the batch has something to read
        with open(os.path.join(d.root, *L.MANIFEST), 'w', encoding='utf-8') as f:
            f.write(json.dumps(man))
        t = threading.Thread(target=lambda: built.update(A.build(d.root, cancelled=lambda: False, reader=slow, auto=auto) or {}), daemon=True)
        t.start()
        c.ok(entered.wait(10), '', 'the background build is inside its reading (the premise of the case)')
        asked.clear()
        put(atlas('LFXB'))
        r = K.add(d.root, reader, auto)      # the click is read while the batch is in its reading
        c.eq((r.get('ok'), sorted(set(sum(asked, [])))), (True, ['AD-2.LFXB.pdf']), 'the VAC clicked during the batch is read at once, alone', what='click read')
        c.eq([p for p in pages() if p[0] == 'LFXB'], [('LFXB', 1, True), ('LFXB', 2, True)], 'its two pages are in the chart file, with their calage, BEFORE the end of the batch', what='before')
        gate.set()
        t.join(20)
        c.ok(not t.is_alive() and built.get('ok'), built, 'the batch ends')
        c.eq([p for p in pages() if p[0] == 'LFXB'], [('LFXB', 1, True), ('LFXB', 2, True)], 'the two pages of the VAC are STILL in the chart file after the end of the batch (red before: the batch wrote the file from the snapshot of its start)', what='after: pages')
        st = L.state(d.root, '2026-12-14')
        c.eq((st['read'], st['calibrated']), (2, 2), 'and its read is STILL in the file of local sources, counted read and calibrated (red before: it is read again, the batch having written its own list)', what='after: manifest')
    finally:
        gate.set()
        d.close()


@case('K2157', "a read of a screen (a verb of PARALLEL) started ALONE never takes the place: a route computation asked while it runs is accepted and runs, it is not told « busy »; the read keeps its own id, runs on and ends done",
      'K', static=True, tags=('launcher',),
      rule="the ergonomist (20 Dec 2026): « un verbe PARALLEL ne prend JAMAIS la place courante ; il part toujours à côté » ; the user (16 Dec): the launcher never refuses an individual gesture ; red before: the lone read held the place and the computation got a 409 « busy: Base — charts »")
def k2157(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            read = jobs.start('base', 'status', {}, author='TST')
            c.eq(read.get('ok'), True, 'the read starts', what='read')
            c.eq(jobs.cur, None, 'and it does NOT hold the place: nothing is the current job', what='place')
            c.eq(jobs.view(read.get('job')).get('state'), 'running', 'the read is followed by its own id and runs', what='read view')
            route = jobs.start('route', 'compute', {}, author='TST')
            c.eq((route.get('ok'), route.get('reason')), (True, None), 'the computation asked meanwhile is accepted, not told busy', what='compute')
            c.eq((jobs.cur.data['set'], jobs.cur.data['verb']), ('route', 'compute'), 'and it takes the place', what='compute place')
            c.eq(jobs.view(read.get('job')).get('state'), 'running', 'the read is not cut by it', what='read kept')
        finally:
            gate.set()
            time.sleep(0.3)
            _ended(jobs.cur, jobs.side, *jobs.reads.values())
        c.eq(jobs.view(read.get('job')).get('state'), 'done', 'the read ends done', what='read done')
        c.eq(jobs.cur.data['state'], 'done', 'and so does the computation', what='compute done')


@case('K2158', "a « busy » stays the answer behind a REAL current job (a verb that is not PARALLEL): the same verb and a computation are told 409 with the running job in the summary, a read starts beside; and the reads started ALONE count in the bound of the reads (MAX_READS): the first of them counts, the seventh is told busy",
      'K', static=True, tags=('launcher',),
      rule="the ergonomist (20 Dec 2026): « le 409 reste le « pas maintenant » voulu derrière un VRAI travail courant (SOG-0841 inchangé) » ; the bound of the reads before any read goes out in front (the first « Auto » of a screen)")
def k2158(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            work = jobs.start('gesture', 'run', {}, author='TST')
            c.eq(work.get('ok'), True, 'a current job that is not a read holds the place', what='work')
            again = jobs.start('gesture', 'run', {}, author='TST')
            c.eq((again.get('ok'), again.get('status'), again.get('reason'), (again.get('running') or {}).get('verb')), (False, 409, 'busy', 'run'), 'the same verb is told busy, the running job in the answer', what='again')
            route = jobs.start('route', 'compute', {}, author='TST')
            c.eq((route.get('ok'), route.get('status'), route.get('reason')), (False, 409, 'busy'), 'a computation is not a background job: still told busy behind it (SOG-0841)', what='compute')
            read = jobs.start('base', 'status', {}, author='TST')
            c.eq(read.get('ok'), True, 'a read starts beside it', what='read beside')
        finally:
            gate.set()
            time.sleep(0.3)
            _ended(jobs.cur, jobs.side, *jobs.reads.values())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            asked = [jobs.start('base', 'status', {'n': n}, author='TST') for n in range(J.Jobs.MAX_READS + 1)]
            c.eq([r.get('ok') for r in asked], [True] * J.Jobs.MAX_READS + [False], 'with nothing else running, MAX_READS reads start (the first counts) and the next is told busy', what='bound')
            c.eq(asked[-1].get('reason'), 'busy', 'with the reason busy', what='reason')
        finally:
            gate.set()
            time.sleep(0.3)
            _ended(jobs.cur, jobs.side, *jobs.reads.values())


@case('K2159', "a work that writes starts WHILE a read goes on alone (the order is new since K2157: the read no longer holds the place): vfr/fetch is accepted and takes the place, the read is not cut and ends done, nothing stays blocked",
      'K', static=True, tags=('launcher',),
      rule="Sécurisation (20 Dec 2026, on 59d20408c6): « un travail qui écrit part PENDANT une lecture seule est nouveau ; seul risque : sous Windows, un remplacement de fichier que la lecture a ouvert (échec propre, jamais bloqué) »")
def k2159(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        J, V, jobs, gate = _lanes(td)
        try:
            read = jobs.start('base', 'status', {}, author='TST')
            work = jobs.start('vfr', 'fetch', {}, author='TST')
            c.eq((read.get('ok'), work.get('ok')), (True, True), 'the read starts alone, then the work that writes is accepted while it runs', what='both')
            c.eq((jobs.cur.data['set'], jobs.cur.data['verb']), ('vfr', 'fetch'), 'the work takes the place', what='place')
            c.eq(jobs.view(read['job']).get('state'), 'running', 'the read is not cut by it', what='read kept')
        finally:
            gate.set()
            time.sleep(0.3)
            _ended(jobs.cur, jobs.side, *jobs.reads.values())
        c.eq((jobs.view(read['job']).get('state'), jobs.cur.data['state']), ('done', 'done'), 'both end: the read done, the work done, nothing stays held', what='ends')


# The words of the end phrase of a job in each language (frame/lib/jobs_view.js endSay): the sentence, then for charts, sheets and files the noun [one, many], then the participle [one, many].
_END_WORDS = {
    'fr': {'say': '{} : terminé — {}.', 'charts': ('carte', 'cartes'), 'sheets': ('fiche', 'fiches'), 'files': ('fichier', 'fichiers'), 'read': ('lue', 'lues'), 'unread': ('non lue', 'non lues')},
    'en': {'say': '{}: finished — {}.', 'charts': ('chart', 'charts'), 'sheets': ('sheet', 'sheets'), 'files': ('file', 'files'), 'read': ('read', 'read'), 'unread': ('unread', 'unread')},
    'de': {'say': '{}: beendet — {}.', 'charts': ('Karte', 'Karten'), 'sheets': ('Blatt', 'Blätter'), 'files': ('Datei', 'Dateien'), 'read': ('gelesen', 'gelesen'), 'unread': ('nicht gelesen', 'nicht gelesen')},
    'es': {'say': '{}: terminado — {}.', 'charts': ('carta', 'cartas'), 'sheets': ('ficha', 'fichas'), 'files': ('archivo', 'archivos'), 'read': ('leída', 'leídas'), 'unread': ('sin leer', 'sin leer')},
}


@case('K2210', "the end phrase of a job agrees with its count in the four languages (frame/lib/jobs_view.js endSay): « 1 carte lue », « 2 cartes lues », « 0 carte lue » (French: 0 and 1 are singular, as frame/lib/plural.js), « 1 non lue », the sheets and the files; "
      "red before: « 1 carte lues » and « 1 non lues » (the participle was always plural) and « 0 fichiers » (n === 1)",
      'A', langs4=True, designs=('standard',), screens=False, night=False, tags=('frame', 'launcher'),
      rule="the ergonomist, through the relay (20 Dec 2026): « Base · Lire : terminé — 1 carte lues. » ; the rule of the plural is the one of frame/lib/plural.js (the classic script cannot import it: the case compares)")
def k2210(c):
    lang = c.lang
    W = _END_WORDS[lang]
    one = lambda n: (0 <= n < 2) if lang == 'fr' else n == 1
    noun = lambda unit, n: W[unit][0 if one(n) else 1]
    asked = [(unit, done, 0) for unit in ('charts', 'sheets') for done in (0, 1, 2, 5)] + [('charts', 2, 1), ('charts', 1, 12), ('files', 0, 0), ('files', 1, 0), ('files', 2, 0)]
    want = []
    for unit, done, failed in asked:
        count = f"{done} {noun(unit, done)}" + (f" {W['read'][0 if one(done) else 1]}" if unit != 'files' else '')
        if failed and unit != 'files':
            count += f", {failed} {W['unread'][0 if one(failed) else 1]}"
        want.append(W['say'].format('Base · Lire', count))
    c.open('hello')
    c.until('!!window.FrameJobsView && !!window.SogFrame', timeout=15000, what='the words of the jobs, loaded with the frame')
    got = c.js("""(asked) => asked.map(([unit, done, failed]) => window.FrameJobsView.endSay({ state: 'done', done, total: done || 5, failed, unit }, 'Base · Lire', { t: window.SogFrame.t }))""", asked)
    c.eq([norm(x) for x in got], [norm(x) for x in want], 'every end phrase agrees with its count (charts, sheets, files; read and unread; 0, 1, 2, 5)', what='end phrases')
    c.check_errors()


@case('K2211', 'The reading of the charts that the launcher queues after an update (cause readers-changed) lets EVERY gesture of the pilot through while it runs, and takes up again alone: a read of a screen, a route computation, '
      'a note of the pilot, a work that writes, the deposit of a file by the page Données and « Mettre à jour » are never told « busy »; the reading gives way and starts again with its cause; past its limit it leaves the queue and the next launch queues it again',
      'K', static=True, tags=('launcher',),
      rule='the user (16 Dec 2026): « il ne peut JAMAIS refuser une action individuelle »; the relay and the ergonomist (20 Dec 2026), before the general reading that the readers of aerodb-sight cause on every workstation: which case holds « pendant cette relecture, un geste individuel passe »; '
           'red before: the deposit (POST /__setup/upload: base_upload.receive busy=REGEN.running()) and « Mettre à jour » (Jobs.hold) were refused 409 « busy » for the hours of the reading')
def k2211(c):
    import inspect
    import aero_chart_local as L
    import aero_charts as A
    import chart_commit as CC
    _imports()
    import regen_jobs as RJ
    import jobs_view
    ok = lambda a: a if isinstance(a, dict) else None
    wrote = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        store = str(Path(td) / '.regen_last.json')
        _stale_world(td, A.NATIVE_READ_PAGES, False)      # the chart file reads as many pages as the code: only the print of the readers is old (an update of the readers, nothing else)
        J, jobs, clk, gate, runs = _charts_world(td, store=store)
        jobs.registry.update({('base', 'status'): (lambda job, a, ctx: {'ok': True}, ok), ('base', 'charts-verdict'): (lambda job, a, ctx: wrote.append('note') or {'ok': True}, ok)})
        quiet = [0.0]

        def start_reading(n):
            quiet[0] += 6.0
            clk[0] = quiet[0]
            c.ok(bool(jobs.resume_tick()), '', f'the reading starts alone (start {n})')
            _until(c, lambda: len(runs) == n and jobs.cur is not None and jobs.cur.data['state'] == 'running', f'the reading runs (start {n})')
            return jobs.cur

        def gave_way(job, what):
            job.thread.join(5)
            c.eq((job.data['state'], job.data.get('yielded')), ('cancelled', True), f'{what}: the reading gives way (cancelled + yielded, not a failure)', what=f'{what}: yielded')
            c.eq([(e['key'], e['why']) for e in jobs.queue], [(('base', 'charts-build'), 'readers-changed')], f'{what}: and it is back in the queue with its cause', what=f'{what}: requeued')

        try:
            c.eq([(e['key'], e['why']) for e in jobs.queue], [(('base', 'charts-build'), 'readers-changed')], 'the update left the readers changed: the reading is queued by the launcher itself', what='queued at the start')
            reading = start_reading(1)
            c.eq((reading.data.get('why'), reading.auto, (jobs_view.listing(jobs)['place'] or {}).get('why')), ('readers-changed', True, 'readers-changed'), 'it runs as the launcher\'s own, with its cause, in the list of the jobs', what='running')
            r = jobs.start('base', 'status', {}, author='TST')
            c.eq((r.get('ok'), reading.yielded, reading.data['state']), (True, False, 'running'), 'a read of a screen runs beside: accepted, the reading does not give way', what='read')
            r = jobs.start('route', 'compute', {}, author='TST')
            c.eq((r.get('ok'), reading.yielded, reading.data['state']), (True, False, 'running'), 'a route computation runs beside: accepted, the reading does not give way', what='route')
            _ended(jobs.side)
            for n, (key, what) in enumerate((('base/charts-verdict', 'a note of the pilot'), ('gesture/run', 'a work that writes')), start=1):
                r = jobs.start(*key.split('/'), {}, author='TST')
                c.eq((r.get('ok'), r.get('status')), (True, None), f'{what} is accepted, never « busy » ({r})', what=what)
                gave_way(reading, what)
                _ended(jobs.cur)
                reading = start_reading(n + 1)
            c.eq(wrote, ['note'], 'and the note was written', what='note written')

            # the deposit of a file by the page Données: POST /__setup/upload asks `busy` of the launcher (tools/launch.py): it must give way to the reading as a gesture does
            params = inspect.signature(jobs.running).parameters
            c.ok('give_way' in params, 'Jobs.running(give_way=True) is what the deposit asks (the reading gives way to it)', 'the deposit of a file is not refused during the reading: Jobs.running knows how to give way')
            if 'give_way' in params:
                c.eq(jobs.running(give_way=True), None, 'the deposit of a file: nothing holds the place any more (the reading gave way), it is not told « busy »', what='deposit')
                gave_way(reading, 'the deposit of a file')
                reading = start_reading(4)
            launch_src = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
            c.ok('REGEN.running(give_way=True)' in launch_src, 'the route of the deposit asks the launcher with give_way=True', 'tools/launch.py: the deposit (base_upload.receive busy=…) gives way to a reading in the background')
            # « Mettre à jour » (launch.update_suite) suspends the starts with Jobs.hold: it gives way too, then holds
            c.eq(jobs.hold('updating'), True, '« Mettre à jour »: the starts are suspended (the reading gave way), it is not told « busy »', what='update')
            gave_way(reading, '« Mettre à jour »')
            c.eq((jobs.resume_tick(), jobs.held), (None, 'updating'), 'while the starts are suspended the reading does not start again', what='held')
            jobs.release()
            quiet[0] += 6.0
            clk[0] = quiet[0]
            reading = start_reading(5)
            # the bound: past twelve hours since the first start the reading leaves the queue (said to the page that followed it) and COMES BACK by the function of the launch, at the next silence, with fresh bounds: it is never given up while its cause lasts
            jobs.start('gesture', 'run', {}, author='TST')
            gave_way(reading, 'a last gesture')
            _ended(jobs.cur)
            first = jobs.queue[0]
            clk[0] += 13 * 3600
            back = jobs.resume_tick()
            c.eq(first['origin'] in jobs.ceded and jobs.ceded[first['origin']].get('gaveUp'), True, 'past twelve hours the bound is reached: the request is given up and said so to the page that followed it', what='given up')
            c.ok(bool(back), '', 'and the reading comes back at once (the silence has passed): the launcher is still open, nothing was asked')
            _until(c, lambda: len(runs) == 6 and jobs.cur is not None and jobs.cur.data['state'] == 'running', 'the reading runs again')
            c.eq((jobs.cur.data.get('why'), jobs.cur.auto, jobs.cur.tries), ('readers-changed', True, 0), 'with its cause, as the launcher\'s own, its bounds back to zero', what='back')
            gate.set()
            _ended(jobs.cur)
            c.eq((jobs.cur.data['state'], jobs.queue), ('done', []), 'and it ends done: nothing is left in the queue', what='finished')
        finally:
            gate.set()
            _ended(jobs.cur, jobs.side)
    # the next launch: the readers are still those of an update (the chart file keeps the print of the OLD readers while some reads are theirs: chart_commit.update_manifest), so the launcher queues the reading again
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        store = str(Path(td) / '.regen_last.json')
        _stale_world(td, A.NATIVE_READ_PAGES, False)
        data = str(Path(td) / 'data')
        f1, f2, s1, s2, old = 'eaip/2026-11-26/AD_2_LFXA_VAC.pdf', 'eaip/2026-11-26/AD_2_LFXB_VAC.pdf', 'a' * 64, 'b' * 64, '0' * 64
        rec = {'pages': 1, 'boxes': {}, 'native': {}}
        fil = lambda s: {'sha256': s, 'size': 7, 'mtime': 2}
        L.write_manifest(data, {'schema': 1, 'tool': old, 'files': {f1: fil(s1), f2: fil(s2)}, 'read': {s1: rec}})      # the readers of before the update read one chart
        c.ok(CC.update_manifest(data, {}, {s2: rec}, L.tool_print(), {}, stopped=True), '', 'a pass of the new readers read the second chart and was stopped (a checkpoint)')
        man = L.read_manifest(data)
        c.eq((man['tool'], man.get('stopped'), sorted(man['read'])), (old, True, sorted([s1, s2])), 'the file keeps the print of the old readers while it holds reads of theirs', what='manifest')
        c.eq(RJ.stale_charts(data), True, 'the reading is still to do after the pass that was cut', what='still stale')
        J, again, clk2, gate2, runs2 = _charts_world(td, store=store)
        try:
            c.eq([(e['key'], e['why'], e['tries']) for e in again.queue], [(('base', 'charts-build'), 'readers-changed', 0)], 'the next launch queues the reading again, with its cause: it is not abandoned in silence', what='next launch')
        finally:
            gate2.set()
    # a reading that FAILS (neither ceded nor stopped by the pilot) does not come back alone before the next launch, but its line does not vanish: it stays in the list of the jobs, with its cause and what it said,
    # until a reading of the charts succeeds (the gesture « Lire les cartes »); the next launch queues it again
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        _stale_world(td, A.NATIVE_READ_PAGES, False)
        J, jobs, clk, gate, runs = _charts_world(td)
        mode = ['disk']
        check = jobs.registry[('base', 'charts-build')][1]

        def charts(job, a, ctx):
            runs.append(job.id)
            if mode[0] == 'disk':      # a failure of KNOWN cause, as tools/regen/base_charts.py says it (`read-failed`, cause `disk`)
                return {'ok': False, 'reason': 'read-failed', 'cause': 'disk'}
            if mode[0] == 'raise':      # the unforeseen: an exception
                raise RuntimeError('disk full /secret/place')
            return {'ok': True}
        jobs.registry[('base', 'charts-build')] = (charts, check)
        base = _verbs('base_charts')
        local = lambda: base.read(type('Stub', (), {'cancelled': staticmethod(lambda: False)})(), {'action': 'local'}, jobs.ctx)
        try:
            clk[0] = 6.0
            c.ok(bool(jobs.resume_tick()), '', 'the reading starts alone')
            _ended(jobs.cur)
            L = jobs_view.listing(jobs)
            f = L['failed'] or {}
            c.eq((L['place'], L['queue'], (f.get('set'), f.get('verb'), f.get('why'), f.get('auto'), f.get('state'), f.get('reason')), sorted(k for k in f if k in ('message', 'text', 'error'))),
                 (None, [], ('base', 'charts-build', 'readers-changed', True, 'done', 'disk'), []), 'a reading that fails does not come back alone, and its line stays: its cause, its state and the CODE of its failure (never a text)', what='failed')
            c.eq(local().get('failed'), {'why': 'readers-changed', 'reason': 'disk'}, 'the line « Cartes du poste » (base/charts, action `local`) is told the same two codes, nothing else', what='local says')
            jobs.start('gesture', 'run', {}, author='TST')
            _ended(jobs.cur)
            c.eq(((jobs_view.listing(jobs)['failed'] or {}).get('verb'), jobs.cur.data['verb']), ('charts-build', 'run'), 'another work takes the place: the line of the failure stays all the same', what='stays')
            mode[0] = 'raise'      # the unforeseen says « unknown », and what the exception said stays in the journal of the work: not in the answer
            jobs._queue_stale_charts()
            clk[0] += 6.0
            c.ok(bool(jobs.resume_tick()), '', 'the launcher queued it again by the same function and it starts at the next silence (an exception this time)')
            _ended(jobs.cur)
            c.eq((jobs.cur.data['state'], local().get('failed'), '/secret' in json.dumps(jobs_view.listing(jobs), default=str)), ('error', {'why': 'readers-changed', 'reason': 'unknown'}, False), 'an exception is « unknown », and its text is nowhere in what the screens read', what='unknown')
            mode[0] = 'ok'
            c.ok(jobs.start('base', 'charts-build', {}, author='TST').get('ok') is True, '', 'the gesture « Lire les cartes » (base/charts-build from the page) starts')
            _ended(jobs.cur)
            c.eq((jobs.cur.data['state'], jobs_view.listing(jobs)['failed'], 'failed' in local()), ('done', None, False), 'a reading that succeeds clears the line, and the answer of `local`', what='cleared')
            mode[0] = 'disk'
            jobs.start('base', 'charts-build', {}, author='TST')
            _ended(jobs.cur)
            c.eq(jobs_view.listing(jobs)['failed'], None, 'a reading started by the pilot that fails is shown by its own page: only the launcher\'s own reading keeps a line', what='not auto')
        finally:
            gate.set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        _stale_world(td, A.NATIVE_READ_PAGES, False)
        J, jobs, clk, gate, runs = _charts_world(td)
        try:
            c.eq([(e['key'], e['why'], e['tries']) for e in jobs.queue], [(('base', 'charts-build'), 'readers-changed', 0)], 'the next launch (the failure wrote nothing: the readers are still the old ones) queues the reading again', what='after the failure')
        finally:
            gate.set()

@case('K2213', 'The answer made for the page about a job (regen/job?id=, Jobs.view) says `auto: true` for a job that the launcher started without a gesture of the pilot (the reading of the charts after an update), '
      'and has no `auto` field for a gesture of the pilot or a read of a screen; the flag is put on the ANSWER only, from the live attribute of the job: not in `job.data`, not in `Job.view()`, so not in tools/.regen_last.json '
      'nor in what a next launch reads back (`kept`), and an `auto` sent in the arguments does nothing.',
      'K', static=True, tags=('launcher',),
      rule='AeroDB and the ergonomist (21 Dec 2026): « une relecture automatique ne notifie JAMAIS » (lot Q3 of the charts read on a click: frame/lib/jobs_pill.js uses `auto` only to fall silent, never to allow or decide); '
           'Sécurisation OUI with conditions (21 Dec 2026): closed field of the answer, true or absent, never written to disk and read back as a claim (the file is read as hostile)')
def k2213(c):
    from aero_charts import NATIVE_READ_PAGES
    J, _ = _imports()
    ok = lambda a: a if isinstance(a, dict) else None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        store = str(Path(td) / '.regen_last.json')
        _stale_world(td, NATIVE_READ_PAGES, False)
        J, jobs, clk, gate, runs = _charts_world(td, store=store)
        jobs.registry.update({('base', 'status'): (lambda job, a, ctx: {'ok': True}, ok)})
        try:
            clk[0] = 6.0
            c.ok(bool(jobs.resume_tick()), '', 'the launcher starts the reading by itself')
            _until(c, lambda: runs and jobs.cur is not None and jobs.cur.data['state'] == 'running', 'the reading runs')
            reading = jobs.cur
            c.eq((jobs.view(reading.id).get('state'), jobs.view(reading.id).get('auto')), ('running', True), 'the answer about the automatic reading says auto: true', what='auto')
            c.eq(('auto' in reading.data, 'auto' in reading.view()), (False, False), 'the flag is not in the data of the job nor in its own view', what='not in data')
            r = jobs.start('base', 'status', {}, author='TST')
            _until(c, lambda: jobs.view(r['job']).get('state') != 'running', 'the read answers')
            c.eq('auto' in jobs.view(r['job']), False, 'the answer about a read of a screen has no auto field', what='read')
            r = jobs.start('base', 'charts-build', {'kept': True, 'auto': True}, author='TST')
            c.ok(r.get('ok') is not True, '', f'an `auto` sent in the arguments is not accepted ({r})')
            gate.set()
            _ended(jobs.cur, jobs.side, *jobs.reads.values())
            c.eq(jobs.view(reading.id).get('auto'), True, 'the automatic one keeps it once ended (the page reads its end by id)', what='ended')
            saved = Path(store).read_text(encoding='utf-8')
            c.eq('"auto"' in saved, False, 'the file of the last job does not carry it', what='file')
            later = J.Jobs(jobs.registry, ctx=jobs.ctx, store=store, auto_resume=False)
            k = later.view()['job']
            c.eq((k.get('id') == reading.id, 'auto' in k, 'auto' in later.view(reading.id)), (True, False, False), 'a next launch reads the job back without the flag (kept)', what='kept')
            r = jobs.start('base', 'charts-build', {}, author='TST')
            c.eq(r.get('ok'), True, f'a gesture of the pilot starts a reading ({r})', what='gesture')
            _ended(jobs.cur)
            c.eq('auto' in jobs.view(r['job']), False, 'the answer about a reading started by a gesture has no auto field', what='gesture view')
        finally:
            gate.set()
            _ended(jobs.cur, jobs.side, *jobs.reads.values())


@case('K2214', 'The bare installation of the trial launcher (`tools/launch_bare.py`, alpha 7, lot 1 of the first start): each call makes ONE new folder `defa-nu-AAAAMMJJ-HHMMSS` in the temporary folder (`data/` EMPTY, `profil/`, `navigateur/`, '
      'and a witness file written by the tool), starts the trial launcher on it (`--no-sim --data --profile`) on a free port of 8101-8199 (a taken port, 8000 and 8001 are refused, never reused), '
      'and says where the two disposable folders are; it deletes, empties and renames NOTHING without `--clean`, and `--clean` removes ONLY the folders it made (exact name, witness, a real folder directly under the temporary folder, '
      'a link never followed: a folder holding one is left); the network stays CUT unless the user opens it by hand (`--net HOST`, `--net-tables`: the hosts of the closed tables of the launcher, listed in full before a typed « oui », refused without a real terminal); and under `--data` the launcher writes its mark `.defa_instance` in the served data folder ALONE, never in the root of the suite nor in its `data/`.',
      'K', static=True, tags=('launcher',),
      rule='the user (second hand, relay of 21 Dec 2026): « Je voudrais le tester, sur un profil nu, mais c\u2019est tr\u00e8s compliqu\u00e9. les cookies restent, les donn\u00e9es restent. J\u2019ai besoin d\u2019un mode quelconque, un script ou je ne sais quoi, pour tester. »; '
           'the ergonomist (21 Dec 2026): a NEW empty data folder at each call, nothing deleted, emptied or renamed (neither defa-new, nor its data/, nor port 8000), no network more than the trial launcher, `--clean` only for what the tool made, '
           'and `mark_instance` closed at the source: a trial launcher no longer writes in the data folder of the user')
def k2214(c):
    import http.client
    import importlib
    import os
    import socket
    import subprocess
    tools = str(ROOT / 'tools')
    sys.path[:] = [tools] + [p for p in sys.path if p != tools]      # tools/ FIRST, always: K1980 leaves tools/regen at the head of the path, and `vatspy` then resolved to tools/regen/vatspy.py (no HOSTS)
    L = importlib.import_module('launch')
    B = importlib.import_module('launch_bare')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        # 1. the mark: without --data the root and its data/ carry it (as before); under --data the served folder ALONE
        suite, other = td / 'suite', td / 'other'
        for d in (suite / 'data' / 'missions', other / 'missions'):
            d.mkdir(parents=True)
        old = (L.ROOT, L.DATA, L.INSTANCE_TOKEN)
        try:
            L.ROOT, L.DATA, L.INSTANCE_TOKEN = str(suite), str(suite / 'data'), ''
            L.mark_instance()
            marks = lambda base: sorted(str(p.relative_to(base)).replace(chr(92), '/') for p in Path(base).rglob('.defa_instance'))
            c.eq(marks(suite), ['.defa_instance', 'data/.defa_instance', 'data/missions/.defa_instance'], 'without --data: the root, data/ and its sub-folders carry the mark (unchanged)', what='plain')
            before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in suite.rglob('.defa_instance')}
            L.DATA, L.INSTANCE_TOKEN = str(other), ''
            L.mark_instance()
            after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in suite.rglob('.defa_instance')}
            c.eq(after == before, True, 'under --data: the root of the suite and its data/ are NOT written (bytes and time of every mark unchanged)', what='suite untouched')
            c.eq(marks(other), ['.defa_instance', 'missions/.defa_instance'], 'under --data: the served folder carries the mark (itself and the sub-folders it has)', what='served')
            c.eq((other / '.defa_instance').read_text(encoding='utf-8').split('\n')[1], os.path.realpath(other), 'its second line is the real path of the served folder', what='path')
        finally:
            L.ROOT, L.DATA, L.INSTANCE_TOKEN = old
        # 2. the tool: ports, witness, report, --clean
        base = td / 'tmp'
        base.mkdir()
        holder = socket.socket()
        holder.bind(('127.0.0.1', 0))
        taken = holder.getsockname()[1]
        c.eq((B.pick_port(8000), B.pick_port(8001), B.pick_port(taken), B.pick_port(80)), (None, None, None, None), 'a port of the workstation launcher, a taken port, a privileged port: refused, never another one', what='refused')
        holder.close()
        c.eq((B.pick_port(taken), B.pick_port(0) in B.PORTS), (taken, True), 'a free port asked is taken as it is; without one, the first free of 8101-8199', what='ports')
        c.eq(B.report(str(base)), 'Dossiers d\u2019essais pr\u00e9c\u00e9dents : aucun.', 'the report with no previous folder', what='report none')
        one, two = Path(B.make(str(base))), Path(B.make(str(base)))
        c.eq((one != two, sorted(p.name for p in one.iterdir()), [p.name for p in (one / 'data').iterdir()]), (True, ['.defa-nu-temoin', 'data', 'navigateur', 'profil'], []), 'each call makes a NEW folder with data/, profil/, navigateur/ and the witness; data/ is EMPTY', what='make')
        (one / 'data' / 'a.txt').write_bytes(b'x' * 2048)
        alike = base / 'defa-nu-20260101-000000'          # the exact name, no witness: not made by the tool
        alike.mkdir()
        (alike / 'keep.txt').write_text('mine', encoding='utf-8')
        forged = base / 'defa-nu-20260101-000001'         # the witness of another signature
        forged.mkdir()
        (forged / B.WITNESS).write_text('something else\n', encoding='utf-8')
        elsewhere = base / 'other-folder'                 # a witness, but not the name
        elsewhere.mkdir()
        (elsewhere / B.WITNESS).write_text(B.SIGNATURE + '\n', encoding='utf-8')
        c.eq(sorted(os.path.basename(p) for p in B.own(str(base))), sorted([one.name, two.name]), 'the folders of the tool: exact name AND witness, nothing else', what='own')
        said = B.report(str(base))
        c.ok(said.startswith('Dossiers d\u2019essais pr\u00e9c\u00e9dents : 2, ') and str(base) in said and '--clean' in said, said, f'the report says how many, their size and the option ({said})')
        real = B.linked
        B.linked = lambda p: os.path.basename(p) == 'lien' or real(p)
        try:
            (two / 'navigateur' / 'lien').write_text('x', encoding='utf-8')
            left = B.clean(str(base))
        finally:
            B.linked = real
        c.eq((left, one.exists(), two.exists()), (1, False, True), 'the folder holding a link is LEFT, the other is removed', what='link')
        c.eq(((alike / 'keep.txt').read_text(encoding='utf-8'), forged.exists(), elsewhere.exists()), ('mine', True, True), 'a folder with the exact name but no witness, a forged witness, a witness with another name: untouched', what='not made by the tool')
        (two / 'navigateur' / 'lien').unlink()
        c.eq((B.clean(str(base)), two.exists()), (0, False), 'without the link, the folder is removed', what='clean')
        # 2b. the network: closed unless the user, at a terminal, opens exact hosts; the list comes from the tables of the launcher
        every = B.table_hosts()
        c.eq((every == sorted(set(every)), len(every) >= 10, all(h in every for h in ('www.simbrief.com', 'api.ivao.aero', 'www.sia.aviation-civile.gouv.fr', 'raw.githubusercontent.com'))), (True, True, True), 'the hosts of `--net-tables` come from the closed tables of the launcher (sorted, no duplicate)', what='tables')
        import net_guard
        c.eq(net_guard.hosts_of(every), every, 'every host of the tables is an exact host name (net_guard.hosts_of)', what='exact')
        shown = '\n'.join(B.groups([], True))
        c.eq(all(h in shown for h in every), True, 'the list shown before the « oui » says every host', what='listed')
        per = []
        for line in B.groups(['x.example.com'], True):
            if line.startswith('  ') and not line.startswith('    '):
                per.append(0)
            else:
                per[-1] += 1
        c.eq(max(per) <= 7, True, 'at most seven lines of hosts per group', what='seven lines')
        saved = B.TABLES
        B.TABLES = saved + (('avians_eaip', 'HOSTS'),)
        try:
            c.eq('eaip.isavia.is' in B.table_hosts(), True, 'a table more is one line of TABLES', what='one line')
        finally:
            B.TABLES = saved
        listing = sorted(os.listdir(base))
        for extra in (['--net', 'www.simbrief.com'], ['--net-tables'], ['--net', '*.example.com']):
            r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'launch_bare.py'), '--no-browser', *extra], capture_output=True, text=True, cwd=str(td), stdin=subprocess.DEVNULL, timeout=60,
                               env={**os.environ, 'TEMP': str(base), 'TMP': str(base), 'TMPDIR': str(base), 'PYTHONIOENCODING': 'utf-8'})
            c.eq((r.returncode, sorted(os.listdir(base)) == listing), (2, True), f'{extra}: refused without a real terminal (or an inexact host): exit 2, no folder, no launcher', what='net refused')
        # 3. the tool end to end: the trial launcher on an EMPTY data folder, nothing written in the suite; the "suite" is a disposable copy of the tools folder with an invented page and invented marks (the data/ of the workstation is never read)
        fixture = td / 'suite3'
        shutil.copytree(ROOT / 'tools', fixture / 'tools', ignore=shutil.ignore_patterns('__pycache__', 'demo', 'report-vfr', 'jeu_essai'))
        (fixture / 'frame').mkdir()
        (fixture / 'data').mkdir()
        (fixture / 'frame' / 'index.html').write_text('<!doctype html><title>XX</title>', encoding='utf-8')
        (fixture / 'frame' / 'app.js').write_text('//', encoding='utf-8')
        for mark in (fixture / '.defa_instance', fixture / 'data' / '.defa_instance'):
            mark.write_text('mark-XX\n', encoding='utf-8')
        marks_before = {p: (p.read_bytes(), p.stat().st_mtime_ns) if p.exists() else None for p in (fixture / '.defa_instance', fixture / 'data' / '.defa_instance')}
        listing = sorted(os.listdir(base))
        for bad in (8000, 8001, _hold(td)):
            r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'launch_bare.py'), '--no-browser', '--port', str(bad)], capture_output=True, text=True, cwd=str(td), timeout=60,
                               env={**os.environ, 'TEMP': str(base), 'TMP': str(base), 'TMPDIR': str(base)})
            c.eq((r.returncode, sorted(os.listdir(base)) == listing), (2, True), f'a refused port ({bad}): exit 2, no folder made, nothing changed in the temporary folder', what='refuse')
        out = td / 'tool.out'
        env = {**os.environ, 'TEMP': str(base), 'TMP': str(base), 'TMPDIR': str(base)}
        with open(out, 'wb') as fo:
            tool = subprocess.Popen([sys.executable, str(fixture / 'tools' / 'launch_bare.py'), '--no-browser'], stdout=fo, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=str(td), env=env)
        pid = 0
        try:
            end = time.time() + 90
            text = ''
            while time.time() < end and tool.poll() is None and 'processus' not in text:
                time.sleep(0.3)
                text = out.read_text(encoding='utf-8', errors='replace')
            m = re.search(r'processus (\d+)', text)
            pid = int(m.group(1)) if m else 0
            url = re.search(r'Installation nue : (http://127\.0\.0\.1:(\d+)/frame/)', text)
            c.ok(bool(url and m), text[-600:], 'the tool says the address and the process of the trial launcher')
            made = [Path(p) for p in B.own(str(base))]
            c.eq(len(made), 1, 'one new folder for the call', what='one folder')
            port = int(url.group(2))
            c.ok(8101 <= port <= 8199, str(port), f'the port is in 8101-8199 ({port})')
            c.ok(str(made[0]) in text, text[-600:], 'the line says where the disposable folders are')
            c.ok('ne lance ni le gardien' in text, text[-600:], 'the tool says the limit of --data (no weather keeper, no data update)')
            c.ok('Réseau coupé' in (made[0] / 'lanceur.log').read_text(encoding='utf-8', errors='replace'), '', 'the trial launcher says the network is cut (no host opened)')
            def get(path):
                h = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
                h.request('GET', path, headers={'Sec-Fetch-Site': 'same-origin'})
                r = h.getresponse()
                return r.status, r.read()
            c.eq(get('/frame/')[0], 200, 'the page of the Pilot is served by the trial launcher', what='page')
            c.eq(get('/data/data_tree.js')[0], 404, 'the data folder served is EMPTY: no data tree (first start)', what='empty')
            st, raw = get('/data/.defa_instance')
            c.eq((st, raw.decode('utf-8').split('\n')[1] == os.path.realpath(made[0] / 'data')), (200, True), 'the mark served under /data/ is the one of the disposable folder', what='mark served')
            c.eq(tool.poll(), None, 'the tool keeps running (the window stays open)', what='running')
        finally:
            if pid:
                try:
                    os.kill(pid, 15)                  # the trial launcher this case started, by its process id
                except OSError:
                    pass
            try:
                tool.wait(timeout=20)
            except subprocess.TimeoutExpired:
                tool.kill()
        marks_after = {p: (p.read_bytes(), p.stat().st_mtime_ns) if p.exists() else None for p in marks_before}
        c.eq(marks_after == marks_before, True, 'the mark of the root of the suite (a disposable copy) and of its data/ are exactly as before the trial launcher', what='suite marks')


_HELD = []


def _hold(td):
    """A port that stays taken for the rest of the case (the socket is kept)."""
    import socket
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    _HELD.append(s)
    return s.getsockname()[1]


@case('K2215', 'The route `POST /__setup/devices/forget-me` (alpha 7, « Tout réinitialiser sur cet appareil »): a paired device (local network or relay) forgets ITSELF, known by its OWN cookie of the channel of arrival (`sog_lan_<port>` / `sog_relay`) and by nothing else '
      '(no parameter, header or body chooses a device; the other channel\'s cookie, another port\'s cookie and the poste read none); the answer is the SAME in every case (200 `{"ok": true}`, the clearing Set-Cookie with the attributes of the one that set it, no cache), '
      'so it can be replayed and says nothing about a cookie; it is the ONLY route open to a device that is not paired, declared `unpaired` by @route (the set ROUTE_UNPAIRED of the table ROUTES, POST exact, body bounded to 16 bytes, 413 with the connection closed beyond), GET and every other path stay 401, '
      'the doors before it (private address and exact host; https and Host belt) still refuse, no job is consulted, and the console says the channel and the time, never the cookie nor the id of the device.',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist (21 Dec 2026): « elle n\'oublie QUE l\'appareil qui la demande, reconnu par son propre cookie, sans paramètre qui en nomme un autre ; rejouable sans erreur ; le lanceur ne la refuse pas pendant un travail de fond » and « `{ok: true}`: une route ouverte aux non-appairés ne doit pas dire si un cookie est valide »; '
           'Sécurisation (21 Dec 2026), conditions 1 to 9 of its review: the exemption is a flag of the table, read by both doors by exact (method, path); only the unpaired branch is replaced; the body bound; the origin check stays; the cookie of the arrival channel only; exactly `device_access.forget(device_id=…)`; the same answer; the log without the cookie; no cookie of the poste')
def k2215(c):
    import email.message
    import importlib
    import io
    import types
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    L = importlib.import_module('launch')
    D = importlib.import_module('device_access')
    key = ('POST', '/__setup/devices/forget-me')
    c.eq((L.ROUTES.get(key), sorted(L.ROUTE_UNPAIRED), L.ROUTE_BODY.get(key[1])), (('_post_forget_me', 'lan', True), [key], 16),
         'the route is declared in the table: public lan, relay, `unpaired`, body 16 bytes; it is the only one that is open to a device not paired', what='table')

    def drive(channel, cookies='', method='POST', path=key[1], headers=None, size=0, body=b'', port=8123):
        h = L.Setup.__new__(L.Setup)
        m = email.message.Message()
        host = {'lan': '192.168.1.20:' + str(port), 'relay': 'relay.example.org', 'poste': f'127.0.0.1:{port}'}[channel]
        for k, v in {'Host': host, 'X-SOG-Setup': '1', 'Sec-Fetch-Site': 'same-origin', 'Content-Length': str(size), **({'X-Forwarded-Proto': 'https'} if channel == 'relay' else {}),
                     **({'Cookie': cookies} if cookies else {}), **(headers or {})}.items():
            m[k] = v
        h.headers, h.command, h.path, h.port = m, method, path, port
        h.client_address = ('192.168.1.20', 5555) if channel != 'poste' else ('127.0.0.1', 5555)
        h.server = types.SimpleNamespace(lan=channel == 'lan', relay=channel == 'relay')
        h.request_version, h.requestline, h.close_connection, h.relay_device = 'HTTP/1.1', '', False, None
        h.wfile, h.rfile = io.BytesIO(), io.BytesIO(body or b'x' * size)
        (h.do_POST if method == 'POST' else h.do_GET)()
        raw = h.wfile.getvalue()
        head, _, rest = raw.partition(b'\r\n\r\n')
        lines = head.decode('latin-1').split('\r\n')
        hd = {}
        for ln in lines[1:]:
            k, _, v = ln.partition(': ')
            hd.setdefault(k.lower(), v)
        return types.SimpleNamespace(status=int(lines[0].split()[1]), body=rest, set_cookie=hd.get('set-cookie'), cache=hd.get('cache-control'), closed=h.close_connection, read=h.rfile.tell())

    saved = (D.FILE, D._devices['mtime'], L.RELAY.host, L.LAN['hosts'], L.say, L.regen)
    said = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        real = Path(D.FILE)
        before = (real.stat().st_mtime_ns, real.stat().st_size) if real.exists() else None
        try:
            D.FILE, D._devices['mtime'] = str(Path(td) / 'devices.json'), None
            L.RELAY.host, L.LAN['hosts'], L.say = 'relay.example.org', {'192.168.1.20:8123'}, said.append
            L.regen = lambda *a, **k: (_ for _ in ()).throw(AssertionError('a job was consulted'))

            def pair(channel):
                code = D.new_code('ABC')
                res, token, _ = D.attempt('192.168.1.20', code, 'UA', channel)
                assert res == 'ok', res
                return token
            lan_a, lan_b, rel_a, rel_b = pair('lan'), pair('lan'), pair('relay'), pair('relay')
            names = lambda: sorted(d['channel'] for d in D.devices())
            c.eq(names(), ['lan', 'lan', 'relay', 'relay'], 'four devices are paired (a file apart from tools/.devices.json)', what='setup')
            lan_ck, rel_ck = f'sog_lan_8123={lan_a}', f'sog_relay={rel_a}'
            clear_lan = 'sog_lan_8123=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict'
            clear_rel = 'sog_relay=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax'
            shape = lambda r: (r.status, r.body, r.set_cookie, r.cache, r.closed)
            ok_lan, ok_rel = (200, b'{"ok": true}', clear_lan, 'no-store', True), (200, b'{"ok": true}', clear_rel, 'no-store', True)
            # not paired: the same answer, nothing removed
            c.eq((shape(drive('lan')), names()), (ok_lan, ['lan', 'lan', 'relay', 'relay']), 'a device not paired (local network): 200 {"ok": true}, the clearing cookie, nothing removed', what='lan unpaired')
            c.eq((shape(drive('relay')), names()), (ok_rel, ['lan', 'lan', 'relay', 'relay']), 'a device not paired (relay): the same answer with the attributes of the relay cookie (Secure, Lax)', what='relay unpaired')
            # paired: the device is removed, the answer is the same; replay: the same again
            c.eq((shape(drive('lan', lan_ck)), names()), (ok_lan, ['lan', 'relay', 'relay']), 'a paired device of the local network forgets ITSELF: the same answer, one device less', what='lan paired')
            c.eq((shape(drive('lan', lan_ck)), names()), (ok_lan, ['lan', 'relay', 'relay']), 'replayed: the same answer, nothing more removed', what='lan replay')
            c.eq((shape(drive('relay', rel_ck)), names()), (ok_rel, ['lan', 'relay']), 'a paired device of the relay forgets itself: the same answer, one device less', what='relay paired')
            c.eq(D.paired(lan_b, 'lan') is not None and D.paired(rel_b, 'relay') is not None, True, 'the other devices stay paired', what='others stay')
            # the cookie of the channel of arrival only; the port; nothing else chooses
            c.eq((shape(drive('relay', f'sog_relay={lan_b}')), shape(drive('lan', f'sog_lan_8123={rel_b}')), names()), (ok_rel, ok_lan, ['lan', 'relay']),
                 'a token of the local network sent to the relay (and the opposite): nothing is forgotten', what='other channel')
            c.eq((shape(drive('lan', f'sog_relay={rel_b}; sog_lan_9999={lan_b}')), names()), (ok_lan, ['lan', 'relay']), 'the cookie of the other channel and the cookie of another port are ignored', what='other port')
            c.eq((shape(drive('poste', f'sog_lan_8123={lan_b}; sog_relay={rel_b}')), names()), ((200, b'{"ok": true}', clear_lan, 'no-store', True), ['lan', 'relay']),
                 'on the workstation itself no cookie is read: nothing forgotten, no error', what='poste')
            dev_b = next(d['id'] for d in D.devices() if d['channel'] == 'lan')
            r = drive('lan', f'sog_lan_8123={rel_b}', path=key[1] + f'?device={dev_b}&id={dev_b}', headers={'X-Device': dev_b}, size=14, body=b'{"id":"' + dev_b.encode()[:7])
            c.eq((r.status, names()), (200, ['lan', 'relay']), 'a query, a header and a body naming another device change nothing', what='parameters')
            r = drive('lan', f'sog_lan_8123={lan_b}', size=100000)
            c.eq((r.status, r.closed, r.read, names()), (413, True, 0, ['lan', 'relay']), 'a body of 100000 bytes announced: 413, the connection closed, the body not read, nothing forgotten', what='413')
            # the doors: every other path and method stays 401; the variants of the path do not open another route
            for ch in ('lan', 'relay'):
                got = [drive(ch, '', method=m, path=p).status for m, p in (('GET', key[1]), ('POST', '/__setup/devices'), ('POST', '/__setup/devices/revoke'), ('POST', '/__setup/regen/job'), ('POST', '//__setup/devices/forget-me'),
                                                                     ('POST', key[1] + '/'), ('POST', '/__setup/devices/forget-me%2F'), ('POST', '/__setup/devices/FORGET-ME'))]
                c.eq(got, [401] * 8, f'{ch}: a device not paired gets 401 on GET of this path, on every other route and on the variants of the path', what='401 ' + ch)
            c.eq((drive('lan', headers={'Host': 'evil.example:8123'}).status, drive('relay', headers={'X-Forwarded-Proto': 'http'}).status), (403, 403), 'the doors before it still refuse: a foreign Host on the local network, no https at the relay', what='doors')
            c.eq(drive('lan', headers={'X-SOG-Setup': '0'}).status, 403, 'the origin control of do_POST stays after the doors', what='origin')
            # the log
            drive('lan', f'sog_lan_8123={lan_b}')
            drive('relay', f'sog_relay={rel_b}')
            text = ' | '.join(said)
            c.eq(len(said), 4, 'the console says each forgetting (the four that removed a device), and nothing for the others', what='log count')
            c.eq(any(x in text for x in (lan_a, lan_b, rel_a, rel_b, dev_b)), False, 'the console never says a cookie nor the id of a device', what='log secret')
            c.ok('Relais' in text and 'Réseau local' in text, text, 'the console names the channel')
        finally:
            D.FILE, D._devices['mtime'], L.RELAY.host, L.LAN['hosts'], L.say, L.regen = saved
        after = (real.stat().st_mtime_ns, real.stat().st_size) if real.exists() else None
        c.eq(after, before, 'the real file of the paired devices (tools/.devices.json) was not touched', what='real file')


@case('K2216', 'A library of the reading of the PDFs installed AFTER the launcher started is found by the next child, without restarting the launcher, in each of the three places where the install script puts it (the user site: `--user`; the site of the virtual environment or of the system; the folder of the suite `.launcher/pylibs/pyXY` when the Python is managed by another tool), '
      'because every reading and every reading of the state is a NEW `python -I` child that receives the folders of the packages computed at THAT moment (`pdf_guard._dirs()`); a place that `_dirs()` does not give (the user site when it is switched off, a folder aside) stays unseen; '
      'and the script installs into the Python that the launcher runs (same search in lancer.* and installer_bibliotheques.*, `pip` called by `sys.executable`), so the sentence « puis relancez le lanceur » is not needed.',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist (21 Dec 2026): « les enfants tournent sous `python -I`, qui MASQUE le site utilisateur. Si install_libs.py installe avec `--user`, ou dans un autre Python que celui du lanceur, l\'enfant ne verra jamais la bibliothèque, relance ou pas » — the proof is made OFFLINE: a dummy package put where the script installs, the launcher already running, then a reading of the state; '
           'until it is green the sentence stays as it is')
def k2216(c):
    import importlib
    import site
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    pg, ol, il = importlib.import_module('pdf_guard'), importlib.import_module('optional_libs'), importlib.import_module('install_libs')
    name = 'sogfakelib'

    def put(folder):
        folder = Path(folder)
        (folder / name).mkdir(parents=True, exist_ok=True)
        (folder / name / '__init__.py').write_text('VALUE = 1\n', encoding='utf-8')
        info = folder / f'{name}-1.5.dist-info'
        info.mkdir(exist_ok=True)
        (info / 'METADATA').write_text(f'Metadata-Version: 2.1\nName: {name}\nVersion: 1.5\n', encoding='utf-8')

    saved = (pg.MINIMA, pg.PURPOSES, pg.GROUPS, pg.BOUNDS_ERROR, ol.SUITE_LIBS, site.getusersitepackages, site.getsitepackages, site.ENABLE_USER_SITE, dict(pg._STATUS))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        user, system, suite, aside = td / 'user', td / 'system', td / 'suite', td / 'aside'
        for d in (user, system, aside):
            d.mkdir()
        try:
            pg.MINIMA, pg.PURPOSES, pg.GROUPS, pg.BOUNDS_ERROR = [(name, '1.0', None)], {k: (name,) for k in ('text', 'vectors', 'ocr')}, [], None
            ol.SUITE_LIBS = str(suite)
            site.getusersitepackages, site.getsitepackages, site.ENABLE_USER_SITE = (lambda: str(user)), (lambda: [str(system)]), True

            def state():
                pg._STATUS.update(at=0.0, value=None)      # the page asks again after the 5 seconds of the cache (STATUS_TTL)
                st = pg.status()
                return st['ready']['text'], st['cause']['text'], st['packages'][0]['state']
            c.eq(state(), (False, 'absent', 'missing'), 'the launcher is running and the library is not there: the reading is not ready, the cause is « absent »', what='before')
            c.ok(pg.STATUS_TTL <= 10, pg.STATUS_TTL, 'the cache of the state is a few seconds only')
            for label, where in (('the user site (--user)', user), ('the site of the virtual environment or of the system', system), ('the folder of the suite (managed Python)', Path(ol.suite_libs_dir()))):
                put(where)
                c.eq(state(), (True, None, 'ok'), f'installed in {label} AFTER the start: the next reading of the state finds it, no restart', what=label)
                shutil.rmtree(where)
                where.mkdir(parents=True) if where in (user, system) else None
                c.eq(state(), (False, 'absent', 'missing'), f'removed again from {label}: not ready again', what='gone ' + label)
            put(aside)
            c.eq(state(), (False, 'absent', 'missing'), 'a place that `_dirs()` does not give (a folder aside) stays unseen', what='aside')
            put(user)
            site.ENABLE_USER_SITE = False
            c.eq(state(), (False, 'absent', 'missing'), 'with the user site switched off (-s, PYTHONNOUSERSITE) the child is not given it: the library of `--user` stays unseen', what='no user site')
            site.ENABLE_USER_SITE = True
            c.eq(state(), (True, None, 'ok'), 'with the user site on, it is found', what='user site on')
        finally:
            pg.MINIMA, pg.PURPOSES, pg.GROUPS, pg.BOUNDS_ERROR, ol.SUITE_LIBS, site.getusersitepackages, site.getsitepackages, site.ENABLE_USER_SITE = saved[:8]
            pg._STATUS.update(saved[8])
    # the place of the install and the Python: the command, then the scripts of the launcher
    cmd_user, cmd_venv = il.pip_command(['x'], venv=False), il.pip_command(['x'], venv=True)
    cmd_suite = il.pip_command(['x'], venv=False, target=ol.suite_libs_dir())
    c.eq(('--user' in cmd_user, '--user' in cmd_venv, '--target' in cmd_suite, '--user' in cmd_suite), (True, False, True, False), 'the script installs with --user outside a virtual environment, in the environment inside one, in the folder of the suite when the Python is managed by another tool', what='pip command')
    c.eq((cmd_user[0], cmd_venv[0]), (sys.executable, sys.executable), 'pip is called by the Python that runs the script', what='interpreter')
    def block(path):
        text = (ROOT / path).read_text(encoding='utf-8')
        return re.findall(r'(?m)^(?:py -3 --version.*|if not defined PY python3? --version.*)$', text)
    c.eq(block('lancer.cmd'), block('installer_bibliotheques.cmd'), 'Windows: lancer.cmd and installer_bibliotheques.cmd search Python in the same order (py -3, python, python3)', what='windows search')
    c.eq(all('tools/find_python.sh' in (ROOT / f).read_text(encoding='utf-8') for f in ('lancer.sh', 'installer_bibliotheques.sh')), True, 'macOS and Linux: both scripts read the same search (tools/find_python.sh)', what='unix search')


@case('K2358', 'AircraftDB/aircraft_types.txt holds only codes that exist (the user, 21 Dec 2026: « un code inexistant est écarté, sauf création volontaire »): B48F (SimBrief\'s own code for the 747-8, the real one is B748), BE6G (BE60), CONS (CONI), CRJ5 (CRJ7), E13L (SimBrief\'s own, the real one is E35L), E19L (E190) and EVAL (EV97, EVOT) are not in it, their real codes are, and no code is listed twice',
      'K', static=True, tags=('data',),
      rule='the user (21 Dec 2026): the types the suite proposes are real ICAO designators; the internal codes of SimBrief and the simulator are not proposed')
def k2358(c):
    lines = [ln.strip() for ln in (c.root / 'AircraftDB' / 'aircraft_types.txt').read_text(encoding='utf-8').splitlines()]
    codes = [ln for ln in lines if ln and not ln.startswith('#')]
    c.eq(sorted({k for k in ('B48F', 'BE6G', 'CONS', 'CRJ5', 'E13L', 'E19L', 'EVAL') if k in codes}), [], 'the codes that do not exist are not listed', what='absent')
    c.eq(sorted({k for k in ('B748', 'BE60', 'CONI', 'CRJ7', 'E190', 'E35L', 'EV97', 'EVOT') if k not in codes}), [], 'their real codes are listed', what='real')
    c.eq(sorted({k for k in codes if codes.count(k) > 1}), [], 'no code is listed twice', what='duplicates')


@case('K2357', 'The static files of the charts (`data/local/charts/…`) and of the VAC sheets (`data/local/vac/…`) are never served: the launcher refuses them (`hidden()` on the path as written AND on the real path), whatever the way the path is spelled (case, dots, `..`, `//`, `%2e`), and a paired device of the local network or of the relay reaches the static server only through that refusal; a file outside `data/local/` is still served',
      'K', static=True, tags=('launcher', 'security'),
      rule='Sécurisation (21 Dec 2026, the second way to the charts: the static files): no chart route is open to the local network or to the relay, and no static path of the charts is either; the closed list of the hidden folders is hidden()')
def k2357(c):
    import importlib
    import os
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')

    class Req:
        headers = {}
        client_address = ('192.168.1.20', 5000)

        def __init__(self, path):
            self.path = path

        def _local_host(self):
            return True

        def _ivao_return(self, path):
            return False

        def _same_origin(self):
            return True

        def _relaxed_navigation(self, path):
            return False

        def translate_path(self, path):
            parts = [x for x in urllib.parse.unquote(path.split('?')[0]).split('/') if x not in ('', '.')]
            return os.path.join(L.ROOT, *parts)
    refuse = lambda path: types.MethodType(L.Setup._refused, Req(path))()
    closed = ['/data/local/charts/lfpg-iac.pdf', '/data/local/charts/pages.json', '/data/local/charts/sub/dir/a.png', '/data/local/charts/', '/data/local/vac/LFRS.pdf',
              '/data/local/vac/x/y.json', '/data/local/vac', '/Data/Local/Charts/X.PDF', '/DATA/LOCAL/VAC/lfrs.pdf', '/data/local./charts/a.pdf', '/data/local /vac/a.pdf', '/data/./local/charts/a.pdf',
              '//data//local//charts//a.pdf', '/data/x/../local/charts/a.pdf', '/data/%6cocal/charts/a.pdf', '/data/%2e/local/vac/a.pdf', '/data/local/charts/a.pdf?x=1', '/data/local/vac/a.pdf#f',
              '/data/local/charts/..%2fvac/a.pdf', '/data/local/charts/a.pdf::$DATA']
    got = {u: refuse(u) for u in closed}
    c.eq({u: bool(v) for u, v in got.items()}, {u: True for u in closed}, 'every spelling of a path under data/local/charts or data/local/vac is refused by the static server (« chemin »)', what='closed')
    c.eq(sorted(u for u, v in got.items() if v not in ('chemin',)), [], 'and the reason is the path, never the host or the origin', what='reason')
    c.eq([refuse(u) for u in ('/index.html', '/modules/data/meta.js', '/data/disponibilites/_index.json')], ['', '', ''], 'a file outside data/local/ is still served (the refusal is not « everything »)', what='open')
    kept = L.hidden
    try:
        L.hidden = lambda parts: False
        opened = [u for u in closed if refuse(u) == '' and ':' not in u and '\\' not in u]
    finally:
        L.hidden = kept
    c.ok(len(opened) >= 15, 'with hidden() emptied, only %d of the paths are served' % len(opened), 'the case is red when hidden() lets data/local through (the refusal tested is hidden() itself)')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    do_get = src[src.index('    def do_GET(self):'):src.index('    def do_POST(self):')]
    refused = src[src.index('    def _refused(self):'):src.index('    def _ivao_return(self')]
    c.eq([do_get.index('self._lan_gate() or self._relay_gate()') < do_get.index('self._refused()'), do_get.index('self._refused()') < do_get.index('super().do_GET()'), refused.count('hidden(')],
         [True, True, 2], 'a paired device passes the two gates, then _refused(), then the static server: the path as written and the real path are both checked', what='order')
    c.eq(sorted(r for m, r in L.ROUTES if 'chart' in r or 'vac' in r.split('/')[-1] if L.ROUTES[(m, r)][1] == 'lan' or L.ROUTES[(m, r)][2]), [],
         'no route of the charts or of the VAC sheets is open to the local network or to the relay', what='routes')


@case('K2440', 'ALPHA 7, first user (the ergonomist, 22 Dec 2026): NO answer of the launcher carries a path of the workstation (the name of the Windows account): `regen_jobs.clean_error`, the filter of the generic handler of the jobs and of every answer of route.py, replaces the folder of the data by « data », the suite by « suite », any user folder by « ~ » (with the Python spelling of the doubled bars too) — « Base introuvable : C:\\Users\\<account>\\…\\data\\sia\\base » never reaches the screen',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026: « la réponse du lanceur ne porte jamais un chemin ni le nom du compte Windows »; Sécurisation: the central cause is clean_error, which removed secrets only')
def k2440(c):
    import importlib
    import os
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        base = os.path.join(data, 'sia', 'base')
        texts = ['Base introuvable : ' + base, repr(ValueError('Base introuvable : ' + base)), f'OSError: [Errno 2] {base}', 'Base introuvable : C:\\Users\\bob\\AppData\\Local\\x\\data\\sia\\base', 'failed at /Users/alice/sog/data/x', 'failed at /home/carol/sog']
        got = [RJ.clean_error(t, {'data': data}) for t in texts]
        bad = [g for g in got if re.search(r'[A-Za-z]:[\\/]|/Users/|\\Users\\|/home/|bob|alice|carol', g) or td in g or td.replace('\\', '\\\\') in g]
        c.eq(bad, [], 'no answer filtered by clean_error holds a drive letter, a user folder, an account name or the folder of the data', what='clean_error')
        c.ok(got[0].startswith('Base introuvable : data'), 'kept', f'the text keeps what is useful, the data folder said « data »: {got[0]!r}')
    c.eq(RJ.clean_error('http://h/x?token=abc&x', None), 'http://h/x?token=<secret>&x', 'the secrets are still removed (the filter keeps its first job)', what='secrets')


@case('K2441', 'ALPHA 7: every text of an exception or of the output of a child process that tools/launch.py puts in an answer, in a console line shown by the page or in the log of a job goes through `_fault` (a CODE and a constant sentence, the detail to the console) or `_out` (the output of a child, without its exception lines), never `str(e)`, `_clean(e)` or a `{e}` and never `.stdout` / `.stderr` raw: a static sweep of the whole file (the cases that only read a child\'s output to decide, never to show it, are named here)',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 22 Dec 2026 (the sites 204, 259, 1701, 1712, 1993, 3106, 3450, 3686, 3698, 3840, 4392 of the head 85d45511a5): « un balayage statique des str(e) dans les valeurs de réponse »')
def k2441(c):
    import ast
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    parents = {}
    for n in ast.walk(tree):
        for ch in ast.iter_child_nodes(n):
            parents[ch] = n
    cleaners = {'_fault'}      # an exception goes into an answer ONLY as a code (ALPHA 7, the ergonomist 22 Dec 2026: no text of an exception to a screen or an answer; Sécurisation: `_clean(e)` is not enough)
    child_ok = {'_out'}      # the output of a child: cleaned AND its lines that are the text of an exception or of a trace removed
    own_text = {'NotPublic'}      # an exception class of the suite whose text IS a sentence written by the suite (the refusal to relay a private host)
    quiet = {'say', 'print'}      # a console line of the launcher (its own window), not an answer
    reads_only = {'confirm_status', 'suite_version'}      # they PARSE the output of a child (« Oui », a version number), they never show it

    def under(node, names, stop):
        p = parents.get(node)
        while p is not None and p is not stop:
            if isinstance(p, ast.Call):
                f = p.func
                if (f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None) in names:
                    return True
            p = parents.get(p)
        return False

    def func_of(node):
        p = parents.get(node)
        while p is not None and not isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef)):
            p = parents.get(p)
        return p.name if p else '<module>'
    flagged = []
    for h in ast.walk(tree):
        types_ = {t.id for t in ast.walk(h.type) if isinstance(t, ast.Name)} if isinstance(h, ast.ExceptHandler) and h.type is not None else set()
        if isinstance(h, ast.ExceptHandler) and h.name and not (types_ & own_text):
            for st in h.body:
                for n in ast.walk(st):
                    if isinstance(n, ast.Name) and n.id == h.name and isinstance(n.ctx, ast.Load):
                        par = parents[n]
                        shown = (isinstance(par, ast.Call) and isinstance(par.func, ast.Name) and par.func.id in ('str', '_clean', 'clean_text', 'clean_error')) or isinstance(par, ast.FormattedValue)
                        if shown and not under(n, cleaners | quiet, h):
                            flagged.append((n.lineno, func_of(n), 'exception'))
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and n.attr in ('stdout', 'stderr') and isinstance(n.ctx, ast.Load) and func_of(n) not in reads_only and func_of(n) != '<module>' and not isinstance(parents.get(n), ast.For) and not under(n, child_ok | quiet, None):      # `for line in p.stdout` : the loop body is the one that cleans each line (aircraft_rebuild)
            flagged.append((n.lineno, func_of(n), n.attr))
    c.eq(sorted(set(flagged)), [], 'no `str(e)`, no `{e}` and no child output goes into an answer, a job log or a page line without the cleaner (the account name never leaves the workstation)', what='sweep')


@case('K2442', 'ALPHA 7 (the ergonomist, 22 Dec 2026): the answer of a route computation that is refused or fails carries ONE CODE of a closed list (`no_base`, `invalid`, `failed`) and a constant sentence — NEVER the text of the exception, which may hold a path of the workstation or a file name (« Base introuvable : C:\\Users\\<account>\\…\\data\\sia\\base »): a missing base (the old engine\'s text, or the `code` of the new one), an OSError that names a file, a ValueError with a path in it; the detail goes to the journal of the job, cleaned; the guard does not depend on the engine\'s wording',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026: « la réponse du calcul de route ne porte qu\'un CODE de la liste fermée (ici pas de base), JAMAIS un chemin ni un texte libre » — red first: a missing base gives the code and no « C:\\ », « /Users/ » or « \\Users\\ » in the body')
def k2442(c):
    import importlib
    import types
    import json
    import os
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tools' / 'regen'))
    RJ = importlib.import_module('regen_jobs')
    if ('route', 'compute') not in RJ.REGISTRY:
        RJ.load_verbs()
    R = types.SimpleNamespace(**RJ.REGISTRY[('route', 'compute')][0].__globals__)
    plan = importlib.import_module('route_engine.plan')
    logs = []

    class Job:
        def cancelled(self):
            return False

        def log(self, *a):
            logs.append(' '.join(str(x) for x in a))

        def step(self, *a, **k):
            pass

    class NoBase(ValueError):
        code = 'no_base'
    saved = plan.compute
    seen = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = os.path.join(td, 'data')
            os.makedirs(data)
            base = os.path.join(data, 'sia', 'base')
            ctx = {'data': data, 'secrets': None}
            for what, exc in (('old engine', ValueError('Base introuvable : ' + base)), ('new engine', NoBase('no base')), ('os error', OSError(2, 'No such file', os.path.join(td, 'x.json'))),
                              ('value error', ValueError('adep inconnu : ' + os.path.join(td, 'y'))), ('other', KeyError(base))):
                def boom(*a, **k):
                    raise exc
                plan.compute = boom
                logs.clear()
                res = R._compute_fresh(Job(), {'adep': 'LFPG', 'adest': 'LFMN', 'fl': 100}, ctx)
                body = json.dumps(res, ensure_ascii=False)
                leak = bool(re.search(r'[A-Za-z]:[\\/]|/Users/|\\Users\\|Users', body)) or td in body or td.replace('\\', '\\\\') in body or 'x.json' in body or 'sia' in body
                seen[what] = (res.get('ok'), res.get('code'), res.get('reason'), leak, any(td in l for l in logs))
    finally:
        plan.compute = saved
    want = {'old engine': (False, 'no_base', 'invalid', False, False), 'new engine': (False, 'no_base', 'invalid', False, False), 'os error': (False, 'failed', 'failed', False, False),
            'value error': (False, 'failed', 'invalid', False, False), 'other': (False, 'failed', 'failed', False, False)}
    c.eq(seen, want, 'a refused or failed computation answers a code of the closed list and a constant sentence: no drive letter, no « Users », no file name, no folder of the data in the body or in the journal of the job', what='answers')


@case('K2443', 'ALPHA 7 (Sécurisation, 22 Dec 2026): the result of EVERY job is cleaned at the exit, whatever the verb: a verb that returns `str(e)` of an OSError (a file name, the account of the workstation) in any nested field of its result — a dict, a list, a tuple, deeper than the bound — gives the page and the file of the last job a result with no drive letter, no « Users », no folder of the data (`regen_jobs.scrub`, read by the job runners); the other values (numbers, booleans, strings without a slash) come back as they were',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 22 Dec 2026: « nettoie le résultat À LA SORTIE : à l\'endroit où le lanceur sérialise l\'état d\'un travail ; une seule fonction ferme les ~30 sites sans les toucher un à un »')
def k2443(c):
    import importlib
    import json
    import os
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    J = importlib.import_module('regen_jobs')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        os.makedirs(data)
        leak = os.path.join(data, 'sia', 'base', 'x.json')
        deep = {'a': 1}
        for _ in range(J.SCRUB_DEPTH + 3):
            deep = {'k': [deep, leak]}

        def verb(job, a, ctx):
            return {'ok': False, 'reason': 'failed', 'message': str(OSError(13, 'denied', leak)), 'rows': [{'error': repr(PermissionError(leak))}, ('t', leak), 'C:\\Users\\bob\\x\\y', '/Users/alice/z'], 'n': 3, 'flag': True,
                    'plain': 'no slash here', 'deep': deep, 'ctxpath': leak}
        for kind, registry in (('read', {('t', 'v'): (verb, lambda a: {})}), ):
            jobs = J.Jobs(registry, ctx={'data': data, 'secrets': data}, auto_resume=False)
            got = jobs.start('t', 'v', {})
            job = jobs.reads.get(got['job']) or jobs.cur
            job.thread.join(20)
            body = json.dumps(jobs.view(got['job']), ensure_ascii=False)
            res = job.data['result']
        bad = re.search(r'[A-Za-z]:[\\/]|/Users/|\\Users\\|Users|bob|alice', body) or td in body or td.replace('\\', '\\\\') in body
        c.eq((bool(bad), res['n'], res['flag'], res['plain'], res['ok'], isinstance(res['rows'][1], tuple)), (False, 3, True, 'no slash here', False, True), 'the result of the job is clean in every field (nested, tuple, deep) and keeps what is not a path', what='exit')
    c.eq(J.scrub({'a': ['C:\\Users\\bob\\f']}, ''), {'a': ['~\\f']}, 'the function alone: a user folder becomes « ~ »', what='scrub')
    c.eq(J.scrub({'C:\\Users\\bob\\x.json': 1, 'plain': 2}, ''), {'~\\x.json': 1, 'plain': 2}, 'the KEYS of a dict are cleaned too (a dict indexed by a file name or a path)', what='keys')
    c.eq(J.scrub(['C:\\Users\\Jean Dupont\\AppData\\x', '/Users/Jean Dupont/sog/x', '/home/ann marie/q', 'C:\\Users\\bob failed', 'C:\\Users\\bob\\f and C:\\Users\\al\\g'], ''), ['~\\AppData\\x', '~/sog/x', '~/q', '~ failed', '~\\f and ~\\g'], 'an account whose name holds a SPACE goes whole, never a fragment (« ~ Dupont »); a name followed by no separator goes up to its first space', what='space')


@case('K2446', 'ALPHA 7 (the ergonomist, 22 Dec 2026): the text of an EXCEPTION never leaves a job: a verb that returns or raises « <urlopen error [WinError 10061] … » (or an [Errno n], a Traceback) gives the screen the closed code « error »; the detail stays in the Journal of the job',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026 (ALPHA 7): « le lanceur rend un code de liste fermée, jamais un texte libre ; aucune chaîne d\'exception ne sort du lanceur vers un écran ou une réponse /__setup/ : elle va au Journal du lanceur »')
def k2446(c):
    import importlib
    import json
    import os
    import tempfile
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    J = importlib.import_module('regen_jobs')
    boom = urllib.error.URLError(ConnectionRefusedError(10061, 'No connection could be made because the target machine actively refused it'))

    def returns(job, a, ctx):
        return {'ok': False, 'message': str(boom), 'rows': ['fine', 'Traceback (most recent call last): x', 'ENR 5.1 : [Errno 11001] getaddrinfo failed'], 'n': 2}

    def raises(job, a, ctx):
        raise boom
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        for name, fn in (('returns', returns), ('raises', raises)):
            jobs = J.Jobs({('t', 'v'): (fn, lambda a: {})}, ctx={'data': td, 'secrets': td}, auto_resume=False)
            got = jobs.start('t', 'v', {})
            job = jobs.reads.get(got['job']) or jobs.cur
            job.thread.join(20)
            view = jobs.view(got['job'])
            seen[name] = (job.data['result'], bool(re.search(r'urlopen|WinError|Errno|Traceback|getaddrinfo', json.dumps(view))), any('urlopen' in l or 'WinError' in l for l in view.get('log', [])))
    c.eq(seen, {'returns': ({'ok': False, 'message': 'error', 'rows': ['fine', 'error', 'error'], 'n': 2}, False, False),
                'raises': ({'message': 'error'}, False, False)},
         'the strings that are the text of an exception become the code « error » (a returned one, a raised one), the rest stays; the `log` of the job, which GET regen/job serves, has no text of an exception either (the detail goes to the console of the launcher)', what='raw')


@case('K2447', 'ALPHA 7 (the ergonomist, 22 Dec 2026): what the page keeps of a failed source is a CODE and the SITE — `offline` (no route) or `host` (the site that does not answer, read without trust: letters, digits, dots, dashes), never the text of an exception; the four phrases (« pas de réseau », « {h} ne répond pas ») exist in the four languages',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026 (ALPHA 7): « À l\'écran, la phrase : « ENR 5.1 : pas de réseau. » (ou « … : {site} ne répond pas. ») »')
def k2447(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the model was not read')
        return
    script = r"""
import { sourceRows, hostOf, fetchOutcome } from './modules/data/model.js';
import { TX } from './modules/data/texts.js';
const z = { sources: {
  enr51: { state: 'failed', error: 'network', host: 'www.sia.aviation-civile.gouv.fr' },
  navcan: { state: 'failed', error: 'network', offline: true },
  bad: { state: 'failed', error: 'network', host: '<img src=x onerror=1>' },
  ok: { state: 'downloaded', files: 1, bytes: 2, offline: true, host: 'x.org' } } };
const rows = sourceRows(z).map(r => [r.id, r.offline, r.host]);
const out = fetchOutcome({ state: 'done', result: { fetched: [], unchanged: [], failed: [
  { zone: 'fr', source: 'enr51', error: 'network', host: 'www.sia.aviation-civile.gouv.fr', offline: true, message: 'M' },
  { zone: 'fr', source: 'x', error: 'network', host: 'a b' }] } }).failed.map(f => [f.source, f.offline ?? null, f.host ?? null, f.message ?? null]);
const lang4 = k => Array.isArray(TX.fetchError[k]) && TX.fetchError[k].length === 4 && TX.fetchError[k].every(t => typeof t === 'string' && t.length > 2);
console.log(JSON.stringify({ rows, out, hosts: [hostOf('a.b-c.org'), hostOf('a b'), hostOf('-x'), hostOf(5), hostOf('x'.repeat(300))], four: [lang4('hostDown')], h: TX.fetchError.hostDown.every(t => t.includes('{h}')) }));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:400]}
    c.ok('error' not in out, out.get('error'), 'the model and the texts of Données are read by Node')
    if 'error' in out:
        return
    c.eq(out['rows'], [['enr51', False, 'www.sia.aviation-civile.gouv.fr'], ['navcan', True, ''], ['bad', False, ''], ['ok', False, '']],
         'sourceRows carries `offline` and the `host` of a FAILED source only; a host that is not a plain host name is dropped', what='rows')
    c.eq(out['out'], [['enr51', True, 'www.sia.aviation-civile.gouv.fr', 'M'], ['x', None, None, None]], 'the outcome of a download keeps `offline` and a valid `host`, drops an invalid one', what='outcome')
    c.eq((out['hosts'], out['four'], out['h']), (['a.b-c.org', '', '', '', ''], [True], True), 'hostOf reads a plain host name only; « {h} ne répond pas » is written in the four languages', what='phrases')


@case('K2449', 'ALPHA 7 (the ergonomist, 23 Dec 2026): a text of Données with a placeholder « {op} », « {failed} »… is never drawn without its values (« Une opération est en cours : {op}. » under « Réessayer »), and the end of a build that failed with nothing to name says « Base non construite. », never « … : 0 en échec () »: a static sweep of every `tt(TX.<path>)` of the module, and the bare sentences in the four languages',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026 (ALPHA 7, b and c): « Jamais d\'accolades à l\'écran » ; « Base non construite. seule quand rien n\'a échoué ; « … : {n} en échec ({liste}) » seulement si n > 0 et la liste non vide »')
def k2449(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the texts were not read')
        return
    script = r"""
import { TX } from './modules/data/texts.js';
const out = {};
(function walk(o, path) {
  if (Array.isArray(o)) {
    const first = typeof o[0] === 'string' ? o : Array.isArray(o[0]) && typeof o[0][0] === 'string' ? o[0] : null;
    if (first) { const m = /\{(\w+)\}/g, vars = []; let r; while ((r = m.exec(first[0]))) vars.push(r[1]); if (vars.length) out[path] = vars; }
    return;
  }
  if (o && typeof o === 'object') for (const k of Object.keys(o)) walk(o[k], path ? path + '.' + k : k);
})(TX, 'TX');
const lang4 = (row) => Array.isArray(row) && row.length === 4 && row.every(t => typeof t === 'string' && t.length > 3);
console.log(JSON.stringify({ vars: out, bare: [lang4(TX.sumFailedBare), lang4(TX.setSum.buildFailedBare)], noBraces: [TX.sumFailedBare, TX.setSum.buildFailedBare.map(t => t.replace('{s}', 'x'))].flat().every(t => !/[{}]/.test(t)) }));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:400]}
    c.ok('error' not in out, out.get('error'), 'the texts of Données are read by Node')
    if 'error' in out:
        return
    bare = []
    for f in sorted((ROOT / 'modules' / 'data').glob('*.js')):
        if f.name == 'texts.js':
            continue
        for m in re.finditer(r'\btt\(\s*(TX(?:\.\w+)+)\s*\)', f.read_text(encoding='utf-8')):
            if m.group(1) in out['vars']:
                bare.append((f.name, m.group(1)))
    c.eq(bare, [], 'no text that has a {placeholder} is drawn by `tt(TX.…)` without values', what='placeholders')
    c.eq((out['bare'], out['noBraces']), ([True, True], True), '« Base non construite. » and the bare sentence of the other sets exist in the four languages, without braces', what='bare')


@case('K2359', 'The first-start offer of PDF reading (`tools/install_libs.py --propose`, called by lancer.cmd and lancer.sh, so by lancer.command; Sécurisation, 22 Dec 2026, conditions a to g): one question, only in a real terminal, only the exact letter accepts, a refusal is written once as a presence-only file, nothing is passed from the launcher, and the start is never delayed',
      'K', static=True, tags=('launcher', 'security'),
      rule='Sécurisation (22 Dec 2026): a. the state is the one pdf_guard reads (no network, no import); b. the question and the answer live in install_libs.py, only « o » accepts, empty/end of input/another word/delay refuse, no --yes, lancer.* never passes its arguments; c. no terminal, no question; d. the list before the answer (interpreter, packages and bounds, destination, the TWO origins, wheels only); e. once, a presence-only file outside data/ and git; f. only by lancer.* opened by hand, the three variants together; g. nothing but PDF reading')
def k2359(c):
    import importlib
    import subprocess
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    IL = importlib.import_module('install_libs')
    OL = importlib.import_module('optional_libs')
    PG = importlib.import_module('pdf_guard')
    pdf = [p for g in OL.load() if g['id'] == 'pdf' for p in g['packages']]
    ok = {'pypdf': '6.21.4', 'pdfplumber': '0.11.10', 'Pillow': '13.0.0', 'pdfminer.six': '20260107', 'pypdfium2': '5.15.2', 'rapidocr-onnxruntime': None}
    gone = {k: None for k in ok}
    td = Path(tempfile.mkdtemp(prefix='k2359-'))

    def play(answer, lang='fr', versions=(gone, ok), tty=True, state=None, wait=5, version=(3, 12, 8)):
        out, asked, runs, reads = [], [], [], []
        seq = iter(versions)

        queue = list(answer) if isinstance(answer, list) else None      # a list: one answer per question (31 Dec 2026: « d » shows the details, then the question comes back)

        def ask(q):
            asked.append((q, list(out)))
            a = (queue.pop(0) if queue else EOFError()) if queue is not None else answer
            if isinstance(a, BaseException):
                raise a
            return a

        def have_of(names):
            reads.append(list(names))
            return next(seq, ok)
        rc = IL.propose(lang=lang, ask=ask, out=out.append, have_of=have_of, run=lambda cmd, **kw: (runs.append((cmd, kw)), subprocess.CompletedProcess(cmd, 0))[1], admin=False,
                        version=version, managed=False, tty=tty, state=str(state or (td / 'declined')), wait=wait)
        return rc, out, asked, runs, reads
    # c: no terminal, no question, nothing written, nothing run, the start goes on
    st = td / 'c'
    rc, out, asked, runs, reads = play('o', tty=False, state=st)
    c.eq((rc, out, asked, runs, reads, st.exists()), (0, [], [], [], [], False), 'no terminal (a pipe, a sub-process): nothing is said, asked, read, run or written', what='no terminal')
    # a: PDF reading already ready: nothing is proposed; the state is read for the PDF group only, through pdf_guard (the child runs under -I)
    st = td / 'a'
    rc, out, asked, runs, reads = play('o', versions=(ok,), state=st)
    c.eq((rc, out, asked, runs, reads == [[p[0] for p in pdf]]), (0, [], [], [], True), 'PDF reading ready: nothing is proposed; only the packages of the PDF group are read (no OCR)', what='ready')
    guard = (c.root / 'tools' / 'pdf_guard.py').read_text(encoding='utf-8')
    body = guard[guard.index('def versions('):guard.index('def _nums(')]
    c.ok("'-I'" in body and 'import importlib.metadata' in body and 'timeout=VERSION_TIMEOUT' in body, body[:200], 'the state is read by pdf_guard in an isolated child (-I), without importing the libraries, with a bounded delay')
    # b: the letter, the whole word or a REAL Enter accepts (SOG-0997, 31 Dec 2026: « O » is the default; the whole word is the ergonomist's); everything else refuses and is written once (e)
    for lang in IL.LANGS:
        yes = IL.YES_ONE[lang]
        for refusal in (' ', 'oo', 'n', 'yes ok', 'ouix', EOFError(), KeyboardInterrupt()):      # the empty line left this list: an Enter accepts (K3285); every silence and every other word still refuses
            st = td / f'b-{lang}-{abs(hash(repr(refusal)))}'
            rc, out, asked, runs, reads = play(refusal, lang=lang, state=st)
            c.eq((rc, len(asked), runs, st.exists()), (0, 1, [], True), f'{lang}: {refusal!r} refuses: nothing is run, the refusal is written, the start goes on', what=f'refusal {lang}')
        st = td / f'yes-{lang}'
        rc, out, asked, runs, reads = play(yes, lang=lang, state=st)
        c.eq((rc, len(runs), st.exists()), (0, 1, False), f'{lang}: « {yes} » accepts: pip is run once, nothing is written', what=f'accept {lang}')
        cmd = runs[0][0]
        c.ok('--only-binary' in cmd and ':all:' in cmd and '--isolated' in cmd and '--yes' not in cmd and not any('rapidocr' in x for x in cmd) and runs[0][1].get('stdin') == subprocess.DEVNULL,
             cmd, f'{lang}: roues seulement, --isolated, no --yes, pip stdin closed, the OCR is not part of it (g)')
    # the delay: no answer is a refusal (the question is not waited for)
    import threading
    st = td / 'delay'
    never = threading.Event()
    IL._asked['timed_out'] = False
    out, runs = [], []
    rc = IL.propose(lang='fr', ask=lambda q: never.wait(30), out=out.append, have_of=lambda names: gone, run=lambda *a, **k: runs.append(a), admin=False, version=(3, 12, 8), managed=False, tty=True, state=str(st), wait=0.3)
    c.eq((rc, runs, st.exists(), IL._asked['timed_out']), (0, [], True, True), 'no answer within the delay is a refusal: nothing is run, the refusal is written, the process leaves without waiting for the typed line', what='delay')
    IL._asked['timed_out'] = False
    never.set()
    # d: the list BEFORE the answer, on demand (the key « d »), four languages
    for lang in IL.LANGS:
        st = td / f'd-{lang}'
        rc, out, asked, runs, reads = play(['d', ''], lang=lang, state=st)
        before = '\n'.join(asked[1][1])
        c.ok(sys.executable in before and all(p[0] in before for p in pdf) and all(('>=' + p[1]) in before for p in pdf) and 'pypi.org' in before and 'files.pythonhosted.org' in before,
             before[-400:], f'{lang}: before the answer: the interpreter, each package with its bound, the destination and the TWO origins')
        c.ok(('--user' in before) or ('pylibs' in before), before[-400:], f'{lang}: the destination is said')
    # a ready or partly ready state with a library too new alone proposes nothing (never a lowering)
    rc, out, asked, runs, reads = play('o', versions=(dict(ok, pypdf='99.0.0'),), state=td / 'new')
    c.eq((rc, asked, runs), (0, [], []), 'a library newer than its bound is left as it is: nothing to propose', what='new')
    # e: the presence is enough, its content is never believed
    st = td / 'e'
    st.write_text('garbage \x00 {"declined": false}', encoding='utf-8')
    rc, out, asked, runs, reads = play('o', state=st)
    c.eq((rc, out, asked, runs, reads), (0, [], [], [], []), 'a file of any content means « already refused »: nothing is read, said or asked', what='presence')
    root = c.root
    gi = (root / '.gitignore').read_text(encoding='utf-8')
    L = importlib.import_module('launch')
    c.eq((IL.STATE_FILE.startswith(str(root / '.launcher')), re.search(r'^\.launcher/$', gi, re.M) is not None, L.hidden(['.launcher', 'libs_declined']), 'data' in Path(IL.STATE_FILE).relative_to(root).parts),
         (True, True, True, False), 'the refusal is in .launcher/ (outside data/, ignored by git, never served)', what='state place')
    # an error never blocks the start
    c.eq(IL.propose(lang='fr', ask=lambda q: 1 / 0, out=lambda *_: None, have_of=lambda n: 1 / 0, admin=False, version=(3, 12, 8), managed=False, tty=True, state=str(td / 'boom'), wait=1), 0, 'an error inside the offer is swallowed: the exit code is 0', what='never blocks')
    # the failure and the restart: « ready » only when the check afterwards proves it
    rc, out, asked, runs, reads = play('o', versions=(gone, gone), state=td / 'f1')
    c.eq((any('prêt.' in l and 'pas prêt' not in l for l in out), any('pas prêt' in l for l in out), any('Contrôle fait' in l for l in out)), (False, True, False), 'pip says nothing is ready: the offer says « pas prêt », never « prêt », never the restart sentence', what='proof')
    # f: the three variants ask together; nothing else calls the offer; no argument passes
    cmd = (root / 'lancer.cmd').read_text(encoding='utf-8')
    sh = (root / 'lancer.sh').read_text(encoding='utf-8')
    com = (root / 'lancer.command').read_text(encoding='utf-8')
    lines = lambda t, rx: [ln.strip() for ln in t.splitlines() if re.search(rx, ln) and not ln.lstrip().lower().startswith(('rem', '#'))]
    c.eq((lines(cmd, r'install_libs'), lines(sh, r'install_libs')), ([r'%PY% -I tools\install_libs.py --propose'], ['"$PY" -I tools/install_libs.py --propose']),
         'lancer.cmd and lancer.sh call the offer with -I and the one fixed flag, and nothing else (no %*, no "$@", no --yes, no --allow-pip-config)', what='calls')
    c.ok(re.search(r'exec sh \./lancer\.sh "\$@"', com) is not None, com, 'lancer.command hands over to lancer.sh: the three variants offer together')
    code_of = lambda t: [ln.strip() for ln in t.splitlines() if ln.strip() and not ln.lstrip().lower().startswith(('rem', '#'))]
    pos = lambda t, w: next(i for i, ln in enumerate(code_of(t)) if w in ln)
    c.ok(pos(cmd, 'install_libs.py') < pos(cmd, 'launch.py') and pos(sh, 'install_libs.py') < pos(sh, 'launch.py'), '', 'the offer comes BEFORE the launcher starts, so it never delays a running launcher')
    callers = []
    for f in sorted((root / 'tools').rglob('*.py')) + sorted(root.glob('*.cmd')) + sorted(root.glob('*.sh')) + sorted(root.glob('*.command')):
        if f.name in ('install_libs.py', 'lancer.cmd', 'lancer.sh') or '/test' in f.as_posix():
            continue
        if re.search(r'--propose|install_libs\.propose|IL\.propose', f.read_text(encoding='utf-8', errors='replace')):
            callers.append(f.relative_to(root).as_posix())
    c.eq(callers, [], 'nothing else asks for the offer: not the launcher, not the trial launcher, not launch_bare, not an update, not a device', what='callers')
    shutil.rmtree(td, ignore_errors=True)


@case('K2410', 'Python is never installed from the network without a question first (the ergonomist, 22 Dec 2026, rule of 16 Nov; form of 31 Dec 2026, SOG-0997): lancer.cmd asks before winget, lancer.sh before Homebrew or the system package manager, only when Python is missing; ONE sentence then the question ALONE, word for word in four languages, « O » as the default (a real Enter, the letter or the whole word installs; « n » or any other word, an end of input, no terminal or the delay install nothing), « d » says the exact command and its source then asks again, the same lines are said again when the install starts, a refusal says where to take Python by hand and stops',
      'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist, 22 Dec 2026 (Sécurisation observation h): « une question avant winget » : only when Python is missing; before any request, the question names what installs and from where; 31 Dec 2026 (the user said « oui », the reason of Sécurisation before his eyes: winget, brew and apt install for the whole computer): Enter = yes ONLY for a line really read on a terminal, never for a silence; on no, a sentence on where to take Python by hand, then the script stops, never a loop on a refusal')
def k2410(c):
    import os
    import subprocess
    import tempfile
    root = c.root
    cmd = (root / 'lancer.cmd').read_text(encoding='utf-8')
    sh = (root / 'lancer.sh').read_text(encoding='utf-8')
    c.ok(all(ord(ch) < 128 for ch in cmd), [ch for ch in cmd if ord(ch) >= 128], 'lancer.cmd stays ASCII (cmd.exe reads it in the console code page)')
    ip = cmd[cmd.index('\n:installpython\n'):cmd.index('\n:pydetails\n')]
    for word in ('Python manque sur ce poste, ou est trop ancien : la suite en a besoin.', 'Python is missing on this computer, or too old: the suite needs it.', 'Python fehlt auf diesem Rechner oder ist zu alt: Die Suite braucht es.',
                 'Falta Python en este equipo, o es demasiado antiguo: la suite lo necesita.', "L'installer maintenant avec winget (Microsoft) ? [O/n]  (d : details)", 'Install it now with winget (Microsoft)? [Y/n]  (d: details)',
                 'Jetzt mit winget (Microsoft) installieren? [J/n]  (d: Details)', 'Instalarlo ahora con winget (Microsoft)? [S/n]  (d: detalles)'):
        c.ok(f'echo {word}\n' in ip.replace('\r\n', '\n'), word, f'the sentence and the question, word for word: {word}')
    ps = [ln for ln in ip.splitlines() if 'powershell.exe' in ln]
    c.ok(len(ps) == 1 and ps[0].startswith('"%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -NoProfile -Command "') and 'choice ' not in ''.join(ln for ln in ip.splitlines() if not ln.startswith('rem')),
         ps, 'the line is read by the PowerShell of System32 (never the PATH), not by choice')
    p = ps[0] if ps else ''
    c.ok('if([Console]::IsInputRedirected){exit 9}' in p and p.index('while([Console]::KeyAvailable){$null=[Console]::ReadKey($true)}') < p.index('$n=0') and 'if($null -eq $l){exit 9}' in p and "if($l -eq ''){exit 10}" in p and '$n -lt 1200' in p and 'if(-not [Console]::KeyAvailable){exit 4}' in p and p.count('exit 10') == 2 and "if($w -eq 'd'){exit 11}" in p and p.rstrip().endswith('exit 1"'),
         p, 'what was typed before the question is flushed first (an early key never answers), no console = 9, end of input = 9, 120 s without a key = 4, a real empty line = 10, the letters or the whole word = 10, d = 11, anything else = 1')
    c.ok('if "%ANS%"=="10" set "OK=1"' in ip and 'if not defined OK set "DECLINED=1"' in ip and ip.index('if not defined OK exit /b') < ip.index('call :pydetails\n', ip.index('if not defined OK exit /b')) < ip.index('\nwinget install -e')
         and ip.count('goto :pyask') == 1 and 'if "%ANS%"=="11" goto :pyask' in ip,
         ip[-900:], 'the acceptance is POSITIVE (only 10 installs), the refusal exits BEFORE the details of the install and before winget, the details are said again before winget, only « d » (11) comes back to the question')
    c.ok('if not defined PY if defined DECLINED goto :declined' in cmd, '', 'a refusal goes to :declined, never to the installer page')
    dec = cmd[cmd.index('\n:declined'):cmd.index('\n:nopython')]
    c.ok('python.org/downloads' in dec and 'winget' not in dec and 'start ' not in dec and 'goto' not in dec and 'exit /b 1' in dec, dec, 'a refusal says where to take Python by hand and stops: nothing installed, nothing opened, no loop')
    c.eq(len(re.findall(r'^winget install -e', cmd, flags=re.M)), 1, 'one single install line in lancer.cmd (the details only SAY the command, behind « echo »)', what='one winget')
    det = cmd[cmd.index('\n:pydetails\n'):cmd.index('\n:pyalone\n')]
    wing = re.search(r'^winget install -e.*$', cmd, flags=re.M).group(0)
    c.ok(f'echo Commande : {wing}  (' in det and '--accept-package-agreements' in wing and '--accept-source-agreements' in wing and 'Microsoft' in det and 'Python Software Foundation' in det
         and all(w in det for w in ('ACCEPTE pour vous les accords', 'ACCEPTS for you the agreements', 'AKZEPTIERT fuer Sie die Vereinbarungen', 'ACEPTA por usted los acuerdos')), det,
         'the details give the WHOLE command that is run (agreements flags included), the source, and say in four languages that the agreements are accepted')
    c.ok('if not defined OK if not "%ANS%"=="1" call :pysilence' in ip, '', 'a plain « n » (code 1) does not say « No answer »: only a silence does')
    if os.name == 'nt':      # the real PowerShell line, without a console: nothing is ever read as an Enter
        bat = Path(tempfile.mkdtemp(prefix='k2410-')) / 'ps.cmd'
        bat.write_text('@echo off\r\n' + p + '\r\nexit /b %errorlevel%\r\n', encoding='ascii', newline='')
        codes = [subprocess.run(['cmd', '/c', str(bat)], input=data, capture_output=True, timeout=60).returncode for data in (b'', b'\r\n', b'o\r\n', b'oui\r\n')]
        c.eq(codes, [9, 9, 9, 9], 'without a console (a pipe, an empty input, a typed line through a pipe) the line is never read as an answer: code 9, nothing installed', what='no console')
        shutil.rmtree(bat.parent, ignore_errors=True)
    # lancer.sh: the question precedes every installer
    ipy = sh[sh.index('install_python() {'):sh.index('\nfind_python ||')]
    lines = [ln for ln in ipy.splitlines()]
    first_ask = [i for i, ln in enumerate(lines) if ln.strip().startswith('ask_install')]
    risky = [i for i, ln in enumerate(lines) if re.search(r'^\s*(brew install|sudo |if command -v (apt-get|dnf|pacman|zypper))|\bbrew install python', ln) and not ln.strip().startswith(('echo', '#'))]
    c.ok(len(first_ask) == 2 and risky and all(any(a < r for a in first_ask) for r in risky) and 'Installer Python 3 maintenant' not in sh,
         (first_ask, risky), 'lancer.sh asks before Homebrew AND before the system package manager')
    fn = sh[sh.index('python_cmd() {'):sh.index('\ninstall_python() {')]
    c.ok(fn.count('exit 1') == 3 and 'if ! is_terminal; then' in fn and 'if ! IFS= read -r answer; then' in fn and 'continue' in fn and fn.index('\n    flush_input\n    printf') > fn.index('while :;') and 'stty -icanon min 0 time 0; dd bs=4096 count=1' in fn, fn[-700:], 'what was typed before each question is flushed (stty/dd, nothing without a terminal), no terminal and end of input leave (exit 1); the only loop is the one of « d »; a refusal exits')
    shexe = shutil.which('sh')
    if shexe:
        f = Path(tempfile.mkdtemp(prefix='k2410-')) / 'ai.sh'
        f.write_text(fn + '\nis_terminal() { return 0; }\n( ask_install pkg ); echo rc=$?\n', encoding='utf-8', newline='\n')
        g = Path(f.parent) / 'ai-pipe.sh'
        g.write_text(fn + '\n( ask_install pkg ); echo rc=$?\n', encoding='utf-8', newline='\n')

        def play(script, lang, ans):
            r = subprocess.run([shexe, str(script)], input=ans.encode(), capture_output=True, env=dict(os.environ, LANG=lang, LC_ALL='', LC_MESSAGES=''))
            text = r.stdout.decode('utf-8', 'replace')
            return int(re.search(r'rc=(\d+)', text).group(1)), text
        said = {'fr_FR.UTF-8': ('o', 'Python manque sur ce poste, ou est trop ancien : la suite en a besoin.', 'L’installer maintenant avec le gestionnaire de paquets du système ? [O/n]   (d : détails) ', 'Pas de réponse : rien n’est installé.'),
                'en_US.UTF-8': ('y', 'Python is missing on this computer, or too old: the suite needs it.', 'Install it now with the system\'s package manager? [Y/n]   (d: details) ', 'No answer: nothing is installed.'),
                'de_DE.UTF-8': ('j', 'Python fehlt auf diesem Rechner oder ist zu alt: Die Suite braucht es.', 'Jetzt mit dem Paketmanager des Systems installieren? [J/n]   (d: Details) ', 'Keine Antwort: Es wird nichts installiert.'),
                'es_ES.UTF-8': ('s', 'Falta Python en este equipo, o es demasiado antiguo: la suite lo necesita.', '¿Instalarlo ahora con el gestor de paquetes del sistema? [S/n]   (d: detalles) ', 'Sin respuesta: no se instala nada.')}
        for lang, (yes, sentence, question, silence) in said.items():
            rc, text = play(f, lang, '\n')
            c.eq((rc, text.splitlines()[1], question in text), (0, sentence, True), f'{lang}: a real Enter installs; the sentence, then the question, word for word', what=f'enter {lang}')
            c.eq([play(f, lang, a)[0] for a in (yes + '\n', yes.upper() + '\n', ' ' + yes + ' \n')], [0, 0, 0], f'{lang}: the letter, in capital, with spaces around: accepts', what=f'accept {lang}')
            c.eq([play(f, lang, a)[0] for a in ('n\n', 'x\n', 'oo\n', ' \n', 'dd\n')], [1] * 5, f'{lang}: n, any other word, a line of spaces: a refusal, nothing is asked twice', what=f'refuse {lang}')
            rc, text = play(f, lang, '')
            c.eq((rc, silence in text), (1, True), f'{lang}: end of input is a silence: nothing is installed, the sentence says so', what=f'eof {lang}')
            rc, text = play(g, lang, '\n')
            c.eq((rc, question in text), (1, False), f'{lang}: no terminal (a pipe): an empty line is NEVER an Enter, nothing is asked, nothing is installed', what=f'pipe {lang}')
        rc, text = play(f, 'fr_FR.UTF-8', 'd\n\n')
        c.eq((rc, text.count('Commande lancée :'), text.count('Origine du paquet :'), text.count('[O/n]')), (0, 2, 2, 2), '« d » then Enter: the details, the question again, then the install, the details said again when it starts', what='d then enter')
        rc, text = play(f, 'fr_FR.UTF-8', 'd\nn\n')
        c.eq((rc, text.count('[O/n]'), 'Rien n’est installé' in text), (1, 2, True), '« d » then « n »: refused after the details', what='d then n')
        shutil.rmtree(f.parent, ignore_errors=True)
    # the manuals say it
    for p in ('docs/INSTALL.md', 'docs/MANUEL_ADMINISTRATEUR.md', 'docs/en/MANUEL_ADMINISTRATEUR.md', 'docs/de/MANUEL_ADMINISTRATEUR.md', 'docs/es/MANUEL_ADMINISTRATEUR.md'):
        t = (root / p).read_text(encoding='utf-8')
        c.ok('winget' in t and 'lancer.cmd' in t, p, f'{p} says the question before winget')

@case('K2413', 'The network guard of the bench (the ergonomist and Sécurisation G1–G6, 22 Dec 2026, after a first `sia_pages` that called `_open` by itself and sent real requests): tools/net_guard.py is THE single exit point, it RECORDS every real host it refuses (host only), and it never opens anything; proved in a child process by counter-test: the first form of `sia_pages` is refused with ZERO connection passed and the host recorded, the corrected form is clean when only `get` is simulated, a loopback connection still passes, and without cut() nothing is replaced',
      'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist, 22 Dec 2026: « une tentative de réseau réel rend le banc ROUGE, sans jamais rien partir »; Sécurisation G2 (the list is read after every case even if the caller swallowed the error), G3 (before DNS, loopback only), G5 (counter-test with zero connection) and N1–N4 (a copy, host only, once per host at most 64, production unchanged)')
def k2413(c):
    import subprocess
    prog = r"""
import json, socket, sys, threading, urllib.request
sys.path.insert(0, sys.argv[1])
orig = (socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex)
import net_guard, aero_fetch as AF
mode = sys.argv[2]
out = {}
if mode == 'plain':
    out['originals'] = [socket.getaddrinfo is orig[0], socket.socket.connect is orig[1], socket.socket.connect_ex is orig[2]]
    out['attempts'] = list(net_guard.attempts())
else:
    passed = []
    real_connect = socket.socket.connect
    def counting(self, address):
        passed.append(list(address[:2]) if isinstance(address, tuple) else [str(address)])
        return real_connect(self, address)
    socket.socket.connect = counting      # BELOW the guard: it counts only what the guard lets through
    srv = socket.socket(); srv.bind(('127.0.0.1', 0)); srv.listen(5)
    accepted = []
    def accept():
        try:
            while True:
                accepted.append(srv.accept()[0])
        except OSError:
            pass
    threading.Thread(target=accept, daemon=True).start()
    out['cut'] = net_guard.cut(())
    # the FIRST form of sia_pages: it opened the request by itself, beside get; the error is swallowed as the code did (OSError -> « réseau »)
    try:
        with AF._open(urllib.request.Request('https://www.sia.aviation-civile.gouv.fr/media/dvd/x?token=SECRET', headers=dict(AF.UA)), AF.TIMEOUT, ()) as r:
            r.read(1)
        out['first_error'] = None
    except OSError as e:
        out['first_error'] = type(e).__name__
    out['first'] = list(net_guard.attempts(clear=True))
    out['first_passed'] = passed[:]      # what the guard let through: only the CLOSED DOOR (loopback, port 9, where nothing listens), never an outside address
    # the corrected form: only get is simulated, nothing real is reached
    asked = []
    AF.get = lambda url, **k: (asked.append(url), b'<html>x</html>')[1]
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        AF.sia_pages(td, '2026-12-22')
    out['corrected'] = list(net_guard.attempts())
    out['corrected_asked'] = len(asked)
    # a loopback connection passes (the guard only closes)
    n0 = len(passed)
    cl = socket.create_connection(('127.0.0.1', srv.getsockname()[1]), 5)
    cl.close()
    for name in ('localhost', '127.0.0.1', '::1'):
        socket.getaddrinfo(name, 80)
    out['loopback_new'] = passed[n0:]
    out['listener_port'] = srv.getsockname()[1]
    out['loopback_attempts'] = list(net_guard.attempts())
    # a name given twice is noted once, a long name is cut, the list is a copy, a clear empties it
    for _ in range(3):
        try: socket.getaddrinfo('Example.ORG/path?q=1', 80)
        except OSError: pass
    got = net_guard.attempts(); got2 = list(got)
    out['once'] = got2
    out['copy'] = isinstance(got, tuple)
    net_guard.attempts(clear=True)
    out['cleared'] = list(net_guard.attempts())
    srv.close()
print(json.dumps(out))
"""
    def play(mode):
        r = subprocess.run([sys.executable, '-I', '-c', prog, str(c.root / 'tools'), mode], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, cwd=str(c.root))
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return {'error': (r.stderr or r.stdout)[-300:]}
    plain, cut = play('plain'), play('cut')
    c.eq(plain, {'originals': [True, True, True], 'attempts': []}, 'without cut() (production: only launch.py and launch_bare.py with --no-sim call it) the resolver and the connect are the originals and the list never moves', what='production')
    c.eq((cut.get('first_error'), cut.get('first'), [p for p in cut.get('first_passed', [1]) if p != ['127.0.0.1', 9]]), ('URLError', ['www.sia.aviation-civile.gouv.fr'], []), 'the first form of sia_pages is REFUSED, the host alone is recorded (never the path or the token) and NO connection passed the guard but the closed door (loopback port 9, nothing listens): nothing left the machine', what='first form')
    c.eq((cut.get('corrected'), cut.get('corrected_asked')), ([], 5), 'the corrected form, with only `get` simulated, reaches nothing: the list stays empty', what='corrected')
    c.eq((cut.get('loopback_new'), cut.get('loopback_attempts')), ([['127.0.0.1', cut.get('listener_port')]], []), 'the loopback is not closed (one connection passed, to the local listener; localhost, 127.0.0.1 and ::1 resolve) and nothing is recorded', what='loopback')
    c.eq((cut.get('once'), cut.get('copy'), cut.get('cleared')), (['example.org'], True, []), 'a name asked three times is recorded once, lower case, without path or query; the list is a tuple (a copy); clear empties it', what='record')


@case('K2414', 'No module of tools/ opens the network by itself outside the closed list admitted on 22 Dec 2026 (G6 of Sécurisation): a module that imports urllib.request, http.client, socket, ssl, ftplib, smtplib, http.server or socketserver and is not in the list is red; the list may only shrink',
      'K', static=True, tags=('launcher', 'security'),
      rule='Sécurisation G6, 22 Dec 2026: no new module of tools/ opens the network outside outbound.py and the closed list already admitted; every new exit goes through the single guard')
def k2414(c):
    admitted = {
        'aero_fetch', 'airnav_capture', 'build_aero_packs', 'build_aero_zones', 'build_airports_extract', 'build_fuel_poll_schumann', 'build_world_weather',
        'chart_cache', 'device_access', 'ead_probe', 'faa_nasr', 'framagit_release', 'launch', 'launch_bare', 'net_guard', 'net_hosts', 'net_relay', 'outbound',
        'pkg_fetch', 'proc_ead', 'proc_national', 'proc_roadmap', 'proc_sia', 'regen_jobs', 'route_matrix', 'save_textures', 'sim_position', 'source_atlas',
        'update_cities_geonames', 'vac_index', 'vatspy', 'vac_server', 'compile_core',
        'suite_stop_wait',      # the waiting page of a stop that finishes (26 Dec 2026, W1-W6 of Sécurisation): http.server and socket on 127.0.0.1 / ::1 only, a fixed page, never a request out
        'test_mission_objects_http'}      # the last one: a demo test that only talks to its own server on 127.0.0.1
    names = {'urllib.request', 'http.client', 'socket', 'ssl', 'ftplib', 'smtplib', 'http.server', 'socketserver'}
    found = {}
    for f in sorted((c.root / 'tools').rglob('*.py')):
        if any(part in ('__pycache__',) for part in f.parts):
            continue
        try:
            tree = ast.parse(f.read_text(encoding='utf-8'))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for n in ast.walk(tree):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ''] + [f'{n.module}.{a.name}' for a in n.names] if isinstance(n, ast.ImportFrom) else []
            if any(m in names for m in mods):
                found[f.stem] = str(f.relative_to(c.root)).replace('\\', '/')
    new = sorted(set(found) - admitted)
    c.eq(new, [], 'every module of tools/ that imports a network module is in the closed list: a new one goes through outbound.py (or its owner asks Sécurisation to admit it)', what='closed list')


# ---------------------------------------------------------------------------------------------------------------- the readers of the closed table touch no network (audit of the launcher, 23 Dec 2026)
_RN_NET = ('urllib.request', 'urllib.error', 'urllib.response', 'http', 'socket', 'ssl', 'ftplib', 'smtplib', 'socketserver', 'xmlrpc', 'requests', 'urllib3', 'telnetlib', 'imaplib', 'poplib', 'webbrowser', 'asyncio')
_RN_LOCAL = ('outbound', 'aero_fetch', 'airnav_capture', 'net_hosts', 'net_guard', 'net_relay', 'device_access', 'pkg_fetch', 'base_upload', 'data_sync')      # the modules of tools/ that open the network or hold its hosts: a reader of the table never takes one of them
_RN_NAMES = ('urlopen', 'build_opener', 'install_opener', 'urlretrieve', 'opener', 'create_connection', 'create_default_context', 'wrap_socket', 'HTTPConnection', 'HTTPSConnection', 'getaddrinfo', 'gethostbyname', 'SMTP', 'SMTP_SSL', 'FTP')
_RN_DYNAMIC = ('__import__', 'import_module', 'run_path', 'run_module', 'exec', 'eval')
# THE exemptions, by file AND function, a closed list that may only shrink (the case pins it below): the development entry of the Irish reader hands over to the capture module, which is NOT in the table, by a LATE import
# inside `main` and nowhere else; the loader of the table (`aip.readers.load`) is the one dynamic import, on a key of the closed table.
_RN_EXEMPT = {('airnav_eaip.py', 'main'): {'airnav_capture'}, ('aip/readers/__init__.py', 'load'): {'import_module'}}


def _rn_net(name):
    return any(name == m or name.startswith(m + '.') for m in _RN_NET) or name.split('.')[0] in _RN_LOCAL


def _rn_dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    return '.'.join([node.id] + parts[::-1]) if isinstance(node, ast.Name) and parts else None


def _rn_parents(tree):
    parent = {}
    for n in ast.walk(tree):
        for ch in ast.iter_child_nodes(n):
            parent[ch] = n
    return parent


def _rn_func(parent, n):
    """The name of the function that holds the node (the nearest one), or None at the level of the module."""
    while n in parent:
        n = parent[n]
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return n.name
    return None


def _rn_scan(root, over=None, exempt=None):
    """The files that the closed table of the readers loads (`tools/aip/reader_table.py`, read by `ast`, never imported) and every file of tools/ they import, late imports included, by `ast`: the problems found. `over`: { file: text } replaces or adds a source in memory (the red proof). `exempt`: { (file, function): the names allowed there }."""
    over, exempt = over or {}, _RN_EXEMPT if exempt is None else exempt
    tools = root / 'tools'

    def text(rel):
        return over[rel] if rel in over else (tools / rel).read_text(encoding='utf-8') if (tools / rel).is_file() else None

    def find(module):
        for rel in (module.replace('.', '/') + '.py', module.replace('.', '/') + '/__init__.py'):
            if text(rel) is not None:
                return rel
        return None
    table = ast.literal_eval(next(n.value for n in ast.parse(text('aip/reader_table.py')).body if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'TABLE' for t in n.targets)))
    todo, seen, problems = [(find(mod), mod) for mod, _ in table.values()], {}, []
    for rel, mod in todo:
        if rel is None:
            problems.append(f'{mod}: a module of the table is missing')
    while todo:
        rel, mod = todo.pop()
        if rel is None or rel in seen:
            continue
        seen[rel] = tree = ast.parse(text(rel))
        parent = _rn_parents(tree)

        def allowed(n, word):
            return word in exempt.get((rel, _rn_func(parent, n)), ())
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom) and not n.level and n.module:
                mods = [n.module] + [f'{n.module}.{a.name}' for a in n.names]
            else:
                mods = []
            for m in mods:
                if allowed(n, m.split('.')[0]):
                    continue
                if _rn_net(m):
                    problems.append(f'{rel}: imports {m}')
                elif find(m):
                    todo.append((find(m), m))
            if isinstance(n, (ast.Name, ast.Attribute)):
                dotted = _rn_dotted(n) if isinstance(n, ast.Attribute) else None
                name = n.id if isinstance(n, ast.Name) else n.attr
                if dotted and allowed(n, dotted.split('.')[0]) or allowed(n, name):
                    pass
                elif dotted and _rn_net(dotted):
                    problems.append(f'{rel}: names {dotted}')
                elif name in _RN_NAMES + _RN_DYNAMIC:
                    problems.append(f'{rel}: names {name}')
            if isinstance(n, ast.alias) and (n.asname or n.name) in _RN_NAMES + _RN_DYNAMIC and not allowed(n, n.name):
                problems.append(f'{rel}: takes {n.name}')
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r'(urllib\.request|http\.client|socket|ssl|outbound|aero_fetch)', n.value):
                problems.append(f'{rel}: writes the name {n.value} as a text')
    return sorted(set(problems)), sorted(seen), table


def _rn_handover(root, over=None):
    """The two conditions of the hand-over of the Irish reader, by `ast`: (1) `airnav_capture` is named in airnav_eaip.py by ONE late import inside `main` and nowhere else (never at the level of the module, never in another function); (2) no file of tools/ CALLS or takes `airnav_eaip.main` (`airnav_eaip.main`, an alias of the module, `from airnav_eaip import main` or `*`), and inside airnav_eaip.py `main()` is called only under `if __name__ == '__main__'`: it is reached by the command line alone. The unittest files of the author (tests/, outside tools/) that call it are outside this case."""
    over, problems = over or {}, []
    tools = root / 'tools'
    files = {p.relative_to(tools).as_posix(): p.read_text(encoding='utf-8') for p in tools.rglob('*.py') if '__pycache__' not in p.parts}
    files.update(over)
    tree = ast.parse(files['airnav_eaip.py'])
    parent = _rn_parents(tree)
    imports = 0
    for n in ast.walk(tree):
        named = (isinstance(n, ast.Import) and any(a.name.split('.')[0] == 'airnav_capture' for a in n.names)) or (isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[0] == 'airnav_capture') or (isinstance(n, ast.Name) and n.id == 'airnav_capture') or (isinstance(n, ast.Constant) and n.value == 'airnav_capture')
        if named and _rn_func(parent, n) != 'main':
            problems.append(f'airnav_eaip.py: names airnav_capture outside main (function {_rn_func(parent, n)})')
        imports += isinstance(n, (ast.Import, ast.ImportFrom)) and named
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'main':
            up, guarded = n, False
            while up in parent:
                up = parent[up]
                guarded = guarded or isinstance(up, ast.If) and ast.unparse(up.test) == "__name__ == '__main__'"
            if not guarded:
                problems.append('airnav_eaip.py: main() is called outside the `__main__` guard')
    if imports != 1:
        problems.append(f'airnav_eaip.py: {imports} imports of airnav_capture, one expected (inside main)')
    for rel, src in sorted(files.items()):
        if rel == 'airnav_eaip.py':
            continue
        try:
            t = ast.parse(src)
        except SyntaxError:
            continue
        names = set()
        for n in ast.walk(t):
            if isinstance(n, ast.Import):
                names |= {a.asname or a.name for a in n.names if a.name == 'airnav_eaip'}
            elif isinstance(n, ast.ImportFrom) and n.module == 'airnav_eaip' and any(a.name in ('main', '*') for a in n.names):
                problems.append(f'{rel}: takes main from airnav_eaip')
        problems += [f'{rel}: calls airnav_eaip.main' for n in ast.walk(t) if isinstance(n, ast.Attribute) and n.attr == 'main' and isinstance(n.value, ast.Name) and n.value.id in names]
    return sorted(set(problems))


@case('K2940', 'No module of the CLOSED table of the readers (`aip.reader_table.TABLE`, the modules that `aip.readers.load` can import) opens or names the network: by `ast`, late imports included, in the module and in every file of tools/ it imports, no urllib.request, http, socket, ssl, outbound, aero_fetch, opener or urlopen; the Irish reader (`airnav_eaip`) only reads the pages it is given and its development capture lives in `airnav_capture`, outside the table, reached by ONE late import inside `airnav_eaip.main`, which no code of tools/ calls; the two exemptions are pinned by file and function (a third, a second hand-over, another reader or another target is red); the taking of AirNav stays in `aero_fetch.airnav`, on its closed host table; red by simulation',
      'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist and BUGS (23 Dec 2026, audit of tools/launch.py), Sécurisation accepting the hand-over on three conditions: the readers of the table are readers only, nothing in them goes out; the exemption is one name and one function, `main` is reached by the command line alone, the loader is pinned by name; the network and its guard stay on the launcher side (aero_fetch behind outbound)')
def k2940(c):
    tools = c.root / 'tools'
    pinned = {('airnav_eaip.py', 'main'): {'airnav_capture'}, ('aip/readers/__init__.py', 'load'): {'import_module'}}
    pin_ok = lambda e: e == pinned  # noqa: E731
    c.ok(pin_ok(_RN_EXEMPT), _RN_EXEMPT, 'the exemptions are the two pinned ones, by file and function, and nothing else: a third, a second hand-over, another reader or another target changes this list and is red', what='pinned')
    problems, closure, table = _rn_scan(c.root)
    c.eq(problems, [], 'no module of the table, and no file of tools/ that one of them imports, opens or names the network (the two pinned exemptions excepted)', what='clean')
    c.ok(len(table) >= 25 and 'airnav_eaip.py' in closure and 'aip/readers/model.py' in closure and len(closure) > len(table), (len(table), len(closure)), 'the closed set read is the whole table (legacy and family modules) and what they import', what='complete')
    c.eq(_rn_handover(c.root), [], 'airnav_capture is named by ONE late import inside airnav_eaip.main and nowhere else; nothing in tools/ calls or takes airnav_eaip.main, and inside the reader it runs under the `__main__` guard only (the unittest files of the author, in tests/, that call it are outside this case)', what='hand-over')
    c.ok('airnav_capture' not in {m for m, _ in table.values()}, '', 'the capture module is NOT a module of the table: no identifier of a profile can load it', what='capture outside')
    capture = (tools / 'airnav_capture.py').read_text(encoding='utf-8') if (tools / 'airnav_capture.py').is_file() else ''
    c.ok('outbound.opener(' in capture and 'import outbound' in capture, '', 'the development capture reaches out through the one door of the launcher (outbound.opener), nowhere else', what='capture door')
    reader = (tools / 'airnav_eaip.py').read_text(encoding='utf-8')
    c.ok('urllib.request' not in reader and 'outbound' not in reader, '', 'the reader names no network module', what='reader')
    fn = next(n for n in ast.parse((tools / 'aero_fetch.py').read_text(encoding='utf-8')).body if isinstance(n, ast.FunctionDef) and n.name == 'airnav')
    asked = [ast.unparse(n.args[0]) for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'get']
    c.eq(sorted(asked), ['airnav_eaip.AIM', 'airnav_eaip.page_url(url, airnav_eaip.PAGES[0])', 'airnav_eaip.page_url(url, airnav_eaip.PAGES[1])', 'airnav_eaip.page_url(url, airnav_eaip.PAGES[2])'], 'the taking of AirNav asks the same four pages as before, through `get` of aero_fetch (the outbound guard), the addresses built by the reader from its own closed list', what='taking')
    spec = importlib.util.spec_from_file_location('net_hosts_k2940', tools / 'net_hosts.py')
    nh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nh)
    c.eq((nh.BASE_SOURCES.get('airnav'), 'www.airnav.ie' in nh.BASE_FETCH), (('www.airnav.ie',), True), 'the host of the taking is in the closed table of the launcher (net_hosts.BASE_SOURCES, and so BASE_FETCH)', what='host table')

    def add(k, v):
        return ((tools / k).read_text(encoding='utf-8') if (tools / k).is_file() else '') + v

    def red(why, needle, over, exempt=None):
        got = _rn_scan(c.root, {k: add(k, v) for k, v in over.items()}, exempt)[0]
        c.ok(any(needle in p for p in got), got[:4], f'RED: {why}', what=why[:40])

    def red_hand(why, needle, over):
        got = _rn_handover(c.root, {k: add(k, v) for k, v in over.items()})
        c.ok(any(needle in p for p in got), got[:4], f'RED: {why}', what=why[:40])
    red('an import of urllib.request in the Irish reader', 'airnav_eaip.py: imports urllib.request', {'airnav_eaip.py': '\nimport urllib.request\n'})
    red('a late import of outbound in a reader of the family', 'imports outbound', {'aip/readers/model.py': '\ndef _late():\n    import outbound\n'})
    red('a urlopen named in a legacy reader', 'names urlopen', {'lfv_eaip.py': '\ndef _x(u):\n    return urlopen(u)\n'})
    red('a network import in a file that a reader imports', 'imports http.client', {'eaip_annexe15.py': '\nimport http.client\n'})
    red('a `from urllib import request`', 'imports urllib.request', {'enav_enr.py': '\nfrom urllib import request\n'})
    red('the capture imported by another reader than the one named', 'imports airnav_capture', {'avians_eaip.py': '\ndef _y():\n    import airnav_capture\n'})
    red('the capture imported at the level of the module of the Irish reader', 'airnav_eaip.py: imports airnav_capture', {'airnav_eaip.py': '\nimport airnav_capture\n'})
    red('the capture imported in another function of the Irish reader', 'airnav_eaip.py: imports airnav_capture', {'airnav_eaip.py': '\ndef other():\n    import airnav_capture\n'})
    red('a dynamic import outside the loader', 'names import_module', {'aip/readers/__init__.py': '\ndef other(x):\n    import importlib\n    return importlib.import_module(x)\n'})
    red('the old reader, as it was (the capture inside the module)', 'airnav_eaip.py: imports outbound', {'airnav_eaip.py': '\ndef main():\n    import outbound\n    return outbound.opener(what="x")\n'}, {})
    red_hand('the capture imported at the level of the module', 'outside main', {'airnav_eaip.py': '\nimport airnav_capture\n'})
    red_hand('a second import of the capture inside the reader', 'imports of airnav_capture', {'airnav_eaip.py': '\ndef main2():\n    import airnav_capture\n'})
    red_hand('a module of the launcher calls airnav_eaip.main', 'launch.py: calls airnav_eaip.main', {'launch.py': '\nimport airnav_eaip\n\n\ndef _z():\n    airnav_eaip.main([])\n'})
    red_hand('a verb of regen calls it through an alias', 'regen/x.py: calls airnav_eaip.main', {'regen/x.py': 'import airnav_eaip as _a\n\n\ndef _z():\n    return _a.main\n'})
    red_hand('a module takes main from the reader', 'aero_fetch.py: takes main from airnav_eaip', {'aero_fetch.py': '\nfrom airnav_eaip import main\n'})
    red_hand('the reader calls its own main outside the command line', 'outside the `__main__` guard', {'airnav_eaip.py': '\nmain()\n'})
    for why, extra in (('a third exemption', {('lfv_eaip.py', 'x'): {'outbound'}}), ('a second hand-over (another reader)', {('avians_eaip.py', 'main'): {'airnav_capture'}}), ('another target of the hand-over', {('airnav_eaip.py', 'main'): {'airnav_capture', 'pkg_fetch'}}), ('the loader exempted by another function', {('aip/readers/__init__.py', 'other'): {'import_module'}})):
        c.ok(not pin_ok({**_RN_EXEMPT, **extra}), why, f'RED: {why}', what=why[:40])


@case('K2412', 'The taking of the five pages of the SIA eAIP of France (`aero_fetch.sia_pages`, the ergonomist 22 Dec 2026, the grid of Sécurisation): a CLOSED list of five names under the folder of the cycle, one request per page and one at a time, ALL OR NOTHING (any code, type, size, redirection or network failure stops the whole taking without a second try, nothing is put in place, the older cycle stays), the raw pages written in an exclusive temporary folder of data/local/ then put in place at once, the older cycles removed after, the sentence names the code only, no real network',
      'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist (22 Dec 2026): the five pages (ENR 3.2, ENR 4.4, GEN 2.1, GEN 0.1, the cover) and nothing else, derived from the cycle, stop on 403/404/429 without a loop, bounded pages, only invented pages in the cases; Sécurisation: closed form, exact host, https, no redirection followed, one request at a time and at most one per page, no retry, stop on 403/404/429/5xx, the launcher User-Agent, a ceiling per page and in total read by blocks, Content-Type checked, exclusive temporary then replacement under data/local/, the analysis never in the launcher, the codes alone in the Journal')
def k2412(c):
    import importlib
    import io
    import os
    import tempfile
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    AF = importlib.import_module('aero_fetch')
    LA = importlib.import_module('launch')
    base = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_29_OCT_2026/FRANCE/AIRAC-2026-10-29/'
    c.eq([AF.sia_page_url('2026-10-29', m) for m in AF.SIA_PAGES], [base + 'html/FR-cover-fr-FR.html', base + 'html/eAIP/FR-GEN-0.1-fr-FR.html', base + 'html/eAIP/FR-GEN-2.1-fr-FR.html', base + 'html/eAIP/FR-ENR-4.4-fr-FR.html', base + 'html/eAIP/FR-ENR-3.2-fr-FR.html'],
         'the five addresses are built from the cycle and the closed list: the exact host, https, the folder of the cycle', what='five addresses')
    refused = []
    for cycle, member in (('2026-10-29', 'html/../x.html'), ('2026-10-29', 'html/eAIP/FR-ENR-3.3-fr-FR.html'), ('2026-10-29', 'https://evil.example/x'), ('2026-13-29', AF.SIA_PAGES[0]), ('2026-10-2９', AF.SIA_PAGES[0]), ('x/../..', AF.SIA_PAGES[0]), ('2026-10-29/', AF.SIA_PAGES[0])):
        try:
            AF.sia_page_url(cycle, member)
        except ValueError:
            refused.append(True)
    c.eq(len(refused), 7, 'a name off the list (the ENR 3.3 included), a path, an address, a month 13, a non-ASCII digit, a cycle with a path: all refused', what='closed form')

    class Resp:
        def __init__(self, url, body, ctype='text/html; charset=utf-8', final=None):
            self.url, self.body, self.final, self.ctype, self.n = url, body, final or url, ctype, 0
            self.headers = self
        def get_content_type(self):
            return self.ctype.split(';')[0]
        def get(self, k, d=None):
            return str(len(self.body)) if k == 'Content-Length' else d
        def geturl(self):
            return self.final
        def read(self, n=-1):
            out = self.body[self.n:self.n + (n if n and n > 0 else len(self.body))]
            self.n += len(out)
            return out
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    real_open = AF._open

    def play(td, plan, today='2026-10-30'):
        """plan(i, url) → Resp or an exception; returns (files, errors, urls asked, agents)."""
        asked = []

        def fake(req, timeout, quiet):
            asked.append((req.full_url, dict(req.header_items())))
            r = plan(len(asked) - 1, req.full_url)
            if isinstance(r, BaseException):
                raise r
            return r
        AF._open = fake
        try:
            files, errors = AF.sia_pages(str(td), today)
        finally:
            AF._open = real_open
        return files, errors, [u for u, _ in asked], [h for _, h in asked]
    page = lambda i, u: Resp(u, f'<html>page {i}</html>'.encode())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = Path(td)
        keep = td / 'local' / 'sia-pages' / '2026-10-01'
        keep.mkdir(parents=True)
        (keep / 'FR-cover-fr-FR.html').write_bytes(b'older cycle')
        root = td / 'local' / 'sia-pages'
        # every failure stops the WHOLE taking at that page, with ONE request for it, nothing in place, the older cycle stays
        for code in (403, 404, 429, 500, 503):
            for stop in (0, 2, 4):
                files, errors, urls, _ = play(td, lambda i, u, code=code, stop=stop: urllib.error.HTTPError(u, code, '<img src=x onerror=alert(1)> secret', None, io.BytesIO(b'')) if i == stop else page(i, u))
                c.eq((files, len(urls), errors == [AF.SIA_PAGES_REFUSED.format(why=f'HTTP {code}')], sorted(os.listdir(root)), (keep / 'FR-cover-fr-FR.html').read_bytes()), ([], stop + 1, True, ['2026-10-01'], b'older cycle'),
                     f'HTTP {code} on page {stop + 1}: the taking stops there, one request for it, no second try, only the code is said, nothing left (no temporary), the older cycle stays', what=f'stop {code} {stop}')
        for why, plan in (('type', lambda i, u: Resp(u, b'%PDF-1.7', 'application/pdf') if i == 1 else page(i, u)), ('redirection', lambda i, u: Resp(u, b'x', final='https://www.sia.aviation-civile.gouv.fr/elsewhere.html') if i == 1 else page(i, u)),
                          ('taille', lambda i, u: Resp(u, b'x' * (AF.SIA_PAGE_BYTES + 1)) if i == 1 else page(i, u)), ('taille', lambda i, u: Resp(u, b'') if i == 1 else page(i, u)),
                          ('taille', lambda i, u: Resp(u, b'x' * (AF.SIA_PAGE_BYTES - 1)) if i in (0, 1, 2) else page(i, u)), ('réseau', lambda i, u: OSError('timed out <hostile>') if i == 3 else page(i, u))):
            files, errors, urls, _ = play(td, plan)
            c.eq((files, errors, sorted(os.listdir(root))), ([], [AF.SIA_PAGES_REFUSED.format(why=why)], ['2026-10-01']), f'« {why} » refuses the whole taking, in one word, nothing in place', what=f'refuse {why}')
        # the taking: five requests in the order of the list, the launcher User-Agent, the pages written raw, the older cycle removed
        files, errors, urls, heads = play(td, page)
        c.eq((errors, urls, [f['name'] for f in files], all(h.get('User-agent') == AF.UA['User-Agent'] for h in heads)),
             ([], [AF.sia_page_url('2026-10-29', m) for m in AF.SIA_PAGES], ['FR-cover-fr-FR.html', 'FR-GEN-0.1-fr-FR.html', 'FR-GEN-2.1-fr-FR.html', 'FR-ENR-4.4-fr-FR.html', 'FR-ENR-3.2-fr-FR.html'], True),
             'the five pages are asked once each, in the order of the list, with the launcher User-Agent', what='taking')
        final = root / '2026-10-29'
        c.eq((sorted(os.listdir(root)), sorted(os.listdir(final)), (final / 'FR-ENR-3.2-fr-FR.html').read_bytes()), (['2026-10-29'], sorted(f['name'] for f in files), b'<html>page 4</html>'),
             'the cycle folder is in place with the five raw pages, the older cycle and the temporary are gone', what='in place')
        # the cycle is taken: no request at all
        files2, errors2, urls2, _ = play(td, lambda i, u: AssertionError('no request is made'))
        c.eq((len(files2), errors2, urls2, all(f['unchanged'] for f in files2)), (5, [], [], True), 'the pages of the cycle are there: nothing is asked', what='unchanged')
        # an incomplete cycle (a page missing) is taken again, whole
        (final / 'FR-GEN-2.1-fr-FR.html').unlink()
        files3, errors3, urls3, _ = play(td, page)
        c.eq((errors3, len(urls3), len(os.listdir(final))), ([], 5, 5), 'a cycle with a page missing is taken again, the five pages', what='incomplete')
    # the path of the pages is never served; the other places
    c.ok(LA.hidden(['data', 'local', 'sia-pages', '2026-10-29', 'fr-enr-3.2-fr-fr.html']), '', 'data/local/ is never served: the raw pages are not reachable from a page or a device')
    src = (c.root / 'tools' / 'aero_fetch.py').read_text(encoding='utf-8')
    body = src[src.index('def sia_pages('):src.index('def enr51_pages(')]
    c.ok(len(re.findall(r'\bsia_pages\(', src)) == 2 and 'enr51_pages' in src and not re.search(r'\bThread\b|threading|retry|while |for _ in range|sleep', body) and body.count('_sia_page(') == 1,
         '', 'sia_pages is called from enr51_pages only (the Mettre à jour of the SIA), never in parallel, never retried, never in a loop of attempts')
    c.ok('sia_pages' not in (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8'), '', 'the launcher itself never takes them (not at start, not in the background, not by the automatic read)')


@case('K2415', 'The sites the screen names for « Mettre à jour » of France ARE the sites that base/update fetch:true can contact, the five SIA pages included (the ergonomist, 22 Dec 2026): every source of France is fetched with NO real network (each address and each name asked is only recorded and refused), and the hosts it tried equal the hosts of base/hosts; a host more on either side is red',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026: the sentence « seront téléchargées depuis {sites} » is derived from the table that drives the taking (net_hosts.BASE_SOURCES by base/hosts), never written by hand; a case proves it for France with the five pages of the SIA')
def k2415(c):
    import importlib
    import socket
    import tempfile
    import urllib.parse
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tools' / 'regen'))
    RJ = importlib.import_module('regen_jobs')
    if ('base', 'fetch') not in RJ.REGISTRY:
        RJ.load_verbs()
    fn, _ = RJ.REGISTRY[('base', 'fetch')]
    BS = types.SimpleNamespace(**fn.__globals__)
    AF = importlib.import_module('aero_fetch')
    tried = set()

    def host_of(x):
        return (urllib.parse.urlsplit(x).hostname if '//' in str(x) else str(x)) or ''

    class Refused(OSError):
        pass

    def deny_get(url, *a, **k):
        tried.add(host_of(url))
        raise Refused('no network (K2415)')

    def deny_open(req, *a, **k):
        tried.add(host_of(getattr(req, 'full_url', req)))
        raise Refused('no network (K2415)')

    def deny_name(host, *a, **k):
        if host not in (None, '', 'localhost', '127.0.0.1', '::1'):
            tried.add(str(host))
            raise Refused('no network (K2415)')
        return real_name(host, *a, **k)

    def deny_connect(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and str(address[0]) not in ('127.0.0.1', '::1', '0.0.0.0'):
            tried.add(str(address[0]))
            raise Refused('no network (K2415)')
        return real_connect(self, address)
    real_name, real_connect, saved = socket.getaddrinfo, socket.socket.connect, (AF.get, AF._open)
    AF.get, AF._open = deny_get, deny_open
    socket.getaddrinfo, socket.socket.connect = deny_name, deny_connect

    class Job:
        data = {}

        def cancelled(self):
            return False

        def log(self, *a):
            pass

        def step(self, *a, **k):
            pass
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            for s in BS.sources_of('fr'):
                if BS.SOURCES[s]['kind'] == 'download' and not BS.SOURCES[s]['personal']:
                    try:
                        BS._fetch_source(Job(), td, 'fr', s)
                    except Exception:
                        pass
    finally:
        AF.get, AF._open = saved
        socket.getaddrinfo, socket.socket.connect = real_name, real_connect
    from_job = types.SimpleNamespace(**RJ.REGISTRY[('base', 'hosts')][0].__globals__)
    said = from_job.hosts(None, {'zones': ['fr'], 'ead': False}, {'secrets': None})['zones']['fr']['hosts']
    c.eq((sorted(tried), 'www.sia.aviation-civile.gouv.fr' in said), (sorted(said), True), 'the hosts France tries on « Mettre à jour » (each recorded and refused, nothing sent) are exactly the sites base/hosts names, the SIA among them: a host more on one side is red', what='hosts')


@case('K2416', 'The five SIA pages of the routes are taken EVERY time « Mettre à jour » takes France, whatever the « personal » box (the user, 22 Dec 2026: the profile of the HTML routes has an empty licence, read for everyone): no argument and no box decide it any more, the five (and only the five, of the one host) are asked by « Mettre à jour » and by the direct call of the ENR 5.1 and 1.7',
      'K', static=True, tags=('launcher',),
      rule='the user, 22 Dec 2026 (to AeroDB): « licence vide, lues pour tous » : plus de condition sur la case, cinq requêtes dans tous les cas, hôte inchangé')
def k2416(c):
    import importlib
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tools' / 'regen'))
    RJ = importlib.import_module('regen_jobs')
    if ('base', 'fetch') not in RJ.REGISTRY:
        RJ.load_verbs()
    BS = types.SimpleNamespace(**RJ.REGISTRY[('base', 'fetch')][0].__globals__)
    AF = importlib.import_module('aero_fetch')
    names = [p.rsplit('/', 1)[-1] for p in AF.SIA_PAGES]
    asked = []
    saved = AF.get

    def get(url, *a, **k):
        asked.append(url.rsplit('/', 1)[-1])
        return b'<html></html>'

    class Job:
        data = {}

        def cancelled(self):
            return False

        def log(self, *a):
            pass

        def step(self, *a, **k):
            pass

    def pages_asked():
        got = sorted(n for n in asked if n in names)
        asked.clear()
        return got
    AF.get = get
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            AF.enr51_pages(td)
            direct = pages_asked()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # un autre dossier : les pages d'un cycle déjà posées ne se redemandent pas
            BS._fetch_source(Job(), td, 'fr', 'enr51')
            unticked = pages_asked()
    finally:
        AF.get = saved
    five = sorted(names)
    c.eq((direct, unticked), (five, five), 'the five pages are asked on every taking of France, with no argument to say otherwise: the direct call and « Mettre à jour » (base/fetch, source enr51)', what='box')


@case('K2411', 'The airways of the base are the UNION of the segments of the sources, never their concatenation (the ergonomist, 22 Dec 2026): by zone, the key is (name, UNORDERED pair of ends); the XML primary keeps the identity, the HTML adds the segments and attributes that are missing and a segment that only the HTML gives carries « en cours – à vérifier » (`verify`); a secondary (X-Plane, openAIP) adds nothing to a name that a primary gives; a different attribute on the same segment: the XML wins and the difference is COUNTED for the Journal; every segment keeps its source; a source never merges with itself',
      'K', static=True, tags=('aerodb', 'sia-base'),
      rule='the ergonomist, 22 Dec 2026 (the fusion of the airways): « aujourd\'hui les voies sont CONCATÉNÉES : elles sont en double dès que deux primaires en donnent »; the union by (name, unordered ends) per zone; XML primary keeps the identity; a secondary adds nothing to a name a primary gives; same segment, different attribute: the XML wins and the gap is counted in the Journal; every segment keeps its source, the HTML alone « en cours – à vérifier »')
def k2411(c):
    import json
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed to read shared/aero_sources.js', 'node found')
    script = r'''const vm = require('vm'), fs = require('fs');
const file = 'shared/aero_sources.js';
const w = {}; const ctx = { window: w, localStorage: { getItem: () => null, setItem() {} }, console }; ctx.self = w; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(file, 'utf8'), ctx);
const AS = w.AeroSources;
const P = id => ({ id, lat: 0, lon: 0 });
const seg = (route, a, b, extra = {}) => ({ route, a: P(a), b: P(b), lower: 0, upper: 19500, nm: 10, ...extra });
const part = (...s) => ({ airspaces: [], aero: { aerodromes: [], navaids: [], points: [], vrp: [], obstacles: [], airways: s } });
const run = (steps, zoneOf) => {
  const base = { airspaces: [] }, log = {};
  for (const [src, segs] of steps) AS.merge(base, part(...segs), { src, log, zoneOf });
  return { base, ws: base.aero.airways, log: log.airways || null };
};
const out = {};
// 1 two primaries, the same segments (one reversed) and an invented extra
let r = run([['sia', [seg('UL5', 'A', 'B'), seg('UL5', 'B', 'C')]], ['aixm5', [seg('UL5', 'B', 'A', { lower: 1000 }), seg('UL5', 'C', 'B'), seg('UL5', 'C', 'D')]]]);
out.two = { n: r.ws.length, srcs: r.ws.map(x => x.src + (x.also ? '+' + x.also.join('') : '')), lower: r.ws[0].lower, ids: r.ws[0].a.id + r.ws[0].b.id, log: r.log };
// 2 a secondary adds nothing to a name a primary gives, adds a name nobody gives
r = run([['sia', [seg('UL5', 'A', 'B')]], ['openaip', [seg('UL5', 'B', 'C'), seg('UX9', 'X', 'Y')]], ['xplane', [seg('UL5', 'C', 'D'), seg('UX9', 'Y', 'Z')]]]);
out.secondary = { names: r.ws.map(x => x.route + ':' + x.src), log: r.log };
// 3 a secondary read BEFORE a primary is dropped for that name
r = run([['xplane', [seg('UL5', 'A', 'B'), seg('UL6', 'M', 'N')]], ['sia', [seg('UL5', 'A', 'B', { upper: 24500 })]]]);
out.late = { names: r.ws.map(x => x.route + ':' + x.src).sort(), upper: r.ws.find(x => x.route === 'UL5')?.upper, log: r.log };
// 4 html alone is flagged, confirmed by the xml it is not; xml wins the attribute; html adds the absent segment
r = run([['sia', [seg('UL5', 'A', 'B')]], ['html', [seg('UL5', 'A', 'B', { upper: 999 }), seg('UL5', 'B', 'C'), seg('UL7', 'P', 'Q')]]]);
out.html = { rows: r.ws.map(x => `${x.route}${x.a.id}${x.b.id}:${x.src}:${x.upper}:${x.verify ? 'verify' : 'ok'}`), log: r.log };
// 5 twins of the SAME source stay; a source never merges with itself
r = run([['sia', [seg('UL5', 'A', 'B', { lower: 0, upper: 9500 }), seg('UL5', 'A', 'B', { lower: 9500, upper: 19500 })]]]);
out.twins = { n: r.ws.length };
// 6 the zone is part of the key
const zone = new Map(); const a1 = seg('UL5', 'A', 'B'), a2 = seg('UL5', 'A', 'B'); zone.set(a1, 'fr'); zone.set(a2, 'de');
r = run([['sia', [a1]], ['aixm5', [a2]]], x => zone.get(x));
out.zones = { n: r.ws.length };
// 7 no options: still works
const base = { airspaces: [] }; AS.merge(base, part(seg('UL5', 'A', 'B'))); AS.merge(base, part(seg('UL5', 'A', 'B')));
out.noOpts = { n: base.aero.airways.length };
console.log(JSON.stringify(out));
'''
    r = subprocess.run([node, '-e', script], cwd=str(c.root), capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout.strip() or '{}') if r.returncode == 0 else {'error': r.stderr[-400:]}
    c.eq(out.get('two'), {'n': 3, 'srcs': ['sia+aixm5', 'sia+aixm5', 'aixm5'], 'lower': 0, 'ids': 'AB', 'log': {'added': 3, 'conflicts': 1, 'same': 2}},
         'two primaries give the same segments (one of them reversed): 3 segments, not 5; the first read keeps the identity and the attribute (the difference is counted); each keeps its source', what='two primaries')
    c.eq(out.get('secondary'), {'names': ['UL5:sia', 'UX9:openaip', 'UX9:xplane'], 'log': {'added': 3, 'dropped': 2}},
         'a secondary adds nothing to a name a primary gives (UL5), and adds a name that nobody else gives (UX9)', what='secondary')
    c.eq(out.get('late'), {'names': ['UL5:sia', 'UL6:xplane'], 'upper': 24500, 'log': {'added': 3, 'dropped': 1}},
         'a secondary read BEFORE a primary is withdrawn for the name that the primary gives', what='late primary')
    c.eq(out.get('html'), {'rows': ['UL5AB:sia:19500:ok', 'UL5BC:html:19500:verify', 'UL7PQ:html:19500:verify'], 'log': {'added': 3, 'conflicts': 1, 'same': 1}},
         'the HTML adds the segments the XML lacks, flagged « en cours – à vérifier »; on a segment both give the XML wins and the difference is counted; the confirmed segment carries no flag', what='html')
    c.eq((out.get('twins'), out.get('zones'), out.get('noOpts')), ({'n': 2}, {'n': 2}, {'n': 2}), 'the slices of one route of ONE source stay both; the same name and ends in two zones stay both; with no option a part is read as the SIA, as before', what='twins, zones, no option')
    base = (c.root / 'shared' / 'sia_base.js').read_text(encoding='utf-8')
    c.ok("src: src.id" in base and 'zoneOf: x => ZONE_OF.get(x)' in base and 'airways: airwayLog.airways' in base and 'r.airways?.conflicts' in base and base.count('AS.merge(') == 1, '', 'the build gives the source, the zone and a log to the merge, and the Journal says the differences')


@case('K2352', 'The consumption recorder (Fuel Phase Monitor, FlyWithLua) that the suite ships is the PINNED file: its SHA-256 is a constant of tools/regen/stats.py (FPM), equal to the provenance file and to the bytes; the ergonomist\'s SHA-1 too; the columns that modules/stats/phases.js reads are all in the header the script writes; git keeps it byte for byte (-text); the archive lists it, does not forbid it, does not stamp it and carries the same bytes; the three texts that come from the aircraft are bounded, read as text and shown escaped',
      'K', static=True, tags=('launcher', 'delivery', 'security'),
      rule='the ergonomist (21 Dec 2026, through the relay): the script goes out as 0.4.0 byte for byte, the fingerprint does not move; Sécurisation (a), (h): the SHA-256 pinned IN CODE, equal to the provenance, the bytes read in the simulated archive; modules/stats reads aircraft_icao, aircraft_file and registration as text')
def k2352(c):
    import hashlib
    import subprocess
    stats = _verbs('stats')
    base = ROOT.joinpath(*stats.FPM_DIR)
    lua, prov = base / stats.FPM['name'], base / 'FuelPhaseMonitor.provenance.json'
    data = lua.read_bytes()
    meta = json.loads(prov.read_text(encoding='utf-8'))
    c.eq([hashlib.sha256(data).hexdigest(), len(data), meta['sha256'], meta['bytes'], meta['version'], meta['file']],
         [stats.FPM['sha256'], stats.FPM['bytes'], stats.FPM['sha256'], stats.FPM['bytes'], stats.FPM['version'], stats.FPM['name']], 'the bytes, the provenance file and the constant of the code say the same SHA-256, size, version and name', what='pinned')
    c.eq([hashlib.sha1(data).hexdigest(), meta['sha1']], ['a0519cf42e4dd4f436b82fbc1af7e9138159abd3'] * 2, 'the SHA-1 the ergonomist gave for the 0.4.0 file (it moves only with a new version, together with the constant)', what='sha1')
    c.ok(b'\r' not in data and re.search(rb'(?m)^local VERSION = "' + stats.FPM['version'].encode() + rb'"$', data) is not None, 'the file is LF only and declares the version of the constant', 'version')

    def header(text):
        """The columns the script writes, rebuilt from its own tables (METRIC_COLUMNS, ENGINE_COLUMNS and the literal lists), with no Lua run."""
        lit = lambda body: re.findall(r'"([a-z0-9_]+)"', body)  # noqa: E731
        first = lit(re.search(r'(?m)^local header = \{(.*)\}$', text).group(1))
        metrics = re.findall(r'\{"[a-z0-9]+", "([a-z0-9_]+)", \d(, true)?\}', text.split('local METRIC_COLUMNS = {', 1)[1].split('local ENGINE_COLUMNS', 1)[0])
        engines = re.findall(r'\{"[a-z0-9]+", "([a-z0-9_]+)", \d\}', text.split('local ENGINE_COLUMNS = {', 1)[1].split('local header', 1)[0])
        cols = list(first)
        for name, more in metrics:
            cols += ['mean_' + name] + ([f'{k}_{name}' for k in ('min', 'max', 'sd')] if more else [])
        tail = re.search(r'for _, name in ipairs\(\{([^}]*)\}\) do header', text).group(1)
        return cols + lit(tail) + engines + ['quality_flags', 'end_reason']
    need = ['schema_version', 'flight_id', 'phase', 'start_utc', 'end_utc', 'duration_sec', 'fuel_kg', 'fuel_coverage_pct', 'engine_count', 'aircraft_icao', 'aircraft_file', 'registration', 'quality_flags',
            'mean_fuel_flow_kg_h', 'mean_ias_kt', 'mean_pressure_altitude_ft', 'mean_vertical_speed_fpm', 'mean_engine_rpm', 'engine_fuel_flow_kg_h']
    reads = (ROOT / 'modules' / 'stats' / 'phases.js').read_text(encoding='utf-8')
    c.eq([x for x in need if x not in reads], [], 'every column of the closed list below is really read by modules/stats/phases.js (the list stays honest)', what='list is read')
    cols = header(data.decode('utf-8'))
    c.eq([[x for x in need if x not in cols], len(cols) == len(set(cols)), len(cols) > 60], [[], True, True], 'every column phases.js reads is in the header the script writes (rebuilt from its tables); none is written twice', what='columns')
    c.ok([x for x in need if x not in header(data.decode('utf-8').replace('"fuel_kg", ', ''))] == ['fuel_kg'], '', 'the check is not blind: a copy without « fuel_kg » is caught')
    attr = (ROOT / '.gitattributes').read_text(encoding='utf-8').replace('\r\n', '\n').split('\n')
    c.ok('simulators/xplane/flywithlua/*.lua -text' in attr, '', 'git keeps the script byte for byte (-text: no end-of-line conversion on any workstation)')
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import publish_dist as P
    import version_stamps
    rels = [f'{"/".join(stats.FPM_DIR)}/{stats.FPM["name"]}', f'{"/".join(stats.FPM_DIR)}/FuelPhaseMonitor.provenance.json']
    named = P.named_tools()
    c.eq([[P.listed(x, named) for x in rels], [P.forbidden(x) for x in rels], [version_stamps.stamped(str(ROOT / x)) for x in rels]], [[True, True], [False, False], [False, False]],
         'the archive lists both files, forbids neither and never stamps them (no `?v=` is written into the script)', what='archive lists')
    tree = {path: (mode, sha) for path, mode, sha in P.entries('HEAD')}
    if rels[0] in tree:      # the simulated archive: the bytes as build() reads them from the ref, compared to the pinned fingerprint (the case needs the files committed)
        packed = {x: P.trimmed(x, P.git('cat-file', 'blob', tree[x][1], binary=True)) for x in rels}
        c.eq([hashlib.sha256(packed[rels[0]]).hexdigest(), json.loads(packed[rels[1]])['sha256']], [stats.FPM['sha256']] * 2, 'the bytes the archive would carry are the pinned ones (the script and its provenance)', what='archive bytes')
        c.eq([x for x in P.check_package(packed, set(tree)) if any(r in x for r in rels)], [], 'the delivery check has no refusal about the two files', what='check_package')
    else:
        c.ok(subprocess.run(['git', '-C', str(ROOT), 'ls-files', '--error-unmatch', rels[0]], capture_output=True).returncode != 0, '', 'not committed yet: the archive reading is for the committed tree')
    # modules/stats reads the three texts that come from the aircraft as text: bounded, no control character, upper-cased; nothing of modules/stats writes HTML; the report shows them through esc()
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed to read modules/stats/phases.js', 'node found')
    hostile = '<img src=x onerror=alert(1)>'
    head = 'schema_version,flight_id,window,phase,aircraft_icao,aircraft_file,registration,start_utc,end_utc,duration_sec,fuel_kg,fuel_coverage_pct,engine_count'
    row = lambda ph: f'0.4,F1,1,{ph},"{hostile}\\u0001\\u0002",=cmd|x,"{hostile}",2026-12-21T10:00:00Z,2026-12-21T10:10:00Z,600,5,100,1'  # noqa: E731
    script = ('import * as P from "./modules/stats/phases.js"; const t = ' + json.dumps(head + '\n' + row('CRUISE') + '\n') + ';'
              ' const f = P.flights(P.parseWindows(t).rows); console.log(JSON.stringify(f.map(x => [x.registration, x.icao, typeof x.registration, typeof x.icao])));')
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    got = json.loads(r.stdout.strip() or '[]') if r.returncode == 0 else r.stderr[-300:]
    c.eq(got, [[hostile[:12].upper(), hostile[:8].upper(), 'string', 'string']], 'a hostile registration and aircraft type come out as BOUNDED plain strings (12 and 8 signs, upper-cased, no control character), never as markup', what='bounded text')
    stat_src = ''.join(p.read_text(encoding='utf-8') for p in (ROOT / 'modules' / 'stats').glob('*.js'))
    c.eq([re.findall(r'innerHTML|insertAdjacentHTML|outerHTML|document\.write|\beval\(|new Function\(', stat_src), re.findall(r'aircraft_file', stat_src) and 'aircraft_file' in stat_src], [[], True],
         'modules/stats writes no HTML and evaluates nothing; `aircraft_file` only joins the key of a flight, it is never shown', what='no HTML in modules/stats')
    shown = (ROOT / 'modules' / 'report' / 'module.js').read_text(encoding='utf-8')
    line = next(x for x in shown.split('\n') if 'data-measflights' in x)
    c.ok('esc([f.registration,' in line and 'f.registration' not in line.replace('esc([f.registration,', ''), '', 'the report shows the registration only through esc()')


@case('K2353', 'stats/monitor, on an invented X-Plane folder: `status` says the closed states, `install` places the pinned script (an exclusive temporary, read back, then replaced) and never creates a folder; a source touched by one byte, a link or junction at any level, a different file without `replace`, an `.old` of another content and a refused replacement write NOTHING; `replace` keeps the old file as `.old` and gives it back when the replacement fails; an identical target is `already` and nothing is renamed; the answers and the journal hold closed codes only, never a path',
      'K', static=True, tags=('launcher', 'security'),
      rule='Sécurisation (21 Dec 2026) conditions (b) to (f), (i): the path from data/local/xplane.json alone, no link or junction at any level, no folder created, the temporary exclusive and read back, `replace` the only way to overwrite, closed codes without path; the five tests of (i)')
def k2353(c):
    import hashlib
    import socket
    import subprocess
    from unittest.mock import patch
    stats = _verbs('stats')
    import xplane_net
    pinned = ROOT.joinpath(*stats.FPM_DIR, stats.FPM['name']).read_bytes()
    sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
    CODES = {'no-folder', 'missing', 'not-xplane', 'unreadable', 'link', 'no-flywithlua', 'no-scripts', 'different', 'source-changed', 'write-failed'}
    KEYS = {'ok', 'reason', 'state', 'rootLink', 'version', 'script', 'folder', 'xplane', 'flywithlua', 'scripts'}

    class Job:
        lines = []

        def log(self, t):
            Job.lines.append(t)

        def step(self, *a):
            pass

        def cancelled(self):
            return False

    def tree(top):
        return sorted(str(q.relative_to(top)) for q in Path(top).rglob('*'))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, patch.object(socket.socket, 'connect', side_effect=AssertionError('no network')), \
            patch.object(subprocess, 'Popen', side_effect=AssertionError('no process')):
        top = Path(td)
        data, xp = top / 'data', top / 'X-Plane 12'
        scripts = xp / 'Resources' / 'plugins' / 'FlyWithLua' / 'Scripts'
        (data / 'local').mkdir(parents=True)

        def point(path):
            (data / 'local' / 'xplane.json').write_text(json.dumps({'path': str(path)}), encoding='utf-8')

        def ask(**a):
            r = stats.monitor(Job(), stats.check_monitor(a), {'data': str(data)})
            leaked = [v for v in r.values() if isinstance(v, str) and (td in v or str(ROOT) in v)]
            c.eq([set(r) <= KEYS, leaked, r.get('reason', 'ok') in CODES | {'ok'}], [True, [], True], f'the answer holds closed keys and codes only, no path ({a})', what='closed answer')
            return r
        st = lambda: {k: v for k, v in ask(action='status').items() if k not in ('ok', 'version')}  # noqa: E731
        want = lambda **k: {'folder': 'set', 'xplane': 'ok', 'flywithlua': 'present', 'scripts': 'present', 'script': 'absent', **k}  # noqa: E731
        c.eq(st(), {'script': 'absent', 'folder': 'unset', 'xplane': 'missing', 'flywithlua': 'absent', 'scripts': 'absent'}, 'no folder set: the states are « unset » and nothing else', what='unset')
        c.eq(ask(action='install'), {'ok': False, 'reason': 'no-folder'}, 'install with no folder set is refused by code', what='no folder')
        point(xp)
        c.eq([st()['xplane'], ask(action='install')['reason']], ['missing', 'missing'], 'a path that does not exist', what='missing')
        xp.mkdir()
        c.eq([st()['xplane'], ask(action='install')['reason']], ['not-xplane', 'not-xplane'], 'a folder that is not X-Plane (none of Output, Custom Data, Resources)', what='not xplane')
        (xp / 'Resources').mkdir()
        before = tree(top)
        c.eq([st()['flywithlua'], ask(action='install')['reason'], tree(top) == before], ['absent', 'no-flywithlua', True], 'no FlyWithLua: refused, NO folder is created', what='no flywithlua')
        (xp / 'Resources' / 'plugins' / 'FlyWithLua').mkdir(parents=True)
        before = tree(top)
        c.eq([st()['scripts'], ask(action='install')['reason'], tree(top) == before], ['absent', 'no-scripts', True], 'no Scripts folder: refused, none is created', what='no scripts')
        scripts.mkdir()
        c.eq(st(), want(), 'ready: the script is absent', what='ready')
        got = ask(action='install')
        left = sorted(q.name for q in scripts.iterdir())
        c.eq([got, (scripts / 'FuelPhaseMonitor.lua').read_bytes() == pinned, left, st()['script']], [{'ok': True, 'state': 'installed'}, True, ['FuelPhaseMonitor.lua'], 'same'], 'installed: the pinned bytes, no temporary left, the state is « same »', what='installed')
        c.eq([ask(action='install'), ask(action='install', replace=True), sorted(q.name for q in scripts.iterdir())], [{'ok': True, 'state': 'already'}] * 2 + [['FuelPhaseMonitor.lua']],
             'an identical target is « already », with or without `replace`, and nothing is renamed or written (test 5)', what='already')
        mine = b'-- the pilot changed this file\n'
        (scripts / 'FuelPhaseMonitor.lua').write_bytes(mine)
        keep = scripts / f'FuelPhaseMonitor-{sha(mine)[:8]}.lua.old'
        c.eq([st()['script'], ask(action='install'), (scripts / 'FuelPhaseMonitor.lua').read_bytes() == mine, sorted(q.name for q in scripts.iterdir())], ['different', {'ok': False, 'reason': 'different'}, True, ['FuelPhaseMonitor.lua']],
             'a different file without `replace`: refused, untouched', what='different')
        keep.write_bytes(b'someone else')      # test 3: an `.old` of that name that is NOT the old file
        c.eq([ask(action='install', replace=True), (scripts / 'FuelPhaseMonitor.lua').read_bytes() == mine, keep.read_bytes(), sorted(q.name for q in scripts.iterdir())],
             [{'ok': False, 'reason': 'different'}, True, b'someone else', [keep.name, 'FuelPhaseMonitor.lua']], 'an `.old` already there with ANOTHER content: refused, nothing overwritten, no temporary left', what='old taken')
        keep.write_bytes(mine)      # the same content: it is already kept, we go on
        c.eq([ask(action='install', replace=True), (scripts / 'FuelPhaseMonitor.lua').read_bytes() == pinned, keep.read_bytes() == mine, sorted(q.name for q in scripts.iterdir())],
             [{'ok': True, 'state': 'replaced'}, True, True, [keep.name, 'FuelPhaseMonitor.lua']], 'an `.old` of the SAME content is kept as it is and the replacement goes on', what='old same')
        keep.unlink()
        (scripts / 'FuelPhaseMonitor.lua').write_bytes(mine)
        c.eq([ask(action='install', replace=True), keep.read_bytes() == mine, (scripts / 'FuelPhaseMonitor.lua').read_bytes() == pinned], [{'ok': True, 'state': 'replaced'}, True, True], '`replace`: the old file is kept as `.old` named by 8 hex of its SHA-256', what='replaced')
        # test 2: a target that cannot be replaced (held open by the simulator): clean failure, the old file back in place, no `.old`, no temporary
        keep.unlink()
        (scripts / 'FuelPhaseMonitor.lua').write_bytes(mine)
        with patch.object(stats.os, 'replace', side_effect=PermissionError('held open ' + td)):
            r = ask(action='install', replace=True)
        c.eq([r, (scripts / 'FuelPhaseMonitor.lua').read_bytes() == mine, sorted(q.name for q in scripts.iterdir())], [{'ok': False, 'reason': 'write-failed'}, True, ['FuelPhaseMonitor.lua']],
             'a target held open: `write-failed`, no system message, the old file stays in place, nothing is left beside it (test 2)', what='held open')
        (scripts / 'FuelPhaseMonitor.lua').unlink()
        with patch.object(stats.os, 'replace', side_effect=PermissionError('x')):
            c.eq([ask(action='install'), sorted(q.name for q in scripts.iterdir())], [{'ok': False, 'reason': 'write-failed'}, []], 'a first install that fails leaves no temporary', what='first fails')
        # test 1: a source touched by one byte, or a provenance that disagrees: refused, nothing written
        fake = top / 'suite'
        shutil.copytree(ROOT / 'simulators', fake / 'simulators')
        (fake / 'tools').mkdir()
        lua = fake.joinpath(*stats.FPM_DIR, stats.FPM['name'])
        lua.write_bytes(pinned[:-1] + bytes([pinned[-1] ^ 1]))
        before = tree(top)
        with patch.object(stats, 'TOOLS', str(fake / 'tools')):
            r1 = ask(action='install')
        c.eq([r1, tree(top) == before], [{'ok': False, 'reason': 'source-changed'}, True], 'a source changed by ONE byte is refused (`source-changed`), nothing is written (test 1)', what='source touched')
        lua.write_bytes(pinned)
        prov = fake.joinpath(*stats.FPM_DIR, stats.FPM_PROVENANCE)
        prov.write_text(prov.read_text(encoding='utf-8').replace(stats.FPM['sha256'], '0' * 64), encoding='utf-8')
        with patch.object(stats, 'TOOLS', str(fake / 'tools')):
            r2 = ask(action='install')
        c.eq([r2, tree(top) == before], [{'ok': False, 'reason': 'source-changed'}, True], 'a provenance file that disagrees with the pinned constant is refused too', what='provenance')
        with patch.object(stats, 'TOOLS', str(fake / 'tools')):
            lua.write_bytes(pinned)
            prov.write_bytes(ROOT.joinpath(*stats.FPM_DIR, stats.FPM_PROVENANCE).read_bytes())
            c.eq(ask(action='install'), {'ok': True, 'state': 'installed'}, 'the same suite copy with the right bytes installs', what='control')
        (scripts / 'FuelPhaseMonitor.lua').unlink()
        # test 4: a Scripts folder that is a junction or a link (a real one where this system allows it, and a reparse point read through lstat everywhere)
        outside = top / 'elsewhere'
        outside.mkdir()
        scripts.rmdir()
        made = False
        if sys.platform != 'win32':      # a real symlink where the system allows it; on Windows a junction is told by the reparse point that lstat reports (no symlink right needed: WinError 1314)
            try:
                os.symlink(outside, scripts)
                made = True
            except OSError:
                made = False
        if not made:
            scripts.mkdir()
        real_lstat = os.lstat

        def lstat(path, *a, **k):
            r = real_lstat(path, *a, **k)
            if os.path.normcase(str(path)) == os.path.normcase(str(scripts)) and not made:      # the reparse point of a junction (Windows), told by the same lstat the code reads
                return types.SimpleNamespace(st_mode=r.st_mode, st_size=0, st_file_attributes=0x400)
            return r
        with patch.object(stats.os, 'lstat', lstat):
            c.eq([st()['scripts'], ask(action='install'), sorted(q.name for q in outside.iterdir())], ['link', {'ok': False, 'reason': 'link'}, []], 'a Scripts folder that is a link or a junction is refused, and nothing is written behind it (test 4)', what='junction')
        if made:
            scripts.unlink()
            scripts.mkdir()
        # the root itself may be a junction: the work goes on its real path and the answer says it
        with patch.object(xplane_net, 'path_problem', lambda p: 'link'):
            r = ask(action='install')
            c.eq([r, st()['rootLink'], (scripts / 'FuelPhaseMonitor.lua').read_bytes() == pinned], [{'ok': True, 'state': 'installed', 'rootLink': True}, True, True], 'a root that is a link is worked on by its real path, and said (`rootLink`)', what='root link')
        c.eq([Job.lines and all(re.fullmatch(r'monitor: [a-z-]+', x) for x in Job.lines), [x for x in Job.lines if td in x]], [True, []], 'the journal holds closed codes only, never a path', what='journal')
    c.eq([stats.check_monitor(a) for a in ({'action': 'status'}, {'action': 'install'}, {'action': 'install', 'replace': True})], [{'action': 'status'}, {'action': 'install'}, {'action': 'install', 'replace': True}], 'the closed arguments', what='args')
    c.eq([stats.check_monitor(a) for a in ({}, {'action': 'x'}, {'action': 'status', 'replace': True}, {'action': 'install', 'replace': 1}, {'action': 'install', 'path': 'C:/x'}, 'install', None)], [None] * 7,
         'anything else is refused at the check (400): another action, `replace` on a status or not a boolean, a path given by the page', what='refused args')
    import regen_jobs
    failed = [] if ('stats', 'monitor') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [] and ('stats', 'monitor') in regen_jobs.REGISTRY, str(failed), 'the launcher loads the verb')
    c.ok(('stats', 'monitor') not in regen_jobs.READ_ONLY and ('stats', 'monitor') not in regen_jobs.PARALLEL, 'it writes a file: an ordinary job, one at a time', 'not a read')


@case('K2356', 'Données › X-Plane card, the consumption recorder block (modules/data/monitor.js): each state of the closed status says its own sentence and shows or greys its button, without a path; every text is in four languages; only a REAL click acts; the page sends `{ action: install, replace? }` and nothing else; a refusal is the closed sentence of its code (never the launcher\'s text); nothing is read at level 1',
      'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist (21 Dec 2026, through the relay): the states 1 to 5 and their words, « un état bon se tait » (no sentence for a good state, none about a junction root); Sécurisation: the replace button names the file and comes from an isTrusted click, no path in any sentence')
def k2356(c):
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
const M = await import('./modules/data/monitor.js');
const { TXM } = await import('./modules/data/monitor_texts.js');
const calls = [], notes = [];
let answer = null;
const mkS = (level, st) => ({
  ctx: { launcher: { job: async (route, body) => { calls.push(body.args); return body.args.action === 'status' ? { state: 'done', result: { ok: true, version: '0.4.0', ...st } } : answer; } },
    level, lang: () => 'fr', t: (row, v) => (Array.isArray(row) ? row[0] : String(row)).replace(/\{(\w+)\}/g, (_, k) => v?.[k] ?? ''), notify: (t, k) => notes.push([t, k]) },
  known: ['stats/monitor'], xp: { data: { configured: true }, build: { state: 'idle' } }, pub: {}, lane: null
});
const GOOD = { folder: 'set', xplane: 'ok', flywithlua: 'present', scripts: 'present', script: 'absent' };
const out = {};
// 1. the states
const states = {
  unset: { folder: 'unset', xplane: 'missing', flywithlua: 'absent', scripts: 'absent', script: 'absent' },
  badFolder: { ...GOOD, xplane: 'not-xplane' }, link: { ...GOOD, scripts: 'link' }, noFwl: { ...GOOD, flywithlua: 'absent', scripts: 'absent' },
  noScripts: { ...GOOD, scripts: 'absent' }, absent: GOOD, same: { ...GOOD, script: 'same' }, different: { ...GOOD, script: 'different' }, unreadable: { ...GOOD, script: 'unreadable' }
};
out.states = {};
for (const [name, st] of Object.entries(states)) {
  ST.setState(mkS(2, st));
  await M.wantMonitor();
  const html = M.monitorHtml(false);
  out.states[name] = { view: /data-mon-state="(\w+)"/.exec(html)?.[1], buttons: [...html.matchAll(/<button[^>]*data-act="(monitor-[a-z]+)"([^>]*)>/g)].map(m => [m[1], / disabled/.test(m[2])]),
    leak: /[{}\\]|[A-Za-z]:[\\/]|xxxxxxxx|FlyWithLua est là|trois étapes/i.test(html.replace(/xplane|flywithlua|simulators\/xplane\/flywithlua/gi, '')) };
}
// 2. every text is in four languages
const leaves = (o, path = '') => Array.isArray(o) && typeof o[0] === 'string' ? [[path, o]] : Object.entries(o).flatMap(([k, v]) => leaves(v, path + '/' + k));
out.langs = leaves(TXM).filter(([, a]) => a.length !== 4 || a.some(x => typeof x !== 'string' || x.length < 2)).map(([p]) => p);
out.reasons = Object.keys(TXM.reason).sort();
// 3. level 1: nothing read, nothing drawn
calls.length = 0;
ST.setState(mkS(1, GOOD));
await M.wantMonitor();
out.level1 = [calls.length, M.monitorHtml(false)];
// 4. the gestures
ST.setState(mkS(2, GOOD)); await M.wantMonitor(); calls.length = 0;
await M.monitorGesture('monitor-install', false);
out.untrusted = calls.length;
answer = { state: 'done', result: { ok: true, state: 'installed' } };
await M.monitorGesture('monitor-install', true);
out.install = calls.filter(a => a.action === 'install');
out.afterStatus = calls.at(-1).action;
out.result = ST.S.mon.result;
calls.length = 0;
answer = { state: 'done', result: { ok: false, reason: 'write-failed' } };
await M.monitorGesture('monitor-replace', true);
out.replace = calls.filter(a => a.action === 'install');
out.noteWrite = notes.at(-1);
answer = { state: 'done', result: { ok: false, reason: 'C:\\Users\\x\\secret <b>' } };
await M.monitorGesture('monitor-install', true);
out.noteUnknown = notes.at(-1);
answer = null;
await M.monitorGesture('monitor-install', true);
out.noteNull = notes.at(-1);
// 5. an untrusted answer
ST.setState({ ...mkS(2, { ...GOOD, script: '<img src=x>', flywithlua: 'weird', version: '1.2.3<script>' }) });
await M.wantMonitor();
out.hostile = M.monitorHtml(false).includes('<img') || M.monitorHtml(false).includes('<script');
out.exp = { write: TXM.reason['write-failed'][0], failed: TXM.reason.failed[0] };
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=90)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-600:], 'the block runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    st = out['states']
    c.eq({k: (v['view'], v['buttons'], v['leak']) for k, v in st.items()},
         {'unset': ('unset', [['monitor-install', True]], False), 'badFolder': ('badFolder', [['monitor-install', True]], False), 'link': ('link', [['monitor-install', True]], False),
          'noFwl': ('noFwl', [['monitor-install', True]], False), 'noScripts': ('noScripts', [['monitor-install', True]], False), 'absent': ('absent', [['monitor-install', False]], False),
          'same': ('same', [], False), 'different': ('different', [['monitor-replace', False], ['monitor-keep', False]], False), 'unreadable': ('unreadable', [], False)},
         'each state of the status draws its own block: the install button is greyed unless the script is absent and the folder ready, « same » has NO button, « different » offers « Remplacer » (naming the file) and « Laisser tel quel », no path, no « xxxxxxxx », no word for a good state', what='states')
    c.eq([out['langs'], out['reasons']], [[], sorted(['no-folder', 'missing', 'not-xplane', 'unreadable', 'link', 'no-flywithlua', 'no-scripts', 'different', 'source-changed', 'write-failed', 'failed'])],
         'every text is [fr, en, de, es] and the reasons are exactly the closed codes of the verb (plus « failed »)', what='four languages')
    c.eq(out['level1'], [0, ''], 'at level 1 nothing is read and nothing is drawn (the chapter is at level 2)', what='level 1')
    c.eq([out['untrusted'], out['install'], out['afterStatus'], out['result'], out['replace']], [0, [{'action': 'install'}], 'status', 'installed', [{'action': 'install', 'replace': True}]],
         'a click that is not a real one does nothing; the page sends `{ action: install }` or `{ action: install, replace: true }` and nothing else, then reads the status again', what='gestures')
    c.eq([out['noteWrite'], out['noteUnknown'], out['noteNull'], out['hostile']],
         [[out['exp']['write'], 'err'], [out['exp']['failed'], 'err'], [out['exp']['failed'], 'err'], False],
         'a refusal is the closed sentence of its code (« fermez X-Plane » for a write failure); an unknown code or no answer is « failed », never the launcher\'s text; an answer with values off the lists draws no markup', what='refusals')
    src = (ROOT / 'modules' / 'data' / 'monitor.js').read_text(encoding='utf-8')
    c.eq([re.findall(r'\bpath\b|xplane\.json|innerHTML', src.split('\n', 5)[5])], [[]], 'monitor.js never handles a path and writes no innerHTML', what='no path')


@case('K2417', 'P4 (decision B of the ergonomist, 22 Dec 2026): the SIA list of heliports, a document of FIXED address, is taken ONE request, no retry, nothing real asked (the opener is a stand-in): the good document is written where the verb looks for it; a 403, a 404 or a 429 stops at once, a redirection, a wrong type, a wrong beginning or a size over the cap writes NOTHING; the list is asked with a condition (304 keeps the file); the addresses of the two RAD archives stay on the EUROCONTROL network site (their taking is K2620 to K2622: one archive per call, a memory of the cycle)',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026 (decisions_hotes.md, common conditions 3-6): an address held by the catalogue, a stop on 403/404/429 with no loop and no disguise, a bounded size, a document read as untrusted input, nothing real in a case')
def k2417(c):
    import os
    import email.message
    import importlib
    import tempfile
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    AF = importlib.import_module('aero_fetch')
    script = {}      # address -> a list of outcomes, the first is used then dropped: ('ok', body, type) | ('redirect', body, type) | ('http', code) | ('big',)
    asked = []

    class Resp:
        def __init__(self, url, body, ctype, final=None, length=None):
            self.url, self.body, self.final = url, body, final or url
            self.headers = email.message.Message()
            self.headers['Content-Type'] = ctype
            if length is not None:
                self.headers['Content-Length'] = str(length)
            self.at = 0

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def geturl(self):
            return self.final

        def read(self, n=-1):
            part = self.body[self.at:self.at + (n if n and n > 0 else len(self.body))]
            self.at += len(part)
            return part

    def opener(req, timeout, quiet):
        url = req.full_url
        asked.append((url, req.get_header('If-modified-since') is not None))
        out = script[url].pop(0) if script.get(url) else ('http', 404)
        if out[0] == 'http':
            raise urllib.error.HTTPError(url, out[1], 'stand-in', None, None)
        if out[0] == 'cond':
            if req.get_header('If-modified-since') is not None:
                raise urllib.error.HTTPError(url, 304, 'stand-in', None, None)
            return Resp(url, out[1], out[2])
        if out[0] == 'redirect':
            return Resp(url, out[1], out[2], final=url + '?elsewhere')
        if out[0] == 'big':
            return Resp(url, b'x', 'application/pdf', length=10 ** 9)
        return Resp(url, out[1], out[2])

    def tried():
        got = [a for a, _ in asked]
        asked.clear()
        return got
    H, (R1, R2) = AF.HELISTATIONS_URL, AF.RAD_URLS
    pdf = b'%PDF-1.7 stand-in'
    saved = AF._open
    AF._open = opener
    seen = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            def held(rel):
                f = os.path.join(td, *rel.split('/'))
                return open(f, 'rb').read() if os.path.isfile(f) else None
            script[H] = [('cond', pdf, 'application/pdf'), ('cond', pdf, 'application/pdf')]
            files, errs = AF.helistations_list(td)
            seen['b_good'] = (len(files), errs, held(AF.HELISTATIONS_REL) == pdf, tried())
            files, errs = AF.helistations_list(td)
            seen['b_304'] = (files[0]['unchanged'] if files else None, errs, held(AF.HELISTATIONS_REL) == pdf, len(tried()))
        for what, out in (('b_404', ('http', 404)), ('b_403', ('http', 403)), ('b_429', ('http', 429)), ('b_redirect', ('redirect', pdf, 'application/pdf')),
                          ('b_type', ('ok', pdf, 'text/html')), ('b_magic', ('ok', b'<html>not a pdf', 'application/pdf')), ('b_big', ('big',))):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                script[H] = [out]
                files, errs = AF.helistations_list(td)
                f = os.path.join(td, *AF.HELISTATIONS_REL.split('/'))
                seen[what] = (files, len(errs), os.path.exists(f), len(tried()))
    finally:
        AF._open = saved
    sia, nm = 'https://www.sia.aviation-civile.gouv.fr/', 'https://www.nm.eurocontrol.int/'
    want = {
        'b_good': (1, [], True, [H]), 'b_304': (True, [], True, 1),
        'b_404': ([], 1, False, 1), 'b_403': ([], 1, False, 1), 'b_429': ([], 1, False, 1), 'b_redirect': ([], 1, False, 1), 'b_type': ([], 1, False, 1), 'b_magic': ([], 1, False, 1), 'b_big': ([], 1, False, 1),
    }
    c.eq(seen, want, 'one request, a stop on 403/404/429, nothing written for a redirection, a wrong type, a wrong beginning or a size over the cap, a condition on the list', what='documents')
    c.ok(HostsOnly(H, R1, R2, sia, nm), 'hosts', 'the heliport list is on the SIA and the two archives on the EUROCONTROL network site, each under the path of its decision')


def HostsOnly(h, r1, r2, sia, nm):
    return h.startswith(sia + 'media/news/file/') and r1.startswith(nm + 'RAD/assets/AIRAC-RAD_DATA/') and r2.startswith(nm + 'RAD/assets/AIRAC-RAD_DATA/') and r1.endswith('.zip') and r2.endswith('.zip') and '?' not in r1 + r2 + h


@case('K2418', 'P4: the address of the heliport list that the launcher takes is the address that the catalogue of AeroDB holds (frame/aerodb/catalogue.js, source sia_helistations): ONE address, written twice (Python and JavaScript) is proved equal, so that a change of one without the other is red',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026 (decisions_hotes.md, common condition 3): « adresse tenue par le catalogue ou dérivée du cycle, jamais venue de la page »')
def k2418(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    AF = importlib.import_module('aero_fetch')
    text = (c.root / 'frame' / 'aerodb' / 'catalogue.js').read_text(encoding='utf-8')
    block = text[text.index("id: 'sia_helistations'"):]
    block = block[:block.index("status: 'used'")]
    held = sorted(set(re.findall(r"(?:link|url):\s*'(https://[^']+\.pdf)'", block)))
    c.eq(held, [AF.HELISTATIONS_URL], 'the address that the launcher takes is the only address of the document in the catalogue of AeroDB (its link, its page and its url are the same)', what='address')


@case('K2419', 'P4 (B, the ergonomist and Sécurisation, 22–23 Dec 2026): « Mettre à jour » of France takes the SIA list of heliports and READS it in the same job, by the launcher, in the verb\'s own function `take_auto` (the path of the document that the launcher just wrote, the name of the address; no argument of a request): accepted = ONE commit of data/helistations/fr.json (the chain commits, `take_auto` does not) and a line for the screen; refused (shorter, older) or failed = no commit, the reason said, the source of France NOT failed by it; the same edition says nothing; a document not new (304) with its set in place is not read again; a 404 reads nothing and is said as an HTTP 404 (the hand gesture of the screen answers it); a reader that raises never fails the taking; a direct call without the job context reads nothing',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 23 Dec 2026 (the chain, conditions (a)-(g) of Sécurisation): played in the launcher itself, one gesture = one chain, no retry, never a route; the numbers, the file name and its fingerprint go to the Journal, never to the screen')
def k2419(c):
    import importlib
    import os
    import tempfile
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tools' / 'regen'))
    RJ = importlib.import_module('regen_jobs')
    if ('base', 'fetch') not in RJ.REGISTRY:
        RJ.load_verbs()
    BS = types.SimpleNamespace(**RJ.REGISTRY[('base', 'fetch')][0].__globals__)
    glob = RJ.REGISTRY[('helistations', 'import')][0].__globals__
    AF = importlib.import_module('aero_fetch')
    mode, calls, commits, logs, urls = {'list': 'ok', 'take': None}, [], [], [], []

    def get(url, *a, **k):
        urls.append(url)
        if url == AF.HELISTATIONS_URL:
            if mode['list'] == '404':
                raise urllib.error.HTTPError(url, 404, 'stand-in', None, None)
            return None if mode['list'] == '304' else b'%PDF-1.7 stand-in'
        return b'<html></html>'

    def take(data, ctx, path, name=None):
        calls.append((os.path.relpath(path, data).replace(os.sep, '/'), name, os.path.isfile(path)))
        out = mode['take']
        if isinstance(out, Exception):
            raise out
        return out

    class Job:
        data = {}

        def cancelled(self):
            return False

        def log(self, *a):
            logs.append(' '.join(str(x) for x in a))

        def step(self, *a, **k):
            pass

    def result(kind, **k):
        base = {'ok': kind in ('accepted', 'unchanged'), 'state': kind, 'files': ['helistations/fr.json'] if kind == 'accepted' else [], 'file': {'name': 'x.pdf', 'size': 17, 'sha256': 'a' * 64},
                'edition': '2025-06-12', 'edition_read': True, 'kept': 8, 'hospital': 3, 'old': None}
        return {**base, **k}

    def play(td, ctx=True, gesture=True):
        calls.clear(), commits.clear(), logs.clear(), urls.clear()
        entry = BS._fetch_source(Job(), td, 'fr', 'enr51', ctx={'data': td} if ctx else None, gesture=gesture)[0]
        return entry
    c.ok('take_auto' in glob, 'take_auto', 'the verb helistations/import has its `take_auto` (the chain needs it: without it the chain would be silent): the delivery of AeroDB comes first')
    if 'take_auto' not in glob:
        return
    saved = (AF.get, glob['take_auto'], RJ.commit_outputs)
    AF.get, glob['take_auto'] = get, take
    RJ.commit_outputs = lambda ctx, author, paths, message: commits.append(list(paths)) or {'commit': 'abc1234'}
    seen = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            mode['list'], mode['take'] = 'ok', result('accepted')
            e = play(td)
            seen['accepted'] = (list(calls), list(commits), e.get('helistations'), 'sha256 ' + 'a' * 64 in ' '.join(logs), 'x.pdf' in ' '.join(logs))
            mode['take'] = result('refused', reason='shorter', kept=3, old={'edition': '2025-06-12', 'kept': 8})
            os.remove(os.path.join(td, 'local', 'upload', 'helistations-sia.pdf'))
            e = play(td)
            seen['refused'] = (len(calls), list(commits), e.get('helistations'), e.get('state') != 'failed' or e.get('error') == 'parse')
            mode['take'] = result('unchanged')
            os.remove(os.path.join(td, 'local', 'upload', 'helistations-sia.pdf'))
            e = play(td)
            seen['unchanged'] = (len(calls), list(commits), 'helistations' in e)
            mode['take'] = RuntimeError('stand-in')
            os.remove(os.path.join(td, 'local', 'upload', 'helistations-sia.pdf'))
            e = play(td)
            seen['raises'] = (len(calls), list(commits), e.get('helistations'))
            os.remove(os.path.join(td, 'local', 'upload', 'helistations-sia.pdf'))
            mode['take'] = result('accepted')
            e = play(td, ctx=False)
            seen['no_ctx'] = (len(calls), list(commits), 'helistations' in e)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            os.makedirs(os.path.join(td, 'local', 'upload'))
            os.makedirs(os.path.join(td, 'helistations'))
            open(os.path.join(td, 'local', 'upload', 'helistations-sia.pdf'), 'wb').write(b'%PDF-1.7 held')
            open(os.path.join(td, 'helistations', 'fr.json'), 'w').write('{}')
            mode['list'], mode['take'] = '304', result('accepted')
            e = play(td)
            seen['not_new'] = (len(calls), list(commits), 'helistations' in e)
            os.remove(os.path.join(td, 'helistations', 'fr.json'))
            e = play(td)
            seen['not_new_no_set'] = (len(calls), len(commits))
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            mode['list'], mode['take'] = 'ok', result('accepted')
            e = play(td, gesture=False)      # the take of the need of a flight (no gesture of the pilot): the list is not even asked, nothing is read, nothing is committed
            seen['no_gesture'] = (AF.HELISTATIONS_URL in urls, len(calls), list(commits), 'helistations' in e, os.path.isfile(os.path.join(td, 'local', 'upload', 'helistations-sia.pdf')))
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            mode['list'], mode['take'] = '404', result('accepted')
            e = play(td)
            seen['gone'] = (len(calls), list(commits), e.get('state'), BS.classify(AF.helistations_list(td)[1][0]).get('status'), 'helistations' in e)
    finally:
        AF.get, glob['take_auto'], RJ.commit_outputs = saved
    name = 'code_helistations_m_tropole_12_juin_2025.pdf'
    want = {
        'accepted': ([('local/upload/helistations-sia.pdf', name, True)], [['helistations/fr.json']], {'state': 'accepted', 'kept': 8, 'edition': '2025-06-12'}, True, True),
        'refused': (1, [], {'state': 'refused', 'reason': 'shorter', 'kept': 3, 'edition': '2025-06-12'}, True),
        'unchanged': (1, [], False),
        'raises': (1, [], {'state': 'failed', 'reason': 'error'}),
        'no_ctx': (0, [], False),
        'not_new': (0, [], False), 'not_new_no_set': (1, 1),
        'no_gesture': (False, 0, [], False, False),
        'gone': (0, [], 'failed', 404, False),
    }
    c.eq(seen, want, 'the document is read in the same job by the verb\'s own function, one commit when accepted, none otherwise, the screen line only for what changed or was refused, a 404 said as an HTTP 404 and read as nothing', what='chain')


@case('K3373', "The list of the heliports of the SIA is taken by the GESTURE of the pilot only (the ergonomist, 29 Dec 2026, Sécurisation C1 on decision B « lancée par un geste »): `base/fetch` and `base/update` accept ONE closed argument `gesture` (a boolean, kept only when true, never read from a text of the page), the button « Mettre à jour » of the block sends it and the take of the need of a flight never does; without it `enr51_pages` does not ask the list and the chain does not read it; the plan of the take of a flight counts seven requests for the France (the list is no more one of them)",
      'K', static=True, tags=('launcher', 'aerodb'),
      rule="the relay, 29 Dec 2026: « un argument fermé du verbe base/fetch dit « geste », jamais lu d'un texte de la page ; sans lui, helistations_list et _helistations_chain ne font rien ; le plafond de la prise d'office redescend d'une requête »")
def k3373(c):
    import importlib
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tools' / 'regen'))
    RJ = importlib.import_module('regen_jobs')
    if ('base', 'fetch') not in RJ.REGISTRY:
        RJ.load_verbs()
    fetch_check, update_check = RJ.REGISTRY[('base', 'fetch')][1], RJ.REGISTRY[('base', 'update')][1]
    SL = importlib.import_module('slices')
    base = {'zones': ['fr'], 'personal': []}
    got = {}
    for name, check in (('fetch', fetch_check), ('update', update_check)):
        extra = {'fetch': True} if name == 'update' else {}

        def kept(v, check=check, extra=extra):
            r = check({**base, **extra, 'gesture': v})
            return 'refused' if r is None else r.get('gesture', 'dropped')
        got[name] = [kept(v) for v in (True, False, 'yes', 1, None, 'true')]
        got[name + '-none'] = 'gesture' in (check({**base, **extra}) or {})
    c.eq(got['fetch'], [True, 'dropped', 'refused', 'refused', 'refused', 'refused'], 'base/fetch: `gesture` true is kept; false is dropped (the same as none); a text, a number or a null is refused (400)', what='fetch args')
    c.eq(got['update'], [True, 'dropped', 'refused', 'refused', 'refused', 'refused'], 'base/update: the same closed boolean', what='update args')
    c.eq((got['fetch-none'], got['update-none']), (False, False), 'without the argument nothing is added (the take of the need of a flight)', what='absent')
    c.eq(SL.WHOLE['enr51'][1], 7, 'the plan of the take of the need of a flight counts seven requests for the France (ENR 5.1, ENR 1.7, five pages: the list of the heliports is no more one of them)', what='plan')
    page = (c.root / 'frame' / 'aerodb' / 'base_absent.js').read_text(encoding='utf-8')
    button = page[page.index("closest('[data-update]')"):][:600]
    c.ok('gesture: true' in button, button[:200], 'the button « Mettre à jour » of the block sends `gesture: true`')
    start = page[page.index('async function startJob'):][:2500]
    c.ok('gesture' not in start, start[:200], 'the take of the need of a flight (startJob) never sends it')


@case('K3380', "The file of the heliports in place is read by the ONE bounded reader of the data repository (SOG-0468, `safe_json`; K469): `tools/regen/helistations.py` `_held` says « none » (a first set, as before) for a file that is missing, too big, truncated, not UTF-8 or with a byte-order mark, a link, or not the strict shape, and gives the document for the one that is; the chain never takes a file it could not read for a true list",
      'K', static=True, tags=('launcher', 'aerodb'),
      rule="the relay, 29 Dec 2026 (K469 red on the head of the train): « Fais lire ce site par `safe_json` […] un fichier trop gros, abîmé ou absent doit donner ici le même refus fermé qu'avant, jamais une liste vide prise pour vraie »")
def k3380(c):
    import importlib
    import json
    import tempfile
    J, _ = _imports()
    J.load_verbs()
    G = importlib.import_module('regen.helistations')
    H = importlib.import_module('helistations')
    doc = {'schema': H.SCHEMA, 'version': H.VERSION, 'country': 'fr', 'edition': '2025-06-12', 'helistations': [{'id': 'LF901', 'name': 'Test', 'hospital': False}]}
    good = json.dumps(doc, ensure_ascii=False).encode('utf-8')
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        def held(name, raw):
            out = os.path.join(td, name)
            if raw is not None:
                open(out, 'wb').write(raw)
            return G._held(out)
        seen['valid'] = held('a.json', good) == doc
        seen['absent'] = held('b.json', None)
        seen['big'] = held('c.json', good + b' ' * (4 * 1024 * 1024))
        seen['truncated'] = held('d.json', good[:40])
        seen['not-utf8'] = held('e.json', good.replace(b'Test', b'T\xe9st'))
        seen['bom'] = held('f.json', b'\xef\xbb\xbf' + good)
        seen['shape'] = held('g.json', json.dumps({**doc, 'country': 'be'}).encode('utf-8'))
        seen['empty-list'] = held('h.json', b'[]')
    c.eq(seen, {'valid': True, 'absent': None, 'big': None, 'truncated': None, 'not-utf8': None, 'bom': None, 'shape': None, 'empty-list': None},
         'a valid file gives its document; a missing, too big (over 4 MB), truncated, non-UTF-8, BOM-marked, wrong-shape or non-document file is « none », never an empty list taken for true', what='held')
    src = (c.root / 'tools' / 'regen' / 'helistations.py').read_text(encoding='utf-8')
    c.ok('json.load' not in src and 'safe_json.read(' in src, 'json.load' in src, 'the file is read through safe_json: no `json.load` of its own in the chain')


@case('K3374', "The list of the heliports of the SIA is a SLICE of its own for the launcher (the ergonomist, 29 Dec 2026: « un vol dont l'aéronef est un hélicoptère demande la liste des hélistations des pays de son départ, de son arrivée et de ses dégagements »): `heliports`, taken ALONE (never with `spaces` or `airways`: a take of the need of a flight for the other layers never carries the list), served by `enr51` for France only (ONE request, the document, never the pages of the eAIP), counted by the same table of the stops of the automatic takes (the same key (country, slice, cycle), the same limit, `auto-nothing` once held for the cycle); a country with no such source is refused by the closed word `manual`, no request; the update of the whole country without `slices` still takes spaces and airways only",
      'K', static=True, tags=('launcher', 'aerodb'),
      rule="the ergonomist, 29 Dec 2026 (framing of the heliports lot): « le même verbe que « Mettre à jour » pour cette liste […] requête conditionnelle, une fois par cycle, sous le plafond des demandes automatiques, `auto: true`. Pays sans source d'hélistations connue : rien »")
def k3366(c):
    import importlib
    import tempfile
    import types
    J, _ = _imports()
    J.load_verbs()
    SL = importlib.import_module('regen.slices')
    B = importlib.import_module('regen.base_sources')
    P = importlib.import_module('regen.proc')
    A = importlib.import_module('regen_auto')
    AF = importlib.import_module('aero_fetch')
    import net_hosts
    cat = B.SOURCES
    fr, de = B.sources_of('fr'), B.sources_of('de')
    c.eq([SL.normalize(v) for v in (['heliports'], ['airways', 'spaces'], ['spaces', 'heliports'], ['heliports', 'heliports'], ['heliports', 'airways'], [], ['tout'])],
         [['heliports'], ['spaces', 'airways'], None, None, None, None, None], '`heliports` is accepted ALONE; with another slice, twice, empty or free it is refused (the two others keep their order)', what='normalize')
    cu, cf = J.REGISTRY[('base', 'update')][1], J.REGISTRY[('base', 'fetch')][1]
    c.eq((cu({'zones': ['fr'], 'slices': ['heliports']}), cf({'zones': ['fr'], 'slices': ['heliports']}), cu({'zones': ['fr'], 'slices': ['heliports', 'spaces']}), cf({'zones': ['fr'], 'slices': ['airways', 'heliports']})),
         ({'zones': ['fr'], 'personal': [], 'fetch': True, 'slices': ['heliports']}, {'zones': ['fr'], 'personal': [], 'slices': ['heliports']}, None, None), 'the two verbs take `slices: [heliports]` alone and refuse it with another slice (a 400)', what='verbs')
    c.eq((SL.plan(fr, cat, ['heliports']), SL.plan(de, cat, ['heliports']), SL.plan(fr, cat, ['spaces', 'airways'])), ({'enr51': ('heliports',)}, {}, {'enr51': None, 'openaip': ('asp', 'nav')}),
         'France: enr51 gives the list alone (the layer `heliports`, not the whole block); Germany has no source of the list; the two other slices still take the whole block (and never the list)', what='plan')
    c.eq((SL.takeable(fr, cat, ['heliports']), SL.takeable(de, cat, ['heliports']), SL.left(fr, cat, ['heliports']), SL.left(de, cat, ['heliports']), SL.carried(fr, cat, ['spaces', 'airways'])),
         (['heliports'], [], {}, {'heliports': 'manual'}, {'spaces', 'airways'}), 'taken for France, never for a country with no source (`manual`, nothing left to propose to a gesture for France); the block taken for the other slices does not carry the list', what='takeable')
    c.eq(SL.requests(fr, cat, net_hosts.BASE_SOURCES, ['heliports']), {(h, 'heliports'): 1 for h in net_hosts.BASE_SOURCES['enr51']}, 'ONE request planned, by site, counted for the slice `heliports`', what='requests')
    c.eq(SL.WHOLE['enr51'], (('spaces', 'airways'), 7), 'the block of France still counts seven requests (the list is not one of them)', what='block')
    c.ok(A.country_form({'zones': ['fr'], 'personal': [], 'fetch': True, 'ead': False, 'slices': ['heliports']}) and not A.country_form({'zones': ['fr'], 'personal': [], 'fetch': True, 'ead': False, 'slices': ['heliports'], 'gesture': True})
         and not A.country_form({'zones': ['fr'], 'personal': [], 'fetch': True, 'ead': False, 'slices': ['heliports', 'spaces']}), 'the form of the automatic take', 'the automatic form is the exact one of a country with `slices: [heliports]` (no `gesture`, no other slice)')
    data = tempfile.mkdtemp(prefix='k3366-')
    try:
        P._AUTO.clear()
        P._AUTO_REQ.clear()
        P._AUTO_RUN[0] = None
        first = P.country_claim(data, 'fr', ['heliports'])
        counted = dict(P._AUTO_REQ)
        P._AUTO_RUN[0] = None
        P._country_note(data, 'fr', ['heliports'], True, {'ok': True, 'fetched': {'ok': True, 'failed': []}}, True, False)
        again = P.country_claim(data, 'fr', ['heliports'])
        P._AUTO_RUN[0] = None
        other = P.country_claim(data, 'de', ['heliports'])
        P._AUTO_RUN[0] = None
        c.eq((first, sorted(counted.values()), again, other, sorted(k[2] for k in P._AUTO)), (None, [1], 'auto-nothing', 'manual', ['zone:fr:heliports']),
             'the first claim is taken and counts ONE request; held for the cycle, a second claim is `auto-nothing` (no request); a country with no source is `manual`; the memory key is (country, slice, cycle)', what='claim')
        P._AUTO.clear()
        P._country_note(data, 'fr', ['heliports'], True, {'ok': False, 'fetched': {'ok': False, 'failed': [{'zone': 'fr', 'source': 'enr51', 'error': 'network'}]}}, True, False)
        P._country_note(data, 'fr', ['heliports'], True, {'ok': False, 'fetched': {'ok': False, 'failed': [{'zone': 'fr', 'source': 'enr51', 'error': 'network'}]}}, True, False)
        gave = P.country_claim(data, 'fr', ['heliports'])
        P._AUTO_RUN[0] = None
        c.eq(gave, 'auto-gave-up', 'two failures of the list stop the automatic takes of the cycle (the same rule as the other slices)', what='gave up')
        # an update of the whole country WITHOUT `slices` (the gesture of the button, the screen of Data) holds the slices of the zone, never the list of the heliports (a country up to date does not mean its list was read)
        P._AUTO.clear()
        whole = P.country_noting(lambda job, args, ctx: {'ok': True, 'fetched': {'ok': True, 'failed': []}, 'after': {'fr': {'state': 'up-to-date'}}})
        whole(types.SimpleNamespace(auto=False), {'zones': ['fr'], 'personal': [], 'fetch': True}, {'data': data})
        c.eq(sorted(k[2] for k in P._AUTO), ['zone:fr:airways', 'zone:fr:spaces'], 'a country up to date holds its two slices, never the list of the heliports', what='whole country')
    finally:
        P._AUTO.clear()
        P._AUTO_REQ.clear()
        P._AUTO_RUN[0] = None
        shutil.rmtree(data, ignore_errors=True)
    # the fetch itself: ONE request (the document), never the pages; the whole block without the slice never asks it
    BS = types.SimpleNamespace(**J.REGISTRY[('base', 'fetch')][0].__globals__)
    urls = []
    saved = AF.get

    def get(url, *a, **k):
        urls.append(url)
        return b'%PDF-1.7 stand-in' if url == AF.HELISTATIONS_URL else b'<html></html>'

    class Job:
        data = {}

        def cancelled(self):
            return False

        def log(self, *a):
            pass

        def step(self, *a, **k):
            pass
    AF.get = get
    seen = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            e = BS._fetch_source(Job(), td, 'fr', 'enr51', layers=('heliports',))[0]
            seen['alone'] = (list(urls), (e or {}).get('state'))
        urls.clear()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            BS._fetch_source(Job(), td, 'fr', 'enr51')
            seen['block'] = (AF.HELISTATIONS_URL in urls, len(urls))
    finally:
        AF.get = saved
    c.eq(seen, {'alone': ([AF.HELISTATIONS_URL], 'downloaded'), 'block': (False, 7)}, 'the slice alone asks the ONE document (the list) and nothing of the eAIP; the block without the slice asks its seven documents and never the list', what='fetch')


@case('K2444', 'P4 / decision C of the hosts (Sécurisation, 22 Dec 2026, condition 4: a stop on 403, 404 or 429, no loop): when the SIA says 403 or 429 to ONE of the requests of « Mettre à jour » of France (ENR 5.1, ENR 1.7, the list of the heliports, the five pages) the REMAINING requests of that update are not sent; a 404 stops only its own document (the address of the list carries a date and expires: normal)',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 22 Dec 2026 (decisions_hotes.md, common condition 4): « arrêt sur 403, 404 ou 429 : pas de reprise en boucle, pas de déguisement » — one request that the host refuses stops the others of the same update')
def k2444(c):
    import importlib
    import tempfile
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    AF = importlib.import_module('aero_fetch')
    saved = AF.get
    asked = []
    refuse = {}

    def get(url, *a, **k):
        name = url.rsplit('/', 1)[-1]
        asked.append(name)
        if name in refuse:
            if refuse[name] == 'page':      # a 200 that is a protection page, not the document: the type is not the one asked
                raise AF.PageRefused('type')
            raise urllib.error.HTTPError(url, refuse[name], 'stand-in', None, None)
        return b'%PDF-1.7 stand-in' if name.endswith('.pdf') else b'<html></html>'
    AF.get = get
    seen = {}
    try:
        for what, name, code in (('429 on the first', 'FR-ENR-5.1-fr-FR.html', 429), ('403 on the second', 'FR-ENR-1.7-fr-FR.html', 403), ('403 on the list', 'code_helistations_m_tropole_12_juin_2025.pdf', 403),
                                 ('404 on the list', 'code_helistations_m_tropole_12_juin_2025.pdf', 404), ('429 on a page', 'FR-ENR-4.4-fr-FR.html', 429),
                                 ('protection page on the list', 'code_helistations_m_tropole_12_juin_2025.pdf', 'page')):
            refuse.clear()
            refuse[name] = code
            asked.clear()
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                AF.enr51_pages(td, listed=True)
            seen[what] = len(asked)
        asked.clear()      # without the gesture (a take of the flight's need): the list is not even asked
        refuse.clear()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            AF.enr51_pages(td)
        seen['no gesture'] = (len(asked), 'code_helistations_m_tropole_12_juin_2025.pdf' in asked)
    finally:
        AF.get = saved
    c.eq(seen, {'429 on the first': 1, '403 on the second': 2, '403 on the list': 3, '404 on the list': 8, '429 on a page': 7, 'protection page on the list': 3, 'no gesture': (7, False)},
         'a 403 or a 429 stops the requests that remain (the count of requests sent is the position of the refused one), a 404 stops only its document (the five pages are still asked); a 200 that is a protection page (a type that is not the one asked) stops the others like a 403; without the gesture the list is not asked at all (seven requests: ENR 5.1, ENR 1.7, five pages)', what='stop')


@case('K2217', 'Données: the TABLE of the levels of the module is closed and says what each level may do (meta.js, 21 Dec 2026): every view and every chapter is at level 2 or 3; a chapter or a view that is NOT in the table is at level 3 (never shown by default); the chapters that publish, delete, move or commit (the closed list of the sensitive ones, written here) are at 3; '
      '`meta.level` is the lowest level of the views (the module stays mounted for Maintenance › Cartes at 2) and « Données » itself stays at 3; mount() guards its view with ctx.level BEFORE any other statement, so that a view higher than the device, opened by its address, draws a closed card and nothing of the screen',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist (21 Dec 2026): « UN seul mécanisme : une table de niveaux dans modules/data/meta.js (le module, ses vues, ses chapitres) […] Tout ce qui publie, supprime, déplace ou engage reste à 3 » ; « Cas rouge d\'abord : Données dessiné à 2, et « Publier » n\'y est pas »')
def k2217(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the table was not read')
        return
    script = r"""
import { meta } from './modules/data/meta.js';
import { viewLevel, chapterLevel, chapterShown } from './modules/data/levels.js';
const LEVELS = meta.levels, SENSITIVE = meta.sensitive;
console.log(JSON.stringify({
  level: meta.level, same: meta.levels === LEVELS && LEVELS.views !== undefined && Array.isArray(SENSITIVE),
  views: LEVELS.views, chapters: LEVELS.chapters, sensitive: SENSITIVE,
  absent: [viewLevel('nope'), chapterLevel('nope'), chapterLevel(undefined), viewLevel(undefined)],
  shown: [chapterShown(2, 'publish'), chapterShown(3, 'publish'), chapterShown(2, 'map'), chapterShown('x', 'map'), chapterShown(1, 'map'), chapterShown(2, 'unknown')],
  frozen: [Object.isFrozen(LEVELS), Object.isFrozen(LEVELS.views), Object.isFrozen(LEVELS.chapters)]
}));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:300]}
    c.ok('error' not in out, out.get('error'), 'meta.js is read by Node without any other file (literals and pure functions)')
    if 'error' in out:
        return
    levels = list(out['views'].values()) + list(out['chapters'].values())
    c.eq(sorted(set(levels)), [2, 3], 'every view and every chapter of the table is at level 2 or 3 (level 1 never opens Données: the gesture of a beginner is made in place)', what='levels')
    c.eq((out['views'].get(''), out['views'].get('planches'), out['level']), (3, 2, 2), '« Données » is at 3, Maintenance › Cartes at 2, and meta.level is the lowest of the views', what='views')
    c.eq((out['absent'], out['shown'], out['same'], out['frozen']), ([3, 3, 3, 3], [False, True, True, False, False, False], True, [True, True, True]),
         'what is not in the table is at 3 (a view, a chapter, an undefined id); a level that is not a number reads as 1; the table is frozen and is the one that meta carries', what='absent')
    expected = ['head-update-send', 'publish', 'sheet-publish', 'certify', 'aircraft-publish', 'detail-inventory', 'purge', 'planches-ship', 'planches-author']
    c.eq(sorted(out['sensitive']), sorted(expected), 'the closed list of the sensitive chapters (they publish, delete, move or commit) is the one decided on 21 Dec 2026: adding or removing one is a decision', what='sensitive list')
    c.eq(sorted(k for k in expected if out['chapters'].get(k) != 3), [], 'each sensitive chapter is in the table, at 3', what='sensitive at 3')
    src = (ROOT / 'modules/data/module.js').read_text(encoding='utf-8')
    m = re.search(r'export async function mount\(el, ctx\) \{\s*(.*?)\n\}', src, re.S)
    body = m.group(1) if m else ''
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    c.eq([ln for ln in lines[:3]],
         ["const view = ctx.query?.view || '',", 'need = viewLevel(view);', 'if ((Number(ctx.level) || 1) < need) return lockedCard(el, ctx, need);'],
         'mount() guards its view with ctx.level in its first statements, before anything else is read or drawn', what='guard')
    texts = (ROOT / 'modules/data/texts.js').read_text(encoding='utf-8')
    c.ok('locked: [' in texts and 'levelNames: [' in texts, None, 'the sentence of the closed card is written in the four languages, with the names of the levels')


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K2491', 'ALPHA 7 (the user\'s capture, 23 Dec 2026, Carburant › Route, LFPO → LFBD on a new base): « Calculer A → B » on a base WITHOUT airways never answers « The request is not valid »: the engine\'s refusal of a base with no airway is the CODE `no-airways` (a base condition, not a fault of the request), an unexpected ValueError is the code `failed`, never `invalid`; no text of the exception in the answer',
      'K', static=True, tags=('launcher', 'route'),
      rule="the ergonomist (23 Dec 2026): « Ce qu'il VOIT comme bloquant, c'est « Calculer A → B » qui lève une exception sur une base sans voies. Le moteur rend le code no-airways, jamais une exception » ; « le lanceur donne le CODE, l'écran a les MOTS » (frame/lib/fault_text.js)")
def k2491(c):
    import importlib
    J, _ = _imports()
    if ('route', 'compute') not in J.REGISTRY:
        J.load_verbs()
    fn = J.REGISTRY[('route', 'compute')][0]
    plan = importlib.import_module('route_engine.plan')

    def scene(td, airways):
        d = Path(td) / 'data' / 'sia' / 'base' / 'fr' / '2026-11-26'
        d.mkdir(parents=True)
        rows = [['LFXC', 'TEST C', 48.0, 2.0, 300, 0, 0], ['LFXD', 'TEST D', 45.0, 3.0, 300, 0, 0]]
        files = {'aeroindex': {'fields': ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar'], 'rows': rows}, 'points': [{'id': 'ABCDE', 'type': 'ICAO', 'lat': 47.0, 'lon': 2.5}], 'navaids': []}
        if airways is not None:
            files['airways'] = airways
        for k, v in files.items():
            (d / (k + '.json')).write_text(json.dumps({'schema': 2, 'zone': 'fr', 'cycle': '2026-11-26', 'kind': k, 'data': v}), encoding='utf-8')
        return {'data': str(Path(td) / 'data'), 'secrets': td}
    engine_form = {'dep': 'LFXC', 'arr': 'LFXD', 'fl': 300, 'date': '2026-12-23T12:00', 'enable_fra': False}
    screen_form = {'action': 'compute', 'adep': 'LFXC', 'adest': 'LFXD', 'fl': 300, 'date': '2026-12-23T12:00'}
    for label, airways in (('an empty list of airways', []), ('no file of airways', None)):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ctx = scene(td, airways)
            for form, args in (('the engine\'s form', engine_form), ('the form of the Fuel screen', screen_form)):
                r = fn(J.Job('route', 'compute', {}, author='TST'), args, ctx)
                c.ok(r.get('ok') is False and r.get('code') == 'no-airways', f'{label}, {form}: ' + json.dumps(r)[:240], f'{label}, {form}: the answer says the CODE no-airways (never `invalid`)')
                c.ok('Aucun segment' not in json.dumps(r) and 'ValueError' not in json.dumps(r) and 'is not valid' not in json.dumps(r), json.dumps(r)[:240], f'{label}, {form}: nothing of the exception, nor the sentence of the request, in the answer')
    # an unexpected ValueError of the engine is the code `failed`: the request was checked before the job, the fault is not the pilot's
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        ctx = scene(td, [{'route': 'A1', 'a': {'id': 'ABCDE', 'lat': 47.0, 'lon': 2.5}, 'b': {'id': 'ABCDE', 'lat': 47.0, 'lon': 2.5}, 'lower': 6500, 'upper': 66000}])
        real = plan.compute

        def boom(*a, **k):
            raise ValueError('boom in C:\\Users\\someone\\data\\x.json')
        plan.compute = boom
        try:
            r = fn(J.Job('route', 'compute', {}, author='TST'), engine_form, ctx)
        finally:
            plan.compute = real
        c.ok(r.get('ok') is False and r.get('code') == 'failed' and 'boom' not in json.dumps(r) and 'someone' not in json.dumps(r), json.dumps(r)[:240],
             'an unexpected ValueError: the code `failed`, never `invalid`, no text of it')
        r = fn(J.Job('route', 'compute', {}, author='TST'), engine_form, ctx)
        c.ok(r.get('code') != 'invalid', json.dumps(r)[:200], 'a base with an airway is not refused as invalid')


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K2490', 'BLOCKING (the user, 23 Dec 2026, two reads of the procedures of LFPO that failed): what the read of an aerodrome (proc/eaip-fetch) has taken is KEPT and never asked again, even after a failure; the memory is kept PER ADDRESS: an address the site ANSWERED (a refusal 4xx, a 404…) is never asked again, an address that did NOT answer (network, 429, 5xx) is asked again by a gesture but not before 10 minutes, a corrected address is a new request; a refusal is `site-refused`; a PDF is written whole or not at all; no text of the site reaches an answer',
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (23 Dec 2026): « une ADRESSE qui a RÉPONDU (200, 403, 404, n'importe quel statut du site) n'est plus jamais demandée pendant le cycle ; seule une adresse qui n'a PAS répondu (panne de réseau, 429, 5xx) peut l'être de nouveau, à un geste, et pas avant le plancher de 10 minutes ; la mémoire est tenue PAR ADRESSE : si c'est notre adresse qui était fausse et qu'on la corrige, l'adresse corrigée est une demande neuve. Le texte du site ne va JAMAIS à l'écran » ; the user: « cette donnée est très chère, on limite au maximum les impacts sur les serveurs upstream »")
def k2490(c):
    import importlib
    import pathlib
    import urllib.error
    J, _ = _imports()
    if ('proc', 'eaip-fetch') not in J.REGISTRY:
        J.load_verbs()
    S, EAD, VI = (importlib.import_module(n) for n in ('proc_sia', 'proc_ead', 'vac_index'))
    fx = ROOT / 'frame' / 'aerodb' / 'test' / 'fixtures' / 'eaip' / 'LFBD'
    names = sorted(f.name[:-len('.rows.txt')] for f in fx.glob('*.rows.txt'))
    page = ''.join(f'<a href="../Cartes/LFBD/{n}.pdf">{n}</a>' for n in names).encode()
    SECRET = 'SITE-TEXT-THE-REQUEST-IS-NOT-VALID'
    asked, plan = [], {}

    def fake_fetch(url, timeout=60):
        asked.append(url)
        what = plan.get(url.rsplit('/', 1)[-1])
        if isinstance(what, int):
            raise urllib.error.HTTPError(url, what, SECRET, {}, None)
        if what == 'net':
            raise urllib.error.URLError(f'[WinError 10061] {SECRET}')
        return page if '/html/eAIP/FR-AD-2.' in url else b'%PDF whole ' + url.rsplit('/', 1)[-1].encode()
    rows = lambda path: [(fx / (Path(path).stem + '.rows.txt')).read_text(encoding='utf-8').splitlines()]
    clock = [1000.0]
    saved = (S.fetch, S.all_pages_rows, S.url_exists, VI._get, S.time_now)
    S.fetch, S.all_pages_rows, S.url_exists, S.time_now = fake_fetch, rows, lambda url, timeout=30: False, lambda: clock[0]

    def no_index(url):
        raise OSError(SECRET)
    VI._get = no_index
    S.forget_answers()
    cycle = EAD.lib_cycle('.')
    third = names[1] + '.pdf'
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
            data = Path(td) / 'data'
            data.mkdir()
            ctx = {'data': str(data), 'secrets': str(Path(td) / 'secrets')}
            PR = J.REGISTRY[('proc', 'eaip-fetch')][0].__globals__      # the module of the verb AS the launcher loaded it
            PR['_VAC_FAILED'].clear()

            def read(icao='LFBD'):
                job = J.Job('proc', 'eaip-fetch', {'icao': icao}, author='TST')
                got = J.REGISTRY[('proc', 'eaip-fetch')][0](job, {'icao': icao}, ctx)
                return got, job
            held = lambda: sorted(p.name for p in (data / 'local' / 'eaip' / cycle).glob('*') if p.suffix != '.json')
            host = 'www.sia.aviation-civile.gouv.fr'
            # 1. the site REFUSES the second PDF (403) after the page and the first PDF: the read stops AT ONCE, what was taken is kept
            plan[third] = 403
            r1, job1 = read()
            first = list(asked)
            c.ok(r1.get('ok') is False and r1.get('reason') == 'site-refused' and r1.get('status') == 403 and r1.get('host') == host and not r1.get('held'),
                 json.dumps(r1)[:300], 'a 403 of the site is a REFUSAL: reason site-refused, the status (an integer), the host of the closed list')
            c.ok(sum(u.endswith(third) for u in first) == 1 and len(first) == len(set(first)), str(len(first)), 'one request for the refused file, no new try inside the read')
            c.ok(len(held()) == 2 and all(n.endswith('.pdf') or n.startswith('FR-AD-2.') for n in held()), str(held()), 'what had been taken (the page, the first PDF) is KEPT in the cache of the cycle, nothing thrown, no half file')
            # 2. the same fiche reopened: the address that ANSWERED is not asked again, not one request (the page and the PDF are on the disk)
            asked.clear()
            clock[0] += 5 * 3600
            r2, job2 = read()
            c.ok(asked == [], str(asked), 'an address that answered (a refusal) is never asked again, even hours later: not a request, not a header')
            c.ok(r2.get('reason') == 'site-refused' and r2.get('status') == 403 and r2.get('host') == host and r2.get('held') is True, json.dumps(r2)[:300], 'the same answer, marked `held` (nothing left for the upstream)')
            seen = json.dumps([r1, r2, job1.view(), job2.view()])
            c.ok(SECRET not in seen and 'WinError' not in seen and 'urlopen' not in seen, seen[:300], 'no text of the site, none of an exception, in the answers nor in the journal of the job')
            # 3. a CORRECTED address is a new request: another file name for the same file, asked
            rec = S.Reception(fake_fetch, S.SIA_HOSTS)
            asked.clear()
            wrong, fixed = first[-1], first[-1].rsplit('/', 1)[0] + '/FIXED.pdf'
            try:
                rec(wrong)
                refused_again = False
            except urllib.error.HTTPError as e:
                refused_again = getattr(e, 'held', False)
            plan['FIXED.pdf'] = None
            rec(fixed)
            c.ok(refused_again and asked == [fixed], str(asked), 'the address that answered is held, the corrected address is a NEW request (a pilot is never stuck a whole cycle on our fault)')
            # 4. an address that did NOT answer (network): asked again by a gesture, not before 10 minutes; what is held is never asked
            S.forget_answers()
            for p in (data / 'local' / 'eaip' / cycle).glob('*.pdf'):
                p.unlink()
            plan.clear()
            plan[third] = 'net'
            asked.clear()
            r3, job3 = read()
            c.ok(r3.get('ok') is False and r3.get('reason') == 'failed' and r3.get('cause') == 'network' and r3.get('host') == host and not r3.get('held'), json.dumps(r3)[:300], 'a network failure stays `failed`, cause network, the site named')
            plan.clear()
            asked.clear()
            clock[0] += 120
            r4, job4 = read()
            c.ok(not any(u.endswith(third) for u in asked) and r4.get('cause') == 'network' and r4.get('held') is True, str(asked) + json.dumps(r4)[:200],
                 'two minutes later, an address that did not answer is NOT asked (the floor of 10 minutes), the answer is the held one, the files taken are not asked either')
            asked.clear()
            clock[0] += 600
            r5, job5 = read()
            c.ok(sum(u.endswith(third) for u in asked) == 1 and not any('/FR-AD-2.' in u or u.endswith(names[0] + '.pdf') for u in asked), str(asked),
                 'after the floor the pilot\'s gesture asks the files that are NOT held, never the page nor the PDF already taken: two openings of the fiche, no duplicate request')
            c.ok(r5.get('reason') != 'site-refused' and r5.get('held') is not True, json.dumps(r5)[:200], 'and a network failure is not remembered as a refusal')
            seen = json.dumps([r3, r4, r5, job3.view(), job4.view(), job5.view()])
            c.ok(SECRET not in seen and 'WinError' not in seen and 'urlopen' not in seen, seen[:300], 'no exception text either after a network failure')
            # 5. a 404 is an answer too: held, with its own sentence (the folder of the cycle is not published yet)
            S.forget_answers()
            for p in (data / 'local' / 'eaip' / cycle).glob('*'):
                p.unlink()
            plan.clear()
            plan['FR-AD-2.LFBD-fr-FR.html'] = 404
            asked.clear()
            r6, _ = read()
            n6 = len(asked)
            r7, _ = read()
            c.ok(r6.get('reason') == 'failed' and r6.get('status') == 404 and 'not published yet' in r6.get('message', '') and len(asked) == n6 and r7.get('held') is True, json.dumps([r6, r7])[:300],
                 'a 404 answers once, with its sentence, and is not asked again')
            # 6. a PDF is written whole or not at all: a write that stops in the middle leaves no file under the final name
            S.forget_answers()
            for p in (data / 'local' / 'eaip' / cycle).glob('*'):
                p.unlink()
            plan.clear()
            real = pathlib.Path.write_bytes

            def cut(self, body):
                if self.name.endswith('.pdf') or (self.name.endswith('.tmp') and 'DATA_01' in self.name):
                    real(self, body[:4])
                    raise OSError('disk full')
                return real(self, body)
            pathlib.Path.write_bytes = cut
            try:
                read()
            finally:
                pathlib.Path.write_bytes = real
            c.ok(not list((data / 'local' / 'eaip' / cycle).glob('*.pdf')), str(held()), 'a write cut in the middle leaves NO .pdf (written under a temporary name, then replaced): a truncated file is never taken for a held one')
            c.ok(not list((data / 'local' / 'eaip' / cycle).glob('*.tmp')), str(sorted(p.name for p in (data / 'local' / 'eaip' / cycle).glob('*'))), 'and the temporary file of the write that failed is removed (Sécurisation, 23 Dec 2026)')
            # 7. 408 and 425 are answers of CONGESTION, not refusals: asked again after the floor like a 429, never held for the whole cycle
            for code in (408, 425):
                S.forget_answers()
                for p in (data / 'local' / 'eaip' / cycle).glob('*'):
                    p.unlink()
                plan.clear()
                plan['FR-AD-2.LFBD-fr-FR.html'] = code
                asked.clear()
                r8, _ = read()
                r9, _ = read()
                n9 = len(asked)
                clock[0] += 700
                r10, _ = read()
                c.ok(r8.get('reason') == 'failed' and r8.get('cause') == 'network' and r8.get('status') == code and r9.get('held') is True and n9 == 1 and len(asked) == 2 and not r10.get('held'), json.dumps([r8, r9, r10])[:300] + str(asked),
                     f'{code}: `failed` with cause network (never `site-refused`), not asked again before the floor, asked again after it')
    finally:
        S.fetch, S.all_pages_rows, S.url_exists, VI._get, S.time_now = saved
        S.forget_answers()


# ---------------------------------------------------------------------------------------------------------------------------------------------
@case('K2492', 'LFPO (the ergonomist, 23 Dec 2026): the index of the VAC atlas of a cycle follows the same rule as the pages of an aerodrome — an index address that ANSWERED 4xx is held until the cycle changes (not one more request), an address that did NOT answer (network, 429, 5xx) is asked again by a gesture but not before 10 minutes; nothing of the text of the site is kept',
      'K', static=True, tags=('launcher', 'procedure-readers'),
      rule="the ergonomist (23 Dec 2026, by the relay): « Index VAC en échec : la même règle. S'il a répondu 4xx, il est tenu jusqu'au changement de cycle ; une panne de réseau reste redemandable au geste suivant, après 10 minutes » ; AeroDB: written agreement for one rule line in tools/vac_index.py")
def k2492(c):
    import importlib
    import urllib.error
    importlib.import_module('proc_sia')
    S, VI = importlib.import_module('proc_sia'), importlib.import_module('vac_index')
    clock = [5000.0]
    real_clock = S.time_now
    S.time_now = lambda: clock[0]
    S.forget_answers()
    asked, plan = [], {}

    def get(url):
        asked.append(url)
        what = plan.get('what')
        if isinstance(what, int):
            raise urllib.error.HTTPError(url, what, 'SITE-TEXT', {}, None)
        if what == 'net':
            raise urllib.error.URLError('[WinError 10061] SITE-TEXT')
        return b'<a href="AD-2.LFPG.pdf">x</a><a href="AD-2.LFBD.pdf">y</a>'
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = str(Path(td) / 'data')
            Path(data).mkdir()
            plan['what'] = 403
            r1 = VI.ensure(data, '2026-11-26', get=get)
            r2 = VI.ensure(data, '2026-11-26', get=get)
            clock[0] += 5 * 3600
            r3 = VI.ensure(data, '2026-11-26', get=get)
            c.ok(len(asked) == 1 and not r1['ok'] and not r2['ok'] and not r3['ok'], str(asked), 'an index that answered 4xx: ONE request over three gestures, even hours later (held until the cycle changes: another cycle is another address)')
            asked.clear()
            plan['what'] = 'net'
            VI.ensure(data, '2026-12-24', get=get)
            VI.ensure(data, '2026-12-24', get=get)
            clock[0] += 300
            VI.ensure(data, '2026-12-24', get=get)
            c.ok(len(asked) == 1, str(asked), 'a network failure: the second gesture, before 10 minutes, asks nothing')
            clock[0] += 400
            plan['what'] = None
            r = VI.ensure(data, '2026-12-24', get=get)
            c.ok(len(asked) == 2 and r['ok'] and r['fetched'] and r['icaos'] == 2, str(asked) + str(r), 'after 10 minutes the gesture asks again, and the index that answers is written')
            c.ok('SITE-TEXT' not in json.dumps([r1, r2, r3, r]), 'text', 'nothing of the text of the site in an answer')
    finally:
        S.time_now = real_clock
        S.forget_answers()


@case('K2399', "the fast channel keeps ONE of its two places for a GESTURE (the ergonomist, 22 Dec 2026: « cliquée = lue et calée tout de suite » is a defect today; the number of reads at once stays TWO, the bound of the pool and of Sécurisation): automatic reads (the sheet of an aerodrome, the launcher's own queue) never hold both places, so with automatic reads waiting only ONE runs; a gesture on another chart then STARTS AT ONCE on the place that stayed free (it does not wait for an automatic read to end), a second gesture waits for a place and passes in front of the waiting automatic reads, and two gestures may still run together (K2150); the real Jobs.start and the real regen_fast, the verb invented",
      'K', static=True, tags=('launcher', 'charts'),
      rule="the ergonomist, 22 Dec 2026 (the user's words: « le mécanisme de lecture auto des cartes associées à un AD est fragile, les lectures mettent du temps à arriver »): « la cliquée d'abord » = lue et calée tout de suite, « une place réservée aux gestes »; the bench of 22 Dec: two automatic reads running, a click waited for the end of one (no preemption, no reserved place)")
def k2399(c):
    J, _ = _imports()
    J.load_verbs()
    check = J.REGISTRY[('base', 'charts-build')][1]
    sha = lambda ch: ch * 64
    order, hold, lock = [], {}, threading.Lock()

    def fn(job, a, ctx):
        mark = a['again'][0]
        with lock:
            order.append((mark, bool(a.get('auto'))))
            ev = hold.setdefault(mark, threading.Event())
        ev.wait(10)
        return {'ok': True}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'charts-build'): (fn, check)}, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        go = lambda ch, **extra: jobs.start('base', 'charts-build', {'kept': True, 'again': sha(ch), **extra})
        try:
            for ch in 'abe':      # three automatic reads: the sheets of three aerodromes
                c.eq(go(ch, auto=True).get('ok'), True, 'an automatic read is taken', what=f'auto {ch}')
            time.sleep(0.4)
            c.eq([m for m, _ in order], ['a'], 'ONE automatic read runs: the second place stays free for a gesture, the others wait', what='one auto')
            c.eq(go('c').get('ok'), True, 'the click is taken', what='click')
            c.ok(_lane_until(lambda: [m for m, _ in order] == ['a', 'c'], 1.0), order, 'the click STARTS AT ONCE, on the place kept for it, while the automatic read still runs', what='click at once')
            c.eq(order[1:], [('c', False)], 'it runs as a gesture; the waiting automatic reads did not take the place', what='reserved')
            c.eq(go('d').get('ok'), True, 'a second click is taken', what='second click')
            time.sleep(0.3)
            c.eq([m for m, _ in order], ['a', 'c'], 'a second gesture waits: both places are held (one automatic, one gesture)', what='second waits')
            hold['a'].set()
            c.ok(_lane_until(lambda: [m for m, _ in order][2:3] == ['d'], 1.0), order, 'a place frees: the waiting gesture passes in front of the waiting automatic reads (`d`, not `b`)', what='gesture first')
            for ch in 'cdbe':
                hold.setdefault(ch, threading.Event()).set()
            c.ok(_lane_until(lambda: not jobs.fast.running and not jobs.fast.waiting, 5), (jobs.fast.running, jobs.fast.waiting), 'the lane empties', what='empty')
            c.eq(sorted(m for m, _ in order[3:]), ['b', 'e'], 'the automatic reads come after, in their turn', what='then autos')
        finally:
            for ev in list(hold.values()):
                ev.set()
            for ch in 'abcde':
                hold.setdefault(ch, threading.Event()).set()
            time.sleep(0.5)


@case('K2400', "never TWO reads of the SAME chart in the fast channel (the ergonomist, 22 Dec 2026: « le clic REJOINT la lecture auto en vol de la même carte »): a gesture on a chart whose AUTOMATIC read is running is the SAME job (the same identifier, the verb called ONCE for that chart: no second reading when the first ends), a gesture on a chart whose gesture runs is also the same job, an automatic read on a chart that runs (either rank) joins it, and a gesture on a chart that only WAITS as an automatic read still takes it over (K2151); the answer of the joined read is the one that ends; the real Jobs.start and the real regen_fast, the verb invented",
      'K', static=True, tags=('launcher', 'charts'),
      rule="the ergonomist, 22 Dec 2026: « jamais deux lectures de la même carte en vol »; the bench of 22 Dec: a click on a chart read by an automatic read waited for its end (3 s) and read it again in full (3 s more) — today `Lane.submit` joins a running read only when the arriving request is an automatic one or the running one is a gesture")
def k2400(c):
    J, _ = _imports()
    J.load_verbs()
    check = J.REGISTRY[('base', 'charts-build')][1]
    sha = lambda ch: ch * 64
    calls, hold, lock = [], {}, threading.Lock()

    def fn(job, a, ctx):
        mark = a['again'][0]
        with lock:
            calls.append((mark, bool(a.get('auto'))))
            ev = hold.setdefault(mark, threading.Event())
        ev.wait(10)
        return {'ok': True}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'charts-build'): (fn, check)}, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        go = lambda ch, **extra: jobs.start('base', 'charts-build', {'kept': True, 'again': sha(ch), **extra})
        try:
            auto = go('a', auto=True)
            time.sleep(0.3)
            click = go('a')      # the pilot clicks the chart that the sheet is reading
            c.eq((auto.get('ok'), click.get('ok'), click.get('job')), (True, True, auto.get('job')), 'a click on a chart whose automatic read runs is the SAME job (it joins, it does not queue a second read)', what='click joins auto')
            again = go('a')      # and a second click, and an automatic request, join it as well
            sheet = go('a', auto=True)
            c.eq((again.get('job'), sheet.get('job')), (auto.get('job'), auto.get('job')), 'a second click and an automatic request on the same chart: still the same job', what='all join')
            hold['a'].set()
            c.ok(_lane_until(lambda: not jobs.fast.running and not jobs.fast.waiting, 5), (jobs.fast.running, jobs.fast.waiting), 'the lane empties', what='empty')
            time.sleep(0.3)
            c.eq(calls, [('a', True)], 'the chart is read ONCE: the verb was called once, no second reading after the first ended', what='once')
            for ch in 'bc':
                hold[ch] = threading.Event()
            g = go('b')
            time.sleep(0.2)
            c.eq((go('b').get('job'), go('b', auto=True).get('job')), (g.get('job'), g.get('job')), 'a click on a chart whose click runs, and an automatic read of it: the same job (unchanged)', what='gesture running')
            hold['b'].set()
            c.ok(_lane_until(lambda: not jobs.fast.running and not jobs.fast.waiting, 5), (jobs.fast.running, jobs.fast.waiting), 'the lane empties again', what='empty b')
            c.eq([m for m, _ in calls], ['a', 'b'], 'one call for each chart', what='two charts')
        finally:
            for ev in list(hold.values()):
                ev.set()
            for ch in 'abc':
                hold.setdefault(ch, threading.Event()).set()
            time.sleep(0.5)


@case('K2409', "`enr51_pages` calls the READING of the five pages (`aero_eaip_html.take`, AeroDB) only when the five pages are there: the five files rendered without an error: ONCE with the folder `data` and the day, its files and its errors added to the answer; the take of the pages failed or gave fewer than five files: never (the reading does not run on pages that are not all there); the reading never raises into the take (its own errors are sentences); `aero_fetch.py` itself opens nothing for it (the module is imported only on that path)",
      'K', static=True, tags=('launcher',),
      rule="BUGS and AeroDB, 22 Dec 2026 (written accords): « l'appel ne se fait QUE si sia_pages a rendu ses cinq fichiers, sans erreur ; take ne reçoit que data et today » ; the user: « licence vide, lues pour tous » (no box)")
def k2409(c):
    import importlib
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    AF = importlib.import_module('aero_fetch')
    five = [{'name': f'p{i}.html', 'folder': 'local/sia-pages/2032-01-22', 'bytes': 10, 'unchanged': False} for i in range(5)]
    calls = []
    fake = types.ModuleType('aero_eaip_html')
    fake.take = lambda data, today=None: calls.append((data, today)) or ([{'name': 'read.geojson', 'bytes': 7, 'unchanged': False}], ['one sentence'])
    saved = {k: getattr(AF, k) for k in ('enr51', 'enr17', 'sia_pages', 'helistations_list')}
    kept = sys.modules.get('aero_eaip_html')
    sys.modules['aero_eaip_html'] = fake
    AF.enr51 = lambda data, today=None: ([{'name': 'enr51.json'}], [])
    AF.enr17 = lambda data, today=None: ([{'name': 'enr17.json'}], [])
    AF.helistations_list = lambda data: ([], [])      # the list of the heliports (P4) is another document: not this case
    try:
        out = {}
        AF.sia_pages = lambda data, today=None: (five, [])
        files, errors = AF.enr51_pages('D', 'T')
        out['on'] = ([f['name'] for f in files], errors, list(calls))
        calls.clear()
        AF.sia_pages = lambda data, today=None: (five[:3], [])
        out['three'] = (len(AF.enr51_pages('D', 'T')[0]), len(calls))
        AF.sia_pages = lambda data, today=None: ([], ['one refusal'])
        out['refused'] = (AF.enr51_pages('D', 'T')[1], len(calls))
        AF.sia_pages = lambda data, today=None: (five, ['one sentence of the take'])
        out['error'] = (len(AF.enr51_pages('D', 'T')[0]), len(calls))
    finally:
        for k, v in saved.items():
            setattr(AF, k, v)
        if kept is None:
            sys.modules.pop('aero_eaip_html', None)
        else:
            sys.modules['aero_eaip_html'] = kept
    c.eq(out['on'], (['enr51.json', 'enr17.json'] + [f['name'] for f in five] + ['read.geojson'], ['one sentence'], [('D', 'T')]), 'the five files rendered: the reading is called ONCE with the folder and the day, and its files and sentence join the answer', what='on')
    c.eq((out['three'], out['refused'], out['error']), ((5, 0), (['one refusal'], 0), (7, 0)), 'fewer than five files, a refusal of the take, an error of the take: the reading is never called', what='not called')


@case('K2405', "the priority of the children of the launcher has TWO regimes (the ergonomist, 22 Dec 2026, conditions C1–C5 of Sécurisation): LOW (IDLE, nice 19) for everything by default — an automatic read, the queue of the launcher, a thread that a gesture starts, a second gesture while one holds the priority, the OCR even for a gesture, a request that SAYS it is a gesture (a field, an environment variable) — and ONE notch above (BELOW_NORMAL, nice 10) only for the read of the chart that the pilot CLICKED: the fast channel opens `low_priority.gesture()` around a read of rank 0 and nothing else does; the decision stays in tools/low_priority.py (K437)",
      'K', static=True, tags=('launcher', 'charts'),
      rule="the ergonomist 22 Dec 2026 and Sécurisation: C1 the constant in low_priority.py only; C2 the gesture comes from the code path of the launcher (the gesture place of the fast channel), never from a request field, a file name or an environment variable, any doubt = IDLE; C3 one at a time, held by the launcher; C4 cpu_budget and threads_env unchanged; C5 gesture → BELOW_NORMAL, automatic → IDLE, a request that says « gesture » without the route → IDLE, POSIX nice 10 / 19; the OCR stays IDLE even for a gesture")
def k2405(c):
    import importlib
    import os
    import subprocess
    J, _ = _imports()
    sys.path.insert(0, str(ROOT / 'tools'))
    LP = importlib.import_module('low_priority')
    G = importlib.import_module('pdf_guard')
    nt = os.name == 'nt'
    LOW, UP, NORMAL = (0x40, 0x4000, 0x20) if nt else (19, 10, 0)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        folder = Path(td)
        script = folder / 'who.py'
        script.write_text("import json, os, sys\nif os.name == 'nt':\n    import ctypes\n    k = ctypes.windll.kernel32\n    k.GetCurrentProcess.restype = ctypes.c_void_p\n    k.GetPriorityClass.argtypes = [ctypes.c_void_p]\n    p = int(k.GetPriorityClass(k.GetCurrentProcess()))\nelse:\n    p = os.nice(0)\njson.dump({'prio': p}, open(sys.argv[1], 'w'))\n", encoding='utf-8')
        ocr = folder / 'pdf_ocr_words_child.py'
        ocr.write_text(script.read_text(encoding='utf-8'), encoding='utf-8')
        who = lambda path=script: G._run_child(lambda out: [out], 60, G.MEMORY_LIMIT, str(path))['prio']
        outside = who()
        with LP.gesture() as held:
            inside, in_ocr = who(), who(ocr)
            plain = LP.popen_args({'creationflags': 0}).get('creationflags') if nt else None      # any other caller of popen_args (the headless browser, the aircraft scripts, the weather) inside a gesture: no `up`, so LOW
            with LP.gesture():      # a gesture inside a gesture of the same thread keeps the flag and gives it back
                nested = who()
            still = who()
            seen = {}
            other = threading.Thread(target=lambda: seen.update(second=who(), claimed=LP.raised(), took=LP.gesture().__enter__()))      # another thread: a second gesture while this one holds the priority, and a thread of nobody
            other.start()
            other.join(30)
            child_thread = []
            t = threading.Thread(target=lambda: child_thread.append(who()))      # a thread started FROM the gesture does not inherit it
            t.start()
            t.join(30)
        slow = folder / 'slow.py'
        slow.write_text('import time\ntime.sleep(0.8)\n' + script.read_text(encoding='utf-8'), encoding='utf-8')
        PP = importlib.import_module('pdf_pool')

        def pooled():
            got = []
            PP.collect(['a', 'b', 'c'], lambda key, cancel: who(slow), lambda key, answer: got.append(answer) or True, workers=3)
            return sorted(got)
        pool_in = None
        with LP.gesture():      # the read of a gesture that takes the pool: the children of the pool threads, ONE of them at a time, one notch above
            pool_in = pooled()
        pool_out = pooled()      # the same pool, not started by a gesture: all LOW
        after = who()
        os.environ['SOG_GESTURE'] = '1'
        try:
            said = who()      # an environment variable that says « gesture »: nothing
        finally:
            os.environ.pop('SOG_GESTURE', None)
        c.eq((pool_in, pool_out), (sorted([UP, LOW, LOW]), [LOW, LOW, LOW]), 'the pool of the reading of a gesture (the real path of a chart: pdf_pool threads): ONE child at a time is raised, the others stay LOW; the same pool outside a gesture: all LOW', what='pool')
        c.eq((plain, nested, still), ((0x40 if nt else None), UP, UP), 'inside a gesture, `popen_args()` without `up` (the other heavy callers) stays LOW; a nested gesture of the same thread keeps the raised priority and the outer one still has it afterwards', what='opt-in')
        c.eq((outside, inside, in_ocr, after, said), (LOW, UP, LOW, LOW, LOW), 'an ordinary child is LOW; inside a gesture it is one notch above; the OCR stays LOW even there; after the gesture and with an environment variable that says « gesture »: LOW again', what='children')
        c.eq((held, seen.get('second'), seen.get('claimed'), seen.get('took'), child_thread), (True, LOW, False, False, [LOW]), 'ONE gesture at a time (the second one does not hold the priority and keeps LOW), a thread that is not the gesture or that it started has LOW', what='one at a time')
        c.ok(UP != NORMAL and (UP > LOW if nt else UP < LOW), '', 'the raised priority is still below NORMAL (Windows BELOW_NORMAL 0x4000, POSIX nice 10)')
        c.eq((LP.cpu_budget(), sorted({LP.threads_env({})[k] for k in LP.THREAD_VARS})), (max(1, (os.cpu_count() or 2) // 2), [str(max(1, (os.cpu_count() or 2) // 2))]), 'the budget of cores and the threads of the libraries are unchanged', what='budget')
    J.load_verbs()
    check = J.REGISTRY[('base', 'charts-build')][1]
    sha = lambda ch: ch * 64
    marks, hold, lock = {}, {}, threading.Lock()

    def fn(job, a, ctx):
        mark = a['again'][0]
        with lock:
            marks[mark] = LP.raised()
            ev = hold.setdefault(mark, threading.Event())
        ev.wait(10)
        return {'ok': True}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = str(Path(td) / 'data')
        Path(data).mkdir(parents=True, exist_ok=True)
        jobs = J.Jobs({('base', 'charts-build'): (fn, check)}, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        go = lambda ch, **extra: jobs.start('base', 'charts-build', {'kept': True, 'again': sha(ch), **extra})
        try:
            go('a', auto=True)
            go('b')      # a click
            c.ok(_lane_until(lambda: set(marks) == {'a', 'b'}, 2.0), marks, 'the two reads start', what='started')
            go('c')      # a second click while the first holds the priority
            time.sleep(0.4)
            hold['a'].set()      # the automatic read ends: the place frees while the first click still holds the priority
            c.ok(_lane_until(lambda: 'c' in marks, 3.0), marks, 'the second click starts when a place frees', what='second started')
            c.eq({k: marks[k] for k in 'abc' if k in marks}, {'a': False, 'b': True, 'c': False}, 'an automatic read runs LOW; the click runs raised; a second click that starts while the first holds the priority runs LOW (ONE at a time, held by the launcher)', what='lane')
        finally:
            for ch in 'abc':
                hold.setdefault(ch, threading.Event()).set()
            time.sleep(0.5)
    tools = ROOT / 'tools'
    using = sorted(str(p.relative_to(tools)) for p in tools.rglob('*.py') if p.name != 'low_priority.py' and '__pycache__' not in p.parts and 'low_priority.gesture(' in p.read_text(encoding='utf-8', errors='replace'))
    c.eq(using, ['regen_fast.py'], 'only the fast channel opens a gesture (the route of the pilot\'s click): no other file of tools/ raises a priority', what='one caller')


# ---------------------------------------------------------------------------------------------------------------- the reading of the charts asks no origin site (alpha 7)
_NN_NET = ('urllib.request', 'http.client', 'http.server', 'socket', 'ssl', 'ftplib', 'smtplib', 'socketserver', 'requests', 'urllib3', 'telnetlib', 'imaplib', 'poplib', 'xmlrpc.client', 'webbrowser', 'asyncio')
_NN_LOCAL = ('outbound', 'aero_fetch', 'net_hosts', 'net_guard', 'net_relay', 'device_access')      # the network modules of tools/; chart_cache, proc_sia and regen_jobs are GATES (below), not listed here
_NN_CALLS = ('urlopen', 'build_opener', 'install_opener', 'urlretrieve', 'create_connection', 'create_default_context', 'wrap_socket', 'HTTPConnection', 'HTTPSConnection', 'getaddrinfo', 'gethostbyname', 'gethostbyname_ex', 'SMTP', 'SMTP_SSL', 'FTP', 'FTP_TLS')
_NN_DYNAMIC = ('__import__', 'import_module', 'run_path', 'run_module')
_NN_CHAIN = ('regen/base_charts.py', 'aero_charts.py', 'aero_chart_local.py', 'aero_chart_native.py', 'aip_capture.py', 'pdf_guard.py', 'pdf_pool.py', 'aero_traces.py', 'eaip_fr_package.py', 'chart_commit.py', 'charts_queue.py',
             'chart_keep.py', 'pdf_vac_child.py', 'pdf_iac_child.py', 'pdf_adc_child.py', 'pdf_geo_child.py', 'pdf_child.py')      # the chain of base/charts-build (regen/base_charts.build), by the names of the brief; TOOL_FILES (aero_chart_local) is added to it
# The modules that import a network module (or a dynamic import: proc_pdf) and that the chain reaches for PURE things only: { module: (the files that may import it, the attributes they may take) }. Each attribute is checked pure in the module itself (no network name
# in its code nor in what it calls in the same module). chart_keep takes three names of chart_cache and nothing else: the rest of chart_cache (prepare, serve, post: the gestures of the click and of the download) is never reached.
_NN_GATES = {'chart_cache': ({'chart_keep'}, {'split', 'FILE_MAX', 'FREE_MIN'}),
             'proc_sia': ({'aero_chart_local', 'chart_points', 'eaip_fr_package'}, {'MENU_NAME', 'cache_complete', 'icao_list', 'local_cycle', 'region_of', 'CYCLE_DIR', 'ICAO_RE', 'VAC_INDEX', 'page_name', 'pdf_names', 'procedure_files'}),
             'regen_jobs': ({'base_charts'}, {'Cancelled', 'clean_error', 'merge_pending', 'shielded'}),
             'chart_catalogue': ({'aero_charts'}, {'families'}),
             'proc_pdf': ({'eaip_fr_package'}, {'safe_path'}),      # proc_pdf starts a child that imports the module it is given (`_child`): the chain takes safe_path only, never `limited`
             'aip.readers': ({'sources'}, {'known', 'DATERS'})}      # the profiles of the sources (aero_cycles → aip.sources) check their reader against the closed table; `load` imports a module of that table by name, and a legacy one of them (airnav_eaip) holds a capture that asks a site: never taken


def _nn_net(name):
    return any(name == m or name.startswith(m + '.') for m in _NN_NET) or name.split('.')[0] in _NN_LOCAL


def _nn_dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    return '.'.join([node.id] + parts[::-1]) if isinstance(node, ast.Name) and parts else None


def _nn_parents(tree):
    parent = {}
    for n in ast.walk(tree):
        for ch in ast.iter_child_nodes(n):
            parent[ch] = n
    return parent


def _nn_gate_uses(tree, gate):
    """(imported, attributes taken, bad uses) of the module `gate` in this tree: `import gate [as X]` (the scope of the function that imports it) and `from gate import a`; the alias used as a value, `*`: bad."""
    parent = _nn_parents(tree)

    def scope(n):
        while n in parent:
            n = parent[n]
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.Module)):
                return n
        return None
    aliases, attrs, bad, imported = {}, set(), [], False
    pkg, _, leaf = gate.rpartition('.')      # a gate of a package (`aip.readers`) is taken by `from aip import readers [as X]`
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == gate:
                    imported = True
                    aliases.setdefault(scope(n), set()).add(a.asname or a.name)
        elif isinstance(n, ast.ImportFrom) and n.module == gate and not n.level:
            imported = True
            for a in n.names:
                attrs.add(a.name) if a.name != '*' else bad.append('*')
        elif isinstance(n, ast.ImportFrom) and pkg and n.module == pkg and not n.level:
            for a in n.names:
                if a.name == leaf:
                    imported = True
                    aliases.setdefault(scope(n), set()).add(a.asname or a.name)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            s, names = scope(n), set()
            while True:
                names |= aliases.get(s, set())
                if s is None or s not in parent:
                    break
                s = scope(s)
            if n.id in names:
                p = parent.get(n)
                if isinstance(p, ast.Attribute) and p.value is n:
                    attrs.add(p.attr)
                elif not isinstance(p, ast.Import):
                    bad.append(n.id)
    return imported, attrs, bad


def _nn_pure(tree, attr):
    """The network names that the attribute `attr` of a module reaches in that module (its code and what it names in the same module); [('absent', attr)] when it does not exist."""
    top = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top.setdefault(n.name, []).append(n)
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        top.setdefault(x.id, []).append(n)
    bound = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            bound |= {(a.asname or a.name) for a in n.names if '.' not in a.name and _nn_net(a.name)}
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            bound |= {(a.asname or a.name) for a in n.names if _nn_net(n.module) or _nn_net(f'{n.module}.{a.name}')}
    seen, todo, bad = set(), [attr], []
    while todo:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        if a not in top:
            bad.append(('absent', a))
            continue
        for node in top[a]:
            for x in ast.walk(node):
                if isinstance(x, ast.Name):
                    if x.id in bound or x.id in _NN_CALLS:
                        bad.append((a, x.id))
                    elif x.id in top:
                        todo.append(x.id)
                elif isinstance(x, ast.Attribute) and (x.attr in _NN_CALLS or _nn_net(_nn_dotted(x) or '-')):
                    bad.append((a, x.attr))
    return bad


def _nn_cut(tree, entries):
    """The part of a module that runs when only the functions `entries` are called (a module that holds a verb with a network beside the one the reading queues): every statement of the module that is not a def or a class (they run at import, shallow: a name they
    mention does not make a def reachable), and the defs, classes and assignments reachable BY NAME from the entries. (a tree of that part, the names reached)."""
    top = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top.setdefault(n.name, []).append(n)
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        top.setdefault(x.id, []).append(n)
    reached, todo = set(), list(entries)
    while todo:
        a = todo.pop()
        if a in reached or a not in top:
            continue
        reached.add(a)
        todo += [x.id for node in top[a] for x in ast.walk(node) if isinstance(x, ast.Name)]
    keep = [n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    keep += [n for a in sorted(reached) for n in top[a] if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n not in keep]
    return ast.Module(body=keep, type_ignores=[]), reached


def _nn_scan(root, over=None, gates=None, extra=(), entries=None, reach=None):
    """The closed set of the reading of the charts, from its roots, by `ast` (late imports included, packages followed: `from aip import sources`): (problems, the files reached, { gate: the attributes taken }). `over`: { file: text } replaces or adds a source in memory (the red proof).
    `extra`: more roots; `entries`: { file: the functions called }, the file is then read only for what those reach (_nn_cut), and `reach` (a dict) receives { file: the names reached }."""
    over, gates, entries = over or {}, gates or _NN_GATES, entries or {}
    tools = root / 'tools'

    def text(rel):
        return over[rel] if rel in over else (tools / rel).read_text(encoding='utf-8') if (tools / rel).is_file() else None

    def find(name):
        path, head = name.replace('.', '/'), name.split('.')[0]
        return next((r for r in (f'{path}.py', f'{path}/__init__.py') + ((f'report-vfr/{name}.py', f'regen/{name}.py') if name == head else ()) if text(r) is not None), None)
    problems, seen, taken = [], {}, {g: set() for g in gates}
    local = ast.literal_eval(next(n.value for n in ast.parse(text('aero_chart_local.py')).body if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'TOOL_FILES' for t in n.targets)))
    todo = list(_NN_CHAIN) + ['/'.join(p) for p in local] + list(extra)
    for rel in todo:
        if text(rel) is None:
            problems.append(f'{rel}: a file of the chain is missing')
    while todo:
        rel = todo.pop()
        if rel in seen or text(rel) is None:
            continue
        tree = seen[rel] = ast.parse(text(rel))
        if rel in entries:
            tree, got = _nn_cut(tree, entries[rel])
            seen[rel] = tree
            if reach is not None:
                reach[rel] = got
        stem = rel.rsplit('/', 1)[-1][:-3]
        for n in ast.walk(tree):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else ([n.module] + [f'{n.module}.{a.name}' for a in n.names] if n.module else []) if isinstance(n, ast.ImportFrom) and not n.level else []
            for m in mods:
                if _nn_net(m):
                    problems.append(f'{rel}: imports the network module {m}')
                elif m not in gates and m.split('.')[0] not in gates and find(m):
                    todo.append(find(m))
            if isinstance(n, ast.Attribute) and _nn_net(_nn_dotted(n) or '-'):
                problems.append(f'{rel}: names {_nn_dotted(n)}')
            if isinstance(n, (ast.Name, ast.Attribute)) and (getattr(n, 'id', None) or n.attr) in _NN_CALLS + _NN_DYNAMIC:
                problems.append(f'{rel}: names {getattr(n, "id", None) or n.attr}')
        for gate, (importers, allowed) in gates.items():
            imported, attrs, bad = _nn_gate_uses(tree, gate)
            if imported and stem not in importers:
                problems.append(f'{rel}: imports {gate}, which only {sorted(importers)} may')
            taken[gate] |= attrs
            problems += [f'{rel}: takes {gate}.{a}, outside {sorted(allowed)}' for a in sorted(attrs - allowed)] + [f'{rel}: uses {gate} as a value ({b})' for b in bad]
    for gate, (importers, allowed) in gates.items():
        tree = ast.parse(text(find(gate)))
        problems += [f'{gate}.{a}: reaches {b}' for a in sorted(allowed) for b in _nn_pure(tree, a)]
    return sorted(set(problems)), sorted(seen), taken


@case('K2847', 'The reading of the charts that the launcher queues after an update (cause readers-changed: `Jobs._queue_stale_charts`, base/charts-build, regen/base_charts.build) asks NO site of origin: by `ast`, on the closed set of its files (the chain, TOOL_FILES of aero_chart_local, and every module they import, '
      'late imports included), no network module is imported nor named (urllib.request, http.client, socket, ssl, outbound, aero_fetch, net_hosts…), no call of the network is named (urlopen, create_connection, getaddrinfo…), and the modules that import the network and that the chain reaches '
      '(chart_cache from chart_keep, proc_sia, regen_jobs, chart_catalogue, proc_pdf) are reached for a closed list of attributes, each one pure in its own module; red by simulation: an `import urllib.request`, an `urlopen`, a new module that imports socket, a widened list',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist (alpha 7, release sheet, 23 Dec 2026): the new print of the readers makes the launcher read every chart of the workstation again at the first start, and that reading must make no request to a site of origin (it reads PDFs that are already on the disk)')
def k2847(c):
    tools = c.root / 'tools'
    problems, closure, taken = _nn_scan(c.root)
    c.eq(problems, [], 'the reading of the charts imports and calls nothing of the network, and reaches the gates (modules that import the network) only by their closed lists of pure attributes', what='clean')
    held = {rel for rel in _NN_CHAIN} | {'/'.join(p) for p in ast.literal_eval(next(n.value for n in ast.parse((tools / 'aero_chart_local.py').read_text(encoding='utf-8')).body if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'TOOL_FILES' for t in n.targets)))}
    c.eq(sorted(held - set(closure)), [], 'the closed set is at least the chain and TOOL_FILES (derived from aero_chart_local, never copied) and it grows by itself with every module they import', what='complete')
    c.ok(len(closure) > len(held) and 'safe_json.py' in closure, len(closure), 'the closure reached more files than the roots (the imports of the imports)', what='closure')
    base = (tools / 'regen' / 'base_charts.py').read_text(encoding='utf-8')
    c.ok("('base', 'charts-build'): (build, check_build)" in base and "k = ('base', 'charts-build')" in (tools / 'regen_jobs.py').read_text(encoding='utf-8').split('def _queue_stale_charts', 1)[1][:900], '', 'the entry that this case guards is the one the launcher queues: _queue_stale_charts → base/charts-build → base_charts.build', what='entry')
    c.eq(taken['chart_cache'], {'split', 'FILE_MAX', 'FREE_MIN'}, 'chart_keep takes exactly three names of chart_cache: the address split and the two bounds', what='chart_cache')
    c.ok(taken['regen_jobs'] == _NN_GATES['regen_jobs'][1] and taken['proc_sia'] <= _NN_GATES['proc_sia'][1], {k: sorted(v) for k, v in taken.items()}, 'the names taken from regen_jobs and proc_sia are in their lists (the others are in the check above)', what='gates')

    def red(why, needle, over, gates=None):
        got = _nn_scan(c.root, {k: (tools / k).read_text(encoding='utf-8') + v if (tools / k).is_file() else v for k, v in over.items()}, gates)[0]
        c.ok(any(needle in p for p in got), got[:4], f'RED: {why}', what=why[:40])
    red('an import of urllib.request in a child of the readers', 'imports the network module urllib.request', {'pdf_vac_child.py': '\nimport urllib.request\n'})
    red('an import of urllib.request from a late import in the builder of the chain', 'imports the network module urllib.request', {'regen/base_charts.py': '\ndef _late():\n    import urllib.request\n'})
    red('an urlopen in the native reader', 'names urlopen', {'aero_chart_native.py': '\ndef _later(u):\n    return urlopen(u)\n'})
    red('a `from urllib import request` in the builder', 'imports the network module urllib.request', {'regen/base_charts.py': '\nfrom urllib import request\n'})
    red('http.client reached by an attribute chain', 'names http.client', {'aip_capture.py': '\nimport http\n\n\ndef _x():\n    return http.client.HTTPSConnection\n'})
    red('a socket in the guard of the children', 'imports the network module socket', {'pdf_guard.py': '\nimport socket\n'})
    red('outbound imported by the traces', 'imports the network module outbound', {'aero_traces.py': '\nimport outbound\n'})
    red('a getaddrinfo called by a reader of the VAC', 'names getaddrinfo', {'report-vfr/vac_parser.py': '\ndef _x(h):\n    return socket_probe.getaddrinfo(h, 80)\n'})
    red('a dynamic import', 'names __import__', {'pdf_pool.py': '\n_x = __import__("urllib.request")\n'})
    red('a NEW module that the chain imports and that opens a socket (the set grows with the imports)', 'pdf_net_probe.py: imports the network module socket', {'pdf_net_probe.py': 'import socket\n', 'pdf_guard.py': '\nimport pdf_net_probe\n'})
    red('chart_keep takes another name of chart_cache (the gesture of the download)', 'takes chart_cache.post', {'chart_keep.py': '\ndef _x(h):\n    return chart_cache.post(h, b"")\n'})
    red('chart_keep takes another name of chart_cache by `from … import`', 'takes chart_cache.prepare', {'chart_keep.py': '\nfrom chart_cache import prepare\n'})
    red('chart_cache imported by another file of the chain', 'imports chart_cache', {'aero_charts.py': '\nimport chart_cache\n'})
    red('a name of proc_sia outside its list', 'takes proc_sia.download_aerodrome', {'aero_chart_local.py': '\ndef _x():\n    import proc_sia as S\n    return S.download_aerodrome\n'})
    red('the alias of a gate passed as a value', 'uses chart_cache as a value', {'chart_keep.py': '\n_ALL = chart_cache\n'})
    red('a name of regen_jobs outside its list', 'takes regen_jobs.fetch', {'regen/base_charts.py': '\ndef _x():\n    import regen_jobs\n    return regen_jobs.fetch\n'})
    # the list widened by someone: the module is read again, and a name that reaches the network is red even if the list says it is allowed
    wide = {**_NN_GATES, 'chart_cache': (_NN_GATES['chart_cache'][0], _NN_GATES['chart_cache'][1] | {'prepare', 'post'})}
    red('the exemption of chart_cache widened to prepare and post: they reach the network in their own module', 'chart_cache.post: reaches', {'chart_keep.py': '\ndef _x(h):\n    return chart_cache.post(h, b"")\n'}, wide)
    red('a function allowed in proc_sia that gains an urlopen', 'proc_sia.page_name: reaches', {'proc_sia.py': '\ndef page_name(icao):\n    return urlopen(icao)\n'})


# ---------------------------------------------------------------------------------------------------------------- what the reading of the charts queues by itself asks no origin site either (alpha 7)
_NN_GIT = ('push', 'pull', 'clone', 'ls-remote', 'remote', 'submodule', 'lfs')      # the sub-commands of git that talk to another machine: the commit of the outputs (regen_jobs.commit_outputs, the unstage of the verb) uses `add`, `diff`, `commit`, `rev-parse` and `reset`, never one of these
_NN_VFR_GATES = {**_NN_GATES, 'regen_jobs': ({'base_charts', 'vfr'}, _NN_GATES['regen_jobs'][1] | {'TRIGRAM', 'commit_outputs'})}      # the verb vfr/build takes two more names of the base of the launcher: the shape of a trigram and the one local commit


def _nn_hooks(root, over=None):
    """What the launcher runs at the end of a job, derived from the files and never written here: (the file of the module that `Jobs._follow_up` imports by name, the function it calls, the verb vfr/build's function, the other functions of the verbs of that module)."""
    tools, over = root / 'tools', over or {}
    text = lambda rel: over[rel] if rel in over else (tools / rel).read_text(encoding='utf-8')
    follow = next(n for n in ast.walk(ast.parse(text('regen_jobs.py'))) if isinstance(n, ast.FunctionDef) and n.name == '_follow_up')
    hook = next(n for n in ast.walk(follow) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'attr', '') == 'import_module' and n.value.args and isinstance(n.value.args[0], ast.Constant))
    rel = hook.value.args[0].value.replace('.', '/') + '.py'
    verbs = next(n.value for n in ast.parse(text(rel)).body if isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'VERBS' for t in n.targets))
    fns = {ast.literal_eval(k): v.elts[0].id for k, v in zip(verbs.keys, verbs.values)}
    return rel, hook.attr, fns[('vfr', 'build')], sorted(f for k, f in fns.items() if k != ('vfr', 'build'))


def _nn_git(root, over=None, reach=None):
    """The words of git that talk to another machine, found as strings in the part of vfr.py that the reading reaches and in regen_jobs.commit_outputs AND every function of regen_jobs.py that it calls by name (transitively: the body moved to `_commit` once, the next move must not blind the check): [] when none. Each is named by the function that holds the word."""
    tools, over = root / 'tools', over or {}
    text = lambda rel: over[rel] if rel in over else (tools / rel).read_text(encoding='utf-8')
    cut, _ = _nn_cut(ast.parse(text('regen/vfr.py')), reach or ())
    fns = {n.name: n for n in ast.parse(text('regen_jobs.py')).body if isinstance(n, ast.FunctionDef)}
    seen, todo = [], ['commit_outputs']
    while todo:
        name = todo.pop(0)
        if name in seen:
            continue
        seen.append(name)      # a KeyError here is the failure wanted: the commit of the outputs is no longer a function of the module
        todo += sorted({x.id for x in ast.walk(fns[name]) if isinstance(x, ast.Name) and x.id in fns})
    return sorted({f'{where}: git {x.value}' for where, tree in [('vfr.py', cut)] + [(f'regen_jobs.{n}', fns[n]) for n in seen] for x in ast.walk(tree) if isinstance(x, ast.Constant) and x.value in _NN_GIT})


def _nn_queues(td, start, hook=None):
    """The jobs that the end of a job queues BY ITSELF, played through the real `Jobs._follow_up` (with the real hook of regen/vfr.py, or `hook`: a module standing for it) on an invented tree (the VAC of two aerodromes at the cache, a trigram known), from `start`
    and from what it queues in turn, every end that can happen (done with and without `chartsNext`, error; with no argument and with the arguments of a vfr/build). (the keys reached, { key: the keys it queues })."""
    J, _ = _imports()
    J.load_verbs()
    V = importlib.import_module('regen.vfr')
    data, cycle = Path(td) / 'data', V.cycle_in_force()
    cards = Path(V.cache_dir(str(data), cycle))
    cards.mkdir(parents=True)
    (data / 'sia' / 'vfr').mkdir(parents=True)
    for k in ('LFAA', 'LFAB'):
        (cards / f'AD-2.{k}.pdf').write_bytes(b'%PDF-1.4 invented')
    jobs = J.Jobs(dict(J.REGISTRY), ctx={'data': str(data), 'secrets': str(data)}, min_gap={}, auto_resume=False)
    jobs.last_author = 'TST'
    kept = sys.modules.get('regen.vfr')
    if hook is not None:
        sys.modules['regen.vfr'] = hook
    try:
        reached, todo, edges = set(), [start], {}
        while todo:
            key = todo.pop()
            if key in reached:
                continue
            reached.add(key)
            edges[key] = set()
            for state, res in (('done', {'ok': True}), ('done', {'ok': True, 'chartsNext': True}), ('error', {'ok': False})):
                for args in ({}, {'cycle': cycle, 'icaos': ['LFAA']}):
                    jobs.queue.clear()
                    jobs.vfr_skip.clear()
                    jobs._follow_up(types.SimpleNamespace(data={'set': key[0], 'verb': key[1], 'state': state, 'args': args, 'result': res}, author='TST', auto=True))
                    edges[key] |= {e['key'] for e in jobs.queue}
            todo += sorted(edges[key])
    finally:
        if hook is not None:
            sys.modules['regen.vfr'] = kept
    return reached, edges


@case('K2919', 'What the reading of the charts queues BY ITSELF asks no origin site either (alpha 7, release sheet: « sans rien retélécharger »): at its end the launcher queues vfr/build for the aerodromes whose points are not built (regen/vfr.after_job) and nothing else; by the real `Jobs._follow_up` on an invented tree the closure of what '
      'a finished base/charts-build queues is exactly base/charts-build and vfr/build (never vfr/fetch, never an AUTO_OK verb that asks a site: ground/fetch, base/update, proc/eaip-fetch); by `ast` the closed set of the files that vfr/build runs (regen/vfr.py read for the verb and the hook only, vfr_import, report-vfr/vfr_core, and every module they import, packages included) imports and names no network, '
      'the commit is local (no push, pull, clone, remote), the fetch of the same module is not reachable; red by simulation: an `import urllib.request` in vfr_import, an `urlopen` in vfr_core, a build that calls fetch or a download, a hook that queues vfr/fetch or ground/fetch, a commit that pushes',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist (alpha 7, release sheet, 23 Dec 2026): « sans rien retélécharger » is for everything the new reading of the charts starts alone, not the reading only (at its end vfr/build is queued for the aerodromes whose VAC just arrived)')
def k2919(c):
    tools = c.root / 'tools'
    rel, hook, build, others = _nn_hooks(c.root)
    c.eq((rel, hook, build, 'fetch' in others), ('regen/vfr.py', 'after_job', 'build', True), 'the hook of the end of a job and the verb vfr/build are derived from regen_jobs._follow_up and the VERBS of the module it imports; the same module holds the verb that asks a site (vfr/fetch)', what='derived')
    reach = {}
    problems, closure, taken = _nn_scan(c.root, None, _NN_VFR_GATES, (rel,), {rel: (hook, build)}, reach)
    c.eq(problems, [], 'the files that the reading and vfr/build run import and name nothing of the network, and reach the gates only by their closed lists of pure attributes', what='clean')
    c.ok({'vfr_import.py', 'report-vfr/vfr_core.py', 'aero_cycles.py', 'pdf_guard.py', 'aip/sources.py'} <= set(closure) and rel in closure, len(closure), 'the closure holds what vfr/build loads (the compiler, the control, the cycle, the reader of the PDF), and a package (aip: the profiles of aero_cycles)', what='closure')
    c.eq(sorted(set(others) & reach[rel]), [], 'the part of regen/vfr.py that runs does not reach the other verbs of the module (the fetch, the purge, the status)', what='no fetch')
    c.ok({'fetch', '_get', 'GET'}.isdisjoint(reach[rel]) and {hook, build} <= reach[rel], sorted(reach[rel] & {'fetch', '_get', 'GET'}), 'the download (fetch, its helper _get, the replaceable GET) is not reached from the hook nor from vfr/build', what='download')
    c.eq(_nn_git(c.root, None, reach[rel]), [], 'the commit of the points (the module and regen_jobs.commit_outputs) uses no git sub-command that talks to another machine', what='git')
    c.eq(taken['regen_jobs'], _NN_VFR_GATES['regen_jobs'][1], 'the names taken from regen_jobs by base_charts and by regen/vfr.py together are exactly the list, each one pure in its own module', what='regen_jobs')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        reached, edges = _nn_queues(td, ('base', 'charts-build'))
        c.eq(reached, {('base', 'charts-build'), ('vfr', 'build')}, 'what a finished chart reading queues, and what that queues in turn: the chart reading and vfr/build, nothing else (not vfr/fetch, not ground/fetch, base/update, proc/eaip-fetch)', what='closure of the queue')
        c.eq(edges, {('base', 'charts-build'): {('vfr', 'build')}, ('vfr', 'build'): {('vfr', 'build')}}, 'the chart reading queues vfr/build; vfr/build queues vfr/build (the next batch) and nothing else', what='edges')
    pol = importlib.import_module('regen_policy')
    c.eq(sorted(pol.PERSIST_QUEUE), [('base', 'charts-build')], 'the queue kept from one start of the launcher to the next holds the chart reading and nothing else', what='persist')

    class Full(str):      # a whole source (a line of it replaced), against the text that red() adds at the end of the file
        pass

    def over(rel_, old, new):
        got = (tools / rel_).read_text(encoding='utf-8')
        assert got.count(old) == 1, (rel_, old)
        return {rel_: Full(got.replace(old, new))}

    def red(why, needle, mods, gates=None):
        got = _nn_scan(c.root, {k: v if isinstance(v, Full) or not (tools / k).is_file() else (tools / k).read_text(encoding='utf-8') + v for k, v in mods.items()}, gates or _NN_VFR_GATES, (rel,), {rel: (hook, build)})[0]
        c.ok(any(needle in p for p in got), got[:4], f'RED: {why}', what=why[:40])
    red('an import of urllib.request in the control of vfr/build', 'vfr_import.py: imports the network module urllib.request', {'vfr_import.py': '\nimport urllib.request\n'})
    red('an urlopen in the compiler', 'names urlopen', {'report-vfr/vfr_core.py': '\ndef _later(u):\n    return urlopen(u)\n'})
    red('a late import of http.client in the compiler', 'imports the network module http.client', {'report-vfr/vfr_core.py': '\ndef _later():\n    import http.client\n'})
    red('a NEW module that vfr_import imports and that opens a socket', 'vfr_net_probe.py: imports the network module socket', {'vfr_net_probe.py': 'import socket\n', 'vfr_import.py': '\nimport vfr_net_probe\n'})
    red('the module of the cycle imports the network', 'aero_cycles.py: imports the network module socket', {'aero_cycles.py': '\nimport socket\n'})
    red('a module of the package of the profiles imports the network', 'aip/sources.py: imports the network module urllib.request', {'aip/sources.py': '\nimport urllib.request\n'})
    red('the profiles take the loader of the readers (the closed table imports a module by name)', 'takes aip.readers.load', {'aip/sources.py': '\ndef _x(p):\n    from aip import readers\n    return readers.load(p)\n'})
    red('vfr/build calls the download of the same module', 'regen/vfr.py: imports proc_sia', over('regen/vfr.py', "    view.set(state='building', total=3)\n", "    view.set(state='building', total=3)\n    fetch(job, args, ctx)\n"))
    red('vfr/build takes a download of the base of the launcher', 'takes regen_jobs.download', over('regen/vfr.py', "    view.set(state='building', total=3)\n", "    view.set(state='building', total=3)\n    regen_jobs.download('x', 1)\n"))
    red('the hook calls the replaceable GET', 'takes regen_jobs.download', over('regen/vfr.py', "    nxt, state = ('vfr', 'build'), job.data.get('state')\n", "    nxt, state = ('vfr', 'build'), job.data.get('state')\n    GET('x')\n"))
    red('a name of regen_jobs outside the lists', 'takes regen_jobs.chart_names', over('regen/vfr.py', "    view.set(state='building', total=3)\n", "    view.set(state='building', total=3)\n    regen_jobs.chart_names(ctx)\n"))
    red('a name of regen_jobs that gains an urlopen in its own module', 'regen_jobs.commit_outputs: reaches', over('regen_jobs.py', "        a = run('add', '--', *paths)\n", "        a = run('add', '--', *paths)\n        urlopen('x')\n"))
    git = _nn_git(c.root, over('regen_jobs.py', "        h = run('rev-parse', 'HEAD')\n", "        h = run('push')\n"), reach[rel])
    c.ok(git == ['regen_jobs._commit: git push'], git, 'RED: a push in the function that the commit of the outputs calls (the body of the commit lives there)', what='git push')
    git = _nn_git(c.root, over('regen_jobs.py', "    data, git_cmd, git_env = ctx.get('data'), ctx.get('git_cmd'), ctx.get('git_env', dict)\n", "    data, git_cmd, git_env = ctx.get('data'), ctx.get('git_cmd'), ctx.get('git_env', dict)\n    git_cmd('push')\n"), reach[rel])
    c.ok(git == ['regen_jobs.commit_outputs: git push'], git, 'RED: a push in commit_outputs itself', what='git push own')
    git = _nn_git(c.root, over('regen/vfr.py', "        subprocess.run(git('-C', data, 'reset', '-q', '--', *rels)", "        subprocess.run(git('-C', data, 'pull', '--', *rels)"), reach[rel] | {'_unstage'})
    c.ok(git == ['vfr.py: git pull'], git, 'RED: a pull in the unstage of the verb', what='git pull')
    wide = {**_NN_VFR_GATES, 'regen_jobs': (_NN_VFR_GATES['regen_jobs'][0], _NN_VFR_GATES['regen_jobs'][1] | {'download'})}
    red('the list of regen_jobs widened to download: it asks a site in its own module', 'regen_jobs.download: reaches', over('regen/vfr.py', "    view.set(state='building', total=3)\n", "    view.set(state='building', total=3)\n    regen_jobs.download('x', 1)\n"), wide)
    src = (tools / 'regen' / 'vfr.py').read_text(encoding='utf-8')
    for other in (('vfr', 'fetch'), ('ground', 'fetch'), ('proc', 'eaip-fetch')):
        old = "    nxt, state = ('vfr', 'build'), job.data.get('state')\n"
        assert src.count(old) == 1
        mod = types.ModuleType('regen.vfr')
        mod.__file__ = str(tools / 'regen' / 'vfr.py')
        exec(compile(src.replace(old, f"    nxt, state = {other!r}, job.data.get('state')\n"), mod.__file__, 'exec'), mod.__dict__)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
            reached, _ = _nn_queues(td, ('base', 'charts-build'), mod)
        c.ok(other in reached and other != ('vfr', 'build'), sorted(reached), f'RED: a hook that queues {other[0]}/{other[1]} is found in the closure of what the reading queues', what='hook ' + other[0] + '/' + other[1])


@case('K2946', 'Launcher ground/fetch through the jobs: a read where no packet left for Overpass (no route, DNS) gives back BOTH paces — the floor of 30 s between two starts and the 10 s between two requests (net_last) — while every failure that sent a packet (503, a REFUSED connection, a connect timeout) keeps them', 'K', static=True, tags=('launcher',),
      rule='The ergonomist (23 Dec 2026) and Sécurisation: no packet left, so no pace is consumed: the next need or gesture starts at once; the pace stays for a request that left, a failed one included (a refused connection is the answer of the remote stack, a connect timeout sent SYNs)')
def k2946(c):
    import errno
    import socket
    import urllib.error
    key = ('ground', 'fetch')
    for name, exc, reached in (('no route', OSError(errno.ENETUNREACH, 'unreachable'), False), ('DNS', socket.gaierror(socket.EAI_NONAME, 'no name'), False), ('HTTP 503', None, True), ('connection refused', ConnectionRefusedError(errno.ECONNREFUSED, 'refused'), True), ('connect timeout', urllib.error.URLError(socket.timeout('timed out')), True)):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            J, G, net, jobs, clk, data = _world(td, min_gap={key: 30})

            def get(url, timeout=120):
                if exc is not None:
                    raise exc
                return 503, b''
            G.GET = get
            clk[0] = 5.0
            r = jobs.start('ground', 'fetch', {'icao': 'LFPO'}, author='TST', page_auto=True)
            c.ok(r.get('ok') is True, str(r), f'{name}: the read starts')
            jobs.cur.thread.join(10)
            res = jobs.cur.data['result']
            c.eq((name, res.get('ok'), res.get('reached')), (name, False, None if reached else False), f'{name}: the read failed ' + ('after a contact' if reached else 'without contact (reached false)'), what=f'{name} result')
            c.eq((name, jobs.net_last.get(key), key in jobs.last), (name, 5.0 if reached else None, reached), f'{name}: the pace of 10 s between two requests and the floor of 30 s are ' + ('kept' if reached else 'given back'), what=f'{name} paces')
            again = jobs.start('ground', 'fetch', {'icao': 'LFPG'}, author='TST', page_auto=True)
            c.eq((name, again.get('ok'), again.get('reason')), (name, not reached, 'too-soon' if reached else None), f'{name}: the next start ' + ('is too soon' if reached else 'is accepted at once'), what=f'{name} next')
            if jobs.cur and jobs.cur.thread:
                jobs.cur.thread.join(10)


@case('K2350', 'Données: the chapters of the table of the levels are DRAWN by the module through `chap(id, html)` (modules/data/chapters.js, 21 Dec 2026): no id that the module marks is outside the table (a chapter outside it is at 3 but a misspelt id would hide a chapter for ever), the chapters already marked '
      'are the closed list written here (each lot of the rank 3 extends it), the chapters that publish, delete, move or commit that are marked are at 3, and the mark itself is pure (a chapter above the level of the page is NOT drawn — no HTML, so no button and no event —, a chapter at the level gets `data-chapter` on its first tag and nothing around it)',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist (21 Dec 2026): « Tout ce qui publie, supprime, déplace ou engage reste à 3 » ; « Cas rouge d\'abord : Données dessiné à 2, et « Publier » n\'y est pas » (the browser case comes with the flip of the entry of Données to 2)')
def k2350(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the mark was not run')
        return
    script = r"""
import { meta } from './modules/data/meta.js';
import { chapterMark } from './modules/data/levels.js';
const LEVELS = meta.levels, SENSITIVE = meta.sensitive;
const h = '<details class="x" data-fold="a"><summary>t</summary></details>';
console.log(JSON.stringify({ chapters: LEVELS.chapters, sensitive: SENSITIVE,
  at3: chapterMark(3, 'publish', h), at2: chapterMark(2, 'publish', h), l2: chapterMark(2, 'map', ' <section>a</section>'), empty: chapterMark(3, 'map', ''), text: chapterMark(3, 'map', 'a <b>b</b>'),
  unknown: chapterMark(2, 'nope', h), unread: chapterMark('x', 'map', h), dup: chapterMark(3, 'map', '<p>a</p><p>b</p>') }));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:300]}
    c.ok('error' not in out, out.get('error'), 'meta.js is read by Node (the mark is a pure function of the table)')
    if 'error' in out:
        return
    c.eq((out['at3'], out['at2'], out['l2'], out['empty'], out['text'], out['unknown'], out['unread'], out['dup']),
         ('<details data-chapter="publish" class="x" data-fold="a"><summary>t</summary></details>', '', ' <section data-chapter="map">a</section>', '', 'a <b>b</b>', '', '', '<p data-chapter="map">a</p><p>b</p>'),
         'a chapter above the level is NOT drawn (empty string); at the level its first tag carries data-chapter and nothing wraps it; an empty HTML stays empty; a HTML that does not begin with a tag is untouched; an id outside the table is at 3 (not drawn at 2 either); an unreadable level reads as 1', what='mark')
    used = {}
    for p in sorted((ROOT / 'modules' / 'data').glob('*.js')):
        for m in re.finditer(r"\bchap\(\s*'([a-z0-9-]+)'", p.read_text(encoding='utf-8')):
            used.setdefault(m.group(1), []).append(p.name)
    c.eq(sorted(set(used) - set(out['chapters'])), [], 'every id that the module marks is a chapter of the table (a misspelt id would hide its chapter for ever)', what='ids in the table')
    # the chapters marked so far (rank 3, lot a): each lot adds its own to this list, never removes
    marked = ['aircraft-corrections', 'aircraft-publish', 'certify', 'charts-cache', 'charts-line', 'detail-coverage', 'detail-inventory', 'detail-journal', 'fold-changes', 'fold-next', 'fold-registry', 'fold-unread', 'head', 'head-update-local', 'head-update-send', 'hydro-import', 'map', 'packs', 'planches-author', 'publish', 'purge', 'route-import', 'sets-update', 'sheet-publish', 'sheet-state', 'todo', 'xplane-folder', 'xplane-monitor']
    c.eq(sorted(set(marked) - set(used)), [], 'the chapters of the closed list are marked by the module', what='marked')
    c.eq(sorted(k for k in used if k in out['sensitive'] and out['chapters'].get(k) != 3), [], 'a sensitive chapter that the module marks is at 3', what='sensitive at 3')
    c.eq(sorted(k for k in marked if out['chapters'].get(k) is None), [], 'the closed list names chapters of the table only', what='closed list')


def _zip_bare_record(count, cd_size):
    """A zip that is only its end-of-directory record, announcing `count` entries and a directory of `cd_size` bytes (22 bytes: the hostile directory of K2980-K2982, invented)."""
    import struct
    return b'PK\x05\x06' + struct.pack('<HHHHIIH', 0, 0, count, count, cd_size, 0, 0)


@contextlib.contextmanager
def _zip_watch(bound=None):
    """What the three openers of a downloaded archive do, seen from outside: the names of the zips the library BUILT a directory for (`built`) and of those that reached `pkg_wheel.check_entries` (`judged`); `bound` lowers zip_guard.MAX_MEMBERS for the time of the block (a case never builds a big zip). Everything is put back."""
    import os
    import zipfile
    sys.path.insert(0, str(ROOT / 'tools'))
    import pkg_wheel
    import zip_guard
    built, judged = [], []
    real_zip, real_check, kept = zipfile.ZipFile, pkg_wheel.check_entries, zip_guard.MAX_MEMBERS

    class Watched(real_zip):
        def __init__(self, file, *a, **k):
            built.append(os.path.basename(file) if isinstance(file, str) else '?')
            super().__init__(file, *a, **k)

    def watched_check(z):
        judged.append(os.path.basename(z.filename or ''))
        return real_check(z)
    zipfile.ZipFile, pkg_wheel.check_entries = Watched, watched_check
    if bound is not None:
        zip_guard.MAX_MEMBERS = bound
    try:
        yield built, judged
    finally:
        zipfile.ZipFile, pkg_wheel.check_entries, zip_guard.MAX_MEMBERS = real_zip, real_check, kept


@case('K2980', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings, the downloaded wheels): `pkg_wheel.inspect` opens a wheel by the guard of tools/zip_guard — a directory over the bounds (more entries than MAX_MEMBERS, or a directory announced at 4 GB) is refused \'bounds\' BEFORE the library builds it and before `check_entries` reads any entry; a normal wheel is judged as before, and a file that is not a zip is still refused \'file\'',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Ergonomist and Sécurisation, 23 Dec 2026: « tout fichier tiers est une entrée non fiable » — the wheels are downloaded (the lock gives their size, not their directory): tools/pkg_wheel.py:253 built `zipfile.ZipFile(path)` (the whole directory, in memory) before `check_entries` judged the entries. The wheel is invented (the helper of K1984), the bound is lowered (no big zip), the spies see what the library builds and what check_entries receives')
def k2980(c):
    import importlib
    import os
    import zipfile
    sys.path.insert(0, str(ROOT / 'tools'))
    PL = importlib.import_module('pkg_lock')
    PW = importlib.import_module('pkg_wheel')
    lock = PL.parse(_pkg_lock_text())
    name = 'pypdf'

    def verdict(path, entry):
        try:
            return ('judged', PW.inspect(path, name, entry)['files'])
        except PW.WheelRefused as exc:
            return ('refused', exc.code)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        path, entry = _pkg_wheel(td, lock, name)
        with zipfile.ZipFile(path) as z:
            members = len(z.namelist())
        bare, notzip = os.path.join(td, 'bare.whl'), os.path.join(td, 'notzip.whl')
        with open(bare, 'wb') as f:
            f.write(_zip_bare_record(65535, 0xFFFFFFF0))
        with open(notzip, 'wb') as f:
            f.write(b'not a zip at all' * 10)
        with _zip_watch() as (built, judged):
            normal = verdict(path, entry)
        c.eq((normal, built, judged), (('judged', members), ['pypdf-6.21.4-py3-none-any.whl'], ['pypdf-6.21.4-py3-none-any.whl']), 'a normal wheel is judged as before (the entries counted, the library built its directory, check_entries read it)', what='normal wheel')
        with _zip_watch(bound=members - 1) as (built, judged):
            many = verdict(path, entry)
        c.eq((many, built, judged), (('refused', 'bounds'), [], []), 'a wheel with one entry more than MAX_MEMBERS is refused \'bounds\': the library built nothing and check_entries was not called', what='too many entries')
        with _zip_watch() as (built, judged):
            hostile = verdict(bare, dict(entry, size=os.path.getsize(bare)))
        c.eq((hostile, built, judged), (('refused', 'bounds'), [], []), 'a directory announced at 4 GB in a 22-byte file is refused \'bounds\' at the real bounds: nothing built, nothing judged', what='announced directory')
        with _zip_watch() as (built, judged):
            plain = verdict(notzip, dict(entry, size=os.path.getsize(notzip)))
        c.eq((plain, judged), (('refused', 'file'), []), 'a file that is not a zip is still refused \'file\'', what='not a zip')


@case('K2981', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings, the Python and the wheels at assembly): `pkg_build._extract` opens its archive by the guard of tools/zip_guard — one over the entry or directory bound is refused BuildRefused(\'archive\') before the library builds its directory, before `check_entries` and before a byte is written; `assemble` builds nothing and leaves nothing when the Python archive is the hostile one; a normal archive is extracted and assembled as before',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Ergonomist and Sécurisation, 23 Dec 2026: « tout fichier tiers est une entrée non fiable » — tools/pkg_build.py:139 built `zipfile.ZipFile(zip_path)` on the downloaded Python archive (the one that no `inspect` judges first) and on each wheel. The archives are invented (K1986\'s inputs), the bound is lowered, the copy of the Python in the private folder is `0.in`')
def k2981(c):
    import importlib
    import os
    import zipfile
    sys.path.insert(0, str(ROOT / 'tools'))
    PB = importlib.import_module('pkg_build')
    PW = importlib.import_module('pkg_wheel')

    def extract(zip_path, dest):
        try:
            return ('wrote', sorted(PB._extract(zip_path, dest)))
        except PB.BuildRefused as exc:
            return ('refused', exc.code)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        small, bare = os.path.join(td, 'small.zip'), os.path.join(td, 'bare.zip')
        with zipfile.ZipFile(small, 'w', zipfile.ZIP_DEFLATED) as z:
            for n in ('python.exe', 'LICENSE.txt', 'lib/a.py'):
                z.writestr(n, b'x')
        with open(bare, 'wb') as f:
            f.write(_zip_bare_record(65535, 0xFFFFFFF0))
        dest = {k: os.path.join(td, k) for k in ('ok', 'many', 'bare')}
        for d in dest.values():
            os.makedirs(d)
        with _zip_watch() as (built, judged):
            got = extract(small, dest['ok'])
        c.eq((got, built, judged), (('wrote', ['LICENSE.txt', 'lib/a.py', 'python.exe']), ['small.zip'], ['small.zip']), 'a normal archive is extracted as before', what='normal')
        with _zip_watch(bound=2) as (built, judged):
            many = extract(small, dest['many'])
        c.eq((many, built, judged, os.listdir(dest['many'])), (('refused', 'archive'), [], [], []), 'an archive of three entries over a bound of two is refused \'archive\': nothing built, nothing judged, nothing written', what='too many entries')
        with _zip_watch() as (built, judged):
            hostile = extract(bare, dest['bare'])
        c.eq((hostile, built, judged, os.listdir(dest['bare'])), (('refused', 'archive'), [], [], []), 'a directory announced at 4 GB is refused \'archive\' at the real bounds: nothing built, nothing judged, nothing written', what='announced directory')
        src, parent = os.path.join(td, 'src'), os.path.join(td, 'suite')
        os.makedirs(src)
        os.makedirs(parent)
        inp = _pkg_build_inputs(src)
        lock, files = inp['lock'], inp['files']
        counts = {}
        for n, p in files.items():
            with zipfile.ZipFile(p) as z:
                counts[n] = len(z.namelist())
        wheels = max(v for n, v in counts.items() if n != 'python')
        c.ok(counts['python'] > wheels, repr(counts), 'fixture: the Python archive has more entries than any wheel (the bound can fall between them)')
        with _zip_watch(bound=counts['python'] - 1) as (built, judged):
            try:
                PB.assemble(lock, files, parent)
                res = 'accepted'
            except PB.BuildRefused as exc:
                res = exc.code
        c.eq((res, '0.in' in built, '0.in' in judged, os.listdir(parent)), ('archive', False, False, []), 'assembly with a hostile Python archive: refused \'archive\', its directory never built (the copy 0.in), nothing left in the suite folder', what='assemble hostile python')
        with _zip_watch() as (built, judged):
            r = PB.assemble(lock, files, parent)
        c.eq((os.path.basename(r['folder']) == r['name'], PB.verify(r['folder'])['date'], '0.in' in built, '0.in' in judged), (True, '2026-12-19', True, True), 'the same inputs at the real bounds assemble and verify as before (the Python archive is opened and judged)', what='assemble normal')


@case('K2982', 'Security audit of tools/launch.py (BUGS, 23 Dec 2026, zip openings, the Python archive of the relock): `pkg_relock.check_signatures` opens the downloaded Python archive by the guard of tools/zip_guard — one over the bounds (or a directory announced at 4 GB) is refused RelockRefused(\'python\', detail \'archive\') before the library builds its directory, before `check_entries` and before the signer is asked for a file; a normal archive is checked as before',
      'K', tags=('launcher', 'delivery', 'security'), static=True,
      rule='Ergonomist and Sécurisation, 23 Dec 2026: « tout fichier tiers est une entrée non fiable » — tools/pkg_relock.py:518 built `zipfile.ZipFile(zip_path)` on the Python archive the relock downloads, before `check_entries`. The archive is invented, the signer is a fake (no process, no PowerShell), the bound is lowered')
def k2982(c):
    import importlib
    import os
    import zipfile
    sys.path.insert(0, str(ROOT / 'tools'))
    PR = importlib.import_module('pkg_relock')
    PSF = 'CN=Python Software Foundation, O=Python Software Foundation, C=US'

    def check(zip_path, work):
        asked = []
        try:
            r = PR.check_signatures(zip_path, '3.12.7', work, lambda p: asked.append(os.path.basename(p)) or ('Valid', PSF))
            return ('checked', r['signed'], r['binaries']), asked
        except PR.RelockRefused as exc:
            return ('refused', exc.code, exc.detail), asked
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        small, bare, notzip = (os.path.join(td, n) for n in ('python.zip', 'bare.zip', 'notzip.zip'))
        with zipfile.ZipFile(small, 'w', zipfile.ZIP_DEFLATED) as z:
            for n in ('python.exe', 'pythonw.exe', 'python312.dll', 'LICENSE.txt'):
                z.writestr(n, b'MZ fake')
        with open(bare, 'wb') as f:
            f.write(_zip_bare_record(65535, 0xFFFFFFF0))
        with open(notzip, 'wb') as f:
            f.write(b'not a zip at all' * 10)
        work = {k: os.path.join(td, 'w-' + k) for k in ('ok', 'many', 'bare', 'notzip')}
        for d in work.values():
            os.makedirs(d)
        with _zip_watch() as (built, judged):
            got, asked = check(small, work['ok'])
        c.eq((got, sorted(asked), built, judged), (('checked', 3, 3), ['0.exe', '1.exe', '2.dll'], ['python.zip'], ['python.zip']), 'a normal archive is checked as before: the signer is asked for the three binaries', what='normal')
        with _zip_watch(bound=3) as (built, judged):
            many, asked = check(small, work['many'])
        c.eq((many, asked, built, judged, os.listdir(work['many'])), (('refused', 'python', 'archive'), [], [], [], []), 'an archive of four entries over a bound of three is refused (python, archive): nothing built, nothing judged, the signer never asked, nothing written', what='too many entries')
        with _zip_watch() as (built, judged):
            hostile, asked = check(bare, work['bare'])
        c.eq((hostile, asked, built, judged, os.listdir(work['bare'])), (('refused', 'python', 'archive'), [], [], [], []), 'a directory announced at 4 GB is refused (python, archive) at the real bounds, with the same silence', what='announced directory')
        with _zip_watch() as (built, judged):
            plain, asked = check(notzip, work['notzip'])
        c.eq((plain, asked, judged), (('refused', 'python', 'archive'), [], []), 'a file that is not a zip is still refused (python, archive)', what='not a zip')


# ---------------------------------------------------------------------------------------------------------------------------------------------
# B7 (the ergonomist, 20 Dec 2026): ONE function says where the folder of the data is (tools/data_root.py)
_B7_ROOT_NAMES = ('ROOT', 'root')
_B7_PERIMETER = ('tools/launch.py', 'tools/instance_mark.py', 'tools/aero_fetch.py', 'tools/convert_dispos.py', 'tools/regen_jobs.py', 'tools/data_sync.py', 'tools/base_upload.py',
                 'tools/xplane_net.py', 'tools/net_hosts.py', 'tools/publish_dist.py', 'tools/personal_use.py', 'tools/data_inventory.py', 'tools/data_guard.py',
                 'tools/tree_memo.py', 'tools/weather_keep.py', 'tools/chart_cache.py', 'tools/device_access.py', 'tools/device_forget.py')


def _b7_files():
    """The files of the launcher side of tools/ (the ones of the session of the launcher and of the data), as relative paths."""
    rels = list(_B7_PERIMETER) + sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / 'tools' / 'regen').glob('*.py') if p.name != 'proc.py')
    return [r for r in rels if (ROOT / r).is_file()]


def _b7_composers(tree):
    """The lines where a CODE composes the folder of the data from a root: `os.path.join(ROOT, 'data'…)`, `ROOT / 'data'`, `os.path.join('data', …)` (a name `ROOT` or `root`, or a literal first part)."""
    def leftmost(node):
        while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            node = node.left
        return node
    found = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'join' and n.args:
            a0, a1 = n.args[0], (n.args[1] if len(n.args) > 1 else None)
            lit = lambda x: isinstance(x, ast.Constant) and x.value == 'data'
            if lit(a0) or (isinstance(a0, ast.Name) and a0.id in _B7_ROOT_NAMES and a1 is not None and lit(a1)):
                found.append(n.lineno)
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and isinstance(n.right, ast.Constant) and n.right.value == 'data':
            base = leftmost(n.left)
            if isinstance(base, ast.Name) and base.id in _B7_ROOT_NAMES or 'parents' in ast.dump(n.left):
                found.append(n.lineno)
    return found


@case('K2570', 'B7 (the ergonomist, 20 Dec 2026, « une seule fonction qui dit où est le dossier de données »): ONE place of the launcher side composes `<suite>/data` (tools/data_root.py); the launcher takes its folder from it, `--data` is the ONLY override (given to the same function in main(), never set from a request), and nothing else of the files of the launcher side composes the path again',
      'K', static=True, tags=('launcher',),
      rule="the ergonomist (20 Dec 2026, package and code principles): « one function that says where the folder of the data is »; the override is the option `--data` of the launcher, never the entry of a page (the launcher decides, the page does not)")
def k2540(c):
    import importlib.util
    mod = ROOT / 'tools' / 'data_root.py'
    c.ok(mod.is_file(), 'tools/data_root.py', 'the module of the one function exists')
    where = {}
    for rel in _b7_files():
        tree = ast.parse((ROOT / rel).read_text(encoding='utf-8'))
        lines = _b7_composers(tree)
        if lines:
            where[rel] = lines
    others = {k: v for k, v in where.items() if k != 'tools/data_root.py'}
    c.eq(others, {}, 'no file of the launcher side composes `<root>/data` itself: they ask tools/data_root.py (the lines that still do are listed)', what='files that compose the folder of the data')
    if mod.is_file():
        # SOG-0978: the ONE composer is state_roots.data (`<keep or root>/data`), and data_root.default is its only caller on the launcher side
        sr = ast.parse((ROOT / 'tools' / 'state_roots.py').read_text(encoding='utf-8'))
        fns = [f.name for f in ast.walk(sr) if isinstance(f, ast.FunctionDef) and any(isinstance(k, ast.Constant) and k.value == 'data' for k in ast.walk(f))]
        c.eq(fns, ['data'], 'tools/state_roots.py composes `data` in ONE function only, `data`', what='composer')
        calls = sorted(rel for rel in _b7_files() + ['tools/data_root.py'] if 'state_roots.data(' in (ROOT / rel).read_text(encoding='utf-8'))
        c.eq(calls, ['tools/data_root.py'], 'and tools/data_root.py is the only file of the launcher side that calls it', what='callers')
        dr = ast.parse(mod.read_text(encoding='utf-8'))
        fns = [f.name for f in ast.walk(dr) if isinstance(f, ast.FunctionDef) and _b7_composers(f)]
        c.eq(fns, ['in_suite'], 'data_root composes `<root>/data` in `in_suite` only (the sandbox copy left in the suite); `default` asks state_roots', what='data_root')
    # the launcher: DATA is assigned twice, both by data_root.resolve(ROOT[, a.data]), the second one in main() ONLY (never in a handler: a page cannot move the folder)
    tree = ast.parse((ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8'))
    spots = []

    def visit(node, fn):
        for ch in ast.iter_child_nodes(node):
            inner = ch.name if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn
            if isinstance(ch, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                targets = ch.targets if isinstance(ch, ast.Assign) else [ch.target]
                if any(isinstance(t, ast.Name) and t.id == 'DATA' for t in targets):
                    spots.append((fn, ch))
            visit(ch, inner)
    visit(tree, None)

    def resolver(stmt):
        v = stmt.value
        return isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == 'resolve' and isinstance(v.func.value, ast.Name) and v.func.value.id == 'data_root'
    c.ok(len(spots) == 2 and all(resolver(s) for _, s in spots), [(f, ast.unparse(s)) for f, s in spots], 'DATA of the launcher is assigned in two places only, both by data_root.resolve')
    c.ok(sorted(str(f) for f, _ in spots) == ['None', 'main'], [f for f, _ in spots], 'one at module level (the default), one in main() (the option --data): no handler, no route, no verb assigns it')
    over = [s for f, s in spots if f == 'main']
    c.ok(bool(over) and ast.unparse(over[0].value) == 'data_root.resolve(ROOT, a.data)', [ast.unparse(s) for s in over], 'the override of main() is the option of the command line `a.data`, nothing else')


@case('K2571', 'B7 (the ergonomist, 20 Dec 2026): with `--data` (or the override given to the one function) every module of the launcher side reads and writes under THAT folder and not under `<suite>/data` — the function itself, the mark of the installation (instance_mark), the command line of aero_fetch, and the default of the launcher; without the override, `<suite>/data`',
      'K', static=True, tags=('launcher',),
      rule="the ergonomist (20 Dec 2026): « one function that says where the folder of the data is »; a launcher of an essay (--data) writes nothing in the folder of the data of the user")
def k2541(c):
    import importlib
    import io
    DR = importlib.import_module('data_root')
    IM, AF, L = importlib.import_module('instance_mark'), importlib.import_module('aero_fetch'), importlib.import_module('launch')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        suite, other = Path(td) / 'suite', Path(td) / 'other'
        (suite / 'data').mkdir(parents=True)
        other.mkdir()
        c.eq(DR.resolve(str(suite)), str(suite / 'data'), 'without an override: `<suite>/data`', what='default')
        c.eq(DR.resolve(str(suite), ''), str(suite / 'data'), 'an empty override is no override', what='empty')
        c.eq(DR.resolve(str(suite), str(other)), str(other), 'the override is the folder, as given', what='override')
        c.ok(os.path.isabs(DR.resolve(str(suite), 'rel_data')), DR.resolve(str(suite), 'rel_data'), 'a relative override becomes absolute (the launcher keeps working when its folder changes)')
        c.ok(DR.is_default(str(suite), str(suite / 'data')) and not DR.is_default(str(suite), str(other)), 'is_default', 'is_default tells the two apart')
        # the mark of the installation: with the override, in the served folder ONLY
        for sub in ('missions', 'cr', 'sia', 'planner'):
            (other / sub).mkdir()
            (suite / 'data' / sub).mkdir()
        IM.write(str(suite), DR.resolve(str(suite), str(other)), 'TOKEN')
        marked = sorted(p.relative_to(td).as_posix() for p in Path(td).rglob(IM.FILE))
        c.eq(marked, sorted(f'other/{s}'.rstrip('/') + f'/{IM.FILE}' if s else f'other/{IM.FILE}' for s in ('', 'missions', 'cr', 'sia', 'planner')), 'the mark is written under the override and nowhere else (not in the suite, not in its data/)', what='marks')
        for p in Path(td).rglob(IM.FILE):
            p.unlink()
        IM.write(str(suite), DR.resolve(str(suite)), 'TOKEN')
        marked = sorted(p.relative_to(td).as_posix() for p in Path(td).rglob(IM.FILE))
        c.ok(f'suite/{IM.FILE}' in marked and f'suite/data/{IM.FILE}' in marked and not any(m.startswith('other/') for m in marked), marked, 'without the override: the suite and its data/, nothing elsewhere')
        # the command line of aero_fetch: --data, else the same default
        asked = []
        real_fetch, real_argv, real_out = AF.fetch, sys.argv, sys.stdout
        AF.fetch = lambda data, provider, args: asked.append((data, provider)) or {'files': [], 'errors': []}
        try:
            sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')
            sys.argv = ['aero_fetch.py', '--data', str(other), 'nat']
            AF.main()
            sys.argv = ['aero_fetch.py', 'nat']
            AF.main()
        finally:
            AF.fetch, sys.argv, sys.stdout = real_fetch, real_argv, real_out
        c.eq(asked, [(str(other), 'nat'), (DR.resolve(AF.ROOT), 'nat')], 'aero_fetch: the folder of --data, else the default of the suite', what='aero_fetch')
    c.eq(L.DATA, DR.resolve(L.ROOT), 'the launcher imported without --data serves `<suite>/data`', what='launcher default')


@case('K3082', 'Hosts: every source `download` of the catalogue has its site named before the gesture (base/hosts), the four publishers of no, lv, fi and ee included', 'K', static=True,
      rule="Relay 24 Dec 2026 (A5, one list of the sites of the launcher): a site contacted must be named before; the hosts of a source are in net_hosts.BASE_SOURCES or, for a publisher, in aip.sources.HOSTS (its profile); base/hosts reads both; no source of the catalogue has no host")
def k3082(c):
    import importlib
    J, _ = _imports()
    J.load_verbs()
    B = importlib.import_module('regen.base_sources')
    NH = importlib.import_module('net_hosts')
    AS = importlib.import_module('aip.sources')
    fn = J.REGISTRY[('base', 'hosts')][0]
    named = set(NH.BASE_FETCH) | set(AS.HOSTS)
    ac = importlib.import_module('aero_cycles')
    nohost = sorted(s for s, v in B.SOURCES.items() if v['kind'] == 'download' and not ({*NH.BASE_SOURCES.get(s, ()), *[h for h in ((ac.PROFILES.get(s) or {}).get('host'), *((ac.PROFILES.get(s) or {}).get('hosts', []))) if h]}))
    c.eq(nohost, [], 'every download source has at least one host, in the table or in its publisher profile', what='sources without host')
    off = sorted(h for s, v in B.SOURCES.items() if v['kind'] == 'download' for h in {*NH.BASE_SOURCES.get(s, ()), *[x for x in ((ac.PROFILES.get(s) or {}).get('host'), *((ac.PROFILES.get(s) or {}).get('hosts', []))) if x]} if h not in named)
    c.eq(off, [], 'and every such host is in the closed list of the sites of the launcher (BASE_FETCH or the publishers)', what='hosts out of the list')
    want = {'no': ('avinor', 'aim-prod.avinor.no'), 'lv': ('lgs', 'ais.lgs.lv'), 'fi': ('fintraffic', 'www.ais.fi'), 'ee': ('eans', 'eaip.eans.ee')}
    for z, (src, host) in want.items():
        r = fn(None, {'zones': [z], 'personal': [src], 'ead': False}, {'secrets': None})
        c.ok(host in r['zones'][z]['hosts'], str(r['zones'][z]['hosts']), f'{z}: base/hosts names {host} when the licensed source is ticked')
        r0 = fn(None, {'zones': [z], 'personal': [], 'ead': False}, {'secrets': None})
        c.ok(host not in r0['zones'][z]['hosts'], str(r0['zones'][z]['hosts']), f'{z}: and does not name it without the tick (it is not contacted)')


@case('K3407', "A card already read stays as it is (the ergonomist, 29 Dec 2026, K1907): a terrain already built at the cycle WITHOUT a stamp of its originals, or read by another version of the reader, is NOT an arrival; only a PDF that changed or a VACH that came (the hashes of its stamp differ), or a terrain not built at the cycle, arrives: a cache of 40 cards read, the reader changed, ONE card opened = ONE reading queued",
      'K', static=True, tags=('launcher',),
      rule="the ergonomist, 29 Dec 2026: no reading of the whole cache in the background; the whole reading starts only on « Construire » or « Lire les cartes »; the change of `arrivals` of the user (766f073686) is kept, the correction is above it")
def k3407(c):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        J, V, jobs, clk, runs, data, cycle = _vfr_world(td)
        codes = [f'LFC{x}' for x in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'] + [f'LFD{x}' for x in 'ABCDEFGHIJKLMN']      # 40 cards
        _put_cards(V, data, cycle, [f'AD-2.{k}.pdf' for k in codes])
        for i, k in enumerate(codes):
            st = V.file_stamp(str(data), cycle, k)
            doc = {'ad': k, 'source': {'cycle': cycle}}
            if i % 3 == 1:      # written by a reader of an OLDER version: the same originals, another parser stamp
                doc['inputStamp'] = ['an older reader', [list(x) for x in st[1]]]
            elif i % 3 == 2:      # written by the reader of today, the same originals
                doc['inputStamp'] = [st[0], [list(x) for x in st[1]]]
            (data / 'sia' / 'vfr' / f'{k}.json').write_text(json.dumps(doc), encoding='utf-8')      # i % 3 == 0: written before the stamps (no `inputStamp`)
        c.eq(V.arrivals(str(data), cycle), [], 'a cache of 40 cards read (no stamp, another reader, the same reader): none arrives', what='all read')
        _read_ended(jobs)
        c.eq(jobs.queue, [], 'the end of a chart reading queues nothing: the whole cache is not read again in the background', what='queue')
        # ONE card is opened: its PDF is new (the one with a stamp of the reader of today, and one without a stamp)
        (Path(V.cache_dir(str(data), cycle)) / 'AD-2.LFCC.pdf').write_bytes(b'%PDF-1.4 a new copy of the chart')      # LFCC: i = 2, a stamp of today
        c.eq(V.arrivals(str(data), cycle), ['LFCC'], 'ONE card changed (its stamp says the originals differ): ONE arrival', what='one')
        (Path(V.cache_dir(str(data), cycle)) / 'AD-2.LFCB.pdf').write_bytes(b'%PDF-1.4 a new copy of the chart')      # LFCB: i = 1, another reader: the same rule, by the hashes
        c.eq(V.arrivals(str(data), cycle), ['LFCB', 'LFCC'], 'a card read by another reader whose original changed arrives too (the hashes decide, never the version of the reader)', what='another reader')
        # a VACH that comes for a card without a stamp cannot be told from the original: it stays; with a stamp it arrives
        (Path(V.cache_dir(str(data), cycle)) / 'AD-3.LFCA.pdf').write_bytes(b'a VACH')      # LFCA: i = 0, no stamp
        (Path(V.cache_dir(str(data), cycle)) / 'AD-3.LFCF.pdf').write_bytes(b'a VACH')      # LFCF: i = 5, a stamp of today
        c.eq(V.arrivals(str(data), cycle), ['LFCB', 'LFCC', 'LFCF'], 'a VACH for a card with a stamp arrives; for a card without a stamp it does not (nothing says what was read)', what='vach')
        # a terrain not built at the cycle is an arrival, as before
        _put_cards(V, data, cycle, ['AD-2.LFEZ.pdf'])
        c.eq(V.arrivals(str(data), cycle), ['LFCB', 'LFCC', 'LFCF', 'LFEZ'], 'a terrain not built at this cycle arrives, as before', what='not built')
        jobs.queue.clear()
        _read_ended(jobs)
        c.eq([e['args']['icaos'] for e in jobs.queue], [['LFCB', 'LFCC', 'LFCF', 'LFEZ']], 'ONE entry holds only the cards that arrived, never the 40', what='entry')


def _gate_set(td, source, cur, *, features=True, extra=True, pages=None, empty=False, text=None):
    """One file of the set of a covered source for the cycle `cur`, in the folder of the source under `td`; returns its path. INVENTED content."""
    import json
    import aero_cycles
    rule = aero_cycles.RULES[source]
    prof = aero_cycles.PROFILES[source]
    folder = os.path.join(td, 'sia', *('zones/' + prof['zone'] if prof.get('folder', 'zone') == 'zone' else 'aixm5').split('/'))
    os.makedirs(folder, exist_ok=True)
    name = rule.file_name(effective=cur)
    path = os.path.join(folder, name)
    doc = {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': None, 'properties': {}}] if features else []}
    if extra and source == 'airnav':
        doc.update({'directionAudit': {}, 'levelNotes': {}, 'navaidJoin': {}})
    if pages is not None:
        doc['pages'] = pages
    with open(path, 'w', encoding='utf-8') as f:
        f.write('' if empty else (text if text is not None else json.dumps(doc)))
    return path


@case('K3402', "The EDITION GATE (`tools/edition_gate.py`; the ergonomist, 29 Dec 2026, « le calendrier d'abord »): `held(data, source)` answers for a source of `cadence: airac` with a `fetch` intake and a template dated by `{effective}` ALONE (Ireland, Iceland, Norway, Latvia, ENAIRE: no other), and only when the set of the AIRAC cycle in force is whole and VERIFIED: a GeoJSON with a non-empty list of features (Ireland: the three marks of its direction; Iceland: all its pages read), every role of ENAIRE; a file of another cycle, empty, truncated or without its marks is not held; a source by editions, with a deposit date, with no profile or with no fetch is never covered; the gate writes nothing and imports no network module",
      'K', static=True, tags=('launcher', 'aerodb'),
      rule="the ergonomist, 29 Dec 2026: « zéro requête quand l'édition est tenue « ; BUGS (written accord): « le jeu de l'édition en vigueur est là ET vérifié (même vérification que la prise : taille, format ; jamais « un fichier de ce nom existe »), rien n'écrit »")
def k3402(c):
    import json
    import tempfile
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import aero_cycles as AC
    import edition_gate as EG
    today = '2026-12-29'
    cur = AC.airac_start(today)
    prev = AC.airac_start('2026-11-20')
    nxt = AC.airac_start('2027-01-25')
    c.eq(cur, '2026-12-24', 'the cycle in force on 29 Dec 2026 starts on 24 Dec (the calendar of aero_cycles, the one)', what='cycle')
    c.eq(sorted(s for s in AC.PROFILES if EG.covered(s)), ['airnav', 'avians', 'avinor', 'enaire', 'lgs'], 'the sources that the gate covers: the five of cadence airac, fetch intake, dated by {effective} alone', what='covered')
    for s in ('nats', 'eans', 'fintraffic', 'navpt', 'lvnl', 'sia', 'aimbe', 'dfs', 'openaip', 'faa', 'nat', 'ukmil', 'navcan', 'enr51', 'nonexistent'):
        c.ok(not EG.covered(s), s, f'{s}: not covered (editions, a deposit date, no profile or no fetch)')
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        def get(source):
            return EG.held(td, source, today)
        seen['none'] = get('airnav')
        p = _gate_set(td, 'airnav', cur)
        h = get('airnav')
        seen['whole'] = (h['edition'], [f['name'] for f in h['files']], h['files'][0]['edition'], h['bytes'] == os.path.getsize(p)) if h else None
        seen['sources-unmoved'] = get('lgs')
        _gate_set(td, 'airnav', cur, extra=False)
        seen['no-marks'] = get('airnav')
        _gate_set(td, 'airnav', cur, features=False)
        seen['no-features'] = get('airnav')
        _gate_set(td, 'airnav', cur, text='{"type": "FeatureCollection", "features": [{"ty')
        seen['truncated'] = get('airnav')
        _gate_set(td, 'airnav', cur, empty=True)
        seen['empty'] = get('airnav')
        _gate_set(td, 'airnav', cur, text='[1, 2]')
        seen['array'] = get('airnav')
        os.remove(p)
        _gate_set(td, 'airnav', prev)
        seen['previous-cycle'] = get('airnav')
        _gate_set(td, 'airnav', nxt)
        seen['next-cycle-only'] = get('airnav')
        # Iceland: all its pages read
        a = _gate_set(td, 'avians', cur, pages={'read': 3, 'of': 5})
        seen['iceland-partial'] = get('avians')
        _gate_set(td, 'avians', cur, pages={'read': 5, 'of': 5})
        seen['iceland-whole'] = bool(get('avians'))
        _gate_set(td, 'avians', cur)
        seen['iceland-no-pages'] = get('avians')
        # Norway and Latvia: the generic verification
        _gate_set(td, 'avinor', cur)
        _gate_set(td, 'lgs', cur)
        seen['generic'] = (bool(get('avinor')), bool(get('lgs')))
        # a file that is a directory, or a name of another source, is no file of the set
        os.makedirs(os.path.join(td, 'sia', 'zones', 'ie', 'airnav_ie_enr_20261001.geojson'))
        seen['directory'] = get('airnav')
        # ENAIRE: the date is in the CONTENT; both roles are needed
        xml = f'<a><gml:validTime><gml:TimePeriod gml:id="t"><gml:beginPosition>{cur}</gml:beginPosition></gml:TimePeriod></gml:validTime></a>'
        old = xml.replace(cur, prev)
        folder = os.path.join(td, 'sia', 'aixm5')
        os.makedirs(folder, exist_ok=True)
        open(os.path.join(folder, 'LE_X1_AIP_DS_FULL_Airspace.xml'), 'w').write(xml)
        seen['enaire-one-role'] = get('enaire')
        open(os.path.join(folder, 'LE_X1_AIP_DS_FULL_EnRoute.xml'), 'w').write(old)
        seen['enaire-old-role'] = get('enaire')
        open(os.path.join(folder, 'LE_X1_AIP_DS_FULL_EnRoute.xml'), 'w').write(xml)
        e = get('enaire')
        seen['enaire-whole'] = (e['edition'], len(e['files']), e['files'][0]['edition']) if e else None
        open(os.path.join(folder, 'LE_X1_AIP_DS_FULL_EnRoute.xml'), 'w').write(xml[:xml.index('</gml:validTime>')])      # cut AFTER its date (Sécurisation r1): not whole
        seen['enaire-cut'] = get('enaire')
        open(os.path.join(folder, 'LE_X1_AIP_DS_FULL_EnRoute.xml'), 'w').write(xml)
        open(os.path.join(folder, 'LE_X1_AIP_DS_FULL_EnRoute.xml'), 'w').write('not xml')
        seen['enaire-not-xml'] = get('enaire')
        # nothing is written: the tree and the date of every file are the same after the questions
        def tree():
            return sorted((os.path.join(d, n), os.path.getmtime(os.path.join(d, n)), os.path.getsize(os.path.join(d, n))) for d, _x, ns in os.walk(td) for n in ns)
        before = tree()
        for s in ('airnav', 'avians', 'avinor', 'lgs', 'enaire', 'nats'):
            get(s)
        seen['writes'] = tree() == before
    c.eq(seen, {
        'none': None, 'whole': (cur, ['airnav_ie_enr_20261224.geojson'], cur, True), 'sources-unmoved': None,
        'no-marks': None, 'no-features': None, 'truncated': None, 'empty': None, 'array': None,
        'previous-cycle': None, 'next-cycle-only': None,
        'iceland-partial': None, 'iceland-whole': True, 'iceland-no-pages': None, 'generic': (True, True), 'directory': None,
        'enaire-one-role': None, 'enaire-old-role': None, 'enaire-whole': (cur, 2, None), 'enaire-cut': None, 'enaire-not-xml': None, 'writes': True,
    }, 'the gate holds a whole, verified set of the cycle in force and nothing else; it writes nothing', what='held')
    src = (c.root / 'tools' / 'edition_gate.py').read_text(encoding='utf-8')
    c.ok(not re.search(r'^\s*(?:import|from)\s+(?:urllib|socket|http|requests|ssl|aero_fetch)\b', src, re.M), 'network', 'the gate imports no network module and not aero_fetch (K2414)')
    fetch = (c.root / 'tools' / 'aero_fetch.py').read_text(encoding='utf-8')
    d = fetch[fetch.index('def airnav_has_direction'):][:900]
    c.ok(all(k in d for k in EG.EXTRA_KEYS['airnav']) and len(EG.EXTRA_KEYS['airnav']) == 3, d[:200], 'the three marks that the gate asks of the file of Ireland are the three of airnav_has_direction (the take): they stay in step')


@case('K3403', "The take of a NEED does not call a source whose edition in force is held (`base_sources._fetch_source`, BUGS accord 29 Dec 2026): a whole, verified set of the cycle in force → the provider of aero_fetch is NOT called, the entry is the one of the real `unchanged` path (same fields), nothing is written and `mods` is empty; the same source on a GESTURE of the pilot, with the set missing, truncated, of another cycle, or with the cycle in force held by a source with no profile, is called as before",
      'K', static=True, tags=('launcher', 'aerodb'),
      rule="BUGS (written accord): « jamais sur `gesture=True` ; la forme est exactement celle du chemin `unchanged` réel ; rien n'écrit ; un cas que AF.* n'est pas appelé (compteur) »")
def k3403(c):
    import importlib
    import tempfile
    J, AF = _imports()
    J.load_verbs()
    BS = importlib.import_module('regen.base_sources')
    import aero_cycles as AC
    cur = AC.airac_start()
    calls = []
    kept = AF.airnav

    def provider(data, **k):
        calls.append(1)
        n = f'airnav_ie_enr_{cur.replace("-", "")}.geojson'
        return [{'name': n, 'bytes': os.path.getsize(os.path.join(data, 'sia', 'zones', 'ie', n)) if os.path.isfile(os.path.join(data, 'sia', 'zones', 'ie', n)) else 0, 'edition': cur, 'unchanged': True}], []
    AF.airnav = provider
    seen = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            def run(**k):
                calls.clear()
                out = BS._fetch_source(J.Job('base', 'fetch', {}), td, 'ie', 'airnav', **k)
                return out, len(calls)
            p = _gate_set(td, 'airnav', cur)
            (entry, files, errors, mods, cancelled), n = run()
            seen['held'] = (n, entry['state'], mods, errors, cancelled)
            gate_entry = entry
            (real, rfiles, _e, _m, _c), n = run(gesture=True)
            seen['gesture'] = n
            seen['same-shape'] = (entry == real, [sorted(f) for f in files] == [sorted(f) for f in rfiles], sorted(entry))
            os.remove(p)
            _gate_set(td, 'airnav', cur, extra=False)
            seen['no-marks'] = run()[1]
            _gate_set(td, 'airnav', cur, text='{"features": [{"ty')
            seen['truncated'] = run()[1]
            os.remove(os.path.join(td, 'sia', 'zones', 'ie', f'airnav_ie_enr_{cur.replace("-", "")}.geojson'))
            seen['absent'] = run()[1]
            _gate_set(td, 'airnav', AC.airac_start('2026-11-20'))
            seen['another-cycle'] = run()[1]
            before = sorted(os.listdir(os.path.join(td, 'sia', 'zones', 'ie')))
            _gate_set(td, 'airnav', cur)
            before = sorted((n, os.path.getmtime(os.path.join(td, 'sia', 'zones', 'ie', n))) for n in os.listdir(os.path.join(td, 'sia', 'zones', 'ie')))
            run()
            seen['writes'] = before == sorted((n, os.path.getmtime(os.path.join(td, 'sia', 'zones', 'ie', n))) for n in os.listdir(os.path.join(td, 'sia', 'zones', 'ie')))
            # no provider and no network at all: a refusing `aero_fetch.get` and a refusing provider are never reached while the set is held
            def boom(*a, **k):
                raise AssertionError('the network or the provider was called')
            AF.airnav, kept_get = boom, AF.get
            AF.get = boom
            try:
                out = BS._fetch_source(J.Job('base', 'fetch', {}), td, 'ie', 'airnav')
                seen['no-call'] = out[0]['state']
            finally:
                AF.get = kept_get
    finally:
        AF.airnav = kept
    c.eq(seen, {'held': (0, 'unchanged', [], [], False), 'gesture': 1, 'same-shape': (True, True, ['bytes', 'edition', 'files', 'state']),
                'no-marks': 1, 'truncated': 1, 'absent': 1, 'another-cycle': 1, 'writes': True, 'no-call': 'unchanged'},
         'a held, verified set: no call and the entry of the real unchanged path; a gesture, or a set that is missing, truncated, without its marks or of another cycle: the provider is called as before', what='gate')
    src = (c.root / 'tools' / 'regen' / 'base_sources.py').read_text(encoding='utf-8')
    c.ok('edition_gate.held(data, source)' in src and 'if gesture else' in src, src[src.index('def _fetch_source'):][:300], 'the gate is asked at the head of _fetch_source and never on a gesture')


@case('K3411', "openAIP: the SAME layer of the SAME country is not asked again before 24 h outside a gesture (the ergonomist, 29 Dec 2026, BUGS accord): a layer asked less than 24 h ago whose file is there and verified → the provider is NOT called (a transport that raises proves it), the entry is the one of the « not modified » answer; the window is CLOSED (23 h 59 min 59 s held, 24 h 00 min 00 s not; a value in the future, a boolean, a text, NaN: not held); a memory file corrupt, huge or of another shape: the layer is asked and the file is rewritten whole; a gesture of the pilot asks (conditionally) and its answer updates the memory; a failure remembers nothing; a memory that cannot be written is kept in the process",
      'K', static=True, tags=('launcher',),
      rule="the ergonomist (29 Dec 2026): « openAIP : pas de GET avant 24 h sur la même couche du même pays, hors geste » ; BUGS (written accord): a CLOSED window, a memory file read as untrusted (bounded, safe_json, closed names), a verified file, the gesture neither reads nor trusts the memory but its OK answer writes it")
def k3411(c):
    import importlib
    import tempfile
    import time
    J, AF = _imports()
    J.load_verbs()
    BS = importlib.import_module('regen.base_sources')
    import edition_gate as EG
    calls = []
    kept = AF.openaip
    good = json.dumps({'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': None, 'properties': {}}]})

    def provider(data, countries, layers=(), absent=None, known=(), **k):
        calls.append((tuple(countries), tuple(layers)))
        n = f'{countries[0]}_{layers[0]}.geojson'
        return [{'name': n, 'bytes': os.path.getsize(os.path.join(data, 'sia', 'openaip', n)), 'unchanged': True}], []

    def failing(data, countries, layers=(), absent=None, known=(), **k):
        calls.append(1)
        return [{'name': 'gb_asp.geojson', 'bytes': 1, 'unchanged': True}], [OSError('HTTP 503')]      # a file the server gave AND an error: nothing is remembered
    seen = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            os.makedirs(os.path.join(td, 'sia', 'openaip'))
            path = os.path.join(td, 'sia', 'openaip', 'gb_asp.geojson')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(good)
            cache = os.path.join(td, 'cache')
            mem = os.path.join(cache, EG.ASKED_FILE)
            ctx = {'cache': cache}

            def run(**k):
                calls.clear()
                out = BS._fetch_source(J.Job('base', 'fetch', {}), td, 'gb', 'openaip', layers=('asp',), ctx=ctx, **k)
                return out, len(calls)

            def put(text):
                EG._MEM.clear()      # a new process: only the file is left
                os.makedirs(cache, exist_ok=True)
                with open(mem, 'w', encoding='utf-8') as f:
                    f.write(text)
            AF.openaip = provider
            (entry, files, errors, mods, cancelled), n = run()
            seen['first'] = (n, files[0].get('unchanged'), sorted(json.load(open(mem))['asked']))
            AF.openaip = lambda *a, **k: (_ for _ in ()).throw(AssertionError('openAIP was asked'))
            (entry2, files2, errors2, mods2, cancelled2), n = run()
            seen['held'] = (n, files2, errors2, mods2, cancelled2, [sorted(f) for f in files2] == [sorted(f) for f in files])
            AF.openaip = provider
            seen['gesture'] = run(gesture=True)[1]
            now = time.time()
            for label, when, expect in (('23:59:59', now - 86399, 0), ('24:00:00', now - 86400, 1), ('future', now + 1000, 1), ('negative', -5, 1), ('bool', True, 1), ('text', 'x', 1), ('NaN', float('nan'), 1)):
                put(json.dumps({'asked': {'gb_asp': when}}) if label != 'NaN' else '{"asked": {"gb_asp": NaN}}')
                seen[label] = run()[1]
            for label, text in (('corrupt', '{"asked": {'), ('list', '[1, 2]'), ('shape', '{"asked": [1]}'), ('open name', json.dumps({'asked': {'../x': time.time(), 'gb_xyz': time.time()}})), ('huge', '{"asked": {"gb_asp": 1}, "pad": "' + 'x' * (300 * 1024) + '"}')):
                put(text)
                seen[label] = run()[1]
            seen['rewritten'] = (sorted(json.load(open(mem))['asked']), json.load(open(mem))['asked']['gb_asp'] > now - 5)
            with open(path, 'w', encoding='utf-8') as f:
                f.write('{"features": [{"ty')
            seen['truncated file'] = run()[1]
            with open(path, 'w', encoding='utf-8') as f:
                f.write(good)
            os.remove(mem)
            EG._MEM.clear()
            AF.openaip = failing
            seen['failure'] = (run()[1], os.path.exists(mem))
            AF.openaip = provider
            EG._MEM.clear()
            put(json.dumps({'asked': {'gb_asp': time.time() - 100}}))
            EG._MEM.clear()
            seen['gesture then auto'] = (run(gesture=True)[1], json.load(open(mem))['asked']['gb_asp'] > time.time() - 5)
            # a memory that cannot be written (a file in place of the folder): the process keeps it
            blocker = os.path.join(td, 'blocker')
            with open(blocker, 'w') as f:
                f.write('x')
            ctx = {'cache': os.path.join(blocker, 'sub')}
            EG._MEM.clear()
            seen['unwritable'] = (run()[1], os.path.exists(os.path.join(blocker, 'sub')))
            AF.openaip = lambda *a, **k: (_ for _ in ()).throw(AssertionError('openAIP was asked'))
            seen['unwritable held'] = run()[1]
            # the layer a fresh clock gives, to the second
            EG._MEM.clear()
            asked = {'gb_asp': 1000.0}
            seen['edge'] = (EG.layer_held(td, asked, 'gb', 'asp', now=1000.0 + 86399.999) is not None, EG.layer_held(td, asked, 'gb', 'asp', now=1000.0 + 86400.0) is None, EG.layer_held(td, asked, 'gb', 'asp', now=999.0) is None)
    finally:
        AF.openaip = kept
        EG._MEM.clear()
    c.eq(seen, {'first': (1, True, ['gb_asp']), 'held': (0, [{'name': 'gb_asp.geojson', 'bytes': len(good), 'unchanged': True}], [], [], False, True), 'gesture': 1,
                '23:59:59': 0, '24:00:00': 1, 'future': 1, 'negative': 1, 'bool': 1, 'text': 1, 'NaN': 1, 'corrupt': 1, 'list': 1, 'shape': 1, 'open name': 1, 'huge': 1,
                'rewritten': (['gb_asp'], True), 'truncated file': 1, 'failure': (1, False), 'gesture then auto': (1, True), 'unwritable': (1, False), 'unwritable held': 0, 'edge': (True, True, True)},
         'a layer asked less than 24 h ago: the provider is not called and the entry has the shape of the « not modified » answer; the window is closed; an untrusted memory is read as nothing and rewritten; a gesture asks and writes; a failure writes nothing; an unwritable memory is kept in the process', what='openaip hold')
    import re as _re
    c.eq(sorted(l for l in ('apt', 'asp', 'nav', 'rpp', 'xyz', 'ap', 'aspx') if EG.LAYER.fullmatch(f'gb_{l}')), sorted(AF.OPENAIP_LAYERS), 'the closed names of the layers are those of aero_fetch (OPENAIP_LAYERS)', what='names')
    c.ok(not _re.search(r'\bimport (urllib|socket|http)', (c.root / 'tools' / 'edition_gate.py').read_text(encoding='utf-8')), 'edition_gate.py', 'the gate has no import of the network (K2414)')


@case('K3412', "The edition gate source by source, through `_fetch_source` and a transport that RAISES if it is called (the ergonomist, 29 Dec 2026): for each of the five covered sources (airnav, avians, avinor, enaire, lgs) a whole set of the cycle in force asks for NOTHING, the set of the PREVIOUS edition does not pass (the provider is called), and a gesture of the pilot asks; and the sources OUTSIDE the gate (dfs, nat, ukmil, navcan) still ask although a file is there",
      'K', static=True, tags=('launcher', 'aerodb'),
      rule="the ergonomist, 29 Dec 2026: « un transport inventé qui lève, pour chaque source de la liste ; l'édition précédente ne passe pas ; et des cas « hors portillon » qui disent que dfs, nat, ukmil, navcan demandent encore »")
def k3412(c):
    import importlib
    import tempfile
    J, AF = _imports()
    J.load_verbs()
    BS = importlib.import_module('regen.base_sources')
    import aero_cycles as AC
    import edition_gate as EG
    cur = AC.airac_start()
    prev = AC.airac_start('2026-11-20')
    sets = ('airnav', 'avians', 'avinor', 'enaire', 'lgs')
    outside = ('dfs', 'nat', 'ukmil', 'navcan')
    calls = []
    saved = {s: getattr(AF, BS.SOURCES[s]['provider']) for s in (*sets, *outside)}
    saved_get = AF.get

    def raising(*a, **k):
        raise AssertionError('the network or the provider was called')

    def counting(*a, **k):
        calls.append(1)
        return [], []
    xml = lambda day: f'<a><gml:validTime><gml:TimePeriod gml:id="t"><gml:beginPosition>{day}</gml:beginPosition></gml:TimePeriod></gml:validTime></a>'

    def lay(td, source, day):
        if source == 'enaire':
            folder = os.path.join(td, 'sia', 'aixm5')
            os.makedirs(folder, exist_ok=True)
            for n in ('Airspace', 'EnRoute'):
                with open(os.path.join(folder, f'LE_X1_AIP_DS_FULL_{n}.xml'), 'w', encoding='utf-8') as f:
                    f.write(xml(day))
        else:
            _gate_set(td, source, day, pages={'read': 5, 'of': 5} if source == 'avians' else None)
    seen = {}
    try:
        for s in sets:
            zone = AC.PROFILES[s].get('zone') or 'es'
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                job = J.Job('base', 'fetch', {})
                lay(td, s, cur)
                setattr(AF, BS.SOURCES[s]['provider'], raising)
                AF.get = raising
                try:
                    out = BS._fetch_source(job, td, zone, s)
                    held = out[0]['state']
                finally:
                    AF.get = saved_get
                setattr(AF, BS.SOURCES[s]['provider'], counting)
                calls.clear()
                BS._fetch_source(job, td, zone, s, gesture=True)
                gesture = len(calls)
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                job = J.Job('base', 'fetch', {})
                lay(td, s, prev)
                setattr(AF, BS.SOURCES[s]['provider'], counting)
                calls.clear()
                BS._fetch_source(job, td, zone, s)
                seen[s] = (held, gesture, len(calls))
        for s in outside:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                folder = os.path.join(td, 'sia', *BS.FOLDERS[s].split('/')[1:])
                os.makedirs(folder, exist_ok=True)
                with open(os.path.join(folder, f'{s}_{cur}.geojson'), 'w', encoding='utf-8') as f:
                    f.write('{"type": "FeatureCollection", "features": [{"type": "Feature"}]}')
                setattr(AF, BS.SOURCES[s]['provider'], counting)
                calls.clear()
                ctx = {'cache': os.path.join(td, 'cache')}
                os.makedirs(ctx['cache'])
                mem = os.path.join(ctx['cache'], EG.ASKED_FILE)
                planted = {'asked': {'src_' + s: time.time()}}
                with open(mem, 'w', encoding='utf-8') as f:
                    json.dump(planted, f)      # a fresh memory of the editions page for a source outside the gate: it neither holds nor is written (BUGS, 29 Dec 2026)
                EG._MEM.clear()
                BS._fetch_source(J.Job('base', 'fetch', {}), td, 'xx', s, ctx=ctx)
                with open(mem, encoding='utf-8') as f:
                    kept = json.load(f)
                seen[s] = ('asks', len(calls), EG.held(td, s) is None, EG.editions_covered(s), kept == planted)
    finally:
        AF.get = saved_get
        for s, fn in saved.items():
            setattr(AF, BS.SOURCES[s]['provider'], fn)
    c.eq(seen, {**{s: ('unchanged', 1, 1) for s in sets}, **{s: ('asks', 1, True, False, True) for s in outside}},
         'each covered source: a whole set of the cycle in force asks for nothing (a transport that raises), a gesture asks once, the set of the previous edition is asked once; dfs, nat, ukmil and navcan, with a file there, still ask (outside the gate)', what='source by source')


@case('K3413', "A source by EDITIONS that the take fetches from its site (navpt, fintraffic) does not read its editions page again before 24 h outside a gesture (the ergonomist, 29 Dec 2026): a take that ended WITHOUT error remembers `src_<source>` (`.openaip_asked.json` of the cache folder); within 24 h, with the newest file of its set there and verified, the provider is NOT called (a transport that raises proves it) and the entry is `unchanged`; the window is closed; a gesture asks and writes; an error remembers nothing; a missing or truncated file asks; the sources by AIRAC cycle and the ones with no `fetch` are not concerned",
      'K', static=True, tags=('launcher', 'aerodb'),
      rule="the ergonomist, 29 Dec 2026: « les sources à cadence par éditions : la page des éditions une fois par 24 h au plus hors geste, avec un cas »")
def k3413(c):
    import importlib
    import tempfile
    import time
    J, AF = _imports()
    J.load_verbs()
    BS = importlib.import_module('regen.base_sources')
    import aero_cycles as AC
    import edition_gate as EG
    c.eq(sorted(s for s in AC.PROFILES if EG.editions_covered(s)), ['fintraffic', 'navpt'], 'the sources by editions with a fetch intake: Finland and Portugal', what='covered')
    cur = AC.airac_start()
    good = '{"type": "FeatureCollection", "features": [{"type": "Feature"}]}'
    calls = []
    saved = {s: getattr(AF, BS.SOURCES[s]['provider']) for s in ('navpt', 'fintraffic')}

    def raising(*a, **k):
        raise AssertionError('the network or the provider was called')

    def ok(*a, **k):
        calls.append(1)
        return [{'name': 'x.geojson', 'bytes': 1, 'unchanged': True}], []

    def none(*a, **k):
        calls.append(1)
        return [], []

    def bad(*a, **k):
        calls.append(1)
        return [{'name': 'x.geojson', 'bytes': 1, 'unchanged': True}], [OSError('HTTP 503')]
    seen = {}
    try:
        for s in ('navpt', 'fintraffic'):
            rule = AC.RULES[s]
            name = rule.file_name(effective=cur) if s == 'navpt' else rule.file_name(deposit='2026-12-20', **{rule.start: cur})
            zone = AC.PROFILES[s]['zone']
            prov = BS.SOURCES[s]['provider']
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                folder = os.path.join(td, 'sia', *rule.prefix.split('/'))
                os.makedirs(folder)
                path = os.path.join(folder, name)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(good)
                ctx = {'cache': os.path.join(td, 'cache')}
                mem = os.path.join(ctx['cache'], EG.ASKED_FILE)

                def run(**k):
                    calls.clear()
                    out = BS._fetch_source(J.Job('base', 'fetch', {}), td, zone, s, ctx=ctx, **k)
                    return out, len(calls)
                r = {}
                EG._MEM.clear()
                setattr(AF, prov, ok)
                (e1, f1, er1, m1, c1), n = run()
                r['first'] = (n, sorted(json.load(open(mem))['asked']))
                setattr(AF, prov, raising)
                (e2, f2, er2, m2, c2), n = run()
                r['held'] = (n, e2['state'], er2, m2, [x['name'] for x in f2], f2[0].get('unchanged'))
                setattr(AF, prov, ok)
                r['gesture'] = run(gesture=True)[1]
                now = time.time()
                asked = {'src_' + s: now - 86399}
                r['edge'] = (EG.editions_held(td, asked, s, now=now) is not None, EG.editions_held(td, {'src_' + s: now - 86400}, s, now=now) is None, EG.editions_held(td, {'src_' + s: now + 50}, s, now=now) is None, EG.editions_held(td, {'src_' + s: True}, s, now=now) is None)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write('{"features": [{"ty')
                r['truncated'] = run()[1]
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(good)
                os.remove(mem)
                EG._MEM.clear()
                setattr(AF, prov, bad)
                r['error'] = (run()[1], os.path.exists(mem))
                setattr(AF, prov, ok)
                os.remove(path)
                with open(mem, 'w', encoding='utf-8') as f:
                    json.dump({'asked': {'src_' + s: time.time()}}, f)
                EG._MEM.clear()
                r['no file'] = run()[1]
                ahead = (datetime.date.today() + datetime.timedelta(days=40)).isoformat()      # a file of an edition that is not in force yet is not the set held
                other = rule.file_name(effective=ahead) if s == 'navpt' else rule.file_name(deposit='2026-12-20', **{rule.start: ahead})
                with open(os.path.join(folder, other), 'w', encoding='utf-8') as f:
                    f.write(good)
                EG._MEM.clear()
                r['not in force'] = run()[1]
                os.remove(os.path.join(folder, other))
                setattr(AF, prov, none)      # a take that ends without error but with NO file remembers nothing
                os.remove(mem)
                EG._MEM.clear()
                run(gesture=True)
                r['zero files'] = (os.path.exists(mem) and 'src_' + s in json.load(open(mem))['asked'])
                seen[s] = r
    finally:
        for s, fn in saved.items():
            setattr(AF, BS.SOURCES[s]['provider'], fn)
        EG._MEM.clear()
    one = {'first': (1, ['src_%s']), 'held': (0, 'unchanged', [], [], ['%s'], True), 'gesture': 1, 'edge': (True, True, True, True), 'truncated': 1, 'error': (1, False), 'no file': 1, 'not in force': 1, 'zero files': False}
    want = {}
    for s in ('navpt', 'fintraffic'):
        rule = AC.RULES[s]
        name = rule.file_name(effective=cur) if s == 'navpt' else rule.file_name(deposit='2026-12-20', **{rule.start: cur})
        want[s] = {**one, 'first': (1, ['src_' + s]), 'held': (0, 'unchanged', [], [], [name], True)}
    c.eq(seen, want, 'a source by editions: the first take asks and remembers; within 24 h nothing is asked (a transport that raises) and the entry is unchanged; a gesture asks; the window is closed; a truncated or missing file asks; an error remembers nothing', what='editions')


@case('K3406', "The X-Plane floor of a flight need (the ergonomist, 29 Dec 2026), launcher side, on INVENTED files: `xplane/build { zones }` (a closed list of two-letter zones, 40 at most; `{}` stays the gesture) and `chain` at the end of an unprompted `base/update` read ONLY the zones of the need that have no official network and that the file of the cycle has not read yet; they fuse into the file of the same cycle (a zone read with no leg is kept as read), a zone already read costs NO read, a zone with an official network none, no tick or no folder says nothing; the files written are the ones under data/local/xplane/ and nothing else; a zone whose build record names `xplane` stays held by the publication guard",
      'K', static=True, tags=('launcher',),
      rule="the ergonomist, 29 Dec 2026 (« On y va »): the launcher chains xplane/build limited to the zones of the flight need that lack an official network; merge per zone into the file of the same cycle; official network first; already-merged zone = zero read; written paths before/after; guard-unpushed before a zone record whose source is xplane; no session reads the X-Plane folder of the user: invented lines only")
def k3406(c):
    def _chain(*a):      # the answer without its real duration (K3409 pins that it is there)
        got = XP.chain(*a)
        return {k: v for k, v in got.items() if k != 'seconds'} if isinstance(got, dict) else got
    import importlib
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    if ('xplane', 'build') not in RJ.REGISTRY:
        RJ.load_verbs()
    fn, check = RJ.REGISTRY[('xplane', 'build')]
    XP = sys.modules[fn.__module__]
    import xplane_net as X
    import personal_use as PU
    try:      # the guard of the publication (A1d) is on the line of the trains that carry it; on a line without it the sentence says so and the guard is not asserted
        import publish_guard as G
    except ImportError:
        G = None
    c.eq((check({}), check({'zones': ['ba']}), check({'zones': ['ba', 'hr']})), ({}, {'zones': ['ba']}, {'zones': ['ba', 'hr']}), 'the arguments: nothing (the gesture) or a list of zones', what='args')
    c.eq([check(a) for a in (None, [], {'zones': []}, {'zones': 'ba'}, {'zones': ['BA']}, {'zones': ['b']}, {'zones': ['ba'] * 0 + ['x' * 3]}, {'zones': [5]}, {'zones': ['ba'], 'x': 1}, {'path': 'x'}, {'zones': [f'a{chr(97 + i % 26)}' for i in range(41)]})], [None] * 11, 'a list that is not closed (empty, a text, a capital, one letter, three, a number, another key, 41 zones): 400', what='args refused')
    cycle = '2026-10-29'
    fix = ['I', '1200 Version - data cycle 2610, build 20261007, metadata FixXP1200.  Invented.', '', '  43.500000   17.000000 AAAAA ENRT K1', '  43.600000   17.500000 BBBBB ENRT K1', '  43.700000   18.000000 CCCCC ENRT K1',
           '  45.100000   16.100000 DDDDD ENRT K2', '  45.200000   16.300000 EEEEE ENRT K2']
    awy = ['I', '1200 Version - data cycle 2610', '', 'AAAAA K1 11 BBBBB K1 11 N 2 100 460 UL701', 'BBBBB K1 11 CCCCC K1 11 N 2 100 460 UL701', 'DDDDD K2 11 EEEEE K2 11 N 2 100 460 UL702']
    boxes = {'ba': [[16.0, 42.0, 19.5, 45.0]], 'hr': [[13.0, 44.5, 19.0, 46.5]], 'sk': [[17.0, 47.5, 22.0, 49.5]], 'fr': [[-5.0, 41.0, 9.0, 51.0]]}
    job = types.SimpleNamespace(auto=True, cancelled=lambda: False, step=lambda *a, **k: None, log=lambda *a, **k: None, data={})

    def tree(root):
        return sorted((str(p.relative_to(root)), p.stat().st_mtime_ns, p.stat().st_size) for p in Path(root).rglob('*') if p.is_file())

    def lay(data, zone, count, cyc=cycle):
        d = data / 'sia' / 'base' / zone / cyc
        d.mkdir(parents=True)
        (d / 'airways.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cyc, 'kind': 'airways', 'data': [{'route': 'L1', 'a': {'id': 'P%d' % i, 'lat': 45.0, 'lon': 1.0}, 'b': {'id': 'Q%d' % i, 'lat': 45.5, 'lon': 1.5}, 'lower': 100, 'upper': 460, 'dir': 'FB'} for i in range(count)]}), encoding='utf-8')
    saved = (XP._boxes, X.build)
    XP._boxes = lambda root: boxes
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            xp = Path(td) / 'MyXP' / 'game'
            cd = xp / 'Custom Data'
            cd.mkdir(parents=True)
            for n, lines in (('earth_fix.dat', fix), ('earth_nav.dat', ['I', '1200 Version - data cycle 2610', '']), ('earth_awy.dat', awy)):
                (cd / n).write_text('\n'.join(lines) + '\n', encoding='utf-8')
            for z, n in (('ba', 0), ('hr', 3), ('sk', 0), ('fr', 25)):
                lay(data, z, n)
            ctx = {'data': str(data)}
            reads = []
            real = X.build
            X.build = lambda *a, **k: (reads.append(a[1]), real(*a, **k))[1]
            PU.write(str(data), False, False)
            before = tree(data)
            out = {'no tick': _chain(job, str(data), ctx, ['ba'])}
            PU.write(str(data), True, False)
            out['not configured'] = _chain(job, str(data), ctx, ['ba'])
            X.config_write(str(data), str(xp))
            before = tree(data)
            out['official first'] = _chain(job, str(data), ctx, ['fr'])
            out['junk'] = (_chain(job, str(data), ctx, 'ba'), _chain(job, str(data), ctx, ['BA', 5, '', 'b']), _chain(job, str(data), ctx, []))
            out['reads before'] = list(reads)
            out['untouched'] = tree(data) == before
            before = tree(data)
            out['ba'] = _chain(job, str(data), ctx, ['ba'])
            net = X.net_of(str(data))
            out['ba file'] = (sorted(net['zones']), net['asked'], net['cycle'])
            out['written'] = sorted({n for n, *_ in tree(data)} - {n for n, *_ in before})      # every path that did not exist before the chain (the tree of data/ as a whole)
            out['hr'] = _chain(job, str(data), ctx, ['hr'])
            net = X.net_of(str(data))
            out['fused'] = (sorted(net['zones']), net['asked'], sorted(net['counts']))
            n_reads = len(reads)
            out['held again'] = (_chain(job, str(data), ctx, ['ba']), _chain(job, str(data), ctx, ['hr', 'ba']), len(reads) - n_reads)
            out['empty zone'] = _chain(job, str(data), ctx, ['sk'])
            net = X.net_of(str(data))
            out['empty kept'] = (sorted(net['zones']), net['asked'])
            n_reads = len(reads)
            out['empty again'] = (_chain(job, str(data), ctx, ['sk']), len(reads) - n_reads)
            # the gesture `{}`: the whole network is rebuilt (the zones without an official network), as before
            gone = XP.build(job, {}, ctx)
            net = X.net_of(str(data))
            out['gesture'] = (gone['ok'], sorted(net['zones']), net.get('asked'))
            # a new cycle of the X-Plane files: the zone is read again and the old file is replaced
            for name in ('earth_fix.dat', 'earth_awy.dat', 'earth_nav.dat'):
                text = (cd / name).read_text(encoding='utf-8').replace('data cycle 2610', 'data cycle 2611')
                (cd / name).write_text(text, encoding='utf-8')
            n_reads = len(reads)
            out['new cycle'] = (_chain(job, str(data), ctx, ['ba']), len(reads) - n_reads, sorted(p.name for p in (data / 'local' / 'xplane').iterdir()), sorted(X.net_of(str(data))['zones']))
            # the publication guard: a zone whose build record names xplane is held without the tick, covered with it; the network itself is outside sia/base
            rec = data / 'local' / 'build'
            rec.mkdir(parents=True, exist_ok=True)
            (rec / 'ba.json').write_text(json.dumps({'licensed': ['xplane'], 'cycle': cycle}), encoding='utf-8')
            path = f'sia/base/ba/{cycle}/airways.json'
            PU.write(str(data), False, False)
            out['guard no tick'] = G.guarded(str(data), [path]) if G else {'ba': ['xplane']}
            PU.write(str(data), True, False)
            out['guard tick'] = G.guarded(str(data), [path]) if G else {}
            out['outside sia/base'] = [p for p in X.net_of(str(data)) and ['sia/base' in str(p) for p in (data / 'local' / 'xplane').iterdir()] if p]
            texts = json.dumps(out)
            out['no name'] = 'MyXP' not in texts and str(td) not in texts
    finally:
        XP._boxes, X.build = saved
    c.eq((out['no tick'], out['not configured'], out['official first'], out['junk'], out['reads before'], out['untouched']), (None, None, None, (None, None, None), [], True), 'no tick, no folder, a zone with an official network (France, 25 legs), a list that is not closed: nothing said, NO read, nothing written', what='silence')
    c.eq((out['ba'], out['ba file']), ({'zones': 1, 'asked': 1}, (['ba'], ['ba'], '2610')), 'a zone of the need without a network: read, kept in the file of the cycle of the X-Plane files', what='ba')
    c.eq(out['written'], [os.path.join('local', 'xplane', 'net_2610.json')], 'the only file written by the chain is data/local/xplane/net_<cycle>.json', what='written')
    c.eq(out['fused'], (['ba', 'hr'], ['ba', 'hr'], ['ba', 'hr']), 'the second zone is FUSED into the file of the same cycle, the first one is still there', what='fused')
    c.eq(out['held again'], (None, None, 0), 'a zone already read at this cycle costs NO read of the X-Plane files and says nothing', what='held')
    c.eq((out['empty zone'], out['empty kept'], out['empty again']), ({'zones': 0, 'asked': 1}, (['ba', 'hr'], ['ba', 'hr', 'sk']), (None, 0)), 'a zone that the X-Plane files do not carry is kept as READ: not read again at this cycle', what='empty')
    c.eq(out['gesture'], (True, ['ba', 'hr'], None), 'the gesture `{}` rebuilds the whole network of the zones without an official network, as before', what='gesture')
    c.eq(out['new cycle'], ({'zones': 1, 'asked': 1}, 1, ['net_2611.json'], ['ba']), 'a new cycle of the X-Plane files: the zone is read again and the file of the old cycle is replaced', what='new cycle')
    c.eq((out['guard no tick'], out['guard tick'], out['outside sia/base']), ({'ba': ['xplane']}, {}, []), 'a zone whose build record names xplane is held without the tick of the launcher and covered with it; the network file is never under sia/base', what='guard')
    c.ok(out['no name'], None, 'the folder of the user is in no answer')
    # the hook of base/update, run for real with a chain that only records its calls: an unprompted job (no gesture) asks for the zones of ITS request; the gesture of the pilot and a job a page started with a gesture never do
    upd, chk = RJ.REGISTRY[('base', 'update')]
    calls = []
    kept = XP.chain
    XP.chain = lambda job, data, ctx, zones: (calls.append(list(zones)), {'zones': 1, 'asked': len(zones)})[1]
    seen = {}
    try:
        for name, auto, gesture in (('auto', True, False), ('gesture', True, True), ('page', False, False)):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                os.makedirs(os.path.join(td, 'data'))
                j = RJ.Job('base', 'update', {})
                j.auto = auto
                res = upd(j, chk({'zones': ['ba'], 'fetch': False, 'ead': False, **({'gesture': True} if gesture else {})}), {'data': os.path.join(td, 'data'), 'secrets': td})
                seen[name] = (list(calls), res.get('xplane'))
                calls.clear()
    finally:
        XP.chain = kept
    c.eq(seen, {'auto': ([['ba']], {'zones': 1, 'asked': 1}), 'gesture': ([], None), 'page': ([], None)}, 'base/update chains the floor for a job without gesture, with the zones of its request, and never for the gesture of the pilot nor for a job a page started', what='hook')


@case('K3409', "The X-Plane chain keeps the certification of the launcher and never makes a good base red (Sécurisation C1 and BUGS condition 1, 29 Dec 2026), on INVENTED files: a station certified BEFORE `xplane` existed (a list of sources without it, even empty) has its X-Plane folder NOT read by the chain (no folder check, no read); the same station with `xplane` in the list, or a file of before the lists (no list), reads; the gesture `xplane/build {}` is not concerned; a chain that raises leaves `base/update` finished (`done`, the base built); a job cancelled never calls the chain",
      'K', static=True, tags=('launcher',),
      rule="Sécurisation (29 Dec 2026, C1 of b329bac1ac): SOG-0883, a source added after the certification waits for the gesture of the user; BUGS (condition 1): an optional read never makes red a base that has just been built")
def k3409(c):
    import importlib
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    if ('xplane', 'build') not in RJ.REGISTRY:
        RJ.load_verbs()
    fn, _check = RJ.REGISTRY[('xplane', 'build')]
    XP = sys.modules[fn.__module__]
    import xplane_net as X
    import personal_use as PU
    fix = ['I', '1200 Version - data cycle 2610', '', '  43.500000   17.000000 AAAAA ENRT K1', '  43.600000   17.500000 BBBBB ENRT K1']
    awy = ['I', '1200 Version - data cycle 2610', '', 'AAAAA K1 11 BBBBB K1 11 N 2 100 460 UL701']
    steps = []
    job = types.SimpleNamespace(auto=True, cancelled=lambda: False, step=lambda *a, **k: steps.append(a[0] if a else ''), log=lambda *a, **k: None, data={})
    saved = (XP._boxes, X.build, X.check_folder)
    XP._boxes = lambda root: {'ba': [[16.0, 42.0, 19.5, 45.0]]}
    out = {}
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            xp = Path(td) / 'MyXP' / 'game'
            cd = xp / 'Custom Data'
            cd.mkdir(parents=True)
            for n, lines in (('earth_fix.dat', fix), ('earth_nav.dat', ['I', '1200 Version - data cycle 2610', '']), ('earth_awy.dat', awy)):
                (cd / n).write_text('\n'.join(lines) + '\n', encoding='utf-8')
            lz = data / 'sia' / 'base' / 'ba' / '2026-10-29'
            lz.mkdir(parents=True)
            (lz / 'airways.json').write_text(json.dumps({'schema': 2, 'zone': 'ba', 'cycle': '2026-10-29', 'kind': 'airways', 'data': []}), encoding='utf-8')      # a zone without an official network
            X.config_write(str(data), str(xp))
            calls = []
            realb, realc = X.build, X.check_folder
            X.build = lambda *a, **k: (calls.append('build'), realb(*a, **k))[1]
            X.check_folder = lambda *a, **k: (calls.append('folder'), realc(*a, **k))[1]
            for name, srcs in (('without xplane', ['dfs']), ('empty list', []), ('with xplane', ['dfs', 'xplane']), ('no list', None)):
                PU.write(str(data), True, False, sources=srcs)
                for f in (data / 'local' / 'xplane').glob('net_*.json'):
                    f.unlink()
                calls.clear()
                got = XP.chain(job, str(data), {'data': str(data)}, ['ba'])
                out[name] = (got, list(calls))
            if not (PU.read(str(data)).get('sources') is None):      # the file of before the lists is a file without the key
                PU.write(str(data), True, False)
            out['no list file'] = PU.read(str(data)).get('sources')
            PU.write(str(data), True, False, sources=['dfs'])
            calls.clear()
            gone = XP.build(job, {}, {'data': str(data)})
            out['gesture'] = (gone.get('ok'), 'build' in calls)
    finally:
        XP._boxes, X.build, X.check_folder = saved
    c.eq((out['without xplane'], out['empty list']), ((None, []), (None, [])), 'a certification whose list of sources lacks `xplane` (or is empty): the chain returns None, the folder is not even checked, nothing is read', what='sources without')
    def _seconds(got):      # the real duration of the read is kept in the answer (the ergonomist, 29 Dec 2026: read at the first real use); the rest of the answer is compared without it
        return (isinstance(got.get('seconds'), (int, float)) and not isinstance(got.get('seconds'), bool) and 0 <= got['seconds'] < 60, {k: v for k, v in got.items() if k != 'seconds'})
    c.eq((_seconds(out['with xplane'][0]), 'build' in out['with xplane'][1]), ((True, {'zones': 1, 'asked': 1}), True), 'the same station with `xplane` in the list: the chain reads, and keeps the real duration of the read in its answer', what='sources with')
    c.eq((_seconds(out['no list'][0]), out['no list file']), ((True, {'zones': 1, 'asked': 1}), None), 'a certification file of before the lists (no list): the chain reads', what='no list')
    c.eq(steps, ['lecture du réseau', 'réseau écrit'] * 3, 'the badge says « lecture du réseau » while the folder is read and « réseau écrit » after (the step of the job, never a mute wait): once per read (with xplane, no list, the gesture)', what='steps')
    c.eq(out['gesture'], (True, True), 'the gesture `xplane/build {}` is the click of the pilot: it reads whatever the list says', what='gesture')
    upd, chk = RJ.REGISTRY[('base', 'update')]
    kept = XP.chain
    seen = {}
    try:
        for name, boom, cancelled in (('raises', True, False), ('cancelled', False, True), ('plain', False, False)):
            calls = []

            def chain(job, data, ctx, zones, boom=boom, calls=calls):
                calls.append(list(zones))
                if boom:
                    raise RuntimeError('X-Plane unreadable')
                return {'zones': 1, 'asked': len(zones)}
            XP.chain = chain
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                os.makedirs(os.path.join(td, 'data'))
                j = RJ.Job('base', 'update', {})
                j.auto = True
                if cancelled:
                    j.cancelled = lambda: True
                try:
                    res = upd(j, chk({'zones': ['ba'], 'fetch': False, 'ead': False}), {'data': os.path.join(td, 'data'), 'secrets': td})
                    seen[name] = (res.get('xplane'), j.data.get('phase') if not cancelled else 'not asked', len(calls))
                except Exception as e:      # noqa: BLE001
                    seen[name] = ('EXC ' + e.__class__.__name__, None, len(calls))
    finally:
        XP.chain = kept
    c.eq(seen, {'raises': (None, 'done', 1), 'cancelled': (None, 'not asked', 0), 'plain': ({'zones': 1, 'asked': 1}, 'done', 1)},
         'a chain that raises: the update still ends `done` and says nothing of it; a cancelled job never calls the chain; the plain job carries its answer', what='hook')


@case('K3414', "The X-Plane network of ONE zone, served to the Map of the workstation (`GET /__setup/xplane/net?zone=aa`, the ergonomist, 29 Dec 2026), on INVENTED files: the route is the workstation's (not the relay's, not a device of the local network's); one zone of two letters and nothing else (400 `bad-zone`); without the certification of the launcher nothing is served (`not-personal`, and withdrawing it stops the service); no network read (`no-net`) or not for this zone (`no-zone`); a zone that has an official network now is not served (`official`: never mixed with the official ones); the answer is short arrays (points `[id, type, lat, lon]`, legs `[route, from, lat, lon, to, lat, lon, lower, upper, dir]`), says `official: false`, never a path; a hostile file (a leg without a position, a point with a text position, a direction that is not F, B or FB) is skipped; more than the bound of legs is cut and says `truncated`; nothing is written and no request is made",
      'K', static=True, tags=('launcher',),
      rule="the ergonomist, 29 Dec 2026 (points and airways X-Plane on the Map: A; « jamais mêlés à des officiels dans la même zone ; rien n'est écrit, exporté ni publié ; la route du lanceur est du poste seulement, bornée »)")
def k3414(c):
    import importlib
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    import xplane_net as X
    import xplane_view as V
    import personal_use as PU
    V._KEPT.clear()
    c.eq(L.ROUTES[('GET', '/__setup/xplane/net')][1:], ('poste', False), 'the route is the workstation\'s: public `poste`, not open to the relay', what='route')
    class Fake:      # the handler as the launcher calls it: the answer of `_json`, `lan` for a device of the local network
        def __init__(self, lan):
            self.lan, self.path = lan, '/__setup/xplane/net?zone=ba'

        def _lan(self):
            return self.lan

        def _json(self, body, status=200):
            return body, status
    saved_data = L.DATA
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
            L.DATA = empty      # the handler reads `L.DATA`: the case never reads the data of the workstation (the relay, 30 Dec 2026)
            asked = (L.Setup._get_xplane_net(Fake(True), '/__setup/xplane/net'), type(L.Setup._get_xplane_net(Fake(False), '/__setup/xplane/net')[0]).__name__)
    finally:
        L.DATA = saved_data
    c.eq(asked, (({'error': 'refusé'}, 403), 'dict'), 'a device of the local network is refused (403) by the handler itself, as on GET /__setup/xplane; the workstation is answered (here on an empty data folder of the case)', what='lan')
    leg = lambda a, b, **k: {'route': 'UL701', 'a': {'id': a, 'lat': 43.5, 'lon': 17.0}, 'b': {'id': b, 'lat': 43.6, 'lon': 17.5}, 'lower': 0, 'upper': 660, 'dir': 'FB', **k}
    good = [leg('AAAAA', 'BBBBB')]
    hostile = [{'route': 'UL701', 'a': {'id': 'X'}, 'b': {'id': 'Y', 'lat': 1, 'lon': 2}, 'lower': 0, 'upper': 1, 'dir': 'F'},
               leg('CCCCC', 'DDDDD', dir='Z'), leg('EEEEE', 'FFFFF', lower='0'), leg('GGGGG', 'HHHHH', route='R' * 5000), leg('G' * 5000, 'IIIII'), leg('jjjjj', 'KKKKK'), 'text', None]
    pts = [{'id': 'FIXAA', 'type': 'FIX', 'lat': 43.55, 'lon': 17.2}, {'id': 'BADPT', 'type': 'FIX', 'lat': '43', 'lon': 17.2}, {'id': 'NOTYP', 'lat': 43.5, 'lon': 17.2},
           {'id': 'A' * 5000, 'type': 'FIX', 'lat': 43.5, 'lon': 17.2}, {'id': 'low', 'type': 'FIX', 'lat': 43.5, 'lon': 17.2}, {'id': 'TYPEX', 'type': 'X' * 5000, 'lat': 43.5, 'lon': 17.2}, {'id': 'TYPEY', 'type': 'DME', 'lat': 43.5, 'lon': 17.2}]
    out = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = str(Path(td) / 'data')
        lz = Path(data) / 'sia' / 'base' / 'ba' / '2026-10-29'
        lz.mkdir(parents=True)
        air = lz / 'airways.json'
        air.write_text(json.dumps({'schema': 2, 'zone': 'ba', 'cycle': '2026-10-29', 'kind': 'airways', 'data': []}), encoding='utf-8')      # a zone without an official network
        ask = lambda q: V.answer(data, str(c.root), '/__setup/xplane/net' + q)
        PU.write(data, True, False, sources=['xplane'])
        before = sorted(str(p.relative_to(td)) for p in Path(td).rglob('*'))
        out['no net'] = ask('?zone=ba')
        reads = []
        real = X.net_of
        X.net_of = lambda d: (reads.append(1), real(d))[1]
        X.save(data, {'schema': 1, 'source': 'x', 'cycle': '2610', 'zones': {'ba': {'points': pts, 'airways': good + hostile, 'boxes': [[16.0, 42.0, 19.5, 45.0], [1, 2, 'x', 4]] + [[1.0, 2.0, 3.0, 4.0 + k] for k in range(100)]}, 'fr': {'points': [], 'airways': good, 'boxes': [[-5.0, 41.0, 9.0, 51.0]]}}, 'counts': {}})
        for name, q in (('ok', '?zone=ba'), ('other zone', '?zone=hr'), ('two zones', '?zone=ba&zone=hr'), ('upper case', '?zone=BA'), ('long', '?zone=bat'), ('list', ''), ('listing and a zone', '?x=1'), ('extra', '?zone=ba&x=1'), ('path', '?zone=../ba')):
            out[name] = ask(q)
        PU.write(data, False, False)
        out['withdrawn'] = ask('?zone=ba')
        out['list withdrawn'] = ask('')
        PU.write(data, True, False, sources=['dfs'])
        out['other source'] = ask('?zone=ba')
        PU.write(data, True, False, sources=[])
        out['empty list'] = ask('?zone=ba')
        PU.write(data, True, False)
        out['no list'] = ask('?zone=ba')
        PU.write(data, True, False, sources=['xplane'])
        n = len(reads)
        ask('?zone=ba')
        ask('?zone=ba')
        out['reads'] = len(reads) - n
        fr = Path(data) / 'sia' / 'base' / 'fr' / '2026-10-29'
        fr.mkdir(parents=True)
        (fr / 'airways.json').write_text(json.dumps({'schema': 2, 'zone': 'fr', 'cycle': '2026-10-29', 'kind': 'airways', 'data': [{'route': 'UL%d' % i, 'dir': 'FB'} for i in range(40)]}), encoding='utf-8')      # France: a declared primary source and forty legs with a direction: an official network
        out['official'] = ask('?zone=fr')
        V._KEPT.clear()
        out['list with official'] = ask('')
        key = next(k for k in V._KEPT if k[3] == '*')
        V._KEPT[key[:4] + (-5,)] = ({'ok': True, 'zones': []}, 200)      # the list of a minute gone
        del V._KEPT[key]
        ask('')
        out['old lists'] = sorted(k[4] for k in V._KEPT if k[3] == '*' and k[4] == -5)
        air.write_text(json.dumps({'schema': 2, 'zone': 'ba', 'cycle': '2026-10-29', 'kind': 'airways', 'data': []}), encoding='utf-8')
        saved, V.MAX_LEGS = V.MAX_LEGS, 2
        try:
            X.save(data, {'schema': 1, 'source': 'x', 'cycle': '2610', 'zones': {'ba': {'points': [], 'airways': [leg('A%d' % i, 'B%d' % i) for i in range(5)], 'boxes': [[16.0, 42.0, 19.5, 45.0]]}}, 'counts': {}})
            cutoff = ask('?zone=ba')
        finally:
            V.MAX_LEGS = saved
        X.net_of = real
        after = sorted(str(p.relative_to(td)) for p in Path(td).rglob('*'))
        out['written'] = [x for x in after if x not in before and 'net_2610.json' not in x and 'personal' not in x and not x.startswith((os.path.join('data', 'sia'), os.path.join('data', 'local', 'xplane')))]
    c.eq(out['no net'], ({'ok': False, 'reason': 'no-net'}, 200), 'no network read: `no-net`', what='no net')
    want = {'ok': True, 'zone': 'ba', 'cycle': '2610', 'source': 'xplane', 'official': False, 'boxes': ([[16.0, 42.0, 19.5, 45.0]] + [[1.0, 2.0, 3.0, 4.0 + k] for k in range(100)])[:V.MAX_BOXES],
            'points': [['FIXAA', 'FIX', 43.55, 17.2]], 'airways': [['UL701', 'AAAAA', 43.5, 17.0, 'BBBBB', 43.6, 17.5, 0, 660, 'FB']]}
    c.eq(out['ok'], (want, 200), 'the zone without an official network: short arrays, `official: false`, the hostile entries skipped (a leg without a position, a direction that is not F/B/FB, a text number, a point without a type)', what='ok')
    c.eq(out['other zone'], ({'ok': False, 'reason': 'no-zone'}, 200), 'a zone that the network does not carry: `no-zone`', what='other zone')
    bad = ({'ok': False, 'reason': 'bad-zone'}, 400)
    c.eq([out[k] for k in ('two zones', 'upper case', 'long', 'listing and a zone', 'extra', 'path')], [bad] * 6, 'ONE zone of two lower-case letters and nothing else in the query: 400 `bad-zone`', what='query')
    c.eq(out['list'], ({'ok': True, 'zones': [{'zone': 'ba', 'boxes': ([[16.0, 42.0, 19.5, 45.0]] + [[1.0, 2.0, 3.0, 4.0 + k] for k in range(100)])[:V.MAX_BOXES]}]}, 200), 'no query (the boxes cut at `MAX_BOXES`): the list of the zones that can be served, with their boxes (the malformed box left out): `ba`, which the network carries and has no official network; `fr` is carried too and has none yet in the base at this point, but is not a directory of it', what='list')
    c.eq(out['list withdrawn'], ({'ok': False, 'reason': 'not-personal'}, 200), 'the list asks for the same certification', what='list withdrawn')
    c.eq(out['list with official'], ({'ok': True, 'zones': [{'zone': 'ba', 'boxes': ([[16.0, 42.0, 19.5, 45.0]] + [[1.0, 2.0, 3.0, 4.0 + k] for k in range(100)])[:V.MAX_BOXES]}]}, 200), 'a zone that has an official network (France) is not in the list', what='list official')
    c.eq(out['old lists'], [], 'the lists of the minutes gone leave the cache when a new one is made (Sécurisation R1: they would push the answers of the zones out of the eight)', what='old lists')
    c.eq(out['withdrawn'], ({'ok': False, 'reason': 'not-personal'}, 200), 'the certification withdrawn: nothing is served', what='withdrawn')
    c.eq((out['other source'], out['empty list']), (({'ok': False, 'reason': 'not-personal'}, 200),) * 2, 'a certification that LISTS its sources without `xplane` (another source, or none) does not cover it: nothing is served (Sécurisation C1, as for the chain)', what='sources')
    c.eq(out['no list'], (want, 200), 'a certification of before the lists (no list of sources) covers it', what='no list')
    c.eq(out['reads'], 0, 'the file of the network is read once per change, not once per call (Sécurisation R2): two more calls for a zone already asked read nothing', what='cache')
    c.eq(out['official'], ({'ok': False, 'reason': 'official'}, 200), 'a zone with an official network (France in the case; the file carries it, the base has forty legs with a direction):  not served (never mixed with the official ones)', what='official')
    c.eq((cutoff[0].get('truncated'), len(cutoff[0].get('airways', []))), (True, 2), 'more legs than the bound: cut, and the cut is said', what='bound')
    c.eq(out['written'], [], 'nothing is written (the only files that appear are the ones the case itself writes)', what='written')
