# Pilote — préparez, volez, racontez

*Plaquette de présentation de Pilote, édité par ASR — Aeronautics Software Resources (« Aviate, Source, Release »). Source du texte de la page `index.fr.html` du même dossier :
une phrase changée ici se change aussi là-bas.*

> **Pour la simulation de vol seulement.** Rien ici ne sert à préparer ou à conduire un vol réel.

## En une phrase

Pilote rassemble, dans une seule application, ce qu’il faut pour un vol virtuel : le carburant et le niveau, la carte,
la météo, le compte rendu et le carnet de vos vols. Elle marche sur un téléphone comme sur un ordinateur.

<!-- Cette ligne suit la phrase de l'appli en ligne (TEXT.online de frame/aerodb/base_absent.js), « En ligne, » / « Online, » à la place de son en-tête, sans « ici » / « here » : si elle change là-bas, elle change ici. -->
En ligne, le devis marche, en ligne droite. Pour calculer une route, avec les voies aériennes, les départs et les arrivées, installez la suite sur un ordinateur.

## Un premier devis en trois saisies

Un aéronef, un départ, une arrivée : le carburant et le temps de vol s’affichent aussitôt, en bas de l’écran. Aucun
compte à ouvrir, aucun mot de passe, aucune commande à taper. Les aérodromes du monde et une liste d’aéronefs sont
livrés avec l’application ; des fiches d’exemple permettent d’essayer tout de suite.

![Le devis sur un ordinateur : la décision du niveau à gauche, le vol sur la carte à droite](../tutorial/img/premiers_pas_14_bureau_devis.fr.png)

## Ce que vous faites avec

| | |
| --- | --- |
| **Préparer** | Carburant bloc, délestage, temps de vol, début de descente. Un dessin compare chaque niveau de vol : le plus économique, le plus rapide, le vôtre. |
| **Carte** | Votre route sur une carte aéronautique, avec sa coupe : relief, montée, croisière, descente. Espaces, terrains, balises et voies, lus dans la base aéronautique de votre ordinateur : celle de votre pays se prépare seule, les autres s’ajoutent en un geste quand un vol en a besoin. |
| **Météo** | La météo des terrains du trajet et le vent prévu le long de la route, à votre niveau. |
| **Compte rendu** | Le vol terminé se raconte en quelques champs, préremplis depuis votre préparation et, si vous volez en réseau, depuis IVAO ou VATSIM. |
| **Mes vols** | Votre carnet : chaque vol préparé, volé, rendu. |
| **Compagnie** | Pour une compagnie virtuelle : missions, flotte, affectations. Des familles de missions variées, de l’évacuation sanitaire au ravitaillement en vol. |

## Trois niveaux, un seul écran

L’application s’ouvre au niveau **Découverte** : cinq entrées, rien de plus. **Courant** puis **Complet** ajoutent les
outils à mesure que vous en avez besoin. Vous changez de niveau quand vous voulez, dans les Réglages.

## Vos données restent chez vous

- Seul, tout reste sur votre appareil et sur votre ordinateur. Il n’y a ni serveur de la suite, ni compte de la suite.
- Dans une compagnie virtuelle, votre dossier de pilote est synchronisé avec le dépôt de cette compagnie, qu’elle héberge là où elle l’a choisi, et avec lui seul : vos comptes rendus (avec vos numéros IVAO et VATSIM si vous les avez réglés), vos carnets de mission, vos réglages de carburant, votre flotte personnelle, vos signalements, le journal de vos vols sur le site de la compagnie, vos modèles, vos notes de suivi et vos disponibilités, si vous en saisissez. Votre vol en cours n’y part que sur votre geste (« Envoyer ce vol à mes appareils », « Tout envoyer », ou un toucher sur la pastille « Données » de l’en-tête).
- Un signalement fait sans compagnie ouvre une page préremplie du projet sur GitHub : il n’est créé, et public, que si vous le validez ; n’y mettez ni mot de passe ni donnée personnelle.
- Pour la météo, les cartes et les réseaux de vol, l’application lit des sites publics, dont la NOAA (nomads.ncep.noaa.gov) pour la météo, à la demande : téléchargée seule quand l’écran Météo s’ouvre, au plus une fois par 6 h. Une clé que vous réglez pour l’un de ces services n’est envoyée qu’à lui ; dans une compagnie virtuelle, ces demandes peuvent passer par l’ordinateur de la compagnie, qui les exécute et peut les voir.
- Les données aéronautiques viennent des sources officielles (les publications d’information aéronautique des pays,
  par exemple le SIA en France) et de sources ouvertes (OpenStreetMap, openAIP, Open-Meteo). L’application
  télécharge elle-même les sources officielles, pour votre pays d’abord ; celles qui sont réservées à l’usage personnel, seulement après que vous l’avez certifié. Elle dit toujours d’où vient ce qu’elle montre.
- Un compte chez un tiers (IVAO, VATSIM, SimBrief, le service d’un pays) ne se demande que pour ce qu’il apporte, au
  moment où vous en avez besoin.

## Sur quel appareil

| Appareil | Aujourd’hui (alpha 7) | Ce qui se prépare |
| --- | --- | --- |
| Ordinateur Windows | Une archive à dézipper, un double-clic sur « lancer ». | Un installeur en un geste, sans fenêtre noire. |
| Ordinateur macOS, Linux | La même archive ; parcours pas encore confirmé par un testeur. | Le même installeur. |
| Téléphone, tablette | Dans le navigateur, relié à votre ordinateur par un code. | Une application iPhone et Android. |

## Libre

Pilote est édité par **ASR — Aeronautics Software Resources**, association loi 1901 (« Aviate, Source, Release »). Le code est sous licence MPL 2.0, la documentation et les images sous CC BY-SA 4.0. Le projet vit sur
[framagit.org/asr/flight_planner](https://framagit.org/asr/flight_planner). L’application existe en français, anglais,
allemand et espagnol.

## Commencer

1. **Installez** : [téléchargez la suite](https://github.com/woyczek/flight_planner/releases), puis suivez [le tutoriel d’installation](../tutorial/installation.fr.md), pas à pas. Sur la page qui s’ouvre, prenez le fichier dont le nom commence par `xplane-web-suite-` et finit par `.zip`.
2. **Faites vos premiers pas** : [de l’écran de bienvenue au premier devis](../tutorial/premiers_pas.fr.md), dix minutes.
3. **Allez plus loin** : le bouton « ? » de l’application ouvre les tutoriels « Préparer un vol », « Écrire un compte
   rendu » et « Rejoindre une compagnie ».
