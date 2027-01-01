# maps — decisions

Memory of the V3 maps module: every choice, dated, with its reason. Chat history is never needed. Separate from
aerodb's memory (`frame/aerodb/DECISIONS.md`), although the same session holds both roles.

- **9 Nov 2026 — `zone=<id>` in the mission address** (SOG-0051, V3 § 10.45; asked by Features SOG, whose mission sheet opens the Map from
  each zone to activate). Before, a zone no map centres (a polygon, the usual case) opened the mission's first map at its own extent, not
  the zone. Now `MapsMission.zoneBox(mission, id)` (the circle or the polygon's box, `fitGeo` with the zone type's 20 % margin and 5 km
  minimum: the same box the « zone » type of a map would take) is the view. **Choices of mine**: (1) with `&map=<file>` naming a map of the
  mission, that map's extent wins — Features' address adds `map` exactly when a provided map is centred on the zone, and that map was
  drawn at its own scale; (2) an unknown zone changes nothing; (3) `view=` (an imposed view) still wins; (4) the map shown is the one
  the address gives, the first without `map` (its profile and layers), only the view is the zone's. Noreg D121 (polygon in lower case,
  circle, unknown zone, map + zone; red without the code).
- **9 Nov 2026 — one-way airway segments on the Map** (SOG-0078, the ergonomics session's lot; AeroDB publishes `dir` F | B | FB per segment).
  - **Asked**: an arrow in the allowed direction, one per segment, at the middle, in the airway's hue, from zoom 9, never in the light drawing; the
    hover says « one way a → b » or « both ways »; FB and unknown change nothing. **Done as asked**, with one adaptation the ergonomics session
    left to me: the middle of a segment is where its name's box sits, so the arrow goes **beside the box** (the side with room, `u` .36–.37 in the
    bench) and is left out if neither side has room; without a box (short segment, names off) it is at the middle. Under 18 px a segment carries none.
  - **The zoom is the effective zoom** (the one every threshold of the Map compares, frame size included): « zoom 9 » on a small frame is a closer view than on a
    large one, as for the other layers; `env.zoom` is added to the drawing's frozen environment for it.
  - **Cost**: the triangles of a colour go in one `Path2D`, filled once; 608 arrows in the bench cost about +1 ms (4.9 → 5.9, 5.2 → 6.1, 6.3 → 7.3 ms); D68 stays
    under budget, and the light drawing (`light.js`) is untouched.
  - **Not done / not seen**: not seen on the user's rebuilt fr and gb files (the Map reads `dir` as published; the fixture carries it); a segment
    with `dir` known only on one of the two records of the same segment (the second is skipped by the existing once-per-segment key).
  - **Noreg** D118 (bench: F and B each one arrow in the right direction, FB and none have none, none under zoom 9, the cost) and D119 (the hover
    on the real Map, four languages by the text table).
- **9 Nov 2026 — the Map's memory on a widened window** (SOG-0067: the user's « not enough memory to open this page » on the widened Map,
  « a leak or a flaw of the display model »).
  - **Measured** (Chromium through the noreg harness, the Map of a flight with its base, CDP heap after a forced collection): **no leak.**
    Over 50 resizes, 200 gestures and 50 more resizes the JS heap stays at 9–12 MB (8.6 at the start), the event listeners at 190–260 and
    falling back (counts of `addEventListener` and `removeEventListener` rise together), the nodes at 475, the canvases in the page at 4. Over
    30 round trips Map → Fuel → Map: heap 11.1 → 13.2 MB (flat after the fifth), listeners 191 → 206, one WebGL context per mount and the
    previous one released by `map.remove()`. The 25 « leaked » add-listener calls per trip are MapLibre's own and do not accumulate.
  - **The flaw is the display model**: the overlay canvas, its copy for the gesture and the two profile canvases take the view × the
    screen's ratio (3 at most) × 4 bytes **without a bound**. Measured at 3440 × 1440 and a ratio of 3: 26 Mpx (104 MB) the overlay, 26 Mpx
    its copy, 13 Mpx (53 MB) each of the profile's two: about 270 MB of canvases of ours, beside MapLibre's (bounded to 4096 × 4096, 67 MB
    at most, plus its buffers). At 1280 × 800 and a ratio of 2 it is 4 MB a canvas: the memory grows with the area, a widened hi-dpi
    window is the case that breaks it.
  - **Done, smallest**: one rule, `canvasDpr(W, H)` (`canvas_scale.js`): the screen's ratio lowered so that a canvas never passes 8 Mpx
    (32 MB); the ratio of a normal window is kept (sharp), a 3440 × 1440 view is drawn at 1.3 (about 4 canvases × 32 MB at most). The
    unmount sets the four canvases to 0 × 0. The hatch tile of the airspaces was a canvas made **at every drawing** (the context is a
    new one each time, `MapsRender.themed`, so its pattern cache never hit): 70 canvases for 50 resizes, small (7 × 7) but an allocation
    in the hot path; made once now.
  - **Answer to « would WebGL be faster than OpenFreeMap + vectors »**: the background is already WebGL (MapLibre); what we draw on top is
    a 2D canvas at 3 to 6 ms a frame. On memory it is the 2D layers that grew without a bound (our four canvases), not the background; the
    bound above is the answer, a WebGL overlay would hold the same pixels in GPU memory.
  - **Not done / not measured**: no phone and no Safari (the message is Chrome's; Safari has its own 16.7 Mpx canvas limit, which 8 Mpx stays
    well under); the GPU memory itself is not readable from the page (the sizes above are the pixels × 4); a resize storm's transient peak
    (old and new backing stores before a collection) was not isolated; MapLibre's tile cache at a very large size was not measured. If the
    page still runs out of memory after this, the next suspect is `maxCanvasSize` of MapLibre and its tile cache, then the frame.
  - **Noreg** D117 (the pixels of the four canvases at 3440 × 1440 and 3 are under 8 Mpx — 26, 26, 13, 13 before; a 1280 × 800 view at 2
    keeps its ratio; the heap under 12 MB over 50 resizes and 100 gestures; 25 draws make at most 3 canvases; the unmount sets them to 0 × 0).
- **9 Nov 2026 — the profile's airspaces crossed, 2.8 s → 36 ms** (SOG-0063, the ergonomics session's go after the measurements of the day).
  - **Measured** (real base ie + gb + fr, EIDW–LFPO, 1280 and 390): `inRing` of `lib/vertical_profile.js` took about 3.0 s of the 3.5 s of
    main-thread time at opening, a single task of 2.1–2.3 s; the Map's first draw came at 4.0–4.3 s (0.6 s for LFPO–LFPB). Cause: every one of
    the 801 samples against every vertex of every ring of the 1 572 airspaces with a vertex in the route's box (57 222 vertices: some 46 million
    edge tests), and the profile is built twice (without, then with the relief), so twice that.
  - **Done**, in the copy (`lib/vertical_profile.js` already diverges from the studio's `shared/carto`, which is **not** touched): the ring's
    bounding box, computed once (`WeakMap`), tested before `inRing` — a point outside the box is never inside the ring (a closed ring is cut an even
    number of times), so the intervals are the same; the intervals kept for the next build with the same airspaces array and the same points (the
    second build's relief changes the limits, not where the route enters a ring), in objects of its own; the loop yields (`setTimeout 0`) when it has
    run 12 ms. The route box of ± 0.5° / 0.7° that selects the rings **is kept**: narrowing it would change which airspaces are found, and the
    boxes make it cheap.
  - **After** (same runs, real base): profile at 0.49–0.74 s (from 2.8–3.0), first draw of the Map at 0.56–0.85 s (from 4.0–4.3), longest task
    54 ms (from 2.1–2.3 s). Noreg D116 (synthetic base of 1 500 airspaces and 61 500 vertices on EIDW–LFPO: first build 36 ms against 2 095 ms before,
    second 1 ms, longest gap of a 5 ms timer 28 ms; the intervals compared one by one with the plain algorithm, on this route and on LFPO–LFPB).
- **22 Oct 2026 — role taken** by the aerodb session, at the ergonomics session's request.
  - Worktree `E:\DEFA-v3-maps`, local branch `v3-maps` from `origin/v3` (c83590c6a).
  - Port 8794, the role's port, was found taken by another process; 8798 is used instead.
- **22 Oct 2026 — lot 1, reading** ([READING.md](READING.md)), from the V2 studio (`apps/cpco/map_parser.html`,
  `shared/carto/*`), the mission generator (`apps/cpco/mission_editor.html`, `mission_skeleton.js`), fuel's
  `INTEGRATION.md` and the frame's contract.
  - The studio's core is portable once `el()` / `profileForMap()` take a profile object instead of reading the page.
  - Mission maps cannot redraw themselves today: their display profile exists only in a browser's localStorage.
- **22 Oct 2026 — answers of the ergonomics session** (to the five proposals below):
  - all five are accepted;
  - the V2 studio and generator changes are made by BUGS SOG on develop when lot 4 comes;
  - fuel will write `profile`;
  - the frame adds `meta.net` (hosts called directly by a module's library, added to the CSP) and `meta.lazy`.
- **Proposals of lot 1** (accepted):
  1. The studio and the generator write, per map, `profile_def` (copy of the profile), the resolved `bbox` and the
     `cycle`; the same goes for `vertical_profile.profile_def`. Older missions use the built-in profile of their type.
  2. Fuel writes the climb and descent figures with the flight (`profile: { climbFpm, climbKt, descentFpm, descentKt,
     tocNm, todNm }`), rather than maps computing them a second time.
  3. The frame allows the tile hosts (OpenFreeMap, VersaTiles) and the terrain tiles, and offers a "cache on first
     use" list so that MapLibre (1 MB) is not precached by every phone.
  4. Without tiles (offline, or refused), the map is drawn on a plain background with the country outlines of
     `aero_zones_geo.js`.
  5. Lots: 2 the route map of the planned flight, 3 the vertical profile with the common cursor, 4 the mission maps
     redrawn.
- **22 Oct 2026 — lot 2, the route map of the planned flight** ([SPEC.md](SPEC.md), [INTEGRATION.md](INTEGRATION.md)).
  - **Copies in `lib/`**: the frame's service worker keeps only `frame/` and `modules/`, so `aero_symbols.js` (with a
    header line naming its origin) and MapLibre are copied there. The country outlines are generated by
    `tools/build_maps_outlines.py` (350 KB).
  - **Base map**: OpenFreeMap `positron`, a light style under the ICAO symbology. MapLibre is loaded with a script
    element: it is a UMD bundle, not an ES module.
  - **Display profile**: a built-in "IFR route" profile in the module, derived from the studio's `ifr-simple` and
    `ifrRouteProfile`. Low or high airways and airspaces follow the flight level; aerodromes, navaids and MORA are on.
  - **Overview declutter**: below 120 px per degree, a whole route on a phone was unreadable (every aerodrome and
    VOR rose of France). Only what is within 15 NM of the route is drawn; closer views show everything.
  - **Route on top**: the route's labels are reserved first in the placer, and the route is drawn last. In the first
    version the symbols hid the point labels.
  - **Data area**:
    - overview: the route's area; closer: the view plus 15 %;
    - airspaces and airways: the route's corridor only. In the first version a portrait view of a west-east route
      opened eleven zones.
  - **Plain background**: static, fitted to the route; no pan or zoom without tiles in this lot.
  - **Test page**: `modules/maps/test/index.html` mounts the module outside the frame, which does not list it yet. It
    uses the real data layer (local transport, references from the launcher) and seeds a flight
    (`?flight=ifr|low|none`, `?tiles=0`).
- **Measurements of lot 2** (375 px, launcher on 8798, the 13 reference zones, flight LFRS → LFML at FL270, 370 NM):

| | CPU ×1 | CPU ×4 |
|---|---|---|
| Mount to first drawing with data, tiles (MapLibre loaded) | 519 ms | 1,406 ms |
| Same, plain background | 254 ms | 798 ms |
| JavaScript heap | 20–35 MB | 20–46 MB |

  - Data read: France's meta, airspaces 2,790 KB, aerodromes 327 KB, navaids 52 KB, airways 266 KB and MORA 32 KB.
  - Spain (airspaces 3,623 KB), Switzerland and Germany were read too. aerodb picks zones by their bounding frames
    plus half a degree, and Spain's mainland frame covers the south of France west of 3.8° E. That is about 3.9 MB of
    airspaces never drawn.
  - Proposed to the ergonomics session as an aerodb lot: the manifest lists, per zone, the one-degree cells its data
    cover, and aerodb chooses zones by those cells.
- **22 Oct 2026 — aerodb: zones by data cells** (aerodb commit 0812a6ad5, at the ergonomics session's request): the
  manifest gives each zone's one-degree cells. Germany is no longer read for LFRS → LFML; Spain only through the
  single corridor rectangle, hence the leg-by-leg corridor of lot 3.
- **22 Oct 2026 — lot 3, the vertical profile** ([SPEC.md](SPEC.md) § 4 bis).
  - **The studio's profile code** is copied unchanged (`lib/vertical_profile.js`); `profile.js` adds fuel's trajectory,
    the MORA fallback, the cursor geometry and what lies under the cursor.
  - **Fuel's trajectory first**: `tocNm` and `todNm` come from fuel's quote. Drawing them as they are keeps the map,
    the profile and fuel's result in agreement. `SiaProfile`'s own plan is the fallback.
  - **Only the airspaces the trajectory enters**: at FL270 from Nantes to Marseille, every TMA and CTA under the route
    made the 351 px profile unreadable. The strip then lists, as "the airspace under the finger", the ones at the
    planned altitude, which is what a pilot asks.
  - **Terrain at zoom 9** (about 300 m, half the tiles of the studio's zoom 10); the highest point within 1 km either
    side is kept, as in the studio. Offline: the MORA of the cells crossed, said in the status line.
  - **Cursor**: on the profile, pointer events (`touch-action: pan-y`, so a vertical swipe still scrolls the page); on
    the map, a tap near the route, never a drag (dragging pans the map).
  - **Corridor leg by leg** for airspaces and airways (2 NM for the profile, 12 NM for the map).
  - **Menu entry** added in `frame/app.js` after fuel, as the ergonomics session asked.
  - **Layout**: map 52 % of the screen height (at least 260 px), profile 30 % (200 to 340 px), the strip under it.
- **Measurements of lot 3** (375 px, LFRS → LFML at FL270 with fuel's profile; 13 reference zones):

| | CPU ×1 | CPU ×4 |
|---|---|---|
| Mount to first map drawing with data (tiles) | 221 ms | 1,176 ms |
| Mount to profile drawn (20 terrain tiles) | 1,530 ms | 2,634 ms |
| JavaScript heap | 35 MB | 28 MB |

  - Data read: France 3.54 MB (meta, airspaces 2.8 MB, aerodromes, navaids, airways, MORA), plus Spain and
    Switzerland about 100 KB without their airspaces: 3.64 MB, against 7.7 MB in lot 2.
  - LFBO → LFMT at 8,000 ft without fuel's profile: 7 terrain tiles, profile in 1.1 s.
  - Offline (`?tiles=0`): plain background, profile with MORA, both said in the status line.
- **22 Oct 2026 — lot 4, the mission maps** ([SPEC.md](SPEC.md) § 4 ter).
  - **Specification for V2** (sent to the ergonomics session, made by BUGS SOG on develop ea077ae36, reported on v3
    f799f8429):
    - `profile_def`, `resolved_bbox`, `cycle` in each `maps[]` entry;
    - `profile_def`, `cycle`, `route_points` in `vertical_profile`;
    - the registry ignores them only in those two places, and carries them over map by map on a new version.
    - `resolved_bbox` is a key of its own: `bbox` stays an input that the studio reads as a constraint.
  - **Missions read as "reference"**: listed from the tree, only the chosen YAML read.
  - **Built-in profiles generated, not copied by hand**: `tools/build_maps_profiles.py` extracts `defaultProfiles`
    from the studio and derives `ifr-low` and `ifr-high` as `ifrRouteProfile` does. The `vprof` profile keeps every
    airspace type.
  - **No overview declutter on mission maps**: their profile was chosen for that map; what it asks for is drawn.
  - **Base styles**: the studio's own vector style, OSM and OpenTopoMap need hosts outside `meta.net`, so they become
    `positron`; the OpenFreeMap and VersaTiles styles are used as named.
  - **Route levels kept**: `route_points.alt_ft`, and the levels of the parsed route text, drive the mission's vertical
    profile (FL240 to PT1, then FL260 from PT3 in the test mission).
  - **Layout fix**: a long map description made its chooser wider than the screen; the choosers now shrink (ellipsis).
  - **Seen in the data, not in the code**: a town labelled "Béziers" near Châtellerault comes from the published towns
    (GeoNames).
- **Measurements of lot 4** (375 px; test missions from `tools/jeu_essai`, plus I-999A carrying the studio's fields):

| | CPU ×1 | CPU ×4 |
|---|---|---|
| I-001A overview (built-in profile): first drawing / profile | 365 ms / 1,387 ms | 1,056 ms / 2,175 ms |
| I-999A overview (`profile_def`, `resolved_bbox`, `cycle`, `route_points`): first drawing / profile | 230 ms / 1,023 ms | 1,052 ms / 1,919 ms |
| JavaScript heap | 24–30 MB | 27 MB |

  - Mounted through `frame/index.html#maps?mission=I-999A&map=cibleI-999A.png`: chooser with 13 entries, built-in VFR
    detail profile for the target map (no copy on that map), map and profile drawn, no error.
  - Not checked end to end: a mission saved by the V2 studio itself; the test mission writes the same fields by hand.
- **23 Oct 2026 — designs, day and night** (design lot 2, `frame/design/INTEGRATION.md`).
  - **A colour-mapping context rather than edited copies**:
    - the studio's symbols and profile write white, ink and greys by value, and the copies stay unchanged;
    - `themed()` swaps those values for the tokens as they are set;
    - the module's own code uses the tokens directly (`paper()`, `S.theme`).
  - **Night**:
    - the OpenFreeMap `dark` base, since light tiles would stay white;
    - dark cartographic colours lightened by 45 %. Before that, blue aerodrome codes and purple route labels on dark
      halos were hard to read.
  - **Checked through `frame/index.html`** at 375 px, flight map and mission map, in standard, cabinet and field, day
    and night (12 runs, design set in `device/design.json`). The profile background equals `--sog-chart-bg` in each
    case, nothing is white at night, there is no JavaScript error, and `f-tools` and `f-muted` are in place.
- **23 Oct 2026 — lot 5: airway points, presets, density, tooltips, live view.**
  - **Reference**: Navigraph high-level IFR charts given by the user (boxed airway names along the segment, minimum
    level, segment distance, tracks, fixes as triangles, MORA "3⁵").
  - **Airway points**: the ends of the segments drawn. A navaid at the same place (within 0.05°) is drawn with its own
    symbol, even when the profile hides navaids; the other points are triangles. Their names pass before the track
    labels, which are placed last.
  - **Presets rather than a free profile editor**: four choices cover the captures (low, high, VFR) and the automatic
    one. Auto follows the level of the current flight (FL195, as the V2 `ifrRouteProfile`). The VFR preset takes the
    studio's `vfr-detail` profile on the topographic `ofm-liberty` base. The choice is per device, in the frame's
    cache (`cache/maps/ui.json`), never synchronised.
  - **Density by zoom** replaces part of the overview rule: three tiers by pixels per degree (80, 300). The thresholds
    were set from 375 px screenshots: the fixes appear from the mid tier, otherwise a phone showing France never sees
    them.
  - **Tooltips on the label's place**:
    - the airspace tooltip uses AIP notation, the same in the line under the profile (before: "FL 195 – FL 999");
    - airway tooltip asked by the user ("no rollover on airway names on the map"): `draw()` returns the boxes it
      placed, so the hit test uses exactly what is drawn, and needs no second layout;
    - touch: Chrome sends compatibility mouse events after a tap; they reopened the map's tooltip 450 ms after the tap
      that closed it, and the map's `mouseout` hid the profile's. Both are ignored now, and `mouseout` hides only the
      map's tooltip.
  - **`alt_ft` is a held level, not an altitude to reach**: fuel lot C defines it as the level from the point on
    (OFP "/F280"). It is passed to the profile as `lvl`, with `level.ft` on the first point; with `alt`, the profile
    would reach the level at the point and the steps would start one segment early. Missions keep the studio's
    meaning (altitude at the point).
  - **Bench**:
    - Chrome kept a 150 % zoom for host 127.0.0.1, so a "1280 px" emulation gave 853 CSS px (and "375 px" gave 250).
      The benches now run on `localhost`, which has no saved zoom;
    - the test page sets `body { display: block }` (frame.css gives the body the frame's two-column grid, which made
      the map 210 px wide);
    - 1280 px, mouse: presets VFR then Low IFR applied and kept; hover on TRA 43 → "TRA 43 C FL195|UNL …", hidden on
      leaving; hover on an airway box → "UP860 LEMKA → RALIX · 38 NM · 300° / 120° · FL195|FL500 · upper airway";
    - live view, flight written three times (new point, new level, `alt_ft` on two points): 3 redraws, aerodb reads
      25 → 25, header updated, steps FL240 → FL280 at LMG → FL180 at NEPIX with TOD recomputed;
    - 375 px, touch: airspace tap "TRA 9 A FL195|FL335", next tap closes; airway tap "A34 RUMEL → BUGUS · 30 NM ·
      003° / 183° · FL065|FL195 · lower airway"; profile tap "TRA 43 A FL195|UNL / TRA 43 W FL195|UNL"; no JavaScript
      error.
- **23 Oct 2026 — lot 6, planned (design for validation, nothing coded): editing the route on the map and the
  profile.**
  - **Asked by the user**: drag a waypoint (snapped to nearby fixes, navaids and aerodromes); tap a fix or a navaid to
    insert it in the nearest segment; remove a point; drag a point's level on the profile (steps); each gesture writes
    the current flight, fuel recomputes, the profile and the quote follow; an explicit "Edit" mode on the phone; undo
    the last gesture. "Edit the route" towards fuel stays for typed routes.
  - **One rule on every device**: an "Edit" toggle button in the map box, top right (the preset list stays top left).
    Outside the mode nothing changes. In the mode:
    - a press within 22 px of a route point drags that point (MapLibre's pan is off for that gesture only); a press
      elsewhere pans the map as usual, so the map stays usable;
    - a candidate under the finger (fix, navaid, aerodrome within 20 px) is ringed; releasing there snaps the point to
      it (its id and position); releasing elsewhere puts the point back (no free coordinates in lot 6: fuel and the
      OFP form expect named points; free points can come later as `4530N00215E`);
    - a tap on a fix, navaid or aerodrome not on the route inserts it where it lengthens the route least;
    - a tap on a route point opens a small card: its id, its level ("FL280 from here", or "continues"), "Remove";
      departure and arrival are never moved nor removed here (changing them stays in fuel);
    - on the profile, dragging the level line of a segment sets the held level from its first point (`alt_ft`, in
      steps of FL10; on the first segment, `level.ft`); a level equal to the previous one removes `alt_ft`;
    - "Undo" (in the mode) takes back the last gesture, up to 20, in memory only.
  - **Writing** (fuel INTEGRATION § 3, merge rule `record`): maps reads the record, changes `route.points` (id, lat,
    lon, `alt_ft`), rewrites `route.text` in the OFP form (`ID lat lon[/Fnnn]`, one entry per line) as fuel does,
    `distanceNm` and `trackDeg`, sets `by: 'maps'` and `updated_at`, keeps every other field, and writes it back 400 ms
    after the last gesture. `meta.writes` gains `pilot/` (document policy, same declaration as fuel).
  - **The quote**: fuel requotes when it sees a record written by another module (`by` ≠ `fuel`), at once when it is
    mounted (the dual view shows both), else at its next mount; it then writes `profile` again. Until then maps draws
    its own TOC and TOD and ignores the stale `profile.tocNm` / `todNm`. Reviewed 28 Oct (lot 2): only `by: 'maps'` makes the profile stale — `by` is the
    last writer of the whole record, and the frame writes `by: 'frame'` with the live position (`progress.actual`), which
    hid fuel's profile. To agree with the fuel session (one line in
    its INTEGRATION § 3).
  - **Cut**:
    - 6a: the mode, dragging and snapping, insertion, removal, undo, writing; checked at 375 px touch and 1280 px mouse;
    - 6b: the levels on the profile (drag, card), and the fuel requote contract once agreed.
- **23 Oct 2026 — the flight map's hierarchy and contrast** (asked by the user directly, done by the fuel session
  with the ergonomics session's agreement; the vertical profile was judged good and is untouched).
  - **Hierarchy inverted before**: aerodrome and beacon labels at 14.7 px, MORA at 16 px, the route's labels at 10 px
    and its NM marks at 8.5 px on a 3 px line — the route read last. Now, at scale 1: route 4 px over a 7.5 px casing
    of the halo colour (it stands off the airways and limits it crosses), points 4.5 / 6 px rings; route labels
    12 px, ends 13, marks 10; alternate 12, TOC / TOD 11 with diamonds edged in the background colour; aerodromes
    and beacons 10 px (`pointFont` 9 in the flight profile), airspace labels 9, MORA 12 (`moraFont` 9, no
    transparency on the text), airway labels 8.5, graticule 8 (`graticuleFont` 6). Strokes: airways 1.2 / 1 px at
    75 %, graticule 0.75 px at 30 %, airspace bands at 20 % (`zoneOpacity`). Mission maps keep their studio profile
    (only the route and the drawing rules apply to them).
  - **Cleaner overview**: beacons keep their long name only in the near tier of lot 5 (7 px elsewhere, unreadable);
    graticule labels go through the placer and give way to airspace and route labels. Applied on top of lot 5
    (cde954c55): its tiers, airway cartouches and fixes are kept as they are.
  - **Contrast (WCAG AA)**: `themed()` no longer changes the design tokens themselves — at night on the plain
    background it had lightened `--sog-chart-bg`, giving a grey map. A solid colour under 4.5:1 against the halo
    background is now lightened at night and darkened by day just enough (the field design's cream background had
    the restricted-area red at 4.18:1 and the airway blue at 4.26:1); translucent bands keep the 45 % rule.
  - **Bench** `modules/maps/test/render.html`: fictitious data (XX codes), no launcher; lists every text drawn with
    its size, colour after `themed()` and contrast. All texts ≥ 4.5:1 in standard, cabinet and field, day and night,
    at 375 and 900 px. The real base could not be used in that session; the module was checked to load and draw in
    the frame.
- **23 Oct 2026 — lot 5c: hover that follows the mouse, layers, around the route, VFR in full.**
  - **Mouse tooltip on labels only** (user's request): with a tooltip that follows the pointer, showing the airspaces
    under any point would keep a bubble on screen over most of France. It shows only over an airway box or an airspace
    label. Airspace label frames are taken by drawing the labels one airspace at a time, in the studio's order (largest
    first), through a view of the shared placer; the studio's copy is not changed.
  - **Layers per preset and per device**, stored as differences from the preset's defaults, so a change of a preset's
    profile still reaches the device.
  - **Families, not the profile's own list**: a ticked family brings all its types. This is what makes the VFR preset
    show TMA and R areas (the studio's `vfr-detail` names only D, P, CTR, PJE). UTA and LTA go with FIR: UTA FRANCE
    covers the whole country and would label every IFR map.
  - **Around the route only, and the close view**: off in VFR (the reason the VFR map went bare at a high zoom was the
    profile's families, but planning VFR elsewhere needs the whole view too). In a close view everything is read and
    drawn anyway: it is small, and it is where one looks.
  - **Cost of the whole view** (LFRS → LFML overview, 1280 px, France loaded): with the corridor 17 airspaces and 226
    airway segments, read in 1 ms and drawn in 4 ms; without it 177 airspaces and 1,111 segments, 2 ms and 11 ms. No
    zone more is read: aerodb already holds the zones the view touches.
  - **VFR density**: VRP at every zoom (names placed where there is room); obstacles stay for the close view only
    (about 2,000 on a 200 NM view: unreadable).
  - **Visual pass 3b8dc2cfb checked on the real base** (LFRS → LFML, 375 and 1280 px, standard, cabinet and field, day
    and night): kept as it is. The hierarchy holds (route 4 px on a 7.5 px edge above everything, beacons and
    airfields under the route labels, MORA readable), the night colours stay readable on the dark tiles, nothing is
    white at night. One defect fixed: the TOC / TOD labels covered the name of a route point (LUGEN); they now take
    the first free corner. Seen but not the map's: at 375 px the frame's header is wider than the screen in English
    ("up to date, 0 s ago", 170 px), which zooms the whole page out to 389 px.
  - **VFR routes** (transits of the Nantes and Cannes / Nice CTRs): not in what the publication reads. XML_SIA has
    routes of two kinds only, AWY (317) and PDR (112), and 1,098 VFR points; AIXM 4.5 has the same 429 routes. openAIP
    has reporting points but no VFR routes either. They are drawn on the VAC charts (PDF) only: a source would mean
    entering them by hand per aerodrome, or a paid source. Waiting for the ergonomics session's answer before any code.
  - **Missions keep the studio's meaning for `route_points[].alt_ft`** (altitude reached at the point), unlike the
    current flight's `alt_ft` (level held from the point): accepted by the ergonomics session until the studio
    changes.
  - **Bench**: 1280 px mouse: hover on "UTA FRANCE (LFFF)" (before the families moved) then on UN862 follows the pointer
    (567 → 570 px), 11.5 px, two lines, hidden off the label and off the map; layers: upper airways off → none drawn,
    kept in `cache/maps/ui.json`, reset → back; link `fuel?from=maps&focus=route`. 375 px touch: airspace, airway and
    profile tooltips unchanged, layers panel opened by a tap and scrolling inside the map, no button on a mission map,
    page 375 px wide. VFR close views near Limoges and Lyon (off the route): TMA, CTR, CTA, R, P with their limits,
    VRP with names. No JavaScript error.
- **23 Oct 2026 — lot 5d: map modes, Topo and CAM, hover kept 5 s.**
  - **The user's mock-up integrated as validated** (`modes-carte.css`, `modes-carte-exemple.html`): same trigger, grid,
    sizes and icons. Translated to the tokens: ink → `--sog-fg`, blue → `--sog-accent`, red → `--sog-err`, soft
    backgrounds as `color-mix` of the accent (or red) into `--sog-surface`, radii → `--sog-radius`. The breakpoint is a
    container query on the map box (460 px) rather than the window's 390 px, so the dual view also gets three per row.
  - **Icons**: of the four Lucide icons, `map`, `plane` and `chevron-down` were already in `frame/lib/icons.js` (the
    suite's drawings in the Lucide style; the plane already points up, so the mock-up's −45° rotation is not needed).
    Only `wand-sparkles` is added. No external dependency.
  - **CAM in English and German is "OAT"** (operational air traffic, the term of their AIPs); "CAM" in French and
    Spanish.
  - **Topo**: real relief, a MapLibre hillshade of the Terrarium tiles the profile already reads (host already in
    `meta.net`, nothing new in the CSP), under the labels of the base; added at each style load, removed outside the
    mode.
  - **CAM without AAR axes nor NAT tracks yet**: aerodb gives them (`aar()`: MILAIP ENR 5.7 XML, `nat()`), but maps
    draws neither. Drawing the AAR racetracks means taking over `shared/aar_tracks.js` (577 lines: pages, groups,
    racetrack geometry) and NAT needs its own drawing; proposed as a separate lot rather than half-done here.
  - **Hover kept 5 s** after leaving a label (user's request), background at 65 %; a new hover replaces it, a click
    closes it, a pan closes it.
  - **Bench**: frame at 375 px, standard, cabinet and field, day and night: grid three per row, accent and red
    readable, square corners in cabinet and field; 1280 px standard and field, day and night: six per row. Test page
    1280 px: Topo (profile `v3-topo`, hillshade, no airspace, 2,158 aerodromes, towns), CAM (16 types, R / D / P,
    TRA, RMZ at every level); hover visible 2 s after leaving, gone at 5.6 s, closed by a click; background
    `rgb(255 255 255 / .65)`. No JavaScript error. The page width at 375 px is still 389–393 px because of the
    frame's header (see lot 5c).
- **23 Oct 2026 — lot 6a: editing the route on the map** (design validated by the ergonomics session).
  - **The gesture is caught before MapLibre**: a capturing `pointerdown` on the map box decides whether the press is on
    a waypoint; then `mousedown`, `touchstart` and `touchmove` are stopped for that gesture only, which is what
    MapLibre listens to. MapLibre's own `dragPan` is never switched off, so a press elsewhere still pans.
  - **Anchors are what the map has read** (navaids, aerodromes, airway ends, RNAV points, VRP): no extra read, and
    what can be snapped to is what the user sees. No free point in 6a.
  - **Shown at once, written after 400 ms**, merged into the latest version of the record: fuel may have written in
    between (its requote), and its fields must not be lost.
  - **Text from the points**: as fuel does when it edits points, so airways of a typed route (`UN869`) are not kept
    once the route is edited here; the positions are in `points` (fuel's rule since b7c034620).
  - **Bench** (test page, LFRS → LFML on a view of the Bay of Biscay; 1280 px mouse and 375 px touch, same results):
    LUGEN dragged onto CNA → record `LFRS CNA NEPIX LFML`, `by: 'maps'`, 377.7 NM, the map did not move during the
    drag; tap on PT off the route → inserted between LFRS and CNA (420.7 NM); tap on PT → card "niveau précédent
    conservé · Retirer" → removed; drop 40 px away from any anchor → unchanged; Undo ×3 → back to LUGEN, Undo
    disabled; Done → mode closed. The profile draws its own TOC (63 NM) while the record is the map's. No
    JavaScript error.
- **23 Oct 2026 — lot 6b: levels on the profile.**
  - **A vertical drag in the mode, a tap still places the cursor**: the profile keeps its reading role, and the
    level gesture needs no extra button. Steps of 1,000 ft (FL10), clamped between 1,000 ft and the top of the scale.
  - **The level belongs to the point that opens the segment** (fuel's `alt_ft`: held from that point on); the first
    segment is the flight level, which the map now writes too (`level.ft`); a level equal to the previous segment's is
    removed rather than repeated.
  - **Bug found by the bench and fixed**: the live view reloaded the map's own earlier write after newer gestures
    (card "−", "−", "+" gave FL280 instead of FL270). It now ignores a version older than the one shown.
  - **Route text from fuel's `frame/lib/route_text.js`** (ed94e6442), as decided by the ergonomics session: the airway
    of a segment whose two ends did not change is kept.
  - **Bench**: 1280 px mouse: drag on the second segment → `LUGEN/F280`, page not scrolled; drag on the first segment →
    `level.ft` 20,000; card − − + → FL270; brought back to the previous level → `alt_ft` removed; Undo down to the
    start → FL270 flight, no step. Route "LFRS LUGEN UN460 DIDRU LFML": LFOO inserted on the direct LFRS → LUGEN →
    "LFRS LFOO LUGEN UN460 DIDRU LFML"; Undo → the original text; DIDRU dragged onto POI → "LFRS LUGEN POI LFML". The
    6a benches (375 px touch, 1280 px mouse), the touch tooltips and the live view pass unchanged. No JavaScript
    error.
- **23 Oct 2026 — lot 5e: refuelling and NAT tracks, CAM mode complete.**
  - **Geometry in aerodb** (`aerodb.aarTracks()`, `natTracks()`; frame/aerodb/DECISIONS.md), drawing here: the
    racetrack dashed so that it does not read as an airspace boundary, the outbound leg as an arrow (the direction to
    fly), the name beside the leg; NAT tracks dashed in slate, their letter and levels at the first point.
  - **Layers, on by default in CAM only**; a mission map whose studio profile asks for them (`aarTracks`,
    `natTracks`) draws them too, as the studio does.
  - **Bench** (1280 and 375 px): CAM over France → 51 tracks (SIMONE 14.1 NM left, YVETTE 14 NM right…), the UK's
    AARA; over the North Atlantic → NAT A to F with "NAT A FL350–400"; Auto → both off; touch tooltips and the page
    checks unchanged; no JavaScript error.
- **23 Oct 2026 — free points on the map** (fuel's end-to-end pass): a point dropped away from any anchor is no
  longer refused. It takes the position under the finger and the name of its ICAO coordinates (`icaoCoord` of
  `frame/lib/route_text.js`), which fuel reads back from `points`; useful in VFR and for helicopters. An anchor within
  20 px keeps the priority, and the name shown while dragging is the one the point will take. Bench: dropped 40 px
  from any anchor → `4711N00517W` (1280 px mouse), `4550N00155W` (375 px touch); Undo still goes back.
- **23 Oct 2026 — levels written as fuel writes them**: the map wrote "6000 ft" where fuel wrote "FL060". Every level
  now goes through fuel's `formatLevel` (68c435def): header, route labels, point card, dragged level, planned
  altitude. Relief and MORA are heights, not levels: always in feet (a 4,800 m summit was shown "FL158"). The copied
  studio profile (`lib/vertical_profile.js`) keeps its own labels, unchanged.
- **23 Oct 2026 — lot 6c: wind barbs at the flight level.**
  - **Interpolated by components**, not by direction and speed: between 270°/35 kt and 290°/65 kt the middle barb is
    what the wind field gives, and a turn through north does not swing the long way round.
  - **Feathers on the low-pressure side** (meteorological convention, Buys-Ballot), mirrored south of the equator.
  - **A background edge** under each barb: without it a navy barb disappeared on the airways and airspace bands.
  - **A tap on a barb shows the wind** before placing the cursor: the barbs sit on the route, so the cursor took every
    tap.
  - **Bench** (flight with winds 270/35, 290/65, 320/15, 010/4 at FL270, forecast 12:00Z): 1280 px hover and 375 px
    tap on LUGEN → "Vent 290° / 65 kt / -42 °C · FL270 · prévision 12:00Z"; barbs at the points and every 50 NM,
    pennant at 65 kt, circle at 4 kt; layer present; no JavaScript error.
- **23 Oct 2026 — lot 7a: one tooltip, icon-only modes, obstacle heights, the user's camera.**
  - **One tooltip** (user's request: "no difference between click and hover"): the light one everywhere, same order
    of what is under the pointer, same 5 s lifetime. A tap still adds the airspaces under the point when there is no
    label, because a finger cannot hover; the full card of lots 5–6 is gone (its two helpers and its "No airspace
    shown here" text removed).
  - **Icon-only modes**: the trigger is a 44 px icon button like the Layers one; the choices form one row of six 44 px
    buttons (296 px: fits a phone's map box with the Edit button). Names in the tooltips; "{a} : {b}" composed in four
    languages (no space before the colon outside French).
  - **Obstacle labels drawn by the map**, not by the studio's copy: the copy labels only obstacles of 500 ft and more,
    with the elevation first; the user asked for the height first. The symbols are still the copy's (`font: 0` turns
    its labels off).
  - **Camera bug** (user's report): the live view refitted the map whenever a route point was out of view — always the
    case when zoomed in on a segment, so fuel's requote after a gesture recentred the map. MapLibre's wheel zoom does
    not mark its `movestart` as a user event, so the module now marks its own framing (`fitMap`) instead, and treats
    every other move as the user's.
  - **Bench**: 375 px touch: tooltip on a tap, gone after 5.9 s, back on the next tap, closed by a tap on the sea;
    trigger and Layers button 44 × 44, six 44 px choices, current pressed, titles without repeated names. 1280 px:
    click on "CTA PARIS N" → tooltip, gone 5.6 s after. VFR close view of Paris: "434 AGL (771)", "328 AGL (425)".
    Camera: wheel zoom on LUGEN, drag of a point, fuel's write → view unchanged; Recentre → whole route. Three designs
    at 375 px day and night, page 375 px wide; 6a benches, live view; no JavaScript error.
- **23 Oct 2026 — lot 7b: zoom thresholds set by the user, contour lines, profiles in the data repository.**
  - **From a fixed hierarchy to thresholds** (user's decision): a first version graded the airspaces by family and
    size and gave full detail within 15 NM of the route points; the user preferred to set the zoom levels themselves. Each
    element has a range per mode, tuned on `#maps?tune=1` with the map redrawn live; the near-route detail is gone (VRP
    only very close, even in VFR, as asked). The complexity slider stays, as a shift of the view's zoom (¾ of a level
    per step): simple, and it moves the whole set.
  - **Starting values**: IFR keeps nearly everything (the corridor thins it already); VFR and Topo grade the families so
    that France on a screen shows the FIR only, a regional view the TMA, CTA, R and D, a close view the CTR and P. The
    FIR family is on by default in VFR (otherwise France from afar was empty), and left out of the vertical profile (a
    region is a landmark, not a volume to cross).
  - **Thresholds in MapLibre zoom**: the scale MapLibre and the studio share, shown with NM per cm of screen for the
    user; `profile.elements.zoom` keeps the studio's `profile_def` format, so the V2 studio can edit it later.
  - **Contour lines computed here, no library**: a marching-squares pass on the Terrarium tiles already used for the
    relief; segments cached per tile and interval. Measured: 16 ms for a Massif Central view at 1280 px. Small gaps
    can show at tile edges (one cell); acceptable at these zooms.
  - **Tuning page only by its address** (ergonomics session): it is for the administrator, not for pilots.
  - **For the V2 studio** (BUGS SOG): read and write `airline/map_profiles.json` (`profiles.auto … cam`, record); keep
    the V3 extensions when saving (`elements.zoom` object, `vfrDensity`, `hillshade`, `fixes`, `awLabels`); offer the 26
    `elements.zoom` keys as "from … to …" zoom fields in its profile editor; a partial profile is valid (merged over
    V3's built-in one).
  - **Bench**: 1280 px VFR: France (z 5.58) → 17 regions (FIR, UIR, UTA, FRA), regional view (z 6.75) → 337 (TMA,
    CTA, R, D), close view (z 9.49) → 24 and 14 VRP. Tuning page: 26 lines, current zoom 6.76 · 10 NM/cm, marks at
    37.5 %, VRP lower threshold to 0 → 233 VRP drawn at once; "Save for the airline" → file written (`by: 'maps'`);
    a map reading an airline file with `vrp: [0, 24]` applies it. 375 px: read only, page 375 px wide. Topo over the
    Massif Central: contours with 2,500 and 5,000 ft labels, obstacle heights. No JavaScript error.
- **23 Oct 2026 — lot 8: started flight.**
  - **Schemas**: fuel's `progress` (57c9ae2e0) as written: `plannedPos` with `nmFromDep` (used for the along-route
    distance), `progress.at` for the planned time; the frame's `actual` read in the form of INTEGRATION.md until the
    frame's SPEC fixes it. The flight is drawn while `started` is not null (no `endedAt`).
  - **Ahead or late from the route, not from straight lines**: both positions are projected on the route (along-track
    distance), so a detour or a cut corner gives the real difference; time at the actual ground speed.
  - **Progress alone does not rebuild anything**: positions may come every few seconds; when the points, the level
    and the start are unchanged, only the overlay and the profile marks are redrawn.
  - **"Follow" obeys the camera rule**: its moves are the module's own; the user's first move stops it.
  - **UTC times** ("14:32Z"), as the wind tooltips and the OFP.
  - **Bench** (test page, LFRS → LFML started, planned position at 120 NM, actual at 108 NM 3.2 NM right, FL260):
    1280 px: "En retard de 3 min (12 NM) · 3,2 NM à droite de la route · altitude FL260 (prévue FL270)"; Follow →
    centre moves with three updates; wheel → Follow off; position 5 min old → greyed with "Position d'il y a 5 min";
    no actual position → message and link to the settings; not started → nothing, button hidden. 375 px touch: the
    same, map and profile marks drawn. No JavaScript error.
- **23 Oct 2026 — narrow pane (fuel's pass, EC45 F-ZBPD LFRS NTS LMG LFML, dual view, 491 px pane).**
  - **One more step in the IFR starting values**: TMA / CTA, then airways and MORA, as asked; R and TSA / TRA shapes
    join the first step, because on a high-level flight they are the only airspaces left above FL195 (without them the
    first step was the route alone). Names, CTR and D come at 4.75, airways at 5, MORA at 5.5.
  - **One step less under 600 px**: the frame's width, not the screen's, so the pane of the dual view and a phone get
    the lighter map; the Complexity slider still moves the whole set.
  - **Profile labels**: the studio placer posed a label anyway when no place was free (overlaps), and searched the whole
    cut (labels far from their bands with long leader lines). The copy takes an opt-in `strictLabels` (the studio is
    unchanged): priority to the airspaces the trajectory enters, a place only against the band, TOC / TOD and the NM
    strip reserved, the rest counted in "+n". The airway points drawn by the module after the cut skip the label boxes.
  - **Adding a point is explicit**: a simple tap added a fix by mistake. "+" arms one insertion (then disarms), or a
    500 ms press; since the gesture is deliberate, a place without an anchor gives a free point. A simple tap shows the
    tooltip.
  - **Bench** (test page, LFRS → LFML FL270): 491 px viewport (452 px frame): zoom 4.49, TMA / CTA / R / TSA shapes
    only, no names, airways nor MORA; profile 35 airspaces crossed, 8 in "+8", no overlap. 1280 px: zoom 5.58, all
    families, 6 in "+6". 375 px: "+11". Edit mode: simple tap → 4 points, unchanged; "+" then tap → 5, "+" released;
    500 ms press → 6; two Undo → 4. No JavaScript error.
- **23 Oct 2026 — tuning page boxes, two resets, map size, Layers panel.**
  - **A box per line is the Layers panel's layer, not a new state**: the user asked that ticking here and in the panel
    be the same; a family of airspaces has one layer, so its lines move together (the tooltip names the panel's box).
    Airspace and airway names had no layer: two were added (`zoneLabels`, `awLabels`), in the panel too, and the
    render's `atZoom` now respects `awLabels: false`. The boxes are kept at once on the device, like the panel; the
    sliders still wait for "Keep" or "Save".
  - **"Reset the boxes" goes back to the built-in values**, as "Reset the sliders" does (not to the airline's), so
    both buttons mean "starting values of the mode"; the airline's values come back by reloading its profile.
  - **The tuning page is set up after the libraries**: its boxes read the profile's layers (`MapsRender`).
  - **Map size**: reproduced a canvas of 1141 × 518 in an 843 × 416 frame after a frozen page was resized (bench:
    `Page.setWebLifecycleState`); the observer's notifications of that time are lost. `mapSize()` (compare, then
    `resize` only when different) runs on the observer, `load`, `style.load`, the page's return and every redraw;
    forced mismatch (canvas styled 400 × 150): corrected by the next redraw and by `visibilitychange`. Dual view, pane
    closed, Topo, tuning page opened and closed, window 1000 × 700 and 1400 × 1000: canvas = frame each time.
  - **Layers panel**: the column's items shrank to fit its maximum height, so the "Reset all" button rode over the
    Complexity slider; items no longer shrink (`flex-shrink: 0`), the panel scrolls, the button has its own row (29 px
    under the slider at 1280 px).
- **23 Oct 2026 — the full list instead of "+n more" (user: "lesquels ? où s'affichent-ils ?").**
  - **A card on the tap, not a longer tooltip**: the hover keeps its two lines (it follows the pointer and must stay
    light); the tap opens a card that stays, with a block of levels like the vertical profile, which answers "at what
    height" at a glance, and the numbered list for the names and limits.
  - **A label under the finger no longer hides the stack**: its airspace is in the card. A barb or an airway keeps its
    own tooltip.
  - **Bench** (test page, LFRS → LFML): 1280 px, point with 6 airspaces (R 108 HN / RT / HS / RM, TRA 42 N / NT, FL195 to
    UNL): six columns from FL195 to the UNL band, list 1 to 6, card at 753 × 68 inside the 1241 × 468 frame; next tap
    closes it. 375 px: 2 airspaces, card 320 px inside the 351 px frame. No JavaScript error.
- **23 Oct 2026 — VFR reporting points of an aerodrome (user's request, plan validated by the ergonomics session).**
  - **Hover previews, tap pins**: hover alone does nothing on a phone and flickers on a dense map; the tap is the gesture
    that works everywhere, the hover a desktop shortcut.
  - **Pinning zooms in when the points are crowded**: from a view of France, the ten points of LFBD fit in a dozen pixels;
    the pilot's need is to see them all at once, so the pin fits them. It is the user's gesture: the camera rule makes
    it theirs (Recentre returns to the flight).
  - **The card on the opposite side, under the buttons**; under 600 px, the lower 45 % of the frame, and the fit keeps
    the points above it.
  - **Identical sequences shown once** (LFBD: 15 occurrences, 10 distinct; the source repeats a table in two
    languages); the "part of a route" note once for the list.
  - **Never presented as published**: teal dashes, no arrow, "to be checked" on the map and in the card, as the
    compilation's display rules ask.
  - **Edit mode writes through `current_flight.merge`** (fuel's rule): only `route` and `level`.
  - **Bench** (test page, LFRS → LFML, the user's compilation imported into the bench data): 1280 px, hover LFBD →
    "10 points de report, 10 séquences : toucher pour les voir"; tap → zoom on Bordeaux, ten ringed points and the
    dashed sequences, card on the right under "Modifier" (60 px), sequences then three pages of instructions; Escape →
    released. 375 px: card in the lower part (top 239 px of a 422 px frame), points above. VFR mode: the VRP names of
    the base next to the codes. Edit mode unchanged (simple tap, "+", long press, undo). No JavaScript error.
- **23 Oct 2026 — VFR points, format 2 (the user's tool moved on).**
  - **The analysis decides what is drawn**: an interpreted geometry is drawn as such (LFCH: ARR-NE-N along the A660 and
    the lake, nine manual vertices); a direction only when the analysis gives it; otherwise straight dashes between
    reporting points, as before.
  - **No more line to the aerodrome's centre** (it was drawn in the first version when the aerodrome had a position):
    format 2 says an integration not digitised must not be replaced by a straight line.
  - **The warning changes**: "this is not the published route, the VAC chart prevails" (a one-way arrow can now be
    shown, read by an analysis).
  - **Bench** (the user's 2.0 compilation imported into the bench data): LFBD → "Analyse manuelle de la VAC
    (partielle)", its three notes, "RWY23-05-NA-NW : AD – NA – NW (pages 1, 5, 6) · pistes 23, 05 · 1500 ft AMSL par
    défaut · visibilité 1500 m au moins"; LFCH (view on Arcachon) → the route along the motorway with its vertices, card
    on the left under the buttons. No JavaScript error.
- **23 Oct 2026 — restricted points and manual vertices in the aerodrome's card.** A reporting point used only on ATC
  instruction or in radio failure is not an ordinary entry: dashed ring on the map, its restriction in the card (the
  VAC's own words, untranslated data). The manual vertices are counted with their accuracy ("not guaranteed" while
  `accuracyM` is null). Bench: LFMA → "AR : radio communication failure procedure | AS : ATC instruction only | AW :
  ATC instruction only"; LFCH → "9 sommets de tracé placés à la main sur la carte VAC, précision non garantie.".
- **23 Oct 2026 — the aerodrome's card no longer depends on the VAC import; colours aeroplane / helicopter.**
  - **The published base first**: LFMN said "no reporting point" while the base has its MN-*; the card and the hover
    now list the base's VRPs of the aerodrome (its prefix, within 30 NM: MN-SE "Pointe Matautu" belongs to another
    "MN" aerodrome far away; else within 15 NM), and the VAC compilation adds to them. Without it: "VAC sequences: not
    imported".
  - **Helicopter VRPs are marked in the base**: "-H-" in the id (MN-H-HE, MD-H-HV, LP-H-HS…), confirmed in the
    published base; shown green, the others in the text colour; the code as the VAC writes it ("HE").
  - **The import matches "-H-" too**: unmatched reporting points from 43 to 16 on the user's compilation.
  - **Bench** (1280 px, view on Nice): without the VAC files of LFMN and LFMD → 20 and 18 points from the base, "VAC
    sequences: not imported"; with them → 21 points (EA from the VAC added) and 5 sequences for LFMN, 18 points and 1
    sequence for LFMD; black and green rings and codes on the map and in the card. No JavaScript error.
- **23 Oct 2026 — "conflit entre points de report VFR et les nouveaux" (user).** After an import, a reporting point
  could show twice: the VRP layer's symbol and label under the highlight's ring, and a VAC point whose `vrp` was empty
  (imported before "-H-" matching) drawn at its slightly different VAC position. Now the layer skips the shown
  aerodromes' VRPs, and a VAC point within 0.6 NM of a base VRP is that VRP. Bench: LFMN → 20 VRPs left out of the layer,
  21 points in the card (EA from the VAC only); LFMD with every `vrp` emptied → 18 points, none doubled.
- **23 Oct 2026 — beacons in the same place (user: "ILS toujours en bas ; VOR et ILS au même endroit, on garde le
  VOR").** The ranks were already right (TACAN, VOR, DME, NDB, ILS) but the ILS was drawn after the VOR (on top), its
  feather was not counted in its place, and close up every beacon was drawn even one pixel apart. Now: places by rank
  with the feather counted, drawing from the lowest rank (ILS underneath), a beacon without place attached to the kept
  one and named in its tooltip, and close up only overlapping symbols are merged. A DME paired with an ILS stays
  after its ILS (same installation); a stand-alone DME stays above the ILS. Divergence of the studio copy
  (`lib/aero_symbols.js`), marked in the code. Bench (VFR mode): Brest at 560 px/deg and 25,000 px/deg → VOR BZH kept,
  "aussi ici : ILS 25L BG 109.9", DME BG apart; Calvi → ILS 18 CLI with "aussi ici : DME CLI". No JavaScript error.
- **23 Oct 2026 — country outlines at first use; started flight: previous position, taxi.**
  - **Outlines (`lib/outlines.js`, 350 KB) in `meta.lazy`**: they only draw the plain background, which shows when the
    tiles cannot come (offline, host refused, no WebGL). Loaded once the map knows it has no tiles (`S.plain`; not
    during the tiles' loading, which drew the plain background for a moment), the sea alone until they arrive. Kept
    ahead (fetched once, so the service worker keeps them) only when MapLibre is not in the cache: a device that has
    never shown tiles still has its land offline.
  - **Measure** (audit kit of the frame session, `audit_sizes.py`, files kept at installation): 2,420 KB raw / 824 KB
    gzip → 2,072 KB / 706 KB; the maps module 771 KB → 422 KB at installation, its deferred files 985 → 1,335 KB.
    Bench: with tiles, `outlines.js` fetched ahead (test page without MapLibre in cache) and never run; without tiles
    (tile hosts blocked), loaded and drawn.
  - **A position from before the start is the previous flight's**: `progress.actual` older than `started.at` is
    ignored, trail included (the frame also sets it back to null when a flight stops). Bench: actual 30 min before the
    start → "GPS or network not enabled: no actual position".
  - **Taxi**: while fuel's phase is `taxi`, the planned aircraft stays at the departure aerodrome, on the ground; the
    climb starts at the planned take-off (phase `climb`). Bench: phase `taxi` with `nmFromDep` 4 → planned at the
    aerodrome, on time; phase `climb` → "1 min late (4.0 NM)".
- **23 Oct 2026 — cards that stay; a tap on a reporting point (user's requests).**
  - **The aerodrome's card and the levels card stay open** (✕ of 44 px, Escape), each in its own element, so that a
    tap elsewhere, a move of the map or another tooltip no longer close them; another aerodrome (or another tap on
    airspaces) replaces the content. On a phone and in the dual view the aerodrome's card keeps the lower part of the
    frame; the rest of the map pans as usual.
  - **The levels card from one airspace**: the tap behaves the same everywhere ("1 airspace at this point", one
    column, the same SIA list); the light tooltip stays for the hover and the targets that come first.
  - **A reporting point is a target**: before, a tap on it gave the levels card of the airspaces around it ("8
    airspaces at this point"). Now it pins its aerodrome, the point first; targets of 22 px for points and aerodromes
    (was 12 px for aerodromes), the nearer one wins.
  - **Bench** (test page): 1280 and 375 px — LFBD tapped → its card; tap elsewhere and a wheel move → still open;
    LFCS tapped → replaced; ✕ and Escape → closed. VFR mode at 1280 px (VRP layer drawn from zoom 9.25): BD-EA of the
    layer tapped → LFBD's card, "EA Carrefour D1215/D1 Le Taillan" first, in bold. One airspace tapped → "1 espace sur
    ce point", kept after a wheel move, closed by ✕. No JavaScript error.
- **23 Oct 2026 — Bordeaux: towns named twice, ETA over "LFBD" (ergonomics session's report).**
  - **Place names of the background**: OpenFreeMap's own labels were drawn under our towns ("Mérignac Mérignac"). The
    style's `place` / `place_labels` symbol layers are hidden while our towns are drawn, and shown otherwise — rather
    than always hidden as first asked: with the Towns layer off, in Topo or below the `cities*` thresholds, the
    background's names are the only ones and stay. Done again at every `setStyle`.
  - **ETA as a route label**: it was drawn after everything at a fixed offset (8, 16 px), over the aerodrome's name.
    It now goes through the placer with the route labels, before the aerodromes, under the point's name first (three
    other places tried), so the aerodrome labels give way to it, never the reverse.
  - **Bench** (test page, 1280 px, view of Bordeaux, flight LFRS → LUGEN → LFBD started): "ETA 17:33Z (19:33)" under
    "LFBD", no overlap among the route labels; the 9 `place` layers of positron visible with Towns off, `none` with
    Towns on. No JavaScript error.
- **24 Oct 2026 — the airspaces card on a phone (user's bug report; done by the cloud session as temporary stand-in,
  decisions to be challenged by the ergonomics session, see `docs/technique/V3_JOURNAL_SESSION_CLOUD.md`).**
  - **Bug**: the card "n airspaces at this point" filled about 90 % of the map on an iPhone (a tooltip element 92 % wide
    whose SVG level block scaled with that width), sat under the mode grid and the edit bar (`z-index` 4 against 6), so
    its ✕ was covered, and nothing but ✕ or Escape closed it, which a phone cannot do.
  - **Own layer**: `.mp-lvcard{z-index:7}`, above the buttons and panels, like a dialog. The aerodrome's card
    (`z-index` 5) is not changed: its ✕ sits at the left or right side, clear of the edit bar.
  - **Placement**: `showLv()` replaces `showTip` for this card. Narrow frame (under 600 px, the aerodrome card's rule):
    the lower part of the frame over its full width (`.mp-lvnarrow`: 8 px margins, 45 % of the height at most), the
    level block drawn at 150 × 120 and kept at the left of the list (44 % of the width, sticky), the list scrolling
    (`overscroll-behavior: contain`), ✕ fixed in the head. Otherwise at the tap point, 320 px and 60 % of the height
    at most, kept inside the frame. Drawn again on a resize while open (rotation, pane width).
  - **Closing**: a tap on an empty spot of the map closes it (`closeLv()` from the MapLibre and canvas click handlers),
    ✕ and Escape still do, another airspace tap replaces it; a drag or the wheel never close it (`hideTips` does not
    touch it). **This reverts, for this card only, the "cards that stay" rule of 23 Oct**: the aerodrome's card keeps
    staying, since it is pinned on purpose and has a pin gesture to design (debt "tap on an empty spot").
  - **Bench** (test page, Chromium touch 390 × 844 and mouse 1280 × 800, five airspaces under the point): card 44.8 %
    of the frame height at 390 px, inside, `z-index` 7, ✕ 44 px and on top (`elementFromPoint`); open after a wheel
    move and a drag; closed by Escape, by a tap on an empty spot and by ✕; replaced by a tap on two other airspaces;
    no horizontal scroll, no JavaScript error. Captures: `lvcard_before_390.png`, `lvcard_after_390.png`,
    `lvcard_after_1280.png` (cloud session scratchpad; the agent that wrote the code was lost with its session, the
    cloud session finished the documents and ran the bench).

- **24 Oct 2026 — the data block, short codes of the reporting points, thresholds corrected by the frame's size (user's
  three decisions of 24 Oct, to be reviewed by the ergonomics session).**
  - **1. The view is fixed: (1) the map, (2) the data block.** User's decision: the airspaces list ("n airspaces at this
    point") and the aerodrome's VFR reporting points (points, VAC sequences, instructions) are no longer cards over the
    map; they open in the data block under the map, **replacing the vertical profile while open**, and closing them
    brings the profile back. Reason given: one does not need the profile while looking at the airspaces or at the
    reporting points. This ends the debt entries of 23 Oct ("VFR information written on the map itself", the airspaces
    card on a phone), and replaces the 24 Oct card placement (`.mp-lvcard`, `.mp-lvnarrow`, `.mp-adcard`: code and CSS
    removed, not hidden; `levelsHtml` and the aerodrome's HTML builder (`showAdCard`) stay as content builders).
    - **Rules kept as decided**: the map keeps its size and position (nothing overlays it but the light hover tooltip and
      the Edit mode's route-point card); closing = ✕, Escape, and for the airspaces content a tap on an empty spot of
      the map (24 Oct); the aerodrome's content stays until ✕ / Escape / another aerodrome (pinned, 23 Oct); the points
      and sequences stay highlighted on the map while the aerodrome's content is open; the existing fit of the
      reporting points on a tap is kept; on opening, `scrollIntoView({ block: 'nearest' })` of the block (the map stays
      on top, the camera is not touched).
    - **One height rule**: `--mp-prof-h = clamp(200px, 30vh, 340px)`, the profile box's rule, now a variable. The content
      area is that height plus the strip's 20 px, so the block keeps one height when a content opens (a long content
      scrolls inside, `overscroll-behavior: contain`). Measured: 260 px of content under a 30 px header at 1280 × 800
      (the profile block is 30 + 240 + 20), 273 px at 390 × 844 (30 vh = 253 + 20). No frame change was needed: the
      rule is module-scoped (`[data-module="maps"]`), the dual-view pane gets it at its own width (513 px).
    - **Header line** (30 px): "Vertical profile" / "n airspaces at this point" / "LFBD: VFR reporting points", the ✕ at
      the right, 44 × 44 drawn over the line with negative vertical margins (the line stays 30 px). *Judgement call*: the
      header also shows for the profile (the user listed "profile" among the three things it says) at a cost of 30 px;
      the ✕ only shows for a content. *Judgement call*: the aerodrome's name is not in the title (the phone truncated
      "LFBD BORDEAUX MERIGNAC : points de rep…"); title = ICAO only, the full name in the tooltip of the line and in the
      region's `aria-label`.
    - **One content at a time; the newer replaces.** *Judgement call*: opening the airspaces list while an aerodrome is
      pinned **releases the aerodrome** (highlight off), so that no highlight stays without its list. Tapping an
      aerodrome while the airspaces are open replaces them (the airspaces list is not restored).
    - **Chart of the levels adapted to the block** (the 24 Oct narrow layout was for a 45 % card): drawn at scale 1 for the
      measured content area (`levelsHtml(list, w, h)`): 44 % of the width under 600 px, otherwise the width the columns
      ask for (400 px at most), at most as high as the area, sticky while the list scrolls; the lists (airspaces,
      reporting points) flow in columns of 19 em, so that 1,250 px are used instead of one long column.
    - **The fit of the reporting points** has the whole map now (no room reserved for a card: padding 56 / 40 / 64 / 40
      under the buttons), and the content opens at once instead of after the 500 ms fit (it is only redrawn if its data
      arrive later; the scroll position is kept in that case).
    - **`.mp-box { isolation: isolate }`**: revealing the block scrolls the page, which slides the map under the frame's
      sticky header; the map's buttons (`z-index` 6) drew over the header (z-index 5). Contained now.
    - Not touched: `DETTE_TECHNIQUE.md` rows of 23 Oct (airspaces card, VFR information on the map) are resolved by this lot;
      the ergonomics session keeps that file.
  - **2. A VFR reporting point shows only its short code on the map** ("NA", "E", "SE"), never the long name
    (legibility is a permanent objective, user). `MapsRender.vrpCode(id)` (prefix of the aerodrome and "H-" removed:
    "BD-EA" → "EA", "MN-H-HE" → "HE") for the VRP layer, whose label was the whole identifier; `drawVfr` (highlighted
    points) draws `p.code` only (it appended the base's name, 28 characters at most). The long name stays in the tooltip
    (`tipAt`), in the data block's list and in the hover preview. Mission maps' VRP labels follow (same function).
  - **3. Display thresholds depend on the frame size.** User's decision: the effective zoom compared with the
    thresholds is corrected by the mean of the frame's height and width. `MapsRender.effectiveZoom(zoom, w, h, k)` =
    `zoom + k · log2(((w + h) / 2) / 900)`, applied **after** the Complexity slider's shift (¾ level per step).
    - **Reference 900 px, k = 1.** 900 px is a laptop pane (the 1280 × 800 bench frame, 1254 × 414, has a mean of 834:
      −0.11, so the starting values tuned on a screen are practically unchanged); k = 1 because a frame twice as large
      shows twice as many pixels per side, which is exactly one zoom level: the elements are as dense on the screen as
      at the reference size, no other value was justified.
    - **Replaces the fixed "one step less under 600 px"** (`detailShift(W)`): keeping both would count the small frame
      twice. The pane of the dual view and the phone now follow the formula (−0.96 for 513 × 416, −1.17 for 364 × 437).
    - **One function everywhere a threshold is compared**: `render.draw` (`atZoom`, `byZoom`, labels, the VRP layer),
      the density tier (`tierOf(pxOfZoom(effective))`), `draw()` of the module (contour lines, towns' place names,
      `zoomOn('wind')`), the tuning page. Mission maps are not concerned (they show what their profile asks). *Not
      changed*: what needs real pixels (obstacle heights beside the symbol at 300 px/deg, the ETA labels, the
      "everything in the view is read" switch, the overview corridor rule), which are geometry rather than tuning-page
      thresholds; say if they should follow too.
    - **Tuning page**, line "current zoom": "Current zoom: 6.01 · effective 4.85 (frame of 403 px on average) · 18 NM per
      cm of screen"; the mark on each slider is the **effective** zoom (what the thresholds compare), the NM per cm come
      from the real zoom. `render.draw()` now returns `zoom: { shifted, effective, tier, kept }`.
    - **The starting values were not retuned**: on a phone France (map zoom 4.3) is at an effective ≈ 3.1 (was 3.55), so
      CTR / D / names (4.75) need a map zoom of about 5.9 there (5.5 before). The tuning page is the place to adjust.
  - **Bench** (Playwright, Chromium, MapLibre with a stub style because tiles are blocked; the maps test page and the
    Pilot application, 390 × 844 touch and 1280 × 800 mouse; synthetic aerodromes, VRP (BD-N … BD-H-HE), navaids,
    obstacles and a VAC compilation for LFBD; captures in the cloud session's scratchpad `maps2/`):
    - map box and MapLibre canvas identical (size and page position) before and after a tap on airspaces and on LFBD:
      1256 × 416 (canvas 1254 × 414) at 1280, 366 × 439 (364 × 437) at 390, 513 × 416 in the dual-view pane;
    - airspaces: block title "4 espaces sur ce point", chart + list; closed by ✕ (44 × 44), by Escape and by a tap on an
      empty spot (also with the camera moved in between: it stays open after a camera move); the profile is back, drawn
      (canvas 1256 × 240); LFBD: "LFBD : points de report VFR", 11 points (list in four columns at 1280), VAC sequences
      and instructions scrolling (content 474 px in 258 px at 1280, 676 in 271 at 390), still open after an empty tap,
      closed by ✕ and Escape; the page scrolled by 58 px (1280) and 69 px (390) to bring the block in view, always
      entirely on screen; no horizontal scroll, no `pageerror`;
    - labels on the map after the pin: "NA", "E", "EA", "HE"… and none of the long names (checked on the canvas text
      calls); VFR mode, Bordeaux at map zoom 9.5: the 11 VRP of the layer drawn as codes;
    - effective zoom, same camera: 1280 → 5.89 for map zoom 6 (−0.11), 390 → 4.84 (−1.16); aerodromes and navaids
      thinned (map zoom 6: 40 navaids and tier "mid" at 1280, none and tier "far" at 390; map zoom 7 at 390 equals map
      zoom 6 at 1280); VFR, Bordeaux: at map zoom 9.5, 11 VRP drawn at 1280 (effective 9.39) and none at 390 (8.34), they
      appear at map zoom 10.5 (9.34), the threshold being 9.25; tuning page: "Zoom courant : 6.00 · effectif 5.44 (cadre de
      608 px en moyenne)" at 1280 (panel beside the map), "6.01 · effectif 4.85 (cadre de 403 px)" at 390.
    - The test page needs the launcher (`FD.launcher.detect()`), so the bench ran `tools/launch.py --data <dir>` on the
      worktree instead of `http.server`.
- **24 Oct 2026 (afternoon) — the Map screen is fixed: `meta.fixed`, one-line toolbar, the data block as a three-position
  sheet (user: "le module carte n'est toujours pas fixe (scroll bar et artefacts en header)"; lot cut by the ergonomics
  session on the frame's new `meta.fixed` contract, `frame/INTEGRATION.md` § 9.2; native iOS / Android shells will wrap
  this screen).** To be reviewed by the ergonomics session.
  - **Adopted `fixed: true`.** The root is a flex column at the frame's view height (`height: 100%; overflow: hidden;
    isolation: isolate`). Top to bottom: toolbar, information line, [progress line and gesture-asking status messages],
    map (`flex: 1 1 0; min-height: 0`, full width, only a hairline above and below), sheet. Measured at 390 × 844
    (header 57, tab bar 57, view 730): toolbar 48 (44 px controls, 2 px above and below), information line 20, map 385,
    sheet 277 (38 %); at 1280 × 800 (view 743): map 415, sheet 260 (35 %).
  - **Toolbar** (judgement calls in italics). The flight selector (takes what is left, 380 px at most on a screen), then
    three 44 px icon buttons: Edit the route (pencil), Recentre (target), the map mode (the current mode's icon).
    *The mode button left the map box as the lot asked*: its row of six opens as a popover under the toolbar, over the
    top of the map (`z-index` 8, inside the root), closed by a tap on the map, the toolbar or the sheet, by Escape or by
    a choice; the Layers button took its place at the top left of the map. *Hidden with the map* when there is no flight
    (Recentre and the mode button would act on nothing). *The pencil is also the Edit mode's icon family* (the map's own
    "Edit" toggle stays a text button at the top right of the map): two "edits" with different meaning, as before (the
    tooltip says "Edit the route" for the pencil, which opens Fuel). *Title "Carte" removed everywhere*: the tab bar names
    the screen on a phone and the rail marks it on a screen, so the verb is already shown by the frame in both; an
    invisible `h1` stays for the screen reader.
  - **Information line** under the toolbar, not in the sheet's header: it describes the flight, not the block's content
    (which the header already names), and the header must stay short for the ✕. One line of `--sog-size-xs`, ellipsed,
    full text in `title`.
  - **The sheet.** Three positions, tokens of the root (`--mp-head: 44`, `--mp-p1: .38` / `.35` above 760 px, `--mp-m1: 170`,
    `--mp-p2: .7`, `--mp-m2: 260`; the script reads them, `sheetHeights()`): collapsed = the header line (44 px + the
    hairline: 45), default, expanded. Measured, 390 × 844: sheet 45 / 277 / 511, map box 617 / 385 / 151 (MapLibre canvas
    390 × 615 / 383 / 149, overlay canvas the same at ×2); 1280 × 800: 45 / 260 / 520, map 630 / 415 / 155 (canvas
    1070 × 628 / 413 / 153); dual-view pane (513 × 670): sheet 45 / 234 / 469, canvas 513 × 366 at the default and 131
    expanded. The profile (`flex: 1 1 0`, 380 px at most) is 156 px tall at the default (with the two offline notes) and 380
    expanded; its strip is 34 px (two lines, scrolls: the Edit mode's hint is 300 characters).
    - **The handle** is the header line itself (44 px: a 36 × 4 bar, the title, the ✕ of a content at the right, 44 × 44).
      Pointer events on it only, `touch-action: none` there; the pointer is **captured at `pointerdown`** (a fast mouse
      drag leaves a 44 px line in one event: the first version captured at the 6 px threshold and lost the drag). It follows
      the pointer live, then goes to the nearest position, or the next one on a flick above 0.8 px/ms (0.5 made every
      synthetic mouse drag a flick). *A tap collapses the sheet, or brings a collapsed or expanded one back to the default*
      (not "next position": collapsing is what one wants most, to give the map the whole view; expanding is a drag, or End).
      Keyboard: the handle is a button, Up / Down / Home / End. 200 ms slide, none under reduced motion.
    - *A content opened while collapsed opens the sheet to the default, without sliding* (the chart is measured at once,
      otherwise `levelsHtml` is drawn for a zero-high area and again at every frame of the slide). *The Layers panel opened
      with the sheet expanded drops it to the default* (151 px of map would leave a panel of three lines).
    - *The position is kept while the page lives* (a module-level variable), not on the device: the sheet is a viewing
      convenience, `cache/maps/ui.json` stays for the mode and the layers.
    - `scrollIntoView` (the previous lot's reveal of the block) is **removed**: the block is always on screen, and the call
      was the one thing that could scroll an `overflow: hidden` page by script.
    - The offline notes ("Base map unavailable", "Terrain unavailable") moved from under the toolbar to the sheet, under the
      profile: they are the normal offline state and cost the map a line for ever; the messages that ask for a gesture or
      say something is missing (no flight, no base, offline zone, mission notes) stay under the toolbar.
    - The sheet is not there (`hidden`) when there is neither profile nor content; the map then takes the height.
  - **The map follows the sheet.** The existing `ResizeObserver` on the map box resizes the MapLibre canvas and the overlay at
    each step; `settle()` (120 ms after the last size change: end of the slide, rotation, pane resized) calls `mapSize()` and
    frames the route again if the user has not moved the map. **Found on the way**: MapLibre's `resize()` fires `movestart`,
    which the module took for a gesture of the user (`userMoved = true` after the first layout, so a "live" route leaving
    the view was never reframed); `mapSize()` now marks its own resize (`selfMove`).
  - **No page scroll.** `scrollHeight === innerHeight` on every design; the wheel and a touch drag on the map, the profile
    and the sheet leave `scrollY`, the body, the root and the view at 0; the root's `scrollHeight` equals its `clientHeight`
    (nothing overflows, also with the Layers panel open: it scrolls inside the box, 887 px of content in 547). The hover
    tooltip, the profile tooltip and the route-point card are children of the map box or the profile box (`overflow:
    hidden`): they cannot leave them.
  - **Header and tab bar artefacts.** With `fixed` the header is not sticky over a scrolling page, so the previous lot's
    cause (the page scrolled to reveal the block, the box's buttons `z-index` 6 slid under the sticky header and drew over
    it) is gone; checked by `elementFromPoint` on 19 × 3 points of the header and of the bar, on the seven designs: always
    the header or the bar. **`isolation: isolate` kept, moved from the map box to the root**: useless for the fixed screen
    itself, but the dual-view pane is not fixed (the page scrolls under the sticky header there) and the toolbar's popover
    (z 8) is outside the box.
  - **Dual view.** `#fuel?with=maps` (pane, 1280 × 800): the pane is `sticky` with `max-height: 100vh − 86 px` and a 44 px
    close bar; the frame gives a pane's module no height, so the root has `100dvh − 86 px − 44 px` (`min-height: 420px`):
    root 513 × 670, no scroll in the pane, same toolbar and sheet; tap on airspaces, ✕, Escape, drag of the sheet checked
    there. `#maps?with=fuel` (maps on the left of a pane): the frame leaves `html.f-fixed` on but its full-height rules only
    cover an unsplit view, so the root has `100dvh − 57 px − 32 px` there; page scroll 0, root 513 × 719. **Frame: a
    variable or a rule for these two heights would avoid copying its numbers** (`.f-pane` and `.f-view.f-split` in `frame.css`).
  - **Tuning page** (`#maps?tune=1`). `fixed` is the module's, not the address's, so the page stays a fixed view whose root
    scrolls by itself (`overflow: auto`): map box 52 vh again, blocks at their natural height, the thresholds panel beside
    them from 1000 px (sticky in the root). `display: grid !important` there: the frame's rule `html.f-fixed .f-view >
    .f-module { display: flex }` has five classes of weight. Checked at 390 and 1280: the page does not scroll, the root does.
  - **Phone, five designs and more**: standard, cabinet, field, metro, swiss, cupertino and material all checked at 390 × 844
    (no page scroll, nothing over the header or the bar, 44 px targets; the view is 722 to 730 px: the bar of material is 65 px,
    metro's 59). Landscape 844 × 390 (a "screen" for the frame: rail and header leave a view of 333 px): the default sheet
    keeps its 170 px floor, so the map is 95 px at the default and 220 collapsed — *limitation, not solved*: a side-by-side
    layout in landscape would be the real answer (an ergonomics decision).
  - **Not touched**: `frame/*` (everything above worked around in the module's CSS), the other modules. The frame's header
    grows from 57 to 73 px after a visit to another screen with a back button and stays so on coming back to `#maps`
    (the view shrinks to 714 px; the sheet's percentages follow): to tell the frame session.
  - **Atmosphere's cross-section: awaiting atmosphere's renderer** (placeholder, nothing implemented). The sheet's entry point
    is `openData(kind, key, title, build, label)`; `build(w, h, el)` may now return an HTML string or draw into `el` and return
    nothing (the second form is new in this lot). The call maps will make once atmosphere exports a pure
    `drawSection(el, { width, height, route, levelFt, profile, … })` is written in `INTEGRATION.md` § 6; no button, text or
    import was added.
  - **Bench**: Playwright + Chromium, the Pilot application served by the launcher (`--data` the lot-2 synthetic SIA base, tiles
    stubbed), 390 × 844 touch (CDP touch events), 1280 × 800 mouse, the pane, the test page; screenshots in the cloud
    session's scratchpad `maps3/` (`fixed_390_{collapsed,default,expanded}.png`, `fixed_1280.png`, `pane_1280.png`,
    `fixed_<design>_390.png`, tuning and state pages). No `pageerror`.
- **24 Oct 2026 (evening) — shared map base (`lib/map_base.js`), the sheet isolated for the frame, the weather cross-section in the
  sheet (relay's lot, `V3_SPECIFICATION.md` § 7.1 "Shared code between maps and atmosphere"; the ergonomics role is held by the
  relay).** To be reviewed by the ergonomics session.
  - **Map base extracted** to `modules/maps/lib/map_base.js` (API: INTEGRATION § 7). Compared with atmosphere's copy, the
    shared surface is: `loadMapLibre`, the day / night styles (and the studio's `STYLES` table), `startTiles` (creation, wait,
    giving up, removal of the half-built map), `mapSize` with its own-resize marker, and the plain background (`loadRender`,
    `loadOutlines`, `plainView`, `drawPlain`). *Not shared*: everything that happens once the map is loaded (events,
    overlay, relief, place names, credits), the choice of the fallback, the draw loop, `outlinesAhead` (maps' service-worker
    warm-up). `module.js` imports it; the two singletons of the old code (`mlP`, `outlinesP`) live in the base, so a page
    that mounts both modules loads MapLibre once.
    - *The own-resize marker*: `selfMove` (a flag of `S`) no longer wraps `resize()`; the base keeps a `WeakSet` of the maps
      inside their own `resize()` and exposes `isOwnResize(map)`; maps' `movestart` handler tests it as well as its own
      `S.selfMove` (set for `fitBounds` and `easeTo`).
    - *Judgement calls*: the base's `startTiles` returns the map (or `null`) and takes the handlers as callbacks
      (`onCreate`, `onStyleLoad`, `onLoad`) rather than returning a handle with events, so that the order of the old code is
      kept (events wired before the promise is kept). An `error` before `load` always gives up, as in maps (atmosphere's copy
      gave up only if `!map.loaded()`); Mercator is forced at each `style.load` for both modules (a no-op for the styles in use).
      `drawPlain` passes `window.MAPS_OUTLINES` as is (atmosphere's `|| []` is not needed: `drawBackground` accepts an undefined list).
    - *Checked*: `#maps` of the Pilot application at 390 × 844 and 1280 × 800, with the stubbed tiles and with the plain
      background (offline), before (git archive of dfc76182d on its own launcher) and after the extraction alone: identical
      screenshots (no difference at all, the noise between two runs of the same build being nil too); after the whole lot the
      only difference is the new toggle (a 280 × 34 px box in the sheet's header).
  - **The sheet isolated**, not extracted (it becomes `frame/lib/sheet.js` in the frame lot): `setSheet`, `sheetGestures`,
    `settle` and `sheetHeights` are now one block, `createSheet({ root, panel, head, grip, pos, ignore, label, locked,
    onChange, onSettle })`, with no reference to `S`; what was module code in `settle()` (`mapSize`, re-framing) is the
    `onSettle` callback, the texts are the `label` callback, the tuning page's lock the `locked` callback, the position kept
    for the page's life the `onChange` callback. Same behaviour (drag, flick, tap, keyboard, 200 ms slide, the three positions
    measured again at 390 and 1280). What the frame takes: INTEGRATION § 6.
  - **Weather cross-section in the sheet** (kind `weather`, INTEGRATION § 8, SPEC § 4). *Toggle*: a small segmented control
    "Profil · Météo" in the header of the sheet (44 px buttons, `aria-pressed`, four languages), **not** a fourth toolbar
    button (five items at most). It is shown while the profile or the cross-section is shown, hidden for a mission map and
    for an airspaces list or an aerodrome's content (those keep their ✕). The choice is remembered for the page's life
    (module variable), restored after an airspaces list / an aerodrome closes, and not replayed on a sheet that comes back
    collapsed (the choice is then forgotten: a collapsed sheet must not open by itself). The toggle opens a collapsed sheet to
    the default position. Escape on the cross-section goes back to the profile. The toggle is out of the drag zone of the
    header (`ignore`), otherwise pointer capture swallowed its click.
    - *Judgement calls, in the order the brief gave them*: (1) **dynamic import** of `section.js`, `atmo.js`,
      `weather_store.js` at the first "Météo" instead of a static `import` at the top (the brief's snippet): 600 lines and the
      whole weather store for a phone that never opens the toggle; the four files are `meta.lazy`. (2) **`cache/weather/` in both
      `reads` and `writes`** as atmosphere's doc asks, although maps never writes (the store prunes past days when read). (3)
      The store is built with a **network that always answers "offline"** instead of `ctx.net`: `cacheOnly: true` stops the
      API calls but `weatherStore.forecast` still fetches the run's `meta.json` (a static file); "maps never asks
      Open-Meteo" is taken literally, the run atmosphere kept is used. If atmosphere never kept a run, a file older than 30
      minutes is not found (the store's blind rule) and the sheet says "No forecast loaded". (4) The **model computed once
      and passed** (`o.model`) to `drawSection`: not documented in atmosphere's § 5 (to add), needed because the sheet redraws
      at every step of a drag and at every cursor move. (5) **A tap on the cross-section sets the shared cursor** (not asked:
      the brief says the cursor of the profile is passed to the renderer). Without it the cursor could only be moved from the
      map while the cross-section is shown, the profile being hidden. (6) The route is built from the flight's `route.points`
      as atmosphere's `fromRecord` does (`alt_ft`), not from maps' own points (`lvl`). (7) Fuel's `profile` only when it was
      written by fuel (maps' own rule for its profile); atmosphere takes it whatever `by`. (8) The weather is looked for with the
      flight record's level, departure time (`weather.when`), cruise speed (route text), never with what was typed in
      atmosphere's own form: a level changed there reads other variables and may not be found. (9) The "Pas de prévision
      chargée : ouvrir Météo dans Préparer" line is one 44 px link to `#atmosphere`; the frame's sub-tab is still called
      "Atmosphère" (`frame/app.js`), "Météo" being the brief's word.
    - *Kept from the lot*: the levels content (airspaces) and the aerodrome content are unchanged; no frame file, no other module
      touched; `modules/atmosphere` untouched (its session switches to the import and documents `model`).
  - **Frame variables (item 4, relay's note of the evening)**: the frame lot (commit 9c5a1e2d6, not in this base) now provides
    `--f-head-h`, `--f-vh`, `--f-view-h` (equal to `--f-split-h` on `.f-view.f-split` and `--f-pane-h` on `.f-pane`) and applies
    them to its split and pane modules. **Not depended on in this lot**: the two copied heights (`.f-pane>[data-module="maps"]`,
    `.f-view.f-split>[data-module="maps"]`) and the `!important` of the tuning page stay, with a TODO comment in the style
    sheet. **The next maps lot drops them for `var(--f-view-h)`.**
  - **Bench**: Playwright + Chromium, the Pilot application served by the launcher on the synthetic SIA base of the earlier
    lot, tiles stubbed; the forecast seeded through `FrameData` with atmosphere's own store and a fake Open-Meteo answered by
    its demonstration (`demo.js`, as `modules/atmosphere/test/weather_store.html` does): 9 places, 1 request. Measured at 390 × 844
    (touch) and 1280 × 800: no `pageerror`, no page scroll (`scrollHeight` = `innerHeight`), no target under 44 px; without a
    forecast the one-line message (link 356 × 44) ; with it the SVG 356 × 168 at the default position, 356 × 401 expanded (the five
    strips appear from 260 px), 1036 × 168 / 428 at 1280; collapsed: header only; the cursor: a tap on the route at 129 NM reads
    129 on the profile's strip and 128.8 on the cross-section, at 75 NM 75.3, a tap on the cross-section at 245 NM puts the
    profile's strip at 245 NM (1280: 129 / 128.9, 75 / 75.3, 254.6 / 255); seven designs (standard, cabinet, field, metro, swiss,
    cupertino, material) and the night tone: toggle legible, pressed state visible; the dual-view pane and the test page mount
    without error; a mission map has no toggle. Screenshots in the cloud session's scratchpad `maps4/`.
- **24 Oct 2026 — the sheet becomes the frame's; maps takes the frame's heights** (by the frame agent, relay's lot, branch
  `v3-cadre-feuille` from `v3` b03bd1883; the one exception to "the frame agent touches no module", granted by the relay
  because the primitive and its first user must land together; frame/DECISIONS.md has the primitive's own entry).
  - **Dropped from `module.js`**: the local `createSheet` (about 100 lines); the sheet CSS (`.mp-data` heights and transition,
    `data-sheet` rules, `.mp-dhead`, `.mp-grip`, `.mp-pill`, `.mp-nt`, `.mp-dtitle`, `.mp-dclose`, and the scrolling part of
    `.mp-dbody`); the root's tokens `--mp-head`, `--mp-p1`, `--mp-m1`, `--mp-p2`, `--mp-m2` and the 761 px media rule; the
    `<span class="mp-pill">`; `gestures()` and the explicit first `set()`; the two pane / split height rules and the root's
    `height: 100%` (the frame applies `--f-view-h`, `--f-split-h`, `--f-pane-h` to a `fixed` module, § 9.2); the tuning page's
    `display: grid !important` (the frame's rule is weightless now). The TODO comment of the previous lot is done.
  - **Kept**: `openData` / `endData` / `closeData` / `dataHead`; the Profile · Weather toggle (`ignore: '[data-dclose], .mp-seg'`);
    the texts through `labels` (`(pos, rank) => "Data block height: tap or drag (collapsed)"` in four languages, as before);
    `onSettle: onSheetSettled` (map size, re-framing); `locked` for the tuning page; the position kept through `onChange`
    (`sheetKeep`, now a name: `'default'`); the `ResizeObserver` on the map box that settles. Added: the classes `f-sheet`
    (root, added in `mount`), `f-sheet-panel`, `f-sheet-head`, `f-sheet-grip`, `f-sheet-title`, `f-sheet-close`, `f-sheet-body`
    beside the module's own, `min-height: 420px` of the pane and the split main as one rule, and `[data-sheet]` in the tuning
    selector so `height: auto` wins over the frame's position rules.
  - **Two differences, both on purpose.** (1) `aria-label` of the grip now follows the position, like `title` did
    ("… (collapsed)"). (2) On the tuning page with the sheet kept expanded, the block was 260 px (the old expanded rule beat
    `height: auto` by order) and clipped its content; it is now its natural height (344 px), as in the other positions.
  - **Verified, before (`git archive` b03bd1883, its own launcher) against after**: the three positions 45 / 277.4 / 511 px at
    390 × 844 and 45 / 260 / 520.1 px at 1280 × 800, the map canvas following (615 / 383 / 149 and 628 / 413 / 153); screenshots
    identical to the pixel at 390 (collapsed, default, expanded, default again), at 1280 identical in the sheet (88 pixels of at most
    5 / 765 in the frame's header, above the module); the pane (`#fuel?with=maps`, 670 px = 800 − 86 − 44) and the split main
    (`#maps?with=fuel`, 711 px = 800 − 57 − 32) are the same size, the rest equal but 1 to 2 levels on a few anti-aliased edge
    pixels; the seven designs at 390 (sheet header crops) identical; taps, drags (live follow, nearest position, clamps), keys
    (Enter, Space, Up, Down, Home, End), the Profile · Weather toggle and the ✕ (a drag from them does not move the sheet; a tap
    works), content opening a collapsed sheet to default, the position kept across `#report` and back, the locked tuning page,
    touch drags with CDP: same results; no page scroll, no `pageerror`; targets 44 px.
- **24 Oct 2026 — the Map screen becomes header · map · sheet · bar (relay session "relais cloud", on the user's words:
  "Ce n'était pas le deal. header, carte, carte, footer. Les autres infos sont mises ailleurs", "trop d'éléments sur le header.
  Prévoir une exemption pour certains boutons communs. Prévoir un full screen", "Maximiser l'espace alloué à la carte",
  "J'aime la proposition de volet de la part de météo", then "le sélecteur de couche passe par dessus… c'est assez fouillis").**
  Layout only: route, spaces, profile, weather cut, `openData`, cards are untouched. Branch `v3-maps-ecran`.
  - **Nothing between the frame's header and the map**: `.mp-bar`, `.mp-sum`, `.mp-progress`, `.mp-status` left the column;
    measured gap header → map: 0 px at 390 × 844 and 1280 × 800 in standard, metro, swiss, cupertino and material.
  - **Buttons are the frame's `ctx.overlay.button()`** (frame § 9.3). Right column from the top: Edit the route (`edit`, to fuel;
    hidden on a mission map, where it meant nothing), Recentre (`target`), map mode (opens the six modes in a small panel to its
    left, at its height, placed when it opens because the column may wrap), Edit on the map (toggle), Follow (`plane`, started
    flight only), "+" and Undo (Edit mode only, `hidden`); the frame's full-screen button last, none drawn by the module. Left:
    Layers. `.mp-layers-btn`, `.mp-editbar` and their CSS are gone.
  - **Icons**: the frame has `edit`, `target`, `map`, `plane`, `plus`, `layers`, `chart`. Missing: `cloud` (weather chip), `undo`,
    and a four-direction `move` (the frame's is a vertical double arrow, which reads as "resize"). The module draws those three
    in the same style (`localIcon`); nothing added to the frame.
  - **`hidden` on an overlay button**: the frame's `.f-overlay button.f-ov-btn { display: inline-flex }` beats the browser's
    `[hidden]`, so the module carries `.f-overlay button.f-ov-btn[data-mp][hidden] { display: none }` (each of its buttons has
    `data-mp`). The frame should carry the rule itself.
  - **Mode button** keeps the current mode's own icon (the six `MODES` drawings), so those rules (`.mp-ic`, `.mp-ifr`, `.mp-topo`…)
    now apply under `.f-overlay` too.
  - **Flight selector in the Layers content**, at its head. On a mission map the Layers button stays (named "Map to show") and the
    content keeps only the selector: without it a mission map would have no way back (the bar used to hold the selector).
  - **Layers is a content of the sheet** (relay's amendment, after the user's remark on Atmosphere): `toggleLayers()` calls
    `openData('layers', …)`; the title is "Layers · <flight>", ✕ returns the profile, the button is `aria-pressed` while open.
    The content is one DOM element kept by the module and moved into the sheet's body (`build(w, h, el)` draws into `el`), so
    ticking a box does not rebuild the list and the keyboard focus stays. The grid is two columns on a phone, as Atmosphere's.
    A tap on the map does not close it (changing a layer is watched on the map); an airspaces list or an aerodrome's content
    replaces it, like any content. The old "panel opened with the sheet expanded brings it back to default" rule is gone.
  - **The summary is the handle's title**: "Profile · FL065 · 427 NM · planned flight" (the user's example), "Weather · …" on the
    cut, "Layers · …"; departure → arrival, alternate and aircraft type in the tooltip (the title must fit one phone line, and
    "flight in progress" replaces "planned" as soon as `started` is written). A content opened by `openData` keeps its own title.
  - **Profile · Weather**: the segmented row is gone; two 40 px icon chips (`chart`, a cloud) at the right of the handle, before the
    ✕, `aria-pressed`, named "Vertical profile" / "Weather cross-section"; same visibility rule as before. `ignore: '.mp-chips'`.
  - **Messages**: no status line. The empty state (no flight, a mission without maps, an unreadable mission) is a card in the middle
    of the map area (the box is no longer hidden: the overlay layer needs a map to cover, and the Layers selector must stay
    reachable). "Aeronautical database not published" and "GPS or network not enabled" are a floating notification, **once per
    mount**, and stay in the sheet's notes with their links; "Loading the map…" is dropped (nothing says it any more, the map
    appears). The progress line of a started flight ("12 NM late · …") is the first block of the notes, which scroll beyond two
    lines and a half. The notes are visible only when the sheet is (it is there as soon as a profile or a content exists).
  - **Hints leave the screen**: "Slide a finger along the profile…" is dropped (the manual says it); the Edit mode's long hint is
    a floating notification the first time the mode is entered in a page; the "+" armed hint stays under the profile while
    armed (it is feedback of a state, not an instruction).
  - **Default height**: the module never wrote a 38 % value, only comments and documents did; the frame's `--f-sheet-default`
    (30 % phone, 35 % screen) applies. SPEC numbers updated (390 × 844: sheet 45 / 219 / 511 px, map 685 / 511 / 219 px).
  - **Escape** is taken in the capture phase of `document`: the frame's listener is registered first, so a bubble listener of
    the module would run after it and `defaultPrevented` would be too late. One thing per press, the nearest first: modes panel,
    sheet content (Layers, list, aerodrome, weather), route-point card, armed "+", Edit mode (new: Escape did not leave the Edit
    mode before). Nothing to close: the key goes to the frame, which leaves the full screen. Ignored while a `.f-modal` is open or
    the module is not visible (a frame screen over it).
  - **Full screen**: nothing of the module's own; the existing `ResizeObserver` on the map box resizes MapLibre and the overlay.
    The sheet stays at the user's position in full screen (the profile is half the screen's worth); it can be collapsed.
  - **Attribution** (relay's amendment): `.mp-credit` is gone. `map_base.js` folds MapLibre's compact attribution on its "i"
    button once the map has loaded (MapLibre starts it open) when `attributionControl.compact` is set; Atmosphere already passes
    it, so it gains the same; maps passes `customAttribution` with the SIA note, hence one credit text, 24 × 24 px.
  - **Manual** (four languages, fingerprint of `fr.md` updated): the toolbar, summary line, segmented button, layers button,
    flight list, "Done" and pencil sentences now describe the buttons on the map, the handle title and the sheet's notes.
  - **Bench** (Chromium, port 8834, no launcher: aerodb has no published base, tiles reachable): 390 × 844 touch and 1280 × 800 mouse,
    five designs: no page error, gap 0, nothing of the module above the map, right column = module's buttons then the frame's
    full-screen, left = Layers, title non-empty, no `.mp-seg`. Layers: opens in the sheet, selector inside, ✕, `aria-pressed`,
    focus kept after ticking a box, Escape closes it and stays in full screen. Edit mode in full screen: "+" and Undo appear
    (Undo disabled), Escape leaves the mode and stays in full screen, a second Escape leaves the full screen. Full screen: box
    390 × 591 from 390 × 511, canvas follows. Started flight: "flight in progress", Follow pressed, GPS notice once. No flight and
    a missing mission: the card and the Layers selector. Dual view both ways: no error.
- **24 Oct 2026 — flights across the date line** (relay cloud; the user: "we remember that we want to fly from Siberia to Alaska,
  through the date line"). Branch `v3-antimeridien` from `origin/v3` (b8607cc8d). Closes the "antimeridian" entry of the technical
  debt. Model: atmosphere's `wrapLon`, `nearLon`, `unwrapLons` (commit 5f45e0b18), generalised in the frame:
  - **`frame/lib/geo.js`** (frame INTEGRATION § 12, bench `frame/lib/test/geo.html`): the three functions, same logic as
    `atmo.js` (the bench compares them value by value, so the weather cache cells stay the same: a reader that passes raw points
    finds the same cells). `unwrapLons` takes `{ lat, lon }` and `[lon, lat]`, returns the same object for a point already
    continuous (an ordinary route is unchanged, object for object). `wrapLon` is **not** given an "already in range" shortcut
    (it would change the float noise atmosphere's cells are made of); the module uses `outLon` (the shortcut) where it hands a
    value to a service whose cells are not shared (relief tile, MORA, written route), so an ordinary flight sends exactly what it
    sent before.
  - **Rule**: the route is unrolled first (`pointsOf` → `unwrapLons`, the alternate with `nearLon` to the arrival), so the
    profile, the marks, the TOC / TOD, the cursor, the ETA, the winds barbs, the framing and the drawing all work on continuous
    longitudes with no further change (haversine distances were already periodic; interpolations are linear in the unrolled
    longitude). What leaves the module is wrapped (`outLon`: terrain, MORA; `commit()` writes `route.points` in [-180, 180[;
    `llAt` for a tap; aerodb boxes by `wrapBoxes`); what comes in is compared modulo 360 (`dLon`, `nearLon`).
  - **MapLibre with world copies**: `map_base.startTiles` gains `worldCopies` (false by default: atmosphere is unchanged; the
    Map passes true). Measured with the bundled MapLibre 5.6: with `renderWorldCopies: false` the camera is clamped to ±180 (a
    view of 176° to 196° is brought back to 159°–180°); with `true` the camera centre may be 190° or −174° (`fitBounds` picks the
    wrapped one) and `getBounds` / `project` go beyond ±180. So the view is never assumed to be on the route's copy.
  - **`wrapTo` (the projection of the view)**: a longitude goes to the world copy nearest the view's centre (`nearLon`), so a datum
    of aerodb at −170° draws at 190°; the route (and everything inside its longitude span: its marks, TOC / TOD, barbs, cursor) is
    shifted by one common number of turns, `360 × round((centre − middle of the route) / 360)`, so it is never torn in two when the
    user pans half the world away. The plain background draws its own copies (`drawBackground`: offsets computed from the canvas).
  - **Data boxes**: the view or the route box can exceed ±180; `loadData` aligns it to the route's turn (`alignBox`), then
    `wrapBoxes` gives one box, or two when it crosses 180° (the whole world when wider than 360°), and `many(f, boxes, extra)`
    merges; `corridorBoxes` clips each leg to the box then wraps. Without aerodb the "empty" data box covers the view (otherwise
    the draw would reload it forever); the contour tiles are read modulo the tile count.
  - **Taps and tooltips** compare modulo 360 (`airspacesAt` wraps its longitude, `MapsProfile.project` takes the difference
    modulo 360, `dLon` in the flat tests); the follow mode centres on the copy where the view is (`nearLon`); the framing test of
    a re-read flight is made on screen (`inView` through the projection), not on longitudes.
  - **Edit mode**: `rawPoints()` is unrolled (so hit tests, undo and the inserted point agree with the drawing), `commit()` writes
    wrapped longitudes, `coordId` writes `…N17049W` from the wrapped longitude. Checked: a point added between the date line and
    Alaska is written at −170.82°, undo restores the three points.
  - **Missions**: the trace is unrolled; the YAML extent and zones are taken as stored (`mission.js` still takes [-180, 180] only).
  - **"No forecast" message** names the flight ("No forecast for UHMA → PAOM:" + the link to Weather; four languages), the
    atmosphere session's suggestion, kept by the relay; without departure and arrival it says what it said before.
  - **"The Weather chip is hidden"**: the symptom reported on UHMA → PAOM could not be reproduced on the Map alone (before or after,
    with a stub of aerodb that answers; the chip is shown as soon as there is a profile or an open content). The sheet, and so the
    chips, is hidden when the profile cannot be built (`S.prof` null): the likely cause (no coordinates for UHMA and PAOM in the
    published base, so no points, or a profile build that fails) is aerodb's side, not the date line; if the flight has its points
    the chip is there. To see on a real run.
  - **Limits kept**: airspace polygons that straddle 180° are not split (the SIA base has none); the profile's airspace crossings
    compare the unrolled samples with polygons in [-180, 180[ (right except for volumes beyond 180°); the poles.
  - **Measured** (Chromium, 390 × 844 touch, port 8836, MapLibre on a stub style because the tiles are blocked, and the plain
    background): UHMA → PAOM and PAOM → UHMA, both fills: route longitudes continuous (177.74, 180.1, 194.55), projected steps all
    the same sign, both aerodromes inside the canvas, marks 50 … 400 NM increasing, title 433 NM = sum of the legs (432.7), 0.3 % above the
    great circle (431.6), chip visible, every aerodb box inside [-180, 180] (two boxes when the view crosses 180°), no tile
    request beyond the world; panning to −170°, 6°, 0° at zoom 0.6, 170°, 190°: the route keeps its shape on the nearest copy; edit
    mode as above. LFRS → LFML: the route points, projected x / y, marks, bbox and aerodb boxes are identical to the base commit, plain
    and MapLibre, at 390 and 1280 px. Smoke of the 50 pages: 0 problem.
  - **Added at the coordinator's request (suite case D5)**: the sheet note "Aeronautical database not published: the map shows only
    the route." carries the "Offline data" button (`data-go="settings"`, the label of the `noZone` note, four languages): the status
    line is gone from the map, so the note is the only way left to the setting.
- **24 Oct 2026 — icons and `hidden` come from the frame** (relay cloud): `localIcon` and its three SVG copies are gone; the buttons use
  `cloud`, `undo` and `move4` of `frame/lib/icons.js`, and the `[hidden]` rule on overlay buttons is the frame's (`primitives.css`).

- **24 Oct 2026 — ETA of a flight that is not started** (relay cloud, fuel lot "flight date"; the only change in maps, `withEta`).
  The ETA labels of the route points were drawn only for a started flight. Fuel now also writes `progress.eta` for a flight that is
  not started but dated (`planned_at`, the flight date, counted from it as a started flight from `started.at`; INTEGRATION § 3 of fuel):
  `withEta` no longer requires `started` and ignores the ETAs of a flight that is not started when the last one is past. Nothing else
  of the started-flight drawing changes (`plannedPos`, the actual position and the trail still need `started`).

- **24 Oct 2026 — the sheet body: the weather cut scrolls instead of being clipped; the drawing alone at the default position**
  (relay cloud; user's words on iPhone captures: "Toujours le bug en bas (pas d'échelle x)" and "sur ce profil, on ne veut que le profil.
  Le reste apparaît quand on slide le volet bas. Si on le rétracte, c'est ok par contre.").
  - Cause of the clipped cut: `weatherBuild` draws at the body's measured height, but `drawSection` keeps a readability floor of 140 px
    (`Math.max(140, o.height)`); the body was `overflow: hidden` (`.mp-dbody[data-kind=weather]`), so a body lower than 140 px (+12 px of
    padding), as in landscape 844 × 390 before the frame's landscape column (117 px) or in a short window (390 × 520), cut the bottom: distance axis and labels. Same bug as Atmosphere's (`0f199a72e`).
    Now `overflow-x: hidden; overflow-y: auto`: the floor is kept and the body scrolls; the cut is redrawn at the real height by the
    existing `ResizeObserver` on the body and, since this lot, by `onSettle` (with the profile).
  - The profile is a canvas that fits its box, so it never overflowed; it now has a floor too (`.mp-prof` 120 px) and its block
    (`.mp-dprof`) scrolls below it, instead of crushing the labels.
  - Rule (specification § 7.1.9): at the **default position the body shows the drawing alone** (profile or cut, the whole body height);
    `.mp-strip` (the text line under the cursor) and `.mp-notes` appear only **expanded**, under the drawing. Collapsed: the frame already
    hides everything but the handle. Pure CSS on the root's `data-sheet` (`:not([data-sheet="expanded"], .mp-tuning)`); the tuning page
    keeps everything. Warnings stay in the floating notifications; the notes' text stays in the DOM (tests read it).
  - Tests: `tests/v3/lib.py` `seed_forecast` / `open(forecast=True)` write a synthetic forecast in the weather store (the Weather chip
    then draws without network); D4 measures, in portrait, landscape (column) and a short 390 × 520 window, that the cut's bottom is visible or reachable by a user scroll
    (computed `overflow-y` auto, since a hidden body is scrollable by script only), that nothing leaves the sheet, that the profile
    canvas takes at least 90 % of the body at the default position, and that strip and notes come expanded, under the drawing.

- **24 Oct 2026 — complexity slider, administrator's thresholds, access to the tuning page** (relay cloud). The administrator's principle,
  word for word: "there is a tuning page of the high and low thresholds for each element, the complexity slider only acts as if the
  zoom were different. That is the point of these fine-tuning sliders: the admin (me) defines what a pilot wants to see at each zoom
  level, through this tool page. Formerly reachable in the very advanced settings."
  - **Slider = a zoom shift, nothing else.** One step is one whole zoom level (was ¾), range −4 … +4 (was −2 … +2: only 1.5 levels
    down). Measured on a phone zoomed out on Europe: effective zoom 2.2 (28° wide) to 3.5 (zoom 4.5), so −4 puts it at or below 0 and
    even the ranges that start at 0 (built-in IFR TMA / CTA / R) stop passing: case D14 reads 0 airspaces kept at −4 where step 0
    keeps the three seeded ones. `MapsRender.detailZoom(step)` (clamp and conversion) and `DETAIL_MAX` are the single place, used by
    `draw()` and by the screen; the slider's bounds are read from them. The map follows the finger (`input`, not only `change`).
    Kept per mode on the device as before; an older stored value is clamped.
  - **The slider is the first control of the Layers content**, right under the flight selector ("Complexité", the "(essai)" gone, the
    value, a help sentence ×4: acts as if the zoom were different; what each zoom shows is set by the administrator).
  - **Diagnosis of "the PRD, TMA and CTR sliders are now too lax"** (replay in Chromium, 390 px, LFRD → LFBD FL160, the real SIA base
    of FR / GB / DE / BE / NL / IE / ES taken from the data repository, the real `airline/map_profiles.json` served through the
    frame's cache like `tests/v3/lib.py` seeds data, then the same without the file; counters `kept.byKey` of `draw()`):
    - **The file is read and applied.** `readSettings()` runs before the first drawing and again on every change of the file
      (`ctx.data.watch`), `airline/` is in `meta.reads`, a missing file is fetched on demand through the transport by the frame;
      the ranges of `elements.zoom` are merged key by key. In VFR at effective zoom 5.0 the file draws 20 P zones where the built-in
      table (P from 7.5) draws none, and at 6.75 it keeps no TMA / R / D where the built-in keeps 17 / 15 / 6.
    - **The cause: the file holds one mode only.** `airline/map_profiles.json` has `profiles.vfr` and nothing else (two commits of the
      data repository, 23 Oct 15:27 and 17:18, both `vfr` alone): "Save for the airline" on the tuning page writes the mode on screen,
      and the page opens on the device's current mode. Auto (the default), IFR low / high, Topo and CAM had no entry and drew with the
      built-in table, which in IFR draws FIR, TMA, CTA, R and TSA from zoom 0: in Auto the file changed nothing (identical counts with
      and without it: 54 spaces, 26 TMA, 19 R, 9 CTA, from effective zoom 2.2 up). The administrator thought of one table of
      thresholds ("for each element"), the code had six.
    - **Fix: a mode never tuned follows a tuned one** (`repoZoom`): its own entry, else another mode of its family (IFR: Auto, Low,
      High, CAM; VFR: VFR, Topo), else for an IFR mode only the VFR family (stricter values; the IFR corridor already thins the
      map; never the reverse, which would loosen VFR, which has no corridor). Only the ranges are inherited, not the boxes. The
      tuning page says where the mode on screen takes its thresholds from; "Save for the airline" makes them the mode's own.
      After the fix, Auto with the file keeps no airspace at effective zoom 4.0, and P (3) from 5.0.
    - **The SFC–UNL debt does not take part**: in the published base of FR, GB and DE no volume is SFC → UNL (the upper limit is
      FL 999 / 660 on 36 GB D, 25 FR D, 6 FR R...: a few dozen of 5,300 airspaces, none of them TMA or CTR); the entry stays open.
    - **Not testable here**: the real transport (GitHub on the Pages site, a first launch with an empty cache): the frame reads it
      through `fetchOne`, tested by the frame's own cases; on a real phone, to see after a first install.
  - **Access to the tuning page**: it already existed, `#maps?tune=1` in the Administration card of Settings (Full level, "Complet"),
    declared in `frame/settings/admin_links.js`; the user did not find it (a link among others, only at the Full level). It is now
    the button "Map threshold tuning (administrator)" (`btn: true`, `f-btn primary`), the sentence says what the page is for and
    that the slider only shifts the zoom; back by the usual way. Settings: one line in its `DECISIONS.md`, the manual in four
    languages. Case D16 walks it (level 2: no card; level 3: the button, the page, back).
  - **Tests**: D14 (slider first, label ×4, minimum = nothing on Europe, one step = one level, kept after a reload), D15 (the file's
    P 5..10 and D 7.75..10 respected in VFR, the built-in values without the file, IFR low following VFR), D16.
    `lib.Ctx.open(docs=, airspaces=)` seeds more documents and airspaces.
- **24 Oct 2026 — the drawing fits the sheet; no title above a drawing** (relay cloud, V3 spec § 7.1.13; the user, iPhone 390 px, twice:
  "c'est toujours le même souci, les abscisses invisibles" and "Toujours la ligne « météo fl160 ». On le sait, c'est affiché juste
  au-dessous… prend de l'espace vertical").
  - **Cause of the invisible axis**: the sheet's default panel never goes under 170 px; its body was 170 − 45 (head) − 8 (margin) − 12
    (padding) − 2 (border) = 103 px of cut for a drawing that `drawSection` never draws under 140 px: the body scrolled (rule 9 of the
    afternoon made it scroll rather than clip, which the user rightly does not take for an answer). Fixing the scroll was the wrong
    level: the drawing must be the size of its place.
  - **Refinement (user, 21:05: "toujours la ligne d'en-tête superfétatoire au niveau moyen. Utile en volet agrandi ou réduit et paysage")**:
    the bare head is for the **default position only**; expanded, collapsed and in the landscape column (`html.f-land`) the head keeps
    its title (`dataHead`: `sheetKeep === 'default' && !html.f-land`, re-run by the sheet's `onChange` and by `onSheetSettled`). The
    handle's label then is the plain height label. `drawSection` has the `minHeight` option now (atmosphere lot, default 0): the call
    passes 0 explicitly.
  - **Bare head** (b): over the profile or the cut, at the default position, the module puts `.f-sheet-head-bare` on the head (frame
    primitive `57f1e77c6`: the module's TEMP rule is gone). Title text and
    tooltip are emptied (written only on change). The handle keeps its meaning for the ear and the keyboard: `title` / `aria-label` =
    "Profil vertical" / "Coupe météo" (existing four-language rows), then the flight summary no longer written (FL, NM, planned /
    flying: still said, the tests read it there), then the height hint. **Collapsed** the head goes back to the normal 45 px line with
    its title (nothing is drawn under it, and the frame's collapsed height is its head token), as it does expanded and in landscape. The chips are 24 px visible (40 wide) in the 28 px line with a 44 px touch zone that overflows downward (`::after`,
    `z-index: 2` over the profile box, which is later in the DOM); the top is clipped by the panel. `dataHead` now runs **before**
    `build` in `openData`: the head and the unhidden panel fix the height the drawing is given.
  - **Fit** (a): the cut's body loses margin-bottom, border and padding (`data-kind=weather`) and the cut is asked for `floor(clientHeight)`
    and the whole width, with `minHeight: 0` (`drawSection`'s `minHeight` option, default 0, came with the atmosphere lot of the same evening: its own floor is 60 px now, so a cut shorter than the body never happens at the sheet's 170 px floor, body 142 px). The profile loses its 120 px floor and its scroll. `vertical_profile.js` (maps' copy): level labels thinned
    by height (÷2 under 160 px, ÷4 under 110 px, never closer than 13 px, grid lines with them), the route points laid out first
    (`placed`) so that the foot shrinks from 64 to 38 px (× scale) when one row is enough and the canvas is under 200 px, geometry returns
    `marks` and `axisOk`; `drawProfile` writes `data-axis` / `data-marks` on the canvas and skips the airways' extra points under a 90 px
    plot. The cut writes `data-axis` on its body (svg bottom inside the body).
  - **Measured** (390 × 844 iPhone-sized, standard design, seeded flight and forecast; body = the area under the head): profile
    174 → 191 px (head 44 → 27), cut 152 → 191 px (box 166 → 191 px: head, margin, padding, border); landscape 844 × 390 (column, titled head since the refinement): profile 289 → 289 px (unchanged, the head is 44 px there), cut 267 → 289 px, axis visible. At the 170 px floor the profile is 142 px: ticks 0 / FL100 / FL200, both
    rows of points, axis in the canvas; below 110 px (not reachable with the frame's tokens) the plot gets thin but the axis stays.
  - **Not done / for others**: A notification toast (e.g. "Accès aux
    données non réglé") covers the lower part of the sheet on a phone: the frame's notifications, not the sheet's business, but worth a
    look on the user's captures.
  - **Second refinement (user, 21:25, on the cut: "supprimer espace jaune et texte rayé rouge, aligner boutons verticalement à droite
    (horizontalement en paysage)")**: the Profile · Weather chips leave the handle row. They are a direct child of the sheet panel after
    the head (outside the drag zone), absolutely placed as a 44 px column at the right under the head (`top` = the head's height, bare 28 or
    normal 44), the drawing's block gets `margin-right: 44px` while they are shown (`.mp-chipcol` on the panel, set by `dataHead`);
    in the landscape column (`html.f-land`) they are a static 44 px row after the head, above the drawing. Chips of 40 px on a 44 px
    pitch (the zones touch, never overlap). The drawing's side margins go from 8 to 4 px (profile block and cut). The "yellow space"
    left of the FL labels is partly the cut's own label gutter (`sectionSvg`: `l = 54` px, labels right-aligned): that one is in
    atmosphere's file, not touched. The profile's gutter (`padL`) goes from 58 to 50 × scale (the labels "FL 250" still fit). The
    frame's bare-handle primitive (`57f1e77c6`) replaces the module's TEMP rule; the cut's chips are not in it any more, so none of
    the primitive's button rules apply to them.
  - **Third refinement (user, 21:40: "Les icônes passent en horizontal quand la ligne du haut apparaît (objectif : maximiser la largeur
    dispo)")** — lot `v3-maps-puces`: the column of chips exists only with the bare handle; with the title line (expanded, collapsed,
    `html.f-land`) the same element (absolutely placed at the top right of the panel, `.mp-chips`) is a row inside the head band, the
    grip keeps 92 px free at its right (`.mp-chipcol .mp-dhead:not(.f-sheet-head-bare) .f-sheet-grip`), and the drawing's right margin
    is added only after a bare head. The landscape row above the drawing is gone. CSS only: the classes already switch at each position
    change and at `onSettle`.
  - **Legend, cut drag, airspaces list (relay, same lot `v3-maps-puces`)**: (1) *Legend* (spec § 7.1.14): third chip `data-legend`
    (icon `info`, "Légende" ×4), overlay `.mp-legend` over the drawing (closed by chip, tap, Escape — `escapeKey` first), rows from
    `legendRows`: the profile's `geo.drawn` (new, returned by `vertical_profile.draw`, completed by `profile.js` with relief / MORA) and the
    sheet's own marks; the cut: `Sx.sectionLegend` if atmosphere exposes it — **it does not**, so no "i" over the cut (to ask the
    atmosphere session: `sectionLegend(o)` → rows with their four-language labels). (2) *Drag on the cut* ("on peut glisser sur le profil
    vertical… pas sur le même en météo"): the cut only had a tap handler; added pointer capture + rAF-throttled `setCursor` through the
    geometry `drawSection` already returns (`nmOf`, `x0`, `pw`), body `touch-action: none`; the cursor line was already drawn by
    `sectionSvg` from `cursorM`. (3) *Airspaces list* ("Texte trop gros : pas uniforme, perd de l'espace"): the measured font was the
    body's 13.8 px (no inherited `.f-card` size): the list looked big next to the Layers rows (12.7 px) and, above all, each entry was
    one string `TYPE NAME LOW|UP CLASS` that wrapped by word into 3–4 lines in a 141 px column (the 44 % wide level graph left the list
    141 of 303 px in the landscape column). Now one nowrap line per entry (name ellipsed, levels and class kept), 0.95 em, graph at most 30 %
    wide with 20 px columns when narrow. The VFR points, levels and aerodrome lists keep the body size (the same `.mp-dbody` rule).
  - **Added the same evening (relay, user)**: (1) *Layers, Complexity block*: "Réduire l'espace jaune (slider de couches des cartes)":
    the block was 73 px (label line 17 + 8 gap + 4 margin + 44 slider, wrapped) plus the help sentence under it (51 px at 390 px,
    `.mp-l-help`), about 120 px for one slider in the five designs (the designs do not style the label: the gap was the module's own
    wrapping and the help line). Now label · value · slider on one nowrap row of 44 px (`.mp-l-detail`, slider `flex: 1 1 auto`,
    `min-width: 90px`), the hairline under it; the help is visually hidden but stays in `aria-describedby` and the label's `title`
    (the visible sentence is gone, the user asked for the space). Block 49 px in standard, metro, swiss, cupertino, material. Case D17.
    (2) *Airway names above the strokes* ("Afficher les noms des AWY au-dessus des traits, pas l'inverse"): `drawAirways` stroked and
    named segment by segment, so a later airway's stroke crossed an earlier name; strokes now first (`named` list), names second, in
    the same order, same placement (`pl.take`), nothing else moves in the drawing order (zones, points, route, landmarks). Note: the
    name is a filled cartouche in the airway's colour with the name in paper colour (not a white halo), so the stroke is not
    interrupted by a white rectangle: the "halo under the stroke" of the user's precision has nothing to apply to here; the end
    bearings (`deg3`, with a halo) were already drawn last. Case D18 (the recorded call order of `R.draw` on the render bench page:
    fails on the old `render.js`, passes now).
  - **Tests**: D4 (bare head 28 ± 2, no visible title, chip touch zone ≥ 40 px, grip label names the drawing in four languages, the
    drawing's height = the body's, axis inside, `data-axis`, point labels drawn, in portrait, landscape column, 390 × 520, expanded;
    collapsed gets its title back); D3 / D8 / D11 / C5 / C6 / J1 / J2 read the flight summary and the profile's name from the handle's
    label (`lib.Ctx.grip`) instead of the title.
- **25 Oct 2026 — the chips in the bare line, always three; the map's controls above the sheet** (relay cloud, branch
  `v3-maps-puces2`; V3 spec § 7.1 rule 13 fourth refinement and rule 17; the user, iPhone 390 px: "Un bug fonctionnel : les 3 boutons du
  volet météo sur le module cartes. Ils doivent rester 3, pas faire d'aller-retour entre 2 et 3", "Le i sur la ligne de titre est bien plus
  lisible que le bouton i, il permet de gagner de la place", "Le double i, invisible. Masqué par le volet").
  - **Fixed number.** The three chips (Profile, Weather, "i") are always there when the sheet shows a drawing; one with nothing to show is
    `disabled` + `aria-disabled="true"` and muted (opacity .38), never hidden or removed (`chipOff`, written only on a change): "i" while the
    drawing has no legend (cut loading, no kept forecast, atmosphere without `sectionLegend`), Weather when `canWeather()` is false (a mission
    map: one more chip than before, disabled), Profile when there is no profile. Before: the "i" chip was `hidden` without a legend (3 → 2 → 3
    while the cut loaded) and the whole group was hidden on a mission map.
  - **In the line, no column.** `.mp-chips` moved INTO `.f-sheet-head` (between the grip and ✕): with the bare handle the frame's rules apply
    to them as to any button of the bare head (28 px high, touch zone of 44 px by `::after`, 4 px gap), the module only sets the width (28 px)
    and the icon (18 px); with the title line they are 40 px chips as before. The drawing takes the full width and the full height under the
    line. Gone: the absolute column, `.mp-chipcol`, the drawing's `margin-right: 44px`, the grip's `padding-right`, the legend's `right: 48px`.
    The chips are `position: relative; z-index: 2`: the primitive's touch zone bites 8 px into the body, which the positioned profile block
    covered (measured: 28 px of zone instead of 36). Collapsed, the chips are now visible in the title line (rule 13, third refinement says
    so; the old outside-the-head element was hidden by the primitive's collapsed rule); a tap on Weather or on "i" opens the sheet first.
  - **The second "i" (rule 17).** Not a second control: MapLibre's attribution button is a `summary` of 24 px, and the frame's global rule
    `summary { display: flex; min-height: var(--sog-touch); ... }` (primitives.css, for folded sections) stretched it to 44 px, so its
    background image (the "i", repeating) was drawn twice, the second 24 px lower, under the sheet's edge; the frame's chevron
    (`summary::before`) was the black bar left of the first. `map_base.js` now injects one `<style data-map-base>` (first call of
    `loadMapLibre`, so Maps and Atmosphere both get it): button back to 24 px, `no-repeat`, no `::before`. Measured on 390 px: 24 × 24.
  - **Controls above the sheet.** `map_base.setBottomInset(map, px)` sets `--mb-inset-b` on the map's container (written only when it
    changes) and the same style sheet moves `.maplibregl-ctrl-bottom-left/right` up by it. Maps calls it from its `mapSize()` (every size
    change, at load and at each `onSettle`) and from a `ResizeObserver` on the sheet, with `sheetOverlap()`: the part of the map's frame
    under the panel when the panel spans the map's width (0 for the portrait layout where the map sits above the sheet, and for the landscape
    column). The camera is not touched (no `setPadding`: it would shift the route's centre; the route is framed by the module itself). In
    this tree the map still ends where the sheet begins, so the inset is 0 today; D19 stretches the map 110 px under the sheet to prove the
    mechanism. Atmosphere keeps its own `--at-hide-b` (it draws oversized) and may call `setBottomInset` instead: INTEGRATION § 7.
  - **Tests**: D4 (three chips always, in the head line, 28 px / 40 px, drawing full width; "i" disabled with `sectionLegend` removed from the
    served `section.js` (the frame's service worker is unregistered first, it answers module files out of reach of page routes) and without a kept
    forecast), D19 new (every visible MapLibre control above the sheet's top in default, expanded and collapsed with the map stretched under the
    sheet, outside the column in landscape; one attribution; 24 px button, no chevron). D7 (attribution folded) is flaky on the base too
    (`open=True` about one run in three on Atmosphere, timing of MapLibre's compact mode against the 500 ms wait): not touched here.

- **25 Oct 2026 (relais cloud) — `lib/routing.js`: path finding over the airways, a library created by the fuel lot "auto"**
  (the user: "Oui pour auto"). A new file, `modules/maps/lib/routing.js`, in maps' property but written by the fuel session at the
  relay's request (`module.js` and `lib/map_base.js` untouched, another agent works on them). It ports V2's `shared/mission_routing.js`
  (`airwayGraph`, `shortest`, `leg`, `expand`) to `AeroDB.airways({ bbox })` and adds `route`, `tokensOf` and `textOf` (the grouping
  "A VOIE B", reusing `route_text.js`' `textFromTokens`, not a second writer). Contract: INTEGRATION § 9. Kept from V2: an edge is open
  when floor − 100 ≤ level ≤ ceiling + 100 ft, both directions, direct entry and exit to the 8 nearest nodes within 60 NM, no detour
  over 40 %, no leg of 40 NM or less. Changed: one node per identifier within 2 NM (V2's 0.001° rounding split fixes), composite
  designators read as one airway, binary heap, the corridor (the chain's box widened by 60 NM plus 15 % of the direct distance, one
  `airways` call per chain, aerodb assembles the zones). No network: the base is the one aerodb has cached; when it is missing
  (`state()` noaccess / offline / unpublished and nothing read) the library throws `RoutingError` (`code: 'base'`) instead of answering
  "no airway". Not done (base side): one-way airways (`Circulation` is read by no parser), level code, RNP. Maps does not use it
  yet (its profile follows a *named* airway with `alongAirway`); an "auto" on the map is a later choice. Bench:
  `modules/maps/test/routing.html`; case F8 of fuel.
- **25 Oct 2026 — The sheet's glue rewritten (relay cloud, branch `v3-feuille-v2`; V3_SPECIFICATION § 7.1 rule 19; frame `DECISIONS.md` has the
  diagnosis and the numbers)**: the flicker and the grey zone of a sheet drag were the Carte's, not the primitive's: 48 of 50 `map.resize()` of a drag
  came from MapLibre's own `ResizeObserver` (`trackResize`), and four observers of the module redrew the overlay, the profile and the cut at
  every frame.
  - **`map_base.startTiles`: `trackResize: false`.** MapLibre no longer follows its container's size by itself; `mapSize(map, box)` is the only
    caller of `resize()` and the module calls it when the size has stopped (`onSheetSettled`), at load and style change, on return of a hidden
    tab and at each draw (a draw does not happen while the sheet moves, nothing asks for one). Atmosphere uses the same `startTiles`: its
    observers already call `mapSize` (E1-E7 pass).
  - **One `ResizeObserver`, not four** (`ro` on the root, the map frame, the sheet's body and the profile frame): its callback is
    `S.sh.settle()` and nothing else (it draws nothing, writes nothing in what it observes; the primitive's `settle()` does nothing while the
    sheet moves). The observers of the sheet (`setBottomInset`), of the body (`redrawWeather`) and of the profile frame (`drawProfile`) are gone;
    `setBottomInset` stays as it was, called by `mapSize()` (contract `INTEGRATION.md` § 7 unchanged, Atmosphere calls it too).
  - **`onSheetSettled` is the only place** that resizes the MapLibre canvas, frames the route again (if the map was not moved by the user),
    redraws the overlay (`schedule()`), the profile (`drawProfile`) and the open content (`showLv` / `redrawWeather`), and it returns when the sizes of the
    frame, the body and the profile frame, the position and `f-land` are those of the last time (one string compared), so that the observer's
    echo after the end of a glide does nothing.
  - **The overlay canvas has the size of its bitmap** (`sizeCanvas` writes `style.width/height` in px, only if they change; the CSS no longer
    says `100 %`): while a finger holds the sheet the frame changes size without a redraw, and a bitmap stretched to the frame deformed the
    route.
  - **The strip beyond the map**: when the sheet goes down the frame grows before the map does; the strip it shows is the frame's own
    background, which was the page's grey (`--sog-bg`): `mapBase(map)` writes the style's background colour on the frame as `--mp-base` (at the
    first load and at each style load, written only if it changes; a style whose background is an expression leaves the page colour) and the
    frame paints `var(--mp-base, var(--sog-bg))`. Without tiles the map is drawn on `--sog-bg` itself.
  - **D7 (attribution folded) was racing the map's `load`**: `collapseAttribution` ran at `load`, the test read after a fixed 500 ms; under load
    the map was not loaded yet and the credit was still open (MapLibre shows it open until then). Cause fixed in `map_base.js`: the control
    exists as soon as the map is built (empty), so it is folded and marked `maplibregl-compact` **right after `new Map`** (MapLibre's
    `_updateCompact` reopens an unmarked control at every `resize` once it has a text), and again at `load` (written only if it changes). **The
    test now waits on states, not on a delay**: the base style's request is held by the test (a route that keeps the request), the state is
    read with the control built and the map not loaded (it was open before the fix, deterministically), the request is answered, the state
    is read when the control has its text, then after a resize of the window (the map resizes). Verified red on the old `map_base.js`.
  - **D20 (new) "Still during a sheet drag"** (symmetric of E7): in portrait and in the landscape column, finger down on the grip, 20 moves to
    the two ends and back, pauses longer than 120 ms: no `map.resize()`, no reset of the MapLibre, overlay or profile canvas, no rewrite of the
    sheet's body, the MapLibre canvas keeps its size, the overlay bitmap too, the map's frame stays against the sheet, the sheet's size is
    monotone with the finger (±1.5 px), and when the frame is taller than the map the strip is of the map's colour (pixels read from a
    screenshot: `lib.png_rgb`, standard library); after the release at most one `map.resize()` and one resize of the overlay, and the canvas
    fills the frame. Verified red on the previous code (69 resizes) and on a frame painted `--sog-bg` (grey strip).
- **25 Oct 2026 — the cut's legend had empty boxes** (user, iPhone 390 px, route LFRS to LFML, Weather chip then "i": "Bug : cf screenshot
  (légende)"; relay, lot `v3-maps-legende`).
  - **Cause**: `legendRows('weather')` read each row of `sectionLegend` as `r.swatch?.css` and drew a `band` box from it. The real contract
    (INTEGRATION § 8, "The legend of the cut") is a drawn SVG in `swatch`: `css` does not exist, `--c` stayed empty and `.mp-lg-band` fell
    back on the text colour border, with nothing inside, on all six rows. The legend was also called with `S.wx.o` (no `kind`, no
    `layers`: only the six series that never depend on a layer) while the cut was drawn with all its layers, and without `t` (French only).
  - **Fix on the Map's side** (atmosphere untouched): the SVG is put in the box as it is (no kind of ours: nothing to map, no colour copied;
    `.mp-lg-svg`), the call is `sectionLegend({ kind: 'cut', layers: WX_LAYERS, strips, cloudRgb, t })` with the layers the cut is drawn with
    (`WX_LAYERS`, passed to `drawSection` too) and `strips` = the cut is at least 260 px high (sectionSvg's rule). The profile's legend (our
    own kinds) was checked: its boxes were right.
  - **Test (D4)**: with the cut shown and the legend open, every symbol is painted (computed colour, not transparent), is the SVG of
    atmosphere, paints each `--at-*` token as the cut's own lines do (a monochrome design such as `swiss` is not "grey" by mistake), has the
    shape the cut draws (plain line / `7 4` / `2 4` dashes found in the cut, disc, box, vertical line); in `standard` no symbol is grey or in
    the text colour; the same painted check on the profile's legend. Verified red on the previous code.
  - **To tell atmosphere** (not blocking): expose `strips` and the layers used in the `geo` of `sectionSvg`; the Map recomputes the 260 px rule.
  - **Seen, not changed**: with the sheet at its default position the cut's legend has nine rows and scrolls inside its overlay (terrain and
    route points are below the fold); expanded, it is whole.

- **25 Oct 2026 — zoom the vertical profile** (user, 14:30: "Trouver le moyen de zoomer (pour être précis) le profil vertical"; the relay's
  reading is rule 20 of V3_SPECIFICATION § 7.1; lot `v3-profil-zoom`, relay cloud).
  - **What was done with the user's word**: it is an ergonomics intent, kept as the relay read it: a **window on the distance axis**, not a
    full 2D zoom. The user wants to be precise: the precision of a vertical profile comes from the vertical scale, which the window refits
    to what it shows (a climb that fills the profile instead of a third of it); a horizontal-only zoom would have stayed as flat as the whole
    flight at FL270. Not a new chip (rule 13): a gesture, and a text button that exists only while it is useful.
  - **The gesture**: two fingers pinch (around their middle) and slide (the same two fingers move the window); one finger stays the cursor
    (airspaces, weather point), as before; a double tap, or the "Whole flight" button in the head line, comes back to the whole flight. On a
    screen: Ctrl + wheel zooms around the pointer, a mouse drag moves the window when it is tight, a double click resets. Written once in
    `lib/axis_window.js` (INTEGRATION § 10). The profile's copy of SiaProfile gets a `win` option (`{ s0, s1 }` in metres, no effect by
    default), `MapsProfile.draw` a `window` option in NM; **`xOf` / `sOf` read the window from the geometry**, so `at`, `project`, `nearest`
    and `posAt` (which work in distance) and the whole cursor chain did not change: the part of the lot that could break the cursor is the
    smallest one.
  - **The vertical axis**: top = the highest of relief, obstacles, airspace floors (+1,500 ft as before), planned trajectory and points'
    levels *inside the window* (the whole flight keeps its `plan.top`), the 5,000 ft minimum lowered to 2,500 ft in a window (a climb
    of 2,000 ft would otherwise never fill the frame), bottom raised under the lowest visible relief and trajectory when both are above
    2,500 ft (a mountain route or a cruise over high ground). The distance marks take a round step 40 px apart (the map's 10 / 50 NM marks,
    shared with the map, would leave an empty axis in a 40 NM window); TOC / TOD, points and labels outside the window are not posed, the
    others are kept inside the frame; a level label whose middle is out of the frame is named on the visible part of its level.
  - **Kept for the page, never stored**: `winKeep` (module level, with the route's signature: ids and positions of the points), restored
    when the Map is mounted again for the same route, reset when the points differ (a live write of another route by Fuel: D23), nothing in
    `localStorage` or the settings. The window is not part of the flight.
  - **Not done, said**: the weather cut does not zoom. `drawSection` / `sectionSvg` have no window option; the request is written in
    INTEGRATION § 8 ("Asked of atmosphere": `o.window = { from, to }` in NM, what the cut must filter, `geo.window` returned). Until then
    the cut stays whole and the button is not shown on it. The profile's legend row "Distance marks (NM), as on the map" is slightly off
    in a window (finer step); the symbol is the same and the legend lists what is drawn, so left as it is. No keyboard route to the zoom
    (a screen has Ctrl + wheel and the double click; arrows are not bound).
  - **Tests**: D21 (a pinch on the seeded flight, the NM under the fingers' centre kept, the scale lower than the whole flight's and above
    the visible altitude, regular marks inside the window, a tap places the cursor at the right distance and the strip reads it, the button
    in 4 languages with its touch zone, a tap on it and a double tap bring the whole flight back), D22 (a sheet drag: nothing redrawn nor
    resized under the finger, the window unchanged after it), D23 (the window survives a Map → Fuel → Map trip and is reset by another route
    written live), D24 (1280: Ctrl + wheel, drag, double click). Verified red on the previous code.
- **25 Oct 2026 — one window for the profile and the weather cut** (rule 20 of V3_SPECIFICATION § 7.1: "Trouver le moyen de zoomer (pour être
  précis) le profil vertical"; lot `v3-maps-coupe-fenetre`, relay cloud; follows `v3-profil-zoom` and Atmosphere's `d785ec7c6`).
  - **What was done with the user's word**: the user asked for the profile; the relay's reading (a window on the distance axis, rule 20) is now
    on both vertical drawings with the same gesture, and the route has **one** window: the user zooms on the part of the flight he is
    interested in, whichever drawing he is looking at, and the other one shows the same part.
  - **One helper or two?** The profile's frame (`.mp-prof`) and the sheet's body (`.mp-dbody`, where the cut is drawn) are two different
    elements, and the head line (chips, legend, grip) lies between them in the panel: one helper on the common parent would take the
    gestures of the head line and have no plot frame. So **two `createAxisWindow` helpers, one per container, that hand each other the
    window** at every change (`set(f, t, { quiet: true })` on the other, then one redraw); `S.axw` is the source every drawing reads.
    Simpler than a shared parent with filters, and each helper keeps its own `plot` (the profile's `padL..W-padR`, the cut's `geo.x0..x0+pw`
    plus the svg's offset in the body) and its own `enabled` (profile shown and not in Edit mode; cut drawn). `total` is the profile's
    route length for both, so a whole window is whole on both.
  - **Redraw**: `onWindow` keeps `winKeep`, then one `requestAnimationFrame` redraws the drawing in view (`redrawWeather` or `drawProfile`);
    the other one is drawn with the same window when the chip brings it back. A sheet drag never reaches it (the grip is not in the drawings)
    and the size that settles redraws as before (`onSheetSettled`: D20, D22, D25b).
  - **The cut's pointer capture** moved to a capture-phase listener registered before the helper's: the cut's svg is replaced at each
    redraw, and the second finger of a pinch (which the helper's capture-phase listener stops) must be captured by the body too, or it would
    be lost with the svg it started on. The cut's own cursor handlers ignore the events while the helper has a gesture (`axx.active`).
  - **Double tap**: Atmosphere waits 320 ms on a zoomed cut because a tap opens a slice there. The Map's cut has no slice: a tap places the
    common cursor, as on the profile, so the first tap of a double tap moves the cursor and the second brings the whole flight back (the
    profile does the same, D21). Nothing opens: D25 checks the sheet still shows the cut.
  - **Legend**: `legendRows('weather')` passes `geo.layers` and `geo.strips` of the drawing to `sectionLegend`; the 260 px rule and
    `S.wxStrips` are gone. In a window, the legend is what the window drew.
  - **The button** "Whole flight" shows in front of the cut too (`winSync`, also called after `openData`'s draw); its help text says
    "profile or cut" in the four languages.
  - **Not done, said**: no keyboard route to the zoom (as for the profile); the window is `S.prof`'s length, so a route whose profile
    has not been built yet has no window on the cut either (the profile is built before the Weather chip is available in practice: both need
    two points); the mission maps have no cut.
  - **Tests**: D25 (pinch on the cut, marks inside the window, `data-top` lower, the button x4 with its touch zone, the legend agreeing with
    `data-strips`, Profile chip: the same window; back; a pinch on the profile seen on the cut; the button; a double tap that opens no slice),
    D25b (a sheet drag: nothing rewritten, same window). Verified red on the previous code (no `data-window` on the cut).
- **25 Oct 2026 — "Bug LFQN. Points de report VFR doublonnés" (user; relay of the cloud, branch `v3-maps-report-vfr`).** Screenshot, iPhone 390 px,
  LFQN pinned: "Reporting points (8)", each of the four points twice, "N  Relais hertzien 2 NM Sud Steenvoorde" then "N  N", the same for NA, W, WA.
  - **Cause, measured on the published France base** (`vrp.json`, 1,772 entries): the SIA XML carries each VRP as a described `NavFix`
    (`QT-N`, "Relais hertzien 2 NM Sud Steenvoorde") and again bare (`N`, name "N"), same place (5 decimals instead of 6). 674 entries are bare, 554
    of them with an exact prefixed twin. LFQN's own prefix `QN` finds nothing (its VRPs are `QT-...`, LFQT's), so the card took everything within
    15 NM: both forms. The VAC file (`sia/vfr/LFQN.json`) is not the culprit here (its points have no description), but it could add a third line: its
    point was joined to the base's only within 0.6 NM, and its code twice (table and chart label) was not merged. The layer drew the bare ones too:
    two labels at one place, even under the highlight (the hide list holds the prefixed ids only).
  - **Fix on the reading side** (the published base is not regenerated by itself; nothing to re-run for the user): `MapsRender.dedupeVrp(list)`,
    applied where the module reads the VRPs (the layer and `baseVrpOf`): same code (case and spaces ignored) within 0.5 NM, and one of the two bare
    (or the same id: two zones overlapping) is one point; two different prefixed ids stay two points (two aerodromes). **Order of preference**:
    the described entry (name different from the code) over the bare one, then the prefixed id (it carries `-H-` of helicopters), then the first read;
    the position is the kept entry's.
  - **`reportPoints(icao)`** (card, hover count, drawn labels): VAC points merged by code (restrictions united), each joined to the base's point
    by its `vrp`, else the nearest of the same code within 5 NM (the base's prefix is not always the aerodrome's), else the nearest within 0.6 NM
    (old rule, a code written otherwise). **Position**: the published base (SIA) over the VAC's (read from a chart, "to be checked"); the VAC one
    only for a point the base does not have. **Description**: the base's; a name equal to the code is no description. **Source**: when the VAC
    position is more than 0.5 NM off, the line adds "(VAC position {n} NM away)" (x4, the number in the language), no second line, no second label.
  - **Not done**: the SIA parser (`shared/sia_base.js`, `parseXmlSiaVfrPoints`) still publishes both forms (changing it means a parser version and
    a republication of every zone: the ergonomics session's call); aerodb's search of VRPs by id (`aerodb.js`, "vrp" kind) lists both; two
    aerodromes' points of the same code in the 15 NM fallback (QT-N and AQ-N) stay two lines, they are two points.
  - **Tests**: D27 (LFQN seed from the real shapes: `tests/v3/lib.py` `aero_docs(extra=...)`, `c.open(aero_extra=...)`), verified red on the previous
    code (ten lines "N N", "NA NA", "W W", "WA WA", W twice, X). Before / after captures 390 x 844 in the relay's scratchpad.
- **25 Oct 2026 — "800 ASFC" read as the ground; no space from the surface to the ceiling** (relay cloud, SPEC § 4 nonies; the user, iPhone
  390 px, twice: "Bug de hauteur. La R57 est affichée plus haut que sa hauteur plafond indiquée" and "Bug. Retour, dans certains cas, des
  espaces UNL"; then the rule: "La règle, pour simplifier l'affichage, c'est « pas d'espace de la surface au plafond ». Ne pas afficher les SIV,
  FIR, dans le profil vertical").
  - **Cause 1**: `limitFt` (the map's copy `lib/aero_symbols.js`) tested `/SFC|GND/` before reading the number: "800 ASFC" and "1800 ASFC"
    both returned 0 ft. In the list's graph the ceiling (0) was not above the floor (0), so `levelsHtml` made it UNL: a column from SFC to the
    top. The vertical profile drew the same space as a zero-height band on the ground (floor and ceiling both = the relief). The profile's `rel`
    test (ASFC / AGL / SFC) and the list's reading were two different pieces of code.
  - **Cause 2**: the published base carries no `lower` / `upper` at all for 368 CTL sectors, 35 SIV, 113 FBZ, 91 OTHER, FIR, UIR, FRA, RMZ, TMZ...
    (checked on the FR base of 1 Oct: the field is absent, the frame's `zone()` writes ''). An empty limit read 0 / infinity, so each of them
    was a column from the ground to UNL, and the graph (columns of 10 px minimum in a graph 30 % of the width) cut off at the 7th.
    No earlier decision removed the CTL or the SIV from the list "on this point" (searched DECISIONS, SPEC, READING: none); the only
    precedent is the 23 Oct one that leaves the FIR family out of the vertical profile ("a region is a landmark, not a volume to cross"),
    which the user's rule of 25 Oct now extends to every space from the surface to the ceiling.
  - **Fix, one place (the map's copy, not the frame: `limitFt` is not in `frame/aerodb`)**: `SiaAero.limitRead` (see SPEC), used by the graph,
    the profile (`rel`, dotted outline for an unreadable ceiling) and, through `limitFt`, by the filters; `SiaAero.surfaceToCeiling` (the user's
    rule), used by `airspacesAt` (list, hover tip, title count) and `MapsProfile.build`. SIV, FIR, UIR and CTL are excluded whatever they
    carry; an unreadable ceiling is a dotted "?" column, never UNL.
  - **ASFC in the graph counts from 0**: the terrain is read asynchronously (`SiaProfile.terrainSampler`), not at hand when the sheet is drawn;
    the list keeps the SIA notation. The profile adds the relief of each sample (as it did).
  - **Not touched**: the studio's own copy `shared/carto/aero_symbols.js` and `vertical_profile.js` (the same `limitFt`, the same bug, outside
    this module); to tell the studio's owner.
  - **Tests**: D26 (reading table; the list and the graph with the five flat spaces; the R 57 column 1,000 ft high, 800 ft above the ground
    line; "?" column; the profile's R 57 band between 800 and 1,800 ft and no flat space; thirteen spaces, thirteen columns), verified red on the
    previous code (the flat ones counted: 6 for 4).

- **26 Oct 2026 — "Aussi ici": the spaces left out are named, never drawn** (lot `v3-maps-aussi-ici`, SPEC § 4 nonies, rule 21 amended in
  `docs/technique/V3_SPECIFICATION.md` § 7.1). The user: "SIV FIR etc. C'était un workaround pour ne pas avoir de colonnes nonsense. Soit une coche
  active tout (FIR ?) soit ça n'a pas d'intérêt (si ces espaces ne varient que peu). Objectif ergonomie et infos pertinentes." The relay decided: no
  checkbox; the graph and the profile never draw them (the 25 Oct rule stands); the "n espaces sur ce point" sheet and the hover bubble end with one
  folded line of names. The SIV or the FIR to call reads in one touch, without a column that says nothing.
  - **Content decided here**: every space `surfaceToCeiling` leaves out goes in the line, not only FIR / UIR / SIV / CTL (the relay's reading: an R
    SFC-UNL really exists and must be known). Order FIR, UIR, SIV, then the others by name; one entry per name; "TYPE NAME" as the base gives it.
  - **Not tied to the Layers**: the line reads `data.flat`, the flat spaces of the whole read, because `selectAirspaces` had already dropped the FIR /
    SIV families (the test showed it: only the R and the D came through) and a family unticked on the map is still a service to call.
  - **The bubble**: found on reading the code that the hover bubble opens on a label, a barb or a cartouche, never on an empty place (`tipAt` has
    no position then, and a tap with spaces opens the sheet); the end of `tipAt` that lists the spaces of a point was reached by neither. So the
    line is on the **label bubble** (the space under the pointer, itself excluded from the line), computed from the pointer's position.
  - Written only when the value changes (`openData` compares the html, `followTip` the bubble); folded state not kept.
  - **Test**: D28 (x4 langs; screen run for the bubble).


- **26 Oct 2026 — The airspaces sheet in the landscape column: the name is never cut to one character** (lot `v3-maps-liste-paysage`). The user, on an
  iPhone in landscape, sheet "4 espaces sur ce point": "Bug affichage de texte coupé" (the names read "T", "(", "·" while the levels and the class stayed
  whole). Cause: the graph took `W` from `bw` (the body of the column, about 300 px: `narrow`, 30 to 50 % of it, 128 px at four columns) and the list
  got the rest (about 170 px); a line was `nowrap` with the levels `flex: none`, so the name took what was left, after the number and the levels: nothing.
  - **The graph**: the width its columns need (22 px each on a phone, the axis `L` and a margin), at most **40 %** of the body, and never so wide that the
    list loses the room of a 12-character name plus its number (`listMin`, from the font size of the body, passed to `levelsHtml` as the third
    argument of the build function). The 13-space graph is thinner (6 px columns at 300 px: the cap wins, as asked).
  - **The list**: each entry is a number and a `.mp-lv-txt` (name, levels): a wrapping flex row whose name has a base of 10ch (decides the wrap) and
    grows to its length; if the levels do not fit after it they go to a second line, aligned under the name (the separator dot hangs outside the clipped
    box at the start of a line, so no stray "·"); the ellipsis stays for a name longer than a full line, never under 10ch. No CSS column unless the
    list is wider than twice 19em (`column-width`, as before).
  - **Seen on the way**: with the "Aussi ici" line the graph floor of 110 px pushed the line 5 px out of the default sheet at 390 x 844; the floor is
    90 px when the line exists (the 56 px of the previous lot stay).
  - **The 24 Oct rule "one line per airspace" (D11) gives way**: two lines at most; D11's `lv_text` allows 2.4 lines.
  - **Test**: D29 (five designs; 844 x 390, 390 x 844, 360 x 780; default and expanded; the D26 fixture with the line and thirteen spaces); red on the
    previous code in landscape.

- **26 Oct 2026 — The graph keeps its width, the list wraps** (lot `v3-maps-graphe-priorite`, SPEC § 4 nonies list). The user, on the previous lot (graph at
  most 40 %, columns down to 6 px with thirteen spaces): "J'aurais préféré garder la largeur du graphique, mais un texte sur 2 lignes ? Objectif :
  lisibilité des zones du graphe." The priority is reversed.
  - **The graph**: the width its columns ask for, **14 px at least** (the number stays readable), 22 at most, plus the axis `L` and the margin, bounded by
    **60 % of the body**. Below 600 px the column is the widest one (14 to 22) that leaves the list the room of the longest levels text under the
    name (so "800 ASFC|1800 ASFC" is not clipped); that estimate needs the body's font size, hence `el` is passed again to `levelsHtml`.
  - **The list**: flex-wrap on the body; the list has a base of `2.5em + 9ch`. Beside the graph while that base fits (the entry takes two lines: the name,
    then the levels and the class), under it otherwise, on the whole width: a name keeps its 8 characters by the wrap, never by trimming the graph. The
    name alone on its line with the ellipsis, the levels below, is the entry's own behaviour (`.mp-lv-txt`, kept) when even the full-width list is too
    narrow.
  - **A conflict in the brief, decided here**: at 301 px of body, thirteen columns of 14 px, the axis and the margin are 228 px, 76 % of the body, so
    "14 px each" and "60 % at most" cannot both hold. The 14 px come first (the user's aim is the legibility of the zones); the 60 % bound holds for every
    other case. With thirteen spaces on the landscape column the list therefore goes under the graph, full width; on a 372 px portrait body the graph is
    61 % (228 px) and the list stays beside it. If the user prefers the 60 % bound, the columns of thirteen spaces would be 10 px: to say.
  - **Kept from the previous lot**: text block with wrap, the separator dot never orphaned, graph floor of 90 px with "Aussi ici", CSS columns beyond 2 x 19em.
  - **Test**: D29 adapted (columns >= 14 px with their numbers, graph <= 60 % except the floor case, names, two lines, no overflow, "Aussi ici" 44 px; the
    visibility rule counts a list stacked under the graph); red on the previous code (13 columns of 5.7 px at 301 px).

- **26 Oct 2026 — The spaces of a point read top-down: number 1 is the highest** (lot `v3-maps-ordre-espaces`, SPEC § 4 nonies "Reading order"). The user, on the
  previous lots: "C'est bien pour les espaces. Pour lire, le plus haut en haut, le plus bas en bas. Inverser 12345 quoi." The list had gone from the lowest
  floor (1, top of the list) up; it now reads like the vertical axis.
  - **One function**: `MapsRender.sortAirspacesTopDown(list)` (sorts in place and returns): ceiling descending (UNL first), floor descending, then
    "TYPE NAME". `airspacesAround` applies it to `shown`, so the sheet's list, the graph's columns and the hover bubble (`airspacesAt`) get it; the line
    under the profile cursor (`strip`, the crossed spaces) calls it too. `levelsHtml` is unchanged: it numbers the list as given, column i = line i, so
    the column of number 1 is the leftmost. The old floor-ascending sort (`limitFt` of the floor) is removed.
  - **Unreadable ceiling, decided here**: ranked as if the ceiling were its floor (the graph draws it from the floor, dotted), after the known ceilings
    of equal value. In the D26 fixture D 1,500 ASFC | unreadable comes last, after R 57 (ceiling 1,800). An unreadable floor counts as 0, ASFC from 0
    (as the graph). A ceiling under the floor is treated as unreadable (as the graph).
  - **Not touched**: the "Aussi ici" line (FIR, UIR, SIV first, then by name), the vertical profile's drawing, the map.
  - **Test**: D26 extended (`d26_order`, and the thirteen-space case): list numbers 1 to n, order CTA, TMA, R 57, D; the leftmost column is the CTA and the
    column numbers read 1.. from the left; S12 down to S0 for thirteen. x4 langs. Red on the previous code (order TMA, R, D, CTA).
- **28 Oct 2026 — Recoded from the specs: role, lot 0 and the decisions taken** (user's decision of 28 Oct, relayed by the ergonomics
  session: the V3 work of 24–27 Oct is a finished proof of concept; where it went back and forth, the module is written again from its
  specs with the V3's stable methods, as the sheet was for rule 19). Role taken by the BUGS SOG session: worktree `E:\DEFA-v3-maps-recode`,
  branch `v3-maps-recode` from `origin/v3` (38b861031), port 8805; the branch is pushed to origin, the ergonomics session reviews and
  integrates; no other Map lot during the recode.
  - **Lot 0, reading of the specs**: 52 contradictions, gaps and ambiguities between SPEC, INTEGRATION, V3_SPECIFICATION § 7.1, the
    frame, atmosphere, aerodb and fuel contracts and tests/v3/PLAN, each with a proposal; decided by the ergonomics session the same day.
    SPEC.md is rewritten as a final state (renumbered, no dates or quotes: the reasons stay here), INTEGRATION.md and PLAN zone D follow.
  - **Scope**: the weather layers on the map (rule 8) and the flight-zone edge (rule 12) were never wired: out of parity, a lot after the
    recode (the Weather chip attaches `weather_map`, `edge` read from `map_profiles.json`). SID / STAR procedures enter the SPEC. The test
    page outside the frame stays.
  - **Times are derived**: fuel's quote holds total minutes only, so the map cannot compute the times of each leg. Fuel writes
    `quote.legs [{ id, min }]` with each quote; `frame/lib/current_flight.js` gets `etaOf` and `plannedPositionAt` (reference
    `started.at` when started, else `planned_at`; fallback from the route's speeds), written in the recode's commit and reviewed by the
    frame; every reader goes through them; fuel stops writing `progress.eta` and `plannedPos` at the delivery of the recode. "Started"
    is `started.at`, never the presence of `progress`.
  - **The Edit mode merges into `route`**: replacing `route` dropped `procedures` and left stale `wind`; now `procedures` are kept while
    departure and arrival do not change, `wind` leaves the moved points, `via` / `awy` stay on the intact ones; maps is a writer of `route`
    and `level` in fuel's table.
  - **`lib/routing.js` moves to `frame/lib/routing.js`** (shared code; fuel imports it), with its bench, in the recode's commit.
  - **The newest rule wins** wherever the old texts disagreed: three chips always in the head (disabled, never hidden); the drawing alone at
    the default position, strip and notes when expanded, the armed "+" and the Edit help as notifications; the overlay column, the Layers
    content and the notes replace every leftover of the toolbar; the cut's legend is atmosphere's `sectionLegend`, one column; the highest
    airspace first; the 60 % / 14 px graph with two-line entries; only `onSettle` resizes MapLibre; three-line tooltip; the camera rule;
    the cut's departure time `started.at`, else `planned_at`, else now; `minHeight: 0` and the whole body; "Open Weather"; the frame's icons
    and `hidden`; aerodb's `state()` and its four texts; the LFQN merge of the VFR points; AAL relative; two positions in the landscape
    column; `ui.json` with layers per mode.
  - **Other decisions**: Terrarium tiles through `ctx.net` (never `fetch`); `formatLevel` with `ctx.airline.transitionFt`; GPS through
    `ctx.live.enable()`; "arrived" keeps route and trail, hides Follow, says "Arrived"; "diverted" marks the diversion aerodrome; the modes
    panel goes into `ctx.overlay`; bare / titled head switched only at `onChange` / `onSettle`; profile and cut keep their own height
    floors under a shared window; the Topo hillshade is CSS and the contour lines are canvas; `contours.js` is in `meta.lazy` (the
    "outlines kept ahead when MapLibre is not cached" claim is dropped: no API tells what the service worker holds); the cut's legend in
    one column; the hover bubble without SIV / FIR confirmed; "Aussi ici" does not repeat a type the name already starts with; no line on
    a mission map; a section "DOM contract"; addresses: only those in the code (`mission`, `map`, `tune`, `view`).
  - **Gate of the recode**: tests/v3 zone D (D8, D11, D14, P1, P2, P6 reworded; D30–D38 added: Edit mode, derived times, date line,
    synthetic mission fixture, plain background, device settings, Escape order, base-map names, module benches), P2 and P6, the benches,
    and behaviour parity measured against the current module (390 and 1280, five designs, day and night, every sheet content), every
    difference justified by a rule.
  - **Asked of other owners**: the frame (state `ctx.airline.transitionFt`, the `defaultPrevented` Escape rule, the shape of
    `progress.actual`, review of `current_flight.js`), atmosphere (document the `id` option of `drawSection`), fuel / Features SOG
    (`quote.legs`, maps as a writer, stop writing `eta` / `plannedPos`).
- **28 Oct 2026 — The SPEC approved, six amendments** (ergonomics session's review).
  - `weather.when` is no longer read (fuel stopped writing it, 5285bb3d8); the cut's departure is `started.at`, else `planned_at`,
    else now.
  - The weather is read through the frame's single weather layer `ctx.weather` (frame INTEGRATION § 14, cache only), not through
    atmosphere's store; the map writes nothing in `cache/weather/`. The recode codes the cut against § 14; until it is published that
    part waits, with no transition code.
  - The Layers content starts with the Complexity slider (the user: "J'avais demandé le slider de complexité en tout premier"), then
    the boxes, the flight selector last (rarely used); a mission map shows the selector alone.
  - In Edit mode the right column shows only Edit, Add, Undo, Recentre and the full screen: Edit the route, the mode and Follow do not
    apply while editing, and the column stays at five buttons.
  - The taxi time is fuel's `quote.taxiMin` (10 minutes without it).
  - The header's "?" opens the map's chapter for a fixed module without `help`; the module gives the paragraph of what is shown
    through `ctx.helpAnchor` (rule 16), anchors added in the four languages at the recode.
- **28 Oct 2026 — recoded from the specification (lot 1)** (the user's decision relayed by the ergonomics session: the V3 work
  of 24–27 Oct is a finished proof of concept; where it went back and forth, it is recoded from the specs). The 5,490-line
  `module.js` is replaced by a short `module.js` and fifteen files split by concern, plus two loaded on demand (`edit.js`, `tune.js`), none above
  60 KB, every function commented; the libraries (`render.js`, `profile.js`, `lib/map_base.js`, `lib/axis_window.js`,
  `lib/aero_symbols.js`, `lib/vertical_profile.js`, `contours.js`) are unchanged. Where the SPEC did not change a behaviour,
  the code of the proof of concept was kept, reorganised; what the lot 0 decisions changed was written new:
  - **times derived** (SPEC § 13): `frame/lib/current_flight.js` gains `isStarted`, `refTime`, `legTimes`, `etaOf`,
    `plannedPositionAt` (bench `frame/lib/test/current_flight.html`, 38 checks); the map no longer reads `progress.eta` nor
    `progress.plannedPos`; "started" is `started.at`; arrived and diverted have their note; the progress line's button calls
    `ctx.live.enable()`. The fallback without `quote.legs` takes the cruise from what is left of `quote.minutes` once climb and
    descent are counted (rather than one mean speed over the whole route): it ends on the quote's total, as D31 (f) asks.
    After the frame's review: longitudes by `frame/lib/geo.js`, the planned position along the great circle (a straight line in
    degrees was several NM off on an oceanic leg), `plannedPositionAt` null like `etaOf` for a flight not started whose
    arrival is past, `taxiMin` and `legs[].min` read only as numbers (bench: 38 checks);
  - **Edit mode** (§ 12): written by merging into `route` (procedures kept while their aerodrome is the route's departure or
    arrival, the moved point's wind and airway dropped, the others kept), the last gesture flushed at unmount; in the mode the
    right column keeps Edit, "+", Undo, Recentre and full screen;
  - **Layers** (§ 6.7): Complexity first, the boxes, "Around the route only" last of the boxes, the flight selector at the
    bottom; the content element is created at mount and laid in the sheet when opened;
  - **modes panel** in the frame's overlay layer (not in the map box);
  - **weather** (`weather.js`): the cut reads `ctx.weather.grid` (frame INTEGRATION § 14, frame lot 26) with `cacheOnly`,
    the model of the route's middle point by `ctx.weather.modelFor`, the departure at `started.at`, else `planned_at`, else
    now; `meta` no longer declares `cache/weather/`; atmosphere's renderer (`section.js`, `atmo.js` and what they import) is
    loaded at the first "Weather" (`meta.lazy`). The profile writes its `data-window` to the hundredth of a NM like the cut:
    two roundings of one window made D25 fail on v3 (141.45 read 141.4 on the cut, 141.5 on the profile);
  - **`lib/routing.js` → `frame/lib/routing.js`** with its bench (`frame/lib/test/routing.html`), fuel's import, F9;
  - `mission.js`: a role point keeps its role when it carries its own code (`routeTokens` found no ORIGIN for an origin "LFBD");
  - **no `fetch` in the module** (review of 28 Oct): the Terrarium tiles of the profile's relief and of the contour lines go
    through `ctx.net` — the bricks take a `load(url)` (`terrainSampler(z, load)`, `MapsContours.draw({ load })`) and call
    nothing themselves; `ctx.net` lets `s3.amazonaws.com/elevation-tiles-prod/` through (`DIRECT_PATHS` in `frame/app.js`, a
    path, not the whole host). The two self-fetches of the proof of concept are gone: the libraries' refetch at the service
    worker's takeover (they are in `meta.files`, which the frame keeps at installation) and the outlines fetched ahead when
    MapLibre was not cached (no measure behind it; the plain background still works offline once seen, `meta.lazy`);
  - **security review** (28 Oct): "Save for the airline" of the tuning page writes for every pilot, so it is refused by the
    module below the Full level (`ctx.level` ≥ 3, added to the module context in `frame/app.js`; the V3 frame has three levels,
    Full is 3), with a notification ×4; "Keep on this device" stays at every level (case D39). Without a trigram the Edit
    mode writes `pilot/ANON/`, the frame's rule shared with fuel: said in SPEC § 12, no code change.
  Gate: the D zone (D30–D38 new) and P2 / P6 pass on the phone and the screen in `standard`; parity measured against the
  proof of concept at 390 and 1280 px, five designs, day and night, profile, Layers, airspaces and expanded sheet: the same
  buttons, titles, chips, profile attributes, kept counts, notes and strip, except the Weather chip (above) and the order of
  Layers (§ 6.7).
- **28 Oct 2026 — lot 2: the chosen SID, STAR and approach, and the profile on the path "route + procedures"** (V3_SPECIFICATION
  § 10.20 and its two refinements; branch `v3-maps-proc`; the frame's `proceduresOf`, `loadProcedures`, `expandedPath`, `flownPath`
  and aerodb's `procedure(id)`, `runways(icao)` were already there). The old `drawProcedures` (which read `{ sid, star }` records
  with their points) is replaced by `procs.js`; SPEC § 5, § 8, § 12, § 13, INTEGRATION § 3 bis and § 4 say the result. Choices of
  the session, with their reasons:
  - **The route is drawn only between its consecutive path points.** Rather than drawing the route whole and the procedure over it
    (a SID that leaves the route's first leg would show two lines), `MapsRender.draw` takes `lines` (the polylines of the route's
    runs in the path); the route's markers and labels stay those of its points. A route point that a SID covers but the join did not
    keep (a point between the first and the join) keeps its marker without a line: rare, and it is the route's own point.
  - **Labels are reserved through a callback, not drawn by the core.** `MapsRender.draw` gains `reserve(placer)`, called right after
    the route's labels: the render core stays free of texts and of the flight's state, the screen's `procs.js` builds the labels
    (names, fix ids, constraints) and writes them after the core's drawing, so "after the route's labels" holds without changing the
    order of the rest.
  - **A direct is a dashed line, decided from the ids.** `expandedPath` does not say whether the SID joined the route on a common
    point; the map decides: the leg between a procedure point and a route point (neither the departure nor the arrival) is the
    procedure's own, solid, when the route point is one of the procedure's fixes, else a dashed direct. A joined point reached by the
    SID's transition is dashed too (transition).
  - **The course of a leg without a fix is drawn as given**, magnetic taken as true: over 2 NM a variation of a few degrees moves the
    end by a few tenths of a NM, and no variation model is in the suite; the stroke says "somewhere that way", the dashes lead on.
  - **Altitudes in the notation**: the feet alone up to the transition altitude included ("3000", "5000" when it is 5,000 ft, as
    the AIP writes it), "FL060" above it (review of 28 Oct: "FL050" at a 5,000 ft transition read as a level) — the airline's own
    `transitionFt` (5,000 ft by default), not the chart's; the transition level of a given aerodrome is not known to the map.
  - **The profile's own plan stays the fallback**, with no constraints fed to it (a constraint "at 3000" read as the new cruise level
    would hold the flight at 3000 ft): the steps are drawn on the profile from the points, the planned path comes from fuel's
    `profile.path`; a path that does not cover the cut to 3 NM or 3 % is stale and ignored.
  - **Level drag in Edit mode** finds its segment by projecting the route's points on the cut (the cut is longer than the route), no
    longer by scaling the route's cumulative distances.
  - **Edit mode no longer drops `route.procedures`** (the user's rule: the map never writes it): D30 expects it kept as it is, even
    for a side whose aerodrome is not the route's, which every reader ignores (`proceduresOf`).
  - **Not done here**: the Fuel side (rows, "Changer" target `#fuel?focus=`, `profile.path`, `quote.legs` with `origin`) is the fuel
    lot's; until it writes `profile.path` the profile draws its fallback, and a quote without `origin` gives times by the quote's
    total over the flown path.

## The Map's guards of untrusted input stand on the frame's (SOG-0468 (1), 19 Nov)

The survey found the cleaning of a text written six times with four rules (and a gap in `alts.js`). The frame now has `frame/lib/untrusted.js` (`clean`, `visible`, `idWord`, `plain`, `own`/`has`, `finite`, `bounded`). The Map's own sites move onto it WITHOUT changing a behaviour: `lib/safe_text.js` adds the two guards the Map reads with (`text(v, n)`: a string only, control characters and `<` `>` and format characters turned into blanks, folded, bounded; `inRange(v, lo, hi)`: a number in its bounds, never a conversion) on top of `clean` and `bounded`; `altn.js`, `find.js`, `lv.js` and `view_state.js` use them (`view_state`'s `own` becomes `has`: the key of a plain object). **Left as they are, said**: `alts.js` reads a number tolerantly (`Number.isFinite(+v)`: the document of Fuel may write « 5 ») — a different rule, kept where it is; its text cleaning lacks the format characters (a real gap: the next commit, with its own case, and Security reads it). Cases D259, D275, D271, D272, D279, D276, D278, D281, D241 replayed unchanged.

## The profile's route comes from the view, not from the file (SOG-0459, 19 Nov)

Security's remark on `pilotRoot` (a non-blocking limit): `vertical_profile.route` and `route_points`, which `mission.js` reads for its route tokens and its profile, are not in what `pilotView` filtered; a closed drawer's place named there came out as text and as a point. « Mission creation » gave the reader two fields, `profileRoute` (the text, hidden tokens and their /level removed, multi-word names too) and `profilePoints` (`id`, `name`, `lat`, `lon`, `alt_ft`); `pilotRoot` puts them in the file's `vertical_profile` before `MapsMission.parse`, so that the Map draws the route and the profile from the view (`name` only when the point has one, as `mission.js` prefers it; `alt_ft` only when finite). A file without `vertical_profile` stays without. The rule stays written once, in the reader. **The fixture of D263 had to change**: the reader now says that a drawer's zone is shown only with `zone_shown: true` (absent: hidden), so drawer B writes it. Cases D263 and D267.

## The loupe, second use: no listener left behind, and the field selects its last choice (SOG-0491, second refusal, 18 Nov)

Found by a case of two searches in a row. **First**: `open()` bound four listeners on the frame (`.mp-find`, an element that lives for the whole mounting) at every opening; the closing left them. At the second opening the old set — with the suggestion list of the first opening — ran first at each touch on a proposal, emptied the shared box (`close()`), and the new set found nothing to pick. Now an `AbortController` per opening passes its signal to the four listeners and `close()` aborts it. **Second**: after a choice the field holds « CODE — NAME »; a touch put the caret in it and the next typing was appended (« LFML — LFMT TESTLFML »: no proposal). The field now selects its text on focus and on a touch when a choice stands (typing replaces it, as in every search field), and a search takes the text before « — » (a text edited after a choice). Case D281 (red before, both ways).

## The loupe ranks an exact identifier first and asks every published zone for it (SOG-0491, refused at the test, 18 Nov)

The user searched « REN » and got everything but the VOR named REN. Two causes. (1) **Which zones**: `aerodb.find` reads the zones that are OPEN (loaded for the view or the route); on a flight over Iceland the zone of France is not open, so the VOR REN (`{ kind VOR, id REN, name RENNES }` in the base of 29 Oct) was never in the answer; `suggest` covers the aerodromes of all published zones, not the beacons. **Fix**: an identifier of 3 to 5 signs is also asked to `aerodb.coordsAll` (every published zone, one after the other until found, prefix zones first for a 4-letter code), at most 1.5 s of waiting, nothing for a text that is not an identifier (a scan of the 47 zones for a name that does not exist would be paid at every key). (2) **The order**: the sources were concatenated; the order is now fixed by a rank (0 the exact identifier, 1 an identifier that starts with the text, 2 a name or a word of a name that starts with it, 3 the rest), the same stable order inside a rank, and at equal rank aerodromes before beacons, points, VFR points, towns. The user's rule: exact first, then the starts of an identifier, then the names. **Not done, said to AeroDB (owner of `find`)**: `find` does not search the NAMES of beacons and points of the zones that are not open (« Rennes » finds the aerodrome through `suggest`, the VOR only by its identifier): an index of the names of beacons and points of all zones would give it. Case D278 (red before).

## The window of a zone is made of headings, not of labelled lines (SOG-0462, refused at the test, 18 Nov)

The first version wrote « label : text » on every line of the list fields: five hours made five « Horaires publiés : » lines, six remarks six « Conditions et remarques de l'AIP : ». **Now**: the header lines (name and type, limits, activation, the frank sentence), then HEADINGS in the order the user gave — nature of the hazard, authority and conditions of penetration (the unit and frequency, or the frequency or contact alone when the conditions line already names the authority), hours, remarks — each a label (bold) and its lines as a short list; three lines per heading are shown, the rest is folded under « n more » with its heading kept (one fold for the window, in the order of the headings); the source line stays last. The cut at seven lines (and its two extra lines for nature and authority) is replaced by this rule. The frank sentence and the activation stay in the header, so that twelve lines of hours never push them out (D131). AeroDB extracts the manager and the conditions from the remarks on its side: the window shows what the record carries. Cases D279 (red before), D131, D271, D272.

## The copy of the country outlines is deleted: Atmosphere goes through aerodb (SOG-0468 (3), 18 Nov)

`lib/outlines.js` (350 KB, generated by `tools/build_maps_outlines.py` from Natural Earth) was kept « until Atmosphere also goes through aerodb » (D81 said so): the Map read `aerodb.zoneOutlines()` (V3 Frame, `d6011f983`), Atmosphere still read the copy. Now `screen_map.js` calls `loadOutlines(ctx.aerodb)`, `map_base.loadOutlines` has no fallback (without aerodb it rejects, and the plain background stays the sea alone as before a read that fails), and the file, its builder and its four `meta.lazy` lines (Maps, Atmosphere, Data, Missions: one line each in the modules of the others, no other change to them) are deleted. **Offline**: `zoneOutlines` loads `shared/carto/aero_zones_geo.js` (the V2 library the frame reads; the service worker keeps it after its first read, as it kept `outlines.js`): the first plain background of a device that has never been online is the sea alone, as before for the Map. **Not shown**: the 350 KB is not a speed gain (parse 8 ms measured) but archive and cache size. Case E99 (red before).

## The small arrow of a segment without cartouche has no white edge (SOG-0492, the user, 18 Nov)

SOG-0461 gave the small arrow (the one a one-way segment keeps when it has no cartouche, from zoom 9) a white edge, by symmetry with the point of the cartouche. The user: the arrow has a white edge that the cartouche does not have — remove it. Done: the small arrow is stroked no more (the colour of the airway alone, at .9); the white line of the cartouche's point (between the point and the body, « coup de couteau ») is unchanged and was validated. Readable on light and dark backgrounds: the airway's blue/violet hue on the map's own background, as the stroke it ends. Case D264 (the small arrow has no stroke: red before), D273 (capture).

## The reasons of a proposed alternate: the Map follows Fuel's closed list (SOG-0494, 18 Nov)

`WHY` of `altn.js` is the closed list of Fuel's `why`, in its order: `rwy-unread`, `aids-unread`, `aids-visual`, `wx-ifr`, `wx-unread` (the first two added by SOG-0494; `aids-unread` and `aids-visual` never come together; any of the first two makes the state `warn`). The words are Fuel's own (`TX.altnPropWhy`: « piste non vérifiée », « moyens non vérifiés », and the German « Navigationshilfen nicht geprüft », the Spanish « pista / medios no comprobados »), taken word for word so that Fuel and the Map say the same. An unknown reason is dropped, as before. **A tester's exception** found on the way: `llAt` (tips.js) computed the position under a tap on the plain background from `S.fit`, unset before any frame (no flight): `MapsRender.mercator` read `.w` of undefined; it now gives null and the tap does nothing (D274, red before).

## The loupe: one field over what the base already knows (SOG-0491, 18 Nov)

The user validated the mock-up (the ergonomist's relay, 18 Nov). **Reused, nothing new in the base**: `aerodb.find(text, 12)` (aerodromes, navaids, RNAV points, VRP of the open zones, towns), `aerodb.suggest(text, { n: 6 })` (the aerodromes of ALL published zones: a code, a name, a word of a name, so that an aerodrome of another State is found even when its zone is not open), and `frame/lib/suggest_list.js` for the list; the choice is the Map's own: `map.easeTo` (nearest copy of the world, zoom 9 to 11 or the current one if higher; the plain background frames around the place), a red mark drawn on the overlay (`S.find.pin`), « Fiche du terrain » = `pinAd` (the same sheet as a tap on the aerodrome), « Ajouter à la route » = `addPlace` of `edit.js` (the same insertion as a finger-added point, nothing when the place is already there, only with a flight and not on a mission map). Names come from the base (external): cleaned of control and format characters and `<` `>`, escaped. **Decided**: a second loupe would have sat beside the Ground search button (also a magnifier, hidden unless the view shows the departure or the arrival): that one takes the `list` icon (it opens a list of taxiways, stands and holding points); the manual says so. The field closes with Escape or the cross, and the mark goes with it; the camera stays the user's (`userMoved`). **Not done**: airspaces (« R 12 », « Mont-Saint-Michel »): `find` does not search them; AeroDB would index the names of the zones (the usual name `uname` and the code); the mock-up said it, the relay cut that line from the list. Case D276 (captures 390 / 1280).

## Loops bounded by the data: a hardening, not a fix (18 Nov)

Four loops took their bound from the data: the distance marks (`for nm < total`), the graticule values, the altitude grid of the profile (`for a <= top`) and the distance ticks of a window. A total or a top that is infinite (or astronomically large) would loop for ever (a hang) or for minutes (a very large finite value): the user's Pilot page showed finished long tasks of 213, 435 and 203 s. **What is NOT shown**: that this was the cause. A reproduction on the exact stored flight (EGGW to LQSA, two points, FL350, `tocNm` 163.9, `todNm` 105, empty `path`) gives a profile built in 11 ms, drawn in 2 ms, 17 marks in 0 ms, and no long task in the Map of the bench; the freeze did not come back after the launcher was restarted. So these bounds are a **hardening**: a total, a top or a window that is infinite or over 1e6 (the world's circumference is 11 000 NM) draws no marks, no grid, no ticks, and the marks are at most 5 000. Case D277.

## The window of a zone shows the fields AeroDB carries, as published (SOG-0462, 18 Nov)

`spaceCardHtml` (the sheet of SOG-0163) gains, from the AeroDB contract (INTEGRATION « Zones R / D / P » and « ENR 5.1 »): `uname` beside the code **as published** (upper case, « MONT SAINT MICHEL »: re-casing would break acronyms and « DE » / « DU »; the contract's « Mont-Saint-Michel » is the usual-name idea, not a re-casing), `nat` under « Nature du danger » (after the activation, before the frank sentence and the hours), `auth` under « Organisme et conditions de pénétration » (after the hours), `ed` with the source (« texte du cycle … »), `src` openaip as « openAIP, communautaire ». The SIA texts are French then English in one cell: shown whole, never split or translated (800 signs at most). **External texts**: cleaned (control characters, `<`, `>` and the invisible format characters `\p{Cf}` become spaces: the same hole `alts.js` still has) then escaped. **The seven lines**: the sheet shows seven lines then « n more »; `nat` and `auth` each add a line to that count, so that they never push the hours into « n more » (D131 unchanged). **Not done**: `act` / `info` already shown as before; the zones' `rem` keep their 400-sign cut (the contract says 400 for lists). **Retouches of the reading (the relay, 18 Nov)**: the line « published hours: not carried by this database » (for an R, D, TSA or TRA without hours) is removed — a field the record does not carry writes no line; the frank sentence already says the real activity is not known; the authority is not said twice: when the conditions line (`auth`) names the `admin`, the unit line keeps only the `info` (« Fréquence ou contact »: `info` is a frequency, a contact or hours depending on the source). Cases D271 (the fields; escaping; absent fields write nothing; no hours line; the authority said once), D272 (captures 390 and 1280).

## The Map's vertical profile is opened to other modules by a loader and one call, not copied (SOG-0464, 18 Nov)

The workshop of missions wants the profile under its map (« le relief est important dans la définition du trajet »), and the user's rule is reuse. The profile is a pair of classic scripts (`SiaProfile`, `MapsProfile`) that the Map loads in `screen.js` (`loadLibs`, with everything else of the screen). **Chosen**: a small ES module `lib/profile_embed.js` with its own loader of the four scripts it needs (`SiaAero`, `MapsRender`, `SiaProfile`, `MapsProfile`: the order matters, `MapsRender` gives the rhumb-line distances so that the length matches the Map's) and one call, `drawProfile(canvas, points, { load, levelFt })`; the Map is not changed (it keeps `loadLibs`; its profile cases replayed). **Not done**: airspaces, airways, obstacles and MORA on the embedded profile (the workshop asks for the relief; they would need the Map's data layer); the colours are the profile's own (a white card, as the Map's), not design tokens; no cursor, no window. The relief is read through the caller's `load` (no `fetch`, no host added); offline `build` is made without elevation and the result says `terrain: false` — the caller says it.
## NAT tracks: a coordinate is a number, and the flight seen from the tracks is memoised (SOG-0470, Sécurisation, 18 Nov)

`cleanNat` filtered points with `Number.isFinite(+p.lat)`: `+null`, `+''` and `+[]` are 0, so a `null` coordinate became a point on (0, 0) (the file of the network is untrusted input). It now requires `typeof === 'number'` (finite, within bounds): a numeric text such as `'50'` is dropped too — the published files carry numbers; a genuine (0, 0) number stays. `natFlightOf` returned a new object at every drawing whose samples (a path sampled every 25 NM with its times) were rebuilt each time `at` or `follows` was asked: it now returns the same object while the route points, the flown path, the flight, the calculated departure, the rejected routes, the mission and the **minute** are the same (the estimated times move with the clock, so the memo is cut at the minute: a started flight's ETAs are never more than a minute old). Case D269 (red before).

## The aerodrome procedures layer (28 Oct 2026, V3_SPECIFICATION § 10.22)

SPEC § 6.11, INTEGRATION § 3 ter. Choices of the session, with their reasons:
- **No event between modules** (decision of the ergonomics session, 28 Oct, replacing a first brief with `fuel-procedures` and
  `fuel-procedures-ask`): the map lights the layer by itself from what it already reads, the choice of procedures
  (`proceduresOf(flight)`) and the coverage of the two aerodromes. A contract between two modules would have been one more thing
  to keep in step; the rule is the map's, readable in one function (`covAuto`). "Nothing chosen" is `{}` and absent fields; `null` is
  "none", a choice, so it does not light.
- **The user's touch wins, for the page's life.** The stored state of the box stays "off" by default and the automatic state is laid
  over it, never written. Once the user touches the box, only the box decides until reload (not stored, not per mode), so the
  automatic lighting cannot fight a gesture. "Reset all" is not a touch: it restores the defaults, and the automatic lighting, if it
  was not switched off by a touch, stays on.
- **The box displays what is shown.** A box unticked while the layer is lit by itself would be a lie; ticked, it can be unticked, which
  is the touch above. The stored value is not changed by displaying it.
- **The pins are recoloured, not ringed.** The symbols already carry the aerodrome's class in their shape and fill (open to public
  traffic, restricted, State in red); a halo or ring would add a mark to every aerodrome and fight the labels. The colour replaces
  the blue (or the State red, while the layer is on: the level is the question then). Colours are the design's `--sog-ok` /
  `--sog-warn` / `--sog-err`, which the drawing context already keeps readable at night. The copy of `aero_symbols.js` diverges by
  two lines (`ad.cov`), noted where it diverges. Colour alone does not carry the meaning: the legend and the card say it in words.
- **Requests: visible aerodromes only, one batch per drawing, stale while refreshing.** `coverage` is cheap, but a world map has
  thousands of aerodromes in the data area; only those inside the frame (and drawn: public, or the close view) are asked. When
  aerodb says the coverage changed, the old answers stay on screen until the new ones arrive (no blinking, no flash of the usual
  colours), and a late batch from before the change is dropped.
- **The card line is always there** when `aerodb.coverage` exists, whether or not the layer is shown: the card is a detail view,
  and "why is this one orange" is asked there.
- **Not on mission maps** (their Layers content is the selector only), and not without a flight for the automatic lighting.
- **A new file, `coverage.js`**: `render.js` is already past the 60 KB of SPEC § 1; it only takes the drawing of the colour
  (`coverPins`, `cov` in `MapsRender.draw`); the requests, the rule, the legend rows and the card line are in `coverage.js`.

## Choosing on the map: one pane, the selection kept, one trip back (V3 § 10.30, 30 Oct 2026)

- **The whole side in one pane, one scrolling surface.** The first group tests found the one-family-per-trip mode "not
  convincing": the pane now lists the runway, the SID or the STAR and the approach together. § 10.30 first asked for "≤ 7 rows
  then scroll inside the group" and "never two scrollbars": a group scrolling inside a sheet that scrolls is the double scrollbar
  the user reported. Decided with the ergonomics session: the sheet is the only surface that scrolls; a group shows "Aucune" and
  six rows, the rest folded under "N more…" which unfolds it in place.
- **Selection in the pane, written by Fuel once.** A tap sets the family's choice in the mode's local state and leaves it drawn;
  closing returns every family touched in one `location.replace`, keys `rwy`, `sid`, `star`, `app`, `apptrans` (lower case, no
  key for SID / STAR transitions: Fuel's model has none). A key absent means "untouched", `none` means "Aucune": Fuel can tell
  "keep" from "remove". The Map still never writes; one writer, one write, one address.
- **Corrections offered, never imposed.** A procedure serving one runway sets it only when none is in force; otherwise one line
  under the group and one tap. Which line depends on what changed last: the procedure ("sert la 25 — Passer en 25") or the
  runway ("ne sert pas la 07 — Choisir OKRIX5B", the first of the group by its order). The rules are `runwayOf` / `firstServing`
  in `frame/lib/procedures.js`, shared with Fuel.
- **Wind from the METAR the suite already has**, read from the frame's cache (`cacheOnly`): the pane never asks the network; no
  METAR, a variable wind or a runway without a bearing gives no line. Arrows: ↑ head, ↓ tail (orange above 5 kt), ← from the
  left, → from the right (where the wind comes from: `wind.label`, the one text rule Fuel prints too), the numbers in the row's
  tooltip.
- **Second reading (30 Oct, after af261d3e3): compatible only, folded the rest, three taps in any order.** The user wanted to
  see only what fits and to change easily: each group shows the rows compatible with the choice in force (`compatible` of
  `frame/lib/procedures.js`, shared with Fuel), the rest behind one thin "N more · All" line that unfolds it marked ⚠ —
  shown, never forbidden. A STAR / SID family (ABLI4L, ABLI4R) is one row with runway tags; chosen before its runway it waits
  (`pend`) and the runway resolves it, so no record is guessed. The summary at the top uses `summaryOf`, the same text Fuel
  writes in its side's title. Rows are 36 px with no gap: the frame's buttons ask 44 px, the pane's rows set `min-height: 0`
  (the rows are contiguous, each one its own target).
- **The runway as a 24 px threshold vector, from the airline's zoom (fourth reading, 30 Oct).** The full-length arrow of § 10.24
  was found "not convincing" at LFPO and hidden by its own label: it is replaced, on the general Map and in the choose mode, by a
  screen-sized vector from each threshold with the designator behind the threshold. The zoom from which it appears is an
  airline setting (`runwayZoom` in `airline/map_profiles.json`, written by Settings › Administration): the thresholds page's
  `procRwy` went with the arrow. In the choose mode the airway boxes, painted over the route on the general Map, now go under the
  dim veil, so nothing of the base covers the choice.
- **Panning: the drawn image follows the gesture, the full drawing waits for rest (30 Oct, "déplacement de carte sur la région
  de Paris : très saccadé (2 fps ?)").** Every MapLibre `move` event drew the whole overlay: each airspace ring re-projected
  point by point (`fromLngLat`, `coordinatePoint`, `ringPath`, `screenBox`), every label measured and placed again, several
  times per frame (MapLibre fires more than one `move` per pointer step). Now, during a gesture (`S.moving`, set by `moving()`),
  the last full image is copied where its two geographic corners now are (`follow`: one `drawImage`, pan and zoom), and every
  other drawing request (a hover, a reading that lands) waits; the full drawing comes at rest — `moveend`, or 150 ms without
  movement — once (`settle`, one `requestAnimationFrame`). Also, the themed context's proxy bound a new function at every
  method access; the bound methods are now kept per name.
  Measured on a synthetic dense base (2 000 aerodromes, 600 airspaces of 41 points, all frozen as on the device; Paris,
  zoom ≈ 9.5, VFR mode, complexity +2; a 20-step mouse drag, Chromium, this machine): **before**, 51 full drawings during the
  drag, 8 ms each on average, 12 ms at worst (the user's real base is far denser: "2 fps"); **after**, no full drawing during
  the drag, 20 copies of 0.2 ms at worst, then one full drawing at rest (14–19 ms). Case D68 holds the rule (no full drawing
  during a 20-image drag, under 16 ms of work per image).
- **One label per airway segment, one collision pass by priority (30 Oct, « toujours ce recouvrement »).** The leg towards Le
  Blanc showed "22" and "F065" several times along it: the corridor reads airways box by box, and the same segment came back as
  distinct objects (frozen copies); `drawAirways` labelled each, the second one finding the middle taken and sliding further
  along the line. Segments are now keyed by route and ends; distance and level share one line; a segment shorter than its label
  gets none; the longer segments are placed first. The placer was already one pass per drawing, but in the wrong order: the
  route's labels reserved before the procedures', and the towns before everything painted. The order is now the priority of
  § 10.30 (screen, route, airway boxes, aerodromes, navaids and fixes, the rest), the towns placed at their own painting.
- **Third reading (30 Oct): what is looked at goes on top.** The STARs covered each other: the highlighted procedure is now
  drawn last with its own label (its full name), the others below in a fixed order (⌛, ⚠, compatible, chosen); the labels are
  one per family and point ("NIMER 9"), small and faded, never one per procedure of a family, and a label without room is
  dropped rather than overlapping. Hover follows the pointer across every family (the user: "survoler une STAR ne surligne
  plus : pas intuitif"). The wind's colour comes from `wind.severity` and its arrows from `wind.label` (where it blows, runway
  upward), Fuel's rules, so the two screens print the same thing.

## Choosing on the map: the frame (usage walk of 30 Oct 2026, point 3)

The real LFPO holds 95 STARs whose entries reach 100 NM and more: framing every point gave zoom 7, the aerodrome's traces
tiny. The frame is now the aerodrome, its runways and the points of the procedures that suit the current choice
(`viewOf().ok`: on the route first, then the other compatible ones) within `FRAME_NM` = 40 NM of the aerodrome, plus the
chosen procedures whole. 40 NM holds a terminal area and the initial approach segments; the entries beyond stay out.
A pick whose procedure leaves the view widens it to that procedure alone (`widenTo`: the view's corners plus its points);
the view never shrinks by itself and hover never moves it (only a tap). Noreg D73.

## Choosing on the map: a direct route ranks by heading (usage walk of 30 Oct 2026, point 4)

On "LFBO LFPO" (no point, no airway) every SID was "exit X" — its own name again — and nothing said which way it went: the walk
took AMOLO 7A, east, for Paris. A route of two points now silences the "towards your route" axis; `towards()` gives each SID
(STAR) `dir = { deg, off }`: `off` the angle between the bearing from the aerodrome to its exit (entry) and the great circle to
the other aerodrome, `deg` the way flown (the exit's bearing; the entry's reversed). The compatible rows sort by `off`; "Towards
LFPO" heads them when rows within `TOWARD_DEG` = 60° are followed by others; an arrow `↑` rotated by `deg` on each row (north up,
like the map). With points on the route the axis keeps its "exit X" marks: they say which rows leave the route. Noreg D74.

## "Around the flight only" made explicit; the same density on both sides (user, 30 Oct 2026)

Reported: at zoom ≈ 7.5 on a flight from LFBO, Spain's airways and TMAs near the route were drawn, nothing away from it,
"même en augmentant la complexité : il faut zoomer". Cause: the box "Around the route only", ticked in IFR and last of
the Layers list, read airspaces and airways along the route's corridor in every view under 300 px per degree — a
geographic filter nobody saw. Decided with the user: the box stays, ticked by default, but heads Layers ("Around the
flight only (faster)", "otherwise the whole view"), the pane title ends "· around the flight" while it is ticked and the
"i" chip says nothing is read outside the corridor (never a silent blank). Unticked, the whole view is read and only
complexity filters (by class and size, never by place) — except a view wider than `WIDE_NM` = 600 NM, where the corridor
(10 NM) is imposed and the chip says so (`corridorFor` returns the corridor's NM, 0 for the whole view; `S.data.corridor`
keeps it). Never on a mission map.

Same style on both sides of a border: the style is already by class (`cls`) and type, never by zone (checked on the
published fr and es bases: TMA D blue on both sides, Spain's TMA A red as France's). The difference was the name: Spain's
base names carry their type ("TMA BARCELONA AREA 1"), drawn "TMA TMA BARCELONA AREA 1" on the map and
"TMA BARCELONA AREA 1" against "TOULOUSE 1" on the profile; the type is now written once (`bareName` in
`lib/aero_symbols.js`, `typed` in `render_airspace.js`, the profile's band labels).

Measured (real fr + es bases, LFBO → LEBL FL260, view -1.6..5.4 / 40.9..44.6 at 1280 × 900, zoom 6.2, auto, complexity
+2; 8 full draws at rest, quiet machine): before (e315c2e0b), around the flight 3 airspaces · 76 airways, 4.8–6.3 ms; whole
view 128 airspaces (69 fr, 59 es) · 748 airways, 12.7–15.6 ms. After: around the flight 3.3–4.7 ms; whole view 10.2–13.8
ms. Both under 16 ms (§ 10.30): no geometry cache needed for this. Noreg D75 (and D64: `corridor` is now a number).

## A light drawing while panning (user, 30 Oct 2026: « un intermédiaire ? »)

The kept image alone (c9238c050) made panning fluid but the map was frozen until rest. Now, during a gesture, a light drawing
at most every `LIGHT_MS` = 120 ms (requestAnimationFrame, synchronous: never two in flight) replaces the copy: airspaces
(stroke only, the colour rule of the full drawing), airways, route, aerodromes as 5 px squares; no label, no collision pass,
no runway vector, no cartouche (`light.js`). Its paths are Path2D in Mercator pixels at zoom 10, relative to a reference
point, built once per set of lists from the last full drawing (`S.lightSrc`; the arrays of `byZoom`) and placed by one
transform (`2^(zoom − 10)`, the reference projected by MapLibre): unlike a cache per zoom, they also hold through a
pinch. Between two light drawings the last image is copied as before. A light drawing over `LIGHT_MAX_MS` = 8 ms on this
base gives the rest of the gesture back to the copy alone. Not on a mission map nor in the choose mode (no `lightSrc`).

Measured (real fr base, Paris, zoom 8.2, 1280 × 900, a 30-step drag of ~1 s, three gestures each): before (422ed8b3f), 30
copies ≤ 0.2 ms, nothing redrawn; after, auto (114 airspaces, 71 aerodromes): 8 light drawings of 0.1–0.4 ms, paths 0.8–1.6
ms once per gesture, 22 copies ≤ 0.2 ms, no full drawing during; vfr (97–164 airspaces, 73–123 aerodromes): 8–9 light
drawings of 0.1–0.5 ms, paths 0.7–1.9 ms. Dense test base (D68, 600 airspaces of 41 points, 2 000 aerodromes): under 8 ms.
The work measured is the CPU's (stroking a Path2D is queued to the GPU). Noreg D68 extended.

## The plain background from aerodb; meta.files complete (30 Oct 2026)

V3 Frame exposes the zones' outlines (`aerodb.zoneOutlines()`, d6011f983, asked by Settings for the Data module): the Map's
plain background reads them through `map_base.loadOutlines(aerodb)` and no longer loads its copy `lib/outlines.js`, which stays
for Atmosphere only (it calls `loadOutlines()` without aerodb; its rewrite by the cloud session is pending, nothing else is
touched there) and goes when Atmosphere moves too, with `tools/build_maps_outlines.py`. I26 (V3 Frame): `meta.files` now holds
the whole import chain — the Map's `light.js`, `frame/lib/wind.js`, `metar.js`, `weather_store.js`; Atmosphere's
`frame/lib/weather_store.js` (its one line). Noreg D81.

## Inventaire du 30/10 : à refondre

Read-only inventory (BUGS SOG, 30 Oct, for the user's challenge "supprimer les faire et défaire vers un point documenté, éviter le
code mort et les empilages"), from 28 Oct to 1ad1b897b. Per zone: what was done then undone or replaced, what is left doubled or
dead, the target in one sentence. Nothing is changed by this section.

**1. Choose mode** (`choose.js`). 5b713f77e one family per trip (`pickFamily`, `chTitle`, runway chips, full-length arrows) →
afdb5db1f one scroll surface → af261d3e3 three families, local selection, one return → 43df712ef second reading (compatible
only, family rows, summary) → 1f23b7d73 third reading (draw order, family labels, severity, table of contents) → 8ba329f66
approaches as the SIA publishes them → 1ad1b897b "towards your route". Undone on the way: the one-family trip, the chips, the
"sans nom" rows, the local `isDoubt` copy, `chMore`. Left: the mode's state has nine fields with overlapping roles (`sel`, `pend`,
`more`, `focus`, `last`, `hl`, `items`, `view`, `hits`); `C.view` is recomputed in three places (`refresh`, the fold toggle,
`setHl`); `itemsOf` mutates rows after the fact (`why`, `off` set in `viewOf`); two exits (`chooseExit` for the card,
`chooseFinish`). D60 was rewritten four times and the fixtures `_CH_FILE`, `_CH2_FILE`, `_CH3_FILE` overlap.
Target: one pure function `paneModel(records, side, sel, route)` → groups, rows, folds, summary, corrections (bench without a
browser, in `frame/lib` beside `procedures.js`), `choose.js` keeping only `{ sel, pend, open, hl }` and rendering.
Done (R-M1 a and b, 30 Oct): the pane's meaning is `paneModel(input, state)` of `frame/lib/pane_model.js` with its reducers
(bench `pane_model.html`, D82); `choose.js` keeps `S.choose = { side, icao, fromCard, ready, input, state, model, hits }`,
`setState` recomputes the model only when `sel`, `pend` or `open` change (the highlight does not), and renders the pane and the
map's layout from it (labels, marks, the correction line, the sub-heading and the summary are codes written with `TX.ch*`);
the frame comes from `model.frame`. Done (R-M1 c): one exit, `chooseClose()` (Done, ✕, Escape) — the keys of `state.sel` through
`paneReturn` and `location.replace`, or, opened from the aerodrome card with nothing chosen, back to the flight without a reload;
`chooseExit`, `chooseReturn` and `chooseFinish` are gone. 1 108 → 808 lines; the cases of the safety net unchanged, the four that read the internal
state (D60, D66 via `_CH_LAYOUT`, D62, D70, D77) read `state.sel` / `model.focus` / `model.groups`.

**2. Labels and the collision pass** (`render.js`, `render_airspace.js`, `procs.js`, `choose.js`, `aero_symbols.js`).
ab37f44dd airway box over the route → e14a078af procedure labels painted last → 19cb208b3 one layer list → 24197a867 one label
per airway segment, priority order → 20233a006 airway boxes under the dim veil (a `splice` of the layer list) → b6b2043e6 runway
numbers inside the points layer. Left: the priority is implicit (reserve phase vs paint phase, layer order, one `splice`, the
towns moved to their paint); each part places its own labels with its own sliding rule; `many()` still deduplicates by object
identity, which frozen copies defeat, so the airway dedup lives in `drawAirways` instead of at the source.
Target: every layer declares its labels `{ box(es) along an anchor, priority }`, one pass sorts them by priority and places them
(slide along the anchor, else hide); `many()` deduplicates by a key per kind.
Done (R-M2 b, 30 Oct): every place of a label is a request `{ layer, rank, key, anchor, boxes, paint, force }` through one
function, `SiaAero.ask(pl, req)` (also `MapsRender.kit.ask`): the aerodromes' codes, the navaids' boxes, the obstacles'
heights, the airspaces' names, the airway fixes, VRP, towns, mission zones and points, the graticule, MORA, the airway boxes and
track degrees, AAR, NAT, the route's labels, ETA and NM marks, the procedures' labels (`place`), the runway numbers and the
choose mode's aerodrome code — no `pl.take` / `pl.add` left in the Map (the studio's `drawSites` keeps its own symbol placer).
Placed at the call, in today's order: the canvas of six real scenes hashes the same before (3e65a0465) and after — LFBO with
AMOLO 7A, the choose mode at LFBO, the low airways at Toulouse (17 boxes) and Paris (10), VFR close in at Paris (62 VRP, 400
towns, 40 obstacles) and Toulouse. `many()` keeps one answer per `keyOf`: the SIA's airspace `key` is not unique (74 keys in the
French base, « LF600 » a SUR and a PRN), so an airspace is keyed by type, key, name, limits and first point (no duplicate in the
fr, es, de and gb bases) — the first try, the key alone, dropped one airspace at Paris and the hash said so. `drawAirways` keeps
its own deduplication for the lists that do not come from `many()` (D67 feeds one directly), with the same key. Colours: the
`--sog-map-*` tokens go to the canvas only (an invalid string is ignored there) and pass `CSS.supports('color', …)` with the hex
fallback; the day one of them or any theme colour enters HTML (`style="--c:…"`), it goes through `K.cssColor` with a hex fallback
(Securisation's review of 3e65a0465). Noreg D84.
Done (R-M2 c, 30 Oct): one collision pass, `SiaAero.pass(ctx, run, rankOf)`. The drawing is played twice: a mute round (a context
whose methods do nothing and whose `measureText` measures; the layers that only stroke are skipped) lists every request and every
symbol reservation; they are placed by the closed list (`RANK` of `render.js`: aerodrome symbols, aerodrome name, runway numbers,
navaid symbols, navaid boxes, procedures, route, then airways, AAR / NAT, fixes, VRP, obstacles, airspaces, MORA, graticule,
towns, mission zones), one box per key (a navaid, fix or VRP that is a route point is written once, by its own box), a request
whose `parent` was left out is left out (an airway's true tracks); the painting round replays the drawing, each request finding
its decision. Why two rounds rather than requests collected in one: the layers paint their shapes and labels interleaved (the
route over the airway boxes, the dim veil between the map and the screen's traces, the boxes over the route), and that order is
the picture; the mute round keeps it whole. TOC / TOD left `drawPlanOnMap` for the pass (their names a request of rank route,
sliding along the trace by `MapsProfile.posAt`), the ETA slides along the point's legs, the profile goes through the same pass
with `PROFILE_RANK` (TOC / TOD, constraints, levels, airspaces, obstacles, airway points; `geo.taken` is gone, `geo.placer`
replaces it). An airway segment shorter than its box no longer reserves a place it does not write.
Winners that changed (each is the list's rule, SPEC § 3): beacons over procedure names and route labels (LFBO: « (D) TBS 110.7 »
now written, « RW14R » slides left of it); airway fixes and VRP over obstacle heights (Paris VFR: BH4, BH5, BH6, IH1, WH5, PDB
written, five heights left out, four more towns placed); the route's labels now avoid the beacons' symbols and the aerodromes'
names; in the profile a constraint wins over a level, an airspace's name and an obstacle (it used to give way to them). Of the
suite's cases one only was adapted: D80 (the constraint gave way to the spaces, levels and TOC / TOD; now TOC / TOD only come
before it). New case D85: LFBO with its real positions (thresholds 14L / 14R / 32L / 32R, the ILS DMEs TD, TBS, TBN, VOR TOU,
SID AMOLO 7A of 14R): the four numbers, the four boxes, the procedure's name beside them, no two placed labels overlapping.
Measured at rest on the real fr base, old (87748d47a) and new served side by side and drawn alternately (24 drawings per view,
1280 × 900, complexity +2), median / worst in ms — auto: Paris z9 4.8 / 6.2 → 5.3 / 6.7, z10 4.2 / 5.1 → 4.8 / 5.3, z11 3.8 /
5.2 → 3.8 / 4.3, Toulouse z9 3.9 / 4.8 → 4.2 / 5.5, z10 3.8 / 4.3 → 4.1 / 7.2, z11 3.2 / 3.8 → 3.5 / 5.0; VFR: Paris z9 8.8 /
10.1 → 11.3 / 13.6, z10 6.7 / 7.3 → 8.3 / 8.9, z11 5.5 / 6.3 → 6.4 / 6.9, Toulouse z9 6.3 / 6.8 → 7.6 / 7.9, z10 4.7 / 5.0 →
5.3 / 6.1, z11 4.3 / 4.8 → 4.8 / 5.3 — under the 16 ms budget everywhere; the mute round costs 1 to 3.5 ms (748 requests at Paris
VFR z9), the placement under 1 ms. The profile: 1.8 → 3.2 ms (Toulouse). The first try shared one measuring canvas between the
map's and the profile's mute contexts, each remembering its own font: widths came out wrong, and every box the painting round
looked for was a different one (the beacons vanished); the font set on that canvas is now one variable.

**3. Panning** (`draw.js`, `screen.js`). c9238c050: `moving` / `follow` / `settle` / `request` / `schedule` and `S.moving` — four
entry points into drawing; `keepFrame` copies the canvas after every full drawing (≈ 1.2 ms on the real base) even when nothing
moves. Target: one scheduler with three states (draw, follow, rest), the image kept only at `movestart`.
Done (R-M3, 30 Oct, with the light drawing of c3eed56db): one scheduler `sched` in three states (`rest`, `move`, `settle`) and
one slot of `requestAnimationFrame` (`tick(kind)`, a full request outranking a move); `moving` / `settle` / `schedule` are its
entries, `request` and `S.moving` / `S.lightOn` are gone. A full drawing only notes its two corners (`markFrame`); the bitmap
is copied at the first move of a gesture and after each light drawing (`copyFrame`), no longer after every full drawing at
rest (≈ 1.2 ms saved per drawing on the real base). Measured on the real Paris base (zoom 8.2, a 30-step drag): light
drawings 0.2–0.5 ms, copies ≤ 0.6 ms, no full drawing during the gesture — as before.

**4. Runways** (`procs.js`, `data.js`, `draw.js`). 949f7cbd7 full-length arrow of the chosen runway (§ 10.24, `procRwy`
threshold) → the choose mode's arrows (agent) → 20233a006 24 px threshold vector from `runwayZoom` (`procRwy` removed) →
b6b2043e6 every aerodrome's runways. Left: two caches for one thing — `S.rwys` (departure and arrival, read in `loadProcs`)
and `S.adRwys` (the others, asked from the previous drawing's `S.adHits`, one frame late); the default 11 written three times
(`readSettings`, `RWY_ZOOM`, `?? 11` in `draw.js`); `arrowOf(…, side, …)` keeps a `side` the vector no longer uses; `gcNmPlain`
is dead; `magVarOf` scans the aerodromes at each call.
Target: one store `S.runways` (Map icao → records, departure and arrival included) filled by one request path, `runwayZoom`
read once with its default in `readSettings`.
Done (R-M4, 30 Oct): `S.runways` filled by `wantRunways(icaos)` alone (the flight's two aerodromes from `loadProcs`, the drawn
ones from `wantDrawnRunways`); `RUNWAY_ZOOM` in `data.js` is the only default; `arrowOf(toC, rw, list, magVar, col)` (the
departure's and arrival's vectors tagged by `runwayArrows`); `gcNmPlain`, `oppositeId` and `runwayBearing` removed for
`runwayAxis` of `frame/lib/wind.js` (R-F1), the same rule — its one addition, the number × 10 + `magVar` for a runway with
neither `true`, opposite threshold nor `qfu`, never reaches a vector (such a runway has no position) and gives the choose
mode's wind line its bearing, as Fuel does; `magVarOf` indexes the aerodromes once per reading.

**5. Labels of procedures** (`procs.js` `layout` / `drawLabels`, `choose.js` `L.top`, `render_airspace.js` airway boxes). Three
drawers of boxed labels with their own fonts, paddings and line heights (`LINE_H`, `LINE_SM`); `procLabel` per procedure outside
the mode, `cartText` per family inside; `drawLines` exported from `procs.js` for the first choose mode, used nowhere else.
Target: one boxed-label primitive in the render kit (text runs, hue, full / faded), used by the three.
Done (R-M5 a, 30 Oct): `MapsRender.cartouche(ctx, r, o)` in the render kit draws the three — `procs.js drawLines` (no frame, a
halo, underlined / overlined runs), `choose.js L.top` (fill, frame, swatch, chosen band, ⌛ ⚠), the airway boxes of
`render_airspace.js` (turned, filled, the line below) — each with its own metrics, so nothing moves: the canvas of four real
scenes (LFBO with AMOLO 7A chosen, the choose mode at LFBO, the low-airway map at Toulouse with 17 boxes and at Paris with 10)
hashes the same before (e70eacb38) and after. `PALETTE.sid / star / app` read `--sog-map-*` through `tokens()` (at mount and at
each change of theme), the hex values a fallback. Noreg D83.

**6. Flown trail** (`flight_time.js`). a158edbe5 trail read from `progress.actual.trail` → f7bad9970 bounds and `TRAIL_MAX`
slice → 0bbe7ebbb (V3 Frame) device-local `ctx.live.trail()`. Left: the Map still merges the frame's trail with its own
positions (`S.trail`, `TRAIL_MS`, de-duplication of consecutive points): two sources for one track.
Target: the frame's trail is the only source, the Map draws it and keeps nothing.
Done (R-M6, 30 Oct): `S.trail` is derived at each reading — the frame's trail, then the actual position when it is newer than
its last point and elsewhere; `TRAIL_MS` and the merge of the Map's own positions are gone. Between two points of the frame's
trail (one per NM or per minute) the line now goes straight from the last one to the aircraft instead of through the positions
the Map had seen in between: the same line to within the frame's own sampling.

**Order proposed** (after the stabilisation): 4 and 6 (small, state removed), 3, then 1 with its bench, then 2 and 5 together
(one label model). Each lot: cases first (current D cases as the safety net), one commit per zone, the full noreg after.

## The sheet is the height of what it shows (sixth reading, 31 Oct 2026, gap 1)

- **Seen** (LFBO → LFPO on the real base, 1280 × 900 and 390 × 844): once the choose mode had opened the sheet expanded (70 %),
  it stayed there for the rest of the page — the map 250 px high at 1280, 270 px on the phone — with 140 px of blank under the
  profile, held by its own `max-height: 380px`.
- **Rule** (Simplification): in portrait the sheet is never taller than what it shows nor than half the view; the map takes the
  rest; no blank under the content; the same at 1280 and 390. `sheetFit()` writes the four height tokens of the frame's sheet on
  the root, in pixels, only when they change: a drawing fills the body and the expanded position is half the view; a content is
  its head plus its own height (a `Range` over the body's children, the body's own height being the sheet's), capped at half;
  the default position is the frame's own (read once, before the tokens are set) or that, the smaller. The profile lost its
  maximum height. The choose mode keeps the position it found (`sheetFrom`) and gives it back at its exit, whichever exit.
- **Not done here**: the landscape column (two positions, widths) and the tuning page keep their tokens; the frame's primitive is
  untouched (the module may set the tokens on its root, primitives.css § sheet).
- **Measured**: 1280 × 900 (view 843 px): default 295, expanded 422 (half), Layers 399 (its height); 390 × 844 (view 730): 219,
  365, 365. Noreg D86; cases adapted: C4 (the Map's expanded sheet was 70 % of the view, it is half; Atmosphere keeps 70 %),
  D60 (its « tap on nothing » at (−50, −50), off the canvas, now met a STAR trace drawn beyond the edge of the larger map: the
  point is far off, (−2000, −2000)).
- **Known flake, F41** (the Map's return to Fuel): failed once in the full pass of 9f703190c under load, green twice alone. While
  writing D86 a related race showed: going back to `#maps` before Fuel had mounted after `chooseClose` threw « Cannot read
  properties of null (reading 'unmount') » in the frame's router (`closePane`, frame/app.js). D86 now waits for Fuel; the router
  is V3 Frame's (told). At a third failure of F41, a wait in the case's own tool, as Fuel's `to_step`, the module untouched.

## Framed return (sixth reading, 31 Oct 2026, gap 2)

- **Seen**: after « Terminer » and back to the Map, the view was all of Europe, the route a line. Most of it was gap 1 (a 250 px
  map framing a north–south route); what remained: the frame was the route's points only (not its procedures), procedures arriving
  after the first framing did not reframe, and a pilot's own framing was lost at every remount (S is new each time).
- **Rule** (§ 10.30, Simplification): opening from Fuel or coming back after « Terminer » frames the flight with its procedures, as
  the first opening; a framing the user gave this same flight during the page is given back, not beyond. **One writer**:
  `frameFlight(animate)` in `screen.js` — the kept framing `keep.cam` when its signature is the flight's (`flightSig`: departure,
  arrival, route text, the chosen procedures without their date), else `S.fit`; `fitMap` is its private step; `data.js`,
  `sheet_view.js`, `choose.js`, Recentre and the map's load call it. `S.fit` is `fitOf()`: the deployed path (route and
  procedures) and the alternate, 25 NM around; a path that changes (procedures read) reframes while the user has not moved.
- **Kept only at the end of a gesture of the user's** (`S.gesture`, set at its `movestart`): a first version saved at every
  `moveend` while `userMoved` was set, and a live reading of a changed route (`mapSize`'s resize ends a move too) saved the old
  framing under the new signature — D87 caught it. Recentre and Follow forget the framing; the choose mode never saves one.
- **Noreg** D87 (1280 and 390): untouched, the flight framed again on the way back; a pan and zoom given back; another route
  framed. D86 now also counts `sheetFit`'s writes after a change of content and a resize: once, then none (Securisation's review).
  D86 failed once at 390 in the full pass of 06dcd175b and once of three alone with a noreg beside it (the sheet not back within
  20 s of the return from Fuel); four of four green with the run quiet — the load, not the rule; V3 Frame's d6e7fa27a (the
  router's `closePane` on a module still arriving) removes the race found with it.

## One distance (sixth reading, 31 Oct 2026, gap 3)

- **Seen**: Fuel and the profile's axis said 388 NM for LFBO → LFPO with AMOLO 7A, AMB 9E and ILS 06; the sheet's title 373 NM.
- **Cause**: not two computations — the title already read the flown path (`S.route.flown`, the last `nm`), the very function Fuel
  uses (`flownPath(expandedPath(flight, procedures))` of `frame/lib/current_flight.js`, `fpNow` in Fuel). But the title was written
  in `applyFlight`, before the procedures were read; when they arrived `afterPath` rebuilt the path, the map and the profile, not
  the title, which kept the route's own length.
- **Rule** (SPEC § 7.2): the title is written again whenever the path changes. The one writer of the distance is `flownPath` of
  `frame/lib/current_flight.js` (Simplification named `frame/lib/route_model`: that file resolves a route's text into points and
  measures nothing; told). The Map shows no « by the points » figure; were it ever needed, it would be said as such, never instead.
- **Noreg** D88: the Map's path, `flownPath` and the profile's axis on one flight with procedures, the title's figure, and Fuel's own
  line read on its route step: one figure; the fixture's procedures make the path longer than the route, so the case means something.

## An aerodrome of the route is written once (sixth reading, 31 Oct 2026, gap 4)

- **Seen**: at LFBO and LFPO the route's forced end label (purple) lay over the aerodrome's own name (blue): the code twice, one
  over the other.
- **Rule** (SPEC § 3, one box per key): the route's label of a point that is an aerodrome (4-letter code: its ends, a stop on the
  way) is keyed by the aerodrome's code, the key of the aerodrome's name; the aerodrome's name is the one box, rank 1, in the
  aerodrome's style, always written (`force: 'paint'` on the aerodromes `onRoute` marks, the alternate included); the alternate's
  grey code (`drawAltn`) is not written again when the map draws that aerodrome. An aerodrome the map does not draw — not in the
  data, thinned out, below its tier — keeps the route's own label, as before.
- **The key is the code alone**, not `icao@lat,lon` as Simplification wrote it: a route's point and the base's aerodrome rarely share
  a position to four decimals (LFBO 43.6293, 1.3638 typed in a route, 43.6351, 1.3679 in the base); a 4-letter route point is the
  aerodrome of that code.
- **Noreg** D89 (1280 and 390): LFBO and LFPO of the real fixture (shared with D85, `_lfbo_docs`): one box under each code, the
  aerodrome's, and the code written once on the map's canvas. The fixture's LFPO now carries its real runway length and status (a
  bare LFPO is thinned out of a far tier and kept the route's label, which is the rule).

## Procedure names as the choose pane and Fuel write them (sixth reading, 31 Oct 2026, gap 5)

- **Seen**: the flight's map wrote « APP ILS CAT I or CAT II or CAT III RWY 06 » where the choose pane and Fuel say « ILS 06 »; its
  own `nameOf` read the base's raw name; « SID AMOLO 7A », forced at one place, was bitten by what lay there.
- **Rule** (SPEC § 5): `procLabel` names by `displayName` of `frame/lib/procedures.js` (a final by `labelOf`, a transition by its
  transition), no kind on the map (the hue is the family), the kind kept on the aerodrome's card (a list). The name is a procedure
  label (rank 4) with places along its trace: five places on its longest leg (middle, then .3, .7, .15, .85), then on each other
  leg from the longest; forced at the first only when none is free, as the rule « never lost » wants.
- **Noreg** D90 (the real LFBO fixture with an LFPO ILS 06 of the published long name): the map's canvas writes « AMOLO7A » and
  « ILS 06 », nothing with « CAT » nor a kind before it; the choose pane at LFPO and Fuel say the same.
  Cases adapted: D41 (the labels were « SID XX1A ⌛ », « STAR XX2B · X-Plane, local », « APP I31 · … »; they are « XX1A ⌛ »,
  « XX2B · … », « I31 · … »), D53 (the approach found by « APP » → by its name « I31 »); the aerodrome card keeps its kinds (D43).

## Choosing starts on the map (sixth reading, 31 Oct 2026, gap 6)

- **Seen** (LFBO and LFPO, 1280 and 390): at entry nothing but the runways was drawn — the model's focus is « runway » until one is
  touched and the layout drew only the focused family's procedures; at LFPO the aerodrome sat at the top edge, the frame being the
  bounding box of points that all lie south of it.
- **Rule** (Simplification, SPEC § 5.1): the first family's candidates drawn at entry, faded, without cartouches (the family after
  the runways while only runways are touched); the frame made symmetric around the aerodrome; a faded trace chooses like any trace
  (its hit line is the same), the pane's row marked from the choice's state. Simplification's first wording (« touching a row only
  highlights ») was withdrawn by its author: the gesture of § 10.23 and D60 stays.
- **Not measured**: the faded candidates are the six or so traces of one family the layout already knew (a few short polylines in
  the choose mode only); the drawing at rest of the flight's map is untouched.
- **Noreg** D91 (1280 and 390): nothing chosen and at least one procedure traced before any touch, the aerodrome within 20 % of the
  centre, the sheet half the view at most; a touch on a faded trace inside the map chooses it and marks its row; the flight is not
  written. D90 now compares the exact strings `displayName` gives at the three places (Simplification's review).

## The light drawing shows what the full one drew (sixth reading, 31 Oct 2026, gap 7)

- **Seen**: during a pan the light drawing put a black square on every aerodrome of the zoom's list (about 70 between Paris and
  Bourges) where the full drawing shows ten symbols; the picture jumped at the start and the end of each gesture.
- **Cause**: the light source was `shown.aerodromes`, the list before `drawPoints` thins the symbols out; and its marks were 5 px
  squares of the ink colour.
- **Rule** (SPEC § 6.8): `SiaAero.drawPoints` gives the aerodromes it drew (`aerodromes`, after the thinning); the light source
  takes them and the beacons drawn (`pts.drawn`, `pts.navs`); marks are rings of the symbol's colour and size. The hit lists of
  the aerodromes (`S.adHits`, hover and touch) keep the list before thinning, as before.
- **Measured** (real fr base, Paris, 1280 × 900, complexity +2; 6a8403466 and this served side by side):
  - during a gesture (four pans of 25 moves each, `maps:light`, median / worst ms): VFR z9 0.2 / 0.6 → 0.2 / 0.5, z10 0.2 / 0.4 →
    0.2 / 0.4, z11 0.2 / 0.6 → 0.3 / 0.6; Auto z9 0.3 / 0.6 → 0.3 / 0.5, z10 0.2 / 0.8 → 0.3 / 0.6, z11 0.1 / 0.3 → 0.1 / 0.2 —
    far under 16 ms per frame; marks drawn VFR z9 138 → 28, z10 40 → 9, z11 16 → 5;
  - at rest (A/B, 24 drawings per view, three runs for VFR z9): VFR z9 11.7 / 13.5, 11.2 / 13.2, 11.2 / 14.3 → 12.0 / 15.7,
    11.1 / 12.8, 11.1 / 15.4; z10 8.2 / 9.1 → 8.5 / 9.3; z11 6.4 / 7.1 → 6.4 / 7.4; Auto z9 5.1 / 6.1 → 5.1 / 6.3, z10 4.6 / 5.1 →
    4.8 / 5.6, z11 3.9 / 4.6 → 4.0 / 4.4. The full drawing does no more than give back one list it already had: the medians are
    the same, the worst of VFR z9 moves between 12.8 and 15.7 ms with the old code at 13.2 to 14.3 in the same runs — the
    13.6 ms ceiling of R-M2 (c) was one run's worst; the old code crosses it too. Under 16 ms everywhere.
- **Noreg** D92 (1280 and 390): 49 aerodromes 1 to 1.5 NM apart, thinned by the full drawing; the light source's aerodromes are
  exactly those the full drawing named (its name requests in the map's pass, an independent reading), and `drawLight` paints a
  mark for each in the frame.

## The profile never waits to be built (31 Oct 2026, after D86 / D87)

- **Seen**: at 390, coming back to the Map from Fuel, the profile was sometimes never built — D86 once in the full pass of
  06dcd175b, D87 in those of 5de1e2b93 and 6a8403466, and two in ten when D86 and D87 ran side by side. A first reading (state
  dumped at the failure) showed `S.prof` null 35 s after the return, the flight not re-read, the map drawn; V3 Frame found that the
  relief tiles wait in `net.fetch` behind the airline's first reading (its fix, a bound, is its own).
- **First lot**: build without the relief, add it when the tiles arrive. D86 / D87 still failed two in ten. A second dump, test
  side only (instrumenting the module hid the failure: 0 in 26), showed the *first* building, the one without relief, still
  unfinished after 20 s: it awaited `aerodb.mora` cell by cell, and the bench's base has no `mora` part — a read the data layer can
  keep pending under load.
- **Rule** (SPEC § 8.3): the first building waits for nothing (no relief, no MORA); the second brings the relief, or the MORA;
  `showProf` is the one writer of `S.prof`; a run counter (`S.profRun`) keeps a late building from replacing a newer one.
- **Noreg** D93 (1280 and 390): relief tiles held by the bench — the profile is built and drawn, « Relief unavailable » said; the
  tiles released (a Terrarium tile of 300 m, written by the case with the standard library) — the profile completed with the relief,
  the note gone. D86 + D87 side by side: 10 in 10, 12 in 12 (they were 8 in 10).

## The drawing overflows the view (user, 1 Nov 2026; measured 5 Nov)

- **Asked**: « prévoir 10 % de débordement sur les côtés … éviter l'effet mur invisible » — a pan showed an empty band at the edge
  until the full drawing came back.
- **Done**: the overlay canvas is the view plus `OVER` on each side (`draw.js` `sizeCanvas`), placed at (−mx, −my) and clipped by
  the map box; lines and symbols are painted over all of it, the labels only in the view (the pass's placer keeps the places that
  touch the view: they slide anyway and the full drawing at the end of the gesture places them again). The hit lists and the screen's
  own drawings (procedures, choice, runways, the plan's marks) stay in view coordinates.
- **Cost, at rest** (A/B side by side, 24 drawings per view, the real base, VFR, the ergonomics session's rule: median unchanged
  within 0.5 ms, worst under 16 ms except Paris z9, already above before): the overflow at **10 %** costs +2.2 ms (Paris z9), +4.7
  (Paris z10), +4.0 (Toulouse z9) — the rule does not hold; at **5 %** +0.0 to +1.4 ms, inside the run-to-run drift of this machine
  (the reference itself moved from 15.3 to 18.3 ms between two runs); at 3 % the same. A canvas 1.21 times the view's area instead of
  1.44.
- **Decision** (the ergonomics session's option (a), taken here, reversible by `OVER`): **5 %**, so a pan of up to a twentieth of
  the view shows what was drawn. The wall is pushed back, not removed: a faster pan still shows an empty band until the full drawing.
  Noreg D97 (the canvas is the view plus 5 %, a pan of 4 % both ways shows no empty band, no label drawn wholly outside the view).

## One writer of the route and the level (ergonomics, 5 Nov 2026; SOG-0013, SOG-0004)

- **Seen**: the old plan came back between the screens, the level typed in Fuel was lost: `current_flight.json` had two writers of
  `route` and `level`, Fuel and `edit.js` (`saveRoute`), each rewriting its whole copy.
- **Decision** (the ergonomics session, with Features SOG): one writer in `frame/lib/current_flight.js` — `setRoute(data, path, ch,
  { by })`, `changesOf(base, mine)`, `routeBase(record)`, `applyChanges`; a module writes only what it changed since it read (its
  base). The Map becomes reader and emitter of changes: `edit.js` `saveRoute` keeps no copy of the field, it calls `setRoute` with
  `changesOf(S.route.base, { route, level })`; the base is taken at every reading of the flight (`readFlight`, `progressOnly`) and
  renewed from the record `setRoute` returns. Nothing else changes in `edit.js`.
- **Noreg** D109 (a level and a route key written by fuel between the Map's gesture and its write are kept; the gesture is
  written; `route.procedures` stays fuel's), D30 (the merge rules: wind, via, alt_ft, quote, profile, progress untouched), F88
  (Features SOG: two writers).

## Three cases red in the evening pass of 5 Nov 2026, put right (D12, D38, D83)

- **D38** (axis_window bench): it still said the old rule 20 (« the wheel alone: nothing »); it now checks the amended rule — the
  wheel alone does nothing in a page that scrolls, zooms when the page does not scroll, a horizontal wheel does nothing on the whole
  flight and moves a tight window.
- **D12** (« no x column has two level lines »): the hollow diamonds of the intermediate transitions were filled with white, which
  cut the thick plan line in two in their columns; they are an outline only now, the plan line runs through them.
- **D83** (the choose mode's labels drawn by the primitive): the labels of a request that has no place in the view are not drawn
  (the overflow takes lines and symbols, not labels); the fixture's procedures left the view, so none was drawn. The case zooms out
  two steps first, the labels being then in the view.

## The wheel on the profile (SOG-0005; ergonomics, 5 Nov 2026)

- **Seen**: « le zoom sur une portion de profil ne semble pas efficace ». The gesture worked (Ctrl + wheel, pinch, double tap), but
  the wheel alone did nothing: rule 20 of V3 § 7.1 left it to the page, and the profile, in the sheet or on the map, sits in no page
  that scrolls — the wheel was lost.
- **Decision** (asked of and validated by the ergonomics session, who writes the new rule 20): above the profile's plot the wheel
  zooms around the pointer when its container does not scroll (`pageScrolls()` in `lib/axis_window.js`: no scrollable ancestor, a
  page that does not overflow); it stays the page's when the profile is inside a page that scrolls (Fuel beside the Map);
  Ctrl + wheel and the pinch are unchanged; a horizontal wheel moves a tight window (nothing on the whole flight). The weather
  cut, which shares the helper, follows.
- **Noreg** D24 (the wheel alone tightens the window, Ctrl + wheel too, the distance under the pointer stays), D107 (a page that
  scrolls keeps its wheel, Ctrl + wheel still zooms, the horizontal wheel pans).

## The ground layer, the Map's side (V3 § 10.40, SOG-0046; 6 Nov 2026)

- **Asked** (the user, 6 Nov): the list of the points and taxiways on the map for the departure and the arrival, ideally a search with
  the point, taxiway and runway highlighted. Designed by the ergonomics session on this session's measurements (LFPO, LFLL).
- **Decisions**: a list with a filter, not an engine (238 stands filter by sub-string); the layer at zoom 14 / 15 / 16 as the spec says,
  **in the Map's zoom scale** (MapLibre, like `runwayZoom`): the measurements were taken in 256-tile numbering, one level above, so the
  budget is met with room (D114); the order of the rows is runways, taxiways, stands, holds, then by name (« A1 » before « A10 »)
  because the 40-row cap would otherwise hide a whole kind; `groundLayout` returns nothing and builds no state without AeroDB's
  `ground()`; the hit list is in view coordinates and replaced at the end of each drawing.
- **Seen on the real drawing** (LFPO, 6 Nov, the Map at zoom 15 and 16): the first list showed « L1 » three times (one taxiway, several OSM
  ways): one row per kind and name now, the row's id is `g:<kind>:<name>`, highlighting and « see » take every piece; the layer's
  attribution sits above the base map's own (same corner, they overlapped).
- **Runway rows (9 Nov, the leftover of this lot)**: they came from the threshold vectors drawn, so a view below `runwayZoom` listed none.
  They now come from the sheets of the panel's aerodrome (`S.runways`, read with the flight; `wantRunways` asks for them when the panel
  opens and the list is redrawn on arrival), a sheet without a position gives no row; the highlight is `runwayVector` (the same vector as
  the threshold arrows, computed on demand); « see » frames the threshold. Seen on a phone (390 px, the harness's touch context): a
  highlighted taxiway hid its own names (drawn after them), now drawn under them; rows 44 px high on a touch screen; the attribution
  is readable above the base map's. Noreg D115.
- **Not done**: on a phone there is no hover, the touch highlights and frames at once; « Done » closes the panel only (the layer stays drawn).
- **Noreg** D112 (by zoom, by AeroDB, by the flight's aerodromes), D113 (filter, chips, highlight from the list, touch on the map,
  « not drawn »), D114 (cost under 16 ms, the light drawing's lines). The fixture `tests/v3/fixtures/ground_LFPO.json` is made from
  OSM data (595 items); the noreg never reads the public instance.

## Airspaces: deterministic and progressive (10 Nov 2026, SOG-0169)

- **Asked** (the user, 9 h 45): « à un même niveau de zoom, ils peuvent apparaître, ou non ; « quelque chose » dit que c'est à afficher … si je monte la
  complexité, ça ne les affiche pas plus … plus de bazar à zoom plus serré, alors qu'on attend un affichage progressif. Pas d'affichage de FIR hors France ? ».
- **Numbers before** (harness, dense Paris base of 600 spaces, Auto mode, phone; spaces read / kept by zoom 4 5 6 7 8): complexity 0 → 1 · 1 · 1 · 1 · 83;
  complexity **+4** → 1 · 1 · 1 · 1 · 83 (the same: the effective zoom went from 7 to 11 and nothing more was read). VFR (no corridor), complexity 0 →
  read 1 · 601 · 601 · 601 · 601, kept 0 · 0 · 0 · 131 · 480.
- **Causes**: (1) *the « read the whole view » switch* — Auto and the IFR modes carry a 10 NM corridor (« Around the flight only », ticked by default); the
  whole view is read only from **300 px per degree** (zoom 7.72) — a raw number, in which neither the complexity nor anything else counts: 1 space read at
  zoom 7, 83 at zoom 8 (« plus de bazar à zoom plus serré »), and the complexity moves nothing; (2) *the read box* — an overview (view ≥ 90 % of the
  route's width) read **the route's extent only** (`wantBox` → `S.fit`): the display depended on the route, not on the zoom; (3) *the frame size* —
  the effective zoom adds `log2(((w + h) / 2) / 900)` with the **map's** size, which the sheet changes (collapsed, default, expanded: about 0.6 of a level):
  the same zoom crossed a threshold when the sheet moved; (4) nothing said what the corridor hid. (The data are read in the order they arrive but the
  drawing waits for the same read: not the cause.)
- **Done**: (1) the big families (FIR/UIR…, TMA, CTA, CTR) are read over the whole view even in the corridor (`BIG_TYPES`, `withBig`, one more `types` read, same
  cost class as the corridor's); the others stay in the corridor until the view is read whole; (2) `wantBox` is the view widened by 15 %, always; (3) the
  effective zoom compares the **module's** size (`frameRef`, × 0.85 to keep today's scale), independent of the sheet; (4) the notes say what the corridor hides
  (`corrNote`). The zoom × complexity table is in the SPEC (§ 6.6 bis).
- **Choices of mine**: (a) **« Around the flight only » stays the user's explicit box** (D75, 30 Oct: « même en augmentant la complexité »): the complexity does *not*
  lift it — it shifts the thresholds of what is read, and the note tells how to see more (untick it); the ergonomics text « each step of complexity adds a class at
  the same zoom » holds for the families read (TMA, CTA, CTR, FIR now at every zoom; CTR, D, P, others by threshold), not for R / D / P outside the corridor;
  (b) the built-in thresholds are the administrators' (§ 14): I did **not** reorder them to « FIR, TMA / CTR, R / D / P, the rest » — in IFR R and TSA are at 0 and CTR / D
  at 4.75 — a product choice for the ergonomics session (the airline's tuning may already differ); (c) D75 now reads « the R is in the corridor, the far TMA over the
  whole view ».
- **FIR outside France**: the SIA bases carry FIR / UIR only for France (10 FIR, 5 UIR, 15 FRA / UTA / OCA in the 29 Oct file); Belgium, Spain, Germany, the UK…
  have none. The Map draws what exists. **AeroDB to read them** (the ergonomics point « AeroDB relève ce que la base porte »); asked.
- **Not done**: no « budget of cost » mechanism exists to name (the corridor is the only limit); the table for VFR / Topo is the thresholds', not measured; the
  claim « the effective zoom does not move with the sheet » is asserted in D132 but was not red-proven on its own; the real base's spaces (2 559 for FR, ~900 for FI)
  were not drawn at wide zoom with the new whole-view reading of the big families: cost on the user's base to check (D68 green, dense synthetic base).
- **An escaped defect of my SOG-0163 (found in this run)**: the 44 px minimum height I gave the rows of the list of spaces on a touch screen made D29 fail
  (« entry is 44 px for a 16 px line »); the touch target is now a `::after` area, the rows keep their height. My gate for SOG-0163 did not include D29.
- **Noreg** D132 (new), D75 (re-aimed), D29 (green again).

## The sheet of an airspace (10 Nov 2026, SOG-0163)

- **Asked** (the user, 9 h 15): « un moyen d'avoir le texte pour les espaces R (R61 : est-ce actif, quelles conditions ?), D ; au survol sur le
  profil vertical, ou au clic ? ». Ergonomics answer: **the click, not the hover** (no hover on a finger; conditions make several lines);
  the mouse hover keeps today's short label. R and D first, P says « prohibited ».
- **What the base carries today** (the FR SIA base, 2 559 spaces): R 630 (`admin` 432, `info` 415, `act` 93 « AZBA »), D 129 (`act` 12 « NOTAM »,
  `admin` 80), P 115; **no hours and no AIP remarks**. So the sheet shows what exists and says what is missing (« published hours: not
  carried by this database »); it is ready for `hours` / `sched` and `rem` / `remarks` (the names AeroDB will give them are not known: to
  align when its reading lands).
- **Done**: `spaceCardHtml` (`lv.js`); a row of the list on the map (the existing « n spaces at this point ») opens it under the chart; a tap on a
  block of the profile opens the list of the spaces crossed there with the touched one open (the altitude under the finger picks the block,
  the narrowest first; `MapsProfile.at` now carries the full record, `a`). Seven lines, then « n more ».
- **Choices of mine**: (1) the sheet replaces the profile in the sheet like the list does (✕ goes back), no new sheet kind; (2) the tap on
  the profile still places the cursor first (it is the same gesture); (3) the date is the base's cycle (`aerodb.status().cycle`), asked when the
  sheet opens; (4) R, D, TSA and TRA carry the « actual activity not known » line (their activity varies), the others do not.
- **AeroDB aligned (f9bf7e838)**: `hours` and `rem` as arrays of strings, optional, at most 12 lines of 400 signs (SIA AIXM 4.5: `hours` = txtRmkWorkHr lines,
  the time sheets, then H24 / HJ / HN / HO; `rem` = txtRmk lines). With twelve lines of each, the frank line would have fallen under « n more »: it now
  comes right after the activation (noreg D131, red before). The user's base has none of it until it is rebuilt (parser 24).
- **Not done**: the hours and remarks themselves (AeroDB's reading, D4); no NOTAM or AZBA reading; the real SIA text of R 61 was not
  looked at on his base (the synthetic spaces of the case); the profile's block under a finger on a phone is not measured (44 px rows
  yes, the block is the drawn block).
- **Refusal of the recette (10 Nov, 9 h 59: « bug d'affichage vertical »; capture 095804: in the double view the map takes the whole height and the
  profile sheet is reduced to its toolbar at the bottom)**: the only new thing that can move a page is `card.scrollIntoView` in `fillCard`, which scrolls **every**
  scrollable ancestor (the page, the pane of the double view), not only the body of the sheet. Replaced by `showIn(body, el)`: only the body of the sheet scrolls.
  Noreg D133 (the card calls no `scrollIntoView`; nothing outside the body scrolls; the sheet, the map and the profile are exactly as at the opening once closed; 390 and
  1 280 in the pane): **red before on the `scrollIntoView` call only** — I could **not** reproduce the shift of the layout itself in the harness (the sheet kept its height and
  place with the old code too, at 390 / 590 / 1 280 and in the real double view with his flight), so that this is the cause of his capture is an inference,
  not a proof. Also: a tap on the profile now opens the list when it lands on a block (SOG-0163) — in a profile crowded with blocks almost every tap does: to ask
  him whether that is what he saw.
- **Two gestures on the profile (ergonomics decision, 10 Nov, after the refusal)**: on a dense profile a first tap anywhere opened the sheet and replaced the profile (too
  easy). Now: a first tap on a block chooses it (`S.selSpace`, highlight in `vertical_profile.js` `select`, label `.mp-spsel` over the profile with the name, the limits and
  « Sheet »), a second tap on it or the button opens the sheet, a tap outside any block deselects. The label sits over the profile's top left (it hides a little of the plot,
  and of the TOC label): the strip under the profile would be the natural place but it is hidden unless the sheet is expanded. Noreg D134 (red before: one tap opened the sheet).
- **Noreg** D131 (R: from its block in the profile, from its row on the map; the P; seven lines then « n more »; red without the code).

## A far point does not slow the Map down (9 Nov 2026, SOG-0156)

- **Seen** (the user, 18 h 15): « un point très loin, comme PAM aux États-Unis, fait vraiment ramer la carte si elle est affichée en side ».
  Hypothesis of the ergonomics session: the route widens the frame to the world and everything is drawn at that scale at every image.
- **Measured** (harness, route LFRS → KPAM, 4 000 NM, a dense Paris base of 2 000 aerodromes and 600 airspaces, winds written at the four
  points, median of 14 full drawings at the framed zoom 1.26, the phone harness): **before 4.0 / 4.3 / 4.1 ms, 88 barbs drawn**
  (Fuel's winds interpolated every 50 NM over the whole route); **after 3.4 / 3.3 / 3.9 ms, 0 barbs**. For the short route of the same base
  (Europe, zoom 5) a drawing is 3.1 ms. So in this harness a far point is **not** slow per image: the base is synthetic and small; the gain
  is the barbs (about 0.5 ms and 88 unreadable arrows). I could not reproduce a « ramer » of the real base (the user's world
  data): the long tasks of a far route were none (0 over 50 ms in 7 s) with the synthetic data. D4 stays the reference for the chips; D68
  for the drag.
- **Done, by the rule**: past 3 000 NM wide (`WORLD_NM`) no barbs, said in the notes; no weather model is read for a route longer than
  3 000 NM (the eager reading of SOG-0148 would have computed 4 000 NM of cut model for arrows that are not drawn); the great circle's and
  the alternatives' screen points are one per pixel at most. The heavy layers (airspaces, aerodromes, ground) were already limited:
  past 600 NM the data are read in a 10 NM corridor (`corridorFor`), the ground layer starts at zoom 14.
- **Not done / to learn**: the real « ramer » is probably on the page that writes the flight (Fuel's keystrokes in the double view rebuild
  the profile — the corridor boxes of a 4 000 NM route — each time); a measurement on the user's real base and a long-task trace are
  needed before touching that; the route's own points are not thinned (a route has tens of points, not thousands).
- **The trace on the user's real base (read-only, 18 h 55, the Map alone on his launcher: a fresh headless profile, nothing written; CDP
  profiler 1 ms)**: his flight ESSB → … → a point in Canada → … → LEMO (17 points, 4 000 NM and back). **Load, 12 s**: a single **long task of
  2 773 ms** at 3.2 s; the time is in `render_airspace.js` `nearRoute` — `inside` 1 362 ms + `seg` 1 054 ms + the rest ≈ 2.6 s — then
  `vertical_profile.js:1241` 434 ms, the IndexedDB reads (`frame_data.js` 663 ms), GC 428 ms. **A pan or a wheel zoom, 7 s each**: the
  drawings are 12–17 ms each (« very fluid » during the gesture, as the user says) and **no long task above 92 ms**; the data are already in.
  So the « 1/2 s fluid, then a 3 s freeze » is the **same 2.6 s**: `selectAirspaces` with a corridor tests every sample of the route (one
  per 2 NM: ~2 000 for 4 000 NM) against every vertex of every airspace that touches the route's box, whenever the view's data are read
  again (a pan that leaves the loaded box, a change of the flight). It does not depend on the gesture but on the route's length times the
  number of airspaces along it.
- **Fix (`nearRoute`)**: only the samples inside the space's box widened by the corridor (the longitude margin taken at the highest latitude
  of the box, so the result is exactly that of the complete test) are tried against its rings. Noreg D130 (3 000 spaces along a 2 800 NM
  route: the same 1 477 spaces kept as the complete test, also at 66 N; **1 286 ms → 45 ms**, red before). Not measured again on his real
  base (the page of his launcher refused my patched file); the harness number is the evidence. Left: `vertical_profile.js:1241` (434 ms at
  load), GC, the reading of the cache.
- **The bound on the rebuilds (ergonomics decision, same evening)**: « an anti-bounce of 300 ms after the last write of the flight, and no
  rebuild when the route has not changed ». **Already in the code**: `watchFlight` (`data.js`) reads the flight again 300 ms after the last
  write (each write restarts the timer: one reading per burst) and `sameRoute` (`flight_time.js`, `sigOf`: points, level, departure,
  route and aerodromes, chosen procedures, the planned profile of Fuel) turns a write that leaves them as they are into a progress-only
  update with no rebuild. Noreg D129 states it (ten writes of a changed route in a second → one rebuild of the profile; ten writes that
  change only the progress → none): it was **green before any change**, so there is nothing to fix there. A burst slower than 300 ms between
  writes still rebuilds each time, as it should.
- **Noreg** D128 (world view: no barbs, the note, a drawing under 16 ms, back to barbs when zoomed in, `thinPx`; red without the code).

## The proposed routes of Fuel on the Map (9 Nov 2026, SOG-0134 a)

- **Asked** (the user, via the ergonomics session, after Features SOG's sketch in Fuel): « pourquoi la carte side by side n'affiche pas
  les trajets calculés ? on pourrait, en mode téléphone, la faire apparaître très simplifiée mais sans avoir besoin de faire une autre
  carte » → way (i): the Map draws what Fuel publishes (contract: fuel INTEGRATION § 3 bis, written before the code, in force).
- **Done as the contract says**: chosen solid, others faded, hovered thick, faulty segments red; a tap takes the route (the event in
  the double view, `#fuel?ralt=` on a Map alone); everything read is bounded; another pair of aerodromes draws nothing.
- **Choices of mine**: (1) « the list in a sheet above the map » (the ergonomics text: § 10.37, the left band in the wide view) is a
  small card over the map, bottom left, not a sheet: a sheet kind needs a button and the sheet is already the profile's; to decide if the
  user wants it as a sheet; (2) in the double view the card is not shown (Fuel's own list is beside it); (3) the event wins over the
  document once one has come (`S.altsLive`): the document is written at every change but the hover, the event is fresher; (4) a faulty
  segment is red over the route's colour, so a route that is also chosen still shows its fault; (5) the hover of a route on the map itself
  does not highlight it (only the list's rows do): nothing in the contract for it.
- **`control` per segment (SOG-0161, ergonomics' drawing)**: `controlled` solid, `incomplete` dashed (2.6 w / 1.6 w), `fallback` dotted (round dots, 1.9 w apart), `error` red as `faulty`; unknown words become `null`; a `control` is read only when `points` kept every point (else the indices would lie). Runs of the same kind are stroked together so the dash pattern is continuous. **Defect of my SOG-0156 change, fixed here**: `drawAlts` thinned the screen points (`thinPx`), so the `faulty` indices `k` pointed at the wrong segments on a long route; the points are now all kept and only the ones under one pixel from the last drawn are skipped inside the stroke. Noreg D136 (red before: no dash). Fuel's INTEGRATION § 3 bis « What the Map draws » not touched (Fuel's document).
- **Not done**: the Map draws the chosen route on top of the flight's own route (the same line when the flight took it); no « simplified »
  phone drawing beyond the card; the real publication (Fuel's F114) was not run end to end: the cases publish the same object by hand.
- **Noreg** D126 (two routes drawn, faded, red segment, thick hovered, another pair: nothing, tap → `#fuel?ralt=1`, pane: event with the index,
  document read at mount; red without the code).

## The great-circle route (9 Nov 2026, SOG-0145)

- **Asked** (the user): « afficher la route orthodromique sur la carte ». Ergonomics session's design: the great circle departure →
  arrival, thin dotted, muted tint, under the route, visible as soon as both aerodromes are known, its length in the inspector.
- **Done as asked**: layer `gc` under `route`; the length in the hover (the hover is the Map's inspector); 48 legs, so a long
  route curves on the Mercator map as it should. Visible with both aerodromes known = the route's ends carry the flight's `dep` and `arr`.
- **Choices of mine**: (1) half opacity of the route's own colour, not a grey: it stays tied to the route; (2) the dotted line is made of
  round dots (0.1 px dash, 6 px gap) so it reads as « dotted » at any zoom; (3) its hover comes after the winds, reporting points,
  airways and beacons, before the airspaces (it crosses them all); (4) nothing during a gesture's light drawing is guaranteed: it is part of
  the full drawing only.
- **An escaped defect, found by the evening run (D32, 9 Nov)**: the hover of the dotted line was also what `tapAt` asked first (`tipAt`),
  so a **tap on a route that is its own great circle** (a direct route, as in D32 across the date line) showed the bubble of the dotted line
  instead of placing the cursor on the route. `tipAt(…, tap)`: for a tap, the dotted line's bubble is skipped when the tap is on the route
  (`MapsProfile.nearest`); the hover keeps it everywhere. D125 now taps a direct route; D32 is green again. My gates did not include D32.
- **Not done**: no toggle in Layers (it is on whenever it can be, like the route); the length is not in the profile sheet.
- **Noreg** D125 (the length = the great-circle distance, the ends, the hover, the layer order, nothing without an arrival; red without the code).

## Wind barbs from the cut's grid; no wind outside the model's coverage (9 Nov 2026, SOG-0148 and SOG-0141)

- **Asked**: « on voit bien le profil vertical et sa météo, le profil plan ne l'a pas ? pourtant les données ont été téléchargées »
  (SOG-0148); on a route that leaves Europe the barbs were all the same (SOG-0141, linked to GFS).
- **Cause**: the Map drew only `route.points[].wind`, what Fuel writes from its own wind request (`aloft`), not the grid the cut reads;
  and out of the chosen model's domain the reading hands back one cell, so every barb repeats.
- **Done**: `ensureWinds` (weather.js) reads the cut's data once per version of the flight, cache only (`loadWeather`, the result is kept in
  `S.wx`: the cut opened later does not read again) and `windsOf` takes one wind every 50 NM along the trajectory (`model.along`), at the
  time the flight passes. `windPoints` (tips.js) uses it first; Fuel's written winds stay the fallback when nothing is kept.
- **Coverage**: the route's middle chooses the model (`modelFor`). A place that `modelFor` gives to another model has **no arrow**
  (`gap`, still touchable: the bubble says « No wind here (outside <model>) »); that other model is used for the place only when its cells
  are already kept (`grid` with `cacheOnly`), and the wind then carries its model's name. Nothing is read from the network for it: the
  user's rule is « no new reading ».
- **Never a repeated arrow** (the fallback path too): a Fuel wind identical (direction, force, temperature) to the previous one, 100 NM or
  more away, is turned into a place without wind (`noRepeat`): a repeated cell has that signature.
- **The covering model, on the gesture only** (ergonomics, 9 Nov, evening): the holes are never read in silence; the « Route weather »
  gesture (`showWeather(true)`) reads the covering model for them (`fillGaps`: `grid` without `cacheOnly`, GFS through Open-Meteo; the
  world synoptic of SOG-0138 when it is published is the other source, not wired yet), fills them and each barb says its model in the
  hover (`other`, « … · GFS »). Noreg D127.
- **Not done**: the world synoptic of SOG-0138 as a source for the holes; the model is named per hover, not in the legend.
- **Noreg** D124 (the arrows are the cut's wind at the departure, nothing asked from the network; places outside the model: gaps with the
  model's name; one wind repeated at every point: gaps; red without the code).

## The mission on the Map: the flight's mission without an address, a banner, legibility (9 Nov 2026, SOG-0137)

- **Asked** (the user, 5th pull): « illisible et illogique, afficher au moins le titre, réutiliser le réglage de la mission choisie ».
  Decided by the ergonomics session: (a) the Map reads the current flight's mission (`flight.mission`) without an address parameter;
  `#maps?mission=` only opens another one; (b) a banner at the top: title, id, family, the provided map shown and the choice (seven at
  most); (c) legibility: zones as a light flat tint with their name, points with their role, a solid route, a legend of the roles in the
  inspector, the other layers back when the banner is removed.
- **Done**: `S.missionId` replaces `ctx.query.mission` everywhere the Map asks « is this a mission map » (`onMission()`): the address
  first, else `deriveMission` (reads the flight, then the repository's list). `#maps?flight=1` is the way back (the banner's cross, the
  « planned flight » of the Layers choice); it is an address parameter, so the module is mounted again on the flight. The route was already
  solid (the mission's trace); not changed.
- **Choices of mine**: (1) a started flight is not turned into a mission map (it is read in flight); (2) an unknown mission id in the
  flight leaves the flight, silently (nothing to open); (3) the family comes from the folder name, nothing is read to know it; (4) the
  mission's « reglage » (`profile_def`, `view`, `resolved_bbox`) was already what the mission map draws: reused as is; (5) the roles of
  plain turning points are not named (the file does not say), only ORIGIN, DESTINATION, TARGET, ALTERNATE and « RDV… » ids; (6) the zones
  are flat only in the mission view (`mission.flat`), the studio-like drawing of other callers is unchanged.
- **Not done**: the banner covers the start of a route near the top of a phone (the first label hides under it); no way to reopen the
  banner but choosing the mission again; the real mission screen (the user's repository) was not looked at, only the synthetic ESSAI1.
- **Noreg** D123 (flight with a mission → banner without address, title, id, family, two maps, roles, legend, choosing a map, the cross).

## Route weather: one action, named by what the pilot wants (9 Nov 2026, SOG-0139)

- **Asked** (the user, 5th pull): a « download AROME » link in place of the « show the weather » button. **Ergonomics session's challenge,
  followed**: one action, yes, but named by the pilot's goal: « Route weather »; it reads the forecast and shows the cut as soon as
  the data are in; the model is chosen by the route's middle (`modelFor`), so it is said afterwards: « Route weather · AROME 12 h ».
  If the user holds to the model's name in the action, he decides.
- **Done**: the Weather chip is the action. Cache first (as before), then `ctx.weather.grid` without `cacheOnly` (the click is the
  request; the store asks only for what is missing and keeps the quota). The run's hour is in UTC (`getUTCHours`, « 12 h »); the model
  name is `model.short` (else `name`), cut to 16 characters and stripped of control characters and `<>`.
- **Choices of mine**: (1) a path that is not a click (the sheet reopened on the weather view, a flight written) never reads from the
  network: the panel then shows the one action; (2) a refusal keeps the old link to Weather as a second way and adds « Try again »;
  (3) the titled head (« Weather · FL… ») is unchanged, the model goes in the chip's title and the bare handle.
- **Not done**: no progress or cost shown (`ctx.weather.cost` could say « ≈ n calls »); the model's name is not in the click's
  label before the reading (it is chosen by the route's middle, after the route is known).
- **Noreg** D122 (store stubbed on a copy of `S.ctx`, which is frozen: no network; cache then read; no extra button; the name; a refusal).

## The VOR rose at the standard of a VFR chart (10 Nov 2026, SOG-0175)

- **Asked** (ergonomics): at a close zoom the degrees circle doubled: outside graduated every 10° (long ticks, numbers and small arrows every 30°), inside a thin one to read a
  bearing, oriented to the station's declination. The user's capture was not in the folder: made to the standard of a VFR chart.
- **Done** (`aero_symbols.js drawNavaid`): outer circle R (the rose's size), inner circle R − 0.85 s; 36 ticks (short every 10°, across the band every 30°); a small outward
  triangle every 30° (the north's wider); the numbers 30 … 330 upright beyond the arrows (from s = 6 px; none below, the two circles stay); the whole rose turned by the station's
  `magVar`, else the nearest point's (before: only the nearest point's).
- **Choices of mine**: numbers in degrees (30, 60 …), not tens (3, 6 …); no « N » at the north (its arrow is wider); the numbers outside rather than inside (they collided inside at 8 px).
- **Not done**: the real station's declination (the navaid records carry none today: the nearest aerodrome's is used); a drawing of the rose over a chart background was not compared with
  a chart.
- **Noreg** D143 (the symbol drawn on a canvas: two circles, eleven numbers, the declination (nearest point's, then the station's own), no number on a small symbol).

## Distance marks at a round step that follows the length and the zoom (10 Nov 2026, SOG-0177; capture 101525, KDEN → LEMO 4 392 NM)

- **Seen**: on the profile the bottom axis was a band of unreadable markers every 50 NM (87 of them), and on the map the points were as dense.
- **Done**: the map's marks are redone at each drawing from the part of the route inside the view (`viewMarks`): the smallest of 5 / 10 / 25 / 50 / 100 / 250 / 500 /
  1 000 / 2 500 NM that leaves a dozen at most (cached until the step changes); the profile's axis uses `nmTicks` on its window (or the whole route) with the same bound and
  40 px between two (steps extended with 250, 1 000, 2 500). The two no longer share `S.marks` (the profile took the map's marks when not zoomed).
- **Not done**: the marks of the legend line and the route's points are untouched; a mission map's marks follow the same rule.
- **Noreg** D142 (4 392 NM: the axis has a dozen round ticks at most, multiples of 250; the map shows a dozen at most at the whole-route view, and at a closer zoom a smaller
  round step; red before: 87 marks).

## The light drawing of a gesture draws what the rest draws (10 Nov 2026, SOG-0173; capture 095804)

- **Seen**: at a pronounced zoom-out, panning the map made a crowd of low airways (FR, UK, DE) appear, which the map at rest does not show.
- **Cause**: `render.js` handed the light drawing (`light.js`, during a gesture) `shown.airways`, the loaded list, instead of the airways its own drawing traced; the zoom
  thresholds (`awLow` / `awHigh`, the zoom × complexity table of SOG-0169) cut the airways at rest only.
- **Done**: the light drawing's airways are the loaded ones the drawing's profile keeps on (`airwaysLow` / `airwaysHigh` after the zoom cut), high and low apart.
- **Not done**: the light drawing paints every airway in the low colour (high ones too); a zoom that crosses a threshold *during* a gesture shows the new state only at rest.
- **Noreg** D141 (zoom 8: the airways are in the light drawing and stroked while moving; zoom 3: none, no stroke; red before: 3 airways at zoom 3).

## Challenge à rebours of the Map (11 Nov 2026): a read of an old mount no longer writes into the new one
- **Risk 1 — proved (D172, red before)**: `S` is one module variable replaced at each mount; the async functions tested `if (!S) return` after each wait, which is also true for the NEXT mount. A slow read
  (a cold repository tree, a launcher answering late) that ends after a remount wrote its mission, its mission points, or its flight into the new Map (« the flight of before in the Map of after »).
  **Done**: `loadMission`, `loadAside`, `applyMission` (`mission_view.js`) and `applyFlight` (`data.js`) keep their own `S` (`const me = S`) and leave when it is no longer the current one. The same pattern
  exists in other continuations (weather reads, ground, procedures: several already compare `S?.ctx !== ctx`); not changed without a case.
- **D4** hardened: it measured the chips before the profile was there on a loaded machine (the chip is enabled when the profile is drawn).
- **Not proved, not touched**: D146 stays flaky under load (« redrawn four times at most » counts 5 once in a zone run; the cause of the fifth drawing is not isolated); the cost of `tipAt` per mouse move on a dense
  view (the hit lists are scanned linearly: not measured).

## A doubtful approach, chosen by hand, is dotted with its tag (11 Nov 2026, SOG-0232, the user: « oui, ajouter les approches en doute, mais avec un panonceau »)
- Fuel (Features SOG) lists a doubtful approach (`isDoubt`: status `doubt`, no name, `.NONAME.`; `frame/lib/procedures.js`, common) with its tag and never takes it by itself. **Map side**: once chosen it is
  drawn **dotted** (the way the missed approach is) and its label carries **« à vérifier »** (`procLabel`, `procs.js`); a sure approach is unchanged. In the Map's own choose mode doubtful records are still not
  offered (`choose.js`): the choice by hand is Fuel's. **Noreg** D171 (a sure approach solid and untagged; a doubtful one, and one without a name, dotted and tagged).

## The hold points from the names' zoom; the list of the spaces to the right of the stack from 440 px (11 Nov 2026, the user's answers of 10 Nov evening: SOG-0195, SOG-0163)
- **SOG-0195 « no entry »**: the user reads the red hold points as « no entry » and wants them earlier: shown (and named) from zoom 15, the zoom of the taxiway names, not 16 (the stands stay at 16). D112
  (red before: no hold at 15), capture `D112_holds_at_15_delivered.png`.
- **SOG-0163**: « dans le profil vertical »: the sheet of a space (`lv.js`) puts its card/list to the right of the stack from 440 px of sheet body (was 600), the stack taking 45 % of the width between 440 and 600
  (tight, two lines per space); under 440 (a phone) it stays under. D170 at 500 and 420 px, captures `D170_sheet_500_delivered.png`, `D170_sheet_420_delivered.png`.

## Aerodromes at a wide zoom: the rank does not depend on the country (10 Nov 2026, SOG-0227, capture 164151); the ground without names (SOG-0232)
- **SOG-0227 — cause** (found in the code, checked on the real files served by the user's launcher, read-only): the base has 80 zones (the US: 6 034 aerodromes, Canada 442…), all with a runway length and `public`;
  but `controlled` (the tower) and `afis` exist only in the SIA files (the AIXM parser); the FAA's, for one, has no such field. `AD_RANK` read the missing field as « no tower »: a small French field with a tower
  (1 000 + 400 + 120) outranked KJFK (1 000 + 442 + 100) and, at a wide zoom, where only the best of the view are kept, only the SIA's remained — Réunion, Guyane, Tahiti. It is the Map's rank, not the base.
  **Done**: a missing field is unknown, not « no » (`hasTwr`: the field when present, else deduced from the runway — hard, 2 000 m and more); the same rank for all countries. Noreg D168 (red before: KJFK 1 562 < LFXX 1 565).
  AeroDB: no change needed; adding the tower to the other files would refine it (said).
- **SOG-0232, ground side**: `proc/ground/LFST.json` (OpenStreetMap, 10 Nov) carries 213 taxiway lines and 55 aprons, **13 taxiways with a name** and no apron name: the Map has nothing to write. The ground
  panel now says it (« n taxiways of m have no name in the source (OpenStreetMap): they are drawn, not named »). D169.

## One path for a direct leg: the line, the marks and the great circle (10 Nov 2026, SOG-0233; captures 171614, 171816, 171826, 171832, KDEN BGNN LFST)
- **Three paths on the map**: (1) the solid line, straight between the route points — on a Mercator map that is a rhumb line, not the way a direct is flown; (2) the fine dotted great circle KDEN → LFST
  (SOG-0145, a reference for the whole route); (3) the marks « 1250, 1500… » (round dots with their NM), beside the solid line. **Which was right**: the **distance** — `distances()` is the great-circle
  length (haversine) of each leg — and the dotted great circle (the correct geometry of a direct); the solid line (straight on screen) and the marks' **positions** were wrong: `marks()` placed a mark at the
  fraction of the leg's distance by **linear interpolation of latitude and longitude**, which lies on neither the great circle nor the straight Mercator line (the offset grows with the latitude and the length
  of the leg: nothing at LFPO-LFML, ten pixels at Greenland). Not K156 (AeroDB): nothing changed in the calculation, the drawing never matched it.
- **Done**: a direct leg is flown on the great circle: `MapsRender.gcAt(a, b, f)` (slerp, longitude kept continuous) and `densify(points)` (a point of the great circle every 40 NM on a leg over 60 NM): the solid line
  (`drawRoute`, and the light drawing of a gesture) follows it, cut; the marks are placed with `gcAt`; the dotted great circle of the whole route is not drawn for a route of two points (it would lie under the line)
  and stays for a route with turning points (KDEN BGNN LFST: it is the comparison). **(a) Steps**: the round steps (5, 10, 25, 50, 100, 250, 500, 1 000, 2 500 NM) are chosen on the length of the route that
  is really in the view, measured along the great circle of each leg (`viewMarks`): a leg of 2 500 NM whose middle was outside the view counted for nothing (step 5 NM) and, with its middle inside, for all of it
  (step 250): the sudden appearance and disappearance. Measured: 5 to 12 marks in the view from zoom 3.5 to 8.
- **Noreg** D167 (KDEN BGNN LFST: every mark less than 2 px from the line at nine zooms, 5 to 12 marks in the view, the dotted one stays for three points and goes for two); capture `D167_gc_path_390.png`.

## Retouches: the rose's numbers capped, no countdown on the synoptic line (10 Nov 2026, SOG-0175, SOG-0138)
- **SOG-0175** (capture 150125: the « 18 » of the rose huge at a strong zoom): the numbers' height followed the graduation (up to 30 px); capped at 15 px (`aero_symbols.js`); D143 reads the sizes at 450 px of radius
  (red before: 30).
- **SOG-0138** (« prochain essai dans 578 s !! »): a build refused as too soon (the launcher's cool-down: one was just made) is not a failure. The line says « World synoptic built just now » with « Read again » (the
  layer is read again at once, and by the button); never a countdown (`atmosphere/world_build.js`; E18, red before: it said the seconds). After a successful build the layer was already read again at once.
- **Not done** (to say): SOG-0163 « déplacer la liste des airspaces à droite de la stack »: the wide layout of the sheet already puts the list to the right of the stack (`mp-lv-wrap`); I do not know which view the
  words mean (phone width? the card on the map?): asked.

## Wind barbs: 40 to 80 in the view at any zoom; where they come from (10 Nov 2026, SOG-0214)
- **Asked**: between 40 and 80 barbs on screen at any zoom; outside AROME the barbs of the model that covers the place, or nothing (« sur LFPO-KDEN toutes dans le même sens »); say where it comes from.
- **Done**: the list along the trajectory (one wind each 50 NM) is **thinned** by a stride when more than 80 are in the view, and **completed** with winds interpolated between two neighbours that were read (u/v
  components, temperature; `between: true`; never across a place without wind nor between two places more than 400 NM apart) when fewer than 40, at a pixel step corrected by what falls in the view
  (`windsInView`, `tips.js`). Noreg D166 (red before: 9, 5, 1, 1 barbs at zooms 4.5 to 9).
- **Where they come from** (read in the code): (1) the grid the vertical cut reads, when it is kept on the device (`gridWinds`): the model the route's middle picks, the covering model's cells only if already kept,
  a place outside the model's coverage is a « no wind here » (no arrow, said in the tip), never the same arrow repeated (SOG-0141); (2) without the cut's grid, Fuel's winds at the route points
  (`carburantWinds`) **interpolated linearly** between them — with few points over a long route (LFPO-KDEN: five points) the interpolation gives arrows that look alike. That is the likely origin of « toutes dans
  le même sens »: not a model, a straight line between two read winds. The interpolation I added is the same kind and does not hide it: the tip of a barb says its model/level/time when it has them.

## Ground names: one per taxiway, the aprons named, the alternate read (10 Nov 2026, SOG-0195 + SOG-0135, capture 150548)
- **The user**: at LFPO « L3 » four times and « L4 » three times in the same place; a name per main taxiway along its trace as soon as it shows; the names of the aprons (U, V, G, M…) before the stands (« roulez
  W47, LN pour parking M02 ») ; « no entry » earlier; the alternate's ground read too. **AeroDB** (fa112082c, K157): `proc/ground/<ICAO>.json` carries `twy` (ref then OSM name; no importance rank),
  `park` (`gate: true` for a gate), NEW `apron` (name, outline `line`, centre `point`), `hold`; files already read have no apron: « Try again » re-reads.
- **Done**: (1) the ways OpenStreetMap cuts a taxiway into share one name: one request per group (kind + name) on its longest visible stretch (three places along it), not one per way — the repeated « L3 »;
  (2) `apron` is a kind (sanitised with its outline and centre, chip « Aprons ») named at its centre from the names' zoom (15), **before** the stands (16); a `gate` is kept on the item; (3) the alternate
  of the flight is a ground aerodrome (`groundIcaos`), read by the Map itself like the others (SOG-0203).
- **Not done**: « no entry » earlier — I do not know what it names (a hold sign? an item name?): to say; the aprons' outline is not drawn (« jamais d'aprons remplis »), the name only.
- **Noreg** D165 (red before: `LF` six times in one drawing; the aprons U and V named at 15; the alternate in `groundIcaos`).

## A tap on a proposed route shows it, it does not take it (10 Nov 2026, SOG-0134 refused: clicking a route on the Map beside Fuel chose it and made Fuel's list vanish)
- **Ergonomics' ruling**: a click on a route on the map SHOWS it (highlighted) without choosing it and without making Fuel's list disappear; the choice is Fuel's own button « Choose » (Features SOG).
- **Done**: a tap (`altsTap`) pins the route as shown (`S.altShow`: drawn thick, full strength; a second tap releases it) and tells Fuel with a NEW window event `maps-route-alt-show`
  `{ index }` (`index: null` when released) so that Fuel can highlight its row; `maps-route-alt` (the take) is no longer sent by the Map's tap. A Map alone (no Fuel beside) keeps a way to choose: its
  list rows now show, and a « Choose this route » button under the list takes the shown one (`#fuel?ralt=<i>`, as before). A new computation (other lines) releases the shown route; a hover of Fuel's
  list (same lines) does not.
- **Delay after a second computation**: measured by D164, the new lines are in the Map's touch list within one frame of the event (the case demands under a second).
- **To agree with Features SOG**: Fuel listens `maps-route-alt-show` (not yet) and no longer takes on a Map tap; until it does, a tap in the double view is a highlight on the map only.
- **Noreg** D126 (a tap shows: `altShow`, the address untouched, the button takes; in the pane the event is `-show`, `maps-route-alt` never), D164.

## SOG-0173 refused again: what is known, what is not (10 Nov 2026, capture 155727)
- **The capture** (dual view, wide zoom, « Voies basses » ticked, complexity +1): low airways drawn only over the UK, the aerodromes everywhere. **Not reproduced**: the bench's pan and zoom-out gestures (D141,
  D163) never stroke an airway the full drawing would not. **Two readings**, none proved: (1) the airways really are at their threshold at rest (complexity +1) and only the region whose data was loaded
  shows them while the newly exposed area waits for the read at rest — a loading latency seen as « another zoom level »; (2) the light drawing repainting the lists of the last full drawing after a zoom change.
- **Done** for (2), a guard that is right in itself: the light drawing serves only within half a level of the zoom of the full drawing (`S.lightZoom`); beyond, the image copy alone. D163 keeps the zoom-out
  gesture (it was not red before: it is a regression guard, said as such). **Asked**: for (1), his zoom level and complexity when it happens, and whether the whole map fills at rest.

## The space chosen on the profile goes when another panel opens (10 Nov 2026, SOG-0192 refused again, capture 160820)
- **Cause**: the pastille « R 205 /11 FL115|FL195 · Fiche » of the legend capture is not a balloon (`hideTips` handled those): it is the strip of the block chosen on the profile (`S.selSpace`, SOG-0163),
  which nothing cleared when another panel opened. **Done**: `clearSel()` (profile_view) on the legend, weather, Layers and modes; the profile chip keeps it. **Noreg** D162 (red before: the legend).

## The alternate changed in Fuel is drawn at once (10 Nov 2026, SOG-0205 refused: the Map kept the dotted line to the old alternate)
- **Cause** (found by Features SOG): `sigOf` (`flight_time.js`), the signature `sameRoute` compares, did not hold `route.altn`: a write of the alternate alone looked like « only the progress changed »
  (`watchFlight` → `progressOnly`), `applyFlight` never ran and `S.route.altn` stayed until a remount. **Done**: `route.altn` is in the signature. **Noreg** D161 (double view, the alternate rewritten from outside:
  the Map has the new one within 2.5 s; red before).

## Three defects seen in the user's Chrome, Fuel beside the Map (10 Nov 2026, urgent; SOG-0134)
- **« ReferenceError: MapsRender is not defined » at each hover** (`tips.js tipAt ← hoverMap ← module.js`): the plain box (no MapLibre yet) listened from the mount, before `loadLibs()` had loaded the
  render core; `plainUi` now ignores the pointer until `window.MapsRender` exists, and a library that fails to load stops the mount with a notification (`libsFailed`) instead of leaving a half-mounted Map.
- **« Cannot read properties of undefined (reading 'w') » at `fitMap`** (the Map did not frame the flight, it opened on Brittany): `S.fit` was undefined when the base map loaded. `fitMap` leaves without an extent; the
  tiles start only for a flight with points or a mission view (`S.missionId && S.mission`: the mission over a flight (L1) had made `S.mission` true without a flight); `onLoad` drops a map created by a mount that
  is no longer the current one (`S.mapNew`). I could not reproduce the exact sequence on the bench: the guards and the causes found are those; if it comes back, the console with the time.
- **The artefact of a past A → B computation** left beside the chosen route while Fuel's list was empty: the layer lived until Fuel published an empty list. It is now also cleared by the Map as soon as the flight's
  route (departure, arrival, text) differs from the one it was drawn for — a route taken, edited, another flight — with one second of grace after the arrival (`alts.js current`).
- **Axis of the profile**: the names of the route's points at the right end of a tight route piled up (two rows were not enough); a name without room on either row is left out like the distance marks, the
  departure and the arrival kept (`lib/vertical_profile.js`).
- **Noreg** D158 (no exception: the plain box without libraries, a fit without extent; red before), D159 (the proposed routes go when the route changes; red before), D160 (no overlap on the axis; red before).

## The window of a flight keeps its two lists; a provided map is shown in place (10 Nov 2026, SOG-0196 refused again: « sur la vue carburant, on n'a qu'un bouton « carte de la mission » qui renvoie vers les cartes »)
- **Cause**: my L1 window (SOG-0193) replaced « Provided map » and « View » by a button that changed the address (`#maps?mission=<ID>`): beside Fuel that leaves Fuel. **Ergonomics' ruling**: the window gets its
  lists back; choosing a provided map shows it on the spot, without leaving Fuel. (I had kept the lists out because the flight view has no « view »: wrong, he likes them.)
- **Done**: the list « Provided map » of a flight's window starts with « Flight » (the flight view, the mission over it), then the maps of the mission; « View » is greyed on the flight (the flight's own view).
  Choosing a map (`showProvided`) puts the Map in the mission view in place — `S.missionId` set at run time, `applyMission` with `S.mapWanted`, the base swapped, the map framed — and **the address does not change**;
  « Flight » or the cross (`leaveProvided`) gives back the flight view (`applyFlight`, base and layers), the mission over it again. The two passages are serialised (a choice made during the previous waits for it);
  a flight read while a provided map is shown does not take its place (`applyFlight` leaves it). A mission opened from the address (Missions → « See on the Map ») keeps its window and its cross as they were.
- **Fixed on the way** (found by the cases): a tap before the first drawing called `S.toC` (undefined): « toC is not a function » (`tips.js`, a flake seen in D138 for a day); the light drawing without
  source (mission view, empty route) falls back to the full drawing (`draw.js`).
- **Noreg** D157 (in the double view: the map chosen in the window, address unchanged, Fuel still there, a live flight change leaves the map, « Flight » gives the flight back), D123 and D153 follow.

## Choosing a provided map frames it; the contours are there on real tiles (10 Nov 2026, SOG-0184 a and b refused)
- **(b) Cause**: the camera the user's gesture keeps (`keep.cam`) was keyed on the flight (`flightSig`), which is empty on a mission map: the same key for every provided map of every mission, so after a
  move or a resize the kept camera won over the extent of the map chosen — « sans effet, à part un clignotement ». `flightSig` is now `mission|id|file` on a mission map; D156 (red before: the map stayed
  at the user's spot).
- **(a) Contours**: proved on the real thing — the bench with the real network (openfreemap liberty, Terrarium tiles), SAR1's target map in VFR topo at zoom 10: the relief and the brown contour lines,
  the master lines with their altitude (« 2500 ») and the intermediate ones (capture `D147_vfr_contours_real_tiles_390.png`, written by a one-off probe, not kept in the suite: it needs the network). The
  user's launcher on port 8000 serves an older checkout (no `.mp-mb-theme` list in its Map yet: measured, read-only): what he sees there is that build, not this one.

## A mission map has the Layers boxes; its view changes only the base; the objects are the mission's and the boxes' (10 Nov 2026, SOG-0185 refused again, SOG-0184 c and d; it replaces what SOG-0171 and SOG-0183 said)
- **The user** (capture 160736): on a mission map the Layers tab was titled « Couches · T-084 · ISÈRE — … · Vue générale de la mission… » and showed only the complexity; he wants the boxes as on a flight's
  map, the title without the mission or the provided map (they are in the window); « Base only » is the base of the IFR view, not the VFR one; « on se souvient que c'est intéressant d'avoir le RTBA allumé
  et les hippodromes de ravitaillement sur les missions militaires ». **Ergonomics** corrected its own SOG-0171 line: the view changes the base and the base layers only; the objects stay whatever the view.
- **Done**: `effectiveProfile()` serves the mission map too (the view's profile `S.mbase` as the base, then the boxes: `layersNow()` under the key « mission », its own complexity); a view is a base
  (`themeProfile`: VFR topo = topographic base + shaded relief + contours; IFR = the IFR base; Base only = the IFR base without object) and the boxes decide the objects (airways, beacons, the families of
  spaces — RTBA is in « R / D / P / TSA… » —, the refuelling tracks, contours, cities…), as on a flight's map; a military mission (family other than commercial) has the refuelling tracks on at the start (not in
  Base only); the SOG-0171 override that took them out of VFR topo is gone. The corridor row (« around the flight only ») is hidden on a mission map: it means nothing there. The title of the Layers sheet
  does not repeat the summary (mission, provided map) on a mission map.
- **Noreg** D145 (boxes there, corridor row hidden, the title says neither the mission nor the map), D152 (the refuelling tracks of a SAR mission are on in VFR topo and IFR, off in Base only, the box acts;
  Base only = the base of IFR, no relief, no airway).

## The Map asks the ground of an aerodrome it has to draw, once (10 Nov 2026, SOG-0203: LFBD has no taxiway)
- **Cause** (AeroDB's survey): LFBD's ground was never asked (procedures read before SOG-0135); the state is `none`, not a failure, and the Map only offered a link to Fuel.
- **Done** (`ground.js autoRead`): the gesture lives where the need is seen: when the drawing has to show the ground of an aerodrome of the flight (departure, arrival, alternate) that the view
  shows, at zoom 13 or more, and its state is `none`, the Map asks the reading (`fetchGround`) itself — once per aerodrome and per mount —, unless the launcher says `reading`, `ok` or `failed`
  (`groundStatus`). The panel says « Reading the ground… » then the drawing comes (`groundChanged`), or « Ground not read: <reason> · Try again » (the button, never an automatic replay).
  An aerodrome the view does not show is not asked. The route computation may now run beside a ground reading (2f839cf99).
- **Noreg** D155 (asked once with state reading, drawn after; a launcher that says failed: not asked again).

## A flight that names a mission stays in the flight view; the mission is over it (10 Nov 2026, SOG-0193 L1, V3 § 10.47)
- **Before**: `deriveMission` put `S.missionId` for a flight that names a mission, so every `onMission()` branch switched the Map to the mission view and it lost the weather section,
  procedures, runways, ground, coverage, VFR, route lines, Édition, the Layers boxes and Fuel's proposed routes (the user: « pourquoi pas de météo sur la préparation d'une mission ? »).
- **Done**: `S.missionId` comes from the address only (`#maps?mission=<ID>`, from Missions: the mission view is kept to look at a mission without a flight); for a flight, `deriveMission`
  sets `S.missionAside` and `loadAside` reads the mission (shared `loadMission`) without touching route, profile or layers. The renderer takes a new `aside` parameter ({ points, zones, flat }:
  the zones in a light tint with their name, the points **with a role** — the others are the flight's) and changes nothing else (`mission` keeps its meaning of the mission view). The
  window (`.mp-mbar`) says the title, the id, the family and « The mission's map » (`data-mbo` → `#maps?mission=<ID>`, where the provided maps and the views are); the legend names the zone kinds
  and the roles. The wide-route forcing (`data.js`) tests `S.missionId` (it tested `S.mission`).
- **Not done** (other lots of § 10.47, Features SOG): the chip « Mission » in the head of the preparation and its pane (L2), the locked points in the Édition (L3, mine once Fuel writes `lock`),
  time on area (L4), « Quit the mission » (L5).
- **Noreg** D153 (flight view kept: Mode / Édition buttons, Layers boxes, weather tab, the flight's route; zone named and role points drawn over it; the window); D123 and D148 follow the window.

## A mission map's view does what its name says (10 Nov 2026, SOG-0171 reopened: « en vfr topo sur la vue générale, un fond IFR, des hippodromes de ravitaillement, pas de courbes de niveau »)
- **Causes found** (probe on a CAM flight, general and target maps, each view): (1) the base never followed the view: `setTheme` and `applyMission` replaced `S.profile` but only
  `setPreset` (the flight's mode) swapped the MapLibre style, so a view chosen in the banner (or another map of the mission) kept the style the map was born with: « VFR topo » on
  an IFR base; (2) the studio's `vfr-detail` profile carries `aarTracks`; the flight's VFR mode overrides it with its layers (on in CAM only), a mission map did not: refuelling
  racetracks in « VFR topo »; (3) the mission's « VFR topo » had no shaded relief (only the flight's Topo mode has it); (4) `relief()` waited for `isStyleLoaded()`, false at the
  `style.load` of a `setStyle` (the sources still loading): the relief was never laid after a style change (the flight's mode change too).
- **Done**: the base follows the view (`restyle`: `setStyle(…, { diff: false })` when the profile's style changes, so « style.load » always comes and lays the relief; the diff of two
  styles would remove our own layer without a word); `themeProfile('vfr')` = the VFR profile + `hillshade` and without `aarTracks`, `natTracks`, airways; `relief()` no longer waits for
  `isStyleLoaded()` (a style not yet set refuses, the laying is taken again at its load). The general map still opens in the flight's view (SOG-0171): the banner says the real view and
  the chosen one applies.
- **Noreg** D152 (general and target maps, under a CAM flight: IFR first, then VFR topo → base really swapped, relief laid, no refuelling track, no airway, contours; back to IFR → base
  swapped back, relief gone); capture `D152_vfr_general_390.png`. The real tiles (liberty, Terrarium) are seen only on the user's workstation.

## The complexity cursor is back where it was on a flight's map (10 Nov 2026, SOG-0183 refused: « il a été déplacé dans le cas général ! ce n'était pas le propos »)
- **Cause**: cc6b3fb05 split the Layers content in three blocks to show the cursor on a mission map; the middle block (`.mp-layer-cx`) was a plain grid item, so the cursor's line was
  squeezed into the first column (170 px of 354 at 390) instead of spanning the content. The other blocks were already `display: contents`.
- **Done**: `.mp-layer-cx` is `display: contents` like `.mp-layer-set`: on a flight's map the content is as before cc6b3fb05 (the corridor box, the cursor on the whole width, the boxes,
  « Reset all »; compared on captures: `tests/v3/shots/D17_layers_390_before_cc6b3fb05.png` from a worktree at cc6b3fb05^, against `D17_layers_390.png`); on a mission map the cursor is
  at the top of the content on the whole width (`D145_layers_mission_general.png`), nothing else shown.
- **Noreg** D17 (the cursor's line spans the whole width of the content; red before: 170 px), D145 (the same on a mission map).

## The proposed routes tell what each stretch is (10 Nov 2026, SOG-0134 refused: « moche… uniformément de la même couleur, très gros, sans légende »)

- **Ergonomics' decision**: (a) the line has the width of the flight's route, the chosen solid, the others faded; (b) the style says the nature of the stretch: airway = solid
  with its name along it, DCT = dashes, FRA = dots, SID / STAR = the procedures' tint, fault = red; (c) the chosen route's points marked and named, decluttered when wide; (d)
  a short collapsible key in the list's card; (e) hovering a line on the map highlights it; the same codes as Fuel's Route screen.
- **Contract asked of Fuel** (Features SOG, additive, same mapping as `faulty` / `control`): per segment `via` (airway ident, `DCT`, `FRA`, '' unknown) and `layer`
  (SID | LOW | HIGH | FRA | STAR | APP | ''); `ids` already there. The Map reads them when present and draws as before without them; the cases publish them by hand.
- **Conflict settled by me**: SOG-0161 asked incomplete = dashed, fallback = dotted, and this one DCT = dashed, FRA = dotted. Both cannot own the dash. When the nature is
  known the dash is the nature's and a not-fully-checked stretch is drawn **thinner** (0.6 ×; the key says it); a route that does not say its nature keeps the SOG-0161 dashes.
  To be confirmed by the ergonomics session.
- **Choices of mine**: widths 4 px / 6.5 px (the route is 4 px on the map, 7.5 px with its halo); the key's words « Voie (son nom le long du trait) », « DCT (direct) »,
  « FRA (route libre) », SID, STAR, « Approche », « Faute » — to match Fuel's Route screen (asked of Features SOG); names along the line only on the chosen and hovered routes
  (the others are faded: names would clutter); a point of the chosen route is named only if its name finds room; the hover also highlights from the list's rows (as before).
- **Not done**: no name for the SID / STAR along the line (their tint is the key); at wide zoom the intermediate points are dropped, not summarised; the end-to-end with the
  engine's real `via` / `layer` (not published yet).
- **Noreg** D140 (the width, the airway solid, the SID's tint, the DCT dashed and thinner when not fully checked, the FRA dotted and faded, the fault red, the airway's name and
  the entry / exit written, the key folded in the list and in the map's legend, the hover of a line on the map: highlighted, drawn thick, released); D126 and D136 follow the new widths.

## « New flight » empties the map (10 Nov 2026, SOG-0194, the Map's part)

- **Seen** (Features SOG, capture of N14): Fuel's « Nouveau vol » empties the flight's file, the profile says « no flight », but the route stays drawn on the map. Cause: `draw()` returned at its first line when the route had
  no point, **without clearing the layer** (`!S.route.points.length`), so the previous image stayed (and the touch lists, the light drawing of the next gesture and the kept frame still held the old route).
- **Done**: a flight with no point redraws the layer **blank** (`blank()`: cleared, `lightSrc`, `lightPaths`, `frame` and the hit lists emptied); the live read of the flight (300 ms after the write) applies the empty flight
  as before. Noreg D151 (the route drawn, the flight written empty, the layer blank within 4 s, the lists empty; red before: the old image stayed).
- **Not done**: the 300 ms of the live watch is the delay between the tap and the empty map (« à l'instant » within a third of a second).

## D42 follows the round step of the marks (10 Nov 2026, after SOG-0177)

- D42 (« the profile follows the flown path ») measured the NM marks `[50, 100, …]` of the old fixed step. SOG-0177 made the step round and dependent on the visible length (5 NM in D42's close view, 78 marks over the
  390 NM of the flown path, a dozen at most on the screen): an **intended change of the case, not a regression of the profile**. The case now checks that the marks come from the flown path (`S.marksPts` as long as `S.route.flown`),
  start at the step, are regular and stop before the end.

## The taxiway lines one level of zoom earlier (10 Nov 2026, SOG-0195, first part)

- **Asked** (the user: « TWY : enfin ! apparaissent trop tard au zoom. pas de label. pas non plus de labels des parkings… mêmes règles que les VOR/ILS: les importants d'abord, puis les moins importants,
  et on finit par les gates si on a l'info »): lines one level earlier; names by order of importance (runways, main one-letter taxiways, secondary ones, apron zones, stands), decluttered, the complexity adding some.
- **Done now** (the part that needs nothing from AeroDB): `Z_LINE` 14 → 13 (the lines of the taxiways, the light drawing too); the names stay at 15, the stands and holds at 16. D112 follows; D68, D114 (cost at zoom 15) unchanged.
- **Waiting**: the names by importance and the apron / stand names wait for AeroDB's report of what the ground layer carries as names (the ergonomics asks it); not coded.
- **To see on his workstation** (the bench has no real ground data except the LFPO fixture): LFPO at zoom 13, the look of the lines and the cost with the real file.

## The map's balloon does not outlive what it was about (10 Nov 2026, SOG-0192)

- **Seen**: with a balloon on a space open, the « i » chip opens the legend and the balloon stays (tapped balloons have no timer; the hover ones wait 5 s after the pointer leaves).
- **Done**: the balloon of the map (and the card of a point) goes when a content opens in the sheet (a new key: `openData`), when a chip of the line is touched (profile, weather, « i »), when the modes panel
  opens (`toggleModes`), and as soon as a mouse pointer leaves the map (no more 5 s there for a balloon already tapped open; the hover balloon keeps its 5 s only if the pointer stays on the map).
- **Noreg** D150 (the balloon is shown, then each action: gone; red before).

## One tab, one role: the mission window is the only place of the mission (10 Nov 2026, SOG-0185 c)

- **Decided** by the ergonomics from the user's capture of the mission window (the one he likes): that window is the **only** place for the choice of the mission, of its provided map and of its view; the Layers
  tab loses « the choice of the flight / of the mission » (`.mp-picks`, `S.pickEl`, `S.mapPickEl`, `fillPick`) and keeps what is shown (complexity, « Around the flight only », the boxes); the modes panel does not change;
  my proposal to move the families of spaces into the modes panel is dropped. The Layers button is « Layers » on a mission map too (it was « Map to show »).
- **Consequence** to know: from a plain flight map there is no more list to open a mission: a mission opens from Missions (« Voir sur la Carte ») or by itself for a flight prepared from it; the cross of the window gives the
  flight back. The journey J6 (P6) now opens the mission map by its address.
- **Noreg** D149 (no choice in the Layers tab of a flight map nor of a mission map, the button's title, the two choices in the window; red before).

## The mission window that « jumped » (10 Nov 2026, SOG-0196)

- **Reported**: in « Préparer » (the Map beside Fuel) the window of the mission (title, provided map, view, cross) no longer shows on the Map. The ergonomics suspected one of the lot of noon.
- **Looked for**: none of the five commits (cc6b3fb05, 70d25a01e, 8952622c1, fe47db9a6, a51af622e) touches the window: `bannerFill`, `deriveMission` and the markup are unchanged since 94d10be85 (SOG-0171, which
  he had validated), and the case D123 and a new one see the window at HEAD, in the double view too, when the mission is in the list. **I could not name the commit.**
- **Measured on his launcher** (the Map alone and the pane, a fresh local profile, his flight naming T-103, read only): on a cold profile the window is absent, both on `#maps` and on `#maps?pane=1`, even after
  a reload; it shows after a few loads (the repository's tree, `data.list('missions/')`, answers only once a pass has kept it: `remote.tree`). `deriveMission` asked the list once at the mount and never again.
- **Done** (the cause I can show): the flight names a mission the list does not give → `S.missionWanted`, a watch on `missions/`, `retryMission()` when the list changes: the Map puts itself on the mission
  without a reload. If his window is still missing with a warm tree, I need what his flight says (`mission`), the hour and the address of his Préparer view.
- **Noreg** D148 (the mission unknown at the mount: no window, remembered, watched; the file arrives: the window appears, with the two choices; the double view; red before: never watched).

## The VOR rose, one large circle as on the charts (10 Nov 2026, SOG-0175 reopened)

- **Reference** (the user's captures 121252 PON, 121330 MLN, 121739 DVL, IGN OACI): one fine circle about 5 NM in radius on the ground, ticks inwards every 10°, longer every 30°, the numbers 0, 9, 18, 27
  only, inside, along the circle, a solid point inwards at the four cardinal points, the arrow of magnetic north from the station to the 0. My first reading (two circles, outside numbers every 30°, arrows
  outwards) was wrong: « doubler le cercle » meant twice as LARGE.
- **Done**: exactly that; **retained ground radius: 5 NM** (what the user estimated; the old rose was about 4 NM at the zoom where it first appears, 19 px at 180 px/deg, and fixed in pixels), scaled by
  the company's `roseSize` / 3.2; below a 36 px radius no number (the circle and ticks stay); the whole rose turned by the station's declination as before.
- **Also** (ergonomics, seen on D146 at 390): while the sheet of a space is open the weather and legend chips give their place to the title (they come back on closing); only the profile chip stays.
- **The 9 at the east** (ergonomics' doubt: it read « 6 »): checked, it is a 9 rotated 90° clockwise (loop outwards), the exact mirror of the 27 at the west (−90°); at 8 px it looked like a 6, so the numbers are now
  1.5 × the height of the long graduations (font 2.1 × the tick, bold, 8 px at least) and D143 checks the angle of each of the four (0°, 90°, 180°, −90°) and their places. The 18 reads upside down on screen (« le 18 se lit depuis le centre »).
- **Noreg** D143 (one circle at the given radius, the four numbers exactly, declination, no number on a small rose, 5 NM at 200 / 400 / 800 px per degree; red before: two circles, eleven numbers); capture
  `tests/v3/shots/D143_rose.png` (the rose beside a route).

## Contour lines in the VFR topo view (10 Nov 2026, SOG-0184, regression from V2)

- **Relevé**: in V2 (`apps/cpco/map_parser.html`) the `contours` layer belongs to the profile (only « VFR détaillé » ticks it) and the `topo` base was **OpenTopoMap, whose raster tiles carry the contour
  lines** (« OpenTopoMap — relief et courbes »). V3 replaced that base (the host is outside `meta.net`; `STYLES` has no `topo`: the target maps were on the plain style) and draws its own lines
  (`contours.js`, marching squares on the Terrarium tiles) **on flight maps only**: `!mission && L.contours …`. The VFR and Topo modes of a flight turn the `contours` box on by default (zoom threshold 9);
  a mission map never asked for them, so the VFR topo view that SOG-0171 made for the target maps had none.
- **Done**: a mission map asks them when its view wants them (VFR topo; a studio profile with `layers.contours`); the master lines alone, the intermediate lines 1.5 level of zoom closer (`minor`, no new
  threshold key to explain in the tune page: the intermediate ones follow the layer's threshold), the Complexity cursor shifting that zoom; drawn before the overlay, so under the spaces and the route
  (alpha .75 / .45, 1.1 / .6 px).
- **To see on his workstation** (the bench has no tiles: the cases check that the layer is asked and with which lines): the real Terrarium tiles (AWS, `meta.net`), the look of the lines under the spaces,
  the CPU at a close zoom with the intermediate lines.
- **Noreg** D147 (VFR topo mission map at zoom 12: asked with the intermediate lines; zoom 10 at a middle complexity: masters only; the IFR view: none; back to VFR topo: asked; red before: never asked on a mission).

## The sheet of a space: one drawing, a view of the profile tab (10 Nov 2026, SOG-0185 (a) and (b); (c) proposed apart)

- **Measured** (bench, 390 and 1 280, from the first tap on a block to the rest): the body of the sheet is built once (two DOM writes in one frame), no later replacement of the graph node, the
  sheet's panel changes height once (1 280: 246 → 237 px at about 70 ms), the map's overlay is redrawn 2 times after the first tap (the choice, then the open) plus once more when the box settles; the
  profile canvas is hidden while the sheet is open. The blinking of the user's machine is **not reproduced** on the bench (no tiles, little data): what I could remove: the first build of a body that
  had just appeared was made with a 360 × 200 default and replaced by the settled one 130 ms later (it is now rebuilt at once in the same frame when its size differs, `openData`); the card was
  rewritten each time (now only if it changes). If it still blinks on his machine, I need his capture with the time.
- **(b) Done**: the sheet of a space keeps the chips of the drawing with the profile chip pressed, its title and its cross; the Layers icon is no longer the one it sits under; the profile chip closes
  it. Noreg D146.
- **(c) Not coded**: the split between the window over the map (« Préparer le vol » view) and the Layers tab is proposed apart, before coding, as asked.

## The complexity cursor is back on the mission maps (10 Nov 2026, SOG-0183, regression of SOG-0137)

- **Where it went**: SOG-0137 hid `.mp-layer-set` as a whole on a mission map, and the cursor was inside it; and the mission drawing ignored the setting (`detail: mission ? 0 : …`, the zoom
  not shifted, `atZoom` and `byZoom` skipped for a mission): even visible it would have done nothing.
- **Done**: the cursor leaves the hidden set (`.mp-layer-cx`, always shown); a mission map has its own key (`modeKey()`: `mission`) so that lowering it does not change the flight's complexity,
  and starts at +4 so that a mission map looks as before until the user spares it; the mission drawing follows the zoom shifted by it and the thresholds of the zoom × complexity table; the
  counters `zoom.kept` are given for a mission too. `reprofile()` no longer replaces a mission's profile (its view) by the flight's.
- **Not done**: « Tout remettre » is not offered on a mission map (its boxes are hidden); the setting is per device for all mission maps, not per map.
- **Noreg** D145 (cursor shown, +4, boxes hidden, acts: eight levels of effective zoom, the flight's setting untouched; red before).

## The proposed routes write nothing over the flight's route (10 Nov 2026, SOG-0134: the ergonomics' reading of D140's capture)

- **Seen**: the chosen route's points were named in black over the violet names of the flight's route (LFRS twice, AAA over LUGEN, BBB over NEPIX, the DCT dashes across NEPIX); in use the
  chosen route is the flight's route: everything would be written twice.
- **Done**: no mark nor name for a point the flight's route already has (identifier or place); the flight's labels (names, NM marks, TOC / TOD: `S.routeLabelRects`, view coordinates) are
  the first rectangles taken, the strokes are clipped around them (even-odd clip), the names are written after the strokes, with their halo; the airway's name tries five places on either
  side of its stretch; no room, no name. The list's tag « faute » is « écart » (the common table's word). The thin line's meaning is one line of the key (« Trait fin : non contrôlé en entier »).
- **Also** (D139 at 1 280): « UNL » on the scale no longer overlaps the graduation near it (the graduation gives way).
- **Noreg** D144 (chosen = the flight's route: no name equal to a route point, the clip used, no name over a route label; a chosen route of its own: its points named, no overlap; red before:
  UN10, LFRS, LUGEN, NEPIX, LFML written again). D140 and D139 now write their captures (`tests/v3/shots/D140_routes_<w>.png`, `D139_sheet_<w>.png`), D143 the rose (`D143_rose.png`).

## The proposed routes' natures come from the common table (10 Nov 2026, SOG-0134, after Features SOG's 605def6c1)

- Features SOG wrote `frame/lib/route_legend.js` (`NATURES`, `natureOf`, `labelOf`, `legendHtml`; theirs alone) and publishes `via` / `layer` per segment in `route_alts.json`
  (605def6c1). The Map now reads the nature, the words and the patterns from it: `RL.natureOf(via, layer)`, `RL.NATURES[i].dash` / `.label` / `.hint` / `.tint`; the keys `altLg*`
  of `texts.js` are removed except the thin line's. Two words changed from mine: « Écart aux règles » (the Route screen's word) for the fault, « Voie (nom le long du trait) ».
- **Behaviour change**: a fault no longer turns the stretch solid: it keeps its pattern (dashes / dots) and takes the red tint, as the table says. DCT is 8-5 px dashes and FRA 2-4 px
  dots at scale 1 (before: 3 × and 2 × the width).
- **Noreg** D140 closes the loop: the key's words and the dashes drawn are the table's.

## The sheet of a space keeps its stack of levels (10 Nov 2026, SOG-0163 refused again; captures 103950 / 103959 / 104008)

- **Seen**: the open sheet left an **empty scale** and the card went out of the screen. Cause: the graph was `position: sticky` inside `.mp-lv-body`, a
  box that ended before the card; scrolling to the card (`showIn`) scrolled the graph out of its own box, leaving only the bottom of the scale.
- **Ergonomics' decision** (the user proposed, the session decided): the sheet keeps a useful column of levels, the stack of the spaces of the point as
  blocks floor → ceiling on the FL scale **framed on their limits** (never empty), the chosen one highlighted, a tap on a block changes the card; the
  card beside the stack when wide, under it on a phone, scrolling in the sheet's height.
- **Done**: `.mp-lv-wrap` (stack + side) so that the sticky stack's box is the whole content; `data-wide`; the card's top is scrolled to just under the
  stack; the scale framing (`lo0` / `hi0`, 2 000 ft at least); `.mp-lv-sel` and the tap on a block (`markSel`). Found by the case: the list of the sheet opened by
  the « Sheet » button was read at the cursor, which the mouse moves on its way to the button over the profile: the stack held one space instead of the
  point's; the list is now kept at the first tap (`S.selList`).
- **Not done / to know**: on a phone at the default sheet height the stack takes 96 px and the card gets the rest (it scrolls; expanded, more); the case's
  captures are in the test bench (no tiles).
- **Noreg** D139 (390 and 1280: two spaces, one highlighted, the stack in view and every block drawn, card under / beside, still in view when the card is
  scrolled to its end, nothing scrolls outside the body, a tap on the other block changes the card, a stack of an FL195 | UNL space framed without SFC);
  D28 now measures the « Aussi ici » line after the list (the box `.mp-lv-body` is gone).

## The view of a mission map, by its use (10 Nov 2026, SOG-0171: the user's reserve on the mission sheet)

- **Asked** (the user: « on affiche les cartes selon différents thèmes : VFR topographique sur la carte « cible » d'un SAR ou HEMS… sur une commerciale,
  non, mais sur du SO, oui ») and decided by the ergonomics session: (1) the map opens in the view of its use, the YAML `profile` first; (2) target,
  detail, detail_rdv and zone maps of a non-commercial family in VFR topo, the general map and a commercial mission in the flight's view; (3) a three-way
  « View » selector in the banner (VFR topo, IFR, Base only), kept per mission map on the device; (4) closing the banner gives the flight's view back.
- **Found on the way**: the built-in `vfr-detail` profile named a base, `topo`, that the style table does not know (`STYLES`): the target map was drawn
  on the plain default style, not on a topographic one. VFR topo is now the Map's own VFR profile (`liberty`), so the target map really is topographic.
- **Choices of mine**: the family is the mission's **folder** (`missions/<letter>_<FAMILY>/`, already used by the banner), not a field of the YAML or a
  parameter of the link (Features SOG agreed: the file is the one truth; a `type=` in an address can lie); commercial = family COMMERCIAL, COMMERCIALE,
  CIVIL or CIVILE (the data repository has no commercial folder today: any other family is operational, as asked « everything but commercial »); the
  profile of a map that carries one is a fourth, first choice in the selector so that « the YAML wins » stays reachable after a change; « Base only »
  keeps the mission's points, zones and path and drops airways, beacons, aerodromes, obstacles, VRP, cities and spaces; the retained choice is dropped when
  it equals the use's view; approach maps with no YAML profile follow the flight's view (they used `vfr-simple`: not in the decision). The selector adds a
  line to the banner (about 60 px at 390).
- **Not done**: the zoom thresholds the company sets per mode (`repoZoom`) do not apply to a mission map (only the built-in ones); a mission of a
  family named otherwise than in the folder (a YAML `type` / `subtype`) is not read.
- **Noreg** D138 (SAR target → VFR topo; SAR general → the flight's view; commercial target → the flight's view; the YAML profile first and offered; the
  choice kept after a reload, dropped when back to the use's view; closing the banner).

## Route weather, the gesture made honest (10 Nov 2026, SOG-0139 refused)

- **Measured**: measured on the user's launcher, the Map alone, a fresh local profile, his real
  route (LFPO → LEMO, 776 NM): one tap reads the forecast in 2.6 s (4 POST `/__setup/net`, one long task of 83 ms); ten taps 0.12 s apart are
  also one reading (the chip is a no-op while the weather view is open). With the launcher's relay answering after 25 s (simulated) the page
  stayed alive but said only « Reading the stored forecast… » (a wrong text: it was reading the source) with no time, no busy state, and the
  failure came after 25 s: the symptom « the button stays blue and I do not know what the launcher does ». Not reproduced as a freeze on a
  healthy network; what is closed is every silence: text, seconds, busy chip, one reading, the 20 s limit, the reason of every end (including
  the cases that used to fall back to the blue button without a word: an empty answer, no cruise level, a failure of the computation).
  Not done: cancelling the network request itself (the store has no abort; the late answer still fills the reserve for « Try again »); the
  launcher's own relay timeout (20 s per call, several calls in parallel through one origin) is not changed here. Noreg D137.

## The ground panel says why a reading failed (10 Nov 2026, SOG-0046 / 0135 refused: « rien »)

- **What happened** (AeroDB): the launcher started the ground reading after LFPO's procedures and wrote nothing; the failure was swallowed, the panel kept the sentence « read the
  procedures to get the ground ».
- **Done** (the panel's side of `AeroDb.groundStatus`, `on('change', { ground, groundFailed })`): `reading` → « Reading the ground… »; `ok` → « Ground read with the procedures of <date> »;
  `failed` → « Ground not read: <reason in the pilot's words> (<the launcher's message>) » and a « Try again » (`AeroDb.fetchGround`: the ground alone, no procedures read again);
  `none` → the sentence and the link as before. The status is read when the panel opens and on every `change { ground }`; the message is bounded (160 signs, no markup).
  Noreg D135 (failed → phrase + Try again → reading → read → taxiways drawn; the announcement reaches an open panel; red before).
- **Not done**: the retry's own progress beyond « reading… »; the Overpass `wait` (seconds) of a `too-soon` is not shown; no automatic retry (AeroDB retries a busy Overpass twice).

## The ground is read with the procedures, no button of the Map (9 Nov 2026, SOG-0135 — replaces the button of the entry below)

- **Seen**: the user did not find the « Read from OpenStreetMap » button and wants the ground read **with** the procedures, not one more
  button (ergonomics session). AeroDB reads the ground right after `fetchProcedures`; the Map's side: the button, its running state and
  its refusals are gone (`fetchFor`, `noneHtml`'s button, `gFetch*` / `gE*` texts, `fetching` / `fetchErr`).
- **Now**: without a file the panel says « Read the aerodrome's procedures to get the ground » and links to Fuel's procedures of the
  right side (departure or arrival, from the flight); with a file it says « Ground read with the procedures of <date> » (`cycle`, kept by
  `sanitize`; shown as the ISO date).
- **Order of the pushes**: AeroDB's reading of the ground after the procedures (`0e0af0866`) went first, then this panel: pushed the
  other way round nobody could have read a ground for hours. The Map listens to `on('change', { ground: ICAO })` and reads the file
  again (`groundChanged`), so a panel opened on « Read the procedures » shows the ground when it arrives. The refusals of the ground
  reading, said until now by the panel, have no place on the Map any more: they belong to the reading of the procedures.
- **Test limit**: D120 calls `groundChanged` itself and checks by source that `module.js` calls it on `e.ground`; AeroDB's emit is
  not driven (it needs the launcher).
- **A test lesson**: D115 hovered a row with a synthetic event while the real pointer already rested over it (the new sentence above
  the rows moved them): the highlight was already set, nothing was redrawn, 0 strokes. D115 now moves the pointer away and clears the
  highlight first.
- **Noreg** D120 re-aimed (no button; the sentence and the link; the date; no link once the file is there).

## The ground layer had no way to get its data (9 Nov 2026, SOG-0046 step 2; the button was removed the same day, see above)

- **Seen**: the user ranks the taxiways first, yet the whole layer was already on v3 (lines from zoom 14, names from 15, stands and holds
  from 16, list, filter, highlight, runway rows; D112–D115). Cause found by searching the callers: **nothing on any screen called
  `AeroDb.fetchGround`** (only `aerodb.js` and its tests) — « the pilot's gesture from Data » was never built. Without
  `proc/ground/<ICAO>.json` the Map draws nothing and the « Ground » button of the aerodrome card ended on « No ground data ».
- **Decision**: the gesture lives where the dead end was, in the Map's own panel (this session's domain): the panel of an aerodrome
  without a file offers « Read from OpenStreetMap (~30 s) ». The page contacts nothing itself (the launcher's job does the one Overpass
  request, `ground/fetch`); refusals are said, never silent; on success the file is read again and the layer redrawn. A launcher
  message is cut and stripped of control characters and `<>` before it is shown (`esc` on top).
- **Not done**: the same button in the Data page (outside this domain; the ergonomics session may want one there too); the progress step
  of the job is not shown (its text is the launcher's, French only).
- **Noreg** D120 (the button, running state, the three answers « too soon 12 s », « no launcher », ok; the rows and the drawing come
  with the file; red without the code).

## Shift + drag: a rectangle on the profile (decision 1.7 of the roadmap point, 6 Nov 2026; SOG-0005)

- **Asked** (the user, 5 Nov, 21:59: « je veux pouvoir cliquer / glisser »): select a portion of the profile by dragging. On the whole
  flight the plain drag is the reading cursor (SPEC § 8.6), so the selection cannot be the plain drag.
- **Decision** (the ergonomics session, the user deciding): rule 20 of V3 § 7.1 amended — **Shift + drag** traces a rectangle and zooms
  it, on the whole flight or a tight window; the plain drag stays the cursor (whole) or moves the window (tight); the double click stays
  the way back. Three lines for § 7.1: (1) Shift + drag = rectangle of distances, zoomed at the release, at least 5 NM; (2) the plain
  drag and the double click keep their meaning; (3) a Shift + click without a drag does nothing.
- **Code**: `lib/axis_window.js` (`sel`, `onSelect`, pointer captured so the rectangle follows the mouse outside the drawing; the press
  is not seen by the caller: no cursor, no drag); `profile_view.js` draws the band on the cursor layer (`S.axSel`, `drawCursor`). The
  weather cut and the cut of the sheet share the helper and zoom at the release without a band. The rectangle is on the distance axis
  only (the altitude scale refits to the window anyway).
- **Noreg** D111 (whole: plain drag = cursor; Shift + drag shown then zoomed to the rectangle and gone at the release; again in the
  tight window; a Shift + click does nothing; the double click comes back; fails on origin/v3).

## The drawing overflow back to 0 (decision 1.1 of the roadmap point, 6 Nov 2026)

- **Seen**: the 5 % overflow of the drawing (1 Nov, « mur invisible ») cost about +1 ms at rest (VFR, z9, A/B against origin/v3), over
  the rule of ±0.5 ms; reported to the ergonomics session, who put it to the user.
- **Decision** (the user: « oui » to the cost rule over a comfort not asked for): `OVER` = 0 in `draw.js`. Nothing else changes: the
  mechanism (canvas = view + `OVER` per side, labels kept to the view, screen drawings and hit lists in view coordinates) stays,
  one constant brings it back; the wall at the edge during a pan is back, until the full drawing at the end of the gesture.
- **Noreg** D97 re-aimed: the drawing is exactly the view (canvas = view, the last image covers the view, no label outside); the pan
  of 4 % no longer asserts a covered band. D68 (cost of a dense pan, under 16 ms an image) unchanged.

## The wheel on Fuel's profile (SOG-0005 reopened; user, 5 Nov 2026 at 21:59, checked 6 Nov)

- **Seen**: « toujours pas de zoom sur le profil vertical ; je veux pouvoir cliquer / glisser, ou utiliser la molette et déplacer en
  cliquant-glissant ; peut-être que ça fonctionne sur un téléphone, pas sur ordinateur ». Checked by hand on a computer (built-in
  Chromium, real mouse events): in the Map sheet the wheel, the drag of a tight window and the double click all worked; **in Fuel
  the wheel alone did nothing** — the document scrolls (1304 px for 900) and `pageScrolls()` answered « the page's » for a profile
  that is in `aside.f-pane` (`position: sticky`), which stays in place while the page scrolls beside it. On a phone the gestures are
  fingers, not the wheel: hence « it works on a phone ».
- **Decision**: `pageScrolls()` stops at the first sticky or fixed ancestor (after the check of a scrollable one): the profile is then
  not under the page's scrolling, and the plain wheel zooms it. A profile inside the scrolling flow keeps the wheel for the page
  (D107). The same five designs share this pane (checked: sticky `f-pane`, page that scrolls, in each). A rectangle drag on the whole
  flight is **not** added: on a whole flight the drag is the reading cursor (SPEC § 8.6); proposed to the ergonomics session apart.
- **Noreg** D110 (Fuel's pane: page that scrolls + sticky pane; the plain wheel zooms, the page does not move, a drag moves the tight
  window, a double click restores; fails on 94849e74b with the window unchanged).

## The vertical path, its transitions, the height at the cursor (user, 4–5 Nov 2026, SOG-0006 / 0008 / 0002)

- **« Le vpath ne s'affiche pas »**: two causes found. (1) A write of the flight that changed only fuel's performance (rates,
  `tocNm`, `todNm`) left the profile as it was (the signature `sigOf` knew only `profile.path`): the path of the previous
  aircraft stayed. Now part of the signature. (2) Without a cruise level there is nothing to draw and nothing was said: the sheet
  now says what is missing, with a way to Fuel; on standard rates it says the path is estimated.
- **Transitions**: one list (`plan.steps`) for both views, not two computations; TOC / TOD unchanged. The contract with fuel stays
  `profile.path`: no new publication to ask for (Features SOG informed).
- **Height**: the profile reads the planned altitude and the relief AMSL; the height above ground is their difference at the
  cursor and the unit is written. The plan computed by the Map (rates, fuel's TOC / TOD) starts and ends at the terrain of the first and the last
  sample (the aerodrome's ground), so a path never starts at 0 ft under a field at 1 000 ft when the relief is known (without
  it, at 0: « relief unavailable » says so); fuel's `profile.path` carries its own ends.

## Airways, unregulated classes and the ceiling deduced on the profile (user, 4–5 Nov 2026)

- **Asked**: show the airways with their names on the profile; where a TMA (class D) crosses an airway (class E), show the TMA; a
  class F space covers nothing (SOG-0001). Then, on the cut of KSET → KDOV: the class E5 blocks from 1 200 ft to the top of the cut
  with their labels over TOC / TOD.
- **Decision**: one rule, « the most restrictive space wins at each abscissa », in the order of the classes (A > B > C > D > E;
  F and G covering nothing; zones R, P, D as a class C): the airway is a block only where nothing of a higher class covers it. A
  French route under the CTAs of the ACC (class D from FL115 to FL195) therefore shows few airway blocks: it is the rule at work,
  not a gap (T544 from Toulouse is covered along its whole length).
- **Why E, F, G are light and last**: they are not volumes to respect; drawn as the others they hid TOC, TOD and the plan. Their
  label is the profile's lowest rank, after the airways'.
- **Data**: aerodb caps the E5 spaces at 17 999 ft (`capped: 'classA'`); the card says so, the profile does not.
- **Security (audit 157)**: the airway records and airspace limits are read as finite numbers and strings cut to 12 characters
  (`airwayBlocks`), the card writes the record through `esc`.

## Aerodromes by importance (user, 5 Nov 2026)

- **Seen by the user**: the US at z5 (KSET → KDOV) covered with dozens of big crossed-circle symbols, 14 px, over the route; in
  France at that zoom a handful.
- **Cause**: the aerodromes were all drawn, thinned only by the collision of their symbols, at a fixed size; a dense country shows
  hundreds, and the rank was the tower and the runway length with no cap.
- **Rule** (SPEC § 3, « Aerodromes by importance »): a score, the first N of the view, the route's ends always, a symbol that
  follows the zoom; the same for every zone. The ICAO code stands for « published procedures / IFR » (the aerodromes without a code
  are the small strips); the score reads the record's fields (`hardLen`, `runways`, `controlled`, `afis`, `public`, `state`, `type`,
  `water`) as finite, bounded numbers (any pilot may write the data files, security audit 157).
- **Cost** (the real « us » base, 24 drawings per view, Auto): the cap alone took z5 from 60 to 46 ms, the work left was the airspaces:
  `screenBox` and the labels' `area` walked every vertex of every ring at every drawing; the geographic box of a ring is now cached
  (`WeakMap` on the ring: the rings of a base read do not change) and the screen box taken from its two corners when the projection
  keeps them on one copy of the world; `ringPath` skips a vertex less than 0.6 px from the last drawn. z5 46 → 29 ms, z6 32 → 19,
  z7 24 → 16. What remains is the canvas painting the large polygons (« program » in the profile): a view of the whole country
  holds several thousand airspaces, which the profile's thresholds (Settings › thresholds) decide, not the code.
- **Noreg** D101: 150 aerodromes (40 with a code and a tower, 110 small strips) in the view: at most one per 12 000 px² drawn, a
  small strip only when every big one in view is drawn.

## No flicker at the first display (user, 1 Nov 2026)

- **Seen by the user**: « quand on affiche la carte, avant que tout ne soit en cache, elle clignote une bonne dizaine de fois, puis
  s'affiche ».
- **Causes** (Simplification confirmed both):
  1. every `change` of aerodb — one per zone part read — set `S.data` to null and scheduled a drawing: the map was drawn without its
     airspaces, airways, beacons until the reading came back, then with them; the same on a flight read again, a layer or a setting
     changed;
  2. `buildProfile` set `S.prof` to null at its start: the sheet, empty, was hidden (`dataHead`) until the profile came, so the map's
     box grew and shrank — MapLibre clears its canvas at a resize.
  The full drawing itself clears and paints in one task and never shows an empty image.
- **Rule** (SPEC § 5, data area): `invalidate()` raises a generation instead of emptying; `fresh()` tells a drawing to read again;
  `refresh` replaces `S.data` at once with its generation, and reads once more when an arrival came during it. `S.prof` stays until
  `showProf` replaces it. Only the switch to a mission map still empties the data (a gesture of the user, another map).
- **Noreg** D96 (1280 and 390): the base map held then released, five aerodb arrivals one after the other; every full drawing of
  the first load noted at its end — data shown or not, the sheet's height. On the code before: 4 drawings without data out of 15
  (one per arrival); now none, the sheet keeps its height, each arrival read again and the last one shown.

## Imposed points are not the pilot's to move (SOG-0193 L3; user: « les points de rdv, source, cible, restent imposés sur la carte »)

- **Contract** (Features SOG, f141c550a): Fuel marks `lock: 'mission'` and `mission: '<name>'` on the imposed points of `route.points`
  (`lockedPoint` in `frame/lib/mission.js`: rendezvous, target, a turn or zone whose role says a source) and keeps `route.locks`; it puts
  the lock back at each reading of the route. The Map is the second place where a route is edited.
- **Rule**: in the Édition an imposed point is not grabbed (`pointAt(…, movable)`), not moved, not removed; a tap shows its card
  with the line « set by the mission » instead of « Remove »; handles of free points are rings, imposed ones filled squares. What is
  written keeps `lock` and `mission` (the point is spread whole); `route.locks` is Fuel's. Undo restores them with the points.
- **Noreg** D173 (4 languages): the drag of an imposed point writes nothing, its card has no « Remove » and says why, a free point
  removed is written with the imposed one still locked and named. On the code before: the point moved (`by: maps`).

## The rhumb line is the one path along a direct leg (SOG-0243, blocking; user, 11 Nov 2026, capture 091755: « un direct se fait au compas »)
- **Report**: « conflit entre les barbules et le tracé. L'orthodromie est devenue la norme, ce n'est pas le cas. » Then: « orthodromie n'est pas le cas nominal. un direct se fait au
  compas. » SOG-0233 (393b60a18) had gone the wrong way: it put the solid line and the marks on the great circle and removed the dotted great circle of a direct route. The nominal path of a
  direct leg is the **rhumb line** (constant heading), the straight line of the Mercator map; the shortest route is made by intermediate points (the A → B computation, SOG-0217), each leg
  flown by compass. What was wrong yesterday was only the distance marks, placed by linear interpolation of latitude and longitude in degrees (neither the rhumb line nor the great circle:
  a rhumb line is straight in Mercator coordinates, not in degrees).
- **Return of SOG-0233** (a commit, no rewrite): the solid line is the plain straight segment again (no `densify`), the dotted great circle comes back on a direct route (and its test of
  the departure and arrival ids, which a comment inserted by 393b60a18 had swallowed), the light drawing the same; the marks are placed by `rhumbAt`; the step of the marks stays chosen on the
  length of route in the view (5 to 12), now measured exactly: the segment is clipped by the view in Mercator coordinates (no sampling).
- **Survey** (every place that interpolates a position between two route points; ✗ was in degrees, ✓ now `rhumbAt`): ✗→✓ `modules/fuel/winds.js samples` (the places the wind is read at:
  Fuel, the Weather module and the Map share them; up to 89 NM from the rhumb line on Denver → Strasbourg); ✗→✓ `maps/tips.js` (winds Fuel writes on the points, interpolated every 50 NM;
  winds interpolated between two read ones: barbs up to 81 px from the line at zoom 8); ✗→✓ `maps/lib/vertical_profile.js` (the profile's samples: relief, spaces crossed, TOC / TOD, cursor;
  58 NM); ✗→✓ `maps/render_airspace.js samples` (which spaces are near the route); ✗→✓ `atmosphere/atmo.js posAt` (cursor, cut, trajectory); ✗→✓ `maps/flight_time.js alongRoute` (progress and
  cross-track, in Mercator coordinates instead of a plane in degrees); ✗→✓ the marks. Left to Fuel's owner: `modules/fuel/module.js alongRoute` and `wxCorridor`,
  `frame/lib/flight_time.js plannedPositionAt` (its own great-circle `gcPoint`), `progress.js`, `flight_path.js routeMidpoint`.
- **Rule**: one function, `rhumbAt` in `frame/lib/geo.js` (the master; `render.js` keeps a copy checked by `frame/lib/test/geo.html`; the profile library calls `MapsRender.rhumbAt` and keeps
  the degrees only where the Map is not loaded: the V2 pages); `rhumbNm`, `rhumbCourse` beside it; never recomputed apart. The distance and the course of the quote stay great-circle until the
  user decides (not changed here: `winds.js samples` keeps the great-circle `nm`).
- **Noreg** D174 (barbs and marks less than 2 px from the line at six zooms, direct and with a point between, the dotted great circle there; places read on the rhumb line; profile samples the
  same): red before (barbs 81 px, 89 NM, 58 NM), green now; D167 redone for the rhumb line; E20 (`posAt`); geo bench. D29's and D130's fixtures were unchanged in the end.

## Barbs on a straight line: a minimal spacing, and the labels of the marks stay readable (SOG-0243, retouch; the ergonomist on the capture of KDEN DCT LFST at 1 280)
- **Seen**: the labels of the distance marks were hidden by the barbs (« '00 », « '50 » for 1000, 1500…), and about sixty barbs on one straight line overlapped, shafts and flags hiding the line:
  the rule « 40 to 80 in the view » (SOG-0214) is no help when the whole route is one line.
- **Done**: (a) two barbs are at least `WIND_GAP_PX` = 30 px (a shaft) from each other, those that were read first; the count (80) is a ceiling, the 40 of SOG-0214 is no longer a target;
  (b) a barb whose anchor would fall on a distance mark slides along the line (8 to 24 px each way: the line is straight) or is skipped; (c) the points of the marks and their labels are
  drawn again after the barbs with their halo (`draw.js`, the route's label list `routeLabelDraws` of `render.js`): a shaft that crosses them hides nothing. Wanted by the user: nothing
  of the route is covered by what is read along it.
- **Noreg** D175 (1 280 and 390 px, four zooms: spacing, no anchor on a mark, labels written after the last barb stroke), red before (20 px apart, 5 anchors on marks, labels before the barbs);
  D166 now checks the ceiling and the spacing.

## The Map counts a direct leg as the quote does: along the rhumb line (SOG-0243, Q-0019: the user said « oui »; Features SOG 4232bf38b)
- Fuel's quote counts each direct leg by compass (`route.distanceNm` = the sum of `rhumbNm`: KDEN DCT LFST 4 849 NM, not 4 401). The Map's distances follow it: `MapsRender.distances` (the marks' labels and
  positions, the edit's written `distanceNm`, the progress) and the profile library's leg lengths (`legDist`, hence the profile's axis, TOC / TOD, cursor) use `rhumbNm` (a copy of `frame/lib/geo.js`, compared by
  the bench). One radius for every distance: 3 440,065 NM = 6 371 000 m / 1 852. The dotted great circle keeps its own great-circle length in its hover (the comparison). Noreg D174 (4 849 NM).

## Barbs between two read winds follow the line, leg by leg (SOG-0243 refused on 11 Nov 22:19; the user: LFPO → SFD via MOPAR KOLIV VEPET PETAX, « barbules mal ficelées »)
- **Cause**: Fuel had written winds on KOLIV and PETAX only (none on VEPET); the barbs completed between two read winds that are neighbours in the list were put on the straight chord KOLIV → PETAX,
  ignoring VEPET and the elbow (the chord was the rhumb line of the two places, not the route).
- **Rule**: a wind interpolated between two read ones is put on the **drawn route** (`S.marksPts`, the line: straight between two of its points on the map), at the abscissa between the two places measured
  along it, so it never cuts an elbow; a read place that is not on the line (8 px) gets no wind invented beside it; a pair whose stretch of line crosses the view counts even when both read places are outside it.
- **Noreg** D176 (that route, 1 280 px, three zooms: every barb less than 2 px from the line through VEPET), red before (102 px).

## A route taken: the proposals go at once, « Choose » is always on the list (SOG-0224 refused on 11 Nov 22:21; Fuel 45a5a38be)
- **The user**: « toujours pas : il faut switcher d'écran pour faire disparaître le choix, et en vue carte, toujours la popup même après le choix. Clic sur le bouton choix : valider l'itinéraire, modifier la
  route, et faire disparaître les alternatives. » Fuel now publishes `alternatives: []` as soon as a route is taken (event `fuel-route-alts` and `cache/fuel/route_alts.json`): `put` already clears the layer and the list on it.
- **Done on the Map**: taking a route (`altsPick`, from the list of a Map alone or the tap on a line in the double view) clears the proposals, their pale lines and the list right away, without waiting for Fuel's
  publication (nor for a change of screen); « Choose » (`data-alttake`) is on the list from the start in a computation, grey until a route is shown, so the list does not jump.
- **Noreg** D177 (the double view: gone at once; a Map alone: grey « Choose », an empty publication clears the list and the lines), red before; D126 follows the button's state.

## Taxiway names as signs (SOG-0252, « à traiter pour ce cycle »; the user: « TWY : illisible… fusionner les points au même endroit s'ils sont identiques »)
- **Read from his captures** (12 Nov): ours, tiny grey letters on the line, the same name twice a few metres apart (« B », « P4 »), a road name more readable than a taxiway's; his target (Navigraph): the
  runway-sign look — light letters on a dark sign, once per taxiway, fewer of them when zoomed out (the main taxiways only), then none.
- **Done** (`ground.js`): a sign per taxiway — a dark box, the design's ink (`S.theme.fg`) as ground and its paper (`S.theme.bg`) as letters (never a hard yellow), opaque so it covers a road name
  of the base map under it; the taxiways are taken longest first on the screen and a taxiway whose visible stretch is shorter than 2.2 signs (60 px at least) has no name: zooming out thins the signs to the
  long taxiways, then none below the names' zoom; two signs of the same name within 140 px are merged into one (every candidate place of the second is tested).
- **Noreg** D178 (LFPO fixture: none at 13, signs at 15 and 16 each a drawn box, no two of the same name within 140 px; captures 1 280 and 390). No LFBD file in the repository: the capture is LFPO's.

## A provided map appears at once; the cross leaves the mission for real (SOG-0196 refused on 11 Nov 20:17; SOG-0251; Fuel 1c850684b, 1428f455b)
- **SOG-0196**: « elle est très lente à apparaître dans la fenêtre « carburant », même pas sûr qu'elle apparaisse tant qu'on n'a pas switché ». Choosing a provided map read the repository's registry and the mission
  file again (`wait: true`) after the window had read them: late on a slow reading. `applyMission(true)` (the choice made in the window) reuses the mission already read. Noreg D179 (each repository read slowed by
  three seconds: the map is there within two), red before.
- **SOG-0251** (Map side; Fuel side: « New flight » writes the flight without mission, N25, and Fuel follows the Map's write): the Map follows the flight — when it no longer names the mission (`followMission`, from the live watcher and
  `applyFlight`, also while a provided map is shown) the window, the mission's objects and the map shown in place go and the flight view comes back; the Map's watcher of the flight now starts as well for a window of a flight (the choice of a provided map
  can come before the end of the mount). The cross (`×`, on the window of a flight and on a provided map shown in place) writes the flight without its mission (`mission: null`, `missionCategory: ''`, no `route.locks`,
  no `lock` / `mission` on the points; `updated_at` never older than the flight read) and leaves; « Flight » of the list keeps the mission. Noreg D180 (the three paths), N26 simulates Fuel's side.

## The NAT layer says the validity of the tracks and asks for them when they are out of date (SOG-0266, with SOG-0263; AeroDB 467209177)
- Contract: `frame/aerodb/INTEGRATION.md` (« NAT routes: validity and on-demand refresh »). When the layer is displayed (`elements.natTracks`) the Map reads `AeroDb.natState()` (nothing asked to the network) and says in its
  notes « NAT tracks: valid until dd/mm hh:mmZ » or « out of date »; out of date, it calls `AeroDb.natEnsure()` ONCE per mount (no timer; the launcher refuses a second try within five minutes by itself), says
  the new state and, after a refresh that succeeded, reads the tracks of the view again. Texts ×4. Noreg D181.

## « Around the flight only »: the box does what it says; the cost is the Complexity's (SOG-0246; the user: « en décochant la case, on diminue d'un coup la complexité; l'utilisateur peut la monter s'il le souhaite »)
- **Finding**: no commit broke the box. `corridorFor` (4f9dca4c3, 30 Oct) imposed a 10 NM corridor on any view wider than 600 NM whatever the box said: at 1 280 px a country-wide view (zoom ≈ 5.3) made « unticked » invisible.
- **Rule** (`layers.js` `corridorSwitch`, `cxCap`): unticking reads the whole view; the Complexity slider goes down at once to the step the view's width allows — one step per doubling of the width past 300 NM (`cap = −⌈log₂(width / 300 NM)⌉`,
  at most −4: 600 NM −1, 900 NM −2, 1 200 NM −2, 2 400 NM −3, beyond −4), never raised; one line under the box says it (« Complexité réduite pour montrer toute la vue »); ticking again gives the earlier step back
  unless the slider was touched since (the user's setting wins, `S.cxBefore`); a mission map (own Complexity, SOG-0183) is left alone.
- **Last guard**: only a view wider than `WORLD_NM` = 3 000 NM (the barbs' world limit) still imposes the corridor, and the box then shows it — checked, grey, its reason beside it (« Vue de plus de 3 000 NM de large : seulement autour du vol »), free again
  as soon as one zooms in; it looks only at the width of the displayed view, never at the distance to the flight (a view of a few hundred NM on a space far from the flight is read unticked). Ticked, a view with nothing around the flight says so (« Rien autour du vol dans cette vue : décochez… »).
- **Cost** (the whole France base, not measured in drawing time: the test base is five spaces): 2 559 airspaces, 1 872 aerodromes, 424 navaids, 4 277 RNAV points, 1 121 VRPs, 1 493 airway segments, 13 863 obstacles (≈ 6 MB of JSON); on the test fixture a drawing frame is 18 ms at Complexity 0 and −2 (nothing to thin). The step table is
  by area (objects ∝ width²), to be adjusted on the user's real base.
- **Noreg** D182 (900 NM view: whole view read and Complexity −2 said; slider touched: it stays; ticking again: the user's step; untick / tick untouched: the earlier step back; a far space read unticked and not ticked, with the empty-view note; a world view: the
  box forced with its reason, free again zoomed in), D75 (the continent view is now 3 000 NM wide or more).

## A taxiway under the pointer is highlighted and its row comes into view (SOG-0254; the user: « TWY : zone cliquable devrait se surligner au survol, et se positionner dans la liste (volet du bas) »)
- `groundHover` (ground.js), called by `hoverMap` (tips.js): the ground element under the pointer (`groundAt`, the same hit test as the tap) becomes `ground.hover`; a taxiway is drawn wide and light (7 px halo, 5 px accent at .55) under its line, a stand or a hold gets a ring;
  when the ground list is open its row is marked (`data-hover`, a light background and outline) and scrolled into view (`block: nearest`); nothing under the pointer clears both; written only when the element changes. The tap keeps the strong highlight (`ground.hl`). Noreg D185.

## The route line: direct legs dotted, airway legs solid with the airway's sign (SOG-0095; roadmap of the Map, the user's request of 1 Nov)
- The points of the flight carry `via` (the airway before the point, written by Fuel from the text: `frame/lib/route_text.js`); `pointsOf` keeps it (an airway-shaped id only), the path keeps it from the record. In `render_route.js` a leg between two
  route points with no `via` is **direct** and drawn dotted (a dash of 9–11 px, a gap of 7–8, square ends, edge and line alike); a leg with `via` is solid and carries, at its middle when it is at least 90 px long on the screen, a small sign
  with the airway's name (paper ground, the route's colour, bold), its place asked like the other route labels (rank `route`); what comes from a procedure (SID, STAR, approach) stays solid. The light drawing of a gesture stays solid. Noreg D186.

## Online controllers of IVAO and VATSIM on the Map, one tint per network (SOG-0094, roadmap of the Map)
- New layer « Contrôleurs en ligne (IVAO / VATSIM) » (`atc`, off by default; Layers, after the winds) and `modules/maps/atc.js`. Nothing is read while it is off; on, the two public feeds (`api.ivao.aero/v2/tracker/whazzup`, `data.vatsim.net/v3/vatsim-data.json`
  — both already open to the frame, no new host) are read by `ctx.net` at once and every 90 s (a check every 5 s, never a read while the layer is off); a failed feed is skipped.
- A controller whose callsign starts with a terrain's code (`LFML_TWR`, `LFML_N_APP`, `LFML_ATIS`) is put at that terrain — the drawn aerodromes, then the flight's own — as small chips (D delivery, G ground, T tower, A approach / departure, i ATIS), blue for IVAO and orange for VATSIM
  (the design may deepen a tint for its contrast); the hover (`tipAt`) says « LFML : contrôleurs en ligne » then each position with its frequency and its network. The centres (CTR, FSS) have no position in the feeds and are not drawn. Noreg D187.

## The time on station is written at its point (Fuel 1a5409afe; CONCEPTION 11/11 § 1 bis)
- Fuel writes `route.holds` = { <point id>: { min, max, count, name } } (`count` = the minutes counted); the Map only reads it: `pointsOf` carries `hold` (minutes) to the point and the route label of the point says « NEPIX · FL270 · ⏱ 0:20 ». Nothing is written by the Map. Noreg D188.
- The mission's name of the point (`route.holds[id].name`, « PT1 ») goes in the label too: alone when the id is a coordinate word, else « NEPIX (PT1) · ⏱ 0:20 ». The position forecast counting the wait is Fuel's (`frame/lib/flight_time.js`, `legTimes`).

## Turns of more than 45° of a procedure, an arc from the indicated speed (SOG-0093, roadmap of the Map)
- `roundTurns` (procs.js), called by `layout` on its legs: at the corner of two consecutive legs of the same procedure (SID, STAR, approach, transition) turning by more than 45°, the corner is replaced by an arc tangent to both (a fly-by turn) of
  radius r = V / 62.8 NM (rate-one turn, 3 °/s), V the point's speed restriction (at most 220 kt) or the phase's default (SID 190, STAR 220, approach 170, transition 200 kt); r is shrunk so that the tangent length r·tan(δ/2) fits in 48 % of the
  shorter leg (a reversal counts as 170° at most); under 3 px the corner stays. Never the route, the missed approach, a dashed leg or a leg that already has its arc (RF). Noreg D189 (a 135° hairpin, a 27° turn, the route, the missed approach), D205 (30° and 45° keep the corner, 60°, 100° and 135° are arcs; a bench procedure with a 60° turn and a hairpin, captures at 1 280 and 390).
- **Refused first version, then corrected (the user, 13 Nov: « ne voit rien … « plus de 45° » en fait »)**: the threshold was 90°, which a real procedure seldom reaches (its turns are 30° to 80°), and the bench had no hairpin: nothing showed. The threshold is now 45° (a turn of exactly 45° keeps its corner).

## The arc points of an RF leg (AeroDB, SOG-0248; contract frame/aerodb/INTEGRATION.md « RF arcs: what the consumers must use »)
- A procedure's points can contain **arc points** `{ arc: true, id: null, leg: 'RF', lat, lon }` (twenty or more between the previous point and the RF end). Checked in the Map: (1) the line goes through every positioned point of the path in flight order (`expandedPath`, `flownPath` of `frame/lib`: arcs included, the along-track distances follow them) —
  no straight line across an arc; (2) `procs.js layout` makes no dot and no label for an arc point (`p.arc === true`; the RF end point keeps its `arc` object and its centre) and nothing hovers or snaps on it; (3) nothing in the Map keys on an id for the line (the airway blocks of the profile skip an empty id). Noreg D190.

## The altitude unit of the contours comes from the device's display settings (Features SOG; V3 Frame SOG-0279 (3))
- `displayAlt`, `displayDist`, `displaySpeed`, `displayUnit`, `wxRadiusNm` move from `pilot/<tri>/fuel.json` to `cache/fuel/display.json` (a device setting, never sent). The Map reads `displayAlt` there (`readSettings`, `meta.reads` gains the document, read-only) and falls back on `fuel.json` on a device where Fuel has not run. Noreg D191.

## « Direct to this point » (SOG-0088; Features SOG's address contract, the ergonomist's go)
- `#fuel?direct=<ID>[&lat=<deg>&lon=<deg>]` (+ `&with=maps` in the double view): ID in capitals `^[A-Z0-9]{2,11}$`, `encodeURIComponent`; lat / lon with five decimals at most, in range (they pick the right homonym). Fuel takes it once, opens the Departure step with « Direct NEPIX from your position » and [Apply] [Cancel] (started flight), or the Route step (not started); it refuses a point already passed, beyond the remaining distance, or unknown. The Map only composes the address (`directHtml`, `directEvents` in tips.js): the card of a beacon or a fix touched on the map (`navTap`) and the card of a route point in Edit (not the departure or the arrival); never on a procedure point; never a write of the flight. Noreg D192.

## The Map says when the proposed routes are drawn (Features SOG, SOG-0134, F157)
- After the rendering of the proposed routes (`draw.js`, once `drawAlts` has drawn at least one), and once per publication of `fuel-route-alts` (`S.altsSeq`), the Map dispatches `window` event `maps-route-alts-drawn` with `{ at: Date.now(), n }` only (no route, no position): Fuel adds « drawing on the Map » to the delay it measures from the press to the list. Noreg D193.

## The Map's « Weather » layer: wind and cloud from what Météo keeps, the edge of the forecast area (SOG-0092; the ergonomist, 12 Nov 23:40)
- **Relevé** (what the library of Météo gives): `modules/atmosphere/lib/weather_map.js` (`attach(map, opts)`, INTEGRATION § 6), made for both screens. Quantities on its grid (the 48 places of `gridRequest`): temperature, mean-sea-level pressure, cloud cover low / mid / high, wind 10 m, and at each pressure level temperature, humidity, geopotential height, wind speed and direction; hourly, the days from today; kept in `cache/weather/<model>/<cell>/<day>.json` by the frame's weather layer, read with `cacheOnly`. **No precipitation** in what is kept for an area (it is read only along the route, for the cut): the ergonomist's choice (1) is reduced to **wind and cloud**; no new layer.
- **One chip, off at first** (`wx`, « Weather (wind, cloud) »): `wx.js` attaches the library's own canvas into the MapLibre map (under the Map's overlay) when the box is ticked, updates it when the flight, its level or the hour change (`wxSync` at each full drawing, nothing kept while off) and removes it when unticked or when the Map is left (`wxOff`). The library is loaded at the first ticking (`lazy`).
- **Level and hour**: the flight's level (`S.route.levelFt`), one only; the hour is the **mid-route passage** (`etaOf`: the mean of the first and last estimated times, else the departure of the weather cut). One field cannot show every point at its own hour; the line under the box says the level and the hour (« at FL270, at 14:20Z (mid-route) »).
- **« Bord de la zone du vol »** = the library's `edge` (default true): the outline of the grid that Météo read, a hairline in the border colour. The synoptic of the world is **not** given to the library (a façade whose `world()` answers nothing): beyond the line nothing is drawn, so the pilot sees where the data stops instead of another model prolonging it; and the Map reads nothing from the pages.
- **No outgoing call**: the façade forces `cacheOnly: true` on `grid`; the Map never asks for anything. Without a kept forecast (`state` `missing`) the line under the box says « No forecast loaded: open Weather » and the link goes to `#atmosphere`, which loads it; nothing is drawn. The cache is the same request as Météo's (`gridRequest` is the one computation of places, levels and variables). Noreg D194 counts the requests of the page while the box is ticked: none but code files.
- **Frame's `run()`** (found by D194): `ctx.weather.grid({ cacheOnly })` used to begin by asking Open-Meteo for the model's `static/meta.json` (the run time, free, outside the count) when it was not known for 10 minutes; V3 Frame made `cacheOnly` read the run already known (`knownRun`, 01b1538f8): now the Map's click leaves nothing.
- **Limits said**: plain background (no tiles) and a mission map: the line says why nothing is drawn; the route's own wind barbs (SOG-0243) stay the route's; the layer is a field, they are the route.

## Wind barbs near the edge of the screen: a shift follows the route, not the tangent of one leg (SOG-0243, refused again, the user, 13 Nov: « reproduit. à quelques cm du bord de l'écran »)
- **Cause**: a barb that would fall on a distance mark is shifted by 8, 16 or 24 px « along the route » (`windsInView`, `modules/maps/tips.js`), but the shift took the straight direction of the nearest leg: near an elbow (VEPET on LFPO → EGKB) the shifted point left the line by sin(angle) × the shift (14 to 17 px, always 15–19 px from the elbow, on the extension of the leg before it). The distance marks are redone at the round step of what is visible, so which barb collides, hence the defect, depends on where the map is put: at the centre no mark fell on the elbow's barb (D176 green), near the edge one did. Measured: 36 positions of 39 under 1 px, three at 14 to 17 px.
- **Fix**: the shift is made along the route on the screen — a point is placed at its curvilinear abscissa on the polyline (`onPoly`), moved by ± the shift and put back on the line (`polyAt`), leg by leg, the elbow followed. Noreg D195: the same route with the map put so that the elbow is near the border, at 1 280, 700 and 390 px and several zooms, every barb (shifted ones included) under 2 px from the line.

## Ground: the names with the lines, the holds as red signs, the search on the map (SOG-0297, the user, 13 Nov, on SOG-0203)
- **Answer to « where is the taxiway / stand search »**: it did not move — it is the filter field of the Ground panel, behind the « Ground » button of the **aerodrome card** (created 6 Nov by ec5274d83, unchanged since; D113, D120, D185 green). Nothing on the map said it exists and the card must be opened first: a discoverability regression, not a code one. A `search` button now stands in the map's column of buttons, visible when the view shows the departure or the arrival (zoom 11 or more) and the ground can be read; it opens the same panel.
- **Names at the zoom of the lines**: the lines are drawn from 13, their names were drawn from 15; both now start at 13 (`Z_LINE`), the sign allowed on a short line (26 px, or a sixth more than its length): never a named taxiway without its name. The aprons' names and the holds keep 15, the stands 16.
- **Holds as signs**: « K » and « W22 » were a 4 px red square and a plain 10.5 px text. A hold is now a red sign (#c8102e) with white bold letters, 12 px, 16 px high at least, contrast 5.9 (4.5 is the reading minimum), the AIP's; kept in `S.ground.signs` so the measure can be read (D198).

## The « Weather (wind, cloud) » layer is removed (SOG-0295, the user, 13 Nov, on SOG-0092: « rien ne se passe. imho, ça fait double emploi. l'onglet météo sert à la préparation. simplement les barbules suffisent. »)
- **Why nothing showed (said before removing)**: the layer drew only what Weather (or Fuel) had already read for that flight, from the device's cache, never from the network; without a kept forecast it drew nothing, its only trace being a line under its box in Layers, « No forecast loaded: open Weather ». That does not touch the wind barbs: they come from the winds Fuel writes on the route's points and from the readings along the trajectory, never from the grid of this layer.
- **Removed**: the `wx` case of Layers, `wx.js`, its line, its texts, its paragraph of the four manuals, § 5.2 ter of the SPEC and the lazy files it loaded; the weather preparation stays in the Weather tab, the barbs of « Winds aloft » stay in the Map. **Kept**: the cache-only reading of the weather library (`01b1538f8`), which serves elsewhere. The section above (SOG-0092) is history.

## The window of the proposed routes: the first route is the current choice, « Choose this route » is never dead (SOG-0224, the user, 13 Nov: « « choisir cet itinéraire » inefficient »; the ergonomist: no help line, a dead button without a reason is the defect)
- On a Map alone the window opens with the FIRST route shown and taken as the current choice (`S.altShow`, `S.altAuto`: its trace is not thickened until the user touches something, its row is marked `data-shown`), so « Choose this route » is active from the opening and takes it; a touch on another row or trace CHANGES the current choice (it no longer unselects: in the double view Fuel's row stays a switch). Noreg D201 (rouge before: the button was grey until a touch).
- **Across two screens** (noreg D202, a known failure until Fuel is fixed, Features SOG): the user's course — Fuel, the Map alone, back to Fuel, the Map again — shows that Fuel loses its proposals when its screen is left (« retour sans choisir : plus d'itinéraire »), and that `#fuel?ralt=` (`altsFromAddress`) nulls `S.alts` before `routeTake`, so `altsClear()` (which starts with `if (!S.alts?.list?.length) return`) publishes nothing and `route_alts.json` keeps the old proposals: the window comes back on the Map after the choice. The Map writes nothing in a document Fuel owns (contract § 3 bis).

## « Around the flight only » acts on EVERY layer read around the plan (SOG-0246, refused again, the user, 13 Nov: « a un effet, mais pas sur tout. manque : airspaces, AD, peut-être d'autres »)
The list, one line per layer (what `loadData` reads around the plan; the box is read ticked or not by `corridorFor`, wide views only, SOG-0182):
| Layer | Follows the box? |
|---|---|
| Airspaces, small families (R, D, P, TSA…) | yes (it did) |
| Airspaces, big families (FIR, UIR, TMA, CTA, CTR, FRA…) | **yes now** — they were read over the whole view by SOG-0169's exception (`bigSpaces`, `withBig`), removed |
| Airways | yes (it did) |
| Aerodromes (and the coverage pins, which come from them) | **yes now** |
| Navaids | **yes now** |
| VRP points | **yes now** |
| RNAV points | **yes now** |
| Towns | **yes now** |
| MORA cells | **yes now** (read, no case: the bench has no MORA) |
| Obstacles | **yes now** (read, no case: the bench has no obstacles) |
| AAR axes, NAT tracks | no: named tracks read whole and drawn by the view's box, few, off by default |
| Wind barbs, route, procedures, alternate, ground | not read by the view: bound to the flight itself |
| Online controllers, graticule, contours | not read around the plan |
- Noreg D203: one far item 200 NM off the route per layer (aerodromes, navaids, VRP, towns, RNAV points, a big airspace), absent ticked, present unticked (red before for every layer); D75 and D132 accorded (the progressive classes are read on the whole view). The close view (300 px per degree and more) still reads everything, as decided on 30 Oct: the box is a wide-view guard.

## The airfield colour code for the signs (SOG-0297 suite, SOG-0252; the user's note, 13 Nov: « le code couleur d'un TWY, c'est noir sur jaune pour une direction, jaune sur noir pour une indication. RWY : blanc sur rouge (point d'arrêt), ou blanc sur noir sur le tarmac. Apron : noir sur blanc »)
- **Decision (the ergonomist)**: the signs of the aerodrome take the colours of the real signs, not the design's: taxiway **yellow on black** (a position), holding point **white on red** (the mark only: « W28＠02/20 » reads « W28 », AeroDB cutting the runway into its own field), runway number **white on black** on the runway, apron **black on white**.
- **A trap, found by measure**: the Map's 2D context is `themed` (render.js): a colour written by value that is pure white, pure black or a grey is replaced by the design's tokens, and a solid colour too close to the paper is darkened to 4.5:1 — the first version of the signs came out as the design's ink with dull letters. The signs are therefore written on the raw context (`ground.js rawCtx`, `procs.js drawRunways`), the pairs exact (D204 reads the pairs, D178 reads the fill of the rectangles actually drawn).
- Two holds of the same mark within 140 px (the same mark for the two runways of a crossing) share one sign, as two taxiways of the same name do.

## The runway choice: the best-oriented first, the wind in words (SOG-0306, Map side)
- The user (13 Nov): « le choix des pistes d'arrivée, via « sur la carte » : plus d'infos de vent face/travers. comment choisir !? ». Fuel's half (a78c17066) gave the Map the METAR it lacked; what stayed on the Map: arrows only, and an order that did not help choosing.
- **Decision (the ergonomist)**: the runway **best oriented comes first** (`bestFirst` in `shownOf`, the one place that orders the rows: the most head wind, then the least cross wind, a tail wind last; with a 310° wind 13R in tail wind passes after 31L; one runway without wind and the model's order stays), and the wind **reads without a tooltip**: « face 12 kt · travers 1 kt », « arrière 12 kt » (`windWords`, rows `chHead`, `chTail`, `chCross` in the four languages), the tail wind underlined (`data-tail`) on top of its colour, so it is not the colour alone. The side the wind comes from stays in the tooltip, with the arrows.
- Not changed: the summary line « Piste 31 · ↓ 12 kt » at the top comes from `frame/lib/procedures.js` (V3 Frame's); the model's six-row cap is taken before the order (a field of more than six runway ends would cut by the model's order first). Noreg D206 (the order follows the wind: 107° → 31 first, 287° → 13 first; head and cross in words; the tail underlined; four languages), D60-family case accorded.

## The sheet of the spaces no longer shrinks step by step (SOG-0307)
- The user (13 Nov): « clignottement de la carte pendant réduction du volet sur les espaces aériens… toujours ce bug de clignottement à 2fps, et rétrécissement du volet inférieur… notamment passer de « couches » à « vue des airspaces » ».
- **Reproduced** (D207 on the old code, 1 280 × 760, from « Layers » then a tap on the map in two spaces): the sheet went 246 → 233 → 207 → 194 → 181 → 168 px, one map redraw at each step (10 clears of the overlay in 2.4 s, the « 2 fps »). At 390 the phone's narrow layout held (219 px).
- **Cause**: `levelsHtml` drew the graph at the body height minus 16 px; `sheetFit` makes the sheet the height of its content (the graph and its 3 px of margins); the settled size (`onSheetSettled` → `showLv`) rebuilt the graph at the new, smaller body, 13 px smaller again — a fixed point only at the floor (110 px graph). Nothing else sizes its content by the body, so only this content looped.
- **Decision**: the graph reads `bodyRoom()` (`sheet_view.js`): the body height the sheet has at its position, from the frame's tokens (default 30 or 35 %, 170 px at least; half the view when expanded) less what the sheet puts around the body (handle, head, borders: measured, it does not depend on the content). The same value whatever the sheet became by fitting, so the settled redraw gives the same HTML and nothing is written. Landscape (the column) and the setting page keep the body height. Noreg D207 (the height changes at most once after the opening and holds in the last second, four map redraws at most, the Layers sheet keeps its height without a gesture; 1 280 and 390).

## Touching the aerodrome without aiming (SOG-0310)
- The user (13 Nov): « « toucher le terrain » : il faut des doigts sacrément précis. trouver une solution. soit sur la carte, soit sur le panneau « en vol » ». The ergonomist decided both: on the Map (this lot) and in the column / the follow window (the « Ground » button of SOG-0297; the link of SOG-0304, later).
- **Measured** (D208 on the old code, 390 px, zoom 7): a touch 21 px from the departure did nothing — the departure drawn as the end of the route is not always an aerodrome of the layer (no `adHits` entry), and the points of report, proposed routes, navaids (12 px) and ground lines came before the aerodrome in `tapAt`; at the ground zoom (a kilometre across) the field was a 44 px disc.
- **Decision**: (1) `TAP_R` = 22 px (44 across) for every aerodrome touch, at every zoom; (2) `endAt` — the flight's departure and arrival first of all objects, a navaid or a reporting point 8 px away does not take the touch; (3) `fieldAt` — the footprint (runway thresholds, plus taxiways and stands when drawn, widened by 22 px) opens the aerodrome's card, after the ground lines, which keep their row. Not changed: hovering (mouse), missions (no aerodrome touch), Edit mode.
- Noreg D208 (three zooms, 21 px in and 30 px out; the navaid 8 px away; the footprint at zoom 15 on a place with no line, red without `fieldAt`).

## The arrows of the VOR rose follow the numbers' scale (SOG-0302)
- The user (13 Nov): « VOR : cf. screenshot. flèches devraient réduire au zoom, comme les chiffres ». His capture is not in the export; the measure says it: the numbers were capped at 15 px (SOG-0175: the 18 had become huge) but the four solid points (R × 0.06), the head of the north arrow (R × 0.17) and the graduations (R × 0.08) grew with the 5 NM circle without a cap — at 450 px of radius the point was 2.5 times the numbers' height and the head 5 times (D209 on the old drawing: ratios 0.48 → 2.52 and 0.97 → 5.1).
- **Decision (the ergonomist)**: the numbers' size `fs` is the one scale of the circle: the graduations are `fs` / 2.1 (the 10° ones half), the solid points 0.45 `fs`, the head of the arrow 1.2 `fs` by 0.5 `fs`, its tip at the foot of the 0 (`tip` = the larger of 72 % of the radius and the radius less a graduation and 1.7 `fs`); the shaft keeps its line width cap. Small roses keep their floors through `fs` (8 px at least). D209 measures the ratio at 60, 150 and 450 px (equal to 0.02); captures `D209_rose_60/150/240_delivered.png`.

## The window of a mission in preparation: the cross asks, a folded window opens again (SOG-0311)
- The user (13 Nov): « case à cocher de la popup sur la carte, pendant préparation de mission : pas de confirmation ? c'est risqué. comment la faire réapparaître ? … si on coche la case de fermeture, on perd tout, sans warn, mais les tracés restent. Comme c'est un abandon de mission, il faut une confirmation. »
- **Reproduced**: the cross wrote the flight without its mission (D183) at once — no question; the points the mission imposed stayed in the route, only their mark was dropped (« les tracés restent »); and the window had no state between open and gone, so nothing to bring back.
- **Decision (the ergonomist)**: (1) the cross of a flight's window asks, **inside the window** (`askAbandon`; « Keep the mission » is the highlighted, focused button, « Abandon » second, Escape keeps — a first version used `ctx.ask`, whose highlighted button is OK and whose Escape answers « no »: inverting it would have made Escape abandon); confirmed, **everything goes**: the window, the chosen map, the points the mission imposed — only those (`lock` = `mission`), and never the departure nor the arrival of the flight, which only lose the mark —, the route text rebuilt by `textFromPoints` like the Édition does; refused, nothing is written. (2) A **fold** (« − ») does not abandon anything; the column's button (`data-mp="mission"`, clipboard) is the only way back and is there only while a mission is in preparation. (3) The cross of a mission **map** (opened by `#maps?mission=`) is a navigation back to the flight: no question, nothing written.
- Noreg D210 (four languages: the fold and the button; the question refused, the flight untouched; accepted, the imposed point and its name in the text gone, the pilot's points kept; D123, D183 answer the question). Not covered: Fuel's own « New flight » abandon, which keeps the points (Features SOG's, the same rule seen from Fuel — to align if the ergonomist wants it there too).

## A flight that gains a mission shows its window at once (SOG-0312)
- The user (13 Nov): « préparation de mission, le sélecteur de carte n'apparaît qu'après un aller retour entre carte et carburant ? ou alors, c'est très lent. »
- **Both, measured** (D211 on the old code): (1) the Map followed a mission only to leave it (`followMission` returns when no mission is aside): a flight that gained its mission while the Map was mounted (Fuel's « Prepare this flight » beside it) was derived again only at the next mount — hence the round trip; (2) the window needed the mission read (`on` needs `S.mission`): with a slow repository nothing showed for seconds.
- **Decision**: `gainMission` (mission_view.js), called by `watchFlight` when the flight names a mission and none is aside or wanted (not awaited: the read is long); the window is shown while the mission is read (`loading`: the identifier and « Loading the mission… », four languages) and `loadAside` calls `bannerFill()` before its read, so the same holds at mount. A mission the list does not give yet stays `missionWanted` (`retryMission`, as before). Noreg D211 (the window within 1.5 s of the flight's write with each read at 2.5 s, the loading line, then the selector).

## The « Contour lines » box decides (SOG-0300, first slice)
- The user (13 Nov): « la coche « courbes de niveaux » est sans effet ». **Measured** (D212 on the old code): on a mission map in the VFR view the drawing asked for the contours when `L.contours || (mission && profile.layers.contours)` — the VFR detailed profile asks for them, so unticking the box changed nothing, and the box itself read unticked (its default came from `vfrDensity` only: 2 contour calls with the box unticked).
- **Decision**: `layerDefaults` ticks the box when the view wants the lines (`vfrDensity` or the profile's `layers.contours`), and `draw.js` asks for them from the box alone (`!!L.contours`). A flight map and the IFR / base views are as before (the box starts unticked there). D147 (the lines are drawn) and D212 (the box ticked from the start, unticked: none, ticked again: back) agree.

## The profile's fixes are projected once, not at every frame (SOG-0305)
- The user (13 Nov): « PERFS — trajet LFPO KEGE : profil de vol très lent (2 fps). profil météo ok. ». The weather profile is fluid: the flight profile does something more.
- **Measured** (probe on a bench flight of 1 350 NM with 4 000 navaids read along the route, the real LFPO → KEGE reads tens of thousands): one `drawProfile` 104 ms (≈ 10 fps) against 0.44 ms without navaids; `setCursor` 0.05 ms. The cost is `paintProfile`'s « fixes and navaids within 3 NM of the route »: it rebuilt a map of every airway end and navaid of the zone read and projected each onto the route (`MapsProfile.project`: a scan of the route's legs) at every drawing, and a pan or a zoom of the profile's window draws at every frame (`onWindow`).
- **Decision**: `routeFixes()` (profile_view.js) projects them once per profile and per data read (cache `S.profFixes` keyed by the profile object, the airways and navaids arrays and the route's points: a new object, a new projection) and keeps `{ id, s }`; a drawing only places them (window, collision, 30 px apart). Same fixes, same names (D213 checks `lgFixes`). 6.4 ms with the same 4 000 (17 times less). The target of 30 fps is met by this part; the rest of the 6 ms is the drawing itself (the airspaces, the labels). Noreg D213.

## The aircraft and its ghost are the most visible object (SOG-0309)
- The user (13 Nov): « l'avion n'est pas assez visible (même si ce n'est que son fantôme) sur carte chargée ». His capture is not in the export; the measure (D214 on the old drawing): the arrow is 17.5 px long, a 4 px rim of the design's background (dark at night: no separation from the busiest background), the planned ghost 17 px.
- **Decision (the ergonomist)**: `PLANE_R` = 16 (29 px long) for the real position and the ghost; a **6 px white rim**, then the symbol in its colour **darkened until its contrast with the rim is 4.5** (`planeInk`; the design's night accents are light); written on the **raw** context (`drawPlane` takes `ctx.canvas.getContext('2d')`: the themed one remaps a white by value to the design's token, SOG-0297); the ghost is the outline of the same silhouette, rim included. The order of the layers is already last (`drawProgress` is the last drawing of the full pass, only the Édition's handles come after); the tip stays on the position (D55). D214 measures the length (28 px at least), the rim (5 px, light), the contrast (4.5) on the ghost; the real position uses the same function at the same size. Not done: the contrast against each background of the bench (the rim is what separates the symbol from it, so the measure is symbol / rim).

## The panels over the map are opaque in every design (SOG-0299)
- The user (13 Nov): « préparer une mission, carte, thème « swiss ». souci de transparence. imho, c'est un souci du thème swiss, peut-être d'autres ». **Reproduced** (D215 over the five designs): in **swiss** every floating panel of the Map had a transparent background (alpha 0): the mission window, the card of a point, the tooltip, the proposed routes, the empty state, the profile strip; the other four designs were opaque. Cause: `frame/design/swiss.css` draws `.f-card` as a rule (`background: transparent; border-width: 1px 0 0`), right for a card on a page, wrong for a card floating over a map; the Map's panels are cards (`f-card`) and relied on the design for their ground.
- **Decision**: the correction is on the Map's side, not in `frame/design/` (the design's rule is its look for pages): `style.js` gives these panels `background: var(--sog-surface)` and a full 1 px `--sog-border` (rule `:is(.mp-mbar, .mp-alts, .mp-empty, .mp-spsel, .mp-tip:not(.mp-hover)).f-card`, more specific than the design's); the hover tooltip (`.mp-hover`) keeps its own 65 % translucency, deliberate. To tell V3 Frame: a design that draws cards without a ground should offer a token for panels floating over content (`--sog-float-bg`), so that modules do not each repeat the rule. Noreg D215: alpha 1 for the six panels in the five designs, day and night.

## The topographic view takes OpenTopoMap, with a fallback (SOG-0300, T1)
- The user (13 Nov): « toujours pas de courbes de niveau sur la vue topo. La vue topo ne doit pas contenir les hippodromes… Le profil « vfr détaillé » de la V2 est parfait pour la vue topo, et utilise « opentopomap » ». The ergonomist's decisions (13 Nov, afternoon): T1 with a fallback; attribution displayed; tiles only for the displayed view; `meta.net` declares the three hosts already allowed (Sécurisation reads the diff before the push); the box greyed on that base, acting on the fallback; the zoom threshold said.
- **Done**: `lib/map_base.js` `STYLE_TOPO` (a style object, nothing to load; `styleFor` returns it for base `otm-topo`, night included: no dark topographic); the Topo mode (`layers.js`) has base `otm-topo`, no hillshade of ours, no zone; `draw.js` draws our own contour lines only when the base is not OpenTopoMap or has fallen back (`ownContours`); the Layers box is greyed with `contoursOwn` on OpenTopoMap (`fillLayers`). **Fallback** (`screen.js topoError`): three errors of the `otm` source and no tile ever come (`S.topoOk`) → `S.topoDown`, one notification, `setStyle` on the former `ofm-liberty` base, hillshade and own contours back (`relief()`, `ownContours`); `map_base.js` no longer abandons the map to the plain background on an `otm` error (any other error still does). The hint `contoursFar` (once, a floating note) when the box is ticked and the view is under the layer's zoom (9 by default). Tiles are asked by MapLibre for the displayed view only (D216 counts them).
- `meta.net` of the Map lists `a`, `b`, `c.tile.opentopomap.org`: **the effective policy does not move** — `tools/csp_policy.py CONNECT` already allows the three hosts for every page (V2 uses them); the declaration only says the Map's library calls them.
- Noreg D216 (OpenTopoMap base from its three hosts only, no zone, no own contours, credit, box greyed; tiles refused: fallback, one line, own contours back, box acts). Not done in T1: the mission views by family (T2), the graduated frame (T3), the relief setting (T4).

## The runway sign is whole and moves whole; a ground with no file says so (SOG-0319)
- The user (13 Nov, capture of LFBO): « plus de TWY (cf screenshot LFPO) » ; « marqueur de piste décalé… bouger tout le cartouche dans ce cas là » — a « 14R » sign and a second « 14 » cut under the aerodrome's name, no taxiway drawn.
- **Sign**: measured (D217 on the old code): the place reserved in the collision pass was the text's width plus 2 by 14 px (`numBox`), the sign drawn is the text plus 8 (16 at least) by 16 — the aerodrome's name could be placed over its edge. `numPlaces` now reserves the sign itself (1 px rim included, at the final bold font) and offers six places — behind the threshold, farther behind, then each side, near and far — the first free one is taken, and `drawRunways` draws box and text at the place taken (`place.cx`, `place.cy`): when it must give way, the whole sign moves, and no sign is cut. D85 accorded: a beacon box that would sit under a sign is dropped (a hidden beacon costs less than a cut number; the TBS and TD boxes at 390 px, zoom 11.6).
- **Taxiways**: measured on the real published files of the user's data (read-only, never in a test): LFPO's file has 168 taxiways and the Map draws them (156 hits at zoom 13); the ground of **LFBO was never built** (the published ground files are those of LFBD, LFOE, LFPO, LFPT, LFQQ and three others), so the layer drew nothing and said nothing. `sayAbsent` (ground.js): a flight aerodrome that the view shows at the ground zoom, with no file or a failed reading, says once « taxiways of {icao}: no ground data (the « Ground » button reads them) »; not while a reading is under way, nor when the ground is drawn. The LFPO capture of the user is not in `organisation/images/`; if LFPO's taxiways are missing on his device the cause is elsewhere (a basemap, a layer chip) and needs that capture.
- Noreg D217 (the whole sign moves; capture), D218 (the line, once, four languages; none when the ground is drawn).

## The views of a mission map by family (SOG-0300 T2)
- The user (13 Nov): « liste des vues pour les missions civiles : vfr, ifr, fond seul. pour les missions militaires : vfr, topo, ifr, transit basse altitude (rtba + ravitaillement). pour les missions secours, recherche, douane, etc. : vfr, topo, ifr bas, ifr haut ». The ergonomist: the flights' VFR view does not change; the topographic view is a mission view.
- **Done** (`mission_view.js viewsOf`, `layers.js themeProfile`): three lists by the family of the mission's folder — civil (commercial), rescue (MEDEVAC, SAR, FIRE, LE, MARITIME and the French and English words for rescue, search, customs), military (all the others: COMBAT, COMMAND, ISR, AAR, AIRLIFT…). New views: `topo` (the OpenTopoMap base of T1, no zone, no RTBA), `ifrlow` and `ifrhigh` (the flight's Low and High IFR profiles), `transit` (the CAM profile: RTBA, TSA / TRA / CBA, the low-level network and the refuelling axes, at every level); `vfr` is labelled « VFR » (it was « VFR topo »: the topographic view is now its own). `themeOf` gives a rescue family `ifrlow` where it gave `ifr`; `setTheme` refuses a view the family does not list; the kept choice or the use's view is shown even if the list lacks it.
- Which families are which is a **reading of the folder names** (the user gave « secours, recherche, douane, etc. »): LE (law enforcement) and FIRE go with the rescue lists, and a new family not matched is military; to correct if the user means otherwise. Noreg D219 (the three lists; topo = OpenTopoMap; transit = R / TSA and refuelling; a view of another family refused); D138, D147, D152 accorded (they used SAR for IFR and base-only views: now COMMERCIAL for the base-only, COMBAT for IFR and VFR, low IFR for SAR).

## The graduated frame on VFR and Topo; the relief can be switched off (SOG-0300 T3, T4)
- The user (13 Nov): « sur vfr topo, il faut les degrés de latitude longitude (le cadre). on doit pouvoir désactiver le relief dans les paramètres ». The ergonomist: VFR and topographic carry the graduated frame; the relief is switched off in the settings.
- **T3**: the VFR and Topo mode profiles (`layers.js modeProfile`) set `graticule: true` (the Topo profile had it off; the VFR detailed profile of the studio too), which the mission views `vfr` and `topo` inherit; the IFR views keep it as before. Noreg D220 (flights: vfr, topo, low; mission: vfr, topo).
- **T4**: « the settings » of the Map are its Layers sheet (the choices kept on the device); a **« Shaded relief »** box (`relief`) decides the hillshade: default = the view's hillshade (the VFR view of a mission map; the fallback base of the topographic view), acting at once (`setLayer` → `relief()`), kept per mode; greyed with its reason on OpenTopoMap (the relief is in its tiles). A company-wide setting of Réglages (`airline/map_profiles.json`) is not added: the user said « dans les paramètres » and the Map's own boxes already are where the others (contours, graticule) live; to move there if he wants it for all pilots. Noreg D221.

## A hovered route point shown on the map; the points stay during a gesture (SOG-0321)
- The user (13 Nov): « au survol d'un point sur la route, surlignement du point ou du tronçon sur la carte. au déplacement simplifié, afficher les points en plus des AWY (points, et/ou vor/ndb en simplifié, un point ou un cercle) ».
- **Gesture** (`light.js`): the simplified drawing now also draws a **ring of 5 px in the route's colour for each route point** and a **small dot (2 px) for each fix at the end of an airway segment** (`fixList`, one per ~100 m), beside the airways, the aerodromes and the beacons it already had; D222 measures the rings and dots and that the drawing stays at 0.6 ms with 1 500 airway segments (the budget is 16 ms); D68 (the light drawing carries a pan) is green.
- **Hover**: the Map listens to the **window event `route-point-hover`** (`detail: { id }`, the id of a route point, any case; no id or an unknown one clears): `S.hlPoint`, and `drawPointHl` (draw.js) draws a pale wide stroke on the point's two legs and a ring of 11 px around it, under the position of the aircraft, **without moving the camera** (D223). The Map does not need to know who hovers. **Not done on the other side**: the route list of Fuel (Features SOG) and the profile do not yet send the event — Fuel's list must dispatch `route-point-hover` on pointer enter / leave and on touch; for the profile, `setCursor` could send it when the cursor is within 12 px of a point (to decide with the ergonomist).

## Little Navmap said where a procedure is chosen on the Map (SOG-0210, Map side)
- The user (13 Nov): « pas de warn qui dit que la procédure vient de little nav map ? ». Fuel says it (F203); the choose pane of the Map only tagged the row (« · Little Navmap, local »). Now a warning line under the hint (`.mp-ch-lnm`, `procLnmWarn`, four languages): « A procedure of the list is read from Little Navmap: local source, personal use. », shown as soon as one row of the model comes from it (`label.src === 'lnm'`), none otherwise. Noreg D224. D202 no longer waits 3 s before leaving Fuel (SOG-0317 is delivered by Features: the ATIS reading is ignored once Fuel is left): 3 of 3 green.

## A direct keeps the initial route on the Map; the profile says the point under the pointer (SOG-0326, SOG-0321)
- The user (13 Nov, validating SOG-0088): « garder le trajet initial, en violet, écrire le direct en jaune ou vert, ou une couleur qui ressemble (ou un violet pointillés) » ; the ergonomist: the two are shown, the abandoned part thin, the direct a plain stroke with « DCT », no dots (the dots already say the great circle), the hue chosen from the tokens and said.
- **Survey**: the flight does **not** keep the initial route after a « Direct vers… »: `directApply` (Fuel) replaces `route.points` by the new route (the skipped points are gone) and `route.directs[]` only names them (`skipped: ['P2', 'P3']`, no position); the undo copy lives in memory only. Contract written to Features SOG: each `directs[i]` gets `trail: { from, dropped, rejoin }` (positions) — the Map reads it, never writes it (SPEC § 8).
- **Hue**: dark gold `#b8860b` (night `#ffd54f`), `pal.direct`: not the red of the real position (`actual`), not the orange of the STAR (`#d95500`), not the green of the SID (`#1b8a3a`), not a zone tint; the label « DCT » says it where the hue could not (never the hue alone). A solid stroke over the route's own dashed leg (the dashes under it are hidden by its paper edge).
- **Profile**: pointing at (within 12 px) or touching the name of a route point under the cut sends `route-point-hover { id }`, `{ id: null }` between two points, on leaving, on a finger lift and when the Map is left — one event per change, the same contract as the route list of Fuel (F210), highlighted by `drawPointHl`.
- **Found while replaying**: D187 (the online-controller chips) had been red since SOG-0310 (the 44 px zone of the flight's aerodrome took the touch before the chips drawn on it): `tapAt` now answers a touch on the chips first.

## The list of the spaces stays to the right of the graph from 400 px of body (SOG-0307 refused)
- The user (13 Nov 16:21), refusing SOG-0307: « régression : la liste des espaces, qui devait être à droite du graphique, est maintenant à nouveau en bas. » The height fix (D207, 1ebf19404) held; the layout rule did not hold in a narrow window: the list went under the graph below **440 px** of body (SOG-0163's compromise, a phone), and a window or a pane of about 460 px (the user's window of the day, a Map beside Fuel on a small screen) is under it. D207, D139 and D170 passed because they held either the height or one width.
- **Rule**: `narrow = bw < 400 || bw < 440 && S.lvOpen` (`lv.js`): the list is to the right from 400 px, whatever the card; a card opened under 440 px goes under (the stack stays on top, sticky), as before; a phone in portrait (390 and 360 px: body 374 and 344) keeps the list under (D29: 13 spaces on 360 px must show their names). At 430 px: the graph 168 px, the list beside it on two lines per space.
- **D227** holds both in one case, at 1 280, 900 and 1 920 px, beside Fuel (1 280 and 1 100 px), at 460 and 430 px, with 2 and 12 spaces: the list is right of the graph (its left edge past the graph's right edge, its top inside the graph's height), the height is stable in the last second, the map is redrawn four times at most from the tap to the rest.

## Holding points: the red mark always stays, the name moves first; no ghost sign (SOG-0327)
- The user (13 Nov, validating SOG-0297): « si tu as besoin de supprimer un label, tu laisses le holding point ! quitte à les déplacer légèrement pour éviter l'overlap… Quand tu enlèves le label d'un holding, tu laisses son trait rouge ! LFBD : superposition de deux LNA (screenshot). »
- **The mark** (`ground.js`): every holding point shown is drawn with a red **bar across the nearest taxiway** (12 px, 3 px wide, `#d6173f`; a 6 px square when no taxiway is within 14 px), named or not; `S.ground.holdMarks` counts them.
- **The name moves before it goes**: ten candidate places, in this order: right of the mark, left, under, over, the four diagonals, then two places further right and left; the name is dropped only when none is free.
- **The ghost** (the « two LNA »): the three sign writers (twy, apron, hold) painted on `rawCtx(c)` = the canvas' own context, which is **also** the one behind the first, mute pass of the collision pass (`aero_symbols.js pass`: its first pass returns the first candidate for every request): each sign was painted twice, once at its provisional place and once at its decided place — two signs one over the other, wherever a name had moved. `rawCtx` now leaves the mute context mute (`isMuted`: it has its own `measureText`).
- **D228**: four holds a few metres apart on one taxiway (LN, LNA, LM and a nameless one) at zoom 17: four marks, three names, no two sign rectangles overlapping (a first-pass ghost is another rectangle).

## VOR rose: room between the solid points and the numbers (SOG-0328)
- The user (13 Nov, validating SOG-0302): « un peu d'espace entre les 4 pointes de flèches et les chiffres ». The numbers' head touched the base of the solid point of its cardinal point (`R − 0.6 fs` against `R − 0.63 fs`). The numbers now sit 0.3 fs further in (`R − long − 0.92 fs`), the head of the north arrow stops 0.25 fs earlier: a gap of at least a quarter of the number's height at every scale (D209 measures it at 60, 150 and 450 px of radius, in the same cases as the ratios).

## The flight follow-up: what each line reads, and from whom (SOG-0304, the code after Q-0051 « oui » — the note before tranche a)
- The mock-up `maquette/suivi.html` is the contract (nine states, 390 and 1 280). Nothing is written to the shared flight: the follow-up only reads; the one gesture it keeps (« Contacté ») is a per-device state.
- **Tranche a — the sheet / the column, the closed line, the next point, the band.** Reads: the **started flight** (`isStarted`, `started.at`, `progress.actual` and its age, `progress.phase`) and `etaOf` / `plannedPositionAt` of `frame/lib/flight_time.js` (the frame's, already used by `withEta` and the progress line); the next point is the first point of `flownPts()` still ahead of the position (`projectOnRoute`), « time to it » = its ETA − now, « heading after it » = the track of the next leg (`MapsRender.trackOf`); DESCENTE = TOD of the profile plan (`S.prof.plan`, Fuel's) minus the position; PRÉVU AU POINT = `quote.legs` / the plan at the next point against `progress.fuelRemainingKg` — **to ask of Features SOG**: the planned fuel remaining at each point (`quote.legs` carries minutes only today); SÉCURITÉ = the MORA of the current leg (`S.data.moraCells`, the layer's own data, read around the route). Surface: the Map's bottom sheet (the primitive that exists) below 1 000 px, a 340 px column beside the map from 1 000 px; « Suivre » centres on the part left visible.
- **Tranche b — the control.** Reads: `atc.js` (the IVAO / VATSIM feeds the Map already reads, `S.atc.list`: callsign, frequency, network, positioned at its aerodrome) and a **range circle** around the aerodrome (the feed's range when it gives one, else a fixed one per kind: tower, approach — decided 13 Nov: no sector limits are public on an open host); « time before contact » = the first entry of the flown path into the circle of a controller of the flight's network, said « about »; the sound / the warning at under two minutes; « Contacté » = `cache/maps/follow.json` on the device (the position called, the time), never in the flight; the big ground button reads the controller at the departure / arrival aerodrome (`S.atc.list` by ICAO), before departure and after `progress.phase === 'arrived'`.
- **Tranche c — the radio-navigation and the procedure link.** Reads: the navaids of the route legs (`S.data.navaids`, AeroDB's, the same as the map: a leg's means is known only if one end is a navaid; the radial is the track from / to the station, « Pas de balise sur ce tronçon » otherwise) and, in approach, `navaidsOf` of the chosen approach (the ILS frequency); the procedure link = the phase (`progress.phase` + the chosen procedures `route.procedures`) → the existing procedure drawing of the Map (`procs.js`), or the chart when the procedure is not coded (the same route as the airport sheet's chart button).
- Captures against the mock-up at each tranche (390 and 1 280); cases: the closed line and the next point against the frame's ETA; the band against the plan; the contact entry against a circle; « Contacté » surviving a reload.

## The contour-lines note is said only after the box is ticked (D35 red on origin/v3)
- The floating note « visibles à partir du zoom 9 » (SOG-0300) was said at the first drawing of a view whose box is ticked **by default** (VFR): on a phone it covered « Tout remettre » at the foot of Layers (D35: « cannot tap [data-layers-reset] »). It is now said by the ticking itself (`setLayer('contours', true)` sets `S.contoursAsked` and allows the note once more), never by the drawing alone. D229.

## « Autour du vol seulement »: one rectangle per piece of leg, the same for every layer (SOG-0246 refused again)
- The user (13 Nov 17:04): « un rectangle de 4500nm de côté, ça donne deux pays de hauteur. c'est trop :) les airspaces sont mieux calculés, mais ad, points tournants, awy, elles, n'ont manifestement pas le même calcul » (capture 164825: LFOE → KTPA, aerodromes up to Morocco and Canada).
- **Cause**: `corridorBoxes` took the bounding box of the two ends of each leg — one leg of 4 500 NM is one rectangle of 4 500 NM (plus `bboxOf`'s 10 % margin on each side). The airspaces looked better only because `selectAirspaces(…, route)` filters them by their distance to the route afterwards; the aerodromes, fixes, airways, MORA, obstacles and cities had nothing but the rectangle.
- **Rule** (`data.js`): a leg is cut along the rhumb line (the drawn track: straight in Mercator) in pieces of at most `max(100 NM, route length / 48)`, one rectangle per piece (with the corridor's margin), the same list for **every** layer read around the flight and for the profile's reads: on the 4 500 NM leg, about 48 rectangles forming a strip, none within 800 NM of the track. D230.

## The proposals in progress: one window, beside Fuel and on the Map alone (SOG-0224, Map half)
- The user (13 Nov 16:06): « je voulais pouvoir choisir et conserver le détail. Y a-t-il un souci à afficher la popup, comme pour les missions, sur la carte sidecar, switcher carte full, revenir, tout en conservant le statut ? » The ergonomist's specification: one object per flight, held by Fuel (route_alts.json, schema 2, fuel INTEGRATION § 3 bis, 27dfbf758), read by the side map and the full Map, which show the same window.
- **What stopped the full Map**: the window (`altsCard`) existed only on the Map alone — beside Fuel `dual()` cut it —, read the schema-1 fields only (no detail, no age, no open row), and its shown row lived in the Map's memory.
- **Now** (`alts.js`): `altsSanitize` reads, bounded, `computed_at`, `open` and `answer.alternatives[i]` (route, distance, level, deviations: `detailOf`, never the object); the window is shown in **both** modes; the shown row is Fuel's `open` (the Map's default first row only on the Map alone, as before); under the rows the detail of the shown one, then the age (« Calculé à 14:32Z ») or « Périmé » with « Recalculer » (→ `#fuel`) by Fuel's own rule, one function (`frame/lib/route_alts.js` `isStale`: a new AIRAC cycle, the base stamp changed, or the next UTC day for a route over the NAT — never the age alone; my first 12 h rule was the ergonomist's older one, replaced by the user's words « un cache, qui périme uniquement au changement d'airac, ou s'il passe par les nats »); « Choisir cet itinéraire » only on the Map alone (beside Fuel, Fuel's button is the one). A row tapped beside Fuel goes back by `maps-route-alt-show`, which Fuel writes as its `open`.
- **Limit said**: a row tapped on the Map **alone** stays in the Map's memory (Fuel alone writes the document): it is not kept across a change of screen; the one Fuel opened is. The stale test is Fuel's, shared (`isStale`): the Map reads `computed_at`, `base` and the NAT mark of the document and compares the base stamp with its own (`baseStampOf(aerodb.status())`).
- **At 390 px** the window stops 80 px short of the right edge: it never goes under the round buttons of the Map (the word « prise » of its first row was hidden under the enlarge button).
- D231 (red before): the open row, the detail, the age, the stale state, and no « Choose » beside Fuel, on both surfaces.
- **D126 and the window beside Fuel** (the ergonomist, 21 h 22: answer (a) with a reservation): D126's rule « beside Fuel the list is Fuel's: not repeated over the map » stays for the **list** — D126 is unchanged and green — while the window of SOG-0224 now exists beside Fuel for the **detail** only: it appears when a row is open (Fuel's `open`) or shown and has a detail (title, detail, age or « Périmé » with « Recalculer »), never the rows, the legend or « Choisir cet itinéraire » (Fuel's own). On the Map alone the window is complete. D231 holds both (no row beside Fuel, the detail there).

## The settings are read newest-first (D58 under load)
- D58 failed once in a group of nine (« an out-of-range value is 11 ») and passed alone: a real race, not the test's. `readSettings` ran once per change of `airline/map_profiles.json`; two changes in a row (14 then 30) started two reads and the **last to finish** won — a slow old read could overwrite the newer value. Each read now takes a sequence number (`settingsSeq`) and only the latest one assigns (`runwayZoom`, the profiles, the altitude unit). D232 forces the order (the first read slow, the second fast): red before.

## The traffic circuits on the Map (SOG-0253, Map half)
- The user (13 Nov): left-hand by default « est la réalité » ; « si la carte n'est pas lue, on n'affiche rien, bien sûr ! c'est MG si on ne trouve rien » → three states and that is the rule: VAC chart not read: nothing; read and nothing found: « Tour de piste : main gauche (rien de publié sur la carte) »; a circuit extracted: the circuit. The ergonomist's objection to a DRAWN default circuit stands: none is ever drawn.
- **Source**: the user's extractor's XML (`VfrCircuits`, AeroDB's reader 34c24550e, Settings' deposit 3818191f6), read by the launcher's read-only verb `vfr/circuits`. **New**: the Map declares `launcher.routes: ['regen/job']` (`module.js`) and runs that one verb (`circuits.js`) — to be seen by Sécurisation (a module that can run the launcher's jobs, here with a fixed body, read only). Without a launcher (a phone) nothing is read and nothing is drawn.
- Look: fixed wing solid black (night: near white), rotary dotted green, a paper edge under the line, arrows in the order of flight, the altitude (`1000 AAL`) on the longest leg. D233 (the three states, the drawing, the obsolete one dropped).

## The flight follow-up, tranche a (SOG-0304; the user said yes to the mock-up, Q-0051)
- **Surface**: the Map's DOM gets `.mp-main` (a flex wrapper: the box and `.mp-follow`) — column on a phone, row from 1 000 px with the follow-up at 340 px; the sheet stays below. Never over the map (the ergonomist's objection to « une popup »).
- **Data**: nothing new is read — `progressState` (real position, age), `etaOf`, `flownPts`, the profile's TOD. Deviations from the mock-up, said: PLANNED AT THE POINT carries the plan's time and the **fuel remaining now** (the plan's fuel per point is the question to Features SOG: `quote.legs` has minutes only); SAFETY is « — » until tranche c (the MORA of the leg: its cells are read only when the MORA layer is on); the closed line has no control half yet (tranche b).
- D234 (390 and 1 280 px; the three cells, the layout, fold / open, nothing for a flight not started); captures against the mock-up in the case's shots.

## Two minors of 14 Nov (SOG-0348, SOG-0350)
- **SOG-0350** (« volet bas - taille des coches… le calque de préférences sur l'écran fuel »): it is the **Layers sheet of the Map** (opened from the Map beside Fuel or from the Map). On a phone (`(pointer: coarse), (max-width: 700px)`) every row of it is at least `--sog-touch` (44 px) high — the row is the `<label>`, so the whole line is the target — and its box 24 px (they were 32 px rows with the browser's 13 – 20 px boxes). D236 (red before: 24 rows of 32 – 38 px).
- **SOG-0348** (« on ne peut toujours pas choisir… sur la légende. Le survol fonctionne, mais pas le toucher/clic »): **not reproduced** — on the Map alone a tap (390 px, touch) and a click (1 280 px, mouse) on a row of the « Itinéraires proposés » window make it the shown one (D235, green at both). Beside Fuel the window has no rows (the list is Fuel's, D126). If it persists: the surface (the Map alone or beside Fuel), the device, and what the tap changes on screen.

## A failed read never empties what is shown; a layer change asks for nothing the device has (SOG-0349, the Map's part)
- His report, from the phone: after ticking / unticking « Autour du vol », the Map ends with **zero data**. Causes found in the Map (V3 Frame's and AeroDB's surveys of their sides come separately):
  1. **A failed read was an empty answer**: `refresh` turned a failed `loadData` into `{ data: {}, empty: true }` and **replaced** what was shown; inside `loadData` each layer's `.catch(() => [])` did the same per layer. Now a failed layer keeps what the Map showed for it (`prev[name]`), and a wholly failed read leaves `S.data` untouched (`S.loadFailedAt`).
  2. **Every layer change read everything again**: `reprofile` → `invalidate` → `refresh` with the new view box, and the profile (`profile_view.js`) read the airspaces and the airways on each profile rebuild. Now the reads are kept per layer, boxes and parameters (`readOnce`, `S.dataMemo`, 80 entries, emptied by the base's own change event: `S.dataEpoch`), the profile uses the same memo, and a refresh forced by a layer change while the view fits in what is read re-reads the **same box** (draw.js) — its keys are the same, so only the layers that need data they do not have ask the base.
- D237 (red before): unticking a layer that reads nothing of the base makes no read; with the base answering nothing, ticking « Around the flight only » keeps the aerodromes shown.

## Survey, no code: what the Map beside Fuel knows that the full Map does not find again (SOG-0353)
His words: « si on affiche la vue cible dans fuel, et qu'on passe sur carte, on doit voir la vue cible avec les mêmes paramètres… Faut-il une spec pour conserver les données entre les deux ? » The two are the **same module mounted twice** (`maps?pane=1` / `fuel?with=maps` beside Fuel, `maps` full): each mount makes a **new state `S`** (`setS` in `mount`), so only what is written to the device or to the flight survives the change of screen.

**Survives today** (written, read again by the other mount)
1. The **mode** (`preset`: auto / VFR / IFR / …) and **the boxes ticked per mode** (only the differences from the defaults) — `cache/maps/ui.json` (`saveUi`).
2. The **view chosen per mission map**, keyed `<mission>|<file>` (VFR / IFR / base / yaml) — same file (`mission`).
3. What the **flight** carries: its route and points, the chosen runway / SID / STAR / approach (`route.procedures`), the aerodromes, the level, the mission it names (`mission`), the progress; the company's profiles (`airline/map_profiles.json`).
4. Fuel's proposals in progress (`cache/fuel/route_alts.json`, schema 2: the open row, the detail, the age).

**Lost at the change of screen** (in `S`, memory of the mount only)
1. **The provided map shown in place — « la vue cible »**: `S.mapWanted` / `S.mapDef` (the choice of map in the mission window). The view chosen for it is kept (item 2 above) but **which file** was shown is not: the full Map comes back on the flight view with the selector empty. This is his case.
2. **The window of the mission**: folded or open (`mbmin`), the inline question of abandoning, the loading state.
3. **The framing**: centre, zoom, bearing (`S.userMoved` and the camera; the address `?view=w,s,e,n` is read at mount but nothing writes it) — the full Map frames the flight again.
4. **The content open in the sheet** (`S.dpanel`: Layers, the spaces at a point, an aerodrome's content, the weather, the ground) and its details: the space chosen on the profile (`S.selSpace`, `S.lvOpen` card), the aerodrome pinned in the VFR view (`S.vfrPin`), the ground panel's highlighted element (`S.ground.hl`).
5. **The procedure shown**: what is **chosen** survives (it is the flight's); a procedure only **previewed or highlighted** (`S.procs` hover, the « choose on the map » mode `S.choose`, its list and fit) does not.
6. **The profile's state**: the cursor (`S.cursor`), the zoomed window (`S.axw`), the weather cut gesture (« Route weather »).
7. **Transient pointing**: the hovered route point (`S.hlPoint`, the `route-point-hover` event), the hovered proposed route (`S.altHover`), the route shown on the Map alone (`S.altShow`; Fuel's `open` survives), the « Suivre » toggle (`S.follow`) and the follow-up's fold (`S.followOpen`), the edit mode and its undo.
8. **What was read**: `S.data`, the per-layer memo (`S.dataMemo`), the tracks, the wind grids — read again at each mount (the base answers from the device, but nothing is shown until the first read ends).

**What a spec would have to decide** (his question): which of 1 – 7 are a *view* the pilot wants to find again (the shown map, the framing, the mode, the layers, the open content) and which are a gesture (hover, undo, edit); where the shared state lives (a document `cache/maps/state.json` per device, read at mount and written on change — the same place as `ui.json` — rather than a state shared in memory, since the pane and the full Map are never mounted at once); and the rule when the flight changed in between (a state for another flight or another mission is dropped, like Fuel's proposals). No code until the ergonomist's spec.
- **The base's slow or held reads (AeroDB 350f2f157, V3 Frame 3794a0024; the Map's other half)**: `AeroDb.readStatus()` says `{ pending, unreadable, entries: [{ zone, kind, state, retryIn }] }`; an answer given while `pending` > 0 is **partial**. In `data.js` such an answer is **united** with what the Map last showed for that layer (`union`, `keyOf`, `S.dataLast`) instead of replacing it, and is **not kept** in the per-layer memo (the part that arrives completes it). `status()` writes a discreet line — « Lecture de n zone(s)… », then « n zone(s) n'ont pas pu être lues : nouvelle tentative dans s s » (the smallest `retryIn`), redone every 2 s while it lasts — which goes when everything is read. The Map repaints at the base's `change` (it already invalidated, bumped the epoch and drew; the line goes with the next `status()`), with no gesture. Unticking then ticking « Autour du vol » empties nothing. D238 (390 px, red before: the partial answer emptied the airspaces).

## The follow-up on a phone: room for the map and the profile (SOG-0363, the tranche a refused by a phone report)
- The user, from his phone (15 Nov, photo SIG-3b036506ce): « sur petit écran, trop d'infos en même temps rend tout illisible. Le profil vertical n'est plus utilisable, c'est pire en « ouvrant » le volet. » The photo: the map a 60 px band, the follow-up unfolded, the profile under it, the tool row over the first line of the follow-up. The tranche a had been pushed with captures at 390 × 844 only; the rule below is the ergonomist's, measured now at **390 × 667** (his phone).
- **Rule** (D239): the follow-up starts folded on one line; the map keeps at least half of the useful height (`sheetFit`: `half = vh / 2 − the follow-up's height`); one panel unfolded at a time (unfolding the follow-up collapses the sheet and remembers its position to give it back when folded; opening the sheet folds the follow-up: `S.onSheetPos`, called by the sheet's `onChange` and its `onSettle`); the tools stay on the map; the drawing keeps 180 px or the sheet stays at its handle (portrait only). At 390 × 667: map 292 of 553 px, the profile 184.
- **A side effect on the harness**: `tap_airspaces` (maps.py) tapped one fixed place; the taller sheet moves the airspaces, so it now tries five heights.

## The sheet of the spaces at a point on a phone: the card is visible (SOG-0364)
- The user, from his phone (14 Nov, photo SIG-c7c4337ccd): « la fiche de l'espace est invisible, cachée par du blanc, sur le côté de la pile d'espaces ». The photo: « 1 espace sur ce point » in a sheet of 170 px; the stack (the graph, sticky, 110 px at least) covered the whole body; the list and the card were under it, off the screen.
- **Rule** (D240, 390 × 667, red before): on a portrait phone the stack is a **band** (`lv.js`: at most 150 px, 42 % of the body, never more than the body minus 52 px, 64 px at least); the list, then the card, are under it **on the whole width**; the sheet's normal height is that of its content (80 % of the half-view if it is taller), **expanded = the half of the view** (the follow-up's line deducted, SOG-0363); opening a card takes the sheet to expanded (`fillCard`) and closing the content gives it back its place (`S.lvFrom`, `endData`). `sheetFit` adds 12 px to the content height there (the borders): the last line no longer touches the edge.
- **Second pass, the ergonomist's reading of the first capture (15 Nov: « une ligne coupée sous une pile de 180 px qui dessine un seul rectangle : on a déplacé le défaut »)**: (a) **one space** on a portrait phone: **no stack**, its card **open at once** and first, on the whole width (the list row is hidden: it repeats the card), the limits in **one line « SFC → FL115 »** (the card's separator `|` became `→`); (b) **several spaces**: the stack is a **band of 88 px** (95 with its 7 px of padding: the sticky offset is now `-7px` so that a row scrolled under it no longer peeks above), the card of the chosen space under it; (c) the sheet takes the height of its content (the half of the view at most), goes to expanded only if the card still overflows (`fillCard`), and the name, the type and the limits are read without scrolling. D240 holds both cases at 390 × 667; captures `SOG-0364_un_espace_390x667.png` and `SOG-0364_trois_espaces_390x667.png`.
- **Third touch (the ergonomist, same reading)**: while a space's card is open on a phone, the map's two notes under the sheet (« Espaces R, D, P… masqués à ce zoom… », « Relief indisponible… ») took a fifth of the screen and cut the card: they fold (`.mp-data[data-card="1"] .mp-notes{display:none}`, the flag set by `fillCard` / the row toggle and released by `endData`) and come back when the card closes. D240 asserts both.

## The view found again from one mount to the next (SOG-0353, tranche a; the ergonomist's specification of 16 Nov)
- The user, 13 Nov: « si on affiche la vue cible dans fuel, et qu'on passe sur carte, on doit voir la vue cible avec les mêmes paramètres ». Principle (the ergonomist): a VIEW is found again, a GESTURE is not. The two mounts never live together: the shared state is one document of the device, `cache/maps/state.json`, never sent to the repository.
- **Tranche a**: (1) the provided map shown in place of the background (which file of which mission; the selector filled), (2) the framing — centre and zoom — when the pilot moved the map. The heading is not kept: rotation is disabled in the map (`lib/map_base.js`), it is always 0.
- **Validity**: the document carries the flight (departure > arrival) and the mission; another flight, another mission or more than 12 hours: thrown away whole; `?view=` comes first. **Read as an untrusted input** (`parseState`): bounded numbers, keys by `Object.hasOwn`, the file must be one the mission declares (`restoreProvided` checks `mission.maps`), never a path; unreadable = no state, no message.
- **Writes**: on change only (a gesture end, a provided map chosen or left, « Recentre », « Follow », another route), 400 ms after the last change and at unmount; a write is made only if the value changed (`vs.last`).
- **Found while testing (D242)**: the list of the missions can arrive after the mount (first load); the provided map is then taken in `retryMission`, with the camera, when the mission is found.
- **Security review (accepted)**: with `?flight=` (the address chooses the flight view) the state is neither read nor written, as with `?mission=`, the choose mode and the tuning page; a map name or a signature beyond the read bounds (200 / 600 characters, they come from a mission's YAML) is not written; a failed write is silent (a cache).
- **Tranche b** (sheet content with a stable subject, profile open and its window, mission window folded, Follow and its fold) waits for alpha 5. D241 (red before), D242.

## A procedure read in part draws no leg (SOG-0374; the ergonomist's rule of 16 Nov)
- AeroDB now reads the UK SIDs "in part" from the eAIP package (9fd52890c): ONE point per SID (the exit point), the record marked `partial`. `expandedPath` (frame/lib/flight_path.js) made of it a small « sid » leg from the threshold (or the aerodrome) to the exit point: a path nobody had read.
- **Rule**: the Map draws no path it does not have. A record with `partial` is ignored by `expandedPath` as a record of another aerodrome is (`ofIcao`): no procedure leg, no threshold point, no `join` mark; the path stays the route's. A complete SID, a one-point SID that is not marked `partial` keep their legs (the marker decides, not the count of points). The profile, the follow and Fuel's quote read the same path: nothing to change there.
- The screen that says « tracé non lu, voir la carte » is Features SOG's (F231). D243 (red before), D88, D41, D42, D44, D52–D54, D80 and F15 replayed.

## Points without a position keep their place when the Map writes the route (SOG-0375; the ergonomist, 16 Nov)
- The user's decision: the position of a point read in X-Plane no longer leaves with the flight; `route.points` may then carry `{ id, local: 'xplane' }` with a name only. The Map re-reads the record, keeps the points that have a position (`rawPoints`: drawing, hit, distances), and wrote points and text from those alone (`commit`): at the first gesture (move, insert, remove, level, Undo) such a point disappeared from the route and from its text. Red before: D244.
- **Decided**: a point without a position keeps its PLACE. `withUnplaced(old, pts)` puts each of them back in the new list between the same neighbours: after the placed point that preceded it (same name, the nearest to its rank), else before the one that followed it (a moved point changes its name), else at its rank; their order is kept, all their fields too. The Map neither draws nor invents a position for them, and counts them neither in the distance nor in the track. The text is rebuilt from the full list (they are named in it).
- Not done: a card or a handle for such a point (it is not on the map); Undo does not remember them apart (the current record is the reference each time).

## The bubble of the online controllers: one position per line (SOG-0382; the user, 16 Nov, Metro design)
- The bubble « EDDS : contrôleurs en ligne » wrote every position on one line (`GND 118.605 · VATSIM ; STG_APP 125.050 · VATSIM ; TWR …`), and the ellipsis of the hover cut the third one: the frequency, the data of this bubble, was not readable.
- **Decided** (ergonomist): one position per line with its frequency and its network (`TWR 118.800 · VATSIM`), from the ground up — ATIS, DEL, GND, TWR, APP / DEP (APP before DEP), then CTR when it is read; at most eight lines, then « + n autres » (`atcMore`, four languages; the card of the aerodrome gives them all — not built yet). A line wraps rather than ends with an ellipsis (`.mp-row`). Same bubble on a touch (the same `tipAt`).
- The callsign and the frequency come from a third-party network: `esc` at the writing (`tipHtml`), as before; the callsign is also bound by the form `^ICAO_…_(DEL|GND|TWR|APP|DEP|ATIS)$` at the reading. D245 (red before; 390 × 667 and 1440 × 900 captures), D187.

## Wind barbs beside the line, fewer of them (SOG-0383; the user, 16 Nov, capture LFST → EIDW, Metro design; follow-up of SOG-0214 and SOG-0243)
- **Seen**: every barb was set ON the route line, one every 8 NM or so; the line disappeared under them. The user had asked for the staggered placement and a lower density before (SOG-0214 gave the density per zoom, SOG-0243 a gap of 30 px); the offset was never asked, and the density came back too high at this zoom.
- **Decided** (ergonomist): (1) no barb on the line: the foot shifted by half a body (15 px) perpendicular to the line, left of the direction of flight then right, the shaft in the direction of the wind; (2) never two barbs closer than 48 px, at any zoom; (3) a distance mark or a route point keeps its place.
- **Done** (`windsInView`, tips.js): the barbs are kept in the order windsPicked gives (the read ones first) at 48 px from each other on the line, then ordered along the line and given their side one after the other. **Choices of this session** (to relax if wished): rule (3) is measured on the FOOT (8 px from a mark or a route point); a foot that falls on one goes to the other side, else the barb is skipped — the shaft crossing a mark is tolerated (the marks and their labels are drawn again above the barbs, with a halo): a test on the whole shaft skipped almost every barb on a route with a mark every 25 px, or took all the barbs to the side away from the line, which ended the staggering. A read wind sits on a route point, so skipping it there would have removed the read winds (D124, D127).
- **Tests**: D246 (red before: foot 0 px from the line, 33 px between two barbs, a barb on a mark; long and short routes, 1 280 and 390 px, three zooms each; captures). D166, D175 now say 48 px; D174, D176, D195 measure the point on the line (`ax`, `ay`), the foot being off it; D166 asks 4 barbs (a handful) instead of 8 at the working zooms.
- **Retouch** (ergonomist, on the captures of 16 Nov): with the foot alone off the line, one barb in two had its shaft and feathers back ON the line (west wind, route to the north-west) and covered « 400 », « 300 », « 200 » on a phone, the TOC label at 1 280 — the defect again, one time in two. **Rule**: NO part of a barb (foot, shaft, feathers) touches the line. On the wanted side the foot moves further away, perpendicularly, from 15 to 45 px (steps of 3), until the whole barb (the shaft and the band of the feathers, sampled) is at least 6 px from the line; if that is not enough, the other side; else the barb is skipped; the staggering stays the rule where both sides are free. The same test refuses a place where the barb would cover a label of the route (`S.routeLabelRects`: TOC, TOD, names; computed before the barbs now, `draw.js`). The mark / route point test stays on the foot (choice (a) accepted). D246 extended (red before on 4d03af31d: 0.4 px between the barb and the line; and without the label test: a barb on a label).

## A click on a row of the « Proposed routes » window chooses it (SOG-0392; the user, 17 Nov, third time after SOG-0224 and SOG-0348)
- **Seen** (reproduced on the real answer of KABQ → EGLL, three routes, a real mouse, the Map reached from Fuel by the sidebar, and the Map opened alone (the window is rewritten while nothing touches it: the element I had just found was gone when I clicked)): the press, the release, no `click`. A trace of the events: `pointerover`, `pointerdown`, `mousedown`, **a mutation of the window**, `pointerover` (on the new element), `pointerup`, `mouseup`: the row pressed had been replaced, so the browser sent no click. A script click (`el.click()`) worked, which hid it; D235 (Map alone, click at once after a reload) was green for the same reason. The bar-named points of the user's set are NOT the cause (an identifier the Map does not accept, in `ids`, is dropped with no effect on the list): the lost click is the same on a plain set.
- **Cause, two parts** (`alts.js`): (1) `altsCard` wrote `el.innerHTML = html` when `el.innerHTML !== html`; the browser gives back the HTML of the window differently from what was written (`<line … />` of the legend's `<svg>` comes back `<line …></line>`), so the test was always true and the whole window was rewritten at every drawing; (2) the hover (`pointerover`) asked a drawing for every element crossed, and every drawing rewrote the window under the pointer, which fired a new `pointerover`. The click needs the same element at the press and the release; it was a race against the next drawing (`_click_until` of the tests, « a click that a loaded machine may lose », had been absorbing it).
- **Decided**: the window is written only when its text differs from what this code wrote last (a `WeakMap` per element: the rule « a write in the DOM only if the value changes », never compared with a re-read `innerHTML`); the hover asks a drawing only when the hovered row changes. Nothing else changed: a touch very likely had the same loss (the row replaced between `touchstart` and `touchend`; not measured on a phone).
- **Not touched**: `lv.js`, `mission_view.js`, `ground.js`, `screen.js`, `sheet_view.js` and `tips.js` carry the same `innerHTML !== html` test; only `lv.js` writes an `<svg>` (the card of the spaces at a point). To check if a click is ever lost there.
- **Tests**: D248, played on the Map (the user: « pas depuis Carburant, depuis la Carte »), on a set of the shape of his: a free route over the ocean whose points are named with a bar (« 48/50 », « 51/40 »), two variants, a route already chosen: the window is not mutated in a second with the pointer at rest on a row; a press held 250 ms then released chooses the row; Enter on a focused row chooses it. Red before. D235, D231, D126, D202 to replay.

## D131 was red since SOG-0364: the case, not the Map (17 Nov, the ergonomist's order)
- **Seen**: D131 (phone, 390 px) failed on « tap on .mp-lv-list li[data-i] », Locator.tap timeout, on the head of github.com/v3 and already on e755605fa.
- **Cause**: a defect of the CASE. Since 831537012 (15 Nov, SOG-0364: « UN espace = sa fiche d'abord ») a point with ONE space on a phone opens the card at once, full width, and hides the list (`.mp-lv-wrap[data-solo="1"] .mp-lv-list{display:none}`): the row D131 tapped has no box (0 × 0). Checked by hand at 390 × 844: one tap on the map in the R opens « R 61 · zone réglementée » with the list hidden. The Map is right: no tap is lost. The case, written before, still tapped the row of a list that no longer shows.
- **Fixed**: D131 taps the map at the point and waits for the card (« R 61 »), and states that the list is hidden (`display: none`); with several spaces the list comes first (D240, D245). The retry loop « a tap a redraw may lose » is gone with the row it tapped.

## setHtml: a window written again with the same text is not rewritten (SOG-0392, second commit; the ergonomist, 17 Nov)
- **Why**: the proposed-routes fix (alts.js) removed one window whose text always looked changed. The measure showed the mechanism is general: `el.innerHTML !== html` is true as soon as the HTML written is not the one the browser gives back — a straight apostrophe (`esc` writes `&#39;`, the browser gives `'`), an `&`, a quote, an `<svg>` with self-closing tags. The mission banner (a French title almost always has an apostrophe: « Mission d'essai »), the notes and the status of the sheet, and the legend have the same test.
- **What was measured, and what was not**: the proposed-routes window was written at EVERY drawing (and by the hover), hence the lost click. The other writers are called on events — the banner on its own handlers and on the mission's arrival, the notes at each status update (and, during a started flight, at each progress tick), the legend on each profile drawing —, not at every drawing: forced drawings rewrite nothing of them (measured). The first version of D250 assumed otherwise and passed on the old code; it now calls the writers again directly. The risk is a call that lands between a press and a release, or a repeated call, replacing the element under the pointer.
- **Decided**: `setHtml(el, html)` in state.js: writes only when `html` differs from what it wrote last in that element (a `WeakMap`), true when it wrote. Used where the test was: `alts.js` (its own `WeakMap` removed), `screen.js` (notes, status), `sheet_view.js` (legend), `mission_view.js` (banner). A window the code also fills by another path must not use it.
- **Not touched**: `lv.js` (card), `ground.js` (list), `tips.js` (bubble: it follows the pointer, nothing to click): written on an event.
- **Tests**: D250 (red before, measured on the old code: three calls of `bannerFill` = three mutations): the mission banner (the fixture mission has a straight apostrophe in its title) written again three times keeps its elements, and a click held 250 ms on its cross across two writes still asks; a note with an apostrophe written again keeps its elements. D248 (the proposed routes) stays.
## NAT routes the flight cannot take, withdrawn (SOG-0391 c; the user, 17 Nov; the ergonomist's rule of 9 h 18)
- **Seen**: a free route towards the east at FL350 passing 13:30–16:30 Z, the NAT of the day all westbound and valid 11:30–19:00 Z: the Map drew them all alike, with their levels, as routes the flight could take.
- **Where the window was lost: nowhere.** `nat_tracks.json` carries `from` and `to` for each route; `aerodb.natTracks()` returns them with `west` and `east`; `loadData` passes them to `drawNat`. Nothing had to be passed on: the Map only never used them. Not one file outside `modules/maps` was touched.
- **Decided** (ergonomist): with a flight, a route of the other sense, or whose window does not hold the time the flight passes the ocean entry, is withdrawn (paler, label without levels); a flight with no time: the sense alone; no flight: unchanged; a route with no readable window keeps its line; the values of the file bounded and cleaned.
- **Choices of this session** (to relax if wished): (1) the « time the flight passes it » is the estimated time at the CLOSEST approach of the flight to any point of the route (within 400 NM), not at a named entry fix: the file gives a list of fixes, the entry depends on the sense, and the windows are hours wide; (2) the flight's sense is the longitude difference between its first and its last point, 10° or more (a flight inside Europe has no sense: only the time rule can withdraw a route); (3) a route with a window that cannot be read is NEVER withdrawn, even when its sense is the other one (literal reading of « garde le trait actuel »); (4) a route with both lists of levels has no sense; (5) 30 % for the line, 45 % for the label, no new text (the Map's manual says it in four languages, SPEC § 6.3).
- **Done**: `cleanNat` (data.js: untrusted file), `natFlightOf` (flight_time.js: the sense and the passage time, estimated by `etaOf` on the flown path), `natFaded` and `drawNat` (render_airspace.js), `natFlight` in `env` (render.js, draw.js; only when the NAT layer is on, never on a mission map nor while choosing on the map).
- **Tests**: D249 (red before): east and west routes, a window that holds the passage, one that ended before departure, one with no window, a flight with a time and one without; the labels read from the drawing; the pure parts (`cleanNat`, `natFaded`) for the bounds. Captures with and without a time.
- **Retouched** (ergonomist, 17 Nov, on the first delivery): (1) choice 1 above is replaced: the time judged is the estimated time at the ENTRY of the route for the flight's sense (the west end of its list of points for a flight to the east, the east end for a flight to the west), 400 NM at most — the engine's rule (its field `at`), Carburant and the Map must not contradict each other; the closest approach was a point of the route that could be its exit; (2) NEW guard: a route the flight FOLLOWS (its route goes through at least two points of the route, within 15 NM) is never withdrawn — red before: a flight flying a route from end to end and leaving it after its window ended was judged at its exit and paled while flown (`follows`, flight_time.js); (3) choice 3 above is replaced: a route of the OTHER sense is withdrawn even with no readable window; an unreadable window drops the time criterion only. D249 now covers the entry (a route whose closest approach is 3 h after its entry), the followed route, the other sense with no window.

## NAT routes: the calculation's list first, then the Map's own judgement (SOG-0391 c, the user's return, 17 Nov)
- **Seen** (the user, EGGW → KJFK computed at the clock): the six NAT routes the calculation had dropped for the time stayed crisp on the Map. The first rule of the Map said « a flight with no time: the sense alone », which contradicted Carburant: with no time of its own the flight takes the clock.
- **Decided** (ergonomist, first the departure, then, better, the list): when the itinerary shown carries `answer.sections.rejected` (Features SOG's commit (b) of SOG-0391 keeps it in `route_alts.json`: `[{ track, code, text, levels, at, entry, from, to }]`, 40 at most), the Map withdraws EXACTLY those routes by their letter, whatever the code, keeps the others crisp and does not judge again — one truth for Carburant and the Map, also when the engine's judgement point changes (SOG-0403). Without that list (a flight with no calculation) the Map judges itself: sense, then the time — in this order the departure the calculation took (`answer.sections.depart.time`, `basis`), the flight's own time, else none. The Map's point of judgement (the entry, or 30° W) is NOT changed here (AeroDB's check in the official source). `computed_at` is not used.
- **Read** (`altsSanitize`, an untrusted entry): `rejected` = the set of the letters (upper case, 1 to 4 signs, 40 entries at most, anything else dropped), null when the answer has no such list; `depart` = `{ ms, basis }` (ISO UTC in Z, basis of 12 signs). `natFlightOf` lends the departure of the calculation as the flight's planned time (a started flight keeps its real time) and carries `rejected`; `natFaded` (render_airspace.js): a route the flight FOLLOWS is never withdrawn, then the list when there is one, else the rule above.
- **Tests**: D251 (red before) in two sets: with the list (`EIN` dropped though its window holds the passage: withdrawn; `Eold` and `W1`, which the Map would have judged out, stay crisp), without it (the departure of the calculation judges: `Eold` and `W1` withdrawn, `Ein` kept).
- **To note**: after « Choose this route » the proposals are cleared, and with them the list and the departure the Map used; the flight's own time, if Carburant writes one, then takes over.

## The NAT layer asks for a re-reading without its own guard (SOG-0413; the user, 17 Nov)
- **Seen**: the source (nms.aim.faa.gov/nat) gives only the message in progress; to fill the gaps the routes must be read again WHILE each message is active. `natCheck` (data.js) called `aerodb.natEnsure()` only when `st.expired !== false`: a message still valid was never read again from the Map.
- **Decided** (ergonomist): the rule of re-reading is put in ONE place, `aerodb.natEnsure` (expired, or the last reading older than an hour, on a workstation with a launcher; « forced » by the screen of Fuel); the Map calls it, without a guard of its own, when the NAT layer is shown — once per mounting (`S.natAsked`). On a phone paired or with no launcher `natEnsure` returns at once, as before.
- **Prepared before the reader's push**: with the present reader, `natEnsure` returns at once when the routes are valid (`s0.expired === false`), so this change is harmless until the reader carries the new rule. Tested on a stand-in reader (D252).
## The pilot's gesture wins over the room rule of the sheet (SOG-0416, the follow-up of SOG-0363; the ergonomist, 17 Nov)
- **Seen** (D4, red since 1996ce516, measured by Essais): at 390 × 520 the sheet starts folded (SOG-0363: on a portrait phone the drawing keeps 180 readable px or does not open); a tap on the handle opened it, and 1.5 s later `data-sheet` was « collapsed » again, panel 45 px, no cut: `sheetFit` runs at each resize, content and data arrival and, while a drawing is shown and the room is short, folds the sheet by `queueMicrotask(set('collapsed'))`. The pilot could never read the cut at that size.
- **Decided** (ergonomist): the pilot's gesture wins. `makeSheet` notes the moment of the last gesture on the handle or the head (`pointerup`, `click`, `keydown`, capture, before the sheet changes position: `S.sheetGestureAt`); `onChange` sets `S.sheetUser` when a position is taken within 400 ms of a gesture (true unless the position is « collapsed »), and clears it when the code itself folds the sheet; `sheetFit` does not fold while `S.sheetUser`. The rule is kept for what the code opens by itself. **The gesture is for the window it was made in, within one browser bar**: `S.sheetUser` holds the width and the height of the window at the gesture and counts while the width is the same, the orientation is the same and the height has moved by `BROWSER_BAR_PX` = 100 px at most. Reason (the ergonomist's objection to an exact size): on a phone the address bar and the toolbar of the browser, shown or hidden, change the height by 50 to 100 px with no gesture of the pilot — the sheet he opened would have been folded again, the very defect of the card. A change of width, a turn, or a real reduction (the keyboard: 250 px and more) forgets the gesture and the room rule applies again (D4 opens and folds the sheet in a large window, then shrinks it to 390 × 520: the sheet must fold by itself there; D253: gesture at 580 px, 60 px less: still open; 180 px less: folded).
- **Not a gesture on the sheet**: the chips of the spaces and the close cross sit in the head but are not the sheet (the `ignore` of `createSheet`): their click does not mark a gesture. Found by D4 on 674d19591 (Essais): the case taps the « weather » chip, then resizes to 390 × 520 at once; the position the code takes by itself within 400 ms of that click passed for the pilot's, and the sheet stayed open where the room rule must fold it.
- **Measured by hand** at 390 × 520: open by a real tap, `sheetFit` run four times: still « default », panel 170 px; with the flag cleared by hand, one run folds it.
- **Tests**: D4 (red before, measured by Essais on 716cab998): folded at 520 px, opened by a tap on the handle, still open and the cut drawn 1.5 s after.
## The map's own resize no longer asks a drawing (SOG-0364 follow-up; the ergonomist, 17 Nov: « la hauteur du volet posée une fois, pas de seuil relevé »)
- **Seen** (D146, first red 818d1c02b, measured by Essais with the new list of who asks): between the tap on a space block and the rest, six drawings, the limit of SOG-0185 being four. Who asked: the cursor of the profile (`profile_view.js:509` via `541`, the tap on the block: 4 asks, merged into 2 drawings), **the map's own resize** (`Map.moving` ← MapLibre ← `mapSize` ← `draw` at 1495 and 1517 ms: 2 drawings), and the settle of the sheet (`onSheetSettled`: 1 drawing, wanted).
- **Cause**: `draw()` brings the MapLibre canvas back to the size of its frame (`mapSize` → `map.resize()`); MapLibre fires `move` synchronously, and `map.on('move', moving)` asked a new drawing for a size the drawing in progress was already painting at. When the sheet takes the height of its content (SOG-0364) the map is resized, hence two drawings more.
- **Second red** (Essais, 3639f4926, `move` alone guarded): still six drawings, with the parent's `screen.js` too. The callers now: the cursor (3, 1157, 1162, 1472 ms), then at 1489 and 1508 ms `Map.settle` (`draw.js:298`) ← MapLibre ← `mapSize` ← `draw`, and the sheet's settle (1612 ms). `map.resize()` fires `movestart`, `move`, `resize`, `moveend` one after the other, synchronously: `map.on('moveend', settle)` drew once more at the rest of a resize that was only the module's own. First guess incomplete (I had read `Map.moving` as the only caller).
- **Decided**: `move` AND `moveend` ask nothing while the resize is the module's own (`isOwnResize(map)`, already the mark that keeps a resize from being taken for the user's gesture). The sheet's height is not touched (it was never set twice: the resize came from the drawing, not from a second height). The limit of four stays.
- **Condition of the ergonomist** (a count does not say the LAST drawing is at the right size): D146 also checks, at rest and with the sheet at the height of the card, that the drawing of the layers has the size and the place of the map frame, that the map canvas has the size of its container and that the bitmap is the box times the pixel ratio — nothing shifted, nothing stretched.
- **Third red** (Essais, ef1b9f6bd, `move` and `moveend` guarded): still six; `Map.settle` is gone, but two drawings now come from the END OF A DATA READ (`refresh`, `data.js:746`, `else schedule()`) at 1484 and 1502 ms, right after the resize of the map: `draw()` asks `refresh` when the box it wants (the view + 15 %) is no longer inside the box read, and the read's arrival draws again. Not a mistake of the guards: it is the data the larger map needs. Why twice (a second resize between the two drawings? the box moving each time?) is not known: the case now records, for each drawing, the height of the map canvas and the south/north of the box read, so the next failure says it. The limit of four stays; no threshold raised.
- **Fourth reading** (Essais, e3a34b432, with the height of the map canvas and the box read per drawing): the canvas goes 509 → 436 → 363 px in 135 ms (1504, 1523, 1526 ms) — the sheet GLIDES to the height of its content and each drawing, asked meanwhile (the cursor), brings the map to the frame's height of that instant (`mapSize`); the box read goes [41.64, 48.25] → [42.13, 47.79] → [42.61, 47.33], the view + 15 % of each height, one read and one more drawing for each. So my earlier sentence « the sheet's height is not touched » was wrong: the frame follows the glide, step by step. **Decided**: while the sheet glides (`S.dataEl.getAnimations()` running) and the data shown are fresh, of the same corridor, `draw()` does not ask `refresh`: what is read stays shown, `onSheetSettled` (120 ms after the end of the glide, or at its end) draws once more at the final size and reads then. A first reading (no data yet), a changed corridor or an invalidated read is never deferred. Expected: the two reads of 1505 and 1524 ms and their drawings gone, four left (the cursor ×2, the drawing at 1504, the settle).
- **Fifth reading** (Essais, 5a0afd2c0): the same six; the test « the sheet glides (`getAnimations` running) AND fresh data of the same corridor » was not true when the reads were asked (and my model of the asks left the shrink of the box unexplained: a smaller view lies inside the box already read, yet each ask read a smaller box). **Decided**, a condition that depends on fewer unknowns: `onChange` of the sheet marks `S.sheetBusyAt`, `onSheetSettled` clears it, and `draw()` asks no read while the mark is younger than 600 ms (or an animation runs) and some data are shown. The bound keeps the read if the end never comes. The case now notes, at each drawing, the age of the mark, the number of running animations of the sheet and the generation of the data shown / asked, so that the next failure says which condition holds.
- **Sixth reading** (Essais, 74342333f, with the age of the mark): the mark came too late — set at ~1483 ms by `onChange`, after the draw of 1481 ms (canvas already 436) had asked its read — and the read of the settle (1618 ms) comes after `onSheetSettled` cleared it. Generation 1/1 (fresh) at every drawing, no animation running: the sheet's height is changed through its CSS tokens, not by an animation. **Done**: the mark is also set when `sheetFit` changes a height token (the start of the change, not its first effect). **Still unexplained**: each ask read a box the size of the view of that instant (509 → 436 → 363) although a smaller view lies inside the box already read, and the data were fresh: the condition that fires is neither a larger view nor a stale read. `draw()` now keeps why it asked (`S.askWhy`: inside the box read, same corridor, fresh, the south and north wanted, the corridors) and the case notes it at each drawing: the next failure names the condition.
- **Seventh reading** (Essais, 2c2b7d43e): five drawings; the mark now comes in time (age 5 ms at the drawing of 1504 ms: that read is deferred); one read is left, right after `onSheetSettled` (1633 ms), with `askWhy` = [not inside the box read, same corridor, fresh, south 42.61, north 47.33]: the wanted box is SMALLER than the one read and yet « not inside ». South and north are inside: the longitudes are the only ones left. **Cause (deduced, not measured)**: the box read is the wanted box of the first drawing, to the last bit; after a resize MapLibre gives the same longitude bounds to within 1e-13, so `want.w` falls a hair under `box.w` and `within` (strict) says no — every change of height of the map read again, whatever the size. **Done**: `within` accepts a millionth of the size of the box read (`data.js`); `askWhy` also keeps the four longitudes, so that if the deduction is wrong the next line shows them. Expected: no read left, four drawings (the cursor ×2, 1504, the settle). Kept: the mark of the sheet's change (it spares the reads that a real change of the view would ask during the glide).
- **Eighth reading — a fault of design, not of noise** (Essais, 98af24ab5: the contract's « no re-read » fails once: the canvas goes 455 → 459 px at the rest, the wanted area (view + 15 %) 43.96–46.03 → 43.95–46.04 N, the longitudes differ by 1.4e-12): `draw()` compared the area WANTED (view + 15 %) to the area READ (itself a view + 15 % of an earlier instant), so the margin of 15 % gave no hysteresis and any growth of the view, 4 px included, read again. **Decided** (ergonomist): the VIEW (`wide`, with its overflow) is compared to the area read; the margin of 15 % is kept for the area TO READ (`want`). The tolerance of `within` stays (it also spares the noise of the longitudes) and so does the mark of the sheet's change (no reading during its glide). Test D256 (the reading by displacement): a drag of 6 % of the height stays inside the margin (no reading), a drag of 60 % leaves it (ONE reading, the area read covers the new view, its data are the last ones).
- **Contract, written in causes** (decided by the ergonomist, 17 Nov, SOG-0364: the count of four stays, but is no longer a bare number): between the tap on a block of spaces and the rest, **the cursor of the tap: two drawings at most** (the asks within 40 ms are one), **the end of the glide of the sheet: one drawing, at the rest**, **no re-read of the data for a change of size that leaves the view inside the area already read**. D146 checks each cause (who asked each drawing is in the failure line) and keeps `<= 4` in all. `S.askWhy` (the reason of an ask) was a diagnostic of the product code: removed from `draw.js` once the cause was named (the failure line of the case, the stack of each ask, says who asked a re-read).
- **Not measured here**: I cannot replay the case; D146 says it (6 → 3 expected: two for the cursor, one for the settle).

## The alternates Fuel proposes are put forward on the Map (SOG-0398, lot 2; the ergonomist, 17 Nov; contract of Features SOG)
- **Contract**: the LOCAL document `cache/fuel/altn_candidates.json` (policy `cache`: this device, never synchronised, never `data/`), written by Fuel alone, with the window event `fuel-altn-candidates` (detail = the document): `{ schema: 1, updated_at, arr, key, list: [{ icao ^[A-Z0-9]{4}$, name (text, 60 signs), lat, lon, nm (from the ARRIVAL, 30–300), state 'ok' | 'warn' (never red or grey), why (closed codes: aids-visual, wx-ifr, wx-unread), fuel { amount, unit kg | lb, min } | null }] }`, seven at most, already sorted by priority; Fuel writes `list: []` when the arrival changes or the proposal is closed.
- **Read** (`altn.js`, `altnSanitize`; the document is an untrusted input): schema 1; seven kept at most in the order of the document; a badly formed entry (identifier, position, state other than ok / warn) dropped; names cleaned (no control signs nor `<>`, 60 signs) and always written as TEXT; motive codes outside the closed list dropped; numbers bounded. Drawn only when `arr` is the arrival of the flight shown (`current()`), never on a mission map, in the choose mode or in Edit.
- **Drawn** (`drawProposedAltn`, after the proposed routes) — retouched on the ergonomist's reading of D259 (18 h 32): a ring of the state's colour — green `#2e7d32` / orange `#e65100` by day, `#69d28a` / `#ffb74d` by night, never red (the proposed routes' fault) nor grey (the flight's own alternate) — with its **sign** inside, as in Fuel (the colour alone is not enough): ✓ suitable, ! to check (no ✕: the document carries no refused state), drawn as strokes, never a font; the label is the **identifier alone** (seven names near the arrival would cover it: the name is in the sheet); an identifier never covers the route's labels nor another one **and is never left out** (the ergonomist: the code is the aerodrome's name, an anonymous ring is useless): eight places near the ring, then further and further (36 to 100 px, twelve directions) with a **leader line** back to the ring, and when everything is taken the place that covers least; the aerodromes the route already names are not drawn twice; **the flight's CURRENT alternate (the grey ring and its code) stays above the proposed layer** (the ergonomist, 17 Nov: it is what the pilot compares the proposals to): its place and its code are reserved before the proposals are placed, and `draw.js` draws it again after them (D259). **The view keeps the arrival and the proposed aerodromes** (`fitOf` takes them in with a margin of 40 NM; `fitPad`: 12 px, 72 px to the right for the buttons, 44 px below for the information button) when the layer appears or goes away (`refit`), unless the user has moved the map. The legend (« i ») says green and orange, with their signs. **The pilot may hide it** (the ergonomist, 17 Nov, once Features SOG decided that folding the list in Fuel no longer clears the document: the list is empty only at « Take » or when the arrival changes): the box « Proposed alternates » of the Layers panel (`altnProp`, `layers.js`; not kept on the device, not in the display profile) is ticked while a proposal exists for the arrival shown, disabled without one; unticked, the layer stays hidden (and the view stops keeping the aerodromes) until the NEXT proposal — the first after an empty one, or one whose aerodromes differ (`S.altnSig`); a rewrite of the same proposal does not bring it back; « Reset all » does.
- **Touch → hand back** (`altnTap`, `altnPick`): a touch (20 px) opens the sheet of the aerodrome (state, distance from the arrival, motives translated ×4, alternate fuel) with « Propose to Fuel », which sends `maps-altn-pick { icao }` beside Fuel (`?pane=1` / `?with=`) or goes to `#fuel?altn=<ICAO>`; only an identifier of the list goes. The Map writes nothing: Fuel shows « Proposed: LFMT — Take » and writes the Alternate field only on Take.
- **Goes away when Fuel withdraws** (the ergonomist: the layer must disappear without leaving the screen): a `list: []` (an aerodrome taken, « Propose » closed, another arrival) with the event, or the document rewritten or deleted (read again by the watcher), clears it (`put`); the document is read again at each rewrite when it is not older than the last one posed (`S.altnAt`, the `updated_at`), so that a rewrite without an event is not missed and an old document does not replace a fresher event.
- **Tests**: D259 (dual, alone, another arrival): nine entries given, two malformed and one red: seven drawn, only ok / warn, plain names; the touch opens the card, the event / the address carries the ICAO only, no write of the data layer; another arrival: nothing drawn. Captures `D259_<mode>.png`.
## A point read in X-Plane that this device does not know (SOG-0420, the ergonomist, 17 Nov: « la Carte ne trace jamais comme certain ce qu'elle ne sait pas »)
- **Seen**: the fallback of the point search (SOG-0397, AeroDB) places points from the X-Plane of the workstation; their position never leaves it (SOG-0375): the deposited flight keeps `{ id, local: 'xplane' }` without latitude or longitude. `pointsOf` kept the placed points only: after a reload the Map jumped over that point and drew STRAIGHT between its neighbours, as if it were the route.
- **Position found again, on the workstation only, never written** (`xpResolve`, `data.js`): (a) the cache of the device `cache/fuel/route_alts.json` (read by the Map: `S.alts`) — the proposal whose identifiers hold ALL the names of the route, otherwise it is not the route of this flight; (b) `aerodb.coords(id)` — accepted only if it answers `local: true, source: 'xplane'` (a published point of the same name is not the point). Positions live in `S.xpPos` (the memory of the Map). `S.route.flight` is the route with those positions (for the drawing, the path, the cut); `S.route.raw` is the record as read: the editing (`edit.js`, `rawFlight()`) works on `raw`, so nothing found here is ever written.
- **Not found: a hole, said** — the placed point that follows an unknown one carries `gapBefore` (the names): the leg that leads to it is drawn in **grey dots** (`render_route.js`, `kindOf`: full / direct / gap; never the route colour, never the direct's dashes), the floating note « Position of ALLRY unknown on this device » is said once per name and mounting, and the profile (`buildProfile`/`drawProfile`) and the weather cut (`showWeather`) say « Unavailable on this device: position of ALLRY unknown » — nothing is drawn across the hole (the ergonomist: rare case, no hatched hole, no drawing by stretches).
- **Distances**: the Map does not compute a distance through the hole. The total and the times of the flight are numbers deposited with it (`quote.distanceNm`, `quote.minutes`, computed on the workstation with the true positions); the NM marks stop at the last known point and resume at the next, at the flight distance when exactly one point is unknown (`gapShift` = `quote.distanceNm` minus what the known legs add up to; `render.js marks`); with several holes, or without `quote.distanceNm`, no mark is drawn after the hole.
- **Bounds on a record any pilot can write** (Sécurisation, 17 Nov): at most 600 points are looked at, an identifier must be `[A-Z0-9]{1,12}` (anything else is a point without position, said unknown as a group: `?`); at most 50 `aerodb.coords` calls per mounting; the names are said at most three times per mounting (`xpNames`: three names then `+n`); `quote.distanceNm` is taken only up to 25 000 NM for the marks and the times. **The weather cut and the network** (Sécurisation, 17 Nov, decided: as it is): the cut asks `ctx.weather.grid(places…)` with places sampled along `S.route.flight`, but the real request carries the CENTRES OF THE CELLS of the model (`weather_store.cellOf`, cells of 0.1° to 0.25°, six miles at least), a cell that any point of the base, of a flight or of X-Plane would share, never the position of the waypoint: not « a point from X-Plane » in the sense of the user's rule. If the grid model ever goes below 0.1°, the question is to be taken again.
- **The note is said when the answers are in** (the ergonomist, 17 Nov: on the workstation the first reading of the flight listed the point unknown and said it, then aerodb answered and the note stayed, false): `xpLook` counts the searches in progress (`S.xpPending`), the flight is read again once when the last one answers, and `xpSay` says a name only 1.2 s after the last reading of the flight and never while a search is running (the proposals of the cache can arrive just after): a name that was found is not said. The point found here carries `xp: true`: its tip (`tipAt`) says its name and « X-Plane, local » (`procX`). D257 (aerodb, cache): no note, the tip; the capture is taken before the insertion of the edit test.
- **Choosing a procedure** (`choose.js` reads the completed copy as an input of its model, and writes nothing: it hands the choice back to Fuel by the address): D258 proves it with a position found here: no `put` / `remove` of the data layer, the flight kept still has the point without latitude or longitude.
- **Tests**: D257 in three modes (unknown: grey leg, no stroke of three points in the route colour, the note, the sheet's message, no profile; aerodb stub `local xplane`: the point drawn like the others, no message; cache: the proposal's names hold the route: same) and, in each, the deposited flight still has no latitude nor longitude for ALLRY; capture `D257_<mode>.png`.
- **Times of passage after the hole** (the ergonomist, 17 Nov: « jamais une heure que nous savons fausse »; an hour computed on the direct is too early): `withEta` / `progressState` / the NAT timing use `timedPath()` (`flight_time.js`): with ONE unknown point and the distance of the flight deposited, the distances of the points after the hole are shifted by `gapShift` (the hole's NM) and the times follow at the speed of the flight (`legTimes` spreads the quote's minutes over the longer distance); when `quote.legs` hold a minute for every point of the path (by name) the times are Fuel's own and are kept as they are; otherwise NO time is written after the hole. The planned aircraft (« prévu 14:32Z ») is not drawn while it is in the hole. D257 (unknown): times shifted with the distance, none after the hole without it.

## One-way airways: the sense is a point of the cartouche, cut by a white line (SOG-0461, the user, 18 Nov)

SOG-0078 had a small arrow from zoom 9 only, beside the cartouche box. The user: the sense must appear **with** the cartouche (never at another zoom) and, second capture (`organisation/images/SOG-0461_awy_cartouche_voulu.png`): « c'est le prolongement du cartouche, mais avec un liseré blanc, comme si on avait donné un coup de couteau ». **First reading, corrected by the user**: a small detached arrow beside the cartouche — wrong; the user wants the cartouche to keep its point, with the point cut from the body by a white line. Done: for a one-way segment whose cartouche is placed, a triangle as high as the cartouche (half-height = the cartouche's), in the airway's colour (the cartouche's), its base 1.8 px after the downstream end of the cartouche, the background colour stroked around it (so that the white line is the cartouche edge and also cuts the airway's stroke around the point); on a route branch (the cartouche painted over the route) its point is too. At every zoom (D264 at an effective zoom of 5.7). **Not asked and decided**: a segment with no cartouche (under 60 px, names off, place taken) keeps the earlier small arrow at the middle from zoom 9, now edged in the background colour. The point may extend about 1 px beyond the cartouche's reserved radius at most. Captures D265, shown to the user by the ergonomist before the push.
## `zonesLayer`: a `fill` option, one number for the whole layer (SOG-0456, request of « Mission creation », 18 Nov)

The airspace layer of the mission map filled each space at 25 %: with dozens of overlapping spaces the mission disappeared under them; the card asks for outlines. Asked: `fill` (0 to 1) replacing the .25 of the ordinary entities (called with .04), or a per-entity property. **Chosen: the option for the whole layer**, not a property per entity: the caller wants one look for a layer; a per-entity value would have to travel in the data, and the layer already has its per-entity words (`tone`, `picked`, `approx`, `partial`). `picked` (.45) and `partial` (.06) keep theirs, so that a chosen space still shows; a value outside 0..1 or not a number is ignored (.25), nothing is clamped. Nothing changes for the Data map (no option). Case D266.

## The Map draws a mission through the reader's rule, by filtering what it parses (SOG-0448 / SOG-0459, 18 Nov)

The Map has its own mission reader (`mission.js`, the studio's rules: points, zones, maps, route) and its shape is not that of `readMission` (`frame/lib/mission.js`), where `pilotView` lives. **Choice**: not to port the Map to the reader's shape (a rewrite of the mission views for no gain), and not to write a rule of its own: `pilot.js` reads the file with `readMission`, asks `pilotView` what is hidden, and takes exactly those places, zones and the target out of the YAML **before** `MapsMission.parse` — so the points, the framing of the maps (`extentOf`, which fits all points and zones) and the route tokens are drawn from the visible part, and nothing is left to filter afterwards. **The aliases** (Sécurisation's review, 18 Nov: a place written under `waypoints:` / `points:` / `rdv:` / `points_tournants:` / `turningPoints:`, or under `mission:`, which the Map reads and the reader does not, escaped the filter when only a closed drawer cited it): `pilot.js` hands the reader a copy of the file where those places sit with the ones it knows (`turning_points`, `rendezvous`; zones under `mission:` too), so the reader — its rule, its resolution of the drawers' routes and keys — judges every place the Map would draw; the rule is still written once, in the reader, and the file itself is not modified (D263, aliases closed → open → not mine). **Beyond the reader's lists** (Sécurisation: the sheet lists read 60 turning points, 60 rendezvous, 40 zones): the reader's `points` map takes every place with an identifier, so the 61st place cited by a closed drawer is still judged and hidden (D263, 61 places); a zone beyond 40 is not in the reader's zones, so it is not kept (fail closed). Places are removed by identifier where the reader names them hidden; zones are kept only if the reader keeps them (a zone with no identifier is not cited: hidden); a mission without a drawer returns the same object. Inputs: `drawersState` reads `cache/missions/open_<ID>.json` through `openPath` / `readOpen` of Affectation (their contract, AFFECTATION_MISSIONS.md § 11.4: no document, another mission, not mine, a day old → closed). **Found by D267 and fixed**: `pilotStart` is installed at the end of the mounting, so a document written between the reading of the mission and the watch was lost (the case failed once in two): the state is read once when the watch is laid, as `altnStart` does. **Not done, said**: the « Reveal the whole mission » choice of the registry (§ 11.3) is a session state of the Missions screen, never stored: the Map cannot know it and stays at the visible part; the limit of the document (the sheet's last computation) is in SPEC § 15.

## `startTiles` offline: only a style that needs a host gives `null` (SOG-0446, request of « Mission creation » through the ergonomist, 18 Nov)

`startTiles` returned `null` at once when `navigator.onLine` was false, for any style. That guard was written for the styles of the Map, which are all addresses or remote tiles: waiting 10 s for tiles that cannot come is pointless. It also shut out a plain local style (a background alone, which the mission workshop wants to draw offline, where a mission is written on a plane). The guard is now `needsNetwork(style)`: an address, a source with `tiles` / `url` / an address for its data, `glyphs` or `sprite` need a host and still give `null` at once; a style given as an object with local sources only is drawn, MapLibre being a file of the repository. Nothing changes for the Map and Atmosphere, whose styles are remote. Bench `lib/test/map_edit.html?offline`, case D262 (red before: no map; the three remote forms still null in under 2 s).

## The editing base is extracted from the Edit mode, not copied (SOG-0446; the ergonomist, 17 Nov: the form accepted before the code)

`lib/map_edit.js` and `lib/terrain.js` (INTEGRATION.md § 7 bis) hold what a module that edits on a map needs. **The Map's Edit mode goes through them**: `pointAt` is `hitTest`, `anchors` is `anchorsOf`, `snapAt` is `snapTo`, « Undo » is `createUndo`, the press on a turning point and its drag are `dragHandles`, the long press that adds a point is `tapPosition` — one code, two users, so that « Mission creation » does not carry a copy that drifts. Behaviour kept to the letter (D30, D153, D154 unchanged): the press is taken in the capture phase before MapLibre, the touch that ends a drag or a long press is not a simple touch (`S.edit.tapGuard`), `S.edit.drag` keeps its shape for the canvas drawing. What is not extracted: the commit of the flight (`commit`, `movePoint`, `insertPoint`), the card of a point and the level gestures on the profile — they are the Map's own. The base adds no host and reads nothing from the page; the relief is read through the caller's loader. **Why a fresh file and not `map_base.js`**: a page that only displays a map (the Data module's map of zones) must not load editing code. The notes that changed the contract of the table are at the end of § 7 bis.

## One great-circle distance: the frame's `gcNm`, 3 440,065 NM (SOG-0468 (2); the ergonomist, 18 Nov)

The Atmosphere (`atmo.js`) and the editing base (`lib/map_edit.js`) wrote their own haversine, at 3 440,065 NM and at 6 371 008,8 m (1,3e-6 apart). The ergonomist's rule: ONE radius for the whole suite, the one of the route engine (`tools/route_engine/geo.py` `R_NM`), so that the page and the engine give the same distance to the NM. Both now take `gcNm` of `frame/lib/geo.js` (V3 Frame's function): `atmo.js` re-exports it for its importers; `map_edit.js` multiplies by 1 852 for its metres and takes the radius of its circle from the same function (half a great circle is π·R), so that the circle drawn and the radius measured stay one value. Measured before the change (200 000 random pairs, Europe): one radius changes a rounded value in 0,04 % of the pairs at 1 NM, 0,38 % at 0,1 NM, 3,7 % at 0,01 NM; no figure of the cases moved (D260–D265, the Atmosphere tag 24/24). `modules/maps/flight_time.js` keeps its `R = 3440.065` : it is the scale of a Mercator projection in `alongRoute`, not a great circle (the value is already the single radius); `render.js` and `vertical_profile.js` are classic scripts (no import) and stay out of this lot. Case D283.

### The last radii of the Map: `R_NM` (SOG-0468 (2), 18 Nov)

`R_NM` is exported by `frame/lib/geo.js` (V3 Frame, 7f58c2019). The ES modules of the Map read it (`flight_time.js` `alongRoute`, `state.js` `greatCircle`). The two classic scripts cannot import: `render.js` and `lib/vertical_profile.js` name the radius once, as a COPY of `R_NM` with its comment (the way their copies of `rhumbNm` already are), and derive their metres from it (`R_NM * 1852`). The great circle of `render.js` was at 6 371 008,8 m, the profile at 6 371 000 m: 1,3e-6 and 6e-8 from the single radius, below any figure the cases state. Case D284 (the literal appears 0 times in the ES modules, once in each classic script, no radius in metres, `MapsRender.gc` = `gcNm` to 1e-9 NM).

### The accent folding: `stripMarks` of the frame (SOG-0468 (2), 19 Nov)

`frame/lib/text.js` (V3 Frame, 86ad26e96) gives the primitive `stripMarks` and five forms. `find.js` (the loupe: capitals) and `ground.js` (the ground list: lower case) took their copy of the NFD folding from it: `stripMarks(v).toUpperCase()` and `stripMarks(s).toLowerCase()`, and NOT `foldUpper` / `foldLower`, which also trim: the copies did not, and a search keeps its blank (`Q = fold(q).trim()` in the loupe trims where it means to). `mission.js` and `lib/vertical_profile.js` are classic scripts: they cannot import, their copies stay, as the copies of `rhumbNm` do. Case D285.

### The classic scripts read the frame's folding: `window.SogFrame.text` (SOG-0468 (2), 19 Nov)

`mission.js` (`keyNorm`) and `lib/vertical_profile.js` (`zNorm`) are the two last copies of the accent folding in the Map; they are classic scripts, so they read `window.SogFrame.text` (frozen, set by the frame before the first screen) at the call instead of importing. `zNorm` = `foldAlnum` exactly; `keyNorm` = `wordsOf(s).replace(/ /g, '_')`, exact because the only spaces in the result are the ones `wordsOf` writes. Without the frame text (`null`: its load failed) they return the empty text: a key that matches nothing, no throw, and no copy kept as a fallback (a copy that drifts is the debt this removes). The four benches that load these scripts outside the frame set `window.SogFrame = { text }` themselves with a module script ahead of them; the two that ran their checks in an inline classic script (`test/mission.html`, `test/profile.html`) run them as a module so that it runs after the module that gives the text. Case D286.

### A tile in error does not abandon the base (SOG-0512, 19 Nov)

Seen on the Map beside Fuel (the relay, in the user's Chrome): the wheel does not zoom, `.mp-map` has no child, no console error. The plain background (the fallback when the MapLibre base does not come) has no zoom and no pan of its own: a Map in that state cannot zoom. `startTiles` gave the base up on any `error` event before the load except the topographic source's; measured here with the real tile host: all `planet` tiles answered 500 → no canvas, no zoom (a 404 on the glyphs: nothing, the base stays). The rule is now: an error of a TILE (`e.tile`) is MapLibre's business; an error without a tile (the style, a source's description) and the 10 s wait still give the base up, and then the plain background is the answer, as before. NOT established: that the user's Chrome met exactly this (no network trace of it yet); it is the one way found to reach that state with the signs seen, and the case keeps it. Case D287.

### Said when the base is given up, and a translator that did not exist (SOG-0512, 19 Nov)

The relay asked that the pilot know why the zoom is dead. `module.js` now asks for ONE floating notice (`ctx.notify`, `warn`) with the existing words `TX.plain` when the base did not come for a route that wanted it AND the browser says it is online (`navigator.onLine !== false`): offline, or with no route, the plain background is the expected state and the note of the sheet (`TX.plain` again, `screen.js`) is enough; no new text, so nothing for the ergonomist to choose. Found on the way: the failure path of `loadLibs()` called `tt(TX.libsFailed, …)`, a translator that exists in the other files of the Map but not in `module.js` (there: `ctx.t`): a ReferenceError inside the `catch`, so the notice was never shown. Cases D288 (the notice once, none offline) and D289 (a missing library: the notice, no other error).
### The labels of the Map and the route line; a MORA that gives way (SOG-0515, 19 Nov)

The user's rule (capture UPALO V20 LUVOP LFRN): a way the route does NOT follow never has its cartouche under the route line — it moves along its way, or is drawn above for lack of room; a way the route follows may stay under. The existing placement (`offRoute` in `render.js`) already puts first the places the route line does not cut, and keeps the cut ones as a last resort; what it did not do was say so to the painter: the cartouche of such a way was painted with the airways, before the route. `env.crossesRoute` (the same test, `crossed`) now lets `drawAirways` paint the cartouche that took a cut place with the route-followed ones (`ends.over`, after the route, with the background edge); its rank in the placer stays `airway`. Second rule: a MORA never covers a text, it is moved inside its cell or left out at this zoom: `force: "reserve"` (paint at the centre even with no place) is removed from `drawGridMora`; the MORA of a cell where a text already stands is now not drawn, where it used to be painted over it. Measured on a bench of invented data (`test/render.html`): D290 (the way lying along the route: over; the way crossed in its middle: slid clear), D291 (a block reserved at the cell: no MORA), D292 (captures).

### Holding points: drawn with the main taxiways; searched by the ground search (SOG-0518, 19 Nov)

The user: « un contrôle donne le nom du point d'arrêt » (capture EGLL, « NEVIS »). Corrected by the user: the thing to search holds with is the ground search (the filter of the ground list, `gSearch`: « chercher une voie de circulation, un poste, une attente »), not the loupe of the Map; and it finds them already. So: no code for the search (case D294 proves it: the filter finds the mark, the row says its kind, a touch frames the hold at zoom 17), the loupe (`find.js`) is not changed. The one change: the holds and their names come at the zoom of the names of the main taxiways, `Z_LINE` (13), instead of `Z_NAME` (15, SOG-0195), with the placement that was there (D112 states the threshold and was changed with that decision, not relaxed). Case D295 (captures).

### One label for a hold and its taxiway; the hold zoom is a parameter (SOG-0518, recette, 19 Nov)

Recette KO: the same name twice, red (hold) and yellow (taxiway), and the labels cover the platform. Measured on the real ground file of EGLL (`data/proc/ground/EGLL.json`, OSM, cycle 2026-11-16): 288 holds (every one on a node of a taxiway, 0 to 5 m), 107 named by their `ref`, 181 unnamed (red bar only); 37 hold names are also the name of the taxiway they stand on (short links, median 97 m, carrying the same ref). Decision of the relay (a): ONE label, the taxiway one; the hold keeps its red bar without a name when its mark equals the name of a taxiway within 5 m (`dupHolds`, `ground.js`, once per file; a hold with the same name farther than 5 m keeps its label). Hold labels drawn on EGLL (view centred, 1280 px): zoom 13: 73 (31 duplicates), 13.4: 80 (33), 14: 50 (20), 15: 3; without the duplicates: 42, 47, 30. The zoom is a screen decision of the user (Q-0127): 14, « essayons, on verra à l'usage » (13 was the first reading, 15 the old one): `Z_HOLD` in `ground.js`, one constant to change; the main taxiways stay at 13 (D112 states both). The manuals of the aerodrome ground still say 13: manuals and help are done before a release (Q-0129), not in a lot. Cases D296, D297.

### A cruise under the relief is said by the profile block, once (SOG-0502, 21 Nov)

The ergonomist decided the form: margin < 0 red « Croisière sous le relief : {ft} ft trop bas, à {nm} NM après {point} », 0 to 499 ft orange « Croisière à {ft} ft seulement au-dessus du relief, à {nm} NM après {point} », above nothing; on the profile the faulty part of the cruise line in the alert colour plus a mark with the number at the lowest point (never the colour alone); one line under the profile, written by the profile block wherever it is placed. Done in `modules/maps/lib/profile_embed.js`: `clearance(data)` (the measure, `{ minFt, atNm, below, level, after }`; `after` = the last NAMED point before the lowest one, `afterNm` = the NM from that point: « à {nm} NM après {point} » counts AFTER the point, the relay's reading of the first capture, which said 62 NM for a point 5 NM after P2), `paintClear` (drawing, over `MapsProfile.draw`, colours from the frame tokens `err` / `warn`), `clearLine` (the `<p data-clear-line>` under the canvas, or under its container when the canvas is absolutely placed, as in the Map), `clearSay` (the sentence, four languages, the caller's translator `ctx.t`). The Map's profile (`profile_view.js`) calls the first three after its own draw and says what it painted in `data-clear` of its canvas; the workshop gives `drawProfile` its translator, and loses its own rows `atProfBelow` / `atProfLow` and its line. One threshold (`CLEAR_ORANGE_FT` = 500) until SOG-0534 reads the flight rules. When the path never levels off (the level is out of reach on a short route: `plan.toc` and `plan.tod` meet), the measure is taken on the 5 % to 95 % of the route as before, but a thin margin is a climb's and says nothing: only a margin under 0 is red (D277 found the orange mark drawn on an absurd level). The « revue du vol » of the ergonomist's brief is not a screen: the review list of Fuel is untouched. Decided limits: the number mark is placed under the cruise line (below the name of its level) and above it when the bottom is short, without the Map's label placer, so on a crowded profile it can overlap another label.

### The weather of a proposed alternate: its own word, never « suitable » when it is not known (SOG-0544, 21 Nov)

Fuel now reads the weather of the seven aerodromes it proposes, and says why a weather is not known (modules/fuel/INTEGRATION.md
§ 3 ter, Features SOG with the yes of BUGS SOG). The closed list `WHY` of `altn.js` gains, after `wx-unread`, `wx-notaf`,
`wx-notime`, `wx-outside`, `wx-nocat`, in Fuel's order. Their words are Fuel's whole sentences (`TX.altnWhy`), taken word for word in
the four languages so that the two modules say the same; `wx-outside` and `wx-nocat` carry their hours in `wxv` (`{ at }`,
`{ a, b }`). The document is an untrusted input: an hour is read by its own key (`own`) and the strict pattern `^\d{2}:\d{2}Z$`; a
missing or malformed hour drops that reason (never a string shown as it is) and the aerodrome stays « To check ». Any of the five
codes of an unknown weather makes the state `warn` whatever the document says: an aerodrome whose weather is not known is never drawn
green with a tick. Nothing else changes: `rwy-unread`, `aids-unread` and D259 are untouched. Cases D302 (the list, the hours, the
state) and D303 (the sheet, at 1280 and 390), red before.

### The sheet of a tapped place keeps clear of the Map buttons; the distance follows the language (SOG-0549, 21 Nov)

The relay's capture (D303_390_fr_wx.png): at 390 the sheet of a proposed alternate opened under the column of tool buttons and its lines were cut; « 83.2 NM » in French; « 2 600 lb » while Fuel shows kg. Decisions: (1) the placement is in `showTip`, the one function that places every sheet of the Map (points, navaids, alternates), not in the alternates' code: it reads the free band `[lo, hi]` between the buttons of the overlay at the height of the sheet (a button of the right half closes the band on its left, one of the left half opens it on its right), sets the sheet inside it and, when it is wider than the band, narrows its `max-width` (the text wraps, the sheet grows taller, the band is read again at the new height). The natural width is measured with the sheet at the left edge: an absolutely placed element shrinks to the room on the right of its left edge, so a width measured at the previous place was too small (the first try left the sheet 8 px under the buttons for that reason). (2) The distance is `toLocaleString(lang, { maximumFractionDigits: 1 })`, not `nmTxt` (which drops the decimal from 10 NM): Fuel already rounds it to the tenth and the relay wants « 83,2 ». (3) The fuel unit is not converted by the Map: the document says `fuel.amount` and `fuel.unit` in the unit Fuel DISPLAYS (agreed with Features SOG, who wrote it in `altnDocWrite` in a lot of its own after SOG-0544, pushed before this one); the sheet shows what the document says. Case D310 taps the ring of each of the seven aerodromes (the exact place of its ring: the rings lie close together at 390), reads the rectangle of the sheet against every button of the overlay and the whole map, the cut lines, and the distance written as the language does; red at 390 before the change (two sheets under the buttons) and at 1280 (« 40.2 »).
### The flight's procedures drawn as the mock-up says (SOG-0569, 23 Nov)

First code lot; the mock-up `maquette/procedures.html` v2 (validated by the ergonomist) is the contract. Decisions: (1) the flight's SID, STAR and approach take the route's colour and thickness (`flightCol`, `ROUTE_HALO` 7.5 / `ROUTE_W` 4 as `render_route.js`); the three `--sog-map-*` tokens and `colOf` are NOT removed and NOT changed: the alternates (`alts.js:193-195`, `415`) and the runway arrows keep them, and Fuel's points list (`modules/fuel/module.js:3096-3098`, a 3 px left border) reads them too, which no longer matches the map of the flight: card SOG-0592 for Features. (2) The missed approach was drawn at every zoom (dashed, in the approach hue); it now comes with the zoom, with the fixes' names (`near`, the `procCons` threshold): far it is not drawn, close it is grey, dotted, named « approche interrompue » (ergonomist, 23 Nov: no button, no gesture). (3) No segment from the end of the STAR to the start of an approach that is not attached: `procGap(path)` compares the STAR record's last point with the first point of the approach (flight_path.js melts them into one when they are the same, so the path alone cannot tell); the distance and the profile still count that leg (they are the flown path, `frame/lib`, not touched). (4) The sentence of the missing link is `TX.procNoLink` (four languages), the one of Fuel and of the approach choice, word for word; the second of the two sessions to code it copies it and adds a case that compares the two texts in the four languages. (5) `procHues` of the palette read the eight named tokens `--sog-proc-1…8` (`tokens.css`, day and night; blue, orange, green, teal, gold, brown, olive, red last); the choose mode's hues change with them. (6) Not in this lot: the numbered discs, the cap of eight and its notification (they belong to the comparison list of Features' approach choice) and the producer of `rec.unordered` (AeroDB): the Map reads the field and draws the points alone.

### Replay corrections of D41, D313, D314, D312 (SOG-0569, SOG-0207, 24 Nov)

The replay of the head `2dc080e7f` was red on four cases. The expectations are NOT relaxed; three cases read the wrong thing, one was a defect of the code.

- **D41** counted the grey of the missed approach among the hues of the flight's SID, STAR and approach. The missed approach is drawn grey and dotted on purpose when the map is close (the zoom of the fixes' names), so the case now counts the hues of the flight's legs without it: they must be the route's colour only, as before. The grey is checked apart, at its place, in the same case: absent at 100 px per degree, present at 400, dotted, in the muted token, named « approche interrompue ».
- **D313** read the note's HTML as text with a regular expression, so the escaped apostrophe (`&#39;`) was compared with `'`. It now reads `textContent`; the expected sentence is the same, word for word, with the two points and the name of the arrival (`TX.procNoLink`).
- **D314** redrew the map but did not write the notes again, so the sentence of the missing link stayed after the STAR was made to end where the approach starts. It now calls `writeNotes()` after the change; the expectation (no sentence when the approach starts where the STAR ends, the sentence when they are apart, asserted just before in the same case) is unchanged.
- **D312** (`#maps?follow=1`) found a real defect: the follow was set and released at once while the map was still moving (opening frame). `easeTo` stopped the running move, whose `moveend` cleared `selfMove`, and the follow's own `movestart` then passed for a gesture of the pilot. The code now stops the running move BEFORE setting `selfMove` (`flight_time.js`), and the request of the address and the return of the follow are cleared only by a real gesture on the map (pointer, touch, wheel, key: `screen.js`), not by any map move such as a resize. The probe of the replay then showed the same ordering problem the other way round: the opening frame (`fitMap`, an animated `flyTo`) started after the follow's `easeTo`, stopped it, and its own `movestart` found `selfMove` already cleared by the `moveend` of the follow's move. A flag shared by two moves cannot be right in every order, so the module's camera moves (`easeTo` of the follow, `jumpTo` and `fitBounds` of the framing) now carry the event data `MODULE_MOVE` (`state.js`) that MapLibre hands to their `movestart`: the gesture detector ignores any move carrying it (`e.module`), whatever the order. `selfMove` stays for the code that reads it.

### D42 and the marks in the void of a missing link (SOG-0569, 24 Nov)

The replay of `104dfaa54` was red on D42 (« the NM marks follow the flown path: a round step, regular, none beyond its end », 390 fr, deterministic, green on `09ed92c2d`). It is NOT a regression of the step: it is the new rule of the ergonomist (retouche 5, « aucune marque là où aucun trait n'est dessiné »), which makes a hole in the regular sequence of the marks, over the leg that joins the end of the STAR to the start of the unattached approach (that fixture has one: XT02 → XF01). The expectation keeps everything it checked (first mark at the step, a round regular step, none beyond the end, taken from the flown path) and exempts ONE thing, the marks that fall strictly inside the void; the void is read from `procGap` and the flown distances of its two ends, not written in the case. The distance of the flight is unchanged.

### Choose on the map: tick, then choose (SOG-0569 (a1), 24 Nov)

The validated contract is the mock-up `maquette/procedures.html` (scenes `#choisir0`, `#choisir5`, `#choisir8`, branch `sog-0569-maquette`). Points of the implementation that the mock-up did not decide, and what was chosen:

- **What is drawn as candidates** is unchanged: the family touched (`model.focus`), or the first family of procedures at entry; the chosen procedure of every family and the ticked ones are drawn whatever their family. The nine STARs of the test aerodrome stay « shown 6 + fold » in the list (the length and grouping of the list belong to the Features lot).
- **Numbers and hues**: the lowest free number of eight, kept while the procedure is ticked (`S.choose.slot`, not the model: the model's `sel` stays the only state of what is *chosen*, and what Fuel receives). A procedure chosen leaves the map of ticks (`slot.delete`), the one it replaces is not ticked again by itself.
- **« Aucune » and the ✕ of the summary** (ergonomist, 24 Nov): « Aucune » stays — « no procedure » is a CHOICE of the pilot (Fuel receives `none`), a datum distinct from « not chosen yet » — and follows the rule of the chosen row: offered under each title until it is the choice, then the state « Aucune · choisie pour le vol » (no button, no box, no sample), replaced by a procedure chosen afterwards. The ✕ of the summary lines is REMOVED (`TX.chClear` too, four languages, and the manual): it did exactly what « Aucune » does, under the wrong word « Retirer : … » (a case, D60, showed the same key `star: none`); no fact distinguished them.
- **The chosen trace is not touchable** on the map (it is not in `hits.lines`): a candidate that runs under it stays reachable. The transition of the chosen approach takes its colour.
- **Names**: no cartouche per family at the entry points any more (a candidate has no name); the ticked ones and the chosen one write `cartText(it)` beside their disc or along their trace through `place` (`NAME_AT` fractions, never forced: a name without room is not written, the disc says the number); the highlighted procedure keeps its cartouche with the full name.
- **Touch target**: `hit_target.js` (`radiusFor()` from the device's declaration at a tap, `radiusFor('mouse')` at a hover), the nearest point of each trace computed here (`nearestOn`).
- **Captures**: D318 (day) and D319 (night), 390 and 1280, `D31x_<width>_choisir0|5|8.png`. Not done here: the flight's own procedures in the choose mode, the replacement of « ⌛ » in the lists (SOG-0602), the grouping of the approaches by continuity with the arrival (Features).

- **Contrast of the number in a disc (measured, WCAG relative luminance)**: the hues do not move, the INK adapts (`inkOn`: the first of white `#ffffff`, `#101820`, black `#000000` that holds 4.5 : 1). Day (hue → ink, ratio): 1 `#1565c0` white 5.75; 2 `#d84315` BLACK 4.73 (white would be 4.44, `#101820` 4.03); 3 `#2e7d32` white 5.13; 4 `#00838f` white 4.52; 5 `#8f6a00` white 4.97; 6 `#6d4c41` white 7.61; 7 `#4f7500` white 5.42; 8 `#c62828` white 5.62. Night, ink `#101820`: 1 `#64b5f6` 8.08; 2 `#ffa65c` 9.25; 3 `#7bd88a` 10.25; 4 `#4dd0e1` 9.74; 5 `#f0c24b` 10.67; 6 `#c8a38f` 7.75; 7 `#b4e04a` 11.68; 8 `#ff7b72` 7.10. No token is added (the first draft added `--sog-proc-ink` to `frame/design/tokens.css`; the ink being computed at the source, that file is not touched by this lot).

- **24 Nov 2026 — SOG-0626, D79 counts per FRAME of the overlay, with its counter-proof** (the relay: « un rouge sous une passe verrouillée est un défaut, du cas ou de l'écran, jamais de la charge »). D79 ("LFML written once") once went red « LFML labels: 2 » under load (27 cases in parallel, `--jobs 4`) and green alone. Cause read with the snapshot of the red (Essais): the case counted every `fillText('LFML')` since its hook, over SEVERAL draws; under load a second draw coming from the page itself (data arriving) fell inside the 300 ms wait, so LFML was written once in each of two draws — « 2 », while the capture of the red shows a single LFML. The hook now files the texts of the overlay canvas (`.mp-over`) frame by frame (the overlay is cleared once at the head of each frame: `draw.js`, `raw.clearRect(0, 0, CW, CH)`) and the case demands at most one LFML in EACH frame. **Counter-proof** (the case keeps it in itself, deterministic): the same hook fed with a mutation — one frame of an `.mp-over` canvas where LFML is written twice, then a frame where it is written once — counts `[0, 2, 1]`: the check (`max == 1`) would be RED on the doubled frame; two frames with one write each count `1` and `1` and stay green. The runway numbers written twice in the choose mode (black boxes of the mode, gray box beside the airfield, seen on D318 and on D66 of 23 Nov, before (a1)) are another defect, before (a1): SOG-0626.
- **24 Nov 2026 (later) — D79 told one frame from the next at any device ratio, and says when it cannot** (Essais: D79 red once in four passes, « LFML written [2] time(s) in each frame », `--jobs 4`). The list `[2]` has ONE element: the only « frame » is the initial one — the full clear of the overlay was never recognised, so the count was again over several drawings. Cause: the hook took a clear for a frame boundary only when `a >= canvas.width && b >= canvas.height`, but draw.js clears in CSS pixels under the device-ratio transform (`setTransform(dpr…)` then `clearRect(0, 0, CW, CH)`), and the canvas width is not always a whole number of CSS pixels: at a ratio of 2, or at a width a hair short, the clear was a hair under the canvas and no boundary was seen. The boundary is now the clear's size in DEVICE pixels (`a * transform.a >= canvas.width - 2`, same for the height), and the case first demands that a boundary WAS seen (`len(per) >= 2`: « the frames of the overlay are told apart »), so that it can no longer count over several drawings in silence. Counter-proofs kept, plus one: a frame at a ratio of 2 and at a width of 299.6 is told apart (`[0, 1, 1]`; the old condition misses both). Proved in a browser on a bare page: the doubled frame `[0, 2, 1]`, the two frames `[0, 1, 1]`, the ratio-2 / fractional frames `[0, 1, 1]`.
- **24 Nov 2026 — SOG-0626, the collision pass no longer writes each runway number twice: the gray boxes are gone** (the ergonomist, on D318 at 390: « les pistes de LFML sont écrites DEUX fois »). One cause for both gray boxes (« 31 » on the left, « 13 » on the right): the first, muted round wrote the numbers for real at their trial places, grayed by the veil. A first capture of the fixed head still showed the right-hand box, and it was taken for a remainder of another origin (the probes found no text, sprite, image or element of the page behind it): it was a STALE file of an earlier red run, byte for byte the same size as the red ones; the captures written by the fixed head (D326 at 390 and 1280, then D326_redraw) show the black boxes only, and the gray pixels counted on the overlay (36 at 1280, 100 at 390) are the arrows, graticule and dashes, stable through a second drawing. Lesson kept: a capture is read with its timestamp, and the file name of a case that writes by case name and not by width is copied after each width. Before (a1): D66 of 23 Nov shows it. Four probes of D326 narrowed it (not a `fillText` of a 2D canvas under another name, not a small sprite, not a `drawImage`, not an element of the page; the pixels were on the overlay canvas itself, written by the same call). The stack of the second write (Essais, probe v6): `drawRunways` < `L.paint` < `draw.js` < `render.js` < `aero_symbols.js` `pass`, at its line 460 for the first write and 510 for the second: the collision pass plays each layer twice, the first round with a MUTED context. `drawRunways` took the raw context from `ctx.canvas` (to leave the themed context, which would repaint the pure black of the sign with the ink of the design), which bypasses the mute: the first round wrote the numbers for real at their trial places, under the veil of the choose mode (a black box dimmed to gray), the second at the places kept. Fix: the raw context is taken only when the context is not the muted one (`hasOwnProperty('measureText')`, the test `ground.js` already used for the same reason). A defect of the flight view too (the trial and the kept places often coincide there, so the double drawing was not seen).
- **24 Nov 2026 — SOG-0569 (follow-up), the number disc of a ticked procedure stays whole inside the map; known limit of the names** (the relay, on D318 choisir8 at 1280: two discs touched the top edge and were cut in half, the names were whole). The disc takes the same rectangle as the names (`[EDGE, W - EDGE_R] × [EDGE, H - EDGE]`, disc radius included): of the seven places tried (`DISC_AT`) only those whose disc fits are scored; when none fits, four fallback places (`DISC_AT_MORE`: .75, .85, .92, .03 of the trace); when none fits at all, the old choice (the best of `DISC_AT`) is kept, because a disc is the only mark of a number and is never dropped. The names got the same kind of fallback in the previous lot (`NAME_AT` gains .8, .9 and .1: on a long STAR all the original places could lie outside the map, and the name then vanished). Known limit: the map is not reframed for the discs either; a trace entirely outside the map keeps its disc where it was.
- **25 Nov 2026 — SOG-0633, « Follow » keeps the aircraft and its ghost centred** (the user: « garder l'appareil (et son fantôme) centré(s) »; the ergonomist's rule). Fact first: the ghost exists (the planned position at the current hour, `drawProgress`: the hollow aircraft « planned 14:32Z »). The rule: the follow recentres and NEVER zooms; if both fit together in the view at the current zoom the centre is their middle, else the real aircraft (priority). Chosen test of « fit »: the pixel distance of the two (`map.project`) is at most the view's width and height minus twice a margin of `2 × PLANE_R + 8` px (the aircraft, the ghost and the air for « prévu »), measured on the map's container; the middle is taken in pixels and un-projected (Mercator, linear). A defect found by the case at 390 (Essais): pressing « Follow » set `userMoved` false and the follow line then appears, the map loses 8 px of height, the sheet's `settle` re-framed the whole route (zoom 8 → 4.97): the rule « never a zoom » was false there. `sheet_view.js settle` no longer re-frames while `S.follow` is on (the follow owns the view). Not decided here: the sheet's overlap on the view is not subtracted (the follow has always centred on the container's centre), and the other re-framings (`data.js`: new aerodromes proposed by Fuel, another route) still run under the follow.
- **25 Nov 2026 — SOG-0602, « périmé » in words everywhere on the Map** (the ergonomist: « ⌛ » reads « calculation in progress »). SOG-0569 had already given the trace the word (`stateOf`); the symbol stayed in four places: the row and the cartouche of the choose mode (`choose.js`), the line of a pinned aerodrome (`coverage.js`), the aerodrome card (`procLabel`) and the legend (`sheet_view.js`). All take `TX.procStale`, the word the frame's catalogue and Données already use, taken over as it is, never translated again; the explanation « read under an earlier cycle » (`procOutdated`) is the tooltip of the word. The legend row goes: a word explains itself; `S.lgOutdated` and `OUTDATED` are removed (nothing else read them). The Fuel module (its option labels end with « ⌛ ») is not touched here: its own decision.
- **24 Nov 2026 — SOG-0617, the mission chip in the head line of the Map's sheet** (the user, P1). Fuel already had the chip "Mission <ID>" in its header; Features SOG made it one component (`modules/fuel/mission_chip.js`: `chipHtml`, `CSS`, `TX`). Chosen place: the head line of the sheet, right of Couches (the left group), not the right group (its three chips and the "Whole flight" button already fill the line at 390) and not the map's button column (a chip there would hide the map; the head is where the flight's context lives: its title, its summary). The chip is made by `chipHtml(tt, id, { action: 'mission', away: true })` (the title says the sheet opens in Fuel), written when its markup changes; a touch goes to `#fuel?focus=mission`. It shows the mission of the flight (`route.flight.mission`), not the mission whose map is shown in place (`#maps?mission=<ID>`: its title already names it). The sheet's drag takes the pointer on any press in the head except what `ignore` names (`[data-dclose], .mp-chips`): the chip's slot is named there too (`.mp-mslot`), else the press captured the pointer and the click never reached the chip with a mouse (D329 at 1280, red before the fix; a touch at 390 passed). Not decided here: a chip on a narrow head ellipses its text (`max-width: 42vw`).
- **24 Nov 2026 — SOG-0569, the name of a ticked procedure stays inside the map** (the relay, on D318 at 390: « le nom de la quatrième procédure cochée est coupé par le bord haut de la carte »; the ergonomist: the framing of the choose mode must account for the names, or the name slides lower on its trace). Chosen: the name slides (`namesOf` already offers six places along the trace, `NAME_AT`): `place()` is now given the rectangle in which the box must lie, the layer passes `[EDGE, W - EDGE_R] × [EDGE, H - EDGE]` (the margins the cartouches already keep: 4 px, and 56 px on the right for the buttons), and a place whose box leaves it is not offered; with no place that holds, the name is not written, as for any name without room. The framing was not changed: it already frames the aerodrome and its procedures (D73, D86); widening it to hold every name would shrink the map at each tick. Case D327 (eight ticked, every name box inside the map).

### Choose on the map, third version: one touch chooses, the runway first (SOG-0654, 26 Nov)

Mock-up `modules/maps/maquette/choisir_v3.html` (read and accepted by the ergonomist on 26 Nov); it **replaces** the contract of the second version (tick to compare, then « Choose », eight at most; commit 702263354). Every candidate is identified when the mode opens: its **number** (the identity, never the hue alone) on a disc on the trace and in the list, its hue from the eight tokens in order (the ninth takes the hue of the first); the names are written only where they have room. **One touch chooses**, on the trace, the disc or the row; the chosen procedure takes the route colour and its row says « choisie pour le vol »; touching another one of the same family replaces it; **removing a choice goes only through « Aucune »** (a touch on the chosen one does not remove it). No box, no « Choose » button, no cap of eight.

The runway: the first row of « Pistes » is **« Toutes »** (the word the Map already has, « n autres · Toutes »); a chosen runway leaves drawn only the procedures that serve it, and the numbers stay those of the opening. **Changing the runway keeps the choices that serve the new one and removes the others**, one floating line per removal: « {procédure} ne dessert pas la piste {n} : choix retiré. » (« Aucune » serves everything and stays). **The inverse way**: choosing a procedure that serves only ONE runway chooses that runway, and its row says « Piste 27 · celle de BRAVO 3A »; a procedure that serves several leaves the runway to be chosen. When a runway came from a procedure and that procedure is later replaced by one that serves two, the runway **stays** and its row only loses « celle de … » (the ergonomist, 26 Nov: the screen does not change by itself what the gesture did not touch).

**Code (27 Nov 2026, same fiche).** `choose.js` (1 097 lines, 1 101 before: nothing grows) and a new neighbour, `choose_rules.js` (pure: `numbering`, `dropsFor`, `withoutChoice`, `forReturn`). What the model of the frame (`frame/lib/pane_model.js`, V3 Frame's, untouched) already did stays: the compatible lists and their fold, a procedure that serves one runway sets it when none is chosen, a family laid before its runway (`pend`), the correction lines. What the Map adds on top of it: (a) the numbers come from the opening (`S.choose.slot` filled once, in `chooseLoad`); (b) every compatible candidate of every family is drawn (the old rule drew the family touched, or the first one); (c) a touch chooses (`tick`, `MAX_TICKS`, the « Choisir » button, the counter and four texts go); (d) the removal at a runway change is written as `sel[family] = undefined` in the state of the pane, and `forReturn` turns it into « Aucune » in the return address (`paneReturn` is not touched); (e) « Toutes » is the first row of the runways and is the old « Aucune » of the runways (`rwy=none` in the return when it was touched). Decided without the mock-up saying it: the runway row also says « choisie pour le vol » when chosen (the mock-up does); a family laid before its runway (several runway variants) is not removed by a runway change (the model resolves it). Cases: D317 (rewritten: numbers, one touch, replace, « Aucune »), D335 (the runway: « Toutes », the filter, the removal), D336 (the inverse way), D318 and D319 (captures: plus, piste, choisie, aucune), D60, D91, D327, D328 and D333 adapted. Not played by the author (no browser pass on the discrete graphics card, relay of 27 Nov): played by Essais.

- **28 Nov 2026 — SOG-0715, offline the map moves and zooms (reverses SOG-0512)** (the ergonomist, from the user's report on the phone: « elle reste fixe »). Fact: the Map's plain background (`S.plain`, drawn by the Map itself on its canvas) has neither pan nor zoom (SOG-0512 had accepted it as « le fond uni est attendu hors ligne »); offline `map_base.startTiles` returned null (`navigator.onLine === false && needsNetwork(style)`) because the style of the base is a URL with tiles, glyphs and a sprite, while the library `lib/maplibre-gl.js` is in the repository, in the Map's `meta.files` and so in the service worker (no new cache, nothing for V3 Frame or Sécurisation). Done: offline `startTiles` (screen.js) gives MapLibre `blankStyle()` — an object with no source, glyphs or sprite and one background layer of the sea colour (`needsNetwork` false) —, `S.blank` is true, the gestures and the overlay (route, points, aerodromes, layers) are those of the online map; `draw.js` paints the outlines of the land and the borders (`drawPlain`) on the overlay when `S.blank`; the note of the sheet (`TX.plain`) shows for `S.plain || S.blank`; `styleNow()` picks the style for the night switch; the `online` event puts the real style back (`setStyle(styleFor())`, `onStyleLoad` re-adds the layers). `S.plain` is only for a missing library or no WebGL. Case D341 (network cut by `navigator.onLine`: the map exists on a style without source, a drag and the wheel move it, the note is there), red before. Not touched: the relief and the contour lines come from network sources and are absent offline (no tile, no error: MapLibre keeps the style).
- **28 Nov 2026 — the Map, Atmosphere and the alternates read the theme of the frame** (SOG-0720: V3 Frame's `frame/lib/theme.js`, `themeOf().dark`, `onTheme`, `SogFrame.theme`). `pageDark()` (altn_sign.js) is `themeOf().dark`; `render.js tokens().dark` (a classic script) reads `window.SogFrame.theme.themeOf().dark` when the frame gives it, and keeps its lightness rule (`--sog-chart-bg` under 0.45) only as the fallback of a frame that does not; `screen.js watchTheme` and the repaint of Atmosphere use `onTheme` (one observer for the page, the arrow that stops it) instead of their own `MutationObserver` and `matchMedia`. D340 compares, for a night tone then a day tone set on `<html>`, `pageDark()` and `themeOf` (the bench page has no frame); D342, on a real page of the Map, compares for standard, aqua and metro in day and in night the old rule (the lightness of `--sog-chart-bg` under 0.45), `themeOf().dark`, `pageDark()` and the tokens of the Map: V3 Frame's probe measured the background of the page, D342 the one of the Map. `theme.js` is in the `meta.files` of the Map, Atmosphere and Fuel (I26).
- **28 Nov 2026 — `pageDark()` in `frame/lib/altn_sign.js`** (Features' request, SOG-0690 (b) point 1: Fuel does not know whether the page is dark, and the rule of the Map — the lightness of `--sog-chart-bg` under 0.45, `render.js` `tokens()` — was already copied in six modules). `pageDark()` is that rule, written once in the new file and read by the Map's alternates (`altn.js`, instead of `S.theme.dark`) and by Fuel (`AS.pageDark()`); D340 compares it to `MapsRender.tokens().dark` on five backgrounds (dark, light, `rgb()`, two greys on each side of the 0.45 line). The six other copies stay as they are (not touched here).
- **28 Nov 2026 — SOG-0702, the pastille of a proposed alternate in one table** (the ergonomist and the relay). `altn.js` drew the pastille twice, in private (`drawSign`, canvas; `altnLegendRows`, SVG) and `ALTN_TINT` knew only ✓ green and ! orange. The new file `frame/lib/altn_sign.js` (the Map's, like `route_text.js` is Fuel's in `frame/lib`; Fuel imports it) holds ONE table `ALTN_SIGNS`: for each of the four signs (ok ✓, warn !, grey ?, err ✕) the traced glyph (an SVG path centred on the pastille: the canvas strokes it as a `Path2D`, the SVG writes it as it is), its dots and its colours, day and night (Q-0075: green VFR or MVFR, orange IFR, red LIFR, grey no TAF); the ring is the same for all (r 9, 3 px). `drawAltnSign(ctx, x, y, sign, { dark, bg })` is the canvas, `altnSignSvg(sign, dark, { width, height, cls })` the SVG (the legend asks 30 × 14 and its class), `altnSignColor` the colour of the callsign. `ALTN_TINT` and `drawSign` are gone; ✓ and ! look as before (the legend swatch is the same pastille scaled). The white list of the document stays ok, warn, grey (a ✕ aerodrome never enters `altn_candidates.json`); ✕ is for the list of Fuel. Case D340 (the four signs, day and night, SVG and canvas pixel). `meta.files` of the Map lists the new file (I26).
- **28 Nov 2026 — SOG-0706, SOG-0707, SOG-0708** (the ergonomist's answers of 28 Nov). SOG-0706: `.mp-ch-old` (the word « périmé » of a row of the choose mode, SOG-0602) takes the size of the text of the pastilles (`.mp-ch-tag`: 11 px, semi-bold), not the size of the row (bigger at 390). SOG-0707: the sign « Non gardé » of the frame (SOG-0607) is also on the Map, in the head of the sheet beside the mission chip (`.mp-unsaved`, `data-mp-unsaved`): the alert icon and the word (`TX.unsaved`: the words of the frame's `unsavedPill`, taken over, no new sentence; kept off the screen below 760 px, as the frame's pill is, the title and the icon say it); `paintUnsaved` (state.js) shows it while `keep.held` is not empty and hides it when the last held work is released (`holdMemory`, `releaseMemory`), and at the mounting (`viewAdopt`) for a work held across an unmount. SOG-0708: `followCenter` (flight_time.js) takes `sheetOverlap()` (draw.js, now exported) off the height of the frame to judge whether the aircraft and its ghost fit together, and centres the map on the centre of the visible part (the frame's centre raised by half the sheet), for the middle of the two as for the aircraft alone. Cases D331, D320 (with D330 and D321's shared parts) and D332, red before.
- **28 Nov 2026 — SOG-0702 (3), one aerodrome, one judge** (the ergonomist: the Map reads the verdict of the list). Fact: `altnSanitize` reduced the document to `state` (ok, warn) and turned every unknown weather into warn: the list of Fuel said « ? » and the Map « ! » for the same aerodrome. Done: Fuel writes `sign` (the sign of its line: ok, warn, grey) in each aerodrome of `cache/fuel/altn_candidates.json` (Features, `state` kept); `altnSanitize` keeps `sign` in a white list (`SIGNS`), else derives it from `state` as before (an old document); the ring, its sign (✓ ! and the new traced ?, never a font), the colour (a grey of its own, neither the red of the proposed route nor the grey of the flight's alternate), the card and the legend follow `sign`; « Non jugé » and « Dégagement proposé : non jugé » (`altnGrey`, `altnLgGrey`, French only, SOG-0680). Case D339, red before.
- **28 Nov 2026 — one address for `theme.js`** (A409). `frame-theme` was emitted twice because `theme.js` was loaded under two addresses (`?v=0` by the frame, none by the Map, Atmosphere and `altn_sign.js`), hence two modules, two `MutationObserver`s. `altn_sign.js`, `screen.js` and `atmosphere/module.js` now import `theme.js?v=0`, the frame's address (the launcher stamps `?v=0` in the same way for both). V3 Frame also shares the state between copies (86f6f739a). `fold.js` has two addresses (frame `?v=0`, modules plain) but no module state: harmless; `altn_sign.js` has one.
- **28 Nov 2026 — SOG-0723 (c), the order of the texts of the route and the symbols that stay** (the ergonomist, 28 Nov; it completes the reservation of the diamonds below). Order, first served to last: (1) departure and arrival (`routeLabels` asks them first and with `force: 'reserve'`, so the others go round them), (2) names of the route points (`routeLabels`: four candidate places, north-east as before, then south-east, north-west, south-west — the two on the west side are right-aligned on the edge of their box, whatever the width of the text — so a name that the reserved diamond covers is written beside it), (3) « TOC » and « TOD » (`planLabels`, round their diamond, along the trace), (4) the distance marks (`markLabels`, split from `routeLabels` and asked by `render.js` AFTER `planLabels`: without place they are not written, the point stays). Symbols: the box of the diamond (not that of its text; its own half-diagonal + 0.5 px, so the corners of « TOC » / « TOD » at 8 px stay free) is reserved before the names (`render.js`); `drawPlanOnMap` (draw.js) draws, over the diamond, the circle of every route point it covers — round the diamond (radius k + 3) when the point is exactly under it (< 2 px), otherwise the circle of the point itself (4.5 px), its stroke only over the edge of the diamond (NO halo of the background on the diamond: with one it wiped half of it, the symbols must stay readable — D344 measures that at least 60 % of the pixels of the diamond keep its colour; red before at 390: 54 %). The ring round a diamond with the point exactly under it keeps its halo (it is on the map, not on the diamond). « No place, not written » only between texts of the same rank, no leader line. Cases D344 (the TOC a few NM from LUGEN, the TOC exactly on LUGEN, the TOD exactly on NEPIX; 390 and 1280): the name is written, no text under the diamond, the « TOC » / « TOD » is not on its diamond nor on the name, the ring is drawn after the diamond.
- **28 Nov 2026 — SOG-0723, the diamonds of the TOC and the TOD in the placer** (a minor defect). `drawPlanOnMap` (draw.js) paints the diamonds after all the labels; `render.js` (layer `routeLabels`) now `add`s their boxes (half-side 7 px, 4.5 for an intermediate transition, + 2) to the placer BEFORE `PR.routeLabels` and `PR.planLabels`: a name that would fall under a diamond slides or yields. Case D343 (the TOC falls on LUGEN: a spy on the canvas gives the boxes of the diamonds and of the texts of one drawing; none of the other names is under a diamond). Red before: not established here (the lock was Essais's); Essais's red-before decides.
- **30 Nov 2026 — SOG-0725, the departure and the arrival stay in the view** (a minor defect, Essais on D344 at 390 px: « LFRS » written partly outside the map, cut by its left edge; the relay's criterion: a text of rank (1) stays in the view, else it takes another place round its point). `routeLabels` (render_route.js) asked four places for the label of a point — north-east, south-east, then north-west and south-west (text ending at the point) — and, the right-hand ones being taken (the TOC diamond, a symbol, a screen label), the departure fell to the left of a point near the edge and went beyond it: the placer knew nothing of the size of the view. The size is now given to the route labels (`env.view = { W, H }`, `drawFrame` in render.js), and for the two ends ONLY (`end`) the places that go beyond the view are not asked; when none fits, all stay as before. The ends are always written (`force: 'reserve'`): the label takes the first place that fits even over another text — a readable name over another text rather than a name cut by the edge. A middle point keeps its four places in the same order (the criterion is the one of rank (1); the names of the other points stay served after, and give way). Case D345 (static, under Node: the departure 30 px from the left edge with its two right-hand places taken is whole in the view, cut without `env.view`; a middle point unchanged; no place fits: none dropped).
- **30 Nov 2026 — SOG-0715, the age of the run of the weather, in words beyond 12 hours** (the ergonomist, train 24; the Map offline reads the forecast kept on the device by the frame, `ctx.weather.grid` cache only). The name of the cross-section said the model and the hour of the run (« Route weather · AROME 12 h »), never the age: a forecast read on the device a day ago looked like today's. SOG-0527 (3) already asked every weather value to say its source and its age (Fuel: `ageHtml`, « il y a 35 min », alert beyond 12 h). Now `modules/maps/wx_run.js` (pure, new file) writes the name: up to 12 hours the model and the hour of the run as before; BEYOND 12 hours « {model}, run du {day} à {hour} UTC (il y a {age}) » (`TX.wxRunOld`, four languages); the age is written by `fmtDur` of `frame/lib/time.js` (the formatter of the age of the weather of Fuel, `wholeHour`), never a second one. The state of the forecast keeps the run (seconds), `wxName` writes the name when it is shown: the age follows the clock, it is not frozen when the forecast was read. Case D346 (static, under Node, read as UTF-8: the words carry accents).
- **30 Nov 2026 — SOG-0715 (follow-up, train 24 red), the model and the run are READ on the screen** (Essais on the capture: « Route weather · ARPEGE, run du 29/11 à 07 h UTC (il y a 28 h) » was only the title of the button, an tooltip that a finger never sees; the ergonomist wanted the pilot to read it). `weatherBuild` writes a line `[data-wxrun]` above the cut, from `wxRunText` (the same text as `wxName`, one source): « ARPEGE 7 h » (f-muted) below 12 hours, « ARPEGE, run du 29/11 à 07 h UTC (il y a 28 h) » in alert (f-warn, as the age of the weather of Fuel) beyond, the model alone when the run is not known (D122: a seeded forecast with `run: null` said « ARPEGE 0 h », a false hour; it now carries a dated run and a case checks the unknown run). The cut is drawn 18 px lower (`WX_CAP`) so the block keeps its height and the distance axis stays in view. Case D347 reads the VISIBLE text (inside the window, whole, above the cut, no horizontal overflow) at the width of the run, with captures (taken BEFORE the assertions). **Found by D347 on the first run (train 24, Essais): `data-axis` was « 0 » — the line carried the 2 px margin of `.mp-dbody p{margin:2px 0}` (0,2,1), stronger than the line's own `margin:0` (0,2,0): 4 px more than the 18 px taken off the cut, so the foot of the axis was cut. The rule is now `.mp-dbody .mp-wxrun` (0,3,0).**
- **1 Dec 2026 — SOG-0756, the follow-up of a started flight never disappears in silence** (the user: « perte des next step en vol — le vol est toujours noté démarré, mais la popup sur la carte n'est plus réaffichable »; the ergonomist's words). Diagnosis (30 Nov): 58 round trips Map ↔ Fuel ↔ Data on an invented started flight, static server, no launcher, no simulator: the follow-up came back every time and opened and closed, no listener or timer stayed behind (D349 keeps it); what the code did was HIDE the whole follow-up, button included, as soon as `followState()` was null (a mission map shown, the flight arrived, fewer than two points, neither a real nor a planned position) with no word anywhere. `followWhy()` (follow.js) now gives the reason when the flight has started and the follow-up has nothing to say, and `followRender` writes it IN THE PLACE of the closed line (`data-why`: `mission`, `arrived`, `short`, `position`; « Suivi du vol indisponible : {raison}. »; 14 px, 48 px high like the line, no gesture). Added by the ergonomist: `followCheck()` reads the document of the flight again (opening, then every 15 s) and, when the flight in progress of the frame is started but the Map shows ANOTHER route (`sameRoute` false: a flight that is out of date, another route), the line says « Vol en cours : {dep} → {arr}. La Carte affiche une autre route. » (`data-why="other"`, no button in this lot). Cases D348 (the six lines, 390 and 1280, captures taken before the assertions) and D349 (eight round trips, the follow-up comes back and opens each time). Left to say, not corrected: after a reload the trace of the taxi becomes coarse again (the device trail keeps one point per NM or per minute).
- **28 Nov 2026 — SOG-0722, reading (c): the words of the ceiling at the top edge, the line alone in the cut** (the ergonomist read D338 at 390: a label inside the cut is always under another one, shortened or not). The placer request of the label (`rank: 'ceiling'`, its nine places, its three forms) is REMOVED, and `PROFILE_RANK` loses its `'ceiling'`. Now: (1) `vertical_profile.draw` reserves a band of 12 px × scale above the frame (`padT`) when the ceiling is known (`ceilText && ceilFt > 0`); the words — « Plafond : FL110 » preceded by a short sample of the line, or « Plafond : FL410 ↑ » without sample when the ceiling is above the scale — are written there, outside the frame, right-aligned, grey (`#56626b`); (2) in the cut the ceiling is a line alone (`CEIL_COLOR` `#9aa5b1`, 1.6 px × scale, stronger than the grid `#e3e8ec`), drawn right after the grid, so BEHIND the spaces, the TOC / TOD labels and the line of the flight, only when it is in the scale; (3) the background of « TOC … NM » and « TOD … NM » is opaque (`#fff`, as the paper of the level labels), so no horizontal line crosses them; the vertical axis is not touched. `geo.ceil` is `{ ft, drawn }`; `data-ceil` is `<ft>,line` (in the scale) or `<ft>,edge`. D338 (390 and 1280, a made-up flight at FL100: ceiling FL110 in the scale, FL410 above, then a level pulled up) measures the boxes of the texts and the pixels: no « Plafond » inside the frame, the sample before the words, no grey line through TOC or TOD, the line of the flight continuous on its level away from its own labels, no line when the ceiling is above the scale.
- **28 Nov 2026 — SOG-0694, the rest: the ceiling of the aircraft on the profile** (the ergonomist's rule of 27 Nov, CORRECTED on 28 Nov: the ceiling of the sheet in the maximum crushed a low flight). The Map does not know the sheet: Fuel writes `profile.ceilingFt` in the flight (`profileOf`, `CEIL.ceilHundred` = the lower of the sheet's `cruise.ceilingFt` and the performance model's ceiling, rounded to 100 ft; absent without a quote or without a ceiling), `data.js` reads it into `S.route.ceilFt`, `profile_view.js` passes `ceilFt` and its words (`ceilText`, `TX.profCeil`, French only, SOG-0680) to `vertical_profile.draw`. The scale follows the FLIGHT: `highest` = the highest of the cruise level and the written levels + one step of the grid (1 000 / 2 000 / 5 000 ft by height); the ceiling is NOT in it. The ceiling is drawn as a line at its true height when it is in the scale (`geo.ceil.drawn`), else not drawn and the top edge says « Plafond : FL{n} ↑ » in grey (`data-ceil="<ft>,edge"` / `"<ft>,line"` on the profile for the cases); a level pulled up (`S.edit.reach`) widens the scale and the line appears as soon as it is in. `flight_time.sigOf` carries the ceiling so a new aircraft redraws the profile. Cases D338 (flight at FL100: ceiling FL410 at the edge, FL110 drawn, pulled up drawn) and F348 (Fuel writes it), red before.
- **27 Nov 2026 — SOG-0694, the scale of the vertical profile** (the user SIG-3f57372340: FL550 not seen, a level dragged up gains only 2 000 ft; the ergonomist's rule: the scale goes to the highest of the cruise level, the written levels and the ceiling of the sheet, plus a margin, and widens when a point is dragged up). Fact: `vertical_profile.draw` computed `top` as the highest mark (or the plan's top) + 1 500 ft rounded up to 1 000: a level at FL350 left a scale of FL370, which is also the limit of the drag (`edit.js`, `ldrag`: `Math.min(S.geo.top, …)`). Done: (a) `top` also counts `levelFt` (the cruise level, passed by `profile_view.js`) and every written level of `data.marks` (not only the window's), outside a window (a zoomed window keeps its own rule: what is visible); (b) `reach` (S.edit.reach): the altitude a dragged level reaches; `edit.js` raises it by 3 000 ft each time the finger is within 500 ft of the top (up to 60 000 ft) and redraws the profile; the drag over, `reach` is 0. **Decided without the fiche saying it**: the margin stays 1 500 ft; the growth is by steps of 3 000 ft. **Not done**: the ceiling of the aircraft sheet (the third value of the rule): the flight document does not carry it (Fuel reads it from the sheet, `modules/fuel/ceiling.js`); a route above it is Fuel's to say. Case D337 (red before: `reach` ignored); not played by the author: Essais.
**The route of a mission map reads the order of the mission reader (SOG-0684, 27 Nov 2026).** `MapsMission.routeTokens` took `vertical_profile.route` if any, else ORIGIN, the turning points (or the TARGET), DESTINATION (SOG-0621: « un trait faux est pire que pas de trait »), ignoring `route_order`. One rule for the suite (frame/lib/mission.js `routeOf`, the V2's): the Map takes `readMission(root).route` (`routeRead`, `pilot.js`; the view `pilotView(...).route` when drawers exist), and `routeTokens` writes ORIGIN, the order, DESTINATION. **Consequence (the ergonomist, 28 Nov, SOG-0704: SOG-0621 stands)**: on a DEDUCED order the places whose position the reader only deduces (`readMission(...).route.deduced`, read by `routeRead`) are NOT on the line (they stay on the map, off the line: a wrong line is worse than none); a written order or a profile order goes through everything, the target included; an alternate never is on the line (the reader does not put it there); no dashes; a mission whose profile text names a place the mission does not hold (an aerodrome code) no longer takes that text (the reader refuses a partial profile and deduces). Cases: D324 (X-621A to D adapted, X-684E, F, G new). Not played by the author: Essais.
- **30 Nov 2026 — SOG-0753, the Map draws the live fixes of the simulator itself (way B)** (the user: « au sol, il faut des relevés plus fréquents sur la vue carte » and « à l'arrêt, pas la peine de refresh toutes les secondes »; the ergonomist's rule: nothing redrawn at rest, a move of 2 m or 3° to redraw). The frame gives the fast cadence (A417, `ctx.live.want`); the Map subscribes to the fixes (`ctx.live.watch`), not to the flight document, so the flight is still written at 10 s / 30 m / 50 ft and the Map draws between two writings with a small SVG over the map (`live_view.js`), the aeroplane is the written marker's own (`planePts` and `planeInk`, exported by `flight_time.js`: first drawn smaller by hand, the ergonomist saw 60 % of the size, D351 now measures the box to 1 px), the rule in a pure module (`live_move.js`, D350), `draw.js` repaints it at each move of the map. Cases D350 (the rule) and D351 (a fabricated launcher and simulator: marker, turn, no full draw between fixes, no attribute written at rest, request lifted on leaving). Limit stated, not hidden: after a reload « la trace du roulage redevient grossière » — the live points are kept in the page only; the trail of the frame (`frame/lib/trail.js`, V3 Frame's file) is 10 s / 30 m, so a taxi trail is coarse until the next fixes; making it finer is a change of that file (a finer step while taxiing), not of the Map, and is left to V3 Frame.
- **30 Nov 2026 — SOG-0753, the live marker was drawn black at the corner of the map before any fix** (the relay, from the captures of Essais D348, D4: a black aeroplane at the top left while no live fix is shown) — `live_view.js` hid its `<svg>` with `svg.hidden = true`, but `hidden` is an IDL property of HTMLElement only: on an SVG element the assignment is a plain field, the `<svg>` stayed displayed, and its `<g>` without a transform drew at (0,0) with the default black fill (the fill is set at the first paint). The rule is the ATTRIBUTE that the style sheet reads (`svg.mp-live[hidden]`), written through one `show(on)` that writes only when the state changes. Counter-proof: D348 measures, for each of the five reasons, that no live marker is rendered while no fix is shown (`display` none or an empty box of the plane); with the old `svg.hidden = …` the case is RED at 390 and 1280 (`liveShown: true` on « position inconnue »), with `show()` it is green. D351 reads the attribute too (`hasAttribute('hidden')`).
- **1 Dec 2026 — SOG-0760, the points of the SID and of the STAR of the flight are named like those of the route, and the SID has its chart** (the user: « le nom des points n'est pas écrit… On a aussi besoin du lien direct vers le pdf (de la carte) depuis la carte, pour vérifier »; the ergonomist's choice (1), through the relay) — (a) diagnosis: `layout` of `procs.js` asked the name of a procedure point only from the zoom `procCons` (6.25), the overview of a flight being at 5.2; the points of the route have no such threshold. Rule now: the points of the SID and of the STAR of the flight are named at every zoom, when a place is free, AFTER the names of the procedures (what is drawn is named first) and after the points of the route; when the room is missing the order is the junction with the route (unless the route already names it), then the other end, then the intermediate points in the order of the track, never a middle name alone; a point within 34 px of an end of the flight (the aerodrome) is not named, the aerodrome has its name (no cluster on the departure); `procCons` keeps the constraints of level and speed; the approach, the missed approach, the procedures to compare and the candidates of the « choose » mode are unchanged. A SID read in part (`partial`, D243) leaves nothing drawn — no leg, no point, no name — the path stays the route's: its name waits for the answer of the user (Q-0164). (b) the departure line of the card of the aerodrome has a « Carte » link: `ctx.aerodb.chartUrl(record)` as Fuel (SOG-0045), asked once per record, https only, no address composed in the page, none when it is only the page of the record (« Source » already); the word is Fuel's `procChartOne`, the tip is new ×4. Cases D352 (b) and D353 (a), red before; manuals ×4.
- **1 Dec 2026 — SOG-0760 (d), the vertical profile names the points of the SID and of the STAR, and the SID on its segment** (the user: « le profil vertical n'affiche pas non plus les points intermédiaires »; the ergonomist's rule (d)) — `flownProfilePoints` (data.js) marks the points of the SID and of the STAR with `proc`, `role` (junction with the route, other end, middle) and `cons` (a drawn constraint); `noMark` stays for the approach, a runway threshold, a point without a name and a point the route already names (same identifier). `vertical_profile.js` places the names of the route first (unchanged, the arrival still pushes away the names that disturb it), then those of the procedures on the free room of the two rows, never over a name already placed; when the room lacks the order is a point with a drawn constraint, the junction, the other end, the intermediate points. The name of the procedure (`data.procBands`, from `profile.js`: from the first to the last point of the procedure) is written by the SAME label as an airway name (rank `awy`, one white box, narrow segment: it keeps its width, centred on the segment, put on the first free place with a leader to the band; here the band is the planned path, the place above or below it comes first); no free place: put anyway (normal mode) or counted in « +n » (strict, phone). The hover on a name under the section (`markAt`) and the clearance sentence (`clearance`) ignore these points: they are not the points of the route of Fuel. One code: the profile of Fuel is drawn by the same library. Distances, legs of the route, the approach: unchanged. Cases D355 (red before), D42 put to the new rule.
- **1 Dec 2026 — SOG-0760, the verdict of the ergonomist on the names (a1 of 23 Nov, valid for the forced name too)** — a name of a procedure or of its points never covers the name or the ring of an aerodrome of the flight (departure, arrival, alternate), a route point, TOC or TOD. Rank: a new `procTag` in the closed list of the pass (render.js `RANK`), AFTER the route (its points, TOC / TOD, the marks) and before the airways: the names of the SID and of the STAR, their points at any zoom and the points drawn near are placed on what the route and the aerodromes leave; the names of the SID and of the STAR have a visible gap (4 screen px, `NAME_GAP_PX`) and slide along their trace over eleven places per leg; with none free the name goes to the end of its trace on the junction side (the last point of a SID, the first of a STAR), painted whatever happens. The aerodromes of the flight are now RESERVED when their name is forced (`aero_symbols.js`: `force: 'reserve'`, was `'paint'`): a name painted without room used not to keep its place and a later label could sit on it (« XF01 » on « LFML », seen before this lot on the capture of the arrival; « XX2B » on the ring of the alternate). The point within 34 px of an end of the flight stays unnamed (`ON_AD_PX`, kept by the ergonomist). Seen before this lot and left out: the trace of the SID crossing the name « LFRS » (the labels of an aerodrome do not avoid the traces), the radio-aid boxes over « LFBO », « FL270 » and « FL200 » crossed by the plan near TOC (profile). The chart link says what it opens: « Carte SID » (departure), « Carte STAR », « Carte APP » (arrival), never « Carte » alone beside « Choisir sur la carte ». Profile: the white label boxes of the bands (spaces, airways, the name of the SID or of the STAR) are painted AFTER the stroke of the plan (the stroke never crosses the letters; the airways and the spaces did the same: same fix), and the name of a procedure looks first for a place that the stroke does not cross. Cases D356 (new), D353, D354 (overlaps measured, red before), D85 (the rank).
- **1 Dec 2026 — SOG-0760, two names of the flight never cover each other** (the ergonomist, on the dense capture at 390: « AM(MEDAP ») — the name of a procedure is placed BEFORE its own points (`reserve` of `procs.js`); a name forced for lack of room is not reserved by the placer, so a point whose name would touch a name already placed (`touches`) is silent. A colon never begins a line: the line of the card of the aerodrome writes its word and its « : » together, with a narrow no-break space before the colon in French and nothing elsewhere (D352). D354 measures the name of the SID against its own points (red before at 390).

- **1 Dec 2026 — SOG-0756, the flight of the frame is the truth, the Map holds a copy** (the answer of the user to Q-0155, « Rien du tout »; the ergonomist's rule through the relay) — facts before the code: `sameRoute` (`sigOf`) counts the START (`started.at`) but NOT `progress.phase`; the take over cannot overwrite an input in progress except in the edit of the route (`S.edit.on`): there it does nothing. `followCheck` (the frame's document, read every 15 s): when the flight read is started, `sameCourse` with the copy, and the copy is not started, has another `started.at` or is « arrived » while the flight read is not, `applyFlight(true)` re-reads and applies it; then « another route » is computed with `sameCourse` (the course, not the start). New closed value of `followWhy`: `noquote` (no quote of Fuel written in the flight: « ni position, ni devis de Carburant »), « position inconnue » for a written quote that gives nothing. Cases: D357 (the copy not started, the copy « arrived », another course still said, nothing taken in the edit; red before), D348 (the two reasons).
- **1 Jan 2027 — SOG-0756 follow-up: « une autre route » judged again whenever the Map lays a flight** (K1881 red under load, Essais). Fact: back from Fuel, the Map mounted on a copy without the profile Fuel had just written; `followCheck` judged it another course (`sameCourse` counts the profile), the Map read the flight again 1.5 s later, and the sentence stayed, the line without its button, until the next 15 s round. Done: `follow.js` `followStart` sets `S.onFlight`, called at the end of `data.js` `applyFlight`; only while the sentence is shown, it calls `followCheck` again. Case K3709, red before.
- **3 Dec 2026 — the dates of the line « Source : … » of an airspace's sheet in the writing of the suite** (SOG-0789, time 1; the ergonomist). The date of the text (« texte du cycle 27/11/2026 ») and the cycle of the base in parentheses (« (26/11/2026) ») are written by ONE function, `lv.js dayText`, through `frame/lib/time.js fmtDateZ` without the hour (« 26.11.2026 » in German, as the suite writes it); never « 2026-11-26 »; another form stays as it is, bounded. Time 2 (the short name of the publisher, « Source non nommée » when missing) waits for AeroDB's field. Case D279 (red before).
- **3 Dec 2026 — ONE screen writer of a vertical limit, `frame/lib/vlimit.js`** (SOG-0785; the ergonomist's « oui »; V3 Frame agreed to the file and reviews its diff). A limit is written one way: « FL100 », « 2000 ft ASFC », « 2000 ft AMSL » (the reference is always written: a bare number of the SIA is an altitude), « 600 m AMSL » (the published unit is kept), « SFC », « UNL »; no thousands separator; a floor and its ceiling with an arrow, « SFC → 2000 ft ASFC », never the bar « | ». The screen is corrected, never the base: the value read stays AeroDB's, and its reading in feet stays `lib/aero_symbols.js limitRead`. `limitText`, `pair` and `boundText` (a bound read by the route engine, for Fuel's reasons when SOG-0779 lands); a classic script that sets `window.SogVlimit`, loaded first by `screen.js` (`LIBS`) and by the test pages, because `render_airspace.js` is a classic script. `render_airspace.js siaLimit` and `sia` delegate to it (so the tips and the labels of the profile too), and `lv.js` writes the sheet of an airspace and the banner of the profile (the list of the airspaces of a point) by `MapsRender.siaPair`. Before: the banner wrote « 2000|FL145 », « 800 ASFC|1800 ASFC », the sheet « 2000 → FL145 » (the reference and the unit left out). Not in this lot: the levels of an airway (`awLimit`), the axis of the vertical profile, `apps/planner`, `apps/cpco`, `shared/flight_vertical_profile.js`. A text is read to its END (V3 Frame): « 1000 FT ABOVE GND », « 3000 FT STD », « 1 000 FT AMSL » are rendered as they are, cut at 40 signs, never with a supposed reference; a bound `kind: ft` of the route engine is « 11000 ft » without reference (AeroDB: no reader keeps one; the ergonomist: never a supposed reference). Case F383 (red before).

- **3 Dec 2026 — SOG-0785, the axis of the airspaces graph and the title of a column by the one writer** (the ergonomist, through the relay: « pas de séparateur dans une altitude ») — the axis wrote `level(v)` (`formatLevel` of `frame/lib/route_text.js`, « 4 000 ft » with U+202F) and the title of a column « lower|upper ». Now `axisText` in `lv.js` asks `SogVlimit.boundText` (« FL060 » from the transition altitude, as before; « 4000 ft » under it) and the title says `siaPair` (the arrow). `formatLevel` is NOT changed: Fuel, Atmosphere and the report use it. Case D26 (red before: « 2 000 ft », the bar); capture `D26_standard_390_fr_axis.png`.

- **3 Dec 2026 — SOG-0785, the axis of the route profile writes « FL100 »** (the ergonomist, through the relay: « Un niveau de vol s'écrit « FL100 » partout ») — `lib/vertical_profile.js` wrote `FL ${a / 100}` (« FL 100 ») while the list, the label of the chosen space and the graph write « FL100 »; it now asks `SogVlimit.boundText` (« FL100 » from 10,000 ft on a thousand, « 8000 ft » under, as before). The header of the file still says « a copy of shared/carto, never edited here »: the copy has long been the V3's own (about 850 lines differ); the V2 original is not changed. `lib/profile_embed.js` loads `frame/lib/vlimit.js` first, so the profile drawn in Missions has its writer. Case F386 (the axis and the label of the chosen space on the same space, red before: « FL 100 »); D134 and the readers of `profile_embed` (D268, D277, D280, D298, D299, N137, N142, N143) replayed.

- **3 Dec 2026 — SOG-0790, the tooltip of the profile does not say the chosen space again** (the ergonomist, through the relay, on the captures of ba85aa696) — facts: the name of the chosen space was written twice, by the label over the profile (`.mp-spsel`, `selFill`, with « Fiche ») and by the hover tooltip (`onProf` → `followTip`, at 12 px from the pointer, kept in the box only: it went down over the marks of the distance axis), whose lines were cut (`nowrap`, ellipsis: « SFC|2000 A… »). Now `profTip` (used by the hover and by the tap that chooses): a space chosen, the tooltip names only the OTHER spaces of the point, none → no tooltip; `followTip(…, room)` keeps it in the plot: right of the vertical axis (`geo.padL`: its marks « 2000 ft » were covered) and above the ground line (`geo.H − geo.padB`). Nothing chosen: the same place as before (the ergonomist's precision). The lines of the profile's tooltip wrap (`.mp-prof .mp-tip.mp-hover>div`), the map's tooltip is unchanged. Its limits are those of `sia` (the one writer, the arrow). Case F387 (a: the chosen space alone, no tooltip — red before; b: the other space only, above the ground; c: nothing chosen, two spaces, wrapped); captures `F387_standard_390_fr_{a,b,c}.png`. A test fact: the profile keeps a space only when a vertex of one of its rings is in the box of the route (`crossings`).

- **3 Dec 2026 — SOG-0790, the tooltip of the profile: one rule of place, an opaque background** (the ergonomist on f9941c7ac) — « the same place » for the state without a chosen space meant the same RULE: right of the vertical axis, above the ground line, in the three states (on capture c the tooltip still started at the left edge, over « 4000 ft » and « 2000 ft »). Above the ground line means above its row of distance marks too (`TICKS_PX`, 18 px: 9 px figures set 7 px over the ground), which the tooltip covered on capture c. The profile's tooltip has an opaque background, the design's `--sog-surface` (at 65 % the line of the profile and the grid crossed its text); the map's hover tooltip is unchanged. Case F387 (c: left ≥ the axis, bottom ≤ the ground, background = the surface; b: the background; red before).

- **3 Dec 2026 — SOG-0790, the lines of the profile's tooltip in normal weight** (the ergonomist on a31942aa8) — fact asked: the bold of the first line came from `hoverHtml` (`tips.js`), the form of the map's tooltip, where line 1 is the object under the pointer and line 2 its detail; on the profile line 1 is only the first space of `crossed` (sorted by `i0`, the order of entry along the route): with a space chosen and left out, another line became bold. It said nothing: `.mp-prof .mp-tip.mp-hover b{font-weight:inherit}`; the map's tooltip keeps its bold. Case F387 (b, c: every line < 600; red before: 700).

- **3 Dec 2026 — SOG-0790, the band of the chosen space leaves the plot** (the ergonomist, through the relay) — the label `.mp-spsel` was laid over the top of the plot (absolute, left 56 px, top 2 px, `nowrap` and ellipsis): « TOC 62 NM » read « 2 NM », a long name was cut. Now it is a line of its own in `.mp-dprof`, before `.mp-prof`, between the toolbar and the plot, hidden when nothing is chosen; the name wraps (`overflow-wrap:anywhere`), « Fiche » stays on the right (44 px under a finger, the rule of style.js). The plot does not move under the finger: `selFill` calls `sheetFit` and `settle` when the band appears or goes, and `sheetFit` adds the band's height (with its margin) to the default and greatest heights of the sheet: anchored at the bottom, the sheet grows upward, the map yields (390: +54 px for a long name on two lines; 1280: +38 px, the sheet is a bottom sheet there too, the plot at the same pixel). At the greatest height (half of the view) the map keeps its half (SOG-0363): the plot yields the line (390 expanded: 220 → 166 px). The map resized by the module fired `movestart`, which closed the profile's tooltip just shown by the tap that chooses: `hideTips(mapOnly)` closes only the map's when the resize is the module's own (`isOwnResize`). Case F391 (red before: the band in the plot, the name cut; captures `F391_standard_{390,1280}_fr_{before,after}.png`, `F391_standard_390_fr_expanded.png`); F387 kept green (its b was red with the band alone: the tooltip closed by the resize). A fact, not of this lot: D4 at 1280 in this worktree's player is red already at ba85aa696 (« weather landscape column: the head is bare »).

- **3 Dec 2026 — SOG-0790 (A), a rule under the stack of the airspaces graph** (the ergonomist, through the relay) — facts before the code: the overlap seen on the capture came from the probe's `scrollIntoView`; the app's own reveal (`showIn`) puts the top of the card just under the stack. But the list and the card scroll UNDER the sticky stack, and nothing told where the graph ends: `.mp-lv-wrap[data-wide="0"] .mp-lv-stack` gets `border-bottom: 1px solid var(--sog-border)` and 4 px under the graph, always there (no shadow, nothing computed on scrolling), in the token of each design. Only in the column layout: side by side (`data-wide="1"`, Aqua on a computer) nothing passes under the graph, and a rule under the graph alone would cut nothing. Case D26 (the rule in the column layout, none side by side; red before: no border); captures `D26_{design}_390_fr_rule.png`, `D26_aqua_1280_fr_rule.png`.

- **3 Dec 2026 — SOG-0789 (time 2), the line « Source » of a space says its publisher** (the ergonomist, through the relay; AeroDB faf6ff9a8, parser 35, frame/aerodb/SPEC.md « The publisher of an airspace ») — the line wrote `src` upper-cased (« GEOJSON », a format). It now writes « Source : » and `publisher` when it is in AeroDB's closed list (SIA, NATS, ENAIRE, DFS, FAA, NAV CANADA, UK Military AIP, openAIP, X-Plane: `PUBLISHERS` in `lv.js`; a file of data/ is untrusted, another word counts as unnamed); openAIP: « openAIP (communautaire) », the word that existed, now in parentheses in the four languages (`spCommunity`); X-Plane without a qualifier; the AZBA say « SIA » (AeroDB gives it). No publisher: « Source non nommée » (`spUnnamed`, the ergonomist's words ×4, AeroDB INTEGRATION) and the date — without « Source : » before it, which would read « Source : Source non nommée ». A base built before parser 35 has no `publisher`: every space says « Source non nommée » until the next cycle. Cases D279 (the line in the four languages, red before: « openAIP, communautaire », « GEOJSON »), F388 (captures `F388_standard_390_fr_{official,openaip,unnamed}.png`); D271, D272 give their records a publisher.

- **3 Dec 2026 — a type code unknown to the base is not written** (the ergonomist, with BUGS' geojson reader 36, which lets in openAIP's spaces published without kind, type 0 → « OTHER », of class A to E) — the sheet said « OTHER AQUITAINE 3 · espace aérien ». Now `shownType(a)` (`render_airspace.js`, on `MapsRender`): the code, except « OTHER », which writes nothing; used by `typed` (the tooltips of the map and of the profile, the label of the chosen space, « Aussi ici »), by the sheet's first line, the list of the point and the title of a block of the stack (`lv.js`), and by `alsoTip` (`tips.js`). The sheet reads « <name> · espace aérien » (`spTypes.other`, an existing word), then the limits and the class. Only « OTHER » is unknown: every other code is a kind published by a source. Case F389 (an invented space OTHER of class D; red before); capture `F389_standard_390_fr_other.png`. A fact, unchanged: the types of « Autres espaces » (asOther) reach the map and the list of the point (data.js adds them to the choice) but never the profile, which chooses with the families of the layers only (`profile_view.js`, `S.profile.zones`).

- **3 Dec 2026 — the profile follows the layer « Autres espaces »; a space without type writes « classe D » in the list** (the ergonomist, lot A on 213ab57b4) — facts: `loadData` added the types outside the three families to the map's choice when the layer is on, but `buildProfile` chose with `S.profile.zones` (the families only): a space OTHER of class D (geojson reader 36) was on the map and never on the profile. Now the computation is one function, `withOtherZones(p, airspaces)` (`data.js`), called by `loadData` and by `buildProfile` on the list it reads: no second list. Layer off: `p` as it is, nothing changes (the free-route and W filter of `profileNoise` is unchanged). In the list of the point, a space whose type is not written (`shownType` empty) writes its class with the existing `spClass` (« classe D »): « · D » alone read « danger area »; lines with a type unchanged. Case F390 (layer off: not on the profile; on: on it — red before; its tooltip and its label without « OTHER »; the list « SFC|FL065 · classe D »); captures `F390_standard_390_fr_{tip,label,list}.png`. A fact left as it is: the tooltip and the label (`sia`) still end with the class alone (« AQUITAINE TEST 3 SFC|FL065 D »).

- **3 Dec 2026 — « classe D » in the tooltips and the label too, one writer** (the ergonomist, yes to the question of 7b98698b4) — the rule « the class is written in words when the type is not written » lives in ONE function, `shownClass(a, word)` (`render_airspace.js`, on `MapsRender`, beside `shownType`): the letter after a written type, `word(cls)` without one. `render_airspace.js` has no language: the callers give the word, `classWord` (`lv.js`, `spClass`). `sia(a, word)` calls it (the tooltips of the map and of the profile, the label of the chosen space, `profile_view.js`, `tips.js`), and so does the list of the point (`lv.js`): the test of 7b98698b4 in `lv.js` is gone. Lines with a type are unchanged everywhere (« TMA … D », « R 12 SFC|FL115 »). The sheet keeps its own line « Limites : … · classe D » (always in words, unchanged). Case F390 (tooltip and label « AQUITAINE TEST 3 SFC|FL065 classe D », the R unchanged; red before on the tooltip), F389 reads the tooltip with the word; captures `F390_standard_390_fr_{tip,label}.png` taken again.

- **3 Dec 2026 — SOG-0794, the type written once** (BACKLOG) — the sheet of a space and the list of the point wrote « CTA CTA 7 TEST », « TMA TMA 6 TEST »: they joined `shownType` and the name, when the name of most bases carries the type already; the tooltips used `typed` (the type once, added when the name lacks it: « R 57 »). One writer: `MapsRender.typed` is exported and called by the sheet (`spaceCardHtml`), the list of the point and the title of a block of the stack (`levelsHtml`), and « Aussi ici » (`tips.js`). Case F393 (red before), the texts read in clear. The case D26 (the title of a column, c10482999) expected « R R 57 TEST … »: it now expects « R 57 TEST 800 ft ASFC → 1800 ft ASFC ».

- **3 Dec 2026 — SOG-0790, the label of a space in the plot** (the ergonomist on 35eb0a0cc) — (1) the chosen space has no label in the plot any more: its band names it, its thick outline designates it (the rule of the tooltip): `draw` skips the label of `select`. (2) A space not chosen keeps a label as a landmark, never wider than its box: `fitText` cuts a name too long by « … » at the band's width minus its margin (the D of F387 at 390: « AQ… »); a text of four signs or fewer (« 61 ») is never cut; the whole name stays in the tooltip and the line under the plot. Asked before coding, the one reason written for a name left whole was for airways and procedures (SOG-0760 d: on a narrow segment the label of a SID, STAR or airway keeps its width, with a leader line), none for spaces: the cut is for spaces only (`fit: !a.airway`; the procedure bands are not spaces). `lib/vertical_profile.js` is the Map's copy: the Missions profile drawn by `profile_embed.js` follows the same rule (one profile); the V2 original of `shared/carto` is untouched. Cases F391 (chosen: no label in the plot, « 61 » kept; red before) and F387 (c: nothing chosen, the long name cut by « … », never whole; red before), the canvas texts read by an init script (`_PROF_TEXTS_INIT`); captures `F391_standard_{390,1280}_fr_after.png`, `F387_standard_390_fr_c.png` (the tooltip hovered covers the cut label there; `F391_standard_390_fr_before.png` shows it: « AQ… »).

- **3 Dec 2026 — SOG-0792, the title of the sheet is never cut** (the ergonomist, on the capture F391 expanded at 390: « Profil · FL080 · 170 NM · vol … ») — too long for its line, the title loses its last elements (« · »), never a word cut by « … »; the whole title stays in its tooltip (unchanged). Dropping whole elements rather than wrapping: the head line keeps one height (the grip, the chips and the ✕ do not move, the sheet height computed by `sheetFit` stays true). `fitTitle()` measures the line itself (scrollWidth against clientWidth), at each write of the head and at each settled size; a hidden line keeps the whole title. The ergonomist's BON (3 Dec 2026) keeps leaving out over wrapping and sets a limit, written in the SPEC: each element of the title is said again elsewhere on the screen; one said only in the title goes first, or is asked about, never left out. Case F392 (red before: the line overflowing, « vol … »); capture `F392_standard_390_fr_expanded.png`.
- **3 Dec 2026 — SOG-0792 (b), « autour du vol » may fall from the title of Layers** (the ergonomist, on D75 red at 390 in the four languages
  since the title is never cut: « Couches · FL270 · 370 NM · vol prévu » at 390, « · autour du vol » dropped). Choice (b), not (a)
  (« autour du vol » put first): the level and the distance are read nowhere else in Layers, « autour du vol » is. (b) holds on its
  box alone, first and ticked right under the title, in the window without scrolling at 390 (capture `D75_standard_390_fr_layers.png`,
  the ergonomist's BON); the « i » chip of the map (`lgCorr`) says it once open, closed by default. Two conditions: the SPEC states that the order of the elements is the order of the cut (an
  element read only in the title comes before those read elsewhere), and the tooltip of the title says « autour du vol » when the box
  is ticked (`corr` in `dataHead`, one value for the title and the tooltip; before, the tooltip was the summary alone, while the SPEC
  said the whole title stays in it). D75 rewritten with its words in clear in the four languages, at 390 and 1280 (`screens4`): at
  1280 the title ends with « · autour du vol »; at 390 no « … », whole elements, the box first, ticked and in the window; the tooltip
  says it; unticked, neither says it. Counter-test: red on the tooltip without the line of `corr`.
- **3 Dec 2026 — SOG-0798, the line of source of an openAIP sheet** (the ergonomist): « Source : openAIP (communautaire) (26/11/2026) »
  read as two parentheses in a row; the qualifier goes into the label, « Source communautaire : openAIP · texte du cycle … (26/11/2026) »
  (en « Community source: openAIP », de « Gemeinschaftsquelle: openAIP », es « Fuente comunitaria: openAIP »). `spCommunity` and
  `spSource` became whole sentences with `{p}` (the publisher): the line was built as « label + ' : ' + publisher », the French space
  before the colon in every language (« Source : SIA » in English); now « Source: SIA », « Quelle: SIA », « Fuente: SIA », French
  keeping its narrow no-break space. Cases F388 (now in four languages, captures 390 and 1280 fr), D279 and D271 expect the words in
  clear (red before: « Source : openAIP (communautaire) », « Source : SIA » in en, de, es).
- **4 Dec 2026 — SOG-0797, a space without type of class A to D is a controlled space** (the ergonomist, through the relay, 3 Dec
  2026, on the captures of a prototype on a dense invented case: stacked spaces without type of classes C and D). With the geojson
  reader 36, openAIP's spaces without type reach the base; of class A to D they were in « Autres espaces », off by default: a pilot
  did not see the controlled spaces of a foreign State. They now rank with « Espaces TMA / CTR », as a CTA: one rule,
  `MapsRender.familyType`, for the choice, the zoom threshold and the colours. His two choices: (a) the colour of the family on the
  profile, the stack and the numbers of the list (one object, one colour; the brown of an unknown type before), (b) a CTA's zoom
  threshold. The words stay those of a space without type (`shownType`, `typed`): never « CTA »; the legend of the profile says
  « espace contrôlé ». The user's complaint of 29 Oct (« la pollution par les CTA ») is answered by the existing rule of the profile:
  only the spaces the planned path enters are drawn there. Case F394 (red before: the layer off, no space without type on the
  profile); captures F394_standard_{390,1280}_fr_{profile_legend,list,other_layer}.png. The block « GARONNE TEST » on the profile is
  the existing rule of the families of names (`families`, `profile.js`), not this lot.
- **4 Dec 2026 — SOG-0800, a big space around a short route is on the profile** (found on the dense case of SOG-0797; the relay
  gave the Map's copy to Features, `shared/carto` to BUGS). `crossings` (`lib/vertical_profile.js`, the copy the Map loads) read a
  ring only when one of its VERTICES lay in the box of the route: a CTA of 4° × 9° around a route of 4° had none, and was missing
  from the profile and the list of a point. Now BUGS's method, so that both copies keep a space the same way: `ringOnBox` → '' /
  'part' / 'all' (bounding box, a side entering the box by Liang-Barsky clipping, else the box inside the ring); across the
  antimeridian, the old rule. The shortcut 'all' (every sample inside) is taken only when every sample IS in the box: the Map's
  samples follow the rhumb line (`rhumbAt`), which can leave it near the antimeridian. Case F395 (red before); D116's reference
  reproduced the defect (it read only the rings with a vertex in the box): it now reads every ring, no prefilter.
- **4 Dec 2026 — SOG-0801, an R, D or P from the surface to the ceiling is on the profile and in the list** (the ergonomist, choice
  (a), through the relay: « une information de sécurité que la coupe tait »). The rule of 25 Oct (« pas d'espace de la surface au
  plafond », `SiaAero.surfaceToCeiling`) also set aside an R from SFC to UNL or with unreadable limits — R 99 TEST of the common base
  of the cases, across the route of `_awy_flight`, was on the map and never on the profile. Amended in the one function: the SIV,
  FIR, UIR and CTL always left out; any other space from SFC to UNL or with unreadable limits left out EXCEPT the family of the layer
  « Zones D / R / P », whose types the function reads where the layer is defined (`layers.js`, `AS_GROUPS.asDrp`, published as
  `window.MapsLayerGroups`; `aero_symbols.js` is a classic script and cannot import the module); nothing else changes (a controlled
  space from SFC to UNL stays out, the rule of 500 ft applies after). Such a zone leaves « Aussi ici » for a numbered line; with
  unreadable limits it is drawn over the whole height of the profile (floor 0, open ceiling: `limitRead` already said so). The fact
  asked before any rewrite: 3 cases changed expectation (D26 in its four languages, D28, D29), through their OWN invented R 90 FLAT
  (SFC → UNL) and D 91 FLAT (no limits), put there to prove the old rule; R 99 TEST changed none (the 125 cases of the common base
  replayed in their grid, 390 then 1280 for the 28 that have it: green but those three, F300 unstable). Nothing removed from the common base. New case F396 (red before: R 99 TEST not on
  the profile); a TMA invented on the point tapped, so that the phone shows the list (one space alone opens its sheet). D29 now
  reads « Aussi ici » on the body of the sheet (way (d) of the ergonomist): its estimate by hand (54, 18 and 2 px a line) said
  « it fits » when the line was 3 px out — a body that does not scroll holds the whole line, no tolerance; a body that scrolls may
  scroll and the line brought into view is whole, a 44 px summary (counter-test: a body made not scrollable turns it red). An empty
  ceiling written « SFC » (« D 91 FLAT · SFC → SFC ») is V3 Frame's lot in `frame/lib/vlimit.js` (« ? »), same train.
- **4 Dec 2026 — SOG-0801 (2), on V3 Frame's lot 2534a63c6** (vlimit: an empty ceiling is written « ? », an empty floor « SFC »;
  stacked under SOG-0797, SOG-0800 and SOG-0801, they leave together). V3 Frame found two writers of the Map that completed an
  unpublished ceiling themselves: the subtitle of a block of the profile (`lib/vertical_profile.js`, `` `${a.lower || 'SFC'} – ${a.upper
  || 'UNL'}` ``) and `MapsProfile.at().zones` (`profile.js`, `upper: c.a.upper || 'UNL'`, read by the bubble of the profile). With
  SOG-0801 such zones enter the profile: they would have been « UNL » there while the list said « ? ». Both go through the one
  writer now (`SogVlimit.pair`; the zones of `at()` keep the published values, `MapsRender.sia` writes them); the band still rises to
  the top (rule 3), only the word changes; the subtitle's dash « – » became the arrow « → » of every pair. The Map's own profile
  draws no subtitle (`limits: false`); the embedded profile and the Studio do. D26 checks the subtitle (red before: « SFC – UNL »),
  the line « D 91 FLAT · SFC → ? » and its sheet « Limites : SFC → ? »; D28 the line.
- **4 Dec 2026 — SOG-0801 (3), the families of the layers where every profile finds them** (the ergonomist: « Partout où
  layers.js n'est pas chargé, la liste est vide, et une zone R de SFC à UNL est de nouveau écartée, en silence »). The rule read
  `window.MapsLayerGroups?.asDrp || []`, set by `layers.js`: the embedded profile (`lib/profile_embed.js`, the missions workshop)
  loads `aero_symbols.js` and `profile.js` but not `layers.js` (it imports the Map's state), so an R from SFC to UNL was left out
  again there — confirmed by case F397 (red: crossed []). Callers of `surfaceToCeiling`: `profile.js` (`MapsProfile.build`: the
  Map, its sheet in Fuel and in a mission, the embedded profile), `data.js` (`flat`, « Aussi ici ») and `render_airspace.js`
  (`airspacesAround`), all three after `aero_symbols.js`. The three families are now defined ONCE in `aero_symbols.js`
  (`SiaAero.LAYER_GROUPS`, frozen) and the rule reads them directly: no global, no fallback to an empty list; `layers.js` reads
  them at use (`asGroups()`; its functions already run after the Map's libraries, like `MapsRender`). The Studio and the CPCO parser
  draw with `shared/carto` (BUGS's copy), which has no `surfaceToCeiling` and still writes `a.upper || 'UNL'` in its subtitles:
  not this lot. D29's tolerance written as validated: whole to less than a pixel (the scroll moves by whole pixels, the layout by
  quarters of a pixel). Capture D26_standard_390_fr_profile_subtitles.png: « SFC → FL065 » and « SFC → ? » in the drawing's font.

### Train 47: two expectations made stale by SOG-0801 (D102, D38; 4 Dec)

Essais found D102 and D38 red on the train; both were stale expectations, not wrong code.

- **D102:** the common base's R 99 TEST (SFC → UNL, 2.0°E to 2.8°E) crosses the route of `_awy_flight`. Since SOG-0801 it is on the profile, and by D102's own rule an R covering the airway vertically hides it. AW1 now has three blocks: before the class D space, between it and the R, and after the R. The class F space overlapped the R (1.9°E to 2.4°E), so in D102 only it moves to 3.0°E to 3.3°E, where « F cuts nothing » is still read. D140 and D162 keep theirs. The case now also checks that no block sits under the R. My survey of SOG-0801's impact had missed D102: it passes its own spaces, and I had picked only the cases of the common base.
- **D38:** the sort bench asserted that an R with unreadable limits is set aside, the opposite of SOG-0801. That check stayed green until SOG-0801 (3) only because the bench page had no layers.js, so the D/R/P list was empty there. The exclusion is kept on a CTA, and two checks are added: an R with unreadable limits is kept, and so is an R from SFC to UNL.

### The chosen row stays whole under the stack when its card opens (SOG-0803, 4 Dec)

The ergonomist's capture (a list of 15 at 390, the last row chosen) showed the chosen row half under the sticky stack once its card
opened. Measured: on a phone the sheet is at its first position (a short body) when the row is tapped; `showIn` scrolls the body for
that short body — the card's top just under the stack when the card is taller than the room, or its bottom to the body's bottom —
and the row, above « Aussi ici » and the card, goes up under the stack; the sheet then grows to its larger position, the scroll stays.
`showIn(body, el, keep)` now stops at the top of `keep`, the chosen row (`li[data-open="1"]`, found by `fillCard`): the scroll is
the smaller of the two, floored to a whole pixel so the row is never cut by a fraction. The card starts under its row and is read by
scrolling. Other callers pass no `keep` and keep their behaviour.

Case D359 (390, the five designs): fifteen invented spaces, the last one a D whose card (nature, hours, remarks) is taller than the
room; the row is placed just under the stack and tapped with the mouse. Red before: the row at 485..502 for a stack ending at 567
(wholly hidden); green after. Capture `D359_{design}_390_fr_last_line.png`.

Seen while measuring, not changed here: when the sheet grows after the tap, the list is written again for its new size and an unfolded
« Aussi ici » folds back. Proposed to the relay as a separate sheet.

### What the pilot unfolded stays unfolded when the list is written again (SOG-0804, 4 Dec)

Found while measuring SOG-0803: on a phone, « Aussi ici » unfolded, then a line tapped, folded back about 150 ms later.

Two causes, both needed for the defect, both shown by counter-tests:

- **The key of the content held the open space.** `showLv` keyed the content `lv:<list>#<also>@<open space>`. A tapped line changed the key, so the settle of the growing sheet (`onSheetSettled` → `showLv`) opened a *new* content: body emptied, scroll at the top, every `<details>` folded. The key is now the point only; the open space is a state of the same content.
- **A rewrite at another size lost the open state.** `openData`'s `put` writes the HTML again when it changes, at another width or height (the sheet growing, the screen turning), and a `<details>` comes back folded. Before a rewrite of the same key, the `data-keep` names of the open `<details>` are read and set open again after it. A new content starts folded.

Named for keeping: « Aussi ici » (`also`) and the « n more » of a space's card (`more:<space key or name>`, so another space's card does not inherit it). A `<details>` without `data-keep` is not kept, which is the old behaviour.

Case D360 (390): D26's spaces. The pilot unfolds « Aussi ici » with a tap on its summary, taps the last line, waits for the settle, then turns the screen (844 × 390). « Aussi ici » stays unfolded and the same line stays chosen. Red before: folded after the tap. Each half of the fix undone alone gives the same red. No capture: a state, not an appearance.

### The name of a line of the list is never cut (SOG-0799, 4 Dec)

The ergonomist's rule of 3 Dec: since SOG-0794 the type opens the name, so what tells two spaces apart is at its end. Two long names that differ by their last sign were both cut to « TMA TEST VALLEE DE LA … ».

The cause was in style.js. The name had a flex basis of 10ch and shrank with an ellipsis before the levels went under it, so on a full line the name was cut and the levels stayed beside it. Now the name's basis is its own length (`flex: 0 1 auto`, at most 100 % of its line). `.mp-lv-txt` wraps the levels under the name before the name is narrowed. A name wider than its column breaks between words (`white-space: normal`, `overflow-wrap: anywhere` for a single long token) and is never ended by « … ». The levels, put back under the name, stay aligned with it, as in SOG-0790.

Columns: the list keeps `column-width: 19em`. Measured, the lines fill the columns in order and a list never shows more columns than lines; two lines at 1280 lie in two columns. Accepted limit (the ergonomist): a dense list gains height when its names are long.

Case D361 (390 and 1280; the five designs at 390), all invented:
- eleven lines with two long names that differ only by their last sign: every name whole, no overflow sideways or downwards;
- at 390, a long name has its levels under it and its number on its first line;
- at 1280, two short lines keep their levels on the same line as the name, in no more than two columns.

Red before: the two long names cut, at both widths. Captures: D361_standard_1280_fr_two.png, D361_standard_1280_fr_dense.png, D361_standard_390_fr_long_names.png.

### The band of an airway segment is read from its levels (SOG-0814, 4 Dec)

The relay's finding: three readers decided the band of a segment, each with the same line, `(+g.lower || 0) >= 19500 || /^U/.test(g.route)`. They were `render.js` (the light drawing of a gesture), `render_airspace.js` (the drawing) and `tips.js` (the hover). That line had three faults:
- a segment from 6500 ft to FL315 was low only, so with « Voies hautes » alone it was not drawn;
- a U name with low levels was high;
- a missing floor was read as 0.

The rule, from the relay:
- **LOW:** the floor is read and is under FL195.
- **HIGH:** the ceiling is read and is above FL195, or the floor is read and is at FL195 or higher. A ceiling AT FL195 is not high.
- **U name:** decides only when neither level is read.
- **Unread levels:** a level not read is never read as 0 nor as unlimited.

Written once, as `MapsRender.awBands` in `render.js`. It lives there rather than beside `awLimit` in `render_airspace.js` because Data, Weather and the missions workshop load `render.js` without `render_airspace.js`, and the light drawing is in `render.js`.

Precisions I decided:
- **A level not read:** a missing floor is not read. A missing ceiling, or a ceiling of 0, is not read. 66 000 ft and more is UNL, which is read (and high).
- **No floor, ceiling at FL195 or under:** the segment is low, since all of it lies under FL195. Without this, a segment would be in no band and disappear.
- **Drawing:** a segment is drawn once. It takes the low style when the low layer takes it (across FL195 with both layers on), and the dashed high style when only the high layer does.
- **Hover:** a segment in both bands says « voie basse et haute » (four languages). A segment with no level read writes no « SFC|SFC »: as for a space without limits (`sia`), nothing is written rather than a level that was not read.

**FL195** is the French boundary between the lower and upper airspace. Abroad, the boundary differs by country. There, the segments between FL195 and the national boundary are shown in both layers, since their two levels say so. This is accepted.

Case D363 (1280), invented values:
- **Bench:** five segments drawn by `drawAirways` with the high layer only, the low layer only, and both: across FL195, capped at FL195, a U name without levels, a U name with low levels, a high one. The rule is read on ten pairs of levels.
- **Map:** the real Map in « IFR haut » with the segment across FL195, the U name without levels, and the capped one.
- **Red before:** with « Voies hautes » alone, the segment 6500–31500 was missing and the U name with low levels was drawn. `awBands` was absent. The hover said « SFC|SFC » for a U name without levels.
- **Capture:** `D363_standard_1280_fr_upper_airways.png`, showing the segment across FL195 with its hover open: « FL065|FL315 · voie basse et haute ».

Seen and not changed:
- The airway blocks of the profile (`profile.js`, `awLimit(ft, top)`) read a missing ceiling as « UNL » and a missing floor as « SFC ». A U name without levels is drawn there from the ground to the top of the scale.
- `awLimit` writes « SFC » for one level that is not read when the other is.

Both were proposed to the relay.

**Rework (the ergonomist's NO on 5f1ca8173, 4 Dec).** The first delivery let the U name decide only when NEITHER level was read. With only one level read, the name was ignored, and segments left a layer they were in before:
- no floor, ceiling FL460, no U: upper only;
- U, a low floor, no ceiling: lower only.

The ergonomist's rule (BACKLOG, SOG-0814): each band is decided by the levels when they suffice, and the name says what they do not (U: high, otherwise low).
- **LOW:** a floor read under FL195, yes. A floor read at FL195 or higher, no. No floor read: yes if the ceiling read is at FL195 or under (my precision, kept); otherwise the name.
- **HIGH:** a ceiling read above FL195, or a floor read at FL195 or higher, yes. A ceiling read at FL195 or under, no. Otherwise the name.
- **Floor of 0:** not read, like a ceiling of 0.

Only a U segment whose two read levels are low leaves a layer compared with before (V2 and the first V3), and that is wanted.

D363's table now holds fifteen pairs, commented line by line in the case. Three are red on 5f1ca8173:
- no floor and FL460 without U: was H, now LH;
- UN4 5000 ft without ceiling: was L, now LH;
- UN6 floor 0 and FL315: was LH, now H.

The others asked for keep the answer of 5f1ca8173 under the new rule:
- no floor and FL460 with U: H;
- 5000 ft without ceiling, no U: L;
- floor 0 and 15 000 ft: L.

The capture is taken again with the three segments 18 NM north of the route, so the dashed line is seen on its own.

**Follow-up (the ergonomist, in the lot of SOG-0813, 4 Dec): a wrapped name is balanced.** On the capture of D361 at 390, the two long names went to the line with their last sign alone: « TMA TEST VALLEE DE LA GARONNE SECTEUR OUEST » on the first line, « 3 » on the second. That is the very sign that tells them apart.

`.mp-lv-name` now has `text-wrap: balance`, so a wrapped name's lines are of near widths: « TMA TEST VALLEE DE LA » / « GARONNE SECTEUR OUEST 4 ».

D361 measures the width of each line of the long names at 390, through the text's client rectangles grouped by their top. The shortest line must be at least 70 % of the longest.
- Red before: 323 px and 8 px.
- After: balanced.
- Capture `D361_standard_390_fr_long_names.png`, taken again.

### The label of a space on the profile is the name of the list (SOG-0813, 4 Dec)

The ergonomist's finding, on the captures of D102 in train 47: the profile wrote « 99 TEST » where the list wrote « R 99 TEST ». Two writers named the same space, and on a red band the letter is what says prohibited, restricted or danger.

Measured before coding: in abbreviated mode (`profile.js`, `abbrev: true`) the profile took the type off EVERY family (« NANTES 4 », « 23 » for P 23). `typed` writes the type once at the head, skips OTHER and never doubles a name that starts with its type. An airway through `typed` would read « AWY AW1 ».

The ergonomist chose option 1, with a cut rule:
- **The writer.** The label of a space comes from `typed` for every family, and an airway keeps its name.
- **The cut order** (the SOG-0792 rule: what is read elsewhere goes first): the type drops first, back to the bare name of before, then that name's « … »; for the D / R / P family the letter stays and the name is cut (`fitLabel`, `keep` = the length of the written type).
- **One writer that every profile finds.** `typed` and `shownType` move to `lib/aero_symbols.js` (`SiaAero.typed`, `SiaAero.shownType`), where `LAYER_GROUPS` already is: `lib/profile_embed.js` loads `render.js` but not `render_airspace.js`, so a `MapsRender.typed` would be missing there (the trap of SOG-0801 (3)). `MapsRender.shownType` and `MapsRender.typed` now return SiaAero's, with no copy. `vertical_profile.js` calls `window.SiaAero.typed` without a fallback: a missing writer fails loudly.

Case D365 (390, 1280):
- **Setup:** the profile of the Map drawn on a 600 × 300 canvas (the same widths on every screen) with the options of profile.js; its texts are read.
- **Expected:** a wide TMA « TMA NANTES 4 »; a narrow TMA « RENNES 2 » exactly, the string of before, red if the « … » came sooner (« TMA RENNES 2 » takes 74 px at 10 px, the box less); a narrow R starts with « R 98 »; « D 97 TEST », « P 96 TEST »; « AW1 », never « AWY ».
- **Red before:** « NANTES 4 », « 98 T… », « 97 TEST », « 96 TEST ». After: « TMA NANTES 4 », « RENNES 2 », « R 98… », « D 97 TEST », « P 96 TEST », « AW1 ».
- **Captures:** the real Map at 390 and 1280 (`D365_standard_{w}_fr_profile.png`).

**Extension 1, the map's labels (the relay, same lot).** The map's own label of a zone (`zoneTitle` in `lib/aero_symbols.js`, with `abbrevNames`) also dropped the letter: « 98 TEST » on the map. With abbreviated names, `zoneTitle` now keeps the type of the family « Zones D / R / P » (`LAYER_GROUPS.asDrp`, the family of the layer and of the profile's cut order). The other families are unchanged (« NANTES 4 »).

Screens that change:
- the Map, both the flight's map and a mission map, because `mission_view` draws with the same `render_airspace.js`, whenever the profile abbreviates the names (`zoneAbbrev`: every built-in profile but « VFR simplifié »).

Screens that do not change:
- the V2 pages and `shared/flight_vertical_profile.js`, which read their own copy, `shared/carto/aero_symbols.js` (shared/, not changed here).

Case D364 (390, 1280):
- **Setup:** the real Map in IFR bas with the zones of D365, read through its texts at zoom 7.
- **Expected:** « R 98 TEST », « D 97 TEST », « P 96 TEST », never their bare names; « RENNES 2 » for the TMA.
- **Red before:** « 98 TEST », « 97 TEST », « 96 TEST » at both widths.
- **Captures:** `D364_standard_{390,1280}_fr_drp_labels.png`, the map and the profile together.

### An airway's level not read is neither the surface nor unlimited (SOG-0815, 4 Dec)

The ergonomist's rule, with the rework of SOG-0814: a level not read is never written as a level.
- **Profile.** `airwayBlocks` (`profile.js`) keeps only the segments whose floor AND ceiling are read (`MapsRender.awLevel`, the reader of
  SOG-0814: missing, not a number or 0 is not read). Before, a floor not read became 0 (SFC) and a ceiling not read Infinity (UNL): an
  airway without levels was a block from the surface to unlimited, one with its floor only went up to UNL.
- **Tooltip.** One level read beside one not read writes the one not read with the mark of the common writer, `SogVlimit.UNREAD`
  (« ? »), added to `frame/lib/vlimit.js` and used by `limitText` for an empty ceiling: « FL065|? », « ?|FL315 ». No level read: no level
  written (SOG-0814, unchanged). `frame/lib/vlimit.js` is owned by maps and reviewed by the frame (frame/SPEC.md): the export is new,
  nothing else changes there.
- **Stacked on SOG-0814.** The tooltip line and `awLevel` come from SOG-0814 (not on v3 yet): the branch carries its two commits under
  this one.

Not changed, seen on the capture: the tooltip separates floor and ceiling with « | », the common writer's pair uses « → ». Asked to the
relay, not decided here.

Case D366 (1280; invented):
- **Setup:** a route P1 → P4 along 45°N, 0.5°W … 0.83°E (no space of the common base covers an airway there, measured), level 8000 ft;
  its legs follow AW1 (6500 – 19500 ft), UX7 (no level), AW2 (floor 6500 ft only); off the route, AW4 (floor 6500 ft only) and AW5
  (ceiling FL315 only), « IFR bas ».
- **Expected:** one airway block on the profile, AW1; the tooltips « FL065|? » and « ?|FL315 », never « SFC » nor « UNL ».
- **Red before:** blocks AW1, AW2, UX7; with the profile fixed and the tooltip not, « FL065|SFC » and « SFC|FL315 ».
- **Captures:** `D366_standard_1280_fr_profile_levels_read.png`, `D366_standard_1280_fr_one_level_tip.png`.

**Second commit (the ergonomist's choice c, same day): the pair of the common writer, one writer of an airway's level.**
- **The pair.** The tooltip joined floor and ceiling with « | », while the common writer joins a pair with « → » and never the bar.
  `SogVlimit.pair` does not fit as is: it reads two texts of the base, and an empty floor there is « SFC ». `frame/lib/vlimit.js` now
  exports `joined(lo, up)`, which joins two limits ALREADY written; `pair` goes through it, so the separator is written once. The
  tooltip writes « FL065 → ? », « ? → FL315 », « FL065 → FL195 »; no arrow is typed in `tips.js`.
- **One writer of an airway's level**, `MapsRender.awLimit` (render.js, beside its reader `awLevel`; render.js is loaded wherever the
  profile is, `render_airspace.js` is not), used by the tooltip and by the profile's blocks. It writes a read level through the common
  writer (`SogVlimit.limitText`): « 4500 ft AMSL » under 5000 ft, « FL065 », « UNL » from 66 000 ft; a level not read is `UNREAD`.
  Its two copies go: `render_airspace.js` wrote « 4500 » bare under 5000 ft and « SFC » for a level not read; `profile.js` wrote
  « 4500 ft AMSL », and its « SFC » / « UNL » fallbacks were dead since a block needs both levels read.
- **Cases.** D366 expects « FL065 → ? », « ? → FL315 », and a third airway off the route, AW6 (4500 – 19500 ft), « 4500 ft AMSL →
  FL195 »; red before: « FL065|? », « ?|FL315 », « 4500|FL195 ». D363 (SOG-0814) follows: « FL065 → FL315 ».
- **Capture:** `D366_standard_1280_fr_one_level_tip.png`, the tooltip of AW4 « 19 NM · 090° / 270° · FL065 → ? · voie basse ».
- Not changed: the airway's box on the map writes its floor only (« 19 · F065 »), by design (the ergonomist).
- **4 Dec 2026 — SOG-0680, « Limites : » and its two siblings** (the relay; case F404). `lv.js` built three lines of a space's sheet as
  « label + ' : ' + value » — the French space before the colon in every language (« Limits : SFC → FL115 », « Grenzen : … »), and a plain
  space where French wants the narrow no-break one. As SOG-0798 did for the source, `spLimits`, `spActivity` and `spFreq` became whole
  sentences with `{v}`: « Limites : … », « Limits: … », « Grenzen: … », « Límites: … » (the same for « Activité publiée » and « Fréquence ou
  contact »). The value is passed as `{v}`: the frame substitutes once (`frame/app.js` `t`), a value read from `data/` is never read
  again as a pattern. F404 expects the three lines in clear in four languages (red before in the eight cells of its grid: « Limits : »,
  « Grenzen : », « Límites : », the plain space in French). Captures: `F404_standard_390_fr_sheet.png`, `…_1280_fr_…`, `…_390_en_…`, `…_1280_en_…`.
- **7 Dec 2026 — « Sol pas encore lu · Lire le sol », and a busy launcher said as « not now »** (SOG-0841 (2a); the ergonomist's words,
  the relay's lot; AeroDB b8d548e74: `groundStatus` gives `{ state: none, procs: true }` and `{ state: busy, running }`). An aerodrome
  whose procedures are read and whose ground was never tried no longer says « Lisez les procédures… » (they are read) nor nothing: it
  says « Sol pas encore lu » and offers « Lire le sol », drawn only where « Réessayer » would be, the same gesture (`fetchGround`, never
  the internal flag of a read without a gesture). A launcher busy with another job of the pilot is not a failure: the frame's waiting
  sentence (`ctx.launcher.busy.text`), no button. The Map and Fuel say the same words (F124 compares the two tables, two keys more).
  The Map keeps its own read of the flight's aerodromes in view (SOG-0203, validated by the user on 13 Nov, D155; the ergonomist's
  answer D), but it no longer passes for a gesture: it calls AeroDB's named entry `readGroundAuto(icao)` (66c4cc305, marked by AeroDB,
  no flag exposed to the screen), and does not ask again an aerodrome that is busy; the state said is AeroDB's, never deduced. Case D374 (red before: « Lisez les procédures… »).
- **7 Dec 2026 — the boxes of Layers keep their size with the mouse** (SOG-0845; the user, on a capture of Layers: « discrepancy sur
  les tailles de coches »). `flex:none` on the box leaves the media query of the finger and narrow screens (which keeps its 24 px
  size): a box beside words on two lines no longer shrinks. The « transit » view of the mission maps is untouched. Case D375
  (red before at 1280: more than one size).

## 8 December 2026 — « Direct vers… » and « Aides radio » in the follow-up (SOG-0843 L1; case D376)

- The user, 7 Dec: « on doit pouvoir trouver la zone « direct vers » et les aides radio à proximité » ; « un survol fait apparaître le point associé en surlignance sur la
  carte ». The mock-up `maquette/vol_en_cours.html` was validated on 8 Dec (« Oui pour toute la maquette »); it is the visual contract of the code.
- **Three reuses, no block invented** (the ergonomist, 7 Dec). « Direct vers… » opens the panel of Fuel (SOG-0088) by `#fuel?focus=direct`: the Map never computes a direct.
  « Aides radio » is ONE component with Fuel, `modules/fuel/aids.js` (as `mission_chip.js`): what an aid is (kind, frequency, position), the route aids, the nearest ones, the ILS
  of the chosen approach. The evidence on the map is the one that already links a list to the map, `S.hlPoint` (SOG-0321).
- **The nearest aids are read rarely and sorted often**: `aidsAround` asks aerodb for the aids within 115 NM of the place rounded to a tenth of a degree (a new read every 6 NM
  or so, and when the approach or the base changes); `nearestOf` keeps the five within 100 NM, from the position of the moment, at each drawing (every 15 s).
- **The ILS of the Map** is read without the procedures' card of Fuel: the type and runway of the chosen approach (`arincApp` of the record of `S.procs.app`, or the title and
  runway of the chart chosen), then `aerodb.navaidsOf(arrival)` for that runway. Nothing in the base for that runway: no ILS line, nothing invented.
- **The bearing is true**, as the heading « → 123° » of the same panel; a magnetic bearing needs a declination model the suite does not have (to be decided if wanted).
- **Mouse and finger**: the hover acts only for a mouse (`pointerType`), a touched aid stays until the second touch (the hover does not move it); after the second click the
  mouse still on the row lights it again, as any hover. The amber of the row and of the ring is the mock-up's (#e8a100); the route point keeps its accent ring.
- Kept for L2: « Cartes du vol » between the two groups, and the 844 × 390 criterion (the column on the right) in this SPEC with its case.
- **The follow-up stays within half on a phone** (D239): the two groups make the unfolded panel taller than the half of the useful height (the map had 254 px of 553). Its `max-height` was 50 % of the map area, but the folded sheet's half-handle lies outside that area: it is now `calc(50% - 28px)`, and the panel scrolls inside.

## 8 December 2026 — the boxes of Layers on a phone: a row every 36 px, 18 px boxes (D377; D236 amended)

- The user's real capture (a box of about 22 px, a row every 44 px, three rows visible): « les coches […] sont beaucoup trop espacées et imposantes sur tel ».
  The ergonomist's rule: at the phone width, a row every 36 px and an 18 px box with a finer line; the target is the whole row, never the box alone; a label on two
  lines does not shift its row; the 36 px floor holds only for this list.
- **Where the rule was**: in `modules/maps/style.js` (SOG-0350, 14 Nov: rows of `--sog-touch`, boxes of 24 px under `(pointer: coarse), (max-width: 700px)`), not in the
  frame (its primitives give a checkbox 20 × 20 px and no row height). It stays in the Map: the grid rows (not « Autour du vol », not the detail, which keep 44 px) get
  `height: 36px`, no padding and a line height of 1.15 so two lines fit; the box 18 px.
- **D236 amended**, not removed: its 44 px / 22 px floors become 36 px / 18 px for the grid (44 px for the two main rows); D377 measures the exact values, the 36 px step
  between rows, a two-line label, the width of the target, and a tap at the end of a row.
- **7 Dec 2026 — the group « Selon la mission » of Layers and the pelican sites** (the ergonomist, lot A of the relay; cases
  D378, D373). The group ends the list, before « Tout remettre », with two layers only: the refuelling tracks (the box
  moved, same key and label, SOG-0184 d) and the pelican sites (`aerodb.pelicandromes()`, its only reader; no drawing
  existed). A box exists only when its data is on the device; the default follows a closed table family → layers in
  `mission_view.js` (fire: pelican sites; military, i.e. any other non-commercial family as before: refuelling tracks;
  none or commercial: nothing). A fire mission therefore no longer lights the refuelling tracks by default (they were
  lit for every non-commercial family). The table applies to the mission MAP, where the refuelling-tracks rule applied
  before; a flight that names a mission keeps the flight's defaults (the relay is asked). Words: « Pélicandromes » and
  its translations from `frame/legacy.js`; « Selon la mission » and the warning are new: en, de, es are the debt of
  the French-only regime. The `MISSION_AVAIL` lookup calls `pelAvail` through an arrow: `layers.js` and `pelican.js`
  import each other, a binding read at evaluation would be in its dead zone.

## 8 December 2026 — the group of Layers is « Selon le vol »; its rule

- The ergonomist, 8 Dec (the pelican sites released): the title « Selon la mission » becomes **« Selon le vol »** in the four languages (« By flight »,
  « Je nach Flug », « Según el vuelo »); the key `byMission`, the attributes (`data-lm`, `.mp-layer-mission`) and the cases' keys are unchanged.
- **The rule of the group**, now in the SPEC § 6.7: each box is ticked by default by a fact of the flight, the family of its mission or its aircraft. The two
  boxes of today follow the family; the aircraft is named so that a box such as the seaplane water areas (« Hydrosurfaces ») has its place when its sources are
  decided. No layer for the « axes d'écopage », nothing for the water areas in this lot.

## 8 December 2026 — the pelican sites under the mission objects (case D379)

- The ergonomist, on the capture of D378 (an invented site's name over « Cible »): the object of the mission comes in front of a supplementary layer. If the Map
  already had an order or an avoidance, use it; else the drawing order only, in one line; no avoidance mechanism made for this.
- What exists: the core pass (render.js) has a placer with closed ranks (`RANK`, the mission points reserve their labels), but the pelican sites are drawn by the
  screen, outside that pass. Entering the placer would be a new road into the core: not taken. The line `S.pelHits = … drawPelican(…)` moves from after the pass
  to just before it (`onCanvas()`), next to the first drawing of the alternate: the sites are now under the airspaces, the route and the mission (its zones, its
  points and their names). Their own names keep no avoidance: a line of the route may cross one, as for any layer under the route.
- The refuelling tracks already follow the rule: the core pass paints its layer `aar` before `missionZones` and `missionPoints`. The water areas (SOG-0846) will
  take the place of the pelican sites.
- D378's invented sites: the second one moved to a free corner (« Base Essai Ouest », 45.38 / 2.70) so that the capture reads both names.

## 9 December 2026 — « Cartes du vol » in the follow-up (SOG-0843 L2; case D380)

- The user, 8 Dec 23:50: « pas de carte en surimpression, mais directe et aides radio ok. J'attend toujours les cartes des procédures (y compris vfr) ». L1 is confirmed on
  screen; L2 brings the charts. The mock-up `maquette/vol_en_cours.html` is the visual contract (three folds, the fold of the phase open, « Carte » on each row).
- **Gap to the mock-up, wanted**: the VAC heads the ARRIVAL fold too (the mock-up has it for the departure and the alternate only) — « y compris vfr »: the chart a VFR pilot
  needs at the arrival first. Agreed by the relay (9 Dec).
- **Where each row comes from** (read before coding, 9 Dec): the index of the pages (`AeroDB.chartPages`, `tools/aero_charts.py`) lists the VAC and gives published titles,
  but it has « no image, no URL and no path » and is refused when paired (never on the phone); the base's procedures file gives the addresses (`charts.items`, `charts.vac`). So
  the ADDRESS is AeroDB's `chartUrl` (AeroDB added `{ icao, kind: 'VAC' | 'GMC' | 'APDC' }` on 9 Dec), the TITLE is the index's when it is read here and gives ONE title for that
  chart, else the mock-up's words. No reader of a file path in the Map.
- **Before AeroDB's kinds reach the train**, the runway's chart (`kind: 'RWY'`, the ADC, else the VFR atlas' VAC) still gives the ADC row, or the VAC row for a terrain without
  ADC (its address lies under `/Atlas-VAC/`, the folder `vac_url` of `tools/proc_sia.py` writes); GMC and APDC rows appear with AeroDB's commit. A row never appears without an
  address (no greyed button without a cause, SOG-0568).
- **The fold of the phase**: the departure until the top of climb, the arrival afterwards (the mock-up's notes). The pilot's tap opens one fold and closes the others; it holds
  for the phase, and the next phase opens its own fold again.
- **Not in L2**: « Superposer » and the laid chart (AeroDB's lot 3), the search field beyond seven charts and all the charts of a terrain (L3).
- **The column at 1280** (the gap seen on 8 Dec): the profile open under the map cut the column at the sheet's top. The root becomes a grid (map and sheet on the left, the column
  over both rows); `.mp-main` is `display: contents`, so D234 now measures the map against the module's root.
- **844 × 390 left open**: the mock-up puts the column on the right of the map at that size, but there the frame already turns the sheet into a column on the right
  (`html.f-land`, `frame/design/primitives.css`): two columns would leave the map about 150 px. The criterion waits for the ergonomist's choice; nothing changed in landscape.
  Decided on 9 Dec: see « A phone turned » below.

## 9 December 2026 — a phone turned: the flight is the sheet's column at rest (SOG-0843, landscape; case D381)

- **The ergonomist's choice (b)** among three (the follow-up under the map as before; the flight column replacing the sheet; the sheet under the flight column): no second
  column coded. In landscape, flight started, the follow-up is the content AT REST of the sheet that the frame already sets on the right (`html.f-land`); its widths are the
  frame's (`--f-sheet-side`, wider at a touch of the handle); nothing new in `frame/design/primitives.css` (any change there would need its owner's word first).
- **One thing at a time**: what opened the sheet (Layers, the card of a touched object, the profile or the weather by their chip) takes the column while it is read; « × » gives
  it back to the flight. The profile at rest is no longer drawn in landscape during a flight: it is one touch away (its chip), as the ergonomist asked.
- **The element moves, it is not drawn twice**: `.mp-follow` is the same element (its listeners, its state), placed under the sheet's head in landscape and beside the map in
  portrait; `landSync()` runs at each drawing of the follow-up (every 15 s and at each reading of the position) and when the screen turns (the frame sets `html.f-land` at the
  resize). In landscape the follow-up is open (`phone()` is false there) and does not take a phone's height from the sheet (`followRoom`).
- **Not in this lot**: the instruments line (ground speed, track, altitude) and the age of the position of the mock-up `vol_en_cours_croisiere_844x390.png` are absent from the
  Map's follow-up at every size (Fuel only, `modules/fuel/instruments.js`, SOG-0048): the next lot, at every size, with Fuel's component (the relay, 9 Dec).
  Done the same day: see « the instruments line » below.
- D381 is played with a finger (the run at 390, a touch context) turned to 844 × 390: at the mouse, 844 × 390 is a computer (`html.f-desk`, SOG-0793), not a phone turned.

## 9 December 2026 — the instruments line and the age of the position in the follow-up (SOG-0843; case D382)

- **One component**: Fuel's line (`modules/fuel/instruments.js`, SOG-0048, the ergonomist's YES of 5 Dec) gives the values, their bounds, the track flown deduced
  for Little Navmap, IVAO and VATSIM (`remember`, `derivedTrack`), the age and the loss; the Map gives only its place (under the three tiles, before « Direct vers… »,
  the mock-up `vol_en_cours.html`) and its layout: the name and its value side by side, wrapping, the source under them in a light box (the mock-up), with Fuel's
  markup (`.fu-cells`, `.fu-off`, `.fu-src`, `.fu-lost`) styled under `[data-module="maps"] .mp-fl-inst`. `instruments.js` itself is not changed.
- **Speeds in kt**: the Map writes its speeds in knots (winds, distances in NM); Fuel's unit setting (kt or km/h) is Fuel's and is not read here.
- **Rewritten alone**: the box is filled after each drawing of the follow-up, and rewritten (only if it changes) at each fix of the frame (`ctx.live.watch`, cut at the
  unmounting) and every 5 s (the age, the loss after the frame's 2 min). The follow-up itself is not redrawn for a fix: a fold opened, an aid hovered stay.
- **Without a fix**: no line (the mock-up « D'après le plan » shows none). The phone's one line at rest does not carry it; it shows when the follow-up is open.

## 9 December 2026 — « Cartes du vol »: a chart of an earlier cycle is shown, marked « périmé » with its cycle (SOG-0843; case D383)

- **The ergonomist's decision** (by the relay, 9 Dec): the charts of an old cycle are SHOWN, marked « périmé » with their cycle, never removed without a word — in the
  list of the flight's charts now, on the laid chart later (« Superposer » waits for AeroDB lot 3). The model is the mock-up's mark (`vol_en_cours_perime_390.png`): an
  amber outline and the word, after the title.
- **The word is the Map's**: « périmé » is `procStale`, the word of the outdated procedures (SOG-0602, taken from Données); the cycle is its date in the language of the
  screen (`dayText`, the one of the airspace texts: « cycle du 29/10/2026 »); the meaning in the tooltip (« Carte d'un cycle antérieur au cycle en vigueur »).
- **The cycle is AeroDB's**: `chartUrl(proc, { detail: true })` (0fd8d4a19, the form agreed with AeroDB on 9 Dec, for every form of the call: procedure, runway,
  `{ icao, kind: 'VAC' | 'GMC' | 'APDC' }`) gives the cycle of the file the address comes from and `outdated` against the cycle in force, computed at the reading (a
  chart becomes « périmé » by itself when the cycle changes). The Map reads it within its bounds and never computes a cycle. A string answer (a base before it) marks
  nothing and breaks nothing (D380 plays that form).

## 9 December 2026 — « Superposer »: one chart of the flight laid over the Map at 50 % (SOG-0843 lot 4; case D384)

- **The user's question** (8 Dec 07:13): « Où est le bouton permettant d'afficher une carte en semi transparence ? ». The contract: the mock-up `vol_en_cours.html`
  (the chart laid at 50 %, its chip title + « × », « Retirer » in its row, the « périmé » variant, one chart laid) and the conditions of the ergonomist and of Sécurisation
  (`SOG-0843_lot3_conditions.md`, the ergonomist's shared notes).
- **The bytes come from AeroDB** (the relay's choice (a), 9 Dec): a module never calls `fetch` and `ctx.launcher.call` gives JSON only, so `AeroDB.chartOriginal(sha256, page,
  { signal })` (AeroDB b126dd1a2, 19e39371d) reads `/__setup/chart-original` for the Map; it serves only a key `chartPages` gave (a current page with its frame and size,
  linked to a procedure or not: the VAC, the ADC). The Map never builds a path, a name or a URL.
- **Which row is superposable is the Map's rule**: a procedure by its `overlay` (the one calibrated page AeroDB links to it), a VAC, ADC, GMC or APDC by the ONE current
  calibrated page of that kind (as its title, `indexTitle`); two such pages: none chosen, no button.
- **The corners are the page's as pdf.js draws it** (the ergonomist's condition 5): the index's frame is in PDF user space (`frame: 'bl'`, before /Rotate and the crop
  box); pdf.js puts it on its canvas (`convertToViewportPoint`), the Map crops that part and gives each corner of the cropped drawing the index corner that falls there. D384
  plays an invented PDF with /Rotate 90 and a CropBox other than its MediaBox, a red square at the corner (x0, y1) and a blue one at (x1, y0): the pixel at each corner of
  the source is checked against its coordinates.
- **A MapLibre `canvas` source** (no URL, no image written; the CSP is not widened): its raster layer at 50 % sits above the base and under the Map's own drawing (the
  route stays readable on top). A new style (the network back: the plain background replaced) loses its sources: the chart is laid again (`layRestore`).
- **Failure and waiting**: the chip shows at once (« loading »); a refusal, bytes that are not a PDF or a page that cannot be drawn give « Carte illisible : elle n'est pas
  superposée. » and take the chip away; `busy` is never « illisible » (asked again while the chip is there; the pilot can take it away); the abort of « Retirer » is silent.
- **No script, no request outside**: the options of `getDocument` of the note, no annotation drawn, no link followed; D384's PDF carries an /OpenAction JavaScript and a
  font that is not embedded: no effect, no request outside the workstation (the base map's tiles excepted).

## 9 December 2026 — The laid chart: its chip names it, the view never jumps (SOG-0843 lot 4, the relay's three points; case D385)

- **« calage automatique, à vérifier » stays in the chip: a departure from the mock-up**, kept as a security fact. `vol_en_cours.html` shows the chip with its title and
  « × » only; a calage AeroDB computed itself (`origin: 'automatic'`) has not been checked by a person, and the pilot weighs the chart against the map only when
  told so. The mark is shown for that origin only (`native` and `manual` carry none), beside « périmé » when the page is of an earlier cycle.
- **The title starts with what tells the chart apart**: `L.head` = the aerodrome and the kind (« LFRS · VAC »; an approach gives « IAC », the word of the published
  charts), whole (`flex: none`), then the name, which the ellipsis eats at 390. The two marks sit in their own box (`.mp-lay-m`): on one line together when they fit,
  else stacked.
- **The view never jumps by itself** (a laid chart is not a reason to take the pilot away from the aircraft): laid at least partly on the screen (the box of its four
  corners against `map.getBounds()`), nothing more; wholly off it, a floating note of the frame, « Carte posée hors de l'écran. » with « Voir » (key
  `maps-chart-away`, one at a time, withdrawn when the chart is taken away). « Voir », or a touch on the chip's title (a button now), fits the view on the chart's
  corners (`fitBounds`, no animation): a move of the pilot, the same as a move by hand (`S.userMoved`), nothing new for the following of the aircraft.

## 9 December 2026 — « Cartes VAC absentes de ce poste » at the top of « Cartes du vol » (SOG-0851; cases D387, D386)

- **Why**: the user's capture showed folds without a VAC although « Lire les cartes » had read the atlas; AeroDB found that `charts.vac` was only
  written by « Construire » and now takes the VAC from the index of the pages (b1c348f2b). What is left to the Map: say it when the atlas is not on
  this workstation at all, so that the pilot does not have to guess why no VAC shows.
- **Only on the state AeroDB gives** (`chartsLocal()`: `state 'ok'` and `vac === 0`), asked once with the folds (the same key); `vac: null` (a launcher
  that does not count them), `vac > 0` (the atlas is here, this aerodrome has no VAC in it), another state or a failure: nothing said.
- **Once, under the title of the block, before the folds**; the block is drawn for it alone when no fold has a row. The colour is the warning of the
  marks (« périmé »), with no frame: a fact to act on elsewhere, not a control (« Données » is named, no button: the way there is the frame's menu).
- **D386 plays the VAC end to end** through the real AeroDB of the frame (its reader empty, its launcher invented: the jobs « page » and « local »),
  the form of K1565: the fold « Départ » shows the atlas VAC of the cycle of its folder and « Superposer » for its calibrated page; red on
  c7fad14fc (before AeroDB's change): no fold.
- **« AD-2.<OACI> » is not a title** (the ergonomist, 9 Dec, after D387): the index names the atlas VAC by its file; `indexTitle` ignores a title of
  that exact form for its aerodrome and the row keeps « Approche à vue (VAC) »; AeroDB makes up no title. A readable title of the index is still
  taken as is (D386, red on f3f66f390: « AD-2.LFRS »).

## 9 December 2026 — « périmé » said once, and the words of the suite for a known genre (SOG-0850, the ergonomist's retouches; cases D383, D386, D388, D389)

- **What**: the ergonomist's « bon » on the form of the redrawn block, with two retouches before the final one. (1) The mark « périmé · cycle du … » on every
  row ate the titles at 390 (« ILS RWY 27 — c… »): « périmé » is said ONCE, at the highest level wholly out of date of ONE cycle — every chart of the aerodrome:
  a line under « Cartes »; else a whole sub-fold: its heading (« · périmées », the cycle when it fits); else the row: « périmé » alone, the cycle in the tooltip.
  Neither the whole mark kept (a) nor « périmé 26/11 » (c). The chip of the laid chart keeps the word and its cycle. (2) A chart whose genre is known keeps
  the words of the suite, like the VAC: the raw index title (« LFXA — CARTE D'AÉRODROME INVENTÉE », in capitals) only for what tells a procedure apart.
- **Where**: `flight_charts.js` — `oldCycle(rows)` (the common cycle of rows all out of date, null otherwise), `termBody` (the head line, the heading of a sub-fold,
  `rowHtml(r, said)`); the choice of the title in `chartsOf` (`TX.flChartKind[kind]` first). The heading of a sub-fold is one line high (`overflow: hidden`,
  wrapping): the cycle that does not fit drops to the hidden second line, never cut.
- **Cases**: D389 (a sub-fold all old: its heading, its rows unmarked; every chart old: one line, no mark — red before), D388 (the ADC in the words of the suite),
  D383 (« périmé » alone, the cycle in the tooltip), D386 (a readable VAC index title is not the title — it was taken as is), D384 and D385 (the chip's name).
- **Words**: `flOldAll`, `flOldAll0`, `flOldSub`, `flOldCyc` in French only, translation debt.

## 9 December 2026 — the block of the charts redrawn, the same on the card and in the panel (SOG-0850; case D389)

- **What**: the user, on version 2 of the mock-up, then « non, tu peux y aller sans maquette »; the ergonomist's rules of 9 Dec and the sketch
  `esquisse_plis_390.png` are the contract; the content and the order stay those of ebdc7a472. The fold block of lot 1 (the « Carte » button and
  « Superposer » in words pushed under the title, boxes in boxes) is replaced in the same lot, before any train.
- **One block**: `flight_charts.js` reads (`foldData`: the direct rows of the place, then the other procedures of the aerodrome by kind) and draws
  (`termBody`, `listHtml`, `rowHtml`) for both places; `ad_charts.js` keeps the card's state and gestures. The panel gains the sub-folds of the
  mock-up (« Autres approches · n » when an approach is chosen); its folds count all their charts.
- **The symbol**: `overlay` of `frame/lib/icons.js` (V3 Frame, 170f71298; the ergonomist's « bon », day and night, 32 and 96 px): two offset
  squares, the one behind dotted — the symbol of the ergonomist's sketch and of the user's drawing. Outline « Superposer », filled and tinted
  « Retirer ». `map` was refused by the ergonomist (the icon of the tab « Carte », drawn by the user for « ouvrir la carte »); `layers` is the
  « Couches » button of the sheet: one meaning per icon.
- **Sizes**: 38 px a line on a phone (the ergonomist's number), 32 px with a mouse like the other lists of the column; the symbol 32 px, 28 px with a
  mouse so that the line keeps its height.
- **« périmé » and the symbol**: independent (the ergonomist, 9 Dec). The old code already kept « Superposer » on an old calibrated page
  (`overlayOf` does not filter the cycle): D389 guards it; its red-before on cde6291ac comes from the section of the card and the sub-fold of the
  panel, absent there.
- **Cases**: D380, D384, D386, D388 amended (the link is the title; the symbol read by its accessible name; the new levels); D389 new, at 390 and
  1280.

## 9 December 2026 — « Cartes » on the aerodrome card, and its title (SOG-0850 lot 1; case D388)

- **What**: the user's words « sur une fiche de terrain, les mêmes boutons que sur les fiches de dégagement, adep, adest. * cartes détaillées (parking,
  adc, approches, vfr...) * cartes en surimpression. »; the mock-up version 2 (ebdc7a472) is the visual contract the ergonomist accepted; the title
  « LFXA · {nom} » with « Points de report VFR » as a subheading is the ergonomist's addition of 9 Dec. `TX.vfrTitle` came from the recoding of the Map
  (fb1a01f5e, 28 Oct), when the card showed only the VFR points; the card has had one rendering since (the procedures, the coverage, the VFR
  content): the title changed everywhere, `vfrTitle` removed.
- **One row, one markup**: `rowHtml` taken out of `chartsHtml` and shared; the reads of AeroDB (`ask`, `aerodromeChart`, `wordsOf`) exported from
  `flight_charts.js`; « Cartes du vol » draws the same markup as before (its cases D380 to D387 unchanged).
- **Choices left open by the mock-up, made here** (to be read by the ergonomist with the captures):
  - the line of a fold « Cartes non calées » is not repeated in each fold when nothing at all is calibrated on the aerodrome: the line of the
    aerodrome says it once (the mock-up shows the fold line with the VAC calibrated, the aerodrome line on a small aerodrome without folds);
  - several records on one chart (two STARs printed together): one row, their names joined (« STAR — FOXTROT 1W, GOLF 1W »), the count of the fold
    is the count of the rows;
  - by runway, the runways in the order they appear in the records (the mock-up: 27, 09, 18), a chart of all runways under « Toutes » last;
  - « Cartes pas encore lues. » stands above the rows that AeroDB still gives from the file of the aerodrome (the mock-up showed it alone); no line on
    the calibration while the charts are not read.
- **The phone**: the sheet goes to « expanded » once per pinned aerodrome when the section appears (the ergonomist's yes, 9 Dec), never again while
  the same aerodrome stays pinned (the pilot can lower it).
- **D388** plays the invented aerodrome LFXA end to end (AeroDB's answers invented: `chartUrl`, `chartPages`, `procedures`, `chartsLocal`,
  `chartOriginal`), at 390 and 1280: red on cde6291ac (no section).

## 9 December 2026 — « Tour de piste non lu pour ce terrain. Consultez la VAC. » instead of « main gauche » (SOG-0855, first line of table A; case D233)

- **What**: the ergonomist's decision, by the relay, for the midnight train: where the aerodrome's content said « Tour de piste : main gauche (rien de
  publié sur la carte) » (the VAC read, no circuit extracted), it says « Tour de piste non lu pour ce terrain. Consultez la VAC. ». No extracted circuit
  proves nothing about what the chart publishes; the user's rule of 9 Dec (no published sign = regulatory left-hand) needs a proof of absence, which
  AeroDB does not serve yet (`absent`, epoch 8). The rule of 13 Nov (« c'est MG si on ne trouve rien ») is amended accordingly; « rien » when the chart
  is not read stays.
- **Where**: `circuits.js` (`circuitLine`, `data-circuit="unread"`), `texts.js` (`circuitUnread`, four languages: the screen is translated), the help
  of the Map in four languages. Fuel shows no circuit line: nothing to change there.
- **Next lot** (not in this one): a doubt on a runway takes state 3, per runway, « Tour de piste {piste} : lecture incertaine. Consultez la carte et
  signalez le défaut. » with « Signaler », the closed reason in the prefilled report only; then the rest of table A.

## 10 December 2026 — the « i » of the sources in the bottom left corner (D401)

- **What**: the ergonomist, on a capture at 390 with the sheet in the middle: the « i » of the attributions (MapLibre, bottom right)
  passed under the last floating button, « Plein écran » — two targets on top of each other. Measured: on a screen of 667 px the
  column of the floating buttons (the frame's overlay, top right) reaches the bottom right corner of the map once the sheet is in the
  middle (« Plein écran ») or open (« Chercher un lieu », in the second column); open, the text of the sources ran under the buttons on
  844 px as well.
- **Rule**: the « i » is in the bottom left corner (`startTiles({ attributionPosition: 'bottom-left' })`: MapLibre takes no corner in
  its options, the control is added apart there); open, its text stops 128 px before the right edge (two columns of 44 px and their
  margins). The left corner has no target of the map.
  On a mission map the left corner stays free too: the mission window (its view choice, « Transit basse altitude » = RTBA and
  refuelling, which never moves) is at the top left, the mission button in the right column; measured at 390 on 667 px, the
  sheet open and the « i » open, 27 px between them.
- **Case**: D401 at 390, on 844 and 667 px, the sheet folded, in the middle and open, the « i » folded and open: inside the map and
  under no other target. Red before (folded: under « Plein écran » and « Chercher un lieu » on 667 px; open: under « Plein écran »).

## 10 December 2026 — SOG-0857: the runway above the taxiways (D390)

- **The need (the user):** « défaut ergonomique. la piste disparaît sous le contraste des twy. » **The rule (the ergonomist):** on an aerodrome the RUNWAY is the strongest element at any zoom, the taxiway next, the parking last; the runway is above the taxiways, wider, with the strongest contrast; its number stays readable; the taxiways are thinner and less contrasted; their labels never cover the runway or its number; day and night.
- **Done in `ground.js` only:** a band per pair of threshold records of `S.runways` (a runway and its opposite): `runwayStrips`, 30 m real width bounded to 7..16 px, `paintStrips` (halo, ink, inverted dashed axis; flat ends so the number behind the threshold stays whole; the raw context: the theme does not retouch the ink). Taxiways: `TWY_PX` 1.4, `TWY_ALPHA` .5 (the light drawing of a gesture too). The strip and the taxiways are painted with `destination-over`, i.e. BEHIND what the Map pass has already drawn: the order from the bottom is the taxiways, the band, the route, the aerodrome name, the numbers — without touching draw.js/render.js (a note to the reader: if the pass changes its order, this goes).
- **Labels:** `put` drops the candidate places that touch a band (exact rectangle against the thick segment); a taxiway name gets, besides its vertices, places along its stretch (`alongAt`), so B2 keeps its sign off the band. A sign drops only for lack of room, as before. Without a runway pair nothing changes (same places, same order).
- **Night:** judged on a DARK basemap (the case routes a dark style with an apron and a runway surface): the band is white with a dark halo and dominates there as it does by day (captures in tests/v3/shots/sog0857, `real2_*`).
- **Follow-up, the same day (the ergonomist): a taxiway sign never covers a hold bar.** `put` takes the drawn bars (`holdBars`, collected where the red strokes are drawn) and drops the places closer than `HOLD_GAP_PX` (3 px) to one; the places along the stretch are tried whenever there is a bar or a band. D390 counts the bars still red on the canvas: 2 of 6 before, 6 of 6 after, none of the named taxiways loses its name.
- **Not done:** zoom 11 to 13 (the ground layer starts at 13; the threshold vectors come from procs.js) and the number 27 under the buttons at 390 (layout of the phone) — accepted by the ergonomist.


## 10 December 2026 — an abandoned mount never goes on with the next Map's state (D349, D395)

- **What**: D349 (eight round trips Map ↔ Fuel at 1280) turned red now and then, more often after b5b834d18 (timing only). A probe
  counted the events and the rewrites of the follow line: the tap reached the button ONCE, the line was rewritten TWICE and
  `S.followOpen` came back to its value — two click listeners on the follow line of the same Map. The mount of the Map of the PANE
  (beside Fuel), abandoned while it awaited (its libraries, its reads, its base style), woke up after the full Map had mounted: the
  checks after each wait were `if (!S) return`, and S was already the new Map's state, so the old mount went on with it and called
  `followStart()` (and `liveStart()`, the watchers, the rest of the end of the mount) a second time.
- **Rule**: `mount()` keeps its own state (`const me = S`) and every resumption after a wait checks `S !== me`: a mount whose Map was
  left, or replaced by another, stops there.
- **Cases**: D395 makes the window instead of racing it — the base style of the pane's Map held until the Map is back, then
  answered; red before on 47e0ed862 3 times in 3 (`[[False, 2], [False, 2]]`), green after 3 in 3. D349 at 1280: 1 red in 5 before,
  5 green in 5 after.

## 10 December 2026 — the wide grid is for the Map alone in the view (F128)

- **What**: Essais bisected F128 (« after « New flight » the Map beside Fuel is still pannable and the pane still resizable », red at
  1280 since 597e20249, SOG-0843 L2). The grid that lets the flight column run beside the map AND the sheet (`@media (min-width:1000px)`)
  read the width of the SCREEN, so it applied in the pane beside Fuel too: a pane of 513 px left 173 px to the map beside the column of
  340 px, and a drag on the sheet's handle no longer moved the sheet.
- **Rule**: the grid is for the Map alone in the view — never in the pane (`.f-pane>*`) nor in a split view (`.f-split>*`), where the
  frame makes a module behave as on a narrow tablet. There the sheet stays under the map, as before 597e20249.
- **Cases**: F128 at 1280 (red before on f0cf2457a: `[['default', True], ['default', True]]`), D380 at 390 and 1280 (the column beside
  the open profile, full page) unchanged.

## 9 December 2026 — the circuit line says its cause (SOG-0855, table A (b); case D392)

- **What**: the ergonomist, by the relay: without the cause the user cannot tell whether his extraction file is missing, stale, or lacks the aerodrome
  (his question on LFAC). The four sentences of table A (`organisation/BACKLOG.md`, decision (b)), word for word, each followed by « Consultez la VAC. »:
  no launcher on this device; the extraction file not deposited in Données (`vfr/circuits` answers `no-file`); the VAC changed since the extraction
  (`obsolete`, whose old track is never drawn); else « non lu pour ce terrain » (absent from the file; also a refused file or a failed job, which table A
  does not name).
- **Where**: `circuits.js` (`S.circuitsWhy`, `circuitsStale`, `circuitLine` with `data-circuit-why`), `texts.js` (`circuitNoLauncher`, `circuitNoFile`,
  `circuitStale`: French only, translation debt; `circuitUnread` keeps its four languages), the help of the Map in French (en, de, es: debt).
- **Decision (c) withdrawn** (the user, 9 Dec, by the relay): a helicopter follows the left-hand circuit by default like any aircraft (ICAO);
  an extracted circuit without a hand said « main gauche » stays as it is.
- **Retouch, the same day** (the ergonomist's « bon » on the two captures): a file refused by the launcher (`reason: 'refused'`) says « Tour de
  piste non lu : le fichier d'extraction déposé a été refusé. Déposez-le à nouveau dans Données. Consultez la VAC. » (`circuitRefused`, French
  only, debt SOG-0680). Checked: `obsolete` comes only from the VAC's fingerprint (`tools/vfr_circuits.py`: the sha256 of the XML against the
  compiled `sia/vfr/<OACI>.json` `source.sha256`); a change of reader leaves it unchanged, so « la VAC a changé » is right and no « à relire »
  path exists there. The case renamed D392 (D390 and D391 are BUGS's SOG-0857).
## 9 December 2026 — the aerodrome's charts never keep silent on the overlay (SOG-0850; case D393)

- **What**: the user: « pas de bouton « superposition » pour les différentes cartes. voulu ? ». Wanted (the symbol only for a calibrated, current
  page), but the line « rien à superposer » was said only when the calibration was known; without the index of the pages or without a launcher,
  NOTHING was said. The ergonomist: the silence becomes a sentence, never nothing.
- **Done** (`flight_charts.js`, the data of a terminal: `noLay`; `termBody`): `chartPages` « no-launcher » or « paired » (a device on the launcher
  of another one: the index is never read here) → « Pas de lanceur sur cet appareil : rien à superposer. » (`adChNoLauncher`, French only, debt
  SOG-0680); any other state that is not « ok » (absent, busy, unavailable, refused) → « Cartes pas encore lues. », as it is; when the base already
  says « Cartes pas encore lues. » at the head (charts on the disk not read), nothing more. The same place as « rien à superposer », the card and
  the panel alike.
- **Case D393**: the three states on the invented LFXA; red before (nothing said). D388, D389, D384–D386 stay green.
- **`paired`, the same evening** (the ergonomist: « pas de lanceur » would be false, there is one on another device): « Les cartes se superposent
  seulement sur le poste du lanceur. » (`adChPaired`, French only, debt SOG-0680); D393 part 3.
- **The failed job, the same evening** (the ergonomist, (a)): Données has no gesture to read again and the Map writes nothing to the Journal, so
  « Tour de piste non lu : la lecture du fichier d'extraction a échoué. Rouvrez la Carte pour la relancer. Consultez la VAC. » (`circuitFailed`,
  French only, debt SOG-0680) — true: `loadCircuits` reads once per mount. D392 (2c): a job in error and a lost job.
## 10 December 2026 — the Map comes back from Préparer as the pilot left it (SOG-0874 point 5; case D394)

- **What**: the ergonomist (9 Dec): « si la Carte ne peut pas être gardée au téléphone, son retour rend AU MOINS ce qu'il avait :
  position, zoom, couches, la fiche de terrain ouverte et son défilement ». Measured at 390 (a probe, then D394): the layers came back
  (`cache/maps/ui.json`); the camera, the open aerodrome card and its scroll did not.
- **Cause of the camera**: Préparer, mounted, writes the route text normalised (« LUGEN DCT NEPIX » for « LUGEN NEPIX »); the flight's
  signature (`flightSig`) held the text as written, so the framing the pilot gave (`keep.cam`) was « another flight » at the return.
  **Done**: the signature reads the text without « DCT » (the same path). The cases of the framed return and of the view state (D86, D87,
  D100, D109, D241, D242, D297) stay green.
- **The card**: `ad_back.js` — `adKeep()` at unmount keeps the pinned aerodrome and the scroll of the sheet's content in the page's
  memory (`keep.adPin`, never on the device); `adBack()` at the end of the next mount pins it again for the same flight, without the
  zoom to its reporting points (already done at the first pinning: the camera stays the one given back), and scrolls the content where
  it was once it is long enough (tried at each frame, 3 s at most). An address that chooses the view (`?mission=`, `?choose=`,
  `?tune=`, `?flight=`, `?view=`) gives nothing back.
- **Not a kept page — decided (the ergonomist, 10 Dec, (a): neither on a phone nor on a workstation)**. Measured on the bench at 390 (DPR 2)
  and 1280 with a measurement prototype never committed (the Map declared `keepAlive`, an empty `suspend()`, a `resume()` that only sizes
  and redraws), on a started invented flight, Map → Fuel → Map three times, heap after three GC:
  - **the return**, from the address to the Map shown with its follow line: mounted again 81–112 ms at 390 and 89–99 ms at 1280; kept
    9–10 ms and 11–26 ms. Mounted again, the Map is **quiet in ~210 ms** (198–218 ms) at both widths, already under the 300 ms of Préparer;
  - **what a kept Map holds** while Fuel is shown: +0.5 MB of JS heap at most; the pixels of its 4 canvases, 8.1 MB at 390 and 4.1 MB at
    1280 (given back at once by the unmount, SOG-0067); the WebGL context of MapLibre, not measurable on the bench (empty style, no tiles);
  - **what its own `suspend()` would cost**: some thirty stops to sort between what belongs to the kept nodes and what runs by itself,
    then to start again at the resume (the follow-up's timers, ATC, weather; `hashchange`, Échap in capture, `visibilitychange`,
    `pageshow`, `resume`, `route-point-hover`; the ResizeObserver, `ctx.live`, followStart, liveStart, altsStart, altnStart, pilotStart,
    atcStart; the sheet) — a rework of the end of the mount in several lots.
  - **Decision**: 70–100 ms gained on a return already quiet are not worth 8 MB and a WebGL context, nor the place of Préparer on a phone
    (`KEEP_MAX` 2), nor that rework. The return gives back what the pilot had (above: camera, layers, the open aerodrome card and its
    scroll; D394). The bench does not pay the decoding of real tiles: the reservation is lifted by the acceptance test of the fiche
    (« Sur la Carte, cadrez, ouvrez une fiche de terrain, allez sur Préparer, revenez : la Carte revient avec votre cadrage et la fiche,
    sans attente gênante. »); refused, the question is opened again with the user's figure — not without a new fact.


## 10 December 2026 — the reviewed traces of the VAC are drawn as published and win over the extraction file (SOG-0889 (a); case D396)

- **Source order.** For an aerodrome the Map draws and lists ONE source: the author's reviewed traces (`aerodb.vacTraces`) when there is at least one, else the `VfrCircuits` file as before (the three states and their causes unchanged). Never both: two sources on one circuit would be two lines that disagree (the ergonomist, 10 Dec; no longer provisional: Q-0363 answered that `vfr_circuits.xml` comes from another program, a legacy kept until the user's VFR / VAC reader produces the traces — see the entry below).
- **As published.** The sub-paths are drawn open, one line each; the Map never closes a circuit, joins two sub-paths or adds an arrow. The altitude is on the circuit only, the height only when the VAC publishes one value. The card names the source on each line, so the user can tell a reviewed trace from an extracted one.
- **The hand is read, not deduced.** `hand` comes from the author's circuit rows when ONE value is published for the runways of the feature; otherwise the line says « main non lue ». The finding « the reviewed hand and the file's hand have nothing in common for a runway » is written to the build journal by the tool, never by the Map (the user does not read the journal on the Map; the Map has nothing to correct).
- **Load.** One `vacTraces` job per aerodrome shown and per mount (at most four), asked lazily by the drawing and by the card; an answer that is not `ok` costs nothing and is not asked again before the next mount; a lost answer is `unavailable`, the extraction file speaks. The Map redraws and refreshes the pinned card only when a trace arrives.
- **Texts** in four languages (`circuitReadHand`, `circuitReadNoHand`, `circuitReadRoute`, `circuitReadHeli`, `circuitHeight`, `circuitRunways`); the manual of the module says it in its four languages.

## 10 December 2026 — the warning and the tag speak of what is drawn (SOG-0889 (a), the ergonomist; cases D397 to D400)

- « Relu » (« reviewed ») beside « à vérifier » (« to be checked ») contradicted itself on screen. **Rule: the warning speaks of WHAT IS DRAWN.** (1) Only reviewed traces shown for the aerodrome: the green sentence becomes « La carte VAC fait foi. » (the origin is already said twice above, not repeated) and the tag on the Map « VAC, relu » (`vfrLabelRead`, `vfrMapRead`; no existing word for that state: the nearest, « VAC relue : pas de séquence publiée », is a status of the analysis). (2) An extracted element shown too: the existing sentence whole and « VAC, à vérifier »: the more cautious wins. (3) Nothing extracted nor reviewed: neither (the same condition as the earlier retouch of SOG-0855).
- « Reviewed » is not « guaranteed »: the VAC prevails in every case, which is why the sentence does not vanish.
- **Extracted element** = a sequence, a reporting point or a manual vertex of the compiled VAC, its status or its notes, or the tour of the extraction file (shown only when there is no reviewed trace). While the compiled VAC is not yet read, nothing is said (no « relu » for a moment, then « à vérifier »).
- **Second guard** (Sécurisation, non blocking): `num()` is `Number.isFinite(+v)`, for which `null`, `''`, `[]` and `true` are 0; `tracesSanitize` takes a number only through `typeof v === 'number'` (`numT`), so a null point is never drawn at 0,0 nor a null azimuth as an arrow at 0°. AeroDB already refuses them; the Map's guard holds on its own. Case D400, red before.
- **Debt SOG-0680 (a translation to be read by someone who reads German): `vfrMapRead` (de) « VAC, geprüft »** (the ergonomist, 10 Dec). The sense to keep, French « VAC, relu »: *a human re-read the trace against the chart* — NOT « verified » and NOT « guaranteed »; that is the whole reason for « La carte VAC fait foi. » beside it. « geprüft » may promise more than « relu » (« checked / tested »). To confirm or replace by a German word that says « re-read by a person » and no more; the word is NOT changed here. The same check of sense holds for « reviewed » (en) and « revisado » (es), which the ergonomist finds to hold. The sentence `vfrLabelRead` (« Maßgeblich ist die VAC-Karte. ») is on the same review.

## 10 December 2026 — the rule « reviewed, else the extraction file » is no longer provisional (Q-0363, the user's answer)

- **Answer**: `vfr_circuits.xml` comes « d'un autre programme, que je n'utilise plus » — « du lecteur de vfr / vac (dans l'avenir) ». So the workshop's own tool is not its author: the rule of the source order (the author's reviewed traces first, else the `VfrCircuits` file, never both) stands without the word « provisional ».
- **The XML is a legacy**: always read, never purged, no more investment in it. It will be withdrawn on the user's word, when his VFR / VAC reader produces the traces. Until then the Map keeps it as the fallback; nothing in the Map's code changes.

## 10 December 2026 — « From the plan » under the next point, never beside it (SOG-0906, the follow line; case D402)

- **Defect** (the user's capture, 10 Dec, LFRN → LFRD in flight, the Map in the second pane): « RW28 < 1 min → 281° » written one word
  per line, over « From the plan — GPS or network not enabled ». From 1 000 px the closed line did not wrap (`flex-wrap: nowrap`) and the
  mention kept its whole width (`flex: none`): in the 340 px column the next point got what was left, about 28 px.
- **Rule**: the mention goes on its own line under the next point (`flex: 1 0 100%`, `order: 3`), on a phone as in the column; the
  next point and its chevron stay on the first line. Case D402 (red before: the next point 109 px high in one line of 24): the Map alone at
  1280 and 390, and in the second pane of Fuel at 1280.
- **Not in this fix**: the radio aids of Fuel and of the Map do not say the same thing on that flight (Fuel: the route's VOR / DME only,
  « none in the base »; the Map: the five nearest) — a question to the ergonomist; the departure's folded sentence of Fuel hidden by the
  flight's card — for the ergonomist at 17 h.

## 10 December 2026 — the point of a one-way cartouche has no white ring (SOG-0907, the user; case D403)

- The user, 10 Dec: « toujours ce cerclage blanc sur les AWY one way » (capture: V20, the point ringed in white beside the cartouche).
  SOG-0492 (18 Nov) took the white edge off the small arrow (a segment without cartouche); the point of the cartouche (SOG-0461) was
  still stroked ALL ROUND in the background colour, 3.6 px wide: a white ring on the map's light grey, a dark one at night.
- **Rule**: the « coup de couteau » the user asked on 18 Nov is the line between the body of the cartouche and its point, and only
  that: the background colour is stroked across the base of the point (a straight line, square ends, the height of the point); the two
  sides and the tip are the airway's colour alone, as the cartouche. Case D403 (red before: the stroke reached 6.3 px towards the tip);
  D264 now reads the cut from the strokes' points (unchanged otherwise); D265 (captures) and D273 (the small arrow) green.

## 10 December 2026 — the perimeter of an online controller (SOG-0381 lot 1; cases D405 to D409)

- The user, third reminder: « je n'ai toujours pas les zones (ivao / vatsim). que le fait qu'un contrôle est actif, mais pas son
  périmètre. ni l'avertissement que j'y suis dans 2mn, ou 5nm. » The mock-up 0d333bc5e (the real Map at 390, invented data) was
  validated by the ergonomist on 10 Dec with five retouches, all applied: (1) « 2 min » and « 5 NM » unbreakable; (2) the band on the
  OUTER contour of the family only, about 10 px, lighter than the route; (3) the note over the foot of the panel, closed by itself after
  8 s, a touch on its text shows the airspace (`o.tap`, V3 Frame 037521376e), never on the tab bar (SOG-0886); (4) the folded short form
  « ZZEX_APP 2 min »; (5) the limits by the single writer (`siaPair`).
- **The perimeter is AeroDB's** (`aerodb.perimeter()`, 0288d8e1c7): the Map keeps no family rule (a first draft had one; removed).
- **The outer contour**: each side of each part is cut in pieces of half a NM at most; a piece is outer when a point 20 m off either
  flank is in no part of the family. Computed once per family (geographic), then only projected and stroked at each drawing, clipped to
  the family: the stroke of 20 px gives 10 px inward. The drawing time is kept in `S.atcBandMs` (to be said to the ergonomist before
  any fallback).
- **The choice (a)** (the ergonomist, 10 Dec): the warning lives with the Map; the Map closed, nothing is said — written in the help.
  Lot 2: a watcher of the frame, only during a started flight AND with the ATC layer on (V3 Frame, read by Security).

## 10 December 2026 — one entry calculation for the Map and the frame's watcher (SOG-0381 lot 2, step 1; case D410)

- Lot 2 (the ergonomist's choice (a), then V3 Frame): a watcher of the frame warns when the Map is not mounted. So that there is ONE
  calculation, the Map's `atc_zone.js` and its feed parser move to `frame/lib/airspace_entry.js` (a frame module cannot import a module
  of the Map); the Map imports it. The split agreed with V3 Frame: this file (Features SOG), then `frame/lib/atc_watch.js` (V3 Frame:
  the one reader of the feeds, `ctx.atc`, the shared « already said » memory), then the Map adopts `ctx.atc` (Features SOG).
- `announceOf` returns ANNOUNCEMENTS only (`'open'`, then `'soon'` by distance): being inside is said by the follow-up line, never by
  a note (D406). `opened` (the keys new since the previous successful reading of their network) is computed by the watcher.
- Securisation: closed fields only in a note's text; `atcParse` never throws and checks types and bounds (5000 entries per list, a
  call sign of 16 signs at most and of the known form, the frequency inside 118–137 MHz or nothing).
- Securisation's yes on c0dbc697f8 came with two remarks, fixed on top (case D411, red on c0dbc697f8): a perimeter asked while AeroDB
  answers « not ready » (`ok` false) or fails is never kept — neither in the frame's cache nor in the Map's `S.atcPer` — and is asked
  again at the next reading (kept for life, it silenced the layer for that controller); `announceOf(null)` and `entryOf(fix, parts, null)`
  no longer throw (a default for undefined only did not cover null).

## 11 December 2026 — the traffic circuit written in an AD 4 sheet, on the aerodrome sheet (SOG-0917 lot 3, the ergonomist's six corrections; case K1678)

- One line of facts in a closed vocabulary: a SIDE (never a hand: « left-hand » is not derived from « north side »), the no-turn limit and the height written by the single writer `SogVlimit.limitText` — the published unit is kept (« 300 m ASFC », never converted); `agl` is written ASFC by that writer like everywhere else.
- A partial vocabulary does not hide the rest: « autres consignes dans le texte publié ». A text with no fact says « consigne à lire dans le texte publié » and its fold is OPEN (the sentence is the information). `none` and a bad answer write nothing: silence is not an absence of circuit.
- The quotation is data: no English quotation marks, `lang="en"`, `textContent` through `esc`, at most 6 of 302 signs, invisible and bidi characters refuse the whole answer (second guard, after AeroDB's); page and amendment under each; the source line names the amendment of the PAGE read, never « périmé ».
- The screen presents these facts as read from the text of the AIP: a file valid in its form proves its form, not its origin (review of Sécurisation on lot 2); the foot line says where to read.
- French first, four languages (texts `circuitText*`); the debt line (French only) is not taken until the BUGS guard enters the train. The real sheet is captured at 390 before the push (`K1678_fiche_390_*.png`).
- **Five retouches of the ergonomist on the sheet (11 Dec 2026, after the captures):** the circuit line lives in the block of the aerodrome (right after its card), not under « Points de report VFR » — the line of the reviewed traces and the extracted one moved with it, being the same defect; no new sub-heading, the line names itself « Tour de piste » in bold, without « (texte publié) »; a text with no fact says « Tour de piste : consigne à lire dans le texte publié. »; the amendment is said ONCE (the source line), a quotation says « page 3 » and adds its amendment only when it differs from the source's; an amendment that is not a number (« NEW ») is never written as such (« page 5 », and a source line without amendment). The chevron of the fold in the `_open` capture was closed only because the capture was taken inside its .15 s turn: the case now waits for it and measures it.

- **SOG-0843 lot 4 (14 Dec 2026, the user: « je ne vois toujours pas de carte vac ou d'approche en transparence », LFRN then LFPO; the words fixed by the ergonomist)** — the overlay is offered for **every** calibrated sheet, not for a single one. Cause found by measure (counts in the messages, not here): `overlayOf` asked for ONE current calibrated page of the kind (`cal.length === 1`), and an atlas VAC with two calibrated pages (the two sheets of the chart, each with its own frame) offered nothing, then said « rien à superposer ». Done (`chart_overlay.js` `overlaysOf`, `flight_charts.js` `sheetRows`, `rowHtml`, `termBody`, `texts.js`, `AeroDB.pdfReady`; case D417, red before): general for n sheets; a sheet is named by its TITLE from the index (« feuille n » only when it has none, never a number of page); the gesture is on the line of ITS chart, « Superposer » beside the link, « Retirer » when laid; one chart laid at a time; the sheets of several files each keep their line and their title; « rien à superposer » and « Cartes non calées : pas de surimpression. » disappear from the screen, replaced by ONE line of cause per kind (VAC: « VAC non superposable : son calage automatique a échoué. », or the reading of the PDF absent when `pdf/status` says so; approaches: « Cartes d'approche : pas encore superposables. »). **Not done, said**: Q-0323 stays on the laid chart only (not in the list); « Carte non téléchargée sur cet appareil. » with the catalogue link needs a calibration that outlives its chart (the compiled base, lot B): today a device without the chart has no calibration, so the head line of SOG-0851 (atlas absent) says it; the calibration of the approaches (lot B) and the « VAC, à vérifier » label (Features, `vfrMap`) are not in this commit. The English/German/Spanish of the new tokens await the ergonomist's words.

## 14 December 2026 — The click on a chart goes through the launcher (SOG-0903 lot 1, the page side; cases K1707, D423)

The user (11:35): « si on clique, c'est un lien externe, et le lanceur n'a toujours pas la carte. » The ergonomist's rule: a launcher-side lot is not delivered until a screen calls it. Decisions: (1) ONE function of AeroDB, `openChart`, called AT THE CLICK by the CARTES links (the panel of the flight and the aerodrome card share `openTap`); the title stays ONE link; (2) the tab is opened in the click and never blank; the module that does it is loaded with the chart reads (`chartsJob`) so that the decision to take the click is synchronous — a click before it is loaded runs the plain link; (3) the page never trusts the answer: only `/__cache/<host>/<path>.pdf` is followed; (4) 12 s, a refusal or an error give the publisher's address silently; (5) a paired phone keeps the remote link (`lan`); (6) « gardée sur ce poste, pas encore calée » is kept in the state of the Map for this session until lot 2 reads the kept charts into the index of the pages (a status route of the launcher for the kept charts was not added: lot 2's index says it).


## 14 December 2026 — A plate just laid is framed clear of the banner and of the sheet (case D417)

The ergonomist: « le bord nord de la planche passe derrière le bandeau ». **Laying frames the plate, clear of what covers the map** (the ergonomist, 14 December 2026; case D417): when the plate just laid is not entirely inside what is SEEN (the view less the banner of the laid chart at the top and the visible part of the sheet at the bottom; the four corners of its box, projected), the view is fitted on it with 30 px, plus the banner's height at the top and the sheet's at the bottom, each side bounded to 40 % of the map (`framePad`, `chart_overlay.js`). « Voir » fits the same way. A plate already whole in what is seen leaves the view where it is.

## 14 December 2026 — « Carte VAC absente » per aerodrome (SOG-0903 lot 2; cases D387, D388)

- **The ergonomist:** one state read per chart, the card reads it for its charts, Data sums it; the same line at its right reach. It replaces the single
  line at the top of « Cartes du vol » (9 December), which left every aerodrome as soon as one VAC was on the workstation.
- **Said only where there is something to open:** an aerodrome without a VAC row says nothing (« ouvrez-la » would point at nothing). The block is no
  longer drawn for that line alone.
- **One reason per VAC:** read and not calibrated, the cause at the foot of the aerodrome speaks and the row's « pas encore calée » is silent.

## 15 December 2026 — The Map no longer reads the online controllers itself (SOG-0381; case D439)
- The user, launcher console of the night: « [relais] api.ivao.aero » and « data.vatsim.net » together every 2 min from 04:29 to 06:19, about 6.5 MB an hour: « c'est beaucoup, non ? c'est « tout le temps » ? Ou uniquement à la demande ? ».
- Cause: `atc.js` kept its own reader of lot SOG-0094 (a 5 s tick, a read every 90 s with the layer on), with no condition of a visible page or of a flight; Chrome groups the timers of a hidden tab by the minute, so 90 s became 2 min. The frame's watcher (SOG-0381 lot 2) was the one reader meant, but the Map never called it.
- Now: the Map has no reader. At each drawing, outside a mission map, the box « Contrôleurs en ligne » is the watcher's layer (`ctx.atc.want`, kept in `device/atc.json`); the Map that draws the layer declares itself (`ctx.atc.announcer()`, held while it draws, lifted with the module's life) and takes the watcher's reading (`last()` at mounting, `on()` after). The box off, the reading kept is dropped (no « Dans » / « Bientôt » from an old list).
- So one read of each network every 90 s at most, only with the box on, the page visible, and a flight started or the Map on screen (alone or in a pane). No flight is needed with the Map on screen (the user, 15 Dec: « attention, on a besoin de savoir quels sont les contrôleurs en ligne, avant de voler. »); what stops is the reading with the page hidden and the second reader.
- Cases D187, D245, D405 to D411 now give their feeds to the frame's net (the watcher's), and the cases that need a second reading at once hand it to `atcTake`, exported for them. Noreg D439: box on with the page hidden, no request; page visible with the Map, one request per network and no second reader; the Map left for a screen without it and no flight, no announcer and no timer.

## 21 December 2026 — VFR tracks by zoom, and the painting order (the ergonomist's C and D of 20 Dec; cases K2223 to K2225)

- C, the zoom: the circuits, the heads, the hand arrows and the labels of the tracks only from `S.runwayZoom` (the threshold the runway numbers already use, read
  on the real zoom), no new setting; below it the itineraries thin, the reporting points and links; below the profile's `vrp` threshold nothing of the VFR. The
  zooms are those of the drawing (`S.vfrZoom`, set by `draw.js`), so a painter called outside a drawing (Cartes, the cases) draws as before. The tag is placed only
  when something of its aerodrome is drawn IN the view (her reading: « dans la vue » means drawn in the view), `vfr.js` `vfrInView`.
- D, the order, in the one collision pass (no second pass, no new placer): the tracks become two hooks of the render, `under` (the strokes, before `points`) and
  `signs` (the heads, hand arrows and reporting points, after the route); the texts of the layers under the route keep the place the pass gave them and are painted
  in a layer `texts` after `signs` (render.js `held`, `late`): a text is never crossed by a stroke, the name of LFBO no longer cut by the route. Rejected: one more
  pass of the placer for the texts (the cost of a second pass per frame, and two decisions for one label).
- C made precise (21 Dec, on D27, red on the train in 390: LFQN pinned, its card listing five points, the map none — the effective zoom of the view, about 8.1,
  under the threshold of the reporting points): the threshold rules the general display; the aerodrome pinned or hovered keeps its reporting points, links and
  thin itineraries, as before C. Her C had been written without reading that the pinned aerodrome showed its points at every zoom; removing it in silence broke
  two of her rules (what is shown never vanishes without a reason said; a card and a map that contradict each other read as a fault). Case K2229.
- Accepted deviation (the ergonomist, 21 Dec): the route stays over the runway band; the runway numbers and the labels of the tracks still paint last.
- The runway number: with no place off the strokes, its black box is painted over the stroke (her « la coupe » is worth it), instead of being silent (K2116 rule
  narrowed: the places off the strokes first).

## 21 December 2026 — The cote along its downwind, the circuits of another runway in grey (the ergonomist's B made precise and E; cases K2226 to K2228)

- B: the cote « 1100 ft (1000) » of the 23R circuit was placed at the centre, under the name of LFXA, on the band 05R/23L: the label of the upwind leg (the leg of the
  runway), outside the circuit, is ON the runway. Now a circuit of a runway is labelled along its downwind, then its side legs, never on the leg of the runway; and no
  track label sits on a runway band. The bands were no part of the collision pass (painted behind, `paintRunwayBands`; the fact given to the ergonomist for the
  DME XAI on the band 14/32): the pass now knows them as segments (`pl.band`, the test `segHits` — no tiling of boxes, the ergonomist's choice) and refuses them to
  the requests marked `offBands`: the labels of the tracks and the boxes of the beacons; not the names of the aerodromes nor the runway numbers. One rule in the
  placer, which the lot « paire ILS-DME » reuses. « Never under the name of the aerodrome » follows from it (the name sits on the runways); K2226 asserts it on
  its own.
- E: grey and not hidden — the ergonomist's word, the convention « autre piste » already drawn for the threshold vectors (the same muted ink), and the grey circuits
  painted first. A runway is matched by number, the letter only when both have one. Rejected: hiding the other circuits (the pilot may be given another runway).

## 21 December 2026 — A chart kept is never « not yet on this workstation » (LFRN, the ergonomist; case K2230)

- Asked: the user's LFRN sheet of 20 Dec said a chart was absent although the workstation kept it. Her rule: once the launcher has answered that it keeps
  the chart, the row never again says that it is not on this workstation; « gardée sur ce poste » at once, then the state read; on a refusal or no answer
  in 12 s, the row keeps « pas encore sur ce poste ». The word itself: « pas encore sur ce poste » replaces « absente de ce poste » on every row, foot and
  VAC line (a chart not yet opened is not missing); « original absent » keeps its word, the original IS missing.
- Found on the real trial launcher: an answer `kept` without `reading` (a chart read since the card was drawn) left the cause `absent` on the row; and the
  watch started by the click compared with the index read at the click, already holding the chart, so it never redrew. Both fixed (`causeOf`, `shownSig`).
  Right after such a click the row says « gardée sur ce poste, non calée », the word of 19 Dec (K2106): the launcher answers so for a chart it has already read.
- Not changed: the « calage en cours » / « lecture en cours » gap she asked about was already closed by 06fb2bd98e (two states, two words, the manual says
  both in four languages); K1891 (a chart no reader takes) untouched, no new word.
- K1782 and K1788 played a second workstation's state in the same page after a click: they now forget the answer of that click (`S.chKept`), since a
  chart the launcher keeps never says « pas encore » again.
- The case runs the real launcher (`_trial_launcher`, cut from the network) and the real AeroDB click; only the AIP's listing of LFXA is invented in the page.

## 21 December 2026 — The pair ILS-DME is one object; the hand arrow of another runway grey (the ergonomist; cases K2231, K2232)

- A DME paired with an ILS (`ils`, marked by the reader or by `render.js` ilsDmeOf) keeps its symbol and asks no box: the box of the ILS already says « (D) » and the
  ident, the tooltip of the DME gives its channel (tips.js navName: « DME XAI CH 40X »). The tooltip and the box are two functions (navName, drawNavaid): told to
  her, not merged here; they go to the lot of the twin functions of beta 1. The refusal of the runway bands for beacon boxes came with B+E, in the placer.
- Her eye on B+E: the hand arrow of 14 stayed black with runway 05 chosen. The hand arrow is the sign of a circuit where no track is drawn: grey for another
  runway (sameRunway, the same muted ink, `traceInk`), and the legend line « Gris : tour d’une autre piste » counts it.
- The dense bench: the antenna of the ILS XAI on the axis, about 300 m beyond the opposite threshold 05L (where the threshold vector of 05L is); the view « seuil »
  centred on the threshold that carries the ILS, 23R. K2228 and K2231 look between the antenna and its DME, both in view at 390.

## 21 December 2026 — The ILS names its pair: places along the axis (the ergonomist; cases K2233, K2234)

- She refused 37b9544d2a as it stood: in Low IFR on the bench the pair had no name left — the DME box gone, the ILS box refused by the pass (its corner on
  the number of 05L; already so before the antenna moved). The user's rule: an information removed is put elsewhere, or not removed.
- Her decision, the place and not the rank: the box of the ILS gets places AFTER its own (aero_symbols.js ilsBeyond, flagged `beyond`; render.js offRoute
  keeps them after the corners kept for the route): along the axis, outward from the antenna (its course), every 8 px up to 120 px, one side then the other.
  The pass already holds what they must not cover: the runway numbers (rank runway), the threshold vectors and hand arrows (trkarrow, reserved), the bands
  (offBands). No rank change, no leader line; none free, it is silent.
- A paired DME gives up its box only to its ILS drawn in the same image (same ident within PAIR_DEG): LFBO's fixture marks TD, TBS, TBN paired without
  their ILS — they keep their boxes as before (K2234; TBS placed, TD and TBN yield as in D85). Asked by her: at LFBO (D85, Low IFR) no ILS label before
  nor after — the fixture holds no ILS; the DME boxes asked were 3 before 37b9544d2a, 0 with it, 3 again now.

## 21 December 2026 — At LFBO: no text under a procedure, the place crossed is not a place, a beacon leaves a corner on a band (the ergonomist; cases K2235–K2237)

- Asked, on the capture of LFBO with its real beacons (measured on the branch, nothing kept): « ILS 14L (D) TG 108. » cut by the SID, « LFBO Toulouse
  Blagnac » read « FBO », and the DMEs TG and TBN silent at 13.5. The facts first, as she asked:
  - the ILS label and the name: the ORDER OF PAINT. The held texts (`layered`, layer `texts`) were painted before the layer of the screen's traces
    (`screenTraces`, the SID); the « L » was under the white edge and the purple line of the SID, not under the DME's square (traced stroke by stroke).
    Fixed: `texts` comes after `screenTraces`, except under the veil of « choisir sur la carte » (what the screen draws stays above every label there).
  - the crossing test was missing too, for the places along the axis: `offRoute` reordered a request only when its OWN corner was crossed, so a crossed
    place along the axis stayed where it was. Fixed: such a place is dropped (`beyond` and crossed by a leg of the path); the path holds the flight's SID,
    STAR and approach, so their traces count as the route.
  - TG and TBN at 13.5: their four corners all touch a band (they stand between the parallel runways). The rule « try the three other corners » is now the
    pass's (`off`: the own place on a band adds `around`), and at LFBO they stay silent by that rule; on the bench (K2237) an invented VOR leaves its corner.
- After the fix, at LFBO zoom 12, 1280: the four ILS named, the four DMEs without a box (named by their ILS), every text after the SID — capture in her
  folder, the beacons kept out of the repository (the bench is invented).
- LFRN retouch: the watch started by a click kept with no reading looks at the index at once (it waited 3 s, the row said « non calée » over a chart
  calibrated) — K2230 now asks the state within 2 s of the answer. The words « Carte VAC absente de ce poste » left in SPEC and in the labels of D387 and
  K1788 now say « pas encore sur ce poste »; the dated entries and « original absent » keep theirs.
- K2234 unchanged: at LFBO D85 TD and TBN still yield (their four corners are on a band or under a runway number).

## 21 December 2026 — A threshold vector yields to a beacon symbol (the ergonomist; case K2238)

- Asked, after the capture of LFBO: the vector of the flight's 14R covered the mark of the ILS 32L with its head. The fact given first: the vectors are
  painted in the layer `points` right after `drawPoints`, over the symbols; neither yields (a symbol is fixed, the vector reserved at rank runway).
- Her rule: a beacon symbol is at its real place and never moves; the place of a vector along its axis is a convention, so the vector yields — it slides
  outward along its axis until it covers no symbol. ONE ladder: `axisSteps` (aero_symbols.js) gives the distances, the same that `ilsBeyond` uses for the
  ILS box (8 px, 120 px at most); `slideVectors` (paint_aids.js) sets `w.slide`, which `vecFrom` adds, so the painting, the VFR reservation
  (`vectorBoxes`) and the legend (`procMarks`) all see the vector where it is painted.
- Every threshold vector (the flight's, the grey ones), never a hand arrow; not in the VFR view (its rule is the hands', no ILS drawn there).
- Edge accepted (her word): no free place within the bound, the vector stays where it is, painted as before; the vector of the flight's runway is never
  silent.
- The symbols are those `drawPoints` drew in the same layer, just before (`beaconSymbols`, the ILS with its feather); they are in the canvas's frame, the
  vectors in the view's (`screen`, translated by mx, my): converted in draw.js.
- Bench: `_bench_dense(c, chosen='05L')`; the antenna of XAI stands beyond the threshold of 05L, the flight's vector fell on it at zooms 12 to 13.5.

## 21 December 2026 — The chart laid sits over the base, under the pilot (the user, the ergonomist; cases K2240, K2241)

- The user (through the relay): « La transparence des cartes posées actuellement les rend illisibles. Il faut qu'elles viennent se placer : sur les repères
  divers ; sous le chemin du vol et les indications du vol ; sous les marqueurs d'aéronefs. La carte est plus importante que les données topographiques et
  cartographiques d'aerodb, mais moins que les données du pilote. » The fact: the chart was a layer of MapLibre at 55 %, the whole canvas of the Map over it.
- The ergonomist's criterion, to class what comes later too: UNDER the chart what a chart draws itself or replaces (the fixed data of the base); OVER it what
  a chart cannot say (the flight, the mission, the weather, who controls now). Classed by her: the band of the online controllers under; their bubbles, the
  winds, the vector and number of the flight's runway, the flight's NAT track (the route), the zones and points of the mission over.
- Outside the frame of the chart nothing changes, the order included (her word, against my first table, which put the texts of the base under the route
  everywhere: « FBO » would have come back as soon as a chart is laid elsewhere): the signs and texts of the base painted after the route, and the ground,
  are painted on both canvases, clipped one inside the chart, the other outside (`tee`, about twenty lines; nothing at the images of a gesture). K2241 holds it;
  green before as after, it was checked against a split without the clips (red: the name of LFBO no longer on the pilot's canvas).
- The mechanism: two more canvases only while a chart is laid (the base's, the chart's), one context that switches between them, one pass of collision, the
  opacity a CSS style; the base in MapLibre under the chart was set aside (a whole texture sent at each full drawing, and the re-reading of a static canvas by
  MapLibre is no public contract). During a gesture the light drawing is off while a chart is laid (it paints one canvas: the airspaces would cross the
  chart); the copies carry the gesture, the chart is painted again at each image.
- 100 % at first on the Map; the value set on a device is kept; Maintenance › Cartes keeps 55 % (a tool of calibration, untouched).
- Clicks and hovers do not change: the chart is a picture, the base is what is taken. The edge, accepted: a chart badly calibrated makes a tap take another
  object than the one seen; the name in the tooltip or the sheet says what was taken.
- The edge of the chart: a text of the base astride its edge is covered by it as by a sheet (accepted for this lot, no reservation in the placer).
- chart_overlay.js imports neither draw.js nor laid_split.js: Maintenance › Cartes imports its render (modules/data planches_map.js), and their graph would
  have followed it into Données (I26 red: the frame's files of the Map missing from Données' meta.files). Its two calls into the drawing go through
  `layHooks` (state.js), filled by draw.js (`draw`) and laid_split.js (`off`).

## The loupe without a base says so, never « Aucun lieu trouvé » (21 Dec 2026)

The user, on a blank base (launcher 8001): « lfrn » in the loupe answered « Aucun lieu trouvé » with LFRN drawn just under it — drawn
from the flight, which carries its points. The search was right (no zone published, nothing to find); the word lied by omission.
`searchPlaces` now carries the state of AeroDB's aerodrome search (`aerodb.suggest` → `state`, 'empty' when no zone is published,
K2264); an empty answer in that state shows AeroDB's sentence and gesture (`aerodb.baseAbsent`, the same as Données and Carburant)
instead of `findNone`. The words are AeroDB's: when its lot changes them, the loupe follows. With the shipped aerodrome list, the same
search finds LFRN (no source of the Map's own added). Case K2247.

## The Map without a base shows the common block, not its own twin line (21 Dec 2026)

The ergonomist, after the user's blank base on 8001: the Map's line « Base aéronautique non publiée : la carte ne montre que la
route. » with its button to Settings was a twin of AeroDB's sentence of the absent base; it goes. With an access that works and
nothing published, the notes of the sheet carry the common block (`aerodb.baseAbsent()`: its sentence and its gesture, « Construire
une base » with a launcher here, none elsewhere), said once per mount by a notification like before. « La carte ne montre que la
route » would have stayed as a second line of the block only if base_absent.js allowed it without a variant per screen; it does
not, so it goes. The causes of here come first and keep their lines: access not set (`noaccess`) and offline. The row `noBase` of
texts.js is gone; A15 (frame.py) read it and now reads AeroDB's sentence. Cases K2248 (red before: the twin line), D5b, A15.

## Under the block of the absent base, the Map says its consequence (21 Dec 2026)

The ergonomist, at the pose of the common block (2b54acb36e), by the rule « a removed piece of information goes elsewhere »: « La
carte ne montre que la route. » stays, as the Map's own line under the block, without the prefix « Base aéronautique non publiée »
and without a button. The block says the state and the gesture; the Map says what it means here (texts.js `routeOnly`). K2248.

## The Map's block is the full one of Fuel (21 Dec 2026)

The ergonomist, on AeroDB's lot C: a twin of words remained — the Map asked `baseAbsent()` (« Construire une base », towards Données,
closed at Découverte) while Fuel asks `baseAbsent({ home })`. The Map (its notes and its loupe) now asks the full form with the home
aerodrome of the Identity: the same sentence and gesture as Fuel; only Données keeps « Construire une base ». A known country to build
is drawn by AeroDB's `paint` (its buttons and its progress): the block is ONE node kept outside the HTML of the notes (`baseBox`, put back
in its slot at each rewrite, redrawn only when the answer changes), so that a job started from it survives the notes being rewritten.
Cases K2247 and K2248 (red before: « Construire une base »).

## The limit of the aircraft on the profile is named for what it is (24 Dec 2026, SOG-0674 applied to the profile)

The ergonomist: only the declared ceiling is « Plafond »; the profile draws the lower of `profile.declaredCeilingFt` and `profile.climbLimitFt` (written by Fuel), named by Fuel's rows `profCeil` / `profCalc` (`modules/fuel/ceiling.js`, imported: no cycle, one source); the old `ceilingFt` is not read. K2886–K2888.
- **30 Dec 2026 — the search: a coded aerodrome found by coordsAll or find is never dropped** (the relay, I141 red since 036c8bbc09).
  `searchPlaces` kept from coordsAll and aerodb.find only the aerodromes without an ICAO code, counting on `suggest` for the others: one
  in an open zone that the suggestion left out vanished without a word while the Map drew it. They all enter `more` now, after the
  suggestion (its order kept; `add` drops the duplicates; `said` still keeps a closed one out until its code or name is typed in full);
  a coded one takes the rank of what is typed (its exact code first), one without code stays at 3.5. I141, K2895, K2865, K1843, D281.


## 14 December 2026 — « tracé incomplet : n points non placés » under the chosen procedure (case D424)

- **The ergonomist** (LFBG): when the track of an approach has holes without saying it, the card of the procedure says it. The dashes of a traced record
  (`point-track`, SOG-0822) were already there; only the sentence was missing.
- **Where:** under the chosen row of the chooser, as the sentence of the missing link (SOG-0569); not repeated in the notes under the profile.
- **Counted:** named points without a position, out of the missed approach; the same id once; SIDs and STARs by the same rule.

## 1 January 2027 — VAC pages: « Carte à vue » by default; the aircraft symbols of a page (SOG-1030, cases K3739, K3790)

- **The ergonomist, through the relay:** a VAC (VACH) page whose header is not recognised is a « Carte à vue (VAC) » (« … hélicoptères (VACH) »), in four languages;
  « Approche à vue » only when AeroDB marks the page `sight: 'approach'` (AeroDB f6cfae4d2d: landing | approach | nothing), « Atterrissage à vue » for `landing` (K3635).
  `chart_overlay.js` lets both through; `sheetParts` stays the one place that names a sheet. The cases that read the old default words were rewritten to the new ones.
- **The aircraft symbols** (AeroDB 7ee17c3ad4, `aircraft` beside the found tracks): a `read` symbol is the sign of its type turned by its azimuth, in place of the sign
  posed astride the circuit; no aircraft picture without a direction read: a `doubt` is a dashed circle, the size of a sign, in the ink of the track, that takes the touch;
  its phrase « {type} : sens non lu sur la carte, consultez la VAC. » also in the block of the sheet (one line per type) and the legend line « sens non lu » when shown.
- **Mine, said:** AeroDB serves no type per symbol: it is the type of the found track the symbol sits on (the nearest, 600 m at most). A `read` symbol without a type is
  not drawn (no picture guessed): asked of the ergonomist. The runway numbers avoid the symbols as they avoid the strokes (the dense bench at 390).
