# fuel — specification

The V3 fuel module as it is: what it computes, what it shows, what it reads and writes. Enough for a developer or a language model
to rebuild it without its code. How the frame mounts it and its records: [INTEGRATION.md](INTEGRATION.md). Why each rule is so, with
its date and its history: [DECISIONS.md](DECISIONS.md).

**Files.** Pure, without page or storage: `model.js` (`window.FuelModel`, the quote), `levels.js` (`window.FuelLevels`, the level
decision and the climb instructions), `performance_model.js` (`FlightPerfModel`, the calibrated flight mechanics of V2, unchanged),
`winds.js` (winds aloft at a level), `weather.js` (METAR and TAF read), `progress.js` (a started flight's timeline and the vertical
path). The screen: `module.js` (`meta`, `mount`, `unmount`), with `procedures.js` (the procedure card) and its texts
`procedures_texts.js`, `proc_read.js` (the reading of an aerodrome's procedures on demand: its button, its words, its refusals, one reading at a time on the device — shared with the Map's aerodrome card, SOG-0948), `adnames.js` (aerodrome names and their completion), `routecomplete.js` (the route field's completion) and
`suggest.js` (the one completion list of both). Shared with other modules, in `frame/lib/`: `procedures.js` (procedure rules),
`route_text.js` and `route_model.js` (the route text and the route read from it), `routing.js` (airways), `wind.js`, `adnames.js`,
`fms.js`, `current_flight.js` and `flight_path.js`. The sheets' pure code is aerodb's (`aircraft().lib`).

**Cases.** Each rule names the case of `tests/v3` that checks it (area F, `tests/v3/cases/fuel.py`), or says « no case » when none
does; a rule with neither a case nor code is not a rule here but a debt in DECISIONS. Invariant 6 always wins.

## 1. Purpose

The Pilot application's fuel and flight level tool: one aircraft, one route, one level; the fuel quote (taxi, trip with climb,
cruise and descent, contingency, reserve, block), the time and the top of descent; the level decision chart and the climb
instructions; the procedures of the route; the start of the flight and its progress. Phone first: one column, one step at a time
with a sticky result (§ 9; F1, F2, F4).

## 2. Inputs of the quote

- **Sheet**: the aircraft's performance sheet (V2 profile format, `flight-performance-db/v1`), normalised: `unit` (kg or lb, the unit
  of every fuel quantity of the sheet), `cruise` { `tasKt`, `fuelFlowPerHour`, `rpmNominal`, `refAltFt`, `ceilingFt` }, `climb` and
  `descent` { `iasKt`, `tasKt`, `rateFpm`, `fuelFlowPerHour`, `rpmNominal` }, `taxi` { `fuelFlowPerHour` }, `reserveFuelFlowPerHour`,
  `tod` { `gradientFtPerNm` (300), `bufferNm` (5) } (kept on the sheet, drives nothing since SOG-0927, Q-0383), `rpmFuelCurve` [{ `rpm`, `altFt`, `fuelFlowMin`, `fuelFlowPerHour`,
  `fuelFlowMax` }] (a row without nominal flow reads as the middle of its range, (min + max) / 2, and a bound alone stands for the
  nominal: one function, `FlightPerfModel.flowRange` in performance_model.js, called by mapAt, `interpRange` and `rpmRows`; K2882), `airframe` (aeroplane, helicopter, gyroplane, glider, balloon, airship), `propulsion` (piston, turboprop,
  turboshaft, jet, electric, none, other), `typicalWindKt`, `maxCrosswindKt`. An empty `airframe` or `propulsion` means « as the ICAO
  base says » (`catalogFacts`); the model reads `propulsion` first (turboshaft counts as turboprop, electric as piston), then an old
  sheet's `engineType`, then the base and the cruise TAS (F80 quote bench, F10 sheets bench).
