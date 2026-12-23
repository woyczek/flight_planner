"""Area K - the ORDER of the reads when the pilot clicks an aerodrome (the ergonomist through the relay, 23 Dec 2026: « la VAC d'abord, le sol en
parallèle, les procédures en série, jamais deux demandes au SIA en même temps »; written accords of BUGS for tools/regen_jobs.py and tools/outbound.py).

Rules covered
  * K2520 the pair of the click (tools/regen_pair.py): ground/fetch runs BESIDE proc/eaip-fetch and the other way round, through Jobs.start; never two of
    the same verb, never a third job; the job of the pair that stays holds the place for any other operation; each one is cancelled alone.
  * K2521 commit_outputs commits one at a time: two jobs that end together never meet on .git/index.lock, and both commits are made.
  * K2522 the gate per host (tools/host_gate.py) through the real opener of the launcher (outbound.opener) and a fake site in the process: never two
    requests in flight to the SIA; the chart of a gesture (`what='cartes'`) before the documents waiting; no famine; a bounded wait says « busy »;
    the gate is free again after an exception, a HEAD, a response read to its end or closed; another host has no gate.
  * K2523 where the gate takes its hosts and where it hangs (static): the closed table of hosts, the one opener, the delivery list.
  * K2524 the bench of the click: A, then B four seconds later, through the real launcher (Jobs, Reception, chart_cache) and a fake SIA and Overpass:
    no two requests to the SIA together, no address asked twice, the VAC of B before the documents of A that wait, the ground of B without
    waiting for the procedures of A, and the procedures of A finish before those of B.
No network: urllib's https handler is replaced by a fake site in the process; an unknown host raises. Throwaway folders only, never data/.
"""
import email.message
import io
import json
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import urllib.response
from pathlib import Path

from lib import ROOT, case

SIA = 'www.sia.aviation-civile.gouv.fr'
RULE = ('The ergonomist through the relay, 23 Dec 2026: « VAC d\'abord, sol en parallèle, procédures en série, jamais deux demandes au SIA en même temps ; '
        'les procédures de A reprennent là où elles en étaient, avant celles de B, et rien de ce qui est déjà pris n\'est redemandé »')


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


class _Site:
    """A fake https site in the process: every request is logged (host, kind, method path, start, end); `lat` gives the time of an answer."""

    def __init__(self, answer, lat):
        self.answer, self.lat, self.log, self.lk, self.t0 = answer, lat, [], threading.Lock(), time.perf_counter()
        self.live, self.most = {}, {}

    def __enter__(self):
        self.saved = urllib.request.HTTPSHandler.https_open
        site = self

        def https_open(handler, req):
            parts = urllib.parse.urlsplit(req.full_url)      # the TARGET (with the closed proxy door of the bench, req.host is the door), never contacted
            host, method = (parts.hostname or '').lower(), req.get_method()
            path = parts.path + ('?' + parts.query if parts.query else '')
            kind, body = site.answer(host, method, path)
            with site.lk:
                site.live[host] = site.live.get(host, 0) + 1
                site.most[host] = max(site.most.get(host, 0), site.live[host])
            t = time.perf_counter() - site.t0
            try:
                time.sleep(site.lat.get(kind, 0.01))
                if kind == 'boom':
                    raise ConnectionError('the fake site breaks')
            finally:
                with site.lk:
                    site.live[host] -= 1
                    site.log.append((host, kind, f'{method} {path}', round(t, 3), round(time.perf_counter() - site.t0, 3)))
            h = email.message.Message()
            h['Content-Length'] = str(len(body))
            r = urllib.response.addinfourl(io.BytesIO(body), h, req.full_url, 200)
            r.msg = 'OK'
            return r
        urllib.request.HTTPSHandler.https_open = https_open
        return self

    def __exit__(self, *exc):
        urllib.request.HTTPSHandler.https_open = self.saved
        return False

    def overlaps(self, host):
        spans = sorted((a, b) for h, _, _, a, b in self.log if h == host)
        return sum(1 for i in range(len(spans)) for j in range(i + 1, len(spans)) if spans[j][0] < spans[i][1])


