# Règles communes des sessions de travail sur la suite SOG

Lues par toutes les sessions qui travaillent sur ce dépôt. Elles priment sur les habitudes de chacune.

## Règle de codage : la valeur à la source, le moins possible de retouches après coup

- Un texte, un nom ou une valeur variable (nom de la compagnie, sigle, centre, langue, adresse, version, état) est
  écrit **avec sa valeur au moment où le code le produit** : variable, jeton résolu par la fonction de rendu ou de
  traduction (`K.t`, `K.tf`), attribut posé par le code qui crée l'élément.
- **Corriger la page après coup, le moins possible.** Éviter les `MutationObserver` qui réécrivent des textes, les
  remplacements globaux dans le DOM et les minuteurs de rattrapage : un observateur sert d'abord à réagir à un événement
  (taille, visibilité, ajout d'un bloc à initialiser). S'il faut vraiment réécrire après coup, le justifier en
  commentaire et le protéger contre ses propres écritures.
- Une écriture dans le DOM n'a lieu **que si la valeur change** (sinon un observateur, même légitime, se relance).
- Dette connue : le renommage de la compagnie par observateur (en cours de remplacement par des jetons résolus à la
  source) et la traduction des textes fixes par `shared/content_i18n.js`. Ne rien ajouter qui s'appuie dessus : un
  nouveau texte passe par `K.t` / `K.tf` à la source, dans les quatre langues.

## Conventions en vigueur

- Interface en français d'abord, **quatre langues** (fr, en, de, es) ; tout texte écrit en dur est traduit, y compris
  les phrases composées, infobulles et statuts.
- **Aide, manuels et tutoriels** (décision de l'utilisateur du 11 décembre 2026, « oui pour tout (plan, refonte,
  langues) ») : un lot inscrit le changement au registre de dette (`docs/debt.txt`, une ligne, même commit) ; ils
  sont écrits et traduits par une session dédiée, obligatoirement avant chaque alpha. Les textes d'écran s'écrivent
  tout de suite dans les quatre langues.
- **Dépôt en anglais** (décision du 12 octobre 2026) : README, `docs/README.md`, `docs/technique/*`, `INSTALL.md`,
  `VERSION.md` et le CHANGELOG s'écrivent en anglais ; les tutoriels (`docs/tutorial/`) en anglais, traduits en
  français ; les manuels (aide en ligne) restent en quatre langues, français d'abord. Les documents publiés du dépôt
  (tout `docs/technique/*`, historique compris, journal des bugs inclus) sont traduits en anglais ou rendus bilingues ;
  tout document ou toute section nouvelle est en anglais.
- **Des boutons pour l'utilisateur final** : jamais de console ni de fichier à poser à la main ; la page enchaîne.
- **Ergonomie : la session en charge a la vision d'ensemble** (décision de l'utilisateur du 12 octobre 2026). Une
  demande d'ergonomie formulée « du genre … » est une intention, pas une spécification : la session peut ne pas
  l'appliquer telle quelle, refuser en argumentant, reformuler ou proposer autre chose, et demander confirmation
  quand le choix engage l'ensemble des pages. Elle dit toujours ce qu'elle a fait du mot de l'utilisateur.
