# Notes de version — X-Plane Web Suite (SOG Virtual)

Une section par version publiée, la plus récente en tête, écrite à chaque release (avec la section du
[CHANGELOG](CHANGELOG.md), qui détaille tout) : **synthèse** (ce qui change pour l'utilisateur), **actions à
effectuer** (ce que chacun doit faire après la mise à jour), **notes** (limites connues, points d'attention, à venir).
Entre deux versions, le pied de page affiche le commit en cours (`v4.6.0+abc1234`).

## 6.0.0-beta.1 — 1 January 2027

First beta of the **Pilot** and **Company** applications (V3), after the alpha.8 of 25 December. The suite now also
comes as installers for Windows and Linux, with the fast route engine inside. The route field of Fuel helps while you
write, a flight has its brief, and the company follows its aircraft and its costs. Some gaps are known (see Notes ›
Known gaps).

### Summary

- **Installers**: a `.msi` for Windows, a `.deb` and an `.rpm` for Linux, next to the archive. They are not signed.
  On a Mac, take the archive (`.zip`).
- **Fast route engine**: a compiled module does the heavy part of the route computation; without it the same
  computation runs in Python.
- **Fuel, the route field**: a list helps from the first letter, and on an empty word: SID and STAR, airways, the nearest
  places first, speed and level, bearing and distance from a beacon, a name between quotes. « Vol Y » and « Vol Z » lay a
  skeleton to fill, and a small map draws the route as you write it. The flight rules (I, V, Y, Z) are written in the
  three outputs of the flight plan, for Eurocontrol, IVAO and VATSIM.
- **Fuel, the flight brief**: one page to read before leaving, printable or copied as text: weather, sun, endurance,
  minimum altitudes, SIGMET of the flight, points of attention.
- **Fuel, SIGMET**: they are read by themselves once the flight has a route, at most every 30 minutes, never while you are
  writing in a field.
- **Fuel, load**: passengers and fuel are set on the first screen.
- **Map**: the traffic circuits are one block, one line per runway; the direction arrows printed on the VAC are drawn;
  the aerodromes you touch stay drawn; the SIGMET of the flight are on the plan and in the vertical profile.
- **Aeronautical data**: opening the sheet of an aerodrome reads its VAC and its
  procedures; data of a past cycle stay usable, and the screen says their cycle; the airways and points out of date are
  read again by themselves, unless you untick « Keep my base up to date automatically ».
- **Aircraft**: a French registration is looked up in the French register while you type; each aircraft shows where it
  is, its fuel on board, its hours and its next check; its history and its costs are kept.
- **Company**: Coordination (availabilities, assignments) is in the navigation; missions without a pilot come first;
  « Tirer au sort » prefers the missions never flown.
- **My flights**: a measured flight has its debriefing (phases, fuel, altitude) and a 3D view, and a company
  flight its cost.
- **Safety of your data**: a file that cannot be read is said unreadable, and never written over. A base built with sources
  reserved for personal use is no longer sent by the synchronisation (a known gap of the alpha.8).
- **Free route points (FRA)**: read from EUROCONTROL by the launcher when an instrument flight needs them, at
  most once per cycle.

### Actions to take

1. **A workstation on an alpha, from the archive or git**: take the new archive (or pull `v3`) and restart the launcher.
2. **A new workstation**: take the installer of your system, or the archive, and follow its tutorial.

### Notes

- **Known gaps**:
  - The installers are not signed: Windows warns that the publisher is not verified. Open the file only if it comes from
    the version page.
  - No installer for Mac yet; the archive works.
  - RAD: the file is still imported by hand, in Data.
  - FRA: this reading was tried on an invented server only, never on the real site. If it fails, the launcher does not try
    again by itself before the next cycle, and the file can still be deposited by hand.
  - A departure or arrival chart without a graduated frame is calibrated by hand.
  - All the traffic circuits of an aerodrome are drawn together, for every aircraft type (told apart by ink and sign);
    the Map greys those of another runway than the flight's, but does not yet keep only the one that fits the aircraft.
  - SIGMET: the reading by itself was tried on invented answers only, never on the real site. If it fails, “Read the
    aerodromes’ weather” still reads them. A SIGMET off your route is counted, not listed.
    Found after the release (1 January 2027): on a flight with no date and no quote yet, the SIGMET may not be read, by
    themselves or with “Read the aerodromes’ weather”, and the card can say that the hour of the flight has passed. With a
    date or a quote they are read. Fixed after this version.
  - Fast route engine: building the module on a developer’s own computer was not replayed on this version; the module
    shipped with it is built, and loaded in Python, on the build machines.
    After the release (1 January 2027): building the module with the developers’ script was replayed on this version’s
    files on one Windows build machine, where both cases that prove it (K2653, K2654) pass whole. It was not replayed on a
    developer’s own computer, nor on Linux or macOS.
  - Found after the release (1 January 2027): on the workstation that keeps the problem reports, the launcher refuses a
    report written with the “Flight log” design. The reports the pilots send from their own device are not refused. Fixed
    after this version.
  - A departure from a place without a code is not handled yet.
  - The places the route editor proposes are on its small map, not yet on the Map.
  - A route written without “VFR” or “IFR” is drawn in grey on the small map and no flight-rules line is shown; the
    flight plan says I.

## 6.0.0-alpha.8 — 25 December 2026

Corrective alpha, the day after the alpha.7. It holds what the alpha.7 left out: the presentation site, three
security fixes, the OpenStreetMap credit, the « Données hors ligne » card at every level, the version shown by the
published app, the nature of the openAIP aerodromes, and a release page built by a workflow. Nothing else changes.
The known gaps of the alpha.7 about its use still hold (see Notes › Known gaps).

### Summary

- **Presentation site**: published under `/site/`. The root of the site now opens the presentation on a first
  visit, and the app once it is set up.
- **Security**: three fixes for the IVAO sign-in and the mission report (see the alpha.7 › Known gaps).
- **Map**: the © OpenStreetMap credit of the ground layer is entirely readable.
- **Settings**: « Données hors ligne » is shown at every level.
- **Version**: the published app shows its version, no longer the name of a tag.
- **Aeronautical data**: the aerodromes read from openAIP now carry their nature (closed, glider, ultralight,
  seaplane, strip, altiport) in newly built bases; no screen shows it yet.
- **Release page**: built on GitHub by a workflow when the tag is pushed, with the suite archive, the module
  package, their checksums, and the list of every entry with its checksum.

### Actions to take

1. **A workstation on the alpha.7**: take the new archive (or pull `v3`) and restart the launcher.
2. **A new workstation**: nothing; follow the installation tutorial.

### Notes

- **Known gaps**:
  - The procedures of an aerodrome are read on a gesture, not yet when its sheet opens.
  - The approach named in a flight plan is drawn only once the procedures have been read.
  - All the traffic circuits of an aerodrome are drawn together, for every aircraft type (told apart by ink and sign);
    the Map greys those of another runway than the flight's, but does not yet keep only the one that fits the aircraft.
  - A departure or arrival chart without a graduated frame is calibrated by hand.
  - Synchronisation (« Tout envoyer », or a touch on the « Données » pill) does not yet hold back a base built with
    sources reserved for personal use: synchronise only to a repository that is your own. Fixed in the next version.
  - On the Map, a note can still say that the aeronautical base is not built while it is being built: the block of the
    Map tells the true state. Fixed in the next version.

## 6.0.0-alpha.7 — 24 December 2026

Seventh alpha of the **Pilot** and **Company** applications (V3), after the alpha.6 of 15 December. The first start is
guided: three cards, the usual aerodrome, and the aeronautical data of its country prepared in the background; a demonstration runs
without an account. The Map draws the procedures and the traffic circuit with its hands, and charts with a graduated
frame are calibrated automatically. This is still an alpha: some gaps are known (see Notes › Known gaps).

### Summary

- **First start**: three cards, the usual aerodrome, and the preparation of the data that starts at « Préparer un
  vol »; a step-by-step installation tutorial.
- **Demonstration**: the suite can be tried without any account.
- **Map**: the tracks of the procedures are drawn, and the traffic circuit with its hands.
- **Charts**: the charts of an aerodrome with a graduated frame are calibrated automatically.
- **World weather**: taken only on demand (when the Weather screen opens), at most once per 6 hours.
- **Fuel consumption recorder** for X-Plane (Fuel Phase Monitor), installed from Data.
- **Presentation site** of the suite.

### Actions to take

1. **A new workstation**: nothing; follow the installation tutorial.
2. **A workstation already on the alpha.6**: take the new archive (or pull `v3`), restart the launcher, then rebuild
   the aeronautical base (an alpha keeps no backward compatibility).

### Notes

- **Known gaps**:
  - The procedures of an aerodrome are read on a gesture, not yet when its sheet opens.
  - The approach named in a flight plan is drawn only once the procedures have been read.
  - All the traffic circuits of an aerodrome are drawn together, for every aircraft type (told apart by ink and sign);
    the Map greys those of another runway than the flight's, but does not yet keep only the one that fits the aircraft.
  - A departure or arrival chart without a graduated frame is calibrated by hand.
  - Synchronisation (« Tout envoyer », or a touch on the « Données » pill) does not yet hold back a base built with
    sources reserved for personal use: synchronise only to a repository that is your own. Fixed in a later version.
  - On the Map, a note can still say that the aeronautical base is not built while it is being built: the block of the
    Map tells the true state. Fixed in a later version.
  - IVAO sign-in: the check that every sign-in address belongs to IVAO is not done yet; fixed in the next version.
  - Mission report: sending to a web service you set still accepts that service redirecting you to another address;
    fixed in the next version.
  - IVAO sign-in in strict private browsing: the return can fail and leave a temporary token in the address bar; fixed
    in the next version.
  - The presentation site was not published with this tag; it is published with the alpha.8.

## 6.0.0-alpha.6 — 15 December 2026

Sixth alpha of the **Pilot** and **Company** applications (V3), after the alpha.5 of 27 November, and the first one handed
to beta testers: an archive to unzip on a computer, with its installation notice in French and English. The Map lays
the charts of an aerodrome and reads its traffic circuit on the VAC; Fuel writes the navigation plan and says when no
aeronautical base exists; the aeronautical data gain readers and say which one built each file; the launcher lists its
jobs and lets you cut them. This is still an alpha: the screen texts are written in French only, and some gaps are
known (see Notes › Known gaps).

### Summary

- **First steps**: on a computer with no aeronautical base, Fuel, Data and Settings say it in one sentence with one
  gesture (« Construire une base »); a device never set up shows no error; the installation notice names Linux as it
  names the Mac (`lancer.sh`, Python 3.11 to 3.14, Chrome, Chromium or Edge).
- **Map, charts**: the charts of an aerodrome (VAC, approach charts, heliport charts) open through the launcher, are
  kept on the workstation, calibrated and laid on the map, with the aerodrome plan under the chart; « Cartes du vol »
  says per aerodrome what is missing; the traffic circuit is read on the VAC, its hand arrows always point towards the
  runway, and what comes from the author's reviewed traces says so; a navigation plan is a view of the Map's sheet.
- **Fuel**: the navigation plan of the flight is written; one wind triangle and one conversion of the climb and descent
  speeds; the first step says that there is no aeronautical base; an incomplete aircraft sheet is named by « Auto » and
  the quote; a greyed « Auto » says why under the level row.
- **Aeronautical data and procedures**: new readers (Croatian arrivals, Bosnia and Herzegovina, the connecting tables
  and plans of the eAIP, compact designated points), each file and each index entry says which reader and which SIA base
  made it, a State is « à faire » when its base was rebuilt with other positions, and a build that stops says so once, at
  the head.
- **Launcher and workstation**: « Travaux du lanceur » lists what the launcher does, who asked and why, and lets you
  cut it; the reading of a PDF has two separate budgets, a start and a calculation, and a hostile page can no longer
  hold a reader without end; pdf.js is served by the suite, no longer by a CDN.
- **Settings and reports**: Administration lists the hosts the page can contact, About carries one « Version » line with
  its state and « Check now »; a report can carry pasted screenshots and can be cancelled, restored and commented from
  the device that wrote it.

### Actions to take

1. **Testers**: unzip the archive and follow the installation notice (`docs/tutorial/installation.fr.md` or `.en.md`),
   start the launcher, open `/frame/`.
2. **A workstation already on the alpha.5**: take the new archive (or pull `v3`), restart the launcher (its Python verbs
   and jobs changed), then reload `/frame/`.
3. **Aeronautical base**: build it before attaching your repository (an aircraft base built on its own is then set aside
   in `data_avant_<date>/`, not erased).

### Notes

- **Known gaps** of the testers’ package:
- The address of the launcher without `/frame/` still opens the old V2 home page, with the previous version number: the
  suite is at `http://127.0.0.1:8000/frame/`.
- On the old V2 maintenance page, saving the company raises a JavaScript error.
- Fuel asks for the Atlantic tracks (nms.aim.faa.gov) when it opens; the 30° rule is not coded yet.
- The old V2 Planner contacts the sites of the aircraft base by itself, when it opens, if a type has no sheet on the
  computer; its full refresh of the types also contacts airframedb.com, which the new pages never do.
- Build the aeronautical base before attaching your repository: an aircraft base built on its own is then set aside
  (`data_avant_<date>/`), not erased.
- “Build” for aircraft is still offered without a download (the screen says so); it will be greyed out later.
- Base-map tiles are not proven to work offline.
- The old V2 pages ask for example data that the archive does not carry.
- The links of the manuals to `docs/technique/` and to the CHANGELOG lead nowhere in the archive.
- German and Spanish documentation is behind, and so are some English, German and Spanish texts (see 6.0.0-alpha.5).
- The acceptance list is not frozen.
- A browser that already served the suite at 127.0.0.1:8000 keeps its settings and its copies at that address (token,
  repository, trigram, bases). “Cut access” removes the token, and appears only when a GitHub or GitLab access is set;
  “Repartir de zéro” (“Start again from scratch”) only empties the reference copies, needs the network and touches
  neither the token nor the profile; only “clear the site data”, in the browser, starts again from nothing.
- On a very busy computer, reading a PDF (VAC chart, procedures) can stop without an answer. The message then names the step that blocked; starting the read again is enough. A fix is being studied.
- Never played yet: a real country build, the SIA download, the `.cmd` files by double-click, the Mac, Linux (launcher, Python, Chrome, Chromium or Edge), and “Download”
  with the network.

## 6.0.0-alpha.5 — 27 November 2026

Fifth alpha of the **Pilot** and **Company** applications (V3), following the alpha.4 of 9 November. Flight preparation
is the main part: the level « Auto » of Fuel judges each level with the route control, the route is read back in plain
words, and the Map chooses a procedure with one touch. Missions gain one reading order for the route, a timeline of
events and a sequel that follows the flight on every screen; the Data screen reads more States. This is still an alpha:
from 26 November the screen texts are written in French only (see Notes › Known gaps).

### Summary

- **Missions, reading and flying**: the order of the route is one rule for the workshop, the pilot's sheet and Fuel
  (written order, else the vertical profile, else deduced from the places, with its provenance said); « Suite de la mission » is one block with one reading
  order; the mission of the flight in progress comes first and is followed on the Map and in Fuel (« Un message de la
  mission est arrivé »); the sequel judges landing, hover, overflight, step sequence and retardant refill; the debrief
  lists each precision landing with its tier; the registry is a sortable table with the drafts at its head.
- **Mission workshop**: one « Itinéraire » card (the departure, the places in order, each drawer under its place), a
  « Déroulé » that sorts the events and the drawers by time, a drawer and an event that turn into each other, mission
  models (« Changer de modèle », « Enregistrer comme modèle »), the tolerances (stopover 2 NM, aerodrome 1 NM), a draft
  kept on the device while you work; an old mission file opens and is saved again without loss.
- **Fuel, route and level**: « Auto » judges seven levels first, then draws the list, keeps each level as soon as it is
  judged and says where its search is; it never proposes a level under the terrain of the route, and a level above the
  ceiling the aircraft sheet declares is said; the route is read back in plain words under its field (flight rules,
  cruise climb « C/… », stops, speed groups) with no false alert on valid forms.
- **Route verdicts**: three verdicts, never confused (« enfreint N règles connues », « Non vérifiable : N points »,
  « conforme à ce que nous savons lire »); « Aucune infraction trouvée » where nothing known is broken; the direction of
  the airways is said State by State; each proposed route gives its distance, time and trip fuel; « Seul Eurocontrol
  valide un plan ».
- **Route calculation**: the control is the only judge of a computed route and of its alternatives, the free route is
  crossed from one area to the next, the limits of a direct in UK airspace and the semicircular rule of France are
  checked, the search keeps to a budget of work instead of taking minutes, all the North Atlantic routes of the day are
  seen and a valid one is taken when it lengthens the free route by less than 5 %.
- **Procedures and alternates**: the Map shows every candidate procedure with its number and one touch chooses (the
  runway first); a procedure read from Little Navmap is named as such and taken by Fuel; « Proposer un dégagement »
  reads the weather of the seven aerodromes (METAR and TAF, source and age said) and never shows an unread one as good.
- **Map**: choosing on the map, the loupe (find a place), « Suivre » that keeps the aircraft and its ghost centred, the
  mission as a chip of the sheet, holding points shown with the main taxiways, « périmé » said in words.
- **Aeronautical data**: Germany (DFS: points, airspaces, aerodromes, SID, STAR and approaches), Iceland and Portugal
  (points and routes), Belgium (route sheet dropped by hand, official page given), readers for Sweden, Ireland, Italy and
  Spain on the workstation, the table of cruising levels and the R / D / P conditions of France, a country sheet that
  says the right pack and what an update brings, GFS winds without a false « À jour ».
- **Aircraft**: the fleet and the sheets open from their own entries, a sheet gets two alternate-time fields, the RPM
  table is grouped by altitude with an optional TAS, values taken from a ChatGPT reply are said as such, the French
  register is read on screen, and the fleet sheet opens on a tap.
- **Reports and flight log**: the airline is chosen on the report, a family added by the airline is a family of the
  report, « Mesures » finds the flight by departure, arrival and times, photos work on iOS and without the launcher
  (three at most), « my last flight » is measured on the tracks of the network.
- **Settings and airlines**: the language of the screen can be chosen (Automatic, Français, English, Deutsch, Español);
  « Rejoindre la compagnie » for a GitLab project, with its tutorial; a Diagnostic line « Refused writes »; a work that
  exists only in memory is signed « Non gardé ».
- **Help, test paths and reports**: « Mes signalements » is a list with search, priority and comments; a report and a
  comment take 5 000 signs; the test screen (Recette) has a comment per step, a third verdict « Accepter avec réserves »
  and an « À trancher » tab; the roadmap opens on « Priorités » with an overview by capability.

### Actions to take

1. **Workstation**: pull `v3`, restart the launcher (Python verbs and jobs changed in this alpha: reports, journal of the
   last results, route calculation, procedures, ground, NAT), then reload `/frame/`.
2. **Aeronautical data**: a zone published with a parser older than 31 is « old » until rebuilt. In Settings ›
   Maintenance › Aeronautical data use « Mettre à jour »; rebuild once a Germany zone built with parser 30 and the Portugal zone
   (to get the flag of the points on the limit of a FIR); « Mettre à jour » on France also reads the table of cruising
   levels (ENR 1.7) and the R / D / P conditions (ENR 5.1).
3. **Ground layer**: ground files read before the apron was kept have none: « Relire » the ground of an aerodrome
   (Données › Sol, or « Réessayer » on the Map).
4. **Belgium**: if you use the Belgian routes, drop the PDF of the ENR 3.2 on the Belgium card (the card names the file
   and gives a direct link to it, and the official page); redo it at each AIRAC cycle.
5. **Missions**: open a mission whose itinerary read « Hors itinéraire »: the order is now read or deduced and its
   provenance is shown; when it is deduced (orange line), check it and press « Garder cet ordre ».

### Notes

- **Known gaps**: the screen texts and the manuals are up to date in French. English, German and Spanish have been
  behind since 26 November: from that day each new or changed text was written in French only, and the other three
  languages keep their old text or fall back on French (register SOG-0680: about 60 text keys so far, plus one paragraph
  of the Data manual in en, de and es). This debt is translated in one batch and blocks the first version that is no
  longer an alpha.
- The direction of the airways is known for France, Germany and the United Kingdom; for every other State, a route
  against the direction of an airway is not seen.
- The Map does not yet draw the mission route in that order: it follows after this alpha.
- The readers of Sweden, Ireland, Italy and Spain run on the workstation (local corpus, tested on invented pages); the
  Data screen still says « no reader » for Sweden.
- Route calculation and the level « Auto » need the launcher of the workstation; without it they are not offered.
- Fuel, procedures: on a code the base does not know, « Lire » is still offered and says « Lecture de … refusée
  (unknown-aerodrome) », with the raw code, instead of a sentence; it follows after this alpha.
- Missions: assigning a mission to a crew, the page-by-page reading of the sealed envelope and the PDF brief stay in V2;
  the workshop does not yet write the whole mission of the organisation.
- Alpha: `current_flight.json`, `data/local/`, `proc/manual/` and `data/airline/<code>/` may still change.

### Delivery

- Delivery archive: `xplane-web-suite-6.0.0-alpha.5.zip` — SHA-256 `9afff09d5f7b225ce5b107d107ec272d4e4610eb828ad429f4eea855bc29084b` (code only, outside the repository: `dist/` folder).
- Module package: `dispos-module-6.0.0-alpha.5.zip` — SHA-256 `61cd559a8de2e8500bf7f32ddb2eca04f1c6f21488b5eb66f1a75e34b43e64fd` (outside the repository: `dist/` folder).
- Non-regression suite: 2 116 cases, 2 112 green on the tagged commit (full pass of 27–28 November); K121 red by a date left in its own fixture, N276 unstable (green when replayed alone); neither is a product defect.

## 6.0.0-alpha.4 — 9 November 2026

Fourth alpha of the **Pilot** and **Company** applications (V3), three days after the third: the pilot's bug notes of
6 November fixed, synchronisation conflicts counted only when real, fuel figures coherent with the sheet, the Fuel Phase
Monitor's measurements proposed to the sheet, procedures complete, the ground layer of the map, several airlines in one
repository (step 1), the roadmap generated from the backlog.

### Summary

- **Bugs of 6 November**: the departure is never a point of the route and the old one no longer comes back; every point of
  the route is listed; sheets read and typed in kg, lb, l or US gal; a mission file absent from the register is listed;
  instants compared as instants; the headless browsers of the builds die with the launcher (108 orphans found); a data
  folder with thousands of changed files is received again (WinError 206).
- **Synchronisation**: two versions that say the same thing are no conflict (data_sync and the frame); the frame merges
  by top-level key with the base, the current flight stays whole; « Mark all as seen (n) » on the conflicts screen.
- **Fuel coherence**: the typed cruise flow counts when the RPM table does not frame the rpm (the S210 flew at the only
  numbered row); « débit de ce vol » is in the unit of the quote and says it; « Réglages du devis · lb/h » is the first
  fold of the result; the monotony signal names the altitude; « Source » names the altitudes and rpm used.
- **« Proposer depuis les mesures »** (Maintenance › Appareils): the Fuel Phase Monitor journals (`FuelPhaseMonitor*.csv`)
  chosen in the browser (the launcher's reading of X-Plane's Output folder is in, its button is not: see the erratum); level windows grouped by altitude and rpm,
  compared with the sheet (deviation in %), rows ticked into the draft, nothing written before « Enregistrer » then
  « Appliquer »; the samples never leave the workstation.
- **Procedures**: every page of a coding-table family is read and counted; LFLL 58 → 81 procedures, the ILS/LOC finals
  from the FAF said synthetic; OKASI 2A does not exist (2Y and 2S do); a « Carte » link per chosen runway, SID, STAR and
  approach to the official pdf (`AeroDb.chartUrl`).
- **Map**: the ground layer — taxiways, stands and holding points of the departure and the arrival from OpenStreetMap
  (launcher job `ground/fetch`, one call per aerodrome, ODbL attribution shown), lines from zoom 14, names from 15, stands
  from 16, a « Sol » panel with a filter that highlights; the drawing no longer overflows the view (OVER = 0);
  Shift + drag on the profile zooms a rectangle.
- **Several airlines, step 1**: the current airline is a setting of the device (`FrameData.airline()`), Settings › Company
  lists, chooses and adds airlines, the launcher's `airline/migrate` moves today's airline into `data/airline/<code>/`
  (dry run first), the frame's header, site, logo and networks follow the choice; « Personnel » is the pilot's own.
- **Roadmap**: `frame/help/roadmap.json` is generated from the organisation's backlog and milestones
  (`tools/roadmap_build.py`): one card per fiche with its kind, state, application and milestone, titles in four
  languages; the screen's filters (application, hide delivered, milestones) land in alpha.5.
- Also: « Ranger les sources brutes » in the data inventory; the FuelDashboard kept in the repository as it is; the SIA's
  overseas eAIP surveyed (Polynesia, New Caledonia, Réunion, Antilles-Guyane: same tables); China and Cyprus buildable
  zones; the help texts and the non-regression suite (now 530 cases) follow every lot.

### Actions to take

1. **Workstation**: pull `v3`, restart the launcher (new jobs: `airline/migrate`, `ground/fetch`, `stats/output`),
   reload `/frame/`.
2. **Sheets**: Appareils › S210 › RPM table › « Proposer depuis les mesures » → your `FuelPhaseMonitor_*.csv` → tick the
   levels → draft → save → apply; the FA50's « débit de ce vol » now reads 13 227.7 lb/h (it was 6 000 read as kg/h):
   clear or correct it.
3. **Data**: « Relire » LFLL then LFPO in Données › Procédures; build and publish China and Cyprus if you want them;
   run `ground/fetch` for LFPO and look at the map at zoom 14 and the « Sol » panel.
4. **Synchronisation**: « Tout marquer comme vu » on the conflicts screen, then watch the counter for a day.
5. **Airlines**: Settings › Company: add your airlines, choose, reload; the « Migrer » button comes in alpha.5.

### Notes

- **Erratum (9 Nov, 10:00)**: four lots announced as pushed were not in the tag (a push refused as non-fast-forward had
  been read as done): the aircraft named at the head of the result bar (SOG-0060 a and b), the RPM table in collapsible
  groups per altitude with the optional TAS column (SOG-0028 3 and 4), and the « Depuis le dossier Output » button
  (the launcher's `stats/output` job is in alpha.4, its screen is not). They are on `v3` right after the tag and belong
  to alpha.5; the summary above is corrected accordingly.
- Alpha: `current_flight.json`, `data/local/`, `proc/manual/`, `data/airline/<code>/` may still change.
- Open: the roadmap screen's filters and milestone strip (alpha.5); the airline migration button; the ILS 17L transitions
  of LFLL are on the chart only (a chart reader would be another work); the 585 kg quote of 6 November was not
  reproduced (the flight was an FA50 without a sheet).

### Delivery

- Delivery archive: `xplane-web-suite-6.0.0-alpha.4.zip` — SHA-256 `6c24d602685d738f8d3e798c5771b834cd1e998e18bd99633a1f879b0890cad7` (code only, outside the repository: `dist/` folder).
- Module package: `dispos-module-6.0.0-alpha.4.zip` — SHA-256 `84cd09e96bf253ebb587f83f3d83cd7c281e2e345c5f674a2e1a8ab9c57f9b7d` (outside the repository: `dist/` folder).

## 6.0.0-alpha.3 — 6 November 2026

Third alpha of the **Pilot application** (V3), nine days after the second, and the first **Company application**: the
Data module, one writer of the flight, the route as a view of the procedures, choosing on the map, the airline's
missions and fleet, GitLab as a data host, a test suite run once per evening.

### Summary

- **Data module** (Settings › Maintenance › Données): the zones to tick on a real map; one Download · Build · Purge
  panel per group; each zone says its cycle, its sources and which one blocks a build; « dépassé » only compares the
  zones a dated source feeds; « Prendre le fichier téléchargé » takes the SIA, NATS and openAIP files from Downloads;
  the raw SIA files live in `data/local/sources/` and leave the data repository; the base is built on the launcher in
  one headless browser (parser 21) and published by the pilot's gesture; « Update all »; a read-only inventory card.
- **Ireland and Spain**: AirNav Ireland's eAIP (points, RNAV routes) as a dated source of the `ie` zone; the official
  charts of France, Spain and Ireland from « Cartes »; Little Navmap's performance files imported or exported, never
  shown: the JSON sheet is the source.
- **One writer of the flight**: a module writes only what it changed; an old flight plan no longer comes back between
  tabs; a level typed in Fuel stays when the Map edits the route; « Nouveau vol » and a new pair of aerodromes clear
  the old flight.
- **Fuel**: the route text is a view of the chosen procedures; an airway is followed along its nodes; « Auto » is
  idempotent and starts from the chosen SID's exit; completion at the cursor; runway, SID, STAR and approach filter one
  another, each runway shows its wind; a level constraint on a point of a chosen procedure; the aerodrome fields search
  by name; flight plans for X-Plane (.fms) and MSFS (.pln); the walk's dates checked.
- **Map**: choosing on the map in one pane (three families, compatible rows first, the choice kept until closed);
  approaches the SIA way; runways as threshold vectors with their numbers from the airline's zoom; one collision pass
  over every label by priority; a light drawing while panning, one image at opening; aerodromes by importance; the
  drawing overflows the view by 5 %.
- **Profile**: the airways followed as named blocks, the classes E, F, G in a light fill, the transitions on both
  views, the height at the cursor, the wheel zooms, a note says what the vertical path lacks; the profile follows the
  aircraft's performance.
- **Weather**: « Load (≈ n calls) » before any call; the layers button next to the panel it opens; the sheet the height
  of what it shows.
- **Company application**: the airline's missions (V2 missions read as they are), the site, the fleet in Maintenance ›
  Appareils with the sheets editor (moved from Fuel), the airline's logo (png or webp) as its icon.
- **Pilots' tokens and GitLab**: the data repository on GitHub or GitLab (framagit, gitlab.com); pilots' project tokens
  created, tested and saved on the Jetons des pilotes screen; the administrator's assistant until the airline is
  installed; one enrolment path (« Rejoindre la compagnie », « Ajouter un pilote »); the data branch opened to
  Developers without force push.
- **Update the suite** from Administration (channel, check, fast-forward to the commit the check showed, refused while
  a job or a synchronisation runs); « Dossiers du poste ».
- **Relay**: IVAO sign-in through the airline's relay; pairing per channel, expired devices purged.
- **Non-regression suite**: 472 cases, 2.6 times faster, every bench opened by a case; a developer runs only the cases
  of their lot, one full pass per evening on the frozen candidate gates the push.
- **Refactorings without change of behaviour**: the frame's rules (R-F1–R-F6: wind on a runway, procedures, hues,
  route model, completion, map sides), Settings and Data (R-S1–R-S10), the Map (R-M1–R-M6), the transports and the
  launcher (R-C1–R-C6).
- **Security reviews**: the launcher's outgoing calls (one User-Agent, bounded zips, no redirect to another host), a
  token never to a new host, a configuration never imports an API address, every file of `data/` read as untrusted
  input, the help bundle checked fresh.

### Actions to take

1. **Workstation**: pull `v3`, restart the launcher (new routes: `base/pickup`, `base/move-sources`, `data/inventory`,
   `sync-remote`, the relay), reload `/frame/`. Settings › Maintenance › Données: Download, then Build once (parser 21),
   then Publish. The raw SIA files of `data/sia/` move to `data/local/sources/sia/<cycle>/` with `base/move-sources`
   (dry run by default; a button follows).
2. **Data repository**: protect the data branch (no force push, Developers may push); create each pilot's project
   access token (Developer, scope `api`, one year at most) on Jetons des pilotes; never paste a token in a link, a
   message or a configuration.
3. **Phone and tablet**: Settings › Données: tick your zones; the sources under a personal licence (ENAIRE, AirNav
   Ireland) need the « personal » box; add `/v3/frame/` to the home screen again if the icon changed.
4. **Aircraft**: the JSON sheet is the source; import or export Little Navmap files from Maintenance › Appareils; a
   sheet whose rpm / flow curve goes down is said in orange and left to you.
5. **Tests**: `python tests/v3/run.py --grep <ids>` for a lot; `--all --wait` once in the evening, one runner at a time.

### Notes

- Alpha: `current_flight.json` (`route.constraints`, `quote.legs`), `data/local/`, `proc/manual/` may still change.
- Open: the map's 5 % overflow costs 1 ms at Paris VFR z9 (rule of cost not held; may be set to 0); AirNav Ireland's
  licence is declared personal until confirmed; the MSFS 2024 EFB plan waits for a real file; the Atmosphere module
  was recoded on the weather layer in the cloud and its last four commits are in.
- The backlog of the airline's requests (SOG-0001 … SOG-0031) is kept with the organisation files; most fiches of this
  alpha wait for the pilot's validation on the workstation.

### Delivery

- Delivery archive: `xplane-web-suite-6.0.0-alpha.3.zip` — SHA-256 `4db7acd70770a690089d4f9a3d9f97c5bc15221de2ae680eaecc8ab8aaea9612` (code only, outside the repository: `dist/` folder).
- Module package: `dispos-module-6.0.0-alpha.3.zip` — SHA-256 `e22e3208ae6ba8e53431d29806a4f5517071a108c6063d8004a2eba5a1c94c9a` (outside the repository: `dist/` folder).

## 6.0.0-alpha.2 — 28 October 2026

Second alpha of the **Pilot application** (V3), five days after the first: the phone screen, the recoded Map, one
weather layer, Settings by level, Aqua on a computer, procedures from four sources, a test suite as the gate.

### Summary

- **Phone first, the iVAC way**: bottom bar Prepare · Map · Report · Flights · Weather; the gear carries the badge and
  Settings opens on a status block; map screens are header · map · sheet · bar with round buttons over the map, full
  screen, a sheet with three positions, landscape as a left rail and a right column.
- **Map recoded from its specification**: eighteen files by concern, the same addresses and gestures; times and the
  planned position derived from the quote's leg times; the route edited on the map merges into the record; airspaces at
  a point read from the published limits, highest first, "Also here" for the services; VFR points and aerodromes pinned.
- **One weather layer** in the frame: a cache per model, cell and day, Open-Meteo called only for what is missing, the
  quota counted and shown; Fuel and the Map read it; the Atmosphere module draws the cut along the flight and the world
  synoptic published by the site from NOAA GFS every six hours.
- **Settings by level**: seven flat cards at Discovery, seven folded groups above, administration behind one button,
  keys kept across a Safari relaunch, a card reachable by its address at any level.
- **Aqua on a computer**: textures on the frame's chrome only, one panel per module, nothing on a phone.
- **Procedures through aerodb**: SimBrief OFP (private, secondary), SIA eAIP (pypdf on the workstation), FAA CIFP, EAD
  Basic read by hand, one aerodrome per gesture (coding tables of 17 States, OCR of drawn pages, manual readings kept
  out of the cycles and marked outdated); every EAD file says "non-operational".
- **Test suite** `tests/v3/`: 140 cases, journeys, selection by touched files, replay of a failure; green on Windows.

### Actions to take

1. **Workstation**: pull `v3`, restart the launcher (new routes: `regen/state`, EAD tools), reload `/frame/`. Settings ›
   Maintenance › rebuild the aeronautical base once (parser 17: VFR reporting points deduplicated at the source) and
   synchronise.
2. **Data repository**: the removed laboratory published trial blocks on the main branch; purge them once
   (`frame/aerodb/INTEGRATION.md`, "purge") before pilots clone again.
3. **Computer**: Settings › Design › Aqua if wanted (never offered on a phone).
4. **Procedures abroad**: `python tools/proc_ead.py --fetch <ICAO>` by hand, one aerodrome at a time, then
   `tools/proc_manual.py`; `pypdf` and the OCR packages are optional prerequisites of the workstation builders.
5. **Tests**: `pip install playwright`; your Chrome is found by itself; `python tests/v3/run.py --changed` before any lot.

### Notes

- Alpha: `current_flight.json` (`quote.legs`, `planned_at`, no `progress.eta`), `proc/manual/`, `cache/weather/` may
  still change. Atmosphere is being recoded on the weather layer for the next alpha; the Data module follows.
- EAD Basic is a demonstration tool: its data are not operational and are for simulation only (`EAD_BASIC.md` § 1).
- The detailed history of this alpha is kept on `v3-avant-squash-2026-10-28`; `v3` holds one commit per block.

### Delivery

- Delivery archive: `xplane-web-suite-6.0.0-alpha.2.zip` — SHA-256 `c3b262d74812ee4ece2233053cc68c3cfc73310a458bbb8da9a86cf007a1b9c7` (code only, outside the repository: `dist/` folder).
- Module package: `dispos-module-6.0.0-alpha.2.zip` — SHA-256 `a1bd93c26a95aeccbc13c0220bf30916447fcb84c3b0da28e616d0c6e26aedb3` (outside the repository: `dist/` folder).

## 6.0.0-alpha.1 — 23 October 2026

First alpha of the **Pilot application** (V3). It lives next to the V2 suite: same site (`/v3/frame/`), same
launcher, same data repository. The V2 pages are unchanged (see 5.4.0 below).

### Summary

- **One app, six verbs**: Fuel, Map, Report, My flights, Site, Settings — phone first, one column, 44 px targets,
  three designs (standard, cabinet, field), day and night.
- **Works offline and on every device**: local cache, writes kept and sent in one batch, synchronisation at start,
  on the button and in the background; this device only, the workstation's launcher, or a GitHub repository.
- **Prepare a flight in the pilot's order**: airfields, aircraft, route (text, always visible, or edited on the map),
  weather of the route corridor (METAR / TAF) and winds aloft (Open-Meteo), density altitude, fuel quote, level
  decision, then "Start the flight": the weather is refreshed, the planned progress and the real position (X-Plane,
  Little Navmap, GPS, IVAO, VATSIM) are shown on the map and the profile.
- **Charts like en-route charts**: six modes (Auto, IFR low, IFR high, VFR, Topo, CAM), a layers panel, zoom
  thresholds tunable per item, airway fixes and labels, airspace tooltips in SIA notation, VFR reporting points and
  VAC sequences per aerodrome, AAR tracks and NAT.
- **Report with as few touches as possible**: the started flight or the last IVAO / VATSIM flight, three steps,
  sixteen families, one JSON per report, "Save and record on the site" in one gesture.
- **Join the airline**: a configuration exported by the administrator (file, link or QR code) and a step-by-step wizard
  for a pilot without a GitHub account.

### Actions to take

1. **Workstation**: pull `v3`, restart the launcher, open `/frame/`. Set your trigram in Settings (nothing leaves the
   device without it). Publish the aeronautical and aircraft databases from the V2 Maintenance page once.
2. **Phone**: open `/v3/frame/` on the site, add it to the home screen, import the configuration sent by the
   administrator (or Settings › Access), then Settings › Offline data › keep your zones.
3. **Tablet next to the simulator**: Settings › Workstation access › Open, pair with the code or the QR code.
4. **VFR reporting points from VAC charts**: run `tools/report-vfr/refresh_vfr.py` then Maintenance › Aeronautical
   data › "Import a VFR compilation (VAC)" (Expert level).

### Notes

- Alpha: data formats (`pilot/<tri>/current_flight.json`, `aircraft/sheets/`, `sia/vfr/`) and screens may change.
- Without a launcher, the TAF needs a personal avwx.rest key (Settings › Weather key); the METAR works without.
- A private user-owned data repository needs a classic GitHub token for pilots; an organisation allows fine-grained
  tokens; sign-in without a token will come with the site's web service.
- VFR routes are the user's VAC extraction, marked "to verify": the VAC chart prevails.
- Not yet: CPCO and SOG client applications, PHP web service of the site, iOS / Android shells for V3, TEMSI.

### Delivery

- Delivery archive: `xplane-web-suite-6.0.0-alpha.1.zip` — SHA-256 `5026985db8c0bafc202ddae70a4989aa578d697db47fb82407a38f3f4791ae71` (code only, outside the repository: `dist/` folder).
- Module package: `dispos-module-6.0.0-alpha.1.zip` — SHA-256 `09fa2a2a484acc78f78d940bec91de44351e9803d600e8852cd9154f003fff0b` (outside the repository: `dist/` folder).

## 5.4.0 — 23 October 2026

Last release of the V2 line. The next line (6.0, "Pilot" application) is being built on the `v3` branch; the V2
pages keep living next to it on the same site and launcher.

### Summary

- **The suite without the launcher.** The data can live in a GitHub repository (Settings › Installation, GitHub
  mode); the pages are published on GitHub Pages as an installable app, with an iOS shell ready in `mobile/`. A
  mobile mode adapts My missions, availability, the report, Settings and the help to a phone.
- **Published databases.** Each rebuild of the aeronautical database on a workstation also publishes it to the data
  repository, zone by zone; Settings › Maintenance › Aircraft types publishes the aircraft database the same way.
  Phones and the website read these copies.
- **Map studio.** Every mission map saved carries a full copy of its display profile, the extent actually drawn and
  the AIRAC cycle, so the V3 app redraws it; the studio also edits the airline's map profiles of the V3 app (one per
  mode, with the zoom thresholds).
- **Launcher.** `data/` is updated at start without failing on local changes (the workstation's files are committed
  first, nothing is pushed); a `data/` folder that already holds data can join the data repository ("Take data/ into
  this repository"); the confirmation window says why it did not go through.
- **Settings.** The usage level is set from the header of every Settings page; cards hidden by the level say so.
- **Flight orders.** One availability row per member under "Available together"; an assigned mission flight is drawn
  in the page ink.
- **Fuel and Flight maps.** "Open in" (SimBrief, SkyVector with the route, Navigraph, ChartFox); the SimBrief flight
  plan brings its waypoints and alternate; the route field accepts coordinates typed in any common way.
- **My missions** is the pilot's entry page (Today merged into it); the fleet map page; performance sheets and the
  help readable on a phone.

### Actions to take

1. **Restart the launcher**, then reload each page (Ctrl+F5): new routes (adopt, aircraft publication, LAN access
   off by default) and the update of `data/` at start.
2. **Workstation with the launcher**: Settings › Maintenance › Aeronautical data › rebuild once to publish the
   database zone by zone, and Aircraft types › "Publish the aircraft database" (Expert level), then "Synchronise".
3. **Phone or website**: Settings › Installation › GitHub mode (data repository and device token); the published
   databases are then read from the repository.
4. **Map studio**: open and save each mission whose maps the V3 app should redraw (the drawing fields are written at
   save time; older missions use the built-in profile of their type).

### Notes

- V2 receives fixes only from now on; new work goes to the V3 Pilot application (`v3` branch, published under
  `/v3/` on the same site).
- The LAN access of the launcher (tablet next to the simulator) is a V3 feature; it is off by default.
- Known limits: the iOS shell is not published on TestFlight (no Apple keys); VATSIM gives connection times only.

### Delivery

- Delivery archive: `xplane-web-suite-5.4.0.zip` — SHA-256 `aa79dfdc83e24e67f19f25d289f4bf49793c11dd35b8166d778f0400cfa42b01` (code only, outside the repository: `dist/` folder).
- Module package: `dispos-module-5.4.0.zip` — SHA-256 `b4ce114db4938b25af740f891167dcf1528f8887f8bb995b966d5a45e2616822` (outside the repository: `dist/` folder).

## 5.3.0 — 19 October 2026

### Summary

- **Mission report, one "Prefill ▾" menu and three steps.** "New report from…" (a mission order, one of my flights, a
  file) and "Complete this report from…" (my last IVAO or VATSIM flight, a filed SimBrief / IVAO / VATSIM flight
  plan, a pasted flight plan, tracker page or METAR, the "→ Report" bookmarklet). Every source ends with the same
  summary — what was filled, what was kept, what the source lacked — with "Undo" and "Replace the fields already
  entered". The form reads as Flight, Mission, Result, plus a folded "Flight details" step; prefilled blocks show a
  one-line summary ("Edit" opens the fields), and a badge on each block says where its values come from.
- **My last IVAO flight.** The launcher reads the pilot's sessions with the airline's IVAO key: flight plan with the
  registration, full track, start-up to on-blocks, sessions cut by a disconnection grouped into one flight, link to
  the tracker. VATSIM gives connection times only.
- **Record the flight on the airline website** from the report: the fields travel in the page address, the "→ Flight"
  bookmarklet fills the site's form and never validates it.
- **"My flights"**: the pilot's past flights (reports and the airline log), filters, totals, CSV export, "Write the
  report" for a flight without one.
- **Availability editor**: continuous time axis per day, rectangles drawn to the half hour and adjusted to five
  minutes, unavailability as a background, cuts, drag across days, undo, "Previous week" kept. Weeks are written in
  the new format at their first save; older weeks are still read. The module ships on its own
  (`dispos-module-<version>.zip`) with a regeneration prompt and an integration guide.
- **Performance sheets** have their own page (Tools): sheet management, import by file or paste with duplicate
  detection, ChatGPT answers read whatever their shape, "Fill in the missing fields" for several sheets at once.
  **Fuel** keeps the plan only, with the "Flight level decision" chart.
- **One aircraft picker** (dropdown with search) in Fuel and Performance sheets, the other pages to follow.
- **Keys and external services**: one card per service in Settings › Installation (save, test, remove); personal IDs
  (IVAO VID, VATSIM CID, SimBrief) in My profile only.
- **Landing**: linked points across the five charts, pinned tooltip, one reading block.

### Actions to take

1. **Restart the launcher**, then reload each page (Ctrl+F5): new routes (last IVAO / VATSIM flight, keys) and the
   availability format.
2. **Airline IVAO key**: check it in Settings › Installation › Keys and external services ("Test" says whether IVAO
   accepts it). Pilots: set the IVAO VID / VATSIM CID in My profile › Identity and networks (needed by "My last
   flight").
3. **Mission report**: block layouts memorised in the browser are reset by the new steps; "Detailed report" is now
   the "Flight details" step.
4. **Availability**: nothing to do; a week is rewritten in the new format when it is saved. Two overlapping
   availability categories in an old week read as "the last one wins" (one minute, one state).

### Notes

- Navigraph Charts and ChartFox deep links are not in this version (the "Open in" menu follows).
- The screenshots of the manuals still show the former availability grid and report layout: a screenshot campaign
  is logged in the technical debt.
- The English, German and Spanish manuals follow the French ones; `tools/doc_traductions.py` lists what remains to
  re-translate.

### Delivery

- Delivery archive: `xplane-web-suite-5.3.0.zip` — SHA-256 `3f95d59310f962153496b8bcc0d6ea3282981cb43be1698a02cfb61d5934af8d` (code only, outside the repository: `dist/` folder).
- Module package: `dispos-module-5.3.0.zip` — SHA-256 `6e84695139fc0cab8940e542f8c27c3b5ca0e7a1141fd188f0dd3515fc7c80c7` (outside the repository: `dist/` folder).

## 5.2.0 — 12 October 2026

### Summary

- **One door to create a mission: the generator.** "New mission", "Create the skeleton here" (without ChatGPT) and
  "Order from ChatGPT…" are in its Mission block. The registry consults, files, duplicates, deletes and imports the
  reply of an ordered mission; its "New mission" button opens the generator on a new mission.
- **"Step by step"**: a new mission opens as six steps — Frame, Places, Story, Objectives and risks, Timeline, Maps and
  documents — with values proposed in the fields ("proposed ✓") and warnings under them, each with its one-click fix.
  "Show everything" brings back the full page. Places can be pasted as a table (spreadsheet, Markdown, text).
- **Six paths by hand**, from a standalone flight to a coordinated exercise: "Add a crew…", "Remove this crew…",
  "Create the exercise organisation…", "Open the organisation", on the Operation line of the Mission block. Any crew
  mission can carry a timeline of events at H+n.
- **What is saved, at a glance**: a status line in the generator and the studio ("Saved to the folder", "Unsaved
  changes since 14:32 (n fields)"…) and "Undo changes".
- **Tidy hand-written missions**: risks pasted as columns become hazard, level, consequence and mitigation; a numbered
  main objective is split; a theatre that does not match the departure airfield is flagged; places are searched among
  airfields, beacons, points and towns; callsigns are proposed from the fleet.
- **Map studio**: "Points to place" for a mission without coordinates; "⧉ Window" shows the same interactive map
  (pan, zoom, draggable points) without the rest of the studio; the "SIA database" block is gone (managed in
  Settings › Maintenance).
- **My profile › Aircraft**: declare aircraft outside the fleet, shared with the Centre and the other pilots; their type
  record is completed by the launcher (ICAO, EUROCONTROL, then Aviation Fanatic for retired types).
- **Help**: tutorials first, then the pilot, planner and administrator manuals; the "Help" link of a Centre page
  opens the planner manual. No native browser dialog is left: every confirmation is asked in the page.

### Actions to take

1. **Restart the launcher**, then **reload each page** (Ctrl+F5): the launcher now queues aircraft-type completions
   and runs short passes for types added in My profile.
2. **Hand-written missions** (risks pasted as columns, numbered objectives): open each in the generator — the status
   line says what was tidied — then "Save to the folder".
3. **Missions with a theatre left at the skeleton's default**: open them; if a line flags the theatre, click "Set …".

### Notes

- The English, German and Spanish manuals lag behind the French ones on the latest screenshots: a translation pass is
  due (`tools/doc_traductions.py` lists what to re-translate).
- The town list (GeoNames) does not hold every locality (e.g. "Guipry" but not "Guipry-Messac").
- The old guides `SIA_MISSIONS.md` and `PRESENTATION_en.md` still mention the studio's "SIA database" block; they are
  to be folded into the manuals and removed.

## 5.1.0 — 9 octobre 2026

### Synthèse

- **Profils de performances** (Carburant) : un bloc fait l'état de chaque type de la flotte et de chaque profil
  enregistré (source, cartographie moteur, données manquantes ou estimées). Une case par ligne sert la barre du bloc :
  **Fusionner (n)**, **Exporter (n)** et **Enregistrer dans le dossier (n)** (un fichier par profil), **Supprimer (n)**.
  « Choisir » ou « Créer » restent seuls sur chaque ligne, au même endroit.
- **Fusion** : le plus récent gagne champ par champ, les vides sont comblés, la cartographie est réunie. Un **aperçu**
  montre chaque donnée qui change (valeur actuelle, valeur retenue, source) avec une case pour la reprendre ou garder
  l'actuelle ; « Tout reprendre » / « Ne rien reprendre » ; « Annuler » pendant 10 s.
- **Nouvelles sources de performances** : la fiche **SimBrief** du type (créer un profil, le mettre à jour, le fusionner),
  le modèle de **Poll et Schumann** pour les avions de ligne, **Airframe DB** pour les militaires et les hélicoptères.
- **« Demander à ChatGPT »** : la page prépare un prompt pour le type (avec ce que la suite sait déjà), le copie et ouvre
  ChatGPT ; la réponse collée (JSON ou CSV) s'importe comme nouveau profil ou se fusionne. Valeurs estimées signalées
  dans le bloc jusqu'à ce que vous les corrigiez.
- **Supprimer un profil** le retire aussi du dossier performances (base exportée réécrite, fichier d'un seul profil
  renommé `.bak`) ; « Relire » et « Dossier… » reprennent tout ce que le dossier contient.
- **Carburant** : consignes de montée, montée choisie (badin, vario, régime), état du calcul toujours lisible.
- **Ergonomie** (lots A à G) : contrastes des designs à matières, Premier lancement (rail des étapes, types
  d'aéronefs), Sources et dossiers, Maintenance, Aéro, Cartes de vol en ton foncé, en-têtes des reportings.
- **Données aéronautiques** : rien n'est refait ni retéléchargé si tout est à jour ; « Purger la zone… » ; zone
  **Atlantique Nord** avec les tracks NAT du jour ; profils de cartes revus (IFR simplifié, AIRWAYS, points RNAV).
- Corrigés : A400M sans performances, premier lancement qui renvoyait en boucle, textures absentes après un clone sans
  Git LFS, données servies depuis un autre disque, profils cachés à la relecture du dossier performances.

### Actions à effectuer

1. **Relancer le lanceur**, puis **recharger chaque page** (Ctrl+F5) : il pose désormais lui-même les versions des
   fichiers servis, et lance les nouvelles passes SimBrief et Airframe DB à la mise à jour des types.
2. **Carburant** : si des profils manquent alors qu'ils sont dans le dossier performances, cliquer **« Relire »** (ou
   « Restaurer » sur la ligne « profils retirés encore dans le dossier »).
3. **Atlantique Nord** (facultatif) : Paramètres › Maintenance › Données aéronautiques, carte des zones : cliquer la
   zone océanique puis « Activer », pour avoir les points et routes océaniques et les tracks NAT du jour dans les cartes.
4. **Cartes** : les profils de base de cartes sont remplacés une fois (vos profils personnels restent) ; revoir le
   profil par défaut de vos cartes si vous l'aviez réglé.

### Notes

- Les valeurs proposées par ChatGPT sont des estimations : relisez l'aperçu avant de fusionner, et corrigez à la main
  ce qui est douteux (la marque « estimé » tombe alors).
- Un profil d'un CSV à plusieurs profils n'est pas retiré du fichier : il reste signalé (« Restaurer »).
- Gel des fonctionnalités maintenu : la suite se concentre sur l'ergonomie, les corrections et la documentation.

## 5.0.0 — 8 octobre 2026

### Synthèse

- **Niveau d'utilisation** (Mon profil) remplace « avec ou sans Centre » : 1 équipage (recevoir ses missions, écrire
  ses CR, voir le planning), 2 planification (planifier les ordres), 3 conception (générer et modifier les missions),
  4 expert (tous les outils, cartes avancées, studio cartographique). Barre latérale, onglets, menu ☰, accueil et
  pages ne montrent que ce qui sert au niveau choisi, sept entrées au plus par groupe. Les outils facultatifs (cartes
  de vol, carburant, atterrissages, analyse) se cochent à part. Le niveau range l'interface, il ne donne aucun droit.
- **Page « Aujourd'hui »**, première entrée à tout niveau : ma prochaine mission, les comptes rendus à écrire, ma
  semaine — une action par bloc.
- **Planning refait** : une seule page, six blocs (Ordre du jour en tête, Équipage de la semaine, Zones, Statistiques ;
  Créneaux communs et Missions probables au niveau Expert) ; **Annuler** (dix pas, Ctrl+Z), **Retirer la demande**
  d'une zone, « DLO et butées » repliables, « Masquer les pilotes indisponibles ». Consultable par tous en lecture
  seule ; seul `admin_centre` modifie.
- **Pages simplifiées** aux niveaux 1 à 3 : Cartes de vol (un seul « Générer les cartes et le ZIP »), Carburant, Mes
  missions, CR court (« CR détaillé » à la demande), Réglages, Générateur et Registre. Missions s'ouvre sur le
  registre, avec « Générer une mission ». Toutes les pages occupent la même largeur.
- **Plus sûr et plus rapide** : habilitation du planning corrigée (un compte sans `admin_centre` n'écrit plus) ; textes
  du Centre traduits à la source ; état de la synchronisation servi tout de suite ; Planning sans rafale de requêtes ;
  Cartes de vol et Studio plus légers (listes de complétion construites au focus, villes de la base SIA rangées à
  part, résumé des zones mémorisé) ; Paramètres › Maintenance (tableaux des bases par 100 lignes),
  sauvegarde automatique, activations de zones et décor des designs allégés.
- **La suite guide** : bouton **Arrêter** sur les tâches longues, messages d'erreur reformulés en clair, pastille
  « Synchroniser » discrète aux niveaux 1-2.
- Corrigés : plaquette de convoyage gardée à la modification d'une mission ; déplacement des blocs (bloc visé illuminé,
  dépôt avant/après, « Réinitialiser l'ordre des blocs ») ; dossier des profils de performance d'une autre copie.

### Actions à effectuer

1. **Relancer le lanceur**, puis **recharger chaque page** (Ctrl+F5).
2. **Choisir son niveau d'utilisation** : Mon profil › « Niveau d'utilisation ». Par défaut : Expert si le Centre est
   activé, Équipage sinon. Cocher les outils facultatifs voulus.
3. Base SIA : rien à faire, elle est convertie d'elle-même à la première ouverture (villes rangées à part).
4. **Saisir son trigramme** s'il ne l'est pas : la page « Aujourd'hui » le demande sur place.
5. Planning : la disposition des blocs mémorisée pour l'ancienne page est oubliée une fois (Ordre du jour remis en
   tête) ; ☰ › « Réinitialiser l'ordre des blocs » sur toute autre page au besoin.

### Notes

- Bugs ouverts : « villes_geonames.csv not found » au premier lancement (non reproduit ; la raison est désormais
  affichée) ; lenteur d'environ 4 s à l'ouverture sur certains profils de navigateur (non reproduite ;
  `tools/perf_audit.html` pour la mesurer) ; en allemand, Paramètres › Maintenance traduit « Base » par « Datenbank »
  y compris là où il s'agit du terrain de base d'un appareil.
- Clés de poste et signatures prêtes (`shared/sog_keys.js`) mais pas encore branchées sur les pages ; le mode groupe
  attend le durcissement CSP.
- Atterrissages et Analyse des missions ne sont pas encore simplifiés par niveau.

## 4.11.0 — 8 octobre 2026

### Synthèse

- **Tutoriel d'installation** illustré, en français et en anglais (`docs/tutorial/`, aussi dans l'aide et en pages
  HTML) : l'installation pas à pas avec captures, deux schémas — ce que la suite échange avec chaque service extérieur,
  et où vivent vos identifiants (les mots de passe ne partent nulle part ; une clé ne part que vers son service) — et
  les prérequis, en distinguant l'utilisateur et l'administrateur du SOG. Dans l'aide, le menu de langue fait basculer
  le tutoriel.
- **Centre en mode autonome** : son mot de passe est lu dans les données, `data/config/centre.json` (« DEFA » par
  défaut), affiché à côté du verrou et modifiable dans Paramètres › Centre ; il part aux autres postes avec
  « Synchroniser ». Le mode groupe (comptes signés par git, accès au Centre par le rôle) est conçu
  (`docs/technique/COMPTES_SIGNES.md`) et viendra dans une prochaine version.
- **Mot de passe du site du SOG hors service (INOP)** tant que le SOG n'a pas de webservice : il n'est plus demandé ni
  gardé.
- **Premier lancement plus sûr** : les dossiers des données (SIA, missions, registre) se règlent dès que les données
  arrivent ; quand le navigateur a retiré l'accès au dossier, « Autoriser à nouveau » le redonne, au lieu d'annoncer à
  tort une « autre copie ».
- **Contrôle des mises à jour juste** : il compare le code réellement servi au canal, et ne dit plus « mise à jour
  disponible » quand la version locale est en avance.

### Actions à effectuer

1. **Relancer le lanceur**, puis **recharger chaque page** (Ctrl+F5).
2. **Mot de passe du Centre** : il vient désormais de `data/config/centre.json` (« DEFA » si le fichier est absent).
   Pour un autre mot de passe : Paramètres › Centre › « Mode et accès », puis « Synchroniser ».
3. Si un dossier est signalé « accès à redonner » : Paramètres › Premier lancement, étape 1, « Autoriser à nouveau »
   (choisir « Autoriser à chaque visite » si le navigateur le propose).
4. Le mot de passe du site du SOG enregistré auparavant est retiré au prochain enregistrement du profil : rien à faire.

### Notes

- Comptes et données signés : conception publiée (`docs/technique/COMPTES_SIGNES.md`) ; le mode groupe ne sera
  activable qu'après le durcissement CSP. La clé de signature des postes est prête mais pas encore dans cette version.
- Les zones de la carte sont toujours des contours de pays (Natural Earth), sans valeur aéronautique.

## 4.10.0 — 7 octobre 2026

### Synthèse

- **SO Group Virtual.** La compagnie change de nom dans toute la suite (quatre langues, documents, PDF) : « SO Group
  Virtual », nom long « Virtual Special Operation Group », sigle « SOG ». Le site de la compagnie se règle dans
  Paramètres › Installation › Sources et dossiers.
- **Tableau** (☰ › Centre, barre latérale « Tableau ») : l'ordre de vol de la semaine sur une frise du jour, plaquettes
  de vol glissées, membres affectés par glisser-déposer, conflits signalés, briefing plein écran. Déplacer une plaquette
  réémet l'ordre de mission à la nouvelle heure.
- **Premier lancement repensé** : bilan « Où en est la suite » en tête ; le dossier de l'application d'abord — tout le
  reste est grisé tant qu'il n'est pas choisi et cohérent avec la suite lancée (un dossier d'une autre copie est
  signalé) ; puis données (jeu d'essai fictif ou dépôt de la compagnie), compagnie et clé IVAO, profil, données
  aéronautiques, Centre. Onglet dans Paramètres ; bandeau sur l'accueil tant qu'il reste à faire.
- **Données aéronautiques par pays** : cliquer les pays sur la carte, puis « Activer » — la suite télécharge leurs
  sources, reconstruit la base et calcule la MORA ; sous la carte ne reste que ce qu'elle ne peut pas faire seule
  (commande du SIA, PDF de la MILAIP, dossier X-Plane…). Nouveaux pays lus : Royaume-Uni (AIP militaire : zones de vol à
  basse altitude, axes de ravitaillement) et Canada (NAV CANADA). Axes de ravitaillement français importés du PDF de la
  MILAIP.
- **MORA** : outre-mer compris, grandes zones par la MORA d'X-Plane ou par blocs ; sommets parasites du relief écartés
  (La Réunion sortait à 20 100 ft au lieu de 12 400) ; tableau des changements replié.
- **Sessions ATC et activations de zones** : trainings, examens et réservations IVAO importés (clé d'API IVAO,
  facultative) ; activations VATSIM et IVAO côte à côte ; pays préféré.
- **Flotte et terrain des appareils** lus chaque jour sur le site de la compagnie ; les convoyages partent du terrain
  réel de l'appareil.
- **Apparence** : design « Tactique », barre latérale réglable (taille des icônes, libellés).
- **Sauvegarde des données** : le bouton « Synchroniser » vire à l'orange ou au rouge quand des modifications n'ont pas
  été envoyées.
- **Sécurité** : la suite ne répond plus aux autres sites, ne sert plus rien de privé, n'exécute que des fichiers de
  données au format attendu ; changer de dépôt de données se confirme dans une fenêtre du système.

### Actions à effectuer

1. **Relancer le lanceur** (nouvel en-tête `X-SOG-Setup`, nouvelles routes, règles de sécurité), puis **recharger chaque
   page** (Ctrl+F5).
2. **Ouvrir la suite par le lanceur ou un favori** : un lien depuis un autre site (webmail, forum) est désormais refusé.
3. **Ouvrir Paramètres › Premier lancement** : le bilan montre ce qui reste à régler ; rechoisir le dossier de
   l'application s'il est signalé comme celui d'une autre copie.
4. **Recalculer la MORA** : Paramètres › Maintenance › Données aéronautiques, pays France, « Activer » (ou « Tout
   récupérer et recalculer »). Les grilles déjà calculées peuvent porter des sommets faux ou n'avoir que la métropole.
5. **Clé d'API IVAO** (facultatif, pour importer les sessions ATC) : étape « Compagnie » du premier lancement.
6. Un fichier `.js` de `data/` qui ne suit pas le format des données de la suite est refusé : les fichiers écrits par la
   suite passent tous ; un fichier ajouté à la main n'est plus servi.

### Notes

- framagit est indisponible : le code est sur gitnet. Le contrôle des mises à jour (API de framagit) et le lien du
  CHANGELOG en pied de page ne répondent pas tant que la configuration de publication pointe vers framagit.
- Les zones de la carte sont des contours de pays (Natural Earth), sans valeur aéronautique (dette technique).
- L'ancien en-tête `X-DEFA-Setup` est encore accepté pour cette version.
- Les fichiers de données en `.js` seront remplacés par du JSON (rapport d'audit de sécurité du 7 octobre).

## 4.9.0 — 6 octobre 2026

### Synthèse

- **Des cartes hors de France.** Paramètres › Maintenance › **Données aéronautiques** (ex-« Mise à jour SIA ») réunit
  les sources, chacune activable : SIA et DIRCAM comme avant, et désormais l'AIXM 5.1 d'autres pays (Espagne, Royaume-Uni,
  États-Unis…), des fichiers GeoJSON (zones et routes militaires de la FAA), les exports d'openAIP par pays et les données
  de navigation d'X-Plane (balises, points, voies, MORA mondiale, espaces). Boutons de téléchargement pour les sources
  libres. En France, le SIA reste seul.
- **Zones à activer hors de France** : TSA, MOA, routes MTR, zones d'alerte et d'avertissement, dessinées et comptées.
- **Licences claires** : code sous MPL 2.0, contenu sous CC BY-SA 4.0 ; `LICENSE.md` cite chaque composant, chaque
  source de données et chaque service, avec la mention exigée.
- **Données de tiers non publiées** : la base des types d'aéronefs (OACI, EUROCONTROL) n'est plus livrée avec la suite ;
  chacun la complète sur son poste, type par type.
- **Livraison** : archive de chaque version (`tools/publish_dist.py`).

### Actions à effectuer

1. **Relancer le lanceur** (nouvelles routes : téléchargements aéronautiques, types d'aéronefs), puis **recharger chaque
   page** (Ctrl+F5).
2. **Avant de tirer la mise à jour**, mettre de côté `AircraftDB/aircraft_db.js` et `AircraftDB/aircraft_perf.js` (la
   mise à jour les retire du dépôt) et les remettre ensuite : ils ne sont plus suivis par git et restent sur le poste.
   Sinon, les compléter : Paramètres › Maintenance › Références et dépendances, « Types d'aéronefs et performances »
   (« Flotte », « Types inconnus », ou un code).
3. **Données d'autres pays** (facultatif) : Paramètres › Maintenance › Données aéronautiques — cocher les sources,
   télécharger, puis « Relire le dossier ». X-Plane : choisir le dossier d'installation du simulateur.

### Notes

- openAIP (CC BY-NC) et l'API gratuite d'Open-Meteo sont réservés à un usage non commercial.
- La grille MORA et les axes ENR 5.7 sont calculés sur le poste et ne sont jamais redistribués (`LICENSE.md`).
- À venir : renommage de la compagnie (SO Group Virtual) ; zones de vol à basse altitude britanniques (PDF de la Mil AIP).

## 4.8.0 — 5 octobre 2026

### Synthèse

- **Les données se partagent.** Le bouton **« Synchroniser (n) »** de l'en-tête envoie vos fichiers (disponibilités,
  affectations, journal, fiches) au dépôt git de `data/` et reçoit ceux des autres. Une fiche modifiée des deux côtés
  garde la version la plus récente, l'autre est copiée dans `_conflits/` : rien ne se perd.
- **Utilisateurs et droits.** Chaque utilisateur a sa fiche (rôle, mot de passe chiffré). En mode `develop` (par
  défaut), la connexion reste facultative ; en mode `production`, elle est exigée pour Mes missions et le Centre.
- **Disponibilités en catégories** définies par le Centre (Paramètres › Centre › Catégories) : palette par groupe,
  plages à la minute ; préférences de thèmes de missions dans Mon profil. Le planning ODV les montre aux mêmes couleurs.
- **Mes missions** : liste et dossier côte à côte, disponibilités en dessous ; le dossier s'ouvre, se ferme et change
  de mission avec une animation propre au design. Trois boutons mènent au profil : Pilote, Appareils maîtrisés,
  Simulateurs.
- **Aide intégrée** : entrée « Aide » de la barre latérale, en fenêtre au-dessus de la page, ouverte au chapitre de la
  page. Manuel utilisateur et manuel administrateur en français, anglais, allemand et espagnol ; recherche ; utilisable
  aussi sans le lanceur.
- **Paramètres en quatre pages** : Mon profil, Centre, Installation, Maintenance. Flotte DEFA importée par copier-coller
  de la page du site.
- **Plus rapide** : index des données dans le navigateur (ODV : deuxième chargement de 114 à 11 requêtes), pages et
  décor sans clignotement.

### Actions à effectuer

1. **Relancer le lanceur** (fermer sa fenêtre, puis `lancer.cmd` ou `lancer.sh`) : il porte la synchronisation et les
   index des données. Puis **recharger chaque page ouverte** (Ctrl+F5).
2. **Pilotes** : vérifier dans **Paramètres › Mon profil** le trigramme, les **appareils maîtrisés et simulateurs**
   (ils ne se règlent plus dans Mes missions) et les préférences de thèmes.
3. **Centre** : vérifier les catégories de disponibilité (Paramètres › Centre › Catégories) ; créer les fiches des
   utilisateurs (Paramètres › Centre › Utilisateurs et droits) **avant** de passer la compagnie en mode `production`.
4. **Partager les données entre plusieurs postes** : Paramètres › Installation › Premier lancement, carte « Dépôt git de
   synchronisation des données » — adresse (git@… ou https://…), « Vérifier », « Enregistrer » ; puis « Synchroniser »
   dans l'en-tête. La première synchronisation crée la branche distante.
5. **Favoris vers la documentation technique** : elle a déménagé dans `docs/technique/` (le premier niveau de `docs/`
   ne garde que l'installation, le paramétrage, l'utilisation et les versions).

### Notes

- La synchronisation passe par git en attendant le serveur web minimal (voir la feuille de route,
  `docs/technique/ROADMAP.md`) ; les données restent pour l'instant sur la branche `test` du dépôt des données.
- Les libellés des catégories propres à la compagnie se traduisent avec l'audit des traductions
  (`tools/audit_i18n.html`, section « Libellés des données »).
- Aide sans lanceur : à vérifier en ouvrant une page depuis le disque.
- À venir : comptes rendus rangés par année, envoi des CR par le site DEFA (copier-coller en attendant une API).

## 4.7.0 — 2 octobre 2026

### Synthèse

- **Exercices : les plis scellés arrivent au pilote.** Dans « Mes missions », les messages et pistes d'un exercice
  sont des enveloppes cachetées, derrière le signet du dossier (page « Informations complémentaires »). Chacune porte
  son heure d'ouverture et s'ouvre seule à l'heure ; on peut briser le scellé avant (confirmation), et le resceller.
  Pistes et cartes d'exercice ne se voient qu'une fois le pli ouvert.
- **Le Centre affecte une opération d'un coup.** Dans l'ODV, les missions d'un exercice (I-001A, B, C…) tiennent sur
  une ligne : une coche, un pilote par équipage, une **heure H** commune — chaque équipage décolle à H + son décalage,
  son convoyage est calculé en conséquence. « + équipier » sous chaque équipage pour une patrouille.
- **ODV plus pratique** : « Modifier » rouvre les missions enregistrées du créneau, préremplies ; les vols de la frise
  mènent à leur créneau ; appareils déjà pris grisés ; la fenêtre ne saute plus pendant la saisie ; choix de la semaine.
- **Convoyage** : le convoyeur ne reçoit que son ordre de convoyage (sans le brief de la mission). Un pilote : une
  mission par tranche (matin, après-midi, soir).
- **Heures d'exercice avec unité** : `H+2mn`, `H-20mn`, `H+1h` (H, T ou M, une seule référence).
- **Prise en main** : lanceurs `lancer.cmd` / `lancer.sh` et page **Premier lancement** ; décor complet et design
  **Aqua** par défaut.
- **Designs** : galons argent (or au Centre), signets et enveloppes par design, nouveaux panneaux et frise d'Aqua.

### Actions à effectuer

1. **Recharger chaque page ouverte** (Ctrl+F5).
2. **Centre** : relire le dossier des missions dans le registre (« Relire le dossier ») avant d'affecter un exercice.
3. **Missions d'exercice** : écrire les décalages avec leur unité (`H-20mn`, `H+1h`) ; les anciens `H-20` restent lus
   en minutes. Les cartes d'exercice des équipages doivent être **enregistrées dans le dossier** depuis le Studio
   (« Enregistrer dans le dossier » coché et autorisé) pour être jointes aux plis.
4. **Développeurs, pages ouvertes en `file://`** : `sh tools/install_hooks.sh` une fois par clone, pour le numéro de
   commit en pied de page.

### Notes

- Le journal des gestes du pilote est tenu dans le navigateur ; le CR prérempli qui s'en servira est à venir.
- La position de l'appareil n'est pas suivie : un pli « au passage d'un point » sans heure estimée reste scellé
  jusqu'à ce que le pilote l'ouvre.
- Libellés encore en français seulement (plis, signet, matrice d'affectation) : traduction à venir.
- Chiffons (pistes jouées par un pilote) : dossier propre dans « Mes missions » à venir.

## 4.6.0 — 1ᵉʳ octobre 2026

### Synthèse

- **Les missions arrivent aux pilotes.** Le Centre affecte une mission (pilotes, appareils, horaire, astreinte,
  convoyage) depuis le registre ou un créneau de l'ODV ; le pilote la retrouve dans sa page **« Mes missions »**, signalée
  par un pli cacheté dans l'en-tête, avec ses disponibilités et ses appareils.
- **Un vrai dossier de mission.** Dans les designs à matières, la mission non lue arrive scellée : dossier ficelé et
  cacheté (Cabinet), enveloppe cachetée du ministère (Carnet de vol), porte-documents noué d'un ruban « URGENT » (Aqua),
  dossier zippé ficelé en croix (Durci). L'ouvrir brise le sceau ; le dossier s'ouvre en livre : on tourne les pages
  par le coin corné ou d'un clic, un signet mène à la dernière page, l'ordre porte l'en-tête de son époque.
- **Planning ODV** plus dense et plus lisible, déclarations des pilotes et missions probables.
- **Sous le capot** : échappement HTML commun, images des pages versionnées (plus d'ancienne image gardée en cache),
  ménage des images sources.

### Actions à effectuer

1. **Recharger chaque page ouverte** (Ctrl+F5) : nouvelles versions des scripts, des feuilles et des images.
2. **Pilotes** : renseigner son **trigramme DEFA** dans ☰ › Profil pilote, pour voir ses missions dans « Mes missions ».
3. **Centre** : le dossier des missions doit être autorisé (Paramètres › Sources et dossiers) pour enregistrer les
   affectations et le journal (`data/missions/`).
4. **Sous Brave** : serveur local seulement, et `brave://flags/#file-system-access-api` → Enabled (voir INSTALL).

### Notes

- Le dossier de mission en livre s'affiche à partir de 760 px de large ; en dessous, présentation ordinaire. Aqua n'a
  pas de signet, Standard n'a pas de dossier.
- `cabinet/1800` : panneaux sources gardés, à convertir.

## 4.5.0 — 1ᵉʳ octobre 2026

### Synthèse

- **CR FIRE / GAAR et HEMS / MEDEVAC sur le Mission Core** : les pages historiques sont remplacées, à la même adresse
  (favoris et liens inchangés), par les pages du socle commun — mêmes champs, mêmes outils que les autres familles
  (import, partage, reporting). Toutes les familles de CR partagent désormais le même socle.
- **Designs** : les styles sont rangés en couches CSS ; les designs l'emportent sans `!important`. Rendu inchangé
  (contrôlé au banc de non-régression sur toutes les pages, dans chaque design et chaque ton).
- **Outils à fond sombre** (Landing, planificateur, planning ODV, reporting des opérations) : une palette commune ;
  la Landing et le reporting des opérations changent de quelques nuances.
- **Choix d'un dossier impossible** : le message dit quoi faire (Brave : réglage à activer ; page en http hors
  localhost ; Firefox, Safari : Chrome ou Edge), en notification. Console plus propre sans dossier `data/`.
- Générateur : durée de l'opération en tailles (XS à XL) ; planificateur : noms d'appareil lisibles.

### Actions à effectuer

1. **Recharger chaque page ouverte** (Ctrl+F5) : nouvelles versions des scripts et des feuilles de style.
2. **Anciens registres FIRE / HEMS** (CSV des pages historiques) : ils ne sont plus lus d'office. Les importer une fois
   depuis la page de la famille : **« Importer l'ancien registre FIRE (CSV) »** / **« … HEMS (CSV) »**.
3. **Sous Brave** : pour choisir les dossiers (Paramètres › Sources et dossiers), ouvrir
   `brave://flags/#file-system-access-api`, passer « File System Access API » à **Enabled**, relancer Brave — ou
   utiliser Chrome / Edge.
4. Toujours servir la suite par un serveur local lancé **à la racine du dossier** (`python -m http.server 8000
   --bind 127.0.0.1`) et l'ouvrir par `http://127.0.0.1:8000/…`, pas en `file://`.

### Notes

- Sans le dépôt de données (`data/`), un seul 404 reste en console (`data/data_tree.js`) : il est voulu et sert à
  basculer sur les exemples.
- Toolkit : phase 3 en cours (187 renforts `:not(#imp)` encore utiles, traités au cas par cas). La page « Mes
  missions » est publiée en 4.6.0.

## 4.4.0 — 30 septembre 2026

### Synthèse

- **Nouvelle famille COMBAT** (lettre A) : combat aérien et entraînement chasse — BFM, ACM, DACT, interception.
  Compte rendu et reporting dédiés (engagements, tirs simulés, issue, knock-it-off) ; le générateur sait produire ces
  missions (zones d'entraînement, Rafale, Mirage 2000).
- **Identifiants de mission liés** : changer l'identifiant d'une mission d'opération propose une migration de toute
  l'opération (missions, organisation, participants, cartes, textes) ; refuser rétablit l'identifiant. Plus
  d'écrasement d'une mission par une autre pendant la saisie.
- **Enregistrement dans le dossier des missions** : chaque échec dit pourquoi (dossier non choisi, autorisation,
  écriture impossible, identifiant hors format) ; le studio cartographique affiche toujours son résultat.
- **Designs à matières** : boutons homogènes, feuille de registre commune (carte posée en papier punaisé), barres de
  progression et notifications dans la matière du design, bouton ☰ centré, textures des fenêtres du Mission Core.

### Actions à effectuer

1. **Recharger chaque page ouverte** (Ctrl+F5) : nouvelles versions des scripts et des feuilles de style.
2. **Dossier de travail déplacé hors de Synology** : dans
   **Paramètres › Maintenance › Sources et dossiers**, choisir de nouveau le **dossier des données** (`data/`) — les
   dossiers des missions, des CR et SIA en sont déduits. Garder `data/` sur l'appareil (pas de fichiers « en ligne
   seulement ») : sinon les lectures et enregistrements échouent.
3. **Missions reçues avec un identifiant sans lettre de famille** (ex. `BFM-001A`) : les ouvrir dans le générateur et
   accepter la migration proposée à l'enregistrement ; missions déjà rangées sur disque :
   `python tools/migrate_operation_ids.py BFM-001 A-001 --type COMBAT` (essai : `--dry-run`).
4. **Lot de missions du générateur abîmé avant cette version** (mission vidée, organisation sans ses missions) :
   recharger l'opération depuis le registre (fichiers du dossier), pas depuis le navigateur.

### Notes

- Toolkit : phase 2 terminée ; phase 3 (couches CSS, retrait des `!important`) commencée — le rendu peut encore
  légèrement bouger. Plan : [docs/REFACTORING_TOOLKIT.md](technique/REFACTORING_TOOLKIT.md).
- La punaise des cartes posées sur la feuille de Durci reprend celle de Cabinet (une punaise propre à Durci peut être
  fournie : `shared/deco/field/`).
- Durci en ton sombre : pas de carnet sous les tableaux de registre (bloc d'acier), comme Cabinet et Carnet de vol.
