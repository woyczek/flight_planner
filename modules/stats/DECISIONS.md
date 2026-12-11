# stats — decisions

One entry per decision, newest last. The rules are in [SPEC.md](SPEC.md).

## 6 November 2026 — the module is born as a library (SOG-0052 step 1, Features SOG)

- **Pure computations only.** `phases.js` has no screen, no storage and no network: the screens that show measured data
  (Maintenance › Appareils first) choose the files and write nothing without the user. Reason: the raw samples must never
  travel (§ 10.37 A) and the sheet must stay the single source (SOG-0023).
- **The phase is never guessed.** The FuelDashboard does not detect phases: the simulator module writes the phase of each
  15 s window in the CSV. The module trusts that column and filters on it (`eligible`); climb and descent proposals are a
  later step.
- **What was ported from the FuelDashboard** (`FuelDashboard/index.html`, in the repository since ebed6a6bc): the CSV
  reading, the eligibility of a window, the duration-weighted median of the flow. **Not ported**: the merging of
  neighbouring rpm groups (`consolidateRegimeGroups`), kept for the next lot (SOG-0052 suite); the screen itself shipped
  the same day (M27).
- **Grouping**: pressure altitude rounded to 1 000 ft, rpm rounded to 50; a group under 60 s is dropped, never
  interpolated. Reason: a sheet row is a steady level, not a transient.
- **Comparison per altitude only** (§ 10.37 C as amended on 6 Nov): a point is compared with the sheet's rows of the same
  `altFt`; at an altitude the sheet lacks, the point is a new row to propose, never a deviation against another altitude.
- **Bounds on the input**: 64 MB, 500 000 rows, 200 columns; a file that is not a journal is refused. Reason: a CSV chosen
  by the pilot is an untrusted input like every file read by the suite.
- **Documents** (integrator, 6 Nov evening): INTEGRATION.md and DECISIONS.md added after the evening pass (case I6: every
  module keeps SPEC, INTEGRATION and DECISIONS); content taken from Features SOG's delivery report, nothing new decided.

## 9 November 2026 — neighbouring rpm groups, climb and descent (SOG-0052 suite, SOG-0061, Features SOG)

- **`consolidateRegimeGroups` ported as it is** (`consolidateGroups`), applied within each altitude only (two altitudes are two
  curves, § 10.37 C): a 2450 rpm group of 30 s next to a 2400 rpm one of 120 s is the same setting read twice, not a row to propose.
- **Climb and descent as one line each**, never a curve: the sheet keeps single values for them (the user extrapolates, § 10.37 C);
  the throttle is said but has no field in the sheet, so it is never written (SOG-0061: the rpm is what the pilot watches).

## 9 November 2026 — one aggregate per flight, in the report (§ 10.37 A step 3, Features SOG)

- **The report keeps the aggregate, never the windows**: `measured = { source: 'fpm', flightId, registration, startUtc, endUtc,
  fuelKg, minutes, phases, cruise }`, written only after « Garder ce vol » and with the report's ordinary save.
