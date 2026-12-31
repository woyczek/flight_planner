"""Le dossier d'X-Plane DÉDUIT du dossier Output que le pilote a donné (31 déc. 2026, décision de l'ergonome ; accord écrit d'AeroDB pour le chemin `set` de `stats/output`).

Au GESTE seulement (`stats/output` { action: 'set' }), jamais à une lecture : si le dossier Output donné s'appelle `Output`, si AUCUN dossier d'X-Plane n'est réglé et si son parent passe le vérificateur du dossier d'X-Plane
(`xplane_net.check_folder` : l'un des trois fichiers de navigation y est, aucun lien, hors du dossier des données et de la suite), le parent est enregistré par `xplane_net.set_path` (le chemin de « Enregistrer », qui le
revalide). Deux désaccords (un dossier déjà réglé, même supprimé du disque ; un parent qui n'est pas X-Plane) : RIEN n'est changé. Une marque (data/local/xplane_from_output.json : le chemin et l'horodatage du fichier de
réglage au moment du geste) dit « déduit » tant que le dossier vient de la déduction ; elle ne vaut plus dès que le pilote donne ou choisit le dossier lui-même (le fichier de réglage a été réécrit), même le même.
La page ne reçoit qu'un mot fermé (`xplaneFrom: 'output'`), jamais le chemin. Bibliothèque standard seulement ; ni réseau ni processus.
"""
import json
import os

import safe_json
import xplane_net

MARK = ('local', 'xplane_from_output.json')
NAME = 'output'


def _stamp(data):
    """L'horodatage (ns) du fichier de réglage du dossier d'X-Plane ; None sans fichier."""
    try:
        return os.stat(xplane_net.config_path(data)).st_mtime_ns
    except OSError:
        return None


def _same(a, b):
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def source(data):
    """'output' tant que le dossier d'X-Plane réglé est celui que la déduction a posé (même chemin, fichier de réglage non réécrit depuis) ; '' sinon. Une lecture : rien n'est écrit."""
    v, why = safe_json.read(os.path.join(data, *MARK), 4096, encoding='utf-8')
    if why or not isinstance(v, dict):
        return ''
    path, stamp, now = v.get('path'), v.get('stamp'), xplane_net.config_read(data)
    return 'output' if isinstance(path, str) and path and now and isinstance(stamp, int) and stamp == _stamp(data) and _same(path, now) else ''


def _mark(data, parent):
    target = os.path.join(data, *MARK)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + '.part'
    try:
        os.unlink(tmp)      # un lien déposé à la place du temporaire : retiré d'abord, jamais suivi (même forme que data_sync._write_local)
    except OSError:
        pass
    try:
        with open(tmp, 'xb') as f:      # création exclusive
            f.write(json.dumps({'path': parent, 'stamp': _stamp(data)}).encode('utf-8'))
        os.replace(tmp, target)      # remplace le lien lui-même, jamais sa cible
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def deduce(data, folder):
    """Vrai si le dossier d'X-Plane vient d'être enregistré d'après le dossier Output `folder` (celui que le pilote vient de donner et que le lanceur a accepté) ; faux sinon, sans rien changer."""
    if not isinstance(folder, str) or not folder:
        return False
    out = os.path.abspath(os.path.expanduser(folder))
    parent = os.path.dirname(out)
    if os.path.basename(out).casefold() != NAME or parent == out or xplane_net.config_read(data):
        return False
    if not xplane_net._outside_suite(parent, data) or not xplane_net.check_folder(parent)[0]:
        return False
    if xplane_net.set_path(data, parent)[0] != 200:
        return False
    try:
        _mark(data, parent)
    except OSError:
        pass      # la marque ne sert qu'à DIRE « déduit » : sans elle le dossier reste enregistré, sans la ligne
    return True
