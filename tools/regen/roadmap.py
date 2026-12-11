"""Le jeu « roadmap » du lanceur : les priorités de l'utilisateur sur la feuille de route (SOG-0066) — chargé par regen_jobs.load_verbs().

Un verbe, `roadmap/priorities` { action, items? } (ce poste seulement, comme tous les travaux), deux actions :
  · `get` : lit organisation/PRIORITES.json (à la racine de la suite) et rend { ok, action, schema, updated, items, dropped, exists } ;
  · `set` { items } : REMPLACE le contenu par `items` (la page envoie la carte complète : ce qu'elle a lu, plus le geste) et rend { ok, action, count, updated }.
Forme du fichier : { "schema": "sog-priorities/1", "updated": "<ISO UTC>", "items": { "SOG-0046": { "milestone": "6.0.0-alpha.5", "rank": 1 }, … } } — 5000 entrées au plus (SOG-0870 : le backlog compte plus de 800 fiches ; au-delà `set` est refusé, jamais coupé),
un identifiant ^SOG-\\d{4}$, un jalon de la liste de frame/help/roadmap.json, un rang entier de 1 à 99999 ; une entrée porte l'un ou l'autre, ou les deux. C'est l'entrée de priorité de
l'utilisateur : tools/roadmap_build.py la lit à chaque régénération (jalon forcé, rang).
La feuille de route refondue (Plan | Priorités) y ajoute deux actions et une table : `caps` { "<id de capacité>": { "heat": "chaud"|"tiede"|"froid", "comment"?, "at" } } (la température
d'une capacité, au plus 7 « chaud », jamais dans un bloc retardé) et, sur une entrée de `items`, un `comment` (l'amendement d'une fiche) :
  · `heat` { id, heat, comment? } : pose la température de UNE capacité (l'id est de la liste fermée de organisation/CAPACITES.json — lu comme une entrée non fiable : taille bornée,
    500 capacités au plus, un id qui n'est pas de la forme `fonction.n` ne compte pas, une capacité retirée non plus ; un fichier illisible refuse tout) ;
  · `amend` { id (SOG-nnnn), comment } : pose (ou, vide, ôte) l'amendement d'une fiche.
  `get` rend aussi `caps` ; `set` garde `caps` et les amendements du fichier. Le commentaire est une entrée non fiable : 1 000 signes au plus, signes de contrôle et de bidirectionnel ôtés.
Règles : le dossier organisation/ absent → { ok: false, reason: 'no-organisation' } (rien n'est créé) ; `set` refuse en bloc ({ ok: false, reason: 'bad-items', bad: [identifiants, 20 au plus] })
une entrée hors des règles ci-dessus, sans rien écrire ; `get` lit un fichier qui peut venir d'ailleurs : ce qui n'est pas aux règles est écarté (`dropped`), un fichier d'un autre schéma ou illisible vaut
« rien » ; l'écriture passe par un .tmp puis un remplacement, jamais un chemin rendu."""
import json
import os
import re
import time

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
SCHEMA = 'sog-priorities/1'
FILE = 'PRIORITES.json'
ID = re.compile(r'SOG-\d{4}')
MAX_ITEMS = 5000   # le même plafond que frame/help/roadmap.js (SOG-0870) : le backlog compte plus de 800 fiches ; au-delà `set` est refusé (400), l'écran le dit
MAX_RANK = 99999
FILE_MAX = 1024 * 1024
HEATS = ('chaud', 'tiede', 'froid')
MAX_HOT = 7
COMMENT_MAX = 1000
CAP_ID = re.compile(r'[a-z]+\.[0-9]{1,3}')
CAP_FILE_MAX = 2 * 1024 * 1024
CAP_MAX = 500
# signes ôtés d'un commentaire (la table de frame/lib/untrusted.js `visible`, plus les contrôles, les moitiés de substitution, les sélecteurs de variation, les « tags » U+E0000-E007F
# — du texte invisible qu'un modèle lit — et les remplisseurs invisibles) ; le liant U+200C-200D et l'espace fine insécable U+202F restent, le retour à la ligne et la tabulation aussi
_HIDDEN = ((0, 8), (0xb, 0xc), (0xe, 0x1f), (0x7f, 0x9f), (0xad, 0xad), (0x34f, 0x34f), (0x61c, 0x61c), (0x115f, 0x1160), (0x180b, 0x180e), (0x200b, 0x200b), (0x200e, 0x200f),
           (0x2028, 0x202e), (0x2060, 0x206f), (0x3164, 0x3164), (0xd800, 0xdfff), (0xfe00, 0xfe0f), (0xfeff, 0xfeff), (0xffa0, 0xffa0), (0xfff9, 0xfffb),
           (0xe0000, 0xe007f), (0xe0100, 0xe01ef))
