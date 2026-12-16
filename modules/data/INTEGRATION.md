# data — integration (what the module asks)

What the module **Données** needs from the frame, from aerodb and from Settings. The module never reaches the network, the
launcher, the browser storage or the data repository directly (`frame/INTEGRATION.md` § 1, § 7): everything below is a
request to the agent who owns the piece, who writes the contract into its own guide. The frame's part is **delivered**
(lot D0, `frame/INTEGRATION.md` § 15, 28 Oct 2026) and aerodb's is written (§ 2); this file says what the module uses of
them and what it still needs (marked « to come »).

## 1. From the frame (lot D0, delivered: `frame/INTEGRATION.md` § 15)

### 1.1 `ctx.launcher` — declared in `meta`

```js
launcher: { routes: ['regen/'], read: ['sia/', 'proc/', 'local/', 'AircraftDB/'] }
```

- **null** without a launcher, on a paired device of the local network and without the declaration: the module tests it
  before drawing a launcher button (the grey reason « Il faut le lanceur du poste »).
- Calls (nothing throws): `info()` → `{ host, data, dataGit, lan }`; `call(route, body?)`; `job(route, body, { onProgress,
  signal })`; `resume(route, { onProgress, signal })` (a reloaded page finds the running job again; at unmount the frame
  stops following, the job goes on); `read(path, { signal, onBytes })` → `{ ok, stream, size }` for the Worker builders.
- Anything not declared is refused at once (`{ ok: false, status: 403, refused: true, route }`); a 404 is
  `message: 'unknown route'`, which the module words « le lanceur de ce poste ne connaît pas encore cette opération :
  relancez-le à jour ».
- The job protocol is the frame's (start, poll about once a second, cancel, resume); the module only shows `step`, `done`
  / `total` / `unit` and `log`.

### 1.2 The launcher's routes (`tools/launch.py`, `tools/regen_jobs.py`)

- **Delivered (D0)**: `GET /__setup/regen/state` (local outputs and cycle folders, `local/`, source caches, commits not
  pushed, `pypdf`, free space, EAD credentials present yes / no); `POST /__setup/regen/job { set, verb, args }` with its poll
  and cancel, one job at a time, `set` / `verb` from `regen_jobs.REGISTRY` (400 unknown, 409 busy, 410 no such job); the
  verbs `state/scan` and `proc/ead-fetch` (args `{ icao }`: the EAD line, installed under `proc/manual/` through aerodb's
  `fetchProcedures`).
- **To come, with the builders (D2 onwards)**, as verbs of `regen/job` or routes named by the frame: per data set
  `download` (providers of `aero-fetch`, `eaip`, `cifp`, the pick-ups of SIA, NATS and CIFP files from Downloads),
  `build` (Python pieces; the Worker pieces' outputs written through a `put` that accepts only the output roots, atomic,
  unchanged content not rewritten), `publish` (`regen/publish`: plan, then `git add` of the explicit output paths, one
  commit under the trigram, `data_sync`), `purge` (plan, then removal inside the output and cache roots, **never
  `proc/manual/`**, never the cycle in force), and `manual/remove { icao }` (the owner's « Retirer », planned and asked like
  a publication).
- Security as the frame's § 15.1: the workstation's routes only, nothing from the page is a path, an address or a command.

### 1.3 Publishing without a launcher: `ctx.publish` — declared in `meta`

```js
publish: ['sia/base/', 'proc/', 'sia/vfr/', 'AircraftDB/', 'sia/mora.csv']
```

- `ctx.publish(groups, { onProgress, signal, from })`: **one commit per group, in order** — the module makes one group per
  zone of the base and one per cycle of `proc/`, never one per file (GitHub counts the calls).
- A **conflict** (someone published meanwhile) is returned, never overwritten: the module says « Quelqu'un a publié
  pendant l'envoi : relancez » and calls again with `from: at` (the groups done are not redone).
- Refusals before any call: `trigram` → « Votre trigramme n'est pas réglé », `access` → « Accès au dépôt non réglé »,
  `tooBig` (a blob over 100 MB) → the data set's row in error, nothing sent for that group.
