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
  `weeks`. Limit, for the Semaine at the DAY only: only the document of THE week is read, so on a Monday the slot of the Sunday
  before (previous week's file) is not seen. The reading at the HOUR reads the week before too (entry below).
- **23 Dec 2026 — L4: « rien de déclaré » is a state of the WEEK, one place** (the ergonomist, OUI de pose): under the name only
  when the pilot declared nothing in the whole week (`weekNone` on every day), at 1280 as at 390, and it stays under the name when
  his line is opened; the cell of a mission never says it again. A pilot who declared something in the week but nothing that day
  says « Rien de déclaré ce jour. » on his line at 390 (the line is the day's: never a bare line; the opened line does not say it
  again), and has an empty cell at 1280 (its side panel says it).
- **23 Dec 2026 — L4: the code and the maquette apart**: the Semaine's code is posable without `occ_mock.js`; `occupationsOf` is
  wired at the merge (Création's, `../missions/assigned.js`). Until then the posable Semaine shows nobody occupied, so the L4 parts
  of N319 are green only with an `occupationsOf` wired (the maquette's or Création's).
- **23 Dec 2026 — L4: WIRED** (the pose stack, on Création's head): `week.js` imports `occupationsOf` of `../missions/assigned.js`
  and calls it to the letter, `occupationsOf(index, { from, to })` over the week shown; `free.js` imports `OCCUPY_MS` from the same
  file (its local declaration is gone; re-exported for the contract). `OCCUPY_MS` is declared once in `modules/`, in `assigned.js`.
  The maquette (`occ_mock.js`) is not posed; N319 passes without it.
- **23 Dec 2026 — L4: the reading at the HOUR takes the week BEFORE too** (the coordinator): `freeOn` takes `prev`, the documents of
  the previous ISO week, read again like `weeks`; `weeksToRead(dayMs)` gives [week of the day, week before] for the caller to list
  and read. A slot that ends after Sunday midnight is written in two files (`spillOf`, as the V2: Sunday 22–24Z, Monday 0–3Z), so the
  Monday part was already counted by `covers`; what `prev` adds is the WHOLE slot: a take-off on Monday 00:30Z shows « 22–03Z ».
  `prev` serves only `covers` and the slot that covers `at`, shown whole in place of its piece of the day; it never makes a pilot
  free on the day and adds nothing else to the slots of the day. A single range from Sunday to Monday in ONE file is not a written
  form: `readWeek` refuses it. The Semaine at the day does not read `prev` (limit above).
- **24 Dec 2026 — L4b: « Affecter depuis la Semaine »** (the coordinator; the gesture of the V2 planning, `apps/cpco/odv_assign.js`):
  a FREE pilot of a day has « Affecter à une mission… » in his opened line and in the side panel, never an occupied or unavailable one.
  The mission is chosen in a short list under the button (variant coded): the missions of the register read as Missions reads them,
  recent series first, eight at most with a search field, the others counted (« Et 2 autres : précisez la recherche. »). A touched
  mission leads to `#missions?open=<id>&assign=<TRI>&at=<day | hour>` (INTEGRATION § 6); the hour is the start of the first free piece
  of two hours, none for a whole day. An unreadable register is said in a floating notification and the list closes; no register:
  « Aucune mission dans le registre. » under the button (an empty state, not a warning). Reading `assign` and `at` is Missions'.
- **24 Dec 2026 — L4b point 2: the hour, a choice of pieces** (the coordinator's brief; mine: the details). Pieces that overlap (two
  runs of themes, `gapsOf`) make ONE piece: the choice is of an hour, not of a theme; end to end they stay two. A piece that starts
  at the start of a whole day keeps `at` null (the day only), its button says its hours. Twelve pieces at most: two hours each fill a
  day.
- **24 Dec 2026 — L4b point 3: « Affecter à une mission… » for EVERY pilot of the day** (the ergonomist: OUI; Création: the form). It
  replaces « never an occupied or unavailable one » above: free, occupied, unavailable or « rien de déclaré », the button is there. A
  pilot without a free piece sends the day only. Under the line of the day, the state lines of `pilotStateOn` (Création,
  `modules/missions/pilot_state.js`) for the hour chosen, in ordinary ink — no orange, no note, no question: the sentences of the
  sheet, escaped and written as given. The Semaine passes its week's documents, not the week before (its limit at the day, above).
- **24 Dec 2026 — L4b point 3, (b): no state line in the Semaine** (the ergonomist). On GHI's side panel the same fact showed three
  times: in the cell of the grid, in the line of the panel and in the sentence under the button. One fact, one place: the Semaine
  already shows the pilot's day. The call to `pilotStateOn` is gone, with no filter kept « for later »; its place is the sheet of
  Missions (Création). What stays: the button for every pilot of the day, « Pour JKL, lun. 21 déc. » as the title of the list, the
  day only without a free piece, the buttons of the pieces.
- **24 Dec 2026 — L5: the « Journal » says the LAST action of each line** (brief L5: no new file, no write): `missions/affectations.json`
  keeps the current state of a line, not its history; an earlier action and a « modifie » of the V2 log are not seen, and one neutral
  line of the screen says so.
- **24 Dec 2026 — L5: a cancelled or old line read through `lineOf` too**: a copy with a neutral status and « now » at -Infinity, so the
  bounds stay Missions'; `status`, `by`, `assigned_by` read here by `own()` and `triOf`; a `by` that is not a trigram is « ? » (as the V2).
- **24 Dec 2026 — L5: past tense** (« GHI a affecté STU à X-905A »), the V2 wrote the present; 50 lines at a time.
- **24 Dec 2026 — L5: the ergonomist's three retouches (OUI de pose)**: the state line stops at the fact (« Seule la dernière action de
  chaque affectation paraît. »); the mission id appears once per line, in the sentence, and is the link to its sheet in the frame's
  form of a link (a bare `<a>`), no chip; « Voir les {n} suivantes » (actions: feminine; « Ver las {n} siguientes »; en and de
  unchanged) is the Journal's own word, no longer Signaler's.
- **29 Dec 2026 — the reason of an unavailability stays on the device of its author** (the ergonomist, open to the user's word; a condition of
  the security session for opening « Coordination »): a file read by all, kept in the history of the data repository, does not carry a
  personal reason. The V2 wrote it there (`cat`: conges, recup, irl). Rejected: hiding the word on the screen only (it stays in the file
  and its history); a store that evicts; following the author from device to device. The old files are not rewritten, and the V2
  pages still write the reason: a question to the user.
- **30 Dec 2026 — two devices of one pilot: the gesture is done again, no question** (the ergonomist): a slot by its hours and category,
  « Annuler » limited to its gesture, `expect` refused → read and do again. Rejected: `heldDoc` (whole weeks); a rank kept in the sheet.
- **30 Dec 2026 — « À affecter » (E4), coded on the mock-up of 23 Dec** (the ergonomist's eight answers; mine: what follows). The order of
  the withdrawn: to come first, so that the flight of tonight is at the top, then the past ones, the latest first. An index that
  cannot be read gives no list: « nobody is assigned » would be false. The register is read in one place, `register.js`; `week.js`
  registerRows says which missions can be assigned, for the list of the « Semaine » and this one.
- **30 Dec 2026 — the list of « Affecter à une mission… » in the order of « À affecter » (E3)** (the ergonomist, 23 Dec: a sort, never a
  cut, since a mission may take a second pilot). It replaces « recent series first » above: the missions without a pilot, in the order of
  the tab, then the others by identifier with « déjà affectée à {TRI} » in ordinary ink. One function, `todo.js` orderedMissions.
  Mine: every pilot of the mission is named, the last assigned first; an unreadable index gives the register by identifier, no mention.
- **30 Dec 2026 — a file that cannot be read is never an absent file** (the ergonomist). `data.get` gives null for both a missing `.json`
  and one whose text is not JSON (cut short, merge marks). `register.js` loadIndex and isBroken tell them apart: « À affecter » and the
  Journal say it and list nothing; a gesture of « Mes disponibilités » is refused, « Le fichier de cette semaine est illisible : rien n’a
  été écrit. ». Rejected: writing over it, since the synchronisation then keeps the new text without a conflict. The « Semaine » too: the
  slots stay, but nobody is said « libre », « Libres seulement » and « Aucune mission ce jour. » go, and an assignment gets the day only.
- **30 Dec 2026 — « Recommencer cette semaine à vide »** (the ergonomist): the one gesture that writes over an unreadable file, for the
  pilot's own week, never for the assignments. Explicit, asked (`danger`, the loss is said), conditional on the unreadable text shown.
  Mine: the line and the button show as soon as the week is read, not only after a refusal, since « Rien de déclaré » would be false;
  no « Ajouter » until the week reads again, since it would be refused (the ergonomist).
  The unreadable text is kept on the device first (the ergonomist and the security session: we delete nothing on a pilot's machine, and
  a device without a repository has no history). Mine: the reasons are kept with it, they are nowhere else.
  Postponed by the ergonomist: taking back the last readable version, a function of the frame for every file of the airline.
- **1 Jan 2027 — the Journal reads `assigned_at`** (Création and the relay, SOG-1020): in `entryOf` only, through `lineOf`, so that no second
  reader of a date exists. No falling back on `updated_at` when it cannot be read: that would be the false hour the field is there to avoid.
- **1 Jan 2027 — « Libres ensemble » (SOG-1015, P1)** (the user: the planning functions of the V2, from their purpose; the ergonomist:
  the specification, and the mock-up validated). The cut is mine, kept by the ergonomist over the one of the specification (« melts into
  the neighbour with the smaller crew »), which lost Thursday's 20–22Z: the largest crew first, then the hours not shown yet, whole
  when less than two hours are left.
- **1 Jan 2027 — « libre » of the Semaine and « pilote » of « Libres ensemble » are not the same count** (the ergonomist): DEF, « Ctrl
  exercice » 18–21Z, is « libre » in the grid, since he can be assigned, and a CONTROLLER in the slot, since he does not fly: counting him
  as a pilot would promise a crew that is not there. « Ctrl hors cie » is neither.
- **1 Jan 2027 — the slot is in the address, its end is not in the form's** (the ergonomist): the form asks for a take-off.
- **1 Jan 2027 — no « common simulator »** (the user: « Simulateur commun n’est pas nécessaires. JoinFS, IVAO, VATSIM répondent à ce besoin
  fonctionnel. »; SOG-1019 dropped). What the code does with the field `simulateurs`, written by the V2 only and shown nowhere here: a week that has
  it keeps it; a week without a file, or « Recommencer cette semaine à vide », writes none; « Comme la semaine dernière » puts the one of the
  week before over the one of the week. `appareils` follows the same path. Left as it is, without effect on a screen of the V3.
- **1 Jan 2027 — « Brouillons » (SOG-1016, P2)** (the ergonomist, mock-up validated with two changes). The word: « brouillon », not « en
  attente », which the frame already says of what it will send by itself. One list and one « Enregistrer », in « À affecter »; the Semaine
  has a line. The same aircraft on the same mission is always said, at the same hour too: the likely mistake is the wingman who keeps the
  registration of the leader.
- **1 Jan 2027 — how a draft is compared with the others** (Création and Coordination). All of them are laid on a COPY of the index by the function
  that writes an assignment, then the readings of Missions say who is taken: no second rule of a conflict. Mine: the ferry pilot of a draft
  is compared too; by take-off rather than in the order they were kept, since a conflict is read between neighbours.
- **1 Jan 2027 — hours that could not be read are said, once** (the ergonomist, against my first choice of saying nothing: silence reads as
  « everything was checked »). One line under « Brouillons ({n}) », the words of « Affectations illisibles : … » of the Semaine. A file that is not
  the one of this pilot and week counts as unreadable. The Semaine itself: the next line.
- **1 Jan 2027 — the same sentence in the Semaine, in « Libres ensemble » and in the sheet of Missions** (SOG-1022, the ergonomist). One reading,
  `week_read.js` readDocs, says who could not be read; one sentence, `register.js` unreadText. A pilot is named once per screen.
- **1 Jan 2027 — the states of the drafts are computed once per pilot and day** (SOG-1022, the security session): an index written on purpose, 2,000
  lines of one pilot at one hour, froze the list for 18 to 28 s with 100 drafts. No sentence is dropped.
- **1 Jan 2027 — two slots of one category that overlap or touch are one** (SOG-1017, the ergonomist), in one function of the model, `layRanges`, for
  the sheet and the strip. Mine: only when a gesture lays a slot, never on reading (in the shared file two reasons are two « indispo » side by side, a
  reading that merged them would lose one); a day long at most, since the sheet can only say a day, from and to: editing a longer one would shorten it.
  `free.js` already counted two such slots as one stretch of time: nothing changes for « libre ».
- **1 Jan 2027 — the strip needs a mouse, not only the width** (SOG-1017): under a finger a pull is a scroll, and a slot would be drawn by mistake.
- **1 Jan 2027 — the note of a gesture of the strip leaves by itself after 12 s** (the ergonomist), by the `ms` the frame already has: it covers the evening of
  Saturday and Sunday, where the next gesture falls. « Annuler » leaves with it; the sheet stays to correct. The other notes of the view wait for a click.
- **1 Jan 2027 — one day hour by hour, in place of the table** (SOG-1018, the ergonomist, mock-up validated with six changes; the specification said « in the
  panel of the day »: 260 px wide and of one pilot, 24 hours do not fit). « À régler », not « conflits »: three lines out of five are not conflicts.
  Amber means that and nothing else. Two hours per mission is THE number of the suite (`OCCUPY_MS`), so its end is not drawn as if it were known.
  The drafts are not in it: a draft is not a fact.
- **1 Jan 2027 — one rule for a draft and for a saved assignment** (SOG-1018, the condition of the ergonomist). `drafts.js` now says the FACTS (`factsOf`), and
  `judgeOf` puts them in words; the day reads the same facts. Mine: a standby is free to its end, which is known; a ferry is settled on the day it
  leaves, not on the day of its mission; a pair across midnight is said on both days.
- **1 Jan 2027 — a file written on purpose does not freeze the day** (the precedent of the security session on the drafts): an aircraft is compared with the lines of its
  hours only (`drafts.js` near), a list draws 100 lines and says how many more there are. 2,000 lines at one hour: 4.5 s before, 0.4 s now.
- **1 Jan 2027 — a field of the assignments that is not a text is nobody's** (the security session on SOG-1018): a registration or the hour of a ferry written as an
  object made the whole rule raise, for every pilot. `drafts.js` and `day.js` take a text only. Every field of a line was tried with eleven bad values: nothing
  raises here any more. Left to Missions (`assigned.js`): `pilot`, `ferry.pilot` and `for_pilot`, where one such line empties the occupations of everyone.
- **1 Jan 2027 — the flight orders are copied as text** (SOG-1035, the ergonomist: the form of the text is hers). Mine: a ferry without a ferry pilot reads « convoyage LFXD → LFXC : à
  affecter »; a standby that passes midnight carries the date of its other end; the flights already gone stay in it, as on the screen; the screen stops at 100 lines, the text
  does not.
- **1 Jan 2027 — a flight is moved within the day** (SOG-1037; the conditions are in the SPEC, the ergonomist's). Mine: a move that waited until one of its flights left, or would
  have, is not saved as it is (`move.js` late): the note says it and the move stays to be adjusted. A file of another device read while a move waits does not drop it: the day is
  drawn with it, and saving refuses if the line itself changed. The bench compares what Missions writes with what was shown.
  Only the lines that count are moved (`move.js` counted): the first of each key, the one Missions replaces; a duplicate lower down or a role that is no role is nobody's assignment
  (the security session, on the shared ferry flight of Missions). A pilot assigned twice to one mission, or a ferry line that names a pilot it does not bring, is not dragged.
- **1 Jan 2027 — two hours for one ferry flight are said in « À régler »** (SOG-1042, the ergonomist: a flight that cannot be dragged without a word is a silent refusal). One more line of the
  calculation of the day (`day.js` apartIn), not of the drafts: nothing is said of it in « À affecter ». Mine: the ferry pilot's own line is one of the hours compared, since it also
  prevents the drag; one line per ferry flight, with the earliest and the latest hour, whatever their number.
- **2 Jan 2027 — « Missions possibles sur cette plage »** (SOG-1025, the ergonomist, mock-up validated with changes): facts only. No filter and no word on the crew a
  mission needs (no mission says it); the kind by the rule of `free.js`, with the aliases of the V2, and none invented; all in « Vol exercice »: one sentence, not a
  list of refusals. Mine: an empty fleet judges nothing (an airline may not keep it); a kind only « Pour tout » accepts has its own reason, or the sentence
  « qu’aucun de ces pilotes n’a déclaré » would blame them; a mission of training is offered to « Vol exercice », as in the V2, so the sentence shows only
  when nothing is offered. The fleet and the reports are read when a slot opens, from the device: the count is visible with the fold closed.
- **2 Jan 2027 — FI goes with FLIGHT INSPECTION, under SPECIAL** (the ergonomist): the register writes the short name, the alias of the V2 (`shared/dispos.js`) had the long
  one only, and `shared/mission_core/vocab.js` says both are one kind. « Défense » and « Pour tout » accept it. COMMERCIAL, which the V2 placed nowhere, stays with « Pour tout ».
