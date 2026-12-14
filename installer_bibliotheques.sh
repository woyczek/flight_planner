#!/usr/bin/env bash
# Installe les bibliothèques Python EN OPTION de la suite (SOG-0376) : lecture des PDF, et à part l'OCR.
# À lancer par l'utilisateur dans un terminal (« sh installer_bibliotheques.sh »), jamais par le lanceur ni par une page.
# Tout le reste est dans tools/install_libs.py ; la liste et les bornes sont dans tools/requirements-optional.txt.
# Python est cherché COMME dans lancer.sh, par le même fichier (tools/find_python.sh : le venv actif d'abord, puis python3.12, python3.11, python3.14, python3.13, python3 et python ; version 3.11 au moins) ; ce script n'installe pas Python.
cd "$(dirname "$0")" || exit 1
. tools/find_python.sh # la recherche de Python de lancer.sh, la même : le venv actif d'abord (3.11 au moins), puis python3.12, python3.11, python3.14, python3.13, python3, python ; elle dit le Python retenu et pourquoi

find_python || { echo "Python 3.11 ou plus récent est introuvable : lancez d'abord lancer.sh (il l'installe), puis relancez ce script. / Python 3.11 or newer was not found: run lancer.sh first."; exit 1; }
exec "$PY" tools/install_libs.py "$@"
