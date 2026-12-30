"""Verbe xplane/build (SOG-0474 suite ; Q-0108 : « les deux ») : le réseau de repli X-Plane (Navigraph) pour les États SANS réseau officiel et, SOG-0748, le sens des voies des États officiels qui n'en ont pas.

Le dossier d'X-Plane est celui que l'utilisateur a indiqué UNE fois (POST /__setup/xplane, data/local/xplane.json) ; il est REVALIDÉ ici (tools/xplane_net.check_folder : chemin absolu d'un lecteur local, ni UNC, ni « .. », ni lien ou
jonction ; trois fichiers à noms FIXES sous Custom Data/ ou Resources/default data/). La coche « usage personnel » est celle du LANCEUR. Le travail lit earth_fix.dat, earth_nav.dat et earth_awy.dat (200 Mo au plus, relus pendant la
lecture) et écrit SEULEMENT data/local/xplane/net_<cycle>.json : points et voies des zones sans réseau officiel (une zone sans source officielle déclarée ou dont rien n'est lu au dernier cycle : official.network_state, le fait du moteur) dans la région de route (REGION). Jamais publié, jamais
versionné, jamais dans data/ synchronisé ; aucune position n'est écrite ailleurs ni dite dans un message. Le nom du dossier de l'utilisateur ne sort jamais.

  xplane/build {} → { ok, zones: n, cycle, counts } ou { ok: False, reason } ; reason : not-personal, not-configured, missing, not-xplane, refused, unreadable, too-big, nothing, no-zones.
  xplane/build { zones: [aa, …] } (29 déc. 2026, le besoin d'un vol) : la même lecture LIMITÉE à ces zones (liste fermée de deux lettres, 40 au plus) parmi celles qui n'ont pas de réseau officiel, FONDUE dans le fichier du même cycle (`xplane_net.save(merge=True)`) ; une zone déjà lue à ce cycle n'est pas relue. `chain` : le même travail, dans le travail `base/update` d'un besoin (sans geste), en silence quand il n'y a rien à faire.
"""
import json
import os
import re
import time

import personal_use
import safe_json
import xplane_net
from route_engine import official

MIN_OFFICIAL = 20          # SOG-0748 SEULEMENT : un État dont moins de MIN_OFFICIAL tronçons portent un SENS lu n'a pas le sens (le repli le lui donne) ; le réseau officiel, lui, n'est plus un compte (official.network_state)
REGION = (-32.0, 24.0, 62.0, 75.0)      # (ouest, sud, est, nord) : la région que le moteur de route sert (Europe, Méditerranée, Atlantique Nord) : le repli ne lit pas le monde
ZONE = re.compile(r'[a-z]{2}\Z')
MAX_ZONE_FILE = 64 * 1024 * 1024


def _boxes(root):
    """{ zone : [[ouest, sud, est, nord], …] } de frame/aerodb/zones.js (généré par tools/build_aerodb_zones.py) ; {} sans lecture."""
    try:
        with open(os.path.join(root, 'frame', 'aerodb', 'zones.js'), encoding='utf-8') as f:
            text = f.read(8 * 1024 * 1024)
    except OSError:
        return {}
    m = re.search(r'window\.AERODB_ZONES\s*=\s*(\{.*\})\s*;?\s*\Z', text, re.S)
    if not m:
        return {}
    doc, why = safe_json.loads(m[1])
    if why or not isinstance(doc, dict):
        return {}
    return {z: v['b'] for z, v in doc.items() if ZONE.match(z) and isinstance(v, dict) and isinstance(v.get('b'), list)}


def _in_region(boxes):
    w, s, e, n = REGION
    return any(bw <= e and be >= w and bs <= n and bn >= s for bw, bs, be, bn in boxes if all(isinstance(x, (int, float)) for x in (bw, bs, be, bn)))


