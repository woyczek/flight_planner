"""Le réseau X-Plane d'UNE zone, servi à la Carte du poste (29 déc. 2026, l'ergonome : « points et voies X-Plane sur la Carte », A).

`GET /__setup/xplane/net?zone=aa` — ce poste seulement (la route est `poste`, jamais le relais ni un appareil du réseau local) — lit `data/local/xplane/net_<cycle>.json` (écrit par `xplane/build`, jamais publié, jamais
synchronisé, jamais servi tel quel) et rend les points et les tronçons de la zone demandée, en tableaux courts, ou une raison fermée. Rien n'est écrit, aucune requête, aucun chemin dit.

Ce que la page reçoit : { ok: True, zone, cycle, source: 'xplane', official: False, boxes, points: [[id, type, lat, lon]], airways: [[route, de, lat, lon, vers, lat, lon, bas, haut, sens]], truncated? }.
Conditions de l'ergonome : la zone n'est servie QUE tant qu'elle n'a pas de réseau officiel (la même définition que celle qui a fait lire X-Plane : `regen.xplane.without_network`, relue à chaque demande) : jamais
mêlés à des officiels dans la même zone ; la coche « personnel » du lanceur est exigée à chaque demande, et si elle liste ses sources elle doit nommer `xplane` (retirée : plus rien n'est servi) ; le fichier n'est relu qu'à son changement (une lecture à la fois, huit réponses gardées) ; la réponse est bornée (MAX_POINTS, MAX_LEGS), la coupe est dite (`truncated`).
Raisons (`ok: False`) : `bad-zone` (400 : une seule zone, deux lettres), `not-personal`, `no-net` (aucun réseau lu), `no-zone` (cette zone n'y est pas), `official` (la zone a maintenant un réseau officiel).
Bibliothèque standard seulement."""
import os
import re
import threading
import time
import urllib.parse

import personal_use
import xplane_net

ZONE = re.compile(r'[a-z]{2}\Z')
MAX_POINTS = 50_000      # ce que le fichier tient déjà au plus par zone (xplane_net.MAX_POINTS)
MAX_LEGS = 60_000      # les tronçons servis au plus (le fichier en tient jusqu'à 400 000, toutes zones) : la coupe est dite
BOUND = (int, float)
TYPES = ('FIX', 'VOR', 'NDB')      # what `xplane_net.parse_navs` writes: any other type is skipped
CYCLE = re.compile(r'(?:\d{4}|xxxx)\Z', re.A)
KEEP = 8      # the answers kept in memory (one per zone asked, the Map asks a few at a time)
_LOCK = threading.Lock()      # ONE read at a time: a page elsewhere may ask as often as it likes (it cannot read the answer), the file is read once per change
MAX_BOXES = 32      # the boxes of a zone served at most (Sécurisation R2)
MAX_ZONES = 300      # the zones listed at most
_KEPT = {}      # (name, size, mtime_ns of the file of the network, zone) -> the answer


def _num(x):
    return isinstance(x, BOUND) and not isinstance(x, bool) and x == x and abs(x) != float('inf')


def _pos(p):
    return isinstance(p, dict) and isinstance(p.get('id'), str) and bool(xplane_net.IDENT.match(p['id'])) and _num(p.get('lat')) and _num(p.get('lon'))      # an identifier of the shape the writer keeps (Sécurisation R1, 29 Dec 2026): a hostile file does not make the page carry long strings


def _sig(data):
    """(name, size, mtime_ns) of the file of the network, or None: a change of the file is a new key."""
    folder = os.path.join(data, 'local', 'xplane')
    names = sorted(n for n in os.listdir(folder) if xplane_net.NET.fullmatch(n))
    if not names:
        return None
    st = os.stat(os.path.join(folder, names[-1]))
    return (names[-1], st.st_size, st.st_mtime_ns)


