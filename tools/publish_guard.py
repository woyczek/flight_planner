"""Garde de PUBLICATION des zones construites avec une source sous licence d'usage personnel (A1d, Sécurisation : la coche garde la prise, la construction et l'EAD, jamais l'envoi).

Une zone de la base (sia/base/<zone>/) construite avec une source sous licence d'usage personnel ne part au dépôt que si la coche du LANCEUR (data/local/personal_use.json, tools/personal_use.py) la
couvre AU MOMENT DE L'ENVOI : coche absente, retirée, ou une source de la zone qu'elle ne nomme pas (SOG-0883 : une certification sans liste couvre toutes les sources). La garde ÉCHOUE FERMÉE :
- l'enregistrement de construction (data/local/build/<zone>.json, champ `licensed` : les sources sous licence qui NOURRISSENT la zone et que la construction a lues) ne dit le contraire que s'il a ce champ ;
- une zone SANS ce champ (enregistrement absent, illisible, d'avant la garde) est PRÉSUMÉE sous licence quand son pays a une source sous licence au catalogue : ses sources sont celles du catalogue ; un pays sans
  source sous licence n'est jamais présumé ; sans catalogue chargé, la présomption est « toutes » (`*`, couverte seulement par une coche sans liste) ;
- la présomption tombe d'elle-même à la reconstruction suivante (l'enregistrement dit alors ce que la zone a lu).
Ce qui reste sur le poste : les fichiers de la zone ET sia/base/cities_major.json (écrit par toute construction, il peut porter ce que la zone vient de lire). Le manifeste sia/base/index.json PUBLIÉ est celui
du poste MOINS les zones gardées (`published_index`) : une zone gardée déjà publiée garde l'entrée du dépôt, une zone gardée jamais publiée en est absente ; le fichier du poste reste complet.
Bibliothèque standard seulement ; aucun réseau. N'écrit QUE sous data/local/held/ (le rangement d'une fusion : `shelve`, `put_back`, copies relues ; la copie de cities_major.json que le dépôt a remplacé y reste, `.replaced`) ; l'écriture dans l'index git est celle de tools/data_sync.py."""
import json
import os
import re
import types

import personal_use

RECORD_DIR = ('local', 'build')
BASE = 'sia/base/'
INDEX = BASE + 'index.json'
MAJOR = BASE + 'cities_major.json'      # tools/regen/base.py MAJOR : un fichier à part, écrit par la construction d'une zone, hors de sia/base/<zone>/
ALL = '*'      # sans catalogue : toutes les sources sous licence (couvert seulement par une coche sans liste)


def catalogue(zone):
    """Les sources sous licence d'usage personnel que le catalogue du lanceur attribue à ce pays (triées, [] : aucune) ; None quand le catalogue n'est pas chargé (jamais un refus : la garde se ferme)."""
    try:
        import regen_jobs
        entry = regen_jobs.REGISTRY.get(('base', 'fetch'))
        if entry:
            S = types.SimpleNamespace(**entry[0].__globals__)
        else:      # le registre des verbes n'est chargé qu'au premier appel du module Données : une synchronisation juste après le lancement lit le catalogue lui-même (lecture seule)
            from regen import base_sources
            S = types.SimpleNamespace(**vars(base_sources))
    except Exception:      # un banc sans le lanceur
        return None
    return sorted({x for x in S.sources_of(zone) if S.SOURCES.get(x, {}).get('personal') and S.SOURCES[x].get('kind') != 'local'})      # X-Plane : lu sur ce poste seulement, jamais dans une zone construite


def record_of(data, zone):
    """(liste, cycle) de l'enregistrement de construction : les sources sous licence lues par la dernière construction de la zone (peut être vide : « aucune ») et le cycle qu'elle a construit ; (None, None) quand
    il ne dit rien (absent, illisible, sans le champ). L'enregistrement ne parle QUE du cycle de la dernière construction : les dossiers des anciens cycles ne sont pas retirés (Sécurisation, Q1)."""
    try:
        with open(os.path.join(data, *RECORD_DIR, f'{zone}.json'), encoding='utf-8') as f:
            rec = json.load(f)
    except (OSError, ValueError):
        return None, None
    src = rec.get('licensed') if isinstance(rec, dict) else None
    if not isinstance(src, list):
        return None, None
    cycle = rec.get('cycle')
    return sorted({x for x in src if isinstance(x, str)}), cycle if isinstance(cycle, str) else None


