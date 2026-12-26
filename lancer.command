#!/bin/sh
# Lanceur de la suite DEFA pour macOS, double-cliquable : le Finder ouvre un fichier .command dans le Terminal. Il fait ce que fait « sh lancer.sh »
# (Python, données, serveur local, page des paramètres) : tout le reste est dans lancer.sh et tools/launch.py. Le bit exécutable est posé dans git (100755)
# et l’archive de livraison le garde (tools/publish_dist.py) ; sans lui, « sh lancer.command » marche aussi.
cd "$(dirname "$0")" || exit 1
SOG_START=lancer.command
export SOG_START
exec sh ./lancer.sh "$@"
