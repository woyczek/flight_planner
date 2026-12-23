"""Le jeu « route » du lanceur : le calcul de route IFR de simulation et l'import des classeurs EUROCONTROL qu'il lit (SOG-0081, alpha.5) — chargé par regen_jobs.load_verbs().

Le moteur est RouteSim 2 (tools/route_engine : engine, fra, procedures, flight_profile copiés de E:/DEFA/rad sans retouche de fond ; plan.py porte plan() du serveur). Ce jeu ne contient que l'orchestration.

  · `route/compute` { dep, arr, route?, via?, fl, date?, mode?, radius?, dep_runway?, arr_runway?, speed_kt?, terminal_speed_kt?, climb_fpm?, descent_fpm?, allow_levels?, alternatives?, alternative_levels?, enable_fra?,
    level_strategy? } (demande FERMÉE : tout autre champ est refusé, voir route_engine/plan.py check_request ; le contrat de sortie est dans frame/aerodb/INTEGRATION.md « Route computation ») : le plan (route calculée ou
    contrôlée, segments avec leur état, mentions RAD, profil vertical, alternatives) sur la base AeroDB du poste (data/sia/base, data/proc), le RAD du cycle du vol (data/local/rad/rad_<cycle>.json.gz D'ABORD, puis l'ancien data/route/rad.json.gz tant qu'il existe : on n'y touche pas) et data/route/fra.json.gz.
    Résultat { ok: True, plan, rad: { title, start } | null, fra: { start } | null, noRad?: true, radState } ou { ok: False, reason: 'invalid' | 'failed', message } ; `noRad: true` : aucun livre RAD sur ce poste, la route est calculée SANS contrôle RAD (jamais refusée) ; `radState` : l'état du RAD du poste pour la date du vol, LU À LA RÉPONSE (jamais gardé avec le
    résultat) : `held` (un livre couvre la date), `absent` (aucun fichier RAD), `stale` (un fichier est là, aucun livre ne couvre la date) ; un `noRad: true` avec `held` : le RAD est arrivé depuis le calcul, la page propose de recalculer.
  · `route/import-rad` { dry?: vrai (par défaut), books?: [{ name, size }] } : lit les classeurs RAD (RAD_<cycle>_v….xlsx) et les points FRA (eurocontrol-airac-<cycle>-fra-points-….xlsx) de Téléchargements (comme base/pickup : le plan
    montre ce qui est là, le pilote choisit, la prise refuse un fichier qui n'est plus celui montré) et les COMPILE : un RAD dans data/local/rad/rad_<cycle>.json.gz (un fichier par cycle, local au poste, SANS commit : jamais dans le dépôt des données), les points FRA dans data/route/fra.json.gz (un cycle du classeur
    remplace le même cycle ; les autres restent : une donnée compilée n'est jamais purgée) avec l'index et UN commit (les points FRA seuls). Rend { ok, dry, files: [{ name, size, kind: 'rad' | 'fra', cycle, title? }], taken: [noms], failed: [{ name, error }], rad: [cycles], fra: [cycles], commit, reason? }.
  · `route/fra-points` { date? } (SOG-0153, lecture seule) : les points du classeur FRA en vigueur à cette date, pour la LECTURE LOCALE de la page : { ok, cycle, count, _points: [[id, lat, lon, FIR]] } (« _points » : pour la page seule, jamais écrit) ; sans classeur { ok: False, reason: 'no-fra' }.
Licence des classeurs : EUROCONTROL NM (RAD et points FRA), usage de la compagnie, publiés dans son dépôt privé seulement ; la page le dit avant la prise (SOURCES, frame/aerodb/DECISIONS.md).
Python : bibliothèque standard (le lecteur de classeurs route_engine/xlsx.py ; pas d'openpyxl).
"""
import datetime
import json
import os
import re
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le socle : commit_outputs, merge_pending, inside)

