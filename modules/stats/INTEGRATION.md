# stats — integration

How the other modules use the stats computations and what they must never do with them. The rules are in
[SPEC.md](SPEC.md); the decisions in [DECISIONS.md](DECISIONS.md).

## 1. Files

| File | Role |
|---|---|
| `modules/stats/phases.js` | ES module, pure: `parseWindows(text)`, `eligible(row)`, `levelCurves(rows, options)`, `compare(curves, sheet, options)` — no DOM, no storage, no network |
| `modules/stats/journals.js` | ES module: `journalText(file)`, `outputJob(launcher, args)`, `outputFiles(status)` — the reading of the journals, shared by the screens |
| `modules/stats/fuel_text.js` | ES module, pure: `fuelText(kg, unknownMin, lang)` → `{ kg, gap }` — the ONE written form of a measured fuel (« au moins … » when a part is unknown, SOG-0896); every screen that says a measured fuel calls it |
| `modules/stats/landings.js` | ES module, pure: `parseLandings(text)`, `touchesOf(rows, flight)`, `exerciseOf(touches)`, `slopeDeg(fpm, gsKt)`, `typeMedian`, `compareRate`, `mostFlown`, `trendOf`, `flareCode` — the touches of a landing file, closed fields only (SOG-0894 L1, SPEC § 1 bis) |
| `modules/stats/tracks.js` | ES module, pure: `tracksOf(rows)`, `filesFor(files, since)`, `periodStart`, `aircraftOf`, `selectTracks`, `bandOf`, `coupeOf`, `keepTrack`, `readKept`, `keptTracks`, `mergeTracks`, `TRACK_LIMITS` — the tracks of the measured flights (SOG-0993, SPEC § 1 ter) |
| `modules/stats/test/phases.html` | the bench of case F98 (an invented journal, never a user's file) |

No `module.js`, no screen, no mount by the frame: the module is a library for the screens that show measured data.

## 2. Contract

- **Input is untrusted**: `parseWindows` reads a text (a CSV of the Fuel Phase Monitor, schema 0.4, through `frame/lib/csv.js`) bounded to 64 MB,
  500 000 rows and 200 columns; a text that is not such a journal is refused with an error (an English message); the
  caller names the file and that message in a notification (« FuelPhaseMonitor_x.csv : not a Fuel Phase Monitor journal »)
  and goes on with the other files.
- **Nothing travels**: the caller chooses the files (a file picker, or the launcher's reading of the simulator's Output
  folder in step 2) and keeps nothing; the raw samples are never published, never written in `data/`, never in git
  (§ 10.37 A). Only the aggregates the user accepts reach a sheet, through the ordinary review of Maintenance › Appareils.
- **The sheet is the single source** (§ 10.35, SOG-0023): `compare` reads the sheet's `rpmFuelCurve` rows of the same
  `altFt` and proposes; it writes nothing.
- **Units**: flows in kg/h and speeds in kt inside the module; the screen converts with `frame/lib/fuel_units.js` to the
  sheet's unit (SOG-0032).

## 3. Readers today

- `modules/aircraft/sheets.js`, « Proposer depuis les mesures » (SOG-0052 step 1, case M27): reads the chosen CSV files,
  calls `parseWindows` → `eligible` → `levelCurves` → `compare`, shows one row to tick per point and adds the ticked rows
  to the sheet's draft; nothing is saved before « Enregistrer » then « Appliquer ». Since 9 Nov (SOG-0052 step 2, M29) the same
  screen reads the journals of the workstation's Output folder through the launcher's job `stats/output` (`read` → `_text`), the
  same functions.

- `modules/report/module.js`, « Mesures » (§ 10.37 A step 3, G6): the journals chosen or the three newest of the Output folder,
  `parseWindows` → `flights`; the flights whose registration (without dash) and UTC times overlap the report (its date and times
  are UTC, `timeline.tz = "Z"`) are proposed; « Garder ce vol » puts the aggregate in the record (`measured`), saved with it. The
  list of the flights read, the kept aggregate and the record's sheet say the fuel through `fuelText` (SOG-0896, G25).

## 4. To come

- The per-flight aggregates of § 10.37 A (Statistiques module in Maintenance) and the report's « Mesures » step
  are the next readers.
