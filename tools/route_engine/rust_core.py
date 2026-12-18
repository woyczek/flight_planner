"""Le cœur Rust du moteur de route (tools/route_core) : deux moteurs, Python reste la référence.

La boucle d'essais des routes de rechange (`Nav.alternate_routes` : des recherches A* répétées sur le même graphe) passe par le module
compilé `route_core_native` quand trois choses sont vraies : son fichier est là où la compilation locale le pose (CHEMIN, jamais un
chemin venu d'une requête ni d'une variable), il a été construit depuis les sources du dépôt (son empreinte = celle des fichiers de
SOURCES), et l'appel aboutit. Sinon le moteur Python fait le calcul, comme avant : sans compilation locale, rien ne change.

La bascule est UNE, ici : `active()` (pour revenir au seul Python : supprimer tools/route_core/py/target). Toute panne du module
(exception, panique Rust) est écrite au journal du lanceur, le calcul est refait en Python et le module n'est plus appelé jusqu'au
redémarrage : le pilote ne voit jamais d'erreur venue du module. `status()` dit quel moteur a servi au dernier calcul et la cause du
dernier repli, un code fermé de CAUSES (le diagnostic de Maintenance ; le détail d'une erreur va au journal seulement).

Une recherche seule (`Nav._search`) reste en Python : convertir le graphe coûte plus que la recherche, qui n'en parcourt qu'une partie.
Les réponses sont les mêmes au bit près, types compris (banc : tools/route_core/bench ; un cas sur des données inventées) ; les
chemins rendus portent les arêtes du graphe Python elles-mêmes (le module rend des rangs d'arcs, jamais des copies).
Maintenir les deux : une règle de la recherche ou des routes de rechange changée dans engine.py l'est aussi dans
tools/route_core/src/core.rs, dans le même commit (tools/route_engine/README.md, « Deux moteurs »).
"""
import importlib.machinery
import importlib.util
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / 'route_core'
SOURCES = (ROOT / 'src' / 'core.rs', ROOT / 'src' / 'fra.rs', ROOT / 'py' / 'src' / 'lib.rs')      # dans l'ordre de py/build.rs
FILE = {'win32': 'route_core_native.dll', 'darwin': 'libroute_core_native.dylib'}.get(sys.platform, 'libroute_core_native.so')
CHEMIN = ROOT / 'py' / 'target' / 'release' / FILE      # là où `cargo build --release` (dans tools/route_core/py) pose le module
ALGORITHM = 'A* / labels altitude non dominés'
CAUSES = ('absent', 'sources', 'error', 'timeout')      # l'ergonome (18/12) : module absent de ce poste ; compilé sur d'autres sources (recompiler) ; erreur du module ; délai dépassé

_lock = threading.Lock()
_state = {'module': False, 'engine': 'python', 'cause': None, 'when': None}      # module : False pas encore cherché, None écarté, sinon le module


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


def _note(cause, detail):
    """Un repli : le code de CAUSES et son heure (époque en ms) gardés pour le diagnostic, le détail au journal seulement."""
    _state.update(cause=cause, when=int(time.time() * 1000))
    _journal(detail)


def _drop(cause, detail):
    """Le module est écarté jusqu'au redémarrage."""
    _state['module'] = None
    _note(cause, 'cœur Rust écarté, calcul en Python (' + detail + ')')


def active():
    """LA bascule : le module si les deux moteurs peuvent servir, sinon None (le moteur Python fait tout). Cherché une fois par processus."""
    with _lock:
        if _state['module'] is False:
            _state['module'] = None
            if not CHEMIN.is_file():
                _state['cause'] = 'absent'      # le cas ordinaire, sans heure ni ligne au journal
            else:
                try:
                    loader = importlib.machinery.ExtensionFileLoader('route_core_native', str(CHEMIN))
                    spec = importlib.util.spec_from_file_location('route_core_native', str(CHEMIN), loader=loader)
                    module = importlib.util.module_from_spec(spec)
                    loader.exec_module(module)
                except BaseException as x:      # un module illisible ou d'une autre plateforme : le repli, jamais une erreur
                    if isinstance(x, (KeyboardInterrupt, SystemExit)):
                        raise
                    _drop('error', f'module illisible : {type(x).__name__}')
                    return None
                if getattr(module, 'SOURCES', None) != fingerprint():
                    _drop('sources', 'module construit depuis d’autres sources : le recompiler (tools/route_core/compiler_coeur)')
                    return None
                _state['module'] = module
        return _state['module']