# ------------------------------------------------------------------------------------------------------------------- K2520 : la paire
@case('K2520', 'The pair of the click (tools/regen_pair.py): ground/fetch starts BESIDE a running proc/eaip-fetch and the other way round, through Jobs.start, instead of 409 '
      '« busy »; a second job of the same verb, a third job, or another operation while the pair runs keep the 409 of today, `running` naming what runs (also the job of the '
      'pair that stays alone on the place beside); each one is cancelled alone, without touching the other',
      'K', static=True, tags=('launcher',), rule=RULE + ' ; BUGS (23 Dec 2026): « seulement cette paire, un seul à côté à la fois, tout le reste de la place inchangé »')
def k2520(c):
    _tools()
    import regen_jobs as J
    gates = {k: threading.Event() for k in ('ground', 'proc', 'other')}

    def held(name):
        def fn(job, a, ctx):
            while not gates[name].wait(0.02):
                if job.cancelled():
                    return {'ok': False, 'reason': 'cancelled'}
            return {'ok': True}
        return fn
    reg = {('ground', 'fetch'): (held('ground'), lambda a: a), ('proc', 'eaip-fetch'): (held('proc'), lambda a: a),
           ('base', 'build'): (held('other'), lambda a: a)}
    td = Path(tempfile.mkdtemp())
    (td / 'data').mkdir()

    def fresh():
        for g in gates.values():
            g.clear()
        return J.Jobs(reg, {'data': str(td / 'data'), 'secrets': str(td / 's')}, min_gap={})

    def state(jobs, jid):
        end = time.time() + 5
        while time.time() < end:
            v = jobs.view(jid) or {}
            if v.get('state') not in ('running', 'waiting', None):
                return v.get('state')
            time.sleep(0.02)
        return 'running'
    seen = {}
    for first, second in ((('proc', 'eaip-fetch'), ('ground', 'fetch')), (('ground', 'fetch'), ('proc', 'eaip-fetch'))):
        jobs = fresh()
        a = jobs.start(*first, {'icao': 'LFXC'}, author='TST')
        b = jobs.start(*second, {'icao': 'LFXD'}, author='TST')
        same = jobs.start(*first, {'icao': 'LFXD'}, author='TST')
        third = jobs.start('base', 'build', {}, author='TST')
        running = (third.get('running') or {}).get('verb')
        jobs.cancel(b.get('job')) if b.get('ok') else None
        b_state, a_live = state(jobs, b.get('job')) if b.get('ok') else None, (jobs.view(a.get('job')) or {}).get('state')
        seen[f'{first[0]} then {second[0]}'] = (a.get('ok'), b.get('ok'), same.get('status'), third.get('status'), running, b_state, a_live)
        gates['ground'].set(), gates['proc'].set()
        state(jobs, a.get('job'))
    c.eq(seen, {'proc then ground': (True, True, 409, 409, 'eaip-fetch', 'cancelled', 'running'),
                'ground then proc': (True, True, 409, 409, 'fetch', 'cancelled', 'running')},
         'B starts beside A without 409; the same verb twice and a third operation keep the 409, `running` names the job on the place; cancelling B leaves A running', what='pair')
    # the job of the pair that stays alone on the place beside still holds the place
    jobs = fresh()
    a = jobs.start('proc', 'eaip-fetch', {'icao': 'LFXC'}, author='TST')
    b = jobs.start('ground', 'fetch', {'icao': 'LFXD'}, author='TST')
    gates['proc'].set()
    a_end = state(jobs, a['job'])
    other = jobs.start('base', 'build', {}, author='TST')
    again = jobs.start('ground', 'fetch', {'icao': 'LFXC'}, author='TST')
    view = jobs.running()
    gates['ground'].set()
    b_end = state(jobs, b['job'])
    after = jobs.start('base', 'build', {}, author='TST')
    gates['other'].set()
    state(jobs, after.get('job'))
    c.eq((a_end, other.get('status'), other.get('job') == b['job'], again.get('status'), (view or {}).get('id') == b['job'], b_end, after.get('ok')),
         ('done', 409, True, 409, True, 'done', True),
         'A done, B alone beside: another operation and a second ground get 409 naming B, running() names B; once B ends the place is free', what='alone')
    # a job outside the pair stays refused beside either of them
    jobs = fresh()
    o = jobs.start('base', 'build', {}, author='TST')
    g = jobs.start('ground', 'fetch', {'icao': 'LFXC'}, author='TST')
    p = jobs.start('proc', 'eaip-fetch', {'icao': 'LFXC'}, author='TST')
    gates['other'].set()
    state(jobs, o['job'])
    c.eq((g.get('status'), p.get('status')), (409, 409), 'beside another operation, neither job of the pair starts', what='outside')