def _make(data, zone):
    """(answer, 200) for the zone from the file of the network (read once per change of the file), `no-net` or `no-zone` ; raises on a read that fails (the caller says `failed` and keeps nothing)."""
    net = xplane_net.net_of(data)
    if net is None:
        return {'ok': False, 'reason': 'no-net'}, 200
    box = net['zones'].get(zone)
    if not isinstance(box, dict):
        return {'ok': False, 'reason': 'no-zone'}, 200
    pts = [x for x in (box.get('points') or [])[:MAX_POINTS] if _pos(x) and x.get('type') in TYPES]
    legs, cut = [], False
    for w in box.get('airways') or []:
        if not (isinstance(w, dict) and isinstance(w.get('route'), str) and xplane_net.ROUTE.match(w['route']) and _pos(w.get('a')) and _pos(w.get('b')) and _num(w.get('lower')) and _num(w.get('upper')) and w.get('dir') in ('F', 'B', 'FB')):
            continue
        if len(legs) >= MAX_LEGS:
            cut = True
            break
        legs.append([w['route'], w['a']['id'], w['a']['lat'], w['a']['lon'], w['b']['id'], w['b']['lat'], w['b']['lon'], w['lower'], w['upper'], w['dir']])
    cycle = net.get('cycle')
    out = {'ok': True, 'zone': zone, 'cycle': cycle if isinstance(cycle, str) and CYCLE.match(cycle) else None, 'source': 'xplane', 'official': False,
           'boxes': [b for b in (box.get('boxes') or []) if isinstance(b, list) and len(b) == 4 and all(_num(v) for v in b)][:MAX_BOXES],
           'points': [[x['id'], x['type'], x['lat'], x['lon']] for x in pts], 'airways': legs}
    if cut:
        out['truncated'] = True
    return out, 200


def _listing(data, root):
    """(answer, 200): the zones that can be served now, `{ ok, zones: [{ zone, boxes }] }`, sorted: the zones the network of X-Plane carries AND that have no official network (the same definition as the read, judged again here). The Map crosses them with its view and asks the zones it needs, one by one."""
    net = xplane_net.net_of(data)
    if net is None:
        return {'ok': False, 'reason': 'no-net'}, 200
    from regen import xplane as XP
    known = XP._boxes(root)
    mine = {z: b for z, b in known.items() if isinstance(net['zones'].get(z), dict)}
    out = []
    for z in XP.without_network(data, mine)[:MAX_ZONES]:
        box = net['zones'].get(z)
        boxes = [b for b in (box.get('boxes') if isinstance(box, dict) else None) or [] if isinstance(b, list) and len(b) == 4 and all(_num(x) for x in b)][:MAX_BOXES]
        out.append({'zone': z, 'boxes': boxes})
    return {'ok': True, 'zones': out}, 200


def answer(data, root, path):
    """(body, status) of `GET /__setup/xplane/net?zone=aa` (one zone) or `GET /__setup/xplane/net` with no query (the list of the zones that can be served); never an exception."""
    try:
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
        zones = q.get('zone') or []
        listing = not urllib.parse.urlsplit(path).query
        if not listing and (set(q) - {'zone'} or len(zones) != 1 or not ZONE.match(zones[0])):
            return {'ok': False, 'reason': 'bad-zone'}, 400
        zone = '*' if listing else zones[0]
        stamp = (int(time.monotonic() // 60),) if listing else ()      # the list is made again every minute (the verdict `official` moves with the base); a zone is judged at each call
        cert = personal_use.read(data)
        if not cert['certified'] or cert.get('sources') is not None and 'xplane' not in cert['sources']:      # SOG-0883 (Sécurisation C1, 29 Dec 2026): a certification that lists its sources without `xplane` does not cover it, as for the chain
            return {'ok': False, 'reason': 'not-personal'}, 200
        try:
            sig = _sig(data)
        except OSError:
            sig = None
        if sig is None:
            return {'ok': False, 'reason': 'no-net'}, 200
        with _LOCK:
            hit = _KEPT.get(sig + (zone,) + stamp)
            if hit is None:
                hit = _listing(data, root) if listing else _make(data, zone)
                for old in [k for k in _KEPT if k[:3] != sig or listing and k[3] == '*' and k != sig + (zone,) + stamp]:      # the file changed: what was kept of the old one goes; so do the lists of the minutes gone (Sécurisation R1: they would push the answers of the zones out of the eight)
                    del _KEPT[old]
                while len(_KEPT) >= KEEP:
                    del _KEPT[next(iter(_KEPT))]
                _KEPT[sig + (zone,) + stamp] = hit
        if not hit[0].get('ok') or listing:      # the list was judged against the official zones when it was made (once per change of the file); a zone asked is judged at each call
            return hit
        from regen import xplane as XP
        boxes = XP._boxes(root)
        if zone not in XP.without_network(data, {zone: boxes[zone]} if zone in boxes else {}):      # judged again at each call: a zone that has an official network now is not served
            return {'ok': False, 'reason': 'official'}, 200
        return hit
    except Exception:  # noqa: BLE001 — an optional read never makes the launcher fall
        return {'ok': False, 'reason': 'failed'}, 200
