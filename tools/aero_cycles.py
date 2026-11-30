"""Cycles AIRAC des sources datées du dossier SIA (V3, 1er nov. 2026) : quel cycle le poste détient pour chaque source qui en a un.

Une source cyclée porte la date de son cycle dans le nom de ses fichiers : le SIA (France : AIXM4.5_all_FR_OM_AAAA-MM-JJ.xml,
XML_SIA_AAAA-MM-JJ.xml, sia-airspaces-AAAA-MM-JJ.xml), NATS (Royaume-Uni : zones/gb/EG_…_AAAAMMJJ.xml). ENAIRE (Espagne : aixm5/LE_Amdt_…_AIP_DS_FULL_(Airspace|EnRoute).xml)
ne date pas son cycle dans le nom : « A_2026_10 » est le 10e amendement AIRAC d'ENAIRE de 2026, pas le cycle 2610 (le jeu valable dès le 29 oct. 2026, cycle 2611, porte « A_2026_10 » :
SOG-0025, 5 nov. 2026) ; le cycle d'un jeu ENAIRE est celui de la plus récente date de début de validité (gml:validTime › gml:beginPosition, jusqu'à aujourd'hui) que le fichier porte.
Les autres sources (openAIP, GeoNames, relief, UK Mil, NAV CANADA, NAT, X-Plane, MORA…) n'ont pas de cycle AIRAC : jamais « dépassées ».
Le cycle d'une zone est celui de SA source cyclée (fr : sia, gb : nats, es : enaire) ; une zone sans source cyclée n'a pas de cycle.

Utilisé par tools/regen/base_sources.py (base/fetch) et tools/regen/base.py (base/build). Bibliothèque standard seulement.
"""
import datetime
import os
import re

REF = datetime.date(2024, 1, 25)  # AIRAC 2401
CYCLED = {'sia': 'fr', 'nats': 'gb', 'enaire': 'es', 'airnav': 'ie', 'lfv': 'se', 'navpt': 'pt', 'avians': 'is'}  # source cyclée → sa zone (modules : shared/aero_zones.js, catalogue.js)
from aip import sources as _profiles  # noqa: E402

PROFILES = _profiles.load()      # SOG-0741 (0b): the sources with a profile (frame/aerodb/sources/<id>.json) are DERIVED, not written here; a new State adds a profile and no line of this file
RULES = {_sid: _profiles.rule_of(_p) for _sid, _p in PROFILES.items()}      # the rule of the dated file of each (aip/sets.py)
CYCLED.update({_sid: _p['zone'] for _sid, _p in PROFILES.items()})      # source cyclée → sa zone
ZONE_SOURCE = {z: s for s, z in CYCLED.items()}
_SIA = re.compile(r'^(?:AIXM4\.5_all_FR_OM_|XML_SIA_|sia-airspaces-)(\d{4})-(\d{2})-(\d{2})\.xml$', re.I)
_NATS = re.compile(r'^zones/gb/EG_AIP_DS_[A-Za-z0-9_]*?(\d{4})(\d{2})(\d{2})\.xml$')     # l'AIP seul date le cycle (SOG-0077) : un jeu de zones de drones ou d'obstacles daté d'un cycle PLUS TARD (EG_UAS_…_20261126) ne dit rien de l'AIP
_AIRNAV = re.compile(r'^zones/ie/airnav_ie_enr_(\d{4})(\d{2})(\d{2})\.geojson$')       # la date de l'édition de l'eAIP d'Irlande (tools/airnav_eaip.py)
_NAVPT = re.compile(r'^zones/pt/navpt_pt_enr_(\d{4})(\d{2})(\d{2})\.geojson$')       # la date de l'édition de l'eAIP du Portugal (tools/eaip_annexe15.py, profil pt)
_AVIANS = re.compile(r'^zones/is/avians_is_enr_(\d{4})(\d{2})(\d{2})\.geojson$')       # la date de l'édition de l'eAIP d'Islande (tools/eaip_annexe15.py, profil is ; SOG-0240)
_LFV = re.compile(r'^zones/se/lfv_se_enr_(\d{4})(\d{2})(\d{2})\.geojson$')            # la date de l'édition de l'eAIP de Suède (tools/lfv_eaip.py)
_ENAIRE = re.compile(r'^aixm5/LE_[A-Za-z0-9_]*_AIP_DS_FULL_(?:Airspace|EnRoute)\.xml$')
_VALID = re.compile(rb'<gml:validTime>\s*<gml:TimePeriod[^>]*>\s*<gml:beginPosition>(\d{4})-(\d{2})-(\d{2})')
ENAIRE_MAX = 64 * 1024 * 1024  # un jeu ENAIRE fait une dizaine de Mo : au-delà, il n'est pas lu pour son cycle


