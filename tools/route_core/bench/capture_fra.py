"""Banc du prototype Rust : enregistre chaque appel de fra.Fra.graph (le graphe de route libre) pendant les vols de référence.
argv : tools, data, dossier de sortie. Un fichier JSON par vol : les lignes de la liste FRA (une fois), puis par appel ses paramètres,
les arcs que l'appel a ajoutés au graphe (dans l'ordre, par nœud), les entrées et sorties écartées, le travail des voisins et le temps Python."""
import sys, time, json, os
sys.path.insert(0, sys.argv[1])
from route_engine import plan, fra, rad_flight
D, OUT = sys.argv[2], sys.argv[3]
base = dict(fl=350, mode='calculate', alternatives=True, proposals=True, sections=True, use_procedures=True, enable_fra=True, date='2026-12-18T10:00:00Z')
FLIGHTS = [('LFPG', 'LIRF', {}), ('LFBO', 'EDDF', {}), ('LFMN', 'EGLL', {}), ('LFRS', 'LFBD', {'fl': 190}), ('EGLL', 'KJFK', {'fl': 370})]
REC = None
orig = fra.Fra.graph

def pos(p): return [p['lat'], p['lon']]

def wrapped(self, g, dep, arr, fl, when, via=(), steps=False, density='normal'):
    if REC is None: return orig(self, g, dep, arr, fl, when, via, steps, density)
    nav = self.nav
    if REC['records'] is None:
        REC['records'] = [[r['key'], r['id'], r['area'], r['enroute'], r['terminal'], r['arr'], r['dep'], r['flos'], r['lower'], r['upper'], r['time'], bool(r['remarks']), r['row'], r['cycle']]
                          + pos(nav.nodes[r['key']]) for r in self.records]
    lvls = fra.LEVEL_HINT if fra.LEVEL_HINT and fl in fra.LEVEL_HINT else frozenset((fl,))
    ckey = (dep, arr, tuple(via), when.isoformat(timespec='minutes'), bool(steps), density, lvls)
    hit = bool(self._neigh and self._neigh[0] == ckey)
    resolved = nav.resolve_sequence(via, nav.resolve(dep), nav.resolve(arr))
    before = {u: len(es) for u, es in g.items()}
    pairs = self.near_pairs
    t = time.perf_counter()
    out = orig(self, g, dep, arr, fl, when, via, steps, density)
    el = time.perf_counter() - t
    added = []
    for u, es in out.items():
        new = es[before.get(u, 0):]
        if new:
            added.append([u, [[v, e.get('kind'), e.get('fra_area'), e['nm'], e.get('lower'), e.get('upper'), bool(e.get('chained')), e.get('from_role'), e.get('to_role'), e.get('fra_rows')] for v, e in new]])
    REC['calls'].append(dict(dep=dep, arr=arr, dep_pos=pos(nav.ads[dep]), arr_pos=pos(nav.ads[arr]), fl=fl, hour=when.hour, minute=when.minute, summer=rad_flight.summer_time(when), via=list(via), steps=bool(steps), density=density,
                             lvls=sorted(lvls), ckey=repr(ckey), hit=hit, resolved=[[k] + pos(nav.nodes[k]) for k in resolved], added=added, discards=self.discards,
                             near_pairs=self.near_pairs - pairs, py_s=el))
    return out

fra.Fra.graph = wrapped
run = lambda dep, arr, more: plan.compute(dict(base, dep=dep, arr=arr, **more), D, D + '/route/rad.json.gz', D + '/route/fra.json.gz')
run('LFPG', 'LIRF', {'fl': 330})
for dep, arr, more in FLIGHTS:
    REC = dict(records=None, calls=[])
    run(dep, arr, more)
    name = f'{dep}-{arr}'
    rec, REC = REC, None
    json.dump(dict(flight=name, corridor=fra.CORRIDOR_EXCESS_NM, records=rec['records'] or [], calls=rec['calls']), open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(name, 'appels', len(rec['calls']), 'repris du cache', sum(c['hit'] for c in rec['calls']), 'py', round(sum(c['py_s'] for c in rec['calls']), 2), 's', flush=True)
