"""Le réseau de repli X-Plane (Navigraph) pour les États SANS réseau officiel : points et voies aériennes lus dans le dossier d'X-Plane de l'utilisateur (SOG-0474 suite ; Q-0108 : « les deux »).

RÉGIME (décidé par l'utilisateur, Q-0108 ; cadre de Sécurisation) : usage PERSONNEL, LOCAL, jamais publié. Le dossier d'X-Plane est indiqué UNE fois par l'utilisateur (un chemin tapé) ;
le lanceur ne le cherche jamais ; il est REVALIDÉ à chaque lecture. Trois fichiers à noms FIXES (jamais un nom lu du disque ni de la requête) : earth_fix.dat, earth_nav.dat, earth_awy.dat, sous
`Custom Data/` ou `Resources/default data/` du dossier donné. Le réseau dérivé est écrit sous data/local/xplane/ (jamais versionné, jamais publié, jamais dans data/ synchronisé) :
`net_<cycle>.json`. Aucune position lue dans X-Plane n'entre dans le dépôt, un cas ou un message : les cas utilisent des lignes INVENTÉES.

Le nom du dossier de l'utilisateur ne sort JAMAIS (ni réponse, ni journal, ni message d'erreur) : les fonctions rendent des BOOLÉENS et des CODES de raison.

  check_folder(chemin) → (ok, raison) ; folder_files(chemin) → { nom : chemin absolu } ou {} ; read_cycle(chemin) → 'AAMM' ou '' ;
  build(chemin, zones, boxes) → ({ cycle, zones: { zone: { points, airways } }, counts }, raison) ; save(data, net) → nom du fichier.
Bibliothèque standard seulement.
"""
import json
import os
import re

NAMES = ('earth_fix.dat', 'earth_nav.dat', 'earth_awy.dat')      # les trois fichiers, noms FIXES
SUBDIRS = ('Custom Data', os.path.join('Resources', 'default data'))
MAX_TOTAL = 200 * 1024 * 1024        # octets lus au total (relus pendant la lecture)
MAX_LINES = 3_000_000
MAX_LINE = 65536
MAX_PATH = 260
MAX_EDGES = 400_000
MAX_POINTS = 50_000      # les repères et VOR/NDB d'une zone qui ne sont pas l'extrémité d'un tronçon (29 déc. 2026) : au plus ceux-là, dans l'ordre des identifiants
CYCLE = re.compile(r'data cycle (\d{4})\b', re.A)
ROUTE = re.compile(r'[A-Z0-9]{1,7}\Z', re.A)
IDENT = re.compile(r'[A-Z0-9]{1,7}\Z', re.A)
DRIVE = re.compile(r'[A-Za-z]:[\\/]')
FLOAT = re.compile(r'[-+]?\d{1,3}(?:\.\d{1,8})?\Z', re.A)


def _link(path):
    """Un lien symbolique OU une jonction Windows (comme uk_package._link)."""
    if os.path.islink(path):
        return True
    junction = getattr(os.path, 'isjunction', None)
    return bool(junction and junction(path))


def path_shape(path, limit=None):
    """La raison pour laquelle la FORME du chemin n'est pas acceptable ('' si elle l'est) : 'not-text', 'long' (au-delà de `limit`, s'il est donné), 'control', 'unc', 'relative', 'dotdot', 'drive'. Rien n'est testé sur le disque : c'est ce qui se
    demande AVANT tout isdir, stat ou open sur un chemin venu d'une page ou d'un réglage (un chemin UNC, ou à préfixe \\\\?\\ ou \\\\.\\, ouvre une session SMB sortante). Jamais le chemin dans la raison."""
    if not isinstance(path, str) or not path:
        return 'not-text'
    if limit and len(path) > limit:
        return 'long'
    if any(ord(c) < 32 or ord(c) == 127 for c in path):
        return 'control'
    if re.match(r'[\\/]{2}', path):
        return 'unc'      # un chemin UNC (ou \\\\?\\, \\\\.\\, barres mêlées) ferait envoyer le hachage d'identification de l'utilisateur à une autre machine
    if not DRIVE.match(path) and not (os.name != 'nt' and path.startswith('/')):
        return 'relative'
    if any(part == '..' for part in re.split(r'[\\/]+', path)):
        return 'dotdot'
    if os.name == 'nt' and not re.match(r'[A-Za-z]:[\\/]', path):
        return 'drive'
    return ''


