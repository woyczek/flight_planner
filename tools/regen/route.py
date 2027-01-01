"""Le jeu « route » du lanceur : le calcul de route IFR de simulation et l'import des classeurs EUROCONTROL qu'il lit (SOG-0081, alpha.5) — chargé par regen_jobs.load_verbs().

Le moteur est RouteSim 2 (tools/route_engine : engine, fra, procedures, flight_profile copiés de E:/DEFA/rad sans retouche de fond ; plan.py porte plan() du serveur). Ce jeu ne contient que l'orchestration.

  · `route/compute` { dep, arr, route?, via?, fl, date?, mode?, radius?, dep_runway?, arr_runway?, speed_kt?, terminal_speed_kt?, climb_fpm?, descent_fpm?, allow_levels?, alternatives?, alternative_levels?, enable_fra?,
    level_strategy? } (demande FERMÉE : tout autre champ est refusé, voir route_engine/plan.py check_request ; le contrat de sortie est dans frame/aerodb/INTEGRATION.md « Route computation ») : le plan (route calculée ou
    contrôlée, segments avec leur état, mentions RAD, profil vertical, alternatives) sur la base AeroDB du poste (data/sia/base, data/proc), le RAD et les points FRA du cycle du vol (data/local/rad/rad_<cycle>.json.gz et fra_<cycle>.json.gz D'ABORD, puis les anciens data/route/rad.json.gz et fra.json.gz tant qu'ils existent : on n'y touche pas).
    Résultat { ok: True, plan, rad: { title, start } | null, fra: { start } | null, noRad?: true, radState, radCycle, fraState, fraCycle } ou { ok: False, reason: 'invalid' | 'failed', message } ; `noRad: true` : aucun livre RAD sur ce poste, la route est calculée SANS contrôle RAD (jamais refusée) ; `radState` : l'état du RAD du poste pour la date du vol, LU À LA RÉPONSE (jamais gardé avec le
    résultat) : `held` (un livre couvre la date), `absent` (aucun fichier RAD), `stale` (un fichier est là, aucun livre ne couvre la date) ; un `noRad: true` avec `held` : le RAD est arrivé depuis le calcul, la page propose de recalculer ; `radCycle` : le début (AAAA-MM-JJ) du cycle du livre tenu, `null` sans livre (ni chemin ni nom de fichier) ; `fraState` et `fraCycle` : les mêmes, pour les points FRA (une information pour la page Données : le FRA absent ne change ni `noRad` ni `radState`, le FRA reste manuel).
  · `route/import-rad` { dry?: vrai (par défaut), books?: [{ name, size }] } : lit les classeurs RAD (RAD_<cycle>_v….xlsx) et les points FRA (eurocontrol-airac-<cycle>-fra-points-….xlsx) de Téléchargements (comme base/pickup : le plan
    montre ce qui est là, le pilote choisit, la prise refuse un fichier qui n'est plus celui montré) et les COMPILE dans data/local/rad/ : un fichier par cycle et par sorte, `rad_<cycle>.json.gz` et `fra_<cycle>.json.gz` (un cycle du classeur remplace le même cycle ; les autres restent : une donnée compilée n'est jamais purgée),
    local au poste, SANS commit : jamais dans le dépôt des données (data/route/ n'est plus écrit : ni les fichiers, ni l'index). Rend { ok, dry, files: [{ name, size, kind: 'rad' | 'fra', cycle, title? }], taken: [noms], failed: [{ name, error }], rad: [cycles], fra: [cycles], commit, fraUnread?: [{ cycle, rows }] (les lignes FRA dont l'horaire n'est pas lu, par cycle pris, un cycle à 0 non listé), reason? }.
  · `route/fra-points` { date? } (SOG-0153, lecture seule) : les points du classeur FRA en vigueur à cette date (data/local/rad/ d'abord, l'ancien data/route/fra.json.gz en second), pour la LECTURE LOCALE de la page : { ok, cycle, count, _points: [[id, lat, lon, FIR]] } (« _points » : pour la page seule, jamais écrit) ; sans classeur { ok: False, reason: 'no-fra' }.
Licence des classeurs : EUROCONTROL NM (RAD et points FRA), usage de la compagnie, publiés dans son dépôt privé seulement ; la page le dit avant la prise (SOURCES, frame/aerodb/DECISIONS.md).
Python : bibliothèque standard (le lecteur de classeurs route_engine/xlsx.py ; pas d'openpyxl).
"""
import datetime
import os
import re
import sys
import threading

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le socle : merge_pending, inside, clean_error)

MAX_BOOKS = 12
_STAND_IN = []      # [dossier, fichier] : l'unique livre vide de ce processus (voir _book)
_STAND_IN_LOCK = threading.Lock()      # sa création, une fois, même quand deux fils la demandent ensemble
BOOK_MAX = 64 * 1024 * 1024
DATA_REL = ('route',)
RAD_REL = ('local', 'rad')      # D5 (the ergonomist, 23 Dec 2026): the RAD AND the FRA points live on the workstation, never in the data repository: one file per cycle and per kind in this one folder, `rad_<start of the cycle>.json.gz` and `fra_<start>.json.gz` = [ the book of that cycle ]
CYCLE_FILE = re.compile(r'(rad|fra)_([0-9]{4}-[0-9]{2}-[0-9]{2})\.json\.gz')      # ASCII digits only (« \d » also accepts the digits of other scripts)
MAX_CYCLE_FILES = 256      # the folder is a workstation's: never walked past this many entries


