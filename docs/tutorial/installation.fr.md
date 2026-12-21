# Installer la suite sous Windows, pas à pas

*[English version](installation.en.md) · [Mac et Linux](installation.mac-linux.fr.md)*

Cette page vous mène de rien à votre premier vol tracé sur la carte. Il ne vous faut **aucun compte**, **aucun mot de
passe**, et vous **ne tapez aucune commande**. Chaque étape est une seule chose à faire. Après elle, la page dit ce que
vous devez voir, et quoi faire si vous ne le voyez pas.

Certaines étapes font attendre. La page dit ce que vous verrez pendant l’attente. Elle ne donne aucune durée : le temps
dépend de votre ordinateur et de votre connexion à Internet, et personne ne l’a encore mesuré.

## Ce qu’il vous faut

- Un ordinateur sous **Windows 10 ou Windows 11**. (Sous Mac ou Linux, lisez plutôt
  [cette page](installation.mac-linux.fr.md).)
- Un **navigateur**. Un navigateur est le programme qui sert à visiter des sites web : Chrome, Edge, Firefox… La suite
  s’y ouvre. Testé avec Chrome et Edge.
- Une **connexion à Internet**.
- Vous pouvez vous arrêter après n’importe quelle étape et revenir plus tard, sauf au milieu d’une attente.

## Étape 1. Télécharger le fichier

Ouvrez la page de téléchargement du projet, celle qu’on vous a donnée. Repérez le fichier dont le nom commence par
`xplane-web-suite-` et finit par `.zip`, par exemple `xplane-web-suite-6.0.0-alpha.7.zip`. Cliquez dessus. Votre
navigateur l’enregistre, le plus souvent dans le dossier **Téléchargements** (un dossier est un endroit où des fichiers
sont rangés ensemble).

Un fichier `.zip` est un dossier écrasé dans un seul fichier, comme des habits pressés dans un sac.

**Prenez ce fichier, pas les deux qui s’appellent « Source code ».** La page liste aussi « Source code (zip) » et
« Source code (tar.gz) » : ce ne sont pas la suite et elles ne démarreront pas.

**Vous devez voir** le fichier dans la liste des téléchargements de votre navigateur. Si votre navigateur demande s’il
faut le conserver, conservez-le. Si vous ne le trouvez pas : ouvrez l’**Explorateur de fichiers** (l’icône de dossier
dans la barre en bas de l’écran), puis **Téléchargements** dans la colonne de gauche.

## Étape 2. Dézipper le fichier

« Dézipper » veut dire sortir le dossier de son sac. Dans **Téléchargements**, faites un **clic droit** sur le fichier
zip (un clic avec le bouton droit de la souris), choisissez **Extraire tout…**, puis cliquez sur **Extraire**.

**Vous devez voir** un nouveau dossier nommé `xplane-web-suite-6.0.0-alpha.7` s’ouvrir tout seul, avec des fichiers et
des dossiers dedans.

Si vous ne voyez que le fichier zip et une fenêtre qui ressemble à un dossier mais s’appelle encore « Dossier
compressé », vous avez ouvert le sac sans rien en sortir : revenez en arrière et choisissez **Extraire tout…**.
Ne lancez rien depuis l’intérieur du sac : le lanceur de l’étape suivante ne trouverait pas ses autres fichiers.

## Étape 3. Démarrer le lanceur

Le **lanceur** est le petit programme qui démarre la suite à votre place. Dans le dossier que vous venez d’ouvrir,
repérez le fichier nommé `lancer` (Windows peut cacher sa fin `.cmd` ; son type dit « Script de commande Windows »).
**Double-cliquez** dessus (deux clics rapides avec le bouton gauche).

**Vous devez voir** soit une fenêtre noire avec du texte blanc (passez à l’étape 5), soit une fenêtre de Windows qui
pose une question (passez à l’étape 4).

Si rien ne se passe au bout de quelques secondes, double-cliquez une seule fois de plus : deux fenêtres noires se
gêneraient.

## Étape 4. Répondre à Windows, s’il pose une question

Votre fichier vient d’Internet : Windows peut donc demander si vous lui faites confiance. C’est Windows qui veille sur
vous. Le fichier est celui que vous avez téléchargé à l’étape 1.

- Si une fenêtre dit que Windows **a protégé votre ordinateur** : cliquez sur **Informations complémentaires**, puis
  sur **Exécuter quand même**.