def path_problem(path):
    """La raison pour laquelle le chemin tapé n'est pas un dossier acceptable ('' s'il l'est) : celles de path_shape (avec 'long' au-delà de MAX_PATH), 'missing', 'link'. Aucun fichier n'est lu : la forme du chemin, puis un test d'existence du dossier
    (jamais avant que la forme soit acceptée). Jamais le chemin dans la raison."""
    why = path_shape(path, MAX_PATH)
    if why:
        return why
    if not os.path.isdir(path):
        return 'missing'
    if _link(path):
        return 'link'
    return ''


def check_folder(path):
    """(ok, raison) : le chemin tapé par l'utilisateur est-il un dossier d'X-Plane dont on peut LIRE les données de navigation ? Raisons : celles de path_problem, et 'no-files' (aucun des trois fichiers). Jamais le chemin dans la raison.
    Cette lecture est celle des données de navigation (Custom Data, Resources/default data) : l'appelant la garde par la coche d'usage personnel."""
    why = path_problem(path)
    if why:
        return False, why
    return (True, '') if folder_files(path) else (False, 'no-files')


def _subdir(path, *names):
    """Le sous-dossier de `path` s'il existe (un lien est refusé), '' sinon : un test d'existence, rien n'est lu dedans."""
    d = os.path.join(path, *names)
    return d if os.path.isdir(d) and not _link(d) else ''


def looks_like_xplane(path):
    """Le dossier a-t-il l'un de `Output`, `Custom Data`, `Resources` (leurs NOMS seulement, rien n'est lu dedans) ? Sans aucun des trois, ce n'est pas un dossier d'X-Plane."""
    return any(_subdir(path, n) for n in ('Output', 'Custom Data', 'Resources'))


def _outside_suite(folder, data):
    """Vrai si `folder` n'est ni dans le dossier des données ni dans celui de la suite, ni leur parent (les journaux du pilote ne se lisent pas dans les dossiers de la suite)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    a = os.path.normcase(os.path.realpath(folder))
    for guard in (data, root):
        b = os.path.normcase(os.path.realpath(guard))
        if a == b or a.startswith(b.rstrip(os.sep) + os.sep) or b.startswith(a.rstrip(os.sep) + os.sep):
            return False
    return True


def root_output(data):
    """Le dossier `Output` du dossier d'X-Plane réglé ('' sans dossier réglé, sans `Output`, si le dossier n'est pas acceptable ou si `Output` est dans les dossiers de la suite) : ce sont les journaux du PILOTE, lus sans la coche d'usage
    personnel (jamais Custom Data ni Resources)."""
    path = config_read(data)
    if not path or path_problem(path):
        return ''
    out = _subdir(path, 'Output')
    return out if out and _outside_suite(out, data) else ''


def folder_files(path):
    """{ nom : chemin absolu } des trois fichiers trouvés SOUS le dossier, `Custom Data` avant `Resources/default data` ; un fichier lien ou jonction est refusé ; {} si aucun des trois."""
    out = {}
    for sub in SUBDIRS:
        d = os.path.join(path, sub)
        if not os.path.isdir(d) or _link(d):
            continue
        for name in NAMES:
            f = os.path.join(d, name)
            if name not in out and os.path.isfile(f) and not _link(f):
                out[name] = f
    return out


def _lines(path, budget):
    """Les lignes d'un fichier, lues par morceaux ; `budget` = [octets restants] partagé par les trois fichiers : relu pendant la lecture (un fichier qui grossit ne dépasse pas MAX_TOTAL). Lève OverflowError au-delà."""
    n = 0
    with open(path, 'rb') as f:
        while True:
            raw = f.readline(MAX_LINE + 1)      # une ligne n'est jamais lue d'un coup en entier : un fichier sans saut de ligne de plusieurs Go ne se charge pas
            if not raw:
                return
            budget[0] -= len(raw)
            n += 1
            if budget[0] < 0 or n > MAX_LINES or len(raw) > MAX_LINE:
                raise OverflowError('too-big')
            yield raw.decode('utf-8', 'replace').strip()