# ALPHA 7 (the ergonomist, 22 Dec 2026): the answer of a route computation that is refused or fails carries ONE code of this closed list and a constant sentence, NEVER the text of the exception (it may name a file or a path of the workstation:
# « Base introuvable : C:\\Users\\<account>\\… »). The detail goes to the console of the launcher (job.log, cleaned), nowhere else. The code is the one the engine gives (`code` of its exception), or the one that the launcher recognises
# by itself (the engine of an older head says « Base introuvable » in a ValueError: recognised, never copied).
FAULTS = {'no_base': 'No aeronautical base on this workstation.', 'no-airways': 'No airway in the navigation base of this workstation.', 'invalid': 'The request is not valid.', 'failed': 'The calculation failed.'}
# A base condition is not a fault of the request (23 Dec 2026, the capture of the user: « The request is not valid. » under « Calculer A → B » on a new base): the engine of this head refuses a base with no airway segment by a plain ValueError whose text
# is recognised here, never copied (the engine of Optimisation may carry the code itself, `code = 'no-airways'`: it is taken first). The request was CHECKED before the job (check_compute): a ValueError that is not coded is the engine's, never `invalid`.
LEGACY_TEXTS = (('Base introuvable', 'no_base'), ('Aucun segment airway', 'no-airways'))


def _fault(e, reason, job, ctx):
    code = getattr(e, 'code', None)
    if not isinstance(code, str) or code not in FAULTS:
        code = next((k for text, k in LEGACY_TEXTS if isinstance(e, ValueError) and str(e).startswith(text)), 'failed')
    try:
        job.log(f'route : {regen_jobs.clean_error(f"{type(e).__name__}: {e}", ctx)[:300]}')
    except Exception:  # noqa: BLE001 — the journal never changes the answer
        pass
    return {'ok': False, 'reason': reason, 'code': code, 'message': FAULTS[code]}


def _legacy_paths(data):
    """(rad.json.gz, fra.json.gz) de data/route/ : les ANCIENS emplacements (lus en second, jamais écrits ni supprimés)."""
    folder = os.path.join(data, *DATA_REL)
    return os.path.join(folder, 'rad.json.gz'), os.path.join(folder, 'fra.json.gz')


def cycle_file(data, kind, start):
    """Le chemin du fichier d'un cycle (kind : 'rad' | 'fra' ; start : AAAA-MM-JJ, le « Valid From » ou la date d'effet du livre) sous data/local/rad/."""
    return os.path.join(data, *RAD_REL, f'{kind}_{start}.json.gz')


def flight_date(args):
    """La date UTC (AAAA-MM-JJ) du vol de la demande, celle que le moteur donne à son RAD (plan.request_instant) ; sans date, ou illisible, aujourd'hui."""
    from route_engine import plan
    try:
        return plan.request_instant({'date': args.get('date') if isinstance(args, dict) else None})[0].date().isoformat()
    except (ValueError, TypeError, AttributeError):
        return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def _cycle_files(data, kind):
    """{ début du cycle (AAAA-MM-JJ) : chemin } des fichiers `kind` de data/local/rad/, lus au NOM (le cycle d'un fichier est dans son nom, rien n'est ouvert), ni lien ni dossier, de taille non nulle, au plus MAX_CYCLE_FILES entrées. Les classeurs du RAD sont jugés par `rad_archive.held_cycles` (UNE règle, la plus stricte : la date est un début de cycle AIRAC) ; seul le FRA est balayé ici."""
    if kind == 'rad':
        import rad_archive      # à la demande : le lanceur n'importe jamais le lecteur au démarrage
        return {c: cycle_file(data, 'rad', c) for c in rad_archive.held_cycles(data)}
    found = {}
    try:
        with os.scandir(os.path.join(data, *RAD_REL)) as it:
            for n, e in enumerate(it):
                if n >= MAX_CYCLE_FILES:
                    break
                m = CYCLE_FILE.fullmatch(e.name)
                if m and m.group(1) == kind and e.is_file(follow_symlinks=False) and not e.is_symlink() and regen_jobs.entry_size(e) > 0:      # a zero size: an interrupted write, not a book (the rule of rad_archive.held_cycles)
                    try:
                        datetime.date.fromisoformat(m.group(2))
                    except ValueError:      # a date that does not exist: this name lies, the others are still read (the walk never stops on it)
                        continue
                    found[m.group(2)] = e.path
    except OSError:
        pass
    return found


def _cycle_of(data, date, kind):
    """(début, chemin) du fichier `kind` du cycle qui contient `date` (début <= date < début + 28 j, comme le moteur), ou None."""
    try:
        day = datetime.date.fromisoformat(date)
        best = None
        for start, path in _cycle_files(data, kind).items():
            first = datetime.date.fromisoformat(start)
            if first <= day < first + datetime.timedelta(days=28) and (best is None or start > best[0]):
                best = (start, path)
        return best
    except ValueError:
        return None


def _paths(data, date=None):
    """(le RAD à lire, les points FRA à lire) : pour un vol à `date`, chaque fichier du cycle sous data/local/rad/ D'ABORD ; sinon (ou sans date) l'ancien de data/route/, qu'il existe ou non (D5 : le chemin qui n'existe pas dit « aucun livre »)."""
    rad_file, fra_file = _legacy_paths(data)
    local = {k: _cycle_of(data, date, k) if date else None for k in ('rad', 'fra')}
    return (local['rad'] or (None, rad_file))[1], (local['fra'] or (None, fra_file))[1]


