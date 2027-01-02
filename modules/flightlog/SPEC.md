# flightlog — specification (regeneration prompt)

This document describes the V3 flightlog module ("My flights") completely enough to rebuild it without seeing its
code. Reference implementation: `modules/flightlog/module.js` (the screen) and `modules/flightlog/model.js` (pure);
shared pure code from `frame/lib/` (`last_flight.js`, owned by report; `js-yaml.min.js`). How the frame mounts it:
[INTEGRATION.md](INTEGRATION.md). Choices and dates: [DECISIONS.md](DECISIONS.md). What V2 did: [READING.md](READING.md).

**As a prompt**: ask for ES modules for the frame's loader (`meta`, `mount(el, ctx)`, `unmount()`), no import from
another module; section 6 (invariants) always wins.

## 1. Purpose

The pilot's past flights, one line per flight, most recent first, from every source without duplicates, with
totals, filters, a CSV export, and the way to write (or open) the report of a flight.

## 2. Flights and sources

A flight: `{ source ('cr' | 'log' | 'net'), date (YYYY-MM-DD), time (HH:MM), callsign, type, reg, dep, arr, block
(minutes), mission, family, crId, path (V3 report record), network, notes }`.

- **My reports**: every `cr/reports/**.json` record (report module, schema `sog-report/1`) and every entry of the V2
  registry `cr/missions.yaml` (text read with js-yaml) until the launcher's bridge has replayed everything; mine =
  author (`by`, else `metadata.reportedBy`) equal to my trigram, or no author noted. Row (V2 rule): first aircraft;
  callsign full, else series + number; departure = navigation, else departure base; arrival = actual landing
  aerodrome, else navigation, else return base; block = statistics (block, else flight), else the times; mission =
  family · sub-type · operation.
- **Airline website log**: `pilot/<trigram>/site_log.json`, written by the website module (§ 3), read only here.
- **Network**: the IVAO and VATSIM sessions of the last 7 days of the identity's VID / CID (`frame/lib/last_flight.js`
  through `ctx.net`), kept two minutes on the device, never written as flights. Date and time in the device's zone,
  block = connection to disconnection, no type or registration.
- **Key**: `date | callsign | registration`, letters and digits only. **Merge**: one row per key, the report wins over
  the log, the log over the network; a network flight is also covered by a better row of the same date and callsign
  (it has no registration). A kept row without a block time takes the covered row's.
- **Family** proposed for a flight without a report (V2 `familyOf`): rules on the mission text (fire, rescue, medical,
  airdrop…), then callsign and type (PELIC → FIRE, SAMU → HEMS, K35R → AAR…), else SPECIAL.

## 3. Website log schema (`pilot/<trigram>/site_log.json`, record)

`{ "schema": 1, "updated_at": ISO date, "by": "website", "entries": [ { "date": "YYYY-MM-DD", "time": "HH:MM",
"durationMin": number | null, "trigram": "ABC", "callsign": "PELICAN 41", "registration": "F-ZBMG", "type": "CL2T",
"variant": "", "dep": "LFMY", "arr": "LFMY", "mission": "FEU" } ] }` — one entry per line of the site's flight log
for this pilot (V2 `defa_log.js` record fields). The website module writes it whole; flightlog never writes it.

## 4. Screen

- **Three tiles**: flights, block hours, flights without a report (`F.totals`).
- **Activité** (the ergonomist, 30 Dec 2026; SOG-1023, the mock-up validated on 1 Jan 2027 with six changes): one calculation,
  `activityOf` of `stats/activity.js` (BUGS; stats SPEC § 1 quater) on the list of the period and the search, with the touches of the
  landing files read for the visit (`windowOf` of `debrief.js`, `F.keyOf`). Hidden under two flights. Folded: the aircraft most flown,
  « 3 exercices : 12 touchers » (a touch is never the full stop), this month and last month on 1 year and All. Opened: « Heures par mois »
  on 1 year and All (a sentence first — the month most flown, the month under way, « Les douze derniers mois. » when older flights are
  left out —, then twelve bars at most up to this month, empty months kept at zero, this month hatched; beyond six bars no value above
  them and the month in one letter: K3800); then by month (by year beyond 12 months of flights), by aircraft and by type — « Par type »
  replaces the old types line (K2850, K3799) —, under a heading (vols, heures, touchers), a zero silent (K3798); a line limits the list of
  flights (K3467). « Exercices » (a sentence, a line per exercise with a chevron, opening the debriefing of its flight: K3801) and the
  column « touchers » only when an exercise is found; an unreadable landing file or flights without a UTC time: ONE line (K3802).
