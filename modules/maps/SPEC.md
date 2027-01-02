# maps — specification (regeneration prompt)

This document describes the V3 map module completely enough for a developer or a language model to rebuild it without
seeing its code. It states the final behaviour only; why each rule exists is in [DECISIONS.md](DECISIONS.md), how the
frame mounts the module and what it needs from the frame, aerodb, fuel and atmosphere is in
[INTEGRATION.md](INTEGRATION.md), the reading of the V2 studio in [READING.md](READING.md). The phone rules this module
follows are `docs/technique/V3_SPECIFICATION.md` § 7.1 (rules 1–21).

## 1. Purpose and files

The Pilot application's map, fast on a phone:
- the route map of the planned or started flight, with its vertical profile, the weather cross-section and a common
  cursor;
- the route edited on the map (points and levels);
- the mission maps redrawn from what the mission stores;
- the administrator's tuning page of the zoom thresholds.

| File | Role |
|---|---|
| `module.js` and the files it imports | the screen (§ 4–14), split by concern (INTEGRATION § 1): `state.js`, `texts.js`, `style.js`, `screen.js`, `draw.js`, `data.js`, `layers.js`, `sheet_view.js`, `profile_view.js`, `procs.js`, `choose.js`, `coverage.js`, `tips.js`, `lv.js`, `vfr.js`, `flight_time.js`, `mission_view.js`, `weather.js`; on demand (`meta.lazy`) `edit.js` (§ 12) and `tune.js` (§ 14); no file above 60 KB |
| `render.js` (`window.MapsRender`) | the rendering core (§ 3), no interface text: design tokens, display profile, geometry, background, aerodromes and navaids, obstacles, fixes, VRP, cities, mission, grid and MORA, zoom logic, `draw()` |
| `render_airspace.js`, `render_route.js` | its two parts, classic scripts loaded after it (split on 29 Oct 2026 to stay under 60 KB): airspaces (choice along the route, shapes and labels), airways, AAR and NAT, the airspaces and airways at a point; the route's labels and trace. They read the core's helpers in `MapsRender.kit` (frozen) and expose their drawing as frozen namespaces, `MapsRender.parts.airspace` and `.route`, which `draw()` calls with a frozen `env = { theme, placer, pal }`; the theme lives for the drawing only (V3 § 10.29 e); the public functions stay on `MapsRender` |
| `profile.js` (`window.MapsProfile`) | the vertical profile (§ 8) |
| `mission.js` (`window.MapsMission`) | a mission's maps (§ 15) |
| `contours.js` (`window.MapsContours`) | contour lines (§ 6.10) |
| `lib/map_base.js` | MapLibre and the plain background, shared with atmosphere (INTEGRATION § 7); the relief layer (`reliefLayer`) and the base's place names (`placeLayerIds`), read by `draw.js` and `lib/map_embed.js` |
| `lib/profile_of.js`, `lib/aero_read.js` | pure, taken out of `layers.js` and `data.js` (SOG-1024): the display profile of a mode with the pilot's layers, and the reading of AeroDB along a route; the Map and `lib/map_embed.js` call them (INTEGRATION § 7 ter bis) |
| `lib/map_embed.js` | the map of a flight drawn off-screen, for printing (SOG-1024; INTEGRATION § 7 ter bis) |
| `lib/axis_window.js` | the window on a distance axis, shared with atmosphere (INTEGRATION § 10) |
| `lib/aero_symbols.js`, `lib/vertical_profile.js` | copies of the V2 studio's code (`SiaAero`, `SiaProfile`), diverging where this document says so |
| `lib/profiles.js` | generated: the studio's built-in display profiles (the country outlines of the plain background come from `aerodb.zoneOutlines()`) |
| `lib/maplibre-gl.js`, `.css` | MapLibre |
| `paint_aids.js` | the Map's painters that another screen calls as they are (the relay and the ergonomist, 16 Dec 2026, for the calibration aid of Maintenance › Cartes: « Cartes ne redessine rien »; case K1840). Pure (no module state, no page, no network). **Runways**: `arrowOf(toC, rw, list, magVar, col)`, `vecFrom(w, bw)`, `numPlaces(ctx, w)`, `numSign(raw, name, nx, ny, bw)`, `reserveRunways(ctx, arrows, pl)`, `paintRunways(ctx, arrows, pl, { bg, sign })` — moved from `procs.js`, which imports them back (`drawRunways` = `paintRunways` on `S.theme.bg`, each number pushed to `S.rwySigns`) and re-exports `arrowOf`, `vecFrom`, `reserveRunways`. **Procedure stroke**: `strokeTrace(c, pts, { bg, halo, alpha, col, width, dash })` — moved from `choose.js`, whose `strokeTrace` passes `S.theme.bg` (the pane and the consulted procedure, `consult.js`). `procTraces(rec, legs = rec.points)` → `{ parts: [[{ lat, lon }, …]], points }`: a procedure of the aerodrome cut as the Map traces a CONSULTED one (`pointsOf` of `frame/lib/pane_model.js`: its positioned points in order, the missed approach apart, a leg without position skipped); `points: [{ id, lat, lon, missed?, role? }]`, EVERY positioned point (the user, 16 Dec 2026: « même si le nom exact (faf/if/iaf) n'est pas écrit, le point le doit. impossible de caler sinon. »): the points added from a published table (`synthetic` 'faf', 'if', 'threshold'), the threshold, the missed approach (`missed`, drawn grey as on the Map), a leg without a named fix when it has a position (`id` '': the dot without a name); only an arc point (`arc: true`) is not one; `role` only when the record carries it. **Procedure points** (moved from `procs.js` on 16 Dec 2026, case K1844; `procs.js` imports them back and re-exports `place`, `LINE_H`): `place(pl, q, w, h, force, key, within, rank, gap)`, `LINE_H`, `NAME_GAP_PX`, `innerOf(r, gap)`, `linesWidth(ctx, line)`, `paintLines(ctx, lines, r, { col, muted, halo })` (the cartouche of a name), `paintFix(ctx, q, { bg, col })` (the circled dot, `FIX_R` 3.2, `FIX_W` 1.8), `fixParts(p)` (the name in bold, then « · IAF » smaller, part `s`, when the record carries a role), `roleText(p)` — the role is READ (`role`: an abbreviation as published, IAF, IF, FAF, FAP, MAPt, MATF, MAHF, or several in the order of the approach, « IAF/IF »), never deduced (no « first point = IAF », a leg code is not a role: the ergonomist, 16 Dec 2026); the base does not serve `role` today (the lot « points publiés », after alpha 7). **The aid**: `AID_LAYERS` (`[['aids', true], ['procedures', true], ['airspaces', true], ['airways', false], ['ground', true]]`, the order of the legend, the airways off at first); `AID_LAYERS_BY_KIND` and `aidLayersFor(kind)` (the ergonomist, 16 Dec 2026: under a ground chart GMC, ADC, APDC the ground alone — the runways always; under a SID, a STAR or an approach chart APP, IAC the four of the procedures; an unknown kind: the four); `GROUND_WORDS` `{ name, attribution }` (the Map's « Sol », `TX.gBtn` in four languages, and `ATTRIBUTION`, the words it writes where it draws the ground); `paintAids(ctx, toC, { W, H, bbox, navaids, points, airspaces, airways, runways, magVar, procedures: [{ parts, points, n, dash }], ground, zoom, layers, dark, scale, magVarAt })` → `{ navs, points, airspaces, airways, procedures, runways, fixes, fixNames, ground, groundNames }` (`ground`: what `aerodb.ground(icao)` returns, drawn by `paintGround` under the procedures as on the Map, at the Map's thresholds — nothing below `Z_LINE` 13; `zoom`: the zoom of the view, computed from the projection when absent), or `null` when a script of `PAINT_SCRIPTS` is missing — never an error (`aidsReady(scope = window)` → `{ ok, missing }`; `PAINT_SCRIPTS`, in the order of loading: `/frame/lib/vlimit.js` SogVlimit, `/modules/maps/lib/aero_symbols.js` SiaAero, `/modules/maps/render.js` MapsRender, `render_airspace.js` MapsRender.parts.airspace, `render_route.js` MapsRender.parts.route — the Map's own list, `screen.js` LIBS): ONE call of `MapsRender.draw` with the IFR route profile (`routeProfile(0)`) and the IFR starting thresholds (`ZOOM_IFR`), the layers off taken out of the profile and the data — the airspaces through `PA.drawZones` (`selectAirspaces`, the band and the outline, never a filled surface), the airways through `PA.drawAirways`, the navaids and the named points through the points layer; the aerodrome's runways ALWAYS (no layer: the axis and the thresholds are the first check of a calibration), the procedures at the level of the route in the hue of their number (`palette().procHues`), their points with the Map's circled dot and their names placed like the Map's (`reserve`, rank `procTag`, painted last by `top`: a name without a free place is not written). Not exported: the tracing of the FLIGHT's procedures (`procs.js` `layout`: 2 NM stub of a leg without position, missed approach, rounded turns) — it reads `S.route.path` and `S.procs`; exporting it means taking its segment loop out of `layout` into a pure function of a path, then replaying the procedure cases **Names of the points under a plate** (SOG-0954, the ergonomist, 18 Dec 2026: « un point dessiné a son nom ; on déplace le nom, on ne le retire pas »): `paintAids(…, { names: 'always' })`, passed by the calibration aid alone, places each point's name in the places of the Map's common mechanism of collision, `tagBoxes(q, w, h)` (the four corners, beside the point, then further above and below; the places of the « VAC, à vérifier » tags, `vfr.js` `vfrTags`, which import them) and, when none is free, paints it anyway at the first (`force: 'paint'`) — no second placer, no new threshold, no leader line (the common mechanism has none). Without the option (the flight Map), unchanged: the four corners, else the name is not written (case K1920). |
| `ground_paint.js` | the PAINTER of the ground (taxiways, aprons, stands, holding points, runway strips), moved out of `ground.js` on 16 Dec 2026 (case K1847) so that the calibration aid of Cartes calls it as it is: pure (no module state, no page). `sanitize(raw)` (the file of `aerodb.ground(icao)`, untrusted), `groundShown(items, toC, zReal, W, H, kinds, hl)` → `[{ it, pts }]` (the Map's zoom thresholds `Z_LINE`, `Z_NAME`, `Z_HOLD`, `Z_PARK`), `paintGround(c, pl, { shown, toC, zReal, W, H, dark, accent, runwaysOf, hl, hover, rw })` → `{ drawn, holdBars, strips, signs, holdMarks, hits }`, `stripsOf(icaos, toC, runwaysOf)`, `paintStrips`, the colours and `ATTRIBUTION`. `ground.js` keeps the state (the files read, the panel, the taps, the highlight), calls them and re-exports its former names |
| `zoom_table.js` | the starting zoom thresholds (`ZOOM_IFR`, `ZOOM_VFR`, § 6.6), taken out of `layers.js` on 16 Dec 2026: read by `layers.js` and by `paint_aids.js` |

The routing over the airways is a frame library (`frame/lib/routing.js`, INTEGRATION § 9); the ETA and the planned
position are derived by the frame's `frame/lib/flight_time.js` (§ 13; re-exported by `current_flight.js` during the transition, § 10.29 b).

## 2. What is read and written

### 2.1 Read

- **The current flight**: `pilot/<trigram>/current_flight.json` (schema: `modules/fuel/INTEGRATION.md` § 3). Used:
  `route.points` [{ id, lat, lon, alt_ft?, via?, awy?, wind? }], `route.dep`, `route.arr`, `route.altn`,
  `route.procedures` (v2: `{ dep: { rwy, sid, trans }, arr: { rwy, star, trans, app, appTrans }, by, at }`, read through
  `proceduresOf`), `route.text`, `level.ft`, `aircraft.type`, `profile` { climbFpm, climbKt, descentFpm, descentKt, tocNm,
  todNm, `declaredCeilingFt` (the ceiling the sheet declares) and `climbLimitFt` (the climb limit the performance model calculates, written only when lower) — SOG-0674, 24 Dec 2026: the vertical profile draws ONE line, the lower of the two, where it falls in the scale, else said at the top edge with « ↑ », named by Fuel's words in the language of the screen (`modules/fuel/ceiling.js` `profCalc` « Limite de montée calculée : FL… », `profCeil` « Plafond : FL… »); the old unnamed `ceilingFt` is not read (a flight written before has no line until the next quote), `path` [{ nm, ft }] (the planned vertical path of the quote, ALWAYS written with a quote: SOG-0927), `marks` [{ kind: 'toc' | 'step' | 'tod', nm, ft, to?,
  endNm? }] (TOC, each change of level, TOD, as the quote counts them) }, `quote` (`minutes`, `legs`
  [{ id, min, origin }], `taxiMin`), `planned_at`, `started`
  (`at`, `diverted`), `progress` (`actual`, `phase`, `fuelRemainingKg`, `remainingNm`), `by`, `updated_at`.
  - `alt_ft` is the level held from that point on, never on the first or the last point; the flight leaves at
    `level.ft` and a point without `alt_ft` keeps the previous level. Fuel's quote counts it (`stepLevels` of
    `frame/lib/vertical_path.js`), so the profile draws it through `profile.path` and `profile.marks`; it is written next to the
    point's name ("LMG · FL280").
- **The device's settings**: `cache/maps/ui.json` `{ preset, layers: { <mode>: { <key>: bool, detail, zoom } } }`
  (§ 6.7, § 14).
- **The airline's display profiles**: `airline/map_profiles.json` (§ 14), followed with `watch`.
- **The pilot's units**: `pilot/<trigram>/fuel.json` `displayAlt` (contour interval).
- **The airline's settings**: `ctx.airline` (`transitionFt` for `formatLevel`).
- **Missions**: `missions/<l>_<FAMILY>/<ID>/mission<ID>.yaml` (§ 15), on demand.
- **Weather**: the frame's weather layer `ctx.weather` (grid, world; cache only: the map never asks Open-Meteo), frame
  INTEGRATION § 14 (§ 9).
- **Aeronautical data**: `ctx.aerodb`, by area only (INTEGRATION § 3), and, for the procedures the flight chose, the records
  `aerodb.procedure(id)` and the runways `aerodb.runways(icao)` through `loadProcedures` of `frame/lib/flight_path.js`, read
  once per change of `route.procedures` (§ 5).
- **Terrain**: Terrarium elevation tiles (zoom 9, about 300 m), fetched through `ctx.net` from the host declared in
  `meta.net`, never with `fetch`: the module hands the bricks a `load(url)` built on `ctx.net` (profile relief, contour
  lines; `lib/vertical_profile.js` and `contours.js` diverge from the studio there). The Topo hillshade is a MapLibre source,
  fetched by MapLibre like the base map's tiles.
- **Base map**: OpenFreeMap (and VersaTiles) tiles drawn by MapLibre; MapLibre calls the tile hosts itself (declared in
  `meta.net`).

### 2.2 Written

| Path | Policy | When |
|---|---|---|
| `pilot/<trigram>/current_flight.json` | record merge | the route edited on the map (§ 12) |
| `cache/maps/ui.json` | cache | mode, layers, complexity step, device thresholds |
| `airline/map_profiles.json` | record merge | "Save for the airline" of the tuning page (§ 14) |

Nothing else is written; missions, aerodb's files and the frame's records are never written.

## 3. Rendering core (`render.js`, `window.MapsRender`)

Everything is a parameter; nothing is read from a page or a data global. The projection is given:
`toC(lat, lon) → { x, y }` (MapLibre's `map.project`, or the Mercator projection of the plain background).

- `routeProfile(levelFt)` → the built-in "IFR route" display profile, in the studio's profile shape (`zones`,
  `zoneList`, `zoneMode`, `corridorNm`, `elements`):
  - airspaces R, D, P, TRA, CTR, TMA, CTA within 10 NM of the route;
  - below FL195 low airways and airspaces below 19,500 ft; from FL195 high airways and airspaces above;
  - aerodromes (public and state), VOR / TACAN / DME / NDB, MORA, graticule.
  - **The VOR rose** (SOG-0175, reopened after the user's charts of Pontoise, Melun and Deauville; at a close zoom, `roseSize`): **one** fine circle, large, an **object of the map**: its radius is on
    the ground, **5 NM** (`roseSize` / 3.2 scales it), so it grows with the zoom (`pxPerDegree / (60 cos lat) × 5`); graduations **inwards** every 10°, longer every 30°; the **only numbers 0, 9, 18, 27**
    (tens of degrees) inside at the foot of their graduation, written along the circle (the top of the signs outwards: the 18 reads from the centre; none under a 36 px radius); a small **solid point
    inwards** at the four cardinal points and the **magnetic north arrow** from the station to the 0; turned to the station's declination (its own published `magVar`, else the frame's at the station: `magVarAt(lat, lon)` the screen gives `draw()`, read from `magVarCache` of `frame/lib/mag_course.js`, the 1° cell of `aerodb.magVar` — SOG-0928; never the nearest aerodrome's: with neither, **no rose**, never one turned by an invented declination; the same rule for a radial point « REN300010 » of a route, `SiaProfile.resolver({ magVarAt })`, which is not resolved without one; case D415);
    drawn with the points, so under the route and the names, thin and discreet (alpha .7). Noreg D143. **One scale for everything written on the circle** (SOG-0302): the numbers' height `fs`
    (1.5 × the long graduations, bold, 15 px at most), and from it the graduations (`fs` / 2.1, half of that every 10°), the four solid points (0.45 `fs`) and the head of the north arrow (1.2 `fs` long, 0.5 `fs` wide,
    its tip at the foot of the 0), so the arrows no longer grow with the 5 NM circle while the numbers stay at 15 px; noreg D209 (the ratio to the numbers is the same at 60, 150 and 450 px of radius).
- `selectAirspaces(list, profile, route)`: kept by family, floor and ceiling (`SiaAero.limitFt`) and the white or
  black list, then by the corridor (a route sample inside the airspace, or an edge within `corridorNm`).
- `rhumbAt(a, b, f)` (copy of `frame/lib/geo.js`, compared by `frame/lib/test/geo.html`): **one path along a direct leg, the rhumb line** (constant heading, the straight
  line of the Mercator map; the user: « un direct se fait au compas ») — the solid line, the profile's samples (relief, spaces crossed, TOC / TOD, cursor), the barbs and the places where the wind is read (`modules/fuel/winds.js
  samples`, `atmo.js posAt`), the progress projection (`flight_time.js alongRoute`, in Mercator coordinates) all follow it, never the straight lat/lon line in degrees (SOG-0243;
  noreg D167, D174, E20). The great circle of the whole route stays the thin dotted line beside it, on a direct route too. **The Map has no distance marks**
  (SOG-0928, the relay, 13 Dec 2026, item 6: `marks`, `viewMarks`, `markLabels`, their legend line and their colour are removed from the code;
  the drawn line of the route keeps its points, `S.linePts`, that the barbs follow); the distances are the navigation plan's (§ 8.7).
- `bboxOf(points, marginNm)`, `distances(points)` (great circle, NM), `mercator(bbox, W, H, pad)` → `{ toC, shown }`. The profile's
  axis keeps a round step from its window (1, 2, 5, 10… NM, a dozen at most, 40 px at least between two; SOG-0177, noreg D142).
- `drawBackground(ctx, toC, W, H, rings)`: sea, land, borders.
- `draw(ctx, { toC, W, H, scale, bbox, profile, data, route, hideVrp, zoom, lines, reserve, magVarAt })`, where `lines` are the
  polylines of the route's points that the route itself traces (null: all of them; § 5, Procedures) and `reserve(placer)` is
  called right after the route's labels so that the screen reserves its own (the chosen procedures' names and constraints), drawing order:
  1. every label of every layer gets its place from **one collision pass** (below), whatever the layer's drawing order;
  2. airspace shapes (ICAO symbology, `SiaAero.drawAirspaces`);
  3. airways (all strokes, then all names, so that no stroke crosses a name; then **the one-way arrows**, SOG-0078: AeroDB publishes `dir`
     per segment, `F` (from `a` to `b`), `B` (from `b` to `a`), `FB` (both ways), absent (the source is silent); a segment with `F` or `B`,
     at least 18 px long, carries a point in the allowed direction — **its cartouche keeps a triangle as high as itself, in its colour, at its downstream end, cut from the body by a white line, at every zoom** (SOG-0461, noreg D264); the background colour is stroked across the base of the point only, never round it (SOG-0907, D403); a segment with no cartouche has **one** small filled triangle at the middle from an effective zoom of 9 — in the
     airway's colour, at the middle of the stroke, or beside its name's box when that box takes the middle (the side with room, nothing
     when there is none), all the triangles of a colour in one path; `FB` and no `dir` change nothing; never in the light drawing; the
     tooltip adds « one way a → b » (the allowed direction) or « both ways »; noreg D118 (the arrows, the cost: +1 ms for 608 arrows) and D119);
  4. aerodromes and navaids (`SiaAero.drawPoints`, § 3.2);
  5. airspace labels;
  6. graticule and MORA (the highest MORA of 2, 4… degree groups when a degree is narrower than 70 px);
  7. the route on top: line, points and their labels; then **every text of the layers under it** (D, the ergonomist, 20 Dec 2026, « un texte n'est jamais barré
     par un trait »; 21 Dec, the name of LFBO cut by the route): the requests of the layers `points`, `vrp`, `zoneLabels`, `airways`, `airwayNames`, `aar`,
     `nat` and `gridMora` keep the place the pass gives them but are painted in the layer `texts`, after the route and the screen's `signs`, each on its pale
     background (the towns gather theirs for `drawCities` and stay in their layer); in every view (K2224). The layer `texts` comes after the screen's
     traces too (`screenTraces`: the SID, STAR and approach of the flight), the ergonomist, 21 Dec 2026, « LFBO Toulouse Blagnac » read « FBO », its L under
     the white edge of the SID (case K2235); only under the veil of « choisir sur la carte » does what the screen draws stay above every label;
  8. over the route's line, the boxed names of the airways that route legs follow (§ 3, airways).
  **Colours** (V3 § 10.29 f): every cartographic colour of the map (route, plan, airways and their level, AAR, NAT, the
  procedures SID / STAR / approach, terrain, MORA, alternate, actual position, winds, VFR, mission zones) comes from one palette,
  `MapsRender.palette(dark)`, day and night, read by the renderer and the screen (procedures, legend, position, barbs); the
  "paper" colours stay the design tokens (`tokens`, `themed`).
  In the code (V3 § 10.29 d) this order is **one list of layers** in `draw()`, each `{ id, reserve(), paint(ctx), bare }`: every
  `reserve()` first (`screenLabels`, `routeLabels`, `missionPoints`), then every `paint(ctx)`; the order of the calls no longer
  decides any place (V3 § 10.30: **one collision pass** per drawing, by the closed priority list below; a label without room
  slides along its anchor or is left out; the base map's own labels do not move):
  `zoneShapes`, `airways`, `under` (the screen's `under`: the lines of the VFR tracks, under the aerodromes, the runways, the beacons and the route; D, the
  ergonomist, 20 Dec 2026, « une piste n'est jamais cachée par un tracé »), `points` (aerodromes, navaids, airway fixes), `aar`, `nat`, `airwayNames`, `vrp`, `zoneLabels`,
  `gridMora`, `missionZones`, `missionPoints`, `cities`, `route`, `signs` (the screen's `signs`: the heads of the VFR tracks, the hand arrows, the reporting
  points), `texts` (the held texts, above), `dim` (the choose mode: `dim` option, 0 to 1, the share by which what is
  already painted fades), `screenTraces` (the screen's `overRoute`: the chosen
  procedures), `airwayOver` (the boxes over the path), `screenTop` (the screen's `top`: the procedures' labels), `missionTexts` (last).
  **The texts of a mission** (31 Dec 2026, « texte sous un tracé »): the names of its zones and points are asked from the pass like every
  label and painted by `missionTexts`, after every stroke, its route included. A point name takes one of six places round its disc
  (NE, SE, NW, SW, centred above, centred below); without room it is silent, the target's and a route point's are always written. A route point that is a point of
  the mission shown (departure, turning point, target, arrival; `missionNamed`) does not write its own name (its level and time on station stay): the point carries
  one name, the mission's, « XXAA · départ », « … · cible » (the ergonomist, 31 Dec 2026; case K3632).
  It returns the frames it drew for the tooltips and the gestures: `airways [{ x, y, r, g }]`, `labels`, `barbs`,
  `navaids [{ n, x, y, merged }]`, `aerodromes [{ a, x, y }]`, `vrps`, `tocTod`, and `zoom { shifted, effective, tier,
  kept }` (`kept.byKey` per family).
- **Target form of the labels (refactor R-M2 + R-M5, § 10.33).** Three lots, pushed apart:
  - **(a) one boxed-label primitive** in the render kit, `MapsRender.cartouche(ctx, r, { runs, hue, swatch, full, alpha })`
    (a frame, a halo, text runs `{ text, color, weight }`, an optional hue swatch, the full or faded look), the only drawer of
    the procedure labels (`procs.js`), the choose mode's labels (`choose.js`) and the airway boxes (`render_airspace.js`); the
    procedures' hues `PALETTE.sid / star / app` read the design tokens `--sog-map-sid / -star / -app` (Features SOG, R-F3), the
    hex values staying only as the fallback when a token is missing.
  - **(b) every layer declares its labels** instead of taking the placer itself: `{ layer, prio, key, anchor, boxes: [rect, …],
    paint(ctx, rect) }` — `boxes` the candidate rectangles in the layer's own order of preference (its sliding along the anchor),
    `paint` writes the label in the rectangle the pass gives; `many()` of `data.js` deduplicates the answers of aerodb **by a key
    per kind** (`keyOf`: airspace `type|key|name|lower|upper|first ring point`, airway segment `route|a|b`, aerodrome `icao`,
    navaid / point / VRP `id@lat,lon`, town `name@lat,lon`) instead of by object identity (which frozen copies defeat), so
    `drawAirways` no longer deduplicates for it. **The SIA key does not identify an airspace**: in the published bases one key
    can name several airspaces (LF600 is both a SUR and a PRN; 74 such keys in the French base), so an airspace is the whole of
    its type, key, name, limits and first ring point (unique in the fr, es, de and gb bases); the label requests of the airspaces
    use the same rule (`zone:type|key|name|lower|upper`).
  - **(c) one collision pass**, `SiaAero.pass(ctx, run, rankOf)` (`lib/aero_symbols.js`), replaces the placements in the order
    of the calls. The drawing `run(ctx, pl, first)` is played **twice**: a mute round on a context that paints nothing **by
    construction** — a local object of the Map's own (`muted`, one per canvas: every drawing method a no-op, `measureText` on a
    measuring canvas of its own), never a Proxy over the real context, so no stroke of the first round can reach the screen; the
    `bare` layers, strokes only, are skipped. Its one link to the real context is `canvas`, the real element, for reading:
    **no drawing code of the Map writes through `ctx.canvas`** (width, height, style, `getContext`), else the mute round would
    touch the real canvas; the day one needs to, the mute context exposes a canvas of its own (Securisation, audit line 110) —
    lists every request `pl.ask(req)` and every
    symbol reservation `pl.add(rect, rank)` — first of all, **the buttons that float over the Map** (the right column of the frame's
    overlay `.f-ov-btn`, the controls of the map library `.maplibregl-ctrl`, read from the page at each full drawing, `draw.js`
    `controlBoxes`, 3 px of air), reserved by `keepOut` with the rank `'keepOut'` (out of the list, so at its head): no label of the Map is ever placed
    under a button, it takes another free place or stays silent (the ergonomist, 20 Dec 2026, K2116; a button is fixed on the
    screen, the pass is common to all the labels). **A forced label neither** (an end of the route, a procedure's name: the relay, 23 Dec 2026,
    K2699, LFXD's name under the « i » of the attribution): the pass knows the places of `'keepOut'`; with no free place, a forced label takes
    another of its places (its corners kept for the route, `around`, included), free first, else one at least clear of every button; none, it is silent. **A runway number stays against its threshold** (`paint_aids.js` `numPlaces`, the ergonomist, 20 Dec 2026 on the
    capture of K2116: « 23 » slid onto the tip of a VFR route read as that track's name): three places only, each box touching the threshold (behind it in the axis, then
    behind on either side, 2 px of air), the places on a stroke of a VFR track drawn for its aerodrome (`w.avoid`, `circuits.js` `traceStrokes`) after the others, except a
    stroke that ends at this threshold (a final on the axis, 6 px: the number keeps its place over it, K2007); with no place off the strokes, the black box is painted over
    the stroke (D, the ergonomist, 20 Dec 2026: « une piste n'est jamais cachée par un tracé »; the tracks are painted under it; K2225); with no place at all the number
    is not written (a missing number comes back when the map moves, a misplaced one misleads); the threshold vectors reserved before the track labels take the vector as
    painted (head, wings, halo, 2 px), no longer padded by 7 px onto their own number's place; the pass then places them in the order of `rankOf` (stable inside a rank: the order
    in which the layers asked), each taking its first free candidate or none; the painting round replays the drawing, each
    request finding its decision by layer, key and occurrence (a request the first round did not see, its code having taken
    another path, takes a place still free without moving anything). Rules of the pass:
    - **one box per key**: requests sharing a non-empty `key` get one box, the best rank's; a navaid, airway fix or VRP that is
      also a route point (`id@lat,lon`, four decimals) is written once, by its own box — the route adds none, its ETA stays;
      **an aerodrome of the route** likewise (sixth reading, gap 4) — its ends, a stop on the way, the alternate (`onRoute`): the
      route's label of that point is keyed by the aerodrome's code, the aerodrome's name is that one box, at rank 1, in the
      aerodrome's style, always written (`force: 'paint'`, as the route's ends were), and the alternate's grey code is not written
      again beside it. The merge happens only when the map draws an aerodrome of that code; otherwise the route's label stays — a
      4-letter route point that is not a drawn aerodrome is never swallowed. The key is
      the ICAO code alone: the route's point and the base's aerodrome are rarely the same position to four decimals (LFBO
      43.6293, 1.3638 in a route, 43.6351, 1.3679 in the base);
    - a request with a `parent` (a key) is left out when its parent is: the true tracks of an airway ("097°") go with its box;
    - `force: 'paint'` (the route's ends, the procedures' names) paints at the first candidate without reserving when nothing is
      free; `force: 'reserve'` (the choose mode's aerodrome code, a mission point, TOC / TOD in the profile) reserves it anyway;
    - the pass hides nothing because of a zoom: what a zoom hides is the zoom rule's (below).
    The map's list is `RANK` of `render.js`; the vertical profile goes through the same pass (`profile_view.js`, the profile's
    canvas and its own placer) with its own list `PROFILE_RANK`: TOC / TOD, the chosen procedures' constraints, the cruise levels,
    the airspaces' names, the obstacles' elevations, the airway points; its "+n" box is reserved before them.
  - **The closed priority list** (the user's arbitration of 30 Oct 2026, the ergonomist's of 23 Dec 2026 for the route, the reporting points, the
    beacons and the aerodromes — K2864; no number scattered in the layers), `RANK` of `render.js`: the symbols of the aerodromes and of the
    reporting points (reserved, not written: a label moves off them); 1. the name of an aerodrome of the route (`end`: its ends, the pinned, the
    consulted; code, and name from `runwayZoom`; the choose mode's code first); 2. the runway numbers at the threshold; navaid symbols (the symbol
    of a DME standing on a threshold gives way to the runway number: without it « 32L » vanished under TBN at LFBO); 3. the procedures' labels (in
    the order the screen asks: the highlighted procedure, the chosen ones, the touched family, the others); 4. the route: its points (names,
    levels, ETA), TOC / TOD, the cartouches of the airways the path follows, and on a mission map its points; 5. the reporting points' codes (the
    base's and those of a read sequence, `vfr.js`); 6. the navaids' boxes; 7. the codes of the other aerodromes, then those of the minor fields
    (heliports, ULM platforms, restricted: `adMinor` of `lib/aero_symbols.js`) — a code without a place is not written at this zoom, its symbol
    stays and a touch on it pins it; a minor code keeps off the lines drawn (the route, the great circle, the directs, the alternate's line, the VFR
    lines: `render.js offLines`, K2937), trying below, above, right, left, then the four corners beside its symbol; none free of lines, it keeps
    its first place (a line never silences a code); 8. the names of the flight's procedures and of their points; 9. the rest, in this order: airway boxes off
    the path and their true tracks, AAR and NAT names, airway fixes, obstacles, airspace names, MORA, graticule, towns, mission zones. No line
    is an obstacle (a circuit, an itinerary, a departure): a label moves off a label or a symbol, never off a stroke.
  - **Sliding before silence.** At a terminal the aerodrome of the route wins over the route; the route's ETA then tries, after
    its four places around the point (under the name, above, left, above left), places beside the trace 16, 32, 48 and 64 px
    along the next and the previous legs; TOC and TOD try their four corners, then the same corners around a point of the trace
    16 to 64 px on either side (following the profile's path, `MapsProfile.posAt`); never off the trace, and silent when nothing
    is free (the diamond stays).
  - **Labels leave the route's line clear** (user, 1 Nov 2026, LFSG: the aerodrome's name under the inbound leg, a beacon's box
    and an airspace name crossed by the route): when the first place of a label is crossed by the route's line (the flown path,
    procedures included), its places the line does not cross are tried first, then the others in their order; an aerodrome's
    name then has a place above its symbol, a beacon's box its three other corners (`around`, tried only in that case). A
    label whose every place is crossed keeps its order (an airway box laid on a leg the route follows stays on it); away from
    the route nothing changes.
  - **What a zoom hides is said by the zoom rule**: a label left out at a zoom because of its kind is the profile's threshold of
    that element (`map_profiles.json`, `runwayZoom`, the tuning page's thresholds § 14), never a pixel or zoom threshold hidden in
    a layer; what remains in a layer is geometry (a label longer than its segment is not written).
- **Aerodromes by importance** (user, 5 Nov 2026: « si on a une importance relative des AD les uns par rapport aux autres, on
  montre les plus gros avant les plus petits »; the US at z5 was covered with big symbols): one rule for every zone, K like LF.
  Each aerodrome has a score (`AD_RANK`, `lib/aero_symbols.js`, a pure function of the record; a value out of range counts as
  absent), in this order of weight: an ICAO code of four letters (the designator of the aerodromes with published procedures and IFR
  flights; the small strips have none) 1000; a tower 400, else AFIS 150; the longest hard runway, up to 5000 m, 0 to 500;
  25 per runway, 4 at most; a State aerodrome 50, a public one 20; behind: a heliport −600, a water aerodrome −100, a closed
  military one −100. At every zoom the drawn aerodromes are **the first `adCap` of the view by score** — one per 12 000 px² of the
  view, 12 at least (about 60 on a desktop screen, 16 on a phone) — then thinned by the collision of their symbols as before; the
  route's ends and the alternate (`end`) are always drawn, first; the small ones appear by zooming, the view then holding fewer.
  The name follows its symbol (it is asked only for the symbols drawn), **just outside the place its own symbol reserves** (`adExtent`, the one
  measure of the reservation and of the label, every kind: the ticks of an open aerodrome or heliport to 1.95 times its size, a long runway 1.7,
  a plain circle 1.2; at 1.9 the name of an open aerodrome fell in its own ticks and was silent off the route — the relay, 23 Dec 2026, K2698). **The symbol follows the zoom**: 60 % of its size at
  `COVER_ZOOM` (7) and below, full size from `runwayZoom` (the company's setting, 11 by default), linear between. Mission maps
  (drawn in full) have neither cap nor reduction. Noreg D101. Cost, at rest (A/B, 24 drawings, the real « us » base, KSET → KDOV,
  Auto): z5 46 → 29 ms, z6 32 → 19, z7 24 → 16 — the rest is the airspaces' native painting (see DECISIONS « Aerodromes by importance »).
- **Overview rule** (under 120 px per degree): only aerodromes and VOR / TACAN within 15 NM of the route, airways whose
  middle is within 30 NM, no obstacles. Closer views show everything the profile allows.
- **Density** (`tierOf(px per degree)`: far under 80, mid under 300, near beyond, computed on the effective zoom § 6.6;
  `densify(data, tier, profile)`; mission maps are drawn in full; with `vfrDensity`, VRP at every tier):
  - far: large aerodromes only, no navaids, airways with their boxed names;
  - mid: plus the airway points and the minimum level under each name ("F195");
  - near: everything, plus each segment's distance (NM) with the level on one line under the name ("22 · F065"), the true
    tracks near both ends ("097°"), VRP and obstacles.
  An airway segment is drawn and labelled **once** (keyed by its route and both ends: the corridor's several boxes give the
  same segment as distinct objects, and the second used to slide its label further along the same line), only when the
  segment is longer on screen than its label; the longer segments are placed first (two labels that would overlap: the
  longer segment's stays).
- **Airways** (`drawAirways`), as en-route charts: low airways solid blue, high airways dashed purple. The band of a segment
  (SOG-0814) comes from one rule, `MapsRender.awBands` (render.js), read by the drawing, the light drawing of a gesture and the
  hover. Each band is decided by the levels when they suffice; what they do not say, the name says (U: high, otherwise low).
  LOW: a floor read under FL195, yes; a floor read at FL195 or higher, no; no floor read: yes if the ceiling read is at FL195 or
  under, otherwise the name. HIGH: a ceiling read above FL195, or a floor read at FL195 or higher, yes; a ceiling read at FL195 or
  under, no (a ceiling AT FL195 is not high); otherwise the name. A segment across FL195 is in both. A level not read is never read
  as 0 nor as unlimited: missing, not a number or 0, floor as ceiling (66 000 ft and more is UNL, read). A segment is drawn once: low style when the
  low layer takes it, dashed high style when only the high layer does. Its hover says « voie basse et haute » for both bands
  and writes no level when none is read; one level read beside one not read writes the one not read « ? », the mark of the
  common writer (`SogVlimit.UNREAD`, SOG-0815): « FL065 → ? », « ? → FL315 », never « SFC » nor « UNL ». The pair is joined as the
  common writer joins one (`SogVlimit.joined`), each level by the one writer of an airway's level, `MapsRender.awLimit` (render.js),
  which the profile's blocks use too: « 4500 ft AMSL » under 5000 ft, « FL065 », « UNL » from 66 000 ft. The name in a
  filled box laid on the segment (readable left to right), at its middle; when that place is taken (the route's labels are
  placed first by rank) the box slides along the segment, never beside it, and is left out if no place is free; a segment shorter
  than its box asks for nothing. The box of an
  airway that a route leg follows (the leg's two points are the segment's ends) is painted after the route's line, over it,
  with a background edge that interrupts the line; its place does not depend on the route (no jump when a leg is added).
  **A write refused by the storage** (full, out of order; SOG-0608, rule of SOG-0607) is not lost: `saveRoute` keeps `{ base, mine }` in `keep.refused` (path → edit) and the cross of a flight's mission window keeps its path in `keep.refusedLeave`, IN MEMORY only (no other storage), outliving the unmount; leaving the Map for Réglages is NOT asked about; the write is tried again at each gesture and, at the mount after the flight is read OR when the address becomes the Map's again (Réglages is a screen of the frame laid over the Map, which stays mounted: `hashchange` → `retryHeld()` in module.js), by `retryRefused()` / `retryLeave()` (`setRoute` applies the edit on the flight read again: what another module wrote meanwhile stays); the failure note is raised at the FIRST failure only (with a key: `maps:routeRefused`, `maps:leaveRefused`; the confirmed write dismisses it with `ctx.dismissNote`, as the missions workshop does) (raised again after a confirmed write followed by a new failure); the Map adds nothing to its screen (the frame shows the state, SOG-0608 lot B; the declaration to the frame's mechanism waits for its push, with the two `{quoi}`: « route de la carte », « carte du vol »). Only the most recent write sets or clears the state.
  In Edit mode the dragged point and its ring stay above everything (the screen draws them last). Segment ends after them
  (`drawFixes`: a triangle and the id; a navaid at the same place is drawn with its own symbol instead).
- **AIP notation** (`sia(airspace, word)` → [main line, activation · information]; `siaLimit`, `siaPair`): "TMA 8 AQUITAINE 2000 ft AMSL → FL145 D".
  A limit is written by the suite's ONE writer, `frame/lib/vlimit.js` (SOG-0785, `window.SogVlimit`, first in `LIBS`): FL### (FL999 → UNL),
  SFC, « 2000 ft ASFC », « 2000 ft AMSL » (the reference always written), « 600 m AMSL » (the published unit kept); the pair with an arrow.
  **An unpublished limit** (empty; SOG-0801, V3 Frame's lot 2534a63c6): a floor is written « SFC », a ceiling « ? » — never « UNL »,
  never « SFC » (« D 91 FLAT · SFC → ? », its sheet « Limites : SFC → ? »); the band of such a zone still rises to the top of the
  profile (floor 0, open ceiling, dotted edge), only the word says it is not known. No writer of the Map completes a limit by itself
  (`a.upper || 'UNL'` in the profile's subtitles and in `MapsProfile.at().zones` went through the one writer in SOG-0801).
  The axis of the airspaces graph (`lv.js` `axisText`) is written by the same file (`boundText`): « FL060 » from the airline's transition
  altitude (5,000 ft otherwise), « 4000 ft » under it, never a thousands separator; the title of a column says the pair. The class is written by `shownClass(airspace, word)`: the letter
  after a written type; without a written type (« OTHER »), `word(cls)`, the word of the language (`classWord` of `lv.js`: « classe D »).
  Called without `word`, `sia` and `shownClass` give the letter alone (« AQUITAINE 3 SFC → FL065 D »): every caller on a screen passes
  it. Airways: `awLimit(ft)` (FL from 5,000 ft, UNL from 66,000 ft).
- `airspacesAround(list, lat, lon, more)` → `{ shown, also }` and `airspacesAt` (its `.shown`), `airwaysAt(hits, x, y)`:
  what is under a point (§ 10).
- `sortAirspacesTopDown(list)`, `vrpCode(id)`, `vrpRotary(v)`, `vrpColor(v)`, `dedupeVrp(list)`, `effectiveZoom`,
  `detailZoom`, `atZoom`, `byZoom`, `zoomOf`, `pxOfZoom`, `tokens()`, `themed(ctx, tokens)`: below.

### 3.1 Airspace limits

- **One reading of a vertical limit**, `SiaAero.limitRead(text, top)` → `{ ft, rel, unl, ok }`: the number is read
  before the word ("ASFC" contains "SFC" and is not the ground); FL × 100; metres converted; `rel` for ASFC, AGL, AAL,
  SFC and GND, never with AMSL / MSL; `unl` for UNL or 66,000 ft and over; `ok` false when the text is empty or
  unreadable (`ft` is then 0 for a floor and infinity for a ceiling). `limitFt` is its value in feet. Filters, the list's
  graph and the vertical profile read limits with this function and no other.
- **No space from the surface to the ceiling in the vertical views**: `SiaAero.surfaceToCeiling(space)` is true for the
  types SIV, FIR, UIR and CTL, and for any space from the surface (SFC / GND, or an unreadable floor) to the ceiling (UNL,
  or an unreadable or empty ceiling). Such a space is neither in the airspaces list nor in the vertical profile; the map
  itself keeps its thresholds by type. **Except the family of the layer « Zones D / R / P »** (SOG-0801, the ergonomist,
  4 Dec 2026: a safety information the profile kept silent): an R, D or P (the types of `SiaAero.LAYER_GROUPS.asDrp`, the
  families of the layers defined ONCE in `lib/aero_symbols.js` — the script every profile loads, the Map's as the embedded one
  of `lib/profile_embed.js`, which has no `layers.js` — and read by `layers.js`) is never left out for its limits — from
  SFC to UNL, or unreadable, it is a numbered line of the list (« R 99 TEST · SFC → UNL ») and a band of the profile, over
  the whole height when its limits are unreadable (floor 0, open ceiling); its sheet writes the limits as published. The
  SIV, FIR, UIR and CTL stay left out whatever their type list; a controlled space from SFC to UNL too; then the profile's
  rule of 500 ft applies as before. Cases F396 (R 99 TEST of the common base), D26, D28, D29.

### 3.2 Beacons in the same place

- `SiaAero.drawPoints` takes places from the highest rank to the lowest: TACAN, VOR, DME, NDB, ILS / LOC (a DME paired
  with an ILS comes after its ILS; the ILS symbol carries "(D)"); an ILS's place includes its feather. A beacon without
  place is attached to the nearest kept one; close up (300 px per degree and more) every beacon is drawn except one whose
  symbol would fall on a kept one. Drawing goes from the lowest rank to the highest, so an ILS stays underneath.
- Over a beacon (within 9 px) the tooltip gives "VOR BZH 110.65" and either "also here: ILS 25L BG 109.9" (the
  attached ones) or its name.

- **The great-circle route** (SOG-0145, 9 Nov): `drawGreatCircle` (`render_route.js`), layer `gc` just under `route`: the shortest path
  between the flight's departure and arrival (the route's two ends, carrying those codes: nothing without a known arrival), 48 legs
  (`greatCircle` in `state.js`, longitudes kept continuous across the date line), thin dotted line (a 0.1 px dash and a gap: round dots)
  in the route's tint at half opacity; its screen points are `S.gc.q` (kept by `draw.js`), its length `S.gc.nm`. Over it (within 7 px, after
  the route's own hits: winds, reporting points, airways, beacons) the tooltip says « Great-circle route LFRS → LFML » and « 366 NM … ».
  Not on a mission map, not while choosing on the map. Noreg D125.

### 3.3 Every aerodrome drawn is takeable; the aerodromes of the flight are always drawn (16 Dec 2026)

The user, 16 Dec 2026, on the SIA hospital heliports (LF354 at Rennes, LF128): « ces zones devraient être cliquables, à ce niveau de zoom », and « pour LF128,
peut-on afficher la VAC ? Si on clique, on affiche les espaces aériens »; the relay: « tout ce qui est dessiné comme terrain est prenable »; the ergonomist: the
aerodromes of the flight always drawn, the search finds any aerodrome by its code. Cases K1841, K1842, K1843.

- **The code of an aerodrome** is the ICAO indicator, or the code of the SIA list (two letters, three digits: « LF354 ») when it has none — a heliport of the base
  has `icao` empty and its code in `id`. `MapsRender.adCode(rec)` gives it (render.js `AD_CODE`, a copy of `CODE` of `frame/lib/adnames.js`, SOG-0465: the
  classic script cannot import the module); the modules use `isCode` of adnames.js. Every gate of the Map that took four signs takes this code: the tap
  (`vfr.js` `adAt`: every drawn aerodrome, its record's code in `icao`; `endAt`, `vfrShown`, `adPos`, `vrpAt`), the runways (`procs.js` `wantRunways`,
  `wantDrawnRunways`, `runwayArrows`), the coverage (`coverage.js`), the choosing pane (`choose.js` `askOf`), the circuits and their sheets (`circuits.js`), the
  alternates proposed by Fuel (`altn.js`).
- **A heliport WITHOUT code** (the user, 22 Dec 2026, the hospital of Caen: its record read on his workstation is `{ icao: '', id: 'CAEN CENTRE HOSPITALIER',
  type: 'HP' }`, the click showed the airspaces; the ergonomist: « Le clic n'est JAMAIS inerte »): a drawn `HP` whose `adCode` is empty, with a name and a
  position, is taken by `ad_bare.js` `bareTap` (in `tips.js` `tapAt`, after the aerodromes; the same TAP_R). It opens THE sheet of an aerodrome (the `ad` block,
  `openData`): for title the name the base writes (`adLabel`), for body its kind « Hélistation » (`TX.adHeliKind`) and its position (`MapsRender.geoLabel`).
  Nothing else is read without a code (no reporting point, procedure or chart); no label is invented beside its symbol, no aerodrome is pinned (`S.vfrPin`
  stays empty). Under its line, AeroDB's block « code d'une hélistation » (`aerodb.heliportBlock`, frame/aerodb/heli_block.js; AeroDB, 22 Dec 2026; given its name AND its position, so that a code is linked by the name and the place, 31 Dec 2026, K3640) in a box
  `[data-heli-box]`: no list of the SIA, its sentence and its gesture (on a workstation with its launcher), or where the list is taken. Once the code is known
  (linked by name, or after « Prendre le fichier téléchargé »), `onCode` makes the sheet the one of the aerodrome of that code (`pinAd`, its VACH line).
  The block is disposed when the sheet changes or closes (`bareRelease`, `releaseAd`); an answer for a sheet replaced meanwhile does nothing. Case K2378. When the code of the list is already another record's (`code-taken`), the sheet gives the block `onOpen({ code, name, lat, lon })`: the button « {code} » opens that record's sheet (`pinAd`, type HP, the code of the list); a carrier without a place opens nothing (AeroDB, 31 Dec 2026; K3693).
- **The kept aerodromes** (`draw.js` `keptAds`, render.js `drawFrame` option `kept`): the ends of the route, the alternate, the aerodrome whose sheet is
  open (`S.vfrPin`, a search's « Fiche du terrain » included) and the consulted one (`S.consult`) are drawn whatever their kind and the layers, before the
  others and outside the cap of their number (`end: true`, `lib/aero_symbols.js` `drawPoints`: a V3 divergence); their record is the one read for the view,
  otherwise the base's (`aerodb.aerodromes({ icao })`, `S.adRecs`), otherwise `{ icao, lat, lon, name }`. Not on a mission map.
- **A closed aerodrome is not drawn** (the ergonomist, 23 Dec 2026; case K2860): an aerodrome whose nature AeroDB says `ferme` (`aerodb.natureOf`, the openAIP
  nature) has no symbol, no code, no label, at any zoom, in every mode and on a mission map, and nothing takes it at a touch. One place: render.js `byZoom`, by
  the `drawFrame` option `closed` that draw.js gives; the light drawing of a gesture and the touch list (`S.adHits`) follow what is drawn. A kept aerodrome
  (above: the flight's ends, the alternate, the sheet open) is still drawn: the pilot's own point is never hidden.
- **A kept closed aerodrome says so on its label** (the ergonomist, 24 Dec 2026; case K2893): while a closed aerodrome is drawn because it is kept (its sheet
  open, the flight naming it), its label on the map is its code followed by the word of `aerodb.natureWord('ferme')` in the language of the screen, « XXFE
  fermé »; no new sign. draw.js `keptAds` sets that `label` (nature.js `closedText`, the one reader of the nature on the Map); the sheet closed, it is gone.
- **The word follows a closed aerodrome into the flight** (the ergonomist, 24 Dec 2026; case K2894): « Ajouter à la route » stays lit for it, never an alert nor
  a question. Wherever the Map names it in the flight, its code is followed by the same word (nature.js `withClosed`): the card of its point in Édition
  (edit.js), its line in the navigation plan (nav_view.js), the departure, arrival and alternate in the title of the flight (screen.js `header`, the tooltip)
  and the folds of « Cartes du vol » (flight_charts.js). The records of the route's middle aerodromes are asked too (draw.js `wantAdRecs`, not drawn); their
  arrival rewrites the title and the open plan.
- **The purple label of a closed aerodrome in the middle of the route** (the ergonomist, 24 Dec 2026; case K2928): « XXFE fermé », the word of nature.js
  (`closedText`, given to `drawFrame` as `closedWord`), by the same placement as the other labels of the route (render_route.js `routeLabels`): the four
  places of the whole text first, then the four of the code alone — without room, the WORD yields, never the code. The two ends: the label of the kept
  aerodrome says it (above).

## 4. The screen

- **A direct from the controller** (SOG-0326, 13 Nov): `route.directs[i].trail = { from: { lat, lon }, dropped: [{ lat, lon }…], rejoin: { lat, lon } }` (written by Fuel with the direct, read here only; `directTrails` in `data.js` validates it: the last 20, 60 dropped points, finite bounded numbers, the target `to` still on the route, else nothing is drawn). `drawDirects` (`render_route.js`): layer `directsLost` under `route` = the initial route's abandoned part (`from → dropped → rejoin`) in the route's violet, 2 px, alpha .6; layer `directsDct` over `route` = the direct `from → to` as a SOLID stroke of `pal.direct` (day `#b8860b`, night `#ffd54f`) with a paper edge and the label « DCT » at two fifths of it, on the lower side (never dotted: the dots say the great circle). The simplified drawing carries both (`light.js`). The profile is built from the route's points: it follows the direct.
- **Fixed view** (`meta.fixed: true`, frame INTEGRATION § 9.2): the module root is a flex column at the height of the
  frame's view, `overflow: hidden`, `isolation: isolate`; nothing scrolls but the sheet's body.
- **Layout: header · map · sheet · bar.** Nothing between the frame's header and the map. The root's children are an
  invisible `h1` (1 px, clipped, at the root's top-left corner), the map box (`flex: 1 1 0; min-height: 0`, full width,
  the aeronautical layer on a canvas over MapLibre) and the sheet (§ 7).
- **Buttons over the map**, all in the frame's overlay layer (`ctx.overlay`, frame INTEGRATION § 9.3), 44 px round,
  name in `title` / `aria-label`, `aria-pressed` for the toggles, hidden with `hidden`, icons from `frame/lib/icons.js`
  (the module draws none). **Right column**, from the top: Edit the route (`route`, opens `#fuel?from=maps&focus=route`),
  Recentre (`fit`), the map mode (`mode`, the current mode's icon), Edit on the map (`edit`, toggle, icon `move4`),
  Follow (`follow`, toggle, icon `plane`, started flight only), then in Edit mode only Add a point (`add`, toggle, icon
  `plus`) and Undo (`undo`, icon `undo`, disabled with nothing to undo); the frame's full-screen button is the last one.
  **In Edit mode** only Edit (pressed), Add, Undo, Recentre and the full-screen button are visible: Edit the route, the
  mode and Follow are hidden while editing (they do not apply), so the column keeps five buttons.
  **Layers** (`[data-mp=layers]`, pressed while its content is open; named "Map to show" on a mission map) is a chip of the
  sheet's head, left of the grip (30 Oct 2026: a button and the pane it opens are neighbours, phone and computer alike); the
  map's top left corner holds nothing. With nothing to show (no flight, a mission without map) the sheet is its head line
  alone (collapsed, portrait; the landscape column has no collapsed position); a map waiting for its profile keeps the rule
  of before (the sheet comes with the profile).
  Route, mode and edit buttons are hidden on a mission map.
- **The modes panel** is in the overlay layer too (appended to the layer of `ctx.overlay`, which `over(el)` lays over the map
  box): six icon buttons in a row, anchored to the
  left of the mode button at its height, placed when it opens (the column may have wrapped, the map may be low); each with
  its name and help as tooltip and `aria-label`, the current one pressed (accent ring and inset shadow; red for CAM);
  closed by a choice, a tap on the map or the sheet, or Escape. Nothing is drawn over the map outside the frame's
  overlay layer except the light tooltip and the route point's card (§ 11, § 12), inside the map box.
- **Messages**: a floating notification (`ctx.notify`) for what must be seen once (the base's state at mount,
  GPS not enabled; the Edit mode's help is a folded « How to » in the screen, not a note); the sheet's notes (§ 7.6) keep what stays
  true. Never a line over the map.
- **Empty states**, written only when they change:
  - no flight (or a mission without maps, or an unreadable mission): the sheet is hidden, so are Recentre, the mode,
    the route and the Edit buttons; a compact card at the TOP LEFT of the map area, under the header, says it (row 1: "No planned flight" on the left, "Open Fuel" on its right; at most 100 px high at 390, the ergonomist, 28 Dec 2026, K3012), and with no flight at all its row 2, small, aligned left, is AeroDB's block of the absent base (`baseAbsent({ home })`, its sentence and its gesture, no second button while a build runs; never a floating note); the map then opens on the home aerodrome of the device identity (`aerodb.coords`: the base, else the delivered list), drawn as a kept aerodrome in the middle of the visible part, framed once (the base arriving later re-frames nothing; the ergonomist, 24 Dec 2026, K3012–K3015; the sheet of an aerodrome known only to the delivered list says « Les données de {pays} ne sont pas encore sur ce poste. » and leaves out the VFR section when it would only assert an absence, 28 Dec 2026, K3014); **three states** (K2818): no flight — that card; a flight of Fuel written WITHOUT route points (online the route is never computed: `route.dep`, `route.arr`, a distance) with both aerodromes known to the base — the Map draws the **straight line** departure → arrival (`directLine` of `data.js`: the positions of `aerodb.coords`, nothing recomputed, nothing written to the flight; `S.route.direct`), the profile follows (estimated path, § 8.2) and the notes say « Route en ligne droite. », with the link « Calculer la route dans Carburant » (`#fuel?focus=route`) only where the route can be computed (`aerodb.baseAbsent`, state other than `online`); a flight without departure or without arrival (a quote on a distance alone) — no map of the flight, the card says « Départ ou arrivée manquant : indiquez-les dans Carburant. » with the button to Fuel;
    the Layers button stays (its content holds the selector);
  - the aeronautical base's state, from `aerodb.state()` (and `on('state')`): `loading` "Aeronautical base loading…",
    `noaccess` "Data access not set on this device" with a button to Settings, `unpublished` (only when the access works):
    the common block of the absent base, AeroDB's sentence and gesture (`aerodb.baseAbsent({ home })`, the full block of Fuel,
    drawn by AeroDB's `paint` when it builds a known country — the answer carries its zones (`ids`), with or without a button: the usual
    aerodrome given, its country builds on its own and the block follows THAT job, « Base aéronautique en construction… » and « Arrêter »
    (the tutorial's step 16, the ergonomist and the relay, 23 Dec 2026, K2472); its node is kept across rewrites of the notes;
    nothing when AeroDB affirms nothing) — the Map's own line "Aeronautical base not published" went (the ergonomist, 21 Dec
    2026: a twin sentence; K2248); under the block, the Map's own consequence "The map shows the route only.", with no
    button, `offline` "Offline, without this zone's data" with "Offline data"
    (`#settings`). Said once per mount by a notification and kept in the notes; the route is drawn alone. The alternate
    never blocks the route.
- **Texts**: four languages through `ctx.t`; data labels (codes, names, levels) are not translated.
- **Contextual help**: the header's "?" opens the map's chapter (`help/<lang>.md`); the module gives the paragraph of what is
  shown through `ctx.helpAnchor(() => anchor)`: `maps-edit` (Edit mode), `maps-layers` (Layers content), `maps-weather`
  (weather cut), `maps-airspaces` (airspaces at a point), `maps-vfr` (an aerodrome's points), `maps-profile-zoom` (the profile
  zoomed), `maps-started` (a started flight), else none (the chapter's top). The anchors exist in the four languages.
- **Levels** are written by `formatLevel(ft, ctx.airline.transitionFt)` of `frame/lib/route_text.js` ("FL060" from the
  transition altitude, "3 500 ft" below): route labels, the point card, the level being dragged, the planned altitude in
  the strip. Heights (relief, MORA, obstacles) stay in feet.
- **Escape** closes one thing per press, the nearest first: the legend overlay, the modes panel, the sheet's content
  (Layers, airspaces, aerodrome; the weather cut goes back to the profile), the route point's card, the armed "+", the
  Edit mode. Taken in the capture phase on `document`; `preventDefault()` only when something was closed, so that the
  frame does not also leave the full screen; with nothing to close the key goes to the frame.
- **Full screen** (frame INTEGRATION § 9.4): nothing of the module's own; the size change reaches `onSettle` (§ 7.5).
- **Outside the fixed view**: in the dual-view pane the root takes the frame's `--f-pane-h` (420 px at least), on the
  left of a pane `--f-split-h`; on the test page (`test/index.html`, no overlay layer) the module builds the same two
  columns (`.f-overlay`) inside the map box with the same classes.

## 5. The map

- Pan and pinch, no rotation, no pitch, Mercator, north up. During a gesture, a light drawing at most every 120 ms, **of what the last full drawing actually drew** (the airways are the
  ones its zoom thresholds kept, low and high apart: the same thresholds during, after and outside a gesture, SOG-0173; noreg D141) (lines
  only: airspaces, airways, route; `light.js`), the last image copied in between; a light drawing over 8 ms leaves the rest of
  the gesture to the copy; the full drawing (labels, collisions, vectors, readings) at rest — end of the gesture or 150 ms
  without movement.
- **The light drawing shows what the full one drew** (sixth reading, 31 Oct 2026, gap 7): the aerodromes and beacons whose symbol
  the last full drawing drew (`SiaAero.drawPoints` gives them after the thinning of the symbols: the zoom rule and the thinning
  choose, never the drawing mode), each as a ring of its symbol's colour and size (an aerodrome 6 px, red for a State one, else
  blue; a beacon 4 px, blue) on the paper colour; no label. The picture keeps its look at the start and the end of a gesture.
  **Its route is the flown path** (user, 1 Nov 2026: « la SID ou STAR doit s'afficher en lieu et place de la route de base »):
  `S.route.flown`, the route with the chosen SID, STAR and approach in place of the route legs they replace (the missed
  approach left out), point to point; the plain route only when there is no path.
- **One scheduler, three states** (`draw.js`, refactor R-M3): `rest` (a full drawing per animation frame when asked:
  `schedule()`), `move` (a gesture: the requests for a full drawing wait; one animation frame at a time draws light or copies),
  `settle` (end of the gesture: back to `rest` with one full drawing, the requests made during the gesture included). One
  slot of `requestAnimationFrame` for every kind (a full request outranks a light one). A full drawing only notes its two
  geographic corners (`markFrame`, two `unproject`); its bitmap is copied once, at the first move of a gesture (`copyFrame`),
  and after each light drawing — no longer after every full drawing at rest.
- **The overlay's memory is bounded** (`canvas_scale.js`, SOG-0067): the overlay canvas, its copy for the gesture (`copyFrame`) and the
  two profile canvases (`mp-pc`, `mp-pcur`) are each the view × the screen's pixel ratio × 4 bytes. `canvasDpr(W, H)` takes the ratio
  of the screen (3 at most) and lowers it so that none passes `MAX_CANVAS_PX` = 8 million pixels (32 MB; never under 0.5): a
  1920 × 900 view at a ratio of 2 (6.9 million) is untouched, 3440 × 1440 at 3 (26 million before) is drawn at 1.3. MapLibre bounds its
  own canvas (`maxCanvasSize`, 4096 × 4096). The unmount sets the four canvases to 0 × 0 (the pixels go back at once, not at the next
  garbage collection); the hatch tiles of the airspaces (`lib/aero_symbols.js`) are made once for the page, not once a drawing. Noreg D117.
- **The drawing overflows the view — `OVER` = 0 since 6 Nov 2026** (user, 1 Nov 2026: « un mur » at the edge while panning, until
  the full drawing; then the cost rule prevailed over a comfort nobody asked for, decision 1.1 of 6 Nov: at 5 % the drawing at rest
  cost about 1 ms more, over the ±0.5 ms rule; the mechanism below stays, one constant, `OVER` = .05 brings it back): the overlay
  canvas is the view plus `OVER` of its width and height on each side (`sizeCanvas`, 1.21 times the area), placed at
  (−mx, −my) and clipped by the map box. The full and light drawings paint lines and symbols (airspaces, airways, route, aerodromes,
  beacons, obstacles, grid) over the whole canvas, so a pan of up to a twentieth of the view shows what was already drawn and the edge
  wall is gone. **Labels do not overflow**: the collision pass keeps only label requests with a place in the view (`render.js`,
  the pass's placer filtered to the view). A label slides along its line or its point while the view moves anyway, and the full
  drawing at the end of the gesture places them all again; labels drawn outside would cost their measurements and collisions,
  which are the drawing's heavy part, for an image that shows them a fraction of a second, and would take places from the labels
  in the view. What is drawn on the screen's own coordinates (procedures, choices, runways, the plan's marks, hit lists for taps
  and tooltips) stays in view coordinates; `effectiveZoom` and the thinning read the view's size, never the canvas's. Cost, A/B
  side by side (24 drawings per view, real base): see DECISIONS « The drawing overflows the view ».
- **Base map**: MapLibre loaded at the first map (`lib/map_base.js`); the mode's base style (OpenFreeMap `positron` by
  default, `liberty` in VFR and Topo; VersaTiles styles when a profile names one); `dark` at night (VersaTiles
  `eclipse`). With no network, no WebGL, an error, or no style after 10 s, the plain background: sea, land and borders
  from `lib/outlines.js` (loaded at the first plain background, `meta.lazy`), fitted to the route and static; the note
  "Base map unavailable: plain background" is in the sheet's notes.
- **The base map's place names** (symbol layers whose `source-layer` is `place`, or `place_labels` for Shortbread
  styles) are hidden while our towns are drawn (Towns layer on, one `cities*` key in range, towns loaded), shown again
  otherwise; only the layers visible in the style are touched, on a change only; the list is read again at every
  `style.load`.
- **The attribution** is MapLibre's compact control, folded on its "i" button as soon as it exists (`map_base`), with
  the SIA note ("SIA: published database, not certified") before the sources: one credit text. MapLibre's controls sit
  above the sheet (`setBottomInset`, § 7.5). It is in the **bottom left** corner of the map (`attributionPosition` of `map_base`),
  where no floating button goes; open, its text stops 128 px before the right edge, the column of the floating buttons (D401).
- **Map size**: MapLibre is created with `trackResize: false`; `mapSize()` (`resize()` only when the canvas differs from
  its box) runs in the sheet's `onSettle`, at `load` and `style.load`, on the page's return (`visibilitychange`,
  `pageshow`, `resume`) and at each draw; never while the sheet moves.
- **Camera**: before any move of the user the module frames the route (`fitMap`) and a live update frames it again when
  it leaves the view; once the user has moved or zoomed (a move that is not the module's own framing nor `mapSize`'s
  resize, `isOwnResize`), every redraw keeps the user's camera — an Edit gesture, the live view, fuel's requote, a new
  `updated_at`. Only Recentre or another flight (departure or arrival changed) frames the route again.
- **Framed return** (sixth reading, 31 Oct 2026, § 10.30): opening the Map from Fuel, or coming back after « Terminer »,
  frames the flight with its procedures (`S.fit`), as the first opening does; the framing the user gave this same flight
  during the page (`keep.cam` { sig, center, zoom }, kept at the end of each gesture of the user's, never in the choose mode)
  is given back instead, and no further: the flight's signature (`flightSig`: departure, arrival, route text without « DCT » —
  Fuel writes « LUGEN DCT NEPIX » for « LUGEN NEPIX », the same path, SOG-0874 —, the chosen procedures without their date) differs — another route, another choice of procedures — and the flight is framed again;
  Recentre and Follow forget it. **The open aerodrome card** (SOG-0874, `ad_back.js`): the card pinned when the Map is left, and
  the scroll of its content, are kept for the page (`keep.adPin`, never on the device) and opened again at the end of the next mount
  for the same flight (same `flightSig`), without moving the camera; an address that chooses the view gives nothing back. **Found again from one mount to the next (SOG-0353, tranche a; `view_state.js`)**: the Map beside Fuel and the whole Map never live together; what makes the *view*, not the gesture, is ONE document of the device, `cache/maps/state.json` (`cache/` policy: never sent to the repository), written on change (400 ms after the last one, and at unmount; never for the same value) and read at mount: `{ v: 1, flight (departure > arrival), mission, file (the provided map shown in place, '' for the flight view), cam { sig, center, zoom } (the framing the user gave, same `flightSig` rule), at }`. Another flight, another mission or more than 12 hours: thrown away whole; the address (`?view=`, `?mission=`, `?flight=`) comes first. Read as an untrusted input: bounded numbers, keys by `own`, the file must be one of those the mission declares (`restoreProvided`), never a path taken as it is, an unreadable state is no state, without a message. The mission of the flight not yet in the list at mount (first load): the provided map is taken when the list arrives (`retryMission`). The heading does not exist here (rotation is off): centre and zoom only. **The chart laid comes back with the view** (SOG-0966, the ergonomist, 18 Dec 2026; case K1967): `laid { icao, sha256, page, drawing }`, its KEY only (never a title, a calage or an image), written when a chart is laid or taken away (`S.laidChanged`, set by the Map only: Maintenance › Cartes keeps nothing), under the same limits (this flight, 12 hours); at mount the key is looked up in the index of the workstation (`chartPages`, `layAgain`): a current page, calibrated, with its frame — laid again with the calage in force today, the camera not moved (SOG-0967), on every reload; absent from the index, without an index or paired: nothing laid, without a word; the open card does not come back. No second mechanism. Tranche b (sheet content, profile, mission window, Follow) after alpha 5. **One writer of the framing**: `frameFlight(animate)` (`screen.js`), the view's own model,
  called at mount (when the map loads), after a reading of the flight, at the sheet's settle, by Recentre and by the choose mode
  (which frames its own `S.fit`); no other code moves the camera to frame (`fitMap` is its private step).
- **One opening, one image** (user, 1 Nov 2026: « le trajet total s'affiche, puis remonte, puis le zoom précédent
  s'affiche »): the framing is decided once, before the first drawing, on the map's final size. The sheet is laid out first
  (`dataHead`, `sheetFit` before the base map; a flight with two points or more has its sheet at its height from the start,
  the profile filling it when it comes, so the map's box never changes when it arrives). The base map is created with its
  camera: the kept framing of this flight (`center`, `zoom`), else the flight (`bounds`). Nothing is drawn while it loads
  (`S.tilesWait`: no plain image framed on the whole flight before it). `frameFlight` writes a camera only when it differs from
  the current one (`fitMap` compares `cameraForBounds`), so the calls at load and at the sheet's settle cost nothing when
  nothing changed. Noreg D100: back from Fuel, with a kept framing and without, every drawing has the first one's camera and
  the map's height, and no camera is set after the map's creation.
- **Data area**: in overview (view at least 90 % as wide as the route's area), the route's area; closer, the view widened
  by 15 %, read again only when the view leaves it. Airspaces and airways are read for the route's corridor only
  (`corridorNm` + 2 NM), leg by leg (one rectangle around a diagonal route would touch neighbouring zones). With "Around
  the route only" off (§ 6.7), the data area follows the view and everything in it is read and drawn; in a close view
  (300 px per degree and more) everything in the view is read whatever the layer says.
- **No flicker: the data shown stay until the new ones are read** (user, 1 Nov 2026: « elle clignote une bonne dizaine de fois,
  puis s'affiche »). A reason to read again — a part of aerodb arrived (`change`), another flight, another profile or layer, the
  airline's settings — never empties the data (`invalidate()` of `data.js` raises a generation, `S.dataGen`); the next drawing reads
  them again (`fresh()` false) and the reading replaces them at once (`S.data` carries its generation); an arrival during a reading
  makes one more reading after it. `S.data` is null only before the first reading and when the map becomes a mission map. The profile
  likewise stays while it is rebuilt (`buildProfile` keeps `S.prof` until `showProf` replaces it), so the sheet neither disappears nor
  changes height; the full drawings stay one per animation frame (the scheduler, § 6.8).
- **The alternate**: a grey dashed line from the arrival, a grey dot and its code.
- **TOC and TOD**: purple diamonds; their label goes north-east of the diamond, else south-east, north-west, south-west,
  then slides along the trace (§ 3, the collision pass, rank 5), silent without room (the diamond stays).
- **Procedures** (V3_SPECIFICATION § 10.20): the runway, SID, STAR and approach the pilot **chose in Fuel** (`route.procedures` v2,
  read through `proceduresOf`: a side whose aerodrome is not the route's is read as not chosen; the map never writes it, not even
  in Edit mode, which keeps it as it is). The records come from `aerodb.procedure(id)`, the runways from `aerodb.runways(icao)`
  (`loadProcedures`, once per change of the choice, without waiting: the route is drawn first and redrawn when they arrive); without
  `aerodb`, without a choice or without a record the path is the route and nothing changes. **A record read in part (`partial`) has one
  of two uses, said by `procedureUse(rec)` of `frame/lib/flight_path.js` alone** (SOG-0822, the ergonomist, 4 Dec 2026; the Map and Fuel read
  it; frame/INTEGRATION). *Traced* (`partial.read` carries `point-track`, set by AeroDB's builder, and two points at least outside the
  missed approach and not `off_track` are positioned): traced and counted like a whole record, and **a solid line traces only what was read**
  (two points read joined by a leg read, after AeroDB's `gap`): the leg between the runway and its first point (departure) or last point
  (arrival), up to the aerodrome when no runway is chosen, also when the record carries the threshold but its path is not read (`final-path`,
  `path` unread), a junction with another record without a shared point, and the threshold after an approach transition whose final is out
  of the path, carry `gap` and are dashed; their length is the straight line, as for any gap. A point `off_track` is neither drawn nor
  measured (a French ILS « See chart »: one point read, the FAF and the threshold added by AeroDB with `gap`: all dashed, D370). The leg
  around a point of a traced record that has neither a position nor a course is dashed too (Frame's review, A425). It never enters a flight plan
  file. **A track with holes is said** (the ergonomist, 14 December 2026; case D424): under the chosen SID, STAR or approach of the chooser, « tracé incomplet : n points non placés » (`TX.procUnplaced`, `[data-proc-unplaced]`) counts the named points without a position, missed approach apart, of the record (the approach: with its chosen transition); a record dropped from the path and a course leg without a fix count for nothing. **The rule of a leg, junctions included** (the ergonomist, 4 Dec 2026; written down, the code already applied it: `chainOf`
  `loose` in `frame/lib/flight_path.js`, `procGap` in `procs.js`): SOLID — a published leg that was read (two points read joined by a leg
  read), or a direct of the pilot's plan (the route, and the last leg to the aerodrome when no approach nor transition is chosen:
  unchanged). DASHED — published but not read or not in the path (a record read in part, a point with neither a position nor a course, an
  approach transition without its final); counted as the straight line. NOTHING — not published: two whole records, both in the path,
  without a shared point (SOG-0569, the validated mock-up of 23 Nov 2026, case D313); counted as the straight line and said by « Aucune
  liaison publiée entre … » (`TX.procNoLink`). Two priorities: when one of the two records is read in part, nobody can say nothing is
  published — dashed, never nothing; when one of them is dropped from the path, neither a line nor the sentence (D371, F402). Why nothing
  stays: it is the normal case, radar vectors between the end of the STAR and the approach; a dashed line would say, wrongly, that a track
  is to be read on the chart. *Dropped* (SOG-0374: one point per UK SID, the exit point; any record without `point-track`): no leg, the map draws no path it does
  not have, the path stays the route's, whatever the runway chosen. **One path**: `expandedPath(flight,
  procs)` gives the points "route + procedures" in flight order (kept in the state as `S.route.path`), `flownPath(path)` the points
  flown with their cumulative NM (`S.route.flown`: the only measure of distances, for the profile, the cursor, the
  times and the header's distance). Drawn over the route **in the route's colour and thickness** (`procs.js` `flightCol`; SOG-0569, the validated mock-up of 23 Nov 2026, `maquette/procedures.html`): the flight's SID, STAR and approach look like the route, the name written on the trace says what each is; the three tokens `--sog-map-sid / -star / -app` and `colOf` stay for the alternates (`alts.js`) only. **The missed approach comes with the zoom**, with the fixes' names (the `procCons` threshold of the tuning page): far, it is not drawn; close, grey, dotted, its name « approche interrompue » written on it (no button, no gesture). **No segment joins the end of an arrival (A) and the start of an approach that is not attached** (no common point: `procGap(path)`; flight_path.js melts them when there is one): a break, and the notes say « Aucune liaison publiée entre {A} (fin de {arrivée}) et {B} (début de l'approche). » (`TX.procNoLink`, the sentence of Fuel, word for word). **A record whose point order is unknown** (`rec.unordered`, to be given by AeroDB) is not traced: its points alone, hollow rings with their code. The eight comparison hues are the named tokens `--sog-proc-1…8` (`procHues` of the palette: blue, orange, green, teal, gold, brown, olive, red last), day and night.
  - the SID from the **threshold** of the chosen runway, the STAR and the approach to the threshold; the leg between the aerodrome
    and its threshold is not drawn; **`phase` `trans` (transition) and the missed approach are dashed**;
  - a **leg without a fix** (VA, CA, VM, FM: `lat` and `lon` null) is a 2 NM stroke along its course (`crs`, taken as the true
    course: the error over 2 NM is a few tenths of a NM), then a dashed line to the next point; never an invented point;
  - an **RF leg** with `arc { centre, radius }` is an arc (centre and end points projected, left or right by `turn`, else the shorter
    one); without `arc`, a segment;
  - **join with the route**: when the SID's last point (or its transition's) is a route point, the leg aerodrome → that point is
    the SID's alone (the route does not draw it again: the route is drawn only between its consecutive points of the path); when
    it is not, the SID ends at its last point and a **dashed direct** goes to the first route point; the arrival is symmetric (a
    dashed direct from the last route point to the STAR's first, or the STAR's own leg when the route point is one of its fixes);
  - **labels** (sixth reading, gap 5): the procedure's name as the choose pane and Fuel write it — `displayName` / `labelOf` of
    `frame/lib/procedures.js`: « AMOLO 7A », « AMB 9E », a final by its short label « ILS 06 », a transition by its transition —
    never the base's raw name (« ILS CAT I or CAT II or CAT III RWY 06 ») nor a kind before it (its hue says the family; the
    aerodrome's card, a list, keeps « SID AMOLO 7A »); a procedure label of the collision pass (rank 4) that slides along its
    trace — the middle of its longest leg, then along it and along the other legs, the longest first — and, since SOG-0569, is NOT
    written when no place is free (the fixes and constraints are asked first, the name stays in the list); on the TRACE the name is written alone (SOG-0569), followed, in grey, by its state when it has one (`stateOf`): « à vérifier » only (a doubtful approach, SID or STAR, chosen by hand in Fuel and dotted like the missed approach: `layout`, one rule for
    the three kinds, SOG-0232, SOG-0816, D171, D369); « périmé » is NOT written on the trace (SOG-1032, the user, 9 Dec: « Sur la carte, non. Elle reste utile même d'il y a 3 ans »): the aerodrome's card, the choose pane and the header keep it (`procLabel`, the word of Données, never « ⌛ »); the source — "X-Plane, local" (status `xplane`), "Little Navmap, local" (`lnm`) — is said by the aerodrome's card, the tip of a point and the choose list (`procLabel(…, withSource)`). The two ends of a missing link (`procGap`) are named at every zoom (the constraints keep their threshold), and no distance mark stands on the void between them (`noMarks`, `MapsRender.marks`); the texts are in `texts.js`;
  - **names, fixes and constraints by zoom thresholds** of the tuning page (§ 14; user, 29 Oct: "ils disparaissent trop tôt en zoom arrière"): `procNames` (the procedures' names, [0, 24] to start: every scale) and `procCons` (their fixes and constraints, [6.25, 24]: from the regional view, about 110 px per degree); the names have a fallback anchor (the middle of the longest leg of the procedure's fixes, its threshold included when it has fewer than two) and all procedure labels are painted last, over the airway boxes (`MapsRender.draw` `top`);
  - **the runways as threshold vectors** (never on the runway — the user, 14 Dec 2026, « retour du bug de la flèche sur le seuil de piste », then « vue ifr : flèche au delà de la piste. vue vfr, fleches indiquant la main du TDP, et/ou tracé. pas la peine de rajouter une flèche si on a un sens de tdp »: the vector sits BEYOND the runway, on the extended axis, approach side, behind the place of the number, pointing to the threshold (`vecFrom`, case D429); a vector never covers a beacon symbol (the ergonomist, 21 Dec 2026, LFBO: the vector of 14R over the mark of the ILS 32L; case K2238): the symbol stands at its real place, the vector slides outward along its axis on the ONE ladder of the Map (`SiaAero.axisSteps`, the one of the ILS box: 8 px steps, 120 px at most) until it covers none (`paint_aids.js` `slideVectors`, `w.slide` read by `vecFrom`: painting, reservation and legend see the same vector; the symbols are those `drawPoints` drew in the same layer, `SiaAero.beaconSymbols`); none free, it stays where it is — the vector of the flight's runway is never silent; any runway's vector, not the hand arrows, not in the VFR view; in the VFR view a runway whose circuit hand is known (`handArrows`, `vfrHandRunways`) has no vector, its number only, and a runway without a known hand keeps its vector beyond the runway (case D430); wherever a runway number, a threshold vector or a hand arrow is drawn, the runway band is drawn too, on the two known thresholds when the pair is plausible — 150 m to 6 km apart, the axis within 45° of the number, magnetic number against true axis (the user, EHAM, 31 Dec 2026: « des pistes sans seuil de fin, ou à l’envers »; otherwise the number alone, cases K3556, K3548) (`ground.js` `paintRunwayBands`, `stripsOf`, the ground's band, behind what is already drawn: the route stays above it; SOG-0957, the ergonomist, 18 Dec 2026: no number nor arrow beside nothing), never twice: an aerodrome whose band the ground layer paints (zoom 13 and a ground file) is left to it (case K1927); V3 § 10.30, replacing the full-length arrow of § 10.24, "pas convaincante", hidden by its
    label; `procs.js` `runwayArrows`, `arrowOf`, `drawRunways`): every runway of the departure and arrival aerodromes (read with
    the flight even without a chosen procedure) is a **24 px screen vector** (never geographic) from its threshold along its
    **true** bearing — `runwayAxis` of `frame/lib/wind.js`, the one rule shared with Fuel: the record's `true`, else threshold to
    opposite threshold, else `qfu` + the aerodrome's `magVar`, else the number × 10 + `magVar` —, a small head at its end, the
    designator at its tail, behind the threshold (never on the vector); the runway of
    `route.procedures` bold in the **route's ink** (`flightCol`), departure as arrival, like the flight's procedures (the ergonomist, 20 Dec 2026; was the hue of its
  procedure, `colOf`, the SID green against the helicopters' green; case K2117), the others thin and muted. Only from the airline's
    `runwayZoom` (`airline/map_profiles.json`, integer 8 to 16, 11 by default; read once with the profiles, `readSettings`, which
    holds the only default; redrawn on the watch of that file), compared with the real zoom of the view (`MapsRender.zoomOf`);
    below it nothing is drawn. The tuning page's `procRwy` threshold is gone. From the same zoom, every aerodrome drawn (`S.adHits`
    of the last drawing) has its runways read on demand and drawn thin with their numbers. **One store** (refactor R-M4):
    `S.runways`, a Map ICAO → records of `aerodb.runways` (`undefined` while asked, `[]` when none), filled by **one path**,
    `wantRunways(icaos)` (one batch per call, the map redrawn when it arrives): the departure and arrival with the flight
    (`loadProcs`), the aerodromes drawn from `runwayZoom` (`wantDrawnRunways`); the aerodrome's `magVar` comes from its record
    (the drawn aerodromes, else the data read); `arrowOf(toC, rw, list, magVar, col)` has no side (`runwayArrows` tags the
    departure's and arrival's own);
    the vectors and numbers are painted by the screen's `runways(ctx, pl)` callback right after the aerodromes, in the one
    collision pass with the aerodromes' priority (a number without room is not written, its vector stays); the aerodromes'
    labels read code and name (`adName`: `adTitle` of `frame/lib/adnames.js`, "LFPO Paris-Orly", the name rule of § 10.27 shared with Fuel). In the choose mode every runway of the aerodrome is a vector, the one in force
    bold; while the Map is dimmed the airway boxes go under the dim veil (`render.js`: `airwayOver` before `dim`), so the
    mode's traces, vectors and labels are above every label of the base;
  - **constraints**, as on the AIP charts, written after the fix's name: altitude **underlined** = at or above
    (`min`), **overlined** = at or below (`max`), both = exactly (`at`), "5000–7000" for `between` (the lower underlined, the higher
    overlined), "≤ 220 kt" for the speed; altitudes as `formatLevel` writes them (FL from the transition altitude, else the feet).
    They are reserved in the placer **after** the route's labels (a label without room is not written); fixes are dotted
    from the same zoom;
  - **not chosen = not drawn**: the Layers content has no box for the procedures.
  The aerodrome's card (§ 16) shows the choice with a "Change" button to `#fuel?focus=arr` (`dep` for the departure).
- **The common cursor** on the map: a blue ring (`--sog-accent`); a tap within 32 px of the route sets it to the nearest
  profile sample (§ 8.4).

### 5.1 Choosing on the map (`choose.js`; V3_SPECIFICATION § 10.23, § 10.30)

Fuel's "Sur la carte" button opens `#maps?choose=dep|arr&icao=LFXX`. The Map reads the request at mount with `ctx.consume('choose',
'icao')` (the address becomes `#maps`) and, with a flight and an aerodrome, shows the **choose mode** (`S.choose`): nothing else
of the Map is offered (the buttons but "Recentre" are hidden, the sheet's content is the list), a mission map or the tuning page never
enters it.

- **It starts on the map** (sixth reading, 31 Oct 2026, gap 6): at entry, before any touch, the aerodrome is framed at the centre
  (the model's frame made symmetric around it: an arrival's procedures come from one side, the aerodrome does not stay at the edge)
  and the candidates of the first family not chosen are drawn — the runways with their numbers, then, while only runways are
  touched, the compatible procedures of the next family (SID at departure, STAR at arrival), faded and without cartouches, as
  « N others ». The sheet is half the view at most (§ 7.1); nothing is written before « Done ».
- **One touch chooses, the runway first** (SOG-0654, 27 Nov 2026; contract: `maquette/choisir_v3.html`; the pure rules: `choose_rules.js`): every candidate procedure
  of the side (SID, or STAR and approach; those that the chosen runway serves, `groups[f].ok` of the model) is drawn **from the opening** with its **number** (its identity,
  `numbering()`: the order of the families then of their lists, kept in `S.choose.slot`, never renumbered) in a disc on the part of its trace that is alone (`DISC_AT`) and on
  its row (`.mp-ch-n`), its hue (`--sog-proc-1…8` in order; the ninth takes the hue of the first), drawn 3.5 px with a halo, its name beside the disc when there is room (`place`,
  never forced). **No cap of eight, no counter, no « Choisir »**. A touch on a row, a disc or a trace (`chooseAt`: the NEAREST trace inside the common target of the pointer,
  `frame/lib/hit_target.js`) **chooses** (`choosePick`): the chosen procedure takes the colour and the thickness of the route (`ROUTE_W`), its row is a state (`data-state="chosen"`,
  « choisie pour le vol », its number kept); another of the family replaces it; a touch on the chosen one changes nothing: it goes only through **« Aucune »** (the explicit « no
  procedure », distinct from « not chosen yet »: offered under each title until it is the choice), after which the candidates of the family stay drawn, faded (`data-faded`).
  **The runways**: the first row is **« Toutes »** (`TX.chAll`, chosen while no runway is; it takes the runway filter off); a chosen runway leaves drawn, on the map and in the list,
  only the procedures that serve it (the numbers stay those of the opening). **Changing the runway keeps the choices that serve the new one and removes the others**
  (`dropsFor` then `withoutChoice`: `sel[family] = undefined`, neither chosen nor « Aucune »), one floating line per removal (`TX.chDropped`: « {p} ne dessert pas la piste {r} : choix
  retiré. »); a removed choice is written back to Fuel as « Aucune » (`forReturn`: « none », or the flight's former procedure would stay). **The inverse way**: choosing a procedure that
  serves only ONE runway, with no runway chosen, chooses that runway (`panePick`), and the runway row says « Piste 27 · celle de BRAVO 3A » (`S.choose.rwyBy`, `TX.chRwyBy`); a
  procedure that serves several leaves the runway to be chosen; when that procedure is replaced the runway **stays** and its row only loses « celle de … ». The ink of the number
  in a disc is `inkOn(hue)` (the first of white, #101820, black that holds 4.5 : 1).
  **The missing link** (SOG-0569, decision 4): under the status line of the chosen approach, when the chosen arrival does not lead to it (`gapHtml`, the rule of `procGap`: same point within 3 NM by name, 0.3 NM otherwise; the approach starts with its chosen transition, when there is one in the path: K3723), the list says `TX.procNoLink`, word for word the sentence of the note under the profile (Fuel's own sentence stays Features'); never when one of the two records is out of the path (`procedureUses`: dropped; the ergonomist, 4 Dec 2026, D371) — the note under the profile follows the path and says nothing then either. **The reserved place of an aerodrome** is that of its whole drawn symbol plus 2 px (`aero_symbols.js`: ×1.95 for an open aerodrome's ticks, ×1.7 for a long runway's rectangle, ×1.2 otherwise): a procedure name no longer sticks to it. The chosen trace is not touchable on the map (a candidate under it stays reachable). Group titles: « Départs », « Arrivées »,
  « Approches » (`TX.chGrp`).

The **second entry** is the aerodrome card of the departure or the arrival (ergonomics, 29 Oct 2026: the user did not find the
entry on a phone): next to "Changer" (→ `#fuel?focus=<side>`), "Choisir sur la carte" (`[data-choose]`, full width under 768 px)
runs `chooseOpen(side, icao)`, the same code path as the address without a reload: the card is released, the mode loads, the
view fits the procedures (`frameFlight`). Closing the pane from there with nothing chosen gives back the flight and its frame (`chooseClose`, its branch without a key:
`applyFlight`, then `frameFlight`).

**No silent absence on that card** (maps.20, alpha 7; the ergonomist, 18 Dec 2026: « une absence muette est refusée », said on the card, no new block; case K2000). The
row of a side (`procs.js sideText`) reads the aerodrome's coverage (`coverage.js covOf`): a side with a runway (or a procedure) chosen but no SID — or no STAR, no approach —
while the aerodrome HOLDS some of that kind (green, or read in part, with a count above 0) adds « aucune SID choisie » (`TX.adProcNoPick`: SID, STAR, APP, or « aucune STAR ni
approche choisie »); an aerodrome with none of that kind adds nothing (nothing to choose), and nothing chosen at all keeps « pas encore choisi ». A chosen procedure
with no record reads « (procédures de {icao} non lues) » (`TX.adProcUnread`) when the aerodrome is readable on demand (orange, reason sia or ead: « Lire les procédures de
{icao} » is on the same card, SOG-0948; the words « non lues » are a link in the sentence, `[data-ad-goread]`, that brings that gesture into view and gives it the focus —
not a second button), « (introuvable dans les données) » (`TX.adProcLost`) otherwise. The row keeps the order of the flight (the ergonomist, 18 Dec: « la STAR avant
l'approche »): a kind not chosen is said at its place (« piste 31 · aucune STAR choisie · APP I31 … »), and each « · » is held to what precedes it (a no-break space
before it: never at the head of a line). The missing link between STAR and approach is not drawn (no one
publishes it), and the SIDs and STARs of an aerodrome are drawn only in the mode of choice (20.i, 20.j: out of the alpha 7).

The **consultation** (`consult.js`; the user, 15 Dec 2026: « on ne peut pas lire les procédures d'approche, ni le sol, si ce n'est pas un AD de la route, ou un AD
de dégagement ? corriger. »; the ergonomist, 15 Dec: way (A); case K1790). An aerodrome where nothing can be written into the flight — the alternate (`role` 'altn')
or any aerodrome other than the departure and the arrival ('off') — has ONE card row (`procs.js seeHtml`, `[data-proc=altn|off]`): « Voir sur la carte » alone before any consultation (no empty row: the ergonomist, 15 Dec),
then « Dégagement » or « Consultation » and the procedure shown before it, « Voir sur la carte » (`[data-consult=<role>]`), never « Changer » nor « Choisir sur la carte » (the departure and the arrival keep
theirs, unchanged). The button opens THIS pane with the parameter `consult` (`chooseOpen('arr', icao, role)`; no copy: the same list, model and painter): nothing of the
flight enters it (`input.cur` = {}, `input.route` empty), the shown procedure keeps the hue of its number (never the route's), its row says « affichée », the title is
`TX.chSideSee`; ONE procedure at a time (showing one of a family withdraws the others, `withoutChoice`). « Terminer » (its word unchanged), ✕ or Escape return nothing
to Fuel and write nothing (`consultEnd`): the shown procedure becomes `S.consult` = { icao, role, name, n, lines } (its trace, the approach's transition dashed), the card
comes back (without a new framing), and the Map draws it over the flight's procedures with the pane's stroke (`strokeTrace`: halo 6, 3.5 px, the hue of its number) under
a banner shaped like the overlaid chart's (`.mp-cs-chip`, under it when both are there): « Consultation : {ad} · {p} — {role} » (`TX.csBanner`, role `TX.csOff` « hors de
votre vol » or `TX.csAltn` « dégagement »), with ✕ (`[data-cs-off]`). It lives in `S.consult` alone: never in the flight, `S.procs` or any computation (fuel, profile,
times), returned to nobody. One at a time across aerodromes: a new consultation replaces it; ✕, closing or unpinning the card (`releaseAd`) or pinning another aerodrome
removes it. An aerodrome without procedures says the existing cause (`TX.chNoData`) and gets its card back. **Ground**: the alternate's row has « Sol » as the departure's;
another aerodrome's only when AeroDB gives its ground (`ground.js groundHas`: its file read once, the card said again when it comes); `groundIcaos` then carries the pinned
aerodrome (and the one of the open ground panel), so the layer draws it from zoom 13.

**"Source"** (V3 § 10.25): each chosen procedure of the side (SID; STAR and APP) whose record carries an `https://` `source.url`
(aerodb, the SIA's eAIP page) gets a link "Source" in its row (`a.mp-ad-src`, new tab, `rel="noopener noreferrer"`; "Source STAR"
/ "Source APP" when both have one); any other address is never a link. A record without a public page (EAD, OCR, manual) has
none, its document's name (`source.file`, else `ref`, `name`) in the row's `title`.

**What the published chart of the chosen approach prints** (SOG-0821, the ergonomist): on the arrival line, after the approach's
label, ONE segment « · à lire sur la carte publiée : condition radar, conditions d’exploitation » — the head once, then the facts that
are true (`chart_data.radar_condition_printed`, `chart_data.operating_conditions_printed`, AeroDB SOG-0818; read in full or in part);
one fact, the head and it; none, nothing. « La carte publiée »: in this module « la carte » is the screen. The words and the test are
written once, `frame/lib/chart_notes.js` (`chartNote`), read by Fuel's source line of the same approach too. Noreg D367, D368.

- **What is read**: `aerodb.procedures(icao)` (the published records; never a doubt record: `PR.isDoubt`, status `doubt`, no
  name or `NONAME`, the rule of Fuel's lists), `aerodb.runways(icao)`, `aerodb.aerodromes({ icao })` (the axis, when nothing else
  names a runway), the flight's `route.procedures` through `proceduresOf`, and the aerodrome's METAR already known to the suite
  (`ctx.weather.metar([icao], { cacheOnly: true })`: nothing is asked to the network). Every rule is `frame/lib/procedures.js`
  (`runwayChoices`, `appChoices`, `transitionsOf`, `orderProcedures`, `conflictsOf`, `servesRwy`, `nameOf`, `runwayOf`,
  `firstServing`) and the wind `frame/lib/wind.js` (`components`): the mode only displays.
- **One pane, the whole side at once** (§ 10.30, replacing one family per trip): the groups of the side in its order —
  departure `rwy`, `sid`; arrival `rwy`, `star`, `app`, then `appTrans` folded under the approach when the approach in force has
  transitions. Each group: **"Aucune" first**, the rows in `orderProcedures` order on the choice in force (compatible first, then
  ⚠), **seven rows at most** ("Aucune" and six), the rest folded under "N more…" which unfolds it in place (a row highlighted from
  the map unfolds its group); the sheet is the only surface that scrolls, no list scrolls by itself (never two scrollbars); then
  "Terminer" (full width).
- **The selection adds up**: a tap on a row, a label or a trace (the nearest within 14 px) sets that family's choice in `S.choose.sel`
  (absent = untouched, `null` = "Aucune", else the id; the runway without "RW"); the choice in force is the flight's with the pane's
  over it. Nothing is written and the address does not change until the pane is closed. A procedure that serves one runway
  (`runwayOf`) sets it when none is in force; another approach puts its transition back to "Aucune" when the old one does not
  follow it.
- **Second reading** (§ 10.30, 30 Oct, the user after af261d3e3: "en trois clics … qu'on ne voie que les compatibles … condenser"):
  the three lists are always visible, any order; each group shows only the rows compatible with the choice in force
  (`PR.compatible(list, { rwy, sid, star, app }, byId)`, the chosen row always), six at most, the rest folded under one thin
  line "N more · All" (`.mp-ch-fold`, toggles; unfolded rows that do not fit carry ⚠, "does not fit the choice" when no
  runway conflict says why). SID / STAR records differing only by their runway suffix are one row (`PR.familiesOf`, id
  `fam:<name>`, its runways as `.mp-ch-tag`): a tap with a runway in force resolves the record (`PR.firstServing`), without
  one it sets `S.choose.pend[fam]` (the runway list narrows to the family's runways; a runway tap resolves it; no key is
  returned for an unresolved family). The chosen approach's transitions are sub-rows under it ("No transition" first; key
  `apptrans`). Rows are 36 px, no gap; the group headers thin labels. The selection reads at the top of the pane, one line per
  family (`PR.summaryOf`, the text Fuel shows), each with ✕ setting that family to "Aucune".
- **Third reading** (§ 10.30, 30 Oct): the highlighted procedure (hovered, touched or chosen) is drawn last, over every trace and
  label of the mode, with its own label and its full name (placed first); the other traces, from below, outdated (« périmé »), ⚠, compatible,
  chosen. One small faded label per family and point, under the family's name ("NIMER 9", `familyOf`: stem, space, digit), the
  families meeting at a point stacked one line each; a label without room is left out (its trace stays). Hovering any row of
  any family highlights its trace and label (drawn even outside the family touched last), leaving it gives the previous state
  back; a tap chooses and leaves the row highlighted; hovering a trace highlights its row (unfolded and scrolled into view).
  Runway rows: the wind **in words** (`windWords`: « face 12 kt · travers 6 kt », « arrière 12 kt » underlined; the arrows of `wind.label` stay in the tooltip, SOG-0306), the best-oriented runway first
  (`bestFirst`: the most head wind, then the least cross wind, a tail wind last; the model's order without a wind), coloured by
  `wind.severity` (ok, warn, alert: the design's green, orange, red) — the cross wind against the limit of the SHEET of the flight's aircraft when it has one
  (`maxCrosswindKt` through `wind.sheetCrossLimit`, the input `crossLimit` of `pane_model.js`, the rule of Fuel; 29 Dec 2026, case K3392), else the default —, the reason in the row's title. The summary at the top is
  the pane's table of contents: three lines always ("—" when not chosen), a tap on a family's label scrolls to its group and
  unfolds it, ✕ (chosen families only) clears.
- **Approaches** (§ 10.30 fourth reading): the rows are the finals (`appChoices(apps).list`) by `labelOf(app, list)` ("ILS 06",
  unique within the list), the published name in the row's title; the sub-rows of the chosen final are `transitionsOf(id)`,
  the SIA's initial segments ("INA … RWY 06", shared by every final of the runway) among them, by `transitionLabelOf` ("via
  ODILO 1A" when the name starts with the IAF, else "via ABC1 · ABC 1A"), in the final's hue; a chosen transition sharing no point with its final is joined to the final's first
  point by a dashed line (`join`).
- **Towards your route** (§ 10.31): a second axis beside the runway for SIDs and STARs — among the rows that fit the choice, those
  whose exit (SID, `exitOf`) or entry (STAR, `entryOf`) is on the typed route (`compatible({ …, route })`, the ids of
  `route.points`) come first under a thin label "Towards your route" ×4 (only when other rows follow), the others after, marked
  "exit LACOU" / "entry OKRIX" ×4; what does not fit stays folded under "N more · All".
- **Runway and procedure correct each other** (one line under the procedure's group, one tap, never silently): the procedure just
  chosen serves one other runway → "OPAL2E sert la 25 — Passer en 25"; otherwise (the runway changed, or the procedure serves
  several) → "OKRIX5A ne sert pas la 07 — Choisir OKRIX5B", the first of the group that serves it (`firstServing`); the row keeps ⚠.
- **Wind on every runway row**: `components(true bearing, METAR wdir, wspd)` → « face 12 kt · travers 6 kt » / « arrière 12 kt » (orange above
  5 kt of tail; the tooltip keeps the arrows of `label` of `frame/lib/wind.js`, the text Fuel prints); the true bearing is `runwayAxis` of `frame/lib/wind.js`; no METAR, a variable wind
  or no bearing → no wind, nothing invented. The crosswind limit of the aircraft sheet is not read yet.
- **Closing** ("Terminer", ✕, Escape: `chooseClose`, the one exit) returns once: `location.replace('#fuel?focus=<side>&rwy=25&star=ID&app=ID&
  apptrans=none')` — one key per family touched (`rwy`, `sid`, `star`, `app`, `apptrans`; `none` for "Aucune"), a key absent =
  that family untouched; nothing touched → `#fuel?focus=<side>`. Fuel consumes the keys together (`ctx.consume`), writes once and
  says what changed; the Map never writes. Giving up without handing anything back is the frame's "← Fuel".
- **View**: `S.fit` (`viewOf`) is the box of the side's runways and procedures and the aerodrome (3 NM margin); the base map's box
  takes the class `mp-choosing` (opacity), and `MapsRender.draw({ dim })` fades every Map layer, the route's and the airspaces'
  included, by `DIM` (.6) before the screen paints its own (the `dim` layer, between `route` and `screenTraces`); the flight's own
  procedures, runway arrows, VFR points, winds, TOC / TOD and position are not drawn.
- **Map, the selection in force**: every runway (`arrowOf`, `drawRunways`; the one in force bold); the **family touched last**
  (`S.choose.focus`; at opening the first the flight lacks) drawn whole, its other procedures dimmed as soon as one is chosen; the
  procedure chosen in each other family in its hue; the chosen approach transition dashed; the transitions of the highlighted
  procedure dashed. **One label per exit point (SID) or entry point (STAR, approach)** stacking the names that meet there,
  reserved in the placer and kept inside the map.
- **Hues**: one per procedure, `MapsRender.palette(dark).procHues` (eight, cycled by the procedure's rank in its group), the same on
  the row, the label and the trace. « périmé » (grey, the WORD: SOG-0602, « ⌛ » reads « calculation in progress ») = read under an earlier cycle; ⚠ (orange) = `conflictsOf`, the reason in
  the row's `title`.
- Texts `TX.ch*` (×4); help anchor `maps-choose`; cases D60, D62.
- **Target form (refactor R-M1, § 10.33; no change of behaviour).** The pane's whole meaning is one pure function of the frame,
  `paneModel(input, state)` in `frame/lib/pane_model.js` (no DOM, no translation, no Map state), with its bench
  `frame/lib/test/pane_model.html`:
  - `input` — read once when the mode opens, never changed: `{ side, icao, records, runways, ad, at, cur, route, wind }`:
    the aerodrome's procedure records (doubtful ones already out), its runway records, its aerodrome record (`magVar`, axis),
    its position, the flight's choice for the side (`route.procedures` v2 through `proceduresOf`), the flight's route points
    (`[{ id, lat, lon }]`, the other aerodrome's position included) and the METAR wind `{ dir, kt }` or null;
  - `state` — the only state of the pane, `{ sel, pend, open, hl }`: `sel` the families touched in the pane (absent = the
    flight's, `null` = "None", else the id; the runway without "RW"), `pend` the SID / STAR family put before its runway
    (`{ sid?: name, star?: name }`), `open` `{ focus, more: { [family]: true } }` (the family in front and the groups unfolded),
    `hl` the highlighted row id or null;
  - result `{ choice, groups, subs, summary, focus, frame }`: `choice` the choice in force (`cur` overlaid by `sel`); `groups`
    per family of the side (`rwy`, `sid` | `star`, `app`) `{ rows, shown, folded, head, fix }` — `rows` every row
    `{ id, fam, rec, members?, family?, hi, label: { kind, … }, tags, chosen, why: [codes], off: code | null,
    dir: { deg, off } | null, wind: { k, sev } | null, old, pts, anchor }`, `shown` the ids shown (compatible first, then on
    the route or towards the other aerodrome, six at most unless `more`), `folded` how many are folded, `head` the sub-heading
    code (`toRoute` / `{ toward: icao }` / null), `fix` the correction line as data (`{ kind: 'serves' | 'notServes', p, r,
    fam, val }`); `subs` the transitions under the chosen approach (compatible with the chosen STAR); `summary` the three
    lines as data (`PR.summaryOf`, the pending family with its runways); `frame` the points to frame (aerodrome, runways,
    compatible points within 40 NM, chosen procedures whole). Every text is a code: `choose.js` writes it with `TX.ch*`.
  - `choose.js` keeps only `S.choose = { side, icao, fromCard, input, state, model }`: `input` loaded once (`chooseLoad`),
    `state` changed by the gestures (`choosePick`, the fold, the highlight, ✕ of the summary), `model` = `paneModel(input,
    state)` recomputed only when `sel`, `pend` or `open` change (the highlight does not recompute it); it renders the pane's
    HTML and the map's layout (`chooseLayout`, its hit boxes per drawing) from `model`, nothing else.
  - **One exit**, `chooseClose()` (Done, ✕, Escape): the keys of `sel` (`#fuel?focus=<side>&rwy=…&star=…&app=…&apptrans=…`,
    `none` for "None") through `location.replace`; nothing touched: back to Fuel on that side, or, opened from the aerodrome
    card, back to the flight's map without a reload (its branch without a key; `chooseExit` and `chooseFinish` are gone).

### 5.2 The ground layer (`ground.js`; V3_SPECIFICATION § 10.40, SOG-0046)

- **Data**: `ctx.aerodb.ground(icao)` (AeroDB's job `ground/fetch`, one small published file per aerodrome, OpenStreetMap, ODbL) gives
  `{ icao, cycle, source, attribution, items: [{ id, kind: 'twy' | 'park' | 'hold', name, line: [[lon, lat]…] | point: [lon, lat] }] }`.
  Without the function: no layer, no button, no state. The file is untrusted input (§ 10.36): `sanitize()` keeps finite bounded
  coordinates, names cut to 24 characters and stripped of control characters and `<`, `>`, at most 4 000 items and 600 points a line.
- **When**: only for the flight's departure and arrival (`groundIcaos()`, four letters) and from zoom 13 (the Map's own MapLibre zoom,
  `zoomOf`, the scale of `COVER_ZOOM` and `runwayZoom`; a tolerance of .02 absorbs the view's rounding): the taxiway **lines** from 13 (one level earlier than the first 14: SOG-0195),
  their **names** from 13 too (SOG-0297: the name comes with the line; rank `ground` in `RANK`, after `procedure`, three places along the line, collision pass; a sign is allowed on a line of 26 px
  or one and a sixth of its length) as a **black sign with yellow letters** (the real airfield colour code, SOG-0297: a position is yellow on black), the **holds** from 15 as red signs with white bold letters
  showing the **mark only** (« W28＠02/20 » reads « W28 », the runway stays in the panel's row; two holds of the same mark within 140 px share one sign; 12 px, 16 px high, contrast 5.9), the aprons' names black on white,
  the runway numbers white on black (`drawRunways`); every sign kept in `S.ground.signs` with its colours (D198, D204) and drawn on the RAW 2D context (`rawCtx`: the Map's themed context turns pure black into the design's ink and
  darkens a colour too close to the paper, which would undo the code), the **stands** (points and
  names) from 16; the aprons are never filled (3 to 5 ms for nothing). During a gesture the light drawing keeps the
  lines only (`groundLight`, D68). The element highlighted from the list is drawn last, thicker, in the accent hue; the attribution
  « © OpenStreetMap contributors, ODbL » is shown while the layer is drawn. Cost (LFPO, desktop, measured 6 Nov before the code: about 2.3 ms the
  lines, about 1 ms the names, under 0.5 ms the stands; the pre-study's zooms were in 256-tile numbering, one more than MapLibre's, so these
  figures are the conservative ones): noreg D114 asserts a median under 16 ms.
- **The panel** (`openData('ground', 'ground:<ICAO>')`, copied from `choose`): a button « Ground » on the aerodrome card of the departure and
  the arrival (only when `ground()` exists), and, from zoom 11 when the view shows one of them, a « search » button in the map's column (`data-mp=ground`, `groundBtnSync`: it carries the
  aerodrome in `data-ground`, the nearest to the centre, and the cards' click opens the panel; D199, SOG-0297); a filter field (sub-string, no case, no accent), chips Taxiways / Stands / Holds, one row per
  kind and name (OpenStreetMap cuts a taxiway into several ways: the row stands for all of them and highlights them together; the aerodrome's runways first
  — read from its sheets, `S.runways`, whatever the zoom —, then by kind and name, 40 rows at most then « n more: narrow the filter »), the mark « not drawn »
  on the rows whose name found no place, « Done ». Hover or focus of a row calls `setGroundHl(id)` (the map redraws with it highlighted);
  a touch on a row highlights it and frames it (`fitBounds` of the line, `easeTo` zoom 17 of the point); from the map, a touch within 6 px
  of a line or a point (`groundAt` / `groundTap`, the hit list `S.ground.hits`) highlights the element and opens its row. A runway row
  highlights its threshold vector computed from its sheet (`runwayVector`, not the vectors drawn: it does not depend on `runwayZoom`) and « see »
  frames its threshold at zoom 16 or more. On a touch screen the rows are 44 px high; a highlighted taxiway is drawn under its names.
- **The order** (SOG-0857, then SOG-0388: the user, 16 Nov, « z-order des cartouches rwy sous les twy »; the ergonomist: the surfaces,
  then the lines, then ALL the labels): the taxiway lines and the runway band go behind what the pass already drew (`destination-over`);
  the highlight, the hover and the hold bars are drawn on top of them; then `repaintRunwayNumbers` (procs.js, called by draw.js right
  after the ground) repaints every runway number at the place `drawRunways` wrote it (`w.numAt`) — no line over a runway number. A
  drawing only: nothing read or written outside the canvas, nothing on the mute round of the collision pass. Noreg D412 (the sign of
  « 09 » the same pixel for pixel with the ground and without it, a highlighted taxiway and a hold under it).
  Noreg D112 (layer by zoom and by AeroDB), D113 (panel), D114 (cost), D115 (runway rows).
- **Where the ground comes from** (SOG-0135, 9 Nov): the file is read **with the procedures** of the aerodrome (AeroDB, after `fetchProcedures`;
  « Read the procedures » in Fuel), never by a button of the Map. The panel of an aerodrome without a file says « Read the aerodrome's
  procedures to get the ground » with a « Procedures » link (`data-go="fuel?focus=dep|arr"`, the side of the flight the aerodrome is);
  with a file it says « Ground read with the procedures of <date> » (the file's `cycle`, the day it was read) above the rows. The
  the state of the reading is `AeroDb.groundStatus(icao)` (`reading`, `ok`, `failed` with `reason` busy / too-soon / failed / no-data and the launcher's `message`, kept by the
  launcher across reloads; `change { ground, groundFailed }`): « Reading the ground… », or « Ground not read: <reason> (<message>) » with a « Try again » button
  (`AeroDb.fetchGround`, the ground alone, not the procedures); `none` keeps the sentence and the link. Noreg D135. SOG-0841 (2a, the
  ergonomist's words): `none` with `procs: true` (the procedures of the aerodrome read, its ground never tried) says « Sol pas encore lu »
  with « Lire le sol » (the same gesture as « Try again », drawn only where it would be; no link to the procedures, they are read);
  « Lisez les procédures… » stays for an aerodrome whose procedures are not read; `busy` (the launcher busy with another job: « not now »)
  says the frame's waiting sentence (`ctx.launcher.busy.text(status)`), without a button, never « Ground not read ». The Map's own read of
  a flight aerodrome in view (SOG-0203, D155) is kept, as a read WITHOUT a gesture: `AeroDb.readGroundAuto(icao)` (AeroDB marks it, it
  cedes to any gesture of the pilot, a busy launcher keeps it silent), never `fetchGround`; the state said is AeroDB's (`groundStatus`,
  asked again once the read has left), never deduced by the Map; an aerodrome that is busy is not asked again. Noreg D374. (Refusals of the reading used to belong to Fuel's notification.) AeroDB says `on('change', { ground: ICAO })` when
  it has read the ground after the procedures: the Map reads the file again (`groundChanged`), so an open panel shows it at once. Noreg D120.

### 5.2 bis The world view (SOG-0156)

- A view wider than `WORLD_NM` = 3 000 NM (`widthNm(shown)`, `data.js`; a route to another continent frames to it) is a **world view**
  (`S.worldView`, set by `draw.js`): the wind barbs are not drawn (unreadable at that scale), the notes say so (« view more than 3 000 NM
  wide: the wind barbs are hidden; zoom in »), and no weather model is read for a route longer than that (`ensureWinds`). Everything else
  keeps its own rule (the corridor of 10 NM past `WORLD_NM` = 3 000 NM already limits what is read). The screen points of the great circle and of
  the proposed routes are thinned to one per pixel (`thinPx`, `state.js`). The cost of an image does not depend on the route's length.
  Noreg D128.

### 5.3 The proposed routes (`alts.js`; fuel INTEGRATION § 3 bis, SOG-0134 a)

- **What it draws**: the routes Fuel computes or checks (« Calculate A → B », « Check »), resolved into positions by Fuel and published
  as the window event `fuel-route-alts` (double view, every change, hover included) and the document `cache/fuel/route_alts.json` (a
  Map opened afterwards; never written on hover). Read as an untrusted input (`altsSanitize`): schema 1, eight routes at most, 400
  points each, finite coordinates, `faulty` and `chosen` / `hovered` as integers within the list. The **chosen** route is drawn solid
  (the route's colour, 4.5 px), the **others faded** (38 % opacity, 3 px), the **hovered** one thick (7 px), the **faulty segments**
  (`points[k] → points[k + 1]`) in red `#d6173f`; **what each stretch is** (SOG-0134 refused 10 Nov: « moche, ni les points ni les awy, ni DCT / FRA, sans légende »): the line is **4 px, the width of
  the flight's route** (the hovered one 6.5 px), the chosen one solid and the others faded (38 %); per segment `via` (airway ident, `DCT`, `FRA`) and `layer` (SID, LOW, HIGH,
  FRA, STAR, APP), read like `control` (bounded, same indices, empty without the field): an **airway** solid with its **name along the line** (on the longest stretch of each
  run, when it fits; chosen and hovered routes only), **DCT** dashed, **FRA** dotted, **SID / STAR / approach** in the procedures' tints (`procs.js colOf`), a **fault** red, a
  stretch **not fully checked** (`control` incomplete or fallback) a thinner line (0.6 ×) — when the nature is known the dash belongs to the nature, so the SOG-0161 dashes
  apply only to a route that does not say it. The **points of the chosen (or hovered) route** are marked and named (`ids`): the entry, the exit and the changes of airway or
  layer always, the others when 70 px from the last and their name finds room (no two names over one another) — **never a point the flight's route already names** (same identifier or
  same place within 10 px: the chosen route is usually the flight's), the strokes are **cut under the labels of the flight's route** (its point names, TOC / TOD: `S.routeLabelRects`)
  and a name that finds no room is not written (an airway's name tries five places along its stretch, on either side of the line). The natures, their words (four languages) and their dash patterns (DCT 8 5, FRA 2 4 px at scale 1; a fault keeps its pattern and turns red) are the **common table
  `frame/lib/route_legend.js`** (written by Features SOG alone), the same as Fuel's Route screen; the Map keeps only the thin line's word. A **collapsible key** in the list card and the same rows in
  the map's legend (only the kinds that are drawn); **hovering a line on the map** highlights it like its row (`altsHover`, released with the map). Noreg D140. The engine's
  word per segment (`control`, one entry per `points[k] → points[k + 1]`, kept only when no point was dropped) is drawn on top: `controlled` solid, `incomplete` dashed, `fallback` dotted, `error` red like a faulty segment, `null` as normal, with a key line on the card when any is said; on the screens layer (`drawAlts`, after the map, before the labels' own screens),
  hits in `S.altHits`. Only for the flight's own pair: `dep` / `arr` of the publication equal the flight's, else nothing; never on a
  mission map nor while choosing on the map. `alternatives: []` clears.
- **Under the procedures chosen** (SOG-1027, 1 Jan 2027, the user: « tracé double. denu3A n'annule pas le trajet via T604 »): the chosen
  route, and the route checked, are drawn only between the point where the flight's path resumes the route after the SID and the point where it
  leaves it before the STAR or the approach (`S.route.path`, `procCut`: a point known by its identifier or its place; absent from the route, that
  side is not cut); their touch targets are that part. The other proposals stay whole. K3721.
- **What it hands back**: a tap within 9 px of a drawn route (or on its row of the list) is « Take » (`altsPick`): in the double view
  (`ctx.query.pane === '1'` or `with`) the window event `maps-route-alt` with `{ index }`; a Map alone goes to `#fuel?ralt=<index>`. Only
  an integer of the list, and only for a computation (`mode: 'compute'`; a check has nothing to choose).
- **The list** (`.mp-alts`, bottom left of the map, 44 px rows on a touch screen): one row per route, the chosen one marked, « fault » said;
  hovering a row thickens its route on the map. Not shown beside Fuel (Fuel has its own list there). Noreg D126.

## 6. Map contents

### 6.1 Map modes

Six modes, the current one kept in `cache/maps/ui.json` (`preset`); each has its own layers. Hidden for mission maps
and when there is no map.
- Auto (`wand-sparkles`, the flight's level: High IFR from FL195), Low IFR (`routeProfile(5000)`), High IFR
  (`routeProfile(30000)`), VFR (`map`, the studio's `vfr-detail` profile on `liberty`, plus beacons — never the ILS, `navIls` false (the ergonomist, 20 Dec 2026, V2: the
  ILS of the flight stays told in « Aides radio »; Low IFR draws it, `routeProfile` under FL195, High IFR does not, CAM at every level, Auto by
  the level of the flight; a DME paired with an ILS
  follows its ILS in every view, `render.js` `navOk`, and has no box of its own when its ILS is drawn: the box of the ILS says « (D) » and the ident, the DME keeps its symbol and
  its channel in the tooltip — the pair is ONE object, the ergonomist, 20 Dec 2026, case K2231; an unpaired DME, or one whose ILS is not drawn, keeps its
  box, case K2234. The box of the ILS has places beyond its own corner: along the axis, outward, one side then the other, off the bands, numbers,
  vectors and hand arrows the pass holds — no rank of its own, no leader line; none free, it is silent — 21 Dec 2026, case K2233; a place along the axis
  that the flight's path crosses — its SID, STAR and approach included — is not a place, `render.js` `offRoute`, case K2236) — and `vfrDensity`; its
  families from the layers: TMA / CTR and D / R / P whole), Topo (**OpenTopoMap**, `STYLE_TOPO` of `lib/map_base.js`: raster tiles from `a`, `b`, `c.tile.opentopomap.org` — contour lines and relief in the tiles, credit « © OpenTopoMap (CC-BY-SA), © OpenStreetMap contributors » in MapLibre's « i »; aerodromes, towns and close-up obstacles only, **no zone**: no racetrack, no RTBA; the « Contour lines » box greyed with its reason (`contoursOwn`) because the base carries its own; **fallback** when no tile comes after three errors (`topoError` in screen.js, `S.topoDown`): the former `liberty` base with the hillshade of the Terrarium tiles and our own contour lines, one line said (`topoDown`), the box acts again; a ticked box with the view too far says once that the lines appear from zoom 9, `contoursFar`; SOG-0300; noreg D216). **T3**: the VFR and Topo profiles carry `graticule` (the graduated frame, degrees of latitude and longitude on the edges), on a flight and on a mission map (D220). **T4**: a « Shaded relief » box (`relief` in `LAYER_KEYS`, default = the view's `hillshade`, or the fallback of the topographic view) decides the hillshade of the Terrarium tiles (`effectiveProfile`: `P.hillshade = L.relief`; `setLayer` lays or removes it at once; greyed on OpenTopoMap with `reliefOwn`), kept on the device like the other boxes (D221), CAM / OAT (red `plane`: the flight
  level's IFR plus refuelling and NAT tracks, R / D / P, TSA / TRA / CBA and the low-flying network at all levels, state
  aerodromes).
- Colours: the accent for the choice, `--sog-err` for CAM; corners from `--sog-radius`.
- **Auto for a flight that has a VFR part** (alpha 7; the ergonomist, 18 Dec 2026: « tout vol qui a une partie VFR (V, Y ou Z) s'ouvre en vue VFR en mode auto »,
  not the rule at departure: a Y flight ends in VFR, and the circuit is needed at the arrival; case K2001). Auto draws the VFR mode when `route.rules` (the letter Fuel
  writes, read from « VFR » / « IFR » in the route text, SOG-0679) is V, Y or Z: `state.js viewMode()` is the mode the view draws (profile, base, layers and
  thresholds kept per mode, `vfrView()`: circuits, hands, VFR tags), `S.preset` stays the pilot's choice (ui.json, the pressed button). A flight without the
  letter (kept before) or I keeps the IFR of its level. A change of the letter reads the flight again in full (`sigOf` carries it) and the base follows
  (`layers.js restyle`). A mode chosen by the pilot is never overridden.

### 6.2 Obstacles

The studio's symbols, grouped on screen (the highest represents its group), without their label; in a close view (300 px
per degree and more), "434 AGL (771)" beside the symbol — height above ground, top elevation in brackets — where there is
room.

### 6.3 Refuelling and NAT tracks

Layers "Air refuelling tracks (AAR)" and "NAT tracks" (`aarTracks`, `natTracks` elements), on by default in CAM only and
on mission maps whose profile asks for them; read after the zones of the view from `aerodb.aarTracks()` and
`aerodb.natTracks()` (INTEGRATION § 3). Racetrack dashed dark green with a light tint, outbound leg IP → CP as an arrow,
the track's name beside it; heavy tracks as their two arrowed legs; NAT tracks dashed slate through their points,
"NAT A FL350–400" at the first point (a route with one level only: "NAT A FL370", never "FL370–370").

**NAT routes the flight cannot take** (SOG-0391 c). With a flight (a Map that is not a mission map, the NAT layer on) a NAT route is drawn
withdrawn — 30 % opacity, its label at 45 % and without levels — when (1) it has the other **sense**: its non-empty list of levels
(`east` or `west`) against the flight's sense (the longitude difference between its first and its last point, 10° or more;
less: no sense), even with no readable window, or (2) its **window** (`from`, `to`) does not hold the time the flight reaches the
**entry** of the route for the flight's sense (the west end of its list of points for a flight to the east, the east end for a flight
to the west: the engine's rule, its field `at`): the estimated time (`etaOf` on the flown path, interpolated along each leg) at the
closest approach of the flight to that point, within 400 NM, else no time. **A route the flight follows is never withdrawn** (its
route goes through at least two points of the route, within 15 NM). The flight's time is, in this order, **the departure the calculation took** (the proposed routes keep the sections of the answer: `answer.sections.depart.time`, read by `altsSanitize`, set as the departure of the estimate), else the flight's own planned time (a started flight keeps its real time), else none: the sense alone. A window that cannot be
read drops the time criterion only. No flight: nothing changes. **The calculation's own list comes first**: when the itinerary shown carries `answer.sections.rejected` (the routes the calculation dropped, by their letter, 40 at most, read by `altsSanitize` into `S.alts.rejected`), the Map withdraws EXACTLY those routes, whatever their code, keeps the others crisp and judges nothing itself (one truth for Carburant and the Map; a route the flight follows is never withdrawn); the rule above applies only without that list (a flight with no calculation). The values of the file are untrusted: `cleanNat` (data.js) keeps 40 routes
of 60 placed points, four signs of identifier, whole levels from 0 to 999 (30 per sense), and a window (`fromMs`, `toMs`)
only when both dates are ISO UTC, `to` after `from` by 48 h at most. The drawing reads the flight in `env.natFlight`
(`{ dir, at(points), follows(points) }`, `natFlightOf` of flight_time.js).

### 6.4 Winds aloft

Layer "Winds aloft", on by default, not on mission maps: from `route.points[].wind` (`{ dirDeg, kt, tempC, levelFt, at }`),
a barb at each point that has one and every 50 NM between two such points, interpolated by components (temperature
linearly). Staff 30 px towards where the wind comes from, feathers on the low-pressure side (left with the wind at one's
back in the northern hemisphere, right in the southern): pennant 50 kt, barb 10 kt, half barb 5 kt, a circle under 3 kt,
a 5 px background edge under it. Tooltip: "Wind 290° / 65 kt", then temperature, level and forecast hour.
Two barbs are at least 48 px apart on the screen, measured between their points ON the line (SOG-0383; 30 px before; the 40 to 80 of the view is a ceiling of 80, SOG-0243). **No barb sits on the line** (SOG-0383): the foot of each is shifted by half a body (`WIND_SIDE_PX` = 15 px, half the 30 px shaft) perpendicular to the line, to the left of the direction of flight for one and to the right for the next, in the order of the line (the read winds and the interpolated ones follow each other along the route); the shaft stays in the direction of the wind. **No part of a barb (foot, shaft, feathers) touches the line, nor a label of the route** (TOC, TOD, names: `S.routeLabelRects`): on the wanted side the foot moves further away perpendicularly (15 to 45 px) until the whole barb is at least 6 px from the line, else the other side, else the barb is skipped. A foot that would fall on a distance mark or a route point (8 px) goes to the other side of the line, else the barb is skipped (never slid). `windHits` carry `x, y` (the foot: what is drawn and touched) and `ax, ay` (the point on the line: what the wind is read for). The marks' points and labels are drawn again over the barbs with their halo.

### 6.4 bis Online controllers and their perimeter (`atc.js`, `frame/lib/airspace_entry.js`; SOG-0094, SOG-0381 lots 1 and 2)

Layer "Online controllers (IVAO / VATSIM)", off by default, not on mission maps. **The Map has no reader of its own** (15 Dec 2026):
the frame's watcher (`frame/lib/atc_watch.js`, `ctx.atc`) reads the public feeds, every 90 s at most, only with the layer wanted, the
page visible, and a flight started or the Map declared. The box of the Map is the watcher's layer (`want`, outside a mission map); the
Map that draws the layer declares itself (`announcer`) and takes the watcher's reading (`last`, `on`); the box off, the reading kept is
dropped. A controller whose call sign starts with an aerodrome code is a 13 px chip at
that aerodrome, in the tint of its network (IVAO `#00a0c6`, its chip's letter and edge white on every background — the ergonomist's variant 3, 22 Dec 2026, case K2424; VATSIM `#e07b00`); a centre (`LFFF_CTR`) has no chip.
**The perimeter** (SOG-0381 lot 1, the mock-up 0d333bc5e validated by the ergonomist on 10 Dec 2026) is AeroDB's
(`(await aerodb.perimeter()).perimeterOf(icao)`: the CTR for a tower, the whole TMA family for an approach; `firOfCentre(callsign)` for
a French centre); the Map has no family rule of its own. None or ambiguous: no band, the chip's bubble says « Périmètre non connu de la
base. ».
- **One calculation** (lot 2, 10 Dec): the feeds' reading (`atcParse`), the perimeter (`perimeterFor`), the entry (`entryOf`), the call
  sign's form and the notes' words (`callOf`, `whenOf`, `TX`) live in `frame/lib/airspace_entry.js`, read by the Map and by the frame's
  watcher (V3 Frame, `frame/lib/atc_watch.js`), which announces with `announceOf({ fix, items, opened, perimeter, read, t })` when the
  Map is not mounted. A note writes closed fields only (a call sign of the known form, a frequency of the aviation band 118–137 MHz or
  nothing, the network, the computed time or distance), never a free field of a feed (Securisation). The limits are read by AeroDB's
  reader (`P.limitRead`); case D410. Only an ANSWER of the base is kept (a perimeter, or none / ambiguous): a base not ready yet
  is asked again at the next reading (D411).
- **The band**: drawn on the OUTER contour of the family only (a piece of a side is outer when one of its flanks is in no part;
  the limits between parts stay the thin line of the airspaces), clipped to the family, 10 px visible inward at 390, in the network's
  tint, translucent, UNDER the map's objects (lighter than the route). Its drawing time is measured (`S.atcBandMs`).
- **The label**: under the name the map wrote for the part, the controller's line « ZZEX_APP 120.500 · IVAO »; when the map wrote no
  name, for the part the flight is in or enters, a cartouche: its name, its limits by the single writer (`MapsRender.siaPair`), the line.
- **The follow-up** (during a started flight, from the real position): « Dans : ZZEX_APP 120.500 (IVAO) » inside a part at its altitude;
  « Bientôt : … · 2 min » (the NEAR state, it and its folded short form: the design's warning ink, bold — the information « it is now »; « Dans » in the theme's ink; each preceded by the network's chip of the Map, `atcChip`, one letter per position — P3, the ergonomist, 22 Dec 2026, K2427: never the tint of a network) when the path at the current track enters a part within 2 min or 5 NM, the longer; folded,
  the short form « ZZEX_APP 2 min » before the chevron. « 2 min » and « 5 NM » are unbreakable. An altitude outside every part says
  nothing. A ground speed under 30 kt: the distance only.
- **The note** (`ctx.notify`, warning, `key` per controller, `ms: 8000`, `tap`: the map frames the family): « ZZEX_APP 120.500 (IVAO) :
  entrée dans 2 min. » once per controller; « … vient d'ouvrir : vous êtes dans son espace. » when a controller opens (absent from the
  previous successful reading of its network; the first reading opens nobody) while the flight is in its perimeter.
- **The limit** (the ergonomist's choice (a), 10 Dec): all of this lives with the Map (its pane included); the Map closed, nothing is
  computed or said — the help says « L'avertissement d'entrée est donné quand la Carte est ouverte. ». A watcher of the frame is lot 2.
  Cases D405 (« Bientôt », the band's outer contour), D406 (« Dans »), D407 (a controller that opens), D408 (no perimeter), D409 (altitude
  outside).

### 6.5 Towns

The towns of aerodb by size (`citiesBig` 200,000 and more, `citiesMid` 30,000, `citiesSmall`), each within its zoom
range; the base map's own names hidden while ours are drawn (§ 5).

### 6.6 Zoom thresholds and the effective zoom

- Every element of a flight map has a range of MapLibre zoom (512 px tiles; `zoomOf(px per degree)`, `pxOfZoom(z)`) in
  which it is shown, per mode: `profile.elements.zoom = { key: [min, max] }` (max 24: no upper limit; a key without a
  range is always shown). Keys (`ZOOM_KEYS`): `asFir` (FIR, UIR, UTA, LTA, OCA, FRA), `asTma`, `asCta`, `asCtr`, `asR`,
  `asD`, `asP`, `asTsa` (TSA, TRA, CBA), `asOther`; `zoneLabels`; `awLow`, `awHigh`, `awLabels` (segment distance and
  tracks); `navaids`, `fixes`, `vrp`, `obstacles`, `mora`; `citiesBig`, `citiesMid`, `citiesSmall`; `graticule`, `aar`,
  `pelican` (the symbol, from 6) and `pelicanNames` (the name, from 8.5), `nat`, `wind`, `contours`, `adMinor` (the kinds of aerodromes the view's
  profile does not light at every zoom, below).
- `atZoom(profile, z)` cuts the elements out of their range; `byZoom(data, profile, z, tier)` keeps the data shown
  (families, beacons, VRP, obstacles, MORA, towns); from afar (tier far) only the large aerodromes. Mission maps are not
  concerned.
- **The effective zoom** compared with the thresholds: the view's zoom, shifted by one level per step of the Complexity
  slider (`MapsRender.detailZoom(step)`, `DETAIL_ZOOM = 1`, `DETAIL_MAX = 4`, steps −4 to +4, clamped), then corrected by
  the size of the map frame: `effectiveZoom(zoom, w, h) = zoom + log2(((w + h) / 2) / 900)` (`FRAME_REF_PX = 900`). The
  one function serves the ranges, the VRP layer, labels, contour lines, the towns' place-name switch and the density tier.
  What needs real room stays in raw pixels per degree: obstacle heights, ETA labels, the "everything in the view is read"
  switch, the overview rule.
- **Contour lines** (SOG-0184): computed in the browser from the Terrarium tiles (`contours.js`), drawn under the aeronautical overlay when the layer is on and its zoom threshold (`contours`, 9)
  is passed by the effective zoom; **the master lines alone**, the **intermediate ones from a level and a half of zoom closer** (the Complexity cursor shifts that zoom: a low complexity keeps
  the masters only). On a flight map the layer is the `contours` box (on by default in the VFR and Topo modes); on a **mission map** the view that wants them draws them (VFR topo; a studio
  profile that ticks `layers.contours`), not the IFR or base-only views. (V2: the « topo » base was OpenTopoMap, whose tiles carry the lines; V3 replaced that base, its host being outside `meta.net`.) Noreg D147.
- **The Complexity cursor is in every view, a mission map included** (SOG-0183): the layer boxes are hidden on a mission map (its view of the use picks the layers, § 15), the cursor is not;
  a mission map has **its own setting** (`S.layers.mission.detail`, `modeKey()`; the flight's is untouched), starting at **+4** (all that the view shows, as before the cursor) and lowering
  it spares the view and the CPU; the thresholds of § 6.6 now apply to a mission map too (they did not before: it was drawn whole). Noreg D145.
- **The Complexity slider is a zoom shift and nothing else**; what each zoom shows is the administrator's (§ 14). The step
  is kept per mode on the device (`layers[mode].detail`; an older value is clamped).
- **Starting values** (`ZOOM_IFR`, `ZOOM_VFR`): in IFR (Auto, Low, High IFR, CAM) the overview shows the route, the winds,
  the aerodromes and the shapes of TMA, CTA, R and TSA / TRA; CTR, D and airspace names from 4.75, airways from 5, P from
  5.25, other airspaces and MORA from 5.5, beacons and airway points from 5.75, segment labels from 7.75, obstacles from
  8.5, VRP from 9.25, medium towns from 6.5, small towns from 8.5, contours from 9. In VFR and Topo: FIR up to 7, TMA and
  CTA from 6, R, D and TSA from 6.5, CTR from 7, P from 7.5, others from 8, names from 6.
- **The VRP threshold is wanted, not a defect** (the ergonomist, 23 Dec 2026): the reporting points of the base appear from 9.25 counted on the
  **effective** zoom, brought back to the size of the module (`frameRef`, 0.85 × the module), so that a phone is lighter — at the MapLibre zoom 9.5 a
  390 px phone stands near 8.6 and shows none, a desktop near 9.4 shows them; the reporting points of the aerodrome pinned or hovered stay drawn
  whatever the zoom (`state.js vfrVrpZoom`).
- **The kind of an aerodrome is what the base says, never its hard runway** (the ergonomist, 23 Dec 2026; `render.js` `drawPoints` `adOk`): `type`
  `HP` a heliport (`adHeli`), `LS` a ULM platform / landing site (`adStrip`), anything else an aerodrome — a grass aerodrome (`hardLen` 0) is an
  aerodrome; `public === false` is restricted (`adRestricted`), a status the base does not give is drawn as the ordinary (`adPublic`), never as
  « restricted » — shown, and its symbol too: the four marks of an open aerodrome, its place, its rank, the sort from afar and the colour of « Procédures »
  follow ONE rule, `SiaAero.adPublic(a)` (`public !== false`; K2863); the four marks of an open aerodrome are of the colour of the stroke of its sign, never the white of its circle or bar (K2936); `state` a State aerodrome (`adState`). **Nothing is cut at every zoom without a layer box that says so**: a kind the profile does
  not light (`false`) comes back from the threshold `adMinor` (8.5, effective zoom; `atZoom` lights the five kinds there) and is touchable once drawn
  (`adHits`); from afar the density (tier far, `adCap`) still thins them. K2697.
- **Precedence**: the built-in values, then the airline's (`airline/map_profiles.json`), then the device's
  (`layers[mode].zoom`), then the values being tuned (`#maps?tune=1`).
- **A mode the airline never tuned follows a tuned one** (`repoZoom`): the ranges of a mode with no `elements.zoom` of its
  own come from another mode of its family (IFR: Auto, Low, High, CAM; VFR: VFR, Topo), then, for an IFR mode only, from
  the VFR family; only the ranges are inherited, the boxes stay per mode.
- The map element states the effective zoom and what the thresholds kept (`data-zoom-eff`, `data-kept`, § 18).

### 6.6 bis What the airspaces do: a function of the zoom and the complexity (SOG-0169, 10 Nov)

- **Two stages**, both deterministic. (1) *What is read*: the **big families** — FIR and UIR (and UTA, LTA, OCA, FRA), TMA and CTA, CTR (`BIG_TYPES`,
  `data.js`) — are read over the whole view (the view widened by 15 %, never the route's extent alone: `wantBox`); the others (R, D, P, TSA, the
  rest) are read in the corridor of the flight while « Around the flight only » is ticked (the user's explicit box, D75) and the view is under
  300 px per degree, or on the whole view otherwise; past `WORLD_NM` = 3 000 NM an unticked box still reads the corridor (shown on the box with its reason); unticking lowers the Complexity one step per doubling of the width past 300 NM (SOG-0246). (2) *What is drawn*: each family from its
  own effective-zoom threshold (§ 6.6), the effective zoom being the view's zoom + one level per step of the Complexity slider + the correction of the
  **module's** size (`frameRef`: the page or the pane, × 0.85, which only the window changes — **never the map's own height, which the sheet
  changes**: the same zoom did not show the same spaces with the sheet collapsed or open).
- **The table** (built-in thresholds; the airline's and the device's replace them, § 6.6; the effective zoom `z` = zoom + complexity + frame correction):

  | Family | IFR modes (Auto, Low, High, CAM) | VFR, Topo |
  | --- | --- | --- |
  | FIR, UIR, UTA, LTA, OCA, FRA | z ≥ 0 | z ≤ 7 |
  | TMA, CTA | z ≥ 0 | z ≥ 6 |
  | R, TSA / TRA / CBA | z ≥ 0 | z ≥ 6.5 |
  | CTR, D | z ≥ 4.75 | CTR z ≥ 7, D z ≥ 6.5 |
  | P | z ≥ 5.25 | z ≥ 7.5 |
  | the others (ATZ, RMZ, …) | z ≥ 5.5 | z ≥ 8 |
  | names of spaces | z ≥ 4.75 | z ≥ 6 |

  One step of complexity adds what lies in one more zoom level; one level of zoom adds the same. R, D, P, TSA and the others are in
  the corridor until the view is read whole (300 px per degree, i.e. zoom 7.72, or the box unticked).
- **What a corridor hides is said**: while the corridor limits the reading (`S.corrNote`), the notes say « R, D, P and other spaces outside the
  {n} NM corridor around the flight hidden at this zoom: zoom in, raise the complexity or untick “Around the flight only” ». Noreg D132 (same view twice: the
  same classes; one step of complexity or of zoom: a class more; the box unticked: R, D, P appear and the note goes; the effective zoom does not move
  with the sheet).
- **FIR outside France**: the published SIA bases carry FIR / UIR only for France (10 FIR, 5 UIR, 15 other large regions in the 29 Oct file). AeroDB (parser 26, 10 Nov) also keeps the
  FIR and UIR of openAIP (126 FIR in 32 countries) and of the AIXM 5.1 sources, as airspaces of type `FIR` / `UIR` (rings simplified to 0.01°): **FIR: France only before the rebuild of the
  zones, the openAIP countries after**. The Map draws every one it receives (family `asFir`); the profile ignores them.

### 6.7 The Layers content

Opened in the sheet by the Layers button (`openData('layers', …)`, § 7.4), not as a panel over the map; title "Layers ·
<flight summary>"; ✕ brings the profile back. **The second click on the Layers button** (SOG-0946, RBR 17 Dec 2026; case K1893) closes the
layers and gives back what they replaced: the card of the pinned aerodrome, with its procedure shown (the same return as the end of a consultation,
`choose.js` `consultEnd`); with nothing before, the sheet closes. In order:
1. **the Complexity slider**, first of all: label "Complexity", the value beside it and the slider on one 44 px line
   (block ≤ 56 px at 390 px); the help sentence (four languages: it acts as if the zoom were different, what each zoom shows
   is set by the administrator) is the label's tooltip and the slider's `aria-describedby`, out of the page;
2. **the layer boxes**, a grid of two columns on a phone: airspace families (TMA / CTR: TMA, CTR, CTA, TMZ, RMZ; D / R /
   P: R, D, P, TRA, TSA, CBA, PJE, TRVL, TRPVL, ZIT; FIR: FIR, UIR, UTA, LTA, OCA, FRA; others: every other type present),
   airspace names, lower and upper airways, airway names, beacons, airway points, VRP, obstacles, MORA, towns, graticule,
   alternate, NAT, winds aloft, contour lines, aerodrome procedures (§ 6.11; only when aerodb can say the coverage); then
   the group **"Feu et secours"** (SOG-1026, § 6.13), then the group **"Selon le vol"** (`role="group"`, its title on the whole width; seven boxes at most): "Air refuelling
   tracks (AAR)" (moved here, same key `aar`, same label) — a box is drawn only when its
   data is on the device (the AAR table of aerodb), the group is hidden without any; the pelican sites left it for « Feu et secours » (their rule is the same). **The rule of the group** (the ergonomist, 8 Dec 2026; title « Selon le vol », renamed from « Selon la mission », key `byMission` unchanged): each box of it is ticked by default by a fact of the flight, either the family of its mission or its aircraft — never by a choice of the pilot elsewhere; a layer that no fact of the flight ticks is not in this group. Today both boxes follow the family (the table below); a box following the aircraft (the seaplane water areas, « Hydrosurfaces ») waits for its sources;
   "Reset all"; "Around the flight only (faster)" heads the content (above
   Complexity, sub-label "otherwise the whole view");
   **on a phone** (`(pointer: coarse), (max-width: 700px)`; the ergonomist, 8 Dec 2026, D377): a row of the grid every
   **36 px**, a box of **18 px** with a finer line; the row is the `<label>`, so the target is the whole row (box and words, the
   width of its column), never the box alone; a label on two lines stays in its 36 px. The 36 px floor holds only for this list of
   boxes (« Around the flight only » and the detail keep `--sog-touch`, 44 px); the rule is the Map's (`style.js`), not the frame's;
3. **the flight selector**, last (rarely used): a `select` "Planned flight" with every mission of the repository, and for a
   mission with two maps or more a second `select` with its maps (description, else file name); choosing changes the
   address (`#maps?mission=<ID>&map=<file>`), the frame mounts the module again. On a mission map the content holds only
   the selector.
- Defaults come from the mode's profile (a family is on when the profile names one of its types) and the airline's
  `profiles[mode].layers`; on a mission map the boxes of "Selon le vol" follow a CLOSED table family → layers written
  in `mission_view.js` (`missionLayers`, never read from a file): fire (folder `F_FIRE`) the pelican sites, any other
  family but commercial the refuelling tracks (not in the « base only » view), commercial or none nothing; a flight
  ticks no pelican site, its CAM mode keeps the refuelling tracks (D378, D373); the device's choices are kept per mode in `cache/maps/ui.json`, only where they differ from the
  defaults; "Reset all" removes them.
- **Around the flight only** (30 Oct 2026): on by default when the mode's profile has a corridor (IFR), off in VFR; ticked,
  the pane title ends "· around the flight" and the "i" chip says nothing is read outside the corridor; unticked, the whole
  view is read (complexity filters by class and size, never by place), except a view wider than `WORLD_NM` = 3 000 NM where
  the corridor is imposed (`corridorFor`, said in the chip).
- The effective profile (`effectiveProfile()`) is the mode's with the layers applied: elements, `zones` (whole
  families), `otherZones`, `corridorNm`. `otherZones` (the layer « Autres espaces »): the types present outside the three families
  are added to `zones` by ONE function, `withOtherZones` (`data.js`), used by the map and by the profile: the profile follows the layer
  as the map does; the layer off, neither changes.
- **A controlled space without type** (SOG-0797, the ergonomist, 3 Dec 2026; geojson reader 36): a space without type (« OTHER »,
  openAIP type 0) of class A, B, C or D is a controlled space; class E (or no class) without type stays in « Autres espaces ».
  - When the FAMILY decides — the choice of the spaces (`selectAirspaces`), the zoom threshold (`zoneKey` of `render.js`), the
    colours of the map, the profile and the stack (and the numbers of the list of a point) — it is `MapsRender.familyType(a)`, the
    one writer: « CTA » for such a space (the family « Espaces TMA / CTR », on by default; a CTA's threshold and colour), else its type.
    The map's colours already follow the class (B, C, D: the band of a controlled space).
  - When a WORD is written, it is `shownType` and `typed`: « CTA » is never written for these spaces (sheet, list, tooltip, label,
    legend). The sheet keeps « espace aérien » and « classe D ». The legend of the profile, which names its colours by type, says
    « espace contrôlé » / « controlled airspace » / « kontrollierter Luftraum » / « espacio controlado » (`lgControlled`; the drawer's
    options `zoneFamily` and `zoneKey`, `lib/vertical_profile.js`, no effect by default).
  - The layer « Autres espaces » on: the space of class E appears; a space of class A to D is read once, never drawn twice.
- The content is one element the module keeps (the boxes keep their focus between two writes).

### 6.8 Live view

Every write of the flight file redraws the map and the profile (debounced 300 ms, `performance.mark('maps:live')`) if
its `updated_at` is newer than the version shown (an earlier write of the module's own, coming back after newer gestures,
is ignored); no zone is read again unless the data area changes; a write that changes only the progress (same points,
level and start) redraws without reading the zones nor building the profile again. `aerodb.on('change')` with a zone or a
changed file reads the data again (an `aircraft` change is ignored).

### 6.9 Date line

A flight across the date line (UHMA 177.7° E → PAOM 165.4° W) runs from 177.7° to 194.6°. The route is unrolled first
(`frame/lib/geo.js`: `wrapLon`, `nearLon`, `unwrapLons`): TOC / TOD, profile, cursor, ETA, barbs and
framing interpolate linearly in the unrolled longitude; written back the route is in [-180, 180[. MapLibre runs with world
copies (`startTiles({ worldCopies: true })`); the screen's projection takes a longitude to the copy nearest the view's
centre and shifts the route by one common number of turns; the plain background draws its own copies. aerodb boxes are cut
in two at 180°, relief tiles and MORA are read at the wrapped longitude, the weather cut asks atmosphere for the wrapped
points, a tap is wrapped before the airspace test, flat distances use `dLon`. Not handled: airspace polygons that
straddle 180°, a mission map across the line, the poles.

### 6.10 Contour lines

`contours.js`: marching squares on each Terrarium tile's elevation grid (a cell every 2 tile pixels), segments kept per
tile and interval, projected at each drawing; tile zoom from the view (8 to 12, 16 tiles at most); in memory only (48
tiles). Interval 500 ft (100 m when the pilot's `displayAlt` is metres), every fifth an index contour, thicker and
numbered. Drawn on the canvas under the aeronautical layer, in VFR and Topo, within the `contours` range and with the
"Contour lines" layer. Loaded on demand (`meta.lazy`).

### 6.11 The aerodrome procedures layer (`coverage.js`; V3_SPECIFICATION § 10.22)

A layer "Aerodrome procedures" colours the aerodrome pins by what the device can give of their procedures, as `aerodb.coverage(icao)`
says (`{ level: 'green' | 'orange' | 'red', reason, state, here, … }`, `null` for a malformed code; green carries `source`,
`outdated`, `counts { SID, STAR, APP }`). It is not part of the display profile (no element, no data re-read): a box of the
Layers content like the others, **off by default**, kept per mode on the device like the others, and **offered only when
`aerodb.coverage` exists** (else no box, nothing else changes). Never on a mission map.
- **The pins**: the aerodrome symbols already drawn (`SiaAero.drawAerodrome`, which takes `ad.cov { main, pale }`) are drawn in
  the design's `--sog-ok` / `--sog-warn` / `--sog-err` (green, orange, red; the drawing context's contrast rule keeps them
  readable by day and night; the pale fill is the colour mixed 25 % into the drawing's background) and their code label too. An
  aerodrome whose answer has not come yet, or whose code is malformed, keeps its usual colours. Only the aerodromes drawn inside
  the frame are asked.
- **Requests**: `covLevel(icao)` returns the cached level or nothing and queues the code; at the end of the drawing the queue
  leaves as one batch (`Promise.all` of `aerodb.coverage`), the answers are kept in `S.cov.cache` (one per code, for the page's life)
  and the map is drawn once more when the batch arrives. `aerodb.on('change')` with `coverage` or `refreshed` asks again every code
  known (one batch, the old answers staying in place until the new ones arrive, so the layer does not blink); an answer of a batch
  that left before the change is dropped.
- **Lit by its box only** (V3 § 10.29 h, the challenge of 29 Oct 2026, replacing the automatic lighting of 28 Oct): the layer "Coverage" ×4 is shown when its box is ticked (or by the airline's choice), never by itself.
- **Legend**: while the layer is shown, the "i" panel of the profile gets three rows after the profile's own (pin in the level's
  colour, then "Aerodrome whose procedures are held" / "… are partly read or read on demand" / "Aerodrome with no readable procedure");
  the chip is enabled by them even if the profile has no other row.
- **The pinned aerodrome's card** (§ 16), always when `aerodb.coverage` exists (the card is already a detail view), after the
  runway / procedure rows: a pin in the level's colour, the level in bold ("Procedures: held" / "readable on demand" / "none"),
  then " · the reason" (`AeroCatalogue.COVERAGE[reason]`, four languages, read from `aerodb.sources()`; absent: the level alone) —
  the reason `held` is never said beside the green level, which says the same (« Procédures : détenues · Procédures détenues », LFRN, the ergonomist,
  20 Dec 2026: a twin refused; case D48) —
  readable on demand (orange, reason `sia` or `ead`): ONE line, the level and its source said once, « Procédures : lisibles à la demande (eAIP du SIA) »
  (`TX.covOnDemand`; the ergonomist, 16 Dec: the level then « · Lisible à la demande (eAIP du SIA) » said the same twice; D48),
  **and, under that line, the gesture to read them** (SOG-0948, the ergonomist, 18 Dec 2026, on SIG-54ea3c527d — the user: « si on n'a aucun chemin pour les lire, on ne risque pas de le faire »; case K1921): « Lire les procédures de {icao} », the gesture of Fuel, ONE shared block (`modules/fuel/proc_read.js`: the button, its words, its refusals, one reading at a time on the device, busy wherever it is drawn), 44 px; its start and its notices said as in Fuel and Données (the unread VAC index); at the end AeroDB announces the change and the card redraws itself (procedures, « Cartes », the VAC line). No launcher, or a paired device: no button, the sentence of Fuel. The offer comes WITH the line, from its first paint: it hangs on the reason (`sia`, `ead`), never on the frame's catalogue of words (a separate answer, asked once the coverage has answered) — drawn with the catalogue, it came later and pushed the VFR content down (K1902, case K2018).
  " · outdated" and, for green, " · SID n · STAR n · APP n". Partly read (orange, reason `partial`, V3 § 10.26: procedures held,
  part not read): the level "Procedures: partly held" — « Procédures : détenues » when no page is missing —, " · n pages not read" and " · n records to check" (from
  `partial { pages, doubt }`, a zero left out, singular or plural), then the counts as for green; never the fixed reason of the catalogue (SOG-1002, LFTH, the user:
  « informations contradictoires », the ergonomist, 31 Dec 2026; case K3665: « pages non lues ou procédures à vérifier » said a page that was not missing). A kind
  with none held is silent in the counts (« SID 4 · APP 3 », `TX.covCount`), green or partial. The end of a reading of procedures (modules/fuel/proc_read.js) says
  its records to check after the pages, « LFTH : 11 procédures lues sur 5 pages, 1 autre à vérifier. » (`procDoubtTail`, `stats.doubt`, which `n` does not count);
  the unread VAC index of the SIA is said only when the VAC of THIS aerodrome is missing on this workstation (`chartsLocal` `vacAt`), in one sentence naming it
  (`procVacIndexAd`, never « Refaites l'opération plus tard »); the reading is launched `announced: true` (Frame, K3666: the follow of the jobs does not say
  its end again). A long reporting point name wraps indented under its code, never back under the dot (`.mp-vfr-pn`). The card is made again when the
  answer, or the texts, arrive.

### 6.12 The pelican sites (the ergonomist, 7 Dec 2026)

`pelican.js` reads at the mount `aerodb.pelicandromes({ country, limit: 500 })` for each country of a closed list (`fr`:
the file of the `pelican/import` job, SOG-0083; the cleaning is aerodb's, SOG-0521). One symbol (a drop, one tint, never
a tint chosen by the category or the status), the name from `pelicanNames`, placed by the collision pass (§ 6.13, `siteNames`); on a flight map and on a mission
map. A touch (22 px at the finger, 12 px at the mouse) opens a card filled by `textContent` (`showTip` takes a node):
the name, then « code · category · status » for three sites at most (« + n autre(s) » beyond), then once « Position de
chargement à vérifier ; pas pour la navigation réelle. ». The category and the status are free texts of an untrusted
file: shown, never used to choose a style. The sites are drawn BEFORE the core pass, as the first drawing of the
alternate: under the airspaces, the route and the objects of the mission (a supplementary layer gives way to the mission;
the ergonomist, 8 Dec 2026; no placer for their names). Cases D378, D373, D379.

### 6.13 « Feu et secours » (SOG-1026, the ergonomist, 1 Jan 2027)

A group of Couches named by what it holds (`fire.js`, `TX.fireGroup`), one box per family, in this order: « Zones d'écopage » (`scoop`; the
words of Données), « Hôpitaux » (`hosp`), « Pélicandromes » (`pelican`, § 6.12: one place only, its rule unchanged). **A family without data keeps
its box**, off and greyed, with « Pas encore sur ce poste · Données » under it and the link to Données (`?app=maintenance#data`); the choice of the
pilot is kept. « Plan d'eau » and « Hélistation » stay in « Terrains » (K3558): fields where one lands.
- **Scooping areas**: `aerodb.scoopZones()` (one source: published, workstation or delivered; points only, at most 400). A point and its name from
  the thresholds `pelican` / `pelicanNames`; a **full** sign for a listed site, a **hollow** one for a site the national order marks « (à tester) »
  (`toTest`, the document's own word, SOG-0849) — the sign does not lie; one legend line each under the box, **shown only while the box is ticked**
  (the ergonomist, 1 Jan 2027: unticked, none of its signs is on the Map; the sheet stays short on a phone; the same for every family). A touch opens a card: the name, « zone ·
  department · à tester », then once the sentence of Données « Liste à vérifier avant le vol : l'ordre d'opérations fait foi. ». Default: the rule of the
  pelican sites (unticked on a flight, ticked on a fire mission map).
- **Hospitals**: `aerodb.hospitalHeliports()` (the SIA list linked to the base; the position is the base's). A hospital heliport belongs to
  « Hôpitaux » ONLY: drawn by that box, whatever « Hélistation », never twice (`adHidden`); **its own sign** (the ergonomist, 1 Jan 2027: the two
  must be told apart when both boxes are ticked): the white cross of a hospital helipad's marking with its H, in the stroke of the aerodromes'
  signs, without the four marks of an open field (its arms would lengthen them) — `lib/aero_symbols.js` `drawAerodrome` on `ad.hosp`, set by
  `render.js` from the option `hosp` (`fire.js` `hospCodes`); said once in the legend line « Hélistation d'hôpital ». Default: the rule of « Hélistation » (ticked for a helicopter). The flight's aerodromes stay drawn.
- **Names of the water areas and of the pelican sites**: asked of the ONE collision pass of the Map (`fire.js` `siteNames`, one function for both
  families, rank `siteName` after the route, its names, TOC / TOD, the aerodromes and the flight's procedures: the route always wins); a name
  without a free place is not written, its point stays; written after the pass (`paintSiteNames`).
- **The words taken from Données** (« Zones d'écopage », the sentence of the card) are a copy (no common place between the two modules) held
  equal by the static case K3727.
Cases K3724, K3725, K3726 (four languages), K3727, D373, D378, D377.

## 7. The sheet

The data block under the map is the frame's sheet primitive (`frame/lib/sheet.js`, frame INTEGRATION § 11). It holds one
content at a time: the vertical profile (default), the weather cut, the Layers content, the airspaces at a point, an
aerodrome's VFR reporting points. A content replaces the profile while open; closing it brings the profile back, redrawn
to its size. A new content replaces the open one; opening the airspaces list releases a pinned aerodrome.

### 7.1 Positions

- **Portrait**: collapsed (the head line only), default and expanded, the frame's tokens (`--f-sheet-head`, `-default`,
  `-default-min`, `-expanded`, `-expanded-min`) read from the root; the module has no value of its own. At 390 × 844 (view
  730 px) the sheet is 45 / 219 / 511 px and the map 685 / 511 / 219 px.
- **The height of what it shows** (sixth reading, 31 Oct 2026): in portrait the sheet is never taller than what it shows nor
  than half the view (the root's height); the map takes the rest; no blank under the content, at 1280 as at 390. A drawing
  (profile, weather cut) fills the body at every position, with no maximum height of its own, the expanded position being half
  the view; a content (Layers, airspaces at a point, aerodrome, the choose pane) makes the expanded position its head plus its
  content's own height, capped at half, and the default position the smaller of the frame's default and that. `sheetFit()`
  (`sheet_view.js`) writes `--f-sheet-default`, `-default-min`, `-expanded`, `-expanded-min` on the root in pixels, only when they
  change: after a content is built or closed, after the profile is drawn, at every settle. A content that draws itself to the scale of its sheet (the airspaces at a point) reads its room
  from `bodyRoom()` — the body height at the sheet's position (the frame's default token, or half the view when expanded, less what the sheet puts around the body) — never from the
  height the sheet took by fitting itself to that same content (SOG-0307: a feedback that shrank the sheet 13 px per settle, a map redraw at each step). The choose mode opens the sheet
  expanded and gives the position it found back at its exit (§ 5.1).
- **Landscape** (`html.f-land`): a right column with two positions, default and expanded (`--f-sheet-side`, `-side-min`,
  `-side-max`), its head at the top as the title row; the height rule above does not apply.
- The drag, the flick, the glide, the keyboard and the ARIA are the primitive's; the position is kept while the page lives
  (`sheetKeep`, through `onChange`), not on the device. A content opened while the sheet is collapsed opens it to the
  default position, without sliding; the weather chip or the "i" chip on a collapsed sheet does the same.

### 7.2 The head

- **Over a drawing (profile, weather cut) at the default position the head is bare** (`.f-sheet-head-bare`, 28 px): the
  grip bar, then at its right the three chips (§ 7.3), the "Whole flight" text button when the window is tight (§ 8.6), no
  title; the grip's `title` / `aria-label` says "Vertical profile" or "Weather cross-section", then the flight summary, then
  the height hint.
- **Expanded, collapsed, in the landscape column, and for every content that is not a drawing** the head carries its
  title (one line, ellipsed, `label` the full text for the tooltip and the reader), the chips at its right in the same
  row for a drawing, the ✕ for a content (Layers, airspaces, aerodrome); the Layers chip first, left of the grip, always.
- **The mission chip** (SOG-0617): when the flight carries a mission (`route.flight.mission`), the chip "Mission <ID>" of Fuel (`modules/fuel/mission_chip.js`, one component for both pages) is in the head line, right of the Layers chip; no mission, the slot is empty and takes no room; a touch goes to `#fuel?focus=mission` (the mission sheet in Fuel). Written only when its markup changes (`S.mchipHtml`).
- Title over a drawing: "Profile · FL065 · 427 NM · planned flight" (or "flight in progress"; a mission map: "Profile ·
  I-001A · title · map"), "Weather · FL065 · …"; tooltip: the whole summary ("Vertical profile · LFRS → LFML · alternate
  LFMT · FL065 · 427 NM · C30J · planned flight"). A content's own title: "n airspaces at this point", "LFMN: VFR
  reporting points", "Layers · <summary>".
- **The title is never cut** (SOG-0792, the ergonomist): too long for its line, it loses its last elements (the parts joined by
  « · »), never « … » inside one; the whole title stays in its tooltip. `fitTitle()` (`sheet_view.js`) keeps the whole title in
  `dataset.full`, writes it, then drops the last part while the line overflows; again at each settled size (`onSheetSettled`), and
  again at the next frame (the ergonomist, 20 Dec 2026, K2115: measured during a passing state of the line — the card coming back
  after Couches — the title stayed « LFXA » alone, its room back).
  A line without width (hidden) keeps the whole title. **Limit** (the ergonomist, with his BON on 5cd226dbc): the rule holds
  because each element of the title is said again elsewhere on the screen (the drawing, the tooltip, Fuel); an element said ONLY in
  this title may never be the one that falls — it goes first, or the ergonomist is asked before. **The order of the elements is
  the order of the cut** (the ergonomist, D75, 3 Dec 2026): an element read ONLY in the title comes before those read elsewhere.
  « Couches · FL080 · 170 NM · autour du vol »: the level and the distance are read nowhere else in Layers, « autour du vol » is:
  (b) holds on its box alone, first and ticked under the title; the « i » chip (`lgCorr`) says it once open. At 390 it is the
  one that falls, and the tooltip of the title says it (`corr`, `dataHead`); unticked, neither the title nor its tooltip says it.
- **One distance** (sixth reading, 31 Oct 2026, gap 3): the distance of the title (and of its tooltip) is the flown path's —
  the route with its chosen procedures, the last `nm` of `flownPath(expandedPath(flight, procedures))` of
  `frame/lib/current_flight.js` — the one Fuel shows (« procedures included ») and the profile's axis ends on; the title is
  written again whenever the path changes (`afterPath`: the procedures read after the first drawing), never left on the route
  alone. A distance typed by hand in Fuel (`route.manual`) is Fuel's own; the Map measures the path.
- Bare or titled switches only in `onChange` / `onSettle` (a position reached, a rotation), never during a drag. Texts are
  written only when they change.
- The head's buttons (chips, ✕, "Whole flight") are in the primitive's `ignore` list: they never start a drag.

### 7.3 The chips: Profile · Weather · Navigation plan · "i"

- **The navigation plan says the MORA of each leg** (the ergonomist, 29 Dec 2026; case K3333): the last column « MORA ft » of the brief of Fuel, with the SAME reading and rule — `routeLegsMoraFt` and `navMora` of `modules/fuel/auto_limits.js` (the local base, no network), read once per route (`nav_view.js` `legsMora`), the open view redrawn when it arrives; « ≥ » when a cell of the leg is not read, « — » when nothing is. At 390 the line under the row says « MORA 2 500 ft », never cut.
- **Always four**, in that order (the navigation plan since SOG-0928, the ergonomist, 13 Dec 2026), in the head row at its right (bare head: 28 px chips with the primitive's 44 px touch
  zone; titled head: in the row, 40 px), icons `chart` / `cloud` / `table` (the frame's table icon) / "i" with a hairline and the accent when pressed,
  `aria-pressed`, their names in `title` / `aria-label` ("Vertical profile", "Weather cross-section", « Plan de navigation », "Legend", four
  languages). The drawing takes the whole width and the whole height under the head.
- A chip with nothing to show YET is greyed — `aria-disabled` and muted, never `disabled` (it takes the tap) — **never hidden nor
  removed**: Profile without a profile (fewer than two route points), Weather when the cut cannot be drawn (no route), the plan without
  `quote.nav`, "i" while the drawing has no legend. They are written only when their state changes. A mission map has no route of its
  own: the Weather chip and the plan's are not drawn there (the greyed-button rule: nothing they could ever show; the relay, 14 Dec 2026).
- **A greyed chip says why** (the ergonomist, 14 Dec 2026), in its title and its name for a screen reader, by one rule for every view
  chip (`offWhy` beside `canView`, sheet_view.js): the plan without a quote « Plan de navigation : calculez d’abord le devis dans
  Carburant. » (`navOff`); the weather on a route of fewer than two points `wxOffShort`, on a page without a weather service (no
  `ctx.weather.grid`: a bench page outside the frame) `wxOffNone`. Active, a chip keeps its name. A title is mute under a finger: a
  greyed chip touched says its cause by the frame's floating notification, the same sentence (`sayOff`, one note per chip), and the view
  does not change (the relay, 14 Dec 2026).
- Profile, Weather and the plan choose the view (the default view is the profile); the choice is kept for the life of the page (also across a content opened and
  closed in between), not on the device, and not replayed on a sheet that comes back collapsed. The cut and the plan have no ✕: the
  Profile chip or Escape brings the profile back.
- **"i"** gives the legend of the view shown. In the Plan view the plan carries its own under its table: "i" scrolls the body to it,
  the sheet expanded when it does not fit (nothing scrolls at the default position), never pressed (the relay, 14 Dec 2026). Elsewhere it
  opens the **legend** over the drawing: a translucent panel on the drawing's surface, closed by the chip, a tap
  on it or Escape. Its rows are the series actually drawn, each with its symbol and name in four languages, produced by
  the drawing code: for the profile `geo.drawn` of `vertical_profile.js` (planned path, TOC / TOD, relief or MORA, the
  airspace types crossed with their colours, route points) plus what the sheet adds (airway points); for the cut
  atmosphere's `sectionLegend()` (§ 9); the aerodrome procedures layer adds one row per level while it is shown (§ 6.11). One column; the expanded sheet shows it whole, the default sheet scrolls it.
  **The group « Procédures »** (the ergonomist, 20 Dec 2026, table validated; case K2117): its title (`gToProcs`), then one row per procedure mark the Map DRAWS in the
  view, as `procs.js` `procMarks(L, rwys, W, H)` reads it at each drawing (`S.lgProc`; the legend rewritten when the set changes): « SID · STAR · Approche » (the solid
  line, route ink), « Tiretés : transition, guidage radar, direct » (`lgProcDash`), « Approche interrompue » (`procMissed`, grey dots), « Flèche au seuil : piste
  choisie » (`lgRwChosen`), « Flèche au seuil : autre piste » (`lgRwOther`), then the profile's constraints (`lgCons`); « à vérifier » is written on the trace, not here.
  Each sample is a canvas painted by the Map's own painters (`procSwatch`: `draw` for a leg, `paintRunways` for a vector, never a CSS look-alike).

### 7.4 Contents API

`openData(kind, key, title, build, label = title)`, `closeData()`, `endData(kind)` (INTEGRATION § 6): `kind` `layers`,
`lv` (airspaces), `ad` (aerodrome), `weather`; a new key opens fresh (scrolled to the top, everything folded), the same key
redraws and keeps the scroll and what the pilot unfolded: a `<details data-keep="name">` open before the rewrite is open
after it (SOG-0804; « Aussi ici » is `also`, the « n more » of a space's card `more:<space>`); `build(w, h, el)` returns HTML
(written only if changed) or draws into `el`. The key of the list of a point is the point (its list and its « Aussi ici »),
never the space whose card is open: a line tapped is a state of the same content.

### 7.5 The map follows, once

While a finger drags the sheet, and while it glides, the map box changes size and **nothing is redrawn or resized**: the
MapLibre canvas and the overlay keep their bitmap, the strip the box shows when it grows has the map style's background
colour (`--mp-base`). When the size has stopped (the end of the glide, a rotation, a pane resized, full screen) the sheet's
`onSettle` runs `mapSize()`, sizes the overlay, sets the map's bottom inset (`setBottomInset`: the part of the box the sheet
covers, so MapLibre's controls stay above it), frames the route again if the user has not moved the map, and redraws the
profile and the cut. One `ResizeObserver` (the root, the map box, the sheet's body, the profile frame) only calls
`sheet.settle()`.

### 7.6 Inside the sheet

- **At the default position the body holds the drawing alone**, at its exact height (§ 8.5, § 9).
- **Expanded**: the drawing filling what the strip under the profile (two lines, § 8.4, no room without a cursor) and the notes
  leave. With notes, the expanded sheet is the default one plus what the full head adds to the bare one plus the notes box
  (219 + 16 + 66 = 301 px at 390): the profile keeps its default height and the notes sit right under it, never above half the
  view, the drawing keeping 94 px at least; without notes, half the view (§ 7.1). The ergonomist, 24 and 29 Dec 2026, K3301.
- **The Notes button** (`note` icon and the frame's accent dot, in the row of the chips after « i »), present only when there are
  notes, named « Notes : n »: a tap expands the sheet (pressed while expanded), a second one gives back the default position — the
  grip toggles default ↔ collapsed only, and a drag that nothing announces is not a way to reach content (K3300).
- **The notes** (5.5 lines of `--sog-size-xs` at most, no ceiling with the block of the absent base; each note a direct child of the box,
  `f-scroll-hint f-snap-y`: the box says it scrolls and stops on a whole note, K3302), in this order: the progress line of a started
  flight (§ 13.2); what is missing (the base's state § 4, a mission's notes, a cycle different from aerodb's); what is
  only information (plain background, terrain unavailable). A note that must be seen at once is also a notification. Expanded, a
  visible line (`--sog-border`) sets the notes apart from the body that scrolls, under every view (the ergonomist, 14 Dec 2026).
- Other contents scroll in the body (`overscroll-behavior: contain`).
- The sheet is absent when there is neither profile nor content.

### 7.7 Closing

✕, Escape, and for the airspaces list a tap on an empty spot of the map; a drag or the wheel on the map leave a content
open; the aerodrome's content stays until ✕, Escape or another aerodrome (the drawing of the aerodromes touched stays: § 16). Nothing scrolls the page.

## 8. The vertical profile (`profile.js`, `window.MapsProfile`)

### 8.1 Cut

`SiaProfile.build` (copy of the studio's code): 100 to 800 samples along the route; terrain is the highest point on the
line and 1 km either side; airspaces crossed are the sample intervals inside their rings (cost, SOG-0063: a sample is tested against a
ring only inside the ring's bounding box, computed once; the intervals are kept from one build to the next — the cut is built twice, without
then with the relief, and they do not depend on it —; the loop yields to the event loop every 12 ms; noreg D116). A ring is read as soon as
its contour cuts the box of the route (± 0.5° of latitude, ± 0.7° of longitude) or contains it (SOG-0800, BUGS's method, the same in
`shared/carto/vertical_profile.js`: its bounding box first, then a side entering the box, Liang-Barsky, else the box inside the ring;
a ring across the antimeridian keeps the old rule, a vertex in the box), never only when one of its vertices lies in the box (a big
space around a short route was missing; noreg F395). **Airspaces**: those of the route
profile's types along the route (2 NM boxes, leg by leg), without the floor and ceiling filter, without
`surfaceToCeiling` spaces; only those the planned trajectory enters are kept (all of them without a trajectory); limits
relative to the ground are raised by the terrain of each sample.

### 8.2 Trajectory

- The cut follows the **flown path** (§ 5, Procedures): the route and the chosen procedures, so its length is the path's, its
  axis marks and its cursor are on it, and the points of the procedures draw the line without being named under it.
- **One altitude along the route, computed once** (SOG-0927, `frame/DECISIONS.md`, 12 Dec 2026): with fuel's **`profile.path`
  [{ nm, ft }]** (the vertical path of the quote — climb, cruise and its steps, descent, the procedures' constraints —, written by
  fuel with every quote, with or without procedures; a record
  last written by the map's Edit mode (`by: 'maps'`; the frame's `by: 'frame'` for the live position does not count) or a path that does not cover the cut's length to 3 NM or 3 % is stale and ignored): that path is
  drawn, the altitude of each sample read by the frame's `verticalAt` (the map passes it to `MapsProfile.build` as `altAt`); TOC, the
  transitions and TOD are `profile.marks`, never read back on the polyline. A record of the quote written before the path (`tocNm`
  / `todNm`, no `profile.path`): the same path, rebuilt by the frame (`flightVertical` of `frame/lib/flight_path.js`, the one
  `altitudeAt` reads for the winds of the route), with its marks. For a flight of fuel `SiaProfile` computes no trajectory of its
  own: the points' levels are not handed to it.
- **Constraint steps**: at each flown point that carries an altitude constraint, a bar at that altitude on the profile, an arrow
  up (at or above), an arrow down (at or below), a dot (exactly) or a vertical bar (between two altitudes), the constraint written
  beside it in the AIP notation when 40 px are free; the legend says what is drawn.
- Otherwise (no quote and no `tocNm` / `todNm`, a record written by the map, a mission): `SiaProfile`'s own plan, with the points' levels, at fuel's rates
  if given, else 1,000 ft/min at 140 kt up and 800 ft/min at 160 kt down; TOC and TOD are the ends of its cruise.

#### The vertical path: where it comes from, what is missing, its transitions (SOG-0006, SOG-0008, SOG-0002; user, 4–5 Nov 2026)

- **Drawn as soon as a level exists.** With the cruise level (`level.ft`, or a point's altitude) the path is drawn, from the best
  source there is, said in `prof.planSource`: `path` (fuel's `profile.path`), `rates` (the
  aircraft's `climbFpm / climbKt / descentFpm / descentKt`), `default` (1,000 ft/min at 140 kt up, 800 ft/min at 160 kt down).
  **What is missing is said** in the sheet's notes: without a level, « Vertical path not drawn: no cruise level » with a button to
  Fuel; on the standard rates, « Vertical path estimated: climb and descent at standard rates (the aircraft's performance is not
  read from Fuel) ». **TOC and TOD say when they are estimated** (the user, 23 Dec 2026): while `prof.planSource` is not `path`
  (`MapsProfile.planEstimated(prof)`, the one decision) the labels carry « ≈ » — « TOC ≈ 62 NM » on the profile (U+202F after the sign),
  « ≈ TOC » on the map (the sign BEFORE what is approximate; no distance written there); from fuel's path none (case K2797). The sentence above still speaks only of
  the standard rates: the aircraft's rates (`rates`) are estimated too and have no sentence. A write of the record that changes only fuel's rates, `tocNm` or `todNm` redraws the profile (they are part of
  the route's signature, `sigOf`): the profile used to keep the path of the previous performance.
- **Transitions, one list for the profile and the map.** `plan.steps` [{ s, alt, kind }]: each point where the regime changes — the
  end of a climb or descent (`reach`, the altitude reached), the start of the next (`leave`). On fuel's path they are its
  `profile.marks` (a `step` gives its start, `leave` at the level left, and its end, `reach` at the level reached); on a plan
  `SiaProfile` computed alone they are read from its altitude by sample, except TOC and TOD (which keep theirs, within 1.2 % of
  the route). The profile draws them as small hollow diamonds on the
  path; the map draws the same at the same distances (`planMarks`, `drawPlanOnMap`), a `reach` named by its level (« FL100 »,
  « 5000 ft », the label asked in the pass at the route rank, key `plan:step:n`), a `leave` by its symbol only. The contract with
  fuel is the record's `profile.path` [{ nm, ft }] and `profile.marks` (INTEGRATION § 4). Noreg D106, D42, F435 (the TOC and TOD of
  the cut are the quote's).
- **Height at the cursor** (SOG-0002): the line under the profile reads « planned FL… · relief … ft AMSL · height above ground … ft »:
  the planned altitude is AMSL, the relief (Terrarium, in feet) is AMSL, and the height is their difference, written with its
  unit (`TX.agl`; negative if the path went below the relief — what the data say is shown, not hidden). Noreg D105.

#### Airways and unregulated classes on the cut (SOG-0001; user, 4–5 Nov 2026)

- **Airways on the profile.** Each leg of the flown path whose two points are the ends of an airway segment (same identifiers,
  same positions within 0.02°, either direction; the airway read from aerodb for the corridor, `A.airways`) is a block of that
  airway: type `AWY`, class E by convention, the segment's floor and ceiling (`FL065`, `4500 ft AMSL`, `UNL`), named by the
  airway alone (« UN460 »); neighbouring legs of the same airway with the same limits are one block (`airwayBlocks`,
  `profile.js`). A leg flown as a direct (`DCT`) is not an airway leg. No airway block on a mission map. **A segment has a block
  only if both its levels are read** (SOG-0815; `MapsRender.awLevel`: missing, not a number or 0 is not read): a level not read is
  neither the surface nor unlimited, and the block would draw a height the base does not give. Noreg D366.
- **The most restrictive space wins at each abscissa** (a rule, not a list): the airway is cut out of the abscissae where a space
  of a higher class than E (A, B, C, D) or a zone R, P, D (valued as a class C) covers it vertically — the cut shows that space, not
  the airway; a class F or G space covers nothing, a class E one neither. The covering spaces are all those of the route, before
  the trajectory sorts them. Noreg D102.
- **Class E, F and G in a light fill.** A space of an unregulated class is drawn at a 5 % fill with a thin 35 % outline, never as
  a block that looks like a volume to respect; its label is asked at the lowest rank of the profile's pass (`PROFILE_RANK`: plan,
  constraint, level, zone, **awy**, obstacle, fix, **zoneLow**), after the labels of the regulated spaces and of the airways, one
  per space. Noreg D103.
- **« Ceiling deduced »**: aerodb caps a class E space under the floor of class A (US, CA: 18 000 ft) and marks it `capped:
  'classA'` (its E5 at FL600 is read `17999 ft AMSL`). The airspace card (a touch on the map) writes « plafond déduit (classe A
  au-dessus de FL180) » (four languages) after the limits and in the row's tooltip; the profile does not. The rule holds for the
  zones rebuilt with the parser version 21 (aerodb's own state line says so when an older zone is read).

### 8.3 Terrain unavailable

Offline, or the first tile refused: no terrain; the MORA of each 1° cell crossed (`aerodb.mora`) is drawn as a dashed
brown step line, and the notes say so.

**Nothing awaited holds the profile back** (Simplification, 31 Oct 2026, after D86 / D87): `buildProfile` builds the profile
first with nothing to wait for — no relief tile, no MORA read — and draws it (`showProf`, the one writer of `S.prof`; « Relief
unavailable » in the notes while nothing has arrived, `S.terrainPending`); then it builds it again with the relief, or failing it
the cells' MORA, and that one replaces the first when it comes, if neither the flight nor a newer building has changed in
between (`S.profRun`). The second building is a whole one, not the relief alone added: the airspaces' ASFC floors and ceilings
follow the relief, so the crossings change with it.

### 8.4 Drawing and cursor

- `SiaProfile.draw`: axes in ft / FL, airspace bands and labels, terrain, points with their distances, trajectory with
  TOC / TOD and the cruise level; scale 0.78 under 500 px. Labels use `strictLabels`: the airspaces the trajectory enters
  first (then the widest), each label against its own band only, never over another label, TOC / TOD or the bottom 18 px;
  a label without room is not drawn and counts in "+n" at the top right. The label of an airspace is the name of the list
  (SOG-0813: `SiaAero.typed`, « R 98 TEST », « TMA NANTES 4 », every family; an airway keeps its name, never « AWY »). The map's
  label of a zone (`zoneTitle`, `lib/aero_symbols.js`) follows the same family rule: with abbreviated names (`zoneAbbrev`) a type
  drops, except for the family « Zones D / R / P » (`LAYER_GROUPS.asDrp`), whose type stays (« R 98 TEST », « NANTES 4 »; noreg
  D364). It is never
  wider than its box; a box too narrow cuts in this order (the cut rule of SOG-0792: what is read elsewhere goes first): 1. the type
  drops (the bare name, « NANTES 4 »); 2. except the family of « Zones D / R / P » (`SiaAero.LAYER_GROUPS.asDrp`), whose letter stays
  and whose name is cut (« R 98… »: the letter says prohibited, restricted or danger, the colour alone does not); 3. then
  (SOG-0790) a name too long is cut by « … » at that width (a short text, a number « 61 », as it is; the whole name stays in the
  tooltip and the line under the plot); airways, SID and STAR keep their width (SOG-0760 d). The CHOSEN space (`select`) has no
  label in the plot: its band names it, its thick outline designates it. Then the distance ticks of its own axis at the
  bottom, the airway points and beacons within 3 NM of the route (small triangle and id, at least 30 px apart, skipped
  where a label of a higher rank sits: the profile's collision pass, § 3), and the cursor on its own canvas (a vertical line and a dot at the planned
  altitude, `--sog-accent`).
- **Fit to the body**: the canvas is drawn at the body's exact height, the x axis always visible, nothing to scroll; level
  labels thin first (one in two under 160 px, one in four under 110 px, never two closer than 13 px, grid lines with them),
  the foot shrinks to one row when the points do not overlap (under 200 px), the airways' extra points go under a 90 px
  plot.
- **Common cursor**: a finger or the mouse on the profile sets the distance; a tap on the map within 32 px of the route
  sets it to the nearest sample; a drag on the weather cut too (§ 9). The map shows it as a blue ring.
- **The strip** (expanded only): distance (NM) · planned altitude · terrain or MORA · the airspaces under the cursor (type,
  name, limits, highest first), or "outside the airspaces shown"; empty without a cursor, and then it takes no room (the profile
  has it: no blank between the profile and the notes, the ergonomist, 29 Dec 2026).
- **Tooltip of the profile**: the airspaces crossed at the cursor, two lines, 5 s after the finger is lifted; its lines wrap, never cut.
  A space chosen on the profile (`.mp-spsel`) is not said again (SOG-0790): the tooltip names only the OTHER spaces of the point, there
  is none when no other is there. In every state the tooltip stays in the plot, right of the vertical axis and above the ground line and its
  distance marks (the marks of the axes stay readable), on an opaque background (`--sog-surface`): the line of the profile never crosses its text.
  Its lines are all in normal weight: their order (the order of entry along the route) says nothing a bold would.
- **API**: `build(points, { levelFt, profile, airspaces, elevation, mora })`, `draw(ctx, cut, { W, H, scale, window })` →
  geometry, `xOf(geo, s)`, `sOf(geo, x)`, `at(cut, s)`, `posAt(cut, s)`, `nearest(cut, toC, x, y, maxPx)`; distances in
  metres, altitudes in feet.

### 8.5 Window on the distance axis

`draw(…, { window: { from, to } })` in NM (none: the whole flight). Only that part is drawn; the vertical axis refits to
what is visible: the top follows the highest of relief, obstacles, airspaces' floors, trajectory and points' levels in the
window (margin 1,500 ft, rounded up to 1,000 ft, at least 2,500 ft), the bottom rises under the lowest visible relief and
trajectory when both are above 2,500 ft; distance marks take a round step (1, 2, 5, 10, 20, 25, 50, 100… NM) keeping two of
them 40 px apart; what lies outside is not drawn, bands, terrain and trajectory are clipped. `geo.drawn` and `geo.taken`
say what was drawn; `geo.w0`, `geo.w1` (metres) and `geo.zoomed` say the window, and `xOf` / `sOf` read them; `at`,
`project`, `nearest`, `posAt` work along the route and do not depend on the window.

### 8.6 The gesture

`lib/axis_window.js`, written once for the profile and the cut: two fingers pinch to zoom around their middle and slide to
move the window (at least 5 NM visible, never outside the flight); two fingers that slide TOGETHER move it without zooming: the
gesture is read once per frame (both fingers' moves in) and classified at its first 10 px — the fingers' distance changed more
than their centre moved is a pinch, otherwise a slide whose span is held, until the distance changes by 30 % (SOG-0910, E102); a double tap or double click goes back to the whole
flight; **one finger is never taken**: it is the reading cursor. On a screen: the wheel zooms around the pointer — Ctrl + wheel
always (a trackpad pinch too), the wheel alone when the profile's container does not scroll (the sheet, the map: the wheel would be
lost there; amended 5 Nov 2026, SOG-0005, by the ergonomics session), and stays the page's when the profile moves with a page that
scrolls — not when it sits in a sticky or fixed pane (Fuel's side pane beside its form: the page scrolls beside it, not under it, so the
wheel zooms there too; reopened 6 Nov 2026 by the user's report, SOG-0005); a horizontal wheel moves the tight window; a mouse drag moves the window when it is tight (whole, the drag is the cursor's), a click
places the cursor; **Shift + drag** (whole or tight window; rule 20 amended 6 Nov 2026, decision 1.7) traces a rectangle of distances, shown
as a band over the plot while dragging and zoomed at the release (at least 5 NM), the plain drag keeping its meaning and the double
click being the way back; a Shift + click without a drag does nothing (the weather cut zooms at the release, without the band). Disarmed in Edit mode and while another content is open. A finger left after a pinch does not move the
cursor until all fingers are up.
- **One window per route** for the profile and the cut (two helpers, one per container, handing each other the window;
  the profile's is the source); kept for the life of the page with the route's signature (the points' ids and
  positions), reset when the points differ, never stored. The profile and the cut each refit their own height (two
  drawings, two data): their vertical scales may differ.
- The head shows the text button **"Whole flight"** (four languages; 28 px with a 44 px zone in the bare head, 44 px in
  the titled one) only while the window is tight and a drawing is shown; it resets the window. A sheet drag neither changes
  the window nor redraws under the finger.

### 8.7 The navigation plan (SOG-0928, `nav_view.js`, case D414)

- **Where** (the ergonomist, 13 Dec 2026, on D86): a **view of the sheet**, by the fourth chip « Plan de navigation » (§ 7.3), with the
  same switch as the weather (`keep.view`, the life of the page, never on the device). The plan has the whole body, with the heights of a
  drawing. At the default position nothing scrolls: three legs at 1280, two whole and the third begun at 390; expanded, the body
  scrolls by the weather cut's rule, the same CSS rule (the ergonomist, 14 Dec 2026). Its title is the sheet's (« Plan de navigation · … »). The profile expanded is unchanged (D86).
- **What**: the list Fuel writes in the flight, `quote.nav` (`modules/fuel/nav_plan.js`, fuel SPEC « Navigation plan »). The Map
  computes nothing: no wind read again, no second TAS, no time of its own; without the list nothing is drawn.
- **How** (mockup 6, the user's « bon pour moi », 13 Dec 2026; the values first, the ergonomist, 14 Dec 2026: the reserves above the
  table, the fact line under it, before the legend, at every width): typed lines (`frame/lib/typed_lines.js`) instead of a
  sub-title — a fact when the wind is known; the « wind unknown » reserve and the IAS fact otherwise; a reserve when the declination
  is unknown (the column is then « Cap vrai », never an estimate). A `.f-table`: « Vers », « Cap mag. », « Vi », « Temps » first,
  large and bold; the TOC and the TOD are lines of the plan, the name in italics, muted, with its level on the same line (« TOC · FL270 »),
  written by `level()` (state.js), the function of the sheet's title and of the profile: the level is written once per screen, one way
  (the ergonomist, 14 Dec 2026). Under each line at 390,
  one muted line « Rv · Rm · Vv · Vs · cumul »; when the block is 600 px wide or more, these are columns on the right in a second
  style and each leg is one line. A missing IAS reads « — »; its reason (the speed that made the time) is a reserve line under the
  first line of its phase. The legend is a `.f-dl`. With the wind known, a reserve « Montée et descente : vent non appliqué aux temps ni
  à la vitesse sol. » (`navPhaseWind`) is the first of the lines under the table, before the fact line: the wind corrects the heading,
  but the quote's timetable applies it in the cruise only; above the table stay only the reserves that change the reading of the
  heading (the ergonomist, 14 Dec 2026). The model's sheet of the wind in the climb and the descent will remove it.
- **The chain** (`quote.nav` is a file read by another module, so it has its case): D414 opens Fuel on the flight, which computes its
  quote and writes the plan (`modules/fuel/nav_plan.js`), then opens the Map on the flight as Fuel wrote it; the Map holds the plan
  unchanged and each line shown is a line of that plan (the values pinned once).
- **No true airspeed** (the ergonomist, 14 Dec 2026; D433): the plan stays — each leg its distance and track, times, speeds and running
  total « — » — and the cause is said ONCE, as the first reserve line, by Fuel's common phrase (`modules/fuel/sheet_gaps.js` `sayRaw`
  from `quote.nav.missing`: « Temps indisponibles : la fiche « … » n'a pas de « Croisière · TAS (kt) ». ») with « Compléter la fiche »
  as its gesture — not when the follow-up unfolded beside says it (`S.followGap`; the open view is redrawn when that changes): the cause
  is never written twice on one screen; the « wind unknown » line is not said (it speaks of a ground speed equal to a TAS there is not).
  Without a speed the heading is not computed: where the right-hand columns are not on screen (under 600 px) the track (true, or magnetic
  when the declination is known) takes the heading's column (« Rv » / « Rm »), so the line visible at 390 keeps a true value; from 600 px
  « Rv » has its own column and the heading's keeps its title and its dashes — a column changes sense only when the value has no other
  place (the ergonomist, 14 Dec 2026). The follow-up
  (`follow.js`) has no default speed any more: without a real ground speed nor the plan's, its line gives the next point, its distance
  and the track (« NEPIX 62 NM → 125° »), no time, and unfolded, the same phrase under the next point; the descent « — ». « Prévu au
  point » shows a fuel only for a flight with a quote (`quote.block`): `progress.fuelRemainingKg` is written by Fuel from the quote
  (block − burnt) and a value left from before is no forecast, « — ».

## 9. The weather cross-section

- Drawn by atmosphere's pure renderer `drawSection` (INTEGRATION § 8) against the flight's level, at the body's exact
  size (`minHeight: 0`, no padding, no box of its own), with the shared cursor and the shared window. The data come from the
  frame's weather layer `ctx.weather` (frame INTEGRATION § 14): what is already kept for this flight (same route points, level,
  model and days) first, else read by the pilot's click (see « One action »); the map never calls Open-Meteo itself and writes no weather file. Departure time: `started.at` if
  started, else `planned_at`, else now.
- Atmosphere's files are loaded at the first "Weather" (`meta.lazy`), not at mount; the model is computed once per flight
  and passed.
- A drag on the cut moves the common cursor like the profile (pointer events with capture, one redraw per animation
  frame, `geo.nmOf`; `touch-action: none` on its body); a tap places the cursor and opens nothing.
- Redrawn when the sheet settles, the design or the night tone changes, the cursor or the window moves, the flight changes.
- **Legend**: `sectionLegend({ kind: 'cut', layers, strips, cloudRgb, t })` with the `layers` passed to the drawing
  (`WX_LAYERS`) and the `strips` the drawing returned (`geo.strips`, `geo.layers`); each row's SVG placed as is
  (`.mp-lg-svg`, `data-key`).
- **One action, « Route weather »** (SOG-0139, 9 Nov): the chip and the sheet are named by what the pilot wants, « Route weather »
  (not « Weather cross-section »). The kept forecast is tried first (cache only); without one, the **click** reads it (`ctx.weather.grid`,
  not cache only: the store asks only for what is missing) and the cut is drawn as soon as the data are in. Once read, the name
  says the model chosen by the route's middle and the run's hour in UTC: « Route weather · AROME 12 h » (chip title and bare handle); a run of more than 12 hours says its age in words (SOG-0715, `wx_run.js`: « AROME, run du 29/11 à 12 h UTC (il y a 28 h) », the age by `fmtDur` of the suite).
  There is no separate « show » button. From a path that is not a click (sheet reopened on the weather view) nothing is read by
  itself: the panel shows the one action (`data-wxget`, « Route weather »). A refused reading (offline, daily limit, other) says why in
  its own line with « Try again » and the link to `#atmosphere`; atmosphere's files not loadable (offline, never cached): one muted
  line says so. Noreg D122.
  **The gesture never leaves the pilot guessing** (SOG-0139 refused, 10 Nov): from the tap the sheet says « Reading the route weather… »
  with the seconds elapsed (`.mp-wxel`, written once a second only when it changes) and the chip is busy (`aria-busy`); further taps while
  it reads do not start another reading (`S.wxRun`: ten taps = one reading); the heavy computation yields to the browser (`pause`)
  after the data are in. The reading stops at 20 s (`WX_DEADLINE_MS`; the store is told through `stale` to stop waiting for the
  per-minute limit, `onWait` says « resuming in n s »). The end is always said: the cut, or the reason with « Try again » — offline,
  daily limit, over 20 s, the HTTP status, an empty answer, or (no « Try again », it would not help) a flight without a cruise level or
  with fewer than two points. Noreg D137.

## 10. Airspaces at a point

- **The sheet of a space is a view of the profile tab, not of Layers** (SOG-0185): its title (« n spaces at this point ») and its cross stay in the sheet's line, the chips of the drawing
  stay beside them with the **profile chip pressed** (the Layers icon is not), and the profile chip closes the sheet (back to the profile). The sheet's body is built once, with the size it
  keeps: if the body had no size when it was first built it is built again at once, in the same frame, never replaced a few hundred ms later; the card is written only if it changes.
  Between the tap and the rest the map is redrawn four times at most. Noreg D146.

- **Opening**: a tap or a click on the map, when no barb nor airway box is under the finger (an airspace label does not
  count), opens the list in the sheet if at least one airspace is there (`MapsRender.airspacesAround(list, lat, lon,
  data.flat)`); another tap replaces it; ✕, Escape or a tap on an empty spot close it.
- **Title**: "1 airspace at this point" / "n airspaces at this point", n after the `surfaceToCeiling` filter.
- **Order**: `sortAirspacesTopDown`: ceiling descending (UNL first), then floor descending (ASFC counted from 0), then the
  name; an unreadable ceiling is ranked as if the ceiling were its floor, after the known ceilings of the same value; an
  unreadable floor counts as 0. Number 1 is the highest, at the top of the list and in the leftmost column.
- **The stack stays in view** (SOG-0163, refused twice; ergonomics' decision 10 Nov): the content is `.mp-lv-wrap` = the stack (`.mp-lv-stack`, sticky
  at the top of the body) and `.mp-lv-side` (the list, « Aussi ici », the card). Wide (body ≥ 400 px — SOG-0307 refused: « la liste des espaces, qui devait être à droite du graphique, est maintenant à nouveau en bas »; a narrow window and a phone included): the stack on the left, the list beside it, and the card too from 440 px; under 440 px a card that is open goes under (the stack on top, 96–150 px, the list and the card under it, as the phone always did), under 400 px (a phone in portrait) everything is under, the body scrolling under the sticky stack, which a rule cuts from it (1 px in the design's `--sog-border`, always there, no shadow; SOG-0790, only in this column layout `data-wide="0"`: side by side nothing passes under the graph)
  (the card's top is scrolled to just under it, `showIn`; never `scrollIntoView`; never past the top of the chosen row, which stays whole under the
  stack — a card taller than the room is read by scrolling, SOG-0803, noreg D359). The chosen space's block is highlighted (`.mp-lv-sel`) and a **tap
  on a block** chooses that space (the card changes, never closed). The scale is **framed on the stack's limits**: from the ground when a floor is under
  3 000 ft, else from the lowest floor (a TRA FL195 | UNL is not drawn on 19 500 ft of empty scale); at least 2 000 ft high; « UNL » above. The pile of a
  sheet opened from the profile is the one at the tapped block (`S.selList`), not the one under the cursor when the « Sheet » button is reached
  (the mouse moves the cursor on the way). Noreg D139.
- **The graph** (`levelsHtml(list, w, h)`, scale 1): altitude axis (framed as above; formerly from SFC to the highest finite ceiling) with a nice step,
  "UNL" above (66,000 ft and more counted as UNL); one numbered column per airspace from floor to ceiling, coloured by type
  as in the profile, ASFC counted from 0; an unreadable ceiling (or one under the floor) is a dotted column from the floor
  to the top marked "?", never the UNL column. Columns are 14 px at least, 22 px at most; the graph takes the width its
  columns ask for, at most 60 % of the body, except when the 14 px floor needs more (the floor wins). It stays at the top
  while the list scrolls.
- **The list**: one entry per airspace, "1 · TMA NANTES 4 · FL055 → FL065 · D" (the pair of the sheet, `siaPair`; a space without
  written type, « OTHER »: « classe D », `spClass`, never « D » alone, read « danger area »; the same in the tooltips and the label of the chosen space: one writer,
  `MapsRender.shownClass(a, classWord)`, beside `shownType`), at 0.95 of the body size; when the line is
  too short the entry takes two lines (the name, then the levels and the class under it). The name is NEVER cut (SOG-0799: what
  tells two spaces apart is at its end, « TMA BORDEAUX 3 » / « 4 »): it is written whole while it fits its column, the levels go under it
  before any cut, and a name wider than its column goes to the line whole and balanced (`text-wrap: balance`: lines of near
  widths, never its last sign alone on the second) — never « … » in the list; never more columns than
  lines (noreg D361). A name keeps at least 8
  characters by wrapping, never by narrowing the graph; when 8 characters do not fit beside the graph the list goes under
  it at full width. Activation and information in the tooltip.
- **"Aussi ici"**: every space on the point that `surfaceToCeiling` leaves out is named, never drawn (never an R, D or P since
  SOG-0801: they are lines of the list): after the list a
  folded `<details class="f-card mp-lv-also">`, a 44 px `summary` "Aussi ici (n)" (n names, four languages), the names in a
  muted paragraph separated by " · " — "TYPE NAME" as the base gives it, the type not repeated when the name starts with
  it ("FIR PARIS", not "FIR FIR PARIS"), once per name, FIR, UIR, SIV first then by name. Read in `data.flat`, so an
  unticked family does not hide it; folded at every write; absent when empty; absent on a mission map (no `data.flat`).
- **Hover bubble** (mouse, screen, on an airspace label only): the label's space, then the others under the pointer, at
  most three lines, ending with a muted line "Aussi ici : FIR PARIS · SIV POITIERS" (without the hovered space); no SIV /
  FIR among the named spaces; not added to a touch.

- **The sheet of a space** (SOG-0163, 10 Nov): a tap on a row of the list above, or on a space's block in the profile (`click` on the
  profile, in two gestures: a first tap **chooses** the block whose limits hold the touched altitude, the narrowest first — highlighted, its name and limits and a « Sheet » button in a band (`.mp-spsel`, SOG-0790: a line of its own in the profile's card, between
  the toolbar and the plot, present only when a space is chosen; the name wraps, never « … »; « Sheet » on the right, 44 px under a
  finger; the plot does not move: `sheetFit` adds the band's height to the sheet, which grows upward and the map yields — at the
  sheet's greatest height, half of the view, the map keeps its half and the plot yields that line; the map resized by the module
  does not close the profile's tooltip, `hideTips(true)`; the strip under the profile is hidden unless the sheet is expanded) — and a second tap on the chosen block, or the button, opens the list of the spaces crossed at the cursor; a tap outside any block chooses nothing; the profile is never replaced without an explicit gesture), opens
  under the chart `spaceCardHtml(a)` (`lv.js`) — a click, not a hover: no hover on a finger, and conditions run to several lines. Lines:
  name and type (a **P says « prohibited »**; a type code the base does not know, « OTHER » — a space published without kind, openAIP
  type 0, geojson reader 36 — is not written: « AQUITAINE 3 · espace aérien », and the same in the list of the point, the tooltips and the
  label of the profile: `MapsRender.shownType`, the one writer; the name with its type is written by `MapsRender.typed` alone — the
  type once, never « TMA TMA 6 TEST » when the name carries it, SOG-0794 — in the sheet, the list of the point, the title of a block of
  the stack, « Aussi ici » and the tooltips), limits and class, the activation published (`act`: AZBA, NOTAM; `azba`), the hours (`hours` /
  `sched`, when the base carries them: else no line: a field the record does not carry writes none, SOG-0462), AIP conditions and
  remarks (`rem` / `remarks`) as published, unit and frequency (`admin` · `info`), source and the base's cycle date (SOG-0789: « Source : » and AeroDB's `publisher`, closed list,
  openAIP: the qualifier in the label, « Source communautaire : openAIP » (SOG-0798, no parenthesis before the date); one sentence per language,
  `spSource` / `spCommunity` with `{p}`, the colon written by the language (« Source: SIA » in English); absent or outside the list « Source non nommée »;
  never `src`, a reader's family that can be a format); the three labelled lines are whole sentences too, `{v}` the value, the colon
  written by the language (SOG-0680, F404): `spLimits` « Limites : SFC → FL115 · classe D » / « Limits: … », `spActivity` « Activité
  publiée : H24 » / « Published activity: … », `spFreq` « Fréquence ou contact : 123.450 » / « Frequency or contact: … », and for R, D,
  TSA, TRA the frank line « actual activity not known: published hours only (neither NOTAM nor AZBA read) » (placed right after the activation,
  before the hours and remarks: AeroDB gives up to twelve lines of each, the frank line stays in the seven shown). Seven lines, then « n more »
  (`<details>`). The text of the base is bounded and stripped of markup. Today's SIA base carries `act`, `admin`, `info`, `azba`, `src` and
  no hours nor remarks (AeroDB, SOG-0163, reads what each source gives): the sheet shows what exists and says what does not. Noreg D131.

## 11. Tooltip

A light `.mp-tip` (class `mp-hover`: `--sog-chart-bg` at 65 %, `--sog-fg`, thin border, 11.5 px, three lines at most) in
the map box or the profile box. What is under the pointer, in this order: a wind barb, an airway box, an airspace label,
a beacon. A tap or click on one of these takes priority over placing the cursor on the route; on nothing it closes the
tooltip. It follows the pointer 12 px away (never under it, kept in the box) while on the target, stays 5 s at its last
place, gives way to the next one, closes with a tap elsewhere or a move of the map. The compatibility mouse events that
follow a touch are ignored (`sourceCapabilities.firesTouchEvents`, or within 1 s of a touch).

## 12. Editing the route on the map

Hidden for mission maps. The Edit toggle enters the mode; the mode's help (drag, « + », tap, levels) is a closed fold « How to » (`details.mp-howto`) at the top left of the map box, shown while the mode is open, never a notification (the user, 11 Nov 2026).
- **Moving a point**: a press within 22 px of a waypoint (not departure nor arrival) drags it; the press is caught before
  MapLibre (`pointerdown` in the capture phase, `mousedown` / `touchstart` / `touchmove` stopped while dragging), so the map
  does not pan; elsewhere the map pans. While dragging: rubber band from the previous to the next point, the anchor under
  the finger (navaid, aerodrome, airway point, RNAV point, VRP of the data read, within 20 px) ringed with its id. Released
  on it: the point takes its id and position and keeps its `alt_ft`; elsewhere a free point named by its ICAO coordinates
  (`icaoCoord`, "4530N00030E").
- **Points the mission imposes** (SOG-0193 L3): a point of `route.points` with `lock: 'mission'` (written by Fuel on a rendezvous, the
  target, a source; its name in the mission is `mission`) is not a handle: a press on it drags nothing (the map pans), `movePoint`
  and `removePoint` refuse it, its card says "set by the mission" instead of offering "Remove", and it is drawn as a filled
  square. The Map keeps `lock` and `mission` in what it writes (`commit` spreads the point) and never touches `route.locks`
  (Fuel's). A free point can still be added anywhere, even between two imposed points.
- **The X-Plane network of a zone without an official one** (the ergonomist, 29 Dec 2026; AeroDB's route `GET /__setup/xplane/net`, the list of the zones,
  then `?zone=aa`; case K3337): on the workstation only (`ctx.launcher`, null on a device of the local network: nothing asked), `xplane.js` asks the list once
  per visit and each zone that crosses the areas read for the official base (the view, or the corridor of the route) once per visit; kept in memory only,
  never written, exported nor published. Its VOR and NDB join the beacons, its FIX the RNAV points, its airways the airways, under the same boxes, marked
  `xp`: the same symbol as the official one of the same kind in the muted ink of the design (`--sog-muted`; `ink` of a beacon in `lib/aero_symbols.js`),
  the airways dotted; the sheet of a touched beacon or point and the bubble of an airway say « X-Plane · non officiel, à vérifier » (`TX.xpSource`), and
  Layers carries a legend line with the same words only while such a zone is read for the screen (`data-xp-lg`). Known limit: the light drawing of a
  gesture paints its airways in the airway ink until the gesture ends.
- **Points without a position** (SOG-0375: a named point read in X-Plane, `{ id, local: 'xplane' }`, its position does not leave with the flight): the Map does not draw them, count them in the distances, move them nor offer them a card; `rawPoints` leaves them out, and `commit` puts them back at the write (`withUnplaced`): each between the same neighbours (after the placed point that preceded it, else before the one that followed it, else at its rank), in their order, with all their fields; the route text still names them. A gesture never removes one, never gives it a position.
- **Adding**: the "+" button arms one insertion (pressed while armed, its hint in the fold), the next tap adds the anchor
  under the finger (else a free point) where it lengthens the route least, then disarms; a press held 500 ms without moving
  (8 px) does the same at once (the browser menu is suppressed in the mode). A simple tap never inserts: on a route point it
  opens its card, elsewhere the tooltip; the click that follows a drag is ignored.
- **The point's card** (in the map box): id, departure / arrival or the level held from it with "−" / "+" (FL10), "Remove"
  for a waypoint.
- **Levels**: a vertical drag on the profile (more than 6 px) sets the level held on the segment under the finger, in steps
  of 1,000 ft, shown as a dashed line with its level while dragging; a tap places the cursor as usual. The level applies
  from the point that opens the segment: on the first segment it is `level.ft`, elsewhere the point's `alt_ft`, removed when
  it equals the previous segment's level. In the mode the profile has `touch-action: none`.
- **Undo** restores the points and the flight level before the last gesture (20 kept, in memory).
- **Writing**: each gesture is shown at once; 400 ms after the last one the record is written through
  `frame/lib/current_flight.js` `merge`, on the latest version read, with `by: 'maps'` and a fresh `updated_at`. The module
  writes `level.ft` when the first segment's level changed, and **merges into `route`** (never replaces it):
  `route.points` (rounded to 1e-6°, wrapped to [-180, 180[), `route.text` from `textFromPoints(points, previousText,
  previousPoints)` of `frame/lib/route_text.js` (airways of unchanged segments kept, ICAO coordinates for a point without a
  usable name), `distanceNm`, `trackDeg`, `from: 'points'`, `manual: false`; the other keys of `route` are kept, with
  `procedures` kept as it is (it is Fuel's choice: the map never writes it nor removes it; Fuel sets to "none" the side whose
  aerodrome no longer matches at its next write, and every reader checks the aerodrome), `wind` removed from the points that moved,
  `via` / `awy` kept on the points left intact. The profile's level drag finds the segment under the finger by projecting the route's
  points on the cut (the cut follows the flown path, longer than the route). Nothing outside `route` and `level` is touched (`progress`, `quote`,
  `profile` are fuel's or the frame's). Fuel requotes on `by` ≠ `fuel`; until then the profile computes its own TOC and TOD.
  Without a trigram the record is `pilot/ANON/current_flight.json`, as for fuel: the frame keeps it on the device, sends
  nothing, and moves it under the trigram once one is set (frame SPEC § 3.5).

## 13. The flight in time: ETA, planned position, started flight

### 13.1 Derived values

The ETAs and the planned position are **derived**, never read from `progress`: `frame/lib/flight_time.js` provides
`etaOf(flight)` and `plannedPositionAt(flight, now)`, shared by every reader (the map, the frame's status block, Flights).
- Reference time: `started.at` when the flight is started (`started` not null and `started.at` set — never the presence of
  `progress`), else `planned_at`, else none (no ETA, no planned position).
- Times: the taxi (`quote.taxiMin`, written by fuel with `quote.legs`; 10 minutes without it), then `quote.legs` [{ id, min,
  origin }] (minutes from brake release at each point of the flown path, written by fuel with every quote; the map passes `{ path }`
  = the flown path to `etaOf` and `plannedPositionAt`, so the NM, the times, the planned position and the progress line are those of
  the route and its procedures); without `quote.legs`, minutes computed from the route: climb at `profile.climbKt` to `tocNm`,
  descent at `descentKt` from `todNm`, cruise over what is left of `quote.minutes` (one mean speed without a profile);
  without a quote, none.
- `etaOf` → `[{ id, at }]` (ISO UTC), none once the arrival is past for a flight not started.
- `plannedPositionAt` → `{ lat, lon, legIndex, nmFromDep, phase }` (`taxi` at the departure, then `climb`, `cruise`,
  `descent`, `arrived`), interpolated on the same times.

### 13.2 What the map shows

- **The follow-up** (SOG-0304, tranche a; the validated mock-up `maquette/suivi.html`; `follow.js`): for a started flight (not arrived, not a mission map), `.mp-follow` is a sibling of `.mp-box` in `.mp-main`: **under the map** on a phone (one line closed, the whole when open up to half of the map area less the half-handle of the folded sheet, `calc(50% - 28px)`, then it scrolls inside; SOG-0843 L1, D239), **a 340 px column to the right** from 1 000 px (the map shrinks; the `ResizeObserver` of the box redraws). Never on the map. Reads only what the Map already knows: the real position and its age (`progressState`), `etaOf`, the flown route (`flownPts`), the profile's TOD. Closed line: « {next point} {time} → {track after it}° » (time = distance / real ground speed, else the plan's on that leg, else 250 kt); open: NEXT POINT (« {id} · {t} ({d} NM) », « ensuite route {h}° vers {id} » — the track of the plan, never a heading (no wind, no drift; the ergonomist, 14 Dec 2026; case D435): `legRoute` takes the row of that leg in Fuel's plan (`quote.nav`, its point rows matching the flown points one for one), in the column the plan shows (magnetic when `magKnown`, else true); otherwise the rhumb line `rhumbCourse` (frame/lib/geo.js), the computation of the plan — no longer the initial bearing of the great circle (`trackOf`), which differed by about 1° (LUGEN → NEPIX: 122.5° against 123.8°)) and the band of three cells with two lines each: DESCENT (time, NM to the TOD, or « descending » and the altitude), PLANNED AT THE POINT (the plan's time at it, the fuel remaining now), SAFETY (tranche c: « — » for now). Without a real position the line adds « From the plan — GPS or network not enabled », **on its own line under the next point** (SOG-0906, D402: in the 340 px column it took the whole width, the next point was written one word per line). **On a phone (under 1 000 px; SOG-0363, the user's photo of 15 Nov)**: the follow-up **starts folded on one line**; the map keeps **at least half of the useful height** (the follow-up's line counts with the sheet: `sheetFit` subtracts it from the half); **one panel unfolded below the map at a time** — unfolding the follow-up folds the sheet to its handle, opening the sheet (`S.onSheetPos`) folds the follow-up to its line; the map's tools stay on the map; the drawing of the sheet (profile, cut) keeps **180 px** (the head and 184 px) or the sheet does not open (portrait only; landscape is the column). Refreshed with each progress read and every 15 s; one gesture: fold / open (`[data-follow-toggle]`). Tranche b: the control (range circle, « Contacté », the big ground button); tranche c: radio-navigation, the procedure link, the MORA of the leg.
- **« Direct vers… » and « Aides radio » in the follow-up** (SOG-0843 L1; the mock-up `maquette/vol_en_cours.html`, « Oui pour toute la maquette », 8 Dec 2026; case D376): under the band of the open follow-up, in this order, « Direct vers… » then « Aides radio » (L2 puts « Cartes du vol » between them). « Direct vers… » is ONE gesture: `#fuel?focus=direct` (with `&with=maps` as the other links of the Map), the panel of the direct of Fuel (SOG-0088) with its field ready; no second engine. « Aides radio » is the component of Fuel, `modules/fuel/aids.js`: the ILS (or LOC) of the chosen approach first (`ilsKindOf` on the approach record of `S.procs` or the chart chosen, `approachIls` on `aerodb.navaidsOf` of the arrival: ident, frequency, « ILS 31R », its aerodrome), then the five nearest VOR / DME / TACAN within 100 NM of the real position, else of the next point (`aidsAround` read once per tenth of a degree, approach and base; `nearestOf` sorted at each drawing): ident, frequency and kind, bearing (true, as the heading of the follow-up) and distance. The sentence says from where (« Les plus proches de votre position. » / « … du prochain point. ») and « Touchez une ligne pour la voir sur la carte. »; nothing in the base: Fuel's sentence. A hover with the mouse puts the point in evidence and leaving the row removes it; a tap puts it in evidence, brings the map to it (`S.userMoved`) and marks the row (`aria-pressed`, amber outline and background); a second tap removes it. The evidence is the one of a route point (`S.hlPoint`, `drawPointHl`): an aid of the route lights its point and legs, another one gets an amber ring and its ident (`S.hlAt`, `drawAidHl`). Targets of 44 px, 32 px with a mouse on the column.
- **« Cartes du vol » in the follow-up** (SOG-0843 L2; the mock-up `maquette/vol_en_cours.html`; case D380; `flight_charts.js`): between « Direct vers… » and « Aides radio », the title « Cartes du vol » and up to three folds, « Départ », « Arrivée », « Dégagement » (`route.altn`, not drawn when it is the arrival), each « {fold} {ICAO} · {number of rows} ». **One fold open**: the one of the phase — the departure until the top of climb (the profile's TOC brought onto the flown route; without a profile, while the next point is the first after the departure), the arrival afterwards; a tap on a fold opens it and closes the others, a tap on the open fold closes it; that choice holds for the phase in which it was made. **Rows, in this order** (the VAC first in every fold, the arrival included: the user, 8 Dec, « y compris vfr »): departure VAC, aerodrome chart (ADC), ground movement chart (GMC), parking chart (APDC), the chosen SID; arrival VAC, the chosen STAR, the chosen approach (or the approach chosen by its chart, the base's chart of the same name and runway), ADC, APDC; alternate VAC, ADC, APDC. **The addresses come from AeroDB only** (`chartUrl`: `{ icao, kind: 'VAC' | 'GMC' | 'APDC' }`, the runway `{ kind: 'RWY' }` for the ADC — its answer under `/Atlas-VAC/` is the VFR atlas' VAC of a terrain without ADC and makes the VAC row —, the record of each chosen procedure; `chartOnly` for an approach chosen by its chart), https only, never composed; the same address is not given twice. **A chart without an address has no row, a fold without a row is not drawn, the block without a fold either** (an empty base or index never breaks the panel). Each row: the published title — the title of `AeroDB.chartPages(icao)` (the index of the pages read on THIS workstation, through its launcher; refused when paired) when ONE title of a current page is linked to the chosen procedure or carries that kind — else the words of the mock-up (« Carte à vue (VAC) », « Carte d’aérodrome (ADC) », « Mouvements au sol (GMC) », « Stationnement (APDC) », « SID RWY 21 — LUGEN 1A », « STAR — NEPIX 2M », « Approche ILS RWY 31R »); the title is the link to the original, in a new tab (SOG-0850: no « Carte » button; the form of the rows and the sub-folds of the other procedures: « The block of the charts, redrawn »). Read again when the terrains, the choices, the base or the language change. Targets of 44 px, 32 px with a mouse on the column.
- **The questions of the section, asked together** (SOG-0945, 18 Dec 2026; case K1894): `foldData` starts every question to AeroDB that does not depend on another at once (the pages of the index, the aerodrome, each kind, the chosen procedures, the state of the workstation, the cause of an unread aerodrome, every record), then reads the answers in the order of the rows. Measured with every answer delayed 300 ms: the rows at 3681 ms in 12 sequential rounds before, at 627 ms in 2 rounds after. A question started early and that fails is still said by the wait that reads it (D436), never an unhandled rejection.
- **The head at once, the body in one go** (SOG-0945, the ergonomist's decision of 18 Dec 2026; case K1902): at the touch, the card shows what precedes the « Cartes » section (the aerodrome, the lines of the choice of the flight, the circuit). From the section down (the section, the coverage line, the VFR content), everything appears together, in order, when the section and the coverage line have answered: nothing is ever inserted above content already drawn. Bound: 1 s (`WAIT_MS`, ad_charts.js): K1894 measures the section at 627 ms with every answer delayed 300 ms. Past 1 s the body appears without the section, which is inserted at its place when it comes (the jump stays only on a slow workstation). No wait when no section can come (no `aerodb.chartUrl`). No waiting word, no reserved place, no empty heading. On a phone the sheet still rises once per pinned aerodrome, when the section appears: one movement with the body. A late answer of the card (the section, the end of the wait) refreshes it only while it is still the content shown (`S.dkey` = `ad:{icao}`): a content opened meanwhile (« Sol », another aerodrome) stays — the rule of `ground.js` (cases D113, D115, D374, red on the first delivery).
- **No circuit line painted then taken away** (Optimisation, 19 Dec 2026, LFRS: « non lu » painted at 40–65 ms, removed at 520–570 ms, the body up 20–26 px; case K2054): while the line of the traffic circuit may still change — the found tracks (`foundWaiting`) or one of the reads `circuitLine` asks at the pin (the hands read, the written circuit, the state of the charts, the thresholds, the state of the VAC on this workstation, the extracted circuits) not answered — the head does not show it (`circuitWaiting`, vfr.js), and the card waits for them in the same bounded wait (K1902 at 1280: the hands answering after the body moved the VFR content 20 px); the line comes with the body. Never after a click (`circuitsForget`): the card already painted does not fold back to its head. The bound is WAIT_MS (1 s, the measure of K1894; the circuit reads of LFRS answer at 518–567 ms). On a slower workstation, when a read still waits as the body comes, the place of the line is reserved, empty, two lines high (`circSlot`, `.mp-vfr-circslot`) until the next gesture (a pin), and the line is written in it at its answer: never « non lu » painted then taken away (case K2057). **The reserved place never stays empty** (LFRS, the ergonomist, 20 Dec 2026: « une place réservée qui reste vide sans un mot est un refus muet, interdit »; Optimisation's copy: the circuits answer `not-read`, the found tracks `none`, the place empty in 2 trials of 6; case K2114, on the real trial launcher): every read the line waits for re-reads the card at its answer, whatever it says, while the place is reserved (`circuits.js` `cardAnswered`: before, an answer that changed nothing re-read nothing, and the last one left the place empty); a read that has not answered `CIRC_SLOT_MS` (4 s) after the place appeared is no longer waited for (`circLate`; the threshold: the longest answer measured, 567 ms on LFRS, and AeroDB's re-asks of a busy launcher, 1.75 s at most — 4 s is more than twice that): the line is written with what did answer, the sentence by what is KNOWN (the ergonomist, 20 Dec 2026): the circuits question asked of the launcher and not answered — « Tracés de la VAC : pas reçus du lanceur. » (`foundCause.launcher`), never « non lu », a fact the card does not know, and no button (the question is asked again by itself every 15 s); answered `not-read`, or a line that says nothing — the existing « Tour de piste non lu pour ce terrain. Consultez la VAC. » (`circuitSlotLine`, the end a link on the VAC when its address is known); the other states keep their sentences. An answer after the 4 s writes the line again IN the place, nothing moves. Asking the launcher to read the circuits of that one VAC at the opening of the card waits for the user's word (the ergonomist, 20 Dec 2026): nothing of it is coded. The ergonomist, 19 Dec 2026, accepts « la place vide de deux lignes », and its limit: « une cause avec son bouton dépasse et pousse le contenu, mais c'est un état d'échec, rare, qui amène un geste ».
- **A touch reads the VAC** (the user, 20 Dec 2026: « Oui, ainsi que ses procédures »; the ergonomist's table of the same day, VAC part; case K2191): a touch or a click on THIS aerodrome (`pinAd(…, touch)`: a tap on the map, on one of its reporting points, its sheet chosen in the search) — never a hover, never a card coming back — reads its VAC when the launcher answers its circuits « not read » and the index of the pages knows its sha256 (`circuits.js` `vacAutoRead`): ONE `chartsRetry({ sha256, auto: true })`, once per aerodrome and per file in the page session; a busy launcher is not an answer (the next touch asks again, never a timer); nothing offline or without a launcher. A VAC never read has no sha256 on the page: it waits for AeroDB to serve it on the `unread` rows. The automatic read gives no sign of progress, so nothing is said while it waits: the card stays as it was, its gestures active; at its answer the card reads its circuits again in place (`circuitsForget`) and says what the launcher then says, with the existing words. No notification.
- **A section that fails is not silent** (the relay, 14 Dec 2026; case D436): when the « Cartes » section of an aerodrome card cannot be read (`ad_charts.js`, any exception while it is built), the section is left out and the exception goes to the console (« Maps: the « Cartes » section of the aerodrome card could not be read »), never swallowed by an empty catch.
- **The heliport charts (VACH)** (SOG-0843, the ergonomist's split of 14 December 2026; AeroDB 643816c95; case D434): a row « VACH » right after the VAC in every fold (departure, arrival, alternate, and the aerodrome card), its address asked to AeroDB like the others (`chartUrl({ icao, kind: 'VACH' })`; no address, no row). Its name is the **published title** of its page — the one title of the current VACH pages read from the page (`titleFrom: 'page'`, `vachTitle`) — never a file name (« AD-3.<code> », « AD-2.<code> »), else the words of its kind « Carte à vue hélicoptères (VACH) ». « Superposer » for each calibrated page, the VAC way (`overlaysOf`); a page without graticule is not calibrated and offers nothing; a VACH read on this workstation without any calibrated page says « VACH non superposable : son calage automatique a échoué. », once (`data-cause="vach"`). No trace is drawn from a VACH: `tracesSanitize` (circuits.js) leaves aside a trace whose `chart` is `VACH`, a guard of its own beside AeroDB's (which reads no circuit from them). A heliport has its folds: the codes of « Cartes du vol » are those of the shared field (`isCode`, four signs or five for a heliport such as LF418), no longer four signs only. The card of a heliport has its « Cartes » section too (`ad_charts.js`: three or four signs, or `isCode`; case D437).
- **The column at 1280 runs the module's height** (SOG-0843 L2; D380): from 1 000 px, with the follow-up shown (`.mp-has-follow`), the root is a grid of two columns, `.mp-main` `display: contents`: the map and, under it, the sheet (profile, contents) on the left, the follow-up column on the right over both rows — the profile open no longer cuts it. Not in landscape (`html.f-land`: the frame makes the sheet a column on the right there) nor on the tuning page.
- **A phone turned (844 × 390), flight started** (SOG-0843, the ergonomist's choice (b) of 9 Dec; case D381): no second column. In landscape (`html.f-land`) the follow-up is the content **at rest** of the sheet that the frame already sets as a column on the right (its widths `--f-sheet-side`, wider at a touch of its handle; nothing new in `frame/design/primitives.css`): `landSync()` (sheet_view.js) moves `.mp-follow` under the sheet's head line, and back beside the map in portrait (at each drawing of the follow-up and when the screen turns). At rest the head has no title and no chip pressed, the profile is not drawn, there is no « × »; the follow-up is open (not the phone's one line). What opened the sheet takes the column while it is read — Layers, the card of a touched object, the profile or the weather by their chip — the follow-up is away (`.mp-fl-away`) and « × » (or Échap for the profile) gives the column back to the flight; one thing at a time. Without a started flight, and in portrait, nothing changes.
- **The instruments line and the age of the position** (SOG-0843, the mock-up `vol_en_cours.html`; case D382), at every size and in the sheet's column of a phone turned: under the three tiles and before « Direct vers… », Fuel's component (`modules/fuel/instruments.js`, SOG-0048), one only — ground speed, IAS (X-Plane only), track flown (deduced from two positions for Little Navmap, IVAO and VATSIM; « — » under 5 kt), altitude (`level()`: FL above the transition), « — » for a value that is not there; then the source and the age of the fix (the source alone under 10 s, then in seconds, then in minutes). No fix from the source: no line. No fix for 2 min: the four values at « — » and « Position perdue depuis {n} min. ». Speeds in kt (the Map's unit). Its box `[data-follow-inst]` is rewritten alone, at each fix (`ctx.live.watch`) and every 5 s; the rest of the follow-up is not redrawn for it; it is never announced (outside any `aria-live`). Not on the phone's one line at rest.
- **A chart of an earlier cycle in « Cartes du vol »** (SOG-0843, the ergonomist of 9 Dec; the mock-up `vol_en_cours_perime_390.png`; case D383): it is SHOWN, never removed without a word, marked after its title « périmé · cycle du 29/10/2026 » (the word of the outdated procedures, `procStale`; « périmé » alone when the cycle is not known; the meaning in its tooltip). Each address is asked with its cycle, `chartUrl(proc, { detail: true })` → `{ url, cycle, outdated }` (AeroDB 0fd8d4a19: the cycle of the file the address comes from — for a VAC of the atlas, the atlas'), read within its bounds: a cycle outside `AAAA-MM-JJ` is absent, « périmé » only for `outdated === true`. An answer as a string (a base before it) is the address without a cycle: nothing is marked. The approach chosen by its chart (`chartOnly`) has no cycle: not marked. The laid chart carries the same « périmé » in its chip (below).
- **« Carte VAC pas encore sur ce poste »** (SOG-0851, SOG-0903 lot 2; the word of 21 Dec 2026, LFRN, K2230; cases D387, D388, D386) — per aerodrome, at the head of its own content (the fold of « Cartes du vol », the section « Cartes » of the aerodrome card: `termBody`), when the state of the charts of this workstation says it has no VAC here (`AeroDB.chartsLocal()`: `state: 'ok'` and the aerodrome not in `vacAt`, or `vac === 0` when `vacAt` is not said) AND the aerodrome has a VAC row to open: « : ouvrez-la, le lanceur la garde. », plural (« ouvrez-en une ») with several VAC rows, « ; ou téléchargez-les toutes dans Données. » only while no VAC at all is on the workstation. It goes as soon as one of its VACs is opened in this session (the line of the chart then speaks); `vacAt` absent with `vac` > 0 or null, another state or a failure: nothing is said, never guessed. A VAC that is here, read and not calibrated, says its cause at the foot of the aerodrome (« VAC non superposable : son calage automatique a échoué. ») and its row no longer says « pas encore calée »: one reason. It is said ONCE for the VAC, never per page, and only while no page of it is calibrated: a calibrated page has its row and its « Superposer », the others say nothing. The VAC of an aerodrome whose file lists none comes from the index of the pages read on this workstation (`chartUrl`, AeroDB b1c348f2b). An index title of the exact form « AD-2.<OACI> » (the name of the atlas file) is not a title: the row keeps the words of its kind, « Carte à vue (VAC) »; a readable title of the index is taken as is (`indexTitle`).
- **The line of an opened chart** (SOG-0903 lot 2, 14 December 2026; case K1709): while nothing can be overlaid, a row whose chart was opened says « gardée sur ce poste, calage en cours » (the launcher reads it in the background; the block asks `AeroDB.chartPages` every 3 s, two minutes at most, then reads itself again and offers « Superposer » when there is a calage), « gardée sur ce poste : calée à la prochaine mise à jour dans Données » (the launcher cannot read it now) or « gardée sur ce poste, non calée » (read without a calage, or kept in the capped cache only; « non calée » since 17 December 2026: such a chart waits for nothing from the launcher).
  - **Read again on every visit** (the relay, 17 December 2026, on the user's other workstation: LFRN; case K1881): « gardée sur ce poste » is the state of the INDEX of the workstation — a row whose chart has a page of the index (by its file, `filePages`) is kept (`keptOf`, `r.here`, computed each time the block is read). The answer of the launcher to a click of this session (`S.chKept`: « calage en cours », « à la prochaine lecture ») only bridges the time until the index carries the chart. Coming back to the page says it again; nothing is counted twice.
  - **« Cartes pas encore lues. » only when none is read** (the ergonomist, 17 December 2026; AeroDB ef36bf2188; case K1891): the line of the aerodrome is said only when NO chart of it is in the index of the workstation. As soon as one is, the line is silent and each chart still to read says it on its own row, by its name in `chartsLocal().unreadAt` (the mark « gardée sur ce poste, calage en cours », `keptOf` 'reading': the launcher asks again while an opened chart stays unread, AeroDB 003465e611); the causes of the approaches, SID and STAR are then said by the existing mechanism. A chart that no reading took (`unreadable`) opens by its title, without « Superposer », mark or line of cause — only when the index does not carry it: a page of the index or a calibrated sheet makes it a READ chart, whatever `unreadable` says (the user, 18 December 2026, essai-train-22; case K1896). « Lecture des cartes de ce poste en cours. » stays at the aerodrome. The names are text of a third party: compared with the name of the file, never written.
  - **The cause of each page, from the index** (the ergonomist, 17 December 2026; AeroDB b4b62cc3d9, f32aa1d4b4; case K1892): each page of `chartPages` that nothing lays carries `cause`, the closed list and the rule of the queue of Maintenance › Cartes (one table, no rule of the Map by kind of row). A read chart whose page carries it says its cause whatever the kind of its row (VAC, ADC, APDC, GMC as well as the procedures): `no-auto` → `flCauseNoAuto`; `bad` (the calage judged false, AeroDB f32aa1d4b4: the page stays, georef null) → `flCauseBad` « {s} non superposable : son calage a été jugé faux. Calez-la à la main dans {link}. », true for a verdict of the user as for a delivered one, never saying who judged; any other → `flCauseNoCal`; the cause alone, never the mark beside it (one reason). The sentence names the kind of the chart (`sigOf`: IAC for an approach, otherwise its kind — « ADC non superposable… »), and the foot of a group names every kind that shares the cause once (« Cartes ADC, APDC non superposables… »), « jugé faux » included. The VAC and the VACH keep their cause on the line of the aerodrome (`calWhy`), the rows of the other kinds on the row; a chart judged false never says « pas encore sur ce poste : ouvrez-la ». A page `not-a-map` (georef null) is never a sheet: it is silent as soon as another page of the chart is a plan; a chart whose pages are all set aside says « gardée sur ce poste » alone (`flChartKeptOnly`), no « non calée », no line of cause. An index without the field (an older AeroDB) keeps the mark « gardée sur ce poste, non calée ».
- **The click on a chart's title** (SOG-0903; case D423): `openTap` (flight_charts.js, called by the panel of the flight and the aerodrome card) lets Ctrl, Shift, Alt, Meta and the middle button follow the link, calls `AeroDB.openChart(href, { wait, title })` with the words « Préparation de la carte… » and takes the click only when it answers a promise; `null` (no launcher, paired, not https, window refused) leaves the link to run. A chart the launcher kept in this session and that offers no « Superposer » says « gardée sur ce poste, pas encore calée » under its title (`data-chart-kept`), once (lot 2: the states of the bullet « The line of an opened chart »). The line of an absent VAC is never shown on a device paired to another one's launcher, whose cause stays the one of the card (« Les cartes se superposent seulement sur le poste du lanceur. », D393).
  - **Kept, never « not yet » again** (the ergonomist, 21 Dec 2026, LFRN; case K2230, on the real trial launcher): once the launcher has answered that it
    KEEPS the chart (`kept` or `reading` in `S.chKept`), its row never again says « pas encore sur ce poste » (`causeOf` drops the cause `absent`). Without a
    reading announced (the launcher had already read it), « gardée sur ce poste, non calée » (the rule of 19 Dec, K2106), then the state read by the watch of the
    row (`watchIndex`), started against what the card SHOWS (`shownSig`) — a chart read since the card was drawn is already in the index when the click is
    answered; that watch looks at once, then every 3 s (the ergonomist, 21 Dec 2026: no « non calée » for 3 s over a chart calibrated). A refusal, no answer in 12 s, or `no-room` (no place to keep it): nothing is kept, the original opens on its host, the row keeps « pas encore sur ce
    poste ». The word of a chart not kept is « pas encore sur ce poste » (not yet on this workstation, noch nicht auf diesem Rechner, aún no en este
    equipo) on every row, foot and VAC line; « original absent de ce poste » (an original lost when it is laid) keeps « absent ».
- **« Superposer »: a chart of the flight laid over the Map** (SOG-0843 lot 4, `chart_overlay.js`; the mock-up `vol_en_cours.html`; the conditions of the ergonomist and of Sécurisation, `SOG-0843_lot3_conditions.md`; case D384). In a row of « Cartes du vol », beside « Carte », only for a page the index read on THIS workstation gives as calibrated (`AeroDB.chartPages`: a procedure by its `procedures[id].overlay`; a VAC, ADC, GMC or APDC by the ONE current page of that kind with the full frame of its calage — `frame: 'bl'`, `box`, four `corners` in their bounds — and its size `bytes`, at most 32 MB) and where `AeroDB.chartOriginal` exists; paired, without an index, without a frame or a size: no button (« Carte » stays; never a refusal at the touch). One chart laid at a time: another replaces it; its row says « Retirer ». The chip shows at once at the top left of the map: its title starts with what tells the chart apart, the aerodrome and the kind (« LFRS · VAC », « LFRS · SID »; an approach: « IAC »), whole, then the chart's name, which the ellipsis eats; then what tells the SHEET apart, never cut (the ergonomist, 23 Dec 2026; case K2753): a sheet label has TWO parts, WHAT it is (the chip: aerodrome · kind · name, the name of a procedure being its DESIGNATION, of any kind (`flight_charts.js` `desigOf`, ONE rule: when the row title is only OUR words around its fields, `wordsOf`, the title without the kind word we put there — « RNP RWY 05 », « RWY 21 — LUGEN 1A », « NEPIX 2M »; `sheetParts` `short`): the chip never says the kind twice (« LFXC · SID · RWY 21 — LUGEN 1A »); a title read from the publisher (index, VACH) is never trimmed; the row: the whole name) and WHICH sheet (« page n · plan du terrain »), from ONE function, `sheetParts` (`lead`, `tail`; `sheetTitle` joins them); ONE markup, `sheetLabelHtml`, on the chip and on the row (the ergonomist, 23 Dec 2026, second round; cases K2753, K2752): one line when both fit, else the second part moves WHOLE to the next line (`.mp-sn`, flex-wrap, no measure in JS: the height is set at the pilot's gesture, nothing jumps after); the ellipsis, a last resort, eats the first part only, on the chip the aerodrome and the kind first, the designation last (the runway is never lost); the « · » between them sits in the left margin of the second part and is hidden when it starts a line, silent for a screen reader (`aria-hidden`); a VAC (VACH) whose title is only the words of its kind does not repeat them: « LFXC · VAC · page 2 », « LFXC · VAC » for a VAC of one sheet; the other kinds keep their name, which IS what tells them apart (« LFXC · IAC · Approche RNP RWY 05 », then « page 2 · plan du terrain »); « périmé » for a page of an earlier cycle and « calage automatique, à vérifier » for an automatic calage — a VAC, an approach, a SID or a STAR by its graduations alike — a SID and a STAR calibrated by themselves (AeroDB, since 16 Dec 2026) lay by the path of the VAC, with this reserve (the ergonomist, 23 Dec 2026, « si calage auto dispo, on inclus »; case K2475) (`reserveOf`, from AeroDB's `calageState` `state: 'automatic'`, else the `origin` of the calage; never computed otherwise by the Map; case D431)). **The mark IS the link to that chart** (SOG-0961, the ergonomist, 18 Dec 2026, at the user's word « pas de lien direct … vers la calibration (calage) de carte »; case K1964): « calage automatique, à vérifier » opens Maintenance › Cartes on THIS chart (its sha256 and page; the sheet of a plan: `&drawing=plan`), not a word more on the chip, a 44 px touch target (`--sog-touch`) without changing its drawing, in the same tab; the bare text where Cartes cannot be reached: without a launcher on this workstation, or from a paired device (`ctx.launcherState()` 'none' or 'lan'), at any level — the launcher makes Cartes useful (the workstation's charts, the calage gesture), and the address of Maintenance opens at any level. ONE function builds the link for the whole Map, `charts_link.js` (`chartsHref`, `chartsReach`, `chartsAnchor`): the mark, the lines of cause of the charts that do not overlay (`flight_charts.js`) and of the found tracks not drawn (`circuits.js`, on the plan sheet `uncalibrated` designates). The address is the one Cartes reads (`modules/data/planches.js` `wantOf`, agreed with Cartes on 18 Dec 2026): `?app=maintenance#data?view=planches&icao=…&sha=…&page=…&drawing=plan`, page 1 not written, a malformed value not written; never a path, a file name nor a calage. Back from Maintenance: the camera and the view come back (`view_state.js`), the chart laid does not yet (SOG-0966); what the published points confirm (`confirmed` of the page) is a fact for the page « Planches », never said on the Map; no reserve for a native or hand calage; an approach published only as a chart (`chartOnly`) offers « Superposer » by the key `overlay` AeroDB gives with it, looked up in the index, and laying an approach leaves the view where it is, as for a VAC (SOG-0967; case D431: laid far away, the note offers « Voir », which frames it), under the title when room lacks, on one line together when they fit; « × ». The chip ends before the first button of the map on its height. The view never jumps by itself: a chart laid at least partly on the screen, nothing more; laid wholly off it, the floating note « Carte posée hors de l'écran. » with « Voir »; « Voir », or a touch on the chip's title, brings the view onto the whole chart — a move of the pilot (`S.userMoved`: the Map no longer comes back on the flight by itself); taking the chart away withdraws the note (case D385). The original: `AeroDB.chartOriginal(sha256, page, { signal })` → an ArrayBuffer given as is to pdf.js (`getDocument({ data, isEvalSupported: false, enableScripting: false, enableXfa: false, disableAutoFetch, disableStream, disableRange, useSystemFonts: false })`, `shared/vendor/pdfjs/` 4.10.38 loaded on demand, its worker of the same origin, annotations not drawn); no copy is kept (no service worker, no IndexedDB): only the cropped drawing, while it is laid. The page is drawn within 16 Mpx; the frame of the index is put on the canvas by `viewport.convertToViewportPoint` (rotation, crop box, UserUnit), that part is cropped and placed on the map by its four corners, each corner of the drawing receiving the corner of the index that falls there — a MapLibre `canvas` source and its raster layer at the opacity of the slider (above the base, under the route and the marks drawn by the Map), laid again on a new style. `busy` is « not now »: asked again (1, 2, 4, then every 8 s) while the chip is there; `aborted` after « Retirer » is ignored; the chip is taken away on a failure, and « Superposer » stays offered (never greyed out). Three failures, three sentences (the ergonomist, 19 Dec 2026; case K2101): (1) the original absent from this workstation (`not-on-disk`, `unknown`, `hash-mismatch`: the file gone, unknown to the index, or changed since it was read) is first fetched again AT ONCE, once per « Superposer » (SOG-0999, the user, 31 Dec 2026, LF304; case K3659): the row says « original absent de ce poste : reprise en cours… » without link nor button (`S.layRefetch`), the launcher keeps the chart by the path of a touched chart (`AeroDB.keepChart`, the prepare of `openChart` without a tab), the original is read again ONCE and laid; a fetch that fails, an AeroDB without `keepChart`, or an original still absent after it, says on the row « original absent de ce poste et pas repris : ouvrez la carte sur le site de l’éditeur », « ouvrez la carte » being the link of the chart (through `AeroDB.openChart`, the launcher keeps it again) — never a second fetch, never a loop; no note, the line goes when the chart is reopened or laid again (`S.layFail`); (2b) the launcher not answering (`unavailable`, or an exception of the read): the frame's note read at its source, `ctx.sayLauncher('down', { retry })` (« Le lanceur du poste ne répond pas : relancez-le, puis réessayez. », « Réessayer »; ONE note for several failures); « Réessayer », the launcher found again, lays the LAST chart that failed so, with no other gesture, if no chart was laid meanwhile (`S.layWant`; case K2104); the 403 of the guards (`refused`) is not this case; (2) any other refusal (`refused` included), bytes that are not a PDF, a page pdf.js cannot draw: « Carte illisible : elle n'est pas superposée. » (a note of the frame). Since 21 December 2026 the background never refuses a chart read: the Map paints it on its own canvas (`put`, `laid_split.js`), a change of style does not lose it (the wait for a style, `STYLE_WAIT_MS` and `layRestore`, is gone; cases K2101, K2102). The transit view of the mission maps (RTBA + air refuelling) is not touched.
  - **Laying or taking away a chart never moves the camera** (SOG-0967, the user, woyczek/flight_planner#1, 18 Dec 2026: « Ne pas recentrer la carte (zoom surtout) si on clique sur « afficher en transparence » / « ne plus afficher en transparence ». Ça nuit à l’ergonomie. »; case K1965): « Superposer », « Retirer », another chart laid in place of the first: centre and zoom as the pilot left them. The framing on laying (the ergonomist, 14 December 2026, D417) is withdrawn. Framing is the pilot's gesture: « Voir » (the chip's title, `layGo`; the floating note « Carte posée hors de l’écran. » when the chart lies wholly off the screen) fits the view on the plate with 30 px, plus the banner's height at the top and the sheet's at the bottom, each side bounded to 40 % of the map (`framePad`, `chart_overlay.js`).
  - **The opacity slider of the laid chart** (the user and the ergonomist, 16 December 2026; case K1856): the second line of the chip, always visible while a chart is laid (the Map of a mission too), is the common slider of the calibration, `frame/lib/opacity_slider.js` (no twin in maps): no written word, « Opacité de la carte » for a screen reader (`TX.layOpacity`), 10 to 100 % by 5, 100 % at first on the Map (`MAP_START`, chart_overlay.js — the ergonomist, 21 December 2026, case K2240: the chart sits between the base and the pilot; 55 % before, `START_OPACITY`, which Maintenance › Cartes keeps: a tool of calibration). The value set is kept on THIS device for the charts laid next (`cache/maps/ui.json` `opacity`, the file of the layer settings, never synchronised; `layOpacity()` reads it, a value out of bounds is the start). A gesture on the slider stays on the slider: it does not move the map and triggers neither « Voir » nor « × »; the title line of the chip is rewritten on a change, the slider never. At 390 the track is 44 px high and as wide as the chip; `chipFit` counts the whole height of the chip. The chip being taller, a plate whose north edge falls behind its second line is framed (the rule above).
  - **Over the base, under the pilot** (the user, through the relay, 21 December 2026: « La transparence des cartes posées actuellement les rend illisibles … La carte est plus importante que les données topographiques et cartographiques d'aerodb, mais moins que les données du pilote »; the ergonomist's rule; cases K2240, K2241): UNDER the chart what a chart draws itself or replaces — the background, the relief, the grid, the contours, the ground, the airspaces and their names, the airways, the beacons, the aerodromes (symbols, runway bands, numbers, names, the grey threshold vectors), the reporting points, the tracks, heads, hand arrows and labels read on the VACs, AAR, the NAT tracks published, the MORA grid, the towns, the pelican sites, the band of the online controllers; OVER it what a chart cannot say — the route, its procedures, the great circle, the directs, their names and labels, TOC and TOD, the vector and number of the flight's runway, the alternate, the itineraries and alternates proposed by Fuel, the winds, the bubbles of the online controllers, the mission (zones, points), the progress and the live mark of the aircraft, the point highlighted, Édition, the pin of the search, the veil of « Choisir sur la carte ». Outside the frame of the chart nothing changes, the order included: the signs and texts of the base painted after the route (D, 20 December 2026) and the ground stay over the route there. The mechanism (`laid_split.js`), only while a chart is laid: the canvas of the base (`S.under`), that of the chart (`S.chartCv`, its opacity a CSS style: the slider repaints nothing), that of the pilot (`S.canvas`), in that order of the page; ONE context (`switcher`) paints the layers of each class on its canvas (render.js `PILOT`, `LATE_BASE`; draw.js `sp.to`), and the late signs and texts of the base on both at once (`tee`), the base's clipped to the inside of the chart's quad, the pilot's to its outside; one pass of collision. The chart is painted by the Map in two triangles, each its own affine map (MapLibre's drawing of a raster quad), at each full drawing and each image of a gesture; during a gesture the copies of the last image carry the base and the pilot (no light drawing: it paints one canvas). Without a chart: one canvas, as before. Maintenance › Cartes keeps its layer of MapLibre (`layCanvas`).
  - **A tap on a laid chart** (the ergonomist, 21 December 2026): nothing changes — the chart is a picture, the base stays what a tap or a hover takes: a tap on the « N » of a VAC takes the reporting point of the base under it, and the tooltip or the sheet names what was taken (the way to choose a point on the laid chart). The edge, accepted: a chart badly calibrated makes a tap take another object than the one seen; the name shown says it.
  - **Under the window of the mission** (the ergonomist, 16 December 2026; case K1860): on the Map of a mission, a chart is laid from the sheet of an aerodrome found by the search (« Fiche du terrain », then « Superposer »). The chip of the laid chart, then the chip of the consulted procedure under it, begin 6 px under the window of the mission (`chipsTop`, chart_overlay.js, called when a chip or the window is drawn again): placed at the top they were covered by it, and « Voir », « × » and the slider could not be touched. The window folded (« – ») or absent, the chips are at the top of the map again.
  - **The window folded to its title line** (the ergonomist, 16 December 2026; case K1861): at a narrow screen ONLY (760 px and less, the threshold of the frame), laying a chart folds the window of the mission to its title line (its title, « + » which gives the whole window back, « − », « × »); taking the chart away gives the window the state it had before. Folded by the pilot (« − »), absent or asking its question of abandon, the window does not move; a gesture of the pilot on it (« + », « − ») gives it back to them, and taking the chart away then does not touch it. On a large screen nothing moves. chart_overlay.js asks the window to be drawn again through `S.mbarRefill` (bannerFill), without importing mission_view.js.
  - **A chart the page sets aside** (the ergonomist and Sécurisation, 19 December 2026; AeroDB 90d90c03cd; case K2107): `chartPages` answers its page out of
    `pages` and one line in `setAside` (`{ sha256, page, title?, cause: 'refused-data' }`); the row of the chart whose file name is that `title` (used ONLY to attach the row, never
    shown) says « lecture échouée, données refusées » by keptState (`kept_charts.js`, the reason of `pdf_cause.js`; the long words in its title) with « Réessayer »
    (`AeroDB.chartsRetry({ sha256 })`: THIS chart, the sha256 of its `setAside` line — Sécurisation; a row that does not know its sha256 says « Lire les cartes »,
    `chartsRetry()`; then the index read again: `watchIndex`); the link stays, no « Superposer »; the other charts of the aerodrome stay served; no count of the set-aside
    pages at the level of the aerodrome, no floating note. A set-aside VAC: the line of the traffic circuit says it again, by keptState.

- **ETA** labels: "ETA 14:52Z" for each route point in a close view (300 px per degree and more), in the accent colour, a request
  of rank 5 of the collision pass (§ 3), after the aerodromes and navaids: under the point's name, else above the point, else on
  its left, then sliding along the point's legs, silent without room; departure and arrival add the device's local time, "ETA 16:10Z (18:10)". Shown for a
  started flight and for a dated one. Times come from `frame/lib/time.js` (`fmtZ`, `fmtZLocal`).
- **Started flight** (`started` set; fuel sets it back to null when the start is cancelled, Report when the report is saved):
  - **planned position**: hollow aircraft in the accent colour, turned to the route's track there, labelled "planned
    14:32Z"; on the ground at the departure while taxiing; on the profile a circle at the planned distance and altitude;
  - **actual position** (`progress.actual`, the frame's; one older than `started.at` is the previous flight's and is
    ignored, trail included): filled red aircraft turned to `trackDeg` (else the bearing from the previous position), the
    trail dotted: the frame's trail, the only source (`ctx.live.trail()`, `[lat, lon, altFt, s since started.at]`, the whole
    flight, frame/lib/trail.js; refactor R-M6), read again at each reading of the flight (a change of tab no longer loses it),
    joined to the actual position when it is newer than its last point; the Map keeps no position of its own (`S.trail` is
    derived at each reading); older than 2 minutes: greyed,
    "Position from n min ago"; the source labelled (`gps`, `network`, `ivao`, `vatsim`, `xplane` "X-Plane", `lnm` "Little
    Navmap"; any other value: no label); on the profile a filled dot at the actual distance and altitude;
  - **the live marker** (SOG-0753, `live_view.js`, `live_move.js`): while the Map is mounted it subscribes to `ctx.live.watch` and asks `ctx.live.want({ everyMs: 2000 })`
    (the frame gives 2 s only on the ground, at more than 2 kt, the page visible — `frame/lib/live_cadence.js`); each fix repaints a small `svg.mp-live` over the map (THE aeroplane of
    the written marker — `planePts(PLANE_R)` and `planeInk` of `flight_time.js`, the white edge of 6 px, the same size and ink, to 1 px (D351) — along the track, else the heading, and the trail: the last point of the frame's trail, then the fixes of the session, 120 at most) — never a full draw. A fix repaints
    only if the aircraft moved by 2 m or turned by 3° since the one drawn (`moved`): at rest nothing is written. While a live fix is shown the marker written in the flight
    (above) gives way; without a fix for 20 s it comes back; a map moved by the user repaints the svg at the new projection (`S.liveMove`, called by `draw.js`).
    The live points are not kept: after a reload the trail is the frame's again (10 s, 30 m).
  - **the progress line** (first of the notes): ahead or late in minutes and NM (both positions projected on the route;
    time at `actual.gsKt`, else the ground speed of the navigation plan at the planned point; without either, NM only — no 250 kt,
    the ergonomist, 14 Dec 2026, D433), cross-track distance and side, actual altitude against the planned one; without an
    actual position "GPS or network not enabled" (`[data-nopos]`) with a button that calls `ctx.live.enable()` (also said once by
    notification — unless that line is ON SCREEN when the notification would rise (`onScreen`, the sheet expanded): it already says
    it, with its gesture; the ergonomist, 22 Dec 2026, P2c, K2429);
  - **Follow** (overlay toggle, shown only while started): keeps the map centred on the actual position at each update (a
    move of the module) — never changing the zoom; when the actual position and the planned one (the ghost, `drawProgress`) fit together in the view at the current zoom, with a margin
    (`FOLLOW_PAD`), the centre is THEIR MIDDLE, else the actual position, which always has priority (SOG-0633, `followCenter`); any move of the user stops it.
  - **Arrived** (`phase` `arrived`): route and actual trail kept, Follow hidden, the note "Arrived".
  - **Diverted** (`started.diverted` set): the diversion aerodrome marked as the arrival, a note says so; nothing else.

## 14. Tuning page and the airline's profiles

- **Address** `#maps?tune=1`, reached from Settings › Administration ("Map threshold tuning (administrator)") or by its
  address. The page scrolls (the root scrolls by itself, `overflow: auto`, grid from 1000 px), the map box is 52 vh, the
  sheet is locked.
- A panel beside the live map from 1000 px, above it otherwise, read only on a phone: the current zoom line ("Current zoom:
  6.01 · effective 4.85 (frame of 403 px on average) · 18 NM per cm of screen"), where the mode on screen takes its
  thresholds from (the airline's own, taken from another mode, or built-in), the six mode tabs, one line per key with a
  double slider "from … to …" (zoom 0 to 18, step ¼; 18 means no upper limit) labelled in zoom and NM per cm, the effective
  zoom marked on each slider, and in front of each line a "drawn" box: the Layers content's layer for that line in this
  mode (`LAYER_OF`: one box per airspace family — TMA / CTA / CTR share "TMA / CTR", R / D / P / TSA share "D / R / P" —,
  the three town sizes share "Towns"; airspace and airway names are their own layers); unticked, never drawn whatever the
  range, the sliders greyed. The map is redrawn at every move.
- Buttons: "Reset the boxes", "Reset the sliders", "Keep on this device" (`cache/maps/ui.json`), "Save for the airline"
  (`airline/map_profiles.json`: the thresholds in `profiles[mode].elements.zoom`, the boxes in `profiles[mode].layers`, for
  the mode on screen only). "Save for the airline" writes for every pilot: it is reserved to the Full level (`ctx.level`
  3, the level of the Administration card that leads here) and refused by the module itself below it, whatever the address
  that opened the page, with a notification that says why (four languages); "Keep on this device" works at every level.
- **`airline/map_profiles.json`** (record merge, the newest `updated_at` wins):
  `{ schema: 1, updated_at, by, edge: { show }, profiles: { auto, low, high, vfr, topo, cam } }`; `profiles[mode]` is a
  display profile in the studio's `profile_def` format (`base`, `layers`, `cities`, `population`, `zones`, `zoneList`,
  `zoneMode`, `corridorNm`, `elements`), complete or partial: what it carries replaces the built-in profile's fields, its
  `elements` (and `elements.zoom`, key by key) are merged into the built-in ones. Extensions: `elements.zoom`,
  `elements.vfrDensity`, `hillshade`, `elements.fixes`, `elements.awLabels`. Written also by the V2 studio ("Save for the
  app", a partial profile). Followed with `watch`: the map takes a change at once.

## 15. Mission maps (`mission.js`, `window.MapsMission`)

- **What the pilot may see of a mission with drawers** (SOG-0448 / SOG-0459, 18 Nov; `pilot.js`): the Map never draws the whole file. `loadMission` reads the mission file, then
  `pilotRoot(root, opened, mine)` takes out of the parsed YAML what `pilotView` (`frame/lib/mission.js`, FORMAT_MISSION.md § 4 bis) hides — the places (turning points, rendezvous), the zones
  and the target that only a closed drawer cites (the places the Map accepts under V2 aliases — `waypoints`, `points`, `rdv`, `points_tournants`, `turningPoints`, or under `mission:` — are handed to the reader as its own `turning_points` / `rendezvous`, so it judges them too) — and `MapsMission.parse` reads the rest (so the points, the zones, the framing of the maps and the route all come from the visible part;
  nothing says a closed drawer exists, nothing counts it). The rule is the reader's: this file writes none. The inputs: the drawers open on the device, from
  `cache/missions/open_<ID>.json` (written by « Mission assignment », read through `readOpen` of `modules/missions/drawers.js`: another mission, a document that is not mine, a day old,
  future-dated or malformed → closed; no document → closed). While the Map is open, `pilotStart` watches `cache/missions/` (and reads once at the start of the watch): when the document of the shown
  mission changes, the mission is read again and drawn with the places of the drawer. A mission without a drawer is read as before (the same object). **The limit, said**: the document says what the
  mission's sheet computed last; with the sheet closed, a drawer whose hour passes stays closed on the Map until the sheet is back (too little shown, never too much). Noreg D263 (the filter, pure),
  D267 (the Map, closed → open → not mine).
- **A flight that names a mission stays in the flight view** (SOG-0193 L1, 10 Nov, V3 § 10.47; it replaces the next item's « opens on that mission »): `S.missionId` comes from the address only;
  `flight.mission` sets `S.missionAside` (`deriveMission`, `loadAside`): the flight's route, profile, layers, weather, procedures and Édition are untouched, and the mission is drawn over the flight view
  (`aside` of the renderer: zones in a light tint with their name, the points with a role), with its window (title, id, family, « The mission's map » → `#maps?mission=<ID>`) and its legend rows. Noreg D153.
- **The mission of the flight, no address** (SOG-0137, 9 Nov): without `mission=` the Map reads `flight.mission` (written by « Prepare this
  flight ») and opens on that mission exactly as `#maps?mission=<ID>` does (`S.missionId`, `deriveMission`); `#maps?flight=1` (the banner's
  cross, or the flight chosen in Layers) keeps the flight and its layers; a started flight, a mission the repository does not have, the
  choose mode and the tune mode leave the flight. **The banner** (`.mp-mbar`, top left of the map, clear of the buttons on the right): title,
  `ID · FAMILY` (the folder `missions/<n>_<FAMILY>/`), the provided map shown and, from two maps, their choice (seven at most), the **views of the mission map by family** (SOG-0300 T2, `viewsOf`: civil = commercial → `vfr`, `ifr`, `base`; military → `vfr`, `topo` (OpenTopoMap, no zone), `ifr`, `transit` (the CAM profile: RTBA, TSA / TRA / CBA, the very-low-level network, refuelling axes); rescue, search, customs (MEDEVAC, SAR, FIRE, LE, MARITIME…) → `vfr`, `topo`, `ifrlow`, `ifrhigh`; the map's own profile `yaml` first when it has one; the default « IFR » of a rescue family is `ifrlow`; a view the family does not list cannot be set; flights keep their own VFR view; noreg D219), a **dash « − »** (`data-mbmin`) that folds it and a cross
  to remove it. **SOG-0311**: a folded window opens again from a button of the map's column (`data-mp="mission"`, the clipboard, hidden while the window is open or no mission is in preparation; `S.mbarFold`);
  the **cross of a flight's window asks first, inside the window** (`askAbandon`, « Abandon the preparation of the mission {id}? »; « Keep the mission » highlighted and focused, « Abandon » second, **Escape keeps**; `ctx.ask` would have made Escape answer « no », i.e. abandon): refused, nothing changes; accepted, `leaveMission` writes the flight without its mission,
  category and locks **and without the points the mission imposed** (`lock` = `mission`, except the departure and the arrival, which only lose the mark; the route text is rebuilt from the points left), the pilot's own points stay.
  The cross of a mission map opened by its address (not a flight's window) leaves without a question: nothing is written. Noreg D210. **SOG-0312**: a flight that **gains** a mission while the Map is open (« Prepare this flight »,
  Fuel beside) is followed (`gainMission`, from `watchFlight`: the flight names a mission and none is aside), and the window is there **before the mission is read**, with its identifier and « Loading the mission… » (`loading` in `bannerFill`), then the selector. Noreg D211. **Legibility**: zones as a light flat tint (no hatching) with their name, points with their role after their name
  (« XXAA · departure », the roles ORIGIN, DESTINATION, TARGET, ALTERNATE, RDV), the legend (« i ») names each zone kind and each role
  drawn. Noreg D123.
- **Address** `#maps?mission=<ID>&map=<file>&zone=<id>`: without `map`, the mission's first map; without `mission`, the planned
  flight. `zone` (V3 § 10.45, SOG-0051; the mission sheet's « activate this zone » link) is the id of a zone of `mission.zones`, case and
  accents ignored: the view is that zone, its circle or the box of its polygon with the margin of the zone type (20 %, 5 km at least),
  on the map the address gives (the first one without `map`). With `&map=<file>` of the mission the map's own extent wins (it is a
  provided map already centred on the zone, at its scale); a `zone` the mission does not have changes nothing; `view=` still wins. The choosers are in the Layers content (§ 6.7); the Layers button is named "Map to show".
- **Missions**: listed from the data layer's tree (`list('missions/')`, nothing read to list them); only the chosen
  mission's YAML is read (policy `reference`), parsed with `frame/lib/js-yaml.min.js`, read again on `watch`.
- **Parsing** (`parseMissionYaml`, the studio's rules): points (origin, destination, target, alternate, turning points,
  rendezvous); zones (circle or polygon; kind search, exclusion or mission); `maps[]` (file, type, description, centre
  `centre_ref` or `center`, `bbox` / `range_km` / `width_km` / `height_km`, `view`, `profile`, `trace`; profile `off` left
  out); `vertical_profile` (route, cruise, rates).
- **Drawing fields written by the V2 studio**: `profile_def` (the full display profile, used as is), `resolved_bbox` (the
  extent drawn), `cycle` (AIRAC; a cycle different from aerodb's is said in the notes); in `vertical_profile`:
  `profile_def`, `cycle`, `route_points` [{ name, lat, lon, alt_ft }].
- **The mission named by the flight but not yet in the list** (SOG-0196): at the first load the repository's tree can arrive after the Map is mounted (`data.list('missions/')` is then empty); the Map
  remembers the mission the flight names (`S.missionWanted`) and watches `missions/`: when the list changes it looks again (`retryMission`) and, found, puts itself on the mission, window included, without a
  reload. In the double view as on the Map alone. Noreg D148.
- **The view of a mission map** (SOG-0171, ergonomics' decision after the user's reserve): a map opens in the view of its use. The
  YAML profile (`profile_def`, or `profile` naming a built-in one) comes first (view « yaml »). Else the **target, detail (detail_rdv)
  and zone** maps of a mission whose folder family is not commercial (SAR, MEDEVAC, FIRE, LE, ISR, COMBAT, MARITIME, AAR, AIRLIFT,
  COMMAND, … everything but COMMERCIAL / CIVIL) open in **VFR topo** — the Map's VFR profile (`vfr-detail` on the `liberty` base,
  relief, obstacles, VRP, VFR aerodromes, low spaces; `layers.js` `themeProfile('vfr')`); the **general** map and any map of a
  commercial mission keep the **flight's view** (VFR topo if the flight's mode is VFR or Topo, else IFR at the mission's level). The
  banner carries **« View »**: VFR topo / IFR / Base only (no aeronautical layer: the mission keeps its points, zones and path), plus
  « The map's own profile » when the YAML has one; the choice is kept per mission map on the device (`cache/maps/ui.json`, `mission`:
  `<mission>|<file>` → view, only when it differs from the use's view, 60 entries at most); removing the banner gives the flight's
  view (and its layers) back. Noreg D138. (Before: the built-in profile of the same id, else of the type: detail, target and rdv →
  `vfr-detail` on a base the styles did not know (plain), approach → `vfr-simple`, anything else → `ifr-simple`.) Approach maps with no
  YAML profile now follow the flight's view.
- **Without them**: the view above (the old built-in profiles by type are no longer used); extent from `view`, else `bbox`, else by type
  (general: points and zones, 12 % margin; zone: the zone, 20 %; detail 8 × 5 km; target 100 × 62 km; others 220 × 140 km;
  widened to the studio's 1.6 ratio); route from `vertical_profile.route` (or origin, turning points or target,
  destination) through `SiaProfile.parseRoute`, names resolved against the mission's points and zones, then aerodb's
  `coords`, levels of the text kept; `route_points[].alt_ft` is the altitude reached at the point (the studio's meaning).
- **Drawing**: the map's profile decides everything (base style: OpenFreeMap and VersaTiles styles; the studio's own style,
  OSM and OpenTopoMap become `positron`; airspaces, airways, aerodromes, navaids, obstacles, VRP and RNAV points, towns, MORA,
  graticule, AAR and NAT when asked), then the mission's zones (hatched, dashed outline, name), its points (dot and name,
  labels reserved first), the route when `trace` is `route` or `both` or by default. No overview declutter, no density tier,
  no thresholds.
- **Vertical profile**: the mission's route with its levels and rates; airspaces from the `vprof` profile (copy, else
  built-in: every type); the common cursor as for the flight. The Weather chip is disabled.
- **Not drawn**: probable route and exercise tracks, operation maps, built-up areas, summits, relief and contour layers.

## 16. VFR reporting points of an aerodrome (VAC)

- **The aerodromes shown** (`vfr.js vfrShown`; the user, 31 Dec 2026, Bordeaux Pellegrin: « on doit pouvoir décoller de lfbd, revenir à lfbd, et faire un tour à
  pellegrin »; the ergonomist's rules (1) to (4); cases K3643 to K3645): the hovered one; the aerodromes TOUCHED on this screen (`S.vfrKept`, a set for the mounting,
  bounded to `KEPT_ADS` (8): the oldest touched leaves when a ninth comes, touching one again makes it the newest; a second touched never removes the first; the
  sheet is the last touched, `S.vfrPin`; ✕ or Escape, `unpinAd`, removes THAT one; another content over the sheet, `releaseAd` alone, leaves it; « Nouveau vol »
  does not empty it); in the VFR view the departure, the arrival and the alternate; and at the zoom of the reporting points (`S.vfrZoom.vrp`, the
  existing threshold) with « Points de report VFR » or « Tours de piste VFR » ticked, the aerodromes drawn in the view, the `VIEW_ADS` (6) nearest to its centre
  (`vfrViewSync`, from the aerodromes of the last full drawing, at rest only: a gesture reads nothing; a set that changes asks one drawing more). Each layer
  keeps its own box and threshold (the points, links and itineraries `vfrVrpZoom`, which the touched ones escape; the circuits, hands and heads `vfrNear`). The
  reads they cause are bounded by the same 6, once per aerodrome and mounting: the compilation (`vfrRoutes`); the tracks reviewed and found, the hands and the
  chart state (`vacTraces`, `vacFound`, `vacCircuits`, `chartState`) only once AeroDB has said in writing that they never compute nor download (`state.js
  VIEW_TRACKS`, false until then: `viewOnlyAd` stops the loaders of `circuits.js` for an aerodrome of the view alone) — never a VAC download, which stays with a
  gesture on the aerodrome and the flight. Beyond the 6, an aerodrome keeps the reporting points of the base (the general layer) and is completed as soon as it
  is touched; no word on screen says it.
- **Their code before « VFR, à vérifier »** (the ergonomist, 31 Dec 2026, the captures z11 and z13 of K3644; case K3648): the label of an aerodrome that is not of
  the route is asked at the rank `adTag`, right after the codes (`adCode`, `adMinor`, render.js RANK): the code keeps its place under the sign, the label takes
  another free place around it (tagBoxes), painted anyway at the first one when none is free; the aerodromes of the route and the alternate keep the rank `aerodrome`.

- **The VFR views** (SOG-0959, the ergonomist, 18 Dec 2026: « En vue topo, on veut aussi les données vfr »): in this section « the VFR view » is the family `VFR_MODES` (`vfr`, `topo`; `state.js`, also the family of the zoom thresholds, `layers.js`), read through ONE function `vfrView()` by every test of this section (the aerodromes shown, the circuits, the hand arrows, the tag of the VAC). The topographic view shows exactly what the VFR view shows, under the same rules, with no new box; its box « Points de report VFR » starts ticked as in VFR (`vrpPoints: true` in its profile). The mission views on the topographic background are not extended: their box starts unticked as before, and they never draw an aerodrome's VFR content (`drawVfr` is skipped in a mission) (case K1923).
- **The line « Terrains » at the head of Couches, and the boxes of the signs of the aerodromes** (the ergonomist, 23 Dec 2026, K2857, then 31 Dec 2026, K3558; cases K2934, K3558): the first line of the group of the layers is the title « Terrains » alone; under it (`ul[data-ad-lg]`, `layers.js adLegendSync`), five rows, each a box in the column of the boxes, then the sample painted by `SiaAero.drawAerodrome` through the Map's themed context (the sign as seen on the Map, by day and by night), then its word at the ink and size of the labels (`style.js .mp-ad-lg`): « piste revêtue » and « plan d’eau » from AeroDB (`surfaceWord(key, 'full')`; without it the row is left out), « sans piste revêtue connue » (the white circle: soft OR unknown surface, never « herbe »), « militaire ou privé » (`public: false`, which the AIXM 5 reader gives MIL only, or a State field), « hélistation » (`TX.adHeliKind`, the hospital heliports among them). Each box shows or hides its kind (`adKind`, the order of the painter: heliport, water, military or private, paved, the rest), through the `closed` rule of the drawing (`adHidden`): the aerodromes of the flight (departure, arrival, alternates), the pinned one (a search opens it so) and the consulted one are always drawn. All ticked by default but « hélistation » (`adfHeli`), ticked when AeroDB's flight need asks the heliports for the flight's aircraft type (`aerodb.heliportsOf`, a helicopter); the choice is kept per mode like the other boxes, « Tout remettre » gives the defaults back. **A water field** (SOG-1049, the relay, 2 Jan 2027; the user, 31 Dec 2026, the lac du Der; case K3842) is AeroDB's nature « hydro » (`natureOf`) OR a runway on water (`water`, given by the surface of a runway only): ONE rule, `nature.js isWater`, for the sign (the anchor: `draw.js` passes `water` to `render.js`, which marks the aerodrome) and for its box (`adKind`); a seaplane base with no runway described is never « sans piste revêtue connue », and its sheet speaks of no runway. One without code (the lac du Der: its id is its name, out of the light index) opens the sheet of an aerodrome without code (`ad_bare.js`, § 3.3): its name, AeroDB's word of its nature (« Hydrobase », else « Plan d'eau »), its position; no block of a heliport. **The sites of BASULM** (SOG-0846, lot 2; the ergonomist, 8 Dec 2026 and 2 Jan 2027; case K3843): `aerodb.hydrosurfaces()` (the published file, else the one delivered with the application: every device, the phone too; no site contacted), read at mount (`hydro.js hydroRead`), join the aerodromes of the drawing (`withHydro`) as water fields without code — the same sign, the same box « Plan d'eau », no box of their own; the base first (one site, one sign; the ergonomist, 2 Jan 2027): a site with the code of a base aerodrome JOINS it, otherwise each water field of the base joins the NEAREST site within 3 km (nearest pairs first, each once) — a joined site is not drawn and the field's sheet adds its rows after the base's line (`hydroJoin`: « code · statut », the elevation, the export, the reminder, the ©; the reminder bears on these rows, not on the base's name and position), in the sheet without code (`ad_bare.js`) and in the ordinary sheet of a field with code (`vfr.js`); any other site stays drawn, never lost without trace. Its sheet (`ad_bare.js` → `hydroLines`): its name, « code · statut » in our words (`TX.hydroStatus`, the closed table of AeroDB: never BASULM's label), its position and elevation (feet), « Export BASULM du {date}. » (the export's date; no line without it), « Source non officielle (BASULM) : à vérifier avant le vol. », and the © mention of the catalogue (`credit` of the entry `basulm`, read through `aerodb.sources()`, never a copy).
- **The box « Tours de piste VFR » and the legend of the VFR tracks** (the ergonomist, 18 Dec 2026, choice (b) on the fact « plein = relu, creux = à vérifier : un code
  muet »; case K2005). A box `circ` under « Points de report VFR », on a row of its own (both columns of the panel, its legend indented under it: the
  ergonomist, 18 Dec 2026, read as the legend of the points otherwise), same behaviour (its default per view that of the points since 20 Dec 2026, kept per mode like it): it rules the strokes of the
  circuits (reviewed, found without a phase: `circDrawn()`) AND the hands (`handArrows` gives none on the Map when it is off; the painter used by Cartes with
  `given` is not concerned); off, the tag of the Map (vacTone) no longer speaks of circuits nor hands. Under it, the FIRST swatches of the panel, limited to these lines
  (`ul[data-circ-lg]`, `vfr.js circLegendSync`), due as soon as a track is drawn, at most seven lines, each only when its mark is on screen at this frame (`S.lgVfrNow`,
  filled by the painters; the ergonomist, 19 Dec 2026, B; case K2115): [thick] « Tour de piste »; [thin] « Itinéraire VFR »; [straight] « Itinéraire VFR, tracé non lu :
  droite entre les points de report »; [the inks drawn] one dot followed by its word per ink, no colour named (the ergonomist, 24 Dec 2026: by night the fixed wing is white): « ● voilure fixe ● hélicoptères ● départ »; « Planeur : écrit sur le
  trait » (the types present); « À vérifier : lu sur la carte VAC, pas encore relu »; « Relu sur la carte VAC » — the swatches painted by the common painter
  (`traceSwatch` with the trace's kind, aircraft and phase); the two lines of state have none (the state is no longer drawn: the tag of the aerodrome says it).
  Nothing drawn, no list. No schematic tour any more (no more extractor, 19 Dec 2026, case K2010).
- **By zoom, and the painting order** (the ergonomist, 20 Dec 2026, C and D; cases K2223 to K2225). C: the circuits, their heads, the hand arrows and the labels of
  the tracks are drawn only from the zoom where the runway numbers are (`S.runwayZoom`, the existing threshold, the real zoom of the view: `state.js` `vfrNear`); below
  it the itineraries, the departures and the arrivals stay as thin strokes, without head nor label, with the reporting points and their links; below the threshold of the
  reporting points (the profile's `vrp`, the effective zoom: `vfrVrpZoom`) no VFR element of the aerodrome is drawn — in the GENERAL display: the aerodrome the
  pilot pinned or hovers keeps there what it showed before C, its reporting points, their links and its itineraries in thin lines, under the box « Points de
  report VFR » (the ergonomist, 21 Dec 2026, on D27; case K2229); never its circuits, heads, hand arrows nor labels. The zooms are those of the drawing (`S.vfrZoom`,
  set by `draw.js`); outside a drawing of the Map, drawn. The tag « VFR, à vérifier » / « VFR, relu » is placed only when a VFR element of THIS aerodrome is DRAWN in
  the view — a stroke, a hand arrow or a reporting point (`vfr.js` `vfrInView`). D: the lines of the tracks are painted under the aerodromes, the runways, the
  beacons and the route (`render.js` layer `under`, `drawVfr(…, 'strokes')`); their heads, the hand arrows and the reporting points after the route (`signs`,
  `drawVfr(…, 'signs')`); every text after them (§ 3, the layer `texts`; the runway numbers and the labels of the tracks last, `draw.js`). The route stays over the
  runway band (the ergonomist, 21 Dec 2026: the pilot's first information; the numbers come back over everything).
- **The circuits of another runway** (E, the ergonomist, 21 Dec 2026; case K2227): when the flight has a runway chosen at the aerodrome (departure or arrival, chosen
  in Carburant, `circuits.js` `flightRunway`), each circuit of ANOTHER runway is drawn in grey — the muted ink of the threshold vectors not chosen (« Flèche au seuil :
  autre piste », K2117), its label too — and under the circuits of the chosen runway (`byRunway`, `trace_paint.js` `traceInk` `other`). The same runway: the same
  number, and the same letter when both have one (« 05 » keeps 05L and 05R; 23R, the same band the other way, is another runway). A track without a runway (glider,
  helicopter, an itinerary), a departure and an arrival do not change. The legend under « Tours de piste VFR » says « tour d’une autre piste » after a dot of that grey (no colour named, K2996).
  The hand arrow, the sign of a circuit where no track is drawn, follows the same rule: grey for another runway (her eye on B+E, 21 Dec 2026; case K2232).
- **The rendering of the VFR tracks on the Map** (the ergonomist, 19–20 Dec 2026, A1–A5; case K2115): every track SOLID (a dash will say « variante » only, when the reader
  gives it: none today) — except the circuit of a glider, a microlight or a tug, whose stroke carries the dashes of its type (23 Dec 2026, C1, case K2759: glider 7/4, microlight 14/10, tug 12 · 7 · dot · 7; `trace_paint.js` `SIGN_DASH`), the aeroplane, the helicopter and the track for all types staying solid; the INK says the wing — black the aeroplanes, green the helicopters — and VIOLET the departure, whatever the wing (`trace_paint.js` `traceInk`);
  the WIDTH says the kind — THICK the traffic circuit (2.4 px), THIN the itinerary (2 px ON a halo of the background in the ratio of the hand arrows, 2 × 5.6 / 2.6 ≈ 4.3 px: one token `ARROW_W` of the painter, read by `handArrows` too — V2, the ergonomist's choice of 22 Dec 2026 on the board of the dense bench, case K2423; the named style « check » of Maintenance › Cartes, 3.5 px, stays the thickest to the eye, K1848) (a reviewed route, a sequence) and the departure (a found track is a circuit: AeroDB serves no kind, `closed` says the shape of the line, an open downwind-base-final is still a circuit); the type is
  a SIGN (23 Dec 2026, cases K2604 to K2606; `frame/lib/icons.js` `ac-helicopter`, `ac-plane`, `ac-glider`, `ac-tug`, `ac-microlight`, read from AeroDB's `aircraftTypes` by `circuits.js` `typeSign`: one sign only when every type read says the same one, none for « all »): drawn in the ink of the track, 22 px high (33 px for the tug; the helicopter 41/32 larger and edged in its own ink, so that it weighs as much as the plane: its blades are no thinner than 1.5 px, cases K2605, K2939), with NO background (« en transparence, les symboles », the user, 23 Dec 2026, case K2938: the text of a label keeps its own, the sign sits right on its track, in its ink only), TURNED along its track at its anchor point, nose to the sense of the travel (the user, 23 Dec 2026, case K2939; `circuits.js` `senseOf`): the circuit whose hand the reader gave (arrows 'end'), else the sub-path whose ARROWS printed on the chart (the reader's `arrows` with an azimuth, lying on it and along it) all agree (LFRN, 31 Dec 2026, case K3638; `label_place.js` `arrowSenses`), a departure nose to its end far from the aerodrome, an open arrival nose to the aerodrome — sure only when one end is at least twice nearer the reference point of the aerodrome than the other (1.5 times for a departure, K3639) —, else UPRIGHT (the sign never says a sense that is not known); the text stays horizontal; in the legend the five signs lie on their piece of stroke, nose to the right; the track for all types stays bare. ONE rule anchors every label of a circuit (the ergonomist, 23 Dec 2026, cases K2792, K2889): the SIGN is astride a point of its own track, its centre ON the track, with the text on one side of it (« départ » and « arrivée », which have no sign, are astride by their box, with their background); never floating beside the track, and never on a stroke or inside the outline of another track when a free place exists (`circuits.js` `labelAstride`). A label with no place whole SLIDES along the visible part of its track (the text on the right of the sign, then on the left, from the middle of each branch outwards); with none, the SIGN ALONE stays on the track, without the text; with none, nothing — never an altitude detached from its track. Below the threshold of the runway numbers (`vfrNear`) neither circuits nor signs are drawn (K2793). The legend sets each sign astride a piece of ITS OWN stroke (plain, 7/4, 14/10, dash-dot: `vfr.js` `signPiece`, K2605) with its word below, and the black ink reads « voilure fixe » (fixed wing).
  **The aircraft symbols of a VAC page** (SOG-1030 (b), the ergonomist, 1 Jan 2027; AeroDB 7ee17c3ad4 serves `aircraft: [{ at, azimuth | null, state: read | doubt }]`, 16 at most,
  beside the found tracks; `ac_symbols.js`, case K3790): a symbol takes the type of the found track it sits on (the nearest, 600 m at most; a circuit only has a sign); a `read`
  one is the sign of that type turned by its azimuth, in place of the sign posed astride the circuit (the track's label keeps its text only); no aircraft picture without a
  direction read: a `doubt` is a dashed circle of the size of a sign, in the ink of the track, that takes the touch: « {type} : sens non lu sur la carte, consultez la VAC. »
  (« Aéronef » without a type), the same phrase on a line of the block of the sheet, one per type, the sign of the type in its legend pose (`signHtml`); the legend line
  « sens non lu » with the circle only when the view shows one. A `read` symbol without a type, or far from every track: not drawn (no picture guessed). Their boxes are
  reserved in the collision pass (labels give way); they are painted over the tracks and the labels, without background.
  The label of the Map is ONE « rôle · cote » (`circuits.js` `traceLabel`), the sign before it: the role whenever the reader gives it (« départ », « arrivée »), then the cote: « départ », « arrivée · 1100 ft (1000) »; the legend shows the same signs at 28 px; the sheet, at the height of its line of text (1.2 em, the ergonomist, 31 Dec 2026: « Le signe tient dans la hauteur de la ligne de texte, aligné sur elle », cases K2606, K3649). The role is the one the reader READ
  (the ergonomist, 20 Dec 2026, A corrected: « arrival » is read on the chart, a word ARR, ARRIVEE, ARRIVAL by the track, never a default: an unread phase is `unknown`,
  `mixed` says nothing); a track with no role read, no type and no cote has no label. The state (reviewed, to be
  checked) is no longer drawn (no more hollow): the tag of the aerodrome says « VFR, relu » or « VFR, à vérifier », the more cautious wins. **Where**: exactly where the
  aerodrome's VFR reporting points are drawn (the ergonomist, 20 Dec 2026, her word of 18 Dec « c'est comme les points de report »): the aerodromes shown (`vfrShown`:
  the previewed, the pinned, the departure and the arrival in a VFR view), under THEIR box « Tours de piste VFR » (`state.js` `circDrawn`), whose default per view is that
  of the points (`layers.js` `layerDefaults`: unticked in IFR as they are, ticked in VFR and topo; it was ticked everywhere) — each layer obeys its own box, never a box
  that commands another (the ergonomist, 20 Dec 2026); no second view rule (the circuits and the hands were drawn in a VFR view only before). The LABELS of the tracks
  go through THE collision pass of the Map (`circuits.js` `askTraceLabels`, from `vfr.js` `vfrTags`, rank `runway`: after the names of the aerodromes and the runway
  numbers): on ITS track, OUTSIDE it (the normal of a branch turned away from the middle of the track): the middle of the downwind first (the branches parallel
  to the runway, the farthest from its axis first — the axis drawn from both thresholds of the track's runway, `circuits.js` `traceAxis`, else the longest branch
  through the aerodrome), then the middles of the other branches, then their thirds; never stacked at the centre of the aerodrome (the ergonomist, 20 Dec 2026, B;
  `trace_paint.js` `labelPlaces`, case K2197). A CIRCUIT of a runway (B made precise, 21 Dec 2026, case K2226): along ITS downwind — the middle, else its thirds and
  quarters — then the middles and thirds of its two side legs; never on the leg of the runway (a parallel branch nearer the axis than half the downwind's distance),
  never on a runway band, whatever the runway, hence never under the name of the aerodrome; no place: silent, the card says the cote. **The runway bands in the
  collision pass** (the ergonomist, 21 Dec 2026, ONE rule in the placer; cases K2226, K2228): the screen tells the pass the bands it draws (`paint_aids.js`
  `reserveBands`, `pl.band({ hits })`, the segment test `segHits`, half the band's width + 3 px; the bands of `paintRunwayBands` and those of an aerodrome's own
  ground); a request marked `offBands` — the labels of the VFR tracks (cotes, roles, types) and the boxes of the beacons — never takes a place that touches one
  (`aero_symbols.js` `pass`); when its own place touches one it tries the places it keeps for the route (`around`: a beacon's three other corners) before
  any other — one mechanism, two reasons to leave the corner; none free, it is silent (the ergonomist, 21 Dec 2026; case K2237); the names of the aerodromes and the runway numbers are not marked (their anchor is on the runway) — the ARROWS are reserved
  before them (`reserveTraceArrows`: the threshold vectors of the aerodrome's runways, `S.rwNow`, the hand arrows, the heads on the tracks, `arrowHeads`): a label
  yields to an arrow, never the reverse (the ergonomist, 20 Dec 2026: the hand is the first information of the circuit); painted OVER every stroke on a
  pale ground (`paintTraceLabels`, after `drawVfr`); no free place: the label yields, the card says the cote. The inks of the legend are three filled dots (`inkDot`). One source per wing (the VAC and the VACH): AeroDB 39f63dc17f does not serve a VACH recall of a track the VAC already gives.
- **The box « Points de report VFR » commands them everywhere** (SOG-0946, RBR 17 Dec 2026; the ergonomist, 18 Dec 2026; case K1895): the box of Couches (`state.js` `vrpOn`, the profile's `vrpPoints`) commands the reporting points AND the sequences between them (the analysis' sequences, its vertices, the reviewed `report_route` / `helicopter_route` traces) in every place — the general layer, the aerodrome previewed, pinned, the departure and arrival of the VFR view. Unticked: none is drawn, none is taken (`S.vfrHits` stays empty), the camera does not frame them when the aerodrome is pinned. The circuits (reviewed or from the extraction file) and the hand arrows follow the VFR view only, never the box (before: a pinned aerodrome drew its circuit in the IFR view too, a gap to this section). The tag of the map (« VFR, à vérifier » / « VFR, relu », `vacTone(…, map)`) says what the map draws: nothing drawn, no tag. Never a silent cut: the card still lists the points, and under « Points de report VFR » a grey line without gesture says « Non dessinés sur la carte : cochez « Points de report VFR » dans Couches. » (`TX.vfrOffMap`, the name of the box read from `layerNames.vrp`). The hover sentence (« … : touchez pour les voir ») stays true: the tap opens the card, which lists them.
- **No more extractor: the traffic circuits come from the VAC of the workstation** (the user's decision, 19 Dec 2026, relayed with the ergonomist's two conditions; cases K2103, K2010, D372, D396): the Map no longer reads, draws or says anything of the user's `VfrCircuits` extraction file (SOG-0253, 13 Nov) — no job `vfr/circuits` (`meta.launcher.routes = []`; the declaration stays for the reduced client, ground.js), no schematic tour, no line « tracé extrait », no cause about the file (no launcher, refused, failed, stale), no disagreement VAC / file with « Signaler ». A file already deposited is neither read nor erased. Per aerodrome: the author's reviewed traces (SOG-0889 (a)), else the tracks the reader found (SOG-0957), and per runway the hands read on the VAC (SOG-0855), drawn as arrows; an aerodrome with neither a reviewed nor a found track shows only its hands. The line in the card keeps its states of the VAC (« non lu », read by a newer reader, kept and not read, no hand found) and the regulatory left hand when AeroDB says that no chart exists. The Données side (the line « Tours de piste VFR » and its deposit) leaves in the same passage on essai (BUGS); the launcher's verb, AeroDB's reader and regen may follow.
- **The traffic circuit written in the AD 4 sheet** (SOG-0917 lot 3, case K1678; `circuits.js` `circuitTextSanitize`, `loadCircuitText`, `textLine`; `aerodb.circuitText(icao)`, LQ.. aerodromes only): one line `[data-circuit="text"]` — `Tour de piste (texte publié) : <side> · <no turn below> · <height>` — then the source with the amendment of the page read, then a `<details data-keep="ctext:<icao>">` fold « Texte publié » with the quotations (`blockquote[lang=en]`, text only, no quotation marks, page and amendment under each). The closed vocabulary: a SIDE (`north|south|east|west`: never a hand), the limits by `SogVlimit.limitText` in the published unit; facts plus `others`: « autres consignes dans le texte publié »; no fact (`text-only`): « consigne à lire dans le texte publié » and the fold OPEN; `none`, a refused or a lost answer: nothing. Order of precedence: reviewed traces > written text > extraction file > « non lu ». Shown even without a read VAC chart (Bosnia has none).
- **The VFR sequences through the painter** (the ergonomist, 14 Dec 2026, the user: « c'est pareil pour les tracés entre points de reports obligatoires »; case D428): `vfr.js` `drawVfr` no longer writes a style of line — each sequence is `lib/trace_paint.js` `paint`: the line read by the analysis in `unreviewed` (hollow), the straight line between two known reporting points without a line read in `schema` (1 px, solid, 55 %, no edge; the extraction file's tour takes the same state), a one-way sequence with one arrow at its end (`arrows: 'end'`); black, the default of the table (a sequence carries no family yet). The teal and the dashes 10-4 / 6-4 go: they said the reliability, which the legend of the VAC forbids (the dash says « alternative » only). When the author reviewed routes of the aerodrome (`vacTraces`, kind `report_route`, drawn by `drawCircuits`), the sequences read are not drawn: reviewed, else read, else schema — never two. A sequence is told by its order numbers and its points.
- **The reviewed traces of the VAC** (SOG-0889 (a), case D396; `circuits.js` `tracesSanitize`, `loadTraces`, `drawCircuits`, painted by `lib/trace_paint.js` `paint`, the ONE style of a trace, shared with Maintenance › Cartes, INTEGRATION.md § 7 quater, case D427): for each aerodrome the Map shows (at most four: preview, pin, departure, arrival) it asks `aerodb.vacTraces(icao)` once per mount (the launcher of THIS workstation; nothing without it). The author's reviewed traces are drawn AS PUBLISHED: each sub-path an open line (never joined, closed or smoothed), black solid for fixed wing, green solid for rotary (the dash says « alternative » only, the user, 14 Dec 2026), only the arrows the author placed (direction by the Map's own projection), the altitude (else the height) on the longest leg of a traffic circuit; a damaged sub-path is left aside, never drawn « repaired ». **Reviewed beats the extraction file, never both** (the ergonomist, 10 Dec; no longer provisional — Q-0363: `vfr_circuits.xml` is a legacy of another program the user no longer uses, always read, never purged, withdrawn on his word when his VFR / VAC reader produces the traces): where reviewed traces exist the `VfrCircuits` tour of the aerodrome is neither drawn nor listed; where there are none (`none`, `stale`, a lost answer) the extraction file speaks as before. The card says its source on every line (« relu sur la VAC »), the hand only when the VAC publishes it (`MG` / `MD`, never deduced from the order of the points), the runways, the altitude (AMSL) and the height (AAL). Two published hands are two lines, both drawn. The hand finding between a reviewed trace and the extraction file is NOT written by the Map: the build journal carries it (`base/charts-build`). **The warning speaks of what is drawn** (the ergonomist, 10 Dec; `vfr.js` `vacTone`, cases D397 to D399): only reviewed traces shown for the aerodrome: the card says « La carte VAC fait foi. » and the tag on the Map « VFR, relu »; an extracted element shown too (a sequence, a point or a vertex of the compiled VAC, its status, its notes, or the extraction file's tour): the whole « Extrait des cartes VAC, à vérifier… » and « VFR, à vérifier » stay (the more cautious wins); nothing extracted nor reviewed (or the compiled VAC not yet read): neither. **The card's sentence lists what the card lists** (the ergonomist, 18 Dec 2026; case K1963): the whole « Extrait des cartes VAC, à vérifier : ce n’est pas l’itinéraire publié… » is written on the card only when its section LISTS something extracted — points, sequences, manual vertices, or the status and the notes of the analysis, shown under « Points de report VFR »; hands read alone, or a circuit of the extraction file alone, do not bring it: their line of the circuit says it (« tracé extrait », « lecture en cours, à vérifier »). The tag of the Map keeps the whole rule (it speaks of what is drawn). « Relu » does not mean « guaranteed »: the VAC prevails in every case. The Map's second guard takes a number only if it IS a number (`typeof`: `null`, `''`, `[]`, `true` are not 0; case D400).
- **The mark of a route computed without RAD** (SOG-0954, the ergonomist, 18 Dec 2026; case K2013): the route of the flight taken from a computation without a RAD book (Fuel writes `route.from: 'engine'` and `route.noRad: true`, an entry of data/: true only if true) carries « sans contrôle RAD » (« without RAD check », « ohne RAD-Prüfung », « sin control RAD ») beside it — an amber cartouche by the longest segment in view, always written (`draw.js` `routeMark`, `render_route.js` `routeLabels`); it stays until the route is computed again (Fuel then writes `noRad: false`); a route typed afterwards has none.
- **The circuit verdict** (SOG-0855, the ergonomist, 14 Dec 2026, wired the same day « en cours, à vérifier » at the user's word: « je préfère que tu envoie, aujourd'hui, des informations partielles, mais je veux pouvoir corriger le design global »; cases D418–D422): ONE function, `circuits.js` `circuitVerdict(icao)`, read by the card (`circuitLine`) AND the drawing (`drawCircuits`). The sources, per runway: the reviewed trace (`vacTraces`), then the VAC read on this workstation (`aerodb.vacCircuits(icao)`, bounded by `vacCircuitsSanitize`: one field out of its form refuses the whole answer), then the extraction file (it has no runway: judged at the aerodrome). The VAC read gives NO geometry: a line of the card, never drawn. Its line: « Tour de piste : 32 main gauche · 28 main droite · 14 non lu (lecture en cours, à vérifier sur la VAC). Consultez la VAC. » — the flight's runway first (`proceduresOf`, dep or arr), « Consultez la VAC. » only when a runway is not read; two hands: « 05 main gauche de préférence, main droite possible » when AeroDB serves `preferred`, else « 23 main gauche et main droite ». A reviewed trace wins on ITS runways; the VAC line keeps the others. The VAC read and the extracted track with no hand in common: « Tour de piste : la VAC lue et le tracé extrait ne disent pas la même main. Consultez la VAC. » with « Signaler » under the sentence, never inside the line (`ctx.reportProblem`, the aerodrome prefilled; nothing leaves without the pilot), and the extracted track STAYS drawn while the reading is « en cours » (a reader still known wrong, LFLE 14, must not erase what the pilot saw). Nothing read at all: the unchanged « Tour de piste non lu pour ce terrain. Consultez la VAC. ». The regulatory left hand, « Tour de piste : 10 main gauche · 28 main gauche (réglementaire, rien de publié) », ONLY when AeroDB's `chartState` says the aerodrome has no chart (`none`), every aircraft, the runways of `aerodb.runways`; never drawn. **The hand arrow** (the user, 14 Dec 2026: « les bons tracés affichés, et la flèche MD/MG »; the ergonomist: a SYMBOL, never a drawn track): `handArrows(icao, toC)` / `drawHandArrows` — per runway the hand of the highest source (a reviewed trace naming it, else the VAC read), a short curved arrow drawing the LAST TURN, always TOWARDS the runway (the user, 14 Dec 2026: « elles sont toujours « vers » la piste »; it replaces the morning's « in the take-off direction »): from the side read (the base leg), it turns onto the extended axis on the approach side and ends pointing to the threshold of that QFU, BACK (28) px behind it, behind its number; only where the Map DRAWS the runway (both thresholds in `S.runways`, the list of `procs.js` `runwayArrows`, and the company's zoom: « À ce niveau de zoom, on n'est pas censé les voir »); a FIXED size on screen (22 px ahead, 22 px to the side, its tip 28 px behind the threshold: the longer tail asked by the user on 18 Dec 2026, 22 px chosen by the ergonomist, case K1961), in the ink of its family (below), in the VFR view only, and only at the zooms where the Map draws the runways (`zoom >= S.runwayZoom`, the company's threshold, the rule of `procs.js` `runwayArrows`; the zoom read from the view's scale with `MapsRender.zoomOf`, as `draw.js`); both thresholds needed (never a guessed position). Its colour is the ink of its hand's aircraft family, by the SAME table as the traces (`lib/trace_paint.js` `traceColor`; SOG-0957 (d), the ergonomist, 18 Dec 2026): the reviewed trace's `aircraft`, else the family of the VAC row of that runway and hand (`rows[].family` of `aerodb.vacCircuits`, AeroDB 55d60d59db, kept by `vacCircuitsSanitize` as `rotary`); a row without a family, or an unknown one, is the aeroplane (case K1925). Two hands: two full arrows (the ergonomist, 14 Dec 2026: the hollow says « not reviewed » and nothing else, on the whole Map); the preference (`preferred`, AeroDB K1705) is read on the card only, « 05 main gauche de préférence, main droite possible ». « non lu », doubt, the extraction file (no runway) and the regulatory hand: no arrow. A drawn track keeps the arrow of its runway (the arrow says the hand, the track the shape). **The three states of an epoch of the reader** (the ergonomist, 14 Dec 2026; AeroDB 2a5fbbcc0, `tools/aero_chart_local.py` CIRCUIT_VALIDATED / CIRCUIT_READABLE; case D425, end to end: the answer of the REAL launcher function on an invented folder, revalidated by the real `chart_pages.acceptCircuits`): `validated: true` (epochs 1, 8, 9) — the line without a reserve, « Tour de piste : 05 main gauche » (`circuitVacLineOk`); `validated: false` (16, 18, 19, 20) — the line with « (lecture en cours, à vérifier sur la VAC) »; `{ state: 'newer-reader' }` (an epoch the suite does not know) — no hand, no arrow, « Tour de piste non affiché : la VAC est lue par un lecteur plus récent que la suite. Consultez la VAC. » (`circuitNewer`, said before the causes of the extraction file, even without the compiled VAC); « Tour de piste non lu pour ce terrain. » only for a VAC really not read. `vacCircuitsSanitize` carries `validated` and `newer`, `circuitVerdict` returns them. **The aerodrome's tag** (`vfr.js` `vacTone`, ONE rule on everything VFR drawn — points, sequences, tracks, hands; the hands drawn are those of the VAC read that no reviewed trace covers, `V.vac`): at least one element to check (extracted, or a hand of a readable epoch not validated) → « VFR, à vérifier »; else all reviewed by a human → « VFR, relu »; else (a validated reader, alone or with reviewed tracks) → no tag, and no warning on the card: a validated epoch says the reader is reliable, not that a human reviewed the aerodrome. No third word. **Where the tag goes** (the relay, 14 Dec 2026: the common mechanism, never a shift by hand; case D419): `vfr.js` `vfrTags` asks the Map's collision pass (`render.js` hook `adTags`, in the `points` layer right after the runways, rank `aerodrome`, `force: 'paint'`) — below right, below left, above right, above left, right, left of the symbol, then centred farther and farther below and above (a long name and the room kept above the symbol cover the first six: the tag goes under the name); it never covers the aerodrome's name; with no free place it is painted at the first (a warning is never silenced). Not on a mission map nor in a pick. **One painter for every screen** (SOG-0958, the ergonomist, 18 Dec 2026; case K1962): `circuits.js` `handArrows(icao, toC, runways)` / `drawHandArrows(ctx, toC, icao, runways)` take the runways the CALLER draws (`[{ id, lat, lon }]`, both thresholds of each runway) — Maintenance › Cartes passes its own, without the Map's runway zoom; absent, the Map's (`S.runways`, at the zoom where it traces them). The painter holds no view test: the Map's `drawVfr` calls it in the VFR views only. **Without the Map mounted** (SOG-0958 bis, Cartes, 18 Dec 2026; case K1966): Maintenance › Cartes passes, with its runways, the answers it read — `given = { vac: aerodb.vacCircuits(icao), read: aerodb.vacTraces(icao) (optional), theme: { bg, dark } }` — read again by the same guards (`vacCircuitsSanitize`, `tracesSanitize`, `givenVerdict`); the painter then reads nothing of the Map's state (`S`), and a reviewed trace that names a hand still wins over the VAC read. Given without runways: no arrow.
- **The hands of two families on the card** (K2108, the ergonomist, 19 Dec 2026): a runway with at least one hand read on a helicopter line (`rotary`) says each hand on its own, its family on its own — « 32 main gauche · main droite (voilure tournante) », the preferred hand first — so the words follow the two arrows of the Map (black for the plane, green for the helicopter); never « main gauche et main droite » for two families. The hands come from the verdict (`mg`, `md`, `two-hands`): the sanitized row keeps no `hands` array.
- **The block of the circuits: the two readers of the VAC said together** (the user, 31 Dec 2026, LFRN: « illisible. 1/ on veut l'info DES tdp pour les différentes pistes »; the ergonomist the same day, after the facts of Features; `circuitBlock`, case K3649). Found tracks, or entries read on a runway, make ONE block under a title at its weakest state (« Tours de piste (lus sur la VAC, à vérifier) », a found track always to be checked; « Tours de piste (lus sur la VAC) » at a validated epoch): one line per runway READ, in the order of the numbers, with the words of the table (`vacLine` kit: hands, preference, entries); a runway is read when EITHER reader reads it — the hand of the table, else the hand or the cote of a track of ONE runway (a track of several runways does not say to which its hand goes: its own line after the runways, « 10, 28 main droite : 1200 ft (1100) »); two contrary hands, « {r} main : deux lectures différentes », never a choice; a helicopter track is compared with the helicopter hands of the table only (none read: its own line, its sign says the type). The cote of a track, without category, is added to the line of its hand once (not when the table has the same); two cotes are not judged. Then « Sans piste lue : {cotes} » (with the signs of all their types), « Non lu : {pistes}. », the counts joined by « · » (itineraries, helicopter itineraries, departures and arrivals: a track with a role read and no hand). « Consultez la VAC. » once, at the end of the last line that needs it (« Non lu », else two readings, else an impossible cote). A circuit's role (« arrivée ») is no longer written in the card (its tag on the Map says it). Cotes by type: no number, as before. This replaces, in the card, the lines of the found tracks below (`foundLines`, removed) and the multi-line form of the entries; the single line without entries stays.
- **The entries read on the VAC: the form follows the content** (the ergonomist, 29 Dec 2026; Codex lot, `entryDetails`; case K3329): no entry read on any runway, the single line above, unchanged to the sign; as soon as ONE runway carries entries, « Tour de piste (lecture en cours, à vérifier sur la VAC) » then ONE line per runway, ALL of them, the hand said once (« 23 main droite : avion à moteur 1100 ft (1000) · ULM 800 ft (700) »; a runway without entries says its hand only, « 14 non lu »); a runway with two hands has one line per hand, the preferred first, a hand without entries saying its hand only; a preference read is said on each line with the words of `circuitRwPrefMg` / `circuitRwPrefMd` cut by hand (« 23 main gauche, de préférence : … », « 05 main droite, possible »; an order alone is not read; case K3331); never both forms on one card. A point given by the VACH alone says « (hélicoptères) » after its name in « Points de report » (case K3330).
- **The arrows of a FOUND track** (the ergonomist, 31 Dec 2026, LFRN; AeroDB c4e0b001f1; case K3646): AeroDB serves on the found tracks the arrows READ on the chart in
  the form of the reviewed ones, `arrows: [{ at: [lon, lat], azimuth }]` (`circuits.js arrowsOf`, one parser for both: at most 64, a bad one left aside, an absent key
  `[]`); they are drawn as those of a reviewed track. Without them, nothing changes: the head at the end when the hand or the departure gives the sense, none
  otherwise. Never both: the head `end` is inferred, it gives way to the arrows read.
- **The reading of the VAC circuits, asked again** (SOG-0957, the relay, 18 Dec 2026): a usable answer of `aerodb.vacCircuits` (read, or read by a newer reader) is kept for the visit; a failed one (refused, `obsolete`, not read, an error) is asked again at the first drawing after 15 s (`VAC_RETRY_MS`: never at every drawing, the Map draws several times a second when moved; at most four asks a minute per aerodrome while it fails), the failed answer said as it is meanwhile. A usable answer that arrives redraws the Map (its hand arrows) and refreshes the pinned card (case K1922).
- **The line of the circuit when nothing is drawn: never nothing** (LFRN, the ergonomist, 19 Dec 2026; case K2051): once the launcher answers (`chartsLocal`), the card says ONE line, even without the VFR compilation of the chart (`vfrOf`): the VAC not on this workstation (no row of AeroDB's `unread` list, `chart_unread.js`) → `TX.circuitUnread` with « Consultez la VAC » the link that opens the VAC (`chartUrl`, `.mp-fl-open[data-circuit-open]`, delegated by ad_charts.js to `openTap`: kept, read, calibrated); kept and read now (`why: 'reading'`) → `TX.circuitVacReading`; read with no hand on any runway (all `unread`, `unsupported-circuit-layout` included) → `TX.circuitNoHand` with the same link; tracks found on a page not calibrated → the line of the found tracks alone (`foundCause`). kept and not read (`failed`, `no-library`, `unread`) → « Tour de piste non lu pour ce terrain. » then Cartes' `keptState` (frame/lib/kept_charts.js, the same words as on Maintenance › Cartes): its line ({s} = « VAC <code> »), its cause (the reason of the failure, or the PDF library's cause from `pdfReady`, pdf_cause.js; a reason with long words, « données refusées », is ONE sentence with the long words in place of the short ones: the ergonomist, 19 Dec 2026, case K2107). The gesture lives on the row of the VAC in « Cartes » (one gesture, one place: the ergonomist, 19 Dec 2026); the line of the circuit carries it only when the VAC has no row there (no address, K2056), and it says « Lire les cartes » (`data-circuit-retry`: AeroDB `chartsRetry()`, the line forgotten at once and at the end; case K2053). After the gesture and after the read (`openTap`, `awaitRead`), `circuitsForget(icao)` drops the answers kept for the aerodrome (hands, tracks reviewed and found, chart state, the VAC of the workstation): the Map redraws and the card reads again, no further gesture.
- **A heliport says no circuit line when nothing of it is read** (the ergonomist, 22 Dec 2026: « un état sans objet se tait » ; its VACH is said in the list of
  the charts; case K2379): `circuits.js` `isHeli` (the record of the code, type `HP`, `adRecOf`: drawn, read for the view, kept, a point of the route). Nothing read —
  no reviewed or found track, no hand, no written tour, no VAC read by a newer reader — no line at all, neither « non lu » nor the regulatory hand; the reserved place
  (`vfr.js` `circSlot`) is not kept empty. What is read keeps its lines as for an aerodrome: a read track is never hidden. An aerodrome (`AD`) with an H chart is unchanged.
- **The tracks the reader found, not reviewed** (SOG-0957, the ergonomist, 18 Dec 2026; AeroDB f6f3225598 `aerodb.vacFound(icao)`: the current pages of the VAC with a calibration in force, in [lon, lat] by that calibration; nothing for a page without one or judged wrong): read once per visit, for the aerodromes shown and only when no reviewed track came (`loadFound`; a launcher that did not work, `busy` / `unavailable` / `paired` / `no-launcher`, is asked again after 15 s as above). They are drawn by « The rendering of the VFR tracks on the Map » (solid, their ink and width, one label; no more hollow). ONE source per aerodrome, never two: a reviewed track, else the found tracks (`circuitVerdict` `draw: 'read' | 'found'`). They are drawn where the reporting points of the aerodrome are (the ergonomist, 20 Dec 2026). They are painted UNDER the sequences (`drawCircuits(…, under = true)`, called by `drawVfr` before them); the straight « schema » of a sequence yields to them when they are drawn. **Known limit**: a sequence drawn hollow from its read geometry (`routes[].geometry` of `aerodb.vfrRoutes`, read by `vfr.js` `drawVfr`) may lie on a found track of the same line — no common identifier is served (AeroDB, 18 Dec 2026), the line is never compared by geometry with a tolerance; the sequence stays on top, same state. AeroDB reports that no producer serves `routes[].geometry` today: the limit cannot show until one does. The tag « VFR, à vérifier » (`vfrMap`) counts them; the card says why with the existing sentence of the VAC (`vfrLabel`, also without a compilation of the VAC), no new line, never « non lu ». When the found tracks are the only thing to check (`vacTone` 'found': no extracted point, sequence or note of the compiled VAC, no unvalidated hand, the extraction file not drawn), the sentence is their own, « Tracés extraits de la carte VAC, à vérifier : la carte VAC fait foi. » (`vfrLabelFound`, four languages; the ergonomist, 18 Dec 2026; case K1926); beside any other extracted element, the whole `vfrLabel` stays (the more cautious wins). **When the found tracks give nothing to draw, the card says why** (the ergonomist, 18 Dec 2026; « un tracé qui ne vient pas doit dire pourquoi »; case K1928): one line under the circuit lines (`circuits.js` `foundCause`, `foundCauseLine`), the first cause that applies, read from `seen` of `vacFound` (AeroDB 3d73ae1667, five closed integers kept only whole and coherent; a key the screen does not read, such as `plan`, is no reason to refuse them): every VAC page with its tracks judged wrong by the pilot (`judgedBad` = `pages`, tested first: such a page is not counted georeferenced; one page judged wrong and another not georeferenced say « pas calée ») — « vous les avez jugés faux dans Maintenance › Cartes », the words of the button « Tracés faux » of Cartes in each language; tracks read on pages none georeferenced (`traces` > 0, `calibrated` = 0: with no track read, nothing is said — a page without calibration is never read, the ergonomist, 19 Dec 2026, LFRN), or tracks inside the frame of a plan without calibration (`unplaced` > 0, AeroDB 673ea0bf1b; the link carries that sheet, the first of `uncalibrated`, read with closed keys; case K1929) — « leur feuille n’est pas calée. Calez-la dans Maintenance › Cartes. »; tracks read, all outside the georeferenced frame (`outside` = `traces`) — « ils sortent du cadre calé. Voyez la carte dans Maintenance › Cartes. »; `refused` or `unavailable` — « Tracés de la VAC : pas reçus du lanceur. »; anything else (no cause, `absent`, `busy`, `paired`, `no-launcher`) says nothing, and a reviewed trace silences it. « Tour de piste non lu pour ce terrain. » (`circuitUnread`) is said only when NOTHING was found on the VAC, neither hand nor track: under a cause line of found tracks (judged wrong, not georeferenced, outside the frame) it is not written; « pas reçus du lanceur » says nothing of the VAC and keeps it; the line of the hands read (`circuitVacLine`) is independent (the ergonomist, 18 Dec 2026; case K1960). « Maintenance › Cartes » is the link of the charts that cannot be overlaid (`flight_charts.js` `chartsLinkHtml`, the aerodrome only until SOG-0961 brings the arrival on the sheet). The card holds for that reading like for its section (`foundWaiting`, at most 1 s, SOG-0945: nothing moves after the first paint), and an empty answer of the reviewed traces redraws the Map, so that the found tracks are asked without a touch. No epoch bound: the hash of the VAC suffices. Nothing served (none, refused, a damaged track): nothing drawn, nothing said (case K1924).
- **The cote of a found track** (the ergonomist, 19 Dec 2026, answers to Features' four questions; case K2113): `foundSanitize` keeps `runways` (closed form `01`–`36` [LRC], 4 at most), `altitudeFt` and `heightFt` (integers 1..99999, else null: never another track's value; two tracks of one runway keep each its own — « deux cotes différentes » is settled in the reader). ONE tag on the track, in the order role · type · cote, an absent element silent (`foundCote`: « 1100 ft (1000) », « 1100 ft », « (1000 ft) »; the type comes with the rendering). The card gives one line per found track on the exact model of a reviewed track, « lu » for « relu » (`foundLines`, `data-circuit="found"`): the hand and the runways only when read, « altitude … ft · hauteur … ft » with no reference, the role only when READ (« départ », « arrivée »), « planeur », « voilure tournante » for a green circuit; an itinerary is said as one, « Itinéraire VFR tracé (lu sur la VAC) », « Itinéraire hélicoptère tracé (lu sur la VAC) »; the lines that say exactly the same thing (the same sort, runway, cote, role read and type) are written once, the number before them when several (`plural.js`: « 2 itinéraires hélicoptère tracés (lus sur la VAC) », « 2 tours de piste tracés (lus sur la VAC) »; a line with its hand is written once) (the ergonomist, 20 Dec 2026, F; case K2197); the bare pieces of a circuit's line (nothing read: no hand, runway, cote, role or type) are no circuits — drawn as the circuit without a label, they make ONE line in the singular whatever their number, and none when another circuit line of the aerodrome says something read (F amended, case K2199); the line of hands per runway stays above. « Altitude du tour de piste non lue. Consultez la VAC. » (`altUnreadLine`, `data-circuit="alt"`) once per aerodrome, when a circuit is shown (hands or track) and no cote is known; never once per runway, never under the regulatory hand. « Consultez la VAC. » is said once per aerodrome (the ergonomist, 20 Dec 2026): when a line above already says it (a runway « non lu » on the line of the hands), the altitude line stops at « Altitude du tour de piste non lue. » (cases D418, D419).
- **Cotes by aircraft type** (the ergonomist, 22 Dec 2026; case K2375): when two legends of one found track (`verticalObservations`, AeroDB) of different aircraft types carry different cotes (`coteByType`: the altitude and the height of each legend, a legend with neither left out), `foundSanitize` keeps no cote for the track (no number on its tag nor in its line) and the card says once « Altitude du tour de piste : plusieurs valeurs selon le type d’aéronef, lisez la carte. » (`circuitAltMulti`, `data-circuit-alt="multi"`), never « non lue ». The same cote for two types is said. Showing the cote of the flight's type is a β1 lot.
- **A track found is drawn by what AeroDB says it is** (the ergonomist, R1, 20 Dec 2026; cases K2180 to K2182): every track of `vacFound` carries `nature`, `circuit`, `report_route` or `helicopter_route` (the values of the reviewed tracks; AeroDB derives it once, from the signs the reader read: a hand, a runway attached, a closed loop around the runway). `foundSanitize` keeps it when it is in that closed list, else `null` (an older answer, a value outside the list): « not told », never a circuit. `mapTraces` paints it with `kind: t.nature`, so the painter draws a circuit thick and everything else thin, and a nature not told is never thick. The box follows the nature, as for the reviewed tracks: a circuit obeys « Tours de piste VFR », a `report_route`, a `helicopter_route` or a nature not told obeys « Points de report VFR ». A track with a phase (`departure`, `arrival`) obeys « Points de report VFR » whatever its nature, and is drawn thin (the ergonomist, 31 Dec 2026; case K3630; `circuits.js` `foundShown`, `isCircuit`; it replaces « a departure stays under the circuits box »); the tag of the aerodrome and « one hand, one place » follow the same box. Before, `kind: 'circuit'` was written by hand and every track found was a thick circuit under the circuits box. The straight lines that give way to the tracks found (`foundDrawn`) and the arrows are not changed here.
- **Each box carries its own strokes** (the ergonomist, R2, 20 Dec 2026; case K2190): « Points de report VFR » carries the points, the links between them and every itinerary (found, read or reviewed); « Tours de piste VFR » carries the circuits and their hands (the departure and the arrival are with the itineraries since 31 Dec 2026, case K3630). The straight line of a sequence gives way only to an itinerary found on the chart (`nature` other than `circuit`, and not a departure): a circuit found never takes the place of a link, so a link is never drawn twice and never lost. The legend writes each line under the box that draws its mark: the itineraries, the departures and arrivals (with the violet « départ ») and the straight line under « Points de report VFR » (`data-vrp-lg`), the circuits and the inks of the circuits under « Tours de piste VFR » (`data-circ-lg`); `S.lgVfrNow` keys carry the box (`vrp:` or `circ:`).
- **An impossible cote is dropped** (the ergonomist, R6, 20 Dec 2026; case K2118): `foundSanitize(r, elevFt)` is the one place where cotes are cleaned. With both values, altitude minus height must give the aerodrome's elevation (`adElev`: the same sources as its position) within `COTE_TOL` 100 ft, VAC values being rounded to the hundred; an altitude alone may not be more than 100 ft under the ground; without the elevation, only a height above the altitude is impossible; a height alone is never compared. An impossible cote is never corrected: `altitudeFt` and `heightFt` are null, `coteBad` is true, no cote on the track's label nor in the card; the first such line ends with « Consultez la VAC. » (a link when the VAC has an address), once per aerodrome, and `altUnreadLine` says nothing (the cote was read).
- **One sign per threshold, and arrows never under a stroke** (the ergonomist, R4, 20 Dec 2026; case K2119): a runway end shows ONE sign of its hand. When a drawn circuit already carries the hand of a threshold (a reviewed circuit with its arrows, or a found circuit with its hand and its head, `nature` `circuit`, not a departure), `tipHands` names that runway and hand: the hand arrow of the VAC and the threshold vector of that runway are not drawn (`vfrHandRunways`). The boxes of the vectors and of the hand arrows (`signCuts`) are kept per aerodrome in `S.trkCuts`; a track painted under them is interrupted there (`paint` clips each rect marked `cut: true`), and the heads of the tracks recede from them as from the runway numbers.
- **The hands the reader read ON its found tracks** (maps.16, the ergonomist, 19 Dec 2026; AeroDB's fields, `frame/aerodb/SPEC.md` maps.16; case K2007). `foundSanitize` keeps,
- **The runway numbers over the VFR tracks** (the ergonomist, 18 Dec 2026, on K2007_real; case K2007): a circuit always ends near a threshold: the runway numbers are painted again OVER the VFR tracks (`draw.js`, `procs.js` `repaintRunwayNumbers` after `drawVfr`, at the place the pass gave them). (The schematic tour of the extraction file and its rule « a schema alone puts no tag » left with the extractor, 19 Dec 2026.)
- **The arrow head of a found track stands back from the runway number** (the ergonomist, 18 Dec 2026, on K2007_real: « le trait va jusqu'au seuil, sous le cartouche ; la pointe recule le long du tracé, juste assez pour être entière et dégagée — une distance d'écran ; comme sur une VAC, la flèche est sur la branche » ; case K2007): the STROKE of a found track runs to its end (the threshold), under the cartouche of the number, which keeps its place; the head `'end'` is drawn on the track, moved back along it from its end by a distance of the SCREEN (it follows the zoom) until the whole head (a disc of 8 px round its point) clears every cartouche written at that frame by 2 px (`draw.js` `S.rwClear`, the cartouches of `numAt`; `trace_paint.js` `headAt`); a track with no free place keeps its head at the end.
- **The benches keep the real path of the three VAC readings** (the ergonomist, 18 Dec 2026: « les fonctions que les bancs remplacent toujours »; cases K2009, K2007, K2011, K2014): the bench of the VFR card (`_d418`, tests/v3/cases/maps_recode.py) replaces `vacFound`, `vacTraces` and `vfrRoutes` unless asked for the real one (`real_found`, `real_relu`, `real_vfr`); then the REAL function of aerodb.js runs, `vacFound` and `vacTraces` through a test launcher at the door of the page whose answers are built by the REAL reader of the launcher (`base/charts` `page`, `traces`: tools/aero_traces.py over an invented traces.json), `vfrRoutes` over an invented `sia/vfr/<ICAO>.json` of the data folder; the frame's own launcher is kept (never a second one without `info()`). The procedures drawn (`aerodb.procedure`) are never replaced (14 cases through `_open_proc`); only `aerodb.procedures`, the list, is.
  in closed values (any other value is « not said »), the `hand` (only when the reader gives ONE: `MD` right, `MG` left), the `page`, the `phase` (`arrival` / `departure`;
  `mixed`, `unknown`: none) and the family (`aircraftTypes` exactly `['helicopter']`: the helicopter ink; anything else, `all` first: the aircraft ink — never a third
  colour). A found track with a hand gets **an arrow at its end** (the painter's `'end'`), solid like its stroke: its direction comes from the hand, never guessed — a left circuit runs counter-clockwise seen from above, a right one clockwise (`handOrder`: the signed
  area of its points, longitude scaled by the cosine of the latitude), its points turned over when they run the other way; a track with no area (under 5 % of its box: a
  straight line) has no direction to say and no arrow. A DEPARTURE with no hand from the reader has the same head at its end when its sense can be told from its ends (the ergonomist, 31 Dec 2026; case K3631; `circuits.js` `outbound`, `lib/label_place.js` `farEnd`): one end at least 1.5 times nearer (`DEPART_RATIO`, a departure leaves the aerodrome by definition; case K3639) the reference point of the aerodrome than the other, the segments ordered so that the far end comes last; else no head. « arrivée » / « départ » (the words `ptArr` / `ptDep`) are written on it only when the reader gives the phase.
  **One hand, one place**: `vacCircuitsSanitize` keeps the `onTrace` of each runway (`{ hand, id, page }`), and `handArrows` draws no arrow at the end of a runway for a hand
  that is on a found track the Map DRAWS with its arrow (same page, id and hand; VFR view); a track not drawn (its page judged wrong, a reviewed track that wins, the box
  off) leaves the hand at the end of the runway, never lost. The verdict of the runway and the card's line are unchanged. Cartes (`given`) is not concerned.
- **The verdict on the found tracks is per page** (SOG-0960, the ergonomist, 18 Dec 2026; case K1968): AeroDB serves the tracks of a page judged good `judged: 'good'` and none of a page judged wrong. A track of a page judged good is drawn SOLID (`reviewed`), one of a page not judged hollow (`unreviewed`); on the same aerodrome both, each in its state — a gesture of validation never removes information. The tag of the Map says « VFR, à vérifier » as soon as one track not judged is shown, « VFR, relu » when all those shown are judged good (or reviewed); the card then has the sentence of the reviewed (« La carte VAC fait foi. »). Per aerodrome, the found tracks give way only to the reviewed traces of the tracing tool (`vacTraces` ok).

- **The flight's choice at the top of the card**: for the aerodrome that is the flight's departure and / or arrival, a row per side
  (`.mp-ad-proc[data-proc=dep|arr]`) — "Departure : runway 03 · SID XX1A · transition TRA", "Arrival : runway 31 · STAR … · APP …"
  with the source's state, "none" when the pilot chose none, "not chosen yet" otherwise — and a **Change** button, `data-go` =
  `fuel?focus=dep` or `fuel?focus=arr` (the module's own link handler sets the address). The map writes nothing.

- **The title of the card** (SOG-0850, the ergonomist, 9 Dec): « LFXA · Grand Terrain Inventé », the code and the name (`adLabel`, the shared rule of the name), the code alone without a name; between the two, the nature that AeroDB gives the aerodrome, every nature by one rule — `ulm`, `planeur`, `piste`, `altiport`, `hydro`, `ferme` (`natureOf`, read on what opened the card — the touched aerodrome, the search's proposal — else on the record of the flight or of the view), in the words of `natureWord` in the screen's language, never a word of ours: « XXFE · fermé · Terrain Inventé » (the ergonomist, 23 Dec 2026; case K2861; the line is cut from its end, `fitTitle`, so the nature stays before the name; case K2865: « XXUL · plate-forme ULM »). The proposal of an aerodrome in the loupe of the Map says it too, right after its code (`find.js` `natureText`: « XXUL plate-forme ULM · Nom · aérodrome »; case K2865). That word is never cut (`wholeWords`, the ergonomist, 24 Dec 2026: no proposal without its nature, and a word cut by « … » is not read): the row of an aerodrome with a word is laid in three pieces on one line — its head (the code, or the name of an aerodrome without a code), the word, the rest — and only the NAME takes the ellipsis, never the word nor the code; the text of the row is unchanged (case K2895, the word measured whole by its width at 390). The loupe MERGES its aerodromes (the ergonomist, 24 Dec 2026, way A; case K2895): AeroDB's suggestion first (`aerodb.suggest`), in its order (`adRank`, no second sort of ours), then the aerodromes WITHOUT an ICAO code that only `coordsAll` and `aerodb.find` know (an openAIP site), after it, without a duplicate; every aerodrome passes ONE call, `said` → `AeroDB.proposal(ad, how)` (`how`: 'code' its full code, 'exact' its full name, 'name' otherwise) → `{ shown, word }`: proposed or not, and its word — no rule of nature in the Map. So the name of a closed aerodrome is not proposed, its full code is, with « fermé »; « Points de report VFR » is a subheading of the VFR content (the card also carries the procedures and the charts).
- **« Cartes »** (SOG-0850 lot 1, `ad_charts.js`; the mock-up version 2, ebdc7a472, visual contract; case D388) — on the card of ANY aerodrome, after the flight's choice and before the coverage and the VFR content:
  - the VAC, the ADC, the ground movement chart and the parking chart as direct rows, only those that exist; then three closed folds with their count, « Approches · n », « Départs · n », « Arrivées · n » (`TX.chGrp`); a kind without a chart is not drawn. Each row is the row of « Cartes du vol » (`flight_charts.js` `rowHtml`): the title (the index of the pages, else the words of the kind; « AD-2.<OACI> » is not a title), « périmé » with its cycle, the symbol « Superposer » / « Retirer » for a calibrated page (the one laid chart of the Map, `chart_overlay.js`); the form of the rows: « The block of the charts, redrawn » below;
  - the addresses come from AeroDB alone (`chartUrl` per record, the records of `procedures()` without the doubtful ones, the approaches listed once by `appChoices`, then the approaches given only as charts by `chartOnly`); one row per address: several records on one chart give one row, their names joined when the index gives no title;
  - more than seven charts in a fold: sorted by runway, a heading « Piste 27 » per group (`TX.chRwy`), the runways in the order they appear, a chart of all runways under « Toutes » last; seven or fewer: the plain list in the order of the records;
  - **what does not overlay says its CAUSE, once per kind, and « rien à superposer » is said nowhere** (SOG-0843, the ergonomist, 14 Dec 2026; case D417, D388, D393): the VAC read on this device and not calibrated: « VAC non superposable : son calage automatique a échoué. Calez-la à la main dans Maintenance › Cartes. » (`TX.flCauseNoCal`, ONE phrase with the acronym as its parameter, `{s}` = VAC, VACH or IAC: the ergonomist, 14 Dec 2026, no twin texts; written by `flight_charts.js` `noCalHtml` alone, the last words `TX.flNoCalWhere` a link to `?app=maintenance#data?view=planches`, the entry Maintenance › Cartes of the frame: the relay, 15 Dec 2026, no cause without a way out; said only where the index of the pages is read, the workstation of the launcher, where that entry exists; case K1780), or, only when `pdf/status` says the reading of the PDF is not installed on this launcher (`AeroDB.pdfReady`, group `vectors`), the cause of the PDF reading and its gesture, ONE sentence from `frame/lib/pdf_cause.js` (« La lecture des PDF n’est pas installée sur ce lanceur. », « … est trop ancienne. », then, for these two, « Sur le poste du lanceur, lancez installer_bibliotheques.cmd, dans le dossier de la suite, puis relancez le lanceur. » ; too recent has its own line and no gesture: « La lecture des PDF de ce lanceur est trop récente pour la suite : mettez la suite à jour. Si elle est à jour, cette version n'est pas encore vérifiée. »; the name of a library is never said); the approaches: no line of the fold any more (SOG-0843, the ergonomist, 14 Dec 2026; AeroDB 046645c3bc; case D431) — EACH approach chart without « Superposer » says ITS cause on its row with the phrases of the VAC, the acronym IAC as their parameter — no new text (the ergonomist, 14 Dec 2026; `chart_overlay.js` `whyNot`, `data-chart-why`, in the place of the line of a kept chart): no page linked to its records read on this device « Carte IAC pas encore sur ce poste : ouvrez-la, le lanceur la garde. » (`TX.flVacAbsentOne`, `{s}`); otherwise « IAC non superposable : son calage automatique a échoué. » (`TX.flCauseNoCal`), whatever AeroDB's reason (`page.why`: few-graduations, not-aligned, no-frame, contradicted — a fact for Maintenance › Cartes, never a word of the Map); several calibrated pages are never a cause: without a key chosen by AeroDB (`procedures[id].overlay`), EVERY calibrated page linked to the record has its row and its gesture (`overlaysOf`, the rule of lot A); a chart the launcher is still reading says that first; nothing under the SIDs and the STARs; the atlas absent from the workstation: the head line of SOG-0851. Only when the calibration is known (`chartPages` « ok », « Superposer » offered, the charts of the aerodrome read); otherwise the cause in the same place, never nothing (SOG-0850, D393): `chartPages` « no-launcher » → « Pas de lanceur sur cet appareil. » (`TX.adChNoLauncher`, four languages), « paired » → « Les cartes se superposent seulement sur le poste du lanceur. ».  The cause of the PDF reading is the FIRST that holds, with no sheet read required (a launcher without the reading of the PDF reads none: the terrain is « unread » and « Cartes pas encore lues. » gives way to it, one line); case D417, sub-case « no sheet read, pdf false ». Laying a sheet leaves the view where it is (SOG-0967, the user's word of 18 Dec 2026, which withdraws the framing of 14 Dec; case K1965); « Voir » frames it, and the note « Carte posée hors de l'écran. » offers « Voir » when the sheet lies wholly off the screen. The Départs and Arrivées folds say, as the approaches do, « Cartes de départ et d’arrivée : pas encore superposables. » (`TX.flCauseSidStar`, `data-cause="sid"` / `"star"`) at their bottom while none of their rows can be laid and the calibration is known (D388).
  - **a list of CHARTS** (LFRN, the ergonomist, 20 Dec 2026; AeroDB 0b59e5e70b; cases K2198, K2220): a record whose chart AeroDB does not name (`chartUrl`
    detail `chart: false`: two charts of the runway fit, never guessed, the address is the coding page of the record) makes NO chart row, neither in its
    fold nor as the chosen procedure: its candidate charts are on their own rows; a coding page never shows under a chart title. A row is named by its
    words, never by a title taken from the FILE name of its chart (`titleFrom: 'file'`, « AD_2_LFRN_IAC_RWY28_RNP »: `indexTitle`, the rule of
    `vachTitle`). A chart that exists only as a chart, opened from its row, is rewritten without reopening the card: « gardée sur ce poste, calage en
    cours », then « Superposer » once read (`openTap`, `awaitRead`; K2220, K1782 for the row of a record).
  - **the phrase a: one TRUE cause per chart, overlay by the chart** (the relay and the ergonomist, 15 Dec 2026; AeroDB 929f535928, cb558e94ca; cases K1782, K1783, K1784, K1785, K1786): a procedure row (SID, STAR, approach) takes the sheets of its record (`overlaysOf`: the key of AeroDB or the linked pages) and, FAILING them, those of ITS chart (`flight_charts.js` `procLays` / `filePages`: the current pages of the index whose `titleFrom` is « file », whose `title` is the published file name of the row's address without .pdf, of the same cycle; the genre SID, STAR or IAC) — overlaying needs only the chart and its calage, the key `sha256:page`; the record serves only to trace the procedure (« superposer, c'est poser l'image calée »). A chart carrying several procedures is ONE row (`procRows` groups by address) and one sheet laid at a time (`S.laid`). An approach row without « Superposer », where the index is known, says its cause: read here and not calibrated, or calage failed → `noCalHtml` with its link on ITS page (`&icao=&sha=<64 hex>[&page=n]`, `chartsHref`); of a past cycle (the ergonomist, 16 Dec, after AeroDB's facts: « Lire les cartes » reads only what is on the workstation and brings no absent chart; the data know nothing of the cycle of the flight) — the cycle of the entry compared to the workstation's (`chartsLocal().cycle`, `.outdated`): the workstation stayed at the old cycle → `TX.flCauseOld` « Carte {s} d’un cycle passé : ce poste n’a pas le cycle en vigueur. Mettez la base à jour dans Données. » (the ergonomist, 16 Dec: the button of the head of Données is not named — « Mettre à jour » or « Tout mettre à jour » as there is to redo, a name written hard would point once in two at an absent button; « Données » a link to `?app=maintenance#data`, `oldHtml`, `DATA_HOME`; « la lecture des cartes suit d'elle-même » is not written: no case plays that gesture), short « cycle passé, poste pas à jour »; the workstation up to date and newer than the entry → `TX.flCauseGone` « Carte {s} citée par le vol : elle n’est plus publiée dans le cycle en vigueur. », no gesture nor promise, short « plus publiée » (K1783). The row is NOT replaced by a chart of the same name of the cycle in force (to the plan). Absent → what OPENING gives, `TX.flCauseAbsent` « … ouvrez-la, le lanceur la garde et la lit. » (read at once, always — AeroDB e7245973e0: « calage en cours » until it is read, then « Superposer »); no cause sends to « Lire les cartes » (case K2024). « Reliée à aucune procédure » is said on no row. Two rows or more of one list with one cause: the short cause in grey on each row (`TX.flCauseShort`, `.mp-fl-short`) and the sentence once at the foot in the plural (`TX.flCauseMany`, `causeFoot`, `data-cause-foot`), the failed one with its link on the Cartes of the aerodrome. The terrain not all read: « Lecture des cartes de ce poste en cours. » (`TX.adChReading`, `data-charts-unread="reading"`) while `AeroDB.chartReadCause` says « reading », else « Cartes pas encore lues. ». The wait after the gesture (`awaitRead`) takes the aerodrome of the row (`data-icao`), not only that of a VAC's name; **K1787**: a SID or STAR row read here (its page in the index, `filePages`) and not calibrated says the cause AeroDB gives its pages (`causeWhy`): `no-auto` → `TX.flCauseNoAuto` « {s} non superposable : pas de calage automatique pour ce genre de carte. » for a kind the reader does not try; since AeroDB dcad890aac (16 Dec 2026: SID and STAR in `AUTO_KINDS`, calibrated by the graduations of their plan like an IAC) a SID or a STAR gets a cause of failure instead and says « son calage automatique a échoué » as an approach, and a calibrated one has « Superposer » and « calage automatique, à vérifier » (case K2997 keeps the manual on this); the `no-auto` cause is the row `no-auto` of the common table (`frame/lib/kept_charts.js` `uncalCause`, one source for the Map and Maintenance › Cartes; the twin `TX.flNoAutoWhy` is gone, the ergonomist, 22 Dec 2026), followed in the sentence (no extra height) by the gesture of `calibrateGesture(at, { level, launcher })` « Caler à la main » (`calibrateHtml`, `data-calibrate`; since the user's word of 22 Dec 2026, « on peut vérifier un calage, mais pas faire un calage, si le calage auto a échoué », EVERY chart not calibrated offers it after its cause — no-auto, automatic calage failed whatever the cause, calage judged wrong; the sentences end on their cause, « Calez-la à la main dans Maintenance › Cartes » is gone; K2376): the address of ITS chart in Cartes with `&hand=1` (the foot of a group: the Cartes of the aerodrome), or greyed with its reason « — Au niveau Courant (Réglages) » / « — Sur le poste du lanceur », the motif of the gestures closed by the level; an absent SID or STAR says nothing; **K1788** (the ergonomist, 16 Dec): ONE mechanism for all genres, `chartCause(r, pages, local, icao)` — a SID or STAR absent from this workstation says its cause as an IAC (`absent`: read, it says `noauto`; `old`), the row during the read `TX.flChartReadingRead` « gardée sur ce poste, lecture en cours » (never « calage en cours »); the fold line « Cartes de départ et d’arrivée : pas encore superposables. » and its key `TX.flCauseSidStar` are gone (it announced a lot instead of saying a cause);
  Below the Complet level, « Données » in that sentence opens AeroDB's full block IN PLACE under the line (`baseAbsent({ home })`, `AeroDBBaseAbsent.paint`, `flight_charts.js` `dataTap`, `modules/fuel/in_place.js`): the sentence stays whole, the block names the sites and updates the base with its progress; at Complet the link to Données (the ergonomist, 21 Dec 2026; K2374).
  - **the second drawing of a VAC covered in white** (the user, 14 Dec 2026: « un blanc. plus simple, plus efficace (on ne donne pas l'apparence d'un cartouche troué) »; AeroDB 55ece7dfb and 69ed470db `georef.blank`; case D432): the plan of the aerodrome printed under the chart — only a plan, known by its north or its scale; AeroDB leaves out the written dimensions of a helicopter surface, what lies beside the plan's frame and a page without a mark — is given by AeroDB as 1 to 4 rectangles [x0, y0, x1, y1] in the frame of `box`; `chart_overlay.js` keeps them (`blankOf`: inside the box, four at most, else none) and `render` fills them with the colour of the paper (#ffffff), no border, INSIDE the drawing before it is cropped — the fill follows the transparency of the laid chart;
  - **n calibrated sheets, one row each** (SOG-0843, 14 Dec): `chart_overlay.js` `overlaysOf` returns EVERY current calibrated page of the kind (the two sheets of an atlas VAC, two charts of one kind from two files), in the order of the files of the index then of their pages; `flight_charts.js` `sheetRows` makes one row per sheet, named by its TITLE read in the index (`titleFrom` « page », never « AD-2.<OACI> »), else the words of the chart and « page n » (`TX.flSheet`), n the PAGE NUMBER of the sheet in the PDF, the number of Maintenance › Cartes, never its rank among the calibrated sheets (the ergonomist, 23 Dec 2026; case K2715: before, « feuille n » counted the calibrated sheets, and a sheet changed its name when another page got calibrated); one name for a sheet, `chart_overlay.js` `sheetTitle`, on its row, on the chip of the chart laid and when it is laid again at the mount (`layAgain`); a VAC (VACH) whose only calibrated sheet is one of several map pages of its file (current, not judged « pas un plan ») says its page too; everything that keeps a sheet (the chart laid, its failure, the view kept) keeps its key (sha256, page, drawing), never a rank; a procedure's sheets too (case K2752): the pages linked to its record (`procedures[id].pages`, (sha256, page) only) are EACH of their sheets, the plan included, and the key AeroDB chose (`overlay`, always a whole page) lays that page, never the plan of the same page listed before it; **the other pages of a VAC said in ONE grouped line** (the ergonomist, 23 Dec 2026; case K2716): when at least one sheet of the VAC is calibrated, `flight_charts.js` `vacMore` counts its current whole pages read on this workstation WITHOUT calage, except those judged « pas un plan » in Cartes (`cause: 'not-a-map'`: the reader alone does not tell a page of text from a chart), and puts under the last calibrated VAC row one line in ordinary ink, « {n} autres pages de cette VAC ne sont pas calées. » (`TX.flPagesUncal`, singular and plural by `frame/lib/plural.js`), a link to the first of those pages in Maintenance › Cartes (`chartsAnchor`), no « Superposer »; silent at zero; with no sheet calibrated, the cause of the VAC as before; each row carries its own « Superposer » / « Retirer » beside its link (the key of a row is `<sha256>:<page>`, and `<sha256>:<page>:plan` for the plan of a page); **the plan of a page has ITS row** (the ergonomist, 19 Dec 2026, LFRN; case K2112): the whole page covers its plan with a white plate (`georef.blank`), so the key of a sheet is (sha256, page, drawing) in `overlaysOf` (deduplication, order: the plan just after its page, and the id), and the row is named by the title of the row of its page followed by « · plan du terrain » (`PLAN_WORD` of `frame/lib/kept_charts.js`, the one source, read by Cartes too); « feuille n » counts the whole pages only; one chart laid at a time, laying one removes the other with no question; **an UNCALIBRATED plan sheet has its row too** (SOG-1000, the ergonomist, 31 Dec 2026; case K3663): the page entry `drawing: 'plan'` without calage that AeroDB gives for the inset of a VAC or VACH (`chart_overlay.js` `insetsOf`), not judged « pas un plan », gets one row right under the row of its page (without a row for its page, under the last row of its kind), named as the calibrated plan sheet (`sheetParts`), its title opening the chart like the others, with its cause (`uncalWhy`; without a runway, the key of an inset, « pas de piste pour la caler ») — « gardée sur ce poste, non calée » (`TX.flChartKept`) when none is known — and « Caler à la main » on that sheet (`&drawing=plan`), no « Superposer » (`flight_charts.js` `insetRows`); the grouped line of the other pages of the VAC stays under the last sheet. The word of a plan sheet comes from Cartes, never from a criterion of the Map (the ergonomist, 31 Dec 2026: « plan du terrain » is false for the inset of a heliport): `planWordOf` (`frame/lib/kept_charts.js`, BUGS, K3662) — « encart » for a heliport (nature VACH, or a file named AD-3), « plan du terrain » otherwise; `namedSheet` keeps the kind of the row and the name of the file for it, never shown. Each row carries its state and its link glued to it: when an uncalibrated inset follows its page and the VAC (VACH) says its cause (« VAC non superposable : … Caler à la main »), the phrase goes on the row of the page (`termBody`, `say`), never under the row of the inset; without an inset, its place under the list, unchanged. The two links open two different sheets (the page, the plan), so two links. The line of cause that was here (« Aucune carte de ce terrain n’est calée : rien à superposer. », « Cartes non calées : pas de surimpression. ») is gone.
  - charts on the disk not read yet (`chartsLocal().aerodromes[icao] === 'unread'`): « Cartes pas encore lues. », never « aucune carte »; — gone when EACH chart of the aerodrome in `chartsLocal().unread` says its state on its row (the ergonomist, 19 Dec 2026, the rule of Cartes; case K2055): a chart kept and not read (`failed`, `no-library`, `unread`) says in grey under its title the line of `keptState` (frame/lib/kept_charts.js) without its name (« lecture échouée, lecture trop longue », « pas encore lue »), « calage en cours » while the launcher reads it; a chart not read that no row shows keeps the general sentence; the atlas of the VACs absent from the workstation: the head line of « Cartes du vol » (SOG-0851) at the top of the section;
  - on a phone the sheet is pulled up (position « expanded ») when the section appears, once per pinned aerodrome; the folds keep their opening when the card is drawn again (`data-keep`).
- **The block of the charts, redrawn** (SOG-0850, the ergonomist's rules of 9 Dec, the sketch `esquisse_plis_390.png` accepted by the user: « tu peux y aller sans maquette »; case D389) — ONE block, `flight_charts.js` (`foldData` reads, `termBody` / `listHtml` / `rowHtml` draw), the same in « Cartes du vol » and in « Cartes » of the aerodrome card (`ad_charts.js` keeps the card's state and gestures only):
  - **one line per chart**, 38 px on a phone, 32 px with a mouse (`.mp-fl-row`): the **title is the link** (the original in a new tab; the whole line is the target except the symbol; a long title cut at its end), then « périmé », then the symbol; no « Carte » button;
  - **the title**: a chart whose GENRE is known (VAC, ADC, GMC, APDC) keeps the words of the suite (« Carte à vue (VAC) », « Carte d'aérodrome (ADC) »,
    « Stationnement (APDC) », « Mouvements au sol (GMC) »; SOG-1030, the ergonomist, 1 Jan 2027: a VAC page whose header is not recognised is a « Carte à vue »,
    « Approche à vue (VAC) » only when AeroDB marks the page `sight: 'approach'`, « Atterrissage à vue » when `landing`; K3635, K3739), never the title of the index; the index title serves only what tells a procedure apart (« ILS RWY 27 »);
    the chip of the laid chart takes the same title; **a landing page** (31 Dec 2026, case K3635; the user, LFBD « ATTERRISSAGE A VUE »): a VAC (VACH) page that AeroDB marks `sight: 'landing'` takes, instead of the words of the kind, « Atterrissage à vue (VAC) » (« Atterrissage à vue hélicoptères (VACH) », `TX.flChartLanding`), its « · page n » kept; decided in ONE place, `chart_overlay.js` `sheetParts` (its row in « Cartes du vol » and in « Cartes », the chart laid and laid again); a title read on the page stays; a row that carries no sheet (nothing calibrated: the whole file) keeps the words of the kind;
  - **« périmé » is said ONCE**, at the highest level wholly out of date of one cycle: every chart of the aerodrome → one line under « Cartes » (or at the top of the
    aerodrome's fold in the panel), in the warning colour, « Cartes périmées : cycle du 26/11/2026. » (« Cartes périmées. » for an unknown cycle), no mark on a
    row nor a heading; else a whole sub-fold → its heading, « Approches · 7 · périmées », then « · cycle du … » when it fits on the heading line (else nothing:
    the heading is one line high); else the row alone → « périmé », without the cycle (the cycle in the tooltip, after the sense). The chip of the laid chart
    keeps « périmé » and its cycle;
  - **« Superposer » is a symbol** on the right: the icon `overlay` of `frame/lib/icons.js` (two offset squares, the one behind dotted; outline: « Superposer »; filled and tinted: « Retirer », `aria-pressed`, the ink `--sog-accent-ink` on `--sog-accent`), its name as `aria-label` and `title`; 32 px on a phone, 28 px with a mouse; absent when the page is not calibrated. « périmé » and the symbol are independent: a page of an old cycle AND calibrated carries both (`overlayOf` keeps the old pages);
  - **three levels without nested boxes**: the fold of an aerodrome (a tinted band, bold), the sub-fold (a light uppercase heading, no frame, `.mp-fl-sub`), the rows (thin separators); the content of a fold shifted right with a vertical rule (`.mp-fl-in`), a sub-fold once more (a dashed rule);
  - **the content and order of ebdc7a472** in both places: the direct rows, then the sub-folds of the other procedures of the aerodrome, by kind — on the card « Approches · n », « Départs · n », « Arrivées · n »; in the panel the departure fold « Départs », the arrival « Arrivées » and « Approches », the alternate « Approches »; a kind one procedure of which is chosen for the flight keeps it as a direct row and its sub-fold says « Autres approches · n » / « Autres départs · n » / « Autres arrivées · n » (`TX.flOther`); at the arrival the procedures of the chosen runway first; by runway beyond seven; the lines « non calées », « rien à superposer », « pas encore lues »; the count of an aerodrome's fold in the panel counts all its charts, sub-folds included;
  - a sub-fold opens and closes on a tap, the others staying as they are; its state is kept in the Map's state (`S.chSubOpen`, per place, aerodrome and kind) across the redrawings.

- **Data**: the reporting points of the published base (`aerodb.vrp({ lat, lon, radiusNm: 30 })`: those whose id carries
  the aerodrome's prefix, "MN-" for LFMN, otherwise those within 15 NM), deduplicated by `MapsRender.dedupeVrp` (same code
  within 0.5 NM: the richest description, then the prefixed id); then the VAC compilation when imported
  (`aerodb.vfrRoutes(icao)`, `sia/vfr/<ICAO>.json`): its sequences, instructions, manual vertices and the points the base
  does not have. Both read once per aerodrome and kept for the session.
- **One point, one row, one drawing**: VAC points merged by code (case-insensitive); a VAC point joins the base point given
  by `vrp`, else the base point of the same code within 5 NM, else the nearest base point within 0.6 NM; it is drawn once,
  at the base's position with the base's name; "VAC position n NM away" (four languages) when the VAC's position differs by
  more than 0.5 NM; the VAC code in its tooltip when it differs; restrictions kept. Only unmatched VAC points and manual
  vertices are added. While an aerodrome is shown, `render.draw({ hideVrp })` leaves its VRPs out of the VRP layer.
- **Codes and colours**: each point is labelled with its short code only (`MapsRender.vrpCode`: "BD-EA" → "EA",
  "MN-H-HE" → "HE"), the long name in the tooltip, the list and the preview; fixed wing in `--sog-fg`, rotary wing ("-H-"
  in the base's id, `vrpRotary`) in green `#2e7d32`; sequences and tracks from the VAC in teal.
- **Which aerodrome**: `render.draw()` returns the aerodromes drawn with their screen position; one is under the pointer
  within 12 px. Tap targets (22 px): first a reporting point (the highlighted ones, then those of the VRP layer: the
  aerodrome of their prefix within 30 NM, else the nearest within 5 NM), when nearer than an aerodrome — its aerodrome is
  pinned, the point first and in bold in the list; a VRP without aerodrome gives its own tooltip (code, name); then an
  aerodrome. Both before the tooltips and the airspaces list. **SOG-0310** — the touch zone of an aerodrome is `TAP_R` = 22 px (44 px across) at any
  zoom; the flight's **departure and arrival come first** of all (`endAt`, before the reporting points, the proposed routes, the navaids and the ground lines: drawn as aerodromes or only as the
  ends of the route); at the ground zoom a touch **anywhere in the footprint** of an aerodrome opens its card (`fieldAt`: the box of its runway thresholds and, when its ground is drawn, of its taxiways
  and stands, widened by `TAP_R`; the smallest box if several), after the ground lines (a taxiway or a stand touched keeps its row in the ground panel).
- **Hover** (mouse; barb, airway box and airspace label first): preview of the aerodrome's points and sequences, tooltip
  "LFMN NICE COTE D'AZUR · 21 reporting points · 5 VAC sequences: tap to see them", or "… · VAC sequences: not imported".
- **Tap or click** (not in Edit mode, not on a mission map): the aerodrome is pinned; when its points span less than 160 px
  the map fits them (aerodrome included, zoom 11 at most, room left for the sheet; the user's camera then); its content in
  the sheet, title "LFMN: VFR reporting points": "Reporting points (n)" with "(black: aeroplanes; green: helicopters)" when
  both kinds are there, one line per point (coloured code, name, restrictions); without the compilation "VAC sequences: not
  imported" and nothing else; with it the warning "Extracted from the VAC charts, to be checked: this is not the published
  route, the VAC chart prevails", the counts, the sequences in text ("LFBD – NA – NE (page 6)", identical ones once, "(some
  may be only part of a route)" when any is `fragment`), the instructions one folded block per page; the analysis line and
  notes, each route with its name, codes and pages, runways, default altitude, minimum visibility and "one way" when read,
  the omission note, the count of manual vertices ("…, accuracy not guaranteed", or "within n m"), the points with a
  restricted use with their restrictions (drawn with a dashed ring). A first-format file is read the same way. Points and
  sequences stay highlighted while the content is open.
- **Drawing**, on top of the route (teal): a route with an interpreted geometry follows it (long dashes, manual vertices as
  small dots), the others short dashes between their known points; never a line to the aerodrome's centre; an arrow at the
  end of a route only when `direction: 'forward'`; each point ringed and named with its short code; "VFR, to be checked" in
  italics under the aerodrome (it names the object, not its source: the ergonomist, 14 Dec 2026); the aerodrome's reference point not drawn.
- **Coverage line** (§ 6.11): when `aerodb.coverage` exists, the content opens with a line saying what the device holds of the aerodrome's
  procedures (pin, level, reason, outdated, counts), after the runway and procedure rows of the flight.
- **VFR mode**: departure and arrival (four-letter codes) are shown anyway, drawing only.

## 17. Designs, day and night

- The module's own style only places things; colours come from the frame's tokens: `--sog-bg` (map box), `--sog-chart-bg`
  (profile, tooltip), the frame's primitives for buttons, cards and the sheet.
- **Canvas**: `MapsRender.tokens()` reads `--sog-chart-bg`, `--sog-bg`, `--sog-fg`, `--sog-muted`, `--sog-chart-grid` and
  `--sog-accent` on `document.documentElement`; night is a chart background darker than 45 % luminance.
  `MapsRender.themed(ctx, tokens)` wraps the 2D context: white (backgrounds, halos, label boxes, any alpha) →
  `--sog-chart-bg`; ink → `--sog-fg`; greys → `--sog-muted`; rules → `--sog-chart-grid`; at night a dark cartographic
  colour is lightened by 45 % toward white, alpha kept; other cartographic colours pass unchanged. The cursor is
  `--sog-accent`. The plain background: sea `--sog-bg`, land `--sog-chart-bg`, borders `--sog-chart-grid`.
- A change of `data-design`, `data-tone` or `prefers-color-scheme` reads the tokens again; a change of night switches the
  base style; then the map and the drawings are redrawn.

## 18. Addresses and DOM contract

**Addresses** (`ctx.query`): `#maps` (the current flight); `#maps?mission=<ID>&map=<file>` (§ 15); `#maps?tune=1`
(§ 14); `#maps?choose=dep|arr&icao=<ICAO>` (§ 5.1, consumed at mount); `#maps?view=<west>,<south>,<east>,<north>` (the initial camera, degrees; tests and links). The dual view
(`?with=fuel`) is the frame's. Links out: `#fuel?from=maps&focus=route`, `#atmosphere`, `#settings`.

**DOM contract** (read by the tests and the frame; class and attribute names are part of the module's interface):

| Element | Contract |
|---|---|
| root | `section.f-module[data-module="maps"]`, class `f-sheet`, `data-sheet` = `collapsed` / `default` / `expanded` (the primitive's), `.mp-tuning` on the tuning page |
| map box | `.mp-box` holding the MapLibre container `.mp-map` and the aeronautical canvas `canvas.mp-over`; `.mp-map` carries `data-zoom-eff` (effective zoom), `data-kept` (counts kept), `data-cursor-nm` (cursor distance, NM) |
| overlay buttons | `.f-ov-btn[data-mp=route\|fit\|mode\|edit\|follow\|add\|undo\|layers]`; modes panel `#mp-mode-opts`, its buttons `[data-mode]` |
| sheet | `.f-sheet-panel`, `.f-sheet-head` (`.f-sheet-head-bare` when bare), `.f-sheet-grip`, `.f-sheet-title`, `.f-sheet-close`; contents body `.f-sheet-body.mp-dbody` with `data-kind` = the content's kind (`layers`, `lv`, `ad`, `weather`) |
| chips | `.mp-chip[data-view=profile\|weather]` and `.mp-chip[data-legend]`; legend overlay `.mp-legend`, rows with `.mp-lg-sw` / `.mp-lg-svg[data-key]`; "Whole flight" `.mp-whole` |
| profile | `.mp-dprof` (the sheet's drawing area) > `.mp-prof` (`role="img"`) > `canvas.mp-pc` (the drawing) and `canvas.mp-pcur` (the cursor); `canvas.mp-pc` carries `data-axis="1"` (last distance row inside), `data-marks` (route points drawn), `data-window` (`from,to` NM), `data-scale` (`bottom,top` ft), `data-plot` (left, right px), `data-ticks` (NM) |
| weather cut | body `data-axis="1"`, `data-window`, `data-top` (ft), `data-strips` |
| strip, notes | `.mp-strip`, `.mp-notes` (not shown at the default position); the strip takes no room while empty, and on a phone in portrait it lies on the top of the profile, which keeps its height under the finger (K3490) |
| airspaces | `.mp-lv` (content), `.mp-lv-col` (graph column), `.mp-lv-list`, `.mp-lv-n`, `.mp-lv-name`, `.mp-lv-lim`, `.mp-lv-unk` (unreadable ceiling), `details.mp-lv-also` |
| choose mode | `.mp-box.mp-choosing` (the base map dimmed); body `.mp-dbody[data-kind=choose]` > `.mp-ch[data-family]` > `.mp-ch-chips` (`.mp-ch-chip[data-rwy]`, `aria-pressed`) and `.mp-ch-list` of `.mp-ch-row[data-id]` (`data-id=none` first; `data-hl`; `--c` the hue) |
| tooltip | `.mp-tip.mp-hover`, its "Aussi ici" line `.mp-also` |
| Layers | `.mp-layers` (the content, kept by the module), the complexity block `.mp-l-detail` (no figure: « moins » / « plus » at its two ends, `[data-cx-end=less|more]`, the ergonomist, 29 Dec 2026, case K3334), help `#mp-detail-help`, boxes `[data-layer=<key>]`, "Around the flight only" `.mp-l-main` (first), the selectors `select.mp-pick` and `select.mp-mappick` (last) |
| VFR, point card | `.mp-vfr-pts` (points list); the chosen runway and procedures of the flight's aerodrome `.mp-ad-proc[data-proc=dep\|arr]` with its `[data-go="fuel?focus=dep\|arr"]` button; the route point's card `.mp-tip.mp-pcard` (`role="dialog"`) |
| empty state, links | `.mp-empty` (card in the map area); buttons `[data-go=fuel\|settings]` |
| tuning | `.mp-tune`, rows `.mp-tune-row` |

## 19. Invariants

1. The module writes only what § 2.2 lists; `airline/map_profiles.json` only at the Full level (§ 14).
2. A module file is never read from outside `modules/maps/`, the frame's libraries or the files `meta` declares (the
   service worker keeps only those); V2 files are copied into `lib/` with their origin in a header line and their
   divergences stated here.
3. No interface text in `render.js`.
4. The plain background always works offline once seen.
5. Longitudes: the route is unrolled before any calculation or drawing; no service, cache or file ever sees a longitude
   outside [-180, 180[.
6. Nothing of the map is redrawn or resized while the sheet moves; MapLibre never resizes itself.
7. Nothing is drawn between the frame's header and the map, nor over the map outside the frame's overlay layer, the light
   tooltip and the route point's card.
8. A chip is never hidden; the head's chips are always three.
9. The ETA and the planned position are derived (§ 13), never read from `progress`; "started" is `started.at`, never the
   presence of `progress`.
