# report — decisions

Memory of the V3 report module: every choice, dated, with its reason. Chat history is never needed.

- **28 Oct 2026 — the `h1` follows `ctx.titled`** (frame lot 25, INTEGRATION § 6): while the phone's header carries
  the module's title (`ctx.titled`), the module's `h1` gets `f-sr` (screen readers only), toggled again on every
  `frame-titled` event; the listener goes at unmount. Checked on 8804 at 375 px.
- **24 Oct 2026 — the Report screen on a phone: uniform fields, source line, action bar** (relay session "relais cloud", on the
  user's words, iPhone 390 px, Cupertino, night: "uniformity and font-size problem on Cupertino, but also on Swiss, across this
  CR page (object sizes vary, badly wrapped text leaves the screen)"). Causes, measured: (1) the module put a `f-badge`
  (`white-space: nowrap`, 175 px) in each prefilled field's label: a grid item has `min-width: auto`, so the badge pushed it out
  of its 164 px column, over its neighbour and past the right edge; (2) the labels that got two lines made their row taller, and
  the neighbour's `label` (a grid, stretched to the row) gave the extra to its input row: dates 56 px, others 44, then 55, 70, 93,
  94 px cells; (3) the save bar's second button was free text that folded on three lines, its "website address not set" inside
  it. **No design rule is the cause**: `cupertino.css` and `swiss.css` do not set `label`, `input[type=date]` or `h2`
  sizes (measured: 16 px label and value, `h2` 16.8 px in the five designs); nothing in `frame/design/*` changed. Choices:
  - **Source = one muted line under the card's title** (not a dot in the label): "Prefilled from: … · …" (`TX.prefilledFrom`
    ×4, `srcLine`, `.rp-src`, `--sog-size-xs`), computed per card from the sources of its fields (and the "entered … local"
    times of an older report, which also left the labels). A dot with a `title` says nothing on a touch screen, and the
    provenance is the thing the pilot checks before saving. No element of the grid is wider than its field.
  - Grid cells `min-width: 0; align-content: start`, labels one line with ellipsis (full label as `title`), `.f-grid` columns
    `minmax(min(130px, 100%), 1fr)`: in the module's own style, scoped, not in `primitives.css` (another agent's file); the
    same two lines belong in the primitive if the frame wants them for every module.
  - **Save bar**: two 44 px buttons on two lines (one line from a 700 px wide pane), "Save" filled, "Save and record on the
    website" outline, same font and weight (`font-weight: inherit`), `nowrap` + ellipsis with the full text as `title`
    (no short label: "Enregistrer + site" would be a fifth text to keep in four languages, and the long one fits at 360 px
    in fr, en, es; de ellipsizes, its `title` is the whole). Bar padding 4 px and gap 6 px: 105 px high, 110 px with
    `metro`'s 6 px rule (limit 112). The unavailable reason is the button's `title`, `aria-describedby`, and one muted line under
    the bar; bar and line are in one sticky `.rp-dock` (a plain line after a sticky bar scrolls away) with the page background.
  - Case **G4** (`tests/v3/cases/flightlog.py`, PLAN § G): prefilled flight, 390 and 360 px, day and night, five designs, three
    steps: no overflow, no badge in the grid, one height per card, at most two font sizes in the grids, one `h2` size, bar
    ≤ 112 px, buttons on one line with the same font.
- **23 Oct 2026 — the airline arriving after the mount** (frame lot 24: `ctx.airline` read in the background, event
  `frame-airline`): the module listens to it and redraws, so the save bar's "Save and record on the website" turns on
  when the airline arrives. Bench (fake GitHub, cleared profile, new repository with `airline/settings.json`): the
  button "disabled — website address not set" at 2.8 s, enabled at 3.3 s, without reloading.
- **23 Oct 2026 — the report's times in UTC** (Simplification's decision, points 1 to 5): a new report carries
  `timeline.tz = 'Z'`, its times in UTC and its day in UTC (`todayZ`); the time fields say "(Z)". A report without
  the marker (V2, older V3) is converted in memory (`toZ`: the report's date as the day, the device's time zone with
  summer time), shown with "entered 18:30 local" under each field, and rewritten in UTC with the marker only when
  saved; nothing migrated in bulk. Its date is never moved, even when the first time falls the day before in UTC: the
  date is part of the V2 registry key and the bridge would add a duplicate. The marker is not in `emptyMission`
  (`fillDefaults` would put it on an old report before its conversion). Imports in UTC: the started flight
  (`hhmmZ(started.at)`), the network (`T.apply(…, { tz: 'UTC', today: todayZ() })`). The bridge copies `tz` as is
  (checked in `tools/report_bridge.py`); the site gets the values without conversion (website SPEC § 5). Checked on
  8804: CRF-A01-0 (18:30, no marker) shown "16:30" (Z) with "entered 18:30 local", the stored record unchanged; a
  new report taking the started flight gets 17:14, the UTC time of the start.
