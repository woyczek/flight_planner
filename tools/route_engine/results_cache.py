"""Le cache des RÉSULTATS du calcul de route, sur le poste (SOG-0296, refus de l'utilisateur du 13 novembre 2026 : « oui, il faut garder un cache, qui périme uniquement au changement d'airac, ou s'il passe par les nats »).

Le contexte chargé (plan.context) évite de relire la base ; il ne dispense PAS de chercher la route : mesuré sur LFOE → KDEN, forme de l'écran de Carburant (`alternatives`, `proposals`), contexte réutilisé :
26 s à chaque demande, la même demande refaite coûtait autant. Ici le RÉSULTAT d'une demande est gardé : une demande identique (départ, arrivée, niveau, date, pistes, points imposés, options : TOUS les champs de la demande)
rend le résultat gardé, avec `cache: { hit, computedAt, until }` pour que l'écran dise « du cache, calculé à … ».

Ce qui le périme : (1) un fichier de la base qui change (sia/base, proc, la couche NAT, les deux classeurs RAD et FRA : l'empreinte de plan.fingerprint, qui change à un changement d'AIRAC, une base reconstruite, une
procédure relue, un classeur importé, un nouveau message NAT) ; (2) le code du moteur qui change (un lanceur mis à jour ne rend pas un résultat de l'ancien code) ; (3) une route PAR LES NAT : la fin du jour UTC du calcul
(les tracks changent chaque jour : `until`). Rien d'autre : pas de durée fixe. Un résultat qui n'est pas `ok` n'est jamais gardé.

La fenêtre (route_engine/clock.py) : quand le calcul dit `window: { from, until }` (le même résultat pour tout départ dans [from, until[),
l'entrée est rangée SANS la minute de la demande (free_key) avec `from` et `until` ; elle n'est servie qu'à un départ demandé dans
[from, until[ et tant que l'heure du poste est avant `until`. Sans fenêtre (inconnue, ou une demande sans heure), la clé garde tous les
champs, la minute comprise, comme avant (lookup, keep).

Où : data/local/route-cache/<empreinte de la demande>.json (le dossier local du poste : jamais synchronisé ni publié), 64 fichiers au plus (les plus anciens partent), 4 Mo au plus chacun, écriture atomique. Un fichier de ce
dossier est une entrée non fiable : taille bornée, JSON seulement, version, clé, empreinte et échéance vérifiées, sinon ignoré (le calcul est refait). Bibliothèque standard."""
import datetime as dt
import hashlib
import json
import math
import os
import re

import safe_json

VERSION = 2                        # 2 : la fenêtre ; une entrée de la version 1 (sans fenêtre) n'est jamais relue
ENABLED = True                    # les essais du CONTEXTE (K238) le coupent : sans cela le second appel ne demanderait même pas le contexte
MAX_FILES = 64
MAX_BYTES = 4_000_000
MAX_DEPTH = 32                     # un résultat honnête est peu imbriqué ; un fichier plus profond est refusé (audit 205)
ENTRY = re.compile(r'[0-9a-f]{64}\.(?:json|tmp)')      # les seuls noms que ce dossier écrit : prune() ne touche à aucun autre fichier
FOLDER = ('local', 'route-cache')
LEVEL_KIND = 'levels'              # SOG-0586 (Auto 2) : les entrées PAR NIVEAU de route/levels : un dossier à part, borné à part (12 entrées par clic ne font jamais partir les entrées d'un calcul entier)
LEVEL_LIMITS = (256, 200_000)      # (fichiers au plus, octets au plus chacun) d'une entrée par niveau
_HERE = os.path.dirname(os.path.abspath(__file__))
_STAMP = {}


def _kind(kind):
    """SOG-0586 : les deux seules sortes d'entrée (celle d'un appel entier, celle d'un niveau) ; toute autre est refusée (jamais un morceau de chemin venu d'ailleurs)."""
    if kind not in (None, LEVEL_KIND):
        raise ValueError("sorte d'entrée inconnue")
    return kind


def limits(kind=None):
    """(fichiers au plus, octets au plus chacun) du dossier de cette sorte d'entrée (lus à chaque appel : les essais les changent)."""
    return (MAX_FILES, MAX_BYTES) if _kind(kind) is None else LEVEL_LIMITS


def folder(data, kind=None):
    return os.path.join(str(data), *FOLDER, *([_kind(kind)] if kind else []))