def record_licensed(data, zone):
    """La liste de l'enregistrement (voir record_of), ou None quand il ne dit rien."""
    return record_of(data, zone)[0]


def sources_of(data, zone, cycle=None):
    """Les sources sous licence dont un chemin de la zone est tenu : celles de l'enregistrement SEULEMENT pour le cycle qu'il a construit (ou un chemin sans cycle), sinon la présomption (catalogue de son pays ;
    `*` sans catalogue) : un dossier d'un AUTRE cycle (construit avant, peut-être avec la licence, jamais retiré) ne prend pas la parole de la dernière construction."""
    said, built = record_of(data, zone)
    if said is not None and (cycle is None or cycle == built):
        return said
    cat = catalogue(zone)
    return [ALL] if cat is None else cat


def _key(path):
    """(zone, cycle) d'un chemin sous sia/base/<zone>/[<cycle>/…] : cycle None pour un chemin directement sous la zone ; None pour un autre chemin (index, cities_major)."""
    if not path.startswith(BASE):
        return None
    parts = path[len(BASE):].split('/')
    if len(parts) < 2 or not parts[0]:
        return None
    return parts[0], (parts[1] if len(parts) > 2 else None)


def zones_of(data, changes=()):
    """Les zones à juger : celles dont un chemin est sous sia/base/<zone>/ dans `changes` et celles du manifeste du poste."""
    out = {k[0] for p in changes if (k := _key(p))}
    try:
        with open(os.path.join(data, *INDEX.split('/')), encoding='utf-8') as f:
            z = json.load(f).get('zones')
        out |= set(z) if isinstance(z, dict) else set()
    except (OSError, ValueError, AttributeError):
        pass
    return {z for z in out if _zone_ok(z)}


def _zone_ok(z):
    """Un nom de zone qui peut servir de nom de fichier de l'enregistrement : jamais de séparateur ni de point seul."""
    return isinstance(z, str) and bool(z) and '/' not in z and '\\' not in z and z not in ('.', '..')


def _judged(data, changes, exclude):
    """{ (zone, cycle): [sources que la coche du lanceur ne couvre pas] } pour chaque couple (zone, cycle) des chemins et, par zone, son cycle construit (celui de l'enregistrement) : relue À CHAQUE appel (jamais
    gardée en mémoire : la coche peut être retirée entre deux envois)."""
    keys = {k for p in changes if (k := _key(p))}
    keys |= {(z, None) for z in zones_of(data, ())}
    return _verdict(data, {k for k in keys if k[0] not in set(exclude)})


def _verdict(data, keys):
    """{ (zone, cycle): [sources non couvertes] } pour ces couples, la coche relue ici."""
    held = {k: s for k in sorted((k for k in keys if _zone_ok(k[0])), key=lambda k: (k[0], k[1] or '')) if (s := sources_of(data, *k))}
    if not held:
        return {}
    return _uncovered(data, held)


def _uncovered(data, held):
    """{ clé : [sources que la coche du lanceur ne couvre pas] } pour { clé : [sources] }, la coche relue ici ; les clés sans source non couverte sont omises."""
    tick = personal_use.read(data) if data else {'certified': False}
    covered = tick.get('sources') if tick.get('certified') else []
    return {k: miss for k, srcs in held.items() if (miss := [x for x in srcs if covered is not None and (x == ALL or x not in covered)])}


