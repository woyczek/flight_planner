# maps — integration

How the frame mounts the map module and what it needs from the frame, aerodb and fuel. Specification:
[SPEC.md](SPEC.md). Decisions: [DECISIONS.md](DECISIONS.md).

## 1. Declaration

```js
export const meta = {
  id: 'maps', apps: ['pilot'], level: 1,
  fixed: true,                                   // the fixed, full-height view (frame INTEGRATION § 9.2); no help card (the frame
                                                 // draws none for a fixed module: `help` is not set); the header's "?" opens
                                                 // #help?m=maps with the anchor given by ctx.helpAnchor (SPEC § 4)
  reads: ['pilot/', { prefix: 'missions/', policy: 'reference' }, 'cache/maps/', 'airline/'],   // weather: ctx.weather (§ 8)
  writes: [{ prefix: 'cache/maps/', policy: 'cache' },              // mode, layers, complexity, device thresholds
    { prefix: 'pilot/', merge: 'record' },                          // the current flight, edited on the map (SPEC § 12)
    { prefix: 'airline/map_profiles.json', merge: 'record' }],      // the tuning page's "Save for the airline" (SPEC § 14)
  files: [/* the module's own files */ 'state.js?v=0', 'texts.js?v=0', 'style.js?v=0', 'screen.js?v=0', 'draw.js?v=0', 'data.js?v=0',
    'layers.js?v=0', 'sheet_view.js?v=0', 'profile_view.js?v=0', 'tips.js?v=0', 'lv.js?v=0', 'vfr.js?v=0', 'flight_time.js?v=0',
    'mission_view.js?v=0', 'weather.js?v=0',
    /* its libraries */ 'render.js?v=0', 'render_airspace.js?v=0', 'render_route.js?v=0', 'profile.js?v=0', 'mission.js?v=0', 'contours.js?v=0', 'lib/aero_symbols.js?v=0',
    'lib/vertical_profile.js?v=0', 'lib/profiles.js?v=0', 'lib/map_base.js?v=0', 'lib/axis_window.js?v=0',
    /* the frame's */ '../../frame/lib/js-yaml.min.js?v=0', '../../frame/lib/route_text.js?v=0', '../../frame/lib/current_flight.js?v=0',
    '../../frame/lib/flight_time.js?v=0', '../../frame/lib/flight_path.js?v=0',
    '../../frame/lib/time.js?v=0', '../../frame/lib/sheet.js?v=0', '../../frame/lib/geo.js?v=0', '../../frame/lib/icons.js?v=0'],
  lazy: ['edit.js?v=0', 'tune.js?v=0',            // the Edit mode, the tuning page: loaded at their first use
    'lib/maplibre-gl.js?v=0', 'lib/maplibre-gl.css?v=0',
    '../atmosphere/section.js?v=0', '../atmosphere/atmo.js?v=0', '../atmosphere/texts.js?v=0', '../fuel/winds.js?v=0'],   // the cut (§ 8)
  net: ['tiles.openfreemap.org', 'tiles.versatiles.org',           // called by MapLibre itself
    's3.amazonaws.com/elevation-tiles-prod']                         // Terrarium tiles (relief of the profile, hillshade, contours)
};
```

**The module's files** (recoded on 28 Oct 2026, SPEC § 1), all ES modules of `modules/maps/`, none above 60 KB:

