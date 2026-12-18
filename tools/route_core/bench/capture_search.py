"""Banc du prototype Rust : enregistre chaque appel de Nav._search pendant les vols de référence (graphe, paramètres, résultat, temps Python).
argv : tools, data, dossier de sortie, [vols…]. Un fichier JSON par vol : graphes dédoublonnés, nœuds, appels."""
import sys, time, json, os
sys.path.insert(0, sys.argv[1])
from route_engine import plan, engine, airway_permissions
D, OUT = sys.argv[2], sys.argv[3]
base = dict(fl=350, mode='calculate', alternatives=True, proposals=True, sections=True, use_procedures=True, enable_fra=True, date='2026-12-18T10:00:00Z')
FLIGHTS = [('LFPG', 'LIRF', {}), ('LFBO', 'EDDF', {}), ('LFMN', 'EGLL', {}), ('LFRS', 'LFBD', {'fl': 190}), ('EGLL', 'KJFK', {'fl': 370})]
want = set(sys.argv[4:])
orig = engine.Nav._search
REC = None

def series(e):
    s = e.get('published_series')
    if not s: return 0
    return 1 | (2 if 'odd' in s else 0) | (4 if 'even' in s else 0)

def dump_graph(nav, g):
    """Le graphe en tables : adjacence (ordre gardé) et arêtes, avec les bandes déjà lues (edge_band : fonction pure d'une arête)."""
    eidx = {}; edges = []; adj = []
    for u, es in g.items():
        row = []
        for v, e in es:
            k = id(e)
            if k not in eidx:
                eidx[k] = len(edges)
                sl, sh = nav.edge_band(e, 'start'); el, eh = nav.edge_band(e, 'end')
                nat = e.get('nat')
                edges.append([e['nm'], e.get('_cost'), e.get('kind'), bool(e.get('connector')), bool(e.get('permission_error')), e.get('route') == 'DCT',
                              sl, sh, el, eh, e.get('planned_speed_kt') or 0, (nat or {}).get('track') if nat else None, bool(nat), e.get('fra_area'), series(e)])
            row.append([v, eidx[k]])
            REC['nodes'].add(v)
        REC['nodes'].add(u)
        adj.append([u, row])
    flight = getattr(g, 'flight', None)
    return dict(adj=adj, edges=edges, flight=flight, reach=getattr(g, 'goal_reach_ft', None), fra_area=getattr(g, 'required_fra_area', None)), eidx

def wrapped(self, g, start, end, waypoints=(), require_fra=False, fra_already=False, initial_band=None, gate=False, goals=None, need=None, max_states=None, max_work=None):
    gid = id(g)
    if gid not in REC['gidx']:
        REC['keep'].append(g)
        gd, eidx = dump_graph(self, g)
        REC['gidx'][gid] = (len(REC['graphs']), eidx)
        REC['graphs'].append(gd)
    gi, eidx = REC['gidx'][gid]
    cap = max_states or 100000
    if engine.STATE_CEIL is not None: cap = max(1, min(cap, engine.STATE_CEIL - getattr(self, 'states_total', 0)))
    for k in list(waypoints) + [start] + ([end] if end is not None else []) + list(goals or ()): REC['nodes'].add(k)
    call = dict(g=gi, start=start, end=end, waypoints=list(waypoints), require_fra=bool(require_fra), fra_already=bool(fra_already), initial_band=list(initial_band) if initial_band else None,
                gate=bool(gate), goals=sorted(goals) if goals else None, need=need, cap=cap, work_cap=max_work or 0, nat_rejected=sorted(self.nat_rejected or ()))
    t = time.perf_counter()
    try:
        r = orig(self, g, start, end, waypoints, require_fra, fra_already, initial_band, gate, goals, need, max_states, max_work)
        call['py_s'] = time.perf_counter() - t
        ls = self.last_search
        pe = lambda p: [[a, b, eidx.get(id(e), -1)] for a, b, e in p]
        if goals: call['out'] = dict(kind='goals', reached={k: dict(path=pe(x['path']), cost=x['cost'], band=list(x['band'])) for k, x in r.items()})
        elif r is None: call['out'] = dict(kind='none')
        else: call['out'] = dict(kind='path', path=pe(r), cost=ls.get('cost'), band=list(ls.get('band') or ()))
        call['out'].update(expanded=ls.get('expanded'), work=ls.get('work'), truncated=ls.get('truncated'))
        REC['calls'].append(call)
        return r
    except Exception as x:
        call['py_s'] = time.perf_counter() - t
        call['out'] = dict(kind='raise', type=type(x).__name__, expanded=self.last_search.get('expanded'), work=self.last_search.get('work'), truncated=self.last_search.get('truncated'))
        REC['calls'].append(call)
        raise

engine.Nav._search = wrapped
for dep, arr, more in FLIGHTS:
    name = f'{dep}-{arr}'
    if want and name not in want: continue
    REC = dict(gidx={}, keep=[], graphs=[], calls=[], nodes=set())
    nav_holder = []
    t = time.perf_counter()
    plan.compute(dict(base, dep=dep, arr=arr, **more), D, D + '/route/rad.json.gz', D + '/route/fra.json.gz')
    total = time.perf_counter() - t
    nav = next(iter(plan._CONTEXTS.values()))
    nav = nav['nav']
    nodes = {}
    for k in REC['nodes']:
        n = nav.nodes.get(k) if hasattr(nav, 'nodes') else None
        if n is not None: nodes[k] = [n['lat'], n['lon'], n.get('id')]
    py = sum(c['py_s'] for c in REC['calls'])
    json.dump(dict(flight=name, total_s=total, turn_max=engine.Nav.TURN_MAX_DEG, turn_free=list(engine.Nav.TURN_FREE_KINDS), nodes=nodes, graphs=REC['graphs'], calls=REC['calls']),
              open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(name, 'calcul', round(total, 2), 's ; recherches', len(REC['calls']), 'en', round(py, 2), 's ; graphes', len(REC['graphs']), '; nœuds', len(nodes), '/', len(REC['nodes']), flush=True)