def read_cycle(path):
    """Le cycle (« 2610 ») de l'en-tête de earth_fix.dat (« 1200 Version - data cycle 2610, build … ») ; '' sans en-tête lisible."""
    f = folder_files(path).get('earth_fix.dat')
    if not f:
        return ''
    try:
        with open(f, 'rb') as h:
            head = h.read(512).decode('utf-8', 'replace')
    except OSError:
        return ''
    m = CYCLE.search(head)
    return m[1] if m else ''


def _num(text):
    return float(text) if FLOAT.match(text) else None


def parse_fixes(lines):
    """{ (ident, région) : (lat, lon) } des points en route (ENRT) de earth_fix.dat : « lat lon ident terrain région [code] »."""
    out = {}
    for line in lines:
        f = line.split()
        if len(f) < 5 or f[3] != 'ENRT' or not IDENT.match(f[2]):
            continue
        lat, lon = _num(f[0]), _num(f[1])
        if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
            out[(f[2], f[4])] = (lat, lon)
    return out


def parse_navs(lines, kinds=None):
    """{ (ident, région) : (lat, lon) } des VOR (3) et NDB (2) de earth_nav.dat : « code lat lon altitude fréquence portée déclinaison ident terrain région nom » ; `kinds` (un dict donné) reçoit { (ident, région) : 'VOR' | 'NDB' }."""
    out = {}
    for line in lines:
        f = line.split()
        if len(f) < 10 or f[0] not in ('2', '3') or not IDENT.match(f[7]):
            continue
        lat, lon = _num(f[1]), _num(f[2])
        if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
            out[(f[7], f[9])] = (lat, lon)
            if kinds is not None:
                kinds[(f[7], f[9])] = 'VOR' if f[0] == '3' else 'NDB'
    return out


def parse_airways(lines, where):
    """Les tronçons de earth_awy.dat (« ident1 région1 type1 ident2 région2 type2 sens niveau base sommet noms ») dont les deux extrémités ont une position (`where` : { (ident, région) : (lat, lon) }) :
    [{ route, a: { id, lat, lon }, b: { … }, lower, upper, dir }] ; un tronçon par nom de voie (« UL607-UN866 »). `dir` : F (de a vers b), B (de b vers a), FB (les deux), comme la base."""
    out = []
    for line in lines:
        f = line.split()
        if len(f) < 11 or f[6] not in ('N', 'F', 'B'):
            continue
        if (f[0], f[1]) == (f[3], f[4]):
            continue      # un tronçon d'un point à lui-même
        a, b = where.get((f[0], f[1])), where.get((f[3], f[4]))
        base, top = _num(f[8]), _num(f[9])
        if not a or not b or base is None or top is None or not (0 <= base <= top <= 999):
            continue
        for name in f[10].upper().split('-'):
            if ROUTE.match(name):
                out.append({'route': name, 'a': {'id': f[0], 'lat': a[0], 'lon': a[1]}, 'b': {'id': f[3], 'lat': b[0], 'lon': b[1]}, 'lower': int(base * 100), 'upper': int(top * 100),
                            'dir': {'N': 'FB', 'F': 'F', 'B': 'B'}[f[6]]})
                if len(out) >= MAX_EDGES:
                    return out
    return out


def _inside(point, boxes):
    lat, lon = point
    return any(w <= lon <= e and s <= lat <= n for w, s, e, n in boxes)


