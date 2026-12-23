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

