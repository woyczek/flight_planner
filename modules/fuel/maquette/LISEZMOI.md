# Maquette : le bloc « Procédures » de Carburant (SOG-0308)

**Adresse ouvrable** (servie par le lanceur, comme l'application) : `/modules/fuel/maquette/procedures.html` — par exemple
`http://localhost:8000/modules/fuel/maquette/procedures.html` sur le lanceur du poste. Autonome : rien n'est lu ni écrit ; un bouton par
état en haut de la page (`#complet`, `#arriere`, `#carte`, `#lnm`, `#vide`, `#sansdepart`, `#atis`).

Le contenu est le **dessin de l'ergonome du 13 nov. 2026** (fiche SOG-0308), tel quel ; vol inventé du banc (LFRS → LFML ; LFPO pour le
départ dont une piste n'a aucun départ publié). Aucun code du bloc avant le oui de l'utilisateur.

Captures (390 et 1 280 de l'arrivée complète et de l'avertissement de vent ; 390 des cinq autres états) :
`procedures_complet_{390,1280}.png`, `procedures_arriere_{390,1280}.png`, `procedures_{carte,lnm,vide,sansdepart,atis}_390.png`.

## Ce que montre la page, d'après le dessin
1. Un côté par terrain, un seul ouvert. Replié : une phrase et une marque (✓ complet, ! à choisir, ⌛ périmé).
2. Ouvert : trois lignes (Piste, Départ / Arrivée, Approche), chacune son nom, sa valeur en mots, sa source en petit et UN geste
   « Changer » à droite. Le vent en mots (« face 12 kt · travers 1 kt »), jamais en flèches seules ni en couleur seule.
3. Piste en vent arrière : la ligne passe en avertissement avec « Prendre la 31L (vent de face) » ; ATIS d'un réseau de la compagnie :
   « ATIS IVAO : 31L en service » et « Prendre la piste de l'ATIS ».
4. « Changer » ouvre la liste de CETTE ligne, à sa place ; au téléphone, une feuille du bas. Pistes : la mieux orientée en tête, le vent
   arrière marqué, une piste sans départ publié en dernier (« aucun départ publié »). Approches : codées d'abord, puis « par leur carte
   seulement ».
5. En tête du côté : « Choisir sur la carte », un seul geste. Au pied, replié : « Source et cartes » (date de lecture et « Relire »,
   toutes les cartes du terrain, « Lire depuis Little Navmap » quand il existe). Une procédure de Little Navmap le dit sur sa ligne.

## Écarts au dessin, dits
- L'exemple « ILS 23 — par sa carte » : LFML n'a pas de piste 23 ; la page montre « ILS 31R — par sa carte : ni tracé ni distance ».
- Indicatifs et fréquences des moyens (« ML 110,30 », « MSE 108,95 ») : inventés pour la maquette ; dans l'application ils viendront de
  `navaidsOf(icao)` d'AeroDB (ILS / LOC d'abord).


---

# Maquette : durée et carburant de chaque route proposée (SOG-0545)

**Adresse ouvrable** : `/modules/fuel/maquette/routes.html`, par exemple
`http://localhost:8000/modules/fuel/maquette/routes.html` sur le lanceur du poste. Autonome, nombres inventés, rien n'est lu ni écrit.
Un bouton par état : `#auto` (niveau « Auto », vent connu), `#nowind` (« Auto », vent inconnu), `#fixed` (niveau fixé FL270, les trois
variantes du moteur). Captures : `routes_<état>_390.png`, `routes_<état>_1280.png`. Version 2, après la relecture de l'ergonome du 21/11
(corrections a à f, réponses aux deux questions).

## Ce que montre la maquette
- **La route gardée** est la première dans l'ordre de SOG-0540 (verdict, règle semi-circulaire, raccord publié), puis, dernier
  critère, le carburant de sa ligne. Une route meilleure en chiffres que la gardée et non gardée dit pourquoi sur sa ligne
  (« hors règle semi-circulaire », « raccord direct ») : en « Auto », FL280 est la plus rapide et la plus économe, hors règle.
- **L'ordre de la liste** : la gardée, puis les conformes, les non vérifiables, « enfreint » en dernier ; à verdict égal, par carburant.
- **Une carte par route** : en tête la mention (« la plus rapide », « la plus économe » ; une ligne peut avoir les deux), puis FL, nom,
  verdict ; dessous distance, temps et carburant en colonnes alignées d'une route à l'autre, le nombre désigné par la mention en gras ;
  puis la route écrite. Le geste à droite (« Choisir », ou « pris »).
- **Les trois verdicts ne se confondent jamais** : « conforme » en gris, « Non vérifiable » en orange, « enfreint » dans le rouge d'erreur
  du cadre (--sog-err).
- **Les nombres sont nommés une fois**, au-dessus de la première carte, alignés sur les colonnes : « Distance », « Temps », « Étape » —
  les mots du devis (le bandeau dit « Étape » pour ce carburant, « Délestage » en entier, « Temps » pour la durée), aux deux largeurs.
- **« conforme »** est dit une fois, sous « Calculé à … » : « « conforme » : conforme à ce que nous savons lire. Seul Eurocontrol valide un
  plan. » (les deux phrases existantes), plus sous chaque carte.
- **Mentions** : en « Auto » comme à niveau fixé, dès que deux routes sont montrées et que leurs nombres diffèrent ; jamais sur une route
  « enfreint » ; aucune quand les nombres sont égaux. Vent inconnu : fourchettes, comparées par le haut puis par le bas ; « vent inconnu »
  une fois dans l'en-tête.
