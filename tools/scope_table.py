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

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import proc_readers  # noqa: E402
import safe_json  # noqa: E402
from regen import base_sources as BS  # noqa: E402

MIN_OFFICIAL = 20       # le seuil du moteur (engine.XPLANE_MIN_OFFICIAL, regen/xplane.MIN_OFFICIAL) : un État dont la base a moins de tronçons de voie n'a pas de réseau officiel
MAX_BYTES = 80 * 1024 * 1024
SORTS = ('airways', 'sid', 'star', 'approach', 'vfr', 'ground')
STATES = ('read', 'partial', 'reader-idle', 'none')
GESTURES = ('none', 'read-procedures', 'deposit-file', 'rebuild', 'tick-personal')
CYCLE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
ICAO = re.compile(r'^[A-Z0-9]{4}$')
PREFIX = re.compile(r'^[A-Z0-9]{1,4}$')
LABEL = {'airways': 'Voies', 'sid': 'SID', 'star': 'STAR', 'approach': 'Approches', 'vfr': 'Cartes à vue', 'ground': 'Sol'}
STATE_FR = {'read': 'lu', 'partial': 'lu en partie', 'reader-idle': 'lecteur sans lecture sur ce poste', 'none': 'aucun lecteur'}
GESTURE_FR = {'none': '—', 'read-procedures': 'Lire les procédures', 'deposit-file': 'déposer un fichier', 'rebuild': 'reconstruire la zone', 'tick-personal': 'cocher l’usage personnel'}


def _json(path):
    """Le JSON d'un fichier de données, lu en un passage borné (safe_json) ; None s'il manque ou s'il est illisible."""
    doc, why = safe_json.read(path, MAX_BYTES, encoding='utf-8')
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
            out[z] = {'cycle': e['cycle'] if isinstance(e.get('cycle'), str) and CYCLE.match(e['cycle']) else None,      # le manifeste est écrit par quiconque écrit data/ : une date, jamais un texte
                      'prefixes': [p for p in e.get('prefixes') or [] if isinstance(p, str) and PREFIX.match(p)]}
    try:
        for z in sorted(os.listdir(base)):
            if re.fullmatch(r'[a-z]{2,3}', z) and os.path.isdir(os.path.join(base, z)) and z not in out:
                out[z] = {'cycle': None, 'prefixes': []}
    except OSError:
        pass
    return out


def airways_of(data, zone):
    """(nombre de tronçons, cycle) du dernier cycle de la zone dont le fichier des voies n'est pas vide ; (0, None) sans fichier."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.match(c) and os.path.isdir(os.path.join(folder, c))), reverse=True)
    except OSError:
        return 0, None
    for c in cycles:
        doc = _json(os.path.join(folder, c, 'airways.json'))
        items = doc.get('data') if isinstance(doc, dict) else None
        if isinstance(items, list) and items:
            return len(items), c
    return 0, None


def aeroindex_of(data, zone):
    """Les codes OACI à quatre signes du fichier des terrains du dernier cycle de la zone (aeroindex.json : champs + lignes) ; [] sans fichier."""
    folder = os.path.join(data, 'sia', 'base', zone)
    try:
        cycles = sorted((c for c in os.listdir(folder) if CYCLE.match(c) and os.path.isdir(os.path.join(folder, c))), reverse=True)
    except OSError:
        return []
    for c in cycles:
        doc = _json(os.path.join(folder, c, 'aeroindex.json'))
        d = doc.get('data') if isinstance(doc, dict) else None
        if isinstance(d, dict) and isinstance(d.get('rows'), list) and isinstance(d.get('fields'), list) and 'icao' in d['fields']:
            i = d['fields'].index('icao')
            return [r[i] for r in d['rows'] if isinstance(r, list) and len(r) > i and isinstance(r[i], str) and ICAO.match(r[i])]
    return []


def owners(data, zones):
    """({ OACI : zone }, { zone : préfixe OACI principal }) : un terrain est à la zone dont le fichier des terrains le porte ; s'il est dans plusieurs, à celle dont le préfixe principal (le plus fréquent de ses terrains) est le sien, sinon à la première par ordre alphabétique ; le préfixe principal est celui de tools/route_engine (zone_prefix)."""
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
        cycles = sorted((c for c in os.listdir(proc) if CYCLE.match(c) and os.path.isdir(os.path.join(proc, c))), reverse=True)
    except OSError:
        cycles = []
    for path in ([os.path.join(proc, cycles[0], 'index.json')] if cycles else []) + [os.path.join(proc, 'manual', 'index.json')]:
        doc = _json(path)
        items = doc.get('aerodromes') if isinstance(doc, dict) else None
        for icao, v in (items.items() if isinstance(items, dict) else ()):
            if ICAO.match(icao) and isinstance(v, dict):
                n = lambda k: v.get(k) if isinstance(v.get(k), int) and not isinstance(v.get(k), bool) and v.get(k) >= 0 else 0
                out[icao] = {'SID': n('SID'), 'STAR': n('STAR'), 'APP': n('APP'), 'flags': n('pages_unread') + n('doubt') + n('partial')}
    return out


