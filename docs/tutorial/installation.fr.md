# Installer la suite SOG (version d'essai)

**Prenez le fichier xplane-web-suite-6.0.0-alpha.6.zip, pas l'archive « Source code » de l'étiquette.**

[English version](installation.en.md) (ancienne version, pas encore à jour)

## Ce qu'il vous faut

- Un ordinateur sous **Windows** 10 ou 11, avec Chrome ou Edge. Sur **Mac**, le lanceur et les bibliothèques sont
  prévus, mais l'installation avec un Python de Homebrew n'est pas encore confirmée sur un Mac (SOG-0899) : dites-nous
  ce que vous voyez.
- Une connexion à Internet pour installer et pour construire la base. Aucune durée n'est promise : elle dépend des pays
  choisis et de votre connexion.
- Aucun compte pour commencer. Pour la France détaillée : votre compte du SIA (gratuit).

## Installer

1. Dézippez le fichier où vous voulez (clic droit, « Extraire tout »). Vous obtenez le dossier
   `xplane-web-suite-6.0.0-alpha.6`.
2. Double-cliquez sur `installer_bibliotheques.cmd` (Mac : `sh installer_bibliotheques.sh`) et répondez `o` à la
   lecture des PDF ; l'OCR est facultatif. Si le script dit que Python est introuvable, faites d'abord l'étape 3.
3. Double-cliquez sur `lancer.cmd` (Mac : `sh lancer.sh`). Le lanceur installe Python s'il manque, démarre la suite
   et ouvre votre navigateur sur `http://127.0.0.1:8000/frame/`. Laissez sa fenêtre ouverte : la fermer arrête la suite. Si
   Windows demande confirmation pour un fichier venu d'Internet, acceptez.

## Le premier écran

La suite s'ouvre sur **Pilote › Carburant**. Elle ne contient aucune donnée : la première étape le dit (« Aucune base
aéronautique sur ce poste. »). La langue suit le navigateur ; pour la changer : roue dentée (**Réglages**) ›
**Affichage** › **Langue**. La pastille « Trigramme ? » peut attendre.

## Construire une base

1. Sur l'écran Carburant, touchez **« Construire une base »** : l'écran **Données** s'ouvre.
2. Dans **« Ajouter un pays »**, choisissez par exemple **France** : sa fiche s'ouvre.
3. **Sans compte**, touchez **« Construire ce pays »** : la base vient des sources publiques (openAIP, par exemple) ;
   elle est moins détaillée qu'avec les publications officielles.
4. **Avec votre compte du SIA**, pour la France détaillée : sur la fiche, ouvrez la page du SIA, ajoutez au panier « La
   base XML du SIA (AIXM 4.5) du cycle », validez le panier et téléchargez le fichier `export_xml_bd_SIA_….zip`. Laissez-le
   dans Téléchargements, puis touchez « Prendre le fichier téléchargé ». La suite ne voit jamais votre mot de passe.
5. Quand l'écran affiche **« Base construite. »**, touchez **« Préparer un vol »**.

## Un aéronef

Le devis demande une fiche de votre aéronef.

1. Roue dentée › **Affichage** › **Niveau** : **Complet**. Puis, en haut à gauche, « Pilote » › **Maintenance** ›
   **Fiches**, onglet **Fiches**.
2. **« Nouvelle fiche »**, saisissez le code OACI du type, puis « Appliquer la sélection ».
3. Ouvrez la fiche et remplissez au moins : **Croisière** (TAS et débit), et dans **Carburant et opération** le
   carburant utilisable, le roulage et la réserve, avec les valeurs de votre manuel de vol.
4. **« Enregistrer »**, puis « Appliquer la sélection ».

Si vous avez une fiche Little Navmap (`.lnmperf`), « Importer un fichier » la reprend.

## Un premier vol en cinq étapes

Revenez à **Pilote › Carburant**.

1. **Vol** : « Changer » pour choisir votre fiche, puis le départ, l'arrivée (codes OACI) et le niveau.
2. **Route** : saisissez-la, ou touchez « Calculer A → B ».
3. **Météo** : avec le réseau, le vent est pris pour vous ; sinon saisissez-le.
4. **Résultat** : le carburant bloc, l'étape, le temps et le début de descente. C'est votre devis.
5. **Départ** : « Démarrer le vol ». La **Carte** s'ouvre sur votre route.

## Signaler un défaut

Ouvrez [la page des signalements sur GitHub](https://github.com/woyczek/flight_planner/issues/new) (compte GitHub gratuit). Dites l'écran, ce que vous avez
fait, ce que vous avez vu, ce que vous attendiez, et la version : 6.0.0-alpha.6. N'y mettez ni mot de passe, ni jeton,
ni donnée personnelle. N'utilisez pas le bouton « Envoyer » de l'écran « Signaler un problème » : sans dépôt de
compagnie, votre signalement reste sur votre poste.

## Les sites contactés

Liste lue dans le code, pas mesurée sur le réseau : elle n'est pas exhaustive, surtout pour les anciennes pages.

| Quand | Sites |
|---|---|
| Au démarrage du lanceur | nomads.ncep.noaa.gov (météo mondiale) ; le dépôt de données d'une compagnie, seulement s'il est réglé |
| Quand vous ouvrez les écrans | tiles.openfreemap.org et s3.amazonaws.com (fond de carte et relief ; tiles.versatiles.org ou opentopomap.org si vous choisissez ces fonds) ; nms.aim.faa.gov (routes de l'Atlantique) ; overpass-api.de (sol d'un terrain) ; aviationweather.gov et api.open-meteo.com (météo d'un vol) ; api.ivao.aero et api.vatsim.net (dernier vol, si votre identifiant est réglé) ; cdn.jsdelivr.net et flotte.defa-virtual.fr (anciennes pages seulement ; le second si une compagnie est réglée) |
| Après un réglage ou un geste | api.ivao.aero et data.vatsim.net (position, ATIS) ; simbrief.com ; metar.vatsim.net et avwx.rest ; api.github.com, gitlab.com et framagit.org (dépôt, mises à jour) ; openAIP, le relief et les services d'information aéronautique (construction de la base) |