def build(path, zones, boxes, partial=False):
    """({ cycle, zones: { zone : { points, airways } }, counts }, raison) pour les ZONES données (celles qui n'ont pas de réseau officiel) : `boxes` = { zone : [[ouest, sud, est, nord], …] }. Un tronçon est celui de la zone dont
    un cadre contient l'une de ses extrémités. Raisons : 'no-files', 'too-big', 'unreadable', 'nothing'. `partial` (le chaînage du besoin d'un vol, 29 déc. 2026) : un réseau vide n'est pas un échec ; `asked` dit les zones lues, même sans tronçon, pour qu'elles ne soient pas relues au même cycle."""
    ok, why = check_folder(path)
    if not ok:
        return None, why
    files = folder_files(path)
    if not all(n in files for n in NAMES):
        return None, 'no-files'
    budget = [MAX_TOTAL]
    try:
        where = parse_fixes(_lines(files['earth_fix.dat'], budget))
        kinds = {}
        navs = parse_navs(_lines(files['earth_nav.dat'], budget), kinds)
        where.update(navs)
        ways = parse_airways(_lines(files['earth_awy.dat'], budget), where)
    except OverflowError:
        return None, 'too-big'
    except OSError:
        return None, 'unreadable'
    out, counts = {}, {}
    for zone in zones:
        zb = [b for b in boxes.get(zone, []) if isinstance(b, (list, tuple)) and len(b) == 4]
        mine = [w for w in ways if _inside((w['a']['lat'], w['a']['lon']), zb) or _inside((w['b']['lat'], w['b']['lon']), zb)]
        if not mine:
            continue
        ends = {(end['id'], end['lat'], end['lon']) for w in mine for end in (w['a'], w['b'])}      # the ends of the legs are nodes through the legs: written once, there
        zw, zs, ze, zn = min(x[0] for x in zb), min(x[1] for x in zb), max(x[2] for x in zb), max(x[3] for x in zb)      # the frame of all the boxes: a cheap test before the exact one (the file holds the fixes of the world)
        extra = sorted(((ident, lat, lon, kinds.get((ident, region), 'FIX')) for (ident, region), (lat, lon) in where.items() if zs <= lat <= zn and zw <= lon <= ze and (ident, lat, lon) not in ends and _inside((lat, lon), zb)))
        points = [{'id': ident, 'type': kind, 'lat': lat, 'lon': lon} for ident, lat, lon, kind in extra[:MAX_POINTS]]      # the fixes and VOR/NDB of the zone that no leg uses: resolvable names (the ergonomist, 29 Dec 2026)
        out[zone] = {'points': points, 'airways': mine, 'boxes': [list(x) for x in zb]}
        counts[zone] = {'points': len(points), 'airways': len(mine)}
    if not out and not partial:
        return None, 'nothing'
    return {'schema': 1, 'source': 'X-Plane (Navigraph), personnel', 'cycle': read_cycle(path), 'zones': out, 'counts': counts, **({'asked': sorted(zones)} if partial else {})}, ''


def _zones_asked(net):
    """Les zones qu'un réseau a lues : celles qui ont des tronçons et celles lues sans rien (`asked`)."""
    if not isinstance(net, dict):
        return set()
    zones = net.get('zones') if isinstance(net.get('zones'), dict) else {}
    asked = net.get('asked') if isinstance(net.get('asked'), list) else []
    return {z for z in (*zones, *asked) if isinstance(z, str)}


def held_zones(data, cycle):
    """Les zones déjà lues dans le fichier du cycle `cycle` (« 2610 » ; '' = « xxxx ») : { } sans fichier ou pour un autre cycle. Aucune lecture des fichiers d'X-Plane."""
    net = net_of(data)
    return _zones_asked(net) if net and (net.get('cycle') or '') == (cycle or '') else set()


def merged(old, new):
    """Le réseau `new` fondu dans `old` quand ils sont du MÊME cycle (union des zones, `new` l'emporte pour une zone des deux) ; `new` seul sinon."""
    if not isinstance(old, dict) or (old.get('cycle') or '') != (new.get('cycle') or '') or not isinstance(old.get('zones'), dict):
        return new
    zones = {**{z: v for z, v in old['zones'].items() if isinstance(z, str)}, **new.get('zones', {})}
    counts = {**(old.get('counts') if isinstance(old.get('counts'), dict) else {}), **new.get('counts', {})}
    return {**new, 'zones': zones, 'counts': {z: c for z, c in counts.items() if z in zones}, 'asked': sorted(_zones_asked(old) | _zones_asked(new))}