def _book(data, date):
    """(le fichier à lire, sans_rad) : le livre RAD du poste s'il y est ; SANS livre, un livre VIDE (la liste vide : aucun classeur ne couvre la date, le moteur le sait déjà et dit « contrôle RAD indisponible »)
    posé dans un dossier temporaire PRIVÉ hors de data/ (un seul par processus, supprimé à sa sortie : le chemin reste le même, le contexte gardé du moteur aussi). Le moteur n'est pas touché : il ouvre
    toujours un fichier. Le calcul sans RAD n'est jamais refusé ; sa réponse porte `noRad: true` (route/compute) et sa clé de cache n'est pas celle d'un calcul contrôlé."""
    rad_file = _paths(data, date)[0]
    if os.path.isfile(rad_file):
        return rad_file, False
    with _STAND_IN_LOCK:      # route/warm (une lecture parallèle) et un calcul peuvent arriver ensemble au premier démarrage sans livre : UN seul dossier, jamais deux chemins (BUGS, 30 déc. 2026)
        if not _STAND_IN or not os.path.isfile(_STAND_IN[1]):
            import atexit
            import gzip
            import shutil
            import tempfile
            folder = tempfile.mkdtemp(prefix='sog-norad-')
            atexit.register(shutil.rmtree, folder, True)
            path = os.path.join(folder, 'rad.json.gz')
            with gzip.open(path, 'wt', encoding='utf-8') as f:
                f.write('[]')
            _STAND_IN[:] = [folder, path]
        return _STAND_IN[1], True


def _decide(data, date):
    """(le RAD à lire, sans_rad, les points FRA à lire ou None) : décidé UNE FOIS par calcul. La clé du cache, la signature et le calcul lisent ce même livre : un RAD qui arrive pendant le calcul ne range jamais un résultat contrôlé sous la clé du non contrôlé (il est vu au calcul suivant)."""
    book, no_rad = _book(data, date)
    fra_file = _paths(data, date)[1]
    return book, no_rad, fra_file if os.path.isfile(fra_file) else None


_COVERS = {}      # ancien fichier → (empreinte, [débuts de cycle]) : le fichier n'est relu que s'il change (deux entrées au plus : le RAD et le FRA)


def _legacy_cycle(path, date):
    """Le début du cycle de l'ancien fichier qui couvre `date` (début <= date < début + 28 j), ou None ; relu seulement quand le fichier change (date, taille), jamais par réponse."""
    try:
        st = os.stat(path)
        sig = (st.st_mtime_ns, st.st_size)
        if _COVERS.get(path, (None,))[0] != sig:
            from route_engine import import_books as I
            if len(_COVERS) >= 2 and path not in _COVERS:
                _COVERS.clear()
            _COVERS[path] = (sig, [b['start'] for b in I.load(path) if isinstance(b, dict) and isinstance(b.get('start'), str)])
        day = datetime.date.fromisoformat(date)
        for start in sorted(_COVERS[path][1], reverse=True):
            if datetime.date.fromisoformat(start) <= day < datetime.date.fromisoformat(start) + datetime.timedelta(days=28):
                return start
    except (OSError, ValueError):
        pass
    return None


def book_now(data, date, kind):
    """(état, début du cycle tenu ou None) du livre `kind` ('rad' | 'fra') du poste pour la date d'un vol, LUS MAINTENANT : la même fonction pour les deux livres. État (liste fermée) : `held` un livre couvre la date (le fichier du cycle, ou l'ancien
    fichier qui en porte un), `absent` aucun fichier, `stale` un fichier est là mais aucun livre ne couvre la date (pour le RAD, le moteur dit « contrôle RAD indisponible »). Le début du cycle est une date, jamais un chemin ni un nom de fichier."""
    here = _cycle_of(data, date, kind)
    if here:
        return 'held', here[0]
    legacy = _legacy_paths(data)[0 if kind == 'rad' else 1]
    if not os.path.isfile(legacy):
        return 'absent', None
    start = _legacy_cycle(legacy, date)
    return ('held', start) if start else ('stale', None)


def rad_now(data, date):
    """book_now du RAD."""
    return book_now(data, date, 'rad')


def rad_state(data, date):
    """L'état seul du RAD."""
    return rad_now(data, date)[0]


def _rad_attach(res, data, date):
    """`radState` et `radCycle` (le RAD), `fraState` et `fraCycle` (les points FRA : une information pour Données, elle ne change ni `noRad`, ni `radState`, ni aucune prise) sur une copie d'une réponse qui a abouti, APRÈS le cache (comme _nat_attach) :
    l'état à la LECTURE de la réponse, jamais celui du moment du calcul ; rien n'est gardé avec le résultat. Les cycles : le début du cycle tenu, sans chemin ni nom de fichier."""
    if not isinstance(res, dict) or res.get('ok') is not True:
        return res
    rad, fra = book_now(data, date, 'rad'), book_now(data, date, 'fra')
    return {**res, 'radState': rad[0], 'radCycle': rad[1], 'fraState': fra[0], 'fraCycle': fra[1]}