- With a launcher the module publishes through the launcher's route (§ 1.2), never `ctx.publish`.
- **« Publier » of the base is the frame's gesture sync** (29 Oct 2026, V3 Frame): `ctx.data.sync({ gesture: true })`, a
  pass of reason `manual` under the same lock as the header's Synchroniser button, the author added by the frame; only
  `gesture === true` counts (any other call keeps the reason `module`, which leaves `sia/base/` on the workstation). The
  function carries `ctx.data.sync.gesture === true` when the frame supports it; without it « Publier » stays grey, never a
  pass without the gesture. The result carries `exchange: { committed, held, received, pushed, conflicts (number), refused
  (number), settled, message }` (data_sync's report: no path, no git output; absent for a transport without exchange).
  The gesture is sent **only on the user's click** (after the one question); during a build of the base the launcher keeps
  `sia/base/` even so (`sync_gesture`), and `exchange.held` says how many files stayed. The count before the question comes
  from `GET sync-status` (`changes`, `ahead`, `merging`), declared in `meta.launcher.routes`: a workstation route, never
  reached from a paired device (there `ctx.launcher` is null and « Publier » is grey). `GET data/inventory` (same declaration, same
  rule) gives the data inventory card (SPEC § 12) its seven places, read once when the card is opened. The module never POSTs
  `/__setup/sync` itself. Télécharger and Purger commit nothing (raw sources are never published; ergonomics session,
  29 Oct); whether the raw sources still tracked in the data repository leave git's tracking is the user's question.

### 1.4 The end-of-cycle line of the Status block

Delivered by the frame (§ 15.3): computed on every device from `aerodb.publication()`, amber, « Base aéronautique : cycle
2610 dépassé, à reconstruire pour 2611 » or « … : le cycle 2611 se termine le 25/11, rien de construit pour 2612 »; it leads
to `#data` only on a workstation with a launcher at the Full level once the module exists; without `publication()`, no
line. The module's own lines (a job running, « n publications à envoyer ») go through `cache/data/status.json`
(`frame/INTEGRATION.md` § 10.0).

### 1.5 The module's place

- **Not a place of Pilot's rail** (user, 29 Oct: the data module is the « Maintenance » application — Données,
  administration settings, help — opened by `/frame/?app=maintenance`, without a gate: read-only wherever there is no
  launcher). Since V3 Frame's `APPS` (e3870b354) the module is a place of the Maintenance application's rail (Données ·
  Administration · Aide · the V2 link), no longer an entry of Pilot's `APP.modules`; `meta.level: 3`. The line
  « Maintenance » of Pilot's Settings › Administration (`frame/settings/admin_links.js`, entry `data`, Full level, with its
  link to copy) opens `frame/?app=maintenance#data` in the same tab, read-only on a phone (SPEC § 6.3).
- **Workers**: allowed by the page policy (`worker-src 'self' blob:`); the module's Worker script is listed in `meta.files`.
  No outside host: the module calls none.

## 2. From aerodb

Written with aerodb (its review of 28 Oct 2026, validated by the ergonomics session); the contract is aerodb's own,
`frame/aerodb/SPEC.md` § 4, § 5, § 5 quinquies to septies and `frame/aerodb/INTEGRATION.md` (« The Données module »). What the
module relies on:

### 2.1 Four calls, and nothing else (lot D1)

| Call | What the module uses |
|---|---|
| `aerodb.publication()` | what is published, **without loading the data**: `{ base: { zone: { cycles: { date: { parserVersion, at, by, format } }, inForce } }, proc: { cycles: { date: { aerodromes, byStatus } }, inForce }, vfr: { cycle, at, count } \| null, aircraft: { at, types, files } \| null }`. A zone still in the whole format is listed with `format: 'whole'`, never read (the module shows it « format ancien » and offers Construire). `by` (the trigram of the build) is null and `at` is `meta.json`'s `updated_at` until the builders write `builtAt` / `builtBy` (D5). `vfr` and `aircraft` are null when nothing is published (the row shows « absent du dépôt »). The world weather is the frame's (`ctx.weather`), the NAT tracks join after D9 |
| `aerodb.coverageByState()` | the States of the procedures (V3 § 10.22), for the coverage's list: `{ [prefix]: { level: 'green' \| 'orange' \| 'red', reason, label: [fr, en, de, es], names?: [fr, en, de, es], held?: n } }`; `names` and `held` (green when `held > 0`) added by aerodb on 29 Oct, the screen falls back on the prefix and on orange / red without them |
| `aerodb.zones()` | every zone the suite knows, published or not: `{ id, names: [fr, en, de, es], frames, published }`, for the coverage and « Ajouter un pays » |
| `aerodb.sources()` | the **catalogue** (`frame/aerodb/catalogue.js`, kept by aerodb, loaded with `airac.js` at the first call): `{ SOURCES, ORDER, GROUPS, EAD_STATES, byId, urlOf, eaipBase, cifpName, cifpUrl, siaPage, siaFileInfo, cifpFileInfo, airac }` — per source its group (`base` \| `proc` \| `aircraft` \| `weather`), the zones it feeds, how it is fetched and built, whether it is published, the link of a cycle, licence and status; `EAD_STATES`, the EAD outcome per State (greys « Mise en page inconnue pour cet État »); the file-name readers; `airac` (`AeroAirac`) |