# ------------------------------------------------------------------------------------------------------------------- K3363 : la file du RAD derrière la paire
@case('K3363', 'The pair of the click and the RAD of a flight (tools/regen_jobs.py, 29 Dec 2026): while the job of the pair stays ALONE on the place beside, an `auto` '
      'route/rad-take enters the resume queue as it does behind any running job (regen_auto.queue_busy), never a 409; a gesture of the same verb, and any other operation, '
      'keep the 409 naming the job of the pair; the entry leaves the queue only once the job of the pair has ended (Jobs.resume_tick)',
      'K', static=True, tags=('launcher',), rule=RULE + ' ; BUGS (RAD au besoin d\'un vol) : « la file de reprise, jamais un 409 »')
def k3363(c):
    _tools()
    import regen_auto
    import regen_jobs as J
    gates = {k: threading.Event() for k in ('ground', 'proc', 'rad')}

    def held(name):
        def fn(job, a, ctx):
            while not gates[name].wait(0.02):
                if job.cancelled():
                    return {'ok': False, 'reason': 'cancelled'}
            return {'ok': True}
        return fn
    reg = {('ground', 'fetch'): (held('ground'), lambda a: a), ('proc', 'eaip-fetch'): (held('proc'), lambda a: a),
           ('route', 'rad-take'): (held('rad'), lambda a: a)}
    td = Path(tempfile.mkdtemp())
    (td / 'data').mkdir()
    saved = regen_auto.claim_early
    regen_auto.claim_early = lambda *a, **k: None      # the RAD's own judgement (a workbook held, the cycle) is not this case's: only the place
    try:
        jobs = J.Jobs(reg, {'data': str(td / 'data'), 'secrets': str(td / 's')}, min_gap={}, resume_quiet_s={('route', 'rad-take'): 0}, auto_resume=False)
        a = jobs.start('proc', 'eaip-fetch', {'icao': 'LFXC'}, author='TST')
        b = jobs.start('ground', 'fetch', {'icao': 'LFXD'}, author='TST')
        gates['proc'].set()
        end = time.time() + 5
        while time.time() < end and (jobs.view(a['job']) or {}).get('state') == 'running':
            time.sleep(0.02)
        flight = {'dep': 'LFXC', 'arr': 'LFXD'}
        auto = jobs.start('route', 'rad-take', flight, author='TST', page_auto=True)
        gesture = jobs.start('route', 'rad-take', flight, author='TST')
        queue = [(e['key'], e['args']) for e in jobs.queue]
        early = jobs.resume_tick()      # the ground still runs beside: nothing leaves the queue
        gates['ground'].set()
        end = time.time() + 5
        while time.time() < end and (jobs.view(b['job']) or {}).get('state') == 'running':
            time.sleep(0.02)
        resumed = jobs.resume_tick()
        replay = ((jobs.view(resumed) or {}).get('verb') if resumed else None, len(jobs.queue))
        gates['rad'].set()
    finally:
        regen_auto.claim_early = saved
    c.eq(((auto.get('ok'), auto.get('state'), auto.get('status')), (gesture.get('status'), gesture.get('job') == b['job']), queue),
         ((True, 'queued', None), (409, True), [(('route', 'rad-take'), flight)]),
         'the job of the pair alone beside: the `auto` RAD is queued (one entry), the gesture keeps the 409 naming the ground job')
    c.eq((early, replay), (None, ('rad-take', 0)), 'the queued RAD stays while the ground runs, and starts once it has ended', what='replay')

