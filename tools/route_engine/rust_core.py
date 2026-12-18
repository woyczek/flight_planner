"""Le cœur Rust du moteur de route (tools/route_core) : deux moteurs, Python reste la référence.

La boucle d'essais des routes de rechange (`Nav.alternate_routes` : des recherches A* répétées sur le même graphe) passe par le module
compilé `route_core_native` quand trois choses sont vraies : son fichier est là où la compilation locale le pose (CHEMIN, jamais un
chemin venu d'une requête ni d'une variable), il a été construit depuis les sources du dépôt (son empreinte = celle des fichiers de
SOURCES), et l'appel aboutit. Sinon le moteur Python fait le calcul, comme avant : sans compilation locale, rien ne change.

La bascule est UNE, ici : `active()`. La variable d'environnement ROUTE_CORE=python force le moteur Python (un essai, une panne qu'on
veut écarter). Toute panne du module (exception, panique Rust) est écrite au journal du lanceur, le calcul est refait en Python et le
module n'est plus appelé jusqu'au redémarrage : le pilote ne voit jamais d'erreur venue du module. `status()` dit quel moteur a servi
au dernier calcul et la cause du dernier repli (le diagnostic de Maintenance).

Une recherche seule (`Nav._search`) reste en Python : convertir le graphe coûte plus que la recherche, qui n'en parcourt qu'une partie.
Les réponses sont les mêmes au bit près, types compris (banc : tools/route_core/bench ; un cas sur des données inventées) ; les
chemins rendus portent les arêtes du graphe Python elles-mêmes (le module rend des rangs d'arcs, jamais des copies).
Maintenir les deux : une règle de la recherche ou des routes de rechange changée dans engine.py l'est aussi dans
tools/route_core/src/core.rs, dans le même commit (tools/route_engine/README.md, « Deux moteurs »).
"""
import importlib.machinery
import importlib.util
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / 'route_core'
SOURCES = (ROOT / 'src' / 'core.rs', ROOT / 'src' / 'fra.rs', ROOT / 'py' / 'src' / 'lib.rs')      # dans l'ordre de py/build.rs
FILE = {'win32': 'route_core_native.dll', 'darwin': 'libroute_core_native.dylib'}.get(sys.platform, 'libroute_core_native.so')
CHEMIN = ROOT / 'py' / 'target' / 'release' / FILE      # là où `cargo build --release` (dans tools/route_core/py) pose le module
ALGORITHM = 'A* / labels altitude non dominés'
MAX_GRAPHS = 8

_lock = threading.Lock()
_state = {'module': False, 'engine': 'python', 'cause': None, 'when': None}      # module : False pas encore cherché, None écarté, sinon le module
_GRAPHS = {}         # (id(graphe), bare) -> (graphe, signature, conversion) : les derniers graphes convertis (le graphe gardé ici ne peut pas être remplacé par un autre au même id)


def _journal(text):
    """Une ligne au journal du lanceur (sa console) ; sur la sortie d'erreur hors du lanceur. Ne lève jamais."""
    try:
        import console_log
        console_log.emit('Moteur de route : ' + text)
    except Exception:
        try:
            print('Moteur de route : ' + text, file=sys.stderr)
        except Exception:
            pass


