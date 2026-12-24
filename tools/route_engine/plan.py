"""Le plan d'une demande de route : le calcul, le contrôle et les alternatives (jusqu'à trois), ce que le serveur de RouteSim 2 (server.py, plan()) faisait derrière /api/plan (SOG-0081).

PORT de `plan()` de RouteSim 2 : la logique est celle du serveur (l'utilisateur la fait évoluer dans E:/DEFA/rad : le diff s'applique ici tel quel) ; ce qui change : pas de serveur, une demande FERMÉE (`check_request` : champs
connus, types et bornes) au lieu d'un dictionnaire libre, un résultat BORNÉ (`bound_result`), les chemins des données donnés par l'appelant (RAD_FILE, FRA_FILE, racine des données).

Entrée (`compute(request, root, rad_file, fra_file)`) : voir check_request. Sortie : { primary, alternatives, alternative_message, alternative_failures, automatic_alternatives, alternative_attempts, input_route, via, dep, arr } ;
primary et chaque alternative sont les résultats de engine.assess : { ok, status, route, fl, date, distance_nm, issues [{level, text}], legs [{start, end, via, nm, lower, upper, altitude_*_ft, speed_kt, alerts…}], gaps, rad, profile, … }.
"""
import collections
import datetime as dt
import hashlib
import os
import re
import stat
import time

import json
import threading

from . import base_stamp, clock, collector, dct_limits, engine, fra, fra_floor, layered, level_rule, nat_layer, official, planning, rad_geometry, recovery, view

FIELDS = {
    'proposals': bool, 'sections': bool, 'fl_basis': str, 'dep': str, 'arr': str, 'route': str, 'via': (list, str), 'fl': int, 'date': str, 'mode': str, 'radius': (int, float), 'dep_runway': str, 'arr_runway': str,
    'speed_kt': (int, float), 'terminal_speed_kt': (int, float), 'climb_fpm': (int, float), 'descent_fpm': (int, float),
    'allow_levels': bool, 'use_procedures': bool, 'alternatives': bool, 'alternatives_budget': (int, float), 'alternative_levels': (list, str), 'enable_fra': bool, 'level_strategy': str,
    'objective': str, 'traffic': str, 'require_fra': bool, 'unable_rnav': bool, 'fra_preference': (int, float), 'aircraft': str, 'fuel_climb': (int, float), 'fuel_cruise': (int, float), 'fuel_descent': (int, float),     # RouteSim 4 (planning.py)
}
MAX_ROUTE = 600
GUARD_S = 120.0                     # SOG-0524 : le GARDE-FOU de TEMPS de tout le calcul (secondes) : large, il ne décide de rien ; passé, le calcul est « interrompu » (le poste est trop lent), jamais « impossible » ni « proposition ». Les budgets se comptent en ÉTATS (le compteur `states_total` du Nav) : la même demande rend la même réponse quelle que soit la charge du poste
HEAD_STATES = 250_000               # SOG-0524 : la route de TÊTE et ses reprises RAD (avant : 5 s) ; mesuré à vide : 450 à 13 500 états pour les vols de référence, 27 000 avec les alternatives
TOTAL_STATES = 750_000              # SOG-0524 : tout le calcul : tête, alternatives, propositions de repli (avant : 15 s)
STATES_PER_S = 50_000               # SOG-0524 : la vitesse d'une recherche à vide (états par seconde, mesurée : 50 000) ; sert à lire en états une durée de l'ancien contrat (`alternatives_budget` en secondes, la réserve et la tentative des vols océaniques)
OCEAN_HEAD_STATES = 600_000         # SOG-0524 : un vol qui traverse l'Atlantique : la route de tête (avant : 12 s)
OCEAN_TOTAL_STATES = 1_000_000      # SOG-0524 : tout le calcul d'un vol océanique (avant : 20 s)
ALT_BUDGET_S = 8.0                  # SOG-0296 : la recherche des ALTERNATIVES (après la route de tête) : `alternatives_budget` (1 à 25) en SECONDES de l'ancien contrat, lues en états (× STATES_PER_S : 400 000 par défaut) ; SOG-0524 : plus une durée mesurée
MAX_ALTERNATIVES = 3
MAX_LEGS = 800
MAX_ISSUES = 300
MAX_PROFILE_CHANGES = 60
MAX_TEXT = 4000
MAX_RAD = 1500                       # SOG-0401 : les mentions RAD de la réponse : la liste ENTIÈRE jusqu'à cette borne (531 pour EDDF → LFMN) ; au-delà, `rad_count` dit le total et `truncated` contient « rad » : jamais une coupe muette
MAX_REPORT = 120000


def check_request(request):
    """La demande, fermée : { champs connus → valeurs de leur type } ou ValueError. Rien d'autre n'est accepté (une clé inconnue est refusée : un champ de plus est un changement du contrat)."""
    if not isinstance(request, dict):
        raise ValueError('demande : un objet')
    unknown = sorted(set(request) - set(FIELDS))
    if unknown:
        raise ValueError('champ inconnu : ' + unknown[0])
    out = {}
    for k, v in request.items():
        t = FIELDS[k]
        if isinstance(v, bool) and t is not bool:
            raise ValueError(f'{k} : type invalide')
        if not isinstance(v, t):
            raise ValueError(f'{k} : type invalide')
        out[k] = v
    for k, lo, hi in (('speed_kt', 30, 1500), ('terminal_speed_kt', 30, 400), ('climb_fpm', 50, 20000), ('descent_fpm', 50, 20000)):      # SOG-0532 (Sécurisation) : les vitesses et les taux bornés : la recherche et le profil divisent par la vitesse ; la vitesse de croisière (30 à 1 500 kt), la vitesse terminale (30 à 400 kt) et les taux (50 à 20 000 ft/min) sont ceux de la page (modules/fuel/route_engine.js perfFields), pas plus larges : un Concorde à 1 150 kt était refusé à la porte
        if k in out and not lo <= out[k] <= hi:
            raise ValueError(f'{k} : de {lo} à {hi}')
    for k in ('dep', 'arr', 'dep_runway', 'arr_runway'):
        # SOG-0466 lot 2 : un aérodrome (dep, arr) peut être une HÉLISTATION au code de liste du SIA à cinq signes (« LF418 » : deux lettres et trois chiffres) ; les champs de piste gardent leurs quatre signes
        ok = r'[A-Za-z0-9]{1,4}|[A-Za-z]{2}\d{3}' if k in ('dep', 'arr') else r'[A-Za-z0-9]{1,4}'
        if k in out and out[k] and not re.fullmatch(ok, out[k], re.A):
            raise ValueError(f'{k} : code invalide')
    if len(out.get('route', '')) > MAX_ROUTE:
        raise ValueError('route : trop longue')
    if out.get('mode', 'calculate') not in ('calculate', 'validate'):
        raise ValueError('mode : calculate ou validate')
    if out.get('objective', 'distance') not in ('distance', 'fastest', 'economical'):
        raise ValueError('objective : distance, fastest ou economical')
    if str(out.get('traffic', 'IFR')).upper() != 'IFR':
        raise ValueError('traffic : IFR seulement (le calcul VFR de RouteSim 4, vfr.py, n’est pas porté)')
    if len(out.get('aircraft', '')) > 20:
        raise ValueError('aircraft : 20 signes au plus')
    if out.get('fl_basis', 'request') not in ('request', 'default'):
        raise ValueError('fl_basis : request ou default')
    if out.get('level_strategy', 'natural') not in ('natural', 'adapt'):
        raise ValueError('level_strategy : natural ou adapt')
    if isinstance(out.get('via'), list) and (len(out['via']) > 8 or any(not isinstance(x, str) for x in out['via'])):
        raise ValueError('via : jusqu’à 8 identifiants de points')
    if 'alternatives_budget' in out and not (isinstance(out['alternatives_budget'], (int, float)) and 1 <= out['alternatives_budget'] <= 25):
        raise ValueError('alternatives_budget : de 1 à 25 secondes')
    if isinstance(out.get('alternative_levels'), list) and (len(out['alternative_levels']) > 12 or any(isinstance(x, bool) or not isinstance(x, int) for x in out['alternative_levels'])):
        raise ValueError('alternative_levels : jusqu’à 12 niveaux')
    if 'date' in out:
        try:
            dt.datetime.fromisoformat(out['date'].replace('Z', '+00:00'))
        except ValueError:
            raise ValueError('date : ISO 8601') from None
    return out


def nav_time(request):
    """L'instant que la demande donne (datetime naïf UTC). Hors d'un calcul seulement (nat_refresh) : dans un calcul, clock.now()."""
    value = dt.datetime.fromisoformat(request['date'].replace('Z', '+00:00'))
    return value.astimezone(dt.timezone.utc).replace(tzinfo=None) if value.tzinfo else value


def request_instant(request):
    """(l'instant du vol, datetime naïf UTC ; vrai si la demande donne une heure) : sans heure, minuit de sa date ; sans date, minuit
    du jour (SOG-0532 (7)). L'horloge d'un calcul (clock.computing) part de là."""
    text = str(request.get('date') or engine.today())
    value = dt.datetime.fromisoformat(text.replace('Z', '+00:00'))
    if value.tzinfo:
        value = value.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return value, len(text) > 10


# SOG-0296 : le contexte chargé (la base, le moteur initialisé, le RAD) est GARDÉ d'un calcul à l'autre : relire 507 fichiers JSON et refaire l'init prenait ~1,7 s à chaque demande. Ce qui le garde valable : l'EMPREINTE
# des fichiers qu'il a lus (chemin, date de modification, taille : sia/base, proc, la couche NAT, les deux classeurs) ; un fichier qui change, s'ajoute ou disparaît (une base reconstruite, une procédure relue, un
# classeur importé, un nouveau message NAT) donne une autre empreinte : le contexte est refait. Bornes : MAX_CONTEXTS contextes (un par date de vol et par jeu de fichiers, les moins récents partent), IDLE_S secondes
# sans usage (le plus gros morceau de mémoire du lanceur ne reste pas des jours). Sûr parce que les calculs sont en série (SOLVER_LOCK) ; les caches de graphe du moteur (un seul de chaque, bornés par lui) restent
# d'un calcul à l'autre : leur clé porte tout ce dont le graphe dépend.
MAX_CONTEXTS = 2
IDLE_S = 3600
MAX_FILES = 200_000                    # fichiers comptés au plus dans l'empreinte (un dossier de données hors norme ne la fait pas durer)
_CONTEXTS = collections.OrderedDict()   # (racine, données, FRA, date) → { nav_sig, rad_sig, nav, rad, at, horizon, rad_horizon }
CONTEXT_STATS = {'built': 0, 'reused': 0, 'rad_only': 0}      # pour le diagnostic et les essais ; rad_only : le Nav gardé, le seul RAD relu (n° 8)


