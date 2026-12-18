"""SOG-0530 lot B : le contrôle du niveau de croisière contre la règle semi-circulaire de l'AIP de France (ENR 1.7.5), un AVERTISSEMENT, jamais un blocage.

La source est le tableau lu par le lanceur à chaque cycle (tools/sia_enr17.py → data/route/levels_fr.json, lot A) : en dessous du FL195 les niveaux IFR des routes magnétiques 000°–179° (impairs : 10, 30 … 190) et
180°–359° (pairs : 20 … 180) ; dans l'UTA (195 < FL < 660) 090°–269° (210, 230 … 390, 410, 450, 490) et 270°–089° (200, 220 … 400, 430, 470, 510). Rien d'autre n'est lu : pas de table pour un autre État, pas de règle VFR
(la hauteur d'application n'est dans aucune des deux pages lues : le moteur est IFR seulement), pas de sens propre d'une voie (l'ENR 3 et le RAD priment, dit par le tableau lui-même : « sauf indication contraire » : ils ne sont pas lus ici).

Le contrôle porte sur chaque tronçon EN CROISIÈRE (même altitude au début et à la fin, un niveau de vol rond) :
  - l'État du tronçon : la zone de la base d'où vient sa voie (`source_zone`) ; un tronçon d'une cellule FRA de France (`fra_area` « LF… ») est en France ; un direct n'a pas de zone : il prend celle des deux tronçons voisins quand ils sont de la MÊME zone (un direct entre deux voies françaises est en France), celle du seul voisin quand il est au bord de la route (après la SID, avant la STAR), sinon l'État est inconnu (la zone d'une voie est celle de la base d'où elle vient : une voie qui passe la frontière peut n'être qu'en partie dans cet État ; limite connue) ;
  - la route MAGNÉTIQUE : le cap vrai du tronçon moins la variation magnétique (est positive) du milieu du tronçon, ESTIMÉE par la variation des aérodromes voisins de l'index (les trois plus proches, pondérés) : il n'y a pas de modèle magnétique dans le moteur ;
  - la MARGE de cette estimation : 2° + l'écart entre les trois variations (+ 1° si le plus proche est à plus de 300 NM) : une route à moins de la marge d'une coupure (000°/180° sous le FL195, 090°/270° dans l'UTA) n'est PAS décidée (« route proche d'une limite »), jamais un faux avertissement.
Les tronçons consécutifs de même conclusion sont rendus en UNE ligne (de leur premier point au dernier). Le fichier du tableau vient du dépôt de données : il est lu borné (64 Ko) et chaque nombre est contrôlé (10–660, croissant, 60 au plus) ; un fichier qui ne se lit pas n'est pas un tableau.

  check(legs, ads, table) → (avertissements, non vérifiables, notes, stats) : trois listes de { code, values, text } et { cycle, checked } (`checked` = les tronçons de croisière de France jugés conformes ou non, hors doute) ; les NOTES (`level_rule_no_table` : un État sans tableau) ne comptent pas pour le verdict : elles le DISENT seulement
"""
import bisect
import math
import os
import re

from . import geo, airway_permissions

MAX_FILE = 65536
MAX_LEVELS = 60
MAX_RUNS = 20      # au plus ce nombre de lignes par code ; le reste n'est que compté (`more`)
CYCLE = re.compile(r'\d{4}-\d{2}-\d{2}\Z', re.A)
CRUISE_SKIP = {'SID', 'STAR', 'APPROACH_LINK', 'VIA_AD', 'UNRESOLVED_AIRWAY'}
_CACHE = {}


def _series(x):
    ok = isinstance(x, list) and 5 <= len(x) <= MAX_LEVELS and all(isinstance(v, int) and not isinstance(v, bool) and 10 <= v <= 660 for v in x) and x == sorted(set(x))
    return x if ok else None