def code_stamp():
    """Une empreinte du code du moteur (nom, date, taille de ses .py) : un lanceur mis à jour ne rend pas un résultat de l'ancien code."""
    if 'v' not in _STAMP:
        items = []
        for e in sorted(os.scandir(_HERE), key=lambda e: e.name):
            if e.name.endswith('.py') and e.is_file():
                st = e.stat()
                items.append((e.name, st.st_mtime_ns, st.st_size))
        _STAMP['v'] = hashlib.sha1(repr(items).encode()).hexdigest()
    return _STAMP['v']


def signature(data, rad_file, fra_file, args=None):
    """L'empreinte de ce dont le résultat dépend : les fichiers de la base (plan.fingerprint, sur ces chemins) et le code du moteur.
    Avec la demande (`args`, celle de route/compute ou de route/levels) : proc/ n'y entre que par les fichiers des terrains de CETTE demande
    (proc_stamp) — le moteur ne lit les procédures que du départ et de l'arrivée (procedures.Catalog.prepare) ; la lecture des procédures
    d'un autre terrain (une fiche ouverte, un clic) ne périme plus les routes gardées (le relais et l'ergonome, 23 déc. 2026 ; SOG-0524,
    SOG-0475 : « la route est censée être en cache »). Sans `args` : tout proc/, comme avant."""
    from route_engine import plan, engine, fra
    with plan.SOLVER_LOCK:      # les fichiers du moteur posés et rendus sous le verrou des calculs : la préparation du contexte (plan.warm) lit à côté d'un travail
        old = engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE
        engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = data, rad_file, fra_file
        try:
            if args is None:
                return plan.fingerprint() + code_stamp()
            return plan.fingerprint(proc=False) + plan.proc_stamp(data, aerodromes(args)) + code_stamp()
        finally:
            engine.DATA_DIR, engine.RAD_FILE, fra.FRA_FILE = old


AERODROME = re.compile(r'[A-Z0-9]{4}', re.A)      # un code OACI : quatre lettres ou chiffres ASCII, jamais un séparateur ni « .. » : le nom d'un fichier est construit ici, jamais pris de la demande


def aerodromes(args):
    """Les terrains dont le calcul peut lire les procédures (procedures.Catalog.prepare : le départ et l'arrivée, jamais un autre) : adep / adest
    (la forme de l'écran), dep / arr (celle du moteur) et, d'un texte de route (`route`), les mots des deux bouts — le moteur prend pour départ et
    arrivée les terrains des deux bouts du texte (plan.py), le second mot quand le premier est un groupe de vitesse et de niveau (N0450F350) ; un
    mot « POINT/Fnnn » est le point POINT. Cinq au plus, chacun un code OACI ; jamais un chemin ni un nom de fichier pris de la demande."""
    out = set()
    if not isinstance(args, dict):
        return []
    picked = [args.get(k) for k in ('adep', 'adest', 'dep', 'arr')]
    text = args.get('route')
    if isinstance(text, str):
        words = [w.split('/')[0] for w in text.upper().split()]
        picked += words[:2] + words[-1:]
    for v in picked:
        if isinstance(v, str) and AERODROME.fullmatch(v.strip().upper()):
            out.add(v.strip().upper())
    return sorted(out)


def key(args):
    """L'empreinte de la demande : TOUS ses champs, ordonnés (une demande qui diffère d'un champ est une autre demande)."""
    return hashlib.sha256(json.dumps(args, sort_keys=True, separators=(',', ':'), ensure_ascii=True, default=str).encode()).hexdigest()


def free_key(args):
    """L'empreinte d'une demande SANS sa date, dans un espace à part (`window`) : jamais celle d'une demande sans fenêtre."""
    return key({**{k: v for k, v in args.items() if k != 'date'}, 'window': True})