- **Matching by registration and UTC times**: the report's times are UTC (`timeline.tz = "Z"` since 23 Oct, checked in its SPEC
  § 6); a flight overlaps when its first window starts before the report's last time and its last window ends after its first;
  with no registration or no time in the report, that criterion is not applied. A report written before 23 Oct (no
  `timeline.tz`, the device's time zone) is read as UTC too: its match may miss by the zone's offset (said, not corrected).
- **The journal readers are one module** (`journals.js`): Maintenance › Appareils took them out of its own code (no copy).
- **A fold of the Result step, not a fourth step**: three steps and their bar stay (G3); the fold opens when there is something in it.

## 9 November 2026 — the ladder of significant levels, raw windows kept on the device (SOG-0075, Features SOG)

- **A simple rule first** (the ergonomics session's decision on the user's note): the nearest level of the ladder takes the median of
  its windows; the target is the charts (abaques), the sheet stays their source.
- **Interpolated, said**: a level between two measured ones at the same rpm, in pressure; greyed and « extrapolé » (the user's word),
  never ticked in advance.
- **Raw windows kept on the device, not in `data/local/`**: the page cannot write the workstation's `data/local/` (only the launcher
  does, `stats/output` writes `xp_output.json` there); the accepted windows go to `cache/aircraft/raw/<sheet>.json` (policy cache:
  IndexedDB of the device, never synchronised, never published, never in git), 5000 at most per sheet, the useful fields only. An
  action `keep` of the launcher's job would put them in `data/local/`: proposed to AeroDB.

## 9 December 2026 — the CSV export of the selection is not carried over to V3 (SOG-0869; the user's decision, Q-0355)

- **What**: the V2 page FuelDashboard (Fuel Phase Monitor) exported the selected windows as a CSV file. The user, asked on the page
  recette (Q-0355: carry it over or drop it), dropped it: V3 has no such export, in Statistiques or elsewhere. Not carried over by the
  user's decision, not for a technical reason; the coverage table of SOG-0869 had ranked it among the functions of low value.
- **How to apply**: no lot, no button, no case for it; a later request for it is a new decision of the user.

## 10 December 2026 — the journals are read by the common CSV reader of the frame (SOG-0521 (2); the ergonomist's order, the writer of `modules/stats` agreed)

- **What**: `parseWindows` no longer carries its own quote / line-break / cell state machine: it asks `parseCsv` (`frame/lib/csv.js`) for the records and only checks the schema (the columns `phase`, `flight_id`, `mean_fuel_flow_kg_h` or `fuel_kg`, no duplicate name) and builds the rows. `journalText` is `readTextFile` of the same file. The name and the result of `parseWindows`, `eligible`, `levelCurves`, the weighted median and the phase column are unchanged.
- **The four conditions of the writer, kept**: (1) the bounds stay, 64 MB, 500 000 rows, 200 columns, the `.gz` decompressed in the page (now also cut at 64 MB WHILE it decompresses: a small file that swells was read whole before the check), a file that is not a journal is refused; (2) the phase is the one of the file, never guessed; `eligible` and the weighted median are untouched; (3) replayed before the old reader went: the 25 edge cases of the old reader (LF, CR LF, CR alone, BOM, tab, semicolon, quotes, a line break in quotes, an open quote, blank rows, short and long rows, duplicate and missing columns, 201 columns, header only, repeated header, no flight, negative duration) were recorded with the old reader and replayed on the new one in `frame/lib/test/csv.html` (same result, same message), plus `modules/stats/test/phases.html` (F98) and the cases that read journals; (4) this entry and the SPEC line.
- **Only difference**: the separator is counted OUTSIDE the quotes on the first line (the old reader took a comma anywhere in it, inside a quoted name too). Messages are those of the old reader, but `'journal too large'` and `'journal too long'` are now `'file too large'` and `'too many rows'` (the reader is not only for journals); `.code` says the cause. Nothing matched them.

## 10 December 2026 — a fuel measured in part is a minimum and says so (SOG-0896; the ergonomist's decision)

- **Defect**: `flights` skipped a window without `fuel_kg` without a sign — the total and the fuel of each phase counted it as zero,
  so a flight covered in half showed a total too low, in a report already delivered; a phase with no known fuel showed 0.
- **Rule**: `flights` keeps the duration of the windows of unknown fuel (`fuelUnknownMin`, per phase `unknownMin`, minutes rounded
  up) and null when nothing is known (per flight and per phase). The total is then a MINIMUM, said in words, never « + ? »:
  « au moins 34,5 kg », then, in the secondary tint, « mesures de carburant incomplètes : 3 min sans débit connu »; per phase « — »
  when nothing is known, « au moins » when it is partial.
- **One function** writes that form, `fuel_text.js` `fuelText`: the report's « Mesures » (the list of the flights read and the kept
  aggregate « Mesuré : au moins … »), the report's sheet, later the debriefing of a flight (SOG-0894). The foreign words are the
  writer's (not chosen by the ergonomist). A record saved before keeps no `fuelUnknownMin`: its total is said as before.
- **Case**: G25, an invented journal (2 kg known, 1 min 30 s unknown): red before (« 2 kg », no sign), green after in the four
  languages.

## 11 December 2026 — Features SOG writes the module; the landings (SOG-0894 L1; case F424)

- **Writer**: no Statistiques session is alive; the relay gave the writing of `modules/stats` to Features SOG (11 Dec), the
  ergonomist wanting it the ONE calculation block of the « Analyses » (the debriefing of a flight, the activity of a pilot).
- **`landings.js`**: the V2 landing dashboard's readers (`ingestRich`, `ingestLegacy`, `num`, `parseTimestamp`, its plausibility
  rules, `translateFlare`) ported as pure functions; what the V2 also did and is NOT ported: the estimation of missing fields (ridge
  models, calibration learnt from the file) — a field the source did not give stays unknown here, and a field the source says
  estimated keeps that mark (the debriefing shows « ◇ estimé »).
- **Closed fields** (the rule of the « Analyses »: a file of the simulator is untrusted): the flare's text is never returned, only a
  code; the type only as an ICAO code of 2 to 4 signs.
- **Time**: the files carry no time zone; read as the computer's time, as the V2 did. To be checked against a real file when Q-0376
  says where they come from.
- **Not decided here**: the source of the files (Q-0376, on the recette page).
