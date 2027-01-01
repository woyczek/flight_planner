# Missions — specification (V3, first cut, 30 Oct 2026)

Written by the ergonomics session from § 10.32 of `docs/technique/V3_SPECIFICATION.md` and the survey of the V2
mission files of the same day. Status: lots 1 and 2 reduced built (31 Oct 2026: `frame/lib/mission.js`, `modules/missions/module.js`,
Fuel's door; cases N1–N4); the user asked for the initial module, minimal, as urgent: list, choose, draw, prepare the flight; the
summary is flat (no envelope, no reader, no assignment, no « affectée » state, no filter by aircraft category); § 5–6 later. Owner of the code: Features SOG.

## 1. Purpose and scope

The suite's purpose is playing missions as a crew (the "group mode", alive). This module is its first step: a pilot
**sees the airline's missions, chooses one or draws one at random, and hands it to Fuel as the source of the flight**.
**Where** (the user, 1 Nov 2026): the module is the first and only module of a third application, « Pilote de compagnie »
(`?app=company`, `meta.apps: ['company']`), no longer a module of Pilot; « Préparer ce vol » keeps its address `#fuel?mission=<id>`,
which the frame hands to the Pilot application (V3 Frame, `APP.elsewhere`). Cases N2–N5 open it there.
Everything else of the crew module (assignments by the CPCO, the crew's rendezvous, the exercise folds) comes after,
on the same data. The CPCO (authoring) stays V2 until rebuilt as the third application.

## 2. Data: the V2 missions, read as they are

- The missions already live in the shared data repository: `missions/<LETTER>_<FAMILY>/<ID>/mission<ID>.yaml`
  (+ `summary<ID>.md`, `cartes/`, `recu/`, `versions/`, `affectations.yaml`), indexed by `missions/mission_registry.yaml`
  and `missions/affectations.json`. **The module reads these files; it never writes a mission** (one author, the user,
  through the V2 CPCO; the numbering `<family letter>-<3 digits><team letter>` is the reference, `former_id` kept).
  Since SOG-0443 it writes one of them, `missions/affectations.json`, line by line (« Affecter… », `assign.js` and `assign_view.js`;
  `docs/technique/AFFECTATION_MISSIONS.md` § 12).
- **A tolerant reader**, `frame/lib/mission.js` (pure, benched on the three real shapes: minimal `M-001`, complete
  `A-001A`, organisation `…Z`): nothing is mandatory but `mission.id` and `mission.type`; `origin` / `destination`
  may be missing (then the base of the assignment, else none); the ICAO code is parsed from `origin.name`
  ("BA 118 Mont-de-Marsan (LFBM)"); units are those of the files (degrees, minutes, kt, "FL240" / "1500 ft",
  "H+1h30mn" through the existing `hOffset`). The YAML is read by the frame's YAML reader (the one of the registry),
  never a second parser.
- **A file that does not come says why** (1 Nov 2026, case N5): the registry and the mission files are read waiting for the
  network (8 s at most, then « pas encore sur l'appareil » and the file is taken when it arrives); « introuvable » only when the
  repository has not the file (with its path); an invalid YAML, or one without `mission.id` / `mission.type`, is « illisible » with
  the reason; the registry row alone is shown. The late line has no case (in the suite the store answers at once).
- **One index, read once**: the module reads `mission_registry.yaml` for the list (id, family, title, operation,
  aircraft types, origin, destination, estimate, maps) and the mission file only when one is opened. The registry's
  IndexedDB / localStorage copies of V2 are not reused: the frame's data layer is the cache.
- **The registry is a view derived from the files** (SOG-0036): at each display, after the registry, the mission files of the
  repository (`missions/<family>/<ID>/mission<ID>.yaml`, `MS.missionPath`) that no registry row names are read and listed
  (`MS.rowOfMission`: the registry's fields from the file, bounded texts), without a button; a copy in `versions/` or `recu/`, a file
  whose `mission.id` is not its folder, an organisation are not; 500 files at most per display. Only those files are read (on the
  user's computer, 6 Nov: 0 of 102 folders), so no « Réindexer ». A registry row whose file is newer is not re-read for the list (the
  repository tree carries no date); the mission opens from its file (N7).
- **Nothing to list** (SOG-1013, N430): the list without any mission names the button that adds some; the registry without a line says to create a mission, or to update it to take in
  those that already exist. No name of a file on either screen, and « Aucune ligne » is kept for a search or a filter that finds nothing; the count does not say « 0 ligne ».
- An organisation mission (`…Z`) is never listed as a flight: it is the exercise's envelope of its A, B, C…

## 3. The list: choose, or draw

- **The current airline** (V3 spec § 10.38 step 1): a mission names its airline (`airline: <code>` in its registry row or its file,
  `MS.airlineCode`, `^[a-z0-9]{2,8}$`); without it, it is PERSONAL (`MS.ownerOf` → `perso`; user, 10 Nov: never the first airline
  of the index). The list shows the current airline's missions (`MS.ownerOf(row) === code`; « Personnel » shows the personal ones) and
  is drawn again on `frame-data-airline`; without an index (code `default`), every mission as before (N8, N17; N2, N7 without index).
- **The scope** (SOG-0212 c, user: « possibilité de rechercher une mission dans une compagnie d'à côté »): a list « Ma compagnie ·
  Personnel · Toutes les compagnies » above the search (no « Personnel » when it is the current airline; none without an index); the
  families, categories, search and « Tirer au sort » follow it; a mission of another airline carries a badge with that airline's name
  (from `FrameData.airlines()`, its code otherwise; « Personnel » for a personal one); its sheet and « Préparer ce vol » are the same.
  Back to « Ma compagnie » when the airline changes. N20.
- **Categories** (V3 spec § 10.38, SOG-0041): a mission says its `category` (registry row or file, `MS.categoryOf`, an id of the form
  of `frame/lib/mission_categories.js`); the airline's categories are its `categories.json` (`FrameData.airline().root`, untrusted,
  filtered by `forAirline`; absent: the common base), the groups active for its kind (`commercial` for `va` and « personnel »). A filter
  « Toutes les catégories » offers the known categories its missions carry, in the airline's order; a category the airline does not know
  is ignored (not offered, not named); the open mission names its category. « Préparer ce vol » hands it to Fuel with the flight
  (`current_flight.missionCategory`), where the report reads it (N11).
- **A family is said by its acronym first** (SOG-0179, N12; the sheet, chosen or drawn, under its title: SOG-0187, N15): a heading of the list « **SAR** · Récupération de personnel » (the acronym
  in bold, the long name in plain weight), the filter « SAR · Récupération de personnel » in plain text, the acronym alone for a code
  the report does not know; the long name never alone; names from `modules/report/vocab.js` (`familyParts`, `familyText`, which read the one table `frame/lib/mission_themes.js`, § 10.48; MEDEVAC,
  the registry's code, is the report's HEMS).
- One screen, the module's main: the missions of the airline, newest series first, grouped by family (the sixteen
  families of the generator prompt, their letter and their name, never hard-coded twice: read from the registry),
  seven rows then "N autres", a search (id, title, aerodrome, type), a filter by family and by aircraft category.
- **Each row**: id, title, family, origin → destination, aircraft type, estimated block, and the pilot's own state —
  "volée le …" from the flight log (a report of `cr/reports/` naming this mission — `metadata.missionId` is the REPORT's number,
  « CRX-003B-1 », whose mission part is read, else `metadata.missionNumber`; case N307 — written by this pilot (a
  report without a valid trigram counts for nobody: case N308); case N2; the date of the LAST of these reports, never the first file read: case N307), "affectée" from `affectations.json` when a line carries this pilot's trigram (later, with § 6).
  Nothing else. The list, the order, the families, the search and the family filter: case N2. The search also reads the
  registry's activity (`type`, `subtype`: MEDEVAC, BFM), callsigns and teams (name, service, type: SAMU66, SAMU, H135) and the ICAO codes
  of the aerodromes; what it reads is written under the field (SOG-0009, N6).
- **"Choisir"** on a row opens the mission (§ 5) with "Préparer ce vol"; **"Tirer au sort"** at the top draws one
  mission among those matching the current filters, **in three ranks, the first non-empty one wins** (the user, 31 Dec 2026: « en
  priorité les missions non volées », not exclusive): never flown nor dropped by this pilot, then the ones I dropped, then the flown
  ones; uniform within the rank, no weighting. It shows it the same way and offers "Tirer encore" — never a silent auto-start. A drawn
  card of rank 2 or 3 says it on a grey line under its buttons (« Vous l’aviez abandonnée ; les autres missions de ce filtre sont déjà
  volées ou abandonnées. Voir » / « Déjà volée, comme toutes les missions de ce filtre. »), no notification. A filter with no mission: the list's
  « Aucune mission ne correspond. » in a notification, nothing drawn. Cases N3, K3547 (lot 2: the mission is shown as a flat summary — title,
  operation, route, aircraft, estimated block, summary, notes — until the reader of § 5).
- **The mission sheet in two levels** (V3 spec § 10.45, SOG-0051; replaces the flat summary of lot 2). **First page**, seven
  elements at most: the title with id and family; the category line (activity, subtype, the airline's category of § 10.38) with
  the state « Volée le … »; **the summary, always, before the risks**, two lines at most cut with « … » (its whole text in the
  `title`; no line without a summary; SOG-0051 refused at acceptance, 10 Nov: « la description courte, avant les risques »); the
  risks — three lines « hazard → mitigation » and « N autres » folded — or « Aucun risque déclaré »; the teams (name, role; seven
  then « N autres »); the zones as a count with their names; why a file did not come (only without a mission file); the actions: « Préparer ce vol » the one primary, « Détail », « Tirer encore » after a draw, « Retour ». **Detail**: foldable
  sections separated by a rule, seven lines each then « N autres », in this order: description (summary, the paragraphs of
  `detailed_description`, notes), objectives, zones to activate (name, kind, radius or « polygone », role, time; « Voir sur la
  Carte »), rendezvous, route provided (the turning points as a table, the length by `routeNm`), maps provided, payload and
  aircraft (operation, route, aircraft, block, payload, constraints); an empty section is not shown; the documentation button
  (SOG-0084) and the history of assignments (lot 5) come after. **The Map, never a PNG, when the mission has coordinates**: a zone
  opens `?app=pilot#maps?mission=<ID>&zone=<zone id>` (with `&map=<file>` when a map provided is centred on that zone), a map
  provided opens `?app=pilot#maps?mission=<ID>&map=<file>` (the Map is in the Pilot application); a mission without any
  coordinate shows the PNG of its folder (`FrameData.readBytes`, PNG signature checked, the file name checked by the reader).
  **Two screens on a narrow module** (« Détail »; the browser's back returns from the detail to the first page, then to the list:
  `history.pushState` on the same address, `popstate`, the module not remounted); **side by side from 900 px** (container query:
  first page on the left, detail in the main column). Cases N9, N10 (390 px, captures seen).
- **« Théâtre », the map of the mission** (SOG-0457; `brief_map.js`, the read-only block of SOG-0456, `mission_map.js`): on a
  phone, after the summary and the risks, before the teams (300 px high); side by side, at the head of the Detail on the right,
  the Detail under it. The same from the draw, the Registry « Brief » and an address (`#missions?open=<ID>`, an assigned mission).
  Only what `pilotView` allows (the drawers read by this pilot, for MY mission); a mission without a located place has no
  « Théâtre ». On a phone the zones line goes under the map, in « Théâtre » (rule 13: seven elements on the first page, N9).
  « Recentrer » is a round button ON the map, bottom left (the sign `target` of the pilot's map); « Relief » loads
  nothing before it is touched (unless the author chose it). Out of the sheet the map is given back (`stopMap`). Case N313.
  An aerodrome the file does not locate is placed by the position of the base, the same as in the workshop: ONE function,
  `editor_map.js adPosition` (SOG-0927), with the guard of SOG-0506 — an aerodrome of a local source is not placed. Case N314.
- **The list does not move under the finger** (N315; the relay, 13 Dec 2026, the cause of N292: the rows slid down while the pilot
  touched, and on a phone the wrong mission could open). What stands above the rows, « En vol » (the flight started, SOG-0617) and
  « Mes missions affectées » with their reading marks (SOG-0114, SOG-0442), is read with the registry and before the rows are first
  drawn. Afterwards a flight that starts or ends changes the block « En vol » alone (the rows are not redrawn), and every drawing of
  the list paints « Mes missions affectées » in its place. A sheet the address gives back (a reload, the browser's Back,
  `#missions?open=<ID>`) is not preceded by the list: the screen waits while its mission is read. The screen once loaded is unchanged.
- Below Complet, the list is read-only in the same way; the module needs no level to choose.

### 3 bis. Add missions from YAML (SOG-0212 b)

- « Ajouter des missions » (list header, also when the list is empty): files chosen (`<input type=file multiple>`, .yaml / .yml) and/or a
  pasted YAML, read by `modules/missions/add.js` `read(sources, { yaml, known, paths })` (pure): several documents (`---`), a
  `missions:` list, a top-level list or one mission; bounds 20 files, 1 MB each, 200 missions; id `^[A-Z]-\d{3}[A-Z]?$`, family
  (`mission.type`) `^[A-Z][A-Z0-9_]{1,23}$`; an organisation (…Z), a duplicate in what is read, a file that is not a mission or not
  YAML (its line said) are refused with the reason. The screen shows what is read (id, title, family, series, airline or « Personnel »)
  and what is refused BEFORE writing. « Ajouter (n) » writes each mission at `missions/<letter>_<FAMILY>/<ID>/mission<ID>.yaml` — a path
  built from the id and family, never from the file —, or at the existing mission's own path when its id is already listed, only if
  « remplacer ? » is ticked; a file holding one mission is written as it is (comments kept), a mission of a pool is rewritten
  (`jsyaml.dump`). The registry is not written: a mission file absent from it is listed at the next display (SOG-0036). N19.

- **« Demander des missions à un assistant »** (`ask.js`, 29 Dec 2026): a fold of the same screen, closed on arrival. The author sets a few
  lists and copies a request; nothing goes to the network and no assistant is named. The text has ONE source,
  `docs/technique/PROMPT_GENERATEUR_MISSIONS.md`; `tools/build_mission_prompt.py` builds `mission_prompt.js` from it. The lists
  come from the existing tables: the families are the themes of the suite (`frame/lib/mission_themes.js`) the request knows (its § 2), the
  theatres are those of the workshop (`editor.js` `THEATRES`) then those the registry holds, the number is the workshop's (`numbering`).
  A refused copy shows the text (`frame/lib/clipboard.js`). N398.
- **« À vérifier par l'auteur »** (`editor_check.js`, 29 Dec 2026): `addWrite` writes `author_check: pending` at the top level of every
  mission it adds (the screen cannot know where a text comes from; a mark found in the text is never believed). The workshop says it under
  the title and on each place with a written position until « Tout est vérifié », which « Enregistrer » then writes. Veiled, it is said
  without the gesture. The registry says « à vérifier » on the line of the mission. The mark refuses nothing: saving, assigning and
  publishing stay possible. N399.
- **The sheet in the language of the screen** (`sheet_lang.js`, 30 Dec 2026): title, summary, description, objectives, notes, risks and
  captions of the maps, in the sheet and in the page by page reader. Each text has a state, read from `i18n` and `translated_from`
  (`FORMAT_MISSION.md` § 5 ter): no translation → French, nothing said; up to date → the translation, a link to the French, no sentence; late (the French has
  changed, or the two lists no longer have the same number of lines) → French first, the sentence, a link to the translation; never
  compared (no fingerprint, or the author has not said « Tout est vérifié ») → the translation, the sentence, a link to the French. One
  sentence for the whole sheet when all its translated texts are in the same state, otherwise one under each text concerned; the reader
  says it on the page. Wherever a translation stands in the place of the French, the link to the French text is there (on a phone, on the
  Detail screen too). The choice made by the link lasts for this opening and is written nowhere. **Limit**: the drawers, the events, the list, the registry, the
  workshop and the exports (the downloaded sheet too) stay in French. N400, N401.
- **Before the V2 editor goes** (the ergonomist, 29 Dec 2026), « Autres réglages » must also offer what its form still has alone: the
  aircraft imposed on each team (`TYPES_EQUIPES`), the subtype (`SOUS_TYPE`), a second theatre, a foreign theatre with its country,
  Saint-Pierre-et-Miquelon and Wallis-et-Futuna. The withdrawal waits for it.

### 3 ter. Change a mission's airline (SOG-0223)

- With an index of airlines only. On the sheet, in the category line: « Compagnie : <name> · Changer » → a list (the index's airlines,
  then « Personnel »; never a typed code) and the sentence « <ID> passe de A à B » before « Écrire ». In the list: « Attribuer à une
  compagnie… » takes the missions of the list shown (scope, family, search), each with a box; their files are read first, an unreadable
  one is said and left (box disabled); « n missions passent à B » before « Écrire (n) ». When adding from YAML: « Ajouter ces missions
  à » (the airline the file says, or a chosen one).
- The write (`modules/missions/move.js` `withAirline(text, code, yaml)`, pure): the `airline` field removed where it was
  (`mission.airline`, top-level `airline`), then `airline: <code>` at the top level for an airline (none for « Personnel »); the text is
  edited line by line (comments and layout kept), read again and compared with what was meant (everything else identical), else the
  mission is re-written whole. One write per mission; the frame sends them in one pass. N22.

### 3 quater. The follow-up of a mission (SOG-0897, maquette `maquette/suivi.md`, validated 11 Dec 2026)
- **Pure part**: `follow.js` (no page, no storage). Three untrusted sources: the published reports (`cr/reports/`), MY follow-up
  (`pilot/<TRI>/suivi/<ID>.json`), the V2's follow-up (`missions/<folder>/suivi.yaml`, and its copy in the registry row).
- **The reports**: the mission of a report is the mission part of its number (`metadata.missionId`, « CRX-003B-1 »), else
  `metadata.missionNumber`. Every pilot's report is listed in the Suivi, newest first, one line « CR X-003B-2 · 23/10/2026 ·
  ABC » that opens THAT report in Compte rendu (SOG-0921: `pilot/handoff.json` `{ to: 'report', from: 'missions', open:
  <path> }` on this device only, the hand-over of Mes vols « Ouvrir le CR », then `?app=pilot#report`; case N312; a report without a trigram keeps its line without a name). A report that
  keeps a measured flight (« Garder ce vol ») also leads to « Débriefing du vol » of Mes vols, `?app=pilot#flightlog?debrief=<key>` (SOG-0921, case N406), only when
  Mes vols shows me that flight: mine, one without author, every one on a device without a trigram. « Volée le » counts MY reports only (a
  report without a valid trigram counts for nobody): the last date and how many (« · 2 vols ») on the sheet and the Registry row; a mission only another pilot
  flew stays « pas volée » for me and the draw keeps it (the ergonomist, 11 Dec). Cases N307, N308.
- **Before a write** (30 Dec 2026, cases N407 to N412): the assignments, the registry, my follow-up and my record of a mission are read again by
  `sure_read.js`; a file that does not read, or could not be read, is never written again, and the reason is said. Only a read that answers « not in the
  repository » makes a file missing.
- **Mine**: « Mes notes » (one line, 500 signs) and the drop (« Abandonner cette mission », a day; « Reprendre » takes it back) live
  in my personal space, `pilot/<TRI>/suivi/<ID>.json` `{ schema: 1, mission, notes, abandonedAt, updated_at }`, never in a file of
  the missions the others read; saved as typed (a pause) and said « Enregistré · 12 h 10 »; without a trigram nothing is offered and
  the Suivi says why. A flown mission offers no drop. `pilot/<TRI>/` is in the SHARED data repository (frame/settings/DATA_MAP.md):
  the field says « Une note sur cette mission » and, under it, « rangée dans votre dossier du dépôt : lisible par qui a accès au
  dépôt ». A dropped mission's Suivi STARTS with « Abandonnée le … Reprendre », in place of « Pas encore volée. » (the maquette).
  Cases N309, N310.
- **The draw** takes my dropped missions after the never-flown ones (rank 2, § 3): its grey line ends with « Voir » (the list, dropped
  missions only, « Tout montrer »). The list row, the sheet and the Registry row say « abandonnée ».
  Case N310.
- **The V2** is read, never rewritten nor purged: its « Volée le » kept when no report gives a date, marked « saisi dans la V2 »;
  « abandonnée » is my starting point (« Reprendre » writes MY file); the other statuses shown as they are (« Statut dans la V2 : planifiée »); its notes in a read-only block « Notes de la V2 » with « Reprendre dans mes notes ». suivi.yaml (read at the
  opening of a mission) wins over the registry's copy, as in the V2. Closed list of statuses, own keys, bounded texts, text never
  markup. Case N311.

## 4. From the mission to the flight: `missionFlight(mission, assignment?)`

- **Imposed points** (SOG-0193 L3, V3 § 10.47 c): a point of the flight that is a rendezvous, the target, or a turning point / zone whose
  role says a source (`lockedPoint`) carries `lock: 'mission'`; Fuel keeps it in the route (N24), the Map in its Édition.

Pure function of `frame/lib/mission.js`, benched, one output shape consumed by Fuel through its "Nouveau vol :
depuis une mission" gesture (the same door as the OFP, § 10.32 of the specification):

| field | from the mission | rule |
|---|---|---|
| `route.dep` | `origin.name` ICAO | else the assignment's `departure`, else none (the pilot types it) |
| `route.arr` | `destination.name` ICAO | else `origin` (return to base), else none |
| points | `route_order` resolved on `turning_points`, `rendezvous`, `target`, `zones` | the order of the file; a zone gives its centre; written in the route text as ICAO coordinates to the minute (`4445N00115E`): a mission's names (PT1, TARGET) would be looked up in aerodb first, where a real point of the same name wins (DECISIONS, 31 Oct) |
| aircraft | `aircraft[0].type` ICAO designator | the assignment's registration when it exists |
| level, speed | `cruise_level`, `cruise_speed_kt` | as written; Fuel's sheet wins when the type has one |
| rendezvous time | none in the file | derived: assignment `takeoff` + cumulated leg time to the RDV (`MissionEstimate` legs); shown as "estimé" until a **dated rendezvous** exists (new field of the assignment, § 6) |
| constraints | `payload.constraints`, `risks`, `notes` | free text, shown in the mission, never parsed |
| mission id | `mission.id` | written on the flight (`flight.mission`) so the report and the log know it |

Fuel writes the flight; the module writes nothing. What the mission does not carry (runway, procedures, FPL, fuel,
weather) is Fuel's as for any flight.

**Fuel's door** (lot 2): « Préparer ce vol » is the address `#fuel?mission=<id>`, consumed by Fuel once its current flight is
read. Fuel reads the registry and the mission file, then: a started flight is never replaced (said); a flight with a route or an
aerodrome is replaced only after the frame's question; the route, its procedures and the OFP are cleared, the level and the aircraft
type set (the aircraft of the flight is kept when it is already of that type, else the type's sheet, else the type alone), and
`flight.mission` written (a field of Fuel's in `current_flight.json`). Case N4.

## 5. The envelope and the page-by-page reader: two primitives, simplified (user, 30 Oct: "le bookify peut
probablement être simplifié")

V2's `bookify()` paginates by measuring overflow, inserts blank pages so that the last page falls on the left, builds a
turning leaf with a recto and a verso, carries a bookmark that turns with the page, and reads its geometry from
twenty `--pm-*` variables per design. Most of it exists to imitate paper. The V3 primitives keep what the reader
needs and drop the imitation:

- **Pages are sections, not measurements.** A mission is cut into pages by its content, once, in a pure function
  (`pagesOf(mission)`: cover, title and order, details, maps two per page, final part, folds); a page that is too long
  **scrolls inside its frame**, it is never re-cut by measuring the screen. No blank page: the spread shows the last
  page alone on the left when the count is odd.
- **One component, two layouts.** `book(pages)` shows a two-page spread above 760 px and one page below (and on the
  phone); the same pages, the same order, the same controls: two corners as buttons, swipe, ← → and Page keys. The
  current page is in the address (`#missions?id=M-016A&p=3`), so back, forward and a reload land on the same page.
- **Turning is a transition, not a leaf.** One CSS transition of the page (slide or fade by design token); no
  recto / verso element, no clone of the content; `prefers-reduced-motion` makes it instant. The textured skins keep
  their images (open book, page, corner, seal, bookmark) as **backgrounds through tokens** (`--book-*`, a dozen at
  most: ratio, padding, ink, font, page images); the geometry is the component's, not the design's.
- **The bookmark is a tab.** A fixed tab "Plis" goes to the folds section and back; it does not move with the pages.
  The folds keep V2's rule (sealed until their hour, opened by a tap with a two-step confirmation before the hour,
  "Resceller"), implemented by the module on top of `book()`, not inside it.
- **The envelope is a cover.** `envelope(label, { sealed })` draws the closed folder with its label (number, title,
  aircraft, callsign, takeoff when assigned) and one gesture, "Ouvrir", that breaks the seal and opens the book at
  page 1; the opening animation is one transition by design, the plain skin has none. Reading state ("lu") is the
  module's, written once on "Ouvrir".
- **What the skins may do**: colours, fonts, background images, the transition's kind and duration. **What they may
  not do**: change the pagination, the controls, the order or the address. A design without textures gets the
  plain skin for free.
- Target size: the two primitives under 400 lines together, benched (pagination, address, keys) without a browser
  for `pagesOf`, and one case per layout for `book()`.

**Light first, full as a layer (user, 30 Oct: "c'est fort simplifié ; chacun de ces petits gestes a coûté des
tokens et a un vrai effet skeuomorphe ; probablement deux versions, une light que je testerai, une full plus
lourde mais terriblement réaliste" — counter-proposal of the ergonomics session, retained: one reader, two
skins, never two components):**
- The **light** version is the component itself (sections, controls, address, plain skin): built and tested first.
- The **full** version is a visual layer on top of the same component, opted in per design: the turning leaf with its
  recto and verso, the seal's opening animation, the bookmark that moves with the page, V2's images and gestures
  reused as they are (`shared/deco/<design>/mission-*.webp`). It may add visuals; it may not change the pagination,
  the controls, the order or the address. Without the layer, or under `prefers-reduced-motion`, the light reader is
  whole. The cost of V2's gestures is kept, on a base written once.

## 6. The assignment in V3 and the crew's rendezvous (second step)

The V2 assignment (`affectations.yaml` in the mission's folder, one line per participant in
`missions/affectations.json`, written by the CPCO's ODV matrix) is the carrier of everything that is decided for a
crew. V3 reads it as it is and adds to it; the mission file stays immutable.

- **Shape read as it is**: `{ mission, updated_at, by, h_hour, participants[]{ pilot (trigram), callsign,
  aircraft{ registration, type, variant, base }, departure (ICAO), takeoff (ISO UTC), ferry|null, block_min,
  status }, alert }`. Status today is "affectée" only; the planned ones (proposée, confirmée, déclinée, volée,
  annulée) are kept as the model, with the V2 rule: **an assignment is an order, the pilot acknowledges reading, there
  is no acceptance**. "volée" is derived from the flight log (a report carrying the mission id), never written by hand.
- **Added, per operation (the Z's h_hour when there is one) or per mission**:
  - `rendezvous_at`: the **dated rendezvous**, ISO UTC, or `H±n` relative to the exercise's `h_hour` (the existing
    `hOffset` rule), the first fixed constraint of the route (§ 4); when absent, Fuel derives it from `takeoff` and
    the leg times and says "estimé".
  - `meet[]`: the **channels of the crew**, each `{ kind, label, url?, value? }` — kind in a closed list read from
    the CPCO's catalogue (discord, srs, joinfs, teamspeak, other), label free ("SRS 243.0 — Air Inter VA"), `url` for
    a link (Discord invite, JoinFS session), `value` for a thing to copy (server, frequency, code). The module shows
    them on the cover page with "Ouvrir" for a URL and "Copier" for a value; the pilot never types them.
  - `briefing[]`: optional named links (OFP, chart pack, exercise doc) already allowed by V2's `exerciseDocs`; same
    rendering.
- **Who writes**: the CPCO (V2 today through the ODV matrix, V3 later); the module and the pilot write nothing in
  the assignment. Since SOG-0443 the module writes the index `missions/affectations.json` from « Affecter… » (Current level, one
  line per pilot, key `mission+pilot+role`, merged line by line; « Retirer » marks a line `annulée`; withdrawing a ferry pilot also empties `ferry.pilot` on the line of the mission, route and time kept, with `open: true`, the form of the V2 — SOG-1020, N417; `assigned_at` then keeps when the line was assigned, `updated_at` being the date of the merge). Under Aéronef, `assign_fleet.js` offers the fleet's aircraft of the
  mission's type with their state (ONE computation: `modules/aircraft/fleet_state_read.js`); the line keeps `aircraft: { type, registration }`, no new field (N414, N415). An aircraft already planned is said for any other assignment within two hours, those of the same mission and
  the ferry flights included; nothing is blocked (`aircraftTakenOn`). Several assignments can be prepared as drafts (SOG-1016, `assign_drafts.js`, N425): kept in
  `device/missions/assign_drafts.json`, on this device only, as the entry and not the line; saved together in ONE write, with one « Annuler » for the lot.
  « Garder en brouillon » is in the sheet, which lists the drafts of the mission; the whole list and « Enregistrer (n) » are in « À affecter » (Coordination), which opens a draft by
  `#missions?open=<id>&assign=&draft=<id of the draft>` (N426). An assignment already saved is opened from its line in the sheet and replaced; its pilot does not change there (N427).
  Under Pilote, Convoyeur and the registration, the sheet also says what ANOTHER draft takes: `judgeOf` of `modules/cpco/drafts.js`, the rule and the words of « À affecter » (N426).
  With the list of the free pilots, those whose availability file of the week cannot be read are named, once (SOG-1022, N429; `readDocs` and `unreadHtml` of Coordination).
  Nothing of the sheet moves while typing: the free pilots and the states follow when a field is left. The "lu" of V2 (`assignmentsRead:v1`, local) becomes the device's own record (`policy: 'cache'`),
  with the `read_at` the V2 document planned but never wrote: written once on "Ouvrir".
- **Access model, said**: the assignment is repository data readable by every pilot of the airline (the fleet's
  model, audit line 63). A meeting password in `value` is readable by all of them: a known limit, stated in the
  help ("réservez les mots de passe de session au salon lui-même"), not a reason to build accounts.
- **Rule for the list (§ 3)**: a mission assigned to this pilot with a `rendezvous_at` in the next seven days comes
  first in the list, marked "affectée · RDV ven. 14:30Z"; the draw never picks an assigned mission.
- **Exercise**: an operation's participants take off at `h_hour` + their offset (the Z's `exercise.participants`),
  as in V2; the folds open on the same clock. The V3 module reads the Z for its own mission's offset and nothing else.

### 6 bis. From my assigned line to Fuel (SOG-0442) — the hand-over contract

Written by Création with Affectation's survey, validated by the ergonomist on 04/12 (Q1 and Q2 decided, four additions, then the
remarks of Affectation and `flight.missionAs`), with the screens of Affectation's mock-up v3. Missions owns `assigned.js`, the list and
the reader (shipped with this section); Fuel owns its door, § 4 (Features).

- **The address gains no value.** It stays `#fuel?mission=<id>`, plus `&as=<kind>` only when the pilot has more than one flight to
  prepare for that mission. `kind` is in a closed list:
  - `mission`: my line of role `mission`;
  - `convoyage`: my line of role `convoyage` (the third part of the line's key `mission+pilot+role`, SOG-0443);
  - `ferry`: the ferry flight I fly BEFORE my mission, the `ferry` of my `mission` line when `ferry.pilot` is me.

  The address names a choice and never carries data. Fuel finds the line itself, among MY lines only. A forged `as` therefore picks
  another of my flights for that mission, or none. A forged `mission` picks none.
- **Several flights for one mission.** Each row of « Mes missions affectées » has its own « Préparer ce vol » with its `as`: one item
  of the list, one gesture. The ferry flight I fly before my mission is taken by its own button in the READER (the order opened), never
  in the list. Two V2 lines of the same role (written before the merge rule): the first one by take-off, the order `mine()` already gives.
- **No line found.** That is: no index, no trigram, not mine, `annulée`, a take-off more than 12 h past, or `as=ferry` on a line without
  a ferry flown by me. Fuel then opens exactly as today, from the mission alone (`missionFlight(mission)`), and says nothing more.
- **One reading function, Création's file.** `lineFor(doc, trigram, missionId, kind, now) → { kind, role, mission, registration, type,
  departure, destination, takeoff } | null` lives in `modules/missions/assigned.js`, which is already in Fuel's `meta.files`. So
  `frame/lib/mission.js` is not touched, and no other writer is involved. For `ferry`, `departure`, `destination` and `takeoff` are the
  ferry's `from`, `to` and `takeoff`. `mine()` and `lineFor()` read a line through ONE line reader of `assigned.js`: the same bounds,
  never two copies. Its bounds are those of today's `mine()`, tightened:
  - every key is read by `own()` (an inherited `pilot`, a `__proto__` line: no line);
  - 5 000 lines at most;
  - `registration` matches `/^[A-Z0-9-]{2,10}$/` (else ''), `type` matches TYPE, `departure` and `destination` match ICAO;
  - `takeoff` is an ISO UTC time (else null). A stand-by line without a take-off gives null: `alert.ready_at_utc` is never a take-off;
  - every text is escaped where it is shown (Fuel's rule, `esc`).
- **When Fuel pre-fills.** Only in the gesture that creates the flight from the mission: the flight is empty, or it is replaced after
  the frame's question (§ 4 door). A prepared flight that the pilot keeps (« Non » to the question) is never touched. Reopening Fuel
  later never re-reads the line. A started flight is refused, as today.
- **What Fuel pre-fills, by kind.**

  | kind | aircraft | departure | arrival | route | time (`planned_at`) |
  |---|---|---|---|---|---|
  | `mission` | the line's | the line's `departure` (Q1 (a): it wins over the mission's `origin`) | the mission's | the mission's (§ 4) | `takeoff` |
  | `convoyage` | the line's | the line's `departure` | the line's `destination` | none: neither the mission's points nor its time on area (Q2 (a)) | `takeoff` |
  | `ferry` | the same as the mission line | `ferry.from` | `ferry.to` | none, as `convoyage` | `ferry.takeoff` |

  - **The aircraft.** The aircraft of that `registration`: the airline's fleet when it is there, else the type's sheet, with the
    registration. When neither the fleet nor the sheets know it, Fuel says its existing sentence and blocks nothing. Features quotes
    that sentence here: « … ».
  - **A stand-by line without a take-off.** It pre-fills the aircraft and the departure, never a time.
  - **What Fuel says.** One fixed sentence: « Appareil, départ et heure repris de votre affectation. », or for a stand-by line without
    a take-off « Appareil et départ repris de votre affectation. ».
  - **What the flight keeps of the line.** The mission's id and the kind, so that the report knows a flight is the ferry flight of that
    mission. The id is `flight.mission`, which already exists (§ 4). The kind is `flight.missionAs`, the one new field, validated by the
    ergonomist (04/12):
    - its values are a closed list, `'mission'` | `'convoyage'` | `'ferry'`;
    - Fuel writes it in the same gesture as `flight.mission`;
    - absent or out of the list, it reads `'mission'`;
    - it never leaves the suite (not in a flight plan, an export or a message).

    No other new field.
- **The list, same lot** (ergonomist, 04/12).
  - `mine()` gains the stand-by, the ferry leg and the convoy order (`for_pilot`, `destination`).
  - The crew mates are ALWAYS in the order (the reader), never in the list. They are bounded to eight, with « et {n} autres » beyond,
    never a silent cut.
  - The list has no state line. It marks « ordre non lu », the word of T3's envelope, in four languages; the mark leaves on reading.
    The mark is short and never breaks (« ordre non lu » / « ordre modifié » — en « order changed », de « Auftrag geändert », es « orden
    modificada »); a registration never breaks at its hyphen either.
  - **Changed since read.** An order whose `updated_at` is later than my `read_at` is unread again, marked « ordre modifié ». An
    `updated_at` in the future, or unreadable, is not a change. Only the envelope closes again — it says the whole sentence « Ordre
    modifié depuis votre lecture. » above it — and opening it writes a new `read_at`; nothing else of the reader is reset.
  - **The order page of the reader** says, values without their labels repeated: the callsign; the aircraft as MY assignment gives it
    (the registration, then the assigned type); the stand-by at the aerodrome of my assignment (« LFSO, du 07/12 22:00Z au 08/12 02:00Z,
    décollage sous 15 min », no « Décollage » line without a take-off); the ferry flight I fly before the mission, with its own
    « Préparer ce convoyage » on a row of its own (the whole row at 390); the crew mates in a row, separated by commas, a mate never cut,
    eight then « et 1 autre » / « et {n} autres » at the end (« QUA, VIX (VAUTOUR13), KOR (VAUTOUR14), AAB, … et 2 autres »), a mate
    without callsign said by his trigram alone (« QUA »).
  - **One departure per page** (the ergonomist, 05/12): when my assignment gives a departure, « Départ » (or « Décollage ») on the order
    page says it — Fuel opens on it (Q1 (a)) —, otherwise the mission's. The route page keeps the departure of the mission's route.
  - A button label never wraps. In the list at 390, the button passes under its text, which takes the whole width; nothing changes from
    560 px of list.
  - Nothing is ever written in the assignment.

## 7. Out of scope here

Authoring and assignment (CPCO V3), availabilities and the ODV planning, the report's mission families (already in
the Report module), a weighting of the draw, mission categories of a commercial VA (`airline/settings.json` `kind`,
rule of § 10.32, no category exists yet).

## 8. Lots, in order

1. `frame/lib/mission.js`: reader + `missionFlight`, benched on the three real shapes rebuilt with invented names and
   positions (no AIP content, no mission of the user's data in the repository); checked once, locally and read-only, on the
   user's 59 missions (M-001 → its aircraft from `teams`, the minimal shape has no `aircraft` block). **Built**, case N1.
2. The Missions module: list, filters, Choisir, Tirer au sort, "Préparer ce vol" through Fuel's door; cases of a new
   area; help ×4. **Built reduced** (31 Oct 2026), cases N2–N4: a flat summary instead of the reader, no assignment, no filter by
   aircraft category.
3. The two design primitives `envelope()` / `book()` with the plain skin, then the textured skins per design.
4. The usage "équipier" (frame) and the Map's drawing of a mission (points, zones, RDV).
5. The crew's rendezvous in the assignment (after the CPCO decides its shape).

- **Time on area** (CONCEPTION 11/11 § 1 bis / ter): `readMission` reads on each point a key containing on_task, on_station, on_zone,
  hold, loiter or orbit (`hold: { min, max }`, `holdKey`); the other duration keys go to `holdUnread`; `missionFlight` passes both.

## The registry screen (12 Nov 2026, SOG-0021)

`#missions?view=registry` (or the « Registre » button of the list): one line per registry mission with the state of its file (there /
missing / unreadable / path refused), the repository missions the registry does not know, « Mettre à jour le registre » (plan first, then
« Écrire le registre »), « Corriger » (title, series, number, operation) and « Retirer du registre » (the file stays). Pure part:
`registry.js`. See DECISIONS (12 Nov).
