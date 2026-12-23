# Parcours du nouvel utilisateur — état, cible, changements à faire

*Édité par ASR — Aeronautics Software Resources, association loi 1901 (« Aviate, Source, Release »).*

*Note de cadrage du 23 décembre 2026, branche `parcours-nouvel-utilisateur` (depuis `origin/v3`, 8e5d2fdbc6). Écrite en
français pour être tranchée vite ; à traduire si elle reste (ligne dans `docs/debt.txt`). Aucun fichier de l’appli n’est
modifié sur cette branche : elle porte cette note, le tutoriel « Premiers pas », la plaquette et leurs captures.*

Chaque fait porte sa preuve : **vu** (parcouru à la main sur un profil nu, `tools/launch_bare.py`, port 8101, réseau
coupé), **lu** (dans le code, par un agent de lecture, chemin donné) ou **estimé** (mon jugement, à contester).

## 1. Ce que vit un nouvel utilisateur aujourd’hui

| Moment | Gestes | Preuve |
| --- | --- | --- |
| Installer sous Windows : télécharger le zip, « Extraire tout », double-clic sur `lancer`, répondre à SmartScreen, attendre la fenêtre noire, le navigateur s’ouvre | 6, plus l’installation de Python par `winget` si le poste n’en a pas | lu : `docs/tutorial/installation.fr.md` étapes 1 à 6, `lancer.cmd` l. 15-43 |
| Tutoriel à l’écran : langue, trigramme, terrain habituel | 3 cartes, toutes facultatives | vu ; lu : `frame/help/tutorial_start.js` |
| Premier devis : aéronef (« c172 », ligne « exemple »), départ, arrivée | 3 saisies ; le devis s’affiche aussitôt dans la barre du bas | vu : C172 d’exemple, LFBO → LFBD, 32–42 kg, 1 h 04 |
| Comptes à ouvrir avant ce premier devis | 0 | vu, lu |

Le socle est donc bon : sans compte, sans réseau, un débutant obtient un devis en trois saisies. Ce qui coûte, c’est
l’avant (l’installation) et les bords (ce que l’écran dit autour du devis).

## 2. Le chemin cible

**Une règle : la valeur avant l’effort.** Le premier résultat vient avant tout réglage, tout compte et toute attente.

1. **Installer** : un geste. Ordinateur : un installeur, puis une icône. Téléphone : la boutique, ou « Ajouter à
   l’écran d’accueil ».
2. **Bienvenue** : la langue, une phrase, et deux boutons : « Essayer avec un vol d’exemple » et « Préparer mon vol ».
3. **Premier résultat** : l’exemple affiche un devis complet et le vol sur la carte, sans rien taper.
4. **Mon terrain habituel** : demandé une fois, il préremplit le départ et lance en fond les données du pays.
5. **Le reste au moment du besoin** : le trigramme au premier compte rendu, un compte tiers au premier écran qui s’en
   sert, le lien téléphone ↔ ordinateur au premier écran qui demande la base.

Compte des gestes jusqu’au premier résultat : aujourd’hui 6 (installation) + 3 cartes + 3 saisies ; cible 1 + 1 + 1.

## 3. Ce que je conteste dans la demande

- **« Application native pour téléphone ».** Lu : `mobile/` ne configure qu’iOS (Capacitor 6.1.2, aucun plugin), jamais
  construit (« Never built by us yet », `docs/technique/APPLI_AUTONOME.md`) ; le flux `ios.yml` est en pause et
  construit encore la V2 ; Android : rien. Et un téléphone seul n’a pas la base aéronautique : elle se construit en
  Python sur l’ordinateur (`regen/*` refusé à un appareil appairé, `frame/INTEGRATION.md` l. 1503). **Ma position :** le
  natif n’est pas le premier pas. D’abord l’appli web installable (même code, `frame/sw.js` démarre déjà hors ligne),
  servie en https : elle se mesure cette semaine, sans boutique ni compte de développeur. Le natif vient après, pour ce
  qu’il apporte vraiment : la présence en boutique, les requêtes sans barrière CORS (météo), le stockage sûr d’un
  jeton, la lecture d’un QR. Ce que le natif ne règle pas : la base. Il faut décider ce qu’un téléphone seul montre
  (§ 5, décision D2).