def listed_airports(path, suffix='.json'):
    """Les terrains dont un fichier `<OACI>.json` est dans le dossier ; [] sans dossier."""
    try:
        return sorted(n[:-len(suffix)] for n in os.listdir(path) if n.endswith(suffix) and ICAO.match(n[:-len(suffix)]))
    except OSError:
        return []


def ground_airports(data):
    """Les terrains dont le poste détient la couche sol (data/proc/ground/index.json, sinon les fichiers du dossier)."""
    doc = _json(os.path.join(data, 'proc', 'ground', 'index.json'))
    items = doc.get('aerodromes') if isinstance(doc, dict) and isinstance(doc.get('aerodromes'), dict) else doc if isinstance(doc, dict) else None
    named = sorted(k for k in items if ICAO.match(k)) if isinstance(items, dict) else []
    return named or [x for x in listed_airports(os.path.join(data, 'proc', 'ground')) if x != 'index']


def registry_of(zone, main_prefix, readers=None):
    """(entrées du registre avec un lecteur pour cet État, vrai si le registre dit qu'il n'y en a AUCUN) d'après tools/proc_readers.py : une entrée nomme la zone, ou ne nomme aucune zone et nomme le préfixe principal de l'État."""
    entries = [e for e in (proc_readers.READERS if readers is None else readers) if zone in e.get('zones', ()) or (not e.get('zones') and main_prefix and main_prefix in e.get('prefixes', ()))]
    return [e for e in entries if e.get('reader')], any(not e.get('reader') for e in entries)


def airway_sources(zone):
    """Les sources déclarées pour la zone qui donnent des voies (SOURCE_FACTS), dans l'ordre de la zone : [{ id, personal, hand }]."""
    out = []
    for s in BS.sources_of(zone):
        facts = BS.SOURCE_FACTS.get(s)
        if facts and facts[0] == 'primary' and 'airways' in facts[2]:      # une source secondaire ou locale (X-Plane) est le repli, jamais un lecteur officiel
            out.append({'id': s, 'personal': bool(BS.SOURCES.get(s, {}).get('personal')), 'hand': BS.HANDS.get(s, 'none')})
    return out


def airways_row(data, zone, entry, fallback_zones):
    """La sorte « voies » d'une zone : état, nombre de tronçons, cycle lu, sources, repli, geste."""
    count, cycle = airways_of(data, zone)
    sources = airway_sources(zone)
    if count >= MIN_OFFICIAL:
        state = 'read'
    elif count:
        state = 'partial'
    else:
        state = 'reader-idle' if sources else 'none'
    current = entry.get('cycle')
    if state == 'read' and cycle and current and cycle < current:
        gesture = 'rebuild'
    elif state in ('reader-idle', 'partial') and sources:
        gesture = 'tick-personal' if any(s['personal'] for s in sources) else 'deposit-file' if any(s['hand'] in ('only', 'fallback') for s in sources) else 'rebuild'
    else:
        gesture = 'none'
    return {'state': state, 'held': count, 'cycle': cycle, 'sources': [s['id'] for s in sources], 'fallback': 'xplane' if zone in fallback_zones else '', 'gesture': gesture}