- **23 Oct 2026 — times shown in UTC** (suite rule, `frame/lib/time.js`, frame lot 22): the started-flight card says
  "Flight started at 16:59Z (18:59)" (engine start: UTC and the device's time), the network flights and the
  restored draft "23/10/2026 16:57Z" (`fmtDateZ`). The report's time fields (`timeline.*`, `type=time`) keep their
  values in the device's time, like the V2 reports already saved: turning them to UTC changes the data, a decision
  asked to Simplification.
- **23 Oct 2026 — the Mission step is "to check" until seen** (end-to-end pass, Simplification's go): a new report
  takes the family of the last report (`PREFS`) and its first series, so "2 Mission ✓" showed on a report whose
  Mission step was never opened, and a family nobody chose went to the log. Now `S.missionSeen`: false for a new
  report (button, mount without a draft, a module's handoff), true for a report reopened, set by opening the step,
  by a field of the step or the family, and when the step is on screen (wide module: every step shown); kept in the
  draft (a draft from before counts as seen). Unseen: the step says "to check" (`data-todo`) instead of ✓, and the
  Result step lists "mission (family and series taken by default, not seen yet)". Saving stays possible. The family
  stays the last report's (no empty family: the families' fields depend on it). Checked on 8804 at 375 and 1280 px.
- **23 Oct 2026 — "Copy the fields" on a tablet over http**: through `copyText` (`frame/lib/clipboard.js`);
  as a last resort the line is shown selected under the button with "copy it". Checked on 8804 without
  `navigator.clipboard`: copied by `execCommand`.
- **23 Oct 2026 — `keepScroll` from the frame** (frame lot 17, `frame/lib/dom.js`): the module's copy is gone;
  the frame's helper also gives back the field being typed (frame INTEGRATION § 6).
- **23 Oct 2026 — ending a flight keeps the real position**: the report's write of the current flight goes through
  `frame/lib/current_flight.js` `merge` (`started` null, fuel's progress keys cleared); `progress.actual` belongs to
  the frame and stays.
- **23 Oct 2026 — renders keep the scroll** (user's bug seen in fuel): `render()` draws through `keepScroll`, so a
  family or series change or a source taken up no longer moves the page; a step change still goes to the top on
  purpose. Checked on 8804 at 375 px: family changed at 600 px, the page stayed at 600.
- **23 Oct 2026 — the report ends a started flight** (user's rectification of fuel's lot H): there is no "End the
  flight" in fuel any more, so the shutdown is no longer taken from it (0a5a994d4 undone). Saving the report that used
  the started flight ("Use" on the card) sets `started` and `progress` to null in the current flight, by report,
  only if `started.at` is still the one used — a flight started again meanwhile is left alone.
- **23 Oct 2026 — what the current flight brings** (arbitrations 14 and 15 of the end-to-end pass): the card lists
  everything taken in one line — the HEMS family has no distance or level field, so the pilot did not see them taken;
  engine start comes from fuel's `started.at`, fuel at start from fuel's new `quote.block`, each with its own source
  badge (`fill(values, source, by)`). The level is written with the suite's `formatLevel` (FL060 / 3 500 ft). Checked
  on 8801: card "F-HAND · SAMU · EC45 · LFRS → LFML · alternate LFMT · 374 NM · FL060 · block fuel 616 kg"; "Use"
  gave 13:21 "Flight started (fuel)" and 616 "Fuel quote".
- **23 Oct 2026 — the started flight first** (ergonomics session, after fuel's lot G): the "current flight" card
  shows "Flight started at hh:mm" when fuel's `started` is set, above the last network flight (the card already came
  first); "Use" remembers `started.at`, and saving the report keeps it in `cache/report/started.json`, so the
  card is not offered again for that departure (a report saved without using it does not count). Checked on 8801
  with the TST flight: card titled "Flight started at 11:42" first; with that `at` in `started.json`, no card. The
  save path that writes `started.json` was not run end to end (a full report needed); it runs after the report is
  written and the draft removed.
- **23 Oct 2026 — wide layout by the module's width** (asked by the design session after the dual view, 1b281c1d8:
  each pane is a container): `@media (min-width: 980px)` became `@container (min-width: 900px)` — read on the
  window, the steps bar was hidden with the three steps stacked in a 506 px pane. Checked at 1280 px: full screen (1,023 px): the three steps side by side, no steps bar; dual view (506 px): the steps bar and one step.
- **23 Oct 2026 — the current flight's callsign**: fuel now writes `aircraft = { sheetId, type, registration, callsign,
  name, source }` (aerodb's `aircraftOf`); the "current flight" card shows and fills the callsign too.
- **23 Oct 2026 — design lot 2 primitives** (asked by the design session): save bar, steps, grids, columns, warnings, sources, prefill cards and lists moved to `f-bar` (no own shadow, hidden in print), `f-steps` with `data-done`, `f-grid` / `f-full`, `f-cols`, `f-warn`, `f-badge data-kind=accent`, `f-card f-accent`, `f-list` / `f-item`; the "→ Vol" bookmark is an `a.f-btn` (44 px); title and summary rules left to the frame. The module's own `<style>`
  only places things now; checked at 375 px and on a screen in standard, cabinet and field, day and night (no white
  at night, square corners in cabinet and field, no target under 44 px).
- **23 Oct 2026 — role taken** by the Features SOG session (also V3 fuel), at the ergonomics session's request after
  the user's "go": worktree `E:\DEFA-v3-report`, local branch `v3-report` from `origin/v3` (54ecf0026). Port 8791 was
  found taken by another session's fake GitHub server; the reading was done on 8801.
- **23 Oct 2026 — lot 1, reading** ([READING.md](READING.md)), from the V2 code (`shared/mission_core/*`,
  `apps/cr/*`) and the V2 HEMS page: shortest path today 5 clicks to a report saved in the browser (plus a folder or
  GitHub set up beforehand), 8 with the website; target 3 taps to a saved report, 4 with the website, nothing
  required.
- **23 Oct 2026 — settled by the ergonomics session** (answers to the five proposals below):
  1. One JSON record per report, `cr/reports/<year>/<id>.json`, merge `record`: the truth of V3. The bridge to
     `cr/missions.yaml` (V2, CPCO) belongs to the frame session, launcher side (records replayed by V2's registry
     merge at every batch and exchange). The module never touches `missions.yaml`; SPEC § 4 gives the record field by
     field with its V2 correspondence.
  2. The family is a prefilled field; no chooser page.
  3. No keyed web-service send.
  4. The website hand-off becomes a website-module function; until then the V2 hand-off, as is, behind one button
     "Save and record on the website" (lot 3).
  5. Frame: another module's cache read with `data.get`, read only, path declared in `meta.reads`; METAR through
     `ctx.net` (source to propose: aviationweather.gov); no direct call between modules: a module hands over by the
     address (`#report?from=flightlog`) and a hand-over record `pilot/handoff.json` (record, cache) read at mount.
- **23 Oct 2026 — lot 2, the skeleton on the frame, HEMS**:
  - **Record = V2 entry + `schema`, `updated_at`, `by`**, so the bridge translates nothing; `schema: 'sog-report/1'`.
    V2 has no per-mission date; `updated_at` is V3's and dropped by the bridge.
  - **V2 code copied, not rewritten**: `vocab.js` (lists, `crId`), `model.js` (`emptyMission`, paths, durations,
    statistics, checks), `families/hems.js` (series, roles, blocks) extracted from `shared/mission_core/` by a script
    (lines cut, two spaces removed), as ES modules with explicit exports. HEMS statistics, summary and old-format
    converters stay in V2 (reporting).
  - **Numbers**: V2 `crId` over the numbers of `cr/reports/` (file names) and of `cr/missions.yaml` (`missionId`
    entries read from the text), so a V3 report never takes a V2 number.
  - **Path year** = the year of the report's date at its first save; it never moves afterwards (the record would
    otherwise exist twice).
  - **Short fields first** (V2 levels 1-2) in Flight and Result; the family's blocks in Mission, the first open.
  - **Current flight** read from `pilot/<trigram>/current_flight.json` (fuel / maps) as the first prefill, empty fields
    only, source shown per field: the only prefill of this lot (no network); IVAO, VATSIM, SimBrief and paste come
    with lot 3.
  - **Draft** in `cache/report/draft.json` (cache policy), restored with a notice; a pending draft write still leaves
    after unmount.
  - Checked in `frame/index.html` served on 8801 (static server, local transport: nothing reaches `data/`): at 375 px,
    no horizontal scroll; the current flight written by fuel (EC45, LFBO → LFBZ) filled three fields with their
    source; HEMS service, patients and a destination; save → `cr/reports/2026/CRM-A01-0.json` with schema, statistics
    (75 min flight) and the HEMS data; a second report → `CRM-A02-0`; a draft restored after a reload; three columns
    on a wide screen.
- **23 Oct 2026 — lot 3a, prefill** (3b, the website button, waits for the site address: frame `ctx.airline` asked):
  - **V2 copied again, globals replaced**: `fpl.js` and `text_import.js` extracted by script; `fetch` became
    `ENV.getJson` (the module passes `ctx.net`), `window.MissionAircraft` an environment (aerodb `record` for the model
    and rotary wing; no local "known aircraft" registry), `window.MissionAssist.routePoints` copied in. `model.js`
    gained V2's callsign and registration helpers.
  - **"Last flight" ported from the launcher** (`last_flight.js`, from `tools/launch.py`): the launcher answered
    `/__setup/<net>/last-flight`; V3 calls the networks through `ctx.net` (the launcher relays IVAO with its key and
    VATSIM), with the same grouping of sessions cut by disconnections and the same "(FPL-…)" text read by
    `text_import.js`. No cache of tracks beyond one reading; the list is kept two minutes on the device.
  - **One proposal at mount**, IVAO first then VATSIM, only when online and identified, silent on failure: the "Use"
    card is the 3-tap path's second tap.
  - **Time zone**: the device's, not the aerodrome's (aerodb has none yet): to revisit when it has.
  - **Hand-over record read at every mount**, not only with `?from=` in the address: the frame's router takes the
    whole hash as the module id, so `#report?from=x` opens the first module (reported to the frame); the record is
    removed once taken, so reading it each time is harmless.
  - **V2 notes kept in French** (`text_import.js` notes such as "trace : n points…"): copied unchanged; translating
    them is a V2 change for later.
  - Checked on 8801: a pasted FPL filled 16 fields (registration F-ZBQU from REG/, callsign, type, route); a fictitious
    IVAO service behind `ctx.net` (session, plan, seven track points) gave the proposal card, then 25 fields (times
    from the track, distance); the real IVAO API without key answered 401 → message and paste box; a hand-over record
    filled two fields "Taken from Mes vols" and was removed; 375 px without horizontal scroll.
- **23 Oct 2026 — lot 3b, the website hand-off** (settled: option (a), `ctx.airline = { name, site, pages }` from the
  data repository's `airline/settings.json`, asked of the frame's lot 6):
  - `website_handoff.js`: V2's `defaFields` / `defaUrl` / copy line rewritten as functions of the mission and the
    airline setting, and the "→ Vol" bookmark (`defaFlightFill`) copied verbatim by script; the whole file moves to
    the website module when it exists.
  - One button **Save and record on the website**: the tab is opened first, inside the click (popup rules), then the
    report is saved; greyed with "website address not set" without the setting. The V2 hand-off before saving asked
    "unsaved changes?"; here saving is part of the gesture, so no question.
  - The bookmark and "Copy the fields" sit in a folded block of the Result step (rarely needed once the bookmark is
    installed; on a phone the copy line is the fallback).
  - Ergonomics feedback on lot 2 applied: "My last reports" moved from the top of the screen to a folded one-line-per-
    report list at the end of the Flight step.
  - Checked on 8801 (the frame gives no `ctx.airline` yet): button greyed with its reason; with a test setting
    (`site.example.test`) the functions give the form address with the fragment, whose JSON reads back (end date-time
    on the next day for a 23:30 → 00:40 flight, block 01:10); the bookmark compiles.
- **23 Oct 2026 — lot 4, all families**: the sixteen V2 families extracted by script (`families/*.js`): the file's
  lists and helpers, then the `registerFamily` object copied as is, its `stats`, `summary` and `legacy` properties
  removed (V2 reporting and CPCO; they were the only users of `MissionStats` and of most `MissionModel` helpers);
  `window.MissionVocab` / `window.MissionModel` became imports. `model.js` gained V2's `context` and `blockVisible`,
  `vocab.js` the `capabilityGroups` (ISR sensors). DEMO is not carried (V2 demonstration).
  - `when` conditions honoured on blocks and fields with V2's context; a series change redraws the Mission step
    (SPECIAL shows VIP, ferry, test or training blocks by series group).
  - The common "Task / mission order" block (V2 level 1 unless `ownOrder`) is a folded block of the Mission step.
  - A new report takes the family of my last saved report (`cache/report/prefs.json`), as V2's "continue with".
  - Numbers from a family's collections are read as numbers (field found through the collection's definition).
  - Checked on 8801: sixteen families listed; SPECIAL VIP → "VIP / government transport", ferry → "Ferry flight";
    FIRE without the common order block (its own "Flight order"); SAR with its six blocks; 375 px without horizontal
    scroll with every block open; a FIRE report saved as `CRF-A01-0`, the next new report opened in FIRE.
- **23 Oct 2026 — `last_flight.js` moved to `frame/lib/`** (ergonomics session's rule: a module never imports from
  another module; shared pure code lives in `frame/lib/<name>.js`, listed in `frame/SPEC.md` with its owner). Report
  stays its owner; flightlog imports it from there; `meta.files` lists `../../frame/lib/last_flight.js`.
- **23 Oct 2026 — hand-over `{ open }`, `{ fresh, family }`** (for flightlog, done in flightlog's lot 2): reopening
  a report and starting a new one from a past flight without mixing it into a draft in progress; the flight's date
  replaces the new report's default date (V2 `setDate`).
- **23 Oct 2026 — `website_handoff.js` moved to `frame/lib/website.js`** (owner website, ergonomics decision):
  self-contained (its own `minutes`, `between` and block / flight durations instead of report's `model.js`), report
  imports it from there; `meta.files` updated.
- **Proposed, settled above** (lot 1):
  1. One JSON record per report, `cr/reports/<year>/<reportId>.json`, merge `record`, rather than the shared
     `cr/missions.yaml` (text for the data layer: no record-by-record merge). Joins the pending "reports per year"
     split of the V2 registry. Needs a bridge for V2 and CPCO, which read `cr/missions.yaml`.
  2. The family chooser page disappears: the family is a prefilled field of the Mission step.
  3. The bearer-key web-service send is dropped from the module (no token in a module).
  4. The website hand-off is one call of the website module, made inside the click; the V2 hand-off is carried as is
     until that module exists.
  5. Asked of the frame: reading another module's cache file (`cache/fuel/last_ofp.json`), METAR through `ctx.net`
     (optional), a way for one module to call another's function (the hand-off).
- **10 Nov 2026 — the acronym first** (SOG-0179, user: « on dirait que le nom abrégé a disparu. c'est pourtant comme ça que l'utilisateur
  mémorise une looooongue catégorie »): it disappeared with the V3 report (lot 2, 8a5a7e3db, and lot 4, 7ca8c5675, which listed
  `familyLabels` alone where the V2's `familyOptions` wrote « ${id} — ${label} »). A family is now « SAR · Récupération de personnel »
  everywhere it is said (report family list, Missions headings and filter), from one function of `modules/report/vocab.js`; the long
  name does not repeat the acronym (« HEMS / MEDEVAC » → « HEMS · MEDEVAC »). The acronym is the family's code; seven codes are words,
  not acronyms (AIRLIFT, AIRBORNE, MARITIME, SURVEY, COMMAND, COMBAT, SPECIAL): shown as they are, proposals sent to the ergonomist.
  G8; counter-test on origin/v3 (a3ac92f10): « SAR / récupération de personnel », no acronym first for AIRLIFT….
- **10 Nov 2026 — the airline of the report** (SOG-0181, user: « on ne sait pas pour quelle compagnie on fait le cr »): said under the
  title (« Compte rendu pour SO Group · Escadrille SO »), a link to Settings › Airline until the report is saved; the first save writes
  the name and the kind with the code, never changed afterwards. The words of the kind have ONE source, `frame/lib/mission_categories.js`
  `KIND_NAMES` (Settings' words, moved there so that the report and « Mes vols » do not copy them); « Mes vols » says the airline of each
  report only when more than one exists. G9; counter-test on origin/v3: no airline said.
- **10 Nov 2026 — the families and series live in one table** (SOG-0202 T1, V3_SPECIFICATION § 10.48; user, 15 h 20: « « commercial »
  est un grand thème »): moved from `vocab.js` and `families/*.js` to `frame/lib/mission_themes.js`, with no visible change (G10 compares
  the report's lists with `tests/v3/fixtures/report_lists_v2.json`, frozen before the move, ×4 languages; counter-test: one SAR label
  changed in the table turns G10 red). COMMERCIAL, the 17th theme, is in the table but not offered by the report until T2.
- **10 Nov 2026 — the airline is chosen on the report, never by leaving it** (SOG-0181 refused: « on peut bien choisir en sortie, mais on ne
  revient pas sur l'écran « CR » »). The link to Settings › Airline is replaced by « Changer » and a list of the index's airlines (codes
  from the index only, « Personnel » last) calling `FrameData.setAirline`, as the header's selector of SOG-0213 does; the draft stays as
  it is. A saved report gives its airline to `ctx.workAirline` (the header says « AAA ≠ BBB »), cleared at unmount. Two defects found on
  the way, both fixed: `prefillCard` read `S.ctx` after an await once the report was left (« Cannot read properties of null (reading
  'ctx') »), and a save within 600 ms of the last keystroke had its draft written back by the pending timer (the next opening said
  « brouillon restauré » for a saved report). G12 (red before for each), G9 adapted.
- **10 Nov 2026 — the report takes the flight's theme and has the last word; the load follows the series** (SOG-0202 T2; user: « à
  quel moment le cr match ce choix ? que faire si j'ai oublié de choisir au départ du vol… ? »). The rule of 9 Nov (« the load belongs to
  the flight's category, not to the draft ») becomes: the load belongs to the report's series; « Utiliser » sets the series from the
  flight's theme when it has one, a flight without theme keeps the report's family and series. A new report after a COMMERCIAL one
  starts on COMMERCIAL / CARGO (G5: the family of the last report, its first series), so it asks the freight until the series changes.
  G13; G7 adapted.
- **10 Nov 2026 — the V2 ledgers file refused by the guard: a repair tool, run by the user** (SOG-0219 (3): « Fichier de données refusé …
  data\cr\mission_ledger_defaults.js — texte après le littéral », seven times). Nothing in V3 reads it: the V2 reporting pages
  (`apps/cr/*/…_reporting.html`, through `shared/mission_reporting_config.js`) ask for it at each opening, hence one refusal per page.
  The file came from the V2 (`shared/mission_ledger_defaults.js`, 23 Sep) with a block of code after its literal (a « 1:50 » →
  « 19:50 » fix of the embedded HEMS ledger), migrated as it was in 3.0.0; `tools/data_guard.py` rightly refuses code there. The data
  repository is the user's: `tools/repair_ledger_defaults.py` moves the fix into the literal, removes the code, checks the result with
  the guard, writes only with `--write` and keeps the original (`.avant`). G14 (invented ledgers in a temporary folder).
- **11 Nov 2026 — an added family is a family of the report, with the common form only** (ergonomist's queue of the refactoring day,
  after Settings' T3b). The report's `FAMILIES` gets the airline's added families at each reading of `themes.json` (the previous ones
  removed); they have no block nor load of their own, and their report number takes the letter X. Decision to bring to the user: a
  letter of their own for added families (none is free by rule today). G15; counter-test on origin/v3: the added family not offered.
- **11 Nov 2026 — the default series is said by the family** (SOG-0239, the user answering the report: « passagers »): a report of
  family COMMERCIAL starts on « Passagers », not on « Fret » (the first of the list, which asked for freight on a passenger flight);
  the order of the series is unchanged; `defaultSeries` in the common table (frame/lib/mission_themes.js `defaultSeriesOf`), the other
  families keep the first series. G16; counter-test on origin/v3: « CARGO ».
- **11 Nov 2026 — an added family numbers its reports with its own letter** (SOG-0202, the user: « oui, avec anti recouvrement »):
  `added.themes[i].letter`, written by Settings (a free letter proposed, a taken one refused: `freeLetters` / `takenLetters` of
  frame/lib/mission_themes.js, never a copy), kept by `cleanThemes` only when free (not one of the table's, not « M », « D », « X »,
  not another added family's: the file is written by any pilot); without it, « X » as before. G17; counter-test on origin/v3: « CRX- ».
- **12 Nov 2026 — « Mesures » matches by departure, arrival and times, never by the registration** (SOG-0250, the user: « l'imat X-Plane
  ne collera jamais, c'est une imat de livrée. simplement, source/dest, horaire. »): the journal's start within 15 NM of the report's
  departure, its end within 15 NM of its arrival (aerodb positions; an aerodrome without a position does not filter), its times within
  the report's widened by one hour; several candidates are listed. G18 (red before: the flight with the report's registration from
  elsewhere proposed, the livery's flight not).
- **12 Nov 2026 — a point not overflown after a direct** (SOG-0088 (a)): « Vol en cours » adds to the observations one line per point
  imposed by the mission that a direct from ATC skipped (`route.directs[].notOverflown`, written by Fuel): « PT4 non survolé : direct du
  contrôle vers NEPIX (18:07) », after what the pilot wrote, never twice; values bounded (a flight is an untrusted input). G19 (red before).
- **12 Nov 2026 — the families of the flight's company** (SOG-0041, the ergonomist: the list of families follows the company OF THE FLIGHT
  taken, not the device's current company): Fuel writes `current_flight.airline` (the code of the company where the flight is prepared,
  `FUEL_FIELDS`); « Vol en cours » of a flight of another company reads that company (`flightAirline`: the index of the frame, its folder
  by the frame's rule, its settings.json untrusted) for the families and the categories, the heading says it, and the report is saved for
  it (airline, name, kind); a report started afresh goes back to the current company. G20 (red before); N42 holds the path the user
  refused on 10 Nov end to end (mission « fret » → Fuel Famille COMMERCIAL / Série Fret → report: taken, freight in kg, the series changed
  in the report is the one saved).
- **13 Nov 2026 — the families follow the company the heading says** (SOG-0041, remark of Sécurisation, audit 173): `S.flightCo` (the
  company of a flight taken by « Vol en cours ») was cleared only at saving or at the next « Vol en cours »; a saved report opened from « Mes
  derniers CR » showed its own company in the heading but offered the families of the flight taken before. One rule now, in
  `loadCategories`: the saved report's company (by `airlineOfCode`, the same reading as the flight's; a code the index no longer knows: the
  common base, never another company's families), else the flight's, else the current one. `openReport` clears `S.flightCo` and reloads the
  families; « Nouveau » reloads them; at mounting, the saved company is read before the families. G21 (red before: HEMS, SAR, COMMERCIAL
  offered under « Bravo Air »).
- **19 Nov 2026 — the precision landings of the flight prefill the report** (SOG-0516, Features SOG's part; the user, Q-0117: « a minima : débrief de mission, CR de mission (pré-remplissage) »). « Vol en cours » reads the mission of the flight (`cf.mission`, an identifier of the form X-000A, else nothing) in the registry then its file (`missions/`, a read added to `meta.reads`; read in the CORE schema — an unquoted date stays a text, no `!!set`, `!!binary` nor merge key is built, an unknown tag reads as nothing (Sécurisation's retouch) — and YAML with aliases or too large refused by `MS.shapeOf`, as in Missions), and this pilot's logbook `pilot/<TRI>/missions/<ID>.json` (so mine only); `P.precisionLandings` (frame/lib/precision.js) RECOMPUTES each tier from the fix on the mission's rule — the tier and distance written in the logbook are never read. Only the landings of this flight: from `started.at` to two minutes of clock in the future (a logbook of an earlier séance prefills nothing). Written in `results.precisionLandings` `[{ tier, distNm }]` (distance rounded to the thousandth), only into an empty list, each field said « Carnet de la mission » in the provenance line; the list is shown in the card of the outcome when it has a line. A corrected distance re-judges its tier (`P.tierOf`); the tier stays editable; nothing is sent without the pilot. A reopened report or draft is read bounded (`precClean`: 20 lines, a tier of `P.TIERS` or '', a distance of 0 to the last tier). Sécurisation's conditions: `meta.files` lists precision.js, crossing.js, untrusted.js and geo.js (I26); a tier from a forged logbook is REPLAYED, not proven (said in the help). G22.
- **4 Dec 2026 — « PDF / Imprimer »: the report printed alone** (SOG-0827, split from SOG-0116; the ergonomist's criteria). The
  browser's print, no library and no host: the PDF is the browser's. The words are those the suite already uses (V2
  `shared/mission_core`, « PDF / Imprimer » in four languages), beside « Nouveau CR » so that the phone has it with the report's other
  gestures. The form cannot be printed as it is (three steps, one shown at a time on a phone, folds, inputs): a read-only **sheet**
  is laid in the module at the click, built from the same field definitions (`shown`, labels, option labels) and removed after
  printing. While it is laid, print media hides whatever neither contains it nor is in it (`:has`), so a split view or a bar never
  prints; the rule lives in the module's STYLE, nothing in the frame (the frame's own print rule is untouched). Black on white is
  forced on the sheet and its ancestors, pseudo-elements of the designs included. G23, red before (no gesture).
- **4 Dec 2026 — the printed sheet, the ergonomist's take-ups** (SOG-0827). The date by the frame's writer, as the frame's
  information date (`fmtDateZ` without its time): the same writing as the rest of the suite, the year kept. Fuel and freight carry
  their unit after each quantity, so the « Unité » line goes; freight loses the « (kg) » of its screen label. One fixed label width
  (32 mm) instead of a share of each column: half and full rows had their values 2.4 pt apart. The heading is the screen's
  « Compte rendu pour {a} » (the airline's words kept from `airlineLine`, `S.coWords`), the number below, or « Brouillon » (a new
  word, `TX.draftWord`, the module's own). Family and series in one list, side by side. The sheet is no longer removed at
  `afterprint`: Android fires it before drawing its preview (a page without the report); it goes at the next pointer or key
  gesture. G23 extended, red on the code before (date as stored, « Unité » line, heading, label column, afterprint).
- **5 Dec 2026 — the head of the report on a phone** (SOG-0827, the relay's take-up). In German « Bearbeitung von … » and « Neuer
  Bericht » filled the first row and « PDF / Drucken » fell alone to the next: two gestures of the same rank parted. They are one
  group now (`.rp-headbtns`, never wrapped); at the frame's phone width (≤ 760 px, the viewport, not the module: at 1280 the report
  pane is ~530 px wide and must keep its one row) the label takes its own line. No empty label for a new report. The sheet's labels
  may break a word that does not fit 32 mm; G23 measures every label against its value (the German « Vollständiges Rufzeichen »
  filled). G23 red on 7c1027803 (the two gestures on two rows at 390).
- **11 Dec 2026 — a hand-over `open` is checked by report itself** (Sécurisation; case G28): `pilot/handoff.json` is an untrusted
  input (another module, a device); `takeHandoff` reopens only a path the expression of missions accepts (`follow.js crPath`:
  `cr/reports/`, ASCII segments, a `.json` name, no « .. », 200 signs at most — `crOpenPath`). A refused `open` erases the hand-over
  all the same and shows nothing more. Counter-test: without the guard G28 is red (the forged file's date shown).
- **30 Dec 2026 — another pilot's report is read, never saved over; a missing report is said** (the ergonomist, 30 Dec, report.8
  points c and b, split out as a defect). Saving another pilot's report replaced its `by` and `metadata.reportedBy` by my trigram:
  the report left its author's Mes vols for mine without a word. Now both « Save » buttons are off on it, the reason below; `save`
  and the site gesture return at once. The trigram is a guard against a mistake, not a protection (SPEC § 3). A hand-over to a
  missing report showed nothing (`openReport` returned in silence): a note says « Ce compte rendu n’existe plus. », without « deleted »
  (why it is missing is not known). K3419, red before (the buttons on, no note).
- **30 Dec 2026 — another pilot's report: its heading, and `reportedBy` as its author when it has no `by`** (the ergonomist and the
  relay, on 5047633608). The heading said « Modification de X-901A » above buttons that were off: it says « CR X-901A de XYZ ». A
  report without `by` whose `metadata.reportedBy` names another pilot was still saved over under my name: the author is `by`, else
  `metadata.reportedBy`. K3419 extended, red before (the heading; the report without `by`).
- **30 Dec 2026 — the report open is a held document** (the ergonomist, 30 Dec: « LE correctif de la nuit »; V3 Frame's tool
  `frame/lib/held_doc.js`, the corrected 8ef8ce096e). The probe of K3417 showed it: after a conflict won by another device, the open form kept the
  losing version, and one tap on « Save » wrote it back over the winner, the note only saying « saved ». The report now opens,
  restores a draft of, and saves a report through `heldDoc` (apply: the form drawn again with the version read; dirty: `S.dirty`);
  `save` goes through `held.save` for a report already saved (cancelled: nothing written, the form as typed; stale again: asked
  again), a plain put for a new one, held from then on. No `watch` nor `expect` written in the module: one rule, the frame's, for
  every screen. A restored draft of a saved report now reads its author too (the guard of another pilot's report held there as
  well). K3460 (typing in progress: the question, « Cancel », « Save my version », the other version in the conflicts) and K3461
  (nothing typed: read again, the save on the latest version), red before. The draft keeps the print of its version and gives it back as
  `since` when restored (K3462).
- **30 Dec 2026 — a restored draft whose report was deleted elsewhere says so** (the relay, on 26266c6ba1). The draft restore dropped
  the path in silence: the pilot believed they edited the report and « Save » brought it back without anyone choosing it. It says
  « This report no longer exists. » like the two other paths; the typing stays. K3464, red before.
- **30 Dec 2026 — the draft's path is checked** (Sécurisation, on the report stacks). `S.path = d.path` took what
  cache/report/draft.json said, and that document travels in a backup: a file received from someone else could aim the save (and the
  deletion to come) at pilot/ or another report. The path goes through `crOpenPath`, the same rule as a hand-over. K3465, red before.

- **30 Dec 2026 — « Supprimer ce CR » (report.8; the ergonomist's « bon » on the mockup at 390, 30 Dec)**. A card at the foot of a
  saved report, the frame's question, the deletion by the data layer, « Annuler » in the note (the same file written back), no bin.
  Decided on the mockup: (a) the flight stays in Mes vols, « without report » again, no « deleted » state; (b) a report already sent:
  its deletion leaves for everyone, and the question says so; (c) another pilot's report: no deletion, the trigram being a guard, not a
  protection (SPEC § 3 ter); (d) « Annuler » in the note. « Exporter » is NOT in this lot: no gesture of the report reads a report
  file back, and report.8 names no need the printed sheet does not already meet (the ergonomist, 30 Dec: « un fichier JSON que le
  pilote ne peut rouvrir nulle part est une moitié de fonction »). « Sent » is read from the data layer: a repository (transport other
  than `local` / `none`) and a copy received or sent (no waiting write, or a revision); without a repository a report never leaves the
  device. K3418, red before (no gesture). Not posed before the V2 bridge (`tools/report_bridge.py`) retires the entry of a deleted
  report from `cr/missions.yaml` — Mes vols reads that register too — and Sécurisation's review.
- **30 Dec 2026 — the deletion: the website sentence, the launcher rule, the plain question** (the ergonomist, 30 Dec, report.8 B1-B4).
  With a website address set, the question adds « If it was entered on the company website, that entry is not removed. ». « Already
  sent » no longer says « remove it from the repository ». On GitHub or GitLab without a launcher, the button is off with « This report
  is deleted from the workstation where the launcher runs. » only when cr/missions.yaml holds the report's number (a launcher made the
  copy, tools/report_bridge.py removes it): a phone-and-repository pilot without that entry keeps the deletion (my first choice, off
  for every GitHub device, was a dead end). The number is searched exactly, not by the `CRx-` pattern of knownIds. The touch highlight
  of the button stayed painted over the question at 390 (as SOG-0950): removed on that button. `otherAuthor` is now erase.js's only.
  K3463 red before.
- **30 Dec 2026 — the deletion checks its path and names the stored file** (Sécurisation, its condition on the deletion stack).
  `erase()` refuses any path that is not a report's (`crPath`, now erase.js's, the module's `crOpenPath` is it), whoever calls it; the
  question takes the number, date, route and author from the file it deletes, not from the form (its words unchanged). K3463 part 4
  (an arrival typed, the question still says the stored route), red before; K3465 (a draft aiming at pilot/: no card, nothing touched).

