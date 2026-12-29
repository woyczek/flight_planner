"""Le réseau X-Plane d'UNE zone, servi à la Carte du poste (29 déc. 2026, l'ergonome : « points et voies X-Plane sur la Carte », A).

`GET /__setup/xplane/net?zone=aa` — ce poste seulement (la route est `poste`, jamais le relais ni un appareil du réseau local) — lit `data/local/xplane/net_<cycle>.json` (écrit par `xplane/build`, jamais publié, jamais
synchronisé, jamais servi tel quel) et rend les points et les tronçons de la zone demandée, en tableaux courts, ou une raison fermée. Rien n'est écrit, aucune requête, aucun chemin dit.

Ce que la page reçoit : { ok: True, zone, cycle, source: 'xplane', official: False, boxes, points: [[id, type, lat, lon]], airways: [[route, de, lat, lon, vers, lat, lon, bas, haut, sens]], truncated? }.
Conditions de l'ergonome : la zone n'est servie QUE tant qu'elle n'a pas de réseau officiel (la même définition que celle qui a fait lire X-Plane : `regen.xplane.without_network`, relue à chaque demande) : jamais
mêlés à des officiels dans la même zone ; la coche « personnel » du lanceur est exigée à chaque demande (retirée : plus rien n'est servi) ; la réponse est bornée (MAX_POINTS, MAX_LEGS), la coupe est dite (`truncated`).
Raisons (`ok: False`) : `bad-zone` (400 : une seule zone, deux lettres), `not-personal`, `no-net` (aucun réseau lu), `no-zone` (cette zone n'y est pas), `official` (la zone a maintenant un réseau officiel).
Bibliothèque standard seulement."""
import re
import urllib.parse

import personal_use
import xplane_net

ZONE = re.compile(r'[a-z]{2}\Z')
MAX_POINTS = 50_000      # ce que le fichier tient déjà au plus par zone (xplane_net.MAX_POINTS)
MAX_LEGS = 60_000      # les tronçons servis au plus (le fichier en tient jusqu'à 400 000, toutes zones) : la coupe est dite
BOUND = (int, float)


def _num(x):
    return isinstance(x, BOUND) and not isinstance(x, bool) and x == x and abs(x) != float('inf')


def _pos(p):
    return isinstance(p, dict) and isinstance(p.get('id'), str) and _num(p.get('lat')) and _num(p.get('lon'))


def answer(data, root, path):
    """(corps, statut) de `GET /__setup/xplane/net?zone=aa` ; jamais d'exception."""
    try:
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
        zones = q.get('zone') or []
        if set(q) - {'zone'} or len(zones) != 1 or not ZONE.match(zones[0]):
            return {'ok': False, 'reason': 'bad-zone'}, 400
        zone = zones[0]
        if not personal_use.certified(data):
            return {'ok': False, 'reason': 'not-personal'}, 200
        net = xplane_net.net_of(data)
        if net is None:
            return {'ok': False, 'reason': 'no-net'}, 200
        box = net['zones'].get(zone)
        if not isinstance(box, dict):
            return {'ok': False, 'reason': 'no-zone'}, 200
        from regen import xplane as XP
        boxes = XP._boxes(root)
        if zone not in XP.without_network(data, {zone: boxes[zone]} if zone in boxes else {}):
            return {'ok': False, 'reason': 'official'}, 200
        pts = [x for x in (box.get('points') or [])[:MAX_POINTS] if _pos(x) and isinstance(x.get('type'), str)]
        legs, cut = [], False
        for w in box.get('airways') or []:
            if not (isinstance(w, dict) and isinstance(w.get('route'), str) and _pos(w.get('a')) and _pos(w.get('b')) and _num(w.get('lower')) and _num(w.get('upper')) and w.get('dir') in ('F', 'B', 'FB')):
                continue
            if len(legs) >= MAX_LEGS:
                cut = True
                break
            legs.append([w['route'], w['a']['id'], w['a']['lat'], w['a']['lon'], w['b']['id'], w['b']['lat'], w['b']['lon'], w['lower'], w['upper'], w['dir']])
        out = {'ok': True, 'zone': zone, 'cycle': net.get('cycle') if isinstance(net.get('cycle'), (str, type(None))) else None, 'source': 'xplane', 'official': False,
               'boxes': [b for b in (box.get('boxes') or []) if isinstance(b, list) and len(b) == 4 and all(_num(v) for v in b)],
               'points': [[x['id'], x['type'], x['lat'], x['lon']] for x in pts], 'airways': legs}
        if cut:
            out['truncated'] = True
        return out, 200
    except Exception:  # noqa: BLE001 — une lecture facultative ne fait jamais tomber le lanceur
        return {'ok': False, 'reason': 'failed'}, 200
