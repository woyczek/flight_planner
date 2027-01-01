# report — specification (regeneration prompt)

This document describes the V3 report module completely enough to rebuild it without seeing its code. The reference
implementation is `modules/report/module.js` (the screen), with `vocab.js`, `model.js`, `fpl.js`, `text_import.js`
and `families/*.js` copied from V2 (`shared/mission_core/`) unchanged but for their globals, and `frame/lib/last_flight.js` (shared pure code, owned by report) ported
from the V2 launcher (`tools/launch.py`). How the frame mounts it: [INTEGRATION.md](INTEGRATION.md). Choices and dates:
[DECISIONS.md](DECISIONS.md). What V2 did and what was kept: [READING.md](READING.md).

**As a prompt**: ask for ES modules (no build, no dependency) for the frame's loader (`meta`, `mount(el, ctx)`,
`unmount()`); every rule below is a requirement, section 7 (invariants) always wins.

## 1. Purpose

The mission report of the Pilot application, written with as few gestures as possible on a phone and on a desktop. A
report is not necessarily attached to a mission. Three steps: **Flight · Mission · Result**. Nothing is required;
what is missing is said in the Result step, never blocking.

## 2. Screen

- **Phone** (below 980 px): one step at a time, a step bar at the top (a ✓ on a step that has its essentials: flight =
  registration, or type and callsign, and take-off and landing; mission = series; result = outcome), "Next" at the
  bottom of a step, the save button sticky at the bottom of the screen.
- **Desktop** (980 px and wider): the three steps side by side, no step bar, no "Next".
- **Flight**: a "current flight" card when `pilot/<trigram>/current_flight.json` (fuel and maps) has an aircraft or a
  route — "Use" fills the empty fields only (registration, callsign, type, departure, arrival, alternate, distance,
  level),
  and the card says where its prefilled fields come from in **one muted line under its title** (§ 2 bis). Then date, registration, type, full callsign, departure,
  arrival, engine start, take-off, landing, shutdown; folded: callsign parts, flight plan callsign, departure and
  return bases, actual landing aerodrome, alternate. Then the **sources** (§ 6). The six aerodrome fields (departure, arrival, both
  bases, actual landing aerodrome, alternate) are the suite's shared aerodrome field (`frame/lib/ad_field.js`, alpha 7, the
  ergonomist 21 Dec 2026): completion by code, name, town or country, the name under the field, one list for the step; what is
  written stays the text of the field, as before (K2243). A label is never cut by an ellipsis: two lines at most, and the fields of
  a row keep their inputs aligned (a field is label, input, name line on three rows shared by the grid, CSS subgrid; K2245);
  a short label beside one on two lines stands at the bottom of its row, against its field (the ergonomist, 21 Dec 2026; K2245).
