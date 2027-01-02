# cpco — integration

How the other modules and the frame meet the Coordination module. The rules are in [SPEC.md](SPEC.md); the decisions in
[DECISIONS.md](DECISIONS.md).

## 1. Files

| File | Role |
| --- | --- |
| `meta.js` | id `cpco`, application `company`, level 2, title, files, reads, writes, `titleOf` |
| `module.js` | mount / unmount; the four tabs « Mes disponibilités », « Semaine », « À affecter » and « Journal »; the views (`?view=`), `dispos` by default |
| `dispos.js` | the pure part: path, bounded reading, categories, operations, ISO weeks (no page, no storage, no network). `layRanges` is THE rule of a slot laid (merged, replaced), for the sheet and the strip; `giveBack` undoes it |
| `dispos_view.js` | the view « Mes disponibilités » |
| `strip.js` | the pure part of the strip (SOG-1017): `draggedRanges(gesture, to, mon)`, from the mouse to the slots; `partsOf`, the pieces of a slot by day |
| `strip_view.js` | the strip itself: `createStrip(el, host)` → `{ wide, html, clicked, start, stop }`, its palette and its pointer; writes nothing, hands the slots to `dispos_view.js` |
| `gesture.js` | one gesture of this view written on the week as it is: read, change, conditional write (`put` with `expect: { text }`, needs the frame's 9293e95fbe), again when refused |
| `free.js` | « libre » on a given day, the CONTRACT with « Affecter » of Missions: `weekFilesFor`, `freeOn`, `declaredOn`; imports `dispos.js` and `OCCUPY_MS` of `../missions/assigned.js` |
| `week.js` | the pure part of the « Semaine »: files of a week, assignments of the week, day, rank, free, pieces of a day, hours, chips; L4b: `missionChoices`, `assignHref` |
| `week_view.js` | the view « Semaine »; its only write is a flight moved (`move_view.js`) |
| `day.js` | the pure part of one day hour by hour (SOG-1018): `itemsOf(doc, week)`, the assignments in the form the rule of the drafts judges; `daysOf(…)`, the flights and what is left to settle of the seven days; `dayText`, `dayOfText`, the day in an address (`#cpco?view=week&day=2026-12-23`) |
| `day_view.js` | its pieces of page, laid by `week_view.js`: `createDayView({ t, dayLong })` → `{ desk, phone, count, order, copyHtml }`; `order(days)`, the flight orders as text (SOG-1035), copied through `frame/lib/clipboard.js` |
| `move.js` | the pure part of a flight moved within the day (SOG-1037): `grab`, what moves with it or null; `aimed`, the quarters and the bounds; `choices`, `toggled`, the boxes; `movedDoc`, the index it would give, judged by `day.js`; `entriesOf`, what `saveMoves` takes; `namesOf`, `laid`, `late` |
| `move_view.js` | the gesture and its bar: `createMove(el, host)` → `{ start, stop, view, clicked, leave }`; `day_view.js` draws what `view(day)` says. It writes through `saveMoves` of `../missions/assign_drafts.js`, nothing else |
| `week_read.js` | `loadWeek(data, week)` → `{ cats, config, models, index, unread }`; `weekDocs(data, asked)` → `weekOf(tri, week)`, the files the rule of the drafts asks for; `readDocs(data, week)` → `{ docs, unread }` (`unread`: the pilots whose file is there and cannot be read; said by `register.js` `unreadHtml` with `UNREAD_STYLE`, the same block on every screen): the files of one week of the airline, for the « Semaine » and for « À affecter » when it comes from a slot |
| `together.js` | the pure part of « Libres ensemble »: `slotsOfWeek`, `crewOf`, the slot in an address (`slotText`, `slotOf`, `slotAt`), the threshold (`minOf`) |
| `together_view.js` | its pieces of page, laid by `week_view.js` and `todo_view.js` |
| `possible.js` | the pure part of « Missions possibles sur cette plage » (SOG-1025): `possibleOn({ slot, models, occupied, cats, register, index, fleet, flown, now })` → `{ at, yes, no, training }`, null when the index cannot be read |
| `possible_read.js` | what it reads besides the Week: `loadFleet(ctx)` (the fleet of the current airline, `{ cached: true }`, and `sameTypeBy` of Missions on the catalogue of AeroDB), `loadFlown(data)` (`heldDocs('cr/reports/')`, null unless every report is held). No write, nothing raises |
| `possible_view.js` | its fold: `createPossible(el, { ctx, t, lang, week, words, redraw })` → `{ start, stop, opened, html, act }`, laid by `week_view.js` under an open slot |
| `drafts.js` | the pure part of « Brouillons » (SOG-1016): `factsOf` (THE rule: taken, free, without a ferry pilot; for a draft and for a saved line), `judgeOf` (the same, in words, for a draft before it is saved), `unreadOf` (the pilots whose hours could not be read), `weeksOf`, `inOrder` |
| `drafts_view.js` | the list of « À affecter » (`createDrafts`) and the line of an opened slot (`lineHtml`) |
| `register.js` | the register of the missions read once for the « Semaine » and « À affecter »: `REGISTRY`, `loadRegister(data)` |
| `todo.js` | the pure part of « À affecter »: `unassignedOf(register, index, now)`, null when the index cannot be read; `assignFormHref(m, now)`; `orderedMissions(register, index, now)`, the whole register in the order of the list of the « Semaine » |
| `todo_view.js` | the view « À affecter » (read only) |
| `journal.js` | the pure part of the « Journal »: `journalOf(doc)`, the last action of each line of `missions/affectations.json`, the most recent first; `PAGE` |
| `journal_view.js` | the view « Journal » (read only); its list (`STYLE`) and the words of a date (`dateWords`) serve « À affecter » too |
| `help/<lang>.md` | the help chapter in fr, en, de and es, one paragraph per tab; the « ? » leads to `cpco-<view>` (`ctx.helpAnchor`, case N363). `frame/help/company.<lang>.md` carries it as soon as the frame has the entry (§ 3) and `build_help.py` is run |
| `test/dispos.html` | the bench of `dispos.js` (case N316) |
| `test/strip.html` | the bench of `strip.js` (case N435); the gestures on the screen are cases N433 (each gesture, its note, « Annuler ») and N434 (given up, clicks, sheet, phone) |
| `test/gesture.html` | the bench of `gesture.js` (case N368); the screen is cases N365 to N367 |
| `test/free.html` | the bench of `free.js`, the contract (case N320) |
| `test/day.html` | the bench of `day.js` (case N436); the screen is cases N437 (wide, four languages), N438 (gestures, address, flights gone), N439 (phone), N440 (unreadable or hostile files), and N442 to N444 (the flight orders copied) |
| `test/move.html` | the bench of `move.js` (case N451); the screen is cases N445 (the gesture), N446 (the bar, saving), N447 (the boxes), N448 (dropped), N449 (refused), N450 (what cannot be dragged) |
| `test/week.html` | the bench of `week.js` (case N318); the screen is case N319 |
| `test/together.html` | the bench of `together.js` (case N420); the screen is case N418 (390 and 1280, four languages), the gestures N419 |
| `test/possible.html` | the bench of `possible.js` (case N466); the screen is case N467 (390 and 1440, four languages) |
| `test/drafts.html` | the bench of `drafts.js` (case N421); the list is case N422 (390 and 1280, four languages), its gestures N423, the line of the Semaine N424 |
| `test/week_assign.html` | the bench of « Affecter depuis la Semaine » (L4b, case N370); the screen is cases N371 and N372 |
| `test/todo.html` | the bench of `todo.js` (case N369); the screen is cases N373 (390 and 1280, four languages) and N376 (live, the form, unreadable files) |
| `test/journal.html` | the bench of `journal.js` (case N360); the screen is cases N361 (390 and 1280) and N362 (four languages, a hostile file, the pages) |

## 2. Data

- Reads `disponibilites/` (this pilot's weeks; every pilot's file of the week shown for the « Semaine », listed by `data.list`) and
  `config/disponibilites.json` (the airline's categories, never written).
- Reads `missions/affectations.json` (the index of the assignments, written by Missions; merge `keyed:assignments:mission+pilot+role`)
  for the « Semaine », « À affecter » and the « Journal », never written. Each line goes through `lineOf` of `modules/missions/assigned.js`, imported as it is (the
  precedent: `modules/maps/pilot.js` imports `../missions/drawers.js`); `meta.files` lists it for I26. A change of the form of a line
  is Missions' business: the « Semaine » follows `lineOf`.
- The occupations of the « Semaine » come from `occupationsOf(index, { from, to })` of `modules/missions/assigned.js` (Création,
  874e70f802: `{ TRI: [{ from, to, kind, mission, takeoff, ferryAt?, readyAt?, endAt?, route?, label }] }`). WIRED: `week.js`
  imports it with `lineOf` and calls it as it is, `occupationsOf(index, { from: Monday, to: Monday + 7 days })`, the week shown. `week.js` groups the entries of one mission in ONE chip per (pilot, mission); `free.js` reads every entry as
  it is.
- Reads `missions/mission_registry.yaml` (« À affecter »; the « Semaine » at the first « Affecter à une mission… », with a day open hour by hour, or when the week has a withdrawn mission) as Missions reads it (`register.js`, with `loadIndex` for the assignments: read, absent or unreadable): `data.read`, the
  frame's js-yaml with the CORE schema, `shapeOf` (aliases or a huge document: unreadable, said in a floating notification),
  `readRegistry` of `frame/lib/mission.js`, without the organisation's missions, recent series first. Never written.
- Reads `airline/…/fleet.json` and `cr/reports/` for « Missions possibles sur cette plage », when a slot opens and only as this device holds them
  (`possible_read.js`). Both are untrusted: read by `fleetRead` / `fleetState` of Flotte and `crLine` of Missions. Never written.
- Writes `disponibilites/<TRI>/<week>.json` of the device's trigram only, merge `record` (one file per pilot and per week, one writer).
- Reads and writes `device/availability/<TRI>/<week>.json`, policy `cache`: the reasons of this pilot's unavailabilities (SPEC § 3). The
  frame leaves the prefix out of the device backup. No other module reads it.
- Reads and writes `device/availability/together.json`, `{ min }`, same policy: the threshold of « Libres ensemble » on this device.
- The drafts of assignments (SOG-1016): `device/missions/assign_drafts.json`, owned by Missions (`modules/missions/assign_drafts.js`), this
  device only. Coordination reads, removes and saves them through that file alone. `meta.js` therefore declares the WRITE of
  `missions/affectations.json` with the very merge rule of Missions (`keyed:assignments:mission+pilot+role`; another rule would lose a line between two
  devices), the write of the drafts, and the reading of `missions/`: each mission is read again before its drafts are saved.
- `drafts.js` `judgeOf` is a contract with Missions: its sheet calls it for the entry being typed, at the EXIT of a field, so that one rule and one
  text say a conflict in both places. `weekOf(tri, week)` gives null for « no file » and undefined for « not read ».
- Writes `device/availability/<TRI>/<week>.unreadable.json`, same policy: the unreadable text of a week, kept before « Recommencer cette
  semaine à vide » (SPEC § 3).
- `titleOf`: « Disponibilités ABC, semaine 2026-W52 » for a write waiting for the synchronisation.

## 3. The entry in Company

The frame mounts only the modules of its table (`frame/app.js`, `APPS.company.modules` and `tabs`): until the frame adds the line
`{ id: 'cpco', label: ['Coordination', 'Coordination', 'Koordination', 'Coordinación'], icon: 'calendar' }` and its tab, the address
`?app=company#cpco` opens the first module of Company. Case N317 adds the line by the route of `frame/app.js` while the table lacks it.

## 4. For the next lots

`dispos.js` and `week.js` are pure and exported: the assignment (L3) starts from `weekRows` (who is free which day) and the open themes
(`open`) of each category. The link to a mission is `#missions?open=<id>` (`week.js` chipOf).

## 5. « Libre » for Missions (lot L3): `free.js`, a contract

Missions (« Affecter cette mission », `modules/missions/assign_view.js`) imports `modules/cpco/free.js` and nothing else of Coordination;
`free.js` imports `dispos.js` and `OCCUPY_MS` of `../missions/assigned.js`, re-exported (no cycle: `assigned.js` imports nothing of
Coordination). The rule of « libre » exists once there; `week.js` uses it.

- The files to read: `disponibilites/<TRI>/<YYYY>-Wnn.json`, the ISO week of the day and, for the reading at the hour, the week
  before. `weeksToRead(dayMs)` → `[week of the day, week before]` (« YYYY-Wnn », ISO across the year: Monday 4 January 2027 →
  `['2027-W01', '2026-W53']`; `[]` for an unreadable day). `weekFilesFor(paths, week)` → `[{ tri, path }]` for each of them
  from `data.list('disponibilites/')`: one per valid trigram, the path made again from the trigram, 200 at most (`MAX_PILOTS`).
- `freeOn(weeks, dayMs, { occupied, lang, config, at, prev })` → `[{ pilot, covers, pieces: [{ cat, short, label, hours, whole, color }] }]`:
  `weeks` is `{ TRI: document as read }` (each read again by `readWeek`, untrusted); `dayMs` the UTC day (any instant of it);
  `occupied` is `{ TRI: [{ from, to, … }] }`, the OCCUPATIONS of each pilot as intervals [from, to[ in ms (finite numbers, from < to;
  other keys allowed and ignored) — what `occupationsOf(index, { from: day, to: day + 24 h })` of `modules/missions/assigned.js` gives
  (a mission from its take-off to two hours after, a standby from ready to its end, a ferry from its take-off to the take-off of the
  mission), for ANY mission, not only the one shown; untrusted: own keys only, an unreadable interval is ignored, `OCC_MAX` (5 000)
  read per pilot; `lang` 'fr' | 'en' | 'de' | 'es' or 0..3; `config` the document `config/disponibilites.json` as read (optional);
  `at` the instant of the take-off in ms (optional; not a finite number: no hour); `prev` (optional) is `{ TRI: document as read }`
  of the week BEFORE, read again like `weeks` (untrusted, bounded; looked up only for a trigram that has a key in `weeks`). `prev`
  serves the HOUR only: a slot Sunday 22:00Z → Monday 03:00Z is written in two files (`spillOf`, as the V2), and with `prev` a
  take-off on Monday 00:30Z sees it whole (`covers`, and the slot shown « 22–03Z » in place of its Monday piece « 0–3Z »); Sunday
  22–24Z + Monday 0–1:30Z does not cover Monday 00:30Z (one hour left). `prev` never makes a pilot free on the day and adds nothing
  else to the slots of the day.
  The slots of a day: a slot across midnight is ONE slot of the day it starts, whole (« Pour tout 22–01Z » on Tuesday, nothing of
  it on Wednesday); two declared slots of the same category end to end at midnight make one; a slot longer than 24 hours stays cut
  by day. Free (the ergonomist, 23/12, with his measure): in the slots of the day that open a mission theme, an UNCOVERED piece of at
  least `OCCUPY_MS` (two hours, Missions' `assigned.js` number, re-exported by `free.js`); slots end to end add up only when they open at least ONE common theme
  (`sharesTheme(catA, catB, domains)`, exported: « Pour tout » + « Vol exercice » yes, « Vol exercice » + « Ctrl exercice » no) —
  18–22Z free, 18–20Z free, 18–23Z with a standby 19–23Z NOT free. `covers`: [at, at + OCCUPY_MS[ lies whole in such an uncovered
  piece, in REAL time (a take-off on Wednesday 00:30Z is covered by Tuesday's 22–03Z: that pilot is returned, with that slot, even
  if not free on Wednesday; false for all without `at`) — 18–22Z: available at 19:00Z and 20:00Z, not at 21:00Z. The slot that
  covers `at`, when it is not a slot of the day as it is (another day's, or the day before's joined with its piece of the day),
  comes first in `pieces`, in place of the pieces of the day it contains. Those that cover first, then the others; inside each, by the hour of the first slot then
  trigram; 200 at most. `hours` is « 18–22Z » or, for a whole day, « journée » (all day, ganztägig, todo el día). No `busy` any more
  (L4; alpha: no backward compatibility).
- `freeOn` and `declaredOn` never give the reason of an unavailability: a slot of the group `indispo` is `cat: 'indispo'`, « Indisponible »,
  whatever the file says (`readWeek` without `mine`, 29 Dec 2026).
- `declaredOn(weeks, dayMs, tri, { lang, config, prev, at })` → `[{ cat, short, hours, whole }]` (L4b point 3; its reader is
  `pilotStateOn` of `modules/missions/pilot_state.js`, Création): what pilot `tri` DECLARED busy or unavailable on the UTC day — the
  slots of the categories of the groups `occupe` and `indispo`, never `dispo` nor `exercice`. `weeks`, `prev`, `lang`, `config`: as
  `freeOn`, the SAME untrusted reading (`readWeek`, bounds, own keys); `tri` a trigram that is an own key of `weeks`. With `at` (ms,
  inside the day): only the slots that COVER `at` ([start, end[; a whole day covers the whole day), a slot begun the day before
  included (`prev` for the day before in the previous week: Sunday 22–24Z + Monday 0–3Z at Monday 00:30Z → « 22–03Z »). Without `at`,
  or `at` unreadable or outside the day: every slot of the day of those groups (a slot across midnight belongs to the day it starts;
  `prev` adds nothing). `short`: the short word of the closed list, in the language; `hours`: « 8–12Z », « 18:30–22Z », « 22–01Z »,
  or for a whole day Coordination's word (« journée », « all day », « ganztägig », « todo el día ») with `whole` true. By the hour,
  `DECLARED_MAX` (12) at most; a hostile input gives `[]`, never a throw. JKL on holiday Monday → `[{ cat: 'conges', short: 'Congés',
  hours: 'journée', whole: true }]`; DEF « Vol hors cie » 19–23Z: at 10:00Z `[]`, at 20:00Z `[{ cat: 'vol_hors', short: 'Vol hors
  cie', hours: '19–23Z', whole: false }]`; ABC (« Pour tout », `dispo`) `[]`. Nothing of it on the screen of the Semaine yet: it will
  call Création's `pilotStateOn` when it exists.
- A change of this signature or of this form replays case N320 and the cases of « Affecter » (N88, N89, N293).
- The Semaine does NOT call Création's `pilotStateOn` (`modules/missions/pilot_state.js`, which calls `declaredOn` above): the
  ergonomist's (b), 24/12 — one fact, one place; the Semaine already shows the pilot's day, the state sentences are said in the sheet
  of Missions. Nothing of Coordination imports `pilot_state.js`.

## 6. « Affecter depuis la Semaine » (lot L4b): the address for Missions

A pilot FREE on a day has « Affecter à une mission… » in his opened line (phone) and in the side panel (table). The button opens a short
list of the missions of the register (eight at most, a search field, the others counted), those without a pilot first
(`todo.js` orderedMissions), the others with « déjà affectée à {TRI} »; a touched mission is a link to:

    #missions?open=<id>&assign=<TRI>&at=<YYYY-MM-DD>            the day only
    #missions?open=<id>&assign=<TRI>&at=<YYYY-MM-DDTHH:MM:SSZ>  the hour a slot fixes (full ISO UTC)

- `<id>` follows `MISSION_ID` of `frame/lib/mission.js` (`^[A-Z]-\d{3}[A-Z]?$`), `<TRI>` three capitals; each value goes through
  `encodeURIComponent` (so the hour reads `at=2026-12-21T18%3A00%3A00Z`; the frame's `URLSearchParams` gives back
  `2026-12-21T18:00:00Z`). `week.js assignHref(id, tri, day, at)` builds it and gives '' for anything else; `at` is never written in
  another form. Checked to the letter by N370 and N371.
- The reading, Missions' (Création, case N356): `assign` matches `/^[A-Z]{3}$/` after trim and upper case; `at` a full ISO UTC hour
  fills the date AND the hour of the take-off, a day alone (YYYY-MM-DD) the date only, anything else is dropped without a word; an
  unknown mission: the sheet says « introuvable » and the form does not open.
- The hour: the start of an uncovered piece of at least `OCCUPY_MS` in the slots of the day that open a theme (`free.js
  freePiecesOn(pieces, spans, cats)` → `[{ a, b, at }]` by the hour, pieces that overlap made one, `FREE_PIECES_MAX` = 12;
  `firstFreeAt` is the `at` of the first, `isFreeDay` « at least one »; `dayOf(...).slots` adds `hours`, « 8–12Z »); none for a whole
  day (« journée » fixes no hour) — then the day only. ONE piece: the line says its hour. SEVERAL: « Pour PQR, lun. 21 déc. : » and
  one button per piece, the first taken (`aria-pressed`), another moves the `at` of the mission links. Example: ABC « Pour tout
  18–22Z » → `at=2026-12-21T18%3A00%3A00Z`; STU « Vol exercice 20–23:30Z » occupied by X-905A until 21:00Z →
  `at=2026-12-21T21%3A00%3A00Z`; PQR 8–12Z and 18–22Z → 08:00Z, or 18:00Z when « 18–22Z » is touched.

« Affecter… » of « À affecter » (30 Dec 2026) asks no pilot: `#missions?open=<id>&assign=`, and `&at=<the take-off of then>` for a withdrawn mission still to fly (`todo.js`
assignFormHref). `assign` present and empty, without
`at`: Missions opens the form with its usual fields (`assign.js` askedOf, N356; the whole path is N376). Coming from a slot of « Libres ensemble »
(1 Jan 2027, `#cpco?view=todo&slot=2026-12-23T18%3A00%2F2026-12-23T20%3A00`), `&at=` is the start of the slot for every mission, the day alone
for a whole day (`together.js` slotAt): the form then lists first the pilots free at that hour (N419). Nothing changes in Missions.

## 7. The « Journal » (lot L5)

`journal.js` `journalOf(doc)` → `[{ key, pilot, mission, title, role, action ('assigned' | 'withdrawn'), at, by, assignedBy, forPilot,
callsign, type, registration, departure, destination, takeoff, readyAt }]`: one entry per readable line of `missions/affectations.json`
(`LINES_MAX` read), its LAST action — the file keeps the current state of a line, not its history. An assigned line that
carries `assigned_at` (Missions wrote it again without a new assignment, SOG-1020) gives that instant, and no date when it cannot be read, never `updated_at`; a
withdrawn line always gives `updated_at`. `at`, `takeoff`, `readyAt` in ms or
null; `by` the trigram of the device that made the action ('' when it is not a trigram); `assignedBy` on a withdrawn line only. Every line
goes through `lineOf` of `modules/missions/assigned.js` (a copy with a neutral status and « now » at -Infinity, so that a cancelled or
old line is read with the same bounds); `status`, `by`, `assigned_by` are read by `own()` and `triOf`. The most recent first; the same
instant: by mission, the mission line before the ferry, then trigram; an unreadable date last. A change of the form of a line in
`assigned.js` replays N360 to N362.