# ------------------------------------------------------------------------------------------------------------------- K2521 : le verrou des commits
@case('K2521', 'commit_outputs commits one at a time (tools/regen_jobs.py): two jobs that end together (the pair of the click) never run git in the folder of the data at '
      'the same time — no .git/index.lock left, no warning, both commits made',
      'K', static=True, tags=('launcher',), rule='BUGS, 23 Dec 2026: « un verrou de module autour de add/commit/rev-parse de commit_outputs, avec un cas (deux commits ensemble, aucun .git/index.lock laissé, aucun avertissement) »')
def k2521(c):
    _tools()
    import regen_jobs as J
    td = Path(tempfile.mkdtemp())
    data = td / 'data'
    (data / 'proc' / 'ground').mkdir(parents=True)
    (data / 'proc' / '2026-12-25').mkdir(parents=True)
    git = lambda *a: subprocess.run(['git', '-C', str(data), *a], capture_output=True, text=True)
    git('init', '-q')
    git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'start')
    (data / 'proc' / 'ground' / 'LFXC.json').write_text('{}', encoding='utf-8')
    (data / 'proc' / '2026-12-25' / 'LFXD.json').write_text('{}', encoding='utf-8')
    real, live, most, lk = J.subprocess.run, [0], [0], threading.Lock()

    def spy(*a, **k):      # widens every git call so that two unlocked commits would meet
        with lk:
            live[0] += 1
            most[0] = max(most[0], live[0])
        try:
            time.sleep(0.05)
            return real(*a, **k)
        finally:
            with lk:
                live[0] -= 1
    out, ctx = {}, {'data': str(data), 'git_cmd': lambda *a: ['git', *a], 'git_env': lambda: dict(__import__('os').environ, GIT_CONFIG_NOSYSTEM='1')}
    J.subprocess.run = spy
    try:
        th = [threading.Thread(target=lambda p=p: out.__setitem__(p, J.commit_outputs(ctx, 'TST', [p], 'test ' + p)))
              for p in ('proc/ground/LFXC.json', 'proc/2026-12-25/LFXD.json')]
        for t in th:
            t.start()
        for t in th:
            t.join(30)
    finally:
        J.subprocess.run = real
    commits = git('rev-list', '--count', 'HEAD').stdout.strip()
    c.eq((most[0], sorted(bool((r or {}).get('commit')) for r in out.values()), [(r or {}).get('warning') for r in out.values()], (data / '.git' / 'index.lock').exists(), commits),
         (1, [True, True], [None, None], False, '3'),
         'one git at a time in the data folder; both commits made, no warning, no lock file left', what='commits')


# ------------------------------------------------------------------------------------------------------------------- K2522 : la porte par hôte
def _gate_site(lat=0.15):
    def answer(host, method, path):
        if 'boom' in path:
            return 'boom', b''
        if method == 'HEAD':
            return 'head', b''
        return ('vac' if '/Atlas-VAC/' in path else 'doc'), b'%PDF-1.4 ' + path.encode()
    return _Site(answer, {'vac': lat, 'doc': lat, 'head': lat, 'boom': 0.02})