- **À 390, le texte coupé est la route écrite** (une ligne, « … »), entière dans le pli et sur la Carte ; nombres, verdict et mentions
  jamais coupés ni rapetissés ; un verdict long passe à la ligne entier. À 1280, le geste tient sur la hauteur du titre et des nombres
  (plus de vide sous le titre).

## Mots nouveaux
« la plus rapide », « la plus économe » (ceux de la fiche) ; la durée « 1 h 28 » (accordée par l'ergonome). Rien d'autre : « Distance »,
« Temps », « Étape », « hors règle semi-circulaire », « raccord direct », « conforme à ce que nous savons lire », « Seul Eurocontrol
valide un plan. » existent.

---

# Maquette : le bloc « Chargement » de l'étape « Vol » (passagers et emport)

**Adresse ouvrable** : `/modules/fuel/maquette/chargement.html`. Autonome, type et nombres inventés (ZZT4), rien n'est lu ni écrit ; les
curseurs bougent. Un bouton par état : `#normal`, `#court` (emport sous le devis), `#passagers` (masse sans carburant dépassée), `#lourd`
(masse au décollage dépassée par l'emport), `#capacite` (le devis demande plus que les réservoirs). Validée par l'utilisateur le
23 déc. 2026 (« oui, mais condense, c'est trop espacé ») : c'est la version resserrée qui fait foi. Les captures à 390 ne sont pas dans
git (quota LFS) : elles se refont par la page.

Règles de l'utilisateur : deux curseurs sur la première étape ; l'emport plus faible que le devis passe du bleu au rouge ; le curseur qui
fait dépasser une masse passe au rouge ; le devis passe au rouge quand il dépasse la capacité. Ajouts de la session, dits à
l'utilisateur : la valeur se tape aussi ; chaque rouge porte sa phrase ; par défaut l'emport suit le devis (« Revenir au devis » le rend
au calcul) ; le curseur d'emport s'arrête à la capacité ; un repère marque le devis sur la piste.

Écran large (`?w=510`, la largeur de la colonne de Carburant à côté de la Carte) : dès 440 px de colonne, un curseur par ligne — nom, piste,
valeur — et sa phrase dessous. Le maximum des passagers se dit « 82 au plus » (la charge que la masse sans carburant permet) : aucune
fiche ne donne un nombre de sièges.

---

# Maquette : les SIGMET dans le profil vertical

**Adresse ouvrable** : `/modules/fuel/maquette/sigmet_coupe.html`. Vol et SIGMET inventés. Validée par l'utilisateur (« Oui, validée »).
L'utilisateur, 23 déc. 2026 : « le sigmet s'applique-t-il également sur une zone verticale ? il faut le voir dans le profil vertical »,
puis « (y compris meteo) » : les deux coupes de la Carte, celle du vol et celle de la météo. Une bande par SIGMET de sa base à son sommet
sur la distance où la route est dans sa zone (hachurée : traversé au niveau et à l'heure ; pointillée : proche), la trajectoire épaissie
en rouge dedans, le curseur lit le SIGMET. La coupe est à la Carte (un autre écrivain) : Carburant publie les données (`bandsOf` de
`sigmet_route.js`), le dessin est un lot de la Carte.

---

# Prototype: writing the route (item 15) of a flight that changes rules (SOG-0534, SOG-0679 step 2)

**Address** (served by the launcher, like the application): `/modules/fuel/maquette/aide_route.html`. `#essai` forces the invented base.
Checks, on the invented base only: `/modules/fuel/maquette/aide_route_bench.html`. Nothing is saved; nothing is wired into Fuel.

## What it does
- A text field with completion at the cursor: nearest places first (bearing and distance from the previous point), airways through
  that point then their exits in order, VFR / IFR changes, speed and level groups said in words, a point by radial and distance
  from a beacon (every line can be tapped, digits are optional), departure and arrival.
- A name between single or double quotes searches beacons, aerodromes, reporting points and towns, and writes the code, or the
  coordinates for a place without one (its name stays said beside them). Closing the quote writes it at once when every match
  writes the same word. A departure or destination without a code gets the `ZZZZ` and `DEP/` / `DEST/` wording (from memory, to
  be checked against Doc 4444).
- On the map, a tap on any point writes it; drag to move, + and − to zoom.
- A local SVG map beside it (above it on a phone): the route written, the candidates, the line highlighted.
- Under it, the flight-rules letter and the reading, from the one reader of the suite (`frame/lib/route_model.js`) and the words of
  `route_lines.js`. Two templates (Y, Z) put a skeleton whose holes are filled by the same completion.

## Data
The page reads the aeronautical base of the device through `frame/aerodb` when the launcher has one (the user's permission of
31 December 2026), else the invented base (LFXC, LFXD). Nothing from the real base is written in the repository.

## What the reader does not read (the page says it, or avoids proposing it)
- `POINT/N0120VFR`: the speed is read, the change to VFR is silently lost. The page warns and never proposes `VFR` on a point.
- A speed and level group on a radial point (`XBA045020/N0140F080`) is "not understood". A rule after a radial point is attached to
  the named point before it. A radial point is read but not placed: the page draws it and says where, and says that the quote
  does not count it.
- Metric levels (`S1130`, `M0840`) and any unknown rest after `/` on a point are dropped silently: the page warns.
- Reporting points named with a hyphen are not words the reader takes: the completion writes their coordinates, and the list,
  the map and the reading say the name of the point beside them.

Files: `aide_route.html`, `aide_route.js` (page), `aide_route_complete.js` (completion, no DOM), `aide_route_map.js`,
`aide_route_base.js` (the two bases), `aide_route_checks.js` and `aide_route_bench.html`.
