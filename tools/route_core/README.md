# route_core — prototype Rust du moteur de route

Prototype d'exploration, **pas branché** sur le moteur : rien ne l'appelle. Il porte en Rust des parties de `tools/route_engine`,
ligne à ligne, et un banc vérifie qu'elles rendent **les mêmes résultats au bit près** que Python, appel par appel.

Parties portées (`src/core.rs`) :

- la recherche A* à étiquettes d'altitude (`Nav._search`) ;
- le coût des arcs (`planning.edge_cost`) ;
- les bandes RAD de la fin de `Nav.routing_graph` ;
- les routes de rechange (`Nav.alternate_routes`, sans la mise en mots) ;
- le graphe de route libre (`fra.Fra.graph`, dans `src/fra.rs`).

## Le banc

Il enregistre les entrées et les sorties de ces parties pendant de vrais calculs, puis le binaire Rust les rejoue et compare.

1. `python bench/capture_search.py <tools> <data> <sortie>` : chaque appel de `Nav._search` (graphe, paramètres, résultat, temps Python).
2. `python bench/hooked_copy.py <tools> <dossier>` fait une copie de `tools/` avec des crochets dans `engine.py` (le dépôt n'est pas modifié),
   puis `python bench/capture_lot2.py <dossier>/tools <data> <sortie>` enregistre coûts, bandes RAD et routes de rechange.
3. `python bench/capture_fra.py <tools> <data> <sortie>` : chaque appel de `fra.Fra.graph` (les arcs ajoutés, les entrées et sorties écartées, le travail des voisins).
4. `cargo build --release`, puis `target/release/route_core search|lot2|fra <fichier>`.

`bench/phases.py <tools> <data>` donne le temps propre de chaque grande partie du moteur, sans profileur.

Les fichiers enregistrés contiennent des données de la base : ils restent hors du dépôt.

Deux pièges du « au bit près » :

- `serde_json` doit avoir la fonction `float_roundtrip`, sans quoi les flottants relus peuvent différer du dernier bit ;
- `x ** 2` en Python appelle le `pow` de la bibliothèque C ; Rust remplace `powf(2.0)` par `x * x`, qui peut différer du dernier bit : `core::py_sq` appelle le `pow` de la bibliothèque C.