- Avertissements en notifications flottantes (`AppFramework.notify`).
- Python du lanceur et des outils : **bibliothèque standard** seulement. Seule exception (décision de l'utilisateur du
  25 octobre 2026, « Pypdf sur le poste ») : `pypdf`, dépendance **optionnelle déclarée** des constructeurs de poste qui
  lisent des PDF (tables de codage de l'eAIP, cartes VAC), avec un message clair quand elle manque ; jamais le lanceur,
  jamais la page.
  Deuxième exception (décision de l'utilisateur du 28 octobre 2026, « OCR inclus ») : l'OCR des pages dessinées
  (`tools/proc_ocr.py` : `pypdfium2` et Tesseract ou `rapidocr-onnxruntime`), mêmes conditions (facultatif, constructeurs
  de poste seulement, message clair quand il manque) ; le résultat n'est installé que par le contrôle de géométrie de
  `tools/proc_manual.py`.
- Avant chaque commit :
  1. `python tools/format_sources.py <fichiers touchés>`, puis contrôle par `tools/verify_format.html`
     (arbres syntaxiques identiques) ;
  2. aucune empreinte `?v=` dans le dépôt : les références restent à `?v=0` (le lanceur pose l'empreinte réelle en
     servant, `tools/version_stamps.py` ; la livraison les pose dans l'archive) — `python tools/bump_versions.py --neutral`
     seulement si une empreinte réelle s'est glissée ;
  3. pages modifiées rechargées, sans erreur JavaScript ;
  4. entrée au CHANGELOG, en anglais, rubrique « Unreleased » ;
  5. aucune marque de conflit, ligne du milieu du style `diff3` comprise (sept barres verticales) : `git grep -l -E "^(<<<<<<<|\|{7}|>>>>>>>) "` vide ;
  6. **V3 : la noreg** (le contrôle de non-régression `tests/v3/`, décision de l'utilisateur du 24 octobre 2026 ; on dit
     « noreg verte / rouge », « noreg 141/142 », jamais « la porte ») :
     avant de dire qu'un lot est bon, `python3 tests/v3/run.py --changed` (les zones et les parcours des fichiers
     touchés) ; **un test échoué se rejoue deux fois** : seul, tel qu'il a échoué (`--failed <id>` : même design,
     largeur, langue) pour confirmer le correctif, puis dans son périmètre complet (`--failed-scope` : ses zones, ses
     parcours, et les fichiers du correctif) pour voir ce que le correctif a déplacé ; le compte rendu du lot cite
     les commandes et leurs lignes de résumé. Un correctif qui passe le premier et pas le second n'est pas fini.
     Depuis le 5 novembre 2026 (`organisation/MIGRATION.md`, mot de l'utilisateur) : un développeur ne lance que les cas
     ciblés de son lot (`--grep <ids>`, `--for <fichiers>`), un seul runner à la fois sur le poste ; la session ergonomie
     lance une seule passe le soir (`--touched <base>` puis `--all`) sur le SHA candidat, somme des domaines touchés ;
     pas de `--touched` par domaine, pas de passe complète après chaque push.
- Commits : préfixes gitmoji, message en français ; develop reçoit des avances rapides seulement (rebase, puis push).
- **Documentation : un commit par lot, jamais un commit par document** (traductions, manuels, tutoriels, aide) ;
  on squashe le plus possible avant de pousser. **La doc d'une fonctionnalité va dans le commit de la
  fonctionnalité** (manuels, CHANGELOG et `apps/aide/docs_bundle.js` régénéré dans le même commit) : jamais
  « un commit fonctionnel + un commit de doc », jamais un commit « paquet régénéré » à part.
- **Rôles des sessions et synchronisation** : `.claude/agents/README.md` (tableau des sessions, espaces, ports, qui
  pousse quoi) et un fichier par rôle (`ergonomie`, `features-sog`, `bugs-sog`, `securisation`, `landing`,
  `analyse-defa`, et `relais-cloud` : la session cloud qui remplace la session ergonomie quand le poste principal est
  hors d'atteinte). Une session prend le rôle de son nom ; la session ergonomie répartit, valide et intègre.
- Chaque session travaille dans son espace et sur sa branche. La refonte v2 vit sur `feature/v2-niveaux`, les comptes
  signés sur `feature/audit-securite` : rien de ces chantiers sur develop sans l'accord de l'utilisateur.

## Ton des missions — décision utilisateur du 19 novembre 2026

Pour toute création ou adaptation de mission, appliquer `organisation/REGLE_HUMOUR_MISSIONS.md`.
Titre souriant et situation cocasse réaliste dans le briefing ; humour issu de la situation
opérationnelle, jamais une anecdote artificielle ajoutée. Les exemples validés font référence.
Cette règle précise la consigne existante du prompt de génération sans en changer le texte.