def _walk(path, out, skip=()):
    """Les fichiers .json / .gz sous `path` : (chemin, date de modification en ns, taille) ajoutés à `out` ; les dossiers de `skip` ne sont pas parcourus ; aucun lien suivi ; borné."""
    try:
        it = os.scandir(path)
    except OSError:
        return
    with it:
        for e in it:
            if len(out) >= MAX_FILES:
                return
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name not in skip:
                        _walk(e.path, out)
                elif e.name.endswith(('.json', '.gz')):
                    st = e.stat()
                    out.append((e.path, st.st_mtime_ns, st.st_size))
            except OSError:
                continue


def _stat(f):
    """(chemin, date de modification en ns, taille) d'un fichier ; (chemin, 0, -1) s'il manque."""
    try:
        st = os.stat(f)
        return (str(f), st.st_mtime_ns, st.st_size)
    except (OSError, TypeError, ValueError):
        return (str(f), 0, -1)


def _digest(items):
    return hashlib.sha1(repr(sorted(items)).encode('utf-8', 'replace')).hexdigest()


def fingerprints(proc=True):
    """Les deux empreintes du contexte : (celle du Nav, celle du RAD). Le Nav lit sia/base, proc (sans le sol), sia/zones/nat,
    local/xplane, les jeux d'un NIL et le livre FRA (engine.Nav construit fra.Fra) ; le RAD ne lit que son livre (engine.Rad)."""
    items = []
    data = engine.DATA_DIR
    if data:
        for sub, skip in ((('sia', 'base'), ()), *([(('proc',), ('ground',))] if proc else []), (('sia', 'zones', 'nat'), ()), (('local', 'xplane'), ())):      # SOG-0474 suite : le réseau de repli X-Plane (data/local/xplane/) fait refaire le contexte quand il change
            _walk(os.path.join(str(data), *sub), items, skip)
        items += official.nil_files(data)      # SOG-0745 : les jeux dont dépend la preuve d'un NIL (le réseau officiel vide d'une zone)
    if fra.FRA_FILE:
        items.append(_stat(fra.FRA_FILE))
    rad = [_stat(engine.RAD_FILE)] if engine.RAD_FILE else []
    return _digest(items), _digest(rad)


def fingerprint(proc=True):
    """L'empreinte de TOUT ce que le contexte lit (le Nav et le RAD) ; une chaîne courte. Le cache des résultats (results_cache) la garde : un RAD changé périme les résultats."""
    nav, rad = fingerprints(proc)
    return hashlib.sha1((nav + rad).encode()).hexdigest()


CYCLE_DIR = re.compile(r'\d{4}-\d\d-\d\d', re.A)      # le dossier d'un cycle sous proc/ (celui que procedures.Catalog lit) : proc_stamp
CYCLES_MAX = 64


def proc_stamp(data, ads):
    """L'empreinte des fichiers de procédures de ces terrains : proc/manual/<OACI>.json et proc/<cycle>/<OACI>.json de chaque cycle du disque,
    ceux qui sont là (date, taille) ET ceux qui manquent (un fichier qui apparaît ou disparaît périme l'entrée). Aucun lien suivi ; borné."""
    root = os.path.join(str(data), 'proc')
    try:
        cycles = sorted(e.name for e in os.scandir(root) if CYCLE_DIR.fullmatch(e.name) and e.is_dir(follow_symlinks=False))[-CYCLES_MAX:]
    except OSError:
        cycles = []
    items = []
    for ad in ads:
        for sub in ('manual', *cycles):
            try:
                st = os.lstat(os.path.join(root, sub, ad + '.json'))      # aucun lien suivi : celui d'un lien est noté, jamais sa cible
                items.append((sub, ad, st.st_mtime_ns, st.st_size, stat.S_IFMT(st.st_mode)))
            except OSError:
                items.append((sub, ad, 0, -1))
    return hashlib.sha1(repr(items).encode()).hexdigest()


def drop_contexts():
    """Vide les contextes gardés (le lanceur peut l'appeler après une reconstruction : l'empreinte le ferait de toute façon au calcul suivant)."""
    _CONTEXTS.clear()


def context(request, root):
    """Les données de navigation et le RAD de la date, GARDÉS d'un calcul à l'autre tant que l'empreinte de leurs fichiers ne change pas (voir plus haut, SOG-0296) ; refaits sinon."""
    # le jour du calcul, lu à l'horloge ; hors d'un calcul (la parité), le jour de la demande, sinon celui du jour (SOG-0532 (7))
    date = (clock.now() if clock.current() else request_instant(request)[0]).date()
    now = time.monotonic()
    for k in [k for k, v in _CONTEXTS.items() if now - v['at'] > IDLE_S]:
        del _CONTEXTS[k]
    key = (str(root), str(engine.DATA_DIR), str(fra.FRA_FILE), date)      # SANS le chemin du RAD : un livre par cycle (cadrage du RAD automatique, n° 4 et n° 7) change de chemin, et c'est rad_sig qui le voit : le Nav reste
    nav_sig, rad_sig = fingerprints()
    hit = _CONTEXTS.get(key)
    if hit and hit['nav_sig'] == nav_sig:
        hit['at'] = now
        _CONTEXTS.move_to_end(key)
        clock.replay(hit.get('horizon'))      # ce que sa construction a appris du temps vaut pour ce calcul aussi
        if hit['rad_sig'] == rad_sig:
            CONTEXT_STATS['reused'] += 1
            clock.replay(hit.get('rad_horizon'))
            return hit['nav'], hit['rad']
        # RAD automatique (n° 8) : seul le livre RAD a changé (un classeur importé) : le Nav, sa base de graphe et ses graphes sont GARDÉS.
        # Sûr : le Nav ne lit pas le RAD ; la base de graphe n'en dépend pas (graph_build : base_key sans blocks ni _rad_avoid) ; le graphe
        # de routage le porte dans sa clé (blocks) : un graphe d'avant le nouveau livre n'est jamais servi pour lui. Le RAD est relu seul.
        hit['rad'] = hit['rad_sig'] = None      # l'ancien livre part avant que le neuf soit lu : jamais deux livres pour la même clé en mémoire
        try:
            with clock.record() as rad_horizon:
                hit['rad'] = engine.Rad(date)
        except BaseException:
            _CONTEXTS.pop(key, None)      # Sécurisation (R1) : une relecture qui échoue (livre absent) ne laisse jamais une entrée à demi vraie
            raise
        hit['rad_sig'], hit['rad_horizon'] = rad_sig, rad_horizon
        CONTEXT_STATS['rad_only'] += 1
        return hit['nav'], hit['rad']
    _CONTEXTS.pop(key, None)          # l'ancien (empreinte changée) part avant que le neuf soit construit : jamais deux Nav pour la même clé en mémoire
    with clock.record() as horizon:
        nav = engine.Nav(root, date)
    with clock.record() as rad_horizon:
        rad = engine.Rad(date)
    CONTEXT_STATS['built'] += 1
    _CONTEXTS[key] = {'nav_sig': nav_sig, 'rad_sig': rad_sig, 'nav': nav, 'rad': rad, 'at': now, 'horizon': horizon, 'rad_horizon': rad_horizon}
    while len(_CONTEXTS) > MAX_CONTEXTS:
        _CONTEXTS.popitem(last=False)
    return nav, rad


class SearchBudget(Exception):
    pass


def crosses_ocean(a, b):
    """Vrai si le vol traverse l'Atlantique : un bout à l'ouest de 35°W et l'autre à l'est de 15°W (le critère de nat_layer.hint), décidé AVANT la recherche (aucune route n'est connue encore). a et b : des positions { lon }."""
    try:
        return (a['lon'] < -35 and b['lon'] > -15) or (b['lon'] < -35 and a['lon'] > -15)
    except (KeyError, TypeError):
        return False


def budgets(request, ocean):
    """Les bornes de ce calcul : { ocean, head_states, total_states, guard_s } — SOG-0524 : des ÉTATS (250 000 pour la route de tête, 750 000 pour tout le calcul ; 600 000 / 1 000 000 pour un vol qui traverse l'Atlantique en CALCUL) et un garde-fou de temps large (120 s) ; un CONTRÔLE (une route saisie) garde les siennes. La réponse les rend (`budget`)."""
    long_ = bool(ocean) and request.get('mode', 'calculate') == 'calculate'
    return {'ocean': long_, 'head_states': OCEAN_HEAD_STATES if long_ else HEAD_STATES, 'total_states': OCEAN_TOTAL_STATES if long_ else TOTAL_STATES, 'guard_s': GUARD_S}


def depart_of(request, now=None):
    """(l'instant de départ UTC sans fuseau, 'request') : l'heure que la demande DONNE ; (None, 'none') quand elle n'en donne pas (une date seule, « 2026-11-16 ») : on ne suppose RIEN (décision de l'ergonomie, 16 nov. : la règle du 13/11, « même si on n'a pas la bonne nat, on essaie tout de même de les utiliser »), la validité horaire des routes NAT n'est alors pas vérifiée et la réponse le dit (`sections.depart`) ; `now` n'est plus utilisé (gardé pour les appelants)."""
    if len(str(request.get('date', ''))) > 10:
        return (clock.now() if clock.current() else nav_time(request)), 'request'
    return None, 'none'


LEVEL_WORDS = re.compile(r'\bFL ?\d|\bRFL\b|niveau|altitude|plancher|plafond|profil', re.I)


def level_matters(primary, info):
    """(vrai ou faux, la raison dite) : la raison du PREMIER échec (au niveau demandé) est-elle une affaire de NIVEAU ? Une reprise à un niveau plus bas n'est tentée que si oui (SOG-0354 L5 4, défaut 2) ; sinon la réponse part tout de suite avec sa raison.
    Oui : une ERREUR du contrôle qui parle de niveau, d'altitude, de plancher, de plafond ou de profil (un vol trop court pour son niveau, RFL NOT ABV FL275) ; sans route, une track écartée pour le NIVEAU qui serait valable à un niveau qu'elle propose (`sections.level_retry`) ; sans route et sans découpage par sections (un vol hors océan), le message « à ce niveau » du moteur.
    Non : une ERREUR d'une autre nature (une règle RAD d'itinéraire), une track écartée par le sens, l'heure ou le réseau, une route libre qui n'a pas abouti."""
    if primary.get('level_free'):      # SOG-0652 : un passage imposé n'est sur aucune voie, à aucun niveau : un autre niveau ne change rien
        return False, 'un passage imposé n\'est sur aucune voie de la base, à aucun niveau : un autre niveau ne change pas la réponse'
    errors = [i['text'] for i in primary.get('issues') or [] if i.get('level') == 'ERREUR']
    for text in errors:
        if LEVEL_WORDS.search(text):
            return True, 'erreur de niveau : ' + text[:120]
    if primary.get('ok') and errors:
        return False, 'erreur qui n\'est pas une affaire de niveau : ' + errors[0][:120]
    if info is not None:
        if info.get('level_retry'):
            return True, 'une route NAT écartée pour le niveau est valable à un autre niveau : ' + ', '.join(info.get('level_tracks') or [])
        return False, 'aucune route NAT écartée pour le seul niveau : un autre niveau ne change pas la réponse'
    text = str(primary.get('error') or '')
    if primary.get('error_code') in ('no_route_at_level', 'below-airways') or 'à ce niveau' in text or LEVEL_WORDS.search(text):
        return True, 'le réseau est coupé à ce niveau'
    return False, 'la raison du premier échec n\'est pas une affaire de niveau : ' + text[:120]


