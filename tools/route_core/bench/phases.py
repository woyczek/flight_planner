"""Temps propres (hors appels imbriqués mesurés) des grandes parties du moteur, sans profileur, contexte chaud. argv : tools, data."""
import sys, time, collections, functools
sys.path.insert(0, sys.argv[1])
from route_engine import plan, engine, fra, rad_flight, procedures, planning
D = sys.argv[2]
base = dict(fl=350, mode='calculate', alternatives=True, proposals=True, sections=True, use_procedures=True, enable_fra=True, date='2026-12-18T10:00:00Z')
FLIGHTS = [('LFPG', 'LIRF', {}), ('LFBO', 'EDDF', {}), ('LFMN', 'EGLL', {}), ('LFRS', 'LFBD', {'fl': 190}), ('EGLL', 'KJFK', {'fl': 370})]
own = collections.Counter(); calls = collections.Counter(); stack = []

def timed(name, f):
    @functools.wraps(f)
    def w(*a, **k):
        t = time.perf_counter(); stack.append(0.0)
        try: return f(*a, **k)
        finally:
            el = time.perf_counter() - t; inner = stack.pop()
            own[name] += el - inner; calls[name] += 1
            if stack: stack[-1] += el
    return w

for cls, names in [(engine.Nav, ['routing_graph', '_search', 'graph', 'alternate_routes', 'terminal_gates', 'bridge_gap', 'connected', 'resolve', 'format_path']),
                   (engine.Rad, ['candidates', 'assess', 'evaluate'] )]:
    for n in names:
        if hasattr(cls, n): setattr(cls, n, timed(cls.__name__ + '.' + n, getattr(cls, n)))
for mod, names in [(fra, ['graph']), (rad_flight, ['evaluate', 'static_blocks', 'not_verified']), (planning, ['edge_cost'])]:
    for n in names:
        if hasattr(mod, n): setattr(mod, n, timed(mod.__name__.split('.')[-1] + '.' + n, getattr(mod, n)))
if hasattr(fra, 'FRA'):
    for n in ['graph', 'near_of']:
        if hasattr(fra.FRA, n): setattr(fra.FRA, n, timed('FRA.' + n, getattr(fra.FRA, n)))
for cls_name in dir(fra):
    c = getattr(fra, cls_name)
    if isinstance(c, type) and hasattr(c, 'graph') and cls_name != 'FRA': setattr(c, 'graph', timed(cls_name + '.graph', c.graph))
plan.compute = timed('TOTAL', plan.compute)
run = lambda dep, arr, more: plan.compute(dict(base, dep=dep, arr=arr, **more), D, D + '/route/rad.json.gz', D + '/route/fra.json.gz')
run('LFPG', 'LIRF', {'fl': 330})   # chauffe le contexte
own.clear(); calls.clear()
for dep, arr, more in FLIGHTS: run(dep, arr, more)
tot = own['TOTAL'] + sum(v for k, v in own.items() if k != 'TOTAL')
print(f'total {tot:.2f} s pour 5 vols')
for k, v in own.most_common(): print(f'{k:28s} {v:7.2f} s  {100*v/tot:5.1f} %  ({calls[k]} appels)')
