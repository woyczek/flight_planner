#!/usr/bin/env bash
# Compile le cœur Rust du moteur de route sur ce poste (développeurs) : dans un terminal, « sh tools/route_core/compiler_coeur.sh ».
# Jamais lancé par le lanceur ni par une page. Tout est dans tools/route_core/compile_core.py ; Rust n'est pas installé par ce script.
# Python est cherché comme dans lancer.sh (tools/find_python.sh), pour compiler le module pour le Python du lanceur.
cd "$(dirname "$0")/../.." || exit 1
. tools/find_python.sh
find_python || { echo "Python 3.11 ou plus récent est introuvable : lancez d'abord lancer.sh (il l'installe), puis relancez ce script."; exit 1; }
exec "$PY" tools/route_core/compile_core.py "$@"