- **Mission**: family (the sixteen V2 families, each said **acronym first, then its long name**: « SAR · Récupération de personnel »,
  as the V2 wrote « SAR — … »; `vocab.js` `familyText` / `familyParts`, the one source also read by Missions; SOG-0179, G8; a new report takes the family of my last saved report, HEMS the
  first time), series (the family's, first one by default), mission identifier (optional), the common "Task / mission
  order" block (objective, instructions, priority; folded) for the families without an order block of their own
  (`ownOrder`: FIRE, ISR, LE), then the family's blocks, the first one open, the others folded; collections with add
  and remove. A block or a field with a `when` condition is shown only when it holds for the mission (V2 context:
  family, series, capabilities, aircraft categories, family flags); a change of series redraws the step.
- **Result**: outcome, observations, crew (role from the family's roles, name; my trigram as aircraft commander in a
  new report), fuel unit, start and landing; the list of what is missing (registration, take-off and landing, crew,
  fuel, outcome) and the V2 consistency checks (date invalid or in the future, invalid time, times out of order,
  timeline over 20 h, final fuel above the start) as warnings.
- **Top**: the report number (or "Editing CR…"), "New report" and **"PDF / Print"** (§ 2 ter). **My last reports** is a folded list at the end
  of the Flight step, one line per report (number, date, registration, family; ten most recent of mine), a line
  reopens it for editing — never a screen of its own.
- **Save bar** (sticky, with its note): two buttons of 44 px, **Save** (filled) and **Save and record on the website**
  (§ 3 bis; outline, same font, never folded: an ellipsis and the full text as `title` when the width is short), on two
  lines (one line from a 700 px wide pane), 112 px high at most with the thick rule of `metro`. Greyed when the airline
  setting has no address: the reason is the button's `title` and one muted line under the bar ("website address not
  set"), never inside the button; bar and line stick together (`.rp-dock`).
- **Result step, folded "On the airline website"**: how the hand-off works, the "→ Vol" bookmark to drag to the
  bookmarks bar (a click on it in the suite only explains), "Copy the fields" (one line, for a phone).
- **Draft**: every change is kept on the device (`cache/report/draft.json`, after a quiet time) and restored at the
  next mount with a notice; saving removes it.
- Texts in four languages (labels of V2); codes typed in capitals; time and date fields of the device.

## 2 bis. Uniform fields, provenance line

- **One look for every card**: all fields of a grid are one `--sog-touch` (44 px) high, label and value in the frame's field
  size (`--sog-field-text`), labels on one line (ellipsis, the full label as `title`); a grid cell has `min-width: 0` and
  `align-content: start`, so nothing is wider than its column and a field never stretches to its neighbour's height. Card
  titles are the frame's `h2`; the module has no `font-size` of its own (G4 reads the source for `font-size` outside
  `--sog-size-*`).
- **Where a value came from** is never an element of the grid. Each card has **one muted line** (`--sog-size-xs`,
  `.rp-src`) before its fields: "Prefilled from: <source> · <source>" (the distinct sources of the card's fields, in the
  four languages), followed, for an older report, by the times entered in the device's time ("Take-off entered 18:30
  local"). It disappears when nothing is prefilled. The line is a plain text, readable on a touch screen (a coloured dot
  with a `title` was rejected for that reason, see DECISIONS).
