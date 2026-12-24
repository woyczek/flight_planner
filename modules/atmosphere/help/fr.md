# Météo

L’atmosphère le long du vol préparé dans Carburant : une carte météo au niveau choisi, la coupe verticale de la route,
la tranche d’un point, à l’heure du départ ou plus tard.

## Comment s’en servir

<a id="atmosphere-flight"></a>**Le vol.** Météo montre toujours le vol préparé dans Carburant (route, niveau, date du vol). Sans vol prévu, la page le
dit et mène à Carburant ; « Voir l’exemple » montre un vol de démonstration, marqué comme tel dans la poignée.

<a id="atmosphere-load"></a>**Charger la prévision.** Le bouton de chargement (la flèche vers le bas, à droite de la carte) lit la prévision le long
de la route et autour d’elle. Rien n’est demandé à l’ouverture : la page montre ce que l’appareil a déjà gardé, et le bouton dit d’avance ce que
coûterait le chargement, en part du quota de 24 h (« Charger (≈ 5 % du quota de 24 h) » ; « Charger » seul sous 1 %, ou « déjà sur l’appareil »). Hors de la
zone du vol, la carte montre le synoptique mondial publié avec l’application, sans rien demander.

<a id="atmosphere-map"></a>**La carte météo.** Isobares, isothermes, nuages, vent, courant-jet et convection, au niveau choisi par la pastille du
niveau (« Sol », le niveau demandé, la trajectoire calculée ou une altitude fixe). La puce Couches, à gauche de la poignée de la
feuille, ouvre un volet posé sur la carte, juste au-dessus de la feuille : il choisit ce qui est dessiné sur la carte et dans le profil, et la coupe reste visible en
bas, redessinée à chaque case ; la croix ou Échap le ferme. Touchez un point déjà lu de la carte (un lieu de la route ou un point de la grille, avec ses barbules) pour ouvrir sa tranche : au doigt le point se prend dans un rayon de 22 px (le plus proche gagne), à la souris dans 8 px ; un toucher dans le vide ne lit rien.

<a id="atmosphere-zones"></a>**La zone du vol et le monde.** Un trait fin entoure la zone du vol : dedans, la prévision fine chargée pour le vol
(Météo-France AROME 1,3 km et ARPEGE 0,1° sur la France, ICON en Europe) ; dehors, le synoptique mondial (GFS de la
NOAA, publié avec une maille de 5°). Les deux modèles ne disent pas tout à fait la même chose : un saut des lignes au
passage du trait est normal. Le panneau des couches nomme les deux modèles et leur maille. Sans synoptique monde, ou avec un synoptique de plus de 12 h, la première ligne du volet du bas le dit et propose « Construire (2 min) » : le lanceur de ce poste le calcule (GFS de la NOAA, sans clé) et la couche arrive sur la carte ; sans lanceur, la ligne dit où le faire.

<a id="atmosphere-date"></a>**La date du vol.** Le curseur sous la poignée avance l’heure de 0 à 72 heures à partir du départ prévu : la carte, la
coupe et les tranches suivent. Quand une partie du curseur sort de la prévision lue (un départ prévu déjà passé, des
jours pas encore chargés), une bande sous le curseur montre les heures couvertes ; ailleurs, l’heure la plus proche est
montrée, ⚠ le dit sur la ligne du curseur et dans la poignée, et une alerte s’affiche.

<a id="atmosphere-cut"></a>**La coupe et les tranches.** Sous la carte, la coupe montre la route de bout en bout, du sol au-dessus du niveau du vol.
Touchez-la pour ouvrir la tranche du point le plus proche (le profil vertical de l’atmosphère à cet endroit) ; ◀ et ▶
passent à la tranche voisine, ✕ revient à la coupe. Le dessin tient toujours dans le bloc, son axe des distances visible ;
agrandissez le bloc pour plus de détails.

<a id="atmosphere-zoom"></a>**Zoomer la coupe.** Pincez la coupe à deux doigts (ou Ctrl + molette) pour n’en montrer qu’une partie, et faites-la
glisser à deux doigts ; les distances, les points, les vents et l’échelle des hauteurs suivent la partie montrée. Un doigt
seul garde son rôle (ouvrir une tranche, déplacer le bloc). « Vol entier », dans la ligne de la poignée, un double toucher
ou un double clic reviennent à la route entière ; un changement de route y revient aussi.

<a id="atmosphere-details"></a>**Les détails.** Le bouton de la liste, à droite de la carte, montre dans le bloc le résumé du vol
(distance, profil, montée, vent moyen et écart à l’atmosphère type en croisière, isotherme 0 °C), les terrains (METAR et
TAF) et le tableau le long de la trajectoire calculée ; touchez une ligne du tableau pour ouvrir la tranche de ce lieu.

<a id="atmosphere-settings"></a>**Vol et réglages.** Le bouton de l’avion, à droite de la carte, ouvre le vol montré : sa
source (le vol courant de Carburant, l’exemple, un fichier `current_flight.json` ou une route écrite), le départ (UTC), le
niveau demandé, la vitesse de croisière, les données (prévision Open-Meteo ou démonstration hors ligne) et la grille de la
carte. Un second toucher sur le bouton revient à la coupe.

<a id="atmosphere-legend"></a>**La légende.** La pastille « i », dans la ligne de la poignée à droite (après ◀ et ▶), montre la légende de ce qui est
dessiné ; un toucher sur la légende, la pastille ou Échap la ferme.

- Coupe : trajectoire calculée (trait plein : montée, croisière, descente), niveau planifié (tirets), niveau demandé
  (pointillés), fin de montée et début de descente (TOC, TOD), nuages (gris, plus sombre : plus couvert), isothermes
  tous les 5 °C (0 °C en bleu épais), inversions et givrage (hachures), vent (barbules : demi 5 kt, plume 10, fanion
  50), base des cumulus estimée (pointillés gris), relief, points de la route (traits verticaux) ; sur un bloc haut, les
  bandes du bas : nébulosité basse, moyenne, haute, précipitations, visibilité inférieure à 8 km.
- Tranche : température (rouge), point de rosée (vert), atmosphère type (tirets), les trois niveaux du vol à cet
  endroit, inversions, nuages (colonne à droite), vent, relief.

## Bon à savoir

- La prévision vient d’Open-Meteo (Météo-France AROME et ARPEGE sur la France, ICON en Europe, GFS ailleurs) ; le
  synoptique mondial vient de GFS (NOAA), toutes les 3 heures jusqu’à 72 heures.
- Ce qui est chargé reste sur l’appareil et sert hors ligne, dans la réserve météo partagée par Carburant, la Carte et
  Météo ; la Carte en reprend la coupe météo. La part du quota de 24 h d’Open-Meteo déjà utilisée sur cet appareil est dite dans la ligne
  d’état de Météo et dans le bloc d’état des Réglages ; quand il est atteint, l’écran donne l’heure à laquelle une
  nouvelle demande sera possible.
