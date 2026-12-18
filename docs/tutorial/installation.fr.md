# Installer la suite SOG (version d'essai)

*[English version](installation.en.md)*

**Prenez le fichier xplane-web-suite-6.0.0-alpha.6.zip, pas l'archive « Source code » de l'étiquette.**

## Ce qu'il vous faut

- Un ordinateur sous **Windows** 10 ou 11, avec **Chrome ou Edge** : l'un des deux est nécessaire, la base aéronautique
  s'y construit. Sur **Mac**, le lanceur et les bibliothèques sont prévus, mais l'installation avec un Python de Homebrew
  n'est pas encore confirmée sur un Mac : dites-nous ce que vous voyez.
- Sous **Linux**, le lanceur (`lancer.sh`) est prévu avec **Python 3.11 à 3.14** : s'il manque, il propose de l'installer
  par le gestionnaire de paquets de votre distribution (apt, dnf, pacman ou zypper), avec votre mot de passe
  d'administrateur. La base se construit dans **Chrome, Chromium ou Edge**, retrouvés à leurs emplacements habituels
  (paquet de la distribution, `/opt`, snap) ; une version Flatpak n'est pas retrouvée. C'est **prévu, pas encore
  confirmé** : dites-nous ce que vous voyez.
- Une connexion à Internet pour installer et pour construire la base. Aucune durée n'est promise : elle dépend des pays
  choisis et de votre connexion.
- Aucun compte pour commencer. Pour la France détaillée : votre compte du SIA (gratuit).

## Installer

1. Dézippez le fichier où vous voulez (clic droit, « Extraire tout »). Vous obtenez le dossier
   `xplane-web-suite-6.0.0-alpha.6`.
2. Dans ce dossier, double-cliquez sur `lancer.cmd` (Mac et Linux : dans un terminal ouvert dans ce dossier,
   `sh lancer.sh`). Le lanceur installe Python s'il manque,
   démarre la suite et ouvre votre navigateur sur `http://127.0.0.1:8000/frame/`. Laissez sa fenêtre ouverte : la fermer
   arrête la suite. Si Windows demande confirmation pour un fichier venu d'Internet, acceptez.

## Le premier écran

La suite s'ouvre sur **Pilote › Carburant**. L'archive ne contient aucune donnée : sur un navigateur neuf, l'écran
l'annonce (« Aucune base aéronautique sur ce poste. »). La langue suit le navigateur ; pour la changer : roue dentée
(**Réglages**) › **Affichage** › **Langue**. La pastille « Trigramme ? » peut attendre.

Vous avez déjà lancé une version de la suite sur cet ordinateur ? Votre navigateur a gardé vos réglages et vos données.
Si l'écran annonce une erreur d'accès : Réglages › Où vivent vos données › « Couper l’accès ». Pour repartir d'un poste
neuf, effacez les données du site 127.0.0.1:8000 dans les réglages de votre navigateur : vos réglages, vos brouillons et
vos envois en attente sur ce navigateur sont alors perdus.

## Construire une base

1. Sur l'écran Carburant, touchez **« Construire une base »** : l'écran **Données** s'ouvre.
2. Dans **« Ajouter un pays »**, choisissez par exemple **France** : sa fiche s'ouvre.
3. **Sans compte**, touchez **« Construire ce pays »** : la base vient des sources publiques, dont openAIP (licence non
   commerciale) ; elle est moins détaillée qu'avec les publications officielles.
4. **Avec votre compte du SIA**, pour la France détaillée : sur la fiche, ouvrez la page du SIA, ajoutez au panier « La
   base XML du SIA (AIXM 4.5) du cycle », validez le panier et téléchargez le fichier `export_xml_bd_SIA_….zip`.
   Laissez-le dans votre dossier Téléchargements, puis touchez « Prendre le fichier téléchargé » : le lanceur le prend
   dans ce dossier. La suite ne voit jamais votre mot de passe. Si l'export du SIA est déjà dans vos Téléchargements, la suite le prend d'abord.