# ----------------------------------------------------------------------------------------------------------------------- route/compute
def check_compute(a):
    """Contrôle d'arguments (→ 400 si None) : la demande fermée de route_engine.plan.check_request."""
    try:
        from route_engine import plan, view
        if isinstance(a, dict) and a.get('action') == 'parity':      # SOG-0908 b : la série de niveaux du tracé direct, une demande FERMÉE qui ne devient jamais une demande du moteur (aucune recherche)
            return plan.check_parity(a)
        if isinstance(a, dict) and 'action' in a:                      # la forme de l'écran de Carburant (route_engine/view.py) : validée par la demande du moteur qu'elle devient
            plan.check_request(view.to_request(a))
            return dict(a)
        return plan.check_request(a)
    except ValueError:
        return None


def compute(job, args, ctx):
    """Le calcul, AVEC le cache des résultats (SOG-0296, route_engine/results_cache.py) : une demande identique, sur la même base, rend le résultat gardé avec `cache: { hit, computedAt, until }` ; un échec n'est jamais gardé."""
    from route_engine import results_cache as RC
    data = ctx['data']
    if args.get('action') == 'parity':      # SOG-0908 b : aucune recherche, aucun graphe, ni cache ni relecture NAT : le contexte (gardé) et le tableau des niveaux de la France
        return _parity(job, args, ctx)
    date = flight_date(args)
    info, req = _nat_before(args, data, ctx)      # SOG-0394 lot C : la source des routes NAT est relue AVANT la réponse (et avant la clé du cache : l'empreinte change à l'écriture) quand rien ne couvre le passage du vol
    asked = sig = decided = None
    if not regen_jobs.merge_pending(ctx):
        decided = _decide(data, date)      # the book is decided HERE, once: the key, the signature and the calculation below all read it (a RAD that lands meanwhile is seen by the next calculation, never stored under the key of this one)
        book, no_rad, fra_book = decided      # sans livre RAD : un calcul NON contrôlé, gardé sous une autre clé (un livre importé ensuite ne le sert jamais)
        try:
            asked = {**args, 'noRad': True} if no_rad else args
            sig = RC.signature(data, book, fra_book, asked)      # la demande : seules les procédures de SES terrains entrent dans l'empreinte (results_cache.signature)
        except (OSError, ValueError, TypeError):
            asked = sig = None
    if sig:
        hit = RC.lookup(data, asked, sig)      # l'entrée à fenêtre du départ demandé, sinon celle de la demande entière (results_cache.py)
        if hit:
            job.step('route : résultat gardé', 1, 1, 'cache')
            return _rad_attach(_nat_attach({**hit[0], 'cache': {'hit': True, **hit[1]}}, info, req, data), data, date)
    res = _compute_fresh(job, args, ctx, decided)
    if sig and isinstance(res, dict) and res.get('ok') is True:
        meta = RC.keep(data, asked, sig, res)
        if meta:
            res = {**res, 'cache': {'hit': False, **meta}}
    return _rad_attach(_nat_attach(res, info, req, data), data, date)      # radState AFTER the cache: it is the state of the workstation when the answer is read, never kept with the result


def _parity(job, args, ctx):
    """route/compute { action: 'parity', adep, adest, fl, date? } : { ok: True, parity: 'odd' | 'even' | 'undecided', track_mag, margin, cut, zone, why } (route_engine/level_rule.py parity) ou { ok: False, reason: 'invalid' | 'failed', message } (jamais refusée faute de RAD : elle n'en dépend pas)."""
    from route_engine import plan
    data = ctx['data']
    date = flight_date(args)
    fra_file = _paths(data, date)[1]
    if regen_jobs.merge_pending(ctx):
        return {'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): the data may be incomplete; "Synchronise" settles it'}
    rad_file, _no_rad = _book(data, date)      # the level series of the direct track does not depend on the RAD: no mark, never refused
    try:
        return plan.parity(args, data, rad_file, fra_file if os.path.isfile(fra_file) else None)
    except ValueError as e:
        return _fault(e, 'invalid', job, ctx)
    except (OSError, KeyError, TypeError, IndexError, ArithmeticError, AttributeError, RecursionError) as e:      # ArithmeticError : un entier géant de l'index ne sort jamais par l'exception générale du lanceur
        return _fault(e, 'failed', job, ctx)


def _nat_before(args, data, ctx):
    """(info, demande) : le contrôle des fichiers NAT et, au besoin, la relecture bornée de la source (route_engine/nat_refresh.py) ; (None, None) pour une demande qui ne se contrôle pas : jamais une panne ici."""
    try:
        from route_engine import nat_refresh, view
        req = view.to_request(args) if 'action' in args else args
        if not isinstance(req, dict) or req.get('mode', 'calculate') != 'calculate':
            return None, None
        return nat_refresh.before(data, req, ctx), req
    except Exception:
        return None, None


def _nat_attach(res, info, req, data):
    """`sections.nat` (l'âge du message, la relecture, ce qui couvre le passage) et `timing.nat_refresh` (les secondes de la relecture, comptées à part de la recherche) sur une copie de la réponse (celle du cache n'est jamais modifiée)."""
    if not info or not isinstance(res, dict):
        return res
    try:
        from route_engine import nat_refresh
        st = nat_refresh.state(data, req, info)
        if not st:
            return res
        box = dict(res['plan']) if isinstance(res.get('plan'), dict) else dict(res)
        if isinstance(box.get('sections'), dict):
            sec = dict(box['sections'], nat=st)
            if st.get('text'):
                sec['reason'] = ((sec.get('reason') or '') + ' ' + st['text']).strip()
            box['sections'] = sec
        sec_ref = (info.get('refresh') or {}).get('seconds')
        if sec_ref is not None and isinstance(box.get('timing'), dict):
            box['timing'] = dict(box['timing'], nat_refresh=sec_ref)
        return {**res, 'plan': box} if isinstance(res.get('plan'), dict) else box
    except Exception:
        return res


