# cpco — specification (V3, lots L1 and L2, 23 Dec 2026)

« Coordination », the module of the Company application (`?app=company`) that brings to V3 the assignment of missions the V2 kept in
its Centre (CPCO; SOG-0099). Written by the session « Affectation des missions » from the user's word of 22 Dec 2026 (« porte en v3 les
fonctionnalités d'affectation de mission »), the fact and the mock-up v3 of SOG-0826 validated by the ergonomist on 4 Dec 2026.

## 1. Lots

| Lot | What | State |
| --- | --- | --- |
| L1 | « Mes disponibilités »: the pilot declares HIS availability of the week | done |
| L2 | « Semaine » of the centre: the planning of every pilot's week, read only | done (23 Dec) |
| L3 | the assignment: the free pilots of the day in « Affecter cette mission » of Missions (`free.js`, a contract) | `free.js` done; screen: mock-up |
| E4 | « À affecter » (`#cpco?view=todo`, the third tab): the missions of the register no pilot is assigned to, read only (`todo.js`, `todo_view.js`) | done (30 Dec) |
| P1 | « Libres ensemble » in the « Semaine » (SOG-1015): the slots where several pilots are free at the same time, then « À affecter » at that hour (`together.js`, `together_view.js`) | done (1 Jan 2027) |
| SOG-1025 | « Missions possibles sur cette plage », under an open slot of « Libres ensemble » (`possible.js`, `possible_read.js`, `possible_view.js`) | done (2 Jan 2027) |
| P4 | one day hour by hour in the « Semaine » (SOG-1018): the flights of the day and what is left to settle, read only (`day.js`, `day_view.js`) | done (1 Jan 2027) |
| SOG-1035 | the flight orders of a day or of the week, copied as text (`day_view.js` order) | done (1 Jan 2027) |
| SOG-1037 | a flight moved within the day, with the mouse (`move.js`, `move_view.js`) | done (1 Jan 2027) |
| L5 | « Journal » (`#cpco?view=journal`, the last tab): the LAST action of each assignment line — assigned or withdrawn, by which device, when — the most recent first, read only (`journal.js`, `journal_view.js`) | done (24 Dec) |

## 2. « Mes disponibilités » (`#cpco?view=dispos`, the default view)

- Under the title, before any button that writes: « Vos disponibilités sont lues par tous les pilotes de la compagnie. Le
  motif d’une indisponibilité reste sur cet appareil. » (N364).
- The week in UTC: « ‹ », « Semaine 52 / du lun. 21 au dim. 27 déc. (UTC) », « › », and « Cette semaine » when another week is shown.
- The slots by day: hours in UTC (« 19:00–22:00Z »), then the category; the colour of its group on the left (a token of the design per
  group, never a colour of a file). A slot that passes midnight is said once, on the day it starts, with the day of its end
  (« 22:00Z → dim. 01:30Z »); a whole day: « journée »; several whole days: « journées jusqu'au sam. 26 ».
- « Ajouter une plage »: a sheet — group (four), category of the group (the two this pilot used most first), days (several), from, to
  (every 30 min; a « to » not after « from » ends the next day, said under the field), « Toute la journée ». What the new slot covers is
  replaced (one value per minute, the rule of the V2) and said in the sheet before the button: « Remplace 19:30–20:00Z de « … ». ».
- Two slots of the same category that overlap or touch become ONE when a gesture lays one of them (SOG-1017), said in the sheet: « Réunie avec
  18:00–20:00Z : une seule plage, 18:00–22:00Z. ». Two reasons of unavailability are two categories: they stay two. A merged slot is a day long
  at most (the sheet says a day, from, to). Reading a file never merges anything.
- Touch a slot: the same sheet, filled, with « Supprimer cette plage »: the slot goes at once; the frame's note says what went and
  offers « Annuler », which puts it back.
- An empty week: « Rien de déclaré cette semaine. ». « Comme la semaine dernière » only when the week is empty AND the week before is not
  (otherwise it is not drawn and « Ajouter une plage » is the main button): every slot of the week before, unavailability included,
  seven days later, written at once; the note says how many and offers « Annuler ».