def doubt(data, paths):
    """{ zone: [sources non couvertes] } pour des chemins de sia/base/ dont les octets ne sont plus ceux de l'arbre (un commit pas encore envoyé les porte encore : tools/sync_unsent.superseded) : l'enregistrement
    d'aujourd'hui ne dit rien de ce qu'une ANCIENNE construction a lu ; on juge donc sur le CATALOGUE (les sources sous licence de son pays ; `*` sans catalogue), la coche relue ici. Un pays sans source sous
    licence au catalogue ne peut rien avoir lu de tel : jamais gardé. cities_major.json écrasé : toutes les zones du poste (il peut porter ce que n'importe laquelle a lu)."""
    zones = {k[0] for p in paths if (k := _key(p)) and _zone_ok(k[0])}
    if MAJOR in paths:
        zones |= zones_of(data, ())
    held = {}
    for z in sorted(zones):
        cat = catalogue(z)
        if cat is None or cat:
            held[z] = [ALL] if cat is None else cat
    return _uncovered(data, held) if held else {}


def guarded(data, changes=(), exclude=()):
    """{ zone: [sources non couvertes] } : une zone est gardée quand un de ses couples (zone, cycle) l'est."""
    out = {}
    for (z, _c), miss in _judged(data, changes, exclude).items():
        out[z] = sorted({*out.get(z, ()), *miss})
    return out


def split(data, changes):
    """(chemins qui peuvent partir, { zone: sources non couvertes }) : un chemin sous sia/base/<zone>/<cycle>/ d'un couple gardé reste sur le poste (un dossier d'un autre cycle que celui de l'enregistrement est jugé
    par la présomption), et cities_major.json tant qu'une zone est gardée ; le manifeste est publié filtré (published_index), jamais retenu en entier (il tairait les zones publiées)."""
    judged = _judged(data, changes, ())
    if not judged:
        return list(changes), {}
    held = {}
    for (z, _c), miss in judged.items():
        held[z] = sorted({*held.get(z, ()), *miss})

    def stays(p):
        k = _key(p)
        return p in (INDEX, MAJOR) or bool(k and (k in judged or (k[1] is None and k[0] in held)))
    return [p for p in changes if not stays(p)], held


def held_entries(data, local):
    """Les zones dont l'ENTRÉE du manifeste du poste (octets) annonce un cycle gardé : l'entrée se juge par son cycle, non par sa zone (Sécurisation, Q1 ; l'ergonome, 24/12) : un vieux dossier de cycle gardé
    ne tait pas un cycle neuf et libre du même pays. Une entrée sans cycle lisible est jugée par la zone (présumée comme un chemin sans cycle)."""
    try:
        zones = json.loads(local)['zones']
        keys = {(z, e.get('cycle') if isinstance(e.get('cycle'), str) else None) for z, e in zones.items() if isinstance(z, str) and isinstance(e, dict)}
    except (ValueError, KeyError, TypeError, AttributeError):
        return set()
    return {z for z, _c in _verdict(data, keys)}


