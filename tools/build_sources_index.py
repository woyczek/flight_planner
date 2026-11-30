"""Écrit « frame/aerodb/sources/index.json » : l'index de l'écran des sources (SOG-0741, décision de l'ergonome), GÉNÉRÉ des profils (frame/aerodb/sources/<id>.json), jamais écrit à la main.

Il ne contient que ce que l'écran affiche : pour chaque source à profil, son identifiant, sa zone, son éditeur, l'État (le nom imprimé du document et le nom en quatre langues de la zone, pris de
shared/carto/aero_zones_geo.js : la table par zone des États, SOG-0556), ce qu'elle donne (les codes du vocabulaire CONTENTS : leurs mots sont ceux de l'écran, écrits une fois dans modules/data/texts.js), son rang,
sa cadence, sa licence, ses voies d'entrée et la main qui en est DÉRIVÉE (`aip.sources.hand_of`). Ni disposition (`layout`), ni membres (`members`), ni expression de fichier, ni lecteur, ni hôte, ni cas : ce sont
l'affaire du lanceur et des cas, pas de l'écran. Aucun texte traduit dans un profil : le libellé d'une source est composé par l'écran (éditeur + nom de l'État + mots du contenu).

Il couvre les sources qui ont un profil ; les treize sources encore écrites dans les tables (openAIP, X-Plane, MORA, NAT, FAA, SIA, NATS, ENAIRE, DFS, ENR 5.1, DirCam, UKMIL, NavCan) y entreront avec leur profil.
Le fichier est déterministe (ordre des sources par identifiant, aucune date) : le cas I72 le régénère dans un dossier d'essai et le compare octet pour octet.

Usage (racine du dépôt) : python tools/build_sources_index.py [--check]
  --check : n'écrit rien ; sort avec le code 1 si le fichier n'est pas celui que les profils donnent. Un profil qui n'est pas valide (`aip.sources.problems`) refuse l'écriture.
Bibliothèque standard seulement : lit les profils et un fichier de noms ; n'écrit que l'index ; aucune commande, aucun réseau.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from aip import sources  # noqa: E402

ROOT = os.path.dirname(HERE)
GEO = os.path.join(ROOT, 'shared', 'carto', 'aero_zones_geo.js')
OUT = os.path.join(sources.FOLDER, 'index.json')
GEO_HEAD = 'window.AERO_ZONES_GEO = '
MAX_GEO = 8 * 1024 * 1024
FIELDS = ('id', 'zone', 'kind', 'publisher', 'country', 'state', 'contents', 'rank', 'cadence', 'personal', 'intake', 'hand')      # tout ce que l'écran lit d'une source, et rien d'autre


def state_names(path=GEO):
    """{ zone: [fr, en, de, es] } : les noms d'État du fichier des zones (GÉNÉRÉ par tools/build_aero_zones.py) ; {} s'il manque ou s'il n'est pas de la forme attendue."""
    try:
        if os.path.getsize(path) > MAX_GEO:
            return {}
        with open(path, encoding='utf-8') as f:
            text = f.read()
        i = text.index(GEO_HEAD) + len(GEO_HEAD)
        data = json.loads(text[i:text.rindex(';')])
    except (OSError, ValueError):
        return {}
    return {z: v['n'] for z, v in data.items() if isinstance(v, dict) and isinstance(v.get('n'), list) and len(v['n']) == 4 and all(isinstance(x, str) for x in v['n'])} if isinstance(data, dict) else {}


def entry(profile, names):
    """La ligne de l'écran pour un profil : les seuls champs de FIELDS, `state` = les quatre noms de la zone (None si la table des États ne la connaît pas)."""
    return {'id': profile['id'], 'zone': profile['zone'], 'kind': profile['kind'], 'publisher': profile['publisher'], 'country': profile['country'], 'state': names.get(profile['zone']),
            'contents': list(profile['contents']), 'rank': profile['rank'], 'cadence': profile['cadence'], 'personal': profile['licence'] == 'personal', 'intake': list(profile['intake']), 'hand': sources.hand_of(profile['intake'])}


def build(folder=None, geo=None):
    """Le texte de l'index (JSON, indenté, fin de ligne « \\n ») pour les profils du dossier ; ValueError si un profil n'est pas valide (jamais un index de profils que personne ne peut croire)."""
    folder = folder or sources.FOLDER
    bad = sources.problems(folder)
    if bad:
        raise ValueError('profils refusés : ' + ', '.join(bad))
    names = state_names(geo or GEO)
    profiles = sources.load(folder)
    doc = {'schema': 1, 'sources': [entry(profiles[i], names) for i in sorted(profiles)]}
    return json.dumps(doc, indent=1, ensure_ascii=False) + '\n'


def current(path=None):
    """Le texte de l'index tel qu'il est écrit (fins de ligne ramenées à « \\n » : une copie de travail de Windows écrit CRLF), None s'il manque."""
    try:
        with open(path or OUT, 'rb') as f:
            return f.read().decode('utf-8').replace('\r\n', '\n')
    except OSError:
        return None


def main(argv):
    check = '--check' in argv
    try:
        want = build()
    except ValueError as e:
        print(f'index des sources : refus ({e})')
        return 1
    have = current()
    if have == want:
        print('index des sources : à jour')
        return 0
    if check:
        print('index des sources : à régénérer (python tools/build_sources_index.py)')
        return 1
    with open(OUT, 'wb') as f:
        f.write(want.encode('utf-8'))
    print(f'index des sources : écrit ({len(want)} octets, {want.count(chr(10))} lignes)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