def status():
    """Le diagnostic (GET /__setup/workstation, champ routeEngine) : { engine : 'rust' ou 'python', le moteur du dernier calcul de routes de rechange ('python' avant le
    premier) ; ready : le module sert (cherché une fois, par active()) ; cause : un code de CAUSES (le dernier repli, ou pourquoi le module ne sert
    pas) ou None ; when : l'heure de ce repli (époque en ms) ou None ; built : le module est compilé à sa place ; module : cette place, un chemin du
    poste, jamais affiché }."""
    try:      # la ligne du diagnostic ne casse jamais le reste de la réponse de /__setup/workstation (Sécurisation)
        ready = active() is not None
        with _lock:
            return dict(engine=_state['engine'], ready=ready, cause=_state['cause'], when=_state['when'], built=CHEMIN.is_file(), module=str(CHEMIN))
    except Exception:
        return dict(engine=_state.get('engine', 'python'), ready=False, cause='error', when=None, built=False, module=str(CHEMIN))


def _band(b, ty):
    """La bande rendue par le module, avec le type que Python lui aurait donné (le module suit int et float : bit 1 le bas, bit 2 le haut) :
    la réponse JSON écrit 5000 ou 5000.0 comme le moteur Python."""
    return (int(b[0]) if ty & 1 else b[0], int(b[1]) if ty & 2 else b[1])


def convert(module, nav, g):
    """Le graphe `g` converti par le module, qui le lit lui-même, sans le niveau d'atteinte des portes ni l'aire de route libre exigée (le graphe de
    travail des routes de rechange, refait à chaque essai par Python, ne les porte pas). Rien n'est gardé (Sécurisation, M1) : la conversion sert
    à UNE boucle de routes de rechange et disparaît avec elle."""
    return module.RGraph.from_graph(g, nav.nodes, nav.__dict__.setdefault('_rc_intern', {}), list(nav.TURN_FREE_KINDS), getattr(g, 'flight', None),
                                    None, None, float(nav.TURN_MAX_DEG or 0))


def alternates(nav, g, start, end, mandatory, count, require_fra):
    """La boucle de Nav.alternate_routes par le module : les chemins retenus (avec, pour une arête dont le lien avait déjà servi, la copie au coût
    majoré que Python aurait faite), ou NotImplemented : le moteur Python fait alors le calcul (module écarté, nœud absent du graphe, panne).
    Les réponses du moteur lui-même (budget atteint, garde-fou de temps) sont levées comme Python les lève."""
    module = active()
    if module is None:
        _state['engine'] = 'python'
        return NotImplemented
    engine = sys.modules.get(__package__ + '.engine')      # ses budgets et garde-fous, lus à l'appel ; absent quand engine.py est lancé seul (python -m) :
    if engine is None:                                       # une seconde copie n'aurait pas les budgets du calcul en cours (Sécurisation) : Python calcule
        _state['engine'] = 'python'
        return NotImplemented
    states_before, last_before = getattr(nav, 'states_total', 0), getattr(nav, 'last_search', None)
    try:
        rg, names, index = convert(module, nav, g)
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
        _drop('error', f'panne pendant les routes de rechange : {type(x).__name__}: {x}'[:300])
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
    if status_ == 'interrupted':      # le garde-fou de temps : la réponse du moteur (Python, plus lent, n'aurait pas fini non plus) ; le module reste
        _note('timeout', 'routes de rechange interrompues par le garde-fou de temps (cœur Rust)')
        raise engine.interrupted(round(stop_at - begun))
    if status_ == 'raise':
        before = states - (last[1] if last else 0)      # le total d'états AVANT la recherche qui a levé : son plafond, comme Python l'a calculé
        cap = max(1, min(100000, engine.STATE_CEIL - before)) if engine.STATE_CEIL is not None else 100000
        raise ValueError(f'Budget de recherche atteint ({cap:,} états). Ce résultat ne prouve pas l’absence de route ; réduire les contraintes ou examiner la couverture des bases.'.replace(',', ' '))
    return out
