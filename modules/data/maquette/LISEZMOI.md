# Maquette Données : carte, groupes, fiche pays, liste du cycle (SOG-0258, 0259, 0262)

Fichiers : `liste_cycle.html` (autonome, bouton « état » en haut pour passer de « en cours de cycle » à « tout à jour »), captures `liste_cycle_390.png`, `liste_cycle_1280.png`, et `liste_cycle_monde_1280.png` (carte en vue monde).

## Ce qu'elle montre
- A. Entrée = carte du monde schématique : pays en pastilles, couleur = état (vert, ambre, rouge, gris) ET mot dans les groupes ; hachure = procédures disponibles ; contour bleu = groupe ouvert.
- B. 20 groupes de pays (83 pays), les groupes à faire d'abord ; le groupe ouvert montre ses pays et cadre la carte. La liste plate des pays n'existe plus.
- C. Fiche pays (Portugal ouvert) : bas d'écran à 390, panneau latéral à 1280. Par source : 3 coches avec date et édition, fichiers attendus / vus / manquants, geste bleu « Prendre le fichier téléchargé », lien « Choisir un autre fichier… », « Mettre à jour ce pays ».
- D. « Ce qui reste à faire ce mois-ci » : une ligne par source, chaque ligne ouvre la fiche du pays ; les faits sont repliés.
- E. « Publier » dit d'abord ce qui part avec ; pas d'envoi d'une seule zone.
- F. Cycle suivant, Quand ça change, Vu par le poste : repliables comme avant.

## Décisions proposées
- Les coches ne sont jamais posées par l'utilisateur ; une source commune (NATS, openAIP) le dit sur la fiche.
- « Mettre à jour » ne publie jamais ; seul « Publier » envoie, avec un plan d'abord.
- Griser = toujours une raison écrite à côté.

## Questions ouvertes
1. Les chiffres : 15 lignes dont 5 à faire donnent « 10 faits sur 15 » et « Tout mettre à jour (2) » ; « 12 sur 15 » et « (3) » ne sont pas compatibles avec les données du poste (Portugal, DIRCAM, UK Mil, FAA classes en retard). À arbitrer.
2. Vue monde : l'Europe y est illisible ; garder le cadrage automatique à l'ouverture d'un groupe ?
3. Le Portugal « à faire » rend aussi l'Europe de l'Ouest « à faire » : un pays sans fichier compte-t-il avant la première édition ?
4. Fiche pays sur mobile : vrai panneau qui recouvre, ou fiche dans la page comme ici ?
5. Pays sans source (gris) : le dire « sans état » suffit-il, ou proposer d'ajouter une source ?

## SOG-0834 (6 Dec 2026): the box of the personal-use tick
- F′. The box « Je certifie… » is no longer in the fold « Pays définis »: a card of its own at the foot of the base, just above « Pays définis », never folded; a country whose only files are those of personal-licence sources waits for the tick (never « en échec »), its line carries « Aller à la coche », and so does the line « Attendent la coche d'usage personnel » under the state sentence.

## SOG-0835 (6 Dec 2026): the page of each source
- G. Every block of a source in a country sheet carries ONE line under its name and regime: « Ouvrez la page de la source » (+ the home page of the site when the catalogue has a fallback), or « Ouvrez la page d’accueil du site »; the card of a failed taking has no link. See case L242 and its captures.

## Maintenance › Cartes (mock-up, 14 Dec 2026)

Captures only, invented data (LFXA to LFXE); nothing is coded yet. The map and the sheets are drawn stand-ins for the chart overlay of the Map.
The entry exists on the launcher computer only (never on a phone); 1280 px is the reference, the 390 px captures show a narrow window.
Handles or two fingers follow the pointer (mouse or touch screen), not the width; the fine steps are there in both cases.