- **« Application lourde ».** Rien n’est décidé ni écrit sur une fenêtre native (aucune trace de Tauri, Electron,
  PyInstaller). **Ma position :** pas de réécriture. L’appli lourde, c’est le lanceur d’aujourd’hui avec son Python
  embarqué, une icône, et une fenêtre sans onglets. Le paquet Windows est à moitié écrit (`tools/pkg_*.py`, lots 1 à 4
  sur 5, `docs/technique/WINDOWS_PACKAGE_LOCK.md`) : le finir vaut mieux qu’ouvrir un second chantier. macOS et
  Linux n’ont aucun testeur (`installation.mac-linux.fr.md` l. 5-7) : un installeur que personne n’essaie ne vaut rien ;
  il faut un testeur avant le paquet.
- **Le trigramme en carte 2.** Tu as demandé « infos nominatives » dans les premières actions (21/12). Je maintiens
  l’inverse : sur un appareil neuf sans synchronisation, « Trois lettres qui signent vos documents. Sans lui, ils
  restent sur cet appareil » ne veut rien dire, et c’est le premier mot de jargon du parcours. Il se demande au
  premier compte rendu, là où il sert. Ce que ta version sert et pas la mienne : celui qui rejoint une compagnie ; pour
  lui le lien « Vous rejoignez une compagnie ? » existe déjà et pose le trigramme.
- **Ce que je ne conteste pas :** « base vierge », « ergonomie maximale ». C’est la bonne mesure, et le profil nu
  existe pour la tenir.

## 4. Changements à faire

Taille : S = une retouche, M = un lot, L = un chantier. Le propriétaire est celui que je crois lire dans les
en-têtes et les rôles ; le Relais tranche.

### Lot A — l’écran (petit, gros effet)

