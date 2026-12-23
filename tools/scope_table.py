"""Le PÉRIMÈTRE DES CARTES par État : une table GÉNÉRÉE, rejouable, jamais tenue à la main (SOG-0754, 30 nov. 2026).

Une ligne par État (par zone de la base) ; pour chaque sorte — voies, SID, STAR, approches, cartes à vue, sol — l'un de quatre états, un nombre, la source, et le
« geste attendu de l'utilisateur ». Elle part de ce qui existe, rien n'est copié ni écrit à la main : le REGISTRE des lecteurs de procédures (tools/proc_readers.py), les
sources déclarées de chaque zone (tools/regen/base_sources.py : sources_of, SOURCE_FACTS, SOURCES, HANDS), les fichiers de la base du poste (data/sia/base/<zone>/<cycle>/airways.json,
le manifeste data/sia/base/index.json), les index des procédures du poste (data/proc/<cycle>/index.json, data/proc/manual/index.json, data/proc/ground/index.json), les cartes à vue du SIA
(data/sia/vfr/) et le réseau de repli X-Plane (data/local/xplane/). Rien n'est lu sur le réseau ; aucun fichier n'est écrit sauf celui que `--out` nomme ; la table ne porte que des
nombres, des codes de zone et des codes OACI de terrains (publics) : ni chemin, ni nom de fichier, ni contenu d'un fichier déposé.

Les QUATRE ÉTATS d'une sorte (jamais deviné : chacun se lit dans les fichiers) :
  · `read`        : lue sur ce poste (voies : au moins MIN_OFFICIAL tronçons au dernier cycle non vide ; procédures, cartes à vue, sol : au moins un terrain de l'État la détient, sans page non lue
                    ni doute signalé ; les nombres disent « combien ») ;
  · `partial`     : lue en partie (voies : de 1 à MIN_OFFICIAL - 1 tronçons ; procédures : un terrain au moins en détient, mais un de l'État porte des pages non lues, un doute ou un indicateur « partiel ») ;
  · `reader-idle` : un lecteur existe pour cet État et rien n'a été lu sur ce poste (voies : une source qui donne des voies est déclarée pour la zone et la base n'en porte pas ; procédures : le registre
                    a un lecteur pour l'État, le poste n'en détient rien) ;
  · `none`        : aucun lecteur (voies : aucune source déclarée ne donne de voies ; procédures : le registre le dit, ou l'État n'y figure pas).
Une colonne « repli » dit, pour les voies, le réseau de repli X-Plane quand le poste en détient un pour la zone (jamais un second réseau : SOG-0748).

Le GESTE attendu de l'utilisateur (liste close) : `none` (rien à faire), `read-procedures` (« Lire les procédures » : le terrain se lit à la demande), `deposit-file` (déposer un fichier à la main),
`rebuild` (reconstruire la zone dans Données : la base du poste est d'un cycle ancien), `tick-personal` (cocher l'usage personnel : la source l'exige).

Usage : python tools/scope_table.py [--data DOSSIER] [--format md|json] [--out FICHIER]. Bibliothèque standard seulement ; la table ne dépend d'aucune donnée de l'utilisateur hors des nombres.
"""
import argparse
import json
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import proc_readers  # noqa: E402
import data_root  # noqa: E402
import safe_json  # noqa: E402
import scope_rows  # noqa: E402
from scope_rows import GESTURES, MIN_OFFICIAL, SORTS, STATES  # noqa: E402,F401  (la dérivation est dans scope_rows : une seule logique)
from regen import base_sources as BS  # noqa: E402
from regen import base_state  # noqa: E402
from regen import slices as SL  # noqa: E402  (what the launcher takes without a gesture: `newer`, 31 Dec 2026)
import aero_cycles  # noqa: E402
import newer_asked as NA  # noqa: E402