The module never reads `sia/base/`, `proc/` or `AircraftDB/`, never loads aerodb's files: these four calls are its only
way in. « Parseur ancien » compares with `AeroCatalogue.PARSER_VERSION` (from `sources()`; absent: no such state).

### 2.2 Cycles

Stored and exchanged as effective dates `YYYY-MM-DD` in every answer; shown as `YYNN` by the module through
`frame/aerodb/airac.js` (`cycleOf(date)` → `{ id, date, next, prev }`, `cycleDate(id)`, `next`, `prev`; anchor AIRAC 2401 =
2024-01-25). The Python tools are aligned on it by a K case. Three cycles kept for the base and the cycle-built `proc/`.

### 2.3 Building (lot D5): two stages, nothing written by the builders

- **A piece per source** (`runtime` `worker`: SIA XML through the stream readers, openAIP / FAA ADDS GeoJSON, AIXM 5.1 of
  ENAIRE and NATS; `python` on the launcher: UK Mil AIP, NAV CANADA, DIRCAM, VAC points, eAIP, CIFP, EAD, OCR) →
  `{ source, zone, cycle, kinds, counts, warnings, parserVersion, inputs (SHA-256) }`. A builder never fetches: MORA's tiles
  and peaks come from a download step of the launcher first.
- **An assembler per zone** (a Worker) merges the pieces with the priority rule into the kind files, `aeroindex.json`,
  `meta.json` (`builtAt`, `builtBy`, `parserVersion`, `inputs`, `sources`) and the manifest entry (several cycles). France's
  outlines are an explicit piece given to every other zone; a zone built alone equals the same zone in a whole build.
- Both return files `{ path, text }`; the launcher (`regen/put`, then its commit) or the frame's publication service
  writes. `publish: true` drops X-Plane / Navigraph inputs.
- **Where it runs** (SPEC § 5.4): on the launcher, a job `regen/job { set: 'base', verb: 'build', args: { zones } }`; the
  launcher starts one process per zone, at most `max(1, cores − 1)` at once, each running its zone's pieces and its
  assembler; the job state carries `zones: { <zone>: { state: 'waiting|building|built|failed', done, total, error } }`; a
  built zone is written and committed alone at once (one commit per zone), the others go on. The Worker assembler serves
  only the no-launcher path (one zone at a time). A zone's process is the workstation's browser without a window (Edge,
  else Chrome) running aerodb's JavaScript builders, one instance per zone, orchestrated by `tools/regen/base.py`; the
  build in the page is the fallback when no such browser is found (settled 29 Oct: no Python port — two implementations to
  keep —, no engine downloaded; the detail in `frame/aerodb/`).
- Before D5, an aerodb lot « complete readers » (the stream readers keep every field and the arcs), proved by a golden test
  against V2's `SiaBase` on the fixtures.
- aerodb's invariant 1 is amended: the reader never writes the base; the builders produce on the owner's order from this
  module and do not publish.

### 2.4 Procedures read by hand, EAD or OCR

- EAD Basic reads one aerodrome per gesture (*Charts* documents `AD_2_<ICAO>_…`, the first page of results, 15 rows); the
  result is installed by `tools/proc_manual.py` (sources `ead-basic`, `manual`; `how`: `ocr` or `hand`), which refuses a
  file of another source without `--replace`: the module then asks « remplacer ou fusionner ».
