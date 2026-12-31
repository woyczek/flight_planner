# route_core — prototype Rust du moteur de route

Le cœur Rust du moteur de route. Il porte en Rust des parties de `tools/route_engine`, ligne à ligne, et un banc vérifie qu'elles
rendent **les mêmes résultats au bit près** que Python, appel par appel. Deux parties sont branchées : la boucle d'essais des routes de
rechange et le graphe de route libre, par le module `py/` (PyO3) et `tools/route_engine/rust_core.py`, avec repli sur Python (voir « Two
engines » dans `tools/route_engine/README.md`). Le reste est porté et vérifié, pas encore branché.

## Python ou Rust : le moteur de ce poste

Par défaut, le moteur de route est en **Python** : rien n'est à installer. Le cœur Rust est plus rapide pour les routes de rechange et la
route libre ; il sert dès qu'il est compilé sur le poste. Les scripts se lancent à la main, lanceur arrêté ou non ; le choix vaut **au
prochain démarrage du lanceur**.

- **Passer au cœur Rust :** installer Rust (https://rustup.rs, la chaîne « stable » ; sous Windows, les outils de compilation C++ de
  Microsoft), puis `tools/route_core/compiler_coeur.cmd` (Windows, double-clic) ou `sh tools/route_core/compiler_coeur.sh` (macOS, Linux),
  lanceur arrêté. Compiler, c'est choisir Rust.
- **Voir le moteur de ce poste :** `tools/route_core/choisir_moteur.cmd` ou `sh tools/route_core/choisir_moteur.sh`, sans argument : le
  moteur choisi, si un module est compilé pour ces sources, et le moteur du prochain démarrage.
- **Revenir à Python sans rien supprimer :** `choisir_moteur python`. Le module compilé reste en place, il n'est plus chargé ; le diagnostic
  (Réglages › À propos) dit « Python, choisi sur ce poste ».
- **Reprendre le cœur Rust :** `choisir_moteur rust` (sans module compilé à jour, le script renvoie à `compiler_coeur` et ne compile rien).

Le choix est le fichier `py/target/engine-choice` (le mot `python`), ignoré par git ; seul `tools/route_engine/rust_core.py` le lit.

`compiler_coeur` est une commodité de développement : le module qu'il compile ne sert que ce poste (un paquet publié portera celui de la ferme
de compilation). Il compile avec `--locked`, les chemins du poste réécrits dans le module (`--remap-path-prefix` : la suite, le dossier de cargo,
le dossier de l'utilisateur) et ses symboles retirés (`-C strip=symbols`).

### La vérification d'intégrité du module

Le lanceur ne charge le module qu'après une vérification d'intégrité, une fois par démarrage :

- l'empreinte attendue vient du relevé local `<dossier des données>/local/route_core/expected.json` (ignoré par git : son dossier porte un
  `.gitignore` « * », quoi que dise celui du dépôt des données ; jamais réécrit par une mise à jour de `tools/`), écrit par `compiler_coeur` seulement après une compilation réussie et un premier chargement accepté : l'empreinte SHA-256
  du module et celle de ses sources, les versions de rustc et de cargo, la date, la provenance `poste`. Avant ce relevé, `compiler_coeur`
  cherche dans les octets du module le dossier de l'utilisateur, le nom du compte et le chemin de la suite : un seul trouvé, pas de relevé. Un
  module livré (dans `tools/route_core/shipped/`, le dossier de `state_roots.route_core` dans les deux formes : pour la suite en archive, le complément
  `route-core-<version>-<système>.zip` de la ferme de compilation pris par un geste dans Données ; pour la suite installée, posé par son installeur,
  le geste refusé, jamais un dossier de l'utilisateur : contrat amendé du 31/12) est jugé
  sur son `manifest.json` seul, jamais sur le relevé : dix clés, le système qui tourne pris dans une table fermée de trois (`windows-x86_64`,
  `linux-x86_64`, `macos-universal2` ; tout autre poste, ARM compris : Python), le commit et l'empreinte du module accordés à `version.json` de la
  suite ; aucun fichier source n'est lu, l'empreinte des sources vient du manifeste. Tout autre module, un `cargo build` lancé à la main compris,
  est un module de ce poste ;
- le module est COPIÉ dans un dossier temporaire créé pour lui : les octets lus une fois sont hachés et écrits, comparés avant tout chargement,
  et la copie est hachée de nouveau juste avant d'être chargée ; seule la copie est chargée. Les dossiers de copie laissés par les démarrages
  d'avant sont balayés au premier chargement, s'ils ont plus de dix minutes ;
- son premier chargement se fait dans un sous-processus borné qui compare un petit calcul de routes de rechange à celui de Python : une
  panique ou un abandon du module arrêtent ce sous-processus, jamais le lanceur.

Un refus laisse le moteur en Python, avec sa cause au diagnostic, selon la provenance : « hash » (un module de ce poste non reconnu : le
recompiler), « unrecorded » (un module de ce poste sans relevé : l'enregistrer par `compiler_coeur`), « shipped » (un module livré non reconnu :
réinstaller la suite). C'est une détection de corruption ou d'un mélange de
versions, pas une authentification : pour un module de ce poste, une confiance au premier usage, pas une preuve. Elle détecte un module remplacé par
accident, tronqué ou d'une autre compilation ; elle n'arrête pas quelqu'un qui peut écrire à la fois le module et le relevé.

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