MAX_BYTES = 80 * 1024 * 1024
VFR_READER_ZONES = ('fr',)      # le verbe `vfr/build` du lanceur (tools/regen/vfr.py) ne lit que les cartes VAC du SIA : la France (le seul fait écrit à la main ici ; K732 le compare à l'en-tête du verbe)
CYCLE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
ICAO = re.compile(r'^[A-Z0-9]{4}$')
PREFIX = re.compile(r'^[A-Z0-9]{1,4}$')
LABEL = {'airways': 'Voies', 'sid': 'SID', 'star': 'STAR', 'approach': 'Approches', 'vfr': 'Cartes à vue', 'ground': 'Sol', 'airspace': 'Espaces', 'prd': 'Zones P R D'}
SPACE_CAPABLE = {'faaclass': ('airspace',), 'ukmil': ('prd',)}      # une source officielle qui ne donne qu'un des deux types (les autres donnent les deux) ; enr51 annote les P R D, il n'en donne pas
STATE_FR = {'read': 'lu', 'partial': 'lu en partie', 'reader-idle': 'lecteur sans lecture sur ce poste', 'none': 'aucun lecteur'}
GESTURE_FR = {'none': '—', 'read-procedures': 'Lire les procédures', 'deposit-file': 'déposer un fichier', 'rebuild': 'reconstruire la zone', 'tick-personal': 'cocher l’usage personnel'}


LOCAL = threading.local()      # les fichiers qui EXISTENT mais n'ont pas pu être lus (JSON tronqué par une reconstruction en cours, fichier trop gros) : la liste de l'appel de `build` EN COURS, PAR FIL (le verbe part en parallèle : deux appels qui se chevauchent ne se vident jamais l'un l'autre, revue de Sécurisation) ; lue par zone : « lecture impossible », jamais une panne du verbe


def _json(path):
    """Le JSON d'un fichier de données, lu en un passage borné (safe_json) ; None s'il manque ou s'il est illisible (un fichier présent mais illisible est noté dans la liste de l'appel de `build` en cours)."""
    doc, why = safe_json.read(path, MAX_BYTES, encoding='utf-8')
    sink = getattr(LOCAL, 'sink', None)
    if why and sink is not None and os.path.isfile(path) and len(sink) < 5000:
        sink.append(os.path.normpath(path))
    return None if why else doc


def zone_names(root):
    """{ zone : nom français } de frame/aerodb/zones.js (généré par tools/build_aerodb_zones.py) ; {} sans lecture."""
    try:
        with open(os.path.join(root, 'frame', 'aerodb', 'zones.js'), encoding='utf-8') as f:
            text = f.read(8 * 1024 * 1024)
    except OSError:
        return {}
    m = re.search(r'window\.AERODB_ZONES\s*=\s*(\{.*\})\s*;?\s*\Z', text, re.S)
    doc, why = safe_json.loads(m[1]) if m else (None, 'x')
    if why or not isinstance(doc, dict):
        return {}
    return {z: v['n'][0] for z, v in doc.items() if isinstance(v, dict) and isinstance(v.get('n'), list) and v['n'] and isinstance(v['n'][0], str)}


def base_zones(data):
    """{ zone : { cycle (le cycle en vigueur du manifeste), prefixes } } des zones publiées de data/sia/base/ ; à défaut du manifeste, les dossiers."""
    base = os.path.join(data, 'sia', 'base')
    out = {}
    index = _json(os.path.join(base, 'index.json'))
    zones = index.get('zones') if isinstance(index, dict) and isinstance(index.get('zones'), dict) else {}
    for z, e in zones.items():
        if re.fullmatch(r'[a-z]{2,3}', z) and isinstance(e, dict):
            out[z] = {'cycle': e['cycle'] if isinstance(e.get('cycle'), str) and CYCLE.fullmatch(e['cycle']) else None,      # le manifeste est écrit par quiconque écrit data/ : une date, jamais un texte
                      'prefixes': [p for p in (e['prefixes'] if isinstance(e.get('prefixes'), list) else []) if isinstance(p, str) and PREFIX.fullmatch(p)]}
    try:
        for z in sorted(os.listdir(base)):
            if re.fullmatch(r'[a-z]{2,3}', z) and os.path.isdir(os.path.join(base, z)) and z not in out:
                out[z] = {'cycle': None, 'prefixes': []}
    except OSError:
        pass
    return out