def repair_rank(route):
    """Le rang d'une route parmi ses reprises (le plus petit gagne) : le verdict, les infractions, les mentions RAD, les ERREUR, puis la distance. Le relais, 31 déc. 2026 : une reprise ne remplace la route
    que si elle fait mieux (K3620)."""
    nm = route.get('distance_nm')
    return (VERDICT_RANK.get(route.get('verdict'), 1), len(route.get('violations') or []), len((route.get('rad_summary') or {}).get('findings') or []),
            sum(1 for i in route.get('issues') or [] if i.get('level') == 'ERREUR'), nm if isinstance(nm, (int, float)) and nm == nm else float('inf'))


def rad_repairs(request, nav, rad, primary, check_budget, bounds, started, assess=None):
    """Les reprises RAD d'une route de tête (au plus trois) : (la MEILLEURE route selon repair_rank, la tête à égalité, ses exclusions APPLIQUÉES, les tentatives ; `kept` dit celle qui est rendue).
    La chaîne des reprises part de la dernière route trouvée, comme avant ; une reprise plus longue et toujours en infraction n'est jamais rendue (K3620). Une reprise qui échoue (aucune route, budget) n'applique RIEN : ses exclusions ne sont ni dites ni gardées (SOG-0504 : le message « Point Y écarté » ne se disait que pour une reprise réussie) ; un ordre « passer par X à côté de Y » qui échoue est suivi du repli « Y écarté » (SOG-0354 L5 (4) défaut 4), jamais d'un abandon."""
    import time
    assess = assess or engine.assess
    rad_retries = []
    avoids = []
    tried = set()      # SOG-0504 : les ordres « passer par X » dont la recherche a ÉCHOUÉ : plus rejoués, le repli (Y écarté) prend la suite
    found = [(primary, [], None)]      # (route, exclusions, tentative) : la tête puis chaque reprise qui a trouvé une route
    for attempt in range(3):
        findings = primary.get('rad_summary', {}).get('findings', [])
        extra = primary.get('rad_summary', {}).get('search_exclusions', [])
        compelled = {(x.get('id'), x.get('before')) for x in avoids if x.get('kind') == 'compel'} | tried
        extra = [x for x in extra if not (x.get('kind') == 'compel' and (x.get('id'), x.get('before')) in tried)]
        extra = [x for x in extra if not x.get('fallback') or (x.get('id'), x.get('point')) in compelled]      # SOG-0354 L5 (4) défaut 4 : Y n'est écarté que si le passage par X à côté de Y a déjà été tenté
        if not findings or not extra:
            break
        fresh = [x for x in extra if json.dumps(x, sort_keys=True) not in {json.dumps(y, sort_keys=True) for y in avoids}]
        if not fresh:      # une reprise qui n'exclut (n'impose) rien de NEUF refait la même recherche : elle n'est JAMAIS jouée
            rad_retries.append(dict(excluded=avoids, error='reprise RAD non faite : elle n\'exclurait rien de neuf'))
            break
        wanted = list({json.dumps(x, sort_keys=True): x for x in [*avoids, *extra]}.values())
        if bounds['ocean'] and getattr(nav, 'states_total', 0) - bounds.get('s0', 0) > bounds['head_states']:      # SOG-0354 L2b / SOG-0524 : un vol océanique ne reprend pas la route de tête après son budget d'états (chaque reprise refait un graphe et une recherche)
            rad_retries.append(dict(excluded=wanted, error='reprise RAD non faite : la borne de la route de tête est atteinte', budget=True))
            break
        try:
            check_budget()
            candidate = assess(dict(request, _rad_avoid=wanted), nav, rad)
            rad_retries.append(dict(excluded=wanted, route=candidate['route'], errors=[i['text'] for i in candidate['issues'] if i['level'] == 'ERREUR'], kept=False))
            found.append((candidate, wanted, rad_retries[-1]))
            primary = candidate
            avoids = wanted
            request['_rad_avoid'] = avoids
        except (ValueError, SearchBudget) as e:
            rad_retries.append(dict(excluded=wanted, error=str(e), budget=isinstance(e, SearchBudget)))
            orders = [x for x in fresh if x.get('kind') == 'compel']
            if orders and not isinstance(e, SearchBudget):      # SOG-0504 : « passer par X à côté de Y » ne trouve aucune route (un virage trop serré, une voie fermée) : le repli (Y écarté) est TENTÉ avant de rendre la route de tête avec ses infractions
                tried |= {(x.get('id'), x.get('before')) for x in orders}
                continue
            break
    primary, avoids, said = min(found, key=lambda f: repair_rank(f[0]))      # min rend la première à égalité : la tête ne change que si une reprise fait mieux
    if said is not None:
        said['kept'] = True
    if avoids:
        request['_rad_avoid'] = avoids
    else:
        request.pop('_rad_avoid', None)
    return primary, avoids, rad_retries


ERROR_MAX = 300      # SOG-0576 (Sécurisation) : un message d'erreur du moteur repris dans `judge.attempts` est coupé (il peut porter des identifiants de la base)
MAX_JUDGE_RETRIES = 3      # SOG-0576 : les reprises du CONTRÔLE (le même plafond que les reprises RAD)
VERDICT_RANK = {'conform': 0, 'unverifiable': 1, 'violates': 2}


def judge_repairs(request, nav, rad, primary, check_budget, avoids, assess=None):
    """SOG-0576 (l'ergonome, 23 nov. : « le contrôle est le JUGE UNIQUE ») : le TEXTE de la route calculée est repassé dans le contrôle, comme l'utilisateur le collerait. Refusé (le contrôle a une erreur que le calcul n'avait pas), le calcul est refait en EXCLUANT les tronçons refusés
    (`_rad_avoid`, la même exclusion que les reprises RAD), au plus MAX_JUDGE_RETRIES fois ; la meilleure route est rendue avec le verdict du CONTRÔLE (jamais meilleur ni pire que celui de son texte) et la réponse dit ce qui a été fait : `judge` { verdict, compute_verdict, retries, attempts, seconds } (`attempts` : pour chaque reprise, les tronçons exclus et la route et le verdict trouvés, ou l'erreur coupée à ERROR_MAX signes).
    (la route, les exclusions appliquées, le dit)."""
    import time
    assess = assess or engine.assess
    began = time.perf_counter()
    retries = []
    judge = None
    tried = []      # (rang du verdict du CONTRÔLE, nombre d'infractions, route, exclusions, jugement) : la meilleure est rendue, la première à égalité (la route d'origine ne change que si une reprise fait mieux)
    for attempt in range(MAX_JUDGE_RETRIES + 1):
        if not primary.get('ok') or not primary.get('route'):
            return primary, avoids, None
        judge = assess(dict(request, mode='validate', route=primary['route'], via=[]), nav, rad)
        tried.append((VERDICT_RANK.get(judge.get('verdict'), 1), len(judge.get('violations') or []), primary, avoids, judge))
        mine = VERDICT_RANK.get(primary.get('verdict'), 1)
        if VERDICT_RANK.get(judge.get('verdict'), 1) <= mine or attempt == MAX_JUDGE_RETRIES:
            break
        known = {(x.get('via'), x.get('start'), x.get('end')) for x in avoids if x.get('id') == 'CONTROL'}
        fresh = [dict(id='CONTROL', sheet='Contrôle', kind='segment', via=x['via'], start=x['start'], end=x['end'], lower_ft=None, upper_ft=None) for x in judge.get('refused') or [] if (x['via'], x['start'], x['end']) not in known]
        if not fresh:
            retries.append(dict(excluded=[], error="reprise du contrôle non faite : elle n'exclurait rien de neuf"))
            break
        wanted = [*avoids, *fresh]
        try:
            check_budget()
            candidate = assess(dict(request, _rad_avoid=wanted), nav, rad)
        except (ValueError, SearchBudget, engine.Interrupted) as e:
            retries.append(dict(excluded=[(x['via'], x['start'], x['end']) for x in fresh], error=str(e)[:ERROR_MAX], budget=not isinstance(e, ValueError)))
            break
        retries.append(dict(excluded=[(x['via'], x['start'], x['end']) for x in fresh], route=candidate.get('route'), verdict=candidate.get('verdict')))
        if not candidate.get('ok') or not candidate.get('route'):
            break
        primary, avoids = candidate, wanted
        request['_rad_avoid'] = avoids
    if tried:
        best = min(range(len(tried)), key=lambda n: (tried[n][0], tried[n][1], n))
        _, _, primary, avoids, judge = tried[best]
        request['_rad_avoid'] = avoids
    say = dict(verdict=judge.get('verdict') if judge else None, compute_verdict=primary.get('verdict'), retries=len(retries), attempts=retries, seconds=round(time.perf_counter() - began, 3))
    adopt_verdict(primary, judge)
    primary['judge'] = say
    return primary, avoids, say


def adopt_verdict(route, judge):
    """SOG-0576 : le verdict affiché d'une route EST celui de son TEXTE par le contrôle : s'il diffère, le verdict, les infractions, les points non vérifiés, le statut et les ERREUR du contrôle sont repris dans la route."""
    if judge and judge.get('verdict') != route.get('verdict'):
        have = {i.get('text') for i in route.get('issues') or []}
        for i in judge.get('issues') or []:
            if i.get('level') == 'ERREUR' and i.get('text') not in have:
                route.setdefault('issues', []).append(i)
        for k in ('verdict', 'violations', 'unverifiable', 'status'):
            route[k] = judge.get(k)


def replace_refused_head(primary, alternatives):
    """SOG-0611 (l'ergonome, 24 nov. : « une route refusée n'est pas une route ») : une route de tête que le contrôle REFUSE (une ERREUR : « enfreint ») cède la place, à tous les objectifs, à la MEILLEURE selon l'objectif demandé des alternatives que le contrôle ne refuse pas ; l'ancienne tête reste proposée en alternative, avec son verdict et sa cause ; la réponse rend le FAIT (`head_replaced` : la règle que la plus courte enfreint, les deux routes, l'écart en NM). On choisit parmi des routes DÉJÀ jugées : aucune recherche n'est relancée. Sans alternative non refusée, la tête garde sa place (dite). Rend (la tête, les alternatives)."""
    refused = lambda r: any(i['level'] == 'ERREUR' for i in r.get('issues') or []) or VERDICT_RANK.get(r.get('verdict'), 1) >= VERDICT_RANK['violates']
    if not refused(primary):
        return primary, alternatives
    good = [a for a in alternatives if not refused(a)]
    if not good:
        return primary, alternatives
    best = min(good, key=lambda r: r.get('objective_score', r['distance_nm']))
    rules = [dict(code=x.get('code'), id=(x.get('values') or {}).get('id')) for x in primary.get('violations') or []]
    best['head_replaced'] = dict(code='head_replaced', rules=rules, shortest_route=primary.get('route'), shortest_nm=primary.get('distance_nm'), proposed_nm=best.get('distance_nm'), extra_nm=round((best.get('distance_nm') or 0) - (primary.get('distance_nm') or 0), 1))
    others = [a for a in alternatives if a is not best]
    return best, [*others[:2], primary]


