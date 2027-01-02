# V3 stats — measured flight data (specification)

Pure computations on the measurements of the simulator, for the statistics of V3_SPECIFICATION § 10.37 A and the curves of
§ 10.37 C (« Proposer depuis les mesures », SOG-0052). No screen, no storage, no network: the modules that show them (Maintenance
› Appareils first) choose the files, read them and write nothing without the user.

## 1. Level windows (`phases.js`, SOG-0052 step 1)

- **Input**: the CSV journals of the Fuel Phase Monitor (`FuelPhaseMonitor*.csv`, one 15 s window per row, schema 0.4: phase,
  duration, total and per-engine fuel flow, coverage, pressure altitude, IAS, TAS, vertical speed, engine rpm, quality flags), read
  as untrusted input (64 MB, 500 000 rows, 200 columns at most), read by the common CSV reader of the frame (`frame/lib/csv.js`, SOG-0521 (2)): separator detected, BOM, quotes, bounds; `parseWindows` only adds the schema of the journal. The phase is the one the simulator module wrote, never guessed.
  Ported from the FuelDashboard (`FuelDashboard/index.html`: `parseCSV`, `eligible`, the weighted median); the dashboard's merging
  of neighbouring rpm groups is not ported (step 2, with the screen).
  The dashboard's CSV export of the selected windows is **not carried over**, by the user's decision (9 Dec 2026, Q-0355;
  DECISIONS).
- **Eligible window**: CRUISE, schema 0.4, flow covered at 99.9 %, every engine's flow known, pressure altitude known, IAS ≥ 40 kt,
  |vertical speed| ≤ 100 ft/min, no quality flag.
