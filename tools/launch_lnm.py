"""Little Navmap sur ce poste, vu du lanceur : où sont ses fichiers, quels genres de bases il a, ce que dit une fiche .lnmperf.

Sorti de tools/launch.py (plafond I65, règle du 20/12 : un bloc nommé, déplacé seul) : les quatre fonctions sont celles du lanceur, mot pour mot ;
le lanceur les importe sous les mêmes noms (`launch.lnm_db_kinds` reste ce que les essais remplacent). Aucun réseau ; rien n'est écrit ; sous le
lanceur d'essai (--no-sim), le dossier des bases vient de nosim_dirs, comme avant."""
import datetime
import hashlib
import os
import re
import sys

import nosim_dirs


def lnmperf_suggestions():
    """Dossiers habituels de Little Navmap présents sur ce poste (Documents, OneDrive compris)."""
    home = nosim_dirs.home()
    if not home:
        return []
    docs = [os.path.join(home, 'Documents'), os.path.join(home, 'OneDrive', 'Documents')]
    out = []
    for d in docs:
        for sub in ('Little Navmap Files', 'Little Navmap'):
            p = os.path.join(d, sub)
            if os.path.isdir(p) and p not in out:
                out.append(p)
    return out


def lnm_db_folder():
    """Dossier des bases de Little Navmap de ce poste (%APPDATA%/ABarthel/little_navmap_db sous Windows,
    ~/.config/ABarthel/little_navmap_db ailleurs), qu'il existe ou non."""
    if nosim_dirs.on():
        return nosim_dirs.lnm_db_folder()      # '' sans --profile
    home = os.path.expanduser('~')
    base = (os.environ.get('APPDATA') or os.path.join(home, 'AppData', 'Roaming')) if sys.platform == 'win32' else os.path.join(home, '.config')
    return os.path.join(base, 'ABarthel', 'little_navmap_db')


def lnm_db_kinds():
    """Genres de bases de données de Little Navmap présents sur ce poste, triés (« navigraph », « userdata »…) : les fichiers
    little_navmap_<genre>.sqlite de %APPDATA%/ABarthel/little_navmap_db (Windows) ou ~/.config/ABarthel/little_navmap_db.
    Des noms seulement, jamais un chemin ni un contenu ; [] si le dossier est absent ; ne lève jamais. Sert d'indice à aerodb
    (frame/aerodb : « Little Navmap a ces données ») ; la lecture de ces bases n'est pas faite ici (V3 § 10.21)."""
    try:
        found = (re.fullmatch(r'little_navmap_([a-z0-9_]+)\.sqlite', n) for n in os.listdir(lnm_db_folder()))
        return sorted({m.group(1) for m in found if m})
    except Exception:
        return []


def lnmperf_entry(path):
    """{ name, size, mtime (ISO, UTC), sha (SHA-1 du contenu) } d'un fichier .lnmperf."""
    with open(path, 'rb') as f:
        b = f.read()
    mt = datetime.datetime.fromtimestamp(os.path.getmtime(path), datetime.timezone.utc)
    return {'name': os.path.basename(path), 'size': len(b), 'mtime': mt.isoformat().replace('+00:00', 'Z'),
            'sha': hashlib.sha1(b).hexdigest()}
