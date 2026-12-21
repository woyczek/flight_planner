"""Le repère de l'installation lancée (.defa_instance), sorti de tools/launch.py (plafond I65, déplacement seul).

Un jeton tiré à chaque lancement, écrit à la racine de la suite et dans ses dossiers de données. Les pages le lisent par le serveur et
dans le dossier autorisé du navigateur (FileAccess) : jetons différents = le dossier choisi est une autre copie de la suite
(ex. « DEFA - Copy »), signalée. Fichier ignoré par git. Bibliothèque standard seulement."""
import os

FILE = '.defa_instance'
DIRS = ('', 'data', os.path.join('data', 'missions'), os.path.join('data', 'cr'), os.path.join('data', 'sia'),
        os.path.join('data', 'planner'))


def write(root, token):
    """Écrit le repère dans la racine et dans ses dossiers de données présents ; 2e ligne : chemin réel du dossier (liens
    résolus), cité par les pages quand ce dossier est choisi depuis une autre copie de la suite (le navigateur ne donne que le
    nom du dossier). Un dossier en lecture seule n'a pas de contrôle."""
    for d in DIRS:
        p = os.path.join(root, d)
        if os.path.isdir(p):
            try:
                with open(os.path.join(p, FILE), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(token + '\n' + os.path.realpath(p) + '\n')
            except OSError:
                pass