- **V2's rule amended** (28 Oct 2026, Simplification, on every width): V2 showed each prefilled field's source in its
  label until the field was edited; V3 names the sources once per card, in that line. A field edited by hand leaves the
  line (its source is forgotten, as in V2). "Entered 18:30 local" of an older report stays in the line for each converted
  time **until that field is edited or the report is saved** (then the time is the pilot's, or written in UTC): it is the
  only place where the time as it was entered remains visible.

## 2 ter. Printing (SOG-0827)

- "PDF / Print" (the suite's words, `shared/mission_core`; « PDF / Imprimer », « PDF / Drucken », « PDF / Imprimir ») is a gesture of
  the top row, at every width, the phone's included. It opens **the browser's print** (which also offers the PDF): nothing is
  downloaded or sent, no library, no host.
- The click lays a **sheet** in the module (`.rp-sheet`): « Compte rendu pour {a} » as the screen says the company (the module's
  title alone without one), the report number below it (« Brouillon » / « Draft » / « Entwurf » / « Borrador » without one), then the
  three steps in their order with the **filled fields only** — those of the folds included —, named as on screen (« (Z) » for a time
  of the timeline), a list's value by its label, a collection as a table. « Famille » and « Série » side by side. Nothing else of the
  screen: no prefill, no sources, no measures to choose, no bar.
- Values as the sheet writes them: the date by the frame's writer (`fmtDateZ` in the language, without the time, « 04/12/2026 »;
  an unreadable date as written); the fuel and the freight **followed by their unit** (« FOB départ 12 000 kg »; thousands by
  `toLocaleString` of the language; no « Unité » line; without a unit, the number alone); the other numbers as written. One label
  width for the whole sheet (32 mm): the values of the left column and of the full rows on one vertical. A longer label goes to the
  line in its column (a word that does not fit is broken), never over its value.
- The head of the screen: « Nouveau CR » and « PDF / Imprimer » never part (one group). On a phone (≤ 760 px) the label of a saved
  report (« Modification de … ») is alone on its line, the two gestures side by side below; a new report without a number has the
  two gestures alone (no empty label). On a wider screen, one row as before.
- The sheet stays until the **first gesture on the page** after printing (pointer or key), not until `afterprint`: Android sends
  it before its preview is drawn. Hidden on screen meanwhile; the next « PDF / Imprimer » replaces it.
- While the sheet is laid, print media shows **it alone**: whatever neither contains it nor is in it is not drawn (bars, navigation,
  buttons, notes, the form, another pane). A4 portrait; **black on white** whatever the design, by day and by night; a step that
  fits on one page is not cut.
- Every text of the sheet goes through `esc` (a reopened report is a file any pilot writes): a third-party text stays text. G23.

## 3. Saving

- **Measurements** (V3 spec § 10.37 A step 3): a fold « Mesures » at the end of the Result step reads Fuel Phase Monitor journals
  (chosen on the device, or the three newest of the workstation's Output folder through the launcher's job `stats/output`), makes
  them flights (`modules/stats/phases.js` `flights`), and proposes those whose registration and UTC times overlap the report's (the
  report's times are UTC, § 6); « Garder ce vol » puts the flight's aggregate in the record (`measured`: `source`, `flightId`,
  `registration`, `startUtc`, `endUtc`, `fuelKg`, `fuelUnknownMin`, `minutes`, `phases`, `cruise`), saved with « Enregistrer »;
  « Retirer » takes it out; nothing raw of the journal is kept (G6). A fuel measured in part is a minimum, said by
  `modules/stats/fuel_text.js`: « Mesuré : au moins 2 kg · … » and « mesures de carburant incomplètes : N min sans débit connu »,
  in the list, the kept aggregate and the sheet (SOG-0896, G25).
  **The track kept with it** (SOG-0994, the user's « oui », 30 Dec 2026; Sécurisation's conditions): « Garder ce vol » ALONE puts the
  flight's track in `measured.track` — the pieces of `modules/stats/tracks.js` `keepTrack` (100 points at most, 4 decimals, an integer
  altitude or null, no time, no file name), of the same flight; keeping another flight replaces it, « Retirer » takes it out with its
  flight (SOG-0995). Before the touch, once under the list: « Le trajet est gardé avec le compte rendu : toute la compagnie peut le
  lire. » (also under the kept flight while it has a track); a flight whose track cannot be kept whole says on its line « Le trajet de
  ce vol est trop long ou trop haché pour être gardé ; ses mesures le seront. » and keeps its measurements. The screen never promises
  an erasure. The track never leaves the airline: not in « Copier les champs », not in the website link, not in `cr/missions.yaml`
  (the bridge leaves it out). K3530, K3531.