| File | Concern |
|---|---|
| `module.js` | `meta`, `mount` (the screen's skeleton, the listeners), `unmount` |
| `state.js` | the mount's state `S` (live binding, `setS`), what lives for the page (`keep`), shared helpers, `got` / `need` for the lazy files |
| `texts.js`, `style.js` | the texts (four languages), the module's style |
| `screen.js` | the overlay buttons and which are shown, empty state, notes and notifications, flight summary, camera, MapLibre or plain background, design and night, the help anchor |
| `draw.js` | the drawing loop of the map (one frame per animation frame), projection across world copies, map size, hillshade, base-map place names, TOC / TOD, the shared route lines |
| `data.js` | the current flight, the path "route + procedures", aerodb's data for the useful area, the live view, the device's and airline's settings |
| `layers.js` | modes, zoom thresholds, the effective profile, the Layers content, the modes panel |
| `sheet_view.js` | the sheet: head, chips, legend, contents, Escape, `onSettle` |
| `profile_view.js` | the vertical profile, the common cursor, the strip, the window on the distance axis |
| `procs.js` | the chosen SID, STAR and approach: the trace, the constraints, the labels, the profile's constraint steps, the aerodrome card's rows |
| `tips.js` | tooltip, winds aloft, a tap on the map |
| `route_draft.js` | the route Fuel is typing (`route-draft`, § 4), bounded and drawn over the layers, never framed (SOG-1029) |
| `fire.js` | the group « Feu et secours » of Couches (SOG-1026, SPEC § 6.13): reads `aerodb.scoopZones()` and `aerodb.hospitalHeliports()` at the mount, draws the scooping sites and their card, gives `adHidden` the hospital codes |
| `lv.js`, `vfr.js` | the airspaces at a point, an aerodrome's VFR reporting points |
| `flight_time.js` | ETA labels, planned and actual positions, the progress line, Follow |
| `mission_view.js` | mission maps and the flight selector |
| `weather.js` | the weather cut: `ctx.weather.grid` in cache only, atmosphere's renderer, the cut's window, cursor and legend |
| `edit.js` (lazy) | the Edit mode and its writes |
| `tune.js` (lazy) | the tuning page `#maps?tune=1` |

The files import each other by plain relative paths (no `?v=`), so that `state.js` is one instance; the lazy files are loaded
with `import(new URL('edit.js?v=0', import.meta.url))` (`need`), and a drawing never waits for them (`got`).

## 2. What the frame must provide

- **The menu entry**: `{ id: 'maps', label: ['Carte', 'Map', 'Karte', 'Mapa'], icon: '⌖' }` in `APP.modules` of
  `frame/app.js`, after fuel (added by the module itself in lot 3, as the other modules did). `tools/csp_policy.py`
  reads `meta.net` from it. `modules/maps/test/index.html` also mounts the module on its own.
- **`meta.lazy`** (frame lot 8): files kept by the service worker at their first use, not at installation. MapLibre
  (1 MB) is only needed with tiles.
- **`meta.net`** (frame lot 8): the public hosts that a module's library calls directly, added to `connect-src` with
  and without a launcher. `worker-src blob:` (MapLibre's worker) is already in the CSP.
- `ctx.data` (read, `watch`, `list('missions/')`, record writes), `ctx.aerodb`, `ctx.weather` (§ 8), `ctx.t`, `ctx.notify`,
  `ctx.net` (Terrarium tiles), `ctx.identity.trigram`, `ctx.query`, `ctx.overlay` (`button()`, `over(el)`), `ctx.live.enable()`,
  `ctx.helpAnchor` (the paragraph of what is shown, SPEC § 4), `ctx.level` (the device's usage level, read only: the tuning
  page saves for the airline at the Full level only, SPEC § 14; added to the module context by this lot).
- `ctx.airline.transitionFt` (the airline's transition altitude, `airline/settings.json`): fuel already reads it; **the frame's
  INTEGRATION does not list it yet** (`ctx.airline` there: name, site, pages): to add there. Default 5,000 ft.
- **Escape**: the module takes it in the capture phase and calls `preventDefault()` when it closed something; the frame must
  then not leave the full screen (`defaultPrevented`): **to state in frame/INTEGRATION.md § 9.4**.

## 2 bis. Missions (V2 studio and generator)

- The module reads `missions/<l>_<FAMILY>/<ID>/mission<ID>.yaml` on demand ("reference": never pulled ahead; the
  folders hold PNG files, received texts and versions). It writes nothing there.
- Since develop ea077ae36 (v3 f799f8429), the studio writes the drawing fields: `maps[].profile_def`,
  `resolved_bbox`, `cycle`; `vertical_profile.profile_def`, `cycle`, `route_points`. The registry ignores them when it
  compares versions, and carries them over to a new version map by map.
- Built-in profiles: `modules/maps/lib/profiles.js`, generated from the studio by `tools/build_maps_profiles.py`. Run
  it again when `defaultProfiles` changes (`BASE_PROFILES_VERSION`).

- **Icons**: `frame/lib/icons.js` (`svg`), imported by the module; `wand-sparkles` added there for the map modes
  (owner: design, the frame session told).

- **Display profiles of the modes**: `airline/map_profiles.json` (read, followed; written by the administrator's tuning
  page `#maps?tune=1`), schema in SPEC.md § 4 quinquies. `meta.reads` has `airline/`, `meta.writes` has that file with
  the `record` merge. The pilot's `fuel.json` (`displayAlt`) gives the contour interval.

- **The flight in time** (SPEC § 13). The ETAs and the planned position are **derived** by `frame/lib/flight_time.js`:

| Function | Contract |
|---|---|
| `refTime(flight)` → ms \| null | `started.at` when `started` is set (never the presence of `progress`), else `planned_at`, else null |
| `isStarted(flight)` → bool | `started.at` set (never the presence of `progress`) |
| `legTimes(flight)` → `{ pts, cum, min, taxi, total, tocNm, todNm, D }` \| null | `taxi`: `quote.taxiMin` (`TAXI_MIN` = 10 without it); `min`: minutes from brake release at each route point: `quote.legs` (by rank, else by id); without it, from the route: climb at `profile.climbKt` to `tocNm`, descent at `descentKt` from `todNm`, cruise over what is left of `quote.minutes` (one mean speed without a profile); `cum`: NM from the departure (great circle, continuous longitudes); null without two points or a quote |
| `etaOf(flight, now)` → `[{ id, at }]` \| null | `refTime` + the taxi + each point's minutes, ISO UTC; null without a reference time, and once the arrival is past for a flight not started |
| `plannedPositionAt(flight, now)` → `{ lat, lon, legIndex, nmFromDep, phase }` \| null | interpolated on the same times along each leg's great circle (`lon` in [-180, 180[); `phase` `taxi` (at the departure), `climb`, `cruise`, `descent`, `arrived`; null like `etaOf` (no reference time, before engine start, a flight not started whose arrival is past) |

  Pure functions, no state, no write; every reader (the map, the frame's status block, Flights) goes through them. Fuel writes
  `quote.legs` and `quote.taxiMin` (since v3 350db40cf); dropping its own `progress.eta` and `progress.plannedPos` is fuel's
  announced debt (fuel INTEGRATION § 3); it keeps `fuelRemainingKg`, `remainingNm` and `phase`. Bench:
  `frame/lib/test/current_flight.html`. Readings are strict: `quote.taxiMin` and `legs[].min` count only as finite numbers
  (`typeof v === 'number'`), a text or null is absent; longitudes go through `frame/lib/geo.js` (`unwrapLons`, `wrapLon`).
- **The actual position** is the frame's, `progress.actual` (read with `watch`, never written), in the shape below **until the
  frame's INTEGRATION fixes it**:

```json
{ "actual": { "lat": 46.0, "lon": 0.3, "altFt": 26000, "trackDeg": 128, "gsKt": 250, "at": "2026-10-23T12:27:10Z",
              "source": "gps", "trail": [{ "lat": 46.2, "lon": 0.1, "at": "2026-10-23T12:20:00Z" }] } }
```

  `source`: `gps`, `network`, `ivao`, `vatsim`, `xplane` or `lnm` (another value is accepted, shown without a label); `trail`
  optional; `trackDeg` optional (bearing from the previous position); `gsKt` optional (250 kt). Without a position the module
  offers a button that calls `ctx.live.enable()`.

## 2 ter. The fixed view (`meta.fixed`)

Since 24 Oct 2026 the Map screen is a fixed view (frame/INTEGRATION.md § 9.2): the frame puts `f-fixed` on `<html>` while
it is shown, the page does not scroll, and the module root (`section.f-module[data-module="maps"]`) is a full-height flex
column with no padding. The module draws into it the map (`flex: 1 1 0; min-height: 0`) and the data sheet (fixed height,
three positions: SPEC § 4): **nothing between the frame's header and the map** (24 Oct 2026). The map's buttons are the frame's
overlay layer (`ctx.overlay.button()`, § 2 quater below). What the module's own style sheet adds, because the frame
does not give it:

- **The dual-view pane and the map on the left of a pane** take their height from the frame (frame/INTEGRATION.md § 9.2):
  the module declares `fixed`, so the frame gives the root `--f-split-h` in the split main and `--f-pane-h` in the pane
  (`--f-view-h` is context-aware), and the module no longer writes any height of its own: its two copies of the numbers
  (`100dvh − 86 px − 44 px`, `100dvh − 57 px − 32 px`) are gone with the root's `height: 100%`. What stays is the module's
  own floor, `min-height: 420px` in both places.
- **The tuning page** (`#maps?tune=1`) needs a scrolling page, and `fixed` is a property of the module, not of an address:
  the root scrolls by itself in that case (`overflow: auto`, grid from 1000 px, with a plain `display: grid`: the frame's
  `display: flex` rule for a fixed module is weightless, `:where()`, § 9.2 of the frame's INTEGRATION).
- The root has `isolation: isolate` (the z-indices 3 to 8 of the map's panels stay below the frame's header and tab bar; the
  overlay layer is a sibling of the root, above it).
- The test page `modules/maps/test/index.html` gives the host `height: calc(100dvh - 24px)` (the root has no height of
  its own any more: in the frame it is the frame's).

## 2 quater. The overlay layer (`ctx.overlay`, frame/INTEGRATION.md § 9.3) and the full screen (§ 9.4)

- **Buttons** (`ov.button({ icon, label, onClick, pressed, side })`, `ov.over(box)` to name the map box): right column, from the
  top: Edit the route (`route`, `edit` icon, towards fuel), Recentre (`fit`, `target`), map mode (`mode`, the current mode's
  icon), Edit on the map (`edit`, toggle, `move4`), Follow (`follow`, `plane`, toggle, started flight only), Add a point (`add`,
  `plus`, toggle) and Undo (`undo`, `undo`) in the Edit mode only; the frame's full-screen button follows them. Left column:
  Layers (`layers`, pressed while its content is open). Each button carries `data-mp` = its key. Names through `ctx.t`, written
  on a change only. Every icon is the frame's (`frame/lib/icons.js`: `cloud`, `undo`, `move4` included); `hidden` is respected
  by the frame's rule, the module has none of its own.
- **The modes panel** is placed in the overlay layer (`ov.over(el)`), next to the mode button, so that nothing of the module
  lies over the map outside the frame's layer.
- **Without a layer** (`ctx.overlay` null: the test page): the module builds the same two columns (`.f-overlay`) inside the map box
  with the same classes.
- **Escape** is taken in the capture phase on `document` (the frame's listener, registered first, would otherwise run before the
  module's and see `defaultPrevented` too late); `preventDefault()` only when something was closed.
- **Full screen**: the module does nothing of its own; its one `ResizeObserver` (the root, the map box, the sheet's body and the profile frame) calls
  `sheet.settle()`, and the sheet's `onSettle` runs `mapSize()` (MapLibre `resize()` when the canvas differs: MapLibre is created with
  `trackResize: false`, it never resizes itself) and redraws; the `resize` the frame fires on `window` reaches the same path.

## 3. What it asks of aerodb

- **`ground(icao)`** (SOG-0046, SPEC § 5.2; AeroDB's, optional: absent, the layer and its button do not exist): `{ icao, cycle, source,
  attribution, items: [{ id, kind: 'twy' | 'park' | 'hold', name, line | point }] }`, `null` when the aerodrome has no file. Read once
  per aerodrome, never from the page's drawing path; validated by the Map (`sanitize`).

- By `bbox` (the route's corridor or the data area, SPEC § 5): `airspaces`, `aerodromes`, `navaids`, `airways`, `moraCells`,
  `obstacles`, `vrp`, `points`, `cities`; boxes cut in two at 180°.
- `coords(id)` (the alternate, a mission's names), `mora(lat, lon)` (the profile without terrain).
- `vrp({ lat, lon, radiusNm })` and `vfrRoutes(icao)` (aerodb SPEC § 5 quater) for a hovered or pinned aerodrome, and for
  departure and arrival in VFR mode.
- `aarTracks()` and `natTracks()` (aerodb SPEC § 5, `aar.js`): the tracks of the loaded zones, read after the zones of the
  view; nothing to open for NAT.
- `state()` and `on('state')` (`loading`, `noaccess`, `unpublished`, `offline`: SPEC § 4), `status().cycle` (a mission
  map's cycle).
- `on('change')`: read again for a zone or a changed file; an `aircraft` change is ignored. An event with `coverage` or
  `refreshed` also asks the coverage again (§ 3 ter).

- **A field the launcher starts writing ships in the SAME commit as the reader that accepts it, with its case** (the ergonomist, 19 Dec
  2026: the second time that day a writer and its reader stopped agreeing). The readers of the page are strict (`chart_pages.js`
  `entry()`: an unknown key refuses the whole aerodrome, « bad-entry »): `tried` written by `tools/aero_charts.py` without its reader
  made the card of LFRD say « Cartes pas encore lues. », « non calée » and « Tracés de la VAC : pas reçus du lanceur. » with every
  chart calibrated on the launcher (K2105).
- **The index of an aerodrome is read again while it waits** (`flight_charts.js` `watchIndex`, 19 Dec 2026): no event tells the page
  that a reading job ended, so a section that shows « pas encore lues », « lecture en cours » or a chart being read, or a click
  that kept a chart without announcing its reading on a row with no page, asks `chartsLocal()` and `chartPages(icao)` again (every
  3 s for two minutes, then every 30 s, ten minutes at most, one watch per aerodrome); as soon as what they say changes,
  `S.chStamp` moves, the blocks read again and the card says « lue, calée » without a reload.

## 3 bis. Procedures

The map draws the runway, SID, STAR and approach that **fuel** recorded in `route.procedures` (v2, `{ dep: { rwy, sid, trans },
arr: { rwy, star, trans, app, appTrans }, by, at }`, identifiers of aerodb's common schema; `null` = none, absent = not chosen;
V3_SPECIFICATION § 10.20). It reads through `proceduresOf(flight)` of `frame/lib/flight_path.js` (the v2 view, also of an
old `{ sid, star }` record; a side whose aerodrome is not the route's is read as not chosen) and never writes the field.
`conflictsOf(key, rec, choice, byId)` and `orderProcedures(list, key, choice, byId)` live in `frame/lib/procedures.js` (still re-exported
by `flight_path.js` during the transition, § 10.29 c): the one rule of the ⚠ marks and of the order of the lists (V3_SPECIFICATION
§ 10.23); the choose mode calls them, as Fuel does, with `appChoices` / `transitionsOf` for the approaches and their transitions.
- **Asked of aerodb**: `procedure(id)` for each chosen identifier and `runways(icao)` for the chosen runways, through
  `loadProcedures(aerodb, flight)`, once per change of `route.procedures` (or of departure and arrival), without waiting; a
  `refreshed` event of aerodb reads them again. The map never calls `procedures(icao)`: nothing that is not chosen is drawn, and
  the on-demand reading (`fetchProcedures`) is fuel's gesture.
- **Kept in the state**: `S.procs` (the records), `S.route.path` (`expandedPath`: route and procedures in flight order, legs
  without a fix and the missed approach included) and `S.route.flown` (`flownPath`: the points flown, with cumulative NM).
  Without `aerodb`, without a choice or without a record, both are the route.
- **Read from the record**: `profile.path` [{ nm, ft }] and `profile.marks` (drawn by the profile when it covers the path's length,
  else, for a record with `tocNm` / `todNm`, the same path rebuilt by the frame's `flightVertical`; SOG-0927) and `quote.legs` [{ id, min, origin }] (the times, through `etaOf(flight, now, { path })`).
- **The map's aerodrome card** gives the runway and procedures chosen for that aerodrome (departure and / or arrival) and a
  "Change" button, `data-go="fuel?focus=dep"` or `fuel?focus=arr`; fuel's step focuses the row.
- **Source states** shown in the label: `status` `xplane` → "X-Plane, local", `lnm` → "Little Navmap, local", `outdated` →
  "outdated"; the other statuses add nothing.

## 3 ter. Coverage of the procedures (V3_SPECIFICATION § 10.22)

For the "Aerodrome procedures" layer (SPEC § 6.11), the map asks aerodb:
- **`coverage(icao)`** → `Promise<{ level: 'green' | 'orange' | 'red', reason, state, here, … } | null>`; `null` for a code that is not
  four characters `[A-Z0-9]`. Reasons (closed list): green `held` (+ `source` `published` | `manual` | `local`, `outdated`, `counts
  { SID, STAR, APP }`); orange `sia`, `ead`, `lnm`; red `images`, `labels`, `points`, `prose`, `vfr`, `none`, `unknown`. `state` is the
  two-letter ICAO prefix, `here` is true when this device can start the reading. Cheap after the first call (an in-memory table);
  the map keeps its own cache per code in `S.cov` and asks **only the aerodromes drawn in the frame**, in one batch per drawing. Without the function the layer is not offered
  and nothing else changes.
- **`sources()`** → `AeroCatalogue.COVERAGE[reason] = [fr, en, de, es]` (the frame's catalogue): the texts of the reasons on the
  aerodrome card, used as they are; without them the card shows the level alone (text of the map, four languages).
- **`on('change')`** with `coverage` or `refreshed`: the answers are asked again (SPEC § 6.11).

**Between modules**: nothing (the layer is lit by its box only, V3 § 10.29 h).

## 4. What it reads from fuel

`pilot/<trigram>/current_flight.json`: `route.points` (resolved positions, optional `alt_ft`), `route.dep / arr /
altn`, `level.ft`, `aircraft.type`, and `profile: { climbFpm, climbKt, descentFpm, descentKt, tocNm, todNm }` for the
vertical profile (drawn as fuel computed it; without it, the profile computes its own), and `profile.path` [{ nm, ft }] with
`profile.marks`, the planned vertical path of the quote and its TOC, steps and TOD (§ 3 bis; written with every quote, SOG-0927). "Edit the route" opens
`#fuel?from=maps&focus=route`: fuel shows its Route step with the text field focused (in the dual view, the frame
keeps the module and fuel scrolls to that step).

- **Transitions of the vertical path** (SOG-0008, SOG-0927): the Map draws TOC, TOD and the intermediate transitions from fuel's
  `profile.marks` (SPEC § 8.2), never read back on the polyline of `profile.path`. Changing `profile.tocNm / todNm / climb* /
  descent*` alone redraws the profile (they are in the route's signature).
- `route.points[].alt_ft` follows fuel's INTEGRATION § 3 (fuel lot C): the level held from that point on, never on
  the first or the last point; the flight leaves at `level.ft`; a point without it keeps the previous level. The
  profile then draws the steps and computes TOC and TOD per segment.
- **Writes** of the Edit mode go through the one writer of `frame/lib/current_flight.js` (5 Nov 2026, SOG-0013 / SOG-0004):
  `setRoute(ctx.data, path, changesOf(base, { route, level }), { by: 'maps' })`, `base` = `routeBase(record)` of the record as the Map
  read it (`S.route.base`, renewed by each reading and by the record `setRoute` returns): only the route keys the Map changed and
  the level when it changed are written, on the record read just before, so what fuel wrote between stays; formerly `merge` on
  the whole `route` and the level, from the Map's own copy. The record carries `by: 'maps'`; the map writes `level.ft` when the first segment's level changed and **merges into `route`**: `points`, `text`,
  `distanceNm`, `trackDeg`, `from: 'points'`, `manual: false`; every other key of `route` is kept, **`procedures` as it is** (fuel's choice: the
  map never writes nor removes it; fuel sets to "none" the side whose aerodrome no longer matches `route.dep` / `route.arr` at its
  next write, and the readers check the aerodrome), `wind` removed from the points that moved, `via` / `awy` kept on the points
  left intact. Nothing outside `route` and `level` (`progress` is fuel's and the frame's, `quote` and `profile` fuel's);
  `updated_at` is then the version shown (the live view takes only a newer one). **Maps is a writer of `route` and `level`**:
  fuel's "who writes what" table (fuel INTEGRATION § 3) lists it.
- **Fuel writes `quote.legs` `[{ id, min, origin }]` and `quote.taxiMin`** with every quote (minutes from brake release at each
  point of the flown path, `origin` ∈ route | sid | star | app; the taxi apart): the source of the derived times (§ 2 bis).
- Missions keep the studio's meaning for `route_points[].alt_ft`: the altitude reached at the point (`mission.js`).
- Every write of the file redraws the map and the profile (debounced 300 ms).
- `route.text` comes from `textFromPoints(points, previousText, previousPoints)` of `frame/lib/route_text.js` (airways of
  unchanged segments kept). Fuel requotes on `by` ≠ `fuel`; until then maps draws its own TOC and TOD.
- `frame/lib/route_text.js` is imported by the module and kept at installation (`meta.files`).
- `route.points[].wind` (fuel lot F) is drawn as barbs; absent, nothing is drawn.
- **Longitudes**: `route.points` are read in [-180, 180[ as fuel writes them and unrolled by the module (`frame/lib/geo.js`,
  frame INTEGRATION § 12), so a flight across the date line is one continuous route; what the module writes back (Edit mode) is
  wrapped again. `modules/fuel/winds.js samples` does the same for the points it asks Open-Meteo about.
- **The route being typed — the window event `route-draft`** (SOG-1029, 1 Jan 2027; fuel INTEGRATION § 3 quater): while Fuel's route
  field has the cursor, `detail` = `{ route: [{ lat, lon, id }], cands: [{ lat, lon, label, hi }], from, ray: [a, b] | null, airway: [[a, b]] }`
  (the route as typed, the lines of its open list, `hi` the one reached with the arrows, `from` the point the list starts from, the ray of a bearing and distance, the airway of
  the list), `null` once the field is left. `route_draft.js` bounds it (`draftOf`: at most 200 points, 12 lines, 400 segments, names of
  40 characters, positions checked; a bad entry is left) and draws it over the layers (`drawDraft`, in the route's style); **the Map
  never frames nor zooms for it**, and a line outside the view is not drawn. Meanwhile the flight's route is faded (`routeFade` of
  the drawing pass, `DRAFT_FADE`) and written without TOC nor TOD; `null`, it is whole again (the ergonomist, second pass; K3722). Nothing is read, asked or written for it. The sibling of
  `route-point-hover` (SOG-0321), listened to and removed with it.

## 5. Costs (measured, see DECISIONS.md)

- **Code**: core, profile and symbols about 145 KB (kept at installation); outlines 350 KB at the first plain
  background; MapLibre 1 MB at the first tiled map. The module calls `fetch` on nothing, its own files included: the frame
  keeps `meta.files` at installation and `meta.lazy` at first use.
- **Terrain**: 7 to 20 Terrarium tiles for a 100 to 370 NM route (zoom 9), read through `ctx.net.fetch` (the frame lets
  `s3.amazonaws.com/elevation-tiles-prod/` through directly, `frame/app.js` `DIRECT_PATHS`): the module gives the bricks a
  `load(url)` → Blob (`tileLoader(ctx)` of `state.js`) — `SiaProfile.terrainSampler(z, load)`, `MapsContours.draw(…, { load })`;
  the bricks never call `fetch`. The hillshade is MapLibre's `raster-dem` source, fetched by MapLibre itself like the base
  tiles (`meta.net`).
- **Data**: France IFR route LFRS → LFML: France's meta, airspaces (2.8 MB), aerodromes, navaids, airways and MORA,
  plus about 100 KB of Spain and Switzerland (no airspaces): 3.64 MB, then from the frame's cache.

## 6. The data sheet: what another module may show in it

The sheet under the map shows one content at a time (SPEC § 4). The module's entry point is
`openData(kind, key, title, build, label = title)`; `closeData()` / `endData(kind)` close it. A content is drawn **by
maps**, never by another module reaching into the sheet.

- `kind`: the content's family (`'layers'`, `'lv'` airspaces, `'ad'` aerodrome, **`'weather'`** the cross-section).
- `key`: its identity. A new key opens it fresh (scrolled to the top; a collapsed sheet opens to its default position,
  with no slide); the same key redraws it and keeps the scroll.
- `title`: the sheet's header line (one line, ellipsed; `label` is the full name for the tooltip and the screen reader).
- `build(w, h, el)`: called with the pixel width and height of the content area and the area itself. It either **returns an
  HTML string** (the existing contents; written only if it changed) **or draws into `el` and returns nothing** (SVG,
  canvas; `el` is emptied when the key is new, and the builder replaces its own drawing when called again with the same
  key). The content area scrolls; its height is the sheet's, so draw for `h` and let the rest scroll.

**The sheet is the frame's** (24 Oct 2026, frame/INTEGRATION.md § 11). Maps imports `createSheet` from
`../../frame/lib/sheet.js`; the module root carries the class `f-sheet`, the data block is the `.f-sheet-panel`, its header the
`.f-sheet-head`, the handle button the `.f-sheet-grip`, the ✕ the `.f-sheet-close` and the scrolling area the `.f-sheet-body`
(maps' own classes `mp-data`, `mp-dhead`, `mp-grip`, `mp-dbody` stay beside them for the module's code). The three positions are
the frame's tokens (`--f-sheet-head`, `-default`, `-expanded` and their floors), the drag, the flick, the keyboard, the
ARIA and the glide are the primitive's, and `data-sheet` on the root is `collapsed`, `default` or `expanded`. What stays
in maps: `openData` / `endData` / `closeData` / `dataHead` (the content and the header's texts: the handle's title carries the flight's
summary), the Profile · Weather · "i" chips (inside the head line, always three, one without content `disabled`; `ignore: '[data-dclose], .mp-chips, .mp-whole'`), the grip's texts (`labels`, four languages), the notes, the position kept between
mounts (`sheetKeep`, through `onChange`), `locked` (the tuning page) and `onSettle` (`mapSize()`, the route's re-framing and the redraw of the overlay, the profile and the cut: **once the size has stopped, never while
the sheet moves**; nothing of the map is redrawn or resized while a finger drags the sheet, V3 spec § 7.1 rule 19, test D20).

**The atmosphere cross-section** is implemented (24 Oct 2026): § 8.

## 7. Map base for other modules — `lib/map_base.js`

What the map module and the atmosphere module do the same way to have a map, and nothing more: MapLibre loaded once, the base
styles, the tiled base (creation, waiting, giving up), the map brought to its box's size, and the plain background when tiles
do not come. Owned by maps; an ES module with no state of its own and **no module state inside** (every function takes the map,
the box and options and returns a handle; the only singletons are the loaded MapLibre and the loaded outlines, shared on
purpose). Behaviour is the one that `modules/maps/module.js` had inline (checked pixel for pixel on `#maps`, 390 and 1280,
with and without tiles).

```js
import { loadMapLibre, styleFor, startTiles, mapSize, isOwnResize, setBottomInset, zonesLayer, pointsLayer, layCanvas, COVER_ZOOM, loadRender,
         loadOutlines, plainView, drawPlain, STYLE_DAY, STYLE_NIGHT, STYLES, TILE_WAIT } from '../maps/lib/map_base.js';
// declare in the module's meta: files '../maps/lib/map_base.js?v=0'; lazy '../maps/lib/maplibre-gl.js?v=0',
// '../maps/lib/maplibre-gl.css?v=0'; net 'tiles.openfreemap.org'
```

| Function | Contract |
|---|---|
| `loadMapLibre()` → `Promise<maplibregl \| null>` | script UMD and style sheet of `lib/`, once per page; `null` if the script does not load (the next call tries again) |
| `styleFor({ dark, base })` → URL | `base`: a key of `STYLES` (the studio profile's base), else `STYLE_DAY` (positron); `dark`: `STYLE_NIGHT`, or VersaTiles' eclipse for a `vt-` base |
| `startTiles(container, opts)` → `Promise<map \| null>` | the tiled map in `container`, once loaded; `null` when offline **and the style needs a host** (a style address, a source with `tiles` / `url` / an address for its data, `glyphs`, `sprite`: `needsNetwork(style)`, exported; a style given as an object with local sources only is drawn offline), MapLibre missing, no WebGL, an `error` before `load`, `wait` ms elapsed (default `TILE_WAIT` 10 s) or `alive()` false; the half-built map is removed. `opts`: `style`, `bounds` (`[[w, s], [e, n]]`), `padding` (px, optional), `center` (`[lon, lat]`) and `zoom` (the starting camera instead of `bounds`: a map that gives back a kept framing sets one camera only), `attributionControl` (`false`, or `{ compact: true, customAttribution }`: the control is folded on its "i" button and marked compact (`maplibregl-compact`) **as soon as it exists**, before the style loads, so that no later `resize` of the map re-opens it; a tap opens it), `wait`, `alive()`, `onCreate(map)`, `onStyleLoad(map)` (every `style.load`: the first style and each `setStyle`), `onLoad(map)` (before the promise is kept: wire the events there). Mercator is forced at every style; no rotation, no pitch. `worldCopies` (default `false`): MapLibre's `renderWorldCopies`; with `false` the camera is clamped to ±180° and a route across the date line cannot be framed; with `true` the centre may be 190° or −174°, and `getBounds()` / `project()` go beyond ±180, so the host brings its longitudes to the view's copy (`nearLon` of `frame/lib/geo.js`). The Map passes `true`; Atmosphere keeps its grid on the route's own turn and the default |
| `mapSize(map, box)` → boolean | `map.resize()` only if the canvas is not the box's size; true when it resized. **`startTiles` creates the map with `trackResize: false`: MapLibre does not follow its container's size by itself** (its own observer resized, and so cleared, the canvas at every frame of a sheet drag), so call it when the size has stopped (the sheet's `onSettle`, a rotation, full screen), at load and style change, on return of a hidden tab (`visibilitychange`, `pageshow`) and at each draw |
| `isOwnResize(map)` → boolean | true during the `resize()` that `mapSize` runs: its `movestart` is not a user gesture (`map.on('movestart', () => { if (!isOwnResize(map)) userMoved = true })`) |
| `setBottomInset(map, px)` → boolean | the map's bottom controls (attribution, scale, any other in `bottom-left` / `bottom-right`) move up by `px`: the part of the map's box that a sheet covers (the sheet's top against the box's bottom; 0 when the map sits above the sheet or beside it). Sets `--mb-inset-b` on the map's container, written only when the value changes (true then); the camera is not touched (frame the route with a bottom `padding`). Call it at every size change and at each `onSettle` of the sheet, and from a `ResizeObserver` on the sheet if the map can sit under it (V3 spec § 7.1 rule 17). Atmosphere: its `--at-hide-b` rule (an oversized map) can give way to one call with the same value |
| `zonesLayer(map, features, { colors, onTap, fill })` → `{ update(features, colors), fit(padding = 24, bounds), remove() }` | filled zones one can touch, by id; `fill` (0 to 1, default .25) is the opacity of the ordinary entities (SOG-0456: an airspace layer drawn as outlines passes .04; `picked` and `partial` keep their own; outside 0..1 ignored) (the Data module's map of zones, asked by Settings, user's word of 31 Oct 2026: « la vraie carte »). `features`: a GeoJSON FeatureCollection of `Polygon` / `MultiPolygon` in `[lon, lat]` (several rings for one zone: Alaska, Hawaii), each with `{ id, tone: 'ok' \| 'warn' \| 'err' \| 'muted', picked, approx }`; `colors`: `{ ok, warn, err, muted, line }` already resolved by the caller (MapLibre does not read CSS variables: read the design tokens and pass them; `line` is the colour of an unknown tone). Drawn: the fill at the tone's colour, translucent (more when `picked`), the outline at the same colour, 3 px when `picked`, dashed when `approx` (two line layers: `line-dasharray` is not data-driven). `onTap(id)`: MapLibre's `click`, which never follows a drag or a pinch; the topmost zone under the finger, else within 6 px. The layers come back after every change of style (`style.load` for a URL, `styledata` for an object, which MapLibre applies as a diff that removes them silently; an addition the style refuses waits for the next of those events — `isStyleLoaded()` is no guard, false while any source loads). `update` replaces the data (`setData`) and, given `colors`, the colours, without new layers; `fit` frames `bounds` (`[w, s, e, n]`, the east beyond 180 allowed) or, without it, the union of each zone's **main ring** (its largest outer ring, read in one piece: a ring whose longitudes spread over more than 180° has its western ones + 360) — a zone across the antimeridian or with far islands (the 48 states and the Aleutians, France and its overseas lands: six zones of aerodb) is framed on its main land, never on the whole world, and never from a box given by anyone else (`fitBounds`, no animation). A box or a ring beyond 180° needs a map created with `worldCopies: true` (`startTiles`), else the camera stops at ±180°; a ring across the antimeridian is drawn in one piece when the caller gives it so (western longitudes + 360), no cut at 180° needed; `remove` takes the layers, the source and the listeners away. Nothing is read nor written by the base; no state but a per-map counter for unique layer ids. Bench: `modules/maps/lib/test/zones_layer.html`, driven by noreg D94 (a tap on a zone → its id, outside → nothing, a drag → nothing, the two rings of one zone → one id, update and `setStyle` keep the layers, `fit()` on « us » with the Aleutians frames the 48 states and not the world, `fit(padding, [170, −20, 190, 0])` centres at 180°, `remove` silences the taps) |
| `START_VIEW` (SOG-0469) | `{ w: -5, s: 41, e: 10, n: 51.5 }`, frozen: the box the Map starts on when it has nothing to frame (Western Europe); `bounds` for MapLibre is `[[w, s], [e, n]]` | the missions workshop frames its map on it (« reuse the Map's starting view ») |
| `pointsLayer(map, features, { colors, onTap, minzoom = COVER_ZOOM })` → `{ update(features, colors), fit(padding = 24, bounds), remove() }` | dots one can touch, by id (the Data module's map of procedures: the aerodromes whose procedures are read; Settings, 1 Nov 2026). `features`: a FeatureCollection of `Point` `[lon, lat]`, each `{ id (ICAO code), tone: 'ok' \| 'warn' \| 'err' \| 'muted' }`; `colors` `{ ok, warn, err, muted, line }` resolved by the caller (`line`: the outline, and an unknown tone). A 5 px dot at the tone's colour with a `line` outline, fixed size, **nothing under `minzoom`**; no text (a base style does not always carry glyphs: the code goes to `onTap`). `onTap(id)`: as `zonesLayer` (MapLibre's `click`, never after a drag or a pinch), the topmost dot under the finger, else within 11 px; **a tap on a dot never ticks the zone under it** (`zonesLayer` steps aside when a dot of the same map is hit, whatever the order the layers were made in). Kept across a change of style; `update` without new layers; `fit` frames `bounds` or the dots (zoom 11 at most); `remove` takes everything away. Bench: the same page, noreg D95 |
| `layCanvas(map, pic, { id, opacity = .5 })` → `{ setCoordinates(coords), setOpacity(o), remove() }` \| `null` | an image laid above the base (asked by the Maintenance › Cartes screen, 14 Dec 2026; case D426 — the Map's laid chart no longer goes through it since 21 Dec 2026: its own canvas between the base and the pilot, `laid_split.js`): a MapLibre `canvas` source (`animate: false`: the canvas is read once, when laid) and its raster layer, no fade; `pic` `{ canvas, coordinates }`, the four corners `[lon, lat]` top-left, top-right, bottom-right, bottom-left; `id` names the source and the layer (laying again under an id already laid takes the first away); `null` when MapLibre refuses (nothing stays on the map); `remove()` never throws, even on a map taken down. A change of style loses the laying: the caller lays it again (the Map: `layRestore`) |
| `COVER_ZOOM` | `7`: the zoom (MapLibre) from which aerodromes show one by one on a map of coverage — `pointsLayer`'s default `minzoom`, and the Map's own threshold for colouring non-public aerodromes by their coverage (`coverPins` of `render.js`, given by `draw.js` as `coverZoom`: it was 180 px per degree, the same zoom); one value |
| `loadRender()` → `Promise` | loads `render.js` (`window.MapsRender`) if it is not there: the core only (background, `mercator`, `tokens`), enough for atmosphere; the map's own loader adds `render_airspace.js` and `render_route.js` |
| `loadOutlines(aerodb)` → `Promise` | the countries of the plain background (`window.MAPS_OUTLINES`) from `aerodb.zoneOutlines()`, once; rejects (and the next call tries again) without aerodb or if they do not come (`lib/outlines.js`, 350 KB, no longer exists: SOG-0468) |
| `plainView(fit, W, H, pad = 12)` → `{ toC(lat, lon), toLL(x, y), shown }` | Mercator fitting the box `fit` (`{ w, e, s, n }`) in W × H, north up (`MapsRender.mercator`; `loadRender()` first) |
| `drawPlain(ctx, toC, W, H, colors)` | sea, then land from the outlines (sea only until they arrive); `colors` `{ sea, land, border }`, day defaults |
| `STYLE_DAY`, `STYLE_NIGHT`, `STYLES`, `TILE_WAIT` | the constants |

**The page's CSS on MapLibre** (25 Oct 2026): `loadMapLibre()` also adds one `<style data-map-base>` (once per page). The frame's global
`summary` rule (44 px, chevron, flex: for folded sections) stretched MapLibre's attribution button, a 24 px `summary`, so its "i" icon was
drawn twice (the second one under the sheet) and the chevron appeared as a bar; the style resets that button (24 px, no repeat, no
`::before`) and moves the bottom controls by `--mb-inset-b` (`setBottomInset`). Both modules get it by loading MapLibre through
`map_base`; nothing to add to their own CSS.

What stays in each module: what the map does once loaded (events, overlay canvas), when to fall back to the plain background,
the redraw loop, the credit line. Atmosphere's session replaces its copy of `loadMapLibre`, its `STYLE_DAY` / `STYLE_NIGHT` /
`TILE_WAIT` constants, `loadRender`, `loadOutlines` and the body of its `startTiles` by calls: `startTiles($('map'), { style:
styleFor({ dark: dark() }), bounds: [[b.w, b.s], [b.e, b.n]], attributionControl: { compact: true }, wait: 8000, alive: () => alive,
onLoad: map => { … } })` (its handlers are unchanged; its own `movestart` handler should also test `!isOwnResize(map)`).
Differences to know: errors before `load` always give up (atmosphere's copy gave up only if `!map.loaded()`); Mercator is set
at each `style.load` (a no-op for the default style).

## 7 bis. Map editing for other modules — `lib/map_edit.js`, `lib/terrain.js` (SOG-0446, 17–18 Nov 2026)

What a module that **edits** on a map needs, extracted from the Map's own Edit mode (`edit.js`) rather than copied: the Map goes through these
entries and keeps exactly its behaviour (the Edit cases D are replayed before and after). Same rule as § 7: pure of module state (every function
takes the map, the box and options and returns a handle with `stop()`; nothing is read from the page; no host is added), owned by maps. **A new file,
`lib/map_edit.js`, which imports nothing** (it needs no export of `lib/map_base.js`): a page that only displays a map does not load it. The
signatures below are the contract that « Mission creation » ports against; they were written before the code and change only by a note here (the
notes are at the end of this section).

```js
import { tapPosition, dragHandles, previewLayer, sketch, authorLayers, referenceLayer, anchorsOf, snapTo, createUndo, hitTest }
  from '../maps/lib/map_edit.js';
import { elevationAt } from '../maps/lib/terrain.js';
// declare in the module's meta: files '../maps/lib/map_edit.js?v=0', '../maps/lib/terrain.js?v=0' (and map_base.js, § 7)
```

Conventions: positions are `{ lat, lon }` in degrees (longitude in [-180, 180[, rounded to a millionth of a degree when it comes from a pixel);
`x, y` are pixels in the `box`; distances are **metres** (the base does not know the units of a mission file — a zone is in km, an arrival in NM, a
hover in m: the caller converts); `project(lat, lon) → { x, y }` is `map.project` of the same map.

| Entry | Contract |
|---|---|
| `tapPosition(map, box, { onTap({ lat, lon, x, y }), onLongPress?({ lat, lon, x, y }), longPressMs = 500, ignore? })` → `{ stop }` | a touch on the **bare** map gives a position; not a drag of the map, not a touch on a handle or on a control (`ignore`: a selector or a function of the event); a long press (less than 8 px of movement) is `onLongPress` and the touch that ends it is not an `onTap` |
| `dragHandles(map, box, { handles(), hit = 22, snap?(x, y), onStart?(h), onMove(m), onEnd(m), onTap?(h), onCancel? })` → `{ refresh(), cancel(), dragging(), stop() }` | `handles()` → `[{ id, lat, lon, kind: 'point' \| 'vertex' \| 'object' \| 'radius', movable = true, center? }]`, read at each touch (positions follow the map); a press within `hit` px on a movable handle captures the pointer, stops MapLibre's own drag, and gives the return **at each frame**: `onMove({ id, kind, lat, lon, x, y, moved, snap })` (`snap`: what `snap(x, y)` answered — `{ lat, lon, id? }` or `null` —, the gesture's own guard: under 6 px it is a touch, `onTap(h)`); `onEnd` has the same fields; a handle of kind `'radius'` carries its `center` and `onMove` / `onEnd` add `meters` (the distance to the centre); `cancel()` drops the gesture in progress (`onCancel`); `dragging()` → `{ id } \| null` |
| `previewLayer(map, id, { tokens })` → `{ set({ ghost?, rubber?, circle?, snap? }), clear(), remove() }` | the return during a gesture as a MapLibre layer, without any screen: `ghost` `{ lat, lon }` (the element where it would land), `rubber` `[{ lat, lon }, …]` (the rubber band of a line in progress), `circle` `{ lat, lon, meters }` (a radius), `snap` `{ lat, lon }` (the point it would snap to); `tokens` the colours (`{ accent, bg, snap }`, defaults for day) |
| `sketch(map, box, { mode: 'line' \| 'polygon', points?, min, snap?, onChange(points), onTap?(vertex), onDone?(points, closed) })` → `{ add(p), insert(i, p), move(id, p), remove(id) → boolean, undo(), closeShape(), points(), stop() }` | the shape in progress (an open outline, a route): a touch on the bare map adds a vertex (snapped if `snap` answers), the vertices are handles of `dragHandles` (movable), the rubber band is `previewLayer`'s; `min` defaults to 3 for a `polygon` and 2 for a `line`: `remove(id)` answers `false` and does nothing below it, `closeShape()` below it too; a vertex touched calls `onTap({ id, index, lat, lon })` — **the screen** shows « Remove this vertex » and calls `remove(id)` (a long press may exist as a shortcut, never as the only path); `onChange` at each add / move / remove / undo; `onDone(points, closed)` at `closeShape()` or when the caller says so |
| `authorLayers(map, { id, tokens, onTap })` → `{ setFeatures({ points, lines, polygons }), setVisible(on), at(x, y), remove() }` | **separate layers** for the elements of an author (the Map's own layers, § 7's `zonesLayer` / `pointsLayer`, are untouched), above the reference marks: `points` `[{ id, lat, lon, label?, kind? }]`, `lines` `[{ id, points: [{ lat, lon }…], dash? }]`, `polygons` `[{ id, rings: [[{ lat, lon }…]…] }]`; `onTap(feature)` and `at(x, y)` → the feature under a pixel or `null`; `tokens` per `kind` |
| `referenceLayer(map, { data, kinds = ['aerodrome', 'navaid', 'fix', 'vrp'], minzoom, onPick(ref) })` → `{ update(data), setVisible(on), stop() }` | the aerodb reference marks of the bounding box (`data`: what `aerodb` returned for it — the Map's `S.data.data` form) as a **touchable layer**: `onPick({ id, lat, lon, kind })`; they are also the anchors for `snap` |
| `anchorsOf(data)` → `[{ id, lat, lon, kind }]`; `snapTo(anchors, project, x, y, px = 20)` → anchor or `null` | pure: the Edit mode's `anchors()` / `snapAt()` (navaids, aerodromes, airway ends, points, VRP), the nearest within `px` pixels |
| `createUndo(max = 20)` → `{ push(state), undo() → state \| null, size(), clear() }` | the Edit mode's `remember()` / `undoEdit()`: states are the caller's (cloned on `push`) |
| `hitTest(items, project, x, y, px)` → index or `null` | the nearest of `items` (`{ lat, lon }`) within `px` pixels (the Edit mode's `pointAt`) |
| `elevationAt(points, { load, z = 9 })` (`lib/terrain.js`) → `Promise<(number \| null)[]>` | the **terrain elevation, in metres**, at each `{ lat, lon }` (the Terrarium tiles the Map's profile already reads: `SiaProfile.terrainSampler`), `null` for a gap (a tile that does not come, a place without data) — **never 0**; `load(url) → Promise<ImageBitmap \| null>` is the caller's loader (the Map: `tileLoader(ctx)` in `state.js`): the hosts are the caller's, none is added here |

As built (18 Nov), the notes on the contract above:

- `map` is a MapLibre map **or** any `{ toXY(lat, lon) → { x, y }, toLL(x, y) → { lat, lon } }`: the Map's Edit mode, which also runs on its plain
  background without MapLibre, gives its canvas this way (`project` in the table is then `toXY`).
- `ignore` (a selector or a function of the event) is an option of `dragHandles` as well as of `tapPosition`; `onTap` of `tapPosition` is optional;
  `onStart(h)` of `dragHandles` receives the handle with the pixel `x`, `y` of the press; `refresh()` drops a gesture whose handle has disappeared.
- `hitTest`: an entry that is `null` or has no position is skipped and **keeps its rank** (the Edit mode puts `null` for the departure, the arrival
  and the points a mission imposes); on a tie the last one wins (the Edit mode's behaviour). `snapTo` is `hitTest` on the anchors.
- `elevationAt`: `load(url)` may give an `ImageBitmap`, a `Blob`, an `ArrayBuffer` or `null` (the Map's `tileLoader` gives a `Blob`). The URL is the Terrarium
  tile the Map's profile already reads (`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`): the page's `meta.net` already allows it
  and no other host is named. A tile that does not come, throws or is unreadable is a gap (`null`) and is asked again at the next reading; the tiles read are kept
  (96 per loader). Elevations are rounded to a tenth of a metre; a transparent pixel is a gap; beyond ±85.0511° is a gap.
- Layer order, whatever the order of creation: the reference marks, then the author's elements, then the gesture's return (`previewLayer`). Layer ids are
  `me-ref-…`, `me-auth-…`, `me-prev-…` (unique per call), the base adds nothing else to the style.
- `sketch` keeps its states for `undo()` (50), a vertex touched is `onTap({ id, index, lat, lon })` — the screen offers « Remove this vertex » —, a polygon is
  closed by `closeShape()` only at its minimum.
- Bench: `modules/maps/lib/test/map_edit.html` (MapLibre alone on a local style, no network, no module screen), driven by noreg **D260** (the pure functions, the relief)
  and **D261** (the gestures and the layers). The Map's Edit mode goes through `hitTest`, `anchorsOf`, `snapTo`, `createUndo`, `dragHandles` and `tapPosition`
  (`edit.js`; the Edit cases D30, D153, D154 are replayed unchanged); `lib/map_edit.js` is in the module's `lazy` list with `edit.js`.

## 7 ter. The vertical profile outside the Map — `lib/profile_embed.js` (SOG-0464, 18 Nov 2026)

The user's rule (SPEC_MISSIONS_TIROIRS § 11.4): « tout ce qui peut être constitué de modules doit être constitué de modules ». The Map's vertical profile (`lib/vertical_profile.js`
→ `SiaProfile`, `profile.js` → `MapsProfile`) is **reused**, not copied: `lib/profile_embed.js` (an ES module that imports nothing) loads its classic scripts once
(`frame/lib/vlimit.js` → `SogVlimit`, the one writer of a level, SOG-0785; `lib/aero_symbols.js` → `SiaAero`, `render.js` → `MapsRender`, `lib/vertical_profile.js`, `profile.js`) and draws a route into a `<canvas>` of the caller.

```js
import { loadProfile, drawProfile } from '../maps/lib/profile_embed.js';
const r = await drawProfile(canvas, points, { load, levelFt = 0, scale = 0.8, width, height });
```

- `points`: `[{ lat, lon, id | name }]`, two at least (a point may carry `alt` or `lvl`, as a mission's route does). No flight level needed: without `levelFt` the relief alone
  is drawn, with it the climb, the cruise and the descent too.
- `load(url) → Blob`: the caller's tile loader (the Map's: `tileLoader(ctx)` of `state.js`, i.e. `ctx.net.fetch`). The brick never calls `fetch`; **no host is added**:
  the Terrarium tiles `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/9/x/y.png` are already in the pages' policy, and the caller's module declares the same host
  in its `net`. The tiles read are kept per loader (a moved place re-reads none of the same tiles).
- It **paints** into the canvas in the colours of the design and of the tone (`profilePen(canvas)`: `MapsRender.themed`, like the Map's profile, SOG-1021); the caller gives no white
  background to its canvas, and asks to be told when the design or the tone changes: `followTheme(canvas, again)` (one call back per canvas, forgotten once the canvas has left the page).
  Mes vols and Flotte, which draw a measured path with `SiaProfile` themselves, use the same two functions (`tracks_view.js`). The canvas gets the size `width × height` in CSS
  pixels (default: its size in the page) at the device's pixel ratio.
- → `{ ok: true, terrain, nm, clear }` — `clear` (SOG-0464, at the request of the missions workshop; SOG-0502 added `level`, `after` and `afterNm`) is `{ minFt, atNm, afterNm, below, level, after }`: the smallest margin in feet, **in the cruise** (TOC to TOD, else without 5 % at each end: at the ends the planned altitude is the ground's), between the planned altitude and the relief of the corridor, where it is (NM from the start) and whether it is negative (a cruise under the relief); `null` without relief read or without `levelFt`. `level` is `'red'` under 0 ft, `'orange'` from 0 to 499 ft (one threshold, `CLEAR_ORANGE_FT` = 500, until SOG-0534 gives the flight rules'), `''` above; `after` the last NAMED point before the lowest one (`''` when none is named) and `afterNm` the distance from THAT point to the lowest one (`atNm` when none is named): the sentence's `{nm}` is `afterNm` (« à 5 NM après P2 », not the 62 NM from the start). **Contract (Création, SOG-0482 lot 5, « À compléter »): the result of `drawProfile` KEEPS carrying `clear`** (`{ minFt, atNm, afterNm, below, level, after }`, `null` without relief or level), whether or not the caller gives `t`; it is guarded by case D280. **SOG-0502: the block says it itself** — it paints on the profile the faulty part of the cruise line in the alert colour (frame tokens `err` / `warn`) and a mark at the lowest point carrying its number (`−120 ft`, `380 ft`: never the colour alone), and, when the caller gives its translator (`t`: `ctx.t`; `fmt`: `{ nm, ft }`, its number writers), writes the line under the canvas (`<p data-clear-line data-clear="red|orange">`, hidden without a sentence): « Croisière sous le relief : {ft} ft trop bas, à {nm} NM après {point} » (red), « Croisière à {ft} ft seulement au-dessus du relief, à {nm} NM après {point} » (orange), four languages, written ONCE here (`clearSay(clear, t, fmt)`). The Map's profile (`profile_view.js`, which draws without `drawProfile`) and the workshop receive the same pieces: `clearance(data)`, `paintClear(ctx, geo, data, clear, { scale })`, `clearLine(canvas, clear, t, fmt)` are exported. The name written under the axis is `id`, else `name`. `terrain` is **false when no relief could be read** (offline, no `load`, a refused tile): the profile is then built without relief and the
  caller must SAY so (« relief indisponible »); `nm` the length of the route. `{ ok: false, stale: true }` when a newer drawing of the same canvas took its place (nothing
  painted; call again freely while a place is dragged). `null`: fewer than two positions, a route of no length, or the libraries did not load.
- Declare in `meta.files` (offline): `../maps/lib/profile_embed.js`, and the five scripts (`../../frame/lib/vlimit.js`, `../maps/lib/aero_symbols.js`, `../maps/render.js`,
  `../maps/lib/vertical_profile.js`, `../maps/profile.js`).
- Bench `lib/test/profile_embed.html`, case D268; the Map's own profile cases are unchanged (the Map does not use this file).
- **Every caller of `SiaProfile.draw` passes the two options `zoneFamily` and `zoneKey`** (`lib/vertical_profile.js`; SOG-0797,
  noted by the relay on 4 Dec 2026 with SOG-0813): `zoneFamily: a => MapsRender.familyType(a)`, `zoneKey: a => MapsRender.shownType(a)`,
  as `profile.js` does (and so `drawProfile` above, which draws through it). Otherwise a space « OTHER » of class A to D is drawn in
  the brown of an unknown type instead of a CTA's blue, and the legend loses its « espace contrôlé » line. Both options have no
  effect by default today; at the next change of `vertical_profile.js` their default becomes this rule.

## 7 ter bis. The map of a flight off-screen, for printing — `lib/map_embed.js` (SOG-1024 lot 1, 2 Jan 2027)

The ergonomist's option A (2 Jan 2027): the printed brief carries the map of the flight as the Map draws it, without the Map being open. The Map's drawing (`render.js`),
its reading of AeroDB and its display profile are **reused**, not copied: two pure files were taken out of the Map for it, and the Map calls them too.

```js
import { loadEmbed, embedProfile, routeImage } from '../maps/lib/map_embed.js';
import { styleFor } from '../maps/lib/map_base.js';
const { profile } = embedProfile({ ui, repo, flight, heli });     // the profile the Map would draw for this flight
const r = await routeImage({ route, marks, distanceNm, profile, aerodb, style: styleFor(opts), level });
// → { canvas, credit, plain, scaleNm, sources } ; null with nothing to frame
```

- `lib/profile_of.js` (pure; taken out of `layers.js`): `modeOf`, `repoZoom`, `withRepo`, `zoomDefaults`, `modeProfile`, `builtinProfile`, `layerDefaults`, `applyLayers` (the core
  of `effectiveProfile`), `flightLayers`, and `printProfile({ ui, repo, rules, levelFt, heli })` → `{ profile, layers, mode }`: the pilot's layers kept on the device
  (`cache/maps/ui.json`) applied to the built-in profile of the mode, as the Map does (case K3833: the same profile, field for field).
- `lib/aero_read.js` (pure; taken out of `data.js`): `readAero(aerodb, { route, box, profile, corridor }, { read, prev, xp })`, the body of `loadData` with the same order of
  reads, and its helpers (`corridorBoxes`, `keyOf`, `many`, `union`, `withOtherZones`, `cleanNat`, `corridorOf`, `groupOf`). `data.js` passes its memory (`readOnce`) and
  the X-Plane reading; the brick reads without memory.
- `routeImage` draws the map in a hidden container of fixed size (`width × height` CSS px, `pixelRatio` 2), waits for the tiles (`wait`, default `TILE_WAIT`), takes the image
  (`preserveDrawingBuffer`) and **removes the map at once** (nothing is kept but the canvas). Past the delay: the plain background (`drawPlain`, the outlines of
  `aerodb.zoneOutlines()`, no network) and `plain: true`, `credit: ''` (case K3831). Over the base: `MapsRender.draw` in the paper theme (`PAPER`), TOC and TOD set along the
  route from `flight.profile.marks` (`marksOn`, case K3834), a scale bar of a round length (`niceNm`) and the north, inside the brick (case K3830).
- `credit` is read in the style's attributions (tags stripped), never written here; `sources` lists the sources of the base at the capture: never a canvas, image or video
  source — a posed chart (« Superposer ») never enters (case K3832).
- **No host is added**: the style is the caller's (`styleFor`, the Map's hosts); the caller declares them in its `net`. No interface text: the caller writes « Fond uni » / the
  credit under the image in its language.
- Declare in `meta.files`: `../maps/lib/map_embed.js`, `../maps/lib/profile_of.js`, `../maps/lib/aero_read.js`, `../maps/lib/map_base.js`, `../maps/zoom_table.js`,
  `../maps/state.js`, the scripts of `LIBS` (`../../frame/lib/vlimit.js`, `../maps/lib/aero_symbols.js`, `../maps/render.js`, `../maps/render_airspace.js`,
  `../maps/render_route.js`, `../maps/lib/profiles.js`) and `../maps/lib/maplibre-gl.js`.
- Bench `lib/test/map_embed.html` (invented data), cases K3830 to K3834; the Map's cases are unchanged (the Map calls `profile_of.js` and `aero_read.js`, not `map_embed.js`).

## 7 quater. The painter of VFR traces — `lib/trace_paint.js` (14 Dec 2026, asked by the Maintenance › Cartes screen)

ONE definition of the look of a VFR trace (traffic circuit, VFR route): the Map's `circuits.js` `drawCircuits` and the Maintenance › Cartes screen
call it; no style of trace is written anywhere else. Pure: no module state, no page, no network.

```js
import { paint, traceColor, TRACE_LOOKS, traceSwatch } from '../maps/lib/trace_paint.js';
// declare in the module's meta: files '../maps/lib/trace_paint.js?v=0'
paint(ctx, toC, trace, { state, theme, look }) // → true when something is painted
traceSwatch(ctx, x, y, w, h, look, { state, theme }) // a legend swatch: a stretch of trace painted by paint itself in the rectangle — the pattern, not a colour square
vertexStyle(look, { theme, aircraft }) // → { ink, ring, r }: the style of a VERTEX of a trace (a point placed on the drawing: intermediate_waypoint), for a caller that draws its own marker
paintVertex(ctx, x, y, look, { theme, aircraft }) // paints that vertex (the Map's vertices of the VFR sequences go through it)
```

| Argument | Contract |
|---|---|
| `toC(lat, lon)` → `{ x, y }` | the caller's projection, in pixels of `ctx` (Maintenance converts its page coordinates through the calibration before calling) |
| `trace` | `{ aircraft: 'fixed' \| 'rotary', kind: 'circuit' \| other (a route: thinner line), segments: [[{ lat, lon }, …], …]` (open sub-paths, never joined; a closed tour comes with its first point repeated), `arrows: [{ lat, lon, az }]` (the author's arrows, true degrees) `'branch'` (one arrow in the middle of each branch longer than 24 px, in the order of the points) or `'end'` (one, at the end of the last sub-path: a one-way sequence), `label`: text or `null` (above the longest branch) `}` |
| `state` | `'reviewed'` (reviewed by a person: solid line on a background edge), `'unreviewed'` (read by the reader, not reviewed: a HOLLOW line — wide in the family's colour, core in the background colour — and arrows in outline), `'schema'` (a schema, not a line read: the extraction file's tour, the straight line between two reporting points of a sequence without a line read — a THIN solid line, 1 px, the family's colour at 55 %, no edge; the ergonomist, 14 Dec 2026: no dash, taken by « alternative », no hollow, taken by « not reviewed »; `'xml'` before). « Hollow » says « not reviewed » and nothing else in this painter |
| `theme` | `{ bg, dark }`: the background colour (edge, hollow core) and night |
| `look` | optional, a style NAME of the painter's table `LOOKS` (the keys: `TRACE_LOOKS`), for a caller that is not the Map; none, or an unknown name, is the Map's style. The caller passes a name, never a colour (16 Dec 2026, case K1848). `check`: the reviewed traces of the verification page of Maintenance › Cartes, a solid magenta line `#e6007e`, 3.5 px; `candidate`: the traces found by the reader, not reviewed, another colour AND another pattern — teal `#00897b` ROUND DOTS, 4 px, on a continuous background edge (never a dash: it would read as a printed circuit; the pattern takes precedence over the role's dash and over the hollow of « not reviewed »). The night keeps the day's tint (the chart stays light paper). A schema stays 1 px under a style |
| vertices | the points placed on the drawing (`intermediate_waypoint`, origin `manual` or of the analysis) go with their traces and take the same `look` (16 Dec 2026, case K1849): under a style, its ink, a disc of 1.3 × its line width, ringed with the background; without one, the Map's vertex (the family's colour, 2.5 px, no ring). A caller that draws them as page markers takes `vertexStyle` — never a colour of its own |

The grammar of the VAC (the user, 14 Dec 2026): the COLOUR says the family (or the departure), the DASH the role (or the category), the HOLLOW « not reviewed » only;
its correspondences are ONE set of tables at the head of the module (`FAMILY_INK`, `ROLE_DASH`), never values spread in the drawing, and an entry comes in only with
the data that carries it. Today the data carries `aircraft` (`fixed`: black, white at night, solid; `rotary`: green, `traceColor(aircraft, dark)`) and `kind` (the
helicopter is solid green: the user, 14 Dec 2026, « le tiret est toujours alternatif »; violet for a departure and dash for « alternative » come with their data). A REFUSED trace is
never painted: the caller leaves it aside (the user, 14 Dec 2026: « tu peux les mettre sur la carte, s'ils n'ont pas été refusés »).

## 8. The weather cross-section: what maps reads from the frame and atmosphere

The sheet's "Weather" content (SPEC § 9) calls atmosphere's pure renderer with data read through the frame's weather layer.
Nothing is written, nothing is asked of Open-Meteo.

- **Data**: `ctx.weather`, the frame's single weather layer (grid of the flight, world; cache only), whose contract is
  frame/INTEGRATION.md § 14. The map asks it for what the cut needs (the model of the route's middle point, the cut's places
  and variables at the flight's level, two UTC days) and draws only what is already kept; anything missing gives "No forecast
  …" (SPEC § 9). The call: `ctx.weather.grid(sectionPlaces(points), depTime, sectionVars(levelFt, points), { model:
  ctx.weather.modelFor(mid).id, cacheOnly: true })`; null or no `locs` is "No forecast"; `locs` go through atmosphere's
  `locations()`.
- **Files** (`meta.lazy`, loaded by a dynamic `import()` at the first "Weather"): `../atmosphere/section.js` (`drawSection`,
  `sectionPlaces`, `sectionVars`, `sectionModel`, `sectionLegend`), `../atmosphere/atmo.js` (`locations`, `cruiseKtOf`) and what
  they import (`../atmosphere/texts.js`, `../fuel/winds.js`).
- **What is drawn**: `drawSection(el, { route, levelFt, profile, profileLevelFt, depTime, cruiseKt, locs, labels, fmtLvl, cloudRgb,
  id: 'mp-wx', model, width, height, minHeight: 0, cursorM, dark, window })`. `profile` is the flight's `profile` only when fuel wrote
  it (`by` absent or `fuel`), with `profileLevelFt` = the level it was computed for (fuel's TOC / TOD hold at one level only);
  `depTime` (seconds) is `started.at` when started, else `planned_at`, else now (`weather.when` is local time and is not used);
  `cruiseKt` from the route text, else 200; `labels.strips` are maps' own four-language texts (the five surface strips);
  `fmtLvl` is `formatLevel` with the airline's transition; `model` is computed once per flight (`sectionModel`) and passed;
  `width` and `height` are the content area's whole size (no padding, no box of the module's own); `id` keeps the SVG definitions
  distinct from atmosphere's own screen (dual view) — **atmosphere's INTEGRATION § 5 should list `id`**.
- **The legend of the cut** (the "i" chip, V3_SPECIFICATION § 7.1 rule 14). Contract read in `modules/atmosphere/section.js`:
  `sectionLegend({ kind: 'cut' | 'slice', layers, strips, cloudRgb, t })` is pure and returns `[{ key, labels [fr, en, de, es], label,
  swatch }]` in reading order; **`swatch` is a string: a complete SVG of 28 x 14** (`<svg … style="--at-computed:…" aria-hidden>`), already
  drawn with the cut's own tokens (`var(--at-computed|planned|requested|terrain)`, `--sog-muted`, `--sog-border`, `--sog-chart-*`: the
  variables are set on the SVG itself) and its own gradients / hatches; it is not `{ css }` and has no `kind`. `key` is `computed`, `planned`,
  `requested`, `toc`, `cloud`, `temp|da|rh`, `iso`, `inv`, `ice`, `wind`, `cu`, `terrain`, `points`, `strips`. `layers` and `strips` must be
  the ones passed to the drawing, `t` takes a four-language row (the Map passes `row => ctx.t(row)`; without it the labels are French).
  The Map therefore (1) draws the cut with an explicit `layers` (`WX_LAYERS`: the set `drawSection` takes by default) and asks the legend
  for the same ones, `strips` being what `sectionSvg` decided, **read from the `geo` the drawing returns** (`geo.strips`, `geo.layers`: the
  request of 25 Oct, served by atmosphere's `d785ec7c6`; the Map no longer recomputes the 260 px rule), (2) puts each row's SVG as it is in its
  box (`.mp-lg-svg`, `data-key` = the row's key) and the label beside it. The legend therefore says what is drawn in the window.
- **The cursor**: `cursorM` = maps' `S.cursor` (metres from the departure), and a tap on the drawn section calls the same
  `setCursor` with `geo.nmOf(x) × 1852`, using the geometry `drawSection` returns.
- **A window on the distance axis: served** (rule 20 of V3_SPECIFICATION § 7.1, 25 Oct 2026; contract: atmosphere's `INTEGRATION.md` § 5,
  `o.window`, `geo.window`, `geo.top`, `geo.strips`, `geo.layers`; used by the Map since lot `v3-maps-coupe-fenetre`). The request, as it was
  written and as atmosphere delivered it. The Map zooms its profile and wants the same gesture on the cut. Option of `drawSection(el, o)` (and of `sectionSvg(M, o)`, which
  it calls): **`o.window = { from, to }`**, distances **in NM from the departure** (the unit of `geo.xOf(nm)` / `geo.nmOf(x)`), none or
  `{ from: 0, to: total }` = the whole cut as today. When given, the cut must: (1) map the plot's width to `[from, to]` and clip to it, so
  `geo.xOf(nm)` and `geo.nmOf(x)` follow the window (the Map places its cursor with `nmOf` and draws nothing else on the cut); (2) draw only the
  columns / field inside it, **refitting the vertical axis** to what is visible if it can (flight level, terrain, top of the cloud and of
  the field) — if it keeps its own top, say so; (3) filter the distance-axis graduations, the route points' names and the TOC / TOD, the
  NM marks and the tick labels to the window, and keep the names inside the frame; (4) put `geo.window = { from, to }` (the window really
  drawn, after its own bounding) in the geometry, and return the same `geo` fields as now. The window is bounded by the caller (at least 5 NM,
  inside `[0, total]`); the cut may refuse it and draw whole (then `geo.window` is absent and the Map shows no "Whole flight" button).
  **What the Map does with it**: one window per route, `S.axw` (the profile's frame) and `S.axx` (the sheet's body, where the cut is drawn) are
  two `createAxisWindow` helpers, one per container, that hand each other the window after every gesture (`set(…, { quiet: true })`);
  every drawing reads `S.axw`. `total` = the route's length from the profile (`S.prof.total` / 1852, the same number for both), `min` = 5 NM,
  `plot` = `{ x0, x1 }` from the cut's own `geo` (`geo.x0`, `geo.x0 + geo.pw`, plus the svg's offset in the body). `weatherBuild` passes
  `window: { from, to }` while zoomed (else `null`), and states what was drawn on the body: `data-window` (`from,to` NM), `data-top` (ft),
  `data-strips`. One finger stays the cut's cursor (a tap places it, it opens no slice: the Map has none), so a double tap needs no delay
  (atmosphere waits 320 ms because a tap opens a slice there).

## 9. Routing over the airways — `frame/lib/routing.js`

Shared code, so a frame library: fuel's "Auto" button calls it (`import * as RG from '../../frame/lib/routing.js'`, declared in
fuel's `meta.files`); the map does not use it. An ES module with no state of its own, no page, no network; it imports
`frame/lib/route_text.js`. Bench: `frame/lib/test/routing.html` (moved with it).

| Function | Contract |
|---|---|
| `route(aerodb, a, b, { altFt, reachNm, detourPct, minNm, padPct })` → `Promise<{ points, text, nm, dct, routes } \| null>` | the path from `a` to `b` (`{ id, lat, lon }`) over the airways open at `altFt` (default 6,500 ft); `points`: `a`, the airway's nodes, `b` — `{ id, lat, lon, via }`, `via`: the airway that reaches the point (`'DCT'` for a direct entry or exit, `''` for `a`), `awy: true` on the nodes the text does not write; `text`: `LFRS DCT TSA01 UT460 TSA05 DCT LFML`; `nm`: the path's length; `dct`: it contains a direct part; `routes`: the airways, in order. `null` when no airway serves: leg of 40 NM or less, far from every airway, no path open at that level, detour over 40 % |
| `expand(aerodb, chain, { altFt, altOf(i), skip(i), … })` → `Promise<{ points, legs, nm, routes }>` | the same for a chain of points, one `aerodb.airways({ bbox })` call; `altOf(i)`: level of leg `i`; `skip(i)`: keep leg `i` direct; `legs[i]`: `{ status: 'routed' \| 'short' \| 'far' \| 'none' \| 'detour' \| 'skipped', routes, nm, points }` |
| `leg(segments, a, b, altFt, opts)` → `{ points, routes, nm, why }`, `airwayGraph(segments)`, `shortest(graph, a, b, altFt, reachNm)` | the pure parts, on segments `{ route, a, b, lower, upper (ft), nm }` |
| `tokensOf(points, { dct })`, `textOf(points, { dct })` | `route_text.js` tokens and normalised text of points carrying `via`; `dct: false` writes no DCT |
| `RoutingError` (`code: 'base'`, `state`) | thrown when aerodb has nothing to read: the base is missing, which is not "no airway" |
| `DEFAULTS`, `nm(a, b)` | `{ reachNm: 60, detourPct: 40, minNm: 40, padPct: 15, ifrMinFt: 6500 }`; great-circle distance in NM |

Rules: an edge is open when floor − 100 ≤ level ≤ ceiling + 100 ft, both directions; entry and exit go direct to the 8 nearest
nodes within `reachNm`; one node per identifier within 2 NM; a composite designator (`G54-R66`) is read as the airway one was
following; the corridor is the chain's box widened by `reachNm` plus `padPct` % of the direct distance. Limits: no one-way
airways, no fine level restriction, no SID / STAR, no crossing of the date line.

## 10. Window on a distance axis — `lib/axis_window.js` (25 Oct 2026, rule 20 of V3_SPECIFICATION § 7.1)

The gesture of the vertical drawings, written once: the Map's profile and the weather cut (atmosphere's own screen, and the cut in the Map's sheet; § 8) use it. An ES module, no state of its own, no timer, nothing written in the page; `import { createAxisWindow } from
'../maps/lib/axis_window.js'` (declare it in the module's `meta.files`).

`createAxisWindow(el, { total, onChange, min, plot, enabled })` → `{ from, to, zoomed, active, set(from, to, { quiet }), reset({ quiet }), stop() }`

| Argument | Contract |
|---|---|
| `el` | the element that receives the pointers (the module sets `touch-action: none` on it: the pinch is then the helper's, not the page's) |
| `total` | the flight's length in NM, a number or a function (it changes with the route) |
| `onChange(from, to)` | called **only if the window changes**, at every pointer event of a gesture: the caller coalesces its redraw (the Map: one `requestAnimationFrame`) |
| `min` | the least NM visible (default 5; never more than the flight) |
| `plot()` | `{ x0, x1 }`: the left and right of the plot frame, px from the element's left edge (the window maps to it); default the element's width |
| `enabled()` | `false` disarms everything (the Map: Edit mode, or another content open in the sheet) |

Gestures, in the capture phase of `el`: two pointers = pinch (zoom around the middle of the fingers, which also moves the window); double
tap (two short taps within 350 ms and 40 px) or `dblclick` = `reset()`; wheel = zoom around the pointer (with `ctrlKey`, a trackpad pinch too, always; without it unless the profile is inside a page that scrolls: `pageScrolls()`), a horizontal wheel (`deltaX`) moves a tight window
(`preventDefault`); a mouse drag beyond 4 px = pan, only when the window is tight; **a single touch or pen pointer is never taken or stopped**.
While a pinch lasts, and until every finger is up, the events of the pointers are stopped (`stopImmediatePropagation`) so the caller's own
handlers (the cursor) do not run; `active` says so too. `set()` / `reset()` bound the window (`min`, `[0, total]`, centre kept) and return
whether it changed; `quiet: true` does not call `onChange` (the caller redraws itself). The window is **never stored** by the helper; the
Map keeps it for the life of the page.
