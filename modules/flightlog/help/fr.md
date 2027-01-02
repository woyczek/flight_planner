# Mes vols

Tous vos vols passés au même endroit, une ligne par vol, du plus récent au plus ancien : vos comptes rendus, le
journal du site de la compagnie et vos connexions IVAO ou VATSIM, sans doublon.

## Comment s’en servir

<a id="flightlog-totals"></a>**Les totaux.** En haut, trois cases : le nombre de vols, les heures de bloc et les vols qui n’ont pas encore de
compte rendu, pour la période choisie. Juste dessous, « Activité » résume la même période : replié, l’aéronef le plus volé, vos exercices et leurs touchers, ce mois-ci et le mois dernier ; déplié, les heures par mois (une phrase, puis au plus douze barres, le mois en cours hachuré), puis vos vols par mois, par aéronef et par type (les heures et les touchers de chacun). Touchez une de ces lignes pour limiter la liste des vols. Les touchers viennent des fichiers d’atterrissage du poste ou de celui choisi dans « Plus » ; le complet qui finit un exercice n’est jamais compté comme toucher. Chaque exercice mène au débriefing de son vol (›). Sans fichier d’atterrissage, ni touchers ni exercices ; un fichier illisible, ou des vols sans heure UTC, sont dits sur une ligne.

<a id="flightlog-fleet"></a>**L’état des aéronefs.** Replié sous « Activité » : pour chaque aéronef de la flotte de votre compagnie, le terrain où il est (celui de son dernier compte rendu, ou celui du site quand le site le montre ailleurs à une date plus récente, marqué « (site) »), le carburant à bord noté dans ce compte rendu, ses heures de vol et le temps avant sa prochaine révision quand la fiche du type en donne le seuil. « Aucune révision enregistrée » : le seuil est passé, mais aucune révision n’est notée à partir de laquelle compter. Déplié, il montre la carte des terrains ; ce qui n’est pas connu est dit (« carburant inconnu », « aucun vol enregistré ») ; touchez une marque pour surligner ses aéronefs ; les lignes sont rangées par terrain. Le fond de la carte vient d’Internet (OpenFreeMap), demandé seulement quand la carte est à l’écran ; sans connexion, un fond uni avec les contours des pays.

<a id="flightlog-tracks"></a>**Les trajets de vos vols mesurés.** La carte de l’état des aéronefs (au téléphone, dépliez sa ligne « Carte ») montre les trajets que le Fuel Phase Monitor a enregistrés dans X-Plane, d’autant plus foncés ou vifs que l’altitude est haute. Choisissez au-dessus un aéronef et une période (30 jours, 7 jours, cette année, tout). Pour une zone, déplacez ou zoomez le fond de carte venu d’Internet : la liste ne garde que les vols affichés. Dépliez la liste et touchez un vol, ou son trajet sur la carte : il ressort et sa coupe s’ouvre, l’altitude au fil de la route ; touchez-le à nouveau pour la fermer. Un aéronef hors de la flotte est dit « (hors flotte) ».

<a id="flightlog-tracks-tilted"></a>**La vue inclinée.** Le bouton « 3D », sur la carte, montre les trajets inclinés : un rideau va du sol à l’altitude du vol, et la page dit de combien les hauteurs sont grossies. L’aiguille marquée « N » indique le nord. La vue reste fixe et se dessine aussi sans le fond de carte venu d’Internet ; « 2D » rend la carte.

<a id="flightlog-tracks-journals"></a>**Les journaux.** Le Fuel Phase Monitor est le script de la suite pour X-Plane (FlyWithLua) qui écrit un journal de chaque vol : phases, carburant, position, altitude. Ces journaux sont sur le poste du simulateur : avec le lanceur sur ce poste, la page les lit dans le dossier Output de X-Plane. Ailleurs, elle le dit, et « Choisir des journaux » ouvre des fichiers FuelPhaseMonitor que vous avez copiés ; le bouton à dossier, à côté des choix, en ouvre d’autres. Les trajets ne sont ni enregistrés ni envoyés.

<a id="flightlog-filters"></a>**Les filtres.** Choisissez la période (7 jours, 31 jours, un an, tout), cherchez un indicatif, un type, une
immatriculation, un terrain, une mission ou un numéro de compte rendu (la recherche part à Entrée ou en quittant le champ), ou cochez « Sans CR » pour ne voir que les vols
qui en attendent un. Vos choix restent sur l’appareil : à la visite suivante, une puce les rappelle (« 1 an · LFRS ✕ »)
et les retire d’un appui. Un « — » à la place du bloc : compte rendu sans heures.