- Si une fenêtre demande si vous voulez ouvrir ou exécuter ce fichier : cliquez sur **Ouvrir** ou **Exécuter**.
- Si aucune fenêtre ne demande rien, passez à l’étape 5.

Nous n’avons pas relevé les mots exacts sur chaque version de Windows. Si votre fenêtre dit autre chose, dites-nous ce
qu’elle dit.

## Étape 5. Attendre, et laisser la fenêtre noire ouverte

Une fenêtre noire affiche des lignes de texte blanc. C’est le lanceur au travail : ses lignes sont écrites en français,
et la page que vous allez utiliser suit la langue de votre navigateur. Ne faites rien. Laissez défiler les lignes.

**Fermer cette fenêtre noire arrête la suite.** Vous pouvez cliquer sur une autre fenêtre, ou réduire celle-ci (le
bouton « – » en haut à droite), mais ne la fermez pas pendant que vous utilisez la suite.

**Si votre ordinateur n’a pas Python.** La suite a besoin d’un programme appelé Python (c’est le langage dans lequel la
suite est écrite). S’il manque, la première ligne dit « Python est introuvable : installation… » et le lanceur
l’installe tout seul. Beaucoup de lignes défilent pendant un moment : c’est normal. Il ne demande aucun mot de passe.

**Si le lanceur n’a pas pu installer Python.** Il écrit alors « Python n’a pas pu etre installe automatiquement » et
une page web s’ouvre : python.org. Sur cette page, cliquez sur **Download Python** et ouvrez le fichier qui se
télécharge. Dans la première fenêtre de son installateur, **cochez la case « Add python.exe to PATH »** en bas, puis
cliquez sur **Install Now**. Quand il dit que c’est fini, fermez la fenêtre noire et reprenez à l’étape 3.

**Vous devez voir**, à la fin des lignes, « Suite servie sur http://127.0.0.1:8000/ » puis « Laissez cette fenêtre
ouverte pendant l’utilisation ». La suite tourne.

## Étape 6. Trouver la première page

Votre navigateur s’ouvre tout seul sur une page de votre propre ordinateur, dont l’adresse commence par
`http://127.0.0.1:8000/frame/`. Rien ne sort de votre ordinateur pour l’afficher.

![La première page : pas encore de base aéronautique](img/install_1_first_screen.fr.png)

**Vous devez voir** les mots « Base aéronautique pas encore construite sur ce poste. » et un bouton bleu « Construire une base ».

Si aucun navigateur ne s’est ouvert : prenez l’adresse écrite après « Suite servie sur » dans la fenêtre noire, tapez-la
dans la barre en haut de votre navigateur et ajoutez `frame/` à la fin. Le nombre après les deux-points peut ne pas être
8000 : si un autre programme l’utilise déjà, le lanceur prend le numéro libre suivant (8001, 8002…) et l’écrit dans la
fenêtre noire.

> **Point d’étape : la suite est ouverte.** Si vous vous arrêtez ici, rien n’est perdu. La carte est le bouton
> **Carte** en haut de la page : il ouvre un panneau qui dit « Aucun vol prévu : préparez-le dans Carburant ». La carte
> ne trace une route que lorsqu’un vol existe : c’est l’étape 21.
>
> ![Le panneau Carte, avant tout vol](img/install_0_map.fr.png)

## Étape 7. Cliquer sur « Construire une base »

Une **base aéronautique** est la liste des aérodromes, des espaces aériens et des balises d’un pays. La suite en a
besoin pour préparer un vol, et elle arrive vide. Cliquez sur le bouton bleu **Construire une base**.

**Vous devez voir** une nouvelle page nommée **Données**, avec un menu « Ajouter un pays ».

![La page Données, avec le menu « Ajouter un pays »](img/install_2_data.fr.png)

## Étape 8. Choisir votre pays

Cliquez sur le menu **Ajouter un pays** et cliquez sur **France (métropole et outre-mer)**. (Tout autre pays de la
liste fonctionne de la même façon.)

**Vous devez voir** la fiche du pays s’ouvrir à droite de la page (sous la page sur un téléphone). Elle liste les
sources du pays, c’est-à-dire ce que le bouton va prendre, et d’où.

![La fiche de la France, avec le bouton « Construire ce pays »](img/install_3_card.fr.png)

Lisez-la. C’est la seule étape qui fait chercher quelque chose sur Internet à la suite, et la fiche dit quoi, et dans
quelles sources, avant que vous disiez oui.