def _compute_fresh(job, args, ctx, decided=None):
    """Le calcul sans cache. `decided` : (RAD, sans_rad, FRA) que compute() a décidé et dont il a tiré la clé du cache ; sans lui (appel direct), décidé ici."""
    from route_engine import engine, fra, plan
    data = ctx['data']
    if regen_jobs.merge_pending(ctx):
        return {'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): the data may be incomplete; "Synchronise" settles it'}
    rad_file, no_rad, fra_book = decided or _decide(data, flight_date(args))
    job.step('route : lecture de la base et calcul', 0, 1, 'calcul')
    from route_engine import view
    screen = 'action' in args                                          # la forme de l'écran de Carburant (view.py), sinon celle du moteur (plan.py)
    try:
        request = view.to_request(args) if screen else args
        res = plan.compute(request, data, rad_file, fra_book, stop=job.cancelled)
    except engine.Cancelled:      # la page a arrêté ce calcul (une nouvelle demande du pilote) : le moteur s'est arrêté à un point sûr ; rien n'est rendu ni gardé
        return {'ok': False, 'reason': 'cancelled', 'message': 'stopped: a new request replaced it'}
    except ValueError as e:
        return _fault(e, 'invalid', job, ctx)
    except (OSError, KeyError, TypeError, IndexError, ZeroDivisionError, AttributeError, RecursionError) as e:       # le moteur est une approximation de simulation : une donnée imprévue est dite, jamais une exception muette
        return _fault(e, 'failed', job, ctx)
    mark = {'noRad': True} if no_rad else {}      # without a RAD book the answer SAYS so (the engine adds its own issue « contrôle RAD indisponible »): never a result that looks checked
    if screen:
        return {**view.to_view(res, request, include_raw=bool(args.get('raw'))), **mark}
    p = res['primary']
    rad = p.get('rad_source') or {}
    return {'ok': True, 'plan': res, 'rad': {'title': rad.get('title'), 'start': rad.get('start')} if rad else None, 'fra': {'start': (p.get('fra_source') or {}).get('start')} if p.get('fra_source') else None, **mark}


# ----------------------------------------------------------------------------------------------------------------------- route/levels
LEVEL_KEYS = ('levels', 'first_valid')


def _level_args(a, level):
    """Les arguments d'UN niveau : la forme de l'écran de Carburant (celle de route/compute), sans `levels` ni `first_valid`, avec `fl` et sans alternatives ni propositions."""
    rest = {k: v for k, v in a.items() if k not in LEVEL_KEYS}
    return dict(rest, action='compute', fl=level, alternatives=False, proposals=False)


def check_levels(a):
    """Contrôle d'arguments (→ 400 si None) : les arguments de route/compute (forme de l'écran, jamais `fl` ni `route`) + `levels` : [1 à 12 entiers de 10 à 660] et `first_valid` : booléen."""
    try:
        from route_engine import plan, view
        if not isinstance(a, dict) or 'levels' not in a or 'fl' in a or a.get('action') not in (None, 'levels'):
            return None
        wanted = plan.check_levels(a['levels'])
        if 'first_valid' in a and not isinstance(a['first_valid'], bool):
            return None
        rest = {k: v for k, v in a.items() if k != 'action'}
        plan.check_request(view.to_request(_level_args(rest, wanted[0])))
        return dict(rest, levels=wanted)
    except ValueError:
        return None


def _level_key(args, level):
    """La clé d'UN niveau : la demande de ce niveau (celle de route/compute : tous ses champs, `levels` et `first_valid` exclus)."""
    from route_engine import results_cache as RC
    return RC.key({'verb': 'level', **_level_args(args, level)})


def _kept_level(data, args, level, sig):
    """La ligne gardée de ce niveau, ou None : l'entrée est un fichier NON FIABLE (relu par results_cache.load : taille, version, clé, empreinte, échéance) et sa ligne doit avoir la forme d'une ligne de niveau (le bon niveau, `valid` booléen, jamais interrompue)."""
    from route_engine import results_cache as RC
    try:
        hit = RC.load(data, _level_key(args, level), sig, kind=RC.LEVEL_KIND)
    except (OSError, ValueError, TypeError):
        return None
    row = hit[0].get('summary') if hit else None
    if isinstance(row, dict) and row.get('fl') == level and isinstance(row.get('valid'), bool) and not row.get('interrupted') and isinstance(row.get('points'), list):
        return row
    return None


def _keep_level(data, args, level, sig, row):
    """Garde la ligne d'un niveau JUGÉ, dès qu'il l'est (même si l'appel est interrompu ensuite) ; jamais un niveau interrompu (le poste était trop lent) ; échéance : la fin du jour UTC (les routes NAT du jour)."""
    from route_engine import results_cache as RC
    if row.get('interrupted'):
        return
    RC.store(data, _level_key(args, level), sig, {'ok': True, 'summary': row}, until=RC.day_end(), kind=RC.LEVEL_KIND)


