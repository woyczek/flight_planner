"""Écrit « frame/aerodb/source_references.json » : la table des RÉFÉRENCES PUBLIQUES des sources, tirée de l'atlas des sources de l'utilisateur (SOG-0746, lot F, 1er déc. 2026 ; décision de l'ergonome sur le mot de l'utilisateur : « prends la page comme la source de tout ce que lisent les lecteurs »).

L'atlas (tools/source_atlas.py, sa page « Sources et cartes lues ») est la source de référence de ce que lisent les lecteurs : pour chaque État, les documents (ENR 3.1, 3.2, 3.3 et 4.4), leur éditeur, l'adresse officielle où ils sont pris et les dates de l'ÉDITEUR. Cet outil de développement (jamais lancé par le lanceur, aucun réseau, bibliothèque standard seulement) lit le `catalogue.json` que l'atlas écrit et n'en garde que ce qui est PUBLIC :
  · le nom du document, sa section, le nom de l'État (quatre langues) et le document de référence de l'État ;
  · l'adresse officielle `https` (ni identifiant, ni requête, ni fragment, ni port) ;
  · les dates de l'éditeur (la date d'entrée en vigueur ou de l'amendement), lues dans le NOM d'un jeu qu'une règle de profil sépare SÛREMENT du dépôt : la date du DÉPÔT (« <dépôt> » du nom des jeux) est l'état de sa base, elle reste sur son poste ; un nom qu'aucune règle ne sépare sûrement n'a pas de date.
Jamais un chemin local, jamais un hash, jamais la racine d'un original, jamais un nombre d'octets, jamais rien des vols ni de la base de l'utilisateur. Le fichier est déterministe (ordre des États et des documents, aucune date de génération) : un cas le régénère d'un atlas inventé et le compare ; d'autres cas lisent la table COMMITÉE (sans l'atlas de l'utilisateur) et exigent que chaque nom de document d'une fiche ou d'un profil y figure pour son État.

Usage (racine du dépôt) : python tools/build_source_references.py --atlas <catalogue.json> [--out <fichier>] [--check]
  --check : n'écrit rien ; sort avec le code 1 si le fichier n'est pas celui que l'atlas donne.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safe_json  # noqa: E402
from aip import sets, sources  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'frame', 'aerodb', 'source_references.json')
MAX_ATLAS = 64 * 1024 * 1024
SECTIONS = ('ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4')      # the documents that the readers read
PART = re.compile(r'(ENR [0-9]\.[0-9])\.[0-9]\Z')      # a numbered part of a section
PROC_SECTIONS = ('SID', 'STAR', 'IAC')      # the layer « Procédures » (SOG-0754): the sections of the atlas that are charts of procedures; only their COUNTS leave this tool (thousands of charts of aerodromes: never a name, never an address)
MAX_ORIGINALS = 50000
MAX_DOCUMENTS = 300      # per State
MAX_EDITIONS = 6
STATE = re.compile(r'[a-z]{2,3}\Z')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._()+-]{0,150}\Z')
HEX = re.compile(r'[0-9a-fA-F]{32}')      # the atlas names a review original by its hash when it has no name: a hash is never a name of the table
LABEL = re.compile(r'[^\x00-\x1f\x7f/\\]{1,80}\Z')
MAX_URL = 400
SIA_HOST = 'www.sia.aviation-civile.gouv.fr'      # the publisher of the French AIP, overseas included: its documents are ONE State, `fr` (the atlas files an original by the prefix of its aerodrome: FM... Réunion and Mayotte, TF... Antilles and Guyane, SO..., NT... and NL... the Pacific land under it, none of which are the zones `fm` Micronesia, `tf` TAAF, `so` Somalia or `nl` the Netherlands of the base)


def _clean_url(value):
    """The official address if it is a PUBLIC one (https, a host, no credentials, no query, no fragment, no port), else None."""
    if not isinstance(value, str) or not 8 <= len(value) <= MAX_URL or not value.isascii() or any(ord(c) < 33 or ord(c) == 127 for c in value):
        return None
    try:
        u = urllib.parse.urlsplit(value)
        port = u.port
    except ValueError:
        return None
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.query or u.fragment or port not in (None, 443):
        return None
    return value


def _state_of(o):
    """The State of an original of the atlas: the one of its aerodrome, except an original that the SIA publishes — that is France (`fr`), a closed rule on the HOST of the official address."""
    url = _clean_url(o.get('publisherUrl'))
    if url and urllib.parse.urlsplit(url).hostname == SIA_HOST:
        return 'fr'
    state = o.get('country')
    return state.lower() if isinstance(state, str) else ''


def _section_of(value):
    """The section of the table for the section of an original: itself, or the one of which it is a numbered part (the atlas says `ENR 4.4.1` of the original of that part, which
    a profile may read by itself; its name says the part)."""
    if not isinstance(value, str):
        return None
    part = PART.match(value)
    return part[1] if part else value


def _publisher_dates(names):
    """`{zone: [ISO days]}` of the dates of the PUBLISHER that the names of the sets give: only a name that a rule of a PROFILE reads (its template names the dates), and only the date that the rule calls the start (the day of effect or of the amendment), never the day of deposit."""
    profiles = sources.load()
    found = {}
    for name in names:
        if not isinstance(name, str) or not name.endswith('.geojson'):
            continue
        for sid, p in profiles.items():
            if not name.startswith(sid + '_'):
                continue
            rule = sets.Rule(p)
            d = rule.dates_of(name)
            if d is None or rule.start not in d:
                continue
            found.setdefault(p['zone'], set()).add(d[rule.start].isoformat())
            break
    return {z: sorted(v)[-MAX_EDITIONS:] for z, v in found.items()}


def build(atlas):
    """The table (a dict) from the catalogue of the atlas (a dict); ValueError when it is not one."""
    if not isinstance(atlas, dict) or not all(isinstance(atlas.get(k), list) for k in ('countries', 'originals', 'data')):
        raise ValueError('not the catalogue of the atlas')
    if len(atlas['originals']) > MAX_ORIGINALS:
        raise ValueError('too many originals')
    originals = {}
    by_id = {}
    procs = {}
    for o in atlas['originals']:
        if isinstance(o, dict) and o.get('section') in PROC_SECTIONS:
            place = _state_of(o)
            if STATE.match(place) and isinstance(o.get('id'), str):
                procs.setdefault(place, {}).setdefault(o['section'], set()).add(o['id'])      # an original once, whatever its copies
            continue
        section = _section_of(o.get('section')) if isinstance(o, dict) else None
        if section not in SECTIONS:
            continue
        state, name = _state_of(o), o.get('name')
        if not STATE.match(state) or not isinstance(name, str) or not NAME.match(name) or HEX.search(name):
            continue
        doc = {'name': name, 'section': section}
        url = _clean_url(o.get('publisherUrl'))
        if url:
            doc['address'] = url
        originals.setdefault(state, {})[(name, section, url or '')] = doc
        if isinstance(o.get('id'), str):
            by_id[o['id']] = (state, doc)
    names = {}
    for c in atlas['countries']:
        if isinstance(c, dict) and isinstance(c.get('id'), str) and isinstance(c.get('names'), list):
            names[c['id'].lower()] = (c['names'][:4] if all(isinstance(n, str) and LABEL.match(n) for n in c['names'][:4]) and len(c['names']) >= 4 else None, c.get('reference'))
    dates = _publisher_dates(d.get('name') for d in atlas['data'] if isinstance(d, dict))
    table = {}
    for state in sorted(set(originals) | set(procs)):
        docs = sorted(originals.get(state, {}).values(), key=lambda d: (d['section'], d['name'], d.get('address', '')))[:MAX_DOCUMENTS]
        label, ref = names.get(state, (None, None))
        entry = {'documents': docs}
        if label:
            entry['names'] = label
        hit = by_id.get(ref) if isinstance(ref, str) else None
        if hit and hit[0] == state:
            entry['reference'] = {'name': hit[1]['name'], 'section': hit[1]['section']}
        if state in dates:
            entry['editions'] = dates[state]
        if state in procs:
            entry['procedures'] = {k: len(procs[state][k]) for k in PROC_SECTIONS if k in procs[state]}
        table[state] = entry
    return {'schema': 1, 'states': table}


def text(table):
    return json.dumps(table, ensure_ascii=False, indent=1, sort_keys=True) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--atlas', required=True)
    parser.add_argument('--out', default=OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    atlas, why = safe_json.read(args.atlas, MAX_ATLAS, encoding='utf-8-sig')
    if why:
        print(f'catalogue unreadable: {why}', file=sys.stderr)
        return 2
    try:
        body = text(build(atlas))
    except ValueError as e:
        print(f'catalogue refused: {e}', file=sys.stderr)
        return 2
    try:
        with open(args.out, encoding='utf-8') as f:
            current = f.read()
    except OSError:
        current = None
    if args.check:
        print('table up to date' if current == body else 'table differs from the one the atlas gives')
        return 0 if current == body else 1
    if current == body:
        print('table up to date')
        return 0
    tmp = args.out + '.part'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(body)
    os.replace(tmp, args.out)
    print(f'table written ({len(body)} bytes)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