def _distinct(items):
    """(tronçons distincts, dont le sens est lu) d'une liste de tronçons : la clé est la voie et ses deux extrémités ; (0, 0) si rien ne se lit."""
    seen = {}
    for w in items:
        try:
            seen.setdefault((w['route'], w['a']['id'], w['b']['id']), w.get('dir') in ('F', 'B', 'FB'))
        except (KeyError, TypeError, AttributeError):
            continue
    return len(seen), sum(1 for v in seen.values() if v)


def airways_of(data, zone):
    """(tronçons DISTINCTS, dont le sens est lu, cycle) du dernier cycle de la zone dont le fichier des voies n'est pas vide ; (0, 0, None) sans fichier. Un tronçon écrit plusieurs fois (une base construite sur trois fichiers d'un même jeu : SOG-0740) n'est compté qu'une fois : sa clé est la voie et ses deux extrémités."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.fullmatch(c) and os.path.isdir(os.path.join(folder, c))), reverse=True)
    except OSError:
        return 0, 0, None
    for c in cycles:
        doc = _json(os.path.join(folder, c, 'airways.json'))
        items = doc.get('data') if isinstance(doc, dict) else None
        if isinstance(items, list) and items:
            n, k = _distinct(items)
            if n:
                return n, k, c
    return 0, 0, None


def force_of(data, zone, inforce):
    """{ present, empty } : le dossier de la zone du cycle en vigueur (ou d'un cycle plus récent) existe ; `empty` : son fichier des voies est LU et sa liste est vide (un fichier absent ou illisible ne prouve rien : `empty` faux)."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.fullmatch(c) and c >= inforce and os.path.isdir(os.path.join(folder, c))), reverse=True)
    except OSError:
        return {'present': False, 'empty': False}
    if not cycles:
        return {'present': False, 'empty': False}
    doc = _json(os.path.join(folder, cycles[0], 'airways.json'))
    items = doc.get('data') if isinstance(doc, dict) else None
    return {'present': True, 'empty': isinstance(items, list) and not items}


def newer_facts(zone, data=None, now=None):
    """Ce que le lanceur prend d'office pour les voies de la zone, SANS réseau (tools/regen/slices.py, la même règle que `_country_todo`) : { auto, left, ead } ; `ead` : une source de voies déclarée a l'EAD parmi ses entrées (le compte du pilote : l'office ne le prend jamais)."""
    ids = BS.sources_of(zone)
    left = SL.left(ids, BS.SOURCES, ['airways']).get('airways')
    ead = any('ead' in ((aero_cycles.PROFILES.get(s['id']) or {}).get('intake') or ()) for s in airway_sources(zone))
    t = NA.active(NA.load(data, now), zone, now) if data is not None else None      # the delay of 24 h of a country whose source has not published the cycle in force (tools/newer_asked.py)
    return {'auto': bool(SL.takeable(ids, BS.SOURCES, ['airways'])) and left is None, 'left': left, 'ead': ead, 'asked': t, 'askedOn': NA.date_of(t) if t else None}


def space_items(data, zone):
    """(les espaces, le cycle) du dernier cycle de la zone dont le fichier des espaces n'est pas vide (une liste déjà lue par base/coverage pour le cycle en vigueur n'est pas relue) ; ([], None) sans fichier."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.fullmatch(c) and os.path.isdir(os.path.join(folder, c))), reverse=True)
    except OSError:
        return [], None
    for c in cycles:
        doc = _json(os.path.join(folder, c, 'airspaces.json'))
        items = doc.get('data') if isinstance(doc, dict) else None
        if isinstance(items, list) and items:
            return items, c
    return [], None


def airspaces_of(data, zone):
    """(nombre d'espaces, cycle) : voir `space_items`."""
    items, cycle = space_items(data, zone)
    return len(items), cycle


def space_declared(zone, kind):
    """Les sources officielles déclarées de la zone qui peuvent donner le type `kind` : [{ id, personal, hand }] (SOG-0782) ; NAV CANADA (zone `ca`) donne des zones P R D sans que le catalogue des sources le dise."""
    out = [{k: s[k] for k in ('id', 'personal', 'hand')} for s in space_sources(zone) if s['rank'] == 'primary' and s['id'] != 'enr51' and kind in SPACE_CAPABLE.get(s['id'], scope_rows.SPACE_TYPES)]
    if zone == 'ca' and kind == 'prd':
        out.append({'id': 'navcan', 'personal': bool(BS.SOURCES.get('navcan', {}).get('personal')), 'hand': BS.HANDS.get('navcan', 'none')})
    return out


def legacy_airways(data, zone):
    """(tronçons, cycle) du plus récent fichier ENTIER ancien de la zone (data/sia/base/<zone>/<cycle>.json, le format d'avant le découpage, que le moteur lit encore quand la zone n'a plus de voies) ; (0, None) sans fichier. Lu seulement pour une zone qui n'a aucune voie dans ses cycles découpés."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        names = sorted((n for n in os.listdir(folder) if re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', n)), reverse=True)[:2]      # au plus les deux plus récents : quiconque écrit data/ ne ralentit pas le verbe en y déposant des fichiers de 80 Mo (revue de Sécurisation)
    except OSError:
        return 0, None
    for n in names:
        doc = _json(os.path.join(folder, n))
        aero = doc.get('aero') if isinstance(doc, dict) else None
        items = aero.get('airways') if isinstance(aero, dict) else None
        if isinstance(items, list) and items:
            count, _ = _distinct(items)
            return count, n[:-5]
    return 0, None


def points_of(data, zone):
    """Vrai si le dernier cycle découpé de la zone a des points (le fichier dépasse l'enveloppe vide : sa TAILLE seule, jamais lu : le compte exact coûterait une seconde de lecture pour toutes les zones) ; faux sans fichier."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.fullmatch(c) and os.path.isdir(os.path.join(folder, c))), reverse=True)
        return bool(cycles) and os.path.getsize(os.path.join(folder, cycles[0], 'points.json')) > 300
    except OSError:
        return False


def old_reader(data, zone, current, parser):
    """Vrai si la base de la zone au cycle en vigueur a été construite par un lecteur (parseur) plus ancien que celui du moment : `parserVersion` lu dans les 512 premiers octets de meta.json (il y est en tête : jamais le fichier entier), contre la version de la page (catalogue.js) ; faux si l'une ou l'autre ne se lit pas."""
    if not current or not parser or not CYCLE.fullmatch(str(current)):
        return False
    try:
        with open(os.path.join(data, 'sia', 'base', zone, current, 'meta.json'), 'rb') as f:
            head = f.read(512).decode('utf-8', 'replace')
    except OSError:
        return False
    m = re.search(r'"parserVersion"\s*:\s*(\d{1,4})', head)
    return bool(m) and int(m[1]) < parser


def present_files(data, zone):
    """{ obstacles, mora, cities } : le fichier du dernier cycle découpé de la zone existe et dépasse l'enveloppe vide (jamais lu : sa taille seule)."""
    folder = os.path.join(data, 'sia', 'base', zone)
    out = {'obstacles': False, 'mora': False, 'cities': False}
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.fullmatch(c) and os.path.isdir(os.path.join(folder, c))), reverse=True)
    except OSError:
        return out
    if cycles:
        for k in out:
            try:
                out[k] = os.path.getsize(os.path.join(folder, cycles[0], k + '.json')) > 300
            except OSError:
                pass
    return out


def space_sources(zone):
    """Les sources déclarées pour la zone qui donnent des espaces (SOURCE_FACTS), primaires ou secondaires : [{ id, personal, hand, rank }]."""
    out = []
    for s in BS.sources_of(zone):
        facts = BS.SOURCE_FACTS.get(s)
        if facts and 'airspace' in facts[2]:
            out.append({'id': s, 'personal': bool(BS.SOURCES.get(s, {}).get('personal')), 'hand': BS.HANDS.get(s, 'none'), 'rank': facts[0]})
    return out


def aeroindex_of(data, zone):
    """Les codes OACI à quatre signes du fichier des terrains du dernier cycle de la zone (aeroindex.json : champs + lignes) ; [] sans fichier."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.fullmatch(c) and os.path.isdir(os.path.join(folder, c))), reverse=True)
    except OSError:
        return []
    for c in cycles:
        doc = _json(os.path.join(folder, c, 'aeroindex.json'))
        d = doc.get('data') if isinstance(doc, dict) else None
        if isinstance(d, dict) and isinstance(d.get('rows'), list) and isinstance(d.get('fields'), list) and 'icao' in d['fields']:
            i = d['fields'].index('icao')
            return [r[i] for r in d['rows'] if isinstance(r, list) and len(r) > i and isinstance(r[i], str) and ICAO.fullmatch(r[i])]
    return []


def owners(data, zones, airports=None):
    """({ OACI : zone }, { zone : préfixe OACI principal }) : un terrain est à la zone dont le fichier des terrains le porte ; s'il est dans plusieurs, à celle dont le préfixe principal (le plus fréquent de ses terrains) est le sien, sinon à la première par ordre alphabétique ; le préfixe principal est celui de tools/route_engine (zone_prefix)."""
    if airports is not None:      # seules les zones dont un préfixe est celui d'un terrain à placer lisent leur fichier des terrains (base/coverage ne doit pas relire les quatre-vingts)
        zones = {z: e for z, e in zones.items() if any(a.startswith(p) for a in airports for p in e['prefixes'])}
    codes = {z: aeroindex_of(data, z) for z in zones}
    main = {}
    for z, icaos in codes.items():
        counts = {}
        for a in icaos:
            counts[a[:2]] = counts.get(a[:2], 0) + 1
        main[z] = sorted(counts.items(), key=lambda x: (-x[1], x[0]))[0][0] if counts else None
    owner = {}
    for z in sorted(codes):
        for a in codes[z]:
            if a not in owner or (main[z] == a[:2] and main[owner[a]] != a[:2]):
                owner[a] = z
    return owner, main


def held_airports(data):
    """{ OACI : { SID, STAR, APP, flags } } des terrains dont le poste détient des procédures : l'index du dernier cycle de data/proc/, puis celui des lectures du poste (data/proc/manual/) qui l'emporte pour un même terrain ; `flags` = pages non lues + doutes + partiels."""
    out = {}
    proc = os.path.join(data, 'proc')
    try:
        cycles = sorted((c for c in os.listdir(proc) if CYCLE.fullmatch(c) and os.path.isdir(os.path.join(proc, c))), reverse=True)
    except OSError:
        cycles = []
    for path in ([os.path.join(proc, cycles[0], 'index.json')] if cycles else []) + [os.path.join(proc, 'manual', 'index.json')]:
        doc = _json(path)
        items = doc.get('aerodromes') if isinstance(doc, dict) else None
        for icao, v in (items.items() if isinstance(items, dict) else ()):
            if ICAO.fullmatch(icao) and isinstance(v, dict):
                n = lambda k: v.get(k) if isinstance(v.get(k), int) and not isinstance(v.get(k), bool) and v.get(k) >= 0 else 0
                out[icao] = {'SID': n('SID'), 'STAR': n('STAR'), 'APP': n('APP'), 'flags': n('pages_unread') + n('doubt') + n('partial')}
    return out


def listed_airports(path, suffix='.json'):
    """Les terrains dont un fichier `<OACI>.json` est dans le dossier ; [] sans dossier."""
    try:
        return sorted(n[:-len(suffix)] for n in os.listdir(path) if n.endswith(suffix) and ICAO.fullmatch(n[:-len(suffix)]))
    except OSError:
        return []


def ground_airports(data):
    """Les terrains dont le poste détient la couche sol (data/proc/ground/index.json, sinon les fichiers du dossier)."""
    doc = _json(os.path.join(data, 'proc', 'ground', 'index.json'))
    items = doc.get('aerodromes') if isinstance(doc, dict) and isinstance(doc.get('aerodromes'), dict) else doc if isinstance(doc, dict) else None
    named = sorted(k for k in items if ICAO.fullmatch(k)) if isinstance(items, dict) else []
    return named or [x for x in listed_airports(os.path.join(data, 'proc', 'ground')) if x != 'index']


def airway_sources(zone):
    """Les sources déclarées pour la zone qui donnent des voies (SOURCE_FACTS), dans l'ordre de la zone : [{ id, personal, hand }]."""
    out = []
    for s in BS.sources_of(zone):
        facts = BS.SOURCE_FACTS.get(s)
        if facts and facts[0] == 'primary' and 'airways' in facts[2]:      # une source secondaire ou locale (X-Plane) est le repli, jamais un lecteur officiel
            out.append({'id': s, 'personal': bool(BS.SOURCES.get(s, {}).get('personal')), 'hand': BS.HANDS.get(s, 'none')})
    return out


def record_sources(data, airports):
    """Les sortes de source (cifp, eaip, ead-basic…) que portent les enregistrements d'au plus trois des terrains détenus (la même lecture que `procSources` de base/coverage) : le mot `kind` de la première procédure de chaque fichier ; jamais le texte d'un fichier, seulement un mot de la forme ^[a-z][a-z0-9-]{1,23}$."""
    out = set()
    proc = os.path.join(data, 'proc')
    try:
        cycles = sorted((c for c in os.listdir(proc) if CYCLE.fullmatch(c) and os.path.isdir(os.path.join(proc, c))), reverse=True)
    except OSError:
        cycles = []
    for icao in sorted(airports)[:3]:
        for folder in ([os.path.join(proc, 'manual')] + [os.path.join(proc, c) for c in cycles[:1]]):
            doc = _json(os.path.join(folder, icao + '.json'))
            procs = doc.get('procedures') if isinstance(doc, dict) else None
            first = procs[0] if isinstance(procs, list) and procs and isinstance(procs[0], dict) else {}
            src = first.get('source') if isinstance(first.get('source'), dict) else {}
            if isinstance(src.get('kind'), str) and re.fullmatch(r'[a-z][a-z0-9-]{1,23}', src['kind']):
                out.add(src['kind'])
                break
    return out


def in_region(root):
    """Les zones de la région de route que le repli X-Plane sert (les zones dont une boîte de frame/aerodb/zones.js coupe `regen.xplane.REGION`) ; l'ensemble vide si l'outil ne se laisse pas lire."""
    try:
        from regen import xplane
        boxes = xplane._boxes(root)
        return {z for z, b in boxes.items() if xplane._in_region(b)}
    except Exception:  # noqa: BLE001
        return set()


def build(data, root=None, readers=None, zones=None, today=None, now=None):
    """La table de `_build`, avec SA liste de fichiers illisibles (locale à l'appel : un appel imbriqué ou parallèle ne touche pas à celle d'un autre)."""
    sink, before = [], getattr(LOCAL, 'sink', None)
    LOCAL.sink = sink
    try:
        return _build(data, root, readers, sink, zones, today, now)
    finally:
        LOCAL.sink = before


def _build(data, root, readers, unreadable, only=None, today=None, now=None):
    """La table : { generated: { zones, sorts }, definitions, states: [{ zone, name, prefixes, cycle, rows: { sorte : { state, held, … gesture } } }] } ; rien n'est écrit. `readers` : le registre (par défaut tools/proc_readers.READERS ; un registre inventé pour un cas)."""
    root = root or os.path.dirname(HERE)
    readers = proc_readers.READERS if readers is None else readers
    zones = base_zones(data)
    names = zone_names(root)
    held = held_airports(data)
    ground = ground_airports(data)
    vfr = listed_airports(os.path.join(data, 'sia', 'vfr'))
    net = None
    try:
        import xplane_net
        net = xplane_net.net_of(data)
    except (ImportError, OSError, ValueError):
        net = None
    fallback_zones = set(net['zones']) if isinstance(net, dict) and isinstance(net.get('zones'), dict) else set()
    # le registre peut nommer une zone que la base ne porte pas (le Danemark, le Canada…) : elle a sa ligne
    for e in readers:
        for z in e.get('zones', ()):
            zones.setdefault(z, {'cycle': None, 'prefixes': list(e.get('prefixes', ()))})
    parser = base_state.parser_version()
    inforce = aero_cycles.airac_start(today)      # le cycle AIRAC du jour : `newer` compare les voies tenues à lui, pas au cycle du manifeste
    owner, main = owners(data, zones, set(held) | set(vfr) | set(ground))
    by_zone = {}
    for icao, v in held.items():
        if icao in owner:
            by_zone.setdefault(owner[icao], {})[icao] = v
    out = []
    region = in_region(root)      # SOG-0738 : les zones de la RÉGION du repli X-Plane (tools/regen/xplane.py)
    for z in sorted(zones):
        if only is not None and z not in only:      # `only` : une liste FERMÉE de zones (le verbe `base/scope` en argument) : les autres n'ont pas leur boucle (0,02 à 0,25 s chacune)
            continue
        e = zones[z]
        wired, _none = scope_rows.wired_readers(z, readers)
        mine = by_zone.get(z, {})
        count, sense, cycle = airways_of(data, z)
        items, spaces_cycle = space_items(data, z)
        spaces = len(items)
        by_type = scope_rows.space_facts(items, z)      # SOG-0782 : les deux types d'espaces, des MÊMES données lues (aucune lecture de plus)
        space_types = {k: {**v, 'cycle': spaces_cycle, 'current': e.get('cycle'), 'declared': space_declared(z, k)} for k, v in by_type.items()}
        legacy = legacy_airways(data, z) if not count else (0, None)
        facts = {'airways': {'held': count, 'sense': sense, 'cycle': cycle, 'current': e.get('cycle'), 'sources': airway_sources(z), 'fallback': z in fallback_zones, 'inforce': inforce, 'force': force_of(data, z, inforce), **newer_facts(z, data, now)},
                 'spaces': {'held': spaces, 'cycle': spaces_cycle, 'current': e.get('cycle'), 'sources': space_sources(z)}, 'points': points_of(data, z),
                 'old_reader': old_reader(data, z, e.get('cycle'), parser), 'space_types': space_types,
                 'legacy': {'held': legacy[0], 'cycle': legacy[1]}, 'region': z in region,
                 'airports': mine, 'readers': wired, 'record_sources': record_sources(data, [a for a, v in mine.items() if v['SID'] or v['STAR'] or v['APP']]),
                 'vfr': {'airports': [a for a in vfr if owner.get(a) == z], 'reader': z in VFR_READER_ZONES, 'sources': ['sia'] if z in VFR_READER_ZONES else []},
                 'ground': {'airports': [a for a in ground if owner.get(a) == z], 'sources': ['aip-ground']}}
        rows = scope_rows.zone_rows(facts)
        folder = os.path.normpath(os.path.join(data, 'sia', 'base', z)) + os.sep
        out.append({'zone': z, 'name': names.get(z), 'prefixes': e['prefixes'], 'cycle': e['cycle'], 'unreadable': any(p.startswith(folder) for p in unreadable), 'rows': rows, 'layers': scope_rows.layers(facts, rows), 'other': scope_rows.other_of(present_files(data, z))})
    return {'generated': {'zones': len(out), 'sorts': list(SORTS)}, 'definitions': {'states': list(STATES), 'gestures': list(GESTURES), 'layers': list(scope_rows.LAYERS), 'layerStates': list(scope_rows.LAYER_STATES), 'causes': list(scope_rows.CAUSES), 'minOfficial': MIN_OFFICIAL}, 'states': out}


def cell(row, sort):
    """Le texte d'une case du tableau Markdown : l'état puis le nombre (tronçons, terrains), le cycle, les terrains « en partie »."""
    s = STATE_FR[row['state']]
    if row['state'] == 'none':
        return s
    if sort == 'airways':
        return f"{s} ({row['held']}{', ' + row['cycle'] if row['cycle'] else ''}{', repli X-Plane' if row['fallback'] else ''})" if row['held'] else s + (', repli X-Plane' if row['fallback'] else '')
    if row['held'] == 0:
        return s
    extra = f", {row['flagged']} à vérifier" if row.get('flagged') else ''
    return f"{s} ({row['held']} terrain{'s' if row['held'] > 1 else ''}{extra})"


def markdown(table):
    """Le tableau Markdown : une ligne par État, une colonne par sorte, puis le geste attendu (celui qui s'applique à la sorte la plus défavorable)."""
    lines = ['# Périmètre des cartes par État', '', 'Table GÉNÉRÉE par `python tools/scope_table.py` (SOG-0754) : rien n’est tenu à la main. Quatre états par sorte : ' + ' ; '.join(f'`{k}` = {v}' for k, v in STATE_FR.items()) + '.', '',
             '| État | ' + ' | '.join(LABEL[s] for s in SORTS) + ' | Source | Geste attendu |', '|---|' + '---|' * (len(SORTS) + 2)]
    for st in table['states']:
        sources = [f"voies : {', '.join(st['rows']['airways']['sources'])}" if st['rows']['airways']['sources'] else '', f"procédures : {', '.join(sorted({x for k in ('sid', 'star', 'approach') for x in st['rows'][k]['sources']}))}" if any(st['rows'][k]['sources'] for k in ('sid', 'star', 'approach')) else '',
                   'repli : X-Plane' if st['rows']['airways']['fallback'] else '']
        gestures = []
        for s in SORTS:
            g = st['rows'][s]['gesture']
            if g != 'none' and GESTURE_FR[g] not in gestures:
                gestures.append(GESTURE_FR[g])
        label = f"{st['name'] or st['zone']} ({st['zone']})"
        lines.append(f'| {label} | ' + ' | '.join(cell(st['rows'][s], s) for s in SORTS) + ' | ' + ('; '.join(x for x in sources if x) or '—') + ' | ' + ('; '.join(gestures) or '—') + ' |')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description='Le périmètre des cartes par État (SOG-0754) : table générée, lecture seule.')
    ap.add_argument('--data', default=data_root.default(os.path.dirname(HERE)), help='dossier des données (lecture seule)')
    ap.add_argument('--format', choices=('md', 'json'), default='md')
    ap.add_argument('--out', default=None, help='le fichier à écrire (par défaut : la sortie standard)')
    a = ap.parse_args(argv)
    table = build(a.data)
    text = markdown(table) if a.format == 'md' else json.dumps(table, ensure_ascii=False, indent=1, sort_keys=True) + '\n'
    if a.out:
        with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    else:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
