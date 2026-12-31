# aircraft — specification

The company's aircraft and the pilots' own, edited in the Maintenance application (and, for a pilot's own aircraft, on the pilot's
terminal): the fleets and the performance sheets. Level Courant (2: the user, 21 Dec 2026, « maintenance est au niveau 2 »; case K2242); one module, `modules/aircraft/`. The rules of V3_SPECIFICATION
§ 10.35. Why each rule is so, with its date: [DECISIONS.md](DECISIONS.md). Each rule names its case of `tests/v3` (area M,
`tests/v3/cases/aircraft.py`), or says « no case »; a rule still to build names its lot (« L2 ») and its case is written with it. A rule
with neither a case, nor code, nor a lot is a debt in DECISIONS.

**Vocabulary.** A **terminal** is a phone, a tablet or a computer. An **aircraft** (« appareil ») is a registered airframe. A **sheet**
(« fiche appareil ») is a generic type + variant, instantiated to make an aircraft.

**Files**: `module.js` (the screen, the fleets), `fleet.js` (the fleet's pure rules: normalise, match, upsert, retire, changed fields,
schema 1 read), `sheets.js` and `sheets_texts.js` (the Fiches view), `perf_prompt.js` (the text of the ChatGPT request). The sheets'
pure code (formats, completion, merge, schema `PROFILE_FIELDS`) and the registry are aerodb's (`aircraft().lib`, `frame/aerodb/`, its lot
L0).

## 1. Scope

- **In**: the shared fleet `airline/fleet.json` and the personal fleet `pilot/<TRI>/fleet.json` (L3) — list, add, edit, retire; the
  performance sheets `aircraft/sheets/<id>.json`, edited in a form built from the schema, with their sources always previewed before a
  write. **The one editor of the sheets**: Fuel's Sheets screen is a read-only list that links here (fuel SPEC § 9.8, F79).
- **Out**: engine or performance values on an aircraft; V2's « types appris » and « fusions »; users and rights; the airline's fleet
  page, pasted in the website module.

## 2. One screen, two views

`meta = { id: 'aircraft', apps: ['maintenance', 'company'], level: 2, title }`, « Appareils » in Maintenance's rail. Two views in one row of tabs
(`f-tabs`, `data-view="fleet" | "sheets"`, `aria-pressed`): **Flotte** and **Fiches**; the last one is kept on the terminal
(`cache/aircraft/ui.json`) (M6). `#aircraft?sheet=<id>` opens the Fiches view on that sheet's editor (M10); `&field=<path>` brings that field into view and focuses it; `#aircraft?new=<type>` opens the creation of that type's sheet, prefilled, and after « Appliquer » its editor (SOG-0872, M54). A row opens the aircraft's SHEET,
read only, in place of the list (SOG-0635, M53: what the form knows, nothing more; « Modifier » in it opens the editor, « Retour » of the
editor goes back to the sheet, « Retour » of the sheet to the list), one card at a time; the cards are marked `data-pane` (`fleet`,
`sheet`, `edit`). The title of a row and of the sheet is the readable name — the model the types catalogue gives
(`ctx.aerodb.aircraft().label`), else the type code — with the registration, the code second and smaller. A registration is one identity
written without dash nor space, in capitals (`registry_read.js` `normReg`): two records of the same identity are ONE row, the form with
the dash shown; the sheet says the second record and offers to keep the one shown (the other removed after the question, never in
silence); the input is lax (spaces removed, capitals), and a new aircraft whose identity is already in the fleet is refused and said.

| View | What it shows |
|---|---|
| **Flotte** | a search; the aircraft (one row each: registration, sheet, callsigns, base, state), seven then « N autres », « Ajouter » (M1); the personal ones marked (L3); the retired folded under « Retirés (n) » (L1); « Vus dans vos vols » (L4) |
| **Fiches** | a search; the sheets by family (helicopters, turboprops, jets, pistons, others), what each lacks, then the company's types without a sheet; « Importer un fichier », « Coller un texte », « Nouvelle fiche » (M6) |

**The fleet of the current airline** (V3 spec § 10.38 step 1): the Fleet view reads and writes the `fleet.json` of the folder
`FrameData.airline()` gives (`airline/<code>/`, `airline/` without an index, the personal folder for « Personnel »; a folder of another
shape falls back to `airline/fleet.json`), follows it, and on `frame-data-airline` reads the new airline's fleet (an open editor is
closed). The module declares the writes `airline/` and `pilot/` (merge `record`, as Réglages and Fuel) (M32; M1, M2 without index).
**Whose fleet** (SOG-0190, M37): the head says « Flotte de Alpha Air · Escadrille SO » (`mission_categories.js` `airlineText`, the
source of SOG-0181), « Ajouter » follows it in its flow, never alone on the right. **In Fiches, the name is the button**: a sheet's name
opens its editor (a type without a sheet: its creation), the whole line does too; no lone « Modifier » at the end of the line.

## 3. The aircraft (an instance of a sheet)

- **Fields** (schema 2 of `fleet.json`, L1): `registration` (the key, unique in its fleet), `sheetId` (the sheet it instantiates; empty:
  the type's estimate), `type` and `variant` (as the site or the report gave them, read-only text), `callsigns` (a list, cleaned:
  capitals, no duplicates), `base`, `operator`, `tacticalNumber`, `number`, **`state`** (`service`, `maintenance`, `retired`),
  **`maintenance`** `{ status, due, note }` (a text, a calendar due date shown when set, a note), **`events`** (the history, § 3 bis),
  `location` / `locationAt` (read-only: the site gives them). No performance field: an airframe that differs from its type is another
  variant, another sheet. Later, never in a sheet: the flight-plan identity of the airframe (equipment of item 10, transponder, PBN,
  SELCAL, item 19) (§ 10.35; not yet).