| # | Constat | Changement | Preuve | Taille · à qui |
| --- | --- | --- | --- | --- |
| A1 | Quand on change la langue sur la carte 1, le compteur passe de « 1 sur 3 » à « Carte 1 sur 2 », puis la carte suivante dit « 2 sur 3 ». Sans toucher à la langue, il dit bien 1, 2, 3 sur 3 | Le nombre de cartes se fige à l’ouverture du tutoriel, changement de langue compris | vu deux fois (à la main : faux après le choix de « Français » ; en capture, langue du navigateur déjà française : juste) ; cause probable lue : la carte 3 dépend de la lecture de la liste d’aérodromes (`tutorial_start.js` l. 83) | S · Aide |
| A2 | Le terrain habituel choisi en carte 3 n’arrive pas dans « Départ » : le débutant le retape | Départ prérempli avec le terrain habituel tant que le vol est vide | vu (LFBO choisi, Départ vide) | S · Carburant |
| A3 | Aucun vol d’exemple dans Carburant ; « Voir la démo » n’existe pas (seul « Voir l’exemple » de Météo) | Bouton « Essayer avec un vol d’exemple » sur la dernière carte et sur l’étape Vol vide : C172 d’exemple, du terrain habituel (ou LFBO) vers un terrain à une heure de vol | lu : `modules/atmosphere/texts.js` l. 250, `frame/aerodb/demo_sheets.json` | M · Carburant + Aide |
| A4 | Le premier bloc de Carburant est un état technique : « Base aéronautique en construction… [Arrêter] » ou « pas encore construite sur ce poste » | À l’étape Vol, une ligne discrète (elle existe déjà dans l’en-tête : « Base · Mettre à jour (fr) ») ; le bloc entier seulement à l’étape Route, où la base change le résultat | vu | S · AeroDB + Carburant |
| A5 | Carte « Votre trigramme » en deuxième position | La retirer du premier démarrage ; la demander au premier compte rendu (contesté, § 3) | vu | S · Aide, sur ton mot |
| A6 | Sans lanceur (téléphone seul, version en ligne) : « Version en ligne : pour regarder. Pour préparer un vol, installez la suite sur un ordinateur. » Or le devis en ligne droite marche | Dire ce qui marche seul et ce que l’ordinateur ajoute : « Devis en ligne droite. Les routes et les espaces viennent de votre ordinateur : [Relier mon ordinateur] » | lu : `frame/aerodb/base_absent.js` l. 19 ; le devis sans base : vu | S · AeroDB |
| A7 | Mots du premier contact : « poste », « base aéronautique », « lanceur », « trigramme » | Sur les cartes et le bloc de base seulement : « ordinateur », « données aéronautiques de votre pays » ; le reste de la suite garde ses mots | vu | S · Aide + AeroDB |
| A8 | « Tout réinitialiser sur cet appareil » n’existe pas en V3 (décidé le 21/12) ; rien n’efface le trigramme, le niveau ni la marque du premier démarrage | Le geste décidé, pour rejouer le premier démarrage | lu : `frame/settings/cards.js` l. 104 (« Vider les copies du dépôt » seul) | M · Réglages + Sécurisation |
| A9 | L’ancienne page « Premier lancement » (V2) reste jointe depuis la racine `index.html` l. 230 | Retirer ce lien de la racine ; la page reste au niveau Complet | lu | S · Frame |
| A10 | Sur un appareil neuf, ⚙ Réglages montre « Où vivent vos données », « Synchronisation » (« Tout envoyer ») et « Sauvegarde de cet appareil » ; tu as dit le 21/12 que la synchronisation n’est pas du premier niveau | Ces blocs à partir de Courant ; à Découverte : État, Identité, Affichage, À propos | vu (liste des blocs lue sur l’écran) | S · Réglages |
| A11 | À Découverte, ⚙ Réglages parle de « Reprendre data/ dans ce dépôt », de Git et de « clé SSH » ; le bloc « État » affiche une chaîne interne (« SOG backup/v3-avant-refactoring-2026-11-11-5272-g8e5d2fdbc6 ») et « Météo : 17 appels aujourd’hui » dès le premier lancement | Va avec A10 ; la ligne de version en clair (« Version 6.0.0-alpha.7 »), le compteur météo à partir de Courant | vu (captures 11 et 12) | S · Réglages |
| A12 | Les étapes 2 et 3 de Carburant sont cochées ✓ avant que l’on y soit passé | Une coche = une étape vue, ou pas de coche | vu (captures 08 et 14) | S · Carburant |
| A13 | Sous Départ et Arrivée, le nom du terrain est coupé à quatre lettres sur un téléphone (« LFBO — Toul… ») | Le nom sur sa propre ligne, ou la ville seule | vu (capture 06) | S · Carburant |
| A14 | Le premier vol qu’un débutant du Sud essaie (Toulouse → Nice, C172, niveau conseillé 4 000 ft) affiche en orange « Croisière à 263 ft seulement au-dessus du relief » : juste, mais le niveau conseillé par la fiche ne regarde pas le relief | Le niveau conseillé tient compte du relief de la route ; le vol d’exemple de A3 est choisi en plaine (Toulouse → Bordeaux, pris pour le tutoriel) | vu (première série de captures, refaite) | M · Carburant |

### Lot B — la doc

