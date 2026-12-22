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
SOURCE_ID = r'[a-z][a-z0-9_]{1,23}'      # the shape of the id of a source: the pattern of the schema of the profiles (frame/aerodb/sources/schema.json), ONE bound for the verbs of the launcher (austrocontrol has 13 letters: the old bound of 12 refused it)
CYCLED = {}  # source cyclée → sa zone, ÉCRITE (aucune : toutes les sources datées ont un profil) ; les autres viennent de leur profil (modules : shared/aero_zones.js, catalogue.js)
from aip import sources as _profiles  # noqa: E402

PROFILES = _profiles.load()      # SOG-0741 (0b): the sources with a profile (frame/aerodb/sources/<id>.json) are DERIVED, not written here; a new State adds a profile and no line of this file
RULES = {_sid: _profiles.rule_of(_p) for _sid, _p in PROFILES.items()}      # the rule of the dated file of each (aip/sets.py)
CYCLED.update({_sid: _p['zone'] for _sid, _p in PROFILES.items()})      # source cyclée → sa zone
ZONE_SOURCE = {}      # the zone → its PRIMARY source: the first of its sources by id, whatever the order the profiles were loaded in (a zone with two sources, K2407)
for _sid, _z in sorted(CYCLED.items()):
    ZONE_SOURCE.setdefault(_z, _sid)
_VALID = re.compile(rb'<gml:validTime>\s*<gml:TimePeriod[^>]*>\s*<gml:beginPosition>(\d{4})-(\d{2})-(\d{2})')
ENAIRE_MAX = 64 * 1024 * 1024  # un jeu ENAIRE fait une dizaine de Mo : au-delà, il n'est pas lu pour son cycle


def airac_start(d=None):
    """Début (AAAA-MM-JJ) du cycle AIRAC qui contient le jour d : calendrier de 28 jours depuis AIRAC 2401. LA fonction du cycle en vigueur (SOG-0863, D13) : d est une date, un « AAAA-MM-JJ », ou rien — AUJOURD'HUI
    EN UTC (un cycle prend effet à 00 h UTC : la date locale d'un poste en avance sur l'UTC aurait changé de cycle avant lui). Aucun autre outil ne refait ce calcul."""
    if d is None:
        d = datetime.datetime.now(datetime.timezone.utc).date()
    elif isinstance(d, str):
        d = datetime.date.fromisoformat(d)
    elif isinstance(d, datetime.datetime):
        d = d.date()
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
        for sid, rule in RULES.items():      # the sources with a profile: the name, the dates and the cycle come from the template of the profile (aip/sets.py)
            cycle = rule.cycle_of(rel)
            if cycle:
                return sid, cycle
        if root:      # the sources whose date is in the CONTENT of the file (a dater of the closed table): ENAIRE
            for sid, rule in RULES.items():
                if PROFILES[sid].get('dater') and rule.matches(rel):
                    c = DATERS[PROFILES[sid]['dater']](os.path.join(root, *rel.split('/')), today)
                    return (sid, c) if c else None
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


def nats_filter(rels, today=None):
    """SOG-0740, SOG-0741 : les chemins `rels` sans les fichiers de NATS (zones/gb/) que la construction ne lit pas : `profile_filter` de la seule source `nats`, gardé sous son nom pour ses cas. Chaque jeu (AIP, obstacles, zones de drones : les RÔLES du profil) y a le fichier du cycle que la construction bâtit : celui de l'AIP le plus récent, comme le dit `report` ; dans chaque autre rôle, le plus récent dont le cycle n'est pas après celui-là (sans AIP : le plus récent). Chaque fichier est un jeu COMPLET : les lire tous écrivait chaque tronçon plusieurs fois. Les anciens fichiers restent où ils sont ; l'ordre est gardé ; ce qui n'est d'aucun rôle (un nom qui n'est pas l'un des trois) est laissé tel quel."""
    return RULES['nats'].filter(rels, today) if 'nats' in RULES else list(rels)


def latest_filter(rels, today=None):
    """SOG-0755, SOG-0741 : les chemins `rels` sans les anciennes éditions des sources d'un État (Irlande, Portugal, Islande, Suède : un fichier par édition, daté dans son nom) — chaque fichier est une édition COMPLÈTE : en lire deux écrit chaque tronçon deux fois (la Suède : 923 tronçons pour 468) ; la construction lit l'édition EN VIGUEUR de chaque source, les anciens fichiers restent où ils sont. Gardé sous son nom pour ses cas : c'est `profile_filter`, la règle vient du gabarit du profil (aip/sets.py) ; ce qui n'est pas d'une source à profil (NATS : nats_filter ; le SIA) est laissé tel quel ; l'ordre est gardé."""
    return profile_filter(rels, today)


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


EDITION_SOURCES = ()      # les sources publiées par ÉDITIONS, pas à chaque AIRAC (NAV Portugal : « valid from 01 OCT 2026 » reste en vigueur jusqu'à l'édition suivante) : l'édition détenue, déjà en vigueur, vaut le cycle en vigueur (SOG-0260) ; ce que dit leur profil (cadence editions)
PERSONAL_CYCLED = ()    # les sources datées sous licence d'usage personnel : lues seulement si la case « personnel » les déclare (shared/aero_zones.js, personal: 'licence' ; base/build, argument personal)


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
def sia_name(name):
    """Is this NAME a raw XML of the SIA (the shape of a file of the profile `sia`, the case ignored: the inheritance), in the root of data/sia/ or in a folder of a cycle."""
    return 'sia' in RULES and RULES['sia'].name_matches(name)


def sia_date(rel):
    """The date AAAA-MM-JJ AS WRITTEN in the name of a file of the SIA at the root of data/sia/ (no date is checked: the list of the dates of the build), or None."""
    shape = RULES['sia'].shape(rel) if 'sia' in RULES else None
    return shape['effective'] if shape else None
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
                    if sia_name(e.name) and not e.is_symlink() and e.is_file(follow_symlinks=False):
                        out[e.name] = (cy, e.path)
        except OSError:
            continue
    return out


DATERS = {'aixm51_validity': enaire_cycle}      # the functions of the closed table of the daters (aip.readers.DATERS lists the names)