| Capture (`cartes_v2_…`) | What it shows |
|---|---|
| `volets_1280`, `volets_390` | The queue (one line per chart) and one chart; automatic calibration on the grid, maximum gap |
| `vac_traces_creux_1280` | A VAC with everything the VFR layer of the Map knows of the aerodrome, drawn by the same function: runway, VFR points, a sequence, a reviewed track, a candidate track of the reader (not reviewed: a hollow line, arrows in outline), the arrows; read only |
| `note_1280` | After « Calage bon »: the next chart (not controlled) and the note with « Annuler » (to be a position of the common notes, not of this page) |
| `editeur_1280` | The publisher’s calibration read in the PDF |
| `points_1280` | Calibration on 3 published points (not delivered yet) |
| `non_calee_1280` | A chart that is not calibrated, its cause; the short causes in the queue |
| `pages_sans_grille_1280`, `…_390` | The pages without a grid of one airfield: one line each, the gestures on the page |
| `ajuster_1280`, `ajuster_etroit_souris_390` | « Ajuster la planche » with a mouse: handles and fine steps |
| `ajuster_390` | The same on a touch screen: two fingers and fine steps |
| `ajuste_fin_1280` | End of the adjustment: scale and rotation, « Enregistrer ce calage » |
| `calee_a_la_main_1280` | A chart calibrated by hand |
| `reeditee_nouvelle_1280`, `…_390`, `reeditee_ancienne_1280` | A chart published again whose calibration was not carried over (chip « Rééditées »): old / new page under the old calibration |
| `lien_donnees_1280` | « Vérifier les calages » on the charts line of Données, which replaces the old review page |
| `file_etroite_390` | The queue in a narrow window |

## Maintenance › Cartes, pane « Relevés » (mock-up, 14 Dec 2026)

Captures only, invented data (LFXA to LFXD, invented lakes); nothing is coded yet. The satellite imagery is replaced by a flat colour with « © Esri »
drawn on it, and the PREMAR chart by an invented sheet: no real imagery or chart is committed. Launcher computer only; 1280 px is the reference.
Three types of survey: « pélicandromes », water areas and scooping axes (hospital heliports are not surveyed: their position is that of the SIA base).
Same queue and same chained verdicts as « Planches »; one setting on the map pane, « Fond : Carte | Satellite ».

| Capture (`releves_v2_…`) | What it shows |
|---|---|
| `pelicandrome_1280`, `…_390` | A « pélicandrome » to check on the satellite: marker with its heading, three verdicts |
| `pelicandrome_deplace_1280` | The marker moved: distance, « Enregistrer la position » / « Annuler » |
| `note_annuler_1280` | After a verdict: the next item and the note with « Annuler » |
| `fond_carte_1280` | The same with the Map as background (the view of the application) |
| `sans_satellite_1280` | The tiles do not answer: the setting goes back to « Carte » |
| `hydrosurface_1280` | A water area of BASULM to check |
| `source_changee_1280`, `…_390` | An item back « à vérifier » after a new import of the source moved it: both positions drawn |
| `ecopage_1280`, `…_390` | A scooping area: the PREMAR chart over the satellite (opacity slider) and the surveyed axes on top |
| `ecopage_ajuster_1280`, `…_390` | « Ajuster la planche » on the PREMAR chart |
| `ecopage_sans_carte_1280` | No PREMAR chart deposited on this computer |
| `lien_donnees_1280` | Données keeps a state and a link « Vérifier les relevés » |
| `file_etroite_390` | The queue in a narrow window |

## Maintenance › Cartes, « Livrer mes calages » (mock-up, 15 Dec 2026)

Captures only, drawn on the real page (invented data, LFXA to LFXD); to be agreed with AeroDB (the export, its fixed name, the fingerprint of the page) and the words to be given by the ergonomist. Nothing is coded. Drawn only on a computer that has the repository (no git at the root = pilot installation: the writing verb is refused and the button is not drawn at all, not even greyed). 1280 px only.
The gesture writes an export under a fixed name in `data/local/charts/`; AeroDB copies it into the code. Delivered calibrations travel with the application.

| Capture (`livrer_v2_…`) | What it shows |
|---|---|
| `attente_1280` | One line under « Cartes » with the live count of the calibrations waiting, and one button |
| `liste_1280` | What leaves (airfield, page, action), shown before anything is written; « Écrire l’export » / « Annuler » |
| `fait_1280` | The confirmation: how many were written and that they leave with the next update |
| `livre_1280` | A delivered calibration: queue word « livré », green dot, no « à vérifier » reserve |
| `main_et_livre_1280` | Order of what is shown: by hand on this computer, then delivered, then automatic; the line says a delivered one exists behind |
| `autre_edition_1280` | The fingerprint of the tester’s chart differs: the delivered calibration is for another edition of the chart (the words are the ergonomist’s) |
