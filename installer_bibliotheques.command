#!/bin/sh
# Installe les bibliothèques Python EN OPTION de la suite (lecture des PDF, et à part l’OCR) sous macOS, par un double-clic : le Finder ouvre un fichier .command dans le Terminal.
# Il fait ce que fait « sh installer_bibliotheques.sh » et GARDE les questions o/N de tools/install_libs.py (le double-clic ouvre la fenêtre, il ne répond à rien : la question est le consentement).
# Le bit exécutable est posé dans git (100755) et l’archive de livraison le garde (tools/publish_dist.py) ; sans lui, « sh installer_bibliotheques.command » marche aussi.
cd "$(dirname "$0")" || exit 1
sh ./installer_bibliotheques.sh "$@"
rc=$?
echo
printf "Appuyez sur Entrée pour fermer cette fenêtre. / Press Enter to close this window. "
read -r _
exit "$rc"