def load(path):
    """Le tableau du cycle { cycle, lower: [a, b], upper: [a, b] } (les niveaux IFR) ; None quand le fichier est absent ou ne se lit pas (jamais un tableau deviné). Mémorisé par (date, taille) du fichier."""
    try:
        st = os.stat(path)
        key = (str(path), st.st_mtime_ns, st.st_size)
        if key in _CACHE:
            return _CACHE[key]
    except OSError:
        return None
    import safe_json      # SOG-0468 (a) : l'UNE lecture bornée des fichiers JSON du dépôt de données (K469) : jamais d'exception, une raison (absent, trop gros, illisible, NaN) = pas de tableau
    doc, why = safe_json.read(path, MAX_FILE)
    if why:
        return None
    table = None
    try:
        if (isinstance(doc, dict) and doc.get('schema') == 1 and doc.get('zone') == 'fr' and isinstance(doc.get('cycle'), str) and CYCLE.match(doc['cycle'])
                and doc.get('tracks') == {'lower': ['000-179', '180-359'], 'upper': ['090-269', '270-089']}):
            lower = [_series(x) for x in (doc.get('lower') or {}).get('ifr') or []]
            upper = [_series(x) for x in doc.get('upper') or []]
            if len(lower) == 2 and len(upper) == 2 and None not in lower and None not in upper:
                table = dict(cycle=doc['cycle'], lower=lower, upper=upper)
    except (AttributeError, TypeError):
        table = None
    if len(_CACHE) > 8:
        _CACHE.clear()
    _CACHE[key] = table
    return table


def _number(x, bound):
    """Un nombre fini, pas un booléen, de valeur absolue au plus `bound` : la BORNE d'abord (NaN et inf y échouent ; un entier de 400 chiffres n'est jamais converti : math.isfinite levait OverflowError, revue de Sécurisation, SOG-0908 b)."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) and -bound <= x <= bound


def _zone(z):
    """Une zone de la base (« fr », « gb » : 2 à 4 lettres minuscules) ; None sinon : la zone vient de la base (non fiable), sans type ni longueur (revue de Sécurisation)."""
    return z if isinstance(z, str) and re.fullmatch(r'[a-z]{2,4}', z) else None


_MAGVAR = (None, 0, None)      # (l'index des aérodromes, sa taille, ses aérodromes à variation triés par latitude) : refait quand l'index change


def _magvar_points(ads):
    """Les aérodromes de l'index qui portent une variation, triés par latitude : [(lat, rang dans l'index, aérodrome, variation)]. Faits une fois par
    index (un tracé en demande des dizaines : le parcours de l'index entier, des dizaines de milliers d'aérodromes, coûtait l'essentiel de `check`)."""
    global _MAGVAR
    held = _MAGVAR
    if held[0] is ads and held[1] == len(ads):
        return held[2]
    pts = []
    for i, ad in enumerate(ads.values()):
        if not isinstance(ad, dict):      # une entrée forgée de l'index n'empêche pas les autres (SOG-0908 b)
            continue
        v = ad.get('magVar')
        if _number(v, 40) and _number(ad.get('lat'), 90) and _number(ad.get('lon'), 180):      # l'index vient de la base (non fiable) : des nombres FINIS (un inf ferait lever math.sin), jamais un booléen, dans leurs bornes (revue de Sécurisation)
            pts.append((float(ad['lat']), i, ad, float(v)))
    pts.sort(key=lambda x: (x[0], x[1]))
    _MAGVAR = (ads, len(ads), pts)
    return pts


def variation(mid, ads):
    """(variation magnétique en degrés, positive à l'est ; marge en degrés) estimée au point `mid` { lat, lon } par les trois aérodromes de l'index les plus proches qui portent une variation ; None quand il n'y en a aucun à moins de 600 NM.
    Les trois plus proches sont cherchés à partir de la latitude de `mid`, vers le nord et vers le sud : un aérodrome à Δlat de latitude est à au moins R·Δlat
    (le grand cercle ne fait jamais moins que l'écart de latitude) ; la recherche s'arrête quand cette borne dépasse le troisième trouvé. Le résultat est
    celui du parcours de l'index entier, au bit près (mêmes distances geo.nm, même départage : l'ordre de l'index)."""
    pts = _magvar_points(ads)
    lat0 = mid['lat']
    floor = lambda lat: geo.R_NM * math.radians(abs(lat - lat0)) * (1 - 1e-9)      # la borne basse, un rien en dessous (arrondis)
    best = []      # [(distance, rang, variation)], les trois plus proches vus
    hi = bisect.bisect_left(pts, lat0, key=lambda x: x[0])
    lo = hi - 1
    while lo >= 0 or hi < len(pts):
        third = best[2][0] if len(best) == 3 else math.inf
        up = floor(pts[hi][0]) if hi < len(pts) else math.inf
        down = floor(pts[lo][0]) if lo >= 0 else math.inf
        if min(up, down) > third:
            break
        if up <= down:
            p, hi = pts[hi], hi + 1
        else:
            p, lo = pts[lo], lo - 1
        best.append((geo.nm(mid, p[2]), p[1], p[3]))
        best.sort()
        del best[3:]
    near = [(d, v) for d, _i, v in best]
    if not near or near[0][0] > 600:
        return None
    weights = [1 / (d + 20) for d, _v in near]
    var = sum(w * v for w, (_d, v) in zip(weights, near)) / sum(weights)
    spread = max(v for _d, v in near) - min(v for _d, v in near)
    return var, 2.0 + spread + (1.0 if near[0][0] > 300 else 0.0)


def _zones(legs):
    """L'État (la zone de la base) de chaque tronçon : celle de sa voie ; un direct ou un tronçon de FRA prend celle de ses deux voisins de voie quand elle est la même ; sinon None."""
    own = [_zone(l.get('source_zone')) or (('fr' if str(l.get('fra_area') or '').upper().startswith('LF') else None) if l.get('kind') == 'FRA' else None) for l in legs]      # un tronçon d'une cellule FRA de France (« LFFRASW ») est en France : ses points sont ceux de la cellule, y compris ses points de sortie à la frontière
    out = []
    for i, z in enumerate(own):
        if z:
            out.append(z)
            continue
        before = next((own[j] for j in range(i - 1, -1, -1) if own[j]), None)
        after = next((own[j] for j in range(i + 1, len(legs)) if own[j]), None)
        out.append(before if before and before == after else (before or after) if not (before and after) else None)      # un direct au bord de la route (aucune voie d'un côté : la SID, l'aérodrome) prend la zone de la voie de l'autre côté ; entre deux zones différentes : inconnue
    return out


def _cruise_level(leg):
    a, b = leg.get('altitude_start_ft'), leg.get('altitude_end_ft')
    if leg.get('published_series') or leg.get('kind') in CRUISE_SKIP or leg.get('data_gap') or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in (a, b)) or abs(a - b) >= 1:
        return None
    level = round(a / 100)
    return level if abs(a - level * 100) < 1 and 10 <= level <= 660 else None


