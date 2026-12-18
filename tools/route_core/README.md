# route_core — prototype Rust du moteur de route

Le cœur Rust du moteur de route. Il porte en Rust des parties de `tools/route_engine`, ligne à ligne, et un banc vérifie qu'elles
rendent **les mêmes résultats au bit près** que Python, appel par appel. Deux parties sont branchées : la boucle d'essais des routes de
rechange et le graphe de route libre, par le module `py/` (PyO3) et `tools/route_engine/rust_core.py`, avec repli sur Python (voir « Two
engines » dans `tools/route_engine/README.md`). Le reste est porté et vérifié, pas encore branché.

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

## Le jugement des règles RAD (`src/rad.rs`)

Portage de `rad_flight.evaluate` (avec ce qu'il appelle de `rad_via`, `rad_diagnostics` et `Rad.match`), dans un binaire à part : il ne touche
ni `src/core.rs` ni `src/main.rs`. Chaque texte de règle (cible, condition, horaire) est analysé une fois en une forme compilée (`compile`),
puis évalué pour chaque route (`evaluate`) ; l'analyse ne dépend que du texte et des groupes de l'annexe 1.

1. `python bench/capture_rad.py <tools> <data> <sortie> [--variants]` : chaque appel de `rad_flight.evaluate` pendant les vols de référence
   (règles avant l'appel, tronçons, rappels `airway` / `locate` / `volume_lookup` avec leurs réponses, dictionnaire rendu, appréciations après,
   diagnostics, temps Python). `--variants` rejuge aussi chaque route à d'autres instants, niveaux et altitudes (les branches que la donnée réelle ne touche pas).
2. `cargo build --release --bin rad_bench`, puis `target/release/rad_bench <fichiers des vols>` : appels identiques / différents par vol,
   temps Python, temps Rust (analyse des règles à part de l'évaluation).

Les rappels vers le moteur ne sont pas portés : le Rust les rejoue depuis la table enregistrée (un appel absent est un écart).

`bench/phases.py <tools> <data>` donne le temps propre de chaque grande partie du moteur, sans profileur.

Les fichiers enregistrés contiennent des données de la base : ils restent hors du dépôt.

Deux pièges du « au bit près » :

- `serde_json` doit avoir la fonction `float_roundtrip`, sans quoi les flottants relus peuvent différer du dernier bit ;
- `x ** 2` en Python appelle le `pow` de la bibliothèque C ; Rust remplace `powf(2.0)` par `x * x`, qui peut différer du dernier bit : `core::py_sq` appelle le `pow` de la bibliothèque C.