MAX_BOOKS = 12
_STAND_IN = []      # [dossier, fichier] : l'unique livre vide de ce processus (voir _book)
BOOK_MAX = 64 * 1024 * 1024
DATA_REL = ('route',)
RAD_REL = ('local', 'rad')      # D5 (the ergonomist, 23 Dec 2026): the RAD lives on the workstation, never in the data repository: one file per cycle, `rad_<start of the cycle>.json.gz` = [ the book of that cycle ]
CYCLE_FILE = re.compile(r'rad_(\d{4}-\d\d-\d\d)\.json\.gz')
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
    """(rad.json.gz, fra.json.gz) de data/route/ : le RAD y est l'ANCIEN emplacement (on n'y touche pas), les points FRA y restent."""
    folder = os.path.join(data, *DATA_REL)
    return os.path.join(folder, 'rad.json.gz'), os.path.join(folder, 'fra.json.gz')


def cycle_file(data, start):
    """Le chemin du fichier RAD d'un cycle (AAAA-MM-JJ, le « Valid From » du livre) sous data/local/rad/."""
    return os.path.join(data, *RAD_REL, f'rad_{start}.json.gz')


def flight_date(args):
    """La date UTC (AAAA-MM-JJ) du vol de la demande, celle que le moteur donne à son RAD (plan.request_instant) ; sans date, ou illisible, aujourd'hui."""
    from route_engine import plan
    try:
        return plan.request_instant({'date': args.get('date') if isinstance(args, dict) else None})[0].date().isoformat()
    except (ValueError, TypeError, AttributeError):
        return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def _cycle_file(data, date):
    """Le fichier RAD du cycle qui contient `date`, ou None : lu au NOM (le cycle d'un fichier est dans son nom, rien n'est ouvert), ni lien ni dossier, au plus MAX_CYCLE_FILES entrées."""
    try:
        day = datetime.date.fromisoformat(date)
        with os.scandir(os.path.join(data, *RAD_REL)) as it:
            best = None
            for n, e in enumerate(it):
                m = CYCLE_FILE.fullmatch(e.name)
                if n >= MAX_CYCLE_FILES:
                    break
                if not m:
                    continue
                start = datetime.date.fromisoformat(m.group(1))
                if start <= day < start + datetime.timedelta(days=28) and e.is_file(follow_symlinks=False) and not e.is_symlink() and (best is None or start > best[0]):
                    best = (start, e.path)
            return best[1] if best else None
    except (OSError, ValueError):
        return None


def _paths(data, date=None):
    """(le RAD à lire, les points FRA) : pour un vol à `date`, le fichier du cycle sous data/local/rad/ D'ABORD ; sinon (ou sans date) l'ancien data/route/rad.json.gz, qu'il existe ou non (D5 : le chemin qui n'existe pas dit « aucun livre »)."""
    rad_file, fra_file = _legacy_paths(data)
    return (_cycle_file(data, date) if date else None) or rad_file, fra_file


def _book(data, date):
    """(le fichier à lire, sans_rad) : le livre RAD du poste s'il y est ; SANS livre, un livre VIDE (la liste vide : aucun classeur ne couvre la date, le moteur le sait déjà et dit « contrôle RAD indisponible »)
    posé dans un dossier temporaire PRIVÉ hors de data/ (un seul par processus, supprimé à sa sortie : le chemin reste le même, le contexte gardé du moteur aussi). Le moteur n'est pas touché : il ouvre
    toujours un fichier. Le calcul sans RAD n'est jamais refusé ; sa réponse porte `noRad: true` (route/compute) et sa clé de cache n'est pas celle d'un calcul contrôlé."""
    rad_file = _paths(data, date)[0]
    if os.path.isfile(rad_file):
        return rad_file, False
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


_COVERS = {}      # ancien fichier → (empreinte, [débuts de cycle]) : le fichier n'est relu que s'il change


