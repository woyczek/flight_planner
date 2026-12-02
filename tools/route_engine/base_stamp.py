"""SOG-0778 : l'empreinte de la base sur laquelle une réponse du moteur a été calculée : `base: { zones: { <identifiant>: <8 chiffres hexadécimaux> } }`.

Une empreinte PAR zone (décision de l'ergonome, option B : deux routes différentes sur une base qui n'a pas changé disent la même empreinte pour une zone qu'elles ont
toutes deux servie) : les zones dont les tronçons ou les terrains ont SERVI à la réponse (60 au plus, jamais affichées), chacune avec 8 chiffres hexadécimaux sur
(zone, cycle, version du parseur, empreinte du meta.json) et, pour la zone `fr`, sur le tableau des niveaux de la France (`route/levels_fr.json`, lu par `level_rule` :
sa présence change des verdicts). Pas d'empreinte globale. Une VALEUR FERMÉE : jamais affichée, jamais copiée, comparée seulement à celle que l'écran a gardée. Hors de l'empreinte, dit : le repli X-Plane, la couche NAT, les procédures, les espaces et le RAD (autres sources, autres cycles).
Le moteur lit ici UN fichier de plus de data/ par zone SERVIE : `meta.json` du dossier du cycle, au moment de la réponse (jamais au chargement de la base), par
`safe_json.read` (un fichier ORDINAIRE seulement, jamais un lien : refusé avant l'ouverture ; borné à MAX_META), l'empreinte porte sur son contenu LU (sérialisé de façon
canonique) et son `parserVersion` est lu s'il est un entier ; jamais un chemin, jamais un texte du fichier dans la réponse.
Tout se calcule à partir de ce que la réponse porte déjà (ses tronçons : `source_zone`, `src` ; `dep`, `arr`) et de `Nav.coverage` / `Nav.ad_zone` : le moteur
(engine.py) n'a rien à porter de plus."""
import hashlib
import json
import os
import re
from pathlib import Path

from . import level_rule

MAX_ZONES = 60
MAX_META = 262144
ZONE = re.compile(r'[a-z0-9]{2,8}')
CYCLE_FOLDER = re.compile(r'\d{4}-\d\d-\d\d')


def meta_of(folder):
    """(parserVersion | None, empreinte de 16 chiffres | 'none' | 'big' | 'bad') du meta.json d'un dossier de cycle ; jamais d'exception. 'none' : dossier inconnu, fichier
    absent, lien ou autre chose qu'un fichier ordinaire ; 'big' : au-delà de MAX_META ; 'bad' : illisible."""
    if folder is None or not CYCLE_FOLDER.fullmatch(getattr(folder, 'name', '')):
        return None, 'none'
    import safe_json      # SOG-0468 (a) : l'UNE lecture bornée des fichiers du dépôt de données (comme level_rule.load)
    path = os.path.join(str(folder), 'meta.json')
    if os.path.islink(path):
        return None, 'none'
    doc, why = safe_json.read(path, MAX_META)
    if why:
        return None, {'missing': 'none', 'size': 'big'}.get(why, 'bad')
    version = doc.get('parserVersion') if isinstance(doc, dict) else None
    if not isinstance(version, int) or isinstance(version, bool) or not 0 <= version < 10 ** 6:
        version = None
    try:
        body = json.dumps(doc, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)
    except (ValueError, TypeError, RecursionError):
        return version, 'bad'
    return version, hashlib.sha256(body.encode('ascii')).hexdigest()[:16]


def _folder(sources):
    """Le dossier de cycle d'où viennent les airways d'une zone (le premier fichier lu) ; None pour le repli X-Plane ou un fichier plat."""
    if not isinstance(sources, list) or not sources or not isinstance(sources[0], str) or sources == ['xplane']:
        return None
    return Path(sources[0]).parent


def parts_of(nav, result):
    """{ zone: ligne } des zones qui ont servi à UNE route : ses tronçons (hors repli X-Plane), ses terrains de départ et d'arrivée, chacune avec une base lue (la
    couverture de `Nav`) ; plus `levels_fr` quand la zone `fr` a servi. Une zone sans base lue (NAT, repli X-Plane seul) n'y est jamais."""
    if not isinstance(result, dict) or not result.get('ok'):
        return {}
    legs = [l for l in result.get('legs') or [] if isinstance(l, dict) and l.get('src') != 'xplane']
    used = {l.get('source_zone') for l in legs}
    used |= {(getattr(nav, 'ad_zone', None) or {}).get(result.get(k)) for k in ('dep', 'arr')}
    known = {c['zone']: c for c in getattr(nav, 'coverage', None) or [] if isinstance(c, dict) and c.get('cycle') and _folder(c.get('sources'))}
    parts = {}
    for zone in used:
        if isinstance(zone, str) and zone in known and ZONE.fullmatch(zone):
            version, sha = meta_of(_folder(known[zone].get('sources')))
            parts[zone] = f'{zone}|{known[zone]["cycle"]}|{version}|{sha}'
    if 'fr' in parts:
        table = level_rule.load(Path(nav.data_dir) / 'route' / 'levels_fr.json')
        parts['levels_fr'] = 'levels_fr|' + hashlib.sha256(json.dumps(table, sort_keys=True).encode('utf-8')).hexdigest()[:16]
    return parts


def answer(parts_list):
    """`{ zones: { identifiant: empreinte } }` : l'UNION des zones des routes données (la proposée et ses alternatives), chacune avec SON empreinte (celle d'une zone ne dépend
    d'aucune autre : c'est ce qui permet de comparer deux réponses de routes différentes) ; None quand aucune zone n'a servi."""
    lines = {}
    for parts in parts_list:
        if isinstance(parts, dict):
            lines.update({k: v for k, v in parts.items() if isinstance(k, str) and isinstance(v, str)})
    zones = sorted(k for k in lines if ZONE.fullmatch(k))[:MAX_ZONES]
    if not zones:
        return None
    wanted = lambda z: [lines[z]] + ([lines['levels_fr']] if z == 'fr' and 'levels_fr' in lines else [])
    return {'zones': {z: hashlib.sha256('\n'.join(wanted(z)).encode('utf-8')).hexdigest()[:8] for z in zones}}


def of_results(nav, results):
    """La valeur `base` d'un plan : les routes de tête et d'alternatives qui ont abouti."""
    return answer([parts_of(nav, r) for r in results])
