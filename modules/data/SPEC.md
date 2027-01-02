# data — specification (final state)

The V3 module **Données** ("Data") of the Pilot application: the airline's administrator regenerates the published data
(aeronautical base, procedures, aircraft types, VAC reporting points) **without V2**: fetch, build, publish, purge, one
data set at a time or all of them, from one screen. Written on 28 October 2026 from
[`docs/technique/V3_DONNEES_REGENERATION.md`](../../docs/technique/V3_DONNEES_REGENERATION.md) (inventory of the 17
sources, the chains, the launcher's routes) and the user's answers of the same day (its § 5.1). This document describes
the **final state**; the order in which it is built is [ROADMAP.md](ROADMAP.md); what the module asks of the frame and of
aerodb is [INTEGRATION.md](INTEGRATION.md); why, [DECISIONS.md](DECISIONS.md).

**State (30 Oct 2026)**: the module lives in the Maintenance application (`/frame/?app=maintenance`). Delivered: the
read-only screen (cycle, coverage with « Ajouter un pays », States in three colours, four groups), and the **Base
aéronautique** group's four verbs Télécharger · Construire · Publier · Purger on the launcher's `base/*` verbs, cases
L1–L15. **In progress (V3 § 10.34, lot A1)**: the same four verbs for every other set (§ 5.5) and « Tout mettre à jour »
(§ 5.3), so that the V2 maintenance page can leave the Maintenance rail.

**As a prompt**: give this document, `INTEGRATION.md`, `frame/INTEGRATION.md` and `frame/aerodb/INTEGRATION.md`, and ask
for `modules/data/module.js` and its files. Every rule below is a requirement.

## 1. Purpose

- **Compiling is strictly separate from using** (user, 28 Oct 2026): the **builders** compile the raw sources, on the
  workstation, on the owner's order from this module; the **reader** (`frame/aerodb`) uses the compiled files on every
  device and never builds. The compiled JSON files live in the airline's **private data repository**, on the user's side:
  that is admitted (the raw sources are never published, only what is compiled from them, under the licences of § 10).
- **One module** (`modules/data/`, its levels in `meta.levels`: « Données » 3 (Full), Maintenance › Cartes 2, each chapter by `chapterShown`; `meta.level` is the lowest of the views), not a screen of the frame (ergonomics session, 28 Oct 2026). The
  frame is unchanged except for the services the module asks for (INTEGRATION § 1). **It is the heart of the « Maintenance »
  application, not a place of Pilot's rail** (user, 29 Oct: « pour éteindre la V2, il faut les paramétrages admin
  aéronautique sur la V3 […] c'est une appli Maintenance »): Données, administration settings and help, on the workstation
  with a launcher, opened by `/frame/?app=maintenance` and by the line « Maintenance » of Pilot's Settings › Administration
  (Full); until the frame's named applications exist, the module is reached by `#data`, where that line leads.
- **The data are common, the coverage is personal** (user, 28 Oct): every zone published in the data repository can be put
  in a workstation's coverage; what one administrator publishes is everyone's data; the screen shows, for each data set,
  the gap between this workstation and the published repository.
- **Personal-licence data enter the published base only on an explicit declaration** (user, 28 Oct, amended 29 Oct):
  X-Plane, Navigraph, Little Navmap data (and the sources under a personal-use licence: ENAIRE, NATS) are a local fallback by
  default; they enter the base published in the **private** data repository only when the owner ticks their source, with
  the line « À cocher seulement si le dépôt de données n'est utilisé que par vous (données X-Plane, usage personnel) » ×4
  beside the box. Never by default; no blocking and no record of the declaration beyond the box (§ 4.4).
- **Who may publish is decided by the repository**: the git credentials of the workstation, or the device's GitHub token
  without a launcher (user: « droits du poste »). The screen adds no right of its own; `ctx.level` shapes what is offered,
  it is not a right.
- **Données assumes level 3; any other mounting must guard « Publier » again** (SOG-0877, closed without object, 9 Dec 2026): the module sits in the Maintenance application, whose floor is the Full level (`level = Math.max(deviceLevel, APP.level)`, frame/app.js), so `ctx.level` is always 3 here and nothing below it can reach the step « Publier » of the aircraft set (`aircraft/publish`, which writes for every pilot; V2 reserved it to Expert). Mounted anywhere else, the step must be drawn at level 3 only, the state line of the group staying read at every level.
- **Not operational**: every published data set is for flight simulation; the EAD row (§ 4.3) says so on its line.

## 2. Vocabulary (French first; texts `[fr, en, de, es]` through `ctx.t`)

| French | English | German | Spanish | Meaning |
|---|---|---|---|---|
| **Couverture** | Coverage | Abdeckung | Cobertura | the countries and regions the airline publishes that this workstation maintains; a personal list kept on the device |
| **Jeux de données** | Data sets | Datensätze | Conjuntos de datos | the sources (one row each) |
| **Télécharger** | Download | Herunterladen | Descargar | bring the source into the workstation's cache |
| **Construire** | Build | Erstellen | Construir | run the builder on the cache, outputs written locally |
| **Publier** | Publish | Veröffentlichen | Publicar | send the outputs to the data repository (11 Nov 2026, SOG-0229, the user: « oui »: « Publier » leaves the current view, **the construction publishes**; the gesture stays on screen until the refonte lot that does it) |
| **Purger** | Purge | Bereinigen | Purgar | remove what is superseded (cycles beyond the three kept, caches); never a procedure read by hand, EAD or OCR |
| **Mettre à jour** | Update | Aktualisieren | Actualizar | the four in a row for one data set |
| **Tout mettre à jour** | Update all | Alle aktualisieren | Actualizar todo | « Mettre à jour » for every data set of the coverage, in order (§ 5.3) |
| **Relire** | Read again | Erneut lesen | Volver a leer | read one aerodrome's procedures again (EAD, OCR or by hand), one aerodrome per gesture (§ 4.3) |
| **Retirer** | Remove | Entfernen | Quitar | the owner's explicit removal of one aerodrome read by hand, EAD or OCR (§ 4.2), asked once; never part of Purger |
| **Périmé** | Outdated | Veraltet | Caducado | the state of a procedure read by hand, EAD or OCR whose cycle is no longer in force: still read, never removed (§ 6.2) |

One verb per button, never two words of action on one button. Four groups: **Base aéronautique** (Aeronautical base,
Luftfahrtdatenbank, Base aeronáutica), **Procédures** (Procedures, Verfahren, Procedimientos), **Appareils** (Aircraft,
Luftfahrzeuge, Aeronaves), **Météo** (Weather, Wetter, Meteorología). French typography (U+202F before « : ; ! ? »), as
everywhere.

## 3. The screen

*Rewritten on 13 Nov 2026 (SOG-0229, lot 4) from what the screen is since the redesign SOG-0262, validated by the user on 13 Nov:
the validated mockup [`maquette/`](maquette/LISEZMOI.md) is its visual contract, the fiche SOG-0262 its content. What the earlier
versions of this section said (the flat « Couverture » list with checkboxes, « Seulement les périmés », « Tout désélectionner »,
the selection line, one panel of four verbs per group, the EAD line) is gone from the screen; §§ 5.1, 5.5, 5.8, 5.10 and 5.11 keep
the description of the logic those gestures stand on, with a reading note.*

A non-fixed module (it scrolls like a page), `meta.title` « Données ». On a wide screen (the module's own width ≥ 900 px, a container
query, so the frame's icon rail is accounted for) the screen has two columns: the page on the left, the **sheet of a country** as a
sticky card on the right; under that width the sheet is full screen (« ← Retour »). From top to bottom:

1. **Head** (`[data-data-head]`): the AIRAC cycle in force with its dates and « prochain cycle dans n jours », the runner (« Lanceur de ce
   poste » or the read-only notice), the cycle title with its bar (« Cycle AIRAC 2611 : n faits sur m »: the sources of the cycle that
   are done, read from `base/cycle`), **the state sentence** (« Votre base : 76 zones à jour · 3 zones à reconstruire · 5 zones attendent la
   coche d'usage personnel »: each count a link that unfolds its countries on the spot), and **the one button « Tout mettre à jour (n) »**
   (§ 5.3) with the sentence that says what it will do and what it leaves to the user; « Seulement la base (n) » limits it to the base. The
   end-of-cycle notice (§ 6.3) when it applies. **With no base at all** (`AeroDB.baseAbsent()`, the same sentence and gesture as Fuel and the Map; cases K1734, K1735) the head is that sentence, and on a workstation with the launcher one button, « Construire une base », then the choice of the country, whose sheet carries the gestures (`#data?base=build` arrives there). From the gesture to the state read after it, the head says « Construction en cours… ». After the first build of the page, « Base construite. » and « Préparer un vol » (`?app=pilot#fuel`, loaded anew: the base is read there, nothing to say about it). On the sheet of a zone never built the button is « Construire ce pays », « Mettre à jour ce pays » afterwards.
2. **The map** (« La carte »): the country outlines on three states (green up to date, amber to do, red failed) plus « non défini » (grey: not
   one of the defined countries) and a hatch where procedures exist; framed on the defined countries, or on the open group; wheel zoom
   (no Ctrl needed, it gives the wheel back to the page at the end of the zoom), drag, two-finger pan and pinch; « Voir le monde entier »,
   « Recentrer sur mes pays définis », « + » / « − »; a tap opens the sheet of the country; **Shift + click** or Shift + drag a rectangle
   (two fingers held half a second on a phone) picks several countries, outlined in the blue of the open group, and a banner offers
   « Ajouter ces pays (n) » / « Mettre à jour (n) » / « Annuler » (§ 5.8).
3. **« À faire ce mois-ci · n »**: a framed fold, closed: one line per source not done this cycle (the regime: taken by the launcher / by hand /
   computed here; the three ticks put by the tool alone — downloaded · built · published — with the date or the reason in words), each leading
   to the sheet of its country; the done ones folded, those unavailable at their publisher apart and not counted.
4. **« Paquets de pays (n) »**: the country groups (regions and themes) as a two-column grid, those with something to do first, those with no
   defined country faded and last; one summary line each (« 12 sur 14 à jour · 2 à faire »); one group opens at a time, its States are
   **one line each** (SOG-0918, 11 Dec 2026: « Suède · LFV · paquet à déposer »; the line IS the fold: the text of the feeding and, for a defined State, the link to its sheet; a State with an official reader but no published data is there, grey, « pas dans vos pays »; one door « Ajouter ou retirer des pays » at the end opens the packs fold), its borders turn blue on the map and the map frames it; the group's « Mettre à jour » acts on its defined countries only. A region with no defined State but with official readers is drawn too; the header counts both (« 1 pays défini · 4 lecteurs officiels »).
5. **The sheet of a country** (right column or full screen): its state, its build date, **what it waits for** in words (no « Raison non
   reconnue »: every launcher code has its text, an unknown code is said with its code), the thread of the last operation of THIS country
   (read from `base/last`, it survives a reload: what was taken, downloaded, built, and why it stays not up to date), per source **the page to
   take the file from** (SOG-0835: ONE line `[data-source-page]` per block, the second under the name and the regime, for every regime and every state,
   a failed taking included: « Ouvrez la page de la source » and, when the catalogue has one that differs, « (si ce lien ne répond plus : la page d'accueil du site) »;
   the address is `steps.page.url` of the catalogue, else the `url` of the source and the sentence is « Ouvrez la page d'accueil du site »; https only, a new tab,
   `noopener noreferrer`, the title « Ouvrir {source} dans un nouvel onglet »; no address in https, no line; never an address of the launcher, of `data/` or of a page;
   the card of a failed taking has no link of its own and « Où : … » keeps one only when the file has its own, so an address is said once per block; nothing in « Ce que fait ce bouton »; case L242),
   the three ticks, and the gestures where one acts: **« Mettre à jour ce pays »** (pick up, download, read with the EAD — one connection for that country — when it has documents to read (SOG-0824), build; in place, no question;
   a gesture that cannot succeed is not offered: a failed attempt of the cycle is said « non lu » with its reason, the button off
   when nothing else is left; a suspension is said once, under the button, the thread keeping the outcome alone. Stamps of the
   workstation written before SOG-0824 carry no outcome and still read « already » until the next cycle: inherited, accepted),
   « Prendre le fichier téléchargé » / « Choisir un autre fichier… » for a hand-taken source (the DIRCAM zip is read in the page: only the
   useful member is sent), « Ajouter ce pays » / « Retirer ce pays ». A source unavailable at its publisher is set apart.
6. **« Publier la base »**: the plan first (`base/publish` with `dry`), one question, then the send; « Rien à publier » is said with the reason.
7. **Four closed folds** under it (the VFR circuits fold, SOG-0253, is gone: no extractor any more): « Cycle suivant (2612) » (what Downloads already holds for the next cycle, what is still to fetch by hand,
   what the workstation takes by itself once in force), « Quand ça change » (X-Plane, Little Navmap, openAIP, GeoNames, MORA, and the NAT tracks as
   information only: their validity and where they are read, SOG-0352 — their last date and, where the screen has it, the gesture), « Vu par le poste, non lu par la suite » (files in Downloads the suite does not read,
   with the reason) and **« Registre français des aéronefs »** (the place to deposit the DGAC registrations file, SOG-0315; `#data?registry=1`
   opens it); then **the card of the box « Je certifie… »** (SOG-0834: the personal-licence sources the ticked countries offer and ONE box, `[data-personal-card]`,
   a card of its own, never folded, hidden while no ticked country offers such a source) and, right under it, **« Pays définis »** (the packs). The line « Attendent la coche d'usage personnel »
   under the state sentence has ONE link « Aller à la coche » (`[data-names-go]`, `zone-certify`, the box takes the focus), on its own line right under the paragraph of the names, in both states of the button and at both widths — never inside that paragraph, never again under the button (off, it says its cause alone); the same link ends the line of every country that waits and every sentence
   of the sheet that says the wait (`waitsTick`).
8. **The other sets**, one closed line each with its state in words (« Procédures · à jour », « Aéronefs · 1 à faire », points VFR, météo,
   sources; the state of procedures, VFR points and aircraft is the launcher's own, from `proc/status`, `vfr/status`, `aircraft/status`: « up to date » = published for the cycle in force, SOG-0119): unfolded, the line keeps its own « Mettre à jour » and the set's panel (the four verbs of § 5.1 survive there and in the folded
   « Détail » of the base, for the cases where one verb alone is wanted). Nothing is unfolded by default.
9. **« Détail de la base »** (SOG-0229, lot 4): ONE closed fold, the foot of the screen, that holds what is read and not done: « Couverture par
   pays » (§ 5.11), the data inventory (§ 12) and the journal (the last 50 operations, time UTC with Z, each unfolding to its log).

**Out of this screen** (the user, 11 Nov 2026, SOG-0229 questionnaire: « oui »): the EAD line and « Lire un terrain / Relire / Retirer » (§ 4.3),
and « Publier » as a gesture of the current view of a build (the build publishes; « Publier la base » is the plan-then-send of item 6).

**The six rules of the screen** (the proposal of SOG-0229, accepted by the user's validation of 13 Nov 2026):

1. **A failure never stops the others**: the summary lists each failure with its reason and « Réessayer » (case L18).
2. **A state is said once**: the map and the lists reflect it, they do not say it again in words (the sentence, the sheet and the map agree by
   construction: one read of `base/status`, one tone per zone).
3. **Every number leads to what it counts**, on the spot (the counts of the sentence unfold their countries; « n faits sur m » leads to the lines).
4. **Nothing is grey without its reason written next to it** (§ 6.5).
5. **A zone with no state is counted** (« n sans état : relire »), never hidden, never painted as a fact.
6. **What the launcher cannot do alone always has the same card**: why, where, what, « Choisir le fichier… » (the sheet's source card; the
   SOG-0245 card for « une autre opération est en cours »).

Other rules:

- **One operation at a time** on the workstation (`serial()` lane in the page, the launcher refuses a second with `running`): a running
  operation shows its bar, its step and « Arrêter »; the busy card (which one, since when, « Voir » · « Arrêter » · « Libérer ») is shown
  wherever the refusal happened. **A stop says before the gesture what it does with the work** (SOG-0843, the ergonomist's condition of 9 Dec 2026): while
  « Construire » the procedures ends with the chart index of the workstation, the job says `phase: 'charts'` and both the running bar and the
  busy card write under « Arrêter »: « Arrêter maintenant : les cartes déjà lues sont gardées ; « Reprendre la lecture » continuera où elle s’est
  arrêtée. Les procédures restent construites. » (the ergonomist's words of 9 Dec 2026, the day « Reprendre la lecture » exists, narrow no-break spaces included) (since the lot after train 1 the reads are kept, case K1554; French only, `chartsStop`, debt SOG-0680; cases K1547,
  K1548, K1563). Its counts are then in charts (`unit: 'charts'`), on the progress line only: the step names the phase with no number (case K1555).
- **The line « Cartes du poste »** (SOG-0843, the ergonomist's « bon » of 9 Dec 2026 with five tweaks; `charts.js`; cases K1562, K1563). Under the States of the Procédures
  panel, before its three buttons, ONE line says the state of the charts of this workstation, read by `AeroDB.chartsLocal()` (the launcher compares the charts on the disk
  with what it read, no PDF read) at the opening of the panel and after a read of the charts or a build of the procedures; only when the launcher says `base/charts`:
  « Cartes du poste : pas encore téléchargées. » (nothing on the disk, no button); « … pas encore lues. La première lecture est longue : vous pouvez l’arrêter et la
  reprendre. » + « Lire les cartes »; « … 6 lues sur 10, lecture arrêtée. » + « Reprendre la lecture »; all read: « … 10 cartes lues, dont 3 calées, cycle 2612. »
  (« dont aucune calée » for none, « 1 carte lue » for one), « cycle 2611 (périmées). » when the oldest cycle on the disk is older than the cycle in force, no button.
  Read in part with no stop (charts came since): what is left, without guessing why, « … 6 lues sur 10, 4 à lire. » (« 1 à lire ») + « Lire les cartes ». The button
  sits under the line, aligned left like the line and the three buttons, with the same gap above the three buttons as a line without a button (it is not a fourth of
  the group), grey while any operation runs; it starts `base/charts-build` with no argument, followed like the other
  operations (its running bar in the Procédures panel, counted in charts, « Arrêter » and the sentence under it); its end rewrites the line, a failure seen live is a
  notification. The line of a held aerodrome on the Procédures map adds « · cartes pas encore lues » when the charts of that aerodrome are on the disk and not read
  (`aerodromes` of the same state, no other read; nothing when they are read; case K1564). French only (`chartsLine`, debt SOG-0680), except the names of the two buttons, « Lire les cartes » and « Reprendre la lecture », in four languages (button names of a translated screen; the sentence under « Arrêter » that names « Reprendre la lecture » stays French; case L62); typographic apostrophes.
- **The line « Tracés relus »** (SOG-0889 (b), the ergonomist's « bon » of 10 Dec 2026 on mock-up v2; `charts.js` `reviewHtml`, texts `chartsReview` ×4; cases K1613, K1614, L286). Inside the block of « Cartes du poste », under it, read with
  its state by `AeroDB.chartsReview()` (`base/charts { action: 'review' }`, read only, `tools/aero_traces.py review_state`): « Tracés relus : 9 terrains · 2 à relire, leur VAC a changé · 1 pas encore relu. » — three counts that exclude each
  other (the worst state of an aerodrome wins: to review again, then not yet reviewed, then reviewed), each written only when it is not zero, « aucun » for no reviewed aerodrome, « Tracés relus : 12 terrains. » when all is up to date; only
  « à relire » is in the warning tint (`f-warn`). **Counts**: from the census that `base/charts-build` writes into `traces.json` (for each aerodrome of the author's batch whose base file names a VAC or a VACH with a hash: reviewed or not, the
  hash he saw, the date of his file) against the CURRENT pages of the chart file of the same genre: « à relire » = a reviewed chart whose hash is not any hash of a current page of its genre (a workstation with no page of that genre says nothing,
  never « à relire »); « pas encore relu » = a chart of the aerodrome that is not reviewed (the VAC reviewed and the VACH not: not yet). **A consequence, not a defect**: the Map may draw the reviewed trace of the VAC of an aerodrome that Données still counts « pas encore relu », because its VACH is still to do (the Map draws per chart, Données counts per aerodrome). **Link**: « Vérification des cartes » (the short name of the menu, no menu path in the sentence) stuck
  under the line (same paragraph, a line break, no paragraph margin), drawn when this workstation holds a batch (the door of the author's tool, not an action button: the ergonomist, 10 Dec; the tool's home is here, Données › Procédures; WITHOUT a batch it is not drawn, 21 Dec 2026: see DECISIONS), opening the workbench (`__setup/chart-review/?icao=…&lang=…`, resolved from the page like the
  menu's) on the first one to review again, else the first not yet reviewed. **The why**: when the author's index is not the one the last build saw, « · 2 relus depuis la dernière lecture des cartes » (the aerodromes reviewed in a base file
  saved since, at most 300 files read) or, with no number, « · relecture plus récente que la dernière lecture des cartes » (never « récente » alone); then « Lire les cartes » under the line, never a second one when the line of the charts
  already carries its button. A batch is there and nothing of it is counted: « Tracés relus : aucun sur ce poste. Ils viennent de votre relecture. » + the link (the sentence no longer names the page). NO batch on this workstation (`present` false, or no file built), no launcher, or the launcher cannot say: no line, no sentence and no link at all (the ergonomist, 21 Dec 2026).
- **Idempotent**: downloading what is current downloads nothing, building unchanged inputs rewrites nothing, publishing an unchanged tree makes no
  commit; the result says « rien de nouveau ».
- **Plan before change**: « Tout mettre à jour » shows ONE plan (the AIRAC cycle, what will be touched, the size) and asks once; « Publier la base »
  and « Purger » show theirs; nothing is sent or removed without that answer.
- **Notifications** (`ctx.notify`) at the end of each verb and of « Tout mettre à jour »; none at the start; errors say what to do, the technical
  text is in the journal. The notices of the launcher (`notices[]`, e.g. « zone sans points ni voies ») are information on the sheet: never a state,
  never a colour, never counted as a defect.
- 390 px: no horizontal scroll; 1280 px: the two columns. Help: `modules/data/help/<lang>.md`, anchors `data-…`; `ctx.helpAnchor` follows the open group.

## 4. Data sets and their chains

### 4.1 Base aéronautique (one row per source feeding the zones of the coverage)

The base is built **per zone**, from all the sources of that zone together (`sia/base/<zone>/<cycle>/<kind>.json`, the
manifest `sia/base/index.json`). A source row's **Construire** and **Publier** act on every zone of the coverage that the
source feeds (a zone needs all its sources' caches; a missing one is said, not guessed). The rows shown are those of the
sources that feed at least one zone of the coverage.

| Data set (row) | Télécharger | Construire | Notes |
|---|---|---|---|
| SIA France (XML SIA + AIXM 4.5) | ◐ open the SIA product page of the cycle, then pick up `export_xml_bd_SIA_<date>*.zip` from Downloads (launcher) or a file picker | ● | the order is a human gesture (account, licence); its outlines feed the priority rule of every other zone: built first |
| Villes (GeoNames) | ● launcher (`tools/update_cities_geonames.py`) | ● with each zone | `cities`, `cities_major.json`; a status (edition, date) like the others |
| MORA | ○ computed | ● needs the zone's obstacles and the terrain tiles | `mora` kind, `sia/mora.csv` |
| DIRCAM ENR 5.7 (ravitaillement) | ◐ the PDF, picked | ● | `meta.aarXml` |
| openAIP, ENAIRE, FAA ADDS, UK Mil AIP, NAV CANADA DAH | ● launcher (`aero-fetch` providers) | ● | per zone |
| NATS UK | ◐ pick up `EG_*_DS_*_XML.zip` | ● | zone `gb` |
| Points VFR des cartes VAC | ◐ the VAC PDFs (folder pointed once, or picked) | ● Python + pypdf; publish `sia/vfr/` | the importer matches the base's `vrp.json`: after the fr base (France only) |

● the button does it all; ◐ one gesture of the user is part of it; ○ no such step. A step that needs the user says *what
to do* with one link and one gesture, never a command.

### 4.2 Procédures

| Data set | Télécharger | Construire | Publier | Notes |
|---|---|---|---|---|
| eAIP France (SIA) | ● address derived from the cycle; « rien à télécharger encore » until the source publishes the cycle | ● Python + pypdf; places the en-route fixes from the base of the same cycle | ● `proc/<cycle>/` | needs the fr base of the cycle |
| FAA CIFP | ● file name derived from the cycle | ● Python standard library | ● | independent of the base |
| Navigraph / X-Plane (local) | ◐ the simulator's folder, chosen once | ● local only | ✕ never | SID / STAR where no other source has them; « local, jamais publié » on the row |
| Terrains lus (EAD, OCR, à la main) | — | ● one aerodrome per gesture (§ 4.3), installed by `tools/proc_manual.py` | ● | sources `ead-basic` and `manual` (`how`: `ocr`, `hand`); the row's detail lists the aerodromes, each with its cycle and « Relire »; **never purged, never lost at a change of cycle** |

**Procedures read by hand, EAD or OCR** (user, 28 Oct 2026: they cost a human gesture and computation). They live in
`proc/manual/<ICAO>.json` and `proc/manual/index.json`, **outside the cycle folders**, each procedure with its cycle of origin (`source.cycle`) and its source (`ead-basic` | `manual`, `how`: `ocr` | `hand`) (aerodb SPEC § 5 quinquies). They are **never** in the
Purger's scope, never removed nor lost when the cycle changes: the reader merges `proc/<cycle in force>/`, `proc/manual/`
and `proc-seen/`, and serves an outdated procedure as it is with `outdated: true` (at equal status the one not outdated
wins). The screen lists them **« Périmé »** as soon as their cycle of origin is no longer in force, each aerodrome with
**« Relire »** (one aerodrome per gesture: the EAD line, or the OCR or manual reading again). **Only an explicit removal by
the owner** takes one away: « Retirer » in the aerodrome's detail, asked once (`ctx.ask`), then published like any change;
never part of « Purger » nor of « Tout mettre à jour ». A file built by a cycle's builder (eAIP, CIFP) goes to
`proc/<cycle>/` and never touches `proc/manual/`.

### 4.3 « Lire un terrain depuis EAD » (Procédures, one line)

> **11 Nov 2026 (SOG-0229, the user: « oui »)**: this section, « Relire » and « Retirer » leave the specs of the Données screen (see § 3 item 6). Kept below as the description of what the code still does until the refonte lot moves it.

- A field for **one ICAO code** and the button « Lire un terrain »: one aerodrome per call, an explicit gesture, never a
  list, never scheduled (decision of the data owner of the day, `frame/aerodb/EAD_BASIC.md`).
- The line says, always visible: « EAD Basic : non opérationnel, pour la simulation ; un terrain à la fois ».
- The launcher logs in with the owner's EAD Basic credentials, given once to the launcher in Settings' keys panel
  (Administration, launcher only, never synchronised) and kept in its secrets store (never read back by a page, never in a
  repository or a log), searches the aerodrome's **Charts** documents (`AD_2_<ICAO>_…`, the first page of results only,
  15 rows), downloads them into the workstation's local cache only, reads the coding tables with the known layouts (pypdf,
  OCR for drawn pages), and installs the result through `tools/proc_manual.py` (status `check`, source `ead-basic`, the
  State's notice: not operational); then the result: procedures read, pages not understood (listed, never guessed).
- **« Remplacer ou fusionner »**: when the aerodrome already has a file from another source, `proc_manual` refuses without
  `--replace`; the screen asks once (`ctx.ask`): replace that file, or merge (keep the other source's procedures, add the
  ones read). Publishing is the Procédures group's « Publier ».
- Grey with its reason when there is no launcher, no EAD credentials, « OCR manque » for a State whose pages are drawn, or
  « Mise en page inconnue pour cet État » (the EAD outcome per State is data of the catalogue, `eadStates`).

### 4.4 Appareils, Météo

| Group | Data set | Chain | Notes |
|---|---|---|---|
| Appareils | Types et performances | ● all four, by the launcher (`AircraftDB/`) | Python, pypdf for the Doc 8643 PDFs |
| Météo | Météo mondiale (GFS) | status only: the cycle of the last run from the site | built and published with the site; no button |
| Météo | Pistes NAT du jour | status only: the time of the message from the site | read on the site (user, 28 Oct), not in the base: no rebuild for them |

**X-Plane / Navigraph / Little Navmap** inputs (and the sources under a personal-use licence) enter a published file only
when the owner has ticked their source for the zone, beside the line « À cocher seulement si le dépôt de données n'est
utilisé que par vous (données X-Plane, usage personnel) » ×4; unticked (the default), a published zone's build drops them,
and a workstation may still build them for itself (« local, jamais publié »), into its local cache only.

### 4.5 Order and dependencies

fr base (its outlines feed the priority rule) → other zones → MORA → eAIP (needs the base of the same cycle) → VAC points
(need `vrp.json`) → aircraft (independent) → CIFP (independent) → **one** publication for everything (one commit).

« Tout mettre à jour » (§ 5.3) runs the sets in this order: base → aircraft → procedures → VFR points (the aircraft are independent and short, so
they come before the long procedure reads; the VFR points still follow the base).

## 5. Verbs

### 5.1 The four verbs

> **Reading note (13 Nov 2026, SOG-0229):** the four verbs are the launcher's and the model's; the screen's gesture is « Mettre à jour » (§ 3). The verbs stay as buttons of the folded « Détail » of the base and of each other set's panel.

| Verb | Does | Result |
|---|---|---|
| **Télécharger** | brings the source into the workstation's cache: a download by the launcher, or the pick-up of a file the user obtained (Downloads folder, file picker); the expected name is checked and the cycle read from it, a wrong file is refused | files, size, date, « inchangé » |
| **Construire** | runs the builder on the cache, on the launcher, one process per zone (§ 5.4), writes the outputs locally (never a partial output); X-Plane / Navigraph inputs dropped for what will be published | counts, warnings (rows not read), duration, per zone |
| **Publier** | plan, one question, then sends the outputs to the data repository under the device's trigram (commit author) | files changed, « rien à envoyer » |
| **Purger** | plan, one question, then removes what is superseded: base and cycle-built `proc/` cycles beyond the three kept (§ 6.1), never a procedure read by hand, EAD or OCR (§ 4.2), caches of earlier cycles, this workstation's cache of countries no longer in its coverage (never a published zone: another workstation may maintain it), stray files | files and MB freed |

### 5.2 « Mettre à jour » (one data set)

Télécharger → Construire → Publier → Purger for that set, skipping a step with nothing to do; it stops at a step that
waits for the user (a file to pick) and says so. One plan question for Publier and Purger together.

### 5.3 « Tout mettre à jour »

Every data set of the coverage, in the order of § 4.5, the publications grouped into one; a set waiting for the user is
skipped and listed at the end (« 2 jeux attendent votre geste »). It is V2's « Activer » and « Tout récupérer et
recalculer », with the publication and the purge added, its builds run in parallel by zone (§ 5.4).

Rules (V3 § 10.34, 30 Oct 2026):
- **A plan first, one question**: the sets that will run, in order, with what each will change (zones, States, types,
  the AIRAC cycle of what is built), the sizes known (downloads, outputs) and the files a purge would leave; « Tout mettre
  à jour » runs only after the answer.
- **Downloads and builds in the published order** (§ 4.5), each set with its own verbs (§ 5.5), one operation at a time,
  the running set and step shown, « Arrêter » for the whole chain.
- **The sets are independent** (SOG-0239, the user: « on continue »): a failure stops the steps of that set only (no build
  without its download), never the others, like « Mettre à jour » on zones. Only « Arrêter » or a set waiting for the
  user (a file to pick) stops the whole chain, said as such. What was built before a failure stays committed on the
  workstation.
- **The end summary lists the failures**, each with its reason and « Réessayer »: that set alone is run again (download
  then build, then the publication); the other sets keep their result.
- **One Publier at the end** (the frame's gesture sync, INTEGRATION § 1.3), as soon as one set succeeded: what failed adds
  nothing to publish (a partial build may have committed part of its files, those go too); no set succeeded → nothing is
  published. No purge in the chain (Purger stays its own gesture, plan first).
- Journal: one entry for the chain, `{ set: 'all', verb: 'update', items: [{ set, result }], result }`, written as a marker
  (`result: 'running'`) at the start and replaced at the end; a marker found without its end at the opening is said
  « chaîne interrompue par le rechargement » (the chain itself does not survive a reload, its running job does). The sets'
  own entries are not written during the chain.

> **Reading again after an operation** (SOG-0072): the real end of a build, download, purge, sheets publication, publication and of the chain calls `load(true)`: `ctx.aerodb.refresh()` (aerodb keeps its list of published zones until told), then the openings' reads. Case L31.

### 5.5 The same four verbs for every set (V3 § 10.34, lot A1)

> **Reading note (13 Nov 2026, SOG-0229):** the panel is now the unfolded content of the set's one folded line (§ 3 item 8); « Tout mettre à jour » is the header button, with one question and one publication.

Every group has the panel the Base aéronautique has (§ 3, rule « In the Base aéronautique group… »): **one choice of
items** (zones for the base, States for the procedures, the cycle for the VAC points, types for the aircraft, the
sheets for the company's published sheets), then **Télécharger · Construire · Purger**, then **Publier** (the one gesture
sync of the frame, shared by every group: it sends whatever is committed). The same rules for all: one operation at a
time whatever its set and verb, found again at the opening; the journal; Purger runs dry first and asks once with its
plan; **nothing committed by Télécharger or Purger** (the raw sources are never published, 0d2f031d3); Construire
commits its outputs on the workstation (the launcher's `commit_outputs`); a grey button says its reason once.

| Group | Items | Télécharger | Construire | Purger | Today in V2 |
|---|---|---|---|---|---|
| Base aéronautique | zones | `base/fetch`, and `base/pickup` for the files to drop by hand (the SIA France zip, the NATS zip: taken from Downloads, dry run and one question first, raw sources never committed, never in « Tout mettre à jour »; the real run names the zip shown in the plan per source, `zips: { <source>: { name, size } }`, and a file changed since the plan is refused for that source, « Relancer le plan », 79aaed096; a zip whose name breaks the launcher's rule (letters, digits, `. _ -`, 150 characters) is shown but never taken, « nom de fichier à renommer ») | `base/build` | `base/purge` | delivered |
| Procédures | the States with a bulk source only: LF (the SIA's eAIP) and K (the FAA's CIFP); an EAD Basic State is never fetched in bulk (`frame/aerodb/EAD_BASIC.md` § 1: one aerodrome at a time, « Relire » in Fuel or on the Map); the line about EAD Basic under the panel (`data-ead-note`) is written only when a ticked State is read through EAD Basic (reason `ead` in coverageByState()), and names it — none for France and the United States (case L253) | `proc/fetch` | `proc/build` | `proc/purge` | per aerodrome only (`proc/eaip-fetch`, `proc/ead-fetch`) |
| Points VFR des cartes VAC | the cycle in force (France); Purger clears the cached charts of every cycle | `vfr/fetch` | `vfr/build` | `vfr/purge` | `/__setup/vfr-import` (a compiled file picked in the page) |
| Appareils (types et performances) | ICAO types (the fleet's by default) | `aircraft/fetch` | `aircraft/build` | `aircraft/purge` | `/__setup/aircraft-db` |
| Fiches publiées de la compagnie | the sheets | — | `aircraft/publish` (plan, then the copy) | — | `/__setup/aircraft-publish` |

The launcher's verbs are asked of their owners (V3 Frame: `tools/launch.py`, `tools/regen/`; aerodb: `tools/regen/proc.py`),
each with the base's contract: `regen/job { set, verb, args: { <items> } }`, a view with `<items>` at its root (state,
done / total, error code), a result with what changed, failed, and a reason; `dry: true` for a purge; Télécharger and
Purger never commit. A verb not yet on the launcher: its button grey, « Le lanceur de ce poste ne connaît pas encore
cette opération » — the module reads `GET regen/verbs` once at the opening (`{ verbs: ['base/build', …] }`, frame d8919b0e6);
no answer means an older launcher with `base/*` only. The aircraft verbs follow their launcher (d8919b0e6): the view's items
are three steps (types, apd, simbrief), `aircraft/build` commits nothing (AircraftDB/ is not versioned; with no data repository it also lays the base in data/AircraftDB/, the only place the application reads, case K1739; a built base with no type ends as `no-types` and says what to do, case K1740), the company's sheets
reach the data repository by `aircraft/publish` (dry by default, the trigram required). **The V2 maintenance page link leaves the Maintenance rail when every row of this table has its four
verbs.**

**The map of the zones** (Base and Procédures panels; redone 31 Oct after the user's phone test: « je m'attendais à une carte
scrollable avec tous les éléments fonctionnels de la carte en V2 ; c'était efficace » — the SVG of 30 Oct was a stamp, the
United States a rectangle, the islands dots).
- **The shared map base**, never a copy: `modules/maps/lib/map_base.js` (maps INTEGRATION § 7), as the Map and the Weather use
  it. MapLibre loaded on demand (`loadMapLibre`, `startTiles`, `styleFor` by the design's tone, `mapSize` on every size
  change), the same base; the zones drawn from `ctx.aerodb.zoneOutlines()`. It pans and zooms with the finger like the Map.
- **Each zone a filled polygon** in the tint of its state (the design's tokens, never the colour alone: its name and its state
  in words beside it, in the one-line legend and in the list), a thick outline when ticked, dashed and said « contour
  approximatif » while aerodb has only its frame (no ring, or a ring equal to its box: known from the data, never from an id).
  The word stays defined; on 31 Oct it applies to no zone (AeroDB checked: every zone has its real rings).
- **A tap on a zone ticks or unticks it**: the same selection as the list, one writer, the module's state (unchanged); a drag
  or a pinch ticks nothing. **A country outside the coverage is drawn too** (SOG-0070: every zone `zones()` knows and whose outline is known, grey
  « not in the coverage ») and a tap on it **adds it** to the coverage, ticked, exactly like « Ajouter un pays » (`addZone`, handed to the map by
  `S.addZone`: the map file cannot import the screen's); a tap on a country of the coverage only ticks or unticks it, never a purge. The first view and
  « Recentrer » frame the countries of the coverage, not the world the known ones draw. Case L30. The polygons tappable by id come from the base (asked of the Map's owner when missing, never
  rewritten here).
- **The first view frames every zone of the panel**; « Recentrer » brings it back after the pilot moved. The frame is the base's:
  `zonesLayer.fit()` without bounds, which reads each zone's **main ring** (the largest: metropolitan France, the 48 States) and
  unites them, never aerodb's boxes: one rule, in one place, nothing of it rewritten here. The rings drawn are aerodb's `framed`
  (shifted by ±360° into the zone's `box`, aerodb fed1c6f4a), else its `rings`; `unwrapRing` still reads each drawn ring in one
  piece (a no-op on framed rings). The other rings (the islands, Alaska, overseas France) stay drawn and tappable, reached by
  panning.
- **Size**: about 45 % of the view's height on a phone; at 1280, the map in its own column beside the list.
- **The one-line legend stays; the list stays under the map** and is the fallback: no map when the base does not come
  (MapLibre or the tiles missing, offline without them in the cache) or the outlines are missing; then the list alone. The
  map is shown as soon as the base loads: no size rule (the 44 px rule of the SVG is gone), a zone small at the first view
  (Gibraltar) is touched after a pinch, and the list is always there.
- **The aerodromes held** (the Procédures panel, user, 1 Nov 2026: « on ne voit pas les terrains déjà téléchargés ? »). Each State line says its
  aerodromes held: « France — 3 069 terrains, cycle 2611 » (the cycle of the published procedures in force, `M.cycleName` of
  `pub.proc.inForce`), « n terrains relus » for the other States; the count is `coverageByState()[prefix].held`, the table the screen already
  reads once per load and again after `{ coverage: true }` (no second read). On the map of the States, **above the base's `COVER_ZOOM`**, the aerodromes
  held are points, drawn by the base's `pointsLayer` (`MB.pointsLayer`, read by name: a base without it gives no points, the counts stay): the
  view is read from the local base with `aerodromes({ bbox, lite })` (the box split in two across the antimeridian, `M.viewBoxes`), each
  `coverage(icao)` decides — held and up to date: green (`ok`); held of a past cycle (`outdated`) or partial: orange (`warn`); red and orange
  readable-on-demand are not downloaded, so not drawn (`M.coverTone`) — redone on `moveend`, nothing read and nothing drawn below the zoom. **It is a
  read, of the local base: never a download, never a write.** A tap on a point says its code, its state in words and its cycle (published
  procedures: the cycle in force; a hand or local reading: the date read) in a line under the map (`[data-point-info]`, never a window) and does
  not tick the State below it. Cases L21–L23.
- **Cases**: L20 — a tap on a polygon ticks the zone (the list's box follows), a drag or a pinch ticks nothing, « Recentrer » frames the
  zones again, no base → the list alone. Screenshots at 390 and 1280, before and after, in DECISIONS.

### 5.7 The route row: « Route (RAD, points FRA) » (SOG-0125)

The launcher's job `route/import-rad` (`tools/regen/route.py`, `frame/aerodb/INTEGRATION.md` « Route computation ») reads the EUROCONTROL workbooks `RAD_<cycle>_v….xlsx` and `eurocontrol-airac-<cycle>-fra-points-….xlsx` of Downloads and compiles them into
`data/local/rad/rad_<cycle>.json.gz` and `fra_<cycle>.json.gz` (one file per cycle; the old `data/route/*.gz` are no longer written). The RAD and the FRA points are **a source of data like NATS**: one more row, in the **procedures** group after its rows (`route.js`, `routeRowHtml`), with the same template
(summary: name, text, state pill; fold: link, licence, button).

- **State** (`routeState` over `pickState`): `absent` (« Aucun RAD ») without any RAD book on this workstation, `stale-cycle` (« Périmé », amber, then red) when the latest RAD precedes the cycle in force (the compiled file is **marked, never purged**: the import or the automatic take redoes it), `ok` otherwise; **no verdict** (`data-state="unread"`, no pill, « État du RAD non lu ») when the launcher does not know `route/rad-state` or its answer did not succeed (a failed read is never « no RAD »).
  **One source**: the launcher's read-only view `route/rad-state` (`tools/regen/rad.py`; `held` and `fra` = the cycles of the books `rad_<cycle>.json.gz` and `fra_<cycle>.json.gz` of `data/local/rad/`, read from the FILE NAMES, a zero-byte file is no book), asked by `readRouteState` (`route.js`) at every `load()`, read by `heldOf` (`model_route.js`, untrusted input); the row alone is redrawn when the answer changes. The module keeps no memory of its own (`cache/data/route.json` is gone) and does not read `route/index.json` / `publication().route` (nothing writes that index any more). Case K2806.
- **The gesture** (like « Prendre le fichier téléchargé », base/pickup): « Importer de Téléchargements » → the **dry plan** (`dry: true` sent explicitly; nothing written) → **a question that names the workbooks** (kind, cycle, size; the unreadable ones of Downloads
  said apart, never taken) and says the licence (EUROCONTROL Network Manager documents, use by the company, private repository only) → « Importer » sends `dry: false` with **only the books the plan showed** (`books: [{ name, size }]`, never a plan
  read again: the launcher refuses a file that is no longer the one shown, `changed`) → the end says what was taken (cycles) and the cycles present (the view read again; no commit is made). « Annuler » sends nothing. No workbook in Downloads: said, no question.
  Under the cycles present, one quiet line when the FRA points taken hold rows whose hours are not read (neither H24, nor a window, nor « winter (summer) »): « FRA : {n} lignes dont l’horaire n’est pas lu ; elles ne servent pas aux routes proposées. » (SOG-0532, the ergonomist, 21 Dec 2026), then the common end that leads to the report button (`unknownEnd`, the name read from the button; hidden: nothing after; the ergonomist, 1 Jan 2027). The count is the launcher's closed field `fraUnread` [{cycle, rows}], counted at the import by the reader of the free-route hours (`fra.unread_rows`), for the cycles taken only (`unreadOf`, `model_route.js`); no count, no line; the title stays « Importé : {w} » (cases K3614, L33).
- **The address** `?app=maintenance#data?source=eurocontrol_rad` (the link of Fuel's Route step, Features SOG; `ctx.query.source`, `route` accepted too) opens the procedures group and the row and brings it on screen; the row **stays on screen** while the readings that arrive after the first drawing redraw the screen (they keep the scroll, so what they add above pushed the row down, under the procedures panel), until the first gesture (wheel, touch, mouse, key); it carries the mark of a link target (`data-target`, the outline of the sheet shown by `#roadmap?fiche=`), at 390 as at 1280. Case L35.
- **Grey button**: no launcher, another operation running (the route's own phase counts: `busyNow`), the launcher does not know `route/import-rad` (`regen/verbs`).
- **Everything the launcher or the file says is read as untrusted** (`model_route.js`: workbook names in a closed pattern, sizes and dates checked, kinds in a closed list, a name shown only if the plan showed it). Cases L33, L34.

### 5.8 Three verbs and the selection gestures of the base (SOG-0071, time 1; V3_SPECIFICATION § 10.44)

> **Reading note (13 Nov 2026, SOG-0229, SOG-0262):** the flat zone list, « Seulement les périmés », « Tout désélectionner » and the selection line are gone; the selection is made on the map (Shift + click, Shift + drag, two fingers held) and acts through the banner (§ 3 item 2); « Mettre à jour » (`update.js`) is unchanged and acts on the defined countries, on a group, on one country or on the picked ones.

The base panel's row is **Mettre à jour · Télécharger · (Prendre le fichier) · Tout recalculer · Purger**; above the zones list, a row **Seulement les périmés · Tout désélectionner** and the line **Sélection : n zones · taille**.

- **Mettre à jour** (`update.js`, `startUpdate`): the download of the whole selection (the ordinary `base/fetch`, its own result and notification), then **the launcher's state** (`base/status`, § 5.9) for the selection, then — if some zone is not up to date and
  buildable — **one question** that names the count (« 1 des 5 zones cochées »), the size (sum of `publishedKb` of those zones, « + » when a size is unknown) and why: the first reason of each zone, **one sentence per reason when it is shared by more than three zones**
  (« 45 zones : construites avec un ancien analyseur (v21, actuel v22) »), « Cela peut être long » from ten zones; the zones that wait for a file of Downloads (`pickup-waiting`, `source-old`: not buildable) are named and left out (« Prendre le fichier téléchargé » first);
  then `base/build` on the buildable zones only (the personal sources ticked go with them). Nothing to rebuild: one sentence, no question, no build. A download that fails or is stopped stops the verb; **an unreadable state stops it too, and says so: never a build in the dark**.
  The page composes the verb (download, state, question, build) instead of the launcher's one-job `base/update`: that job cannot ask between the state and the build, and the question must name what the download just changed.
- **Tout recalculer** is the build as it was (`data-verb="build"`, no new question: its cost shows in the *Sélection* line before the tap), on the whole selection whatever its state. **Purger** is unchanged (its plan and its question).
- **Seulement les périmés**: reads the state (`base/status`) for the coverage, then the selection becomes the zones that are not up to date and buildable (no download); none: said, the selection stays; state unreadable: said. Grey without `base/status` in `regen/verbs`. **Tout désélectionner**: nothing ticked (the verbs grey). The selection is `S.ticked`, in the page's state: never written to `data/`.
- **The rectangle** (`zonemap.js`, `installRect`): **Shift + drag** on the base map (the map's own Shift-zoom is off), or **two fingers held 400 ms** within 14 px of where they landed (the rectangle runs from one finger to the other; the map's pan and pinch are
  suspended for the gesture and given back after); fingers that move earlier are an ordinary pinch (nothing drawn). The zones of the **coverage** whose frame (`box`) touches the rectangle (longitudes tried at ±360°) are counted live (« 14 pays », in the rectangle's corner)
  and ticked **at the release** (added to the selection, never replacing it); a zone outside the coverage is never added by a rectangle. Cases L36 (verbs), L37 (selection gestures), L38 (rectangle, mouse), L39 (rectangle, two fingers, 390 px capture).

- **Agreement, no more « (s) » on screen** (ergonomist, 10 Nov 2026): `tt(row, vars)` (state.js) resolves the marks `(s) (x) (es) (en) (n) (e)` stuck to a word by the number `{key}` that precedes them in the text (`agree`, `frame/lib/plural.js`: fr 0 and 1 singular, en / de / es only 1; no number before a mark: plural), then the frame substitutes the `{key}`; `count(unit, n)` takes its noun with the same rule (« 0 zone », « 1 zone », « 2 zones »). The texts keep their marks as the convention of the data module; a text with a count and a noun that must agree carries the mark. The pack notes say what they mean (« Pays de ce paquet pas encore dans la suite : n », « Pays en partie seulement dans ce paquet : n »). Bench `frame/lib/test/plural.html` (case A131).
- **SOG-0191 and SOG-0189 (10 Nov 2026): « en partie à jour », and the step-by-step on the line.** (1) `publication().vfr = { cycle, at, count, cycles: { 'AAAA-MM-JJ': n } | null, unknown, partial }` (AeroDB): when `partial` is true the row of the set (`vac`) is in the new state **`partial`** (« En partie à jour », amber, ahead of « Cycle dépassé » in `STATE_ORDER`/`pickState`: a set is up to date only if all its parts are) and its line says **« en partie à jour : n en 2611, m en 2610 »** (the cycles by date, newest first, ten at most, integers bounded; `unknown` as « n de cycle inconnu »), never « à jour ». `cycles: null` (an older index): `partial` is false, nothing more is said. (2) On the line of a zone that waits for a file (`zoneActionHtml`), under « Prendre le fichier téléchargé », the **step-by-step of its source** from `AeroCatalogue.stepsOf(source, cycle)`: ① « Ouvrez la page de la source » (the DIRECT link, https only, new tab, `noopener`; the home page of the site as the fallback « si ce lien ne répond plus »), ② « Téléchargez <exact file name> » for each file (its direct link when it has one) with what it brings, ③ « Puis touchez le bouton « Prendre le fichier téléchargé » ». No link is checked by the page; none is shown without https. Case L69.
- **SOG-0199 (11 Nov 2026): « Choisir le fichier… »** (`upload.js`; `ctx.launcher.upload`, frame INTEGRATION § 15.1; the launcher's `POST /__setup/base/upload`, AeroDB INTEGRATION « Envoi d'un fichier choisi à la main »). On the line of a zone that waits for a file, beside « Prendre le fichier téléchargé »: the system chooser (a hidden `input[type=file]` of the screen), the file sent **as raw bytes** (name as an encoded hint, 1.5 GB at most checked before sending), progress on the line (bar, « n % », « Annuler » which aborts), **one operation at a time** (`S.upload` is part of `busyNow`: every other gesture is grey). The launcher recognises the file by its content (SIA, NATS, LFV, openAIP; a PDF, a lone XML or a workbook is not taken by this first batch) and puts it where `base/pickup` reads (`data/local/upload/`); the answer `{ ok, source, zone, name, replaced }` is said (« reconnu : NATS UK, Royaume-Uni. La prise suit. », or « déjà là, rien n'est réécrit »), then **the usual path follows**: `startPickup(zone)` — the plan, the question, the pickup, the build of the zone. A refusal is said in words from the closed list (`too-large`, `empty`, `type`, `unrecognised` with the sources the upload takes, `busy`, `merge-pending`, `disk`, `refused`), an old launcher (404) says it does not know uploads yet, a cut network and a cancel are said; nothing follows a refusal. Case L70.
- **SOG-0180 reopened (10 Nov 2026): « Mettre à jour » only does what is not up to date** (`update.js` `startUpdate`, `planText`; `model_status.js` `downloadPlan`; `panels.js` `sourcesWhy`; `status.js` `zoneActionHtml`). The state (`base/status`) is read **before** anything is downloaded: per zone, up to date → skipped; `download.done` (AeroDB's field: every downloadable source has a file written since the start of the cycle in force) or `download.sources` empty → no download, the build only; otherwise, and when the launcher does not say (`download` absent: an old launcher), the zone is downloaded; a zone waiting for a file of Downloads is not. A line says what is going to be done (« 1 zone à télécharger, 3 à reconstruire, 2 déjà à jour »; empty parts are not said, nothing when all is green). Then the download of those zones alone (`runChunks` beyond 60), the state again, ONE question, the build — unchanged. A download that fails for a zone (the real shape: zone `failed`, `error: 'http'`, `sources.<id>.status: 403`, `result.reason: 'partial'` even when nothing was taken) never stops the others (`chunkVerdict` → `failed`): the zone says which source and what it answered (« FAA : téléchargement refusé (403) », « UKMIL : HTTP 404 », « openAIP : le réseau ne répond pas », three at most) in the result of the download and on its own line with « Réessayer » (`retry-fetch`: `startUpdate([zone])`, its download then its build); the bilan counts zones, not sources. « Tout recalculer » (under « Détail ») stays the gesture that redoes everything. **The state is read with the build's personal sources** (L75): `fetchStatus` sends `personal` = what the build sends (the box « Je certifie… » ticked: the personal sources of the zones asked; unticked: none), because the launcher compares the build with the sources it is told may be read — without it a zone built with LFV, NATS, ENAIRE or AirNav was « inputs-changed » (« à reconstruire ») for ever; the box re-reads the state, a read under way with the other value is waited for. **The state is read by runs of 60** (`status.js` `fetchStatus`: `M.chunksOf`, merged): it used to be `ids.slice(0, 60)`, so on a coverage of 78 zones the last 18 had no pill and were never proposed for the rebuild (`updatePlan` counts an absent zone as `unknown`). **The FAA refusing** (`failed` with source `faa` / `faaclass`): the line of the zone also offers « Choisir le fichier… » (SOG-0199's upload; the launcher recognises the three NASR sets) and the direct link to the NASR subscription page. **The NASR sets chosen by hand** (AeroDB K153): the NASR layer is produced by `base/fetch` (it reads the three files put in `data/local/upload/`, named as the FAA names them: `29_Oct_2026_FIX_CSV.zip`…), not by the build; after each recognised upload of source `faa` (`upload.js` `faaSet`) the screen counts the sets of the cycle (the launcher does not say it in the view): before the third it says what is missing (« NASR de la FAA : reçu FIX, il manque AWY, NAV »), at the third it chains `follow.js` `fetchThenBuild('us')` — the download of the zone, then its build unless its `faa` source failed (`faaclass` alone failing does not stop it). Cases L71, L72, L73, L74.: « Mettre à jour (n) » on a pack** (`packs.js` `packUpdateHtml`, `update.js` `startUpdate(zones)`, `panels.js` `selectionOf`): the row of a pack — region or theme — of which n countries are in the coverage carries a button « Mettre à jour (n) » (`data-verb="update-pack"`; none when no country of the pack is in the coverage, none on an empty pack; grey for the reason of the gesture: an operation running, no launcher, `base/status` unknown). It runs the same path as the main « Mettre à jour » — fetch, `base/status`, then **at most one question** about the zones to rebuild — on **the pack's countries in the coverage only**, with the « personnel » box applied to those countries; **the ticked selection of the list is not touched**. The fold « Pays (n) » (SOG-0186) lists its countries one step in (28 px) under their pack. Cases L68, L66, L44.
- **SOG-0197 (10 Nov 2026): the question of « Prendre le fichier téléchargé » is a list, not a paragraph.** `pickupAsk(out)` (panels.js) returns `{ text, sections, note }` for `ctx.ask`: the sentence « Dans Téléchargements : » and up to three titled groups, **one line per file** — **Sera pris (n)** (`pk.takeZip`: country · file · size; openAIP: country · source · n files · size, with the converted ones), **Ignoré (n)** (`pk.skipFormat` / `pk.skipLayer`: country · file : short reason), **À corriger (n)** (country · source : what to do — `fixRename` « renommez X sans espace ni accent », `fixMissing` « déposez E dans Téléchargements », `fixUnread` « cochez … puis Mettre à jour », and the failures of a replan) —; **no nested parenthesis** (the source name is the short one, without the catalogue's parenthesis), an empty group is not there, the sentence about `data/sia/…` is in the help, not in the question. Seven lines per group show, the rest scrolls in the group; the old « … et n autres » is gone. `finishPlan` takes either a sentence or this object. Cases L19, L28, L57.
- **SOG-0180, second lot (10 Nov 2026): independent zones, the balance, the actions on the line.** (1) `runChunks` no longer stops at a run that failed or half failed: `M.chunkVerdict` says `ok`, `failed` (the next run starts; the worst end stays in `S.lastOp`), `nothing`, or `stop` (a stop asked, an interruption, a reason that concerns the whole work); « Mettre à jour » goes on after a download that failed or half failed (it reads the state and asks about the zones that can be built). (2) **The balance** (`status.js` `balance()`, `M.balanceOf`): one line under the selection, « n à jour · n à reconstruire · n en échec · n attend un fichier » (only the non-zero ones), each number a button (`data-act="zone-filter"`, `aria-pressed`) that shows only its zones in the list below; the same button, or « Tout afficher », gives the list back; the filter falls by itself when no zone is left of that kind. A zone **waits for a file** when it is not up to date and the launcher says it is not buildable. (3) **On the line of a zone** (`zoneActionHtml`, `.d-zact`): a failed zone has « Réessayer » (`retry-zone`: `buildAfterPickup([zone])`, the build of that zone alone); a zone waiting for a file says what it waits for (its first reason) and has « Prendre le fichier téléchargé » (`pickup` with that zone: the plan, the question, the pickup, then the build of the zone, lot 1). The buttons are grey during an operation. (4) The folded group of the fine verbs is called « Détail » (it was « Plus »). Cases L63, L64, L65; L62 knows the two new names.
- **Time 3 (SOG-0071, 10 Nov 2026): one primary per screen** (rule 13). The verbs row of the base panel (`div[data-verbs-row]`) shows « Mettre à jour » **alone** and primary; the other verbs are under a **folded « Plus »** (`details.d-moreverbs[data-verbs-more]`, `S.verbsOpen` keeps it open between two draws): « Télécharger », « Prendre le fichier téléchargé », « Tout recalculer » (never primary any more) and « Purger ». The « Sélection » line is unchanged. **Exception**: when a manual cycle is missing (`miss`), « Prendre le fichier téléchargé », which must come before any rebuild, stays in view and takes the primary from « Mettre à jour ». The other panels (procedures, VFR points, aircraft) keep their flat row.
- **« Purger » over 60 zones** (`follow.js` `purgeChunks`; `M.mergePurge`): `base/purge` takes 1 to 60 zones like the other verbs, so the selection is cut into runs of 60 (`M.chunksOf`): **one plan (dry) per run**, one after the other (the launcher holds one job), kept in `S.planSink` (the plan of a run that is not `done` stops there and is said as a single purge's plan is); then **one question** with the sum of the plans (`mergePurge`: files and bytes added, zones united, « shared » if one run says it, kept and refused paths added) followed by the sentence of the runs (`purgeChunksAsk`); No: nothing is sent; Yes: the real purges run by run (`runChunks`), each with its own result and journal line. Progress says « Tranche i sur n » (`chunkPurge`). Case L56.

- **The cause of a failed publication** (SOG-0155, AeroDB 8482c891e): `frame_data.js` `exchange()` keeps, next to `message` and `code`, **`cause`** (`remote-refused`, `push-rejected`, `lfs-hook`, `auth`, `network`, `conflict`, `busy`, `timeout`, `launcher-error`, `other`) and **`step`** (`settle`, `commit`, `prepare`, `receive`, `untrack`, `push`) of the launcher's report — closed lists, anything else is dropped (`''`). `publishOutcome` reads them again (`PUBLISH_CAUSES`, `PUBLISH_STEPS`) and `publishLines` says « La publication a échoué : <cause in the pilot's words> (étape <step>). Rien n'est perdu, les fichiers restent sur le poste. » (`pubFailedCause`, `pubCause`, `pubStep`, ×4). **Without a known cause** (1 Jan 2027, the ergonomist) the line says « Rien n'a été publié, et la raison n'est pas connue. Signalez-le par « <button> », en haut de l'écran. Rien n'est perdu, … » (`unknownEnd.publish`, `pubKept`); the import of the route does the same (`unknownEnd.import`) when it fails with no closed reason and no refused workbook. The name of the button is read from the button of the header itself (`#fSignal`, state.js `unknownEnd`), never copied; the launcher's free message is not said (it may name a folder of the workstation). Case K3733. Without a known cause (an older launcher, an unknown code) the sentence says the launcher did not say why (`pubFailed`) — never « fix the cause » without the cause; the launcher's own message stays under it as text. Case L59 (three causes, three sentences; a hostile cause dropped).
- **The pickup carries the « personnel » box** (SOG-0150, AeroDB 22e24fe20): `base/pickup` is sent `personal` (the sources the box declares, `selection('base').personal`, `[]` when none — never absent, the launcher does not guess), in the plan, the replan and the real run (`S.pickupPlan.personal`). It answers, next to `taken`, **`inPlace`** `[{zone, source, sets}]` (sets already in place) and **`unread`** `[{zone, source, why: 'personal', cycle, sets}]` (there, but the build ignores them: the box does not declare the source). Read as untrusted input (`pickupOutcome`: source in `PICKUP_DEST`, `why` = personal, bounded lists). The end of a pickup that takes nothing says « n jeu(x) NATS déjà pris : rien de nouveau à prendre » (`pickupSum.inPlace`) instead of « Rien à prendre », and each unread source gets a line « n jeux NATS présents… la case « personnel » ne déclare pas NATS » (`pickupUnread`, in the result lines and in the question). « Mettre à jour » and « Construire » already carry the box (`setArgs`); case L58 proves it for the download and the build.
- **The pickup's question is bounded** (SOG-0151): the zips found and the problems (missing, skipped, to rename, failed) are listed seven at most, then « … et n autres » (`pickupAsk`, `capLines`); the frame's window scrolls whatever is left (frame SPEC, question windows). Case L57.

- **Opening cost** (SOG-0164): the first draw does not wait for `GET sync-status` (`S.pub.reading`, line « Lecture… » in `[data-publish]`, replaced by the answer) and the zones maps start when their host is within 400 px of the screen (`whenVisible`, IntersectionObserver): no MapLibre, no tile before. Case L60.

### 5.9 The state per zone, drawn (SOG-0071, time 2)

`base/status` (`status.js`, `model_status.js`; contract in `frame/aerodb/INTEGRATION.md` « The state per zone »): a launcher job, `{ zones: [ids ≤ 60] }`, nothing written, refused (409) while a build runs (so never asked then: the page knows it is building).
Read at the opening and **again after every real operation** (`load(true)`): that is how the orange country of SOG-0072 turns green on the launcher's answer, not on a reload. **Last known state at the opening** (SOG-0511): after every COMPLETE read the sanitised state is kept in `cache/data/status-last.json` (`{ at, current, parserVersion, zones }`, 100 zones at most, written only when the zones changed); at the next opening it is read before the first drawing as an untrusted input (`M.lastStatusOf`, the same reader as the launcher's answer) and, when it is older than two minutes, becomes `S.status` with `S.statusOld`: the zones are coloured and counted at once, ONE line « Lecture de l'état des zones… » (`[data-status-reading]`, then `[data-status-unread]` if the read fails) says it, and every action that starts a job (`gateOf('base')`, `publishGate`, `chainGate`, the zone upload buttons, the retry buttons) is grey with the reason `reading` until the launcher's complete answer replaces the state (partial reads never lower the flag); a complete read that fails is tried once more after 10 s, then the line `[data-status-unread]` carries « Réessayer » (`data-act=status-retry`), which re-reads the state alone. One call at a time; an answer that does not read (`M.statusOf`: closed lists of states and codes,
bounded texts and numbers, hostile ids dropped) leaves the previous state and draws nothing new.

- **On the list**: each zone line carries a pill — `À jour` (green), `À reconstruire` (orange), `Jamais construite` (grey), `En échec` (red), `En cours` (blue, the page's own: a build of the zone is running). The pill of a zone that is not up to date is a button (44 px): a touch opens its
  **reasons**, a second folds them (`S.whyOpen`, page state). Each reason is a **code** translated in four languages (`TX.zr`: never-built, failed, pickup-waiting, source-newer, inputs-changed, parser-old, files-missing, source-old; an unknown code says it is unknown) with its parameters filled
  (source name from the catalogue, dates, parser versions, counts).
- **On the map**: the same states as tones (`STATE_TONE`: green, orange, grey, red, accent); a zone without a known state keeps the tone of the publication, as before. The legend names the five.
- **« Mettre à jour » and « Seulement les périmés »** read this state (§ 5.8). Without `base/status` in `regen/verbs`: no pill, both grey (`unknown-verb`), « Tout recalculer » unaffected. Cases L36, L37, L40–L43.

### 5.10 Country packs (SOG-0065, V3_SPECIFICATION § 10.42)

> **Reading note (13 Nov 2026, SOG-0229):** the packs are the « Paquets de pays » grid (§ 3 item 4) and the fold « Pays définis » (§ 3 item 7); the pack model is unchanged.

Packs come from aerodb: **`await ctx.aerodb.packs()`** → `{ generated, source, regions: [pack], themes: [pack] }`, `pack = { id, names: [fr, en, de, es], zones: [ids], partial?: [ids], empty?: 'no-zone-no-source', basis }` (frame/aerodb/INTEGRATION.md « Country packs »; `null` when unreadable). The page was written first against `{ packs: [{ id, kind: 'region' | 'theme', … }] }`; **it reads both** (`packsOf`), the kind being the list (`regions` / `themes`) or the pack's own field (L46). Read with `zones()` at each load (`M.packsOf`: ids `^[a-z0-9-]{1,40}$`, a closed list of kinds,
four bounded names, zone ids `^[a-z0-9]{2,8}$`, sixty packs at most, anything else dropped). **Without `packs()`, or with an unreadable answer, nothing is drawn** (no block, no empty title).

- **Where** (SOG-0147): in the **choice** of the base panel (`.d-choice`), beside the map and with the zones list — under the selection line, above the list; on a phone under the map. « Paquets de pays », then the region rows, then « Thèmes ». **A region row is a switch « the whole pack in the coverage »** (`input[type=checkbox][role=switch][data-pack-switch]`): **on** when every zone the suite knows of the pack is in the coverage, **half** (`indeterminate`) when some are, off otherwise; name, number of countries, size (sum of `publishedKb` of the known zones, « + » when one lacks), « n déjà dans la couverture » when half, « n en partie » (`partial`), « n inconnue(s) de la suite, ignorée(s) ».
  Turning it **on** = `addZones(missing)` (screen.js, which « Ajouter un pays » and the map's tap also use): the coverage written **once**, the zones ticked, **no duplicate, nothing downloaded or built**. Turning it **off** = one question that **names the zones** (`removeAsk`: the pack, the zones, « unticked, they leave this workstation's list, nothing is purged, their files stay »), then `removeZones(ids)`: the zones leave the coverage of **this workstation** and the selection, `coverage.json` written once — **never a purge** (a purge is a launcher verb with its own question; a zone another workstation publishes stays published); No: the switch comes back.
  An empty pack (`empty`, or no zone) shows its reason (`no-zone-no-source`, `no-zone`, `no-source`, a generic word otherwise) and no switch. **Hovering a row** (mouse) or **pressing it** (touch: lit until the next press elsewhere) **lights its zones on the map** (`highlightZones`, tone `accent`; only the map is redrawn).
- **A fold « Pays (n) » on each region row** (SOG-0186; the user at the recipe of SOG-0065: « ce n'était pas si mal de choisir un pays parmi un package… replié, ça pourrait être bien ? »): a region keeps its switch (« tout le paquet ») and gains `details.d-pack.d-pack-countries[data-pack-fold]`, **folded by default** (`S.packOpen`, key `c:<pack id>`, kept between draws), listing its known countries in the grid of the zones list, one tick each (ticked = already in the coverage; `data-pack-cov`, the same handler as a theme's): ticking adds that country alone (`addZones`), unticking removes it after the question of the themes (never purged); nothing is downloaded or built; « en partie » follows (`syncPackSwitches` now runs after every full draw, which the pack switches lacked). Open, the list is bounded (`max-height: min(40vh, 260px)`) and scrolls inside itself. An empty pack has no fold. Case L66.
- **Regions and themes in ONE block with two tabs** (SOG-0165; the user: « le bouton Ajouter est beaucoup trop gros par rapport au texte »): « Régions » | « Thèmes » (`[data-pack-tabs]`, `S.packTab`, each with its count; one list shown, the other `hidden`). **A theme** (`kind: 'theme'`) is a fold whose countries are rows of **the same grid as the zones list** (`.d-zrow` > `label.d-opt`: a box, the name): **a tick per country** (`[data-pack-cov]`, ticked = in the coverage); ticking adds the zone to the coverage (as « Ajouter un pays »), unticking removes it after one question (`togglePackZone`; never a purge); at the head of the grid a « Tout le thème » switch (the region switch, `[data-pack-switch]`). **No button in a row**: the rule is that in a list row the action is the row or a box, a drawn button lives only in a row of buttons. The state of a country of the coverage is said once, in the zones list. The fold stays open across a redraw (`S.packOpen`).
- Seven elements per row at most. Cases L44 (rows, switch half/on, the two tabs, the ticks of a theme in the grid of the list, add and remove by tick, the empty pack, the duplicate guard, hostile packs dropped; 390 and 1280 captures), L45 (invisible without packs()), L46 (both shapes), L53 (the switch off with its question, No and Yes, nothing purged; hover and press).

### 5.11 The world synoptic row and the zone link (SOG-0138, SOG-0143)

- **« Plans d'eau hydravions (BASULM) »** (`hydro.js`, SOG-0846 lot 1), in the **Procédures** group after the route row, drawn **only where a launcher knows `basulm/import`**. Its state is what `aerodb.hydrosurfaces()` reads of `data/hydro/basulm.json`: « Pas encore lu », « Lu le {date} : {n} hydrosurface(s) » (+ « , {k} écartée(s) pour statut inconnu » only when k > 0), « Lu le {date} : aucune hydrosurface ». The body: the subtitle, the licence « © BASULM (FFPLUM) : utilisation libre, copyright mentionné. » and the source « © BASULM, Fédération française d'ULM (basulm.ffplum.fr) », the sentence « Connectez-vous à votre compte BASULM, téléchargez l'export KML ou GPX, puis lisez-le ici. », the link « Ouvrir BASULM » (https, new tab, noopener noreferrer) and « Lire l'export », the reminder « Source non officielle : à vérifier avant le vol. ». « Lire l'export » sends the plan (`dry`) then the take of the file the plan showed (name and size), in one gesture; the end is said by ONE notification (the state read, or the refusal in the ergonomist's words); the state is read again from aerodb, FRESH (`hydrosurfaces({ fresh: true })`: the launcher wrote the file outside the data layer). « Choisir le fichier… » (the word of SOG-0199, `TX.up.choose`), beside it: the chosen KML or GPX is sent to `base/upload` under the hint `basulm.kml` / `basulm.gpx` (the launcher reads the root), then read like « Lire l'export »; a file that is not a KML or a GPX, or over 20 MB, is not sent, and every refusal is said by a notification. A read state ends with no sentence about the Map: « La Carte ne les affiche pas encore. » (key `hydro.mapNot`) was removed when the Map drew the BASULM sites (SOG-0846 lot 2). Cases L252, L254.

- **« Synoptique monde (GFS) »** (`world.js`, `model_world.js`), in the **Météo** group, same template as the other sets: the launcher's job `weather/world` (frame/aerodb/INTEGRATION.md): **`{ action: 'status' }`** at the opening (no network: `exists`, `run`, `built`, `steps`, `files`, `bytes`) and **`{ action: 'build' }`** under « Construire » (about 128 s the first time, 13 s when the run is already there: `kept`; 15 minutes at most, one start per ten minutes). State pill: `absent` (nothing published or unknown), `old` (more than 12 h), `ok`. The publication is **local to the workstation** (`data/weather/world/`): the row says it, nothing is synchronised or committed. End: the run, the steps, the weight and the seconds, or the reason (`no-run`, `invalid`, `timeout`, `cancelled`, `failed`; the old publication stays). The button is grey without a launcher, while another operation runs (a running build counts in `busyNow`) or when `regen/verbs` lacks `weather/world`. Cases L50, L51.
- **A build is found again, and what was read is kept** (SOG-0429, 17 Nov 2026): the weather/world job belongs to the launcher; the page leaving only detaches its follow (`launcher.js`), nothing cancels the job. At the mount `follow()` (`follow.js`) now recognises the running or just-ended weather/world job (`M.isWorldView`) and hands it to `world.js` (`worldView`, `worldEnd`): the row shows the build, its progress and the resume the launcher said (`worldResumed`, from the job's log: « reprise : k échéances sur n déjà là »), and its end; the button stays grey while it runs. Launcher side (`tools/regen/weather.py`, `tools/build_world_weather.py --work`): each forecast time is written when it is read into `data/local/weather_work/run-<run>-<step>/` (never served, never synchronised); the next build of the same run reads them back as an UNTRUSTED input (size bound, schema, instant, exact variables, numbers only; any defect = read again from the NOAA) and prints `@reprise k/n`; the folder is removed once the publication is in place, a new run removes the old one, `.world-*` folders of an abrupt stop are removed; `status` says `partial: { run, have, of }` (names only) and the row says « interrompue : k échéances sur n gardées ». A data/local that is a link is not used. L50, A256 (the row finds the build again, four languages), I46 (the tool), I47 (the job).
- **One truth per State for the procedures** (SOG-0428, 17 Nov 2026; the user: « LF ? » with a capture — the folded line said « à faire — LF : téléchargé, pas construit », the list « France — 14 terrains, cycle 2611 », the map showed France green): the record of each State of `proc/status` (`built`, `held` = the aerodromes read by hand, `state`, `reasons`) is the truth; `setStateOf` keeps it (`states`), and **the folded line** (`foldView`: « à jour · France : 14 lus à la main, à jour (cycle 2611) — l'État entier n'est pas construit » for a State read by hand and current, « à faire — France : … » with the reason otherwise), **the list** (`heldLine`: « — 14 lus à la main, à jour (cycle 2611) ») and **the map** (`mapToneOf`: green up to date, amber to do, grey never built, blue running; `data-tones` on the map reads « LF:ok,K:ok ») all read it — the NAME of the State (`bulkName`), never its code. A State read by hand and current is NOT to do; to do = stale or downloaded-not-built, and then it is **ticked** once (`autoPick`; what the user unticks stays unticked). The read asks for every State of the list. A State up to date by hand only (`held`, nothing built) is **hatched** in the same green (`data-partial="LF"`; legend « à jour, lu à la main seulement »). Without a launcher the map keeps its old reading of the publication. A257, I48, L131.
- **More reasons of `base/status`** (AeroDB c849f397c): `index-orphan`, `source-unbuilt`, `source-unread` (the file is there, the « personnel » box does not declare it: **not buildable** until it is ticked), `source-missing` (not buildable: to drop); and **notices** per zone (`no-points`) that are shown under the zone and **never make it stale**. The update's « cannot be built yet » sentence names each zone with its reason. Case L48.
- **`#data?zone=<id>`**: opens the base, **ticks that zone alone**, brings « Mettre à jour » on screen and says it; a zone outside the coverage is said (« Ajouter un pays »); an unknown id changes nothing. Once per opening. Case L48.

### 5.4 Building on the launcher: one process per zone

The user's request of 29 Oct (V2's « Tout récupérer et recalculer » is slow: built in the browser, on the main thread,
file after file). The rule:

- **The build runs on the launcher**, never in the page when a launcher is there: the module orders it (`regen/job`), the
  launcher runs it and the page only follows.
- **One process per zone**, as many at once as the workstation's cores minus one (at least one); the other zones wait
  their turn. A zone's process runs its sources' pieces then its assembler (INTEGRATION § 2.3); zones share nothing
  but France's outlines, read-only. **A zone's process is the workstation's own browser without a window** (Edge, else
  Chrome) running the existing JavaScript builders, one instance per zone, orchestrated by `tools/regen/base.py`; without
  such a browser, the build falls back to the page; no Python port, no engine downloaded (ergonomics session on aerodb's
  note, 29 Oct; the detail is aerodb's).
- **Progress per zone**: each zone's line says « en attente », « construction (n / m sources) », « construite », or its
  failure; the head shows the count (« 4 zones sur 11 »). Following stops when the page closes, the job goes on and is
  found again (`ctx.launcher.resume`).
- **Published zone by zone**: a zone is written (`regen/put`) and committed alone as soon as it is built, without waiting
  for the others (one commit per zone, § 7); a failed zone publishes nothing and never stops the others (invariant 4).
- **Without the launcher** (§ 8) the Worker path stays: one zone at a time, from the picked files.
- **The V2 page stays as it is**: Settings › Maintenance keeps its build in the browser, unchanged and obsolete; no
  parallel build is added there (a Worker cannot use `DOMParser`, and its readers work file after file). The parallel
  build exists only in this module.

- **The cycle of each zone, and what blocks a build** (aerodb `294ffc1b8`, 1 Nov 2026; the module words it, aerodb's `tools/aero_cycles.py` computes it):
  - **A zone's cycle is its own dated source's**: `fr` the SIA, `gb` NATS, `es` ENAIRE. A zone without a dated source
    (openAIP, GeoNames, relief, UK Mil…) has no cycle (`cycles[zone]: null`) and is **never said to be out of date**.
    The result's `cycle` is the SIA files' cycle, which the page checks: the screen **never shows it as the cycle of every
    zone** (the former « Construit pour le cycle X » line is gone).
  - **The result of a build** (`outcome`) reads `cycles` (zone → date | null), `blocking` (`[{ zone, source, cycle }]`: the
    built zones whose dated source is of a past cycle), `sources`, `current`; `stale` is true when `blocking` is not empty.
    Malformed values are dropped (a blocking entry without zone, source or date; a source that is not an object).
  - **When `blocking` is not empty**, ONE warning line (`[data-blocking]`) after the summary names each blocking source
    once (« Sources d'un cycle passé : SIA France 2610 (France), NATS UK 2610 (Royaume-Uni) — téléchargez d'abord le cycle
    2611 »): the name is a link to the source's page (the catalogue's `url`, https only) and the expected file is its
    tooltip (`fetch.name`). Otherwise nothing extra is shown. Building a past cycle is never refused.
  - **The sources held** (`sources`: `{ sia | nats | enaire: { cycle | null, current, stale } }`, only the dated ones) come
    in `base/fetch`'s view **from the start (the plan)** and its result, and in `base/build`'s result. The journal's
    download and build entries keep them (`sources`, and `blocking` for a build).
  - **A manual dated source missing the cycle in force**: for each source with `stale: true` or `cycle: null` that the
    catalogue (`ctx.aerodb.sources()`, the one table) says is `fetch.how === 'pick'` and `cycled` (today the SIA), and
    whose zone is ticked, a warning line `[data-missing-source="<id>"]` under the base buttons says « SIA France 2611
    manquant : téléchargez export_xml_bd_SIA_<date>-v<nn>.zip sur le site du SIA » (the catalogue's `fetch.name` with the
    date of `current`; the link is the catalogue's `url(current)`, the product page, never a file). While one is missing,
    **« Prendre le fichier téléchargé » is the primary button and « Construire » is not** (a build would redo the old
    cycle); the pickup button of a download's manual list follows.
  - **Where it shows**: wherever the sources are known: the plan and the end of a download, the end of a build, then, at
    rest, the last known ones (`S.srcKept`, set by `follow.js` at the end of a base download or build; else the journal's
    last base download or build entry that carries them). **A launcher job is never started to read them.** A real pickup
    that took a source drops that source from `S.srcKept` (its cycle is to be read again by the next download or build).
  - **The openAIP exports of a pickup** (SOG-0027, AeroDB lot C f089178f5): not a zip. A `taken` entry of source `openaip` has `zip: null` and
    `from` / `files` / `converted` / `unchanged` (names read as plain file names, 120 characters, 40 at most: audit 157); `skipped[]` says
    each export the suite does not read (`why`: `format` for an openAIP XML, `layer` for the « hot » layer; any other value is dropped);
    `shown.openaip` is what the plan showed, sent back **as it is** in `zips.openaip` (`{ name: 'openaip', size }`, size a whole number ≥ 0;
    anything else sends nothing for openAIP, the launcher would refuse it « not-shown »). An openAIP entry is neither sendable by zip nor
    « blocked ». Case L28.
  - **« Cycle X dépassé »** (`staleCycle`, on « Tout mettre à jour » and the dot of « Construire ») adds « — à cause de
    SIA France 2610 » when the stale sources are known (each once, never per zone line); without that knowledge, the
    present phrase.

### 5.12 The X-Plane card: the differential block (30 Dec 2026)

At the foot of the card, a FOLD (closed to begin with: a rare gesture, the card does not grow for whoever does not use it; its opening by hand is kept) « Différentiel avec X-Plane » (`modules/data/xpdiff.js`, chapter `xplane-diff`, level 3; texts `xpdiff_texts.js` ×4; mock-up `maquette/xplane_diff.html`; case K3268) writes, on the gesture only, the text file of the gaps between the official airways of the built base and the X-Plane network already built.
- **The button** « Écrire le différentiel » goes on a REAL click (`isTrusted`) only, never during an operation, and sends `{}` to the launcher verb `xplane/diff`. It is greyed with ONE written cause, said once with its way out: no folder saved (« Enregistrez d'abord le dossier d'X-Plane »), a saved folder that cannot be used, personal-use tick not ticked, network not read (« Enregistrer » reads it again). Two touches are one job. It never opens the X-Plane folder.
- **The answer** is read as untrusted input: whole counts 0..1e7, the file NAME of the closed form `differential_<cycle|xxxx>.txt`, a refusal code from the closed list (`not-personal`, `not-configured`, `missing`, `not-xplane`, `refused`, `no-network`, `no-zones`, `no-legs` (no official leg read: nothing to compare, nothing written), `unreadable`, `write-failed`; anything else says `refused`); never a text or a path of the launcher. A refusal is a notification with the closed sentence of its code.
- **The result** says the number of lines, the NAME of the file and the folder « local/xplane » of the workstation data (never a path), the four counts (direction missing / conflict, levels missing / conflict: the TOTALS found, beyond the bound of the file), each on its own line: a warning « Le fichier s'arrête à n lignes sur m écarts » when the file stops early; the countries where a gap exists (`countries`, two-letter codes, twelve at most then « et n autres »); and, when `ignored` > 0, a warning: official legs were set aside for lack of a readable form, so the file is incomplete and « no gap » proves nothing for them. Without any gap and without legs set aside, the sentence is « Aucun écart entre la base et X-Plane » (the file then holds only its totals per country). « Ouvrir le dossier des données » sends the folder id alone (`folders/open { id: 'data' }`, the gesture of Settings).
- The file itself (header, columns, bounds) is the launcher's: `tools/regen/xplane.py`, `frame/aerodb/SPEC.md`.

### 5.13 The « Moteur de route » fold: the compiled module of the archive form (31 Dec 2026)

Amended contract of the compiled route-engine module (the ergonomist, 31 Dec 2026): the installed form carries its module (`<suite>/tools/route_core/shipped`, put by the installer; nothing to give); the archive form does not, so a complement per system is taken by a Données gesture.
`engine.js` draws ONE fold in the procedures group under the route row (chapter `route-engine`, level 2), on the line of the ways (`waysHeader`, source id `route_core`, existing labels, nothing renamed). Mock-up: `maquette/moteur_route.html`.

- **States** (`engine/plan`, a read: `{ ok, draw, file, state }`): `absent` and `unrecognised` draw the description, « Fichier attendu : « name ». », the link « Ouvrir la page de l'éditeur » and the two ways (« Prendre le fichier téléchargé », « Choisir le fichier… »); `placed` and `loaded` are ONE line of state, no chevron, no body. The left edge is orange for `unrecognised` only (`data-src-tone`; `none` otherwise).
  Nothing is drawn without the verbs, when the launcher answers `draw: false` (installed form, system off the table, module compiled on this workstation, version without module for the system) or below level 2. The fold is closed to begin with; an opening by hand is kept.
- **Gestures** go on a REAL click only (`isTrusted`), never during an operation, one job for two touches. `engine/take` takes `{ from: 'downloads' }` (the zip named `route-core-<version>-<system>….zip` of Downloads) or `{ from: 'upload' }` (the file chosen, deposited by `base/upload` with `X-SOG-Source: route_core`, fixed name `route-core.zip`, then judged and erased
  by the verb). Nothing else is sent: no path, no name from the page.
- **The launcher judges** (`tools/regen/engine.py`, `rust_core.shipped_verdict` on a staging folder BEFORE anything is placed): system, version, commit, table, bytes of the module; the zip is an exact directory (manifest, module, licences file; no folder, link or path; declared and read sizes bounded). In the installed form `take` is REFUSED by the launcher itself (`installed`): the refusal holds, not the OS.
- **Everything it answers is read as untrusted**: `state` from a closed list, `file` of a closed form, `reason` from a closed list else « not the expected module »; a refusal is a notification (`AppFramework.notify`) whose sentence is the code's (`other-system`, `other-version`, `invalid`, `no-file` with the expected name, `write-failed`); the precise code goes to the launcher's journal. A deposit refused for the disk is `write-failed`, any other refusal `invalid`.
- Cases K3269 (verbs), K3270 (page).

## 6. Cycles and states

### 6.1 Cycles

- **A cycle is stored and exchanged as its effective date** `YYYY-MM-DD` (folders `sia/base/<zone>/2026-10-01/`,
  `proc/2026-10-01/`, every answer of aerodb); it is **shown** as the AIRAC id `YYNN` (« 2610 »). One calculation,
  `frame/aerodb/airac.js` (`cycleOf(date)` → `{ id, date, next, prev }`, `cycleDate(id)`); the module converts only for the
  screen.
- The **AIRAC cycle in force** and the next one come from that calculation (28 days).
- **Three cycles are kept** for the base and for the cycle-built `proc/` (eAIP, CIFP) (user, 28 Oct): the previous, the one
  in force, the next. Purger removes the others; a publication never removes the cycle in force. **Procedures read by
  hand, EAD or OCR are outside this rule**: kept whatever their cycle (§ 4.2).

### 6.2 State of a row (computed, never typed)

Fields: `cycle` (of the thing), `fetched { at, bytes, files }`, `built { at, parserVersion, inputs (fingerprint), counts }`,
`published { cycle, at, parserVersion, by, format }` (read through `aerodb.publication()`, INTEGRATION § 2; `by`, the trigram
of the build, from the zone's `meta.json` once the builders write it; `format: 'whole'` for a zone still in the old whole
format, listed, never read: its row says « format ancien » and Construire rewrites it), `unpushed` (built or committed, not on the
remote). One pill, by priority, the others in the detail:

1. **« Cycle dépassé »** — the published cycle is older than the cycle in force (amber; red past its end + 7 days).
2. **« Nouveau cycle »** — the next cycle's source is available and not built.
3. **« Parseur ancien »** — published `parserVersion` below the builders' current one (`AeroCatalogue.PARSER_VERSION`, equal to
   V2's `SiaBase` version until the builders of D5; read, never written in the module). The pill measures the PUBLISHED base: when every fed zone whose published version is old has been rebuilt here (the launcher's `base/status` says it `up-to-date` with a `parserVersion` at least the constant), the row reads **« À publier »** (`unpublished`, SOG-0510) instead; without the status, or with a zone whose state is not read, it stays « Parseur ancien ».
4. **« Source plus récente »** — downloaded after the last build, or the inputs' fingerprint changed.
5. **« Non publié »** — built here, not on the repository.
6. **« Périmé »** — a procedure read by hand, EAD or OCR whose cycle is no longer in force (amber, with « Relire »): still
   read by every device, never removed.
7. **« À jour »** (green).

Ages follow V2's rules (AIRAC sources against the cycle in force, anything else after 28 days).

**Which zones date a base line** (SOG-0026, AeroDB lot C f089178f5, 5 Nov 2026). GeoNames, the relief and openAIP feed every zone and
carry no AIRAC cycle: the oldest folder of all the fed zones made the base line « dépassé » everywhere. `publication().base[zone]` now
gives `cycleSource` (`sia` France, `nats` United Kingdom, `enaire` Spain, `null` otherwise). The stale-cycle state compares **only the fed
zones whose `cycleSource` is not null**, each against the cycle in force; the line names the oldest dated source once (« à cause de SIA
France »). A line none of whose fed zones is dated reads « datée du <at> », never « dépassée » (`baseOf` gives `dated`, `cycle`,
`oldestSource`). A reader older than lot C gives no field: no zone is dated, nothing is said stale. An unknown or hostile source name
reads as « not dated ». Case L27.
### 6.3 End of cycle

When the published base or `proc/` is older than the cycle in force, or the cycle ends within 3 days with nothing
published for the next: **on every device**, an amber line of the Status block, drawn by the frame (« Base aéronautique :
cycle 2610 dépassé, à reconstruire pour 2611 », or « … : le cycle 2611 se termine le 25/11, rien de construit pour 2612 »;
INTEGRATION § 1.4): nothing to press on a phone; **on a workstation** with a launcher at the Full level it leads to
`#data`, whose head shows « Reconstruire pour le cycle 2611 », which is « Tout mettre à jour » (its line « Cycle 2610 dépassé… » adds « — à cause de SIA France 2610 » when the late source is known, § 5.4). On a phone the module
opens **read-only** (no verb), by its address `#data` or the line « Maintenance » of Settings › Administration (ergonomics
session, 29 Oct: useful to see the coverage on the road); it has no tab in the phone's bar.

### 6.4 The gap between the workstation and the repository

One phrase per row: « identique au dépôt »; « le dépôt est plus récent (2611, publié par ABC le …) »: Télécharger here is
not needed, the workstation's own outputs are behind; « ce poste est en avance (non publié) »; « absent du dépôt ». A
publication by anyone updates everyone (user, 28 Oct); the gap is what the screen shows instead of a lock.

### 6.5 Grey buttons and their reasons (four languages each)

| Reason | When |
|---|---|
| « Il faut le lanceur du poste » | Télécharger, and any Python build, without a launcher |
| « data/ n'est pas un dépôt git » / « sans dépôt distant » | Publier on a launcher; link to Settings › Accès |
| « Votre trigramme n'est pas réglé » | Publier (the commit author, `[A-Z0-9]{2,5}`) |
| « Accès au dépôt non réglé » | Publier without a launcher and without the device's GitHub access |
| « pypdf manque : l'assistant de première installation l'installe » | Construire of eAIP, VAC points, aircraft; a link to the first-install assistant (`apps/settings/premier_lancement.html`, a V2 page served by the launcher) as long as it exists — to be ported (ROADMAP D8) |
| « Rien à télécharger encore » | the source has not published the cycle |
| « Aucun fichier trouvé dans Téléchargements » | SIA, NATS, CIFP picked up; « Choisir le fichier… » beside it |
| « Une autre opération est en cours » / « hors ligne » / « disque plein » | any |
| « Ne nourrit aucune zone de la couverture » | a base source whose zones were removed |
| « Mise à jour de la suite en cours : réessayez après le redémarrage du lanceur » | any job start during an update of the suite (409 `updating`) |
| « Une construction est en cours : publiez quand elle est finie » | Publier of the base during a build (the launcher would keep `sia/base/` anyway) |
| « Le cadre ne sait pas encore publier la base : mettez l'appli à jour » | Publier when `ctx.data.sync.gesture` is not `true` (never a pass without the gesture) |
| « Rien à publier » | Publier when the workstation has no file changed and no commit to send (`sync-status`) |
| « OCR manque » | Construire of a State whose pages are drawn (UK STARs, Belgium, Georgia), the EAD line and « Relire » |
| « Pas d'identifiants EAD » / « Mise en page inconnue pour cet État » | the EAD line (the outcome per State from the catalogue's `eadStates`) |

## 7. Reads and writes

- **Reads**: aerodb's four calls only (INTEGRATION § 2) — `coverageByState()` (the States' list of § 3.2), `publication()` (what is published, without loading the data),
  `zones()` (every known zone, for « Ajouter un pays »), `sources()` (the **catalogue**: groups, zones fed, how each source
  is fetched and built, links by cycle, licences, statuses, `eadStates`, the file-name readers); never `sia/base/`, `proc/`
  or `AircraftDB/` directly, never aerodb's files; the workstation's state through `ctx.launcher` (INTEGRATION § 1).
- **Writes through `ctx.data`** (policy `cache`, never synchronised, never in a backup): `cache/data/personal.json` (`{ certified, sources, updated_at }`: the personal-use
  certification box ticked on this workstation, SOG-0162 (SOG-0079 before: one box per source); written at each tap, read once per opening, an old `{ sources }` document migrates), `cache/data/coverage.json`
  — **with a launcher the box is HELD by it** (SOG-0238, AeroDB 3dcc5e780; `data/local/personal_use.json`, `GET` / `POST /__setup/personal`, declared in the module's `launcher.routes`): at the opening the box shows the launcher's file (`readLauncherTick`); **nothing is posted at the opening, ever** (SOG-0834: the old migration `POST { certified: true, migrated: true }` is gone; the cache ticked and the launcher without declaration show an EMPTY box); each click posts the strict body `{ certified }` and the launcher's answer is the truth (a refusal puts the box back, `tickRefused`); an older launcher (404) or a paired device (403): the page's own setting, as before. `base/fetch` and the other jobs still carry `personal: [sources]` from the page (the launcher side is not done). Limit: a script of the same origin can call the write route too. **SOG-0834 — the box can be ticked while the launcher has no declaration**: when `readLauncherTick` got no boolean at the opening (no launcher, an older one, a paired device, a failed answer: `S.tickLauncher` false) the box is the cache of the page and `setCertified` wrote only it, while the guard of the launcher (`personal_use.guard`) empties the `personal` the page asks. The click now tells the launcher even then (its answer, when it comes, wins and `S.tickLauncher` becomes true); **when the launcher says that a country waits for the tick while its declaration was not read, the box is drawn EMPTY whatever the cache says and « Mémorisé… » is not written** (`status.js`, case L243); and the state of a country that waits for the tick (`awaitsTick` of `base/status`) is the LAUNCHER's word, never the box's: the page reads it as it comes (a country whose only files on the workstation are those of personal-licence sources, the launcher's tick missing, is `stale` with the one reason `personal-undeclared`, never buildable, whatever its last state — a failure included — and counted among those that wait for the tick; « Tout mettre à jour » does not take it, and when only such countries are left it is off with the sentence « n zones attendent la coche d'usage personnel » and « Aller à la coche »). The launcher on its side never sends such a country to the build page (`base/build`: it leaves the offer, is said in `awaitsTick` of the result, nothing is written « failed » for it; refused with `awaits-tick` when nothing else is left). Cases K1438, L241.
  (`{ zones: [id], updated_at }`) and `cache/data/journal.json` (`{ ops: [{ at, set, verb, zones (the base) | items (any other set), seconds, result, built,
  failed, job, reason? }], updated_at }`, the last 50 operations, newest first; a job found already ended at the opening is
  written once, by its id). Nothing else.
- **The outputs** (`sia/base/`, `proc/`, `sia/vfr/`, `AircraftDB/`, `sia/mora.csv`) are never written through `ctx.data`
  (its batch is for records, not for 20–60 MB of generated files): on a workstation the launcher writes and commits them;
  without a launcher `ctx.publish` commits them, one commit per zone or per cycle of `proc/` (INTEGRATION § 1.3).
- `meta`: `{ id: 'data', apps: ['pilot'], level: 3, title, reads: ['cache/data/'], writes: [{ prefix: 'cache/data/', policy:
  'cache' }], launcher: { routes: ['regen/'], read: ['sia/', 'proc/', 'local/', 'AircraftDB/'] }, publish: ['sia/base/',
  'proc/', 'sia/vfr/', 'AircraftDB/', 'sia/mora.csv'], files: [… the Worker script included] }` (`frame/INTEGRATION.md`
  § 15). **Until the other verbs exist** the declaration stays the narrowest: `launcher: { routes: ['regen/job',
  'regen/verbs', 'sync-status'], read: [] }` (declaring a job's route declares its cancel, frame f70eba426; `regen/verbs`
  for the verbs this launcher knows; `sync-status` for the count before « Publier »).

## 8. Without the launcher

- **Shown**: everything that is published (cycles, states, gaps), the coverage, the journal.
- **Possible**: Construire from files the user picks (the SIA zip, an openAIP export, the CIFP zip…), in a Worker with the
  base's JavaScript builders; Publier through `ctx.publish` (the device's GitHub access, the token never leaves the frame):
  one commit per zone, a conflict said (« Quelqu'un a publié pendant l'envoi : relancez ») and resumed from where it
  stopped.
- **Not possible**, said on the screen in one sentence under the head: « Sans le lanceur, l'appli ne peut pas télécharger
  les sources (les sites ne le permettent pas à une page web) : choisissez le fichier, ou utilisez le poste. » Télécharger is
  grey with its reason; the Python builds (eAIP, VAC points, aircraft, EAD) too.

## 9. DOM contract (for the tests)

- Head `[data-data-head]`, cycle `[data-cycle-now]`, runner `[data-runner="launcher|none"]`, end-of-cycle notice
  `[data-cycle-alert]`.
- Coverage `[data-coverage]`, its checkboxes `[data-zone="<id>"]`.
- « Tout mettre à jour » `[data-verb="all"]`.
- Group `details[data-group="base|proc|aircraft|weather"]`; its overflow fold `[data-more]`.
- Row `[data-set="<id>"]` with `data-state` (`absent` « Absent du dépôt », `stale-cycle`, `new-cycle`, `parser`, `source-newer`, `unpushed`, `outdated`, `stale-age` « Plus de 28 jours » for a set without a cycle, `ok`),
  `data-cycle`, gap `[data-gap]`, reason `[data-reason]`; buttons `[data-verb="download|build|publish|purge|update"]`
  (`disabled` when grey); running bar `[data-running]`, « Arrêter » `[data-verb="stop"]`.
- EAD line `[data-set="ead"]`, field `[data-f="icao"]`, button `[data-verb="ead"]`.
- An aerodrome read by hand, EAD or OCR `[data-aerodrome="<ICAO>"]` in the detail of its row, `data-state="outdated"` when
  its cycle of origin is no longer in force, buttons `[data-verb="reread"]` and `[data-verb="remove"]` (« Retirer »).
- Journal `[data-journal]`, entries `[data-op]`.

**One certification box unlocks every personal-licence source** (SOG-0162, user: « on a besoin d'une seule coche « je certifie utiliser les données pour mon usage personnel », et ensuite tu déverrouilles tout » — replacing the box per source of SOG-0079): « Je certifie utiliser les données pour mon usage personnel » (`input[data-certify]`, `S.certified`) heads the personal-licence block of the build panel; the sources it unlocks (ENAIRE, NATS, AirNav, X-Plane… — those a ticked zone uses, `PERSONAL`) are listed below it as lines (`[data-personal-row]`, with `data-xplane-hint` for X-Plane), not as boxes. Ticked, `base/fetch`, `base/build` and `base/pickup` receive **every** personal source of the ticked zones in `args.personal` (`personalPicked`); it is a setting of the workstation, written at once in `cache/data/personal.json` (`{ certified, sources, updated_at }`; `sources` is kept for an older page), found ticked at the next opening, and the line « Mémorisé » (`data-personal-kept`) says so. **Migration**: a document of before (`{ sources: [...] }`, no `certified`) with one known source ticked reads as the box ticked (`keptPersonal`). **Guard, not negotiable by the box**: what is proprietary (X-Plane, EUROCONTROL) stays read on this workstation only — never in the published base nor an export, ticked or not; the « Sources et licences » page says it per source (frame/aerodb SPEC § 5 sexies). Case L32.

**The certification keeps the LIST of the sources it covers** (SOG-0883, the ergonomist, 9 Dec 2026: « une licence acceptée en silence n'est pas acceptée »): `S.certSources` (the identifiers of the sources, `cache/data/personal.json` `sources`, and the file of the launcher `data/local/personal_use.json` `{ certified, at, sources }`). A source ADDED later to a ticked country, or the source of a country ticked since, is not covered: it is not sent (`personalPicked` keeps the covered ones only, and the launcher's guard `personal_use.guard` too), its reading waits, and the box comes back UNTICKED as « Je certifie aussi utiliser {noms} pour mon usage personnel », naming only the new one(s) with their licence, with one line « Source ajoutée depuis votre certification. Elle n'est pas lue tant que vous n'avez pas coché. » / « Sources ajoutées … Elles ne sont pas lues … » (`data-personal-added`; it does not repeat the name, the box and the list say it); the sources already certified are neither listed nor asked again — one discreet line under the list names them (« Déjà certifiées : {noms}. », `data-personal-done`, secondary tone; none when nothing is certified yet). Ticking covers the sources already certified AND those the ticked countries propose; **unticking removes the whole certification and says what stops** (a notification with the words of the box: the sources are no longer read by the build). An old boolean (the cache of the page, a file of the launcher with no list, the boxes per source of SOG-0079) covers the sources present on the day of the migration (those this version knows, or those the cache kept); a launcher of before (strict body `{ certified }`) refuses the list: the page gives it the box alone and keeps the list in its cache. The list is bounded (60 identifiers of the form `[a-z0-9_-]{1,40}`), the guard lets a `personal: true` (Little Navmap) as it was. Cases L275, L276.

**The corrections of the types (SOG-0882, `corrections.js`).** In the Aircraft group, between the panel of the types and « Fiches publiées », a card holds the fold « Corrections (n) » (`data-corrections`, key `corr`; absent when `aerodb.overrides` is not offered). The summary says the count and, only when some wait, « · k en attente de la mise à jour de la base ». Open, it reads `aerodb.overrides().read()` (once per mount, again at each opening and at each `change` of aerodb; never kept past it) and draws: the names in use (a line « NAME → CODE · AUTHOR, dd/mm » — the author and the short day in the secondary tint, an alias having no sheet to read them on — and its « × », an add line « name → code + » with « Dans la base : … » under it while the code is typed) then the types corrected (a line « CODE · name » whose title opens the sheet; the name is the corrected one, otherwise the one of the base). A line carries the tag « en attente » only when it waits (nothing is written for an applied one). The sheet: name, ICAO class (free field, 3 signs), wake turbulence and wing (closed lists whose first choice is « — (base : …) »); an empty field leaves the value of the base, shown as the waiting text, and « Base : … » is written only under a filled field. A refusal (`check`) is said under its field and as the cause of the grey « Enregistrer » (twice, no more), the cause right under the « Enregistrer / Annuler » row and « Retirer la correction » below it. The chevron of the fold shares the line of its title. Writes pass `expect` = the revision read: a changed file refuses, writes nothing, keeps what was typed (`data-corr-changed`, « Relire et reprendre »). A station that cannot write says it once (`data-corr-ro`) and greys the gestures. Saving does not start the update of the base: the notification « Correction enregistrée : appliquée à la prochaine mise à jour de la base. » offers the existing gesture of the Aircraft panel (« Construire ») when it is active. Cases L277, L278.

## 10. Invariants

1. Nothing from X-Plane, Navigraph or Little Navmap (nor from a personal-use licence) in a published file **by default**: only
   on the owner's explicit declaration, the ticked source with its line « À cocher seulement si le dépôt de données n'est
   utilisé que par vous » (user, 29 Oct 2026); published to the private repository only.
2. No publication and no purge without its plan and one answer.
3. The cycle in force is never removed; three cycles kept for what a cycle's builder makes; a procedure read by hand,
   EAD or OCR (`proc/manual/`) is never removed by the module's own operations (it turns « Périmé »): only by the owner's
   explicit « Retirer ».
4. One operation at a time per workstation (a build's zones run in parallel inside it, § 5.4); a failure of one set or
   one zone never stops « Tout mettre à jour ».
5. No `fetch`, no storage of its own, no token handling in the module: `ctx.launcher`, `ctx.aerodb`, `ctx.data` and the
   frame's publication service only.
6. No path, URL or command comes from the page to the launcher: data-set ids and verbs from a fixed list, arguments
   validated by the launcher (cycle, ICAO code).
7. ICAO and EUROCONTROL data are published only to the private data repository, never to the public site; a source whose
   licence forbids it has no row (DFS).
8. EAD: one aerodrome per gesture, never scheduled, credentials never leave the launcher.
9. The data are common, the coverage personal: the module never removes a zone another workstation publishes.
10. Compiling and using stay apart: the module orders builds, the reader uses; the builders never publish, they return
   files that the launcher or the frame's publication service writes.

## 11. Files (refactor R-S8)

The module is split by responsibility; no rule changes place without the case that pins it, and every file is listed in
`meta.files` (case I26: a pilot offline before ever opening the screen can still load it).

- `module.js`: the entry. `meta`, `mount` / `unmount`, the event handlers (click, change, input, toggle, key, aerodb change)
  and the operation picked by a click (`opOf`); nothing is drawn here.
- `state.js`: the state of the mounted screen (`S`, one writer: `setState` at mount and unmount; the other files change its
  fields, never `S` itself), and the small kit every file uses (`esc`, `tt`, `lang`, `li`, `count`, `kind`, `ask`, `frozen`,
  `busyNow`, `catSource`).
- `screen.js`: the read-only screen and what it reads. `load` (what aerodb publishes) and the launcher's verbs, head,
  coverage and its States, « Ajouter un pays », the rows of the groups, the journal (drawn and written), `render`.
- `panels.js`: draws the set panels and never starts a job. Selection, choices, verbs, the running line, results and their
  summaries (`SUM_KINDS`, the pickup's lines included), `redrawPanel`, `renderBuild`.
- `zonemap.js`: the map of the zones to tick, on the shared map base (the frame, the persistent MapLibre host of each panel, tones,
  « Recentrer »); writes nothing but the module's selection.
- `follow.js`: follows the launcher's jobs and draws nothing. Start, follow, settle, refusals, the one end (`finishOp`), the
  one plan (`finishPlan`), the pickup of a downloaded file.
- `publish.js`: the shared « Publier » panel and the state of `data/` it reads (`sync-status`).
- `chain.js`: « Tout mettre à jour » (plan, one question, the chain, its end); starts its operations through follow.js and
  draws its own card only.
- `texts.js`: the texts `[fr, en, de, es]`, one table.
- **One writer per shared field** (R-S10): the other files only read them; case I29 fails when another file of the module
  writes one (an assignment or a mutation of one of its fields).

  | Field | Written by | States and passages |
  |---|---|---|
  | `S` | `state.js` (`setState`) | `null` → the mounted screen (mount) → `null` (unmount) |
  | `S.run` | `follow.js` | absent → `{ phase: 'running', t0, ctrl, set, verb, dry, args }` (a start) → `phase: 'stopping'` (« Arrêter ») → absent (its end, or a refusal) |
  | `S.result` | `follow.js` | `null` (a start, a plan stopped or asking) → `{ set, verb, out }` (an end) or `{ set, verb, refused }` (a refusal), or a plan's result |
  | `S.chain` | `chain.js` | `null` → `{ phase: 'asking', runs, rows }` (the question) → `{ phase: 'running', runs, i, verb, stopped, rows, t0, job }` → `phase: 'stopping'` (« Arrêter ») or `'publishing'` → `null` (its end) |
- `model.js`: the façade of the pure functions, `export * from` the files below and nothing else; the screen files import
  it as `M` and the cases import `/modules/data/model.js`, both unchanged. The files under it hold no state, no DOM and no
  call out, and never import a screen file:
  - `model_screen.js`: cycles and dates, the state of a row, coverage and zones, the rows and groups of the screen, the
    State lines;
  - `model_sets.js`: `SETS` and the verbs (known verbs, `setGate`, the arguments of a job, a job's view read and
    normalised), the bulk States, `own` and `num`;
  - `model_results.js`: the end of a job read for every verb (outcomes, `refusal`, the pickup's split and zips, the
    sheets' plan) and the journal entries and list;
  - `model_chain.js`: « Tout mettre à jour » (its sets and verbs, a verdict, the stale groups, its entry);
  - `model_map.js`: the zones map (tones, approximate outline, the rings read in one piece, the features for the base);
  - `model_publish.js`: « Publier » (state, counts, outcome, entry).
  - `model_kit.js`: the private helpers shared by several of these files; the façade does not export it, so the
    names `model.js` exports stay those of before the split (one name, one file).
  - `model_inventory.js`: the data inventory (§ 12): the launcher's answer read through closed lists, seven rows, a total; not
    re-exported by the façade (its names are its own).
  - `inventory.js`: the folded card of § 12: draws it, reads the launcher once when it is opened, and carries « Ranger les sources brutes » (§ 12.1); it writes nothing itself.

### 5.11 The coverage table by country (SOG-0174)

> **Reading note (13 Nov 2026, SOG-0229, lot 4):** the block is now inside the one fold « Détail de la base » (§ 3 item 9), no longer a fold of its own under the groups.

A folded block « Couverture par pays » (`details.d-covtable`, `covtable.js`, pure part `model_coverage.js`), under the groups and above the inventory; **it reads nothing until opened** (`launcher.job('regen/job', { set: 'base', verb: 'coverage', args: {} })`, the contract of `frame/aerodb/INTEGRATION.md`: no argument, one answer for every zone, about 1 s, read-only, refused with a 409 while another job runs → « occupé » and « Relire »; unreadable → « n'a pas pu être lu » and « Relire »; closing the block drops the read, opening reads again). Without a launcher, or with one that does not list `base/coverage` in `regen/verbs`, the block says so. **Seven columns at most on screen**: the country (a button that unfolds it) and **Points, Voies, Espaces, FIR, Procédures, Sol**, each a number (the count of the last published cycle; for procedures and ground, the aerodromes held) or « non » for 0 — the contract has no « unknown » in a count; the sort is the common block `frame/lib/sortlist.js` (SOG-0498): each heading is a 44 px sort button (`aria-sort`; the same button reverses; the country goes up first, the numbers down first; a count of 0 (« non ») is a value, sorted as the number 0; ties by country name), the default order is the country ascending, the chosen order is kept on the device (`cache/sort/coverage.json`) with « Remettre l'ordre »; in a container of 700 px or less the table is replaced by a list (one line per country, the six numbers, the same unfold) and one « Trier » button opens the panel of column and direction — no sideways scroll. Cases L164–L168. **The detail of a row** (a country unfolded, `aria-expanded`): the cycle and the parser version, « n terrains · n balises · n points VFR », the **sources read** (`sources.present`) each with the catalogue's licence, publisher and credit (`catSource`: `lic`, `pub`, `credit`), and the sources declared but **not read yet** (X-Plane and MORA, declared for every zone, are not listed as missing). **Untrusted**: zone ids `^[a-z0-9_-]{2,12}$` and 90 at most, source ids from the closed list of the contract (others ignored, ten per array), counts integers ≥ 0 bounded (anything else is 0), cycles `YYYY-MM-DD`, booleans strict; everything is drawn by `esc`. Case L67.

## 12. The data inventory (SOG-0010, lot E2)

What « data » covers on this workstation, in one folded card at the foot of the screen (before the journal), for the administrator
(`frame/settings/DATA_MAP.md` is the reading it comes from).
- **Seven lines, in this order**, each with its size, its tracking and its writer: the data repository (`data/`), `data/local/`,
  the raw SIA sources (`data/sia/*.xml`, `*.zip`), the device's copy (in the browser: no size here), the suite's working folders,
  Downloads, the backups left at the root (`data_avant_…`, counted).
- **Tracking** is git's answer, never a guess: « suivi » (tracked), « local » (inside `data/` but ignored: never published),
  « hors dépôt » (outside the repository), « état inconnu » (git did not answer). A size cut short says « au moins ».
- **Read once, when opened**: `GET data/inventory`, a workstation route (declared in `meta.launcher.routes`; refused for a paired
  device and for the relay); a card folded is never read. Opened again after a closing, it reads again. An answer that is refused,
  absent (an old launcher, 404) or unreadable says « inventaire illisible » and invents no line.
- **Read only, text only**: the launcher answers names of places, numbers and closed words (`tools/data_inventory.py`): never a
  file path, a file name or a content. Every field is read through a closed list (audit 157): an unknown state reads « inconnu »,
  an unknown id is dropped, a hostile text is never markup. The reading has no link and no write; the only action is § 12.1.
### 12.1 « Ranger les sources brutes » (SOG-0030)

The launcher's verb `base/move-sources` (`{ dry?: true, undo?: false }`, `tools/regen/base_sources.py`, DATA_MAP § 4 and § 6.2) from the card.
- **Shown only if the launcher knows the verb** (`regen/verbs` lists `base/move-sources`: the reading of the verb list lets a hyphen through, `^[a-z]+/[a-z-]+$`);
  otherwise the card stays read only. Two buttons: « Ranger les sources brutes » and « Remettre à leur place » (undo: the launcher's manifest is read backwards;
  with no manifest the plan says « rien à remettre »). Workstation only: a paired device or the relay is refused by the launcher (403), said.
- **Always the plan first** (`dry: true`, sent explicitly): ONE question with the number of files, the total size and the files by **name**, size and cycle
  (eight at most, « … et n autre(s) »), never a path. Nothing to move: said, no question. No: nothing runs. Yes: the same verb with `dry: false`, then the
  result: moved (count, size), already in place, kept (git tracks the old one: kept, never deleted for every workstation), refused (conflicts and failures,
  each with its reason from a closed list: `present`, `different`, `missing`, `unsafe-path`, `too-large`, `sha-mismatch`, `write-failed`, else « raison inconnue »),
  and the reason of a partial / cancelled run. The inventory is then read again: the line of the raw sources changes place.
- **Refused**: while an operation runs (`busyNow()`, which counts the plan and the question: one operation at a time, the buttons go grey and say why), while a
  merge is pending in `data/` (`GET sync-status`, `merging`; checked before the plan and again before the run: no job starts), and by the launcher (403 paired
  device, 409 another job, 400 / 404 / 501 verb unknown, else failed). The launcher's own text is never shown.
- **Read through closed lists** (audit 157): `moveView(final)` keeps names by a character rule (`^[A-Za-z0-9_ .()+-]{1,120}$`, else « ? »), a cycle by a short rule, bytes
  as bounded whole numbers, forty files at most; no path, no free text. Cases: L29 (every state, with its counter-test).
- **Cases**: K67 (the Python inventory on a test repository), I36 (the route: the workstation only, seven places, nothing written),
  L26 (the card: folded, one read when opened, the seven lines, unreadable said, a hostile answer).

- **SOG-0186 retaken + SOG-0228 (d) (10 Nov 2026, 17:25 refusal: « mettre le chevron d'ouverture sur la ligne même, et réduire le bouton, voire le remplacer par une url ! »)**: a pack's line is its `summary` — the chevron on the line itself, the switch (a box alone: the name is not its label, so a tap on the name unfolds instead of adding the whole pack), the name and the counts, and « Mettre à jour (n) » as a **discreet link** at the right (`.d-link`, no filled button; it wraps below the name at 390 px); a theme's line is the same. No more « Pays (n) » line nor `.d-packact` line below the pack. Cases L66, L68.

- **SOG-0315, item 4 (13 Nov 2026): the French aircraft register has a place: a fold « Registre français des aéronefs » under « Vu par le poste »** (`registry.js`, `later.js`; cases L126, L127): state from `base/cycle.local` (`registry_fr`) or from the deposit just made, the DGAC page as a link, « Choisir le fichier… » (`base/upload`, the launcher recognises the CSV by its header), the number of registrations read, a refusal in words; `#data?registry=1` opens it (see DECISIONS 13 Nov 2026).
- **SOG-0262, lot A (12 Nov 2026): the map, the country groups and the country sheet replace the flat zone list, « Seulement les périmés », « Tout désélectionner », the selection line and the rectangle selection** (see DECISIONS 12 Nov 2026; `countries.js`, `model_countries.js`, `packs.js`, `zonemap.js`; case L88). Wherever this SPEC speaks of a selection of zones (`S.ticked`, « la sélection », `data-build-zone`, `select-stale`, `select-none`, `data-selection-line`), read: the whole coverage (the top button) or the countries of one group (the group's « Mettre à jour »).
- **SOG-0229, lot 1 (11 Nov 2026): the base panel opens on its state** (`panels.js` `stateHeadHtml`, `update.js` `updateScope`; case L83; replaces the one-line balance of SOG-0180 and its list filter, `data-balance` / `TX.balLine` are gone): see DECISIONS 11 Nov 2026. The sentence `data-state-head` (cycle + effective date, five counts: upToDate, rebuild, failed, waiting, unknown), the number that unfolds `data-state-zones` in place, the one `data-verb=update` button (whole coverage, or the selection when partial), its plan line `data-update-plan`, its notes, the progress and the final summary under it.
- **SOG-0228 (10 Nov 2026), the minimum before the redesign (SOG-0229)**: (a) « Paquets de pays » is a `details` (`.d-packs-fold`, `S.packsOpen`) folded when the screen opens, kept as the pilot leaves it, the themes and the « Pays » folds folded as before; (b) a tap on a number of the balance (`setZoneFilter`) that is to rebuild or failed **ticks those zones** (`S.ticked` = the group), reduces the list to them, scrolls to « Zones de la couverture » (`scroll-margin-top`, after the redraw) and writes one line under the title (`TX.balLine`: « 3 zones à reconstruire, cochées ci-dessous : « Mettre à jour » s'en charge. »; waiting, up to date: the line only, nothing ticked); (c) under « Zones de la couverture (n) » a note says what the number counts (`TX.zonesNote`: the zones the base covers on this workstation, n of the m the suite knows); (d) see SOG-0186 above. Case L76.

- **SOG-0230 (10 Nov 2026), « Publier » after a build**: with nothing to send (no change, no commit ahead) and a last pass that pushed, the state line says **« Tout est déjà publié : les commits de la construction sont partis à {d} »** (`data-publish-state="clean"`, instead of a bare « Rien à publier » and a « Dernière publication » line); a publication whose commits were already made by the build (`committed: 0`, `ahead` > 0 before the pass) says **« Envoyé : n commit(s) déjà fait(s) par la construction. Fichiers reçus : r »**, never « Fichiers commités : 0 » alone (`out.sent` = what was to send before the pass). Case L77.

- **SOG-0237 (11 Nov 2026), EUROCONTROL workbooks by hand** (case L78; AeroDB 6dc9c5a1e): the « Route (RAD, points FRA) » row has « Choisir le fichier… » (`data-zone=route`); the launcher recognises `RAD_AAMM_v<n>_<m>.xlsx` and `eurocontrol-airac-AAMM-fra-points-<texte>.xlsx` by their content (source `eurocontrol_rad`, kind `rad`|`fra`, no zone) and puts them where `route/import-rad` reads as Downloads; the screen then chains **the import of the row** (`startRoute`: the plan, the inline question), never a zone job. The row also says where to create the free account (EAD Basic page, direct link).

## 13. « Planches » (Maintenance › Cartes, `#data?view=planches`)

The page where the owner of the workstation checks that each published chart (visual approach, approach, departure, arrival)
lies where it should on the map, and corrects it. Launcher's computer only. The visual contract is `maquette/cartes_v2_*`.

**State: not delivered.** The page reads a contract that AeroDB has not delivered yet; the cases play a stub of it. With today's
AeroDB (no `chartQueue`: versions mixed) the page says that it is newer than the rest of the application loaded on the computer, offers « Recharger » (`window.SogFrame.reloadApp`) and, in grey,
to report it if the message stays; the help fold stays. Without a launcher of its own, it says where charts are checked; a queue without `chartVerdict` shows the charts with the writing gestures off and
their cause written.

**The tour of the found tracks** (ergonomist, 21 Dec 2026; the user: « comment refaire le tour sur les tracés, pour les vérifier ? calage != tracé »). A SECOND group of chips, « État des tracés »
(`TRACK_CHIPS`: `tracks-todo` « À juger », `tracks-good` « Bons », `tracks-bad` « Faux »), under the calibration chips, on ONE line (the visible word is « Tracés »; the screen reader hears the name « État des tracés »: a second row of chips pushed the first chart of the queue off the 1280 × 800 screen, case L1444): the same list, the same groups by airfield, ONE tour at a time (`V.chip` is unique: choosing
a chip of one group turns the other off). A page is under « Bons » / « Faux » by `card.tracks`, under « À juger » by `card.tracksFound === true` with no verdict (`trackChipOf`); a page with no found
tracks, a page without a grid and the sheet of a plan are in none. `tracksFound` is a NEW boolean of the queue card (AeroDB’s closed form: present only when true, never `false`, independent of `tracks`; produced by
`tools/charts_queue.py` from the file of the reader of this workstation (no bound cuts the queue: EVERY VAC of the workstation counts; see « The cold start » below); read by `frame/aerodb/chart_pages.js` `queueCard`, which refuses the card for any
other value or on a plan sheet). **Limit, accepted by the ergonomist**: on a workstation with no local reader, « À juger » counts only the tracks read on this workstation (the tracks of the author’s batch are
in a review file read per aerodrome, not by the queue). Entering the tour ticks the layer of the found tracks and it STAYS ticked on leaving (nothing hidden to restore); the sentence « Cochez « … » pour juger les
tracés » comes back only if the pilot unticks it. In the tour: « Suivante à juger » (only under « À juger », as « Suivante à vérifier » only under « À vérifier », and neither is drawn when no chart is shown under the chip: nothing to reach, the sentence of the empty list says where the charts are — it is said whenever NO chart line is shown, the fold of the pages without a grid below it does not replace it; K2, 23 Dec 2026, case K2382); the block of the tracks and its two gestures come BEFORE
the calibration block (no scrolling at each page); a verdict on the tracks that takes the page out of its chip opens the next page (the rule of the calibration tour: the next one is computed before the write), « Annuler » puts the page back
and selects it again; outside the tour (a calibration chip is chosen) a verdict on the tracks advances nothing; a verdict on the CALIBRATION in the tour does not move the page (it stays under its chip, its plate is read again).
**The cold start** (ergonomist, 21 Dec 2026). The launcher remembers, for as long as the file does not change, which pages of each PDF hold found tracks (`_FOUND` in `tools/charts_queue.py`: key = real root of the data + sha256, value = signature of the file (size, date, inode) + the pages; no route, no path). The FIRST build after the launcher starts (the memory of the root is empty) reads exactly ONE file and answers at once, so that the list of the calibration comes as fast as before the field (ergonomist, 21 Dec 2026); the next builds read the files they do not know within a budget of 0.5 s (always at least one file, in the order of the index) and says how many PDF are left in a NEW key of the answer, `tracksPending` (integer ≥ 1, present only when true; `chart_pages.js` `acceptQueue` takes it as an optional ninth key). The page draws the list and the calibration chips at once; while `tracksPending` is there the three chips of the tracks are OFF and carry NO count (never a zero, never a partial count: a card without `tracksFound` means « no tracks » only when the answer has no `tracksPending`), and ONE line under them says why: « Lecture des tracés : encore n cartes. » (the number goes down at each answer; the zone of the line KEEPS its height (44 px, empty) when the three counts come together, until the first gesture of the pilot (a chip, a filter, a chart, a verdict, « Réessayer ») closes it: nothing moves under the finger that aims at a chart, and no gap stays on a phone). The page asks again every 100 ms after each answer (measured: 250 ms → 8.8 s to the counts, 50 ms → 5.6 to 6.2 s on 361 cards) and redraws only the chips and the line: the list, the open chart and the scrolling are not touched. Two answers in a row that do not go down stop the asks; the line becomes « La lecture des tracés n’avance plus : encore n cartes. » (warning tint) with « Réessayer », which asks again. The asks stop when the screen is left. Cases K2250 (the memory, the budget, the field), K2253 and K2254 (the screen), K2255 (the real launcher, cold start of 361 fat files).
Never « relu » in this tour (« relu » is the word of the author’s batch, « jugé » the pilot’s). Cases K2250 (the field, producer and reader), K2251 (the tour, stubbed), K2252 (the tour against the real launcher).

**The fold** (`planches_model.js` `folded`; the ergonomist, 2 Jan 2027). Under « À vérifier », one folded line per airfield holds the pages that are
counted under no calibration chip: a page without a grid (`nogrid`), and a VAC or VACH page not calibrated, with no cause, that the reader of today has
read (`sightRead`) and where it found no chart title (no `sight`). A page of a VAC or VACH that the base names (`sight`) is never folded: without a grid
it is a line of « Non calées », counted. A page not read yet stays under « Non calées ». Never by page number. The fold says only what was read: « n
pages sans grille », « n pages sans titre de carte », or both numbers; the opened untitled page says « Titre de carte non reconnu : à caler à la main si
c’est un plan. », never « Sans grille ». Cases K3848 (the model), K3845 (the screen).

**What the screen does.** A queue at the left (chips « À vérifier · Non calées · Vérifiées · Refusées · Rééditées », type,
airfield search, « Suivante à vérifier », charts grouped by airfield, the current flight's first, one fold for the pages that are not to
calibrate),
the chart laid on the map at the right with the gestures « Calage bon », « Calage faux », « Caler à la main », « Passer »
(without a calibration: « Caler à la main », « Ce n’est pas un plan », « Passer »). « Caler à la main » is the main button on a chart with no
calibration and nothing automatic to expect (any cause but « pas lue »). A verdict, a calibration by hand included, moves to the next chart and
leaves a note with « Annuler ». The legend and the layers under the chart follow its kind (`planches_aids.js`, `LAYERS_BY_KIND`); a heliport with
no runway in the base gets a « H » at the position of its airfield (« Hélistation »). A gesture that judges is off, its cause written, while the chart is not shown. Below 720 px: the queue,
then the chart.
A block speaks of calibrating by hand only when « Caler à la main » is drawn (delivered verdict, page without grid). In the sentence of an empty
list, each chip name is a link to that chip, without quotation marks.

**Layers by ORIGIN** (ergonomist, 16 Dec 2026). A position from published coordinates is an aid (`procedures`, navaids, points, airspaces, the runway, the `published`
VFR points). A position taken from the DRAWING is on its own layer « Tracés relus de cette carte », lit, with its box: the reviewed tracks (`vacTraces`, painted by the
common painter `modules/maps/lib/trace_paint.js`) and the VFR points placed by hand (`origin` other than `published`). They were placed with the original
calibration of the chart, not with the pilot's: said in one grey line. An empty layer the pilot can fill stays written, off, with its cause (« Procédures du terrain :
aucune lue pour ce terrain. » with the link that reads the charts; « Tracés relus de cette carte : aucun. »). Reviewed tracks that did not come (`vacTraces`, a read of the launcher: data/local/charts/traces.json, made on the
workstation) leave the row written, off: « Tracés relus de cette carte : pas reçus du lanceur. », with the cause of the frame once the base keeps the `answer`; a busy
launcher says nothing and the page asks again, as for the reader's.
**The tracks the reader found** (ergonomist, 16 Dec 2026): `chartTraces` is called for every VAC and VACH; they are a second layer « Tracés trouvés par le lecteur,
à juger » with its own box, painted as `unreviewed` from page points, so they follow the calibration on screen (« Ils suivent la planche : ils
montrent la lecture, pas le calage. »). `none` and `not-computed` leave the row written, off, with its sentence (« pas gardés pour cette carte »). Not received: the
row says « pas reçus du lanceur. » with the cause of the frame (`ctx.launcher.state` on the `answer` the base keeps); the launcher refuses these reads
only when six of them already run or when it is suspended (update, merge): then nothing is said and the page asks again by itself every 5 s, one request at a
time, for the open chart only. No verdict is given on them and no list is drawn. The id of a
candidate comes from the reader: it is never written into the page. The reviewed tracks ask the painter for its look `check` (a NAME, never a colour here);
the legend swatch of each layer is the line pattern, drawn by `traceSwatch`. **The state is set on what is judged, and red is reserved to « faux »** (ergonomist,
21 Dec 2026; the user: « calage faux, les tracés s'affichent en rouge. illogique, c'est le cadre qui devrait être rouge »): the painter has three named looks, whose inks are the tokens of
the design — `check` (the reviewed tracks AND the found tracks judged good: ONE solid confidence line, `--sog-ok` green), `candidate` (the found tracks to judge: round dots in the warning amber, `--sog-warn`, the tint of « à vérifier » — the ergonomist refused a grey that gets lost on a chart full of grey and black ink) and `wrong` (the found tracks judged wrong: `--sog-err` red WITH the pattern `cross`, a solid line struck across by short ticks — never the colour alone). The found tracks
keep their one row, whose words and swatch follow the verdict of the page (`legendFound` « …, à juger », `legendFoundGood` « …, jugés bons », `legendFoundBad` « …, jugés faux »); « relus » stays
the word of the workshop's batch, « jugé » is the pilot's. A calibration judged wrong (`status` `refused`) puts a dashed red frame (`paintFrame`) around the plate, said by a legend line « Cadre de la planche : calage refusé » (`legendFrame`: the state is called « Calage refusé » on this screen, one state one word); a good one says nothing.
The painter's looks for the Map's own ink (FAMILY_INK, `traceColor`, `traceInk`) did not move. Cases K2069 (the inks and the frame), L1404, L1456. The vertices placed by hand take the painter's `vertexStyle('check')` (ink, ring, size).
Cases L1404, L1442.
**No runway threshold** (ergonomist, 16 Dec 2026): when `runways` answers and holds no positioned threshold, the legend keeps a row, off, with no gesture:
« Piste : aucun seuil dans la base pour ce terrain. » (not for a heliport chart). Case L1445.
**The ground** (ergonomist, 16 Dec 2026): under a GMC, ADC or APDC the layer « Sol » (the Map's word) is painted by the Map's ground painter from
`aerodb.ground(icao)`, lit, with the OpenStreetMap attribution in the corner; the runway of the base stays ABOVE the ground; no network read from this page: without
it the row stays written, off, « Sol : pas lu pour ce terrain. Sur la Carte, ouvrez la fiche du terrain, puis « Sol ». », « Carte » being a link to the Map framed on the airfield
(`?app=pilot#maps?view=`, from the position in the base). Case L1443.

**Contract (`ctx.aerodb`)**

| call | answer |
|---|---|
| `chartQueue()` | `{ state: 'ok', built, airfields: [{ icao, name, lat, lon }], cards: [...] }`, or a state (`absent`, `busy`, `unavailable`, `no-launcher`, `paired`, `refused`) |
| `chartOriginal(sha256, page)` | `{ ok, bytes }`; the keys of the queue must be accepted |
| `chartVerdict({ sha256, page, icao, print?, verdict: 'good'\|'bad'\|'manual'\|'not-a-map', georef? })` | `{ state: 'ok', card, token }` (`card` null when the page is gone), or `{ state: 'busy' \| 'unavailable' }`, or `{ state: 'refused', reason: 'changed'\|… }` (AeroDB’s form; the page reads it through one function and still accepts the older `{ ok, … }` of a track) |
| `chartVerdictUndo(token)` | `{ state: 'ok', card }` (`{ ok }` for a track) |
| `chartTraces(sha256, page)` | `{ state: 'ok', traces: [{ id, state: 'unreviewed', kind: 'other', segments, arrows: [] }] }`, in page points, or `{ state: 'none' \| 'not-computed' \| 'busy' \| … }` |
| `vacTraces(icao)` | existing: the reviewed tracks, in longitude and latitude |
| `chartDeliveryPlan()` | `{ state: 'ok', repo, toExport, exported, delivered, localOnly (a COUNT: the verdicts that stay on this computer), entries: [...] }`, or a state (`no-repo`, `no-launcher`, `paired`: nothing is drawn; `busy`, `unavailable`, `refused`: said) |
| `chartWithdraw({ sha256, page, icao })`, `chartWithdrawUndo({ sha256, page, icao })` | `{ state: 'ok', card }` (a card whose delivered verdict is withdrawn carries NO `verdict`, `source` or `delivery` any more, but `withdrawal: 'todo'`; its `status` goes back to its automatic calage) or `{ state: 'refused', reason: 'no-delivered'\|'local-verdict'\|'exported'\|'unknown' }` |
| `chartDeliver()` | `{ ok: true, written }` (the entries of the plan, now in the export) or `{ ok: false, reason }`, `reason` in the closed list `busy`, `nothing`, `too-many`, `too-large`, `invalid`, `bad-file`, `unavailable`, `unwritable`, `no-repo`: one sentence per reason, none invented |

A card: `sha256`, `page`, `icao`, `kind` (`VAC`, `VACH`, `IAC`, `SID`, `STAR`…), `status` (`pending`, `uncalibrated`, `nogrid`,
`verified`, `refused`, `reissued`, `not-a-map`), `method` (`grid`, `publisher`, `points`, `manual`), `georef`
(`{ frame: 'bl', box: [x0, y0, x1, y1], corners: four [lon, lat] }`) or `null`, `box`; optional `print`, `name`, `runway`, `part`,
`dated`, `bytes`, `points`, `residualPt`, `controlled`, `cause` (six closed words), `verdictAt`, `previous`
(`{ sha256, page, bytes, georef }` for a reissued chart), `traces` (`not-computed`, `none`, `ok`). The calibration follows the chart,
not the AIRAC cycle. A page point is in PDF user space, origin at the bottom left. A `publisher` chart not judged may carry `gapPt` (our calibration is that many page points away, 3 at least) or `apart: true` (the two frames do not overlap), never both (SOG-1039): the line of fact of the publisher is extended with it; the chart stays « to check », laid and judged as before; a chart calibrated by hand or judged never says it.

**« Livrer mes verdicts » (first « Livrer mes calages »; `planches_ship.js`, visual contract `maquette/livrer_v2_*`, ergonomist’s « bon » of 15 Dec 2026).** One line under
the title of the queue: the live count of the proofread verdicts that wait to be delivered (« n calages relus attendent d’être
livrés »), one button; the button shows what will be written in the export (airfield, page, action), then writes it. The two buttons of that list (« Enregistrer l’export », cancel) stand ABOVE it and stay on screen, and the list scrolls by itself. The head of the pane (this block, the filters, « next one ») stays in place: only the cards scroll (the user, 16 Dec 2026). Once written, a
floating note says « Export enregistré. » with NO number: the call counts what was written this time, the line under the title counts the whole
file, and two numbers side by side contradict each other. ALL the
verdicts leave: « Calage bon », « Calage faux », by hand, page set aside. The export is the COMPLETE file, cumulative: after it the
count of verdicts « dans l’export, pas encore dans la suite » stays, and the count of those waiting does not go back up. A delivered
verdict is undone by an explicit entry, always naming the verdict: `verdict: 'withdrawn'` and `was` = a withdrawal (« retrait du
verdict livré (calage faux) »); a replacement is on ONE line (« …, remplace le verdict livré (calage bon) »): the entry of the plan is joined to its card by the key (sha256, page, icao) and the verdict replaced is read in the card’s `deliveredBehind` `deliveredBehind: true` gives « …, remplace le verdict livré » with no bracket, never the line reduced to the verdict; the bracket « (calage faux) » is added only when `deliveredBehind` names a verdict; ONE text key, the bracket optional; a card the page did not receive: the verdict only); withdrawals
and replacements count in the line. The block is drawn only on the computer that delivers (the launcher, the Maintenance level and
the repository present: `chartDeliveryPlan` answers `ok`); elsewhere it is not drawn, not even grey. No path, no file name on the
screen. Entries of the plan: `{ sha256, page, icao, kind?, name?, runway?, part?, verdict?, was? }` (`verdict`, `was`: `good`,
`bad`, `manual`, `not-a-map`; `verdict: 'withdrawn'` takes `was`: the verdict withdrawn); an entry out of this form is ignored; `repo: false` = this computer does not deliver. `exported` is the number of verdicts in the export that are
not yet in the suite.
**An export refused for its entries** (`{ ok: false, reason: 'invalid', causes: [{ file: 'verdicts' | 'export' | 'delivered', count, cards, more }] }`; the
ergonomist, 16 Dec 2026): a BLOCK in the delivery block that stays while the export is blocked (never a note that fades), the buttons stay active. Said once at the head, « L’export
n’a pas été enregistré. Vos calages restent sur ce poste. Signalez-le. » ; then one short line per file at fault, « Dans {vos verdicts | l’export précédent | les calages
livrés avec la suite} : {n} entrées illisibles ou en double. » (the third ends « — défaut de la suite. »), under it its cards, « LFXA · name, page n », seven
at most then « et n autres ». The block takes the height bound of the export list and scrolls inside it (with the
list open, both share that one zone), so that the chips and the queue stay on screen at 1280 × 800. A name is a title read in a PDF: written as text only. Removed by an export that is written, or
when nothing is left to export; a busy or silent launcher leaves it. Without `causes`, the short note of before. Case L1444.
**A delivery plan that does not read** uses the SAME block (ergonomist, 16 Dec 2026): « Les calages à livrer n’ont pas pu être lus. Vos calages restent sur ce
poste. Signalez-le. », then the same lines and lists when the base serves `causes`; else the cause of the frame, once. « Le lanceur n’accepte pas cette
opération. » only for a launcher without the verb (an answer 400 or 404): a plan that the launcher refuses to compute (`{ ok: false, reason: 'unavailable' }`)
says the head alone. A busy launcher keeps its own sentence (nothing to report), and the page's defect its own. Files the base says it could not read (`cause: [{ file, why }]`, on the plan and on a
refused export; `file`: index, verdicts, export, delivered; `why`: absent, unreadable, bad-file, too-large) fill the same block, one line per file:
« Dans {où} : fichier illisible. » (« fichier absent », « fichier trop volumineux » ; `bad-file` : « ce n’est pas un fichier ordinaire »). Case L1428.
**Delivered file not found** (ergonomist, 16 Dec 2026): when the plan says `deliveredAbsent: true`, the block adds one grey line, with no figure: « Les calages
livrés avec la suite ne sont pas lus sur ce poste. ». A launcher that does not give the field: unknown, nothing is said. `inExport` and `matched` are not shown. Case L1446.

The card carries the state of its verdict: `verdict` (`good`, `bad`, `manual`, `not-a-map`), `source` (`local` \| `delivered`: it is THIS field that says « verdict livré », the screen never deduces it) and `delivery` (`todo`, `exported`, `delivered`, `local-only`), all three or none; `delivery: 'local-only'` (a verdict that cannot leave) comes with `localOnly`, a TEXT, the closed cause (`not-exportable`, `no-airport`, `too-far`): the word of the line is « ce poste seulement », the sheet says one sentence per cause with the verdict in it, and these verdicts are not counted in « n calages relus attendent d’être livrés » (careful: `localOnly` is a number in the plan and a text on the card); `deliveredBehind: true` when a delivered verdict exists behind the one of this computer, `notApplied: 'edition' | 'print' | 'no-airport' | 'too-far'` when
the delivered verdict is not applied (another edition of the chart; a « calage faux » whose calibration differs from the tester’s automatic one: AeroDB reads it by the `print`, never a tolerance computed in the page; an airfield missing from the base of this computer; a chart too far from its airfield): one rule for the four causes: the block is the sentence of the cause, alone, with no title above it; `withdrawal: 'todo' | 'exported'` on a card whose delivered verdict is withdrawn (the verdict withdrawn is read in the plan: `{ verdict: 'withdrawn', was }`). A
card that has a verdict is no longer « à vérifier » whether it is to export, in the export or delivered: its `status` follows the
verdict (`verified`, `refused`, `not-a-map`), so the badge and the chip count follow the verdict, not the delivery. « Retirer ce verdict » (ergonomist, 15 Dec 2026): a button in the gestures of a card whose verdict is delivered, on the computer that delivers only (never at a tester’s), with its consequence beside it (« Au prochain export : chez les testeurs, la carte reviendra à leur propre calage »); until the withdrawal is written the card says « retrait à exporter » and the button becomes « Annuler le retrait »; once written there is no button: it is undone by giving a verdict (a replacement). « Annuler » in the list only closes the list. The button of the verdict in force is not drawn in the gestures (whether it comes from this computer or from the delivery: a delivered page set aside has no « Ce n’est pas un plan »); « Caler à la main » and « Passer » always stay. The order of what
is shown: by hand on this computer, then delivered, then automatic. A page set aside by the delivery is grey (never red, which stays
for failures) and says « Page écartée · verdict livré ».

**A verdict saved in the export and not delivered** (SOG-0938, 16 Dec 2026) is withdrawn by the same gesture: `source: 'local'`, `delivery: 'exported'`, no
`deliveredBehind` (saved over ANOTHER delivered verdict the launcher answers `local-verdict`, said as « Ce verdict remplace un verdict livré : pour en changer, donnez un autre verdict »). Same button, « Retirer ce verdict »; its grey line says the case:
« Retiré, il n’entrera pas dans la suite. ». « Annuler » after the export was saved makes the same withdrawal. The words after it fit both cases, as the card
no longer says which: « Retrait à exporter », « Verdict retiré : {v} », in the list « retrait du verdict ({was}) ». Case L1447.
The banner names a withdrawal as such: « {m} retrait attend d’être livré. », once saved « {m} retrait dans l’export : … » ; with calibrations too,
« {n} calages relus et {m} retrait attendent d’être livrés. » and « {n} calages et {m} retraits dans l’export : … ». The page counts them from the plan’s rows and the
card’s `withdrawal`. After the gesture the chip follows the card, as after « Annuler ».
A verdict **never saved** (`delivery: 'todo'`, no `deliveredBehind`) has the same button, with no grey line, on any computer: the launcher takes it away and
answers a `token`; the note « {t} : verdict retiré » carries « Annuler ».

**The calibration aid** (ergonomist, 15 Dec 2026; `planches_aids.js`). For a SID, a STAR and the approaches (IAC) the page also draws, over the chart laid on the map and in transparency, the points of the base that suit its kind, so that the pilot drags the chart until its points fall on those of the base (NO anchor tool): the radio aids and the named points of the area of the chart (`aerodb.navaids({ bbox })`, `aerodb.points({ bbox })`) and the procedures of the airfield of that kind, the runway of the card when it has one (`aerodb.procedures(icao, { kind: 'SID' | 'STAR' | 'APP', runway })`). The drawing is the one of the Map (`modules/maps/paint_aids.js`, Features: `paintAids(ctx, toC, { W, H, navaids, points, procedures, dark, scale, font, labels })` and `procTraces(rec, legs) → { parts }`), plugged by `usePainter({ paintAids, procTraces })`: nothing is copied here; a procedure is a list of PARTS and no stroke joins two parts, so the gap of a point without position stays visible. The legend gains « Aides radio et points (base) » and « Procédures du terrain (base) » (also during the adjustment, where the aid is needed); a true sentence says why there is nothing to show (no painter yet, the airfield is not in the base of this computer, nothing in the area, the base cannot be read). The VAC keep what they have (the runway and the VFR marks). The aid is drawn on the overlay canvas above the chart (the Map draws on a 2D canvas through `toC(lat, lon) → { x, y }` in CSS pixels). Case L1417.

**The four layers of the aid** (ergonomist, 16 Dec 2026). The aid is drawn by ONE call to the painter of the Carte (`modules/maps/paint_aids.js`: `paintAids`, `procTraces`, `AID_LAYERS`, loaded by `ensurePainter()` with `render.js`, `render_airspace.js` and `lib/aero_symbols.js` the first time it is needed; `usePainter(module)` plugs it): « Aides radio et points », « Procédures du terrain », « Espaces aériens » (outlines, no fill), « Routes » (the airways). They have a box each in the legend, in the order and with the start state of `AID_LAYERS` (the first three on, the airways off); the choice stays from one chart to another. A layer the base does not fill has neither a box nor a drawing. The runways of the airfield (`aerodb.runways(icao)`) are always drawn, with no box. The view of the map (`bbox`) is given to the painter at each repaint. A procedure is ONE part (`procTraces` skips a point without position, as the Carte does). Case L1424 runs against the real painter.

**« Ajuster la planche » (`plate_adjust.js`).** A module without import or export (`globalThis.PlateAdjust`), with no state of
the application, so that a sandboxed frame can load it as a classic script: `attach(box, { corners, project, unproject, onChange,
onGesture, coarse })`. « Enregistrer ce calage » sends the four corners. Gestures (ergonomist, 16 Dec 2026, on the words of the user):
ON the chart a drag moves it and the wheel scales it around the point aimed at (2 % a notch, 0.2 % with Shift); OFF the chart a drag and the wheel
belong to the map (the whole view, the chart goes with it); Space held gives the view back wherever the cursor is (a chart that covers everything,
zoomed in). The cursor says it before the click (« move » on the chart, the hand off it) and the frame thickens when hovered. Touch: one finger on
the chart moves it (`onGesture(true)`: the host suspends its pan), one finger off it and two fingers stay with the map; scale and rotation by the
handles and the buttons. Keyboard (outside a text field): the arrows move the chart, « + » and « − » scale it, Shift = ten times more (on the arrows
and the numeric keypad; « + » and « − » of the top row ALWAYS keep the fine step, never ×10: on a French keyboard Shift + « − » types a « 6 » ; the ×10 of the scale goes through Shift + numeric keypad, Shift + click on a button, or the wheel); no key for the rotation, no Enter, no
Escape. STEPS: 1 px of the screen, 0.2 % of scale, 0.1° (ten times with Shift); a fine step moves the EDGE of the chart by about one pixel (a
chart that fits the view is some 600 px wide) and the finesse follows the zoom of the view. The eight buttons are in the right column between the
scale line and « Enregistrer ce calage », in three titled groups (« Déplacer » : four filled triangles in a cross, « Échelle » : − +, « Rotation » :
↺ ↻), 44 px keys with SVG icons, a name and a tooltip in four languages; a button is exactly its key (Shift-click: ten times) and repeats while held.

**Tracks (`planches_traces.js`).** Nothing is drawn by this module: `usePainter(paint)` takes the common painter
(`modules/maps/lib/trace_paint.js`), loaded the first time it serves. Without it the screen says the tracks cannot be drawn and asks for none.

**DOM contract (cases L1400 to L1404)**: `data-planches`, `data-chip`, `data-type`, `data-q`, `data-next`, `data-key`
(`sha256:page:icao`), `data-nogrid`, `data-gesture`, `data-why`, `data-step`, `data-save`, `data-cancel`, `data-which`,
`data-traces-note`, `data-scale`, `data-ship`, `data-ship-open`, `data-ship-write`, `data-ship-cancel`, `data-ship-list`,
`data-ship-waiting`, `data-ship-done`, `data-ship-exported` (case L1406).

**Charts kept on this computer and not read** (the ergonomist, 19 Dec 2026; `planches_kept.js`, `frame/lib/kept_charts.js`; cases K2060, K2061, K2062). The queue (`chartQueue`) shows what is READ; what is kept on the disk and not read is the list `AeroDB.chartsLocal().unread` (`[{ icao, kind, cycle, why }]`, `why` closed: `reading` | `no-library` | `failed` | `unread`; the rest counted in `unreadCut`), the same list as the line « Cartes du poste » of Données and the card of the Map; ONE function says the state, the cause and the gesture of each (`keptState`) and the count (`keptCount`). Queue absent: with charts kept, the page says « {n} cartes sur ce poste ; aucune n’est encore lue. », ONE gesture at the head of the list (`data-kept-do`, `AeroDB.chartsRetry()`, which relaunches ALL the kept unread charts: « Lire cette carte » when one can be relaunched, « Lire ces cartes » when several, by the plural of the frame; off, with its reason beside it, when nothing can be relaunched: all being read, or held by the PDF reading; a busy launcher is said), then one line per chart that SAYS ITS STATE (not read yet, reading failed and why, being read) with no button on the line (a button on ONE line that relaunches ALL would promise something else; the row carries no chart fingerprint: to relaunch one precise chart the launcher would have to give it, after alpha 7), and the state of the launcher (the PDF reading missing, `pdf_cause.js`) said ONCE under the gesture, not on every line; with none: « Aucune carte sur ce poste. Ouvrez-en une depuis la Carte : elle est gardée et lue tout de suite. » and a link to the Map; reading in progress: the sentence of the Map. Queue present: a grey line « {n} autres cartes du poste pas encore lues. » under the list with the same lines (`data-kept`, `data-kept-head`, `data-kept-line`, `data-why`). No sentence sends a chart that was opened to « Lire les cartes ». « Non calée » is said only of a chart read with no calage: its causes are the table `UNCAL` of `kept_charts.js` (`uncalWhy` fragment, `uncalCause` clause), read by this page and by the Map. A chart read with no box (the page was not measured) is read again when the pilot opens it (`AeroDB.chartsRetry({ sha256, signal })`, once, from the gesture of opening, never a timer; the wait has no time limit and stops when the card changes or the page closes): « Lecture des cartes… », « Le lanceur finit un autre travail : cette carte sera lue ensuite. » after 3 s, said ONCE in the drawing zone (not under the gestures); the block of the old state is dimmed and no verdict is possible while the page is not seen (« Ce n’est pas un plan » is off, « Passer » stays); after a failure the cause and « Réessayer » are in the drawing zone, and the page is not read again by itself when reopened. The sentence « Cette page n’a pas été mesurée » no longer exists. Not yet: the line of the temporary copies.

**The rank of the re-read** (the user, 20 Dec 2026: reactivity is performance, rank 1; the ergonomist's rule: `auto` is closed — `true` or absent —, it can only LOWER the rank, a gesture never takes it; case K2064). The re-read of a page without a box that comes from its OPENING is `AeroDB.chartsRetry({ sha256, signal, auto: true })` (`planches_reread.js`): it never waits for the launcher — a busy launcher answers `busy` at once and the page says « Le lanceur fait un autre travail : cette carte n'a pas été relue. » with « Réessayer », WITHOUT remembering it (the page is asked again when it is opened again, never by a timer); a read that lasts is still « Lecture des cartes… ». « Réessayer » and the gesture of the list of kept charts (`retryKept` with no option) are gestures: they never send `auto`, wait for their turn behind the launcher and say so (« Le lanceur finit un autre travail : cette carte sera lue ensuite. »).

**A page with no box** (the ergonomist, 20 Dec 2026, refusals of the 3 captures of the user; cases K2065, K2066; `planches_reread.js`). AeroDB serves the frame (`box`) of EVERY page without calibration, whatever its verdict, and the answer of a verdict carries it too: a page set aside (« pas un plan ») is shown as before its verdict, with its state and « Retirer ce verdict », and a verdict on ONE page changes no other card. A page with no box and no cause has not been read by the launcher (a PDF with no geometry): it is read ONCE when opened (`chartsRetry({ sha256 })`, a page set aside included); a failure waits for « Réessayer ». A page with a cause and no box (`no-frame`: the PDF was read and has no frame for this page) is not read again: the drawing zone says its cause with the sentence of the block (« Non calée : le cadre de la carte n’a pas été trouvé. »), « Caler à la main » is not drawn, « Passer » is the only gesture lit (a verdict is rendered on a page that is SEEN). A read that FAILED says « lecture échouée » on the line, in the block and in the zone (one state, one word: `reread.view(c)` gives the card its state for the line and the block), the cause in the zone, with « Réessayer ». « Lancez « Lire les cartes » dans Données › Procédures » is no more said by this screen (the rule of 19 Dec: a clicked chart is read at the click; the exit of a failure is « Réessayer »). A real answer of the launcher with a code outside the closed list still says « raison inconnue » (frame/lib/kept_charts.js).

**What the named points gave** (the ergonomist, 19 Dec 2026, LFLX; case K2063; `planches_model.js` `factOf`, `planches_texts.js`, `kept_charts.js`). A page the grid does not calibrate may carry `tried: { n, need, close }` (AeroDB `card.tried`, exactly these three keys, `n` 0 to 500, `need` 1 to 20, `close` boolean; any other form is ignored without a word): the block says ONE sentence for both tries — « Non calée : {cause de la grille}, et {n} points nommés reconnus sur la carte (il en faut {need}). » (the singular by the plural of the frame), or, when they are enough but too close, « …, et les {n} points nommés reconnus sont trop rapprochés. ». The cause `no-points` (the base of this computer holds no point of the aerodrome; a table entry `no-points` of `UNCAL`, short and long, shared with the Map) says « la base de ce poste n’a aucun point nommé de ce terrain. Importez la zone du pays dans {data} » with a link to Données, and says nothing of points tried (even if `tried` came with it). A calibration on named points that left some out says nothing more than its head (« Calage automatique sur 5 points nommés ») and the line of the names left out (SOG-0963): no count is said a second time (the ergonomist, 19 Dec 2026); a page NOT calibrated carries no count of the points kept in the contract (only the names left out), so none is said there.

**Files**: `planches.js` (the screen), `planches_model.js` (pure), `planches_map.js` (the map pane), `planches_traces.js`,
`plate_adjust.js`, `planches_ship.js`, `planches_texts.js`, `planches_kept.js`, `planches_reread.js` (the re-read of a chart whose page has no box: its state and its sentence, said once in the drawing zone); loaded by `module.js` only for this view.

**A verdict newer than what is under it** (16 Dec 2026, cases L1447, L1449, L1448). The button is drawn on every card that carries a verdict. A card with `withdrawTo` (`{ from: 'export' | 'delivered', v }`) says before the gesture « Revient au verdict déjà dans l’export : {v}. » or « Revient au verdict livré avec la suite : {v}. », and after it « {t} : revenu au verdict …, {v}. » with « Annuler »: nothing is written for the export, the card wears no mark of a withdrawal, and the gesture is offered on a computer that does not deliver too. A withdrawal the export keeps under a newer verdict that cannot leave is still counted as a withdrawal by the banner. Refusal `export-unread`: « Le verdict n’a pas été retiré : l’export enregistré n’est pas lu sur ce poste. Signalez-le. ».

**Runway and points are two reads** (16 Dec 2026, case L1417): the runway comes from the table of the procedures (`runways`), the points and the « not in the base » line from the airfields of the base (`aerodromes`). When the airfield is not in the base and a runway is drawn all the same, the line adds « La piste dessinée vient des procédures du terrain. ».

**The ladder of the starting position** (16 Dec 2026, case L1451), for a page that has no calibration, one function (`startPlace`): the airfield's position in the base; else the runway of its procedures (the middle of the runways that can be drawn), « Position initiale : la planche sur la piste du terrain »; else the centre of the open view; else nowhere. The view is framed on the chart, so on that runway.

**No withdrawal on a hand calibration that lives only here** (17 Dec 2026, case L1437): a `manual` verdict whose delivery is `todo` or `local-only` would be lost with it (it survives only behind the token), so « Retirer ce verdict » is not drawn; « dans l’export » and « livré » keep the button. It comes back with SOG-0940.

**The procedures under a chart (SOG-0954).** The aid draws the procedures of the airfield with the Map's painter, each with its own hue (`n` is the rank in what is shown, so the first is always the first hue of the palette, the one of the legend dot) and ALL their named points (the ring and the name: `procTraces` gives `points`, which the aid keeps). A page that the index ties to procedures (`links: [{ id, by }]` on its queue card, read once per aerodrome for the visit with `chartQueue({ links: [icao] })`, calibrated or not) offers under the box a two-position choice « De cette carte » | « Toutes » (the default is « De cette carte », and the pilot's choice stays from one chart to another); a page with none has no choice, the box starts off (the pilot's own tick wins afterwards) and a grey line says that the layer shows them all. Nothing here guesses a link: no `links`, no procedure tied.

**The title of a chart in the lists (SOG-0954).** `titleOf` (planches_model.js) is ONE ladder: the title written on the page (`titleFrom: 'page'`, or no `titleFrom`) as the index carries it; a name made from the published file name (`titleFrom: 'file'`, words of a closed list, WITHOUT the runway) preceded by the kind (« Approche ILS Z LOC »); else the kind alone. **A VAC or VACH takes the words of the Map** (SOG-1043, case K3793): one table and one function, `VISUAL_WORD` / `visualWords` of `frame/lib/kept_charts.js` — « Carte à vue (VAC) », and « Approche à vue » or « Atterrissage à vue » only when the card carries `sight` (`approach`, `landing`); the type filter says « Cartes à vue ». The runway is ALWAYS shown when known (« · RWY 14R »), next to a published title too, except when that title already says it; with neither title nor runway a procedure chart (IAC, SID, STAR) says « titre non lu » (« Approche · titre non lu »), never its kind alone; the other kinds keep their kind (« Carte à vue (VAC) »). One form, « sorte · piste », everywhere.

**The verdict on the found tracks (SOG-0960).** A second verdict block, under the gestures of the calage, for the page chosen of a VAC or VACH — `tracksBlock` (planches.js), drawn by the same `verdictBlock` as the calage. It exists only when `chartTraces` gave the page tracks found by the reader; « Tracés bons » / « Tracés faux » write `chartTracks({ sha256, page, icao, verdict: 'good' | 'bad' })`, « Retirer ce verdict » `chartTracksWithdraw({ sha256, page, icao })`; the answer is `{ state: 'ok', card }` and the card carries `tracks` (`'good'`, `'bad'`, absent when the page is not judged). The two verdicts are independent: no gesture of one reads or writes the other, and a chart edited again inherits nothing. The title of the block is the same in every state (`tracksTitle`; the state is said under it). The note of the verdict offers « Annuler »: AeroDB gives no token for the tracks, so the undo writes the state of before (the withdrawal, or the previous verdict) for the same page. The gestures are off, with their cause said once, when the layer of the found tracks is unticked. `data.judged` (the traces of the screen) says what the painter does: judged good, the found tracks take the look and the box of the reviewed ones (« Tracés relus de cette carte », and the row of the found tracks is gone); judged wrong, they stay as found. The export (slice B): the delivery plan gets `tracks: { toExport, exported, delivered }` and « livrer » answers `{ ok, written, tracks? }` — `written` can be 0 when only the verdicts on the tracks are new. The screen keeps ONE count « reste à enregistrer » (`toExport + tracks.toExport`), ONE label « Livrer mes verdicts » whatever waits, a sentence per kind of verdict (calibrations, withdrawals, verdicts on the tracks, joined by « et »), and the list of the export says « Verdicts de tracés : n ». A write of 0 calibrations and 1 verdict on the tracks says « Export enregistré », never « rien livré ». A verdict on the tracks that is refused ends like a verdict of the calage — ONE path (`refusedVerdict`, `sendVerdict`, `landed`): the cause of the launcher or the closed word of the refusal (`verdictRefused`: `delivered` for the withdrawal of a word that comes with the suite, `unreadable` of the file of the tracks said as `bad-file`), and a launcher that is BUSY keeps the verdict (one held verdict per page AND per kind: the calage and the tracks of one page do not replace each other) and sends it again when it is free; never the bare « Le verdict n’a pas été enregistré. ». The answer of AeroDB for the tracks has NO token (`withdrawing` asks `send` for none), a token would be refused as `bad-shape`: K2067 (real launcher) and K2068.

**A verdict of the tracks that no longer applies** (21 Dec 2026, cases K2256, K2257; the ergonomist: « un verdict ne vaut que pour les tracés qu'il a jugés »; the card fields are AeroDB's: `tracksPrint`, `tracksWas` + `tracksWhy` `changed` | `old`, never beside `tracks`). `tracks` is only a verdict that APPLIES (same print): « Bons » / « Faux » count nothing else, and a page whose word does not apply is under « À juger ». `tracksBlock` then adds, before the gestures, ONE line in the warning tint (`data-tracks-stale="changed|old"`): « Les tracés ont changé depuis votre verdict (tracés bons) : jugez de nouveau. » / « Verdict ancien (tracés bons) : jugez de nouveau. » (« tracés faux » for a `bad` word; four languages, `tracksChanged`, `tracksOld`, `tracksWasGood|Bad`); its two gestures are those of a page to judge, with no « Retirer ». The gesture sends `print: c.tracksPrint` (when the card has one); the launcher answers `changed` when the tracks changed between the screen and the click: nothing is written, the screen says the existing sentence « La carte a changé depuis sa lecture. La liste est relue : jugez de nouveau. » and reads the list again (`refused('changed')`). A page that keeps NO track any more (`tracksWas` without `tracksFound`) has nothing to judge: no block, no gesture, no count; the same sentence alone is said in the pane. A word whose file was not read yet leaves no field on the card (`tracksPending` only): when the last count comes (`askTracks`), the words (`tracks`, `tracksWas`, `tracksWhy`) and the print enter the cards with `tracksFound`, except over a verdict the pilot wrote meanwhile.

**The names of the procedure points under the plate** (SOG-0954, 18 Dec 2026, case L1453). The call to `paintAids` of the Carte passes `names: 'always'`: every named point drawn has its name (free corner, else the places of `tagBoxes`, else the first one), never removed; `fixNames` counts them all.

**The reason of a point left out** (SOG-0963, case L1462). Under a calibration on named points the line « Points écartés : » says each name with its reason in brackets (`facts.droppedWhy`: `scale-break` « au-delà d’une rupture d’échelle », `contradicts` « en désaccord avec les autres »), the names grouped by reason, the scale break first; a reason the screen does not know (or no `droppedWhy`) says the names without brackets, never a code. The names are read on the card (`card.dropped`, `card.droppedWhy`, every status, AeroDB c606dc0bc0), never in `facts`: a page not calibrated says them under its cause.

**The hands of the circuit, a layer under a VAC** (SOG-0958, 18 Dec 2026, cases L1464, L1465; `modules/maps/circuits.js` `handArrows` / `drawHandArrows`, SOG-0958 bis). `readAids` asks `aerodb.vacCircuits(icao)` and `aerodb.vacTraces(icao)` for a VAC (VAC, VACH) and gives the answers, raw, to the painter of the Map with the thresholds that this screen draws (`drawnThresholds`: both thresholds of each runway `runwayLines` draws); the layer `hands` exists when the painter finds an arrow, is lit at the start and has its box in the legend (« Main du tour de piste »). The painter reads no state of the Map. A failure of the painter draws nothing and breaks nothing. The sheet is the geographic map of the screen (north up, `map.project`: the same frame as the runway it draws), so the painter's left and right are the pilot's on the screen of the sheet, not mirrored; the sample of the box takes the ink of the family of the arrows (`handInks`).

**The points left out of a calibration on named points** (SOG-0963, 18 Dec 2026, case L1462; AeroDB SPEC § 5 octies). The card of a page calibrated on named points may carry `facts.dropped`, the names (1 to 8, codes of 2 to 8 capitals or figures, all different) of the symbols that the calibration left out because they contradicted the others (at most three, always a minority); `factOf` adds ONE line under the state, « Points écartés : {l} » (« Point écarté : {l} » for one), with the names in the order of the contract. A name is read as untrusted text: a value that is not such a code is not said, a name is said once, eight at most, always as text (`esc`). Nothing is said for another method, when the key is absent, or when its list is empty. The calibration aid draws the points where the base places them: the ones left out may fall outside the sheet.

**The address of a chart, by hand** (the ergonomist, 22 Dec 2026, α7; case L1408; `wantOf` in `planches.js`). `#data?view=planches&icao=<ICAO>&sha=<64 hex>&page=<n>` chooses the chart (`&drawing=plan`: the plan of that page); adding `&hand=1` opens THAT chart in the hand calibration (« Caler à la main »), once, when the queue is read, if the chart is in it and offers the gesture. `hand` without a chart (an airfield alone, a wrong sha) opens nothing; any value other than `1` is ignored. No second entry: the Map and the frame's shared words (`frame/lib/kept_charts.js`) link to this one address.

**« Caler à la main » inside the line** (the ergonomist, 22 and 23 Dec 2026, α7; case K2380). ONE rule: a line of the list of a page with NO calibration offers the link whatever the cause (`no-auto` of a ground chart, `no-frame`, `no-points`, `few-graduations` of a SID or a STAR whose automatic calibration failed, a page not read on this workstation…), after the word of its cause (« pas de calage automatique · Caler à la main »; with no word, the link alone): the gesture is a LINK (the frame's link style), not a framed button, and the line is exactly as high as a neighbour line. Two targets SIDE BY SIDE, that never overlap (a touch zone must not leave its line, ergonomist, 22 Dec 2026): the line is a grid (`.pl-rowwrap`, which carries the frame of the line) of the line's button and, at the right, the COLUMN of the link (`data-hand`, at least 44 px wide, over the WHOLE height of the line, its text at the foot of the line like the cause); the link opens THAT chart and then its hand calibration (the path of `&hand=1`); the rest of the line opens the chart as before, and its title goes on a second line before the column when it does not fit, never cut by « … » (SOG-1043, case K2392: the kind of a chart is what the title must say; the names the suite makes fit in two lines at 390, the dot stays on the first one). The link is a sibling of the line's button (a button inside a button is not valid); the class `f-tap` of the frame is not used here, the column is the target. Too narrow for both (German at 390): the gesture wins, the cause word leaves the line (`data-tight`, hidden, it stays said on the open chart), never a wrap. Only for an uncalibrated chart with a measured page and a successful read; a calibrated page keeps its line alone.

**The aerodrome plan, a sheet of its own** (SOG-0947, 18 Dec 2026, case L1452; AeroDB SPEC § 5 octies). The plan printed under the map of a VAC is a second sheet: the card carries `drawing: 'plan'` (closed list; absent = the page, which covers everything that exists), its `box` is the frame of the plan, its method `runway` (« seuils de piste »). One card per sheet, the same gestures and the same verdicts; the title says the page before the drawing (`titleOf` → `sheetPieces` of `frame/lib/kept_charts.js`, the words the Map uses): « Approche à vue · page 2 · plan du terrain », and « page n » (n = the page of the PDF) ONLY when the document has several pages in the queue (`severalOf`, provisional: see DECISIONS); a document of one page says no number, two sheets never carry the same name; `part` is no longer read (AeroDB refuses it in the queue), no letter. The identity is (sha256, page, icao, drawing): `keyOf` ends with `:plan` on a plan, `idOf` gives the verbs (`chartVerdict`, `chartWithdraw`, `chartWithdrawUndo`) the same optional `drawing`, an entry of the delivery plan carries it (`entryKey` joins it to its card; a value that is not `plan` refuses the entry), the address takes `&drawing=plan`. A verdict on the plan never judges the page, nor the reverse. An uncalibrated plan stays where an uncalibrated page is (its causes, `no-thresholds` included, are in `planches_texts.js`); it follows the tables of a ground chart (ADC), never those of a VAC, through ONE function (`tableKind` in `planches_model.js`): the layers of the aid and the legend (« Sol », no VFR point), the starting scale of a hand calibration (`TYPE_SCALE`, 1:10 000, on the frame of the plan); the tracks of the reader (the page's) are not asked for a plan. In the list of the export the entry is named by the same title (the same function), the line under it says the action; a line whose document is unknown (a refusal of the export that gives no `sha256`) says its page. `contradicted` says the checks of the plan (scale bar, second runway), not a grid (`contradicted-plan`). `georef.blank` of the page is not this module's.