def instant_of(args):
    """L'instant de départ de la demande (datetime naïf UTC), ou None quand elle ne donne pas d'heure (une date seule, rien)."""
    text = args.get('date') if isinstance(args, dict) else None
    if not isinstance(text, str) or len(text) <= 10:
        return None
    try:
        t = dt.datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        return None
    return t.astimezone(dt.timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def _instant(text):
    """Un instant écrit par ce module (« AAAA-MM-JJTHH:MM:SSZ ») en datetime naïf UTC, ou None."""
    try:
        return dt.datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ') if isinstance(text, str) else None
    except ValueError:
        return None


def lookup(data, args, sig, now=None):
    """(résultat, méta) gardé pour cette demande, ou None : d'abord l'entrée à fenêtre (sans la minute), servie seulement si le départ
    demandé est dans [from, until[ ; sinon l'entrée de la demande entière (avec la minute). Une demande illisible : None (calculée)."""
    try:
        whole = key(args)
        free = free_key(args)
    except (TypeError, ValueError):
        return None
    at = instant_of(args)
    if at is not None:
        hit = load(data, free, sig, now, at=at, windowed=True)
        if hit:
            return restamp(hit[0], args, _instant(hit[1].get('from')), at), hit[1]
    return load(data, whole, sig, now)


def restamp(res, args, made, at):
    """Un résultat servi à un autre instant de sa fenêtre porte l'heure DEMANDÉE, jamais celle de son calcul (l'ergonome, 20/12) :
    `request.date` (la demande telle qu'écrite), `date` de chaque route et sa ligne du compte rendu (« · 2026-12-20T14:20Z · »,
    engine.report), `window.from`. Les autres heures absolues d'un résultat ne suivent pas le départ (validité d'une route NAT,
    horaires des règles, cycles) ; celles des vols par sections n'arrivent jamais ici (leur fenêtre est inconnue)."""
    if made is None or made == at:
        return res
    old, new = made.strftime('%Y-%m-%dT%H:%MZ'), at.strftime('%Y-%m-%dT%H:%MZ')
    stack = [res]
    while stack:
        d = stack.pop()
        if isinstance(d, list):
            stack.extend(d)
            continue
        if not isinstance(d, dict):
            continue
        for k, v in d.items():
            if k == 'request' and isinstance(v, dict) and 'date' in v:
                v['date'] = args.get('date')
            elif k == 'date' and v == old:
                d[k] = new
            elif k == 'report' and isinstance(v, str):
                d[k] = v.replace(f' · {old} · ', f' · {new} · ')
            elif k == 'window' and isinstance(v, dict) and 'from' in v:
                v['from'] = _iso(at.replace(tzinfo=dt.timezone.utc))
            if isinstance(v, (dict, list)):
                stack.append(v)
    return res


def keep(data, args, sig, res, now=None):
    """Garde un résultat `ok` : sous free_key avec sa fenêtre quand le calcul la dit pour CE départ, sinon sous la clé entière ;
    rend la méta de store (ou None). La fenêtre : `window` de la forme de l'écran (view.to_view), `plan.window` de celle du moteur."""
    if not isinstance(res, dict):
        return None
    at, w = instant_of(args), res.get('window') or (res.get('plan') if isinstance(res.get('plan'), dict) else {}).get('window')      # l'écran, ou le moteur
    start, end = (_instant(w.get('from')), _instant(w.get('until'))) if isinstance(w, dict) else (None, None)
    try:
        if at is not None and start == at and end is not None and end > at:
            now = now or dt.datetime.now(dt.timezone.utc)
            nat = until_of(res, now)
            until = min(_iso(end.replace(tzinfo=dt.timezone.utc)), nat) if nat else _iso(end.replace(tzinfo=dt.timezone.utc))
            return store(data, free_key(args), sig, res, now, until=until, start=_iso(start.replace(tzinfo=dt.timezone.utc)))
        if not args.get('date'):      # sans date, le vol est « aujourd'hui » : jamais servi le lendemain
            now = now or dt.datetime.now(dt.timezone.utc)
            day = _iso(dt.datetime.combine(now.astimezone(dt.timezone.utc).date() + dt.timedelta(days=1), dt.time(), dt.timezone.utc))
            nat = until_of(res, now)
            return store(data, key(args), sig, res, now, until=min(day, nat) if nat else day)
        return store(data, key(args), sig, res, now)
    except (TypeError, ValueError):
        return None


def uses_nat(res):
    """Le résultat passe-t-il par une route NAT ? (une alternative ou un tronçon marqué `nat`)"""
    if not isinstance(res, dict):
        return False
    alts = res.get('alternatives') or []
    segs = list(res.get('segments') or []) + [s for a in alts if isinstance(a, dict) for s in (a.get('segments') or [])]
    return any(isinstance(a, dict) and a.get('nat') for a in alts) or any(isinstance(s, dict) and s.get('nat') for s in segs)


def _iso(t):
    return t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def until_of(res, now):
    """L'échéance : la fin du jour UTC pour une route par les NAT, sinon None (le changement de la base ou du code)."""
    if not uses_nat(res):
        return None
    return _iso((now + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0))


def _sound(doc):
    """Le document est-il sain ? profondeur ≤ MAX_DEPTH et AUCUN nombre non fini (NaN, Infinity, 1e999 : un fichier compilé n'en porte jamais ; renvoyé au navigateur il casserait le JSON). Parcours itératif : jamais de récursion sur un fichier hostile."""
    stack = [(doc, 1)]
    while stack:
        v, d = stack.pop()
        if d > MAX_DEPTH:
            return False
        if isinstance(v, float) and not math.isfinite(v):
            return False
        if isinstance(v, dict):
            stack.extend((x, d + 1) for x in v.values())
        elif isinstance(v, list):
            stack.extend((x, d + 1) for x in v)
    return True


def load(data, k, sig, now=None, kind=None, at=None, windowed=False):
    """(résultat, { computedAt, until }) gardé pour cette demande, ou None : fichier absent, trop gros, illisible, d'une autre version, d'une autre empreinte, échu.
    Une entrée à fenêtre (`from`) n'est servie qu'à un départ `at` dans [from, until[ ; jamais sans `at`. `windowed` (la clé libre) : une
    entrée sans `from` n'y est jamais servie."""
    if not ENABLED:
        return None
    now = now or dt.datetime.now(dt.timezone.utc)
    path = os.path.join(folder(data, kind), k + '.json')
    doc, why = safe_json.read(path, limits(kind)[1], encoding='utf-8')          # absent, trop gros, très imbriqué (audit 205), NaN / Infinity : un fichier illisible, le calcul est refait
    if why:
        return None
    if not _sound(doc) or not isinstance(doc, dict) or doc.get('version') != VERSION or doc.get('key') != k or doc.get('sig') != sig or not isinstance(doc.get('result'), dict) or doc['result'].get('ok') is not True:
        return None
    computed, until, start = doc.get('computedAt'), doc.get('until'), doc.get('from')
    if not isinstance(computed, str) or (until is not None and (not isinstance(until, str) or until <= _iso(now))):
        return None
    if windowed and start is None:      # la clé libre ne garde que des entrées à fenêtre (keep écrit toujours `from`)
        return None
    if start is not None:      # une entrée à fenêtre : le départ demandé doit être dedans
        lo, hi = _instant(start), _instant(until)
        if at is None or lo is None or hi is None or not lo <= at < hi:
            return None
    try:
        os.utime(path)                                   # le plus récemment utilisé reste
    except OSError:
        pass
    return doc['result'], {'computedAt': computed, 'until': until, **({'from': start} if start is not None else {})}


def day_end(now=None):
    """SOG-0557 : la fin du jour UTC de `now` (l'échéance d'un résultat qui peut dépendre des routes NAT du jour sans le dire : route/levels)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    return _iso((now + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0))


def store(data, k, sig, res, now=None, until=None, kind=None, start=None):
    """Garde un résultat `ok` ; rend { computedAt, until } (rien d'écrit pour un échec, un résultat trop gros ou un dossier non inscriptible).
    `start` : le début de la fenêtre d'une entrée sans la minute (keep) ; écrit `from`."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if not ENABLED or not isinstance(res, dict) or res.get('ok') is not True:
        return None
    meta = {'computedAt': _iso(now), 'until': until if until is not None else until_of(res, now), **({'from': start} if start else {})}
    try:
        raw = json.dumps({'version': VERSION, 'key': k, 'sig': sig, **meta, 'result': res}, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
        if len(raw) > limits(kind)[1]:
            return meta
        d = folder(data, kind)
        os.makedirs(d, exist_ok=True)
        tmp = os.path.join(d, k + '.tmp')
        with open(tmp, 'wb') as f:
            f.write(raw)
        os.replace(tmp, os.path.join(d, k + '.json'))
        prune(d, limits(kind)[0])
    except (OSError, ValueError, TypeError):
        pass
    return meta


def prune(d, limit=None):
    """Au plus MAX_FILES entrées : les moins récemment utilisées partent ; les restes d'écriture (.tmp) aussi."""
    try:
        files = sorted((e for e in os.scandir(d) if e.is_file(follow_symlinks=False) and ENTRY.fullmatch(e.name)), key=lambda e: e.stat().st_mtime)
    except OSError:
        return
    for e in files:
        if e.name.endswith('.tmp') or len(files) > (MAX_FILES if limit is None else limit):
            try:
                os.remove(e.path)
            except OSError:
                continue
            if not e.name.endswith('.tmp'):
                files = [x for x in files if x.path != e.path]