def published_index(local, head, held):
    """Le manifeste à PUBLIER (octets) : celui du poste moins les zones gardées ; une zone gardée déjà publiée garde l'entrée du dépôt (`head`, octets ou None). None : rien à publier (le poste n'a pas de
    manifeste lisible, ou aucune zone ne sort). Même forme que l'écriture de la construction (JSON compact)."""
    try:
        body = json.loads(local)
        zones = body['zones']
        assert isinstance(body, dict) and isinstance(zones, dict)
    except (ValueError, KeyError, AssertionError, TypeError):
        return None
    try:
        old = json.loads(head).get('zones') if head else None
    except (ValueError, AttributeError):
        old = None
    old = old if isinstance(old, dict) else {}
    out = {z: e for z, e in zones.items() if z not in held}
    out.update({z: old[z] for z in held if z in old})
    if not out:
        return None
    return json.dumps({**body, 'zones': out}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


# ---------------------------------------------------------------------------------------------------------- rangement à part le temps d'une fusion
# Le manifeste complet du poste et cities_major.json sont des fichiers que la garde tient sur le poste (ils nomment une zone gardée) ; il en va de même des fichiers d'une zone gardée. Un dépôt qui les a changés ferait
# REFUSER la fusion (git écraserait une modification locale) et le passage entier s'arrêterait, vols, fiches et réglages compris. La fusion les range donc à part (data/local/held/), les remet comme dans le dépôt le
# temps de la fusion, puis les REMET quoi qu'il arrive (fusion faite, refusée, interrompue : un reste est repris au passage suivant, tools/data_sync.py). Liste : les deux constantes SHELVABLE, plus les fichiers
# d'une zone GARDÉE que le dépôt a aussi (même chemin : `zone_file`) ; rien d'autre. Chaque copie est RELUE par son empreinte avant que le fichier du poste soit touché, et n'est retirée qu'une fois le fichier remis
# relu. Après une fusion : le manifeste est le reçu avec, par-dessus, les entrées que ce poste avait changées ; cities_major.json est celui du dépôt quand il a changé (DECISIONS) ; un fichier de zone gardée
# reste celui du poste (celui du dépôt est dans HEAD : ni écrasé ni perdu, d'un côté comme de l'autre).
HELD_DIR = ('local', 'held')
SHELVABLE = (INDEX, MAJOR)
REPLACED = '.replaced'      # le suffixe de la copie du poste de cities_major.json que la fusion a remplacée par celle du dépôt : gardée, jamais reprise comme un rangement
STATE = 'state.json'      # { before: SHA de HEAD avant la fusion (40 à 64 chiffres hexadécimaux), files: [chemins de zone rangés] }
FILES = 'files'      # le dossier des fichiers de zone rangés, sous le même chemin relatif
_SHA = re.compile(r'[0-9a-f]{40,64}')
_PART = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')      # un composant de chemin d'une zone : jamais « .. », jamais d'espace ni de séparateur


def zone_file(path, guarded):
    """Vrai pour un fichier ordinaire sous sia/base/<zone>/ d'une zone de `guarded` (dict ou ensemble) : composants sûrs seulement."""
    k = _key(path) if isinstance(path, str) else None
    if not k or k[0] not in guarded:
        return False
    return all(_PART.fullmatch(x) and x not in ('.', '..') for x in path[len(BASE):].split('/'))


def _safe_rel(path):
    return isinstance(path, str) and path.startswith(BASE) and zone_file(path, {path[len(BASE):].split('/', 1)[0]})


def _held_dir(data):
    return os.path.join(data, *HELD_DIR)


def _aside(data, p):
    d = _held_dir(data)
    return os.path.join(d, p.rsplit('/', 1)[1]) if p in SHELVABLE else os.path.join(d, FILES, *p.split('/'))


def _write(path, raw):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.new'
    with open(tmp, 'wb') as f:
        f.write(raw)
    os.replace(tmp, path)


def _read(path):
    with open(path, 'rb') as f:
        return f.read()


def shelve(data, paths, before, guarded=()):
    """Range à part les copies du poste de ces chemins (les deux constantes SHELVABLE, ou un fichier d'une zone de `guarded` : tout autre chemin est refusé, ValueError, sans rien écrire) et l'état (SHA de HEAD
    avant la fusion) ; chaque copie est relue avant de rendre : une copie qui ne relit pas à l'identique lève, le fichier du poste n'est pas touché. Rend les chemins rangés."""
    if not isinstance(before, str) or not _SHA.fullmatch(before):
        raise ValueError('shelve: HEAD illisible')
    paths = sorted(set(paths))
    if any(p not in SHELVABLE and not zone_file(p, guarded) for p in paths):
        raise ValueError('shelve: chemin hors de la liste')
    out, mine = [], []
    for p in paths:
        try:
            raw = _read(os.path.join(data, *p.split('/')))
        except FileNotFoundError:
            continue      # rien à ranger : le fichier n'existe pas
        _write(_aside(data, p), raw)      # toute AUTRE erreur de lecture (fichier occupé, verrou) lève : le fichier du poste n'est pas touché
        if _read(_aside(data, p)) != raw:
            raise OSError('shelve: copie illisible')
        out.append(p)
        if p not in SHELVABLE:
            mine.append(p)
    if out:
        _write(os.path.join(_held_dir(data), STATE), json.dumps({'before': before, 'files': mine}, separators=(',', ':')).encode('ascii'))
    return out


def shelved(data):
    """(SHA de HEAD avant la fusion ou None, chemins rangés) : ce qu'un passage interrompu a laissé."""
    d = _held_dir(data)
    try:
        st = json.loads(_read(os.path.join(d, STATE)))
        sha = st['before'] if isinstance(st, dict) and isinstance(st.get('before'), str) and _SHA.fullmatch(st['before']) else None
        files = [p for p in (st.get('files') or []) if _safe_rel(p)] if isinstance(st, dict) and isinstance(st.get('files'), list) else []
    except (OSError, ValueError, TypeError):
        sha, files = None, []
    paths = [p for p in (*SHELVABLE, *files) if os.path.isfile(_aside(data, p))]
    return sha, paths


def merge_manifest(local, now, before):
    """Le manifeste après une fusion (octets) : celui reçu (`now`) avec, par-dessus, les entrées que le poste avait changées (`local` face à `before`, le manifeste de HEAD avant la fusion : les zones gardées) ;
    None quand `local` est illisible (rien n'est réécrit : le reçu reste, la copie est gardée) ; `now` illisible : `local`."""
    def zones(raw):
        try:
            body = json.loads(raw)
            return body, body['zones'] if isinstance(body['zones'], dict) else None
        except (ValueError, KeyError, TypeError):
            return None, None
    _lb, lz = zones(local)
    nb, nz = zones(now)
    if lz is None:
        return None
    if nz is None:
        return local
    _, bz = zones(before) if before else (None, None)
    out = dict(nz)
    for z, e in lz.items():
        if (bz or {}).get(z) != e:
            out[z] = e
    return json.dumps({**nb, 'zones': out}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def put_back(data, merged, before_index=None):
    """Remet les fichiers rangés : fusion NON faite (`merged` faux) : tels qu'ils étaient ; faite : le manifeste reçu et les entrées changées par le poste (merge_manifest), cities_major.json du dépôt s'il est là, les
    fichiers d'une zone gardée tels que le poste les avait. Chaque fichier remis est RELU ; la copie n'est retirée qu'ensuite, et seulement si tout est remis (sinon elle reste, le prochain passage la reprend).
    Rend (chemins remis, chemins dont la copie est gardée : un manifeste du poste illisible, copie renommée *.unreadable, rien n'est réécrit). Idempotent : sans rangement, ne fait rien."""
    _before, paths = shelved(data)
    d = _held_dir(data)
    restored, kept = [], []
    for p in paths:
        target = os.path.join(data, *p.split('/'))
        held = _read(_aside(data, p))
        try:
            now = _read(target)
        except OSError:
            now = None
        raw = held
        if merged and now is not None and p == INDEX:
            raw = merge_manifest(held, now, before_index)
            if raw is None:      # copie illisible : le manifeste reçu reste, la copie est gardée à côté et dite
                os.replace(_aside(data, p), _aside(data, p) + '.unreadable')
                kept.append(p)
                continue
        elif merged and now is not None and p == MAJOR:
            raw = None      # celui du dépôt
            if held != now:      # le dépôt l'a changé : la copie du poste n'est PAS supprimée (une donnée compilée n'est jamais purgée), elle reste dans data/local/held/ sous un nom libre (`.replaced`, `.replaced2`, … : une copie plus ancienne n'est jamais écrasée)
                spare, n = _aside(data, p) + REPLACED, 1
                while os.path.lexists(spare):
                    n += 1
                    spare = f'{_aside(data, p)}{REPLACED}{n}'
                os.replace(_aside(data, p), spare)
        if raw is not None and raw != now:
            _write(target, raw)
            if _read(target) != raw:
                raise OSError('put_back: fichier remis illisible')
        restored.append(p)
    for p in restored:
        try:
            os.remove(_aside(data, p))
        except OSError:
            pass
    if not kept:
        try:
            os.remove(os.path.join(d, STATE))
        except OSError:
            pass
        for root, dirs, _files in os.walk(d, topdown=False):
            try:
                os.rmdir(root)
            except OSError:
                pass
    return restored, kept