ISO = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z')


_HIDDEN_RE = re.compile('[' + ''.join(f'\\U{a:08x}-\\U{b:08x}' for a, b in _HIDDEN) + ']')   # une seule expression : la lecture d'un fichier d'un mégaoctet reste sous 10 ms


def strip_hidden(s):
    """Le texte sans ses signes invisibles ou de contrôle (voir _HIDDEN)."""
    return _HIDDEN_RE.sub('', s)


def iso(v):
    """Une date `AAAA-MM-JJThh:mm:ssZ` (UTC) lue d'un fichier, sinon ''."""
    return v if isinstance(v, str) and ISO.fullmatch(v) else ''
BAD_MAX = 20


def check(a):
    """Contrôle d'arguments (→ 400 si None) : { action: 'get' } ou { action: 'set', items: { id: { milestone?, rank? } } } et rien d'autre ; la forme seulement (les règles de fond sont dans le résultat)."""
    if not isinstance(a, dict) or a.get('action') not in ('get', 'set', 'heat', 'amend'):
        return None
    if a['action'] == 'get':
        return {'action': 'get'} if set(a) == {'action'} else None
    if a['action'] in ('heat', 'amend'):
        need = {'action', 'id', 'heat'} if a['action'] == 'heat' else {'action', 'id', 'comment'}
        if not need <= set(a) <= need | {'comment'}:
            return None
        if not isinstance(a['id'], str) or len(a['id']) > 20 or ('heat' in a and (not isinstance(a['heat'], str) or len(a['heat']) > 10)):
            return None
        if 'comment' in a and (not isinstance(a['comment'], str) or len(a['comment']) > 4 * COMMENT_MAX):
            return None
        return dict(a)
    items = a.get('items')
    if set(a) != {'action', 'items'} or not isinstance(items, dict) or len(items) > MAX_ITEMS:
        return None
    if not all(isinstance(k, str) and len(k) <= 20 and isinstance(v, dict) for k, v in items.items()):
        return None
    return {'action': 'set', 'items': items}


def milestones(root):
    """Les identifiants de jalons de frame/help/roadmap.json (l'ensemble, vide si le fichier manque ou est illisible)."""
    try:
        p = os.path.join(root, 'frame', 'help', 'roadmap.json')
        if os.path.getsize(p) > 8 * FILE_MAX:
            return set()
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError, RecursionError, MemoryError):
        return set()
    return {m['id'] for m in (d.get('milestones') or []) if isinstance(m, dict) and isinstance(m.get('id'), str)} if isinstance(d, dict) else set()


def entry(v, stones):
    """L'entrée nettoyée { milestone?, rank? } d'une valeur, ou None si elle n'est pas aux règles (rien d'autre qu'un jalon connu et un rang entier, au moins l'un des deux)."""
    if not isinstance(v, dict) or not v or not set(v) <= {'milestone', 'rank'}:
        return None
    out = {}
    if 'milestone' in v:
        if not isinstance(v['milestone'], str) or (v['milestone'] != '' and v['milestone'] not in stones):   # '' : sans jalon (la colonne Backlog de la feuille de route, SOG-0256)
            return None
        out['milestone'] = v['milestone']
    if 'rank' in v:
        r = v['rank']
        if isinstance(r, bool) or not isinstance(r, int) or not 1 <= r <= MAX_RANK:
            return None
        out['rank'] = r
    return out


def clean(items, stones):
    """(entrées aux règles, nombre d'écartées) d'une carte lue d'un fichier : un jalon inconnu est ôté de l'entrée (le rang reste), un amendement (`comment`) est nettoyé et gardé, une entrée sans rien ni
    identifiant valide est écartée ; au plus 500 entrées."""
    out, dropped = {}, 0
    if not isinstance(items, dict):
        return out, 0
    for k, v in list(items.items())[:MAX_ITEMS * 2]:
        if not isinstance(k, str) or not ID.fullmatch(k) or not isinstance(v, dict):
            dropped += 1
            continue
        keep = {x: v[x] for x in ('milestone', 'rank') if x in v}
        if 'milestone' in keep and (not isinstance(keep['milestone'], str) or (keep['milestone'] != '' and keep['milestone'] not in stones)):
            del keep['milestone']
        if 'rank' in keep and (isinstance(keep['rank'], bool) or not isinstance(keep['rank'], int) or not 1 <= keep['rank'] <= MAX_RANK):
            del keep['rank']
        e = entry(keep, stones) if keep else None
        cm = comment_of(v.get('comment'))
        if cm:
            e = dict(e or {}, comment=cm)
            if iso(v.get('at')):
                e['at'] = v['at']
        if e is None:
            dropped += 1
            continue
        out[k] = e
    if len(out) > MAX_ITEMS:
        dropped += len(out) - MAX_ITEMS
        out = dict(list(out.items())[:MAX_ITEMS])
    return out, dropped