def levels(job, args, ctx):
    """route/levels : le calcul de tête à chaque niveau demandé, en un appel (voir route_engine/plan.py levels) : { ok: True, levels: [{ fl, points: [{ id, lat, lon }] (celui de route/compute), ok, valid, status, distance_nm, route, connector, reason, errors, states, interrupted }], first_valid, stopped, asked }
    ou { ok: False, reason: 'invalid' | 'failed', message } ; `noRad: true` : aucun livre RAD, chaque niveau est calculé SANS contrôle RAD ; `levels` : de 1 à 12 entiers, dans l'ordre des préférences de l'appelant ; `first_valid` : on s'arrête au premier niveau valide (une route trouvée, un contrôle sans erreur, aucune limite de raccord dépassée)."""
    from route_engine import plan, view
    data = ctx['data']
    date = flight_date(args)
    if regen_jobs.merge_pending(ctx):
        return {'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): the data may be incomplete; "Synchronise" settles it'}
    rad_file, no_rad, fra_book = _decide(data, date)
    wanted = args['levels']
    from route_engine import results_cache as RC
    k = sig = None
    try:      # SOG-0557 : une demande identique (même vol, même date, mêmes niveaux, même état des données) rend le résultat gardé ; il s'éteint à la fin du jour UTC (les routes NAT du jour), à un changement de la base ou du code du moteur (la signature de results_cache), et seuls les appels COMPLETS sont gardés
        k, sig = RC.key({'verb': 'levels', **args, **({'noRad': True} if no_rad else {})}), RC.signature(data, rad_file, fra_book, args)
    except (OSError, ValueError, TypeError):
        k = sig = None
    if k:
        hit = RC.load(data, k, sig)
        if hit:
            job.step('route : niveaux (résultat gardé)', len(wanted), len(wanted), 'niveau')
            return _rad_attach({**hit[0], 'kept': [], 'cache': {'hit': True, **hit[1]}}, data, date)      # `kept` est celui de l'appel qui a écrit l'entrée : il ne dit rien de l'appel présent (aucun niveau relu un à un : l'appel entier est relu)
    known = {}      # SOG-0586 (Auto 2) : les niveaux déjà jugés d'une demande qui ne diffère que par la liste des niveaux (une entrée PAR NIVEAU) : relus, jamais recalculés
    if sig:
        for level in wanted:
            row = _kept_level(data, args, level, sig)
            if row is not None:
                known[level] = row
    job.step('route : niveaux', 0, len(wanted), 'niveau')
    try:
        template = view.to_request(_level_args(args, wanted[0]))
        res = plan.levels(template, wanted, data, rad_file, fra_book, bool(args.get('first_valid')), stop=job.cancelled, on_level=lambda done, total: job.step('route : niveaux', done, total, 'niveau'), known=known, judged=(lambda level, row: _keep_level(data, args, level, sig, row)) if sig else None)
    except ValueError as e:
        return _fault(e, 'invalid', job, ctx)
    except (OSError, KeyError, TypeError, IndexError, ZeroDivisionError, AttributeError, RecursionError) as e:
        return _fault(e, 'failed', job, ctx)
    job.step('route : niveaux', len(res['levels']), len(wanted), 'niveau')
    out = dict(res, ok=True, kept=[r['fl'] for r in res['levels'] if r['fl'] in known], **({'noRad': True} if no_rad else {}))
    if k and res.get('stopped') in ('end', 'first-valid') and not any(r.get('interrupted') for r in res['levels']):
        meta = RC.store(data, k, sig, out, until=RC.day_end())
        if meta:
            out = {**out, 'cache': {'hit': False, **meta}}
    return _rad_attach(out, data, date)


# ----------------------------------------------------------------------------------------------------------------------- route/import-rad
def check_import(a):
    """Contrôle d'arguments (→ 400 si None) : { dry?: booléen (vrai par défaut), books?: [{ name, size }] } et rien d'autre."""
    from route_engine import import_books as I
    if not isinstance(a, dict) or not set(a) <= {'dry', 'books'}:
        return None
    dry = a.get('dry', True)
    books = a.get('books')
    if not isinstance(dry, bool) or (books is not None and (not isinstance(books, list) or len(books) > MAX_BOOKS)):
        return None
    shown = []
    for b in books or []:
        if not isinstance(b, dict) or set(b) != {'name', 'size'} or not isinstance(b['name'], str) or not I.PICKUP_NAME.match(b['name']) or '/' in b['name'] or '\\' in b['name'] \
                or not isinstance(b['size'], int) or isinstance(b['size'], bool) or b['size'] < 0:
            return None
        shown.append({'name': b['name'], 'size': b['size']})
    return {'dry': dry, **({'books': shown} if books is not None else {})}


def _scan(ctx):
    """Les classeurs de Téléchargements qui suivent un motif d'EUROCONTROL : { nom: chemin } (le plus récent d'un même nom), sans lien ni dossier."""
    from route_engine import import_books as I
    found = {}
    for d in list((ctx.get('downloads') or (lambda: []))()):
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            if I.PICKUP_NAME.match(e.name) and e.is_file(follow_symlinks=False) and not e.is_symlink():
                if e.name not in found or os.path.getmtime(e.path) > os.path.getmtime(found[e.name]):
                    found[e.name] = e.path
    return dict(sorted(found.items())[:MAX_BOOKS])


def _read_code(e):
    """The closed code of a failed reading of a workbook: the one of the reader (xlsx.CODES, the table is its own: too-large, invalid, refused, encoding, unreadable), else too-large for a memory error, unreadable for an error of the disk, invalid for any other."""
    from route_engine import xlsx
    code = getattr(e, 'code', None)
    return code if isinstance(code, str) and code in xlsx.CODES else 'too-large' if isinstance(e, MemoryError) else 'unreadable' if isinstance(e, OSError) else 'invalid'