@case('K2522', 'The gate per host (tools/host_gate.py) through the real opener of the launcher (outbound.opener) and a fake site: never two requests in flight to the SIA, '
      'from any source; the chart of a gesture (`what=\'cartes\'`) passes before the documents that wait, but a document waiting passes after FIRST_MAX gestures (no famine); '
      'a wait longer than WAIT_S says « busy » and sends nothing; the gate is free again after an exception, after a HEAD, after a response read to its end or closed; a thread '
      'that holds the gate is never made to wait for itself; another host has no gate',
      'K', static=True, tags=('launcher',), rule=RULE + ' ; BUGS (23 Dec 2026): « attente bornée, aucun blocage possible, pas de famine, un cas rouge par le vrai ouvreur »')
def k2522(c):
    _tools()
    import host_gate
    import outbound
    docs, carts = outbound.opener(what='travail'), outbound.opener(what='cartes')
    base = f'https://{SIA}/media/dvd/eAIP_25_DEC_2026'
    order = []

    def get(op, path, tag):
        try:
            with op.open(base + path, timeout=10) as r:
                r.read()
            order.append(tag)
        except OSError as e:
            order.append(f'{tag}:{type(e).__name__}')
    # (1) many sources at once: one in flight; the gesture's chart before the four documents that wait
    with _gate_site() as site:
        th = [threading.Thread(target=get, args=(docs, f'/Cartes/LFXC/D{i}.pdf', f'd{i}')) for i in range(5)]
        th[0].start()
        time.sleep(0.05)
        for t in th[1:]:
            t.start()
            time.sleep(0.01)
        v = threading.Thread(target=get, args=(carts, '/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFXC.pdf', 'vac'))
        v.start()
        for t in th + [v]:
            t.join(15)
    c.eq((site.most.get(SIA), order[:2]), (1, ['d0', 'vac']), 'never two requests in flight to the SIA; the VAC of the gesture passes right after the document in flight', what='order')
    # (2) no famine: a document waiting passes after FIRST_MAX gestures
    order.clear()
    with _gate_site(0.08) as site:
        first = threading.Thread(target=get, args=(docs, '/Cartes/LFXC/D0.pdf', 'd0'))
        first.start()
        time.sleep(0.03)
        late = threading.Thread(target=get, args=(docs, '/Cartes/LFXC/D1.pdf', 'd1'))
        late.start()
        time.sleep(0.01)
        vs = [threading.Thread(target=get, args=(carts, f'/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFX{x}.pdf', f'v{x}')) for x in 'ABCDEFG']
        for t in vs:
            t.start()
            time.sleep(0.005)
        for t in [first, late] + vs:
            t.join(15)
    c.ok(order.index('d1') <= 1 + host_gate.FIRST_MAX, order, f'd1 within the first {1 + host_gate.FIRST_MAX + 1}', 'a document waiting passes after FIRST_MAX gestures served in a row', what='famine')
    # (3) a bounded wait: « busy », nothing sent
    saved = host_gate.WAIT_S
    host_gate.WAIT_S = 0.2
    order.clear()
    try:
        with _gate_site(0.6) as site:
            a = threading.Thread(target=get, args=(docs, '/Cartes/LFXC/D0.pdf', 'd0'))
            a.start()
            time.sleep(0.05)
            get(docs, '/Cartes/LFXC/D1.pdf', 'd1')
            a.join(15)
    finally:
        host_gate.WAIT_S = saved
    c.eq((order, len(site.log)), (['d1:Busy', 'd0'], 1), 'a wait beyond WAIT_S says busy and sends nothing', what='busy')
    # (4) free again after an exception, a HEAD, a response read to its end, a response closed; a thread that holds it is not made to wait for itself
    with _gate_site(0.02) as site:
        try:
            docs.open(base + '/Cartes/boom.pdf', timeout=5)
        except OSError:
            pass
        g = host_gate.gate_of(base)
        after_error = g.owner is None
        docs.open(urllib.request.Request(base + '/Atlas-VAC/x.pdf', method='HEAD'), timeout=5)
        after_head = g.owner is None
        r = docs.open(base + '/Cartes/LFXC/D0.pdf', timeout=5)
        held = g.owner is not None
        inner = docs.open(base + '/Cartes/LFXC/D1.pdf', timeout=5)      # the same thread asks again while it holds the gate: it passes
        inner.read()
        r.read()
        after_read = g.owner is None
        r2 = docs.open(base + '/Cartes/LFXC/D2.pdf', timeout=5)
        r2.read(3)
        r2.close()
        after_close = g.owner is None
    c.eq((after_error, after_head, held, after_read, after_close), (True, True, True, True, True),
         'the gate is free after an exception, a HEAD, a full read, a close; the holder asking again is not made to wait for itself', what='release')
    # (5) another host has no gate
    c.eq((host_gate.gate_of('https://overpass-api.de/api/interpreter'), host_gate.gate_of('https://' + SIA.upper() + '/x') is not None),
         (None, True), 'only the hosts of the closed table have a gate', what='hosts')