- **Flight**: distance (NM), level (ft; a level pinned on the chart wins over the plan's), true track, wind (direction and speed, or
  speed only, or nothing), taxi time, reserve time (min), contingency (% of the trip), take-off mass (sheet unit, optional), ISA
  deviation (°C) (F80). The reserve time and the contingency are the pilot's value when he typed or kept one (`settings.reserveMin`,
  `settings.contingencyPct`, absent from the defaults: « never set » is the absence of the key, see § 3 bis), plus the supplement of this
  flight (`extraFuel`, sheet unit) and `contingencyMinHoldMin` (5; 0 for the alternate's own trip) (F470–F473).
- **Type data** from aerodb (`aircraft()`): the EUROCONTROL record (`perf(code)`, its `simbrief` part), the cruise estimate
  (`estimate(codes)`), the engine class (`classify`); optionally a Poll-Schumann function (F80).
- **Entry for this flight**: a cruise fuel flow typed for this flight (sheet unit per hour), which replaces the sheet's (F80).

## 3. Rules of the quote

All checked by the quote and levels benches (F80) unless said.

- **Alternate fuel** (SOG-0225, 10 Nov 2026; user: « OUI »; rule validated by the ergonomist): the block is taxi + trip + contingency +
  **alternate** + final reserve. SOG-0399 (17 Nov 2026): the alternate is three parts — the GO-AROUND at the destination (flat
  minutes at the climb flow of the quote), the LEG, the APPROACH at the alternate (flat minutes at the holding flow, the final
  reserve's: `reserveFuelFlowPerHour`, else 65 % of the cruise flow); the flat minutes are the sheet's `alternate.goAroundMin` and
  `alternate.approachMin` (0 to 60), else `ALTN_GOAROUND_MIN` = 5 and `ALTN_APPROACH_MIN` = 10 (Q-0076 pending), said « forfait ».
  Leg distance: the straight line (rhumb line, the rule of a direct) arrival → alternate (aerodb's positions, read once per pair). The sheet's
  `alternate.fuelFlowPerHour` and `alternate.tasKt`: time = distance / (TAS + wind component on the axis), fuel = time × that flow
  (« moyenne de la fiche »); else the model of the trip on that distance (« montée, croisière, descente calculées ») at min(cruise level, ceiling, distance ×
  100 ft on the semicircular FL of the course — odd eastbound, even westbound —, FL050 at least), without taxi, contingency nor reserve.
  Wind: the last one read on the route (the forecast profile nearest the arrival, at the alternate's level), else the flight's, else
  nil, said « vent inconnu ». The quote's detail says the three parts, then the total « Dégagement LFRN » (« Remise des gaz à LFST :
  5 min au débit de montée, forfait », « Trajet LFST → LFRN · 372 NM · FL270 · montée, croisière, descente calculées · vent
  inconnu », « Approche à LFRN : 10 min au débit d'attente, forfait »); no alternate entered: « Dégagement : aucun terrain saisi »,
  nothing added; no position: « … position inconnue, non compté ». F138, F246.

- **Cruise fuel flow and TAS** (`cruiseSource`): the entry for this flight (« Débit de croisière de ce vol », typed in the unit of
  the quote and labelled with it, « lb/h »; kept in kg/h in `pilot/<trigram>/fuel.json` `entries`, converted by
  `frame/lib/fuel_units.js`; SOG-0059, F99); else the sheet (its RPM table at the cruise RPM and the
  plan's level, else its cruise flow); else, in this order, Poll-Schumann, SimBrief (approximate unless its accuracy is « high »),
  the estimate (approximate). TAS: sheet, EUROCONTROL, SimBrief (speed, else Mach at the level), estimate; else ABSENT (`tas` and `tasKind` null: the ergonomist,
  14 Dec 2026, no speed invented — the 300 kt by default was sent outside in item 15; F445). The source and
  whether it is approximate are part of the answer. When the flow comes from the RPM table, `used` says what it read (SOG-0028):
  the two rpm rows around the cruise rpm (one beyond the table or on a row) and, when the table has two altitudes or more, the two
  curves around the level (one beyond them), by the rule of `FlightPerfModel.mapAt`, which is unchanged; the line « Croisière » ends
  with it: « table régime / débit de la fiche (2400 rpm entre 2300 et 2500 rpm, entre les courbes de 4000 et 8000 ft) » (F96).
  The table is read only when it frames the phase's rpm (`tableAt`, SOG-0053): two rows with a flow around it, or one row at it;
  a table with a single row with a flow, an rpm beyond its rows or another power reference (N1 % rows against an rpm) is never
  stretched, and the flow typed for the phase (`cruise.fuelFlowPerHour`, the climb's…) applies (F97). The TAS of the rows
  (`tasKt`, SOG-0028 (4)) is read by the same rule and wins over `cruise.tasKt` (source « map »), and the performance model takes it
  (`modelSheet`); without framing rows with a TAS, `cruise.tasKt` as before (F102).
- **Model sheet** (`modelSheet`): the sheet with its cruise completed by the retained flow and TAS when it lacks them or an entry
  replaces them, its climb (IAS, rate) and descent (rate, IAS) completed by the EUROCONTROL record when it lacks them. Never written.
- **Performance model**: `FlightPerfModel.create(modelSheet, { db, dIsa, apd })`; none when the cruise TAS or flow is missing (the
  quote then uses the sheet's constant values).
- **Climb**: the model's climb to min(level, ceiling) — the chosen climb law when it reaches the level, else the profile climb, said —
  else level ÷ climb rate (1,200 ft/min), its distance at the climb TAS: the sheet's `climb.tasKt`; else its IAS (`climb.iasKt`)
  converted to a TAS at the mean altitude of the climb (half the level); else 220 kt. A step up climbs at that TAS.
- **Descent**: level ÷ descent rate (1,500 ft/min), its distance at the descent TAS: the sheet's `descent.tasKt`; else its IAS
  (`descent.iasKt`, the sheet's or the one the EUROCONTROL APD sheet fills) converted to a TAS at the mean altitude of the descent (half
  the last level: 250 kt IAS from FL260 is 305 kt TAS); else 250 kt (SOG-0927, suite 1, 12 Dec 2026). The speed changes the distance
  only: the time and the fuel of the descent are the rate's.
- **Defaults and conversion** (SOG-0927, 12 Dec 2026): the rates and speeds above when the sheet gives none are the frame's
  `VERTICAL_DEFAULTS` (`frame/lib/vertical_path.js`), never a copy; the climb and the descent convert an IAS by ONE function, the
  performance model's (`FlightPerfModel.tasOf`: IAS ÷ √σ, standard atmosphere, no compressibility). The frame's `tasFromIas` (with
  compressibility, 3 % lower at FL250) is not used until the ergonomist decides: it would move the TAS, hence the fuel, of every type.
- **Cruise**: the distance less the climb and descent distances (never negative), at the model's TAS and flow at the level (else the
  retained ones); ground speed = TAS + wind component, never under 80 kt.
- **Phase flows**: climb = the RPM table at the climb RPM and half the level, else the sheet's climb flow, else the cruise flow;
  descent likewise, else 45 % of the cruise flow; taxi = the sheet's taxi flow, else 25 % of the cruise flow; reserve = the sheet's
  reserve flow, else 65 % of the cruise flow.
- **Wind**: direction and speed known → its component on the track (positive = tailwind); else a range ± the speed (speed known) or ±
  the sheet's typical wind (25 kt): the block is then a range, low and high.
- **Steps** (`steps: [{ nm, ft }]`): the flight leaves at the plan's level; at nm NM from departure the level becomes ft. A change
  costs a climb (the difference of two model climbs, else the sheet's rate at the climb TAS) or a descent (descent rate and TAS); the
  cruise is split into legs, each at the model's TAS and flow at its level, shortened by the climb (first leg), the change (next
  legs) and the descent (last leg). The descent and the TOD start from the last level. A step at the same level, at 0 or beyond the
  arrival changes nothing; without steps the quote is the single-level one. The screen gives the intermediate points' `alt_ft` at
  their cumulated distance (scaled to a typed distance).
- **Level decision = the quote**: each holdable level of the decision curve (below the ceiling, not extrapolated) takes the trip fuel
  and time of `quote` at that level (same climb law, cruise legs and descent), with the forecast wind at that level when the real
  weather is on (`aloftMeanAt`), else the quote's wind. Every level, the plan's included, is a **flat flight at that level**
  (`steps: null`): no point of the curve is computed differently from its neighbours. **The plan's real quote is its own marker**: at
  the plan's level, the quote with the route's steps and the plan's wind, a diamond on each curve (smaller when the route has no
  steps) and a legend line (« Plan: FL160, 856 kg, 0:54 »); `FuelLevels.requoteSeries(D, quoteAt, { h, quote })` (pure) rewrites the
  series and gives `D.plan = { h, fuel, minutes, stepped }`. Least fuel and fastest are the minima of the flat series (the « Use
  FLxxx » buttons follow them); the result bar keeps the plan's real quote. Beyond the ceiling the model's extension stays (dotted).
- **Totals**: trip = climb + cruise + steps + descent; contingency = the greater of trip × % and 5 min at the holding flow (§ 3 bis); block =
  taxi + trip + contingency + reserve + supplement (the alternate's fuel is added to the block by the screen, after these).
- **The label of the TOD tile** (the ergonomist, 1 Jan 2027; case K3783): « TOD → LFXD », the code of the arrival — one form in the four languages, which says from where the distance is counted (`todTile(arr, q, long, short)` of `plan_points_view.js`; the range is read in the quote, never in the text drawn). « TOD avant l'arrivée », named so in the paragraphs below, is now only the title of the tile and the label of a flight without an arrival code: in the row of three tiles it was cut (26 px at 390 in Spanish, 11 px at 360 in French). Known, not treated: in landscape at 568 wide, a very large range cuts « TOD » by 18 to 36 px.
- **Time and TOD**: time = climb + cruise + steps + descent minutes; TOD = the descent the fuel counts, `descent.nm` = descent TAS ×
  last level ÷ descent rate (the sheet's, else 1 500 ft/min; the TAS as under « Descent »). ONE descent (SOG-0927, Q-0383 decided by the user, 12 Dec 2026,
  « Calcul carbu. »): the tile « TOD avant l'arrivée », `profile.todNm`, the TOD mark of the cut and the winds of the route read it; the
  sheet's `tod` gradient and buffer (V2's « pente + marge ») no longer drive any descent.
  Since SOG-1033 (the ergonomist, 1 Jan 2027) what the screens SHOW is the point of the line: `verticalPlan` reads the TOC and the TOD on the path
  the procedures' constraints bend, and `planPoints` gives them to the tile « TOD avant l'arrivée », the line TOC / TOD of the brief, the Map, the
  navlog and Atmosphère (K3728, K3729, K3737). The quote still counts the sheet's climb and descent; when a constraint moves them, a line under
  the source of the result says so: « montée comptée sans les contraintes du départ », « descente comptée sans les contraintes de l'arrivée »
  (none without a constraint). The fuel that follows the constrained path is SOG-1036.
  **The fuel on the constrained path** (SOG-1036, the ergonomist, 1 Jan 2027: « là où une valeur manque, le devis prend le côté qui consomme le plus ET le
  dit ; jamais une valeur inventée » ; « je ne veux pas d'un devis et d'un trait qui racontent deux vols »). The call (Features, K3810): `quoteCalc`
  (quote_calc.js) takes the points of the line (those of `vPlanOf`), makes the quote q0, reads `levelOffsOf(verticalPlan(points, q0), q0, distance)`
  and, when it is not null, makes the quote of the plan again with `levelOffs` (the series of levels, the alternate and the proposed routes never
  take it); the constraints of the points are in the signature (`consKey`). The level-offs counted are written with the quote (`quote.levelOffs`,
  `{ dep, arr }`); **after the start** (F16, V3 spec 10.20) the quote reads them back (`offsOf(flight.quote)`, untrusted: six a side at most, finite) instead of
  the line, and they are the signature: a procedure changed in flight rewrites the legs, the line and `legsAt`, never block, trip or minutes (case K3838).
  `profile.tocNm` / `todNm` then stay those of the departure quote, while `profile.marks` follow the new line. `profile.tocNm` / `todNm` are then `levelOffs.tocNm` / `todNm`, those of the
  line; the planned times (progress.js) fly the departure level-off after the climb and the arrival one before the descent. The source line of the
  result says « palier du départ compté au débit de montée » (a departure row `by: 'climbFlow'`) and « palier de l'arrivée compté au débit de
  croisière » (an arrival row), joined by « · », in place of the two lines above, which stay only for a moved side that counts nothing (`offShort`). One vertical path, `verticalPlan`: under a SID ceiling it climbs gently to the
  point of the ceiling then at the slope of the model, under a STAR constraint it leaves the cruise earlier — it draws no level-off, it moves the TOC and
  the TOD. What it adds to the flight of the quote is therefore a LEVEL-OFF: `levelOffsOf(plan, quote, distance)` (level_offs.js, pure) reads its length on
  the mark of the path (what the TOC, or the TOD, is moved by) and its altitude on the gentle leg (the ceiling; the constraint of the arrival), and gives
  `{ dep: [{ ft, nm }], arr: [{ ft, nm }] }`, or null when no mark is moved. `FuelModel.quote` takes it as `levelOffs` and counts: a departure level-off at
  the CLIMB indicated speed of the sheet (an interrupted climb, not a cruise; no 250 kt rule of ours), at the flow the performance model gives at that speed
  with the throttle reduced to hold level, climb setting included (`by: 'model'`); without a model, without a climb indicated speed, or when the model
  says the level is not held at that speed (more than 50 ft/min off): the climb flow of the sheet during the time of the level-off (`by: 'climbFlow'`, which
  the quote says: « palier du départ compté au débit de montée »); an arrival level-off at the cruise of the model at that altitude, else of the source
  (`by: 'source'`; « palier de l'arrivée compté au débit de croisière »). Still air, like the climb and the descent; no mass correction. The cruise of the
  first level, and of the last, is shortened by as much; the level-offs are in the trip (so before the contingency), in both bounds of a wind range, and in
  the minutes. The quote gives `levelOffs { dep, arr: { nm, min, fuel, rows }, tocNm, todNm }` — its TOC and its TOD, those of the path — and keeps `climb`
  and `descent` as the unconstrained base, the one the path is built from (the path of the quote that counts them is the same path). Rows are bounded (an
  altitude above 0, more than 0.05 NM, six a side); level-offs that do not fit in the cruise are not counted at all and the quote says `offShort`. Without
  a constraint the quote is the one of before, to the byte. The mass along the flight (`burnProfile` of mass.js) burns the departure level-off with the climb, up to the TOC of the path, before the
  first cruise portion (K3815). Not in this lot: a SID ceiling placed after the TOC, which the path treats as a descent
  constraint (SOG-1044, the frame's); the wind and the mass in climb and descent. Cases K3803 (the guard), K3804 (no model, by hand), K3805 (the model),
  K3806 (read on the path).
- **No fuel flow known**: the quote says so (`hasFuel` false) instead of a misleading zero.

### 3.1 Masses (`modules/fuel/mass.js`, `mass_view.js`; cases F450 to F455; the load block: `load.js`, `load_view.js`, `load_ctl.js`, cases F456 to F459)

The aircraft mass enters the quote only when it can be computed; otherwise the quote is exactly `FuelModel.quote` (same JSON, no key added).

- **Inputs** (`input.mass`, pure): `limits` (read from the catalogues already on the device, no new read: `apd.simbrief` { `oewKg`, `mtowKg`,
  `mzfwKg`, `mlwKg`, `maxFuelKg` }, `apd.takeoff.mtowKg` (EUROCONTROL), `apd.airframedb` { `emptyKg`, `mtowKg` }; each limit carries its source,
  SimBrief first; an unknown limit is null and its check is not made), `passengers` (count), `cargoKg`, optional `loadedFuel` (the fuel the pilot
  carries, sheet unit). Load = `cargoKg` + `passengers` × `PAX_KG` (100 kg, a flat allowance « forfait »). The screen feeds it from the « Chargement »
  block (§ 3.1 « Load block »): passengers chosen, else the mission's (`S.mload`), else 0 — the load is explicit as soon as the step shows the
  sliders, so 0 passengers is a load of 0 and the masses ARE computed (and the flow corrected) for a type with an empty mass; a type without one
  keeps today's quote exactly.
- **Status**: no empty mass of the type: `noEmpty` (« Masse à vide du type inconnue : masses non calculées »); no load given: `noLoad`;
  in both nothing is calculated and the quote is today's.
- **Masses** (kg): zero-fuel = empty + load; ramp = zero-fuel + fuel on board; take-off = ramp − taxi; landing = take-off − trip. Fuel on board
  = `loadedFuel` when given, else the block required (alternate included). Checks, each only when its limit is known: zero-fuel > MZFW,
  take-off > MTOW, landing > MLW, fuel on board > maximum fuel. Flags for the screen: `short` (loaded fuel < block required), `overCapacity`
  (loaded fuel or block required > maximum fuel, else the sheet's usable fuel), and the four `over` flags. Nothing blocks.
- **Flow by mass**: the reference mass is (MZFW + MTOW) / 2 (where the sheet's flows are true), both known, else no correction and the cruise
  line says « débit non corrigé de la masse : masses limites du type inconnues » (or « modèle de performances absent »). Drag(m) / drag(ref)
  = p + i·(m / ref)², x = Ve / `veMd`, i = 1 / (1 + x⁴), p = x⁴ / (1 + x⁴), Ve = TAS × √σ at the portion's level (`perf.atm`); the flow is taken
  proportional to drag. Each cruise portion (per level, and per leg when the wind is read per leg) takes the factor at the mass of its middle
  (take-off − fuel burnt before it, from the previous pass). The final reserve takes the holding factor at the landing mass (x = 1: 0.5 + 0.5 r²), and so does the
  alternate's approach allowance. The quote is iterated to a fixed point (`FuelMass.quote`, 3 passes at most, stop under 0.1 % of the block) around
  `FuelModel.quote`, through its optional input `massFx` ({ `cruise(seg)`, `reserve` }); without it model.js follows today's path.
  Level curve: each level takes the same iteration (the alternate is not counted there: `massExtra: 0`).
- **Known limits**: climb and descent are NOT corrected (their time and fuel stay the sheet's); the alternate's own flight is not corrected;
  holds on zone keep their flow; a mass that changes in flight (drop, scooping, refuelling) is not modelled; no balance (centre of gravity).
- **Screen**: the detail's « Masses » block (four lines, « 61 200 kg / 62 500 kg max » when the limit is known, « limites : SimBrief », the
  unknown limits said), the correction on the cruise line (« +6 % au départ, −4 % à l'arrivée »), amber warnings under the tiles, each naming
  what it compares (the old « Landing mass above MTOW » compared the take-off mass).

**Load block** (`load.js` pure `window.FuelLoad`; `load_view.js` texts in four languages, HTML, in-place update; `load_ctl.js` the gestures;
23 Dec 2026, mock-up `maquette/chargement.html` validated by the user, cases F456 to F459):

- **Two sliders on step 1**, between the line « Croisière : … » and the row Famille / Série: **Passagers** and **Emport de carburant**, each
  with a value box (numeric keyboard) kept in step with the slider, a sentence under the track and the maximum at its right. The step's
  block is its own container: from 440 px of width one row per slider (label 150 px, track, value box 138 px; the sentence under track and
  box), below it the phone layout (label and box, track, sentence).
- **Passengers**: 0 to floor((MZFW − empty mass − mission cargo) / `PAX_KG`) + 20 % (the right of the sentence says « 82 au plus », the number that
  fits; never « sièges »: there is no seat count in the data); MZFW or empty mass unknown: 0 to 20 and « Masse maximale sans carburant inconnue » (the maximum zero-fuel mass, never the acronym on this screen);
  no empty mass: the sentence says « Masse à vide du type inconnue : masses non calculées » (the count is still kept). The mission's passenger
  count is the starting value until the pilot moves it; its cargo is a fixed line « Fret de la mission : 1 200 kg » when not zero.
- **Fuel carried** (`loadedFuel`): by default it FOLLOWS the quote (« Suit le devis : 4 350 kg. », nothing passed to `FuelMass`); moving the slider
  or typing makes it manual; « Revenir au devis » gives it back. A tick on the track marks the quote. The slider stops at the capacity
  (the smaller of `limits.maxFuel` and the sheet's `usableFuel`, whichever are known); neither known: no slider, only the box, « capacité inconnue », no capacity check. Step 50 above 2 000 of
  capacity (in the display unit, kg or lb), 10 up to 200, 1 under 200; the top of the track is the capacity itself.
- **A typed value beyond the bound is KEPT, marked, never silently brought back** (ergonomist, 23 Dec 2026): the box accepts up to 999 passengers whatever the
  track; a typed 500 stays 500, the thumb sits at the end of the track and the red sentence says the overflow (« Masse sans carburant dépassée de … : 15 au
  plus. »). A typed fuel above the capacity stays as typed in the box, the slider and the fuel row are red with « Au-delà de la capacité : 9 000 kg au plus (le
  devis retient la capacité). »; the quote takes at most the capacity (`massIn` of `module.js`) and says so. A slider can never go beyond its end.
- **Colours, never alone** (each red carries its sentence): the passengers slider is red when the zero-fuel mass exceeds the MZFW (« Masse sans
  carburant dépassée de … : 80 au plus. »); the fuel slider is red when it is below the quote (« Sous le devis : il manque … »; with the tanks full:
  « Réservoirs pleins : il manque … ») or when it makes the take-off mass exceed the MTOW or the landing mass the MLW and the zero-fuel mass is within its
  limit (« Masse au décollage dépassée de … »). When the quote needs more than the capacity the RESULT BAR turns red (border, figure) with « Le devis
  dépasse la capacité : 9 400 kg pour 9 000 kg utilisables. » (`data-overcap`, `data-capline`). The old amber line « hors d'autonomie » (SOG-0737) is **gone**: two sentences for one fact are refused, the red capacity
  sentence says it (case F363 reads it). Where the two could differ (a type whose maximum fuel is above the usable fuel of the sheet) the capacity is the
  smaller of the two, the figure the sentence compares; `autonomy.js` stays as pure code but the screen no longer draws its line.
- **Gestures**: while dragging (`input`) the value box, colour, sentence and the result bar are redrawn from a quote recomputed at most once per
  animation frame, the block itself is never rebuilt (the thumb keeps the finger; an unchanged DOM value is not rewritten) and the flight's profile and
  quote are not written; at the gesture's end (`change`, slider or box) the value is kept and written. The result bar's live region (`[data-res]`,
  `aria-live`) is set `off` for the whole drag and back to `polite` at `change` (or at the validation of a typed value): a screen reader announces the quote once,
  at the release, never a step at a time. The thumb's touch target is the height of the input itself (`--sog-touch`, 44 px; on a coarse pointer at least 44 px
  even in the compact density), not the 8 px track that is drawn.
- **Storage**: `passengers` and `fuelKg` (null: follows the quote) are kept in `settings.load` of `pilot/<trigram>/fuel.json` (the pilot's quote
  settings, synchronised between his devices), written at the gesture's end. They belong to the FLIGHT, not to the sheet: « Nouveau vol » clears both; another
  aircraft keeps the passengers and gives the fuel back to the quote. **Known limit**: the current flight record (`current_flight.json`) cannot take
  the keys without adding them to `FUEL_FIELDS` of `frame/lib/current_flight.js` (frame file), so they are the pilot's, not the flight's, for the
  other readers (the Map, the report) and another device with another flight shows these values until « Nouveau vol ».

## 3 bis. Fuel lines that are only rules (`policy.js`, `window.FuelPolicy`; 23 Dec 2026, cases F470–F479)

Pure rules, called by `model.js` `quote` (contingency, supplement) and by `module.js` `compute` (`inputsOf`: reserve, percentage, supplement); the
sentences are `policy_view.js` (four languages). The detail of the quote says, on each line, which rule applied.

- **Contingency never under 5 min of holding**: contingency = max(% × trip, `CONTINGENCY_MIN_HOLD_MIN` (5) min × the holding flow), the holding
  flow being the final reserve's (`reserveFuelFlowPerHour`, else 65 % of the cruise flow). The quote returns `contingencyRule` (`pct` | `hold`,
  `pct` at equality), `contingencyPctFuel` and `contingencyHoldFuel` (what each rule gives, so the line can say what the other would). Line:
  « Réserve de route : 5 % de l'étape » (« … (fiche) » when the percentage is the sheet's) or « Réserve de route : 5 min d'attente (minimum ;
  5 % de l'étape donnerait 12 kg) ». Each end of the wind range has its own trip, so its own rule. It moves the block of short flights ON PURPOSE
  (a 40 NM piston flight: the contingency goes from 0,6 to 1,9 kg); a flight whose percentage is above the minimum is not moved. The trip of
  the alternate (`altnCost`) asks for no minimum (`contingencyMinHoldMin: 0`) and no supplement.
- **Final reserve by engine when the pilot set nothing**: `reserveMinOf({ set, kind })`: the pilot's value (typed or kept in `fuel.json`, 0
  included), else 45 min for a piston (`kind`: the performance model's `perf.kind`, else the sheet's `propulsion`, `engineType`; turboshaft
  counts as turboprop, electric as piston) and 30 min for a jet or a turboprop; an unknown class keeps 30 min and says « moteur non renseigné ».
  « Never set » is the absence of the key: `settings` no longer carries `reserveMin` and `contingencyPct` in its defaults, and a field the
  pilot empties deletes its key (the field then shows the value the quote takes as its placeholder). A `fuel.json` written by an older version
  holds `reserveMin: 30`: it is the pilot's value, nothing rewrites it. Line: « Réserve finale : 45 min (moteur à pistons) » / « 30 min (turbine) »
  / « 40 min (votre réglage) ».
- **Contingency percentage default**: the pilot's, else the sheet's `contingencyPercent` when positive (0 is a Little Navmap file's default, not
  a choice), else 5 %.
- **Supplement** (one field: a single pilot is both operator and captain): `settings.extras[sheet.id]`, kg, typed in the unit of the quote and
  converted like « débit de ce vol » (`frame/lib/fuel_units.js`; 0 = none, even when the sheet carries one; empty = the sheet's). Default: the
  sheet's `extraFuel` in the sheet's unit (kg or lb; a sheet in volume is not converted: no supplement, no invented density). Added to the block
  after the final reserve (and to both ends of the range), shown as its own line « Supplément (de la fiche) » / « (saisi pour ce vol) » only when
  not zero; the field says its source under it, in the field's column (« 25 kg · de la fiche »; placed by an inline style until Frame's `.f-field-say` of the ANON lot lands, then that class, no twin class here; the field stays centred on its label, the sentence lengthens the cell downwards only: F105, F499). V2 stored `taxiFuel`, `reserveFuel`, `contingencyPercent` and
  `extraFuel` (Little Navmap `lnmperf`, SimBrief, CSV import and export) and its `calculate` read none of them: taxi was minutes × the taxi flow,
  the reserve minutes × the holding flow, the percentage the page field; V3 reads `contingencyPercent` and `extraFuel` only. `taxiFuel` and
  `reserveFuel` stay unread (a flat quantity would fight minutes × flow).
- **Repères** (`FuelPolicy.reperes(q)`, drawn at the foot of the detail): minimum fuel at take-off = block − taxi; fuel expected at landing =
  block − taxi − trip; minimum fuel for the diversion at destination = alternate + final reserve (« sans dégagement : la réserve finale » without
  one; an alternate whose fuel is unknown is not counted and the line says so). Wind unknown (a range of blocks): the cautious reading, the HIGH
  end for take-off and the smaller of the two ends' block − taxi − trip for landing, the line saying « vent inconnu : borne haute / basse ».

## 4. The current flight shared with the Map

A record `pilot/<trigram>/current_flight.json` (merge rule `record`: the newest `updated_at` wins) holds the flight the Pilot
application works on; its schema is [INTEGRATION.md](INTEGRATION.md) § 3. Read at mount; written with every field kept (read again,
own fields changed, the whole record written with a new `updated_at`), after a quiet time of 300 ms (F80 current flight bench, F7
mount race, F36 one write per series of choices). A change written elsewhere (the Map, another device) redraws the screen when no
field has the focus (no case).

**Fuel writes only what it changed** (29 Dec 2026, `flight_write.js`, case F518). The route and the level followed this rule already (R-F4,
`CF.changesOf`, F88); every other field of `CF.FUEL_FIELDS` was written back from Fuel's copy, so a write that was waiting (300 ms, a mere
recalculation) and left just after a gesture of another screen brought back the state of before: the mission left by the cross of the Map came
back (SOG-0251, D184 red now and then), `onFlight` seeing Fuel's own write and stopping. Now `baseOf(rec)` keeps, beside the route and the
level, a print of each other field of the record as read or written (set at mount, at each outside write taken, after each write), and
`recordOf(cur, flight, base)` puts on the record read just before only the fields whose copy differs from that base. A field Fuel did not
change keeps what another screen wrote; the chip of the mission is redrawn when a write of Fuel takes a removal from the record. A key absent
from Fuel's copy is left as it is in the record, as before. Without a record (K2924), the base is Fuel's empty flight: its empty fields are not
« changed » and are not written over the flight another screen writes next — a first record holds only what Fuel was given or computed. **The write is conditional** (D184, second cause; cases F519 on the page, F520 pure). The put of another writer takes time: a read of Fuel
made meanwhile still gave the flight of before, base and record agreeing in the error, and Fuel's put — landing after the other's — put the
mission back. `writeFlight` now goes through `FW.write`, over Frame's `CF.rewrite` and `put(…, { expect })`: read, `recordOf` on the record
read and the SAME base, a put refused if the record changed since the read, then read again and recomputed, three tries. Fuel's copy, its
base and the chip change only after an accepted write (`FW.adopt`: the record written, and on top what the copy changed since the old base —
a gesture made during the write is not lost); `s.writing` is marked before each put. Refused three times: nothing is written, the pilot's
entry stays in the copy and the write goes back in the queue (`saveFlight`), never a forced write.
**Known limit, unchanged**: an outside write taken by `onFlight` replaces the
other fields of Fuel's copy, an unwritten change of one of them included (only the route and the level are put back on top).

**`missionAs`** (SOG-0442, the ergonomist, 4 Dec 2026): the capacity in which the flight follows its mission, Frame's closed list
`CF.MISSION_AS` (`'mission'` | `'convoyage'` | `'ferry'`), read by `CF.missionAsOf` only (absent or out of the list: `'mission'`). Fuel
alone writes it, in the gesture that writes `mission` (« Préparer ce vol »), and empties it with it (« Nouveau vol »): F405. Until the
line of my assignment is read (Missions' `lineFor`, modules/missions SPEC § 6 bis), the door writes `'mission'`. **It never leaves the
suite**, any more than `mission`: no flight plan copied or filed (Eurocontrol, IVAO, VATSIM), no export (.fms, .pln), no link: F406.

**The two limits of the aircraft in `profile`** (SOG-0694, SOG-0674, the ergonomist, 24 Dec 2026): each under its own name, to the hundred
feet (`ceiling.js` `profileCeilings`, from `ceilingsOf`) — `declaredCeilingFt`, the ceiling the sheet declares (else the type's
EUROCONTROL ceiling); `climbLimitFt`, the climb limit the performance model calculates, ONLY when it stays lower than the declared one
once rounded. A key absent: no such limit. The unnamed lower value `ceilingFt` is no longer written. The Map draws the lower of the two
and names it with the rows `profCalc` / `profCeil` of `ceiling.js` (one source): F348, K2886.

**The reduced profile above the declared ceiling** (the ergonomist, 30 Dec 2026): no quote, so Fuel writes `{ overCeil: { levelFt, type },
declaredCeilingFt, climbLimitFt? }` (`ceiling.js` `reducedProfile`) — no path, marks, TOC / TOD nor rates. The Map draws the limits and the
requested level and says `overWords` (the sentence of the bar); the weather reads it as no profile. The brief and the nav plan never read
`current_flight.profile`: they read the quote, null above the ceiling — so no case of theirs: K3391.

## 5. Performance sheets

Fuel reads the sheets through aerodb, `aircraft().sheets` (`list`, `get`), and never writes them: the editor is the Maintenance
application's (`modules/aircraft/`, its SPEC § 4). aerodb stamps every changed field with its source and keeps the V2 mirror. Fuel's
Sheets screen is a read-only list (§ 9; F79), headed by the aircraft search of the step Flight (the same field, `aircraft().search`
and the same rows; a pick is the flight's aircraft, SOG-0060 (b), F103). **The current airline's fleet** (V3 spec § 10.38 step 1,
`FrameData.airline().fleet`, read at the mount and again on `frame-data-airline`; untrusted, bounded: registration 2–10 signs, type
2–4, 200 aircraft): the sheets of its types head the view (« Flotte de Alpha Air »), the other sheets in a folded « Autres fiches (n) »;
the aircraft search lists its registrations first (aerodb's row when the registry knows it, else a row made from the fleet: type and
the sheet of that type). An empty fleet, or no index of airlines: the view and the search of today (F106; F79, F103 without index). The sheets' pure code (formats read and written, completion, merge, ChatGPT) is
aerodb's `aircraft().lib` (§ 8; F10).

## 6. Invariants

1. The quote is a pure function of its inputs: same inputs, same quote, on every device (F80).
2. The module reads no data file but through the frame (`ctx.data`, `ctx.aerodb`, `ctx.weather`); type data comes from aerodb, never
   from `sia/base/` or `AircraftDB/` directly (no case: `meta.reads` declares `pilot/` and `cache/fuel/` only).
3. Fuel quantities are in the sheet's unit inside the model; speeds, altitudes and distances in kt, ft, NM (and ft/min) in the model,
   the current flight and the sheets. The displayed units are the screen's, both ways (display and typed input); a converted value
   is never written into a record (F3).
4. No estimated value is written into a sheet without a gesture of the pilot: Fuel writes no sheet at all (F79; the editor's own
   rule is checked in Maintenance, M8, M9).
5. ICAO and EUROCONTROL data never enter the repository: tests use invented sheets, points and procedures (no case: a rule of the
   repository and its security review).
6. These invariants win over any other rule of this document.

## 7. Level decision and climb instructions (`window.FuelLevels`)

All checked by the levels bench (F80).

- **Climb goals**: economical (`eco`, least fuel), best rate (`vy`), fast (`fast`, least time), the sheet's climb IAS (`prof`, full
  throttle at that IAS; `vy` when the sheet has no climb IAS) and manual (`man`: IAS and rate, or throttle at a fixed fraction).
  Manual settings start from the sheet's climb IAS and rate, bounded by the model: IAS from 0.8 to 2.6 × the minimum-drag speed
  (jets: 360 kt at most), rate up to the ground climb rate rounded up to 100 ft/min (200 at least); a rate at or above that bound
  means full throttle.
- **Decision series**: the whole trip (climb with the goal's law, cruise, descent) at every level, by 500 ft (1,000 ft when the
  ceiling is above 20,000 ft), up to 110 % of the ceiling; beyond the ceiling the series is extrapolated linearly from its last two
  valid points (marked extrapolated). Levels below 1,000 ft are not candidates. When the trip cannot be flown above some level under
  the ceiling (too short to climb, not enough thrust), the series stops there and keeps the reason. Answers: the least-fuel level
  and the fastest one.
- **Level curves**: the same trips for the normal and economical cruise modes by 500 ft, the wind range when the wind is unknown,
  the highest level reachable on the trip and why, the optimums, the sustainable cruises and the trip at the plan's level.
- **Climb instructions** to the plan's level (bounded to the ceiling, rounded to 100 ft): integrated by steps (half points, 100 to
  500 ft), read at the ground, 2,000 ft, 5,000 ft, 10,000 ft, then every 5,000 ft and at the level: throttle, RPM read in the engine
  map at that altitude (two rows at least), IAS, rate, fuel flow, Mach, cumulative time and fuel. A climb whose rate falls under
  20 ft/min is reported as not reaching the level.
- **Minimum distance** for a level: the climb distance plus the descent distance; none when the cruise cannot be held.

## 8. Performance sheets in pure code (aerodb's `aircraft().lib`)

Fuel's quote reads sheets made by this code; the code is aerodb's (`frame/aerodb/sheets.js`), its editor Maintenance's. Checked by
the sheets bench (F10).

- **Formats read**: the suite's performance CSV (simple and enriched: one row per aircraft, ranges such as « 800-900 lb/h » and RPM
  tables in a cell), JSON sheets or a sheets database (`flight-performance-db/v1`), Little Navmap `.lnmperf` (XML), a SimBrief OFP (the
  type's sheet from the OFP, and a calibration measured on its navlog: climb, cruise and descent durations, fuel, distances, rates), a
  ChatGPT reply whatever its shape (code fence or not, comments, trailing commas, units in values, keys in another case, nested
  objects). A number in a ChatGPT value is read by its form: commas between groups of three digits are thousands separators
  (« 2,400 », « 1,234.5 »); dots between groups of three followed by a decimal comma are the European form (« 2.400,5 »); otherwise
  a single comma is decimal (« 2,5 », « 0,850 »).
- **Written**: `.lnmperf`, refused with the list of empty fields when one is missing (Little Navmap needs them all).
- **Completed**: from the type's EUROCONTROL record (proposed values per field, never written without a gesture), SimBrief's type
  data, or another sheet of the same type (only the empty fields; fuel converted to the sheet's unit).
- **Merged sheet by sheet**: a sheet's date is the latest of its dates (update, import, SimBrief snapshot, calibration); the
  differences between two sheets are listed field by field and RPM row by RPM row; the pilot picks what to take.
- **ChatGPT**: the prompt for a type (model, variant, fleet, what is already known) and for the missing fields of several sheets, in
  the page language; the reply's keys checked against the schema of `perf_prompt.js` (Maintenance's).

## 9. Screens (`modules/fuel/module.js`)

An ES module for the frame (`meta`, `mount(el, ctx)`, `unmount()`); it loads the pure files once, with `import()`. Styles are scoped
to `[data-module="fuel"]`, built on the frame's tokens and classes; no global sheet. Two screens, switched by two buttons at the top:
**Quote** (fr « Devis », de « Berechnung », es « Cálculo »; the Plan below) and **Sheets** (F5).

- **Opening**: always on the Plan; the Sheets screen opens by its button or by `#fuel?view=sheets`; the last screen is neither kept
  nor read at mount (F1). « Nouveau vol » at the head empties the flight after a question (the aircraft kept), at the tap, wherever one
  is, back on the step Flight — the mission unlinked, the weather read, the proposed routes withdrawn from route_alts.json (the Map
  draws none), the route check and the unknown points (SOG-0194, F129, N14); tapped while the current flight is still being read (a
  new device's first synchronisation), it is never lost: the button turns busy at once (« Vol en cours de lecture… ») and the new
  flight is made as soon as the flight is read, its question asked then (F130); a new pair of
  aerodromes (one end moved more than 150 NM, or both ends changed) clears the old route, procedures and OFP (F86; DECISIONS 1 Nov). A new device never waits without end: its current flight is awaited a few seconds at most (said
  above the step), the aircraft registry likewise, then the screen is free (F84; DECISIONS 1 Nov 2026). The address may ask, once (`ctx.query.focus`, kept as `S.focus`): `route` (the Map's « Edit the route »,
  `#fuel?from=maps&focus=route`) opens step 2 with the route field focused; `arr` (the Map's « Change ») or `dep` opens the step that
  holds that side of the procedure card — step 2 before the start, step 5 after — and focuses its first list (F17); `mission` (SOG-0617: « Voir le vol en cours » of Missions, the note « Ouvrir », the line « Mission … en cours ») opens the pane of the mission chip once the flight is read, the step unchanged (N270). `mission=<id>`
  (the Missions module's « Préparer ce vol ») sets the flight of that mission (modules/missions SPEC § 4, case N4); its origin and
  destination are also known points of the flight at the mission's coordinates (`missionFlight` `depAt` / `arrAt`), so that a base
  unknown to the published base keeps its place in the plan and the distance comes from the plan (SOG-0193, N13: never « distance
  inconnue » with a route). An origin or a destination WITHOUT a code but with a position enters the route at its coordinate word, first or last, the aerodrome field staying empty (it takes a code only), and says once « {place} n’a pas de code : ni piste, ni procédures, ni météo pour ce terrain. »; one with neither code nor position says « {place} n’a ni code ni position : ce lieu n’est pas repris dans la route. »; the loading note names the ends by their code, else their name, never « ? → ? ». The places of the mission the pilot may see (`pilotView`, no drawer open at loading) keep their NAME: `route.names` { coordinate word → name } (60 at most, 60 signs, read bounded), set on `route.points` as `place` at each reading of the route (`markLocks`); the list of points shows the name in bold and the coordinate word under it — the coordinate stays what the plan files (SOG-0618, N259). The route taken holds only what the pilot may see: the points `pilotView` cites (without `route_order`, `missionFlight` gives every point of the mission, the key zone of a closed drawer included — never in the plan, N260). The mission's cruise speed is NOT applied (Fuel has no speed on the flight: the aircraft sheet's, with its fuel flow, makes the quote) and the loading note says so once: « Vitesse de la mission ({n} kt) non appliquée : le devis garde celle de l’appareil. » (the ergonomist's way (ii)). **The mission chip** (§ 10.47 b, SOG-0193 L2, N16): one component, `modules/fuel/mission_chip.js` (`chipHtml(tt, id, { open, action, away })`, its `CSS` without a module prefix, its texts `TX`), that the Map imports too for the head of its sheet (SOG-0617: its tap leads to `#fuel?focus=mission`); a flight that names a mission shows « Mission <ID> » in
  the head row; a tap opens the mission sheet in a pane over the step (risks first, « danger → parade », then the summary, the
  objectives, the teams, the zones each with « Sur la carte », the description folded), read with `loadMission` (the reader of the
  door: the registry's row, `MS.readMission`, the file untrusted), without leaving the step; the cross (44 px) or Escape closes it.
  On a computer the pane sits in Fuel's column (the Map beside stays free), on a phone at the bottom of the screen.
  **The imposed points** (§ 10.47 c, SOG-0193 L3, N24): the rendezvous, the target and a point or zone whose role says a source
  (« écopage simulé », « source d'eau »; `MS.lockedPoint`) are kept in `route.locks` (`{ id: their word of the text, coordinates to the
  minute; mid: their mission name; name }`, 60 at most); each reading of the route marks them `lock: 'mission'` (and `mission: <name>`)
  in `route.points` — the Map locks them in its Édition —; the list of points names them (« RDV-1 · imposé par la mission »), its
  up / down / remove are off for them; a text that loses one gets it back at the exit of the field, after the imposed point before it,
  said in a notification. The transit points stay the pilot's. « Nouveau vol » clears them with the route.
- **Writes**: the current flight after a quiet time (§ 4), **only on a gesture or when a result Fuel owns has changed** (SOG-0209, F132):
  a write that would change only `updated_at` / `by` is not made; the profile and the quote are compared with the last result THIS
  instance computed, never with the record another writer (another tab, another synchronised device) changed, so that two Fuel on one
  flight never answer each other; a quote not yet computed does not replace a written profile. Fuel is the only writer of the profile; the quote settings (`pilot/<trigram>/fuel.json`) likewise; never a sheet.
- **Phone**: no horizontal scroll at 375 px (wide tables scroll inside their block), the frame's 44 px targets, drawings redrawn at
  the width of their block (F4).

### 9.1 The Plan in five steps

A steps bar as in Report: **1 Flight**, **2 Route**, **3 Weather**, **4 Result** (fr « Résultat », de « Ergebnis », es « Resultado »),
**5 Departure** (F5). One step at a time when the module is narrow (under 900 px of module: `@container`; the bar shows the numbers
and the current step's name; « Next » under each step); all five one under the other when it is wide, without bar or « Next » (F4).
The sticky result (§ 9.6) stays under every step; a ✓ marks a filled step (aerodromes, aircraft and level; route resolved or typed;
weather read or wind given; fuel quoted; flight started). The step is kept in `cache/fuel/ui.json`. Everything recomputes live
(route → weather → quote; no « redo » button) (no case for the ✓ marks). « Show the map »: `#fuel?with=maps` from 980 px (the frame's
dual view), else `#maps?from=fuel`; hidden while the Map is beside Fuel (`ctx.layout.with === 'maps'`, followed through the frame's
`frame-layout` event) (no case).
**The message lines** (SOG-0924, time 1, 12 Dec 2026): the sentences the Plan writes under a field — Flight: the source of
the cruise (`src`), the points at another level (`lvlmix`), the ceiling (`lvlceil`), the explanation of « Auto » (`lvlwhy`, its
sentence in `[data-lvlmain]`, its reason in a fold) and its warning (`lvlwarn`), the date in the past (`pastdate`); Route: the NAT
tracks read (`natline`), the imposed passages (`rvia`), the verdict kept (`rkept`), the route to
recompute (`rstale`), the duration of the computation (`rtime`), the unknown points (`unres`), the far points, homonyms and jumps
(`rwarn`), a NAT track absent (`natwarn`), an airway not joined (`awywarn`), a long direct by compass (`rhumb`), the reading of the
route in plain words (`rrules`, `rsteps`: facts; `rspeeds`, `rstays`, `rhead`, `rnotund`, `runplaced`: reserves; each keeps
`data-rl`), the distance and true track (`rdist`, a fact, its sentence in `[data-rinfo]`, « Saisir à la main » its gesture); Weather:
the source of the winds (`windsrc`) — are TYPED LINES (`frame/lib/typed_lines.js`: a block, a reserve, a fact or a check), written by their
author in `S.lines` (`setLine`) and drawn by ONE function per group (`modules/fuel/plan_lines.js`, a `[data-lines-box]` box per group;
the Route box under the step's buttons « Calculer A → B » / « Contrôler » and the list of the itineraries, the buttons of the step in no
section; « Le calcul d’itinéraire demande le lanceur du poste » (`[data-rengnone]`) is the cause of those two buttons: it stays
under them, outside the box — the ergonomist, 12 Dec). A button that belongs to a line (« Recalculer », « Aligner les points sur le plan », « Copier le diagnostic », « Contrôler »
of the kept verdict, « Lire / Relire les routes NAT », « Saisir à la main ») is its GESTURE, at its right. Each line keeps its name as an attribute (`data-<key>`); a line without text is not drawn (no element); its
colour is its kind (a reserve amber, a block red: the verdict kept that says known rules broken, SOG-0787; the NAT line a reserve
when the tracks are not read or the reading failed), a fact and a check without colour; the block sorts them by kind (reserves, facts,
checks), whatever their order of writing. Time 2 regroups them under the route (reserves, distance, checks) with the ten retouches.

### 9.2 Step 1 — Flight

- **The aircraft first** (SOG-0131 (a), 11 Nov 2026; the user: « oui »): its block is right under the title of the step, before the
  aerodromes, the level and the family — nothing is computed without it. F146.

- **Theme and sub-theme** (SOG-0202 T2, V3 spec § 10.48): two lists under the date, optional (« — aucun — »), written with the flight
  as `theme` / `series` (`frame/lib/current_flight.js` FUEL_FIELDS); offered from the airline's themes (`themes.json` under
  `FrameData.airline().root`, else its kind: `mission_themes.js` `forAirline`), the flight's theme always kept; read again on
  `frame-airline`. A mission fills them (`applyMission`): its category migrated (`fromCategory`: « fret » → COMMERCIAL / CARGO), else
  its family (`mission.type`) and the series matching its subtype (`seriesFor`); another theme empties the sub-theme. N23.

- **« Auto » level** (SOG-0056, V3 spec § 10.37 D): a button in the level's row. It sets `level.auto`; after each quote the level
  is `FuelLevels.autoLevel(D, route.trackDeg, { minFt, maxFt })`: among the flyable levels of the series already quoted
  (`decisionSeries` + `requoteSeries`), those of the parity of the TRUE track (`FuelLevels.semiTrue`: 000–179 odd thousands, 180–359
  even), from FL030 (or the highest constraint of a chosen procedure,
  `route.constraints`, SOG-0003; never under the terrain, SOG-0653) to the sheet's ceiling (20 000 ft without one), the one that
  burns the least; within 2 % of fuel, the lower. **Checked by the route engine** (SOG-0908, the ergonomist, 11 Dec): that level is
  written AT ONCE and the line says « Vérification de la route à FL090… » (the level the engine is checking); while it computes, the
  « Auto » button is off, « Calcul du niveau en cours. » in its title and its name (`levelAutoRunning`; SOG-0659, the ergonomist, 14 Dec:
  a second tap starts nothing; F442); ONE `route/levels`
  request: that level first, then the other levels of the rule from the least to the most burning (seven at most), stopped at the
  first valid (`first_valid`); a level the screen cannot place — the track within 15° of 000°/180° (`AUTO_CUT_BAND`: the engine reads
  the parity on the MAGNETIC track, which it estimates; the page has no declination at a point), or above FL195, where the screen
  carries no table — enters whatever its parity, in the same order of the estimated fuel, and the search still stops at the first valid level
  (the ergonomist's three conditions, 11 Dec: strict order of the estimated fuel after `blind`, first valid, 7 searches at most in
  all): a level the engine then says « hors règle » keeps its suffix « — hors règle semi-circulaire ». A kept level whose route the
  engine could not check in full (verdict « non vérifiable », or `unverifiable_count` > 0) never says « avec une route valide »:
  line (a) ends « route non vérifiée en entier », and a line of its own in the warning tint (`[data-lvlwarn]`) says « Route vérifiée,
  sauf en {n} point(s) que le moteur ne sait pas contrôler : le validateur Eurocontrol peut la refuser. » ({n}: the engine's
  `unverifiable_count`, one undecided check at one place).
  SOG-0908 b: before searching, the page asks the engine the parity (`route/compute { action: 'parity' }`, one call per band of
  levels, no route search) and searches that family only — one search; a route the engine says « hors règle »: one more on the
  other family, the correction « parité lue sur la route magnétique »; `undecided`: the cheaper family first, the other only when it
  has no valid level without a warning — two searches at most. A launcher without the action: the search above. The level changes ONCE under the pilot's eyes: « Corrigé par le
  moteur de route : FL090 → FL110 (cause) », the cause from a closed list — « pas de route valide à FL090 », « règle RAD enfreinte à
  FL090 », « parité lue sur la route magnétique » — the engine's reason in the fold; then never by itself (the request's key holds
  the SET of possible levels, so a wind at the new level that reorders the series asks nothing) — except ONCE (SOG-1048 b, the ergonomist,
  2 Jan 2027): a search made while the curve compared levels on PROLONGED winds (above the highest level received, `seriesExt`) is made
  again when those winds are READ (the reading that brings 150 and 100 hPa), one more pose at most, said by the line « Auto » already
  has; `blind` is not written again, and it keeps the engine's parity of the first search (the same route: nothing is asked again and
  the parity sentence under the curve never blinks, the ergonomist, 2 Jan 2027) (`winds.js autoReread`, K3820). No valid level: the level stays,
  said. Without a launcher or on a failure: the level written, « route non vérifiée (cause) ». One line under the field says « auto · 1:02 » (the trip time), never on two lines, like an aerodrome's name under its field;
  « Auto » is a toggle stuck to the right of the field, in its row, and Level and Flight date share one row aligned on their top (the
  date's « (heure locale de l'appareil) » is left to its title on a narrow module, so both labels hold on one line; SOG-0056 refused at
  acceptance, F122, captures 390 and 1 280). The level
  follows the route, the aircraft and the wind source as long as `level.auto`; a typed level, or « Prendre FL… » of the level
  decision, turns it off; « Auto » turns it on again. Without a sheet (a type estimate) or a route, the button is disabled and its
  cause is written under the level row (`data-lvlwhy`), on screen, as well as in its title (SOG-0908, F422: a phone has no tooltip;
  the rule of the greyed button, SOG-0568). No new model: a filter over the series (F107).
  The incomplete sheet (the ergonomist, 14 Dec 2026, a defect seen by the user; F444): ONE function, `sheet_gaps.js` « ce qui manque à la
  fiche pour ce calcul », read by « Auto » (the fields the performance model refuses without, `FuelModel.perfGaps`) and by the quote (the cruise TAS and fuel flow).
  **A base of a PAST cycle raises no block (the user and the ergonomist, 31 Dec 2026; K3636, K3637)**: its data stay valid. AeroDB's state `stale`
  also covers a country asked and never built: that is a GAP, its block and its gesture stay. Only when every country of the station holds a cycle and
  one at least is past (`no_base.js` `pastCycleOnly`, from the publication and the coverage; TODO: the field AeroDB is to add) is it said by ONE
  floating note (`ctx.notify`, level `info`): the answer's own `text` and « Mettre à jour » — only with a launcher on this device (`proc_read.js` `launcherState` 'ok'; without, AeroDB's sentence says « sur un poste avec le lanceur » and the note has NO action, the ergonomist, 31 Dec 2026)
  (the word of Données), once per session (`sessionStorage`, key `sogFrame:oldbase`, value `{held}:{in force}`). The action opens `?app=maintenance#data`; below the
  Full level (3), where Data is closed to the device, it draws AeroDB's block at the top of the shown step instead. `autoBase: false` in
  `device/settings.json` (`readAutoBase` of `frame/lib/auto_base.js`, read from what the device holds; absent or anything else = ticked): nothing is said. `absent` keeps its block. The Map draws no block
  for such a base and says nothing more.
  **The missing base comes first** (the ergonomist, 15 Dec 2026, lot B; F447): while `AeroDB.baseAbsent()` answers (`no_base.js`, kept in
  `S.noBase`), `missing` says `base` and `say` says nothing; the card at the top speaks alone: no « Aucune fiche » under the level decision,
  no result bar. With a base, the sheet is the cause again (F443). The Sheets tab stays. A base built from the card (AeroDB's job ends,
  `aerodb:basestate` on window): Fuel reads `baseAbsent({ home })` again (`no_base.js` `watch`) and lets go of `S.noBase` without leaving the
  screen; the card keeps what AeroDB wrote in it (the ergonomist, 21 Dec 2026; K2249).
  Under its button, the card carries the line « Vous rejoignez une compagnie ? Commencez ici » of the welcome card (the ergonomist, 15 Dec 2026:
  it is on the validated mock-up): text and gesture are the help's (`ctx.help.joinLink`, a promise that loads the help), laid as they are,
  once, in both states (online; launcher without a base). K1743.
  No TAS read (F445): cruiseSource gives none and no reader falls back on a default — no quote (`quote()` returns null), « Auto » and the
  level decision say the phrase; the flight keeps `quote.nav` without times (`nav_plan.js` `navLegs` / `timeless`: each leg its distance
  and track, times and speeds null) and the cause (`sheet_gaps.js` `carry`: fields, labels, sheet), for the Map to say it with `sayRaw`;
  the alternate's weather, judged at the arrival time, says « Météo : non vérifiée — la fiche « … » n'a pas de … »; the ICAO message
  is not copied (« vitesse de croisière » missing, fpl.js). A sheet of one's own that lacks them: « Niveau automatique indisponible : la fiche
  « <nom> » n'a pas de <champ>. » (the name of the sheet: a sheet belongs to a type) / « Pas de devis : … », the fields by their labels of the sheet screen word for word (PROFILE_FIELDS
  translated by FIELD_TX), three at most then « et n autres », then « Compléter la fiche » (the editor of THAT sheet, `field=` the first
  one). No sheet (a type estimate): the phrase of today, then « Créer la fiche ».
  **The Route step without a base (the ergonomist, 23 Dec 2026; K2458, K2459)**: when AeroDB says `absent` (a launcher answers, no base) the Route step shows ONE cause — the block of the base (`no_base.js`, the node `[data-nobase]` moved there by `home()`) — and under it `[data-nobaseline]` « Sans base, le vol est compté en ligne droite de {dep} à {arr}. ». No « Aucune procédure de … » line (`noProcPaint` writes none), « Auto » and « Calculer A → B » greyed (`aria-disabled`, `data-nboff`, a touch does nothing), no second sentence on them; `watch()` follows `aerodb.on('state')`, so they light again with no reload. Never any free text of the launcher. **Added (K2463–K2465)**: « Contrôler » is greyed with the two others (the launcher engine reads the base: `rad/engine.py` `Nav.__init__`); the reserve « Points non vérifiés » is not written (and its heading goes if it was alone); the gesture « Créer / Compléter la fiche » exists once (aircraft line) — under the level the sentence « Auto : il faut une fiche… » has no link. **Straight line (K2466–K2468)**: « compté en ligne droite » is said only when the distance resolves (two points read or typed by hand), once: without a base the line of the step Route (no_base.js), with a base and no route the orange « Pas de route calculée » (fplDirectNotes; nothing without a base); an unresolved distance says « la route ne se résout pas encore » alone. **Note on a direct (K2469)**: « Un direct de {d} NM ; … Eurocontrol » is said by the notification of the copy (`fplDirectNotes(m, true)`), with or without a base; at the step Route without a base nothing of it (the line of the base alone).
  **The context of the route prepared ahead (route/warm, Optimisation, 30 Dec 2026, the relay's decision; K3492)**: `route_engine.js warm` sends `{ set: 'route', verb: 'warm', args: { date } }` (the `date` of route/compute and route/levels) without waiting, reads nothing of the answer and says nothing (a failure is silent); only to a launcher whose regen/verbs announces `route/warm`, once per departure and date for the life of the screen. Two triggers: the departure field LEFT on a readable code (never while typing), and the automatic level that will compute (Auto, departure, arrival, a sheet with its performance).
  **A computation that gives no route (the ergonomist, 23 Dec 2026, lot (d) of alpha 7; K2476–K2479)**: ONE place, the orange line of the step (`route_none.js`): « Pas de route trouvée : {cause}. Le vol est compté en ligne droite de {dep} à {arr}. » — « calculée » means not tried yet, « trouvée » tried without result. No sentence under « Calculer », no block « Pas de route calculée / Aucun itinéraire proposé. », never the launcher's English constant. The cause comes from the CODE at the root of the answer (tools/regen/route.py, BUGS's contract, K2491), never from `message` nor `reason`: `no-airways` « la base de ce poste ne contient pas de voies aériennes »; anything else (`no_route_at_level`, whatever `level_free`, or an answer without an itinerary) « aucun itinéraire par les voies de la base »; `below-airways` (Optimisation, 30 Dec 2026, K3491: the level asked is under the floor of the airways and a higher level joins the two fields), the code of `issues[0]` of an answer without an itinerary in the form of the screen (no root code), « niveau sous les voies, leur plancher est au FL{floor} » with `values.floor_fl` (the lowest level the engine tried that clears the floors of the airways of THIS flight, read in the base; an integer 1–660, three digits); a floor that does not read: « niveau sous les voies », no number (the ergonomist, 30 Dec 2026). With `values.ad` (Optimisation b85a776bc1: no point of the network at the level near that aerodrome; 3 to 8 capitals and digits, else ignored): « niveau sous les voies. Les voies proches de {ad} commencent au FL{floor} » (the ergonomist's words). The line holds while departure, arrival and level are those of the computation. Other codes (`no_base`, `failed`) stay faults of the launcher. A route whose alternative carries `verifySegments` > 0 (Optimisation, the form of the screen) says « Route à vérifier : voies lues dans les pages du SIA, pas encore recoupées. » where the RAD is said: above the itineraries (`[data-rverifyalts]`) and under the taken route (line `rverify`); 0 says nothing.
  **The block follows a build started elsewhere (the ergonomist and the relay, 23 Dec 2026; K2472)**: the answer of a known country to build (`ids`) is drawn by AeroDB's `paint` even without a button, so the block says « Base aéronautique en construction… » with « Arrêter » for the build the usual aerodrome started; the page is kept (`keepAlive`): back on it, the block is asked again (`baseAgain`), the build started meanwhile (from the Map) is followed.
  **Nothing is checked without a base (the ergonomist, 23 Dec 2026; K2471)**: with « Calculer A → B » and « Contrôler » off, no gesture sends a job of the route engine either — « Copier pour Eurocontrol » asks no check after the copy (its notification is the only one) and no « Calcul en cours… » is written; a copy that waits for the check to speak (IVAO) says « copiée sans contrôle » with the line of the step as its cause.
  **The date of the flight (K2460)**: `planned_at` null = « now », the field follows the clock; the `change` that only confirms the shown value (`defaultValue`) sets nothing. « Vol daté du … dans le passé » (`pastDateText`) is only for a date SET by the pilot and past, in Z (`fmtDayZ`).
  **The « bandeau » (the ergonomist, 22 Dec 2026; K2450–K2457)**: ONE place, the result bar stuck at the bottom, and never a button there. Nothing
  chosen (no aircraft): the bar is not drawn and the decision block is empty (the Aircraft field says « Aucun aéronef : cherchez-le. »). An aircraft
  with no quote possible: ONE line « Pas de devis : {cause courte} » — the sentence of `sheet_gaps.js` (« … la fiche {nom} n'a pas de {champs}. »; a type
  with no sheet, `quoteNoSheet`: « … pas de fiche pour {type}. »; no departure or arrival: « … distance inconnue, renseignez la route ou la distance. »);
  the decision block does not repeat it. The gesture lives on the aircraft line of the Vol block, below the field, at the place of « Créer la fiche
  ZZZC — Maintenance › Fiches » of the common field, ONE at a time (`SG.gestureHtml`, `acGesture` in module.js): no sheet → « Créer la fiche {TYPE} —
  Maintenance › Fiches » (`?new=<type>`); incomplete sheet → « Compléter la fiche {nom} — Maintenance › Fiches » (`?sheet=<id>&field=<first>`); under the
  level « Courant »: greyed off (`data-locked="level"`), « — Au niveau Courant (Réglages) », never a link to a closed screen. An EMPTY route already counts as a
  direct everywhere (the route field is filled with the two codes by Fuel itself; the distance, the Map and item 15 « DCT » follow): no « Route directe »
  button; the line before « Copier pour Eurocontrol » says « Pas de route calculée : le vol est compté en ligne droite de {dep} à {arr}. » and the length.
- **Aerodromes**: departure, arrival, alternate. Each field is a search (F48): from two characters, seven aerodromes with a
  four-character code at most, in this order (SOG-0158, after the refusal at acceptance of 10 Nov, F121). What `aerodb.suggest` finds
  across every published zone without opening it (its light index): the codes that start with the text (« LFP »); a **country** by its
  names, endonym or initials (« suède », « sverige », « usa », « uk »: `zones()[].aka`, AeroDB's), whose aerodromes are re-ranked on
  their full records (the light index has no type, and no runway length before the zone is rebuilt at parser 25), only the zone's own
  ICAO prefixes (a rectangular frame overlaps its neighbours), the country in the line; the aerodromes whose name or a **word** of it
  starts with the text (« stoc » → « STOCKHOLM/ARLANDA »), the first fifteen re-ranked the same way. Then the aerodromes within 40 NM of a
  **town** whose name starts with the text and is in no aerodrome's name (two towns at most, `find`), the town in the line; then what
  holds the text in the middle of a name. Re-ranked means **the main ones first**: civil aerodromes, then military (`type` MIL), then
  heliports (HP), each by longest hard runway (`hardLen`; NATS records carry none, so « uk » keeps their order); each listed as « LFPO Paris-Orly » in one list laid over the page (never the
  native `datalist`; the list of `suggest.js`); ↑ ↓ move, Enter picks, Esc closes, a tap picks (44 px); it closes when the field
  loses the focus (a press on a proposal keeps it, so the click lands); a full code that is the only proposal opens nothing. A pick
  writes the code and fires the field's `input` event: the same path as typing (F45, F46). Only a code reaches the route; leaving a
  field unchosen reverts it (F48).
- **The name where the code is**: under each field, one read-only line (`.fu-adname`, its height reserved even empty, one line with an
  ellipsis, the full text in its `title`): « LFPO — Paris-Orly » from `aerodb.coords` (`adLine` of `frame/lib/adnames.js`, names
  recased), « inconnu » ×4 when four characters resolve to nothing, nothing under four (F44, F71).
- **« ⇄ »** between departure and arrival (SOG-0127, after RouteSim): swaps them. Drawn as an icon at the size of the text (24 px, no
  border, no fill, muted tint; SOG-0140: « tellement trop gros »), its target still 44 px through a pseudo-element inside its 44 px
  column, so the fields keep their edges (F112). Both ends change, so it is a new pair
  (the rule of 1 Nov, `newPair`: the route, procedures and OFP of the old flight are cleared, with its notice; a route is never read
  backwards, its airways, SID and STAR do not read the other way); a started flight becomes another flight; the alternate stays (F111).
- **Flight date**: one value, `current_flight.planned_at`, with « +30 » and « Now »; the quote's weather and the Map read this date
  (F6). A flight not started dated more than a minute ago says « Vol daté du {d}, dans le passé : météo et NOTAM ne valent plus. » on
  this step and on the plan; it blocks nothing (F43).
- **Aircraft**: one line — the chosen aircraft (name, registration, callsign, type; each value once) with its origin, followed in its
  flow by the text button « Changer » with the magnifier (SOG-0060 refused at acceptance: « au bout du monde »; nothing is aligned alone
  on the right; the line wraps rather than cutting the name; drawn at the size of the text like ⇄ — accent tint, no frame, ≤ 28 px high,
  a 44 px target by a pseudo-element —, since a button stuck to text must not stand out of the line; F122) that unfolds
  one field and its results from `aircraft().search(text)` (sheets → fleet → reference → types, each with its origin; an
  aircraft shows the sheet that will serve it: its own, its type's, or the type estimate). Since alpha 7 this is the common aircraft
  field (`frame/lib/aircraft_field.js`, also in « Nouvelle fiche »): no « code libre » line (the user, 21 Dec 2026: an unknown code is
  set aside unless a deliberate gesture creates it); when nothing matches, « Aucun aéronef ne correspond. » and, for a text shaped like a
  type code, « Créer la fiche ZZZC — Maintenance › Fiches » (`?app=maintenance#aircraft?new=ZZZC`), greyed with « Au niveau Courant
  (Réglages) » at Découverte; a registration shape gets no « Créer la fiche »; nothing enters the flight (K2366). A French registration (`F-XXXX`) no proposal carries is asked to the French register when the field is
  LEFT (never while typing; meanwhile « Recherche dans le registre français… » where the answer will come; a new keystroke makes it stale): one
  proposal « registre français » per candidate type of the base (`host.registry`, wired to `modules/aircraft/registry_ask.js` by `ac_fleets.js`);
  with Enter the answer is in the list; with Tab or a tap elsewhere it is the line under the field (`[data-acreg]`: « F-XXXX : DR40 · … (registre
  français). » and « Prendre F-XXXX », or « … Quel type ? » and one button per type code), the text kept;
  its tap enters the flight and keeps the aircraft in the pilot's « Personnel » fleet, proposed afterwards with « personnel » (`host.personal`) —
  a fleet file not read on the device (offline, queued, broken) is never rewritten and a notification says so (K3554);
  no type recognised: the register line and « Créer F-XXXX — Compagnie › Flotte »; the register not deposited: its sentence and the link
  to Données, at each exit of the field (K3551–K3553, K3651). In completion (the user, 31 Dec 2026: « il faut le faire en complétion, pas en
  appuyant sur entrée »): « F » and two to four letters ask the register for the registrations that START so, 5 at most (`host.registryRows`,
  `registry_ask.createRegistryRowsHook`), given as the exit gives them, the full registration with its line under the field; the register not
  deposited: « non déposé » and its link; a file that cannot be read: « pas pu être lu » (« Réessayer » with a launcher) — never the same
  sentence (the ergonomist); another text, or a launcher that refuses the question (a verb without `prefix`), says nothing (K3647; the list:
  Frame, K3653–K3655). Choosing writes `aircraft().aircraftOf(hit)`
  into the current flight. No default sheet: a flight without aircraft takes the last one chosen on the device
  (`cache/fuel/last_aircraft.json`), first in the empty search. The quote says the origin of its cruise flow (this flight's entry, the
  sheet's RPM table or cruise flow, Poll-Schumann, SimBrief, the type estimate) and whether it is approximate (no case).
- **Level**: the flight level (FL) (F3 for its notation).

### 9.3 Step 2 — Route

- **The launcher's route engine** (SOG-0080, SOG-0081; RouteSim carried by the launcher, AeroDB's job `route/compute`, detected by
  `regen/verbs`; without it nothing is shown): « Calculer A → B » asks routes from the departure to the arrival, the points typed
  between them being imposed passages (action `compute`, eight at most, alternatives asked); « Contrôler » checks the typed route as it
  is (action `check`). **No tap without an effect** (SOG-0208, F131): the buttons are decided at the mount, the launcher is checked
  again at the tap (`RE.answers`, 4 s at most); stopped, the place of the routes says « Disponible avec le lanceur du poste (il ne
  répond pas). » with « Réessayer » (the same gesture); a missing departure or arrival is said (« Renseignez le départ et
  l'arrivée. »); a computation that does not answer is said in place with « Réessayer » (it was a passing notification). The
  request is the closed one of the form of the Fuel screen (`RE.request`); the answer is untrusted input
  (`normalize`: three routes at most, each named by the launcher from its airways, texts and numbers bounded, the reasons' kinds taken
  from the contract's list, procedure ids by shape). A refusal of the engine is said with its sentence
  (`invalid`); « N écarts aux règles » is never a number alone (SOG-0134 b, F113): a fold whose title says the count lists one line
  per deviation — the segment, the rule (the RAD or FRA `ruleId`, else its kind), the engine's sentence (`RE.faultLines`: each reason of
  a faulty segment, a faulty segment without reason, then the engine's errors no reason already says, on a « — » line) — seven then
  « N autres », under each proposed route and as the result of « Contrôler »; **an incomplete check** (`incomplete: true`, RouteSim of
  9 Nov 17 h 05: data missing, its reasons as « revue » issues) is never shown as checked (F117): its row muted with « contrôle
  incomplet » in its line, a first line in its fold with the reasons (in « Contrôler ») or the sentence of what it means, never
  « aucun écart détecté », and « Prendre » says it in its notification; **the share of what is controlled** (SOG-0161, F123; AeroDB's
  `control`): each route's line says « contrôlé 22 % · incomplet 65 % · repli 14 % » (the error when it has a share; « contrôlé » alone
  only at 100 %), a fold lists its sections by layer (SID, LOW, HIGH, FRA, STAR, APP) with their state and reason, seven then « N autres »,
  « Prendre » repeats the share, and route_alts.json gives the Map the control of each segment; **an impossible plan's proposals**
  (AeroDB 9a7f1dde3, F125): « Calculer » asks `proposals: true`; when no route is computed, the engine's fallback proposals come back
  marked `proposal` and are listed apart under « Propositions non validées » (« Proposition 1 »…), after the engine's message, never
  mixed with the checked routes, each with its share in numbers (never « contrôlé » alone, even at 100 %) and its sections; « Prendre »
  says « Proposition non validée prise : à vérifier — <share> »; **the nature of each section** (SOG-0134 refused at acceptance, F126):
  the sections fold says each section's nature with the stroke and the word of the common legend (`frame/lib/route_legend.js`: « Voie »,
  « DCT (direct) », « FRA (route libre) », « SID », « STAR », « Approche », « Écart aux règles »), the layer in brackets when it adds
  (« Voie (HIGH) »); a folded « Légende » under the list gives them all, the same table the Map draws with; **the routes are drawn by the Map** (SOG-0134 a, F114;
  INTEGRATION § 3 bis): Fuel resolves them into positions with the route reader and publishes them (the event `fuel-route-alts` in
  the double view, hover included; `cache/fuel/route_alts.json` for a Map opened afterwards), the chosen one and the hovered row with
  them; a tap on a row or on a trace of the Map SHOWS the route (marked, its detail unfolded, `shown`; `maps-route-alt-show`), only
  « Choisir » takes it (or `#fuel?ralt=<index>` from a Map alone), and the list stays when the step is drawn again (SOG-0134); Fuel draws
  no map of its own; without a RAD book on the workstation the route is computed WITHOUT the RAD check (SOG-0954, the ergonomist's green
  light of 18 Dec 2026; AeroDB f823beb85e: the answer says `noRad: true`, the refusal `no-rad` is gone): as long as the route shown is
  `noRad`, a LINE above the result — « Route calculée sans contrôle RAD : le classeur RAD n'est pas importé. Le validateur d'EUROCONTROL
  peut la refuser. Importez-le dans Données pour la contrôler. », « Importez-le dans Données » the link to the RAD's line of Data
  (`?app=maintenance#data?source=eurocontrol_rad`, SOG-0125; `route_refused.js` `noRadHtml`) — the same line under the route taken
  (`copy_said.js` keptState state 4: the route keeps `noRad` until it is computed again; no « Contrôler », nothing validates it after the
  fact) and under the level « Auto » (route/levels `noRad`); the routes of a `noRad` answer are never stamped checked (`route_engine.js`
  normalize: incomplete, no verdict « conforme », never « 0 écart contrôlé »); « Copier pour Eurocontrol » stays offered (K2015, K2012);
  under « Calculé à », « Seul Eurocontrol valide un plan. » ALONE — « Les règles du RAD qui visent un espace aérien entier ne sont pas
  examinées. » would let the pilot believe the other rules of the RAD examined; it comes back with a RAD (the ergonomist, 19 Dec 2026; K2016);
  what the check does not cover (`limitation`, `gaps`) is a fold under the result. A new computation does not jump the page (frame § 3.14;
  the ergonomist, 18 and 19 Dec 2026, K2017; `route_wait.js`): the result shown STAYS in place, faded (opacity 0.4, grey), `inert` and
  `aria-hidden`, never taken for the answer under way. The head of the result has THREE FIXED ROWS, the same before, during and after
  a computation, each as high as its highest content at this width (the contents of the other state laid, hidden, in the same grid
  cell): A the state — « Calculé à 23:27Z (00:27) » (or « Périmé » with « Recalculer »), during « Calcul en cours… 12 s », the count
  of seconds right after the word of the screen; B the complement — the duration line (« Calculé en x s — dont … » with « Copier le
  diagnostic » at 3 s and more; under 3 s the duration alone, « Calculé en 1,2 s. », no part, no gesture — the ergonomist, 19 Dec
  2026, lifts the silence of 12 Nov: the row exists anyway and the pilot compares his tries; F157), the plan line `rtime`, its own
  group, once known; during « Ci-dessous, le résultat calculé à 23:27Z
  (00:27). »; C « Fermer les propositions », always in its place, faded and inert during. With no previous result, « Calcul en
  cours… » alone. The new result replaces the old one in place; on a first computation the place of the variants is drawn from the
  head with « Variantes en recherche… » in it. From the tap to the end, the Route card, its head and its result box keep their height
  until the next gesture of the pilot (a click or a key, never the press: what is under the finger does not move before the gesture is
  taken): nothing moves — « Fermer », the engine lines, « Procédures », « Suivant ». A refusal removes the old result and says its
  cause in its place. The routes are a list
  under the route field — name, length, FL kept, deviations (count) — each with « Prendre », the taken one marked: « Prendre » writes
  the route text through the field's own input (the one path of a typing, SOG-0013) and proposes its SID and STAR to the procedures
  (`propose`: checked against the aerodrome's records, nothing unknown written). The pilot's typing is never replaced without that
  gesture. « Contrôler » marks red, in the list of points, the point that ends a faulty segment with the segment and its reasons
  (RAD, FRA, direction, floor / ceiling, altitude), and says their count on the context line of the result bar, for the text checked
  only (F109).
- **What the automatic take takes: the RAD, the FRA points, or both** (the relay and the ergonomist, 31 Dec 2026; AeroDB c64ebf4c5c; K3694): the line of the take
  (`rad_need.js` view, `route_refused.js` radSpan) names what it takes from `taking` while it runs and `took` at its end, never from the state alone —
  « Route calculée sans les points FRA : téléchargement en cours. », « Les points FRA sont maintenant sur ce poste. » with « Recalculer avec les points FRA »,
  the RAD and the FRA points landed together in one sentence and one button; the RAD landed with the FRA points failed says both, the Data link under the
  failure; refused, unreadable and failed say « Points FRA : » first; a failure the launcher COUNTS (`counted: true`) adds « Aucune autre demande ne sera
  faite avant le prochain cycle AIRAC. », offline (`counted: false`) never; no key (an older launcher): the RAD words, as before. The waiting gesture says
  « La route se calculera dès que les points FRA seront sur ce poste. » while the FRA points are taken. The line is redrawn when anything it says changes,
  not only the state. No button during the take.
- **A gesture touched before the first reading of the take's state has answered** (the relay, 2 Jan 2027, K3326 red under load; K3841): an IFR flight at
  FL195 or above WAITS for that answer (`rad_need.js` mustWait, `asking`), at most `ASK_MS` (5 s), with the wait line; the take runs: the gesture waits for its end
  as usual (the bound becomes the follow of AeroDB, `auto_wait.js` rearm); it does not run, or the answer is unreadable: the gesture goes at once; no answer:
  it goes at the bound, without the RAD. Before, it computed at once without the RAD that was running.
- **The flight rule in item 8 of the three outputs** (SOG-1006, the user: « ivao, et vatsim, on n'oublie pas »; the ergonomist, AIP France ENR 1.10; case K3680): the Eurocontrol copy (`fpl.js` `message`), IVAO (`fpl_ivao.js` `planOf`) and VATSIM (the text of the copy) write the letter of `flightRules` — `route.rules`, else read from the text (`rulesOf`) —: I, V, Y (the flight STARTS under IFR), Z (it starts under VFR), whatever the number of changes; a letter outside the list is never written (I). Item 15 keeps « VFR », « IFR » and the speed-level groups the pilot wrote, with their speed (« TOU/N0150F080 »; « N0110VFR » written alone at the head is the head; a group written alone after a point is that point's); a group that changes only the speed at the level in force is not written again (F293). The guard of item 15 accepts every form of ENR 1.10 a written group can take: speed N/K and four digits or Mach M and three, level F/A and three digits, S/M and four, or VFR (« LUGEN/M082F350 », « TOU/N0120VFR »): an official form never blocks the copy (Sécurisation, 31 Dec 2026). A blank of the route helper's template left in the text (« ‹point› », with its « / ») is not a word of item 15: the plan is refused by its own rule « blank » (« route : un trou du gabarit reste à remplir »), so the Eurocontrol copy and VATSIM are not offered and IVAO opens without the route, said « route (un trou à remplir) ».
- **A speed-level group written alone in the middle of the route** (the ergonomist, 31 Dec 2026; AIP France ENR 1.10; case K3698): `fpl.js` item15 gives it
  to the POINT before it, over a change of rules — « VALPE IFR N0140F080 » is written « VALPE/N0140F080 IFR » in the three outputs; with no point before it
  (after an airway, a procedure, the arrival) it is never dropped in silence: it goes into `bad` (routeword), no Eurocontrol copy, no VATSIM, the route left
  out of the IVAO link with its cause.
- **No rule deduced from a text with holes** (the ergonomist, 31 Dec 2026; case K3698): while a blank of the route helper remains, item 8 of the draft
  carries no letter (« (FPL-XQT12-G »), the IVAO link writes neither the route nor `flightRules`; the letter comes back, right, when the last blank is filled.
- **What the pilot writes stays written** (SOG-1006, the ergonomist, 31 Dec 2026; case K3692): leaving the route field, the text rewritten from its reading is taken only if it keeps every speed and level group and every « VFR » / « IFR » typed, in their order (`route_text.js` `writtenOf`, `keepsWritten`); otherwise the field keeps the text as typed. Item 15 writes a group the pilot wrote even when only its speed changes at the same level (« BELUN N0110VFR »); only the engine's text (`route.from` 'engine') leaves such a group out (F293).
- **A point by bearing and distance is placed** (SOG-1004, case K3668; the user, 31 Dec 2026: « REN012023 » missing from the estimate): « TOU180040 »
  (with its group, « TOU180040/N0120F090 ») is the point 40 NM from the beacon TOU on the magnetic bearing 180, the variation read at the beacon
  (`aerodb.magVar`, 0 when the base does not say); it counts in the distance and the estimate, and a rule written after it is its own. A beacon
  not found: the point is said not placed (`runplaced`), never lost. A VFR point with a hyphen (« E-NE ») is looked up like any name; in item 15
  the form refuses it and says it (a hyphen separates the items).
- **The flight rule written in the flight** (alpha 7, case K2001): each reading of the route text writes `route.rules`, the letter of `flightRules` (I, V, Y, Z:
  the « VFR » / « IFR » of the text, SOG-0679), removed when the text writes neither; the Map's auto view reads it (maps SPEC § 6.1).
- **The route text is the first input**, always visible: free text read as item 15 or as an OFP list (`frame/lib/route_model.js`
  `routeModel`). On leaving the field it is normalised in ICAO form — one line, upper case, « DCT » between two en-route points with
  nothing between them (never against the departure or the arrival, never between two points by coordinates or by bearing and distance:
  SOG-1004, AIP France ENR 1.10), the head speed-level group and the groups written at a point kept as written (« /N0120VFR », the metric
  levels « S0900 », « M0840 », an unreadable « /… » kept and said not understood: SOG-1004), departure and arrival at the ends,
  levels as « /Fnnn » after the point where they change, airways, procedures and unknown words kept in place; the unknown points are
  named in a line under the field (no dialog). ICAO coordinates (4530N00030E, 45N005E) and « NAME lat lon » are points; an identifier
  aerodb does not know takes the position it already has in the flight's points (a point placed by hand keeps it). The level of an
  entry (/N0450F370 or /F370), or an item 15 speed-level group after a point, becomes that point's `alt_ft`, kept only where it changes
  and never on the departure or the arrival (F69 route bench, F70).
- **Distance and true track are read, not typed**: a line gives them with their source (the route, the SimBrief OFP, typed by hand);
  only when nothing resolves does « Type them by hand » unfold the two fields. With procedures chosen and read, the line gives the one
  distance of the extended path (F78).
- **Completion at the cursor** (`routecomplete.js`, the list of `suggest.js`): from two characters of the word under the cursor, at
  most seven proposals — the SID names of `route.dep` and the STAR names of `route.arr`, the airway names around the last known point
  before the cursor (`aerodb.airways`, ±2° / ±3°), the points, navaids and aerodromes of `aerodb.find` whose code starts with the word;
  ↑ ↓ Enter Esc, tap, closed on blur; picking replaces the word with the token and a space, the caret after, and fires `input` (F75).
  The procedure card's selects stay the keyboard and screen-reader path to the same choices.
- **The route typed, on the Map beside** (SOG-1029, 1 Jan 2027, the user: « c'était sur la carte en sidecar. avec le vrai fond, sans
  bouger le zoom »): while the field has the cursor, the window event `route-draft` (INTEGRATION § 3 quater) gives the Map beside the
  route as typed, the lines of the open list, the one reached with the arrows and the ray of a bearing and distance; the Map draws them
  in its route's style and never frames nor zooms for them; `null` when the field is left. No Map beside: the list alone. The small
  local map above the field (SOG-1005: drawing, zoom, legend, « Replier la carte », its fold kept in `routeMapFolded`) is gone; the « Vol Y / Vol Z »
  skeletons (`route_strip.js`) sit under « Auto », right of the field, stacked (the ergonomist, second pass); when they leave (a route
  written), neither the top, the height nor the width of the field changes (the relay's rule of 31 Dec 2026, K3700); at 390 the list of
  proposals runs from the left edge of the field to the right edge of the column of « Auto » (the ergonomist, 1 Jan 2027). Meanwhile the Map fades the flight's previous route and drops its TOC and TOD; the field left, they are
  back. A line of the list without room for its name keeps its dot alone (accepted); the line reached always has its name. K3720, K3722.
- **A typed airway**: in « A VOIE B », a word of airway form between two named points is an airway when the base has an airway of that
  name near A (a ±2° box), and then never a point of the same identifier elsewhere; without such an airway the identifier stays a
  point. It is followed only when A and B are nodes of it joined contiguously along it in the leg's corridor (`RG.corridor`,
  `RG.along`): its nodes are inserted (`awy`, `via`) so that distance and map follow it; otherwise the leg stays direct and one line
  says « A3 ne relie pas GILUX à MOTAL : tronçon direct » (once per text, at the field's change); the word stays in the text (F68).
- **Points** (folded under « Points (N) »): the resolved points as a list — move up, move down, remove, add before the arrival (an
  identifier from aerodb, or « NAME lat lon »); each intermediate point has an optional level (FL), flown from that point on, a point
  without one continuing the previous (its placeholder). A change rewrites the route text from the points (`RT.textFromPoints`: the
  airways of intact legs kept, in ICAO form), derives distance and track, writes the flight and redoes the quote (no case for the
  editing). Each chosen and read procedure is ONE folded row in its hue (`<details class="fu-ptgrp" data-kind="sid|star|app">`, the
  design tokens `--sog-map-sid|star|app`: « SID NTS1A · 2 points », « STAR MEN1A via NEPIX · 4 points », « I13R · 1 point »), its fixes
  (transition included) under a tap: the SID after the departure, the STAR and the approach before the arrival; a route point that is
  a fix of a chosen procedure is shown in its group, never among the typed points; N = the points shown + the groups (F73). The list
  is a view of the route as `routeModel` reads it (SOG-0035): a word of the text that names a point aerodb does not know is a row at
  its place, without position or controls, with its reason (« inconnu de la base », or « inconnu : aucun point publié autour de EIDW
  (État EI) » when the zone around an aerodrome of the flight has none), and counts in N; never left out (F94).
- **Homonyms, jumps and the zone of an unknown point** (SOG-0142, F115): a name several places carry resolves to the one **nearest the
  previous resolved point** (the first name: nearest the middle of departure and arrival), never the first found (`routeModel`:
  `coordsAll(id, { near })`, else `coords(id, { near })`); an aerodrome's ICAO code the base knows as an aerodrome resolves to the
  aerodrome, a beacon or a fix of the same name is no homonym of it, and the flight's departure and arrival are never said as homonyms
  (SOG-0154, F118); « PAX : 2 homonymes, le plus proche gardé » and every leg longer than
  1 000 NM (`JUMP_NM`, « NEPIX → SWEPT : 1 043 NM d'un point au suivant, à vérifier ») are said under the route field
  (`[data-rwarn]`), never corrected silently. A name whose only (or nearest) known place is farther from the route than 2 × the direct
  distance + 400 NM (`FAR_EXTRA_NM`, the engine's rule of AeroDB) is **not placed** — `far` of `routeModel`, said first under the route
  (« PAM : le seul lieu connu est à 3 174 NM de la route — non placé ») —, and never taken back from the flight's own earlier points
  (SOG-0142, F136). An unknown point's row names its **probable zone** (the zone of the resolved point before
  it, by the zones' frames) and the zone's **state**, with the gesture that fits: « base non installée » + « Ajouter <zone> », « base
  installée, fichier du cycle absent — à reconstruire » + « Mettre à jour <zone> » (both to `?app=maintenance#data?zone=<id>`), « base
  installée, mais sa source ne contient ni points ni voies » (no gesture in Données; the external fallbacks of SOG-0143). Until AeroDB's
  `base/status` gives these states, they are read from the publication: not published; every cycle older than the one in force; no
  point published within 60 NM.
- **An aerodrome is never a point of the route** (SOG-0033, SOG-0034; `routeModel`): an aerodrome (a four-letter code aerodb knows as
  an aerodrome) at the head of the text that is not `route.dep` — the old departure left in the text by any writer after a change of
  aerodrome —, at its end that is not `route.arr`, or `route.dep` / `route.arr` repeated inside, is dropped from the points and from
  the normalised text; the flight's departure and arrival are then put at the ends. So the list starts with the departure then the
  first point of the route, Auto never routes from the old departure, a procedure choice never writes it back. Another aerodrome
  inside the route stays (a VFR route may pass one) (F93; route_model bench).
- **« Last SimBrief OFP »**: through `ctx.net`, with the identity's SimBrief identifier (never typed here); the OFP is kept on the
  device only; its route, level, average wind, ISA deviation and aircraft go into the current flight; its SID and STAR fill the sides
  the pilot has not chosen, one line per side (F19).
- **The route text is a view of the procedures**: after a procedure choice (the lists, the Map's return, the OFP) and once both
  aerodromes' records are drawn, `procsToText` writes the SID's name then its exit after the departure, the STAR's entry then its name
  before the arrival (`RT.withProcedures`, the ends from `PR.endsOf`; an end only when no point of its procedure is on the route
  already; never the approach); when the exit is added one line says « NTS1A sort à NT102 : NT102 DCT LUGEN ». Nothing while the field
  has the focus. When the pilot leaves the field, `textToProcs` reads it back: the first SID name of `route.dep` sets that SID (the
  record serving the chosen runway, else the first), the last STAR name of `route.arr` that STAR; a chosen procedure whose name left the
  text is cleared (« Aucune » stays). A procedure name is written and read without spaces (« AMOLO7A ») (F70, F77).
- **« Auto »** (next to the route field, in its row, 44 px, a title saying what it writes): it first brings the text up to date, then
  recomputes from the pinned points only — departure, the chosen SID's exit, the points the pilot typed, the STAR's entry, arrival —
  and replaces: the words a previous Auto wrote (airways, nodes, an approach start it added) are found by
  `RT.provenance(words, route.auto.seq)` and dropped, never constraints; `route.auto.seq` = [{ w, g }] is written with each result.
  With an approach chosen without a STAR, its start is added before the arrival as a generated word (`PR.endsOf`); an exit or entry
  word the base does not know as a point takes its record's position (Auto only; the field's reading keeps such a word); the
  aerodrome ↔ procedure leg is never routed. For each pair of consecutive named points with nothing between them, the shortest path over the base's
  airways (`frame/lib/routing.js`, V2's rules: a leg open at the level when floor − 100 ≤ level ≤ ceiling + 100 ft, direct entry and
  exit within 60 NM, no detour over 40 %, no leg of 40 NM or less unless its two ends are airway nodes joined by open airways, the
  airway preferred to a direct entry of the same length), each leg at the altitude of the profile at its middle (climb, levels,
  descent; the flight's level, else the quote's, else 6,500 ft, said; a point's own level holds from it on) (F8, F28, F30, F9).
  A routed leg that would visit a point already on the route stays direct (`loop`), then the most stretched leg while the whole exceeds
  the direct chain by more than 40 %. A leg left direct says why: « Aucune voie utile entre A et B (pas de voie près de A | trop loin
  des voies | détour de plus de 40 % | la route repasserait par un point) »; when an airway does join the two points along its own
  nodes but is closed at the leg's level (`RG.joiningAirway`), the line names it with its open band instead: « A34 relie LACOU à LMG,
  fermée au FL260 (ouverte de 6 500 ft au FL195) : tronçon direct » (F8, F74). It writes `route.text` (« LFRS TSA01 UT460 TSA05 LFML »:
  the airway's middle points not written) and `route.points` (every node, the middle ones `awy: true`, the points reached by an airway
  with `via`), reads the route again and redoes the quote; a notification gives « n airways written, d NM », or the reason, or « no
  base » when aerodb has nothing to read. An airway's ends that aerodb does not know take the segment's position: no « unknown points »
  (F8). Limits: both directions assumed open (the base carries no one-way), no fine level restriction, no crossing of the date line;
  never recomputed by a later change of level (no case).
- **The procedure card** closes the step (§ 9.4); it leaves step 2 once the flight has started (then in step 5).

### 9.4 The procedure card

Two sides, Departure and Arrival, in `modules/fuel/procedures.js` (the rules in `frame/lib/procedures.js`, bench F32); in step 2
before the start, in step 5 after (F11).

- **The head of a folded side holds on ONE line** (SOG-0906, the ergonomist, 10 Dec 2026; F209): the fold, « Départ LFRS », the
  aerodrome's name, the state mark and the sentence of the choices, then « Choisir sur la carte » — under 480 px its map symbol, its
  name kept as `aria-label`, a 44 px target. When the line is short, the aerodrome's NAME gives way first (cut with « … », down to
  nothing); the side's word, the ICAO code and the state mark stay whole. Once the name is reduced to nothing and the line still does not
  hold, the sentence (or « à choisir ») goes WHOLE to a second line, under the word, the Little Navmap flag with it; the mark and the button stay on
  line 1 (`fu-sum2`, set by `fitTitles` with the grid's fit, again when the width changes). Never two texts one over the other, nothing cut but the
  name (the ergonomist and the relay, 2 Jan 2027, F72 red: « périmé » written over « Arrivée LFML » at 390; case K3836, 390 and 360, four languages). A name that
  would show fewer than three letters and « … » is not shown at all — the ICAO code is enough (`fu-noname`, same pass of `fitTitles`; the ergonomist,
  2 Jan 2027; K3839, 320 to 440 px and 1280). This replaces the phone layout of SOG-0308 (the button under the name, the sentence on a line of
  its own: the fixed card covered it).

- **Folded at opening**: each side's title is its summary line — a ▸ / ▾ button (`data-do="procfold"`, `aria-expanded`), the side, the
  code, the name from `aerodb.coords(icao).name` (the code alone for an aerodrome aerodb does not know), « Sur la carte », then the
  summary of the choice (`summaryOf`, the Map pane's text: « 13R · ↑ 12 kt » in its wind colour, « MEN1A via NEPIX », « I13R »; « SID
  aucune »; nothing when nothing is chosen). A tap on the line (but its other buttons) unfolds that side and folds the other; folded
  lists and secondary line are `visibility: hidden; height: 0` (kept in the shared grid so both sides keep the same columns); a side
  without data never folds; the address's focus (§ 9) unfolds its side (F72, F65, F34).
- **Secondary line**, small and muted, one line, the pieces present only: « lu le 29/10 16:53Z · périmé · Relire · 3 non lues · Cartes »:
  the date of the aerodrome's last reading (`coverage(icao).read_at`, UTC, `fmtDayZ`: F39; « · périmé » when `coverage().outdated`, SOG-0705), « Relire », the
  records left out (« N non lues » ×4; the old sentence in its `title`; nothing at 0), **the ground reading** (SOG-0135, F124;
  `aerodb.groundStatus(icao)`, asked again on `on('change', { ground, groundFailed })`, one second after `{ procedures }`, every 3 s while
  it reads): « Lecture du sol en cours… », « Sol lu », or « Sol non lu : <raison> · Réessayer » (the launcher's text in its `title`;
  « Réessayer » = `aerodb.fetchGround(icao)`, the ground alone, never the procedures); SOG-0841 (2a): « Sol pas encore lu · Lire le
  sol » when the procedures are read and the ground never tried (`{ state: none, procs: true }`; « Lire le sol » the same gesture), the
  frame's waiting sentence (`ctx.launcher.busy.text`) without a button when the launcher is busy with another job (`busy`, F413);
  these ground lines (« pas encore lu », « non lu », busy) start their own row, never a « · » left alone at the end of a row, and the
  link « Toutes les cartes du terrain » carries its « · » (none after the busy sentence, which fills its row; the relay, 7 Dec);
  nothing while it is neither read nor tried — the
  same words as the Map's Ground panel (modules/maps/texts.js gReading, gFailed, gWhy, gRetry, agreed with BUGS SOG; F124 compares both
  tables) —, and « Cartes » (F34, F37, F27, F42). Without data:
  « aucune procédure publiée · Lire les procédures de LFXX » (F14); when the aerodrome's zone is missing, the line « zone manquante »
  follows (SOG-0143, F116, below). The line first follows the **State's procedures** as Données shows them (« Procédures par État »,
  `aerodb.coverageByState()[prefix]`; SOG-0157, F120): readable on demand (the SIA's eAIP, EAD Basic) — the read button says « Lire à
  la demande »; not readable (tables as images, labels only, points, text, VFR only, none) — no read button that would fail again, the
  State's reason as it is (« Espagne : Étiquettes seules, sans table ») and the external fallbacks on the aerodrome; readable or held — the
  missing zone of the base, when it is missing. Never a sentence without a gesture.
- **« Zone manquante »** (SOG-0143, `zone_gap.js`): wherever a zone of the base is missing on the pilot's way — an unknown route point
  (one line per zone under the route field, `[data-zonegaps]`; the point's row keeps the state alone), an aerodrome without procedures
  (in its secondary line, filled at the answer like « Source ») — the same line in three parts: what is missing (the zone's state:
  « base non installée », « fichier du cycle absent — à reconstruire », « sa source ne contient ni points ni voies »), the gesture
  (« Ajouter <zone> » / « Mettre à jour <zone> » to `?app=maintenance#data?zone=<id>`; none for a source without points), and
  « Ailleurs : » the external fallbacks of this computer — « Little Navmap sur ce poste » when the launcher says its databases are
  there (`/__setup/folders`, `lnmdb`), Navigraph and ChartFox charts (on the aerodrome when there is one) as links without referrer;
  never data copied. Three elements (rule 13); a zone that is there makes no line.
  Below the Complet level (`ctx.level` < 3) Données is closed to the device: the gesture « Ajouter {z} » / « Mettre à jour {z} » is done IN PLACE (the user, 21 Dec 2026, « Cette page demande le niveau Complet »; the ergonomist, route 1: no gesture that offers the data of a country leads to a screen closed to the device): `zone_gap.js` `onClick` asks AeroDB `baseAbsent({ zone })` and paints its block under the line (`AeroDBBaseAbsent.paint`: the sentence, the sites named before, « Ajouter {pays} », the progress and « Arrêter »), which stays there from one drawing of the line to the next; at Complet the link to Données stays (K2372). The block's placement is shared with the Map (`in_place.js`). The noRad line (« … [Importez-le dans Données] pour la contrôler. ») keeps its sentence below Complet; its link words are greyed (no address) and the reason ends it, « — Au niveau Complet (Réglages) », the one motif of every gesture closed by the level (`frame/lib/aircraft_field.js` `levelReason`; K2373).
- **A fixed grid**, the same columns on both sides (the box is the grid, each side a subgrid): Runway (6 em) · Procedure (wide) ·
  Transition; the Arrival's second line: · Approach · Approach transition. No select is narrower than its longest option (`minmax(
  max-content, 1fr)`), every option carries its whole label as `title` (then its reasons); under 600 px of module, one column of
  full-width selects (F34). When only the lists change they are updated in place and the focus stays (F35); choosing on a phone never
  gives the focus back to a list (the native picker would reopen) (F40).
- **Lists**: each a `select` filled by `aerodb.runways(icao)` and one `aerodb.procedures(icao)` (all kinds): ALL the procedures of
  the aerodrome (the approach list does not wait for a STAR), in ONE flat list (no `<optgroup>`) ordered by `PR.orderProcedures`: the
  entries compatible with the choice first, then the ⚠ ones, in each group the X-Plane records last, then runway, name, transition;
  the runway list opens with the runways of the SID (Departure) or the approach (Arrival) already chosen (F31, F20). Options: empty =
  not chosen (« — »), « aucune » (writes `null`; SID, STAR, approach), then the procedures by name (F12); a record with `status:
  'xplane'` comes last, « X-Plane, local »; an `outdated` one ends with « · périmé » (SOG-0705: the word of the Map; class `outdated`, grey on a computer, title « Lue sous un
  cycle antérieur : à relire »), never « ⌛ » (F13); the runway is in the label only when NO runway is chosen, the record
  serves exactly one and its name does not say it already (« MAN1A · 07 », « RNP RWY 02 »); same-name SIDs of two runways make one row
  with their runways (F78). **A record read in doubt** — an approach, and since SOG-0816 a SID or a STAR and their transitions, one rule
  for the three kinds (`status: 'doubt'`, with a name, never `NONAME`; asked with `procedures(icao, { doubt: true })` on both sides) —
  **is listed** on its side, « ⚑ à vérifier » on its line, never in one row with a sure record of its name, its reasons in clear words in the tooltip (the closed list of
  aerodb's `doubt` codes: unread, name, repeat, zigzag, unresolved, geometry), class `doubt`; it is chosen only by hand — never by a
  proposal of an address nor any automatic choice — and, chosen, it is the flight's (`flight_path.js` `loadProcedures` asks every
  chosen record with `{ doubt: true }`) (SOG-0232, F139; SOG-0816, F400, F31). A doubtful SID or STAR never says that a runway is
  served (`servedOf`). One panonceau only on its line (never « ⚠ » after it: its conflicts stay in
  the tooltip); chosen, its reason is a line under its list, « ⚑ à vérifier : <reasons> » (no hover on a phone; `[data-doubtline]`
  under the approach, `[data-doubtmain]` under the SID or the STAR), and the folded summary of the side carries « ⚑ » after it
  (retouches of 11 Nov). The approaches charted only in the AIP (`aerodb.chartOnly`, when aerodb has it)
  are a line « Carte seulement dans l'AIP : ILS LOC RWY 05 · … » under the lists, each its chart. **A record read from Little
  Navmap** on this device (`status: 'lnm'`, aerodb `fetchLnm`, kept in the page's memory only) says « Little Navmap, lue sur ce
  poste » on its line (never « X-Plane, local »); what is read there stays on the device (SOG-0210 N2, F143): the flight keeps the
  chosen id only (its reference: aerodrome and name), never a position of its points (`pubProcs` in `knownPoints` and in the ends of
  « Auto »: a fix only that record places stays a word); the FMS / PLN files carry it like any other procedure, its positions taken
  on the device at the export (SOG-0238, the user on 11 Nov: « tout ce qui vient de la bdd peut partir vers le simu »). **« Lire depuis Little Navmap »** (SOG-0210,
  F144) is on the discreet line of an aerodrome the base has no procedure for (`nodata`, the user's KDEN), on a device that can
  read Little Navmap (`AeroDb.lnmAvailable()`: a local launcher, not paired, a Little Navmap database found); an lnm record is never
  proposed by an address (`admit`); one aerodrome at a time; a paired device is refused by aerodb and the line says it; only the code
  and `personal` are passed (the database's path never comes from the page): it reads the personal-use box first (`cache/data/personal.json`, the rule
  `keptPersonal` of the Données module, the only file of `cache/data/` Fuel reads); without it, one line « cochez d'abord l'usage
  personnel dans Données › Sources sous licence personnelle » and nothing is asked; with it, `fetchLnm(icao, { personal: true })`, its
  count or its closed reason said, the card drawn again. Any other record `status: 'doubt'`, or without a name, is never listed and is counted in « N non lues » with the
  aerodrome's left-out records (`stats.doubt` of the session's last reading, `coverage().doubt`); a runway only such records name is not
  offered; an aerodrome is « without data » only with no procedure of any kind and no runway (F31, F37). The lists are read again when
  aerodb announces new procedures (a `change` naming the aerodrome); the chosen procedures are read again when it is the flight's
  departure or arrival (F27).
- **Runways offered**: those of `aerodb.runways(icao)`; when it answers `[]`, those the aerodrome's procedures name (`ALL` / empty
  excluded); failing that, the two ends of the base's runway axis (`bearing`, `magVar` → magnetic numbers without side, « 24 » and
  « 06 ») (F22). Each option ends with the wind of the aerodrome's known METAR (the Départ step's, never the TAF) by
  `frame/lib/wind.js`: « 13R — ↓ 12 kt · ← 6 kt » (↓ head, ↑ tail, ← from the right, → from the left: where the wind blows, the runway
  drawn upward as on final), on the axis `wind.runwayAxis`; coloured by `wind.severity` (classes `wind-ok`, `wind-warn`, `wind-alert` on
  `--sog-ok`, `--sog-warn`, `--sog-err`; its reason in the title): head wind green; tail wind orange up to 5 kt, red above; crosswind
  orange over 10 kt, red over 20 kt or over the sheet's `maxCrosswindKt`; a VRB or missing wind gives no suffix; redrawn when the METAR
  arrives (F64, F62).
- **A choice** rewrites `route.procedures` v2 (`by: 'fuel'`, `at`) and drops what depended on it (another STAR / approach / SID removes
  its transition); a series of choices is written once, 400 ms after the last (F36). A SID, STAR or approach chosen while no runway is,
  and serving one runway only, sets that runway (F21). The STAR chosen offers its transitions, the approach its approach transitions.
  **The aid of the chosen approach** (SOG-0176, F127): under the arrival's lists, « ILS 25 · DO 109.35 · axe 246° · DME » when the
  approach is an ILS or a LOC (its ARINC identifier, `PR.arincApp`: I…, L…) and the published base carries the ILS of its runway
  (`aerodb.navaids` within 15 NM, kind ILS, same aerodrome, same runway; the SIA's ILS, France only for now); no line otherwise —
  nothing invented, no dash. The folded summary of the arrival says the ident and the frequency after the approach (« I13R · TST
  110.30 »): the full line is under the lists, off screen while the side is folded.
  A conflict is marked, never forbidden: ⚠ on a SID, STAR or approach that does not serve the chosen runway (a record naming no runway,
  or `ALL` / `RWALL`, serves them all) and, with no runway chosen, on a STAR that serves no runway of the chosen approach; class
  `conflict`, the reason as `title`, both joined when both apply; the continuity of points between STAR and approach is never a
  conflict; the conflicting choice stays and **no notification** says it; the OFP's change lines carry the same ⚠ (F26, F21). A
  `route.procedures` v1 is read and not rewritten at mount; v2 at the next write (F18). The rows are drawn without waiting for the
  aircraft registry (F33).
- **Approaches the SIA way**: the approach list holds the finals only (`appChoices`), each by `labelOf` (« ILS 06 », « RNP 06 », the
  published name in the title); the initial approach segments (« INA RNAV RWY 06 », `isAppTransition`) are the approach transitions of
  every final of their runway, « via ODILO · ODILO 1A » (`transitionLabelOf`), sorted by IAF; `appTrans` stores the segment's id; « — »
  is the direct to the IF. An approach given by its entries is listed once, its transitions lead to it (F66, F24).
- **Reading on demand**: an aerodrome without data offers one button, « Lire les procédures de LFXX » (`aerodb.fetchProcedures(icao, {
  onProgress, signal })`, one aerodrome per gesture, nothing fetched silently); aerodb picks the source by State (France: the SIA's
  eAIP, no account; a State whose AIP publishes coding tables: EAD Basic); while it reads, the button names the source aerodb
  announces (« Lecture de l'eAIP du SIA… » / « Lecture d'EAD Basic… », with n/total). A refusal shows its reason in a floating
  notification: without a launcher (or on a paired device) the reading is done on the workstation and the SimBrief OFP is proposed as
  the per-flight source; `no-tables` « Aucune table de procédures publiée pour cet État » (plus « Little Navmap a une base sur ce poste »
  when the answer carries `lnm: true`); `no-credentials` (EAD); `too-soon` « Patientez {wait} s avant la lecture suivante (EAD Basic) »
  (F14); a refusal of the EAD gate (`host-refused`, `connection-refused-recently`, `credentials-refused`) says its reason in the words of
  `frame/lib/ead_reasons.js` (one writer, with Data; never copied into `procedures_texts.js`) in the form of `procReasons.other`
  (« Lecture de LFXX refusée (accès suspendu après un refus). »); during a suspension with an end that can be read, that end is the reason
  and the parenthesis goes: « Lecture de LFXX refusée. Accès EAD suspendu jusqu’au {d} à {h} après un refus. » (`procReasons.refusedUntil`;
  `until`, Unix seconds UTC, bounded by aerodb.js; no date without an end that can be read, then the parenthesis); a code that file does
  not know says what it said (SOG-0825, F403). « Relire » on a side with data is the same gesture (aerodb replaces the file of the same source) (F27). Never silent: the start
  is said and the end always (success with its counts — « LFXX : 78 procédures lues sur 18 pages », the pages not read with the most
  frequent reason, the records dropped by the geometry check, never a bare « 0 procédures » —, refusal, failure with the launcher's
  message and the number of warnings), even when the pilot has left Fuel meanwhile; leaving does not cancel the job (F14, F38).
- **« Cartes »** ends the secondary line (SOG-0024, SOG-0031): the aerodrome's page in its state's official AIP, where its charts are,
  as `ctx.aerodb.chartsUrl(icao)` gives it (the SIA eAIP AD 2 page, ENAIRE, AirNav Ireland when an ie zone is published), asked once per
  aerodrome; an `https://` address only, `target="_blank"`, `rel="noopener noreferrer"`; nothing at all when aerodb gives null (a state
  it does not know: no empty link, no guessed search). Fuel composes no address (F42: LFML, LEMD, EIDW, and KJFK without a link).
- **« Carte 13R » · « Carte SID » · « Carte STAR » · « Carte APP »** (SOG-0045, V3 spec § 10.39): when aerodb has
  `chartUrl(proc)`, each choice of the side (the runway, the SID; the runway, the STAR, the approach) is asked once for its official
  chart and every `https://` address it returns is a link at the end of the secondary line, in a new tab, the record's name in its
  title (nothing embedded, nothing downloaded). The aerodrome page « Cartes » stays as long as one choice has no known chart (null,
  or no answer yet) or none is made, so the line never loses the way to the charts. Without the function, the line is the one above
  (feature detection, as `chartsUrl`). The same line, so the same links, on the in-flight step (F95). The secondary line stays one
  element: no new chip, the tab keeps its seven elements at most.
- **« Sur la carte »**, a text button in each side's title when the aerodrome has data, sets `#maps?choose=dep|arr&icao=…`; the Map
  comes back with `location.replace('#fuel?focus=arr&rwy=25&star=ID&app=ID&apptrans=none')`, every key of the side in one trip among
  `rwy sid star app apptrans` (lower case; `none` = « Aucune »; a missing key leaves its family as it was; no SID / STAR transition).
  Fuel consumes them together with `focus` at mount (`ctx.consume`; `apptrans` into `appTrans`) and, once the side's records are drawn,
  applies them through the path of a choice: one drawing, one write, one line saying what changed. Only « none », a runway offered for
  that aerodrome, or a record of that side's aerodrome (right kind, not doubtful) is admitted; anything else is ignored (F41).
- **The quote runs on the procedures path** (before the start): with procedures chosen and read (`CF.loadProcedures`), the distance is
  the last point's `nm` of `CF.flownPath(CF.expandedPath(flight, procs))`, the level steps are the route points' `alt_ft` at their
  `nm`, `quote.legs` has one `{ id, min, origin }` per flown point and `profile.path` is the planned vertical path (`progress.js`
  `verticalPath`: nm strictly increasing; the model's climb, cruise and descent, then the constraints without a vertical jump — a
  ceiling in the descent pulls the path down only from where the model's descent gradient, taken back from it, meets the cruise; a
  ceiling in the climb holds the path level up to it; once the descent has started the path never rises, so a floor or a missed
  approach does not lift it). The procedures' altitude constraints reach `profile.path` only, not the quote's level steps: fuel and time
  count the distance. Without procedures: the route's points, legs with origin `'route'` (F15, F23).
- **After the start** the card is in step 5 and both sides stay editable: a change rewrites `route.procedures`, `quote.legs`,
  `profile.path`, the progress length and `quote.legsAt` (the time of the last rewrite of the legs or the vertical path); the block,
  trip, minutes and the rest of the quote do not change and no new quote is made (F16).

### 9.5 Step 3 — Weather

- **Level and wind**: the level (FL), the climb goal (§ 7), wind direction and speed (speed only or nothing: a range), ISA deviation;
  IAS and rate for the manual goal (F3 for their units).
- **ISA from the METAR**: once the weather is read, a line proposes the departure METAR's deviation: temperature − (15 − 1.98 ×
  aerodrome elevation in thousands of ft), the elevation from aerodb (`aerodromes({ icao }).elev`, ft), else the METAR's (m), rounded to
  1 °C; « Use ISA … » writes it into the flight and into the quote settings (`isaDev`), which a flight without a deviation starts from;
  a typed deviation is kept there too (no case).
- **Real weather** and the aerodromes of the corridor: § 10; the winds aloft table: § 11.

### 9.6 Step 4 — Result

- **Quote settings** (SOG-0059 (2)): the first fold of the step, closed at opening, titled with the fuel unit of the quote
  (« Réglages du devis · lb/h »): taxi and reserve minutes, contingency, weather corridor, displayed units, « débit de ce vol »
  (F100). The step keeps six cards (rule 13). Its fields and those of the Weather card share one grid (SOG-0058, `.fu-pairs`): the
  label left in a fixed column (11em), the value right, centred on its label, the unit in the label; several pairs a row on a wide
  screen; a long label wraps without moving the fields (F105, 390 and 1280).
- **Density altitude** (folded): a chart with the ISA deviation across (−20 to +40 °C, widened to the flight's and the departure's) and
  the density altitude up, one line per pressure altitude (`FlightPerfModel.isa(h, dT).sigma` inverted by bisection); the flight's
  deviation (vertical), the ceiling (`cruise.ceilingFt`, else the model's, horizontal) and their crossing, the pressure altitude where
  the ceiling is reached at that deviation (bold), and the departure from the METAR (pressure altitude = elevation + 27 ft/hPa ×
  (1013.25 − QNH)); two lines under it give the departure's pressure and density altitudes and the effective ceiling (no case).
- **Level decision**: the whole trip's fuel (solid) and time (dashed) by level, extrapolated beyond the ceiling (dotted), the levels
  that cannot be flown shaded, the ceiling, the least fuel (dot) and the fastest (square), the plan's level (vertical line) and the
  plan's real quote (a diamond on each curve, its legend line). The fuel axis is in the **displayed** fuel unit. A tap sets the level
  (rounded to the series' step, within the flyable levels); two buttons take the least-fuel and the fastest levels (F80 levels bench
  for the series; no case for the drawing).
- **Result**, sticky at the bottom: block fuel (a range when the wind is unknown), trip (SOG-0553: a range too when the wind is
  unknown, « bas–haut kg » as the route line writes it, the same band as the block: `tripLow`, `tripHigh` of the quote; its tiles
  then laid out `max-content max-content minmax(0,1fr)`, nothing cut at 390), time, top of descent, approximate source and
  MTOW warnings. On a phone, about 100 px at 390 px: a context line on **one line** (ellipsis, the full text in `title`) — « FA50 ·
  F-GXXX · Block · FL060→090→110→070 · wind ARPEGE FL060 », the aircraft of the quote first (SOG-0060: type, registration, « estimation
  du type » when no sheet serves; a button that opens the step Flight with the aircraft search focused; F101), then the fuel unit of
  the quote (« lb · lb/h », SOG-0074, F108) (levels joined by → without spaces, « FL » once, the wind source short, « unknown wind » for a
  range); the big figure at `--sog-h2` under 760 px of module (`--sog-h1` above); then three tiles on one row, label and value each on
  one line: « Trip » (fr « Délestage », de « Strecke », es « Trayecto »: the word of the quote table, ONE word for the trip fuel on the screen, the route columns too; no tooltip repeating it — the ergonomist, 19 Dec 2026, case K2058), « Time » and « TOD », labels at `--sog-size-xs`, values at
  `--sog-h3`, TOD's value without « before », the full name in each tile's `title`. A started flight shows « Flight started at hh:mm ·
  for 1 h 12 ». Module-scoped rules on `.f-bar` and `.f-tiles` (F2). A phone in landscape (`(orientation: landscape) and
  (max-height: 500px)`, SOG-0913, F434): the context line, then the block and the three tiles on ONE row (label and value of each tile
  inline), a quarter of the height at most (55 px at 844×390); the TOD tile says its label « TOD → LFXD » (`data-short`; « TOD » alone, `TX.todXs`, beside a trip written as a range or without an arrival code); never an ellipsis
  nor a second row; a tablet (1024×768) does not match the rule.
- Folded under the result: **Open in ▾**, the V2 links (`frame/lib/external_links.js`): SimBrief dispatch prefilled (departure,
  arrival, type, route points, registration, callsign, alternate, level), SkyVector (`?fpl=` with the speed / level group, departure,
  points, arrival), Navigraph and ChartFox (departure and arrival pages); plain links in a new tab, an entry greyed with what it lacks
  (no case). The quote's **details** (taxi, climb, cruise, descent with time and distance, contingency, reserve, block, in full
  words; the contingency, final reserve and supplement lines say their rule, then the « Repères » block, § 3 bis); the **climb instructions** (their title says the sheet's climb rpm, « Consignes de montée · Montée : 8000 rpm », from
  `climb.rpmNominal` only, nothing without it, SOG-0061, F104; a drawing of altitude against time with the IAS at each reading, then
  the table: throttle, RPM, IAS, rate, fuel flow, Mach, time, fuel); the **quote settings** (taxi and reserve minutes, contingency, displayed units, this
  flight's cruise fuel flow, the weather radius) (no case).
- **Display units** (the settings fold, one row of four selects that wraps on a phone): fuel kg / lb (`displayUnit`), speed kt / km/h
  (`displaySpeed`), altitude ft / m (`displayAlt`), distance NM / km / SM (`displayDist`); defaults kg (the sheet's unit), kt, ft, NM;
  saved with the quote settings. The conversion is the screen's (invariant 3): `FuelModel.convertFuel / convertSpeed / convertAlt /
  convertDist` are the arithmetic; the screen has one set of helpers per quantity (`speedTxt`, `altTxt`, `distTxt`, the vertical speed
  per minute of the altitude unit), each with its number-only, input-field and parse counterparts and its unit symbol (not translated);
  every number and unit label of the Plan goes through them. Typed input is parsed back to the model unit, rounded to 0.01 of it when
  the unit differs, so a whole number typed in the displayed unit shows again unchanged (100 km → 54 NM → 100 km); displayed values are
  rounded to the whole number; changing a unit redraws the fields and leaves the current flight untouched. **Flight levels stay flight
  levels** (FL120) whatever the altitude unit — the level field, the level decision, the sticky result and the climb drawing's target;
  the altitude unit shows where an altitude is a value (the climb table's altitude column, the vertical rate column and the manual rate
  field, the level in metres beside the FL in the sticky result when the unit is not ft). The Sheets screen keeps the sheets' own
  units (F3).

### 9.7 Step 5 — Departure

- **« Aides radio »** (SOG-0200, 11 Nov 2026; the user: « sur l'écran 5 : la liste des VORs qui servent à guider, c'est une option,
  mais surtout l'ILS choisie. un seul coup d'œil, les infos utiles »): a card under the summary — first the ILS of the chosen approach
  (the line of the procedures' card: « ILS 13R · TST 110.30 · axe 134° · DME », `P.approachAid`), then **the nearest aids** (SOG-0906,
  the ergonomist's choice A, 10 Dec 2026; F423) under the sentence of their rule — « Les plus proches du départ. » before the flight,
  « Les plus proches du prochain point. » once started (the next point of the planned progress) —: five at most within 100 NM, nearest
  first, each with its kind, frequency, bearing and distance (« ZZV VOR 113.70 000° · 12 NM »), the same reading as the Map's follow-up
  (`aids.js` `aidsAt`, `nearestOf`); then, folded by default, « Sur la route (n) »: each route point (between departure and arrival)
  that carries the name of a VOR / DME / TACAN of the base within 1.5 NM (`aerodb.navaids`), in the order of the flight, with its kind,
  frequency and leg (« LFRS → NEPIX »). Nothing invented: « Aucune aide radio en base pour ce vol. » only when the base has no aid at
  all there (no ILS, none within 100 NM, none on the route). F140, F423.
  The block is drawn by the component shared with the Map, `aids.js` (SOG-0843 L1: `aidOf`, `routeAids`, `nearestOf`, `approachIls`;
  SOG-0906: `aidsAt`, the one reading of both screens; `nearReader`, `routeReader`, `fuelHtml`): the same kinds, frequency, 1.5 NM and
  100 NM, one place for both screens.
- **`#fuel?focus=direct`** (SOG-0843 L1, « Direct vers… » of the Map's flight panel; case D376): on a started flight, step 5 Departure, the card of the direct (SOG-0088) shown, scrolled to and its field focused, empty — the pilot names the point; on a flight not started, nothing (the Map shows the link only in flight). `#fuel?direct=<ID>` is unchanged.

- **Summary**: one page — aircraft, departure and arrival named in full (`LFRS` and its name, before and after the start), normalised
  route, level and steps, wind and source, block fuel; the planned times name the first and last point when they are those aerodromes
  (F47).
- **« Start the flight »** (§ 12) writes `current_flight.started = { at, by: 'fuel' }` and opens the Map (F16 starts one); « Cancel the
  start » after a question (F81).
- **IVAO and VATSIM** (SOG-0752 reopened, 7 Dec 2026; the user: « une route périmée est une route. libre à ivao d'accepter ou non. ok
  pour le warn, mais tu envoies. », « champ refusé par le contrôle (mal formé) ne part pas. »): « Déposer sur IVAO ↗ » and « Déposer sur
  VATSIM ↗ » are here, under « Démarrer » (`[data-netrow]`), no longer at step 2 (« Copier pour Eurocontrol » stays there).
  Without any network identifier: « Pour déposer le plan sur IVAO ou VATSIM, renseignez votre identifiant dans Réglages › Identité. »,
  the link on « Réglages › Identité » (`#settings?card=identity`); else the button of each identifier.
  - IVAO is greyed offline only. Its address (`fpl_ivao.js` linkOf) carries what exists and holds its form: a stale route and its
    time ARE sent, « Prérempli tel quel, à vérifier sur la page IVAO : route (périmée). »; LEFT OUT and said in « Ne sera pas
    prérempli sur IVAO : {liste}. Le reste du plan le sera. » (the second sentence only when a field of the pilot is still written):
    no route → « route, durée et vitesse de croisière (pas encore de route) » (« route et durée » when a speed is known); a route without
    a quote → « durée et vitesse de croisière (pas de devis) » (an absent field is never « forme refusée »: the fields grouped by cause,
    the most upstream one carrying those that follow from it; « pas de devis » is the screen's word); an address too long → « route (trop longue pour l’adresse) », the
    time kept, never a route cut; each field refused by its form rule (fpl.js `errors`) → « {nom} (forme refusée) », the name as
    fpl.js TX.err says it; a character outside the alphabet is looked for in the route and in the remarks, and only the free field
    that holds it is left out. The left-out line first, the stale-route line under it. After the gesture: a field left out → « Plan
    de vol ouvert sur IVAO, incomplet : à compléter sur la page d’IVAO. »; only the stale route → « Plan de vol ouvert sur IVAO : à
    vérifier avant de déposer. »; a sound plan → the check and its sentences, which send to « l’étape {Route} ».
  - Under each button, ONE line, one key with the network as parameter (`fpl_ivao.js` TX.line, the ergonomist, 15 Dec 2026): « Nouvel
    onglet : connexion {r} requise, plan de vol prérempli. Rien n’est déposé sans votre validation sur la page {r}. »; the stale-route
    line is one key too (TX.doubt, « … sur la page {r} : … »). The touched texts are in four languages (out of the SOG-0680 debt).
  - VATSIM PREFILLED (the user, 15 Dec 2026: « remplir le fpl vatsim. utiliser « ?raw=<CHAINE_ICAO_FPL> ». on sait déjà faire le fpl
    icao. url : https://my.vatsim.net/pilots/flightplan/beta »; Sécurisation's written opinion, FAVORABLE): « Déposer sur VATSIM ↗ »
    copies the whole text of the plan (fpl.js `message().text`, unchanged) THEN opens, in the same gesture, `HOST?raw=` +
    encodeURIComponent(that text) (`fpl_vatsim.js` urlOf, the only builder; one key, no « & », no CID nor token; HOST a constant).
    Its line adds « Le plan est aussi copié : collez-le si la page ne l’a pas repris. ». The address is at most MAX_URL (8000, IVAO's);
    beyond, the page WITHOUT parameter, the plan copied, « Trop long pour l’adresse : le plan est copié, à coller sur la page. ». A
    stale route leaves as it is (« Prérempli tel quel, à vérifier sur la page VATSIM : route (périmée). »); greyed without a plan (« Pas encore de plan de vol : choisissez une route à l’étape {Route}. »), by a
    refused field (« Le plan ne peut pas être copié pour VATSIM : {l}. À corriger à l’étape {Vol}. » — or {Route}, or « aux étapes {Vol}
    et {Route} », a closed table field → step; the names are those of the bar of steps, TX.stepNames, never retyped; the
    items of the lists without article), and offline. F410, F411, F412, K1748; F374, F378, F406 read the buttons here.
- **Special handling reason STS/ (the ergonomist, 23 Dec 2026; K2694)**: under « Identifiant », in the fold « Plan de vol OACI (relecture) »,
  a select « Traitement spécial (STS/) » (`fpl_sts.js` fieldHtml, `data-k="sts"`): « Aucun » first, then the thirteen codes of the Doc 4444 (ALTRV,
  ATFMX, FFR, FLTCK, HAZMAT, HEAD, HOSP, HUM, MARSA, MEDEVAC, NONRVSM, SAR, STATE), each option saying the code and a SHORT meaning (25 signs at most in each of the four languages, so that no label is cut in the closed select at 390:
  « HOSP — vol sanitaire »; `fpl_sts.js` TX.codes); under the field, when a reason is chosen, ONE line in ordinary ink with its full meaning as a sentence
  (`[data-fplstsmean]`, « Vol sanitaire déclaré par les autorités médicales. », TX.full; nothing for « Aucun »; `set()` redraws it). **ONE reason at a time**: the Doc 4444
  admits several, but the multiple entry stays closed until a need opens it. **Never pre-filled** — not from the mission, not from its family
  (HEMS does not give HOSP): the field stays empty until the pilot chooses. It is a datum of the FLIGHT, kept with it (`flight.fpl.sts`,
  `FUEL_FIELDS` « fpl »), not a state of the screen; `stsOf` (`fpl_sts.js`) is the one reader — fpl.js writes `STS/<code>` BEFORE `PBN/` in item 18
  and the IVAO link receives it through `item18` (`fpl_ivao.js`, unchanged); « Nouveau vol » empties it (`fpl: null`).
- **Flight plan for the simulator**: three buttons — « .fms (XP 11/12) », « .fms (XP 10) », « .pln (MSFS) » — download the route and the
  chosen procedures (`frame/lib/fms.js`; 44 px; disabled under two placed points; named `LFRS-LFML_<day>.<ext>`) (F61, F60).
- The procedure card after the start (§ 9.4), and the « Planned progress » card (§ 12).

### 9.8 Sheets

A read-only list (the editor is Maintenance's): sorted by category (helicopters, turboprops, jets, piston engines, others: aerodb
`classify`), then by name; each sheet gives its name, type, unit, origin, what is missing by family (« À compléter : régimes, vitesses… »
or « complète »), its date; the sheet of the current flight is marked; « Utiliser » sets it for the flight; the name and « Modifier dans
Maintenance » are plain links to `?app=maintenance#aircraft?sheet=<id>`, same tab; then the airline's types without a sheet (aerodb
`fleetTypes()`: a type is covered when a sheet's ICAO code, type or id resolves to it), « Type de la compagnie (n appareils) », with
« Créer dans Maintenance ». A row gives its text the width, the name on one line; under 480 px of module its actions go under the text.
No field, import, preview or removal here (F79).

### 9.9 The flight brief (`brief.js`, `brief_view.js`, `brief_ctl.js`; 23 Dec 2026, cases F480 to F485)

The user's need (« un vrai brief pré-vol »), from the mock-up he validated the same day (`maquette/brief.html`, states `#normal`, `#alerte`,
`#print`): ONE page that gathers what Fuel already knows of the flight. It **computes nothing new and reads nothing new** (no request, no
await): every figure is read from the quote in memory, the weather card, the procedures card (`P.viewOf`), the nav plan written in the
flight (`flight.quote.nav`), the hours of `wx_hours.js` and the aids of `aids.js`. What has no source today is left out, never guessed. One exception
since 29 Dec 2026: the day and night of the flight (§ 9.10), computed from the date and the positions, which needs no source.

- **Where it opens.** A « Brief » button at the top of the summary card of step 5 and, at the end of the Result step (step 4, where the pilot concludes), ONE
  line « Voir le brief du vol » in the link style (`[data-briefslot2]`, same `data-do="brief"` route), both present only while a quote exists (`quote.hasFuel`:
  no dead button). Not in the sticky result bar: its context line is one ellipsised line (the quote's route, level, wind) and no room was
  measured at 390. It opens as a panel that takes the place of the Plan in the module's column (the Plan keeps its width, loses its height
  and its focus; no overlay on the Map), focus moved to its ✕, Escape closes, focus goes back to the button. No address hash: `?view=` only
  names the screens of the module (Plan, Sheets). The brief is rebuilt when opened and each time the screen refreshes while it is open
  (nothing is rewritten when the HTML does not change; an unfolded fold stays unfolded). It writes nothing anywhere.
- **Parts, in the mock-up's order.** Head (`DEP → ARR`, date, block-off and arrival hours Z, type and registration, level, alternate);
  « Non lus pour ce vol »; « Points d'attention »; « Carburant »; « Masses »; « Météo »; « Route »; « Heures »; « Plan de navigation »;
  « Cartes et aides »; foot. A part with nothing to say is absent (masses not computed say why in one sentence; weather not read says so).
- **« Non lus pour ce vol »** (always first, in the warning style): the closed list of what the brief does not read — NOTAM, SIGMET, real
  activity of the zones. SIGMET leaves the list only when a source named `sigmet` has been registered (`setBriefSource('sigmet', fn)`,
  `brief.js`) AND its answer says `read: true`; its `on` items then become points of attention. Nothing else is registered today.
- **« Points d'attention ».** A closed, ordered list of rules (`RULES`), each a pure function of the gathered data returning
  `{ level, text, source }`, red first: (1) fuel carried under the quote (the sentence of the « Chargement » block, `load_view.js`
  `fuelSaid`); (2) the quote over the tanks' capacity (`capLine`); (3) a mass limit exceeded (the sentences of `mass_view.js`, the
  passengers' own sentence when they are the cause); (4) the alternate refused by the existing check (`altn_check.js`, the sentence of the
  alternate's line, kept in `S.altnSay`). Then amber: (5) arrival or alternate IFR / LIFR at its hour — the weather card's category, ceiling
  and visibility in words, a TEMPO group « par moments », a PROB group its figure (« probabilité 30 % », narrow no-break space before the %; the TAF gives it, never « probable »); (6) tailwind or crosswind beyond the thresholds on the
  runway chosen in the procedures card (its reasons, and « Prendre la 31L (vent de face) » when another runway has the headwind); (7) the
  registered sources (SIGMET); (8) a METAR older than one hour or a TAF older than seven (the bounds of the automatic reading); (9) the
  flight date in the past (the sentence of step 1); (10) no weather read (« Météo non lue. »). Nothing to say: ONE sentence, « Rien à
  signaler dans ce que le brief lit. ». Never colour alone: each point carries its word (« À corriger », « À surveiller »). The icing line of
  the mock-up has no source (Atmosphere publishes nothing to other modules) and is not there. A rule that throws is dropped, the others stay.
- **« Carburant »**: the lines of the Result step with its words (taxi, trip with its time, contingency and final reserve with their rule,
  alternate with its distance, supplement when not zero), « Devis » (a wind RANGE quote shows its range and says « vent inconnu : fourchette »),
  « Emport » (follows the quote or the pilot's value, red with its sentence under the quote), then the three « Repères » (`policy_view.js`
  `reperesOf`, shared with the block of the Result step). A landmark is its label, its quantity in its own cell at the right, and its reason
  UNDER the label on the full width, in the grey of the precisions, without brackets (ergonomist, 29 Dec 2026, from the user's « condense.
  tel que je le vois, ça prend 60% d'un iphone. »: beside the quantity, in a narrow cell at 390, « (vent inconnu : borne haute) » took
  three lines). No word changes; the copied text keeps « label (reason) : quantity ». Case F508.
- **« Masses »**: load (passengers × the flat 100 kg, mission cargo), zero-fuel / take-off / landing against their limits, the source of the
  limits and the unknown ones, as the block of the detail says them (`mass_view.js`).
- **« Météo »**: one block per aerodrome (departure, arrival, alternate): category chip with its word, « METAR hh:mmZ » or « TAF pour hh:mmZ »
  (the card's own phrase), then **the raw message of the METAR and of the TAF**, one line each, in full ink and fixed pitch (never the small
  muted line), the runway wind components when a runway is chosen. Then « En route »: mean wind and its head / tail component, the ISA
  deviation, the source and the run of the forecast, the hours of passage.
- **« Route »**: the route text, the distance, departure runway + SID, STAR + approach, the ILS line (`P.approachAid`), TOC / TOD
  (`quote.climb.nm`, `quote.descent.nm`). **« Heures »** (UTC): block-off (the flight date, else now), take-off (+ the taxi minutes),
  landing (`flightClock`); « Autonomie » since 29 Dec 2026 (§ 9.12; `autonomy.js` only compares quantities). **« Plan de navigation »**:
  the rows of `nav_plan.js` (point, magnetic track, NM of the leg, hour, fuel, fuel on board); folded under « Voir les n lignes », open when
  printed. **« Cartes et aides »**: the chart links the procedures card already shows (`P.viewOf(side).charts`, the answers of aerodb already
  kept: nothing is asked), the aids of the route (`aids.js` `routeReader`). Foot: « Brief établi à hh:mmZ par Carburant. Ce n’est pas un
  dossier météo officiel. … ».
- **Print** (« Imprimer » → `window.print()`): the mechanism of the report's sheet (`modules/report`): while the brief is open it alone prints
  (everything else is `display:none`, its ancestors lose any height and scroll), black on white, A4 portrait, the buttons hidden, the folds
  opened (`beforeprint`) and folded again (`afterprint`), two columns for the short parts, `break-inside: avoid` per part, no fixed height.
- **Files.** `brief.js` (pure: the model, the rules, the registry; testable in node from a hand-made input), `brief_view.js` (texts in four
  languages, CSS including print, HTML), `brief_ctl.js` (gathers from the screen, button, panel, focus, print). The procedures card gained
  `viewOf(side)` (read-only: the chosen runway's wind by its own `runwayWind`, the chart links already kept).

### 9.10 Day and night of the flight (`daylight.js`; 29 Dec 2026, cases F500 to F502)

The pre-flight inventory's W33 and part of T2 (`PREFLIGHT_GAPS.md`): a brief says when the sun rises and sets at both ends and whether the
flight is flown by night. **Computed, no source, no request**: the sun's position follows from the date, the latitude and the longitude (the
short almanac formulas, about 0.01° on the sun's position, hence the minute at inhabited latitudes; near the polar circles, when the sun
grazes a threshold, a minute of gap is possible). It is the ONE thing the brief computes that the screen did not already hold (§ 9.9).

- **Two thresholds, aviation's.** Sunrise and sunset: the upper limb on the sea horizon, mean refraction included (the centre at −0.833°).
  Night: between the end of the evening civil twilight and the beginning of the morning one (the centre under −6°). Hours are those of the
  ground: neither the terrain nor the flight's altitude counts (the rule is read on the ground).
- **`sunDay(lat, lon, t)`**: the solar day that contains `t` (from the nearest solar noon − 12 h to + 12 h): `dawn`, `rise`, `set`, `dusk` in
  seconds UTC. An hour that does not exist that day is `null` and SAID: `sun` (`'night'` the sun does not rise, `'day'` it does not set) and
  `light` (`'day'` no night, `'night'` night all day). No coordinates or no hour: `null`, never a default.
- **`flightLight(points, t0, t1)`**: between take-off and landing on the flown path, `{ depNight, arrNight, nightMin, totalMin, changes }`,
  each change with its hour to the second. The position at an hour is taken at the same FRACTION of the distance as of the time (constant
  ground speed): the error on the hour of a change stays under a minute unless the flight runs along the day's limit. An approximation,
  stated here, not on the screen: the line gives an hour to the minute.
- **In the brief** (« Heures », UTC as the part says), under the three hours: « Soleil à LFXC » and « Soleil à LFXD » — « aube 07:03 · lever
  07:41 · coucher 15:56 · nuit 16:33 », at the take-off hour for the first placed point of the path and at the landing hour for the last —
  then « Jour et nuit du vol »: « de jour », « de nuit », or « la nuit tombe à 16:43 · 47 min de nuit » (« le jour se lève à … » at dawn; one
  item per change). The time by night is a DURATION in unit words (`fmtDur` of `frame/lib/time.js`: « 47 min », « 1 h 05 »), never the shape of
  an hour beside an hour (ergonomist, 29 Dec 2026).
- **The sun row is cut in its middle, by construction** (ergonomist, 29 Dec 2026): two unbreakable halves, the morning (« aube … · lever … »)
  and the evening (« coucher … · nuit … »), on one line when there is room, two otherwise, never four, never a middle dot at the end of a
  line (the dot between the halves is drawn by CSS and falls outside the frame at the start of a line; `hoursOf` gives `halves`). The label
  is on its own line and the value UNDER it on the full width of the part: beside the label, the cell of a narrow card (the two-column
  layout at 1280: 95 px) is narrower than a half (165 px), which would be clipped. « nuit toute la journée » is one half.
- **Past midnight.** The departure's row is the solar day of the TAKE-OFF, the arrival's the solar day of the LANDING (F501: 23:00Z → 00:30Z). A polar day says « le soleil ne se lève pas », « le soleil ne se couche pas », « pas de nuit », « nuit toute la journée ».
  The three rows are absent without two placed points or without the flight's clock.
- **No point of attention.** A night landing is not a fault and the flight rules are not known to the quote (the FPL always says IFR): the
  brief states the fact in « Heures » and judges nothing. When the flight rules exist (inventory C1), a VFR flight ending by night becomes a
  point.
- **Files.** `daylight.js` (pure; `sunElevation`, `solarNoon`, `sunDay`, `isNight`, `flightLight`), `brief_ctl.js` (`lightOf`: gathers), `brief.js`
  (`hoursOf`, exported: the rows), `brief_view.js` (the words, four languages).

### 9.11 The brief as text (`brief_text.js`; 29 Dec 2026, cases F503, F504)

The inventory's O5 (`PREFLIGHT_GAPS.md`): a brief is pasted elsewhere — a message to the crew, a note, the simulator's notepad. « Copier », before
« Imprimer » in the bar of the brief, puts the brief ON THE SCREEN on the clipboard as plain text.

- **One model.** `textOf(m, tt)` reads only the model of `buildBrief`, the one the panel draws (kept at each draw in `S.brief.model`): same
  parts, same order, same sentences. Nothing is computed again, nothing is added. A part with nothing to say is absent, as on the panel.
- **Shape.** Parts separated by an empty line, their title in capitals with the side word in brackets (« CARBURANT (kg) », « HEURES (UTC) »);
  one fact a line, « label : value », a note in brackets after the label; a point of attention is « - À corriger : … (source) »; the
  navigation plan one row a line, cells separated by « | ». No column aligned with spaces: the text is pasted into proportional fonts. A
  line already in safe HTML (the ILS) keeps its words only. The chart links are left out (addresses of this device); the aids are kept.
- **The screen says ONE thing, the true one** (SOG-0468; ergonomist, 29 Dec 2026; `copyText` of the frame). Copied: the note « Brief copié. »
  — an information that goes by itself, never a note with an action — and NO field on the screen. Refused (a tablet served in http): the
  text shown selected in a multi-line field under the bar and the module's « Copie impossible ici : le texte est affiché, copiez-le à la
  main. », never « Brief copié. ». Both notes share ONE key (`fuel-brief-copy`): the note of a gesture replaces the note of the gesture
  before. In each language the note uses the word of the bar's title (« Flugbriefing kopiert. »).
- **The fallback field goes by itself**: at the next successful copy, at a redraw, at the cross of the brief. It is named (the bar's
  title), cannot be resized by hand, and is not printed (nor are the buttons). Copied IN the gesture: nothing is awaited first.

### 9.12 Endurance of the flight (`endurance.js`; 29 Dec 2026, cases F506, F507)

The inventory's T3 (`PREFLIGHT_GAPS.md`): how long the fuel carried keeps the aircraft in the air, and until what hour. § 9.9 said « no
Autonomie line: `autonomy.js` compares quantities and gives no duration »; the duration now has a rule, read from the quote alone.

- **The rule.** Endurance = the FLIGHT TIME of the quote + the time the fuel left at landing lasts at the HOLDING flow of the quote's final
  reserve (`reserve / reserveMin`: the flow at which the quote already counts its 30 or 45 minutes). Left at landing = fuel carried − taxi −
  trip. Everything that is not the trip (contingency, alternate, final reserve, supplement) is thus counted as holding time at the arrival:
  the prudent reading of a fuel that has no destination yet. Rounded DOWN to the minute: an endurance is never rounded in its favour.
- **The fuel carried** is the pilot's value of the « Chargement » block when he set one (converted from kg to the quote's unit), else the
  block of the quote. A fuel carried that does not cover the trip gives LESS than the flight time: the fuel at take-off at the mean flow of
  the trip (the red point « Sous le devis » already says the fault).
- **Wind unknown** (the quote is a range): the HEAVY trip (`tripHigh`), hence the shorter endurance, and the row says « (vent inconnu : borne
  basse) », the words of the landmarks — in the brief as a second half, « 2 h 07 · jusqu’à 20:17 · vent inconnu : borne basse », the row cut like the sun rows (label above, two unbreakable halves: beside the label the value fell on four lines at 1280). Never an optimistic figure given as sure.
- **No source, no row.** No final reserve to read the flow from, no flight time, no quote: `null`, never a supposed flow.
- **In the brief** (« Heures »), right under the landing hour: « Autonomie » — « 2 h 16 · jusqu’à 18:16 », the duration in unit words (`fmtDur`),
  the hour counted from TAKE-OFF. The copied text carries the same row. The words are those of item 19 « E/ » of the flight plan in each
  language (« Autonomie », « Endurance », « Höchstflugdauer », « Autonomía »; ergonomist, 29 Dec 2026). It counts ALL the fuel carried at
  take-off, final reserve included: it is not the hour until which one may fly, and the help says so.
- **ONE endurance in the module.** `fpl.js` computes none today (item 19 is not written, inventory C1). The day the flight plan writes its
  « E/ », it takes `endurance()` of `endurance.js`: never a second calculation.
- **A fuel carried that does not cover the flight** still says the truth: a duration shorter than the flight and an hour BEFORE the landing
  (F506: 1 h 08, until 17:08 for a landing at 17:38), never a negative holding, never an empty row. The red point « Sous le devis » does the rest.

### 9.13 Terrain along the route (gap R1; 29 Dec 2026, cases F509, F510, F511)

- **Need.** The brief said nothing of the terrain: the grid MORA was on the map and was the floor of « Auto » only.
- **Rule.** The highest MORA of the one-degree cells the route crosses — `routeMoraFt` of `auto_limits.js`, the SAME reading as the floor of
  « Auto », never a second one — read ONCE per route from the local base (`aerodb.mora`, no network) by `brief_ctl.js`; the open brief
  redraws by itself when it arrives. A row of « Route », « Relief de la route »: « MORA 8 350 ft »; some cells unknown to the base:
  « MORA ≥ 8 350 ft · lue en partie » — a partial reading is a KNOWN MINIMUM, the cells not read may be higher, it is never written as a
  complete value (ergonomist, 29 Dec 2026); no cell known: « MORA non lue ». The row is cut like the sun rows (label above, unbreakable
  halves): beside its long label it widened the label column and squeezed every value of « Route » at 1280.
- **What is not read is said at the head**, by the existing banner « Non lus pour ce vol : … », no second one: not read — not yet, or no
  cell known — « relief de la route »; read in part: « relief d’une partie de la route ». A brief copied or printed before the reading
  arrives is therefore never silent about the terrain; the copied text carries the banner.
- **Attention point (amber).** A flight level under that MORA: « Niveau du vol sous la MORA de la route : FL055, MORA 8 350 ft. »
  (« MORA ≥ … » when read in part), source « Carte : cases MORA ». « Sous la MORA », never « sous le relief »: under the MORA one is under
  the margin, not under the ground. Said, never refused — the rule of « Minimum : FL… » under the Level field. Cases F509, F510, F511.
- **Per leg, in the navigation plan of the brief** (case F512): a last column « MORA ft », the highest cell of each leg, read with the
  same `routeMoraFt` pair of points by pair (`d.terrain.legs`: `routeLegsMoraFt` and `navMora` of `auto_limits.js`, re-exported by `brief.js`; the Map's navigation plan reads the same two, case K3333). A row finds its point by its name in the order
  of the path; a TOC or a TOD takes the value of the WHOLE leg it cuts (prudent: the cut part may not cross the highest cell); a leg read
  in part: « ≥ 8 350 »; nothing read: « — ». The copied text carries the column. The Map's own navigation plan is not changed.
- **Known limit at 390** (admitted by the ergonomist, 29 Dec 2026): the seven columns fit the frame with the widest plausible values
  (measured in the four languages, F512), barely. A point name wider than five wide letters, or a fuel of six digits (a heavy in pounds),
  makes the table scroll in its own frame, and the MORA column is then the first to leave the screen. A lot of its own if a tester meets it.
- **Not done.** MEA / MSA, the cold correction (W32), the level of each row checked against its own leg: still open in R1.

### 9.14 Oxygen on a piston aircraft (gap R5; 29 Dec 2026, case F513)

- **Rule** (ergonomist, 29 Dec 2026). ONE amber attention point, a fact to watch and NOT a regulation: the cruise level is above 10 000 ft
  (`OXYGEN_ABOVE_FT`), the engine is a piston one (`FuelPolicy.engineClass`, the class the quote already knows), and the sheet does not say
  « Cabine pressurisée » true. « Croisière au FL120 : oxygène à prévoir si la cabine n’est pas pressurisée. », source « Fiche de
  l’aéronef ». Never a refusal.
- **Why conditional.** `pressurized` is a boolean whose default is false and no base fills it: a false may be a field never touched, and
  pressurised piston aircraft exist. The sentence stays true in every case; ticking « Cabine pressurisée » on the sheet silences it.
- **Not written on purpose.** The 13 000 ft and 30 minutes of the operating rules: read in no text here, and they vary with the operation.
- **Admitted limit.** Turbine, jet or unknown class: nothing — an unpressurised turboprop at FL120 does not get the point. A field with three
  states (yes, no, not filled) would lift it: noted by the ergonomist for AeroDB and Features after beta 1.

### 9.15 Trend and RVR of the METAR (gaps W23, W24; 29 Dec 2026, cases F514, F515)

The brief shows the raw METAR of each aerodrome already, so a trend or an RVR is on screen, in code. The ergonomist's decision (29 Dec 2026): the attention POINT is the function; a line in
plain words exists only when it says something. Nothing is decoded in the module: `brief_ctl.js` asks `trendOf` and `rvrOf` of `frame/lib/metar.js` (the one access; a kept copy of
aviationweather's JSON without the fields is read from its raw text) and sets `trend` and `rvr` on each station; `brief_trend.js` (pure) writes the lines and judges the point.

- **Three states.** Field ABSENT (`undefined`) = unread: ONE name in the banner « Non lus pour ce vol », whatever the number of aerodromes (« tendance des METAR », « RVR des METAR »,
  « tendance et RVR des METAR »), only when a METAR is there. `[]` = read, nothing to say. NOSIG = NO line (the raw METAR above says it).
- **Lines**, muted, under the raw METAR and before the TAF, in the order of the message: one per RVR (« RVR piste 27 : 800 m, en hausse », « de 600 à 1 000 m », « moins de 50 m »,
  « plus de 2 000 m » ; the unit of the entry, m or ft, never converted; no tendency word when the publisher wrote none; a missing sensor: no line), then one per TEMPO / BECMG group
  (« Tendance : par moments de 15:00 à 16:00 Z — visibilité 3,0 km, RA, plafond 800 ft » ; « devenant » for BECMG; FM, TL, AT alone in words; no hours written, none said). The wind is
  figures in the format of the brief's mean wind (« 270° / 15G25 kt »). The CODES of the group stay codes — the present weather (RA, BR; no lexicon of phenomena in this lot), CAVOK, NSW, NSC and a
  layer that is no ceiling (« FEW040 ») ; only a visibility and a ceiling in figures take the words and formatters of the category point: never « plafond aucun » in a trend. A group read
  in part ends with « · non lu : » and the raw rest. The same lines go into « Copier ».
- **The point**, amber, ONE rule by the hour: a TEMPO or BECMG group that gives IFR or LIFR (the thresholds of `category`; what the group does not say — ceiling or visibility — stays the
  METAR's; a group of wind alone changes nothing) makes a point for an aerodrome when the hour the aircraft is there (`when` of the station: the block for the departure, the estimated arrival
  for the arrival and the alternate) falls in the group's window: its written hours; without them, from the observation to two hours after (`TREND_VALID_S`). A BECMG holds past its written
  end, to the end of the trend (the conditions are then established). No flight date: said. For the three aerodromes ONLY when no TAF is read for the aerodrome (the
  trend fills the missing TAF, never doubles it); never a second category point for an aerodrome (the first group that qualifies, in the order of the message). The sentence is the one of the
  TAF point, « LFXC au départ : IFR par moments (plafond 800 ft, visibilité 3,0 km). », BECMG « IFR à venir » (“expected”, „erwartet“, «previsto»), source « METAR 14:30Z · TEMPO ».
- **No point on an RVR**: the suite has no minima; a threshold would be invented.
- **The departure follows the same rule** (ergonomist, 29 Dec 2026; case F516): the category rule read the arrival and the alternate only, so a departure in IFR made no point. It now
  reads the three alike — the category of the weather card at the hour of the aerodrome (the TAF first, else the METAR), then its temporary groups, « au départ » for
  the place.
- **One category point per aerodrome** (ergonomist, 29 Dec 2026; case F517). Before: the base group, then one point per temporary group. Now ONE line, which says the most penalising (the raw
  TAF says the detail): the base group and the WORST temporary group that is IFR or LIFR. « Worse » = LIFR before IFR, then the lower ceiling, then the shorter visibility (`worse`).
  A temporary group of a WORSE category than the base is said after it, with its word and its figures: « LFXD à l’arrivée : IFR, LIFR par moments (plafond 200 ft, visibilité 0,8 km). »,
  source « TAF pour 17:00Z · TEMPO ». The SAME category on both sides: the base alone, with the figures of the worse of the two, and « · TEMPO » after the source when they come from the
  temporary group (« IFR (plafond 600 ft, …) »). A temporary group BETTER than the base (base LIFR, TEMPO IFR): the base alone — an attention point does not announce a passing
  improvement. A fine base: the worst temporary group alone, as before. Assembled from the existing pieces, no new word.

**The Level field** (step Flight; `judgeEntry`, `marquer` of `entry_check.js`; case K2790). Read on LEAVING the field, never on a keystroke.
« 80 », « 080 », « FL080 », « fl80 » are all the level 80 (the prefix FL, any case, a space allowed). Left invalid, the field keeps what was
typed, marked (`aria-invalid`), and ONE line under it — a `.f-field-say` of the frame, `#entry-say-fl`, `[data-entry-say="fl"]`, cited by the
field (`aria-describedby`) — says what the quote keeps: « pas un niveau : le devis garde FL060 » for what is no level (« abc », empty,
« 8000 »), « hors limites : le devis garde FL060 » for a number out of 1 to 600; without a kept level, the sentence « Niveau invalide : … ».
No notification and no tooltip for the level: a sentence is said once. A valid level — typed, « Auto », the curve — takes mark, line and
citation off. The wind fields keep their notification.

**The state of the flight's aircraft** (the ergonomist, 30 Dec 2026; SOG-0992; `aircraft_state.js`, pure; case K3510; units by `frame/lib/fuel_units.js`). Fuel recomputes nothing of the
state: it reads ONE row of `modules/aircraft/fleet_state.js` (position, fuel on board at the last report with its day, next check) and
derives two things for the flight being prepared. **To add** = the fuel carried (the slider's value) − the fuel on board, said under the
slider with the quantity on board and its day, « à ajouter : 2 046 kg (640 kg à bord au 06-10) », « rien à ajouter (…) » when more is on
board; silent — never a guessed number — when the fuel on board is unknown or stale, when its unit does not convert (litres or US gallons
with the kind of fuel unknown: the density is the COMMON rule, `density()` of `frame/lib/fuel_units.js` — the sheet, else the airline's
settings, else the suite's value for the kind —, called there, chosen in ONE place here, `densityOf`), and when the aircraft is not at the departure. **Elsewhere**: « F-XQ34 est à LFXD, pas à LFXC,
le départ du vol. », one line, never a blocking. Known limits, said: the fuel on board is the end of the last report (no refuelling is
recorded anywhere) and there is no age limit — hence the day, always beside the number. **On the screen** (`aircraft_state_ctl.js`, mounted by `load_ctl.js`; case K3511): under the line of the aircraft, the line of state of
`modules/aircraft/fleet_state_read.js` (`sayHtml`, its words, parts `at`, `fuel`, `due` — no hours flown; « révision dépassée de n h » in
orange is its last part, aircraft SPEC § 3 bis), then the « elsewhere » line; under the slider « Emport », « à ajouter », redrawn with the
block, so it follows the slider during the gesture. **The reading** is `stateOf`: the fleet first, the reports (`cr/`) only when the
registration is in the current airline's fleet; it leaves only when the flight has a registration, AFTER the quote is drawn, once per
opening of the screen and per registration; out of the fleet, unread, failed: no line, no message. **All or nothing, and only what the device holds** (`heldCtx`; the
ergonomist, 30 Dec 2026: a state computed on part of the reports would give a stale fuel and aerodrome « avec l'air du vrai »): before any
reading of a report, the question of the frame (frame/INTEGRATION.md, under `data.cached`): `data.holdsAll('cr/missions.yaml')`, then
`data.heldDocs('cr/reports/')`, which gives ALL the reports in one pass, or null when the device does not hold them all at the revision of the
repository tree. No to either: nothing — no line, no « à ajouter », no sentence. Yes: `stateOf` receives a data layer that serves each report
from that pass (no report read one by one), and the rest (the fleet, the settings, the V2 register) by `read(…, { cached: true })` — never an
access to the repository: choosing an aircraft brings no report down. For the same reason Fuel does NOT declare `cr/` nor `airline/` in
`meta.reads` (a declared prefix is brought down whole by the synchronisation pass); what the device holds comes from the screens that
declare them (Mes vols, Compte rendu, Flotte) — data gathers by use. A device that never opened them: no line, no message. Known limit: the fleet file and
the airline's settings are read as the device holds them, without that question.

## 10. Aerodrome weather (`modules/fuel/weather.js`)

- **Source**: the frame's weather layer, `ctx.weather.metar(ids)` and `ctx.weather.taf(ids)` (frame INTEGRATION § 14), which keeps
  each aerodrome 30 min and serves its reserve offline (`cacheOnly`, with the time of its newest METAR); Fuel calls no weather host
  and keeps no copy of its own (an old `cache/fuel/weather.json` is removed from the device once). The TAF is read only when the
  flight has a date, for the departure, arrival, alternate and the stations that have a METAR; without a launcher or a weather key
  the card says « TAF unavailable » and the METAR answers. The card says the source (F80 METAR bench; the layer: frame cases).
- **A read that fails** (the ergonomist, 7 Dec 2026; F409): the alternate's weather criterion says « Météo : non vérifiée — lecture
  impossible ({why}) » with a cause of a CLOSED list only (`wxCause`: today « source météo injoignable », for a source that does not
  answer, the frame's `offline` or `unreachable`); any other error — the frame's unavailable local store (`store: true`) included —
  says « Météo : non vérifiée — lecture impossible. » (`wxFailedPlain`). The text of the exception never reaches the screen, neither
  the line nor the notification of the gesture: it goes to the console and to the diagnostic (`ctx.readFailure`). A failed read does
  not count as asked for the hour (`wxUnmark`): the gesture « Lire la météo » reads again at once; the automatic read waits one
  minute after a failure (`WX_RETRY_MS`, never in a loop).
- **Stations**: the departure, the aerodromes of the route's corridor, the arrival and the alternate. **Corridor**: aerodb
  `aerodromes({ bbox, lite: true })` of each leg's box widened by the radius of the quote settings (`wxRadiusNm`, default 10 NM, 0 to
  50), kept within that radius of the route (projection on the nearest leg), departure and arrival excluded, sorted by distance
  along the route, recomputed when the points or the radius change; an aerodrome without METAR or TAF is left out (F82).
- **The hour each line is read for** (`wx_hours.js` `stationWhen`, F460, F461): the departure at the flight date; a corridor aerodrome at the
  hour of passage abeam it (its `along` distance over the route's length, through the flight's clock, below); the arrival at its ETA (date
  + taxi + the quote's minutes: the rule of `frame/lib/flight_time.js` `etaOf`, the Map's); the alternate at the arrival ETA plus the
  alternate leg's time (`quote.alternate.leg.min`) when the quote has it, else the arrival ETA — no time is invented. The clock (`clockOf`)
  takes the minutes of the PREVIOUS quote (`legTimes`, read from the flight: winds, holds and level changes are in them), else an
  estimate without wind (distance along ÷ cruise TAS, plus taxi), else the flight date (no quote and no speed: as before). Never a loop
  quote → weather → quote: one read, the next natural recompute starts from fresher times. A flight with no date has no hour (METAR).
  Each line says it: « TAF pour 16:40Z », or, when no TAF covers that hour, « METAR 14:05Z · pour 16:40Z ». The runway-wind line of the
  procedure card for the ARRIVAL (`host.wind`) reads the same way: the TAF over the arrival ETA when the flight is dated and a TAF covers
  it (the source then says « TAF pour hh:mmZ »), else the METAR as before; the departure keeps its METAR.
- **Which message**: with a flight date (`current_flight.planned_at`) inside the TAF's validity, the TAF — its base group (the last
  group without change, BECMG or FM covering the time) and its temporary groups (TEMPO, PROB) covering it; otherwise the METAR (F80).
- **Shown per aerodrome**: flight category (LIFR: ceiling < 500 ft or visibility < 1 SM; IFR: < 1,000 ft or < 3 SM; MVFR: ≤ 3,000 ft
  or ≤ 5 SM; else VFR — the METAR's own category when it gives one), wind with gust, head / tail and crosswind on the main runway's
  end closest to the wind (`wind.bestRunwayEnd`: aerodb `bearing`, true, number from `bearing − magVar`), ceiling (lowest BKN / OVC,
  else vertical visibility), visibility in km (« ≥ 10 km » for 6 SM and more), temperature and QNH, weather, temporary groups, a
  warning for CB / TCU, the raw message folded (F80 METAR bench, F62 wind bench).
- **Card**: departure, arrival, alternate, then the corridor aerodromes (folded under « n aerodromes along the route » beyond two);
  each line gives its distance from departure (the alternate: from arrival) (F82 for the folding; no case for the distances).
- **Real weather** (a box): the quote's wind becomes the forecast wind aloft (§ 11); without it, the mean of the surface wind vectors
  of the departure, the corridor aerodromes and the arrival that have one — a direction and a speed (`hasWind`: 00000KT is one, 0° and
  0 kt; VRB or a missing direction is not, and that aerodrome leaves the mean, which comes from the others; the source line names the
  aerodromes kept), each segment between two of them the mean of its ends,
  weighted by its length along the route (at least two aerodromes, else said), an approximation said as such (`weather.js`
  `routeWind`: F80, METAR bench); its source is written under the wind fields; typing a wind unticks the box (no case for the box).

## 11. Winds and temperatures aloft (`modules/fuel/winds.js`)

- **Source**: the frame's weather layer, `ctx.weather.aloft(samples, when)` (frame INTEGRATION § 14): temperature, wind speed and
  direction at 14 pressure levels (1000 to 200 hPa) at up to 24 places — the route's points plus a place about every 50 NM
  (`samples`) — at the hour nearest to the hour the flight PASSES each place (`when` is an array, one instant per place: the clock of § 10 from the flight
  date, else now); the model chosen by the route's middle (`ctx.weather.modelFor`),
  with its run time. The layer answers from its reserve and asks Open-Meteo only for what is missing, counts its calls for the
  device, and serves its reserve only offline. Fuel keeps no copy of its own (an old `cache/fuel/aloft.json` is removed once). Read
  with the aerodromes' weather, again when the route's points or the flight hour change (F80 winds bench; F29).
- **One read, one hour per place** (F460, F462): the frame takes an array `when` (`weather_store.js` `aloftRequest`: one request, the same
  grid and variables; the days asked run from today to the day of the LAST passage): no grouping by hour, and no network call beyond the
  day files the store reads per model, cell and UTC day (a flight crossing midnight UTC reads two days; the device's call counter is not
  multiplied). `S.aloft` keeps `whens` (the hour asked per place), `times` (the forecast hour read) and `basis` (`quote`, `estimate` or
  none). The key of the kept forecast stays the route's points and the flight hour: the quote's times do not re-read (a changed route or
  date does).
- **At a level**: a flight level is a pressure (ISA): wind (as a vector) and temperature are interpolated in ln(pressure) between the
  two levels around it; ISA deviation = temperature − ISA temperature at that pressure altitude. The level of each place is the
  altitude of the profile there (climb, levels, descent), not the cruise level everywhere (F29, F80).
- **Wind of the quote** (« Real weather » ticked): the mean of the winds at the planned level along the route, each leg the mean of
  its two ends weighted by its length; preferred to the METARs' surface wind, the fallback. Source shown under the wind fields (F80).
- **While a new forecast loads**: the previous wind aloft stays, « forecast loading… » in the result (`windSource.pending`); only a
  failed reading hands over to the surface wind, said as such (`windSource.aloftFailed`, « forecast aloft unavailable ») (no case).
- **Temperature per leg** (« Real weather » ticked and read; F460): each cruise leg takes ITS ISA deviation for its true airspeed and flow
  — the mean of the forecast ISA deviation at the cruise level (`WD.levelAt`) at its two ends (`wx_hours.js` `legIsa`, `cruiseIsaList`),
  passed in the quote's `legs[].isaDev` with `perfAt(dIsa)`, the model of that deviation (`FuelModel.quote`). A leg within 2.5 °C of the
  flight's deviation uses the flight's own model (same object, same figures); another uses the model of its deviation rounded to 5 °C, from
  the bounded cache of `performance_model.js` `create` (8 entries, the least recently used out, frozen objects; a build is 1.5 to 6 ms,
  a hit nothing). The climb and the descent keep the flight's mean deviation, and so do the ceiling and the alternate. The level-decision
  curve keeps ONE deviation per level (the quote it re-runs gets `perfAt: null`). When the legs differ by 3 °C or more the cruise row of
  the result says « ISA +9 °C au départ, −3 °C à l'arrivée » (`quote.cruise.isaSpan`, from the first leg to the last); else nothing more
  than today. With a typed deviation or no forecast: today's quote, byte for byte.
- **Current flight**: `route.points[].wind = { dirDeg, kt, tempC, levelFt, at }` (`at`: the forecast hour read at that point), for the Map's arrows (F29).
- **Shown**: step 3, a table per route point (hour of passage, level, wind, temperature, ISA deviation) with model, hours (first → last
  when they differ by half an hour or more), run and reading time; the source line under the wind fields says « à l'heure de passage »; step 4,
  under the density altitude chart, the real atmosphere at departure — temperature by pressure altitude against ISA (dashed),
  inversion layers shaded and listed, the planned level marked, and at that level the temperature, ISA deviation and density
  altitude (no case).
- **Across the date line**: `samples` interpolates the places' longitudes on the unrolled route (`frame/lib/geo.js`: 177.7° E →
  165.4° W goes 177.7° → 194.6°) and returns them wrapped in [-180, 180[ (a longitude already inside is returned as written) (F80).

**Above the highest level of the forecast** (the ergonomist, 31 Dec 2026, a defect of function). `atLevel` gives, above the highest pressure
level asked (`LEVELS`, 200 hPa = 38 662 ft in the standard atmosphere: `paFt` of the frame, in two layers since 1 Jan 2027 — the copy of winds.js, the formula of the troposphere alone, said 38 631 ft and is removed), the value of that level: the computation is unchanged, but the screen
says it. `topSaid(flight, tt, flTxt)` gives « Vent et température lus au FL387, le plus haut niveau de la prévision. » (`TOP_TX`, four languages)
when the wind comes from the forecast aloft and the HIGHEST level at which the quote reads that wind during the flight — the planned level
and the steps of the route's points (`highestFt`, the points of `levelAt`) — is above that level, both compared as the screen writes its
levels (to the hundred of feet); nothing otherwise. It follows the source line under the wind fields (`windSourceLine` of
module.js) and is a line of its own in « En route » of the brief (`enroute.windTop`), so « Copier » carries it. The level is written from
the levels asked, never a constant in a sentence. The two sentences that NAME the level of a value read from the forecast name the
level really read (`readFt`: the flight's level, bounded by the highest level of the forecast): « ISA 0 au FL387 d'après la prévision ARPEGE. » under
the wind fields (`isaAloft` of module.js) and « vent : prévision ARPEGE FL387 » in the brief and the result bar (`windSourceText`) — never a level the
forecast does not reach; a flight under that level keeps its own. A planned level of FL350 with one step at FL410 gets the sentence (the ergonomist: the silence
on that leg is the very defect). Case K3513.

**The wind above 200 hPa is read, no longer prolonged** (the ergonomist, 1 Jan 2027; « on limite au maximum les impacts sur les serveurs upstream »). winds.js has
no list of levels of its own: it gives again `BASE_LEVELS` of `frame/lib/weather_store.js` under the name `LEVELS` (the 14 levels every flight asks, up to
200 hPa), which Atmosphère and the benches read — its section asks exactly what it asked (with the frame's full list of 16 it would have asked 150 hPa for
every flight from FL290, two of its variables being ones a model may refuse). 150 and 100 hPa (44 647 and 53 083 ft) are added by the weather layer itself. What Fuel asks is `askOpts(flight, o)`: the caller's options plus `topFt`, the highest level at which the quote
reads the wind (`highestFt`: the planned level and the steps). The weather layer adds the two levels only when `topFt` is above 200 hPa (38 662 ft): a flight
at FL270 asks exactly what it asked before and reads no kept cell again. The levels the decision compares are NOT in `topFt`: the series goes up to the
aircraft's ceiling for every flight, which would make every jet ask the two levels; its points above 200 hPa keep the value of 200 hPa, as before, and a level
chosen there becomes the flight's level, which asks. The forecast kept in the page keeps its key (the places and the hour): a flight whose level changes KEEPS its forecast, as before. A
flight raised above 200 hPa with a forecast that stops there says « … lus au FL387 … » at once, and `needsHigh(flight, kept)` lets the existing reading ask
again instead of serving what it has — ONCE per clock hour and per kept forecast: a model that refuses the two levels, or a network that fails, leaves the
lack in place, and any later reading of the same forecast (an aerodrome changed, a gesture) serves it without asking. The automatic reading (`aloftNeed`, in
`wxAuto`: online, once in the hour, the forecast alone — the six variables missing from the kept cells, not the METARs) starts it after the level is
written, never at a keystroke. **« Auto » says its rule** (SOG-1048 a, the ergonomist, 2 Jan 2027): « Auto » keeps the lowest level within 2 % of the one that burns the least
(`autoLevel`), and the curve of step 4 says « Moins de carburant » on another one — under its legend, in grey, « Auto garde FL350 : FL390 brûle 31 kg de moins, soit
moins de 2 %. » (`autoKeepsSaid` of winds.js, `[data-autokeeps]`): only with « Auto » checked, a least-fuel level higher than the plan, and a gap of 2 % at most; the
figure is the difference of the two quantities of the legend. `underCurve` writes it and the sentence of the wind above FL387, each on its line; the title of
« Auto » and the help say the rule (K3819). When the least-fuel level is of the other parity, the reason is the parity — « Auto garde FL350 : FL380 est hors de la règle
semi-circulaire sur cette route. » — written ONLY on the verdict of the route engine for that level (`semicircular: 'warning'` in the answer of the search of
« Auto », `S.autoLv`, passed as `judged`): a fact the screen says only when it knows it (SOG-0529, SOG-0908). When that level is not in the answer (since SOG-0908 b the search takes only the family of the engine), the verdict is the parity the engine DECIDED for its band
(`S.autoLv.par`; `oddSeries` of route_engine.js and the cut of FL195 of current_flight.js are PASSED by module.js — winds.js, read by Atmosphere and the Map, imports neither); « undecided » is no verdict. A level the engine judged in the rule gets the
sentence of the 2 %; without a verdict, the screen writes nothing when its own parity (`semiTrue`) rules out that level or the one of the plan (K3821). **« Auto »** (SOG-1045, the ergonomist, way c): with
`level.auto` the level of the flight is chosen on the level curve, which compares up to the limit of the aircraft — that limit (the lower of
`profile.declaredCeilingFt` and `profile.climbLimitFt`, bounded like any stored value) enters the top asked (`askTopFt`), so the choice compares winds that were
read; unchecked, nothing is added (K3808). What comes back decides the sentences, never what was asked:
`receivedTopFt(profiles)` is, at each place, the highest level that carries values, and along the route the LOWEST of those (a model that does not give 150 hPa
at one place bounds the whole flight; nothing is prolonged silently). `sourceOf` keeps it in the flight's wind source (`windSource.topFt`), and `topFt(src)`,
`readFt(ft, src)`, `topSaid` and `windSourceText` read it; a source without it (a flight kept before this date) means 200 hPa. So a flight at FL430 that
received 150 hPa says nothing and names « FL430 »; the same flight refused the two levels says « … lus au FL387 … » as before; at FL450 with 150 hPa alone,
« … lus au FL446 … ». Under the decision curve, `seriesSaid(D, flight, tt, flTxt)` says « Au-dessus du FL387 : vent lu au FL387. » (`SERIES_TX`, four
languages; `[data-seriestop]`) when the wind comes from the forecast aloft and the curve shows a level above the highest level received: the curve compares up
to the aircraft's ceiling with the wind of that level prolonged, and « Auto » chooses on it — true before this date and said nowhere. It disappears once the
high levels are received. Case K3781 (answers invented, no network); K3780 is the frame's side.

## 11 bis. SIGMET on the route (`modules/fuel/sigmet_route.js` pure, `modules/fuel/sigmet_ctl.js` the controller; 23–26 Dec 2026, cases F463–F469, F486–F494)

- **Question answered**: « is there a SIGMET on MY route, at MY level, at the hour I pass? » — not the world's list. A card « SIGMET » under
  the aerodromes' weather card of the step Weather.
- **Source, the frame's weather layer** (on v3 since 04ac8f50c6): the SIGMET read is `await ctx.weather.sigmet({ cacheOnly, families })` → `{ items, at (ms), source:
  'aviationweather.gov', cacheOnly, missing? }`, `items` already read by `frame/lib/sigmet.js` (the frame's weather layer keeps them 30 min and
  throws like `ctx.weather.metar` when the source does not answer). Where `ctx.weather.sigmet` is not a
  function **the card does not exist at all** (its container is hidden: no title, no sentence — the brief already says « Non lus pour ce vol : …
  SIGMET ») and nothing else happens. Fuel calls no host. The controller (`createSigmetCtl(api)` → `{ TX, fetch(gesture), byBrief(), render() }`) is wired by `module.js`, which keeps no SIGMET code of its own (I65).
- **The read waits for the FIRs** (ergonomist, 24 Dec 2026; cases F490, F491): one path. A read (gesture or kept copy) first waits for `aerodb.firsAlong` on the
  route's positions — known, or declared unknown (no base, a failure) — then decides the American family with `touchesUs(ids, firs)` and makes ONE request. During the
  whole read, and as long as the FIRs of the route shown are not answered, the card says « SIGMET : lecture en cours… »: no verdict, no green sentence. The wait is bounded
  by `SIG_FIR_WAIT_MS` = 10 s (kept by the ergonomist; AeroDB's fact: not measured — a local read with the launcher, the network otherwise; the slow case is already said without silence by the rule): at its term, exactly as a failure
  of `firsAlong` — the aerodromes alone, the verdict shown, no new word (case F492). As long as the flight touches the United States and their SIGMET were not asked for
  (route changed after the read, FIRs come after the bound), the sentence of absence is NEVER shown: « SIGMET des États-Unis : pas encore lus pour cette route. », ordinary
  ink, no notification, replaces it — or is added to the SIGMET listed — and the brief carries the same line in its own list (case F493); the button reads them.
  Two causes, two ways out, never both lines (the ONE rule is `sigmetLines(tt, st)` of `sigmet_route.js`, read by the card, the brief and the Map's section): asked for and not answered = the warning « SIGMET des États-Unis non lus. » alone (check elsewhere); not asked for = this line (the button).
  `firsAlong` is read automatically (admitted by the ergonomist): from the pilot's data repository by `data.read`, no other host, once per route and kept; the VATSIM limits
  serve only when already kept on the device, never by a request to VATSIM (AeroDB's promise, guarded by case F494, which needs `aerodb-nature3`).
  VATSIM limits are admitted for this one decision (asking or not for one more official feed), never for sorting or display. A FIR seen is crossed even when the list may be incomplete (`uncovered > 0`): it counts
  for this decision, not for the sorting of the SIGMET without a drawn area.
- **Horizon** (ergonomist, 24 Dec 2026; cases F488, F489): the SIGMET are asked for only when the departure is within `SIGMET_HORIZON_H` = **12 hours** (`wx_hours.js`,
  `sigmetWindow(depS, arrS, nowS)`; the starting value and its reason: a SIGMET is valid 4 h, 6 h for volcanic ash and tropical cyclones, and may be issued a few hours
  before it starts — beyond 12 h almost nothing in force now will still hold). Beyond (`'early'`), or once the arrival has passed (`'past'`): **no request at all**, by
  the button or by the brief, and the kept copy is not shown as a verdict either. The card shows a neutral state in ordinary ink (no green, no notification): « SIGMET :
  trop tôt pour ce vol. Ils se lisent dans les {h} heures avant le départ. » / « SIGMET : non lus, l'heure du vol est passée. »; the brief, for a flight too far, has its
  own line « SIGMET : à lire dans les {h} heures avant le départ. », outside « Non lus pour ce vol »; for a flight passed, the same own line carries the card's very sentence (one way to say it). `{h}` always comes from the constant. A flight without a date leaves
  now: its window is always `'ok'`, whatever the times of its points (without a quote they are all « now » rounded to the second, « past » a
  second later: K3717). Inside the horizon nothing changes.
- **Forecast significant weather: a link, never a read** (SOG-1028; the ergonomist, 1 Jan 2027, on the word of the user; case K3784): under the SIGMET card, `sigwxHtml(h, url)` of `sigmet_route.js` draws « Temps significatif prévu : carte de la NOAA » (https, new tab, `rel="noopener noreferrer"`) and one line saying what the page shows (jets, turbulence, icing, cumulonimbus, 6 to 48 h ahead) and what its publisher says of it: it does not replace briefing charts — the link is never called a briefing chart. The pilot opens it; the suite asks that page nothing and draws none of its content (the page is an interactive map fed by files the site does not document: reading them was refused). The address is not in the module: the controller reads it once from the catalogue of the sources, `(await ctx.aerodb.sources()).byId(SIGWX_SOURCE).url` (`SIGWX_SOURCE` = `awc_sigwx`, an entry of `frame/aerodb/catalogue.js`, AeroDB's file); no entry, no catalogue, an address that is not https or longer than 200 characters: nothing is drawn. Not in the brief. No page of en.vedur.is: the one opened had no content.
- **Host rule** (ergonomist's decision for aviationweather.gov, 23 Dec 2026; SOG-1003 lot 2, 31 Dec 2026): the SIGMET are read only when a flight exists, **by the button « Lire la météo »**
  **or when the brief opens, and OF ITSELF once the flight has a route** (two placed points, inside the horizon, online): after a
  redraw of the card (the route, the level or the hour changed; the redraws of one turn joined, no timer, no rest delay), NEVER while a field of the page has the hand —
  the read leaves when the field is left (the pilot: « En sortant du champ » ; case K3705) — at most once a minute per page, `ctx.weather.sigmet({ auto: true, families? })` — the frame
  sends nothing to the host less than 30 min after the last try of any page, at rest, or while another page reads (weather_store.js; Frame K3669). An automatic
  read the frame holds back (`paused`) is no failure: the kept copy serves (`cacheOnly`), no sentence of failure; the gesture always goes (cases K3706, F486). Typing
  the date alone asks nothing more; every other read of the aerodromes' weather passes `cacheOnly: true`,
  the American family only on `{ families: ['isigmet', 'airsigmet'] }` (the frame's default is `['isigmet']`; no `families` option otherwise), decided by the ONE exported test `touchesUs(ids, firs)` of `sigmet_route.js` (the Map's section imports it): true when an aerodrome of the flight is American (heads K, PA, PH, TJ, PG, TI — a starting value, NOT checked against the feed's documentation) OR when an American FIR is crossed (an overflight counts; FIRs unknown: the aerodromes alone, nothing guessed; case F487), and at most once per 30 min: `sigFetch` keeps the last successful online read (`sigLast`, kept between two
  mountings) and asks nothing while it is under 30 min old, whatever the frame caches (an offline read, a failure do not count; a flight that touches the United
  States after a read made without the American feed reads again).
  A failed read says its cause of the closed list (`wxCause`, the very words the aerodromes' card uses: « source météo injoignable ») or `SIGMET : lecture impossible.`,
  never the text of the exception (console and `ctx.readFailure`), and the automatic read of the aerodromes' weather (METAR, TAF; for the SIGMET it only shows the kept copy, `cacheOnly`, no request) waits `WX_RETRY_MS`.
- **The route**: the route points with the altitude of the profile at each (the same per-point altitude as the aloft read: climb,
  levels, descent) and the hour of passage (`wx_hours.js` clock: the flight date or now, plus the quote's minutes or the no-wind
  estimate). A leg longer than 120 NM (`PIECE_NM`) is cut into pieces of at most 120 NM before the reader's `crossings` (a straight
  line in latitude / longitude); altitude and hour are interpolated in distance. No level on the flight: levels are not compared, and the card says so.
  Between two route points the altitude is the PROFILE's (the ergonomist, 1 Jan 2027, before the beta 1's tag): the judged points are the route points plus the
  breaks of the vertical path (`profile.path`, else `flightVertical`: top of climb, level steps, top of descent) brought back on the route, each at its place
  with the same altitude of the profile and the same hour; the FIRs and the horizon still read the route points alone. Before, a direct flight had an altitude at
  its two ends only, and a SIGMET crossed in cruise was only counted. K3712. `profile.path` comes from the flight record (an untrusted input): its entries
  are read as the frame's `verticalAt` reads them (nm and ft finite, two at least), else the quote's vertical path serves (Sécurisation, K3714).
- **Classes** (`classify`): `on` — a piece crosses the area, the altitude there is within the SIGMET's levels (a null bound does not
  bound) and the hour of passage there is in its validity with a **marge de 30 min** each side (`SIGMET_MARGIN_MIN`); `near` — the
  area is crossed and the hour fits but the altitude is outside by less than 4,000 ft (« au-dessus / au-dessous de votre niveau »), or
  the levels fit and the hour is outside the margin by less than 2 h (« avant / après votre passage »); `undrawn` — no area drawn
  (`areas` []). Everything else is ignored. A crossing is judged at its entry, middle and exit (the flight climbs or descends while
  crossing): the best counts. An undrawn SIGMET is matched to the FIRs the route crosses when the base can
  name them: `aerodb.firsAlong(points)` (`frame/aerodb/perimeter.js`; detected, asked once per route) → kept only if its `firId`
  is one of the crossed FIRs' codes, shown unfolded at the head of the list in the warning ink (« m SIGMET sans zone, non comparé(s) à la route : FIR… », « Zone non tracée : toute la FIR est à considérer. »). Without that function, while it
  answers, when part of the route is in no known FIR (`uncovered` > 0: the list may be incomplete) or when the answer rests on VATSIM
  boundaries (their licence would have to be cited on the page: not done), no sorting by FIR: those valid during the flight (margin
  included) and overlapping the flight's altitudes are folded under the same title « m SIGMET sans zone, non comparé(s) à la route : FIR… ».
- **A partial read** (the frame's contract, 23 Dec 2026): when one family answers and not the other, `ctx.weather.sigmet` returns the
  items read with `missing: ['airsigmet']` or `['isigmet']` and does not throw; it throws only when no family gave anything; with
  `cacheOnly` and nothing kept it returns `items: []`, `at: 0`. A partial read never passes for « no SIGMET »: the card says the missing
  family in a warning line (« SIGMET des États-Unis non lus. », `missingLines`, the words the Map's sections use too), the sentence
  « Aucun SIGMET sur la route… » is then the muted one, the brief gets the line as a point of attention, and the 30 min guard is not
  armed (the next gesture reads again; no automatic read ever asks the network for the SIGMET — the automatic read of the aerodromes' weather, which shows the kept SIGMET copy by `cacheOnly`, waits a minute). `at: 0` is not a read: the card says « SIGMET : pas encore lus — « Lire la météo des terrains » les lit aussi. », never an empty card nor « aucun SIGMET ». F467, F469.
- **For a vertical section** (the user, 23 Dec 2026: « le sigmet s'applique-t-il également sur une zone verticale ? il faut le voir dans
  le profil vertical » « (y compris meteo) »; mock-up `maquette/sigmet_coupe.html`, validated): `bandsOf(sigmets, points, { atS })` →
  one band per passage of the route in a drawn SIGMET, `{ s, fromNm, toNm, baseFt, topFt, cls, reason }`. The FLIGHT section (no `atS`): `cls`
  'on' or 'near' judged as above, a passage that is neither has no band; `reason` is what a « near » lacks ('above', 'below', 'before',
  'after': the rows of `TX`), the same judgement as the card, so a band's bubble and the card say one verdict (null otherwise). The WEATHER section (`atS` = the instant shown): every SIGMET
  valid at that instant that the route crosses, `cls` 'valid', whatever the level and the hour of passage. A null bound goes to the edge
  of the section; an undrawn SIGMET never has a band. The drawing belongs to the Map's sections (another writer): pure code only here.
- **Shown**: one line per SIGMET sorted by entry distance — the hazard as a PHRASE of a closed table per couple (hazard class, qualifier), agreed with the noun and never an
  invariable adjective glued on (« Turbulence forte », « Givrage fort », « Ondes orographiques fortes », « Orages noyés dans la masse », « Orages obscurcis »,
  « Orages fréquents / isolés / occasionnels », « Ligne de grains »; MOD « modérée / modéré »; « … avec grêle » when the hazard says hail; never « sévère »); a couple
  not in the table: the hazard word alone then the raw code in parentheses (« Turbulence (XYZ) »); the hazard words of the classes: orages, turbulence, givrage, ondes orographiques,
  cendres volcaniques, cyclone tropical, tempête de poussière ou de sable, convection, autre phénomène. No « gravité n »: a figure without a stated scale is not shown. Then the levels
  (the message's own text, else base–top in ft), « de 112 à 187 NM après le départ, vers 11:24Z » — then a muted line (FIR name,
  validity, movement « se déplace vers 090° à 25 kt », « s'intensifie / faiblit / sans changement »), the raw text folded. `on` in the
  warning style with the sentence « Sur votre route, à votre niveau et à votre heure. », `near` muted with its reason. None
  concerning the flight, the head line counts (SOG-1003 lot 1, the ergonomist, 31 Dec 2026: the card accounts for everything read): « n SIGMET avec une zone : aucun ne
  touche la route à l'heure de passage. » (n = those with a drawn area, `classify` `drawn`), else « n SIGMET avec une zone : k sur la route. »; the « OK » badge only when the
  read is under 30 min old, k = 0 AND no SIGMET without an area is listed (m = 0), else muted. The FIRs of the title: their names (else codes), three at most, then « et k
  autres » (`firsOf`). The source line says the total read only when n + m + the discarded (`zoneless`) make it, else « lus à hh:mmZ » alone. K3667. The total read counts the SIGMET the frame's reader set aside (`skipped`, an hour it cannot
  represent: never shown, never lost in silence): with one of them the shown ones no longer make the total and the source line drops it (1 Jan 2027, K3713).
  They are said like a partial read (the ergonomist, 1 Jan 2027): a line of `sigmetLines` of its own kind `skipped`, under the source in the warning style,
  « 1 SIGMET reçu n’a pas pu être lu : il n’est pas dans la liste. » / « {n} SIGMET reçus n’ont pas pu être lus : ils ne sont pas dans la liste. » (two written
  forms); the head line loses its green OK and keeps its words; the flight brief carries the same line as a point of attention; none set aside, no line. Not a
  read failure: no retry, the 30 min guard kept. K3716.
  The SIGMET with an area that the flight does not meet (counted in n, neither `on` nor `near`: `classify` `off`) have their line too (SOG-1003 lot 3, the ergonomist,
  31 Dec 2026; her words of 1 Jan 2027): folded at the end of the card under « {o} que votre vol ne rencontre pas »; those the route crosses far from its level
  or its hour first, by entry distance, with their passage (the one the reason speaks of, when the route crosses the zone more than once) and, muted, what misses
  in the sentences of a near SIGMET (`judge` gives `why` beyond the near bounds: the
  level, then the hour, both when both miss: « Au-dessus de votre niveau. Valable après votre passage. »), then those never crossed, by FIR name, « Hors de votre
  route. »; the brief does not list them; the OK badge is unchanged. K3710. Closed, the fold is drawn EMPTY (hundreds of SIGMET
  of the world are not redrawn at each change of the route, the level or the hour: Sécurisation, 1 Jan 2027); its lines are written when it opens, and a card drawn
  while it is open (its key `sigoff`, kept like the other folds) draws them with it. K3715. The levels of a SIGMET with one bound (`levelsOf(s, tt)`, the one writing
  of the card, the brief and the Map's section bubble): « jusqu’à 35 000 ft », « à partir de 30 000 ft » (en « up to », « from »; de « bis », « ab »; es « hasta »,
  « desde »), never a lone dash; two bounds « 30 000 ft–40 000 ft » as before. The thousands in the language of the screen (« 35,000 ft », « 35.000 ft »; the
  ergonomist, 1 Jan 2027), the language read from `tt` itself. K3710.
- **Two truths of the line** (ergonomist, 28 Dec 2026, from the captures): the validity says the DAY before each hour as soon as its start, its end and the passage are not all on the same UTC day (`validOf(tt, s, whenS)`, the frame's `fmtDayZ`: « valable 28/12 20:10Z – 29/12 02:10Z »; on one day, « valable 20:10Z–21:10Z » as before) — the card, the brief and the Map's section say it by this function; and the verdict sentence loses « à votre niveau » when the SIGMET gives no levels or the flight has no altitude there (`onSayOf(tt, it)`: « Sur votre route et à votre heure. »), the class `on` unchanged. For one flight the card and the brief say the same line and the same validity (one classification). F495 to F497.
- **Recomputed, not re-read**, when the route, the level or the hour changes (`renderAloft` → `sigRender`; the classification is kept
  while the read and the points are the same). `sigmetOf()` returns `{ state, res: { items, undrawn, noLevel }, n, at }` for the flight brief.
- Four languages for every word (`sigmet_route.js` `TX`). Cases: F463 (the classes, pure bench), F464 (the card with an `on` SIGMET
  through a stubbed `ctx.weather.sigmet`; the 30 min guard), F465 (method absent: no card), F466 (the failed read), F467–F469 (partial read, sorting by FIR), F486–F494 (never read by itself, the American family, the horizon, the FIRs).

## 12. Progress of a started flight (`modules/fuel/progress.js`)

- **Start, cancel**: « Start the flight » first redoes everything for now — the flight date goes back to now, the aerodromes' weather
  and the winds aloft are read again, the quote is redone — and says in one line what changed (wind, block, planned arrival); offline
  it says so and starts with the last quote. Then it writes `started = { at, by: 'fuel' }` (Report's engine start). A started flight
  ends with its report (Report writes `started = null` and `progress = null`) or with « Cancel the start » (a question; « No » changes
  nothing; « Yes » writes the same nulls, not removed: the write merges with the kept record) (F81). The sticky result shows « Flight started at hh:mm · for 1 h 12 » (F16 starts a flight; no case for the line of what changed).
- **The instrument line of a started flight** (SOG-0048; cases F407, F408; `instruments.js`): at the head of the result bar, in a child of its own
  (`[data-inst]`) BEFORE the announced part (`[data-res]`, aria-live polite): the line is never announced, the loss is (the frame's
  note, once). Four cases, always in this order and in their place: « Vitesse sol », « Badin », « Route suivie », « Altitude » (en GS,
  IAS, True track, Altitude; de GS, IAS, « KüG », Höhe; es GS, IAS, « Derrota », Altitud — short at every width; the whole name in
  the title and the aria-label of the case, `role="group"`: « Route suivie (vraie) », « Kurs über Grund (rechtweisend) », « Derrota
  verdadera »). A value not there: « — » in grey.
  Values: speeds in the speed unit, true track on three digits (« 093° »), altitude by the level writer (`flTxt`). Badin from
  X-Plane only, bounded 0–600 kt. The track is the track FLOWN, in degrees true, to compare with the plan's true track: X-Plane's
  (`hpath`) and the GPS's as they give it; for Little Navmap, IVAO and VATSIM, whose `trackDeg` is a heading, deduced from the two
  last distinct positions of the same source (`remember`, `derivedTrack`): « — » when they are less than 0.2 NM or more than 90 s
  apart (a direct round of the network, 60 s, passes; a missed one does not); never under 5 kt of ground speed. Under the cases: « Position :
  {source} », its age from 10 s (« · il y a 12 s »), in minutes from 60 s; no fix for 2 min (the frame's `LIVE_LOST`): the four
  cases at « — » and « Position perdue depuis {n} min. ». No flight started or no fix: no line. Redrawn at each fix
  (`ctx.live.watch`) and every 5 s (the age), only when it changes. A phone lying flat (`html.f-land`): one row, each name followed
  by its value, the source at the end when it fits.
- **Planned timeline** from the start time: taxi, the quote's climb, the cruise split by route leg — ground speed = cruise TAS + the
  leg's wind component (the forecast winds at both ends of the leg, else the quote's wind), durations scaled so the cruise keeps the
  quote's time —, the quote's descent; fuel burnt by phase. From it: the time over each point, the planned position at a given time,
  the distance and planned fuel remaining (F80 progress bench).
- **Current flight**: `progress = { at, fuelRemainingKg, remainingNm, phase }` for a started flight, written when it changes — every
  minute in flight, at every quote change — until the report or the cancellation; `progress.actual` (the real position) is the
  frame's and kept. The times over the points and the planned position are not written: readers derive them from `quote.legs`
  (`frame/lib/current_flight.js` `etaOf`, `plannedPositionAt`); a flight that is only dated has no `progress` (F80 current flight
  bench).
- **Shown**: the Departure step's « Planned progress » card: the line of the moment and the points with their time, the next point
  highlighted (no case).
- **Navigation plan** (SOG-0928, `nav_plan.js`, case F441): Fuel writes `quote.nav = { rows, windKnown, magKnown, tasKt }` next to
  `quote.legs`, one row per leg of the flown path, cut at the TOC and the TOD of `profile.marks`. A row: `{ to, kind (point, toc,
  tod), nm, legNm, phase, ft, trueDeg, magDeg, magVar, wind, tasKt, iasKt, iasWhy, wcaDeg, headingTrueDeg, headingMagDeg, gsKt, min,
  cum, fuel, remaining }`. `fuel` is the fuel burnt on the leg and `remaining` the fuel on board at the point (block − taxi − burnt since
  take-off; with an unknown wind the nominal block), in the unit of the quote, rounded to a tenth on the running total like the minutes: the rows'
  `fuel` add up to the trip of the quote to the rounding. They come from the timeline's phases (`progress.js` `plan`: climb, cruise piece by
  piece, descent, each at its own flow, the climb spread over its rows by their minutes); a hold at a point falls in the next row, like its
  minutes. A plan without times (`navLegs`) carries both as null. Fuel draws no table of these rows: the Map's view (`modules/maps`) would add
  two columns, « Carburant » (`fuel`) and « À bord » (`remaining`), after the minutes (F475). The times come from the planned timeline above (the minutes are rounded on the running total, so the rows add up to
  `quote.minutes`). The heading is the route plus `windTriangle`'s drift correction, minus the declination of the frame
  (`mag_course.js` `magVarCache`, never estimated: null without it). The cruise TAS is the flight plan's (`fpl.js` `planTasKt`), the
  cruise IAS `iasFromTas` at the level in the ISA deviation of the leg's forecast temperatures; the climb and descent IAS are the
  sheet's, else EUROCONTROL's (`q.climb.iasKt`, `q.descent.iasKt`), null with `iasWhy` (default, sheetTas, model) otherwise. The Map
  reads this list and computes nothing.

**Date of the flight (K3011)**: a real keystroke that leaves the shown value unchanged sets no `planned_at` — the same rule as K2460, read on the value the field was DRAWN with (`defaultValue`), never on a value taken when the field gains focus (a redraw that gives the focus back would take the typed value as the shown one).