- **Airline** (V3 spec § 10.38 step 1): the record carries `airline`, the code of the current airline (`ctx.airline.code`,
  `default` without an index); a record already saved keeps its own (G5). **Said under the title** (SOG-0181, G9): « Compte rendu pour
  SO Group · Escadrille SO » (name and kind, `mission_categories.js` `airlineText` / `KIND_NAMES`, the kind read where Settings writes
  it: `settings.json` `kind`, `kindOf`; « Personnel » alone for the personal airline). It is the airline of the aircraft when the report
  is created — the current airline, whose fleet the aircraft comes from —; the first save writes `airlineName` and `airlineKind` with
  `airline`, and a saved report always says those (a report from before without a name: the airline's name of today), whatever the
  current airline becomes. Until it is saved, « Changer » beside the line opens a list of the index's airlines and « Personnel »; a choice
  calls `FrameData.setAirline` there, without leaving the report (SOG-0181 refused on 10 Nov: « on ne revient pas sur l'écran « CR » »),
  the draft untouched; a saved report tells the frame its airline (`ctx.workAirline`, frame INTEGRATION § 15.5: the header says « AAA ≠
  BBB » when the current one differs), cleared at unmount (G12). Without an airline named (the device without an index: the code
  `default` and no name), there is no line and so no « Changer » — the only choice would be « Personnel » —, and the sheet is titled
  « Compte rendu »: the internal code is never shown (the ergonomist, 21 Dec 2026, first start; K2244). A line of its own under the title, since on a phone the frame's header
  carries the title.
- **Load** (V3 spec § 10.38, SOG-0041): « Utiliser » on the current flight takes its `missionCategory`; a category the airline knows
  (its `categories.json`, or the common base, through `forAirline`) that carries a `load` adds one card « Charge » on the Flight step
  with one field — « Fret embarqué (kg) » for `freight`, « Passagers » for `passengers` — an integer 0–999 999 or nothing; the record
  carries `load: { category, freightKg | passengers }`. An unknown category, or one without load, is ignored: nothing asked, nothing
  invented. **The load belongs to the flight's category, not to the draft** (9 Nov): taking a flight of another category, of none or
  of an unknown one removes the draft's load; the same category keeps the values typed (G7).
- **Number** at the first save (V2 `crId`): with a mission identifier, `CR<mission>-<next attempt>` (`CRM-016-2`);
  without, the next free number of the family's letter, `CR<letter>-<A01…>-0` (`CRM-A03-0`). Numbers already taken are
  read from the paths of `cr/reports/` and from the `missionId` entries of `cr/missions.yaml` (V2 reports).
- **Statistics** computed (V2 `computeStatistics`: block, flight, transit, on-station minutes, fuel used, counts),
  `metadata.reportedBy` = my trigram.
- **One record per report**: `cr/reports/<year of metadata.date>/<metadata.missionId>.json`, written whole with a new
  `updated_at`; a later save of the same report rewrites the same path (its year does not move if the date changes).
- After the first save the screen is in editing mode; "New report" starts a fresh one.
- **Another pilot's report** (its `by` is not my trigram; it opens only by a hand-over, « Mes derniers CR » lists mine): it is read and
  printed, never saved over — both « Save » buttons are off, the reason below and tied to them (« Report by XYZ: only its author
  changes it. »), and `save` writes nothing even on a forced click. **The trigram is a guard against a mistake, not a protection**:
  anyone sets their own trigram on their device; the repository's access rules are the protection.
- **A saved report is held open** (`frame/lib/held_doc.js`, the frame's rule « A screen that stays open on a document »,
  frame/INTEGRATION.md): from its opening (a line of « Mes derniers CR », a hand-over, a restored draft of a saved report, or its
  first save) the form holds the version it read. Changed elsewhere (a synchronisation, another tab) with nothing typed, the form is
  read again and the frame's note says so; with typing in progress nothing moves, a warning note offers « Reload »; « Save » writes
  only on the version held — changed since, the frame's question (« Save my version » / « Cancel », « Cancel » put forward); « Save
  my version » replaces and keeps the other version in the conflicts. The words are the tool's, none in the module. Deleted
  elsewhere: « This report no longer exists. », the form keeps what it shows without a path.
  A draft of a saved report keeps the print of the version its typing started on (`print`, read when the draft is written, never at
  each key); restored on a version that changed since, the warning shows at once and « Save » asks (`since`).
  Restored after its report was deleted elsewhere: « This report no longer exists. » after the draft's note; the typing stays, without a
  path (« Save » makes a new report, said beforehand).
  The draft travels in a backup (an untrusted input): its path is taken only when it is a report's (`crOpenPath`: cr/reports/, ASCII
  segments, a .json name, no « .. »); any other path is dropped and the form is a new report.
- A hand-over (or a line of « Mes derniers CR ») to a report that no longer exists says so in a note (« This report no longer
  exists. »), without guessing why; the form stays as it was.

## 3 ter. Deleting a report (report.8)

- A saved report (one with a path) has, at the foot of its first step, below « Mes derniers CR » and far from « Save », a card
  « This report » with « Delete this report » (the frame's danger button) and the line « The flight stays in My flights ». A new,
  unsaved form has no card. Code: `modules/report/erase.js`.
- The path to delete goes through `crPath` (erase.js; cr/reports/, ASCII segments, a .json name, no « .. ») whatever the caller, and
  the question names the report from the **stored file** that will be deleted (its number, date, route and author), never from the
  form (Sécurisation, 30 Dec: a draft from a backup could otherwise have the question name one mission and delete another file).
- The gesture asks first (the frame's question, `danger`: « Cancel » is the button put forward): the report's number and date; then,
  with a repository (any transport but `local` or `none`) and a copy received or sent (no waiting write, or the revision of a version
  already gone), « It has already been sent: its deletion will leave at the next synchronisation, for everyone. », otherwise « It has
  not left this device yet. »; then « The flight dep → arr stays in My flights, “without report” again. »; then, only when a website
  address is set, « If it was entered on the company website, that entry is not removed. »
- Deleted: the file is removed through the data layer (`ctx.data.remove`, a deletion that waits like any write), the draft goes, the
  form is a new one (the same as « New report »). The flight stays in Mes vols: its report line goes with the file, the flight counts
  again among those without a report. There is no « report deleted » state and no bin.
- Undo: the note of the gesture carries « Undo » (the frame's common mechanism, `at: 'gesture'`); it writes the same file back, at the
  same path, with the same content (its `updated_at` included). Once the note is gone, nothing brings the report back.
- Another pilot's report (its `by` is not my trigram): the button is off, its reason below and tied to it (« Report by XYZ: only its
  author deletes it. »). **The trigram is a guard against a mistake, not a protection**: anyone sets their own trigram on their
  device; the repository's access rules are the protection.
- **On a device that reaches the repository without a launcher** (GitHub, GitLab transports): the button is off, its reason below
  (« This report is deleted from the workstation where the launcher runs. »), only when the V2 registry `cr/missions.yaml` already
  holds this report's number: a launcher made that copy (tools/report_bridge.py) and only a launcher's batch removes it with the file.
  Without that entry the deletion is offered, as on a device with no repository (the ergonomist, 30 Dec: a pilot with only a phone and
  a repository has no workstation; « from the workstation » would send them nowhere). A forced click does nothing either. **Limit,
  not coded**: a registry the device has not read again yet (a copy made after its last synchronisation) leaves an orphan entry in
  the registry; « This report no longer exists. » covers a hand-over to it.

## 3 bis. Recording the flight on the airline website

- The address is the airline setting's (`ctx.airline.site` + `pages.recordFlight`, or a full address in
  `pages.recordFlight`); never in the code.
- "Save and record on the website" opens, **inside the click** (a tab opened later is blocked), the website's form page
  with the flight in the fragment (`#defa=` + base64url of the JSON, never sent to the server), then saves the report.
- Fields (V2 rule): registration without dash, type, callsign series, flight-plan callsign, number, end date-time
  (report date + on-block, else landing, else shutdown; next day when it precedes the start), block time (else flight
  time) HH:MM, mission (family, sub-type, operation), departure and arrival ICAO.
- The "→ Vol" bookmark (V2's, unchanged) runs on the website: aircraft list → the aircraft's page → "Add a flight" →
  fills the form by field name, compares read-only fields, never submits. The suite never posts to the website and
  never handles the pilot's login.
- `frame/lib/website.js` (shared pure code, owned by the website module) holds all of it.

## 4. The record (schema `sog-report/1`)

The record is the V2 registry entry (`shared/mission_core/model.js`, `emptyMission`, `schemaVersion: 2`) with three
keys added. **To the V2 YAML entry**: drop `schema`, `updated_at`, `by`; every other key is copied as is into the
`missions[]` list of `cr/missions.yaml` (identity key `family|metadata.missionId|metadata.date`).

| Key | Type | Meaning | V2 YAML entry |
|---|---|---|---|
| `schema` | `'sog-report/1'` | record format | dropped |
| `updated_at` | ISO date | last save, decides a conflict (merge `record`) | dropped |
| `by` | trigram | who saved last | dropped (`metadata.reportedBy` carries it) |
| `schemaVersion` | 2 | V2 model version | same |
| `family`, `series`, `subtype` | text | family id (HEMS…), series value, sub-type | same |
| `metadata` | object | `missionId` (CR number), `missionNumber` (mission flown, optional), `formerMissionId`, `serial`, `date` (YYYY-MM-DD), `timeLocal`, `timeUtc`, `classification`, `context` (EXERCISE / REAL), `operationName`, `orderRef`, `reportedBy` | same |
| `organisation` | object | `organisation`, `unit`, `detachment`, `requestingAuthority`, `controllingAuthority` | same |
| `aircraft[]` | list | `category`, `type`, `variant`, `registration`, `tacticalNumber`, `callsign`, `callsignPrefix`, `callsignNumber`, `callsignFpl`, `operatorCode`, `landingAd`, `baseDeparture`, `baseReturn`, `massTakeoff`, `massLanding`, `enduranceMinutes`, `configuration`, `equipment[]` | same |
| `crew[]` | list | `role` (PIC, COPILOT, DOCTOR…), `name`, `aircraft` (number), `notes` | same |
| `tasking` | object | `objective`, `instructions`, `priority` | same |
| `environment` | object | `metar`, `taf`, `wind`, `temperature`, `qnh`, `visibility`, `ceiling`, `precipitation`, `turbulence`, `icing`, `seaState`, `illumination`, `sunrise`, `sunset`, `dayNight` | same |
| `navigation` | object | `dep`, `arr`, `altn`, `route`, `waypoints`, `coordinates`, `altitude`, `minAltitude`, `speed`, `distanceNm`, `area`, `radiusNm`, `corridor`, `orbit` | same |
| `capabilities[]` | list | capability codes | same |
| `timeline` | object | `briefing`, `engineStart`, `offBlock`, `takeoff`, `zoneEntry`, `missionStart`, `missionEnd`, `zoneExit`, `landing`, `onBlock`, `shutdown` (HH:MM); `hardLanding: true` and `hardLandingNote` (200 characters) only when the box « Atterrissage dur » under the times is checked (SOG-0989: read by Maintenance, aircraft SPEC § 3 bis; never a field to fill) | same |
| `fuel` | object | `unit` (kg, lb, L, USG), `start`, `taxi`, `takeoff`, `onTaskArrival`, `onStation`, `taskDeparture`, `landing`, `block`, `reserve`, `diversion` | same |
| `legs[]`, `events[]` | list | legs (from, to, times, pax, cargo) and events (time, type, position…) | same |
| `missionData.<family>` | object | the family's data; HEMS: `service`, `outcome`, `resources`, `incidentType`, `patientProfile`, `medicalization`, `patients`, `sceneLocation`, `coordinates`, `conditions`, `weatherRemarks`, `densityAltitude`, `medicalNotes`, `alert`, `patientContact`, `destinationArrival`, `destinations[]` { `name`, `arrival`, `departure`, `note` } | same |
| `results` | object | `outcome` (SUCCESS, PARTIAL_SUCCESS, ABORTED, CANCELLED, DIVERTED…), `detail`, `interruptionReason`, `incidents`, `anomalies`, `causes[]` | same |
| `remarks` | object | `observations`, `lessonsLearned` | same |
| `network` | object | `onlineNetwork`, `ivaoId`, `vatsimId`, `trackerUrl` | same |
| `statistics` | object | computed at save, values that exist only | same |

## 5. Families

A family is an ES module (`families/<id>.js`, default export) copied from V2 `shared/mission_core/families/`: `id`,
`defaultCategory`, `hide`, `title`, `series` [{ value, label }], `crewRoles`, `events`, `blocks` [{ id, title,
fields | collection }] with fields { path, label [fr, en, de, es], type (text, number, time, date, select, textarea),
options, blank, full }. Statistics, summary sentences and old-format converters stay with V2 (reporting, CPCO).
Carried: all sixteen — AAR, AIRBORNE, AIRLIFT, COMBAT, COMMAND, FIRE, FI, HADR, HEMS, ISR, LE, MARITIME, SAR, SOF,
SPECIAL, SURVEY (DEMO, a V2 demonstration family, is not carried). Their `flags`, `ownOrder`, `when` conditions and
`crewRoles` are honoured; `sensitive` fields (public version) and `idPrefix` belong to V2 and CPCO.

## 6. Prefill

Every source fills **empty fields only**; the sources of the filled fields are named in one muted line under the card's title
(§ 2 bis); when the source
gave another value for fields already filled, a button offers "Replace the n fields already filled" (V2's rule).
Times are written in UTC, the report marked `timeline.tz = "Z"` (since 23 Oct 2026; before, the device's time
zone, and V2 used the aerodrome's): INTEGRATION § 3 bis; helicopter
thresholds for the track when the aircraft (or the family's default category) is rotary.

- **Current flight** of fuel and maps (§ 2).
- **Last flight proposed at mount**: when the device is online and the identity has an IVAO VID (else a VATSIM CID),
  the flights of the last 7 days are read once (kept two minutes on the device, `cache/report/last_flights.json`) and
  the most recent is proposed in a card with **Use**: the report is then one tap from filled.
- **My last IVAO / VATSIM flight** (other sources): the same list; one flight is taken at once, several are listed to
  choose. IVAO: `/v2/tracker/sessions` (pilot connections of the VID, 7 days, five pages at most), consecutive sessions
  of the same flight cut by disconnections grouped (same callsign, reconnected within 30 min, not ended "On Blocks",
  resumed where it stopped at 600 kt at most), then the chosen flight's sessions, last flight-plan revision and tracks
  put end to end. VATSIM: `/v2/members/<cid>/history` and `/flightplans` (plan of the connection, else filed for the
  callsign between 12 h before and the end), no track. Both give an ICAO "(FPL-…)" text read like a pasted plan.
  Engine start ≈ connection when the track starts on the ground, take-off and landing from the track, shutdown ≈
  disconnection when it ends on the ground, distance and maximum altitude from the track.
- **SimBrief flight plan**: the last OFP of the identity's SimBrief id: aircraft, registration, equipment, route,
  waypoints, level, speed, distance, METAR / TAF, masses, fuel.
- **Paste**: an ICAO flight plan, an IVAO tracker "details" page, a StatSim flight page, the IVAO connection list, a
  METAR (V2 `text_import.js`).
- **Hand-over from another module**: `pilot/handoff.json` `{ to: 'report', from, source, at, values: { path: value } }`
  is read at every mount and removed: `open: '<record path>'` reopens that report; `fresh: true` (with `family`) starts
  a new report in that family, the hand-over's date replacing today's; then the values fill the empty fields like a
  source.
- Network refusals: offline → "nothing was requested"; IVAO without key or VATSIM without relay (no launcher) → said,
  and the paste box opens (the flight page can be pasted instead).

## 7. Invariants

1. Nothing blocks a save; checks are warnings.
2. A record is the V2 entry plus `schema`, `updated_at`, `by`: the bridge never has to translate a field.
3. The module writes only `cr/reports/` and its device cache; it never writes `cr/missions.yaml`.
4. Network only through `ctx.net`; no token, no key, no native dialog, no global style sheet.
- **Theme and sub-theme** (SOG-0202 T2, V3 spec § 10.48): the family is the theme, the series its sub-theme. The 17th family
  COMMERCIAL (`families/commercial.js`: no block of its own, its series from `mission_themes.js`, letter E, sigle CAT). The family list
  offers the families of the airline's themes (`themes.json`, else its kind; the report's own kept). « Utiliser » takes the flight's
  `theme` / `series` (or its old `missionCategory` migrated); the report can change them — it has the last word — and the load card
  follows its series (`loadOf`: CARGO → freight, PASSENGERS / VIP → passengers), else the old category's load. G13; G7 (the load is the
  series', a flight without theme keeps the report's family and series), G8 (COMMERCIAL said CAT), G10 (COMMERCIAL offered) adapted.
- **An added family is a family of the report** (11 Nov 2026, lot of the refactoring day; SOG-0202): a family the airline added in
  Settings (`themes.json` `added.themes`, filtered by `MT.cleanThemes`, never the id of a family of the table) is offered with the
  airline's families, said « SIGLE · Nom » from its labels, with its added series; the common form only — no block, no load card of its
  own; its report number takes the letter X (a family without a letter, the V2 rule). G15.