# ------------------------------------------------------------------------------------------------------------------- K2523 : où la porte est prise
@case('K2523', 'Where the gate per host takes its hosts and where it hangs: the hosts come from the closed table (net_hosts.BASE_SOURCES, the SIA), never from a received '
      'address; the gate is taken in the ONE opener of the launcher (outbound.opener, the wrapper that also logs), so every request to the SIA passes it; '
      'tools/host_gate.py and tools/regen_pair.py are in the delivery list',
      'K', static=True, tags=('launcher',), rule='BUGS, 23 Dec 2026: « la liste des hôtes à une-requête-à-la-fois vient de la table fermée (net_hosts.py), jamais d\'un hôte reçu »')
def k2523(c):
    import ast
    _tools()
    import host_gate
    import net_hosts
    import publish_dist
    c.eq(sorted(host_gate._serial()), sorted(net_hosts.BASE_SOURCES['enr51']), 'the gated hosts are those of the closed table for the SIA', what='hosts')
    tree = ast.parse((ROOT / 'tools' / 'outbound.py').read_text(encoding='utf-8'))
    where = sorted({f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and 'host_gate.open_through' in ast.unparse(f) and f.name != 'opener'})
    c.eq(where, ['open_'], 'the gate is taken in the wrapper of outbound.opener', what='hook')
    listed = set(' '.join(publish_dist.TOOLS).split()) if not isinstance(publish_dist.TOOLS, str) else set(publish_dist.TOOLS.split())
    c.eq(sorted(n for n in ('host_gate.py', 'regen_pair.py') if n in listed), ['host_gate.py', 'regen_pair.py'], 'both new modules are delivered', what='delivered')


# ------------------------------------------------------------------------------------------------------------------- K2524 : le banc du clic
@case('K2524', 'The bench of the click: aerodrome A, then B four seconds later, each with the one gesture of the sheet (its VAC, its ground, its procedures), through the real '
      'launcher (Jobs, proc_sia.Reception, chart_cache.prepare) and a fake SIA and Overpass: no two requests to the SIA together, no address asked twice, the VAC of B before '
      'the documents of A still to come, the ground of B without waiting for the procedures of A, and the procedures of A finish before those of B (A is never thrown away)',
      'K', static=True, tags=('launcher',), rule=RULE + ' ; un cas pour cette reprise : « A puis B ; zéro requête de A refaite ; zéro chevauchement au SIA »')
