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
  * K1994 a tweak of the pilot that only changes a cost (objective, preference for free route, fuel model) keeps the structure of the
    graph: those fields are read by the cost of an edge only, never by what builds the graph; the graphs kept from one request to the
    next stay bounded.
  * K1996 a RAD condition is analysed once from its text alone (rad_flight.compiled, a tree of tuples kept for the next routes), then judged
    for each route: the verdicts are the written ones for two invented flights, a second judgement reads no text again, a text over the
    bound is neither decided nor kept, a dense text over MAX_KEPT_TEXT is judged without being kept, and the kept forms are bounded in
    signs of text (the least recently read forgotten first).
"""
import os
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
    c.eq(rust_core.CAUSES, ('absent', 'sources', 'error', 'timeout', 'chosen'), 'the causes are five closed codes, four of a fallback and « chosen » (Python chosen on this workstation, K2020; the ergonomist\'s words are the screen\'s)', what='codes')

    module = rust_core.active()
    if module is None:
        c.eq(rust_core.status()['cause'] in ('absent', 'sources', 'error'), True, 'no module compiled here (or another build): the cause is a closed code, the answers are Python\'s', what='absent')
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
         (200, ['built', 'cause', 'engine', 'module', 'ready', 'when'], True, True, True), 'the workstation gets status(): the engine, whether the module serves, a closed cause', what='shape')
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


def _fra_run(fra, rust_core, module, records_edit=None):
    """The graphs of one click (three levels, then wide, then with steps and a via) with the Rust core `module` (None: Python alone)."""
    import datetime
    f = _fra_world(fra)
    if records_edit:
        records_edit(f)
    nav = f.nav
    saved, hint = dict(rust_core._state), fra.LEVEL_HINT
    rust_core._state.update(module=module, cause=None)
    out = []
    try:
        when = datetime.datetime(2026, 12, 18, 10, 0)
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
        c.eq(rust_core.status()['cause'] in ('absent', 'sources', 'error'), True, 'no module compiled here (or another build): the graph is Python\'s', what='absent')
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
    saved = (dict(rust_core._state), rust_core.CHEMIN, rust_core.CHOICE)
    def fresh():
        rust_core._state.update(module=False, engine='python', cause=None, when=None)
        return rust_core.active(), rust_core._state['cause']
    try:
        with tempfile.TemporaryDirectory() as td:
            rust_core.CHEMIN, rust_core.CHOICE = Path(td) / 'release' / 'not_a_module.bin', Path(td) / 'engine-choice'
            rust_core.CHOICE.write_text('python\n', encoding='utf-8')
            no_module = fresh()
            rust_core.CHEMIN.parent.mkdir()
            rust_core.CHEMIN.write_bytes(b'not a library')      # a « module » that cannot load: trying it gives « error »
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
        rust_core.CHEMIN, rust_core.CHOICE = saved[1], saved[2]
    c.eq((no_module, chosen), ((None, 'absent'), (None, 'chosen')), 'python chosen: « absent » without a compiled module, « chosen » with one (the module is not tried)', what='chosen')
    c.eq(reads, {'none': (False, 'error'), 'rust': (False, 'error'), 'upper': (False, 'error'), 'long': (False, 'error'), 'python': (True, 'chosen'),
                 'folder': (False, 'error')}, 'only the word « python » chooses it; anything else is the path of before (the module is tried)', what='file')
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
             ('an unread free-route window is refused at every hour', lambda: fra.time_ok('22:30 - 04:00 (21:30 - 03:00)', passage), (None, False))]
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
    saved = (plan.fingerprint, plan._CONTEXTS)
    plan.fingerprint = lambda: 'S'
    plan._CONTEXTS = Every({'sig': 'S', 'nav': 'N', 'rad': 'R', 'at': 0, 'horizon': kept})
    try:
        ctx = _horizon_of(lambda: plan.context({}, 'root'))
    finally:
        plan.fingerprint, plan._CONTEXTS = saved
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
    G['_book'] = lambda rad_file: (rad_file, state['no_rad'])
    RC.signature = lambda d, r, f: state['sig']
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
    ('rust_core.py', '_state.update(cause=cause, when=int(time.time() * 1000))', 'the time of a fallback of the module, for the diagnostic')]
REPLAYED = 'its horizon is kept with it and replayed at each use (clock.record / replay)'
NO_TIME = 'does not depend on the hour'
CACHES = {
    'CACHE': 'dct_limits, fra_floor: the RAD rows active on the day (key: the book and the day of the RAD, K2085): ' + DAY,
    '_fra_graph_cache': REPLAYED, '_routing_cache': REPLAYED, '_routing_base': REPLAYED, '_fra_recovery_graph_cache': REPLAYED,
    '_fra_recovery_horizons': 'the horizons of the regional graphs', '_clock_memo': REPLAYED, '_CONTEXTS': REPLAYED,
    '_match': 'the aerodrome groups of the RAD: ' + NO_TIME, '_blk': 'the all-day prohibitions: ' + DAY,
    '_turn_cache': 'the geometry of the turns: ' + NO_TIME, '_portions': 'the portions of airways: ' + NO_TIME, '_way_adj': 'the neighbours along an airway: ' + NO_TIME,
    'date_in': 'a date written as text: ' + NO_TIME, '_tokens': 'the words of a rule text: ' + NO_TIME, '_dir_routes': 'the direction of the airways: ' + NO_TIME,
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
    rows = [p.read_text(encoding='utf-8').splitlines() for p in sorted((ROOT / 'frame/aerodb/test/fixtures/eaip/LFBD').glob('*.rows.txt'))]

    def parse(path, *a, **k):
        time.sleep(0.25)
        return [rows[hash(str(path)) % len(rows)]]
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