- 390 px first (one list by day, 44 px targets); from 760 px of width (a container query: a pane counts its own width) the week in
  seven columns with « + plage » at the foot of each day, or the strip below when the device has a mouse.

### The strip (SOG-1017): a mouse and 760 px

The mock-up validated by the ergonomist on 1 Jan 2027. A phone, a tablet under the finger, a week that cannot be read and a pilot without a trigram
keep the list above.

- Seven columns of 24 hours (20 px per hour; the page scrolls, never the strip). The days and the palette stay under the header of the application.
- The palette: « Tirez sur la semaine pour poser une plage : », the four groups, then the categories of the group, on one line or on the next one
  together. What is chosen there is what a pull in the empty strip lays.
- Pulled in the empty strip: a slot, by half hours; across: the same slot on each day crossed. Pulled by its middle a slot moves, by its edge (6 px)
  it is stretched, past midnight too; a day long at most, held in the week. « + plage » is gone there: a click in the empty strip opens the sheet on
  that day and hour, a click or Enter on a slot opens its sheet. Everything the mouse does, the sheet does with the keyboard.
- 4 px separate a click from a pull. Nothing is written while the button is down; Escape, or the mouse back where it started, gives up: nothing is
  written, nothing opens.
- One gesture, one write (`gesture.js`), one note with « Annuler »: « Plage ajoutée : … », « Plage ajoutée sur 4 jours : … », « Plage modifiée : … »,
  « Plages réunies : … », then what it replaces: one sentence per slot, with its day when several days are touched; past two, « Remplace 3 plages. ».
  The note leaves by itself after 12 s.
- A slot too short for its words keeps them in its tooltip and in its accessible name (day, hours, category).
- Four languages (fr, en, de, es).

## 2b. « Semaine » (`#cpco?view=week`, the second tab)

Who is available when, and what is already assigned, for one ISO week; READ ONLY (nothing is written). The mock-up L2b validated by the
ergonomist on 23 Dec 2026, with its four retouches.