def import_rad(job, args, ctx):
    from route_engine import fra, import_books as I
    data, dry = ctx['data'], args['dry']
    if not dry and regen_jobs.merge_pending(ctx):
        return {'ok': False, 'reason': 'failed', 'dry': dry, 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it', 'files': [], 'taken': [], 'failed': []}
    files, entries, failed = [], {}, []
    scanned = _scan(ctx)
    for n, (name, path) in enumerate(scanned.items()):
        if job.cancelled():
            break
        job.step(f'{name}', n, len(scanned), 'classeurs')
        try:
            size = os.path.getsize(path)
            if size > BOOK_MAX:
                failed.append({'name': name, 'error': 'too-large'})
                continue
            kind, entry = I.read_book_bounded(path)      # NEVER read_book here: a workbook of Downloads is untrusted and is read in the bounded child (import_books.read_book_bounded), its entry checked again; the file stays where it is
            entries[name] = (kind, entry, size)
            files.append({'name': name, 'size': size, 'kind': kind, 'cycle': entry['start'], **({'title': entry['title']} if kind == 'rad' else {})})
        except Exception as e:  # noqa: BLE001 — BUGS' accord (23 Dec 2026, third security audit n° 4/7): ANY read error of one workbook is a closed code in `failed`, the next workbooks are still read
            failed.append({'name': name, 'error': _read_code(e)})      # never str(e): a part name, a cell text, a path of the workstation never goes into an answer
            try:
                job.detail(regen_jobs.clean_error(f'route/import-rad: {type(e).__name__}: {e}', ctx)[:300])      # the detail, cleaned, to the console of the launcher only
            except Exception:  # noqa: BLE001 — the console never changes the answer
                pass
    taken = []
    rad_new, fra_new = [], []
    commit = None      # kept in the answer for the page (it reads it): nothing of the import is committed any more
    if not dry and not job.cancelled():
        want = args.get('books')
        if want is None:
            return {'ok': False, 'reason': 'not-shown', 'dry': dry, 'message': 'no book chosen: ask for the plan (dry) first, then pass the books to take', 'files': files, 'taken': [], 'failed': failed}
        for b in want:
            got = entries.get(b['name'])
            if got is None or got[2] != b['size']:
                failed.append({'name': b['name'], 'error': 'changed' if got else 'not-found'})       # un autre fichier que celui que le plan a montré, ou plus là : rien n'est pris
                continue
            (rad_new if got[0] == 'rad' else fra_new).append(got[1])
            taken.append(b['name'])
        if rad_new or fra_new:
            if not regen_jobs.inside(os.path.join(data, *RAD_REL), os.path.realpath(data)):
                return {'ok': False, 'reason': 'failed', 'dry': dry, 'message': 'unsafe path', 'files': files, 'taken': [], 'failed': failed}
            for kind, new in (('rad', rad_new), ('fra', fra_new)):      # D5: the RAD and the FRA points go to data/local/rad/ (one file per cycle and kind, replacing the same cycle), by the same atomic write; NO commit, NO index: they are not files of the data repository
                for entry in new:
                    I.write(cycle_file(data, kind, entry['start']), [entry])
    chosen = {b['name'] for b in (args.get('books') or [])}
    relevant = [f for f in failed if f['name'] in chosen]       # un classeur illisible de Téléchargements que le pilote n'a pas choisi n'est pas un échec de la prise
    reason = 'cancelled' if job.cancelled() else 'failed' if relevant and not taken and not dry else 'partial' if relevant and not dry else None
    res = {'ok': reason is None, 'dry': dry, 'files': files, 'taken': taken, 'failed': failed, 'rad': sorted(e['start'] for e in rad_new), 'fra': sorted(e['start'] for e in fra_new), 'commit': commit}
    unread = sorted((e['start'], fra.unread_rows(e)) for e in fra_new)      # SOG-0532, lot du 20/12 (choix (a) de l'ergonome, accord de BUGS) : les lignes dont l'horaire n'est pas lu, comptées à l'import des seuls cycles pris ;
    if any(n for _, n in unread):      # un champ fermé { cycle, rows }, sans chemin ni nom de classeur ; un cycle à 0 n'est pas listé, et sans aucun, pas de champ
        res['fraUnread'] = [{'cycle': cycle, 'rows': n} for cycle, n in unread if n]
    if reason:
        res['reason'] = reason
    return res


# ----------------------------------------------------------------------------------------------------------------------- route/fra-points
def check_fra_points(a):
    """Contrôle d'arguments (→ 400 si None) : aucun, ou { date?: AAAA-MM-JJ } (le cycle du classeur est celui de cette date, aujourd'hui par défaut)."""
    if not isinstance(a, dict) or set(a) - {'date'}:
        return None
    d = a.get('date')
    if d is not None and not (isinstance(d, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', d)):
        return None
    return dict(a)


def fra_points(job, args, ctx):
    """Les points du classeur FRA d'EUROCONTROL en vigueur, pour la LECTURE LOCALE de la page (SOG-0153) : { ok, cycle, count, _points: [[id, lat, lon, FIR]] }. Rien n'est écrit : la clé « _points » est pour la page seule (regen_jobs ne
    l'écrit pas dans tools/.regen_last.json) et ces points n'entrent jamais dans data/sia/base (licence : voir l'en-tête du module). Sans classeur : { ok: False, reason: 'no-fra' }."""
    import datetime as dt
    from route_engine import fra as fra_module, import_books
    data = ctx['data']
    local, legacy_file = _cycle_files(data, 'fra'), _legacy_paths(data)[1]      # the files of the cycles under data/local/rad/ FIRST, the old data/route/fra.json.gz second (a cycle in both: the local one)
    if not local and not os.path.isfile(legacy_file):
        return {'ok': False, 'reason': 'no-fra', 'message': 'no EUROCONTROL FRA points imported on this workstation (job route/import-rad)'}
    try:
        old = import_books.load(legacy_file) if os.path.isfile(legacy_file) else []
    except (OSError, ValueError) as e:
        return _fault(e, 'failed', job, ctx)
    valid = lambda b: isinstance(b, dict) and isinstance(b.get('start'), str) and isinstance(b.get('rows'), list)
    by_start = {b['start']: b for b in old if valid(b)}
    when = args.get('date') or dt.date.today().isoformat()
    starts = sorted(set(local) | set(by_start))
    if not starts:
        return {'ok': False, 'reason': 'no-fra', 'message': 'the FRA file holds no book'}
    start = max([x for x in starts if x <= when] or starts)        # le cycle de la date, à défaut le plus récent qui la précède, à défaut le plus ancien
    book = by_start.get(start)
    if start in local:
        try:
            mine = [b for b in import_books.load(local[start]) if valid(b) and b['start'] == start]
        except (OSError, ValueError) as e:
            return _fault(e, 'failed', job, ctx)
        book = mine[0] if mine else book
    if book is None:
        return {'ok': False, 'reason': 'no-fra', 'message': 'the FRA file holds no book'}
    seen, points = set(), []
    for r in book['rows']:
        v = r.get('v') if isinstance(r, dict) else None
        if not isinstance(v, list) or len(v) < 14 or not isinstance(v[2], str) or not v[2] or v[0] == 'DEL':
            continue
        lat, lon = fra_module.coord(str(v[3])), fra_module.coord(str(v[4]))
        if lat is None or lon is None:
            continue
        key = (v[2].strip().upper(), round(lat, 4), round(lon, 4))
        if key in seen:
            continue
        seen.add(key)
        points.append([key[0], round(lat, 5), round(lon, 5), str(v[13]).split(',')[0][:4]])
    return {'ok': True, 'cycle': book['start'], 'count': len(points), '_points': points}


# ----------------------------------------------------------------------------------------------------------------------- route/warm
WARM_KEYS = {'date'}
WARM_BESIDE = regen_jobs.SIDE | (regen_jobs.BACKGROUND - {('route', 'rad-take')})      # les travaux à côté desquels warm lit : le calcul (il tient le verrou : « busy »), le sol et les cartes (ils n'écrivent rien que le Nav lit)


def check_warm(a):
    """route/warm { date? } : la seule date du vol (ISO 8601, celle que reçoivent route/compute et route/levels, 40 caractères au plus) ; tout autre champ, ou une date illisible : None (→ 400)."""
    from route_engine import plan
    if not isinstance(a, dict) or set(a) - WARM_KEYS:
        return None
    if 'date' not in a:
        return {}
    d = a['date']
    if not isinstance(d, str) or not 1 <= len(d) <= 40:
        return None
    try:
        plan.request_instant({'date': d})
    except (ValueError, TypeError, OverflowError):
        return None
    return {'date': d}


def warm(job, args, ctx):
    """route/warm (Optimisation, 30 déc. 2026 ; « aucun frein au premier calcul auto de la route ») : le contexte du moteur (la base, le RAD de la date du vol) lu AVANT le premier calcul,
    avec les fichiers que ce calcul lira (_decide) — route_engine/plan.py warm. Une LECTURE : rien n'est écrit dans data/, aucun réseau ; ce qui est gardé est le contexte en mémoire que garde
    déjà le calcul (mêmes bornes). { ok: True, warm: built | ready | rad | busy | no-base | skipped } ; une fusion en attente dans data/ : 'skipped' ; un échec : { ok: False, reason: 'failed' }, que la page tait."""
    from route_engine import plan
    data = ctx['data']
    if regen_jobs.merge_pending(ctx):
        return {'ok': True, 'warm': 'skipped'}
    busy = ctx['running']() if callable(ctx.get('running')) else None      # Sécurisation (30 déc. 2026) : un travail qui peut écrire ce que le Nav lit (une construction, une lecture des procédures, un RAD pris) tient la place :
    if isinstance(busy, dict) and (busy.get('set'), busy.get('verb')) not in WARM_BESIDE:      # aucune lecture de la base à côté (sous Windows, un renommage refusé pendant qu'un fichier est ouvert finit en échec d'écriture)
        return {'ok': True, 'warm': 'skipped'}
    date = flight_date(args)
    rad_file, _no_rad, fra_book = _decide(data, date)
    try:
        return plan.warm(data, rad_file, fra_book, date)
    except (ValueError, OSError, KeyError, TypeError, IndexError, ArithmeticError, AttributeError, RecursionError, MemoryError) as e:
        return _fault(e, 'failed', job, ctx)

VERBS = {('route', 'compute'): (compute, check_compute), ('route', 'levels'): (levels, check_levels), ('route', 'import-rad'): (import_rad, check_import), ('route', 'fra-points'): (fra_points, check_fra_points), ('route', 'warm'): (warm, check_warm)}