Si la fiche dit qu’un fichier du SIA est « à prendre à la main » : c’est la source plus détaillée, et elle demande un
compte. Vous pouvez la laisser pour plus tard (voir « Pour aller plus loin », à la fin). L’étape suivante marche sans
elle.

## Étape 9. Cliquer sur « Construire ce pays »

Cliquez sur le bouton bleu **Construire ce pays**.

**Vous devez voir** le haut de la page dire « Construction en cours : … » suivi de ce qu’elle fait à cet instant. La
suite lit des sources publiques sur Internet (dont openAIP, dont les données sont libres pour un usage non commercial)
et écrit votre base. **Attendez que la page dise « Base construite. »** Ne fermez pas la fenêtre noire, et ne fermez
pas la page.

Si la page dit qu’une source n’a pas répondu, attendez un peu et cliquez de nouveau sur **Construire ce pays**.

## Étape 10. Ouvrir la partie « Aéronefs »

Le plan de carburant a besoin de connaître votre aéronef. Toujours sur la page **Données**, descendez jusqu’à la ligne
**Aéronefs** et cliquez dessus pour la déplier.

**Vous devez voir** un cadre « Aéronefs : télécharger, construire, purger », avec un champ « Types OACI, séparés par des
virgules ou des espaces », et trois boutons **Télécharger**, **Construire** et **Purger**.

![La partie Aéronefs, dépliée](img/install_4_aircraft.fr.png)

## Étape 11. Taper le code de votre aéronef

Un **type OACI** est le code court d’un modèle d’aéronef, quatre signes au plus : `C172` pour un Cessna 172, `A320`
pour un Airbus A320. Cliquez dans le champ et tapez le code de votre aéronef, par exemple `C172`. Pour plusieurs,
séparez-les par une espace.

## Étape 12. Cliquer sur « Télécharger »

Cliquez sur **Télécharger**. La suite va chercher la description de chaque type dans des listes publiques (aucun
compte). La page montre qu’elle travaille. **Attendez qu’elle ait fini de travailler.**

## Étape 13. Cliquer sur « Construire »

Cliquez sur **Construire**. **Attendez qu’elle ait fini de travailler.** Ne cliquez sur **Construire** qu’une fois
**Télécharger** terminé : « Construire » seul donne une base sans types.

Si les listes ne répondent pas pour votre type, vous pouvez saisir à la main les chiffres de votre aéronef, d’après son
manuel de vol : voir « Pour aller plus loin ».

## Étape 14. Cliquer sur « Préparer un vol »

Cliquez sur **Préparer un vol** en haut de la page. Vous revenez sur **Pilote › Carburant**.

**Vous devez voir** la page « Carburant et niveau », avec une étape **Vol**, et plus la ligne « Aucune base
aéronautique ».

## Étape 15. Choisir votre aéronef

Sous « Vol », cliquez sur **Changer** (avec la loupe), tapez votre aéronef (son type, `C172`), et cliquez dessus dans la
liste.

![L’étape Vol : aéronef, aérodromes et niveau](img/install_6_flight_1.fr.png)

## Étape 16. Taper les deux aérodromes

Dans **Départ**, tapez les quatre lettres de l’aérodrome que vous quittez, par exemple `LFPO`. Dans **Arrivée**, tapez
celui où vous allez, par exemple `LFRN`.

## Étape 17. Taper un niveau, puis cliquer sur « Suivant · Route »

Dans **Niveau (FL)**, tapez un niveau de vol : la hauteur à laquelle vous volez, en centaines de pieds. Pour un avion
léger, `060` est un bon premier essai. Cliquez ensuite sur **Suivant · Route**.

Si votre fenêtre est très large, les cinq parties du vol s’affichent sur une seule page et il n’y a pas de bouton
**Suivant** : remplissez-les de haut en bas, et sautez les clics sur « Suivant » des étapes 17 à 20.

**Vous devez voir** l’étape **Route** : un champ « Route », et un bouton **Calculer A → B**.

![L’étape Route](img/install_6_flight_2.fr.png)

## Étape 18. Cliquer sur « Calculer A → B », puis « Suivant · Météo »

**Calculer A → B** écrit une route droite entre vos deux aérodromes. Cliquez dessus, puis cliquez sur
**Suivant · Météo**.

**Vous devez voir** la route écrite dans le champ, et sa distance juste dessous.

## Étape 19. Cliquer sur « Suivant · Résultat »

Sur l’étape **Météo**, avec votre connexion à Internet, le vent est lu pour vous. Cliquez sur **Suivant · Résultat**.

![L’étape Météo](img/install_6_flight_3.fr.png)