- **État des aéronefs** (SOG-0988): the view of `aircraft/fleet_state_view.js` (aircraft SPEC § 3 ter), folded under « Activité » with its
  sentence (« 4 aéronefs sur 2 terrains »), drawn after the list of flights from the same reading of `cr/` (`reports.js`: every author; the list
  keeps mine). Reads `airline/` (the fleet, its defaults, the sheets). No block when the fleet has no aircraft.
  Its map carries the tracks of the measured flights (SOG-0993, `tracks_view.js`, My flights only): `createTracks` once per visit, its
  `overlay` given to the map, `attach` after each drawing (the selector before the map; the sentence, the list and the profile after it).

  The view also has a tilted mode (« 3D » / « 2D »): its own canvas over the map (curtains from the ground, a fixed view, a whole
  magnification of the heights, a north needle), the same with or without the tiles, taking no gesture; the geometry is
  `tiltView` of `stats/tracks.js`.
- **Filters** in one row: period (7 days, 31 days, 1 year — default —, all), search (callsign, type, registration,
  aerodromes, mission, report number; it acts on Enter, on its ✕ or when the field is left, never on a key: K3719), "Without report";
  kept on the device (`cache/flightlog/view.json`).
- **List**: one line per flight — on a phone the date in words (« 12 juin », `FrameDayText.long`, the year beyond six months — as on a wide screen; the ergonomist, 30 Dec 2026: the short « 12/06 » is ambiguous in English, the long form in no language; the CSV export keeps ISO), callsign · route, block, with a dot when there is no report;
  on a wide screen (980 px) date, callsign, aircraft, route, block, report or mission; **the departure in UTC** on its own line under the date
  (« 09:30Z », the day above being the UTC day of `whenZ`) when the row knows it in UTC (a report with UTC times or the UTC time of its
  plan, a network session), nothing otherwise (a report without times; a website-log line, whose zone is not known; K2851): the
  callsign keeps its width; **the airline of a report** (SOG-0181, G9),
  « SO Group · Escadrille SO » as the report recorded it, in small type on its line, only when more than one airline exists (besides
  « personnel ») or my reports carry more than one. A tap unfolds the details:
  source (report, website log, IVAO / VATSIM network, "in progress"), date and time, aircraft, mission, notes, report
  number, its **cost** (SOG-0990; the user, 30 Dec 2026: « le coût est sur les appareils, et dans mes vols également »; the
  ergonomist's direction, K3499) — for a report's flight that an aircraft of the current fleet counts (the rule of its hours: the
  airline of the report, after its acquisition; never a perso flight, nor one of another airline): `fleet_state_read.js`
  `flightCostOf` → `fleet_costs.js` `oneFlightCost`, the same computation as the sheet of Flotte, hours × hourly cost + fuel used ×
  price, WITHOUT maintenance (an event belongs to the aircraft and a period); « 1 670 EUR », its parts muted under it, « au moins »
  and one short cause per missing part (« Prix du carburant non réglé. », « Aucun carburant noté dans le compte rendu. »), NO link
  (the way to the settings lives on the sheet of Flotte); no pair at all without any amount (neither hourly cost nor fuel price
  set) — then **Write the report** (no report) or **Open the report** (a V3 report; a V2 registry report says to open
  it in the full suite).
- **More** (folded): **Export (CSV)** of the filtered list (V2 columns date, callsign, aircraft, route, block, mission,
  report; `;`, quoted, BOM, CRLF), **Read IVAO / VATSIM again** (refusals said: offline, launcher needed).
- The list is redrawn when a report is saved or received (`cr/`) and when the website log changes.
- **Published for the frame** (`cache/flightlog/status.json`, INTEGRATION § 5, since 28 Oct 2026): one ready status line
  per flight without a report (same rule as the "Without report" filter), newest first, five at most, last 30 days: its
  text ×4 with the time in UTC, the address of the report and the `handoff` the "Write the report" action would hand to
  report (same function); rewritten only when the lines change. The former `pending.json` is no longer written.

## 4 bis. The debriefing of a flight (SOG-0894 L2)

- **Entry**: « Débriefing du vol » in the unfolded detail of a flight, drawn only when the flight has measures — a touch found in the
  landing files, or the fuel its report kept (`measured`, « Garder ce vol » of report). Never drawn without (no empty screen).
- **The measured of a report** (`model.js` `measuredOf`): also its `flightId` and its kept track (SOG-0994, `keptTrackOf`, a CLOSED
  reader: lengths checked before any loop — 49 pieces, 100 points —, three values per point, finite numbers, lat ±90, lon ±180, an
  integer altitude from −2000 to 100000 or null; one wrong value: no track at all, never a track cut). A report without a track reads
  as before. K3532.
- **Address**: `#flightlog?debrief=<key>` (the key of the row: date, callsign, registration) opens it directly; consumed. The links
  of the report and of mission tracking (SOG-0921) use it.
- **The screen** (`debrief.js`, mock-up v6 validated by the user on 11 Dec 2026): « ← Mes vols » (back to the list); the flight
  (callsign · route, date · window in UTC, type and registration); one sentence (an exercise: « 4 touchers puis un complet : de 320
  à 150 ft/min. », a single touch: « Toucher à 180 ft/min. », then the comparison to the median of the type BEFORE the flight when
  4 touches at least: « Votre médiane sur C172 : 240 ft/min (23 touchers). »); the block « Exercice : N touchers et un complet »
  (a curve of the rates, one row per touch — time, ft/min, G, ground speed, the slope as a proposal — the last one « complet », a
  row unfolds its detail: float, flare in words, nose rotation, score, ◇ for what the source says estimated) or « Atterrissage »; the
  block « Carburant » (« Brûlé » in the one form of `modules/stats/fuel_text.js`, the gap in the same cell; « Croisière » rpm ·
  altitude · flow); « Touchers et carburant retrouvés par l’heure et l’aéronef. »; the link to the report. A missing half says it
  (« Atterrissage non retrouvé pour ce vol : … », « Carburant mesuré non retrouvé : … »).
- **The verdict** (SOG-0894 landing.1, the ergonomist's « bon » of 11 Dec): one line in bold ABOVE the sentence of figures, frank but
  sober (no humour, no reproach): the class of the touch judged — the full stop of an exercise (« Complet : atterrissage doux. »), the
  touch alone otherwise (« Atterrissage dur. ») — then the flare in the V2 words when the source measured it (« Bon arrondi, mais
  tardif. », « , agressif » when the source says it). The five classes, by the rate in ft/min (absolute value): up to 125 « atterrissage
  très doux », up to 250 « atterrissage doux », up to 350 « atterrissage acceptable », up to 600 « atterrissage dur », above
  « atterrissage très dur ». No verdict without a touch found (the card « Atterrissage non retrouvé » alone), for a suspect touch or an
  unknown rate; nothing about the runway (the landing files do not give the point of touchdown).
- **The window of the flight**: the times of the measured fuel when the report has them, else the UTC time of the row and its block
  (3 h without a block); the touches of the same type from 5 min before to 15 min after (`touchesOf`).
- **Landing files** (Q-0376, the user: « les deux »): the five most recent `.csv` of the workstation's folder, read by the launcher
  (job `stats/landings` of AeroDB: `status`, then `read` of each), and a file chosen by hand in « Plus » (« Fichier
  d’atterrissages… »); both read by `parseLandings` (bounded, an untrusted input), kept for the visit only, never written nor sent.
- **Guards**: the debriefing writes nothing (not in the report, not elsewhere); the measured never replaces the declared — it is said
  beside it, never carried into the report's fields.
- **The sheet's flow**: « Croisière … 19,7 kg/h (fiche : 19,5 kg/h) », the cruise flow of the aircraft's sheet through the frame's
  registry (`ctx.aerodb.aircraft()`: `resolve(registration)` → `sheetId`, `sheets.get`), a sheet in kg or lb only (L and USG need a
  density this screen does not have: nothing said).
- **The welcome card** of the frame (« Première fois ? … ») belongs to the list: the debriefing removes the one placed right after the
  module (`moduleHelp`, `el.after`), already marked seen.
- **Phases et carburant** (SOG-0869, the ergonomist, 30 Dec 2026, case K3550): a section of the debriefing, under its fuel line, from the
  report's kept measures alone (`measured.phases`, read by the closed reader `phasesOf` of model.js: the seven keys `PHASE_KEYS` only,
  bounded numbers, a phase of 0 min is none): the band of the phases (short word and time; not buttons), its sentence « Phases : celles du
  fichier de mesures. », the table Phase · Durée · Carburant (folded under « Détail par phase » below 980 px beyond four lines; not
  stretched on a wide screen), « au moins » on a phase with minutes without a flow (the cause said once, by « Brûlé »), « Autres phases »
  when the total keeps fuel outside the seven (the table makes the total), then LAST « Altitude le long du trajet », the profile of the
  kept track drawn by `drawTrackProfile` of tracks_view.js (the tracks' drawing; label and canvas gone together when it cannot draw). No
  phases kept (a report kept before this lot): no section. Not drawn here: the flow over time, the « Fiche » column.
- **Mission tracking**: DONE (SOG-0921,
  Création, a909b30519, case N406; modules/missions/follow.js, its owner's): the line of a report that keeps a measured flight leads to
  its « Débriefing du vol », the same words and address, for the flights Mes vols shows me. The line at the end of a saved report is DONE (29 Dec 2026, case
  K3335): « Débriefing du vol » under the kept aggregate of a saved report, the address `#flightlog?debrief=<key>`, its key made by `fromReport` and `keyOf` of
  model.js.

## 5. Hand-over to report

`pilot/handoff.json` (cache policy), then the address `#report`:
- write: `{ to: 'report', from: 'flightlog', source: 'My flights', at, fresh: true, family, values: { 'metadata.date',
  'aircraft.0.callsign', 'aircraft.0.type', 'aircraft.0.registration', 'navigation.dep', 'navigation.arr',
  'metadata.operationName' (log mission) } }` — report starts a new report in that family, the flight's date replacing
  today's, and fills the empty fields;
- open: `{ to: 'report', from: 'flightlog', at, open: '<cr/reports/… path>' }` — report reopens that report.

## 6. Invariants

1. Flightlog writes only its device cache and the hand-over record; it never writes reports, the log or flights.
2. A flight appears once, from its best source.
3. Network only through `ctx.net`; no module imports another module (shared code in `frame/lib/`).