def comment_of(v):
    """Le commentaire nettoyé (str, 1 000 signes au plus, sans contrôle ni bidirectionnel), ou None s'il n'est pas une chaîne ; vide : ''."""
    if not isinstance(v, str):
        return None
    return strip_hidden(v).strip()[:COMMENT_MAX]


def capacities(root):
    """(ids, retardees) de organisation/CAPACITES.json — l'ensemble fermé des identifiants de capacité (forme `fonction.n`, 500 au plus, une capacité retirée ne compte pas)
    et ceux des blocs retardés (aucune ne peut être « chaud »). None si le fichier manque, est trop gros ou illisible : tout est alors refusé. Un fichier qu'un seul auteur écrit, lu quand même comme non fiable."""
    try:
        p = os.path.join(root, 'organisation', 'CAPACITES.json')
        if os.path.getsize(p) > CAP_FILE_MAX:
            return None
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError, RecursionError, MemoryError):
        return None
    if not isinstance(d, dict):
        return None
    late = {k for k, b in (d.get('blocs') if isinstance(d.get('blocs'), dict) else {}).items() if isinstance(b, dict) and b.get('retarde') is True}
    ids, delayed = set(), set()
    for fn in d.get('fonctions') if isinstance(d.get('fonctions'), list) else []:
        if not isinstance(fn, dict):
            continue
        for c in fn.get('capacites') if isinstance(fn.get('capacites'), list) else []:
            cid = c.get('id') if isinstance(c, dict) else None
            if len(ids) >= CAP_MAX or not isinstance(cid, str) or not CAP_ID.fullmatch(cid) or c.get('plan') == 'retiré':
                continue
            ids.add(cid)
            if fn.get('bloc') in late:
                delayed.add(cid)
    return ids, delayed


def clean_caps(m, ids):
    """Les températures lues du fichier : { id: { heat, comment?, at? } } aux règles ; un id hors de la liste fermée (si on l'a) ou de la forme est écarté."""
    out = {}
    if not isinstance(m, dict):
        return out
    for k, v in list(m.items())[:CAP_MAX * 2]:
        if not isinstance(k, str) or not CAP_ID.fullmatch(k) or (ids is not None and k not in ids) or not isinstance(v, dict) or v.get('heat') not in HEATS:
            continue
        e = {'heat': v['heat']}
        cm = comment_of(v.get('comment'))
        if cm:
            e['comment'] = cm
        if iso(v.get('at')):
            e['at'] = v['at']
        out[k] = e
    return out


def read_file(path, stones, ids=None):
    """(items, dropped, exists, updated, caps, readable) du fichier de priorités ; rien d'un fichier absent, trop gros, illisible ou d'un autre schéma (`readable` faux : une écriture le refuse, elle ne
    repart pas de zéro sur un fichier existant qu'on n'a pas pu lire). `ids` : la liste fermée des capacités (None : seule la forme compte)."""
    try:
        if os.path.getsize(path) > FILE_MAX:
            return {}, 0, True, '', {}, False
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
    except FileNotFoundError:
        return {}, 0, False, '', {}, True
    except (OSError, ValueError, RecursionError, MemoryError):
        return {}, 0, True, '', {}, False
    if not isinstance(d, dict) or d.get('schema') != SCHEMA:
        return {}, 0, True, '', {}, False
    items, dropped = clean(d.get('items'), stones)
    return items, dropped, True, iso(d.get('updated')), clean_caps(d.get('caps'), ids), True


