"""SOG-0833 : l'empreinte du code que le lanceur a CHARGÉ, et la garde qui refuse un travail quand le disque en a changé depuis.

Une mise à jour de la suite (un pull, une extraction) remplace les .py de tools/ pendant que le lanceur tourne encore avec ceux qu'il a lus à son
démarrage : une construction ou une lecture lancée alors mélange l'ancien Python (le lanceur) et le nouveau (les pages, les lecteurs de tools/ lus à
neuf par un sous-processus) ; c'est ainsi que 11 zones ont échoué le 6 déc. 2026. La garde compare l'empreinte prise au démarrage à celle du disque et
REFUSE le départ (regen_jobs.Jobs.start : reason 'code-changed') avant tout travail : rien n'est lancé, rien n'est écrit.

L'empreinte est celle du CONTENU (jamais des dates : un pull sans changement de contenu ne dit rien) de tous les .py sous tools/ (sous-dossiers compris,
sans __pycache__), lus en binaire. Ce module ne dépend que de la bibliothèque standard ; il est importé tôt par tools/launch.py pour que l'empreinte soit
prise avant le reste.
"""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def fingerprint(root=None):
    """L'empreinte (16 hexadécimaux) du contenu des .py sous `root` (tools/ par défaut), ou '' si le dossier ne se lit pas."""
    root = root or HERE
    h = hashlib.sha256()
    names = []
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != '__pycache__' and not d.startswith('.'))
        names += [os.path.join(base, f) for f in sorted(files) if f.endswith('.py')]
    if not names:
        return ''
    for p in names:
        try:
            with open(p, 'rb') as fh:
                data = fh.read()
        except OSError:
            data = b'\0unreadable'       # un fichier qui ne se lit pas change l'empreinte (il n'est plus ce qu'il était)
        h.update(os.path.relpath(p, root).replace(os.sep, '/').encode('utf-8', 'surrogatepass') + b'\0' + hashlib.sha256(data).digest())
    return h.hexdigest()[:16]


class Guard:
    """Prend l'empreinte de `root` à la création ; changed() dit si le disque en a une autre maintenant. Une empreinte de départ illisible ('') ne refuse
    jamais : la garde ne sait rien et ne bloque pas le lanceur pour cela."""

    def __init__(self, root=None):
        self.root = root or HERE
        try:
            self.at_start = fingerprint(self.root)
        except Exception:      # la garde ne fait jamais échouer le démarrage du lanceur
            self.at_start = ''

    def changed(self):
        """Vrai seulement si l'empreinte du disque se lit ET diffère de celle du départ ; toute exception (nom de fichier illisible, disque qui lâche) = faux :
        une garde qui plante ne doit pas faire d'un départ de travail un 500, ni refuser à tort."""
        try:
            return bool(self.at_start) and fingerprint(self.root) != self.at_start
        except Exception:
            return False


GUARD = Guard()      # pris à l'import, c'est-à-dire au démarrage du lanceur (tools/launch.py l'importe avant les autres modules de la suite)