def k2524(c):
    _tools()
    import chart_cache
    import proc_ead
    import proc_sia
    import regen_jobs as J
    scale = 0.25
    ndocs = 6

    def codes(icao):
        return [f'AD_2_{icao}_DATA_0{i}.pdf' for i in (1, 2)] + [f'AD_2_{icao}_DATA_SID_RWY{k:02d}_RNAV_CODE_01.pdf' for k in range(1, ndocs - 1)]

    def answer(host, method, path):
        if host == 'overpass-api.de':
            return 'overpass', json.dumps({'elements': [{'type': 'node', 'id': 1, 'lat': 0.0, 'lon': 0.0, 'tags': {'aeroway': 'parking_position', 'ref': '1'}}]}).encode()
        if host != SIA:
            raise OSError(f'bench: host refused {host}')
        if method == 'HEAD':
            return 'head', b''
        if '/Atlas-VAC/' in path and path.endswith('.pdf'):
            return 'vac', b'%PDF-1.4 vac ' + b'x' * 1000
        if 'Atlas-VAC' in path:
            return 'index', b'<a href="AD-2.LFXC.pdf"><a href="AD-2.LFXD.pdf">'
        if path.endswith('.html'):
            icao = path.split('FR-AD-2.')[1][:4] if 'FR-AD-2.' in path else 'LFXC'
            return 'page', ''.join(f'<a href="../Cartes/{icao}/{n}">{n}</a>' for n in codes(icao)).encode()
        return 'pdf', b'%PDF-1.4 ' + path.rsplit('/', 1)[-1].encode()
    lat = {k: v * scale for k, v in {'page': 0.30, 'pdf': 0.35, 'vac': 0.80, 'index': 0.30, 'head': 0.20, 'overpass': 2.50}.items()}
    fx = ROOT / 'frame/aerodb/test/fixtures/eaip/LFBD'
    rows = [p.read_text(encoding='utf-8').splitlines() for p in sorted(fx.glob('*.rows.txt'))]

    def parse(path, *a, **k):
        time.sleep(0.6 * scale)
        return [rows[hash(str(path)) % len(rows)]]
    saved = proc_sia.all_pages_rows, proc_sia.iac_pages_rows
    proc_sia.all_pages_rows = proc_sia.iac_pages_rows = parse
    J.load_verbs()
    td = Path(tempfile.mkdtemp())
    data = td / 'data'
    data.mkdir()
    jobs = J.Jobs(J.REGISTRY, {'data': str(data), 'secrets': str(td / 'secrets')}, min_gap={})
    cycle = proc_ead.lib_cycle(str(data))
    marks, t0 = {}, [0.0]

    def mark(k):
        marks.setdefault(k, round(time.perf_counter() - t0[0], 3))

    def run_job(set_, verb, args, label):
        end = time.time() + 60
        while time.time() < end:
            r = jobs.start(set_, verb, args, author='TST')
            if r.get('ok'):
                break
            if r.get('status') not in (409, 429):
                mark(label + ' refused')
                return
            mark(label + ' busy')
            time.sleep(1.0 * scale)
        else:
            return
        while (jobs.view(r['job']) or {}).get('state') in ('running', 'waiting', None) and time.time() < end:
            time.sleep(0.02)
        mark(label + ' ' + (jobs.view(r['job']) or {}).get('state', '?'))

    def gesture(icao, tag):
        vac = proc_sia.vac_url(proc_sia.eaip_url(cycle), icao)

        def tap():
            r = chart_cache.prepare(vac, folder=str(td / 'chartcache'))
            mark(tag + ' vac ' + ('kept' if r.get('ok') else str(r.get('reason'))))
        return [threading.Thread(target=tap), threading.Thread(target=run_job, args=('ground', 'fetch', {'icao': icao}, tag + ' ground')),
                threading.Thread(target=run_job, args=('proc', 'eaip-fetch', {'icao': icao}, tag + ' procedures'))]
    try:
        with _Site(answer, lat) as site:
            t0[0] = site.t0 = time.perf_counter()
            ta = gesture('LFXC', 'A')
            for t in ta:
                t.start()
                time.sleep(0.01)
            time.sleep(4 * scale)
            tb = gesture('LFXD', 'B')
            for t in tb:
                t.start()
                time.sleep(0.01)
            for t in ta + tb:
                t.join(90)
    finally:
        proc_sia.all_pages_rows, proc_sia.iac_pages_rows = saved
    asked = [p for h, _, p, _, _ in site.log if h == SIA]
    again = sorted({p for p in asked if asked.count(p) > 1})
    b_vac = next((a for h, k, p, a, _ in site.log if k == 'vac' and 'LFXD' in p), None)
    a_docs_after = [a for h, k, p, a, _ in site.log if k == 'pdf' and '/LFXC/' in p and b_vac is not None and a >= b_vac]
    got = {'overlaps': site.overlaps(SIA), 'asked again': again,
           'B vac before A docs left': bool(a_docs_after) and b_vac < min(a_docs_after),
           'B ground before A procedures': marks.get('B ground done', 99) < marks.get('A procedures done', 0),
           'A before B': marks.get('A procedures done', 99) < marks.get('B procedures done', 0),
           'all done': sorted(k for k in marks if k.endswith((' done', ' kept')))}
    got['marks'] = marks if not all(k in marks for k in ('A vac kept', 'B vac kept')) else 'ok'
    c.eq(got, {'marks': 'ok', 'overlaps': 0, 'asked again': [], 'B vac before A docs left': True, 'B ground before A procedures': True, 'A before B': True,
               'all done': ['A ground done', 'A procedures done', 'A vac kept', 'B ground done', 'B procedures done', 'B vac kept']},
         'one request at a time to the SIA, nothing asked twice, the VAC of B first, the ground of B beside, A resumed before B', what='bench')