5. L'écran affiche **« Base construite. »** quand c'est fait. Avant de le quitter, préparez votre aéronef.

## Un aéronef

Le devis demande de connaître votre avion. Avec le réseau, sur l'écran **Données** :

1. Descendez jusqu'à **Aéronefs** et dépliez la ligne.
2. Dans « Types OACI, séparés par des virgules ou des espaces », saisissez le ou les codes de vos avions (par exemple
   `C172`).
3. Touchez **« Télécharger »** et attendez la fin, puis **« Construire »**. « Construire » seul donne une base sans
   types. Si la liste OACI des types ne répond pas, le secours est un PDF, qui demande les bibliothèques
   (voir « Pour lire les cartes PDF »).
4. Touchez **« Préparer un vol »**, en haut de l'écran, et choisissez votre type : Carburant l'indique « type publié ».

**Ou une fiche à la main**, avec les valeurs de votre manuel de vol : dans Carburant, sous le message « Aucune fiche :
créez-en une dans Maintenance › Aéronefs… », touchez **« Créer dans Maintenance »**, puis **« Nouvelle fiche »**, saisissez le code OACI du type
et « Appliquer la sélection ». Ouvrez la fiche, remplissez au moins **Croisière** (TAS et débit) et, dans **Carburant et
opération**, le carburant utilisable, le roulage et la réserve ; **« Enregistrer »**, puis « Appliquer la sélection ». Si
vous avez une fiche Little Navmap (`.lnmperf`), « Importer un fichier » la reprend.

## Un premier vol en cinq étapes

Revenez à **Pilote › Carburant**.

1. **Vol** : « Changer » pour choisir votre aéronef, puis le départ, l'arrivée (codes OACI) et le niveau.
2. **Route** : saisissez-la, ou touchez « Calculer A → B ».
3. **Météo** : avec le réseau, le vent est pris pour vous ; sinon saisissez-le.
4. **Résultat** : le carburant bloc, l'étape, le temps et le début de descente. C'est votre devis.
5. **Départ** : « Démarrer le vol ». La **Carte** s'ouvre sur votre route.

## Pour lire les cartes PDF

La base se construit sans rien de plus. Pour que la suite lise en plus les PDF (cartes VAC et eAIP avec leur calage,
points VFR des cartes VAC, plans au sol, procédures, fiches PDF), double-cliquez une fois sur
`installer_bibliotheques.cmd` (Mac et Linux : `sh installer_bibliotheques.sh`), répondez `o` à la lecture des PDF (l'OCR est
facultatif), puis relancez la suite. Sans ces bibliothèques, ces cartes restent non lues.

## Rattacher un dépôt plus tard

Construisez la base aéronautique avant de rattacher votre dépôt : une base d'aéronefs construite seule est alors mise
de côté, sans être effacée.

## Signaler un défaut

Touchez le bouton en forme d'insecte, en haut de l'écran (« Signaler un problème ou une demande »). Dites ce que vous
avez fait, ce que vous avez vu et ce que vous attendiez : la première ligne sert de résumé. Puis, sur tout appareil :

- « Ouvrir un ticket GitHub » : la page des tickets du projet (compte GitHub gratuit) s'ouvre, déjà remplie ; relisez et
  validez. Un texte trop long est copié : collez-le dans la page.
- « Copier le signalement » : le même texte, pour l'envoyer autrement ; son titre porte en plus `[SOG-VIRTUAL]`, le repère de la suite.

Le titre du ticket commence par la sorte choisie entre crochets (`[BUG]`, `[REQUEST]`…), puis le module et votre titre. **Le ticket est public** : n'y mettez ni mot de passe, ni jeton, ni donnée
personnelle. Les captures d'écran se glissent dans la page GitHub. Le bouton « Envoyer » n'apparaît que si un dépôt de
données est rattaché : il écrit dans ce dépôt, pas chez nous.