def save(data, net, merge=False):
    """Écrit le réseau dérivé sous data/local/xplane/ (fichier temporaire puis remplacement ; jamais ailleurs) et retire celui d'un autre cycle ; rend le nom du fichier."""
    cycle = net.get('cycle') or 'xxxx'
    if not re.fullmatch(r'\d{4}|xxxx', cycle):
        raise ValueError('cycle')
    if merge:      # le chaînage d'un besoin : les zones lues s'ajoutent au fichier du MÊME cycle (la nouvelle remplace la sienne), un autre cycle le remplace en entier
        net = merged(net_of(data), net)
    folder = os.path.join(data, 'local', 'xplane')
    os.makedirs(folder, exist_ok=True)
    name = f'net_{cycle}.json'
    tmp = os.path.join(folder, name + '.part')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(net, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, os.path.join(folder, name))
    for old in os.listdir(folder):
        if re.fullmatch(r'net_(?:\d{4}|xxxx)\.json', old) and old != name:
            os.remove(os.path.join(folder, old))
    return name


# ---- la configuration (le dossier indiqué par l'utilisateur) et son état : data/local/xplane.json, jamais servi, jamais synchronisé

CONFIG = ('local', 'xplane.json')
OUTPUT_SETTING = ('local', 'xp_output.json')      # le réglage propre du dossier Output (tools/regen/stats.py)
NET = re.compile(r'net_(?:\d{4}|xxxx)\.json\Z', re.A)


def config_path(data):
    return os.path.join(data, *CONFIG)


def config_read(data):
    """Le chemin gardé ('' sans configuration ou fichier illisible) : revalidé par l'appelant à CHAQUE lecture, jamais cru."""
    import safe_json
    v, why = safe_json.read(config_path(data), 4096, encoding='utf-8')
    if why:
        return ''
    p = v.get('path') if isinstance(v, dict) else ''
    return p if isinstance(p, str) and len(p) <= MAX_PATH else ''


def config_write(data, path):
    """Garde le chemin (fichier temporaire puis remplacement) ; '' efface la configuration. Rend vrai si le fichier a changé."""
    target = config_path(data)
    if not path:
        try:
            os.remove(target)
            return True
        except OSError:
            return False
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + '.part'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'path': path}, f)
    os.replace(tmp, target)
    return True


def net_of(data):
    """({ cycle, zones: { zone : { points, airways } } } du réseau dérivé de data/local/xplane/, None sans fichier ni fichier lisible."""
    folder = os.path.join(data, 'local', 'xplane')
    try:
        names = sorted(n for n in os.listdir(folder) if NET.fullmatch(n))
    except OSError:
        return None
    if not names:
        return None
    try:
        import safe_json
    except ImportError:
        return None
    doc, why = safe_json.read(os.path.join(folder, names[-1]), MAX_TOTAL, encoding='utf-8')
    return doc if not why and isinstance(doc, dict) and isinstance(doc.get('zones'), dict) else None


def _has_nav(path, *sub):
    """Le dossier `sub` de `path` porte-t-il l'un des trois fichiers de navigation (existence des NOMS seulement, rien n'est lu) ?"""
    d = _subdir(path, *sub)
    return bool(d) and any(os.path.isfile(os.path.join(d, n)) and not _link(os.path.join(d, n)) for n in NAMES)


def own_output(data):
    """Le réglage PROPRE du dossier Output (data/local/xp_output.json, l'ancien réglage d'Aéronefs, SOG-0052) : le dossier gardé s'il existe encore, '' sinon."""
    import safe_json
    v, why = safe_json.read(os.path.join(data, *OUTPUT_SETTING), 4096, encoding='utf-8')
    p = v.get('folder') if not why and isinstance(v, dict) else ''
    return p if isinstance(p, str) and p and not path_shape(p) and os.path.isdir(p) else ''


