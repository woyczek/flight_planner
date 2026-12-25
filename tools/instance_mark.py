"""Le repère de l'installation lancée (.defa_instance), sorti de tools/launch.py (plafond I65).

Un jeton tiré à chaque lancement, écrit à la racine de la suite et dans ses dossiers de données. Les pages le lisent par le serveur et
dans le dossier autorisé du navigateur (FileAccess) : jetons différents = le dossier choisi est une autre copie de la suite
(ex. « DEFA - Copy »), signalée. Fichier ignoré par git. Bibliothèque standard seulement."""
import os

import data_root

FILE = '.defa_instance'
SUBS = ('', 'missions', 'cr', 'sia', 'planner')      # the folders of the data that carry the mark ('' : the folder itself)


def dirs(root, data):
    """Les dossiers qui portent le repère : la racine de la suite et son data/ ; sous --data, le dossier de données servi SEUL
    (jamais la racine ni son data/ : un lanceur d'essai n'écrit rien dans le dossier de données de l'utilisateur)."""
    here = [os.path.join(data, s) if s else data for s in SUBS]
    return [root] + here if data_root.is_in_suite(root, data) else here


def write(root, data, token):
    """Écrit le repère dans ces dossiers (dirs) quand ils existent ; 2e ligne : chemin réel du dossier (liens résolus), cité par
    les pages quand ce dossier est choisi depuis une autre copie de la suite (le navigateur ne donne que le nom du dossier). Un
    dossier en lecture seule n'a pas de contrôle."""
    for p in dirs(root, data):
        if os.path.isdir(p):
            try:
                with open(os.path.join(p, FILE), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(token + '\n' + os.path.realpath(p) + '\n')
            except OSError:
                pass
