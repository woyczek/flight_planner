"""Copie de tools/ avec les crochets du banc du lot 2 (coûts, bandes RAD, routes de rechange) posés dans route_engine/engine.py.
argv : dossier tools source, dossier de sortie (il reçoit tools/). Le dépôt n'est pas modifié : les crochets ne vivent que dans la copie."""
import shutil, sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2]) / 'tools'
shutil.copytree(src, out, ignore=shutil.ignore_patterns('__pycache__', 'route_core'))
p = out / 'route_engine' / 'engine.py'
s = p.read_text(encoding='utf-8')
EDITS = [
    ("            g={u:[(v,dict(e,_cost=planning.edge_cost(e,terminal))) for v,e in es] for u,es in g.items()}\n            base=(g,used_procs,a,b,restricted,capped_any,fra_disc)\n",
     "            _t0=time.perf_counter();g={u:[(v,dict(e,_cost=planning.edge_cost(e,terminal))) for v,e in es] for u,es in g.items()};_tc=time.perf_counter()-_t0\n"
     "            HOOK and HOOK.base(self,g,terminal,_tc)\n            base=(g,used_procs,a,b,restricted,capped_any,fra_disc)\n"),
    ("        out={}\n        for u,edges in g.items():\n            allowed=[]\n", "        _t0=time.perf_counter()\n        out={}\n        for u,edges in g.items():\n            allowed=[]\n"),
    ("        graph=RoutingGraph(out)\n", "        _tr=time.perf_counter()-_t0\n        graph=RoutingGraph(out)\n"),
    ("        self.graph_seconds=round(time.perf_counter()-built,3)\n",
     "        HOOK and HOOK.rad(self,g,graph,point_rules,segment_rules,procedure_rules,fl,_tr)\n        self.graph_seconds=round(time.perf_counter()-built,3)\n"),
    ("        mandatory=self.resolve_vias(g,start,end,via);selected=[];seen=set();usage=collections.Counter()\n",
     "        mandatory=self.resolve_vias(g,start,end,via);selected=[];seen=set();usage=collections.Counter()\n"
     "        _alt=HOOK and HOOK.alt_in(self,g,start,end,mandatory,count,bool((terminal or {}).get('require_fra')));_ta=_time_mod.perf_counter();_mods=[]\n"),
    ("            modified.flight=g.flight\n", "            modified.flight=g.flight;_mods.append(modified)\n"),
    ("        return [(self.format_path(dep,p,via),p) if return_paths else self.format_path(dep,p,via) for p in selected]\n",
     "        HOOK and HOOK.alt_out(self,_alt,selected,_mods,_time_mod.perf_counter()-_ta)\n"
     "        return [(self.format_path(dep,p,via),p) if return_paths else self.format_path(dep,p,via) for p in selected]\n"),
    ("class RoutingGraph(dict):", "import time as _time_mod\nHOOK=None\nclass RoutingGraph(dict):"),
]
for old, new in EDITS:
    if s.count(old) != 1:
        sys.exit('crochet introuvable (le moteur a changé) : ' + old[:70])
    s = s.replace(old, new)
p.write_text(s, encoding='utf-8')
print('copie à crochets :', out)