def judge_alternatives(request, nav, rad, alternatives, how, check_budget, assess=None):
    """SOG-0576 (l'ergonome, 23 nov. : « les alternatives jugées ») : chaque alternative proposée au pilote repasse UNE fois dans le contrôle (son TEXTE, sans le chemin de la recherche), SANS reprise, et son verdict affiché est celui du contrôle ; `judge` = { verdict, compute_verdict, seconds } ; `how[id(alternative)]` donne le niveau, la stratégie et les conditions avec lesquels elle a été trouvée. Un budget atteint ou un calcul interrompu arrête le jugement des suivantes (elles gardent le verdict de la recherche) : rend True si interrompu."""
    import time
    assess = assess or engine.assess
    for alt in alternatives:
        args = how.get(id(alt))
        if not args or not alt.get('route'):
            continue
        began = time.perf_counter()
        try:
            check_budget()
            judge = assess(dict(args['conditions'], mode='validate', route=alt['route'], fl=args['fl'], level_strategy=args['strategy'], via=[]), nav, rad)
        except engine.Interrupted:
            return True
        except (ValueError, SearchBudget):
            return False
        say = dict(verdict=judge.get('verdict'), compute_verdict=alt.get('verdict'), seconds=round(time.perf_counter() - began, 3))
        adopt_verdict(alt, judge)
        alt['judge'] = say
    return False