def airac_start(d=None):
    """Début (AAAA-MM-JJ) du cycle AIRAC qui contient le jour d (aujourd'hui sans d) : calendrier de 28 jours depuis AIRAC 2401."""
    d = d or datetime.date.today()
    return (REF + datetime.timedelta(days=28 * ((d - REF).days // 28))).isoformat()


def enaire_cycle(path, today=None):
    """Le cycle d'un jeu AIXM 5.1 d'ENAIRE : le début du cycle AIRAC qui contient la plus récente date de début de validité (gml:validTime › gml:beginPosition) du fichier, sans dépasser
    aujourd'hui ; None si le fichier est illisible, trop gros ou sans date. Le fichier est celui d'un poste : jamais exécuté, lu en octets, borné."""
    today = today or datetime.date.today()
    try:
        if os.path.getsize(path) > ENAIRE_MAX:
            return None
        with open(path, 'rb') as f:
            raw = f.read()
    except OSError:
        return None
    best = None
    for m in _VALID.finditer(raw):
        try:
            d = datetime.date(*map(int, m.groups()))
        except ValueError:
            continue
        if d <= today and (best is None or d > best):
            best = d
    return airac_start(best) if best else None


def cycled(rel, root=None, today=None):
    """(source, cycle) d'un fichier de data/sia/ (chemin relatif avec « / ») qui porte la date de son cycle ; None sinon. root : le dossier data/sia/, pour lire le cycle d'un jeu ENAIRE
    dans le fichier."""
    rel = str(rel).replace('\\', '/')
    try:
        m = _SIA.match(rel)
        if m:
            return 'sia', airac_start(datetime.date(*map(int, m.groups())))
        m = _NATS.match(rel)
        if m:
            return 'nats', airac_start(datetime.date(*map(int, m.groups())))
        m = _AIRNAV.match(rel)
        if m:
            return 'airnav', airac_start(datetime.date(*map(int, m.groups())))
        m = _NAVPT.match(rel)
        if m:
            return 'navpt', airac_start(datetime.date(*map(int, m.groups())))
        m = _AVIANS.match(rel)
        if m:
            return 'avians', airac_start(datetime.date(*map(int, m.groups())))
        for sid, rule in RULES.items():      # the sources with a profile: the name, the dates and the cycle come from the template of the profile (aip/sets.py)
            cycle = rule.cycle_of(rel)
            if cycle:
                return sid, cycle
        m = _LFV.match(rel)
        if m:
            return 'lfv', airac_start(datetime.date(*map(int, m.groups())))
        if root and _ENAIRE.match(rel):
            c = enaire_cycle(os.path.join(root, *rel.split('/')), today)
            return ('enaire', c) if c else None
    except ValueError:  # une date impossible dans un nom : pas de cycle
        return None
    return None


def profile_selected(sid, rels, today=None):
    """SOG-0541, SOG-0741 : le SEUL fichier de la source `sid` (une source à profil) que la construction lit : le jeu EN VIGUEUR à `today` (le plus récent dont la date d'effet n'est pas après aujourd'hui) ; un jeu publié à l'avance dort dans le dossier jusqu'à sa date ; None sans jeu. La règle vient du gabarit du profil (aip/sets.py)."""
    return RULES[sid].selected(rels, today) if sid in RULES else None


def profile_filter(rels, today=None):
    """Les chemins `rels` sans les fichiers des sources à profil que la construction ne lit pas (voir profile_selected) ; l'ordre est gardé."""
    rels = list(rels)
    for rule in RULES.values():
        rels = rule.filter(rels, today)
    return rels


def aimbe_selected(rels, today=None):
    """Le fichier de la Belgique que la construction lit (SOG-0541) : `profile_selected('aimbe', …)`, gardé sous son nom pour ses cas."""
    return profile_selected('aimbe', rels, today)

def pdf_enr_selected(rels, today=None, source='aimbe'):
    """Le jeu EN VIGUEUR d'une source PDF à profil (Belgique, Danemark, Italie, Suisse) : `profile_selected`, gardé sous son nom pour ses appelants et ses cas ; jamais deux éditions mêlées."""
    return profile_selected(source, rels, today)


def aimbe_filter(rels, today=None):
    """Les chemins `rels` sans les fichiers des sources PDF à profil que la construction ne lit pas : `profile_filter`, gardé sous son nom pour ses cas."""
    return profile_filter(rels, today)


_NATS_SET = re.compile(r'^(zones/gb/EG_[A-Za-z0-9_]*?_)(\d{4})(\d{2})(\d{2})\.xml$')      # SOG-0740 : un jeu de données de NATS (AIP, obstacles, zones de drones) : son préfixe, puis la date de son cycle


def nats_filter(rels):
    """SOG-0740 : les chemins `rels` sans les fichiers de NATS (zones/gb/EG_…_AAAAMMJJ.xml) que la construction ne lit pas. Chaque jeu (AIP, obstacles, zones de drones : même préfixe, dates différentes) y a le fichier du cycle que la construction bâtit : celui de l'AIP le plus récent, comme le dit `report` ; dans chaque jeu, le plus récent dont le cycle n'est pas après celui-là (sans AIP : le plus récent). Chaque fichier est un jeu COMPLET : les lire tous écrivait chaque tronçon de voie
    (3 651 tronçons pour 1 217 en trois fichiers) et chaque obstacle plusieurs fois. Les anciens fichiers restent où ils sont, ils ne sont pas lus ; l'ordre est gardé."""
    rels = list(rels)
    sets, aip = {}, []
    for rel in rels:
        rel = str(rel).replace(chr(92), '/')
        m = _NATS_SET.match(rel)
        if not m:
            continue
        try:
            day = datetime.date(*map(int, m.groups()[1:]))
        except ValueError:
            continue
        sets.setdefault(m.group(1), []).append((day, rel))
        if _NATS.match(rel):
            aip.append(airac_start(day))
    limit = max(aip) if aip else None
    keep = set()
    for files in sets.values():
        ok = [f for f in files if limit is None or airac_start(f[0]) <= limit]
        if ok:
            keep.add(max(ok)[1])
    return [r for r in rels if not _NATS_SET.match(str(r).replace(chr(92), '/')) or str(r).replace(chr(92), '/') in keep]


_EDITIONS = (_AIRNAV, _NAVPT, _AVIANS, _LFV)      # les sources d'ÉDITIONS d'un État : un fichier par édition, daté dans son nom (SOG-0755)


def latest_filter(rels):
    """SOG-0755 : les chemins `rels` sans les anciennes éditions des sources d'un État dont le nom porte la date de leur édition (Irlande, Portugal, Islande, Suède : zones/<zone>/<source>_<zone>_enr_AAAAMMJJ.geojson). Chaque fichier est une édition COMPLÈTE : en lire deux écrit chaque tronçon deux fois (la Suède : 923 tronçons pour 468, avec les éditions du 29 octobre et du 26 novembre) ; la construction lit la plus récente de chaque source et de chaque zone, les anciens fichiers restent où ils sont (rien n'est lu qui ne soit lu, rien n'est purgé) ;
    ce qui n'est pas de cette forme (NATS : nats_filter ; la Belgique : aimbe_filter ; le SIA, un fichier dont la date est mal formée) est laissé tel quel ; l'ordre est gardé."""
    rels = list(rels)
    best = {}
    for rel in rels:
        rel = str(rel).replace(chr(92), '/')
        for pattern in _EDITIONS:
            m = pattern.match(rel)
            if m:
                try:
                    day = datetime.date(*map(int, m.groups()))
                except ValueError:
                    break
                if pattern not in best or day > best[pattern][0]:
                    best[pattern] = (day, rel)
                break
    keep = {rel for _, rel in best.values()}
    return [r for r in rels if not any(p.match(str(r).replace(chr(92), '/')) for p in _EDITIONS) or str(r).replace(chr(92), '/') in keep]


def report(rels, today=None, root=None):
    """{ source cyclée: { cycle (le plus récent de ses fichiers présents, None sans fichier), current, stale } } pour un ensemble de
    chemins relatifs de data/sia/ (root : ce dossier, pour lire le cycle des jeux ENAIRE) ; stale : un cycle connu plus ancien que le cycle en vigueur."""
    current = airac_start(today)
    best = dict.fromkeys(CYCLED)
    for rel in profile_filter(rels, today):      # SOG-0541, SOG-0741 : une source à profil ne compte que le jeu que la construction lit
        hit = cycled(rel, root, today)
        if hit and (best[hit[0]] is None or hit[1] > best[hit[0]]):
            best[hit[0]] = hit[1]
    for s in EDITION_SOURCES:
        if best.get(s) and best[s] < current:
            best[s] = current      # une édition d'État en vigueur n'est pas un cycle passé : rien de plus récent n'est connu ici
    return {s: {'cycle': c, 'current': current, 'stale': bool(c and c < current)} for s, c in best.items()}


EDITION_SOURCES = ('navpt',)      # les sources publiées par ÉDITIONS, pas à chaque AIRAC (NAV Portugal : « valid from 01 OCT 2026 » reste en vigueur jusqu'à l'édition suivante) : l'édition détenue, déjà en vigueur, vaut le cycle en vigueur (SOG-0260)
PERSONAL_CYCLED = ('nats', 'enaire', 'airnav', 'lfv', 'navpt', 'avians')    # les sources datées sous licence d'usage personnel : lues seulement si la case « personnel » les déclare (shared/aero_zones.js, personal: 'licence' ; base/build, argument personal)


EDITION_SOURCES = (*EDITION_SOURCES, *(i for i, p in PROFILES.items() if p['cadence'] == 'editions'))      # SOG-0741 : ce que dit un profil
PERSONAL_CYCLED = (*PERSONAL_CYCLED, *(i for i, p in PROFILES.items() if p['licence'] == 'personal'))


# All registered licensed cycle sources plus X-Plane; the former fixed ten is now too small.
MAX_PERSONAL = max(10, len(PERSONAL_CYCLED) + 1)


def used_sources(sources, personal=()):
    """Les sources datées (report) dont la construction a LU les fichiers : le SIA toujours, une source sous licence d'usage personnel seulement si `personal` la déclare. Une zone construite sans elle n'a pas son cycle
    (SOG-0077 : gb construite sans NATS portait le cycle d'un fichier NATS qu'elle n'avait pas lu, et masquait la base d'avant, qui avait les routes)."""
    return {s: v for s, v in sources.items() if s not in PERSONAL_CYCLED or s in set(personal or ())}


def zone_cycle(zone, sources):
    """Le cycle d'une zone : celui de sa source cyclée (report), None si elle n'en a pas ou si aucun fichier ne le dit."""
    s = ZONE_SOURCE.get(zone)
    return sources.get(s, {}).get('cycle') if s else None


# ---------------------------------------------------------------------------------------------------------- où sont les XML bruts du SIA (DATA_MAP § 4, lot C2)
SIA_RAW = re.compile(r'^(?:AIXM4\.5_all_FR_OM_|XML_SIA_|sia-airspaces-)(\d{4}-\d{2}-\d{2})\.xml\Z', re.I | re.A)   # les XML bruts du SIA (la racine de data/sia/ avant le déplacement)
LOCAL_SOURCES = 'local/sources'                                                                              # data/local/sources/<source>/<cycle>/ : l'emplacement des sources brutes datées (DATA_MAP § 4)


def sia_raw_dir(data):
    """data/local/sources/sia/ : un dossier par cycle (AAAA-MM-JJ), les XML bruts du SIA dedans."""
    return os.path.join(data, *LOCAL_SOURCES.split('/'), 'sia')


def moved_sources(data):
    """Les XML bruts du SIA de l'emplacement nouveau : { nom: (cycle, chemin absolu) }, le dossier de cycle le plus récent l'emporte pour un même nom. Ni lien, ni nom hors de la règle des
    XML du SIA, ni dossier de cycle qui n'est pas une date."""
    out = {}
    try:
        cycles = sorted(e.name for e in os.scandir(sia_raw_dir(data)) if e.is_dir(follow_symlinks=False) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', e.name))
    except OSError:
        return out
    for cy in cycles:
        try:
            with os.scandir(os.path.join(sia_raw_dir(data), cy)) as it:
                for e in it:
                    if SIA_RAW.match(e.name) and not e.is_symlink() and e.is_file(follow_symlinks=False):
                        out[e.name] = (cy, e.path)
        except OSError:
            continue
    return out