def fingerprint():
    """L'empreinte des sources du module (FNV-1a 64 bits, comme py/build.rs) ; None si une source manque."""
    h = 0xcbf29ce484222325
    try:
        for path in SOURCES:
            for b in path.read_bytes():
                h = ((h ^ b) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    except OSError:
        return None
    return f'{h:016x}'


def _drop(cause):
    """Le module est écarté jusqu'au redémarrage ; la cause est gardée (diagnostic) et dite au journal."""
    _state.update(module=None, cause=cause, when=time.strftime('%Y-%m-%d %H:%M:%S'))
    _journal('cœur Rust écarté, calcul en Python (' + cause + ')')


def active():
    """LA bascule : le module si les deux moteurs peuvent servir, sinon None (le moteur Python fait tout). Cherché une fois par processus."""
    with _lock:
        if _state['module'] is False:
            _state['module'] = None
            if os.environ.get('ROUTE_CORE', '').strip().lower() == 'python':
                _state['cause'] = 'ROUTE_CORE=python'
            elif not CHEMIN.is_file():
                _state['cause'] = 'module non compilé sur ce poste'
            else:
                try:
                    loader = importlib.machinery.ExtensionFileLoader('route_core_native', str(CHEMIN))
                    spec = importlib.util.spec_from_file_location('route_core_native', str(CHEMIN), loader=loader)
                    module = importlib.util.module_from_spec(spec)
                    loader.exec_module(module)
                except BaseException as x:      # un module illisible ou d'une autre plateforme : le repli, jamais une erreur
                    if isinstance(x, (KeyboardInterrupt, SystemExit)):
                        raise
                    _drop(f'module illisible : {type(x).__name__}')
                    return None
                if getattr(module, 'SOURCES', None) != fingerprint():
                    _drop('module construit depuis d’autres sources : le recompiler')
                    return None
                _state['module'] = module
        return _state['module']


def status():
    """Le diagnostic : { engine : 'rust' ou 'python' (le moteur du dernier calcul de routes de rechange), cause : du dernier repli ou None, when, module, built }."""
    with _lock:
        return dict(engine=_state['engine'], cause=_state['cause'], when=_state['when'], module=str(CHEMIN), built=CHEMIN.is_file())


def _band(b, ty):
    """La bande rendue par le module, avec le type que Python lui aurait donné (le module suit int et float : bit 1 le bas, bit 2 le haut) :
    la réponse JSON écrit 5000 ou 5000.0 comme le moteur Python."""
    return (int(b[0]) if ty & 1 else b[0], int(b[1]) if ty & 2 else b[1])


def convert(module, nav, g, bare=False):
    """Le graphe `g` converti par le module, qui le lit lui-même (une fois par graphe : gardé tant que sa taille ne change pas). `bare` : sans le niveau
    d'atteinte des portes ni l'aire de route libre exigée (le graphe de travail des routes de rechange, refait à chaque essai par Python, ne les porte pas)."""
    sig = (len(g), sum(len(es) for es in g.values()), bare)
    hit = _GRAPHS.get((id(g), bare))
    if hit is not None and hit[0] is g and hit[1] == sig:
        return hit[2]
    fa = getattr(g, 'required_fra_area', None)
    out = module.RGraph.from_graph(g, nav.nodes, nav.__dict__.setdefault('_rc_intern', {}), list(nav.TURN_FREE_KINDS), getattr(g, 'flight', None),
                                   None if bare else getattr(g, 'goal_reach_ft', None), None if bare else fa, float(nav.TURN_MAX_DEG or 0))
    _GRAPHS[(id(g), bare)] = (g, sig, out)
    while len(_GRAPHS) > MAX_GRAPHS:
        _GRAPHS.pop(next(iter(_GRAPHS)))
    return out


def alternates(nav, engine, g, start, end, mandatory, count, require_fra):
    """La boucle de Nav.alternate_routes par le module : les chemins retenus (avec, pour une arête dont le lien avait déjà servi, la copie au coût
    majoré que Python aurait faite), ou NotImplemented : le moteur Python fait alors le calcul (module écarté, nœud absent du graphe, panne).
    Les réponses du moteur lui-même (budget atteint, garde-fou de temps) sont levées comme Python les lève."""
    module = active()
    if module is None:
        _state['engine'] = 'python'
        return NotImplemented
    states_before, last_before = getattr(nav, 'states_total', 0), getattr(nav, 'last_search', None)
    try:
        rg, names, index = convert(module, nav, g, bare=True)
        if any(k not in index for k in [start, end, *mandatory]):
            _state['engine'] = 'python'
            return NotImplemented
        begun = time.perf_counter()
        stop_at = begun + engine.SEARCH_CAP_S if engine.DEADLINE is None else min(begun + engine.SEARCH_CAP_S, engine.DEADLINE)
        rejected = [nav._rc_intern[t] for t in (nav.nat_rejected or ()) if t in nav._rc_intern]
        status_, paths, states, last = rg.alternates(index[start], index[end], [index[k] for k in mandatory], count, bool(require_fra), engine.STATE_CEIL,
                                                     states_before, rejected, stop_at - begun)
        out = []
        for p in paths:
            row = []
            for u, v, k, n in p:
                e = g[names[u]][k][1]
                if n or '_cost' not in e:
                    e = dict(e, _cost=e.get('_cost', e['nm']) * (1 + .4 * n))
                row.append((names[u], names[v], e))
            out.append(row)
    except BaseException as x:      # une panne du module (exception, panique Rust) : le repli, le Nav tel qu'avant l'appel
        if isinstance(x, (KeyboardInterrupt, SystemExit)):
            raise
        nav.states_total, nav.last_search = states_before, last_before
        _drop(f'panne pendant les routes de rechange : {type(x).__name__}: {x}'[:300])
        _state['engine'] = 'python'
        return NotImplemented
    _state['engine'] = 'rust'
    nav.states_total = states
    seconds = round(time.perf_counter() - begun, 4)
    if last is not None:
        kind, expanded, work, truncated, fra_reachable, band, cost, band_ty = last
        if kind == 'path':
            nav.last_search = dict(algorithm=ALGORITHM, expanded=expanded, work=work, seconds=seconds, found=True, fra_reachable=fra_reachable, band=_band(band, band_ty), cost=cost)
        elif kind == 'none':
            nav.last_search = dict(algorithm=ALGORITHM, expanded=expanded, work=work, seconds=seconds, found=False, fra_reachable=fra_reachable)
        else:
            nav.last_search = dict(algorithm=ALGORITHM, expanded=expanded, work=work, seconds=seconds, found=False, truncated='time' if kind == 'interrupted' else True, fra_reachable=fra_reachable)
    if status_ == 'interrupted':
        raise engine.interrupted(round(stop_at - begun))
    if status_ == 'raise':
        before = states - (last[1] if last else 0)      # le total d'états AVANT la recherche qui a levé : son plafond, comme Python l'a calculé
        cap = max(1, min(100000, engine.STATE_CEIL - before)) if engine.STATE_CEIL is not None else 100000
        raise ValueError(f'Budget de recherche atteint ({cap:,} états). Ce résultat ne prouve pas l’absence de route ; réduire les contraintes ou examiner la couverture des bases.'.replace(',', ' '))
    return out