def plan(request, root):
    """Le plan, tel que server.plan() de RouteSim 4 le fait (voir l'en-tête du module). Le mode VFR (vfr.py) n'est pas porté : la demande IFR seule est acceptée (check_request)."""
    import time
    started = time.perf_counter()

    limit = {'ceil': 0, 'what': f'Budget global de recherche atteint ({TOTAL_STATES:,} états)'.replace(',', ' ')}      # SOG-0524 : le plafond du compteur d'états du Nav (posé plus bas, quand le contexte est lu)

    next_attempt = {'cost': 0}      # SOG-0354 L2b / SOG-0524 : le coût d'une tentative de plus, en états (un graphe et une recherche) : un vol océanique n'en commence pas une qui ne finirait pas dans son budget

    def check_budget():
        if getattr(nav, 'states_total', 0) > limit['ceil'] - next_attempt['cost']:
            raise SearchBudget(limit['what'] + '. Les propositions déjà contrôlées sont conservées ; la recherche n’est pas exhaustive.')
    request = dict(request, root=root)
    if not request.get('date'):
        request['date'] = clock.now().date().isoformat() if clock.current() else engine.today()      # SOG-0532 (7) : la date du vol, à défaut celle du jour (jamais une date figée dans le code)
    context_began = time.perf_counter()
    nav, rad = context(request, root)
    nav.fra_floors = fra_floor.floors(rad) if fra_floor.CAP_SEARCH else {}      # SOG-0401 (lot 3) : les planchers de route libre de la Suisse et de l'Italie (RAD, annexe 3B) : le graphe de la recherche y ramène le plafond des voies si CAP_SEARCH (vrai depuis le lot C de SOG-0576 ; sans autre route, le graphe est refait sans ce plafond : le contrôle dit l'infraction)
    # RouteSim libère les caches du graphe à la fin de chaque plan (release_graph_caches) : ici le contexte (le Nav et ses caches : le graphe de la dernière demande, celui d'avant les règles, la mémoire des virages) est GARDÉ d'une demande à la suivante (au plus MAX_CONTEXTS, IDLE_S) et ses caches sont bornés (un graphe de chaque sorte, TURN_CACHE_MAX virages)
    entered = str(request.get('route', '')).strip().upper()
    words = [engine.split_level(w)[0] for w in entered.split()]      # SOG-0401 : « POINT/Fnnn » est le point POINT (le groupe de niveau se lit dans engine.assess)
    airways = {e['route'] for e in nav.edges}
    if words and re.fullmatch(r'[NK]\d{4}F\d{3}', words[0]):
        words = words[1:]
    if len(words) >= 2 and words[0] in nav.ads and words[-1] in nav.ads:
        request.update(dep=words[0], arr=words[-1])
        words = words[1:-1]
    elif words:
        if words[0] == request.get('dep', '').upper():
            words = words[1:]
        if words and words[-1] == request.get('arr', '').upper():
            words = words[:-1]
    if entered:
        for ad in [request.get('dep'), request.get('arr')]:
            if ad in nav.ads:
                nav.procedures.prepare(ad)
        procedure_names = {p['token'] for p in nav.procedures.items}
        request['via'] = [w for w in words if not engine.route_connector(w, nav, airways, procedure_names)]
        if request.get('mode', 'calculate') == 'validate':
            request['via'] = []        # SOG-0081 : le contrôle d'une route saisie n'impose aucun passage (ses points sont les extrémités de ses airways ; plus de 8 d'entre eux refusaient toute route longue)
    if request.get('allow_levels', True):      # SOG-0371 (aller-retour) : le contrôle lit la route avec le MÊME modèle vertical que la recherche qui l'a écrite (une route du moteur n'est pas refusée au contrôle pour une montée que la recherche adaptait)
        request.setdefault('level_strategy', 'adapt')
    request = planning.normalize(request, root)
    request['_level_lock'] = request.get('allow_levels') is not True      # SOG-0532 (1) : le niveau est CONSTANT par défaut : une voie hors de son étendue est EXCLUE de la recherche (hors montée et descente, avec marge) ; des paliers seulement si l'utilisateur les demande (`allow_levels: true`)
    nav.nat_rejected = frozenset((getattr(nav, 'nat', None) or {}).get('kept') or ())      # SOG-0394 : une route GARDÉE d'un message précédent est fermée à toute recherche tant que `sections.solve` ne l'a pas jugée valable à l'heure de son passage
    nav.fl_basis = request.get('fl_basis', 'request')      # SOG-0389 : d'où vient le niveau : `request` (la demande le donne) ou `default` (le défaut du moteur, FL180 : sans niveau) ; dit dans `sections.fl_basis`
    nav.sections_info = None      # SOG-0354 L5 (4) : rien d'une demande précédente (le contexte est gardé) ne passe dans la réponse de celle-ci
    nav.arrival_limit_nm = arrival_limit(rad, request)      # SOG-0546 : la limite de raccord d'ARRIVÉE du terrain d'arrivée, quand elle est connue et non nulle (sinon None : l'ancienne règle des portes)
    nav.departure_limit = departure_limit(rad, request)      # SOG-0547 : la limite de raccord de DÉPART connue (NM, 0 comprise) : le raccord DCT ne va qu'aux derniers points des SID et, si elle n'est pas nulle, aux points à cette distance au plus (engine.routing_graph)
    nav._graph_cost = 0.0      # SOG-0475 : le coût du plus lent des graphes de CE calcul (engine.routing_graph)
    nav.depart = depart_of(request)      # SOG-0354 L5 (1) : l'heure de départ que la demande donne (sans heure : (None, 'none'), la validité horaire n'est pas vérifiée, dit)
    context_s = round(time.perf_counter() - context_began, 3)
    crossing = crosses_ocean(nav.ads.get(str(request.get('dep', '')).upper()) or {}, nav.ads.get(str(request.get('arr', '')).upper()) or {})
    # SOG-0354 L2b (3) : l'option de la demande (posée à CHAQUE plan : le contexte gardé d'un calcul à l'autre ne porte jamais l'option d'une demande précédente) ; L5 (3) : PAR DÉFAUT pour un vol qui traverse l'Atlantique en calcul (`sections: false` la refuse)
    nav.sections = bool(request['sections']) if request.get('sections') is not None else crossing and request.get('mode', 'calculate') == 'calculate'
    bounds = budgets(request, crossing)      # SOG-0354 L2b : un vol qui traverse l'Atlantique cherche plus longtemps
    reserve = 4 * STATES_PER_S if bounds['ocean'] else 0      # SOG-0354 L2b / SOG-0524 : un vol océanique réserve la fin de son budget aux propositions de repli (4 s de l'ancien contrat, en états)
    s0 = getattr(nav, 'states_total', 0)      # le compteur du Nav au début de CE calcul : les budgets s'y ajoutent
    bounds['s0'] = s0
    limit['ceil'], limit['what'] = s0 + bounds['total_states'] - reserve, f"Budget global de recherche atteint ({bounds['total_states']:,} états)".replace(',', ' ')
    engine.SEARCH_CAP_S = bounds['guard_s']
    engine.DEADLINE = started + bounds['guard_s']      # SOG-0524 : le garde-fou de temps du calcul entier (large) ; les phases se bornent en états
    engine.STATE_CEIL = s0 + bounds['head_states']      # la route de tête et ses reprises RAD ; la phase suivante pose la sienne
    if request.get('objective') == 'economical':
        request['alternatives'] = True
    interrupted = False      # SOG-0524 : le garde-fou de temps a joué (le poste est trop lent) : ni « impossible » ni « proposition », et plus aucune phase
    try:
        primary = engine.assess(request, nav, rad)
    except engine.Interrupted as e:
        interrupted = True
        primary = dict(ok=False, status='CALCUL INTERROMPU', error=str(e), route=request.get('route', ''), legs=[], issues=[])
    except ValueError as e:
        hint = nat_layer.hint(nav, str(request.get('dep', '')).upper(), str(request.get('arr', '')).upper()) if request.get('mode', 'calculate') == 'calculate' else ''      # SOG-0263 : traversée sans track dans le sens du vol
        primary = dict(ok=False, status='CALCUL IMPOSSIBLE', error=str(e) + (' ' + hint if hint else ''), route=request.get('route', ''), legs=[], issues=[], **({'error_code': e.code, 'error_values': dict(getattr(e, 'values', None) or {})} if isinstance(getattr(e, 'code', None), str) else {}), **({'level_free': True} if getattr(e, 'level_free', False) else {}))      # le CODE de la raison d'un échec qui en a un (« no_route_at_level ») : l'écran le dit dans sa langue
    rad_retries = []
    avoids = []
    head_nm = primary.get('distance_nm')
    # A route-dependent RAD condition can only be decided after its SID, route and STAR are known. Retry with the implicated procedure / links excluded.
    if request.get('mode', 'calculate') == 'calculate':
        try:
            primary, avoids, rad_retries = rad_repairs(request, nav, rad, primary, check_budget, bounds, started)
        except engine.Interrupted as e:      # SOG-0524 : la route de tête reste rendue, la reprise interrompue est dite
            interrupted = True
            rad_retries = [dict(excluded=[], error=str(e))]
    if request.get('mode', 'calculate') == 'calculate' and not primary.get('ok') and not request.get('_rad_fallback') and not interrupted and 'Budget de recherche atteint' not in str(primary.get('error') or '') and rad.blocks(str(request.get('dep', '')).upper(), str(request.get('arr', '')).upper(), None):
        # SOG-0401 (règle de l'ergonome, 17 nov.) : « le calcul ne perd jamais une route à cause d'une règle qu'il sait décider » : aucune route n'a été trouvée avec les interdictions décidées comme blocs : la recherche est refaite SANS ces blocs, la meilleure route est rendue et les règles qu'elle enfreint sont dites (REVUE) ; « proposition » seulement quand rien ne relie les deux terrains
        try:
            check_budget()
            fallback = engine.assess(dict(request, _rad_fallback=True), nav, rad)
            if fallback.get('ok'):
                primary = fallback
                request['_rad_fallback'] = True
        except engine.Interrupted:
            interrupted = True
        except (ValueError, SearchBudget):
            pass
    if request.get('mode', 'calculate') == 'calculate' and primary.get('ok') and not interrupted:      # SOG-0576 : le contrôle juge le texte de la route calculée
        try:
            primary, avoids, _said = judge_repairs(request, nav, rad, primary, check_budget, avoids)
        except engine.Interrupted:
            interrupted = True
    if request.get('mode', 'calculate') == 'calculate' and primary.get('ok'):
        # SOG-0532 (3) (l'ergonome, 20 nov.) : plus de rétrogradation. Une règle CONNUE enfreinte est une ERREUR, pour une route calculée comme pour une route tapée ; si les reprises RAD n'ont rien trouvé de conforme, le moteur le DIT (une revue avec le nombre de règles) et rend la meilleure route, marquée fautive (`verdict: violates`) : elle n'est jamais « valide » et « Auto » ne la retient pas
        issue = no_conforming_issue(primary.get('issues', []))
        if issue and not any(i.get('code') == 'no_conforming_route' for i in primary['issues']):
            primary['issues'].insert(0, issue)
    for x in avoids if request.get('mode', 'calculate') == 'calculate' else []:      # SOG-0354 L5 (4) défaut 4 : un point écarté est un DÉTOUR : la réponse le dit, avec les deux distances
        if x.get('fallback') and primary.get('distance_nm') and head_nm:
            primary.setdefault('issues', []).append({'level': 'REVUE', 'text': f"Point {x['point']} écarté (règle RAD {x['id']} : passer par le point obligatoire n'a pas abouti) : détour de {primary['distance_nm'] - head_nm:+.0f} NM ({head_nm:.0f} → {primary['distance_nm']:.0f} NM)."})
    first_info = getattr(nav, 'sections_info', None) if nav.sections else None      # SOG-0354 L5 (4) : les sections et le temps de la réponse sont ceux du niveau DEMANDÉ (de la route de tête et de ses reprises RAD) : les autres tentatives écrasaient `nav.sections_info`
    first_graph_s = getattr(nav, 'graph_seconds', None)
    retries = []      # les reprises à d'autres niveaux, listées à part : { fl, seconds, found }
    engine.STATE_CEIL = limit['ceil']
    rejected = not primary['ok'] or bool(primary.get('data_gaps')) or any(i['level'] == 'ERREUR' for i in primary['issues'])
    if bounds['ocean'] and rejected:      # SOG-0354 L2b : une route de tête refusée : chaque tentative de plus refait un graphe (~4 s) et une recherche ; elle ne commence pas si elle ne finirait pas dans le budget (les alternatives d'une BONNE route de tête, elles, sont peu coûteuses : inchangées)
        next_attempt['cost'] = int(6.5 * STATES_PER_S)
    # SOG-0371 : en CONTRÔLE (une route saisie, sans `alternatives` demandées) la réponse dit ce qui est refusé, dans la borne de la route de tête : ni variantes d'office ni propositions de repli (c'est « Calculer A → B » qui cherche)
    check_only = request.get('mode', 'calculate') == 'validate' and not request.get('alternatives')
    coverage_gaps = recovery.terminal_gaps(request, nav) if rejected else []
    alternatives = []
    judged_how = {}
    failures = list(coverage_gaps)
    tested = []
    # SOG-0161 : une route de tête refusée parce que sa RECHERCHE a atteint son budget (« Budget de recherche atteint ») : chercher d'autres niveaux refait la même recherche (6 s chacune : EIDW → KBOS rendait une proposition en 35 s) :
    # les propositions de repli viennent tout de suite
    budget_hit = rejected and 'Budget de recherche atteint' in str(primary.get('error') or '')
    level_ok, level_why = level_matters(primary, first_info) if rejected and request.get('mode', 'calculate') == 'calculate' else (True, '')      # SOG-0354 L5 (4) défaut 2 : sans affaire de niveau, ni reprise à un autre niveau ni palier adapté ; la réponse part avec sa raison
    if budget_hit and not coverage_gaps:
        failures.append('Alternatives non cherchées : la recherche de la route de tête a atteint son budget (elles en auraient épuisé un autre à chaque niveau).')
    if (rejected or request.get('alternatives')) and not coverage_gaps and not budget_hit and not check_only and not interrupted:
        if not rejected:          # SOG-0296 : la route de tête est bonne, les alternatives sont un PLUS : leur recherche a son propre budget (8 s, `alternatives_budget`) ; un plan refusé garde les 25 s (ses propositions sont son recours)
            secs = float(request.get('alternatives_budget', ALT_BUDGET_S))
            states = int(secs * STATES_PER_S)      # SOG-0524 : le budget des alternatives en états (`alternatives_budget` : les secondes de l'ancien contrat × STATES_PER_S)
            limit['ceil'] = min(limit['ceil'], getattr(nav, 'states_total', 0) + states)
            limit['what'] = f'Budget de recherche des alternatives atteint ({states:,} états)'.replace(',', ' ')
            engine.STATE_CEIL = limit['ceil']
        try:
            dep = str(request['dep']).strip().upper()
            arr = str(request['arr']).strip().upper()
            fl = int(request['fl'])
            radius = float(request.get('radius', 40))
            blocks = rad.blocks(dep, arr, None)
            if not 1 <= radius <= 100 or not 10 <= fl <= 660:
                raise ValueError('Niveau ou rayon hors limites.')
            options = engine.profile_options(request)
            mandatory = engine.via_points(request)
            allow_levels = request.get('allow_levels', True)
            levels, explicit_levels = retry_levels(request, fl)

            def signature(r):
                return (r.get('route'), tuple((round(l.get('altitude_start_ft', 0) / 100), round(l.get('altitude_end_ft', 0) / 100), round(l.get('altitude_min_ft', 0) / 100), round(l.get('altitude_max_ft', 0) / 100)) for l in r.get('legs', [])))
            seen = {signature(primary)} if primary.get('ok') else set()
            judged_how.clear()

            def consider(route, level, strategy, path=None, conditions=None):
                check_budget()
                r = engine.assess(dict(conditions or request, mode='validate', route=route, fl=level, level_strategy=strategy), nav, rad, _path=path)
                errs = [i['text'] for i in r['issues'] if i['level'] == 'ERREUR']
                tested.append(dict(fl=level, strategy=strategy, route=route, errors=errs))
                if errs or r.get('data_gaps'):
                    return
                sig = signature(r)
                if sig in seen:
                    return
                seen.add(sig)
                r['generated'] = True
                judged_how[id(r)] = dict(fl=level, strategy=strategy, conditions=conditions or request)      # SOG-0576 : de quoi le contrôle repasse son texte (judge_alternatives)
                r['alternative_kind'] = ('FRA · ' + ', '.join(r['fra_stats']['areas'])) if r['fra_stats']['segments'] else 'Profil avec paliers adaptés' if strategy == 'adapt' else 'Palier de croisière FL' + str(level)
                r['report'] = engine.report(r)
                alternatives.append(r)
            # Reserve a genuinely FRA-constrained candidate before filling the list with level variants.
            if request.get('enable_fra', True) and not request.get('unable_rnav') and (rejected or not primary.get('fra_stats', {}).get('segments')):
                forced = dict(request, require_fra=True, enable_fra=True)
                try:
                    check_budget()
                    route, path = nav.generate(dep, arr, fl, radius, blocks, options, True, mandatory, clock.now(), True, forced)
                    consider(route, fl, 'adapt', path, forced)
                except ValueError as e:
                    failures.append('Recherche FRA imposée : ' + str(e))
            if allow_levels and explicit_levels:
                for level in levels:
                    if len(alternatives) >= 3:
                        break
                    try:
                        check_budget()
                        route, path = nav.generate(dep, arr, level, radius, rad.blocks(dep, arr, None), options, allow_steps=True, via=mandatory, when=clock.now(), enable_fra=request.get('enable_fra', True), terminal=request)
                        consider(route, level, 'adapt', path)
                    except ValueError as e:
                        failures.append(f'FL{level}: ' + str(e))
            if len(alternatives) < 3 and allow_levels and primary.get('ok') and (rejected or request.get('mode') == 'validate'):
                consider(primary['route'], fl, 'adapt')
            # A stepped route can connect airway bands even when the target-FL graph is disconnected.
            if allow_levels and level_ok and len(alternatives) < 3 and (rejected or request.get('mode') == 'validate'):
                try:
                    check_budget()
                    route, path = nav.generate(dep, arr, fl, radius, blocks, options, True, mandatory, clock.now(), request.get('enable_fra', True), request)
                    consider(route, fl, 'adapt', path)
                except ValueError as e:
                    failures.append(str(e))
            if len(alternatives) < 3 and (level_ok or primary.get('ok')):      # une route trouvée avec une ERREUR a des variantes par pénalisation de liens ; sans route (et sans affaire de niveau) elles ne peuvent rien
                try:
                    routes = nav.alternate_routes(dep, arr, fl, radius, blocks, count=4, profile_options=options, allow_steps=bool(allow_levels), via=mandatory, when=clock.now(), enable_fra=request.get('enable_fra', True), terminal=request, return_paths=True)
                    for route, path in routes:
                        consider(route, fl, 'adapt' if allow_levels else 'natural', path)
                        if len(alternatives) == 3:
                            break
                except ValueError as e:
                    failures.append(str(e))
            if allow_levels and level_ok:
                for level in levels:
                    if len(alternatives) >= 3:
                        break
                    began = time.perf_counter()
                    found = False
                    try:
                        check_budget()
                        route, path = nav.generate(dep, arr, level, radius, rad.blocks(dep, arr, None), options, allow_steps=True, via=mandatory, when=clock.now(), enable_fra=request.get('enable_fra', True), terminal=request)
                        found = True
                        consider(route, level, 'adapt', path)
                    except ValueError as e:
                        failures.append(f'FL{level}: ' + str(e))
                    retries.append({'fl': level, 'seconds': round(time.perf_counter() - began, 3), 'found': found})
        except engine.Interrupted as e:      # SOG-0524 : les alternatives interrompues : la route de tête reste rendue
            interrupted = True
            failures.append(str(e))
        except (ValueError, SearchBudget) as e:
            failures.append(str(e))
    wanted = (rejected or bool(request.get('alternatives'))) and not check_only
    if not alternatives:
        failures.extend(e for t in tested for e in t['errors'])
    if alternatives and not interrupted and request.get('mode', 'calculate') == 'calculate':      # SOG-0576 : le verdict d'une alternative EST celui de son texte par le contrôle (une fois, sans reprise)
        interrupted = judge_alternatives(request, nav, rad, alternatives, judged_how, lambda: None)      # le contrôle ne cherche rien : ni budget d'états à tenir (le garde de durée du moteur reste)
    alternatives.sort(key=lambda r: r.get('objective_score', r['distance_nm']))
    if request.get('mode', 'calculate') == 'calculate' and primary.get('ok') and not primary.get('data_gaps') and not any(i['level'] == 'ERREUR' for i in primary['issues']) and request.get('objective') in ['fastest', 'economical']:
        pool = [primary, *(a for a in alternatives if not any(i['level'] == 'ERREUR' for i in a['issues']) and VERDICT_RANK.get(a.get('verdict'), 1) <= VERDICT_RANK.get(primary.get('verdict'), 1))]      # SOG-0576 (l'ergonome, 23 nov.) : la route de tête n'est JAMAIS remplacée par une route moins bien jugée par le contrôle (ni refusée, ni d'un verdict plus faible) : l'alternative écartée reste proposée avec son verdict
        pool.sort(key=lambda r: r.get('objective_score', r['distance_nm']))
        primary = pool[0]
        alternatives = [*pool[1:4], *(a for a in alternatives if not any(a is b for b in pool))][:3]      # SOG-0576 : les alternatives refusées par le contrôle restent proposées avec leur verdict, après les autres
    if request.get('mode', 'calculate') == 'calculate' and primary.get('ok') and not interrupted and alternatives:      # SOG-0611 (l'ergonome, 24 nov.) : une route refusée n'est pas une route
        primary, alternatives = replace_refused_head(primary, alternatives)
    message = ('' if alternatives else 'Aucune alternative trouvée. Consulter les niveaux essayés et leurs motifs d’échec.') if wanted else ''      # SOG-0401 : « sans incompatibilité détectée » n'est plus rendu (c'était un 0 constat sur les seules conditions décidables, 95 contre 555 à examiner) : l'écran compose sa phrase avec `rad.decided` et `rad.review`
    repli = None
    if rejected and not alternatives and not check_only and not interrupted and request.get('proposals') is not False:      # SOG-0659 : `proposals: false` (le calcul d'un niveau de la recherche de niveaux : « la route de TÊTE seule, ni alternatives ni propositions ») : les propositions de repli ne se cherchent pas ; absent ou vrai : comme avant
        engine.STATE_CEIL = s0 + bounds['total_states']      # les propositions de repli ont la fin du budget
        nav._routing_cache.clear()
        try:
            repli = recovery.propose(request, nav, rad)
        except engine.Interrupted as e:
            interrupted = True
            repli = dict(proposals=[], pieces=[], note='Repli interrompu : ' + str(e))
        except (ValueError, KeyError) as e:
            repli = dict(proposals=[], pieces=[], note='Repli : ' + str(e))
        if repli.get('proposals'):
            message = 'Calcul réseau incomplet : ' + str(len(repli['proposals'])) + ' propositions de repli, dont ' + str(repli.get('fra_pieces', 0)) + ' portion(s) FRA. Les raccords DCT restent non validés.'
    if interrupted and primary.get('ok'):      # SOG-0524 : une phase de plus (reprise RAD, alternatives, repli) a été interrompue : la route de tête est rendue, la réponse le dit
        primary.setdefault('issues', []).insert(0, {'level': 'REVUE', 'text': 'Calcul interrompu : le poste est trop lent (plus de ' + format(bounds['guard_s'], 'g') + ' s) pendant une reprise RAD, les alternatives ou le repli : la route rendue est celle de tête, sans ce qui n\u2019a pas pu être cherché ; relancer le calcul.'})
    for r in [primary, *alternatives, *((repli or {}).get('proposals') or [])]:        # SOG-0161 : chaque tronçon classé (contrôlé / incomplet / repli / erreur), par couche, et le pourcentage de la distance contrôlée
        layered.annotate(r, rad)
        if isinstance(r, dict) and r.get('ok', True) is not False:      # α7 (l'ergonome, 23 déc. 2026) : sur CHAQUE route, le nombre de ses tronçons lus des seules pages HTML du SIA (`verify`), 0 sans ; Features en fait une ligne sous la route
            r['verify_segments'] = sum(1 for l in r.get('legs') or [] if isinstance(l, dict) and l.get('verify'))
    info = first_info
    level_retry = {'tried': bool(retries), 'matters': level_ok, 'why': level_why, 'levels': retries} if rejected and request.get('mode', 'calculate') == 'calculate' else None
    timing = {'context_s': context_s, 'tracks_s': (getattr(nav, 'nat', None) or {}).get('seconds'), 'graph_s': first_graph_s, 'skeleton_s': (info or {}).get('skeleton_s'), 'sections': list((info or {}).get('steps') or []), 'retries': retries, 'total_s': round(time.perf_counter() - started, 3)}      # SOG-0354 L5 (3) : où le temps est passé, étape par étape, avec la borne de chacune
    return dict(base=base_stamp.of_results(nav, [primary, *alternatives]), skipped_segments=getattr(nav, 'skipped_segments', 0), budget=bounds, interrupted=interrupted, states=getattr(nav, 'states_total', 0) - s0, timing=timing, sections=info, level_retry=level_retry, primary=primary, alternatives=alternatives, recovery=repli, coverage_gaps=coverage_gaps, rad_search_attempts=rad_retries, alternative_message=message, alternative_failures=list(dict.fromkeys(failures)),
                search=dict(algorithm='A* avec labels altitude ; variantes par pénalisation des liens', last=nav.last_search if hasattr(nav, 'last_search') else None, total_seconds=round(time.perf_counter() - started, 3)),
                automatic_alternatives=rejected and not check_only, alternative_attempts=tested, input_route=request.get('route', ''), via=request.get('via', []), dep=request.get('dep'), arr=request.get('arr'))


