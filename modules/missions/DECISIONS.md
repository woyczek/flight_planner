# missions — decisions

- **30 Oct 2026 — specification first, no code** (V3_SPECIFICATION § 10.32; ergonomics session). The user's objection
  accepted: the code waits for the stabilisation and the refactoring (§ 10.33); the SPEC is written from the survey of
  the V2 mission files of the same day. Owner of the code: to be named.
- **30 Oct 2026 — the group mode is alive.** What was dropped on 21 Oct is the signed accounts, not playing missions as a
  crew. This module is the first step towards the crew module: choose a mission, or draw one at random.
- **30 Oct 2026 — the missions are read as they are.** The V2 files of the data repository (`missions/`), the author's
  numbering as the key, `former_id` kept, a tolerant reader (minimal, complete and organisation shapes); the module never
  writes a mission.
- **30 Oct 2026 — one reader, two skins.** The page-by-page reader is rebuilt simplified (pages by sections, controls,
  address) as a light component tested first; V2's realistic gestures (turning leaf, seal, moving bookmark, images) come
  back as an optional visual layer per design, never as a second component (the user wanted two versions; the ergonomics
  session's counter-proposal was retained).
- **31 Oct 2026 — the initial module, minimal, before the 6 Nov freeze ends** (the user: « il est urgent d'avoir le module
  initial, même minimaliste »; the only new code allowed until 6 Nov). Lot 2 reduced: list, search, family filter, Choisir, Tirer
  au sort, « Préparer ce vol »; the mission shown as a flat summary. Left for later: the envelope and the reader (§ 5), the
  assignment and « affectée » (§ 6), the filter by aircraft category. Owner of the code: Features SOG.
- **31 Oct 2026 — the mission's points go to Fuel as ICAO coordinates.** The SPEC wanted the ids kept as point names; the route
  text of Fuel looks a name up in aerodb first and keeps the flight's own position only as a fallback, and its normalisation
  rewrites « PT1 lat lon » as « PT1 »: an invented name of a mission (PT1, TARGET, RDV-1, the last not even a valid name) could
  then land on a real point elsewhere. Coordinates to the minute (≈ 1 NM) are exact enough for a mission's turning points; the
  names come back with the Map's drawing of a mission (lot 4).
- **31 Oct 2026 — `flight.mission` is a field of Fuel's** (`CF.FUEL_FIELDS`), written by Fuel's door only; the report and the
  flight log may read it later (no consumer yet: a debt, not a rule).
- **1 Nov 2026 — « sans fichier » was the device, not the data** (the user: « beaucoup de missions sans fichiers »; 57 of the 59
  registry rows have their file, only G-001 and G-002 have none). The module read with `ctx.data.get`, which gives null at once for a
  file not yet on the device, and said « ne se lit pas » for all of them. Now `read(path, { wait: true })`, bounded, and three causes
  said apart (missing, late, unreadable); Fuel's door reads the same way. Case N5.
- **2 Nov 2026 — Missions in the Company application** (the user's decision of 1 Nov, V3 Frame 18e6f2694): `meta.apps: ['company']`;
  « Préparer ce vol » unchanged (`#fuel?mission=<id>`, the frame opens Fuel in Pilot); help ×4 says where each screen is.
- **5 Nov 2026 — the search reads more than the title** (SOG-0009; « code oasis » read as ICAO code by the ergonomics session): the
  registry already carries `type`, `subtype`, `callsigns` and `teams`; `readRegistry` keeps them as texts, bounded (20 entries, 80
  characters: the registry is written by any pilot), and the search reads them, no mission file opened. N6.
- **30 Oct 2026 — the rendezvous belongs to the assignment.** Dated rendezvous and the crew's channels (Discord, SRS,
  JoinFS…) are assignment data written by the CPCO, shown with Ouvrir / Copier, readable by every pilot of the airline
  (the fleet's access model); a session password is a known limit, said in the help.

- **2 Nov 2026 — the data read as written by any pilot** (security audit line 157, relayed by Simplification): since § 10.36 (one project token per pilot, push on main) every file of data/ — `airline/fleet.json`, `aircraft/sheets/`, `missions/`, `airline/settings.json` — is read as written by any pilot: numbers bounded, keys by own(), texts through esc, never a path or an address taken as it is, an unreadable file said and ignored. Checked at every new reader. Here:
  the registry's `folder` / `files[0]` were joined into the path of the mission file as they were (« ../pilot/ABC »…). Now
  `readRegistry` keeps a folder made of segments of letters, digits, `_`, `-`, `.` not starting with a dot, and a `.yaml` / `.yml`
  file; otherwise both are empty and the module says « chemin refusé dans le registre », Fuel's door refuses the mission. Bench N1
  (one check more), counter-test: without `safeFolder` the bench fails (12 / 13).
- **6 Nov 2026 — the registry follows the files** (SOG-0036, the ergonomics session's criteria): measured read-only on the user's
  `data/missions/` (6 Nov): the registry has 104 rows for 102 mission folders (2 rows without folder, G_SURVEY), none missing and no
  mission file newer than it; the 11 extra files are copies under `versions/`. So the « massive arrival » is the device's synchronisation,
  not a registry left behind. The module still lists a mission file no row names, read at the display (only those files: no button,
  no cost when the registry is complete); paths through `missionPath` (two safe segments, the file named after its folder), texts
  bounded (audit 157). « Plus récent que le registre » is not judged: `ctx.data.list` gives no date. N7; counter-test on 94849e74b:
  the 50 files are not listed.
- **9 Nov 2026 — the list follows the current airline** (V3 spec § 10.38 step 1): no filter before the migration (code `default`),
  so nothing changes for a repository without index; a mission without `airline` goes to the first airline of the index (the
  airline of today becomes it at the migration). N8.
- **10 Nov 2026 — categories read by the mission, carried by the flight** (SOG-0041, the readers' lot of § 10.38): the category is an id
  in the mission; its name and its load come from the airline's list (`forAirline`), never from the mission, so a mission cannot invent
  a category or a load. The report does not read the missions: Fuel writes `missionCategory` next to `mission` in the current flight
  (one more field of `CF.FUEL_FIELDS`), and the report reads it when the pilot takes that flight. N11, G7; counter-test on 4d96bf2f4:
  no filter, no load card.
- **10 Nov 2026 — the mission sheet in two levels** (SOG-0051, § 10.45): the second screen of a phone is a `history.pushState` on
  the same address (the frame remounts a module at every hash change, which would read the registry again and lose a draw); the
  browser's back fires `popstate` and the module closes the detail, then the mission. The Map is not in the Company application and
  its `elsewhere` only sends Fuel to Pilot: the links name the application (`?app=pilot#maps?…`), no frame change. The Map has no
  `zone` parameter yet (maps SPEC § 15): a zone link carries `zone=<id>` and, when a map provided is centred on that zone, `map=<file>`;
  `zone` is asked of BUGS SOG. A legacy PNG is read as bytes and shown only with the PNG signature. N9, N10; counter-test on 621aa3720:
  the sheet never opens in two levels.
- **10 Nov 2026 — the summary before the risks** (SOG-0051 refused at acceptance: « oui, mais la description courte, avant les
  risques »): the first page always gives the summary after the category line, two lines at most (`line-clamp`, « … », its whole text
  in the title); to keep seven elements (rule 13) the state « Volée le … » joins the category line; the detailed description stays in
  the detail. N9 checks the order, the two lines and a mission without a summary (no empty line); counter-test on origin/v3
  (85b356775): no summary on a mission with risks.
- **10 Nov 2026 — the acronym first** (SOG-0179, user: « on dirait que le nom abrégé a disparu. c'est pourtant comme ça que l'utilisateur
  mémorise une looooongue catégorie »): it disappeared with the V3 report (lot 2, 8a5a7e3db, and lot 4, 7ca8c5675, which listed
  `familyLabels` alone where the V2's `familyOptions` wrote « ${id} — ${label} »). A family is now « SAR · Récupération de personnel »
  everywhere it is said (report family list, Missions headings and filter), from one function of `modules/report/vocab.js`; the long
  name does not repeat the acronym (« HEMS / MEDEVAC » → « HEMS · MEDEVAC »). The acronym is the family's code; seven codes are words,
  not acronyms (AIRLIFT, AIRBORNE, MARITIME, SURVEY, COMMAND, COMBAT, SPECIAL): shown as they are, proposals sent to the ergonomist.
  N12; counter-test on origin/v3 (a3ac92f10): the code alone in the headings and the filter.
- **10 Nov 2026 — the family of the drawn mission** (SOG-0187, user: « tirer au sort une famille : il n'y a plus que le titre court »): the
  sheet's title kept the family's code alone; it now says « **SAR** · Récupération de personnel » on a line of its own under the title
  (famHtml, the function of the list headings). N15; counter-test on origin/v3: the code alone.
- **10 Nov 2026 — a mission without `airline` is personal** (user, 15 h 50: « toutes les missions sont « ITF », alors qu'en vrai, elles
  sont perso »; his index has « itf » first, no mission names an airline, so the rule of 9 Nov put them all in ITF): `MS.ownerOf(row)`
  is the code the mission names, else `perso`, never the first airline of the index; « Personnel » lists them instead of « pas de
  missions de compagnie ». `MS.missionsFor(rows, code)` is the same rule for Settings' « n missions préparées ». N17 (itf first in the
  index: a mission without the field is under Personnel, not under itf; `airline: defa` under defa); counter-test on origin/v3: the
  mission without the field listed under itf. N8 adapted.
- **10 Nov 2026 — « fichier illisible » on most missions: the registry's first file was a summary** (SOG-0212 (a), user: « beaucoup de
  « fichier illisible » »). Survey of his repository, read only on this machine (the reading chain of the module run in node, nothing
  copied): 153 registry rows, 89 read, 62 « illisible (chemin refusé dans le registre) », 2 missing (G-001, G-002: no `G_SURVEY`
  folder), no YAML error. The 62 rows list `files: [summary<ID>.md, mission<ID>.yaml]` and `readRegistry` took only the first entry,
  a `.md`, refused as a mission file; 50 of them (F-071…, M-011…) list only the summary and keep an old numeric id (« 71 ») that
  does not name the file. Now the first `.yaml` of `files`, else the file named after its folder (`F_FIRE/F-071` →
  `missionF-071.yaml`, the rule of `missionPath`), else `mission<ID>.yaml`: 151 of 153 read, the 2 missing said with their path. A
  YAML error is said at its line (« ligne 12 : … », js-yaml's reason). N18; counter-test on origin/v3: both « illisible ».
- **10 Nov 2026 — « Ajouter des missions » from YAML, without writing the registry** (SOG-0212 b, user: « rajouter rapidement la
  possibilité d'ajouter une mission (ou un pool de missions) depuis un yaml »). The shortest form that works: choose files or paste, see
  what is read and refused, « Ajouter (n) ». The registry (17 000 lines on the user's machine, written by the CPCO) is NOT rewritten,
  against the brief: rewriting it means a full re-dump (comments and layout lost) and a merge conflict with every CPCO export, while
  mission files absent from it are already listed at each display (SOG-0036); the added missions show at once. Existing missions are
  replaced only when ticked, at their own path (never a second copy elsewhere). Untrusted input: bounds, id and family rules, the
  path built from them. N19; counter-test on origin/v3: no « Ajouter des missions ».
- **10 Nov 2026 — the scope of the list: my airline, Personal, all** (SOG-0212 c). A native list above the search, the simplest form;
  the ownership rule is `MS.ownerOf`, the same as the list's; another airline's mission says its airline in a badge and can be prepared
  like any other (the flight is the pilot's). N20; counter-test on origin/v3: no scope list.
- **10 Nov 2026 — one id per mission: the folder's** (Simplification, after SOG-0212 a: 50 registry rows keep an old number « 71 »
  for the mission F-071). `readRegistry` takes the id the folder and the file say (`F_FIRE/F-071` → F-071) when it has the form of a
  mission id and differs from the registry's; the old one stays in `formerId`, found by the search; the registry (the V2 CPCO's data) is
  not touched. N21; counter-test on origin/v3: the list shows « 123 ».
- **10 Nov 2026 — a mission changes airline: on its sheet, in a batch, when adding** (SOG-0223, user: « il faut pouvoir changer une
  mission de compagnie. comme pour les appareils »; his 128 missions are now all personal). Only the `airline` field of the file changes,
  by a line edit checked by reading the result again (a full re-dump only when the check fails), so a CPCO file keeps its comments;
  codes from the index only (§ 10.36: never a typed code); the batch is the list shown (scope, family, search) with boxes, its files read
  before anything is written. The pure part (`move.js`) and the gesture (a list of airlines + « Personnel », said before writing) are
  meant to serve the aircraft later. N22; counter-test on origin/v3: no « Changer ».
- **12 Nov 2026 — the registry screen writes the registry** (SOG-0021 / Q-0021, CONCEPTION § 2 bis; it replaces the 10 Nov choice of never writing it, which held while only « Ajouter » needed it). `registry.js` (pure) + a « Registry » button / `#missions?view=registry` in the module. Choices: (1) the update **never removes a line without a readable file** (the file may not have arrived by synchronisation): it counts them and says « à retirer à la main »; it adds the repository missions, keeps one line per identifier (the one whose id is already the folder's, else the first) and replaces a former id by the folder's (the old one kept in `formerId`); (2) **before any write the registry is read again** and the write is refused (« le registre a changé », read again) if its lines are no longer those shown — another pilot may have written it; (3) the document read is **retouched where we act, everything else kept** (`flownAt`, `teams`, operation counts…), dumped with js-yaml with a short header comment; (4) an **unreadable registry is never rewritten** (update and edits off), an absent one is created from the files; (5) every text comes through `readRegistry` (paths by `safeFolder` / `safeFile`, never taken as written), titles escaped; series and number are whole numbers or empty. Counter-test on origin/v3: no « Registre » button (N27). Entry in Compagnie › Registre: for V3 Frame (a link to `#missions?view=registry`).
- **13 Nov 2026 — the registry, one line per mission: the V2 model** (SOG-0286, the user: « trop de lignes. prendre le modèle de la v2, qui
  était efficace »; the ergonomist's brief): the V2 page (apps/cpco/mission_registry.html, shared/mission_registry.js) is a sortable table,
  one row per mission (Mission, Type, Title, Status, Est. time, CR, Generated), sorted by series then identifier, the family filter (« Type »)
  first, the sheet when a row is opened. The V3 screen now does the same: a folded line (state sign, identifier, title, family · series,
  origin → destination; two lines of text at most at 390, one on a wide screen), the rest at the unfold (state in words, number, operation,
  path, « Corriger », « Retirer »); the lines to check first, then by series and identifier; family filter and search at the head; sixty
  lines before « N autres » (a table, not the seven of a list); the explanation of the screen moves to the tooltip of its title and to the
  help (twenty missions seen at 1 280 × 800). Nothing changes in the data nor in their guards. N43 (red before: 7 lines of 24).
- **13 Nov 2026 — the registry read bounded, and « not read » said** (Sécurisation, audit 174 on db091c505): `readRegistry`
  (frame/lib/mission.js) only folded the spaces; the identifier is now cut at 12 signs (the X-001A form has 6; an old « BFM-001A » or
  « 71 » fits), the title and the operation at 120, origin and destination at 80. Older than SOG-0286: beyond `REG_READ_MAX` (500 files)
  `regLoad` marked the lines « ok » without reading them; they are now « notread » (sign « ? », « fichier non lu (au-delà des 500
  premiers) », listed last), the count says « 500 fichiers lus sur N », and the plan of « Mettre à jour » does not count them as lines
  without a file. N44 (red before on both; counter-test of the limit with the old module.js: 503 « ok »).
- **13 Nov 2026 — the display may shorten, the identity never** (Sécurisation, audit 176 on 81148257a; amends the entry above):
  `readRegistry` cut the identifier at 12 while `planOf` / `applyPlan` compare `cut(raw.id, 40)`; a line of 13 to 40 signs under a folder
  not of the X-001A form became « ancien identifiant » (the plan rewrote its id to 12 signs) and two lines sharing their first 12 became
  doubles (the second removed) — a bait any pilot could set. The identifier keeps 40 signs in the reader (what registry.js compares;
  `entryOfMission` already did, Fuel's `r.id === missionId` follows the reader); the registry line shortens it to 12 for display only,
  whole in the tooltip. N45 (red before: former [0], dup [1], the plan changed the registry).
- **13 Nov 2026 — the summary in full on the first page** (SOG-0291, written by Features SOG): the user read the summary clamped at two
  lines (SOG-0051, `.ms-summary` line-clamp) as « un extrait de la description longue ». The first page now shows `summary` whole under
  its name (« Résumé », an `h3` inside the same block: still seven elements); beyond `SUM_MAX` = 600 signs it is cut at a word with « … »
  and « Lire la suite » opens the Detail, which then carries it in its own « Résumé » section. The Detail's « Description » carries
  `detailed_description` (and the notes) only — the summary is no longer repeated there. N46 (red before: no « Résumé », the text
  clamped); N9 now asks for the summary uncut.
- **13 Nov 2026 — a family is chosen by its letter, and its subtype** (SOG-0292, written by Features SOG): the family lists of Missions
  and of the Registry say « T · AIRLIFT · Transport aérien / logistique » — the letter (`familyLetters`, the table of the themes; for a
  family outside the table, the most frequent letter of its identifiers « X-001A »), then `familyText` — sorted by letter, letterless
  families last. One function (`famFilterHtml`) for both screens; once a family with two subtypes or more is chosen, a second list
  « Sous-type » sits beside it (the theme's series label when known: STRATEGIC → « Transport stratégique »; else the raw value, cut at 60
  for display), and changing the family drops the subtype. « Corriger » edits no family today (title, series, number, operation), so it
  has no list to change; the editor's Famille field (SOG-0287) will take `famChoices`. The report's families (per airline, SOG-0041) are
  untouched. N47 (red before: « SAR · … » sorted by code, no subtype).
- **13 Nov 2026 — the search reads the content of the missions, from an index in memory** (SOG-0288, written by Features SOG): no
  written index (the ergonomist's objection: a file written to the repository for a display comfort). At the first keystroke
  (`ensureIndex`), the module lists the mission files already on the device (`data.cached('missions/')`, no network) and reads only those,
  without `wait` — a fresh copy sends nothing; a copy older than the known tree is re-read as any read does (SOG-0235, the data layer's
  rule, not the search's). `search.js` (pure): `fold` (lower case, no accent, any non-letter as a space: « clermont-ferrand » =
  « Clermont Ferrand »), `missionFields` (title, summary, description, objectives, risks, places, notes, callsigns, types; 4 000 signs per
  field, 16 000 per mission — the file is written by any pilot), `rowFields` (the registry line: what the search read before), `where`.
  A mission whose file is not on the device is searched on its line and counted (« n missions non lues »); a word found outside the id and
  title says where (« dans : risques », three fields at most), escaped. One function (`qWhere`, memoised per query) for Missions › Choisir
  and the Registry; a mission opened later joins the index; new registry rows drop it (rebuilt at the next keystroke). Measure (N49): a
  hundred missions of about 3 ko, index ready in under 50 ms, a keystroke under 2 ms on this workstation. N48 (red before: « averse » only
  in a risk found nothing), N49.
- **13 Nov 2026 — the mission editor, step 1: the Cadre** (SOG-0287, mock-up validated by the user on 13 Nov, written by Features SOG):
  « Créer une mission » at the head of the Registry, « Modifier » and « Dupliquer » on the unfolded line (the ergonomist's answer 4); one
  screen, six steps of the mock-up, only the Cadre open in this push (the others disabled with « arrive dans un prochain lot », one push
  each). `editor.js` (pure): `cadreOf` / `withCadre` touch only mission.{ id, type, subtype, series, number, theatre }, title, origin,
  destination — every other key of the file is kept (the file is read in js-yaml's CORE schema: dates stay texts); a place whose ICAO
  code does not change keeps its position, else it drops (« À compléter » › Lieux). Blocking: a family, the form of the identifier, the
  family's letter and an identifier free in the registry — never for the edited line's own unchanged identifier (a file whose family
  differs from its letter stays editable). `numbering` proposes the next number of the letter and the family's current series.
  « Enregistrer » = `data.put` of the file then of the registry line (re-read first, `regAdd` / `regEdit`), on the device: they go with
  the grouped send (answer 1, SOG-0279), never `sendNow`. A changed identifier writes a new file, the old one is never deleted, the line
  keeps the old id (readRegistry shows the new one, formerId the old). No airline written: personal by default (answer 3, N17). Subtype:
  the family's list (theme series) plus the line's own value (answer 2). The commercial family (COMMERCIAL, CAT, E) is left out of the
  list until the ergonomist answers on its reduced Cadre. Not in this push: the map thumbnail of the preview (with Lieux), the aero base
  lookup of a departure (with Lieux). Missions › Registre « Corriger » is now « Correct » / « Korrigieren » (« Edit » is the editor's).
  N50 (red before: no « Créer une mission »).
- **13 Nov 2026 — the mission editor, step 2: the Équipes** (SOG-0287, written by Features SOG): `ED.OPEN` lists the steps delivered
  (« Suivante » goes to the next one, a step not delivered stays disabled). `teamsOf` / `withTeams`: one row per team (callsign, type —
  written in capitals —, service, role), 40 at most (the reader's bound); a kept team keeps its other keys (merged by its place in the
  file), an empty row is dropped, no team left removes `teams`. The rows typed are kept from step to step (`s.ed.teams`, read from the file
  at the first opening of the step) until « Enregistrer » or « Annuler ». The `aircraft` block is not touched here. N51 (red before:
  « Suivante » disabled); N50 now asks for the six steps with the Cadre open, not for the list of the delivered ones.
- **13 Nov 2026 — the mission editor, step 3: the Lieux** (SOG-0287, written by Features SOG): the mock-up's rows (CIBLE, ZONE, PT, RDV,
  « ID · nom », a detail line, « Modifier »), plus two rows the mock-up did not draw — DÉP and ARR, their position only (their name is the
  Cadre's) — because « À compléter » sends there for a departure without position. `placesOf` / `withPlaces`: positions typed in decimal
  degrees (the decimal comma read), shown in degrees and minutes; empty or out of bounds = null, « à placer » (the V2's form); a zone's
  centre written where the file had it (centre: { lat, lon } or flat), a polygon keeps its points (moved in the V2 for now), every place
  keeps its other keys (merged by its place in the file); target, zones, points and rendezvous rewritten from the rows, an empty kind
  removed. Changing the departure or arrival in the Cadre after the Lieux resyncs their row (the position stays only with the same ICAO
  code). « Sur la carte » opens the Carte on the mission (read only: placing a point on the map comes later, with the map studio's rules).
  60 places of a kind at most. N52 (red before: the Lieux step disabled).
- **13 Nov 2026 — the mission editor, step 4: the Récit** (SOG-0287, written by Features SOG): the mock-up's five elements — summary
  (a count of signs; 600 advised because the sheet shows it whole up to there, SOG-0291 — beyond, the count turns amber, the text is never
  cut at writing), description (paragraphs separated by a blank line, the reader's form), main objective, secondary objectives (one per
  line, 20 at most), load (description, mass, passengers on one row). `storyOf` / `withStory`: the other keys of `objectives` and
  `payload` are kept (constraints…), an emptied block is removed; line ends normalised. N53 (red before: the Récit step disabled).
- **13 Nov 2026 — audit 182: the editor writes only what the pilot changed** (Sécurisation proved two defects in 3ace1a58f…6dc8740f5;
  fixed by Features SOG): (1) opening the Équipes step then « Enregistrer » without any edit lost teams beyond 40, dropped entries without
  name nor role and re-cut long texts; (2) a mission file with YAML aliases froze the save (`noRefs` unfolds an alias bomb). Rule, for
  every step: `withCadre`, `withTeams`, `withPlaces`, `withStory` compare what the pilot sees with what the file gives (`cadreOf`,
  `teamsOf`, `placesOf`, `storyOf` of the same document) and write only the fields that differ; an unchanged entry stays the file's own
  object (a plain text, an entry with other keys alone), the entries beyond the bounds shown (40 teams, 60 places of a kind) stay
  untouched at the end; « Enregistrer » with nothing changed writes nothing (`same`, « Rien à enregistrer ») — the file stays identical,
  byte for byte. Nothing is prefilled from elsewhere than the file: the registry's series of a file without one is a placeholder.
  `shapeOf` refuses at opening a file where an object appears twice (a YAML alias) or of more than 100 000 nodes: « il se modifie dans
  la V2 ». N54 (red before: the untouched save rewrote the file, header, `number`, cut texts) — counter-test of the guard: without
  `shapeOf`, N54 is red — the alias file opens in the editor.
- **13 Nov 2026 — the editor read against the mock-up, the ergonomist's remarks** (SOG-0287, written by Features SOG): the team fields
  have their visible labels on a phone (the header row says them on a wide module); a zone's kind is a list said in words — « recherche »,
  « travail », « à éviter » for search / mission / exclusion, the generator's three kinds (PROMPT_GENERATEUR_MISSIONS, modules/maps) — the
  file's own value kept and offered when it is another; the step marks are round; on a wide module the editor fills the height and the
  action bar sits at its foot, aligned on the form column (a grid that reuses the steps column). Still to come, said: the map thumbnail
  of the preview.
- **13 Nov 2026 — the mission editor, step 5: the Risques** (SOG-0287, written by Features SOG): one row « danger → parade » per risk,
  « Modifier » opens hazard, consequence, mitigation on the spot, « + Risque » adds one at the end (40 at most, the reader's bound). The
  mock-up's « niveau » is NOT written: the V2 schema (PROMPT_GENERATEUR_MISSIONS) has no level and would not read it — said here rather
  than inventing a key. `risksOf` / `withRisks` follow the audit-182 rule (only changed fields; an untouched risk, a plain text one
  included, stays the file's own; beyond 40 kept; N54 now opens this step too). A removed risk also leaves `i18n.<lang>.risks` at the
  same place (the prompt: « même ordre que risks »); a changed risk keeps its translation as it was (to be redone in the V2's generator).
  N55 (red before: the Risques step disabled).
- **13 Nov 2026 — audit 186: a single-object entry kept; no anchored document is ever rewritten** (Sécurisation proved two defects;
  fixed by Features SOG). (1) The reader accepts `rendezvous`, `zones`, `turning_points`, `teams`, `risks` written as ONE object
  (frame/lib/mission.js `list`); `placesOf` / `teamsOf` / `risksOf` listed arrays only and `withPlaces` rebuilt every kind at every
  edit, so moving the target deleted a single-object rendezvous. Now the editor reads them as the reader does (`arrOf`: an object = one
  entry) and a kind whose rows are all unchanged keeps its key exactly as the file writes it (a single object stays a single object);
  an edited one becomes a list. (2) Only the editor's reading was guarded: `registry.js withHeader` (every registry write), `add.js` and
  `move.js` dumped repository documents with `noRefs`. `shapeOf` (and `NODES_MAX`) move to frame/lib/mission.js; the module's `parse`
  says an anchored registry or mission « illisible » (`why_alias`: write the repeated object out in full) — so the registry is never
  rewritten (regPut / edRegister refuse an unreadable registry) and « Mettre à jour » stays off; `withHeader` throws on an anchored
  document (belt and braces), `add.js` refuses it (`alias`), `move.js withAirline` returns null before `JSON.stringify` / dump. The
  editor's refusal says how to remove the anchor (the audit's note). N56 (red before: the single rendezvous was not even listed); the
  nine-level registry of the audit is said unreadable at once and refused by `withHeader` in under a second.
- **13 Nov 2026 — the mission editor, step 6: Chronologie et cartes — the six steps delivered** (SOG-0287, written by Features SOG):
  the chronology of ONE mission is `timeline.events` (shared/mission_exercise.js `missionTimeline`: at « H+30mn », place = an id of the
  mission's places or none, text) — the exercise's events (`events` of the Z mission, kind radio / pli, reveals) stay out, with the
  exercise organisation (the mock-up's « hors de l'éditeur »). `eventsOf` / `withEvents` follow the audit-182 rule (the other keys of
  `timeline` kept, 60 events). The maps: the declared ones listed (a map centred on a place without position is said, and listed in
  « À compléter »); « Proposer les cartes depuis les lieux » ports the V2's `proposedMaps` (general, target and its detail, one detail per
  rendezvous, one per zone) and adds ENTRIES only, at the end — never removes or rewrites a declared map, even one whose path the reader
  refuses; the images are made in the V2 map studio. « À compléter » read `timeline` as a list (always « aucun événement »): it reads
  `timeline.events` now. N57 (red before: the step disabled); N54 opens the six steps; N50 now asks for the six open.
- **13 Nov 2026 — the commercial family in the editor: a link flight** (SOG-0287, the user's addition of 13 Nov, granted: COMMERCIAL /
  CAT / E; written by Features SOG): the family list offers « E · CAT · … »; its Cadre is reduced to departure, arrival, airline
  (`airline` at the top level, the form of move.js « Changer de compagnie »; « Personnel » = no key), load (the subtype, the theme's
  series: Passagers, Fret…), aircraft (`aircraft[0].type`, its other keys and the other aircraft kept), then the title, the identifier and
  the series. The title is proposed by itself (`liaisonTitle`: « LFPO → LFRS », the ICAO codes, else the names) and follows the two ends
  as long as it is the proposed one or empty — a title typed by the pilot is never replaced. « À compléter » of a link flight asks the
  aircraft and neither theatre, teams, risks nor chronology. `cadreOf` / `withCadre` gain `airline` and `aircraft` under the audit-182
  rule (written only when changed; N54 still identical). N58 (red before: no commercial family offered).
- **13 Nov 2026 — audit 187: a risk whose danger is under « title » or « name » is kept; translations stay aligned; the registry's node
  budget** (Sécurisation proved the defect in 92906e900; fixed by Features SOG): `withRisks` kept an edited risk only `if (o.hazard)`,
  while the reader and `risksOf` read the danger from `hazard`, else `title`, else `name` — `{ title: Birds, mitigation: old }` with its
  mitigation edited was dropped and `i18n.<lang>.risks` left with one entry too many. Now the danger is tested as `risksOf` reads it; a
  danger cleared on purpose still removes the risk (the stated rule), and every risk removed by either path (absent from the rows, or
  emptied) leaves its translation at the same place. Note 3: `shapeOf(doc, max)`; the registry is read and dumped with its own budget,
  `REGISTRY_NODES_MAX` = 1 000 000 nodes (the 100 000 of a mission is about two thousand registry lines). N59 (red before: three risks
  out of four, budget shared).
- **13 Nov 2026 — audit 190: the chronology where the file keeps it; the shapes the reader tolerates, step by step** (Sécurisation proved
  the defect in 2dfa0aeca; fixed by Features SOG): a `timeline` written as a LIST (the old form) was not shown and an added event wrote
  `timeline: { events: [the new one] }` over it — two events in, one out. Now `eventsHome` finds the events where the file keeps them
  (`timeline` as a list, `timeline.events`, `chronology` as a list or `{ events }`) and `withEvents` writes them back THERE, never
  replacing the container; an event's text is read and edited under `text`, else `description`, else `label`. The three notes: proposed
  map file names carry the identifier only when it has the form `^[A-Z]-\d{3}[A-Z]?$` (never a free text in a file name); a `null` entry of
  `aircraft` stays (only the first aircraft is touched); an event under `description` / `label` (above). The fourth audit of the same
  family, so the review asked: **every shape the reader tolerates (frame/lib/mission.js, shared/mission_exercise.js), how each step reads
  it, and the case that covers it** —
  - *Any step, untouched:* the file comes back identical, byte for byte; « Enregistrer » with nothing changed writes nothing (N54 opens the
    six steps; N60 runs the six round trips on one file holding every shape below). Anchors / over 100 000 nodes: refused at opening (N54,
    N56); the registry, 1 000 000 nodes (N59).
  - *Cadre:* `origin` / `destination` given as a text (the reader ignores them): not shown, kept unless the pilot types a place (N60
    identity); `mission.airline` or top-level `airline` (read both, write top level); `aircraft` as one object or a list with `null`
    entries: only the first is edited, the rest kept (N60); a `series` absent from the file: the registry's is a placeholder, never written
    (N54).
  - *Équipes:* `teams` as ONE object (one entry), entries as plain texts or with other keys only, more than 40: kept, only changed fields
    written (N54, N60).
  - *Lieux:* `rendezvous` / `zones` / `turning_points` as one object: kept as an object unless that kind is edited (N56); a zone's centre
    under `centre`, `center` or flat `lat` / `lon`: edited where it is (N52, N60); `radius_km` or `radiusKm` (N60); a polygon under
    `points`, `polygon` or `vertices`: kept, never shown as editable (N52); `participants` as a single text (N60); positions out of range
    → null only when the pilot edits them (N52, N54); more than 60 of a kind kept (N54).
  - *Récit:* `objectives` as a list (read as secondary, kept unless edited) or `secondary` as a single text (N60); `payload` other keys
    (constraints) kept (N53); `notes` (text, list or `{ text | description }`) not edited here, kept.
  - *Risques:* a risk as a plain text, its danger under `hazard`, `title` or `name`; `i18n.<lang>.risks` kept aligned when one leaves
    (N55, N59, N60).
  - *Chronologie et cartes:* as above (N57, N60); `maps` entries as plain file names: listed by that name, never rewritten (N60); a map
    under `center_ref`: read (N57).
  Also, from the ergonomist's reading of the step: map kinds said in words (« générale », « cible », « détail », « détail du
  rendez-vous », « zone ») instead of `general · general`; for a link flight, « À compléter » no longer asks the positions of the two
  aerodromes (they come from the aero base by their ICAO code) nor the story (optional).

## 13 November 2026 — the container breakpoint of the sheet is 850 px (SOG-0331)
`@container (min-width: 900px)` became 850 on the four rules of the sheet (`.ms-evrow`, `.ms-edteam`, `.ms-edgrid`, `.ms-sheet`), by V3 Frame, a one-line exception to this module's file: at 1 100 px the whole left bar leaves the module 858 px and the second column was lost as the window grew (the « blinking » right column). Noreg A191 (generic rule), captures at 940 and 1 100 px: two columns. See `frame/design/DECISIONS.md`.
- **13 Nov 2026 — SOG-0036, the series of a mission added from its file** (the user's answer to Q-0048: « Il faut garder
  LETTRE-FAMILLE-NUM-SUFX […] on garde le nommage V2 »; Features SOG's counter-proposal kept). The series stays a NUMBER: `entryOfMission`
  takes the file's `mission.series` (1 to 99999), else the family's current series (the largest of the registry, `seriesRows`), else
  nothing — never the letter. Vocabulary: the final letter of an identifier, A to Y, is a flight linked to the mission without suffix
  (« vol lié »), Z its organisation (« organisation »); never « variante ». N61 (red before).
- **14 Nov 2026 — SOG-0114 (A) « équipier »: « Mes missions affectées » at the head of Missions** (the ergonomist's decision of 13 Nov,
  16 h 05: no usage flag — the group exists as soon as an assignment carries my trigram, and not otherwise). `assigned.js` (pure) reads
  the V2 index `missions/affectations.json` as it is (SPEC § 6): my lines (by trigram), a cancelled one or a take-off more than 12 h past
  left out, by take-off; every field bounded (the index is written by any pilot: audit 157). Each row: the mission, the take-off
  (aerodrome, time Z), the aircraft and the callsign; `rendezvous_at` (ISO or « H±n ») and `meet[]` when the line carries them (SPEC
  § 6, the CPCO will write them): a channel with an https address (« Ouvrir », never javascript: nor data:) or a value (« Copier »,
  frame/lib/clipboard.js); a channel with neither is not shown; « Préparer ce vol » by Fuel's door. Painted in place after the read
  (the list and the search field are not redrawn). NOT here: the crew's rendezvous in the assignment (B, waits for the CPCO), the place
  of the rendezvous (not in the assignment yet), keeping an assigned mission out of the draw. N62 (red before).
- **14 Nov 2026 — the note of audit 194: a bare `timeline` is left alone** (Sécurisation: « A timeline that is a bare text […] is replaced
  by { events: […] } at the first added event […] leave a non-container value alone »). `eventsHome` takes `timeline` only when it can
  hold events (absent, a list or an object), else `chronology` on the same terms; with both bare values there is no home: `withEvents`
  writes nothing, and the Chronologie step says « La chronologie de ce fichier est un texte : elle n'est pas modifiée ici » instead of
  « + Événement » (`eventsStorable`). N63 (red before).
- **14 Nov 2026 — SOG-0287, what was left: the preview's map thumbnail, and a liaison aerodrome placed from the base** (the mock-up
  `maquette/editeur_lieux_1280.png`). `thumbHtml` draws a sketch, not a map: departure and arrival (accent colour), the target (red),
  the zones with a radius in dashed circles, a zone without one in a dashed square, the turning points and the rendezvous, in an
  equirectangular projection around the mean latitude; nothing without a placed place. A departure or an arrival without a position in
  the file is placed from the base (`adPosOf`: `aerodb.aerodromes({ icao })`, asked once per code, the preview redrawn at the answer);
  the file is not written for it (« À compléter » still asks a non-liaison mission for its positions; a liaison's come from the base,
  the decision of 13 Nov). A polygon zone without a centre is not drawn (the reader gives only its number of vertices). N64 (red before).
- **14 Nov 2026 — « Mes missions affectées » above « Tirer au sort »** (the ergonomist on the N62 capture: for an assigned pilot, his mission
  comes before the draw). The group is the first thing of the list card, above the row « Tirer au sort / Ajouter des missions / Registre ». N62 extended (red before).
- **14 Nov 2026 — SOG-0344: on a phone, a mission's title takes the whole width of its row** (the user's iPhone photo: one word per line in a
  narrow column, the details beside it). The list rows (`.ms-mrow`, on the frame's `.f-item`) are one column: identifier and title, then
  the route, the aircraft and the time in small type; the list card is a size container and the two columns come back only from 560 px
  of card (the ergonomist's threshold). N65 (red before at 390).
- **15 Nov 2026 — SOG-0365: only the missions whose file is on the device are offered** (a phone, d091ecf, still true on 0721a0c:
  « On tire une mission au sort, mais le fichier est introuvable »). `unlisted` already lists the device's tree of `missions/`; it is kept
  (`s.tree`, nothing more read) and `filtered` keeps only the rows whose file is in it (`playable`; an unknown tree filters nothing), so
  the list and the draw offer only readable missions; a file the module writes (« Ajouter », the editor) joins the tree. None readable:
  the list and the draw say « Aucune mission lisible sur cet appareil : synchronisez » instead of drawing. A file missing at the opening
  (gone since the list) names its mission (`missing`: id, title, path). It changes two older rules, on purpose: N5 no longer lists the
  absent X-006A, and N48's search no longer offers the unread X-503A in the list (the « non lue » line still counts it, the Registry
  still finds it). Fixtures that listed registry lines without files get them (`with_files`). N66 (red before).
- **15 Nov 2026 — SOG-0365, the ergonomist's arbitration: the rule is « the file EXISTS in the device's tree », not « already read »**.
  A mission whose file is in the tree but not read yet stays in the list, the draw (which reads it) and the search (found on its registry
  line); only a line WITHOUT a file leaves them, and is not counted « non lue » either (`unreadHtml` counts the playable rows); the
  Registry shows it « sans fichier ». N48 back to X-503A found (its file in the tree, empty here: out of the index), plus the counterpart:
  X-504A, a line without a file, not offered.
- **17 Nov 2026 — the editor's decisions written by the session « Création de missions » are in [EDITOR.md](EDITOR.md)** (from SOG-0439, the references to the places; this file keeps the earlier ones).
- **18 Nov 2026 — the search reads the public part of a mission** (SOG-0448, written by Features SOG; the ergonomist: « une vraie fuite »): `missionFields` (search.js) indexed the whole mission, so a place cited only by a closed drawer (its target, a point of its onward route, a rendezvous, its hidden zone) made the mission come out of a search — the drawer given away. The index now reads `pilotView(mission, [], { mine: false })` of the reader, for every mission: the visible part alone, fail-closed, one rule written once (frame/lib/mission.js). Both callers (the index built at the first keystroke, a mission read at its opening) go through `missionFields`, so neither can skip it. Limit, chosen: the openings of each device are not followed in this version — a word of a drawer already open does not find the mission either (following them would mean re-indexing at each opening, with a cost on a hundred missions, N49). N32 (red on the parent: the five hidden places found).
- **18 Nov 2026 — two views of a mission: the Brief and the Workshop; the line of choice** (SOG-0455, written by Features SOG; the user: « un utilisateur qui veut une mission a un brief d'abord, pas une carte » ; « pour choisir, on a besoin d'une durée estimée, d'un nombre d'appareils, d'un théâtre »; mock-up `maquette/brief.html` accepted by the ergonomist). The Brief is the mission sheet of before (first page and Detail, through pilotView), its line of choice under the title, « Préparer ce vol » first and kept in reach on a phone (the actions bar sticks to the bottom while the first page scrolls). A registry line offers « Brief » first, then « Atelier » (the former « Modifier »), « Dupliquer », and « ⋯ » with « Corriger la ligne du registre » and « Retirer du registre » — « Corriger » is kept: it is the only gesture for a line whose file is missing or unreadable (the Workshop cannot open it), and for the fields of the registry alone (number, operation). « Retour au registre » gives the registry back at the same line, unfolded and in view; « Atelier » is offered in the Brief only when it was opened from the registry. The line of choice (`choice.js`, pure): what the file says; a missing duration is computed on the route given (`routeNm`) at the speed of the file, else at a typical speed of the aircraft's CLASS (helicopter 120 kt, piston 130, turboprop 250, jet 420), the class read in a data of the type — its ICAO description through `aerodb.aircraft().classify`, the full type text first (the type base knows its aliases), then its first designator — never a list of types; rounded to five minutes, marked « ≈ » with its title and a legend under the registry; an unknown class: nothing. The number of aircraft is the reader's. The theatre: `mission.theatre`, else the country `mission.country` named by the browser (Intl.DisplayNames), else the State of the departure aerodrome given by `aerodb.suggest` (the country of its zone) — a fact, without « ≈ », no table of ICAO prefixes; an unknown aerodrome: nothing. The registry reads it on the public part of the mission (pilotView, no drawer open). Measured on the data repository (102 missions, counts only): a duration written in 8; with the class rule 86 show one (8 written, 78 « ≈ »; 5 without a route, 11 of a type the base does not classify); `mission.theatre` written in 5, `country` in 3 — the two fields are read by `frame/lib/mission.js` (asked of « Création de missions »). N33.
- **18 Nov 2026 — the existence of the drawers is hidden; one chooses to see the full content** (SOG-0459, written by Features SOG for its part: the registry, the Brief's line of choice, the search; the user: « même le fait qu'il y en ait devrait être masqué »). The registry says nothing of a drawer (no badge, no count — it never did); the line of choice is computed on the public part (pilotView, no drawer open) in the registry AND in the Brief; the search reads the public part since SOG-0448 (82b03fca0), so it follows whatever the reader hides. The box « Voir le contenu complet des missions » sits in the registry's head: unticked at each mount, kept in the mount's state only (`fullView`) — never saved, nothing queued; leaving Missions or reloading unticks it; the workshop reads it through `edInit({ state })` to open a mission in full (« Création de missions »). N34 (red if the box were saved: after the reload it would stay ticked). The line of choice reads nothing a drawer adds (route of the first part, aircraft, written time, theatre), so the pilotView guard there is a second wall, not a case of its own.
- **18 Nov 2026 — the Detail keeps the sections as the pilot left them** (SOG-0448, its side effect: the sheet is redrawn when a drawer opens, 90bd284f1): `draw` reads, in the screen it replaces, which sections of the SAME mission were unfolded, and `detailHtml` follows them (`s.open.secs`); another mission, or the same one opened anew from the list, starts with the sections of the design. N35 (red without it: the objectives fold up on the way back to the Detail).
- **18 Nov 2026 — « Ajouter des missions » reads an assistant's answer: its code blocks** (SOG-0460, the step « 2. Coller la réponse », delivered before the prompt — the user: « dès que tu as un import, je peux alimenter le registre »). Measured first on an invented mission of « Création de missions » (three drawers, an outline zone of five points): pasted alone it is read whole (text kept as it is, 59 keys); in a pool it is rewritten with its 59 keys (comments and trailing zeros lost); but an answer as it arrives — a sentence, a « ```yaml » block, a closing word — was REFUSED (« end of the stream or a document separator is expected »), and a tab indentation too, in js-yaml's English. `paste.js` (pure, mine: add.js is « Création »'s) takes from the pasted text ALL the « ```yaml »/« ```yml » blocks, else all the bare « ``` » blocks, each as a source; the text outside them is ignored and said; no block: the whole text as before. Untrusted input: a text over 1 MB is not cut (add.js refuses it by its size), at most 21 blocks are taken (the 21st makes add.js refuse « too many »), an unclosed block runs to the end. A tab in an indentation is refused by its own sentence, never converted (a conversion can change a structure). A YAML error is said in the screen's language, with the line of the PASTED text (the block's offset added), never the reader's English message. The report says nothing of drawers. The place of « 1. Copier le prompt » is posed, empty (`[data-promptstep]`): its text is « Création »'s, after Q-0100. N36.
- **18 Nov 2026 — the choice line reads the departure with the shared field's rule** (the relay's queue, after the helipads of SOG-0465): `choice.depIcao` takes `isCode` of frame/lib/ad_field.js (four signs or a helipad's list code) instead of its own four-letter pattern; one rule for every reader. N33, pure part.
- **18 Nov 2026 — the workshop's profile: what Missions declares** (SOG-0464, asked by Création, granted by the ergonomist 18 Nov 11:24 under Sécurisation's review). meta.files gains profile_embed.js and the scripts it loads (aero_symbols, vertical_profile, profile; render.js was there); meta.net gains `s3.amazonaws.com/elevation-tiles-prod`, the Map's EXACT entry — not the narrower `/terrarium/` path asked, which would have added a source to connect-src. The CSP is the union of the modules' net (tools/csp_policy.py module_hosts): N145 checks every Missions host is the Map's, and the sources are the same without Missions (counter-test: the `/terrarium/` variant fails both checks).
- **18 Nov 2026 — back from the Map, the same mission** (SOG-0503; the user, SIG-7b206c7a34: « mission : voir la carte. envoie la carte. mais le retour ne se fait pas »). Opening a mission pushed a history entry with the SAME address and no id: the Map's link (`?app=pilot#maps?mission=…`) loads the Map, and the browser's back came to an entry the new mount could not read — the list. Now the entries « open » and « detail » carry the mission's id in `history.state`, and the mount, once the rows are read, reopens that mission (its detail too) without pushing anything: « Retour » and the browser's back then go on as before (first page, then the list). The address does not change (no hashchange, no remount while browsing). The Map has no « back to the mission » link of its own; the user's idea of showing the mission inside the workshop's map waits for the ergonomist. N146.
- **18 Nov 2026 — the registry as a sortable table** (SOG-0487; the user, Q-0115 / Q-0116; mock-up tri_registre, the contract). The rows are drawn by Missions, the header, the phone bar, the gestures and the kept state by frame/lib/sortlist.js. ONE variant is drawn at a time — the table when the module's content box is wider than 700 px (the width of sortlist's container query), the list below — and redrawn when the width crosses it (ResizeObserver), so a selector never meets a hidden twin. The old order (not in the registry, to correct, read, not read) is the sort of the « État » column; « N autres » applies after the sort, and a new sort starts again from the first lines. The sheet carries `data-rowid`'s id and its place: a place taken by another mission after a removal shows nothing. The browser's Back closes the sheet (one history entry, pushed at the first sheet). Dropped on purpose: « twenty missions seen without scrolling at 1 280 » (SOG-0286) — the mock-up's rows are 44 px buttons high; the family filter stays a list (the decisions say nothing of chips). The aircraft of the sheet are grouped by type (« 2 × EC45 »).
- **24 Nov 2026 — the browser's popstate that LEAVES Missions is not the module's** (SOG-0609, fix; measured by Création under the lock). `s.onPop` returns at once when the address is no longer Missions (`missionsHash`: `#missions`, `#missions?…`, or empty, the module shown by default). Before, the skip of the sheet's stale entry (SOG-0487) ran on EVERY popstate: the gear (⚙, `#settings`, a frame screen laid over the mounted module) was followed 3 ms later by a `history.back()` to `#missions?view=registry`, and the workshop opened from a sheet closed. The entry stays marked stale and is skipped by the Back that returns into Missions, so the Back from Settings gives the workshop back, its work kept. The relay's second criterion (« nor while the workshop is open ») is NOT taken literally: inside Missions, with the workshop open, the skip of the stale entry is what makes ONE Back leave the workshop (the frame then asks or says « Brouillon gardé », N196); made inert, the first Back would do nothing. Case N254 (N249 to N253 are SOG-0468's), red before; N43 (the Back that closes the sheet) unchanged.
- **19 Nov 2026 — the user's tolerances replace the file's radius where he set them** (SOG-0507; the user, through the relay: « toujours valable à 2 nm », « forcément… ± 1 nm », and the tiers of a precision landing; the rule: « les chiffres de l'utilisateur remplacent le rayon du fichier là où il les a posés »). `drawers.js` now judges: a required stopover of an arrival at 2 NM (`TRANSIT_NM`, `stopsDone`), whatever the radius of the arrival; an arrival on an airfield at 1 NM (`AD_NM`) whatever the key's `radiusNm`, for `finding`, `stands` and `catchUp` (speed and ground stay the key's rules); a precision landing on a geographic point (the workshop's « landing » condition, `holding`, `standsHeld`, the steps of a sequence) by TIERS of distance to the target point — `excellent` ≤ 0.05 NM, `parfait` ≤ 0.1, `réussi` ≤ 0.2, `partiel` ≤ 0.5, beyond: missed — « down » from `partiel`, so 0.5 NM replaces `radiusM` (no longer read). Exception: when the target is an airfield of the route (`rule.point` `ORIGIN` or `DESTINATION`) the airfield's 1 NM applies, with no tier. Kept as the author wrote them: the hover, the overflight, the object and the zone. A polygon has no position, so no tier (the rule is already unreadable there). The finding of a precision landing carries `tier` and `distNm` (the fix `to` to the target, rounded to 0.001 NM); the record writes and reads them bounded (a `tier` outside `TIERS` or a `distNm` outside 0 to 0.5 is ignored → null; an old finding stays readable); at the reader's the tier shown is RECOMPUTED from `to` on his own key (`replayTier`, `state.tier`), never the one another pilot wrote. For now the tier only serves the drawer's line and the finding (Q-0117: what it will be used for — score, report — is open). The thresholds are tested on both sides in N80 (162 checks) and N81 (114).
- **19 Nov 2026 — an imported mission is registered** (SOG-0520; the cause, read by Création and confirmed: `addWrite` wrote the mission file and never its registry line, so the registry, read again at each opening, filed it among the missions « pas dans le registre », with no gesture and no workshop). `regAddWritten` runs at the end of the import: the registry read again (another pilot may have written it), the entry of each written mission built by `RG.entryOfMission` (the same as « Mettre à jour le registre »: the fields of the file, bounded; its series, else the current series of its family), added only when its identifier is not already there (`RG.planOf`), written with its header. Nothing else is corrected there (doubles and old identifiers stay for « Mettre à jour »). An unreadable registry is never rewritten (said), an absent one is created. N190. The adding of lines is `RG.addMissions(doc, found)` in registry.js (the import and the gesture below share it). (b), decision of the relay: a mission imported before the fix stays « pas dans le registre »; its sheet and its « ⋯ » carry « Inscrire au registre » (`regenrol`), which writes its line through `regPut` (the registry read again, a registry changed by another pilot refused as stale) — an explicit gesture, never a silent write when the registry opens; the line takes only the fields of its file, bounded (`RG.entryOfMission`). Its sheet closes by `regSheetLeave`: the history entry of the sheet is skipped at the next Back. N191.
- **19 Nov 2026 — the first page's foot is declared to the frame** (SOG-0517, decision of the relay with Création): `.ms-first > .ms-actions` is sticky above the tab bar but is not a `.f-bar`, so a floating note sat on its buttons (4 covered at 390, 3 at 1280 in a short window). It carries `data-f-foot` (frame/INTEGRATION.md, A354): the frame measures it as a bar and lifts `.f-notes` above it. N192.
- **19 Nov 2026 — the YAML of Missions read in the CORE schema** (SOG-0522, Sécurisation): `parse()` (the registry and the missions of the repository), `add.js` `read()` (the texts pasted or chosen in « Ajouter des missions »: an unknown tag refuses the text, reason yaml at its line; `MS.shapeOf` still before any writing), the reread of « Ajouter des missions » (`addWrite`) and `move.js` `withAirline` read with `{ schema: jsyaml.CORE_SCHEMA }`, as the workshop already did. The default schema made Dates of unquoted dates (and the rewriting of the registry dumped them « 2026-11-19T00:00:00.000Z »), built `!!set`, `!!binary` and the merge key « << », while the reader (readMission, readRegistry, shapeOf) expects dates that stay texts. Now an unquoted date stays a text, « << » is a plain key, an unknown tag such as `!!binary` makes the file « illisible » (said at its line), never an error out of the page. No execution was possible before (js-yaml 4.1 builds no function). N193 (the registry), N194 (the import).
- **19 Nov 2026 — the flight judges the « refill » condition: down at the station, on the heading, for the time, then gone** (SOG-0521, the user: « atterrir, se placer contre l'objet, faire un refill (mini 5 mn), repartir » ; « orienter la bestiole dans le bon sens »). A hold like the landing and the hover (`HOLDS`, `holding`) with one more state: when the hold is complete the drawer is « filled » and opens only at the first fix that is no longer down in the circle (in the air, or outside it with a readable position; an unknown ground inside is no departure; `departure` false opens at the end of the hold). The figures are read from `REFILL_RULE` of the frame, never copied; the simulator alone judges (it alone gives the ground and the heading); an unknown heading never counts. The finding carries `from`, `to`, and with a departure `last` and `off`; `stands` replays on the reader's key with the honesty bound `[durationSec, durationSec + maxGapSec)` and `off - last <= maxGapSec`, the wait on the ground bounded to 24 h. Replayed, not proven. A sequence does not accept `refill` as a step. Details: AFFECTATION_MISSIONS.md § 11.12. N80, N81.
- **24 Nov 2026 — the mission of the started flight: first on the page, said on its sheet, its button leads to the flight** (SOG-0617 F13 and the ergonomist's addition; the user's P1 in flight: a mission in flight could be « prepared » again and the button led to a refusal). Missions now reads `pilot/<TRI>/current_flight.json` (an untrusted entry: the mission bounded, `started.at` a date) and follows it (`ctx.data.watch`). While the flight is started: one row of the list, pinned FIRST under « En vol » — « {id} · {titre} — en vol depuis {heure} » —; a tap opens its sheet, the page never opens it by itself; the sheet says « En vol depuis {heure} » in its category line (no element more on the first page, rule 13, N9) and « Voir le vol en cours » (`#fuel?focus=mission`: Fuel, the pane of the mission open) takes the place of « Préparer ce vol », in the sheet and in « Mes missions affectées ». It keeps `data-do="prepare"`: no handler listens to it (a link), and `reader_view.js` places « Lire la mission » beside it. `#missions?open=<id>` opens a sheet once the list is read (the note « Ouvrir » and the status line of the Company application, SOG-0617). Case N270, red before.
- **25 Nov 2026 — a failure of the module is an « err » note** (follow-up of SOG-0609, the relay, 24 Nov). Six notes of `module.js` (« Ajouter des missions » or the registry that could not be written: addFailed, regFailed) passed the kind `'error'`, which the frame does not know: they showed as a plain information and went in 6 s. They pass `'err'` (12 s, the style of a failure). Case N272 (static), red before; the frame's I58 covers frame/, Création's N258 the workshop and the drawers.
- **24 Nov 2026 — one sticky foot at a time on the sheet of my mission in flight** (SOG-0619, N267; the ergonomist: the foot of what the pilot does NOW). For my mission in flight (`s.inFlight`, the started flight that names it — the judge's rule): the block « Suite de la mission » comes first, right under the title; the row of actions (« Voir le vol en cours », « Lire la mission », « Affecter… », « Détail », « Retour ») goes back into the flow at the end of the sheet, not sticky; the sticky foot holds only the place of the block's gestures (`[data-actslot]`), sticky on a phone and absent while empty (on a wide screen the gestures stay in the block). Out of flight nothing changes. The second line of the row was cut at 390 by the block's own sticky foot laid over it at the same `bottom` (the capture of N267): two sticky feet, not the tab space. Case N267 (Création's, common).
- **24 Nov 2026 — the mission lives during the flight: the watcher** (SOG-0617 lot 1, the user's P1 in flight). `watch.js` (`meta.watch`): the frame starts it once per page, in every application, with a context that lives as long as the page. It follows `pilot/<TRI>/current_flight.json` (an untrusted entry); while a STARTED flight names a mission, it reads the mission (the registry, then its file, CORE schema, never with anchors) and hands it to the judge of the drawers (`drawers_run.js`, Création's: `follow` / `unfollow`) — the rules, tolerances and record are the sheet's, only the place where it runs moves. A drawer that opens while the block « Suite de la mission » is NOT on screen (`onArrive`): the note « Un message de la mission est arrivé. » with « Ouvrir », WITHOUT the title (an envelope: the ergonomist with the mock-up of SOG-0619), until touched; « Ouvrir » leads to the pane of the mission in Fuel (Pilot application, `#fuel?focus=mission`), else to its sheet (`#missions?open=<id>`). The status line « Mission {id} en cours › {title of the last drawer opened, or « Brief »} » is `cache/missions/status.json` with `flight: true` (the frame ranges it right after « Vol en cours › Carte »), written when it changes, emptied when the flight ends; a title is said only once its message is READ, its envelope opened (the judge's onState, SOG-0619). Case N271, red before.
- **25 Nov 2026 — the watcher costs nothing on a page without a mission in flight** (SOG-0630, L60: the frame imported every module.js of the other applications to read meta.watch — 2 to 4 MB too much on each page). The declaration is in the frame's APPS table (V3 Frame), so `meta.watch` leaves module.js; `watch.js` exports its own `meta` (reads `missions/`, `pilot/`, `cache/missions/`; writes `pilot/` as records and `cache/missions/` on the device), the frame no longer reading module.js outside the current application. `watch.js` has no static import: `frame/lib/mission.js` (the rule of the trigram, N253) once the device has a trigram, `drawers_run.js` only for a started flight that names a mission it reads — by the same import text as `drawers_view.js`, one judge per page. Case N280: the buffer of the resource timings widened to 5000 before any page and checked not full before saying that `drawers_run.js` is absent (an absence measured in a full buffer is a false green: L60's trap, the other way round); red before with the static import.
- **04 Dec 2026 — the skeleton of « Créer une mission »: the starting values are our choice** (SOG-0664, the ergonomist's answers of 04/12;
  the spec: [EDITOR.md](EDITOR.md) § 7 duosexagies). The durations of the V2 (40 min, 1 h 10, 2 h 15, 4 h, 6 h 30); the rendezvous at a
  quarter of the duration (± 5 min), the entry of the refuelling at 0.45 (± 5 min), the contact ten minutes after it (± 2 min), rounded to
  five minutes — starting values, every one changed afterwards in the workshop. No « Arrivée prévue » (Q1 (b)), teams « Équipe A »… (Q2 (a)),
  no memory of the session (Q3 (b)). « Poser » writes no file.
- **05 Dec 2026 — the bound of `timing.estimated_flight_min`** (SOG-0664; the relay's decision under the rule of the files of data/: no
  review by the security session). An integer of minutes from 1 to 1440 (`DURATION_MIN`, editor.js), at the reading as at the writing;
  anything else (0, 1441, the text « 45 », 45.5, a huge number) is not read, and the key leaves at the next writing of the Cadre, even
  unchanged. No text, no path. `frame/lib/mission.js` already read it through `num()`. Case N305.
- **05 Dec 2026 — two extractions from `editor_view.js`** (SOG-0664; case I65, the ceiling of 5 673 lines, which never goes up): the
  skeleton's group and note go to `editor_skel_view.js` (the workshop's gestures given as `h`, like `editor_flow_view.js`), and the
  drawing of the sketch of the preview to `editor_thumb.js` (`thumbSvg`, a pure function of the placed points; `thumbHtml` keeps the
  reading of the places and of the aerodromes). Both in `meta.files` (I26). Nothing changes on screen: N305, N226 and the cases of
  the preview replayed.
- **10 Dec 2026 — the mission editor of the V2 is kept as it is** (Q-0360; the user: « l'éditeur existe déjà, il reste en l'état pour
  le moment (il sert aux missions solo) »). `apps/cpco/mission_editor.html` is not taken into the beta 1; it stays reachable and
  working as it is — « Anciennes pages (V2) » › Missions › « Éditeur de missions » (`frame/legacy.js`), a new tab — neither removed,
  nor hidden, nor broken by a lot next to it. Case N306 opens that door: the Centre locked in the browser, the page says so with its way
  in, « Activer le Centre… »; the Centre activated (`cpcoAccess:v1`, as in the user's browser), the editor is drawn and not covered,
  without a JavaScript error. It is red when the line leaves the screen, when a script of the page throws and when the Centre no longer
  opens. Coverage of block 4: « non repris, gardé en l'état (missions solo) ».
  - **Corrected on 11 Dec 2026** (Q-0371): the user's sentence above spoke of **the mission workshop of the V3** (Compagnie › Missions:
    « Créer une mission », « Atelier », « Dupliquer »; SOG-0287), not of this V2 page. Asked « which one », they answered « L'atelier
    de missions de la V3 » (10 Dec, 17:44 Z). So: the V3 workshop is the one kept as it is for now (it serves the solo missions); the V2
    editor of the Centre is not taken into the beta 1 by Q-0360 (« Aucun des deux ») and stays as it is, nothing removed. Case N306
    is kept: it protects the door of the V2 page as long as the page exists. Coverage of block 4: `blocs.sia.atelier_v3` « gardé en
    l'état pour le moment (il sert aux missions solo) », `blocs.sia.editeur_v2` « non repris pour la beta 1 ».
- **11 Dec 2026 — « Volée le » is the date of my last report of the mission** (SOG-0897, first step; the ergonomist's go of 11 Dec,
  before the screen of the follow-up). `flownOf` kept the date of the FIRST report file of the list that named the mission: a
  mission flown twice could say its first flight. It now keeps, per mission, the latest `metadata.date` of my reports (or reports
  without author); an empty date never replaces a known one; another pilot's report still never counts. The list, the sheet and
  « Tirer au sort » read the same map. Case N307: two missions whose newer report sorts last for one and first for the other, plus a
  newer report by another pilot; red before on both widths (the first file read was shown), green after.
  - **Same day, the mission of a REAL report**: `flownOf` compared `metadata.missionId` with the mission's id, but modules/report
    writes there the REPORT's number (« CRX-003B-1 », `crId`), the mission being `metadata.missionNumber`: no real report ever
    marked a mission flown; the bench of N2, N3 and N307 used a shape no report has. `crMission` reads the mission part of the
    report's number (`parseCrId`), else `missionNumber`, else an old record carrying the mission itself. The bench takes the
    real shape (`cr/reports/<year>/<number>.json`); N2 and N307 red before, green after.
- **11 Dec 2026 — the follow-up of a mission in V3** (SOG-0897; maquette `maquette/suivi.md`, direction « bonne » for the ergonomist,
  validated by the user: « oui pour le suivi de mission », with the trigram of who flew). Not copied from the V2: « Volée le » is
  deduced from the reports; what stays to enter is mine — notes and a drop — in my personal space (Q1: the follow-up is the pilot's).
  The V2's follow-up is read once as a starting point, never rewritten (Q2). A dropped mission leaves the draw, said with « Les voir »
  (Q3). Every pilot's report is listed with its trigram; only mine make « Volée le » (the ergonomist's answer to the contradiction of
  « par ABC » on the Registry: the Registry and the draw are MY flights). The lines are plain text: a link to a report waits for its
  address in modules/report (SOG-0921). Debt (SOG-0920): the help of the follow-up in en, de, es (`help/*.md`, « changé »).
  Cases N308-N311, red before (the screen absent), green after.
  - **Same day, the ergonomist's two conditions** for the midday train: « Abandonnée le … Reprendre » heads the Suivi, in place of
    « Pas encore volée. » (the validated maquette; a flown mission is never dropped, so it never follows a « Volée le »). And the
    truth of the notes: `pilot/<TRI>/suivi/` is sent to the shared data repository (DATA_MAP: `pilot/<TRI>/`, policy
    `record`, not `cache`), so « Une note pour vous » became « Une note sur cette mission », with « rangée dans votre dossier
    du dépôt : lisible par qui a accès au dépôt » under the field. N309 and N310 red before, green after.
  - **Same day, for the 17 h train**: the ergonomist — « Voir » (« Les voir » was wrong in the singular), and a grey line under the
    buttons of the drawn card instead of a note at each « Tirer encore » (noise). Sécurisation — (a) a report without a valid
    trigram (none, or an object) counted as MINE for every pilot: it now counts for nobody (its line stays in the Suivi; this
    replaces « or without author » of SPEC 3, which predates the shared follow-up); (b) a number in « notes » was written
    « Infinity »: notes are text only; (c) « 2026-13-45 » passed the pattern: a date is a day of the calendar. N308 and N310 red
    before, green after.
  - **Same day, SOG-0921**: opening one report was already possible — « Ouvrir le CR » of Mes vols writes `pilot/handoff.json`
    `{ to: 'report', from: 'flightlog', open: <path> }` and Compte rendu reopens it (`takeHandoff`). The lines of the Suivi use the
    same hand-over, `from: 'missions'` (the ergonomist's yes); an address `#report?…` of one report stays a follow-up. Only a path
    of `cr/reports/` (no « .. ») becomes a link (`crPath`). N312 clicks the OLDER line and reads that report; red before.
- **11 Dec 2026 — « Théâtre », the map of the mission in the Brief** (SOG-0457; mock-up `maquette/brief_carte_tirage_*.png`, seen
  by the ergonomist): 300 px on a phone (at 200 px the route of a long mission is a stroke); « Recentrer » leaves the row for a
  round button on the map, bottom left, both widths (the row « Fond · Rapide · Relief · Espaces » holds alone); on a phone the
  risks come BEFORE the map (else a declared risk falls under 300 px of map); at 1280 the Detail stays under the map, no
  « Détail ». The sheet carries two hidden slots (`[data-theatre=phone|wide]`); `brief_map.js pose()` picks the one of the width
  of the moment after each drawing (the grid of the 850 px container query, the module's one rule) and moves the same map when
  the width changes. The opened drawers are read as drawers_run's `known` (mine, the letters read). `flownOf` moved to
  follow.js to keep module.js under 3000 lines (I65). N313 red before, green after at 390 and 1280.
  - **Rule 13 (N9)**: on a phone « Théâtre » made eight elements on the first page; the zones line (« 2 zones : … ») goes under
    the map, inside « Théâtre », when the map is shown — seven again. N9 names « theatre » in its order; N10 reads « suivi », the
    last section of the Detail since SOG-0897 (red on v3 before this lot). To be seen by the ergonomist (not in the mock-up).
  - **The pinned row of the actions stays on top**: the round button and ⓘ drew over « Retour » when the map slid under the row;
    the frame of the block isolates its stacking (`isolation: isolate`). N313 checks it at 390, red before.
- **12 Dec 2026 — the position of an aerodrome is ONE function** (SOG-0927, n° 2 of the duplicates, chosen by the ergonomist):
  `editor_map.js adPosition(ctx, icao, cache, onDone)` asks the base once per code and keeps the position of the first PUBLISHABLE
  aerodrome (`publishable`, SOG-0506). The workshop (`editor_view.js adPosOf`) and the read-only block (`mission_map.js adPos`:
  « Théâtre », the Detail) read it; each keeps only what it does at the answer (the workshop recodes and refreshes, the block
  redraws its map). The copy of `mission_map.js` took the first answer of the base without the guard: an aerodrome marked
  local was placed on the map of « Théâtre » (N314 red before: labels XLOC and XTST; green after: XTST only). The block's test
  of a code becomes the suite's (`ED.isCode`, the same four signs).
- **13 Dec 2026 — the list does not move under the finger** (N315; the relay, from the cause of N292, red under load in the train of
  midnight). The mount drew the rows, then the flight read redrew the WHOLE list with « En vol » above them, and « Mes missions
  affectées » filled in above them after every report of `cr/reports/` was read: the row of a mission slid twice (390: 499, 602, then
  747 px; 1280: 392, 480, 578), and a reload that gave a sheet back by its address drew the list first, then the sheet over it.
  - **Read before the first drawing of the rows**: the flight (`flightRead(s, false)`, which reads only) and the assignments with
    their marks (`assignedRead`), in parallel with the registry. Chosen over a place reserved for « En vol »: its height is not known
    before the read, and « Mes missions affectées » pushed the rows the same way.
  - **Afterwards**: a flight that starts or ends changes the block « En vol » alone (`inFlightPaint`), never the rows; every drawing
    of the list paints « Mes missions affectées » (`draw` left it empty and hidden, and nothing painted it again).
  - **A sheet given back by the address** (`reopenId`, `?open=`): `draw` holds the list (`s.holdList`) until the opening ends;
    an id unknown to the rows gives the list, as before.
  - Not changed, said: the rows that the reports and my notes change (`results`, « volée le … ») are still redrawn in their box
    after the first drawing, and the missions out of the registry (`unlisted`, normally none) still come after it.
  - **« Mes missions affectées » out of `module.js`**: with these changes the file went over 3 000 lines (3 019, I65); the group,
    its read, its reading marks, its drawing and its sixteen texts, moved as they are into `assigned_view.js` (`read(s, live)`,
    `paint(s, prepare)`; `module.js` keeps `prepareHtml`, which the sheet draws too, and hands it over). `module.js`: 2 923 lines.
  - N315 red before (the row's first drawing without « En vol » nor the group; three places; the list drawn under the sheet), green
    after; the loaded list captured before and after, identical to the pixel at 390 and 1280.
- **23 Dec 2026 — Exporter: a file read back gives the FILE, a file nobody reads back gives the VIEW; a closed list guards what is discovered
  in flight** (the ergonomist's rulings of 23/12, lane C then the lift of the PDF refusal).
  - « Exporter le fichier de mission (YAML) » and « (Markdown) », level 3: the workshop reads both back (the Markdown carries the YAML in a
    fenced block, N349), so both give the complete file — a cut-down file that looks like a mission is a trap at re-import.
  - « Télécharger la fiche » (PDF), Current level: built from the view of the sheet (`drawers_run.js` `sees`, pilotView), never from the
    file (N383: witness words in fields the sheet does not show; N386: words of a closed drawer and of places only a drawer shows).
  - `export.js` `IN_FLIGHT` (today `['phases']`): a mission carrying one of these fields offers no mission file; at level 3 the refusal is
    said, at the Current level nothing is said (the sentence would name the drawers, SOG-0440). N384 holds the list against one witness
    case per field (N385 for `phases`).
  - The PDF of a mission with drawers was refused first (4d21264b66) until the PDF went through the view; that refusal is lifted.
    The PDF shows what the sheet shows, read again at the click: an OPEN drawer of my mission (its title, message, briefing, and the
    point and rendezvous it reveals) is in it, a closed one nowhere — a word is in the PDF if and only if the sheet shows it (N387);
    nor in the file name, nor in the title and subject of the document's properties (N386).
- **29 Dec 2026 — « Demander des missions à un assistant », and the mark « À vérifier par l'auteur »** (the ergonomist, on a mock-up of the
  real screen). English is the translation asked for by default, as in V2: nothing V2 did is taken away. One operation by default: shorter
  to read again.
  - The text of the request is the one of the document, unchanged: it is the user's. Turning its examples into rules is a lot of its own,
    read before and after by the ergonomist.
  - The mark is a key of the file, not a state of the device: it follows the mission to another device. It is on EVERY mission added, a
    file written by another author included. The gesture is not offered on a veiled mission: one does not confirm what one does not see. It refuses no other gesture, and the registry says it on
    the line, or the author of ten missions could not tell which ones remain.
  - The series asked for is read in the facts of the registry (`regfilters.js` `factsOf`): the rows of the list do not carry it, and the
    request said « série 1 » for a family already at its second (N398 caught it).
- **30 Dec 2026 — the sheet in the language of the screen; a late translation is never shown in silence** (the ergonomist, on a mock-up of
  the real screen). French first when it is newer: it is the right text; the translation is one touch away.
  - The fingerprint is taken when the mission is READ, not at « Tout est vérifié »: the French may be retouched in the workshop between the
    two, and a fingerprint taken then would have declared an old translation up to date. It counts only once the author has checked.
  - The translation has its fingerprint too: a file exported, translated again and added again is up to date once checked, and the same file
    added again without a new translation stays late.
  - Wherever a translation is shown, the link « Voir le texte français » is there, without a sentence when everything is checked (the ergonomist,
    same day): a pilot can always read the original.
  - A list with a line more or less than its translation is late even without a fingerprint: line by line, a hazard would be shown with the
    mitigation of another. The translation of such a list is shown alone, never mixed with French lines.
  - Known: a risk removed in the workshop leaves its translations too, and yet the risks are said late (the French did change).
- **30 Dec 2026 — the workshop holds its mission open, as the report does** (the ergonomist: one rule for every form that stays open, no fix of one module).
  - The version compared is the version shown: the document of the workshop comes from the held version, not from an earlier read of the file.
  - A mission deleted elsewhere with nothing typed closes the workshop: there is nothing of the author's to keep. With typing in progress it stays, and the
    question of the tool says that saving creates it again.
  - The line of the registry is written after the mission only: a refused replacement leaves both files as they are.
  - The registry itself is not held: its lines are changed one by one on the version read just before the write.
- **30 Dec 2026 — « Débriefing du vol » in the follow-up of a mission** (SOG-0921, the ergonomist's choice of 29 Dec; case N406).
  - The key, the rule of authorship and the words come from Mes vols (`fromReport`, `keyOf`, `byMe`, `DX.entry`): nothing is copied, so a link never names a flight
    in a way Mes vols does not.
  - Another pilot's line has no such link: Mes vols does not show that flight, and the link would open an empty list.
  - « Volée le » and this link differ for a report without author: it counts for nobody in the follow-up, and Mes vols shows it.
  - The link is made ready when the reports are read, not while the sheet is drawn: a malformed report loses its link, never the sheet.
- **30 Dec 2026 — an assignments file nobody can read is never replaced** (found by Coordination, first in line for the ergonomist; case N407).
  - The frame gives null for a broken JSON as for a missing file. « Affecter » took the first for the second: it said « ABC est affecté » and kept that line only.
    The three writes (« Affecter », « Retirer », « Annuler ») now read the text too: a text without a value is refused, said, and left as it is.
  - A file this device does not hold and that does not come in a moment (offline, a limit of the repository) is still written: the merge by line of the frame
    (`keyed`) puts the two files together, and a broken remote copy goes to the conflicts.
- **30 Dec 2026 — « could not be read » is not « missing », and a file nobody could read is never written again** (rule of the ergonomist, after N407; cases N408 to N413).
  - One reader for every write that starts from a file: `sure_read.js`. Missing only when the read answered that the repository does not have it; the reasons are said
    with the sentences already on screen (« Registre non écrit : … », « Suivi non enregistré : … », « La demande n'a pas pu être enregistrée : … »).
  - The registry: a read that fails no longer counts as « no registry » (it was created again with the added mission alone); a text without its list of missions neither.
    Limit: a registry cut in the middle of its list and still valid YAML cannot be told from a shorter one.
  - My follow-up (`saveMine`) and my record of a mission (`reread`, `put` of drawers_run.js) are read again before each write. A finding written without a gesture says
    the refusal once. Notes the screen had not read are kept before the typed ones, and shown.
  - In flight, a finding (a zone crossed, a landing) refused because the record could not be read is kept in memory and tried again every ten seconds, with its own
    time (`owed`, case N413): the refusal must not lose a fact of the flight. Lost if the page closes first, unless the kept trail gives it back.
  - « Affecter »: offline, a limit and the queue still write (merge by line); a file too big or a failed read refuse (Sécurisation).
  - A new mission whose place is taken meanwhile: « existe déjà : remplacer ? », never a silent write. The question names the mission that would be lost, its button says
    « Remplacer » and it starts on « Annuler » (`danger` of the frame's question; the ergonomist, 30 Dec 2026, N412); the same for « Remplacer le modèle » (N142).
- **2 Jan 2027 — « Affecter »: a type is compared through the catalogue** (SOG-1046, the ergonomist; case N468; `assign_fleet.js` `sameTypeBy`). A mission H225M offers the EC25
  of the fleet, A400M the A400: one comparison, `aerodb.aircraft().codeOf` (names of use, aliases followed to the end), never a list written here. A code it does not know is compared
  as it stands. The line keeps the name the mission gives; the touched aircraft chooses that name in the field. `listOf` keeps its signature (Coordination calls it).
- **30 Dec 2026 — the fleet in « Affecter cette mission »** (the ergonomist; mock-up accepted by the user the same day; cases N414, N415; `assign_fleet.js`).
  - The aircraft of the fleet of the mission's type, those at the departure first, each with the line of state of « État des aéronefs »: read there, never computed here.
  - All or nothing, the rule of Fuel (`heldCtx`): when the device does not hold every report, or when one cannot be read and names no aircraft, the registrations alone.
  - The unknown is said, never a mute loss: one line above the bare registrations says why no place is shown; an aircraft whose place is unknown says it.
  - « Elsewhere » is a closed fold that says its count, open only when the chosen aircraft is in it: a large fleet does not lengthen the form.
  - Nothing is required and nothing blocks: no aircraft, one typed by hand, one elsewhere or with an overdue check can be assigned.
  - The ferry flight ticked leaves from where the chosen aircraft is, when that is not the departure; a departure typed by hand is never replaced.
- **1 Jan 2027 — a ferry flight without a ferry pilot** (SOG-1020, the ergonomist; case N417, bench `test/assign.html`).
  - « Retirer » the ferry pilot empties `ferry.pilot` on every line of the mission that names him; the route and the time stay. He was counted as taken for a flight he no longer had.
  - The form is the one the V2 writes for a ferry flight still to be given (`pilot: ''`, `open: true`): no new field, and one reading (`ferryOpenIn`) for both.
  - The ferry flight a pilot makes before his OWN mission stays his when he is withdrawn from another pilot's.
  - The line of the mission gets a new `updated_at`: without it, the merge of another device would bring the old line back. Who assigned the pilot (`by`) stays, and when is
    kept in `assigned_at`: the Journal of Coordination would otherwise say that the one who withdrew the ferry pilot had assigned the pilot of the mission. « Undo » keeps it too.
    Assigning again writes a new line, without `assigned_at`.
  - Not repaired: a ferry pilot withdrawn before this fix is still named on the line of the mission until that pilot is assigned again.
- **1 Jan 2027 — the free pilots name those whose file cannot be read** (SOG-1022, the ergonomist, N429): `readDocs` of Coordination replaces the reading of the sheet, and its `unreadHtml`
  says it, once, under the list, with the bar of a state. Only for the week of the take-off: the week before gives the hour a slot of Sunday night began, never who is free on Monday (the file of Monday says it).
- **1 Jan 2027 — assignments kept as drafts** (SOG-1016, the ergonomist, mock-up accepted; `assign_drafts.js`, case N425, bench `test/assign_drafts.html`).
  - A draft keeps the ENTRY, not a finished line: who assigns and when are read on saving, and the entry goes through `check` again with the mission as it is that day.
  - A type, a team or a departure the mission no longer has keeps its draft, with the reason. Without an answer of the repository, what the draft kept of the mission serves.
  - One read and one write for the lot: line by line would ask for as many synchronisations. « Annuler » takes back all of it or nothing (`restoredAll`, one pass, a line
    written twice by the same gesture included: two pilots who share their ferry pilot).
  - One draft per pilot and mission, the last one; a draft opened again is replaced even when its pilot changed.
  - On the device only: it carries trigrams and is nobody else's business until saved. A hundred at most; beyond, refused and said — never one thrown out, they are entries.
  - Two tabs: each write of the drafts is conditional on the text read, and starts again when it changed.
  - Saved but not removed from the drafts (the device's storage refuses): said; saving them again changes nothing, the key of the line is the same.
  - What another draft takes is said by Coordination's `judgeOf`, never by a second rule here: the entry is judged even when it is incomplete, a field that is empty or refused being set
    aside. The sheet keeps three kinds (`pilot`, `aircraft`, and the ferry pilot under his own field); the others are said already, by the free pilots or by the sheet itself.
  - Only the ferry pilot changed, and a ferry line says so (written, withdrawn, or both): the line of the mission is written without a new `changed_by`, or the Journal would say one gesture
    twice (Coordination, the ergonomist). Anything else changed with it, or no ferry line to say it (the pilot ferries himself, or stops): `changed_by` is written.
  - « Annuler » gives the drafts back FIRST, then writes the index (`undoWith`): with a hundred drafts kept meanwhile nothing is undone, and nothing typed is lost (Sécurisation).
  - Opened again from its line, a saved assignment is replaced by the write that existed already. Its pilot is not a field: changing the pilot is removing one and assigning another. Changed
    or removed elsewhere meanwhile: nothing is written, and it is said. « Garder en brouillon » is not there: the assignment would stay next to its draft.
  - What the sheet does not hold stays on the line when it is replaced (the crew's rendezvous, `rendezvous_at`, `meet`): it used to be lost without a word. A rendezvous written as a
    clock time goes when the take-off moves; one relative to the take-off (`H-30`) stays.
  - A button touched right after typing: what the field's exit draws waits for the end of the touch, or the button would move away from under the finger (`onPress`, N426).
  - A ferry flight can be left without a ferry pilot (the refusal of 23 Dec is lifted): written as `pilot: ''`, `open: true`, the form SOG-1020 reads.
  - An assignment changed keeps who made it and when (`by`, `assigned_at`) and gains `changed_by`, `changed_at`: the Journal says both. A line that nothing changes is left alone, saved again or not.
  - An aircraft already planned (`aircraftTakenOn`) now counts the same mission, whatever the hour, and the ferry flight on both sides; said, never blocked (the ergonomist).
- **1 Jan 2027 — an empty list and an empty registry say the gesture, not the file** (SOG-1013, the words of the ergonomist, N430): « missions/mission_registry.yaml » told a pilot
  nothing. Checked before writing « pour y reprendre celles qui existent déjà »: with no registry and a mission file present, « Mettre à jour le registre » lists it, then writes it.
- **1 Jan 2027 — the altitude profile of the workshop follows the design and the tone** (SOG-1021, seen by the ergonomist, N431): the shared profile drew on the raw canvas, where the
  Carte goes through `MapsRender.themed`. Corrected once, in `modules/maps/lib/profile_embed.js` (`profilePen`, `followTheme`), with the agreement of Features, for the workshop, Mes vols and
  Flotte alike (K3529). Its frame used `--sog-line`, a token no design defines: it is `--sog-border`.
- **1 Jan 2027 — one broken line of the assignments hides no other** (the relay and Sécurisation, N441): any pilot writes `missions/affectations.json`, and a field that is an
  object no text can be made of (`{"toString": 1}`) made `String()` throw in the middle of a loop: no « déjà prévu » for anyone, nobody occupied, « Mes missions affectées » in
  error, and « Affecter » refused (« illisible »). A field is now read by `word` (`assigned.js`: a text, a number, or nothing), and `assign.js` reads each line apart (`eachLine`).
  The broken line is skipped, and written back as it is: nobody's line is repaired or removed.
- **1 Jan 2027 — saved assignments moved together** (asked by Coordination for « déplacer un vol », N425): `saveMoves` in `assign_drafts.js`, the writing of « Affecter » and not a
  second one. All or none: one refused and nothing is written. Only the hours come from the caller; the rest is read again from the line, and what the sheet does not know of its
  standby, ferry flight and aircraft is kept. A type or a team the mission no longer has refuses the move (Coordination).
- **1 Jan 2027 — an assignment opened again is not built again** (SOG-1038, the ergonomist; the losses proven by Coordination; N452 to N455, and the bench of N425). The sheet
  rebuilt the whole line from its fields, and a field holds less than the file: an hour without its day, one hour for « ready » and take-off, nothing of what it does not know.
  - `edited` (`assign.js`) starts from the line itself and sets only the fields that are no longer those of `editOf`. Only these are judged: a type the mission no longer has stays
    as long as nobody chooses another one, and is listed.
  - The day of an hour is that of the file when the hour alone would say another (`hourOf`); the sheet writes it next to the hour (« mar. 22 »). The take-off moved, « ready », the end
    and the ferry flight follow, each at its own distance in days.
  - Ready before the take-off: the field is labelled « Décollage », since that is the hour it holds.
  - Nothing changed: nothing is written, and it is said (« rien n'a changé », the words of Données).
  - The line of the ferry pilot changes only in what changed; it is made or withdrawn only when the ferry pilot changes, or the box. One that names another pilot is left to that pilot.
  - A ferry flight that brings several pilots of the mission (same ferry pilot, same hour) is ONE flight (N459; the ergonomist, 1 Jan 2027: « Jamais une ligne commune qui change d'heure sans
    que l'affectation de l'autre le sache »). The take-off of one of them changed, it stays at its hour and the sheet says « Convoyage commun : il reste à {t} pour {p} et {q} ;
    seul le décollage de {w} change. » (`ferryShared`; « déplacer un vol » has its sister, `common`); that prevents nothing. Its own hour or departure changed, the assignments of the others and the line of the ferry
    pilot change with it, and the sheet says to whom « ordre modifié » will be shown. « Déplacer un vol » gives all the assignments itself (`alone`).
    Only a line that counts is taken for another pilot (`eachFlown`: the first of its key, no role or « mission »): a duplicate would be written in its place (Sécurisation, N462).
    The pilot whom its line names gone (« Retirer », another ferry pilot, none), the line goes to another one it still brings (`leftBy`, N460).
  - Any pilot writes the file: an hour is read by `msOf`, never by `Date.parse` on a raw field, which throws on an object; a date moved past what a date can hold takes the hour of
    the sheet (Sécurisation; N457, N458).
  - A rendezvous at a fixed hour still goes with the take-off it was made for (SOG-1016); « H-30 » stays. The sheet says it before saving, in the words of « déplacer
    un vol » (N456). One rule, `fixedMeet`, for the rendezvous the sheet announces and the one that is taken out: `Date.parse` threw on an object and read « H-5 » as a date. One that
    cannot be read stays in the file. In German it is « Treffen {t} », an hour; « Treffpunkt » stays the word of a place (the ergonomist, 1 Jan 2027).