| # | Constat | Changement | Taille |
| --- | --- | --- | --- |
| B0 | **Défaut en ligne.** `docs/tutorial/build_html.py` l. 67 écrit `'\u202f\1'` dans une chaîne non brute : en français, chaque « : ; ! ? » » devient le caractère 0x01, affiché en carré. Compté dans les pages livrées : `installation.fr.html` 114, `installation.mac-linux.fr.html` 30, `update.fr.html` 21 ; les pages en, de, es : 0. C’est la page que l’appli ouvre par « Comment installer la suite » | Chaîne brute (`r'…\1'`), pages refaites, et un cas statique : aucun caractère de contrôle dans `docs/tutorial/*.html`. Non corrigé ici (fichier d’une autre session) ; `premiers_pas.fr.html` est fabriqué en posant les espaces fines avant l’appel | S, à faire tout de suite |
| B1 | `installation.fr.md` : 21 étapes ; les étapes 7 à 21 décrivent « Construire une base », pays, code… que le profil nu ne montre plus (trois cartes, base en fond) | L’arrêter à l’étape 6 et renvoyer à « Premiers pas » (livré ici, `docs/tutorial/premiers_pas.fr.md`) | S, non fait ici : fichier d’une autre session |
| B2 | « Premiers pas » n’est pas dans l’aide de l’appli | L’inscrire dans `TUTORIALS` de `frame/help/help.js`, en tête | S · Aide |
| B3 | `docs/INSTALL.md` l. 98 parle d’un code à 6 chiffres ; le code en fait 8 (`tools/device_access.py` l. 10) | Corriger | S |
| B4 | `README.md` décrit la V2, en anglais, sans téléphone ni V3 | Le réécrire depuis la plaquette | M |
| B5 | Aucun avertissement « simulation seulement » nulle part | Une ligne dans la plaquette (faite), le README, la carte 1 | S |
| B6 | Quatre noms pour le produit : « SO Group Virtual », « X-Plane Web Suite », « DEFA Virtual » (LICENSE), « Pilote » (l’appli) | Décision D1 | — |
| B7 | `manifest.webmanifest` de la racine cite `assets/app-192.png` et `app-512.png`, absents du dépôt ; celui du cadre n’a qu’une icône SVG | Icônes PNG versionnées : condition de l’installation sur téléphone | S · Frame |

### Lot C — l’ordinateur : un geste

| # | Changement | Preuve / état | Taille |
| --- | --- | --- | --- |
| C1 | Finir le paquet Windows tout en un (Python embarqué, plus de `winget`) : lot 5, verrou `tools/python_package.lock` absent | lu : `WINDOWS_PACKAGE_LOCK.md` | M · session du paquet |
| C2 | Une icône qui démarre le lanceur sans fenêtre noire ; fermer la fenêtre de l’appli arrête le lanceur | lu : fermer la fenêtre noire arrête la suite (`launch.py` l. 4830) | M · BUGS |
| C3 | Ouvrir l’appli dans une fenêtre sans onglets (Edge ou Chrome en mode application), repli sur le navigateur par défaut | estimé ; aucune dépendance neuve ; Edge est sur tout Windows 10 et 11 | S · BUGS |
| C4 | Un installeur (un fichier, un double-clic, une entrée au menu Démarrer) autour de C1 à C3 | estimé | M |
| C5 | Signature du code Windows et macOS : sans elle SmartScreen et Gatekeeper restent deux gestes et une peur | hors code ; coût et identité du signataire : décision D3 | — |
| C6 | macOS et Linux : d’abord un testeur, puis le même paquet (Python embarqué à créer pour chacun) | lu : « Non confirmé », aucun testeur | L |

### Lot D — le téléphone