def _cut(text):
    return text[:MAX_TEXT] if isinstance(text, str) else text


def _bound_one(r):
    """Un résultat de assess, borné : segments, remarques et textes à leur plafond (`truncated` le dit)."""
    r = dict(r)
    cut = []
    if len(r.get('legs', [])) > MAX_LEGS:
        r['legs'] = r['legs'][:MAX_LEGS]
        cut.append('legs')
    if len(r.get('issues', [])) > MAX_ISSUES:
        r['issues'] = r['issues'][:MAX_ISSUES]
        cut.append('issues')
    if len(r.get('rad', [])) > MAX_RAD:                      # les mentions RAD à examiner : les premières, le total dit (`rad_count`), sans les en-têtes répétés de chaque mention
        r['rad_count'] = len(r['rad'])
        r['rad'] = r['rad'][:MAX_RAD]
        cut.append('rad')
    r['rad'] = [{k: v for k, v in m.items() if k != 'headers'} for m in r.get('rad', [])]
    if len(r.get('profile_changes') or []) > MAX_PROFILE_CHANGES:      # SOG-0401 : les changements de palier du profil ; `profile_changes_total` dit le total
        r['profile_changes'] = r['profile_changes'][:MAX_PROFILE_CHANGES]
    if isinstance(r.get('report'), str):
        r['report'] = r['report'][:MAX_REPORT]
    for k in ('route', 'status', 'error', 'limitation'):
        if k in r:
            r[k] = _cut(r[k])
    if cut:
        r['truncated'] = cut
    return r


def with_window(res, c):
    """Le résultat, avec `window: { from, until }` (ISO UTC) quand le calcul sait dire sa fenêtre : le même résultat pour tout départ dans
    [from, until[ (route_engine/clock.py) ; sans fenêtre (inconnue, ou nulle), rien n'est ajouté et le cache garde la minute."""
    end = c.until()
    if end is None or end - c.instant < dt.timedelta(minutes=1):
        return res
    iso = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
    return dict(res, window={'from': iso(c.instant), 'until': iso(end)})


def bound_result(res):
    """Le plan, borné : trois alternatives au plus, segments, remarques et essais plafonnés."""
    out = dict(res)
    out['primary'] = _bound_one(res['primary'])
    out['alternatives'] = [_bound_one(a) for a in res['alternatives'][:MAX_ALTERNATIVES]]
    out['alternative_failures'] = [_cut(x) for x in res['alternative_failures'][:40]]
    out['alternative_attempts'] = [dict(a, errors=[_cut(e) for e in a['errors'][:10]]) for a in res['alternative_attempts'][:40]]
    out['coverage_gaps'] = [_cut(x) for x in (res.get('coverage_gaps') or [])[:20]]
    out['rad_search_attempts'] = [{k: (v[:20] if isinstance(v, list) else _cut(v)) for k, v in x.items()} for x in (res.get('rad_search_attempts') or [])[:3]]
    if isinstance(res.get('recovery'), dict):          # le repli (recovery.py) : trois propositions au plus, chacune bornée comme un résultat
        rec = dict(res['recovery'])
        rec['proposals'] = [_bound_one(x) for x in (rec.get('proposals') or [])[:MAX_ALTERNATIVES]]
        rec['pieces'] = (rec.get('pieces') or [])[:60]
        rec['note'] = _cut(rec.get('note'))
        out['recovery'] = rec
    return out


SOLVER_LOCK = threading.RLock()        # un seul calcul à la fois (RouteSim 4 : SOLVER_LOCK)
COLLECTOR = collector.Collector(SOLVER_LOCK)      # le ramasse-miettes en pause pendant un calcul, son passage après la réponse (route_engine/collector.py)


def retry_levels(request, fl):
    """Les niveaux de repli d'une demande, dans l'ordre où `plan` les essaie, et s'ils sont écrits par l'appelant : ([niveaux], écrits) ; ValueError si l'un sort de FL010 à FL660."""
    levels = request.get('alternative_levels', [])
    explicit = bool(levels)
    if isinstance(levels, str):
        levels = [int(x.strip().upper().replace('FL', '')) for x in levels.split(',') if x.strip()]
    if any(not 10 <= int(x) <= 660 for x in levels):
        raise ValueError('Paliers alternatifs : FL010 à FL660.')
    return (list(dict.fromkeys(map(int, levels))) if levels else list(range(fl - 20, max(50, fl - 200) - 1, -20))), explicit


def level_hint(request):
    """Les niveaux qu'une demande peut calculer (le sien et ses replis) quand elle en essaie plusieurs, sinon None : la route libre calcule alors les voisins
    de chaque point UNE fois pour tous (SOG-0587, fra.LEVEL_HINT), au lieu d'une fois par niveau ; la sélection reste faite à chaque niveau."""
    if not request.get('allow_levels', True):
        return None
    try:
        fl = int(request['fl'])
        return frozenset([fl, *retry_levels(request, fl)[0]])
    except (KeyError, TypeError, ValueError):
        return None


