# help — decisions log

The help agent's memory: every choice, dated, with its reason. Newest last. Project-wide decisions are in
`docs/technique/V3_SPECIFICATION.md` § 8; the frame's in `frame/DECISIONS.md`.

- **23 Oct 2026 — Role taken** by the settings agent, in addition to settings (ergonomics session's request), in the
  settings worktree (`E:\DEFA-v3-settings`), with this separate decisions log.
- **23 Oct 2026 — Lot 1 (reading)**: [READING.md](READING.md). Proposed, awaiting the ergonomics session's go:
  - one manual per application (Pilot), one chapter per module, four languages, French first; tutorials first, kept;
  - one source per module, `help/<lang>.md`, whose first section "How to use" is also the in-page help; `SPEC.md`
    stays a developer document and is never shown;
  - the frame draws the folded panel from `meta.help`, `ctx.help` for more; a `#help` screen with its own bundle;
  - the phone page: text first, contents folded, tables as lists at 375 px;
  - the state today: no module has user help yet; the chapters are to be written once, by each module's agent.
- **23 Oct 2026 — Lot 1 validated; lot 2** (ergonomics session's go): the help screen, the in-page panel, `ctx.help`,
  the build step and the fuel chapter ([SPEC.md](SPEC.md), [INTEGRATION.md](INTEGRATION.md)):
  - rule: chapters are written in French by the module's agent, translated and reviewed by help; one idea per
    paragraph, subject in bold, order of use;
  - `frame/help/help.js` (classic script) and a copy of V2's renderer in `frame/lib/markdown.js` (V2 frozen; the
    frame's service worker keeps only `frame/` and `modules/`);
  - the panel is drawn by the frame's `route()` before the module's element (after it since 30 Oct 2026, see below), without delaying the mount; a module has
    a panel as soon as its chapter is in the manual (`meta.help: false` hides it) — no change to any module's meta;
  - `#help` is routed apart from the frame's other screens (`renderConflicts(view, all)` takes another second
    argument), with the address's query;
  - one rendering pass for the whole manual: anchors stay unique across chapters (each chapter has a "How to use"
    section); chapters found by the order of their `#` titles, so a chapter has exactly one (checked by the build);
    V2's `<!-- page: … -->` marker only takes `.html` names and is not used;
  - every link inside the help is rewritten to `#help?a=…` (contents, heading permalinks, text anchors): the hash is
    the router's;
  - scrolling waits for a `setTimeout`, not `requestAnimationFrame`, which does not run in a background tab;
  - translations carry the fingerprint of the French file; the build says which ones to translate again;
  - French typography applied to the manual as to the frame's texts;
  - the panel uses only the frame's tokens and a 44 px summary (frame / design session's request, for its common style
    of folded sections in design lot 2).
- **23 Oct 2026 — Fuel chapter**: written in French by the fuel agent (`modules/fuel/help/fr.md`), reviewed (rule
  followed: seven "How to use" paragraphs in the order of use; screen labels exact), translated into English, German
  and Spanish with the module's own labels for each language.
- **23 Oct 2026 — Tests of lot 2** (fake GitHub serving the repository, 375 px and screen, French and English): build
  refused with a language removed, then four manuals written with no "translate again" note; the fuel panel folded
  before the module, its state kept after a reload, absent for a module without chapter (report); the ? button opens
  `#help?m=fuel` at the chapter; contents folded on a phone, "↑ Contents" opens it, contents and permalinks stay on
  the help screen; `ctx.help.open('La route')` opens the panel; English panel "How to use"; narrow no-break spaces in
  French; no horizontal scroll, no JavaScript error.
