"""Le sous-processus de lecture de l'ENR 5.2 du Royaume-Uni (tools/ukmil_aip.py `convert_isolated`) : lancé par `pdf_guard._run_child`
(`python -I`, dossier courant temporaire vide, environnement nettoyé, délai et mémoire bornés, tout l'arbre arrêté), il lit UN PDF et écrit
UN fichier JSON { geojson, xml, edition, n }. Il n'ouvre ni réseau ni autre fichier que le PDF et sa sortie. Ses erreurs ne sont pas dites :
le parent voit un code de sortie ou un délai, et dit une phrase fixe (le PDF est une entrée non fiable ; les expressions de ukmil_aip n'y sont
jamais exécutées dans le lanceur : un PDF qui les fait durer des jours arrête l'enfant, pas le lanceur)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ukmil_aip


def main():
    path, out = sys.argv[1:3]
    with open(path, 'rb') as f:
        raw = f.read()
    g, xml, edition, n = ukmil_aip.convert(raw)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'geojson': g, 'xml': xml, 'edition': edition, 'n': n}, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()
