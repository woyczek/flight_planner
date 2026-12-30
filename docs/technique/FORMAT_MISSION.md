# Mission file format — the drawers (`phases`)

*[← Technical documentation](README.md)* · What a mission file carries for its **drawers** (« tiroirs »), how the V3 reads
it, and what a V2 mission gives without conversion. Owner: the session « Création de missions ». Decided in
`organisation/SPEC_MISSIONS_TIROIRS.md` (§ 7 and § 10.3) — fiche SOG-0440. The rest of the mission file (aerodromes,
places, zones, route, teams, maps…) is the V2 schema `helo-xp-mission` 2.0, described field by field in
[the generator prompt](PROMPT_GENERATEUR_MISSIONS.md); the reader is `frame/lib/mission.js`.

The contract of the fields below is the one of the user's authoring workshop (« Mission Editor 1.0 », its own FORMAT
document, read on 17 Nov 2026): this reader reads it as it is, with its bounds.

## 1. What a drawer is

A mission has a visible part (A: the rest of the file) and from none to twelve **drawers**, in the order of the file (the
limit of three came from the V2's generator and has no reason of use: the user, 17 Nov 2026). In the file their ids go on
B, C, D … M; **on screen a drawer is said by its rank, « Tiroir 1, 2, 3… »** — letters already name the crews of an
operation. A drawer is one entry of `phases` — the V2 key, kept: **a V2 mission is read as it is, nothing is converted or rewritten**. A
closed drawer opens by its **key**; open, it gives a message, a briefing and, when it has one, the rest of the route.
On screen the word is « tiroir »; `phases` is only the name in the file.

## 2. The fields of a part

```yaml
phases:
  - id: B                          # B to M; without id, the letter of its rank
    title: "Changement de secteur"
    trigger: "au passage du secteur nord"     # the key said in plain words by the author (the V2 prints it)
    message: "« Écho radar dans le secteur nord, descendez voir. »"
    brief: |-
      Ce qui change : nouvelle situation, nouvelle tâche, contraintes.
    route_order: [PT1, TARGET]     # the rest of the route (ids of the mission's places); its first id is the splice

    # ONE key among five:
    trigger_zone: ZONE-1           # 1. a passage zone — an id of `zones`, OR the zone itself (see § 3)
    zone_shown: true               #    shown to the pilot from the departure — ONLY the boolean true; absent (the default),
                                   #    « true » as a text, 1, false: hidden until the drawer opens (SOG-0459)
    trigger_actor: OBJ-2           #    optional: this object (a moving target) crosses the zone, not the pilot
    trigger_object: OBJ-1          # 2. an object to find — an id of `objects`, OR the object itself (see § 3)
    trigger_condition:             # 3. a condition: « arrival », or one of the workshop's 1.1 conditions (§ 4)
      kind: arrival
      point: DESTINATION           #    DESTINATION, ORIGIN, or a place of the mission
      radius_nm: 1                 #    no longer read by the flight: 1 NM of the airfield (SOG-0507, § 4 quinquies)
      speed_max_kt: 30
      require_on_ground: true
      required_points: [PT2]       #    optional: stops made before the arrival (passed within 2 NM)
      escort_min_sec: 0            #    optional: seconds spent following a target
    trigger_point: RDV-1           # 4. the hour (V2): a place of the mission, or ORIGIN for a delay after take-off
    trigger_delay_min: 10          #    minutes after the estimated passage at trigger_point
                                   # 5. none of these: the pilot's gesture alone (« Ouvrir le tiroir »)
    fallback_delay_min: 60         # keys 1 to 3: the fallback hour, in minutes after take-off
```

- **The pilot's gesture is always there**, whatever the key: a missing position never blocks a mission. A key that looks
  at the aircraft also carries a **fallback hour** (`fallback_delay_min`): without a live position, the drawer opens then.
- **Not a secret**: a pilot who opens the file reads the drawer. It is a game's seal, as the V2's sealed folds are.
- **The route of a drawer** never enters the mission's own route (`route_order` at the top): the pilot takes it by a
  gesture. Its first id is the splice — the trigger point in a V2 part, the last point of the part before in the workshop.
- **The order of the mission's route** is read by the reader (`readMission(doc).route`): `route_order`, else `vertical_profile.route`, else a deduction from the places. When the file
  has no `route_order`, the workshop shows that order and, on « Enregistrer » (only when something else changed), writes `route_order` from it; `vertical_profile.route` is never touched.
- A private block `x_mission_editor` and `coordination` (the workshop's) are not read; whoever rewrites the file keeps them as
  they are. `emit_event` is read as `emits` (§ 4) and written by the V3 workshop (§ 4 quinquies).

## 3. Zones and objects: two ways of writing them, both read

```yaml
# (a) BY IDENTIFIER — the user's workshop: the zone and the object are at the top of the mission
zones:
  - id: ZONE-1
    name: Secteur nord
    kind: search                   # search | mission | exclusion
    centre: { lat: 44.620000, lon: 1.280000 }
    radius_km: 4                   # a circle … OR  points: [{ lat, lon }, …]  (3 to 100 vertices)
    ceiling_ft: 3000               # optional: the zone only plays below this altitude (above sea level)
objects:
  - id: OBJ-1
    kind: person                   # wreck | raft | person | vehicle | container | ship | smoke | aircraft | refill
    name: Naufragé
    lat: 44.610000
    lon: 1.310000
    altitude_ft: 2500              # optional: the altitude of the object (above sea level)
    detection_range_nm: 0.3
    detection_height_ft: 800       # optional: found within this vertical distance of the object only
    require_confirmation: true     # found within range AND on the pilot's word (default); false: range alone
phases:
  - { id: B, trigger_zone: ZONE-1 }
  - { id: C, trigger_object: OBJ-1 }

# (b) IN THE PART — a hand-written file: the same fields, written inside the part
phases:
  - id: B
    trigger_zone: { centre: { lat: 44.62, lon: 1.28 }, radius_km: 4, ceiling_ft: 3000 }
  - id: C
    trigger_object: { kind: person, lat: 44.61, lon: 1.31, detection_range_nm: 0.3, detection_height_ft: 800 }
```

- **Which one is written** (decision of 17 Nov 2026 on Q-0095): by identifier, at the top — the contract of the user's
  workshop, which the V3 workshop writes too. A drawer references a zone or an object of the mission. **It is the reading
  that keeps the secret of a closed drawer**: the pilot's sheet and the Map show a zone or an object only when the visible
  part cites it, when a drawer that cites it is open, or when the zone is « shown ». Known limit, said: the V2's « Mes
  missions » shows every unknown top-level key on its technical sheet (`apps/pilot/mes_missions.html`: only `phases` is
  hidden there) and draws every zone — a mission with drawers is meant for the V3.
- **A moving target**: an object with `route_order` (ids of the mission's places) and `speed_kt`, or with `motion: axis`,
  `course_deg` and `speed_kt`; `start_delay_min`, `control: ai | user`, `callsign`, `aircraft_type`. It is read and
  bounded; the flight does not follow a target yet.

## 4. What the reader gives

`readMission(doc)` adds to the mission, bounded:

| field | value |
|---|---|
| `drawers` | twelve at most, in the order of the file: `{ id, rank, title, trigger, message, brief, key, keyWhy, condition, emits, route, routeUnknown }` — `rank` is 1 to 12, what the screen says (« Tiroir 1 ») |
| `drawersRefused` | the parts left out: an id out of B to M, a duplicate, a bare value, beyond twelve (or beyond the 20 entries read) |
| `key` | `{ kind: 'time', point, delayMin }` — `point` is a point of the mission or `'ORIGIN'` |
| | `{ kind: 'zone', shape, ceilingFt, zoneId, shown, actor, fallbackMin }` — `shape` is `{ circle: { lat, lon, radiusM } }` or `{ polygon: [[lat, lon], …] }`; `shown` is true only when the file writes `zone_shown: true` (SOG-0459); `actor` is the moving target that crosses the zone (an object, as below), or null: the pilot |
| | `{ kind: 'object', object, fallbackMin }` — `object` is `{ id, kind, name, lat, lon, rangeNm, heightFt, altitudeFt, confirm, hiddenUntil, moving, motion }`; `motion` is null, `{ kind: 'route', route, speedKt, startDelayMin }` or `{ kind: 'axis', courseDeg, speedKt, startDelayMin }` |
| | `{ kind: 'arrival', point, at: { lat, lon }, radiusNm, speedMaxKt, onGround, required: [{ id, lat, lon }], escortMinSec, fallbackMin }` |
| | `{ kind: 'condition', condition, rule \| steps \| event, fallbackMin }` — the workshop's 1.1 conditions: `hover`, `landing`, `overflight` (a `rule`), `sequence` (1 to 10 `steps`, each a rule), `event` (the id of a message between crews); and `refill`, the retardant refill at a station (a `rule`, § 4 septies, SOG-0521) |
| | `{ kind: 'hand', fallbackMin }` |
| `keyWhy` | `''`; `'several'` (several keys written: one is kept, see below); `'zone'`, `'object'`, `'actor'`, `'condition'`, `'point'`, `'delay'` (the key could not be read: the drawer opens by hand, or at its fallback hour) |
| `condition` | the kind of `trigger_condition` written (`arrival`, `hover`…), to say it; `''` without one |
| `emits` | `{ id, to: [recipient, …] }`: the message the drawer sends to the other crews when it opens (`emit_event`, 16 recipients at most); null without one |
| `route` | the rest of the route as resolved points, in the form of `missionFlight` (`{ id, lat, lon, name, lock, hold }`); `[]` without one |
| `routeUnknown` | the number of ids of `route_order` that name no place of the mission |

- **The geometry is always resolved**, whichever way the file writes it: the pilot's screen and the frame's detection
  service read `key.shape`, `key.object`, `key.at`, never the file.
- **A V2 part**: with a `trigger_point`, the key is `time`; without, `hand`. A part that carries a delay and no point
  (the trace the V3 editor leaves when the place of the trigger point is removed) is `hand` too, with no `keyWhy`: it is
  the pilot's gesture, not an unreadable key.
- **Several keys in a hand-written file**: zone, then object, then condition, then hour — and `keyWhy` says `'several'`.
- **The workshop's 1.1 conditions are read and bounded, not judged**: a rule is `{ kind, label, point, at, object, radiusM,
  radiusNm, durationSec, maxGapSec, speedMaxKt, speedToleranceKt, heightMinFt, heightMaxFt, confirmation, confirm }` — the
  fields of its kind, null for the others; it holds on a point (`at`) OR follows an object (resolved). The drawer stays
  closed and opens by the gesture or at its fallback hour.
- **A kind of condition this reader does not know is never an error**: `{ kind: 'hand' }`, `keyWhy: 'condition'`, and
  `condition` names it. The kind is kept only as a short word (`[a-z0-9_]`), never as free text.
- **Not judged in flight yet** — `notJudgedYet(key)` says it, for the pilot's screen (« pas encore jugé en vol — s'ouvre à
  l'heure de repli ou au geste »): a 1.1 condition (except a complete landing, overflight or hover, over a point or a still object, a sequence of one to
  ten such steps with no overflight to confirm, and a complete `refill` on a still station — `refillSpec` of `drawers.js`, SOG-0521 —, which the flight judges: `follows` of `drawers.js`), a zone crossed by a target (`key.actor`), an object that moves
  (`key.object.moving`), a required following (`key.escortMinSec > 0`).
- `drawerSlots(doc)` → `[{ i, id }]`: which entries of `phases` are drawers (their place in the list, their id) — the one rule of
  acceptance, shared by the reader and by the workshop (`modules/missions/editor_drawers.js`), which keeps the other entries as
  they are.
- `OBJECT_KINDS` is the one closed list of kinds (exported; to extend it, add a word there). A kind the list does not
  know is read `''`: the object is still played. `refill` (19 Nov 2026, the user's request for the fire missions) is the retardant
  station of an aerodrome's loading area: an object that **never moves** — a `motion`, a `route_order`, a `speed_kt` or a
  `course_deg` written on it are not read (`moving` is false, `motion` is null), so a landing on it is judged like a landing on any
  still object (`follows`; `notJudgedYet` is false). The list of aerodromes that offer a refill, and the position it is locked on,
  will come from AeroDB (not written yet): for now the author places the object by hand. A station is **not « found »** (the relay,
  19 Nov 2026, SOG-0521): its `detection_range_nm` is not required (`rangeNm` is null without it; a range written within its bounds is
  read as it is, and the workshop never rewrites it), and a `trigger_object` that names a refill is **not a key** — the gesture alone,
  `keyWhy: 'object'` (neither the reader nor `follows` judges it); a landing, a hover or an overflight on it is read as on any still
  object.
- `passageMin(mission, pointId)` → `{ nm, min }`: the distance (as `routeNm`) and the estimated minutes from the
  departure to a point of part A — distance at the cruise speed, plus the time on task of the points before (the middle
  of a range); `min` is null without a speed; null when the point is not on the route of part A; `'ORIGIN'` is 0.

## 4 bis. What the pilot may see — `pilotView` (SOG-0448, 18 Nov 2026; SOG-0459, 18 Nov 2026)

The workshop's format writes the target, the zones, the points and the objects at the top of the file: shown as they are, the sheet
of the mission, its Detail and the Map would give away the position a closed drawer hides. And the user, 18 Nov 2026 (SOG-0459,
`organisation/SPEC_MISSIONS_TIROIRS.md` § 11.3): **the very existence of the drawers is hidden by default** — nothing says that a
mission goes beyond its first objective: no count, no badge, no title of a closed drawer. **One rule, written once**, in the
reader: `pilotView(mission, opened, { mine = true })` returns the mission read, **in the same shape**, where

- `drawers` holds the **open drawers only**, whole, in the order of the file, with their `rank`; **a closed drawer is not there at
  all** — no stub, no title, no key said in plain words; a mission whose drawers are all closed has `drawers: []`;
- `drawersRefused` is `0` (a count of the parts left out would say there were some);
- a place, a zone, a rendezvous or the target is kept **only if it is cited** — by the visible part (its route `routeOrder`, the
  centre of one of its maps) or by a drawer that is OPEN (its zone, the point of its key, its required stops, its onward route);
- the passage zone of a closed drawer is also kept when the file writes **`zone_shown: true`** (the boolean; absent, « true » as a
  text, 1 or false: hidden) — kept in `zones` as an ordinary zone, nothing tying it to the drawer;
- the route text of the vertical profile (`vertical_profile.route`, from which the Map draws its route tokens) and its resolved points
  (`vertical_profile.route_points`) are read by `readMission` as `profileRoute` (a text of 2 000 signs at most) and `profilePoints`
  (`[{ id, name, lat, lon, alt_ft }]`, 200 at most: `id` is the written `id`, else the `name`, as written; `name` the name or `''`;
  `alt_ft` the altitude to reach at the point, a number from 0 to 60 000, else `null`), and **filtered by `pilotView`**: a token (cut
  at « / », so « PT8/3000 » leaves whole; compared as an identifier) or a point that names a place the view does not keep — a place
  only a closed drawer cites, by its identifier or its name — is not there. A name in SEVERAL words (« Port Alpha ») is looked for
  in the text BEFORE it is cut at the blanks, case and repeated blanks ignored, only between blanks, commas, semicolons or the ends
  of the text (« Seaport Alpha » is not « Port Alpha »), with its « /level » if it has one; the name of a place that is kept is
  never eaten by a hidden shorter one (« Port » hidden, « Port Bravo » visible). A level, a key word, `ORIGIN` and `DESTINATION`
  stay; with the drawer open, the token comes back. A screen that draws the route reads these two fields of the view, never
  `vertical_profile` of the document;
- `opened` is the letters of the open drawers of MY mission, a bounded input: only the letters of `DRAWER_IDS` count; `mine: false`
  (a mission one browses) gives the visible part alone, whatever `opened` says; **`mine` is read strictly** (the Security session,
  18 Nov): without options, or without `mine`, the mission is mine — the default —, but a `mine` that is not exactly `true` (the text
  « false », 0, null) or options that are not an object mean « not mine »: a closed failure, no drawer is held open;
- **a mission without a drawer has no secret**: it is returned as it is (the V2 missions are shown as before) — only a count of
  refused parts, if any, is returned as 0;
- `pilot: { mine, opened }` is added — **no count** of what is hidden.

Identifiers are compared as the reader reads them (trimmed, upper case; `TARGET` names the target). The mission read is never
modified. **For display only**: the device that follows the keys in flight, and the workshop, read the whole mission
(`readMission`) — the workshop itself opens an existing mission VEILED (SOG-0459, part B: it shows what `pilotView` keeps with no
drawer open, until the author chooses « Dévoiler la mission complète »; `modules/missions/EDITOR.md` § 7 septvicies). **The limit, said**: the file stays readable by whoever opens it, and the V2 shows everything — it is a secret of
the screen, not a protection. Who goes through it: the sheet and the Detail of a mission (Features SOG), the Map (BUGS SOG), the
search index, the read-only map of the mission (`modules/missions/mission_map.js`), with the open drawers published on the device
by « Affectation » — none writes a rule of its own. Bench: `frame/lib/test/mission.html` (noreg N1); noreg N103, N113.

## 4 ter. The map of the mission — `mission_map` (SOG-0456, 18 Nov 2026)

The author chooses, in the workshop, how the map of HIS mission opens — in the workshop, in the Brief and in the reader:

```yaml
mission_map:
  base: relief      # « fast » (the default) or « relief » — the topographic background
  airspaces: true   # the layer « Espaces »: the R, D and P zones and the RTBA of the view
```

- **Two closed values and a boolean, nothing else.** The reader gives `mapLook: { base: 'fast' | 'relief', airspaces: bool }`
  (`mapLook(v)`, exported): `base` is « relief » only when the file writes exactly `relief`; `airspaces` is true only for the
  boolean `true`. An absent key, another word, another case, another type (a list, a number, a text) read « fast », layer off.
  **Nothing else comes out of the key**: no address, no style, no name of a host — the backgrounds are those of the map base.
- The workshop writes the key only when the author's choice differs from what the file says (`ED.withMapLook`), with these two
  fields and no other.
- It is a wish of display, never a secret and never a rule of the game: the pilot changes the background and the layer on his
  device, for the sitting. Bench: noreg N110 (the key), N111 (the block in read only).

## 4 quater. The model of the mission — `mission_model` (lot « modèles de mission », 18 Nov 2026)

The workshop remembers which model of the catalogue (or which personal model) a mission was built from, and which places that model
posed — what « Changer de modèle » needs to say what it replaces:

```yaml
mission_model:
  id: search-glacier      # the model: an identifier of the closed form ^[a-z0-9-]{1,40}$
  placed: [ZONE-1, OBJ-1] # the places the model posed (20 at most), by their identifier in this mission
```

- **Read by the workshop only** (`modelOf` of `modules/missions/catalog.js`): an identifier without its form, `placed` that is not a
  list or holds more than 20 entries, a key that is not an object → **no model** (the line says « Modèle : aucun »); an entry of
  `placed` that is not the identifier of a place of the mission (renamed, removed) is simply ignored — that place is then the
  author's. The reader of the pilot (`frame/lib/mission.js`) does not read the key: it changes nothing in the game.
- **Written by the workshop** (`withModel`) when a model is taken in the sitting, with these two fields and no other; « Enregistrer »
  without a model taken writes nothing new (the key of the file is kept as it is).
- **What « Changer de modèle » replaces**: every drawer, and the places of `placed` that are still « to place » (no position); it
  KEEPS the places of `placed` the author has placed since, the places of the author, the Cadre, the Teams, the Story, the Risks and
  the Timeline. A model never writes a position: its places are written with a null centre, « to place » (the form of the V2).
  Bench: `modules/missions/test/catalog.html`; noreg N140, N141.

## 4 quinquies. The 1.1 conditions, as the workshop writes them (SOG-0500, 18 Nov 2026)

The V3 workshop (`modules/missions/editor_drawers.js`) writes the conditions of the user's workshop 1.1 in **the exact form the
reader reads** (`holdRule` of `frame/lib/mission.js`), with the reader's own bounds (`HOLD_BOUNDS`, exported: one table, read by
both). Each written drawer is read back by `readMission` in the noreg (N151): write → read → the same rule.

```yaml
phases:
  - id: B
    trigger_condition:             # a hover: over a point, OR following an object of the mission (never both)
      kind: hover
      object: OBJ-1                #    or  point: PT1  (a place of the mission, ORIGIN or DESTINATION)
      radius_m: 5                  #    0.1 to 10 000
      duration_sec: 60             #    1 to 3 600
      max_gap_sec: 10              #    0.1 to 60: the longest gap between two fixes before the count starts again
      speed_tolerance_kt: 2        #    0 to 100
      height_min_ft: 10            #    0 to 60 000, not above height_max_ft; HEIGHTS above the ground (AGL), see below
      height_max_ft: 100
    fallback_delay_min: 30
  - id: C
    trigger_condition:             # a landing: the same, with a maximum speed and no height
      kind: landing
      point: DESTINATION
      # radius_m: no longer read (SOG-0507): a landing is judged by tiers, or at 1 NM of a field of the route
      duration_sec: 10
      max_gap_sec: 10
      speed_max_kt: 3              #    0 to 50 (the reader takes 3 when absent; the workshop always writes it)
  - id: D
    trigger_condition:             # an overflight: a radius in NM, two heights, the pilot's confirmation
      kind: overflight
      object: OBJ-1
      radius_nm: 0.5               #    0.001 to 100
      height_min_ft: 100           #    HEIGHTS above the ground (AGL), like the hover's
      height_max_ft: 2000
      require_confirmation: true
```

- **What the workshop writes**: only what the author changed (the rule of `with…`, audit 182); a condition of another kind is
  replaced whole (no field of the old kind is left); a number out of the reader's bounds is never written nor clamped; a point and an
  object are never written together. Other keys of the condition (`label`, `confirmation`, a key it does not know) stay as written.
- **The user's tolerances** (19 Nov 2026, SOG-0507; `modules/missions/drawers.js`: `TRANSIT_NM`, `AD_NM`, `PRECISION`) PRIME over
  the file: `radius_m` of a landing is **no longer read** (the reader neither requires nor bounds it; a file that carries it keeps
  it as it is, nothing is rewritten without a gesture); a precision landing on a point or an object is judged by TIERS of distance
  to the aimed point — « partiel » 0.5 NM, « réussi » 0.2 NM, « parfait » 0.1 NM, « excellent » 0.05 NM (beyond 0.5 NM: missed); a
  landing on a field of the route (`point`: ORIGIN, DESTINATION) is within the zone at 1 NM, without a tier; the radius of an
  arrival (`radius_nm`) is **replaced by 1 NM** and a required stop (`required_points`) is passed within **2 NM**. A hover, an
  overflight, a zone and an object keep the radius of the author. The workshop writes none of the replaced radii.
- **A landing as « Affectation » will judge it** (18 Nov 2026): a point OR a fixed object, `speed_max_kt`,
  `duration_sec`, `max_gap_sec` — not shorter than the period of a fix of the flight (`FIX_PERIOD_SEC` of `modules/missions/drawers.js`
  once published; until then the reader's bound) — and no `confirmation`. The workshop proposes 10 s and a gap of 10 s.
- **« À compléter »**: a rule the reader would refuse says what it misses (`condIncomplete`: the point or the object, a number out of
  its bounds, a minimum height above the maximum, a confirmation that is not a word).

**A sequence, a message between crews** (SOG-0500 (b)):

```yaml
phases:
  - id: B
    trigger_condition:
      kind: sequence               # 1 to 10 steps (DRAWER_BOUNDS.steps), in order, each a rule of the form above
      steps:
        - { kind: hover, object: OBJ-1, radius_m: 5, duration_sec: 60, max_gap_sec: 10, speed_tolerance_kt: 2,
            height_min_ft: 10, height_max_ft: 100, label: Dépose, confirmation: deploy }
        - { kind: landing, point: DESTINATION, radius_m: 5, duration_sec: 10, max_gap_sec: 10, speed_max_kt: 3, label: Poser }
    emit_event: { id: EV-B, to: [ALPHA] }   # the message this drawer sends when it opens: a word, 1 to 16 recipients (words)
  - id: C
    trigger_condition: { kind: event, event: EV-B }   # opens on that message
```

- A step is a hover, a landing or an overflight — never a sequence; `label` names it, `confirmation` (a word, `[a-z][a-z0-9_]`, 24
  signs) is the gesture the pilot confirms (none for a landing). The workshop never writes an eleventh step.
- A step changed keeps the other keys of ITS step; a step whose kind changes is written whole.
- `event` and every recipient are words (`EVENT_ID`: `[A-Za-z0-9][A-Za-z0-9_.-]`, 80 signs): a text that is not one is never
  written, and « À compléter » says it (`condIncomplete` with `event`; `emitIncomplete` for a message sent without an identifier or
  a recipient, which the reader does not read).
- A sequence, a message awaited or a key the workshop cannot represent (a nested sequence, a step that is not an object, more than
  ten steps, an event that is not a bare word) stays `kept`, as it is.

**The bricks of the catalogue** (SOG-0500 (d)): the 32 bricks of these conditions in `modules/missions/catalog.yaml` carry the numbers
of their rule under `params`, with the same names and the same bounds (`radius_m`, `duration_sec`, …, `steps` for a sequence); a
brick never carries a message identifier, nor a position — the drawer born of it follows the first object of the mission, else the
target, else the arrival, and « À compléter » asks for the identifier of a message. Since SOG-0521 a brick MAY create places « to
place » (`places`, four at most, read like those of a model: a kind and a name, never a position; `place` cites one of them): the
FIRE brick `fire-refill` (« Ravitaillement en retardant ») creates its station — an object of the kind `refill`, written without a
position, a range or a confirmation — and keys its drawer on it (`kind: refill`, 300 s); it is offered, as soon as the flight
judges its key (SOG-0521: it does).

**What the flight judges, and what the workshop offers** (SOG-0500 (c)): the flight judges a key when `follows(key)` of
`modules/missions/drawers.js` (« Affectation ») says so — today a zone the pilot crosses himself (no `actor`), a fixed object, an
arrival without a following (`escortMinSec` 0) —, and always the pilot's gesture and the hour (no position needed). The workshop
offers under « ＋ Tiroir » only the kinds the flight judges: for each kind it writes a drawer with its own defaults, reads it with
`readMission` and asks `follows` — no list of its own; of the 1.1 conditions, the landing, the overflight, the hover and the sequence of steps today. The reader's `notJudgedYet(key)` (what the
pilot's screen says) must stay `!(hand || time || follows(key))` for every kind of key: noreg N155 checks it, and will turn red the
day `follows` judges a kind (the landing, then the overflight, then the hover, then the sequence, did) that `notJudgedYet` still calls not judged.

## 4 sexies. A named place of the base (SOG-0506, 19 Nov 2026)

When the author chooses or types a point of the aeronautical base (an aerodrome, a helistation, a beacon, a network point, a reporting point), the
workshop writes it in the form of before, **with its complete position**:

```yaml
origin: { name: XTST TEST (XTST), icao: XTST, lat: 44.55, lon: 1.85 }   # typed in Départ: the position of the base, written since SOG-0506
turning_points:
  - { id: PT3, name: XTST, lat: 44.55, lon: 1.85 }                      # the name is the code, the position is the base's (SOG-0495)
```

- **No new key.** The workshop reads the source of a place from these fields: the name equal to a code (a turning point, a target, a rendezvous) or the
  code of the terrain (`icao`, or the code at the end of the name), AND the position equal to the one the base gives to that code. Such a place is locked
  in the workshop (its position is not typed nor dragged); the name changed, it is a free point with the same position. A reader that does not know this
  rule reads an ordinary place.
- An origin or a destination written without a position (the workshop before SOG-0506, a hand-written file) is read as before (`missionFlight` gives
  `depAt: null`, the frame resolves the terrain by its `icao`); the workshop draws its route through the position of the base without rewriting the file.
- **Never a position of a local source** (Sécurisation, SOG-0153 / Q-0061): a place of the base that comes from X-Plane, Eurocontrol, Little Navmap or a
  record marked `local` gives the workshop its code only — its position is never written in a mission file (the place stays « à placer »).

## 4 septies. The retardant refill — `kind: refill` (SOG-0521, 19 Nov 2026)

The user, 19 Nov 2026, for the fire missions: « ce n'est pas juste un poser, c'est atterrir, se placer contre l'objet, faire un refill
(mini 5mn), repartir » and « il faut orienter la bestiole dans le bon sens ». The station is an object of the kind `refill` (§ 4: still by
nature), placed on the loading position of the aerodrome; the drawer opens when the pilot has landed against it, stayed, and left again:

```yaml
objects:
  - { id: OBJ-1, kind: refill, name: Station de retardant, lat: 44.6, lon: 1.4 }   # no detection range needed: a station is not « found »
phases:
  - id: B
    trigger_condition:
      kind: refill                 # a word of its own: « refuel » would read as the air-to-air refuelling of the AAR family
      object: OBJ-1                # a STATION only: an object of the kind refill, placed (never a point)
      duration_sec: 300            # optional, 1 to 3 600 — the minimum time against the station; 300 when absent
      heading_deg: 270             # optional, 0 to 359 — the heading to stand at; absent: no heading required
      # radius_m: 15               # optional, 1 to 200 — the distance to the station; REFILL_RULE.radiusM (15) when absent
      # heading_tol_deg: 15        # optional, 1 to 90 — the tolerance on the heading; REFILL_RULE.headingTolDeg (15) when absent
      # max_gap_sec: 10            # optional, 5 (one fix period) to 60 — the longest gap between two fixes; 10 when absent
      # speed_max_kt: 3            # optional, 0 to 50 — « stopped »: the tolerance of a landing (HOLD_BOUNDS); 3 when absent
      # require_departure: true    # optional, true by default — leave again once refilled
    fallback_delay_min: 60
```

- **The rule**: land, stop within `radius_m` of the station, ground speed under `speed_max_kt`, at `heading_deg` ± `heading_tol_deg`
  when a heading is written, stay `duration_sec` without a gap longer than `max_gap_sec` between two fixes, then leave
  (`require_departure`).
- **The parameters are ONE table of the reader**, `REFILL_RULE` (exported, frozen; read by the reader and by the workshop, never
  copied): R = 15 m in 1 to 200, a heading tolerance of ± 15° in 1 to 90, a heading in 0 to 359, 300 s and 10 s by default — « plus strict »,
  the user's answer to Q-0121 (the bounds are unchanged). The duration and the gap have the bounds of the holds (`HOLD_BOUNDS`), the gap never under the period
  of a fix (`FIX_PERIOD_SEC`, 5 s).
- **The reader gives** `{ kind: 'condition', condition: 'refill', rule, fallbackMin }`, `rule` being `{ kind: 'refill', label, point:
  null, at: null, object: { id, kind: 'refill', name, lat, lon, moving: false }, radiusM, durationSec, maxGapSec, speedMaxKt,
  headingDeg | null, headingTolDeg, departure, confirmation: '', confirm: false }` — every absent number replaced by its parameter.
- **Unreadable** (the gesture alone, `keyWhy: 'condition'`, `condition: 'refill'`): a `point`, an object of another kind, a station
  « to place » or absent, a number written out of its bounds (never clamped), a heading that is not a number. A refill is **never a
  step of a sequence** (the sequence is then unreadable).
- **Judged in flight** (SOG-0521, Affectation's `refillSpec`; the reader's `conditionJudged` writes the same rule, noreg N155 and N182 keep the
  two in agreement): `notJudgedYet` is false and `follows` (`modules/missions/drawers.js`) true when the key is a refill whose rule has a STATION that
  does not move, at a readable position (`rule.object`, never `rule.at`), no confirmation word and no `confirm`, a radius of `REFILL_RULE.radiusBoundsM`,
  a duration above 0, a gap of one fix period (5 s) at least, a speed of 0 at least, a tolerance of `REFILL_RULE.headingTolBoundsDeg` and a heading absent
  (or null) or of `REFILL_RULE.headingBoundsDeg`; otherwise `notJudgedYet` is true and the drawer opens by the gesture or at its fallback hour.
- **What the workshop writes** (`modules/missions/editor_drawers.js`, `RULED`): the station, `duration_sec` (typed in minutes) and
  `heading_deg` when typed, `require_departure: true` for a new rule; never a point; `radius_m`, `max_gap_sec`, `heading_tol_deg` and
  `speed_max_kt` only when the file already writes them (kept as they are unless changed) — absent, the reader takes `REFILL_RULE`.
- **The pilot's view**: a closed refill drawer leaves nothing (§ 4 bis); open, it is there whole, its station resolved.
  Bench: `frame/lib/test/mission.html` (noreg N1); noreg N182.

## 4 octies. The sequence — the keys of an event (SOG-0620, 26 Nov 2026)

One sequence for the author: the **events** of `timeline.events` and the **drawers** of `phases`, sorted by time in the workshop (« Déroulé »,
`modules/missions/maquette/deroule.html`); at an equal or absent time, in the order of the itinerary that the reader reads (`frame/lib/mission.js`,
`route.order`: written, profile or deduced, the route changed in the session included), a line whose place is not on it after the others, then the
order of the file (SOG-0712). An event is *planned in the brief* — a time counted from a **reference** (« repère »), a tolerance —
and *observed* on its place, without any gesture; a drawer stays hidden until its key plays. The file keeps both lists where they are: the keys
below are **optional keys of `timeline.events[i]`**, ignored by the V2 (which keeps reading `at`, `place`, `text`, all three still written).

| key | what | bounds |
|---|---|---|
| `id` | the event's name, cited by the others | `^EV-\d{1,3}$` |
| `title` | its short name (the line of the sequence) | ≤ 120 characters |
| `text` | the instruction (a title alone is mirrored here, for the V2) | ≤ 500 characters |
| `teams` | the teams concerned: letters of the teams, in file order; **empty or absent = all** | letters `A` to `Y` |
| `ref` | the reference of the time: `takeoff`, `order` (the receipt of the order), `point:<place id>`, `event:<EV-n>`, `drawer:<letter>`; **absent = `takeoff`** | — |
| `offset_min` | minutes from the reference (negative: before it) | −240 to 1 440 |
| `tol_early_min`, `tol_late_min` | the tolerance before and after the planned time | 0 to 240 |
| `imposed` | the time does not shift, even if its reference is held late | boolean |

Beside the events: `timeline.order_offset_min` (−1 440 to 0), the planned receipt of the order, in minutes from the **planned** take-off. The
workshop writes it from the field « Ordre reçu : n min avant le décollage » of the Cadre (−n; erased when the field is emptied); while it is
absent an event with `ref: order` has no planned time, and « À compléter » says « l'heure de réception de l'ordre ».
A drawer (`phases[i]`) gains `teams` (the same letters) and keeps its letter as its id (`drawer:B`).

```yaml
timeline:
  order_offset_min: -8                  # the order is read 8 minutes before the planned take-off
  events:
    - { id: EV-1, title: Rendez-vous au point ROMEO, text: "Blue : orbite gauche ; Red : orbite droite", place: ROMEO,
        teams: [A, B], ref: takeoff, offset_min: 45, tol_early_min: 10, tol_late_min: 10, at: H+45 }
    - { id: EV-2, title: "Blue : silence radio", teams: [A], ref: "event:EV-1", offset_min: 10, tol_early_min: 2, tol_late_min: 2,
        at: EV-1+10 }
    - { id: EV-3, title: "Red : largage sur la zone SIERRA", place: SIERRA, teams: [B], ref: "event:EV-1", offset_min: 12, imposed: true,
        at: EV-1+12 }
    - { id: EV-4, title: Retour groupé à la base, place: XTST, ref: "drawer:B", offset_min: 20, tol_early_min: 5, tol_late_min: 5, at: B+20 }
```

- **`at` is a mirror.** The workshop writes it with every event it touches (`H+45`, `H-15`, `H`, `EV-1+10`, `B+20`, `ORDER-5`,
  `<place id>+10`) so that the V2 still prints a readable time; the reader of the suite reads the keys above, never `at`, when `offset_min` is
  there.
- **A V2 event** (`at: H+30mn` alone) is read as the take-off + 30 minutes when it can be (shown « H+30 »); a time that is not of that form is
  read as « old » (`legacy`): shown as written, planned at no time (last in the sequence). **It is not rewritten until it is edited** — a
  file that is only opened and saved keeps the same keys and values; the first edit gives it its `id` and its `offset_min`, and its `at` stays
  as the file wrote it (« H+40mn ») while its reference and offset are the ones read from it — the mirror replaces it only when the time changes.
- **How the workshop names a reference**: never by an event's identifier — another event by the NAME of its place when it has one, else by its
  title cut at fourteen signs (« Rendez-vous a… »); a drawer by its rank (« T2 »); a point by its name; the order as « ordre ».
- **An event that became a drawer** (the switch « Annoncé au brief » ⇄ « Caché jusqu'à un stimulus » of the workshop): the drawer keeps the event's
  name in the optional key `phases[i].event_id` (`^EV-\d{1,3}$`); `title`, `message` (the event's instruction) and `teams` came over,
  `fallback_delay_min` is the planned minutes plus the late tolerance (absent when the planned time is unknown), the key is a passage through the
  event's place (a zone, an object, the arrival, or `trigger_point` with no delay) or the pilot's gesture alone; the `ref: event:<EV-n>` of its
  dependents became `ref: drawer:<letter>` (their `at` mirror rewritten). The reader ignores `event_id`; only a drawer that has it can be switched
  back (the event returns under that name, or a free EV-n). A drawer without it is never offered the switch.
- **An event under a drawer** (`ref: drawer:<letter>`) is hidden with it: the pilot sees it once the drawer is read; the workshop sorts it right
  under its drawer.
- **Cycles and dead references**: an event never proposes itself or one of its dependents as reference; a reference to an unknown event, drawer
  or place, or a cycle written by hand, gives an event planned at no time (the reader never loops). Removing an event in the workshop gives
  its dependents the take-off as reference, at the time they had; renaming a place renames `point:<id>`, removing it drops `ref` and
  `offset_min` (the `at` mirror stays).
- **Who reads what**: the reader (`frame/lib/mission.js`: `readEvents`, `plannedMin`, `eventDependents`) is V3 Frame's; the workshop
  (`editor_flow.js`, `editor_flow_view.js`) only calls it and writes the keys; every key is bounded and untrusted (§ 5).

## 5. An untrusted file

Any pilot can write a mission file. Texts are cut (title 120, `trigger` 200, message 2 000, briefing 20 000 signs); a
route is read up to 60 ids, `required_points` up to 20, `zones` up to 40 and `objects` up to 60 entries; an id is looked
up among the mission's own points only (never `constructor`); a value that is not a list where a list is expected
(`zones: 7`) is read as nothing and no longer fails the whole reading.

**The invisible format characters are removed from every text read** (`visible(v)`, exported; Security review of 18 Nov 2026): a
title, a message or a briefing must not read otherwise than it is written. Removed: U+061C, U+200B, U+200E, U+200F, U+202A to
U+202E, U+2060 to U+2064, U+2066 to U+206F, U+FFF9 to U+FFFB, U+FEFF. Kept on purpose: U+200C and U+200D (scripts and emoji need
them) and U+202F (the narrow no-break space of French typography). An identifier is compared after the same removal. The workshop
(`modules/missions/editor_drawers.js`) uses the same function for what it shows and writes.

**A number out of its bounds is never clamped** — a zone shrunk to fit would be another zone. The key is said
unreadable and the drawer opens by hand:

| value | bounds |
|---|---|
| latitude, longitude | ±90, ±180 |
| `radius_km` | above 0, up to 500 |
| polygon | 3 to 100 vertices, each with a position |
| `detection_range_nm`, `radius_nm` | above 0, up to 100 |
| `speed_max_kt` | 0 to 1 000 |
| `escort_min_sec` | 0 to 3 600 |
| `trigger_delay_min` | 0 to 1 440 |

The 1.1 rules: `radius_m` of a hover 0.1 to 10 000 (of a landing: not read), `duration_sec` 1 to 3 600, `max_gap_sec` 0.1 to 60, `speed_max_kt` of a landing 0 to
50 (3 when absent), `speed_tolerance_kt` 0 to 100, `height_min_ft` ≤ `height_max_ft` within 0 to 60 000, `radius_nm` of an
overflight 0.001 to 100; a point AND an object, or neither, is unreadable; a sequence has 1 to 10 steps, never nested; the
id of an event and a recipient are short words (80 signs, `[A-Za-z0-9_.-]`). A refill (§ 4 septies): `radius_m` 1 to 200, `duration_sec`
1 to 3 600, `max_gap_sec` 5 to 60, `speed_max_kt` 0 to 50, `heading_deg` 0 to 359, `heading_tol_deg` 1 to 90, a station only.

**What `to` holds is not decided yet** (the ergonomist decides on Thursday: a call sign, a role or « all »). Until then the workshop writes only
`emit_event: { id, to: [all] }` (« all » passes `EVENT_ID`) and its sheet offers no field for the recipients. A file that already carries other
recipients KEEPS them as written (nothing is rewritten unless the author touches the message); the screen says them, without a way to add.

**`height_min_ft` and `height_max_ft` (a hover, an overflight) are HEIGHTS above the ground (AGL), not altitudes above sea level.** The flight
judges them only with the simulator, in agreement with « Affectation ». The workshop says so in the label of the two fields of a drawer's sheet
(« Hauteur minimale (ft, sol) »).

An optional value out of its bounds is simply not read (`null`): `ceiling_ft` and `detection_height_ft` (0 to 60 000),
`altitude_ft` (−1 500 to 60 000), `fallback_delay_min` (0 to 1 440); a target whose `speed_kt` (above 0, up to 1 000) or
`course_deg` is out of bounds is read as not moving.

## 5 bis. The mark of an added mission — `author_check` (29 Dec 2026)

`author_check: pending`, at the top level: the mission was read by « Ajouter des missions » and its author has not confirmed it yet
(`modules/missions/editor_check.js`). Written by the screen, never by an author or an assistant: a value found in an added text is
replaced. « Tout est vérifié » in the workshop, then « Enregistrer », removes the key. Absent, or any other value: nothing is waiting.
The pilot's screens do not read it.

## 5 ter. The translations and the French they come from — `i18n`, `translated_from` (30 Dec 2026)

`i18n: { en | de | es: { title, summary, detailed_description, objectives, notes, risks, maps, events, tracks } }` holds the same texts in
another language, lists in the order of the French ones, `maps` and `events` by id (the request `PROMPT_GENERATEUR_MISSIONS.md` asks for them).

`translated_from: { <language>: { <text>: "<French>-<translation>" } }`, at the top level: the fingerprints of the French text each
translation comes from and of the translation itself (`modules/missions/sheet_lang.js`; not events nor tracks, which the sheet does not show). Written by « Ajouter des missions », never
by an author or an assistant, and for `en`, `de` and `es` only. Added again, a file keeps the value of a translation that has not changed (it may be late); a translation
written again gets a new one. A fingerprint says that a text changed; it protects nothing.

## 6. Open points

- **Ceiling and heights**: `ceiling_ft` is an altitude above sea level; `detection_height_ft` is a vertical distance to
  the object, which needs the object's `altitude_ft`. « Descend to look » over land wants a height above the ground,
  which the live position does not give yet (asked to the frame, with « on the ground » for the arrival key).
- **The object seen in X-Plane**: a feasibility measure is running; the file needs nothing more for the « logical »
  object (a hidden position, found within range and on the pilot's word).
- Decided on 17 Nov: zones and objects by identifier, at the top (Q-0095); one authoring tool (Q-0096).
- **The workshop's 1.1 contract is still moving** (hold, landing, sequence, overflight, event between crews,
  `coordination`): the reader follows its document of 17 Nov; `coordination` (the other crews' missions kept in one file)
  is not read.

## 7. The V2 and these files

- The V2 editor keeps the new keys (its YAML tree has no schema); its Markdown and its PDF ignore them and print
  `trigger`.
- The V2's `MissionExercise` reads a part as a sealed fold opened at an estimated hour; a part without `trigger_point`
  has none (« H+? »).
- Measured on 17 Nov 2026, read-only, on the missions of the user's workstation (112 files read): none carries `phases`
  yet; every one reads exactly as before this reader.