def _legacy_covers(path, date):
    """Vrai si un livre de l'ancien fichier couvre `date` (début <= date < début + 28 j) ; relu seulement quand le fichier change (date, taille), jamais par réponse."""
    try:
        st = os.stat(path)
        sig = (st.st_mtime_ns, st.st_size)
        if _COVERS.get(path, (None,))[0] != sig:
            from route_engine import import_books as I
            _COVERS.clear()
            _COVERS[path] = (sig, [b['start'] for b in I.load(path) if isinstance(b, dict) and isinstance(b.get('start'), str)])
        day = datetime.date.fromisoformat(date)
        for start in _COVERS[path][1]:
            if datetime.date.fromisoformat(start) <= day < datetime.date.fromisoformat(start) + datetime.timedelta(days=28):
                return True
    except (OSError, ValueError):
        pass
    return False


def rad_state(data, date):
    """L'état du RAD du poste pour la date d'un vol, LU MAINTENANT (closed list) : `held` un livre couvre la date (le fichier du cycle, ou l'ancien fichier qui en porte un), `absent` aucun fichier RAD, `stale` un fichier est là mais aucun livre
    ne couvre la date (le moteur dit « contrôle RAD indisponible »)."""
    if _cycle_file(data, date):
        return 'held'
    legacy = _legacy_paths(data)[0]
    if not os.path.isfile(legacy):
        return 'absent'
    return 'held' if _legacy_covers(legacy, date) else 'stale'


def _rad_attach(res, data, date):
    """`radState` sur une copie d'une réponse qui a abouti, APRÈS le cache (comme _nat_attach) : l'état à la LECTURE de la réponse, jamais celui du moment du calcul ; rien n'est gardé avec le résultat."""
    if not isinstance(res, dict) or res.get('ok') is not True:
        return res
    return {**res, 'radState': rad_state(data, date)}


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
            asked, sig = ({**args, 'noRad': True} if no_rad else args), RC.signature(data, book, fra_book)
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
        k, sig = RC.key({'verb': 'levels', **args, **({'noRad': True} if no_rad else {})}), RC.signature(data, rad_file, fra_book)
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