- **Points** (`levelCurves`): eligible windows grouped by the nearest level of the **ladder of significant levels** (SOG-0075, `LADDER`:
  1000 to 5000 ft by 1000, then FL100, 150, 200, 250, 300, 350, 400, 450; « FL181 » is no level a pilot keeps) and rpm (rounded to 50);
  a ladder level without windows between two measured ones at the same rpm gets its flow and TAS interpolated linearly in pressure
  (standard atmosphere), `extrapolated: true`, proposed greyed and never ticked in advance; within an
  altitude, a small neighbouring rpm group (≤ 150 rpm, three times fewer windows) joins the well-supported one and at most ten groups
  stay (`consolidateGroups`, the dashboard's `consolidateRegimeGroups` as it is: the label stays the rpm most seen); every value is
  then computed again on the original windows: the flow is the duration-weighted median, the TAS the weighted mean; a group under
  60 s is left out, never interpolated.
- **Climb and descent** (`phaseSummary`, SOG-0052 suite, SOG-0061): the eligible CLIMB (vario ≥ 400 ft/min) or DESCENT (≤ −400)
  windows give the rpm and the flow (weighted medians), the IAS, TAS and rate (weighted means) and the throttle when the journal has
  `mean_throttle_pct`; nothing under 300 s or 20 windows (the dashboard's « mesures insuffisantes »).
- **Comparison** (`compare`): each point against the sheet's curve of the same altitude only (the rows of `rpmFuelCurve` sharing
  `altFt`, § 10.37 C), interpolated on the rpm when two rows frame it; nothing to compare at an altitude the sheet lacks (the point is
  then a new row to propose). Deviation in %.
- Bench `modules/stats/test/phases.html` on an invented journal (F98); never a file of the user in the repository.

- **Per flight** (`flights`, § 10.37 A step 3): one aggregate per `flight_id`: registration, type, first and last UTC times of its
  windows, total fuel (sum of the KNOWN `fuel_kg`; null when none is known), time (sum of the durations), per phase the time and the
  fuel (null when none is known, never 0), the cruise's rpm, pressure altitude and flow (weighted medians of its eligible windows), the
  first and last positions; bounded (200 flights, texts cut, positions checked); newest first (F98).
- **Fuel measured in part** (SOG-0896, the ergonomist, 10 Dec 2026): `fuelUnknownMin` per flight and `unknownMin` per phase = the
  duration of the windows whose `fuel_kg` is not known, in minutes rounded up (0: all known). A total with a part unknown is a
  MINIMUM, and every screen says it through ONE function, `fuel_text.js` `fuelText(kg, unknownMin, lang)` → `{ kg, gap }`:
  « au moins 34,5 kg », then « mesures de carburant incomplètes : 3 min sans débit connu »; nothing known: « — » (four languages;
  the number in the language's form; bounded inputs, the record of a report is untrusted). G25.
- **Reading the journals** (`journals.js`): a chosen file (`.csv`, `.csv.gz` decompressed in the page, 64 MB at most, once decompressed too: the common `readTextFile`) and the
  launcher's job `stats/output` (`status`, `read`), shared by Maintenance › Appareils and the report; nothing kept.

## 1 bis. Landings (`landings.js`, SOG-0894 L1)

- **Input**: a landing file of the landing-score plugin, the format the V2 landing dashboard read (`apps/landing`): the RICH format
  (named header: `Timestamp`, `Aircraft`, `Score`, `TouchdownFPM`, `PeakG`, `FloatSeconds`, `NoseRateDegSec`, `Flare`, `PitchDeg`,
  `BankDeg`, `GroundspeedKts`, `EstimatedFields`) or the LEGACY journal of Landing Rate for Lua v1.83 (columns by position). The text
  arrives already read (`frame/lib/csv.js`); where the files come from is Q-0376 (a file chosen by hand, or a folder of the computer).
  Untrusted input: the common reader's bounds, 20 000 touches kept at most, every number bounded, NO free field returned — the flare's
  appreciation becomes a closed code (`veryGood`, `good`, `goodEarly`, `goodLate`, `average`, `poor`, `poorEarly`, `poorLate`, or
  nothing; `aggressive` apart), the type a 2-to-4-sign ICAO code (a row without a type of that form, or without a time, is left out).
- **A touch**: the time (`Timestamp` has no time zone: read as the computer's time, as the V2 did), the rate at the touch in ft/min
  (POSITIVE), the G peak, the float, the nose rotation, the ground speed MEASURED by the source (an estimated one is null: never shown
  as measured), the score; `estimated` = the fields the SOURCE says estimated; `suspect` = outside the V2's plausibility rules
  (|FPM| > 5000 or missing, a measured G outside 0.1–12, a ground speed outside 25–250 kt, |pitch| > 40°, |bank| > 45°): a suspect
  touch enters no calculation.
- **The user's words** (10 Dec 2026): each landing is a « toucher »; the last of a flight is the « complet »; together they make an
  « exercice », shown with its progression.
- **A flight's touches** (`touchesOf`): same type, time between the flight's start − 5 min and its end + 15 min; `exerciseOf`: one touch
  is a landing, several an exercise whose last touch is the complet, `rates` its progression.
- **The slope at the touch** (`slopeDeg`, the ergonomist's PROPOSAL, 10 Dec): atan(rate ÷ ground speed), only with a measured ground
  speed.
- **A pilot against their own touches**: `typeMedian` (the median rate of a type's touches, measured rates only, before a time; nothing under
  4 touches), `compareRate` (softer, close at ±10 %, firmer), `mostFlown` (the type touched most on a period), `trendOf` (the medians
  of the first and of the second half of a type's touches on a period; nothing under 4).
- Case F424 (an invented file; never a file of the user).

## 1 ter. Tracks (`tracks.js`, SOG-0993)

One track per flight that was airborne (at least one window in TAKEOFF, CLIMB, CRUISE, DESCENT or APPROACH), from the positions
of the 15 s windows: the start of the first, then the end of each, with the MSL altitude in feet.

- **Never a line across a hole**: two windows more than 2 NM apart are two pieces (two that follow each other share their
  position). Inside one window a fast aircraft covers more than that: the line holds up to 2 400 kt over its duration (20 s at most). A position out of range, or (0, 0), is left
  out; a missing altitude is taken from the neighbour. The longitude of a flight is continuous (it may pass 180).
- **Bounds, all named** (`TRACK_LIMITS`): 200 flights (the most recent; the others are counted), 500 points per track after a
  simplification of position and altitude (the farthest point first, the highest always kept), 4 000 points per flight given to it (a longer one is sampled once the holes are found), 249 pieces (beyond: the track says it is cut),
  24 journals read at once (only the months of the period asked).
- **Selector**: aircraft (registration as the SIMULATOR wrote it, without dash; it may be empty or not of the fleet), period
  (7 days, 30 days, this year, all), zone = the frame of the map (a line that crosses it, even with no point inside).
- **Vertical profile**: the measured altitude along the distance flown (`coupeOf`, drawn by the profile of the Map).
- The journal is that of ONE pilot on ONE computer: a track is never the fleet's. It carries no quantity of fuel on board.
- **Kept with a mission report** (`measured.track`; not written by any screen yet): `keepTrack` gives a list of pieces
  `[[[lat, lon, altFt], …], …]` — the holes stay holes —, 100 points in all at most (under 3 kB), 4 decimals, the altitude an
  integer or null, no time per point and no file name; the two ends of the flight and its highest point kept. A track that cannot
  be kept whole (more than 49 pieces, or already cut) gives nothing. The closed reader of a report is in flightlog (one wrong
  value: no track); `keptTracks` takes what it gives as it is. `mergeTracks` shows one track per flight: the journal's, finer,
  wins; the registration named by the report wins over the simulator's.
- Cases K3520, K3521, K3522 (invented journals).

## 1 quater. Activity (`activity.js`, SOG-1023)

- **What it is**: ONE pure calculation of the « Activité » block of Mes vols (hours, flights, exercises and touches by period, by
  aircraft, by type and by month); the screen reads it and computes nothing beside it. No screen, no storage, no network, nothing is
  written. Inputs: the flights of Mes vols (`merge`), the touches of `landings.js` when files were read (`rows`, else `null`), the window
  of a flight (`windowOf`, injected: the debriefing's, so that stats does not depend on flightlog), the key of a flight (`keyOf`).
- **Not said is not zero**: a flight without a readable block (absent, negative, a day or more) adds to `unknownMinutes` (a number of
  flights), never 0 h; a flight with no touch found is `unmeasured` (we do not know, it is not « 0 touches »); a flight without a
  time window is `noWhen` (its touches cannot be searched); a flight without a registration, without a type or without a readable day
  is said apart (`noAircraft`, `noType`, `undated`), never filed under a question mark and never in a month.
- **Vocabulary** (the user, 10 Dec 2026): every landing is a « toucher », the last of a flight the « complet », the whole an
  « exercice ». `touches` counts every touch found, `touchGo` only the touch-and-goes (an exercise's touches minus the full stop, 0
  for a single landing) — « 3 exercices : 12 touchers » never counts the full stop. A touch counts ONCE, for the older of the flights
  (day, then start time) whose window claims it.
- **Groups**: `byAircraft` (F-XQ12 and FXQ12 are one aircraft, shown as first written; its most frequent type) and `byType` (every
  type, no ceiling, with its number of aircraft), by flights, then minutes, then code; `byMonth` from the oldest month of the period
  to its last (or to the month of `now`), a month without a flight is a true zero, 240 months at most (`LIMITS.months`, the most
  recent); `exerciseList` (key, day, registration, type, touches, touch-and-goes), the most recent first.
- **Periods** (`periodOf`): `month`, `lastMonth`, `3m`, `12m` (calendar months, the current one included), `year`, `all`; days
  « YYYY-MM-DD », both ends included. A closed period keeps its own days only, a flight without a readable day is then in no total;
  an open period counts it in the total. `fleet` is a list of registrations; a flight without one is in no fleet.
- Cases K3795, K3796, K3797 (invented flights, hostile input, input not written).

## 2. To come

- Step 1, screen: done in Maintenance › Appareils, « Proposer depuis les mesures » (modules/aircraft SPEC § 6, M27). Still to port:
  nothing: the merging and the climb / descent proposals followed on 9 Nov (F98, M31).
- Step 2 (AeroDB): the launcher reads the simulator's Output folder itself. Step 3: flight log, mission reporting, flights per
  period and per fleet (§ 10.37 A).
