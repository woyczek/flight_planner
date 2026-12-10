"""Les versions de Python que la suite prend en charge, et les phrases à dire en dehors (I79).

Lu par tools/launch.py en tête de fichier, AVANT les modules de la suite : un module qui ne se chargerait pas sous un Python trop ancien
ne cache pas la phrase. Ce fichier ne doit donc rien importer de la suite et rester lisible par un vieux Python (ni f-string, ni annotation).
lancer.sh et installer_bibliotheques.sh cherchent les mêmes versions, dans le même ordre : python3.12 et python3.11 d'abord (SOG-0899 : seules versions où l'OCR s'installe, et une bibliothèque doit être posée dans le Python
que le lanceur emploie), puis python3.14 et python3.13, puis python3 et python.

Faits relevés par le relais sur PyPI et formulae.brew.sh le 8 déc. 2026 (l'utilisateur : « brew install Python3.11 si 3.10 », « macOS livre 3.15
qui ne fonctionne pas non plus », « 3.12 max pour rapidocr-onnxruntime ») :
  · 3.11 au moins : Pillow 13 (lecture des PDF, tools/requirements-optional.txt) demande la 3.11 ; la 3.10 est en fin de vie ;
  · 3.14 au plus, en avertissement seulement : onnxruntime (l'OCR) n'a pas de roue pour la 3.15 ; le lanceur lui-même n'y appelle rien de retiré ;
  · OCR : 3.11 et 3.12 seulement, tant que le groupe OCR demande rapidocr-onnxruntime (requires_python <3.13 ; sa suite est le paquet rapidocr).
Sous macOS la commande est « brew install python@3.14 » (formule de Homebrew ; « python3 » y est déjà la 3.15).
"""
import sys

MIN_PYTHON = (3, 11)
MAX_PYTHON = (3, 14)
OCR_PYTHON = ((3, 11), (3, 12))
BREW = 'brew install python@3.14'


def _v(version):
    return tuple(sys.version_info if version is None else version)


def _how(platform):
    if (platform or sys.platform) == 'darwin':
        return 'sous macOS : {0}, puis relancez : sh lancer.sh'.format(BREW)
    return 'Python 3.14 : https://www.python.org/downloads/'


def _name(version):
    return '.'.join(str(n) for n in version[:3])


def too_old(version=None, platform=None):
    """La phrase à dire si ce Python est plus ancien que MIN_PYTHON (le lanceur s'arrête), sinon None."""
    version = _v(version)
    if version[:2] >= MIN_PYTHON:
        return None
    return 'Python {0} est trop ancien : la suite demande Python 3.11 à 3.14 — {1}'.format(_name(version), _how(platform))


def too_new(version=None, platform=None):
    """L'avertissement à dire si ce Python est plus récent que MAX_PYTHON (la suite démarre, l'OCR ne s'y installe pas), sinon None."""
    version = _v(version)
    if version[:2] <= MAX_PYTHON:
        return None
    return ('Python {0} n\'est pas encore pris en charge : la suite démarre, mais l\'OCR des constructeurs de poste ne s\'y installe pas '
            '(onnxruntime n\'existe pas encore pour cette version) — {1}'.format(_name(version), _how(platform)))


def check():
    """Au lancement : trop ancien, la phrase et la sortie 1 ; trop récent, l'avertissement, et la suite démarre."""
    if too_old():
        print(too_old(), flush=True)
        sys.exit(1)
    if too_new():
        print(too_new(), flush=True)
