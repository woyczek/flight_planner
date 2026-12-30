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
from route_engine import official, xplane_fill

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


def last_airways(base, zone):
    """(le dernier cycle lisible de la zone, ses tronçons de voie) : le airways.json du dernier dossier de cycle qui se lit ; ('', []) sans rien lisible. Une seule lecture pour la liste des zones (without_network) et pour le différentiel (diff)."""
    try:
        cycles = sorted(c for c in os.listdir(os.path.join(base, zone)) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', c) and os.path.isdir(os.path.join(base, zone, c)))
    except OSError:
        cycles = []
    for c in reversed(cycles):
        doc, why = safe_json.read(os.path.join(base, zone, c, 'airways.json'), MAX_ZONE_FILE, encoding='utf-8')
        if not why:
            d = doc.get('data') if isinstance(doc, dict) else None
            return c, d if isinstance(d, list) else []
    return '', []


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
        d = last_airways(base, z)[1]
        n = len(d)
        k = sum(1 for w in d if isinstance(w, dict) and w.get('dir') in ('F', 'B', 'FB')) if n else 0      # SOG-0748 : les tronçons dont le sens est lu
        if official.network_state(z, n)[0] == 'absent' or k < MIN_OFFICIAL:      # 30 déc. 2026 : la MÊME définition du réseau officiel que le moteur, UN fait d'état (une source primaire déclarée annonce des voies ET au moins un tronçon par genres au dernier cycle), plus un compte ; les zones prouvées NIL sont déjà passées plus haut
            out.append(z)
    return out


MAX_ASKED = 40      # les zones d'un appel `{ zones }` : une liste fermée, jamais plus


def _asked(args, boxes):
    """Les zones d'un appel `{ zones }` : [a-z]{2}, connues de zones.js, sans doublon, 40 au plus ; None quand l'appel est `{}` (le geste : toutes les zones sans réseau officiel)."""
    if 'zones' not in args:
        return None
    return [z for z in dict.fromkeys(args['zones']) if z in boxes][:MAX_ASKED]


def _guard(data):
    """Le refus commun de xplane/build et de xplane/diff, un mot de la liste fermée, ou None : la coche « usage personnel » du lanceur, le dossier d'X-Plane réglé et valide."""
    if not personal_use.certified(data):
        return 'not-personal'
    path = xplane_net.config_read(data)
    if not path:
        return 'not-configured'
    ok, why = xplane_net.check_folder(path)
    return None if ok else {'missing': 'missing', 'no-files': 'not-xplane'}.get(why, 'refused')


def build(job, args, ctx):
    """Verbe xplane/build."""
    data = ctx['data']
    bad = _guard(data)
    if bad:
        return {'ok': False, 'reason': bad}
    path = xplane_net.config_read(data)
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


# ----------------------------------------------------------------------------------------------------------------------- xplane/diff
DIFF_ZONE_LINES = 20000      # les lignes d'UNE zone dans le fichier (xplane_fill.differential en dit le reste : `truncated`)
DIFF_LINES = 100000      # les lignes de tout le fichier
DIFF_BYTES = 8 * 1024 * 1024      # la taille du fichier : au-delà, les lignes restantes ne sont pas écrites (dit dans l'en-tête)
DIFF_CELL = 60      # les signes d'une cellule : les voies et les points viennent de fichiers non fiables
DIFF_NAME = re.compile(r'differential_(?:\d{4}|xxxx)\.txt\Z', re.A)
DIFF_CODES = ('direction-missing', 'direction-conflict', 'limits-missing', 'limits-conflict')
_CELL_BAD = re.compile('[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]')      # y compris une demi-paire isolée (safe_json la lit) : elle ne s'écrit pas en UTF-8


def _cell(x):
    """Une cellule du fichier : du texte d'une ligne, sans tabulation ni saut de ligne ni signe de commande, 60 signes au plus."""
    return _CELL_BAD.sub(' ', str(x))[:DIFF_CELL]


def check_zones(a):
    """Arguments de xplane/build et de xplane/diff (→ 400 si None) : `{}` (toutes les zones) ou `{ zones: [aa, …] }` (une liste fermée de deux lettres, 40 au plus)."""
    if a == {}:
        return {}
    ok = isinstance(a, dict) and set(a) == {'zones'} and isinstance(a['zones'], list) and 1 <= len(a['zones']) <= MAX_ASKED and all(isinstance(z, str) and ZONE.match(z) for z in a['zones'])
    return {'zones': a['zones']} if ok else None


def diff(job, args, ctx):
    """Verbe xplane/diff (30 déc. 2026, l'ergonome ; « je préfère que tu n'utilises la base xplane qu'en secours ») : le DIFFÉRENTIEL des voies, ce que l'AIP lu n'a pas donné (sens, niveaux) ou contredit, et qu'X-Plane connaît.
    Il ne lit que la base DÉJÀ construite (data/sia/base/<zone>/<dernier cycle>/airways.json) et le réseau DÉJÀ construit par `xplane/build` (data/local/xplane/net_<cycle>.json) ; jamais le dossier d'X-Plane, aucun réseau.
    Il écrit UN fichier texte UTF-8, data/local/xplane/differential_<cycle>.txt (temporaire puis remplacement ; jamais publié ni synchronisé ; borné) : un en-tête (comptes par zone et par code) puis une ligne par écart,
    colonnes séparées par une tabulation. { ok, zones, lines, counts (les TOTAUX trouvés, au-delà de la borne du fichier), truncated, legs (les tronçons officiels lus), countries (les zones où il y a un écart), ignored (les tronçons officiels écartés faute de forme lisible), cycle, file } où `file` est le NOM du fichier, jamais un chemin ; ou { ok: False, reason } : not-personal, not-configured, missing, not-xplane,
    refused (la garde de xplane/build), unreadable (un fichier de zone a une forme que le différentiel ne lit pas), no-legs (aucune voie officielle lue dans ces zones : rien à comparer, rien n'écrit), no-network (le réseau n'est pas construit : « Enregistrer » le construit), no-zones, write-failed."""
    data = ctx['data']
    bad = _guard(data)
    if bad:
        return {'ok': False, 'reason': bad}
    net = xplane_net.net_of(data)
    if not net:
        return {'ok': False, 'reason': 'no-network'}
    cycle = net.get('cycle') if isinstance(net.get('cycle'), str) and re.fullmatch(r'\d{4}', net['cycle']) else ''
    base = os.path.join(data, 'sia', 'base')
    asked = args.get('zones')
    zones = sorted(z for z, part in net['zones'].items() if isinstance(z, str) and ZONE.match(z) and isinstance(part, dict) and isinstance(part.get('airways'), list)
                   and (asked is None or z in asked) and os.path.isdir(os.path.join(base, z)))
    if not zones:
        return {'ok': False, 'reason': 'no-zones'}
    heads, rows, counts, truncated, size, ignored, legs, countries, full = [], [], {}, False, 0, 0, 0, [], False
    for i, z in enumerate(zones):
        job.step('comparaison', i, len(zones), 'zones')
        official_cycle, official_ways = last_airways(base, z)
        room = DIFF_LINES - len(rows)
        try:
            got = xplane_fill.differential(official_ways, net['zones'][z]['airways'], limit=max(0, min(DIFF_ZONE_LINES, room)))
        except (ArithmeticError, ValueError, TypeError, KeyError):      # un nombre démesuré ou une forme que le fichier ne devrait pas avoir : le fichier n'est pas écrit, la raison est dite
            return {'ok': False, 'reason': 'unreadable'}
        truncated = truncated or bool(got.get('truncated'))
        aside = max(0, len(official_ways) - int(got['total']))      # les tronçons officiels que la lecture a écartés (une forme ou une coordonnée qui n'en est pas) : un fichier abîmé ne passe pas pour « aucun écart »
        ignored += aside
        legs += int(got['total'])
        if sum(got['counts'].values()):
            countries.append(z)      # les pays où le défaut existe : la page les dit (les comptes restent les TOTAUX trouvés, au-delà de la borne du fichier)
        for code in DIFF_CODES:
            if got['counts'].get(code):
                counts[code] = counts.get(code, 0) + got['counts'][code]
        heads.append(f"# zone {z}: official cycle {_cell(official_cycle) or '-'}, legs {int(got['total'])}, set aside {aside}, without direction {int(got['noDirection'])}, found in X-Plane {int(got['matched'])}")
        for ln in got['lines']:
            row = '\t'.join([z, *[_cell(x) for x in ln]])
            if full or size + len(row.encode('utf-8')) + 1 > DIFF_BYTES:
                full = truncated = True      # le fichier s'arrête là ; les zones suivantes sont encore comptées
                break
            size += len(row.encode('utf-8')) + 1
            rows.append(row)
    if not legs and not ignored:
        return {'ok': False, 'reason': 'no-legs'}      # aucune voie officielle lue : rien à comparer, rien n'est écrit
    head = ['# X-Plane differential of the airways: what the official reading did not give or contradicts, and X-Plane knows. Personal, local, never published.',
            f"# X-Plane cycle: {cycle or '-'}", f"# zones: {len(zones)}   lines: {len(rows)}   truncated: {'yes' if truncated else 'no'}   set aside: {ignored}   legs: {legs}",
            '# counts: ' + (', '.join(f'{c}={counts[c]}' for c in DIFF_CODES if c in counts) or 'none'), *heads, '# columns: zone, route, from, to, code, official, x-plane']
    name = f"differential_{cycle or 'xxxx'}.txt"
    folder = os.path.join(data, 'local', 'xplane')
    try:
        os.makedirs(folder, exist_ok=True)
        tmp = os.path.join(folder, name + '.part')
        with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join([*head, *rows]) + '\n')
        os.replace(tmp, os.path.join(folder, name))
        for old in os.listdir(folder):
            if DIFF_NAME.fullmatch(old) and old != name:
                os.remove(os.path.join(folder, old))
    except OSError:
        return {'ok': False, 'reason': 'write-failed'}
    return {'ok': True, 'zones': len(zones), 'lines': len(rows), 'counts': counts, 'truncated': truncated, 'ignored': ignored, 'legs': legs, 'countries': countries, 'cycle': cycle or None, 'file': name}


VERBS = {
    ('xplane', 'build'): (build, check_zones),
    ('xplane', 'diff'): (diff, check_zones),
}