# ------------------------------------------------------------------------------------------------------------------- K2659 : la porte rendue à la fin, quelle que soit la lecture
@case('K2659', 'The gate of a SIA host is given back at the end of the answer whatever the way it is read (read, read1, readline, readinto, readlines, '
      'the iteration), on an error of the read, and by its time bound when the answer is never read to its end nor closed (tools/host_gate._Held); '
      'the gate is taken by another thread, as a second request would',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026, remark r3 on f878e88d01: « un lecteur qui boucle sur readline/readinto/read1 et ne ferme pas la tient jusqu\'à la fermeture ou HOLD_S »')
def k2659(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import host_gate as G
    url = 'https://' + sorted(G._serial())[0] + '/x'

    def other_waits(g):
        """The time another thread waits for the gate (it gives it back at once)."""
        out = []

        def run():
            t0 = time.monotonic(); tok = g.take(False); out.append(time.monotonic() - t0); g.release(tok)
        t = threading.Thread(target=run); t.start(); t.join(10)
        return out[0] if out else 99.0

    def held(body):
        g = G.gate_of(url)
        return G._Held(io.BytesIO(body), g, g.take(False)), g
    ends = {}
    for name, use in (('read', lambda r: (r.read(3), r.read(100), r.read(100))), ('read1', lambda r: (r.read1(100), r.read1(100))),
                      ('readline', lambda r: (r.readline(), r.readline(), r.readline())), ('readinto', lambda r: (r.readinto(bytearray(100)), r.readinto(bytearray(100)))),
                      ('readlines', lambda r: r.readlines()), ('iter', lambda r: list(r))):
        r, g = held(b'one\ntwo\n')
        use(r)
        ends[name] = other_waits(g) < 1.0
        r.close()
    c.eq(ends, {k: True for k in ends}, 'the gate is given back at the end of the answer, for every way of reading it', what='end')

    class Bad(io.BytesIO):
        def readline(self, *a):
            raise OSError('cut')
    g = G.gate_of(url)
    r = G._Held(Bad(b'x'), g, g.take(False))
    try:
        r.readline()
    except OSError:
        pass
    w = other_waits(g)
    c.ok(w < 1.0, round(w, 2), 'an error of the read gives the gate back', 'given back on an error', what='error')
    saved = G.HOLD_S, G.WAIT_S
    G.HOLD_S, G.WAIT_S = 0.8, 5.0
    try:
        keep = G._Held(io.BytesIO(b'never read'), g, g.take(False))
        w = other_waits(g)
    finally:
        G.HOLD_S, G.WAIT_S = saved
    c.ok(0.4 < w < 3.0, round(w, 2), 'an answer never read nor closed holds the gate until HOLD_S only (0.8 s here)', 'expired at HOLD_S', what='expiry')
    keep.close()
