# fuel — decisions log

The memory of the V3 fuel module: every choice, dated, with its reason. Never rely on chat history.

## 22 October 2026 — reading (lot 1) and lot 2a

- **30 Oct 2026 — refactoring R-F1 (§ 10.33): one wind rule.** `wind.runwayAxis` replaces two rules for a runway's true
  bearing (Fuel: `true`, else QFU / number + variation; the Map's `runwayBearing`: `true`, else threshold geometry, else QFU); the
  merged order is the Map's, decided by the ergonomics session on 29 Oct, with Fuel's number fallback last. `wind.bestRunwayEnd`
  replaces `weather.js runwayWind` (the weather card's main runway end), built on `components`. One visible change, explained: on
  an aerodrome whose runway records carry both thresholds and a QFU but no `true`, Fuel now takes the geometry — the invented LFML
  of the tests gives 134° where its QFU says 130°, F65 reads « 13R · ↑ 12 kt · ← 1 kt ». Bench wind (23). The Map switches
  `runwayBearing` to `runwayAxis` on its side (BUGS SOG).
- **30 Oct 2026 — the sheets editor leaves Fuel** (§ 10.34 lot A2, step 5; decided by Simplification and the user: one editor,
  in Maintenance › Appareils, `modules/aircraft/`, which has had it since step 3). Removed from `modules/fuel/module.js`
  (4973 → 4417 lines, 601 deleted, 45 added): `renderEditor`, `readEditor`, `review`, `applyReview`, `storeSheet`, the
  import / paste / OFP / ChatGPT / EUROCONTROL / fill-from / export / remove gestures and their helpers (`importFiles`,
  `importText`, `readText`, `proposeIncoming`, `mergeInto`, `uniqueId`, `rpmKey`, `rpmEditable`), `fieldLabel`, `plain`, the
  text tables `FIELD_TX` / `OPTION_TX` / `PATH_TX`, 45 `TX` rows and the `fu-txt` rule; Fuel never wrote a sheet except
  from this editor (no other `sheets.put` caller), so no writing path was kept. Kept: the « Fiches » list read-only
  (families, what each lacks, the airline's types without a sheet), « Utiliser » (Fuel's own gesture), the sheet of the
  flight marked « utilisée pour ce vol », and plain same-tab links « Modifier / Créer dans Maintenance ». `perf_prompt.js`
  (ChatGPT texts) moved with `git mv` to `modules/aircraft/perf_prompt.js` (Fuel no longer uses it; `tools/build_perf_prompt.py`
  writes it there). Cases: F25 (paste) and F76 (crosswind field) deleted, covered by M9 and M7; F79 added (read-only list,
  links, « Utiliser »); F7 and F10 follow the new markers and the new prompt path.

- **30 Oct 2026 — the .fms export, APP and CYCLE; a shared rule for the Map** (BUGS SOG's walk). `APP` is the ARINC 424
  identifier (`PR.arincApp`: the name when it already is one, « I13R »; else derived from the published name, ILS → I, LOC → L,
  RNP / RNAV / GNSS → R, VOR → V, VOR/DME → D, NDB → N, NDB/DME → Q, the SIA letter after a dash, « R06-Y »), else the name without
  spaces. `CYCLE` is the published base's cycle when Fuel knows it (`aerodb.status()`: the open zones, else the latest published),
  then the records' cycle, then the date. In `compatible({ star })`, an approach transition fits when its IAF is a point of the
  STAR (its end included), else it is not proposed with that STAR (for the Map's pane). Records of the SAME name serving
  different runways (« AMB 9E » of 02, 06, 07 at LFPO) are a family too (`siblingsOf`, `familiesOf`: one row, the runways as tags),
  besides the suffix families (ABLI4L / ABLI4R). Benches fms (36), procedures (60).
- **30 Oct 2026 — anomalies 9 to 13 of BUGS SOG's walk.** 13: one distance — the route line gives the extended path's distance
  when the chosen procedures are read (the quote's and the profile's), « d'après la route, procédures comprises »; the TOD tile says
  « TOD avant l'arrivée » (another quantity). 12: « · » separators with spaces. 10: the change line « SID → AMOLO 7A » when nothing
  was chosen (no « — → »); its placement over Fuel's bottom bar is the frame's (.f-notes, asked to V3 Frame). 11: records of the
  same name for several runways make ONE option « AMOLO 7A · 14L/14R » whose value is the record chosen, else the one serving the
  chosen runway: never two identical labels. 9: `adLabel` writes an all-caps base name as a name (« Toulouse Blagnac »), and the
  side's title is a baseline-aligned flex row (the ellipsis kept). Fixtures « LFRS TEST » now read « Lfrs Test » (F34, F44, F47).
  Case F78; F19 follows the new line.
- **30 Oct 2026 — the route text repeated the SID at each return from the Map** (BUGS SOG's walk on the real base: « LFBO AMOLO
  7A AMOLO 7A AMOLO DCT AMB … »). The eAIP writes the names with a space (« AMOLO 7A »); the text rules compared whole words, so a
  two-word name was never recognised: inserted again at each return, never read back (the SID cleared on an edit), and « AMOLO »
  read as a point beside the departure (Auto: « pas de voie près de LFBO »). Fix: `RT.glueProcWords` (a « 7A » word after a word of
  letters is the second half of a designator) in both readers of route_text.js, `RT.compactName` for every name Fuel compares; the
  text carries the ICAO designator « AMOLO7A ». Auto never routes the departure → first point leg when a SID is chosen, nor the last
  point → arrival leg with a STAR. Bench F69 (idempotence from a spaced text), case F77 (two returns, at 390 px too).
- **30 Oct 2026 — the route field completes at the cursor** (§ 10.31 part 4). A module of its own (`routecomplete.js`) on the
  pattern of `adnames.js` rather than a generalised component: the two share the CSS (`.fu-sug`, `.fu-sugitem`) and the gestures,
  not the sources (aerodromes only there; procedures, airways, points here). Airways are proposed by name around the previous
  point (the base has no airway name index; a bbox query is cheap once the zone is open). Case F75. To merge into one component
  in the inventory if a third field needs it.
- **30 Oct 2026 — A34 « pas de voie près de LACOU » was a wrong reason** (user's answer 1 of § 10.31). Diagnosed on the real base
  (read only): A34 is complete (AGN LACOU RUMEL BUGUS PERIG MAVAC LMG …, 91.3 NM along it for 91.4 NM direct), every segment from
  6 500 ft to FL195; the user's flight is at FL260, so A34 (and G39, T258 at LACOU) are closed for that leg. The base is not at
  fault. Rule agreed: the line names the airway joining the two points and its open band (`RG.joiningAirway`), the leg stays
  direct; no heuristic that follows a closed airway (it would write a route that cannot be filed). Case F74 on invented segments.
- **30 Oct 2026 — the points list groups the procedures** (the user confirmed the objection recorded in § 10.31: « une procédure
  pourrait être un point comme un autre » in the text, never in the point list). One folded `<details>` row per chosen procedure,
  in the Map's hue (copied from modules/maps/render.js PALETTE: sid, star, app — a shared token would be better, noted for the
  inventory); the exit / entry the text now carries are shown in their group. The aerodrome name in the summary line keeps an
  ellipsis on a phone (Simplification). F26 made deterministic (set_icao waits for the field on screen). Case F73.
- **30 Oct 2026 — the procedure card opens folded** (§ 10.31, user's answer 2): two summary lines, one side unfolded at a time.
  Folded rows are hidden with `visibility: hidden; height: 0`, not `display: none`: the grid keeps the columns of both sides (F34's
  « one grid ») and the selects stay out of reach. A side without data is never folded (the reading is its only gesture). The
  tests open a side before a pick (`unfold`, `pick_proc`, `wait_rows`); F35 keeps the focus on the open side while the folded one
  changes. The AD name stays in the line (the user asked for it on 29 Oct). Case F72.
- **30 Oct 2026 — the aerodrome name rule moves to frame/lib/adnames.js** (Simplification: the Map needs « LFPO Paris-Orly » at the
  pin, § 10.30 fourth reading). The pure part only (`adLabel`, `adTitle`, `adLine`); the completion and the drawing stay in
  modules/fuel/adnames.js, which imports it, as does the procedure card's title. The base has no city field: the rule takes one when
  a record carries it, and invents nothing; the elevation is not part of the label. Bench F71.
- **30 Oct 2026 — § 10.31 parts 2 and 3, the text is a view of the procedures** (user: « on doit pouvoir modifier le FPL après
  sélection SID / STAR »). The text follows the model at every settled choice and once the records are drawn; it is read back when
  the pilot leaves the field (not while typing: no choice flickers). The names are matched on the main records of the two
  aerodromes (a waypoint never ends with a digit and a letter the way a procedure does). The exit / entry is written only when no
  point of the procedure (transition included) is on the route: the join is then at the first common point (expandedPath, § 10.20).
  DCT is opt-in in `textFromTokens` (Fuel's field), so routing.js keeps its « PT1 UN460 PT2 » texts. A chosen SID whose name the
  pilot deleted is cleared — the old flights get the names written at their first drawing, so an edit never clears a choice the
  text did not show. The Map's ranking of SIDs by exit uses `compatible({ route })`. Cases F69 (bench), F70; F28 adapted.
- **30 Oct 2026 — a typed airway is never a point** (user: « LFBO … GILUX A3 MOTAL J18 KOTAP LFPO » gave 1 871 NM and a trace to
  Gibraltar, « transitoire et inexplicable »). Diagnosis on the user's flight (read only): `route.points` held { id: 'A3', 36.05 N
  5.30 W }: routePoints asked `aerodb.coords()` for every name-shaped word, and some point of the base carries the identifier A3. The
  ergonomics reading (an expansion along A3 into Spain) was not the cause: routing.js never expands a typed airway. Rule agreed with
  Simplification: an airway-shaped word between two named points is an airway when the base has one of that name near A; a point
  of the base never wins against it; without such an airway the identifier stays a point. A typed airway is followed along its
  own nodes in the leg's corridor (`RG.along`), else the leg is direct with one line. No « follow the airway anyway » heuristic (it
  would write a route that cannot be filed). Case F68 with the user's exact text on invented positions; it fails without the fix.
- **30 Oct 2026 — § 10.31 part 1, Auto idempotent** (user, LFBO → LFPO: successive Autos made a loop through Spain, and « LACOU
  LMG n'est toujours pas trouvée »). Two causes. (1) The SID exit was inserted right after the departure, before the SID's name
  (« LFBO LACOU LACOU7B LMG »): the leg LACOU → LMG was never adjacent, never routed. It is now written after the name. (2) Every
  word of a previous Auto stayed a constraint, and a stale `via` on a pinned point blocked its leg: Autos stacked. The provenance
  is now kept with the route (`route.auto.seq`, aligned by longest common subsequence in `route_text.js provenance`, so a word the
  pilot adds or removes shifts nothing); generated words are dropped before routing, `via` is re-derived from the pinned airway
  words, the intermediate points of a generated airway go with it. Rejections: a loop (a node already on the route), then the
  most stretched legs while the chain exceeds `detourPct`. The reason of a direct leg is in the line (four texts). The text keeps
  no « DCT » for now: the ICAO rendering with DCT comes with part 2 (the text as a view of the model). F8 updated (a second Auto
  recomputes and says so), F28 extended (SID name in the text), F67 new.
- **30 Oct 2026 — § 10.30 fourth reading, the SIA's initial approach segments** (user at LFPO: six identical rows « INA RNAV RWY
  06 »): an APP record that never reaches a runway threshold, or named « INA », is a transition (`isAppTransition`). A segment named
  like a final stays that final's own (the CIFP way: ILS09 via VA201); a segment no final names is shared by every final serving its
  runway (the SIA way). Consequence: entry records that loop without a runway are segments, no longer rows (bench updated). Labels:
  the type and the runway; the SIA letter only when two finals collide, then the first point. The junction rule moves into
  `chainOf` for appTrans → app only (BUGS SOG agreed not to touch it meanwhile). No AIP data in the repository: the benches and the
  fixture LFVE are invented records of the same shape as LFPO's. Cases F66, F26 (« via IC301 »); benches procedures (55), current_flight (81).
- **30 Oct 2026 — § 10.30 third reading, the wind arrows turned and three colours** (user: « on atterrit toujours à contre-vent, la
  flèche vers le bas ; vert / orange / rouge »): `label()` now says where the wind blows in the runway's frame (↓ head, ↑ tail, ←
  from the right, → from the left), which reverses the arrows of 25b887349. `severity()` and `LIMITS` join wind.js, the Map reads
  the same call. In Fuel the option and the summary's runway take `wind-ok | wind-warn | wind-alert` on `--sog-ok / --sog-warn /
  --sog-err` (no hard-coded colour, the fallbacks removed); the reasons: a tail wind (any, then over 5 kt), a crosswind over 10 kt,
  over 20 kt or over the sheet's limit. A sheet limit replaces only `cross`, never `crossWarn`. F64, F65, benches F62 and F32.
- **30 Oct 2026 — the side's title reads summaryOf** (§ 10.30, second reading): one `.fu-procsum` line under the title, one span per
  part (runway with its wind, procedure via its transition, approach via its transition), separated by space, not by a character
  (the wind label already holds « · »). The wind is `runwayWind` of the chosen runway (it now returns the components `c` too). The
  title is patched at every paint, so the summary follows each choice. F34 leaves the summary out of the title it compares; F65
  checks it.
- **30 Oct 2026 — § 10.30 second reading, the rules first** (Simplification, after the user's test of af261d3e3; BUGS SOG waits for
  them): `familyOf`, `siblingsOf`, `familiesOf`, `compatible`, `summaryOf` in frame/lib/procedures.js, pure, benched (F32). A family
  needs two suffixes among the aerodrome's records (`familyOf` alone is only a form). A STAR joins an approach when it serves one of
  its runways, never by point continuity (§ 10.23). `summaryOf` keeps « Aucune » to the caller (null) and joins with « via », the same
  word in the four languages; the wind is the label of wind.js. Fuel's side title reading summaryOf comes next.
- **30 Oct 2026 — § 10.30, the Map's return in one trip and the wind on each runway** (Simplification, keys confirmed with BUGS SOG):
  the address keys are `rwy sid star app apptrans`, lower case, only those (no SID / STAR transition): `trans` and `appTrans` are
  no longer consumed; `apptrans` is mapped to the field `appTrans`. `applyProposal` makes its choices quietly (`choose(k, v, true)`:
  route.procedures changed, nothing drawn), then draws once and arms the single deferred write (`settleSoon`); one change line for
  the side. Nothing admitted → nothing written, nothing said. Wind: `frame/lib/wind.js` gains `label()` so that the Map and Fuel print
  the same text (arrows where the wind comes from: ↑ head, ↓ tail, ← / → crosswind). The METAR is the one of the Départ step
  (`WX.station(metar, null)`: never the TAF of the flight time), taken from `S.wx` through the card's host (`wind(icao)`); the true
  axis is the runway record's `true`, else `qfu` (or the number × 10) + the aerodrome's `magVar` (`wxAd`). Orange: tail over 5 kt;
  crosswind over the sheet's `maxCrosswindKt` — no sheet carries this field and the editor does not offer it: the rule is ready,
  the field is for a later lot. The card is drawn again when the weather arrives (`S.P.render()` after `renderWx()`). Cases F63, F64.
- **30 Oct 2026 — § 10.30, the rules first** (the Map's pane depends on them): `runwayOf` and `firstServing` added to
  frame/lib/procedures.js; frame/lib/wind.js `components()` (head / tail and cross wind on a runway, true directions, rounded to the
  knot; null for a missing or variable wind). Benches procedures.html (F32) and wind.html (F62); wind.js in frame/sw.js. Fuel's
  consumption of several keys in one trip and the wind suffix of its runway list come next.
- **30 Oct 2026 — control characters out of the .pln** (security review of 99d28acd0): `escText` of frame/lib/fms.js removes the
  characters XML 1.0 forbids (U+0000–U+0008, U+000B, U+000C, U+000E–U+001F) before escaping, so a damaged aerodrome or point
  name never makes a file MSFS refuses (`escAttr` goes through it). Bench fms.html: one more check (fails without the change).
- **29 Oct 2026 — flight plan export to the simulators, first step: the download** (V3 § 10.28, user: « Prévoir un export .fms à
  minima (deux formats pour xplane), voire le pousser direct dans le dossier ad hoc sur X-Plane. Prévoir un export msfs2024/2020 »).
  Pure writers in `frame/lib/fms.js` (`toFmsV3`, `toFms1100`, `toPln`, `fileName`, `exportOf`, `airacOf`, `lla`; bench
  `frame/lib/test/fms.html`, case F60); in step 5 Departure a card « Plan de vol pour le simulateur » with three text buttons
  (« .fms (XP 11/12) », « .fms (XP 10) », « .pln (MSFS) », 44 px, disabled with the reason as title when the route has fewer than two
  placed points) that download the file by a Blob and a temporary `<a download>`, named `LFRS-LFML_2026-10-30.fms` (case F61). The
  card sits in step 5, not in the sticky result (which must stay under 120 px, F2) and not near the Vol / Départ aerodrome lines
  another session is editing. **Sending the file straight into X-Plane's `Output/FMS plans/` is not in this lot**: it will be a
  verb of the launcher (workstation only); the download is the first step and the only one that works in a browser. What the
  files contain and what was a choice:
  - **Path.** Fuel gives the writers `CF.expandedPath(flight, procs)` (route + chosen procedures, read by `CF.loadProcedures`
    when not yet read) and `{ procs, names, kinds }`. `.fms` version 3 has no field for procedures, so it gets the whole flown path
    (SID and STAR points included, no runway threshold, no missed approach). `.fms` 1100 and `.pln` get the route's points only
    (`origin === 'route'`) plus the procedures by name: X-Plane and MSFS expand them themselves; writing both would draw them twice.
  - **Altitude.** Airports 0 (or the elevation when the path carries one); a route point the planned level, or its own `alt_ft`
    step, which then holds for the following points; a procedure point (version 3 only) its constraint when it has one, else 0.
  - **Point types.** Departure and arrival are airports (type 1); otherwise the point's `kind` / `type`, then `opts.kinds[id]`
    (Fuel asks `aerodb.find` for ids of at most four letters: a navaid whose name starts « NDB » is 2, any other navaid 3), then
    28 for an id that is a written coordinate (`4830N`, `N48E002`…), else 11. **Not sure**: the route points do not carry their kind,
    so a VOR or an NDB that aerodb does not find is written as a fix (11), which X-Plane resolves by identifier and position.
  - **`.fms` version 3.** `I`, `3 version`, `1`, count minus one, then `type ident alt lat lon`; altitude and coordinates with six
    decimals and a dot, as X-Plane writes them. Line ends are **CR LF** in every file (X-Plane and MSFS read both; Windows is where
    these files live).
  - **`.fms` 1100.** Header `I`, `1100 Version`, `CYCLE`, then `ADEP`, `DEPRWY RWnn`, `SID`, `SIDTRANS`, `ADES`, `DESRWY`, `STAR`,
    `STARTRANS`, `APP`, `APPTRANS`, each line omitted when it has no value; `NUMENR n` counts every following line, the ADEP and ADES
    lines included (as X-Plane writes it); lines `type ident via alt lat lon`, `via` = `ADEP`, `ADES`, the airway that reaches the
    point, else `DRCT`. **Cycle**: the AIRAC ident (`2611`: year, then the cycle's number in the year, counted from the cycle that
    starts in the first 28 days of January) of the chosen records' `source.cycle` (either `2610` or a date), else of the flight's day
    (`airacOf`: 2601 starts 22 Jan 2026). **Not sure**: names are `nameOf(record)` without spaces or dots, so an approach named
    « ILS Z RWY 25L » is written `ILSZRWY25L`, whereas X-Plane's own navdata calls it `I25L`; X-Plane may not match it, and the
    runway and the transition are what it reliably reads. A transition is the record's `transition`, else the fifth field of its
    identifier; `NONE` and `ALL` are not written.
  - **`.pln`** (AceXML). Document, `Descr`, `FlightPlan.FlightPlan` with Title « DEP to ARR », `FPType` IFR, `RouteType` HighAlt
    above 18 000 ft else LowAlt, `CruisingAlt` (`35000.000`), `DepartureID` / `DepartureLLA`, `DestinationID` / `DestinationLLA`,
    `Descr`, `DepartureName` / `DestinationName` (only when aerodb knows the name), `AppVersion`, then one `ATCWaypoint` per route
    point: type Airport / Intersection / VOR / NDB / User, `WorldPosition`, `ATCAirway` on a point reached by an airway, `ICAO`
    with `ICAOIdent` (none for a User point). On the airports: `RunwayNumberFP` (`7`, no leading zero) and `RunwayDesignatorFP`
    (`LEFT` `RIGHT` `CENTER` `NONE`), `DepartureFP` (SID) / `ArrivalFP` (STAR) / `ApproachTypeFP` (ILS, LOCALIZER, RNAV, GPS, VOR,
    NDB, from the approach's name: « ILS Z RWY 25L », or CIFP's « I25L ») / `SuffixFP` (the letter of « ILS Z »). DMS format
    `N48° 43' 22.80",E2° 22' 44.40",+000291.00`, seconds rounded once so that a minute is never 60, no zero padding of degrees,
    minutes or seconds, altitude on nine characters. XML special characters escaped in texts (`& < >`) and attributes (and quotes).
  - **2020 and 2024 differ only by `AppVersion`**: 2020 writes `11` / `282174`, 2024 writes `12` / `282174`. **Not sure**: the real
    build numbers and whether 2024 changed anything else in the document; MSFS does not check them on reading as far as we know, and
    reads a 2020 file. The Fuel button writes the 2020 variant (`pln2020`), which both versions open; `exportOf('pln2024', …)` is
    there for the day it matters. **Not sure either**: whether MSFS wants the SID's transition (it has no field here, only
    `DepartureFP`), the padding of minutes and seconds in the DMS strings, and the order of the airport's children (the usual order
    is followed; the reader should ignore it).
  - Checked by the bench on an invented flight (LFXA to EIXB, invented procedures and fixes: no AIP data), not in a simulator.
- **29 Oct 2026 — the Map's proposal waits for the complete screen** (noreg red on efbb97f49, F41: « Aucune » said but not written):
  since the rows are drawn during `refsPending` (636a05179), a proposal could be applied while the aircraft registry was still
  loading and its deferred write was lost; `applyProposal` now waits for `!host.pending()` (the next render applies it). F41 also
  makes each trip go through the Map, as a real one does (the frame mounts Fuel again on the way back).
- **29 Oct 2026 — the aerodrome field is a search** (Simplification, after 842ac149b): `maxlength=4` lifted; while the field has the
  focus nothing is written but a 4-character code aerodb knows (`AD.known`, written once the field still holds it) or a pick of the
  list (`isPicking`); emptying the field to search writes nothing. On leaving the field (`revertAd`): empty → the aerodrome is
  removed; a 4-character code aerodb does not know and that proposed nothing → written (an aerodrome typed on purpose, absent from
  the base); any other text (a name, « orly » when it proposed aerodromes) → the field goes back to the saved code. A typed name
  never reaches `route.dep / arr / altn`. The name line reads the field, not the route. `setAd` holds the former write path
  (started flight: other departure = other flight, other arrival = diversion; route text and weather follow). Case F48.
- **29 Oct 2026 — the aerodrome's name where its code is, and progressive completion** (user, V3 § 10.27; decided by the ergonomics
  session): new file `modules/fuel/adnames.js` (`createAdNames(host)`, like the procedures block: ctx, body, flight, gone) so that
  `module.js` only gets the markup and four calls. The name is `aerodb.coords(code).name`, the very source of the procedures card's title, kept per
  code until aerodb's next `change` (answers, unknown ones included, so a refresh never asks again); a line keeps its text while the answer for the
  same code is awaited and is emptied for another code, so it never shows a stale name. The completion uses `aerodb.find(q, 40)` filtered to
  aerodromes with a four-character code, seven at most (`find` ranks code, names starting, towns, then the rest: forty are asked so that seven aerodromes remain
  when towns and points come first). The list is one `[data-adsug]` of the fields' container (`position:absolute`, the container is `relative`),
  placed under the field's label from `offsetTop`; `pointerdown` and `mousedown` are cancelled on it so the field keeps the focus and
  the click registers (no timer); `focusout` closes it. A pick sets the value and dispatches `input`, with a flag so that this event does not
  reopen the list. The fields stay at `maxlength=4`: a typed name is its first four letters (« orly », « toul »); lifting the
  limit would write a name into `route.dep` and the route text. The three columns are 12 em wide (were 8) so the names read. Step 5:
  Departure and Arrival rows in the summary plus the names beside the first and last time of the list. Cases F44-F47.
- **29 Oct 2026 — a flight dated in the past says so** (user, V3 § 10.28): a flight not started whose `planned_at` is more than a
  minute behind now shows « Vol daté du 26/10 14:00Z, dans le passé : météo et NOTAM ne valent plus. » under the level and the
  date (step Vol) and on the plan (the sticky result), as `f-warn` lines; never blocking (the quote and every gesture stay). Case F43.
- **29 Oct 2026 — « Source »** (V3 § 10.25; aerodb d88463e51 sets `source.url` on every eAIP record it serves): `sourceHtml` fills
  the slot of the secondary line with one link per chosen SID / STAR / approach that has an `https://` `source.url` (new tab,
  no opener, the page's name in the title, the kind added when there are two); `sourceTitle` puts the document of a record without
  a public address in the line's title. Fuel builds no address. The invented fixture LFML gets a `charts.base` on
  an invented path under the SIA host (the only host aerodb links to since 97bf5577f) and a page name for MEN1A. Case F42.
- **29 Oct 2026 — « Sur la carte » and the Map's proposal** (V3 § 10.23; frame/INTEGRATION § 6.1): a text button in each side's
  title (not for an aerodrome without data) sets `#maps?choose=…&icao=…`; at mount Fuel consumes `focus` with the proposal keys
  (`rwy sid star trans app appTrans`, `none` = null), and `propose(side, fields)` applies them after the first draw of the side
  (its records must be known for a single-runway procedure to set the runway), field by field through `choose`, then
  `changeLines` says it. Also: the reading's progress callback escapes the aerodrome code in its selector (`CSS.escape`; security
  review of the refactoring). `isDoubt` (a doubtful or nameless record, never listed) moves to frame/lib/procedures.js, so that the
  Map's choice mode stops re-implementing it (bench procedures.html). **Security of the proposal** (security review): the address
  can be edited by any link and carries no ICAO, so only « none », a runway offered for the flight's aerodrome on that side
  (`^\d{2}[LRC]?$`), or a record of that aerodrome of the right kind and not doubtful is admitted, and the value written is the
  record's or the runway's, never the received string; anything else is ignored. Case F41 (a SID of the other aerodrome as a
  STAR, an unknown runway and a raw string change nothing).
- **29 Oct 2026 — the card beside the Map, the failure's counts, the phone's picker** (Simplification, user on a phone: « le choix
  d'une procédure réaffiche immédiatement le popdown »): the three-column grid starts at 480 px of container (the dual view at 1280
  gives about 515 px) and falls back to one column (`fu-one`, `fitGrid`, refitted by a ResizeObserver) whenever it would overflow —
  never cut wins; a failed reading shows the translated counts alone when `stats` has pages, the launcher's English message only
  without them; on a coarse pointer the card never gives the focus back to a select after a change (a rebuilt box or a replaced
  region), since the native picker reopens on focus — on a computer the select that had it keeps it. Cases F34 (no overflow beside
  the Map), F35 (focus by pointer kind), F38 (no English message with counts), F40 (touch: no list focused after a choice; fails
  without the change).
- **29 Oct 2026 — refactoring (h) and (i): one time format, pure benches, fixtures in one place, waits on a state** (V3_SPECIFICATION § 10.29 h, i).
  (h) `fmtDayZ(iso)` in `frame/lib/time.js` (« 29/10 16:53Z », UTC, the same in every language) is the only writer of the « lu le … » date; the
  hand-made format of the card is gone (`frame/lib/test/time.html`, case F39). (i) The vertical path has its bench,
  `modules/fuel/test/vertical.html` (shape: strictly growing distance, no jump, never rising once the descent has started, constraints at / min /
  max / between held, runway thresholds, short flights, empty cases): case F23 runs it instead of opening the page. The invented procedures of the
  cases (`proc_docs`, `rec`, `file`, LFRS, LFML, LFVA–LFVD, the hand-read index) moved to `tests/v3/fixtures/procedures.py`. The fixed `c.wait(...)`
  of `cases/fuel.py` wait on a state: `Ctx.quiet(expr)` (a value unchanged for a while: the result bar, the aircraft list, the number of
  notifications), the flight record written, a notification said, the late reads of a slow mount counted (`window.__slow.pending`); two polling
  loops over the record stay. F15 and F17 already waited on the record and the focus; the « nothing new was said » checks (F19, F21, F26) wait for
  a quiet count, then count.
- **29 Oct 2026 — refactoring (f) and (g): one write per series of choices, and the challenge decisions applied** (V3_SPECIFICATION § 10.29 f, g;
  § 10.20, § 10.23; the code landed with the extraction because it lives in the functions that moved). (f) `choose()` redraws the lists in
  place at once and defers the rest: 400 ms after the last choice of a series `settled()` writes the flight once and refreshes once; the quote
  waits for the chosen procedures to be read (`ensureProcs`) and the write goes with it (`writeAfterProcs`), so a series is one write whatever the
  order (case F36); an unmount writes a pending series at once. (g) **No departure lock** (`depPassed`, `procPassed`, `rowsKey`'s third term
  removed; nothing is locked after the start, case F16). **No conflict notification** (⚠ and the title are enough; cases F21, F26). « Lire » and
  « Relire » are one code path (`read`, the same `data-do="procfetch"`; case F27). **The OFP proposes**: « Charger mon OFP » fills only the
  sides with no choice (`null` is a choice) and lists only what it filled (case F19). **`legsAt` kept, one state**: set after the start, only when
  the legs or `profile.path` really change, kept while they do not. `focus` is read once with `ctx.consume('focus')` (the frame removes it from the
  address). The launcher is never called by Fuel: its refusals reach it through aerodb's `{ reason, wait, message }`, read as they are. A failed
  reading says its `stats` after the reason (« 0 page lue sur 31 », `procCountRead`). `coverage(icao).partial { pages, doubt }` (aerodb
  567b94440) gives « N non lues » (case F37); `coverage().level` is never used to know whether an aerodrome holds procedures.
- **29 Oct 2026 — refactoring (d) and (e): the procedures block is `modules/fuel/procedures.js`, and the card is redone** (V3_SPECIFICATION
  § 10.29 d, e; § 10.23, § 10.27 for the title; user: « c'est moisi »). Out of `module.js` (4 900 → 4 345 lines): the whole block of the chosen
  procedures' display, choice, on-demand reading and OFP lines, with its texts in `procedures_texts.js` (the `proc*` rows ×4; `dep` / `arr` copied,
  `procTitle` stays on the screen). `createProcedures(host)` → `{ sync, render, reset, choose, read, onChange, focus, applyFocus, snapshot, applyOfp,
  afterRead, stop }`; `host` gives what the block needs from the screen and nothing else (ctx, flight(), route(), body(), plan(), key() = `procsKey`,
  gone(), save(), settled(), drop(), refresh()). The state is one object per aerodrome (`ads`), moved with it; the reading in progress (`reading`,
  was `procReadingNow`) is module-level in `procedures.js` and its end goes to the live instance. `module.js` keeps the step flow, the quote (the
  path of the chosen procedures: `procsKey`, `fpNow`, `ensureProcs`, `quoteNm`), the progress and the write of the flight. The stylesheet of the card
  (`PROC_STYLE`) is exported and included in the screen's. **Rendering in place**: a redraw replaces only the options of the existing selects and the
  text of the title and the line, each only when it changed; the box is rebuilt only when its structure changes (aerodrome, with or without data, a
  transition list appearing or disappearing, started or not); the focus is never moved (case F35). **The new form**: title with the aerodrome's name,
  one secondary line « lu le … · Relire · N non lues », a fixed grid identical on both sides (subgrid), no label cut, one column under 600 px,
  no runway in a label when a runway is chosen (cases F34, F35; the single write, F36). Interface kept small: nothing of the card reads `S`.
- **29 Oct 2026 — refactoring (c): the rules of the procedures in `frame/lib/procedures.js`** (V3_SPECIFICATION § 10.29 c; no visible
  change). Pure ES module, no state, no text, no DOM: `rwNum`, `sameRwy`, `servesAll`, `servesRwy` (they were in `module.js`, `rwNum` also in
  the flight library), `nameOf(rec, id)` (the record's name, else the id's third field; null for none or `NONAME` — Fuel adds its
  « STAR sans nom »), `conflictsOf` and `orderProcedures` (moved from `flight_path.js`, which re-exports them during the transition, and so
  does `current_flight.js`), `transitionsOf(recs, id)` (SID and STAR), `appChoices(apps)` → `{ list, transitionsOf(id) }` (the approach
  given by its entries listed once, its transitions the records that lead to its final record: the logic of `procRowHtml`),
  `runwayChoices(known, all, ad)` (the three sources; `ad`, the aerodrome's base record, is passed in: Fuel asks aerodb for it only when
  the first two sources give nothing, `runwayChoicesOf`). Fuel's local copies and its `dedupProcs` are gone (`CF.loadProcedures` applies
  `dedupProcs` since § 10.29 a). `frame/sw.js` and the `meta.files` of fuel, maps and report list the new file. Bench
  `frame/lib/test/procedures.html` (32 checks: the ones that were in `current_flight.html` moved, plus the new functions), noreg case F32.
- **29 Oct 2026 — the reasons of doubtful records are codes** (aerodb 72ca8b2fa): `TX.procWhy` gets the six codes ×4 (`geometry`,
  `unresolved`, `name`, `repeat`, `zigzag`, `unread`), so a reading's notification never shows a bare code; the French phrases of
  the pages not read stay until aerodb gives their codes, then the table holds codes only (refactoring (d), V3 § 10.29).
- **29 Oct 2026 — the procedure rows no longer wait for the aircraft registry** (user: « vue Carburant + Carte : très long à charger
  (10 s ?) avant de faire apparaître les procédures »). Measured in the test environment on the user's real files (LFPO 309, EIDW
  196 records): rows at 0.3–0.5 s, one render, departure and arrival read in parallel, rowsKey 0.2 ms — but drawn only after
  `refsPending` (aerodb.aircraft() then the sheets), which the rows never need; on the workstation the real registry through the
  launcher can take seconds. `refresh()` now draws the rows while `refsPending` (not while `flightPending`: the flight is not read
  yet). Case F33 holds aircraft() back 6 s and expects the rows within 4 s (it fails without the change).
- **29 Oct 2026 — the reading's reasons come from aerodb's catalogue** (aerodb bf540e3c2, V3 § 10.29 c): `stats.reasons` carries
  codes only (7 for pages, 6 for doubtful records); their labels ×4 are `AeroCatalogue.READ_REASONS`, read through
  `aerodb.sources()` when a reading ends. `TX.procWhy` (the tool's French phrases) is removed; an unknown code is shown as is. A
  failure always shows the launcher's message after the reason, « aucune procédure lue » included (it says the documents and
  pages seen).
- **29 Oct 2026 — refactoring (a) and (b) of V3 § 10.29: aerodb is the only cache, one state per aerodrome**: `procMemo` and
  `S.procCache` removed — every draw asks aerodb (`procedures(icao)`, `runways(icao)`, `aerodromes`, `coverage`), which memoises
  per revision since cdbeb5c29; the « empty list after a reading » class of bugs had its cause there. `S.procRecs` and
  `S.procStats` become `S.ads` (one object per ICAO: `recs`, the records shown at the last draw; `stats`, the counts of its last
  reading on demand), read through `adOf` / `procRecsNow`; `dropAd(icao)` is the one function that forgets an aerodrome on
  aerodb's `change { procedures: ICAO }` (all aerodromes on `changed` / `refreshed`) and drops the flight's read procedures when
  it is its departure or arrival. No behaviour change.
- **29 Oct 2026 — the reading on demand is never silent** (user, EIDW: « aucun log. est-ce que ça a marché ? » — the job ran
  3 min 30 and answered `failed`, « no procedure could be read », 31 warnings; nothing was shown): the start is said (`procStarted`),
  every end is said through the context of the mount that started it, even after an unmount (a module-level `procReadingNow`
  replaces `S.procFetch`; the unmount no longer aborts the job); `failed` carries the launcher's message and the number of
  warnings, « aucune procédure lue » ×4 when nothing was read; a second tap during a reading says « déjà en cours »; the button's
  text (source, i/n) is kept in that state and redrawn with the rows. Case F14 checks the start notification.
- **29 Oct 2026 — the date field after « Maintenant »** (user: the field showed « dd/mm/yyyy » while « +30 » worked): planned_at
  stays null (the flight leaves now), but the field shows the present time (`whenField`) instead of an empty `datetime-local`, which
  the browser draws as its pattern. Case F6.
- **29 Oct 2026 — Auto routes from the end of the chosen SID** (user: « un départ FINOT depuis LFBO, premier point GOSAD, ne sort
  pas GAI via G36 en Auto »; Simplification, BUGS SOG 1ee2673a5): `autoAirways` passes the chain of its tokens to
  `CF.routingChain(flight, procs, chain)` when the chosen procedures are read; the points it inserts (end of the SID after the
  departure, start of the arrival before the arrival) become tokens and points, so they are written in `route.text`
  (« LFBO FINOT G36 GOSAD … »; expandedPath joins the SID on FINOT), and the leg between the aerodrome and such a point is never
  routed (the procedure covers it). Without procedures read, as before. Case F28 (invented airway from the seeded SID's end).
- **29 Oct 2026 — compatible first; one shared rule; the part not read** (Simplification, V3_SPECIFICATION § 10.23 and § 10.26).
  (1) `conflictsOf(key, rec, choice, byId)` moves to `frame/lib/current_flight.js`, pure, returning data (`{ kind: 'rwy', rwy }`,
  `{ kind: 'starApp', app, appId }`; same rule as before: the runway only, and without a runway a STAR that serves no runway of the
  chosen approach); Fuel only turns the data into its ×4 texts (`conflictsOf` here is that wrapper). `orderProcedures(list, key,
  choice, byId)` is next to it: compatible first then ⚠, in each group X-Plane records last, then runway (all-runway records first),
  name, transition; for `key: 'rwy'` the runways served by the chosen SID (Departure) or approach (Arrival) lead. The Map calls the
  same two functions in its choose mode (BUGS SOG's lot). Existing exports untouched; bench `frame/lib/test/current_flight.html`
  (+14 checks, D38). (2) Records with `status: 'doubt'`, and until aerodb sets it records without a name (`name` empty or id
  `….NONAME.…`), are filtered out of everything (lists, `S.procRecs`, runway names); the muted line under each side's row counts
  them (`m.unread`) — since fe04ed8b8 aerodb keeps `doubt` records out of `procedures()` (Fuel never asks `{ doubt: true }`), so the
  count is the nameless records that still reach Fuel, `stats.doubt` of the last reading of that aerodrome in this session
  (`S.procStats`) and `coverage().doubt` if aerodb gives it one day: **a persistent per-aerodrome count (and pages `ok: false`) needs
  aerodb to expose it**, reported. `data-source-slot` is the hook of § 10.25. `TX.procUnnamed` stays: a stored choice that is nameless is still named
  « STAR sans nom » in the cell kept outside the list. (3) aerodb's `runways()` now also derives runways from every record's
  `runways` and does not skip doubtful or nameless ones: Fuel drops a position-less runway that only unread records name
  (`runwayChoices`) — reported to AeroDB (`runways()` should ignore `doubt` and nameless records). Cases F22, new F31.
- **29 Oct 2026 — « Relire » on a row that has procedures** (user: « il manque un bouton “rafraîchir” les procédures (avec une date
  pour le dernier fichier) »; Simplification, § 10.20): the reading on demand existed only without data, so LFPO could not be read
  again after aerodb's fixes. `procFileHtml`: the date from `coverage(icao).read_at` (aerodb's lot of 17:00; null → the button
  alone), ⌛ when `coverage().outdated`, then « Relire » with the same `data-do="procfetch"` (fetchProcs unchanged). Case F27. The
  lists' order (compatible first, then ⚠) and moving `conflictsOf` to frame/lib/current_flight.js come in the next commit.
- **29 Oct 2026 — procedure rows in step Route** (user: « star et sid sont “route”, pas “vol” »): before the start the Departure and
  Arrival rows leave step 1 Flight (after the aerodromes) for a card « Procédures » at the end of step 2 Route, after the route
  text, the points and the SimBrief / OFP row (`data-block="procrows"`, box `data-procbox="route"` instead of `"vol"`;
  `renderProcRows` fills it before the start and empties it after, the card is then hidden). After « Start the flight » nothing
  changes: the rows stay in the « Procédures » card of step 5 Departure. `#fuel?focus=arr` opens step 2 before the start and 5
  after (it was 1). `focus=dep` is not handled by the module (only `route` and `arr`): not added. Changing an aerodrome (step 1) and
  choosing its procedures (step 2) are now two steps, as the route already is. Cases F11 (rows in step 2, none in step 1, the card is
  last), F14-F26 (the helper `to_step`, `set_icao` goes back to step 2).
- **29 Oct 2026 — ⚠ for the runway only** (Simplification, § 10.23, after f3354a593 marked almost every real STAR: LFPO's STAR
  of runway 20 ends at a hold, the RNP 20 records start elsewhere): `conflictsOf` keeps the runway (a SID, STAR or approach that
  does not serve the chosen runway; with no runway chosen, a STAR serving no runway of the chosen approach, `procConflictStarApp`)
  and drops the STAR → approach and transition → STAR-end continuity (`procConflictStar`, `procConflictTrans`, `sameFix`,
  `firstFix`, `lastFix` removed). F21 and F26 adjusted.
- **29 Oct 2026 — conflicts marked ⚠, not forbidden; flat lists** (user, 29 Oct, capture of the approach list with no runway
  chosen: five one-line groups « Piste 02 … Piste 20 », « on doit pouvoir choisir quand même, mais c'est affiché “conflit” avec la
  RWY ou la STAR ; si gris est périmé, orange serait en conflit »; V3_SPECIFICATION § 10.23): this reverses the pruning of the
  28 Oct entries (the lists cut by the runway, the choice removed when another made it incompatible). (1) The lists are never cut
  by the runway and `procChosen` removes nothing but the transition of a changed procedure; a procedure serving a single runway
  still sets it when none is chosen. (2) Each option is marked by `conflictsOf(key, rec, o)` against the side's current choice `o`:
  the runway (SID, STAR, approach); a STAR whose last fix is not where the chosen approach transition starts (else no point of the
  chosen approach, nor the first fix of one of its transitions — a STAR may end at an IAF that is the start of a transition);
  an approach transition that does not start at the STAR's last fix. Fixes: same identifier, or within 0.5 NM; no point, no
  conflict. The label ends with ` ⌛` then ` ⚠`, the option has `class="outdated"` and/or `class="conflict"` (`--sog-warn`) and a
  title joining the reasons ×4. (3) ONE `ctx.notify` ×4 when a conflict appears (`conflicts` before and after the choice,
  keyed by kind, id and reasons): « ⚠ MEN1A : Ne dessert pas la piste 31L ; I13R : … », nothing at the next redraw, nothing for a
  choice without conflict; `TX.procReset` is gone. (4) Flat lists: no `<optgroup>`; sorted X-Plane last, then by runway (the
  records serving all first), then name, then transition; the runway is in the label only when the record serves exactly one and
  its name does not contain it (« MAN1A · 07 », « RNP RWY 02 »). Note: with real data nearly every STAR is marked once an approach
  is chosen, because the eAIP STAR ends at an IAF the approach record does not start at; the mark says « no common point », it
  does not forbid. Cases F11, F13, F20-F22, new F26.
- **29 Oct 2026 — ⌛ instead of « périmé »; `too-soon`; synchronised procedures** (user: « plutôt que “périmé”, un symbole court,
  peut-être une couleur (gris ?) »; Simplification): an outdated procedure ends with ` ⌛` (`PROC_OLD`) in the lists, its
  transitions and the change notifications (`procNameOf`), with `class="outdated"` (`color: var(--sog-muted)`; a phone's native
  picker ignores it, the symbol carries the meaning) and the title ×4 « Lue sous un cycle antérieur : à relire »; `TX.procOutdated`
  is gone. aerodb's `too-soon` refusal (f9f66de6f, `wait` in s) gets its text ×4. aerodb's `change { procedures: ICAO, coverage:
  true }` (cce670d28, a proc/ file arrived by synchronisation) was already covered by `onProcChange` (any `procedures` key empties
  the whole cache; the flight's aerodrome reads its procedures again): checked, no code change. Case F13 checks the symbol, the
  class and the title.
- **29 Oct 2026 — a procedure without a name** (Simplification): a record read with `name: null` (id `….STAR.NONAME.…`) is
  labelled by its kind, « STAR sans nom » / « SID sans nom » / « Approche sans nom » ×4 (`TX.procUnnamed`), never « NONAME »
  taken from the id.
- **29 Oct 2026 — the reading's counts in the success notification** (aerodb 636a020f4, `stats`; Simplification): « {n} procédures
  lues sur {p} pages », then « {r} pages non lues (motif le plus fréquent : …) » when `rejected` > 0 and « {d} procédures écartées
  par le contrôle de géométrie » when `dropped` > 0; `n` is the answer's `procedures.length` (right on the first reading). The
  tool's five reason phrases are translated ×4 (`TX.procWhy`), an unknown one is shown as given. Without `stats` (older
  launcher), the former « {n} procédures lues ».
- **28 Oct 2026 — the vertical path folded back on the user's flight LFBO → LFPO** (user's report: 524 NM, the profile drops to
  1,600 ft around 400 NM, jumps back up around 520 NM). Reproduced from the user's own saved flight and files (read only; no
  procedure content is kept here). Causes: (1) the saved choice had the SAME record as approach and as approach transition, so
  `expandedPath` chained its fixes twice (524 NM for a 327 NM route, the chain's fixes flown twice); (2) that record, which has no
  `missed` mark, went on after the final approach to a climb to 7,000 ft (the Map's fix 7606aec4b stops a final without a
  `missed` point at the point nearest the threshold); (3) `verticalPath` applied each constraint at its own point: a ceiling
  4 NM after the cruise dropped the path 24,000 ft in 4 NM, and an `at` later lifted it back. Fuel's part: the list offered every
  record of an approach that the eAIP gives by entry (one record per initial fix) as an approach and as the transition of every
  other; now such an approach lists its final record once (the one no other record leads to), its transitions are the records
  whose last fix is the first fix of the final, and a transition equal to the approach is shown as not chosen and ignored by the
  path (`dedupProcs`), so a stored choice like the user's heals itself. `verticalPath` is rewritten on a gradient-limited
  envelope: nodes at the base's breaks and the points' `nm`, plus where each ceiling's gradient meets the cruise; ceilings in the
  descent hold from the model's descent gradient taken back from them, ceilings in the climb are flat up to them; the slope never
  exceeds the model's climb or descent; once the descent has started (first node past the top of climb that a ceiling pulls under
  the base) the path never rises. A floor that the gradient or the monotony cannot hold is not held (no vertical jump wins).
  Cases F23, F24.
- **28 Oct 2026 — no runway could be chosen at LFPO (nor LFBO): fuel offers the runways its procedures name** (user's report).
  Measured in a page with the user's files (`proc/manual/LFPO.json`, `LFBO.json`, read only): `aerodb.runways('LFPO')` and
  `aerodb.runways('LFBO')` both answer `[]`. The files carry no `runways`, and the `RWnn` points that aerodb would deduce the
  runways from are there (one per runway) but without position
  (`lat: null`: « coordonnées introuvables… à résoudre à la lecture par aerodb »), and `runways()` skips a point without `lat`.
  Fuel now offers, in this order: aerodb's runways; the union of the `runways` of the aerodrome's procedures (« 20 »,
  « 14L »…); the two ends of the axis in the base (`aerodromes({ icao }).bearing`, true, and `magVar`, east positive, giving the
  magnetic numbers), numbers without side. Fuel reads only. A runway chosen this way has
  no threshold for `CF.loadProcedures` (it looks the runway up in `aerodb.runways`): the path shows no `RWnn` point until aerodb
  gives one. Reported to AeroDB: `runways()` should answer the ids of `RWnn` points without position (`approx: true`, no
  `lat`/`lon`), or the union of the procedures' `runways`.
- **28 Oct 2026 — the runway, the STAR and the approach filter one another** (user's report, same session as the previous
  entry): `procChosen` now decides in both directions. A runway chosen removes the SID / STAR / approach (and its transition)
  that does not serve it — « serves » = the record names that runway, names none, or names `ALL` / `RWALL`; a bare number
  (« 14 ») matches « 14L » / « 14R » — to « not chosen » (absent, never `null`), with one `ctx.notify` line (×4: « Retiré du
  choix (ne dessert pas la piste 31L) : STAR MEN1A, approche I13R. »). The records come from the new `S.procRecs`, which holds
  ALL the records of both aerodromes (before, only the filtered lists: a record already out of the list could not be judged).
  Decision taken: a SID, STAR or approach chosen while no runway is, and serving ONE runway only, sets that runway (the select
  shows it; the other lists follow; a choice that the new runway does not serve is removed as above). A record serving several
  runways (parallel ones) sets nothing. The transition of a STAR / SID / approach follows its procedure as before (another
  procedure drops it, silently: it is not an incompatibility).
- **28 Oct 2026 — the procedure rows show every procedure of the aerodrome, grouped by runway** (the user's report: LFBO, 18
  approaches installed in `proc/manual/`, and the Departure row said « aucune procédure publiée » with the reading button):
  the cause was in `sideModel`, which asked aerodb for the kinds of the side only (SID for the departure) and called an
  aerodrome « without data » when that kind was empty, although it had approaches (no SID, no STAR, no `runways` in the file).
  Now one question per aerodrome, `aerodb.procedures(icao)` (all kinds), sorted by kind and filtered by the runway in fuel;
  « without data » means no procedure of any kind and no runway. Without a runway chosen a list shows ALL its procedures
  (the approach list does not wait for a STAR) in one `<optgroup>` per runway ("Piste 14L"; a procedure serving all runways
  — none named, or `ALL` / `RWALL` — comes first, ungrouped); a runway chosen gives a flat list of the procedures that serve it.
  The memo of aerodb's answers no longer keeps an empty answer, and is dropped when aerodb says `change` with `procedures`
  (`fetchProcedures` installed files), `changed` or `refreshed` (`onProcChange`): the lists are read again without another
  gesture. aerodb does not watch `proc/` (a file synchronised after the first question is not announced): reported to AeroDB.
- **28 Oct 2026 — reading on demand dispatched by State** (aerodb 82eeef3b5; Simplification, the user's report: « Lire les
  procédures de LFPO » answered « mise en page inconnue »): aerodb now reads France from the SIA eAIP and the States with coding
  tables from EAD Basic, and refuses every other State with `no-tables`. Fuel: the reason `unknown-layout` and its text are
  removed; `no-tables` gets its text ×4, with the Little Navmap hint when `lnm` is true; the button shows the source announced
  by `onProgress` (`source: 'eaip' | 'ead'`) instead of the aerodrome alone; `no-credentials` keeps its EAD wording (France
  needs no account). Case F14 checks the texts statically (the test page has no launcher: the live answer is `no-launcher`).
- **28 Oct 2026 — runway, SID, STAR and approach in the preparation (§ 10.20)** (the user's decision relayed by the ergonomics
  session; lot `v3-fuel-proc`, with `frame/lib/current_flight.js` of the Map's owner and aerodb's `procedures` / `runways`):
  - `route.procedures` is v2 (`{ dep: { rwy, sid, trans }, arr: { rwy, star, trans, app, appTrans }, by, at }`, identifiers,
    `null` = none, absent = not chosen); fuel is the only writer and reads it through `proceduresOf`. Nothing is written at
    mount: fuel's next ordinary write (`saveFlight`) puts v2 and drops a side whose aerodrome changed.
  - Rows in the step Flight (departure: runway · SID · transition; arrival: runway · STAR · transition · approach · approach
    transition), selects filled by aerodb and filtered by the runway; the X-Plane local record last, the outdated one marked;
    "aucune" for SID, STAR and approach (transitions only have "—"). No data: one reading button per aerodrome, refusal shown.
  - "Load my OFP" **replaces** the pilot's choice by the OFP's SID and STAR (a side the OFP has no procedure for is kept) and
    says what changed, one line per side. The whole side is replaced (the approach and transitions of the previous choice go).
  - **The quote runs on the flown path** when procedures are chosen and read: distance = the last `nm`; `quote.legs` one per
    flown point with its `origin`; `quote.distanceNm` (new) = the length the quote ran on; `profile.path` = the planned
    vertical path with the constraints applied where tighter. **The constraints do not go through the level-step machinery**
    (`levels.js` / `alt_ft` steps model cruise levels reached by a climb or descent of the aircraft; a STAR's restrictions are
    inside the descent, so feeding them as steps would invent level flights at 3 000 ft): fuel and time count the procedures'
    distance, the constraints are drawn in `profile.path` only. To revisit if the Map's profile needs them in the figures.
  - **After the start**: arrival row always editable, departure row until the end of the SID (last `'sid'` point of the path,
    position = `progress.actual` if younger than two minutes, else `plannedPositionAt`); a change rewrites
    `route.procedures`, `quote.legs`, `profile.path`, the progress length and `quote.legsAt` only. To keep the figures still,
    the quote's distance is held (`quoteNm`: seeded from the stored `quote.distanceNm` at mount, kept while the route's points
    and distance do not change) — so a change of level or wind after the start still redoes the figures, as before. Nothing is
    made newly editable after the start. **What is editable after the start today and was left as it is**: every field of the
    Plan (aerodromes — another departure ends the flight, another arrival marks a diversion —, level, date, aircraft, route
    text and points, Auto, wind, ISA, settings); only the quote settings and the stored figures follow. The spec's `quote.at`
    does not exist in the code (no `at` in `quote`), so there is nothing to keep still there.
  - `#fuel?focus=arr` (the Map's "Change"): step Flight before the start, step Departure after, first select focused (same
    mechanism as `focus=route`).
- **28 Oct 2026 — airframe and propulsion replace engineType** (the user's decision; lot `v3-fuel-sheets`, with aerodb's
  `sheets.js`, see its DECISIONS of the same day):
  - The sheet's `engineType` (jet | turboprop | piston | auto) is replaced by `airframe` (aeroplane, helicopter,
    gyroplane, glider, balloon, airship) and `propulsion` (piston, turboprop, turboshaft, jet, electric, none, other). A
    ChatGPT guess of `engineType` had made an EC45 a turboprop; the ICAO base knows better.
  - Both are deduced from the ICAO catalogue (`catalogFacts`), the sheet's own value winning when the user set one. What
    the catalogue gives is never counted empty and never asked of ChatGPT; a ChatGPT reply loses those keys. **Pressurised**
    follows the same rule, but no catalogue carries a boolean `pressurized` today: the hook is there, nothing is deduced.
  - **The RPM fields stay counted and asked** (user's decision). Example given: the Caravelle III has 7,950 rpm max
    continuous, 7,800 climb, 7,750 cruise, 5,000–5,780 transient only, 2,800–3,250 ground idle, 4,600 approach — a sheet
    with a single "nominal" number would lose all of that, so the nominal RPM per phase and the engine map are still
    requested.
  - **Addendum (same day, the user): the critical altitude `engineCriticalAltFt` is counted and asked for a piston
    propulsion only** (the value in force: the sheet's, else the catalogue's); an unknown propulsion still counts it. Jet,
    turboprop, turboshaft, electric, none and other: neither counted nor asked, so the "aircraft" family and the missing
    prompt follow. The prompt's rule 7 says it too (null for any other propulsion).
  - **The sheets list names what is missing by family** instead of a count: "To complete: rpm, speeds, cruise, taxi,
    runway" (rpm, speeds, cruise, rates, fuel flows, taxi, runway, fuel, aircraft, other; the same set of empty paths as
    before, minus the deduced ones). "complete" is unchanged.
  - `performance_model.js` reads `propulsion` first (jet → jet, turboprop and turboshaft → turboprop, piston and electric
    → piston; none and other fall through), then the legacy `engineType` (old sheets not re-read by aerodb), then the base
    and the cruise TAS. The note asking to set the engine type now names "Propulsion".
  - The prompt (`docs/technique/PROMPT_PROFIL_PERFORMANCES.md`): schema keys `airframe` and `propulsion`; rule 7 became a
    selection rule (what carries the aircraft, what drives it, turboprop vs turboshaft, none, other, copy the known
    powerplant). **The V2 planner's copy is frozen**: `tools/build_perf_prompt.py` no longer writes
    `apps/planner/perf_prompt.js` (V2 lives on `v2-maintenance`).
  - Benches: `sheets.html` (new checks, stub catalogue; its V2 reference file now carries `propulsion` and the pounds of
    the `.lnmperf` export — both deliberate V3 differences; the bench had two stale checks since the kg → lb fix), the
    other two use `propulsion`, `quote.html` keeps a legacy `engineType` check. Case F10 runs the sheets bench.
- **28 Oct 2026 — ETA and planned position no longer written** (the recoded Map, 4dd3e232b, derives them; Simplification):
  `updateProgress` writes `{ at, fuelRemainingKg, remainingNm, phase }` for a started flight only; `plannedPos` and `eta`
  are set `undefined` in the next write so that `merge` removes what an earlier version left (JSON drops them), and the
  ETAs of a flight that is only dated are gone with `plannedEtas` — both debts of 28 Oct lifted. Readers use
  `frame/lib/current_flight.js` (`etaOf`, `plannedPositionAt` from `quote.legs` / `taxiMin`); My flights and Report
  show neither, nothing to change there. `FUEL_PROGRESS` keeps `plannedPos` and `eta` so that a cancelled start or a
  saved report still clears an old record. Case F6 now checks that a dated flight has no `progress` and that `etaOf`
  gives its four ETAs (the first at the date plus the taxi time).
- **28 Oct 2026 — fuel reads the frame's weather layer** (frame lot 26, INTEGRATION § 14; Simplification): winds and
  temperatures aloft through `ctx.weather.aloft(samples, when, { cacheOnly, stale })` (same shape as `winds.js` gave),
  METAR / TAF of the corridor through `ctx.weather.metar` / `taf` (TAF only with a flight date, as before), `cacheOnly`
  offline. `winds.js` loses `forecastUrl`, `profiles`, `hourlyVars`; its `modelFor` delegates to the layer's (Atmosphere
  still imports it from here). `cache/fuel/weather.json` and `aloft.json` are no longer written and removed once; fuel no
  longer imports `frame/lib/metar.js`. **Measured** (built-in browser, network on, fresh origin, the suite's seeded
  flight LFRS LUGEN NEPIX LFML, C-130J FL270, real weather): before, wind 317°/25 kt, ISA +1, block 4,148 kg, trip
  3,112 kg, 84 min, the layer's count absent (fuel was not counted); after, 317°/24 kt, ISA +1, 4,153 kg, 3,117 kg,
  85 min, "Weather: 38 calls today" (one Open-Meteo request of 9 cells × 42 variables = 37.8); a reload asks nothing
  (the layer's reserve), same figures. The 1 kt / 5 kg difference is the layer's: it reads Open-Meteo at the centre of
  its 0.1° cell (47.150 for LFRS's 47.157), not at the exact point; the run shown moved from 06:00Z to 03:00Z because
  the layer reads the AROME HD metadata where fuel read ARPEGE's (reported to the frame). Bench `test/winds.html` 35/35.
- **28 Oct 2026 — `quote.taxiMin`** (Simplification, with `quote.legs`): the taxi minutes the quote counts are written
  beside `legs` (which starts at brake release), so the frame's ETA helpers need not guess them (their fallback: 10
  min). Checked on 8804: `taxiMin: 10` with the legs.
- **28 Oct 2026 — the `h1` follows `ctx.titled`** (frame lot 25, INTEGRATION § 6): while the phone's header carries
  the module's title (`ctx.titled`), the module's `h1` gets `f-sr` (screen readers only), toggled again on every
  `frame-titled` event; the listener goes at unmount. Checked on 8804 at 375 px.
- **28 Oct 2026 — `quote.legs` for the recoded Map** (its lot 0, through Simplification): every quote writes
  `quote.legs = [{ id, min }]`, the minutes from brake release to each route point (taxi apart), from the quote's own
  timetable (`progressPlan` → `PG.etas(P, 0)` minus `taxiMin`, to a tenth). `shareProfile` already rewrites `quote`
  when it changes, so `legs` follows every quote change. INTEGRATION § 3: `legs`, maps as a writer of `route` and
  `level` (its Edit mode), and the announced debt: ETA and planned position derived by `frame/lib/current_flight.js`
  (`etaOf`, `plannedPositionAt`) at the recoded Map's delivery, fuel then stops writing `progress.eta` / `plannedPos`.
- **28 Oct 2026 — after the relay: one flight date; `progress` is a started flight's** (review of the relay's work,
  Simplification's decisions): (2) the level decision's flat basis for every level with the "Plan" diamond (relay,
  24 Oct) is confirmed: it **replaces** the 23 Oct decision "at the chosen level, curve and quote give the same
  figure" (that basis put the route's steps on one point only and made a spike). (3) fuel no longer writes
  `weather.when`: `planned_at` is the only value ("one source per subject"); a flight written before it gets its
  `planned_at` from `weather.when` and the copy is dropped in memory, so the next write removes it — a stale copy would
  mislead. Still reading it: the current Map (`module.js`, the weather cut's departure time, `f.weather.when`), which
  falls back on now; Atmosphere already reads `planned_at` first. (4) the rule is written in INTEGRATION § 3:
  `progress` is a started flight's, readers test `started.at`, never the presence of `progress` (it closes the
  end-to-end pass's bug 2 on the readers' side). The ETAs fuel writes for a flight only dated stay for now — **debt
  dated 28 Oct 2026**, lifted when the recoded Map (BUGS SOG, `v3-maps-recode`) computes them from `planned_at`; removing
  them before would take the ETAs off the map in production. (8) the field's label says "device's local time" ×4 (the
  picker is the system's; every time shown elsewhere is UTC), the manual too.
- **25 Oct 2026 (relais cloud) — the "Auto" button writes the airways** (lot `v3-route-auto`; the user: "Oui pour auto"; state of
  play: `docs/technique/V3_ROUTES_PROCEDURES_ETAT.md` § 1). **Where the code lives**: the path finding is V2's
  (`shared/mission_routing.js`: `airwayGraph`, `shortest`, `leg`, `expand`) ported to the published base's segments
  (`AeroDB.airways({ bbox })`) in a new library **`modules/maps/lib/routing.js`** (maps' property, created by this lot; maps'
  own files untouched). This supersedes "airway expansion belongs to maps" (22 Oct, route resolution kept small) for the
  *writing* of airways: the typed airway is still not expanded when reading a route; the button is the only place that
  computes a path. **Judgement calls**: (a) the button writes the airways **once**, into `route.text` and `route.points`;
  nothing recomputes them later (a changed level or aircraft does not move the route: pressing Auto again only fills the
  legs that still have no airway); (b) the airway's middle points are kept **in `route.points`** (`awy: true`, `via`: the
  airway) but not in the text (`PT1 UN460 PT2`): the distance, the map's line and the profile follow the airway, the text stays
  readable, and a reload keeps them (`routePoints` takes the chain back from the flight's own points when the text still holds
  the same airway between the same two points; the position of a point reached by an airway is its segment's, since aerodb does
  not know every RNAV end: no "unknown points"); (c) the level is the flight's (`level.ft`), else the quote's, else 6 500 ft
  (V2's `ifrMinFt`), said in a notification; a point's own level (`alt_ft`) is used from that point on; (d) a leg of 40 NM or
  less stays direct and is not an error; a leg that touches an airway already written (its entry or exit) is retried but its
  failure is silent, so a second tap says "nothing to fill in" instead of complaining about the router's own DCT legs; (e) DCT
  is not written (the normalised text has none); (f) no one-way airways, no fine level restriction, no SID / STAR (the base does
  not carry them: a later republication). **Changes from V2**: nodes are one per identifier within 2 NM (V2 rounded
  coordinates to 0.001°, which split a fix in two when its segments rounded differently: 21 fixes of the 1,498 nodes of the
  published France base, some of them on upper airways); a composite designator (`G54-R66`, a segment shared
  by two airways) is read as the airway one was following (`R66 … G54`, not five airways); the search uses a binary heap. **Real
  data** (published France base, cycle 2026-10-01, 3,517 segments): LFRS → LFML at 6 500 ft gives `LFRS DCT BOBRI R66 ABSIE G54
  POI R66 SINPO B25 LESPI A3 MTL A6 MTG DCT LFML`, 426.7 NM (364 NM direct, +17 %); at FL270 and FL350 **no path** (nor
  for LFPG → LFMN or LFBO → LFPO above FL195, while LFRS → LFPG finds `UN741 ANG UL976 TSU` at FL270): the snapshot's upper airways
  are in regional pieces (the direct legs of the free route airspace are not airways), so the button says "no useful airway
  between LFRS and LFML" rather than invent a direct leg. **Layout**: the route field and the button share one
  row (`.fu-rrow`), the button 44 px; no overflow at 360 and 390 px (F4). **Tests**: bench `modules/maps/test/routing.html`
  (41 checks), case F8 (synthetic segments in the published base: `lib.synthetic_airways`, `aero_docs(airways=…)`).
- **24 Oct 2026 (relais cloud) — a mount that lost its address writes nothing; the view is in the address; the J1 "0 ft"**
  (lot `v3-fuel-mount`). **Cause of the race**: `S` is a module global and `mount()` awaited its reads (libraries, seven
  `ctx.data.read`) before touching it, then wrote `S.…` and called `show('plan')` without asking whose `S` it was. The frame
  calls `unmount()` on any address change, even while the mount is still reading: `#fuel` then `#atmosphere` nulled the
  first `S` (the late mount then threw on `S.refsPending`), and `#fuel` then `#fuel?view=sheets` let the first mount, when its
  reads came back after the second's, run `show('plan')` on the second mount's `S` and `S.body` (the Quote screen drawn over a
  Sheets address). **Fix**: the mount's token is its own state object, `const self = S = {…}` taken before the first `await`;
  `if (gone(self)) return` after the reads (`gone = s => S !== s`, already used by `completeMount` and every later
  continuation); `unmount()` sets `S = null`, which invalidates it. No timer, no observer. **The view in the address**:
  `show(view)` calls `viewInAddress`, which writes `?view=sheets` (Fiches) or removes `view` (Devis) with
  `history.replaceState` (no event, no navigation, no new mount; `with`, `from`, `focus` stay; nothing is written once the
  address is no longer `#fuel`), so the frame's popover (`currentRow` reads the address when it opens) marks the right row.
  At mount `?view=sheets` opens the Sheets, anything else the Quote (F1: never the Sheets by default; `focus=route` wins).
  **J1 "Bloc · 0 ft" under load** (not a race of the quote): the module keeps the screen `inert` while the current flight of
  a new device is being read (`flightPending`), and `completeMount` then replaces the waiting flight by the one read
  (the last state read wins; the typed values would otherwise erase a stored flight). A finger cannot type in an inert screen,
  but Playwright's `fill` does (it sets the value and fires `input`): J1 typed the level during that window, the level went
  into the waiting flight, was replaced, and the quote read `levelFt = 0`. Reproduced with a delayed read of `pilot/` (F7). Two
  changes: `onPlanInput` ignores a field edited while `flightPending` (nothing written into the waiting flight; the fields are
  redrawn from the flight read), and the suite's `ready('fuel')` waits for the body to be no longer inert, as a pilot does.
  Tests: F7 (both directions of the race, with a delayed read; the Quote/Sheets switch writes the address and the popover
  marks Fiches; a quote typed after a slow read names FL270, never "0 ft"); A7 no longer waits for fuel's first screen (the
  wait was the workaround of this race). **Not fixed, not fuel's**: the frame does not serialise navigations; two address
  changes within one task (`#atmosphere` then `#fuel?view=sheets`) leave one `section[data-module]` per navigation in
  `#fView` (seen: three `fuel` sections after `#fuel`, `#atmosphere`, `#fuel?view=sheets` without waiting). To tell the frame.

- **23 Oct 2026 — the weather corridor reads aerodb's light index** (aerodb's ae427b934, read again here): the
  corridor asks `aerodromes({ bbox, lite: true })`; the light index (one compact line per ICAO aerodrome: code,
  name, position, elevation, runway axis, declination) holds everything the corridor and the aerodromes' cards use
  (`wxAd`: elevation for the ISA proposal, runway axis for the crosswind). A base published before the index is
  read as before. Nothing to change on fuel's side.
- **23 Oct 2026 — weight, step 2: fuel draws before the references** (frame weight audit, measure 4): the mount
  draws at once with what the device already has — the libraries and `ctx.data.read(path)` without `wait` (the
  kept copy, or null for a file never read) — then `completeMount` (not awaited by the frame) brings aerodb's
  registry, the sheets, and the current flight or the quote settings never read on this device
  (`read(path, { wait: true })`: `get` gave null at once on a new device). Meanwhile: "Loading aircraft and
  sheets…" in the aircraft line and the quote bar (`data-loading`), nothing computed nor written (`refresh` stops
  there; the quote, the progress and the profile wait); if the flight itself was never read, "Loading the
  flight…", the screen `inert` and `saveFlight` refused (an empty flight would erase the stored one); a flight
  written elsewhere during the wait is kept and taken up at the end (`adoptForeignFlight` waits for the registry:
  it quotes). Measured with the frame's kit (CPU ×4, Fast 3G, 375 px, real tree; same base, two passes each):
  first GitHub pass on `#fuel`, without step 2 the screen at 5.62 / 5.53 s all at once (9 API calls, 381 KB
  before the first sync ends); with it the fields at 3.40 / 3.33 s and the full quote at 5.56 / 5.45 s (4 calls,
  116 KB). Traced inside: the frame calls `mount` at 3.44 s, fuel draws 59 ms later; the 2.8 s between the menu
  (0.69 s) and the mount are the frame's, reported to it (target < 1 s). First local opening 7.4 s (the files'
  download), offline 0.20 s. Bench: a new device (cleared profile) with a flight in the repository shows
  "Loading the flight…" then LFRS, and the repository receives no write.
- **23 Oct 2026 — weight, step 1: the mount's reads together** (frame weight audit, measure 1): the mount waited in
  turn for the four libraries, `aerodb.aircraft()`, the sheets then the airline's types, and seven `ctx.data.get`.
  Now the libraries (they only use each other when called), the registry and the seven reads start together
  (`Promise.all`), and the sheets with the airline's types. Measured with the frame's audit kit (copied, my ports:
  fake GitHub 8805 on this repository, Chrome 9338, test profile; CPU ×4, Fast 3G, 375 px, real tree of
  `E:/DEFA/data` read only, 927 files): first GitHub pass on `#fuel`, module drawn at 7.87 s and 5.47 s before,
  5.52 s and 5.52 s after; first local opening 7.35 / 7.36 s before, 7.44 / 7.41 s after; offline 0.18 / 0.23 s.
  No measurable gain: in GitHub mode every read waits for the first pass of the tree (9 API calls, 381 KB, ~5.5 s
  under Fast 3G), not for the other reads; locally the time is the files' download. Kept (no cost, and it removes
  the waits in turn when the reads are slow one by one); step 2 draws before them.
- **23 Oct 2026 — "Show the map" hidden beside the map** (end-to-end pass, Simplification's decision (b), frame
  lot 22): drawn hidden when `ctx.layout.with === 'maps'`, and toggled on the frame's `frame-layout` event (pane
  opened or closed, without remounting fuel). Checked on 8804 at 1280 px: hidden in `#fuel?with=maps`, shown after
  "Close the Map pane", hidden again when the button reopens the pane.
- **23 Oct 2026 — times in UTC** (suite rule, Simplification's decision (c), `frame/lib/time.js` of frame lot 22):
  every time fuel shows is UTC with "Z" (`fmtZ`): the planned times of the route points, the taxi end, the forecast
  aloft ("for 17:00Z (12:00Z run), read on 23/10/2026 16:57Z"), the cached weather; the device's time in brackets
  only at the departure ("Flight started at 16:57Z (18:57)", the cancel question), the planned take-off (first
  point) and the planned arrival (last point, the start note) (`fmtZLocal`). The flight date field stays a
  `datetime-local` (device time), like the browser's picker. Checked on 8804.
- **23 Oct 2026 — no default aircraft; the last chosen is taken again** (end-to-end pass, Simplification's
  decision (a)): an empty flight took the first sheet of the list (King Air 350) before the pilot chose anything.
  `currentSheet` no longer falls back on it: the quote stays empty until a choice. Every choice is kept on the
  device (`cache/fuel/last_aircraft.json`), shown first in the empty search ("last chosen") and taken at mount by
  a flight without aircraft. Checked on 8804: flight set without aircraft by another module → "No aircraft" and
  "No sheet…"; reload → EC45 F-ZBQK back, quote back.
- **23 Oct 2026 — the level decision gives the quote's figures** (end-to-end pass, Simplification's go): the curve
  came from the performance model's own trip (`levels.js` `m.trip`, one mean wind for every level) while the quote
  uses `M.quote` (climb law, cruise legs, the sheet's descent): at FL060 the quote said 534 kg / 2:23, the curve
  546 kg / 2:28 and "least fuel: 2 000 ft (553 kg)" — more than the plan. Now `requoteDecision` re-quotes every
  holdable level with `M.quote`, with the forecast wind at that level when the real weather is on (`aloftMeanAt`,
  Open-Meteo pressure levels). Checked on 8804 (EC45 F-ZBPD, LFRS NTS LMG LFML, ARPEGE): "least fuel: FL220
  (489 kg)", and the quote at FL220 gives 489 kg, 2:02. The EC45's levels up to FL230 come from aerodb's type
  estimate (ceiling 27,926 ft), not from this change.
- **23 Oct 2026 — texts of the start** (end-to-end pass): "For now: nothing changes; planned arrival 09:15 PM."
  (was "… changes. planned arrival …"); the taxi line says until when ("taxiing at departure until 06:52 PM", the
  planned take-off); the progress hint says the real position comes from this computer's simulator, the GPS or the
  network and shows on the map (it said "will come from the map"); the flight state is no longer repeated next to
  "Cancel the start" (the quote bar under the steps already says it).
- **23 Oct 2026 — copying works on a tablet served over http** (frame lot 18: the launcher serves the app to a
  tablet, a non-secure context without `navigator.clipboard`): new `frame/lib/clipboard.js` (owner fuel; report,
  website and the frame may use it): `copyText(text, { box, near })` tries the clipboard, then a hidden field and
  `execCommand('copy')`, then shows the text selected (in `box`, or a read-only field after `near`) and the module
  says "copy it"; `canPaste()`. The ChatGPT request goes through it (shown selected in its box as a last resort).
  Checked on 8804 with `navigator.clipboard` removed: real click → copied by `execCommand`; without a gesture →
  shown selected.
- **23 Oct 2026 — quick flight date** (user's request through Simplification): next to the flight date, a clock
  "+30" (44 px, label in the tooltip and `aria-label`) sets now + 30 min rounded up to 5 min; a press while the
  date is still ahead adds 30 min to it (a past date restarts from now); "Now" empties the date (the observation,
  as the start of the flight does). The aerodromes' weather (TAF when it covers that time) and the winds aloft are
  read again 0.7 s after the last press (several presses, one reading). On a phone the date goes under the level
  (flex wrap) so the field and both buttons fit in 375 px. The Departure step does not show the date (the start
  resets it to now): no button there.
- **23 Oct 2026 — `keepScroll` from the frame** (frame lot 17, `frame/lib/dom.js`): the module's copy is gone, and
  so is `renderPlan`'s own restoring of the field being typed (value, focus, selection by `data-k` / `data-i`):
  the frame's helper does both (frame INTEGRATION § 6: a render never changes the scroll nor what is typed).
  Checked on 8804: two map writes at 600 px, the page stayed at 600.
- **23 Oct 2026 — `progress.actual` belongs to the frame** (Simplification's bug: fuel rewrote the current flight
  every 10 to 35 s without `progress.actual`, erasing the real position). `frame/lib/current_flight.js` `merge`:
  the record is read just before every write, fuel replaces only `FUEL_FIELDS` and, in `progress`, only
  `FUEL_PROGRESS`; `progress: null` clears only those keys. A frame write no longer triggers a fuel write: the
  watch re-reads without redoing the quote when the plan (route, level, aircraft, start) is unchanged, the
  progress is compared on fuel's keys only, and written at most once a minute (the planned position moves at every
  render). Report ends a flight through the same merge. Bench `test/current_flight.html` 11/11; on 8804, four
  frame writes 3 s apart: no fuel write, then fuel's minute write with `actual` intact.
- **23 Oct 2026 — the page no longer jumps to the top** (user's bug): a full `renderPlan()` — the current flight
  written by the map, report or another device while nothing has the focus — replaced the screen, which shrank for
  a moment, and the browser pulled the page up (900 → 517 px on 8804; to the top on a short page). `keepScroll`
  keeps every scrolling container's position and the block's height during the render, puts the positions back
  after it and on the next frame; the focus given back to a field no longer scrolls (`preventScroll`). The
  periodic updates (progress every minute, weather) were already partial (`refresh`) and did not move the page (85 s
  observed). Checked on 8804: two writes by the map at 900 and 500 px, no movement.
- **23 Oct 2026 — no silent fallback, an estimated ceiling said so** (end-to-end pass on the real base, items 5 and 6):
  a changed route fell back silently to the METARs' surface wind while the new forecast aloft loaded (284°/44 → 271°/15
  kt, the block jumping); the previous wind aloft now stays, marked "forecast loading…", and only a failed reading
  hands over to the METARs, said in the result and under the wind fields. The density altitude chart says "Estimated
  ceiling" when the ceiling is not a sheet's (no `ceilingFt`, a type estimate). Checked on 8804 with the real base: route
  changed → 284/44 kept with "forecast loading…", then 285/47 from the new forecast; Open-Meteo answering 503 → METAR
  wind 271/15 with "forecast aloft unavailable"; EC45 "Estimated ceiling 27,805 ft".
- **23 Oct 2026 — lot H rectified by the user**: there is no "End the flight" — writing the report is the normal end of
  a started flight (report sets `started` and `progress` to null on saving), "Cancel the start" the other one; the
  button and `started.endedAt` are removed (report no longer takes the shutdown from fuel). "Start the flight" is the
  launch of the flight plan, and the planning may be days old: it first sets the flight date to now, reads the
  weather, the winds aloft and the ISA again, redoes the quote and says what changed, then writes `started`. The line
  of changes is kept outside the module state (`startNote`), since opening the dual view may remount the module.
  Checked on 8804 with the real base and services (copy of the data's SIA base, references, sheets and fleet in the
  session's scratch folder, served by the launcher with `--data`; the user's data/ untouched): EC45 F-ZBPD, LFRS NTS
  LMG LFML 365 NM, flight date in three days → start: "wind 273°/35 kt → 284°/44 kt · block 684 kg → 644 kg · planned
  arrival 17:03", date back to now; cancel with the frame's confirmation → planning again.
- **23 Oct 2026 — lot H, ending a flight and its planned progress** (two questions of the user: how is a started
  flight stopped, where should it be in theory): "End the flight" and "Cancel the start" on the Departure step; the
  progress is computed from the start time and the quote — the cruise is split by leg with that leg's forecast wind
  (as the map's arrows show it) but scaled to the quote's cruise time, so the arrival ETA and the result's flight time
  agree; taxi comes first because the start time is the engine start. `progress` is written only when something else
  than its `at` changes (once a minute in flight), to keep writes low. Checked on 8793: start → "End the flight" and
  "Cancel the start", "Flight started at 14:24 · for 0 min"; a start 70 min earlier → "123 NM from departure, between
  LUGEN and NEPIX · 251 NM to go · planned fuel remaining 380 kg", NEPIX highlighted, ETAs 13:24 to 15:54; end →
  "Flight ended at 14:24 · block 0 min"; cancel, confirmed in the frame's dialog → `started` and `progress` null.
  Bench 14/14.
- **23 Oct 2026 — the level changed by the decision** (seen by the help session): "Use FL220" kept the wind of
  FL280 — `setLevel` did not re-apply the forecast aloft. It now does, like the level field and a flight changed on the
  map: wind, ISA at the level and their source are redone, then the quote, the sticky result and the Departure step.
  Help and the TAF message name the settings card as it is: "Weather key (TAF, avwx.rest)".
- **23 Oct 2026 — the quote in the current flight**: Report fills "fuel at start" with the block fuel (arbitration 15),
  so fuel writes `current_flight.quote = { block, trip, unit, minutes, levelFt, approx }` with the profile, only when it
  changes.
- **23 Oct 2026 — arbitrations of the end-to-end pass** (ergonomics session): `started` cleared when the departure
  changes, kept and marked `diverted` when the arrival changes after the start — and cleared with `null`, because a
  deleted key came back from the stored record through the write's merge (seen in the check); the wind's source in
  the sticky result and on the Departure step; the ISA deviation at the planned level from the forecast, proposed and
  taken with "Real weather"; one level notation (`formatLevel` in `frame/lib/route_text.js`, FL from 5,000 ft, feet
  below; maps will use it); "Read the aerodromes' weather" busy while reading; "Start the flight" keeps the dual view
  on a wide screen; the Flight step's fields at their useful width (codes 8 em, level, date). Found while checking:
  changing the departure or arrival added the new aerodrome in front of (behind) the old one in the route text —
  repeated changes stacked "LFRS LFBO LFRS…", 2,451 NM; the old aerodrome is now replaced (free text) or its entry
  removed (OFP list). The aircraft picker shows every origin of a merged line (aerodb 94e7feb54: one line per
  registration), `fleet-v2` read as the fleet. Checked on 8793 at 375 and 1280 px: busy button, "wind: ARPEGE forecast
  FL060", "3 500 ft" at FL035, "ISA −2 at FL060 from the ARPEGE forecast", start → `#fuel?with=maps`, diverted noted,
  `started` null after a departure change, route text kept clean over two departure and two arrival changes; route
  text bench 20/20.
- **23 Oct 2026 — an aircraft without its own sheet took the first sheet** (found during the end-to-end pass): a fleet
  aircraft with no sheet (`sheetId` empty, the type estimate in the picker) fell back to the first sheet of the list —
  a turboprop for the H145, so FL240 and 1,636 kg over 374 NM, under "Cruise: sheet's cruise fuel flow". The first
  sheet is now only a default when no aircraft is chosen; otherwise the type estimate (approximate) serves, as the
  picker said. Checked: the H145 gives 616 kg, 2:19, "type estimate (approximate)".
- **23 Oct 2026 — airways survive a points change** (ergonomics decision after maps 6a, 867d71217): rebuilding the
  text from the points alone dropped the airways typed (UN869). The route text code moved to shared pure code,
  `frame/lib/route_text.js` (fuel owns it, maps uses it): `tokenize` is the former reading of fuel's `routePoints`
  (resolution by aerodb stays in fuel), `textFromTokens` the former normalisation, and `textFromPoints` keeps the
  words between two consecutive points that were already neighbours in the previous text and are unchanged (same
  name, same position within 0.5 NM when the caller gives the previous points — maps does after a drag; fuel's list
  only reorders, removes, adds or sets levels, so names suffice). An airway between two points is a property of
  that pair: insert a point inside a direct leg and both airways stay; move a point and the airways touching it drop.
  Bench `test/route_text.html` 14/14; on 8793 the normalisation gave the same text as before, and moving LUGEN down
  the list dropped UN460 only.
- **23 Oct 2026 — answers after unmount** (bug seen by the frame: "Cannot set properties of null (setting 'wx')" in
  `wxFetch`, Fuel then Map quickly): every asynchronous path keeps the mount it started from and stops when `S` has
  changed meanwhile (`gone(s)`) — weather, corridor, Open-Meteo, aircraft search, point lookup, route reading,
  SimBrief, sheets dialogs and imports, aerodb and current-flight re-reads; the pending weather timer is cleared at
  unmount. Nothing is ever written into another mount's state. Reproduced on 8793 with 1.5 s slow answers, Fuel →
  Map three times: the former code threw three times, the new one never.
- **23 Oct 2026 — lot F, winds and temperatures aloft** (user's question through the ergonomics session: wind arrows
  at the planned level, inversions in the density altitude): METARs only give the surface wind, so a forecast by
  pressure level is needed — Open-Meteo, no key, added by the frame (7eb6aa2c0). A flight level is a pressure, so the
  interpolation is in ln(p) between pressure levels, not on geopotential heights. One call for up to 24 places along
  the route; the hour nearest to the flight date is kept (a date change refetches: the full hourly set would weigh
  hundreds of KB in the cache). The METARs' surface wind stays as the fallback of "Real weather". The ISA proposal
  stays the departure METAR's (the user's request, lot D); the real atmosphere at departure is shown beside the ISA
  chart rather than replacing it. Checked on 8793: a real answer (the module read Open-Meteo at mount: Météo-France
  model, 00:00 UTC run, three points at FL080 with wind, temperature and ISA deviation written into
  `route.points[].wind`, "Real weather" taking the mean aloft), then a mocked answer with a ground inversion
  (364 to 1,061 ft, +3 °C) drawn and listed at 375 px; bench 29/29.
- **23 Oct 2026 — typing is never rewritten** (user's bug, "the route text keeps being rewritten"): the rule is that the
  route is normalised only on leaving the field (or Enter), and no render touches a field being typed in. Not
  reproduced on 8793 (ten slow keystrokes, alone and in the dual view with the Map), but two holes were closed: a late
  watch echo of one of fuel's own writes (older `updated_at` than the last write) replaced the flight in memory with an
  older route text while typing — such echoes are now ignored, and when a field is being typed in the watched
  record keeps the field's text; and a full `renderPlan()` (watch while nothing has the focus, unit change, OFP)
  recreated the field from the stored text — it now gives the focused field back its value, focus and selection.
  Enter in the route field leaves it (normalises), Shift+Enter makes a new line. Checked: a stale fuel echo ("OLD
  TEXT", older date) and a newer foreign write ("MAPS TEXT") while typing left the field as typed and the typed text
  was written back by fuel.
- **23 Oct 2026 — lot E, weather without a launcher** (frame lot 12, 8ea83b6c6: metar.vatsim.net and avwx.rest
  direct): aviationweather.gov is tried first (one 503 from the frame when there is no launcher, at no cost), then
  the direct sources. The METAR decoder is shared pure code in `frame/lib/metar.js` (maps or report may read a
  METAR later) and gives exactly aviationweather's form, so `weather.js` and the card did not change; its flight
  category uses the same FAA rules. TAFs are asked one station per call (avwx), so only when a flight date makes them
  useful, at most twelve, and the first 503 (no key) stops the loop. Bench `test/metar.html`, 61/61: ten raw METARs
  of the vatsim kind (gusts, CAVOK, VRB and variable sector, three layers, CB / TCU, vertical visibility, US units
  and fractions, MPS, haze with NSC, trends and remarks ignored), the month rollover, an avwx METAR (CB, inHg / SM)
  and an avwx TAF read by `station()` at 15Z (TEMPO TSRA with CB warned, BECMG VRB). Two of my first expected values
  were wrong (9,000 m is 5.59 SM, VFR; A3001 is 1016.3 hPa), the decoder right. The avwx JSON shape was written from
  its documentation without a live answer to compare: to check with a real key. Checked on 8793 with mocked answers:
  no date → METAR only from vatsim; date, no key → one avwx call then the warning; date with a key → one TAF per
  station, the card on TAF.
- **23 Oct 2026 — lot G, Plan in five steps** (ergonomics session, from the user's own way of preparing a flight):
  the blocks are regrouped by step rather than by data — the level goes with the flight (step 1), wind and ISA with the
  weather (step 3), the climb goal with the level decision (step 4). Narrow module (phone, pane): one step at a time,
  the bar shows numbers only except the current step (five names did not fit in 375 px: "1 Fligh…"); wide module: all
  steps visible, as Report does, by `@container` (900 px) so that a 506 px pane steps through. "Start the flight"
  writes `started` and navigates 350 ms later, after the 300 ms write of the current flight. `TX.steps` already named
  the quote's "Steps" row: the step names are `TX.stepNames`. Checked on 8793: 375 px — bar 44 px high, "3 Weather"
  current with numbers around, summary on step 5, sticky result on every step, `#fuel?from=maps&focus=route` → step 2
  with the route field focused, "Show the map" → `#maps?from=fuel`, "Start the flight" → `started { at, by: 'fuel' }`
  then the Map; 1280 px — full screen (1,023 px) all five steps, no bar; dual view (506 px) one step; "Show the map"
  from full screen → `#fuel?with=maps`, pane opened.
- **23 Oct 2026 — a flight changed elsewhere** (contract with maps for its lot 6, through the ergonomics session):
  when the current flight's `by` is not `fuel`, fuel adopts it — keeps `points` and `text` as written (normalising
  maps' text would overwrite what it just wrote), derives distance and track from the points, redoes the quote and
  writes `profile` with `by: 'fuel'`, on the plan or the sheets screen, live (watch) or at the next mount. Checked on
  8793 through the data layer (an adapter declaring `pilot/` as maps does): live, a 5-point route with FL140 at PT2
  gave 301 NM, "FL100 → FL140", TOD 38.9 NM in `profile`, maps' OFP text untouched; with fuel unmounted (on #report),
  a 3-point route was adopted on returning to #fuel (297 NM, profile rewritten).
- **23 Oct 2026 — the route text first** (users' feedback arbitrated by the ergonomics session: the route string is
  what pilots work with all the time): the text field is always visible and normalised on leaving it; the points list
  becomes secondary (folded, "Points (n)"); distance and track are read with their source, typed only when nothing
  resolves. Normalising keeps airways and unknown words in place rather than deleting what the pilot typed (airways
  carry information, an unknown point is shown, not dropped); positions live in `points`, and a name aerodb does not
  know is found there again on reading — otherwise a point placed by coordinates (or one from an OFP) would be lost
  once the text no longer carries coordinates. A known name is tried before the airway pattern (a fix called PT1 would
  otherwise be read as an airway). Checked at 375 px on 8793 (aerodb's `coords` mocked): `lfbo n0450f350 dct tou
  un460 LUGEN/n0450f280 xyzzz nts lfrn` → `LFBO TOU UN460 LUGEN/F280 XYZZZ NTS LFRN`, XYZZZ named under the field,
  301 NM "from the route"; an unresolved route showed "Type them by hand", 120 NM typed → "typed by hand"; an OFP list
  with PT1 / PT2 → `LFBO PT1 PT2/F140 LFRN`, read back with no unknown point; `LFBO 4530N00030E 4630N00048W LFRN` → 4
  points.
- **23 Oct 2026 — weather along the route's corridor** (user's correction through the ergonomics session): no more
  "intermediate aerodrome" field — the first feedback found it too big, the correction removed it. The aerodromes come
  from the route: aerodb's aerodromes by leg box widened by a radius (quote settings, 10 NM), filtered by their
  distance to the route, sorted along it; those without a report are dropped from the card and the wind. The real
  wind averages, leg by leg, every aerodrome that has one (two at least), no longer requiring all of them. Calls go by
  40 stations. An empty corridor is not kept (aerodb may not have loaded the area yet). Checked at 375 px on 8793 with
  aerodb's aerodromes and the METAR mocked: route LFLS → LUGEN → LFMN, 10 NM: LFNC, LFNA, LFNS kept and folded, LFMX
  (no METAR) dropped, LFLE (off the corridor) out; wind from the five; a 3 NM radius redid the corridor.
- **23 Oct 2026 — lot C, editable route points and steps** (asked through the ergonomics session): the points become a
  list (up, down, remove, add); the level is one optional field per intermediate point, read as "from this point on"
  (as an OFP or an item 15 writes it, and as maps' missions use `route_points.alt_ft`); first and last points never
  carry one, so the plan's level stays the single start and the decision chart keeps its meaning. Levels read from a
  text are kept only where they change: an OFP repeats its level at every entry, which would otherwise pin the cruise
  at the first waypoint once the plan's level is changed. Editing rewrites `route.text` (OFP form) instead of keeping
  an item 15 next to diverging points — airways typed in an item 15 are lost then, the points are what the quote and
  the map use. `quote` takes `steps` and splits the cruise into legs; without steps every value is the former one (the
  bench's three V2 cases unchanged, 8 step checks added: 58/58). The current flight is written 300 ms after the last
  change (800 before). Checked at 375 px on 8793 (aerodb's `coords` mocked, the sandbox resolves no aerodrome): a
  4-point route with FL120 from LUGEN gave "FL100 → FL120", TOD from FL120, `alt_ft` in `current_flight.json`;
  item 15 `LFLS N0120F080 DCT LUGEN/N0120F120 DCT LFMN` gave FL120 on LUGEN only; add by name and by coordinates, an
  unknown name warned; the rows stay on one line (the level field kept short against the frame's card input width).
- **23 Oct 2026 — lot D, ISA deviation and density altitude** (user's request, for helicopters): the deviation is
  proposed from the departure METAR (temperature − (15 − 1.98 × elevation kft)), not applied by itself — the pilot may
  plan for another hour; it is kept in `fuel.json` as the next flight's start. The density altitude chart first drew
  density altitude against pressure altitude: the lines for each deviation were nearly on top of one another at
  375 px, so it became the classic chart (deviation across, one line per pressure altitude), where the flight's
  deviation and the ceiling cross at a readable point. The departure point uses the METAR's own deviation at its
  pressure altitude, not the flight's. Checked at 375 px on 8793 with a mocked METAR (LFLS 30 °C, Q1008, aerodb
  elevation 1,302 ft): ISA +18 proposed, "Use" wrote the field and the settings; departure 1,444 ft pressure, 3,484 ft
  density; a 25,000 ft ceiling reached at 23,000 ft pressure altitude; the 3 designs day and night, no horizontal
  scroll.
- **23 Oct 2026 — lot B, aircraft through aerodb** (user's decision: every aircraft datum in aerodb, one API): fuel
  keeps the screen only. The picker is aerodb's `search` (the prototype kept in a stash matched its result order and
  origins, then was dropped); the Aircraft block is one line with a search button. Sheets are read with
  `sheets.list()` and written with `sheets.put(sheet, { source })` / `remove` — the review's origin becomes the source
  (eurocontrol, chatgpt, lnmperf, ofp, import, edit); aerodb stamps `updated_at` and `updatedAt` (the gap noted in
  lot 4a is closed there) and writes the V2 mirror. `modules/fuel/sheets.js` removed (aerodb's `sheets.js` is the same
  code plus registration and callsign fields); `modules/fuel/perf_prompt.js` stays (ChatGPT texts, read by aerodb's
  logic as `window.PERF_PROMPT`). The sheets bench now loads `frame/aerodb/sheets.js`: it found that aerodb's two new
  fields made `.lnmperf` export refuse sheets without them (reported to the aerodb session, fixed there in 264a73727;
  the bench is 18/18). Checked at 375 px on 8793: empty search → sheets then fleet; "hand" → F-HAND (type estimate) and the free
  code; the choice wrote `{ sheetId, type, registration, callsign, name, source: 'fleet' }`; an edited cruise TAS went
  through the review into `aircraft/sheets/TEST_TP.json` stamped `edit`, and into the V2 mirror.
- **23 Oct 2026 — aerodrome weather** (user's request through the ergonomics session, lot A; TEMSI left for the
  roadmap): METAR / TAF of aviationweather.gov through `ctx.net` (the service sends no CORS header: a direct call from a
  page fails, the launcher relays it; checked with curl that the JSON gives `fltCat`, clouds with bases and types,
  `fcsts` with `fcstChange`). The runway is the main runway's end closest to the wind, from aerodb's aerodrome
  `bearing` and `magVar` (no runway list in the SIA base): said under the components, since the runway in use is not
  known without ATIS. "Real weather" averages wind vectors weighted by leg length, a stand-in assumed and shown.
  `weather.js` pure; the weather card is open by default and its folded state kept. Checked on 8793 with answers copied
  from a real reading behind a simulated relay: TAF chosen for a flight date 3 h ahead with its TEMPO (IFR), METAR for
  the other aerodrome, CB warnings, wind 244° / 5 kt from LFBO (TAF) and LFML (METAR); the network refused → last values
  with their time; components on LFBO 32 checked by hand (260° / 10 kt → 5 kt head, 9 kt from the left); 375 px and the
  three designs, day and night.
- **23 Oct 2026 — design lot 2 primitives** (asked by the design session): result bar, tabs, grids, columns, tables, figures, warnings, sheet list and "Open in" links moved to `f-bar` (block layout, no own shadow), `f-tabs`, `f-grid` (`--f-min: 96px`), `f-cols`, `f-scroll` / `f-table` / `f-num`, `f-tiles` (h3-sized figures in the sticky result), `f-warn`, `f-list` / `f-item`; the drawings' colours from `--sog-chart-1…5`, `--sog-chart-grid` and `--sog-fg` (they follow the design without a redraw); "Open in" lost its own "▾" (the frame's summary has a chevron). The module's own `<style>`
  only places things now; checked at 375 px and on a screen in standard, cabinet and field, day and night (no white
  at night, square corners in cabinet and field, no target under 44 px).
- **Scope kept from V2 Fuel**: one aircraft (picker with search), one route (field, point list, coordinate helper), the
  SimBrief OFP read whole (`shared/simbrief_ofp.js` as is), level and wind, the quote, the climb instructions, the
  level decision chart (two scales), "Open in" (`shared/external_links.js` as is); performance sheets as a sub-module.
- **Moved out**: vertical profile and route map → maps; landing CSV import → landing; sheet merge, diff and folder
  writes (FileAccess) → the frame's data layer; `.lnmperf` export, RPM table and engine map editor → sheets
  sub-module, desktop only.
- **V2 `flight_planner.js` sorted** (6,939 lines, 235 top-level functions, by script): ~107 pure functions (~2,000
  lines) to take as they are; ~48 tied to the page state (~1,450 lines) to rewrite as functions of their inputs; ~72
  page functions (~3,360 lines) dropped. `calculate` mixed the page and the quote: the quote is taken out as
  `FuelModel.quote` (inputs → quote), with `cruiseSource` and `modelProfile` (`modelSheet`) whose page reads became
  parameters.
- **`shared/flight_performance_model.js` copied unchanged** to `modules/fuel/performance_model.js` (V2 stays
  untouched). Its notes still read the page language through `RepositoryNav`; texts move to `ctx.t` when the module
  screen exists (lot 2b).
- **`shared/fuel_reference.js` dropped**: `aerodb.aircraft().estimate(codes)` has the same rules and the same answer
  shape (`kgPerHour`, `tasKt`, `basis`, `cls`, `wtc`, `src`).
- **Bench on a known case**: a fictitious complete turboprop sheet (no ICAO or EUROCONTROL data in the repository),
  three flights (known wind; unknown wind, ±25 kt; speed only, ±40 kt) run through the V2 page `calculate` with
  EUROCONTROL, Poll-Schumann, the chosen climb and the pin neutralised; `modules/fuel/test/quote.html` finds every
  displayed value again (block or range, taxi, trip, climb, cruise, descent, contingency, reserve, TOD, time): 30/30.
- **Decisions of the ergonomics session (22 Oct)**: sheets are module data, read and written by fuel at the V2 path
  `planner/flight_performance_database_merged.fpdb.json`, merged sheet by sheet (newest wins), aerodb only completes
  them; the current flight shared with maps is a record `pilot/<tri>/current_flight.json` whose schema fuel writes
  (INTEGRATION § 3); the last OFP goes to a frame cache document (never synchronised), not to a store of the module;
  SimBrief is called through the frame, the identifier comes from the identity, never typed in fuel; phone screen:
  aircraft, route, level and wind, level decision, sticky result visible, the rest folded.
- **Sheet dates**: V2 sheets carry `updatedAt` (camelCase) and other dates (import, SimBrief snapshot, calibration;
  V2 `profileWhen` takes the latest), while the frame's merge decides on `updated_at`. On every write the module sets
  both to the latest of those dates, so V2 pages and the frame agree; to confirm with the frame agent that
  `keyed:profiles:id` compares `updated_at` per sheet.
- **Lot 3a, the level decision in pure code** (`modules/fuel/levels.js`): from V2 `shared/flight_perf_view.js`, the
  calculations are taken out of the view (2,235 lines of drawing, panels and sliders): `extendSeries`, `rpmRows`,
  `rpmForFF`, `ffForRpm`, `ensureManual` (`manualSettings`), `manualLaw`, `goalLaw`, `goalNow`, `tripLaw`,
  `climbGuide`, `decisionSeries`, `buildCache` (`levelCurves`), `minDistance`. What they read in the view's state
  (`S.manual`, the active profile, the goal remembered in `localStorage`, `modelProfile` of the page) became
  parameters. The SVG drawing stays to be rewritten with the module screen (lot 2b + 3, on the frame).
- **Bench of the level decision** (`modules/fuel/test/levels.html`): the V2 view's state read after a calculation with
  the quote bench's sheet (300 NM, FL200, 30 kt tailwind, goal "sheet's climb IAS"): model ceiling and minimum-drag
  speed, manual settings, decision series (step, bounds, least fuel FL250, fastest FL140, five levels), curves
  (highest level, optimums, plan, cruises), climb to FL200 row by row; every value found again to 0.001: 24/24.
- **23 Oct 2026 — "Open in ▾"** (asked by the user in V2, kept by the Pilot application): the pure part of V2's
  `shared/external_links.js` (route entries, SimBrief and SkyVector points, normalised flight, menu entries) copied into
  `frame/lib/external_links.js` (owner fuel; maps and report may use it), translation passed in. No request is needed:
  every entry is a plain link opened in a new tab; the V2 popup menu became a folded block under the result (one tap,
  phone-sized rows, the reason of a greyed entry under it). `meta.files` now lists fuel's calculation files and the
  shared one, kept offline from the first visit.
- **23 Oct 2026 — vertical profile for maps** (asked by maps, through the ergonomics session): the current flight
  carries `profile { climbFpm, climbKt, descentFpm, descentKt, tocNm, todNm }` from the quote's climb and descent
  (rate = level ÷ minutes, ground speed = distance ÷ time), written only when it changes (redraws and resizes do not
  write). `todNm` is the quote's descent distance, consistent with the descent rate and speed; the result's "top of
  descent" keeps the V2 gradient rule.
- **Small lot after the first screen** (23 Oct 2026, the user trying the module on a phone; no new work before
  feedback):
  - **"2,400" fixed** (`gptNumberText` in `sheets.js`): V2 read a ChatGPT value "2,400" as 2.4. The number is now read
    by its form (thousands commas, European form, otherwise decimal comma). The sheets bench keeps the V2 capture and
    states the one value that differs (2,400), plus nine number cases: 18/18. V2 keeps its behaviour.
  - **RPM table edited on a computer screen only** (the editor is wide; the phone keeps it read only). An empty cell
    of a row that never had the field adds no key, so an untouched row is not shown as replaced; a removed row is
    previewed and can be kept.
  - **Offline from the first visit**: the five calculation files are imported at every first mount, before the first
    drawing; fuel is the Pilot application's first verb, so the first visit mounts it. Requests made before the frame's
    service worker controls the page escape it, so the module fetches the five files once more at `controllerchange`.
    (The service worker does not register in the desktop app's built-in browser, so this was not tried offline here.)
- **Lots 2b, 3b and 4b, the screens on the frame's loader** (`modules/fuel/module.js`, 23 Oct 2026, after
  `6ce25009b`): one ES module with two screens inside (Plan, Sheets) rather than two modules, so the Pilot application
  keeps one verb for fuel; the pure files are loaded with `import()` (they are plain scripts that set `window.*`, which
  works as module scripts) and only once per page. The module's style is a `<style>` inside its own element, every rule
  prefixed by `[data-module="fuel"]`, on the frame's tokens; no global sheet.
- **Writes declared on `pilot/`** (merge `record`) and not on `pilot/<trigram>/…`: a declared prefix cannot hold the
  trigram, and the example module already declares `pilot/` with the same rule; the device's own documents (OFP, last
  screen, folded blocks) go under `cache/fuel/` with the cache policy.
- **Route resolution kept small**: "ID lat lon" entries are taken as they are; otherwise each identifier of item 15 is
  asked of aerodb (`coords`), speed-level groups, `DCT`, airways and procedures left out; the distance is the sum of the
  legs, the track the departure-to-arrival initial track (as V2's quote). Distance and track can be typed when nothing
  resolves. Airway expansion belongs to maps.
- **Sheet editor**: the V2 field list (`PROFILE_FIELDS`, labels in French) with labels translated in the module
  (`FIELD_TX`, `PATH_TX`); the RPM table is read only here (it comes from imports, ChatGPT or the OFP calibration). An
  unticked box of a field never filled stays empty (no invented `false`). Sheets are written without their working keys
  (`_rowId`…), so a save does not change every RPM row of every sheet for the record-by-record merge.
- **Checked at 375 px** in `frame/index.html` served on port 8793 (static server, local transport: the test sheets stay
  in the browser's cache, nothing reaches `data/`): fictitious sheet TEST_TP, 300 NM, track 090, FL200, wind 270/30 →
  block 1,416 kg as on the bench and the V2 page, least fuel FL250 and fastest FL140 as in `test/levels.html`; a tap on
  the drawing sets FL150; speed only → a range; CSV pasted → new sheet previewed then written; a field edited →
  one line previewed. No horizontal scroll. Then on a wide screen: the first three blocks side by side.
- **Lot 4a, the sheets in pure code** (`modules/fuel/sheets.js`, 1,758 lines): 66 declarations of V2
  `flight_planner.js` copied verbatim by an extraction script (a small JavaScript lexer: strings, templates and their
  nested expressions, comments, regex literals) — CSV (simple and enriched), RPM tables, JSON, `.lnmperf` read and
  written, SimBrief OFP sheet and calibration, EUROCONTROL proposals, SimBrief type sheet, gaps filled, merge (dates,
  differences, choices, sources), ChatGPT prompts and replies. Only the V2 globals were replaced by the module's
  environment: `AIRCRAFT_PERF`, `AIRCRAFT_DB` and `AircraftCatalog` read through `aerodb.aircraft()` (perf, record,
  related, classify), `state.profiles` and `active` given by the module, texts and language by `ctx`, the prompts by
  `modules/fuel/perf_prompt.js` (now also written by `tools/build_perf_prompt.py`, so both copies stay identical).
- **Out of the module**: sheets of aircraft known only from the Landing dashboard (`_landingOnly`) belong to the
  landing module; their origin text has no estimate here.
- **Bench of the sheets** (`modules/fuel/test/sheets.html`): the same inputs passed to the V2 functions on the V2 page
  (`.lnmperf` written and read back, enriched CSV, a messy ChatGPT reply, two sheets compared, gaps filled, a sheet's
  date, its values flattened, missing fields), results kept in `sheets_v2.json` (random ids, dates and the `.lnmperf`
  creation date left out): 9/9.
- **V2 defect kept, to fix with its own test**: a ChatGPT value "2,400" (thousands separator) is read as 2.4; the copy
  keeps the V2 behaviour so the bench proves the extraction; the fix (a comma followed by exactly three digits is a
  thousands separator) comes as a separate lot.
- **Lot 2 split**: 2a (this commit) = the pure model, its bench and the module documents, independent of the frame;
  2b = the module skeleton on the frame's loader (`mount(el, ctx)` / `unmount`) with the quote screen, once the frame
  pushes its lot 3.

## 22 October 2026 — display units for speed, altitude and distance (decided by the user and the ergonomics session)

- **What**: next to "kg / lb" in the Plan screen's settings fold, three more display units: speed kt / km/h, altitude
  ft / m, distance NM / km / SM (1 kt = 1.852 km/h, 1 ft = 0.3048 m, 1 NM = 1.852 km = 1.150779 SM). Settings
  `displaySpeed`, `displayAlt`, `displayDist` live in `pilot/<trigram>/fuel.json` beside `displayUnit` and are saved by
  `saveSettings()`; defaults kt, ft, NM. Four selects on one grid row (`fu-grid3`, wraps at 390 px, no new CSS).
- **Invariant 3 kept and widened**: the model (`FuelModel`, `FuelLevels`), the current flight, `fuel.json` entries and the
  sheets stay in kt, ft, NM, ft/min and the sheet's fuel unit; conversion is the screen's, both ways. The pure
  arithmetic is `FuelModel.convertSpeed / convertAlt / convertDist` next to `convertFuel` (same behaviour: a value is
  returned unchanged when the units are equal, absent or unknown, or when it is not finite), benched in
  `test/quote.html` (conversions, exact round trips kt → km/h → kt, NM → SM → NM, ft → m → ft, km → SM → km).
  The screen has one set of helpers per quantity (`speedTxt`, `altTxt`, `distTxt`, `vsTxt` and their `Num`, `Field`,
  `Parse`, `Label` counterparts); the helper reads the setting at each call, so a label and its number cannot disagree.
- **Flight levels are kept** (FL120 = hundreds of feet, whatever the altitude unit): the level field, the decision chart's
  axis, legend, buttons and "Above FLxxx" message, the sticky result and the climb drawing's target label. The altitude
  unit applies where an altitude is a value: the climb table's altitude column, the vertical rate (ft/min, m/min), the
  level in metres in brackets next to the FL in the sticky result when the unit is not ft.
- **Rounding**: displayed values are rounded to the whole number (as before for NM, kt and ft/min); a typed value is
  converted to the model unit and rounded to 0.01 of it when the unit differs (otherwise kept as typed, as before), so
  a whole number typed in the displayed unit comes back unchanged: 100 km → 54 NM → 100 km. Proven for every whole
  number 1 to 5,000 km and SM, 1 to 1,500 km/h and 1 to 20,000 m in the bench, and on the screen (390 and 1280 px).
  A typed value is never "corrected" to a nicer NM figure: 56 km/h is stored as 30.24 kt, not 30.
- **Inventory of the Plan screen** (`grep "NM\|kt\b\|ft\b\|km"`, 73 lines): converted or labelled by the helpers —
  the distance field label and value, the wind speed field, the manual IAS and rate fields (label and parse), the top of
  descent in the sticky result, the distance column of the quote details, the climb table's IAS, rate and altitude
  columns (headers carry the unit), the climb drawing's IAS labels, the "rate under 20 ft/min" message. Kept: the
  FL texts above; fuel flow `kg/h` (a fuel unit, entry kept in kg/h as in the sheet); the fuel and time axes of the
  decision chart; the sheet editor and the preview of changes (Sheets screen: the sheet's own stored fields in
  kt, ft, NM, with the field labels of V2); `ft: null` and similar code identifiers. The ceiling is not shown as a value
  anywhere on the Plan screen, so nothing to convert.
- **Judgement calls**: the vertical speed follows the altitude unit (m/min, the unit that goes with metres on a climb
  table; m/s would hide the sub-metre values); the climb table's altitude column stays flight levels while the unit is
  ft (today's display, and flight levels are the rule) and shows metres otherwise; the fuel select's label "Unité
  affichée" became "Carburant" under a "Unités affichées" heading, as four selects need one heading rather than one
  label on the first of them; no helper for typed altitudes (the level is typed as FL, nothing else is).
- **Bug caught on the way**: a field changed and still focused fires its `change` while the unit select redraws the
  screen, which would have read its text in the new unit (100 km read as 100 SM); the unit change first validates the
  active field in the old unit.
- **Help chapter**: no V3 user manual for fuel exists yet (the help block `frame/help/` is not started); the module's
  SPEC § 9 carries the rule.
- **23 Oct 2026 — helicopters on the Sheets screen (user: "j'ai des hélicoptères en base côté V2, mais toujours pas en
  V3").**
  - **Cause**: nothing was lost in V3. The aircraft base (`aircraft_db.js`, 126 types, EC45, AS65… with their aliases) is
    read and classified (EC45: family H, category `helico`; `search('EC45')`, `search('H145')`, `search('BK117')`
    find it). The V2 screen shows, besides the sheets, every type the airline uses that has no sheet
    (`landingOnlyAircraft`: fleet, reference, missions), "perfs à renseigner", grouped by category. No helicopter has a
    sheet in the shared base (`flight_performance_database_merged.fpdb.json`: 19 sheets, none rotary), so in V2 the
    helicopters were those company types; V3's screen listed real sheets only.
  - **Fix**: the same company types (aerodb `fleetTypes()`) shown "to fill in" with "Create the sheet", and the list
    sorted by category as in V2. Bench (aerodb launcher): "Helicopters" with 11 company types (AS32, AS55, AS65, EC35,
    EC45, TIGR, EC25, GAZL, H160, NH90, PUMA), then turboprops, jets, pistons, others; "Create the sheet" on EC45 →
    new sheet "EC-145" (EC45) in the review. 375 px: no error.
  - **In passing**: the route's delayed reading wrote the "unresolved points" line of the Plan screen even when the
    Sheets screen had replaced it (TypeError at load when the device's last screen was Sheets); now written only when
    the line exists and changes.

## 24 October 2026 — opens on the Plan; compact result bar on a phone (the user's feedback on an iPhone)

- **Always open on the Plan.** `show(S.focusRoute || S.ui.view !== 'sheets' ? 'plan' : 'sheets')` reopened the Sheets
  screen when it was the last one used; the user comes to this module to change the plan or the quote, rarely to edit
  an aircraft. Now `show(ctx.query.view === 'sheets' && !focusRoute ? 'sheets' : 'plan')`: the Sheets screen opens by
  its tab or by `#fuel?view=sheets` (documented in INTEGRATION § 3). **Judgement call**: the last view is no longer
  remembered at all (`show` does not write `cache/fuel/ui.json` any more, the stale `view` key of an older file is
  dropped in memory at mount) rather than remembered and ignored: a value nobody reads is a trap. Inside a mount the
  tabs work as before; a remount (dual view, language) goes back to the Plan.
- **Result bar about half as high** (192 px → 104 px at 390 px, measured on a fictitious TEST_TP flight, route
  `XQAA XPA/F090 XPB XPC/F110 XPD XPE XPF/F070 XPG XQAB`, wind ARPEGE FL060): context on one line (nowrap,
  ellipsis, full text in `title`) written by `resultContext(q, range, short)` — short "Bloc · FL060→090→110→070 · vent
  ARPEGE FL060" / full "Carburant bloc · FL060 → FL090 → FL110 → FL070 · vent : prévision ARPEGE FL060", from new `TX`
  rows (`blockS`, `windByS`, `windRangeS`; `windShort(short)` picks the short wind texts); the figure at `--sog-h2`
  under 760 px by a container query on the module (`@container (max-width: 759px)`); three tiles on one row, label
  (`--sog-size-xs`) above value (`--sog-h3`), one line each, "Étape / Trip / Reise / Etapa", "Temps / Time / Zeit /
  Tiempo", "TOD" in the four languages, TOD's value without "avant"/"before" and the full name plus the old phrase in
  the `title`. Bar padding 8 × 12 px, tiles 3 × 8 px. The details table keeps "Délestage", "Début de descente"...
  (`TX.trip`, `TX.tod` stay). Module-scoped CSS on `.fu-result` and `.f-tiles`; the frame's primitives untouched.
- **Judgement calls**: "label and value on one line each" read as the label on one line and the value on another
  (two lines per tile, none wrapping), since label and value side by side do not hold in 110 px with "1 280 kg"; the
  compact layout applies at every width (the dual view pane is itself under 760 px), only the figure's size depends
  on the container; the "flight started … for 1 h 12" line above the context is unchanged (it adds a line only after
  the start); the wind range reads "vent inconnu" in the short form (the full form keeps "vent inconnu : fourchette").
- **Checked** (Chromium 1194, port 8803, fictitious sheet seeded through `FrameData`, 390 × 844 and 1280 × 800 dual
  view with the Map beside): bar 192 → 104 px, ellipsis at 320 px in the context line, four languages, METAR/TAF source,
  typed wind, unknown wind (range), no `pageerror`; first open Plan, after a visit to Sheets and a reload Plan, the
  tab opens Sheets, `#fuel?view=sheets` opens Sheets, `focus=route` unchanged; 44 px tabs and steps. Benches quote 58,
  levels 24, route_text 20, metar 61, winds 29, progress 14, current_flight 11 pass; `sheets.html` shows 2 failures
  (`.lnmperf` written / read back) that do not involve this change (the bench does not load `module.js`).
- **Seen, not mine**: at 390 px in Chromium the Flight step's date row (`.fu-when`, label "Date du vol (facultatif : TAF)",
  field and the two buttons) is 24 px wider than the screen (document scroll width 414, 402 in English), before and
  after this lot; to look at on the iPhone itself, where the date control differs.

## 24 October 2026 — level decision without a spike: one basis for every level (the user's bug on an iPhone)

- **The user's words**: "l'artefact de pic est un bug, qui génère de faux niveaux". Route "FL160→090→110→070", plan level
  FL160: the fuel and time curves spiked at FL160, "fastest FL155" sat right beside the spike and "least fuel FL175"
  above it. Two rows of `docs/technique/BUGS.md` (24/10), closed here.
- **Cause**: `requoteDecision` re-quoted every level as a flat flight at that level with the forecast wind at that level,
  except the plan's own, quoted with the route's steps and the plan's wind (`wind: h === levelFt ? qIn.wind : …`,
  `steps: h === levelFt ? qIn.steps : null`). A stepped route costs more than a flat flight: a spike at exactly that
  level. Measured before the fix (fictitious TEST_TP, 300 NM, ceiling 20,000 ft so the series goes by 500 ft, wind 270/30,
  route steps FL090 / FL110 / FL070): fuel 826 kg at FL155, **856 kg at FL160**, 823 kg at FL165; time 51.9, **54.1**,
  51.9 min. After: 826, **825**, 823 kg; 51.9, **51.9**, 51.9 min.
- **Decisions (relay, holding the ergonomics role)**: (1) one basis for every point of the series, the plan's level
  included (`wind: aloftMeanAt(h) || qIn.wind`, `steps: null`): no point of the curve is computed differently from its
  neighbours. (2) The plan's real quote (the route's steps, the plan's wind) becomes its own marker: a diamond
  (`fu-planpt`) on each curve at the plan's level and a legend line "Plan: FL160, 856 kg, 0:54" in the four languages,
  with a tooltip saying that the curves are a flat flight at each level; the dashed vertical "plan" line stays. Without
  steps the diamond is drawn too (consistency), smaller (radius 4 instead of 6.5). (3) "Least fuel" and "Fastest" stay the
  minima of the flat series, the "Use FLxxx" buttons are unchanged, the result bar keeps the plan's real quote. (4) The
  chart's fuel axis and its unit label use the displayed fuel unit, not `sheet.unit`.
- **How**: pure code first. `requoteDecision` left `module.js` for `FuelLevels.requoteSeries(D, quoteAt, { h, quote })`
  (`levels.js`), which rewrites the series from `quoteAt` and returns `D.plan = { h, fuel, minutes, stepped }`; the
  screen only draws. The axis: new `fuelUnitOf(unit)` (the displayed unit, else the sheet's; `fuelTxt` uses it too), and
  the chart converts the series to that unit with `FuelModel.convertFuel` before choosing its round ticks, so the
  ticks are round in the displayed unit (800 / 850 / 900 kg; 1,800 / 1,900 / 2,000 lb), not in the sheet's. The plan's
  values are included in the axes' ranges, so a stepped plan far above the curve stays on the drawing.
- **Judgement calls**: (a) the plan marker shows the **trip** fuel (`q.trip`, as the curve does), not the block; the block
  stays in the result bar. (b) No "re-scale the steps around each candidate level" (the other option of the bug row): the
  steps of a route are the pilot's own levels, scaling them per candidate level would invent routes; the flat series
  answers "which cruise level is best for this distance", the diamond shows what the actual route costs on top. (c) At the plan's level the curve takes `aloftMeanAt(h) || qIn.wind`, like every other level; with the real weather on
  that is the same forecast as the wind already written in the flight (`applyRealWind`, at the plan's level), so the flat
  point and the plan's marker differ by the steps only.
- **Checked**: benches `levels.html` (36, new: stepped route, series at FL160 = the flat quote and on the line of its
  neighbours within 1 %, FL160 between its neighbours, marker = stepped quote, minima of the flat series, no steps →
  marker on the curve, no quote → no marker, and a control showing that the former basis fails the same criterion) and
  `quote.html` (58) pass. Screen (Chromium 1194, port 8814, 390 x 844 and 1280 x 800, `FrameData` seeding of TEST_TP and
  a flight on "XQAA XPA/F090 XPB XPC/F110 XPD XPE XPF/F070 XPG XQAB" at FL160): no spike, two diamonds and the
  legend line "Plan: FL160, 856 kg, 0:54", axis "kg" with 800 / 850 / 900, then "lb" with 1,800 / 1,900 / 2,000 and
  "Plan: FL160, 1,888 lb, 0:54" when the display unit is lb; no `pageerror`, no horizontal scroll.

## 24 October 2026 — the first tab is called "Quote" (the user, through the relay)

- **What**: the module's first tab, "Préparer / Plan / Planen / Preparar" (`TX.plan`), becomes "Devis / Quote / Berechnung /
  Cálculo", because "Préparer" now also names the frame's bottom tab (two things with one name on the same screen). Also
  changed: the "No OFP on this device" message (it named the tab), the comments naming "écran Préparer", the opening
  sentence of the help in four languages (the screen opens on the "Quote" tab, the sheets on the "Sheets" tab), SPEC § 9,
  INTEGRATION. The screen's concept keeps its name "Plan screen" in the documents (history in this log untouched).
- **Judgement call**: step 4 of the plan is already called "Quote / Devis / Kalkulation / Cálculo" (de "Kalkulation"
  there, "Berechnung" for the tab, as decided); a tab and a step with the same name in fr, en and es is a small
  ambiguity (the tab holds the five steps, step 4 is one of them), reported to the ergonomics session.
- **Checked**: tab labels read on the screen in the four languages (see the report of the lot).

- **24 Oct 2026 — `winds.js samples` across the date line** (lot of the maps session, relay cloud; the only change in fuel). The
  intermediate places were `a.lon + (p.lon − a.lon) × f` on raw longitudes: from UHMA (177.7°) to PAOM (−165.4°) they went
  round the world and the winds aloft were read there. `samples` now unrolls the points (`unwrapLons`, `frame/lib/geo.js`) and
  returns each place wrapped (`wrapLon`, except a longitude already in [-180, 180[, kept as written: no float noise on an
  ordinary route; the points keep the value written in the flight). `meta.files` lists `frame/lib/geo.js`. Bench `test/winds.html`
  gained 7 checks (count, range, short arc, monotonic, ends as requested, reverse direction, ordinary route).

## 24 October 2026 — the flight date belongs to the shared flight (relay cloud; user: "prévoir un slider « date du vol »… utiliser au max les données gratuites")

- **What**: the module's "Flight date" field (`wxdate`, `weather.when`, quick buttons "+30" / "Now") now writes
  `current_flight.planned_at`, ISO 8601 UTC, optional (absent or `null` = now; schema number and merge rule unchanged:
  `planned_at` is in `FUEL_FIELDS`, `frame/lib/current_flight.js`). **One value**: `planned_at` is the truth;
  `weather.when` stays as its copy in the device's local time (the datetime-local field's format, and what Atmosphere reads
  until its session reads `planned_at`), set together by `setPlanned` and brought back in line by `syncPlanned` whenever a flight is
  read (mount, watch, completion): `planned_at` wins, a flight written before it gets its `planned_at` from `weather.when`.
  Reading from another device changes the field, the aerodromes' weather and the winds aloft (`whenChanged`).
- **Label**: "Date du vol / Flight date / Flugdatum / Fecha del vuelo" (the "(optional: TAF)" is gone: the date now also drives
  the winds aloft and the Map); the field's tooltip and the manual say that the quote's weather and the Map are read at this date.
- **Already the case, now documented**: the aerodromes' weather (TAF chosen by `WX.station(…, wxWhen())`) and the winds and
  temperatures aloft (`aloftKey`, `aloftFetch`: the forecast hour nearest to it) read `wxWhen()`, which now reads
  `planned_at`. Found on the way: a date **typed** in the field refreshed the display of the aerodromes only, without reading
  the forecasts again for the new hour (only "+30" / "Now" did); both now go through `whenChanged` (700 ms of calm, then the
  weather, the winds aloft and the quote).
- **Start**: "Start the flight" still redoes everything for now: it sets `planned_at` to `null` (as it emptied `weather.when`).
  A started flight is read from `started.at`.
- **ETA of the Map for a flight that is not started** (SPEC § 12, INTEGRATION § 3): fuel writes `progress = { at, eta }` from
  `planned_at` (the timeline counted from it as a started flight's from `started.at`: `progressPlan` shared by `progressCalc` and
  `plannedEtas`), with `plannedPos`, `fuelRemainingKg`, `remainingNm`, `phase` at `null`; the Map (`withEta`, one condition) draws the
  labels also when the flight is not started, if the last ETA is still in the future. **Judgement calls**: (a) the Map does not
  compute times itself, it draws what fuel wrote (one calculation, same function as the started flight's); (b) a flight without a date
  has no ETA (now is not a date to promise, it would drift), and so has a flight whose arrival is past — no ETA for a flight date
  forgotten in the past, which would show yesterday's times on the map after a report; (c) the date of a finished flight is not
  cleared by fuel (report writes `started`, not `planned_at`): it is the pilot's to clear with "Now", reported.
- **F4 (width, known failure fixed)**: the date row overflowed at 390 px (414 measured: the label as a flex item kept its
  `min-content`, the date input and the two buttons side by side). `min-width:0` on the field, `flex-wrap` on the row (input
  first at `flex:1 1 11em`, the 44 px buttons below when the room is short): no element beyond `innerWidth` at 360 and 390 px in
  the five designs (case F4 passes; it was listed in `tests/v3/cases/known_failures.py`, removed).
- **F5 (step name, known failure fixed)**: step 4 of the plan is renamed "Résultat / Result / Ergebnis / Resultado" (what it
  holds: the result bar, the level decision, the density altitude, "Open in", the details); "Devis" stays the first tab's
  name only. Manual in four languages, SPEC § 9 and the comments updated. Closes the "Judgement call" of the entry above.
- **Atmosphere**: its code is not touched; INTEGRATION § 3 carries the sentence its session reads ("the slider's origin is
  `planned_at` of the current flight").
- **Checked**: see the report of the lot (suite `--changed`, Playwright at 390 and 360 in the five designs, smoke).

- **30 Oct 2026 — R-F4b, the ends of the procedures computed once** (refactoring § 10.33, Simplification's decision (a)–(d)):
  `PR.endsOf(procs, points, { dep, arr })` gives the SID's exit and the arrival's entry to both the route text (`procsToText`,
  `RT.withProcedures` still decides whether to write them) and Auto, which first brings the text up to date; the exit and the
  STAR's entry are then placed points of the text for Auto (`knownPoints` lends them their record's position when the base lacks
  them; the field's own reading, `resolveRoute`, keeps such a word as before), so
  Auto adds only the start of an approach chosen without a STAR (a generated word, as before: the approach is not in a flight
  plan). `CF.routingChain` is removed (BUGS SOG: no other caller). **A wanted fix, not a regression**: with a point of the SID
  already in the text but not its exit, Auto inserted the exit right after the departure and routed backwards (LFBO EXIT MIDPT…)
  while the text joined at the common point — two rules for one fact; the text's wins. Bench `procedures.html` (endsOf).

- **30 Oct 2026 — R-F4c, one writer of the route text** (refactoring § 10.33; BUGS SOG agreed: « one ICAO form for the same route,
  wherever it was written »): `RT.textFromPoints` (the Map's edit, Fuel's `routeEdited`) builds its tokens and writes them through
  `textFromTokens({ dct: true })`; a kept airway stays an airway, two points that follow each other with nothing between them get
  « DCT », as in Fuel's field. Visible on the Map only (Fuel normalised the text right after anyway). The old bench
  `modules/fuel/test/route_text.html`, run by no case, is merged into `frame/lib/test/route_text.html` (F69), on invented points.

- **30 Oct 2026 — R-F5, one completion list** (refactoring § 10.33): `modules/fuel/suggest.js` `createSuggestList(o)` holds the list
  once — drawing under the field, ↑ ↓ Enter Esc, tap, closed on blur, the pick handed back as an `input` event, the last request
  only. The aerodrome fields (`adnames.js`: aerodb.find, aerodromes with a four-character code, the code written in the field) and
  the route field (`routecomplete.js`: procedure names, nearby airways, points, the word written at the cursor) keep their sources
  and their `write`. The DOM is unchanged (`[data-adsug] [data-code]`, `fu-sug-n`; `[data-rtsug] [data-token]`, `fu-rtsug-n`).
  Cases F44–F47, F75.

- **30 Oct 2026 — R-F6, one state for the procedure card's sides** (refactoring § 10.33): in `procedures.js`, `wantFocus` and
  `openSide` become one object `cardState = { open, focus }` (the side unfolded; the side whose first list takes the focus once
  drawn, emptied when given); in `module.js`, `S.focusArr` and `S.focusRoute` become one `S.focus`, what the address asked at mount
  (`'route' | 'dep' | 'arr' | ''`). Same behaviour (F41, F63, F72).

- **30 Oct 2026 — the SPEC as a state, part 3a** (refactoring § 10.33; Simplification: sections in order, each rule cites its case or
  says « no case », dates and readings here). Sections 1 to 12 in order (10, 11, 12 came before 6); the header lists the files as they
  are (`sheets.js` left Fuel for aerodb; `procedures.js`, `adnames.js`, `routecomplete.js`, `suggest.js` and the shared `frame/lib/`
  files were missing); § 5 says Fuel reads the sheets and never writes them (the V2 `planner/` file is aerodb's); § 8 is aerodb's
  `aircraft().lib` as Fuel's quote reads it; § 10 and § 11 keep Fuel's rules and point at the frame's weather layer for its sources,
  models, cells and call count (frame INTEGRATION § 14); § 11's level of a place is the profile's altitude (F29), not the plan's
  level then the steps' as the old text said; the dates, lots and readings left (lot 3, lot 4, lot C, lot F, lot H, « 23 / 24 /
  28 Oct 2026 », « rectified by the user »), their entries being here already. New case F80 runs the pure benches the sections cite.
  **No case** (code, but no check; to write when one of them moves): the corridor of the weather card, the card's order and folding,
  the surface-wind mean of « Real weather », the « forecast loading » state, the aloft table and the atmosphere drawing, the line of
  what changed at the start, the « Planned progress » card, the redraw on a change written elsewhere, invariants 2 and 5 (rules of
  the repository). § 9 follows in part 3b.

- **30 Oct 2026 — the SPEC as a state, part 3b: § 9 by screen and step** (refactoring § 10.33). The old § 9 was one list in the order
  things arrived (lot G, « block 0 » before 1 to 5, dated paragraphs, « second / fourth reading »); it is now 9.1 the five steps, 9.2
  Flight, 9.3 Route, 9.4 the procedure card, 9.5 Weather, 9.6 Result, 9.7 Departure, 9.8 Sheets, each rule with its case. Every F case
  is cited at least once. Where each old paragraph went: the screens and the opening → § 9 and 9.1 (F1, F5, F17); names and completion
  → 9.2 (F44–F48; « the field takes four characters » dropped: the field is a search since 29 Oct, F48); plan in five steps → 9.1;
  flight date and past date → 9.2 (F6, F43); the simulator export → 9.7 (F60, F61; the direct send to X-Plane's `Output/FMS plans`
  stays a debt, see 29 Oct); « block 0 » (the procedure card) → 9.4, split into folded line, secondary line, grid, lists, runways and
  wind, a choice and its conflicts, approaches, reading on demand, Source, Sur la carte, the quote on the procedures path, after the
  start; « Load my OFP replaces the choice » → 9.3, as F19 checks it (fills only the sides not chosen); aircraft → 9.2; route, points,
  OFP → 9.3; completion, groups, fold, text as a view, typed airway, Auto → 9.3 / 9.4; level and wind, density altitude → 9.5 / 9.6;
  level decision, result, Open in, details, units → 9.6; Sheets → 9.8; writes and phone → § 9 and § 4. Dropped as no longer true: « no
  sheet carries `maxCrosswindKt` » (Maintenance edits it), « no SID / STAR » among Auto's limits (it routes from the SID's exit), the
  `compatible(route)` axis (the Map's, frame INTEGRATION). Left to this log: the old names of the tabs, « star et sid sont route », « c'est
  moisi », `depPassed`, the 190 px result bar of before (now about 100 px at 390 px), V2's `mission_routing.js` as the source of Auto's
  limits. **No case** (debts): the ✓ marks of the steps, « Show the map », the aircraft line and its search, the points list's editing,
  « Cancel the start », the ISA proposal, the density altitude chart, the decision drawing, « Open in », the details, the climb
  instructions and the settings fold, Auto's limits.

- **30 Oct 2026 — debts « no case », first: « Cancel the start » is F81** (Simplification's order: a flight state that, broken, leaves a
  flight started with no way back). The question, « No » changes nothing, « Yes » writes `started = null` and `progress = null` (null,
  not removed), « Start the flight » offered again. The code does what the SPEC says: no gap.

- **30 Oct 2026 — debts « no case », second: the surface-wind mean of « Real weather »** (`weather.js` `routeWind`), four checks in
  the METAR bench (F80): the same wind at both ends, each leg weighted by its length, opposite winds cancel, one aerodrome or a
  variable wind gives no mean. **A gap found, not fixed** (Simplification's rule: said here, asked before fixing): a missing direction
  (`wdir: null`) is read as 0° — `Number.isFinite(+null)` is true — so `routeWind` returns a mean (284° / 10 kt for null/5 kt and
  270°/20 kt) where its comment says « null s'il manque un vent », and the screen's filter (`wxStations` … `Number.isFinite(+x.st.wdir)`)
  lets such a station through the same way. The fix would test `w.wdir != null` (and the same in the filter): a mean drawn from fewer
  aerodromes, or none, for a METAR without a wind group.

- **30 Oct 2026 — the missing wind direction, fixed** (the gap of the entry below; Simplification's rule): `weather.js` `hasWind(st)`
  — a direction and a speed read, null / absent / empty not taken for 0 — is the one test of `routeWind` and of the screen's filter. A
  station without direction leaves the mean, which comes from the others (the source line names those kept); both without direction:
  no mean; 00000KT stays a direction (0°, 0 kt, no weight); VRB unchanged. Three checks in the METAR bench (F80). The parser is not
  touched.

- **30 Oct 2026 — debts « no case », third: the weather corridor is F82** (invented aerodromes XQAA… beside the seeded route): within
  10 NM, sorted along the route; 30 NM off left out until the radius is 50 NM; an aerodrome without METAR left out; two shown, three
  folded under « 3 terrains le long de la route ». The code does what the SPEC says: no gap. The other debts stay debts (Simplification:
  density altitude, « Open in », the decision drawing, the steps' ✓, « Show the map »).

## Inventaire du 30/10 : à refondre

Read-only inventory (Features SOG, 30 Oct, for the user's challenge « supprimer les faire et défaire, le code mort, les
empilages »), modules/fuel and frame/lib (procedures, wind, routing, route_text, fms, adnames, current_flight, flight_path) from
802e6856f to 40f834eb7 (24 commits). Per zone: history, what is left doubled or dead, the target in one sentence. Nothing changes here.

**1. The Map's return, keys** (`module.js` mount, `procedures.js` propose / applyProposal). d4f683475 one key per trip (`rwy sid
star trans app appTrans`) → fe3d33c5c wait for the full screen → 25b887349 several keys, `apptrans`, `trans` dropped. Left: `admit`
still maps `trans` / `appTrans` keys no longer consumed; four write paths for one side (lists `choose`, quiet `choose` of the
proposal, `applyOfp`, `textToProcs`). Target: one `writeSide(side, values, why)` used by the four, the change line said once there.

**2. Route text and Auto** (`module.js` routePoints / resolveRoute / autoAirways / writeAuto / procsToText / textToProcs;
`route_text.js`; `routing.js`; `flight_path.js` routingChain). Auto 25 Oct → routingChain (SID end inserted, 29 Oct) →
5a374c189 provenance, exit after the SID name, rejections → d34ad04fb typed airway checked, `along` → 79993b1ea text as a view
(withProcedures writes the exit) and Auto turning an exit word into a point → 1bade3bc8 `joiningAirway`. Left: the SID exit enters
three ways (CF.routingChain in Auto, RT.withProcedures in the text, expandedPath's join in the drawing); intermediate airway nodes
two ways (routePoints copies kept `r.points` between two points; `RG.along` for a typed airway) plus Auto's `pend` re-attachment;
two text writers (`textFromPoints` for the Map's edit, no DCT; `textFromTokens({ dct })` in Fuel); routePoints (~200 lines) reads,
detects airways, validates and smooths levels; autoAirways (~250 lines) filters provenance, inserts, routes, rejects and writes.
Target: one pure `routeModel(text, base)` in frame/lib (tokens → pinned points, typed airways by `along`, procedures by name) and
one `routeText(model)`; Auto = routing over the pinned legs of that model; routingChain and the chain copy removed.

**3. Procedures and transitions** (`frame/lib/procedures.js`, fuel `procedures.js`). conflictsOf / orderProcedures (⚠, § 10.23)
→ compatible (filter, § 10.30) → transitionsOf (same name) → appChoices (entries feeding a final) → isAppTransition (SIA segments,
e5a97c23d) → labelOf, transitionLabelOf, summaryOf. Left: two compatibility rules written twice (runway, STAR ↔ approach: marks in
conflictsOf, filters in compatible); three notions of an approach transition in appChoices, and its « no final recognised »
fallback is unreachable since entries that never reach a runway are segments; five name renderers (PR.nameOf, labelOf, summaryOf's
`name`, Fuel's `procLabel` and `nameOfId`); flight_path.js still re-exports conflictsOf / orderProcedures « for the Map », which
imports procedures.js directly: dead. Target: `compatible` the only rule (a mark = not compatible, with its reason),
`approachModel(apps)` → { finals, transitionsOf } with one notion, `labelOf` the only renderer.

**4. Wind** (`wind.js`, fuel `weather.js`, fuel `procedures.js`, maps `procs.js`). bf5599e21 components → 25b887349 label (where it
comes from) → 094e7a891 arrows reversed (where it blows), severity. Left: `weather.js runwayWind` (the weather card's main-runway
components, own maths and texts) beside `components`; the runway's true axis computed twice (Fuel `runwayWind`: record `true`, else
qfu + magVar; the Map's `runwayBearing`). Target: `wind.runwayAxis(rec, magVar)`, the weather card on components / label / severity.

**5. Procedure card** (fuel `procedures.js`, `module.js`). 636a05179 rows before the registry → struct / in-place patch → summary
in the title (b7cf7bc5a) → fold (61948bfb3) → point-list groups (512902c66). Left: focus and fold state in four flags over two
files (`wantFocus`, `openSide`, `S.focusArr`, `S.focusRoute`); the group hues copied from the Map's palette. Target: one side
state { open, focus } in procedures.js; the procedure hues as design tokens shared with the Map.

**6. Names and completion** (`adnames.js` ×2, `routecomplete.js`). 842ac149b names + completion → 26d47f149 search field →
1e36c7570 the rule in frame/lib → 40f834eb7 route completion. Left: two completion lists with the same list / keyboard / tap /
blur code (~120 lines each). Target: one completion component, sources injected.

**7. Export** (`fms.js`). 99d28acd0, d18a739b4: nothing doubled.

**8. Cases and docs.** F28 rewritten three times, F41 and F63 overlap (one key, several keys), F8 and F67 overlap (Auto, then
idempotent Auto); fuel SPEC's procedures paragraph is one line of « since § x » additions; twenty DECISIONS entries on 30 Oct.
Target: the SPEC's procedures and route sections rewritten as the current state; F41 into F63, F8 into F67.

**Order proposed** (after the stabilisation): 4 (small), 3 with its benches (the rules the Map and Fuel share), then 2 on top of
3 (the biggest, cases F8 F28 F67 F68 F70 F74 as the net), 1 inside 2, then 5 and 6, docs and cases last. One commit per zone,
--touched before, the full noreg after.
- **1 Nov 2026 — a new device never waits without end** (a pilot enrolled by link + token: « bloqué sur la page ROUTE, aucun bouton
  ne fonctionne »; reproduced, case F84): with the GitLab API not answering, `ctx.aerodb.aircraft()` never resolved, and the second half
  of the mount awaited it **together with** the current flight of a new device before freeing the screen — the body stayed `inert`
  forever, and « Chargement du vol… » was written only in the Result (step 4), invisible from the step Route. Now: the current flight
  is awaited on its own, `FLIGHT_WAIT_MS` (4 s) at most, the wait said above the step (`[data-wait]`); past it the screen is free on an
  empty flight, said with the link to Settings, and the saved flight is taken by the follow of the current flight when it arrives (its
  merge as for any write from elsewhere). The registry and the quote settings are awaited `REFS_WAIT_MS` (8 s) and `FLIGHT_WAIT_MS` at
  most; a registry that never comes leaves no sheet (« Aucun appareil », « Base des aéronefs indisponible » in the search) instead of
  an endless « Chargement… », and a change of aerodb reads it again. The late line has no case (in the suite the store answers a new
  device's first read of the flight at once). `aircraft()` itself unbounded: reported to AeroDB.
- **1 Nov 2026 — a link button paints nothing and keeps its line** (BUGS SOG, the user's capture: « Lire les procédures de LFRS »
  covering the bottom of « Arrivée LFRS Nantes Atlantique »): `.fu-procmeta .fu-linkbtn` had `margin:-10px 0`, so its 44 px box rose
  over the title, and `.fu-linkbtn` cleared the background but not the design's `--sog-btn-shadow` (Aqua paints it). Now no negative
  margin (the meta line takes the height of its target) and no background, shadow nor border in any state. Case F14 (tokens painted
  red for the check, the box below the title).
- **1 Nov 2026 — « Nouveau vol », and a new pair of aerodromes clears the old flight** (the user: after LFST → LFBO, a KSET → KDOV kept
  the route of France, and slowness; Simplification's two rules, the ergonomics session accepting my counter-proposal on the second).
  « Nouveau vol » at the head of the screen (`#fuel?new=1` too): a question when the flight carries something or is started, then the
  flight emptied (departure, arrival, route, procedures, level, OFP, quote, start, mission), the aircraft kept (a choice of the device,
  not of the flight). An aerodrome changed for one more than `NEW_PAIR_NM` (150 NM) away, or both ends changed since the route was
  written (`S.routeEnds`, set when the flight is read, taken from elsewhere, typed, or from an OFP or a mission), is a new pair: route
  text and points, procedures, OFP cleared, said in one line; nearer (LFBO → LFBP, a correction) the old behaviour stays (replaced in
  the text, that side's procedures removed). Objection kept: clearing at every change would break a correction. Case F86 (near, far, «
  Nouveau vol »); the « both ends » rule has no case (the seeded base has no near pair on both sides). The slowness: the route of France
  no longer survives in the flight; what aerodb keeps in memory per zone and what the Map keeps in its layers are reported to AeroDB and
  BUGS SOG.

- **2 Nov 2026 — the data read as written by any pilot** (security audit line 157): since § 10.36 (one project token per pilot, push on main) every file of data/ — `airline/fleet.json`, `aircraft/sheets/`, `missions/`, `airline/settings.json` — is read as written by any pilot: numbers bounded, keys by own(), texts through esc, never a path or an address taken as it is, an unreadable file said and ignored. Checked at every new reader. Here: the mission door reads the
  registry through `readRegistry` (paths made safe, N1) and the mission through the tolerant reader; the sheets come through aerodb.
- **5 Nov 2026 — the MSFS PLN checked against the SDK, not against a real file** (SOG-0017, 0018): no real `.pln` on the
  workstation; the MSFS 2020 SDK page « Flight Plan Definitions » read (5 Nov): AppVersionMajor « 10 or greater », its sample
  10 / 61472 (what the user asked), DepartureName and DestinationName required. The 2020 export now writes 10 / 61472 and always both
  names (the ICAO code when the name is unknown); bench F60 checks the elements the SDK says required. MSFS 2024: the SDK page could
  not be read (404) and no 2024 file exists here: the 2024 export (12 / 282174, procedures on the aerodrome waypoints, no EFB
  blocks) is NOT verified; the EFB blocks the user asks for wait for a real 2024 file.

- **5 Nov 2026 — R-F4: one writer of the route and the level** (lot A, SOG-0004 / 0013, the ergonomics session's go). Two modules write
  `route` and `level` of `pilot/<tri>/current_flight.json` (Fuel, the Map) and each kept a copy it wrote back whole: a gesture of the
  other was undone (an old plan coming back between screens, 0013). Now `frame/lib/current_flight.js` gives `routeBase(rec)`,
  `changesOf(base, mine)`, `applyChanges(stored, ch)` and `setRoute(data, path, ch, { by })` (reads, applies, writes; no DOM): a writer
  writes only the route keys and the level it changed since it last read the record. Fuel: `S.base` set when it reads the record,
  `writeFlight` merges its other fields as before and route / level through `applyChanges`; its writes queued (two overlapping
  writes re-read the same old state: F7 with slow reads); a record taken from elsewhere keeps Fuel's unwritten changes on top (F88).
  The frame only writes `progress`: Fuel never takes a route or a level from a record `by: 'frame'`, and a record the frame wrote last
  gets Fuel's route back. Found on the way, in `frame/app.js` (V3 Frame's file, told): the progress writer re-wrote a record read
  before its awaits, bringing back an old route on a started flight; it now re-reads just before writing. The Map's `saveRoute`
  (modules/maps/edit.js) is BUGS SOG's to switch to `setRoute`. Cases F88 (two writers, on the record), F89 (side by side, the Map
  reads the point level and the plan level again: 0004 not reproduced in a plain sequence, the race was the cause); bench
  `modules/fuel/test/current_flight.html` (F80). The route signature frozen after the start ignores the points of the chosen
  procedures (0012 lets a route name take a procedure's position: choosing a procedure after the start rewrites the legs only; F16).
- **5 Nov 2026 — lot A, route resolution** (SOG-0012, 0019, 0024). 0012: the points of the chosen procedures are a fallback of the
  route text after aerodb (BEPAN of BEPA4E); a name still unknown near an aerodrome around which the base has no published point
  says the zone is missing (F87; the Irish points wait for an eAIP reader, D4). 0019: the A34 was in the base and `along()` reads
  both ways; the cause was `textFromPoints`, which wrote an airway's nodes as DCT points as soon as a point was edited (F69, checked
  on the user's base read-only: « SITET A34 LGL A34 BOBSA » stays). 0024: « Cartes » opens the aerodrome's official charts (SIA eAIP
  at AD 2.24, EAD Basic, else « source inconnue ») instead of the coded-data tables (F42).
- **5 Nov 2026 — lot A, the rest** (the ergonomics session's decisions): 0020 — the « 5 min of flight » was the plan above the points'
  levels (36 min of climb for 9 of cruise on 370 NM with the S210): one line beside the level and « Aligner les points sur le plan »
  (removes the points' levels), nothing modal (F91). 0003 — a level forced on a point of a chosen procedure (level only: a published
  speed comes from the data) is kept in `route.constraints` (fix → ft, a key of its own: `route.procedures` is normalised by
  `flight_path.js`), applied by Fuel to the flown path (`fpNow`, an « at » constraint in place of the published one), so the vertical
  path and the Map follow it; refused and said above the sheet's ceiling or when the gradient to reach it exceeds the sheet's by a
  third (400 ft/NM without a sheet) (F92). 0021 — the selection by runway was right (the user's LFPO file, read-only, offers BOBSA 9E
  RW07 for the 07); the defect was the other order: a STAR chosen first takes its first record (RW02) and its runway, and a runway
  chosen next kept that record; now the sibling record of the runway replaces it (F90, counter-test: without, RW02 stays).
- **6 Nov 2026 — lot of the 6th (bugs only), the ergonomics session's decisions**: SOG-0034 — not reproduced on 94849e74b by Fuel's
  own gestures (field filled or typed key by key then Enter, « Nouveau vol », STAR chosen and cleared, route typed, Auto, reload: the
  old departure never came back); what the user saw (« aucune route entre EIDW et LFLL » with LFPO as ADEP) is a text still starting
  with the old departure, which any writer could leave (before lot A the Map and the frame wrote their whole copy of the route).
  The fix is at the one reader of the text, `routeModel`: an aerodrome at the head that is not the departure, at the end that is not
  the arrival, or the departure / arrival repeated inside, is never a point (SOG-0033 with it); four-letter codes only, so a navaid or
  fix a base files among aerodromes is never dropped; another aerodrome inside stays (VFR). Counter-test F93 on 94849e74b: the list
  read ['LFZZ', 'LFRS']. SOG-0035 — the list showed the resolved points only: a name without position vanished from it while the
  text kept it; now it is a row at its place with its reason (F94; counter-test: no row). SOG-0031 — « Cartes » takes aerodb's
  `chartsUrl(icao)` alone; the module's composition (eAIP AD 2.24, EAD Basic, « source inconnue ») is removed (F42; counter-test:
  the old link carried `#LFML-AD-2.24`).
- **6 Nov 2026 — « Carte » per chosen procedure** (SOG-0045, V3 spec § 10.39, the ergonomics session's design): the screen ships
  before aerodb's `chartUrl(proc)` and feature-detects it, so nothing changes until the function exists. Challenged on « else the
  aerodrome page »: a side with a runway whose chart aerodb does not know and a SID it does know would otherwise lose the aerodrome
  page (its ADC, its VAC), so « Cartes » stays as long as one choice has no known chart; a side whose every choice has its chart shows
  the « Carte » links alone. The runway is asked as `{ icao, kind: 'RWY', id, runways }` (no record exists for it); labels « Carte
  13R », « Carte SID »… keep the line short in four languages. F95; counter-test on 5fde0b1cc (procedures.js of the base, texts kept):
  no « Carte » link, the case fails on « the two charts of the departure ».
- **6 Nov 2026 — « Source » says the rows of the RPM table it read** (SOG-0028, V3 spec § 10.37 C): the interpolation between two
  altitudes and within a curve already existed (`FlightPerfModel.mapAt`, `interpRange`); `mapUsed` only reads which rows framed the
  cruise rpm and the level, by the same rule, so no figure moves for any sheet (with or without altitudes). F96; counter-test on
  b6c95e829 (model.js of the base): the line ends at « table régime / débit de la fiche ».
- **6 Nov 2026 — an RPM table that does not frame the rpm is not read** (SOG-0053, the user: « le carbu et les courbes que je mets à
  jour sont toujours mauvais, les calculs de vol toujours mauvais »). Traced read-only on the user's data (6 Nov): every sheet and its
  fpdb mirror are equal (no write lost, no V2 overwrite); the S210 sheet types 7300 lb/h at 7250 rpm, but its table has one row with a
  flow (6700 rpm → 11 500 lb/h, the others empty) and `interpRange` clamped to it: the quote flew 11 500 lb/h whatever the cruise flow
  typed. The TBM9 sheet, a row « 100 » (N1 %) against 2000 rpm, flew 429.9 instead of 400 lb/h. `tableAt` reads the table only when
  two rows frame the rpm or one is at it; else the flow typed. Sheets whose table frames the rpm compute as before. F97; counter-test
  on b7e6986ca (model.js of the base): « table … (7250 U/min, Zeile 6700 U/min) ».
- **6 Nov 2026 — « débit de ce vol » in the unit of the quote** (SOG-0059, the user: « la case débit de ce vol prend sa valeur en
  kg/h, ou en unité sélectionnée ? »). The field said and read kg/h whatever the unit chosen; the user's settings (read-only, 6 Nov)
  hold the unit lb and an entry 6000 for the FA50 estimate, flown as 6000 kg/h. The field is now typed in the unit of the quote, its
  label says it, the value is kept in kg/h (the key of always: no migration) through `fuel_units.js`. The « 585 kg for 45 min »
  was not reproduced with the S210 sheet itself (a 370 NM, 59 min probe flew 7427 lb, the table's 25000 ft curve); the flight on
  the user's device at 16:59 was the FA50 estimate. F99; counter-test on 8e89affe7: the label reads « (kg/h, … ».
- **9 Nov 2026 — the quote settings head the Result step** (SOG-0059 (2), the user: « le bloc réglage du devis est pertinent, mais
  invisible »): moved from the last fold to the first, still folded, its title saying the unit (« · lb/h ») so the unit is read
  without opening it; no new card. F100; counter-test on 8baeb0b2d: the first fold was « Densité-altitude ».
- **9 Nov 2026 — the aircraft said on the result bar** (SOG-0060, the user: « apparemment, j'ai planifié un vol en F50 ? Où est-ce
  écrit !? »): the aircraft was only on the step Flight. It now opens the context line of the bar seen at every step, the estimate
  said when no sheet serves, as a button to the choice. A line of its own made the bar 148 px high at 390 px (F2 red): it stays on
  the context line (one line, ellipsis). F101; counter-test on cc97b1e5d: no aircraft line.
- **9 Nov 2026 — one aircraft search, on the step Flight and the Sheets view** (SOG-0060 (b)): the Sheets view reuses the step's
  field and rows as they are (same `data-k="acsearch"` and `data-acres`, so `acResults` and `pickAircraft` serve both, no copy);
  `pickAircraft` no longer assumes the step's panel. F103.
- **9 Nov 2026 — the climb rpm said in the title of the climb instructions** (SOG-0061, the user: « les gaz impliquent directement
  les RPMs. « full » = 8000+. on a les yeux rivés sur les rpms »): the target is the sheet's `climb.rpmNominal` (filled by hand or
  from the measured climb of « Proposer depuis les mesures »), never computed; in the fold's title so it is read without opening it.
  F104.
- **9 Nov 2026 — one label / value grid on the Weather card and the quote settings** (SOG-0058, the ergonomics session's criteria;
  the user: « les cases ne sont pas alignées »): measured at 390 (probe screenshots), « Contingence (%) » took two lines and « Couloir
  météo (NM de part et d'autre) » three, so their fields sat lower than their neighbours'. CSS only (`.fu-pairs`, the label a grid of
  two columns); the cards « carbu et opération » of the note are read as these two (the fields of the quote and of the flight's
  weather); the step Flight's aerodrome fields keep their own row (their name line under the code). F105.
- **9 Nov 2026 — the current airline's fleet first** (V3 spec § 10.38 step 1, the ergonomics session's lot): read through
  `FrameData.airline()` (the frame's documented API; `ctx.airline` carries no fleet). aerodb's registry still reads
  `airline/fleet.json` only (the airline of today): after the migration it does not know `airline/<code>/fleet.json`, so Fuel makes
  the rows of the fleet's registrations itself; the registry's reading of the current airline is AeroDB's (said to the ergonomics
  session). F106.
- **9 Nov 2026 — the « Auto » level is a choice in the level decision's series** (SOG-0056, V3 spec § 10.37 D): the series of
  the level decision is already quoted like the plan at every level (`requoteSeries`), so « Auto » filters it (semicircular rule,
  bounds) and takes the least fuel, ties within 2 % to the lower; no second model, no loop of quotes. The track is the route's
  `trackDeg` (true track: no magnetic variation applied, said). A new level re-draws once, at most twice in a row, so a wind read
  at the new level can never make the level oscillate. The flight carries `level.auto` (a typed level writes `{ ft }` as before).
  F107; counter-test on d8defe46b: no button.
- **9 Nov 2026 — the fuel unit on the result bar** (SOG-0074, the user: « afficher [l'unité] globalement sur le header ? »; the frame's
  header carries no module data): right after the aircraft on the context line, so the ellipsis of a phone never hides it. F108.
- **9 Nov 2026 — the route engine of the launcher on the Route step** (SOG-0080 / SOG-0081, the ergonomics session's design inspired by
  RouteSim's layout): two buttons, a list of routes, « Prendre », red segments. Deviation from the design, said: in a wide module Fuel has
  no rail of steps to give way (from 900 px every step is shown, without the step bar), so the routes are a list under the route field at
  every width rather than a left band or a sheet; to reconsider with a layout lot. The engine's answer is normalised in one function so
  that AeroDB's contract, posted after this lot, costs one change. F109 (a fake launcher); counter-test on bc39efbb3: no buttons.
- **9 Nov 2026 — the route engine in the form of the Fuel screen** (SOG-0081): AeroDB answers `route/compute` in two forms, the
  engine's (`mode`, `plan`) and the screen's (`action`, `alternatives`, `segments`). The screen takes the second: the kind of a reason
  (RAD, ceiling…) and the name of a route are read from the engine's own French texts by the launcher, next to the engine and tested
  against it (K106), instead of guessed by the page from the same texts; `normalize` only bounds. One mapping, on the side that knows
  the texts. F109's fake launcher answers in that form; counter-test on 4c04527ab (the engine's form): « two faulty segments red »
  never true.
- **9 Nov 2026 — no RAD: a link to Data, not an import in Fuel** (SOG-0125): the RAD and the FRA points are a data source like the
  others, imported where the others are (Maintenance › Données). Fuel says « Aucun RAD importé » with a link whose address names the
  source by its catalogue id (`source=eurocontrol_rad`), so that the Data screen, not Fuel, decides where its line is. The launcher's
  English message (« … (job route/import-rad) ») is not shown: it names a job, not a place. F110; counter-test on ffafaade4: no link.
- **9 Nov 2026 — « ⇄ » on the step Flight; the aerodrome field stays in Fuel for now** (SOG-0127): the ergonomics session asked for one
  aerodrome field in the frame, the same everywhere. Fuel already had three of its four behaviours (from two characters, seven at most,
  the name under the field: `adnames.js` + `suggest.js`, F44–F46); only « ⇄ » was missing, added here (F111; counter-test on 7ef67d3e9:
  no button). No other V3 screen has an aerodrome field today (the Map's search is a place search), so moving the component to
  `frame/lib` now would be a frame component with one user: it is moved when a second user is planned, through the narrow
  `createAdNames(host)` interface. Objection and counter-proposal sent to the ergonomics session.
- **9 Nov 2026 — homonyms, jumps, and the state of the zone of an unknown point** (SOG-0142): the route reader resolves a name to the
  homonym nearest the previous point and says it; the true search across zones is AeroDB's (`coords(id, { near })`, asked), and the
  reader already passes `near` and picks the nearest of what `coordsAll` gives. The three states of a missing zone (user's correction:
  Spain and Sweden ARE in the countries) are read from the publication until `base/status` carries them; the link to Données names the
  zone (`zone=<id>`), which the Data screen reads (Réglages). Invented names and positions in F115 (no AIP content); the pilot's real
  route was not copied. Counter-test on 95b2405b0: the unknown point never says its zone.
- **9 Nov 2026 — the routes drawn by the Map, the sketch withdrawn** (SOG-0134 a): the user chose the Map (« pourquoi la carte side by
  side n'affiche pas les trajets calculés ? … sans avoir besoin de faire une autre carte »). The sketch of a8d158da8 is reverted by a
  forward commit (515f5e7b8, no history rewritten); Fuel publishes the resolved routes on the contract of INTEGRATION § 3 bis (now in
  force) and takes back a route touched on the Map; BUGS SOG draws the layer and, on a phone, the list of routes as a sheet over the Map
  opened by « Sur la carte » (the Map's own UI). F114; counter-test on 515f5e7b8: nothing published.
- **9 Nov 2026 — « zone manquante », one component** (SOG-0143): the user asked, for every country, to say what is missing, offer the
  download and the external fallbacks. One pure component (`zone_gap.js`) serves the unknown points of the Route step and the aerodromes
  without procedures; the gesture is Données on the zone (Réglages reads `zone=`), never an import from Fuel; the fallbacks are links
  (Navigraph, ChartFox, without referrer) or a name (Little Navmap, only when the launcher says its databases are on this computer); no
  data copied. Counter-test on 887f7b1db: no line on an aerodrome without procedures in a zone not installed.
- **9 Nov 2026 — the procedures line follows the State, then the zone** (SOG-0157, SOG-0154, SOG-0158): on an aerodrome without
  procedures, whether its State publishes tables decides what helps (Données' « Procédures par État », `coverageByState`), so it comes
  before the state of the base zone (which matters to the map and the points); a State whose procedures cannot be read loses the read
  button, which only failed again (« no-tables »). An ICAO code the base knows as an aerodrome is never a homonym; a town's name brings the
  aerodromes around it in the completion. F118, F119, F120.
- **10 Nov 2026 — a country in the aerodrome fields; a town of a closed zone** (SOG-0158 reopened): F121 replays a zone that is published
  and never opened by the flight, in the shapes aerodb reads (index entry with cells, split files, `aeroindex` as { fields, rows },
  `cities_major.json`), every value invented. A town of such a zone already proposed its aerodromes with 3d70ded7a (green on the closed
  zone); a country's name did not: it now matches the zones' names (fr, en, de, es) and lists the zone's aerodromes by longest hard runway.
  The endonyms (« Sverige ») and a light index of names across zones are AeroDB's (asked). Counter-test on 1cd5afe98: « suède » proposes
  nothing.
- **10 Nov 2026 — SOG-0158 refused at acceptance, the order of the proposals** (« SWE… fonctionne. STOC… ne fonctionne pas. USA non plus. »):
  reproduced read-only on the user's real base (a diagnostic page loading the real aerodb.js and the real `createAdNames` on
  `E:\DEFA\data`, no Fuel mounted, no launcher): « stoc » proposed hospital heliports nearest the town centre before Arlanda and Bromma
  (sorted by distance); « swe » and « usa » were crowded out by names holding the letters in their middle (DUNKESWELL, ROSWELL,
  LAMPEDUSA), and a far namesake town (Stockton) opened another zone; « usa » matched no zone name. F121 had one town, two aerodromes,
  no heliport, no noisy opened zone and a full prefix (« zorlst »): it could not see any of it. Now: codes, country (names, aliases),
  names by a word, towns; main ones first (civil, military, heliports; runway); a country's own ICAO prefixes. Limit, said to AeroDB: the
  NATS records of gb carry no `hardLen`, so « uk » cannot put EGLL first. Counter-test on 0db129707: « stoc » never puts the main
  aerodrome first.
- **10 Nov 2026 (later) — the completion on AeroDB's `suggest`, re-ranked on the records**: AeroDB published `suggest()` (9b060a061:
  every published zone through its light index, countries with endonyms and initials) while the fix above was being pushed; one source
  is better, so the module's alias table goes and `suggest` finds. On the user's real base (diagnostic page, read-only) its order is
  alphabetical (the light index there is parser 24, without `hardLen`) and it has no type, so a country's aerodromes and the first
  fifteen names are re-ranked on their full records (civil, military, heliports; runway); the re-rank can go once the light index carries
  both (asked). Measured there: « stoc » → ESSA first, « swe » → ESSA, ESGG, « usa » → KDEN, KLAS. Counter-test on 6024579af (the refused
  code): « stoc » never puts the main aerodrome first.
- **10 Nov 2026 — the step Flight after two refusals at acceptance** (SOG-0056: « mauvais placement du label, écran devenu brouillon »;
  SOG-0060: « le bouton de recherche est au bout du monde »), from the user's capture: Level and Flight date on one row aligned on their
  top, « Auto » in the row of the level field, one help line « auto · 1:12 »; the date's parenthesis hidden on a narrow module (it wrapped
  the label and lowered the field); « Changer » with its label right after the aircraft line, which wraps rather than cutting the name.
  F122 measures it at 390 and 1 280 px and the captures were looked at; counter-test on origin/v3 (69f5622c2): the date 150 px under the
  level, « Auto » under the field.
- **10 Nov 2026 — the share of what is controlled** (SOG-0161, after AeroDB's « longest controlled route »): a route is never said
  « contrôlé » before 100 %; its line gives the three shares in words and numbers (non-breaking spaces: the capture showed « 14 / % » cut),
  its fold the sections by layer; route_alts.json gains `control` per segment so that the Map tints them (BUGS SOG told). F123; counter-test
  on 181e553c6: no share said.
- **10 Nov 2026 — the ground reading on the Procedures card** (SOG-0135, after AeroDB's groundStatus and the Map's Ground panel): the
  discreet line of a read aerodrome says « Lecture du sol en cours… », « Sol lu » or « Sol non lu : <raison> · Réessayer » in the Map's
  own words (copied, not imported: Fuel does not depend on modules/maps; F124 compares the two tables, BUGS SOG says a changed word in
  its delivery). aerodb announces the end of a ground reading but not its start: the state is asked again one second after a
  procedures reading and every 3 s while it reads. The failure and « Réessayer » are one item of the flex line (the 390 capture showed
  « · Réessayer » alone on its own line). Counter-test on origin/v3 (38ab31cca): the tables are absent, and with the texts alone the
  line says nothing.
- **10 Nov 2026 — « Changer » drawn at the size of the text** (ergonomist's retouch after F122 at 1 280, from the user's remark on ⇄ and
  « Ajouter »: « un bouton collé à du texte ne devrait pas dépasser autant de la ligne »): the magnifier and « Changer » in the accent tint,
  no frame, 26 px high, the 44 px target kept by a `::before`, as ⇄. F122 measures it (≤ 28 px, no border nor background, target ≥ 44 px);
  counter-test on origin/v3 (df317a309): a 44 px framed button.
- **10 Nov 2026 — an impossible plan's proposals, apart** (after AeroDB 9a7f1dde3, `proposals: true`): « Calculer » asks for them; they
  come as alternatives `proposal` / `incomplete` and are listed under « Propositions non validées », below the engine's message, never in
  the list of checked routes; their share is always in numbers (« contrôlé 100 % · … » rather than « contrôlé » alone: a proposal is
  never validated); « Prendre » says « non validée : à vérifier »; route_alts.json carries `proposal` so that the Map may say it too.
  F125; counter-test on origin/v3 (95c5fc071): no proposal listed.
- **10 Nov 2026 — one legend for the routes, Fuel and Map** (SOG-0134 refused at acceptance: « on ne voit ni les points ni les awy, ni
  si c'est du DCT, du FRA… même couleur, très gros, sans légende »): the natures of a section, their words ×4 and their strokes live in
  ONE file, `frame/lib/route_legend.js` (in frame/lib: neither module depends on the other), written by Features SOG only; the Map
  (BUGS SOG) draws with it, Fuel says each section's nature and a folded legend with it. route_alts.json gains `via` and `layer` per
  segment. « Écart aux règles » rather than « Faute »: the word the Route step already uses (« N écarts aux règles »). The capture at 390
  showed « SID · ── SID »: the layer is said only when it adds (« Voie (HIGH) »). F126; counter-test on origin/v3 (23bea2d17): no legend.
- **10 Nov 2026 — the aid of the chosen approach** (SOG-0176, the user: « les fréquences d'ILS sont prévues ? codées ? affichées ? »):
  the base carries the SIA's ILS (ident, frequency, runway, axis, DME; AeroDB's survey), read here through `aerodb.navaids`; an ILS or
  LOC approach says « ILS 25 · DO 109.35 · axe 246° · DME » under the arrival's lists, nothing when the base does not carry it. Not
  done and said: Fuel produces no OFP of its own (« Charger mon OFP » reads SimBrief's) and its export is the simulator's FMS / PLN
  file, which has no place for a frequency: the « même ligne dans l'OFP et l'export » of the ticket is asked back to the ergonomist.
  F127; counter-test on origin/v3 (7f1a9b74d): no line.
- **10 Nov 2026 — F4 at 360 px**: the row Level / Flight date of 181e553c6 overflowed by 3 px at 360 px (F4, seen by Settings' --touched
  pass): the cell had `min-width: 0` but neither its `.fu-when` nor the date-time input, whose natural width (≈ 190 px) won. Both now
  shrink to the cell; F4 joins the gate of any change to the step Flight.
- **10 Nov 2026 — the ILS in the folded summary** (SOG-0176, the ergonomist's reading of the 390 capture: the full line is under the
  lists, off screen, while the summary « 13R · MEN1A via NEPIX · I13R » is seen): the summary says « I13R · TST 110.30 » (ident and
  frequency, nothing more) when the base carries the ILS; « OFP and export » withdrawn (Fuel has neither). F127; counter-test on
  origin/v3 (01fbc9b46): the summary without the frequency.
- **10 Nov 2026 — the distance of a mission's plan** (SOG-0193, user: « « distance inconnue » alors qu'on a un plan de vol »): the door
  `#fuel?mission=` wrote the origin and destination as ICAO codes only; a base the published base does not know (an operations base,
  an unpublished aerodrome) was dropped by the route reader, and with it the distance (the points alone, or nothing for a direct
  mission). The flight now carries them as known points at the mission's coordinates (aerodb still first). N13; counter-test on
  origin/v3 (33dabad38): 37 NM for a plan of 74.
- **10 Nov 2026 — « Nouveau vol » leaves nothing** (SOG-0194, user: « carburant -> devis -> vol -> nouveau vol. rien ne disparaît. -> 2
  -> 1. vide »): on the exact path (from a mission, the Plan, the step Flight, « Nouveau vol », OK) the step's fields already emptied at
  once at 390, 1 280 and 1 280 beside the Map (N14, green before and after: the screen of Fuel was not reproduced as stale). What did
  stay: the proposed routes in route_alts.json (the Map kept drawing them; F129, red on origin/v3 2c68caf74: three routes left), and the
  weather read of the old flight (the ✓ of the step Weather). Both are emptied now, with the route check and the unknown points. The
  Map's own drawing of the flight route, which stays on its canvas after the record is emptied (its pane says « Aucun vol prévu »), is
  the Map's (BUGS SOG told); the frozen side map is V3 Frame's.
- **10 Nov 2026 — « Nouveau vol » during the reading of the flight** (SOG-0194, the ergonomist's decision on my lead): the button is in
  the head, outside the body made inert while a new device reads its current flight, and `newFlight` returned without a word
  (`if (S.flightPending) return`) — very likely the user's « rien ne disparaît », then everything empty after going through the steps.
  Now the tap sets `newAsked` (the address `?new=1` already used it: flightReady makes the new flight once the flight is read) and the
  button says « Vol en cours de lecture… ». The other gestures outside the inert body: the tabs Devis / Fiches only (they change the
  view, write nothing, and work during the reading). F130 (the page taps the moment the body waits: the wait is short and uneven);
  counter-test on origin/v3: the button unchanged, nothing made.
- **10 Nov 2026 — the way back to the mission** (SOG-0193 L2, user: « le chemin direct de retour vers la mission est où ? »; § 10.47 b):
  a chip « Mission <ID> » in Fuel's head row opens the mission sheet in a pane of Fuel, risks first, without leaving the step. Not the
  frame's pane (that one holds the Map beside; Missions lives in the Company application): a pane of Fuel's own, read with the same
  reader as the door (`loadMission`, one YAML reader). The 1 280 capture showed a fixed pane over the Map and its close button: the
  pane sits in Fuel's column; on a phone, at the bottom. N16; counter-test on origin/v3: no chip.
- **10 Nov 2026 — the flight rewritten in a loop** (SOG-0209, bloquant; user: « synchronisation clignote, procédures clignotent…
  synchronisation ne s'arrête pas »; his data repository: 50 commits of pilot/RBR/current_flight.json from 14 h 40, up to 8 a minute, most
  changing only `updated_at`, the profile alternating between 1200 fpm / 220 kt / 1500 / 250 and 580 / 385 / 2000 / 360). Cause: two Fuel on
  the same flight (two tabs or two synchronised devices; the Map never writes the profile: `CF.setRoute` changes route and level only),
  each computing its own quote (with and without winds aloft: climbKt is a ground speed), and `shareProfile` comparing its result with the
  RECORD the other had just written, so each rewrote its own on seeing the other's; and `writeFlight` writing at every `saveFlight`,
  even when only `updated_at` changed. Now the profile is compared with this instance's own last result, a write equal but for
  `updated_at` / `by` is skipped, and a quote not yet computed does not erase a written profile. F132 (a simulated second Fuel writes
  four times; alone, nothing for 5 s); counter-test on origin/v3: Fuel wrote its profile back.


- **10 Nov 2026 — no tap without an effect on the route engine** (SOG-0208, user: « le bouton calculer a-> b n'a aucun effet ? » then
  « trouvé. pas de lanceur »): the buttons were decided at the mount only; a launcher stopped afterwards left the tap with at best a
  passing notification. The launcher is checked at the tap (`RE.answers`, bounded) and its absence said in place of the routes, with
  « Réessayer »; the missing aerodromes are said instead of a silent return. F131 (a fake launcher whose jobs stop answering);
  counter-test on origin/v3: nothing said in place.
- **10 Nov 2026 — the alternate taken at once** (SOG-0205, user: « à quel moment l'AD de dégagement est-il rafraîchi ? pas après sa
  saisie, pour sûr. un a/r cartes -> fuel règle le souci »): `setAd` read the weather again for the departure and the arrival only; the
  alternate's METAR came at the next mount. Now a changed alternate schedules the weather too; its name and its write (the Map beside
  reads it) were already immediate (F133 checks the three). F133; counter-test on origin/v3: the alternate's weather never came.
- **10 Nov 2026 — every ICAO form of coordinates is a route point** (SOG-0211, user's route « KDEN 4959N08712W DCT 5520N06712W … »:
  « Point inconnu dans AeroDB »): the refusal came from the launcher's engine (tools/route_engine, AeroDB told); Fuel's reader read the
  ddmmNdddmmW and ddNdddW forms but not the North Atlantic five-character ones (« 5520N », « 55N20 », ARINC 424), now read in
  `frame/lib/route_text.js` (the Map's reader too). F134; counter-test on origin/v3: « 4602N » left out of the points.
- **10 Nov 2026 — a tap shows a proposed route, « Choisir » takes it; the list never disappears** (SOG-0134 refused: « si on clique sur
  un itinéraire sur la carte en sidecar, ça fait disparaître leur version texte à gauche. … 1/ si on clique sur l'itinéraire (carte ou
  fuel), ça l'affiche, mais ne le choisit pas ; 2/ il faut spécifiquement le bouton « choisir » pour valider »). The list disappeared
  because the step's body, drawn again (after a choice, a flight read again), left the box of the routes empty: `renderPlanBody` now
  draws it. A tap on a row, or `maps-route-alt-show` from the Map (BUGS SOG's contract), sets `shown` (row marked, detail unfolded,
  published); « Prendre » becomes « Choisir », the only take with `#fuel?ralt=`. F135; F114 adapted; counter-test on origin/v3: a tap
  shows nothing.
- **10 Nov 2026 — theme and sub-theme on the step Flight** (SOG-0202 T2; user: « À quel moment, je décide de faire une mission fret,
  passagers, essais en vol... ? »). Optional lists, filled by the mission, offered from the airline's themes; written with the flight for
  the report, which has the last word. N23 (a mission « fret » → COMMERCIAL / CARGO; FIRE « GAAR »; a commercial airline offers
  COMMERCIAL only; the flight's theme kept); counter-test on origin/v3: no theme written.
- **10 Nov 2026 — a far place is not the route's** (SOG-0142 refused: « LFRS PAM LFBD passe toujours pas les USA »). Survey on the user's
  machine, read only: PAM exists in the Netherlands (Pampus) and in the United States, but the Dutch base of the cycle in force
  (`sia/base/nl/2026-10-29/`) has no points (no points file, navaids of 1.4 KB) — only the 2026-10-01 cycle had Pampus — so the only PAM
  left was Tyndall, and « the nearest homonym » took it. Fuel's reader now applies the engine's rule (AeroDB 1aa2ceb62): beyond
  2 × direct + 400 NM, not placed, said, and not taken back from the flight's earlier points (the user's flight held the US position).
  The Map reads the flight's points: it follows. The Dutch base is AeroDB's (to rebuild). F136; counter-test on origin/v3: PAM placed in
  the USA.
- **10 Nov 2026 — « Points » is closed when Fuel opens** (SOG-0222, user: « « points » fermé par défaut. c'était le cas « avant » »). No
  commit opened it: since f917841cd (23 Oct) every fold of Fuel is remembered on the device (`cache/fuel/ui.json`), so a « Points »
  opened once opened every time. The list of points is no longer remembered; the other folds keep their state. F137; counter-test on
  origin/v3: « Points » open.
- **10 Nov 2026 — the quote carries an alternate fuel** (SOG-0225, user « OUI »; the ergonomist validated the rule with four precisions:
  the arrival-end wind, the source said, never silent, the order of the block). Every quote with an alternate has a larger block: wanted.
  The Fuel cases did not compare a block that changes (122 green in French before F138). F138 (LFPO → LFST, alternate LFRN at invented
  positions); counter-test on origin/v3: no alternate line.
- **11 Nov 2026 — « Famille / Série » on screen** (SOG-0202; the user, 10 Nov: « famille / série »): the step Flight says « Famille » and
  « Série », the report's own words ×4 (no more « Thème / Sous-thème »); the code keeps `theme` / `series` (§ 10.48: theme = family,
  sub-theme = series). N23 checks Fuel's labels against the report's; counter-test on origin/v3: « Thème ».
- **11 Nov 2026 — the approaches in doubt are listed, « à vérifier »** (SOG-0232 phase 1; the user: « oui, ajouter les approches en doute,
  mais avec un panonceau. dans une seconde phase, les lister sur une page dédiée, et les faire valider manuellement ? »; LFST had 8 of 11
  approaches hidden, read « pas d'approche ??? »). Listed with a badge and their reasons, chosen only by hand, never by a proposal or an
  automatic choice; the shared rule `PR.isDoubt` is unchanged (the Map: BUGS SOG told). The line « Carte seulement dans l'AIP » waits for
  `AeroDb.chartOnly` (AeroDB, promised for today): Fuel calls it only when it exists. Phase 2 (a page to validate them by hand) is the
  user's to decide. F139 (an invented approach of LFML read in doubt); counter-test on origin/v3: not listed.
- **11 Nov 2026 — « Aides radio » at the step Departure** (SOG-0200): the chosen ILS first, the route's VOR / DME folded below, read in
  aerodb near the route's points that carry their name (1.5 NM; a homonym farther is not the aid of that point). F140 (an invented ILS
  and VOR); counter-test on origin/v3: no block.
- **11 Nov 2026 — the warnings of a reading are said in text** (SOG-0203, the rest given to Features SOG: LFOE said « 0 page lue sur 2.
  2 avertissements. » and nothing of them): the warnings of the aerodrome's last reading are kept and listed in a fold under its line
  (twenty at most, bounded, escaped: texts of the launcher's reader). F141; counter-test on origin/v3: no fold.
- **11 Nov 2026 — the points a mission imposes are locked** (SOG-0193 L3, V3 § 10.47 c): rendezvous, target and source (by the
  role of the point: the user's missions say « écopage simulé en mer », never `kind: source`) carry `lock: 'mission'` in `route.points`;
  the lock is kept by their word of the text (coordinates to the minute), not by an index (the route is re-read from its text at each
  edit). A lost imposed point is put back, never refused: the pilot's text stays his, only the mission's points come back. The line
  « imposé par la mission » wraps (nowrap had widened the card to 442 px at 390). N24; counter-test on origin/v3: no locked point.
- **11 Nov 2026 — a reading of the route is never lost to a save of the flight** (challenge à rebours; N13 and N24 failed under
  load: « the direct mission has a distance » never came): `resolveRoute` kept the route object of its start and wrote the points it
  read there after its wait; but each save of the flight (`writeFlight`, 300 ms after a change) and each flight taken from the record
  make a new object, so a reading longer than 300 ms (a slow base, a loaded device) left its points on the old one, and nothing read
  again: the route stayed on its old points and distance. Now the reading is applied to today's route when it has the same text,
  departure and arrival, and done again otherwise. F142 (a base slowed to 1.5 s a lookup); counter-test on origin/v3: the points never
  reach the record.
- **11 Nov 2026 — what is read from Little Navmap stays on the device** (SOG-0210 N2 of Sécurisation, the user's rule « rien
  d'écrit dans data/ » for it): before the gesture « Lire depuis Little Navmap » is offered, the flight never takes a position from an
  `lnm` record (the exit / entry of a chosen SID / STAR placed a typed fix with it, then `route.points` went to `pilot/`, synchronised)
  and the simulator files leave the `lnm` procedures out (names and fixes), said in one line; the reference (the chosen id) stays. The
  lists said « X-Plane, local » for them (`local: true`): now « Little Navmap, lue sur ce poste ». Exporting them to the pilot's own
  simulator is a licence decision for the user (Sécurisation carries it to the report), not coded. F143; counter-test on origin/v3: the
  label, then LNMXA placed in the flight.
- **11 Nov 2026 — the gesture « Lire depuis Little Navmap »** (SOG-0210, after N2): offered only where it helps — an aerodrome
  without procedure in the base, on a device that can read Little Navmap (`AeroDb.lnmAvailable()`, AeroDB a8cc2ba8b) —, never the default proposal (`admit` refuses lnm records), one aerodrome at a time, this device
  only (« paired » said), never `personal: true` without the box the user ticked in Données (read,
  never written, by Fuel); the box's place is said, not « Réglages › Sources » (the box is in Données). F144 (fetchLnm stubbed: no
  launcher job); counter-test on origin/v3: no gesture.
- **11 Nov 2026 — F139 retouches** (the ergonomist, 390 capture read): one panonceau (« ⚑ à vérifier », the « ⚠ » of a runway
  conflict no longer added: the conflict stays in the tooltip), the reason of a chosen approach in doubt said in a line under the lists
  (a tooltip alone has no hover on a phone), « ⚑ » in the folded summary. F139 extended; counter-test: « ⚑ à vérifier ⚠ ».
- **11 Nov 2026 — the simulator files carry what is read from Little Navmap** (SOG-0238, the user answering the report: « ce n'est
  pas contraire. tout ce qui vient de la bdd peut partir vers le simu »): the filter of the exports (4eaf79a59) and its line are
  removed; names and totals of an lnm procedure may stay in data/; still no position of it in the flight (`pubProcs` in `knownPoints`
  and « Auto »). F143 turned: the export carries the SID and its point, the record none; counter-test: the file without them.
- **11 Nov 2026 — a direct leg is flown on its rhumb line** (SOG-0243, the user: « orthodromie n'est pas le cas nominal. un direct se
  fait au compas. »): the positions read along a leg are on its rhumb line (frame/lib/geo.js `rhumbAt`, written by BUGS SOG):
  `progress.js position()` (the flight's position), `flight_path.js routeMidpoint` (the point that picks the weather model),
  `flight_time.js plannedPositionAt`, and the weather corridor (`alongRoute`, moved to progress.js, pure: the closest point of the
  rhumb line, the gap measured to it; the bounding box of a leg already holds its rhumb line). Before, latitude and longitude were
  interpolated in a straight line: 89 NM off the rhumb line at the middle of KDEN DCT LFST. The quote's distance (great circles) and
  course (initial course of the great circle) are NOT changed: the user's answer is awaited (Q-0019: +10 % on KDEN DCT LFST);
  one wind projected on one course for the whole route is a known defect, to take leg by leg after the acceptance. F145.
- **11 Nov 2026 — the aircraft first at the step Flight** (SOG-0131 (a), ergonomics pass, the user: « oui »): the block moved, unchanged,
  above the aerodromes (nothing is computed without it). F146; counter-test on origin/v3: the aircraft after the family.
- **11 Nov 2026 — the quote counts each direct leg by compass** (Q-0019, the user: « Oui, et un avertissement quand un direct au
  compas dépasse de plus de 2 % le grand cercle (« ajoutez des points intermédiaires ») »): one length of a route leg, `legNm` =
  `rhumbNm` (frame/lib/flight_time.js), in the quote's distance, the flown path, the plan of the flight, the steps of the profile, the
  corridor and the jumps of the route reader; the course of the route and of each leg of the plan is `rhumbCourse`; the great circle
  stays the measure of proximities (an aid within 1.5 NM, an aerodrome near a point, the inner routing of « Auto »). A leg more than 2 %
  longer than its great circle: one line under the route (never a floating note). LFPO DCT LFST: 209 NM as before; KDEN DCT LFST:
  4 849 NM instead of 4 401. The wind of the quote stays ONE mean wind on ONE course (the route's rhumb course): a component per leg is
  a change of the wind model, not done here (after the acceptance). F147.
- **12 Nov 2026 — « Choisir » makes the other routes disappear** (SOG-0224 / SOG-0134, refused on 11 Nov 22 h 21: « il faut switcher
  d'écran pour faire disparaître le choix … clic sur le bouton choix : valider l'itinéraire, modifier la route, et faire disparaitre les
  alternatives »): cause — `routeTake` kept the whole list (the taken one marked, the others with their button) and published the choice
  WITH the alternatives to the Map. Now the list gives way to one line « Itinéraire pris : … » and the alternatives are published empty
  (event and cache/fuel/route_alts.json): the Map clears its layer and legend, same screen. `#fuel?ralt=` from a Map alone works while
  alternatives exist. F109, F114 (rouges avant). The time after « Calculer A → B » is the launcher's job (route/compute), not measured on
  this workstation without his launcher.
- **12 Nov 2026 — the fold of the radio aids stays open** (SOG-0247, the user: « le chevron de visibilité (aides radio) se referme tout
  seul dès qu'on l'ouvre »): cause — `aidsDraw` compared its HTML to `box.innerHTML`; an opened `<details>` carries `open`, so every
  redraw of the step found a difference and rewrote the block, closed. Now compared to the last HTML written there, the open state kept
  when it must be rewritten. F140 extended (red before: « fold open: False »).
- **12 Nov 2026 — the mission is left on both sides** (SOG-0251, the user: « si on a démarré la préparation d'une mission, et qu'on passe
  à « nouveau vol », la mission reste active. pire, on ferme la croix de la mission (sur la carte), la croix disparait, la mission reste
  toujours active »): survey — Fuel's « Nouveau vol » already wrote the flight without its mission and locks, and the mission never came
  back (N25, green on origin/v3: what stayed active is the Map's mission view, BUGS SOG). The other side was Fuel's: a flight written
  without its mission by another writer (the Map's cross) kept the chip « Mission » in Fuel until a new screen; `adoptForeignFlight` now
  draws the chip again. N26 (red before).
- **12 Nov 2026 — the probable runway from the METAR** (SOG-0090, the user, Q-0033 / Q-0034): said at the head of the side's lists,
  « Piste probable : 31L (METAR 1546Z, vent 310/12) » with « Prendre la piste probable » (a gesture, never set by itself); the runway
  of the strongest head wind without an alert (tail or cross over the limits, the sheet's comprised); calm (under 3 kt) or variable:
  nothing said; hidden once it is the flight's. The ATIS of the flight's network comes in a second lot (survey first). F148, F149.
- **12 Nov 2026 — time on area per point** (SOG-0193 L4, CONCEPTION 11/11 § 1 bis / ter; the user: « (fourchette. entre 5 et 40 mn,
  par ex.) », « comme le reste, les champs ne sont pas canoniques »): read on each point of a mission (frame/lib/mission.js holdOf: a
  key containing on_task / on_station / on_zone / hold / loiter / orbit, unit by suffix, a value or a range, 0 to 600 min; a bare
  time… / duration… not taken, an unread duration key said once at the preparation); kept in `route.holds` { word of the point →
  { min, max, count, name } }, the maximum counted by default, the pilot changes it on any point of the list (« ⏱ … min »), even an
  imposed one; the quote (model.js `holds`) counts each at the sheet's holding flow, else the cruise of the point's level, inside the
  trip (so before the contingency), one line per point in the detail (« Sur zone · PT1 · 5 à 40 min, 40 comptées »); the plan of the
  flight (progress.js) inserts each after its point, the following times shifted. The Map's planned position (flight_time.js) does not
  count it yet. N40.
- **12 Nov 2026 — the time on area, its line** (the ergonomist on N40_points at 390): one line of its own under the point, in one piece,
  said in words (« ⏱ Sur zone [10] min · mission : 5 à 40 »); a point without time only « ⏱ + », which opens its line; the level field
  narrower under 420 px so that an id in coordinates (11 characters) stays whole. N40 extended.
- **12 Nov 2026 — the time on area in the frame's timetable** (frame/lib/flight_time.js, read by the Map): `legTimes` returns the hold
  of each point (`route.holds[word].count`) and, without the quote's legs, spreads the quote's time without its holds then shifts the
  following points; `plannedPositionAt` keeps the aircraft on the point during its hold (phase « hold »), then flies the leg in the
  time left. The Map's progress follows with nothing to change (BUGS SOG). Bench of frame/lib/test/current_flight.html (D38), red
  before: the aircraft moved on during the hold.
- **12 Nov 2026 — the approaches of an aerodrome, all said** (SOG-0248 / SOG-0232, refused: « aucune ils, aucune vor, aucune loc. pourtant
  existantes »; AeroDb.approachSummary, AeroDB 6cc170b8e, K163): the coded approaches, then one line per approach charted only in the
  AIP with its chart (and the same, disabled, in the list: never chosen); a « finale seule » record (synthetic FAF and threshold) named
  so; a chart-only approach of the same kind and runway as a coded one (final-only comprised) is not said twice; « Aucune approche
  publiée » only when `approachSummary.none`. F150 (red before).
- **12 Nov 2026 — RF arcs in the path and the export** (AeroDB e12c25faf / abd0f5980, INTEGRATION « RF arcs: what the consumers must
  use »): an arc point (`arc: true`, `id: null`) is never « the same point » as another in frame/lib/flight_path.js (`samePoint`: before,
  a nameless point within 0.3 NM was merged with its neighbour, so an arc of 20+ points kept one, and the named fix before it was lost);
  the path and its distances go through every arc point (the printed `nm` of the RF point stays metadata, never added). The .fms v3
  export (frame/lib/fms.js `flownPoints`, the only writer that lists procedure points) never writes a nameless procedure point: the RF
  leg leaves by its named end point. The 1100 and .pln writers list route points only (procedures by name): unchanged. Bench of
  frame/lib/test/fms.html (F60), red before (one arc point kept, AP301 lost, a nameless position written).
- **12 Nov 2026 — the display settings on the device** (SOG-0279 (3), V3 Frame's contract in frame/DECISIONS.md): displayUnit,
  displaySpeed, displayAlt, displayDist and wxRadiusNm live in `cache/fuel/display.json` (a device document, never sent); at the first read
  without that document, the valid values of `pilot/<tri>/fuel.json` are copied there (none invented: a value off the list is not taken);
  Fuel no longer writes them to fuel.json, whose old keys disappear at its next write; each document is written only when its part
  changed. The device document wins over an older fuel.json. The Map reads displayAlt there first (BUGS SOG a9758e03a, D191). Help: the
  units are a setting of this device. F153 (red before).

- **12 Nov 2026 — « Envoyer ce vol à mes appareils »** (SOG-0279 (2); V3 Frame 6286277f6: the current flight is HELD on the device, never
  sent by the grouped send nor the background pass; `FrameData.sendNow(path)`): in the summary of the step Departure, while the flight is
  held (`ctx.data.onStatus`, `queue[].held` on `pilot/<tri>/current_flight.json`), one line « Ce vol est enregistré sur cet appareil… » and
  the button (secondary: « Démarrer le vol » stays the primary gesture); the gesture sends it at once, succeeds only if the flight is no
  longer held after the pass, then « Vol envoyé à vos appareils à 17:52 »; a failure says so in a note (the flight stays on the device).
  Without a layer that sends (no `sendNow`), nothing is shown. Through the module's adapter (`ctx.data.sendNow`, V3 Frame 03a8c1813,
  bounded to the declared writes; the ergonomist: never `window.FrameData` for a send). The result said: sent (pushed), « pas encore :
  hors ligne », « aucun dépôt réglé » (local transport: nothing leaves). F151 (red before, fake launcher
  transport: no commit before the gesture, one commit with the flight).
- **12 Nov 2026 — the runway in use from the ATIS** (SOG-0090, second lot; survey of the two public feeds the suite already reads, the
  ergonomist's GO): modules/fuel/atis.js, pure. VATSIM `atis[]` (ICAO_ATIS, ICAO_A_ATIS / ICAO_D_ATIS) and IVAO `clients.atcs[].atis` (the
  ATC position ICAO_TWR / APP / GND / DEL; a CTR never); a closed list of phrasings (ARR / LDG / LANDING RWY, DEP / DEPARTURE / TKOF RWY,
  RWY IN USE, APCH RWY, « RUNWAY nn FOR ARRIVALS / DEPARTURES »); a runway kept only if the aerodrome has it; phrasings that disagree, or
  two ATIS of a network that disagree: nothing; over 90 min: nothing. Shown: one line per network with an ATIS above the METAR line
  (« Piste en service : 25 (ATIS VATSIM, information F, 1655Z) » and « Prendre la piste de l'ATIS », a gesture); the METAR line below when
  it differs, quiet when it agrees. Read at the opening of the procedures step and on « Lire la météo des terrains », never on a timer; kept five
  minutes. The networks of the flight = those of the current company (`settings.networks`, `=== true`) where the pilot has an identity,
  in `flightNetworks()` only (Q-0038 answered: see SOG-0090 below). The feeds are reduced at reception to callsign, letter, time and lines: no name, no
  identifier of a person is kept; the text is never shown. F152 (red before): the traps of the survey (« RWY 31L RENAMED TO RWY 13R »,
  « VISUAL OPS », a RVR group, « RMK VOR ») give no runway; an offline company reads nothing.
- **12 Nov 2026 — a direct to a point on instruction of ATC** (SOG-0088, the ergonomist's GO and answers (a) (b) (c)): modules/fuel/direct.js
  (pure) projects the anchor on the route and says what the route becomes. Anchor: the real position (`progress.actual`) under two minutes,
  else the planned position (`plannedPositionAt`), else the last point passed by the plan (said in the panel); a position enters the route
  in ICAO coordinates. A target on the remaining route: the points between are skipped; off the route (the base, or the Map's lat / lon):
  inserted, the route resumes at the first remaining point after its projection (another can be chosen). Refused: a point passed, one
  farther than the rest of the route (« on refuse »), an unknown one. The panel (step Departure, started flight only) says the anchor,
  the points skipped (by their mission name), ≈ distance, time and fuel (pro rata of the quote); a skipped imposed point in red and a
  second confirmation (a); its time on area removed and said (b); its lock leaves with it (keepLocks would put it back otherwise).
  `route.directs` keeps the trace (to, from, skipped, notOverflown), read by the report. « Annuler le direct » restores the route while its
  text is unchanged. Address contract given to BUGS SOG: `#fuel?direct=<ID>[&lat=&lon=]` (Map button 05ec9e79d); a flight not started:
  the step Route, the name in « Ajouter un point ». Procedure points (STAR, approach): not in this lot. F154 (red before).
- **12 Nov 2026 — the runway in the route text, as the tools' flight plans write it** (SOG-0089): « LFPO/07 OPAL2E OPALE DCT … LFML/31R ».
  frame/lib/route_text.js `runwayOfWord`, `runwaysOfText`, `withRunways` (pure; « /07 », « /07L », « /RW07 », « /RWY07L »; 01 to 36; a level
  « /F280 » is never a runway). Read: on leaving the field, the first word « DEP/RW » and the last « ARR/RW » choose the runway of their
  side BEFORE the SID and STAR names (the SID then serves it), by the list's own path; a runway the aerodrome does not have is said
  (« LFRS/09 : piste inconnue ») and nothing is chosen. Written: `withRwys` puts the chosen runways after the aerodromes wherever Fuel
  writes the text (normalisation, « Auto », points edited, procedures), so that no rewrite loses them (a Map gesture comes back through the
  normalisation). The ergonomist's answer: the aerodrome written without its runway REMOVES it (« Piste de départ retirée », one
  rule for all the text carries); the fear of an old text without « /07 » is settled at the source: at the opening, a text that does not
  carry the model's runway is redone from it (`rwyTextSync`), so erasing is a wanted gesture. The ergonomist's rule (12 Nov, F135 red one run in three): ONE rewrite, synchronous with the reading of the flight (before the first draw of the step Route), never with the field focused, in memory only (no write of the flight of its own: it leaves with the next write). Measured on that occasion: opening a flight already writes it, before this lot (the profile at 0.4 s, the winds aloft, the route read and normalised in ICAO form « … DCT … » at about 2 s): F135 compares the words without « DCT »; F158 holds the rule. A speed / level group in front
  (« N0450F350 LFPO/07 … », item 15 of a flight plan) has no point to attach to: ignored and said, never hiding the aerodrome
  (`leadingGroup`). F155 (red before: the runways set by the text alone; the group), F156 (an old flight redone, then « /03 » erased),
  bench F69 (+5); F70 and F77 now expect « LFRS/03 … » and « LFRS/21 … ».
- **12 Nov 2026 — the duration of a route computation, measured on the user's workstation** (SOG-0134, refused 11/11 « toujours pareil.
  instable, lent. »; the ergonomist: the facts from the workstation, without the user timing it). Four instants of the last computation —
  the tap, the request leaving for the launcher, the answer, the list drawn (two animation frames after) — and, the Map beside, its
  `maps-route-alts-drawn` event (asked of BUGS SOG; the line works without it). Kept on the device only, `cache/fuel/route_timing.json`
  { at, action, route: « DEP → ARR », ms: { reach, launcher, draw, map, total } }, no route beyond departure → arrival. Over 3 s the line
  under the list says the total and its largest part (« dont 6,8 s chez le lanceur », « de dessin », « de dessin sur la Carte », « pour
  joindre le lanceur ») with « Copier le diagnostic » (the same durations in one line); under 3 s nothing. The wait visible from the tap
  (both buttons disabled and aria-busy, « Calcul en cours… » then its seconds beyond 2 s); a second tap starts nothing (`routeBusy`). The
  route engine is untouched. F157 (red before, a fake launcher delayed by 4 s). The two import lines of atis.js and direct.js, merged with
  their comments by the formatter, written apart again.
- **12 Nov 2026 — the flight carries its company** (SOG-0041): `current_flight.airline` = the code of the company where the flight is
  prepared (themesLoad, in memory, written with the next write); the report offers that company's families for « Vol en cours ».
- **12 Nov 2026 — the route of the timing, bounded** (SOG-0283, Sécurisation audit 170 on 53c265b03): the flight is written by any device;
  `cache/fuel/route_timing.json` and « Copier le diagnostic » keep of the departure and the arrival only a recognised code (letters and
  digits, 2 to 12, the rule of a point's name of the direct), else « ? ». F159 (a departure of 4 000 signs: « ? »). And the example above the
  route field and in the help shows the runways (« LFBO/32L TOU UN460 NTS/F280 LFRN/28 », SOG-0089 retouche).
- **12 Nov 2026 — the wind of the quote, leg by leg** (SOG-0281, the ergonomist's GO): the quote counted ONE wind component on the course
  from the first point to the last (route.trackDeg); a dog-legged route got a wrong time. Now `FuelModel.groundSpeed(tas, course, from,
  speed)` is the ONE function for the ground speed of a leg, read by the quote and by the plan of progression: the FULL wind triangle
  (gs = TAS·cos(drift) − head component, sin(drift) = crosswind / TAS; 80 kt at least) — the plan, which used the component on the axis
  only, gains the drift by the same function. `FuelModel.cruisePieces(segs, legs, fallback)` cuts the cruise by level AND by leg; the legs
  (`quoteLegs`: the path of the plan, its rhumb course per leg, scaled to the quote's distance) carry the leg's wind = the vector mean of
  its two ends when read (`legWindsOf`, shared with the plan), else the flight's wind. Without a known wind anywhere, the ± range on the
  single course stays. Climb and descent unchanged. The result bar says « vent par tronçon »; the difference with the old count is not
  shown. `q.wc` becomes the equivalent component (mean ground speed minus TAS) for what reads it. F160 (red before; the plan's arrival
  time equals the quote's flight time).
- **13 Nov 2026 — SOG-0224, Fuel side: a choice from a Map alone empties the proposals; a return without a choice brings them back**
  (ergonomist's queue of 13 Nov; written by Features SOG): `altsFromAddress` (#fuel?ralt=) set `S.alts` to null before `routeTake`, whose
  `altsClear()` then returned at once (« no list ») — the emptied list was never published and the Map alone kept its proposals. Now the
  choice publishes the empty list whatever the memory holds (`altsClear(true)` in `routeTake`). And a return to Fuel without a choice
  (`flightReady`, no `ralt`) reads the document back (`raltsOfDoc`, shared with the address: same pair, `mode` compute, three lines,
  bounded texts, procedures to their form) and shows the list again, nothing taken, nothing republished. INTEGRATION § 3 bis. F201 (red
  before: no list on return). The end-to-end case Fuel + Map is BUGS SOG's.
- **13 Nov 2026 — SOG-0306: « Sur la carte » reads the METAR of its aerodrome first** (regression reported by the user; written by
  Features SOG): no commit removed the wind — the Map's choice draws « ↓ 12 kt · → 1 kt » on each runway from the METAR the frame's
  weather layer has KEPT (modules/maps/choose.js, `cacheOnly`, unchanged since edd31f958; the Map asks nothing of the network). It is
  missing whenever that METAR is not kept yet: Fuel reads the weather once per mount, and that reading may have failed or not finished
  (end to end, F202 red before: no wind on any runway). Now « Sur la carte » reads the METAR of its aerodrome when Fuel does not hold it
  (online, three seconds at most), then opens the Map — with or without it. The order « the best oriented runway first » is the Map's
  model (BUGS SOG): said to the ergonomist, not changed here. F202.
- **13 Nov 2026 — SOG-0210 (refused): a procedure read from Little Navmap says so where it is chosen and where it is seen** (user: « pas
  de warn qui dit que la procédure vient de little nav map ? »; written by Features SOG): the source was only in the options of the list.
  Now a chosen procedure whose record is Little Navmap's (`status: 'lnm'` or `lnm: true`, the same test as `srcLabel`) adds a warning
  line under the lists of its side (`[data-lnmline]`: source, « pour votre usage personnel », the procedures named) and a « ⚠ Little
  Navmap » mark on the summary line of the side, seen folded too (`[data-lnmflag]`, the whole sentence in its title). On the Map's
  choice, the same source is the Map's (BUGS SOG) — not touched here. F203 (red before).
- **13 Nov 2026 — SOG-0088 refused: a direct off the route is allowed and said; the start at the first tap** (user: « 1/ il faut
  démarrer plusieurs fois. étrange. 2/ le contrôle peut donner un direct vers un point autre que la route. un warn, avec la distance à la
  route. ici, sur lfop lfbd, le direct PT m'est refusé. pourtant, c'est sur la route (ou presque) »; written by Features SOG). (1) Cause:
  `startFlight` reads the weather again (it may take seconds through the launcher's relay) and meanwhile `setPlanned` / `refresh` redrew
  the start row with a FREE « Démarrer » — the first tap looked lost, the pilot tapped again. Now the start in progress is held
  (`S.starting`): the button stays busy, « Démarrage… » stays said, a second tap does nothing (F204, red before with a weather answering
  in 4 s). (2) `planDirect` no longer refuses a target for its distance (`why: 'far'` gone): an off-route target is inserted as before
  and the plan carries `off`, its distance to the route (NM, cross-track of `projectOnRoute`), said in amber « ⚠ X est hors de la route :
  à N NM de la route » from 1 NM; and a point of the route is found by its id OR its mission name (« PT4 » for a point written in
  coordinates), which was the refusal of « PT » on the route. Still refused: a point already passed, an unknown point. F205 (red before:
  PT4 refused); F154 still green.
- **13 Nov 2026 — SOG-0317: an ATIS read running when Fuel is left is ignored** (found by BUGS SOG in D202; written by Features SOG):
  `flightNetworks` and `atisFeed` read the global `S` after their `await` — Fuel left meanwhile, « Cannot read properties of null
  (reading 'ctx') ». Now `atisRead` hands its state to both, which stop when Fuel is no longer the same (`gone(s)`), and it checks again
  between the two steps. F206 (FrameData's airline answering in 1.5 s, Fuel left at once: red before, three errors). The three-second
  wait of D202 can go (BUGS SOG's case).
- **13 Nov 2026 — SOG-0301, the rule: a runway without any published SID (STAR) is never the probable runway** (user: LFPO 02 « n'a
  aucun départ publié et ne doit pas être la piste probable au départ »; the ergonomist's rule; written by Features SOG): `probableRwy`
  skips, on an aerodrome that publishes SIDs (departure) or STARs (arrival), a runway that none of them serves. Only the procedures
  themselves count, never their transitions: « NTS1A.RWALL.LUGEN » names no runway and `servesAll` would make it serve them all — the
  first version of the case stayed red for that reason. The rest of the fiche (the runway choosable, listed last, « aucun départ publié »)
  is screen and waits for the mock-up of SOG-0308. F207 (red before: 21 probable without any SID).
- **13 Nov 2026 — SOG-0090, Q-0038 answered: the ATIS is read on the networks of the flight's company — already the case, no code**
  (user: « ceux de la compagnie du vol (ses réglages : IVAO, VATSIM, hors ligne) ; une ligne par réseau qui a une ATIS »; written by
  Features SOG). In Fuel the flight's company IS the current one: `themesLoad` writes the current code into `current_flight.airline` at
  each mount and each change of company (SOG-0041, « the flight is of the company where it is prepared »). A case with a flight of
  another company than the current one was written first (F208) and dropped: the flight is restamped at mount, the situation cannot occur
  in Fuel. Reading another company's `settings.json` would also have widened Fuel's reads to `airline/` for nothing. One line per network
  with an ATIS (`[data-atisline]`), offline: none — F152 already holds both. If the flight should keep the company of another device or of
  a mission, it is SOG-0041 that changes, and `flightNetworks` with it.
- **13 Nov 2026 — audits 193 and 197 notes: the Map gets the checked proposals; « Démarrer » always freed** (Sécurisation; written by
  Features SOG). (193) Back in Fuel without a choice (SOG-0224), `altsFromDoc` gave the Map `d.alternatives.slice(0, 3)` as read — the
  document is written by any device. Now each line goes through `mapAltOfDoc`, the shape `altsPublish` gives: name, route and procedures
  as `raltsOfDoc`, 400 bounded points at most, short identifiers, per segment a state from `RE.CONTROLS`, an airway through `RL.viaOf`, a
  layer from `RL.LAYERS`, `proposal` true only if true; any other field is left. F208 (red before: a foreign field reached the Map).
  (197) `startFlight` puts `starting` back to false in a `finally`: an exception between the two no longer leaves the button busy until
  the reload. F204 still green.
- **13 Nov 2026 — SOG-0308, first slice: the « Procédures » block on the validated mock-up** (`modules/fuel/maquette/procedures.html`,
  Q-0047: « RÀS ! du boulot comme ça, j'aime. »; written by Features SOG). One side open. The head: fold, « Départ LFRS Nantes
  Atlantique », ONE gesture « Choisir sur la carte » (the old « Sur la carte », renamed; under the name below 480 px of container, the
  ergonomist's touch). Folded: a mark (✓ complete, ! a line waits for its choice — runway; SID / STAR when the aerodrome publishes some;
  approach when it publishes some —, ⌛ all chosen on procedures of a past cycle) and the sentence « piste 13R · MEN1A · I13R », without
  « Départ LFRS » (the other touch). Open: three lines (`[data-prow]`: rwy, main, app), each its name, its value in words, its source in
  small print (METAR, « Little Navmap, lue sur ce poste », the « Carte » link of the choice) and ONE « Changer » that opens the list of
  THAT line at its place (`cardState.change`, one at a time; « Fermer »). The lists are the `select[data-k]` of always, moved into their
  line: the choice, its writing and every rule behind them are unchanged. The runway line turns to a warning when the chosen runway is not
  the probable one, the gesture « Prendre la 13R (vent de face) » on it. The wind in words everywhere in the block (« face 12 kt · travers
  1 kt »; `wind.label` and its arrows stay the Map's). The foot « Source et cartes », folded: the reading line of always (date, Relire,
  pages not read, ground) and « Toutes les cartes du terrain »; an aerodrome with nothing read keeps its reading line in view. F209 (red
  before: no line), captures 390 and 1280 of the complete arrival and of the tail-wind warning. Not in this slice, said: the bottom sheet
  on a phone (the native list is the phone's own sheet), the runway list ordered best first with « aucun départ publié » (slice 2),
  the approach by its chart and the navaid's frequency in words (slice 3: a CIFP name « I13R » still reads « I13R »), the ATIS line restyled
  (slice 4).
- **13 Nov 2026 — SOG-0321, Fuel side: a point of the route list hovered is said to the Map** (user: « au survol d'un point sur la
  route, surlignement du point ou du tronçon sur la carte »; written by Features SOG). Each row of the route's points (and each fix of
  a procedure group) carries `data-hover-pt`; `ptHover` sends the window event `route-point-hover { id }` (BUGS SOG's contract,
  6db4e07cc: the Map highlights the point and its two legs without moving) when the point under the pointer or the focus changes, and
  `{ id: null }` out of the list, when the pointer leaves Fuel, and when Fuel is left with a point highlighted. One event per change.
  F210 (red before: nothing emitted). The profile is the Map's (`modules/maps`, its canvas): its hover is BUGS SOG's, not done here.
- **13 Nov 2026 — SOG-0308, second slice: the runway list; the ergonomist's three touches at 390** (written by Features SOG). The list:
  the probable runway first (the rule of `probableRwy`, said « la mieux orientée »), then the others by decreasing head wind (the
  order of the procedures when no wind is known), a tail wind said « vent arrière » after the wind in words, and a runway that no
  published SID (STAR) of the side serves last, « aucun départ publié » / « aucune arrivée publiée » — the rule of SOG-0301, now one
  function (`servedOf`) for the probable runway and the list. Touches (ergonomist, 15 h 27): below 480 px of container the lines, the
  folded sentence and the foot start at the card's edge (a second `@container` after the base rules, which it overrides); the folded
  sentence 6 px under « Choisir sur la carte »; the warning line overflows by 10 px each side so that its « Changer » stays on the
  right edge of the others; the foot folds with ▸ / ▾ like the sides. F211 (red before); F209 extended (red before: « Changer » of the
  warning 10 px left of the others).
- **13 Nov 2026 — SOG-0308, slice 3a: the approach line** (written by Features SOG). An approach is said in words: a CIFP name
  (« I13R », « R06-Y ») reads by its type, the ARINC 424 letter of `PR.arincApp` the other way (« ILS 13R », « RNP 06 Y »), on the line,
  in the folded sentence and in the list; any other label as it is. The source of the line: the navaid's ident and frequency from the
  published base (`aidFor`, the ILS / LOC of the runway: SOG-0176, SOG-0298 — exact for ILS and LOC only), the language's decimal sign
  (« TST 110,30 »); the whole aid line (type, runway, axis, DME) in its title; « Aides radio » keeps the whole line. F212 (red before:
  « I13R »); F127 and F65 read the new line. Slice 3b (an approach chosen by its chart only) follows, on the ergonomist's five conditions.
- **13 Nov 2026 — SOG-0330, Fuel side: « Carte » and « Données »** (user: « ILS 26 sur LFLC ne donne pas la carte de l'ILS, mais le
  tableau des data »; AeroDB 5e1cc406a fixed the chart index; written by Features SOG). On a procedure's line, « Carte » is
  `aerodb.chartUrl(proc)` when it differs from the record's `source.url`; « Données » is `source.url` (https only), a second link. A
  « chart » that is only the data page is not said « Carte »; without `chartUrl` the data page still shows. F214 (red before: one link,
  no « Données »); F95 still green.
- **13 Nov 2026 — SOG-0224 refused, then specified: the proposals in progress survive** (user: « je voulais pouvoir choisir et conserver
  le détail […] on regarde quelles sont les contraintes de faire survivre ce point au changement de page, et on code »; the ergonomist's
  specification of 16 h 31 and answers of 16 h 53; written by Features SOG). Not a second file: `cache/fuel/route_alts.json` in schema 2
  (INTEGRATION § 3 bis) — the launcher's answer bounded to the keys `RE.normalize` reads and normalized again at each reading, the time
  of the computation, the open row, the aircraft key, the base's stamp. Ends: « Prendre », « Fermer les propositions » (new), a new
  computation, another pair, another aircraft (`pickAircraft`, and an object of another aircraft read back is emptied). Stale — the user's
  rule (17 h 14, on SOG-0296: « un cache, qui périme uniquement au changement d'airac, ou s'il passe par les nats »), which replaced the
  12 h first decided: a new AIRAC cycle, the base's stamp changed, or the next UTC day for a route over the NAT; said with
  « Recalculer », never erased; the age is said before. Fuel's half of the end-to-end case: F215 (red before: schema 1, the detail lost); F201, F208, F114, F109 still green. The
  shared window of the side map and the full Map is BUGS SOG's.
- **13 Nov 2026 — SOG-0332: a NAT point written as in the NMS message is a coordinate** (user's capture of 16 h 51: a NAT route taken
  wrote « 51 5030 49 H4842 4630 » → « Points inconnus »; written by Features SOG). Cause: `frame/lib/route_text.js` `tokenize` cut every
  word at « / » (a point and its level or runway: « NTS/F280 », « LFBO/32L »), so « 51/20 » became « 51 ». The engine writes the NAT points
  as the FAA NMS message does (latitude/west longitude, half degrees in minutes). Now « DD/LL » and « DDMM/LL » are read first as a
  coordinate, north and west, bounded to the North Atlantic (latitude 20 to 75, longitude 5 to 80, the ergonomist's bounds), the name
  kept as written; out of bounds the slash keeps its old sense. Readers of `tokenize` (Fuel, the Map, Atmosphere, the report) get the same
  points. F216 (red before: « 51 »).
- **13 Nov 2026 — SOG-0331: the module's container threshold is 850 px, not 900** (V3 Frame's survey, 18 h 47: the left bar goes from
  the 56 px rail to the 210 px bar at 1 100 px of window, and the module falls from 1 010 to 858 px — every step shown, without the step bar went away just as the
  window grew, as in Missions). 850 px is the frame's `.f-cols` threshold and Missions' since f71672620; once the module reaches it,
  growing the window keeps it. F217 (A191's rule on this module; red before: 900 lost at 1 100 px).
- **13 Nov 2026 — SOG-0308 slice 3b (SOG-0298): an approach known by its chart only is CHOSEN** (user: « on doit pouvoir les choisir,
  même si on n'a pas le tracé »; the ergonomist's five conditions, 16 h 04). Written by Fuel only as `route.procedures.arr.appChart`
  `{ name, runway }` — never a false identifier in `app`; the list offers `__chart:<rank>` after the coded approaches. (1) The name is the
  base's chart name (`chartOnly`), bounded on read (`appChartOf`: 60 signs, no control character, a runway of its shape). (2) For an ILS /
  LOC chart the aid is read from the base at display (`aidFor`), never kept in the flight. (3) Coded and chart are exclusive: choosing
  one removes the other. (4) It survives the Map's write of the route (`changesOf` / `applyChanges` only touch the keys that changed).
  (5) A chart no longer in the base is said on the line (« sa carte n'est plus dans la base ») and kept selected, nothing erased. The
  line says « VOR 31R — par sa carte : ni tracé ni distance » with its chart. The chart-only lines (SOG-0248) are read with the
  approach's list open, as the mock-up (`maquette/procedures_carte_390.png`); « pas d'approche » stays said. F213 (red before); F150
  follows the new rule (selectable). Map readers of `route.procedures` played: D53, D54, D171, D224.
- **13 Nov 2026 — SOG-0296, the cause: two requests, the head route first** (the user: « il faut traiter la root cause »; measured by
  AeroDB, LFOE → KDEN: 3.0 s without alternatives, 25.3 s with, the same head route; AeroDB's `alternatives_budget`, da64b03c9; the
  ergonomist's way, 21 h 36). (a) `routeArgs` asks route/compute WITHOUT `alternatives`; the head route is drawn at once with
  « Variantes en recherche… » (`S.ralts.more`). (b) `altsMore` then sends the same fields plus `alternatives: true`; its variants are ADDED
  under the head route (never replaced; three routes at most; a route already there (same text, level and name) is not repeated; the raw answers appended to
  `answer`, so route_alts.json schema 2 follows the two times). A failure or a stop keeps the first and says so (`data-rmore`). (c) After a
  write of the flight, an input changed during the second (`argsKey`: the request's fields, the planned time instead of the clock's date)
  aborts it (`RE.run`'s signal → regen/job/cancel), waits for its end, and asks (a) again; a new request or « Fermer les propositions »
  stops it too. (d) `RE.normalize` reads the answer's `cache: { hit, computedAt }`: « Du cache, calculé à … » on the head line (the time
  is the computation's, which the stale rule reads) and « Variantes du cache, calculées à … ». A refused plan's proposals come with the
  first answer: no second request. F218 (red before); F109 and F157 follow (two requests); the Map's readers D126, D136, D140, D144,
  D154, D159, D164, D177, D193, D201, D202, D231 played.
- **13 Nov 2026 — SOG-0308 slice 4 widened to SOG-0325 (display): a « Terrain » line on the arrival, the ATIS line carries everything**
  (the user, 15 h 49: « le qnh d'arrivée, l'information ATIS (lettre, piste, qnh, vents) si contrôlée, et l'altitude du terrain »; the
  ergonomist's lines). `atis.js` reads, from the most recent fresh ATIS of the side (`atisInfo`), the QNH (`qnhOfText`: « QNH 1016 »,
  « Q1016 », « ALTIMETER 2992 » / « A2992 » converted, one value or nothing, 900 to 1100 hPa) and the wind (`windOfText`: « WIND 130/12KT »,
  a METAR group, calm; two winds or a variable one: nothing) — never the text. The ATIS line is « ATIS F · VATSIM · piste 13R · QNH 1016
  · 130° / 12 kt · 1655Z », one per network that says a runway, a QNH or a wind, kept when its runway is the flight's (only its gesture
  goes); its gesture is a bordered button as in the mock-up (`maquette/procedures_atis_390.png`). The « Terrain » line (no « Changer »:
  information, not a choice; `data-terrainrow`, not a `data-prow`): the elevation from the base (`aerodb.aerodromes`, asked once), then
  each QNH, the ATIS's first, the METAR's with its time when it differs; « QNH inconnu » without either; nothing invented. NOT done here:
  keeping these values in the flight with their time and source (the contract `arr_info` is proposed to the ergonomist; the flight
  follow of BUGS SOG and the report will read it). F219 (red before); F152 follows (the new line, the trap ATIS gives its wind).
- **13 Nov 2026 — SOG-0325 (write): `arr_info` in the flight, on a gesture only** (the ergonomist's contract, 23 h 00; INTEGRATION § 3).
  `arrInfoKeep` writes { icao, elev_ft, elev_src, qnh [ATIS first, then METAR, each with its time], atis | null } on « Lire la météo
  des terrains », « Démarrer » and the procedures' « Lire » / « Relire » — never on a timer nor on a METAR read by itself (SOG-0209) — and
  only when a value changed. `CF.FUEL_FIELDS` gains `arr_info` in this commit (the exception granted: the field and its writer in one
  commit); `CF.arrInfoOf` reads it bounded (hPa 850 to 1090, the bounds `qnhOfText` and the screen now use too). F220 (red before);
  the readers of the flight played: journeys P1, P2, P3 (Map, Météo, report, Mes vols) and D30, D31.
- **13 Nov 2026 — two touches of the procedures block** (read by the ergonomist on the user's captures of 16 h 52 / 16 h 53, with
  SOG-0332). (1) The runway line is a warning only for a TAILWIND (1 kt or more on the chosen runway): KDEN « 16L — face 3 kt » was
  in warning because 25 was better oriented; now a headwind runway keeps a calm line and the best one is offered under it (« Prendre la
  25 »). (2) An approach's coded name reads in words for every ARINC 424 letter: H → « RNP AR » (KTPA « H01LZ » → « RNP AR 01L Z »),
  P → GPS, X → LDA, B → LOC BC, the suffix letter with or without its dash. F221 (red before).
  (3, the ergonomist at 23 h 36, on the capture of slice 4) When an ATIS gives the runway in use, « Prendre la piste de l'ATIS »
  is the ONLY gesture (the controller's choice): « Prendre la 31L (vent de face) » beside it contradicted it; the wind suggestion
  comes back only without an ATIS runway. F152 (red before: two gestures).
- **14 Nov 2026 — SOG-0263, the NAT screen: a proposed route says its NAT tracks** (AeroDB's `nat` per alternative, `view.nat_of`:
  { tracks, issued, stale }). `RE.normalize` keeps it bounded (`natOf`: track letters, one or two capitals, six at most; the date at its
  form; stale only when true); the row says « via NAT A » under its controlled share, and in amber « périmée : routes NAT du 13/11 »
  when the engine took stale tracks. Kept in route_alts.json's `answer` like the rest (read again by `RE.normalize`). F123 extended
  (red before).
- **14 Nov 2026 — SOG-0322: without the launcher, the route step says why there is no computation** (the user, from the published
  site: « pas de compute A-B ? que faut-il pour ça ? »; the ergonomist's answer of 13 Nov, 14 h 44: the engine is the launcher's Python;
  SOG-0129 would bring it into the page). When `RE.available` says no, a muted line « Le calcul d'itinéraire demande le lanceur du
  poste. » stands where the two buttons would be; with the launcher, the buttons and no line. F109 extended (red before).
- **14 Nov 2026 — SOG-0337: the wait for the first synchronisation promises no duration** (the ergonomist: during a GitLab rate limit
  V3 Frame shows « GitLab limite les requêtes : reprise dans n s »; Fuel's line « … les commandes reviennent dans quelques secondes »
  contradicted it). `waitFlight` now only says it waits for the first synchronisation. The controls still come back after
  FLIGHT_WAIT_MS (4 s) on an empty flight, said by `lateFlight`; the flight itself comes when the synchronisation does. F84 extended
  (red before).
- **14 Nov 2026 — SOG-0210, second refusal (13 Nov 16 h 53, KDEN, read by the ergonomist on 14 Nov)**. (1) « pas de meteo sur la
  piste… Une fois qu'on a choisi la piste conseillée, la météo apparaît »: the captures 165228 / 165309 show the weather of the mount
  served from the reserve (« Hors réseau : dernières valeurs lues … 15:35Z ») without KDEN's METAR; only a runway choice (the flight
  changed → scheduleWx) read it again. Now a side of the card without wind asks for the read (`host.wantWind`: one attempt every 15 s
  at most, 4 per aerodrome and opening; offline, only a timer that asks again later); the Piste line « à choisir » says the METAR and
  offers the best runway as soon as it is read. F222 (red before: the fixture answers the arrival's METAR only 6 s after the opening's
  reads). (2) « rien ne me dit que les données viennent de lnm … une popup discrète qui disparaît. rien sur la zone de choix »: the
  side's warning line now shows as soon as its lists come from Little Navmap (`procLnmLists`), before any choice, and the Arrivée /
  Départ / Approche lines carry « Little Navmap, lue sur ce poste » when their whole list comes from it, chosen or not. F223 (red
  before); F203 unchanged.
- **14 Nov 2026 — SOG-0345: the procedures block is never a bare title** (the user's iPhone photo, 11 h 15: « Procédures » and nothing;
  survey: LFPO and EIDW are in the private repository, `render()` waited for every read of both sides — runways, procedures, coverage,
  coords, catalogue — some unbounded (A15) — before painting anything). The ergonomist's agreement (12 h 21) with three points: (a) each
  side is painted as soon as ITS model is there, and the last model of the aerodrome (`keptModels`) is painted first, never replaced by a
  waiting line; (b) what is missing says « Lecture des procédures de LFML… », then at the bound (`SIDE_WAIT`, 8 s, the read goes on)
  « pas encore lues ; elles se lisent depuis le poste », or, when `ctx.data.status().rateLimit` says the repository limits the requests,
  the frame banner's own sentence (SOG-0337); (c) the bound is on the whole side, so an unbounded read below (zone manifest, meta) no
  longer leaves a bare title. F224 (red before at 390: LFML's reads held); the 86 cases of the block and D224 green.
- **14 Nov 2026 — SOG-0352: the NAT tracks said at the Route step, before « Calculer A → B »** (the ergonomist with AeroDB's line: the
  NAT message is read by the LAUNCHER from the FAA and published with the base; a phone reads only that copy and cannot refresh it).
  When the departure and the arrival are on either side of the North Atlantic (`natCrossing`: one east of 25° W, the other west of
  50° W, both north of 15° N), a line above the buttons reads `aerodb.natState()` — the date and the validity come from the message,
  never a fixed duration: « Routes NAT du 14/11, valides jusqu'à 19:00Z », else, with the launcher, « pas lues aujourd'hui » / « du …
  : périmées » and ONE gesture « Lire les routes NAT du jour » (`aerodb.natEnsure`: the launcher's base/update of the nat zone; a busy
  launcher or a failure said); without it, the published copy's date (« … publiées depuis le poste : périmées » / « aucune copie
  publiée depuis le poste »), no gesture. The monthly reminder lives in modules/data/later.js (Réglages' Données screen) and is not
  touched here. F225 (red before).
- **14 Nov 2026 — SOG-0161, its rests: a proposal never presented as a route** (AeroDB 329847a19: the answer carries `status` computed |
  proposal | none and, for a proposal, « Aucune route calculée : <raison>. Propositions de repli à examiner… »). `RE.normalize` keeps
  `status` (derived from the routes for an older answer). Without a computed route the list opens on « Pas de route calculée » and the
  engine's sentence, then the proposals apart (« Propositions non validées », each « Proposition n » with its controlled share); their
  button says « Prendre cette proposition ». On a narrow module the button goes under the text (the text never squeezed, as SOG-0344),
  side by side from 600 px. F226 (red before; EIDW → KBOS, a simulated answer); F125 unchanged.
- **16 Nov 2026 — SOG-0372: « Lire les routes NAT du jour » rewrites its line without reloading; proposals through NAT tracks of another
  day go** (the user's workstation, 8 h 30: « semble réussir, mais échoue silencieusement »; reloaded at 8 h 36, the line said the tracks of
  16/11). Cause, in aerodb: the launcher writes the nat zone outside the data layer, and `natEnsure` re-read the frame's kept copy and the
  list of cycles read before — the old message again; it now revalidates the zone's paths and the manifest before answering (as
  fetchProcedures), a call during a running job waits for it (`joined`), a call refused within 5 minutes after a failure carries `retryAt`
  (K277, red before). In Fuel: while reading, the line says only « Lecture des routes NAT… »; then the tracks, or the reason in the line
  (busy, next try at …, failed, message without newer tracks) instead of a passing notification; a line asked during another is redone,
  never dropped. When valid tracks of day D are read (the line, or the list read again from route_alts.json), a displayed route whose
  `nat` is stale or issued another day is removed from the list, the kept answer and the Map, and « Routes NAT du D lues : … retirées »
  offers « Recalculer »; a NEW computation is never pruned. F227 (red before); F225, D181, L1, L88, L94, L98 unchanged.
- **16 Nov 2026 — SOG-0372 (c), points 1 and 2: a taken route says no unknown point for its NAT track nor for the chosen STAR** (the
  user's capture: « Points inconnus : NATG, NICSO, PARCH4 » after « Prendre cette proposition »; the survey: routeTake copies the engine's
  text, route_text reads « NATG » as a point name and knows only the European procedure form, digit + letter). The ergonomist's decision
  at 9 h 00: (1) `NAT` + one letter, between two words of the route, is a NAT track (`RM.NAT_TRACK`), kept as written; (2) a word EQUAL to
  the name of the SID or STAR chosen in Procédures (`routeModel({ procs })`, Fuel's `chosenProcNames`) is that procedure — by equality,
  never by a pattern for the American form (« ZZZZZ5 » stays a point). (3), the engine's positions for points such as NICSO, waits for
  AeroDB. F228 (red before, on the capture's route); F8, F69, F87, F94, F114, F115, F134, F216, K14, K28, K31 unchanged.
- **16 Nov 2026 — SOG-0372 (c), point 3: the points the engine placed for a taken route are known to the Route field** (NICSO
  « inconnu » in the user's capture; AeroDB afac50be9: each route of the answer carries `points: [{id, lat, lon}]`). `RE.normalize` reads
  them as an untrusted input (`pointsOf`: 600 at most, own properties, identifier by pattern — a name of 2 to 12 signs or a NAT point
  « 54/50 » —, latitude ±90, longitude ±180, 5 decimals, one name once); they stay with the answer kept on the device
  (cache/fuel/route_alts.json). « Prendre » keeps them in memory (`S.takenPts`, for this departure and arrival) and `knownPoints` adds them
  after the flight's own points, aerodb always first; the field then writes the resolved points into `route.points` as for any point —
  no new field or file in data/. A point out of bounds stays « inconnu ». F229 (red before; a simulated answer).
- **16 Nov 2026 — SOG-0372, follow-up: a NAT track of the field absent from the day's tracks read is said calmly** (the ergonomist at
  9 h 37: the capture's « NATG » came from the tracks of 14/11; those of 16/11 are A to E, S to Z). `routeModel` returns `natTracks` (the
  letters kept by rule 1); `natTrackWarn` compares them with `aerodb.nat()` when `natState` says the tracks are valid — the letters read
  are an untrusted input (60 at most, one or two capitals) — and writes « Route NAT G : absente des routes du 16/11 » on a muted line
  (`[data-natwarn]`), never « point inconnu »; tracks not read or stale: nothing. Asked again after each route reading and after the NAT
  line (a read of the day's tracks). F230 (red before).
- **16 Nov 2026 — SOG-0374: « Lire les départs dans le paquet du Royaume-Uni »** (the user: « pas de SID sur EGLL ? »; AeroDB 9fd52890c
  reads the SIDs of EGLL in part from the NATS eAIP package unzipped in the launcher's Downloads; no screen called it). The gesture is in
  the discreet line of « Source et cartes » of the DEPARTURE, next to « Relire » and « Lire depuis Little Navmap »: an aerodrome EG.., the
  workstation's own launcher (not a pair), `aerodb.fetchProcedures(icao, { source: 'ukpkg' })`; one at a time. Its answer is kept per
  aerodrome and said IN the line (`[data-ukres]`), never a notification alone: « n SID lues en partie (point de sortie et niveaux) »,
  `not-personal` → the personal-use box in Data, `no-package` → download and unzip it from NATS, otherwise the launcher's sentence (bounded,
  escaped). A SID with `partial` is listed like another, marked « en partie »; chosen, its line says « lue en partie : point de sortie et
  niveaux ; tracé non lu, voir la carte »; a source with `cycle_unknown` (or a cycle written 1970-01-01) says « cycle inconnu », never 1970.
  F231 (red before; aerodb's answer held by the case, invented EGLL records). Seen for the Map, not changed (its file): with a runway
  chosen, `expandedPath` turns a one-point SID into a « sid » leg threshold → exit point.
- **16 Nov 2026 — SOG-0380: « Contrôler » never sends the « aerodrome/runway » word as a point** (the user, 14 h 39, 24595511f: « Point
  inconnu dans AeroDB : LFPO/02 » on EGLL MAY Y47 DRAKE DCT SITET A34 LGL H20 BOBSA BOBSA9E LFPO/02). The page sent the field's text as it
  is (`RE.request`, `route`), and the field writes the chosen runway after the aerodrome (SOG-0089); the engine looked « LFPO/02 » up as a
  point. Now the word of the departure or the arrival is sent as the aerodrome alone and its runway goes to `rwyDep` / `rwyArr` when none is
  chosen (a chosen one stays); another aerodrome's word is not touched; the name of the SID or the STAR stays (the engine reads it as a
  procedure, AeroDB SOG-0371 b). The field keeps its text. F233 (red before, the route of the report).
- **16 Nov 2026 — SOG-0375: the position of a point read in X-Plane is never written with the flight** (the user, Q-0061: « corriger »;
  SOG-0153: data read on the device from Navigraph / Jeppesen stays in memory, never written nor exported). Every reading of Fuel that
  places a point (the route field and « Auto » through route_model, « Ajouter un point », « Direct vers », the drawing of the proposals)
  asks aerodb through `xpBase`, which notes each position answered `local: true, source: 'xplane'` (key « ID|lat|lon », page memory,
  20 000 at most); the points of a procedure read on this device (X-Plane fallback, Little Navmap) are noted too. `writeFlight` writes
  `xpStrip(flight)`: such a point keeps its name and other fields, loses `lat`/`lon`, gains `local: 'xplane'`; the flight in memory keeps the
  position (distance, quote). A flight read back (the record, another writer) gets the kept position again (`xpRestore`, a new object,
  the record read is never changed); without it (another device, the page reopened) the name stays and the route reading places it again.
  Matching by name AND position: a published point of the same name elsewhere is written as before. Not changed: the EUROCONTROL FRA
  workbook (another nature, decided), flights already written, `cache/fuel/route_alts.json` (device cache, never sent). F232 (red before).
  With it, audit 219: the launcher's sentence in Procedures loses the format marks (`\p{Cf}`: U+202E, U+200B…) like the control
  characters; F231 extended (red before).
- **16 Nov 2026 — a route change made during a reading of the route is never overwritten by it** (F232 red 3 times in 3 at Sécurisation
  and 3 in 5 at the ergonomist: « Direct vers » applied while the reading of the route started by the mount was in progress was lost,
  the flight written with the route of before; not caused by SOG-0375, revealed by its case). `resolveRoute` kept the route OBJECT across
  the wait of `RM.routeModel` and, when the object was the same, took the reading as current; « Ajouter un point » and « Direct vers »
  change that object IN PLACE (points, then the text through `routeEdited`), so a reading ending before the next write (300 ms) wrote its
  points (and, at the exit of the field, its text) over the newer route. Now the text, departure and arrival read are taken as VALUES
  before the wait and the route of after is compared with them, the object the same or not; a change re-reads the newer route. F235
  (red before 3 times in 3: the reading held by the case, released right after « Ajouter un point »); F232 no longer waits for the end of
  the mount before « Appliquer » (8 times green in a row).
- **16 Nov 2026 — SOG-0372, the crossing follows the NAT track of the day** (the user's refusal, 14 h 53: « les nats sont bonnes, mais on a
  toujours des tracés directs entre Dublin et JFK »; the ergonomist at 15 h 10). « NATG » was kept as a word between its entry and its exit
  (SOG-0372 c 1) but never unfolded: route.points went straight from the entry to the exit, and so did the Map, the distance and the quote.
  Now `RM.routeModel(text, { nat })` unfolds each kept NAT word (`unfoldNat`): the points of the day's track of that letter between the
  entry (the point before the word) and the exit (the point after it), when both are on the track in that order (same name, or same
  position within 0.1°); inserted points carry `nat: <letter>`; the text keeps « NATG ». `nat` comes from `natForModel` — aerodb.natTracks()
  when `natState` is present and not expired, kept per reading (from | validUntil) — and is asked only when the text carries a NAT word;
  the tracks are an untrusted input (one letter, 40 points at most, finite bounded numbers, ids of 12 signs). Not unfolded, the crossing
  stays direct and `[data-natwarn]` SAYS it: the day's tracks not read or stale → « Route NAT G : routes du jour non lues, traversée tracée
  en direct » (F230's « stale: nothing » changed by this decision), entry or exit not on the track → « … entrée ou sortie hors de la route
  du 16/11, traversée tracée en direct », a letter absent → the line of before (natTrackGone). The proposals drawn on the Map (`altsPublish`)
  and « Auto » unfold the same way. F236 (red before); F230 updated. The legs after the exit (an American airway not built in the base, a
  STAR of KJFK not read) are data (SOG-0354), not this.
- **16 Nov 2026 — SOG-0377: a SID or a STAR chosen: one drawing of its side, one write of the flight** (the user, 9 h 16: « après avoir
  choisi ou modifié une star / sid sur un trajet, il y a une longue phase de refresh. y a-t-il un cache local ? »). Survey (test bench, LFRS →
  LFML): screen still 2.1 to 2.4 s after the choice; no launcher, no repository read, aerodb answers from the page's memory (≤ 5 ms in all);
  but the WHOLE card drawn at the choice (the other aerodrome asked again: procedures, coverage, chartOnly) and again at 2.1 s when the
  weather came back, and the flight written twice (the shared profile after the procedures were read, then the route read again).
  Decided by the ergonomist, (a) (b) (c): (c) `choose` draws its side only (`render(side)`: the other side keeps its last model,
  `keptModels`); (b) the weather that comes back calls `P.windSync()`: the card is drawn again only when the wind of a side changed or a side
  still waits for its METAR (SOG-0210's retries, the 15 s timer included); (a) the flight is written once per choice: `procsSettled` leaves
  the write to the route reading it starts (`procsToText` says so), the end of that reading writes it (or `writeAfterProcs` when the
  procedures are not read yet), and `shareProfile` does not write during a series of choices (`P.settling()`) nor during a route reading
  (`routeReading()`, 5 s at most). F234 (red before: the other aerodrome asked, two writes).
- **16 Nov 2026 — SOG-0354: the waiting line of a transoceanic search says « jusqu'à 20 secondes »** (AeroDB: Dublin → New York now
  found in about 16 s instead of a proposal in 8; the answer carries `budget: { ocean, head_s, search_s, total_s }`, known only at the
  answer). `oceanCrossing(route)` is the engine's criterion — one end of route.points west of 35° W, the other east of 15° W, both with a
  position — and while « Calculer A → B » or « Contrôler » waits, `[data-rocean]` under « Calcul en cours… » says « Vol transocéanique : la
  recherche peut prendre jusqu'à 20 secondes »; the answer replaces the box (nothing more when it is a route). Not the NAT line's criterion
  (natCrossing: 25° W / 50° W, north of 15° N), which says the state of the tracks. F237 (red before), capture at 390 × 667.
- **16 Nov 2026 — SOG-0354: a written airway the base does not join is said by a FIXED line** (the ergonomist: « une notification
  passe, une ligne reste »; the North American word « N260B-N271B » of the engine's Dublin → New York route, the US zone not built). The
  word stays in the text and the leg is direct (route_model `badAirways`, as before); instead of a passing notification once per text,
  `[data-awywarn]`, a muted line under the NAT one, says « Voie N260B-N271B : non reliée dans la base, tronçon tracé en direct » for each
  such airway (12 at most) and follows every reading of the text (gone with the airway). F68 updated (red before: the notification only).
- **16 Nov 2026 — SOG-0354 L2b (3): an ocean flight asks the cutting by sections and says the proof of each section** (AeroDB
  39e81766c: route/compute `sections: true`, view.sections = { candidates, tried, chosen, cost, sections: [{ name, from, to, nm, cost,
  expanded, seconds, proof: computed | published }] }, null when the option does not apply; the user's priority: the route computation).
  `routeArgs` passes `sections: oceanCrossing(route)` for « Calculer A → B » (never for « Contrôler », never for a flight that does not
  cross); `RE.request` writes `sections: true` only then. `RE.normalize` reads `res.sections` as an untrusted input (`proofOf`: own
  properties, six sections at most, the proof « published » or « computed » only — another proof: the section is left out —, both ends by
  the point pattern, the distance bounded; the letter of the NAT track from the name « track E » of a published section) and gives it to
  the FIRST plan only, when it is the computed route (never a fallback proposal); the stored answer (route_alts.json) is normalized again on
  reload, so the proof survives. The line of that route says, under its route, `[data-proof]`: « EIDW–DOGAL : calculée · DOGAL–54/50 :
  publiée, route NAT E du 16/11 · 54/50–KJFK : calculée » (the day is the route's nat.issued; without it « publiée, route NAT E »).
  Nothing when view.sections is null. F238 (red expected on the parent: no `sections` asked, no proof line).
- **16 Nov 2026 — SOG-0354, the next step of the engine read: the free route created, the tracks set aside, the departure time not given**
  (AeroDB: a section may carry the proof `created` — the FREE route created when no NAT track of the day suits, `sections.source =
  'random'`, `sections.free = { label, ok, entry, exit, points, nm }` —, `sections.rejected = [{ track, code, text }]`, `sections.depart =
  { time, basis: 'request' | 'none' }` — never 'now': the decision of 16/11 in the evening, to keep the user's rule of 13/11; the page
  wrote the contract as announced by the ergonomics session). `proofOf` gives `{ list, rejected, noTime }`: `created` joins the proofs
  read (« DOGAL–54/50 : route libre, créée »; before, left out as forged); `rejected` six at most, the letter by pattern, the sentence
  bounded to 160 signs without control characters nor format marks, a leading « route NAT E : » removed, said in a CLOSED fold
  `[data-proofrejs]` whose summary gives the count (« 6 routes NAT du jour écartées »; the user: « trop d'infos tue l'info »), one reason
  each once open (`[data-proofrej]`, « Route NAT E écartée : … »), nothing without a track set aside; `depart.basis === 'none'` → « Heure de
  départ non donnée : validité horaire des routes NAT non vérifiée » (`[data-proofnotime]`). And the mention « via NAT E » is preceded by a
  space (the capture of F238 showed « 0 écartvia NAT E »). F239 (red on the parent: the created section left out, no fold, no line of the
  departure time, no space).
- **16 Nov 2026 — SOG-0389, the routes through the eastbound NAT tracks no longer removed** (the user, KABQ → EGLL FL350 at 21:35Z:
  « une route apparaît furtivement, puis disparaît. 3 variantes, qui disparaissent également. au final, direct entre adep et adest. »;
  the launcher had given two good answers, through NAT V, R and S; route_alts.json was rewritten empty two seconds later). The cause:
  `natDrop` (SOG-0372 b) compared the `issued` day of a route's NAT track with the DAY of the message read; but `issued` is the start of
  THAT track's validity (nat_layer: `t['from']`), and `natState().from` the earliest start of the message: the westbound tracks of the
  day start on 16/11, the eastbound ones of the night on 17/11 — every eastbound route was taken for « another day » and removed at the
  next redraw of the NAT line, leaving the flight's own direct. Now a route is of another message when it is stale or its track starts
  BEFORE the day the message read starts (`natBefore(issued, from)`, the year of the message within six months; false without a
  readable day: nothing removed on a doubt). F241 (red on the parent: the eastbound routes removed). Seen in passing, not in this lot:
  the page's route pattern `^[A-Z0-9/]{1,16}$` drops a North American route token such as « N10A-N20B » from the route text.
- **16 Nov 2026 — SOG-0390, a compound airway name kept in the launcher's route** (seen on the KABQ → EGLL answers of SOG-0389: the
  North American routes « N10A-N20B », « N30B-N40B », « N50B-N60A » between the US airways and the NAT entry; the page's pattern
  `^[A-Z0-9/]{1,16}$` dropped them, so a route taken would have read its two points without the airway between them). `RE.ROUTE_WORD` accepts an
  identifier, a NAT point, or a compound airway name — letters and digits joined by hyphens, four parts at most, the parts in the form
  of an airway (`[A-Z]{1,2}\d{1,4}[A-Z]?`) —, 24 signs at most; anything else is still left out. `RE.routeWords` is used by the three
  readers of a route of the launcher (`altOf`, the list read again from route_alts.json, the list for the Map); a segment's `via` is
  bounded at 24. The Route field already read a compound airway (route_model `AIRWAY_WORD`, kept in the text, the leg drawn by the
  airway when the base knows it). Shown as text (`esc`). And « 0 écart » is held by a no-break space (the capture of F241 at 390 px cut
  « 0 / écart »). F242 (red on the parent: the token dropped from the route line and from the
  flight).
- **16 Nov 2026 — SOG-0389 (b), the level of the computation said** (the user: « KABQ → EGLL … La route ne prend pas les nats. »;
  AeroDB measured: from FL340 to FL400 the NAT track V is taken; the flight had no level, the page sent no `fl`, the engine took FL180
  and set every NAT track aside for the level; nothing on the screen said FL180 was not the flight's level). `RE.normalize(res, action,
  asked)` gives `level = { fl, basis: 'request' | 'default' }`: `sections.fl` / `sections.fl_basis` of the engine first (announced by
  AeroDB, read as untrusted: FL an integer 10 to 660, the basis one of two words), then `level` of an answer kept on the device
  (`answerOf` stores it in route_alts.json, so a reload says the same), then the request itself (no `fl` → the engine's default level).
  `basis === 'default'` → a line at the head of the route, « Niveau non donné : route calculée à FL180 par défaut » (`[data-rnolevel]`),
  with « Donner le niveau » (`data-do="rgolevel"`: the Flight step, the Level field centred and focused); the grey FL of a route line at
  that level reads « FL180 par défaut », never as the flight's level. `proofOf` keeps for each NAT track set aside its `code` (direction,
  level, time, rad, network; '' otherwise) and its `levels` (integers FL10 to FL660, twenty at most, sorted) — not shown yet: the line
  « Aucune route NAT à FLxxx » and « Recalculer à FLxxx » wait for Q-0072. F240 (red on the parent: no line, the FL plain, no code nor
  levels kept).
- **17 Nov 2026 — SOG-0393, the rows of the Flight step aligned** (the user, metro on a computer: « arranger les champs décalés »;
  measured on the capture and at 630 px: « (heure locale de l'appareil) » wrapped under « Date du vol » and pushed the date field 24 px
  below the level field; « Auto » overflowed the 7.5 em column of the level and touched the date field; « auto · 1:49 » touched
  « Famille », no space between the rows). The precision passes UNDER the date field, one line of reserved height as « auto · 1:49 »
  under the level (`wxDateParts()`: the label and the precision, cut at « ( » of the same translation row; `[data-datenote]`); it is
  now said on the phone too, where it was hidden. The level column takes the width of its field (3.5 em) and « Auto »; 8 px between the
  rows (aerodromes, level and date, family and series). Measured, not changed: the three aerodrome fields already had ONE width (162 px
  each on the capture) — what reads as « narrower » is the gap: the ⇄ column between departure and arrival, 8 px between arrival and
  alternate (one exception, found by Essais at 390 px in cupertino, French: the label « Dégagement », wider than its column, widened
  the inner grid of its field and the field by 2.3 px — the inner column of an aerodrome field is now bounded to its cell). No change
  of behaviour. F243, five designs at 390, 630 and 1 280 px (red on the parent at 630: the two fields at
  different tops, « Auto » on the date, no note under the field); F6 reads the label and the note.
- **17 Nov 2026 — SOG-0399 (lot 1), the alternate fuel counts the go-around and the approach** (the user: « vérifier que l'emport
  supplémentaire couvre bien la remise des gaz, la montée et la croisière, la descente et l'approche »; my reading of 17/11: the
  go-around at the destination and the approach at the alternate were never counted, and with the sheet's alternate flow and TAS the
  leg was one average cruise — a DEFECT of the quote, the alternate under-estimated). Three parts, shown above the alternate total in
  the quote's detail: the go-around (flat minutes at the climb flow of the quote, `q.climb.ff`, else the cruise flow), the leg (as
  before, its nature said: « moyenne de la fiche » or « montée, croisière, descente calculées »), the approach (flat minutes at the
  holding flow, the final reserve's: `reserveFuelFlowPerHour`, else 65 % of the cruise flow). Flat minutes: the sheet's
  `alternate.goAroundMin` / `alternate.approachMin` (a number 0 to 60), else the named constants `ALTN_GOAROUND_MIN` = 5 and
  `ALTN_APPROACH_MIN` = 10, values pending Q-0076; said « forfait » or « forfait de la fiche ». The leg's distance and course are now
  the straight line (rhumb line: the rule of a direct), no longer the great circle. The final reserve stays its own line (never counted
  twice). The quote's total rises by the two allowances. The two sheet fields are read as soon as a sheet carries them; their entry
  in the sheet editor is a line of the schema in frame/aerodb/sheets.js (AeroDB's file: asked, not done here). F246 (red on the parent:
  no part); F138 follows the rhumb line and reads the leg in its part.
- **17 Nov 2026 — SOG-0391 (b), the free route said at the head** (the user: « surpris par le trajet, à cheval entre NAT echo et NAT
  romeo »; the engine followed the rule — departure taken at the clock, the ocean entry long after the eastbound window — and nothing
  said it without opening a fold). AeroDB 779cae699 gives the hour as FIELDS: each track set aside for the time carries `at`, `entry`,
  `from`, `to`; `sections.entry` the ocean entry of the route taken. `proofOf` reads them as untrusted input (`isoMinute`: an ISO UTC
  hour to the minute, an offset refused; the entry by pattern) and counts the causes over forty tracks at most (`cause`: time, level,
  direction; the earliest passage; the window of the message) — never the words of a reason. One line per computation, from the HEAD
  route only (proof « created »; a variant alone through a free route keeps its fold), under « Calculé à … », above « Niveau non
  donné » (both stay when the level is in cause and the flight has none), no button (Q-0072): the time (« Route libre : aucune route
  NAT valable à l'entrée de l'océan vers 13 h 32 Z (routes vers l'est : 01 h 00 – 08 h 00 Z) »), the level (« aucune route NAT
  n'offre le FL350 »), or both with their number; the direction said by the engine (`sections.direction`, east | west, asked of
  AeroDB for (a)), never guessed from the departure and arrival: absent, the parenthesis is omitted. A flight without time ends
  it with « Départ pris à 07 h 57 Z (maintenant). »: the hour the engine says it took (`sections.depart.time`), else the hour of the
  request, kept with the answer (`depart: { time, now }`, `now` set on the request when `planned_at` is empty, read by the page only,
  never sent) — never the clock of the drawing; nothing when the engine took no hour (`depart.basis` « none »). The answer kept in
  route_alts.json now keeps the keys of `sections` that proofOf and levelOf read (`RE.sectionsKept`), so the proof and the line read
  the same after a reload. Hours in Z, to the minute (« 13 h 32 Z » in French, held by no-break spaces, « 13:32Z » otherwise). F244 (red on the parent: no line).
- **17 Nov 2026 — SOG-0391 (b bis), « Recalculer à FLxxx »** (Q-0072 answered by the user, choice 0). On the free-route line, when the
  level is in cause, the time too or not, and IF AND ONLY IF at least one track set aside for the level passes its entry within its
  window (`at` between `from` and `to`, the fields AeroDB adds to the code `level` too) or has no such fields (a flight without time:
  the validity is not checked) — the rule of the ergonomist, 17 Nov at 9 h 23, in place of my « level alone »: that morning track Z,
  set aside for the level, passed outside its window, and a button would have promised a NAT track that would not have come. The
  level offered is the nearest to the one computed among the `levels` of THESE tracks (`cause.levels`, forty tracks read at most,
  integers FL10 to FL660, twenty at most; a tie goes to the higher level). The tap sets the level of the flight as a typed level would
  (`setLevel`, « Auto » off) and computes again (`recomputeAt`), nothing else. F245: a button expected (a track outside its window
  left out of the choice), a button refused (every track of the level outside its window), the time and the level in cause (red on
  the parent: no button).
- **17 Nov 2026 — SOG-0400, taking an itinerary never computes again** (cause proved by V3 Frame: « Calculer » during a slow upload
  waited 38 s, and an itinerary chosen while the variants were being computed RELAUNCHED a computation). `routeTake` stops the request of
  the variants in progress (`altsMoreStop`: the job cancelled, `S.raltsMore` cleared at once) before it writes the route text; the
  write of the flight then finds no request to check (`altsMoreCheck`) and asks nothing. A changed input typed by hand during the
  search still cancels and asks the head route again (SOG-0296 c, F218). F248 (red on the parent: a second « compute » posted after
  the take).
- **17 Nov 2026 — SOG-0408, « 51/20 » kept once the route is resolved** (my reading of F216, unstable under load: it read the Route
  field just after Tab; the text written again from the resolved points — `textFromPoints` → `pointWord` — wrote a NAT point « 51/20 »
  as « 5100N02000W », its name failing both `NAME` and `ICAO_LL`; read before that rewrite the case passed alone, after it under load).
  `pointWord` keeps the writing of the NAT message for a point inside tokenize's North Atlantic bounds without a level; with a level,
  its ICAO coordinates (« 51/20/F280 » would not read back). F216 now waits for the normalised text (its « DCT ») before reading: red
  on the parent, deterministic.
- **17 Nov 2026 — SOG-0400, the part of Fuel at the opening: the register wait at 3 s, the times of the opening** (measured by V3
  Frame: the result said « Chargement des aéronefs et fiches… » for 8.3 s when aerodb's aircraft register did not answer —
  `REFS_WAIT_MS` was 8 000). (1) `REFS_WAIT_MS` = 3 000: past it, the opening goes on and the quote is drawn with what exists (no sheet
  if need be, said as before); the register arriving later is read (the sheets too) and the screen drawn again, as a change of aerodb
  already did. (2) The times of the opening — `mount` (first drawing), `flight` (current flight read or its wait over), `choice` (register
  and sheets set, the aircraft applied), `result` (first result drawn), and `registry` (ms of a late register) — in the device document
  cache/fuel/mount_timing.json `{ schema: 1, at, ms, registry: ok | late | arrived }`, as route_timing.json for a route computation;
  written once the result is drawn, again when a late register arrives. No help change: nothing new to read on the screen, only less
  waiting. F249 (the register's script held back by the network; red on the parent: the result waits about 8 s, no document).
- **17 Nov 2026 — SOG-0402, « Copier pour Eurocontrol »** (the user, after Eurocontrol refused a route: « tu pourrait génerer un copy
  paste vers eurocontrol, au bon format »; the ergonomist's version 2 after my five objections). A pure writer, modules/fuel/fpl.js
  (`message`, `item15`, `coordWord`, `speedLevel`, `eobtOf`), built on route_text's `tokenize`: the ICAO message (Doc 4444,
  appendix 2) one item per line — item 7 the identification (neutral `CHECK01` by default, a field of the fold changes it, kept for
  the page only, never written to the flight), item 8 `IG` (said), item 9 the ICAO type and its wake category (aerodb's catalogue;
  unknown: « M » assumed and SAID, the ICAO catalogue being outside the repository), item 10 `SDGRWY/S` (the shortest set that
  passes: standard, DME, GNSS, PBN, RVSM, 8.33; mode S) WITHOUT data link nor invented address (a CPDLC error may remain, said),
  item 13 the flight's time (no taxi taken off), else now rounded up to the next five minutes (said), item 15 converted from the
  flight's route text (aerodromes removed, DCT between two points off an airway, coordinates « 54N050W » in whole degrees else
  degrees and minutes, the speed-level group at the head and at each level change, SID and STAR only as written in the route — never
  invented, their absence said), item 16 the arrival, the estimated time (the quote's airborne minutes) and the alternate, item 18
  `PBN/B2D2 DOF/yymmdd`. NAT tracks, North American compound routes and North Atlantic coordinates are said « non contrôlés par
  Eurocontrol ». The form rules (identification, type, aerodromes, speed, level FL010–FL660, route not empty, estimated time,
  alphabet) are checked before copying: a failing message is not copied, the fold says why. No network call: the pilot pastes it.
  A second writer of « (FPL-…) » exists in frame/lib/last_flight.js (`fplText`, not exported, another owner): debt noted, not
  touched. F247 (character by character on two invented flights, one through a NAT track and coordinates, one with a level change;
  the screen; red on the parent: no module, no button).
- **17 Nov 2026 — SOG-0401, what the simulation checked, said at the head; SOG-0403 R1, the hour at 30° west** (the user: « validité
  ifps : échec » — 22 route errors on a proposal the screen called « sans incompatibilité détectée »). AeroDB 9929e1afa gives `rad`
  (decided, review, findings, total, listed, cut, unknown_spaces, items) and an empty `message` when itineraries exist. `RE.radOf` reads
  it as untrusted input (integers bounded, 60 spaces, 1 500 items, texts bounded; the keys of the input, so the copy kept in
  route_alts.json reads back the same). Under « Calculé à … », one grey line without a fold, made of those numbers: « Contrôle de
  simulation : N conditions RAD vérifiées, M non vérifiées, K espaces inconnus — ce n'est pas une validation » (marks agreed by the
  frame: one number per mark); « 0 écart » of each itinerary becomes « 0 écart contrôlé »; the fold « Ce que le contrôle ne couvre pas »
  writes the unknown spaces and their rules and the conditions left to examine (assessment « à interpréter » / review; a hundred, then
  their number; « liste bornée » when cut) only when it is opened. AeroDB 733af8fbf judges a NAT system's window at the crossing of 30°W
  (NAT Doc 007 § 2.1.3) and says where (`point`: 30W | entry): when the earliest passage of the tracks set aside was judged at 30°W, the
  free-route line says « au 30° ouest vers 13 h 10 Z » with that hour, else as before the ocean entry of the route taken. F250 (red on
  the parent: no line, « 0 écart », no list, « entrée de l'océan »).
- **17 Nov 2026 — SOG-0411, a coordinate point named in the sections; a track set aside by less than an hour says so** (the user tried
  R1, NAT track F taken). (D) The ends of a segment and of a control section were read by `ident` (letters and digits only): a point
  « 51/50 » became '' and the line read « HIGH · RESNO– · incomplet ». `endId` also takes a point written as in the NAT message
  (« 51/50 », « 5130/30 »), read by pattern, shown as text. (E) AeroDB 733af8fbf gives `near` = { minutes, side: late | early,
  depart_until | depart_from } on a track set aside for the time by at most an hour: `nearOf` reads it as untrusted input (minutes 0
  to 60, side one of two, an ISO hour to the minute) and the reason in the fold ends with « — à 9 min près : partir au plus tôt à
  07 h 31 Z » (« au plus tard » when late). F251 (red on the parent: « RESNO– », no near).
- **17 Nov 2026 — the arrival written twice in a resolved text** (the guard added to F216, red on Essais: « … 5030N03000W LFML LFML »,
  still there after SOG-0408). `RM.routeModel` looks each name up « near » the point before it, bounded by FAR (2 × the direct
  distance + 400 NM, SOG-0142): after « 5030/30 », 1 700 NM from LFML, the arrival written in the text was set aside, kept as an
  unknown word, then the flight's arrival was added at the end — twice in the text. The departure and the arrival of the flight
  written in the text are those aerodromes: they are looked up without the bound (as when they are added at the ends). F216's guard
  (red on the parent: « arrival once: 2 »).
- **17 Nov 2026 — SOG-0413 (part A), `aerodb.natEnsure`: forced, and the age rule** (the user: « on n'a toujours pas de NATS retour …
  est-ce à ma main ? », then « on a pourtant une source … on peut donc boucher les trous » — the source carries the message IN FORCE
  only: six westbound tracks at 09 h 02, the night's eastbound ones never read). In frame/aerodb/aerodb.js, AeroDB's file, granted by
  the ergonomist for the option and the age rule only, in a commit of its own. `natState` also gives `readAt`, the `updated_at` of the
  zone's meta.json (the time of the launcher's job; kept on the zone by loadZone, `z.metaAt`). `natEnsure` asks the SAME job
  (`regen/job` base/update zones nat) when the tracks are stale, OR `force: true`, OR their last read is more than `NAT_MAX_AGE_MS`
  (one hour) old — the rule of every caller, in one place; an UNKNOWN read time (a meta.json without `updated_at`) is not « old »:
  the validity alone decides then (AeroDB's K186). AeroDB's traps: `force` skips that one test only (launcher, paired phone,
  job in progress joined, 409 = busy, the failure's five minutes with `retryAt` unchanged); no anti-bounce of its own after a success
  (the screen's: one minute); the job's `files[0].unchanged` is given back (`unchanged: true`: the message read is the same).
  F253 (a fake launcher; red on the parent: neither the forced read nor the age rule asks the launcher).
- **17 Nov 2026 — SOG-0413 (part B), the NAT line says the directions and the time of the last read; « Relire les routes NAT »
  always there; read again at the opening** (the user: « on n'a toujours pas de NATS retour … est-ce à ma main ? », « on peut donc
  boucher les trous »). Valid tracks read: the line says the directions present and their window, from the message held
  (`aerodb.nat()`: a track offers levels `west` or `east`) — « Routes NAT du 17/11 : vers l'ouest 11 h 30 – 19 h 00 Z ; aucune vers
  l'est » — and the time of the last read (`natState().readAt`, « lues à 09 h 02 Z »); without a readable message, the line of before.
  With the launcher of this workstation (never a paired phone): « Relire les routes NAT » is always offered next to valid tracks, a
  FORCED read; the line says what it brought — « Relu : 8 routes ajoutées vers l'est. », « Relu à 13 h 41 Z : message du 17/11
  inchangé. » (`unchanged`, never « mis à jour »), « Relu à … : message du jj/mm. », a failure or a busy workstation as before — and
  the screen keeps one minute between two successful rereads (said, nothing asked: AeroDB's trap, a link always there must not hammer
  the source). At the opening and back to the foreground, Fuel asks `natEnsure()` once (the age rule is aerodb's: stale, or read more
  than an hour ago), silently, no timer; the line is redrawn when the tracks were read. Stale tracks keep « Lire les routes NAT du
  jour ». F254 (aerodb's NAT state held by the case; red on the parent: « valides jusqu'à », no reread).
- **17 Nov 2026 — SOG-0413, the ergonomist's reading of the capture F254**: the result of a reread on ITS line, with its time
  (« Relu à 14 h 05 Z : 8 routes ajoutées vers l'est. », `.fu-natout` a block); the time of the last read outside any reread
  (« lues à 08 h 02 Z ») captured in that state; in German « Tracks », the word of the rest of the screen (not « Routen »).
  F254 grows the three checks.
- **17 Nov 2026 — SOG-0397 (Q-0079), the security half: a position the route engine took from X-Plane never leaves with the flight**
  (the engine will place points from the workstation's X-Plane — Navigraph data, fallback off by default — and mark each `local:
  'xplane'` in its answer; Sécurisation saw that Fuel would write their position in current_flight.json, which goes to the group's
  repository: forbidden, SOG-0375 / Q-0061). `xpNoteAnswer(res)` notes in XP_SEEN, BEFORE any write, the position of every point marked
  `local: 'xplane'` in `alternatives[].points`, `sections.taken.points` and `primary.legs[].start / .end` — as given and rounded to five
  decimals as RE.normalize keeps them (the key `id|lat|lon` is exact) — at the three places an answer is read: the computation
  (routeAskRun), the search of the variants (altsMore), and an answer kept on the device read again (raltsOfDoc, route_alts.json). The
  point taken is then written by xpStrip as `{ id, local: 'xplane' }` without latitude nor longitude; its position stays in the page's
  memory (XP_KEPT). Documents Fuel writes, checked: `pilot/<tri>/current_flight.json` (synchronised: route.points through xpStrip; the
  quote's legs carry id / minutes / origin, the profile's path nm / ft, `ofp` a count, `arr_info` the arrival aerodrome — no position
  of a route point), `pilot/<tri>/fuel.json` (synchronised: settings only); and under `cache/fuel/` (policy `cache`: this device only,
  never synchronised, frame INTEGRATION) route_alts.json, last_ofp.json, ui.json, last_aircraft.json, display.json, route_timing.json,
  mount_timing.json. Fuel writes no report. After a reload the Map draws such a point not at all (modules/maps/data.js keeps the points
  with a position; edit.js says it for `local: 'xplane'`): the leg goes straight from its neighbours. F255 (a fake launcher in the form
  of AeroDB's K330; counter-test: red on the parent, the position written). Limits (Sécurisation): 600 points read per list (eight
  alternatives at most) — the same bound as RE.normalize's pointsOf, so a point beyond it never enters the route and its position is
  never written either; XP_SEEN is the page's memory, capped at 20 000 positions: beyond, xpNote stops noting IN SILENCE — a failure on
  the side of the leak, without realistic consequence (a page would need 20 000 X-Plane positions), said here. F255 also covers the path
  « page reloaded, the route taken from route_alts.json ».
- **17 Nov 2026 — SOG-0422, item 15 that Eurocontrol reads** (the user pasted the plan of a crossing: REFUSED, five syntax errors
  — ADES, TTLEET, ALTRNT1, two of the route — all from column 140 of the route line; one cause). (1) A hyphen opens a new item of the
  ICAO message (Doc 4444, appendix 2): a route token « N12C-N34D » ended item 15 there, and everything after it was read as the next
  items. Such a token is a segment the data name after several airways joined by a hyphen (the X-Plane airway format names that way a
  segment common to several airways; the engine keeps the name as the leg's `via`). It is never written: its two points stay, joined by
  « DCT » (the rule « DCT between two points off an airway »), and it still counts as a North American route, said not checked by
  Eurocontrol. Which single designator to write instead was asked to AeroDB — not guessed; until its answer, DCT (syntactically valid;
  the segment lies outside the IFPS zone). (2) The general guard: every element written to item 15 must be in ICAO form — « DCT », a
  point, an airway, a procedure or coordinates (2 to 11 letters and digits), with at most one speed-level group; otherwise the message
  is not copied and the button and the fold name the element (error `routeword`, the first three elements cited). (3) A speed-level group
  is written only when it differs from the one in force (the head group, then the last written): a point carrying the cruise level gets
  none. (4) « DCT » before a STAR at the end of the route: WRONG — in item 15, DCT is a route element and must be followed by a
  significant point; a STAR designator is itself a route element, written right after its entry point (« ZZARV ZZSTA3 »), last in the
  route. The fault came from a STAR without a route letter (« ROBUC3 », common in North America: basic indicator + validity digit,
  Annex 11, appendix 3), which PROC (« digit + letter ») did not know, so it was taken for a point. Such a name (3 to 5 letters and one
  digit 1-9) is now a procedure when it stands against the departure or the arrival — where a point of that name would make no sense;
  the fold then no longer says « no STAR ». F256 (invented routes; counter-test: red on the parent, the hyphen in the route line); F247's
  Atlantic flight no longer writes its compound airway.
- **17 Nov 2026 — SOG-0422, continued (the user's second paste: hyphen removed by hand, the syntax passed, twelve errors of route
  and fields — SOG-0423)**. (1, revised) AeroDB: the joined name does not come from the engine nor from X-Plane but from the AIXM source
  (shared/aero_sources.js, parseAixm, the `routeFormed` of each RouteSegment): when two airways have EXACTLY the same segments, the
  source gives one name with a hyphen (« L457-M325 »); the engine keeps it as `leg.via`, with no list nor junction point. Both
  designators name the same track, so each is valid for that segment: the FIRST is written (the user reduced « N260B-N271B » to
  « N260B » by hand), and the fold says the choice (« Two designators for the same track (…): the first is written »), instead of DCT.
  The name is cut at the hyphen in fpl.js — a closed list, no field asked of AeroDB. (5) The registration is required by Eurocontrol
  (EUIFPS002A): written in item 18 as `REG/` + the registration of the aircraft sheet, letters and digits only (« F-ABCD » → « FABCD »;
  a hyphen would open a new item); without it the message is not copied and the button says so (error `reg`). Item 7 stays the neutral
  identification. (6) HF is required in oceanic airspace (EUROEGGX1A); the assumed equipment (SDGRWY/S) does not carry H and is NOT
  completed (the real equipment is SOG-0402 lot 2, Q-0086, not started): on an oceanic route the fold says it and the copy, which still
  happens (the pilot judges), adds a warning. F256 extended; F247 now carries a registration and a point after its compound airway.
- **17 Nov 2026 — SOG-0422, the ergonomist's two retouches after reading F256's captures.** (a) ONE notification when copying an
  oceanic route without HF in the assumed equipment: « Flight plan copied. Caution: oceanic crossing, HF radio required — the assumed
  equipment does not carry it. », in the warning tone — on a phone a second note waits behind the first (SOG-0131) and would not be
  read. (b) No registration in the aircraft sheet no longer blocks the copy: the button checks the ROUTE, a type without registration
  included; `REG/` then carries the neutral identification (NEUTRAL_ID, letters and digits) and the fold says « Neutral registration
  (CHECK01): the aircraft sheet gives none. » Only what breaks the form blocks: a registration of the sheet that is not 2 to 7 letters
  and digits once cleaned (error `reg`). F256 updated.
- **17 Nov 2026 — SOG-0398 lot 1, the line of the alternate** (the user, 17/11: check the alternate — runway and aids, forecast
  weather — « une check verte si c'est ok, un warn …, une croix rouge »; the ergonomist's specification version 2, my seven objections
  accepted; Q-0075 for the colours; Q-0086: « le terrain de dégagement d'abord »). Under the aerodromes of the Flight step, one line — a
  sign, a sentence — and the detail in a fold; nothing without an alternate. Pure computation in `altn_check.js` (runwayOf, aidsOf,
  weatherOf, judge), drawn by `altnChkDraw` at each refresh and after the weather read. Four states: ok, warn (usable, with a
  reservation), err (not suitable), grey (not checked, with what is missing); the sign is the worst — err, then warn, then GREY: a
  criterion not checked never leaves the green (objection 2: a green check on what could not be checked is a lie); the good and the
  unchecked are counted apart, the unchecked only when there are some (« 2 bons », never « 0 non vérifié »: the ergonomist). RUNWAY: the sheet's `minRunwayLengthFt` against the longest runway of the sheet's `runwayType` (HARD by
  default: `hardLen`, else the hard `runways[]`; SOFT: any runway but water; any other: not checked); no minimum in the sheet, no
  length in the base, no aerodrome: not checked; `hardLen` 0 with HARD asked: red. The full record is read by code; on a split zone
  `aerodromes({ icao })` may give the light index item (no runway), so the full one is read by a small box around it (aerodromes.json of
  the zone, kept by aerodb) — asked to AeroDB. AIDS: `aerodb.coverage(icao)`, which does not load the base: procedures held (green) or
  partly read (orange + partial) with their counts — an approach: green; held and complete without approach: orange « à vue seulement »;
  partly read without approach, or not held (« the base does not cover »): not checked. WEATHER: the TAF Weather already read
  (`S.wx.taf`, no network call of its own), every group overlapping [arrival − 1 h, arrival + 1 h] where arrival = the flight's date +
  the trip's minutes + the alternate's minutes; its worst FAA category, TEMPO and PROB INCLUDED (conservative; a group without ceiling
  nor visibility is not counted); VFR / MVFR green, IFR orange, LIFR red; said an INDICATOR, never « compliant ». Not checked: no date
  or no duration, weather not read yet, no TAF, no TAF on this device, the arrival outside the TAF's validity, no category in the window.
  The reads of the base wait 4 s at most (ALTN_CHK_WAIT_MS), then « not checked »: a base that does not answer never leaves the line
  empty. Only numbers, categories and hours from third parties are shown; the aerodrome's code is the flight's own field, escaped. F257
  (invented aerodrome XQAL, sheet and TAF; the four states captured at 390 and 1280).
- **17 Nov 2026 — SOG-0431, a level of item 15 goes in steps of ten** (Eurocontrol refused « NOHAT/N0405F205 », SYN101: invalid
  level in the route; the user corrected F205 by hand — « Bingo »). Every level written in a speed-level group (the head and each point
  that carries one) is first rounded to the hundred of feet as the group writes it, then brought DOWN to the ten below (`levelTens`:
  F205 → F200, F335 → F330; down, not to the nearest: never above what the flight planned); a group equal to the one in force is still
  not repeated. Each rounding is kept once (`notes.rounded`, six at most) and the fold says it — « Niveau F205 écrit F200 : un niveau
  de croisière va de dix en dix. » —; the copy is not blocked. AeroDB's computation will stop writing the raw ceiling; this guard stays.
  F259 (invented routes; counter-test: red on the parent, F205 in the route line).
- **17 Nov 2026 — SOG-0432 (b), aerodb.fetchLnm bounded in time** (the exception the ergonomist granted Features SOG in
  frame/aerodb/aerodb.js, for this bound only; AeroDB told in the LOT). A reading of Little Navmap whose job never ends at the launcher
  kept two marks of the page for good: aerodb's `lnmBusy` and Fuel's `lnmReading` (launcher.job follows a job until it stops running,
  without a bound). Now `fetchLnm` stops following after LNM_MAX_MS (120 s; `maxMs` shorter, from 1 s, for a test): the launcher is
  asked to cancel the job (launcher.js follow on an aborted signal), `lnmBusy` is released and the reason is `timeout`; a cancel of the
  caller's own signal stays `cancelled`. F261 (a fake launcher whose job ends only when aborted; counter-test: the call hangs on the
  parent).
- **17 Nov 2026 — SOG-0432 (a), the reading mark of Little Navmap has an owner and an age** (the user: « LQSA : une lecture de
  Little Navmap est déjà en cours » while nothing ran). The same sentence came from three locks: the page's `lnmReading`, aerodb's
  `lnmBusy` (both die with the page) and the launcher's refusal of a seventh parallel reading (tools/regen_jobs.py MAX_READS = 6, no
  release of a stuck reading: part (c), V3 Frame). Fuel now keeps `{ icao, at }`: a second gesture says « Cette page lit déjà LFML dans
  Little Navmap depuis 12 s. »; the mark is released at the end and on failure (only if it is still the same mark), and by itself past
  LNM_PAGE_MAX_MS (150 s: aerodb's bound is 120 s, its answer has come or will not); the launcher's « busy » is said apart — « le lanceur
  a déjà six lectures en cours » — and aerodb's `timeout` has its sentence. « La plus ancienne depuis … » is not said yet: the refusal of
  the launcher does not carry the age of its readings (part (c)). F260 (a stubbed fetchLnm, Date.now shifted to age the mark).
- **17 Nov 2026 — SOG-0435, the frame's progression no longer recomputes the quote** (V3 Frame measured it: for a started flight the
  frame writes `progress.actual` every 5 s, and Fuel answered each echo with refresh() — the whole quote, ISA, turboprop, rate of climb,
  TAS, and layout measurements: 35 ms on the workstation, about 300 ms on a modest phone, a jolt every 5 s). The user's rule: the quote
  depends only on the route, the level, the aircraft and the departure. An echo `by: 'frame'` now keeps the progression and calls
  `progressOnly()`: the « Progression prévue » card from the quote already computed (time-based), rewritten only when its HTML changes
  (kept in memory with its box), and updateProgress (at most once a minute, as before). Nothing else of the screen reads `progress`
  between gestures (the direct reads `progress.actual` when it is asked). F263 (counts FuelModel.quote and the layout measurements during
  the echo against a quiet window; counter-test: the parent recomputes the quote). Second part (V3 Frame's profile: compute() was 89 %
  of a refresh — the level series computing a full trip at each flight level, the quote, the climb solved at each call by a search of
  the best regime): compute() is kept by a SIGNATURE of its inputs — `qIn` (sheet, source, perf, APD, distance, level, track, wind,
  taxi, reserve, contingency, climb law, steps, holds, legs), the goal and the climb options, ISA deviation, the alternate (code,
  position state), and the forecast winds by level (real weather, wind source, the aloft key, profiles, time). All the work after it is
  pure functions of these data; the same signature returns the same result (only altnAdd, inside compute, writes in it). An input that
  cannot be serialised gives no signature: computed again, never a quote kept wrongly. The inventory of what compute() and its callees
  read (the ergonomist's requirement): through `qIn`, by value — the sheet (currentSheet: S.sheets, flight.aircraft), the cruise
  source (the flow of this flight `settings.entries`, the APD and the estimate of the registry S.A), the performance model, the
  distance (quoteNm: route, procedures read, S.froze for a started flight), the level, the track, the wind, taxi / reserve /
  contingency, the climb law, the steps, the holds and the legs (their winds included); beside it — the goal, the climb options
  (S.manual, S.manualIn), the ISA deviation (also given to perfModel), the alternate (code, aerodb position state), the forecast winds
  (S.aloft: key, profiles, time; weather real, wind source) and FOUR reads found outside, now in the signature: aloftKey() (the route's
  points and the flight's hour, or the present hour without a date — altnAdd and aloftMeanAt accept the forecast only for it), the
  language (texts of performance_model.js), the aircraft catalogue once loaded (window.AircraftCatalog: the engine class), and the type's
  description given to perfModel. The models (model.js, levels.js, performance_model.js) read nothing else of the page. There is no mass
  nor payload input in the quote: the closest, the fuel flow of this flight, enters through the source. F264 (another module's write
  leaving the plan: no quote computed; then, one at a time, the level, the wind direction and speed, the ISA deviation, the date, the
  alternate, taxi, reserve, contingency, the flow of this flight, the route written by the Map, the sheet: each computes again).
- **17 Nov 2026 — SOG-0433, a reading that read nothing is said in the screen's language** (the user saw « no procedure could be read
  for this aerodrome: 9 document(s), 0 of 9 page(s) read » in English: the launcher's sentence, appended as is when the result carried
  no stats with pages). AeroDB (bf397af95) now gives the failure in code and integers: `{ reason: 'failed', code: 'none-read', counts:
  { docs, read, pages }, reasons: [[code, n], …] }`, the English sentence kept in `message` as the fallback of an older launcher. Fuel
  (procedures.js, readProc) writes `procNoneRead` from them — « LFML : aucune procédure lue — 9 document(s), 0 page(s) lue(s) sur 9
  (mise en page non reconnue ×9). » —, the reasons by AeroCatalogue.READ_REASONS (four languages; an unknown code as itself). The result
  of the launcher is an untrusted input: counts bounded 0 to 9999, three reasons at most, a code outside `[a-z-]{1,20}` dropped. Without
  `code` (an older launcher), the previous path is unchanged. The fields reach Fuel only once aerodb.fetchProcedures passes them on
  (asked to AeroDB). F258 (a fake fetchProcedures answering the coded form without stats).
- **17 Nov 2026 — SOG-0398 lot 2, « Proposer un dégagement »** (the ergonomist's specification version 2, part D; my contract of
  17/11 for the Map, with BUGS SOG: fuel INTEGRATION § 3 ter). A gesture under the line of the alternate. The aerodromes around the
  arrival are read from aerodb as FULL records (`aerodromes({ bbox })` without `lite`, ± 300 NM, 8 s at most); `candidates` keeps those
  30 to 300 NM away (rhumb line), with a four-letter ICAO code, public, neither heliport nor water, not the arrival nor the departure,
  whose RUNWAY passes (the sheet's minimum length: without it, nothing can be kept, said); then, closest first, those whose AIDS pass:
  an approach, or « visual only » in a base that covers the aerodrome — an aerodrome the base does not cover is left out (nothing is
  said of what is unknown). Seven at most are costed with `altnCost` (the arithmetic of altnAdd, taken out of it unchanged: go-around,
  leg, approach, the sheet's flats). The weather is read (ctx.weather.taf, the frame's 30-minute store) for the three closest only, and
  for the one touched on the Map; the others are « weather not read ». Fuel lists the three closest by distance, with sign, distance,
  alternate fuel, reservations and « Prendre » (none on a red one: LIFR); the Map gets up to seven, `ok` before `warn`, the LIFR one
  left out (`state` null). « Prendre » is the only gesture that writes the field (setAd, as a typed code); taken or with another
  arrival, the document is written with `list: []`. The ergonomist, after reading F262: the list is a FOLD with a chevron, the component
  of « Critères du dégagement » — closed by its heading, no « Fermer » link; folding keeps the proposal and the Map's layer; a touch on
  the Map reopens it; the space around its heading reduced (the 44 px targets of « Prendre » kept); a reservation, a distance or an
  amount never cut (white-space: nowrap); a message that prevents a proposal keeps the gesture to try again. The Map's touch (`maps-altn-pick` { icao }, or `#fuel?altn=` read back for the same
  arrival and aircraft key) PROPOSES the aerodrome — « Proposé : XQPF — Prendre » — and reads its weather; a code outside the proposal is
  ignored. Names from the base are third-party text: cleaned and escaped. F262 (invented aerodromes, each one a rule of the selection).
- **17 Nov 2026 — SOG-0438, a reopened page finds the procedures reading the launcher is still running** (SOG-0430, measured by V3
  Frame: a page closed in the middle of proc/ukpkg-fetch — or eaip-fetch, ead-fetch — left the job running; the reopened page read again
  or was refused « busy » — eadBusy and ukReading live in the page's memory — and never got the result: proc/manual/<ICAO>.json and its
  index were not revalidated). The frame's part: `launcher.current(route)` (V3 Frame 137c85453). Ours, with the exception the
  ergonomist granted in frame/aerodb/aerodb.js for this resume only: `aerodb.adoptProcRead(icao, { onProgress, signal })` asks
  `launcher.current('regen/job')`; a job of set `proc`, verb eaip-fetch / ead-fetch / ukpkg-fetch, for THIS aerodrome is followed
  (`launcher.resume`) and ended by `procJobEnd` — the end of fetchProcedures taken out of it unchanged (files revalidated, coverage and
  list dropped, the change announced), then the ground read after, as before; it answers at once `{ icao, source, step, done, total,
  result }`; another job, another aerodrome or verb is not touched; a launcher without `current` gives null. A job released by the
  launcher (SOG-0432 c: `cancelled`, `result.reason` `released`), or ended and forgotten between current and resume, says `released`:
  these verbs write, nothing is read again — « à relire ». Fuel (procedures.js): at the first sync of each pair of aerodromes, the
  reading of the departure or the arrival is looked for; found, it is followed by read() (eAIP, EAD: the button « Lecture… n/m ») or
  readUk() (the UK package line), said found again (« Lecture de LFML retrouvée … »), and its end said like a reading started here.
  F265 (aerodb, a fake launcher), F266 (the card, adoptProcRead stubbed).
- **18 Nov 2026 — the aerodrome field and the suggestion list are shared blocks** (SOG-0465; the user: « tout ce qui peut être constitué de modules doit être constitué de modules ; KISS, oui, mais reuse »; the mission workshop had departure / arrival fields without completion). `suggest.js` moved AS IT IS to `frame/lib/suggest_list.js`, `adnames.js`'s core to `frame/lib/ad_field.js` with `zoneAt` (from `zone_gap.js`); V3 Frame granted the two new files, Features SOG their only writer (conditions: nothing else in frame/, the name through `frame/lib/adnames.js`, aerodb only through `ctx.aerodb`, a bench and a case per file). What is Fuel's stays here: `adnames.js` is a wrapper of its three keys (dep, arr, altn) with the route of the flight as the fallback value; `suggest.js` and `zone_gap.zoneAt` are re-exports, so routecomplete.js, Aircraft and module.js change nothing. The screen keeps the contract: a field `[data-k="<key>"]` inside a `<label>` (the list is posed under it), an optional `[data-adline="<key>"]`, one `[data-adsug]`, and it forwards the `input` / `keydown` / `focusout` / `pointerdown` / `click` of its fields to the block. Benches F267, F268 (red before: files absent); the Fuel cases of the fields replayed.
- **18 Nov 2026 — NAT reads spaced, whatever their outcome** (SOG-0470, Sécurisation's review of the NAT chain; AeroDB granted this change of `natEnsure` in frame/aerodb/aerodb.js only). The guard « not two tries within 5 minutes » played after a failure only; a job that found the message unchanged does not rewrite the read time (write_if_changed), so past an hour EVERY mount of Fuel or the Map, a tab coming back or « Relire » launched a fetch to the NAT source. Now the end of every job that ran (success or failure; a 409 « busy » ran nothing) is noted (`natRefresh.lastAt`); a call that is not forced waits five minutes after it, a forced one (the gesture) one minute, both refused with their `retryAt`. F253 follows (two forced reads in a row: one), F270 proves it with a fake clock (`create({ now })`).
- **18 Nov 2026 — three hardenings of the route step** (SOG-0470, Sécurisation's review of the NAT chain). (1) `sectionsKept` (what route_alts.json keeps of the engine's `sections`, read back after a reload) is a WHITE LIST: of each section, each rejected track, the departure, the entry and its `near`, only the fields that proofOf, timeOf, nearOf, departOf and levelOf read, each a simple value (a text of 200 signs, a finite number, a boolean); the readers bound them again. (2) A NAT window without its two times is not written: the direction alone, never « NaN h NaN ». (3) route_alts.json (its RAD control carries up to 1 500 items) is rewritten only when its content changes, its write time aside (`S.altsSig`), and a touch on a line of the list tells the Map at once (its event) but writes the document ONCE, 1.5 s after the last touch of a series (`altsSendSoon`), or at unmount if still waiting: a series of touches is one write, never the whole answer per touch. F271 for (1) and (2), F272 for (3).
- **18 Nov 2026 — the UK package line says what the device holds** (SOG-0374, the user's refusal of 16 Nov: « ça lit, n'affiche rien, ne garde rien »; measured by « Procédures »: after a reload the line no longer said « n SID lues » — `ukDone` lives in the page's memory only — and « Lire » was offered again). With no answer of this page, the line counts the aerodrome's SID records read from the package (`source.ref === 'ukpkg'`, in the records the card already has) and dates them by `coverage().read_at` (the last hand reading); `coverage().source` is not used: it gives the BEST source held (`published` before `manual`), and an EGLL with a published approach would hide its UK SIDs. The gesture is « Relire… » once a reading exists. F269.
- **18 Nov 2026 — the shared field proposes the base's points too, by an option** (SOG-0480; the user: a turning point of the workshop is any point of the base — « LF485 », « REN »: reporting points, navaids, network points). `createAdField({ points: true, near })`: after the aerodromes, the navaids, points and reporting points that `aerodb.find` gives for the text; each identifier with its homonyms from `aerodb.coordsAll(code, { near })`, the nearest to `near()` first (three at most), its kind and distance in the line. An identifier is not unique in the world: a choice gives the field the identifier AND keeps the chosen position (`data-lat` / `data-lon` / `data-code`, `positionOf(key)`), dropped as soon as the text changes. Without the option nothing changes — Fuel does not pass it (the bench checks that a text naming only a point proposes nothing). Bench F268 extended.
- **18 Nov 2026 — the shared aerodrome field takes a helipad's list code** (SOG-0465; the user: the aerodrome fields « seront parfaits avec leur complétion » once the helipads are in the base). A full code is four signs OR the SIA list code of a helipad, two letters and three digits (« LF418 »): `^(?:[A-Z0-9]{4}|[A-Z]{2}[0-9]{3})$`, AeroDB's pattern (aerodb.suggest, coords and route/compute take it). The field exposes `isCode(v)`; Fuel uses it to write the departure, arrival or alternate into the route, so the field and the route accept the same codes. Pushed only after AeroDB's route/compute lot is on the remote (agreed with the relay, 18/11): before it, the code would have entered a route the calculation refuses. Procedures, runways, charts, weather and the ICAO flight plan keep four signs (a helipad has none of them; the flight plan's ZZZZ + DEP/ is a later question). Bench F268 extended.
- **18 Nov 2026 — an ABSENT datum never removes an aerodrome from « Proposer un dégagement »** (SOG-0494; the user, EGGW → LQSA: « Aucun terrain entre 30 et 300 NM de l'arrivée ne passe la piste et les moyens »). Measured on the published base: 346 aerodromes in range, 82 passing the runway, none with procedures held — `aidsKept` removed every aerodrome whose aids were « non vérifiés » (the rule of SOG-0398 lot 2, reversed here by the relay: « non vérifié » rather than nothing).
  Now only a runway too short (or without the right surface) removes an aerodrome; an unchecked runway or unchecked aids keep it, orange, its reason said (« piste non vérifiée », « moyens non vérifiés »; Map codes `rwy-unread`, `aids-unread`). The `CAND_SCAN` (20) closest are examined, the checked ones first (`unverified`), then by distance. F262 follows, F275 (red before).
- **18 Nov 2026 — the weather read belongs to its own mount** (SOG-0493, lead of the relay: in the user's Chrome after a relaunch, « TypeError: … reading 'planned_at' » in wxWhen, from wxFetch ← wantWind ← procedures sideModel ← render). The Procedures card keeps its mount (`self`) but `wantWind` called `wxFetch`, which reads the module's CURRENT mount `S`: a newer mount whose flight is not read yet (S.flight undefined until completeMount) threw. Now `wantWind` reads only for its own live mount, and `wxFetch` / `wxWhen` do nothing without a flight. Not reproduced here (fresh tabs, fast Map ↔ Fuel switching): guards without a red case, said as such; the freeze itself (an endless loop in the user's tab) is still unexplained, the diagnostic « Copier le diagnostic » asked.
- **18 Nov 2026 — the UK line says « rien de lu » like the card** (the relay: the user saw on EGGW the launcher's English sentence « no procedure could be read for this aerodrome: 9 document(s)… » in the line of the UK package). `readUk` now keeps the codes of the answer (`noneReadParams`: none-read, counts, reasons — the function the card's reading uses since SOG-0433) and the line writes `procNoneRead`; an older launcher without codes gets `procReasons['none-read']`. No new text. F276 (red before).
- **18 Nov 2026 — the flight plan of a helipad** (SOG-0483; the ergonomist: ZZZZ in item 13 or 16, DEP/ or DEST/ in item 18 with the name and the position as the base gives them; a real ICAO indicator first). `fpl.message({ places })`: a list code (`[A-Z]{2}[0-9]{3}`) is written ZZZZ and its place `placeWord` (degrees and minutes always, eleven signs; the name in the message's alphabet, forty signs) goes in item 18 in the order of appendix 2 (PBN, DEP, DEST, DOF, REG, ALTN); a code with no place at all is refused with the existing error (dep, arr, altn) — never « DEP/ » empty. Fuel gives the name kept by the field and the position of the route's first or last point. F277.
- **18 Nov 2026 — one plural rule** (SOG-0468 (5), the relay). The four « n === 1 ? singular : plural » of module.js go through `plural` of frame/lib/plural.js (fr: 0 and 1 singular); checked, none of them can meet 0, so nothing changes there. The visible defect was « {n} autres » (rMore), without a singular: a fold of eight said « 1 autres »; it is now « {n} autre(s) », agreed by the frame. F278.
- **18 Nov 2026 — the aerodrome code rules are named** (SOG-0468 (2), the relay). Two forms were written inline and diverged by accident: `/^[A-Z0-9]{4}$/` (any code written in four) and `/^[A-Z]{4}$/` (a real ICAO indicator). frame/lib/ad_field.js exports `isIcao` and `isIcaoAlpha`, the SAME patterns (the bench compares them on the same inputs); module.js, procedures.js, fpl.js, altn_check.js, atis.js, zone_gap.js (and aircraft/module.js) call them — no change of behaviour. Left as they were: the patterns built in a RegExp (procedure ids), the case-insensitive `?altn=`, and `isCode` where helipads are meant.
- **18 Nov 2026 — durations by the frame** (SOG-0468 (4); V3 Frame's agreement for an ADDITION ONLY to frame/lib/time.js). `fmtHm(min, { positive, none })` (« 1:05 ») and `fmtDur(min, { h, min, wholeHour })` (« 45 min », « 1 h 05 », « 2 h ») with `two`, their section in the bench time.html. Fuel's `hmm`, the quote's `hm` and `dur`, Missions' `hmm` and choice.js `hm` call them; the edges each one had are options, not a forced rendering. Two edges change and are said: the minute is rounded BEFORE the split (the quote's `hm` could write « 1:60 » for 119.6), and an unreadable duration gives « 0 min » instead of « NaN min » (`dur`).
- **18 Nov 2026 — United Kingdom: the SID and STAR charts listed, never chosen** (SOG-0374 lot C). The UK STARs are not read, and the SIDs only in part: the pilot needs the charts themselves. For an EG.. aerodrome, Fuel asks aerodb `chartOnly(icao, { kind: 'SID' })` (departure: the charts no SID was read from) or `{ kind: 'STAR' }` (arrival) and lists them on ONE line under the SID / STAR line, « Cartes STAR de l'AIP : AD 2.EGLL-7-1 · AD 2.EGLL-7-2 », each label a link (new tab, noopener; an address other than https is dropped). They are never options of the list: nothing is read from them (unlike the approaches « carte seulement », which carry a runway). The label is NATS's own (« AD 2.EGLL-7-1 »), not renamed. The runway's and the chosen SID's chart come from `chartUrl` as for the SIA, no Fuel code for it. `chartsUrl` is null until the package is read (the cycle comes from the file): after a successful reading, Fuel forgets the aerodrome's cached page and chart addresses and asks again. France's conventional SID / STAR charts (chartOnly with a kind, « CONV ») are not listed: outside lot C, for the ergonomist. F279.
- **19 Nov 2026 — a copy only shown is never « copied »** (SOG-0468 (1)). `copyText` returns 'shown' when neither the clipboard nor the hidden-field fallback worked (a tablet outside a secure context): Fuel said « copié » anyway. The diagnostic goes through `copyAndTell` (the frame's, notifies the caller's text only); the flight plan keeps reading `copyText`'s answer itself, because it says ONE notification (SOG-0422 a) whose level depends on the HF warning: shown → « copiez-le à la main » followed by the HF sentence when there is one, as a warning. F280.
- **19 Nov 2026 — « M189 » is an airway, not a Mach** (SOG-0513; found replaying AeroDB's answer through fpl.item15). `GROUP` of frame/lib/route_text.js was `/^[NKM]\d{3,4}([FASM]\d{3,4})?$/`: the level was optional, so « M189 », « N866 », « M140 » — airways of the United Kingdom and of Europe — were read as speed groups, dropped by `tokenize`, and the two points around them were joined by « DCT » in the route field, on the Map and in item 15 (the user's IFPS: ROUTE165 « DCT HAWKE..NEVIL »). Item 15 never has a speed without its level, and a speed is four digits (N0450) or a Mach of three (M082): a group is now a speed WITH its level, or a four-digit speed alone. A bare « M082 » (a Mach without a level, never valid) is read as a name. F282.
- **19 Nov 2026 — the level of the route is the level of the flight** (SOG-0517; measured in the user's Chrome by the relay: an empty route computed with NO `fl`, the engine answered `fl_basis: 'default'`, FL180, while the quote and the flight plan said FL270 — the low airways G27, G273, T501 are right at FL180 and wrong at FL270; the imposed passages were not the cause, `via` was empty). The user: « il faut le fixer, s'il est vide, puisque la route est calculée à ce niveau ». `routeFl()`: the flight's level, else the quote's (the reference level of the sheet, the one the flight plan would write); when neither exists, nothing is sent, and the level the engine took (`level.basis === 'default'`) is written in the flight after the first answer — before the second request, which leaves with it (otherwise it would see another input and start again, SOG-0400). Never two levels diverging in silence. A route taken is marked `route.from: 'engine'` and its text is no longer normalised after its reading (airways and level groups as the engine wrote them; the first keystroke gives it back to the pilot). F283.
- **19 Nov 2026 — imposed passages: those the pilot typed** (SOG-0517, second commit; the relay, 10 h: « seuls les noms tapés et les verrous de mission »). `routeArgs` sent every point of the Route field as `via`: a route already there, or taken from a computation, was imposed on the next one and carried itself over. The flight keeps `route.typed`, the names the pilot typed (or added by hand in the list of points) that were not in the text before; a route taken (`from: 'engine'`) and an OFP reset it. `imposedPoints` sends the typed points and the mission locks (`lock`, which the mission requires). A flight written before this change has no `typed`: only its locks are imposed. The line « Passages imposés au calcul : … » names them; erasing a name from the field frees it. F284.
- **19 Nov 2026 — where the list of proposals sits** (SOG-0519). `suggest_list.js` set `top` to the label's `offsetTop + offsetHeight`: right only when the label and the absolutely placed list share the same reference block (Fuel's `.fu-ads`, positioned). In the mission workshop the label sits in a positioned wrapper and the list in an unpositioned row: the list took a far block as reference and appeared at the top of the window, over the header. Now the list's parent is made its reference block (positioned if it is not), the list is measured on screen against it (`getBoundingClientRect`, its scroll included) and placed under the label, or over it when the room below is short and larger above, never above the header; being in the same scrolling block as its field, it follows the scroll without a listener. N180; two checks in the bench.
- **19 Nov 2026 — the route engine receives the aircraft's speeds** (SOG-0514; AeroDB, reproducing the IFPS of SOG-0513: without them the engine takes 450 kt and 2 000 ft/min and judges a slow aircraft as a fast one — the levels at a point, the level rules of the RAD). The engine has ONE climb slope and ONE descent slope (a linear profile): what decides the level rules and the ceiling of a lane is WHEN the level is reached, so the rate sent is the AVERAGE up to the filed level — the level divided by the climb time of Fuel's quote (the descent: the last cruise level the quote descends from, `endFt`, step included, divided by the descent time — the same figure as the profile written for the Map) — not the rate of the top band (BE9L: 1 227 against 1 000 ft/min; the top band would put the top of climb 5 minutes too late; AeroDB's answer, 19 Nov). `speed_kt` is the cruise TAS WITHOUT wind: what the IFPS judges (item 15 carries the TAS only). `terminal_speed_kt` is the initial climb IAS of the EUROCONTROL sheet (below 5 000 ft, where the procedures are), omitted without one. The quote already combines the aircraft sheet, the EUROCONTROL sheet and the ISA deviation of the day; its figures are the ones written as `profile` for the Map. Without a quote (no sheet, incomplete profile) none of the four fields is sent: the engine's defaults apply, and the line « Vitesses par défaut du moteur » says so above the limits of the computation. `RE.perfFields` bounds every value (the EUROCONTROL sheet comes from the data folder: untrusted). F281. An aircraft without a sheet (`TYPE_…`) and without an APD record for its type has only a default quote (`normalizeSheet`: 300 kt, 1 200 / 1 500 ft/min): nothing is sent, the engine keeps its defaults and the line says so — never invented figures given as the aircraft's.
- **19 Nov 2026 — the level sent to the computation is always written in the flight** (SOG-0517, refused at acceptance; the user: « j'ai vidé le niveau de vol. j'ai calculé. accepté. le niveau de vol n'est pas renseigné dans la page 1. le profil est donc incohérent »). Only the engine's default (FL180) was written; a flight whose level was emptied was computed at the sheet's reference level (`routeFl`), and that level stayed out of the flight. Now the level written is the one SENT (`args.fl`), else the one the engine took by default; the Level field of the first step shows it, the quote, the profile and the flight plan carry it, the variants leave with it, and `rLevelSet` says it. F286.
- **19 Nov 2026 — a reading whose procedures were all refused is said as such** (SOG-0374 (c); the user's case: EGLL, 6 pages read of 15, 24 procedures refused by the check, said « La lecture de EGLL a échoué »). The contract of Procédures: on `reason: 'failed'`, `code: 'all-refused'` with `counts { docs, read, pages, refused }` and `reasons [[code, n]]` (the same form as « none-read », SOG-0433). `noneReadParams` reads both codes, bounded the same way, and adds `refused`; `noneRow` picks `procAllRefused` (« {icao} : {refused} procédure(s) lue(s) mais refusée(s) par le contrôle — {read} page(s) lue(s) sur {pages}{why} ») in the notification and in the line of a UK airfield; the reasons by AeroCatalogue.READ_REASONS; never the launcher's English sentence. F285.
- **19 Nov 2026 — the page reads by itself the weather it lacks** (SOG-0527 (2); the user: « la page sait ce qui lui manque pour les N terrains de dégagement, pour avoir la bonne météo ou le metar. pas l'utilisateur »). `wxNeeds` lists, for the departure, the arrival and the alternate of the flight (ICAO codes only), a METAR missing or older than an hour and, when the flight has a date, a TAF missing or valid for more than seven hours; `wxAuto` asks them once per aerodrome, kind and hour (key `id|kind|hour` set BEFORE the read; nothing while a read runs, nothing offline), after 1.2 s of calm at each drawing and after each read (`wxAutoSoon`: one timer, never pushed back — F133); every read, the opening one included, sets its needs as asked for the hour (`wxMarkAsked`: no second read right after the opening); `scheduleWx` keeps its former role and gate (read again after a change of aerodrome or of the corridor's radius once the weather has been read — F82, F133). A source that answers nothing returns « offline » (no exception): a failure, said with its cause (F290). The alternate's weather criterion says « lecture… », then the cause of a failure (bounded to 160 signs, escaped), never « pas encore lue (étape Météo) ». What leaves, as Sécurisation wrote it for the audit: an opening of Fuel with an aerodrome without recent weather reads the METAR and TAF of the whole CORRIDOR (`wxIds`: departure, aerodromes within 10 NM of the route, arrival, alternate) and the winds of the route (`aloftFetch` → `ctx.weather.aloft`: up to 24 sampled positions of the route and the hour, sent to the frame's provider, cache 6 h, read again only when the route changes) — the same chain as before, now started at the opening without a gesture; only through `ctx.weather` (the frame bounds the network: batches of 40, avwx 12 aerodromes, cache 30 min, pause on 429); the avwx key stays in the header the frame sets, never in an address nor a log; nothing written to a file. Sécurisation: yes, no change of code. F290.
- **21 Nov 2026 — the weather of the proposed alternates: the seven read, and a weather not known is never a good aerodrome** (SOG-0544;
  the user: « « météo non lue » pour les terrains de dégagement, à traiter en priorité. c'est idiot. »; the ergonomist's criterion: an
  aerodrome whose weather is not known is never drawn as a good one and comes after those whose weather is read and good). Before,
  « Proposer un dégagement » proposed seven aerodromes (`CAND_DOC`) and read the weather of the first three (`CAND_LIST`); `proposalOf`
  put every grey weather criterion under « météo non lue » and left it `ok`, so the Map drew it green, sorted with the good ones; a
  failed read of the weather layer was taken for « aucun TAF lu ». Now: one call of `ctx.weather.taf` for the seven (no new host, no
  new route of the launcher); an aerodrome is read when the layer answered for it (its TAF, or none); offline or a failed layer, its
  read did not take place (`wxMiss`). « météo non lue » (`wx-unread`) is said only then, followed by its reason in existing words
  (« source météo injoignable », or the sentence of the missing weather key); the other cases say their own word with the whole
  existing sentence (`wx-notaf`, `wx-notime`, `wx-outside`, `wx-nocat`, `TX.altnWhy`), in the list of Fuel as in the document of the
  Map, whose hours travel in `wxv` (HH:MMZ). Any reservation makes `warn`; the three lines of Fuel put an aerodrome with an unknown
  weather after those whose weather is read (stable order otherwise). The Map's closed list was written in this lot with the yes of
  BUGS SOG, its writer (INTEGRATION § 3 ter). F262 changed on purpose (XQPF read and good); F302, F303, D302, D303 red before.
- **21 Nov 2026 — the alternate fuel of the Map's document is in the unit Fuel shows** (SOG-0549; BUGS SOG saw « 2 600 lb » on the
  Map where Fuel said kg). `altnDocWrite` wrote the sheet's unit and the sheet's amount; Fuel's lines show the display unit (setting
  « Carburant », else the sheet's) through `fuelTxt`. Now the document gives the amount converted with `FuelModel.convertFuel` and
  rounded like `fuelTxt`, with that unit; a change of the setting writes the document again. F262 changed on purpose (kg by default);
  F304 red before.
- **21 Nov 2026 — each proposed route is priced by Fuel's own quote** (SOG-0545 (c); the user: « avec durée / conso affichée clairement »;
  the ergonomist's criteria a, b, c, e and the mock-up v2). `routeFigures(points, nm, fl)` applies `FuelModel.quote` with the inputs of
  the flight's quote (`S.C.qIn`) to the points of the route (legs by rhumb line, as `quoteLegs`), its distance and its level, with the
  forecast wind at that level (`aloftMeanAt`), else the flight's wind; without a known wind, two quotes (wind on the nose and on the tail
  of the quote's band) give the range of the time AND of the fuel. The engine's `estimate`, `fastest` and `economical` are NOT read (two
  fuel models would contradict each other). The figures are kept per signature of the flight's quote (`S.figMemo`). The mentions
  (`figMarks`): the best time and the least trip fuel among the routes that break nothing known, when at least two are priced and the
  figures shown differ. Order of the list: the chosen route, then « conforme », « non vérifiable », « enfreint », then by fuel (a range
  by its high end, then its low end) — except that the route the engine computed (the head) stays first when its verdict is the best of
  the list: the variants are added under it and the list does not jump (SOG-0296; F109, F117, F218 unchanged). « conforme » is one word on the route (`rConformShort`) and explained once under « Calculé à »
  (`rConformLine`, with « Seul Eurocontrol valide un plan. »). « pris » becomes « choisie » / « Itinéraire choisi », the word of
  « Choisir ». A point placed from X-Plane serves the computation only. F305 red before; F297 changed on purpose.
- **22 Nov 2026 — Belgian routes of a past cycle say the day their set was deposited** (SOG-0541, the relay; AeroDB e4a583cae:
  `stale_cycle` carries `deposited` for zone `be`). With a readable `deposited` (AAAA-MM-JJ, year 2000-2100, a real day) the reason
  reads the ergonomist's words « Routes belges d’un cycle passé (déposées le {date}). », the date through `dayOf` like the other dates of
  the reasons; without it, or unreadable, the generic `stale_cycle` sentence is unchanged (never the raw value). Case F306, red before.
- **23 Nov 2026 — « Auto »: the route of each level judged replaces the variants** (SOG-0545, « Auto » part; the ergonomist's
  rules of 21 Nov, mock-up v2 #auto; AeroDB route/levels `points`, `unverifiable_count`, `violations_count`). With the level on
  « Auto » and the answer of route/levels there, « Calculer A → B » shows one line per level that has a route, five at most: the line
  « Auto » keeps first, then by verdict, then by trip fuel; « Calculé à » is the time of that answer; no search of variants and no
  answer kept on the device for it (the document of the Map is written in schema 1). Each line is priced by the quote on ITS points
  at ITS level (`routeFigures`); its verdict says the count of route/levels; it has no name (route/levels gives none: the level and
  the route written say the line — never « Variante N »); « hors règle semi-circulaire » and « raccord direct » are said on the line
  (the reason a better line is not kept). The route computed at the level kept takes the place of its line when it is the same
  route (its folds). **Auto's choice**: the last criterion is now the trip fuel of each level's route (after verdict, semicircular
  rule and published connector); without points (an older answer) the order of the preferences, as before. **The gestures**: the
  line kept shows the pill « Auto » and « Choisir » (never « choisie » with a button); « Choisir » on any line writes its route,
  sets its level and removes « Auto »; the list gives way to « Itinéraire choisi », which offers « Revoir les propositions » (both
  modes): the same list from memory, no call to the engine, « choisie » on the line taken; the link goes when the flight changes
  (the request of « Calculer » without level, imposed points and speeds, plus the aircraft). A search of « Auto » already answered
  is no longer cancelled by « Calculer » (only one still running). Points placed from X-Plane in route/levels are noted like those
  of route/compute: priced, never written. Case F307, red before.
- **23 Nov 2026 — the route list after the ergonomist's reading of the « Auto » captures** (SOG-0545). (A) Only the line « choisie » is
  framed like the mock-up (border and left stroke): the frame says « this route and this level are the flight's »; in « Auto », before
  a choice, no line is framed (only the level is applied, the pill « Auto » says it) — the ergonomist's choice (iii). (B) A card's head: the
  level (and a good verdict, grey), then the verdict that is not good on its own line (bold), then the reasons in orange joined by
  « · » (« raccord direct · hors règle semi-circulaire ») — never a reason between the level and the verdict. (Q1) The mentions and
  the order by fuel compare the value WITHOUT WIND (`min0`, `trip0`: the same hypothesis for every line, the one the bar's « Étape »
  says), rounded as shown; the best tied with another: no mention — never an end of the range (F305 changed on purpose). (C) The
  « Choisir » of the line kept stays: it writes that route in the Route field (« Auto » never does) and sets the level, « Auto »
  removed — more than closing the list. (1) No route name on a level line: accepted by the ergonomist (no `name` asked of AeroDB).
- **23 Nov 2026 — « Aucune infraction trouvée » replaces « conforme »** (SOG-0552, the ergonomist: « conforme » claimed what the
  engine does not know). The engine and its code `conform` do not change; the screen's label of that level is « Aucune infraction
  trouvée » (en « No violation found », de « Keine Verstöße gefunden », es « No se encontró ninguna infracción »). Above the list, once,
  in one paragraph, as soon as it shows routes and whatever their verdicts: « Seul Eurocontrol valide un plan. Les règles du RAD qui
  visent un espace aérien entier ne sont pas examinées. » (the ergonomist's retouch: never in the cards; the condition spacesOnly of
  SOG-0538 has no object on the list any more — the check of a typed route, not a list, keeps the line under its verdict); the sentence of
  SOG-0538 and its calque « portent » are gone; the explanation of « conforme » left with the word (ROWS.conform, no longer read,
  removed). `no_conforming_route` says the computed route alone, always
  true: « La route calculée au FL{fl} enfreint {n} règle(s) connue(s). » — the old « Aucune route conforme trouvée » could sit above a
  variant at the same level that breaks nothing known (the engine sets the review on the head and its RAD retries, then searches
  variants at the same level). The engine puts that code in `issues` (a review), never in `violations`: the list does not show it, and
  the ergonomist keeps it so (no lot); the corrected words stay in the code. Case F308 red before; F295, F296, F297, F305 changed on
  purpose.
- **23 Nov 2026 — the fold « Non vérifiable » of a card says « Voir pourquoi »** (SOG-0554, the ergonomist on the captures of
  SOG-0552: « Non vérifiable : 1 point » was said twice on a card, the verdict in bold and the title of its fold). On a card of the list
  the fold says what it opens (« Voir pourquoi », en « See why », de « Gründe anzeigen », es « Ver por qué »); in the box of
  « Contrôler » (a typed route, no verdict line) the title of the fold stays « Non vérifiable : N points »: there it is the verdict. The
  RAD line stays under the verdict of that box (« once per screen »): the box and the list are never on screen together (« Contrôler »
  replaces the list in the same place). Case F309, red before.
- **23 Nov 2026 — the RAD rules that name a terrain of the flight, under « Non vérifiable »** (SOG-0539, screen side; the
  ergonomist's fiche; AeroDB K500 `rad.terrain_rules`). Under « Non vérifiable », one closed line per terrain (departure first, two at
  most) when n > 0: « {terrain} : {n} règles du RAD citent ce terrain et un espace que nous ne lisons pas » (one rule: « cite »; the frame's
  plural marks do not agree a verb, so two rows). It opens like the line of a State: one reference per line, sorted, 40 at most, then
  « et {n} autres » (n = total − 40); the references come from the RAD: written with esc. Out of the count: the verdict and its count do
  not change. **Placement (the ergonomist's retouch)**: these lines are a fact of the FLIGHT, not of a route — once per screen, in the
  existing fold « Ce que le contrôle ne couvre pas » (the list and the box « Contrôler » both draw it), whatever the verdict; « Voir
  pourquoi » shows only the reasons counted in THIS route's verdict. Each line is a fold in a fold: the chevron alone, no bullet (the line
  of a State too); its references follow one another, separated by commas, « et N autres » at the end. The block of a State keeps one
  line per rule: they are sentences (« place — reason (reference) »), not bare references. Read bounded by `RE.radOf` (2 terrains, 100
  references of 20 signs). Case F310, red before.
- **23 Nov 2026 — a connector beyond its limit for want of a procedure read says so and offers the reading** (SOG-0548, the
  ergonomist). On the line « enfreint » of a `connector_limit`, when Fuel holds no arrival (or no departure) for that terrain (the base's
  procedures, doubtful ones left out; `procHave`, kept per terrain): « — aucune arrivée lue pour {terrain} » (« aucun départ lu pour… »)
  and the reading gesture of the Procedures block (`S.P.readButtonFor`, SOG-0527: the same call, nothing when the State is not read);
  out of its block the label says the action and its object, « Lire les procédures de {terrain} » (`action`), never the mode « Lire à
  la demande » (the ergonomist's retouch; the block keeps its words). Nothing for a terrain whose procedures are read. Once a reading has brought the procedure of such a connector, the list
  is said stale (`procStale`: « Périmé » with « Recalculer ») — the next computation takes the procedure; never a computation by itself.
  No new host. Case F311, red before. Found on the way: `TX.rStale` was defined twice — the row of SOG-0533 (157133661, « Route
  calculée pour le FL{c} — à recalculer ») overrode the row of the stale list, which said that sentence with its raw « {c} » and « {f} »;
  the row of SOG-0533 is now `rFlStale`.
- **23 Nov 2026 — a State of the RAD is named from its ICAO PREFIX, never as a country** (SOG-0556, high priority; the user on
  EGGW → LQSA, the ergonomist). `zoneName` gave every two-letter code to `Intl.DisplayNames` as an ISO country: the RAD's prefixes came
  out wrong (EH « Sahara occidental », EG « Égypte », LK « Sri Lanka »), as if the engine tested routes all over the world. The line
  `rad_unread` now names its State from aerodb's table of ICAO prefixes (`EAD_STATES` of the catalogue, read once by `eadStates`, passed
  as `ctx.states`); a prefix outside it (YX, NM…) shows its code; nothing is copied by hand. The words: « {État} : {n} règles du RAD
  concernent cette route », agreed (« 1 règle du RAD concerne cette route »); « portent sur » goes. `zoneName` stays for the lower-case
  zones of the base in `stale_cycle` (« be »: a country code). Case F312 red before; F296 changed on purpose (its fixture said « be »
  where the engine gives « EB »).
- **23 Nov 2026 — an alternate whose weather is not judged says why, on its line** (SOG-0559; the user: LQTZ has a METAR on the
  Weather step, « ? » on page 1; the ergonomist chose (a)). Page 1 asks the alternate through the same weather layer as page 3; its check
  judges only the TAF at the arrival time (`altn_check.weatherOf`), never the METAR — a METAR is an observation, it never judges an
  alternate reached hours later. The sign stays « ? » (never a colour from the METAR). The cause is written ON the line, always visible
  (`altnWxLine`): « {ad} : pas de TAF. », « Sans date de vol, la météo du dégagement n’est pas jugée. », « {ad} : l’arrivée ({at}) est hors de
  la validité du TAF. », « {ad} : le TAF ne donne pas de catégorie à l’heure d’arrivée. »; when a METAR exists the line ends with its
  observation « METAR de 14:20Z : VFR. » (`WX.station` on the METAR alone, the category written as on the Weather step); without one either:
  « {ad} : ni TAF ni METAR. ». The fold keeps the rule (« Météo : jugée sur le TAF, une heure avant et après l’arrivée. ») without the cause
  again; a reading in progress or failed stays said in the fold (SOG-0527 (2)). The rule of SOG-0548 applied to the alternate's line
  « Moyens »: the reading gesture says « Lire les procédures de {ad} », never the mode « Lire à la demande ». In the LIST of the
  proposed alternates, when every one is « ? » for want of a flight date (`wx-notime`), the cause is said once above the list (« Sans date
  de vol, la météo des dégagements n’est pas jugée. »), the rows keep their sign without it (F303 changed on purpose). Case F313, red
  before.
- **23 Nov 2026 — the proposal of alternates is said stale when the flight changes** (SOG-0566, high priority: the user's recette,
  « On met à jour l'horaire, mais on ne peut pas redemander un calcul. »). The proposal keeps the fingerprint of its flight (`altnPropSig`,
  taken when the proposal ends: departure, arrival, date and time in minutes, level, aircraft — neither the quote, which the wind read later
  moves, nor the route's distance, read again at the mount: the alternates and their fuel are measured from the arrival) and its time; once
  the flight differs, « Périmé (calculé à {t}) » with
  « Recalculer » (the gesture that proposes, `altnpropose`) above the list — as for the routes; never a computation by itself. Case F315,
  red before.
- **23 Nov 2026 — a level above the aircraft's ceiling is said, never refused** (SOG-0562; the user's first real validation, a BE9L
  filed at FL330, refused by the IFPS: ROUTE179). The ceiling was in the catalogue (AircraftDB/aircraft_perf.js: EUROCONTROL
  `cruise.ceilingFL` 290, SimBrief 30 000 ft) and Fuel's performance model read it (`perf.ceiling`), but « Auto » bounded its levels with the
  sheet's `cruise.ceilingFt` only (else FL200) and a typed level was said nowhere. `ceilOf(C)`: the lowest of the sheet's ceiling and
  `perf.ceiling`. « Auto » never proposes a level above it. Under the Level field, always visible when the level of the flight (typed, from
  an OFP, from the sheet) is above it: « Au-dessus du plafond du {type} (FL{plafond}). » (`lvlCeil`); on the card of a route at such a
  level, in the line of its reasons: « au-dessus du plafond (FL{plafond}) ». The computation is never refused. aerodb.estimate (AeroDB's
  file) still reads only the Airframe DB ceiling: asked of AeroDB through the relay. Case F314, red before.
- **23 Nov 2026 — « QNH inconnu » offers the reading in place** (SOG-0325 reopened; the user: « lire la météo des terrains est dans
  l'écran 3, on est sur l'écran 1 »; the ergonomist: the pilot never changes screen to fill a line of screen 1). On the arrival's « Terrain »
  line of the Procedures block, when no QNH is known (no METAR, no ATIS), the gesture of the Weather step is offered after « QNH inconnu »:
  the same `data-do=wx`, the same words « Lire la météo des terrains », given by the host (`wxReadHtml`: the texts of procedures.js are
  apart); once read, the QNH is said and the gesture goes. Case F316, red before.
- **23 Nov 2026 — a stale route taken from the engine is never copied for Eurocontrol** (SOG-0572, the ergonomist, changing SOG-0533:
  a warning passed with one touch does not protect — the sixteen errors of the IFPS came from a route computed for the Beech, copied with the
  level of another aircraft). A route taken keeps the fingerprint of its computation (`route.calc`: level, aircraft type, sheet,
  registration, cruise speed and ceiling, aerodromes, date and time in minutes, imposed points; read back as an untrusted entry, each value
  compared, never written as is). As soon as the flight differs, the state belongs to the ROUTE: under the list of routes (or « Itinéraire
  choisi »), in place of SOG-0533's line, « Route calculée pour le FL{c}, {type} : le vol a changé. », or, the level alone, « Route calculée
  pour le FL{c} : le vol est au FL{f}. », with « Recalculer » — the only one of the step. « Copier pour Eurocontrol » is NOT offered (no greyed
  button, no warning to pass): in its place one short line without a button, « La copie pour Eurocontrol revient après le recalcul de la
  route. »; the copy comes back once a route of the new list is CHOSEN. A route typed or pasted is never stale (the
  box « Contrôler » says its verdict). The old warning above the button and its notification are gone; a route taken before the fingerprint
  is judged on its level only. Not the fingerprint of SOG-0566 (it has no speed, ceiling, sheet nor imposed points). Case F318, red before;
  F293 changed on purpose.
- **23 Nov 2026 — « Auto » says where its search is** (SOG-0563; AeroDB measured 70 to 106 s for a « Calculer » in « Auto », SOG-0557; the
  ergonomist). While route/levels runs, the line under the Level field reads « Auto : calcul en cours, niveau {n} sur {total}. » — n the
  level being judged (done + 1), from the step of the job (the launcher client's `onProgress`, read bounded by `RE.levels`); « route valide »
  is gone (the suite never claims it). The sentence goes when the search ends (the result is said) or when « Calculer » cancels it; the list
  of routes stays empty until the end. Needs AeroDB's step per level (`on_level` in plan.levels, `job.step` in tools/regen/route.py): pushed
  only after it, so the sentence never shows without its data. Case F317, red before.
  The cache (the relay and the ergonomist, 23 Nov; AeroDB caches the results of route/levels): its answer has `cache: { hit, computedAt }`
  like route/compute; `RE.levelsRead` reads it by the same `cacheOf`. A list per level served by the cache keeps on screen the time of its
  ORIGINAL computation, never the time of the tap, in the sentence of route/compute, « Du cache, calculé à … » (`rCache`, no new sentence).
  Case F319, red before.
- **23 Nov 2026 — « Auto » in two times: seven levels first, the others behind the list** (SOG-0586; the ergonomist's design after two
  measurements; a first click of « Auto » took 70 to 106 s for twelve levels computed, five shown). (1) The first time judges the SEVEN
  first candidates of `FuelLevels.autoCandidates` (one route/levels call); « Auto » keeps its choice among them, the progress says
  « niveau {n} sur 7 ». (2) Once « Calculer A → B » has drawn the list per level, the other candidates are computed BEHIND it, in one
  route/levels call, without a gesture; no line of the list moves; under the list one discreet line: « Calcul des {n} autres niveaux en
  cours… ». (3) At the end: « Les {n} autres niveaux n'apportent rien de mieux. », or « Un niveau plus économe a été trouvé : FLxxx. »
  with « Voir » — the only gesture that remakes the list (the levels of both times, five lines at most) and moves the pill « Auto » (and,
  in « Auto », the level of the flight). A route the pilot has already chosen holds: the line and « Voir » stay under « Itinéraire
  choisi », and « Voir » shows the list again with « choisie » on the line taken, the route and the level unchanged. (4) A new
  « Calculer » during the second time stops it (the launcher runs one job at a time) and starts it again after its answer, for the
  levels not received yet only; AeroDB also keeps each level judged (its « Auto 2 » lot): nothing computed is lost.
  Why seven — measured with the module itself (a fake launcher answering the 219 levels AeroDB computed with the tools of v3, 10 flights,
  the Caravelle S210 and the BE9L), the first time against the final choice on every candidate:

  | First time | S210 same choice | S210 time | BE9L same choice | BE9L time |
  |---|---|---|---|---|
  | 5 levels | 9/10 | 44 % | 7/10 | 51 % |
  | 6 levels | 9/10 | 57 % | 8/10 | 56 % |
  | 7 levels | 9/10 | 64 % | 9/10 | 62 % |
  | 12 (all) | 10/10 | 100 % | 10/10 | 100 % |

  The misses are never a verdict: a level ranked 6th to 12th whose ROUTE is shorter (EDDF-LEBL: FL250 at 620 NM against 726 NM above).
  Re-ranking on the distance of the first route computed changed no order on any of the 20 pairs: not kept. Limits: without « Calculer »,
  no second time — « Auto » keeps the choice of its seven first levels; « plus économe » is the ergonomist's word for the better choice of
  the same rule (verdict, semicircular rule, connector, then trip fuel). Cases F320, F321, F322, red before; F317 and F307 unchanged.
- **24 Nov 2026 — an end of a mission without a code enters the route at its position; the places keep their name** (SOG-0618, lot 0, fix; the user's P1 in flight: « ? → ? », then « il ne lit que des coordonnées là où la mission parle d'un lieu nommé »). `missionFlight` already gave the position of an origin or a destination without a code (`depAt` / `arrAt`, SOG-0193); `applyMission` kept it only beside a code. It now writes it as the first or last coordinate word of the route; the aerodrome field stays empty (it takes a code only: no runway, procedures nor weather without one, said once in those words). The name of a place is kept in `route.names`, keyed by the coordinate word like `route.holds`, and set as `place` on `route.points` by the same pass that marks the imposed points (`markLocks`), so a re-reading of the route keeps it; only the places of the visible part (`pilotView`), never a hidden one. The Map shows it once it reads `place` (BUGS: `pointsOf`, `render_route.js`). The explicit `icao` of a place is read by `frame/lib/mission.js` (V3 Frame's part). Case N259, red before. **F12 (the ergonomist, same day):** without `route_order`, `missionFlight` puts every point of the mission in the route, the key zone of a closed drawer included; `applyMission` keeps only the points `pilotView` cites (no drawer open at loading) — the filter is Fuel's, the shape of `missionFlight` is unchanged for its other readers (the workshop's trial reads it whole). Case N260, red before. **The speed (c), way (ii):** the mission's `cruise_speed_kt` is not applied — Fuel has no speed on the flight, its time and fuel come from the aircraft sheet or its performance model at the level, with the fuel flow that goes with them; imposing a speed would make the quote wrong in fuel. Said once, in the loading note (N259).
- **25 Nov 2026 — the pane of the mission chip hosts the block « Suite de la mission »** (SOG-0617 lot 1, SOG-0619: in the Pilot application the mission in flight has ONE place, this pane). The pane calls `DW.show` of `modules/missions/drawers_view.js` (Création's component, the same as the sheet's: one rendering, not a copy) on a `<section data-drawers hidden>` at its head, with `askSlot: null` (the gestures stay in the block) and `readerHost: null` (the pane IS the brief: no reader, no « Lire la mission »); `DW.stop()` when the pane closes or Fuel unmounts — the judge goes on, followed by the watcher. The body of the pane (risks, summary, objectives, teams, zones) now reads the mission through `DW.sees` (`pilotView` with the drawers opened): before, it read the whole mission, the zones of closed drawers included. `meta.files` lists what the block imports (I26). Case N271, the pane open: the drawer opens in the block and no note is raised.
- **25 Nov 2026 — the block of the pane is imported at its first opening** (SOG-0630). The frame imports the module.js of every module of the application to read its meta (readLevels): Fuel's static import of modules/missions/drawers_view.js therefore loaded the judge of the drawers (drawers_run.js and what it imports) on EVERY page of the Pilot application. It is now `await import(...)` when the pane of the mission opens (the same import text: one instance), `DW?.stop()` when it closes. Case N280 (Missions) is green with it.
- **25 Nov 2026 — the missing link between the arrival and the approach is said in the Procedures card** (SOG-0569, the ergonomist's decision 2 of 23 Nov; Fuel's part, the Map's is BUGS's). Under the approach line of the arrival: « Aucune liaison publiée entre {fin} (fin de {arrivee}) et {debut} (début de l'approche). » when the chosen approach (its transition if it has one, otherwise the approach: its first located point) does not start where the chosen STAR ends (its last located point). The rule is the Map's (procs.js procGap): the same name within 3 NM, otherwise within 0.3 NM. The sentence is the Map's (modules/maps/texts.js procNoLink, written first by BUGS), copied word for word in the four languages into procedures_texts.js; case F323 compares the two tables. Nothing is drawn or invented between the two points; nothing without an approach. Red before.
- **25 Nov 2026 — the border of a procedure group in the points list is neutral** (SOG-0592, the ergonomist with SOG-0569, 23 Nov). The group rows of the SID, the STAR and the approach had a 3 px border in the Map's procedure colours (--sog-map-sid, -star, -app); the Map now draws the flight's procedures in the route colour and compares with eight hues, so that colour said nothing the Map said. The border is the suite's neutral border (--sog-border); the group's title says what it is. Case F324, red before.

- **26 Nov 2026 — a Little Navmap record chosen on the Map is admitted** (SOG-0654, the relay's priority: « choisir une SID sur la Carte ne choisit rien »). `applyProposal` → `admit` refused every Little Navmap record (`status: 'lnm'` or `lnm: true`), for the address of the Map as for the engine's itinerary. The procedures card now has two doors: `propose(side, fields)` (a proposal by default, the engine's SID and STAR: Little Navmap still refused, SOG-0210) and `mapChoice(side, fields)` (the pilot's explicit choice on the Map, `#fuel?focus=dep|arr&sid=…`: a Little Navmap record admitted). A doubtful record stays refused in both; the value written is still the record's id, never the string of the address. module.js changes one word (the address calls `mapChoice`), no line added (SOG-0678).
- **26 Nov 2026 — only the exit of the SID chosen stays in the route** (SOG-0655, the user: « chaque SID choisie laisse trainer le dernier point de la SID dans le FPL »). RT.withProcedures removes the name of a SID tried before, but the exit the suite had written for it stayed. The route now keeps the words the suite wrote (`route.procWords`: exit, entry); when the procedure changes, the old one is removed before the new one is written. A point the pilot typed is never removed. Case F326, red before.
- **25 Nov 2026 — an empty procedure catalogue is said where the route is asked for** (SOG-0638, the ergonomist). As soon as the route is asked for (« Calculer A → B », « Contrôler », « Auto »), next to the buttons (visible on a phone without scrolling), one line per aerodrome of the flight whose catalogue is EMPTY (aerodb.procedures read once, procHave `any`): a reading gesture exists for it — « Aucune procédure de {terrain} n'est dans la base : sans elles, la route est refusée à son raccordement. » and the button of that gesture (S.P.readButtonFor, the same as the cause of SOG-0612 on the refused route); its State has no reader (procStateOf, readable false) — « Aucune procédure de {terrain} n'est dans la base, et la suite n'a pas de lecteur de procédures pour cet État : la route sera refusée à son raccordement. », no button. The computation is never prevented. A reading that brings its procedures removes the line and says the route already computed stale (SOG-0572: « Recalculer », never a computation by itself). Case F325, red before.
  Asking the catalogue when the route is asked (procHave) must never redraw the list while the computation runs: the answer of that read came back during « Calcul en cours… » and drew the old list over it (case F238, red on the first head: the proof line of the earlier answer seen as the new one). Both redraws (procHave, routeReadDone) wait for the end of the computation.

- **26 Nov 2026 — the route reader reads the item 15 forms it used to drop** (SOG-0679 temps 1, the relay on a word of the user: the flight rule is not a setting of the flight, item 15 says it). `frame/lib/route_text.js` tokenize gives a `form` to the words it can read: « VFR » / « IFR » (`rule`, never looked up as a point), « C/point/speed level level|PLUS » (`cruise`: its point, coordinates included, is a point of the route; the speed and the levels are not applied; the word is rewritten as read through `point.cruise`, checked again by its pattern), « TOU180040 » (`brgdist`, bearing 000 to 360: read, NOT placed, since the bearing is magnetic and the suite has no variation to apply); a group carries its `speed` (never applied to the quote). `route_model.js` returns `notUnderstood` (the words with no form, the bearing-distance points included, in the order of the text; a joined airway G54-R66 stays a way) and `rules` ([{ rule, after: the point before or null }], for the reading in plain words of the next step). Fuel says « Non compris : {mots}. » under the route (`modules/fuel/route_lines.js`, the lines under the route moved out of resolveRoute first: :recycle:, SOG-0678), twelve words at most, as text. The words kept as `word` keep their place for the FPL (fpl.js writes them as they are); « VFR » / « IFR » are no longer points there either. The levels written at a point stay steps of the quote: the sentence about what is not applied waits for the ergonomist.
  The ergonomist's six lines (26 Nov, the relay's GO): under the route field, `[data-rread]` (`route_lines.js` readingPaint), each line only when it has a reason to be: « Règles de vol : {lettre} — VFR jusqu’à {point}, IFR de {point} à {point}, puis VFR. » (`flightRules` of route_model.js: the rule at the departure is the one written at the head or against the departure, else the opposite of the first change; a change repeating the rule in force does not count, two at one point: the last, at the arrival: none; I or V without a change, Y from IFR to VFR, Z from VFR to IFR), « Niveaux écrits aux points : appliqués comme paliers. » (the steps stay in the quote: the ergonomist kept them), « Non appliqué au devis : les vitesses écrites dans la route. », « Niveau en tête de la route ({a}) non appliqué : le devis garde le niveau du vol ({b}). » only when they differ (the quote's level: the flight's, else the sheet's reference, as routeFl), then as WARNINGS « Non compris : … » (« C/… » included, its point still a point of the route) and « Point non situé : {jeton} (relèvement et distance) : il n’est pas dans le tracé ni dans le devis. » — not placed because the ICAO bearing is MAGNETIC and the suite has no magnetic variation to turn it into a true bearing; placing it with a true bearing would put it several NM off without a word. So that these lines say what the text holds, the text keeps what it used to erase: the head group stays written, a speed written with a level at a point stays with it (`point.speed`, rewritten « LUGEN/N0280F150 »), a group in the middle becomes the speed and level of the point before it (« TOU N0450F370 » → « TOU/N0450F370 », the same item 15); the speed always follows its level (dropped with it when the level repeats the previous one).

- **26 Nov 2026 — the forms of a valid item 15** (SOG-0679, the user's addendum: two routes he says valid, written to BUGS SOG; the idea of BUGS's local commit ee885546d taken into the reader of SOG-0679, which is fuel's). `route_text.js`: a speed-level group may end in « VFR » (« K0210VFR »: `vfr`, the reader records the VFR rule there, as a written « VFR »); « OAT », « GAT » and « STAY1/0045 » have the form `remark`: understood, kept in the text, never looked up, never « Non compris », no line of their own, except a stop: « Non appliqué au devis : la durée des arrêts écrits dans la route (STAY). » (the relay, 26 Nov: the rule of temps 1 says what is not applied; grey, as the line of the speeds; French only, SOG-0680: route_lines.js stays); « A045 » after a speed or after « / » is an ALTITUDE in hundreds of feet (`alt_a`, 4 500 ft, read 0 before) and is written back « A045 », while « A34 », « A345 » bare stay airways; Mach groups were read already. `route_model.js`: a cruise climb whose point is itself a bearing and distance (« C/NTR270010/… ») puts that point among the points « non situés » (the warning of SOG-0679) instead of « points non reconnus ». A named NAT track and Atlantic coordinates were read already (SOG-0372, SOG-0211). No new screen text. Case F334 on invented routes of the same shape, red before.

- **27 Nov 2026 — a cruise climb « C/… » is a valid form, never « Non compris »** (SOG-0679, the ergonomist's retouch, through the relay: the line of 26 Nov that said « C/… » « Non compris » in orange was a false alarm, withdrawn). `route_model.js` reading: « C/point/speed level level|PLUS » goes to `climbs` (the words as written), never to `notUnderstood` any more; its speed is the climb's and is no longer counted among the speeds written. « Non compris » keeps only what the reader does not recognise. No new line: the grey line of what is not applied (`route_lines.js`, the key `speeds` of `[data-rread]`) is composed — speeds only « Non appliqué au devis : les vitesses écrites dans la route. », one climb « … : la montée en croisière écrite dans la route. », several « … : les montées en croisière écrites dans la route. », speeds and climbs « … : les vitesses et les montées en croisière écrites dans la route. »; the plural written in full, never « (s) ». The ergonomist gave the speeds-and-climbs form in the plural; with ONE climb the line says « les vitesses et la montée en croisière écrites dans la route. » (the same rule of the plural written in full), said to the relay. French only (SOG-0680): route_lines.js climbOne, climbMany, speedsClimbOne, speedsClimbMany.
  **Fact (the ergonomist asked for it written here):** from the point of a cruise climb, the quote keeps the level of BEFORE that point — neither level of the climb is taken. The reader places the point with no level (`add(point, coords, 0)`): it is no step, and the steps of the quote (the points of the route with a level) carry the level in force through it. Its speed is not applied either. Case F335 (the four forms; on the screen a route with « C/… » alone: no orange line, the grey line of the climb, the point without a level), red before; F327 and F334: their readings and lines follow.

- **26 Nov 2026 — the direction of the airways, per State** (SOG-0669, the ergonomist; AeroDB, its SOG-0669 commit). The engine's gap « Sens et vitesses limites » is cut in two: « Vitesses limites » keeps its name and sentence (shown as before, the engine's French), and the direction is an entry WITHOUT a sentence, `{ code: 'direction', known, unknown }`, the States as the main ICAO prefix of their zone (LF, ED, EG, LS, LI…; the zone code for a zone without aerodromes), so that their names come from aerodb's EAD_STATES (SOG-0556) and never from Intl or a table kept here. route_engine.js normalize keeps it (prefixes of two to four signs, once, forty at most; an entry with both lists empty is dropped), `route_limits.js` writes it in the language of the screen (moved out of module.js first, :recycle:, SOG-0678), in the ergonomist's sentences of 26 Nov — no preposition, the States as a list, a semicolon before the consequence: « Sens des voies vérifié : {k}. Inconnu : {u} ; une voie peut y être prise à contresens. », « Sens des voies vérifié sur toute la route. » with nothing unknown, « Sens des voies inconnu : {u} ; une voie peut y être prise à contresens. » with nothing known. The copy kept on the device goes through the same check. Under « Non vérifiable », `direction_unknown` { via, state } reads « {État} : sens de {via} inconnu. » (the State first, as the RAD lines of SOG-0556) and `direction_unknown_more` { count } « et {n} autres voies au sens inconnu »; route_reasons.js stateName is exported for route_limits.js. The title « Non vérifiable : N point(s) » counts the « et N autres » line as one point, as for any line.

- **26 Nov 2026 — the ceiling said is the declared one** (SOG-0674, the ergonomist; the user's Concorde: sheet ceiling 60 000 ft, the screen said « plafond (FL547) »). `ceilOf` takes the lowest of the sheet's ceiling and `perf.ceiling`, and `perf.ceiling` is itself the lowest of the declared ceiling and the MODEL's (`modelCeiling`, where the climb rate falls to 300 ft/min, 100 for a piston): the computed value was said as « le plafond ». `ceiling.js` (moved out of module.js first, :recycle:, SOG-0678) now tells the two apart (`ceilingsOf`): `declared` = the sheet's `cruise.ceilingFt`, else EUROCONTROL's (`perf.ceilingGiven`); `calc` = the model's, only when lower. Under the Level field and on a card: above the declared ceiling, the words of SOG-0562 with the DECLARED value; above the computed limit only, « Au-dessus de la limite de montée calculée du {type} (FL{c}) ; plafond déclaré : FL{d}. » / « au-dessus de la limite de montée calculée (FL{c}) ». « Auto » still never proposes a level above the lower of the two (`ceilOf`, unchanged: the model computes no cruise above its own limit). French only (SOG-0680): ceiling.js lvlCalc, lvlCalcD, rAboveCalc. Case F330, red before.

- **26 Nov 2026 — an error answer of SimBrief says its cause** (SOG-0677; the user: « ce 400 est arrivé au moment où j'ai voulu importer le dernier plan simbrief », the launcher's log « échec relais : …/api/xml.fetcher.php : HTTP 400 »). What the request sends: `xml.fetcher.php?userid=…` for an identifier made of digits, `username=…` otherwise, `json=v2`, through ctx.net (the launcher's relay passes the status and the body of an error answer as they are: tools/launch.py frame_net). What SimBrief answers when it has nothing to give: HTTP 400 and a JSON body whose `fetch.status` says why (no flight plan on file for the user, unknown user). The screen read the body of an ok answer only, so a 400 was said « SimBrief n’a pas répondu (400) ». `simbrief_fetch.js` (moved out of module.js first, :recycle:, SOG-0678) now reads the body of an error answer: the two statuses SimBrief documents are recognised by their words and said in French, with the identifier asked (the pilot's own, on his own screen); any other status is quoted as text (one line, 120 signs, no control character, escaped by the frame's notes) with the HTTP code; no readable status: the HTTP code alone. The request itself is unchanged: nothing it sends is wrong as far as the code reads it (an identifier of digits that is in fact a username would be sent as `userid` and answered « unknown user »: the sentence then tells the pilot to check it). French only (SOG-0680): simbrief_fetch.js sbNoPlan, sbUnknownUser, sbRefused, sbHttp. Case F331, red before.

- **26 Nov 2026 — the TAF of the aerodromes proposed, folded under their line** (SOG-0660; SIG-88a5feb299: « le taf n'est toujours pas affiché sur les terrains proposés »). The TAF of each aerodrome proposed was read and judged (an hour around the arrival at it), said only by the sign of its line and the words of its reserve. The relay, by the precedent of SOG-0559 (the METAR observed under the alternate's line): its TEXT is shown, folded, under the line — `altn_wx.js` tafFold (the line of SOG-0559 moved there from module.js first, :recycle:, SOG-0678): a closed fold « TAF » (a code, the same in every language: no new sentence), the raw text of the TAF (an untrusted entry: one line, no control character, 1 200 signs at most, escaped); nothing without a text read. The line of a proposal is a flex row: it wraps, and the fold takes a whole line under it (altn_wx.js CSS). Case F332, red before.

- **27 Nov 2026 — the sign of a line proposed said in words, once** (SOG-0690 (a), the ergonomist: a sign without a word is a defect). Each line of « Proposer un dégagement » says its sign right after the code of the terrain (`altn_wx.js` signSay, `[data-altnsay]`): « ✓ » « Possible. », « ! » « Possible avec réserve : {réserve}. » / « Possible avec réserves : {r1}, {r2}. » (the plural written in full), « ? » « Non jugé : {cause}. », the cause of SOG-0559 for the weather (« pas de TAF », « l’arrivée ({at}) est hors de la validité du TAF », « le TAF ne donne pas de catégorie à l’heure d’arrivée », « la durée du vol est inconnue »; « météo non lue » with its reason in brackets). The phrase REPLACES the reservation or cause written further in the line (never said twice); the short words of the reservations stay TX.altnPropWhy of module.js. « ✕ » (LIFR) keeps its line as before, without « Prendre ». French only (SOG-0680: altn_wx.js sayOk, sayWarn, sayWarns, sayGrey, sayGrey0, cNoTaf, cNoTime, cOutside, cNoCat, cNoKey). Case F345 (the words of each sign; a list with one line of each sign), red before; F302 follows.
- **27 Nov 2026 — no reading offered for an aerodrome the base does not know** (SOG-0688; AeroDB's fact: Fuel offered « Lire à la demande » for any four-letter code of a readable State, even absent from the base; the reading left, EAD found nothing, and the screen said « … : aucune procédure lue — 0 document(s) … » without a cause). The field already says « inconnu » (frame/lib/ad_field.js: `nameKnown(code) === null`); the host of procedures.js now gives `adUnknown(icao)` from it, and for such a code there is no reading button — on its row of the Procedures card (`metaHtml`, « aucune procédure publiée » alone), in `readButtonFor` (the alternate's line, the refused connector, SOG-0638) — and no line of SOG-0638 (`noProcPaint`). No new sentence. AeroDB's `fetchProcedures` answers « unknown-aerodrome » at once as a second guard (bcdb0e8f9). While the base has not yet answered for a code (`nameKnown` undefined), the button is still drawn (hiding it would need the card redrawn at the answer of the field: not in this lot); a tap then gets AeroDB's « unknown-aerodrome », and the PAGE chooses the sentence by what it knows of the code (`adState`: 'unknown' | 'pending' | 'known', the ergonomist, 27 Nov — one sentence for both would be false while the base has not answered, SOG-0687 again): not answered yet « La base n’a pas encore répondu pour {terrain}. Réessayez dans un instant. », answered and unknown « {terrain} n’est pas dans la base : aucune procédure à lire. » (procedures_texts.js procAdPending, procAdNotInBase; French only, SOG-0680). Cases F344 and F346 (the answer of the base held by the case), red before.

- **28 Nov 2026 — « ✕ » in words, the proposed line in two sentences, one judge for the Map** (SOG-0702, the ergonomist on the captures of F345). (1) « ✕ » follows the rule of the other signs: `altn_wx.js` signSay says « Impossible : {cause}. » (sayErr; sayErr0 « Impossible. » without a known cause), the cause being only what makes the line « ✕ » (ERR_WHY: the LIFR weather), never a reservation of a possible aerodrome; said once, it replaces the words further in the line. (2) The line of the aerodrome touched on the Map is two sentences: altnProposed « Proposé : {icao}. » (the full stop in the four languages), then the words of its sign. (3) The list showed proposalOf().sign (✓ ! ? ✕) while the document of the Map carried `state`, the same function reduced to ok / warn: a « ? » became « ! » on the Map. Each aerodrome of the document now carries `sign`, the sign of its line (ok, warn, grey; « ✕ » stays out of the document); `state` kept for the Map of today. Painting by `sign` is modules/maps/altn.js (BUGS). French only for the new words (SOG-0680). Case F345 extended, red before.

- **28 Nov 2026 — the Procedures card follows the code typed** (SOG-0703, the ergonomist on F346: a code typed in the field left the card on the procedures of the aerodrome of before while the base had not answered — the flight takes the code only once the base knows it). `procedures.js` icaoOfSide reads the complete code typed in the field of its side first (host.typed, `module.js` typedAd: a code the flight does not hold yet), and so do sideModel and rowsKey; the input of the departure or arrival field calls S.P.sync, so the side empties at once and says the waiting line of the page (« Lecture des procédures de {icao}… », SOG-0345; no new sentence). When the base answers that it does not know the code, the card is drawn again: its side says the sentence of SOG-0688 alone, « {icao} n’est pas dans la base : aucune procédure à lire. » (procAdNotInBase, `data-procnotinbase`; no button, no line « zone manquante »). F344's line (no reading offered) unchanged. Case F346 covers typing again, red before.

- **28 Nov 2026 — « périmé » instead of ⌛ at the end of a label** (SOG-0705, the ergonomist: the word of the Map, SOG-0602 — « ⌛ » reads « calculation in progress »; this reverses the decision of 29 Oct, « a short symbol rather than the word »). `procedures.js` procOld() « · {procStale} » replaces the constant PROC_OLD everywhere it was used: the options of the lists, the label and title of a choice, the notifications, the line « lu le … » of a reading of a past cycle. procStale is the word of the Map in its four languages (« périmé », « out of date », « veraltet », « desactualizado »: modules/maps/texts.js procStale). The mark of a folded side (« ⌛ » for 'old', SOG-0308), asked to the relay: the ergonomist, 28 Nov, « oui, le mot « périmé », comme partout » — the mark 'old' is the word (procStale, a pill that never wraps); when the place is short the sentence of the side gives way (`.fu-sumtext` shrinks and wraps), never the word (case F349, red before). French manual and SPEC follow; en, de, es manuals in the SOG-0680 debt. Cases F13, F21, F27, F34, red before.

- **28 Nov 2026 — the forecast weather said once per proposed line, the fold « Détail »** (SOG-0690 (b) points 2 and 3, the ergonomist; no new block, no new threshold: those of Q-0075). (2) `altn_wx.js` signSay: a good forecast (VFR, MVFR: the weather criterion ok, code wxCat) said by no reservation follows the verdict, « Possible. Météo prévue : VFR. » (sayWx); the reservation and the cause say it in their words, « météo prévue IFR » (cIfr), « météo prévue LIFR » (cLifr); a weather not judged keeps its cause (« Non jugé : pas de TAF. »). The METAR observed of SOG-0559 stays where it is. (3) The fold « TAF » of SOG-0660 becomes « Détail » (detailFold): the list of « Critères du dégagement » as it is (`critsHtml`, moved out of module.js by the :recycle: before; the sentence of each criterion by `altnWhyText`, moved out of altnChkDraw), then the text of the TAF when it is read; every proposed line has it. The CSS of the list now targets its own lines only (`.fu-altnprop>ul>li`), not the lines of the fold. French only (SOG-0680). Cases F345 and F332, red before. Points 1 (the pastille of the Map, to be exposed by BUGS), 4 (the order, the question of « Proposé ») and 5 follow.

- **28 Nov 2026 — the proposed list ranked by verdict, the aerodrome designated on the Map at the head** (SOG-0690 (b) point 4, the ergonomist's answer (a), with one word corrected; Features' fact: « Proposé » was the aerodrome TOUCHED on the Map, put first whatever its verdict, not the best). The aerodrome designated on the Map stays at the head whatever its verdict, « Impossible » included (no « Prendre », like every ✕ line); its line begins « Désigné sur la Carte : {icao}. » (altnProposed, French only), then its verdict in words; the word « Proposé » is gone. Under it the THREE CLOSEST others (the relay, train 11: never a farther one brought in by the ranking) are ranked by verdict — Possible, Possible avec réserve, Non jugé, Impossible (`altn_wx.js` RANK) — then by distance, ranked ONCE (P.order, at the first drawing of the list, which comes after the weather of the seven is read; a designation reads one weather and ranks nothing again); without a designation nothing is at the head. A weather not known is « Non jugé », so it still comes after the aerodromes judged (SOG-0544). The title: « Les plus proches de {arr}, les meilleurs d’abord » (altnPropHead, French only). The document of the Map keeps its order (ok before warn, then distance). Cases F351 (new) and F345, red before; F262, F275, F303: the order of their list, expectation changed on purpose.

- **28 Nov 2026 — the line of the chosen alternate in the words of a proposed line** (SOG-0690 (b) point 5, the ergonomist's answer (a): short words, a verdict never without its cause, the figures in the fold). « Dégagement {id} : ne convient pas (piste) » and its count (« 2 bons ») give way to « Dégagement {id} : Impossible : piste trop courte. Météo prévue : VFR. » (the relay, 28 Nov: the head « Dégagement {id} : » kept, altnHead; the weather on every line whatever the verdict): `altn_wx.js` chosenSay — the verdict of judge, the causes in the order runway, aids, weather, distance (a runway in failure, the reservations and causes of proposalOf, the LIFR weather, the distance), said by signSay. The CLOSED list of short words: « piste trop courte » (rwyShort), « pas de piste en dur » (rwyNoHard), « trop loin de l’arrivée » (distFar), the reservation « trop près de l’arrivée » (distNear); several causes one after the other with a comma. Every criterion code that can fail has its short words today (runway: rwyShort, rwyNoHard; weather: LIFR; distance: distFar): a cause without short words would give « Impossible. » alone and be told to the relay. A good forecast follows any verdict (« Météo prévue : VFR. », rule (2): said once per line). The texts altnChk, altnCount, altnCountOk, altnK are retired (module.js −26 lines). French only (SOG-0680). Cases F350 (new), F257, F287, red before.

- **28 Nov 2026 — the folds of the alternates kept, the block patched line by line, the proposal through a round trip to the Map** (SOG-0713, SIG-f556a97602; SOG-0714, SIG-29ccba7848; the ergonomist, corrected on the user's word « Pour les replis, tu n'utilise pas un framework commun ? »). The facts: altnChkDraw rewrote the whole block (box.innerHTML) at each event — the top fold took back its state, every fold of a line was rebuilt closed; on the phone, going to the Map unmounts Fuel and `unmount` drops S, so S.altnProp and the state of the folds were lost (the body rebuilt AND the proposal gone). R1: the folds of the alternates are folds of `frame/lib/fold.js` with a key — « altn-prop » (the top fold), « altn-crit:{code} » (« Critères du dégagement »), « altn-detail:{code} » (the « Détail » of a line, SOG-0690 b) —, their state in S.altnFolds, given to fold() at each drawing and received from wireFolds() (the common listener; no new « toggle » listener of Fuel). R2: at `unmount` the proposal (when not pending) and S.altnFolds are kept in the module (ALTN_KEEP, with the key of the flight: departure, arrival, aircraft); altnKeepBack gives them back to the next mount for the same flight, nothing for another one; the proposal becomes « à recalculer » only by the rule of SOG-0566. Nothing is written in a document. R3: the block takes its new HTML by `altn_wx.js` patchInto — a node equal to the new one stays the same node, an element of the same name and key (data-cand, data-fold) keeps its node wherever it moved (a designated line inserted at the head), its attributes and children updated; only the line that changes is redrawn, nothing blinks, the scroll does not move. The other folds of Fuel pass to fold.js later (SOG-0718, a :recycle:). Case F352, red before.

- **28 Nov 2026 — the reds of the train 11 (Essais) on SOG-0690 (b), SOG-0713, SOG-0714**. F332, a question of rule settled by the relay through the title the ergonomist decided (« Les plus proches de {arrivée}, les meilleurs d’abord »): the list takes the THREE CLOSEST first (the order of the search: runway and aids checked, then the distance), THEN ranks them by verdict and distance (P.rank, once, the weather read) — the ranking never brings in a farther aerodrome (XQPF stays out, XQPE in); the aerodrome designated on the Map stays at the head, besides. F7: `unmount` read S.flight before the flight was loaded (altnPropKey of ALTN_KEEP): nothing is kept without a flight. F262 (Essais's measure): a criterion without values — a weather criterion wxNotRead or wxNoTaf when the weather layer is neither busy nor failed — made altnWhyText read c.v.l of undefined; it now says that criterion's sentence without a number. Besides, a terrain given back by the address (#fuel?altn=) knows its runway and aids by their state only (the document of the Map keeps no values, nor their codes): « Détail » says only the criteria that have their sentence — nothing invented. F287: the code was right (the weather follows every verdict); the case read the line while the weather of the alternate was read again after the arrival changed — it now waits for the whole sentence, its head in the language of the case.
- **28 Nov 2026 — the sign of an alternate is the pastille of the Map** (SOG-0690 (b) point 1, the ergonomist; BUGS's `frame/lib/altn_sign.js`, 56f3760e9). The sign of each proposed line and of the line of the chosen alternate is altnSignSvg(sign) — the ringed pastille the Map paints, the same drawing and the four colours of Q-0075 —, through `altn_wx.js` pastille (class fu-altnpast, 22 px), never a character alone; the signs of the criteria in the fold keep their character (the block reused as it is). Night or day: by the shared rule when altn_sign.js gives it (pageDark), day otherwise — the rule of the brightness of the background is not copied into Fuel (it is already copied in six modules; asked to BUGS). Case F353, red before.

- **28 Nov 2026 — F354 still red on the final head of the train 11 (32c7f795b): the CASE**. The value said and sent is the one of the
  quote — the cruise TAS of the performance model at the level of the flight, what the IFPS judges (SOG-0514) — not the figure typed in the
  sheet. The invented sheet (1 650 kt, no reference altitude) had its reference estimated at FL420 by the model, hence about 1 070 kt at
  FL200, inside the bounds: the page rightly said nothing. Measured with the model alone (node): 2 500 kt gives about 1 900 kt at FL200;
  the case uses it. The word, decided by the ergonomist (b, the origin kept): a value recomputed at the level of the flight — the cruise
  TAS of the quote, the AVERAGE climb rate up to the filed level — is said « {Grandeur} au FL{n} d’après la fiche ({v} {unité}) … »
  (perfFields gives `fl` in its `bound`); the descent rate and the terminal speed (the APD sheet) leave as written and keep « … de la
  fiche ({v} {unité}) … ». F354 writes both sentences in clear (1 907 kt at FL200; 30 ft/min). The terminal speed (the ergonomist's answer
  a): it comes from the EUROCONTROL sheet of the TYPE, not from the sheet of the aircraft — « Vitesse terminale du type {TYPE} d’après
  Eurocontrol ({v} kt) … », grey, at the same two places, and « Ouvrir la fiche » is not shown when it is the only sentence (nothing the
  pilot can correct there); F354 (iv) with an invented type and value.

- **28 Nov 2026 — the train 11 on 42dcfb03b, the last two reds of Fuel**. F354 (the code): the box of the bounds of SOG-0721 was drawn by renderRinfo only, once, when the route step is drawn — the quote or the sheet not read yet, it stayed empty, and a level changed on the step never greyed « Calculer »; refresh() now draws it after staleDraw, each time the quote is computed again. F353 (the case): the browser writes the attributes of the SVG again, so two strings differ for the same drawing — the case parses the string of altnSignSvg in a template and compares the nodes (isEqualNode), the equality of the drawings kept.

- **28 Nov 2026 — every fold of Fuel is a fold of frame/lib/fold.js** (SOG-0718, :recycle:, the relay after the user's « Pour les replis, tu n'utilise pas un framework commun ? »; no change of behaviour). The 26 hand-written « <details> » of module.js, procedures.js and route_limits.js are built by fold() with the same classes, attributes, summaries and bodies (checked: the markup is the same); the two « toggle » listeners of module.js (the loop over details[data-fold], the stations along the route) give way to the one wireFolds of the screen and its onFold: the folds of the alternates in S.altnFolds (SOG-0713), the stations along the route for this screen (wxmids), the list of the points never kept (SOG-0222), the others kept on the device (UI_PATH) and a fold opened redraws the screen, as before; their open state is now drawn by fold() from that state instead of being set after the drawing. The two places that rewrite a fold's markup (the routes unfolded, the VORs of the route) match fold()'s output.

- **28 Nov 2026 — a value of the route request outside the bounds of the engine, said before it is sent** (SOG-0721, a Bug, the ergonomist's decision on the follow-up of SOG-0688). Features' fact: since the bounds of the engine were aligned on the page's (96fc66fde), perfFields returned null for one value out of bounds and the page sent NONE of the aircraft's speeds — the engine computed with its own, in silence (or a level out of FL010 to FL660 was omitted: the engine's level). A. A value of the sheet (cruise speed, climb rate, descent rate, terminal speed): `route_engine.js` perfFields sends the nearest BOUND (PERF_BOUNDS, those of tools/route_engine/plan.py) and lists it in `bound` (not enumerable: the request does not copy it); `route_bounds.js` says it in ONE sentence, « {Grandeur} de la fiche ({v} {unité}) hors de ce que le calcul de route accepte ({min} à {max} {unité}) : il compte {borne} {unité}. » — the closed list Vitesse de croisière, Taux de montée, Taux de descente, Vitesse terminale, in that order, one sentence per value —, in grey under « Calculer » as soon as it is known with « Ouvrir la fiche » (the sheet in Maintenance), and in the reasons of the computed route (where « Vitesses par défaut du moteur » is said, perfDefaultHtml); the computation stays possible, the button never greyed; it replaces the sentence of 27 Nov (« … dépasse … »). B. A level of the flight outside FL010 to FL660: « Calculer » and « Contrôler » greyed (aria-disabled, the form of « Copier pour Eurocontrol »), « Niveau hors de FL010 à FL660. » under them, routeAsk sends nothing and no level by default; the level field has no validation note of its own for this range (its « Au-dessus du plafond » is another cause). No level at all is not « out of bounds »: the engine takes its own (SOG-0517). F347 stays for a malformed datum (400). French only (SOG-0680). Case F354, red before.
- **28 Nov 2026 — the performance model calibrated once for the same arguments** (SOG-0731, a Bug of the performance pass, the ergonomist's decision on the profile of Essais: at the opening of Fuel all the long tasks came from the quote — refresh → compute → climbWith → vy → golden → roc — the model calibrated 3 times cold and 2 times warm, its inputs unchanged; way (a) of the relay). Features' facts: the calibration (calibrateP0, the search of the reference altitude) runs in `FlightPerfModel.create`, which reads only its arguments, the engine class db gives (powerOf, the shared catalogue included) and the language of its notes; compute builds fresh but equal arguments at each call (structuredClone of the sheet, modelSheet, db), and its signature of SOG-0435 (S.computeMemo) is read only AFTER perfModel — the model was rebuilt even when it hit. Rule: `performance_model.js` keeps its LAST model, one entry, for arguments identical in value; the key is ALL the arguments (the ergonomist: none left aside « because it never changes »): JSON of the profile and of the whole options — db, dIsa, apd and any other —, plus the two things create reads outside them, the engine class of the shared catalogue (powerOf) and the language; a function in the arguments refuses the key, a non-finite number keeps its name; never a state of the screen, and S.computeMemo did not move. The model gets copies of the profile and of the options (it reads them later too: climb speed), db given as is (compared to the shared base), and it is frozen with its notes, so no reader can change the next one's; no reader writes it today (levels.js, model.js, route_engine.js, module.js read). Cold, an apd arrived between two computations changes the key: the model is built again, which is right. Way (b), one refresh per task, was not taken: callers read S.C at once (« Démarrer », the writing of the flight after the procedures, levelAuto). Measured in node on an invented jet sheet: the key 0.01 ms, create 10 ms, a call found again 0.02 ms. Case F355, red before (two calls, two models; db and apd changed give a new one too); no figure expected changed.
- **29 Nov 2026 — a type outside the ICAO list: ZZZZ in item 9, TYP/ in item 18** (SOG-0733, the user's report: Eurocontrol refuses the copy, EFPM228 ARCTYP; the relay's choice (C), « sources officielles d'abord »). Features' fact: `fpl.js` wrote the type of the sheet as is in item 9 as soon as it had the form of a designator; and the source of a record of the types base does not say whether it is in the list (of 85 records whose source is not « ICAO Doc 8643… », 57 are official designators, C152 or AT72, the 28 others are not). Rule: a designator is official if it BELONGS to the list of Doc 8643. The generator (`AircraftDB/update_aircraft_db.py`, mark_doc8643, at each write of the base) marks each record `doc8643` from the cached list, and `__meta.doc8643` gives the size of the list; no list read, nothing is marked. `fpl.js` typeFor(code, catalogue): the flag decides; a record without it (base not regenerated yet: the user's gesture, nothing of data/ written by a session) is official unless « hors OACI » (icao false, or its source says it), so « manual/common » keeps item 9; a type absent from the base is not; an empty base or no catalogue says nothing (the type as before, never ZZZZ for every type). An alias of the base that leads to an official designator writes the designator. Outside the list: ZZZZ in item 9, TYP/<type> in item 18 after REG/ and before ALTN/ (appendix 2); the wake category and the equipment unchanged; the note under the copy « Type {t} absent de la liste OACI : écrit ZZZZ, et TYP/{t} en case 18. » (the relay's words, awaiting the ergonomist; French only, SOG-0680). The Data screen says nothing new: it says what an update brings for the countries only. Cases F356 (the message and typeFor), F357 (the screen, captures 390 and 1280) and F358 (the generator, static), red before; invented types, base and list.
- **29 Nov 2026 — the point the engine placed wins over a far homonym; a jump makes the route « à examiner »** (SOG-0735 (b) and (c); AeroDB's fact: the engine writes a point of the route the base of the workstation knows only at the other end of the Mediterranean, and the reading of the text preferred that homonym to the point the engine placed, S.takenPts). (b) `frame/lib/route_model.js` find: a known point marked `placed` (the engine's, for the route taken) wins over the candidate of the base when that one is more than JUMP_NM (1 000 NM, the relay's bound, the ergonomist may change it) from the previous point, or put aside as far; it is then said neither far nor homonym; a candidate nearer, or a known point the engine did not place, as before (aerodb first). `module.js` knownPoints marks the engine's points `placed` and replaces a point kept by an earlier reading more than JUMP_NM from them (that homonym). (c) The relay's choice (A), by SOG-0532 and SOG-0529: the line of the jump under the route was already a warning ([data-rwarn] is f-warn — Features' fact said « en sourdine », corrected); « Route à examiner : {a} → {b}, {nm} NM d’un point au suivant. » (route_lines.js jumpLines, the jumps of the LAST reading of the current text, three at most) comes before « Copier pour Eurocontrol » and again in the notification of the copy; the copy stays possible. French only (SOG-0680). Cases F359 (the reading, an invented base with a homonym 1 200 NM away) and F360 (the sentences and the screen, an invented route by coordinates, captures 390 and 1280), red before.
- **29 Nov 2026 — one language per sentence: the State in a French-only sentence is named in French** (train 19, Essais: F306 red since SOG-0695 de8937a4b — « Belgien : données périmées… » on a German screen). `route_reasons.js` rowLang: a row of ROWS without its four languages (French only, debt SOG-0680) says its names and dates in French; the stale sentences (stale_cycle, staleMany, their State and cycle) follow it. When their translations come, the names follow the screen again by themselves. F306 unchanged, red before in en, de, es.
- **29 Nov 2026 — « à reconstruire » only when Données says so** (SOG-0739, the user's report: Carburant said Italy « base installée, fichier du cycle absent — à reconstruire » while Données said it up to date; the relay's decision). `zone_gap.js` zoneState no longer deduces the state from the published cycles (« every cycle older than the AIRAC in force »: blind to the rhythm of the source, SOG-0369, and to base/status): it reads the last state per zone that Données keeps on the device (`cache/data/status-last.json`) through BUGS' small shared file `../data/status_kept.js` (never modules/data whole; keptOf), and says « à reconstruire » only for a zone kept `stale`. Without a known state (no file, a zone absent from it, a state written under another AIRAC cycle) nothing is said of the cycle; `never-built` and `failed` do not make the line (Données words them otherwise: « jamais construite », in red); « non installée » and « ni points ni voies » as before; same words, same gesture « Mettre à jour {zone} ». A state kept less than two minutes ago is not shown by Données, so Carburant says nothing then (the relay: the safe side). `meta.js`: reads `cache/data/status-last.json`; files `../data/status_kept.js` and `../data/model_status.js` (I26). Cases F361 (zone_gap.js on an invented zone and publication) and F115 (the screen, a kept state « à jour » then « à reconstruire » on a base of an older cycle), red before.
- **30 Nov 2026 — train 24, F366 and F365 red: the cases' fixtures, not the code** (the relay's reading). F366: the case set `st['issues'] = []`, which the fake launcher reads as « none given » and answers its default error « RAD LF9999 »; the screen rightly said it under the route and the copy rightly counted it (« 1 écart »): an incomplete check without deviation already says « Contrôle incomplet faute de données » (copy_said.js, n = 0 and incomplete). The case now passes `extra_check = {issues: []}`. F365: the invented zone had one name; a published zone always has four [fr, en, de, es] (aerodb zones()), and without the English one the line fell to the country name of the code (Intl: « XB » is « Pseudo-Bidi »). The fixture now has four names; the English line says the English one.
- **30 Nov 2026 — a jump of more than 1 000 NM is said once on screen, under the route** (SOG-0735 (1), the ergonomist's words, train 24). The line « Route à examiner : … » above « Copier pour Eurocontrol » (`[data-fpljumps]`, SOG-0735 (c)) is removed: the jump is said under the route ([data-rwarn], a warning), and again by the notification of the copy (unchanged); the copy stays possible. F360 changed, red before ([data-fpljumps] present).
- **30 Nov 2026 — a block fuel above the usable fuel of the sheet: « étape hors d’autonomie »** (SOG-0737, the ergonomist's words, train 24; Features' reading of 29 Nov: Carburant never compared the block with `usableFuel`, a leg of 20 h for a light aircraft was said nowhere). `autonomy.js` autonomy(quote, sheet): the nominal block of the quote and the usable fuel of the sheet, both in the unit of the sheet; nothing compared without a usable fuel, a fuel flow or a block. The result says, as a warning line under the tiles (`[data-overusable]`, next to « Masse à l’atterrissage au-dessus de la MTOW »): « Carburant au bloc ({b}) au-dessus du carburant utilisable de la fiche ({u}) : étape hors d’autonomie. », both by fuelTxt, so in the same display unit. Nothing blocked. French only (SOG-0680). Cases F362 (pure) and F363 (the screen, a sheet in lb shown in kg, captures 390 and 1280), red before.
- **30 Nov 2026 — a route that is only a direct says so BEFORE the copy** (SOG-0734, Features' reading of 29 Nov: the user copied a plan whose item 15 was « DCT » for a direct of more than 2 000 NM; the sentences that say it — « Aucune route calculée entre {dep} et {arr} : calculez-en une ou saisissez-la… », then the route check's own sentences or the length of the direct — were only in the CLOSED fold of the copy, and in the notification once copied). `module.js` fplDraw: the same sentences (fplDirectNotes) make a warning line `[data-fpldirect]` before « Copier pour Eurocontrol », as the broken rules (SOG-0532) and the jumps (SOG-0735 c); they leave the notes of the fold (never said twice on screen); the notification of the copy unchanged; the copy stays possible. No new word. Whether such a copy is blocked, and the double sentence when the direct is also a jump of more than 1 000 NM, await the ergonomist's words. F288 changed (the line before the copy, outside the fold), red before.
- **30 Nov 2026 — a route copied is checked** (SOG-0736 (3), the ergonomist's words, train 24; AeroDB's fact of 29 Nov: « Contrôler » only ran on its tap, so a pasted route copied for Eurocontrol was never judged). `module.js` fplCopy: the copy first, in the gesture (Safari on iPhone refuses the clipboard after a wait), then the check of THIS route at once (copyCheck → routeAsk('check'), drawn under the route as by « Contrôler »), and a notification of its result: « Route copiée. Le contrôle y trouve {n} erreur(s) : voir sous la route. » ({n}: the deviations listed under the route), « Route copiée, contrôle sans erreur. », or « Route copiée sans contrôle : {cause}. » ({cause}: the sentence the screen already says — launcher absent, station busy, departure or arrival missing, level out of bounds, the engine's refusal). A route already checked and unchanged (by « Contrôler », or taken from the computation: judged by the engine, its known rules broken, routeViolations) is not checked again: its result replaces « Plan de vol copié » in the copy's notification (ONE notification, SOG-0422 a). A text only SHOWN (the clipboard refused): the check runs, its result under the route, no « Route copiée » notification (nothing was copied). Nothing blocks. routeAsk now returns { n } or { cause }. The words and their sentence in `copy_said.js` (module.js at the I65 ceiling); French only (SOG-0680). Case F364 (390, a fake launcher, an invented check), red before.
- **30 Nov 2026 — module.js under I65 again: the duration of a route computation in `route_timing.js`** (train 24, the relay: the four lots stacked made 11 145 lines for a ceiling of 11 142; the ceiling does not go up). No change of behaviour: the texts rTime* (four languages), SLOW_MS, timingOf, the choice of the largest part (slowPart) and the line of « Copier le diagnostic » (diagText) leave module.js, which keeps the device document, the line and the copy (11 145 → 11 111). The case of the line reads its texts from route_timing.js. meta.js files (I26).
- **30 Nov 2026 — the copy's check: « écart », and an incomplete check never says « aucun écart »** (SOG-0736 (3), the ergonomist's reading of the diff of 678968baf). The check returned { n } without « incomplete »: an incomplete check without deviation said « Route copiée, contrôle sans erreur. » above « contrôle incomplet » (against SOG-0081), and the same for a taken route whose check was incomplete. The words (copy_said.js), replacing the earlier ones: « Route copiée. Le contrôle y trouve {n} écart(s) : voir sous la route. », « Route copiée. Contrôle : aucun écart détecté. » (complete only), « Route copiée. Contrôle incomplet faute de données : à vérifier sous la route. »; « sans contrôle » unchanged. The count is the fault lines of THIS route for both paths (module.js faultsOf, the expression of « Contrôler »): « Contrôler » keeps it with « incomplete » (S.rcheck), a route taken from the computation writes it in the flight (route.checkN, route.incomplete: data/, bounded by copy_said.js keptOf; an older flight without checkN: its known rules broken, as before). Case F366 (390), red before; F364 to the new words.
- **30 Nov 2026 — a zone read at an old cycle: « Voies et points périmés » at the head of « Ce que le contrôle ne couvre pas »** (SOG-0735 (2), the ergonomist's words, train 24, and his answer (A): « au même endroit que » the line « Sens des voies »). `stale_line.js` staleLine(plans, h): from the engine's stale_cycle reasons of the routes SHOWN (the list, or the route checked; its fact: zone and cycle actually read), each zone once at its oldest cycle, in the order of the route; the sentence is Données' (`../data/zone_stale.js`, BUGS' file: « Voies et points périmés : {État} (cycle du {date}), … ; aucune source plus récente. », the same words, singular there); the State named by the table of SOG-0556 through the first ICAO prefix of the published zone that the table holds, else the zone's published name, else the country of its code; the date in the short date of the screen. `route_limits.js` puts it FIRST in the fold (`[data-gapstale]`, a warning), « Sens des voies » whole below it (not (C): the line above already warns of the age). The engine's reason is then not said in « Non vérifiable » (dropSaid, before mergeStale): never both; the Belgian deposit line (SOG-0541) and a reason without a readable cycle stay in their group; the verdict's count is unchanged. The tables of the page (EAD_STATES and the published zones) are read once by stale_line.js tables() — nine lines out of module.js (11 115 → 11 106, I65). route_reasons.js exports isStaleCycle (mergeStale uses it), zoneName, isDay, dayOf. Case F365 (pure, and the screen with a fake launcher, captures 390 and 1280), red before.
- **30 Nov 2026 — the stale line: Données' date, and the title of the closed fold says it** (SOG-0735 (2), train 24). The date of the cycle is written by `../data/zone_stale.js` dayText (BUGS: day before month in every language, en-GB — route_reasons dayOf wrote « 10/01/2026 » in English for 1 October, the US order; dayOf keeps its other sentences, SOG-0541). The ergonomist's choice (c): the fold « Ce que le contrôle ne couvre pas » stays CLOSED (17 States without a source would open it on almost every route, and a fold opening after « Contrôler » makes the page jump under the finger); its title says « Ce que le contrôle ne couvre pas · données périmées » only when it holds the line, in the warning colour fold already takes (sumCls f-warn), like « {n} écarts · contrôle incomplet ». `route_limits.js` TX.staleTitle, four languages (one language per title). F365 (the English date, the title, a capture at 390) and F306 (the English date, the title in four languages), red before.
- **30 Nov 2026 — the direction of the airways says the States whose direction comes from X-Plane** (SOG-0748 lot 2, with AeroDB's lot 1 in train 24: without it a State in fallback was said in no sentence, the warning included). AeroDB's fact (f7bb6bd9f): gaps { code: 'direction', known, fallback, unknown }, ICAO prefixes, sorted and disjoint, the worst state of the zones of a State. `route_engine.js` normalize keeps `fallback` (bounded as the others); `route_limits.js` gapHtml: with a fallback, the ergonomist's sentence by parts — « Sens des voies vérifié : {k}. Repris d’X-Plane : {x}. Inconnu : {u} ; une voie peut y être prise à contresens. », each part only when its list is not empty, never « vérifié » for an X-Plane direction; French only (SOG-0680), the whole sentence and its State names in French (one language per sentence); without fallback, the four-language sentences as before (« … vérifié sur toute la route. » when all is known). Case F367 (pure and the screen at 390), red before; F329 unchanged.
- **30 Nov 2026 — the calculation of the quote in `quote_calc.js`** (SOG-0750 (a), :recycle:, no change of behaviour). compute() keeps gathering its inputs from the screen (sheet, source, performance model, qIn, the signature of SOG-0435); quoteCalc(a, memo) does the rest from its arguments only — the memory of SOG-0435 as it was (same signature, same object returned), the quote with its alternate (altn, the caller's altnAdd), the series of levels (decision, the wind at each level by windAt, the caller's aloftMeanAt) and the climb guide. No new memory. module.js 11 106 → 11 089; the import lines of copy_said.js and route_timing.js put back on one line each (cddb2f018 had split « import * » from « as RTM », valid but unreadable). meta.js files (I26).
- **30 Nov 2026 — the opening of Fuel draws the quote twice, not five times** (SOG-0750 (b), the ergonomist's definitive rule; the profile of SOG-0727 and Features' measure: on an unchanged flight, five refreshes at the opening, each a new signature — the alternate read, the wind leg by leg, the winds aloft arriving one after the other — about 195 quotes and five long tasks of 55 to 115 ms). `open_batch.js` createBatch: the FIRST refresh waits for the first paint (the next frame then a task, 100 ms at most) and computes with what is on the device; during the opening the following refreshes are held: ONE refresh when the expected late inputs have arrived or failed — 'altn' (the alternate's coordinates, altnGeoOf), 'wx' (the end of a read of the weather of the aerodromes, winds aloft included: wxFetch) — at most at 2.5 s; a failure is an arrival; « nothing to read » is no arrival (a read came after it, measured), the deadline covers it; nothing expected (offline, no alternate): nothing held after the first quote. A trusted gesture in the plan (input, change, key, click) ends the wait at once. After the opening, an input that arrives refreshes as before. No new memory (S.computeMemo, SOG-0435, quote_calc.js); no new word. The place of the result is reserved while it is empty (`.fu-result:empty` and its loading line, 6.9em: its height at 390). Measured second cause: the ResizeObserver of the module redrew everything when only its HEIGHT changed (its content grown, 734 → 901 px at 1.8 s); the drawings follow the width only (svgSize): now only a change of WIDTH redraws. Measured on the case's flight at 390 (port 8804): 2 calculations, 2 drawings, 2 long tasks (78 and 70 ms) instead of 5 (55 to 115 ms); the same figures. What remains above 50 ms: each of the two is one quote with its series of levels (about 33 quotes) and the drawing of the whole step — the sweep of the levels is out of this lot. Cases F368 (pure) and F369 (390), red before.
- **30 Nov 2026 — the proof that a change of height redraws nothing** (SOG-0750, the ergonomist's added commit for train 25: on a phone the height changes at each scroll, when the Safari bar folds). Read before writing: no drawing of Fuel depends on the height (svgSize takes the width; the only heights are CSS — the mission pane, --f-vh and 70vh), so no element needed its own redraw. Measured on port 8804: at 390 the window 844 → 1000 → 640 does not change the size of the module (its content sets it), nothing redrawn, the result bar whole; at 1280 (900 → 1100 → 700) nothing redrawn, the Map pane follows the height (its bottom 13 px above the window's), the result bar whole. Case F370 (390 and 1280, captures), and at 390 a fold opened — the module taller, its width unchanged — redraws nothing (red before: the ResizeObserver redrew the whole step).
- **30 Nov 2026 — the opening on the train: four reds of SOG-0750 (b) mended** (Essais on b6be547d7, bisected to 00697453e). Measured on a static server (no launcher: the weather fails at once): (1) F369, four drawings instead of two — the batch closed on the weather's failure, then the FIRST observation of the ResizeObserver (the width already drawn) and the first reading of the route (resolveRoute, 500 ms) each drew again. The first reading of the route is a late input (`route`, expected when the route has a text or a departure and is not manual); `done(kind)` answers true while the opening lasts — the input is handed to the batch, its caller does not refresh itself (the alternate the same); `widthGate(el)` (open_batch.js) starts from the width at the mounting, so the first observation redraws nothing. (2) F215, the list of routes kept on the device drawn with the body BEFORE the first quote (now after the first paint) had no figures (fastest, most economical, time, fuel): the batch's run draws the list again. (3) F241, a route through the NAT tracks of an older message stayed after « Calculer »: natDrop ran only with the NAT line, redrawn by a refresh that after an answer came from the ResizeObserver (the list grows, the HEIGHT changes) — an accident that (b) rightly stopped; natDrop now runs in routeAltsDraw, for every answer drawn (compute, more, restored), and says when it removed. (4) F281, an expectation out of date: the bench's flight carries a profile (1 800 ft/min both ways) that the case read before the first quote wrote its own; the sheet is read (710 / 1 000 ft/min, the request's figures): the case waits for the profile written by the quote. module.js stays at 11 100 lines (I65).
- **30 Nov 2026 — the name of a zone of the base never comes from Intl** (SOG-0556 follow-up, the relay for train 25 after F365). `zoneName(z, lang, zones)` (route_reasons.js) takes one of the zone's four names [fr, en, de, es] from aerodb's list of the zones of the base (`zones()`, AERODB_ZONES: the names Données says), else the code in capitals; Intl is gone. Measured on frame/aerodb/zones.js: 218 zones, all with four names; for 85 zone-language pairs Intl's name is not the base's (« Congo-Kinshasa » for « République démocratique du Congo », « Myanmar (Birmanie) » for « Birmanie »…), and Intl names the pseudo-region « XB » « Pseudo-Bidi ». stale_line.js nameOf: EAD_STATES by the zone's prefix, else zoneName; compose gets `zones` beside `states` (verdictsHtml). The tables are read when a route request leaves (routeAsk: pageTables()), so the answer, seconds later, says the names and not the codes. F343 gives compose an invented list (its expectations unchanged); case F371, red before.
- **30 Nov 2026 — the tables arriving DURING a computation draw nothing** (train 25, F238 red on d669cb6c4). Since the tables are read when a route request leaves, their arrival (seconds later) called routeAltsDraw while the engine was still working: the list kept on the device was drawn again over « Calcul en cours… », so the old proof line stood for the new answer. pageTables' callback now waits for the answer (`!s.routeBusy`), as procHave does since SOG-0638; the answer redraws the list with the names.
- **30 Nov 2026 — a mount of Fuel without a gesture writes nothing** (SOG-0758, BUGS while diagnosing SOG-0756: 24 writes « by fuel » for 24 round trips). Measured on a static server (SOG-0757: no launcher, no simulator), an invented flight: on a flight UNDER WAY, each mount wrote `progress` alone — its `at`, and the fuel remaining (±1 to 5 kg) and distance remaining computed from the mount's provisional quote; nothing else, no key order, no quote. Cause: « at most once a minute » was kept in the page's state (S.progressWritten), new at each mount. The minute is now also read in the record (progress.at, an instant in the past only: an untrusted entry can never hold the writes back). Measured, three round trips in 18 s: 3 writes before, 0 after. On a planned flight (not started) the round trips write nothing, except once what the network brought late (the winds of the points, the quote): new data, written once. Left as it was: the first progress of a mount comes from the first quote, before the late inputs of SOG-0750 — the next one, a minute later, from the grouped quote. Case F372 (red before).
- **30 Nov 2026 — the approach takes its transition from the last known point** (SOG-0751, the user's report « la choisir par défaut, non ? »; rule SOG-0569). When the pilot (or a proposal, through the same `choose`) chooses an approach, `app_trans.js` takes the ONE transition whose first point is the last known point of the arrival: the last point of the STAR chosen (never its threshold nor its missed approach), else the last point of the route before the aerodrome. Two transitions that start there, or none: nothing is taken. The choice of the approach already removed its transition (unchanged); a transition the pilot or the Map proposal chooses afterwards replaces it; a STAR chosen later never touches it; nothing is written without a gesture (SOG-0758). No new word. Case F373 on an invented aerodrome (red before).
- **30 Nov 2026 — « Déposer sur IVAO ↗ »** (SOG-0752 lot 1; the user: « envoyer le FPL sur IVAO … en un clic, préenregistré » ; the ergonomist's decision of 30 Nov). A LINK to IVAO's official filing page (fpl.ivao.aero/flight-plans/create?flightPlan=<JSON in base64>), opened by the pilot's gesture in a new tab (noopener, noreferrer); the pilot signs in and validates there; no request of the suite to that host, no token, no secret (`fpl_ivao.js` only composes an address). One fabric: fpl.js `message()` now returns `fields`, the boxes its text is assembled from (the text unchanged, compared on 13 invented plans), and the link reads the same boxes. The JSON has the fields of IVAO's CreateFlightPlanDto (its public OpenAPI, api.ivao.aero/docs/fpl-json, read on 30 Nov under Q-0152): flightRules I, flightType G, aircraftId (ZZZZ for a type outside the ICAO list), wake, equipments and transponder as codes, departureId (ZZZZ for a heliport), departureTime in seconds after 0000 UTC, cruisingSpeed N in kt, altitude F in hundreds of feet (the level of item 15 — our reading of the schema, which does not say the unit; Sécurisation checks it), route (item 15 without its leading speed-level group), arrivalId, eet in seconds, alternativeId, remarks = item 18. The NEUTRAL identifier and registration of the copy (CHECK01) are never sent: no callsign, no REG/. UTF-8 then base64 then escaped; an address longer than 8 000 signs is not made (never a route cut short): the button greyed. Shown only with an IVAO identifier in the profile (identity.ivao). The tab opens in the gesture, then the check runs as for the copy (SOG-0736 (3)), its four sentences « Plan de vol ouvert sur IVAO … » (copy_said.js takes the rows). Offline: greyed, « Hors connexion : la page d’IVAO ne peut pas s’ouvrir. » beside it (window online / offline events redraw it). I65: the form-rule words (fplErr, 28 lines) moved to fpl.js TX.err; module.js 10 lines shorter. Case F374 (red before), captures 390 and 1280.
- **1 Dec 2026 — « Copier et ouvrir VATSIM ↗ »** (SOG-0752 lot 2; the ergonomist's decision of 30 Nov; the user's word on Q-0156: « c'est bien la bonne page »). VATSIM has no official prefill: the plan is COPIED (the very text of « Copier pour Eurocontrol », fpl.js `message()`), then VATSIM's filing page opens at a FIXED address (my.vatsim.net/pilots/flightplan, no field of the plan, no parameter without the written opinion of Sécurisation and the ergonomist's word) in a new tab (noopener, noreferrer); the pilot types the plan there. No request of the suite to that host, no token (`fpl_vatsim.js` only opens a tab). Order in the gesture: the copy is STARTED (copyText, the clipboard written before any wait) and the tab opens right after it, before awaiting the copy — a tab opened after a wait is blocked on a phone, and the clipboard is asked while the page still has the focus. Shown only with a VATSIM identifier in Mon profil (ctx.identity.vatsim); offline greyed with its reason, nothing copied nor opened. The check is said with VATSIM's words (« Plan de vol copié, page de VATSIM ouverte … »); a text only SHOWN (no clipboard) keeps the copy's sentence (never « copié »). The two networks are drawn by one helper (`netRow`, IVAO then VATSIM); module.js goes down 4 lines (I65). French only (debt SOG-0680). Case F378 (red before: no button).
- **1 Dec 2026 — a verdict kept with a route is a DATED fact** (SOG-0771; the ergonomist's rule after SOG-0770, which decides RAD rules until then « À interpréter »: an old route said « aucun écart » beside a new one said forbidden). A route taken from the computation now keeps `checked` = { on: the day of its computation (UTC; the day of the device's cache when the answer came from it), rad: the edition of the RAD rules (`rad.start`, « Valid From »), reading: the reading of the rules by the engine (`rad.reading`, AeroDB's integer RULES_READING) }, closed values, nothing of the device. No existing number changed with the engine (meta.js has no version; results_cache.code_stamp() hashes file dates, so it is per device; suite_version() changes at any commit): the relay fixed `rad.reading`. Three states (copy_said.js keptState): (1) a check of the session — « Contrôler » on this text, or the route taken from an answer of THIS session — said in the present as before; (2) same `rad.start` and `rad.reading` as an answer of the session, OR the rules in force not learnt yet in the session (nothing is checked in silence at the opening; the ergonomist's choice A: « à refaire » would assert a need nobody knows, and would remove the only verdict there is on a phone or a device without the workbooks): « Contrôle du {date}, règles en vigueur à partir du {rad.start} : aucun écart détecté. » (its count, or « non vérifiable »), the rules of the check named — rules LATER than the check are right, no guard (the engine reads the rules in force at the date of the flight, a flight planned before the next cycle) and « à partir du » says alone they are the rules to come —, no « Contrôler »; (3) the verdict is NOT said again: a computation or a check of the session learnt other rules or another reading (« Contrôle du {date} à refaire : les règles ou leur lecture ont changé depuis. »), or a route without the three values, every route of today, from the delivery (« Contrôle à refaire : il date d’une version précédente. »), with « Contrôler » beside when the launcher is there. « Copier pour Eurocontrol » says what the screen says: state 2 « Route copiée. Contrôle du …, règles en vigueur à partir du … », state 3 (the ergonomist's ruling: a button does what its name says; the clipboard may be refused after a wait of several seconds, on a phone first; one text for one route on every device) the copy copies AT ONCE and runs NO check: « Route copiée. Le contrôle de la suite est à refaire (dernier : {date}). » (without the parenthesis when the day was not kept; copy_said.js copyOut), never the old verdict; the copied text stays the ICAO message alone (the ergonomist's A: no verdict ever goes into it, so « sans verdict » and « copiez de nouveau » would be false — the same text again after a check); « Contrôler » stays under the line (only where it is possible: a launcher that computes, and not an answer of the session without RAD workbook, canCheck), the notification does not repeat it. The known rules a taken route breaks (« La route enfreint … » above the copy) are said in the present only in state 1. A check of the session rewrites the verdict kept with a taken route (checkN, incomplete, violations, checked). The route itself is never marked false. `radOf` keeps `start` (a real date) and `reading` (an integer); a reading of the rules in force at the mounting (the ergonomist's C) comes later, asked to AeroDB with Sécurisation; the words in four languages (copy_said.js KEPT); routeViolations moved to copy_said.js violationsOf, module.js stays at its count (I65). Case F379 (red before: no state).
- **30 Nov 2026 — a direct limit in a space that excludes others** (AeroDB « composition », 2cf63220d; the relay for train 25: without it the screen said « limite 0 NM dans LFFFACC » for the WHOLE FIR, false). space_dct_limit now gives `space` (X alone), `except` (the Ys), `rule` (the RAD id), from_point, to_point, nm, limit_nm, inside_nm; route_reasons.js composes {space} as « X hors Y1 et Y2 (règle) » (spaceWords; « hors », « et » in French only, debt SOG-0680); without except nor rule (the two spaces of London) the sentence is unchanged (F297). The values come bounded by route_engine.js valuesOf (twelve strings of 24 signs at most). Case F376 (red before).
- **30 Nov 2026 — the current altitude on « Consignes de montée »** (SOG-0761; the user: « si on retourne dans fuel, on ne connait pas notre altitude. ajouter un point sur l'altitude en cours pour ajuster le badin » ; the form fixed by the ergonomist). The fact first: a fix of ctx.live.watch is { lat, lon, altFt, aglFt, onGround, headingDeg, trackDeg, gsKt, source, at } — no IAS, no vertical speed (so no « actuelle »); the frame exposes no MEASURED phase (the Map reads progress.phase, from the planned timetable). The chart moved to `climb_chart.js` (I65), with an empty group `<g data-climbnow>`: the point is placed by the ALTITUDE of the fix on the curve (interpolated between two rows of the table, with the IAS to fly), a thin dotted line at that altitude across the chart, the label « FL085 · consigne 155 kt » (flTxt: feet under the transition altitude), placed at the first spot that covers neither an IAS label nor the curve (left of the point above the line, the right end below, …). The hue of the aircraft of the Map (maps/render.js palette actual, #c62828, day and night), a halo of the card's colour. Only the group is redrawn, at each fix (ctx.live.watch) and with the chart; a fix that moves nothing redraws nothing; no write of the flight. Shown only for a started flight, in flight (onGround not true), under the cruise level minus 300 ft and not in a planned descent — the reading B proposed to the relay (waiting for its answer: a late flight still climbs when the timetable says cruise); above the top of the table, nothing. No position: nothing. Measured on a static server with a fake launcher (routes) and fake fixes: FL085, FL095, 1 500 ft followed, nothing in cruise nor on the ground, the chart the same element from one fix to the next; a Playwright note: with the sync API, routes are served only during a Playwright call (time.sleep starves them; c.wait does not). Case F375 (red before), captures 390 and 1280.
- **30 Nov 2026 — SOG-0761: the altitude decides** (the ergonomist confirms the reading (B)): the measured altitude decides; the timetable only rules the descent out; the label says the target alone. Case F377 keeps the reason of the choice: a flight late on its timetable (progress.phase « cruise ») still under its cruise level shows the point.
- **30 Nov 2026 — one language per screen for the two new rows** (the relay, reading the capture of SOG-0761 in English: « Climb instructions » above « consigne »; the rule of the title of SOG-0735 (2)). The climb label (climb_chart.js TX.now: consigne, target, Vorgabe, consigna) and the space exclusion (route_reasons.js spaceExcept / spaceAnd: hors / et, except / and, außer / und, salvo / y) are written in the four languages, as the sentences that carry them; no SOG-0680 debt for them. F376 checks them in English.

- **27 Nov 2026 — a route computed on stale data says so** (SOG-0695; AeroDB's fact: the engine never refuses a stale base, it computes and answers « unverifiable » with `stale_cycle`). `route_reasons.js` ROWS.stale_cycle / stale_cycle0 now read the ergonomist's sentence « Données de {État} périmées (cycle {cycle}) : route calculée sur ces données. », the airways concerned after it (« Voies concernées : {routes}. ») when the reason lists them; the Belgian sentence with the day of the deposit (SOG-0541) is unchanged. French only (SOG-0680: route_reasons.js stale_cycle, stale_cycle0). Not done: the elision and the article of a State's name (« de Allemagne », « de Royaume-Uni ») — the template is the ergonomist's, said to the relay. Case F343, red before; F306 follows.
- **27 Nov 2026 — a route computed on stale data says so** (SOG-0695; AeroDB's fact: the engine never refuses a stale base, it computes and answers « unverifiable » with `stale_cycle`). `route_reasons.js` ROWS.stale_cycle / stale_cycle0 read the ergonomist's sentence, the State FIRST, without an article (the turn of « Suisse : sens de N850 inconnu. », his answer to the elision of « Données de {État} »): « {État} : données périmées (cycle {cycle}). Route calculée sur ces données. », the airways concerned after it (« Voies concernées : {routes}. ») when the reason lists them. Several States on ONE line: `mergeStale` (route_reasons.js) joins the stale_cycle reasons of a route into one (values.zones, the airways joined), used by the list of reasons and by the count of its title (module.js verdictsHtml, unverifTitle): « Allemagne (cycle …), Portugal (cycle …) : données périmées. Route calculée sur ces données. ». The Belgian sentence with the day of the deposit (SOG-0541) stays its own line. French only (SOG-0680: route_reasons.js stale_cycle, stale_cycle0, staleMany, staleMany0, staleOne). Case F343, red before; F306 follows.
- **27 Nov 2026 — a route computed on stale data says so** (SOG-0695; AeroDB's fact: the engine never refuses a stale base, it computes and answers « unverifiable » with `stale_cycle`). `route_reasons.js` ROWS.stale_cycle / stale_cycle0 read the ergonomist's sentence, the State FIRST, without an article (the turn of « Suisse : sens de N850 inconnu. », his answer to the elision of « Données de {État} »): « {État} : données périmées (cycle {cycle}). Route calculée sur ces données. », the airways concerned after it (« Voies concernées : {routes}. ») when the reason lists them. Several States on ONE line: `mergeStale` (route_reasons.js) joins the stale_cycle reasons of a route into one (values.zones, the airways joined), used by the list of reasons and by the count of its title (module.js verdictsHtml, unverifTitle): « Allemagne (cycle …), Portugal (cycle …) : données périmées. Route calculée sur ces données. ». The cycle is said by its AIRAC number, as the Data screen says it (« cycle 2610 »; the relay, 27 Nov: never two ways of saying a cycle in the suite) — `airacNo`, the rule of frame/lib/fms.js airacOf copied so that the file keeps no import; without a number, a real day « du 01/10/2026 »; neither (a cycle that cannot be read): the text of the engine, never a wrong date (`dayOf` itself turns « 2026-13-45 » into the 14th of February). The Belgian sentence with the day of the deposit (SOG-0541) stays its own line. French only (SOG-0680: route_reasons.js stale_cycle, stale_cycle0, staleMany, staleMany0, staleOne, staleNo, staleDay). Case F343, red before; F306 follows.
- **27 Nov 2026 — a computation refused at the door says its cause** (SOG-0688; AeroDB's fact: the engine never loses its result — the only path to « Le calcul a échoué sans donner de résultat » is a refusal of the arguments at the DOOR of the launcher, HTTP 400 « invalid arguments », no job; a Concorde at its reference level, about 1 150 kt, went out that way, the bounds of perfFields and of the engine differing — BUGS aligns the engine, tools/). `route_engine.js` run (and the levels of « Auto ») now classify a 400 as « invalid » and keep `status` and the launcher's text as `launcherSaid` for the diagnosis, never shown (English; kept apart from `message`, which the line would show). `route_refused.js` rWhy.invalid: « Le calcul de route a refusé la demande : une valeur du vol ou de la fiche de l’appareil sort de ses bornes. », no « Réessayer » (the same request would be refused again) — the ergonomist's sentence, 27 Nov, which says where to look (no existing sentence said it: levelAutoCause.invalid « demande refusée » is a fragment of « route non vérifiée (…) »); French only (SOG-0680). Case F347 (a fake launcher answering 400), red before.
- **27 Nov 2026 — a route computed on stale data says so** (SOG-0695; AeroDB's fact: the engine never refuses a stale base, it computes and answers « unverifiable » with `stale_cycle`). `route_reasons.js` ROWS.stale_cycle / stale_cycle0 read the ergonomist's sentence, the State FIRST, without an article (the turn of « Suisse : sens de N850 inconnu. », his answer to the elision of « Données de {État} »): « {État} : données périmées (cycle {cycle}). Route calculée sur ces données. », the airways concerned after it (« Voies concernées : {routes}. ») when the reason lists them. Several States on ONE line: `mergeStale` (route_reasons.js) joins the stale_cycle reasons of a route into one (values.zones, the airways joined), used by the list of reasons and by the count of its title (module.js verdictsHtml, unverifTitle): « Allemagne (cycle …), Portugal (cycle …) : données périmées. Route calculée sur ces données. ». The cycle is said by its AIRAC number, as the Data screen says it (« cycle 2610 »; the relay, 27 Nov: never two ways of saying a cycle in the suite) — `airacNo` imports frame/lib/fms.js airacOf, the one rule of the suite (never a copy: a copy diverges one day); without a number, a real day « du 01/10/2026 »; neither (a cycle that cannot be read): the text of the engine, never a wrong date (`dayOf` itself turns « 2026-13-45 » into the 14th of February). The Belgian sentence with the day of the deposit (SOG-0541) stays its own line. French only (SOG-0680: route_reasons.js stale_cycle, stale_cycle0, staleMany, staleMany0, staleOne, staleNo, staleDay). Case F343, red before; F306 follows.

- **27 Nov 2026 — a flight without a date leaves now, for the weather too** (SOG-0690, the user: « Le « ? » dans le texte est systématique, toujours aucune météo chargée à la demande. pourtant le geste est proposé, la suite doit être faite. »; prioritised by the ergonomist before the tag). The fact: a flight without `planned_at` is « leaving now » (`whenField`: the Date field shows the present time), yet the weather had no hour for it — `wxFetch` asked a TAF only with a date (`tafIds` empty), the alternate chosen and every terrain proposed were judged « without a date » (`weatherOf` → `wxNoTime`, « ? »), so the gesture offered, « Lire la météo des terrains », read the METARs only and the « ? » stayed. Seen on the user's device: a flight without `planned_at`, METARs kept, no TAF ever. Now `depMs()` (the date of the flight, else now) gives the hour of the departure to both judgments, and `wxFetch` asks the TAFs of the terrains with a METAR, the departure, the arrival and the alternate whatever the date. This replaces, for a flight without a date, the « wx-notime » of SOG-0559 / SOG-0544 (the sentences « Sans date de vol … » stay for a duration unknown: no quote). The « ! » of a line said in words (b of the same fiche: the ergonomist's sentence) comes in its own lot. Case F342 (a flight without a date: the alternate's VFR TAF read and judged, the terrains proposed judged, nothing « without a date »), red before; F303 and F313 follow.

- **27 Nov 2026 — a text rebuilt from the points keeps the words they do not know** (SOG-0661; SIG-0b5eeccc1f, the user's report, by its form: a departure, a name, two points in coordinates with DCT, a name not placed, the arrival: the text rebuilt lost the second point and the name). The cause: `RT.textFromPoints` (frame/lib/route_text.js, the one writer of the text for Fuel's list of points and the Map) took every name and every coordinates of the old text as a point, and dropped those the points it was given did not hold. Two cases dropped words the pilot never removed: a name the base does not place (unknown on the pilot's base, it is not among the points), and points of BEFORE the reading — the field is written at once, the reading 500 ms later, so a level set in the list of points (`ptalt`, which rewrites the text at each key) or an edit on the Map in between rebuilt the text from the old points, and the coordinates just typed went (the form of the report, exactly). Now, given the points of before the gesture (`previousPoints`), a word of the old text that neither the points nor the points of before hold stays written where it was: coordinates as a point (they place themselves: with their « DCT » and a level), a name as a word; only a point the pilot removed (in the points of before, no longer in the points) goes. Fuel passes the points of before (`routeEdited(redraw, was)`: `pointAction` takes them before the gesture; a level keeps them); the Map passed them already (modules/maps/edit.js, mission_view.js), so its rebuilt text follows without a change there. Not done: the « DCT » between coordinates and an unplaced name is not written back (the reader drops DCT words; the name stays a word). Case F337 (the writer on invented points; on the screen, the route typed then a level set at once), red before.

- **27 Nov 2026 — a busy station: the frame's sentence, the request waits and starts alone** (SOG-0658, the ergonomist, from BUGS' fact: the launcher's 409 says the operation that runs, `running`, and Fuel threw it away, saying « Le poste termine une autre opération … réessayez dans un instant. » with « Réessayer »). The route computation (« Calculer A → B », « Contrôler ») and the reading of the NAT tracks (« Lire les routes NAT du jour », « Relire ») go through the frame's `ctx.launcher.busy` (frame/lib/busy.js, case A404): `route_engine.js` run keeps `running` on a busy refusal and normalize passes it on (bounded by launcher.js runningOf, read by busy.text, never written as it is); aerodb.natEnsure already gives it. `route_refused.js` (the line of a refused computation, moved out of routeAskRun first, :recycle:, SOG-0678) `waitFree(launcher, refusal, label, again)`: `busy.later(label, again)` puts THE pending request of the screen (« En attente : {label} » with « Annuler »; one per screen, the frame's rule: a new one replaces it) and `busy.text(refusal)` gives the sentence « Le poste est occupé : {opération}, depuis {heure}. Votre demande partira dès qu'il aura fini. », said in the place of the old one (the refusal line of the route, the NAT line), never with « Réessayer ». Started again by the frame when the station is free, the gesture runs as if tapped; refused again, it waits again. The labels: « Calcul de la route », « Contrôle de la route », « Relecture des routes NAT » (French only, SOG-0680: route_refused.js waitCompute, waitCheck, waitNat). Without the frame's client the old sentence stays. « Auto » (route/levels) is not in this lot. Case F336 (a computation and a NAT reading refused, then free), red before; F200 follows (the sentence, no « Réessayer », the check starts alone).

- **26 Nov 2026 — « Auto » never under the terrain of the route** (SOG-0653, the ergonomist's correction (a); the user: « le niveau de vol auto passe sans aucun complexes à A 6000 ft, au milieu des Alpes »). levelAuto bounded its candidates by FL030, the highest constraint of a chosen procedure and the ceiling: the terrain never entered. `auto_limits.js` (the bounds moved out of module.js first, :recycle:, SOG-0678) adds the floor of the terrain: the highest MORA (aerodb.mora, the one-degree grid the profile already shows) of the cells the route crosses point to point, sampled every 0.2° (no cell skipped at a corner), each cell asked once, 400 at most; the candidates are whole levels at least equal to it, so the floor is raised to a level of the parity by them. The floor is read once per route (its points), asynchronously: until it is read, « Auto » chooses as before, then chooses again when it arrives (the engine's judgement has a key per candidate list: it is asked again). A cell without a known MORA counts as unknown, never as 0. The SAME floor for every leg, VFR or IFR: the ergonomist's (a) is « jamais sous le relief », whatever the rule of the leg; what « Auto » becomes for a VFR leg (VFR levels, no airway) is SOG-0679's next step. A floor above the ceiling leaves no candidate: the level is not changed and it is said under the Level field, « Relief de la route (MORA {m} ft) au-dessus du plafond (FL{c}) : aucun niveau proposé. » (French only, SOG-0680: auto_limits.js overCeil). Case F333, red before.
- **26 Nov 2026 — departures read in part, said where the route is asked for** (SOG-0613, the ergonomist, by the relay). The sentence is the ergonomist's: « Départs de {terrain} lus en partie : aucun ne rejoint une route. La route part en direct, au-delà de la limite. » — « la limite » is the word already on screen for this verdict (`lim0Dep`, `limitTail`), no second one. Same place and same form as SOG-0638: the `[data-rnoproc]` box under « Calculer », one `<p class="f-warn fu-noproc">` per aerodrome, the reading button of the State when it has a reader, the sentence alone when it has none (`noProcPaint`). Shown when, together: the aerodrome is the DEPARTURE of the flight; `aerodb.procedures` lists SIDs and EVERY non-doubtful SID carries `partial` (the object of aerodb: what is read, what is not — `proc_partial.haveOf().part`); an itinerary of the list shown (or of the list kept after a take, `S.rkeep`) carries `connector_limit` for the departure of that aerodrome (`proc_partial.farDep`). A reading that brings a complete SID removes the line and says the route stale (« Recalculer », SOG-0572); a reading that leaves the SIDs partial changes nothing. Option (b) NOT taken (the ergonomist: a route with a visible defect beats a plausible one built on a guess). Fact asked for by the relay, given for the ergonomist to re-judge (nothing coded on it): YES, the last point read of a SID read in part is a published end point — its EXIT point (`partial.read` = exit, runway, levels; `partial.unread` = path); and the engine already uses it: a SID read in part is added to the search graph as an edge from the aerodrome to its exit point when that point is on the network (`procedures.py`, SOG-0374), without counting as complete, so it never replaces the connector. What the data lacks is the TRACK to the exit point, not the point; when the connector error is raised, no exit point of a SID of the aerodrome was on the route found — which is what the sentence says. The code is in `modules/fuel/proc_partial.js` (`module.js` shares `haveOf` between its two reads of the catalogue and loses 4 lines; its ceiling 11 146 → 11 142). Case F341 on an invented world (LFRS with two SID read in part, a fake launcher whose answer puts the connector of the departure beyond a limit of 0 NM): the sentence and its button in four languages, the reading that brings a complete SID, nothing without the connector rule, nothing with one complete SID.
- **3 Dec 2026 — a known rule broken is the RED of the error, the unverifiable stays AMBER** (SOG-0787, the colour; the ergonomist's choice A on Features' argument: the engine classes the deviation ERREUR, and the screen itself says « Eurocontrol refusera ce plan » — a certain refusal is not a warning; the colour says what the sentence says, and amber keeps ONE meaning on this screen: unverifiable, or to look at). In the red of the error (the frame's `f-err`, `--sog-err`, no new red; read again in the night tone): the group « Règles connues enfreintes » (its title and its lines), « … Eurocontrol refusera ce plan » under the copy (`data-fplviolations`) and the notification « Itinéraire pris — il enfreint … » (kind `err`); the folded title « N écart(s) aux règles » takes the most serious of what it holds — red with a deviation (a faulty segment, or a faulty route), amber with an incomplete check only; the line of a verdict kept with a route (SOG-0771, `copy_said.js keptPaint`) red when it says deviations, muted otherwise. « Non vérifiable » and the cruising level (semicircular rule) stay amber. No word changes. Case F381 (red before: the kept line muted, the group and the folded title amber, the lines black). The point card of the faulty leg (the sentence of the list, by the same function) is the second part of SOG-0787, after AeroDB's `reason_of`.
- **3 Dec 2026 — a text of the engine shown WITHOUT code says its language** (SOG-0788, time 1; the ergonomist: no new word, the codes and their phrases are AeroDB's time 2, after its inventory). ONE function, `route_reasons.js engineText` (and `engineMention`, the mention alone for a composed text), the rule already in place for the list of rules: outside French, « texte du moteur, en français : » before the text. It now covers, besides a reason `other`: the `limitation` and each of the `gaps` under « Ce que le contrôle ne couvre pas » (`route_limits.js`), the line of a faulty segment (« Interdiction RAD XX9999 », `faultsHtml`) and the reasons « revue » of an incomplete check. The invented data of the cases do not change: the rendering says the language. Not here: the card of the faulty point (SOG-0787, second part, which takes the sentence of the list by `compose`), and the direction line taken from X-Plane (SOG-0748), a text of Fuel kept in French by decision. The mention takes a capital when it OPENS the line (« Engine text, in French: … »: the `limitation`, a gap, a reason of the list) and stays as written after a « · » (the line of a faulty segment, the reasons « revue »); German keeps the capital of its noun (the ergonomist, 3 Dec 2026, no new word: `engineText(…, opens)`). Case F382 (four languages, red before outside French).
- **3 Dec 2026 — the card of a faulty point says the sentence of the list** (SOG-0787, second part; AeroDB 1686e1539: every `segments[].reasons[]` carries `code` and `values` in the form of `violations`). `route_engine.js segOf` keeps them, bounded like those of `violations` (`valuesOf`, `own`; `other` and {} without code); `route_reasons.js segLine` composes each reason by `compose`, the function of the list, joined by « ; »: the line of the point IS the sentence of the list, nothing before it (the ergonomist, 3 Dec 2026: a head « FROM → TO (VIA) : » made the leg read twice, put a French space before the colon and took the capital from the mention; to name a leg a sentence does not name, complete the sentence of the LIST); a reason without code is the engine's text with its mention of language, which opens the line; the `kind` is never shown (« RAD — », « altitude — » were). Before: « RAD — Interdiction RAD XX9999 » in every language. The raccord also keeps the code and the values of an error or a review (`normalize(…).issueReasons`) the day AeroDB gives them (SOG-0788, G); the screen still reads `errors` and `reviews` until then. Cases F384 (four languages, red before), F109 (the card no longer says the kind).
- **3 Dec 2026 — the four findings of the free route get their sentence** (SOG-0788, family G; the ergonomist's words of 3 Dec 2026, word for word). `fra_entry_orientation`, `fra_exit_orientation`, `fra_exit_band`, `fra_exit_role` (tools/route_engine/fra.py; values {area, point, fl, parity: ODD | EVEN, lower_fl, upper_fl}): the place first, the reference « (points FRA d'Eurocontrol) » at the end; {parity} = `levelOdd` / `levelEven`; a level on three digits. A value missing or out of its form gives the engine's text with its mention of language, never a sentence with a hole. The list of the check and the card of the faulty point say the same line (the same `compose`). `no_route_at_level` keeps the fallback until the ergonomist has the engine's text; the two bounds of SOG-0779 come with that lot. Case F385 (four languages, red before).

- **3 Dec 2026 — the computed climb limit in the four languages** (SOG-0680 debt of SOG-0674, the ergonomist's words through the relay) — `lvlCalc`, `lvlCalcD`, `rAboveCalc` of `ceiling.js` were French only: an English screen read « au-dessus de la limite de montée calculée (FL384) » on the card of a route. Now en « Above the calculated climb limit of the {type} (FL{c}). » / « …; declared ceiling: FL{d}. » / « above the calculated climb limit (FL{c}) », de « Über der berechneten Steiggrenze der {type} … angegebene Dienstgipfelhöhe … », es « Por encima del límite de ascenso calculado del {type} … techo declarado … ». Rule of SOG-0674 kept: « ceiling », « Dienstgipfelhöhe », « techo » never name the CALCULATED limit, they stay for the declared ceiling. The French does not change. Case F330 now in the four languages (red before in en, de, es: the French).

- **4 Dec 2026 — « lue en partie » says only what is true** (SOG-0817, the relay; case F398). Every record carrying `partial` wrote procPartial: « lue en partie : point de sortie et niveaux ; tracé non lu, voir la carte ». That sentence is true only of the British departures read in part (SOG-0374); on an Italian STAR, an ILS or an Irish IAC it was false.

  **The British form.** It is recognised on `partial` alone, never on the country (`isExitOnly`, procedures.js). The test is closed, as the ergonomist asked in his rework before the push:
  - `read` holds `exit` AND `level`;
  - `unread` holds `path`, and NOTHING else than the codes of `EXIT_ONLY_UNREAD`, written once beside it: `path` and `source-instructions`.

  The long sentence lists what is missing, so with any other code not read it would let it be read that the rest is read. `source-instructions` is admitted because it is read today and will not be read after SOG-0818 at AeroDB, and the long sentence already covers the instructions in prose. So the two lots do not depend on their order.

  These are the records of `tools/proc_uk_sid.py`, and the departures in the same form (Spanish departures in prose, `tools/proc_it_es.py`), for which the sentence is just as true; that is wanted. Two kinds of departure take the short sentence:
  - a British departure whose level was not read, since the long one would lie about the levels;
  - a conventional one with `radial-intercepts` or `turn-geometry` not read.

  **Every other record read in part** writes `procPartialRest`: « lue en partie, non comptée dans la distance : voir la carte » (the ergonomist's four sentences, second rework below). It is written on the SID / STAR line and now also on the approach's line. The approach line wrote only its source before (`srcLabel`), so an approach read in part said nothing there. « en partie » in the list is unchanged (`procLabel`, SID and STAR; the approaches keep the frame's `labelOf`).

  **The counts of a reading** (procFetched, procFetchedPages, procRejected, procDropped) agree with their number by the frame's mechanism (`frame/lib/plural.js` `agree`, through `ctx.t`): marks in the template, never « (s) » on screen. « 1 procédures lues sur 2 pages. 1 pages non lues » is now « 1 procédure lue sur 2 pages. 1 page non lue ».

  **Fact (the relay asked for it, nothing is decided here):** an approach read in part is neither drawn on the Map nor counted in the distance. `expandedPath` (`frame/lib/flight_path.js:263`, `ofIcao`) drops every record that carries `partial`, whatever its kind. The Map draws that path, and Carburant's « d'après la route, procédures comprises » is its length (`fpNow`), so the path goes from the route, through the STAR if one is drawn, to the aerodrome. `status: 'check'` changes nothing there.

  **Red before:** the STAR line wrote « point de sortie et niveaux », and the notification read « LIXT : 1 procédures lues sur 2 pages. 1 pages non lues ».

  **The rework** adds two departures of LFRS to F398:
  - (a) `unread` path and turn-geometry: the short sentence. It was red on the first delivery (bb9f17e98), which tested inclusion.
  - (b) `unread` path and source-instructions: the long sentence kept. It is green before and after, so it holds the order of the two lots.

  **Capture:** `F398_standard_390_fr_app_partial.png`, the STAR and the ILS of LIXT (invented) with their lines.

  **Second rework (the ergonomist, 4 Dec 2026):** the short sentence said « le reste se lit sur la carte » and kept silent on the fact above: the record is not counted in the distance. It now says « lue en partie, non comptée dans la distance : voir la carte » / « read in part, not counted in the distance: see the chart » / « teilweise gelesen, nicht in die Entfernung eingerechnet: siehe Karte » / « leída en parte, no contada en la distancia: ver la carta ». The word for the distance is the one Carburant already writes for that number (`TX.distance`, `rnone`): in German « Entfernung », not « Strecke » as first proposed. The long sentence of the British departure does not change. F398's expectations follow, written in clear.

- **4 Dec 2026 — the chosen approach says what its published chart prints** (SOG-0821, the ergonomist; cases F399, D367, D368). On the
  source line of the chosen approach, after what it already writes and joined by « · », ONE segment: « à lire sur la carte publiée :
  condition radar, conditions d’exploitation » (`chart_data.radar_condition_printed`, `chart_data.operating_conditions_printed`). For
  any approach that has a fact, read in full or in part; only `true` says it.

  **The field names** are those the relay gave for AeroDB's SOG-0818; they are not yet in `frame/aerodb/SPEC.md` (neither on v3 nor on
  B0 when this was written). A record whose `chart_data` lacks them says nothing more.

  **The Map** has the equivalent line: the arrival line of the aerodrome card (`sideText`, `modules/maps/procs.js`), which names the
  chosen approach. It gets the same notes, same words (`TX.apRadarCond`, `TX.apOpCond` of the Map, word for word).

  **Seen on the capture, words not changed:** after « lue en partie, non comptée dans la distance : voir la carte », the line reads « sur
  la carte » three times. Told to the ergonomist.

  **Red before:** neither line said anything. **Capture:** `F399_standard_390_fr_app_chart_notes.png`.

  **Rework (the ergonomist's NO on aae767250, same day).** (1) The words: in these modules « la carte » is the screen (« Choisir sur la
  carte »); the document is « la carte publiée », the Map's existing word (`adProcChartTip`, the same in en, de, es: « published chart »,
  « veröffentlichte Karte », « carta publicada »). The note becomes one segment, the head once, then the list. (2) One writer:
  `frame/lib/chart_notes.js` (`chartNote(rec, t)`, its `TX` and `FACTS`), imported by `procedures.js` and by the Map's `procs.js`, as
  `route_legend.js` is; the words and the test that were written twice (procRadarCond / procOpCond here, apRadarCond / apOpCond in the
  Map) go. (3) The Map's proof: a named capture of the arrival line with its note and « Choisir sur la carte » under it.
  Red before (on aae767250): the two lines wrote « condition radar sur la carte » and « conditions d’exploitation sur la carte » as two
  segments. Captures: `F399_standard_390_fr_app_chart_notes.png`, `D367_standard_390_fr_arrival_chart_note.png`.
- **4 Dec 2026 — a refusal of the EAD gate says its reason, and its end during a suspension** (SOG-0825, the relay; case F403). The words
  and the date are BUGS's (`frame/lib/ead_reasons.js`, read by Data and Fuel, like `chart_notes.js`): Fuel imports `reasonText` and
  `suspendedText` and copies nothing into `procedures_texts.js`; the reasons Fuel already said (`no-credentials`, `too-soon`, `no-tables`,
  `released`, …) stay where they are. The form is the one of `procReasons.other` (« Lecture de {icao} refusée ({r}). »): `{r}` is the
  reason in words instead of the code; during a suspension the dated sentence follows in `{c}` (after the counts, when there are some). A
  code the file does not know keeps the sentence of before (`reasonText` gives ''). `until` stays untrusted even bounded by aerodb.js:
  `untilParts` reads only a finite positive number, anything else gives no date. Red before (on 32a94bc17): « Lecture de LFML refusée
  (connection-refused-recently). », the raw code and no end. Capture: `F403_standard_390_fr_suspended.png`. **Take-up (the ergonomist,
  same day)**: when the dated sentence is written, it IS the reason and the parenthesis is not written — « Lecture de LFML refusée. Accès
  EAD suspendu jusqu’au 03/12/2026 à 12:30Z après un refus. » (`procReasons.refusedUntil`, the form of `other` without its parenthesis, four
  languages, no debt); a suspension without an end that can be read, the host or the credentials refused and an unknown code do not
  change. Nothing changes in `ead_reasons.js`, nothing is copied from it. Red before on 212341e3b: « Lecture de LFML refusée (accès
  suspendu après un refus). Accès EAD … ».

- **4 Dec 2026 — a SID or a STAR read in doubt is listed and chosen like the doubtful approach** (SOG-0816, the ergonomist's choice a;
  cases F400, F31, D369). One rule for the three kinds, the existing words of the approach (SOG-0232), no new word: « ⚑ à vérifier » in
  the option (never « ⚠ » after it), its reasons in the tooltip, the line « ⚑ à vérifier : <reasons> » under its list, « ⚑ » after it in
  the folded summary.
  - **Listed:** `sideModel` asks `procedures(icao, { doubt: true })` on both sides and keeps the doubtful records of the side's kinds
    (SID; STAR, approach) that have a name and are not `NONAME`. A doubtful record never makes one row with a sure one of its name.
  - **Never chosen by itself:** `admit` (an address, the Map's proposal) still refuses `PR.isDoubt`; the route text and « Auto » read the
    records without the doubtful ones (`recs`, untouched); the route engine is untouched.
  - **The flight's:** `loadProcedures` (`frame/lib/flight_path.js`) asks every chosen record with `{ doubt: true }`, the SID and the STAR
    and their transitions too: an identifier from an OFP or an earlier choice is traced, counted and marked.
  - **On the Map:** dotted like the doubtful approach (`procs.js` `layout`, one loop for sid, star, app).
  - **Not changed:** the `check` status; a doubtful SID or STAR never says that a runway is served (`servedOf`), as before; the side's
    mark asks for a STAR when only doubtful ones are listed, as it does for the approach.
  - **NONAME:** the approach never lists one today (the same filter, `sideModel`); nothing to report.
  - **FMS export (fact, nothing changed):** a doubtful record chosen is written like any other — its name in the header of the `.fms`
    1100 and the `.pln` (the simulator unrolls it from its own data), its points in the `.fms` v3; no mark, no refusal.
  Red before: F31 listed the STARs of LFVD without GHOST1 (status doubt, named); F400 found no MEN3C nor NTS3C in the lists; D369 found
  no STAR in the path (aerodb gives a doubt record only with `{ doubt: true }`). F31 follows the rule: its expectation « no doubtful one »
  becomes « the doubtful one, marked ». Captures: `F400_standard_390_fr_doubt_star.png`, `D369_standard_390_fr_doubt_star_dotted.png`.

- **4 Dec 2026 — the three sentences of a record read in part** (SOG-0822, the ergonomist; cases F401, and A425 / A426 / D370 for the path).
  The ergonomist decided that a record read in part with a positioned track is traced and counted. Fuel chooses its sentence on what the path
  did with the record — `CF.procedureUses(flight, procs)` (`frame/lib/flight_path.js`, through `host.uses`), never `rec.partial` again:
  - dropped: « lue en partie, non comptée dans la distance : voir la carte » (`procPartialRest`, unchanged), or the long sentence of the
    British departure (`procPartial`, unchanged, `isExitOnly`);
  - traced, no dashed leg: « lue en partie : le reste se lit sur la carte » (`procPartialTraced`);
  - traced with a dashed leg: « lue en partie, tronçon non lu compté en ligne droite : voir la carte » (`procPartialGap`), the four languages
    of the ergonomist.
  Before the path is known (the records not read yet), the record's own use (`CF.procedureUse`); the card is drawn again when the path is
  known (`rowsKey` holds `host.uses`). « Départs de {ad} lus en partie : aucun ne rejoint une route » (proc_partial.js) is unchanged.
  **flight_path.js** (Features writes it since 4 Dec, the frame reviews): Frame's proposal 5d7a83aa4 taken with five changes — the use of
  a traced record is `'traced'` (the word `'gap'` is kept for a leg); `procedureUses`; a record whose `partial.unread` holds `final-path` or
  `path` joins the runway dashed even when it carries the threshold, at the departure too (red without the rule: solid); a point `off_track`
  is skipped and never counts among the two positioned points; the threshold after an approach transition whose final is out of the path is
  dashed (the INA transition without a coded final: flight_path recognises it, nothing is asked of AeroDB).
  **procNoLink under a dropped approach** (the relay's question): it spoke of a link to a record the distance ignores. The ergonomist
  decided (same day): it goes silent, with no new word — it is written only when the two records it names are in the path; one dropped,
  nothing (the approach's line already says « non comptée dans la distance : voir la carte »). `noLinkText` asks `useOf` of the STAR, the
  approach transition and the approach; the Map's choice mode does the same (`gapHtml`, `procedureUses`), its note under the profile already
  followed the path. Red before: F402 wrote « Aucune liaison publiée entre ZX004 (fin de ZX2A) et ZX005 (début de l'approche). » under an
  approach read in part without a track; D371 the same under I31 in the choice mode.
  Red before: F401 wrote « lue en partie, non comptée dans la distance : voir la carte » on both lines; D370 found no approach in the path.
  Captures: `F401_standard_390_fr_partial_traced.png`, `D370_standard_390_fr_see_chart_dashed.png`.
- **4 Dec 2026 — a SID or a STAR changed redraws its side alone again** (Essais, train 54: F234 red on e73f28e09). SOG-0822 had put
  `host.uses()` (CF.procedureUses, keyed by record) in `rowsKey`: choosing another SID changed the map, `sync()` made a whole `render()`,
  and aerodb was asked again about the arrival aerodrome (procedures, coverage, chartOnly, approachSummary: SOG-0377 c broken). The uses
  leave `rowsKey` for a key of their own (`usesKey`, `usesDrawn`): changed alone, they change only the words of the lines (the source of a
  record read in part, procNoLink), and both sides are painted again from their kept models (`render(KEPT)`), nothing asked of aerodb. A
  choice, an aerodrome or the start changed still draws as before. Red before: F234 « other aerodrome » measured seven reads on LFML.
- **4 Dec 2026 — flight.missionAs written and emptied with flight.mission** (SOG-0442, the ergonomist's yes on four conditions;
  Frame's list and reader ab5a031a0, A431). The door « Préparer ce vol » writes it beside `mission`; « Nouveau vol » empties both (it
  spread the old flight: a `ferry` would have outlived its mission). Missions' `lineFor` (the line of my assignment, its kind) is not
  in the code yet: the door writes `'mission'`, the value of a flight prepared from the mission alone, and the pre-fill by kind with
  its two fixed sentences comes with Création's commit. F406 proves the fourth condition: neither the mission nor its capacity in the
  Eurocontrol copy, the IVAO link, the VATSIM copy, the three exported files or a link of the page. F405 red before (absent, then
  « ferry » kept).
- **5 Dec 2026 — the instrument line of a started flight** (SOG-0048; mock-up v2 a0cdb466d, the ergonomist's YES through the relay and
  its five conditions). Where: the head of the sticky result bar, the one place seen the whole flight. The bar's element stays
  (`.f-bar.fu-result[data-block=result]`: every case that reads the result keeps its selector); its announced content moves into a
  child `[data-res]` and the line into a sibling before it, so a fix every 5 s is never read aloud; the loss is announced by the
  frame's note (`#fNotes`, aria-live), once per episode, not by the bar. The age: the source alone under 10 s, seconds to 60 s, then
  minutes (the ergonomist). **5 kt**: under it the true track is « — » (the ergonomist's threshold: a track at a standstill is
  noise). The Badin bounded to 0–600 kt on the screen (the launcher has no ceiling). The loss threshold is the frame's (2 min),
  copied as `LOST_MS` (instruments.js) (the frame does not export it). **The short names** (condition 5): the room of a case at 390 is 76 px, not
  88 (the bar 366 px, its padding, borders and three gaps); measured at 12 px in the frame's font, « Rechtweisender Kurs » takes
  109 px and « Rumbo verdadero » 96 px; the ergonomist chose « Rw. Kurs » and « Rumbo v. », at every width, the whole name in the
  title and the aria-label — the quote writes the whole word on the same screen. **Translation debt (SOG-0680)**: whether « Kurs »
  should be « Kurs über Grund » and « rumbo » be « derrota » (a track, not a heading) — for the quote's word and the case together;
  nothing else changed in this lot. F407 red on 07e8929c2 (no line). **Its own file**: the texts, the style and the line are in
  `instruments.js` (module.js keeps the box, the subscription and the redraw): module.js is at its ceiling of lines (I65, a ceiling
  never goes up). **F369 and F370** counted the drawings of the quote on the children of the bar; they observe its announced zone
  (`[data-res]`, the bar itself on an older tree): without it F369 measured no drawing and F370 a vacuous zero.
- **5 Dec 2026 — the case of the track shows the track FLOWN** (SOG-0048; his answer in the recette: « La route suivie, à comparer
  à celle du plan (toutes les sources la donnent) »; the relay's choice 1). What each source gives: X-Plane `hpath` from 1 m/s (the
  direction of the velocity vector, true; X-Plane 11 describes its TCAS twin as « ground track in true degrees »), the GPS its
  course over ground: both kept. Little Navmap gives a magnetic heading, IVAO (`lastTrack.heading`) and VATSIM (`heading`) the
  heading the pilot's software sends (their feeds' documentation, not measured): the case showed the network's heading as a track.
  For these three, the track is deduced from the two last DISTINCT positions of the same source (a round that gives the same
  position again does not replace it: the network feed did not change), as a rhumb course (frame/lib/geo.js; over less than a few
  NM it is the great circle's). « — » under **0.2 NM** (position noise: the frame's trail uses the same threshold for a turn) and
  over **90 s** between them (the relay: a direct round of the network, every 60 s without a launcher, passes; a missed round
  does not); in the module only, the frame unchanged. **Words**: « Route suivie » / « Route suivie (vraie) »,
  « KüG » / « Kurs über Grund (rechtweisend) », « Derrota » / « Derrota verdadera », en unchanged (« track » is already over the
  ground); the whole name keeps « vraie » so it reads in the reference of the plan. es: the plan's « rumbo verdadero » becomes
  « derrota verdadera » in the same lot (« rumbo » is a heading; the reading line, the manual field, the unresolved route) — the
  debt of SOG-0680 for the manuals' es pages. F407 (Little Navmap moved 0.5 NM east: « 090° », and the rule on the module's own
  functions) and F408 (an invented IVAO feed through a route of the test browser, heading 000 sent while flying east) red on
  a71724c0b.
- **7 Dec 2026 — the weather of the alternate: never the text of an exception, and a failed read is not « asked »** (the
  ergonomist; case F409). The user read « ?Weather: not checked — could not be read (Failed to execute 'transaction' on
  'IDBDatabase': The database connection is closing.) »: `wxFetch` put `e.message` into {why} and into the notification of the
  gesture. The cause (a closed IndexedDB connection) is fixed by V3 Frame (SOG-0839); what remains here: {why} takes a cause of a
  closed list (`wxCause`: `offline` or `unreachable` → « source météo injoignable »; the frame's own sentence of an offline
  device no longer goes in brackets), any other cause the existing sentence without brackets, in four languages from the words
  of the file; the exception goes to the console and `ctx.readFailure`. `wxMarkAsked` marks the needs before the read (so that
  the opening does not read twice, SOG-0527 (2)); a failure now unmarks them and notes the hour of the failure: the automatic
  read tries again after a minute, not after an hour, and never in a loop (a read ends by `wxAutoSoon`). The gesture never went
  through the marks: it reads at once. F409 wraps the frame's weather store by a route of the test browser (its METAR and TAF
  throw the user's text, then `{ store: true }` with the browser's text in `cause`); red on origin/v3: the text in brackets.
  module.js is at its ceiling (11 142 lines): the change was written within it.
- **7 Dec 2026 — « Sol pas encore lu · Lire le sol », and a busy launcher said as « not now »** (SOG-0841 (2a); the ergonomist's words,
  the relay's lot; AeroDB b8d548e74: `groundStatus` gives `{ state: none, procs: true }` and `{ state: busy, running }`). An aerodrome
  whose procedures are read and whose ground was never tried no longer says « Lisez les procédures… » (they are read) nor nothing: it
  says « Sol pas encore lu » and offers « Lire le sol », drawn only where « Réessayer » would be, the same gesture (`fetchGround`, never
  the internal flag of a read without a gesture). A launcher busy with another job of the pilot is not a failure: the frame's waiting
  sentence (`ctx.launcher.busy.text`), no button. The Map and Fuel say the same words (F124 compares the two tables, two keys more).
  The Map keeps its own read of the flight's aerodromes in view (SOG-0203, validated by the user on 13 Nov, D155; the ergonomist's
  answer D), but it no longer passes for a gesture: it calls AeroDB's named entry `readGroundAuto(icao)` (66c4cc305, marked by AeroDB,
  no flag exposed to the screen), and does not ask again an aerodrome that is busy; the state said is AeroDB's, never deduced. Case F413 (red before: nothing on the line).
- **7 Dec 2026 — IVAO and VATSIM move to the Départ step; what exists is sent, what is malformed is not** (SOG-0752 reopened;
  the user: « sur l'onglet départ, on avait demandé de pouvoir saisir sur ivao / vatsim… ivao existe … mais il n'est pas sur
  l'écran « départ » », then « le bouton ivao existe toujours, mais avec un warn que le plan ne sera pas copié/collé », « une route
  périmée est une route. libre à ivao d'accepter ou non. ok pour le warn, mais tu envoies. », « champ refusé par le contrôle (mal
  formé) ne part pas. »; the ergonomist's rules of 7 Dec; cases F410, F411, F412). One gesture, one place: the two buttons leave the
  Route step for the Départ step, under « Démarrer »; the copy for Eurocontrol stays at Route, unchanged. IVAO is never greyed by the
  state of the plan (offline only): `linkOf` writes what exists and holds its form; a stale route is sent and said; no route, an
  address too long, a field refused by its form rule are left out and said in one line, in the order of the plan, the missing
  before the refused (`listText`: the field named as fpl.js TX.err names it, « (forme refusée) » after it). The alphabet rule is
  tested per free field (route, remarks): fpl.js exports ALPHABET, one word. VATSIM copies the whole text, nothing can be taken
  out of it: a stale route is copied with its warning, a refused field greys it with the step where it is corrected (a closed
  table, `STEP`). The sentences after the gesture send to « l’étape Route » (« voir sous la route » was no longer true from the
  Départ step). The values of the address are only those of `planOf` (words of the message alphabet, bounded, as in lot 1), inside
  the encoded JSON; nothing in it is read back by the suite — the point for the review of Sécurisation, due before the push. The
  frame's card title is « Identité », not « Mon profil »: the line and the comments of the files touched name « Réglages ›
  Identité ». Every step named in these sentences is the name of the bar of steps (`TX.stepNames`, passed to `departHtml` and to
  `copySaid`), never retyped; the items of the lists carry no article (« route (périmée) », « route et durée (pas encore de
  route) »), the ergonomist's word. An ABSENT field is never « forme refusée » (the ergonomist, answer A): the fields are grouped by
  cause, one parenthesis per group, the most upstream cause carrying the fields that follow from it — no route, hence no quote: « route,
  durée et vitesse de croisière (pas encore de route) »; a route without a quote (an aircraft without a known fuel flow): « durée et
  vitesse de croisière (pas de devis) », the word the screen already says (« Aucun débit connu : pas de devis. »). module.js stays under its ceiling (I65): the link, its lists and lines live in fpl_ivao.js and fpl_vatsim.js; on train 3 (with the weather of f85095c04), the flight's plan message (fplPlaces, fplOf) moved to fpl.js (`ofFlight`, pure, its inputs given), no change of behaviour. New
  words in French only, debt of SOG-0680.

## 8 December 2026 — the radio aids in one component with the Map; `#fuel?focus=direct` (SOG-0843 L1; case D376)

- The ergonomist, 7 Dec: « Aides radio » is « le bloc de l'étape Départ (SOG-0200), UN composant partagé ». The reading of the route aids moves from `module.js` to
  `aids.js` (`AID_KINDS`, `aidOf`, `routeAids`), unchanged: same kinds, frequency, name within 1.5 NM, legs; the texts stay in `module.js` (`aidsLeg`). One small difference: an
  ident longer than five signs is now left out instead of cut (a navaid ident has at most four). module.js: 11 114 → 11 119 lines (ceiling 11 142, I65).
- « Direct vers… » of the Map opens THIS panel (no second engine): `focus=direct` joins the keys of the address (`ctx.consume`), and `directAsked({ open: true })` shows step 5,
  draws the card (`directDraw`) and focuses its empty field after the drawing of the mount (a focus given before it was lost: the card was still hidden).

## 9 December 2026 — no minimum runway length no longer empties « Proposer un dégagement » (SOG-0858 (2)+(b); cases F414, F415)

- **Who writes**: no V3 fuel session is open today; the relay passed the writing of `modules/fuel/module.js` and `altn_check.js` to Features
  SOG on 9 Dec for this lot and for the sentences of SOG-0858 (A) that follow. Nobody else writes them while Features SOG holds these lots.
- **What**: the user saw it when starting a flight plan: a sheet without `minRunwayLengthFt` gave an empty list and « Pas de proposition : la
  fiche de l'aéronef ne donne pas de longueur de piste mini. » (the state `noSheet`). The ergonomist, 9 Dec: an absent datum does not exclude —
  already the rule of the alternate chosen by hand (SOG-0494). The aerodromes are now proposed all the same, the sort as before less the runway
  (`runwayOf` says the runway NOT CHECKED, `rwyNoSheet`, aerodrome by aerodrome); each row carries SOG-0494's word as written, « piste non
  vérifiée » (`TX.altnPropWhy['rwy-unread']`); a red row (LIFR, without « Prendre ») keeps saying its cause alone, as before.
- **One sentence on the screen**: `altnPropMsg.noSheet` removed; in its place, above the proposal, in warning colour and in the screen (the
  state lasts, never a notification): « Longueur de piste minimale absente de la fiche {type} : dégagements proposés sans vérifier la piste. »
  ({type}: the sheet's name, the label of the type for a type alone), then « Compléter la fiche ». French only, translation debt.
- **« Compléter la fiche »** (the gesture proposed by Features SOG, kept by the relay): a real sheet — the existing link of its editor in
  Maintenance (`maintenanceLink(id)`), WITHOUT a targeted field: the editor (modules/aircraft/) knows no field in its address yet, the relay
  orders it from its writer; a type alone (`TYPE_<type>`, an empty sheet) — the Fiches tab on the row « à créer » of the type (the fleet of the
  airline), its link focused; without that row, the aircraft search of the tab filled with the type.
- **A helicopter**: the runway length is an aeroplane criterion (the ergonomist). For a helicopter (`aerodb.classify(code).category ===
  'helico'`) its absence is neither a gap nor a warning: no head line, no runway criterion in `altn_check` (`candidates({ heli })` gives
  `rwy: null`, `judge` ignores a null criterion), no mark; the chosen alternate's criteria leave the runway out too. Before, the code made
  no difference: a helicopter without length had the empty list and the sentence.
- **Where**: the head line, the helicopter test and the gesture live in `altn_nolen.js` (pure drawing, no state): `module.js` is at its
  line ceiling (I65), it keeps the texts, the proposal and three one-line wrappers.
- **Cases**: F414 (an aeroplane; the type alone first, then the real sheet: the bench keeps a seeded sheet across the opens of one case) and
  F415 (a helicopter, the EC35 classified « H2T » by an invented base of types), both red on ca029bfc9 (the list stays empty).

## 9 December 2026 — « Lire les routes NAT » refused by a launcher older than its files (SOG-0833; case F416)

- **What**: the launcher now refuses a build when its files changed since it started (409 `code-changed`); AeroDB 429ec5a73 passes `reason` in the
  answer of `natEnsure` (`{ busy: true, reason: 'code-changed' }`). Read as « busy », the gesture said « Le poste est occupé… » and put the reading
  on hold: it would have started again and again, the launcher staying older than its files. Now the pilot's gesture says the sentence of Données
  (BUGS 182de1f0b, `TX.refused['code-changed']`, taken word for word in four languages: `route_refused.js`, `TX.codeChanged`), « Le lanceur de ce
  poste est plus ancien que ses fichiers sur le disque : relancez-le, puis recommencez. », and asks nothing again; the automatic reading of the
  opening (`natAuto`) says nothing, as before. A 409 « another operation runs » (`busy` without `reason`) is unchanged (F336).
- **Where**: `natRead` (the guard right after the answer, the outcome `cc`), `natLine` (its sentence). The answer is simulated in the case; the
  branch does not hold 429ec5a73.

## 9 December 2026 — the minimum runway length known, the alternate never keeps « piste non vérifiée » (SOG-0873; case F417)

- **What**: the user, on v3 ab9625cdb: the sheet of BN2T filled (1476 m), a new computation of the alternate still warned. The facts:
  (1) Fuel read `sheet.minRunwayLengthFt` of the sheet NAMED by the flight (`aircraft.sheetId`) only — a flight chosen by its type before its
  sheet existed keeps `sheetId: ''`, so the sheet created since was never read (`currentSheet()` built `TYPE_<type>`, without a length);
  (2) Fuel never asked `aircraft().minRunway` (AeroDB 82bced883, delivered at noon), so the catalogue's distances were not used; (3) the
  sheets are read at the mounting and on an aerodb `change`, not when the screen comes back to the foreground after Maintenance (another
  tab). No cache of aerodb kept an old sheet: nothing to change on AeroDB's side.
- **Done** (the ergonomist, 9 Dec: as soon as minRunway gives a value the warning goes at the next computation, whatever its origin, the line
  says the origin, no refresh delay): `currentSheet()` takes the sheet of the type when the flight names none (`NL.sheetOfType`), then
  `NL.withRunway` puts the length and its origin of `minRunway(type, sheet)` on the (cloned) sheet — the pilot's value, the catalogue landing,
  the take-off as a fallback; `TYPE_` too. The runway criterion says the origin, the ergonomist's words: « d'après votre fiche », « d'après la
  distance d'atterrissage du catalogue », « d'après la distance de décollage du catalogue, faute de distance d'atterrissage » (`NL.withOrigin`,
  `altn_nolen.js` TX; four languages, `rwyOk` and `rwyShort` being translated). The unit stays the foot: the sheet's editor shows « Longueur de
  piste mini (ft) » (a value filled in metres is converted when it is written). Back to the foreground, the sheets are read again and the
  screen redrawn (with the NAT reading of SOG-0413).
- **Not saved**: the length of the catalogue lives on the computed copy of the sheet; nothing is written to the pilot's sheet.
- **Case F417**: (1) no sheet, the catalogue's landing distance (400 m, invented) → no head line, no « piste non vérifiée », the origin said;
  (1b) an invented type with a take-off distance only → the fallback, said so; (2) a BN2T sheet created after the flight chose the type → its
  4 842 ft read, « d'après votre fiche ». Each part red alone on 6c07e0b9e. Not covered by a case: the
  reading on the return to the foreground (the bench has no second tab).

## 9 December 2026 — « Compléter la fiche » / « Créer la fiche » lead to the field of the sheet of the type (SOG-0872; cases F414, M54)

- **What**: the user, on v3: « en cas de lda non renseignée. « compléter la fiche » pointe… sur tout, sauf la fiche, si la fiche n'est pas crée. »
  (a type alone led to the Fiches tab, on the row to create or the search). The ergonomist: the link ALWAYS leads to the sheet of the type, on
  the field « longueur de piste minimale »; « Compléter la fiche » when it exists, else « Créer la fiche » (four languages) which opens the
  creation prefilled from the type, the same field in view. Never a list to search in.
- **Done**: `altn_nolen.noLenLine` gives a link in both cases: `?app=maintenance#aircraft?sheet=<id>&field=minRunwayLengthFt`, or
  `?app=maintenance#aircraft?new=<type>&field=minRunwayLengthFt` with « Créer la fiche » (`altn_nolen.js` TX `createSheet`, the words of
  Maintenance's list); the button `altnfillsheet`, `fillSheetOf` and `fillSheetIn` (the Fiches-tab path) are removed. Maintenance's side:
  modules/aircraft/DECISIONS.md. With SOG-0873 the sheet of the type is found even when the flight names none, so « Compléter » is said for it.
- **Case F414** amended (part 1: « Créer la fiche » and its address, red before: a button to the Fiches tab; part 2: `&field=`); **M54**: the
  two addresses in Maintenance, the field in view and focused.

## 9 December 2026 — « Avertissements de la lecture (n) » at the level Complet only (the ergonomist; case F418)

- **What**: the raw warnings of the procedure reader (SOG-0203, a fold under the aerodrome's line) were shown at every level, open to any pilot.
  The ergonomist: a tool of the level Complet, closed; at Découverte and Courant nothing; the cause of a failed reading stays said at every level
  (the sentence of the reasons, unchanged). The list stays in the fold: no link to Signaler in this lot (its prefill comes from V3 Frame, after
  SOG-0876, and will serve state 3 of SOG-0855 too).
- **Done**: `procedures.js` `metaHtml`: the warnings drawn only when `ctx.level >= 3`; the fold keeps `fold()` closed. F141 opens at the level
  Complet; **F418**: level 2 sees no fold (red before), level 3 the fold closed with its two invented warnings; capture at 390.
- **Retouch, the same evening** (the ergonomist on the capture of a type without a sheet: « absente de la fiche C30J » named a sheet that does
  not exist): a type alone says « Pas de fiche pour {type} : dégagements proposés sans vérifier la piste. » (`altn_nolen.js` TX `noSheet`, French
  only like its neighbour `altnNoLen`, translation debt), then « Créer la fiche »; a saved sheet keeps « Longueur de piste minimale absente de la
  fiche … ». F414 part 1.

## 9 December 2026 — no timer holds back Préparer at its opening (SOG-0874 point 1; case F419)

- **What**: V3 Frame's report (SOG-0874): Préparer stable only after 2.1–2.6 s, in waves from its own timers. The ergonomist: a timer never
  holds back the display; on a first visit the structure shows at once and the values come after without moving anything; Préparer stable in
  less than 0.5 s, measured by a case.
- **Measured** (the bench, 390 px): the first reading of the route waited 500 ms (`resolveRoute`, the calm of typing), then the weather of the
  route's aerodromes 1 200 ms more (`scheduleWx`): the weather, the winds, the alternate's criteria and the procedures redrawn at ~2 s. The
  4 s, 8 s and 15 s timers are bounds of a reading that does not answer (`bounded`, `ALTN_CHK_WAIT_MS`), never a wait; `open_batch`'s 2 500 ms
  is a bound too (the grouping closes when its readings have arrived).
- **Done**: at the mount the route is read at once (`resolveRoute(true, 0)`); during the opening (`S.batch.open`) `scheduleWx` reads at once, a
  reading in progress done again at its end (`wxAgain`, never two at the same time); after the opening, the 500 ms and 1 200 ms of calm stay
  (typing). `instDraw` and `sendDraw` write `hidden` only when it changes. F419: no change of the module more than 500 ms after its first
  drawing (red before: 1.8 s), the send line apart (it follows the frame's synchronisation, an arrival from outside).
- **Not done here**: the Map's pane opened by itself at ≥ 1 200 px is the frame's (`frame/app.js`, `wideAuto`); the keep-alive of a page
  (point 2) waits for V3 Frame's mechanism.

## 9 December 2026 — Préparer is a kept page (SOG-0874 point 2, V3 Frame's lot 4; cases F420, F421)

- **What**: the ergonomist: a page left is suspended, not unmounted; suspended, it does NOTHING; the return re-reads the CURRENT flight and
  changes it in place, quiet in 300 ms at most; a burst of six clicks 250 ms apart ends on one page, quiet in less than 1 s. V3 Frame's
  contract: `frame/INTEGRATION.md` § 6.3 (`meta.keepAlive`, `suspend()`, `resume(ctx, { query, changed, away })`, `ctx.signal`).
- **Done** (`modules/fuel/keep.js`): `suspend()` sets `S` aside (`KEPT`): every waiting reading, timer and frame listener sees its mount
  « gone » and writes nothing into the hidden page; the window listeners, the waiting timers (route, width, weather), the route search
  (« Auto ») and the opening grouping are stopped (`KP.quiet`, shared with `unmount()`); what was cut is noted. The frame delivers the held
  notices BEFORE `resume()`, while `S` is still aside: so `resume()` replays them itself — the current flight's watcher (`S.onFlight`) when
  its path changed, the aerodb changes missed (`aeroMissed`), the data status kept meanwhile (`self.fdStatus`) — then redoes the cut reading
  of the route or of the weather. A return with nothing changed touches nothing. The width observer ignores a suspended page (its width is
  0 out of the view). `ctx.signal`: the mount already stops after each `await` when it is left (`gone(self)`, `unmount()` called by the
  frame); nothing more to add.
- **Measured**: F420 — away, not one node changes, the level written by another module meanwhile; back, the same nodes, the level in
  place, quiet within 300 ms (red on the frame's head alone: Préparer mounted again). F421 — six clicks 250 ms apart: one page at the end,
  quiet within 1 s (green on the frame's head too: its lot 3 holds the burst; kept as a guard).
- **Address with a request** (10 Dec): `#fuel?focus=…`, `?ralt=`, `?mission=`, `?view=` (every key except `with`, the pane) on a kept
  page: the page is unmounted and mounted again in its section, as before keeping — the mount is the one reader of those requests
  (`ctx.consume`). Red without it: F41, F77, D202, A251 (the request was dropped by the resume).
- **The simulator's fixes** (10 Dec): the subscription (`ctx.live.watch`, the climb point and the instrument line) is given back at
  the suspension and taken again at the resume: a suspended page receives nothing (A395: one subscription, the watcher's, while
  Préparer is away).

## 10 December 2026 — a greyed « Auto » says its cause on screen (SOG-0908, first commit; case F422)

- The user, 10 Dec, from the phone: « bouton auto grisé depuis le tel pour bn2t ». « Auto » is greyed for two causes only (`levelAuto`):
  no sheet of the aircraft on this device (a type estimate, `TYPE_…`, or a sheet without performances) or no route (fewer than two
  points). The launcher is not one of them: without it « Auto » already picks blind (« route non vérifiée »). The cause was in the
  button's title only — never seen with a finger.
- **Rule** (SOG-0568: a prerequisite that can be lifted gives a greyed button WITH its cause): the cause is written under the level
  row, in the line of the explanation of « Auto » (`lvlLines`, `data-lvlwhy`), with the existing words (`levelAutoNoSheet`,
  `levelAutoNoRoute`), and nothing else of « Auto » is computed. Case F422 (red before: nothing on screen), at 390, an invented type
  without a sheet.
- **Next** (the user's decision, 10 Dec: « j'ai besoin d'un niveau sur l'écran 1. Même s'il est assorti de warnings »): a level always
  given at step 1 (the direct departure → arrival, the type estimate, warnings, the launcher's engine confirming behind) — after the
  ergonomist's decision on its form.

## 10 December 2026 — « Aides radio »: the nearest first, as the Map (SOG-0906, choice A; case F423)

- **Defect** (the user, 10 Dec, LFRN → LFRD in flight, Fuel and the Map side by side: « c'est surtout « pas de balise radio » vs « REN
  DIN…. » »): the same component, two rules. Fuel listed only the VOR / DME that ARE points of the route (SOG-0200) — none on that
  flight — and said « Aucune aide radio en base pour ce vol », which was false: the Map listed the five nearest.
- **Rule** (the ergonomist, 10 Dec, 17 h, choice A): the ILS of the chosen approach stays first; then the nearest under the sentence of
  their rule (« Les plus proches du prochain point. », before the flight « Les plus proches du départ. »); then, folded, « Sur la route »;
  « Aucune aide radio en base » only when the base has none there. The same function as the Map, not a second one: `aids.js` `aidsAt`
  reads the aids around a place (and the ILS) for both screens; the Map's follow-up calls it in place of its own `Promise.all`.
- The reading of the route's aids moved from module.js to `aids.js` (`routeReader`) with the block's HTML (`fuelHtml`): module.js stays
  under its ceiling (I65). F140 unchanged (its route VOR keeps `data-aid`; the nearest rows carry `data-aidnear`).

## 10 December 2026 — the head of a procedures side on ONE line (SOG-0906, the ergonomist; case F209)

- **Defect** (the user's capture, 10 Dec, Fuel beside the Map): « Choisir sur la carte » went under the aerodrome's name at this width,
  the folded sentence (the green mark, « …SID LABUL 5V ») came on its own line under it, and the fixed card « Vol démarré… » covered
  it: one read « Départ LFRN » and the button only.
- **Rule** (the ergonomist, 10 Dec, 17 h; a retouch of SOG-0308): folded, the mark and the sentence come in the head, BEFORE the button,
  the sentence cut at its end (the aerodrome's name cut first, « Départ LFRS L… »), on one line; under 480 px the button is its symbol
  (the suite's « map » icon, frame/lib/icons.js), its name kept as `aria-label`, a 44 px target. The margin under the fixed card is
  set once by the design, for every page it covers (`.f-bar`, not in Fuel).
- F209 rewritten to this rule (red before: the button's name and the one line); the procedure cases reading the head green.

## 11 December 2026 — « Auto »: one search, one correction (SOG-0908; cases F425, F426; F320–F322 removed)

- **The user** (10 Dec, LFBD → LFST): « J'ai du mal à me faire à l'esprit ce que sont ces 7 calculs successifs. si c'est avec une
  route valide, il faudrait fusionner le calcul du niveau et de la route ». My findings to the relay (11 Dec): the « 7 calculs » were
  seven candidate levels in ONE `route/levels` job, each a full route search (graph of the level, A*, RAD, SID/STAR connectors), the
  screen showing only « niveau n sur 7 » and the old level until the end; a level of the wrong parity cost a whole search; the blind
  choice (no engine) existed from the start but was not shown; a typed level cancels the job, which the launcher tests only between
  two levels.
- **The ergonomist's decision** (11 Dec), coded here: (A) the blind level written at once; (B) « Vérification de la route à FL090… »
  instead of the counter; (C) the conforming levels only, stopped at the first valid — in the common case ONE search; a level outside
  the rule is never searched; the level changes ONCE (« Corrigé par le moteur de route : FL090 → FL110 (cause) »), a better level
  found later is proposed, never set.
- **The parity**: ONE function, the engine's (on the magnetic track, estimated from the nearest aerodromes' variation). The page has
  only each aerodrome's `magVar` (AeroDB, 11 Dec), and a JavaScript copy of `level_rule.variation` would be a second implementation:
  so the blind level starts from the TRUE track with the parity « Auto » always took without the engine (000°–179° odd thousands,
  180°–359° even: `FuelLevels.semiTrue`, the former filter of `autoLevel`, no new rule). Where the screen cannot place a level —
  the track within 15° of 000°/180°, or a level above FL195 — the request carries both parities, judged in full, in the SAME call
  (never a second call), in the order of the estimated fuel after `blind`, and the search stops at the first valid level (the
  ergonomist's three conditions for this train: strict order of the estimated fuel, first valid, 7 searches at most in all); a
  first valid level the engine says « hors règle » is kept with the suffix « — hors règle semi-circulaire » (the parity asked of the
  engine first is SOG-0908 b, the next lot). The third cause « parité lue sur la route magnétique » stays in the closed list for it.
  The order: `blind` (the least estimated fuel of the parity, the lower level within 2 % — SOG-0056), then strictly by estimated
  fuel. F426: a route at 005° true, the engine said to read 358°
  magnetic, stopped at the first valid level. **Line (a)** (the ergonomist): « … — le moins gourmand à l'estimation, avec une route
  valide »; a route the engine could not check in full (verdict « non vérifiable », or `unverifiable_count` > 0) never says « valide »:
  « … route non vérifiée en entier », and a warning line « Route vérifiée, sauf en {n} point(s) que le moteur ne sait pas contrôler :
  le validateur Eurocontrol peut la refuser. » — {n} counts POINTS (`unverifiable_count`, one undecided check at one place), not rules;
  the rule identifiers in the fold come with `review_ids` (AeroDB, next lot). **Not done** (the ergonomist, 11 Dec): a 090°/270° cut above FL195 on the screen — refused without its official source
  and its scope (which States apply it) cited here; the engine's own table (`tools/route_engine/level_rule.py`, AIP France ENR 1.7,
  French legs only) stays the one judge. The cost of the band (both parities searched: up to seven searches instead of one, only
  near 000°/180° or above FL195) is to be measured by AeroDB on the real base (Q-0377).
- **Removed** (the ergonomist's choice (a), 11 Dec): the second time of « Auto » (SOG-0586: after « Calculer », the candidates after
  the first seven judged behind the list, « Un niveau plus économe a été trouvé : FLxxx. » with « Voir »). Its cases **F320, F321 and
  F322 are removed** with it; they are rewritten on the line « Cette route tient aussi à : FL070 · FL110 — le plus économe : FL110. »
  when AeroDB delivers `also` (the route of the first valid level checked by its TEXT at the other levels, without a search).
- **The order of the choice**: the search stops at the first valid level, in the order of the request (the least burning first);
  the verdict no longer reorders the levels — SOG-0540 (« conforme » before « non vérifiable », then the rule, then the connector)
  is superseded, since the levels after the first valid one are no longer searched; a level that breaks a known rule is never kept.
  « Auto » touched again by the pilot (after « Choisir » another level) sets the verified level again (a gesture, not a change by
  itself).
- **Changed cases**: F292 (the request, the correction, no valid level: the level written at once stays), F300 (053° above FL195:
  both parities in one request, the even level the engine says conforms kept, « parité lue sur la route magnétique »), F301 (the first valid level kept, « non vérifiable » or not),
  F317 (« Vérification de la route à … » instead of the counter); each written in clear in the case.
- **The launcher taken** (SOG-0916, the ergonomist, 11 Dec): a 409 « busy » to the check is a value of the closed list of the level
  line — « Route non vérifiée : le lanceur est pris — Base · Construire (fr, gb). » (the ergonomist: a job has ONE name on a screen,
  the panel's, and no nested parentheses), the name given by `frame/lib/busy.js` `opName` (the verb, then the zones; French only: debt
  SOG-0680) until V3 Frame delivers the panel's table; without a readable operation, no name; the level written at once stays.
  The frame's refusal notice closes by itself; this line is the durable state. The link « Travaux du lanceur » (`ctx.launcher.busy.link()`, V3 Frame's panel) now follows the sentence on the same line;
  F427 also checks that the refusal note closes by itself and the line stays. Case F427.
- **To come** (AeroDB, after Sécurisation): `rad.review_ids` / `review_n` (SOG-0915: « Route vérifiée, sauf {n} règle(s) que le
  moteur ne sait pas contrôler … »), `also`, and the cancel during a level (a typed level frees the engine in about a second).

## 11 December 2026 — « Auto »: the parity asked of the engine first (SOG-0908 b; case F428)

- **The ergonomist** (11 Dec): one parity function, the engine's; the page asks it before searching. AeroDB adds
  `route/compute { action: 'parity', adep, adest, date, fl }` → `{ ok, parity: odd | even | undecided, track_mag, margin, cut, zone,
  why }`, no route search (a few ms with the context loaded, 1–2 s cold, once). The parity is that of the direct track adep → adest;
  `fl` says which cut counts (000°/180° below FL195, 090°/270° above: the engine's table, AIP France, `levels_fr.json`). The page
  reads `ok`, `parity` and `why` (closed list: near-cut, hemisphere-change, no-table, unknown-airport, no-variation), nothing else.
- **The flow** (`autoRun`): `blind` written at once (unchanged); one parity call per band of the possible levels (below FL195; above,
  only when some are); then ONE search (route/levels, 7 levels at most, stopped at the first valid) on the family of the parity —
  `blind` first if it belongs to it, then the order of the estimated fuel. **A route that contradicts it** (the engine's
  `semicircular: 'warning'` on the first valid level): ONE more search on the other family; its first valid level without a warning
  is kept, the correction said « parité lue sur la route magnétique »; the other family without a route: the first level stays, with
  « — hors règle semi-circulaire ». **`undecided`**: the family of the cheapest level of the band first; the second search only when
  the first has no valid level without a warning. Two searches at most in every case. `blind` outside the engine's family: the
  correction's cause is the parity (it was never searched).
- **The words** (the ergonomist, 11 Dec, 17:00): `blind` outside the family the engine DECIDED before the search is not a
  correction — « FL090 → FL140 : niveau pair, route magnétique au 243°. » (« impair » for odd; the engine's `track_mag`, an integer
  0–359, no direction named); a real correction (the route FOUND contradicts the sorting) keeps « Corrigé par le moteur de route :
  … (parité lue sur la route magnétique) ». F428 reads both.
- **The series** (AeroDB's table): odd 010…190 below FL195, 210…390 then 410, 450, 490; even the other series
  (`RE.oddSeries`).
- **A launcher without the action** (an older one: its job ends without a parity, a refusal, a 409, a failure): the search of the
  noon lot (true-track parity, both families near 000°/180° or above FL195, one search), nothing said about it.
- **Case F428** (a fake launcher that counts the calls, invented values): decided → one search, the correction; contradicted → exactly
  one more; undecided → the second not sent when the first family has a valid level; no action → one search. Red before: no parity
  call.
- **11 Dec 2026 — a write of recalculation is marked** (SOG-0282, fuel.8, D3; case F432): the ergonomist's way A (BACKLOG, after the
  survey of 12 Nov: seven writes without a gesture) — not « nothing written before a gesture » (the Map and Atmosphere would show an old
  computation). `writeFlight` passes `{ recalc: true }` (the form agreed with V3 Frame, 11 Dec) unless the pilot made a gesture since the
  previous write: a trusted `input` / `change`, a trusted tap on a `[data-do]` action outside VIEW_DO (see, copy, open, unfold), « Nouveau
  vol », or an address that asks a change (`mission=`, `new=1`, `ralt=`, `altn=`). The frame's rule (D1, V3 Frame): a recalculation is
  written and read as before, never « à envoyer », never the chip, unless an ordinary write is pending on the same path. Until D1 is on
  v3 the flag changes nothing (unknown options are ignored). An event the page sends itself (`isTrusted` false) is never a gesture.
- **11 Dec 2026 — « Cartes » for the United Kingdom without the package** (SOG-0662, fuel.3; case F431; AeroDB 7b3f65d0f): a pilot,
  « fuel / 2 : pas de liens vers les cartes. EGGW. ». Fuel draws the link `chartsUrl` gives (SOG-0024), unchanged; AeroDB now gives,
  for an EG.. aerodrome with NO file in the package, the AD 2 page of NATS's online AIP of the AIRAC cycle in force (host already in
  NATS_EAIP_BASE). The chart of a procedure (`chartUrl`) stays empty without the package: never guessed. Other States: what `chartsUrl`
  knows (FR, ES, IE, GB); no address is composed from memory (AeroDB: a new State on the user's word, each new host through
  Sécurisation).
- **11 Dec 2026 — « Étape » of the result bar, a range by unknown wind** (SOG-0553, fuel.4; cases F433, F307): the ergonomist's Q2 of
  SOG-0545 (23 Nov), « la barre et la ligne comparables ». The quote gives `tripLow` / `tripHigh` (model.js: the trip at the two ends
  of the band of the block, the sheet's typical wind or 25 kt; equal to `trip` with a wind known or the wind counted leg by leg), and
  the tile writes them like the route line (`spanTxt`, « 2 204–2 410 kg »); one value when the two ends round alike. F307's Q2 (the bar
  = the value without wind of the line chosen) follows: the bar = the range of the line chosen. The mentions « le moins gourmand »
  still compare the values without wind.
- **11 Dec 2026 — the result bar of a phone in landscape** (SOG-0913, fuel.4; case F434): the ergonomist (10 Dec) — the real defect
  is the height of the bar (140 px of 390, measured by V3 Frame, SOG-0886); the mock-up (`modules/fuel/maquette/barre_paysage_844x390_*`)
  validated by the relay with its conditions: 667×375 with long invented values, « TOD » in the low bar only if the long label does not
  fit (the probe P913: cut at 667×375, hence « TOD »), never an ellipsis nor a second row, the threshold never touching a tablet. The
  rule is a media query on the height (500 px), not the width: a tablet in landscape keeps the bar of the portrait.
- **12 Dec 2026 — one descent: the one the fuel counts** (SOG-0927 lot 1, Q-0383; cases F437, F435): the quote had two « TOD »,
  the tile's (the sheet's « pente + marge », 26 000 ÷ 300 + 5 = 92 NM on the flight of the SOG-0924 mockup) and the descent the fuel
  counts (250 kt × 26 000 ft ÷ 1 500 ft/min = 72 NM, `descent.nm`, `profile.todNm`, the TOD mark of the cut). The user chose the
  fuel's (« Calcul carbu. »): the tile reads `descent.nm`, `q.todNm` is removed from the model, no fuel figure moves (block, trip,
  time). The rejected variant (the slope driving the fuel's descent) is not kept. The sheet's `tod.gradientFtPerNm` / `tod.bufferNm`
  drive nothing in V3 any more; they stay in the sheet (none removed) until the ergonomist decides: the V3 sheet editor does not show
  them (only its comparison table of an import names them), the V2 planner shows « TOD 300 ft/NM + 5 NM » and computes its own TOD.

## 15 December 2026 — Without a base, the card at the top speaks alone (lot B, the ergonomist's BON; case F447)
- Seen on a station without a base (online or with the launcher): the bottom of Fuel said « Aucune fiche : créez-en une dans Maintenance › Aéronefs… » with « Créer dans Maintenance », a second call on the first screen, and online it contradicts « pour regarder ».
- The rule sits in the common function « ce qui manque à ce calcul » (`sheet_gaps.js`), not screen by screen: `missing(C, calc, S)` answers `base` first while `S.noBase` holds (set when `no_base.js` draws the card from `AeroDB.baseAbsent()`, which it now returns); `say` then says nothing.
- So the level decision is empty and the result bar is not drawn (`hidden`) while there is no quote; the Sheets tab stays, nothing is closed. Once a base exists, the sheet is the cause again: F443 unchanged.
- The bar is hidden by a rule of the module (`.fu-result[hidden]`: `.f-bar` of the frame sets `display: flex`), and emptied too (a screen reader does not read what is hidden, nor does `textContent`).
- The bench publishes no base unless asked: F443, F444 and F445 now open Fuel with a base (`aero=True`), their expectation unchanged — « with a base and no sheet » is what they hold.
- `modules/fuel/module.js` stays at 11121 lines (I65): a comment line folded onto its statement.

## 15 December 2026 — VATSIM prefilled: « Déposer sur VATSIM ↗ » (case K1748)

The user: « remplir le fpl vatsim. utiliser « ?raw=<CHAINE_ICAO_FPL> ». on sait déjà faire le fpl icao. url :
https://my.vatsim.net/pilots/flightplan/beta ». Sécurisation's written opinion of 15 Dec 2026 is FAVORABLE, on six points, all held in
`fpl_vatsim.js` and cited in its header: the host a constant, one function builds the address, one key (`raw`), never a CID, a token
nor « & »; the text is the copy's, held by its form rules, a refused field greys the button; the address at most 8000 characters
(IVAO's MAX_URL), beyond it the page without parameter, never a route cut; the copy is kept and goes first, unchanged, in the same
gesture; a new tab, noopener noreferrer, greyed offline, no request of the suite to that host; the case K1748.

The ergonomist's words: the button takes IVAO's verb (« Déposer sur VATSIM ↗ »); the line under the buttons is ONE key with the
network as parameter, the sentence turned so no elision is needed (« sur la page {r} »), not two twin sentences; for VATSIM it adds
« Le plan est aussi copié : collez-le si la page ne l’a pas repris. »; « VATSIM n’a pas de préremplissage officiel… » is gone (the
1 Dec decision below, « an address FIXED », is replaced by this one); the four sentences « Plan de vol copié, page de VATSIM ouverte… »
stay as they are. The touched texts are in four languages. The manual gains « Déposer sur IVAO ou VATSIM » (`#fuel-networks`): it had
no sentence on the two buttons, so none to remove. The real proof is the user's gesture after the push: no session opens VATSIM's page.
- **21 Dec 2026 — module.js at its I65 ceiling: the names and locks of the mission's points in `mission_names.js`** (the rule of 20 Dec: a named block moved, nothing compacted; before the lot « périmé » of 24 Dec). No change of behaviour: placeName, missionNames, namesOf, locksOf, markLocks leave module.js unchanged, exported; keepLocks, which writes the route field, stays. meta.js files (I26).

## A base built from the card: Fuel lets go of « no base » on the spot (21 Dec 2026)

The ergonomist, on AeroDB's lot C (a new station, a successful build from the card of Fuel): Fuel kept `S.noBase` until the next entry,
a false state — the result bar stayed hidden over a base that existed. AeroDB announces the end of a job started from the block
(`aerodb:basestate` on window, `detail.state` ok / stale / absent, 44836dd77a); `no_base.js` `watch` reads `baseAbsent({ home })` again
on it and gives the answer to Fuel, which sets `S.noBase` from it and refreshes. The card is not redrawn: it keeps AeroDB's « à jour »
sentence. Case K2249 (red before: the bar never came back on the same screen).

## 23 December 2026 — Masses in the quote (inventory M1 to M5, L2 to L4, S1, S8; cases F450 to F455)

- Masses enter the quote only when the type's empty mass AND a load are known; otherwise the quote is today's JSON. Load 0 is explicit.
- Limits come from the catalogues already on the device (SimBrief, EUROCONTROL, Airframe DB — its `emptyKg` is an empty mass, not an
  operating one; the source is named). The sheet's own fields wait for AeroDB's word on the schema.
- Flow = flow of the sheet × (p + i·r²), r = mass ÷ reference mass, reference = (MZFW + MTOW) / 2: the induced part of the model's polar
  grows with the weight squared; sheets are asked « at average weight ». A light aircraft therefore burns LESS than its sheet (a test jet
  at 50 t for a 70.75 t reference: −11 % at the start of the cruise): the reference is the choice to validate with the user.
- The fixed point (block ↔ mass) is iterated in `FuelMass` around `FuelModel.quote` through the hook `massFx`; three passes at most.
- The alternate's fuel is on board at take-off, but not in the level curve. Climb, descent, holds and the alternate's own flight are not
  corrected: known limits. The passenger is 100 kg, « forfait ».
- The warning that said « landing mass above MTOW » compared the take-off mass: each warning now names what it compares.
- The screen (two sliders on the step Flight, Passengers and fuel carried) follows the mock-up `maquette/chargement.html`, in its own lot.

## 23 December 2026 — The load sliders of the Flight step (cases F456 to F459; mock-up `maquette/chargement.html`, validated by the user)

- The user's rules: passengers and fuel carried are sliders on the first step; the fuel slider turns red under the quote; the slider that
  makes a mass limit overflow turns red; the QUOTE turns red when it needs more than the capacity. Ours, told to him: a typed value, a
  sentence with every red, the fuel follows the quote until moved (« Revenir au devis »), the fuel slider stops at the capacity.
- The load is explicit as soon as the sliders show: 0 passengers computes the masses, so the quote of every type with an empty mass moves
  (an invented jet over 600 NM: 4,917 → 4,551 kg, −7 %). On purpose; a type without an empty mass keeps its quote, byte for byte.
- No seat count exists in the data: the passengers maximum is what the zero-fuel mass allows plus 20 %, so that the red can be reached
  and said (« 82 au plus »).
- The two values are kept in `settings.load` of `fuel.json`, written at the gesture's end: the flight record cannot take a key without a
  frame file (`FUEL_FIELDS` of `frame/lib/current_flight.js`, asked of its owner). Until then they are the pilot's, cleared by « Nouveau vol ».
- The older amber « hors d'autonomie » line stays beside the new red sentence (case F363 reads it).
- Not measured: a drag recomputes the quote and the level series at each animation frame.

## 23 December 2026 — The ergonomist's corrections on the load block

- Two sentences for one fact are refused: the amber « hors d'autonomie » line is gone, the red capacity sentence says it (this replaces
  the line of the entry above that kept it). So that nothing the old line said is lost, the capacity is the SMALLER of the type's
  maximum fuel and the sheet's usable fuel. Case F363 reads the red sentence (to be read again by the module's other writer).
- A typed value beyond a bound is kept and marked with its sentence: a silent clamp hides what the pilot typed. The quote takes at most
  the capacity and says so.
- The result bar is not announced during a drag (`aria-live` off), once at the release.
- New cases: the invented aerodromes LFXC and LFXD only.

## 23 December 2026 — The weather at the hour of passage (inventory W1, W21, W2; cases F460 to F462)

- The winds aloft are read at the hour the flight passes each place: the frame's `aloft` already takes one instant per place, so there
  is no grouping and no extra network call; a flight across midnight UTC reads two day files.
- The hours come from the previous quote's minutes (the rule of `etaOf`), else an estimate without wind, never a loop quote → weather →
  quote. The forecast key stays route + date: a first read made with the estimate is not redone.
- The weather card reads each aerodrome at its own hour: departure at the flight date, a corridor aerodrome abeam, the arrival at its
  ETA, the alternate at the arrival's ETA plus its leg. The arrival's runway wind of the procedure card follows the same reading.
- Each cruise leg takes its own ISA deviation. TAS follows √T and the flow depends on the engine: no single ratio holds, so one model per
  deviation rounded to 5 °C, in a bounded cache of 8 (`performance_model.js`); a leg within 2.5 °C of the flight uses the flight's model.
- Climb, descent, ceiling and alternate keep the mean; the level curve keeps one deviation per level (its cost unchanged).
- Known gaps: the card's departure hour has no taxi time while the winds have it (about 10 min on the alternate); after a route change the
  hours may come once from the previous quote's minutes.

## 23 December 2026 — Fuel lines that are only rules (inventory F3, F5, F7, F10, F11; cases F470 to F479)

- The contingency is the greater of the percentage of the trip and 5 min at the holding flow: the usual rule. It moves short flights ON
  PURPOSE (a 40 NM piston flight: 0.6 → 1.9 kg); a pilot who sets 0 % still gets the minimum.
- The final reserve when the pilot set nothing: 45 min for a piston, 30 min otherwise. « Never set » is the absence of the key in
  `fuel.json`: no stored file is rewritten, and a `reserveMin: 30` written by an older version stays the pilot's value.
- ONE field « Supplément » (a single pilot is both operator and captain), kept per sheet, defaulting to the sheet's `extraFuel`; the
  sheet's `contingencyPercent` is the default percentage. `taxiFuel` and `reserveFuel` stay unread: a flat quantity would fight
  minutes × flow (V2 stored them and read none).
- « Repères » read cautiously on a wind range: take-off at the high end, landing at the low end.
- Each navigation row carries `fuel` and `remaining`; the rows add up to the trip. Their display belongs to the Map's view.

## 23 December 2026 — The flight brief (cases F480 to F485; mock-up `maquette/brief.html`, validated by the user)

- The brief GATHERS: every figure is the quote's, the weather card's, the procedures card's or the navigation plan's. It cannot disagree
  with the Result step and costs no request. A mock-up line without a source is left out, not invented: icing (Atmosphere publishes
  nothing to the other modules), endurance (`autonomy.js` has no duration), per-aerodrome chart links (no such route to the Map).
- What is not read comes first, a closed list: NOTAM, SIGMET, the zones' real activity. SIGMET leaves it only when its source, plugged
  into the brief's registry (`setBriefSource`), says it has read; a SIGMET on the route is then a point of attention, in the card's words.
- The points of attention are a closed, ordered list of pure rules, red before amber, each with its source and a word (« À corriger »,
  « À surveiller »): never colour alone.
- The user did not see the METAR in the mock-up: the raw METAR and TAF are in ink and monospace, one line each.
- The button is on the Departure step only (no measured room in the result bar at 390); the panel takes the Plan's place in the module's
  column, so the Map is never covered; no hash for it.
- Known gap: the navigation rows are the flight record's and may be one quote late while procedures or a load slider are being changed.

## 23 December 2026 — The ergonomist's corrections on the brief

- A TAF PROB group says its figure (« probabilité 30 % »), not « probable ».
- The Result step is where the pilot concludes: a line there leads to the brief (« Voir le brief du vol », link style).
- The brief was posed before the SIGMET lot: until that lot, no source named « sigmet » was registered and SIGMET stayed in
  « Non lus pour ce vol » (26 Dec 2026).

## 26 December 2026 — SIGMET on the route (inventory W20; cases F463 to F469 and F486 to F494)

- The pilot's question is « a SIGMET on MY route, at MY level, at the hour I pass? », not the world's list: a SIGMET concerns the flight
  when a piece of the route crosses its area, the altitude there is within its levels and its validity holds the hour of passage.
- Margin of 30 min each side: the flight is rarely on time. « Near » = under 4,000 ft off, or under 2 h off: what a change of level or
  hour would meet. Each crossing is judged at its entry, middle and exit (the flight climbs or descends while crossing).
- Legs are cut into pieces of 120 NM at most: the reader's crossing is a straight line in latitude / longitude.
- The reader is the frame's `frame/lib/sigmet.js`; Fuel calls no host: the read is `ctx.weather.sigmet()` (on v3 since 04ac8f50c6,
  contract in SPEC § 11 bis). Without that method the card does not exist: the brief already lists SIGMET as unread.
- Never read by itself: only the button « Lire la météo des terrains » and the opening of the brief ask; every other weather read shows
  the kept copy (`cacheOnly`). Nothing kept is « pas encore lus », never an empty card nor « aucun SIGMET »; a partial read names the
  missing family (`missing`).
- Hazards are a closed table of phrases per (hazard, qualifier) — French agrees its adjectives and says « forte », not « sévère »; a
  severity figure without a stated scale is not shown. Read at most once per 30 min, the American feed only when the flight touches
  the United States (`touchesUs`, the one test: aerodromes and FIRs crossed).
- An undrawn SIGMET is kept only when its FIR is one the route crosses (`aerodb.firsAlong`); with an unknown or incomplete list nothing is
  sorted.
- The controller is its own file (`sigmet_ctl.js`, the pattern of `brief_ctl.js`): `module.js` stays under its ceiling (I65) and keeps
  the wiring only. `sigmet_route.js` stays pure (the Map imports it for the sections).
- Known gap: the card is reclassified through the aloft rendering; with a failed aloft read a level change waits for the next read.
- New cases: LFXC and LFXD only, invented FIR identifiers.

## A base of a past cycle raises no block (31 Dec 2026)

The user: « les données périmées restent valides… là, c'est tout le temps, tout en haut. Je veux pouvoir utiliser un airac 2024 si ça me chante. »
The ergonomist, step 1: the state `stale` raises no block in Fuel; one floating note per session and per couple of cycles, with AeroDB's sentence and
« Mettre à jour » (Data). `absent` keeps its block; the Route line about out-of-date airways stays.

- Data is closed below the Full level (the rule of 21 Dec 2026: no gesture leads to a closed screen): there the action draws the block in Fuel.
- `stale` also covers a country asked and never built: a gap, its block stays (even beside a past cycle). The answer does not tell the two apart yet:
  `pastCycleOnly` reads the publication and the coverage (no sentence parsed), until AeroDB's field.

## The end of a reading of procedures says its records to check (31 Dec 2026, SOG-1002)

- The notification says the reading that just ended (« 11 procédures lues sur 5 pages, 1 autre à vérifier »); the sheet says the aerodrome, merged with what was held before: the two numbers may differ, accepted by the ergonomist.

## SIGMET judged at the altitude of the profile (1 Jan 2027, before the beta 1's tag)

The ergonomist, from the code and a replay: `sigPoints` gave `classify` the altitude at the route points only, drawn straight between them; on a direct
flight a SIGMET crossed in cruise was only counted, the green OK shown, the brief silent.

- One mechanism, her words: `sigPoints(true)` adds the breaks of the vertical path (flown NM brought back on the route by inverting `routeNmToFlown`),
  each computed by the same `at()` as the route points (`CF.altitudeAt`, `clock.at`). Between two judged points the profile is straight: no step needed.
  `classify`, `judge` and `NEAR_FT` are unchanged.
- The FIRs (`sigFirs`, its key) and the horizon keep the route points alone: a level change does not ask the base for the FIRs again.
- Same screens: the card and the flight brief (one `sigmetOf`). The Map's sections are not concerned: they judge on up to 240 samples of their own profile
  (`sigmet_coupe.js` `pointsOf`, `P.plan.alt`).
- Case K3712: LFXC → LFXD direct, invented SIGMET and FIR; red on 7ce0f5f4fc (« aucun ne touche la route », the OK).

## SIGMET off the route have their line (1 Jan 2027, SOG-1003 lot 3)

The ergonomist, 31 Dec 2026: « SIGMET hors route : compté (« 2 … : 1 sur la route ») mais sans ligne ; une ligne repliée « 1 hors de votre route » ».

- `classify` returns `off`: every SIGMET with an area that is neither `on` nor `near`. The card folds them last under « {o} que votre vol ne rencontre pas »
  (her words of 1 Jan 2027, in place of « {o} hors de votre route »); the brief does not list them and the OK badge is unchanged (rule 1 of SOG-1003 counts
  what is on the route or without an area only). Order, fold closed by default, muted ink: her « bon ».
- A SIGMET the route CROSSES far from its level or its hour comes first, by entry distance, with its passage and what misses (her words of 1 Jan 2027, in
  place of my « Traversé loin de votre niveau ou de votre heure de passage. »): `judge` returns `{ cls: null, why, far }` beyond the near bounds, `why` the
  level then the hour; the line says the existing sentences of a near SIGMET, both when both miss. The point kept is the one with the fewest misses, then the
  smallest (`far`, in near bounds), and the line shows THAT passage (its distances, its hour): a zone crossed twice, under it in the climb and over it
  in cruise, never says the reason of one passage with the distances of the other (the ergonomist's correction, 1 Jan 2027). Those never crossed
  follow, by FIR name, « Hors de votre route. ». A base at the ground without a top reads « à partir de SFC » (her « accepté »).
- One writing of the levels: `levelsOf(s, tt)`, read by the card and the brief (`headOf`), `onSayOf` and the Map's section bubble (`sigmet_coupe.js`). With
  one bound, « jusqu’à … » or « à partir de … » in the four languages (her words), never « –35 000 ft » or « 30 000 ft– ».
- `altitudeAt` follows the vertical path in segments: `verticalAt` (`frame/lib/vertical_path.js`) is piecewise linear between the breaks, so between two
  judged points the profile is straight (her reserve on the altitude fix, confirmed in the code).
- Case K3710 (pure bench, invented SIGMET); looked at on the real card at 390 and 1280 through the stubbed read of F464.
- Sécurisation's remark (1 Jan 2027, relayed): 400 SIGMET off the route made 316 KB of folded HTML, redone at every change. The fold is drawn empty
  while closed (`h.lazy`, `h.isOpen` in `sigmet_ctl.js`) and filled by `offHtml` at its opening; the pure bench without `lazy` keeps the whole body. K3715.

## SIGMET set aside by the reader: said like a partial read (1 Jan 2027)

The ergonomist, 1 Jan 2027: « pas de mécanisme neuf » — the SIGMET the frame's reader set aside (`skipped`) are a third cause of `sigmetLines`.

- Kind `skipped`, drawn like `missing` (f-warn under the source, `data-sigskipped`), `fresh` false (no green OK, the head line muted with its words), a point
  of attention of the brief. Her words, two written forms in the four languages; zero: no line.
- Unlike `missing`, no `wxFailAt` and `sigLast` kept: reading again would not make it readable, the site is not loaded for nothing.
- No floating notification: a `missing` line has none either (only a failed read calls `readFailure`).
- The Map's sections do not read `sigmetLines` nor `skipped` and never say « rien sur la route »: they stay silent, the set-aside SIGMET has no band.
- Case K3716 (bench of the controller, invented SIGMET); red before: no line, the green OK.

## A flight without a date is never « passée » (1 Jan 2027)

F486 went red once under load at the relay (« automatic: [0, True, True, False] »: the automatic read not asked at the measure). Traced on a slowed page,
12 runs with 6 workers: 9 without the automatic request. The read started with the window « ok » and found it « past » after the wait for the FIRs: without a
quote every point of a flight without a date has the hour « now » ROUNDED to the second, and `sigmetWindow` says « past » once that second is over. The read
stopped without a request and its minute of guard (`SIG_AUTO_GAP_MS`) held the next one; the card could also say « l'heure du vol est passée » for an instant.
- `sigWindow`: a flight without a date (`wxWhen()` null) leaves now, always « ok » (the rule already written in the SPEC). A dated flight is judged as before.
- The same 12 runs after: the automatic request in all of them. F486 unchanged (its wait was not the fault). Case K3717 (bench of the controller).
- Wider than the automatic read (the relay, measured on the beta, no date and no quote): the gesture « Lire la météo » passes by the same `sigWindow`
  and read 18 times in 40 (automatic: 17 in 40; with a quote: 40 in 40); after the fix, 40 everywhere. K3717 has the gesture's line (`fetch(true)`: one
  request, not automatic), red without the fix.
