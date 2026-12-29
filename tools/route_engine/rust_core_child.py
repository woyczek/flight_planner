"""Le premier chargement du module compilé, dans un processus à part (rust_core.trial, par pdf_guard : python -I, environnement nettoyé, délai et
mémoire bornés) : une panique, un abandon ou une erreur de segmentation du module arrêtent CE processus, jamais le lanceur.

Usage (rust_core seul le lance) : python -I rust_core_child.py <copie du module> <fichier de sortie> <empreinte des sources attendue>. L'enfant
charge la copie, compare son empreinte des sources (SOURCES) à celle que le parent lui donne (le manifeste d'un module livré, dont l'archive ne
porte aucun fichier source ; celle des fichiers pour un module de ce poste ; sans troisième argument, celle des fichiers), puis fait UN calcul fixe de routes de rechange sur un petit graphe inventé, en Python puis par
le module, et écrit { "verdict": "ok" | "sources" | "differs" } dans le fichier de sortie. Une erreur au chargement ou pendant le calcul : sortie
non nulle, aucun verdict (le parent la lit comme un refus). Bibliothèque standard et route_engine seulement.
"""
import importlib.machinery
import importlib.util
import json
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # -I ne pose pas le dossier du script : tools/ est posé ici


def extension(path):
    """Le module chargé depuis `path` comme le lanceur le chargera (une extension compilée)."""
    loader = importlib.machinery.ExtensionFileLoader('route_core_native', path)
    spec = importlib.util.spec_from_file_location('route_core_native', path, loader=loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def _nav(engine):
    """Un Nav sans base : une grille inventée de points à 30 NM, des voies de deux sortes de bandes (pieds entiers, un plancher flottant), un vol."""
    nav = engine.Nav.__new__(engine.Nav)
    nav.nodes = {}
    g = engine.RoutingGraph()
    g.flight = dict(departure=0, ceiling=35000, free_departure=True, arrival=0, speed_kt=450, climb_fps=30, descent_fps=25, strict=False, free_arrival=True)

    def key(i, j):
        name = f'P{i}{j}'
        nav.nodes.setdefault(name, {'id': name, 'lat': 45.0 + i * 0.5, 'lon': 2.0 + j * 0.7})
        return name

    for i in range(4):
        for j in range(5):
            for di, dj, route in ((0, 1, f'UN{i}'), (1, 0, f'UM{j}'), (1, 1, 'UZ9')):
                if i + di < 4 and j + dj < 5:
                    a, b = key(i, j), key(i + di, j + dj)
                    e = dict(route=route, kind='AIRWAY', nm=engine.nm(nav.nodes[a], nav.nodes[b]), lower=2500.5 if route == 'UZ9' else 0, upper=46000)
                    g.setdefault(a, []).append((b, e))
    g.setdefault(key(3, 4), [])
    nav.routing_graph = lambda *a, **k: (g, 'P00', 'P34')
    nav.resolve_vias = lambda g_, s, e, via: ()
    nav.format_path = lambda dep, path, via=(): path
    return nav


def _run(engine, rust_core, module):
    """Les routes de rechange du vol inventé, avec le module `module` (None : Python seul), et le moteur qui a servi."""
    nav = _nav(engine)
    rust_core._state.update(module=module, engine='python', cause=None)
    paths = nav.alternate_routes('P00', 'P34', 350, 30, count=3)
    edges = [[(a, b, e['route'], e['nm'], e.get('_cost')) for a, b, e in p] for p in paths]
    band = nav.last_search.get('band')
    return edges, dict(nav.last_search, seconds=None), [type(x).__name__ for x in band or ()], nav.states_total, rust_core._state['engine']


def verdict(module, sources=None):
    """« sources » (le module porte une autre empreinte que `sources`, par défaut celle des fichiers), « ok » (les réponses de Python, servies par le
    module) ou « differs »."""
    sys.path.insert(0, TOOLS)
    from route_engine import engine, rust_core
    rust_core._journal = lambda text: None      # un repli dans l'enfant n'est pas un repli du lanceur
    if getattr(module, 'SOURCES', None) != (rust_core.fingerprint() if sources is None else sources):
        return 'sources'
    python = _run(engine, rust_core, None)
    rust = _run(engine, rust_core, module)
    return 'ok' if rust[-1] == 'rust' and python[-1] == 'python' and rust[:-1] == python[:-1] else 'differs'


def main(argv, load=extension):
    copy, out = argv[0], argv[1]
    said = verdict(load(copy), argv[2] if len(argv) > 2 else None)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'verdict': said}, f)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