def _same(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def status(data, certified=False):
    """{ configured, state ('ok' | 'missing' | 'not-xplane' | 'unreadable' | None), cycle ('2610' | None : celui du DOSSIER, lu SEULEMENT avec la coche d'usage personnel), zones (nombre | None), built ('2610' | None : le cycle du réseau CONSTRUIT,
    data/local/xplane/net_*.json) } et, pour un dossier d'X-Plane ('ok') : output ('found' : le dossier du pilote a un `Output` | 'absent' | 'own' : un réglage propre d'Output, ailleurs, est gardé), outputRoot (le dossier a un `Output` utilisable : de quoi
    revenir au réglage unique), custom ('found' | 'absent' : `Custom Data` porte des fichiers de navigation | 'unread' : sans la coche, ni `Custom Data` ni `Resources` ne sont ouverts), resources (bool | None : `Resources/default data` porte des
    fichiers de navigation, avec la coche seulement). L'état est RECALCULÉ (le dossier est revalidé), jamais le chemin. SANS la coche, rien n'est lu dans `Custom Data` ni `Resources` : les NOMS des dossiers seulement (`Output`, `Custom Data`, `Resources`)."""
    path = config_read(data)
    net = net_of(data)
    zones = len(net['zones']) if net else None
    built = net.get('cycle') if net and isinstance(net.get('cycle'), str) and re.fullmatch(r'\d{4}', net['cycle']) else None      # SOG-0474 : la page compare le cycle du dossier à celui du réseau en place pour décider de relancer ; une valeur qui n'a pas la forme d'un cycle (« 2610 ») n'est pas rendue
    out = {'configured': bool(path), 'state': None, 'cycle': None, 'zones': zones, 'built': built}
    if not path:
        return out
    why = path_problem(path)
    if why:
        out['state'] = 'missing' if why == 'missing' else 'unreadable'
        return out
    if not looks_like_xplane(path):
        out['state'] = 'not-xplane'
        return out
    out['state'] = 'ok'
    ro, own = root_output(data), own_output(data)
    out['outputRoot'] = bool(ro)
    out['output'] = 'own' if own and not (ro and _same(own, ro)) else 'found' if ro else 'absent'
    if certified:
        out['cycle'] = read_cycle(path) or None
        out['custom'] = 'found' if _has_nav(path, 'Custom Data') else 'absent'
        out['resources'] = _has_nav(path, 'Resources', 'default data')
    else:
        out['custom'] = 'unread'
        out['resources'] = None
    return out


def handle_post(data, body, say):
    """(corps, HTTP) du POST /__setup/xplane (déplacé de tools/launch.py, I65, sans changement) : le corps STRICT { path: texte } lu avec safe_json, puis set_path ; `say` écrit la ligne de la console (jamais le chemin)."""
    import safe_json
    a, why = safe_json.loads((body or b'null').decode('utf-8', 'replace')) if len(body or b'') <= 4096 else (None, 'size')      # un corps de 100 Ko de « [[[[… » (RecursionError) ou plus de 4 Ko est un corps invalide
    ok = isinstance(a, dict) and set(a) == {'path'}
    status, out = set_path(data, a['path'] if ok else None)      # sans la coche le chemin s'enregistre aussi (le dossier `Output` du pilote) ; la LECTURE des données de navigation, elle, est gardée (xplane/build, status)
    if out.get('ok'):
        say('X-Plane : dossier ' + ('enregistré' if out['configured'] else 'effacé'))
    return out, status


def set_path(data, path):
    """(HTTP, corps) du POST /__setup/xplane : { path } ; '' efface. Un code court, jamais le chemin. Raisons : bad-body, too-long, refused (la forme du chemin), not-a-folder. SANS la coche d'usage personnel le chemin s'enregistre aussi (c'est un réglage local du
    poste, qui donne le dossier `Output` du pilote) : c'est la LECTURE des données de navigation que la coche garde (xplane/build, status). Un dossier sans `Output`, `Custom Data` ni `Resources` est gardé tel qu'il a été tapé (état 'not-xplane') et rien n'y est lu."""
    if not isinstance(path, str):
        return 400, {'ok': False, 'reason': 'bad-body'}
    if path == '':
        config_write(data, '')
        return 200, {'ok': True, 'configured': False, 'state': None}
    why = path_problem(path)
    if why:
        return 400, {'ok': False, 'reason': {'not-text': 'bad-body', 'long': 'too-long', 'missing': 'not-a-folder'}.get(why, 'refused')}
    config_write(data, path)      # le dossier d'X-Plane peut être n'importe quel dossier existant : ce qui est LU sous lui est gardé (root_output refuse un Output dans la suite ; la navigation, par la coche)
    return 200, {'ok': True, 'configured': True, 'state': 'ok' if looks_like_xplane(path) else 'not-xplane'}
