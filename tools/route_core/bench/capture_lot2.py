"""Banc du lot 2 du prototype Rust : coûts (planning.edge_cost), bandes RAD de routing_graph, alternate_routes. argv : tools (copie à crochets eng5), data, sortie."""
import sys, time, json, os
sys.path.insert(0, sys.argv[1])
from route_engine import plan, engine
D, OUT = sys.argv[2], sys.argv[3]
base = dict(fl=350, mode='calculate', alternatives=True, proposals=True, sections=True, use_procedures=True, enable_fra=True, date='2026-12-18T10:00:00Z')
FLIGHTS = [('LFPG', 'LIRF', {}), ('LFBO', 'EDDF', {}), ('LFMN', 'EGLL', {}), ('LFRS', 'LFBD', {'fl': 190}), ('EGLL', 'KJFK', {'fl': 370})]
num = lambda x: x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

def series(e):
    s = e.get('published_series')
    if not s: return 0
    return 1 | (2 if 'odd' in s else 0) | (4 if 'even' in s else 0)

class Hook:
    def __init__(s): s.bases = []; s.bidx = {}; s.rg = []; s.gidx = {}; s.alts = []; s.keep = []; s.nodes = set()
    def base(s, nav, g, terminal, tc):
        eidx = {}; edges = []; adj = []
        for u, es in g.items():
            row = []
            for v, e in es:
                if id(e) not in eidx:
                    eidx[id(e)] = len(edges); nc = e.get('node_constraints') or {}; nat = e.get('nat')
                    edges.append([e['nm'], e.get('_cost'), e.get('kind'), bool(e.get('connector')), bool(e.get('permission_error')), e.get('route'), e.get('procedure_id'),
                                  num(e.get('lower')), num(e.get('upper')), [nc.get('start_min'), nc.get('start_max'), nc.get('end_min'), nc.get('end_max')],
                                  e.get('planned_speed_kt') or 0, (nat or {}).get('track') if nat else None, bool(nat), e.get('fra_area'), series(e)])
                row.append([v, eidx[id(e)]]); s.nodes.add(v)
            s.nodes.add(u); adj.append([u, row])
        req = {k: terminal.get(k) for k in ('speed_kt', 'fra_preference', 'objective')}
        req['rates'] = (terminal.get('_fuel_model') or {}).get('rates') or {}
        s.keep.append(g); s.bidx[id(g)] = (len(s.bases), eidx)
        s.bases.append(dict(adj=adj, edges=edges, req=req, py_cost_s=tc))
    def rad(s, nav, g, graph, pr, sr, prr, fl, tr):
        bi, eidx = s.bidx[id(g)]
        changed = {}
        for u, es in graph.items():
            src = g.get(u, [])
            if len(es) != len(src) or any(a[1] is not b[1] for a, b in zip(es, src)):
                changed[u] = [[v, e.get('lower'), e.get('upper')] for v, e in es]
        rules = dict(point={k: [[r.get('lower_ft'), r.get('upper_ft')] for r in v] for k, v in pr.items()},
                     segment=[[list(k), [[r.get('lower_ft'), r.get('upper_ft')] for r in v]] for k, v in sr.items()],
                     procedure={str(k): [[r.get('lower_ft'), r.get('upper_ft')] for r in v] for k, v in prr.items()})
        s.keep.append(graph); s.gidx[id(graph)] = len(s.rg)
        s.rg.append(dict(base=bi, fl=fl, rules=rules, flight=getattr(graph, 'flight', None), changed=changed, py_rad_s=tr))
    def alt_in(s, nav, g, start, end, mandatory, count, require_fra):
        a = dict(rg=s.gidx.get(id(g)), start=start, end=end, mandatory=list(mandatory), count=count, require_fra=require_fra, ceil=engine.STATE_CEIL,
                 states_in=getattr(nav, 'states_total', 0), nat_rejected=sorted(nav.nat_rejected or ()))
        s.nodes.update([start, end, *mandatory]); s.alts.append(a); return a
    def alt_out(s, nav, a, selected, mods, ta):
        paths = []
        for p in selected:
            row = []
            for x, y, e in p:
                k = next((k for m in mods for k, (v, f) in enumerate(m.get(x, ())) if f is e and v == y), -1)
                row.append([x, y, k])
            paths.append(row)
        a.update(out='paths', paths=paths, py_s=ta, states_out=getattr(nav, 'states_total', 0))

orig_alt = engine.Nav.alternate_routes
def alt_wrap(self, *a, **k):
    if engine.HOOK is None: return orig_alt(self, *a, **k)
    n = len(engine.HOOK.alts)
    try: return orig_alt(self, *a, **k)
    except Exception as x:
        if len(engine.HOOK.alts) > n and 'out' not in engine.HOOK.alts[-1]: engine.HOOK.alts[-1].update(out='raise', type=type(x).__name__, states_out=getattr(self, 'states_total', 0))
        raise
engine.Nav.alternate_routes = alt_wrap
run = lambda dep, arr, more: plan.compute(dict(base, dep=dep, arr=arr, **more), D, D + '/route/rad.json.gz', D + '/route/fra.json.gz')
run('LFPG', 'LIRF', {'fl': 330})
for dep, arr, more in FLIGHTS:
    engine.HOOK = h = Hook()
    run(dep, arr, more)
    engine.HOOK = None
    nav = next(iter(plan._CONTEXTS.values()))['nav']
    nodes = {k: [nav.nodes[k]['lat'], nav.nodes[k]['lon'], nav.nodes[k].get('id')] for k in h.nodes if k in nav.nodes}
    name = f'{dep}-{arr}'
    json.dump(dict(flight=name, turn_max=engine.Nav.TURN_MAX_DEG, turn_free=list(engine.Nav.TURN_FREE_KINDS), nodes=nodes, bases=h.bases, rg=h.rg, alts=h.alts),
              open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(name, 'bases', len(h.bases), 'coût py', round(sum(b['py_cost_s'] for b in h.bases), 2), '; graphes RAD', len(h.rg), 'py', round(sum(r['py_rad_s'] for r in h.rg), 2),
          '; alternates', len(h.alts), 'py', round(sum(a.get('py_s', 0) for a in h.alts), 2), [a.get('out') for a in h.alts], flush=True)