def procedure_row(kind, state_airports, held, readers, no_reader):
    """Une sorte de procédures (SID, STAR ou APP) d'un État : `state_airports` = ses terrains détenus (OACI → compte) ; `readers` = ses lecteurs du registre ; `no_reader` : le registre dit qu'il n'y en a aucun."""
    have = {a: v for a, v in state_airports.items() if v[kind]}
    flagged = sorted(a for a, v in have.items() if v['flags'])
    if have:
        state = 'partial' if flagged else 'read'
    else:
        state = 'reader-idle' if readers else 'none'
    gesture = 'read-procedures' if state in ('partial', 'reader-idle') and readers else 'none'
    return {'state': state, 'held': len(have), 'items': sum(v[kind] for v in have.values()), 'flagged': len(flagged), 'known': len(state_airports),
            'sources': sorted({e['source'].get('id') or e['source'].get('name') for e in readers if isinstance(e.get('source'), dict)}), 'gesture': gesture}


def listed_row(airports, readers, gesture_if_idle, key_sources):
    """Une sorte portée par un fichier par terrain (cartes à vue, sol) : `airports` = ceux de l'État qui en ont ; `readers` : vrai si un lecteur existe pour cet État."""
    state = 'read' if airports else 'reader-idle' if readers else 'none'
    return {'state': state, 'held': len(airports), 'sources': key_sources if state != 'none' else [], 'gesture': gesture_if_idle if state == 'reader-idle' else 'none'}


def build(data, root=None):
    """La table : { generated: { data, zones }, definitions, states: [{ zone, name, prefixes, cycle, rows: { sorte : { state, held, … gesture } } }] } ; rien n'est écrit."""
    root = root or os.path.dirname(HERE)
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
    for e in proc_readers.READERS:
        for z in e.get('zones', ()):
            zones.setdefault(z, {'cycle': None, 'prefixes': list(e.get('prefixes', ()))})
    owner, main = owners(data, zones)
    by_zone = {}
    for icao, v in held.items():
        if icao in owner:
            by_zone.setdefault(owner[icao], {})[icao] = v
    out = []
    for z in sorted(zones):
        e = zones[z]
        readers, no_reader = registry_of(z, main.get(z))
        mine = by_zone.get(z, {})
        rows = {'airways': airways_row(data, z, e, fallback_zones)}
        for key, kind in (('sid', 'SID'), ('star', 'STAR'), ('approach', 'APP')):
            rows[key] = procedure_row(kind, mine, held, readers, no_reader)
        rows['vfr'] = listed_row([a for a in vfr if owner.get(a) == z], z == 'fr', 'rebuild', ['sia'] if z == 'fr' else [])
        rows['ground'] = listed_row([a for a in ground if owner.get(a) == z], any(x['id'] == 'aip-ground' or z in x.get('zones', ()) for x in proc_readers.READERS if x.get('reader')) and z in ('fr', 'gb', 'ie'), 'read-procedures', ['aip-ground'])
        out.append({'zone': z, 'name': names.get(z), 'prefixes': e['prefixes'], 'cycle': e['cycle'], 'rows': rows})
    return {'generated': {'zones': len(out), 'sorts': list(SORTS)}, 'definitions': {'states': list(STATES), 'gestures': list(GESTURES), 'minOfficial': MIN_OFFICIAL}, 'states': out}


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
        sources = [f"voies : {', '.join(st['rows']['airways']['sources'])}" if st['rows']['airways']['sources'] else '', f"procédures : {', '.join(st['rows']['sid']['sources'])}" if st['rows']['sid']['sources'] else '',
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
    ap.add_argument('--data', default=os.environ.get('SOG_DATA', os.path.join(os.path.dirname(HERE), 'data')), help='dossier des données (lecture seule)')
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