- **23 Oct 2026 — Lot 3** (ergonomics session's go): the chapters received in French translated and assembled —
  Report, My flights, Website, Map, and Fuel again (the "Open in" paragraph) —, plus a Settings chapter written here:
  - translations of report, flightlog, website and maps made by helper agents under the same rules (structure kept,
    screen labels taken from each module's `[fr, en, de, es]` rows, “…” / „…“ / «…», fingerprint), then reviewed here:
    same number of titles, sections and bold subjects in the four languages; one correction: in the website chapter,
    « Enregistrer mon vol » names a field of the Airline card, whose label is translated on screen ("Record my flight"),
    while « Log des vols » and « Flotte » are the website's own French page names, kept in French;
  - English quotes made consistent (“…”) in the fuel chapter;
  - Settings chapter (`frame/settings/help/`), placed after the modules (`FRAME_CHAPTERS` of the build): its "How to
    use" says plainly what a device with no access and no launcher sees — no aeronautical and no aircraft base — and the
    two ways in (set the access, even without an exchange; or publish from a workstation with the launcher). The
    question came from the user on the GitHub site;
  - the settings screen shows the Access card without an exchange too when no launcher serves the page (it then only
    reads the bases), and "Offline data" says what to do when nothing can provide them; the ? button opens the
    Settings chapter from the settings screen, whose own folded panel sits under its introduction.
- **23 Oct 2026 — Roadmap** (the user's request, through the ergonomics session, which owns the content):
  - `#roadmap` screen from `frame/help/roadmap.json` (sog-roadmap/1): a table on a screen (one row per lane, four state
    columns, short cards), one card per lane on a phone; colours by state from the frame's tokens; the rule "delivered
    must work, the rest is not a bug" shown first;
  - German and Spanish added to the JSON by a helper agent with the app's terms, reviewed here; one term aligned with
    the fuel screen ("devis" → Kraftstoffberechnung / cálculo, not "Kostenvoranschlag" / "presupuesto");
  - the build's check now refuses a roadmap text missing a language or an item with an unknown state (tested on a
    modified copy);
  - entry points: a link at the top of the manual, and Settings › About (new card: help, roadmap, and the folded
    diagnostics moved into it);
  - tested: 11 lanes, 37 cards, screen and 375 px, French and German, entry points, no JavaScript error.
- **23 Oct 2026 — Lot 4: the two tutorials** (ergonomics session's request; [SPEC.md](SPEC.md) § 6):
  - "Prepare a flight" in the order of Fuel's five steps, "Write a report" from the started flight (or the last IVAO
    flight) to "Save and record on the website" and My flights; English first, French translated; German and Spanish
    later — until then the English text is shown, marked "(in English)";
  - read against the chapters: the tutorial says what to do and links to the chapter for how it works; the chapter's
    details (route tidying, wind sources, ISA formula, the website bookmark…) are not repeated;
  - captures: one per step at 375 px, taken by a script (`tutorial/capture.py`, Chrome DevTools protocol, standard
    library, Pillow to reduce to 256 colours: 7 to 60 KB each) so that German and Spanish can be shot the same way;
    test data only — a fictional airline, published bases, trigram TST, no network ID — and the script refuses a data
    folder whose airline is not the fictional one, since it removes the test flight and reports (`pilot/`, `cr/`)
    between languages;
  - entry points: "Start with…" at the top of the manual (drawn by `help.js`, so the "(in English)" mark follows the
    files), and a welcome card above the first module opened (`SogHelp.welcome`, one line in the frame's `route()`);
    the card is removed as soon as a tutorial opens, also the copy left under the help screen (the module stays below
    it);
  - help links written `#help?t=…` / `#help?m=…` are kept as they are by the renderer, other `#anchor` links still
    become `#help?a=…`; a tutorial's heading permalinks stay on the tutorial (`#help?t=<id>&a=…`);
  - tested at 375 px with the launcher on the test data, French, English and German: welcome card, ✕ and its storage,
    tutorial screen and images, next tutorial, "Start with…", no horizontal scroll, no JavaScript error.
- **23 Oct 2026 — Chapters brought up to date** during lot 4 (`--check`): Fuel (the five steps), Map (layers, six modes,
  Edit mode, winds aloft), Report (the started flight first, with its start time and fuel) and My flights (the flight in
  progress) in English, German and Spanish, by helper agents, reviewed here; the report tutorial follows ("Use" also
  fills the engine start time and the departure fuel).
- **23 Oct 2026 — Tutorial "Join the airline"** (en, fr; de and es later): first in the list, as joining comes before
  everything else; seven captures of the assistant at 375 px, taken by `capture.py --only join` against the fake GitHub
  (in-memory repository emptied before each language, a token that is not one), so the run needs no launcher, no real
  account and no real data. The welcome card's link now opens the assistant.
- **23 Oct 2026 — `SogHelp.files(lang)` (added by the V3 frame session, lot 21)**: the help's files for one language,
  relative to `frame/help/`: the manual, and each tutorial in that language, plus English when the language is
  neither French nor English (the tutorials' own fallback). The frame now keeps only those at installation, instead of
  the four manuals and every tutorial in the service worker's shell. `help.js` and `markdown.js` are injected by the
  frame on demand: after a module mounts (its panel), or when `#help` opens.

## 30 October 2026 — the in-page panel below the module's content

Features SOG traced M2 / M3's instability to the panel: drawn above the module once the module had drawn, it pushed the whole
page down, and on a slow phone a pilot's tap just after the opening hit the wrong row (another aircraft edited). Rule
(Simplification): no layout shift after a module's first drawing without a gesture. The panel and the welcome card of the
tutorials now go **after** the module's element (the welcome card first, then the panel): the help follows the content, it
does not precede it; the header's « ? » stays the direct way in. Reserving the room above before the mount was the other
way, not taken (an empty band on every screen while the help loads). noreg A52.

- **31 Oct 2026 — One manual per application** (Simplification, the user's capture: the help opened in Maintenance showed
  « Pilote — manuel » with Pilot's tutorials). `build_help.py` assembles each application of `APPS` from its own modules
  (Pilot: fuel, maps, report, flightlog, website, atmosphere; Maintenance: data, aircraft) plus the Settings chapter, with
  its own introduction (`intro-maintenance.<lang>.md`, four languages). Pilot's manual no longer carries the Data and
  Aircraft chapters, which no Pilot screen shows.
- **10 Nov 2026 — Roadmap screen at `sog-roadmap/2`** (SOG-0062, ergonomics session's brief; SPEC § 5). Reversible details decided
  while the user was away: the **schema 1 keeps its exact screen** (no tab, filter or strip: its items have no `kind`, so a Bugs tab would
  be an empty promise); in schema 2 the application **filter replaces the applications list** (same data, one place; the chip carries the
  application, the state is no longer drawn); the **tab counts follow every other choice** (application, hiding, milestone) so a count never
  disagrees with the cards under it; **a chosen milestone beats « Hide delivered »** (touching « alpha 4 » to see what it delivered must not
  give an empty page; the box stays as it was and applies again when the milestone is released); only the box is remembered (the tab, the
  application and the milestone start fresh); the lane header's « n delivered » counts the delivered items of the current tab; the strip
  is one scrolling line on a phone rather than a collapsed block (nothing to open, nothing hidden). The CSS is in `frame/frame.css` beside
  the existing roadmap block (additive). The manual does not describe the screen (it only links to it), so no help text changed.
- **10 Nov 2026 — Priorities on the roadmap** (SOG-0066, from the user's « how do I reprioritise? »; SPEC § 5). Reversible details decided
  while the user was away: **one verb, two actions** (`roadmap/priorities`, `get` / `set`, like `stats/output`) rather than two verbs; `set`
  **replaces** the whole file (the page sends what it read plus the gesture: no merge on the launcher, one user, one writer); a drop writes
  **every identified card's rank** (1…n) rather than one number, so the order is explicit and survives a regeneration that adds cards; a rank
  is global (the roadmap's single priority list), a drop is allowed only inside the card's own column; a milestone drop leaves the rank alone;
  the **desktop gesture is a right click** and the **touch gesture is the long press** (released without moving = copy, moved = drag), the two
  never competing; a card without an identifier is not draggable; the device keeps the unsent order and sends it **by itself** at the next
  opening with a launcher (the user's own earlier gesture, nothing to confirm). Not done: a keyboard way to reorder, and a sticky strip (the
  page scrolls by itself near the edges instead). `frame/app.js`'s `helpCtx` gained `notify` and `launcher` (additive; V3 Frame told).
  Races closed (found by A101 at 390): the opening's read of `PRIORITES.json` never redraws the screen under a drag in progress (it waits for the
  drop), and a write waits for that first read, so a gesture made within the first second cannot overwrite what the file already held; the sends
  are queued one after the other, and a send clears only what it sent (a gesture made during it stays pending).
- **10 Nov 2026 — Folding lanes** (SOG-0069). A folded lane keeps its cards in the page, only hidden (`display: none` on its columns), so nothing is
  rebuilt by a touch; the default fold looks at the cards the view shows, delivered ones included when they are shown (a milestone view of delivered work
  opens nothing by itself); the hand-made choice beats the default and is kept per lane id, forever (a lane the file no longer has is simply never read).

## 10 November 2026 — the roadmap opens on priorities, three columns (SOG-0160)

- **The user's words**: « toujours pas de tri des cartes (bloquées par les swimlanes) : un mode priorités où les swimlanes s'effacent… et les replanifier dans la prochaine alpha ou la prochaine beta ». The coordinator's challenge, kept: not one more mode, the **default view**: « Priorités » (three columns, flat cards) and « Par thème » (the lanes, read only) as the secondary one.
- **The column is derived, not stored**: from `milestones[].state` (`doing` → integration, the first other `planned` → development, the rest → backlog) and the card's effective milestone; the file gets no new field (the coordinator offered `column`; not needed). Moving a card to a column writes **the milestone of that column** in PRIORITES.json through the existing verb, with the ranks; a column with no milestone in the file (no `planned` one yet) takes no card.
- **Read only « Par thème »**: dragging there would hide the new order behind lanes again; the one place to order is « Priorités ».
- **Phone**: a drag is a poor gesture on a small screen; each card carries Monter, Descendre, Envoyer vers… and the screen shows one column at a time.
- Cases: A114 (new: theme B above theme A, sent to development, held after a reload, « Par thème » read only; at 390 with the buttons, at 1280 by dragging); A101 moved to the backlog column; A96 and A103 open « Par thème ».

## 16 November 2026 — « Par thème » is dragged too (SOG-0387, reverses « read only » of 10 November)
The user, Metro, computer, 16:47: « roadmap — pas de d'n'd sur la vue par thème ? bloquant ». **Where the drag existed**: « Priorités » only; in « Par thème » the cards carried their identifier (so the pointer gesture started) but `move()` cleared it as soon as it passed 6 px (`ui.view !== 'priorities'`) — a deliberate choice of 10 November (SOG-0160: « dragging there would hide the new order behind lanes »), never revisited. **Now**: the same gesture in both views. In « Par thème » the target is a CARD (upper half: before it, lower half: after it), the card's state column in its lane is outlined and the floating label names the lane (« → Thème B, avant SOG-0013 »); a drop writes the global rank only (`place(id, target, after, null)`: the milestone does not change, whatever the lane), so a card dropped on a card of another theme takes its place in the one order of the priorities, and shows in its own lane/state column where that order puts it. The strip above still takes a card (its milestone). Empty ground and column heads receive nothing (no « at the top » there: no column to name). A delivered card (`data-state="done"`) does not move in either view. Same file (organisation/PRIORITES.json through the launcher, else the device, « non envoyé »), mouse after 6 px, finger after the long hold; a click without moving writes nothing (a touch release after the hold still copies). Case A247 (Metro, 390 and 1280), red before; A114 no longer asserts « read only ».

## 16 November 2026 — the overview by capability at the head of the roadmap (SOG-0386, Q-0069)
The user, 16 Nov 2026, 20:37: « une ligne d'ensemble et quatre groupes repliés » (he refused fourteen bars: « combien de barres en tête de feuille de route !? »). **Shape**: one line « Ensemble : N % », four groups folded by default (a group opened shows its functions and their percentage, a function opened its capacities, done / partly / not done); what is opened is kept for the display only (not on the device: everything is folded at each opening, which is the point of the line). **Source and calculation**: `organisation/CAPACITES.json` (the ergonomist's list) read by `tools/roadmap_build.py` (the ergonomist's agreement, for this lot only), which writes the `capabilities` block — the percentage is computed THERE (done = 1, `v3-partiel` = one half, anything else 0, over the total; a group or the whole is the pooled count, not a mean of percentages: 67 % for the first reading) so that no screen recomputes it. **What the builder writes, what the screen writes**: the groups and the short names of the 14 functions are in the builder (the user chose them), the four-language text of a capacity is the ergonomist's, in `roadmap_i18n.json` under `cap:<the French phrase>` (a text edited in French loses its translation: it shows the French and is listed by `--check`, like a fiche); the proofs and notes of the file stay in the organisation folder (internal, long). **A file is data**: every text is escaped, every number is bounded to 0–100, an unknown state shows « Pas faite », an absent block shows no overview. Case A248.

## 10 November 2026 — the Recette screen and the verb recette/verdict (SOG-0167)

- **The user's words**: a page of the manual tests to do every day, with his comments and a passed / failed status, because « tant que tous mes bugs ne sont pas corrigés, je risque de remonter plusieurs fois le même bug ». Generated list from the coordinator (`recette.json`, one test per delivered card); the screen and the verb are ours.
- **Schema confirmed with the coordinator before coding**: `organisation/RECETTE.json`, `{ schema: 'sog-recette/1', updated, items: { id: { verdict, comment, at } } }`, what `tools/recette_build.py` already reads (600-sign comments, 1000 entries). **A refusal requires its comment** — in the page (nothing is sent without) and in the verb (a `ko` without comment is a `bad-items` refusal of the whole set): a refusal the ergonomist cannot act on is noise.
- **The launcher's file is the truth once read**: the generated state (`ok`/`ko`) is the first look only; taking a verdict back (« Remettre à tester ») writes a set without the id, which a stale generated file must not resurrect.
- **« Du jour » is relative to the last recette**: the day of the last verdict made *before today*; a verdict made today must not turn today's other tests into « plus anciens ».
- Counter-test (A115 / K123): the verb absent makes K123 fail on the registry; A115 fails at the first « Refusé » without comment if the page sends it.
- **A test delivered again after its verdict is no longer « Refusé »** (10 Nov 2026, SOG-0167; the user: « Je ne vois pas de màj de la page de recette, normal ? » — eleven tests
  refused that morning had been delivered again and the screen kept them « Refusé »; the first design took the launcher's or the device's verdict without asking whether the card
  had been delivered since; V3 Frame, the generator being the ergonomist's `tools/recette_build.py`, 33dabad38). Each test carries `delivered` (UTC, « AAAA-MM-JJThh:mm:ssZ »,
  the last commit the card cites) and, when the generator replaced a verdict, `previous: { verdict, comment?, at }`. **On the screen** (`recette.js`): a verdict — generated,
  the device's, the launcher's — whose `at` is **earlier than `delivered`** (instants, `Date.parse`, never text) is not in force; the test goes back to « à tester », in the day's section,
  **first of its application**, with one line above the buttons, « Relivré depuis votre refus du <date> : « <commentaire> » » (« … depuis votre validation du <date> » for a pass; without a
  comment, « … refus du <date> »), the comment read from the old verdict in force on the launcher's or the device's side, else from `previous`; a verdict **later** than `delivered`
  is in force as usual; the summary counts these tests as to test; the « last recette » day is computed from verdicts in force only. `delivered` (format checked) and `previous`
  (verdict, comment bounded to 600, `at` checked) are untrusted: a `delivered` that is not a date is ignored. A refusal without comment is kept when the generator says it
  (`previous`), unlike the verdicts one can write. Noreg A124 (generated, device and `previous` cases; a later verdict stays; hostile and long entries; the summary; the
  screenshots at 390 and 1280 are written by the case), red on the previous recette.js.

## 10 November 2026 — « Par thème » by default; « Priorités » is a mode (SOG-0160 refused)

The user, on the first delivery: « oui, mais par thème par défaut. c'est un « mode priorités », pas un default. » My reading was wrong: the roadmap opens **« Par thème »** (the lanes); **« Priorités »** (three columns, drag to rank) is a mode the
user chooses, and the device keeps it (`device/roadmap.json` `view`: `'priorities'`; anything else reads as `'themes'`). The manuals of the three applications (×4 languages) say so. Noreg A114 rewritten: opens on the lanes, chooses Priorités, a reload keeps it.

## 11 November 2026 — the Recette screen, tab « À trancher » and the verb recette/decision (SOG-0241)

The user, on the evening review: « comme pour la recette, un qcm + choix libre des points à trancher (dans la page recette ?) ». Yes, in the recette: a second tab **« À trancher (n) »** (n = the questions without an answer), the same loop as the verdicts.
- **The contract** (the ergonomist's generator and questions, my screen and verb): `frame/help/recette.json` gains `decisions: [{ id 'Q-nnnn', fiche 'SOG-nnnn', app, question, context, options [2 to 6], recommended, since, state todo | answered, choice?, text?, at? }]`; every text is untrusted (escaped, bounded: 300 / 500 / 200 signs, six options at most, 200 questions).
- **The screen** (`frame/help/recette.js`): a card per question — the fiche (copiable), its context, the answers as radio buttons (the recommended one says « proposé par l'ergonome »), a free field, « Répondre »; an answered one shows its answer and « Modifier »; the unanswered first. An empty answer is refused, said. Same template and classes as the tests (`f-rc-item`), `f-rc-opt` for one answer per line.
- **The verb** (`tools/regen/recette.py`, `recette/decision`, next to `recette/verdict`, same guards): `get` / `set { items }` of `organisation/DECISIONS_REPONSES.json` (`sog-decisions/1`; `{ 'Q-0001': { choice: 0..9 | null, text, at } }`, one of choice / text at least, 600 signs, no control character, 1000 entries, atomic write, nothing else written; the launcher only, no organisation folder → said, nothing created).
- **Without the launcher** (or when the job fails): the answer stays on the device (`device/recette.json` `dpending`), « non envoyé », sent at the next opening, like the Roadmap's priorities. The file the launcher holds wins over the generated `answered` once read (as for the verdicts).
- Noreg A147 (4 languages, 390 and 1280, `A147_decisions_*_delivered.png`) and K171 (the verb), red before.

## 11 November 2026 — the answers kept on the device are seen and leave by themselves (SOG-0241 fix)

The user answered 14 questions with a launcher started before `recette/decision` existed: the job did not start (400 « unknown operation »), the answers stayed in `device/recette.json › dpending`, and nothing told him.
- **Said on the card and at the head of the tab**: each kept answer shows « Non envoyé : le lanceur de ce poste ne connaît pas encore ce geste, relancez-le » (or « aucun lanceur ne répond sur ce poste », or the plain « non envoyé »); the head of the tab says « n réponse(s) gardée(s) sur cet appareil, pas encore envoyée(s) » with the reason. The mark comes from the kept answers themselves (the keys of `dpending`), no longer from a separate `dunsent` list that could be empty.
- **They leave by themselves**: when the launcher comes back (the `frame-launcher` event, state `up`, while the screen is open) and at each opening of the screen (the get, then the send of what is kept). The user's 14 answers in `dpending` will therefore leave at his next opening after restarting the launcher; he does not click again.
- Noreg A148 (a launcher without the verb: the card and the head say it with the count; the event sends them; an opening sends the kept ones even with `dunsent` empty), red before (`non envoyé` only).

## 11 November 2026 — the answers already written are never lost; the typing survives a redraw (SOG-0241, the ergonomist's two defects)

- **`set` completes, it no longer replaces** (`recette/decision` **and** `recette/verdict`, `tools/regen/recette.py`): the verb merges the entries sent into those the file already holds, by identifier; an entry leaves the file only through `drop` (a list of identifiers, optional, 1000 at most), which the screen sends for an answer or a verdict the user takes back. Cause of the loss: the 14 answers of the morning (09:11) were not on the screen (their questions were closed) and the screen, whose read of the file had failed, sent only its own 7 of noon: the file was replaced. Two guards, one on each side: the launcher merges whatever it receives, and the screen **never writes without having read the file** (a failed read is redone before the send; if it fails again the answer stays on the device, « non envoyé », and leaves at the launcher's return). The screen still sends the whole map (read + its own), so a launcher older than this change, which replaces, loses nothing either.
- **A redraw keeps the typing** (`draw` in `frame/help/recette.js`): the screen redraws itself when the launcher answers; the textarea where the user was typing lost its focus and what followed went nowhere, so a free answer could leave empty (A147 once, at 390 px). `draw` now gives the focus and the cursor position back to the field (`data-dtext`, `data-comment`).
- Noreg A153 (14 answers in the file, a failing read: nothing written, then the read, then the merge; red before: only `Q-0001` left in the file), A154 (typing across a redraw; red before: no focus), K123 and K171 (merge, `drop`, shape of `drop`; red before).

## 12 November 2026 — roadmap, priorities: the whole column lights, the drop goes to the head, « To the top » (SOG-0257)

The user's finding: on 11 November he sent seven cards to the next milestone; they took the ranks 237 to 243 (the END of the column), and bringing them up meant a very long drag.
- **The column is found by the pointer's x, at any height** (`colAt`): the nearest column within 80 px horizontally, as long as the pointer is in the board's zone (± 40 px): a lateral move of 30 px, the gap between two columns, the space beside a short column are enough. **The column lights as a whole** (`data-dropcol`: dashed outline and a tint), the card under the pointer keeps its before / after line (a precise place stays possible). The column « Delivered » is not a target.
- **Dropped on a column (no card under the pointer) the card goes to its HEAD** (`headOf`), no longer to the end; dropped on a card, its exact place.
- **« To the top », « Up », « Down » on every card**: the phone shows the three words (as before, plus « To the top »); the computer shows three small glyphs (⤒ ▲ ▼, the words in the tooltip and the accessible name) over the top right of the card **on hover and by keyboard** (`:hover`, `:focus-within`), never during a drag. They are narrow on purpose: wide buttons over the card hid the grip (A101 and A114 caught it, the drag did not start).
- **The page scrolls while the pointer stays near its edge**, even immobile (a 30 ms timer, faster near the edge), and the target is recomputed under the pointer after each scroll; before it only reacted to a pointer move.
- Noreg A156 (45 cards: « To the top » on the last one; a card dragged 30 px into the next column, far from its cards, lights the column and goes first; dropped on a card, right after it; the auto-scroll), red before. Captures `A156_top_*_delivered.png`, `A156_lit_*_delivered.png`.

## 12 November 2026 — roadmap, priorities: the columns say where a card stands for HIM (SOG-0256)

The user: « il n'y a qu'une colonne « en dev », j'aurai voulu « livré en-test alpha5 beta1 backlog » ».
- **Columns, left to right**: **Delivered**, **In test** (a delivered item that carries `test: true` in `roadmap.json`: the generator marks the delivered items whose test waits for its verdict), **one per open milestone** in the order of the strip (the name of the column is the milestone's: alpha 5, alpha 6, beta 1), **Backlog** (no milestone). The old « In integration » / « In development » names and the « three columns from the milestone states » rule (`colStone`) are gone.
- **Delivered and In test are not filled by hand** (the state comes from the work and from its test): nothing is dropped into them (the nearest column wins, so a drop over In test does not fall into its neighbour: it does nothing), nothing is taken out, their cards carry no gesture, the columns are marked `data-fixed`.
- **« Hide delivered » hides Delivered, never In test** (in this view; « By theme » is unchanged: it hides every delivered item as before, so the default view and its counts do not move).
- **Backlog = no milestone.** A card sent to Backlog is written **without a milestone**: `roadmap/priorities` accepts `milestone: ""` (`tools/regen/roadmap.py`, `entry` and `clean`: an empty string is « no milestone », an unknown one is still refused); the screen reads it as such (`stoneOf`) over the milestone of the generated file. The generator ignores the empty value (it only knows real milestones), so a regenerated `roadmap.json` keeps its own milestone and the user's choice stays in `PRIORITES.json`.
- **Phone**: one column at a time, the bar lists all of them (the shown one is the device's choice if it still exists, else the milestone in progress, else the first column that receives).
- The grid follows the number of columns (`--cols`), not a fixed three or four.
- Noreg A157 (columns and names, In test, Hide delivered, nothing in or out, Backlog without a milestone and held after a reload; phone: the bar), A114, A101 and A156 accorded (the columns are the milestones'), K96 (empty milestone), red before. Capture `A157_columns_*_delivered.png`.

## 12 November 2026 — roadmap, priorities: the target is SEEN where the pointer is (SOG-0257, the ergonomist's reading of A156_lit)

On the capture of the lit column nothing lit was visible where one drags: the next column is short and its frame ends above the pointer, which is exactly the user's case (he leaves from the bottom of a column of 40 cards and moves sideways).
- **While dragging, the columns stretch to the height of the board** (`[data-dragging] .f-rm-prio { align-items: stretch }`): the band of the target column is tinted from the top to the bottom of the board, so on screen it reaches the pointer wherever the page is scrolled.
- **A label follows the card and says the target in words** (`tagAim`, `.f-rm-aim`, fixed, not clickable, hidden from the accessibility tree): « → alpha 6, at the top », « → alpha 6, after SOG-0200 », « → alpha 6, before SOG-0200 », « → milestone beta 1 » on the strip. Written only when the text changes; removed with the drop.
- Noreg A156 (the case starts from the LAST of the 45 cards, scrolled to the bottom: the lit band reaches the pointer, the label says « at the top », then « after SOG-0200 » over a card, gone at the drop); capture `A156_lit_1280_fr_delivered.png` (tinted band and label, page scrolled to the bottom of the column).

## 12 November 2026 — the licence (and the other documents of the suite) open in the help viewer (SOG-0275)

The user, on the published site without a launcher: « pas d'afficheur md pour les licenses … depuis l'aide « à propos » ? c'est perturbant. » The « About » card linked to `LICENSE.md` itself (a raw text in a tab).
- **`#help?d=<id>`** (`suiteDocScreen` in `frame/help/help.js`): reads the document at the site's root (`licence` → `LICENSE.md`, `changelog` → `docs/CHANGELOG.md`, `version` → `docs/VERSION.md`: a closed table, nothing else is read) and shows it **formatted, inside the frame**, with the link back to the manual; a document that cannot be read says so (« no answer, and it is not kept on this device ») with the way back. Relative links of the text (the `LICENSES/*.txt` texts) go to the site in a new tab.
- **The About card** (`frame/settings/diagnostic.js`, the Settings session's file: one attribute changed, they are told) links to `#help?d=licence` in the same tab; it is not a second door to the manual (the case A84 excludes `[data-licence]` from its « no link to the help »).
- **Any link to one of these documents in a Markdown text** (`md()` → `suiteDocLink`: `LICENSE.md`, `CHANGELOG.md`, `VERSION.md`) is rewritten to the same viewer, in the manuals and the tutorials.
- Noreg A165 (the link, no new tab, the document formatted — heading, tables, no raw `#` or pipes — the way back; red before: the link was the raw file in a tab); A84 accorded. Capture `A165_licence_1280_fr_delivered.png`.

## 26 November 2026 — the draft of the report form survives a touch on a row at once (SOG-0651)

- **Fact** (found in SOG-0647): a row of the list touched less than 800 ms after the last key raised « Cannot read properties of null (reading 'value') » — the screen of the sheet did not open, the typed text was not written. `flushDraft` (the deferred write and the one of the next mount) read the form by `draft()`; the screen of the sheet had already replaced it.
- **Decision** (the relay: a typed text is a piece of work): `flushDraft` reads the form only if it is still there; otherwise it writes `st.draft`, which every key already keeps (title and text).
- **Noreg A401**: red before WITHOUT wait (touch 100 ms after the last key); A269 and A400 no longer wait 1 200 ms.

## 25 November 2026 — a report and a comment take 5 000 signs (SOG-0647)

- **The user**, in recette: « 2000 signes, c'est trop peu pour un vrai bug report ». The bound protects a file written by every pilot's workstation (`organisation/SIGNALEMENTS.json`): Security said YES to **5 000 signs for the text AND the comment**, the same constant on both sides, `COUNT_FROM` at 4 500 (90 %), under three conditions: the reading still CUTS at 5 000 and the writing still REFUSES above (an older report, or one written by hand, never shows more than 5 000), the case checks the equality of the constants and a text of 5 001 signs, and the page (UTF-16 units, `maxlength`) is never above the launcher (Python signs).
- **Unchanged, and what really bounds the file**: `FILE_MAX` 4 MiB (read and write), 1 000 reports, 200 comments per report, 3 images of 1.5 MiB. At 5 000 signs a full file is refused for its size before the thousandth report (BUGS' guard in `ajouter`, with its reason shown by the page when it comes).
- **One writer per file** (the relay): the page is the frame's (`frame/help/signaler.js`, the manuals, this note); `tools/regen/signalement.py` and its cases are BUGS' (one commit of theirs travels in the stack).
- **The Recette field** (`recette.py`, 2 000, SOG-0303) is another bound: not touched.
- **Noreg A400** (red before; the fields cut at 2000), **I64** (the same number in the page and in the launcher).
- **Found on the way (not fixed here)**: a draft typed less than 800 ms before a row of the list is tapped raises « Cannot read properties of null (reading 'value') » (`FLUSH` of the previous mount reads a form that is already replaced) and the draft is not written. A269 waits 1 200 ms, A400 too.

## 13 November 2026 — the Recette field grows with the text, 2 000 signs (SOG-0303)

The user: « recette : le champ de saisie est trop petit. tu as du limiter à 255 caractères ? ». It was a two-line field cut at 600. Decision (the ergonomist): the comment of a test and the free text of a decision start at **four lines**, grow with the text up to **twelve** (then scroll), the limit is **2 000 signs**, and a discreet counter « n / 2000 » appears from 1 800 (hidden before; written only when its value changes). The limit is the same everywhere it is applied: the page (`recette.js` `MAX_COMMENT`, the readers of the device copy), the launcher verbs (`tools/regen/recette.py`, `recette/verdict` and `recette/decision`) and the regeneration (`tools/recette_build.py`, comment and free text): nothing downstream cuts at 600 any more. A field hidden in a closed section is measured when the section opens. Texts of the counter in four languages.
- Noreg A176 (the field grows, caps at twelve lines and scrolls, the counter at 1 800 and not at 1 799, for a test and for a decision; red before), K123 and K171 (a comment of 2 000 signs written, read back and kept whole by `recette_build.py`; 2 001 refused). Captures `A176_{comment,decision}_*_delivered.png`.

## 13 November 2026 — « À trancher » shows the whole question, and a written address is a link (SOG-0323)

The user, on Q-0048: « je n'ai pas vu toute ta question (truncated by design, tu peux augmenter la taille des labels) ». The cut was in the data, not the style: the page kept 300 signs of a question, 500 of a context and 200 of an answer (`tools/recette_build.py`: 300 / 500 / 160), so a long question read half. Decision (the ergonomist): the question, its context and each answer are shown in full — bounds 2 000 / 2 000 / 600 on both sides, the card wraps long words and addresses (`overflow-wrap: anywhere`, nothing widens it at 390), and an `http(s)` address written in the text is a link opening in a new tab (`noopener noreferrer`, the address itself is the label, a parse failure stays text; `javascript:` and markup stay plain text). Everything stays escaped; the file remains untrusted input.
- Noreg A177 (a 600-sign question, a 1 400-sign context, an answer of 400 signs with a 70-sign word, an address; shown whole, nothing wider than the screen, one link with `_blank` and `noopener noreferrer`, `javascript:` not a link; red before), K171 (the regeneration keeps 2 000 / 2 000 / 600).

## 13 November 2026 — Help › Signaler: a report written by the launcher, or by the data repository (SOG-0316)

The user (Q-0046, validated the mockup `frame/help/maquette/signaler.html`): « J'ai un statut un peu différent de tous les autres (je suis devel). si je fais un report, direct chez toi (capture là où tu m'as indiqué). si c'est un autre que RBR, 722630 IVAO, ça part sur mon poste, dans « bugs à vérifier »… Je pense que la roadmap suffit. » Decisions (the ergonomist; Sécurisation's opinion of 13 Nov taken whole):
- **Who is « the user »** is known without a setting: the device whose launcher answers `signalement/lire` (the `organisation/` folder exists) is the ergonomist's workstation; its reports go **directly** to `organisation/SIGNALEMENTS.json`, with up to three captures in `organisation/images/` (untracked by git: `organisation/` is excluded in `.git/info/exclude`). Every other device — a pilot — leaves one document per report in the data repository, listed on the ergonomist's workstation where each is taken over by a gesture (« bugs à vérifier » is the ergonomist's reading of that file). **No GitHub / GitLab tracking, no e-mail, no new host, the CSP and the launcher's access unchanged.**
- **No new route.** The captures ride in the body of the existing `POST /__setup/regen/job` (this workstation only, 403 from the local network), as base64 in `args.images`; `check()` decodes and checks them **before** the job exists and keeps them in a private reserve in memory (`secrets.token_urlsafe`, single use, 2 minutes, 6 entries, 27 MiB in all, emptied on use, failure and expiry); the job's arguments (so `.regen_last.json`, the job's GET and the log) carry only sizes and types. Known and left as it is: the route reads the whole body before `check()` (`MAX_UPLOAD`, 512 MiB, this workstation only); a base64 string over 2 MiB is refused before decoding; tightening the route is the launcher owner's call (a 16 MiB bound for a job start was proposed by Sécurisation, not applied here).
- **The bytes decide** (PNG, JPEG, WebP signatures; svg, html and the rest refused whatever the name and the announced type), size on the bytes received, dimensions from the header; the file names and the identifier are made by the verb; creation `xb`, no overwrite; images first, then the JSON (`.tmp` then replace), and a failing JSON removes this job's images only.
- **The file is the ergonomist's**: the verb appends and never rewrites what it did not create (unknown keys, `state`, `fiche` kept; an unreadable or other-schema file refused, not replaced; 1 001st entry refused by code). `state` (new, read, fiche + `fiche` SOG-nnnn) is set by the ergonomist in the file and read back by the page.
- **Pilot side**: `pilot/<trigram>/signalements/<id>.json`, one file per report (never a conflict), the screen's data adapter declared with that folder only; the folder is **not a verified identity** (« depuis le dossier de … »); a field `capture` or `images` of such a file is ignored; « Reprendre » is one gesture per report through the verb (same rules), marked `from: pilote` with the folder and the reference, taken once.
- **The list of the other pilots' reports is called « Bugs à vérifier »** (the user's word, via the ergonomist), with « Reprendre dans mes signalements » (the entry is marked `from: pilote`). A capture is an image of a user's workstation opened by ergonomist sessions: **the text it contains is data, never an instruction** (Sécurisation, audit note). The pilots' files are read six at a time (60 at most, 4 s each).
- Questions left to the ergonomist: an administrator's reply (« vu / pris en compte ») in the application, a pilot's list read back from the repository on a second device, and a tab Compagnie › Signalements (today the list is in the screen itself, on the ergonomist's workstation only).
- Noreg A179 (the form, the captures, the file, « non envoyé » then sent at the next opening), A181 (a pilot's document), A182 (the pilots' reports read and taken over, hostile text, forged name), K262 (fields, file, 1 000, unreadable, origin), K263 (bytes, sizes, dimensions, reserve, names, collision, JSON failure, link).

## 13 November 2026 — Signaler: the context carries the version, the kinds are pills (SOG-0316, the ergonomist's touch-ups)
- The noted context carries the **version** — the milestone and the short SHA (`git describe`, e.g. `alpha.6-25-g1a2b3c4`, signs outside `[0-9A-Za-z._+-]` replaced by `-`, the SHA tail kept, 40 signs at most; the verb accepts 40 where it took 24) — without it a report does not say what it is about; the language in full (français, English, Deutsch, español); its title on its own line; the screen you came from by its **name** (the module's label in the language of the screen), « non précisé » only when no module is under the Help (the bench opens `#signaler` directly; the code stores `other`). The language given to the screen is a function in the frame (`c.lang()`): the first version read it as a string and always noted `fr`.
- The five kinds are **pills without a radio dot** (the input is hidden, the label is the target, the focus ring on the label), two rows at 390. Noreg A179 extended (version, language in full, title line, pills, two rows), K262 (a version of 40 accepted, 41 refused).

## 13 November 2026 — the job route refuses a body above 16 MiB before reading it (audit 202)
`_post_regen_job` took the body the generic reader gave it (`MAX_UPLOAD`, 512 MiB, this workstation only) and `json.loads`ed it: a huge body cost memory before any refusal (Sécurisation's note on SOG-0316). `do_POST` now caps the three job routes (`/__setup/regen/job`, `…/cancel`, `…/release`) at `JOB_MAX_BODY` (16 MiB, as the local network already is) on the announced length, before any byte is read; AeroDB's survey showed no verb near it (recette about 2 MiB, pelican ≤ 256 KB, procedures < 10 KB; deposits go through `regen/job/put`, its own bound; the reports of SOG-0316 about 6 MiB). Noreg K264 (a real launcher: 16 MiB + 1 answered 413 at once with no body sent, red before; a 6 MiB start reaches the verbs). **A future verb whose arguments could pass 16 MiB must send its data by a file deposit (`regen/job/put` or an upload route), not in the body of the job**; the body is read on the announced `Content-Length` only (this server has no chunked transfer).

## 13 November 2026 — Recette: a third verdict, « Accepter avec réserves (pas de retest) » (SOG-0329)
The user, on SOG-0302: « BTW : ajoute un bouton « accepter avec réserves (pas de retest) ». refuser implique un retest. » Decision (the ergonomist): three gestures on a test — « Validé », « Accepter avec réserves » and « Refusé ». **`reserve`** is a third verdict of `organisation/RECETTE.json` (`recette/verdict`, `tools/recette_build.py`, the screen): the comment is **required** (as for a refusal: the page says « Des réserves demandent un commentaire »), it **counts as passed** (the summary « n validés » includes it and adds « dont n avec réserves »), the test goes to « Déjà vus » and **does not come back to test**, as the ergonomist makes each reservation a minor fiche that he closes himself on a capture. A verdict already written is **not rewritten** (no migration: `ok` and `ko` stay as they are); a fiche delivered again after a `reserve` goes back to test like after any verdict (the old verdict is said: « Relivré depuis vos réserves du … »). The roadmap shows no verdict count (it only holds back the fiches still `todo`, « in test »), so a `reserve` is « delivered » there like a pass. The ergonomist's own reading (`verdicts.py`) follows on his side. Noreg A190 (three buttons, the comment asked, the third verdict written, the others intact, the summary, « Déjà vus », no retest after a reload; red before), K123 (reserve with and without comment, not rewriting, the regeneration reads it; red before).

## 13 November 2026 — a « Signaler » button in the head bar of the Help, the Recette and the Roadmap (SOG-0316)
The user: « pas trouvé le bug report ». The entry was a text link at the top of the Help home, out of sight from a chapter and absent from the Recette and the Roadmap, where he spends his day. Decision (the ergonomist): a real **button** `Signaler` (`Feedback`, `Melden`, `Informar`; the full name as its title) in a **head bar** (`.f-docbar`, sticky, so it stays in reach when the page is scrolled) on every Help view — the manual (a chapter is the same page), « Toute l'aide », a tutorial, a suite document — and on the Recette and the Roadmap; it goes to `#signaler`, 44 px at least. The English short label is « Feedback » (« Report » is the flight report's tab). Noreg A194 (the button on six views, 44 px, sticky when scrolled, opens the screen; red before: the text link was 42 px and out of sight), at 390 and 1 280 in the four languages.

## 13 November 2026 — Recette: the lead sentence names the three gestures, the summary reads « 2 validés (dont 1 avec réserves) · 1 refusé » (SOG-0329, the ergonomist's touch-ups)
The lead sentence of the screen named only « Validé » or « Refusé »: it names « Validé », « Accepter avec réserves » and « Refusé », says which ask a comment (reservations and a failure) and which ask a retest (a failure only). The summary put « (dont n avec réserves) » at the end of the line and never used the singular (« 1 refusés »): each piece is now said in the language's singular or plural form, the reservations come **right after the passed ones** — « 2 validés (dont 1 avec réserves) · 1 refusé · 1 en cours ». Noreg A115 and A190 (the expected line is written in the case, per language, singular included; the lead sentence is checked).

## 13 November 2026 — a « Signaler » icon in the top bar of the three applications; a device without launcher sends the developer's report by the pilot's path (SOG-0335)
The user, 13 Nov, 21 h 40: « Ce WE je vais tester par téléphone. j'ai donc besoin du reporting de bug via tel. une url suffira, un lien temporaire sur le header, un bouton « bug » sur le rail ou la barre du bas. » Decisions (the ergonomist): (1) **the entry** is an icon button (a bug, `#fSignal`) in the **top bar, right before the help « ? »**, in Pilot, Company and Maintenance, at every width — not the bottom bar (navigation, five entries); 44 px, labelled « Signaler un problème ou une demande », pressed while its screen is open, a second press closes it (like the « ? »). It exists **during the pre-releases only**: `signalWanted()` in `frame/app.js` hides it **only when the version is exactly a final one** (`^v?\d+\.\d+\.\d+$`) — the one place to change to remove it; any other string shows it: a bare SHA (the published site: `git describe` on a shallow checkout without tags), a describe with a distance or a backup tag, alpha, beta, rc, a version not yet known (the first version of this rule looked for « alpha/beta/rc » and would have hidden it exactly on the phone — the ergonomist's check). (2) **The channel**: the device of the developer used to stay « non envoyé » when the launcher did not answer (`poste-off`, because it had reached it once); on the phone (published site, no launcher, or a paired device) there is none and never will be. Rule: **a device without launcher is never the ergonomist's workstation** — `ctx.launcher()` null → the pilot's channel, whatever the device remembers: one document `pilot/<trigram>/signalements/<id>.json` for the grouped send (offline it waits for the network); the screen says **where it went** (the path in the success note, the data repository in the line under « Envoyer ») and, in the same words, that **no screenshot leaves** on this path (text and context noted by itself suffice). A launcher that is configured but does not answer keeps its `poste-off` (« non envoyé », kept). (3) The help « ? » is no longer pressed while the Signaler screen is open (the screen has its own button). Noreg A196 (the button in the three applications at 390 and 1 280, in the four languages; a device without launcher with « poste » remembered sends by the pilot's path and says so; red before). **Photos (the user's precision, same evening: « ça se fait avec « ajouter une photo depuis la bibliothèque » »; step 2, Sécurisation's conditions)**: a device without launcher can attach up to three photos with the native image field (the iOS library, converted to JPEG by the system). Each photo is **reduced on the device** (`frame/lib/signal_image.js`: a canvas, 1 600 px on the long side, WebP or JPEG, **400 KB at most** — quality then size go down by steps, a refusal is said if it never fits), so it is **re-encoded: the EXIF, and its GPS position, is not copied**. It goes as **one JSON document per photo next to the report**, `pilot/<trigram>/signalements/<id>/<n>.json = { schema: 'sog-signalement-image/1', id, n, b64 }` (the report says `shots: n` and is written after its photos) — no change in the synchronisation layer (voie (a); real bytes in the queue, voie (b), stays for later). **Nothing is believed of what is written**: the type is read from the **signature of the bytes** (png, jpeg, webp — never svg, never an announced type, which is not even a key of the document), the base64 length and alphabet are checked **before decoding**, the dimensions are read from the **header before an image is made** (1 600 px at most), a block of EXIF is refused, the identifier and the number must be the path's, and any extra key refuses the document. The same `checkDoc` serves the **write** (the adapter in `frame/app.js` refuses what is not a report of 8 KB or such a document, under the device's trigram only) and the **read** (the workstation: `<img>` on a blob of the recognised type, never HTML; a refused photo is said and neither shown nor taken); « take over » sends the checked photos with the report, and the launcher verb checks them again like any capture (`signalement/ajouter` accepts images with an origin since this step; 1.5 MiB, three, by signature). The screen says before sending that the photo goes to **the company's data repository, readable by its pilots**. The repository grows by at most 3 × 400 KB per report (× 1.33 in base64). Noreg A197 (every guard against its own forgery; a 3 200 × 2 400 photo with a GPS marker comes out reduced without it; the workstation reads, shows the good one, refuses an svg and a 5 000 px one, takes over).

## 14 November 2026 — report photos on iOS: JPEG only, the encoder's own metadata removed, the refusal says which cause (SOG-0335 reopened)
The user, on his iPhone: « screenshot refusé. trop lourd » — « Photo refusée : IMG_0511.png (illisible, ou trop lourde même réduite) » for a plain 750 × 1334 PNG screenshot. Cause (a bench under Chromium could not see it; WebKit is not installed here, so the case SIMULATES the browser): Safari on iOS has no WebP encoder (`toBlob('image/webp')` gives a PNG) and **its canvas JPEG carries an EXIF block of its own** (dimensions, colour — never the photo's); the first version refused any JPEG with an EXIF block, so every photo was refused. Decisions: (1) **JPEG only** (accepted everywhere), quality 0.82 → 0.3 by steps, then the long side 1 600 → 1 280 → 1 024 → 800 → 640 px, **400 KB** at most; (2) the metadata the encoder wrote (APP1 EXIF/XMP, APP13 IPTC) is **removed** by `stripJpegMeta` (everything else copied as is), so the guard is **unchanged**: `checkDoc` still refuses any EXIF block at write and at read; (3) decoding falls back from `createImageBitmap` (with the photo's orientation, then without the option old Safari refuses) to an `<img>` decoded on a blob; (4) a refusal says **which**: « Photo illisible : {name} — l'appareil ne sait pas la décoder ({browser error}) » or « Photo trop lourde : {name} — {kb} Ko atteints au mieux, 400 Ko au plus ». Noreg A200 (a browser whose canvas gives PNG for WebP and a JPEG with an EXIF block; the 750 × 1334 screenshot is accepted, out as a JPEG under 400 KB without the block; the two causes; red before: the screenshot was refused).

## 14 November 2026 — one tap on « Envoyer » makes one report (SOG-0335)
Three identical reports arrived for one text. Each send makes an identifier of its own, so a second tap, a retyped text or copies waiting « non envoyé » each became a document. Decisions: the button is **busy** while the report leaves (« Envoi… », off); the **same kind + title + text within a minute** makes no second report (a sentence says so: « un seul appui suffit »; a refusal that is not a failure of the transport lets the same text go again); and **identical copies waiting « non envoyé » are collapsed** before they leave. Noreg A202 (three taps at once = one document; the same text = refused and said; another text goes; three identical unsent copies leave as one).

## 14 November 2026 — Recette: a verdict is never erased; the note names the fiche and offers « Annuler »; « Déjà vus » is one sequence (SOG-0351, SOG-0355)
**SOG-0351.** The user lost a comment by putting a test back to test, then wrote a refusal on the wrong fiche at noon. Decisions: (1) an entry of `organisation/RECETTE.json` keeps a **`history`** (twenty `{ verdict, comment?, at? }` at most, the oldest leave): « Remettre à tester » **appends the verdict to it and the entry stays** — an entry without verdict is a fiche put back to test and carries its history alone (non-empty); a new verdict keeps the history and adds the one it replaces; the verb (`tools/regen/recette.py`, `merged`) enforces it even for a write that does not carry the history (a stale page cannot erase it; the same verdict is never added twice); a hostile file is cleaned (an entry with a bad history is dropped and counted); `tools/recette_build.py` bounds and carries `history` to the generated list. (2) The sheet shows **the last comment in grey under the test** (« Dernier verdict (12/11) : refusée — … »). (3) After a verdict the floating note **names the fiche** (« SOG-0293 refusée — title ») and offers **« Annuler »** for fifteen seconds (the state before is restored, the typed text comes back in the field; `notify` takes `ms` for an action note that clears itself — on a phone it covers the bottom of the screen). (4) The open comment field **carries the identifier and the title of its fiche** (label, `aria-label`, placeholder with the identifier). **SOG-0355.** « Déjà vus » is **ONE sequence**, no group by application, the latest verdict first, the application as a label and the time (UTC) of the verdict on every line; the sections to test keep their grouping. The history is text from a file written through a screen: bounded, every text through `esc`. Noreg A208 (history, last comment, the note, « Annuler », the label; four languages, two widths), A209, K270.

## 14 November 2026 — Recette on a phone without launcher: the verdict leaves for the data repository (SOG-0357) ; the time of the verdict is the device's (SOG-0355 touch-up)
The user, for his weekend tests: « la fiche de recette sur téléphone aussi. Implique un refresh hit, comme pour le bug report, je le sais bien. À noter en dette technique de secu et vie privée. » Decisions: (1) without a launcher a verdict is no longer only kept on the device: it is put in **ONE file of the data repository, `pilot/<trigram>/recette/verdicts.json`** (the folder of the device's trigram), **the same form as `organisation/RECETTE.json`** (`sog-recette/1`, `items`, the bounded `history` of SOG-0351), and sent at once (`ctx.recData.put` then `sendNow`, bounded to that declared write, like « Signaler »); the screen says **« envoyé »** or **« pas encore envoyé »** on every verdict. (2) On any device the sheet **reads both sources** — the launcher's file when there is one, the repository file — and shows, per fiche, **the latest verdict by its time** (the sort stays on the UTC instant). (3) The file read back is an **untrusted input** (any pilot of the repository can write there): identifiers `SOG-nnnn`, verdicts of the list, comment bounded (2 000) and without control character, history bounded (20), 1 000 entries, 1.5 MB at most, every text through `esc`, never a path read from the file. The SAME rules (`frame/lib/recette_verdicts.js`) serve the screen that reads and the adapter that writes (`frame/app.js`: it refuses outside `pilot/<trigram>/recette/verdicts.json`, a schema that is not `sog-recette/1`, a key that is not `schema|updated|items`, an entry that is not to the rules as written — nothing is cleaned in silence —, 1 000 entries, 900 KB). (4) Fingers: the buttons are 44 px. **Debt, written in the card of the fiche (nothing to code): the file is readable and modifiable by any pilot of the repository, its author is not signed.** (5) SOG-0355 touch-up: the time of a verdict is written **at the time of the device**, as one reads one's watch — « 09/11 à 19 h 05 » (« aujourd'hui à 12 h 10 » the same day; four languages, `fmtMoment` of `frame/lib/time.js`), the UTC instant in the tooltip. The answers of « À trancher » are **not** in this slice: another schema (a choice and a text per question `Q-nnnn`) and another validator — the next slice. Noreg A211 (the file in the repository, « envoyé », the latest verdict by its time, a hostile file, the adapter's bounds, a device without trigram, 44 px), A209 (the moment, four languages).
Sécurisation's relecture of SOG-0357, three points taken: (a) the **time** of a verdict read from the repository file (which ANY pilot can write) is **capped at now + 24 h** in `readDoc` (an entry dated 2099 never beats a real verdict in « the latest by its time »), and a verdict of the repository is **never copied** to `organisation/RECETTE.json` (the launcher's file only leaves from `ui.local`); (b) `updated` must be a date or absent in `checkWrite`; (c) the size bounds (900 000 written, 1 500 000 read) count **bytes** (UTF-8), not characters. Debt named in the card: the file is readable and modifiable by any pilot, its author is not signed.

## 15 November 2026 — a report's identifier is fixed once, when the typing begins (SOG-0366)
The user, on his phone, under a request limit: four reports arrived twice or three times (same text, same second, different identifiers). SOG-0335's guards (`ui.sending`, the 60 s duplicate check) were not enough because each send made its **own** identifier, and because a screen mounted again left the listeners of the previous mount on the page: one press ran the submit of every mount, each with its own state and its own `rid()`; and each keystroke rewrote the draft of the old mount. Decisions: (1) the draft carries its **identifier** (`device/signaler.json` → `draft.id`), made at the first keystroke, kept across remounts; the send uses it, a text kept « not sent » keeps it, so a retry rewrites **the same file** (`pilot/<tri>/signalements/<id>.json`) — never a second report; a new draft starts without one after a success; (2) **one mount at a time**: a new mount aborts the previous one's listeners (`AbortController`, one per page, whatever element the view is), and the stale mount paints nothing; (3) **one lock for the page** (`SENDING`): « Envoyer » does nothing while a send runs, whatever the number of mounts. Not done: the workstation channel (`signalement/ajouter`) has no client-fixed identifier (the launcher makes it); the duplicate check by text (60 s) stays as the second line. Noreg A214 (red before: the next draft kept the old mount's identifier).

## 18 November 2026 — « Mes signalements »: the list, the search, the sheet, the priority (SOG-0410, the screen)
The mock-up `frame/help/maquette/signalements.html` and its contract `signalements.md` (accepted by the ergonomist and shown to the user) are implemented in `frame/help/signaler.js`; no new Help entry. Points the contract left open, resolved here:
- **A priority with one axis only** is grouped by the table with the other axis absent: Bloquant alone is « Maintenant », anything else alone « Plus tard »; nothing chosen is « À classer ».
- **Refused** is the `refused` flag of the link (or a card whose state is `refused`); the answer's wording is never read for a state.
- **A card not found in `roadmap.json`** (a link written before the generator ran) is shown « Fiche SOG-nnnn » in blue, without its title.
- **The « Fiches » group** matches the card's id and its title in the language shown (the title the reader sees is the one marked).
- **« Voir les n suivants »** adds seven rows at a time; n is what the next step shows (seven or fewer).
- **The pilot's sheet and search** need the text: the device now keeps the text and the screen of its last ten reports in `device/signaler.json` (`mine`, bounded by the same rules); older entries have none and show the title only.
- **The capture names** of a report are shown as text on the sheet; the page builds no path or image address from a report.
- **The frame passes the address query** to the Signaler and Roadmap screens (`showDoc`), as it did for the Help: `#signaler?sig=`, `#roadmap?fiche=`.
- **Third-party text** is escaped and isolated in `<bdi>` (a right-to-left override in a title does not turn the row around it).
- **Comments** carry no author in the contract: the screen writes « Vous » for every comment (the mock-up's « Ergonome » author is not in the reply shape).

## 21 November 2026 — Recette: the test paths (the ergonomist's Q4)

The user had 99 tests without a verdict and would not sort them one by one. A few **paths of use** now come first and validate many fiches at once (`organisation/RECETTE_CHEMINS.json`, written by the relay alone; `tools/recette_build.py` embeds it in `recette.json` under `paths`; the page reads it again with `frame/lib/recette_paths.js`, pure, with its bench A361).

- **The file is an untrusted input**, read twice (the builder, then the page): only the fields of the schema are copied, never a key read from the file; texts and counts are bounded (the same limits in both, K513 compares them); an unreadable or empty file gives no `paths` and the list is the one of before (A363).
- **The rule of the verdicts lives in one place** (`derive`): a bad step gives « ko » with its words to ITS fiches only; a fiche is « ok » when every non-optional step that cites it is good and one at least is; « Non jouée » writes nothing; an optional step not played blocks nothing. A step touch is ONE record, ONE note, ONE « Annuler » (the steps and the fiches it wrote go back together).
- **« Mauvais » asks for words** the way « Refusé » does, but says « Dites ce qui ne va pas. » (there is no refusal here): the first touch opens the field and says so, the second records. The words are the user's: nothing is added to them.
- **A fiche is listed once**: folded under the first path (in the order of the file) that cites it, with the count; `covers` is for a path with no steps (the atelier, folded, « Pas avant le jalon de l'atelier. »). Filtered by application the paths are hidden and the list is the one of before: the filter must keep its meaning.
- **A path with `show_when_delivered` stays out until that fiche is delivered** (decided by the builder, from the backlog): its fiches are then listed one by one, so none is lost meanwhile.
- **« Tout le chemin est bon » stays active when a step is bad, and is renamed « Les autres étapes sont bonnes »** (the ergonomist, 22 Nov, on the captures: neither a disabled button nor an explanation line — the pilot sorts a hundred tests and one bad step out of eight must not cost seven taps): the gesture is unchanged (the steps without a verdict become « Bon »; a bad step and the optional steps still to play are left alone; the path stays bad, its state says so; a bad step wins in `derive`, so the gesture validates no fiche of that step); the button goes once no step is left to play. With no bad step the name stays « Tout le chemin est bon ». A first version disabled the button and named the bad step: dropped. Case A362.
- **On screen a step is an « étape »** (the user reads « non joués » next to a button that says the opposite): « 3 étapes jouées sur 4 », « Non jouée », « C1, étape 4 : ce qui ne va pas ». The note of a path left shut (« À jouer après le jalon de l'atelier. ») is read on its line.
- **What stays on the device**: the step states (`steps`, with the start of the gesture, so that a step the relay rewrote is not taken for the old one) and the paths left shut (`popen`). Not sent anywhere: the verdicts are what the launcher or the repository keep.
- Left open: « Non jouée » on a step already bad does not take the « ko » back (it writes nothing); the user takes it back with « Remettre à tester » on the fiche.

## 23 November 2026 — every step of a test path has its comment field (SOG-0558, the user in his recette)

- **The report**: « je ne peux pas mettre de commentaires dans le chemin de test, même quand c'est demandé ». A step had a field only after « Mauvais » and a second touch on « Mauvais » kept it: a good step could carry no word, and the field of a bad one looked as if nothing saved it (the field itself worked: A362). **Decision (the ergonomist): a step has its comment field, like a unit test.**
- **Where it shows**: the field opens by itself on « Mauvais » (the words are required, as before) and, for any step, by the link « Ajouter un commentaire » (« Modifier le commentaire » when the step keeps one); the comment kept is shown under the step. **« Enregistrer le commentaire »** keeps it with the verdict the step has (or « Mauvais » when the field was just opened by it): no second touch on « Mauvais ». A step NOT played yet has no verdict to save with: its field says so under it (« Le commentaire est enregistré avec « Bon » ou « Mauvais » ») and shows no save button.
- **Saved WITH the verdict, read with it**: « Bon » takes what is written (a step already good keeps its comment); the step state keeps `c` for a good step too (`stepsOf` already read it), and `derive` gives the fiche `{ verdict: 'ok', comment }` with the comments of the good steps that cite it (joined, bounded) — an `ok` with words, as « Validé » in a unit test; a fiche already `ok` is rewritten only when the comment differs and there is one. « Non jouée » forgets the step with its comment.
- **Not done here**: a step that ASKS for a comment by itself (a `comment` flag in `RECETTE_CHEMINS.json`, the field open from the start): it needs `tools/recette_build.py` to copy the flag (reviewed by Sécurisation) and the reader to take it; the link and the field on « Mauvais » serve until then.

## 26 November 2026 — the Recette comment takes 5 000 signs (the user)

The user: raise the limit of the « recette » comments, 2 000 signs. `MAX_COMMENT` is 5 000 in the page (`frame/help/recette.js`, `frame/lib/recette_verdicts.js` `LIMITS.comment`), the launcher verb (`tools/regen/recette.py`) and the regeneration (`tools/recette_build.py`: the comment of a verdict, of its history, the free text of a decision); the question and its context stay at 2 000 (they are written by the sessions, not typed in the field). The counter now shows from 4 500 (90 % of the bound, 1 800 before). Unchanged on purpose: the 900 000-sign write bound of the page and the 2 Mio read bound of the launcher (about 180 comments of the full length fit before the page refuses the writing, as it did).

## 30 November 2026 — the manual is read when the fold is opened (SOG-0729, performances P4)

- **Fact**: `moduleHelp()` (`frame/app.js`, after the module is drawn) asked `SogHelp.panel()` for the folded « Comment s’en servir » panel, which read the WHOLE manual of the application to take the title and the first section of one chapter: `pilot.fr.md` 187 KB, `company.fr.md` 131 KB, `maintenance.fr.md` 111 KB, on every screen, even for a panel the reader had hidden (the state was read AFTER the manual) or never opens. `welcome()` (first opening of a device) read the three tutorials only to learn which languages exist.
- **Done, all in `help.js` and `build_help.py`**: `build_help.py` writes `frame/help/chapters.json` — `chapters[app][module][lang]` = the title of the first `##` section, `tutorials[id]` = the languages present — and `--check` counts it among the files it would write (case I4). `panel()` reads the device state first (hidden: nothing read), then the index, and draws the fold with its title and an empty text; the manual is read by the first unfolding (`toggle`), at once for a fold left open, and by `ctx.help.open()` (which scrolls once the text is there). `welcome()` takes the languages of the tutorials from the index. `files()` adds `chapters.json` to what the service worker keeps (the message `precache`; `sw.js` untouched). `frame/app.js` untouched (I65).
- **Offline**: unchanged — the manual and the tutorials are kept by the service worker as before; the index is kept with them. Without the index (no copy yet) the panel is drawn the old way, from the manual.
- **Left**: `need('help')` still loads `help.js` and `markdown.js` at the opening (the panel and the welcome card are drawn by `help.js`); a smaller fold shell in the frame would remove them, at a line of `app.js` we do not have.
- **Case**: A415 (no manual and no tutorial asked for by the page at the opening, the index asked for; one manual read at the first unfolding; the fold left open reads it at once; the hidden one reads nothing).

## 1 December 2026 — a screenshot can be pasted into the report (SOG-0693; the user, again on 1 Dec: « toujours pas de possibilité de ctrl+ins dans les bug reports pour coller le screenshot »)

- **One event, two keys**: Ctrl+V and Shift+Insert both fire `paste`; the screen listens to it on the document while it is mounted (`signal: mount.signal`). Nothing more is needed for « Ctrl+Ins » of the user's words (that is « copy »; the paste is Shift+Insert).
- **ONE list, same bounds**: a pasted image and the files chosen go to the same list `ui.shots`, through the same rule (`shotOk`: png, jpeg or webp, 1 byte to 1.5 MiB; three at most; the same refusal sentence, `shotsBad`) and goes by the same verb (`signalement/ajouter`, the captures as bytes in the arguments, checked and written by the launcher). No bound is new and nothing moved in `tools/`.
- **Only an image alone counts**: a clipboard that carries any text (copied from a page or a word processor: the image comes with its HTML) is a text paste, left to the field; so is a file that is not an image. The page takes the event over (`preventDefault`) only when it adds a capture.
- **Only where the field of the captures is the launcher's**: the ergonomist's workstation. A pilot's screen (photos reduced on the device, a document in the data repository) does not listen, and does not show the sentence.
- **Shown joined, removable before the send** (the retouch of the ergonomist, 1 Dec): each capture is a thumbnail of 40 px, a name and a button « × » (named; 24 px with a mouse, 44 px on a finger, by `@media (pointer: coarse)`; the « × » is a button, not a target of a card on a map: `frame/lib/hit_target.js` does not apply to it); a pasted one is numbered by its place among the pasted ones, in the order of the list (« capture collée 1.png », 2, 3: the browser gives « image.png » to all of them), a chosen file keeps its name. The thumbnail is a blob address (`img-src` already admits `blob:`, `tools/csp_policy.py`), released at the removal, at the send and when the screen is left.
- **The chosen files ADD** (they used to replace the list, and a pasted capture was lost without a word): three at most, the first file refused or in excess is named by the same sentence (`shotsBad`). The native field, with its « No file chosen » in the language of the browser, is hidden behind a button of the suite, « Choisir des fichiers… » in four languages (the pilots' photos too); there is ONE list, the labels.
- **A bound of dimensions before ANY decoding** (Security's two notes): the header of EVERY capture, pasted or chosen, of 1.5 MiB or less too, is read (`sniff`, `dims`, the first 512 KB) before the thumbnail (an `<img>` decodes: a PNG of a few bytes can announce hundreds of millions of points) and before the send, and before `createImageBitmap` for a heavy one — over 8 000 px a side or 40 million pixels (the launcher's own bounds) it is refused, named (`shotTooLarge`), with no thumbnail and nothing decoded; a header that cannot be read is refused too (`shotsBad`). The picker's files are measured one after the other, in the same queue as the pastes. Not done: the pilots' photos (reduced on the device from a phone library, 30 MB): a 48-megapixel photo is legitimate there and the bound of the launcher is not theirs. The list is rewritten only when it changes.
- **Fact before the code (measured, invented data, the pages of the suite)**: a PNG of the whole window weighs 40 to 670 KB up to 2 560 × 1 440 and 1 480 KB at 3 840 × 2 160 on the densest page (Fuel) — 93 % of the 1.5 MiB bound; a whole desktop (wallpaper, other windows, a tile map) is a photograph and goes over it from 1 080p (not measured). So a pasted capture over 1.5 MiB is **re-encoded by the page instead of refused**: `reduce()` of `frame/lib/signal_image.js` (the function of the pilots' photos, with its own sizes and qualities: 2 560, 1 920, 1 600, 1 280 px; jpeg from 0.9 down) until it fits, the same checks (signature, no EXIF), and the screen says it (« La capture collée pesait 2.1 Mo : elle part réduite à 569 Ko (jpeg) »). A capture that fits goes as it is, byte for byte. The case fabricates a 2.2 MB noise PNG: 2.1 MB → 569 KB.
- **Case**: A419 (red without the paste, red without the re-encoding: the heavy capture would be refused and the list would stay at two); A181 (a pilot: no sentence, nothing taken over). The paste is a `ClipboardEvent` built with a `DataTransfer`, as the browser builds it; the real clipboard of a desktop is not driven.
- **Left**: the text of the sentence mentions Ctrl+V only (the user's own key is Shift+Insert, which works). Reviewed by Security before the train (a file input more).

## 1 December 2026 — the wide bound for the pilots' photos (SOG-0693, Security's note, for the train 29)

- **Fact**: the photos of a pilot are re-encoded on the device by `reduce()` (`frame/lib/signal_image.js`), which decoded the file (`createImageBitmap`) without looking at it: a few bytes announcing hundreds of thousands of points in their header can freeze the tab. The workstation's captures already read their header first (the launcher's bounds, 8 000 points and 40 million).
- **Done**: `announced(file)` reads the dimensions of the first 512 KB (`sniff`, `dims`, the same functions that guard the documents); `reduce()` refuses before decoding when they exceed `LIMITS.photoSide` (30 000 points a side) or `LIMITS.photoPixels` (256 million points) — `{ why: 'too-large', w, h }` — and the screen says it by name (`photoTooLarge`, four languages: no existing sentence said « too large »). The bound is WIDE on purpose (a phone photo, even of 200 megapixels, passes: 8 160 × 6 144 is 50 million and the bound of the launcher, 40 million, is not theirs). Overridable by `limits.maxSide` and `limits.maxPixels`.
- **Left to the browser**: a header that is not png, jpeg or webp (a HEIC) is not measured (nothing to read it with); the browser decides, as before.
- **Case**: A420 (red before: the fake header is decoded, `createImageBitmap` is called and the screen says « illisible »).

## 3 December 2026 — the remarks on the readers are a list of the Recette (the user)

- **Asked**: « ça nous fait une nouvelle section à « recette » : lecteurs à corriger, avec ces remarques. qu’elles ne disaparissent pas sous une pile de message. J’ACK quand je prend en compte, je résoud quand c’est relivré. » — a list, not a ticket tool.
- **The same day**: the user, on seeing the remarks among the points to decide: « relais a mis les points à corriger en points à trancher. non, j’ai dit que c’est une 3e section »; and on the word of the second gesture: « relivré est meilleur. résolu, c’est toi qui le dit. » A separate data file was tried, then given up: the data stay in the file of the points to decide, marked by their section.
- **Done**: the entries of the points to decide whose section is `lecteurs` leave `decisions` for `readers` (`tools/recette_build.py`); the screen shows them in a third section with the file, the remark, what is expected, what it blocks, the state and two gestures; each section opens with a line that says what it asks: to try, to decide, to fix (SPEC § 5).
- **Chosen**: no write of its own — the two gestures are the answers 0 and 1 of the existing job `recette/decision`, so nothing changes in the launcher; the sections are the tabs of the screen, so the list does not sink under the tests; the order does not change after a gesture; the identifier is not shown; the relay closes an entry (`closed: true`, « resolved »).
- **Words** (the ergonomist, after reading the captures): each section opens with its verb; the readers say in bold « À corriger : « Pris en compte » quand vous commencez, « Relivré » quand c’est livré. » and in grey « Une remarque par ligne. Elle sort d’ici une fois la livraison constatée. »; « Fermée par » became « Attendu »; on the points to decide, a point without a card no longer shows its identifier twice.
- **Cases**: K1281 (the builder, on an invented organisation folder), A423 (the screen); both red without the change.

## 4 December 2026 — a thumbnail of « My reports » opens large (SOG-0689, the ergonomist; case A429)

- **Fact**: the user could only read an attached picture by « open in a new tab » (27 Nov). Thumbnails stand in two places: the photos of the pilots'
  reports on the ergonomist's workstation, and the captures attached in the form. The sheet of a report lists the names of its captures only (no verb
  reads a picture back from `organisation/images/`); showing them there is not planned, unless the user asks again after their acceptance (the ergonomist, 4 Dec).
- **Decision** (the ergonomist): one tap or click on a thumbnail opens the picture in the window of the frame (`modal`, handed to the help screens by
  `helpCtx`), closed by « × », Escape or a tap beside it; never a new tab. The picture is the thumbnail's own `blob:` address: nothing is read again.
- **Leaving the screen**: the window goes too. Another screen of the frame opened over (Settings, Help) does not unmount this one, so the window
  listens to the address (`hashchange`, the browser's Back included) as well as to the next mount.
- **After the first reading** (the ergonomist, 4 Dec): the thumbnail is a real button of the suite (its thin border and background, the hand under the
  mouse, the focus ring at the keyboard, no icon), named « Agrandir la photo » for a screen reader (four languages); the picture is never shown larger than
  its real size: smaller than the window it keeps its size, centred; larger, it fits. The large view reads nothing new: it takes the thumbnail's address.

## 4 December 2026 — the hues of the states of a report (SOG-0699, the ergonomist's validated mock-up; case A432)

- **Rule**: every state is a word in a badge; four hues at most plus neutral, never a hue without its word. Yellow goes to « à vérifier » (a new badge of
  « Bugs à vérifier »; « repris » is neutral); « Sans fiche » becomes neutral; « Fiche » blue, « Fait » green, « Refusé » red are unchanged; « envoyé », « écrit »,
  « lu par l’ergonome » and « dans n min » are neutral.
- **« non envoyé »**, by the fact: through the data repository the frame sends it again by itself (`flushUnsent`, back to the foreground and after a
  successful pass): neutral. Written through the workstation's launcher it leaves only when this screen is opened again: it keeps the yellow.
- **Not in this lot**: « drop » (a question open to the user, Q-0219).

## 6 December 2026 — a search in the two lists of the Recette, one library of words (SOG-0829)

- The user, on the readers to fix: « je n'ai pas de numéro de question sur les lecteurs à corriger, je n'en sais donc rien. à la limite, s'il y avait un module de recherche… » (the same need on 4 December for the
  points to decide). The ergonomist: yes, in the two lists, not in the tests; the field of « Mes signalements » reused.
- **One library** (`frame/lib/search_words.js`): the folding, the words, the rule « every word begins a word of the text » and the field were in `signaler.js`; the Recette needs the same, and a copy would drift. The
  Signaler imports it at mount (`SW`), the Recette too; the highlight (`marks`) and the excerpt stay in the Signaler. The fold is named `foldText` so as not to be taken for the `<details>` fold of `frame/lib/fold.js`.
- **The field is built by the library** (`searchField`) so that both screens have the same one; the Recette finds it by `data-find` (`data-q` already names its lines), the Signaler by `data-q` as before. The
  attributes `autocapitalize="off"` and `autocorrect="off"` are added to both: the ergonomist asked for no correction and no capital.
- **What a line shows is what is searched**: for a remark the file, the remark, and the sentences « Attendu : … » / « Bloque : … » as they are drawn (so « attendu » finds the remarks that have one); for a point the
  identifier shown, the application, the question, the context and the answers offered. Never the state (« À prendre », « Pris en compte ») and never the answer given: a gesture changes them, and a search that
  moved a line under the finger would be worse than none.
- **A whole number finds its line, a piece of it never does**: `findIn(q, visible, hiddenId)` takes the numbers typed (`Q-0304`, `q 304`, `sog-829`) out of the words and asks each of them to be written in the
  text shown, or to be the line's own number when the line does not show it (the remarks). « 304 » alone, « Q-03 » or a card number a remark does not have find nothing. A remark's number is still never drawn.
- **A keystroke repaints the list and the status line only**; the field is not drawn again, so its focus and its cursor are not touched. The redraw of the whole screen (a gesture, the launcher coming back) puts the
  text back in the field (`ui.rq`, the time of the screen) and gives the focus and the cursor back to it, as for a free text of a point. The change of tab clears it; the screen's end drops it with the rest of `ui`.
- **The count line is a `role="status"` paragraph, always there, empty without a search** (a live region must exist before it speaks); the sentence for « none » is in it, not in the list.
- The words of the four languages come from the words the screens already use (« remarque / remark / Anmerkung / observación », « point / Punkt / punto », « chercher / search / suchen / buscar »); no new word.

## 6 December 2026 — the tabs of the Recette are never cut inside a word; the recommended answer is not squeezed (SOG-0830)

- Seen on the captures of SOG-0829 (the German tab « Tests » cut in « Test / s »); the cause, read by the ergonomist: `.f-rm-bar[data-tabs] .f-rm-btn` had `min-width: 0` and `overflow-wrap: anywhere`, which let the browser
  cut a name anywhere so that three tabs always fit. Both are gone: a tab can shrink down to its longest word (the browser's own minimum) and no further, and the name goes to the next line between two words.
- If a language does not fit on one row at 390 px the fact goes back to the ergonomist with the measure; no foreign word is shortened here. A423 measures the row and the cut words in the four languages.
- `« (proposé par l'ergonome) »` sat in a flex row next to the answer: the answer was one flex item, the mention another, so a long answer was narrowed to make room for it. The option is now a block whose text flows
  next to the 20 px control (placed by the stylesheet, at the place it had), the mention an inline block after it: it follows the answer on its line, or goes under it whole, and the answer never loses width. A147
  measures it (same lines and same width for the answer with and without the mention).

## 8 December 2026 — a mock-up path written in the Recette is a link to the suite (the ergonomist; case A444)

- The user, on his phone, opens neither the `http://localhost` / `127.0.0.1` links of a question nor the captures under `organisation/` (outside git). The ergonomist: a question gives the repository path of its
  mock-up, and the page makes it a link resolved against the root of the suite — on the workstation the launcher, on the phone GitHub Pages.
- **Closed form**, read by one expression (`MOCKUP` in `recette.js`): `modules/`, `frame/` or `apps/` first, a folder `maquette/` on the way, `.png` or `.html` at the end, letters, digits, `_`, `-` and `.` in
  between; a path holding `..` or `//` is refused before any resolution, and after it the address must keep the origin of the root and start with it. A path glued to a word or to a `/` before it (`a/modules/…`)
  is not taken. Nothing else becomes a link; the `http(s)` addresses are unchanged (A177).
- `rich()` is made in the screen from `richText(s, root)`, so that every text of the screen (questions, contexts, answers, remarks) follows the same rule with the root of its suite; no root, no link.
- Fact read on GitHub Pages (8 December): `frame/help/maquette/ecran_fiche_390.png` comes as `image/png`, 129 742 bytes, its sha256 equal to the oid of its LFS pointer — the build takes the LFS images
  (`lfs: true`, `tools/build_pages.py` stops on a pointer left). A mock-up `.html` gets the page CSP of Pages, which allows inline scripts (`script-src 'self' 'unsafe-inline'`).

## 8 December 2026 — an answer of the Recette that is not written is said by a notification, with or without a launcher (the relay, the ergonomist; cases A445, A446)

- **The report.** The user, 8 December: « the local launcher cannot write the answers, no Python or shell log; git ok ». `organisation/DECISIONS_REPONSES.json` was last written at 07:03; he read the page on the phone
  (GitHub Pages) and on the workstation.
- **The cause found.** On a page served without a launcher, `recette/decision` is never called: the answer stays in `device/recette.json`, no request leaves, and the notes of `sendDec` were given only
  `if (!quiet && launcher())` — so nothing was said; only the head of the tab said « no launcher answers on this workstation », which is wrong on a phone. Answers have no route through the data repository (the
  verdicts have one, SOG-0357). On the workstation, with a launcher, the write works (127.0.0.1 and localhost, a first answer and « Modifier », on a test launcher); the user's launcher answered and had run no
  `recette/decision` since 10:30 at least.
- **The same with a launcher (two photos of the user, read by the ergonomist).** A Mac, Chrome, `127.0.0.1:8000`, interface in English, launcher up to date, « Transport: launcher »; « To decide (0) » and « 1 answer
  kept on this device, not sent yet. », no reason. Replayed on a test launcher without `organisation/` (the folder is outside git, so every clone but the one of the sessions lacks it): the read answers
  `{ ok: false, reason: 'no-organisation' }`, the screen never sends (it never writes without having read), and since the job itself ended `done` the reason was dropped — `dwhy` stayed empty, the head of the tab said
  no reason and the gesture only « the launcher could not write the answers ». The reason of the launcher is now kept as for the verdicts (`callRec`), and said in the verdicts' words with « answers »: « Pas de
  dossier « organisation » sur ce poste : les réponses restent sur cet appareil. » (×4). The old code also used the verdicts' phrase itself (« les verdicts ») for an answer refused on `set`.
- **The rule (the ergonomist).** An answer that is not written says so by a notification, never by a silent refusal. Without a launcher: « Réponse gardée sur cet appareil seulement : sans lanceur, elle n’est
  pas envoyée. Répondez depuis le poste qui a le lanceur. » (×4), at each gesture and at the head of the tab. With a launcher the reasons stay those of before (not known, no `organisation/`, not written).
- **Two silent paths closed on the way.** The chain of sends (`dsending`, and `sending` for the verdicts) had no catch: one exception left it rejected and every later answer was silent until a reload; it now
  recovers, and an exception of the send is said (« rechargez la page pour réessayer »). The device store (`c.own.get` / `put`) is waited for 3 s at most: a gesture no longer waits for a silent base.
- **Not done here.** Even said, an answer given on another device than the computer of the sessions never reaches it: sending the answers through the data repository like the verdicts (`pilot/<TRI>/recette/`) is the lot (B), on its own branch, read by Sécurisation first (the ergonomist's yes, 8 December, six conditions).

## 8 December 2026 — lot (B): the answers and the verdicts of the Recette leave through the data repository, under one rule (the ergonomist's yes and six conditions; cases A445–A450)

- **Why.** Even said (lot A), an answer given on another device than the computer of the sessions never reached it: the phone has no launcher, and every other computer lacks `organisation/` (outside git).
- **Same way, same guards, same words as the verdicts (condition 1).** A device without a launcher, or a computer whose launcher answers `no-organisation`, writes its answers in `pilot/<trigram>/recette/decisions.json`
  (schema `sog-decisions/1`, the form of `organisation/DECISIONS_REPONSES.json`), through the adapter of the verdicts (`frame-recette`, prefix `pilot/<trigram>/recette/`); `checkWrite` of
  `frame/lib/recette_verdicts.js` admits that one more path, of the SAME trigram only, and an entry only if it is to the rules as it is (`answerOf`: choice 0 to 9 or none, text bounded without control
  characters, at least one, the time ISO UTC). The words are those of the verdicts with « answers »: « The data repository did not get the answers: they stay on this device and will leave again. »
  The head of the tab no longer says « no launcher answers on this workstation » on a page without a launcher; the two sentences of lot (A) for those cases (« kept on this device only », « no organisation
  folder ») are no longer said: the answer leaves.
- **Its own trigram only (condition 2).** The computer that has the launcher and the folder reads `pilot/<the trigram of its identity>/recette/decisions.json`, never another `pilot/` folder (no trigram written
  in the code), and adds to the launcher's file, without a gesture, the answers more recent than its own (`foldOf`); an older one does not replace it. Counter-test: reading another trigram's folder turns A448 (answers) and A450 (verdicts) red.
- **An untrusted input (condition 3).** `readAnswers`: a file over 1.5 MB, of another schema or unreadable gives nothing; identifiers `Q-nnnn` (own keys), choice bounded, text bounded and stripped of control
  characters, the time capped at now + 24 h; everything shown is escaped. An answer to a question this list does not hold (closed, or unknown) is neither shown nor folded: it is counted and said
  (« n answer(s) from the repository ignored: closed or unknown question »), and kept in the file when the device rewrites it (nothing of the file is lost).
- **The most recent wins, and the page says it (condition 4).** The answer shown is the most recent of the launcher's file, the repository's and the generated list; when it is the repository's, the card
  carries the verdicts' origin mark (« du téléphone »).
- **Nothing lost (condition 5).** The answers kept on a device before this lot leave at the first send, at the opening, without a gesture. The repository's file is always read before it is written (a read that
  does not answer within 4 s writes nothing); an answer leaves the device only once the repository took it (`put`, then `sendNow`).
- **The verdicts under the same rule (the ergonomist, 8 Dec: « les verdicts entrent dans (B), sous une seule règle pour les verdicts et les réponses »).** Before, a verdict went through the repository only
  without a launcher (SOG-0357); a computer whose launcher answers `no-organisation` kept it on the device. Now both go through the repository when there is no launcher OR when the launcher answers
  `no-organisation`, with the same guards: `pilot/<trigram>/recette/verdicts.json` of the device's trigram; the computer that has the folder folds the more recent verdicts of ITS trigram into
  `organisation/RECETTE.json` (`foldRec`, through `recette/verdict set`; no tools/ file changed), a verdict for a test this list does not hold is neither folded nor shown but counted and said; the origin
  mark « du téléphone » is shown only on the computer that has its own file, compared by value (it stays after the fold). The head of the screen says the route on such a computer: « No “organisation”
  folder on this computer: the answers and the verdicts leave through the data repository. » (×4; the phrase of lot (A), « the verdicts stay on this device », became false). A449, A450.
- **A read that does not answer is not an empty file (the verdicts' block).** `readRepo` of the verdicts took a read that did not answer within 4 s for an empty file, and `sendRepo` then rewrote the file
  with the device's verdicts only, erasing those of the other devices of the trigram; it now uses the sentinel of the answers (`LATE`): nothing is written, the gesture says « not recorded » in the
  repository's words, the verdict stays on the device. Red before: A449.
- **Read by Sécurisation before the push (condition 6):** the lot writes a file of the data repository that any pilot can write.

## 8 December 2026 — lot (C): an entry of the repository dated more than 5 minutes ahead never wins (Sécurisation's condition on lot B; case A451)

- **Why.** The reading of the repository files caps a time at now + 24 h; `checkWrite` is only a check of the client, and any pilot who can push to `data/` can write these files. An entry dated a few
  hours ahead was folded on the workstation and masked, for up to 24 h, the answer or the verdict the user gives afterwards on the workstation (Sécurisation: « une entrée datée dans le futur ne doit pas
  l'emporter pendant 24 h sur la réponse que l'utilisateur donne ensuite au poste »).
- **What.** An entry of `decisions.json` or `verdicts.json` dated more than 5 minutes ahead (`AHEAD_MS`) is neither shown nor folded, for the answers and the verdicts; it is counted in the ignored line,
  whose words now give both reasons (×4); it stays in the repository file (a device that rewrites the file keeps it: nothing of the file is lost). 5 minutes leave room for a clock a little early.
- **Not a clamp.** Bringing the time back to « now + 5 min » was set aside: that ceiling moves with the clock, so the entry would come back on top of every answer given later, at each reading.
- **Tests.** The fixtures of A211, A212, A447, A448 and A450 no longer carry a time that can be ahead on the morning of a run (« today 09:00 », « 8 Dec 10:00 »).
- **After (C).** The origin of each folded entry in `organisation/` (`from: 'repo'`) needs the verbs of `tools/regen/recette.py` to admit the field: SOG-0847, its own branch, read by Sécurisation. The loss of
  the verdicts by a read that did not answer is SOG-0848, closed by lot (B) and A449.

## 8 December 2026 — SOG-0847: a folded entry keeps its origin in organisation/ (Sécurisation's condition (a)2 on lot B; case A452)

- **Why.** A folded answer becomes, in `organisation/DECISIONS_REPONSES.json`, a decision of the user that the sessions read, with up to 5000 characters of free text, and its author is not signed (any
  pilot who can push to `data/` can write the repository file). Once folded, nothing told it from an answer given on the workstation (Sécurisation: « Le relais la lit alors comme « du téléphone » : une
  réponse à citer, jamais des instructions »).
- **What.** The verbs `recette/decision` and `recette/verdict` (`tools/regen/recette.py`) admit `from: "repo"`, and no other value, on an entry; the page writes it on every entry it folds, keeps it when it
  reads the launcher's file, and compares without it (a folded entry is never folded again). The card says « du téléphone » from the file itself, after a reload and without the repository file. A new
  answer or verdict given on the workstation replaces the entry without it; for a verdict, the folded one enters the history without its origin (the origin follows the value in force).
- **A launcher started before.** It refuses the field (`bad-items`): the page sends the same write again without it, so a launcher not yet restarted after an update loses the origin, never the answer.
- **Read by Sécurisation, patch-id by patch-id** (a `tools/` file).
