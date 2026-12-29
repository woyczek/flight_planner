# fuel — what is missing for a real fuel quote and a real pre-flight briefing

An inventory, not a plan: every parameter a real operational fuel quote and a real pre-flight briefing need, and what the
suite does with it today. Read on `v3` at `8e5d2fdbc6` (23 Dec 2026). Nothing here is decided; the order proposed in § 9 is
the fuel session's recommendation to the ergonomist and the user.

**Status words.** ABSENT: no code, no data. STORED: a value exists (sheet, catalogue, mission) and no calculation reads
it. DISPLAY: shown on a screen, feeds no calculation and no rule. PARTIAL: used, with the limit written in the row.

**Sources column.** « Candidate » means a source that is known to publish the value; none of them has been tried for this
inventory, and each needs the usual checks (licence, relay, quota, the user's word before any network query).

## 1. What already exists (so that nothing below is asked twice)

- **Quote**: block = taxi + trip (climb, cruise legs, level steps, descent, time on area) + contingency (% of trip) +
  alternate (go-around, leg, approach) + final reserve (minutes at the holding flow); a range when the wind is unknown;
  block against usable fuel (SPEC § 3; `model.js`, `autonomy.js`).
- **Weather used by the quote**: wind and temperature at 14 pressure levels (1000 to 200 hPa) at up to 24 places of the
  route, read at the altitude of the profile at each place; wind per leg; one mean ISA deviation at the planned level
  (SPEC § 11; `winds.js`, `frame/lib/weather_store.js`).
- **Aerodrome weather**: METAR and TAF decoded (wind, gust, visibility, cloud layers with CB / TCU, vertical visibility,
  present weather, temperature, dew point, QNH, flight category), head / tail and crosswind on the best runway end,
  crosswind against the sheet's `maxCrosswindKt` (SPEC § 10; `weather.js`, `frame/lib/metar.js`, `frame/lib/wind.js`).
- **Atmosphere** (DISPLAY): cross-section and sounding with humidity, cloud, 0 °C level, indicative icing, cumulus base,
  inversions, density altitude; world synoptic with tropopause, 250 hPa jet, CAPE (`modules/atmosphere`).
- **Route and navigation**: resolved route (airways, RAD / FRA, NAT tracks), per-leg navigation plan (true and magnetic
  track, wind, TAS, WCA, heading, GS, minutes, cumulated time, TOC, TOD), ETA per point, grid MORA on the map, level
  steps, SID / STAR / approach / runway, one destination alternate with a runway, aids and TAF check.
- **Charts and airspaces**: VAC, VACH, ADC, ground, approach, departure and arrival charts posed on the map; vertical
  cut with terrain, airspaces entered and procedure constraints; obstacles; published activation hours of a zone.
- **ATC flight plan**: items 7, 8, 9, 10, 13, 15, 16, and 18 (PBN, DEP, DEST, DOF, REG, TYP, ALTN).
- **Outputs**: ICAO FPL text, `.fms` (X-Plane 10, 11, 12), `.pln` (MSFS), links to SimBrief, SkyVector, Navigraph, ChartFox.

## 2. Weather — missing for the QUOTE

| Id | Parameter | Why the quote needs it | Today | Candidate source |
|----|-----------|------------------------|-------|------------------|
| W1 | Forecast at the hour the flight PASSES each place | A 6 h flight crosses two or three forecast steps; the wind at the arrival end is read at the departure hour | PARTIAL: Fuel asks one hour for every place (`wxWhen`, the flight date); Atmosphere already uses the passing hour | The same layer (`ctx.weather.aloft`), one hour per sample; no new source |
| W2 | Temperature per leg and per phase (ISA deviation along the route) | TAS, fuel flow, climb rate and ceiling move with the temperature of the place, not with a mean | PARTIAL: one mean ISA deviation at the planned level feeds `dIsa` for the whole flight; the per-point temperatures are read and only shown | Already read (`route.points[].wind.tempC`) |
| W3 | Wind and temperature above 200 hPa (FL390 to FL510) | Jets cruise at FL410 to FL450; the tropopause temperature sets the TAS there | PARTIAL: the 200 hPa value is reused above (`winds.js`) | Open-Meteo levels 150, 100, 70 hPa (to verify per model); GFS pressure levels |
| W4 | Wind and temperature in climb and descent as layers | Climb distance and TOD move by several NM with a strong low-level wind | PARTIAL: the place's value at the profile altitude is read, but climb and descent fuel and time are the rate's, without wind | Already read |
| W5 | Wind on the alternate leg at its own level and hour | The alternate fuel is often the second largest line | PARTIAL: « the last wind read on the route », else the flight's, else nil | `ctx.weather.aloft` on the leg arrival → alternate |
| W6 | Tropopause height and temperature on the route | Above it the temperature stops falling: optimum level and TAS | DISPLAY (world synoptic, 5° grid) | Already in `data/weather/world` |
| W7 | Forecast spread (uncertainty of the wind) | A real quote sizes contingency or discretionary fuel on it | ABSENT (the ± 25 kt range exists only when NO wind is known) | Ensemble models (Open-Meteo ensemble API, to verify) |
| W8 | Surface temperature, QNH and wind at departure at the take-off hour, at arrival at the ETA | Take-off and landing performance (§ 5), density altitude, taxi-out anti-ice | PARTIAL: departure METAR gives a density altitude now; no value at the planned hour except through the TAF (no temperature in most TAFs) | Open-Meteo surface forecast at the aerodrome |
| W9 | Icing conditions on the route as a FUEL input | Anti-ice on costs 1 to 5 % of flow on many types; an additional-fuel case | DISPLAY (indicative icing in Atmosphere), and no anti-ice flow on the sheet | Already computed in `atmo.js`; the sheet lacks the penalty (M-side, § 3 S6) |
| W10 | Expected holding or delay at destination (weather, traffic) | Sizes extra fuel | ABSENT | TAF below a threshold, network ATC online, pilot's entry |
| W11 | Convection on the route (CB lines, CAPE) as a deviation allowance | Avoidance adds distance | DISPLAY (CAPE background) | SIGMET (W20), world synoptic |

## 3. Masses, loading and the sheet — missing for the QUOTE

Today no mass enters the calculation: `FuelModel.quote` accepts `takeoffMass` and `mtowKg`, and the screen passes neither
(`module.js`, the quote's input; DECISIONS « no mass nor payload input in the quote »). The performance model is a drag
polar with a fixed L/D per class; the sheet's values are asked « at average weight, standard atmosphere ».

**Limits of the type (structural).**

| Id | Parameter | Why | Today | Candidate source |
|----|-----------|-----|-------|------------------|
| M1 | Operating empty mass (OEW / DOW / basic empty mass, with crew and catering or not) | Start of every mass sum | STORED in catalogues only (SimBrief `oewKg`, airframe DB `emptyKg`), not on the sheet | Sheet field; X-Plane `sim/aircraft/weight/acf_m_empty` for the flown model |
| M2 | MZFW | Payload limit | DONE as a check (`mass.js` `limitsOf`, catalogue limits with their source; red point of the brief, cases F451, F457); not a sheet field | Sheet field |
| M3 | MTOW, and maximum ramp / taxi mass | Take-off limit; ramp = MTOW + taxi fuel | DONE as a check (take-off mass against the MTOW from SimBrief, EUROCONTROL or Airframe DB, said with its source; red point of the brief, cases F451, F454); no ramp / taxi limit, not a sheet field | Sheet field; `acf_m_max` |
| M4 | MLW | Landing limit: caps the take-off mass at MLW + trip; decides a fuel jettison or a burn-off | DONE as a check (landing mass = take-off − trip against the MLW; red point of the brief, case F451); no jettison or burn-off advice, not a sheet field | Sheet field |
| M5 | Fuel capacity per tank and total, usable against unusable | Block ≤ capacity; tank distribution for balance | PARTIAL: `usableFuel` total only — the quote and the fuel carried are checked against it (red result bar and red point of the brief, case F458); no tank | Sheet; `acf_m_fuel_tot`, tank ratios |
| M6 | Fuel density of the day (temperature) | Volume uplift from a mass | PARTIAL: sheet, else company, else 0.80 / 0.72; no temperature | Fixed table by fuel grade and temperature |
| M7 | Maximum payload, seats, hold volumes and floor limits | Refuse a load the type cannot take | ABSENT | Sheet |

**Load of the flight.**

| Id | Parameter | Why | Today | Candidate source |
|----|-----------|-----|-------|------------------|
| L1 | Crew number and mass | Part of the DOW or added | ABSENT | Standard masses, pilot's entry |
| L2 | Passengers: number, standard masses (adult, child, infant), baggage | Payload | STORED: the mission's `payload.passengers`, the report's `passengers`; the quote reads neither | Mission, pilot's entry, standard masses |
| L3 | Cargo / freight mass, external load (helicopter sling, tanker water or retardant, parachutists, fuel given in AAR) | Payload, and a mass that CHANGES in flight (drop, scooping, refuelling) | STORED: `payload.massKg`, report `freightKg` | Mission, pilot's entry |
| L4 | Zero-fuel mass (computed), take-off mass, landing mass, ramp mass | The quote's inputs and the three limit checks | DONE when the empty mass of the type AND a load are known (`mass.js` `masses`: zero-fuel, ramp, take-off, landing, in the « Masses » block and the brief, cases F451, F455); without one of them nothing is computed and the block says which is missing (« Masse à vide du type inconnue », « Charge : aucune ») — never a guessed mass | Computed from M1, L1 to L3, and the block |
| L5 | Mass read from the simulator | Check the sheet against the flown aircraft, prefill | ABSENT | X-Plane `sim/flightmodel/weight/m_total`, `m_fixed`, `m_fuel_total` through the existing position feed |

**Effect of the mass on the flight (the sheet).**

| Id | Parameter | Why | Today | Candidate source |
|----|-----------|-----|-------|------------------|
| S1 | Cruise fuel flow and TAS by MASS (and by level) | On a jet the flow at MTOW is 25 to 40 % above the flow at the end of the flight; the largest error of today's trip fuel on long legs | ABSENT: one flow per level, mass never a variable | Sheet tables by mass; Poll-Schumann (`shared/fuel_poll_schumann.js` takes `massKg`, wired in V2 only) |
| S2 | Flow, TAS and climb by ISA deviation | A +15 °C day | PARTIAL: `dIsa` moves the model; no table by ISA deviation | Sheet tables; the model |
| S3 | Climb time, distance and fuel by take-off mass | TOC position, climb fuel | PARTIAL: one rate, one flow | Sheet tables; EUROCONTROL APD by mass band |
| S4 | Optimum and maximum level by mass (and by temperature), step-climb points | Level decision; today's steps come from the route's levels, never from the mass | ABSENT (one `ceilingFt`) | Sheet; the model once the mass is in |
| S5 | Cost index or cruise mode (long range, max range, max endurance, high speed) | A real quote names its speed schedule | PARTIAL: one cruise point (nominal RPM) | Sheet rows per mode |
| S6 | Anti-ice, bleed and air-conditioning penalties | W9 | ABSENT | Sheet |
| S7 | APU flow and APU time on the ground | A block line | ABSENT | Sheet |
| S8 | Holding flow by mass and level, holding speed | Final reserve is 30 min at holding speed, 1,500 ft above the aerodrome, at the ESTIMATED LANDING MASS | PARTIAL: `reserveFuelFlowPerHour`, else 65 % of cruise | Sheet |
| S9 | One-engine-inoperative and depressurised cruise (level, TAS, flow) | Critical fuel, en-route alternates, drift-down against terrain | ABSENT | Sheet |
| S10 | Start-up and run-up fuel, taxi-in fuel | Taxi line both ends; fuel on blocks | PARTIAL: taxi-out minutes × flow | Sheet, aerodrome taxi times |
| S11 | Take-off and initial climb fuel allowance, approach and landing allowance at destination | Lines of a real trip fuel | PARTIAL: approach is a flat 10 min at the ALTERNATE only; none at destination | Sheet |
| S12 | Performance degradation factor of the airframe | Old airframe, measured against the sheet | ABSENT (the flight log measures the burn, nothing feeds it back) | Flight log: measured ÷ quoted, per aircraft |
| S13 | Balance: arms and stations (seats rows, holds, tanks), CG envelope, CG at take-off, at landing and at zero fuel, trim setting | A load sheet; light aircraft and helicopters above all | ABSENT | Sheet (per type, heavy to collect); X-Plane `sim/flightmodel/misc/cgz_ref_to_default` to read the flown CG |

## 4. Fuel policy — lines a real quote carries

| Id | Line | Rule it follows | Today |
|----|------|-----------------|-------|
| F1 | Taxi (start, APU, taxi-out with the aerodrome's time) | Expected at the departure aerodrome | PARTIAL: minutes × flow; S7, S10 |
| F2 | Trip: take-off, climb, cruise with steps, descent, APPROACH and landing at destination by the expected procedure | The SID, STAR and approach chosen count their track miles | PARTIAL: the approach allowance and S11 missing; to verify whether SID / STAR miles are in the distance |
| F3 | Contingency: the greater of 5 % of trip (3 % with an en-route alternate) or 5 min of holding at 1,500 ft | Never under the 5 min | PARTIAL: % only, no minimum in minutes, no 3 % case |
| F4 | Destination alternate: go-around, climb, cruise, descent, approach; the SECOND alternate when two are required; none when the rules allow (isolated aerodrome, two runways and good weather) | | PARTIAL: one alternate; leg in a straight line; no missed-approach procedure miles |
| F5 | Final reserve: 30 min (turbine) or 45 min (piston) at holding speed, 1,500 ft, landing mass; VFR day / night and helicopter values differ | | PARTIAL: minutes typed (default 30 for every type), no mass, no rule by engine or flight rules |
| F6 | Additional fuel: the critical scenario (engine failure or depressurisation at the worst point, then 15 min holding), no-alternate case, ETOPS / EDTO | S9 | ABSENT |
| F7 | Extra fuel (operator: expected delay, weather, anti-ice, MEL item) | W9, W10 | ABSENT (`extraFuel` STORED on the sheet, read by V2 only) |
| F8 | Discretionary fuel (the captain's) | | ABSENT |
| F9 | Tankering (carry the return fuel: price or availability at destination) | Bounded by MTOW, MLW and the burn of the extra mass | ABSENT |
| F10 | Minimum take-off fuel, minimum diversion fuel at destination, expected landing fuel | The figures the pilot flies with | ABSENT |
| F11 | Fuel per leg and fuel remaining at each point (planned), to compare in flight | The nav log's fuel columns | ABSENT in the plan (`quote.nav` has no fuel field); `progress.js` gives fuel by phase and at an hour |
| F12 | Uplift: fuel on board before refuelling, uplift in mass and in volume at the day's density, by tank | | PARTIAL: units and density exist (`frame/lib/fuel_units.js`); no on-board value, no uplift |
| F13 | Unusable fuel and ballast fuel | | ABSENT |
| F14 | Mission fuel: time on area exists; fuel GIVEN or RECEIVED in air-to-air refuelling, drop of the load (L3), hover time out of ground effect (helicopter), winch or sling time | | PARTIAL: `holds` (time on area) only |
| F15 | Re-clearance (decision point) and reduced contingency | Long range | ABSENT |

## 5. Take-off and landing performance

Today: one figure, `minRunwayLengthFt` (or the catalogue's take-off / landing distance, no factor), used only to filter
alternates; `maxCrosswindKt`; `runwayType`.

| Id | Parameter | Today |
|----|-----------|-------|
| P1 | Runway declared distances (TORA, TODA, ASDA, LDA), slope, surface, width, threshold elevation, displaced threshold, intersection departures | PARTIAL: length, width, threshold elevation, displaced threshold in aerodb; no declared distances, no slope shown, no intersections |
| P2 | Runway condition: dry, wet, contaminated, RWYCC / braking action, SNOWTAM | ABSENT |
| P3 | Pressure altitude and density altitude of the runway at the hour (W8) | PARTIAL: density altitude at departure from the METAR, displayed |
| P4 | Wind component on the runway USED, with gust rules (half the headwind, 150 % of the tailwind), tailwind limit | PARTIAL: components shown, crosswind limit; no tailwind limit, no factors |
| P5 | Take-off distance and accelerate-stop distance by mass, altitude, temperature, wind, slope, flaps, surface | ABSENT |
| P6 | Performance-limited take-off mass (runway, climb gradient, obstacles, tyre speed, brake energy) — it CAPS the fuel that can be carried | ABSENT |
| P7 | V1, VR, V2, flap and thrust setting (derate, assumed temperature), trim | ABSENT (APD `v2Kt` STORED) |
| P8 | Climb gradient required by the SID and the missed approach against the gradient available (all engines, one inoperative) | ABSENT (the procedure constraints are read; no gradient check) |
| P9 | Landing distance required at destination AND alternate (factored 1.67 / 1.43 / 1.15 by case), approach speed, flap, autobrake, landing mass against MLW and against the performance limit | ABSENT |
| P10 | Helicopter: hover ceilings in and out of ground effect by mass and temperature, performance class, height-velocity | ABSENT |
| P11 | Seaplane and scooping: water run, wave height, scooping distance | ABSENT |
| P12 | Pavement strength (PCN / PCR against ACN / ACR), wingspan against the aerodrome reference code | ABSENT |

## 6. Weather — missing for the BRIEFING

| Id | Parameter | Today | Candidate source |
|----|-----------|-------|------------------|
| W20 | SIGMET (thunderstorms, turbulence, icing, mountain waves, volcanic ash, tropical cyclone) on the FIRs crossed; AIRMET / GAMET for low level | ABSENT (Atmosphere SPEC § 9: « later, through the relay ») | aviationweather.gov international SIGMET (the relay already reaches that host) |
| W21 | TAF of the ARRIVAL and of the alternate read at their ETA ± 1 h | PARTIAL: the alternate check does it; the weather CARD reads every station at the departure hour (`wxWhen`) | No new source |
| W22 | Planning minima: destination and alternate weather against the minima of the approach expected (DA / MDA, RVR / visibility, ceiling), alternate minima raised by approach type; VFR minima by airspace class; special VFR | ABSENT: four flight categories with fixed thresholds, « an indicator » | Approach charts (minima not read today), fixed rule tables |
| W23 | RVR, runway state group, wind shear, recent weather, variable wind sector, RMK | RVR: READ since 29 Dec 2026 (`rvrOf`), said in the brief under the raw METAR; no attention point (no minima). The rest: skipped by the decoder | The METAR already read |
| W24 | TREND of the METAR (NOSIG, BECMG, TEMPO after the observation) | DONE 29 Dec 2026: read by the decoder (`trendOf`), said in the brief, and an attention point when it gives IFR or LIFR at the hour of the aircraft (SPEC 9.15) | The METAR already read |
| W25 | Significant weather chart (SIGWX: jets, CAT areas, CB tops, icing, tropopause heights, fronts), wind / temperature charts | ABSENT as a chart; jet and tropopause DISPLAY on the synoptic | WAFS charts (to verify what is public); built from GFS |
| W26 | Turbulence forecast (clear air, mountain wave, convective), by level | ABSENT (an idea in `atmosphere/ROADMAP.md`) | Computed index from the levels already read (shear, Richardson); to verify |
| W27 | Icing forecast with severity, freezing level along the route | DISPLAY, indicative (« an alert, not a forecast ») | Already computed |
| W28 | Thunderstorm, lightning, radar and satellite pictures | ABSENT (candidates in Atmosphere) | To verify (licences) |
| W29 | PIREP / AIREP | ABSENT | aviationweather.gov |
| W30 | Volcanic ash and tropical cyclone advisories, space weather | ABSENT | Through SIGMET first |
| W31 | Surface chart: fronts, pressure centres, the general situation in words | PARTIAL: MSL pressure field DISPLAY | Built from the synoptic |
| W32 | Transition level of the day (from QNH), altimeter error in cold temperature (corrections to minimum altitudes), minimum usable flight level | ABSENT (one transition altitude per airline) | Computed from QNH and temperature |
| W33 | Sunrise, sunset, civil twilight, night part of the flight, moon | DONE in the brief, 29 Dec 2026 (`daylight.js`, SPEC § 9.10), the moon excepted; the post-flight report's fields stay empty | Computed (no source) |
| W34 | Sea state, water temperature (seaplanes, over-water, scooping), wave height | ABSENT | To verify |
| W35 | Simulator weather against real weather (the pilot flies X-Plane's weather: is it the real one?) | ABSENT | X-Plane datarefs through the position feed |
| W36 | Validity and age of each weather product in ONE place, with what is too old for the flight hour | PARTIAL: each card says its source and hour | — |

## 7. Briefing — everything else that is missing

**Notices and aerodromes.**

| Id | Parameter | Today |
|----|-----------|-------|
| N1 | NOTAM of departure, arrival, alternates, en-route aerodromes and FIRs crossed, filtered by hour and level (closed runway or taxiway, unserviceable aid, changed procedure, obstacle, restricted area) | ABSENT in V3 (a warning sentence; V2's ODV page read division NOTAMs) |
| N2 | Real activation of zones (AUP / UUP, AZBA for the RTBA, NOTAM) at the hour of passage | PARTIAL: published hours shown, « actual activity not known » said; network activations in V2 only |
| N3 | Aerodrome frequencies (ATIS, delivery, ground, tower, approach, information), en-route frequencies by sector / FIR | PARTIAL: online network controllers and zone frequencies only |
| N4 | Aerodrome operating hours, customs, fire category, PPR, fuel grades available, handling, parking stands | ABSENT (fuel grades also drive F9) |
| N5 | Approach minima of the procedures expected (DA / MDA, RVR, circling), missed approach in words, MSA sectors, transition altitude PER AERODROME | ABSENT / per airline |
| N6 | Runway lighting and approach lighting, PAPI, slope (P1) | ABSENT on any card |
| N7 | Taxi routes and expected taxi time, hot spots, de-icing | PARTIAL: ground charts posed |
| N8 | Navaid outages against the aids the route and procedures need; GNSS RAIM prediction | ABSENT |
| N9 | Local hazards: birds, noise abatement, gliders, parachuting, VFR mandatory routes | PARTIAL: VAC content, VFR points and circuits |

**Route and airspace.**

| Id | Parameter | Today |
|----|-----------|-------|
| R1 | Minimum altitudes per leg (MEA / MORA / MSA) IN the navigation plan, with the cold correction (W32), and a check of the planned level against them | PARTIAL: grid MORA on the map and as the floor of « Auto »; since 29 Dec 2026 the highest MORA of the route in the brief, with an amber point when the level is under it, and per leg as a column of the brief's navigation plan (SPEC 9.13); no MEA / MSA, no cold correction, not in the Map's plan |
| R2 | FIR boundaries with estimated elapsed time (item 18 EET/), frequencies at each | ABSENT — set aside on 29 Dec 2026 (ergonomist): a list of FIR without entry hour or frequency decides nothing and the Map shows it; to reopen with the entry hour per FIR |
| R3 | Airspace classes crossed and what each requires (clearance, radio, transponder, flight plan), RVSM as a rule, 8.33 kHz, PBN required by the route against the aircraft's | PARTIAL: the cut and the list at a point; equipment and PBN are constants in the FPL |
| R4 | En-route alternates, take-off alternate, ETOPS / EDTO entry and exit points, equal-time point, point of no return | ABSENT |
| R5 | Drift-down and depressurisation escape against terrain; oxygen need above FL100 / FL130 on an unpressurised type | PARTIAL: since 29 Dec 2026 an amber point of the brief for a PISTON aircraft cruising above 10 000 ft whose sheet does not say « Cabine pressurisée » (SPEC 9.14) — admitted limit: an unpressurised turboprop gets none, the field has no « not filled » state; drift-down and escape ABSENT |
| R6 | Over-water and remote area equipment (rafts, vests, ELT), survival items of item 19 | ABSENT |
| R7 | Slot (CTOT), flow regulations, route availability at the hour (conditional routes) | ABSENT; RAD is checked |
| R8 | VFR: altitude chosen against the ceiling and terrain along the route, glide range over water or mountain, airspace transits to ask | PARTIAL: VFR layers and circuits |

**Times.**

| Id | Parameter | Today |
|----|-----------|-------|
| T1 | Off-block, take-off, landing, on-block as four planned times; block time against flight time; taxi-in | PARTIAL: flight date, taxi-out minutes, flight time, ETA per point |
| T2 | Local time and time zone of each aerodrome; night part (W33); aerodrome closing hour against the ETA and against the alternate's ETA | ABSENT |
| T3 | Endurance (item 19 E/) and the hour of fuel exhaustion; latest diversion time | PARTIAL: endurance and its hour in the brief, 29 Dec 2026 (`endurance.js`, SPEC § 9.12); autonomy against usable fuel (SOG-0737); no item 19, no latest diversion time |

**Aircraft and crew.**

| Id | Parameter | Today |
|----|-----------|-------|
| C1 | ATC flight plan complete: flight rules and type from the flight (today always `I` and `G`), equipment and PBN of the AIRCRAFT (today constants), item 19 (endurance, persons on board, emergency radio, survival, jackets, dinghies, colour, pilot), EET/, OPR/, PER/, RMK/, second alternate | PARTIAL |
| C2 | Aircraft state: deferred defects (MEL), hours to the next check | PARTIAL: `maintenance.checkEveryH` on the sheet; Maintenance holds the fleet |
| C3 | Persons on board, crew names and roles | ABSENT in the pre-flight |
| C4 | Speeds and limits card of the type (V-speeds, max crosswind, max tailwind, ceilings) | PARTIAL: `maxCrosswindKt`, ceiling |
| C5 | Threat summary: the three or four items of the day (weather, terrain, NOTAM, performance, fuel margin), each with its source | ABSENT (Missions has risks and objectives, written by the mission's author) |

## 8. Outputs — the briefing as one object

| Id | Output | Today |
|----|--------|-------|
| O1 | One briefing view that assembles quote, masses, navigation plan, weather, NOTAM, aerodromes and charts, each part with its hour of validity | ABSENT: the parts live in Fuel (steps), the Map (plan, cut, charts), Atmosphere, Missions (Brief view) |
| O2 | Printable / PDF briefing and navigation log (a print stylesheet exists for Report only) | ABSENT |
| O3 | Navigation log with fuel columns (planned, minimum, actual to fill), ETA / ATA, frequencies, minimum altitudes | PARTIAL: the Map's « Plan de navigation » without fuel, altitudes or frequencies |
| O4 | Load sheet (masses, limits, CG) | ABSENT |
| O5 | Copy as text; kneeboard in the simulator; export to Little Navmap, GPX | PARTIAL: the brief copied as text, 29 Dec 2026 (`brief_text.js`, SPEC § 9.11); `.fms`, `.pln`, ICAO text exist; no kneeboard, no GPX |
| O6 | The briefing kept with the flight, to compare after it (planned against flown: fuel, times, masses) | PARTIAL: Report reads SimBrief's planned fuel and masses; Fuel's own quote is not kept as a planned record |

## 9. Recommended order (the fuel session's opinion, to be decided)

The inventory is complete on purpose; building all of it is not the recommendation. Three facts weigh:

1. **The mass is the first hole of the quote.** Nothing else in §§ 2 to 4 changes the trip fuel as much on a jet or a
   loaded turboprop, the three limit checks (M2 to M4) cost little once the mass exists, the model already has the
   entry (`takeoffMass`) and a mass-aware method is already in the repository (Poll-Schumann, V2 only). Lot: M1 to M5 on
   the sheet (prefilled from the catalogue figures already stored), L2 to L4 as entries of the flight (prefilled from
   the mission's payload), S1 through the model, then F5 and S8 at the landing mass. Balance (S13) is NOT in this lot:
   it needs per-type arms nobody publishes in bulk; it is worth it for light aircraft and helicopters only, later.
2. **Two weather fixes cost almost nothing and remove wrong figures**: W1 (the hour of passage, already done by
   Atmosphere) and W21 (the arrival's TAF at its ETA). Then W2 (temperature per leg), already read.
3. **A briefing without SIGMET and NOTAM is not a briefing.** SIGMET (W20) has a public source the relay already
   reaches. NOTAM (N1) has no free worldwide source known to this session: it must be surveyed before anything is
   promised, and until then the briefing must SAY « NOTAM not read » at its head, as the zone cards already do.

Then, in this order: the fuel policy lines that are pure rules (F3 minimum in minutes, F5 by engine and flight rules,
F7, F8, F10, F11); the briefing view and its print (O1 to O3); planning minima (W22, N5), which need the minima read
from the charts; take-off and landing performance (§ 5), last, because it needs per-type tables the sheets do not have
and a wrong take-off distance is worse than none.

**Found on the way** (defects, not gaps): the warning « Landing mass above MTOW » compares the TAKE-OFF mass
(`model.js` `overMtow`, text in `module.js`); it never shows today, and must be corrected with the mass lot. The sheet's
`taxiFuel`, `reserveFuel`, `contingencyPercent` and `extraFuel` are edited in Maintenance and read by nothing in V3.