- **Schema 1 read** (L1): `operational: false` reads as `state: 'maintenance'`, `true` or missing as `service` (`retired` only comes from
  a gesture); `type` and `variant` kept as given; `sheetId` the type's sheet when one exists, else empty (the type's estimate); the file
  is written in schema 2 at its next write, by either writer.
- **Hours** (L5): not typed — the hours of the acquisition event plus the block minutes of the logged flights with this registration
  after the acquisition date, a flight counted once per (registration, date, off-block time). A shared aircraft's flights come from the
  airline's reports (`cr/`) only; a personal aircraft's from its pilot's own log (`pilot/<TRI>/`). Maintenance never reads another
  pilot's log.

## 3 bis. History, maintenance and costs (L6, L7)

- **History** (L6): `events[]` `{ kind, date, hours, note, cost }` holds only what a person types in Maintenance (or, for a personal
  aircraft, on the pilot's terminal): `acquisition` (the hours on the counter when it joined: not a flight, so it never counts in a
  pilot's hours, a report or the statistics), `check` (light inspection), `overhaul` (major inspection), `state` (a change of state).
  The history is the only writer of the counters. **No pilot terminal writes `airline/fleet.json`**: its writers stay Maintenance and the
  website's paste.
- **Derived, never written** (L6): a **hard landing** is declared by the pilot in the report (a box and a note in the report form; `cr/`,
  or the pilot's log for a personal aircraft) and read into the history like the hours; a **derogation** is computed at reading: a flight
  is derogatory when, at its off-block time, the hours since the last check (or overhaul) are at or above the sheet's threshold, or a hard
  landing came before it with no overhaul since. Shown in the history and in Flotte, never stored.
- **Due** (L6): hours since the last check / overhaul = hours − the counter of the last event of that kind; thresholds on the **sheet**
  (`maintenance: { checkEveryH, overhaulEveryH }`, aerodb L0 bis), company defaults in the CURRENT airline's settings
  (`FrameData.airline().settings`: `airline/<code>/settings.json` or the personal one; `maintenance.defaults`, written by Réglages ›
  Administration « Coûts et maintenance »; read here). A check is due at its threshold, an overhaul at its
  threshold or at once after a hard landing; only an overhaul clears a hard landing. Flying beyond is allowed and said: Flotte's row says
  « révision dépassée de n h » (orange) — only when a check / overhaul (or acquisition) event gives a counter; without one, « aucune
  révision enregistrée », quiet (§ 3 ter, never an overdue made up) —, Fuel's aircraft choice says it under the aircraft; no blocking, no right. A calendar due date is
  shown when set; no calendar threshold is computed.
- **Costs, data only** (L7): `cost` on an event; `hourlyCost` on the sheet (aerodb L0 bis; company default `hourlyCost` at the top of
  settings); the fuel price `fuel.price { value, per: 'L' | 'kg' }` in settings (the unit always written with the value, never one without
  the other); ONE currency for the airline, `currency` at the top of settings (ISO 4217, Réglages offers twelve codes; any code of three
  capitals of an older file is kept as it is: read `/^[A-Z]{3}$/`); densities `fuel.density.jet` and `fuel.density.avgas` (kg/L). A flight's cost = block hours × hourly cost + fuel × price, where the fuel
  is the report's (`fuelUsed` from `fuel.start` and `fuel.block` or `fuel.landing`, in the report's unit; when it is not the price's, the
  density of the one rule of `frame/lib/fuel_units.js` — the sheet's `fuelDensityKgPerL` (aerodb L0 bis), else the company default for
  that fuel in settings, else the typical value of the fuel the sheet names (`jetFuel`); a sheet that names no fuel takes its own density
  only; else no fuel cost, said, never guessed) or, for the flight under way or planned only, Fuel's trip fuel, shown as « estimation
  (plan) ». kg ↔ lb and L ↔ USG need no density. The cost of a flight and the total per aircraft are lot 3 (SOG-0990,
  `fleet_costs.js`, pure; K3497): a part that cannot be computed is not counted and its cause is returned (`block`, `hourly`, `fuel`,
  `price`, `density`); the total of ONE aircraft over a period counts its flights by the rule of its hours (`fleet_state.js`
  `flightsByReg`, `ownFlights`: once per day and time, after its acquisition, of the current airline) and the costs typed on its events
  of the period, never its acquisition, ADDED to its total (the user, 30 Dec 2026: « il faut ajouter les coûts de maintenance »;
  « au moins » comes only from a flight's unknown part). No balance of the airline is summed — the financial balance is a later roadmap item.
- **Costs on the sheet** (L7, lot 3, `costs_view.js`; the ergonomist's direction, 30 Dec 2026, K3498): a group « Coûts » in the READ sheet of
  an aircraft in Flotte (a tap on its row), before « Modifier · Retour »; nothing in the list, no sum of the airline. The period is the
  selector of the tracks of Mes vols (« 30 jours · 7 jours · Cette année · Tout », 30 days first, its bounds); the flights line
  « 4 vols · 54 h 10 de vol · 33 570 EUR » (« au moins » when a flight's part is missing), under it its three parts « heures … ·
  carburant … · maintenance 350 EUR (1 évènement) » (the maintenance typed on the events of the period, absent without one); then
  what is missing, one line per cause, three at most, the most frequent first, and once, when a cause is a setting, « → Coûts et
  maintenance » (`#settings?card=admin&panel=costs`). An unreadable report of the aircraft (or one whose registration does not read) is a cause too,
  « 1 compte rendu illisible : ses vols ne sont pas comptés », and makes the total « au moins » (Sécurisation, 30 Dec 2026), as its
  line of state is marked. Unbreakable pieces, the currency as its code, the number alone without one, a zero silent.
- **History in the editor** (L6, lot 2, `history_view.js`; the ergonomist's mockup, 30 Dec 2026): a group « Historique » after the
  fields, the events newest first (« 12 juin · Révision rapide · 1 204 h · 350 EUR », the note under it; the cost with the airline's
  currency, the number alone without one) with a trash button, no text, named « Supprimer cet évènement » (« Retirer » stays the
  aircraft's word); the hard landings of the reports quiet, without a button; the derogatory flights (« 3 vols au-delà de la révision
  depuis le 21 mai ») in orange at the head while no check / overhaul followed them, else at their date, quiet. « Ajouter » opens one
  entry line (kind, date and counter prefilled, cost « facultatif », note « une ligne »; two columns at 390, one line wide), its button
  in the ordinary style; one acquisition per aircraft. Nothing is written before « Enregistrer »: the line of changes says « 1 évènement
  à enregistrer. Prochaine échéance : … » (or « à supprimer »), the due computed with the pending events. « Enregistrer » writes the
  state both ways (`state`, `operational`) from « En service » and, on a change of state, a `state` event of the day at the current
  counter (none without a known counter). The report form has the box « Atterrissage dur » under the times (unchecked; its note only once
  checked; never a field to fill): `timeline.hardLanding: true`, `timeline.hardLandingNote` (200 characters), both removed when
  unchecked. The words of the line of state in German and Spanish are those of the sheets (« Kleine Inspektion », « Revisión menor »,
  « Grundüberholung », « Revisión general »). « Heures comptées sur les comptes rendus seuls » alone when no aircraft has an acquisition;
  followed by the aircraft without one (their number beyond five) when some have one; none when all have one.
- **Editor**: registration, the sheet (L2: chosen in a list, § 4), callsigns, base, operator, tactical number, state, maintenance, the
  history (L6, above); today the type is free text with its line « type absent de la base » (M2), and « En service » a box (M3; becomes
  the state, L1).
- **Edit**: the changed fields are listed before the write (« 2 champs changés : … »); the fields the editor does not carry are kept;
  one aircraft changes, the others are untouched; « {r} enregistré… » once written (M3).
- **Retire** (L1): « Retirer » asks, then sets `state: 'retired'`; the aircraft stays in the file with its hours and history (the shared
  fleet keeps its registration, so it is never proposed again as « seen in your flights »), folded under « Retirés (n) ». « Supprimer de
  la flotte » (a typing error) asks, then takes it out of `aircraft[]`, and refuses an aircraft that has logged flights (« a des vols :
  retirez-le plutôt »; the flights of the reports `cr/` for the shared fleet, of the pilot's log for the personal one). Today « Retirer »
  takes it out after a question, its sheet kept (M4, which changes with L1).

## 3 ter. The state of the aircraft (SOG-0988, read only)

One computation (`fleet_state.js`, pure), one reading and one rendering of the line of state of an aircraft (`fleet_state_read.js`: `loadFleetState`, `sayHtml`; the map and the blocks are `fleet_state_view.js`), two places
(the ergonomist, 30 Dec 2026). **Flotte** (Maintenance and Company): ONE list — the line of state enters the existing line of each aircraft,
under its callsign and base; the card « État des aéronefs » above the list keeps only the map; the hours sentence once, under the list.
**Pilot › Mes vols**: the block « État des aéronefs », folded under « Activité », drawn after the list of flights, with its lines (there is no
fleet list there) ordered by aerodrome then registration (the map and the lines answer each other; the aircraft without a position last).
**The reading of the fleet** (Sécurisation, 30 Dec 2026, K3494–K3496): airline/fleet.json is an untrusted input, read through ONE view (`registry_read.js fleetRead`) — a field expected text or number that is neither is set aside, never converted; `normReg` and `fleet.js regKey` convert a text or a number only; the writes reread the file and keep what the screen cannot read.
**The reading of the reports** (`crFlights`, modules/flightlog/reports.js; V3 Frame, 30 Dec 2026, K3489): ONE pass of the frame, `data.heldDocs('cr/reports/')`, when the device holds every report at the revision of the tree — each value from that Map, no read one by one, nothing of the Map kept after the reading; `null` (a report not yet downloaded, or a layer without heldDocs): the list and the reads as before.
**An unreadable report** (`crFlights` passes it alone, `bad`; the ergonomist, 30 Dec 2026, all or nothing PER AIRCRAFT; never the file's name
on the screen): its registration read, the line of that aircraft alone says, quiet, « un compte rendu illisible : état peut-être ancien » and
`stateOf` gives nothing for it (Fuel: no line, no « à ajouter »); not read, once under the list of Flotte and of Mes vols « 1 compte rendu
illisible : l'état d'un aéronef peut être ancien. » (« n comptes rendus illisibles … ») and `stateOf` gives nothing for any aircraft.
Its folded sentence: « 4 aéronefs sur 2 terrains », followed by « · F-XQ34 : révision dépassée de 3 h » when one check is overdue (several:
their number); nothing to report, nothing more. A retired aircraft is not there; an out-of-service one (`operational: false`, schema 2
`state: 'maintenance'`) says « hors service », Flotte's word (Flotte's list now reads schema 2's state too). The day of a position is
written as Mes vols writes a day (`flightlog/model.js` `dayText`: « 06-12 » on a phone, the full date on a wide screen): one form on the
screen. Nothing is written. The fleet is the current airline's (`FrameData.airline().root` + `fleet.json`, the rule `fleetFileOf`), its
defaults the current airline's settings; a fleet without aircraft shows no block.

| Value | Source | Rule |
|---|---|---|
| Position | the arrival aerodrome of the LAST report of the aircraft (`cr/reports/` and the V2 register `cr/missions.yaml`, read once by `flightlog/reports.js`; the chain of `flightlog/model.js` `fromReport`: actual landing aerodrome, else the navigation arrival, else the base of return), or the website's `location` / `locationAt` | the website wins only when it shows ANOTHER aerodrome at a LATER date than the report; the same aerodrome keeps the report; a report later than the website wins. A line of the website log or a network session never moves an aircraft. A location that is not an aerodrome code is never placed |
| Fuel on board | `fuel.block`, else `fuel.landing`, with `fuel.unit`, of that last report | shown only when the report gives the position; absent or stale: « carburant inconnu », quiet (unknown is not a zero) |
| Hours flown | L5 (§ 3): the counter of the acquisition event + the block minutes of the flights after its date, once per (registration, day, off-block time) | shared fleet: every author; « Personnel »: my reports only; a report of another airline does not count, one without airline does. Without any acquisition, « Heures comptées sur les comptes rendus seuls. » once, under the list. No flight counted and no acquisition: « aucun vol enregistré », quiet, in place of the hours; a zero stays silent |
| Next check | thresholds of the sheet (`maintenance.checkEveryH`, `overhaulEveryH`), else `maintenance.defaults` of the airline's `settings.json` | the nearer of check and overhaul (an overhaul counts as a check). Under the threshold: « révision dans n h ». Beyond it, « révision dépassée de n h » (orange) ONLY when a check / overhaul event gives a counter (L6); without one: « aucune révision enregistrée », quiet. No threshold (neither the sheet nor the airline's default): nothing on the line; ONE line under the list, only when there is one: « Sans intervalle de révision : F-XQ78. » (the registrations; beyond five, their number) |

**Map**: the base of the Map (`maps/lib/map_base.js`): the plain background at once, the tiles (`tiles.openfreemap.org`, declared in `meta.net`) only when
the map is on screen (never inside a closed fold; the plain background and its marks stay until the tiles are drawn), ONCE per mount: the map stays
mounted from one reading to the next (cr/, airline/), only its marks move, and nothing is redrawn when they did not change; the night
background when the frame's resolved theme is dark (`frame/lib/theme.js` themeOf, case K3475) (the background chosen on the Map is not followed yet); each reading carries a number, and an older one that
ends after a newer one replaces nothing (Sécurisation, 30 Dec 2026, case K3474); one mark per aerodrome: one family, its sign (`frame/lib/icons.js`; one aircraft: the sign
without « 1 »); families mixed or a family unknown: the count alone, no sign (never the plane's sign for a helicopter). A tap on a mark
highlights the lines of that aerodrome; in Flotte it also brings them to the head of the list, even out of the search or beyond the lines
shown, and a second tap gives them back their place. The map is OPEN at once (« il faut qu'on voie une carte », the user's words): in Flotte at
both widths — on a phone about a third of the screen high, foldable under « Carte · n terrains », the fold kept on the device
(`cache/aircraft/ui.json` `mapFolded`) —; in Mes vols the block stays folded under « Activité », and once opened its map is open too (beside the
lines on a wide screen). No aerodrome placed: no map. Cases K3470–K3477. **A drawing of the host** (SOG-0993, `overlay` of `mountMap`/`syncMap`): `bounds()` joined to the aerodromes frames the map, `plain(g, toC, size)` draws on the plain background under the marks (called again at every plain redraw: no state), `tiles(map)` once per mount, `stop()` with the map; `redraw()` on the handle frames again; a host that throws never breaks the map (K3478).

**The tracks kept with the reports** (SOG-0993, `fleet_tracks.js`; Flotte only). The block of My flights (`flightlog/tracks_view.js`, `kept` mode:
selector aircraft and period, altitude legend only when a track is drawn, plan and tilted view, list, profile; no folder, no file) on the map of
the card, fed by `st.reports` (the reports the state was computed from, and who they count for). Shown: the reports on an aircraft of the fleet of
the OPEN airline, counted as the state counts them (never another airline's; in « Personnel » only mine), never a personal report in an airline;
the track is the one of the closed reader (`fromReport`), and of two reports of one flight the one that holds a track. A report that cannot be
read (of an aircraft of the fleet, or of one that cannot be told) is said with the sentence of the costs. Nothing kept in the period: « Aucun
trajet gardé sur la période choisie. »; nothing kept at all: nothing is added to the map. Cases K3526–K3528.

**For another screen (SOG-0992, Fuel).** `fleet_state_read.js` `stateOf(ctx, reg)` gives `{ row, settings }` for ONE aircraft: the fleet is read first, and the reports (`cr/`) only when the registration is in the current fleet (an aircraft out of it or retired: `null`, nothing read in `cr/`); `inFleet(ctx, reg)` answers from the fleet alone. `sayHtml(ctx, r, { parts })` says only the pieces asked (`at`, `fuel`, `flown`, `due`); `dayOf(date, wide)` writes the day as the line does. No cache: one reading per opening (K3477).

## 4. Adding an aircraft: choose, then fill

- **Today**: an empty editor; « Enregistrer » writes; a registration already in the fleet is refused and said (M2).
- **A type with no sheet** (29 Dec 2026, the ergonomist; Frame's agreement): after « Enregistrer », when the aircraft's type has no
  performance sheet in the registry (neither its code nor its type), the head of the Fleet says « Créer la fiche XQ12 — Maintenance › Fiches »,
  the words and the rule of the aircraft field of Fuel (`createSheetLine` of `frame/lib/aircraft_field.js`); its gesture opens the creation
  prefilled from the type (as `#aircraft?new=`), greyed with its reason below the level « Courant »; any other gesture takes the line away (K3393).
- **L2**: step 1, choose the sheet in the list (a search; « Nouvelle fiche » when the type is missing, then back to step 1); step 2, the
  aircraft's own fields; « Enregistrer ». From a sheet's editor, two gestures: « Créer un appareil » (step 2 with this sheet chosen) and
  « Utiliser pour un vol » (Fuel with the sheet alone, § 7).
- **From the French register** (31 Dec 2026, the user: « toujours pas de recherche des aéronefs français depuis l'imat ? »; the ergonomist's
  states; Frame's agreement on `frame/lib/aircraft_field.js`): ONE question to the register for the Fleet and the common aircraft field,
  `registry_ask.js` (the launcher's verb aircraft/registry, else the published `registry/fr_immat.json` through `registry_read.js`; the words
  `REG_TX`; `typeCandidates`, of which the Fleet takes one only when it is alone). A French registration (`F-XXXX`) chosen in Fuel's field
  from a register line is kept in the pilot's « Personnel » fleet `pilot/<TRI>/airline/perso/fleet.json` (registration and type of our
  base, nothing else; never a company fleet; a file that could not be read is never rewritten; no write without a trigram);
  `#aircraft?view=fleet&reg=F-XXXX` opens the Fleet searching that registration (its register line, « Créer à l'identique ») (K3551–K3553).
  The Fleet asks the register when its search fields are LEFT (Enter, focus lost), never while typing (the user's rule of 24 Dec 2026),
  « Recherche dans le registre français… » meanwhile (M45, M49).

## 5. The fleets

- **The shared fleet** `airline/fleet.json`, edited in Maintenance › Appareils. Two writers, aircraft (one aircraft at a time) and the
  website's paste; both declare `{ prefix: 'airline/fleet.json', merge: 'record' }`, and both move to schema 2 together (L1). Each write
  here reads the file just before, changes one aircraft and stamps `updated_at` and `by` (M2, M3). A site paste after an edit keeps what
  the page does not carry (website's rule; no case here).
- **The personal fleet** `pilot/<TRI>/fleet.json` (L3): the pilot's own aircraft, the same editor on the pilot's terminal; the box
  « personnel » chooses where an aircraft lives. An aircraft lives in one fleet; moving it is a retire + add, said. The same registration
  in both: the shared one wins for reading, the personal duplicate is flagged « déjà dans la flotte partagée — retirer de la mienne ».
  Said limit: readable by every pilot of the airline, as every file of the repository. Fuel's aircraft list shows both, the personal
  ones marked.
- **Seen in your flights** (L4, « lazy » as in V2): in Flotte, the registrations of the logged flights that are in no fleet, with the type
  the report named, each with « Ajouter » (step 2 pre-filled: the registration, the sheet guessed from the type when one exists; the
  personal fleet by default on a pilot's terminal, the shared one in Maintenance). Nothing is written before « Enregistrer »; the
  flights keep their registration as text.

## 6. The sheets (`aircraft/sheets/<id>.json`)

- **A sheet is a type + variant, without registration** (L0, aerodb): its id is the type (`C30J`) or the type and a variant
  (`C30J-<VARIANT>`, capitals `[A-Z0-9-]`, unique); the variant's label is free; it holds the performance and nothing of an airframe.
  « Immatriculation » and « Indicatif » are not in `PROFILE_FIELDS`. An existing sheet keyed by a registration is read as a variant
  « TYPE · F-XXXX », nothing lost nor hidden; « Convertir en variante » is an explicit gesture (L2). The V2 mirror keeps being written
  as is until V2 is off.
- **One writer**: every write goes through `aerodb.aircraft().sheets.put(sheet, { source })`: the changed fields are stamped (`_fields`:
  source and date), the old values kept (`_kept`), the V2 mirror follows. The module never writes `aircraft/sheets/` itself (M8).
- **Every write is reviewed**: whatever the source, the result is shown field by field (old → new, ticked; a field already filled that
  a completion would replace is unticked); nothing is written before « Appliquer »; an unticked field keeps its value; one sheet at a
  time (M8, M9, M13).
- **The form follows the schema**: `PROFILE_FIELDS` gives the groups and fields, `maxCrosswindKt` included; the RPM / fuel-flow table is
  its own block, fields on a computer; on a phone read in a table and typed row by row (the frame's box, `.f-modal`, K2713): a tap on a
  row opens it in the box (`role="dialog"`, labelled fields « RPM », « Altitude (ft) », « Débit (<unit of the sheet>) », « TAS (kt) »,
  « Débit min », « Débit max » (none optional: at least one of the three, K2856), the same reader `data-rpm` as the computer table; « Fermer » or Escape writes it to the draft, a row
  left without RPM is dropped; « Supprimer cette ligne »; the focus goes to the first field, then back to the row); « + Ligne » of a group
  opens the box on a new row of that group; a tap on the veil closes like « Fermer », without loss (nothing is saved before
  « Enregistrer »). With a keyboard (390 × 420) the field with the cursor is in view and « Fermer » is reached by scrolling inside the
  box (the ergonomist's condition for the box before `.f-modal.f-form`, Frame after the tag; K2713); the provenance of a filled field is a mark « • » at the end of its label
  (`<span class="ac-mark" data-origin="<path>">`, « source · dd/mm » and the kept values in its title, said by a tap), never a line
  under the field, and each card says the distinct sources of its fields once in its title (`data-sources`, « Sources : base V2 ·
  11/01, import · 11/01 »; under the title on a phone) (SOG-0057, V3 spec § 10.43; M33); « Carburant en volume » and « Densité »
  keep a line of sixty signs at most and a « ? » to their paragraph of the help (`#help?m=aircraft&a=aircraft-fuel-volume`,
  `aircraft-fuel-density`), the explanations themselves being in the help (M23, M33); the fuel fields carry the unit they are read and typed in; airframe and propulsion that aerodb's
  types base gives show « auto · … » and stay empty in the sheet (M7).
- **The editor's head** (SOG-0074): a sticky line (`data-edithead`) with « Retour », the sheet's name and its unit of reading
  (« lb · lb/h »), a button that leads to « Carburant lu et saisi en »; the unit is the module's, never the frame's header (M35).
- **Curves per altitude** (SOG-0028, V3 spec § 10.37 C): the curve of one altitude is the rows of `rpmFuelCurve` sharing `altFt`
  (the column « ft »), the rows without altitude one more curve with the cruise point; no second field (`cruise.curves` was not
  added: one source, SOG-0023). The rule of SOG-0015 (a flow that goes down while the rpm goes up is said, its row in orange, never
  corrected) applies to each curve apart, the altitude said: « Débit à 2300 rpm supérieur à celui de 2500 rpm à 8000 ft : fourchette
  mal lue ? »; a lower flow at a higher altitude is no fault (M26; M24 for the curve without altitude). With more than one curve
  the table is one folding group per altitude, the rows without altitude first (« 8000 ft · 4 régimes »; folded when there are more
  than two, a group holding the warned row or a new empty row open; the state kept from one drawing to the next of the same sheet);
  one curve, the flat table as before. Each row has an optional TAS (`tasKt`, kt), read by Fuel when present (M28). « + Ligne » is
  under each group (and under the flat table) and puts the new row in that group, its altitude filled; « + Altitude », on its own
  line with « Proposer depuis les mesures » at the bottom of the card, adds a row without altitude, the one that opens a new
  altitude (the ergonomist, 23 Dec 2026; K2710); that row stays under the last group, where the button is, the cursor in its altitude,
  and joins its rank only once the altitude is typed and the field left (nothing jumps while typing; the cursor goes on to the next field). On a phone the read table has columns of fixed widths, the same in every group (K2711), and no « ft » column: the group says the altitude, a single curve with an altitude is one group too (K2712); « ft » stays in the computer table, headed « Altitude ft » like « TAS kt » (K2710). The flow of a read row is the nominal first, its range in brackets: « 40 (38–42) », « 49 (max 52) », « 49 (min 45) », « 47 » alone, written the same way by the review before « Appliquer » for a row removed, replaced or added (one function, K2796); a focused read row has a light background (K2712, K2713). In the box of a row the range holds min ≤ nominal ≤ max (each bound against the nominal, when both are given): a bound out of it is marked (aria-invalid) with « au-dessous / au-dessus du débit nominal » under it, the row stays out of the sheet (the read table keeps the old row) and the box reopens on what was typed (K2795). On a computer the fields of the table are marked the same way while typing (the same flowFaults and markFaults); « Enregistrer » leaves such a row out of the sheet (its stored row stays, a new one is not written), the review says it in a note, the valid rows of the same save enter, and after « Appliquer » the row comes back as typed, still marked (K2819). Never a silent loss: a row whose entry is out of the sheet says « à corriger » in the flow cell of the phone's read table (ordinary ink, the row keeps its height); « Enregistrer » with such a row (phone or computer) asks the frame's question « Une ligne de la table n’est pas enregistrée : sa saisie est à corriger. » (one sentence for an inconsistent range and a row without flow), « Corriger la ligne » (full: the box reopens, or the cursor goes to the marked field) or « Enregistrer sans elle » (the other rows saved, the entry kept, still to fix); « Annuler » in the review drops the whole draft, these entries with it (K2852, K2853). At edition a row needs at least one of its three flows (min, nominal or max: the user's rows « min » alone, as in the S210 sheet, stay valid); a row with an rpm and no flow has its THREE flow fields marked by the same flowFaults and markFaults — only from the first gesture that leaves it (« Fermer » of the box, after which the box reopens marked; « Enregistrer »; on a computer the cursor going out of the row, or a drawing of the editor): the box of a new row opens with no field marked, and typing never marks it (K2925); described by the permanent line « Au moins une des trois valeurs. » (ordinary ink, the size of the page text --sog-size-s at both widths like the sentence under a field; under the fields in the box, in the foot of the table starting under the first flow field on a computer: no sentence of their own under a field); the review says « RPM … : à corriger, ligne non enregistrée » with the word of the table; the heads of the computer table read the keys of the box: « RPM », « Altitude (ft) », « Débit min », « Débit (<unit>) », « Débit max », « TAS (kt) » (the read table of a phone: « RPM », « Débit (<unit>) », « TAS (kt) »); on a computer the sentence of an inconsistent bound starts at the left edge of its field (.ac-rpmcell, K2853); and stays out like an inconsistent range; a row of the sheet reopened and closed unchanged is never held. A row without nominal is written by its form, never a bare number: « (min 30) », « (38–42) », « (max 52) » in the read table and the review (K2856, K2890).
- **« Courbes »** (SOG-0055): a fold at the head of the RPM table's card (no new card, rule 13), drawn when two rows have a flow: the
  flow against the rpm in the unit of reading, one line per altitude in the frame's chart colours (`--sog-chart-1…6`), a legend naming
  each altitude; the level points of « Proposer depuis les mesures » over it as squares, in their curve's colour when at its altitude,
  muted otherwise (the fold opens when they are there). The drawing lives in Appareils: Fuel adjusts the flight, not the data (M30).
- **« Proposer depuis les mesures »** (SOG-0052, step 1; V3 spec § 10.37 C): in the RPM table's card (computer screen), one or more
  Fuel Phase Monitor journals (`.csv`, `.csv.gz` decompressed in the page) chosen with the file picker, read on the device, never
  kept, published or sent; only the windows of the sheet's type (`aircraft_icao`); the level points of `modules/stats/phases.js`
  listed with their deviation from the sheet's curve of the same altitude (« fiche 40, écart -5 % ») or « ligne nouvelle », their
  seconds and flights; each ticked point goes into the draft (the row of the same altitude and rpm replaced, else added, in the
  sheet's unit); nothing is written before « Enregistrer » and « Appliquer » (M27). **The windows set aside are said, never lost in silence**
  (the ergonomist's condition; `measure_aside.js`, case K3369): counted by closed cause — no aircraft type (`aircraft_icao` empty or « UNKNOWN », any case: what
  FuelPhaseMonitor writes when the aircraft gives no ICAO code) and another type (its codes, three at most, then « … ») — and, when nothing is proposed, ONE
  sentence of a closed list says the true cause: no window read (« Aucune fenêtre lue dans ces fichiers. »), no window of the sheet's type with what was set
  aside (« Aucune fenêtre de {icao} dans ces fichiers. Hors de cette fiche : {aside}. »), or, only when windows of the type exist and none is usable,
  « Aucune fenêtre de palier exploitable de {icao} … » as before; points found with windows set aside: one line says them (« Hors de cette fiche : {aside}. »,
  `info`). The pieces of {aside} have two forms per count, never a plural in brackets (the ergonomist): « 1 fenêtre sans type d'aéronef » / « {n} fenêtres
  … », « 1 fenêtre d'un autre type (XAAA) » / « {n} fenêtres d'un autre type (XAAA) » for one code, « {n} fenêtres d'autres types (XAAA, XBBB) » for several. No gesture gives windows of no type to the sheet yet (the ergonomist's mock-up).
  **« Depuis le dossier Output »** (SOG-0052 step 2):
  when the launcher has AeroDB's job `stats/output` and the workstation's folder is set and exists, a button lists its journals (name,
  size, date; the folder said by its two last names, never its whole path) to tick; « Lire les journaux cochés » has the launcher read
  them (`read`, the text in `_text`, never kept) and they go through the same computation as a chosen file; with the job but no folder,
  « Régler le dossier d'X-Plane » (SOG-0521 (1): ONE setting, no field of its own) is a link to the field of the X-Plane folder in Données
  (`?app=maintenance#data?xplane=1`, the field focused, with or without the personal-use tick), from which the launcher deduces `Output`; no
  launcher or no job: nothing shown (M29, a fake launcher). The measured **climb and descent** (`phaseSummary`) are one line each
  under the points: rpm, flow, rate, IAS, the throttle when the journal has it, and the sheet's current rpm and flow; ticked, they
  fill `climb` / `descent` (`rpmNominal`, `fuelFlowPerHour` in the sheet's unit, `rateFpm`, `iasKt`, `tasKt`) of the draft; the
  throttle is said, never written (M31). The points are on the ladder of significant levels (SOG-0075: FL181 → FL200); an
  interpolated level is greyed and says « extrapolé »; the raw windows of the accepted points are kept on the device
  (`cache/aircraft/raw/<sheet>.json`, never published, never in git), the sheet staying the source of the charts (M36).
- **Fuel read and typed in the unit chosen** (SOG-0032): « Carburant lu et saisi en » offers kg · kg/h, lb · lb/h, l · l/h, US gal ·
  gal/h (the sheet's own unit first); the quantities, the flows and the RPM table are shown converted, the unit written beside each
  field and in the table's head, by the frame's rules (`frame/lib/fuel_units.js` `toKg` / `fromKg`, the density of the sheet, else the
  type value of its fuel), never recoded in the module; a line says the stored unit and the density when they differ. The sheet keeps
  its stored unit: a typed value is converted back to it (to the thousandth), an untouched field keeps its stored value exactly (no
  rounding drift); a sheet typed in lb/h read in kg/h gives the same curve (M25). The choice lasts for the session (no case).
- **One source** (SOG-0023, 5 Nov): the JSON sheet; a `.lnmperf` is an import (through the review) or an export, never read to draw
  a screen, never merged without the review (no case: nothing in the module reads one otherwise; the automatic follow of aerodb is D4's).
- **Two fields explained** (SOG-0011): « Carburant en volume » and « Densité du carburant » carry a help line; a bounded field (the
  density, 0.5–1.0) out of its range is refused at « Enregistrer », said, nothing written (M23).
- **Sources**: an edit, stamped `edit` (M8); « Importer un fichier » (`.csv`, `.json`, `.lnmperf`, `.xml`, `.txt`) and « Coller un
  texte », stamped `import` (M13, M9; the formats: F10); « Compléter avec ChatGPT » copies the request and opens chatgpt.com in a new tab (the request in the address when under 7000
  characters), the reply pasted under it (`perf_prompt.js`), stamped `chatgpt` (M22, M15);
  « Compléter depuis une autre fiche… », the empty fields only (M14): a button, one line, that names no other sheet until asked; it
  opens the aircraft search of aerodb (the Flight step's: sheets, fleet, reference), one row per sheet, the open one never (SOG-0073,
  M34); « Compléter (EUROCONTROL) », stamped `eurocontrol` (no case).
- **New sheet**: « Nouvelle fiche » opens the common aircraft field (`frame/lib/aircraft_field.js`, the one of Fuel; the user, 21 Dec
- **Example sheets** (the ergonomist, 21 Dec 2026): the sheets shipped with the suite (`frame/aerodb/demo_sheets.json`, `example: true`, read only) are listed with the badge « exemple » and the line « Fiche d’exemple livrée : « Modifier » en fait votre fiche. », never « saisie »; « Modifier » calls aerodb `sheets.copyExample(id)`: the copy, under the free id of its type, is a sheet of the station and opens in the editor; the example gives way to it. Fuel › Sheets says « exemple livré avec la suite ». The fleet step of « Créer une compagnie » never proposes them. Cases K2370, K2371.
  2026: « le même champ partout ») at the head of the list, never a bare box: types by code and by name, a proposal gives its type; a
  code absent from the list is taken with « Type absent de la liste : la fiche sera créée sous le code ZZZC. »; a text not shaped like a
  type code (two to four signs, a letter first) is refused, its line under the field and « Créer la fiche » greyed (K2367). « Créer la
  fiche » of a company type takes its code without asking; a type the registry does not know is a sheet with that id, nothing more; then
  the review (M12). Fuel's « Créer la fiche ZZZC » arrives here by `new=<type>`.
- **Remove**: a question, then `sheets.remove(id)` (M11). **Export**: « Exporter .lnmperf » (refused with the empty fields Little
  Navmap needs) and « Exporter JSON », as downloads (no case).

## 7. A flight with an aircraft or a sheet alone

`flight.aircraft` is `{ registration, … }` (its sheet read through the fleet) or `{ sheetId, type }` without registration — the shape Fuel
already reads as « other type »; no new key in `current_flight`, shared with the Map and the Report. « Utiliser pour un vol » writes the
second (L2, with Fuel). The report keeps a registration as typed when it is in no fleet.

## 8. Rules of the frame

- `meta.reads`: `airline/`, `cache/aircraft/` (and `cr/` for the flights of an aircraft, L1 and L5; `pilot/<TRI>/` for the personal
  fleet and its pilot's log, L3); the sheets and
  the types through `ctx.aerodb` only. `meta.writes`: `{ prefix: 'airline/fleet.json', merge: 'record' }`, `{ prefix: 'cache/aircraft/',
  policy: 'cache' }` (and the personal fleet, L3); the sheets through aerodb. `meta.files` lists every file it imports (I26).
- Texts `[fr, en, de, es]`; 44 px targets; `ctx.ask` for every removal; no native dialog (M4, M11).
- **On a phone**: no horizontal overflow at 390 px; the fleet's rows are 44 px, the list shows its seven rows with search, « Ajouter » and
  « N autres », nothing else; the sheet form has two columns at most (150 px a cell), each field at its own height, a checkbox at its
  size; a row of the sheets list gives its text the width, its actions go under it below 480 px of module (M5, standard and cupertino).
- A status line in `cache/aircraft/status.json` (frame INTEGRATION § 10.0): « N appareils, M fiches[, K types de la flotte sans fiche] »,
  shown in Maintenance's status block, linked to `#aircraft`; written only when it changes (M6).
- Help chapter `modules/aircraft/help/{fr,en,de,es}.md`, anchors `aircraft-…` (the help's own cases).
- **One view per entry** (SOG-0231, 11 Nov 2026; the user: « 2 entrées » of Compagnie): the module belongs to Maintenance and Compagnie
  (`meta.apps`); the frame's entries open `#aircraft?view=fleet` (Compagnie: « Flotte ») and `#aircraft?view=sheets` (Maintenance:
  « Fiches »); with `view`, the module shows that view only, titled with its name, without the bar of two views; without it (an old
  address), both as before; `?sheet=<id>` still opens the Fiches on that sheet. M39.