<a id="flightlog-list"></a>**La liste.** Une ligne par vol : la date et, dessous, l’heure de départ en UTC quand elle est connue (« 09:30Z » ; rien pour un compte rendu sans heures ni pour une ligne du journal du site, dont le fuseau n’est pas connu), l’indicatif, la route et le temps de bloc ; quand vous volez pour plus d’une compagnie, la compagnie de chaque compte rendu. Un point orange marque un vol
sans compte rendu. Sur un ordinateur, la ligne montre aussi l’aéronef et le numéro du compte rendu.

<a id="flightlog-detail"></a>**Le détail d’un vol.** Touchez une ligne pour la déplier : d’où vient le vol (compte rendu, journal du site, réseau
IVAO ou VATSIM), son heure, l’aéronef, la mission et les remarques. Un vol fait sur un aéronef de la flotte de la compagnie dit aussi
son coût : les heures de bloc fois le coût horaire, plus le carburant consommé fois son prix, calculés comme sur la fiche de l’aéronef
(sans la maintenance, qui appartient à l’aéronef). « au moins » dit qu’une part manque, et pourquoi. Rien n’est dit d’un vol perso ou
d’une autre compagnie, ni quand la compagnie n’a réglé ni coût horaire ni prix du carburant.

<a id="flightlog-debrief"></a>**Le débriefing du vol.** Un vol dont le compte rendu a gardé les mesures du Fuel Phase Monitor offre
« Débriefing du vol » dans son détail : l’atterrissage retrouvé dans les fichiers d’atterrissage, et le carburant brûlé. Sous le
carburant, « Phases et carburant » : une case par phase du vol (roulage, décollage, montée, croisière, descente, approche, atterrissage)
avec sa durée, puis le détail par phase, durée et carburant, replié sur un téléphone. « au moins » marque une phase dont une partie n’a
pas de débit connu ; « Autres phases » porte le carburant hors de ces sept, pour que le tableau fasse le total. En dernier, l’altitude
le long du trajet, quand le compte rendu a gardé le trajet. Un compte rendu gardé avant les phases n’a pas cette partie.

<a id="flightlog-report"></a>**Écrire ou ouvrir le compte rendu.** Sur un vol qui n’en a pas, « Écrire le CR » ouvre un compte rendu neuf, déjà
rempli avec ce vol — date, aéronef, indicatif, terrains — et une famille de mission proposée. Sur un vol qui en a un,
« Ouvrir le CR » le rouvre pour le modifier.

<a id="flightlog-current"></a>**Le vol en cours.** Un vol démarré dans Carburant (« Démarrer le vol ») et pas encore rapporté apparaît en tête, « En
cours — démarré à hh:mm » (déroutement signalé), avant même que le journal du site ne le connaisse. « Écrire le CR »
ouvre le compte rendu, qui propose ce vol en premier ; une fois le compte rendu enregistré, la ligne disparaît.

<a id="flightlog-more"></a>**Plus.** Dépliez « Plus » pour exporter la liste filtrée en CSV (tableur) ou relire vos connexions IVAO et VATSIM.

## D’où viennent les vols

- **Vos comptes rendus** : ceux que vous avez écrits, y compris ceux de la suite complète. Un compte rendu de la suite
  complète s’ouvre dans la suite complète.
- **Le journal du site** : vos lignes du « Log des vols » de la compagnie, reprises par le module Site (collage, ou
  lecture par le lanceur).
- **Le réseau** : vos connexions IVAO et VATSIM des sept derniers jours (identifiants réglés dans ⚙). Elles sont
  montrées, jamais enregistrées comme vols.
- **Sans doublon** : un même vol (même date, même indicatif, même immatriculation) n’apparaît qu’une fois. Le compte
  rendu passe avant le journal, le journal avant le réseau ; un compte rendu sans heures reprend le temps de bloc du
  journal. Deux vols du même jour avec le même aéronef (un aller-retour) restent deux lignes : un compte rendu ne couvre
  qu’une ligne du journal ou du réseau, dans l’ordre des vols du jour.

## Cas particuliers

- **Hors ligne** : les comptes rendus et le journal déjà reçus s’affichent ; le réseau attend la connexion.
- **Sans lanceur** : IVAO et VATSIM ne se relisent qu’à travers le lanceur d’un poste.
- **Sans trigramme** : réglez-le (⚙) ; c’est lui qui choisit vos comptes rendus et vos lignes du journal.
