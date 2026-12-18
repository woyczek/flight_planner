#!/usr/bin/env bash
# Le moteur de route de ce poste : « sh tools/route_core/choisir_moteur.sh » dit l'état ; « … python » ou « … rust » le change (au prochain démarrage du lanceur).
# Jamais lancé par le lanceur ni par une page ; ne compile rien (pour le cœur Rust : compiler_coeur.sh). Tout est dans tools/route_core/choose_engine.py.
cd "$(dirname "$0")/../.." || exit 1
. tools/find_python.sh
find_python || { echo "Python 3.11 ou plus récent est introuvable : lancez d'abord lancer.sh (il l'installe), puis relancez ce script."; exit 1; }
exec "$PY" tools/route_core/choose_engine.py "$@"