def _label(leg):
    return f"{leg.get('via') or 'DCT'} {leg['start']['id']}–{leg['end']['id']}" if leg.get('via') not in (None, 'DCT') else f"{leg['start']['id']}–{leg['end']['id']}"


def _track(leg, ads, cells):
    """(route magnétique estimée du tronçon en degrés, marge en degrés) ; None quand aucune variation n'est connue près de lui. `cells` : les variations déjà estimées, par carré de 0,5° (la même mémoire que `check`)."""
    mid = dict(lat=(leg['start']['lat'] + leg['end']['lat']) / 2, lon=(leg['start']['lon'] + leg['end']['lon']) / 2)
    cell = (round(mid['lat'] * 2), round(mid['lon'] * 2))      # la variation change de moins d'un degré sur 100 NM : une estimation par carré de 0,5° (au centre du carré), et non un parcours de l'index entier par tronçon
    if cell not in cells:
        cells[cell] = variation(dict(lat=cell[0] / 2, lon=cell[1] / 2), ads)
    var = cells[cell]
    return None if var is None else ((geo.bearing(leg['start'], leg['end']) - var[0]) % 360, var[1])


def caps(legs, ads, table, cruise_ft):
    """SOG-0530 lot C : pour chaque tronçon, l'altitude (ft) à laquelle le palier au PLAFOND de sa voie doit se faire pour suivre la règle semi-circulaire, ou None (rien à changer). Le profil adapté ramène en silence au plafond d'une voie un tronçon dont le plafond est sous le niveau déposé : si ce plafond (FL245) n'est pas un niveau du tableau de la France pour la route du tronçon, le palier prend le PLUS HAUT niveau du tableau qui est au plus au plafond (FL230). Seulement : un tronçon de France (tableau lu), de croisière possible (ni SID ni STAR), dont le plafond est SOUS le niveau déposé (le niveau déposé lui-même n'est jamais changé : c'est le choix de l'utilisateur, l'avertissement le dit) ; une route trop près d'une coupure (marge) ou sans variation : None ; le niveau retenu doit rester dans la bande de la voie (au moins son plancher) et dans la même table que le plafond (au-dessous / au-dessus du FL195)."""
    out = [None] * len(legs)
    if table is None and not any(l.get('published_series') for l in legs):
        return out
    zones = _zones(legs)
    cells = {}
    for i, leg in enumerate(legs):
        if leg.get('published_series'):
            out[i] = airway_permissions.cap(leg, cruise_ft)
            continue
        if table is None:
            continue
        high, low = leg.get('upper'), leg.get('lower')
        if (zones[i] != 'fr' or leg.get('kind') in CRUISE_SKIP or leg.get('data_gap') or leg.get('node_constraints') or not isinstance(leg.get('start'), dict) or not isinstance(leg.get('end'), dict)
                or not all(_number(leg[k].get(c), 180) for k in ('start', 'end') for c in ('lat', 'lon')) or not _number(high, 1000000) or not _number(low if low is not None else 0, 1000000) or high >= cruise_ft):
            continue
        level = int(high // 100)      # le niveau de vol entier au plus égal au plafond
        if not 10 <= level <= 660 or level == 195:
            continue
        found = _track(leg, ads, cells)
        if found is None:
            continue
        track, margin = found
        upper = level > 195
        limits = (90, 270) if upper else (0, 180)
        if min(abs((track - x + 180) % 360 - 180) for x in limits) < margin:
            continue
        half = (0 if 90 <= track < 270 else 1) if upper else (0 if track < 180 else 1)
        listed = (table['upper'] if upper else table['lower'])[half]
        if upper and level > max(max(x) for x in table['upper']):
            continue
        if level in listed:
            continue
        better = max((x for x in listed if x <= level), default=None)
        if better is not None and better * 100 >= (low or 0) and better * 100 < high:
            out[i] = better * 100
    return out


def fitter(legs, ads, table):
    """SOG-0517 (2) : `fit(i, level)` dit si `level` (FL entier) suit la règle semi-circulaire sur le tronçon `i` de `legs` : False SEULEMENT quand le tronçon est en France, que sa route magnétique est décidée (hors marge d'une coupure) et que le niveau n'est pas dans la liste du tableau ; True dans tous les autres cas (pas de tableau, autre État, route proche d'une coupure, niveau 195) : le doute ne refuse jamais un niveau. Sert à choisir, entre deux niveaux possibles, celui que le contrôle de `check` ne signalera pas."""
    zones = _zones(legs)
    cells = {}

    def fit(i, level):
        leg = legs[i]
        if leg.get('published_series'):
            return airway_permissions.series_ok(leg, level * 100) is not False
        if (table is None or zones[i] != 'fr' or leg.get('kind') in CRUISE_SKIP or leg.get('data_gap') or level == 195 or not 10 <= level <= 660 or not isinstance(leg.get('start'), dict) or not isinstance(leg.get('end'), dict)
                or not all(_number(leg[k].get(c), 180) for k in ('start', 'end') for c in ('lat', 'lon'))):
            return True
        found = _track(leg, ads, cells)
        if found is None:
            return True
        track, margin = found
        upper = level > 195
        limits = (90, 270) if upper else (0, 180)
        if min(abs((track - x + 180) % 360 - 180) for x in limits) < margin:
            return True
        half = (0 if 90 <= track < 270 else 1) if upper else (0 if track < 180 else 1)
        if upper and level > max(max(x) for x in table['upper']):
            return True
        return level in (table['upper'] if upper else table['lower'])[half]
    return fit


PARITY_WHY = ('near-cut', 'hemisphere-change', 'no-table', 'unknown-airport', 'no-variation')


def parity(dep, arr, fl, ads, table):
    """SOG-0908 b : la série de niveaux (« parité ») du TRACÉ DIRECT `dep` → `arr`, sans route ni graphe : { parity: 'odd' | 'even' | 'undecided', track_mag, margin, cut, zone, why }. 'odd' : la série des routes magnétiques
    000°–179° sous le FL195 (10, 30 … 190) ou 090°–269° au-dessus (la première série du tableau) ; 'even' : l'autre. `undecided` et sa raison `why` : 'near-cut' (le cap, au départ ou à l'arrivée, à moins de la marge d'une coupure),
    'hemisphere-change' (le cap initial et le cap final ne sont pas de la même série), 'no-table' (pas de tableau, ni de terrain en France, ou le FL195 : la règle ne dit rien), 'unknown-airport' (un terrain absent de l'index
    ou sans position), 'no-variation' (aucune variation magnétique connue près du milieu). Le cap magnétique est le cap vrai moins la variation estimée au milieu (la même estimation que `check`). `dep`, `arr` : codes OACI ;
    `ads` : l'index de la base (non fiable : des nombres finis, bornés) ; `fl` : entier de 10 à 660."""
    out = dict(parity='undecided', track_mag=None, margin=None, cut=None, zone=None, why=None)
    ends = []
    for code in (dep, arr):
        ad = ads.get(code) if isinstance(ads, dict) else None
        if not isinstance(ad, dict) or not _number(ad.get('lat'), 90) or not _number(ad.get('lon'), 180):
            out['why'] = 'unknown-airport'
            return out
        ends.append(dict(lat=float(ad['lat']), lon=float(ad['lon'])))
    france = any(isinstance(c, str) and c.upper().startswith('LF') for c in (dep, arr))
    if table is None or not france or fl == 195 or isinstance(fl, bool) or not isinstance(fl, int) or not 10 <= fl <= 660:
        out['why'] = 'no-table'
        return out
    out['zone'] = 'LF'
    upper = fl > 195
    out['cut'] = '090/270' if upper else '000/180'
    if upper and fl > max(max(x) for x in table['upper']):
        out['why'] = 'no-table'
        return out
    if geo.nm(ends[0], ends[1]) < 1:
        out['why'] = 'near-cut'
        return out
    mid = dict(lat=(ends[0]['lat'] + ends[1]['lat']) / 2, lon=(ends[0]['lon'] + ends[1]['lon']) / 2)
    found = variation(mid, ads)
    if found is None:
        out['why'] = 'no-variation'
        return out
    var, margin = found
    first = (geo.bearing(ends[0], ends[1]) - var) % 360
    last = (geo.bearing(ends[1], ends[0]) + 180 - var) % 360
    out['track_mag'], out['margin'] = round(first, 1), round(margin, 1)
    limits = (90, 270) if upper else (0, 180)
    if any(min(abs((t - x + 180) % 360 - 180) for x in limits) < margin for t in (first, last)):
        out['why'] = 'near-cut'
        return out
    half = lambda t: (0 if 90 <= t < 270 else 1) if upper else (0 if t < 180 else 1)
    if half(first) != half(last):
        out['why'] = 'hemisphere-change'
        return out
    out['parity'] = 'odd' if half(first) == 0 else 'even'
    return out


def check(legs, ads, table):
    """Les avertissements, les non-vérifiables et les notes du contrôle du niveau de croisière de la route `legs` : trois listes de { code, values, text } et les chiffres { cycle, checked } ; voir l'en-tête du module pour les codes et leurs valeurs."""
    zones = _zones(legs)
    runs = []      # (clé, premier tronçon, dernier tronçon, nombre de tronçons, valeurs)
    foreign = {}      # zone → nombre de tronçons de croisière d'un État sans tableau
    unlocated = 0
    checked = 0      # les tronçons de croisière de France jugés (conformes ou non)
    cells = {}      # les variations déjà estimées, par carré de 0,5°
    missing = 0      # les tronçons d'un État dont le tableau est connu mais n'a pas pu être lu
    for i, leg in enumerate(legs):
        level = _cruise_level(leg)
        if level is None or not isinstance(leg.get('start'), dict) or not isinstance(leg.get('end'), dict) or not all(_number(leg[k].get(c), 180) for k in ('start', 'end') for c in ('lat', 'lon')):
            continue
        zone = zones[i]
        if zone != 'fr':
            if zone:
                foreign[zone] = foreign.get(zone, 0) + 1
            else:
                unlocated += 1
            continue
        if table is None:
            missing += 1      # l'État est connu, mais son tableau n'est pas lu
            continue
        if level == 195:
            continue      # ni dans « en dessous du FL195 » ni dans « 195 < FL < 660 » : pas dans le tableau
        found = _track(leg, ads, cells)
        if found is None:
            runs.append((('unknown', level), i, i, 1, {}))
            continue
        track, margin = found
        upper = level > 195
        limits = (90, 270) if upper else (0, 180)
        gap = min(abs((track - x + 180) % 360 - 180) for x in limits)
        if gap < margin:
            runs.append((('near', level, upper), i, i, 1, dict(track_deg=round(track), margin_deg=round(margin, 1), limit_deg=min(limits, key=lambda x: abs((track - x + 180) % 360 - 180)))))
            continue
        half = (0 if 90 <= track < 270 else 1) if upper else (0 if track < 180 else 1)
        listed = (table['upper'] if upper else table['lower'])[half]
        if upper and level > max(max(x) for x in table['upper']):
            continue      # au-dessus de ce que le tableau écrit : il finit par « etc. », rien n'est prolongé
        names = ('090-269', '270-089') if upper else ('000-179', '180-359')
        checked += 1
        if level in listed:
            continue
        lo = max((x for x in listed if x < level), default=None)
        hi = min((x for x in listed if x > level), default=None)
        runs.append((('warn', level, upper, half), i, i, 1, dict(fl=level, track_deg=round(track), range=names[half], expected='odd' if (listed[0] // 10) % 2 else 'even', suggested=[x for x in (lo, hi) if x is not None])))
    merged = []
    for run in runs:
        if merged and merged[-1][0] == run[0] and merged[-1][2] == run[1] - 1:
            merged[-1] = (run[0], merged[-1][1], run[2], merged[-1][3] + 1, merged[-1][4])
        else:
            merged.append(run)
    warnings, unverifiable, notes = [], [], []
    for key, first, last, count, values in merged:
        a, b = legs[first], legs[last]
        where = dict(from_point=str(a['start']['id'])[:40], to_point=str(b['end']['id'])[:40], legs=count)
        level = key[1]
        if key[0] == 'warn':
            v = dict(where, fl=level, regime='IFR', state='fr', source='ENR 1.7.5', cycle=table['cycle'], **{k: values[k] for k in ('track_deg', 'range', 'expected', 'suggested')})
            sug = ' ou '.join(f'FL{x:03d}' for x in values['suggested'])
            text = f"{_label(a)} : FL{level:03d} sur une route magnétique de {values['track_deg']:03d}° ({values['range']}, IFR) : un niveau {'impair' if values['expected'] == 'odd' else 'pair'} est attendu" + (f' ({sug})' if sug else '') + ' (AIP de France, ENR 1.7.5). Avertissement : la route reste valide.'
            warnings.append(dict(code='level_semicircular', values=v, text=text[:300]))
        elif key[0] == 'near':
            v = dict(where, fl=level, **values)
            text = f"{_label(a)} : route magnétique estimée à {values['track_deg']:03d}° à ±{values['margin_deg']:g}° près, trop près de la limite de {values['limit_deg']:03d}° pour dire si FL{level:03d} suit la règle des niveaux (variation magnétique estimée, non vérifiable)."
            unverifiable.append(dict(code='level_rule_near_limit', values=v, text=text[:300]))
        else:
            unverifiable.append(dict(code='level_rule_no_variation', values=dict(where, fl=level), text=f"{_label(a)} : aucune variation magnétique connue à proximité : la règle des niveaux n'est pas vérifiée pour FL{level:03d}."[:300]))
    warnings, unverifiable = warnings[:MAX_RUNS], unverifiable[:MAX_RUNS]
    if missing:
        notes.append(dict(code='level_rule_no_table', values=dict(zones=['fr'], legs=missing, unlocated=0, table_missing=True), text="Règle des niveaux de croisière non vérifiée : le tableau de la France n'est pas lu (la mise à jour des données le range une fois par cycle)."[:300]))
    if foreign or unlocated:
        zones_named = sorted(foreign)[:10]
        text = 'Règle des niveaux de croisière non vérifiée : ' + (f"aucun tableau pour {', '.join(z.upper() for z in zones_named)}" if zones_named else '') + (' ; ' if zones_named and unlocated else '') + (f"{unlocated} tronçon(s) dont l'État n'est pas connu" if unlocated else '') + ' (seul le tableau de la France est lu).'
        notes.append(dict(code='level_rule_no_table', values=dict(zones=zones_named, legs=sum(foreign.values()), unlocated=unlocated), text=text[:300]))
    return warnings, unverifiable, notes[:MAX_RUNS], dict(cycle=table['cycle'] if table else None, checked=checked, zones=sorted(foreign)[:10], unlocated=unlocated, legs=sum(foreign.values()), table_missing=bool(missing))
