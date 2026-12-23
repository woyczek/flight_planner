# cpco — decisions

Memory of the V3 Coordination module: every choice, dated, with its reason. Chat history is never needed.

- **22 Dec 2026 — a module of its own, `modules/cpco/`, in Company** (the user, 22 Dec: « porte en v3 les fonctionnalités d'affectation
  de mission »; the user's answer to Q-0220 on 5 Dec: the availability goes with the CPCO application, not with the Pilot application).
  Lot L1 is the pilot's declaration of the week; the planning and the assignment follow.
- **22 Dec 2026 — the same file and the same form as the V2** (SOG-0826, the fact § 4): every reader of the availability is still the
  V2 Centre and the ODV planning; the schema 3 at the same path costs nothing and keeps them reading.
- **22 Dec 2026 — `background` written again from `ranges`, not kept as read**: the V2 rebuilds its background layer from `background`
  BEFORE `ranges` (`dispos_timeline.js` fromData); a background kept as it was would bring back in the V2 an unavailability removed here.
- **22 Dec 2026 — four languages for every text of the screen** (the ergonomist through the relay, 22 Dec): no line of translation debt.
- **22 Dec 2026 — « {SOG} » of the V2 labels said « SO »**: the V3 has no short name of the airline to put there; the mock-up says « SO ».
- **23 Dec 2026 — the « Semaine » reads every pilot's file of the week, listed by `data.list`, 200 at most**: the V3 has no list of the
  airline's pilots (none in the frame, the settings or the website module), so the pilots shown are those who declared or have a
  mission this week. The bound keeps a hostile repository from making the screen read thousands of files.
- **23 Dec 2026 — the assignments read through Missions' `lineOf`, imported, not copied**: one reader of a line of
  `missions/affectations.json` for the whole suite; the file of Missions is not touched.
- **23 Dec 2026 — a short word on one line, guaranteed by the list, not by the layout** (the ergonomist, retouches of L2b): every short
  word fits in 14 signs (`SHORT_MAX`) in the four languages; « Activité réelle » becomes « Activ. réelle », « External flight » (15)
  « Ext. flight ». The table does not use `nowrap`: a word too long would wrap and case N319 would see it.
- **23 Dec 2026 — a whole day says « journée » in the « Semaine »**, the word of « Mes disponibilités », never « 0–24Z ».
- **23 Dec 2026 — « libre » in its own pure file, `free.js`, read by the Week and by Missions** (brief L3: Création asked for one pure
  function in a small file, so that Missions imports neither the Week nor its screen). `freeOn` takes the documents AS READ and reads
  them again itself with `readWeek`: the untrusted file is checked inside the contract, and Missions needs nothing else of Coordination.
  The word of the whole day lives there too (`TX.whole`), « Mes disponibilités » and the Week read it from there.
- **23 Dec 2026 — « libre » to the HOUR for « Affecter »** (the ergonomist on L2: « la finesse à l'heure viendra avec L3 »): `freeOn`
  takes the instant of the take-off (`at`) and says which free pilots cover it (`covers`, [start, end[), those first. Without `at` nothing
  changes (the Week).
- **23 Dec 2026 — L4: occupations as INTERVALS, not « a mission that day »** (the ergonomist's rule, page of the perimeter L4): a pilot is
  occupied by a mission (take-off to two hours after), a standby (ready to its end), a ferry (its take-off to the take-off of the
  mission). `freeOn` takes `occupied` in place of `busy`: free = a slot that opens a theme not covered WHOLE; available at the hour = a
  slot covers it and no occupation does. The intervals are computed ONCE, by `occupationsOf` of Missions (the reader of an assignment
  line is theirs); `free.js` only reads them again (own keys, finite numbers, from < to, 5 000 per pilot) and sorts them.
- **23 Dec 2026 — L4: the MEASURE of « libre »** (the ergonomist, on the objection of the coordinator: one hour left is not a free
  pilot): free = an uncovered piece of at least `OCCUPY_MS` (two hours, the time a mission occupies its pilot); available at `at` =
  [at, at + two hours[ uncovered. The slots are taken whole (a slot across midnight is not cut for the measure). `OCCUPY_MS` is
  declared in `free.js`; Création agreed (23/12) that `free.js` imports it from `../missions/assigned.js`: the import is put in at
  the merge, its export not being on this base yet.
- **23 Dec 2026 — L4: slots end to end add up only with a COMMON THEME** (the ergonomist, OUI de pose with four retouches): for the
  two-hour measure, slots end to end join only when they open at least one common theme, from the table category → themes (`open`:
  « all » meets everything, « domain:d » and « prefs:d » the domain d and its themes, a list its themes, « none » nothing; the domains
  and their themes are those of the V2, `DOMAINS` in `free.js`, « prefs:d » taken as the whole domain since no pilot preference is
  read here). A run goes on as long as ONE theme stays common to all its slots; each slot starts its own run (« Vol exercice »,
  « Pour tout », « Ctrl exercice »: 18–20Z then 19–21Z).
- **23 Dec 2026 — L4: a slot across midnight belongs to the day it STARTS** (replaces the L2 rule « cut in two days »): shown whole on
  that day (« Pour tout 22–01Z », the next day's hour on two digits), counted whole for « libre » that day, nothing of it the next
  day; two declared slots of the same category end to end at midnight show as one. A slot longer than 24 hours (holidays over three
  days) stays cut by day. `covers` keeps REAL time: Wednesday 00:30Z is covered by Tuesday's 22–03Z when that week's document is in
  `weeks`. Limit: only the document of THE week of the day is read, so on a Monday the slot of the Sunday before (previous week's
  file) is not seen — neither shown nor counted for a take-off on Monday just after midnight.
- **23 Dec 2026 — L4: « rien de déclaré » is a state of the WEEK, one place** (the ergonomist, OUI de pose): under the name only
  when the pilot declared nothing in the whole week (`weekNone` on every day), at 1280 as at 390, and it stays under the name when
  his line is opened; the cell of a mission never says it again. A pilot who declared something in the week but nothing that day
  shows nothing under his name; his opened line says « Rien de déclaré ce jour. ».
- **23 Dec 2026 — L4: the code and the maquette apart**: the Semaine's code is posable without `occ_mock.js`; `occupationsOf` is
  wired at the merge (Création's, `../missions/assigned.js`). Until then the posable Semaine shows nobody occupied, so the L4 parts
  of N319 are green only with an `occupationsOf` wired (the maquette's or Création's).