def compute(request, data, rad_file, fra_file, stop=None):
    """Le plan d'une demande fermée sur le dossier des données `data` (sia/base, proc) et les fichiers compilés RAD et FRA. ValueError : demande refusée ou calcul impossible (le message est dit).
    `stop` (le `job.cancelled` du lanceur) : regardé aux points sûrs du moteur (engine.halt) ; demandé, le calcul lève engine.Cancelled, qui n'est jamais
    une réponse : les `finally` rendent tout, et l'appelant ne garde rien."""
    request = check_request(request)
    try:
        with SOLVER_LOCK:
            hint = level_hint(request) if fra.LEVEL_HINT is None else None      # un appel de `levels` a déjà posé les siens : ils restent (calculé avant SHARED : une erreur ici ne laisse rien derrière elle)
            rad_geometry.SHARED = {}      # les espaces RAD lus une fois pour toute la demande, retirés à sa fin, sous le verrou (une seule demande à la fois)
            if hint:
                fra.LEVEL_HINT = hint
            COLLECTOR.pause()      # le ramasse-miettes des cycles en pause le temps du calcul ; son passage vient après la réponse (route_engine/collector.py)
            outer_stop, engine.STOP = engine.STOP, stop if stop is not None else engine.STOP      # sous le verrou : l'arrêt de CETTE demande (un appel imbriqué sans `stop` garde celui de son appelant)
            files = engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE      # les fichiers du moteur posés ET rendus SOUS le verrou : la préparation du contexte (warm), qui lit à côté d'un travail, ne les voit jamais changer
            engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = data, rad_file, fra_file
            try:
                instant, timed = request_instant(request)
                with clock.computing(instant) as c:
                    if not timed:
                        clock.unknown("la demande ne donne pas d'heure")
                    clock.until(instant.date() + dt.timedelta(days=1))      # les lectures au jour (cycle, RAD, procédures) : le jour suivant
                    return with_window(bound_result(plan(request, data)), c)
            finally:
                engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = files
                engine.DEADLINE = engine.STATE_CEIL = None
                engine.STOP = outer_stop
                COLLECTOR.resume_later()
                rad_geometry.SHARED = None
                if hint:
                    fra.LEVEL_HINT = None
                    _trim_neighbours()      # les voisins de tous les niveaux restent pour la retouche suivante, dans la borne fra.KEEP_PAIRS
    except engine.Interrupted as e:      # SOG-0524 : le garde-fou de temps a joué hors des phases que `plan` rattrape (la lecture du contexte, les sections) : la réponse est « interrompu », jamais une exception qui sort
        return bound_result(dict(budget=budgets(request, False), interrupted=True, states=0, timing={}, sections=None, level_retry=None, primary=dict(ok=False, status='CALCUL INTERROMPU', error=str(e), route=request.get('route', ''), legs=[], issues=[]), alternatives=[], recovery=None, coverage_gaps=[], rad_search_attempts=[], alternative_message='', alternative_failures=[],
                                 search=dict(algorithm='A* avec labels altitude ; variantes par pénalisation des liens', last=None, total_seconds=None), automatic_alternatives=False, alternative_attempts=[], input_route=request.get('route', ''), via=request.get('via', []), dep=request.get('dep'), arr=request.get('arr')))
    finally:
        engine.SEARCH_CAP_S = 120.0


PARITY_KEYS = {'action', 'adep', 'adest', 'fl', 'date'}
ICAO = re.compile(r'[A-Z]{4}\Z', re.A)