def write(path, items, caps, job, action, extra=None):
    """Écrit le fichier (un .tmp, puis un remplacement) : les entrées triées par rang, les capacités par identifiant ; rend le résultat de l'action."""
    order = sorted(items, key=lambda k: (items[k].get('rank', MAX_RANK + 1), k))
    doc = {'schema': SCHEMA, 'updated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'items': {k: items[k] for k in order}}
    if caps:
        doc['caps'] = {k: caps[k] for k in sorted(caps)}
    text = json.dumps(doc, ensure_ascii=False, indent=1) + '\n'
    if len(text.encode('utf-8', 'replace')) > FILE_MAX:   # ce que l'écriture pose, le lecteur doit pouvoir le lire : au-delà de la limite, rien ne s'écrit et la raison est dite
        return {'ok': False, 'action': action, 'reason': 'too-big'}
    tmp = path + '.tmp'
    try:
        if os.path.lexists(tmp):   # un .tmp posé comme lien ne serait pas suivi : il est ôté, le fichier est créé en exclusif
            os.remove(tmp)
        with open(tmp, 'x', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.replace(tmp, path)
    except (OSError, UnicodeEncodeError):
        return {'ok': False, 'action': action, 'reason': 'failed'}
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    job.log(f'priorités : {len(items)} entrée(s), {len(caps)} capacité(s)')
    return dict({'ok': True, 'action': action, 'count': len(items), 'updated': doc['updated']}, **(extra or {}))


def comment_arg(args):
    """(commentaire nettoyé, refus) d'une action : un commentaire de plus de 1 000 signes (une fois nettoyé) est refusé, jamais coupé ; absent : ''."""
    if 'comment' not in args:
        return '', None
    raw = strip_hidden(args['comment']).strip()
    return (raw, None) if len(raw) <= COMMENT_MAX else ('', 'bad-comment')


def priorities(job, args, ctx):
    """Verbe roadmap/priorities (voir l'en-tête) : lire, remplacer les priorités, poser la température d'une capacité (`heat`), l'amendement d'une fiche (`amend`)."""
    root = (ctx or {}).get('root') or ROOT
    org = os.path.join(root, 'organisation')
    act = args['action']
    if not os.path.isdir(org):
        return {'ok': False, 'action': act, 'reason': 'no-organisation'}
    path = os.path.join(org, FILE)
    stones = milestones(root)
    cap = capacities(root)
    items, dropped, exists, updated, caps, readable = read_file(path, stones, cap[0] if cap else None)
    if act == 'get':
        return {'ok': True, 'action': 'get', 'schema': SCHEMA, 'updated': updated, 'items': items, 'dropped': dropped, 'exists': exists, 'caps': caps}
    if not readable:   # le fichier existe et n'a pas pu être lu (trop gros, abîmé, d'un autre schéma) : aucune écriture ne le remplace en silence
        return {'ok': False, 'action': act, 'reason': 'bad-file'}
    if act == 'set':
        bad = [k for k, v in args['items'].items() if not ID.fullmatch(k) or entry(v, stones) is None]
        if bad:
            return {'ok': False, 'action': 'set', 'reason': 'bad-items', 'bad': bad[:BAD_MAX]}
        new = {k: entry(v, stones) for k, v in args['items'].items()}
        for k, old in items.items():    # les amendements des fiches ne sont pas ceux de ce verbe : ils restent
            if 'comment' in old:
                new[k] = dict(new.get(k, {}), **{x: old[x] for x in ('comment', 'at') if x in old})
        if len(new) > MAX_ITEMS:
            return {'ok': False, 'action': 'set', 'reason': 'bad-items', 'bad': []}
        return write(path, new, caps, job, 'set')
    comment, refused = comment_arg(args)
    if refused:
        return {'ok': False, 'action': act, 'reason': refused}
    now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    if act == 'amend':
        if not ID.fullmatch(args['id']):
            return {'ok': False, 'action': 'amend', 'reason': 'bad-id'}
        e = {x: v for x, v in items.get(args['id'], {}).items() if x not in ('comment', 'at')}
        if comment:
            e.update(comment=comment, at=now)
        new = {k: v for k, v in items.items() if k != args['id']}
        if e:
            new[args['id']] = e
        if len(new) > MAX_ITEMS:
            return {'ok': False, 'action': 'amend', 'reason': 'too-many'}
        return write(path, new, caps, job, 'amend')
    # heat : la liste fermée des capacités est celle du fichier de l'organisation ; sans elle, rien ne s'écrit
    if cap is None:
        return {'ok': False, 'action': 'heat', 'reason': 'no-capacities'}
    ids, delayed = cap
    if args['id'] not in ids:
        return {'ok': False, 'action': 'heat', 'reason': 'bad-id'}
    if args['heat'] not in HEATS:
        return {'ok': False, 'action': 'heat', 'reason': 'bad-heat'}
    if args['heat'] == 'chaud':
        if args['id'] in delayed:
            return {'ok': False, 'action': 'heat', 'reason': 'delayed'}
        if sum(1 for k, v in caps.items() if v['heat'] == 'chaud' and k != args['id']) >= MAX_HOT:
            return {'ok': False, 'action': 'heat', 'reason': 'too-hot'}
    e = {'heat': args['heat'], 'at': now}
    if comment:
        e['comment'] = comment
    caps = dict(caps, **{args['id']: e})
    return write(path, items, caps, job, 'heat', {'hot': sum(1 for v in caps.values() if v['heat'] == 'chaud')})


VERBS = {
    ('roadmap', 'priorities'): (priorities, check),
}
