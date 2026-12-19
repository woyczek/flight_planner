"""Le banc des captures du manuel (frame/help/SPEC.md § 6) : un dossier de données INVENTÉES, jamais celles d'un poste.

Écrit, dans un dossier vide, ce qu'il faut au lanceur (`tools/launch.py --data <dossier> --no-sim`) pour que l'écran Carburant calcule un
devis sans aucune requête : une base aéronautique minuscule (trois terrains LFXA, LFXB, LFXC aux noms inventés, deux points), UN type
d'aéronef inventé (ZZ9T) avec sa fiche, la flotte d'une compagnie fictive (site https://example.invalid) et son immatriculation F-GXXX.
Rien n'est tiré d'une base réelle, d'une carte originale ni d'un produit tiers. Même dossier, mêmes octets : aucune date du jour, aucun
hasard. Bibliothèque standard seulement.
"""
import json
import os

# un cycle passé : le cadre prend le dernier cycle qui n'est pas dans l'avenir (aerodb.js, pickCycle), donc le même, quel que soit le jour
CYCLE = '2026-11-26'
TRIGRAM = 'ZZZ'
REGISTRATION = 'F-GXXX'
TYPE = 'ZZ9T'
AERODROMES = [
    # (OACI, nom inventé, latitude, longitude, altitude en ft) : en métropole, loin de toute piste réelle nommée ainsi
    ('LFXA', 'Valmont-Test', 46.90, 1.20, 300),
    ('LFXB', 'Rochebrune-Test', 45.60, 3.40, 800),
    ('LFXC', 'Saint-Aubin-Test', 45.20, 2.60, 1200),
]
POINTS = [('BAXOL', 46.40, 1.90), ('ZEMUT', 45.95, 2.70)]


def _envelope(kind, data):
    return {'schema': 2, 'zone': 'fr', 'cycle': CYCLE, 'kind': kind, 'parserVersion': 1, 'data': data, 'updated_at': f'{CYCLE}T00:00:00Z'}


def documents():
    """{chemin relatif : document} du dossier de test."""
    base = f'sia/base/fr/{CYCLE}'
    return {
        'airline/settings.json': {'name': 'Compagnie du banc', 'site': 'https://example.invalid'},
        'airline/fleet.json': {'aircraft': [{'registration': REGISTRATION, 'type': TYPE, 'callsign': 'BANC1', 'sheetId': TYPE}]},
        'AircraftDB/aircraft_db.json': {TYPE: {'tdesig': TYPE, 'model': 'TESTAIR Zephyr 9', 'description': 'L1T', 'wtc': 'L'}, '__aliases': {}},
        f'aircraft/sheets/{TYPE}.json': {
            'id': TYPE, 'name': 'Zephyr 9', 'icao': TYPE, 'unit': 'kg', 'propulsion': 'turboprop', 'usableFuel': 1500,
            'cruise': {'tasKt': 280, 'fuelFlowPerHour': 420, 'ceilingFt': 28000},
            'climb': {'iasKt': 140, 'rateFpm': 1800}, 'descent': {'rateFpm': -1500, 'iasKt': 160}},
        'sia/base/index.json': {'zones': {'fr': {'cycle': CYCLE, 'prefixes': ['LF'], 'kb': {}}}},
        f'{base}/meta.json': _envelope('meta', {}),
        f'{base}/aerodromes.json': _envelope('aerodromes', [{'icao': i, 'name': n, 'lat': la, 'lon': lo, 'elev': e} for i, n, la, lo, e in AERODROMES]),
        f'{base}/points.json': _envelope('points', [{'id': i, 'lat': la, 'lon': lo, 'type': 'RNAV'} for i, la, lo in POINTS]),
        f'{base}/airspaces.json': _envelope('airspaces', []),
    }


def write(folder):
    """Écrit le banc dans `folder` (créé au besoin) ; rend la liste des fichiers écrits. Refuse un dossier qui n'est pas vide."""
    if os.path.isdir(folder) and os.listdir(folder):
        raise SystemExit(f'{folder} : dossier non vide (le banc s’écrit dans un dossier neuf)')
    out = []
    for rel, doc in documents().items():
        path = os.path.join(folder, *rel.split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(doc, f, ensure_ascii=False, sort_keys=True, indent=1)
            f.write('\n')
        out.append(rel)
    return out


if __name__ == '__main__':
    import sys
    for rel in write(sys.argv[1]):
        print(rel)