- **Never purged, never lost at a change of cycle** (user, 28 Oct 2026; aerodb 51a028f48, its SPEC § 5 quinquies): they
  live in `proc/manual/<ICAO>.json` and `proc/manual/index.json`, **outside the cycle folders**, each procedure with its cycle of origin (`source.cycle`) and its source (`ead-basic` | `manual`, `how`: `ocr` | `hand`); the reader merges `proc/<cycle in force>/`, `proc/manual/`
  and `proc-seen/` and serves an outdated procedure as it is with `outdated: true` (at equal status the one not outdated
  wins); the module shows them « Périmé » with « Relire »; the Purger never has them in its scope; only the owner's explicit
  « Retirer » removes one (this replaces the rule « previous kept cycle only, `stale: true` » of aerodb's first contract).
- The launcher's routes (§ 1.2) need the same: `regen/purge` never lists `proc/manual/`; the removal of one aerodrome is
  its own call (`{ set: 'manual', verb: 'remove', args: { icao } }`), planned and asked like a publication.
- Grey reasons from aerodb's side: « pypdf manque », « OCR manque » (drawn pages: UK STARs, Belgium, Georgia), « Mise en
  page inconnue pour cet État ».

### 2.5 The Sources screen

Replaced by the module at its D1: the catalogue is already `catalogue.js` (was `sources_data.js`, served by `sources()`,
the cycle helpers in `airac.js`; aerodb d4cec61b9); the screen `#sources`, its `APP.screens` entry (frame) and the « Sources
des données » button of the Administration card (Settings) go in the module's D1. Until then both coexist.

## 3. From Settings

- The launcher's keys panel of the Administration card gains an **EAD Basic** entry (agreed 28 Oct): user name and
  password given once to the launcher (Administration, launcher only, never synchronised), kept in its secrets store, never
  read back by the page; « Tester » the login; for the EAD line (SPEC § 4.3).
- At D1, the « Sources des données » button of the Administration card goes with the Sources screen (§ 2.5). The module is
  reached from the rail.

## 4. Files (planned)

`module.js` (mount, groups, rows), `texts.js` (every text `[fr, en, de, es]`), `state.js` (states, gaps, cycles: pure
functions, tested without a page), `runner.js` (the runner contract: `state()`, `can(set, verb)` → `{ ok, reason }`,
`run(set, verb, args, { onProgress, signal })` → `{ ok, files, bytes, unchanged, warnings, errors }`; one runner on
`ctx.launcher`, one without launcher on picked files and the publication service), `help/<lang>.md`.


## 29 November 2026 - Denmark airways in the existing aerodb source flow

The v3-aerodb-airways topic starts at official v3 197d4d04e. Naviair Denmark ENR3.2
now uses the existing country source catalogue, bounded PDF upload, private GeoJSON,
cycle/set selection and JS base reader. The same personal-use gate and amendment/
deposit semantics as the Belgian PDF source apply; raw Danish PDFs stay local for
replay. Adjacent source endpoints require their own printed leg and a consistent
distance. Missing limits, traffic direction and availability are not inferred.
See frame/aerodb/AIRWAYS_READERS.md for the measured 222 points / 248 segments, 84 of 90 route names,
186 unknown-limit legs,17 refusal events, pending countries/older lots, V3 steps and
independent expected bank facts. K716-K720 are registered; final non-regression is
deferred by user direction. No country base was installed by this source build.

Italy ENR extension (29 November 2026): source enav / zone it participates in the
same PDF ENR outcome (the sources of the generated index with the way deposit-pdf, SOG-0743),
personal-use map and direct-build follow-up as aimbe
and naviair. The catalogue supplies the PDF chooser and multilingual source steps.
No new upload transport or job contract. The source asks to check its publisher
edition; direction and conditional availability are still unread.

Swiss source, 29 November 2026: skyguide / ch joins the existing PDF source set,
personal-source map, catalogue chooser, coverage model and direct build follow-up.
No new module/transport contract. National whole packages remain preferred; EAD
fallback CLI acquisition and the normal upload CLI are documented in aerodb's
AIRWAYS_READERS.md. The source labels direction/availability unread and excludes
restricted ENR3.3 LFN. Shared job validators accept all licensed sources plus X-Plane.

## 14 December 2026 — « Planches » (Maintenance › Cartes): what the page waits for

- **aerodb**: `chartQueue`, `chartVerdict`, `chartVerdictUndo`, `chartTraces` (SPEC § 13); the keys of the
  queue accepted by `chartOriginal`. `chartTraces` candidates carry no arrow; a state that is not read should keep the answer of the launcher (`answer`).
- **Features (maps)**: `layCanvas(map, pic, { id, opacity })` in place of the canvas layer of `planches_map.js`; the painter
  `trace_paint.js`, plugged by `usePainter`; a pure painter of the VFR layer (sequence included), which the mock-up asks for and the
  page does not draw.
- **frame**: the entry « Cartes » of Maintenance (`#data?view=planches`), the note near the gesture (`at: 'gesture'`), and, if
  wanted, no help fold under this view.
- **reused as they are**: `render` of `maps/chart_overlay.js`, `maps/lib/map_base.js`, `AeroDB.chartOriginal` / `runways` /
  `vfrRoutes` / `vacTraces`.

## 16 December 2026 — three French strings changed from another block (for the owner, V3 settings)

`texts.js`, French only, on the ergonomist's word: « par la suite » reads « later » in French. `suite` (« écrit par la suite
SOG »), `unreadTitle` (« Vu par le poste, non lu par la suite SOG ») and `addNoReader` (« {s} : non lu par la suite SOG »).
Nothing else was touched. Left to the owner: the texts that quote the old title (`help/fr.md` of this module, `SPEC.md` § with
the block, `maquette/sans_lecteur.html`).
