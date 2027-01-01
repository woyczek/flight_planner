"""Area K - the two route engines (tools/route_engine/rust_core.py): the Rust core runs the trial loop of the alternate routes when it is
compiled on the workstation, Python stays the reference and takes over on any failure.

Rules covered
  * K1990 on invented data the Rust core and the Python engine give the same alternate routes (the same edges, the same `last_search`
    with its int/float types, the same state count); without a compiled module, or when the module fails, the answer is Python's, the
    cause is kept for the diagnostic and the pilot sees no error.
  * K1993 the speed of the Python engine changes no answer: the costs of a whole graph read once per request are the costs of
    planning.edge_cost (same numbers, same types, same errors), and the cycle collector paused during one computation is always
    given back, AFTER the answer (route_engine/collector.py: its pass, a fraction of a second over the graphs kept for the next
    tweak, no longer delays the answer, except past a memory bound): after an answer and after an error, never while another
    computation runs (it is scheduled again), and left off
    when it was off.
  * K1995 on invented data the free-route graph of the Rust core (fra.Fra.graph) is Python's: the same edges in the same order, the same
    dictionaries (keys in order, values and types, a gate shared by its entry and its exit), the same nodes, discards and neighbour
    work, over the levels of one click; a list the core cannot reproduce to the bit (or a position that is not finite), or a failing
    module, gives Python's graph.
  * K2098 (SOG-0532, the lot of 20 Dec) a free-route row whose hours are « winter (summer) », « 08:00-12:00 (07:00-11:00) », is read by
    the one reader of the RAD hours (rad_flight.window_active): open or closed as both windows say when they agree, else by the season of
    the instant when the summer window is exactly the winter one an hour earlier, closed within 24 h of a change of time or for any other
    form; the verdict says how long it holds (the windows, the change of time); the Rust core judges the same rows the same way (the
    season given by Python), the same graphs in winter, in summer and near a change.
  * K3614 (SOG-0532, the lot of 20 Dec, choice (a) of the ergonomist) the import of the FRA points (route/import-rad) counts, for each cycle
    it takes, the rows whose hours are not read (neither H24, nor a window, nor « winter (summer) »): a closed field `fraUnread` [{cycle, rows}],
    no path and no name of workbook, a cycle at 0 not listed, no field at all without any, nothing in a dry plan.
  * K1994 a tweak of the pilot that only changes a cost (objective, preference for free route, fuel model) keeps the structure of the
    graph: those fields are read by the cost of an edge only, never by what builds the graph; the graphs kept from one request to the
    next stay bounded.
  * K1996 a RAD condition is analysed once from its text alone (rad_flight.compiled, a tree of tuples kept for the next routes), then judged
    for each route: the verdicts are the written ones for two invented flights, a second judgement reads no text again, a text over the
    bound is neither decided nor kept, a dense text over MAX_KEPT_TEXT is judged without being kept, and the kept forms are bounded in
    signs of text (the least recently read forgotten first).
  * K2610-K2614 (third security audit, 23 Dec 2026, n° 7 and n° 4) the compiled books are read within bounds (decompressed bytes, depth), a
    refused book is no book and says why with a closed code; the .xlsx reader reads in a stream against the budgets of the WHOLE workbook,
    refuses with a closed code and a fixed sentence, reads only the sheets asked for and gives what it gave before; a workbook is read for
    the launcher in a bounded child whose answer is checked again, the file read staying intact.
"""
import os
import re
import sys

from lib import ROOT, case


def _engine():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import engine, rust_core
    return engine, rust_core


def _nav(engine):
    """A Nav with no base: an invented grid of points 30 NM apart, airways of two kinds of band (whole feet and a float floor), a flight."""
    nav = engine.Nav.__new__(engine.Nav)
    nav.nodes = {}
    g = engine.RoutingGraph()
    g.flight = dict(departure=0, ceiling=35000, free_departure=True, arrival=0, speed_kt=450, climb_fps=30, descent_fps=25, strict=False, free_arrival=True)

    def key(i, j):
        name = f'P{i}{j}'
        nav.nodes.setdefault(name, {'id': name, 'lat': 45.0 + i * 0.5, 'lon': 2.0 + j * 0.7})
        return name

    for i in range(5):
        for j in range(6):
            for di, dj, route in ((0, 1, f'UN{i}'), (1, 0, f'UM{j}'), (1, 1, 'UZ9')):
                if i + di < 5 and j + dj < 6:
                    a, b = key(i, j), key(i + di, j + dj)
                    lower = 2500.5 if route == 'UZ9' else 0
                    e = dict(route=route, kind='AIRWAY', nm=engine.nm(nav.nodes[a], nav.nodes[b]), lower=lower, upper=46000)
                    g.setdefault(a, []).append((b, e))
    g.setdefault(key(4, 5), [])
    nav.routing_graph = lambda *a, **k: (g, 'P00', 'P45')
    nav.resolve_vias = lambda g_, s, e, via: ()
    nav.format_path = lambda dep, path, via=(): path
    return nav


def _run(engine, rust_core, module):
    """The alternate routes of the invented flight, with the Rust core `module` (None: Python alone)."""
    nav = _nav(engine)
    saved = dict(rust_core._state)
    rust_core._state.update(module=module, cause=None)
    try:
        paths = nav.alternate_routes('P00', 'P45', 350, 30, count=3)
        state = rust_core.status()
    finally:
        rust_core._state.clear()
        rust_core._state.update(saved)
    edges = [[(a, b, e['route'], e['nm'], e.get('_cost')) for a, b, e in p] for p in paths]
    return edges, dict(nav.last_search, seconds=None), nav.states_total, state


@case('K1990', 'Route engine, two engines: on invented data the Rust core (when it is compiled on the workstation) gives the same alternate routes as the Python engine — the same edges and costs, the same `last_search` with its int/float types, the same state count; a module that fails gives Python\'s answer, its cause kept for the diagnostic, no error for the pilot',
      'K', static=True, tags=('route-core',),
      rule='The user (18 Dec 2026, through the ergonomist): « half python, half rust. FALLBACK sur le python. on doit maintenir les deux quelques temps » ; the relay\'s conditions: one switch in one place, Python the reference, any failure gives the Python fallback and the cause to the journal, equality proved on invented data')
def k1951(c):
    engine, rust_core = _engine()
    python = _run(engine, rust_core, None)
    c.eq((len(python[0]) >= 2, python[1]['found'], python[3]['engine']), (True, True, 'python'), 'Python alone: at least two alternate routes on the grid, the last search found its path, the diagnostic says Python served', what='python')

    class Broken:      # a module that fails as a panic would: the engine falls back, the pilot sees Python's answer
        class RGraph:
            @staticmethod
            def from_graph(*a, **k):
                raise RuntimeError('panne simulée')
    lines = []
    real = rust_core._journal
    rust_core._journal = lines.append
    try:
        broken = _run(engine, rust_core, Broken)
    finally:
        rust_core._journal = real
    c.eq((broken[:3], broken[3]['engine'], broken[3]['cause'], len(lines), 'panne simulée' in ''.join(lines)), (python[:3], 'python', 'error', 1, True),
         'a failing module: the same answer as Python (the Nav as before the call), the diagnostic says Python served with the closed code « error », the detail goes to the journal only', what='fallback')
    c.eq(rust_core.CAUSES, ('absent', 'sources', 'error', 'timeout', 'chosen', 'hash', 'unrecorded', 'shipped'), 'the causes are eight closed codes: four of a fallback, « chosen » (Python chosen on this workstation, K2020) and the three of the integrity check by provenance, « hash », « unrecorded », « shipped » (K2650, K2683); the ergonomist\'s words are the screen\'s', what='codes')

    module = rust_core.active()
    if module is None:
        c.eq(rust_core.status()['cause'] in ('absent', 'sources', 'error', 'hash', 'unrecorded', 'shipped'), True, 'no module compiled here (or another build): the cause is a closed code, the answers are Python\'s', what='absent')
        return
    rust = _run(engine, rust_core, module)
    c.eq(rust[3]['engine'], 'rust', 'the compiled module served the trial loop', what='rust used')
    c.eq(rust[:3], python[:3], 'the Rust core and the Python engine: the same alternate routes (edges, distances, costs), the same last search (band with its types, cost, states, work) and the same state count', what='equality')
    c.eq([type(x).__name__ for x in rust[1]['band']], [type(x).__name__ for x in python[1]['band']], 'the band keeps the types Python gives it (5000 or 5000.0 in the JSON answer)', what='types')


@case('K1991', 'Route engine, two engines: the developers\' build script of the Rust core (tools/route_core/compile_core.py) is never started by the launcher, does not install Rust, refuses while a launcher runs (it never stops one), and lists the libraries cargo will download before asking',
      'K', static=True, tags=('route-core',),
      rule='The ergonomist (18 Dec 2026): `compiler_coeur` lives with tools/route_core; never started by the launcher; it does not install Rust, it says how; it never stops a launcher; the libraries cargo downloads are listed to the user before the first build')
def k1991(c):
    import contextlib
    import io
    sys.path.insert(0, str(ROOT / 'tools' / 'route_core'))
    import compile_core as cc
    users = sorted(str(p.relative_to(ROOT)).replace('\\', '/') for p in (ROOT / 'tools').rglob('*.py') if 'compile_core' in p.read_text(encoding='utf-8', errors='replace') and p.name != 'compile_core.py')
    c.eq(users, [], 'no module of the launcher (tools/) names the build script: it is run by hand only', what='never started')
    names = [n for n, _v in cc.packages()]
    c.eq(('pyo3' in names, 'rustc-hash' in names, 'route_core_py' in names), (True, True, False), 'the list shown before the build: the libraries of py/Cargo.lock that come from a registry, not the module itself', what='listed')

    def run(**patch):
        saved = {k: getattr(cc, k) for k in patch}
        for k, v in patch.items():
            setattr(cc, k, v)
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                code = cc.main([])
        finally:
            for k, v in saved.items():
                setattr(cc, k, v)
        return code, out.getvalue()
    code, text = run(cargo=lambda: None)
    c.eq((code, 'rustup' in text, 'ne l’installe pas' in text), (1, True, True), 'no Rust: the script says how to install it (rustup) and stops; it installs nothing', what='no rust')
    code, text = run(cargo=lambda: 'cargo', launcher_running=lambda: True)
    c.eq((code, 'arrêtez le lanceur, puis relancez ce script' in text), (1, True), 'a launcher running: refused with the sentence, nothing is stopped', what='launcher')


def _get(L, path, lan=False):
    """One GET through the launcher's handler (launch.Setup.do_GET) on a socket-less request: (status, JSON body)."""
    import io
    import json
    h = L.Setup.__new__(L.Setup)
    h.command, h.path, h.port, h.client_address, h.request_version, h.requestline = 'GET', path, 8000, ('127.0.0.1', 50000), 'HTTP/1.1', 'GET ' + path + ' HTTP/1.1'
    h.server = type('Srv', (), {'lan': lan})()
    h.headers = {'Host': '127.0.0.1:8000', 'Sec-Fetch-Site': 'same-origin', 'X-SOG-Setup': '1'}
    h.wfile, h.close_connection = io.BytesIO(), False
    h.do_GET()
    head, _, body = h.wfile.getvalue().partition(b'\r\n\r\n')
    return int(head.split(b' ')[1]), json.loads(body or b'null')


@case('K1992', 'Route engine, two engines: the answer of GET /__setup/workstation carries `routeEngine`, the diagnostic of Maintenance — the engine used for the alternate routes, whether the Rust core serves and the closed code of the last fallback — to this workstation only, never to the local network or in the detection every device reads',
      'K', static=True, tags=('route-core',),
      rule='Réglages and the ergonomist (18 Dec 2026): rust_core.status() as it is, to this workstation only, the cause a closed code among four, not in /__setup/status (read by every device); in /__setup/workstation rather than a verb of its own: launch.py is over its ceiling and only goes down (I65)')
def k1992(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import launch as L
    from route_engine import rust_core
    st, body = _get(L, '/__setup/workstation')
    r = (body or {}).get('routeEngine') or {}
    c.eq((st, sorted(r), r.get('engine') in ('rust', 'python'), r.get('cause') in rust_core.CAUSES + (None,), isinstance(r.get('ready'), bool)),
         (200, ['built', 'cause', 'engine', 'provenance', 'ready', 'source', 'when'], True, True, True), 'the workstation gets status(): the engine, whether the module serves, a closed cause, the source of the module tried and its provenance (K2652); never the path of the module (it carries the account and the place of the suite, and the reply can reach a paired device: Sécurisation, 23 Dec 2026)', what='shape')
    st, body = _get(L, '/__setup/workstation', lan=True)
    c.eq(st, 403, 'a device of the local network is refused (the answer carries paths of the workstation)', what='lan')
    st, body = _get(L, '/__setup/status')
    c.eq('routeEngine' in json_dump(body), False, 'the detection every device reads does not carry it', what='not in status')


def json_dump(x):
    import json
    return json.dumps(x)


@case('K1993', 'Route engine, speed of the Python engine: the cost of every edge of a graph, read once per request (planning.edge_coster), is planning.edge_cost to the bit — same numbers, same int/float types, same errors — and the cycle collector paused for one computation (plan.compute) is always given back after the answer — after an answer as after an error, never while a computation runs, left off when it was off',
      'K', static=True, tags=('route-core',),
      rule='The user (18 Dec 2026): « le gain le plus fort d\'abord » ; the ergonomist: the alpha is judged on the Python engine, a speed-up never changes an answer')
def k1993(c):
    import gc
    engine, rust_core = _engine()
    from route_engine import plan, planning
    requests = [{}, {'fra_preference': .3}, {'objective': 'fastest', 'speed_kt': 420}, {'objective': 'fastest'}, {'objective': None},
                {'objective': 'fuel', '_fuel_model': {'rates': {'climb': 3000, 'cruise': 2500, 'descent': None}}, 'fra_preference': 0.25}]
    edges = [dict(nm=nm, **more) for nm in (12, 37.5) for more in ({}, {'kind': 'FRA'}, {'kind': 'SID'}, {'kind': 'STAR'}, {'kind': 'APPROACH_LINK'}, {'kind': 'FRA', 'planned_speed_kt': 380}, {'planned_speed_kt': 250.0})]
    def both(request, edge):
        out = []
        for f in (lambda: planning.edge_cost(edge, request), lambda: planning.edge_coster(request)(edge)):
            try:
                out.append(repr(f()))
            except Exception as x:
                out.append(type(x).__name__)
        return out
    pairs = [both(r, e) for r in requests for e in edges]
    c.eq([p for p in pairs if p[0] != p[1]], [], 'the same cost, to the bit and the type, for every request and edge', what='costs')
    bad = [both({'objective': 'fastest', 'speed_kt': 'vite'}, e) for e in edges] + [both({'objective': 'fuel', '_fuel_model': None}, e) for e in edges]
    c.eq([p for p in bad if p[0] != p[1]], [], 'a request edge_cost refuses is refused the same way, edge by edge (a planned speed still answers)', what='errors')
    import threading
    from route_engine import collector
    seen, saved = [], (plan.check_request, plan.plan, plan.bound_result, plan.COLLECTOR)

    def fake(request, data):
        seen.append(gc.isenabled())
        if request.get('fail'):
            raise ValueError('refusée')
        return {'ok': True}

    def held_elsewhere():      # a computation running in another thread: no pass, the end of that computation schedules it again
        hold, done = threading.Event(), threading.Event()

        def worker():
            with plan.SOLVER_LOCK:
                hold.set()
                done.wait(5)
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        hold.wait(5)
        plan.COLLECTOR.run()
        state = (gc.isenabled(), plan.COLLECTOR.timer is not None)      # still paused, the pass scheduled again
        done.set()
        t.join(5)
        return state

    plan.check_request, plan.plan, plan.bound_result = (lambda r: r), fake, (lambda r: r)
    plan.COLLECTOR = collector.Collector(plan.SOLVER_LOCK, later_s=3600)      # the clock never starts the pass here: it is called by hand
    was = gc.isenabled()
    try:
        gc.enable()
        first = plan.compute({}, None, None, None)
        waiting = (gc.isenabled(), plan.COLLECTOR.timer is not None)      # after the answer: still paused, one pass scheduled
        busy = held_elsewhere()
        plan.COLLECTOR.run()
        after = gc.isenabled()
        try:
            plan.compute({'fail': True}, None, None, None)
        except ValueError:
            pass
        plan.COLLECTOR.run()
        after_error = gc.isenabled()
        gc.disable()
        plan.compute({}, None, None, None)
        still_off = (not gc.isenabled(), plan.COLLECTOR.timer is None)
        plan.COLLECTOR.run()
        still_off += (not gc.isenabled(),)
        gc.enable()
        bound, collector.MAX_PENDING = collector.MAX_PENDING, -1      # over the memory bound: the pass is made at once, in the answer
        try:
            plan.compute({}, None, None, None)
        finally:
            collector.MAX_PENDING = bound
        at_once = (gc.isenabled(), plan.COLLECTOR.timer is None)

        class NoThread(threading.Timer):      # a thread that cannot start (memory or thread pressure)
            def start(self):
                raise RuntimeError("can't start new thread")
        real_timer, collector.threading.Timer = collector.threading.Timer, NoThread
        try:
            no_thread = plan.compute({}, None, None, None)
        finally:
            collector.threading.Timer = real_timer
        no_thread = (no_thread, gc.isenabled(), plan.COLLECTOR.timer is None)
    finally:
        if plan.COLLECTOR.timer is not None:
            plan.COLLECTOR.timer.cancel()
        plan.check_request, plan.plan, plan.bound_result, plan.COLLECTOR = saved
        (gc.enable if was else gc.disable)()
    c.eq((first, seen, waiting, busy, after, after_error, still_off, at_once, no_thread),
         ({'ok': True}, [False, False, False, False, False], (False, True), (False, True), True, True, (True, True, True), (True, True),
          ({'ok': True}, True, True)),
         'paused during the computation, still paused right after the answer with one pass waiting, not given back while another computation '
         'holds the lock (the pass scheduled again), given back by the pass after an answer and after an error, left off when it was off, '
         'given back at once past the memory bound, and at once when its thread cannot start (the answer stays the answer)', what='collector')


@case('K1994', 'Route engine, the loop of the pilot: a tweak that only changes a cost (objective, preference for free route, fuel model) keeps the structure of the graph built for the request before — those fields are read by planning.edge_cost only, never by what builds the graph (graph_build, terminal_gates, procedures, free route); the graphs kept from one request to the next stay bounded (two)',
      'K', static=True, tags=('route-core',),
      rule='The user (18 Dec 2026): the unit is the loop of the pilot, a dozen tweaks compared, not one computation; a speed-up never changes an answer')
def k1994(c):
    import inspect
    import re
    engine, rust_core = _engine()
    from route_engine import graph_build, planning, procedures, fra
    read = set(re.findall(r"request\.get\('(\w+)'", inspect.getsource(planning.edge_cost)))
    c.eq(sorted(read - {'speed_kt'}), sorted(graph_build.COST_ONLY), 'the fields only the cost reads are exactly COST_ONLY (speed_kt also shapes the terminal connectors: it stays in the key of the structure)', what='cost fields')
    build = inspect.getsource(graph_build.build) + inspect.getsource(graph_build._build)      # build keeps the clock's frames around _build, which builds
    build = build.replace(build[build.index('cost_fields={'):build.index('\n', build.index('cost_fields={'))], '')
    builders = {'graph_build.build': build, 'Nav.terminal_gates': inspect.getsource(engine.Nav.terminal_gates), 'Nav.bridge_gap': inspect.getsource(engine.Nav.bridge_gap),
                'Nav.no_network_anchor': inspect.getsource(engine.Nav.no_network_anchor), 'procedures.add_graph': inspect.getsource(procedures.Catalog.add_graph),
                'fra.graph': ''.join(inspect.getsource(k.graph) for k in vars(fra).values() if isinstance(k, type) and 'graph' in vars(k)),
                'rust_core.fra_graph': inspect.getsource(rust_core.fra_graph)}
    c.eq(sorted(k for k, v in builders.items() if 'def ' not in v), [], 'every builder is read', what='read')
    found = sorted((name, f) for name, src in builders.items() for f in graph_build.COST_ONLY if "'" + f + "'" in src)
    c.eq(found, [], 'nothing that builds the graph reads a field of the cost only', what='structure')
    c.eq((graph_build.KEEP, 'move_to_end' in build, 'while len(self._routing_base)>KEEP' in build, 'while len(self._fra_graph_cache)>KEEP' in build), (2, True, True, True),
         'two graphs kept (the head route and the level of the alternatives), the least recently served goes first', what='bounded')


def _fra_world(fra):
    """A Fra with no base: two invented free-route areas side by side on a grid (entry, exit, intermediate and terminal rows, level
    orientations, a night window, a row with remarks, one point shared by both areas), and the Nav it reads."""
    class Nav:
        pass
    nav = Nav()
    nav.nodes, nav.ads = {}, {'XDEP': {'lat': 44.0, 'lon': 0.5}, 'XARR': {'lat': 47.6, 'lon': 6.2}}
    nav.resolve = lambda k: k
    nav.resolve_sequence = lambda via, s, e: [v for v in via if v in nav.nodes]
    f = fra.Fra.__new__(fra.Fra)
    f.nav, f.records, f._neigh, f.near_pairs, f.discards = nav, [], None, 0, []
    roles = (('E', ''), ('X', ''), ('I', ''), ('EX', ''), ('', 'D'), ('', 'A'), ('I', ''))
    flos = ('-', 'ODD', 'EVEN', 'EVEN/ODD', 'ODD/EVEN', 'ALL', '')
    row = 1
    for i in range(8):
        for j in range(9):
            key = f'Q{i}{j}'
            nav.nodes[key] = {'id': key, 'lat': 43.5 + i * 0.55 + (j % 3) * 0.05, 'lon': -0.5 + j * 0.85}
            areas = ('AREA1',) if j < 4 else ('AREA2',) if j > 4 else ('AREA1', 'AREA2')
            for area in areas:
                en, te = roles[(i + j) % len(roles)] if j != 4 else ('I', '')
                f.records.append(dict(key=key, id=key, area=area, enroute=en, terminal=te, arr='XARR LFXX' if te == 'A' else '', dep='XDEP' if te == 'D' else '',
                                      flos=flos[(i * 3 + j) % len(flos)], lower=(i % 3) * 5000 if (i + j) % 5 else 9500, upper=66000 if j % 4 else 34500,
                                      time='22:00-06:00' if (i, j) == (2, 2) else 'H24', remarks='SEE NOTE' if (i, j) == (3, 6) else '', row=row, cycle='2026-12-04'))
                row += 1
    return f


def _fra_run(fra, rust_core, module, records_edit=None, when=None):
    """The graphs of one click (three levels, then wide, then with steps and a via) with the Rust core `module` (None: Python alone), at the
    instant `when` (naive UTC; 18 Dec 2026 10:00 by default)."""
    import datetime
    f = _fra_world(fra)
    if records_edit:
        records_edit(f)
    nav = f.nav
    saved, hint = dict(rust_core._state), fra.LEVEL_HINT
    rust_core._state.update(module=module, cause=None)
    out = []
    try:
        when = when or datetime.datetime(2026, 12, 18, 10, 0)
        fra.LEVEL_HINT = frozenset((290, 330, 360))
        calls = [(290, (), False, 'normal'), (330, (), False, 'normal'), (360, (), False, 'normal'), (330, (), False, 'wide'), (360, ('Q35',), True, 'normal')]
        for fl, via, steps, density in calls:
            g = {'XDEP': [('Q00', {'route': 'DCT', 'nm': 1.0})]}
            n0 = len(nav.nodes)
            f.graph(g, 'XDEP', 'XARR', fl, when, via, steps, density)
            ids, share = {}, []
            norm = lambda x: [(k, type(v).__name__, repr(v)) for k, v in x.items()]
            edges = [(u, [(v, norm(e)) for v, e in es]) for u, es in g.items()]
            for es in g.values():
                share += [ids.setdefault(id(e), len(ids)) for v, e in es]
            new = list(nav.nodes)[n0:]
            out.append((edges, share, new, all(nav.nodes[k] is nav.nodes[k.split('|')[0]] for k in new), list(f.discards), f.near_pairs))
        state = dict(rust_core._state)
    finally:
        fra.LEVEL_HINT = hint
        rust_core._state.clear()
        rust_core._state.update(saved)
    return out, state


@case('K1995', 'Route engine, two engines: on invented data the free-route graph of the Rust core (fra.Fra.graph) is Python\'s — the same edges in the same order, the same dictionaries (keys in order, values and their types, a gate shared by its entry and its exit), the same nodes, discards and neighbour work, over the levels of one click; a list it cannot reproduce to the bit, or a failing module, gives Python\'s graph',
      'K', static=True, tags=('route-core',),
      rule='The user (18 Dec 2026): the strongest gain first; the ergonomist: no lot without the Python fallback and an equality case on invented data; a difference between the two engines is a blocking defect')
def k1995(c):
    engine, rust_core = _engine()
    from route_engine import fra
    python, _ = _fra_run(fra, rust_core, None)
    c.eq((len(python), all(len(x[0]) > 20 for x in python), any(x[4] for x in python), python[-1][5] > python[0][5]), (5, True, True, True),
         'Python alone: five graphs of one click, each with free-route edges, some entries or exits set aside for their level orientation, neighbour work counted', what='python')
    c.eq(any(('chained', 'bool', 'True') in e for x in python for u, es in x[0] for v, e in es), True, 'the point shared by both areas chains them', what='chained')

    class Broken:      # a module that fails as a panic would: Python's graph, the cause « error »
        class FraRecs:
            def __init__(self, *a):
                raise RuntimeError('panne simulée')
    lines = []
    real = rust_core._journal
    rust_core._journal = lines.append
    try:
        broken, state = _fra_run(fra, rust_core, Broken)
    finally:
        rust_core._journal = real
    c.eq((broken == python, state['cause'], state['module'], len(lines)), (True, 'error', None, 1), 'a failing module: Python\'s graph, the closed code « error », the module set aside, one line to the journal', what='fallback')

    module = rust_core.active()
    if module is None:
        c.eq(rust_core.status()['cause'] in ('absent', 'sources', 'error', 'hash', 'unrecorded', 'shipped'), True, 'no module compiled here (or another build): the graph is Python\'s', what='absent')
        return
    rust, state = _fra_run(fra, rust_core, module)
    c.eq((state['cause'], state['module'] is module), (None, True), 'the compiled module served, without a fallback', what='rust used')
    for k, (a, b) in enumerate(zip(rust, python)):
        c.eq(a, b, f'graph {k + 1}: the same edges in the same order (keys, values, types), the same sharing of the gates, the same new nodes, discards and neighbour work', what=f'equality {k + 1}')

    def floats(f):      # a floor written 9500.0: the core keeps whole feet only, Python builds this graph
        f.records[0]['lower'] = float(f.records[0]['lower'])

    def nan(f):      # a point without a finite position: the core would sort NaN distances, Python builds this graph (Sécurisation, R1)
        f.nav.nodes['Q11']['lat'] = float('nan')
    for edit, what in ((floats, 'whole feet'), (nan, 'finite positions')):
        seen = []
        real = rust_core.fra_graph
        rust_core.fra_graph = lambda *a: seen.append(real(*a)) or seen[-1]
        try:
            mixed, state = _fra_run(fra, rust_core, module, edit)
            pure, _ = _fra_run(fra, rust_core, None, edit)
        finally:
            rust_core.fra_graph = real
        c.eq((repr(mixed) == repr(pure), bool(seen) and all(x is NotImplemented for x in seen), state['cause'], state['module'] is module), (True, True, None, True),
             f'a list the core cannot reproduce to the bit or sort ({what}): Python builds the graph, no fallback is recorded, the module stays', what='guard ' + what)


def _rad_scene():
    """A RAD book of invented names (ZZ…) and two flights over it: the same compiled texts judged for both."""
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import engine as E, rad_flight as R
    rd = E.Rad.__new__(E.Rad)
    rd.groups = {'ZZ_GROUP': '(ZZCC, ZZDD)'}
    rd._match = {}
    rd.book = {'sheets': {'Annex 2B': []}}
    rd.active = lambda row: True
    leg = lambda a, b, via, kind='AIRWAY', ft=35000: {'start': {'id': a}, 'end': {'id': b}, 'via': via, 'kind': kind, 'altitude_start_ft': ft, 'altitude_end_ft': ft}
    one = R.context([leg('ZZAA', 'PTONE', 'DCT', 'SID', 9000), leg('PTONE', 'PTTWO', 'ZZ1'), leg('PTTWO', 'ZZBB', 'DCT', 'STAR', 9000)], 'ZZAA', 'ZZBB')
    two = R.context([leg('ZZCC', 'PTTWO', 'DCT', 'SID', 9000), leg('PTTWO', 'PTONE', 'ZZ1', ft=21000), leg('PTONE', 'ZZDD', 'DCT', 'STAR', 9000)], 'ZZCC', 'ZZDD')
    for ctx, fl in ((one, 350), (two, 210)):
        ctx['fl'] = fl
        ctx['known'] = None
    return R, rd, one, two


@case('K2098', 'Route engine, free-route hours in winter and summer: a row « 08:00-12:00 (07:00-11:00) » is read by the one reader of the RAD hours (rad_flight.window_active), its verdict says how long it holds, and the Rust core builds the same graphs as Python in winter, in summer and near a change of time',
      'K', static=True, tags=('route-core',),
      rule='The relay and the ergonomist, 20 Dec 2026 (SOG-0532, rows with winter and summer hours, never in the free-route graph: a silent loss), AeroDB, 1 Jan 2027 '
           '(a wrong verdict today, so a real correction): one reader, the same rule in both engines in the same commit; never a closed row proposed')
def k2098(c):
    import datetime
    engine, rust_core = _engine()
    from route_engine import fra
    D = datetime.datetime
    Y, W, Z, U = '08:00-12:00 (07:00-11:00)', '01:30-06:00 (00:30-05:00)', '08:00-12:00 (09:00-13:00)', '08:00-12:00 (07:00-11:00) X'
    V = '25:00-26:00 (24:00-25:00)'      # impossible hours, read as the RAD reads them (Sécurisation, 1 Jan 2027: the two engines must agree there too)
    fra._season_memo.cache_clear()
    rules = [('winter, inside the winter window only: open until 12:00', Y, D(2026, 12, 18, 11, 30), (1800.0, True)),
             ('summer, the same minute: closed until 12:00', Y, D(2026, 7, 15, 11, 30), (1800.0, False)),
             ('both windows open: open whatever the season, until 11:00', Y, D(2026, 7, 15, 10, 0), (3600.0, True)),
             ('within 24 h after the change of time: not decided, closed until the season is', W, D(2026, 3, 30, 0, 40), (1200.0, False)),
             ('24 h after the change: summer, open', W, D(2026, 3, 30, 1, 0), (1800.0, True)),
             ('a summer window that is not the winter one an hour earlier: closed where they differ', Z, D(2026, 12, 18, 12, 30), (1800.0, False)),
             ('any other form: closed at every hour, the verdict holds for ever', U, D(2026, 12, 18, 11, 30), (None, False)),
             ('impossible hours: judged as the RAD judges them, open from 01:00 to 02:00 in winter', V, D(2026, 12, 18, 1, 30), (1800.0, True))]
    got = [(label, *_horizon_of(lambda v=v, t=t: fra.time_ok(v, t))[0:4:3]) for label, v, t, _ in rules]
    c.eq(got, [(label, *want) for label, _, _, want in rules], 'each row: its verdict, and in seconds how far the departure may move before it changes', what='verdicts')
    kept = [_horizon_of(lambda v=v, t=t: fra.time_ok(v, t))[0:4:3] for _, v, t, _ in rules]
    c.eq(kept, [want for *_, want in rules], 'a verdict served again from the kept ones still says when it changes', what='kept')

    def seasons(f):      # a third of the open rows take the five forms in turn
        n = 0
        for i, r in enumerate(f.records):
            if r['time'] == 'H24' and i % 3 == 0:
                r['time'] = (Y, W, Z, U, V)[n % 5]
                n += 1
    instants = [('winter 11:30', D(2026, 12, 18, 11, 30)), ('summer 11:30', D(2026, 7, 15, 11, 30)), ('the day before the change 11:30', D(2026, 3, 28, 11, 30)),
                ('winter 12:30', D(2026, 12, 18, 12, 30)), ('after the change 00:40', D(2026, 3, 30, 0, 40)), ('after the change 01:00', D(2026, 3, 30, 1, 0)),
                ('winter 01:30', D(2026, 12, 18, 1, 30)), ('winter 00:30', D(2026, 12, 18, 0, 30))]
    python = {label: _fra_run(fra, rust_core, None, seasons, t)[0] for label, t in instants}
    plain = _fra_run(fra, rust_core, None, None, D(2026, 12, 18, 11, 30))[0]
    c.eq((python['winter 11:30'] == plain, python['summer 11:30'] == python['winter 11:30'], python['summer 11:30'] == python['the day before the change 11:30'],
          python['after the change 00:40'] == python['after the change 01:00']), (False, False, True, False),
         'Python: the rows read in winter are in the graph (unlike the unread ones), closed in summer at the same minute, closed the day before the change as '
         'in summer, and open once the season is decided', what='python')
    module = rust_core.active()
    if module is None:
        c.eq(rust_core.status()['cause'] in ('absent', 'sources', 'error', 'hash', 'unrecorded', 'shipped'), True, 'no module compiled here (or another build): the graphs are Python\'s', what='absent')
        return
    for label, t in instants:
        rust, state = _fra_run(fra, rust_core, module, seasons, t)
        c.eq((state['cause'], state['module'] is module), (None, True), f'{label}: the compiled module served, without a fallback', what='rust used ' + label)
        c.eq(rust == python[label], True, f'{label}: the Rust core builds Python\'s graphs (the same edges, nodes, discards and neighbour work)', what='equality ' + label)


@case('K3614', 'Route import, the FRA rows whose hours are not read (route/import-rad): counted for each cycle taken with the reader of the free-route hours, in a closed field `fraUnread` [{cycle, rows}] — a cycle at 0 is not listed, no field without any, nothing in a dry plan',
      'K', static=True, tags=('route-core',),
      rule='The relay and the ergonomist, 20-21 Dec 2026 (SOG-0532, choice (a): counted at the import, once per cycle; BUGS: a bounded field, no path nor name of workbook); '
           'the relay, 1 Jan 2027: the agreement never posed, settled now')
def k3614(c):
    import importlib
    import os
    import tempfile
    _engine()
    import route_fixture as RF
    from route_engine import fra
    RJ = importlib.import_module('regen_jobs')
    if ('route', 'import-rad') not in RJ.REGISTRY:
        failed = RJ.load_verbs()
        c.eq(failed, [], 'the verbs of the launcher load', what='verbs')
    head, rows = RF.fra_sheets()[1][1][0], RF.fra_sheets()[1][1][1:]
    row = lambda name, hours, lat='N404519': [None, None, name, lat, 'E0183830', 'BALTIC FRA', 'I', '-', None, None, '-', 'FL195 / FL660', hours, 'LIBB', None]
    book = lambda *extra: [(n, [head, *rows, *extra] if n == 'FRA Points' else r) for n, r in RF.fra_sheets()]
    forms = [row('ZZAAA', '22:30 - 04:00 (21:30 - 03:00)'), row('ZZAAB', '10:00-12:00'), row('ZZAAC', 'SEE REMARK'), row('ZZAAD', '22:30 - 04:00 (21:30'),
             row('ZZAAE', 'SR-SS'), row('ZZAAF', 'NOTAM', lat='bad')]      # read, read, three not read, and one not read on a row that is not a free-route row (no position)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = os.path.join(td, 'dl'), os.path.join(td, 'data')
        os.makedirs(dl)
        os.makedirs(data)
        ctx = {'data': data, 'secrets': td, 'downloads': lambda: [dl]}
        check = RJ.REGISTRY[('route', 'import-rad')][1]
        run = lambda **a: RJ.REGISTRY[('route', 'import-rad')][0](RJ.Job('route', 'import-rad', {}, author='TST'), check(a), ctx)
        RF.write_xlsx(os.path.join(dl, 'eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx'), book(*forms))
        plan = run()
        c.eq(('fraUnread' in plan, plan['ok']), (False, True), 'the dry plan counts nothing', what='dry')
        res = run(dry=False, books=[{'name': f['name'], 'size': f['size']} for f in plan['files']])
        c.eq((res['ok'], res.get('fraUnread')), (True, [{'cycle': '2026-10-29', 'rows': 3}]), 'the import of a cycle: its rows whose hours are not read, counted by the reader of '
             'the free-route hours (a window and « winter (summer) » are read; a row without a position is not a free-route row)', what='counted')
        c.eq(sorted(res['fraUnread'][0]), ['cycle', 'rows'], 'the field is closed: a cycle and a number, no path and no name of workbook', what='closed')
        RF.write_xlsx(os.path.join(dl, 'eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx'), book(forms[0], forms[1]))
        plan = run()
        res = run(dry=False, books=[{'name': f['name'], 'size': f['size']} for f in plan['files']])
        c.eq((res['ok'], 'fraUnread' in res), (True, False), 'every hour read: no field', what='none')
        book_rows = [{'row': i, 'v': r} for i, r in enumerate(forms)]
        c.eq(fra.unread_rows({'rows': book_rows}), 3, 'the count is the one of the reader of the free-route rows (fra.kept_row, rad_flight.simple_ok)', what='reader')
        narrow = book_rows + [{'row': 90, 'v': forms[2][:12]}, {'row': 91, 'v': [None] * 15}, {'row': 92, 'v': None}]
        c.eq(fra.unread_rows({'rows': narrow}), 3, 'a row too narrow, or without text where the reader reads, is no free-route row: not counted, never an error '
             '(Sécurisation, 1 Jan 2027: the count comes after the books are written)', what='narrow')


@case('K1996', 'RAD conditions read once: each text is analysed ONE time into a form that never changes, then judged for every route; '
      'the verdicts are the written ones for both flights, a text over the bound is neither read nor kept',
      'K', static=True, tags=('fra-tools',),
      rule='The ergonomist (18 Dec): the analysis of a RAD text depends on the text alone, so it is done once and kept, in Python (no library, every tester gains); '
      'invented names, verdicts written by hand')
def k1996(c):
    R, rd, one, two = _rad_scene()
    # text → (verdict for flight one: ZZAA → ZZBB via PTONE then PTTWO at FL350 ; flight two: ZZCC → ZZDD via PTTWO then PTONE at FL210)
    written = {
        'DEP ZZAA': (True, False),
        'ARR/DEP ZZ_GROUP': (False, True),
        'VIA PTONE & RFL ABV FL300': (True, False),
        'VIA PTONE AND-THEN VIA PTTWO': (True, False),
        '1. DEP ZZCC 2. ARR ZZBB': (True, True),
        'VIA ZZ1 EXC DEP ZZCC': (True, False),
        'EXC A. DEP ZZAA B. ARR ZZDD': (False, False),
        'DEP ZZAA A. VIA PTONE B. VIA ZZQQQ': (True, False),
        'ABV FL300 AT PTTWO': (True, False),
        'BLW FL250 AT (PTTWO, ZZQQQ)': (False, True),
        'DEP ZZAA & ACFT UNKNOWN': (None, False),
        'VIA (PTONE ZZ1 PTTWO)': (True, None),      # flight two flies all its pieces, the other way round: not decided (rad_via)
    }
    R.compiled.cache_clear()
    got = {t: (R.condition(t, one, rd), R.condition(t, two, rd)) for t in written}
    c.eq(got, written, 'each condition judged for both flights gives the verdict written for it', what='verdicts')
    info = R.compiled.cache_info()
    again = {t: (R.condition(t, one, rd), R.condition(t, two, rd)) for t in written}
    after = R.compiled.cache_info()
    c.eq((after.misses - info.misses, after.hits - info.hits, again), (0, 2 * len(written), written),
         'a second judgement of the same texts reads none of them again (all from the kept form) and gives the same verdicts', what='kept analysis')
    form = R.compiled('VIA PTONE AND-THEN VIA PTTWO')
    c.ok(isinstance(form, tuple) and form[0] == 'then' and all(isinstance(x, tuple) for x in form[1]), form, 'the kept form is a tree of tuples (nothing a judgement could change)')
    size = R.compiled.cache_info().currsize
    c.eq((R.condition('DEP ZZAA & ' + 'X' * R.MAX_CONDITION, one, rd), R.compiled.cache_info().currsize), (None, size),
         'a text over MAX_CONDITION signs is not decided, and not kept', what='bound')
    # Security (C1): a dense text over MAX_KEPT_TEXT (but readable) is judged as before, its form not kept
    dense = ' & '.join(['VIA PTONE', 'VIA PTTWO', 'DEP ZZAA'] * (R.MAX_KEPT_TEXT // 30 + 1))
    info = R.compiled.cache_info()
    got = (R.condition(dense, one, rd), R.condition(dense, two, rd), R.compiled.cache_info())
    c.eq(got, (True, False, info), f'a dense text of {len(dense)} signs (over MAX_KEPT_TEXT, under MAX_CONDITION) is judged as a short one (flight one: true; '
         'flight two, another departure: false) and nothing is kept', what='long text')
    # the kept forms are counted in signs of text: the least recently read goes first
    kept = R._Kept(30)
    for t in ('DEP ZZAA', 'DEP ZZBB', 'DEP ZZCC', 'DEP ZZAA', 'ARR ZZDD'):
        kept(t)
    c.eq((list(kept.kept), kept.cache_info().signs), (['DEP ZZCC', 'DEP ZZAA', 'ARR ZZDD'], 24),
         'over 30 signs kept, the least recently read text (DEP ZZBB) is forgotten, a text read again stays', what='bounded in signs')


@case('K1997', 'Route engine, a computation the pilot replaced stops: the cancel of the launcher (job.cancelled, given to plan.compute as `stop`) is read at the safe '
      'points of the engine (a generation or a graph that begins, every 128 states of the search); it raises engine.Cancelled, never taken for the time guard '
      '(Interrupted) nor for an absence of route; the lock, the collector and the stop are given back; route/compute answers « cancelled » and keeps nothing',
      'K', static=True, tags=('route-core',),
      rule='Measured on 18 Dec (a tweak during the alternatives of the previous one: the new head waited behind alternatives nobody read any more); '
      'Security (18 Dec): stop at safe points only, the `finally` blocks give everything back, no partial answer kept, GUARD_S unchanged; invented data')
def k1997(c):
    import gc
    import tempfile
    import threading
    engine, rust_core = _engine()
    from route_engine import plan
    from regen import route as job_route
    nav = _nav(engine)
    g, start, end = nav.routing_graph()
    calls = []
    def stop_after(n):
        def stop():
            calls.append(1)
            return len(calls) > n
        return stop
    found = nav.search(g, start, end)
    outcomes = []
    for where, run in (('generation', lambda: nav.generate('P00', 'P45', 350, 30)), ('search', lambda: nav.search(g, start, end))):
        calls.clear()
        engine.STOP = stop_after(0)
        try:
            run()
            outcomes.append((where, 'ran to its end'))
        except engine.Cancelled as e:
            outcomes.append((where, 'Cancelled', isinstance(e, engine.Interrupted), isinstance(e, ValueError)))
        finally:
            engine.STOP = None
    c.ok(bool(found), found, 'without a stop, the search of the invented flight finds its route')
    c.eq(outcomes, [('generation', 'Cancelled', False, False), ('search', 'Cancelled', False, False)],
         'a stop asked before a generation or during a search raises Cancelled — neither the time guard nor « no route »', what='safe points')
    calls.clear()
    engine.STOP = stop_after(10 ** 6)
    try:
        again = nav.search(g, start, end)
    finally:
        engine.STOP = None
    c.ok(again == found and len(calls) >= 1, (len(calls), again == found), 'a stop that is never asked is read during the search and changes nothing')
    # plan.compute: the stop of THIS request during the computation, everything given back after a Cancelled
    from route_engine import collector
    seen, saved = [], (plan.check_request, plan.plan, plan.bound_result, plan.COLLECTOR)
    def fake(request, data):
        seen.append((engine.STOP is request['stop'], gc.isenabled()))
        engine.halt()
        return {'ok': True}
    plan.check_request, plan.plan, plan.bound_result = (lambda r: r), fake, (lambda r: r)
    plan.COLLECTOR = collector.Collector(plan.SOLVER_LOCK, later_s=3600)      # its pass is called by hand below (K1993 covers the clock)
    was = gc.isenabled()
    try:
        gc.enable()
        quiet = lambda: False
        first = plan.compute({'stop': quiet}, None, None, None, stop=quiet)
        asked = lambda: True
        try:
            plan.compute({'stop': asked}, None, None, None, stop=asked)
            raised = None
        except engine.Cancelled as e:
            raised = type(e).__name__
        free = []
        t = threading.Thread(target=lambda: free.append(plan.SOLVER_LOCK.acquire(blocking=False) and (plan.SOLVER_LOCK.release() or True)))
        t.start(); t.join()
        plan.COLLECTOR.run()      # the pass made after the answer
        after = (engine.STOP, gc.isenabled(), plan.rad_geometry.SHARED, free)
    finally:
        if plan.COLLECTOR.timer is not None:
            plan.COLLECTOR.timer.cancel()
        plan.check_request, plan.plan, plan.bound_result, plan.COLLECTOR = saved
        (gc.enable if was else gc.disable)()
    c.eq((first, raised, seen, after), ({'ok': True}, 'Cancelled', [(True, False), (True, False)], (None, True, None, [True])),
         'the stop is the request\'s own during the computation; a Cancelled leaves through plan.compute with the lock free, the collector on after its pass, '
         'SHARED and the stop removed', what='given back')
    # route/compute: « cancelled », nothing kept
    real = plan.compute
    class Job:
        def step(self, *a): pass
        def cancelled(self): return True
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, *job_route.DATA_REL))
        with open(job_route._paths(d)[0], 'wb') as f:
            f.write(b'{}')
        def stopped(*a, stop=None, **k):
            if stop is not None and stop():
                raise engine.Cancelled('stopped')
            return real(*a, **k)
        plan.compute = stopped
        try:
            res = job_route.compute(Job(), {'dep': 'ZZAA', 'arr': 'ZZBB', 'fl': 350}, {'data': d})
        finally:
            plan.compute = real
        kept = [n for _, _, files in os.walk(d) for n in files if n != 'rad.json.gz']
    c.eq((res.get('ok'), res.get('reason'), kept), (False, 'cancelled', []), 'route/compute stopped answers « cancelled » and writes no kept result', what='job')


@case('K2020', 'Route engine, the choice of this workstation (tools/route_core/choisir_moteur): « python » keeps the Python engine even with a compiled '
      'module — the module is never loaded, the cause is « chosen » (not a fallback) — and only when a module is compiled (without one the cause stays '
      '« absent »); without a choice, or a file that holds anything else, the path of before (the module is tried); « rust » removes the choice; the file '
      'is read at most 64 bytes, never an error', 'K', static=True, tags=('route-core',),
      rule='The user (19 Dec 2026): « un branchement rustique vs full python conditionnel, par un choix de l’utilisateur, via un script ? Par défaut '
           'python, si on veut, rust ? »; the ergonomist: one switch (rust_core.active), one file ignored by git, read nowhere else')
def k2020(c):
    import contextlib
    import io
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    sys.path.insert(0, str(ROOT / 'tools' / 'route_core'))
    import choose_engine
    saved = (dict(rust_core._state), rust_core.CHEMIN, rust_core.CHOICE, rust_core.DATA)
    def fresh():
        rust_core._state.update(module=False, engine='python', cause=None, when=None)
        return rust_core.active(), rust_core._state['cause']
    try:
        with tempfile.TemporaryDirectory() as td:
            rust_core.CHEMIN, rust_core.CHOICE = Path(td) / 'release' / 'not_a_module.bin', Path(td) / 'engine-choice'
            rust_core.DATA = str(Path(td) / 'data')      # no local record: a module tried is refused by the integrity check (« unrecorded », K2683)
            rust_core.CHOICE.write_text('python\n', encoding='utf-8')
            no_module = fresh()
            rust_core.CHEMIN.parent.mkdir()
            rust_core.CHEMIN.write_bytes(b'not a library')      # a « module » never loaded: trying it gives « unrecorded » (no record of this workstation)
            chosen = fresh()
            reads = {}
            for name, body in (('none', None), ('rust', b'rust\n'), ('upper', b'PYTHON\n'), ('long', b'python' + b' ' * 100), ('python', b' python \r\n')):
                with contextlib.suppress(FileNotFoundError):
                    rust_core.CHOICE.unlink()
                if body is not None:
                    rust_core.CHOICE.write_bytes(body)
                reads[name] = (rust_core.python_chosen(), fresh()[1])
            rust_core.CHOICE.unlink()
            rust_core.CHOICE.mkdir()      # a folder where the file should be: read as no choice
            reads['folder'] = (rust_core.python_chosen(), fresh()[1])
            rust_core.CHOICE.rmdir()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                said = [choose_engine.main(['python']), rust_core.CHOICE.read_text(encoding='utf-8'), choose_engine.main([]),
                        choose_engine.main(['rust']), rust_core.CHOICE.exists(), choose_engine.main(['autre'])]
    finally:
        rust_core._state.clear(); rust_core._state.update(saved[0])
        rust_core.CHEMIN, rust_core.CHOICE, rust_core.DATA = saved[1], saved[2], saved[3]
    c.eq((no_module, chosen), ((None, 'absent'), (None, 'chosen')), 'python chosen: « absent » without a compiled module, « chosen » with one (the module is not tried)', what='chosen')
    c.eq(reads, {'none': (False, 'unrecorded'), 'rust': (False, 'unrecorded'), 'upper': (False, 'unrecorded'), 'long': (False, 'unrecorded'), 'python': (True, 'chosen'),
                 'folder': (False, 'unrecorded')}, 'only the word « python » chooses it; anything else is the path of before (the module is tried)', what='file')
    c.eq(said, [0, 'python\n', 0, 1, False, 2], 'the script writes the choice, says the state, removes it for « rust » (no module here: it sends to '
         'compiler_coeur, exit 1), refuses another word', what='script')


@case('K2029', 'Route engine, the loop of the pilot: the free-route neighbours of a request that tries several levels are made for ALL the levels FL010 to '
      'FL660 (fra.KEEP_LEVELS, a superset: the selection stays made at each level) and stay for the next tweak (another level reads the same context) '
      'when the work since they were made holds in fra.KEEP_PAIRS (both engines); the graph of every level is the one made alone; a context over the '
      'bound is given back at the end of the request as before', 'K', static=True, tags=('route-core',),
      rule='Measured on 18 Dec (LFPG → LIRF, EGLL → LEMD, LFRS → EDDM, five levels each, the head then the alternatives: the same 30 answers, about 15 % less CPU): '
           'each request rebuilt the neighbours of every point; the ergonomist: optimise what runs 25 times a session; invented data')
def k2029(c):
    import datetime
    engine, rust_core = _engine()
    from route_engine import fra, plan
    bounds = [0, 500, 999, 1000, 1001, 2500.5, 9500, 34500, 35099, 35100, 65999, 66000, 66001, 70000]
    wrong = [(lo, hi, steps) for lo in bounds for hi in bounds for steps in (False, True)
             if fra.admissible_any(lo, hi, fra.KEEP_LEVELS, steps) != any(lo <= x * 100 and (steps or x * 100 <= hi) for x in sorted(fra.KEEP_LEVELS))]
    c.eq(wrong, [], 'admissible at one of all the levels, by the bounds: the same answer as the walk of the 651 levels', what='admissible')
    module = rust_core.active()      # the Rust core when it is compiled on this workstation (None: Python alone), read before the engine is set to Python
    saved_state, saved_hint, saved_pairs = dict(rust_core._state), fra.LEVEL_HINT, fra.KEEP_PAIRS
    rust_core._state.update(module=None, cause=None)
    when = datetime.datetime(2026, 12, 18, 10, 0)
    canon = lambda g: {u: [(v, sorted((k, repr(x)) for k, x in e.items())) for v, e in es] for u, es in g.items()}
    def graph(f, fl, hint, steps=False, density='normal'):
        fra.LEVEL_HINT = hint
        try:
            g = {'XDEP': [('Q00', {'route': 'DCT', 'nm': 1.0})]}
            f.graph(g, 'XDEP', 'XARR', fl, when, (), steps, density)
            return canon(g), list(f.discards)
        finally:
            fra.LEVEL_HINT = None
    try:
        levels = (290, 330, 360, 250, 410)
        alone = {fl: graph(_fra_world(fra), fl, None) for fl in levels}
        f = _fra_world(fra)
        kept, work = {}, []
        for fl in levels:      # one tweak after the other, each its own request with its own retry levels (plan.level_hint)
            before = f.near_pairs
            kept[fl] = graph(f, fl, frozenset(range(fl - 200, fl + 1, 20)))
            work.append(f.near_pairs - before)
            f.trim()
        c.ok(all(len(alone[fl][0]) > 20 for fl in levels) and len({len(alone[fl][0]) for fl in levels}) > 1, {fl: len(alone[fl][0]) for fl in levels},
             'the world is not trivial: every level has a graph, the levels see different graphs')
        c.eq([kept[fl] == alone[fl] for fl in levels], [True] * len(levels), 'the graph and the discarded gates of every level are those made alone', what='graphs')
        c.eq((work[0] > 0, sum(work[1:]) < work[0]), (True, True), 'the next tweaks read the neighbours the first one made: their own work is smaller than the first', what='kept')
        c.eq((f._neigh is not None, f._neigh[0][-1] is fra.KEEP_LEVELS), (True, True), 'after the requests the context stays, keyed by all the levels', what='stays')
        fra.KEEP_PAIRS = 0
        f.trim()
        over = f._neigh
        fra.KEEP_PAIRS = saved_pairs
        graph(f, 330, frozenset((330, 310)))
        f.near_pairs = f.neigh_from + fra.KEEP_PAIRS
        f.trim()
        at_bound = f._neigh is not None
        f.near_pairs += 1
        f.trim()
        c.eq((over, at_bound, f._neigh), (None, True, None), 'a context whose work since it was made goes over the bound is given back at the end of the request; at the bound it stays', what='bound')
        graph(f, 330, None)
        c.eq(f._neigh, None, 'a level computed alone keeps no neighbours, as before', what='alone')
        graph(f, 330, frozenset((330, 310)))
        hit = {'nav': type('N', (), {'fra': f})(), 'sig': None, 'rad': None, 'at': 0}
        old = dict(plan._CONTEXTS)
        plan._CONTEXTS.clear(); plan._CONTEXTS['k1998'] = hit
        try:
            plan._trim_neighbours()
            stays = f._neigh is not None
            engine.Nav.release_graph_caches(hit['nav'])      # the data epoch, a context dropped: the caches of the graph, the neighbours with them
        finally:
            plan._CONTEXTS.clear(); plan._CONTEXTS.update(old)
        c.eq((stays, f._neigh), (True, None), 'the end of a request keeps the context within the bound; the release of the graph caches still gives it back', what='plan')
        if module is not None:      # the Rust core, when it is compiled on this workstation: its context stays the same way, and its graphs are Python's
            rust_core._state.update(module=module, cause=None)
            f, work, same = _fra_world(fra), [], []
            for fl in levels:
                before = f.near_pairs
                same.append(graph(f, fl, frozenset(range(fl - 200, fl + 1, 20))) == alone[fl])
                work.append(f.near_pairs - before)
                f.trim()
            c.eq((same, type(f._neigh[1]).__name__, sum(work[1:]) < work[0]), ([True] * len(levels), 'FraCtx', True),
                 'with the Rust core: the same graphs, its context stays for the next tweak', what='rust')
    finally:
        fra.LEVEL_HINT, fra.KEEP_PAIRS = saved_hint, saved_pairs
        rust_core._state.clear(); rust_core._state.update(saved_state)


def _horizon_of(run):
    """(what `run()` learned about time under a clock set at 2026-12-20 09:58: slack in seconds or None, limit, unknown, its value)."""
    import datetime
    from route_engine import clock
    with clock.computing(datetime.datetime(2026, 12, 20, 9, 58)) as k:
        value = run()
    h = k.horizon
    return (None if h.slack is None else round(h.slack.total_seconds(), 3)), h.limit, h.unknown, value


@case('K2082', 'Route engine, the clock of a computation (route_engine/clock.py): the instant of the flight is read only inside a computation; every site that '
      'judges the time says when its verdict changes — a RAD window (applied or not), the summer and winter forms, the AIRAC months, a free-route '
      'window, the validity of a NAT track — and every cache on the path (the kept verdicts of the RAD windows, the free-route neighbours, the routing '
      'graphs, the kept context) gives back, at each use, what its making learned about the time', 'K', static=True, tags=('route-core',),
      rule='The ergonomist and AeroDB, 20 Dec: the window of a result is bounded by the nearest change of state of EVERY rule with a time condition the '
           'engine CONSULTED; a site that does not say its bound, or a cache that does not replay it, serves a stale result: each one is red here')
def k2082(c):
    import datetime
    engine, rust_core = _engine()
    from route_engine import clock, fra, graph_build, nat_layer, plan, rad_flight
    D = datetime.datetime
    try:
        clock.now()
        outside = 'read'
    except clock.OutsideComputation:
        outside = 'refused'
    c.eq((outside, _horizon_of(clock.now)[3]), ('refused', D(2026, 12, 20, 9, 58)), 'the instant is refused outside a computation, given inside', what='now')
    passage = D(2026, 12, 20, 9, 58, 30)
    rad_flight._clock_memo.cache_clear()
    rules = [('a window that opens in 90 s, not applied now', lambda: rad_flight.clock_active('10:00-12:00', passage, passage), (90.0, False)),
             ('the same verdict kept: replayed', lambda: rad_flight.clock_active('10:00-12:00', passage, passage), (90.0, False)),
             ('a window that closes in 90 s, applied now', lambda: rad_flight.clock_active('08:00-10:00', passage, passage), (90.0, True)),
             ('a bound exactly at the passage is behind it: the next is the end', lambda: rad_flight.clock_active('09:58-12:00', D(2026, 12, 20, 9, 58), D(2026, 12, 20, 9, 58)), (7320.0, True)),
             ('a free-route window that opens in 90 s', lambda: fra.time_ok('10:00-12:00', passage), (90.0, False)),
             ('a summer form one day before the change', lambda: rad_flight.summer_time(D(2026, 3, 28, 0, 58, 30)), (90.0, False)),
             ('an AIRAC period, 90 s before the month changes', lambda: rad_flight.airac_state('JAN', 'MAR', D(2026, 1, 31, 23, 58, 30)), (90.0, None)),
             ('a winter (summer) free-route window is read: closed now, until the summer window opens', lambda: fra.time_ok('22:30 - 04:00 (21:30 - 03:00)', passage), (41490.0, False))]
    got = [(label, _horizon_of(run)[0], _horizon_of(run)[3]) for label, run, _ in rules]
    c.eq(got, [(label, *want) for label, _, want in rules], 'each judge says, in seconds, how far the departure may move before its verdict changes', what='sites')
    tracks = [('a track that opens in 90 s', {'track': 'A', 'direction': 'east', 'from': '2026-12-20T10:00:00Z', 'to': '2026-12-20T18:00:00Z'}),
              ('a track with no end written', {'track': 'B', 'direction': 'east', 'from': '2026-12-20T10:00:00Z', 'to': None})]
    seen = [(label, *_horizon_of(lambda m=m: nat_layer.check(m, 350, True, passage))[0:3:2]) for label, m in tracks]
    c.eq([(label, s, bool(u)) for label, s, u in seen], [('a track that opens in 90 s', 90.0, False), ('a track with no end written', None, True)],
         'a NAT track says when its validity changes; a track whose window is not written makes the window of the result unknown', what='nat')
    saved_state, saved_hint = dict(rust_core._state), fra.LEVEL_HINT
    rust_core._state.update(module=None, cause=None)
    try:
        f = _fra_world(fra)
        night = D(2026, 12, 20, 21, 58, 30)      # the invented night row (22:00-06:00) opens in 90 s

        def graph(fl):
            fra.LEVEL_HINT = frozenset((290, 330))
            try:
                return f.graph({'XDEP': [('Q00', {'route': 'DCT', 'nm': 1.0})]}, 'XDEP', 'XARR', fl, night, (), False, 'normal')
            finally:
                fra.LEVEL_HINT = None
        first, again = _horizon_of(lambda: graph(290))[0], _horizon_of(lambda: graph(330))[0]
        c.eq((first, again, f._neigh is not None), (90.0, 90.0, True), 'the free-route graph says the night row; the next level reuses the kept neighbours and '
             'replays it', what='fra-neighbours')
    finally:
        fra.LEVEL_HINT = saved_hint
        rust_core._state.clear(); rust_core._state.update(saved_state)
    kept = clock.Horizon()
    kept.note_slack(datetime.timedelta(seconds=90))

    class Every(dict):      # a cache that holds every key: the hit path, whatever the key the engine computes
        def __init__(self, value):
            super().__init__()
            self.value = value

        def __contains__(self, k):
            return True

        def __getitem__(self, k):
            return self.value

        def get(self, k, default=None):
            return self.value

        def move_to_end(self, k):
            pass

    class Nav:
        pass
    Nav.__module__ = engine.__name__      # graph_build reads the names of the engine from the module of the Nav
    nav = Nav()
    nav.fra_floors, nav._routing_cache, nav._routing_horizons = {}, Every(('G', 'A', 'B')), Every(kept)
    routing = _horizon_of(lambda: graph_build.build(nav, 'XDEP', 'XARR', 350, 30))
    nav2 = Nav()
    nav2.fra_floors, nav2._routing_cache, nav2._routing_base, nav2._base_horizons = {}, {}, Every(({}, [], 'A', 'B', False, False, [])), Every(kept)
    nav2.nodes = {}
    base = _horizon_of(lambda: graph_build.build(nav2, 'XDEP', 'XARR', 350, 30)[1:])
    c.eq((routing[0], routing[3], base[0], base[3]), (90.0, ('G', 'A', 'B'), 90.0, ('A', 'B')),
         'a routing graph served from its cache, and a base served from its cache, replay the bound their making noted', what='graph-caches')
    saved = (plan.fingerprints, plan._CONTEXTS)
    plan.fingerprints = lambda: ('S', 'T')
    plan._CONTEXTS = Every({'nav_sig': 'S', 'rad_sig': 'T', 'nav': 'N', 'rad': 'R', 'at': 0, 'horizon': kept, 'rad_horizon': kept})
    try:
        ctx = _horizon_of(lambda: plan.context({}, 'root'))
    finally:
        plan.fingerprints, plan._CONTEXTS = saved
    c.eq((ctx[0], ctx[3]), (90.0, ('N', 'R')), 'a kept context replays what its making learned', what='context')
    import inspect
    from route_engine import fra_recovery, rust_core as R, sections
    texts = {'rust_core.fra_graph': (inspect.getsource(R.fra_graph), "clock.unknown('route libre jugée par le cœur Rust')"),
             'sections.solve: a departure hour': (inspect.getsource(sections), "clock.unknown('vol par sections"),
             'fra_recovery.build: the instant': (inspect.getsource(fra_recovery.build), 'when=clock.now()'),
             'fra_recovery.build: the free-route graph reused': (inspect.getsource(fra_recovery.build), "clock.replay(graph_build._horizons(nav,'_fra_graph_horizons').get(last))"),
             'fra_recovery.build: the regional graph reused': (inspect.getsource(fra_recovery.build), "else:clock.replay(getattr(nav,'_fra_recovery_horizons',{}).get(cache_key))"),
             'graph_build: the free-route graph reused': (inspect.getsource(graph_build._build), "clock.replay(_horizons(self,'_fra_graph_horizons').get(key))")}
    c.eq([k for k, (src, line) in texts.items() if line not in src], [], 'the sites a world of their own would be needed to drive say their bound (read in '
         'their code: the Rust core, an oceanic flight, the regional free route)', what='static-sites')


@case('K2083', 'Route results cache with a window (results_cache.lookup / keep, through route/compute of the launcher): a result whose computation '
      'says its window [from, until[ is served to any departure inside it — the minute is no longer in its key — and never outside: a rule that '
      'changes in 90 s (applied or not) gives a result served at the next minute and computed again after; a window the engine cannot say keeps '
      'the minute in the key; a window never crosses midnight UTC; a change of base or cycle never gives back an old result; a computation without '
      'a RAD book never serves one with it; an entry of the version before the window is never read', 'K', static=True, tags=('route-core',),
      rule='The ergonomist and AeroDB, 20 Dec, way (a): the date to the minute in the key recomputed a return to the same level one minute later '
           '(0.8 s seen by the pilot in Carburant); BUGS, 20 Dec: lookup and keep in route.py, the no-RAD variant kept apart')
def k2083(c):
    import datetime
    import json
    import tempfile
    from pathlib import Path
    _engine()
    import regen_jobs
    if ('route', 'compute') not in regen_jobs.REGISTRY:
        regen_jobs.load_verbs()
    from route_engine import clock, plan, rad_flight, results_cache as RC
    compute = regen_jobs.REGISTRY[('route', 'compute')][0]
    G = compute.__globals__
    state = {'rule': None, 'sig': 'S1', 'no_rad': False}
    calls = []

    def judged(request, root):      # the computation: one invented rule judged 30 s after the departure, nothing else
        calls.append(request.get('date'))
        t = clock.now() + datetime.timedelta(seconds=30)
        if state['rule'] == 'unknown':
            clock.unknown('an invented rule with no known end')
        elif state['rule']:
            rad_flight.clock_active(state['rule'], t, t)
        made = clock.now().isoformat(timespec='minutes') + 'Z'      # the engine writes the departure in the route and in its report
        return {'primary': {'ok': False, 'error': 'an invented computation', 'date': made, 'report': f'FL270 · {made} · Distance du tracé : 1 NM'},
                'alternatives': []}
    # the real _compute_fresh: the answer goes through the screen's form (view.to_view) or the engine's ({ plan }), as on the launcher
    saved = (G['_compute_fresh'], G['_book'], RC.signature, plan.check_request, plan.plan, plan.bound_result)
    G['_book'] = lambda data, date: (str(data) + '/route/rad.json.gz', state['no_rad'])
    RC.signature = lambda d, r, f, args=None: state['sig']
    plan.check_request, plan.plan, plan.bound_result = (lambda r: r), judged, (lambda r: r)
    rad_flight._clock_memo.cache_clear()
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ctx = {'data': str(Path(td) / 'data')}

            def ask(date, engine=False, **more):
                n = len(calls)
                form = {'dep': 'LFRS', 'arr': 'LFML', 'fl': 270} if engine else {'action': 'compute', 'adep': 'LFRS', 'adest': 'LFML', 'fl': 270}
                r = compute(regen_jobs.Job('route', 'compute', {}), {**form, 'date': date, **more}, ctx)
                state['last'] = r
                return ('computed' if len(calls) > n else 'served') if r.get('ok') else r

            year = datetime.datetime.now(datetime.timezone.utc).year + 1      # a flight planned next year: the deadline of the entry is never already past
            day = f'{year}-06-10T'
            state['rule'] = '10:00-12:00'      # consulted, not applied at 09:58: it opens 90 s after the passage, 2 min after the departure
            opens = [ask(day + '09:58'), ask(day + '09:59'), ask(day + '09:58'), ask(day + '10:00'), ask(day + '09:57')]
            c.eq(opens, ['computed', 'served', 'served', 'computed', 'computed'], 'a rule not applied that opens in 2 min: the next minute is served, the '
                 'minute it opens is computed again, an earlier departure is computed', what='not-applied')
            hours = []
            for engine_form in (False, True):      # computed at 09:58, served at 09:59, the end of its window: every hour of the answer is the one asked
                ask(day + '09:58', engine=engine_form, fl=280)
                first = dict(state['last']['cache'])
                ask(day + '09:59', engine=engine_form, fl=280)
                text = json.dumps({k: v for k, v in state['last'].items() if k != 'cache'}, ensure_ascii=False)
                served = state['last']['cache']
                hours.append(('09:58' in text, text.count('09:59') >= 2, served['hit'], (served['computedAt'], served['until']) == (first['computedAt'], first['until'])))
            c.eq(hours, [(False, True, True, True), (False, True, True, True)], 'a result served at the end of its window says the hour of DEPARTURE asked, '
                 'never the one it was computed for (the request, the route, its report, the window), in the screen\'s form and in the engine\'s; its '
                 'cache.computedAt and cache.until stay those of the first computation (the hour of the CALCULATION is a true fact, shown by Carburant)',
                 what='hour-asked')
            engine = [ask(day + '09:58', engine=True), ask(day + '09:59', engine=True), ask(day + '10:00', engine=True)]
            c.eq(engine, ['computed', 'served', 'computed'], 'the same through the engine\'s form ({ plan: { window } })', what='engine-form')
            state['rule'] = '08:00-10:30'      # applied at 10:28, it closes 2 min later
            closes = [ask(day + '10:28', fl=290), ask(day + '10:29', fl=290), ask(day + '10:30', fl=290)]
            c.eq(closes, ['computed', 'served', 'computed'], 'a rule applied that closes in 2 min: the same', what='applied')
            state['rule'] = None
            free = [ask(day + '14:00', fl=310), ask(day + '23:59', fl=310), ask(f'{year}-06-11T00:01', fl=310)]
            c.eq(free, ['computed', 'served', 'computed'], 'no rule with a time: the window ends at midnight UTC, never later', what='day')
            state['rule'] = 'unknown'
            unknown = [ask(day + '09:00', fl=330), ask(day + '09:00', fl=330), ask(day + '09:01', fl=330)]
            c.eq(unknown, ['computed', 'served', 'computed'], 'a window the engine cannot say: the minute stays in the key (the same minute served, the '
                 'next computed)', what='unknown')
            state['rule'] = None
            ask(day + '15:00', fl=350)
            state['sig'] = 'S2'
            c.eq((ask(day + '15:01', fl=350), ask(day + '15:02', fl=350)), ('computed', 'served'), 'a new base or a new cycle (another signature): the old '
                 'result is never given back, the new one is kept', what='cycle')
            state['no_rad'] = True
            c.eq((ask(day + '15:03', fl=350), ask(day + '15:04', fl=350)), ('computed', 'served'), 'a computation without a RAD book is kept apart', what='no-rad')
            state['no_rad'] = False
            c.eq(ask(day + '15:05', fl=350), 'served', 'and never serves a request with the book (nor the reverse)', what='with-rad')
            old = {'action': 'compute', 'adep': 'LFRS', 'adest': 'LFML', 'fl': 370, 'date': day + '16:00'}
            folder = Path(ctx['data']) / 'local' / 'route-cache'
            for k in (RC.key(old), RC.free_key(old)):
                (folder / (k + '.json')).write_text(json.dumps({'version': 1, 'key': k, 'sig': 'S2', 'computedAt': 'a', 'until': None,
                                                                'result': {'ok': True, 'evil': 1}}), encoding='utf-8')
            c.eq(ask(day + '16:00', fl=370), 'computed', 'an entry of the version before the window is never read', what='version')
            undated = plan.compute({'dep': 'LFRS', 'date': day[:10]}, ctx['data'], None, None)
            c.eq(('window' in undated, ask(day[:10], fl=410), ask(day[:10], fl=410)), (False, 'computed', 'served'), 'a request with a date and no hour says no '
                 'window: it is kept under its whole request', what='no-hour')
            past = [ask('2020-06-10T09:00', fl=390), ask('2020-06-10T09:01', fl=390)]
            c.eq(past, ['computed', 'computed'], 'a window already over on this workstation\'s clock is never served', what='past')
    finally:
        G['_compute_fresh'], G['_book'], RC.signature, plan.check_request, plan.plan, plan.bound_result = saved



@case('K2096', 'Route results cache, the procedures in its signature (results_cache.signature with the request, through route/compute and route/levels of the launcher): a file of procedures '
      'of ANOTHER aerodrome rewritten keeps the kept route (served); the file of the departure or of the arrival rewritten, APPEARING (a first read, a manual file) or DISAPPEARING, or a new '
      'cycle folder that carries one, gives it again (computed); the aerodromes at the two ends of a written route count as the departure and the arrival; the ground of an aerodrome never counts',
      'K', static=True, tags=('route-core',),
      rule='The relay and the ergonomist, 23 Dec 2026 (SOG-0524, SOG-0475: « au moins 15\" de calcul, alors que la route est censée être en cache »): plan.fingerprint walked the whole of proc/, '
           'so the automatic read of a sheet (20 Dec) or a click threw away every kept route. Red before: another aerodrome rewritten → computed')
def k2096(c):
    import datetime
    import json
    import os
    import tempfile
    from pathlib import Path
    from unittest.mock import patch
    _engine()
    import regen_jobs
    if ('route', 'compute') not in regen_jobs.REGISTRY:
        regen_jobs.load_verbs()
    from route_engine import plan, results_cache as RC
    compute = regen_jobs.REGISTRY[('route', 'compute')][0]
    G = compute.__globals__
    calls = []

    def judged(request, root):      # the computation: nothing searched, an answer of the screen's form
        calls.append(1)
        return {'primary': {'ok': False, 'error': 'an invented computation'}, 'alternatives': []}      # the form of K2083: the answer of the verb is `ok`, it is kept
    saved = (G['_book'], plan.check_request, plan.plan, plan.bound_result)
    G['_book'] = lambda data, date: (str(data) + '/route/rad.json.gz', False)      # the real one takes (data, date) since the book is decided once (_decide)
    plan.check_request, plan.plan, plan.bound_result = (lambda r: r), judged, (lambda r: r)
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            cycle = data / 'proc' / '2026-11-26'
            cycle.mkdir(parents=True)
            (data / 'proc' / 'ground').mkdir()
            put = lambda path, n=0: (path.parent.mkdir(parents=True, exist_ok=True), path.write_text(json.dumps({'procedures': [], 'n': n}), encoding='utf-8'))
            for ad in ('LFXC', 'LFXD', 'ZZAA', 'ZZAB', 'ZZAC'):
                put(cycle / f'{ad}.json')
            put(data / 'proc' / 'ground' / 'LFXC.json')
            ctx = {'data': str(data)}
            year = datetime.datetime.now(datetime.timezone.utc).year + 1
            touch = [0]

            def rewrite(path):      # a read that writes the file again: another size, another date
                touch[0] += 1
                put(path, touch[0])
                os.utime(path, ns=(1_700_000_000_000_000_000 + touch[0] * 10**9,) * 2)

            def ask(form=None):
                n = len(calls)
                r = compute(regen_jobs.Job('route', 'compute', {}), dict(form or {'action': 'compute', 'adep': 'LFXC', 'adest': 'LFXD', 'fl': 270, 'date': f'{year}-06-10'}), ctx)
                return ('computed' if len(calls) > n else 'served') if r.get('ok') else r.get('reason')
            first = [ask(), ask()]
            rewrite(cycle / 'ZZAA.json')
            other = ask()
            rewrite(data / 'proc' / 'ground' / 'LFXC.json')
            ground = ask()
            c.eq((first, other, ground), (['computed', 'served'], 'served', 'served'), 'another aerodrome\'s procedures rewritten (a sheet read by itself, a click), or the ground of the '
                 'departure: the kept route is served', what='other')
            rewrite(cycle / 'LFXC.json')
            dep = [ask(), ask()]
            rewrite(cycle / 'LFXD.json')
            arr = ask()
            put(data / 'proc' / 'manual' / 'LFXD.json')
            appears = [ask(), ask()]
            (cycle / 'LFXC.json').unlink()
            gone = ask()
            put(data / 'proc' / '2026-12-24' / 'LFXD.json')
            new_cycle = ask()
            c.eq((dep, arr, appears, gone, new_cycle), (['computed', 'served'], 'computed', ['computed', 'served'], 'computed', 'computed'),
                 'the departure\'s or the arrival\'s file rewritten, a manual file that appears, a file that disappears, a new cycle that carries one: computed again', what='own')
            text = {'dep': 'LFXC', 'arr': 'LFXD', 'route': 'ZZAB DCT ABCDE ZZAC', 'fl': 270, 'date': f'{year}-06-10', 'mode': 'validate'}
            written = [ask(text), ask(text)]
            rewrite(cycle / 'ZZAC.json')
            end = ask(text)
            rewrite(cycle / 'ZZAA.json')
            not_named = ask(text)
            c.eq((written, end, not_named), (['computed', 'served'], 'computed', 'served'), 'a written route: the aerodromes at its ends count (the engine takes them for the departure and the '
                 'arrival), an aerodrome it does not name does not', what='text')
            rad, fra = str(data / 'route' / 'rad.json.gz'), None
            levels = {'adep': 'LFXC', 'adest': 'LFXD', 'levels': [310, 330], 'date': f'{year}-06-10'}
            before = RC.signature(str(data), rad, fra, levels)
            rewrite(cycle / 'ZZAA.json')
            kept = RC.signature(str(data), rad, fra, levels) == before
            rewrite(data / 'proc' / 'manual' / 'LFXD.json')
            changed = RC.signature(str(data), rad, fra, levels) != before
            whole = RC.signature(str(data), rad, fra)
            rewrite(cycle / 'ZZAA.json')
            c.eq((kept, changed, RC.signature(str(data), rad, fra) != whole), (True, True, True), 'route/levels has the same signature (another aerodrome: kept; the arrival: changed); '
                 'a signature without the request still walks the whole of proc/', what='levels')
            from route_engine import engine, fra as FRA
            with patch.object(engine, 'DATA_DIR', str(data)), patch.object(engine, 'RAD_FILE', rad), patch.object(FRA, 'FRA_FILE', fra):
                before_fix = plan.fingerprint() + RC.code_stamp()
            c.eq(RC.signature(str(data), rad, fra), before_fix, 'without the request the signature is strictly the one of before (BUGS, condition 1)', what='unchanged')
            forms = [RC.aerodromes({'adep': 'lfxc', 'adest': 'LFXD'}), RC.aerodromes({'dep': 'LFXC', 'arr': 'LFXD', 'route': 'N0450F350 ZZAB DCT ABCDE ZZAC/F350'}),
                     RC.aerodromes({'adep': '../LFXC', 'adest': 'LF/XD', 'route': '..\\.. LFXD/27 ' + 'ABCD ' * 50 + 'ZZAC'}), RC.aerodromes({'adep': 7, 'route': ['LFXC']}), RC.aerodromes(None)]
            c.eq(forms, [['LFXC', 'LFXD'], ['LFXC', 'LFXD', 'ZZAB', 'ZZAC'], ['LFXD', 'ZZAC'], [], []], 'the aerodromes of a request: codes of four signs only, the two ends of a written '
                 'text (its second word after a speed group, POINT/Fnnn read as POINT), five at most; never a path nor a name given by the request (BUGS, condition 2)', what='aerodromes')
    finally:
        G['_book'], plan.check_request, plan.plan, plan.bound_result = saved


@case('K2097', 'Route results cache, the procedures in its signature (2): the engine reads the procedures of the departure and of the arrival ONLY — every call of procedures.Catalog.prepare '
      'in the engine and the launcher is given the departure or the arrival, and the request has no field that names another aerodrome (an alternate, a via point, a variant are not read for '
      'their procedures). A new call or a new field fails here: its aerodromes then enter results_cache.aerodromes',
      'K', static=True, tags=('route-core',),
      rule='The relay, 23 Dec 2026, point (2), and the ergonomist: « le DÉGAGEMENT entre-t-il dans le calcul mis en cache ? S\'il y entre, ses procédures entrent aussi dans l\'empreinte »')
def k2097(c):
    import ast
    _engine()
    from route_engine import plan
    sites = []
    for folder in ('tools/route_engine', 'tools/regen'):
        for path in sorted((ROOT / folder).glob('*.py')):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'prepare' and 'procedures' in ast.unparse(node.func.value):
                    sites.append((path.name, ast.unparse(node.args[0]) if node.args else ''))
    loops = {}
    for path in (ROOT / 'tools/route_engine/engine.py', ROOT / 'tools/route_engine/plan.py'):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.For) and isinstance(node.target, ast.Name) and node.target.id == 'ad' and 'procedures.prepare' in ast.unparse(node):
                loops[path.name] = ast.unparse(node.iter)
    c.eq((sorted(sites), loops), ([('engine.py', 'ad'), ('plan.py', 'ad')], {'engine.py': '[dep, arr]', 'plan.py': "[request.get('dep'), request.get('arr')]"}),
         'two calls only, each in a loop over the departure and the arrival', what='calls')
    named = sorted(k for k, t in plan.FIELDS.items() if t is str or t == (list, str))
    c.eq(named, sorted(['fl_basis', 'dep', 'arr', 'route', 'via', 'date', 'mode', 'dep_runway', 'arr_runway', 'level_strategy', 'objective', 'traffic', 'aircraft', 'alternative_levels']),
         'the text fields of a request: no alternate aerodrome; `via` names points the route passes, whose procedures are never read', what='fields')


# K2084: every read of the date or the hour in the engine, and every cache kept in memory on the path of a computation, with its reason
DAY = 'a day read only: a window never crosses midnight UTC (plan.compute, clock.until of the next day)'
OUTSIDE = 'outside a computation only (no clock set)'
DATE_READS = [
    ('engine.py', "try: return dt.date(int(m[3])", 'date_in: a date WRITTEN in the RAD book, not the instant'),
    ('engine.py', 'def today():', 'the day of a request with no date: plan.compute then sets an unknown window'),
    ('engine.py', "dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')", 'engine.today'),
    ('engine.py', 'self.root=Path(root); self.date=date', 'Nav: the day given by plan.context, read on the clock'),
    ('engine.py', 'self.date=date; self.groups={}', 'Rad: the same day'),
    ('engine.py', 'if start and self.date<start', DAY), ('engine.py', 'if end and self.date>end', DAY),
    ('engine.py', "when=dt.datetime.fromisoformat(str(request.get('date') or today())", OUTSIDE + ': engine.assess reads clock.now() in a computation'),
    ('engine.py', "Nav(request.get('root','E:/defa'),when.date())", 'the day of the instant read on the clock'),
    ('engine.py', "(when.date()-dt.date.fromisoformat(cycle)).days>=28", DAY),
    ('engine.py', '{r["date"]}', 'the report writes the date of the request the answer is computed for'),
    ('fra.py', "b['start']<=str(date)", 'the FRA book of the cycle: ' + DAY),
    ('graph_build.py', 'dt.datetime.combine(self.date,dt.time(12))', OUTSIDE + ': with no instant given, noon of the day'),
    ('import_books.py', "strptime(m.group(1), '%d/%m/%Y').date()", 'a date WRITTEN in an imported book'),
    ('import_books.py', 'start = dt.date(int(m.group(3))', 'a date WRITTEN in an imported book'),
    ('import_books.py', 'return dt.date.fromisoformat(text)', 'a date WRITTEN in a compiled book (the start and end of a book, checked when the book is read back)'),
    ('nat_layer.py', '`nat = { track, direction, from, to, stale, issued }`', 'a comment'),
    ('nat_layer.py', 'day = nav.date if isinstance(nav.date, dt.date)', 'a stale track: ' + DAY),
    ('nat_layer.py', 'day = dt.date.fromisoformat(str(nav.date)[:10])', DAY),
    ('nat_layer.py', "stale = bool(t['to'] and day and t['to'].date() < day)", DAY),
    ('nat_refresh.py', 'now = now or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)', 'the NAT re-read by the launcher, BEFORE the computation'),
    ('nat_refresh.py', 'now = now or datetime.datetime.now(datetime.timezone.utc)', 'the NAT re-read by the launcher, BEFORE the computation'),
    ('nav_data.py', 'self.folder=folder;self.date=str(date)', 'the cycle of the data: ' + DAY),
    ('nav_data.py', "p.name<=self.date),reverse=True)", DAY), ('nav_data.py', "p.stem<=self.date),reverse=True)", DAY),
    ('nav_data.py', 'if declared>self.date:continue', DAY),
    ('plan.py', "dt.datetime.fromisoformat(out['date'].replace('Z', '+00:00'))", 'the check of the SHAPE of the request'),
    ('plan.py', "dt.datetime.fromisoformat(args['date'].replace('Z', '+00:00'))", 'the check of the SHAPE of a parity request'),
    ('plan.py', "value = dt.datetime.fromisoformat(request['date'].replace('Z', '+00:00'))", 'plan.nav_time: ' + OUTSIDE),
    ('plan.py', "text = str(request.get('date') or engine.today())", 'plan.request_instant: the instant that SETS the clock'),
    ('plan.py', 'date = (clock.now() if clock.current() else request_instant(request)[0]).date()', 'plan.context: the day read on the clock'),
    ('plan.py', "if len(str(request.get('date', ''))) > 10:", 'depart_of: whether an hour is given; the instant comes from the clock'),
    ('plan.py', "if not request.get('date'):", 'a request with no date: its window is unknown'),
    ('plan.py', "request['date'] = clock.now().date().isoformat() if clock.current() else engine.today()", 'a request with no date: its window is unknown; '
     'the day read on the clock in a computation (one « today » only, never two around midnight)'),
    ('plan.py', 'clock.until(instant.date() + dt.timedelta(days=1))', 'the bound of the day'),
    ('procedures.py', "folder.name<=str(nav.date)", 'the cycle of the procedures: ' + DAY),
    ('procedures.py', "if d.get('cycle','9999')<=str(nav.date)", DAY),
    ('rad_diagnostics.py', "when = datetime.fromisoformat(primary['date']", 'the diagnostic compares the date WRITTEN in the answer with its trace: no judgement'),
    ('rad_flight.py', 'd=dt.date(moment.year,month,31)', 'summer_time: the dates of the clock change, told to the clock'),
    ('results_cache.py', "text = args.get('date') if isinstance(args, dict) else None", 'the cache, outside the computation: the departure asked'),
    ('results_cache.py', 'now = now or dt.datetime.now(dt.timezone.utc)', 'the cache, outside the computation: the workstation time for the deadline'),
    ('results_cache.py', '`request.date` (la demande telle qu', 'a docstring'),
    ('results_cache.py', "v['date'] = args.get('date')", 'restamp: a served result says the departure ASKED (the request as written)'),
    ('results_cache.py', "if not args.get('date'):      # sans date", 'a request with no date: kept for the day only'),
    ('results_cache.py', 'now.astimezone(dt.timezone.utc).date() + dt.timedelta(days=1)', 'a request with no date is kept until the end of the workstation\'s day'),
    ('rust_core.py', '_state.update(cause=cause, when=int(time.time() * 1000))', 'the time of a fallback of the module, for the diagnostic'),
    ('rust_core.py', 'old = time.time() - SWEEP_AGE', 'the age of a copy folder left by an earlier start (_sweep), outside a computation')]
REPLAYED = 'its horizon is kept with it and replayed at each use (clock.record / replay)'
NO_TIME = 'does not depend on the hour'
CACHES = {
    'CACHE': 'dct_limits, fra_floor: the RAD rows active on the day (key: the book and the day of the RAD, K2085): ' + DAY,
    '_fra_graph_cache': REPLAYED, '_routing_cache': REPLAYED, '_routing_base': REPLAYED, '_fra_recovery_graph_cache': REPLAYED,
    '_fra_recovery_horizons': 'the horizons of the regional graphs', '_clock_memo': REPLAYED, '_season_memo': REPLAYED, '_CONTEXTS': REPLAYED,
    '_match': 'the aerodrome groups of the RAD: ' + NO_TIME, '_blk': 'the all-day prohibitions: ' + DAY,
    '_turn_cache': 'the geometry of the turns: ' + NO_TIME, '_portions': 'the portions of airways: ' + NO_TIME, '_way_adj': 'the neighbours along an airway: ' + NO_TIME,
    'date_in': 'a date written as text: ' + NO_TIME, '_tokens': 'the words of a rule text: ' + NO_TIME, '_dir_routes': 'the direction of the airways: ' + NO_TIME, '_whole_graph_cache': 'the whole directed network (Nav.whole_graph), no level: ' + NO_TIME,
    '_high_by_lat': 'the high points by latitude: ' + NO_TIME, '_rad_chain_cache': 'the path of an airway between two points: ' + NO_TIME,
    '_fra_discards': 'the gates set aside for their level only, kept with the free-route graph (replayed)', '_routing_costed': 'the cost of the edges: ' + NO_TIME,
    '_CACHE': 'the table of levels of the cycle (a file): ' + NO_TIME, '_last': 'nat_refresh: the time of the last try of the launcher, outside a computation',
    '_pos': 'nat_refresh: positions read, outside a computation', '_rnav_metadata': 'the RNAV metadata: ' + NO_TIME, 'aliases': 'the names of an airway: ' + NO_TIME,
    '_STAMP': 'the fingerprint of the code', '_rc_intern': 'the texts shared with the Rust module: ' + NO_TIME,
    '_nat_kept': 'a flight by sections: its window is unknown as soon as an hour is given', '_free_shared': 'a flight by sections: the same reason',
    '_compose_spaces': 'the spaces of a cycle: ' + DAY}
CACHE_PATTERNS = (r"(?m)^(\w+)\s*=\s*(?:\{\}|dict\(\)|collections\.OrderedDict\(\))", r"self\.(_\w+)\s*=\s*(?:\{\}|dict\(\)|collections\.OrderedDict\(\))",
                  r"setdefault\('(_\w+)'", r"(\w+)\s*=\s*functools\.lru_cache", r"@functools\.lru_cache[^\n]*\n\s*def (\w+)", r"nav\.(_\w+)\s*=\s*\{",
                  r"hasattr\((?:self|nav),'(_\w+)'\)")


@case('K2084', 'Route engine, the clock is the only door to the instant: every read of the date or the hour in tools/route_engine (outside clock.py) is '
      'one of the listed reads, each with its reason (a day read, a written date, outside a computation, the shape of a request); every cache kept in '
      'memory is listed, replayed or set aside with its reason — a new read or a new cache is red until it says how it keeps the window right',
      'K', static=True, tags=('route-core',),
      rule='AeroDB, 20 Dec: « un site oublié = résultat périmé : s\'il lit request[\'date\'] directement, il doit échouer à un test, pas passer » ; '
           'every cache on the path replays or is set aside with its reason')
def k2084(c):
    import re
    folder = ROOT / 'tools' / 'route_engine'
    reads = re.compile(r"\[.date.\]|get\(.date.|today\(|\.date\b|datetime\.now|date\.today|utcnow|time\.time\(")
    stray, used = [], set()
    for path in sorted(folder.glob('*.py')):
        if path.name == 'clock.py':
            continue
        for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if not reads.search(line):
                continue
            hit = [i for i, (f, frag, _why) in enumerate(DATE_READS) if f == path.name and frag in line]
            used.update(hit)
            if not hit:
                stray.append(f'{path.name}:{n}: {line.strip()[:120]}')
    c.eq(stray, [], 'every read of the date or the hour is a listed one (else: clock.now(), or a reason added here)', what='reads')
    c.eq([DATE_READS[i][:2] for i in range(len(DATE_READS)) if i not in used], [], 'every listed read still exists (a list that only grows hides nothing)', what='listed')
    names = {}
    for path in sorted(folder.glob('*.py')):
        text = path.read_text(encoding='utf-8')
        for p in CACHE_PATTERNS:
            for m in re.finditer(p, text):
                names.setdefault(m.group(1), path.name)
    c.eq(sorted(f'{f}: {n}' for n, f in names.items() if n not in CACHES), [], 'every cache kept in memory is listed: replayed, or set aside with its reason', what='caches')


@case('K2085', 'Route engine, the window of a result read by AeroDB (20 Dec): a free-route time written with a non-breaking space is read and bounded, '
      'never an error; a bound that cannot be read makes the window unknown; the free-route floors are kept per book AND per day of the RAD; a '
      'free-route context made at 21:58:00 is not served at 21:58:40 (the whole instant is in the key, never the minute alone); a bound that falls '
      'exactly on the instant counts on the side the judge decides (the summer form one day before, the end of a NAT track); the windowed key of '
      'the results cache serves only entries with their `from`; a request with no date is never served the next day', 'K', static=True,
      tags=('route-core',), rule='AeroDB, review of v3-route-window (6697da87c6), 20 Dec: points 2, 3, 5, 6 and 7')
def k2085(c):
    import datetime
    import json
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    from route_engine import clock, fra, fra_floor, nat_layer, rad_flight, results_cache as RC
    D = datetime.datetime
    passage = D(2026, 12, 20, 9, 58, 30)
    spaces = [_horizon_of(lambda s=s: fra.time_ok(f'10:00{s}-{s}12:00', passage))[0:4:3] for s in (' ', '\u00a0', '\u202f', '\t')]
    c.eq(spaces, [(90.0, False)] * 4, 'a free-route time is read and bounded whatever the blank between its hours (the judge and the clock read '
         'the same text)', what='blanks')
    c.eq(bool(_horizon_of(lambda: clock.slack(None))[2]), True, 'a bound that cannot be read makes the window unknown, never an error', what='none')
    edges = [_horizon_of(lambda: rad_flight.summer_time(D(2026, 3, 28, 1, 0)))[0],
             _horizon_of(lambda: nat_layer.check({'track': 'A', 'direction': 'east', 'from': '2026-12-20T08:00:00Z', 'to': '2026-12-20T10:00:00Z'},
                                                 350, True, D(2026, 12, 20, 10, 0)))[0]]
    c.eq(edges, [0.0, 0.0], 'a bound exactly at the instant that the judge has not crossed yet (one day before the summer change, the end of a NAT '
         'track) ends the window at once', what='bounds')

    class Rad:      # an invented book: one floor row of Italy, active on the first day only
        def __init__(self, day):
            self.date, self.book = day, {'sha256': 'invented', 'sheets': {fra_floor.SHEET: [{'v': ['ADD', '', '', '', 'LIRRFRA', 'ABV FL305', 'H24', 'FRA', '']}]}}

        def active(self, r):
            return self.date == datetime.date(2026, 12, 20)
    fra_floor.CACHE.clear()
    days = [fra_floor.floors(Rad(datetime.date(2026, 12, 20))), fra_floor.floors(Rad(datetime.date(2026, 12, 21)))]
    c.eq([bool(x) for x in days], [True, False], 'the free-route floors of a book are those of the day of the RAD (a row active the first day only is '
         'not read on the second)', what='floors')
    saved_state, saved_hint = dict(rust_core._state), fra.LEVEL_HINT
    rust_core._state.update(module=None, cause=None)
    try:
        f = _fra_world(fra)
        fra.LEVEL_HINT = frozenset((290, 330))
        made = [_horizon_of(lambda t=t: f.graph({'XDEP': [('Q00', {'route': 'DCT', 'nm': 1.0})]}, 'XDEP', 'XARR', 290, t, (), False, 'normal'))[0]
                for t in (D(2026, 12, 20, 21, 58), D(2026, 12, 20, 21, 58, 40))]
        c.eq(made, [120.0, 80.0], 'the night row opens at 22:00: 120 s after 21:58:00, 80 s after 21:58:40 — the context of the first is not '
             'replayed for the second', what='same-minute')
        from route_engine import graph_build
        c.eq(graph_build.when_key(D(2026, 12, 20, 21, 58)) != graph_build.when_key(D(2026, 12, 20, 21, 58, 40)), True, 'the free-route graphs kept by '
             'graph_build and fra_recovery (graph_build.when_key) are kept per instant, seconds included', what='graph-key')
    finally:
        fra.LEVEL_HINT = saved_hint
        rust_core._state.clear(); rust_core._state.update(saved_state)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        now = D(2026, 6, 10, 9, 0, tzinfo=datetime.timezone.utc)
        asked = {'action': 'compute', 'adep': 'LFRS', 'adest': 'LFML', 'fl': 270, 'date': '2026-06-10T09:00'}
        RC.store(td, RC.free_key(asked), 'S', {'ok': True, 'made': 'by hand'}, now)      # a free-key file without `from`: never written by keep
        c.eq(RC.lookup(td, asked, 'S', now), None, 'the windowed key serves only an entry that says its window', what='from')
        undated = {'action': 'compute', 'adep': 'LFRS', 'adest': 'LFML', 'fl': 270}
        meta = RC.keep(td, undated, 'S', {'ok': True}, now)
        c.eq((meta or {}).get('until'), '2026-06-11T00:00:00Z', 'a request with no date is kept until the end of the day only', what='undated')
    static = {'fra_recovery drops the horizon with the graph': "_horizons(nav,'_fra_graph_horizons').pop(old,None)" in (ROOT / 'tools' / 'route_engine' / 'fra_recovery.py').read_text(encoding='utf-8')}
    c.eq([k for k, v in static.items() if not v], [], 'a graph taken out of a cache leaves with its horizon', what='static')


# ------------------------------------------------------------------------------------------------------------------- K2619 : le raccord des routes NAT
@case('K2619', 'The NAT tracks are linked to the high network with the SAME nodes as before, faster (tools/route_engine/nat_layer.nearest): the LINK_NODES nearest nodes '
      'within LINK_NM, in the order of sorted((NM, key)), equal to the former computation of the distance of every node of the latitude band — on invented networks with '
      'duplicated points, equal distances, nodes just inside and just outside LINK_NM, the poles and the antimeridian — and the exact distance is computed only for the finalists',
      'K', static=True, tags=('route-core',),
      rule='The ergonomist, 23 Dec 2026 (O5): « OUI au n° 2 maintenant (boîte englobante + plus proches sans tri complet, dans nat_layer.py, cas rouge, résultat identique prouvé) »')
def k2619(c):
    import random
    _engine()
    from route_engine import geo, nat_layer
    rnd = random.Random(2619)

    class Nav:
        def __init__(self):
            self.nodes = {}
    calls = [0]

    def counting(a, b):
        calls[0] += 1
        return geo.nm(a, b)

    def reference(nav, node, high):      # the former expression of nat_layer.add, word for word
        near = sorted((geo.nm(nav.nodes[node], nav.nodes[k]), k) for k in high if k != node and abs(nav.nodes[k]['lat'] - nav.nodes[node]['lat']) < nat_layer.LINK_NM / 60 + .1)
        return [(d, k) for d, k in near if d <= nat_layer.LINK_NM][:nat_layer.LINK_NODES]
    diffs, finals, band, ends = [], [], [], 0
    for trial in range(30):
        nav = Nav()
        lat0, lon0 = rnd.choice([(52.0, -20.0), (60.0, -10.0), (88.5, 0.0), (10.0, 179.5), (45.0, -35.0)])
        for i in range(400):
            nav.nodes[f'N{trial}_{i:03d}'] = {'lat': rnd.uniform(max(-89.9, lat0 - 18), min(89.9, lat0 + 18)), 'lon': (lon0 + rnd.uniform(-40, 40) + 180) % 360 - 180}
        keys = list(nav.nodes)
        for i in range(40):      # duplicated points and twins at the same distance
            src = nav.nodes[rnd.choice(keys)]
            nav.nodes[f'D{trial}_{i:03d}'] = dict(src)
        entry = f'E{trial}'
        nav.nodes[entry] = {'lat': lat0, 'lon': lon0}
        for i, nm_ in enumerate((nat_layer.LINK_NM - 1e-6, nat_layer.LINK_NM + 1e-6, 0.0, 1.0)):      # just inside, just outside, on the point, very near
            lat = lat0 + nm_ / 60.0
            nav.nodes[f'B{trial}_{i}'] = {'lat': lat if lat <= 90 else lat0 - nm_ / 60.0, 'lon': lon0}
        high = set(nav.nodes) - {entry}
        pts = nat_layer.units_of(nav, high, {})
        for node in [entry] + rnd.sample(sorted(high), 5):
            ends += 1
            want = reference(nav, node, high)
            calls[0] = 0
            got = nat_layer.nearest(nav, node, pts, counting)
            finals.append(calls[0])
            band.append(sum(1 for k in high if k != node and abs(nav.nodes[k]['lat'] - nav.nodes[node]['lat']) < nat_layer.LINK_NM / 60 + .1))
            if got != want:
                diffs.append((node, got, want))
    c.eq(diffs[:2], [], f'the same links as the former computation, for {ends} ends of tracks', what='identical')
    c.ok(max(finals) <= 50 and sum(finals) * 20 < sum(band), (max(finals), sum(finals), sum(band)), 'the exact distance for the finalists only (at most 50 by end, less than a twentieth of the band)',
         'distance computed for the finalists only', what='finalists')


# ------------------------------------------------------------------------------------------------------------------- K2529 : une seule copie des jeux, la reprise d'une lecture d'office
@case('K2529', 'The verb sets of the launcher are loaded ONCE (tools/regen_jobs.py load_verbs): every verb of REGISTRY lives in the module `regen.<set>` that regen_auto, '
      'base_cycle and the follow-up of a job import, and no second copy `regen_<set>` exists — so the mark « reading » of an automatic read of the procedures is cleared '
      'by the end of the job: an automatic read of A that gives way to a gesture on B RESUMES after B, where it was, says « waiting » meanwhile (never absent nor an error), '
      'and asks no address that already answered',
      'K', static=True, tags=('launcher',),
      rule='The ergonomist, 23 Dec 2026: « un GESTE passe devant une lecture d\'office ; la lecture d\'office de A reprend après, là où elle en était, sans redemander une adresse '
           'qui a répondu ; pendant l\'attente, A reste « en attente » à l\'écran » ; BUGS: « une seule copie du module pour tout le lanceur »')
def k2529(c):
    import email.message
    import io
    import tempfile
    import threading
    import time
    import urllib.parse
    import urllib.request
    import urllib.response
    import zlib
    from pathlib import Path
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    J.load_verbs()
    sets = sorted(p.stem for p in (ROOT / 'tools' / 'regen').glob('*.py') if not p.stem.startswith('_'))
    wrong = sorted({f.__module__ for f, _ in J.REGISTRY.values() if f.__module__.startswith('regen') and f.__module__ not in ('regen_jobs',)
                    and not (f.__module__.startswith('regen.') and sys.modules.get(f.__module__) is sys.modules.get('regen.' + f.__module__.split('.', 1)[1]))})
    copies = sorted(m for m in sys.modules if m in {f'regen_{s}' for s in sets})
    c.eq((wrong, copies), ([], []), 'every verb lives in regen.<set>, and no second copy regen_<set> is loaded', what='one copy')
    # the resume, through the real launcher (Jobs, proc/eaip-fetch, Reception) and a fake SIA in the process
    import proc_ead
    import proc_sia
    sia, log, lk, t0 = 'www.sia.aviation-civile.gouv.fr', [], threading.Lock(), time.perf_counter()

    def codes(icao):
        return [f'AD_2_{icao}_DATA_0{i}.pdf' for i in (1, 2)] + [f'AD_2_{icao}_DATA_SID_RWY{k:02d}_RNAV_CODE_01.pdf' for k in range(1, 5)]

    def https_open(handler, req):
        parts = urllib.parse.urlsplit(req.full_url)      # the TARGET (the closed proxy door of the bench is req.host), never contacted
        host, method, path = (parts.hostname or '').lower(), req.get_method(), parts.path
        if host != sia:
            raise OSError(f'case: host refused {host}')
        if method == 'HEAD':
            body = b''
        elif 'Atlas-VAC' in path:
            body = b'<a href="AD-2.LFXC.pdf"><a href="AD-2.LFXD.pdf">'
        elif path.endswith('.html'):
            icao = path.split('FR-AD-2.')[1][:4] if 'FR-AD-2.' in path else 'LFXC'
            body = ''.join(f'<a href="../Cartes/{icao}/{n}">{n}</a>' for n in codes(icao)).encode()
        else:
            body = b'%PDF-1.4 ' + path.rsplit('/', 1)[-1].encode()
        time.sleep(0.15)
        with lk:
            log.append(f'{method} {path}')
        h = email.message.Message()
        h['Content-Length'] = str(len(body))
        r = urllib.response.addinfourl(io.BytesIO(body), h, req.full_url, 200)
        r.msg = 'OK'
        return r
    fixtures = sorted((ROOT / 'frame/aerodb/test/fixtures/eaip/LFBD').glob('*.rows.txt'))
    coding = [p.read_text(encoding='utf-8').splitlines() for p in fixtures if 'CODE' in p.name]      # the pages of coding (SID, STAR, RNP) read the tables of coding, the data pages the data tables
    plain = [p.read_text(encoding='utf-8').splitlines() for p in fixtures if 'CODE' not in p.name]

    def parse(path, *a, **k):
        time.sleep(0.25)
        name = os.path.basename(str(path))
        pool = coding if 'CODE' in name else plain
        return [pool[zlib.crc32(name.encode()) % len(pool)]]      # a STABLE choice (a `hash()` of the path changed with every run: one run in twenty had four pages of coding without a table of coding: « no procedure could be read », a failed job that is the case's, not the launcher's)
    saved = urllib.request.HTTPSHandler.https_open, proc_sia.all_pages_rows, proc_sia.iac_pages_rows
    urllib.request.HTTPSHandler.https_open, proc_sia.all_pages_rows, proc_sia.iac_pages_rows = https_open, parse, parse
    td = Path(tempfile.mkdtemp())
    (td / 'data').mkdir()
    jobs = J.Jobs(J.REGISTRY, {'data': str(td / 'data'), 'secrets': str(td / 's')}, min_gap={})
    seen = {'A': [], 'B': []}

    def follow(tag, jid, end):
        while time.time() < end:
            v = jobs.view(jid) or {}
            word = (v.get('state'), bool(v.get('queued')), ((v.get('result') or {}).get('reason')))
            if not seen[tag] or seen[tag][-1] != word:
                seen[tag].append(word)
            if v.get('resumedAs'):
                jid = v['resumedAs']
                continue
            if v.get('state') not in ('running', 'waiting', None) and not v.get('queued') and (v.get('result') or {}).get('reason') != 'yielded' or v.get('gaveUp'):
                return v
            time.sleep(0.05)
        return {}
    try:
        a = jobs.start('proc', 'eaip-fetch', {'icao': 'LFXC'}, author='TST', page_auto=True)
        time.sleep(1.2)
        b = jobs.start('proc', 'eaip-fetch', {'icao': 'LFXD'}, author='TST')
        end = time.time() + 60
        vb = follow('B', b.get('job'), end) if b.get('ok') else {}
        va = follow('A', a.get('job'), end) if a.get('ok') else {}
    finally:
        urllib.request.HTTPSHandler.https_open, proc_sia.all_pages_rows, proc_sia.iac_pages_rows = saved
    again = sorted({p for p in log if log.count(p) > 1})
    a_words = {w for w in seen['A'] if w[0] in ('error',) or w[2] not in (None, 'yielded')}
    c.eq({'A started': a.get('ok'), 'B started': b.get('ok'), 'B done': (vb.get('result') or {}).get('ok'), 'A gave way': ('cancelled', True, 'yielded') in seen['A'],
          'A resumed and done': (va.get('result') or {}).get('ok'), 'A never an error': sorted(a_words, key=str), 'asked again': again},
         {'A started': True, 'B started': True, 'B done': True, 'A gave way': True, 'A resumed and done': True, 'A never an error': [], 'asked again': []},
         'the gesture on B passes; A says « waiting » (queued), resumes after B, ends done, and no address is asked twice', what='resume')


@case('K3239', 'A job never reads « done » or « error » before its result is there: the two runners of tools/regen_jobs.py (`_run`, `_run_read`) set the CLEANED result first and the state after; K2529 failed one run in six (« A resumed and done: None »): since the cleaning of the result (22 Dec 2026) the state was set BEFORE a cleaning that takes a moment on a big result, and a page that polled between the two read a finished job without a result; '
      'proved with a cleaning that holds for 0.3 s while the case reads the view every 5 ms: a job that ends well, a job that raises and a parallel read, none is seen finished without its result',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 29 Dec 2026 (the Relais, K2529 intermittent): a real defect, older than the two heads (c80c490993): the result is written before the state, so that a poll never finds « done » with nothing')
def k3239(c):
    import tempfile
    import threading
    import time
    from unittest import mock
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    real = J.scrub

    def slow(value, data=''):
        time.sleep(0.3)      # the cleaning of a big result takes a moment: the window the poll fell into
        return real(value, data)

    def boom(job, a, ctx):
        raise RuntimeError('the verb fails')
    seen = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, mock.patch.object(J, 'scrub', slow), mock.patch.object(J, 'PARALLEL', J.PARALLEL | {('t', 'read')}):
        jobs = J.Jobs({('t', 'job'): (lambda job, a, ctx: {'ok': True}, lambda a: {}), ('t', 'boom'): (boom, lambda a: {}), ('t', 'read'): (lambda job, a, ctx: {'ok': True}, lambda a: {})},
                      {'data': td}, min_gap={}, auto_resume=False)
        for verb in ('job', 'boom', 'read'):
            out = jobs.start('t', verb, {})
            bad, last, end = [], {}, time.time() + 15
            while time.time() < end:
                last = jobs.view(out.get('job')) or {}
                if last.get('state') in ('done', 'error', 'cancelled') and last.get('result') is None:
                    bad.append(last.get('state'))
                if last.get('state') in ('done', 'error', 'cancelled') and last.get('result') is not None:
                    break
                time.sleep(0.005)
            seen[verb] = (bool(out.get('ok')), bad, last.get('state'), (last.get('result') or {}).get('ok'))
    c.eq(seen, {'job': (True, [], 'done', True), 'boom': (True, [], 'error', None), 'read': (True, [], 'done', True)},
         'a finished job, a failed one and a parallel read: never « done » or « error » without the result in the same view (the poll every 5 ms, the cleaning held 0.3 s)', what='result before state')


# ----------------------------------------------------------------------------------------------------------------------- third security audit (23 Dec 2026): the compiled books and the workbooks are read within bounds
def _books_world(td, bomb_bytes):
    """Invented compiled books in `td`: a good RAD book and a good FRA book, the same books followed by `bomb_bytes` blanks once decompressed
    (a gzip bomb that is still valid JSON), and the same books with one field nested 40 levels deep. Returns {name: path}."""
    import gzip
    import json
    rad = [{'file': 'RAD_2611_v1_0.xlsx', 'title': 'invented', 'start': '2026-10-29', 'end_exclusive': '2026-11-26', 'sha256': '0' * 64,
            'headers': {}, 'sheets': {'Annex 1': [{'row': 2, 'v': ['', '', '', 'FIXGRP', '(LFPO)'], 'strike_removed': False}]}}]
    fra = [{'file': 'eurocontrol-airac-2611-fra-points-x.xlsx', 'start': '2026-10-29', 'sha256': '0' * 64, 'rows': []}]
    out = {}
    for name, books in (('rad', rad), ('fra', fra)):
        text = json.dumps(books).encode('utf-8')
        out[name] = os.path.join(td, name + '.json.gz')
        with gzip.open(out[name], 'wb', compresslevel=1) as f:
            f.write(text)
        out[name + '-bomb'] = os.path.join(td, name + '-bomb.json.gz')
        with gzip.open(out[name + '-bomb'], 'wb', compresslevel=1) as f:
            f.write(text[:-1])
            blank = b' ' * (1 << 20)
            left = bomb_bytes
            while left > 0:
                f.write(blank[:min(left, len(blank))])
                left -= len(blank)
            f.write(b']')
        deep = [dict(books[0], extra=json.loads('[' * 40 + ']' * 40))]
        out[name + '-deep'] = os.path.join(td, name + '-deep.json.gz')
        with gzip.open(out[name + '-deep'], 'wb') as f:
            f.write(json.dumps(deep).encode('utf-8'))
    return out


@case('K2610', 'Route engine, the compiled books rad.json.gz and fra.json.gz are read within bounds (third security audit, n° 7): the engine '
      '(Rad, Fra) and the importer (import_books.load) read at most BOOKS_MAX decompressed bytes and BOOKS_DEPTH levels; a gzip bomb or a '
      'deep nesting is refused with a closed code, the engine then behaves as with no book that covers the date (RAD: « contrôle RAD '
      'indisponible »; FRA: no free route), the importer refuses a book too large instead of rewriting it without its cycles', 'K', static=True,
      tags=('route-core',), rule='Third audit of the security session, 23 Dec 2026, n° 7 (engine.py Rad, fra.py Fra, import_books.load: '
      'gzip + json.load without bound); the same path as tools/fra_routes.py (safe_json); a compiled datum is never purged')
def k2610(c):
    import datetime
    import tempfile
    engine, _rust = _engine()
    from route_engine import fra, import_books as I
    limit = getattr(I, 'BOOKS_MAX', 128 * 1024 * 1024)
    day = datetime.date(2026, 11, 1)
    saved = (engine.RAD_FILE, fra.FRA_FILE)
    got = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        w = _books_world(td, limit)
        try:
            for kind in ('', '-bomb', '-deep'):
                engine.RAD_FILE, fra.FRA_FILE = w['rad' + kind], w['fra' + kind]
                r, f = engine.Rad(day), fra.Fra(None, day, 30)
                got['rad' + kind] = (r.book is not None, getattr(r, 'refused', 'no code'))
                got['fra' + kind] = (f.book is not None, getattr(f, 'refused', 'no code'))
                try:
                    loaded = [b['start'] for b in I.load(w['rad' + kind])]
                except ValueError as e:
                    loaded = ('refused', getattr(e, 'code', str(e)[:40]))
                got['load' + kind] = loaded
            engine.RAD_FILE, fra.FRA_FILE = os.path.join(td, 'absent.json.gz'), os.path.join(td, 'absent.json.gz')
            try:
                engine.Rad(day)
                got['rad-absent'] = 'read'
            except FileNotFoundError as e:
                got['rad-absent'] = ('FileNotFoundError', td in str(e))
            got['fra-absent'] = fra.Fra(None, day, 30).book
            got['load-absent'] = I.load(os.path.join(td, 'absent.json.gz'))
        finally:
            engine.RAD_FILE, fra.FRA_FILE = saved
    c.eq(got, {'rad': (True, ''), 'fra': (True, ''), 'load': ['2026-10-29'],
               'rad-bomb': (False, 'too-large'), 'fra-bomb': (False, 'too-large'), 'load-bomb': ('refused', 'too-large'),
               'rad-deep': (False, 'too-deep'), 'fra-deep': (False, 'too-deep'), 'load-deep': [],
               'rad-absent': ('FileNotFoundError', False), 'fra-absent': None, 'load-absent': []},
         'a good book is read (no code); a book over the decompressed bound or the depth is not read and says why with a closed code; the engine then has '
         'no book; the importer refuses the book too large (a ValueError with its code: nothing is rewritten) and reads a malformed one as empty; an absent '
         'book is as before (the RAD book says it is missing without the path)', what='books')
    c.eq((limit, getattr(I, 'BOOKS_DEPTH', None)), (128 * 1024 * 1024, 32), 'the bounds of a compiled book: its decompressed bytes and its levels', what='bounds')


def _xlsx_raw(path, sheets, shared=None, extra=None):
    """An invented .xlsx written part by part: `sheets` [(name, sheet XML body)], `shared` the body of sharedStrings.xml (None: no part),
    `extra` {part: bytes} written as is (a part replaced or added). The XML bodies are written inside the namespace of SpreadsheetML."""
    import zipfile
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    parts = {'[Content_Types].xml': '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
             'xl/workbook.xml': f'<?xml version="1.0"?><workbook {ns} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                                + ''.join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets, 1)) + '</sheets></workbook>',
             'xl/_rels/workbook.xml.rels': '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                           + ''.join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + '</Relationships>'}
    for i, (_n, body) in enumerate(sheets, 1):
        parts[f'xl/worksheets/sheet{i}.xml'] = f'<?xml version="1.0"?><worksheet {ns}><sheetData>{body}</sheetData></worksheet>'
    if shared is not None:
        parts['xl/sharedStrings.xml'] = f'<?xml version="1.0"?><sst {ns}>{shared}</sst>'
    parts.update(extra or {})
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, blob in parts.items():
            if blob is not None:
                z.writestr(name, blob)
    return path


def _far_rows(n, first=1):
    """`n` rows that each hold ONE cell in column 200 (GR): a few bytes each, but a row padded to the width of the sheet is 200 cells."""
    return ''.join(f'<row r="{r}"><c r="GR{r}" t="inlineStr"><is><t>x</t></is></c></row>' for r in range(first, first + n))


def _xlsx_try(xlsx, path):
    """('read', number of cells) or ('refused', code, the text of the error) or ('raised', the type of the exception)."""
    try:
        book = xlsx.sheets(path)
        return ('read', sum(len(cells) for _n, rows in book for _r, cells in rows))
    except xlsx.XlsxError as e:
        return ('refused', getattr(e, 'code', None), str(e))
    except Exception as e:  # noqa: BLE001 — the case says which exception escaped
        return ('raised', type(e).__name__)


@case('K2611', 'Route engine, the .xlsx reader bounds the WHOLE workbook (third security audit, n° 4): the cells produced, padding included, the '
      'decompressed XML of all its parts, the shared strings and the text are counted against global budgets and the workbook is refused '
      '(XlsxError too-large) as soon as one is passed, before the rows are built; a 200-column sheet of 20,000 rows and three sheets of '
      '8,000 rows (each under the budget, together over it) are refused; the RAD and FRA workbooks of the fixtures are read as before', 'K', static=True,
      tags=('route-core',), rule='Third audit of the security session, 23 Dec 2026, n° 4: MAX_ROWS x MAX_COLS x MAX_SHEETS multiplied (a 242 KB '
      'workbook reached 335 MB in memory); global budgets for the whole workbook')
def k2611(c):
    import tempfile
    _engine()
    _regen_path()
    import route_fixture as RF
    from route_engine import import_books as I, xlsx
    got = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        one = _xlsx_raw(os.path.join(td, 'one.xlsx'), [('Annex 2B', _far_rows(20_000))])
        three = _xlsx_raw(os.path.join(td, 'three.xlsx'), [(f'Annex {i}', _far_rows(8_000)) for i in range(3)])
        small = _xlsx_raw(os.path.join(td, 'small.xlsx'), [('Annex 1', _far_rows(4_000))])
        got['one sheet'] = _xlsx_try(xlsx, one)[:2]
        got['three sheets'] = _xlsx_try(xlsx, three)[:2]
        got['small'] = _xlsx_try(xlsx, small)[:2]
        shared = _xlsx_raw(os.path.join(td, 'shared.xlsx'), [('S', '<row r="1"><c r="A1" t="s"><v>0</v></c></row>')], shared='<si><t>a</t></si>' * 1001)
        text = _xlsx_raw(os.path.join(td, 'text.xlsx'), [('S', ''.join(f'<row r="{r}"><c r="A{r}" t="s"><v>0</v></c></row>' for r in range(1, 1001)))],
                         shared='<si><t>' + 'w' * 1000 + '</t></si>')
        saved = {k: getattr(xlsx, k, None) for k in ('MAX_SHARED', 'MAX_TEXT', 'MAX_XML', 'MAX_PART')}
        try:
            xlsx.MAX_SHARED = 1000
            got['shared strings'] = _xlsx_try(xlsx, shared)[:2]
            xlsx.MAX_SHARED = saved['MAX_SHARED']
            xlsx.MAX_TEXT = 500_000
            got['text'] = _xlsx_try(xlsx, text)[:2]
            xlsx.MAX_TEXT = saved['MAX_TEXT']
            xlsx.MAX_XML = 100_000
            got['xml'] = _xlsx_try(xlsx, small)[:2]
        finally:
            for k, v in saved.items():
                if v is None:
                    if hasattr(xlsx, k):
                        delattr(xlsx, k)
                else:
                    setattr(xlsx, k, v)
        rad = os.path.join(td, 'RAD_2611_v1_0.xlsx')
        RF.write_xlsx(rad, RF.rad_sheets(True), strike_style_cells={('Annex 2B', 3, 8)}, rich_strike={('Annex 2B', 3, 12): ('Kept ', 'struck')})
        kind, book = I.read_book(rad)
        row = book['sheets']['Annex 2B'][1]
        got['rad'] = (kind, book['start'], len(book['sheets']['Annex 2B']), row['v'][7], row['v'][11], row['strike_removed'])
    c.eq(got, {'one sheet': ('refused', 'too-large'), 'three sheets': ('refused', 'too-large'), 'small': ('read', 800_000),
               'shared strings': ('refused', 'too-large'), 'text': ('refused', 'too-large'), 'xml': ('refused', 'too-large'),
               'rad': ('rad', '2026-10-29', 3, '', 'Kept', True)},
         'one sheet over the cell budget once padded, three sheets over it together, too many shared strings, too much text, too much decompressed '
         'XML: refused (too-large); a sheet under the budgets and the fixture RAD workbook are read as before (struck cell, struck run)', what='budgets')
    c.eq((getattr(xlsx, 'MAX_CELLS', None), getattr(xlsx, 'MAX_XML', None), getattr(xlsx, 'MAX_SHARED', None), getattr(xlsx, 'MAX_TEXT', None)),
         (3_000_000, 160 * 1024 * 1024, 1_000_000, 32_000_000), 'the global budgets of a workbook', what='values')


def _regen_path():
    """tests/v3 on the path (route_fixture) and tools/ (the launcher's modules)."""
    import sys
    for p in (str(ROOT / 'tests' / 'v3'), str(ROOT / 'tools')):
        if p not in sys.path:
            sys.path.insert(0, p)


@case('K2612', 'Route engine, the .xlsx reader says a refusal with a closed code and a fixed sentence (third security audit, n° 4): XlsxError '
      'carries `code` (too-large, invalid, refused, encoding, unreadable) and the sentence of that code, never a part name nor a cell text; a DOCTYPE '
      'is refused, a file that is not a zip, a missing part, a malformed XML, a shared string out of range and a style that is not a number are '
      'invalid — no other exception escapes the reader', 'K', static=True,
      tags=('route-core',), rule='Third audit of the security session, 23 Dec 2026, n° 4: « XlsxError messages and any other exception must '
      'never carry cell text or part names to the screen »')
def k2612(c):
    import tempfile
    _engine()
    from route_engine import xlsx
    secret = 'SECRET-CELL-7'
    got = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        row = f'<row r="1"><c r="A1" t="inlineStr"><is><t>{secret}</t></is></c></row>'
        cases = {
            'doctype': _xlsx_raw(os.path.join(td, 'doctype.xlsx'), [('S', row)], extra={'xl/sharedStrings.xml': b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><sst><si><t>&a;</t></si></sst>'}),
            'not a zip': os.path.join(td, 'notzip.xlsx'),
            'no rels': _xlsx_raw(os.path.join(td, 'norels.xlsx'), [('S', row)], extra={'xl/_rels/workbook.xml.rels': None}),
            'malformed': _xlsx_raw(os.path.join(td, 'malformed.xlsx'), [('S', row + f'<row r="2"><c r="A2"><v>{secret}</c></row>')]),
            'shared index': _xlsx_raw(os.path.join(td, 'index.xlsx'), [('S', row + '<row r="2"><c r="A2" t="s"><v>99</v></c></row>')], shared=f'<si><t>{secret}</t></si>'),
            'style': _xlsx_raw(os.path.join(td, 'style.xlsx'), [('S', row + f'<row r="2"><c r="A2" s="{secret}"><v>1</v></c></row>')]),
            'part too large': _xlsx_raw(os.path.join(td, 'large.xlsx'), [('S', _far_rows(3_000))]),
        }
        with open(cases['not a zip'], 'wb') as f:
            f.write(b'PK' + secret.encode())
        saved = {k: getattr(xlsx, k, None) for k in ('MAX_XML', 'MAX_PART')}
        try:
            for what, path in cases.items():
                if what == 'part too large':
                    xlsx.MAX_XML = xlsx.MAX_PART = 50_000
                got[what] = _xlsx_try(xlsx, path)
        finally:
            for k, v in saved.items():
                if v is None:
                    if hasattr(xlsx, k):
                        delattr(xlsx, k)
                else:
                    setattr(xlsx, k, v)
    messages = getattr(xlsx, 'MESSAGES', {})
    told = {k: (v[0], v[1], v[1] in messages and v[2] == messages[v[1]] and secret not in v[2] and 'xl/' not in v[2]) if v[0] == 'refused' else v for k, v in got.items()}
    c.eq(told, {'doctype': ('refused', 'refused', True), 'not a zip': ('refused', 'invalid', True), 'no rels': ('refused', 'invalid', True),
                'malformed': ('refused', 'invalid', True), 'shared index': ('refused', 'invalid', True), 'style': ('refused', 'invalid', True),
                'part too large': ('refused', 'too-large', True)},
         'each refusal is an XlsxError with its closed code and the fixed sentence of that code (no cell text, no part name); no other exception escapes', what='codes')
    c.eq((sorted(messages), issubclass(xlsx.XlsxError, ValueError)), (['encoding', 'invalid', 'refused', 'too-large', 'unreadable'], True),
         'five codes (encoding: the refusals of 9562648a21, a part that is not UTF-8 text), one fixed sentence each; XlsxError stays a ValueError (the callers that catch ValueError still catch it)', what='closed')


@case('K2613', 'Route engine, a workbook is read in a BOUNDED CHILD (import_books.read_book_bounded, tools/route_engine/book_child.py through '
      'pdf_guard._run_child: python -I, an empty folder, a cleaned environment, memory and time bounded): the RAD and FRA workbooks of the '
      'fixtures give the same entry as the reading in the process; a workbook over the budgets, a DOCTYPE, a file that is not a workbook, a '
      'child over its time and a child that answers a forged entry give a closed code (XlsxError); the file read stays on disk, its bytes '
      'intact; the name and the SHA-256 of the entry are the parent\'s own', 'K', static=True,
      tags=('route-core',), rule='Third audit of the security session, 23 Dec 2026, n° 4; the target of the ergonomist: « la lecture dans un '
      'enfant borné ; le lanceur ne rend que des codes ; les octets reçus sont gardés même si la lecture échoue »')
def k2613(c):
    import hashlib
    import tempfile
    _engine()
    _regen_path()
    import route_fixture as RF
    from route_engine import import_books as I, xlsx

    def sha(p):
        with open(p, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    bounded = getattr(I, 'read_book_bounded', None)
    c.ok(callable(bounded), repr(bounded), 'import_books.read_book_bounded, the bounded reader of a workbook', what='reader')
    got = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        rad = os.path.join(td, 'RAD_2611_v1_0.xlsx')
        RF.write_xlsx(rad, RF.rad_sheets(True), strike_style_cells={('Annex 2B', 3, 8)}, rich_strike={('Annex 2B', 3, 12): ('Kept ', 'struck')})
        fra = os.path.join(td, 'eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx')
        RF.write_xlsx(fra, RF.fra_sheets())
        got['rad'] = bounded(rad) == I.read_book(rad)
        got['fra'] = bounded(fra) == I.read_book(fra)
        bad = {'bomb': _xlsx_raw(os.path.join(td, 'RAD_2612_v1_0.xlsx'), [('Cover', ''), ('Annex 2B', _far_rows(20_000))]),      # RAD by its sheet names: its sheets are read
               'doctype': _xlsx_raw(os.path.join(td, 'RAD_2613_v1_0.xlsx'), [('Cover', ''), ('Annex 1', '')], extra={'xl/sharedStrings.xml': b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "a">]><sst/>'}),
               'not a book': os.path.join(td, 'RAD_2614_v1_0.xlsx')}
        with open(bad['not a book'], 'wb') as f:
            f.write(b'PK\x03\x04 not a workbook')
        before = {k: sha(p) for k, p in bad.items()}

        def code(fn):
            try:
                fn()
                return 'read'
            except xlsx.XlsxError as e:
                return getattr(e, 'code', None)
        for k, p in bad.items():
            got[k] = code(lambda p=p: bounded(p))
        saved = I.CHILD_TIMEOUT
        I.CHILD_TIMEOUT = 0.01
        try:
            got['timeout'] = code(lambda: bounded(rad))
        finally:
            I.CHILD_TIMEOUT = saved
        forged = os.path.join(td, 'forged_child.py')
        with open(forged, 'w', encoding='utf-8') as f:
            f.write('import json, sys\n'
                    'kind = sys.argv[1].endswith("RAD_2611_v1_0.xlsx")\n'
                    'entry = {"file": "elsewhere.xlsx", "title": "t", "start": "2026-10-29", "end_exclusive": "2026-11-26", "sha256": "f" * 64, "headers": {}, "sheets": {}}\n'
                    'if not kind: entry["start"] = "C:/Users/someone"\n'
                    'json.dump({"kind": "rad", "entry": entry}, open(sys.argv[2], "w"))\n')
        ok = bounded(rad, child=forged)
        got['forged names'] = (ok[1]['file'], ok[1]['sha256'] == sha(rad))
        got['forged entry'] = code(lambda: bounded(fra, child=forged))
        got['kept'] = all(os.path.isfile(p) and sha(p) == before[k] for k, p in bad.items())
    c.eq(got, {'rad': True, 'fra': True, 'bomb': 'too-large', 'doctype': 'refused', 'not a book': 'invalid', 'timeout': 'too-large',
               'forged names': ('RAD_2611_v1_0.xlsx', True), 'forged entry': 'invalid', 'kept': True},
         'the child gives the same entries as the process; every failure is a closed code; the forged names are replaced by the parent\'s own, a forged '
         'date is refused; the files read stay on disk, unchanged', what='child')


_K2614_STYLES = ('<?xml version="1.0"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy-mm-dd hh:mm"/></numFmts>'
                 '<fonts count="2"><font><sz val="11"/></font><font><strike/><sz val="11"/></font></fonts>'
                 '<cellXfs count="4"><xf numFmtId="0" fontId="0"/><xf numFmtId="0" fontId="1"/><xf numFmtId="14" fontId="0"/><xf numFmtId="164" fontId="0"/></cellXfs></styleSheet>')
_K2614_SHARED = '<si><t>Head</t></si><si><r><t xml:space="preserve">Kept </t></r><r><rPr><strike/></rPr><t>gone</t></r></si><si><t>x &amp; y</t></si>'
_K2614_A = ('<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Inline</t></is></c><c r="D1"><v>42</v></c><c r="E1"><v>3.25</v></c></row>'
            '<row r="3"><c r="A3" t="b"><v>1</v></c><c r="B3" t="str"><v>formula text</v></c><c r="C3" t="e"><v>#N/A</v></c><c r="D3" s="2"><v>45000</v></c><c r="E3" s="3"><v>45000.5</v></c></row>'
            '<row r="4"><c r="A4" s="1" t="s"><v>0</v></c><c r="B4" t="s"><v>1</v></c></row><row r="5"/>')
_K2614_B = '<row r="2"><c r="C2" t="s"><v>2</v></c></row>'
# what the reader of 5b771fa370 (before the streaming reader) gave for this workbook, written here once (measured on 23 Dec 2026)
_K2614_OLD = [('A', [(1, [('Head', False), ('Inline', False), ('', False), ('42', False), ('3.25', False)]),
                     (3, [('True', False), ('formula text', False), ('#N/A', False), ('2023-03-15 00:00:00', False), ('2023-03-15 12:00:00', False)]),
                     (4, [('', True), ('Kept ', True), ('', False), ('', False), ('', False)]), (5, [('', False)] * 5)]),
              ('B', [(2, [('', False), ('', False), ('x & y', False)])])]


@case('K2614', 'Route engine, the .xlsx reader reads in a stream and only the sheets it is asked for (third security audit, n° 4, the RAD framing of the '
      'ergonomist): an invented workbook (shared and inline strings, numbers, a boolean, a formula text, an error, two date formats, a struck style, a '
      'struck run, an empty row, a row gap) gives exactly what the reader before it gave; sheets(path, only=…) reads the named sheets alone — another '
      'sheet is never decompressed nor counted (a DOCTYPE or a sheet over the budget there changes nothing); import_books.read_book reads the sheets '
      'rad_book and fra_book use (Cover, the annexes; COVER, FRA Points)', 'K', static=True,
      tags=('route-core',), rule='Third audit of the security session, 23 Dec 2026, n° 4; the ergonomist\'s RAD framing: a streaming reader, one budget, '
      'a sheet filter, the API and its results unchanged for the existing callers')
def k2614(c):
    import tempfile
    _engine()
    _regen_path()
    import route_fixture as RF
    from route_engine import import_books as I, xlsx
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        base = [('A', _K2614_A), ('B', _K2614_B)]
        plain = _xlsx_raw(os.path.join(td, 'plain.xlsx'), base, shared=_K2614_SHARED, extra={'xl/styles.xml': _K2614_STYLES})
        c.eq(xlsx.sheets(plain), _K2614_OLD, 'the streaming reader gives what the reader before it gave, cell for cell', what='same')
        junk = _xlsx_raw(os.path.join(td, 'junk.xlsx'), base + [('Junk', '<row r="1"><c r="A1"><v>1</v></c></row>'), ('Big', _far_rows(20_000))], shared=_K2614_SHARED,
                         extra={'xl/styles.xml': _K2614_STYLES, 'xl/worksheets/sheet3.xml': b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "a">]><worksheet/>'})
        got = {'all': _xlsx_try(xlsx, junk)[:2]}
        try:
            got['only'] = xlsx.sheets(junk, only={'A', 'B'}) == _K2614_OLD
            got['names'] = xlsx.sheet_names(junk)
        except (TypeError, AttributeError, ValueError) as e:
            got['only'] = got['names'] = type(e).__name__
        rad, rad_junk = os.path.join(td, 'RAD_2611_v1_0.xlsx'), os.path.join(td, 'RAD_2612_v1_0.xlsx')
        sheets = RF.rad_sheets(True)
        RF.write_xlsx(rad, sheets)
        RF.write_xlsx(rad_junk, sheets + [('Notes', [['x'] * 200] * 20_000)])      # a sheet the book does not keep, over the cell budget once read
        strip = lambda kb: (kb[0], {k: v for k, v in kb[1].items() if k not in ('file', 'sha256')})
        try:
            got['rad'] = strip(I.read_book(rad_junk)) == strip(I.read_book(rad))
        except ValueError as e:
            got['rad'] = ('refused', getattr(e, 'code', None))
        got['used'] = (sorted(getattr(I, 'used_sheets', lambda k, n: set())('rad', ['Cover', 'Annex 1', 'Notes'])),
                       sorted(getattr(I, 'used_sheets', lambda k, n: set())('fra', ['COVER', 'FRA Points', 'Column Explanation'])))
    c.eq(got, {'all': ('refused', 'refused'), 'only': True, 'names': ['A', 'B', 'Junk', 'Big'], 'rad': True,
               'used': (['Annex 1', 'Cover'], ['COVER', 'FRA Points'])},
         'the whole workbook is refused (its DOCTYPE), the two sheets asked for are read as before, their parts alone decompressed; the names of the sheets '
         'are read without any sheet; a RAD workbook with a sheet the book does not keep gives the same entry (that sheet never read)', what='only')


@case('K2615', 'Job route/import-rad, the reading of each workbook of Downloads (BUGS\' accord of 23 Dec 2026, around regen/route.py _scan and '
      'read_book): every read error, of any kind, is ONE `failed` entry with a closed code (unreadable, too-large, invalid, refused) and the name of '
      'the workbook — never the text of the exception, a part name or a cell text (that detail goes to the console); no exception escapes the loop and '
      'the following workbooks are still read; a valid workbook is listed as before; the workbook read is the bounded child\'s (read_book_bounded) and '
      'the files of Downloads stay on disk, their bytes intact', 'K', static=True,
      tags=('route-core', 'launcher'), rule='Third audit of the security session, 23 Dec 2026, n° 4 (regen/route.py:362 caught ValueError, OSError and '
      'KeyError only and put clean_error(str(e)) in `failed`); the written accord of BUGS: one `except Exception`, MemoryError apart (too-large), '
      'closed codes, the raw text to the console, red cases first through the real route.py')
def k2615(c):
    import hashlib
    import json
    import tempfile
    import zipfile
    from xml.etree import ElementTree as ET
    _regen_path()
    import regen_jobs as RJ
    if ('route', 'import-rad') not in RJ.REGISTRY:
        RJ.load_verbs()
    import route_fixture as RF
    from route_engine import import_books as I
    secret = 'SECRET-CELL-9 xl/worksheets/sheet1.xml'
    raised = {'RAD_2601_v1_0.xlsx': IndexError(secret), 'RAD_2602_v1_0.xlsx': TypeError(secret), 'RAD_2603_v1_0.xlsx': MemoryError(),
              'RAD_2604_v1_0.xlsx': ValueError(secret), 'RAD_2605_v1_0.xlsx': zipfile.BadZipFile(secret), 'RAD_2606_v1_0.xlsx': ET.ParseError(secret)}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = os.path.join(td, 'dl'), os.path.join(td, 'data')
        os.makedirs(dl)
        os.makedirs(data)
        for name in raised:
            RF.write_xlsx(os.path.join(dl, name), RF.rad_sheets())
        with open(os.path.join(dl, 'RAD_2607_v1_0.xlsx'), 'wb') as f:
            f.write(b'PK\x03\x04' + secret.encode())                           # not a zip: through the real bounded child
        _xlsx_raw(os.path.join(dl, 'RAD_2608_v1_0.xlsx'), [('Cover', f'<row r="1"><c r="A1"><v>{secret}</c></row>'), ('Annex 1', '')])     # malformed XML: the real child
        RF.write_xlsx(os.path.join(dl, 'RAD_2611_v1_0.xlsx'), RF.rad_sheets())
        RF.write_xlsx(os.path.join(dl, 'eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx'), RF.fra_sheets())

        def sha(p):
            with open(p, 'rb') as f:
                return hashlib.sha256(f.read()).hexdigest()
        before = {n: sha(os.path.join(dl, n)) for n in os.listdir(dl)}
        real = {k: getattr(I, k, None) for k in ('read_book', 'read_book_bounded')}

        def patched(which):
            def read(path, *a, **k):
                e = raised.get(os.path.basename(path))
                if e is not None:
                    raise e
                return real[which](path, *a, **k)
            return read
        details = []
        job = RJ.Job('route', 'import-rad', {}, author='TST')
        job.detail = details.append
        ctx = {'data': data, 'secrets': td, 'downloads': lambda: [dl]}
        verb, check = RJ.REGISTRY[('route', 'import-rad')]
        try:
            for k in real:
                setattr(I, k, patched(k))
            try:
                plan = verb(job, check({}), ctx)
            except BaseException as e:  # noqa: BLE001 — the case says which exception escaped the loop
                plan = {'raised': type(e).__name__}
        finally:
            for k, v in real.items():
                setattr(I, k, v)
        after = {n: sha(os.path.join(dl, n)) for n in os.listdir(dl)}
    failed = {f['name']: f['error'] for f in plan.get('failed', [])} if 'raised' not in plan else plan
    c.eq(failed, {'RAD_2601_v1_0.xlsx': 'invalid', 'RAD_2602_v1_0.xlsx': 'invalid', 'RAD_2603_v1_0.xlsx': 'too-large', 'RAD_2604_v1_0.xlsx': 'invalid',
                  'RAD_2605_v1_0.xlsx': 'invalid', 'RAD_2606_v1_0.xlsx': 'invalid', 'RAD_2607_v1_0.xlsx': 'invalid', 'RAD_2608_v1_0.xlsx': 'invalid'},
         'every read error (IndexError, TypeError, MemoryError, ValueError, BadZipFile, ParseError; a file that is not a zip and a malformed XML through '
         'the real child) is one `failed` entry with its closed code; no exception escapes the loop', what='failed')
    c.eq(([(f['name'], f['kind'], f['cycle']) for f in plan['files']], all(set(f) <= {'name', 'error'} for f in plan['failed'])),
         ([('RAD_2611_v1_0.xlsx', 'rad', '2026-10-29'), ('eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx', 'fra', '2026-10-29')], True),
         'the workbooks after the failed ones are still read and listed as before; a `failed` entry carries the name and the code only', what='files')
    c.eq(('SECRET' in json.dumps(plan), any('SECRET' in str(d) for d in details), after == before),
         (False, True, True), 'the text of the exceptions is not in the answer, it is in the detail for the console; every file of Downloads is still there, '
         'its bytes intact', what='kept')


@case('K2616', 'Route engine, the .xlsx reader bounds the memory of ONE open element (third security audit, n° 4, review of Sécurisation): the '
      'elements built since the last one freed are counted at each opening and the workbook is refused (too-large) beyond MAX_HELD, the depth beyond '
      'MAX_DEPTH, the elements of a small part (styles, workbook) beyond MAX_TREE — a row of 200,000 cells, a shared string of 50,000 runs side by side '
      'or 50,000 deep, a style sheet of 200,000 elements are refused with a small peak of memory (tracemalloc), and a workbook of the real shape still '
      'reads the same', 'K', static=True,
      tags=('route-core',), rule='Sécurisation, review of ae87fd462b (23 Dec 2026): « the memory of ONE open element is not bounded: cells are counted '
      'only when the row closes »; a row holds at most ~200 cells, a string a few dozen runs')
def k2616(c):
    import tempfile
    import tracemalloc
    _engine()
    _regen_path()
    from route_engine import xlsx
    head = '<row r="1"><c r="A1" t="inlineStr"><is><t>x</t></is></c></row>'
    got = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        books = {
            'wide row': _xlsx_raw(os.path.join(td, 'row.xlsx'), [('S', '<row r="1">' + '<c r="A1"/>' * 200_000 + '</row>')]),
            'side runs': _xlsx_raw(os.path.join(td, 'side.xlsx'), [('S', head)], shared='<si>' + '<r><t>a</t></r>' * 50_000 + '</si>'),
            'deep runs': _xlsx_raw(os.path.join(td, 'deep.xlsx'), [('S', head)], shared='<si>' + '<r>' * 50_000 + '</r>' * 50_000 + '</si>'),
            'styles': _xlsx_raw(os.path.join(td, 'styles.xlsx'), [('S', head)], extra={'xl/styles.xml': '<?xml version="1.0"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><cellXfs>'
                                                                                       + '<xf numFmtId="0" fontId="0"/>' * 200_000 + '</cellXfs></styleSheet>'}),
        }
        for what, path in books.items():
            tracemalloc.start()
            try:
                told = _xlsx_try(xlsx, path)[:2]
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            got[what] = (told, peak < 20 * 1024 * 1024)
        plain = _xlsx_raw(os.path.join(td, 'plain.xlsx'), [('A', _K2614_A), ('B', _K2614_B)], shared=_K2614_SHARED, extra={'xl/styles.xml': _K2614_STYLES})
        got['real shape'] = xlsx.sheets(plain) == _K2614_OLD
    c.eq(got, {'wide row': (('refused', 'too-large'), True), 'side runs': (('refused', 'too-large'), True), 'deep runs': (('refused', 'too-large'), True),
               'styles': (('refused', 'too-large'), True), 'real shape': True},
         'one open element that holds too many children, too deep a nesting, a small part with too many elements: refused (too-large) with a peak of memory '
         'under 20 MB; a workbook of the real shape reads as before', what='open element')
    c.eq((getattr(xlsx, 'MAX_HELD', None), getattr(xlsx, 'MAX_DEPTH', None), getattr(xlsx, 'MAX_TREE', None)), (10_000, 64, 20_000), 'the bounds of the elements held', what='bounds')


@case('K2617', 'Route engine, ONE workbook reader for every module: xlsx.sheets_of_zip(zf, only) reads a zipfile already open (an archive read in memory, '
      'io.BytesIO) under the same budgets, bounds and closed codes and gives the rows sheets() gives for the same file; a bomb and a DOCTYPE are refused the '
      'same way through both; sheets() opens the file and goes through sheets_of_zip (its code and its call); something that is not an open zip is invalid; '
      'every part is streamed through _chunks (no `.read(` of a whole part anywhere else in xlsx.py)', 'K', static=True,
      tags=('route-core',), rule='Optimisation, 23 Dec 2026: a module of another session called the private functions of the old reader (_parse, _shared, '
      '_styles) and copied its reading of the cells; the suite keeps one reader, with one public entry for an open zip; Sécurisation: the bytes of a part '
      'read from an in-memory zip are counted by the same _chunks')
def k2617(c):
    import inspect
    import io
    import tempfile
    import zipfile
    _engine()
    from route_engine import xlsx
    entry = getattr(xlsx, 'sheets_of_zip', None)

    def both(path, only=None):
        out = []
        for read in (lambda: xlsx.sheets(path, only=only), lambda: entry(zipfile.ZipFile(io.BytesIO(open(path, 'rb').read())), only=only)):
            try:
                out.append(('read', read()))
            except xlsx.XlsxError as e:
                out.append(('refused', e.code))
            except Exception as e:  # noqa: BLE001 — the case says which exception escaped
                out.append(('raised', type(e).__name__))
        return out
    got = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        plain = _xlsx_raw(os.path.join(td, 'plain.xlsx'), [('A', _K2614_A), ('B', _K2614_B)], shared=_K2614_SHARED, extra={'xl/styles.xml': _K2614_STYLES})
        bomb = _xlsx_raw(os.path.join(td, 'bomb.xlsx'), [('Annex 2B', _far_rows(20_000))])
        doctype = _xlsx_raw(os.path.join(td, 'doctype.xlsx'), [('S', '')], extra={'xl/sharedStrings.xml': b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "a">]><sst/>'})
        a, b = both(plain)
        got['same rows'] = (a == b, a == ('read', _K2614_OLD))
        a, b = both(plain, only={'B'})
        got['only'] = (a == b, a[1] if a[0] == 'read' else a)
        got['bomb'] = both(bomb)
        got['doctype'] = both(doctype)
        try:
            entry(None)
            got['not a zip'] = 'read'
        except xlsx.XlsxError as e:
            got['not a zip'] = e.code
        except Exception as e:  # noqa: BLE001
            got['not a zip'] = type(e).__name__
        calls = []
        if entry is not None:
            xlsx.sheets_of_zip = lambda zf, only=None: (calls.append(only), entry(zf, only=only))[1]
        try:
            xlsx.sheets(plain)
        finally:
            if entry is not None:
                xlsx.sheets_of_zip = entry
        got['through'] = (len(calls), 'sheets_of_zip(' in inspect.getsource(xlsx.sheets))
    source, chunks = inspect.getsource(xlsx), inspect.getsource(xlsx._chunks)
    got['streamed'] = (source.count('.read('), chunks.count('.read('), 'zf.open(' in chunks)
    c.eq(got, {'same rows': (True, True), 'only': (True, [_K2614_OLD[1]]), 'bomb': [('refused', 'too-large')] * 2, 'doctype': [('refused', 'refused')] * 2,
               'not a zip': 'invalid', 'through': (1, True), 'streamed': (1, 1, True)},
         'the open-zip entry gives the rows of sheets() (all the sheets, or those asked for), refuses a bomb and a DOCTYPE with the same codes, says invalid for '
         'what is not an open zip; sheets() reads through it; the one `.read(` of the module is the bounded read of _chunks, on zf.open', what='one reader')


@case('K2687', 'Route engine, the workbook reader opens the file through zip_guard.open_zip, as every zip we did not write: sheets() and sheet_names() call it '
      'once and build no zipfile.ZipFile of their own; the number of entries is read first in the end record of the zip, and a workbook of more than '
      'MAX_MEMBERS entries is refused too-large WITHOUT open_zip being called (the central directory is never built); one of exactly MAX_MEMBERS entries is '
      'read; a refusal of zip_guard itself comes out as a closed code', 'K', static=True, tags=('route-core',),
      rule='Relay, 23 Dec 2026, the ergonomist said yes: every third-party file is an untrusted input; the workbook given by the user opens through '
      'zip_guard.open_zip (Sécurisation)')
def k2687(c):
    import inspect
    import tempfile
    import zipfile
    _engine()
    from route_engine import xlsx
    import zip_guard
    limit = getattr(xlsx, 'MAX_MEMBERS', 4_096)
    real, calls, got = zip_guard.open_zip, [], {}

    def spy(path):
        calls.append(os.path.basename(path))
        return real(path)

    def padded(path, n):
        """The plain workbook of K2614 with tiny parts added until the zip holds `n` entries."""
        _xlsx_raw(path, [('A', _K2614_A), ('B', _K2614_B)], shared=_K2614_SHARED, extra={'xl/styles.xml': _K2614_STYLES})
        with zipfile.ZipFile(path, 'a') as z:
            for i in range(n - len(z.namelist())):
                z.writestr(f'customXml/item{i}.xml', b'')
        return path

    def outcome(read):
        try:
            return ('read', read())
        except xlsx.XlsxError as e:
            return ('refused', e.code)
        except Exception as e:  # noqa: BLE001 — the case says which exception escaped
            return ('raised', type(e).__name__)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        plain = _xlsx_raw(os.path.join(td, 'plain.xlsx'), [('A', _K2614_A), ('B', _K2614_B)], shared=_K2614_SHARED, extra={'xl/styles.xml': _K2614_STYLES})
        full = padded(os.path.join(td, 'full.xlsx'), limit)
        over = padded(os.path.join(td, 'over.xlsx'), limit + 1)
        zip_guard.open_zip = spy
        try:
            got['plain'] = (outcome(lambda: xlsx.sheets(plain)) == ('read', _K2614_OLD), outcome(lambda: xlsx.sheet_names(plain)), calls[:])
            del calls[:]
            got['exactly the limit'] = (outcome(lambda: xlsx.sheets(full)) == ('read', _K2614_OLD), calls[:])
            del calls[:]
            got['over the limit'] = (outcome(lambda: xlsx.sheets(over)), outcome(lambda: xlsx.sheet_names(over)), calls[:])
            del calls[:]
            ceiling = zip_guard.MAX_MEMBERS
            zip_guard.MAX_MEMBERS = 3          # the guard's own ceiling, lowered for this read only: its refusal must come out closed
            try:
                got['guard refuses'] = (outcome(lambda: xlsx.sheets(plain)), calls[:])
            finally:
                zip_guard.MAX_MEMBERS = ceiling
        finally:
            zip_guard.open_zip = real
    got['no ZipFile of its own'] = 'zipfile.ZipFile(' in inspect.getsource(xlsx._opened)
    c.eq(got, {'plain': (True, ('read', ['A', 'B']), ['plain.xlsx', 'plain.xlsx']), 'exactly the limit': (True, ['full.xlsx']),
               'over the limit': (('refused', 'too-large'), ('refused', 'too-large'), []), 'guard refuses': (('refused', 'invalid'), ['plain.xlsx']),
               'no ZipFile of its own': False},
         'the workbook opens through zip_guard.open_zip; too many entries are refused from the end record, before the directory is built', what='zip guard')


@case('K2688', 'Route engine, the files of the zones are read AHEAD by a group of threads (nav_data.zones): the Nav built with the read-ahead holds '
      'exactly what the Nav built without it holds (two zones, a modern dataset that is empty and falls back to an older cycle, a legacy snapshot, a '
      'cycle after the day); every file the build reads comes from the group, none is opened again; a file the group could not read is read in its '
      'turn as before, and so is every file past the byte budget; nothing is held once a zone is passed; the names of a cycle folder are listed once '
      '(no exists() per dataset)', 'K', static=True, tags=('route-core',),
      rule='Optimisation, 24 Dec 2026: the first route of the day read about 700 small files of sia/base one after the other, 3 to 5 s when the system '
      'no longer had them in cache, against a few tenths of a second for eight threads; the choice of the datasets must not change')
def k2688(c):
    import datetime as dt
    import hashlib
    import inspect
    import json
    import tempfile
    import threading
    engine, _rc = _engine()
    _regen_path()
    import route_fixture as RF
    from route_engine import nav_data
    zones = getattr(nav_data, 'zones', None)
    day = dt.date(2026, 11, 10)

    def write(path, doc):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(doc, f)

    def digest(nav):
        parts = {k: getattr(nav, k) for k in ('nodes', 'ids', 'ads', 'ad_zone', 'edges', 'cycles', 'vrp_keys', 'navaid_keys', 'fir_keys')}
        return hashlib.sha1(json.dumps(parts, sort_keys=True, default=lambda o: sorted(o) if isinstance(o, set) else repr(o)).encode()).hexdigest()

    def build(workers=None, budget=None, fail=None, grown=None):
        """(digest, {how a file was read: count}, zones still holding bytes) of a Nav built with these settings."""
        how, held = {'group': 0, 'plain': 0, 'group thread': 0}, []
        saved = (getattr(nav_data, 'PREFETCH_WORKERS', None), getattr(nav_data, 'PREFETCH_MAX', None), getattr(nav_data, '_bytes', None), nav_data.load, zones)
        if workers is not None:
            nav_data.PREFETCH_WORKERS = workers
        if budget is not None:
            nav_data.PREFETCH_MAX = budget

        def bytes_(path, *size):
            if fail and path.name == fail:
                raise OSError('refused for the case')
            how['group thread'] += threading.current_thread().name.startswith('nav-prefetch')
            if grown and path.name == grown and size:
                size = (size[0] - 1,)          # the file is one byte longer than the size its listing gave (it grew in between)
            return saved[2](path, *size)

        def load(path, raw=None):
            how['plain' if raw is None else 'group'] += 1
            return saved[3](path) if raw is None else saved[3](path, raw)

        def walk(*a, **k):
            for z in saved[4](*a, **k):
                held.append(z)
                yield z
        if saved[2] is not None:
            nav_data._bytes = bytes_
        nav_data.load = load
        if zones is not None:
            nav_data.zones = walk
        try:
            nav = engine.Nav(ROOT, day)
        finally:
            nav_data.load = saved[3]
            if saved[0] is not None:
                nav_data.PREFETCH_WORKERS = saved[0]
            if saved[1] is not None:
                nav_data.PREFETCH_MAX = saved[1]
            if saved[2] is not None:
                nav_data._bytes = saved[2]
            if zones is not None:
                nav_data.zones = saved[4]
        return digest(nav), how, sum(1 for z in held if getattr(z, 'raw', None))
    got = {}
    keep = engine.DATA_DIR
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        RF.make_base(data)
        yy = os.path.join(data, 'sia', 'base', 'yy')
        write(os.path.join(yy, '2026-10-01', 'points.json'), {'cycle': '2026-10-01', 'data': [{'id': 'OLDPT', 'type': 'ICAO', 'lat': 47.0, 'lon': 1.0}]})
        write(os.path.join(yy, '2026-10-29', 'points.json'), {'cycle': '2026-10-29', 'data': []})
        write(os.path.join(yy, '2026-10-29', 'navaids.json'), {'cycle': '2026-10-29', 'data': [{'id': 'NAV', 'type': 'VOR', 'lat': 46.5, 'lon': 1.5}]})
        write(os.path.join(yy, '2026-12-24', 'points.json'), {'cycle': '2026-12-24', 'data': [{'id': 'LATER', 'type': 'ICAO', 'lat': 46.0, 'lon': 2.0}]})
        write(os.path.join(yy, '2026-10-29.json'), {'cycle': '2026-10-29', 'aero': {'vrp': [{'id': 'VRPX', 'lat': 46.2, 'lon': 1.2}]}})
        engine.DATA_DIR = data
        try:
            plain = build(workers=0)
            ahead = build()
            past = build(budget=0)
            failed = build(fail='navaids.json')
            grew = build(grown='navaids.json')
            largest = max(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(os.path.join(data, 'sia', 'base')) for f in fs)
            window = build(budget=largest)          # a window that holds one file at a time: it slides zone after zone
        finally:
            engine.DATA_DIR = keep
    got['fixture read'] = (plain[1]['plain'] > 0, plain[1]['group'], plain[2])
    got['same Nav'] = [x[0] == plain[0] for x in (ahead, past, failed, grew, window)]
    got['window'] = (window[1]['group'] > 1, window[1]['group'] + window[1]['plain'] == plain[1]['plain'], window[2])
    got['ahead'] = (ahead[1]['plain'], ahead[1]['group'] == plain[1]['plain'], ahead[1]['group thread'] >= ahead[1]['group'], ahead[2])
    got['past the budget'] = (past[1]['group'], past[1]['plain'] == plain[1]['plain'])
    got['group failed'] = (failed[1]['plain'], failed[1]['group'] == plain[1]['plain'] - 2)
    got['grew after the listing'] = (grew[1]['plain'], grew[1]['group'] == plain[1]['plain'] - 2)
    got['listed once'] = '.exists()' in inspect.getsource(nav_data.Zone.dataset)
    got['engine reads ahead'] = 'nav_data.zones(' in inspect.getsource(engine.Nav.__init__)
    c.eq(got, {'fixture read': (True, 0, 0), 'same Nav': [True, True, True, True, True], 'grew after the listing': (2, True), 'window': (True, True, 0), 'ahead': (0, True, True, 0), 'past the budget': (0, True),
               'group failed': (2, True), 'listed once': False, 'engine reads ahead': True},
         'the read-ahead changes nothing the Nav holds; it reads every file the build uses, off the thread of the build; a failed or over-budget read is '
         'read in its turn; no bytes are held after a zone', what='read ahead')


# ---- the integrity check of the first load (K2650-K2653, Sécurisation 23 Dec 2026): a copy hashed then loaded, a bounded child first, a local record
def _integrity(rust_core, td, **patch):
    """rust_core pointed at a throw-away folder: the module CHEMIN, the data folder (the local record), the choice; restored by the caller with _restore."""
    from pathlib import Path
    saved = dict(state=dict(rust_core._state), **{k: getattr(rust_core, k) for k in ('CHEMIN', 'CHOICE', 'DATA', 'CHILD', 'package_expected', '_journal', *patch)})
    rust_core.CHEMIN = Path(td) / 'release' / rust_core.FILE
    rust_core.CHEMIN.parent.mkdir(exist_ok=True)
    rust_core.CHOICE, rust_core.DATA = Path(td) / 'engine-choice', str(Path(td) / 'data')
    for k, v in patch.items():
        setattr(rust_core, k, v)
    return saved


def _restore(rust_core, saved):
    state = saved.pop('state')
    for k, v in saved.items():
        setattr(rust_core, k, v)
    rust_core._state.clear()
    rust_core._state.update(state)


def _record(rust_core, data, **over):
    """The local record of a module whose bytes are `data`, written where rust_core reads it (fields replaced by `over`)."""
    import hashlib
    import json
    rec = dict(source='local', provenance='poste', sha256=hashlib.sha256(data).hexdigest(), sources_sha256=rust_core.sources_digest(), rustc='rustc essai',
               cargo='cargo essai', date='2026-12-23T00:00:00Z')
    rec.update(over)
    path = rust_core.local_record()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({k: v for k, v in rec.items() if v is not None}), encoding='utf-8')
    return path


def _first(rust_core, lines):
    """active() from scratch: (module or None, cause, source), the journal lines kept in `lines`."""
    rust_core._state.update(module=False, engine='python', cause=None, when=None, source=None, provenance=None)
    rust_core._journal = lines.append
    module = rust_core.active()
    return module, rust_core._state['cause'], rust_core._state['source']


def _fixture_child(td):
    """A child that loads the throw-away « module » as Python source (a stand-in for a compiled module: it can raise, or end the process), then does
    what the real child does (route_engine/rust_core_child.main)."""
    from pathlib import Path
    path = Path(td) / 'fixture_child.py'
    path.write_text('\n'.join([
        'import importlib.machinery, importlib.util, sys',
        'sys.dont_write_bytecode = True',
        f'sys.path.insert(0, {str(ROOT / "tools")!r})',
        'from route_engine import rust_core_child',
        'def load(path):',
        '    loader = importlib.machinery.SourceFileLoader("route_core_native", path)',
        '    spec = importlib.util.spec_from_file_location("route_core_native", path, loader=loader)',
        '    module = importlib.util.module_from_spec(spec)',
        '    loader.exec_module(module)',
        '    return module',
        'sys.exit(rust_core_child.main(sys.argv[1:], load))', '']), encoding='utf-8')
    return path


@case('K2650', 'Route engine, the integrity check of the compiled module (rust_core.active, 23 Dec 2026): the module is loaded only when its bytes have the '
      'SHA-256 of the local record of this workstation (data/local/route_core/expected.json, found through data_root) and its sources the SHA-256 of the '
      'record — no module: « absent »; no record and no package manifest: « unrecorded » (a module the launcher does not know as shipped is one of this '
      'workstation, built by hand: the ergonomist, 23 Dec 2026, K2683); a malformed record (a key missing or added, a wrong type, a digest that is not 64 hex digits, another provenance, too big): « hash »; '
      'one byte changed: « hash »; a link instead of a file: « hash »; other sources: « sources »; each time Python serves and the journal says why',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (23 Dec 2026), conditions A (2) and (3), and the settled point of the local record: data/local/route_core/expected.json through '
           'data_root, bounded, refused when a key is missing or a type is wrong; « hash » the one more closed code, shown in the diagnostic, never silent')
def k2650(c):
    import tempfile
    engine, rust_core = _engine()
    c.eq(rust_core.CAUSES, ('absent', 'sources', 'error', 'timeout', 'chosen', 'hash', 'unrecorded', 'shipped'), 'eight closed codes: « hash », « unrecorded » and « shipped » added for the integrity check', what='codes')
    body = b'not a library, never loaded: the check refuses it first'
    results, lines = {}, []
    with tempfile.TemporaryDirectory() as td:
        saved = _integrity(rust_core, td)
        try:
            results['absent'] = _first(rust_core, lines)
            rust_core.CHEMIN.write_bytes(body)
            results['no record'] = _first(rust_core, lines)
            for name, over in (('key missing', dict(cargo=None)), ('key added', dict(extra='x')), ('wrong type', dict(rustc=3)),
                               ('short digest', dict(sha256='ab' * 16)), ('upper digest', dict(sha256='AB' * 32)), ('provenance', dict(provenance='ferme')),
                               ('source', dict(source='package')), ('too big', dict(date='x' * 5000))):
                _record(rust_core, body, **over)
                results[name] = _first(rust_core, lines)
            rust_core.local_record().write_bytes(b'{"source": "local", NaN')
            results['not json'] = _first(rust_core, lines)
            _record(rust_core, body[:-1] + b'?')      # the record of the module before one byte changed
            results['one byte'] = _first(rust_core, lines)
            state = rust_core.status()
            line = rust_core.console_line()
            _record(rust_core, body, sources_sha256='0' * 64)
            results['sources'] = _first(rust_core, lines)
            _record(rust_core, body)
            real = rust_core.CHEMIN.with_name('real.bin')
            real.write_bytes(body)
            rust_core.CHEMIN.unlink()
            try:
                os.symlink(real, rust_core.CHEMIN)
                results['link'] = _first(rust_core, lines)
            except (OSError, NotImplementedError):      # no right to make a link on this workstation: the rule is read on the code instead
                lines.append('module compilé écarté (no link here)')
                results['link'] = (None, 'hash', 'local') if 'stat.S_ISREG(st.st_mode)' in (ROOT / 'tools' / 'route_engine' / 'rust_core.py').read_text(encoding='utf-8') else 'no lstat'
        finally:
            _restore(rust_core, saved)
    want = {'absent': (None, 'absent', None), 'no record': (None, 'unrecorded', 'local'), 'not json': (None, 'hash', 'local'), 'one byte': (None, 'hash', 'local'),
            'sources': (None, 'sources', 'local'), 'link': (None, 'hash', 'local')}
    want.update({k: (None, 'hash', 'local') for k in ('key missing', 'key added', 'wrong type', 'short digest', 'upper digest', 'provenance', 'source', 'too big')})
    c.eq(results, want, 'only a regular file with the digests of a well-formed record of this workstation goes on; the module is never loaded otherwise', what='refusals')
    c.eq((state['source'], state['provenance'], state['ready'], state['cause']), ('local', 'poste', False, 'hash'), 'status() says the source tried, the provenance of its record, the closed code', what='status')
    c.eq(line, rust_core.line('hash'), 'the console line of a refused module of this workstation: « n’est pas reconnu », the script to rebuild it', what='line')
    c.eq(len(lines), len(results) - 1, 'every refusal writes ONE line to the journal (« absent » is the ordinary case, no line)', what='journal')
    c.ok(all(line.startswith('module compilé écarté') for line in lines), lines[:2], 'the journal says « module compilé écarté »', what='journal words')


@case('K2651', 'Route engine, the first load in a bounded child (rust_core.trial, rust_core_child.py through pdf_guard): a module that raises when loaded, '
      'that ends the process, that carries other sources or that answers differently from Python is refused — the child stops, the launcher stays alive, '
      'the closed code is « error » (or « sources »), and the alternate routes are Python\'s; the copy is made in a folder of its own, the module itself '
      'is never opened twice', 'K', static=True, tags=('route-core',),
      rule='Sécurisation (23 Dec 2026), condition A (5): the first load in a bounded subprocess like tools/pdf_guard.py, a fixed vector compared with '
           'Python; an abort or a segfault kills the subprocess, not the launcher; once per process, inside active()')
def k2651(c):
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    python = _run(engine, rust_core, None)
    fakes = {
        'raises': 'raise RuntimeError("panne au chargement")\n',
        'exits': 'import os\nos._exit(3)\n',
        'other sources': 'SOURCES = "0000000000000000"\n',
        'differs': ('from route_engine import rust_core\nSOURCES = rust_core.fingerprint()\n'
                    'class RGraph:\n    @staticmethod\n    def from_graph(*a, **k):\n        raise RuntimeError("panne simulée")\n'),
    }
    results, served, lines = {}, {}, []
    with tempfile.TemporaryDirectory() as td:
        saved = _integrity(rust_core, td, CHILD=_fixture_child(td))
        try:
            for name, text in fakes.items():
                data = text.encode('utf-8')
                rust_core.CHEMIN.write_bytes(data)
                _record(rust_core, data)
                results[name] = _first(rust_core, lines)
                nav = _nav(engine)      # what the pilot gets after the refusal: the module stays aside, Python answers
                paths = nav.alternate_routes('P00', 'P45', 350, 30, count=3)
                served[name] = ([[(a, b, e['route'], e['nm'], e.get('_cost')) for a, b, e in p] for p in paths], rust_core._state['engine'])
            left = sorted(p.name for p in Path(tempfile.gettempdir()).glob('sog-route-core-*') if (p / rust_core.FILE).exists() and (p / rust_core.FILE).read_bytes() in [t.encode() for t in fakes.values()])
        finally:
            _restore(rust_core, saved)
    c.eq(results, {'raises': (None, 'error', 'local'), 'exits': (None, 'error', 'local'), 'other sources': (None, 'sources', 'local'), 'differs': (None, 'error', 'local')},
         'each fake module is refused by the child, with its closed code', what='refused')
    c.eq(served, {k: (python[0], 'python') for k in fakes}, 'the launcher (this process) stays alive and the alternate routes are Python\'s', what='python serves')
    c.eq(left, [], 'the folder of a refused copy is removed', what='copies')
    text = (ROOT / 'tools' / 'route_engine' / 'rust_core.py').read_text(encoding='utf-8')
    static = {'one read of the module, hashed then written': "hashlib.sha256(data).hexdigest() != expected" in text and "with open(copy, 'xb') as f:\n            f.write(data)" in text,
              'a folder of its own': "tempfile.mkdtemp(prefix=PREFIX)" in text and "PREFIX = 'sog-route-core-'" in text,
              'the bounded child of pdf_guard': 'pdf_guard._run_child(' in text,
              'the copy is loaded, by its path': 'module = load(copy)' in text and 'load(CHEMIN)' not in text}
    c.eq([k for k, v in static.items() if not v], [], 'the module is read once, its copy checked then loaded, the first load in the bounded child', what='static')


@case('K2652', 'Route engine, the two paths of the expected digest never cross (rust_core._first_load, 23 Dec 2026): a shipped module (the package manifest, '
      'package_expected) is never judged on the local record — even a local record that would accept its bytes — and a module of this workstation is '
      'judged on the local record only; status() says the source (« package » or « local ») and the provenance of the record that served (« poste »)',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (23 Dec 2026): « two paths that never cross: a SHIPPED module never loads on the local record, and a local module never loads on '
           'the manifest »; the manifest reader comes with the build farm, until then package_expected() returns None and a shipped module is not loaded')
def k2652(c):
    import hashlib
    import tempfile
    engine, rust_core = _engine()
    body = b'a shipped module that the local record would accept'
    lines, results = [], {}
    c.eq(rust_core.package_expected(), None, 'no manifest reader yet: a shipped module has no expected digest', what='manifest reader')
    with tempfile.TemporaryDirectory() as td:
        manifest = dict(source='package', provenance='ferme', sha256='0' * 64, sources_sha256='0' * 64, rustc='r', cargo='c', date='d')
        saved = _integrity(rust_core, td, package_expected=lambda: dict(manifest))
        try:
            rust_core.CHEMIN.write_bytes(body)
            _record(rust_core, body)      # the local record accepts these bytes; the manifest does not
            results['package, local record right'] = _first(rust_core, lines)
            manifest['sources_sha256'] = rust_core.sources_digest()
            results['package, manifest digest wrong'] = _first(rust_core, lines)
            state = rust_core.status()
            line = rust_core.console_line()
            rust_core.package_expected = lambda: None
            _record(rust_core, b'the bytes of a module compiled here before')
            results['local record of another module'] = _first(rust_core, lines)
            rust_core.local_record().unlink()
            results['no manifest, no record'] = _first(rust_core, lines)
        finally:
            _restore(rust_core, saved)
    c.eq(results, {'package, local record right': (None, 'shipped', 'package'), 'package, manifest digest wrong': (None, 'shipped', 'package'),
                   'local record of another module': (None, 'hash', 'local'), 'no manifest, no record': (None, 'unrecorded', 'local')},
         'a shipped module is judged on its manifest alone (here its sources, then its digest, refuse it: « shipped »), a module of this workstation on its record alone', what='paths')
    c.eq((state['source'], state['provenance'], line), ('package', 'ferme', rust_core.line('shipped-archive')), 'a shipped module refused: source « package », the console says « livré n’est pas reconnu » (this checkout: the archive form, K3610)', what='shipped')
    c.eq(hashlib.sha256(body).hexdigest() != manifest['sha256'], True, 'the fixture: the manifest digest is not the one of the bytes', what='fixture')


@case('K2653', 'Route engine, the developers\' build of the Rust core (tools/route_core/compile_core.py, 23 Dec 2026): no Rust says the engine stays in Python '
      'first; cargo builds with --locked, the paths of the workstation rewritten (--remap-path-prefix: home, cargo, the suite) and the symbols stripped; the '
      'local record is written ONLY after a successful build AND an accepted first load in the child, through a temporary file and os.replace; with a module '
      'compiled on this workstation the whole check accepts it and the Rust core serves (source « local », provenance « poste »)',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (23 Dec 2026), condition B (paths remapped, strip) and the settled local record: written atomically after a successful build and a '
           'passed first-load check; the ergonomist: « Rust n’est pas installé sur ce poste : les calculs de route se feront en Python. »; compiler_coeur '
           'serves this workstation only')
def k2653(c):
    import contextlib
    import io
    import tempfile
    engine, rust_core = _engine()
    sys.path.insert(0, str(ROOT / 'tools' / 'route_core'))
    import compile_core as cc

    def run(**patch):
        saved = {k: getattr(cc, k) for k in patch if hasattr(cc, k)}
        for k, v in patch.items():
            setattr(cc, k, v)
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                code = cc.main(['--oui'])
        finally:
            for k, v in saved.items():
                setattr(cc, k, v)
        return code, out.getvalue()
    code, text = run(cargo=lambda: None)
    c.eq((code, text.splitlines()[0]), (1, 'Rust n’est pas installé sur ce poste : les calculs de route se feront en Python.'), 'no Rust: the first sentence says the engine stays in Python', what='no rust')
    env = cc.build_env('cargo')
    flags = env['CARGO_ENCODED_RUSTFLAGS'].split('\x1f')
    c.eq(([f.rsplit('=', 1)[1] for f in flags if f.startswith('--remap-path-prefix=')], '-Cstrip=symbols' in flags, env['PYO3_PYTHON'] == sys.executable),
         (['home', 'cargo', 'suite'], True, True), 'the paths of the workstation rewritten, from the widest to the narrowest, and the symbols stripped', what='flags')
    c.ok("[exe, 'build', '--release', '--locked']" in (ROOT / 'tools' / 'route_core' / 'compile_core.py').read_text(encoding='utf-8'), 'build command', 'cargo still builds the locked versions', what='locked')
    lines = []
    with tempfile.TemporaryDirectory() as td:
        saved = _integrity(rust_core, td)
        real = saved['CHEMIN']
        try:
            rust_core.CHEMIN.write_bytes(b'built, but its first load is refused')
            fake = dict(cargo=lambda: 'cargo', launcher_running=lambda: False, accepted=lambda digest, auto: True)
            with contextlib.ExitStack() as stack:
                stack.callback(setattr, cc.subprocess, 'call', cc.subprocess.call)
                cc.subprocess.call = lambda *a, **k: 0      # a build that succeeds, without cargo
                stack.callback(setattr, rust_core, 'trial', rust_core.trial)
                rust_core.trial = lambda path, digest: (None, ('error', 'refusé'))
                refused = run(**fake)
            c.eq((refused[0], rust_core.local_record().exists()), (1, False), 'a first load refused: no record is written, the engine stays in Python', what='no record')
            cc_version = cc.version_of
            cc.version_of = lambda exe: 'essai'
            try:
                rec = cc.write_record(rust_core, 'cargo', __import__('hashlib').sha256(rust_core.CHEMIN.read_bytes()).hexdigest())
            finally:
                cc.version_of = cc_version
            folder = rust_core.local_record().parent
            c.eq((sorted(p.name for p in folder.iterdir()), rust_core.read_record(rust_core.local_record()) == rec, rec['provenance'], rec['source']),
                 (['.gitignore', 'expected.json'], True, 'poste', 'local'), 'the record: written whole (no temporary file left), read back as written; the folder ignores itself (K2685)', what='record')
            if not real.is_file():
                return c.skip('no module compiled on this workstation: the accepted path is proved where one is (tools/route_core/compiler_coeur)')
            data = real.read_bytes()
            rust_core.CHEMIN.write_bytes(data)
            _record(rust_core, data)
            module, cause, source = _first(rust_core, lines)
            state = rust_core.status()
            served = _run(engine, rust_core, module) if module else None
            rust_core.CHEMIN.write_bytes(data[:4096] + bytes([data[4096] ^ 1]) + data[4097:])
            changed = _first(rust_core, lines)
        finally:
            _restore(rust_core, saved)
    c.eq((module is not None, cause, source, state['provenance']), (True, None, 'local', 'poste'), 'the module compiled here, with its record: loaded (its copy)', what='accepted')
    c.eq((served[:3], served[3]['engine']), (_run(engine, rust_core, None)[:3], 'rust'), 'the Rust core serves, with Python\'s answers', what='rust serves')
    c.eq(changed, (None, 'hash', 'local'), 'the same module with one byte changed: refused, « hash »', what='one byte')


@case('K2654', 'Route engine, the fingerprints of the sources read the TEXT (23 Dec 2026): git keeps core.rs, fra.rs and lib.rs in LF (text=auto) and a Windows '
      'checkout (core.autocrlf) writes CRLF; the FNV-1a fingerprint (py/build.rs, rust_core.fingerprint) and the SHA-256 of the sources (the local record) '
      'count each CR LF pair as LF, a lone CR staying — the same source in LF and in CRLF gives the same two fingerprints, the transcription of build.rs '
      'gives Python\'s, and a module built on a CRLF checkout carries the fingerprint rust_core computes', 'K', static=True, tags=('route-core',),
      rule='The build farm (23 Dec 2026, through the coordinator): a module built from the commit\'s bytes (LF) would be refused on a CRLF workstation '
           '(« sources ») although nothing changed; hash the text with line endings normalised, on both sides, build.rs kept dependency-free')
def k2654(c):
    import hashlib
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()

    def build_rs(blobs):      # the loop of tools/route_core/py/build.rs, transcribed: a CR followed by LF is skipped
        h = 0xcbf29ce484222325
        for data in blobs:
            for i, b in enumerate(data):
                if b == 13 and data[i + 1:i + 2] == b'\n':
                    continue
                h = ((h ^ b) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
        return f'{h:016x}'
    lf = [b'fn a() {\n    x\n}\n', b'// fra\n\n', b'lone\rCR\n, end']
    crlf = [t.replace(b'\n', b'\r\n') for t in lf]
    seen = {}
    with tempfile.TemporaryDirectory() as td:
        saved = rust_core.SOURCES
        try:
            for name, blobs in (('lf', lf), ('crlf', crlf), ('lone cr', [t.replace(b'\r', b'\n') for t in lf])):
                paths = tuple(Path(td) / f'{name}{i}.rs' for i in range(3))
                for p, data in zip(paths, blobs):
                    p.write_bytes(data)
                rust_core.SOURCES = paths
                seen[name] = (rust_core.fingerprint(), rust_core.sources_digest(), build_rs(blobs))
        finally:
            rust_core.SOURCES = saved
    c.eq(seen['lf'], seen['crlf'], 'the same source in LF and in CRLF: the same FNV-1a, the same SHA-256, the same build.rs', what='lf = crlf')
    c.eq((seen['lf'][0] == seen['lf'][2], seen['lone cr'][0] != seen['lf'][0]), (True, True), 'build.rs and rust_core give the same FNV-1a; a lone CR is not a line end', what='build.rs')
    c.eq(seen['lf'][1], hashlib.sha256(b''.join(t.replace(b'\r\n', b'\n') for t in lf)).hexdigest(), 'the SHA-256 is the one of the three texts end to end, in the order of build.rs (the farm\'s sources.sha256)', what='sha256')
    rs = (ROOT / 'tools' / 'route_core' / 'py' / 'build.rs').read_text(encoding='utf-8')
    c.ok("if b == b'\\r' && bytes.get(i + 1) == Some(&b'\\n') { continue; }" in rs and '[dependencies]' not in rs, 'build.rs', 'build.rs skips the CR of each CR LF pair, with no dependency', what='build.rs text')
    real = rust_core.CHEMIN
    if not real.is_file():
        return c.skip('no module compiled on this workstation: the module side is proved where one is')
    data = real.read_bytes()
    raw = [p.read_bytes() for p in rust_core.SOURCES]
    copy, refused = rust_core.trial(real, hashlib.sha256(data).hexdigest())      # the bounded child compares the module's SOURCES with rust_core.fingerprint()
    c.eq((refused, b'\r\n' in b''.join(raw) or 'lf checkout'), (None, True), 'the module built on this CRLF checkout: its SOURCES is the fingerprint of the text (the child accepts it)', what='module')


@case('K2655', 'Route engine, the line of the launcher\'s console at startup (launch.engine_line, 23 Dec 2026): ONE line, said once in its own thread, read '
      'from rust_core.status() only — the Rust core in service, Python for lack of a module (with the steps: the script of the system, relative '
      'to the suite, K2683; no path of a workstation), Python chosen, a shipped module not recognised, a module older than the suite, a module dropped, and a status that '
      'raises (« état non lu »: the startup never depends on it); no import that compiles or builds, no request', 'K', static=True, tags=('route-core',),
      rule='BUGS\'s accord (23 Dec 2026, launch.py): one console line through say(), read only rust_core.status(), try/except Exception, French, the command '
           'written as is, once per startup, the ceiling of I65 kept; the ergonomist\'s final words (23 Dec 2026)')
def k2655(c):
    import ast
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import launch as L
    from route_engine import rust_core
    W = {k: rust_core.line(k) for k in rust_core.LINES}      # the sentences of this system ({script}: K2683)

    def state(**k):
        return dict(dict(engine='python', ready=False, cause=None, when=None, built=True, source=None, provenance=None), **k)

    def boom():
        raise RuntimeError('status en panne')
    seen = {
        'rust': L.engine_line(lambda: state(ready=True, source='local', provenance='poste')),
        'rust after a computation': L.engine_line(lambda: state(engine='rust', ready=True, source='local')),
        'absent': L.engine_line(lambda: state(cause='absent', built=False)),
        'chosen': L.engine_line(lambda: state(cause='chosen')),
        'shipped hash': L.engine_line(lambda: state(cause='hash', source='package')),
        'shipped': L.engine_line(lambda: state(cause='shipped', source='package')),
        'local hash': L.engine_line(lambda: state(cause='hash', source='local', provenance='poste')),
        'unrecorded': L.engine_line(lambda: state(cause='unrecorded', source='local')),
        'shipped refused first load': L.engine_line(lambda: state(cause='error', source='package')),
        'local sources': L.engine_line(lambda: state(cause='sources', source='local', provenance='poste')),
        'local error': L.engine_line(lambda: state(cause='error', source='local', provenance='poste')),
        'timeout': L.engine_line(lambda: state(cause='timeout', source='local', provenance='poste')),
        'raises': L.engine_line(boom),
        'not a dict': L.engine_line(lambda: None),
    }
    saved = rust_core.console_line
    rust_core.console_line = lambda read=None: boom()
    try:
        seen['the line itself raises'] = L.engine_line()
    finally:
        rust_core.console_line = saved
    c.eq(seen, {'rust': W['rust'], 'rust after a computation': W['rust'], 'absent': W['absent'], 'chosen': W['chosen'], 'shipped hash': W['shipped-archive'],
                'shipped': W['shipped-archive'], 'local hash': W['hash'], 'unrecorded': W['unrecorded'],
                'shipped refused first load': W['shipped-archive'], 'local sources': W['sources'], 'local error': W['error'], 'timeout': W['error'],
                'raises': W['unread'], 'not a dict': W['unread'], 'the line itself raises': W['unread']}, 'each state its sentence; an error says only « état non lu »', what='lines')
    c.eq(W['absent'].count(rust_core.script_for()), 1, 'the steps name the command as is (the script of this system, K2683)', what='command')
    c.eq([k for k, v in W.items() if re.search(r'[A-Za-z]:[\\/]|Users|SynologyDrive', v) or not v.startswith('Moteur de route : ')], [], 'every sentence begins with « Moteur de route : », no path of a workstation', what='words')
    src = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    calls = [n for n in ast.walk(main) if isinstance(n, ast.Call) and getattr(n.func, 'id', None) == 'engine_line']
    threads = [n for n in ast.walk(main) if isinstance(n, ast.Call) and any(isinstance(k.value, ast.Constant) and k.value.value == 'route-engine-line' for k in n.keywords)]
    line_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'engine_line')
    reads = sorted({ast.unparse(n) for n in ast.walk(line_fn) if isinstance(n, ast.Attribute) and ast.unparse(n.value) == 'rust_core'})
    c.eq((len(calls), len(threads)), (1, 1), 'said once per startup, in its own thread (the first load never delays the startup)', what='once')
    c.eq(reads, ['rust_core.LINES', 'rust_core.console_line', 'rust_core.status'], 'the line reads rust_core.status() through console_line, and its words', what='reads')
    c.eq([w for w in ('compile_core', 'compiler_coeur', 'cargo') if w in src], [], 'the launcher starts no build', what='no build')


def _diag_fr(text, key, block=None):
    """The French sentence of the key `key` of frame/settings/diagnostic.js (in the object `block` when given), or None."""
    if block:
        m = re.search(block + r':\s*\{(.*?)\n    \}', text, re.S)
        text = m.group(1) if m else ''
    m = re.search(r'\b' + key + r":\s*\['((?:[^'\\]|\\.)*)'", text)
    return m.group(1) if m else None


@case('K2656', 'Route engine, one source for the words: each line of the launcher\'s console (rust_core.LINES) is « Moteur de route : » followed by the French '
      'sentence of the Diagnostic for the same cause (frame/settings/diagnostic.js: engRust, engNone, engChosen), then the remedy the ergonomist added; '
      'where the Diagnostic does not have the new sentence yet (a shipped module « hash », a module older than the suite, a module dropped) only the '
      'shared beginning (« Python ») is compared; the place it names, « Réglages › À propos, Diagnostic », is made of the words of the screens',
      'K', static=True, tags=('route-core',),
      rule='The coordinator (23 Dec 2026): the console line must not be a hand copy of the Diagnostic\'s sentences; Python cannot import the JS, so a static '
           'case reads diagnostic.js and is red when the two diverge')
def k2656(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import rust_core
    W, head = rust_core.LINES, 'Moteur de route : '
    diag = (ROOT / 'frame' / 'settings' / 'diagnostic.js').read_text(encoding='utf-8')
    app = (ROOT / 'frame' / 'app.js').read_text(encoding='utf-8')
    same = {'rust': _diag_fr(diag, 'engRust'), 'chosen': _diag_fr(diag, 'engChosen')}
    c.ok(all(same.values()) and _diag_fr(diag, 'engNone') and _diag_fr(diag, 'engPython'), same, 'the sentences of the Diagnostic are found', what='read')
    c.eq({k: W[k] for k in same}, {k: head + v for k, v in same.items()}, 'the Rust core and Python chosen: the Diagnostic\'s sentence itself', what='same')
    c.ok(W['absent'].startswith(head + _diag_fr(diag, 'engNone') + ' '), W['absent'], '« Moteur de route : » + engNone, then the remedy', what='absent')
    # waiting for Réglages (the new codes and the ergonomist's sentences of 23 Dec): only the beginning shared with engPython is compared; the
    # templates of LINES are compared, their {script} (the part that depends on the system, K2683) left out
    waiting = ('sources', 'error')
    shared = head + _diag_fr(diag, 'engPython').rstrip('.')
    c.eq([k for k in waiting if not W[k].startswith(shared + ' (')], [], 'the sentences the Diagnostic does not have yet begin as its Python sentence', what='waiting')
    c.eq([W['absent-offered'].startswith(head + _diag_fr(diag, 'engNone') + ' '), W['absent-none']], [True, head + _diag_fr(diag, 'engNone') + ' Les calculs de route sont plus lents.'],
         'no module, by the form (K3610): engNone then its remedy, or no remedy at all', what='absent by form')
    recognised = ('hash', 'unrecorded', 'shipped', 'shipped-archive')      # the integrity check: « Python. » then the sentence of the ergonomist
    c.eq([k for k in recognised if not W[k].startswith(head + _diag_fr(diag, 'engPython') + ' ')], [], 'the three refusals of the check begin with the Diagnostic\'s Python sentence itself', what='refusals')
    words = {'Réglages': "device: ['Réglages'" in app, 'À propos': "about: ['À propos'" in diag, 'Diagnostic': "diag: ['Diagnostic'" in diag}
    c.eq([k for k, v in words.items() if not v], [], 'the place named is made of the words of the screens (frame/app.js device, diagnostic.js about and diag)', what='place')
    c.eq([k for k in ('error', 'unread') if 'Réglages › À propos, Diagnostic' not in W[k]], [], 'the place is written the same way in each sentence', what='place words')


# ---- the retouches of the integrity check (K2682-K2684, Sécurisation and the ergonomist, 23 Dec 2026)
def _cc_main(cc, rust_core, **patch):
    """compile_core.main(['--oui']) with the functions of `patch` replaced (on compile_core, or on rust_core for a key 'rc_<name>'), a build that
    succeeds without cargo; (exit code, what it said)."""
    import contextlib
    import io
    out = io.StringIO()
    with contextlib.ExitStack() as stack:
        for k, v in dict(patch, call=lambda *a, **k: 0).items():
            owner, name = (rust_core, k[3:]) if k.startswith('rc_') else (cc.subprocess, k) if k == 'call' else (cc, k)
            if hasattr(owner, name):
                stack.callback(setattr, owner, name, getattr(owner, name))
            else:      # a function the code does not have (yet): removed after
                stack.callback(delattr, owner, name)
            setattr(owner, name, v)
        with contextlib.redirect_stdout(out):
            code = cc.main(['--oui'])
    return code, out.getvalue()


def _ok_child(td):
    """A child that accepts any copy (verdict « ok »): the parent's side of the first load is tested alone."""
    from pathlib import Path
    path = Path(td) / 'ok_child.py'
    path.write_text('import json, sys\nwith open(sys.argv[2], "w", encoding="utf-8") as f:\n    json.dump({"verdict": "ok"}, f)\n', encoding='utf-8')
    return path


def _compile_core():
    sys.path.insert(0, str(ROOT / 'tools' / 'route_core'))
    import compile_core as cc
    return cc


@case('K2682', 'Route engine, the developers\' build refuses to record a module that carries the workstation (compile_core.leaks, 23 Dec 2026): before the record, '
      'the bytes of the module are searched, case-insensitively, in UTF-8 and UTF-16LE, with \\ and / separators, for the home folder, the account name and '
      'the path of the suite, computed at that moment (workstation_values), never written nor said; one found: no record, ONE French sentence that quotes '
      'no path, no first load, the engine stays in Python; a module without them is recorded. A FAKE home and account are injected, never the real ones',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (23 Dec 2026), retouch R4: a guard, not a one-off measure; --remap-path-prefix rewrites the paths, the guard proves it on the bytes')
def k2682(c):
    import hashlib
    import tempfile
    engine, rust_core = _engine()
    cc = _compile_core()
    fake = {'home': 'C:\\Users\\Zorglub-Essai', 'account': 'zorglub-essai', 'suite': 'Q:\\Bancs\\Suite-Essai'}
    body = b'\x7fELF a fake module, its strings: home/.cargo/registry suite/tools/route_core '
    forms = {
        'clean': body,
        'home, utf-8, backslashes': body + b'C:\\Users\\Zorglub-Essai\\.cargo\\registry',
        'home, utf-8, slashes, upper case': body + b'C:/USERS/ZORGLUB-ESSAI/.cargo',
        'home, utf-16le, slashes, lower case': body + 'c:/users/zorglub-essai/src'.encode('utf-16-le'),
        'account alone': body + b'built by ZORGLUB-essai',
        'suite, utf-16le, backslashes': body + 'Q:\\Bancs\\Suite-Essai\\tools'.encode('utf-16-le'),
        'suite, utf-8, slashes': body + b'q:/bancs/suite-essai/tools/route_core/src/core.rs',
    }
    found = {k: cc.leaks(v, fake) for k, v in forms.items()}
    c.eq(found, {'clean': [], 'home, utf-8, backslashes': ['account', 'home'], 'home, utf-8, slashes, upper case': ['account', 'home'],
                 'home, utf-16le, slashes, lower case': ['account', 'home'], 'account alone': ['account'], 'suite, utf-16le, backslashes': ['suite'],
                 'suite, utf-8, slashes': ['suite']}, 'each value found in either encoding, either separator, any case; a clean module: nothing', what='search')
    # a short account (under 5 characters) is searched only between separators (\\xy\\ or /xy/, either form, both encodings): loose, its letters
    # are everywhere in a binary; the home folder is always searched whole
    short = {'home': 'D:\\Profils\\Essai-Long', 'account': 'xy', 'suite': 'Q:\\Bancs\\Suite-Essai'}
    shorts = {'short account loose': body + b'proxy, xylophone, XY, onyx',
              'short account, \\Users\\xy\\': body + b'C:\\Users\\xy\\.cargo\\registry',
              'short account, /home/XY/, utf-16le': body + '/home/XY/src'.encode('utf-16-le'),
              'short account, /xy\\ mixed': body + b'/xy\\'}
    c.eq({k: cc.leaks(v, short) for k, v in shorts.items()}, {'short account loose': [], 'short account, \\Users\\xy\\': ['account'],
         'short account, /home/XY/, utf-16le': ['account'], 'short account, /xy\\ mixed': []},
         'an account under 5 characters: found between two separators of the same kind only, never loose', what='short account')
    forms.update(shorts)
    said, tried, results = {}, [], {}
    real_trial = rust_core.trial
    with tempfile.TemporaryDirectory() as td:
        loaded = __import__('types').SimpleNamespace(SOURCES=rust_core.fingerprint())      # the child accepts any copy, load() stands in for the module
        saved = _integrity(rust_core, td, CHILD=_ok_child(td), load=lambda copy: loaded)
        try:
            for name, values in (('home, utf-16le, slashes, lower case', fake), ('account alone', fake), ('clean', fake),
                                 ('short account loose', short), ('short account, \\Users\\xy\\', short)):
                data = forms[name]
                rust_core.CHEMIN.write_bytes(data)
                with __import__('contextlib').suppress(FileNotFoundError):
                    rust_core.local_record().unlink()
                code, text = _cc_main(cc, rust_core, cargo=lambda: 'cargo', launcher_running=lambda: False, accepted=lambda digest, auto: True,
                                      version_of=lambda exe: 'essai', workstation_values=lambda values=values: dict(values),
                                      rc_trial=lambda path, digest: (tried.append(name), real_trial(path, digest))[1])
                rec = rust_core.read_record(rust_core.local_record())
                said[name] = text.strip().splitlines()[-1]
                results[name] = (code, rec is not None and rec['sha256'] == hashlib.sha256(data).hexdigest(), name in tried, _first(rust_core, [])[0] is None)
        finally:
            _restore(rust_core, saved)
    refusal = 'Le module compilé contient un chemin ou le nom du compte de ce poste : aucun relevé n’est écrit, le moteur continue en Python.'
    c.eq(results, {'home, utf-16le, slashes, lower case': (1, False, False, True), 'account alone': (1, False, False, True), 'clean': (0, True, True, False),
                   'short account loose': (0, True, True, False), 'short account, \\Users\\xy\\': (1, False, False, True)},
         'a module that carries the workstation: no record, no first load, Python serves; a clean one (or a short account loose in it): recorded after its first load, and it serves', what='refused')
    kept = ('clean', 'short account loose')
    c.eq({k: v for k, v in said.items() if k not in kept}, {k: refusal for k in said if k not in kept}, 'one French sentence', what='sentence')
    c.eq([v for v in fake.values() if v.lower() in refusal.lower()] + re.findall(r'[A-Za-z]:[\\/]|/[a-z]+/', refusal), [], 'the sentence quotes no path, no account', what='no path')
    src = (ROOT / 'tools' / 'route_core' / 'compile_core.py').read_text(encoding='utf-8')
    real = cc.workstation_values()      # computed here, compared, never printed: only the names of the kinds may appear in a result
    c.eq((sorted(real), [k for k, v in real.items() if v and v.lower() in src.lower()]), (['account', 'home', 'suite'], []),
         'the three values are computed at that moment, none is written in the code', what='not hard-coded')
    main = src[src.index('def main('):]
    c.ok(main.index('if leaks(data):') < main.index('rust_core.trial(') < main.index('write_record(rust_core, exe, digest)'), 'order', 'the guard before the first load and the record', what='order')


@case('K2683', 'Route engine, where the record is and what a refused module is called (23 Dec 2026): compile_core and rust_core read the SAME default record, '
      'both through data_root.default on the same root (the suite); a module with no manifest is one of this workstation (source « local », a cargo built by '
      'hand included), only a module the manifest names is « package »; three closed causes by provenance — « hash » (a record, but not this module, or a '
      'malformed record), « unrecorded » (no record), « shipped » (a shipped module not recognised) — and their exact sentences; the console names the '
      'script RELATIVE to the suite and for the system (Windows tools\\route_core\\compiler_coeur.cmd, others tools/route_core/compiler_coeur.sh, both '
      'present), the screen gets the closed code only', 'K', static=True, tags=('route-core',),
      rule='Sécurisation, open point (3) (23 Dec 2026): the record written by the build is the one the launcher reads; the ergonomist (23 Dec 2026): provenance, '
           'three causes, the words, a table system → script read by the console line, never a backslashed .cmd on Linux or macOS')
def k2683(c):
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    cc = _compile_core()
    import data_root
    roots = []
    real_default = data_root.default
    with tempfile.TemporaryDirectory() as td:
        saved = dict(state=dict(rust_core._state), SUITE=rust_core.SUITE, DATA=rust_core.DATA, version_of=cc.version_of)
        try:
            data_root.default = lambda root: (roots.append(root), real_default(root))[1]
            rust_core.SUITE, rust_core.DATA, cc.version_of = Path(td), None, lambda exe: 'essai'      # a throw-away suite: the real data folder is never touched
            rec = cc.write_record(rust_core, 'cargo', '0' * 64)      # the build's side
            read = rust_core.read_record(rust_core.local_record())      # the launcher's side (_first_load)
            data_root.default = real_default
            where = rust_core.local_record()
        finally:
            data_root.default = real_default
            for k in ('SUITE', 'DATA'):
                setattr(rust_core, k, saved[k])
            cc.version_of = saved['version_of']
    c.eq((roots, where == Path(td) / 'data' / 'local' / 'route_core' / 'expected.json', read == rec),
         ([str(Path(td))] * 2, True, True), 'the build writes and the launcher reads ONE path: data_root.default of the suite, twice', what='same record')
    c.eq(Path(cc.HERE).parent.parent == rust_core.SUITE, True, 'the two modules see the same suite', what='same root')
    src = (ROOT / 'tools' / 'route_core' / 'compile_core.py').read_text(encoding='utf-8')
    c.eq(('expected.json' in src.split('"""', 2)[2], 'rust_core.DATA' in src, src.count('rust_core.local_record()')), (False, False, 1),
         'compile_core composes no record path and never moves the data folder: it asks rust_core.local_record()', what='one function')

    lines, results, said = [], {}, {}
    body = b'a module built by hand (cargo build --release), never loaded'
    with tempfile.TemporaryDirectory() as td:
        manifest = dict(source='package', provenance='ferme', sha256='0' * 64, sources_sha256=rust_core.sources_digest(), rustc='r', cargo='c', date='d')
        saved = _integrity(rust_core, td)
        try:
            rust_core.CHEMIN.write_bytes(body)
            for name, setup in (('no record, no manifest', lambda: None),
                                ('malformed record', lambda: (rust_core.local_record().parent.mkdir(parents=True), rust_core.local_record().write_bytes(b'{"source": "local"}'))),
                                ('record of other bytes', lambda: _record(rust_core, b'another build')),
                                ('shipped, not recognised', lambda: setattr(rust_core, 'package_expected', lambda: dict(manifest)))):
                setup()
                results[name] = _first(rust_core, lines)
                state = rust_core.status()
                said[name] = (state['cause'] in rust_core.CAUSES, rust_core.console_line(lambda: state, 'win32'), rust_core.console_line(lambda: state, 'linux'))
        finally:
            _restore(rust_core, saved)
    c.eq(results, {'no record, no manifest': (None, 'unrecorded', 'local'), 'malformed record': (None, 'hash', 'local'),
                   'record of other bytes': (None, 'hash', 'local'), 'shipped, not recognised': (None, 'shipped', 'package')},
         'no manifest: a module of this workstation; the cause by provenance', what='provenance')
    win, nix = 'tools\\route_core\\compiler_coeur.cmd', 'tools/route_core/compiler_coeur.sh'
    words = {
        'hash': 'Moteur de route : Python. Le module compilé de ce poste n’est pas reconnu : il n’est pas chargé. Pour le refaire, lanceur arrêté : {script}.',
        'unrecorded': 'Moteur de route : Python. Un module compilé est présent sans relevé de ce poste : il n’est pas chargé. Pour l’enregistrer, lanceur arrêté : {script}.',
        'shipped': 'Moteur de route : Python. Le module compilé livré n’est pas reconnu : il n’est pas chargé. Réinstallez la suite pour le retrouver.',
        'shipped-archive': 'Moteur de route : Python. Le module compilé livré n’est pas reconnu : il n’est pas chargé. Pour le reprendre : Données, « Moteur de route ».',
    }
    exact = lambda k, s: words[k].replace('{script}', s)
    c.eq({k: rust_core.LINES[k] for k in words}, words, 'the ergonomist\'s exact words (« shipped » for an installed suite, « shipped-archive » for the archive: K3610)', what='sentences')
    c.eq(said, {'no record, no manifest': (True, exact('unrecorded', win), exact('unrecorded', nix)), 'malformed record': (True, exact('hash', win), exact('hash', nix)),
                'record of other bytes': (True, exact('hash', win), exact('hash', nix)), 'shipped, not recognised': (True, exact('shipped-archive', win), exact('shipped-archive', nix))},      # this checkout: the archive form (K3610)
         'the ergonomist\'s exact words, the script of each system; status() carries a closed code', what='words')
    systems = ('win32', 'linux', 'darwin', 'freebsd')
    scripts = {s: rust_core.script_for(s) for s in systems}
    c.eq(scripts, {'win32': win, 'linux': nix, 'darwin': nix, 'freebsd': nix}, 'the table system → script', what='table')
    c.eq([s for s in set(scripts.values()) if not (ROOT / s.replace('\\', '/')).is_file()], [], 'each script named exists in the suite', what='scripts exist')
    bad = []
    for s in systems:
        for k in rust_core.LINES:
            text = rust_core.line(k, s)
            if '{script}' in text or re.search(r'[A-Za-z]:[\\/]|(^|\s)/', text) or str(ROOT) in text or (s != 'win32' and ('\\' in text or '.cmd' in text)) or (s == 'win32' and '.sh' in text):
                bad.append((s, k))
    c.eq(bad, [], 'every sentence names its system\'s script, relative to the suite: never absolute, never a backslashed .cmd on Linux or macOS', what='relative')
    c.eq([k for k in ('absent', 'sources', 'hash', 'unrecorded') if '{script}' not in rust_core.LINES[k]], [], 'the sentences that name the script take it from the table', what='one table')


@case('K2684', 'Route engine, the retouches of the first load (23 Dec 2026): the copy folders left by earlier starts (this prefix only, older than 10 minutes: '
      'a trial in progress, 60 s at most, is never swept) are swept at the first load; a copy that cannot be written leaves no folder; the copy is hashed again just before it is loaded (changed after the child\'s trial: « hash »); '
      'the record carries the digest of the bytes the child tried, never a later read; while one thread does the first load (up to 60 s of child), another '
      'does not wait — active() gives None at once (Python serves, no cause, no fallback noted), status() does not wait either — and the first loader\'s '
      'module serves the calls after it; on POSIX the record and the module are opened without following a link and without blocking (O_NOFOLLOW, O_NONBLOCK)',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (23 Dec 2026), retouches R1, R2, R3, R5 and R6 of the commits e382beaf06 and c91bc3db94, and R7 of 4c0e66f727')
def k2684(c):
    import hashlib
    import tempfile
    import threading
    import time
    import types
    from pathlib import Path
    engine, rust_core = _engine()
    cc = _compile_core()
    prefix = 'sog-route-core-'
    tmp = Path(tempfile.gettempdir())
    copies = lambda: {p.name for p in tmp.glob(prefix + '*')}
    real_trial = rust_core.trial
    out = {}
    with tempfile.TemporaryDirectory() as td:
        loaded = types.SimpleNamespace(SOURCES=rust_core.fingerprint())
        saved = _integrity(rust_core, td, CHILD=_ok_child(td), load=lambda copy: loaded, FILE=rust_core.FILE, trial=rust_core.trial)
        lines = []
        try:
            body = b'a module that the child accepts and that load() stands in for'
            rust_core.CHEMIN.write_bytes(body)
            _record(rust_core, body)
            # R1, R7: the folders of this prefix older than 10 minutes are swept at the first load; a fresh one (another launcher's trial in
            # progress, 60 s at most) and another prefix are left
            left = [Path(tempfile.mkdtemp(prefix=prefix + 'k2684-')) for _ in range(2)]
            fresh = Path(tempfile.mkdtemp(prefix=prefix + 'k2684-fresh-'))
            other = Path(tempfile.mkdtemp(prefix='k2684-other-'))
            for p in left + [fresh, other]:
                (p / rust_core.FILE).write_bytes(b'left by an earlier start')
            for p in left + [other]:
                os.utime(p, (time.time() - 3600, time.time() - 3600))      # an hour old
            os.utime(left[1], (time.time() - 11 * 60, time.time() - 11 * 60))      # just over 10 minutes
            out['accepted'] = _first(rust_core, lines)[0] is loaded
            out['swept'] = ([p.exists() for p in left], fresh.exists(), other.exists())
            for p in (fresh, other):
                __import__('shutil').rmtree(p, ignore_errors=True)
            # R1: the copy cannot be written: no folder stays
            before = copies()
            rust_core.FILE = os.path.join('no-such-folder', saved['FILE'])
            try:
                real_trial(rust_core.CHEMIN, hashlib.sha256(body).hexdigest())
                out['unwritable'] = 'no error'
            except OSError:
                out['unwritable'] = sorted(copies() - before)
            rust_core.FILE = saved['FILE']
            # R2: the copy changed between the child's trial and the load
            def changed(path, digest):
                copy, refused = real_trial(path, digest)
                if copy:
                    Path(copy).write_bytes(b'changed after the trial')
                return copy, refused
            rust_core.trial = changed
            out['changed'] = _first(rust_core, lines)
            rust_core.trial = real_trial
            # R3: the record carries the digest of the bytes tried, even when the module changes after the trial
            def rebuilt(path, digest):
                path.write_bytes(b'rebuilt after the trial')
                return str(Path(td) / 'not-loaded'), None
            code, text = _cc_main(cc, rust_core, cargo=lambda: 'cargo', launcher_running=lambda: False, accepted=lambda digest, auto: True,
                                  version_of=lambda exe: 'essai', workstation_values=lambda: {}, rc_trial=rebuilt)
            rust_core.CHEMIN.write_bytes(body)
            rec = rust_core.read_record(rust_core.local_record())
            out['record'] = rec is not None and rec['sha256'] == hashlib.sha256(body).hexdigest()
            # R5: another thread holds the lock (a first load in progress): no wait, no cause, no line; the first loader's module serves after
            rust_core._state.update(module=False, engine='python', cause=None, when=None, source=None, provenance=None)
            lines.clear()
            got = {}

            def call(key, fn):
                begun = time.perf_counter()
                got[key] = fn()
                got[key + ' s'] = time.perf_counter() - begun
            rust_core._lock.acquire()
            try:
                threads = [threading.Thread(target=call, args=('active', rust_core.active), daemon=True),
                           threading.Thread(target=call, args=('status', rust_core.status), daemon=True)]
                for th in threads:
                    th.start()
                    th.join(5)
                waited = [th.is_alive() for th in threads]
                busy = (got.get('active'), rust_core._state['cause'], rust_core._state['when'], list(lines), (got.get('status') or {}).get('ready'))
                rust_core._state['module'] = loaded      # the first loader has finished (its result kept), the lock not yet released
                th = threading.Thread(target=call, args=('later', rust_core.active), daemon=True)
                th.start()
                th.join(5)
                waited.append(th.is_alive())
            finally:
                rust_core._lock.release()
            for th in threads:
                th.join(5)
            out['busy'] = (waited, busy, got.get('later') is loaded, all(got.get(k + ' s', 99) < 2 for k in ('active', 'status', 'later')))
        finally:
            _restore(rust_core, saved)
    c.eq(out['accepted'], True, 'the fixture: the child accepts, load() stands in for the module, the module serves', what='fixture')
    c.eq(out['swept'], ([False, False], True, True), 'the copy folders of this prefix older than 10 minutes are swept at the first load; a fresh one (a trial in progress) and another prefix are left', what='sweep')
    c.eq(out['unwritable'], [], 'a copy that cannot be written: the error passes and the folder is removed', what='unwritable copy')
    c.eq(out['changed'], (None, 'hash', 'local'), 'the copy changed after the child\'s trial: hashed again before loading, refused « hash »', what='re-hash')
    c.eq(out['record'], True, 'the record carries the digest of the bytes the child tried, not of a later read', what='record digest')
    c.eq(out['busy'], ([False, False, False], (None, None, None, [], False), True, True),
         'during another thread\'s first load: active() None at once (no cause, no time, no line), status() at once; the first loader\'s module serves after', what='no wait')
    src = (ROOT / 'tools' / 'route_engine' / 'rust_core.py').read_text(encoding='utf-8')
    fn = lambda name: src[src.index(f'def {name}('):src.index('\ndef ', src.index(f'def {name}(') + 1)]
    static = {'POSIX opens without following a link and without blocking': 'os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)' in fn('open_regular'),
              'a regular file judged on the opened file': 'stat.S_ISREG(st.st_mode)' in fn('open_regular') and 'os.fstat(f.fileno())' in fn('open_regular'),
              'Windows keeps regular() then open()': "if regular(path, limit) is None" in fn('open_regular') and "open(path, 'rb')" in fn('open_regular'),
              'the record and the module are opened through it': 'open_regular(path, RECORD_MAX)' in fn('read_record') and 'open_regular(path, MODULE_MAX)' in fn('module_bytes')}
    c.eq([k for k, v in static.items() if not v], [], 'R6: on POSIX, os.open with O_NOFOLLOW and O_NONBLOCK then fstat; the Windows path as it was', what='posix open')
    if os.name != 'nt':      # where a named pipe and a link can be made: neither blocks nor is followed
        with tempfile.TemporaryDirectory() as td:
            pipe, link, real = Path(td) / 'pipe', Path(td) / 'link', Path(td) / 'real'
            os.mkfifo(pipe)
            real.write_bytes(b'x')
            os.symlink(real, link)
            begun = time.perf_counter()
            c.eq((rust_core.module_bytes(pipe), rust_core.module_bytes(link), rust_core.module_bytes(real), time.perf_counter() - begun < 2), (None, None, b'x', True),
                 'a named pipe and a link: refused at once; a regular file read', what='posix')


@case('K2685', 'Route engine, the folder of the local record ignores itself (compile_core.write_record, 23 Dec 2026): with the record, compile_core writes '
      '<data>/local/route_core/.gitignore holding « * », through a temporary file and os.replace like the record — a data repository whose own .gitignore '
      'does not ignore local/ (or un-ignores it) still never sees the record nor the folder\'s .gitignore; no temporary file is left; written again the same',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (23 Dec 2026), retouch R8: the record is of this workstation only; the data repository\'s .gitignore (tools/data_template) is not '
           'enough for a repository made before the template')
def k2685(c):
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    cc = _compile_core()
    with tempfile.TemporaryDirectory() as td:
        saved = dict(SUITE=rust_core.SUITE, DATA=rust_core.DATA, version_of=cc.version_of)
        try:
            rust_core.SUITE, rust_core.DATA, cc.version_of = Path(td), None, lambda exe: 'essai'      # a throw-away suite: the real data folder is never touched
            folder = rust_core.local_record().parent
            cc.write_record(rust_core, 'cargo', '1' * 64)
            first = (folder / '.gitignore').read_bytes() if (folder / '.gitignore').is_file() else None
            cc.write_record(rust_core, 'cargo', '2' * 64)      # written again: the same, still whole
            names = sorted(p.name for p in folder.iterdir())
            again = (folder / '.gitignore').read_bytes() if (folder / '.gitignore').is_file() else None
            ignored = None
            git = shutil.which('git')
            if git:      # a data repository that un-ignores local/: the folder's own « * » still wins (a deeper .gitignore decides)
                data = Path(td) / 'data'
                (data / '.gitignore').write_text('!local/\n!local/**\n', encoding='utf-8')
                run = lambda *a: subprocess.run([git, '-C', str(data), *a], capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
                run('init', '-q')
                ignored = [run('check-ignore', '-q', '--', p).returncode == 0 for p in ('local/route_core/expected.json', 'local/route_core/.gitignore')]
                status = run('status', '--porcelain', '--untracked-files=all').stdout.decode('utf-8', 'replace')
                ignored.append('route_core' not in status)
        finally:
            for k in ('SUITE', 'DATA'):
                setattr(rust_core, k, saved[k])
            cc.version_of = saved['version_of']
    c.eq((first, again, names), (b'*\n', b'*\n', ['.gitignore', 'expected.json']), 'the folder holds « * » in its .gitignore, written whole each time, no temporary file left', what='gitignore')
    if ignored is None:
        return c.skip('no git on this workstation: the effect on a repository is proved where git is')
    c.eq(ignored, [True, True, True], 'a data repository that un-ignores local/ never sees the record nor the folder\'s .gitignore', what='ignored')
    src = (ROOT / 'tools' / 'route_core' / 'compile_core.py').read_text(encoding='utf-8')
    body = src[src.index('def write_record('):src.index('\ndef ', src.index('def write_record(') + 1)]
    c.eq(("'.gitignore'" in body, body.count('_write_whole('), 'os.replace(' in src[src.index('def _write_whole('):]), (True, 2, True),
         'the .gitignore goes through the same whole write as the record (a temporary file, then os.replace)', what='same write')


# ---- the shipped module (the build farm's complement, 25 Dec 2026): the manifest, the closed table of systems, version.json of the suite
def _shipped(rust_core, td, body, row=('windows-x86_64', 'x86_64-pc-windows-msvc'), **over):
    """A throw-away shipped module: `body` in <td>/shipped with its manifest, and version.json of the suite, all agreeing with the system `row`
    (fields of the manifest replaced by `over`; '_table' and '_version' replace the two keys of version.json). Returns the manifest."""
    import hashlib
    import json
    from pathlib import Path
    folder = Path(td) / 'shipped'
    folder.mkdir(exist_ok=True)
    (folder / rust_core.FILE).write_bytes(body)
    sha = hashlib.sha256(body).hexdigest()
    man = dict(source='package', provenance='ferme', sha256=sha, sources_sha256='5' * 64, sources_fnv1a64='578382748657cfa7',
               commit='e3d7f626cd628e626f63c72a6e04bc92de5ec4e6', target=row[1], rustc='rustc 1.92.0', cargo='cargo 1.92.0', date='2026-12-25T18:37:33Z')
    table = over.pop('_table', {row[0]: sha})
    version = over.pop('_version', '6.0.0-alpha.9-ge3d7f626cd')
    man.update(over)
    (folder / rust_core.MANIFEST).write_text(json.dumps({k: v for k, v in man.items() if v is not None}), encoding='utf-8')
    doc = {'version': version, 'date': '2026-12-29'}
    if table is not None:
        doc['route_core'] = table
    (Path(td) / 'version.json').write_text(json.dumps(doc), encoding='utf-8')
    rust_core.SHIPPED, rust_core.VERSION = folder, Path(td) / 'version.json'
    return man


@case('K3351', 'Route engine, the closed table of systems of a shipped module (rust_core.SYSTEMS, the ergonomist and Sécurisation, 25 Dec 2026): the running '
      'system (sys.platform and the processor) gives the name of the key of version.json[route_core] and the target the manifest must carry; Windows '
      'x86_64, Linux x86_64 and macOS (both processors, one universal file) only — Windows ARM, Linux aarch64, any other system: no shipped module, '
      'Python serves; the names are those publish_dist writes',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (25 Dec 2026): « une table fermée nom → target ; tout autre, Windows ARM et Linux aarch64 compris = pas de module, moteur Python »; '
           'the ergonomist: one vocabulary on the publication side (version.json, the names of the files of the gesture)')
def k3351(c):
    engine, rust_core = _engine()
    seen = {(p, m): rust_core.system(p, m) for p, m in (('win32', 'AMD64'), ('win32', 'x86_64'), ('linux', 'x86_64'), ('darwin', 'arm64'), ('darwin', 'x86_64'),
                                                        ('win32', 'ARM64'), ('linux', 'aarch64'), ('freebsd', 'amd64'), ('linux', ''), ('cygwin', 'x86_64'))}
    win, nix, mac = ('windows-x86_64', 'x86_64-pc-windows-msvc'), ('linux-x86_64', 'x86_64-unknown-linux-gnu'), ('macos-universal2', 'universal2-apple-darwin')
    c.eq(seen, {('win32', 'AMD64'): win, ('win32', 'x86_64'): win, ('linux', 'x86_64'): nix, ('darwin', 'arm64'): mac, ('darwin', 'x86_64'): mac,
                ('win32', 'ARM64'): None, ('linux', 'aarch64'): None, ('freebsd', 'amd64'): None, ('linux', ''): None, ('cygwin', 'x86_64'): None},
         'the table: three systems, the processor of Windows read AMD64 → x86_64; ARM and any other system have no row', what='table')
    c.eq((len(rust_core.SYSTEMS), sorted({v[0] for v in rust_core.SYSTEMS.values()})), (4, ['linux-x86_64', 'macos-universal2', 'windows-x86_64']),
         'four rows, three names (macOS: one universal file for its two processors)', what='closed')
    import importlib
    pd = importlib.import_module('publish_dist')
    c.eq([n for n in pd.ROUTE_SYSTEMS if n not in {v[0] for v in rust_core.SYSTEMS.values()}], [], 'every name publish_dist may write in version.json is a name of the table', what='one vocabulary')


@case('K3352', 'Route engine, the manifest of a shipped module (rust_core.read_record, source « package »): exactly ten keys, all short strings, the '
      'provenance « ferme », the two SHA-256 of 64, the FNV-1a of 16 and the commit of 40 lower-case hexadecimal digits; one key missing or added, '
      'another provenance (« release » included), a wrong length, upper case, a local record read as a manifest, a manifest read as a local record: '
      'refused, never an error',
      'K', static=True, tags=('route-core',),
      rule='the build farm and Sécurisation (25 Dec 2026): the manifest\'s exact form, ten keys; « release » refused (the key is not a guard: one value)')
def k3352(c):
    import json
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    good = dict(source='package', provenance='ferme', sha256='a' * 64, sources_sha256='b' * 64, sources_fnv1a64='578382748657cfa7', commit='c' * 40,
                target='x86_64-pc-windows-msvc', rustc='rustc 1.92.0', cargo='cargo 1.92.0', date='2026-12-25T18:37:33Z')
    cases = {'good': {}, 'key missing': {'cargo': None}, 'key added': {'extra': 'x'}, 'release': {'provenance': 'release'}, 'poste': {'provenance': 'poste'},
             'fnv of 15': {'sources_fnv1a64': '578382748657cfa'}, 'commit of 39': {'commit': 'c' * 39}, 'upper case': {'sha256': 'A' * 64},
             'local source': {'source': 'local'}, 'a number': {'date': 20261225}, 'too long': {'rustc': 'r' * 201}}
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for name, over in cases.items():
            rec = {k: v for k, v in {**good, **over}.items() if v is not None}
            path = Path(td) / f'{len(out)}.json'
            path.write_text(json.dumps(rec), encoding='utf-8')
            out[name] = rust_core.read_record(path, source='package') is not None
        big = Path(td) / 'big.json'
        big.write_text(json.dumps({**good, 'rustc': 'r' * 200}) + ' ' * 4096, encoding='utf-8')
        out['over 4 KiB'] = rust_core.read_record(big, source='package') is not None
        local = Path(td) / 'local.json'
        local.write_text(json.dumps(dict(source='local', provenance='poste', sha256='a' * 64, sources_sha256='b' * 64, rustc='r', cargo='c', date='d')), encoding='utf-8')
        out['a local record read as a manifest'] = rust_core.read_record(local, source='package') is not None
        man = Path(td) / '0.json'
        out['a manifest read as a local record'] = rust_core.read_record(man, source='local') is not None
        out['folder'] = rust_core.read_record(Path(td), source='package') is not None
    c.eq(out, {'good': True, **{k: False for k in out if k != 'good'}}, 'only the exact form of the farm is read', what='form')
    c.eq(rust_core.PACKAGE_KEYS, rust_core.RECORD_KEYS + ('sources_fnv1a64', 'commit', 'target'), 'the ten keys: the seven of the local record and three', what='keys')


@case('K3353', 'Route engine, version.json of the suite for a shipped module (rust_core.version_commit_and_table): the commit is the hexadecimal part '
      'after « -g » (at least 7 digits, not always 10), the table route_core is { system name: sha256 } or absent; a malformed or missing file, a '
      'table of another shape: (None, None); read bounded, never an error',
      'K', static=True, tags=('route-core',),
      rule='BUGS (25 Dec 2026): version.json of the archive is {"version": "<v>-g<short sha>", "date": …}, plus route_core when publish_dist is given --route-core')
def k3353(c):
    import json
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    docs = {'ten': {'version': '6.0.0-alpha.9-ge3d7f626cd', 'date': 'd'},
            'twelve, a table': {'version': '6.0.0-ge3d7f626cd62', 'date': 'd', 'route_core': {'windows-x86_64': 'a' * 64}},
            'six only': {'version': '6.0.0-ge3d7f6'}, 'no -g': {'version': '6.0.0-alpha.9'}, 'upper case': {'version': '6.0.0-gE3D7F626CD'},
            'table a list': {'version': '6.0.0-ge3d7f626cd', 'route_core': ['a']}, 'table of numbers': {'version': '6.0.0-ge3d7f626cd', 'route_core': {'w': 1}},
            'version a number': {'version': 6}, 'a list': ['6.0.0-ge3d7f626cd']}
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for i, (name, doc) in enumerate(docs.items()):
            path = Path(td) / f'{i}.json'
            path.write_text(json.dumps(doc), encoding='utf-8')
            out[name] = rust_core.version_commit_and_table(path)
        (Path(td) / 'big.json').write_text(json.dumps(docs['ten']) + ' ' * 4096, encoding='utf-8')
        (Path(td) / 'bad.json').write_bytes(b'{"version": ')
        out['over 4 KiB'] = rust_core.version_commit_and_table(Path(td) / 'big.json')
        out['broken'] = rust_core.version_commit_and_table(Path(td) / 'bad.json')
        out['missing'] = rust_core.version_commit_and_table(Path(td) / 'none.json')
    c.eq(out, {'ten': ('e3d7f626cd', None), 'twelve, a table': ('e3d7f626cd62', {'windows-x86_64': 'a' * 64}), 'six only': (None, None),
               'no -g': (None, None), 'upper case': (None, None), 'table a list': (None, None), 'table of numbers': (None, None), 'version a number': (None, None),
               'a list': (None, None), 'over 4 KiB': (None, None), 'broken': (None, None), 'missing': (None, None)},
         'the commit after « -g », 7 to 40 lower-case digits; the table only of strings; anything else read as nothing', what='forms')


@case('K3354', 'Route engine, a shipped module is judged before it is read (rust_core.package_expected): no manifest in the folder of state_roots: None '
      '(a module of this workstation, the local record); a manifest that agrees with the running system (its target), with version.json of the suite '
      '(its commit, and the sha256 of version.json[route_core] for this system): the manifest; anything else: {} (« shipped »), one line in the journal '
      'that never says to recompile; no source file is read',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (25 Dec 2026): « module = manifeste = version.json » and the closed table; BUGS: the module of a system absent from version.json is '
           'not shipped; the ergonomist (25 Dec): « recompiler » has no sense for a shipped module')
def k3354(c):
    import tempfile
    engine, rust_core = _engine()
    body = b'the bytes of a shipped module'
    out, lines = {}, []
    with tempfile.TemporaryDirectory() as td:
        saved = _integrity(rust_core, td, SHIPPED=None, VERSION=None, system=rust_core.system, _texts=rust_core._texts)
        try:
            rust_core._journal = lines.append
            rust_core._texts = lambda: (_ for _ in ()).throw(AssertionError('a source file was read'))
            rust_core.system = lambda *a: ('windows-x86_64', 'x86_64-pc-windows-msvc')
            from pathlib import Path
            rust_core.SHIPPED = Path(td) / 'shipped'
            out['no manifest'] = rust_core.package_expected()
            man = _shipped(rust_core, td, body)
            got = rust_core.package_expected()
            out['agrees'] = got == man
            variants = {'another target': dict(target='x86_64-unknown-linux-gnu'), 'another commit': dict(commit='f' * 40),
                        'version.json without the key': dict(_table=None), 'another system in the table': dict(_table={'linux-x86_64': 'a' * 64}),
                        'the table says other bytes': dict(_table={'windows-x86_64': 'a' * 64}), 'version.json without a commit': dict(_version='6.0.0'),
                        'provenance release': dict(provenance='release'), 'the manifest says other bytes': dict(sha256='a' * 64)}
            for name, over in variants.items():
                _shipped(rust_core, td, body, **over)
                out[name] = rust_core.package_expected()
            _shipped(rust_core, td, body)
            rust_core.system = lambda *a: None
            out['a system off the table'] = rust_core.package_expected()
        finally:
            _restore(rust_core, saved)
    c.eq(out, {'no manifest': None, 'agrees': True, 'a system off the table': None, **{k: {} for k in out if k not in ('no manifest', 'agrees', 'a system off the table')}},
         'None without a manifest or off the table (no shipped module there, never « shipped »: Sécurisation, 31 Dec 2026), the manifest when all agree, {} otherwise', what='judged')
    c.eq((len(lines), [l for l in lines if 'recompil' in l or 'compiler_coeur' in l]), (len(out) - 3, []),
         'one line in the journal per refusal, never « recompiler »', what='journal')


@case('K3355', 'Route engine, the first load of a shipped module (rust_core._first_load): the module of the folder of state_roots, its bytes those of the '
      'manifest, the sources fingerprint of the manifest given to the bounded child and compared again here (no source file of the suite read: the '
      'archive carries none); the local record never read; refused: « shipped », source « package »; present() and status().built see it',
      'K', static=True, tags=('route-core',),
      rule='Sécurisation (25 Dec 2026): « module = manifeste = version.json, comparés sur les octets réellement chargés par le sous-processus » ; « tout '
           'échec = moteur Python » ; the two paths never cross')
def k3355(c):
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    fnv = '578382748657cfa7'
    body = f'SOURCES = "{fnv}"\n'.encode()
    out, tried, lines = {}, [], []
    with tempfile.TemporaryDirectory() as td:
        saved = _integrity(rust_core, td, SHIPPED=None, VERSION=None, system=rust_core.system, _texts=rust_core._texts, trial=rust_core.trial, load=rust_core.load)
        try:
            rust_core.system = lambda *a: ('windows-x86_64', 'x86_64-pc-windows-msvc')
            rust_core._texts = lambda: (_ for _ in ()).throw(AssertionError('a source file was read'))
            real_trial = saved['trial']

            def trial(path, expected, sources=None):      # the bounded child stands in: the copy is made, the child's own check is K3356
                tried.append((Path(path).parent.name, expected, sources))
                import hashlib
                import tempfile as tf
                data = rust_core.module_bytes(path)
                if data is None or hashlib.sha256(data).hexdigest() != expected:
                    return None, ('hash', 'other bytes')
                folder = tf.mkdtemp(prefix=rust_core.PREFIX)
                copy = Path(folder) / rust_core.FILE
                copy.write_bytes(data)
                return str(copy), None
            rust_core.trial = trial
            rust_core.load = lambda copy: _source_module(copy)
            rust_core.SHIPPED = Path(td) / 'shipped'
            out['nothing'] = (rust_core.present(), _first(rust_core, lines))
            _shipped(rust_core, td, body, sources_fnv1a64=fnv)
            out['agrees'] = (rust_core.present(), _first(rust_core, lines)[1:], rust_core._state['provenance'], rust_core.status()['built'])
            _shipped(rust_core, td, body, sources_fnv1a64='0' * 16)
            out['the module carries other sources'] = _first(rust_core, lines)
            _shipped(rust_core, td, body, sources_fnv1a64=fnv)
            (Path(td) / 'shipped' / rust_core.FILE).write_bytes(body + b'#')
            out['other bytes'] = _first(rust_core, lines)
            _shipped(rust_core, td, body, sources_fnv1a64=fnv, target='x86_64-unknown-linux-gnu')
            out['another target'] = _first(rust_core, lines)
        finally:
            _restore(rust_core, saved)
            for p in Path(tempfile.gettempdir()).glob(rust_core.PREFIX + '*'):
                if (p / rust_core.FILE).exists() and (p / rust_core.FILE).read_bytes().startswith(b'SOURCES = '):
                    import shutil
                    shutil.rmtree(p, ignore_errors=True)
    c.eq(out['nothing'], (False, (None, 'absent', None)), 'no module and no manifest: absent', what='absent')
    c.eq(out['agrees'], (True, (None, 'package'), 'ferme', True), 'a shipped module that agrees is loaded: no cause, source « package », provenance « ferme », built', what='loaded')
    c.eq({k: out[k] for k in ('the module carries other sources', 'other bytes', 'another target')},
         {'the module carries other sources': (None, 'shipped', 'package'), 'other bytes': (None, 'shipped', 'package'), 'another target': (None, 'shipped', 'package')},
         'other sources, other bytes, another target: « shipped »', what='refused')
    c.eq(sorted({(t[0], t[2]) for t in tried}), [('shipped', '0' * 16), ('shipped', fnv)],
         'the module tried is the one of the shipped folder, with the fingerprint of the manifest', what='tried')
    c.eq([l for l in lines if 'recompil' in l or 'compiler_coeur' in l], [], 'the journal never says to recompile a shipped module', what='journal')


def _source_module(copy):
    """A Python source loaded as the module (the stand-in of a compiled module in K3355)."""
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader('route_core_native', str(copy))
    spec = importlib.util.spec_from_file_location('route_core_native', str(copy), loader=loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


@case('K3356', 'Route engine, the bounded child of a shipped module (rust_core_child): it compares the module\'s SOURCES with the fingerprint the parent '
      'gives it (third argument: the manifest\'s for a shipped module, whose archive carries no source file), and with the files\' only without it; '
      'rust_core.trial gives it, the fingerprint of the files by default (the developers\' build, compiler_coeur, unchanged)',
      'K', static=True, tags=('route-core',),
      rule='the build farm (25 Dec 2026): the delivered archive does not carry tools/route_core/: the fingerprint of a shipped module comes from its manifest')
def k3356(c):
    import types
    engine, rust_core = _engine()
    import importlib
    child = importlib.import_module('route_engine.rust_core_child')
    mod = types.SimpleNamespace(SOURCES='578382748657cfa7')
    files = rust_core.fingerprint()
    out = {'given, the same': child.verdict(mod, '578382748657cfa7') != 'sources', 'given, another': child.verdict(mod, '0' * 16),
           'not given': child.verdict(types.SimpleNamespace(SOURCES='0' * 16))}
    c.eq(out, {'given, the same': True, 'given, another': 'sources', 'not given': 'sources'}, 'the fingerprint given wins; without it, the files\'', what='child')
    seen = []
    import pdf_guard
    real = pdf_guard._run_child
    try:
        pdf_guard._run_child = lambda argv, *a, **k: (seen.append(argv('OUT')[2:]), {'verdict': 'sources'})[1]
        import hashlib
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'm.bin'
            p.write_bytes(b'x')
            d = hashlib.sha256(b'x').hexdigest()
            r1 = rust_core.trial(p, d)
            r2 = rust_core.trial(p, d, 'abcdef0123456789')
            r3 = rust_core.trial(p, d, 'not hex')
    finally:
        pdf_guard._run_child = real
    c.eq((seen, r1[1][0], r2[1][0], r3), ([[files], ['abcdef0123456789']], 'sources', 'sources', (None, ('sources', 'empreinte des sources illisible (un fichier source manque)'))),
         'trial gives the child the files\' fingerprint by default, the manifest\'s when given; a malformed one never reaches the child', what='trial')


@case('K2739', 'Job route/import-rad, a workbook BOMB or a badly encoded workbook of Downloads (BUGS\' accord of 23 Dec 2026, n° 7 of the automatic RAD, around '
      'regen/route.py import_rad): a workbook with ONE row of 50,000 `<c/>` is refused with a CLOSED code (too-large), a workbook with a UTF-16 part with `encoding` '
      '(not `invalid`), a file that is not a workbook with `invalid`, and the three never by an exception nor by a sentence of the reader; NO automatic path reads '
      'a workbook INSIDE the launcher (import_books.read_book is never called by the job: only the bounded child, read_book_bounded); the workbooks after them are '
      'still read; nothing is written under data/ (a plan, and a take that names only the refused workbook)', 'K', static=True,
      tags=('route-core', 'launcher'), rule='Third audit of the security session, 23 Dec 2026, n° 7 of the automatic RAD (regen/route.py read the workbooks of Downloads with read_book, '
      'IN the launcher, and caught ValueError only): the bounded child for every automatic reading, the five closed codes of xlsx.CODES')
def k2739(c):
    import hashlib
    import json
    import tempfile
    import tracemalloc
    _regen_path()
    import regen_jobs as RJ
    if ('route', 'import-rad') not in RJ.REGISTRY:
        RJ.load_verbs()
    import route_fixture as RF
    from route_engine import import_books as I, xlsx
    secret = 'SECRET-CELL-39'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        dl, data = os.path.join(td, 'dl'), os.path.join(td, 'data')
        os.makedirs(dl)
        os.makedirs(data)
        bomb = _xlsx_raw(os.path.join(dl, 'RAD_2601_v1_0.xlsx'), [('Cover', ''), ('Annex 1', '<row r="1">' + '<c/>' * 50_000 + '</row>')])      # ONE row of 50,000 cells
        utf16 = _xlsx_raw(os.path.join(dl, 'RAD_2602_v1_0.xlsx'), [('Cover', ''), ('Annex 1', '')],
                          extra={'xl/worksheets/sheet2.xml': ('<?xml version="1.0"?><worksheet><sheetData><row r="1"><c><v>' + secret + '</v></c></row></sheetData></worksheet>').encode('utf-16')})
        with open(os.path.join(dl, 'RAD_2603_v1_0.xlsx'), 'wb') as f:
            f.write(b'PK\x03\x04' + secret.encode())
        RF.write_xlsx(os.path.join(dl, 'RAD_2611_v1_0.xlsx'), RF.rad_sheets())
        RF.write_xlsx(os.path.join(dl, 'eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx'), RF.fra_sheets())

        def sha(p):
            with open(p, 'rb') as f:
                return hashlib.sha256(f.read()).hexdigest()
        before = {n: sha(os.path.join(dl, n)) for n in os.listdir(dl)}
        calls = {'process': 0, 'child': 0}
        real = {k: getattr(I, k) for k in ('read_book', 'read_book_bounded')}

        def spy(which, key):
            def read(*a, **k):
                calls[key] += 1
                return real[which](*a, **k)
            return read
        details = []
        job = RJ.Job('route', 'import-rad', {}, author='TST')
        job.detail = details.append
        ctx = {'data': data, 'secrets': td, 'downloads': lambda: [dl]}
        verb, check = RJ.REGISTRY[('route', 'import-rad')]
        got = {}

        def run(args):
            try:
                return verb(job, check(args), ctx)
            except BaseException as e:  # noqa: BLE001 — the case says which exception escaped the job
                return {'raised': type(e).__name__}
        try:
            I.read_book, I.read_book_bounded = spy('read_book', 'process'), spy('read_book_bounded', 'child')
            tracemalloc.start()
            try:
                plan = run({})
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            got['refused'] = {f['name']: f['error'] for f in plan.get('failed', [])} if 'raised' not in plan else plan
            got['read'] = [(f['name'], f['kind']) for f in plan.get('files', [])]
            got['calls'] = dict(calls)
            got['small'] = peak < 64 * 1024 * 1024      # the launcher's own peak, the child's memory is not in it
            got['plan wrote'] = sorted(os.listdir(data))
            got['quiet'] = (secret in json.dumps(plan), any(secret in str(d) for d in details), len(details))
            size = os.path.getsize(bomb)
            take = run({'dry': False, 'books': [{'name': 'RAD_2601_v1_0.xlsx', 'size': size}]})
            got['take bomb'] = (take.get('reason'), take.get('taken'), sorted(os.listdir(data)))
        finally:
            I.read_book, I.read_book_bounded = real['read_book'], real['read_book_bounded']
        got['kept'] = {n: sha(os.path.join(dl, n)) for n in os.listdir(dl)} == before
    c.eq(got['refused'], {'RAD_2601_v1_0.xlsx': 'too-large', 'RAD_2602_v1_0.xlsx': 'encoding', 'RAD_2603_v1_0.xlsx': 'invalid'},
         'the bomb, the UTF-16 part and the file that is not a workbook are each ONE `failed` entry with a closed code of xlsx.CODES (no exception, no sentence of the reader)', what='refused')
    c.eq((got['read'], got['calls'], got['small']), ([('RAD_2611_v1_0.xlsx', 'rad'), ('eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx', 'fra')], {'process': 0, 'child': 5}, True),
         'the workbooks after the refused ones are still read; no workbook is read inside the launcher (read_book: 0 calls), all five by the bounded child (read_book_bounded), '
         'the launcher\'s own peak of memory stays small', what='child')
    c.eq((got['quiet'], got['plan wrote'], got['kept']), ((False, False, 3), [], True),
         'no text of the workbooks in the answer nor in the detail (the child tells a code only; the detail of each of the three refusals goes to the console), a plan writes nothing under data/, the files of Downloads are intact', what='quiet')
    c.eq(got['take bomb'], ('failed', [], []), 'a take that names only the refused workbook takes nothing and writes nothing', what='take')
    c.eq(tuple(sorted(xlsx.CODES)), ('encoding', 'invalid', 'refused', 'too-large', 'unreadable'), 'the five closed codes of the reader, the ones the job says', what='codes')


# K2689: everything in tools/route_engine that writes nav.edges, or a segment of it in place, and where it runs. The kept whole graph (Nav.whole_graph) holds
# its list and its length: a segment changed in place after the first graph would not be seen. Every writer runs while the Nav is BUILT (Nav.__init__ and
# Nav._xplane_overlay, which only Nav.__init__ calls), before any graph; a new one is red here until it says how the kept graph stays right.
EDGE_WRITERS = [
    ('engine', 'Nav.__init__', 'assign edges'), ('engine', 'Nav.__init__', 'edges.append'), ('engine', 'Nav.__init__', 'nat_layer.add()'),
    ('engine', 'Nav.__init__', 'self._xplane_overlay()'), ('engine', 'Nav._xplane_overlay', 'edges.append'),
    ('engine', 'Nav._xplane_overlay', 'official_net.freeze()'), ('engine', 'Nav._xplane_overlay', 'official_net.restore()'),
    ('engine', 'Nav._xplane_overlay', 'official_net.rollback()'), ('engine', 'Nav._xplane_overlay', 'xplane_fill.fill_zone()'),
    ('nat_layer', 'add', 'edges.append'), ('official', 'freeze', 'assign edges'), ('official', 'restore', 'edges.extend'), ('official', 'rollback', 'assign edges'),
    ('official', 'rollback', 'restore()'), ('xplane_fill', 'fill', 'segment written in place'), ('xplane_fill', 'fill_zone', 'fill()'),
]


def _edge_writers():
    """[(module, function, what)] of every write of nav.edges, of a segment of it in place (xplane_fill.fill), and of every call of a writer, in
    tools/route_engine, sorted."""
    import ast
    mut = {'append', 'extend', 'insert', 'remove', 'pop', 'clear', 'sort', 'reverse'}
    calls = {('official_net', 'freeze'), ('official_net', 'restore'), ('official_net', 'rollback'), ('xplane_fill', 'fill_zone'), ('nat_layer', 'add'),
             ('self', '_xplane_overlay')}
    out = set()
    for path in sorted((ROOT / 'tools' / 'route_engine').glob('*.py')):
        mod = path.stem

        def walk(node, where):
            for ch in ast.iter_child_nodes(node):
                inner = where + [ch.name] if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else where
                at = '.'.join(where)
                if isinstance(ch, (ast.Assign, ast.AugAssign)):
                    for tg in (ch.targets if isinstance(ch, ast.Assign) else [ch.target]):
                        if isinstance(tg, ast.Attribute) and tg.attr == 'edges':
                            out.add((mod, at, 'assign edges'))
                        if isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Attribute) and tg.value.attr == 'edges':
                            out.add((mod, at, 'setitem edges'))
                        if mod == 'xplane_fill' and isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Name) and tg.value.id == 'e':
                            out.add((mod, at, 'segment written in place'))
                if isinstance(ch, ast.Call):
                    fn = ch.func
                    if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Attribute) and fn.value.attr == 'edges' and fn.attr in mut:
                        out.add((mod, at, 'edges.' + fn.attr))
                    if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and (fn.value.id, fn.attr) in calls:
                        out.add((mod, at, f'{fn.value.id}.{fn.attr}()'))
                    if isinstance(fn, ast.Name) and ((mod, fn.id) in (('official', 'restore'), ('xplane_fill', 'fill'))):
                        out.add((mod, at, fn.id + '()'))
                walk(ch, inner)
        walk(ast.parse(path.read_text(encoding='utf-8')), [])
    return sorted(out)


@case('K2689', 'Route engine, the WHOLE directed graph (Nav.graph with no level, no airway, both senses allowed) is made once per list of segments and '
      'handed out as NEW lists each time: the same arcs in the same order as the graph made the old way (one-way segments, segments with no sense, '
      'published permissions oriented by sense, a refused segment), every segment oriented once however many graphs are asked; changing a list of '
      'one graph changes no other; a segment added to the list, or a list replaced (official.freeze), even by one of the same length, is in the next '
      'graph (the kept entry holds its list, so that no other list takes its identity); everything that writes nav.edges or a segment in place '
      'runs while the Nav is built, before any graph (a closed list, read in the code); release_graph_caches '
      'forgets it; a graph at a level or of one airway is made as before', 'K', static=True, tags=('route-core',),
      rule='Optimisation, 29 Dec 2026: every graph with steps or at a constant level (the default) starts from this graph; each level tried (the '
      'fallback levels of a refused plan, the « Auto » search) made it again, 60 to 90 ms a level on a base of Europe, for the same result')
def k2689(c):
    import collections
    engine, _rc = _engine()
    from route_engine import airway_permissions as AP

    def edge(a, b, route, **more):
        return dict(a=a, b=b, route=route, lower=5000, upper=46000, nm=30.0, zone='LF', source_cycle='2613', **more)

    def nav_of(edges):
        nav = engine.Nav.__new__(engine.Nav)
        nav.edges = edges
        return nav

    def old_way(nav):
        g = collections.defaultdict(list)
        for e in nav.edges:
            for u, v, x in AP.directed(e, True, lambda x: True):
                g[u].append((v, x))
        return {u: list(arcs) for u, arcs in g.items()}

    edges = [edge('A', 'B', 'UN1'), edge('B', 'C', 'UN1', dir='F'), edge('C', 'D', 'UM2', dir='B'), edge('D', 'E', 'UM2', dir='FB'),
             edge('E', 'F', 'UL3', levelDirections={'F': ['odd'], 'B': ['even']}), edge('F', 'G', 'UL3', permission_error=True),
             edge('A', 'G', 'UZ4', directionFloors={'F': 9500})]
    nav = nav_of(list(edges))
    calls = []
    saved = AP.directed
    AP.directed = lambda *a: (calls.append(1), saved(*a))[1]
    try:
        first = nav.graph(None)
        once = len(calls)
        second, third = nav.graph(None), nav.graph()
        again = len(calls) - once
    finally:
        AP.directed = saved
    got = {}
    got['same arcs as before'] = (dict(first) == old_way(nav), dict(second) == old_way(nav), isinstance(first, collections.defaultdict))
    got['oriented once'] = (once, again)
    first['A'].append(('Z', {}))
    del first['B']
    first['NEW'].append(('A', {}))
    got['new lists'] = (dict(second) == old_way(nav), dict(nav.graph(None)) == old_way(nav), first['C'] is not second['C'])
    got['shared segment'] = any(x is y for (_, x), (_, y) in zip(second['E'], third['E']))
    nav.edges.append(edge('G', 'H', 'UY5'))
    grown = nav.graph(None)
    got['segment added'] = ('H' in [v for v, _ in grown.get('G', [])], dict(grown) == old_way(nav))
    nav.edges = [edges[0]]
    got['list replaced'] = dict(nav.graph(None)) == old_way(nav) == {'A': [('B', edges[0])], 'B': [('A', edges[0])]}
    nav.edges = [edges[6]]      # another list of the SAME length: its graph, never the one of the list before
    other = nav.graph(None)
    entry = next(iter(nav.__dict__['_whole_graph_cache'].values()))
    got['same length, other list'] = (dict(other) == old_way(nav) and sorted(other) == ['A', 'G'], isinstance(entry, tuple) and entry[0] is nav.edges)
    nav.release_graph_caches()
    got['released'] = nav.__dict__.get('_whole_graph_cache') == {}
    got['writers'] = _edge_writers()
    level = nav_of(list(edges))
    by_level = level.graph(330)
    want = collections.defaultdict(list)
    for e in level.edges:
        for u, v, x in AP.directed(e, True, lambda x: engine.Nav.level(x, 330)):
            want[u].append((v, x))
    got['at a level, of an airway'] = (dict(by_level) == dict(want), '_whole_graph_cache' in level.__dict__,
                                        sorted(level.graph(None, 'UM2')) == ['D', 'E'], '_whole_graph_cache' in level.__dict__)
    c.eq(got, {'same arcs as before': (True, True, True), 'oriented once': (len(edges), 0), 'new lists': (True, True, True), 'shared segment': True,
               'segment added': (True, True), 'list replaced': True, 'same length, other list': (True, True), 'released': True, 'writers': sorted(EDGE_WRITERS), 'at a level, of an airway': (True, False, True, False)},
         'the whole graph is made once per list of segments, the same arcs as before, handed out in new lists; a level or an airway is made as before',
         what='whole graph')


# ------------------------------------------------------------------------------------------------------------------- K3364 : les chemins courts de la lecture de la base
@case('K3364', 'Route engine, the short paths of the Nav build (29 Dec 2026) give the SAME answers as the former expressions, word for word: the signature and the '
      'metadata of a segment that carries no published permission (airway_permissions: no deep copy, no JSON text built), Nav.valid and Nav.segment_ok '
      '(no generator) — on ordinary, odd and hostile inputs (a `dir` that is a list, NaN, the infinite, a giant integer, booleans, empty or blank identifiers)',
      'K', static=True, tags=('route-core',),
      rule='The user, 29 Dec 2026: « continue l\'optimisation du premier calcul » ; the same Nav, the same routes (checked on a copy of a real base)')
def k3364(c):
    import copy
    import json
    import math
    engine, _ = _engine()
    from route_engine import airway_permissions as ap
    from route_engine.directions import valid_metadata

    def old_metadata(edge):
        try:
            valid = valid_metadata(edge)
        except (OverflowError, ValueError, TypeError, RecursionError):
            valid = False
        if not valid:
            return {'permission_error': True}
        return {key: copy.deepcopy(edge[key]) for key in ap.FIELDS if edge.get(key) is not None}

    def old_signature(edge):
        return json.dumps([edge.get('dir') if edge.get('dir') in ('F', 'B', 'FB') else None, old_metadata(edge)], sort_keys=True)

    def old_valid(p):
        return all(isinstance(p.get(k), (int, float)) for k in ['lat', 'lon']) and -90 <= p['lat'] <= 90 and -180 <= p['lon'] <= 180

    def old_segment_ok(w):
        if not isinstance(w, dict) or not isinstance(w.get('route'), str) or not w['route'].strip():
            return False
        return all(isinstance(w.get(k), dict) and isinstance(w[k].get('id'), str) and w[k]['id'].strip() and old_valid(w[k]) for k in ('a', 'b'))
    dirs = ['F', 'B', 'FB', None, 'X', '', ['F'], 7, True]
    extra = [{}, {'levelDirections': None, 'directionFloors': None, 'directionBands': None}, {'levelDirections': {'F': ['odd']}}, {'directionFloors': {'B': 50}},
             {'directionBands': {'F': {'lower': 5, 'upper': 4}}}, {'levelDirections': False}, {'directionFloors': {}}, {'directionBands': 0}]
    edges = [dict(x, **({} if d is None else {'dir': d})) for d in dirs for x in extra]
    sig = [(e, old_signature(e), ap.signature(e)) for e in edges if old_signature(e) != ap.signature(e)]
    meta = [(e, old_metadata(e), ap.metadata(e)) for e in edges if old_metadata(e) != ap.metadata(e)]
    values = [0, 1.5, -90, 90, 90.0001, -180, 180, 181, math.nan, math.inf, -math.inf, 10 ** 400, True, False, None, '1', [1]]
    points = [{'lat': a, 'lon': b} for a in values for b in values] + [{}, {'lat': 1}, {'lon': 1}]
    valid = [p for p in points if old_valid(p) != engine.Nav.valid(p) or type(engine.Nav.valid(p)) is not bool]
    ends = [None, {}, {'id': 'A'}, {'id': ' ', 'lat': 1, 'lon': 1}, {'id': 5, 'lat': 1, 'lon': 1}, {'id': 'A', 'lat': 1, 'lon': 1}, {'id': 'B', 'lat': math.nan, 'lon': 1},
            {'id': 'C', 'lat': 91, 'lon': 1}, {'id': 'D', 'lat': True, 'lon': 2}, [1]]
    segs = [{'route': r, 'a': a, 'b': b} for r in ('UN1', ' ', '', 3, None) for a in ends for b in ends] + [None, [], 'UN1', {'a': ends[5], 'b': ends[5]}]
    seg = [w for w in segs if old_segment_ok(w) != engine.Nav.segment_ok(w) or type(engine.Nav.segment_ok(w)) is not bool]
    from route_engine import geo, nat_layer      # Sécurisation (29 Dec 2026): a node with coordinates that are not finite has no cell, never an error of math.floor

    class Nav:
        nodes = {'A': {'lat': 50.0, 'lon': -20.0}, 'B': {'lat': 51.0, 'lon': -21.0}, 'N': {'lat': math.nan, 'lon': -20.0}, 'M': {'lat': 50.5, 'lon': math.nan}}
    try:
        pts = nat_layer.units_of(Nav, set(Nav.nodes), {})
        odd = [nat_layer.nearest(Nav, k, pts, geo.nm) for k in ('A', 'N', 'M')]
    except (ValueError, OverflowError) as e:
        odd = repr(e)
    c.eq(odd, [[(geo.nm(Nav.nodes['A'], Nav.nodes['B']), 'B')], [], []],
         'a node that is not finite: no error, never a link (as with the former band of latitude)', what='not finite')
    c.eq({'signature': sig[:2], 'metadata': meta[:2], 'valid': valid[:2], 'segment_ok': seg[:2]}, {'signature': [], 'metadata': [], 'valid': [], 'segment_ok': []},
         f'the same answers as the former expressions ({len(edges)} segments, {len(points)} points, {len(segs)} segments to place), always a boolean', what='same answers')


@case('K3264', 'installer_bibliotheques (tools/install_libs.py): a Python WITHOUT pip is said before anything is offered or run — the sentence of the system (the package « python3-pip » on Linux and elsewhere; python.org with « pip » ticked, or a Python that includes it, on Windows; the one of python.org or of Homebrew on macOS; an environment created again with pip in a virtual environment), in four languages, in the banner; no question, no pip, even with --dry-run; the exit code is 3 (not 1, not 2); a group with nothing to install says nothing about pip; with --propose the sentence replaces the question ONCE, written as a mark of its own (never as a refusal: « will not be offered again » is said for a real refusal only), then silence while pip is missing, and the day pip is there the normal offer is made, once; the launcher starts anyway; the probe is the one of the installation (same interpreter, -P, a clean environment), and a probe that does not answer says nothing',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 30 Dec 2026 (the Farm\'s run on Fedora 44): without pip the pilot read « No module named pip » in English, then « read the pip lines above », which do not exist')
def k3264(c):
    import importlib
    import subprocess
    import tempfile
    import types
    sys.path.insert(0, str(ROOT / 'tools'))
    IL = importlib.import_module('install_libs')
    OL = importlib.import_module('optional_libs')
    names = [p[0] for g in OL.load() for p in g['packages']]
    gone = {n: None for n in names}
    ok = {'pypdf': '6.21.4', 'pdfplumber': '0.11.10', 'Pillow': '13.0.0', 'pdfminer.six': '20260107', 'pypdfium2': '5.15.2', 'rapidocr-onnxruntime': None}

    def play(lang='fr', pip=False, platform='linux', argv=(), have=gone, venv=False, version=(3, 12, 8)):
        out, runs, asked = [], [], []
        old = IL.in_venv
        IL.in_venv = lambda: venv
        try:
            code = IL.main(['--lang', lang, *argv], run=lambda *a, **k: runs.append(a) or types.SimpleNamespace(returncode=0), ask=lambda q: asked.append(q) or 'o', out=out.append,
                           have_of=lambda n: have, admin=False, version=version, managed=False, pip_of=lambda: pip, platform=platform)
        finally:
            IL.in_venv = old
        return code, '\n'.join(out), runs, asked

    SENT = {
        'posix': ['Ce Python n’a pas pip, l’outil qui installe les bibliothèques. Installez le paquet « python3-pip » de votre système, puis relancez.',
                  'This Python has no pip, the tool that installs the libraries. Install the “python3-pip” package of your system, then run this again.',
                  'Dieses Python hat kein pip, das Werkzeug, das die Bibliotheken installiert. Installieren Sie das Paket „python3-pip“ Ihres Systems und starten Sie dann erneut.',
                  'Este Python no tiene pip, la herramienta que instala las bibliotecas. Instale el paquete «python3-pip» de su sistema y vuelva a lanzarlo.'],
        'windows': ['Ce Python n’a pas pip, l’outil qui installe les bibliothèques. Réinstallez Python depuis python.org avec pip, ou utilisez un Python qui l’inclut, puis relancez.'],
        'mac': ['Ce Python n’a pas pip, l’outil qui installe les bibliothèques. Utilisez un Python qui l’inclut (celui de python.org ou celui de Homebrew), puis relancez.'],
        'venv': ['Cet environnement virtuel n’a pas pip, l’outil qui installe les bibliothèques. Recréez-le avec pip, puis relancez.'],
    }
    got = {}
    for i, lang in enumerate(('fr', 'en', 'de', 'es')):
        code, text, runs, asked = play(lang)
        got['posix ' + lang] = (code, SENT['posix'][i] in text, '!! ' in text, runs, asked)
    for name, kw in (('windows', {'platform': 'win32'}), ('mac', {'platform': 'darwin'}), ('venv', {'venv': True})):
        code, text, runs, asked = play(**kw)
        got[name] = (code, SENT[name][0] in text, runs, asked)
    code, text, runs, asked = play(argv=('--dry-run',))
    got['dry-run'] = (code, SENT['posix'][0] in text, runs, asked, 'pip' in text.lower().replace(SENT['posix'][0].lower(), '').replace('python3-pip', ''))
    code, text, runs, asked = play(pip=True)
    got['pip here'] = (code != IL.NO_PIP, len(runs) > 0, len(asked) > 0, any(x in text for x in SENT['posix']))
    code, text, runs, asked = play(have=ok, version=(3, 13, 1))
    got['nothing to install'] = (code, any(x in text for x in SENT['posix']), runs, asked)
    # --propose: the sentence replaces the question, once; the refusal is written; the launcher starts anyway
    with tempfile.TemporaryDirectory() as td:
        state = os.path.join(td, 'libs_declined')

        def offer(**kw):
            out, runs, asked = [], [], []
            code = IL.propose(lang='fr', ask=lambda q: asked.append(q) or 'o', out=out.append, have_of=lambda n: gone, run=lambda *a, **k: runs.append(a), admin=False, version=(3, 12, 8),
                              managed=False, tty=True, state=state, wait=5, platform='linux', **kw)
            return code, '\n'.join(out), runs, asked
        code, text, runs, asked = offer(pip_of=lambda: False)
        got['propose'] = (code, SENT['posix'][0] in text, 'ne sera pas refaite' in text, runs, asked, os.path.lexists(state), os.path.lexists(os.path.join(td, 'libs_nopip')))
        code, text, runs, asked = offer(pip_of=lambda: False)
        got['propose again'] = (code, text, runs, asked, os.path.lexists(state))
        code, text, runs, asked = offer(pip_of=lambda: True)      # the day pip is there: the normal offer, once, as if nothing had been said
        got['propose with pip'] = (code, 'Il manque des bibliothèques Python pour lire les cartes PDF' in text, SENT['posix'][0] in text, len(asked), len(runs), os.path.lexists(state))
    # the probe: the one of the installation, said by a clear answer only
    seen = []
    real = IL.subprocess.run

    def fake(code):
        def f(cmd, **kw):
            seen.append((cmd, kw))
            if isinstance(code, BaseException):
                raise code
            return types.SimpleNamespace(returncode=code)
        return f
    answers = {}
    try:
        for label, code in (('absent', IL.NO_PIP), ('present', 0), ('other code', 1), ('delay', subprocess.TimeoutExpired('x', 30)), ('system error', OSError('no'))):
            IL.subprocess.run = fake(code)
            answers[label] = IL.pip_present(py='PY', version=(3, 12, 8), env={'PYTHONPATH': 'x', 'PATH': 'p'})
        IL.subprocess.run = fake(0)
        IL.pip_present(py='PY', version=(3, 10, 1), env={})
    finally:
        IL.subprocess.run = real
    got['probe'] = (answers, seen[0][0][:2], seen[0][0][-2], 'PYTHONPATH' in seen[0][1]['env'], seen[0][1]['env'].get('PATH'), seen[-1][0][:2])
    rc = real([sys.executable, '-P', '-c', IL.PIP_PROBE], capture_output=True).returncode
    import importlib.util
    got['probe is real'] = rc == (0 if importlib.util.find_spec('pip') else IL.NO_PIP)
    got['four languages'] = {k: all(len(IL.M[k]) == 4 and all(isinstance(x, str) and 'pip' in x and x.strip() for x in IL.M[k]) for _ in (0,)) for k in ('no_pip_posix', 'no_pip_windows', 'no_pip_mac', 'no_pip_venv')}
    got['code'] = IL.NO_PIP
    c.eq(got, {
        'posix fr': (3, True, True, [], []), 'posix en': (3, True, True, [], []), 'posix de': (3, True, True, [], []), 'posix es': (3, True, True, [], []),
        'windows': (3, True, [], []), 'mac': (3, True, [], []), 'venv': (3, True, [], []),
        'dry-run': (3, True, [], [], False),
        'pip here': (True, True, True, False),
        'nothing to install': (0, False, [], []),
        'propose': (0, True, False, [], [], False, True),
        'propose again': (0, '', [], [], False),
        'propose with pip': (0, True, False, 1, 1, False),
        'probe': ({'absent': False, 'present': True, 'other code': True, 'delay': True, 'system error': True}, ['PY', '-P'], '-c', False, 'p', ['PY', '-c']),
        'probe is real': True,
        'four languages': {'no_pip_posix': True, 'no_pip_windows': True, 'no_pip_mac': True, 'no_pip_venv': True},
        'code': 3,
    }, 'a Python without pip is said, in the language and the words of the system, before any question or pip; the exit code is 3', what='the pip-less Python')


@case('K3261', 'Report bridge: a record deleted by a batch of the launcher (cr/reports/<year>/<id>.json) takes its copy out of the registry cr/missions.yaml (tools/report_bridge.py `remove`, then the next pass of the bridge) — read BEFORE the deletion; an absent or unreadable file retires nothing; an entry the V2 changed, an entry of the old pages and an entry whose key another V3 record still carries stay (and the bridge says it); the last entry leaves `missions: []`; an unreadable registry is never rewritten and the deletion waits for the next pass; the other entries keep their text word for word',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 30 Dec 2026 (the Relais, report.8 « supprimer un compte rendu »): the bridge copied every V3 record into the registry and never removed anything: a deleted record stayed in My flights through its copy and its number stayed taken')
def k3261(c):
    import json
    import tempfile
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import report_bridge as RB

    def fiche(n, date='2026-09-23', **extra):
        return {'schema': 'sog-report/1', 'updated_at': '2026-10-22T08:00:00.000Z', 'by': 'TST', 'schemaVersion': 2, 'family': 'HEMS',
                'metadata': {'missionId': f'CRM-A{n:02d}-0', 'date': date, 'reportedBy': 'RBR'}, 'remarks': {'observations': f'fiche {n}'}, **extra}

    def put(d, rel, v):
        full = os.path.join(d, *rel.split('/'))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'w', encoding='utf-8', newline='').write(v if isinstance(v, str) else json.dumps(v))
        return full

    def ids(d):
        return [m['metadata']['missionId'] for m in RB.load(open(os.path.join(d, 'cr', 'missions.yaml'), encoding='utf-8').read())['missions']]

    def drop(d, n, year='2026'):
        rel = f'cr/reports/{year}/CRM-A{n:02d}-0.json'
        RB.remove(d, rel, os.path.join(d, *rel.split('/')))
        return RB.bridge(d)

    got = {}
    with tempfile.TemporaryDirectory() as d:
        for n in (1, 2, 3):
            put(d, f'cr/reports/2026/CRM-A{n:02d}-0.json', fiche(n))
        RB.bridge(d)
        reg = os.path.join(d, 'cr', 'missions.yaml')
        before = open(reg, encoding='utf-8', newline='').read()
        got['joined'] = ids(d)
        r = drop(d, 2)
        got['removed'] = (r.get('removed'), r.get('error'), r.get('note'), ids(d), os.path.exists(os.path.join(d, 'cr', 'reports', '2026', 'CRM-A02-0.json')))
        after = open(reg, encoding='utf-8', newline='').read()
        got['others word for word'] = [b in after for b in before.split('  - schemaVersion: 2\n')[1:] if 'CRM-A02-0' not in b]
        got['again'] = RB.bridge(d)
        # absent file: the same error as os.remove, nothing retained
        try:
            RB.remove(d, 'cr/reports/2026/CRM-A09-0.json', os.path.join(d, 'cr', 'reports', '2026', 'CRM-A09-0.json'))
            miss = 'no error'
        except FileNotFoundError:
            miss = 'FileNotFoundError'
        got['absent'] = (miss, dict(RB.FORGET))
        # unreadable record: deleted, retires nothing
        put(d, 'cr/reports/2026/CRM-A03-0.json', '{ not json')
        r = drop(d, 3)
        got['unreadable'] = (ids(d), r.get('removed'), dict(RB.FORGET))
    with tempfile.TemporaryDirectory() as d:
        # the V2 changed the entry: it stays, the console says it
        for n in (1, 2):
            put(d, f'cr/reports/2026/CRM-A{n:02d}-0.json', fiche(n))
        RB.bridge(d)
        reg = os.path.join(d, 'cr', 'missions.yaml')
        t = open(reg, encoding='utf-8', newline='').read().replace('observations: "fiche 2"', 'observations: "changée par la V2"')
        open(reg, 'w', encoding='utf-8', newline='').write(t)
        r = drop(d, 2)
        got['v2 changed'] = (ids(d), r.get('removed'), 'CRM-A02-0' in (r.get('note') or ''), dict(RB.FORGET))
        # an old-pages entry without a V3 record: a deletion elsewhere never touches it
        t = open(reg, encoding='utf-8', newline='').read()
        open(reg, 'w', encoding='utf-8', newline='').write(t.rstrip('\n') + '\n  - schemaVersion: 2\n    family: "HEMS"\n    metadata:\n      missionId: "OLD-1"\n      date: "2026-01-01"\n')
        r = drop(d, 1)
        got['old pages'] = (ids(d), r.get('removed'))
    with tempfile.TemporaryDirectory() as d:
        # another V3 record carries the same key: the entry stays
        put(d, 'cr/reports/2026/CRM-A01-0.json', fiche(1))
        put(d, 'cr/reports/2026/copie.json', fiche(1))
        RB.bridge(d)
        r = drop(d, 1)
        got['same key'] = (ids(d), r.get('removed'))
        # the last record: the registry keeps `missions: []` and reads back
        rel = 'cr/reports/2026/copie.json'
        RB.remove(d, rel, os.path.join(d, *rel.split('/')))
        r = RB.bridge(d)
        text = open(os.path.join(d, 'cr', 'missions.yaml'), encoding='utf-8').read()
        got['last'] = (r.get('removed'), r.get('error'), RB.load(text)['missions'], 'missions: []' in text)
    with tempfile.TemporaryDirectory() as d:
        # a registry the bridge cannot read is never rewritten; the deletion waits for the next pass
        for n in (1, 2):
            put(d, f'cr/reports/2026/CRM-A{n:02d}-0.json', fiche(n))
        RB.bridge(d)
        reg = os.path.join(d, 'cr', 'missions.yaml')
        good = open(reg, encoding='utf-8', newline='').read()
        open(reg, 'w', encoding='utf-8', newline='').write('missions:\n  - a: |\n      x\n')
        r = drop(d, 2)
        got['unreadable registry'] = (bool(r.get('error')), open(reg, encoding='utf-8', newline='').read().startswith('missions:\n  - a: |'), len(RB.FORGET))
        open(reg, 'w', encoding='utf-8', newline='').write(good)
        r = RB.bridge(d)
        got['then'] = (r.get('removed'), ids(d), len(RB.FORGET))
        # a file that is not a record of cr/reports retires nothing
        put(d, 'cr/autre.json', fiche(1))
        RB.remove(d, 'cr/autre.json', os.path.join(d, 'cr', 'autre.json'))
        got['elsewhere'] = (len(RB.FORGET), os.path.exists(os.path.join(d, 'cr', 'autre.json')))
    with tempfile.TemporaryDirectory() as d:
        # a record comes from another workstation: its key never reaches the console with a control character, and stays short
        for fam in ('H\n::FAKE LINE\x1b[31m\u2028x', 'F' * 5000):
            put(d, 'cr/reports/2026/CRM-A01-0.json', {**fiche(1), 'family': fam})
            RB.bridge(d)
            reg = os.path.join(d, 'cr', 'missions.yaml')
            t = open(reg, encoding='utf-8', newline='').read()
            open(reg, 'w', encoding='utf-8', newline='').write(t.replace('observations: "fiche 1"', 'observations: "changée par la V2"'))
            note = drop(d, 1).get('note') or ''
            got['note ' + fam[:1]] = (len(note.split(' : gardée : ')[-1]) <= RB.NOTE_LEN, [ch for ch in note if ord(ch) < 32 or 0x7F <= ord(ch) <= 0x9F or ch in '\u2028\u2029'], ' : gardée : ' in note)
        # a record over 256 KiB is not held: its deletion retires nothing (and nothing stays in memory)
        put(d, 'cr/reports/2026/CRM-A04-0.json', fiche(4, remarks={'observations': 'x' * (300 << 10)}))
        RB.bridge(d)
        r = drop(d, 4)
        got['big'] = (r.get('removed'), 'CRM-A04-0' in ids(d), dict(RB.FORGET))
    key = lambda n: f'HEMS|CRM-A{n:02d}-0|2026-09-23'
    c.eq(got, {
        'joined': ['CRM-A01-0', 'CRM-A02-0', 'CRM-A03-0'],
        'removed': ([key(2)], None, None, ['CRM-A01-0', 'CRM-A03-0'], False),
        'others word for word': [True, True],
        'again': {'changed': [], 'added': []},
        'absent': ('FileNotFoundError', {}),
        'unreadable': (['CRM-A01-0', 'CRM-A03-0'], None, {}),
        'v2 changed': (['CRM-A01-0', 'CRM-A02-0'], None, True, {}),
        'old pages': (['CRM-A02-0', 'OLD-1'], [key(1)]),
        'same key': (['CRM-A01-0'], None),
        'last': ([key(1)], None, [], True),
        'unreadable registry': (True, True, 1),
        'then': ([key(2)], ['CRM-A01-0'], 0),
        'elsewhere': (0, False),
        'note H': (True, [], True),
        'note F': (True, [], True),
        'big': (None, True, {}),
    }, 'the deleted record takes its entry out, once and only that one; nothing else moves', what='the registry after a deletion')


@case('K3262', 'Report bridge: the track of a flight (`measured.track`, points [lat, lon, alt] written by « Garder ce vol ») never enters the registry cr/missions.yaml (tools/report_bridge.py `entry_of`, NEVER) — the rest of `measured` is copied as before; a track alone leaves no empty `measured`; a changed track alone does not rewrite the registry; a deletion still takes the entry out; the record itself keeps its track; a `measured` that is not a table is left alone',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 30 Dec 2026 (the Ergonomist, accepted condition of Sécurisation): the bridge copies a whole record but schema, updated_at and by — the track would be doubled in the registry and could stay there after « Retirer » or after the record is deleted')
def k3262(c):
    import json
    import tempfile
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import report_bridge as RB

    track = [[43.0 + i / 1000, 5.0 + i / 1000, 1000 + 10 * i] for i in range(100)]

    def fiche(n, **extra):
        return {'schema': 'sog-report/1', 'updated_at': '2026-10-22T08:00:00.000Z', 'by': 'TST', 'schemaVersion': 2, 'family': 'HEMS',
                'metadata': {'missionId': f'CRM-A{n:02d}-0', 'date': '2026-09-23', 'reportedBy': 'RBR'}, 'remarks': {'observations': f'fiche {n}'}, **extra}

    def put(d, rel, v):
        full = os.path.join(d, *rel.split('/'))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'w', encoding='utf-8', newline='').write(json.dumps(v))
        return full

    def registry(d):
        return RB.load(open(os.path.join(d, 'cr', 'missions.yaml'), encoding='utf-8').read())['missions']

    got = {}
    with tempfile.TemporaryDirectory() as d:
        put(d, 'cr/reports/2026/CRM-A01-0.json', fiche(1, measured={'fuelKg': 34.5, 'from': '2026-09-23T08:00:00Z', 'track': track}))
        put(d, 'cr/reports/2026/CRM-A02-0.json', fiche(2, measured={'track': track}))
        put(d, 'cr/reports/2026/CRM-A03-0.json', fiche(3, measured='texte'))
        put(d, 'cr/reports/2026/CRM-A04-0.json', fiche(4, measured={'fuelKg': 10.0}))
        r = RB.bridge(d)
        reg = os.path.join(d, 'cr', 'missions.yaml')
        text = open(reg, encoding='utf-8', newline='').read()
        by = {m['metadata']['missionId']: m for m in registry(d)}
        got['added'] = (len(r['added']), r.get('error'))
        got['measured kept without the track'] = by['CRM-A01-0'].get('measured')
        got['track alone'] = ('measured' in by['CRM-A02-0'], by['CRM-A02-0'].get('remarks'))
        got['not a table'] = by['CRM-A03-0'].get('measured')
        got['no track'] = by['CRM-A04-0'].get('measured')
        got['registry text'] = ('track' in text, '43.0' in text, len(text) < 4000)
        got['record keeps its track'] = json.load(open(os.path.join(d, 'cr', 'reports', '2026', 'CRM-A01-0.json')))['measured']['track'] == track
        got['again'] = RB.bridge(d)
        # the track changes, the rest does not: the registry is not rewritten
        before = open(reg, encoding='utf-8', newline='').read()
        put(d, 'cr/reports/2026/CRM-A01-0.json', fiche(1, measured={'fuelKg': 34.5, 'from': '2026-09-23T08:00:00Z', 'track': track[:50]}))
        r = RB.bridge(d)
        got['track changed'] = (r.get('changed'), r.get('added'), open(reg, encoding='utf-8', newline='').read() == before)
        # a deletion takes the entry out, as before
        rel = 'cr/reports/2026/CRM-A01-0.json'
        RB.remove(d, rel, os.path.join(d, *rel.split('/')))
        r = RB.bridge(d)
        got['deleted'] = (r.get('removed'), r.get('note'), sorted(m['metadata']['missionId'] for m in registry(d)))
    key = lambda n: f'HEMS|CRM-A{n:02d}-0|2026-09-23'
    c.eq(got, {
        'added': (4, None),
        'measured kept without the track': {'fuelKg': 34.5, 'from': '2026-09-23T08:00:00Z'},
        'track alone': (False, {'observations': 'fiche 2'}),
        'not a table': 'texte',
        'no track': {'fuelKg': 10.0},
        'registry text': (False, False, True),
        'record keeps its track': True,
        'again': {'changed': [], 'added': []},
        'track changed': ([], [], True),
        'deleted': ([key(1)], None, ['CRM-A02-0', 'CRM-A03-0', 'CRM-A04-0']),
    }, 'the track stays in the record: the registry keeps the rest of the record and nothing of the track', what='the registry after a record with a track')


@case('K3263', 'Mission editor (shared/mission_edit.js): « Retour au reporting » and the end of « Supprimer cette mission » go to the address the draft kept only when it is an http(s) page of the SAME site (resolved against the page); any other value — a `javascript:` or `data:` or `blob:` address in any case or with blanks, another site, another scheme of the same host, a protocol-relative address, an address that is not text, no address — goes to the reporting page of the generator; on a page opened from a file, an http(s) address is no return either',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 30 Dec 2026 (Sécurisation, relayed): `location.href = draft.returnUrl || reportingPage` followed an address read from a draft of the browser storage, which any page of the site can write: a `javascript:` address would run in the page')
def k3263(c):
    import json
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path
    from lib import Skip
    node = shutil.which('node')
    if not node:
        raise Skip('node is not here')
    script = r"""const fs=require('fs'),vm=require('vm');
const src=fs.readFileSync(process.argv[2],'utf8'),cases=JSON.parse(process.argv[3]);
function run(page,returnUrl){
  const handlers={},els={};
  const el=id=>els[id]||(els[id]={id,textContent:'',addEventListener:(t,f)=>{(handlers[id]=handlers[id]||{})[t]=f},click(){},focus(){},querySelector:()=>null,prepend(){},append(){},dispatchEvent(){}});
  const form=el('missionForm');
  const draft=JSON.stringify({kind:'hems',index:0,configKey:'',record:{missionId:'M1'},returnUrl});
  const location={href:page.href,origin:page.origin,pathname:page.pathname,search:'?edit=1'};
  const ctx={document:{getElementById:el,createElement:()=>({}),readyState:'complete'},location,URL,URLSearchParams,Event:class{},
    localStorage:{getItem:()=>draft,setItem(){},removeItem(){}},addEventListener(){},TextDecoder,atob,Uint8Array,Date,JSON,Object,String,Array,console};
  ctx.window=ctx;vm.createContext(ctx);vm.runInContext(src,ctx,{filename:'mission_edit.js'});
  const before=location.href;handlers.backToReportingBtn.click();return location.href===before?'(stayed)':location.href;}
const web={href:'https://x.test/DEFA/HEMS/hems_mission.html?edit=1',origin:'https://x.test',pathname:'/DEFA/HEMS/hems_mission.html'};
const file={href:'file:///C:/DEFA/HEMS/hems_mission.html?edit=1',origin:'null',pathname:'/C:/DEFA/HEMS/hems_mission.html'};
console.log(JSON.stringify(cases.map(([k,page,u])=>[k,run(page==='file'?file:web,u)])));"""
    values = [
        ['same page', 'web', 'https://x.test/DEFA/HEMS/hems_medevac_reporting.html?a=1#b'],
        ['relative', 'web', 'hems_medevac_reporting.html'],
        ['javascript', 'web', 'javascript:alert(document.cookie)'],
        ['javascript upper', 'web', 'JaVaScRiPt:alert(1)'],
        ['javascript blank', 'web', '  \tjavascript:alert(1)'],
        ['data', 'web', 'data:text/html,<script>alert(1)</script>'],
        ['blob', 'web', 'blob:https://x.test/0000'],
        ['other site', 'web', 'https://evil.test/DEFA/HEMS/hems_medevac_reporting.html'],
        ['other scheme', 'web', 'http://x.test/DEFA/HEMS/hems_medevac_reporting.html'],
        ['protocol-relative', 'web', '//evil.test/x'],
        ['other port', 'web', 'https://x.test:8443/x'],
        ['empty', 'web', ''],
        ['none', 'web', None],
        ['number', 'web', 42],
        ['object', 'web', {'toString': 'javascript:alert(1)'}],
        ['file page, web address', 'file', 'https://x.test/DEFA/HEMS/hems_medevac_reporting.html'],
        ['file page, file address', 'file', 'file:///C:/DEFA/HEMS/hems_medevac_reporting.html'],
    ]
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'probe.js'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), str(ROOT / 'shared' / 'mission_edit.js'), json.dumps(values)], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(out.returncode == 0, out.stderr[-400:], 'the page script runs in node on a stub of the page')
    got = dict(json.loads(out.stdout))
    home = 'hems_medevac_reporting.html'
    c.eq(got, {
        'same page': 'https://x.test/DEFA/HEMS/hems_medevac_reporting.html?a=1#b',
        'relative': 'https://x.test/DEFA/HEMS/hems_medevac_reporting.html',
        'javascript': home, 'javascript upper': home, 'javascript blank': home, 'data': home, 'blob': home,
        'other site': home, 'other scheme': home, 'protocol-relative': home, 'other port': home,
        'empty': home, 'none': home, 'number': home, 'object': home,
        'file page, web address': home, 'file page, file address': home,
    }, 'only an http(s) page of the same site is a return address; everything else is the reporting page', what='where « Retour au reporting » goes')


@case('K3265', 'The credit written into the README of the dispos package (tools/publish_dist.py MODULES) names the suite as LICENSE.md does — « X-Plane Web Suite (SOG Virtual) », edited by ASR, same repository address — and no longer says « DEFA Virtual »',
      'K', static=True, tags=('launcher',),
      rule='BUGS, 30 Dec 2026 (the Relais, user word: « defa virtual disparaît partout », except the company site contact): the credit line was the only line of the purge that leaves a station, and it did not agree with the attribution validated in LICENSE.md')
def k3265(c):
    import importlib
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        P = importlib.import_module('publish_dist')
    finally:
        sys.path.pop(0)
    readme = ' '.join(P.MODULES['dispos']['readme'].split())
    lic = ' '.join((ROOT / 'LICENSE.md').read_text(encoding='utf-8').split())
    name, who, url = 'X-Plane Web Suite (SOG Virtual)', 'ASR', 'https://framagit.org/asr/flight_planner'
    c.eq({
        'readme credit': f'From {name}, edited by {who}, <{url}>.' in readme,
        'no company name': 'DEFA' not in readme,
        'licence names the same': all(x in lic for x in (name, who, url)),
    }, {'readme credit': True, 'no company name': True, 'licence names the same': True},
        'the package credit agrees with the attribution of LICENSE.md', what='the credit of the dispos package')


def _below_bench(td):
    """An invented base (ZZAA to ZZBB, one lane UH1 from 5 000 to 46 000 ft): the bench of K502, taken from the case file of the aerodromes."""
    tests = str(ROOT / 'tests' / 'v3')
    if tests not in sys.path:
        sys.path.insert(0, tests)
    from cases import aerodb
    return aerodb._sog532_bench(td, lanes=[('UH1', ['A0', 'P1', 'P2', 'P3', 'P4', 'B0'], 5000, 46000)])


@case('K2525', 'Route engine, O3 (the ergonomist, 23 Dec 2026): a route asked BELOW the floor of the airways it would use says the closed code `below-airways` (with a dash) — in the answer of the engine (`error_code`, '
      '`error_values`: the level asked and the lowest floor that connects) and on the screen (`issues[0].code`) — never the generic `no_route_at_level`; `level_matters` still reads it as a matter of level',
      'K', static=True, tags=('route', 'fra-tools'),
      rule='the ergonomist (O3): « le moteur doit pouvoir dire sous les voies : below-airways ». Invented bench of K502 (lane UH1 from 5 000 ft): FL030 is below its floor, FL150 has a route. Red before: no_route_at_level')
def k2525(c):
    import tempfile
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import plan as P, view as V
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, rad = _below_bench(td)
        template = V.to_request({'action': 'compute', 'adep': 'ZZAA', 'adest': 'ZZBB', 'fl': 30, 'date': '2026-11-09T12:00', 'enable_fra': False, 'alternatives': False, 'proposals': False})
        res = P.compute(template, data, rad, None)
        screen = V.to_view(res, template)
    primary = res['primary']
    c.eq((primary['ok'], primary.get('error_code'), primary.get('error_values')), (False, 'below-airways', {'fl': 30, 'floor_fl': 50, 'ad': 'ZZAA'}), 'FL030 under the 5 000 ft floor of the only lane: the code below-airways, the level asked, the floor that connects, and the aerodrome whose near airways start higher (K3367)', what='primary')
    c.eq((screen['issues'][0].get('code'), screen['issues'][0].get('values')), ('below-airways', {'fl': 30, 'floor_fl': 50, 'ad': 'ZZAA', 'level_free': False}), 'the screen answer says it as the other reasons (`code`, `values`), the level held', what='screen')
    c.eq(P.level_matters(primary, None)[0], True, 'a flight below the airways is a matter of level: another level may change the answer', what='level matters')


@case('K2526', 'Route engine, O3: `below-airways` is said ONLY when a level that clears the floors connects the two ends — a level ABOVE the ceiling of the lane keeps `no_route_at_level`, a level with a route has no code, '
      'and route/levels carries the code as `reason_code` on the row of the level below the airways',
      'K', static=True, tags=('route', 'fra-tools'),
      rule='the ergonomist (O3): the new code never replaces the old one where the floor is not the cause. Invented bench of K502 (lane UH1 5 000 to 46 000 ft): FL030 below, FL150 a route, FL500 above the ceiling')
def k2526(c):
    import tempfile
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import plan as P, view as V
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, rad = _below_bench(td)
        template = V.to_request({'action': 'compute', 'adep': 'ZZAA', 'adest': 'ZZBB', 'fl': 150, 'date': '2026-11-09T12:00', 'enable_fra': False, 'alternatives': False, 'proposals': False})
        levels = P.levels(template, [30, 150, 500], data, rad, None)
    rows = {r['fl']: r.get('reason_code') for r in levels['levels']}
    c.eq(rows, {30: 'below-airways', 150: None, 500: 'no_route_at_level'}, 'below the floor: below-airways; a route: no code; above the ceiling: no_route_at_level', what='levels')
    from route_engine import below_airways as BA

    class Bad:
        nodes = {'a': {'lat': 0, 'lon': 0}, 'b': {'lat': 0, 'lon': 1}}
        edges = [{'a': 'a', 'b': 'b', 'lower': float('inf'), 'upper': float('inf')}, {'a': 'a', 'b': 'b', 'lower': 9000, 'upper': float('nan')}]
    c.eq(BA.floors(Bad, 50), [], 'a bound that is not a finite number opens nothing (never an OverflowError out of generate)', what='finite')


# ------------------------------------------------------------------------------------------------------------------- K3365 : la préparation du contexte avant le premier calcul
def _warm_bench(td):
    """The invented base of K502 (ZZAA to ZZBB, one lane UH1 from 5 000 to 46 000 ft), taken from the case file of the aerodromes."""
    tests = str(ROOT / 'tests' / 'v3')
    if tests not in sys.path:
        sys.path.insert(0, tests)
    from cases import aerodb
    return aerodb._sog532_bench(td)


@case('K3365', 'Route engine, the context prepared BEFORE the first computation (plan.warm, 30 Dec 2026): it reads the Nav and the RAD of the date of the flight with the files the computation will read, '
      'and a computation that follows REUSES it (never a second context); a second call says « ready »; without a base it reads nothing (« no-base »); a computation holding the solver lock makes it answer « busy » '
      'AT ONCE and do nothing; a computation that arrives DURING the preparation waits for it and uses it, and never changes the files the preparation reads (the files of the engine are set and given back under the lock)',
      'K', static=True, tags=('route', 'fra-tools'),
      rule='the user (29 Dec 2026): « aucun frein au premier calcul auto de la route » ; the relay\'s conditions: a computation that arrives during the preparation waits for it and uses it, the preparation never delays a gesture, '
           'its failure is silent, without a base it does nothing, a changed base makes the context stale. Red before: plan.warm does not exist, and plan.compute set the files of the engine BEFORE taking the lock')
def k3365(c):
    import tempfile
    import threading
    import time
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import engine as E, fra as F, nav_data as ND, plan as P, view as V, results_cache as RC
    c.eq(callable(getattr(P, 'warm', None)), True, 'plan.warm exists', what='warm')
    if not callable(getattr(P, 'warm', None)):
        return
    real_zones = ND.zones
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, rad = _warm_bench(td)
        req = V.to_request({'action': 'compute', 'adep': 'ZZAA', 'adest': 'ZZBB', 'fl': 150, 'date': '2026-11-09T12:00', 'enable_fra': False, 'alternatives': False, 'proposals': False})
        P.drop_contexts()
        try:
            built = P.CONTEXT_STATS['built']
            c.eq(P.warm(data, rad, None, '2026-11-09'), {'ok': True, 'warm': 'built'}, 'the first preparation reads the context', what='first')
            c.eq((E.DATA_DIR, E.RAD_FILE, F.FRA_FILE), (None, None, None), 'the files of the engine are given back after it', what='files after')
            c.eq(P.warm(data, rad, None, '2026-11-09'), {'ok': True, 'warm': 'ready'}, 'a second preparation finds it ready', what='second')
            res = P.compute(req, data, rad, None)
            c.eq((res['primary']['ok'], P.CONTEXT_STATS['built'] - built), (True, 1), 'the computation of the same date reuses the prepared context: one context read in all', what='reused')
            empty = os.path.join(td, 'empty')
            os.makedirs(empty, exist_ok=True)
            c.eq((P.warm(empty, rad, None, '2026-11-09'), P.CONTEXT_STATS['built'] - built), ({'ok': True, 'warm': 'no-base'}, 1), 'without a base nothing is read', what='no base')
            # a computation holds the lock: « busy » at once
            held, free = threading.Event(), threading.Event()
            def hold():
                with P.SOLVER_LOCK:
                    held.set()
                    free.wait(10)
            t = threading.Thread(target=hold, daemon=True)
            t.start()
            held.wait(10)
            began = time.perf_counter()
            said = P.warm(data, rad, None, '2026-11-10')
            waited = time.perf_counter() - began
            free.set()
            t.join(10)
            c.eq((said, waited < 1.0, P.CONTEXT_STATS['built'] - built), ({'ok': True, 'warm': 'busy'}, True, 1), 'a computation holds the lock: « busy » at once, nothing read', what='busy')
            # a computation that arrives during the preparation: it waits, uses the context, never changes the files the preparation reads
            P.drop_contexts()
            built = P.CONTEXT_STATS['built']
            inside, go, seen = threading.Event(), threading.Event(), {}
            def slow_zones(*a, **k):      # the first read of the Nav (its zones), made after a wait
                inside.set()
                go.wait(10)
                seen['files'] = (E.DATA_DIR, E.RAD_FILE, F.FRA_FILE)
                return real_zones(*a, **k)
            ND.zones = slow_zones
            out = {}
            w = threading.Thread(target=lambda: out.__setitem__('warm', P.warm(data, rad, None, '2026-11-09')), daemon=True)
            w.start()
            inside.wait(10)
            other = os.path.join(td, 'other_rad.json.gz')      # the same book under another name: a call that brings other files than the preparation's
            with open(rad, 'rb') as f, open(other, 'wb') as g:
                g.write(f.read())
            cmp = threading.Thread(target=lambda: out.__setitem__('compute', P.compute(req, data, other, None)), daemon=True)
            sig = threading.Thread(target=lambda: out.__setitem__('sig', RC.signature(data, other, None)), daemon=True)
            cmp.start()
            sig.start()
            time.sleep(0.3)
            c.eq(('compute' in out, 'sig' in out), (False, False), 'the computation and the signature wait while the preparation reads', what='they wait')
            go.set()
            w.join(30)
            cmp.join(60)
            sig.join(30)
            ND.zones = real_zones
            c.eq(seen.get('files'), (data, rad, None), 'the files the preparation reads are its own, never those of a call that arrived meanwhile', what='files kept')
            c.eq((out.get('warm'), out.get('compute', {}).get('primary', {}).get('ok'), P.CONTEXT_STATS['built'] - built), ({'ok': True, 'warm': 'built'}, True, 1), 'the computation used the prepared context: one context read', what='one context')
            c.eq((E.DATA_DIR, E.RAD_FILE, F.FRA_FILE), (None, None, None), 'the files of the engine are given back at the end', what='files at the end')
        finally:
            ND.zones = real_zones
            P.drop_contexts()


@case('K3366', 'Launcher, route/warm (30 Dec 2026): the verb that prepares the context of the first computation takes the date of the flight ONLY (any other field, a date that cannot be read or longer than 40 characters: refused 400); '
      'it is a pure read beside any job (PARALLEL and READ_ONLY, in the client list too), it writes nothing under data/, says « built » then « ready » on a base, « no-base » without one, « skipped » while a merge waits in data/ or while a job that can write what the Nav reads holds the place',
      'K', static=True, tags=('route', 'launcher'),
      rule='the relay\'s conditions (29 Dec 2026): the preparation never delays a gesture (a read beside the job, never the place), its failure is silent, without a base it does nothing. Red before: the verb does not exist')
def k3366(c):
    import tempfile
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    from cases import aerodb
    RJ = aerodb._regen()
    c.eq(('route', 'warm') in RJ.REGISTRY, True, 'route/warm is a verb of the launcher', what='verb')
    if ('route', 'warm') not in RJ.REGISTRY:
        return
    fn, check = RJ.REGISTRY[('route', 'warm')]
    c.eq([check(a) for a in ({}, {'date': '2026-11-09'}, {'date': '2026-11-09T12:00'}, {'date': 'demain'}, {'date': 20261109}, {'date': '2' * 41}, {'fl': 150}, {'date': '2026-11-09', 'adep': 'ZZAA'}, [])],
         [{}, {'date': '2026-11-09'}, {'date': '2026-11-09T12:00'}, None, None, None, None, None, None], 'the date of the flight only, readable, bounded', what='arguments')
    c.eq((('route', 'warm') in RJ.PARALLEL, ('route', 'warm') in RJ.READ_ONLY, ('route', 'warm') in RJ.SIDE | RJ.BACKGROUND), (True, True, False), 'a pure read beside any job, never the place', what='lanes')
    client = (ROOT / 'frame' / 'lib' / 'launcher.js').read_text(encoding='utf-8')
    c.ok("'route/warm'" in client, '', 'the client list of reads names it (K1461)')

    def tree(root):
        return sorted((os.path.relpath(os.path.join(d, f), root), os.path.getsize(os.path.join(d, f))) for d, _s, fs in os.walk(root) for f in fs)
    from route_engine import plan as P
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, _rad = _warm_bench(td)
        ctx = {'data': data}
        P.drop_contexts()
        try:
            before = tree(data)
            first = fn(RJ.Job('route', 'warm', {}), {'date': '2026-11-09'}, ctx)
            second = fn(RJ.Job('route', 'warm', {}), {'date': '2026-11-09'}, ctx)
            c.eq((first, second, tree(data) == before), ({'ok': True, 'warm': 'built'}, {'ok': True, 'warm': 'ready'}, True), 'built, then ready; nothing written under data/', what='base')
            P.drop_contexts()
            held = lambda key: {'data': data, 'running': lambda: {'set': key[0], 'verb': key[1], 'state': 'running'}}
            c.eq([fn(RJ.Job('route', 'warm', {}), {'date': '2026-11-09'}, held(k)).get('warm') for k in (('base', 'build'), ('proc', 'eaip-fetch'), ('route', 'rad-take'), ('ground', 'fetch'))],
                 ['skipped', 'skipped', 'skipped', 'built'], 'a job that can write what the Nav reads holds the place: nothing is read beside it; beside the ground layer it reads', what='beside a job')
            empty = os.path.join(td, 'empty')
            os.makedirs(os.path.join(empty, '.git'))
            c.eq(fn(RJ.Job('route', 'warm', {}), {}, {'data': empty}), {'ok': True, 'warm': 'no-base'}, 'without a base nothing is read', what='no base')
            open(os.path.join(empty, '.git', 'MERGE_HEAD'), 'w').close()
            c.eq(fn(RJ.Job('route', 'warm', {}), {}, {'data': empty}), {'ok': True, 'warm': 'skipped'}, 'a merge waits in data/: nothing is read', what='merge')
        finally:
            P.drop_contexts()


@case('K3367', 'Route engine, O3 continued (the ergonomist, 30 Dec 2026): when `below-airways` comes from the test of the RADIUS (no point of the network at the level near an aerodrome, airways near it start higher), its values carry `ad`, the code of '
      'THAT aerodrome for the sentence « les voies proches de {ad} commencent au FL… »; when it comes from the graph (both ends reached, the network cut between them) there is no `ad`; '
      'a code that is not 3 to 8 capitals and digits is never said',
      'K', static=True, tags=('route', 'fra-tools'),
      rule='the relay (30 Dec 2026): « quand raise_if_below est levé par le test du rayon, la réponse ne dit pas de quel terrain il s\'agit ». Invented bench of K502. Red before: no `ad`')
def k3367(c):
    import tempfile
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import plan as P, view as V, below_airways as BA
    tests = str(ROOT / 'tests' / 'v3')
    if tests not in sys.path:
        sys.path.insert(0, tests)
    from cases import aerodb

    def values(lanes):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, rad = aerodb._sog532_bench(td, lanes=lanes)
            req = V.to_request({'action': 'compute', 'adep': 'ZZAA', 'adest': 'ZZBB', 'fl': 30, 'date': '2026-11-09T12:00', 'enable_fra': False, 'alternatives': False, 'proposals': False})
            p = P.compute(req, data, rad, None)['primary']
            return p.get('error_code'), p.get('error_values')
    low = 0      # a lane open from the ground
    c.eq(values([('UH1', ['A0', 'P1', 'P2', 'P3', 'P4'], 5000, 46000), ('L2', ['P4', 'B0'], low, 46000)]), ('below-airways', {'fl': 30, 'floor_fl': 50, 'ad': 'ZZAA'}),
         'only high airways near the departure, a low lane at the arrival: the radius test of the DEPARTURE concludes, its code is said', what='departure')

    class Cut:      # both ends reached, the network cut between them at the level: the graph rebuilt at the floor concludes (engine.generate)
        nodes = {'a': {'id': 'ZZAA'}, 'b': {'id': 'ZZBB'}}
        edges = [{'a': 'a', 'b': 'b', 'lower': 5000, 'upper': 46000}]
        connected = staticmethod(lambda g, a, b: True)
    try:
        BA.raise_if_below(Cut, 30, lambda f: ({}, 'a', 'b'))
        said = None
    except BA.NoRouteBelowAirways as e:
        said = e.values
    c.eq(said, {'fl': 30, 'floor_fl': 50}, 'the graph concludes: no aerodrome is named', what='graph')

    class Nav:
        nodes = {'a': {'id': 'ZZAA'}, 'b': {'id': 'zzbb'}, 'c': {'id': 'ZZ'}, 'd': {'id': 'ABCDEFGHI'}, 'e': {'id': 7}, 'f': {'id': 'ZZ AA'}}
    c.eq([BA.ad_of(Nav, k) for k in 'abcdefg'], ['ZZAA', None, None, None, None, None, None], 'only 3 to 8 capitals and digits are said; anything else keeps the general sentence', what='code')
    c.eq(BA.NoRouteBelowAirways(30, 50, None).values, {'fl': 30, 'floor_fl': 50}, 'without a code, no `ad` key at all', what='no key')


@case('K3266', 'X-Plane as a rescue only (30 Dec 2026): xplane/build takes the zones that the engine says have NO official network from the SAME fact (route_engine/official.network_state: a declared primary source with at least one leg by kinds at the last cycle, or a NIL proven), never from a count of legs: a State that publishes three airways has an official network of three (still listed for the SENSE, SOG-0748, until decision b); a zone read empty at the last cycle, a zone with no declared source, are listed; a NIL proven is not; the fact is asked once per zone with the count of its last cycle',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 30 Dec 2026: « X-Plane ne sert que là où l\'AIP n\'a pas pu être obtenu » (a fact of state, never a count of legs); one definition, the one of official.py, not a twin in xplane.py')
def k3266(c):
    import json
    import tempfile
    sys.path[:0] = [str(ROOT / 'tools')]
    from regen import xplane as XB
    from route_engine import official as O
    box = {z: [[-5.0, 40.0, 5.0, 60.0]] for z in ('aa', 'bb', 'cc', 'dd', 'ee')}
    way = lambda n, dir_='F': [{'route': f'A{i}', 'dir': dir_} for i in range(n)]
    sizes = {'aa': 25, 'bb': 3, 'cc': 0, 'dd': 25, 'ee': 25}      # aa: official, sensed ; bb: three airways ; cc: nothing read ; dd: no declared source ; ee: NIL proven
    got = {}
    keep = O.FACTS, O.nil_zones, O.network_state
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        for z, n in sizes.items():
            folder = os.path.join(data, 'sia', 'base', z, '2026-10-29')
            os.makedirs(folder)
            with open(os.path.join(folder, 'airways.json'), 'w', encoding='utf-8') as f:
                json.dump({'schema': 2, 'zone': z, 'cycle': '2026-10-29', 'kind': 'airways', 'data': way(n)}, f)
        O.FACTS = ({'ps': ('primary', 'airac', ('points', 'airways'))}, lambda z: () if z == 'dd' else ('ps',))
        O.nil_zones = lambda d: {'ee'}
        try:
            got['real'] = XB.without_network(data, box)
            seen = []
            real = keep[2]

            def spy(zone, fresh, data=None):
                seen.append((zone, fresh))
                return ('official', 'read') if zone == 'dd' else ('absent', 'x') if zone == 'aa' else real(zone, fresh, data)
            O.network_state = spy
            got['one definition'] = XB.without_network(data, box)
            got['asked'] = sorted(seen)
        finally:
            O.FACTS, O.nil_zones, O.network_state = keep
    c.eq(got, {
        'real': ['bb', 'cc', 'dd'],
        'one definition': ['aa', 'bb', 'cc'],
        'asked': [('aa', 25), ('bb', 3), ('cc', 0), ('dd', 25)],
    }, 'the zones to read come from official.network_state: aa (25 legs, sensed) and ee (NIL proven) are not read; bb (three airways: official, listed for the sense only), cc (read empty) and dd (no declared source) are; with the fact swapped the list follows it, and the count asked is the last cycle\'s', what='the zones of xplane/build')


@case('K3267', 'X-Plane differential (the ergonomist, 30 Dec 2026): the launcher verb xplane/diff compares the base ALREADY built with the network ALREADY built (never the X-Plane folder, no network) and writes ONE text file data/local/xplane/differential_<cycle>.txt (header with the counts, then one tab-separated line per gap, the zone first), answers with counts and the NAME of the file (never a path); the guard of xplane/build (tick, folder), « no-network » without the built network, « no-zones »; a cell never carries a tab, a line break or more than 60 signs; the file is bounded (lines per zone, lines, bytes: the header says it); the file of another cycle goes; only that file is written',
      'K', static=True, tags=('launcher',),
      rule='the ergonomist, 30 Dec 2026 (the user: « tu peux vérifier avec xplane, et sortir un différentiel que je transmets à codex »): a button of Data, on its gesture only; written under data/local/, never published, never synchronised; the files of data/ are untrusted input')
def k3267(c):
    import importlib
    import json
    import tempfile
    import types
    from pathlib import Path
    sys.path.insert(0, str(ROOT / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    if ('xplane', 'diff') not in RJ.REGISTRY:
        RJ.load_verbs()
    fn, check = RJ.REGISTRY[('xplane', 'diff')]
    XP = sys.modules[fn.__module__]
    import personal_use as PU
    import xplane_net as X
    pt = lambda i, lat, lon: {'id': i, 'lat': lat, 'lon': lon}
    seg = lambda r, a, b, **k: {'route': r, 'a': a, 'b': b, **k}
    A, B, C, D, E = pt('AAAAA', 43.5, 17.0), pt('BBBBB', 43.6, 17.5), pt('CCCCC', 43.7, 18.0), pt('DDDDD', 45.1, 16.1), pt('EEEEE', 45.2, 16.3)
    official = [seg('L1', A, B, lower=100, upper=460), seg('L1', B, C, dir='F', lower=100, upper=460), seg('L2', D, E, dir='F', lower=100, upper=460), seg('L3', A, C)]
    xnet = [seg('L1', A, B, dir='F', lower=100, upper=460), seg('L1', B, C, dir='B', lower=100, upper=460), seg('L2', E, D, dir='F', lower=100, upper=300), seg('L9', A, D, dir='F', lower=100, upper=460)]
    job = types.SimpleNamespace(step=lambda *a, **k: None, log=lambda *a, **k: None, data={})

    def tree(root):
        return sorted((p.relative_to(root).as_posix(), p.stat().st_mtime_ns, p.stat().st_size) for p in Path(root).rglob('*') if p.is_file())

    def lay(data, zone, ways, cyc='2026-10-29'):
        d = data / 'sia' / 'base' / zone / cyc
        d.mkdir(parents=True)
        (d / 'airways.json').write_text(json.dumps({'schema': 2, 'zone': zone, 'cycle': cyc, 'kind': 'airways', 'data': ways}), encoding='utf-8')
    got = {}
    keep = X.build
    X.build = lambda *a, **k: (_ for _ in ()).throw(AssertionError('the folder of X-Plane is never read by xplane/diff'))
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            xp = Path(td) / 'MyXP'
            (xp / 'Custom Data').mkdir(parents=True)
            for n in ('earth_fix.dat', 'earth_nav.dat', 'earth_awy.dat'):
                (xp / 'Custom Data' / n).write_text('I\n1200 Version - data cycle 2610\n', encoding='utf-8')
            lay(data, 'aa', official)
            ctx = {'data': str(data)}
            PU.write(str(data), False, False)
            got['no tick'] = XP.diff(job, {}, ctx)
            PU.write(str(data), True, False)
            got['not configured'] = XP.diff(job, {}, ctx)
            X.config_write(str(data), str(xp))
            got['no network'] = XP.diff(job, {}, ctx)
            X.save(str(data), {'schema': 1, 'source': 'X-Plane (Navigraph), personnel', 'cycle': '2610', 'zones': {'aa': {'points': [], 'airways': xnet}, 'bb': {'points': [], 'airways': xnet}}})
            got['no base zone'] = XP.diff(job, {'zones': ['bb']}, ctx)
            before = tree(data)
            old = data / 'local' / 'xplane' / 'differential_2609.txt'
            old.write_text('old', encoding='utf-8')
            before = tree(data)
            ok = XP.diff(job, {}, ctx)
            got['answer'] = {k: v for k, v in ok.items()}
            text = (data / 'local' / 'xplane' / ok['file']).read_text(encoding='utf-8')
            got['file'] = text.split('\n')
            after = tree(data)
            got['written'] = sorted({n for n, *_ in after} ^ {n for n, *_ in before})
            got['no path'] = [v for v in ok.values() if isinstance(v, str) and ('/' in v or chr(92) in v)]
            got['same again'] = XP.diff(job, {'zones': ['aa']}, ctx)['lines'] == ok['lines']
            # a hostile base file: tab, line break, long names, a control sign
            nasty = [seg('L1\tZ\nQ\ud800', pt('A' * 200, 43.5, 17.0), pt('B\x1bB', 43.6, 17.5), lower=100, upper=460)]
            lay(data, 'cc', nasty)
            net = X.net_of(str(data))      # the file is written with escapes (ensure_ascii): the lone half of a pair is JSON that safe_json reads, `X.save` could not write it
            net['zones']['cc'] = {'points': [], 'airways': [seg('L1\tZ\nQ\ud800', pt('A' * 200, 43.5, 17.0), pt('B\x1bB', 43.6, 17.5), dir='F', lower=100, upper=460)]}
            (data / 'local' / 'xplane' / 'net_2610.json').write_text(json.dumps(net), encoding='utf-8')
            hostile = XP.diff(job, {'zones': ['cc']}, ctx)
            rows = [x for x in (data / 'local' / 'xplane' / hostile['file']).read_text(encoding='utf-8').split('\n') if x and not x.startswith('#')]
            got['hostile'] = (hostile['lines'], len(rows), [len(r.split('\t')) for r in rows], max(len(x) for r in rows for x in r.split('\t')) <= 60, any(ord(ch) < 32 and ch != '\t' for r in rows for ch in r))
            # the bounds: lines per zone, lines, bytes
            sizes = (XP.DIFF_ZONE_LINES, XP.DIFF_LINES, XP.DIFF_BYTES)
            try:
                XP.DIFF_ZONE_LINES = 2
                two = XP.diff(job, {'zones': ['aa']}, ctx)
                XP.DIFF_ZONE_LINES = sizes[0]
                XP.DIFF_BYTES = 150
                small = XP.diff(job, {'zones': ['aa']}, ctx)
                both = XP.diff(job, {'zones': ['aa', 'cc']}, ctx)      # the file is full after the first zone: the second is still COUNTED
            finally:
                XP.DIFF_ZONE_LINES, XP.DIFF_LINES, XP.DIFF_BYTES = sizes
            lay(data, 'dd', [seg('L1', pt('GIANT', 10 ** 400, 17.0), pt('BBBBB', 43.6, 17.5), lower=100, upper=460)])
            net = X.net_of(str(data))
            net['zones']['dd'] = {'points': [], 'airways': [seg('L1', pt('GIANT', 43.5, 17.0), pt('BBBBB', 43.6, 17.5), dir='F', lower=100, upper=460)]}
            (data / 'local' / 'xplane' / 'net_2610.json').write_text(json.dumps(net), encoding='utf-8')
            got['giant'] = (XP.diff(job, {'zones': ['dd']}, ctx), (data / 'local' / 'xplane' / 'differential_2610.txt').is_file())
            lay(data, 'ee', [])
            net = X.net_of(str(data))
            net['zones']['ee'] = {'points': [], 'airways': [seg('L1', pt('XXXXX', 43.5, 17.0), pt('YYYYY', 43.6, 17.5), dir='F', lower=100, upper=460)]}
            (data / 'local' / 'xplane' / 'net_2610.json').write_text(json.dumps(net), encoding='utf-8')
            got['no legs'] = (XP.diff(job, {'zones': ['ee']}, ctx), (data / 'local' / 'xplane' / 'differential_2610.txt').read_text(encoding='utf-8').count('zone dd'))
            real = XP.xplane_fill.differential
            try:
                XP.xplane_fill.differential = lambda *a, **k: (_ for _ in ()).throw(OverflowError('too big'))      # a form the reading cannot take: the verb says so, writes nothing
                got['unreadable'] = XP.diff(job, {'zones': ['aa']}, ctx)
            finally:
                XP.xplane_fill.differential = real
            got['bounded'] = (two['lines'], two['truncated'], small['lines'] < ok['lines'], small['truncated'], (data / 'local' / 'xplane' / small['file']).stat().st_size < 3000, small['counts'] == ok['counts'] and small['countries'] == ['aa'], both['countries'], both['counts'], both['truncated'])
            got['args'] = (check({}), check({'zones': ['aa']}), check({'zones': []}), check({'zones': ['AA']}), check({'x': 1}), RJ.REGISTRY[('xplane', 'build')][1]({'zones': ['aa']}))
    finally:
        X.build = keep
    want = {
        'no tick': {'ok': False, 'reason': 'not-personal'},
        'not configured': {'ok': False, 'reason': 'not-configured'},
        'no network': {'ok': False, 'reason': 'no-network'},
        'no base zone': {'ok': False, 'reason': 'no-zones'},
        'answer': {'ok': True, 'zones': 1, 'lines': 4, 'counts': {'direction-missing': 1, 'direction-conflict': 2, 'limits-conflict': 1}, 'truncated': False, 'ignored': 0, 'legs': 4, 'countries': ['aa'], 'cycle': '2610', 'file': 'differential_2610.txt'},
        'file': ['# X-Plane differential of the airways: what the official reading did not give or contradicts, and X-Plane knows. Personal, local, never published.', '# X-Plane cycle: 2610',
                 '# zones: 1   lines: 4   truncated: no   set aside: 0   legs: 4', '# counts: direction-missing=1, direction-conflict=2, limits-conflict=1', '# zone aa: official cycle 2026-10-29, legs 4, set aside 0, without direction 2, found in X-Plane 3',
                 '# columns: zone, route, from, to, code, official, x-plane', 'aa\tL1\tAAAAA\tBBBBB\tdirection-missing\tdir=-\tdir=F', 'aa\tL1\tBBBBB\tCCCCC\tdirection-conflict\tdir=F\tdir=B',
                 'aa\tL2\tDDDDD\tEEEEE\tdirection-conflict\tdir=F\tdir=B', 'aa\tL2\tDDDDD\tEEEEE\tlimits-conflict\tlower=100 upper=460\tlower=100 upper=300', ''],
        'written': ['local/xplane/differential_2609.txt', 'local/xplane/differential_2610.txt'],
        'no path': [],
        'same again': True,
        'hostile': (1, 1, [7], True, False),
        'giant': ({'ok': True, 'zones': 1, 'lines': 0, 'counts': {}, 'truncated': False, 'ignored': 1, 'legs': 0, 'countries': [], 'cycle': '2610', 'file': 'differential_2610.txt'}, True),      # the official leg with a giant number is set aside AND counted: a damaged file never passes for « no gap »
        'no legs': ({'ok': False, 'reason': 'no-legs'}, 1),      # nothing official was read: nothing to compare, nothing written (the file of the earlier run stays as it was)
        'unreadable': {'ok': False, 'reason': 'unreadable'},      # a form the reading cannot take: said, nothing written
        'bounded': (2, True, True, True, True, True, ['aa', 'cc'], {'direction-missing': 2, 'direction-conflict': 2, 'limits-conflict': 1}, True),      # the second zone is COUNTED though the file is full      # the counts stay the TOTALS found beyond the bound of the file
        'args': ({}, {'zones': ['aa']}, None, None, None, {'zones': ['aa']}),
    }
    for key in want:      # one comparison per key: a red case says WHICH part moved
        c.eq(got[key], want[key], f'xplane/diff, {key}: the guard and its reasons, one file with its header and tab-separated lines, only that file written (the one of another cycle goes), the name and never a path, hostile cells made plain and short, the three bounds, the arguments of build', what=key)


@case('K3268', 'Données › X-Plane card, the block « Différentiel avec X-Plane » (modules/data/xpdiff.js): a button that goes only on a real click, sends `{}` to the verb xplane/diff, is greyed with a written reason (folder, tick, network not read), says the result as counts and the NAME of the file (never a path), opens the data folder by its id alone, answers a refusal by the closed sentence of its code; every text is in four languages; an answer with values off the lists draws no markup',
      'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist, 30 Dec 2026 (the user: « tu peux vérifier avec xplane, et sortir un différentiel que je transmets à codex »): on his gesture only; reuse the gesture that exists to tell where a file is, without a path, no new mechanism; Sécurisation: the page gives the launcher nothing but `{}`')
def k3268(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
const M = await import('./modules/data/xpdiff.js');
const { TXD } = await import('./modules/data/xpdiff_texts.js');
const calls = [], opened = [], notes = [];
let answer = null, openAnswer = { ok: true };
const mkS = (level, data, certified = true, known = ['xplane/diff']) => ({
  ctx: { launcher: { job: async (route, body) => { calls.push([route, body]); return answer; }, call: async (route, body) => { opened.push([route, body]); return openAnswer; } },
    level, lang: () => 'fr', t: (row, v) => (Array.isArray(row) ? row[0] : String(row)).replace(/\{(\w+)\}/g, (m, k) => v ? (v[k] ?? '') : m), notify: (t, k) => notes.push([t, k]) },
  known, certified, certSources: ['xplane'], xp: { data, build: { state: 'idle' } }, pub: {}, lane: null
});
const OK = { configured: true, state: 'ok', built: '2610' };
const view = html => /data-xd-state="([\w-]+)"/.exec(html)?.[1] ?? null;
const GOOD_ANSWER = { ok: true, zones: 2, lines: 7, counts: { 'direction-missing': 3, 'direction-conflict': 1, 'limits-missing': 2, 'limits-conflict': 1 }, truncated: false, ignored: 0, legs: 40, countries: ['aa', 'bb'], cycle: '2610', file: 'differential_2610.txt' };
const btn = html => [...html.matchAll(/<button[^>]*data-act="(xpdiff-[a-z]+)"([^>]*)>/g)].map(m => [m[1], / disabled/.test(m[2])]);
const out = {};
// 1. the states: a written reason for each greyed button
const states = { folder: [{ configured: false, state: null }, true], bad: [{ configured: true, state: 'missing' }, true], tick: [OK, false], net: [{ configured: true, state: 'ok', built: null }, true], ready: [OK, true] };
out.states = {};
for (const [name, [data, cert]] of Object.entries(states)) {
  ST.setState(mkS(3, data, cert));
  const html = M.xpdiffHtml(false);
  out.states[name] = { view: view(html), buttons: btn(html), why: /data-xd-why/.test(html), leak: /[{}\\]|[A-Za-z]:[\\/]/.test(html) };
}
ST.setState(mkS(3, OK)); out.busy = btn(M.xpdiffHtml(true));
const closed = M.xpdiffHtml(false); out.fold = [/^<details[^>]*data-fold="xpdiff"/.test(closed), /\sopen(\s|$)/.test(closed.split('>')[0])]; M.xpdiffOpen(true); out.foldOpen = /\sopen(\s|$)/.test(M.xpdiffHtml(false).split('>')[0]); M.xpdiffOpen(false);
ST.setState(mkS(3, OK, true, [])); out.noVerb = M.xpdiffHtml(false);
ST.setState(mkS(3, null)); out.noData = M.xpdiffHtml(false);
// 2. four languages, the reasons
const leaves = (o, path = '') => Array.isArray(o) && typeof o[0] === 'string' ? [[path, o]] : Object.entries(o).flatMap(([k, v]) => leaves(v, path + '/' + k));
out.langs = leaves(TXD).filter(([, a]) => a.length !== 4 || a.some(x => typeof x !== 'string' || x.length < 2)).map(([p]) => p);
out.reasons = Object.keys(TXD.reason).sort();
// 3. the gestures
ST.setState(mkS(3, OK)); calls.length = 0;
await M.xpdiffGesture('xpdiff-write', true);   // nothing is shown yet: the state is not drawn, so S.xd does not exist
M.xpdiffHtml(false);
await M.xpdiffGesture('xpdiff-write', false);
out.untrusted = calls.length;
answer = { state: 'done', result: { ...GOOD_ANSWER, ignored: 2 } };
calls.length = 0;
await Promise.all([M.xpdiffGesture('xpdiff-write', true), M.xpdiffGesture('xpdiff-write', true)]);      // two touches = ONE job
out.sent = calls.map(x => [x[0], x[1].set, x[1].verb, x[1].args]);
const html = M.xpdiffHtml(false);
out.result = { has: /data-xd-result/.test(html), n7: html.includes('7 ligne'), file: html.includes('differential_2610.txt'), counts: html.includes('Sens absent : 3') && html.includes('niveaux contraires : 1'), ignored: html.includes('2 tronçons officiels illisibles n’ont pas été comparés : le fichier est incomplet.'), open: btn(html).map(b => b[0]),
  leak: /[A-Za-z]:[\\/]|\\\\/.test(html) };
// the other results: stopped at the bound (totals kept), fourteen countries, nothing to say, nothing to say but set aside, hostile countries
const shown = async a => { answer = { state: 'done', result: a }; await M.xpdiffGesture('xpdiff-write', true); return M.xpdiffHtml(false); };
const z14 = 'abcdefghijklmn'.split('').map(x => 'a' + x);
const stop = await shown({ ...GOOD_ANSWER, lines: 5, truncated: true, countries: z14 });
out.stop = { line: stop.includes('Le fichier s’arrête à 5 lignes sur 7 écarts.'), warn: /f-warn" data-xd-stops/.test(stop), countries: stop.includes('14 pays : AA, AB, AC, AD, AE, AF, AG, AH, AI, AJ, AK, AL et 2 autres'), words: /born/i.test(stop) };
const big = await shown({ ...GOOD_ANSWER, lines: 1000, truncated: true, counts: { 'direction-missing': 640, 'direction-conflict': 18, 'limits-missing': 410, 'limits-conflict': 132 }, ignored: 1234 });
out.big = [big.includes('Le fichier s’arrête à 1\u202f000 lignes sur 1\u202f200 écarts.'), big.includes('Écrit : 1\u202f000 lignes'), big.includes('Sens absent : 640'), big.includes('1\u202f234 tronçons officiels illisibles n’ont pas été comparés'), /\d{4}/.test(big.replace(/differential_\d{4}/, '').replace(/data-[a-z-]*="[^"]*"/g, ''))];
const none = await shown({ ...GOOD_ANSWER, lines: 0, counts: {}, countries: [] });
out.none = [none.includes('Aucun écart entre la base et X-Plane : le fichier « differential_2610.txt » ne porte que ses totaux par pays.'), none.includes('Écrit :'), /data-act="xpdiff-open"/.test(none)];
const aside = await shown({ ...GOOD_ANSWER, lines: 0, counts: {}, countries: [], ignored: 3 });
out.aside = [aside.includes('Aucun écart'), aside.includes('Écrit : 0 ligne'), aside.includes('3 tronçons officiels illisibles n’ont pas été comparés : le fichier est incomplet.')];
const one = await shown({ ...GOOD_ANSWER, lines: 0, counts: {}, countries: [], ignored: 1 });
out.aside.push(one.includes('1 tronçon officiel illisible n’a pas été comparé : le fichier est incomplet.'), /f-warn" data-xd-ignored/.test(one));
out.primary = /class="primary"/.test(M.xpdiffHtml(false));
const hostile = await shown({ ...GOOD_ANSWER, countries: ['C:\\x', '<b>', 'aa', 'AA', 'z9', 'zz'] });
out.hostileCountries = [hostile.includes('2 pays : AA, ZZ'), hostile.includes('<b>')];
await shown(GOOD_ANSWER);
await M.xpdiffGesture('xpdiff-open', true);
out.opened = opened.slice();
openAnswer = null; await M.xpdiffGesture('xpdiff-open', true);
out.noteOpen = notes.at(-1);
// 4. a refusal is the closed sentence of its code; an unknown code or no answer is « refused »; nothing of the launcher's text is shown
for (const [k, a] of Object.entries({ net: { ok: false, reason: 'no-network' }, nolegs: { ok: false, reason: 'no-legs' }, hostile: { ok: false, reason: 'C:\\Users\\x\\secret <b>' }, none: null, giant: { ok: true, lines: 1e99, file: 'C:\\x\\y.txt', counts: { 'direction-missing': -4 } } })) {
  answer = a ? { state: 'done', result: a } : null; notes.length = 0;
  await M.xpdiffGesture('xpdiff-write', true);
  out['note_' + k] = notes.at(-1) ?? null;
}
out.exp = { net: TXD.reason['no-network'][0], nolegs: TXD.reason['no-legs'][0], refused: TXD.reason.refused[0] };
// 5. level 2: not drawn, not sent
ST.setState(mkS(2, OK)); calls.length = 0;
M.xpdiffHtml(false);
out.level2 = [(await import('./modules/data/levels.js')).chapterShown(2, 'xplane-diff'), M.xpdiffChapter(false)];
await M.xpdiffGesture('xpdiff-write', true);
out.level2calls = calls.length;
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, timeout=90)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-600:], 'the block runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    st = out['states']
    c.eq({k: (v['view'], v['buttons'], v['why'], v['leak']) for k, v in st.items()},
         {'folder': ('folder', [['xpdiff-write', True]], True, False), 'bad': ('bad', [['xpdiff-write', True]], True, False), 'tick': ('tick', [['xpdiff-write', True]], True, False),
          'net': ('net', [['xpdiff-write', True]], True, False), 'ready': ('ready', [['xpdiff-write', False]], False, False)},
         'each state draws its own block: the button is greyed with ONE written reason (no folder saved, a saved folder that cannot be used, tick, network not read) and open only when all are met', what='states')
    c.eq([out['fold'], out['foldOpen']], [[True, False], True], 'the whole block is a FOLD, closed to begin with (a rare gesture: the card does not grow), and an opening by hand is kept from one drawing to the next', what='fold')
    c.eq([out['busy'], out['noVerb'], out['noData']], [[['xpdiff-write', True]], '', ''], 'greyed during an operation; no block without the verb or without the folder read', what='busy')
    c.eq([out['langs'], out['reasons']], [[], sorted(['not-personal', 'not-configured', 'missing', 'not-xplane', 'refused', 'no-network', 'no-zones', 'no-legs', 'unreadable', 'write-failed'])],
         'every text is [fr, en, de, es] and the reasons are exactly the closed codes of the verb', what='four languages')
    c.eq([out['untrusted'], out['sent']], [0, [['regen/job', 'xplane', 'diff', {}]]], 'a click that is not a real one sends nothing; two touches are ONE job; the page sends the verb xplane/diff with `{}` and nothing else', what='gesture')
    c.eq(out['big'], [True, True, True, True, False], 'the numbers are in the format of the suite (« 1 000 lignes sur 1 200 écarts », never 1000), in the lines, the counts, the gaps and the legs not compared', what='numbers')
    c.eq(out['primary'], False, '« Écrire le différentiel » is a SECONDARY button: « Enregistrer » stays the only main action of the card', what='secondary')
    c.eq([out['stop'], out['none'], out['aside'], out['hostileCountries']],
         [{'line': True, 'warn': True, 'countries': True, 'words': False}, [True, False, True], [False, True, True, True, True], [True, False]],
         'stopped at the bound: its own warning line with the numbers (« s\'arrête à 5 lignes sur 7 écarts », the counts stay the totals), twelve countries then « et n autres »; no gap: said, with the file; legs not compared: their own warning line in two forms (one, several), never « aucun écart »; a country code that is not two letters is dropped', what='results')
    c.eq(out['result'], {'has': True, 'n7': True, 'file': True, 'counts': True, 'ignored': True, 'open': ['xpdiff-write', 'xpdiff-open'], 'leak': False},
         'after a success: the number of lines, the NAME of the file, the four counts, the legs set aside (a warning line), and « Ouvrir le dossier des données »; no path', what='result')
    c.eq([out['opened'], out['noteOpen'][1]], [[['folders/open', {'id': 'data'}]], 'err'], 'the open gesture sends the folder id alone (the gesture of Réglages); a failure is a notification', what='open')
    c.eq([out['note_net'], out['note_nolegs'], out['note_hostile'], out['note_none'], out['note_giant']],
         [[out['exp']['net'], 'err'], [out['exp']['nolegs'], 'err'], [out['exp']['refused'], 'err'], [out['exp']['refused'], 'err'], [out['exp']['refused'], 'err']],
         'a refusal is the closed sentence of its code; an unknown code, no answer, or an answer whose file name has not the closed form is « refused », never the launcher\'s text', what='refusals')
    c.eq([out['level2'], out['level2calls']], [[False, ''], 0], 'below its level (the chapter is at 3) nothing is drawn and the gesture sends nothing', what='level')
    src = (ROOT / 'modules' / 'data' / 'xpdiff.js').read_text(encoding='utf-8')
    c.eq([re.findall(r'\binnerHTML\b|\bpath\b\s*[:=]', src.split('\n', 4)[4])], [[]], 'xpdiff.js writes no innerHTML and handles no path', what='no path')


@case('K3368', 'Route engine, the shipped module of an INSTALLED suite and the shared verdict (rust_core.shipped_folder, shipped_verdict): installed '
      '(installed.txt, every word of FORMS) or not, the module is read in <suite>/tools/route_core/shipped and nowhere else; a damaged marker: no '
      'shipped module; an installed suite without a module: Python, « absent »; shipped_verdict, the one judgment of the loader and of the gesture of '
      'Données: a closed code of VERDICTS per refusal, the module\'s bytes read only when asked, never loaded, no source file read',
      'K', static=True, tags=('route-core',),
      rule='The ergonomist and Sécurisation (31 Dec 2026), the contract of 25 Dec amended for the installed form: the installer lays the module in the '
           'suite, the folder per user is no longer read, no second place, no fallback; installed does not mean trusted; one shared check for the gesture')
def k3368(c):
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    import state_home
    body = b'the bytes of a shipped module'
    out, lines = {}, []
    with tempfile.TemporaryDirectory() as td:
        saved = _integrity(rust_core, td, SHIPPED=None, VERSION=None, SUITE=rust_core.SUITE, system=rust_core.system, _texts=rust_core._texts)
        try:
            rust_core._journal = lines.append
            rust_core._texts = lambda: (_ for _ in ()).throw(AssertionError('a source file was read'))
            suite = Path(td) / 'suite'
            suite.mkdir()
            rust_core.SUITE = suite
            inside = suite / 'tools' / 'route_core' / 'shipped'
            places = {}
            for word in (None,) + tuple(state_home.FORMS):
                marker = suite / state_home.MARKER
                if word is None:
                    marker.unlink(missing_ok=True)
                else:
                    marker.write_text(word + '\n', encoding='utf-8')
                places[word or 'zip'] = rust_core.shipped_folder() == inside
            out['the suite folder in every form'] = places
            (suite / state_home.MARKER).write_text('altered\n', encoding='utf-8')
            out['damaged marker'] = rust_core.shipped_folder()
            (suite / state_home.MARKER).write_text('deb\n', encoding='utf-8')
            rust_core.system = lambda *a: ('linux-x86_64', 'x86_64-unknown-linux-gnu')
            out['installed without a module'] = (rust_core.package_expected(), rust_core.present())
            row = ('linux-x86_64', 'x86_64-unknown-linux-gnu')
            folder = Path(td) / 'shipped'
            man = _shipped(rust_core, td, body, row=row)
            verdict = {'agrees': rust_core.shipped_verdict(folder) == (man, None, None),
                       'agrees, module asked': rust_core.shipped_verdict(folder, module=True) == (man, None, None)}
            (folder / rust_core.FILE).write_bytes(b'other bytes')
            verdict['other bytes, not asked'] = rust_core.shipped_verdict(folder)[1]
            verdict['other bytes, asked'] = rust_core.shipped_verdict(folder, module=True)[1]
            (folder / rust_core.FILE).unlink()
            verdict['no module, asked'] = rust_core.shipped_verdict(folder, module=True)[1]
            variants = {'target': dict(target='x86_64-pc-windows-msvc'), 'commit': dict(commit='f' * 40), 'table': dict(_table={'windows-x86_64': 'a' * 64}),
                        'version': dict(_version='6.0.0'), 'bytes': dict(_table={'linux-x86_64': 'a' * 64}), 'manifest': dict(provenance='release')}
            for code, over in variants.items():
                _shipped(rust_core, td, body, row=row, **over)
                verdict[code] = rust_core.shipped_verdict(folder, module=True)[1]
            _shipped(rust_core, td, body, row=row)
            rust_core.system = lambda *a: None
            verdict['system'] = rust_core.shipped_verdict(folder, module=True)[1]
            out['verdict'] = verdict
            rust_core.system = lambda *a: row
            _shipped(rust_core, td, body, row=row, commit='f' * 40)
            out['package_expected says the verdict'] = (rust_core.package_expected(), lines[-1:] == ['module livré écarté, calcul en Python (' +
                                                         rust_core.shipped_verdict(folder)[2] + ')'])
        finally:
            _restore(rust_core, saved)
    c.eq(out['the suite folder in every form'], {w: True for w in ('zip',) + tuple(state_home.FORMS)},
         'installed or not, the shipped module is read in <suite>/tools/route_core/shipped, never the folder per user', what='place')
    c.eq([out['damaged marker'], out['installed without a module']], [None, (None, False)],
         'a damaged marker: no shipped module (never the ZIP place); an installed suite without a module: nothing shipped, Python', what='installed')
    c.eq(out['verdict'], {'agrees': True, 'agrees, module asked': True, 'other bytes, not asked': None, 'other bytes, asked': 'module',
                          'no module, asked': 'module', 'target': 'target', 'commit': 'commit', 'table': 'table', 'version': 'version', 'bytes': 'bytes',
                          'manifest': 'manifest', 'system': 'system'}, 'one closed code per refusal; the module read only when asked', what='verdict')
    c.eq([set(v for v in out['verdict'].values() if isinstance(v, str)) <= set(rust_core.VERDICTS), out['package_expected says the verdict']],
         [True, ({}, True)], 'the codes are those of VERDICTS; the loader refuses with the same judgment and says its detail in the journal', what='shared')


@case('K3610', 'Route engine, the remedy of the console line follows the form of the suite and what its version offers (rust_core.console_line, '
      'where): the cause and its sentence unchanged; an installed suite whose version offers a module to this system, the module refused or missing: '
      '« Réinstallez la suite »; installed, none offered: no remedy at all; the archive, a shipped module refused: « Pour le reprendre : Données »; '
      'the archive, no module, one offered: « Pour l’avoir : Données »; none offered: the script as before; an installed suite never names a script',
      'K', static=True, tags=('route-core',),
      rule='The ergonomist (31 Dec 2026, states A to D): the criterion is version.json[route_core] for this system, not the table; no new cause, the '
           'Diagnostic untouched; an installed pilot cannot compile in the tree')
def k3610(c):
    import json
    import tempfile
    from pathlib import Path
    engine, rust_core = _engine()
    import state_home
    W = {k: rust_core.line(k) for k in rust_core.LINES}

    def state(**k):
        return lambda: dict(dict(engine='python', ready=False, cause=None, when=None, built=False, source=None, provenance=None), **k)
    states = {'absent': state(cause='absent'), 'shipped': state(cause='shipped', source='package'), 'package hash': state(cause='hash', source='package'),
              'package error': state(cause='error', source='package'), 'local hash': state(cause='hash', source='local'),
              'unrecorded': state(cause='unrecorded', source='local'), 'local error': state(cause='error', source='local'), 'chosen': state(cause='chosen'),
              'rust': state(ready=True, source='package')}
    lines = {}
    for place in ((True, True), (True, False), (False, True), (False, False)):
        lines[place] = {name: next((k for k, v in W.items() if v == rust_core.console_line(read, place=place)), None) for name, read in states.items()}
    refused = {'shipped', 'package hash', 'package error'}
    want = {(True, True): {**{n: 'shipped' for n in refused | {'absent', 'local hash', 'unrecorded'}}, 'local error': 'error'},
            (True, False): {**{n: 'absent-none' for n in refused | {'absent', 'local hash', 'unrecorded'}}, 'local error': 'error'},
            (False, True): {**{n: 'shipped-archive' for n in refused}, 'absent': 'absent-offered', 'local hash': 'hash', 'unrecorded': 'unrecorded', 'local error': 'error'},
            (False, False): {**{n: 'shipped-archive' for n in refused}, 'absent': 'absent', 'local hash': 'hash', 'unrecorded': 'unrecorded', 'local error': 'error'}}
    for place in want:
        want[place].update(chosen='chosen', rust='rust')
    c.eq({'%s %s' % ('installed' if i else 'archive', 'offered' if o else 'none'): v for (i, o), v in lines.items()},
         {'%s %s' % ('installed' if i else 'archive', 'offered' if o else 'none'): v for (i, o), v in want.items()},
         'A: archive, refused → « Pour le reprendre » ; B: installed and offered, refused or missing → « Réinstallez » ; C1: archive, none, offered → « Pour l’avoir » ; '
         'C2: archive, none offered → the script ; D: installed, none offered → no remedy', what='A to D')
    c.eq([k for (i, o), v in lines.items() if i for k in set(v.values()) if rust_core.script_for() in W.get(k, '') or 'Rust installé' in W.get(k, '')], [],
         'an installed suite never names a script nor Rust', what='installed: no script')
    c.eq([W['shipped-archive'].endswith('Pour le reprendre : Données, « Moteur de route ».'), W['absent-offered'].endswith('Pour l’avoir : Données, « Moteur de route ».'),
          W['absent-none'].endswith('plus lents.')], [True, True, True], 'the words of the ergonomist', what='words')
    out = {}
    with tempfile.TemporaryDirectory() as td:
        saved = dict(SUITE=rust_core.SUITE, VERSION=rust_core.VERSION, system=rust_core.system, SHIPPED=rust_core.SHIPPED, CHEMIN=rust_core.CHEMIN)
        try:
            suite = Path(td)
            rust_core.SUITE, rust_core.VERSION = suite, None
            rust_core.system = lambda *a: ('linux-x86_64', 'x86_64-unknown-linux-gnu')
            out['repo-like'] = rust_core.where()
            (suite / 'version.json').write_text(json.dumps({'version': '6.0.0-beta.1-g0123456789', 'route_core': {'windows-x86_64': 'a' * 64}}), encoding='utf-8')
            (suite / state_home.MARKER).write_text('deb\n', encoding='utf-8')
            out['installed, another system offered'] = rust_core.where()
            (suite / 'version.json').write_text(json.dumps({'version': '6.0.0-beta.1-g0123456789', 'route_core': {'linux-x86_64': 'a' * 64}}), encoding='utf-8')
            out['installed, this system offered'] = rust_core.where()
            rust_core.system = lambda *a: None
            out['off the table'] = rust_core.where()
            rust_core.system = lambda *a: ('linux-x86_64', 'x86_64-unknown-linux-gnu')
            (suite / state_home.MARKER).write_text('altered\n', encoding='utf-8')
            out['damaged marker'] = rust_core.console_line(states['absent'])
            (suite / state_home.MARKER).write_text('windows\n', encoding='utf-8')
            rust_core.CHEMIN = suite / 'no-local-module' / rust_core.FILE
            _shipped(rust_core, td, b'the x86_64 module of the .msi', row=('windows-x86_64', 'x86_64-pc-windows-msvc'))
            rust_core.system = lambda *a: None      # Windows ARM: the .msi laid the x86_64 module
            out['off the table, a module laid'] = (rust_core.present(), rust_core.package_expected(), rust_core.console_line(states['absent']))
        finally:
            for k, v in saved.items():
                setattr(rust_core, k, v)
    c.eq(out, {'repo-like': (False, False), 'installed, another system offered': (True, False), 'installed, this system offered': (True, True),
               'off the table': (True, False), 'damaged marker': W['unread'], 'off the table, a module laid': (False, None, W['absent-none'])},
         'where(): the marker gives the form, version.json[route_core] for THIS system what is offered; a damaged marker: « état non lu »; a system off '
         'the table under an installer that laid a module (Windows ARM, Sécurisation): no module counted, « absent », no remedy', what='where')


@case('K3269', 'Route engine, the verbs of the compiled module of an ARCHIVE suite (tools/regen/engine.py): `engine/plan` reads without writing or loading (not drawn: installed form, '
      'system off the table, a module compiled on this workstation, a version without a module for the system; else the expected name built from version.json and the system, and the state '
      'absent / unrecognised / placed / loaded); `engine/take` opens the zip bounded (exact directory, no path, no link, sizes), unpacks it BESIDE the folder, judges it with '
      'rust_core.shipped_verdict BEFORE placing it, places module then manifest, never writes in the installed form, never answers a path, erases the CHOSEN file after judging it and never '
      'the one of Downloads; the refusals are the closed list',
      'K', static=True, tags=('route-core', 'launcher'),
      rule='the ergonomist and Sécurisation, 31 Dec 2026 (amended contract): one place for the judgement of the zip and for the refusal of the installed form, « installed » is not « trusted » '
           '(the verdict of the loader is the verdict of the gesture); the file of the user is never deleted')
def k3269(c):
    import hashlib
    import importlib
    import json
    import tempfile
    import zipfile
    from pathlib import Path
    engine, rust_core = _engine()
    eng = importlib.import_module('regen.engine')
    body = b'the bytes of a compiled module'
    row = ('windows-x86_64', 'x86_64-pc-windows-msvc')
    out, journal, asked = {}, [], []
    with tempfile.TemporaryDirectory() as td:
        td = str(Path(td).resolve())
        saved = _integrity(rust_core, td, SHIPPED=None, VERSION=None, SUITE=rust_core.SUITE, system=rust_core.system)
        was = (eng.ROOT, rust_core._journal)
        try:
            rust_core._journal = journal.append
            rust_core.system = lambda *a: row
            suite = os.path.join(td, 'suite')
            os.makedirs(suite)
            eng.ROOT = suite
            man = _shipped(rust_core, td, body)
            target = Path(td) / 'shipped'
            made = {n: (target / n).read_bytes() for n in (rust_core.FILE, rust_core.MANIFEST)}
            full = {**made, 'THIRD_PARTY_LICENSES.txt': b'the licences of the linked libraries'}      # the zip of the build farm: THREE files, all required
            for n in made:
                (target / n).unlink()
            target.rmdir()
            name = 'route-core-6.0.0-alpha.9-ge3d7f626cd-windows-x86_64.zip'
            downloads, upload = os.path.join(td, 'dl'), os.path.join(td, 'data', 'local', 'upload')
            os.makedirs(downloads)
            os.makedirs(upload)
            ctx = {'data': os.path.join(td, 'data'), 'downloads': lambda: [upload, downloads]}

            def zipped(path, members, mode=zipfile.ZIP_DEFLATED, links=()):
                with zipfile.ZipFile(path, 'w', mode) as z:
                    for n, b in members.items():
                        zi = zipfile.ZipInfo(n)
                        if n in links:
                            zi.external_attr = 0o120777 << 16
                        z.writestr(zi, b, compress_type=mode)

            def folder():
                return sorted(os.listdir(target)) if target.is_dir() else None

            def beside():
                return sorted(n for n in os.listdir(td) if n.startswith('.stage-'))

            plan = lambda: eng.plan(None, {}, ctx)
            take = lambda src: eng.take(None, {'from': src}, ctx)
            # not drawn
            eng.ROOT = os.path.join(td, 'installed')
            os.makedirs(eng.ROOT)
            open(os.path.join(eng.ROOT, 'installed.txt'), 'w').write('deb')
            out['installed plan'] = plan()
            zipped(os.path.join(downloads, name), full)
            out['installed take'] = [take('downloads'), folder()]
            os.remove(os.path.join(eng.ROOT, 'installed.txt'))
            open(os.path.join(eng.ROOT, 'installed.txt'), 'w').write('portable')
            out['damaged marker'] = [plan(), take('downloads')['reason']]
            eng.ROOT = suite
            rust_core.system = lambda *a: None
            out['off the table'] = [plan(), take('downloads')['reason']]
            rust_core.system = lambda *a: row
            rust_core.CHEMIN.write_bytes(b'x')
            out['local module'] = [plan(), take('downloads')['reason']]
            rust_core.CHEMIN.unlink()
            _shipped(rust_core, td, body, _table={'linux-x86_64': 'a' * 64})
            for n in made:
                (target / n).unlink()
            out['no module for the system'] = [plan(), take('downloads')['reason']]
            _shipped(rust_core, td, body, _version='6.0.0')
            for n in made:
                (target / n).unlink()
            out['no commit in the version'] = plan()
            man = _shipped(rust_core, td, body)
            for n in made:
                (target / n).unlink()
            target.rmdir()
            # drawn
            out['absent'] = plan()
            os.remove(os.path.join(downloads, name))
            out['no file'] = [take('downloads'), take('upload'), folder()]
            zipped(os.path.join(downloads, 'route-core-6.0.0-linux-x86_64.zip'), full)
            zipped(os.path.join(downloads, 'other.zip'), full)
            out['a name of another system is not taken'] = take('downloads')['reason']
            for n in os.listdir(downloads):
                os.remove(os.path.join(downloads, n))
            open(os.path.join(downloads, name), 'wb').write(b'0' * (eng.ZIP_MAX + 1))      # more than the ceiling of the build farm: never opened
            out['a zip over 4 MiB'] = [eng.ZIP_MAX, take('downloads')['reason'], folder(), beside()]
            os.remove(os.path.join(downloads, name))
            # refusals, each one leaves the folder as it was
            bad = {}
            bad['other-system'] = (dict(full, **{rust_core.MANIFEST: json.dumps({**man, 'target': 'x86_64-unknown-linux-gnu'}).encode()}), 'other-system')
            bad['other-version'] = (dict(full, **{rust_core.MANIFEST: json.dumps({**man, 'commit': 'f' * 40}).encode()}), 'other-version')
            bad['other bytes'] = (dict(full, **{rust_core.FILE: body + b'!'}), 'invalid')
            bad['an extra member'] = (dict(full, **{'extra.txt': b'x'}), 'invalid')
            bad['a path'] = ({rust_core.MANIFEST: made[rust_core.MANIFEST], 'a/' + rust_core.FILE: body}, 'invalid')
            bad['no module'] = ({rust_core.MANIFEST: made[rust_core.MANIFEST], 'THIRD_PARTY_LICENSES.txt': b'x'}, 'invalid')
            bad['no licences'] = (dict(made), 'invalid')
            bad['no manifest'] = ({rust_core.FILE: body, 'THIRD_PARTY_LICENSES.txt': b'x'}, 'invalid')
            bad['a manifest over 4 KiB'] = (dict(full, **{rust_core.MANIFEST: b' ' * 4097}), 'invalid')
            bad['a module too large'] = (dict(full, **{rust_core.FILE: b'0' * (rust_core.MODULE_MAX + 1)}), 'invalid')
            bad['an unreadable manifest'] = (dict(full, **{rust_core.MANIFEST: b'{'}), 'invalid')
            bad['licences too large'] = (dict(full, **{'THIRD_PARTY_LICENSES.txt': b'0' * (1024 * 1024 + 1)}), 'invalid')
            got = {}
            for k, (members, reason) in bad.items():
                zipped(os.path.join(downloads, name), members)
                got[k] = [take('downloads').get('reason'), folder(), beside()]
            zipped(os.path.join(downloads, name), full, links=(rust_core.FILE,))
            got['a link'] = [take('downloads').get('reason'), folder(), beside()]
            open(os.path.join(downloads, name), 'wb').write(b'not a zip at all')
            got['not a zip'] = [take('downloads').get('reason'), folder(), beside()]
            out['refusals'] = got
            out['expected refusals'] = {k: [v[1], None, []] for k, v in bad.items()} | {'a link': ['invalid', None, []], 'not a zip': ['invalid', None, []]}
            # the chosen file: erased after the judgement, whatever it was; the one of Downloads is never erased
            chosen = os.path.join(upload, 'route-core.zip')
            zipped(chosen, {**full, 'extra.txt': b'x'})
            out['chosen refused'] = [take('upload').get('reason'), os.path.exists(chosen), os.path.exists(os.path.join(downloads, name))]
            # a good take from Downloads (the newest copy), then from the chosen file
            os.remove(os.path.join(downloads, name))
            three = full
            zipped(os.path.join(downloads, name), three)
            out['take'] = [take('downloads'), folder(), {n: (target / n).read_bytes() == b for n, b in three.items()}, beside(), os.path.exists(os.path.join(downloads, name))]
            out['placed'] = plan()
            rust_core._state['module'] = object()
            out['loaded'] = plan()
            rust_core._state['module'] = None
            (target / rust_core.FILE).write_bytes(b'another build')
            out['unrecognised'] = plan()
            zipped(chosen, full)
            out['chosen take'] = [take('upload'), os.path.exists(chosen), {n: (target / n).read_bytes() == b for n, b in full.items()}]
            # a place that cannot be written
            import shutil
            shutil.rmtree(target)
            target.write_bytes(b'a file where the folder goes')
            zipped(os.path.join(downloads, name), full)
            out['not written'] = [take('downloads'), beside()]
            target.unlink()
            # the check of the arguments, the answers carry no path
            out['checks'] = [eng.check_plan({}), eng.check_plan({'a': 1}), eng.check_take({'from': 'downloads'}), eng.check_take({'from': 'upload'}), eng.check_take({'from': '/x'}),
                             eng.check_take({'from': 'upload', 'x': 1}), eng.check_take({}), eng.check_take(None)]
            out['reasons'] = sorted(set(eng.REASONS))
            asked = [td]
        finally:
            eng.ROOT, rust_core._journal = was
            _restore(rust_core, saved)
    flat = json.dumps(out, default=str)
    exact = 'route-core-6.0.0-alpha.9-ge3d7f626cd-windows-x86_64.zip'
    c.eq(out['installed plan'], {'ok': True, 'draw': False}, 'installed form: no fold drawn', what='installed plan')
    c.eq(out['installed take'], [{'ok': False, 'reason': 'installed'}, None], 'installed form: the verb refuses and writes nothing, even with a valid file', what='installed take')
    c.eq(out['damaged marker'], [{'ok': True, 'draw': False}, 'installed'], 'a damaged marker counts as installed: refusal, never a fallback', what='damaged marker')
    c.eq(out['off the table'], [{'ok': True, 'draw': False}, 'unavailable'], 'a system off the table: not drawn, refused', what='off the table')
    c.eq(out['local module'], [{'ok': True, 'draw': False}, 'unavailable'], 'a module compiled on this workstation: not drawn, refused', what='local module')
    c.eq(out['no module for the system'], [{'ok': True, 'draw': False}, 'unavailable'], 'a version without a module for this system: not drawn, refused', what='no module for the system')
    c.eq(out['no commit in the version'], {'ok': True, 'draw': False}, 'a version without a readable commit: not drawn', what='no commit')
    c.eq(out['absent'], {'ok': True, 'draw': True, 'file': exact, 'state': 'absent'}, 'drawn: the expected name built from version.json and the system, state absent', what='absent')
    c.eq(out['no file'], [{'ok': False, 'reason': 'no-file', 'file': exact}] * 2 + [None], 'no file: the refusal carries the expected name, nothing written', what='no file')
    c.eq(out['a zip over 4 MiB'], [4 * 1024 * 1024, 'no-file', None, []], 'a zip of more than 4 MiB (the ceiling of the build farm) is not even opened: no file, nothing changed', what='zip ceiling')
    c.eq(out['a name of another system is not taken'], 'no-file', 'a zip named for another system, or not named like a complement, is not taken', what='other name')
    c.eq(out['refusals'], out['expected refusals'], 'each refusal: the closed reason, the folder untouched, no test folder left beside it', what='refusals')
    c.eq(out['chosen refused'], ['invalid', False, True], 'the chosen file is erased after its judgement, refused or not; the file of Downloads that sat there is kept', what='chosen refused')
    take = out['take']
    c.eq([take[0], take[1], take[2], take[3], take[4]], [{'ok': True, 'state': 'placed'}, sorted([rust_core.FILE, rust_core.MANIFEST, 'THIRD_PARTY_LICENSES.txt']),
                                                       {rust_core.FILE: True, rust_core.MANIFEST: True, 'THIRD_PARTY_LICENSES.txt': True}, [], True],
         'a good take of the three files of the build farm: module, manifest and licences placed with the bytes of the zip, no test folder left, the file of Downloads kept', what='take')
    c.eq([out['placed'], out['loaded'], out['unrecognised']], [{'ok': True, 'draw': True, 'file': exact, 'state': 'placed'}, {'ok': True, 'draw': True, 'file': exact, 'state': 'loaded'},
                                                               {'ok': True, 'draw': True, 'file': exact, 'state': 'unrecognised'}], 'the states: placed, loaded, unrecognised', what='states')
    c.eq(out['chosen take'], [{'ok': True, 'state': 'placed'}, False, {rust_core.FILE: True, rust_core.MANIFEST: True, 'THIRD_PARTY_LICENSES.txt': True}], 'the chosen file: taken (the three files placed), then erased', what='chosen take')
    c.eq(out['not written'], [{'ok': False, 'reason': 'write-failed'}, []], 'a place that cannot be written: write-failed, no test folder left', what='not written')
    c.eq(out['checks'], [{}, None, {'from': 'downloads'}, {'from': 'upload'}, None, None, None, None], 'the arguments: `{}` for the plan, `{from}` of two words for the take', what='checks')
    c.eq(out['reasons'], sorted(['installed', 'unavailable', 'refused', 'no-file', 'other-system', 'other-version', 'invalid', 'write-failed']), 'the closed list of refusals', what='reasons')
    c.ok(asked and asked[0] not in flat and 'suite' + os.sep not in flat.replace('\\\\', '\\'), flat[:200], 'no answer carries a path of the workstation', what='no path')
    c.ok(any('complément refusé' in l for l in journal) and not any('recompil' in l for l in journal), '\n'.join(journal)[:300], 'the detail of a refusal goes to the journal, never « recompiler »', what='journal')


@case('K3276', 'Données › the fold « Moteur de route » (modules/data/engine.js) is DRAWN when the answer of engine/plan arrives after the first drawing of the screen, and it follows the state after a take (a read again): renderBuild redraws its box (panels.js redrawPanel, [data-engine-box]); '
      'absent: the fold under the line Route with the two gestures; placed: the state line alone, no gesture',
      'K', tags=('data', 'launcher'), langs4=True, designs=('standard',), screens=True, phone=True, night=False,
      rule='the tests session (31 Dec 2026): « le pli n\'est pas dessiné quand la réponse d\'engine/plan arrive après le premier dessin (renderBuild ne redessine pas [data-engine]) et ne se met pas à jour après une prise ; K3270 ne le voit pas »')
def k3276(c):
    import importlib
    D = importlib.import_module('cases.data')
    absent = {'ok': True, 'draw': True, 'state': 'absent', 'file': 'route-core-1.0.0-windows-x86_64.zip'}
    st = D._l102_open(c, extra_verbs=['engine/plan', 'engine/take'], st_set={'engine': dict(absent)})
    c.until("!!document.querySelector('[data-engine]')", timeout=20000, what='the fold appears once the answer of engine/plan has arrived (after the first drawing)')
    c.eq(c.js("(e => [e.dataset.engineState, e.querySelectorAll('[data-act=engine-take], [data-act=engine-choose]').length, !!e.querySelector('[data-engine-file]')])(document.querySelector('[data-engine]'))"),
         ['absent', 2, True], 'absent: the file expected, the two gestures (take the downloaded file, choose the file)', what='absent')
    st['engine'] = {'ok': True, 'draw': True, 'state': 'placed', 'file': absent['file']}      # a take succeeded: the launcher now says « placed »
    c.js("import('/modules/data/engine.js').then(m => m.engineRead())")
    c.until("document.querySelector('[data-engine]')?.dataset.engineState === 'placed'", timeout=15000, what='the fold follows the new state after the read that follows a take')
    c.eq(c.js("document.querySelectorAll('[data-engine] [data-act=engine-take], [data-engine] [data-act=engine-choose]').length"), 0, 'placed: the state line alone, no gesture', what='placed')
    c.ok(len(st.get('engine_reads', [])) >= 2, st.get('engine_reads'), 'the launcher was asked twice (the opening, then after the take)')
    c.eq(c.count('[data-engine-box]'), 1, 'one box, redrawn in place (never a second fold)', what='one box')


@case('K3270', 'Données › groupe des procédures, le pli « Moteur de route » (modules/data/engine.js): not drawn without a launcher that knows the verbs or when the launcher has nothing to give; drawn on the line of the ways '
      '(existing labels, the link of the publisher’s page): absent and not recognised with the description, the expected file and the two ways (orange edge only for « not recognised »), placed and loaded as one line of '
      'state without chevron nor body; closed to begin with; gestures only on a real click, one job for two touches, `{ from }` and nothing else; every refusal the closed sentence of its code; the chosen file '
      'sent to the existing deposit with the source header, then taken; four languages; level 2',
      'K', static=True, tags=('launcher', 'security'),
      rule='the ergonomist, 31 Dec 2026 (amended contract, mock-up « Moteur de route » 4344fab056): the line of the ways that exists, no renamed button, no second mechanism of deposit, the refusals by notification, '
           'nothing drawn in the installed form')
def k3270(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
const W = await import('./modules/data/ways_line.js');
const M = await import('./modules/data/engine.js');
const { TXE } = await import('./modules/data/engine_texts.js');
const LV = await import('./modules/data/levels.js');
W.setAerodbWords({ handPage: ['Ouvrir la page de l’éditeur', 'Open the publisher’s page', 'Seite des Herausgebers öffnen', 'Abrir la página del editor'], noFile: f => [f, f, f, f] });
const calls = [], uploads = [], notes = [];
let answers = [], uploadAnswer = null, clicks = 0;
const NAME = 'route-core-6.0.0-alpha.9-ge3d7f626cd-windows-x86_64.zip';
const mkS = (level, plan, known = ['engine/plan', 'engine/take']) => ({
  ctx: { launcher: { job: async (route, body) => { calls.push([route, body.set, body.verb, body.args]); return answers.length ? answers.shift() : null; },
      upload: async (route, file, opts) => { uploads.push([route, file.size, opts]); return uploadAnswer; } },
    level, lang: () => 'fr', t: (row, v) => (Array.isArray(row) ? row[0] : String(row)).replace(/\{(\w+)\}/g, (m, k) => v ? (v[k] ?? '') : m), notify: (t, k) => notes.push([t, k]) },
  known, d: {}, pub: {}, lane: null, eng: plan === undefined ? undefined : { plan, open: false, working: false },
  body: null
});
const withPicker = () => { ST.S.body = { querySelector: () => ({ click: () => { clicks++; } }) }; };
const out = {};
const plans = { absent: { state: 'absent', file: NAME }, unrecognised: { state: 'unrecognised', file: NAME }, placed: { state: 'placed', file: NAME }, loaded: { state: 'loaded', file: NAME } };
// 1. the four states
out.states = {};
for (const [k, p] of Object.entries(plans)) {
  ST.setState(mkS(2, p));
  const h = M.engineChapter();
  out.states[k] = { tone: /data-src-tone="(\w+)"/.exec(h)?.[1], fold: /<details/.test(h), chev: /d-chev/.test(h), buttons: [...h.matchAll(/data-act="(engine-[a-z]+)"/g)].map(m => m[1]), link: /<a [^>]*href="https:\/\/[^"]+"[^>]*target="_blank"[^>]*rel="noopener noreferrer"/.test(h),
    title: h.includes('<h4>Moteur de route</h4>'), line: (/data-engine-line[^>]*>(.*?)<\/p>/.exec(h)?.[1] ?? '').replace(/<[^>]*>/g, ''), what: h.includes(TXE.what[0]), file: h.includes('Fichier attendu : « ' + NAME + ' ».'),
    labels: [h.includes('>Prendre le fichier téléchargé<'), h.includes('>Choisir le fichier…<'), h.includes('>Ouvrir la page de l’éditeur<')], noOld: /page de la version/.test(h), leak: /[{}]|[A-Za-z]:[\\/]/.test(h.replace(/href="[^"]*"/g, '')) };
}
// 2. closed to begin with, an opening by hand is kept; disabled while working; greyed buttons keep their labels
ST.setState(mkS(2, plans.absent));
out.fold = [/<details[^>]*data-fold="ways:route_core"/.test(M.engineChapter()), /\sopen(\s|$)/.test(M.engineChapter().split('<details')[1].split('>')[0])];
M.engineOpen(true); out.foldOpen = /\sopen(\s|$)/.test(M.engineChapter().split('<details')[1].split('>')[0]); M.engineOpen(false);
const s = mkS(2, plans.absent); s.eng.working = true; ST.setState(s);
out.working = [...M.engineChapter().matchAll(/<button[^>]*data-act="engine-[a-z]+"([^>]*)>/g)].map(m => / disabled/.test(m[1]));
// 3. not drawn
ST.setState(mkS(2, null)); out.noPlan = M.engineChapter();
ST.setState(mkS(2, plans.absent, [])); out.noVerbs = M.engineChapter();
ST.setState(mkS(2, plans.absent, ['engine/plan'])); out.noTake = M.engineChapter();
ST.setState(mkS(1, plans.absent)); out.level1 = [LV.chapterShown(1, 'route-engine'), M.engineChapter()];
out.level2 = LV.chapterShown(2, 'route-engine');
ST.setState(mkS(1, plans.absent)); calls.length = 0; answers = []; await M.engineGesture('engine-take', true); out.level1calls = calls.length;
// 4. the state read: the page sends `{}` and trusts nothing of the answer
const read = async a => { ST.setState(mkS(2, undefined)); calls.length = 0; answers = [a]; await M.engineRead(); return [calls.slice(), S_plan()]; };
const S_plan = () => ST.S?.eng?.plan ?? null;
out.readSent = (await read({ state: 'done', result: { ok: true, draw: true, file: NAME, state: 'absent' } }));
out.readHostile = [];
for (const r of [{ ok: true, draw: false }, { ok: true, draw: true, file: NAME, state: 'weird' }, { ok: true, draw: true, file: 'C:\\x\\y.zip', state: 'absent' }, { ok: true, draw: true, file: '../route-core-x-linux-x86_64.zip', state: 'absent' }, { ok: false }, null])
  out.readHostile.push((await read(r && { state: 'done', result: r }))[1]);
// 5. the gestures
const gesture = async (act, trusted, plan = plans.absent, give = []) => { ST.setState(mkS(2, plan)); calls.length = 0; notes.length = 0; answers = give; await M.engineGesture(act, trusted); return [calls.slice(), notes.slice()]; };
out.untrusted = (await gesture('engine-take', false))[0].length;
ST.setState(mkS(2, plans.absent)); calls.length = 0; answers = [{ state: 'done', result: { ok: true, state: 'placed' } }, { state: 'done', result: { ok: true, draw: true, file: NAME, state: 'placed' } }];
await Promise.all([M.engineGesture('engine-take', true), M.engineGesture('engine-take', true)]);
out.take = [calls.slice(), notes.slice(), S_plan()];
const refuse = async r => (await gesture('engine-take', true, plans.absent, [{ state: 'done', result: r }]))[1];
const hostile = 'C:\\Users\\x\\secret <b>';
out.refusals = {};
for (const [k, r] of Object.entries({ other_system: { ok: false, reason: 'other-system' }, other_version: { ok: false, reason: 'other-version' }, invalid: { ok: false, reason: 'invalid' }, write: { ok: false, reason: 'write-failed' },
    nofile: { ok: false, reason: 'no-file', file: NAME }, nofile_hostile: { ok: false, reason: 'no-file', file: hostile }, installed: { ok: false, reason: 'installed' }, unavailable: { ok: false, reason: 'unavailable' }, hostile: { ok: false, reason: hostile }, giant: { ok: false, reason: 'x'.repeat(5000) } }))
  out.refusals[k] = await refuse(r);
out.refusals.nothing = (await gesture('engine-take', true, plans.absent, [null]))[1];
out.refusals.noResult = (await gesture('engine-take', true, plans.absent, [{ state: 'error' }]))[1];
// 6. the chosen file: the picker on a real click; the file sent to the existing deposit, then taken
clicks = 0; ST.setState(mkS(2, plans.absent)); withPicker(); await M.engineGesture('engine-choose', false); out.pickUntrusted = [clicks, ST.S.uploadSource ?? null];
await M.engineGesture('engine-choose', true); out.pick = [clicks, ST.S.uploadSource, ST.S.uploadZone];
const send = async (file, up, give = []) => { ST.setState(mkS(2, plans.absent)); uploads.length = 0; calls.length = 0; notes.length = 0; uploadAnswer = up; answers = give; await M.startEngineUpload(file); return [uploads.slice(), calls.slice(), notes.slice()]; };
out.upGood = await send({ size: 5000 }, { ok: true, body: { ok: true, source: 'route_core', name: 'route-core.zip' } }, [{ state: 'done', result: { ok: true, state: 'placed' } }, { state: 'done', result: { ok: true, draw: true, file: NAME, state: 'placed' } }]);
out.upBig = await send({ size: 4 * 1048576 + 1 }, null); out.upEmpty = await send({ size: 0 }, null); out.upNone = await send(null, null);
out.upRefused = {};
for (const [k, up] of Object.entries({ unrecognised: { ok: false, body: { ok: false, reason: 'unrecognised' } }, disk: { ok: false, body: { ok: false, reason: 'disk' } }, too_large: { ok: false, body: { ok: false, reason: 'too-large' } }, none: null, wrong: { ok: true, body: { ok: true, source: 'sia' } } }))
  out.upRefused[k] = (await send({ size: 5000 }, up)).slice(1);
// 7. four languages and the reasons
const leaves = (o, path = '') => Array.isArray(o) && typeof o[0] === 'string' ? [[path, o]] : Object.entries(o).flatMap(([k, v]) => leaves(v, path + '/' + k));
out.langs = leaves(TXE).filter(([, a]) => a.length !== 4 || a.some(x => typeof x !== 'string' || x.length < 2)).map(([p]) => p);
out.reasons = Object.keys(TXE.reason).sort();
out.states4 = Object.keys(TXE.state).sort();
out.txe = { states: Object.fromEntries(Object.entries(TXE.state).map(([k, v]) => [k, v[0]])), reasons: Object.fromEntries(Object.entries(TXE.reason).map(([k, v]) => [k, v[0]])) };
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=90)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-600:], 'the fold runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    name = 'route-core-6.0.0-alpha.9-ge3d7f626cd-windows-x86_64.zip'
    st = out['states']
    c.eq({k: (v['tone'], v['fold'], v['chev'], v['buttons'], v['link']) for k, v in st.items()},
         {'absent': ('none', True, True, ['engine-take', 'engine-choose'], True), 'unrecognised': ('warn', True, True, ['engine-take', 'engine-choose'], True),
          'placed': ('none', False, False, [], False), 'loaded': ('none', False, False, [], False)},
         'absent: no coloured edge, a fold with its chevron, the two ways and the link of the publisher’s page; not recognised: the orange edge only; placed and loaded: ONE line of state, no chevron, no body, no button, no edge', what='states')
    c.eq({k: (v['title'], v['line']) for k, v in st.items()},
         {'absent': (True, 'Python (pas de module compilé sur ce poste). Les calculs de route sont plus lents.'),
          'unrecognised': (True, 'Python. Le module compilé livré n’est pas reconnu : il n’est pas chargé. Reprenez-le sur la page de l’éditeur.'),
          'placed': (True, 'Module compilé en place. Il servira au prochain démarrage du lanceur.'), 'loaded': (True, 'Module compilé (Rust).')},
         'the name « Moteur de route » and, under it, the sentence of the state (the words of the ergonomist, no prefix, no remedy of the console)', what='sentences')
    c.eq({k: (v['what'], v['file'], v['labels'], v['noOld'], v['leak']) for k, v in st.items() if k in ('absent', 'unrecognised')},
         {k: (True, True, [True, True, True], False, False) for k in ('absent', 'unrecognised')},
         'the description, « Fichier attendu : « name ». », the three existing labels (nothing renamed), never « page de la version », no path', what='body')
    c.eq([out['fold'], out['foldOpen'], out['working']], [[True, False], True, [True, True]], 'closed to begin with, an opening by hand is kept, the two buttons are greyed while an operation runs', what='fold')
    box = '<div data-chapter="route-engine" data-engine-box></div>'      # the box stays (renderBuild redraws it when engine/plan answers), the fold is not in it
    c.eq([out['noPlan'], out['noVerbs'], out['noTake'], out['level1'], out['level2'], out['level1calls']], [box, box, box, [False, ''], True, 0],
         'not drawn (an empty box, no fold): nothing to give (the installed form, a system off the table, a module compiled here), no verbs, no verb `engine/take`, level 1; the chapter is at level 2', what='not drawn')
    c.eq([out['readSent'][0], out['readSent'][1]], [[['regen/job', 'engine', 'plan', {}]], {'state': 'absent', 'file': name}], 'the page asks the state with `{}` only and keeps { state, file }', what='read')
    c.eq(out['readHostile'], [None] * 6, 'nothing to give, an unknown state, a file name that has not the closed form, a path, a refusal, no answer: nothing is drawn', what='hostile read')
    c.eq([out['untrusted'], out['take'][0], out['take'][1], out['take'][2]],
         [0, [['regen/job', 'engine', 'take', {'from': 'downloads'}], ['regen/job', 'engine', 'plan', {}]], [['Module compilé en place. Il servira au prochain démarrage du lanceur.', 'ok']], {'state': 'placed', 'file': name}],
         'a click that is not a real one sends nothing; two touches are ONE job `{ from: downloads }` and nothing else; the success is a notification and the state is read again', what='take')
    ref = out['txe']['reasons']
    ex = lambda k, f='': [[ref[k].replace('{f}', f), 'err']]
    c.eq(out['refusals'], {'other_system': ex('other-system'), 'other_version': ex('other-version'), 'invalid': ex('invalid'), 'write': ex('write-failed'), 'nofile': ex('no-file', name),
                           'nofile_hostile': ex('no-file', name), 'installed': ex('invalid'), 'unavailable': ex('invalid'), 'hostile': ex('invalid'), 'giant': ex('invalid'),
                           'nothing': ex('invalid'), 'noResult': ex('invalid')},
         'a refusal is the closed sentence of its code (no file: the expected name, the one the launcher built); anything else, no answer, a hostile text: « not the expected module »; never the launcher’s text', what='refusals')
    c.eq([out['pickUntrusted'], out['pick']], [[0, None], [1, 'route_core', '']], 'the picker opens on a real click only, for the source route_core', what='pick')
    up = out['upGood']
    c.eq([up[0], up[1], up[2]], [[['base/upload', 5000, {'name': 'route-core.zip', 'source': 'route_core'}]], [['regen/job', 'engine', 'take', {'from': 'upload'}], ['regen/job', 'engine', 'plan', {}]],
                                 [[ref and out['txe']['states']['placed'], 'ok']]],
         'the chosen file goes to the existing deposit with the source route_core, then is taken `{ from: upload }`, then the state is read again', what='upload')
    c.eq([[x[0] for x in (out['upBig'], out['upEmpty'], out['upNone'])], [x[2][0][0] if x[2] else None for x in (out['upBig'], out['upEmpty'])], out['upNone'][2]],
         [[[], [], []], [ref['invalid'], ref['invalid']], []], 'a file of more than 4 MiB (the ceiling of the build farm), an empty one: refused on the page, nothing sent; no file: nothing', what='bounds')
    c.eq(out['upRefused'], {'unrecognised': [[], [[ref['invalid'], 'err']]], 'disk': [[], [[ref['write-failed'], 'err']]], 'too_large': [[], [[ref['invalid'], 'err']]], 'none': [[], [[ref['invalid'], 'err']]],
                            'wrong': [[], [[ref['invalid'], 'err']]]},
         'a refused deposit: disk is « could not be written », everything else « not the expected module »; the file is never taken', what='refused upload')
    c.eq([out['langs'], out['reasons'], out['states4']], [[], sorted(['other-system', 'other-version', 'invalid', 'no-file', 'write-failed']), sorted(['absent', 'unrecognised', 'placed', 'loaded'])],
         'every text is [fr, en, de, es]; the reasons are the closed codes of the verb that have a sentence; the states are those of the plan', what='four languages')
    src = (ROOT / 'modules' / 'data' / 'engine.js').read_text(encoding='utf-8')
    c.eq([re.findall(r'\binnerHTML\b', src), 'isTrusted' in src or 'trusted' in src], [[], True], 'engine.js writes no innerHTML', what='no innerHTML')


@case('K2527', 'O4, one resolver of the data folder in the route side (tools/data_root.py, B7): no file of tools/route_engine, no route_matrix.py and no scope_table.py composes `<root>/data` itself '
      'or reads an environment variable that names the folder of the data (SOG_DATA): the default folder of the engine and of the matrix is asked to data_root.default', 'K',
      static=True, tags=('route-core',), rule='The ergonomist, O4: one function says where the folder of the data is; a second default (an environment variable) is a second way to read the data of the user')
def k2527(c):
    import re
    tools = ROOT / 'tools'
    left = []
    for p in sorted((tools / 'route_engine').glob('*.py')) + [tools / 'route_matrix.py', tools / 'scope_table.py']:
        for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            code = line.split('#')[0]
            if re.search(r"(root|ROOT)\s*/\s*['\"]data['\"]|join\([^)]*['\"]data['\"]\)|SOG_DATA", code):
                left.append(f'{p.relative_to(ROOT).as_posix()}:{n}')
    c.eq(left, [], 'no second default of the data folder in the route side (the lines that still compose it are listed)', what='composers')
    c.ok('data_root.default(' in (tools / 'route_engine' / 'engine.py').read_text(encoding='utf-8'), 'engine', 'the engine asks data_root.default')


@case('K2528', 'O4, the route engine reads the folder it is given: with engine.DATA_DIR set (what the launcher gives from its --data) Nav reads THAT folder and never `<root>/data` '
      'of the same root; with none given its default is data_root.default(root)', 'K', static=True, tags=('route-core',),
      rule='The ergonomist, O4: a launcher started with --data never makes the route engine read <suite>/data')
def k2528(c):
    import datetime
    import tempfile
    engine, _ = _engine()
    import data_root
    saved = engine.DATA_DIR

    def looked_at(root):
        """Which folder Nav looked at: NoBase = the folder has no sia/base; NoAirways = it has one (empty), the read went on."""
        try:
            engine.Nav(root, datetime.date(2026, 6, 10))
        except engine.NoBase:
            return 'no base'
        except engine.NoAirways:
            return 'a base'
        return 'a Nav'
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            root, other = os.path.join(td, 'suite'), os.path.join(td, 'copy')
            os.makedirs(os.path.join(root, 'data', 'sia', 'base'))      # the data of the suite HAS a base; the folder given has none
            os.makedirs(other)
            engine.DATA_DIR = other
            c.eq(looked_at(root), 'no base', 'a folder given is the folder read: the base of <root>/data is not looked at', what='given')
            engine.DATA_DIR = None
            c.eq(looked_at(root), 'a base', 'none given: the default of the one function, <root>/data', what='default')
            c.eq(data_root.default(root), os.path.join(root, 'data'), 'and that is data_root.default', what='one function')
    finally:
        engine.DATA_DIR = saved
    import subprocess
    runs = {}
    for tool in ('route_matrix.py', 'scope_table.py'):      # the default of --data is computed when main() builds its arguments: --help runs that line (Sécurisation, 23 Dec 2026)
        r = subprocess.run([sys.executable, '-I', str(c.root / 'tools' / tool), '--help'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, cwd=str(c.root),
                           env=dict(os.environ, PYTHONUTF8='1'))
        runs[tool] = (r.returncode, 'usage' in r.stdout.lower(), (r.stderr.strip().splitlines() or [''])[-1][:120])
    c.eq(runs, {t: (0, True, '') for t in runs}, 'both tools start: main() builds its arguments, the default folder included, without an error', what='main runs')