def check_parity(args):
    """SOG-0908 b : la demande d'une parité, FERMÉE : { action: 'parity', adep, adest, fl (requis : entier de 10 à 660), date? } ; ValueError sinon. Elle ne devient pas une demande du moteur : rien ne se cherche."""
    if not isinstance(args, dict) or set(args) - PARITY_KEYS or args.get('action') != 'parity':
        raise ValueError('parity : action, adep, adest, fl, date')
    for k in ('adep', 'adest'):
        if not isinstance(args.get(k), str) or not ICAO.match(args[k].strip().upper()):
            raise ValueError(f'{k} : un code OACI de 4 lettres')
    if isinstance(args.get('fl'), bool) or not isinstance(args.get('fl'), int) or not 10 <= args['fl'] <= 660:
        raise ValueError('fl : un entier de 10 à 660 (FL010 à FL660)')
    if 'date' in args:
        try:
            dt.datetime.fromisoformat(args['date'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            raise ValueError('date : ISO 8601') from None
    return dict(args, adep=args['adep'].strip().upper(), adest=args['adest'].strip().upper())


def parity(args, data, rad_file, fra_file):
    """SOG-0908 b : la série de niveaux du tracé direct (level_rule.parity) : AUCUNE recherche, AUCUN graphe, seulement le contexte de la date (déjà gardé d'un appel à l'autre) et le tableau des niveaux de la France."""
    args = check_parity(args)
    with SOLVER_LOCK:      # les fichiers du moteur posés et rendus sous le verrou, comme compute (la préparation du contexte lit à côté d'un travail)
        files = engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE
        engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = data, rad_file, fra_file
        try:
            nav, _rad = context({}, data)      # SANS la date : elle n'est que la clé du contexte gardé, une parité à une autre date que celle du vol ne doit pas évincer le contexte chaud du pilote (MAX_CONTEXTS = 2)
            table = level_rule.load(nav.data_dir / 'route' / 'levels_fr.json')
            return dict(ok=True, **level_rule.parity(args['adep'], args['adest'], args['fl'], nav.ads, table))
        finally:
            engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = files
            engine.DEADLINE = engine.STATE_CEIL = None


WARM_SAID = ('built', 'ready', 'rad', 'busy', 'no-base')


def warm(data, rad_file, fra_file, date=None):
    """route/warm (premier calcul, 30 déc. 2026) : le contexte de la date du vol (le Nav, le RAD : context) lu AVANT le premier calcul, avec les fichiers que ce calcul lira.
    Rien n'est calculé ni écrit ; le contexte est celui que garde déjà `context` (même clé, mêmes bornes MAX_CONTEXTS et IDLE_S, même empreinte : une base changée le refait).
    Un calcul qui arrive pendant la préparation attend le verrou et trouve le contexte prêt : jamais un second. Jamais d'attente : un calcul qui tient le verrou → 'busy'
    (il lit lui-même le contexte), rien n'est fait. Sans base : 'no-base', rien n'est lu. { ok: True, warm: un mot de WARM_SAID } ; une autre erreur sort (l'appelant la tait)."""
    if not os.path.isdir(os.path.join(str(data), 'sia', 'base')):
        return {'ok': True, 'warm': 'no-base'}
    if not SOLVER_LOCK.acquire(blocking=False):
        return {'ok': True, 'warm': 'busy'}
    try:
        files = engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE
        engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = data, rad_file, fra_file
        before = dict(CONTEXT_STATS)
        COLLECTOR.pause()      # comme un calcul : le ramasse-miettes des cycles attend la fin de la lecture (le Nav alloue beaucoup)
        try:
            context({'date': date} if date else {}, data)
        finally:
            COLLECTOR.resume_later()
            engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = files
        said = 'built' if CONTEXT_STATS['built'] > before['built'] else 'rad' if CONTEXT_STATS['rad_only'] > before['rad_only'] else 'ready'
        return {'ok': True, 'warm': said}
    finally:
        SOLVER_LOCK.release()


BROKEN_RAD_CODES = ('rad_block', 'rad_rule', 'connector_limit', 'space_dct_limit')      # SOG-0537 : les règles du RAD CONNUES et enfreintes (l'annexe 2B, la limite de raccord, la limite d'un direct dans un espace)


def no_conforming_issue(issues):
    """SOG-0537 (a) : la revue « aucune route sans infraction » : { level, code: no_conforming_route, values: { violations, rad_rules, connectors, space_dct, ids }, text } ; None quand aucune règle connue n'est enfreinte. `violations` compte TOUTES les règles du RAD enfreintes (la règle de l'annexe 2B, la limite d'un raccord, la limite d'un direct dans un espace) : le compte de la phrase est celui des erreurs listées (avant : seules les règles de l'annexe 2B, « 1 règle » pour une route qui en enfreint 2 ; les valeurs ne sont plus vides) ; `ids` : les références des règles de l'annexe 2B (au plus 10)."""
    broken = [i for i in issues if i.get('level') == 'ERREUR' and i.get('code') in BROKEN_RAD_CODES]
    if not broken:
        return None
    count = lambda *codes: sum(1 for i in broken if i['code'] in codes)
    ids = [str((i.get('values') or {}).get('id')) for i in broken if i['code'] in ('rad_block', 'rad_rule') and (i.get('values') or {}).get('id')][:10]
    return {'level': 'REVUE', 'code': 'no_conforming_route', 'values': {'violations': len(broken), 'rad_rules': count('rad_block', 'rad_rule'), 'connectors': count('connector_limit'), 'space_dct': count('space_dct_limit'), 'ids': ids},
            'text': f'Aucune route sans infraction aux règles RAD que le contrôle sait décider : la meilleure route est rendue, elle enfreint {len(broken)} règle(s) connue(s) (listées dans les erreurs) : Eurocontrol refusera ce plan.'}


MAX_LEVELS = 12      # SOG-0529 (le niveau « Auto » de Carburant) : au plus douze niveaux par appel


def check_levels(levels):
    """La liste des niveaux d'un appel `levels` : [entiers de 10 à 660], 1 à MAX_LEVELS, sans doublon (l'ordre est celui de l'appelant : il est celui de ses préférences) ; ValueError sinon."""
    if not isinstance(levels, list) or not 1 <= len(levels) <= MAX_LEVELS:
        raise ValueError(f'levels : une liste de 1 à {MAX_LEVELS} niveaux')
    out = []
    for x in levels:
        if isinstance(x, bool) or not isinstance(x, int) or not 10 <= x <= 660:
            raise ValueError('levels : des entiers de 10 à 660 (FL010 à FL660)')
        if x not in out:
            out.append(x)
    return out


def semicircular(p):
    """SOG-0530 lot B : le contrôle du niveau de croisière d'un niveau, en un mot : 'warning' (un niveau qui ne suit pas la règle semi-circulaire de l'AIP de France), 'undecided' (une route trop près d'une coupure, ou sans variation magnétique), 'ok' (des tronçons de France jugés, aucun avertissement), 'no_table' (aucun tronçon de France jugé : un autre État, ou le tableau n'est pas lu) ; None sans contrôle. Jamais un blocage : `valid` ne la lit pas."""
    rule = p.get('level_rule')
    if not isinstance(rule, dict):
        return None
    return 'warning' if rule.get('warnings') else 'undecided' if rule.get('undecided') else 'ok' if rule.get('checked') else 'no_table'


MAX_ARRIVAL_LIMIT_NM = 2000      # SOG-0546 : au-delà, la limite lue n'est pas une limite de raccord : l'ancienne règle


def arrival_limit(rad, request):
    """SOG-0546 : la limite du direct au raccord d'ARRIVÉE du terrain d'arrivée de la demande, en NM, quand le RAD la donne CONNUE et NON NULLE (`dct_limits.limit_of`) ; None sinon (limite nulle, inconnue ou complexe, pas de RAD, pas d'arrivée) : les portes FRA restent jugées comme avant (`engine.terminal_gates`)."""
    arr = str(request.get('arr') or '').upper()
    if not arr or not getattr(rad, 'book', None):
        return None
    limit = dct_limits.limit_of(rad, arr, 'arr')
    nm = limit['nm']      # relu par `int()` d'un classeur du dépôt de l'utilisateur : un entier, mais sans borne (revue de Sécurisation) : bornée AVANT tout `float()` (10**400 lève OverflowError), et une limite énorme n'ouvrirait pas toutes les portes
    return float(nm) if limit['state'] == 'known' and isinstance(nm, int) and not isinstance(nm, bool) and 0 < nm <= MAX_ARRIVAL_LIMIT_NM else None


def departure_limit(rad, request):
    """SOG-0547 : la limite du direct au raccord de DÉPART du terrain de départ de la demande, en NM (0 : la route doit commencer au dernier point d'une SID), quand le RAD la donne CONNUE (`dct_limits.limit_of`, entière, de 0 à MAX_ARRIVAL_LIMIT_NM, cellule sans partie barrée retirée : une limite douteuse ne change pas le choix du raccord) ; None sinon (pas de RAD, limite inconnue ou complexe, pas de départ)."""
    dep = str(request.get('dep') or '').upper()
    if not dep or not getattr(rad, 'book', None):
        return None
    limit = dct_limits.limit_of(rad, dep, 'dep')
    nm = limit['nm']
    return nm if limit['state'] == 'known' and isinstance(nm, int) and not isinstance(nm, bool) and 0 <= nm <= MAX_ARRIVAL_LIMIT_NM and not limit.get('struck') else None


def level_summary(level, res):
    """Une ligne par niveau, pour l'appelant (SOG-0529) : { fl, points, ok, valid, status, distance_nm, route, connector, reason, errors, states, interrupted }.
    `unverifiable_count`, `violations_count` : le nombre d'éléments de `unverifiable[]` et de `violations[]` de la route de ce niveau, les MÊMES listes que celles de route/compute pour cette route (Carburant dit « Non vérifiable : 2 points » par niveau) ; 0 sans route ;
    `points` (SOG-0545) : les POSITIONS des points de la route de ce niveau, { id, lat, lon }, de la MÊME source et de la MÊME forme que `points` de la route principale de route/compute (`view.points_of` : dans l'ordre, sans doublon, au plus MAX_POINTS) ; [] quand aucune route n'est trouvée ;
    `valid` : une route trouvée, un contrôle SANS erreur et aucune limite de raccord du RAD dépassée (un raccord direct que l'IFPS refusera n'est JAMAIS une route valide : `reason` le dit) ;
    `connector` : 'procedure' (chaque extrémité qui a des procédures publiées en utilise une), 'direct' (une extrémité a des procédures publiées mais est volée par un raccord DCT : aucune n'est volable à ce niveau) ou 'none' (aucune extrémité n'a de procédure publiée : le raccord direct est le seul)."""
    p = res['primary']
    errors = [i['text'] for i in p.get('issues') or [] if i['level'] == 'ERREUR']
    exceeded = [x for x in ((p.get('dct_limits') or {}).get('checked') or []) if x.get('state') == 'exceeded']
    kinds = {l.get('kind') for l in p.get('legs') or []}
    coverage = p.get('procedure_coverage') or {}
    ends = [(p.get('dep'), 'SID' in kinds), (p.get('arr'), bool(kinds & {'STAR', 'APPROACH_LINK'}))]
    have = [(ad, used) for ad, used in ends if ad and any(k.endswith('_total') and v for k, v in (coverage.get(ad) or {}).items())]
    connector = 'none' if not have else 'procedure' if all(used for _ad, used in have) else 'direct'
    ok = bool(p.get('ok'))
    valid = ok and not errors and not exceeded and not res.get('interrupted')
    if res.get('interrupted'):
        reason = 'calcul interrompu : le poste est trop lent'
    elif not ok:
        reason = str(p.get('error') or p.get('status') or 'aucune route').split('. ')[0][:200]
    elif exceeded:
        x = exceeded[0]
        reason = f"raccord direct de {x['leg_nm']:g} NM à {'l’arrivée' if x['end'] == 'arr' else 'au départ'} au-delà de la limite de {x['limit_nm']:g} NM du RAD ({x['rule']}) : à examiner, jamais une route valide"
    elif errors:
        reason = errors[0][:200]
    else:
        reason = 'route valide'
    return {'fl': level, 'points': view.points_of(p), 'reason_code': p.get('error_code'), 'unverifiable_count': len(p.get('unverifiable') or []), 'violations_count': len(p.get('violations') or []), 'rad': view.violated_block(res), 'ok': ok, 'valid': valid, 'status': p.get('status'), 'distance_nm': p.get('distance_nm'), 'route': p.get('route') or '', 'connector': connector, 'reason': reason,
            'errors': [e[:160] for e in errors[:3]], 'verdict': p.get('verdict'), 'warnings': len(p.get('warnings') or []), 'semicircular': semicircular(p), 'states': res.get('states'), 'interrupted': bool(res.get('interrupted'))}      # SOG-0532 (3) : `verdict` (violates | unverifiable | conform) : le même mot que la réponse de route/compute


LEVELS_BUDGET_S = 300      # SOG-0529 (relecture de Sécurisation) : le temps de l'appel ENTIER (douze niveaux de 120 s au pire tiendraient le verrou des calculs pendant 24 minutes) ; testé AVANT chaque niveau


def _release_neighbours():
    """SOG-0587 : les voisins de route libre d'un clic ne restent pas en mémoire quand il est fini. Sous le verrou du solveur (un RLock : `context()` modifie `_CONTEXTS` sous lui, et `levels` ne le tient que pendant chaque `compute`, pas entre deux niveaux) et sur une COPIE des contextes : un autre calcul qui modifie `_CONTEXTS` ne fait jamais lever « mutated during iteration » depuis le `finally` d'un clic (Sécurisation, 26 nov.)."""
    with SOLVER_LOCK:
        for hit in list(_CONTEXTS.values()):
            route_free = getattr(hit['nav'], 'fra', None)
            if route_free is not None:
                route_free.release()


def _trim_neighbours():
    """La fin d'une demande ou d'un clic : les voisins de route libre restent pour la retouche suivante quand ils tiennent dans fra.KEEP_PAIRS, sinon ils
    sont rendus (Fra.trim) ; même marche que `_release_neighbours` : sous le verrou du solveur, sur une COPIE des contextes."""
    with SOLVER_LOCK:
        for hit in list(_CONTEXTS.values()):
            route_free = getattr(hit['nav'], 'fra', None)
            if route_free is not None:
                route_free.trim()


def levels(template, levels, data, rad_file, fra_file, first_valid=False, stop=None, budget_s=LEVELS_BUDGET_S, clock=time.monotonic, on_level=None, known=None, judged=None):
    """SOG-0529 : le calcul d'UNE demande à chaque niveau de `levels` (dans l'ordre de l'appelant), en un appel : { levels: [level_summary], first_valid: le premier niveau VALIDE ou None, stopped: 'first-valid' | 'end' | 'cancelled' | 'time', asked }.
    Chaque niveau est la route de TÊTE seule (ni alternatives ni propositions) avec le budget d'états de la tête (HEAD_STATES : `compute` le pose à chaque appel) ; `first_valid` : on s'arrête au premier niveau valide.
    `stop` (le `job.cancelled` du lanceur) et `budget_s` (le temps de l'appel entier) sont testés AVANT chaque niveau : l'arrêt rend les niveaux déjà calculés (`stopped` 'cancelled' ou 'time' ; `asked` dit combien étaient demandés)."""
    wanted = check_levels(levels)
    out, first, why = [], None, 'end'
    begin = clock()
    fra.LEVEL_HINT = frozenset(wanted)      # SOG-0587 (une variable de module que lit tout calcul : un autre calcul qui tourne entre deux niveaux la voit, sans conséquence sur son résultat puisque la sélection est refaite par niveau) : les voisins de route libre sont calculés UNE fois pour tous les niveaux du clic (la sélection est refaite par niveau : le résultat est celui du niveau seul)
    try:
        return _levels_loop(template, wanted, out, first, why, begin, data, rad_file, fra_file, first_valid, stop, budget_s, clock, on_level, known, judged)
    finally:
        fra.LEVEL_HINT = None
        _trim_neighbours()


def _levels_loop(template, wanted, out, first, why, begin, data, rad_file, fra_file, first_valid, stop, budget_s, clock, on_level, known, judged):
    for level in wanted:
        if stop is not None and stop():
            why = 'cancelled'
            break
        if clock() - begin >= budget_s:
            why = 'time'
            break
        row = (known or {}).get(level)      # SOG-0586 (Auto 2) : un niveau déjà jugé (gardé par le lanceur) n'est pas recalculé
        if row is None:
            res = compute(dict(template, fl=level, alternatives=False, proposals=False), data, rad_file, fra_file)      # SOG-0659 : la route de TÊTE seule : sans propositions de repli (5 à 16 s par niveau sans route, 65 % des 56 s de douze niveaux)
            row = level_summary(level, res)
            if judged is not None:      # le niveau jugé est rendu au lanceur AVANT le suivant : une annulation ou un arrêt ne le perd pas ; un rappel qui échoue n'arrête jamais le calcul
                try:
                    judged(level, row)
                except Exception:
                    pass
        out.append(row)
        if on_level is not None:      # SOG-0563 : l'avancement de l'appel (n niveaux faits sur n demandés), rendu au lanceur après CHAQUE niveau : le résultat ne change pas ; un rappel qui échoue n'arrête jamais le calcul
            try:
                on_level(len(out), len(wanted))
            except Exception:
                pass
        if row['valid'] and first is None:
            first = level
            if first_valid:
                why = 'first-valid'
                break
    conforming = [r['fl'] for r in out if r.get('semicircular') == 'ok']      # SOG-0530 lot C : les niveaux ESSAYÉS qui suivent la règle semi-circulaire de la France
    first_ok = next((r['fl'] for r in out if r['valid'] and r.get('semicircular') == 'ok'), None)      # le premier niveau VALIDE qui la suit
    off_rule = next((r['fl'] for r in out if r['valid'] and r.get('semicircular') == 'warning'), None)      # un niveau valide qui ne la suit pas
    return {'levels': out, 'first_valid': first, 'stopped': why, 'asked': len(wanted), 'conforming_tried': conforming[:MAX_LEVELS], 'first_valid_conforming': first_ok,      # SOG-0530 lot C : `no_conforming_valid` : des niveaux conformes ont été essayés, AUCUN n'a de route valide, et un niveau valide hors règle existe : c'est la raison pour laquelle « Auto » garde un niveau hors de la règle (l'écran ne le déduit pas)
            'no_conforming_valid': bool(conforming) and first_ok is None and off_rule is not None}