## Étape 20. Lire votre résultat, puis cliquer sur « Suivant · Départ »

L’étape **Résultat** est votre plan de carburant : le carburant à embarquer, la durée du vol, et l’endroit où commencer
la descente. Lisez-le, puis cliquez sur **Suivant · Départ**.

![L’étape Résultat](img/install_6_flight_4.fr.png)

## Étape 21. Cliquer sur « Démarrer le vol »

La dernière étape donne un résumé sur une seule fiche. Cliquez sur **Démarrer le vol**.

![L’étape Départ, avec « Démarrer le vol »](img/install_6_flight_5.fr.png)

**Vous devez voir la Carte s’ouvrir sur votre route.** C’est votre première carte. Vous avez terminé.

## Pour aller plus loin

- **Avec un compte au SIA** (le service français de l’information aéronautique ; le compte est gratuit), la base de la
  France est plus détaillée. Sur la fiche de la France, ouvrez la page du SIA, ajoutez « La base XML du SIA (AIXM 4.5) du
  cycle » au panier, validez le panier (il ne coûte rien) et téléchargez le fichier `export_xml_bd_SIA_….zip`. Laissez-le
  dans votre dossier **Téléchargements**, puis cliquez sur **Prendre le fichier téléchargé** sur la fiche. La suite ne
  voit jamais votre mot de passe.
- **Une fiche à la main pour un aéronef**, avec les chiffres de votre manuel de vol : dans Carburant, sous le message
  « Aucune fiche : créez-en une dans Maintenance › Aéronefs… », cliquez sur **Créer dans Maintenance**, puis sur
  **Nouvelle fiche**, saisissez le code OACI du type et « Appliquer la sélection ». Ouvrez la fiche et remplissez au
  moins **Croisière** (vitesse et débit de carburant) et, dans **Carburant et exploitation**, le carburant utilisable,
  le roulage et la réserve ; puis **Enregistrer** et « Appliquer la sélection ». Si vous avez une fiche Little Navmap
  (`.lnmperf`), « Importer un fichier » la prend.
- **Les cartes en PDF** (cartes VAC et eAIP, plans au sol, procédures) : voir « Pour lire les cartes PDF » plus bas.
- **Votre nom et votre langue** : la roue dentée en haut de la page (**Réglages**) contient votre trigramme (trois
  lettres qui vous représentent), que le compte rendu emploie pour vous reconnaître, et la langue (la suite suit votre
  navigateur). La pastille « Trigramme ? » peut attendre.
- **Vous rejoignez une compagnie ?** Utilisez le lien « Vous rejoignez une compagnie ? Commencez ici » sous le bouton
  de la première page.
- **Vos prochains vols** : le bouton « ? » en haut de la page ouvre le manuel et les courts tutoriels, dont
  « Préparer un vol ».
- **Vous avez déjà lancé une version de la suite sur cet ordinateur ?** Votre navigateur a gardé vos réglages et vos
  données. Si la page annonce une erreur d’accès : Réglages › Où vivent vos données › « Couper l’accès ». Pour repartir
  d’un poste neuf, effacez les données du site 127.0.0.1:8000 dans les réglages de votre navigateur : vos réglages, vos
  brouillons et vos envois en attente sur ce navigateur sont alors perdus.

## Pour lire les cartes PDF

La base se construit sans rien de plus. Pour que la suite lise en plus les PDF (cartes VAC et eAIP avec leur calage,
points VFR des cartes VAC, plans au sol, procédures, fiches PDF), double-cliquez une fois sur
`installer_bibliotheques.cmd` (Mac et Linux : `sh installer_bibliotheques.sh`), répondez `o` à la lecture des PDF (l’OCR est
facultatif), puis relancez la suite. Sans ces bibliothèques, ces cartes restent non lues.

## Rattacher un dépôt plus tard

Construisez la base aéronautique avant de rattacher votre dépôt : une base d’aéronefs construite seule est alors mise
de côté, sans être effacée.

## Signaler un défaut

Touchez le bouton en forme d’insecte, en haut de l’écran (« Signaler un problème ou une demande »). Dites ce que vous
avez fait, ce que vous avez vu et ce que vous attendiez : la première ligne sert de résumé. Puis, sur tout appareil :

- « Ouvrir un ticket GitHub » : la page des tickets du projet (compte GitHub gratuit) s’ouvre, déjà remplie ; relisez et
  validez. Un texte trop long est copié : collez-le dans la page.