def without_network(data, boxes):
    """Les zones de la région de route que le réseau X-Plane doit porter : celles dont la base n'a pas de réseau officiel (official.network_state : aucune source officielle déclarée, ou aucun tronçon lu au dernier cycle ; un État qui publie douze voies a un réseau officiel de douze voies) et, SOG-0748, celles qui ont un réseau officiel mais dont moins de MIN_OFFICIAL tronçons portent un sens lu (`dir` : le repli leur donne le sens, jamais un second réseau : voir route_engine/xplane_fill.py) ; l'ordre des noms."""
    base = os.path.join(data, 'sia', 'base')
    out = []
    try:
        zones = sorted(n for n in os.listdir(base) if ZONE.match(n) and os.path.isdir(os.path.join(base, n)))
    except OSError:
        return out
    proven = official.nil_zones(data)      # SOG-0745 : une zone dont la source primaire PROUVE ses sections de routes NIL n'attend aucun repli
    for z in zones:
        if z not in boxes or not _in_region(boxes[z]) or z in proven:
            continue
        try:
            cycles = sorted(c for c in os.listdir(os.path.join(base, z)) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', c) and os.path.isdir(os.path.join(base, z, c)))
        except OSError:
            cycles = []
        n = k = 0
        for c in reversed(cycles):
            doc, why = safe_json.read(os.path.join(base, z, c, 'airways.json'), MAX_ZONE_FILE, encoding='utf-8')
            if not why:
                d = doc.get('data') if isinstance(doc, dict) else None
                n = len(d) if isinstance(d, list) else 0
                k = sum(1 for w in d if isinstance(w, dict) and w.get('dir') in ('F', 'B', 'FB')) if n else 0      # SOG-0748 : les tronçons dont le sens est lu
                break
        if official.network_state(z, n)[0] == 'absent' or k < MIN_OFFICIAL:      # 30 déc. 2026 : la MÊME définition du réseau officiel que le moteur, UN fait d'état (une source primaire déclarée annonce des voies ET au moins un tronçon par genres au dernier cycle), plus un compte ; les zones prouvées NIL sont déjà passées plus haut
            out.append(z)
    return out


MAX_ASKED = 40      # les zones d'un appel `{ zones }` : une liste fermée, jamais plus


def _asked(args, boxes):
    """Les zones d'un appel `{ zones }` : [a-z]{2}, connues de zones.js, sans doublon, 40 au plus ; None quand l'appel est `{}` (le geste : toutes les zones sans réseau officiel)."""
    if 'zones' not in args:
        return None
    return [z for z in dict.fromkeys(args['zones']) if z in boxes][:MAX_ASKED]


def build(job, args, ctx):
    """Verbe xplane/build."""
    data = ctx['data']
    if not personal_use.certified(data):
        return {'ok': False, 'reason': 'not-personal'}
    path = xplane_net.config_read(data)
    if not path:
        return {'ok': False, 'reason': 'not-configured'}
    ok, why = xplane_net.check_folder(path)
    if not ok:
        return {'ok': False, 'reason': {'missing': 'missing', 'no-files': 'not-xplane'}.get(why, 'refused')}
    root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    boxes = _boxes(root)
    zones = without_network(data, boxes)
    asked = _asked(args, boxes)
    if asked is not None:      # { zones } : seulement celles-là, fondues dans le fichier du cycle ; une zone déjà lue à ce cycle n'est pas relue
        zones = [z for z in zones if z in asked and z not in xplane_net.held_zones(data, xplane_net.read_cycle(path))]
    if not zones:
        return {'ok': False, 'reason': 'no-zones'}
    job.step('lecture du réseau', 0, 1, 'étapes')      # le mot de la pastille pendant ces secondes
    began = time.monotonic()
    net, why = xplane_net.build(path, zones, boxes, partial=asked is not None)
    if net is None:
        return {'ok': False, 'reason': {'no-files': 'not-xplane'}.get(why, why)}
    xplane_net.save(data, net, merge=asked is not None)
    job.step('réseau écrit', 1, 1, 'étapes')
    return {'ok': True, 'zones': len(net['zones']), 'cycle': net.get('cycle') or None, 'counts': net.get('counts'), 'seconds': round(time.monotonic() - began, 1)}      # la durée RÉELLE de la lecture, gardée pour qu'on la lise au premier usage réel (l'ergonome, 29 déc. 2026 : au-delà de dix secondes, le lot suivant est une table lue une fois par cycle d'X-Plane)


def chain(job, data, ctx, zones):
    """Le chaînage du besoin d'un vol (29 déc. 2026, l'ergonome) : à la fin d'un `base/update` SANS geste, la lecture du réseau X-Plane pour les zones de CE besoin qui n'ont pas de réseau officiel (celui de la base qui vient d'être construite : un réseau officiel tenu passe d'abord) et que le fichier du cycle d'X-Plane n'a pas déjà lues. Tout est silence quand il n'y a rien à faire : sans coche du lanceur, sans dossier réglé, dossier refusé ou illisible, zone déjà lue (zéro lecture des fichiers d'X-Plane). N'écrit que sous data/local/xplane/. JAMAIS une exception. Rend { zones: n, asked: n } quand la lecture a eu lieu, sinon None."""
    try:
        cert = personal_use.read(data)
        if not cert['certified'] or not isinstance(zones, list):
            return None
        if cert.get('sources') is not None and 'xplane' not in cert['sources']:      # SOG-0883 : une certification posée AVANT cette source ne la couvre pas : sa lecture attend le geste (Sécurisation, C1)
            return None
        path = xplane_net.config_read(data)
        if not path or not xplane_net.check_folder(path)[0]:
            return None
        asked = [z for z in dict.fromkeys(zones) if isinstance(z, str) and ZONE.match(z)][:MAX_ASKED]
        if not asked:
            return None
        res = build(job, {'zones': asked}, ctx)
        if not res.get('ok'):
            return None
        return {'zones': res['zones'], 'asked': len(asked), 'seconds': res.get('seconds')}
    except Exception as e:      # noqa: BLE001 — une lecture facultative ne fait jamais échouer la mise à jour d'un pays
        job.log(f'réseau X-Plane : non lu ({e.__class__.__name__})')
        return None


VERBS = {
    ('xplane', 'build'): (build, lambda a: {} if a == {} else {'zones': a['zones']} if isinstance(a, dict) and set(a) == {'zones'} and isinstance(a['zones'], list) and 1 <= len(a['zones']) <= MAX_ASKED and all(isinstance(z, str) and ZONE.match(z) for z in a['zones']) else None),
}