- The pilots of the week: those who declared at least one slot this week, plus those with a mission this week (the V3 has no list of the
  airline's pilots). Those who declared first, then by trigram.
- A pilot is **free** a day (UTC) when he has at least one slot of a category that opens a mission theme (`opensMission`: the groups
  « dispo » and « exercice » of the default list) and no mission that day. The order of a day: free, with a mission, something else
  declared, nothing declared (by trigram inside a rank).
- A slot is cut at the UTC bounds of each day it covers (22:00Z → 01:30Z: « 22–24Z » one day, « 0–1:30Z » the next); a whole day writes
  « journée » (all day, ganztägig, todo el día) instead of the hours; hours in the short form of the V2 (« 18–22Z », « 18:30–22Z »).
- 390 px: the row of the seven days (« L 21 … D 27 », the frame's tabs block), « Libres seulement », the title of the day (« Lundi 21
  déc. »), the pilots of the day; a pilot touched opens in place (every slot with its full label, then the missions: id, title,
  take-off or standby, aircraft). The chip « X-901A · 19:00Z » leads to the sheet of the mission (`#missions?open=X-901A`).
- From 760 px: the week in a table (a line per pilot, seven equal columns); every slot on two fixed lines: the short word of the
  category, then the hour or « journée »; at most three slots, then « +n »; « libre »; the chip of a mission on two lines (id, hour
  below, no middle dot). A cell touched opens the day in a side panel — the same detail as the opened line of the phone.
- MNO, who declared nothing but has a mission: « rien de déclaré » under his name and under his mission.
- « Libres seulement » acts on what is shown: the day at 390 (free that day), the week from 760 (free at least one day).
- A short word never wraps: the list of short words (`short`, `dispos.js` DEFAULT_CATEGORIES) keeps every word within 14 signs
  (`SHORT_MAX`) in the four languages; case N319 measures it at 1280 with the panel open in fr, en, de and es.

Sources, all untrusted: the list of `disponibilites/` (frame `data.list`), the files of the week shown — one per trigram, rebuilt from
the trigram (`triOf`), 200 at most (`week.js` MAX_FILES) — read by `readWeek`; `missions/affectations.json` read line by line by
`modules/missions/assigned.js` `lineOf` (5 000 lines at most, a cancelled line ignored) with the Monday of the week as « now »; the
hour of a mission is its take-off, else the hour its standby is ready. An unreadable file: see below; the week stays readable.

**A file of availability that is there and cannot be read** (SOG-1022: a text cut short, a refused read, the file of another pilot or week) is never
taken for a pilot who declared nothing. He is named once above the week: « Disponibilités illisibles pour GHI, STU : on ne peut pas dire si ces
pilotes sont libres. ». His row, when a mission gives him one: « illisible » under his name (the table), « Le fichier de cette semaine est
illisible. » (the day). « Personne n’a encore déclaré… » is not said then. « À affecter » from a slot has the sentence in its band, and the line
under « Brouillons » does not repeat it.

### One day, hour by hour (SOG-1018, lot P4)

The mock-up validated by the ergonomist on 1 Jan 2027 with six changes. READ ONLY: nothing is assigned from here, every line leads to a mission.

- From 760 px the head of a day is a button, with « 5 à régler » when something is left to settle; it opens the day in place of the table, with
  « ‹ Semaine » and the row of the seven days. Below 760 px, one line under the title of the day, « Heure par heure · 6 missions, 5 à régler »,
  unfolds in place. One state for both; the address carries it (`&day=2026-12-23`), and « Libres seulement » is not shown with an open day.
- « À régler ({n}) », by hour, one line each: a pilot or an aircraft taken twice (the pair said once, both missions are links), an aircraft given to
  two pilots of one mission, a pilot who declared nothing of the week, who is not free at the take-off, who is free less than two hours after it
  (or less than the whole standby), a ferry without a ferry pilot, one ferry flight to which two assignments give two hours (SOG-1042: « Le convoyage de X-902A
  n’a pas la même heure chez ABC (17:00Z) et chez GHI (17:30Z). »; the ferry pilot's own line counts as one; on the day of the earliest hour). « Rien à régler ce jour. » otherwise. The rule is the one of the drafts
  (`drafts.js` factsOf). A flight whose take-off has passed is drawn and has nothing left to settle.
- The timeline: 00 to 24 h, one block per mission, one line per flight. A mission, a ferry and what is to assign are drawn two hours long with an open
  end; a standby has both ends. A legend under it. A flight belongs to the day it leaves, a standby to every day it covers.
- To assign, at an hour: a ferry without a ferry pilot, a mission withdrawn from its pilot (its take-off then; `todo.js`, once the register is read).
  The others have no date in the register: one line, « 3 missions n’ont ni pilote ni heure. », leads to « À affecter ».
- The assignments unreadable: the heads are text, no count, no day. A list stops at 100 lines and says how many more there are.

### A flight moved within the day (SOG-1037)

The conditions of the ergonomist (1 Jan 2027, model f559a949dd):

- With the mouse only, where the day has its timeline (760 px and more). Nothing new for a phone, a finger or the keyboard: the assignment is opened again in
  its mission, twice for a crew of two; the help says so. The legend carries « Tirez un vol pour changer son heure. » where the gesture exists.
- A flight is dragged by 15 minutes, on the quarters (17:20 becomes 17:15 or 17:30; the sheet « Affecter » takes any minute). Its old place stays in dashes; a label
  says the hour and what would be left (« 21:00Z · 3 à régler »). The list « À régler » does not move during the gesture.
- Released, NOTHING is written. A bar under the mission: « X-902A ABC 20:00Z → 21:00Z », « Déplacer aussi : » and its boxes, « Annuler », « Enregistrer la
  modification ». What the move settles is struck out at its place (« réglé par ce déplacement »); what it brings comes last, and prevents nothing. A mission changes
  its place in the day once saved only.
- The crew of the same mission at the same hour and the ferry flights follow, by as much; so do the other pilots of a shared ferry flight, even at another hour
  (the ergonomist, 22:19). Each has its box, ticked. A box that the hour forbids is greyed and a sentence says why: the ferry flight would leave after its
  mission, a flight before now, or another day.
- A shared ferry flight is ONE flight: moved, its line and the assignment of every pilot it serves say the same new hour, even of a pilot unticked, and « ordre
  modifié » names them. A pilot unticked who shares it is said before saving, and prevents nothing: « Convoyage commun : il passera à 18:00Z pour GHI aussi ; sa
  mission reste à 20:30Z. » The ferry flight unticked too, nothing changes for that pilot, who is not named. Assignments that already tell two hours of one ferry flight are
  not dragged, and « À régler » says why (SOG-1042).
- Within the day, never before now. A standby moves whole. A ferry flight dragged alone moves alone, and stops before the take-off.
- What cannot be dragged does not look as if it could: no hand, no hover. Dragged all the same and released on its own bar, it does not open its mission either: a press that moved is not a click. A flight gone, a mission to assign; and what saving would change beyond the hour,
  because the entry of an assignment keeps the hour of a ferry flight and of the end of a standby, not their date: a ferry flight 24 hours or more before its mission,
  a standby of more than 24 hours or ready at another hour than its take-off.
- One move waits at a time: the same flight can be dragged again, the others cannot. Leaving the day (« ‹ Semaine », another day, week or tab, a window too narrow)
  drops it and says it: « Déplacement abandonné : rien n’a été enregistré. » Never a silent loss. Escape and « Annuler » say nothing.
- The bar names the pilots who will read « ordre modifié » (the words of Missions, `assigned_view.js`), and the rendezvous at a fixed hour the move removes; an « H-30 »
  follows and is not said. A ferry pilot is not named: Missions has no such mark on a ferry line, the new hour is read there.
- ONE write, the one of « Affecter » (`../missions/assign_drafts.js` saveMoves): all the lines or none. Changed elsewhere: its refusal, the move is dropped and the day
  read again. Then « Vol déplacé : X-902A, 20:00Z → 21:00Z, ABC et GHI. » with « Annuler ». The « Journal » keeps its words.
- The day a move would give is the index with the hours changed, judged by the rule of the day (`day.js`, `drafts.js`); there is no second rule.

### The flight orders copied (SOG-1035)

- « Copier l’ordre du jour », beside the title of an open day; on a phone under the flights of « Heure par heure », unfolded. « Copier l’ordre de la
  semaine », beside the week. Nothing to copy, or the assignments unreadable: no button.
- A plain text in the language of the screen, UTC hours. A title per day, then one line per flight, by hour, the lines of « Heure par heure »
  (`day_view.js` flightsOf, partsOf):

      Ordres de vol — mercredi 23 déc. (heures UTC)
      09:00Z  X-906A Patrouille côtière — MNO, F406
      13:00–19:00Z  X-904A Évacuation sanitaire — JKL, astreinte, EC45 F-ZXCD
      15:00Z  X-901A Recherche en mer — convoyage LFXD → LFXC : STU
      16:00Z  X-907A Transport de fret — à affecter

- The week: its days one after the other, an empty line between them; a day without a mission is not in it. What is left to settle is never in it. Every
  line is there, also beyond the 100 the screen draws.
- A title comes from a file any pilot writes: it stays on its line, without the signs that
  turn the writing round, and its « @ » becomes « ＠ », so that the text pasted into Discord calls nobody. A refused copy shows the text under the button.
  One note at a time: what the last copy says replaces what the one before said.

### « Libres ensemble » (SOG-1015, lot P1)

When are at least N pilots free AT THE SAME TIME this week, and who? The mock-up validated by the ergonomist on 1 Jan 2027; nothing is
written but the threshold, on the device. No second rule of « libre »: the uncovered pieces of `free.js`, two hours at least.

- **The cut** (`together.js` slotsOfWeek): the largest crew first, as long as possible; a following slot keeps only its hours not shown yet
  when they make two hours. Wednesday: ABC and PQR 18–22Z, GHI 18–20Z → 18–20Z with three, then 20–22Z with two.
- Less than two hours left: the slot is shown WHOLE and two lines overlap, so that no slot of two hours is lost. Thursday: ABC 18–21Z, JKL
  18–22Z, STU 20–22Z → 18–21Z (ABC, JKL) and 20–22Z (JKL, STU).
- A slot belongs to the day it starts; one of more than 24 hours is cut by day. Only the files of the week shown are read.
- **Controllers** are counted apart (« + 1 contrôleur »), never as pilots: free two hours at least on the slot in a category of the type `atc`
  that opens a theme (« Ctrl exercice »). « Ctrl hors cie » opens nothing and does not count.
- The threshold « Au moins 2 pilotes » to 8, 2 by default, in `device/availability/together.json` (`{ min }`, this device only). It
  filters the lines, it changes none.
- Under 760 px (the width of the VIEW): a list under the title of the day, a slot opens in place. From 760: two rows at the head of the table,
  one cell per day, a slot opens in the side panel. Open: each pilot with HIS hours and his category, then the controllers.
- The word of a slot is the category every pilot opens whole (`theme`), none when there is none.
- « Affecter sur cette plage… » → `#cpco?view=todo&slot=<start>/<end>`: « À affecter » headed « Pour mer. 23, 18–20Z » and the pilots free
  now on the whole slot; the band filters nothing. « Affecter… » gives the form the start of the slot (the day alone for a whole day), no
  pilot. « ‹ Semaine » and the Back of the browser give the Week back with the slot open (`&slot=` is in its address too).
- A day without one: « Aucune plage où 2 pilotes sont libres ensemble. ». Nobody declared anything, or the assignments cannot be read:
  nothing of it is drawn.

### « Missions possibles sur cette plage » (SOG-1025)

A fold under each open slot, on the phone and in the panel, closed at first, its count visible: the missions of « À affecter » that the FACTS let
through. The mock-up validated by the ergonomist on 2 Jan 2027. Nothing is written: a line opens « Affecter cette mission », the mission and the hour
of the slot chosen, no pilot, as « Affecter… » of « À affecter » does.

- **No new rule.** The list and its order are those of « À affecter » (`todo.js`); « libre » is that of `free.js`, two hours from the start of the slot; the
  aircraft of a type are those of « Affecter cette mission » (`../missions/assign_fleet.js` listOf); an aircraft already taken, within two hours, is the rule
  of « À régler » (`../missions/assign.js` aircraftTakenOn).
- **The kind** (`free.js` opensFamily): « Pour tout » accepts every kind; « Sécu. civile » and « Défense » theirs, with the aliases of the V2 (SOF and SURVEY are
  SPECIAL, MEDEVAC is HEMS; FI, the flight inspection, is SPECIAL too). COMMERCIAL and a kind nobody knows: « Pour tout » only. « acceptée par ABC et PQR », or « acceptée par tous ».
- **The aircraft**: « AS50 libre à 18:00Z : F-ZXCB ». A mission that asks for an H225M finds the EC25 of the fleet (the catalogue of AeroDB, SOG-1046). Out of service: never free. A whole day sets no hour: the type alone is checked.
- **What is not known is no filter**: a mission without a kind, without a type, a fleet this device does not hold (it is said), an empty fleet. A mission never
  says how many pilots it wants: nothing is said of it.
- « Déjà volée par ABC », after the others: a published report, by a pilot of the slot who can take it. Only when this device holds EVERY report; the absence of
  a report is never « not flown ». Abandons do not count.
- « 3 missions écartées », a second fold: counted by reason, the first five named. A kind nobody declared, a kind only « Pour tout » accepts, no aircraft of
  its type, its aircraft out of service, its aircraft already taken (by which mission, at what time).
- Every pilot of the slot declared « Vol exercice » and nothing is offered: « Ces pilotes ont déclaré un vol d’exercice : aucune mission ne leur est
  proposée. », alone. « Affecter sur cette plage… » stays: no gesture is refused.
- Five missions, then twenty more at each « Voir les {n} suivantes ». Read when a slot opens, never before, the fleet and the reports as the device holds them.

## 2c. « À affecter » (`#cpco?view=todo`, the third tab)

The mock-up E4 validated by the ergonomist on 23 Dec 2026, with its eight answers. It writes the drafts only (below).

- Under the tabs: « Les missions du registre auxquelles aucun pilote n’est affecté. ». One line per mission: the chip (to its sheet), the
  title, the types and the route of the register, « Affecter… ».
- The rule (the V2's): a mission is there when NO line of role `mission` that is not withdrawn names it. A past assignment counts (following
  a flight is another need); a ferry alone does not. The organisation's missions are not there.
- The withdrawn ones first, with the sentence of the Journal and the take-off of then, in ordinary ink: to come, the nearest first; past, the
  latest first; without an hour. Then the others by identifier. Fifty at a time, « Voir les {n} suivantes ».
- « Affecter… » opens THE form of Missions on that mission: `#missions?open=<id>&assign=`, an empty pilot, its usual fields; a withdrawn
  mission whose take-off is still to come keeps it (`&at=`): tonight's flight is assigned again without typing its hour.
- An assignment made here or on another device changes the list at once.
- **« Brouillons ({n}) » (SOG-1016, lot P2; mock-up validated on 1 Jan 2027)**: the assignments prepared one by one in the sheet of Missions
  (« Garder en brouillon »), read together, saved together. On this device only. The ONLY list of them and the only « Enregistrer ({n}) »
  of the application, above the sentence of the tab; an opened slot of the Semaine has one line, « Brouillons ({n}) », that leads here with
  the slot kept. The line of a mission says « En brouillon : ABC, GHI » and stays: a draft is not an assignment.
- A draft: the mission, the pilot, the callsign, the day, the take-off, the type and the registration, the ferry flight. Touched, it opens in
  the sheet; « Retirer » takes it off, with « Annuler ». By take-off.
- What is said under it before saving, never an obstacle (`drafts.js`): the pilot, or the ferry pilot, taken by another mission at these hours;
  the same registration less than two hours apart, **the same mission at the same hour included** (the wingman who keeps the leader's);
  « n’a pas déclaré être libre à »; « cette ligne remplacera son affectation »; the hour passed; « Convoyage sans convoyeur. ». Another
  draft says « est aussi en brouillon »; a saved assignment has the words of Missions.
- **The rule of two hours**: « {p} n’est libre que jusqu’à {t}. » is said when the pilot is free at the take-off and his free time ends less
  than two hours after it (`OCCUPY_MS`, what a mission occupies everywhere). Exactly two hours: nothing. His hours are those he declared,
  Sunday to Monday included. A file that cannot be read never says « n’a pas déclaré »: the pilots are named ONCE, under the title,
  « Disponibilités illisibles pour GHI : on ne peut pas dire si ce pilote est libre. » (none for a take-off already passed).
- « Enregistrer ({n}) » goes through Missions (`assign_drafts.js` saveDrafts): one reading, one write, one « Annuler » for the whole. A draft
  the mission of today refuses stays with « Pas enregistrée : … »; the note is one sentence, « 3 affectations enregistrées, 1 pas enregistrée. »;
  nothing written: « Aucune affectation enregistrée. », without « Annuler ».
- Nothing left: « Aucune mission à affecter. »; no register: « Aucune mission dans le registre. »; both with « Registre des missions ».
- An index or a register that cannot be read (or an index longer than the lines read): a floating notification, a neutral line that stays
  (« Affectations illisibles : la liste ne peut pas être établie. ») and no list, never « nobody is assigned ».

## 2d. « Journal » (`#cpco?view=journal`, the last tab)

- The hour of an assignment is when the pilot was ASSIGNED: withdrawing the ferry pilot, or taking back a withdrawal, writes the line of the
  mission again, and Missions keeps the first hour in `assigned_at` (SOG-1020, 1 Jan 2027). « QRS a retiré DEF du convoyage de X-901A » at
  16:00Z leaves « ABC a affecté GHI à X-901A » at 14:05Z (N360).
- `assigned_at` is untrusted: read by `own()` and the bounded reader of Missions (`lineOf`), a date or nothing. Unreadable: « Sans date »,
  never the hour of the withdrawal, and its text is never on the screen. A withdrawn line keeps `updated_at`.
- An assignment opened again and CHANGED (SOG-1016) keeps `by` and `assigned_at`, and carries `changed_by` and `changed_at`: « QRS a modifié
  l’affectation de GHI à X-901A (affecté par ABC) », at the hour of the change; a ferry: « QRS a modifié le convoyage de X-901A confié à DEF ».
  Never « QRS a affecté GHI ». A ferry pilot given or replaced is said by the line of the ferry alone (« QRS a confié le convoyage de X-901A à DEF »),
  not by the mission line too; a pilot who ferries his own aircraft has no such line, so « a modifié l’affectation » stays. An author or an hour that cannot be read: « ? », « Sans date ». Withdrawn later: the withdrawal alone.

## 3. The file

One file per pilot and per ISO week, `disponibilites/<TRI>/<YYYY>-W<nn>.json`, the schema 3 of the V2 (`shared/dispos.js` saveWeek):
`{ schema: 3, va?, pilot, week, tz: 'UTC', ranges: [{ start: 'YYYY-MM-DDTHH:MM', end, cat }], background, updated_at, by, appareils?,
simulateurs? }`. `ranges` is the declaration; `background` is written again from it (the slots of the group « indisponible »);
`va`, `appareils`, `simulateurs` are kept as read when readable and bounded. A slot that passes Sunday midnight is cut at Monday 00:00Z
and its end is written in the next week's file.

The file is written by any pilot, so it is read as untrusted input (`dispos.js` readWeek): keys by `own()`, at most 200 slots, both
ends at the minute and inside the week, a category of the list, overlaps resolved (the latest wins), a file of another pilot or another
week worth nothing. The module writes only the file of the device's trigram; without a trigram nothing is written.

**The reason of an unavailability** (« Congés », « Récupération », « Activité réelle », any category the airline adds to the group
`indispo`) never leaves the device of its author:

- The shared file carries the generic category `indispo` and the hours, in `ranges` and in `background`, even when an old file is
  written again (`splitReasons`, N374).
- The reason is in `device/availability/<TRI>/<YYYY>-W<nn>.json`, `{ schema: 1, pilot, week, ranges, updated_at }`, policy `cache`:
  never synchronised, never evicted, left out of the device backup (`frame/store/frame_data.js`). It is read as untrusted input too.
- Only « Mes disponibilités » of its author reads it (`joinReasons`; `readWeek` with `mine: true`). A slot changed on another device
  keeps its reason when the reason covers at least half of it. On another device, or after a backup is taken back: « Indisponible ».
- Every other reader (Semaine, « Affecter ») gets « Indisponible », in front of an old file with a reason too (N375). Reading writes
  nothing: each pilot writes only his own file, at his next gesture.
- The group `occupe` stays as it is: activities of simulation, useful to assign, not personal reasons.

**My week cannot be read** (30 Dec 2026, `gesture.js` restartWeek, N368, N379): a text that is not JSON. The screen says « Le fichier de cette
semaine est illisible. », offers no addition, and one gesture, « Recommencer cette semaine à vide », after a question that says the loss:

- For the week of the device's pilot only, never for the assignments. Conditional on the unreadable text shown: a file that changed, or that
  reads, stays as it is.
- Before the write, the unreadable text and the reasons of the device are kept in `device/availability/<TRI>/<YYYY>-W<nn>.unreadable.json`,
  `{ schema: 1, path, text, reasons, kept_at }`, policy `cache`: this device only, never synchronised, left out of the backup. One copy per
  week, the last one, up to the 8 MiB a read accepts. No copy, no write.
- No screen shows that copy yet: it waits for « Reprendre la dernière version lisible », a function of the frame for every file.

**The same pilot on two devices** (30 Dec 2026, `gesture.js`, N365 to N368). The screen reads the week again as soon as the data layer
changes it, and one gesture touches only ITS slots:

- A slot is known by its hours and its category (an unavailability with or without its reason), never by its rank. One that no longer
  exists: nothing is written, « Cette plage n’existe plus : elle a été modifiée sur un autre appareil. », and what was typed stays in
  the sheet, as an addition. A write that fails gives the sheet back as it was.
- « Annuler » undoes its own gesture: a removed slot comes back where nothing was declared since; after « Comme la semaine dernière »,
  the slots it placed go, never the week.
- The write is conditional (`put` with `expect`, the text read); refused, the week is read again and the gesture done again (5 times at
  most), without a question.
- Not `heldDoc` (`frame/lib/held_doc.js`): its question makes the pilot choose between two whole weeks, where a gesture is one slot.

## 4. Categories

The fifteen of the V2 in four groups (dispo, exercice, occupe, indispo), with their labels in four languages, their open themes and
their ODV codes (`dispos.js` DEFAULT_CATEGORIES). `config/disponibilites.json`, when it gives at least one readable category, replaces
the list, cleaned and bounded (40 at most; never a colour). The category without a reason, `indispo`, is always in the list, in its
group: added when the airline's list does not give it.
