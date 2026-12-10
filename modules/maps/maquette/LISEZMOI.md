# Maquette du suivi du vol (SOG-0304)

D'après le **dessin de l'ergonome du 13/11 à 15 h 02** (fiche SOG-0304, ligne « Décision »). Rien n'est lu ni écrit : un vol inventé du banc (LFRS → LFML, IVAO), aucun code du suivi.

- **Page** : `modules/maps/maquette/suivi.html` — autonome, une seule page ; ouvrable depuis le lanceur à `/modules/maps/maquette/suivi.html` (par exemple `http://127.0.0.1:8765/modules/maps/maquette/suivi.html`) ; un bouton par état en haut (`#croisiere`, `#replie`, `#contact`, `#sol`, `#pose`, `#sansreseau`, `#approche`, `#sansposition`).
- **Principe** : le suivi n'est **jamais sur la carte**. Au téléphone (390) c'est la feuille du bas (fermée : une ligne ; tirée : le suivi entier) ; à partir de 1 000 px c'est une **colonne de 340 px à droite** (la carte se rétrécit), repliable en une ligne en haut à droite. Il n'existe que pour un vol démarré.
- **La ligne fermée** : « ANG 4 min → 187° » et « 124.725 dans 6 min » ; à moins de deux minutes d'un contact, la seconde moitié passe en avertissement (« 124.725 · Contacter »).
- **Ouvert** (cinq retouches de l'ergonome, 15 h 27) : PROCHAIN POINT ; CONTRÔLE · IVAO — la **fréquence d'abord, en gras, sur une ligne qui ne passe jamais à la ligne** (« 124.425 · Nantes Approche »), dessous « Ensuite 124.725 · Rennes Approche · environ 6 min » ; à moins de deux minutes, la ligne en gras de l'avertissement est celle à contacter (« À contacter dans 1 min : 124.725 · Rennes Approche »), la fréquence en cours passe dessous, et le seul geste est « Contacté » ; RADIONAV « 117.20 · NTS », dessous « radiale 187 en éloignement » puis « Ensuite 113.00 · ANG · dans 9 min » (en approche : « 110.30 · ILS 26 ») ; PROCÉDURE (un lien) ; le bandeau de trois cases à deux lignes — DESCENTE « 12 min » / « 78 NM », PRÉVU « 2 340 kg » / « 3 min de retard », SÉCURITÉ « 3 400 ft » / « tronçon en cours ».
- **Sur la carte** : le cercle de portée du contrôleur suivant en pointillé, son nom et sa fréquence écrits **dans** le cercle (ni sur le trait, ni sous le bouton « Suivre »), et une marque sur la route à l'entrée (« contact ≈ 14:38Z »). Les centres ne sont pas annoncés (aucune limite publiée) ; le cercle est la portée du flux ou une portée fixe par sorte, dit approximatif.
- **États** : croisière, replié, contact (moins de deux minutes), sol (avant le départ : le gros bouton « Sol 121.800 — Contacté » et, dessous, la position en ligne « Nantes Sol · IVAO », sans explication), **sol, personne en ligne** (neuvième état, `#solvide` : « Aucun contrôle en ligne au sol · Unicom 122.800 », sans gros bouton), posé (« Posé : contacter Sol 121.900 », feuille ouverte d'office), sans réseau (« Aucun contrôle en ligne sur IVAO le long de la route · Unicom 122.800 »), approche (« ILS 26 · 110.30 », « Approche ILS 26 »), sans position (« D'après le plan — GPS ou réseau non activé » avec son bouton).
- **Captures** : `suivi_croisiere_390.png`, `suivi_croisiere_1280.png`, `suivi_contact_390.png`, `suivi_contact_1280.png`, et en 390 `suivi_replie_`, `suivi_sol_`, `suivi_solvide_`, `suivi_pose_`, `suivi_sansreseau_`, `suivi_approche_`, `suivi_sansposition_`.
- **Points laissés à l'utilisateur** : l'ordre des quatre lignes, la hauteur de la feuille ouverte au téléphone (ici près des deux tiers de l'écran, parce que le dessin demande les sept informations), le mot « Contacter », et le « Contacté » comme seul geste. Aucun code du suivi avant son oui.

# Mock-up of the procedure drawing principles (SOG-0569), version 2

Invented data (two imaginary aerodromes, LFXA and LFXB); nothing is read or written and no map code is touched: this is the contract of the screens, validated before any code. Version 2 applies the nine retouches and the four choices of the ergonomist (23 Nov 2026).

- **Page**: `modules/maps/maquette/procedures.html` — standalone, openable from the launcher at `/modules/maps/maquette/procedures.html`; one button per scene in the top bar (`#vol`, `#compare`, `#detail`, `#huit`, `#ecart`, `#ordre`), and Day / Night buttons (the frame tokens: the night follows the system unless `html[data-tone="day"]`).
- **The procedures of the flight** (SID, STAR, approach) are drawn with the **route's token**: same colour, same thickness. A transition is dashed. The name is written on the trace. The missed approach is not drawn by default. In the list: a sample of the stroke and the name, no checkbox. No legend on the map.
- **The procedures to compare**: up to **eight**, each in a named token `--sog-proc-1` … `--sog-proc-8` (blue, orange, green, teal, gold, brown, olive, **red last** — red already says « forbidden area »), day and night, contrast checked on the map ground (≥ 3.4 : 1 by day, ≥ 5.8 : 1 by night). A procedure keeps its number and its hue as long as it is ticked; a freed number is taken again by the next one ticked (the smallest free); nothing already drawn changes hue when another is unticked. The flight's own procedures are not counted.
- **The numbered disc is the identity**: always visible, never on another disc or on another trace; it slides along its trace to the part that is its own. **The name is written on the trace only if there is room** (not over the name or point of the flight, nor another trace or disc), else it stays in the list. The names and points of the flight come first.
- **The ninth** is refused by the frame's floating notification, at its usual place (bottom centre of the window), « Huit procédures à comparer au plus : décochez-en une. » The counter « 8 / 8 » already says the state.
- **The detailed approach** (decision of 23 Nov, after the mock-up: the detail comes **with the zoom**, with the fixes' names, no button and no gesture): its points named, and only here the **approche interrompue** (the one word everywhere), grey and dotted, its name written on it.
- **No segment between the end of an arrival (A) and the start of a non-contiguous approach (B)**: on the map no annotation at all, the two end points with their name and the void between them (scene `#ecart`); the sentence is in the list (« Aucune liaison publiée entre TANIK et LUMEN. », wording to be validated).
- **A procedure whose points cannot be ordered** keeps the common regime (its hue, its number, its active box, no « ! » disc, no grey box): its points are hollow rings of its hue with their code, the name alone on the map; the sentence « Ordre des points inconnu : points dessinés sans tracé. » is only in the list (scene `#ordre`).
- **Captures**: `procedures_<scene>_<width>_<tone>.png` — widths 390 and 1280, day and night for `vol`, `compare`, `detail`, `huit`, `ordre`; `ecart` at 1280 (day, night) and 390 (day).

# Mock-up of choosing a procedure, version 3 (SOG-0654)

`choisir_v3.html` (standalone file, invented data, two imaginary airports LFXA and LFXB, nothing read or written, no code of the Map). It **replaces the contract of version 2** (tick to compare, then « Choose », eight at most). To be read by the ergonomist; scenes by `#huit`, `#plus`, `#piste`, `#choisie`, `#aucune`; the « Day / Night » buttons force the tone, otherwise it follows the system.

- **Every candidate is identified when the mode opens**: its **number** (the identity, never the hue alone) on a disc on the trace, its hue (the eight tokens `--sog-proc-1..8`, in order; the ninth takes the hue of the first), its name next to the disc **only when there is room** (never over another trace, name or disc). The list gives the same number and the same hue.
- **One touch chooses**: on the trace, the disc or the row. The chosen procedure takes the route colour and thickness, its row says « choisie pour le vol »; touching another one of the same family **replaces** it. No box, no « Choose » button, no cap of eight (scene `#plus`).
- **« Aucune »** stays as the first row of each family: chosen, the candidates of the family stay drawn, faded (scene `#aucune`).
- **The way**: the runway first when the airport has several (rows « Pistes »). The first row, **« Toutes »** (the word the Map already has for it, « n autres · Toutes »), removes the filter. A chosen runway leaves drawn, on the map and in the list, only the procedures that serve it; the numbers stay those of the opening (scene `#piste`).
- **Changing the runway keeps the choices that serve the new one and removes the others** (decision of the ergonomist, 26 Nov): one floating line per removal, « {procedure} ne dessert pas la piste {n} : choix retiré. » (scene `#change`: NORTH 1B serves 27 and 09 and stays, LOC 27 is removed). « Aucune » serves everything and stays.
- **The inverse way**: choosing a procedure that serves only ONE runway chooses that runway, and the runway's row says so (« Piste 27 · celle de BRAVO 3A », scene `#inverse`); a procedure that serves several leaves the runway to be chosen (scene `#plusieurs`). Removing a chosen procedure goes only through « Aucune » (decision of the ergonomist).
- **Captures**: `choisir_v3_<scene>_<width>_<tone>.png` — widths 390 and 1280, day and night, for `huit`, `plus`, `piste`, `choisie`, `aucune`, `change`, `inverse`, `plusieurs`.

# Mock-up of the flight tab of the Map, flight started (SOG-0843), version 2

`vol_en_cours.html` (standalone file, invented data on the bench's flight LFRS → LFML, alternate LFMT; nothing read or written, no
code of the Map). The form is the ergonomist's of 7 Dec (BACKLOG, SOG-0843), version 2 applies her four retouches of 8 Dec. Scenes
by `#depart` (no live position), `#croisiere`, `#arrivee`, `#pose` (a chart laid), `#perime` (laid, stale); `?bare` hides the bar.

- **Order of the eye**: (1) the follow panel as it is (SOG-0304, `follow.js`: the closed line, NEXT POINT, the band of three boxes)
  with the instruments line of SOG-0048 under the band (absent without a live position: the closed line then says « D’après le
  plan — GPS ou réseau non activé », the existing words); (2) « Direct vers… »; (3) « Cartes du vol »; (4) « Aides radio ». At
  1280, at the arrival, the rows of the open fold are visible without scrolling (the last one ends at 887 px of 900).
- **« Direct vers… »**: ONE button, which opens the existing panel of SOG-0088 (not drawn here).
- **« Cartes du vol »**: one block, three folds « Départ », « Arrivée », « Dégagement » (« Départ LFRS · 5 »: aerodrome · number of
  charts), only the fold of the phase open (departure before and during the climb, arrival afterwards); kinds in the decided order.
  Each row: the published title, « Carte », and « Superposer » only when the page is set and the workstation has the image
  (otherwise nothing is drawn, SOG-0568). Search field « Chercher dans les cartes du vol » (the field and word rules of « Mes
  signalements », `frame/lib/search_words.js`), drawn only beyond seven charts (here 13).
- **The laid chart** (`#pose`): the page at 50 % on the Map, set on its four corners (a mark at each corner), under the route; the
  Map frames itself on those corners. A chip on the map, top left: the title and « × » (removes it). On the row of the laid chart,
  « Retirer » replaces « Superposer ». ONE chart laid at a time: laying another replaces it. Variant `#perime`: the chip says
  « périmé » between the title and « × ».
- **« Aides radio »**: the block of SOG-0200: the ILS of the chosen approach first (its aerodrome on the right), then up to five
  aids nearest to the real position: identifier, frequency, kind, bearing · distance. A background tint means ONE thing: the
  highlighted row (the ILS row has none). Touching a row highlights its point on the map (amber ring, its name written) and brings
  the map to it; touching it again removes it; with the mouse, hovering does it and leaving removes it. The sentence under the
  title: « Les plus proches de votre position. Touchez une ligne pour la voir sur la carte. »; without a live position: « Les plus
  proches du prochain point. Touchez une ligne pour la voir sur la carte. »
- **Layouts**: 390 (the panel pulled under the map, the page scrolls); 844 × 390: the column on the right of the map, 320 px
  (accepted by the ergonomist on 8 Dec; criterion to be written in the SPEC with a case at that size); 1280: the column of 340 px
  beside the map.
- **Lots**: L1 = « Direct vers… » and « Aides radio »; L2 = the charts of the CHOSEN procedures only (SID, STAR, approach) in the
  three folds; the mock-up shows the full content of L3 (all the charts of the aerodrome, the search), accepted; « Superposer » and
  the laid chart after AeroDB's lot of the image.
- **Captures**: `vol_en_cours_<scene>_390.png` (whole page) for `depart`, `croisiere`, `arrivee`, `pose`, `perime`;
  `vol_en_cours_croisiere_844x390.png` and `…_844x390_bas.png` (the column scrolled to its end); `vol_en_cours_<scene>_1280.png` for
  `arrivee`, `pose`, `perime`.

## SOG-0381, lot 1 — the perimeter of an online controller (10 Dec 2026)

Mock-up on the REAL Map at 390, day and night; invented data only: the aerodrome ZZEX (« EXEMPLE »), its TMA family of three parts
(« TMA EXEMPLE 1/2/3 », 1500 FT / 2500 FT / 3500 FT – FL065), the IVAO approach ZZEX_APP 120.500, a position 2 min before the
first part. The band, the label, the « Bientôt » line and the notification are laid over the real screen by the probe (no code of
the module changed).

- **The perimeter held**: every part of the family gets a wide translucent band INWARD, in the network's tint (IVAO blue #1f6fe0,
  VATSIM orange #e07b00), clipped to the part (never over the outside).
- **The label of the space**: its name and its levels as the map writes them, then the callsign and frequency in the chip's form,
  the network in full: « ZZEX_APP 120.500 · IVAO ».
- **The next-point block**: « Bientôt : ZZEX_APP 120.500 (IVAO) · 2 min » under « ensuite cap … ».
- **The notification**, once per controller: « ZZEX_APP 120.500 (IVAO) : entrée dans 2 min. »
- **Lot 1 perimeter rule** (the ergonomist): tower = the CTR containing the aerodrome; approach = the whole TMA family covering the
  aerodrome; several families above the aerodrome = the chip only, « Périmètre non connu de la base. »; centre = the French FIR
  of 4 letters.
- **Captures**: `atc_perimetre_390_<jour|nuit>_carte.png` (the Map, the panel folded) and `atc_perimetre_390_<jour|nuit>_suivi.png`
  (the next-point block unfolded).
- **Captures of the code** (10 Dec, the five retouches applied; the same invented data, drawn by the Map itself):
  `atc_code_390_<jour|nuit>_<carte|suivi>.png` (2 min before TMA EXEMPLE 3: the band on the outer contour, the label, the folded
  short form, the « Bientôt » line, the note) and `atc_code_390_dans_<carte|suivi>.png` (inside TMA EXEMPLE 3: « Dans »).

