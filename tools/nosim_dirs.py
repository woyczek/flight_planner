"""Les dossiers du PROFIL sous le lanceur d'essai (Sécurisation, 16 déc. 2026).

RÈGLE : un lanceur d'essai (--no-sim) ne lit RIEN du profil de l'utilisateur, fermé par défaut. Il a été constaté qu'il lisait les vrais Téléchargements (par la
clé de registre « User Shell Folders ») et copiait le paquet eAIP qu'il y trouvait dans le dossier temporaire d'un essai. Sous --no-sim :
  - les Téléchargements sont data/local/upload seul : ni registre, ni profil, ni la racine de la suite ;
  - le dossier des bases de Little Navmap, ses dossiers (Documents, OneDrive) et leurs suggestions sont VIDES ;
  - un essai qui veut de faux Téléchargements le dit : --profile DOSSIER (lu seulement avec --no-sim), et tout est pris SOUS ce dossier, rien au-dessus.
La garde est lue DANS les fonctions du lanceur (downloads_dirs, lnm_db_folder, …), pour couvrir les routes comme les travaux (base pickup). Hors --no-sim, rien ne change.
Bibliothèque standard seulement."""
import os
import tempfile

import xplane_net      # la forme d'un chemin (path_shape), sans aucun import local : pas de cycle

_on = False
_profile = ''


def arguments(ap):
    """--profile, sur l'analyseur d'options du lanceur (à côté de --no-sim, tools/net_guard.py)."""
    ap.add_argument('--profile', default='', metavar='DOSSIER',
                    help='avec --no-sim seulement : le faux profil d’un essai (Téléchargements, Documents, AppData sont pris SOUS ce dossier ; sans lui, rien du profil n’est lu)')


def start(ap, a):
    """Juste après l'analyse des options : refuse --profile seul ; avec --no-sim, ferme le profil."""
    global _on, _profile
    if a.profile and not a.no_sim:
        ap.error('--profile ne vaut qu’avec --no-sim (lanceur d’essai)')
    _on = bool(a.no_sim)
    _profile = os.path.abspath(a.profile) if _on and a.profile else ''


def on():
    return _on


def home():
    """Le profil à lire : le faux sous --no-sim ('' sans --profile : rien), le vrai sinon."""
    return _profile if _on else os.path.expanduser('~')


def downloads(upload):
    """Les Téléchargements d'un lanceur d'essai : data/local/upload, puis les deux noms sous le faux profil. Seuls les dossiers présents, sans doublon."""
    dirs = [upload]
    if _profile:
        dirs += [os.path.join(_profile, 'Downloads'), os.path.join(_profile, 'Téléchargements')]
    return [d for i, d in enumerate(dirs) if os.path.isdir(d) and d not in dirs[:i]]


def lnm_db_folder():
    """Le dossier des bases de Little Navmap d'un lanceur d'essai : sous le faux profil, '' sans lui."""
    return os.path.join(_profile, 'AppData', 'Roaming', 'ABarthel', 'little_navmap_db') if _profile else ''


def state(real):
    """Le fichier d'état à lire et écrire : le vrai hors --no-sim ; un essai n'écrit JAMAIS le vrai réglage du poste : sous le faux profil, sinon dans le temporaire (un fichier par processus, où rien ne s'écrit : le réglage est refusé sans --profile)."""
    if not _on:
        return real
    name = os.path.basename(real)
    return os.path.join(_profile, name) if _profile else os.path.join(tempfile.gettempdir(), f'sog-nosim-{os.getpid()}{name}')


def allowed(path):
    """Un dossier réglé à la main (les fiches Little Navmap) : hors --no-sim oui ; sous --no-sim, seulement s'il est SOUS le faux profil (ni au-dessus, ni à côté)."""
    if not _on:
        return True
    if not path or not _profile or xplane_net.path_shape(path):      # la forme d'abord : un chemin UNC n'est jamais résolu (realpath ouvrirait une session SMB sortante)
        return False
    p, base = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(_profile))
    return p == base or p.startswith(base + os.sep)