| # | Changement | Preuve / état | Taille |
| --- | --- | --- | --- |
| D1 | Appli web installable servie en https, ouverte sur `frame/` : mesurer sur un iPhone et un Android que le tutoriel, le devis et le stockage tiennent | lu : `frame/sw.js`, hors ligne prêt ; jamais constaté sur appareil | S à M |
| D2 | Relier le téléphone à l’ordinateur : le geste (« Ouvrir aux appareils du réseau local », QR, code à 8 chiffres valable 10 minutes) n’est dans les Réglages de Pilote à AUCUN niveau ; il est du côté de Maintenance. Un débutant ne le trouve pas | Un geste « Relier un téléphone » dans les Réglages de Pilote dès Découverte, et sur la dernière carte du tutoriel ; l’avertissement « réseau de confiance » reste | vu (les trois niveaux essayés : phrase absente) ; lu : `frame/settings/launcher.js` l. 166-209, `tools/device_access.py` | M · Réglages + Sécurisation |
| D3 | iOS : remettre `ios.yml` sur `v3` et `--start frame/index.html`, faire le premier build, vérifier IndexedDB et le CORS d’IVAO | lu : `mobile/README.md` | M |
| D4 | Android : ajouter la plateforme Capacitor, un flux de build, une clé de signature | lu : « nothing exists » (`V3_APP_DONNEES.md` l. 173) | M à L |
| D5 | Ce que le natif doit apporter de plus que D1 : requêtes natives (météo sans CORS), stockage sûr du jeton, lecture du QR | lu : « à évaluer » | L |

## 5. Décisions qui te reviennent

- **D1 — le nom.** Tranché le 23/12 pour l’éditeur : **ASR — Aeronautics Software Resources**, association loi 1901 ;
  « Aviate, Source, Release » est sa devise, à côté du nom, jamais à sa place. ASR est éditeur, pas propriétaire : les
  auteurs et les contributeurs gardent leurs droits, le projet est en copyleft. Le projet s’appelle « X-Plane Web Suite
  (SOG Virtual) » ; « DEFA Virtual » ne nomme plus que la compagnie réelle et son site. Reste à trancher : l’appli
  s’appelle-t-elle **Pilote** partout où un débutant lit ?
- **D2 — le téléphone seul.** Soit il ne montre que ce qui est livré (aérodromes, fiches d’exemple, devis en ligne
  droite, compte rendu, carnet) et dit clairement « reliez votre ordinateur pour le reste » ; soit on lui donne les
  données d’un pays. Je recommande le premier : le second demande de redistribuer des données de tiers, ce que nous
  avons toujours refusé.
- **D3 — boutiques et signature.** Comptes de développeur Apple et Google, certificat de signature Windows : des frais
  et une identité légale à ton nom ou à celui du groupe. Montants à vérifier le jour du choix, je n’ai interrogé aucun
  site.
- **D4 — l’ordre.** Je recommande A, puis B, puis C1 à C4, puis D1 et D2 ; D3 à D5 seulement après une mesure de D1.

## 6. Le site de présentation

- **Où.** `docs/site/` : la page d’accueil (`index.fr.html`), son texte (`plaquette.fr.md`), le constructeur
  (`build.py`). Les tutoriels restent dans `docs/tutorial/`, leur seule source ; le site les refait.
- **Publié comment.** Sous `/site/` du site GitHub Pages de la suite, par une étape de `pages.yml` que le Relais écrit
  (ton mot du 23/12 : c’est lui qui change ce fichier). Pas par une action de déploiement à part : un dépôt n’a qu’un
  site Pages et chaque déploiement le remplace en entier. `site.yml` (neuve) construit et contrôle sur toute branche,
  sans déployer. L’étape à écrire, après la construction de la V3 et après `--root-only` :
  `python v3/docs/site/build.py _site/site --root _site`.