## Les sites contactés

Liste lue dans le code, pas mesurée sur le réseau : elle n'est pas exhaustive, surtout pour les anciennes pages.

| Site | Pour quoi, et quand |
|---|---|
| nomads.ncep.noaa.gov | La météo mondiale, au démarrage du lanceur puis toutes les 6 heures (voir ci-dessous pour la couper) |
| tiles.openfreemap.org | Le fond de carte, dès qu'une carte s'affiche |
| s3.amazonaws.com | Le relief, avec le fond de carte |
| tiles.versatiles.org, opentopomap.org | Un autre fond de carte, seulement si vous le choisissez |
| nms.aim.faa.gov | Les routes de l'Atlantique, à l'ouverture de Carburant |
| aviationweather.gov | La météo des terrains de votre vol (METAR, TAF) |
| api.open-meteo.com | Les vents et températures de votre vol |
| overpass-api.de | Le plan au sol d'un terrain, après la lecture de ses procédures |
| api.ivao.aero | Votre dernier vol, votre position, les contrôleurs : seulement avec votre identifiant IVAO |
| api.vatsim.net, data.vatsim.net | Les mêmes usages sur VATSIM, seulement avec votre identifiant |
| simbrief.com | Votre dernier plan SimBrief, au bouton ; et les consommations, au bouton « Télécharger » des aéronefs |
| doc8643.icao.int (secours : cfapps.icao.int) | Les types d'aéronefs de l'OACI, au bouton « Télécharger » |
| learningzone.eurocontrol.int | Les performances des types, au bouton « Télécharger » |
| www.wikidata.org, en.wikipedia.org | Un type dont la fiche OACI est incomplète, au bouton « Télécharger » |
| www.aviationfanatic.com | En dernier recours pour un type, au bouton « Télécharger » |
| www.sia.aviation-civile.gouv.fr | Les procédures des terrains français (eAIP), aux boutons « Télécharger » et « Construire » et à la lecture des procédures d'un terrain ; dans ces mêmes travaux, la liste des cartes VAC du cycle, demandée une fois par cycle (jamais par terrain) |
| s3.openaip.net | La base aéronautique, au bouton « Construire » (openAIP, licence non commerciale) |
| services6.arcgis.com, aip.enaire.es, aip.dfs.de | La base des États-Unis, de l'Espagne ou de l'Allemagne, au bouton « Construire » |
| www.ead.eurocontrol.int | Les publications d'un pays lu par l'EAD, au geste « Lire avec l'EAD », seulement avec vos identifiants EAD |
| metar.vatsim.net, avwx.rest | La météo sans lanceur ; avwx.rest seulement avec une clé saisie |
| cdn.jsdelivr.net | La base mondiale des aérodromes, quand une ancienne page rencontre un terrain inconnu |
| flotte.defa-virtual.fr | Le site d'une compagnie, seulement si une compagnie est réglée |
| api.github.com, gitlab.com, framagit.org | Le dépôt de données d'une compagnie ou les mises à jour, seulement si vous les réglez |

Les **anciennes pages** en contactent d'autres, parfois dès l'ouverture : le Planificateur va chercher sur les sites
des aéronefs ci-dessus un type qui n'a pas de fiche ici ; d'autres pages utilisent tile.openstreetmap.org,
vector.openstreetmap.org, server.arcgisonline.com, unpkg.com, atc-bookings.vatsim.net et archive-api.open-meteo.com
(relevé dans le code, sans vérifier quand).
Le rafraîchissement complet des types, dans l'ancien Planificateur, contacte aussi airframedb.com.

**Couper la météo du démarrage** : dans PowerShell, ouvert dans le dossier de la suite, tapez
`$env:SOG_NO_WEATHER_AUTO='1'; .\lancer.cmd` (Mac et Linux : `SOG_NO_WEATHER_AUTO=1 sh lancer.sh`). Elle reste coupée tant que la
suite est lancée ainsi.