def write_index(data, now=None):
    """data/route/index.json : { rad: [cycles], fra: [cycles], at } — les cycles des classeurs compilés (une date AAAA-MM-JJ par classeur, triées), relus des fichiers eux-mêmes ; `at` : l'heure de cet import (UTC). Rend son chemin relatif à data/."""
    import datetime
    from route_engine import import_books as I
    rad_file, fra_file = _legacy_paths(data)      # the cycles of the PUBLISHED files (data/route/): the RAD of the workstation (data/local/rad/) is never listed, never committed
    index = {'rad': sorted({b['start'] for b in I.load(rad_file)}), 'fra': sorted({b['start'] for b in I.load(fra_file)}),
             'at': (now or datetime.datetime.now(datetime.timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ')}
    path = os.path.join(os.path.dirname(rad_file), 'index.json')
    with open(path + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(index, indent=1) + '\n')
    os.replace(path + '.tmp', path)
    return 'route/index.json'


def import_rad(job, args, ctx):
    from route_engine import import_books as I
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
                raise ValueError('too-large')
            kind, entry = I.read_book(path)
            entries[name] = (kind, entry, size)
            files.append({'name': name, 'size': size, 'kind': kind, 'cycle': entry['start'], **({'title': entry['title']} if kind == 'rad' else {})})
        except (ValueError, OSError, KeyError) as e:
            failed.append({'name': name, 'error': 'unreadable' if isinstance(e, OSError) else regen_jobs.clean_error(str(e), ctx)[:100]})      # a file name or a path of the workstation never goes into an answer
    taken = []
    rad_new, fra_new = [], []
    commit = None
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
        fra_file = _legacy_paths(data)[1]
        base = os.path.realpath(data)
        if rad_new or fra_new:
            if (rad_new and not regen_jobs.inside(os.path.join(data, *RAD_REL), base)) or (fra_new and not regen_jobs.inside(os.path.dirname(fra_file), base)):
                return {'ok': False, 'reason': 'failed', 'dry': dry, 'message': 'unsafe path', 'files': files, 'taken': [], 'failed': failed}
            for entry in rad_new:      # D5: the RAD goes to data/local/rad/ (one file per cycle, replacing the same cycle), by the same atomic write; NO commit: it is not a file of the data repository
                I.write(cycle_file(data, entry['start']), [entry])
            if fra_new:      # the FRA points keep their place in data/route/ and their commit (the ergonomist's D5 speaks of the RAD only)
                I.write(fra_file, I.merge(I.load(fra_file), fra_new))
                paths = ['route/fra.json.gz', write_index(data)]            # le petit index des cycles présents, que la page lit (publication().route) sans ouvrir les .gz
                done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), paths, f":card_file_box: Points FRA d'EUROCONTROL compilés ({', '.join(sorted({e['start'] for e in fra_new}))})")
                commit = done.get('commit')
                if done.get('warning'):
                    job.log('git: ' + done['warning'])
    chosen = {b['name'] for b in (args.get('books') or [])}
    relevant = [f for f in failed if f['name'] in chosen]       # un classeur illisible de Téléchargements que le pilote n'a pas choisi n'est pas un échec de la prise
    reason = 'cancelled' if job.cancelled() else 'failed' if relevant and not taken and not dry else 'partial' if relevant and not dry else None
    res = {'ok': reason is None, 'dry': dry, 'files': files, 'taken': taken, 'failed': failed, 'rad': sorted(e['start'] for e in rad_new), 'fra': sorted(e['start'] for e in fra_new), 'commit': commit}
    if reason:
        res['reason'] = reason
    return res


# ----------------------------------------------------------------------------------------------------------------------- route/fra-points
def check_fra_points(a):
    """Contrôle d'arguments (→ 400 si None) : aucun, ou { date?: AAAA-MM-JJ } (le cycle du classeur est celui de cette date, aujourd'hui par défaut)."""
    if not isinstance(a, dict) or set(a) - {'date'}:
        return None
    d = a.get('date')
    if d is not None and not (isinstance(d, str) and re.fullmatch(r'\d{4}-\d\d-\d\d', d)):
        return None
    return dict(a)


def fra_points(job, args, ctx):
    """Les points du classeur FRA d'EUROCONTROL en vigueur, pour la LECTURE LOCALE de la page (SOG-0153) : { ok, cycle, count, _points: [[id, lat, lon, FIR]] }. Rien n'est écrit : la clé « _points » est pour la page seule (regen_jobs ne
    l'écrit pas dans tools/.regen_last.json) et ces points n'entrent jamais dans data/sia/base (licence : voir l'en-tête du module). Sans classeur : { ok: False, reason: 'no-fra' }."""
    import datetime as dt
    from route_engine import fra as fra_module, import_books
    _, fra_file = _legacy_paths(ctx['data'])
    if not os.path.isfile(fra_file):
        return {'ok': False, 'reason': 'no-fra', 'message': 'no EUROCONTROL FRA points imported on this workstation (job route/import-rad)'}
    try:
        books = import_books.load(fra_file)
    except (OSError, ValueError) as e:
        return _fault(e, 'failed', job, ctx)
    when = args.get('date') or dt.date.today().isoformat()
    books = [b for b in books if isinstance(b, dict) and isinstance(b.get('start'), str) and isinstance(b.get('rows'), list)]
    if not books:
        return {'ok': False, 'reason': 'no-fra', 'message': 'the FRA file holds no book'}
    inforce = [b for b in books if b['start'] <= when]
    book = max(inforce or books, key=lambda b: b['start'])        # le cycle de la date, à défaut le plus récent qui la précède, à défaut le plus ancien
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


VERBS = {('route', 'compute'): (compute, check_compute), ('route', 'levels'): (levels, check_levels), ('route', 'import-rad'): (import_rad, check_import), ('route', 'fra-points'): (fra_points, check_fra_points)}