- **La racine du site** (ton oui du 23/12, à deux conditions). Avec `--root`, la racine devient un aiguillage :
  première visite → la présentation, dans la langue du navigateur ; dès que le visiteur a ouvert l’appli depuis la
  présentation, son navigateur s’en souvient et la racine le mène droit à l’appli ; une adresse avec ancre ou requête
  (`#fuel`, `?join=…`) va toujours à l’appli, adresse gardée (SOG-0278, les liens déjà donnés ne bougent pas) ;
  `?presentation` ou `/site/` montrent la présentation même à qui l’a déjà vue. Vérifié sur sept cas, sur ce poste,
  avec une appli factice.
  - *Condition 1, « un cookie qui désactive la première présentation » :* précisée par l’utilisateur le 23/12 (« site à
    la première visite, puis cookie, une fois l’appli installée, c’est-à-dire configurée »). La racine ne pose aucune
    marque : elle lit celle que le cadre tient dans `localStorage` (`sogFrame:configured`, `frame/lib/first_start.js`),
    posée dès que le poste a un trigramme ou un terrain habituel et retirée par « Tout réinitialiser ». Qui essaie et
    repart sans rien régler retrouve la présentation. Rien n’est envoyé à un serveur.
  - *Condition 2, « y revenir depuis la suite » :* l’adresse existe (`/site/`), le lien dans l’appli **n’existe pas
    encore** : un lien « Présentation » dans l’aide ou dans ⚙ Réglages › À propos, fichiers d’Aide et de Réglages. Tant
    qu’il manque, `--root` ne doit pas être activé dans `pages.yml` : la condition ne serait pas tenue. Sous le
    lanceur, la même page est à `/docs/site/index.fr.html`.
  - *Ce que cela change pour ceux qui utilisent déjà l’appli :* à la racine sans ancre, ils voient la présentation
    une fois, un clic les ramène à l’appli pour de bon. K231 lit le renvoi écrit par `build_pages.py --root-only` :
    ce renvoi reste écrit, puis remplacé ; le cas est à récrire par son propriétaire pour lire la page finale.
- **Langues.** Le tutoriel à l’écran (les trois cartes) est en quatre langues. « Premiers pas », la plaquette et le
  site sont écrits en français et en anglais (texte et quinze captures refaites en anglais le 23/12) ; allemand et
  espagnol : pas écrits, inscrits au registre de dette. L’appli s’appelle « Pilot » en anglais et « Pilote » en
  français : les deux pages suivent l’écran. Trois mots français vus sur l’écran anglais, à leurs propriétaires :
  « Base · Update (fr) » (bandeau de la base), « → Vol » (aide), « Plafond : FL121 » (profil de la Carte). Le site s’aiguille sur la langue du navigateur parmi celles qui existent, l’anglais par défaut.
- **ASR.** Le nom et la devise sont posés sur le site, les README (racine, `docs/`, `docs/en|de|es/`), `LICENSE.md`
  (éditeur ; droit d’auteur aux auteurs et contributeurs ; attribution dans ses mots), les tutoriels et cette note.
  Non fait : `LICENSES/*.txt`, textes des licences de tiers ; les manuels et l’aide, générés depuis les chapitres
  d’autres sessions (une ligne dans `frame/help/build_help.py` et dans `docs/tutorial/build_html.py` les signe tous).
- **Deux défauts des pages livrées**, contournés par le constructeur et laissés à leur propriétaire : B0, et les pages
  allemande et espagnole de « Mettre à jour » qui citent `installation.de.html` et `installation.es.html`, absentes.

## 7. Ce que cette note ne couvre pas

- Aucune mesure de durée : personne n’a chronométré l’installation.
- Captures prises sur un lanceur au réseau coupé : la lecture de l’état du travail est retenue par le script de capture
  pour que l’écran reste sur « Base aéronautique en construction… » comme chez un utilisateur connecté ; la base
  construite (espaces, voies) n’est donc montrée nulle part. Le navigateur, lui, avait le réseau : la page a lu seule
  le fond de carte et la météo (Open-Meteo), comme elle le fait chez tout utilisateur.
- Les comptes par pays (EAD, openAIP, BASULM) n’ont pas été recomptés ici ; ils sont hors du premier résultat.
- Rien n’a été essayé sur un vrai téléphone ni sur macOS ou Linux.
- Les deux actions GitHub n’ont jamais tourné : écrites et relues, le constructeur joué sur ce poste seulement. Le
  lien « Essayer dans le navigateur » vise `/v3/frame/` du site publié, que je n’ai pas ouvert (aucune requête sans
  ton mot).