- « Copier le signalement » : le même texte, pour l’envoyer autrement ; son titre porte en plus `[SOG-VIRTUAL]`, le repère de la suite.

Le titre du ticket commence par la sorte choisie entre crochets (`[BUG]`, `[REQUEST]`…), puis le module et votre titre. **Le ticket est public** : n’y mettez ni mot de passe, ni jeton, ni donnée
personnelle. Les captures d’écran se glissent dans la page GitHub. Le bouton « Envoyer » n’apparaît que si un dépôt de
données est rattaché : il écrit dans ce dépôt, pas chez nous.

## Les sites contactés

Liste lue dans le code, pas mesurée sur le réseau : elle n’est pas exhaustive, surtout pour les anciennes pages.

| Site | Pour quoi, et quand |
|---|---|
| nomads.ncep.noaa.gov | La météo mondiale, au démarrage du lanceur puis toutes les 6 heures (voir ci-dessous pour la couper) |
| tiles.openfreemap.org | Le fond de carte, dès qu’une carte s’affiche |
| s3.amazonaws.com | Le relief, avec le fond de carte |
| tiles.versatiles.org, opentopomap.org | Un autre fond de carte, seulement si vous le choisissez |
| nms.aim.faa.gov | Les routes de l’Atlantique, à l’ouverture de Carburant |
| aviationweather.gov | La météo des terrains de votre vol (METAR, TAF) |
| api.open-meteo.com | Les vents et températures de votre vol |
| overpass-api.de | Le plan au sol d’un terrain, après la lecture de ses procédures |
| api.ivao.aero | Votre dernier vol, votre position, les contrôleurs : seulement avec votre identifiant IVAO |
| api.vatsim.net, data.vatsim.net | Les mêmes usages sur VATSIM, seulement avec votre identifiant |
| simbrief.com | Votre dernier plan SimBrief, au bouton ; et les consommations, au bouton « Télécharger » des aéronefs |
| doc8643.icao.int (secours : cfapps.icao.int) | Les types d’aéronefs de l’OACI, au bouton « Télécharger » |
| learningzone.eurocontrol.int | Les performances des types, au bouton « Télécharger » |
| www.wikidata.org, en.wikipedia.org | Un type dont la fiche OACI est incomplète, au bouton « Télécharger » |
| www.aviationfanatic.com | En dernier recours pour un type, au bouton « Télécharger » |
| www.sia.aviation-civile.gouv.fr | Les procédures des terrains français (eAIP), aux boutons « Télécharger » et « Construire » et à la lecture des procédures d’un terrain ; dans ces mêmes travaux, la liste des cartes VAC du cycle, demandée une fois par cycle (jamais par terrain) |
| s3.openaip.net | La base aéronautique, au bouton « Construire » (openAIP, licence non commerciale) |
| services6.arcgis.com, aip.enaire.es, aip.dfs.de | La base des États-Unis, de l’Espagne ou de l’Allemagne, au bouton « Construire » |
| www.ead.eurocontrol.int | Les publications d’un pays lu par l’EAD, au geste « Lire avec l’EAD », seulement avec vos identifiants EAD |
| metar.vatsim.net, avwx.rest | La météo sans lanceur ; avwx.rest seulement avec une clé saisie |
| cdn.jsdelivr.net | La base mondiale des aérodromes, quand une ancienne page rencontre un terrain inconnu |
| flotte.defa-virtual.fr | Le site d’une compagnie, seulement si une compagnie est réglée |
| api.github.com, gitlab.com, framagit.org | Le dépôt de données d’une compagnie ou les mises à jour, seulement si vous les réglez |

Les **anciennes pages** en contactent d’autres, parfois dès l’ouverture : le Planificateur va chercher sur les sites
des aéronefs ci-dessus un type qui n’a pas de fiche ici ; d’autres pages utilisent tile.openstreetmap.org,
vector.openstreetmap.org, server.arcgisonline.com, unpkg.com, atc-bookings.vatsim.net et archive-api.open-meteo.com
(relevé dans le code, sans vérifier quand).
Le rafraîchissement complet des types, dans l’ancien Planificateur, contacte aussi airframedb.com.

**Couper la météo du démarrage** : dans PowerShell, ouvert dans le dossier de la suite, tapez
`$env:SOG_NO_WEATHER_AUTO='1'; .\lancer.cmd` (Mac et Linux : `SOG_NO_WEATHER_AUTO=1 sh lancer.sh`). Elle reste coupée tant que la
suite est lancée ainsi.
