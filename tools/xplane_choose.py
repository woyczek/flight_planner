"""La boîte de CHOIX du dossier d'X-Plane (31 déc. 2026, lot A du bouton « Choisir le dossier… » ; dessin relu par Sécurisation, trois conditions retenues).

Un navigateur ne rend jamais le chemin d'un dossier : la boîte du système est donc ouverte PAR LE LANCEUR, sur le poste, dans un ENFANT borné
(jamais dans un fil du serveur : macOS l'exige). La route (POST /__setup/xplane/choose, ce poste seulement) ne lit rien dans le dossier choisi et
n'écrit rien : elle rend le chemin à la page, qui l'envoie par le chemin du bouton « Enregistrer » (POST /__setup/xplane : xplane_net.set_path, qui le
revalide). Aucun chemin dans un journal, une trace ou un message d'erreur, TimeoutExpired compris. Bibliothèque standard seulement.
"""
import importlib.util
import os
import subprocess
import sys
import threading

import state_roots

TIMEOUT_S = 300      # la boîte reste ouverte au plus 5 minutes : l'enfant est tué ensuite
MAX_OUT = 4096       # un chemin d'une ligne : au-delà, ce n'est pas un chemin
_LOCK = threading.Lock()      # UNE boîte à la fois : une seconde demande n'est pas mise en file
SCRIPT = (      # le script de l'enfant est une CONSTANTE : rien de la page ni du poste n'y entre (aucun titre, aucun chemin de départ)
    "import sys\n"
    "import tkinter\n"
    "from tkinter import filedialog\n"
    "root = tkinter.Tk()\n"
    "root.withdraw()\n"
    "try:\n"
    "    root.attributes('-topmost', True)\n"      # la boîte passe devant le navigateur quand le système le permet
    "except Exception:\n"
    "    pass\n"
    "root.update()\n"
    "path = filedialog.askdirectory(parent=root)\n"
    "root.destroy()\n"
    "sys.stdout.buffer.write(path.encode('utf-8'))\n"
)


def why():
    """Pourquoi la boîte ne peut PAS s'ouvrir, en code fermé : `no-tkinter` (le module compilé de Tk manque : Python sans tkinter), `no-display` (Linux sans DISPLAY ni WAYLAND_DISPLAY) ; None : elle peut. La page dit la cause, le champ reste utilisable."""
    if importlib.util.find_spec('_tkinter') is None or importlib.util.find_spec('tkinter') is None:
        return 'no-tkinter'
    return None if sys.platform in ('win32', 'darwin') or os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY') else 'no-display'


def available():
    """Le lanceur sait-il ouvrir la boîte ? Le module COMPILÉ de Tk (`_tkinter`, le paquet `tkinter` peut être là sans lui) et un affichage (Linux : DISPLAY ou WAYLAND_DISPLAY ; Windows et macOS : oui). Dit par GET /__setup/xplane : `choose`."""
    return why() is None


def _decode(raw):
    """Le chemin d'une ligne, décodé STRICTEMENT (un chemin « réparé » n'est plus le chemin choisi) ; None sinon (vide : '')."""
    if len(raw) > MAX_OUT:
        return None
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        return None
    return None if any(c in text for c in '\0\r\n') else text


def run():
    """(corps, HTTP) du POST /__setup/xplane/choose : { ok: true, path } | { ok: false, reason } ; raisons fermées : cancelled, already-open (409), timeout, no-dialog, refused.
    Jamais un texte d'erreur de l'enfant ni un chemin ailleurs que dans `path`."""
    if not available():
        return {'ok': False, 'reason': 'no-dialog'}, 200
    if not _LOCK.acquire(blocking=False):
        return {'ok': False, 'reason': 'already-open'}, 409
    try:
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        try:
            done = subprocess.run([sys.executable, '-I', '-X', 'utf8', *state_roots.child_flags(), '-c', SCRIPT], stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=TIMEOUT_S, creationflags=flags, check=False)
        except subprocess.TimeoutExpired:
            return {'ok': False, 'reason': 'timeout'}, 200      # l'exception est jetée : elle porte la ligne de commande, jamais dite
        except OSError:
            return {'ok': False, 'reason': 'no-dialog'}, 200
        if done.returncode != 0:
            return {'ok': False, 'reason': 'no-dialog'}, 200
        path = _decode(done.stdout or b'')
        if path is None:
            return {'ok': False, 'reason': 'refused'}, 200
        return ({'ok': True, 'path': path}, 200) if path else ({'ok': False, 'reason': 'cancelled'}, 200)
    finally:
        _LOCK.release()
