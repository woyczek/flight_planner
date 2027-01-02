# V3 frame — decisions log

The frame agent's memory: every choice, dated, with its reason. Newest last. Project-wide decisions are in
`docs/technique/V3_SPECIFICATION.md` § 8.

- **22 Oct 2026 — Lot 1 (reading) validated with the user**:
  - one cache (IndexedDB `sogFrame`) serves every read;
  - writes are queued and sent in batches, one commit per synchronisation;
  - transports are interchangeable and selected by the usages checklist;
  - the module contract goes through an adapter only.
- **22 Oct 2026 — Background synchronisation** (user, Q1): at start, on the button, and every 10 minutes while online.
- **22 Oct 2026 — Reference files** (user, Q2): read asynchronously through `get` / `read`, as JSON; no synchronous
  `<script>` loading any more. The heavy bases (SIA, aircraft) go through aerodb on the same cache.
- **22 Oct 2026 — Conflicts** (user, Q3): on a record, the newest `updated_at` wins. The loser is kept (store
  `conflicts`, consultable) and signalled (event `frame-data-conflict`, counted in the status), never a blocking
  question. Journals are united; keyed lists are merged record by record.
- **22 Oct 2026 — Transition** (user, Q4): V2 pages keep their data path; only V3 modules use `frame/store`.
- **22 Oct 2026 — Boundary with aerodb** (agreed with the aerodb agent):
  - the frame reads and caches files by path, with `read(path, { policy, wait })` →
    `{ value, text, rev, cached, pending, at }` | null and `list(prefix)` → paths | null (no tree ever read);
  - the `reference` policy: read-only, fetched at first read, kept while the revision is unchanged, revalidated during
    a pass, never queued, not prefetched;
  - aerodb owns the schema, cycle choice, parsing, indexes and its business API, mounted once as a service and handed
    to modules as `adapter.aerodb`; no module reads `sia/base/` or `AircraftDB/`;
  - revisions depend on the transport and are compared, never interpreted.
- **22 Oct 2026 — Revision = git blob sha computed locally** (SHA-1 of `blob <n>\0<content>`): after a push, the layer
  knows the new revision of each file it sent without re-reading the tree, and compares it exactly with the next tree.
- **22 Oct 2026 — GitHub transport through the git data API**, not the contents API:
  - one commit per batch (tree on the parent's tree, commit, non-forced ref update);
  - the head is read with a conditional request (304: no rate limit);
  - blobs are immutable, so never re-read.
  A refused fast-forward means "someone pushed": pull, merge, push again, at most three times.
- **22 Oct 2026 — Device token key `githubData:frame`**: inside the `githubData` prefix already excluded from browser
  backups by V2 (`shared/browser_store.js`), so no V2 change is needed.
- **22 Oct 2026 — A module writes only under its declared prefixes** (the adapter throws otherwise): the module's
  declaration is its contract and the synchronisation pulls only what mounted modules read.
- **22 Oct 2026 — `list` returns null, not [], when no tree was ever read**: a first launch offline must not look like
  an empty repository.
- **22 Oct 2026 — Tests**: `frame/store/test/index.html` against `frame/store/test/fake_github.py` (standard library; git
  data API in memory, real blob shas, commands to simulate another device, a push race, offline). 37 checks: offline,
  batch, pull and watch, record conflict, journal and keyed merges, race, reference policy, list before the first tree,
  write refused outside declared prefixes, local transport, git sha.
- **22 Oct 2026 — Folder `frame/store/`, not `frame/data/`**: the repository's `.gitignore` ignores `data/` at any
  depth (the data clone of a workstation), so `frame/data/` was silently left out of the first commit. Renamed rather
  than excepted, so that no later folder falls into the same trap; no V3 folder may be named `data`.
- **23 Oct 2026 — Lot 3, application skeleton**:
  - modules are ES modules loaded with `import()`; classic scripts remain only for the frame itself (data layer,
    transports, aerodb, app.js), loaded once;
  - the context is the only door to the frame.
- **23 Oct 2026 — Navigation**:
  - verbs in a left column on a screen, a drawer on a phone (≤ 760 px), opened by a menu button;
  - not a bottom bar: seven verbs do not fit one on a phone, and the drawer keeps one layout for one to seven
    entries;
  - `#module` addresses.
- **23 Oct 2026 — Device settings are cache files** (`device/usages.json`, `device/identity.json`, policy `cache`): the
  usages choose the transport, so they cannot live in the repository the transport reaches. The settings module will
  write them; until then the frame's `#device` screen does. With no usage of exchange: local only.
- **23 Oct 2026 — Shared prefixes** (fuel needs, via the ergonomics session): several modules may declare the same
  write prefix; the merge rule of the first declaration applies.
- **23 Oct 2026 — `cache` write policy**: device-local files, never queued nor sent, kept through pulls. It replaces
  any private IndexedDB in modules.
- **23 Oct 2026 — `ctx.net`**: outgoing calls go through the frame and never throw; offline is an immediate 503 marked
  `x-sog-offline`, so modules have one code path. A launcher relay is left for later.
- **23 Oct 2026 — `ctx.identity`**: read only, from `device/identity.json`, an empty object when absent.
- **23 Oct 2026 — Dates for merges**: `updated_at`, falling back to `updatedAt` (V2 performance sheets), record by
  record in `keyed` lists (`keyed:profiles:id`).
- **23 Oct 2026 — Launcher transport**:
  - the head is a hash of the `data/` tree (git blob shas, rehashed only when a file's size or date changes), so files
    written outside the frame (V2 pages, git pulls) are seen too;
  - a batch is refused (409) when `data/` moved since its parent, then the layer pulls and pushes again;
  - one local commit per batch in the author's name;
  - the git exchange with the remote is the existing `POST /__setup/sync`, called before and after a pass when the
    usages ask for it.
- **23 Oct 2026 — Taking a version back**: `FrameData.restore(id)` queues the kept loser again; nothing is overwritten
  without being kept.
- **23 Oct 2026 — Tests of lot 3**:
  - `frame/store/test/`: 46 checks, adding the cache policy, the shared prefix and restore;
  - the application through the fake GitHub: local by default, then GitHub (one commit per batch), conflict and
    restore, offline, 375 px and screen;
  - the launcher transport on a git copy of the data: headers required, tree without the SIA sources and the indexes,
    batch written and committed, refusal and retry when `data/` changed, path outside `data/` refused.
- **23 Oct 2026 — Lot 4, offline for real: the frame's own service worker** (`frame/sw.js`, scope `frame/`):
  - it keeps the application files (frame, modules, icon), never the data, which have their own cache in the data
    layer;
  - copies are served at once and checked in the background, keyed by path without the stamp;
  - a changed file refreshes all copies before the pages are told, so a version never arrives half;
  - it installs even without CacheStorage (the test Chrome with a long profile path had none): the application works,
    without offline.
- **23 Oct 2026 — Version without a build step**: the service worker detects a new version by comparing what it serves
  with what the server sends, so no version number has to be maintained. A launcher restart already clears its site's
  browser cache, so the new version is served directly then.
- **23 Oct 2026 — `ctx.net` relay**:
  - `POST /__setup/net` on the launcher, for an allow-list of sites (SimBrief, IVAO with the launcher's API key,
    VATSIM); https, GET or POST, 12 MiB at most (SOG-0381: the cap is 12 MiB, 413 `toobig` past it, never a cut body; see the SPEC); the response is passed through, and an unreachable site gives a 502
    marked offline;
  - without a launcher: a direct call to the sites that allow CORS (SimBrief, IVAO), a 503 otherwise;
  - never an exception, so modules have one code path.
- **23 Oct 2026 — Background synchronisation without the user**: a retry after an offline pass (1 minute, doubled,
  capped at 10), and a pass on wake (visibility, back-forward cache) when one is due; one tab at a time.
- **23 Oct 2026 — Tests of lot 4**:
  - `frame/store/test/`: 49 checks (automatic retry added);
  - the application on a real launcher in a dedicated headless Chrome (short profile path):
    - after a first visit, reloaded with the launcher stopped, then with the browser network cut: frame, module and
      synchronisation control drawn, no JavaScript error;
    - `net.fetch` gives 503 offline;
    - the SimBrief relay answers through the launcher; a site not relayed gets a 503; the route needs its header;
    - a changed frame file gives the "new version" notification with "Reload".
- **23 Oct 2026 — Lot 5, one Pages site for V2 and V3** (option 1A): a repository has a single Pages site, so
  `pages.yml` builds both branches into one: V2 at the root, V3 under `/v3/`. The same workflow file lives on develop
  and on v3; either push redeploys the whole site.
- **23 Oct 2026 — Capacitor shell on the Pilot application**: `build_pages.py --start frame/index.html` turns the root
  page into a redirect, rather than a second build or a copy of the frame; name "SOG Pilote", same app id so the
  installed app is updated, not doubled. `ios.yml` stays paused and unchanged; it needs `--start` and the v3 branch
  when it resumes.
- **23 Oct 2026 — `meta.files`**: a module lists the files it imports, relative to `module.js`; the frame reads them at
  installation and sends them with the entry points in the `precache` message, so every module is complete offline
  from the first visit. Proposed by the fuel module, which declares its own.
- **23 Oct 2026 — Waiting**: the "take over the V2 setting" button waits for the settings module.
- **23 Oct 2026 — To check on a device** (not testable here):
  - CORS of the IVAO API from the `capacitor://localhost` origin;
  - IndexedDB data kept by WKWebView on iOS (eviction, storage pressure).
- **23 Oct 2026 — Where the service worker is tested**: it does not register in Claude's built-in browser ("unknown
  error when fetching the script"). Offline tests are run in a dedicated Chrome with a short profile path (a long one
  had no CacheStorage).
- **21 Oct 2026 — Reference source for the local transport** (asked by the user, made by the aerodb session):
  - The problem: with the local transport (single user, the default), the data layer read no `reference` file, so
    aerodb (and fuel through it) had no SIA base and no aircraft base, even on a page served by the launcher.
  - `configure({ references })` now takes a read-only source for those files only. `frame/app.js` gives the launcher
    that serves the page, otherwise the configured GitHub repository. The exchange choice (usages) is unchanged.
  - Test: a scenario in `frame/store/test/` (read from the source, revalidated, nothing sent, offline pass still
    successful, no read without a source). `frame/index.html` served by the launcher with no usage ticked: aerodb
    reads the 13 reference zones, and whole-world counts are identical.
- **22 Oct 2026 — Lot 6, review of `d2a36a4c0`** (reference source for the local transport, made by the aerodb
  session): taken over as it is. The source is keyed by the transport's `id`, so switching between the launcher and
  GitHub reads the tree again; an offline revalidation stays a warning on a successful pass.
- **22 Oct 2026 — Address with a query**: `#module?key=value` opens the module and gives it `ctx.query` (an object);
  before, `#report?from=flightlog` opened the first module.
- **22 Oct 2026 — `ctx.airline` from the data repository**: `airline/settings.json`, a `reference` file read by the frame
  (waited for 2.5 s at most at start, then followed by `watch`), text fields only, frozen. No address of the airline in
  the code; the input will come with the website / settings work.
- **22 Oct 2026 — Settings screen**: the settings session made `#settings` (`frame/settings/settings.js`,
  `SogSettings.render(view, ctx)` with its own privileged context, `#device` kept as an alias). Its contract is the
  one in `frame/settings/INTEGRATION.md`; the frame's first proposal (an ES module with a `ctx.device` object) was
  dropped at the rebase so that there is one contract only. The frame adds `cutAccess` to that context.
- **22 Oct 2026 — Cut access**: `FrameData.github.clear()` (it already existed) is wired in the frame (`cutAccess`): the
  transport switches at once, in the other tabs too (`storage` event); copies and pending writes stay.
- **22 Oct 2026 — Shared pure code in `frame/lib/`** (rule set with report): a module never imports from another
  module; shared pure code goes to `frame/lib/<name>.js` with one owner, listed in SPEC § 3.9.
- **22 Oct 2026 — `cached` and `evict`** (asked by aerodb): the state of the cache without network, and a way to drop a
  reference copy that queues nothing (`remove` would send a deletion to the repository). Only `reference` copies can
  be evicted: a document or a device cache file may be the only copy.
- **22 Oct 2026 — Device backup: `FrameData.dump()` / `load(file)`, merge by default** (named as the ergonomics
  session asked; settings switches to it from its prefix-less adapter). `load` merges unless asked to replace, because a backup
  taken on another device or earlier must never erase what this device holds: a pending write here wins, a newer copy
  here wins, a pending deletion of the backup is never taken. `replace` exists for "this device becomes the saved
  one". The export holds no token and no transport state; reference bases only on request (they are large and can be
  read again). Settings will choose the buttons.
- **22 Oct 2026 — METAR**: aviationweather.gov added to the launcher's relay and to the direct calls (it allows CORS).
- **22 Oct 2026 — Registry bridge in the launcher** (`tools/report_bridge.py`, SPEC § 3.8):
  - Python's standard library has no YAML: the bridge reads the subset V2 writes (block style, double-quoted strings,
    null, booleans, numbers, `[]`, `{}`) and rewrites only the entries it changes, in V2's exact format. On the real
    registry (21 entries) every entry read and written again gives its text back byte for byte.
  - Replayed every time, records win: a V2 edit of an entry that came from a V3 report is overwritten when the record
    brings a different value. Keys V2 added alone do not trigger a rewrite. Edit a V3 report in V3.
  - `updatedAt` is computed from the records, not from the clock, so two workstations write the same file and git
    merges them without a conflict.
- **22 Oct 2026 — Tests of lot 6**:
  - `frame/store/test/`: 74 checks (cache state, eviction, export, merge and replace import added);
  - `python tools/report_bridge.py --essai` (13 checks), and the real registry read and written again identically;
  - the launcher: a batch with a report adds the entry to `cr/missions.yaml` in the same commit, the other entries
    untouched; a second batch leaves the registry as it is; the METAR relay answers;
  - the application: `#report?from=flightlog` opens report, `ctx.airline` read from the repository (unknown fields
    dropped), cut access switches to local and keeps copies.
- **22 Oct 2026 — Lot 7, the airline's website through `ctx.net`** (asked for the website module: fleet and log in one
  tap on a workstation with a launcher):
  - the host of `airline.site` (from `airline/settings.json`, read again at each call on the launcher side) joins the
    relayed and direct sites, a dynamic list of one;
  - GET only, on both sides: nothing is ever sent to the website through the relay (a form is opened by the user, as
    report does);
  - https only, and never a local or private address (`localhost`, a non-global IP literal): the data repository is
    shared, so its content must not turn the launcher into a way into the workstation's network;
  - without a launcher, a direct read works only if the website allows CORS; otherwise the module gets a 503, as for
    any unreachable site.
  - Tests: launcher relay with a stub `airline/settings.json`: GET relayed, POST refused (405), another host refused
    (403), a private address as site refused; in the page, the site read through `ctx.net` (relayed) and a POST answered
    503.
- **22 Oct 2026 — `device/` out of a merged backup** (decided by the ergonomics session after settings lot 4): `load` in
  merge mode never takes `device/` (usages, identity, level), because the usages of another device would switch this
  device's transport; a backup restores data. In `replace` mode `device/` is taken, never the GitHub access (the token
  is not in a backup). Test: a newer `device/usages.json` in the backup is left out by a merge (`device` count 1) and
  taken by a replace.
- **22 Oct 2026 — Lot 8, `meta.net` and `meta.lazy`** (asked by maps):
  - `meta.net`: the public hosts a module's library calls by itself (MapLibre and its tiles), declared, never through
    `ctx.net` nor the launcher. `tools/csp_policy.py` reads them from the application's modules (`APP.modules` of
    `frame/app.js`, then each `module.js`), for both the launcher's header (computed again when a module changes) and
    the `build_pages.py` meta tag, so a map works with and without a launcher.
  - Only `connect-src` gets them: the policy restricts no image today, and an `img-src` directive would block every
    other image of the suite. Local and numeric addresses are ignored.
  - `meta.lazy`: heavy files kept at their first use (the service worker already keeps every module file it serves);
    the frame only leaves them out of the installation's preloading, even when also listed in `files`.
  - Tests: a module declaring `net` and `lazy` (temporary, in a copy): the launcher's header and the built pages carry
    its hosts in `connect-src`, a local address is ignored; the lazy file is not in the service worker's copies after
    the first visit, and is once loaded.
- **23 Oct 2026 — Lot 9, `data/` is the device's storage on a launcher's page** (user feedback on localhost:8000:
  V2 and V3 showed different bases and sheets).
  - The cause: with no exchange ticked, the frame chose the local transport even on a page served by the launcher. So
    the pilot's documents (`planner/…fpdb.json`, `cr/reports/`, `pilot/<trigram>/…`) stayed in the browser's cache,
    and V3 never saw `data/`, which V2 reads directly.
  - Now the launcher is the transport by default on its pages: `data/` read and written, one local commit per batch.
    The git exchange happens only with "several devices" or "several users". "Alone on this device" is the case of a
    page with no launcher.
- **23 Oct 2026 — Taking up the copies written in local mode** (`adoptLocal`, at the first pass with a repository after
  local passes):
  - Without it, a copy written locally and absent from `data/` would stay in the browser and never be sent. A copy
    present on both sides would be replaced by `data/`'s version without a trace (the pull only compares revisions,
    and only for the prefixes of mounted modules).
  - So each copy is compared with the repository's version:
    - absent there: queued;
    - another value: the usual merge with no base (newest wins, the loser kept in conflicts);
    - same value: nothing, so a different formatting neither sends a file nor makes a conflict.
  - Done before the pull, for every prefix. `meta.mode` remembers the kind of the last successful pass, so it happens
    once; a failed pass retries it.
  - Not taken up: an IndexedDB that had already been used with a repository before this lot (it has a remote tree and
    no `mode`), whose copies came from that repository.
- **23 Oct 2026 — Tests of lot 9**:
  - `frame/store/test/`: 84 checks. From local to a repository: newer here sent, only here sent, newer there kept
    here too, same value untouched, two losers in conflicts, the repository's file pulled, nothing taken up at the
    second pass.
  - The launcher (8794) with no usage ticked: transport `launcher`, a module's write committed into `data/`.
- **23 Oct 2026 — Bug: no aeronautical base on the phone in GitHub mode** (user, with `sia/base/` and `AircraftDB/` in
  the data repository; fine with the launcher).
  - Reproduced with `fake_github.py` filled with the real data tree (513 tracked files, images left out): a first visit
    without `sia/base/`, then a push of `sia/base/` and `AircraftDB/` on the repository side, then a pass. aerodb kept
    0 zones while the data layer listed the 123 `sia/base/` paths. A new page saw the 10 zones.
  - **Cause**: aerodb lists the published zones once, from the kept tree. The pass that brings the new tree skipped
    references never read without signalling them, so aerodb never listed again. On a phone the app is resumed, not
    reloaded, so it stayed without zones. Also, a reference read before the first pass of the page looked only at the
    kept tree, possibly from an older session, and answered "absent".
  - **Fix**:
    - the pull signals a reference that appears or changes, without reading it;
    - a read that misses, and `list`, use the live tree until a pass has checked the kept one (in memory: the pull's
      own tree is not touched, so it still sees every change).
    - Both scenarios now pass: the app open during the push (zones as soon as the pass ends, no reload), and the app
      reopened after the push (zones within 1 s, before the first pass).
  - **Diagnostic**: `FrameData.diagnostic()`, and `ctx.diagnostic()` for the settings screen, which adds what aerodb
    sees (source, zones, loaded, missing), so the user can copy it from the phone.
  - Left to aerodb (sent to its session):
    - on `AircraftDB/`, a path that arrives without having been read should reset the aircraft list too (today only
      a changed revision of a file already read does);
    - on `sia/base/`, a listing that found nothing (`zones: null`) should be redone on arrival.
  - Test artefacts noted: `FrameData.reset()` empties the declarations, and a change of the address anchor does not
    reload a page; a scenario that needs a fresh page opens a new tab.
- **23 Oct 2026 — METAR / TAF only through the launcher**: aviationweather.gov sends no CORS header (checked by fuel with
  curl), so the direct call from a page always failed. It is removed from the direct list and fails fast with the 503
  `x-sog-unreachable`. This corrects the lot 6 entry that said it allowed CORS. The weather without a launcher (a
  phone in GitHub mode) waits for the PHP web service as a relay.
- **23 Oct 2026 — Tests of the fix**: `frame/store/test/` 89 checks (a reference pushed later is signalled, listed,
  counted by the diagnostic, read on demand); the real-tree scenario, twice; the application scenario.
- **23 Oct 2026 — Lot 10, dual view** (asked by the user, to see what a change of the flight plan does):
  - From 980 px, a pane beside the current module: by default the Map for Fuel and Report (`APP.modules[].pane`).
  - A header button opens it; the address `#fuel?with=maps` carries it and is updated with `replaceState`, so the
    module is not remounted.
  - The state is kept per module in `device/layout.json`.
  - Two ordinary mounts, each with its own `ctx`, linked only by the shared records (`watch`); no direct call, no
    shared object.
  - The pane is unmounted with the module, and below 980 px (kept, reopened when the window widens). The map is never
    mounted twice: no pane for the module itself.
  - Tests at 1280 px:
    - Fuel opens the Map; typing a departure and an arrival in Fuel shows the route in the pane;
    - Report does not inherit Fuel's pane, and Fuel gets it back;
    - at 900 px the pane is unmounted and the button hidden, at 1280 px it is back;
    - closing keeps `fuel: ''`; `#report?with=maps` opens it from the address;
    - on a phone nothing changes; no JavaScript error, no horizontal scroll.
- **23 Oct 2026 — Review of aerodb lot 5a** (`26ed9d355`, now the frame's):
  - `frame/app.js` builds aerodb's adapter from `AeroDB.declaration()` instead of a list written in the frame: the
    owner of the prefixes declares them;
  - `frame/sw.js` keeps `aerodb/registry.js` and `aerodb/sheets.js` from the installation.
  - Checked: the page starts with no error and the declaration is complete.
  - Noted: `airline/` is now declared twice, as `reference` by the frame (`ctx.airline`) and as `document` by aerodb. At
    equal length the first declaration wins, the frame's: `airline/` files are read on demand and signalled at the
    pull rather than pulled ahead. Nothing is lost.
- **23 Oct 2026 — `airline/` is a document prefix** (decided by the ergonomics session):
  - `airline/settings.json` and `airline/fleet.json` are written by the website module and must be pulled ahead, for
    the aircraft search offline. So the frame declares `airline/` as `document`, no longer `reference`.
  - `ctx.airline` reads `airline/settings.json` as a document (`get`, waited for 2.5 s at most at start) and follows it
    with `watch`.
  - There is no double declaration any more; aerodb's identical one is redundant and may stay. This replaces the lot 6
    entry that made it a reference file.
- **23 Oct 2026 — Lot 11, back to the origin module** (asked by the user):
  - The frame finds the origin itself, with no change in the modules: `?from=` when it names a module, otherwise the
    previous screen if it was a module and the user did not come through the menu.
  - Each history entry is marked when first shown (`history.state.sogSeen`): a revisited entry (back or forward of
    the browser) shows no back link, so going back never offers to go back to the screen just left.
  - The back button itself counts as a menu choice, for the same reason.
  - `history.back()` when the origin is the previous page of the session (same address, its query included),
    otherwise the origin's address.
  - Tests at 1280 and 375 px:
    - Fuel through the menu: no link;
    - Map → Fuel by passage: "← Map", and back lands on the Map without a link;
    - forward of the browser: no link;
    - a fresh `#report?from=flightlog`: "← My flights", whose return goes by address;
    - on a phone the link replaces the name, with no horizontal scroll; no JavaScript error.
- **23 Oct 2026 — Lot 12, weather without a launcher** (reading measured with curl, decided by the ergonomics session):
  - metar.vatsim.net is in the relay and the direct list (the launcher first): CORS `*`, no key, the real METAR of the
    moment.
  - avwx.rest is direct only, with the device's key added by the frame.
  - Rejected: met.no `tafmetar` (CORS `*`, but about 20 h late), NOAA `tgftp` and aviationweather.gov (no CORS: relay
    only), checkwx (kept for later if needed).
  - The key lives in `localStorage['githubData:avwx']`, not in `device/`: `FrameData.dump()` exports `device/`, and the
    `githubData:` keys are already left out of V2's browser backups. This is the settings session's proposal,
    confirmed.
  - `weatherKey.test()` calls through `ctx.net` and says `ok`, `no key`, `key refused` (401 / 403), `offline` or the
    HTTP status.
  - `connect-src` gets `https://avwx.rest` (`metar.vatsim.net` was already there).
  - Tests:
    - with the launcher, the METAR is relayed; without it, it is called directly;
    - avwx without a key: 503 `x-sog-unreachable`; with a dummy key: the direct call passes CORS and avwx answers 403;
    - the key is not readable from `SogFrame`; the launcher's CSP has both hosts.
- **23 Oct 2026 — Lot 13, open-meteo** (decided by the ergonomics session, for fuel's lot F: the wind at the planned
  level along the route, the real density altitude):
  - `api.open-meteo.com` is in the relay (the launcher first) and the direct list: no key, https, CORS `*` (checked
    with curl, hourly 850 hPa temperature and wind for Toulouse);
  - it was already in `connect-src`.
  - Tests: relayed with the launcher, direct without one, both 200.
- **23 Oct 2026 — Dual view toggle** (user bug: "the Maps button appears but cannot be read when the window widens"):
  - The cause: the design lot 2 rule that squares the header's icon-only buttons (`.f-head button:not(.f-sync)`,
    44 px wide, no padding) also caught the toggle, whose label was clipped. The back button of lot 11 had the same
    defect. Buttons with a label are now left out of that rule.
  - The toggle, as decided by the ergonomics session:
    - pressed: the background tinted with the accent (15 %), an accent border, the page's text;
    - the pane has a "×";
    - from 1200 px, Fuel and Report open the Map by themselves until the user chooses; between 980 and 1200 px only
      on demand; the choice is kept per module (`device/layout.json`, `''` = closed);
    - below 980 px the pane closes and the toggle disappears, the choice is kept.
  - Reproduced and checked: widening from 900 to 1400 px by steps of 50 px:
    - no toggle up to 950;
    - "Map" readable (82 px, not clipped) from 1000;
    - the pane opens by itself at 1200;
    - "×" closes it and keeps `fuel: ''`, and it stays closed at 1000 and 1400;
    - the toggle opens it again.
  - Contrast of the toggle, pressed / not pressed: standard 13.4 / 16.5 by day, 10.5 / 13.5 by night; cabinet
    10.8 / 14.1 and 8.6 / 12.8; field 11.0 / 14.0 and 5.8 / 8.2.
- **23 Oct 2026 — Review of aerodb lot 5b** (`642bd45fd`, now the frame's):
  - `FrameData.noteConflict()` keeps a conflict found outside a pass in the same form as a pass's. aerodb gives the
    sheet's record path, so restoring takes the `.lnmperf` file's version into the sheet: the right direction.
  - `frame/sw.js` keeps `aerodb/lnmperf.js`.
  - The launcher's `/__setup/lnmperf-folder` and `/__setup/lnmperf`, checked:
    - a `PUT` goes through the `POST` path (the `X-SOG-Setup` header, the size limit) and is refused on any other route;
    - names are a single file name;
    - the data folder is refused, with symbolic links resolved;
    - a retired file is moved, never deleted;
    - `tools/.lnmperf.json` is ignored by git.
  - Nothing to change.
- **23 Oct 2026 — Lot 14, the frame's screens over the module, toggle buttons** (two user bugs on a computer):
  - "The help hides the menu": the menu was not hidden but scrolled away. The verbs column was not sticky, and
    `body { height: 100% }` stopped a sticky element at the window's height. It is now sticky under the header, and the
    body has `min-height`. Its current entry stays marked on the frame's screens.
  - The frame's screens open over the current module: it stays mounted and hidden (`.f-view.f-over`), so closing
    restores the exact context with no remount (address, step, scroll).
    - A stack of the screens' addresses tells a browser back between two frame screens from a new one; closing uses
      `history.back()` for a single screen, `replaceState` otherwise.
    - The header buttons are toggles, pressed while open; Escape closes (not while a dialog is open); no "←".
    - Exception to the exact return: if what a module reads when it mounts changed while the screen was open
      (identity, usages, level, language, transport), the module is mounted again. Otherwise a trigram set in the
      settings would leave the module on the old one. Found by the application scenario, which sets the trigram while
      a frame screen is open.
  - Tests at 1280 and 375 px:
    - Report at step 2, scrolled: "⚙" opens settings ("⚙" pressed, Report still marked in the menu); "⚙" again
      brings Report back at step 2 at the same scroll (400 px and 265 px), no back link;
    - "?" then Escape: the same;
    - help, then the roadmap, then "?": back to Report;
    - from settings, Fuel through the menu: Fuel opens;
    - the application scenario: the trigram set while a frame screen is open is taken by the module when it closes;
    - the menu stays at 57 px from the top while the help is scrolled 1500 px;
    - no horizontal scroll, no JavaScript error.
- **23 Oct 2026 — Short sync state on a phone** (bug found by maps: at 375 px in English, "up to date, 0 s ago" made
  the sync button 170 px and the page 389 px wide):
  - Under 760 px the button shows its dot and a short state (✓, n, ⟳, ✕, ! n); the full label is in the tooltip and
    the accessible name.
  - Tests at 375 px in French, English, German and Spanish, with and without the "←" link: the page is 375 px wide,
    the sync button 52 to 55 px. At 1280 px the full label is unchanged.
- **23 Oct 2026 — No dual view on the frame's screens** (user bug: on Settings, the "Map" toggle changed the width of
  the settings column without showing the map):
  - The cause: the dual view's two-column grid (`.f-split`) won over the frame screen's `display: block`, and the
    toggle stayed shown.
  - Now the toggle is hidden and inactive while a frame screen is open, and the screen takes the whole area. The
    pane, only hidden with its module, comes back with it.
  - Test at 1280 px: Fuel with the Map → "⚙" (settings 1023 px wide, no toggle) → "⚙" (Fuel with its Map).
- **23 Oct 2026 — Lot 15, actual position during a started flight** (asked by the user: "where are we, in practice,
  on a started flight?"):
  - **Sources measured with curl:**
    - IVAO `whazzup` v2 is public, with no key, and allows a direct call (the origin is echoed back): 682 KB.
    - IVAO `now/pilots` needs authentication (401).
    - The VATSIM data feed has CORS `*`: 1.65 MB, cached 15 s.
    - `slurper.vatsim.net` answers one tiny line per CID, but with no CORS header and no altitude or speed: not used.
  - **Network cadence:** every 15 s through the launcher, but every 60 s in a direct call. At 15 s a phone would load
    160 to 400 MB an hour; the GPS comes first anyway. This departs from the 15 s asked.
  - **When it runs:** while `started` is not null (no `endedAt`), and not for a flight started more than 24 h ago, so
    a forgotten flight does not keep the GPS on.
  - **GPS:**
    - The permission is asked only by a gesture; the device's choice is kept, and the GPS resumes by itself when the
      browser already grants it.
    - `watchPosition` only reports when it has a new fix, so a reading every 10 s keeps the cadence.
    - A fix that comes less than 10 s after the last write is written at the end of the delay. Without that, the
      last movement was lost when the device then stood still: found by the test.
  - **Writing:** only `progress.actual`, with `by: 'frame'` and `updated_at` (the record rule), and only when the
    position moved.
  - **Tests (position simulated through the browser's geolocation override, launcher):**
    - flight started: badge "—";
    - badge clicked: "GPS", first position written;
    - 100 m further: written after 10 s; standing still: not written again;
    - GPS switched off: back to "—";
    - a fresh page with the VID of a pilot really connected on IVAO: "IVAO", position from the relay;
    - 375 px: the page fits;
    - `started` set back to null: the badge disappears;
    - no JavaScript error.
- **23 Oct 2026 — "1 pending" for ever with the launcher** (pass on the real base):
  - The cause: since lot 9 the launcher is the default transport, and its writes waited for the background pass
    (10 minutes). Fuel writes the current flight each time it opens, so a write was almost always waiting. Nothing was
    refused, it was simply not sent yet.
  - Now:
    - the launcher transport says `quick`, and a write goes 2 s after the last one, in a pass without the git exchange
      (`reason: 'write'`); the exchange keeps its rhythm;
    - the actual position (lot 15) writes `quiet`, so `data/` does not get a commit every 10 s;
    - each pending write records the module that made it (`module`);
    - `status().queue` lists them, and the button's tooltip shows them with the last error.
  - Tests:
    - on the launcher, Fuel opened: "1 pending" with "pilot/TST/current_flight.json — fuel" in the tooltip, then
      "up to date" within 5 s, with a local commit in the trigram's name;
    - `frame/store/test/`: 90 checks.
- **23 Oct 2026 — Tests of lot 5**: a locally built site served as Pages would (`/flight_planner/`): V2 at the root with
  no JavaScript error, the Pilot application at `/v3/frame/` with its service worker limited to that scope; the
  Capacitor-style build redirects from its root to `frame/index.html`, anchor kept; the modules' declared files are
  in the service worker's copies after the first visit.
- **23 Oct 2026 — "Reload" after a new version, and no more "Try" page**:
  - The failure, reproduced in a fresh Chrome profile and in one with the old version: the click did reload, and the
    new version was served, but the "new version" notice came back after every load. So "Reload" seemed to do
    nothing, and only Ctrl+Shift+F5 seemed to help.
  - The cause: the service worker keeps the page as `frame/index.html`, re-reads it at that address, but checked
    each navigation at `frame/`. The launcher stamps `?v=` on `index.html` only, so the two always differed: a "new
    version" at every load.
  - Now:
    - a navigation is checked, and the page installed, at the address of its copy (a fresh install no longer shows a
      false notice at its second load);
    - "Reload" lets a waiting worker take over (`skip-waiting`, then `controllerchange`), or else has every copy
      fetched again without the browser cache (`refresh`), then reloads, after 8 s at most.
  - "Try" (`hello`) leaves the Pilot application: no menu entry, no cached copy, no help. `modules/hello/` stays as
    the developers' example, opened with `localStorage['sogFrame:dev'] = '1'`.
  - Tests (a marker added to `frame.css`): in a fresh profile and in a profile holding the old version, the notice
    appears, then one click serves the marker, and no notice comes back; no JavaScript error.
- **23 Oct 2026 — Lot 16, the simulator as the first source of the actual position** (asked by the user, from their
  workstation: X-Plane 12.4.3 with its web API on 8086; Little Navmap with Little Xpconnect and its web server on 8965;
  XPUIPC, Navigraph Simlink, Volanta, JoinFS and vmsACARS have no useful local API):
  - **Launcher**: `GET /__setup/sim/position` (`tools/sim_position.py`, standard library).
    - Asks X-Plane (REST v2), then Little Navmap (`/api/sim/info`, keys read from its source:
      `position.lat/lon`, `indicated_altitude` ft, `ground_speed` kt, magnetic `heading`).
    - Loopback only (127.0.0.1, then [::1]); only the ports can be set (`tools/.sim.json`, git-ignored).
    - At most one pass a second; both simulators are asked in parallel, 0.8 s each. On Windows a closed loopback port
      is refused only after about 2 s, so a simulator that did not answer at all is skipped for 10 s.
  - **Frame**: the simulator comes before the GPS and the network.
    - It is asked every 5 s while a flight is started and a launcher serves the page.
    - The GPS and the network wait while it gave a position in the last 15 s.
    - At start, its first answer comes before the GPS starts. The first test showed a GPS fix written before the
      first simulator answer.
    - `progress.actual.source` is `xplane` or `lnm`, and the badge says "X-Plane" or "Little Navmap".
  - **Tests** (X-Plane and Little Navmap not running: fake servers with the real APIs' shapes):
    - launcher route:
      - X-Plane wins over Little Navmap;
      - a second call within the second is answered from the last pass, without asking X-Plane;
      - no flight loaded, or 0° / 0°: Little Navmap;
      - X-Plane restarted (new ids): resolved again, and at rest the track is the true heading;
      - nothing: 204;
      - a port set in `.sim.json`: used; a closed port: answered in 1.6 s once, then skipped;
      - no `X-SOG-Setup` header: 403.
    - frame, on My flights with the GPS on as well:
      - badge "X-Plane" and `actual.source: 'xplane'`, which follows the simulator;
      - simulators off, then a GPS reading: "GPS";
      - Little Navmap alone: "Little Navmap";
      - 375 px fits; flight ended: badge hidden; no JavaScript error.
    - Lot 15 test (GPS, IVAO): unchanged.
  - **Found on the way, for fuel**: with Fuel open during a flight, fuel rewrites `current_flight.json` (about every
    10 to 35 s) without `progress.actual`. The frame's actual position is then lost at each of fuel's writes. This
    was already true of the lot 15 GPS. Reported to fuel's owner.
- **23 Oct 2026 — Lot 17, `keepScroll` in the frame** (asked by the coordinator):
  - fuel, report and flightlog each had a copy of `keepScroll(box, draw)` (bc4fb7dc0, 54a5297c8, e5639ccfc). Two of
    them also restored the focused field by hand.
  - `frame/lib/dom.js`, owned by the frame, now gives one `keepScroll(box, draw, { focus = true })`:
    - the same scroll keeping as the copies;
    - the focused field found again by `data-k` / `data-i` (fuel's and flightlog's convention), or by `id`, with its
      value, focus (`preventScroll`) and selection;
    - a checkbox or a select keeps the value the render gives it.
  - The frame keeps it for offline use (service worker shell).
  - The modules switch to it at their next pass, and their copies go.
  - INTEGRATION § 6 gains the rule: a render never changes the scroll, nor what is being typed.
  - Test (in the frame page, through an import):
    - a scrolling container and the page scrolled, a field focused with a selection, then the content redrawn;
    - kept: the container's and the page's positions, the focus, the selection, and the value typed during the draw;
    - `{ focus: false }`: the focus is not restored;
    - no JavaScript error.
- **23 Oct 2026 — The actual position written through `frame/lib/current_flight.js`** (fuel's fix b298763bc): fuel and
  report now re-read the current flight and replace only their own fields, so `progress.actual` is no longer lost.
  The frame's position service uses the same `merge` (`progressKeys: ['actual'], by: 'frame'`) instead of its own
  fusion, which did the same thing. The record now also gets `schema: 1`, and `updated_at` is the time of the write.
  The service worker keeps the file with the frame's shell. Test: lot 16's frame test with Fuel open, so that fuel
  and the frame both write: `actual` stays.
- **23 Oct 2026 — What the launcher's tree exposes under `sia/`** (aerodb's aecf6bf2f, VFR reporting points from the
  VAC charts):
  - `FRAME_SKIP` now lets `sia/vfr/` through as well as `sia/base/`. Re-read and checked on edge cases:
    - seen: `sia/`, `sia/base/…`, `sia/vfr/…`, `sia/vfr/index.json`;
    - left out: `sia/vfrx/…`, `sia/vfr_raw/…`, `sia/eAIP/…`, `sia/AIXM.xml`, and an `_index.json` anywhere, by the
      general rule. aerodb's index is `index.json`, so it is served.
  - The same rule refuses writes to a hidden path (400).
  - The rule is now written in SPEC § 2 (launcher transport).
- **23 Oct 2026 — Lot 18, the Pilot application on a tablet through the computer's launcher** (asked by the user: they
  fly X-Plane on the computer and want the map on a tablet or a phone, which no launcher serves):
  - **Design** (frame/SPEC.md § 3.10, `tools/lan_access.py`):
    - an opt-in second listener on the computer's private addresses, the same port, closed with the launcher;
    - a pairing code that is exchanged once for a long token in a strict cookie;
    - only the Pilot application's routes are open to paired devices.
  - **Where the request was changed, and why:**
    - **Not `0.0.0.0`**: one listener per private IPv4 address of the computer. `0.0.0.0` would also open a VPN or a
      public interface, and on Linux it clashes with the 127.0.0.1 listener on the same port.
    - **The code is not the credential**: six digits are short, and the code goes over http. The device gets a
      32-byte random token instead, and only its hash is stored, so "once per device" holds across restarts. A
      cookie (not localStorage) is needed because the files of `data/` must be protected too, and a script cannot
      add a header to an `<img>` or a navigation.
    - **An allow-list of routes**: a paired tablet reads and writes `data/` like the computer, but never reaches the
      keys, clone, imports or maintenance.
    - **No button in V2's Settings**: V2 is develop's code. The opening is `--lan` and, in V3, the settings card,
      handed to `frame/settings/` with the `lan()` context (code, addresses, QR, open / close, forget).
  - **Risks** (written for the user, also on the pairing page and in the console):
    - **A shared local network**: everything goes over plain http. On the same network, someone can read the
      traffic: the pairing code when it is typed, the token, and the data the device shows or writes. So it is for
      a trusted network (at home), never a public or hotel wifi. Brute force is bounded: 5 tries a minute per
      address, and a new code after 20 wrong ones.
    - **A device that is lost**: its token stays valid until "Forget the devices". Access is closed when the
      launcher stops, so a lost tablet reaches nothing until the launcher is opened to the network again.
    - **CSP**: unchanged. `connect-src 'self'` covers the device's own origin. The device's page keeps
      `form-action 'self'` (pairing form), `frame-ancestors 'self'` and `X-Frame-Options`.
    - **Cookies**: the strict cookie is never sent on a request started by another site. It does not protect
      against someone who can read the network (above). It is per address: if the computer's address changes
      (DHCP), the device pairs again.
    - **The router**: a port forwarded from the internet would arrive from a public address, which is refused (403).
    - **Windows firewall**: Windows asks to allow Python. The console says to accept it for private networks only.
  - **What the device lacks** (not a secure context): no service worker (so no offline use, shown in Diagnostic),
    no `crypto.subtle` (the data layer has its own SHA-1, checked equal to `crypto.subtle` on 13 sizes from 0 to
    200,001 bytes), no GPS (the badge says why), no clipboard ("Copy" buttons of fuel, report and website: reported
    to their owners).
  - **Tests** (the computer `Mitth`, 192.168.45.145; the device simulated by a second origin in Chrome,
    `http://192.168.45.145:8794`, with its own cookies, storage and no service worker):
    - HTTP:
      - unpaired: page 401 (pairing page, in German for a German browser), `data/` file 401, routes 401;
      - Host spoofed: 403;
      - wrong code: 401 with the reason; after 5 wrong codes even the right one waits (429);
      - right code: 303 back to a local path (an external `next` is ignored), cookie `HttpOnly; SameSite=Strict`;
      - paired: page, status (`lan: true`) and changes 200;
      - keys, `/__setup/lan` (GET and POST), clone, `PUT lnmperf-folder` and relax: 403;
      - without `X-SOG-Setup`: 403; a made-up cookie: 401; the computer itself (127.0.0.1): unchanged.
    - Unit:
      - private: 10/8, 172.16/12, 192.168/16, loopback, IPv4-mapped;
      - not private: 172.32/16, 100.64/10, public, link-local, ULA, documentation IPv6;
      - a new code after 20 wrong ones: the old code is refused and the new one accepted.
    - Browser:
      - the pairing page, then a wrong code, then the right code: the application opens;
      - on the device: no secure context, no service worker, no `crypto.subtle`; badge "Launcher on Mitth";
      - the launcher transport synchronises with no error and no conflict, so the SHA-1 is right;
      - a flight started from the device: the badge says "X-Plane" (fake X-Plane), and the computer's `data/` gets
        `progress.actual` from xplane;
      - GPS touched: the explanation; Diagnostic `page.offline` says why there is no offline use;
      - from the computer: `lan()` state, close (the address no longer answers), reopen with a new code (the device
        still paired, no code asked), forget (the pairing page again, then a new pairing works);
      - no JavaScript error.
    - Regressions: frame application bench, lot 16 simulator test, `frame/store/test/` 90 / 90.
  - **Known limits**:
    - The page's anchor (`#flightlog`) is lost at pairing: the server never sees it, so the device lands on
      `/frame/`, which is where the QR code leads anyway.
    - A page already open on a device whose token was forgotten gets 401s, and the launcher transport reports an
      error until it is reloaded.
- **23 Oct 2026 — Lot 20, security review of the local-network access** (review by the Analysis session of 1bfd85154,
  read only; fixes and a test per point):
  1. **Blocking: path traversal in `/__setup/batch`.** The check went through `posixpath.normpath` but the write
     through `os.path.join(DATA, *rel.split('/'))`, which Windows reads with `\` as a separator. So
     `x\..\..\tools\launch.py`, `C:\Users\…` or `secrets\..\..\secrets\ivao.json` could write (or erase, with
     `text: null`) any file: code run at the next start.
     - Now `data_file()` takes the path as it is and refuses `\`, `:`, control characters, empty, `.` and `..`
       components, trailing dots or spaces, Windows device names and absolute paths. Then the real path must stay
       under `data/`, which also stops a junction. This applies to every page, the computer's included.
     - The other routes that take a name were checked:
       - lnmperf: a single file name, no `\` `/` `:`;
       - vfr-import: four capital letters;
       - changes: only `since`;
       - data-list: a fixed list.
     - Found by the test: the tree of `data/` followed a junction, so it walked outside and, in the test, looped. It
       now follows neither links nor junctions.
  2. **The pairing code** works once and lasts 10 minutes. After a pairing or past that time, there is no code
     until the computer asks for one ("New code").
  3. **Brute force**: besides 5 a minute per address, 30 wrong codes in an hour close pairing until the next "New
     code" from the computer. The former "new code after 20 wrong ones" is gone: it reopened by itself.
  4. **Relay (SSRF)**: urllib followed redirects, http included, to any host, with the IVAO key. The airline's site
     comes from `airline/settings.json`, which a paired device can write.
     - The relay's opener now follows a redirect only to an allowed host over https, and drops the key when the host
       changes.
     - Its connection checks that the address really reached is public, before TLS and at every hop. A name that
       points to the computer's network is refused with 403.
  5. **Exhaustion**:
     - a body from the local network is 16 MB at most (413, refused before reading);
     - 5,000 changes a batch;
     - a device gets the tree of `data/` computed less than 2 s ago again, and a batch clears it, so a device never
       sees an old head after its own write.
  6. **Interfaces**: by default only the private address of the default route. The others (VPN, WSL, Hyper-V,
     Docker) only through "Open them too".
  7. **File types written**: a white list of data extensions (`.json .yaml .yml .md .txt .csv .geojson .fms`, and
     `.js` checked by `data_guard`), for every page. A `.html`, `.svg` or `.xml` would run from the same origin as
     `/__setup/`. The list covers every extension in the real `data/` and every module's writes. A deletion may name
     any data file.
  8. **Cookie**: named `sog_lan_<port>`.
  11. **Forgetting one device**: through its id (start of the hash), with a short name from its browser.
  12. **SPEC § 3.10**: a paired device is a trusted member, and writes all of `data/` as the computer does.
  - Notes 9 (rebinding) and 10 (no leak of the code) needed nothing.
  - **Settings card** follows:
    - the code with its minutes left, "no code in progress" or "pairing closed", and "New code";
    - the paired devices, each with "Forget";
    - the computer's other addresses, closed, with "Open them too";
    - the help's last bullet is updated in the four languages, with its fingerprints.
  - **Tests**: `t_l20` bench, 76 / 76.
    - The three paths of the review, and 17 other bad ones, are refused: nothing written outside, and a traversal
      erase refused too. A junction inside `data/` is neither followed by the tree nor written through. A good path
      is written then erased.
    - `.html .htm .xhtml .svg .xml` and no extension are refused; `.yaml .md .txt .geojson` accepted; erasing a `.html`
      accepted. 5,001 changes refused.
    - The code: present for 10 min; after a pairing there is no code, and the same code again gets "no code in
      progress"; a new code lets a second device pair.
    - The cookie is `sog_lan_<port>`; the old `sog_lan` name is refused.
    - One device forgotten: it gets 401, the other 200.
    - A 17 MB body from the device: 413 without reading. After a device's batch, its next tree is the new one.
      Traversal and `.svg` from the device: refused.
    - Unit: the code expires; 30 wrong codes from 30 addresses close pairing, after which even the right code is
      refused, and "New code" reopens it; the 6th wrong code from one address waits.
    - Relay: a site leading to 127.0.0.1 gets 403; http and unknown hosts are refused. Redirects to http, to an
      unknown host and to a private address are not followed; to the same host the key is kept; to another
      application host it is dropped. A real IVAO call still works.
    - Addresses: only the main one by default; "all" tries the others (one absent here is reported, not opened).
    - The card: code and minutes, "no code in progress" after a pairing, "New code", "Forget" on one device.
    - The device in Chrome: pairing, launcher transport, X-Plane position, Diagnostic, as in lot 18.
  - `frame/lib/clipboard.js` (fuel, 423840c4f) is in the table of § 3.9. The frame does not load it itself, so it is
    not in the service worker's shell; modules declare it in `meta.files`.
- **23 Oct 2026 — Lot 19, nothing leaves the device without a trigram** (seen in the user's `data/`: an untracked
  `pilot/ANON/`, written while the identity had no trigram):
  - **Where**: in the data layer and the frame, not in each module. Fuel, maps, report and flightlog keep writing
    `pilot/${trigram || 'ANON'}/…`; the layer gives `pilot/ANON/` the `cache` policy, so no module changes.
  - **Without a trigram, a pass sends nothing at all**, not only `pilot/ANON/`. A commit needs an author, so the
    git exchange is skipped too. The launcher refuses a batch without a valid author, as asked.
    - Rejected: sending the other prefixes anonymously. That is what wrote commits "? : …" and the ANON folder.
  - **Old queue**: an entry under `pilot/ANON/` queued before the rule is moved into the cache at the next pass,
    instead of leaving.
  - **Taking over** (frame, `adoptAnon`):
    - the moment the trigram is set, then after each successful pass (once per pass, never at every write, so the
      GitHub transport does not read the tree each time);
    - copy to `pilot/<TRI>/`, or the newer one wins and the other goes to the conflicts;
    - then the ANON copy is removed, and its deletion is sent if the repository held it, so the untracked folder
      empties itself;
    - one notification with the count.
  - **Invitation**: the "Trigram?" button and one notification per device. The settings' Identity card already
    warns when "several users" is ticked.
  - **Tests** (`t_l19`, launcher transport, 21 / 21, twice):
    - without a trigram: the button and its notification, not twice;
    - writes under `pilot/ANON/` stay on the device (`cache` policy, nothing in `data/pilot/ANON/`), and an old queued
      entry is moved there;
    - a `cr/` write is held (pending 1, not in `data/`);
    - trigram set:
      - the button hides and a "3 documents taken over" notification shows;
      - the device copy, the old queue entry and a `pilot/ANON/` already in `data/` are taken over under `TST`;
      - the newer `TST` document is kept, the other goes to the conflicts;
      - `data/pilot/ANON/` is emptied, and the held `cr/` write is sent;
    - launcher: an empty author, `ANON`, and a write under `pilot/ANON/` are refused; a deletion there is accepted;
    - no JavaScript error.
    - Regressions: `frame/store/test/` 90 / 90; the frame application bench, whose first GitHub commit no longer
      carries `pilot/ANON/hello.json`, only `pilot/TST/hello.json`; the simulator test.
- **23 Oct 2026 — Lot 21, screens loaded on demand** (measure 3 of the phone audit, decided by the coordinator):
  - **What**:
    - Settings, help and roadmap leave `index.html`. The frame injects their scripts, in order, the first time
      their screen opens, and checks the address again after loading.
    - A module's help loads after the module has mounted. `ctx.help.open()` and `link()` work without it.
    - The help is kept at installation in the application's language only (`SogHelp.files(lang)`, added to
      `help.js`); the other languages are kept the first time they are read.
  - **Measured before / after** (same script `audit_run.py`, phase 1; fake GitHub serving the files uncompressed;
    Chrome with a cleared profile, 375 px, CPU ×4, Fast 3G; three runs after, identical within 30 ms):
    - DOMContentLoaded: 4.2 s → 2.8 s.
    - menu: 5.4 s → 4.1 s (−1.3 s).
    - first module (Fuel) mounted: 8.8 s → 7.4 s (−1.4 s).
    - files loaded before the module: 29 (989 KB) → 21 (765 KB).
    - installation: 88 files, 2,417 KB → 82 files, 2,249 KB (−168 KB: the help in three other languages).
    - next opening offline: unchanged (menu 0.12 s, module 0.34 s).
    - Over real gzip (Pages), about a third of the bytes: the network share of the gain shrinks, the CPU share stays.
  - **Tests** (`t_l21`, 12 / 12):
    - the menu appears with none of these scripts loaded;
    - after the module, the help is loaded (panel drawn) but not Settings;
    - `#settings` loads and draws, with its help panel; `#roadmap` and `#help` draw;
    - `#settings` left 5 ms after opening draws nothing over Fuel;
    - in German, the cache holds `pilot.de.md` and the English tutorials only;
    - Spanish read afterwards is kept;
    - no JavaScript error.
- **23 Oct 2026 — Lot 22, three bugs from Features SOG's second pass and two additions**:
  1. **Header wider than a phone**:
     - The bug: at 375 px, with "←", the X-Plane badge and "Sync error", the header was 409 px (423 here). Measured
       cause: the page grid's single `1fr` column cannot go below its content's minimum width, so the header widened
       the whole page.
     - Now:
       - columns `minmax(0, 1fr)`, and the header has `overflow: hidden`;
       - on a phone the back button is its arrow only, and the position, launcher and trigram badges are their icon
         only (labels in the tooltips);
       - 44 px targets that shrink only when crowded.
     - Measured: 375 px with back, X-Plane and conflicts, in en, fr and de; all eight items forced visible, still 375
       px.
  2. **The previous flight's position for 1.5 s**: the frame clears `progress.actual` when the service stops (report
     saved, departure cancelled, more than 24 h, here or elsewhere), and at a new departure when it is older than
     `started.at`. Maps is told to ignore an older `actual.at` too.
  3. **A refused write blocked the queue for ever**:
     - The launcher now names the path in its 400 answers (path, type, data format, `pilot/ANON/`).
     - The launcher transport turns that into `refused`. The data layer takes the write out of the queue into the
       conflicts (`side: 'refused'`, with the reason and the transport) and sends the rest at once.
     - The conflicts screen says "Write refused: <path> — take it back or set it aside"; "Take back" queues it again,
       a deletion included.
     - The frame's own error messages (offline, repository moving, no transport, "refused by the server: …") follow
       the application's language. A server's detail is quoted as it is.
  - **Additions**:
    - `ctx.layout.with`, and the `frame-layout` event at each pane opening or closing (for Fuel's "Show the map").
    - `frame/lib/time.js` (`fmtZ`, `fmtZLocal`, `fmtDateZ`), the rule "every time in UTC with Z". The frame uses it
      for the sync tooltip, the pending queue, the conflicts and the position badge, and gives it to Settings as
      `time`.
    - `time.js` is imported in parallel with the start, awaited before the first drawing. It is in the service
      worker's shell.
  - **Tests**:
    - `t_l22` in en, fr and de: 7 / 7 each — header in the window, refused write out of the queue with its conflict
      and its line on the screen, position cleared at the stop and at a new departure, no JavaScript error;
    - time.js: "16:30Z", "16:30Z (18:30)", the date in en and de, empty or unreadable gives "";
    - the sync tooltip in Z;
    - `frame-layout` `{ main: fuel, pane: maps }` then `pane: null`.
    - Regressions: `frame/store/test/` 90 / 90, lot 16 simulator test, lot 19 bench 21 / 21.
- **23 Oct 2026 — Lot 23, `aerodb/lnmperf.js` and `aerodb/aar.js` out of the service worker's shell** (measure 6 of
  the audit). aerodb loads both the first time they are asked for, and the service worker keeps them then. Measured:
  - **static count** (`audit_sizes.py`): installation 2,191 KB → 2,180 KB raw (735 KB gzip), 78 → 77 files. The two
    files weigh 32.5 KB raw (11 KB gzip), not the audit's "−90 KB": that figure also counted `sheets.js`, which stays.
  - **really kept** (fresh service worker, fake GitHub, no launcher): 81 files, 1,915 KB. `aar.js` is no longer kept
    (−6 KB) until the map draws AAR tracks. `lnmperf.js` is kept anyway: aerodb starts the `.lnmperf` follow-up 1.5 s
    after every opening (`lnmAuto`), even with no launcher, so it loads it at once.
    - The real gain for `lnmperf.js` (27 KB) needs aerodb to start it only when a launcher serves the page (it needs
      `/__setup/lnmperf`). That is a line in `frame/aerodb/aerodb.js`, for aerodb.
  - Since lot 21 the installation went from 2,249 KB to 1,915 KB, mostly through maps' lazy `outlines.js`
    (21a742eb8).
- **23 Oct 2026 — Settings' Synchronisation card in UTC** (lot 23, `frame/settings/settings.js`, noted in the settings'
  DECISIONS): "Last sync" and the pending writes' times go through `c.time` ("23/10/2026 16:56Z", "16:56Z" the same
  UTC day). Checked on screen.
- **23 Oct 2026 — Lot 24, the first module never waits for the network** (asked after fuel's a6755394e: Fuel drew 59
  ms after its mount, but the frame called it 2.8 s after the menu):
  - **What blocked**: `await loadAirline()` before the first route. Over a repository's first pass,
    `airline/settings.json` costs the whole ref → commit → tree → blob chain, about 2.8 s at Fast 3G (with a 2.5 s
    cap). No module needs it at mount:
    - fuel reads `transitionFt` when it formats;
    - report reads `ctx.airline` at each render;
    - website reads its own settings.
  - **Now**:
    - the airline is read in the background, with `frame-airline` when it arrives or changes;
    - the relay waits for that first reading only for an unknown host;
    - the launcher is looked for only over http (never on GitHub Pages).
  - **Found on the way, by the same bench**: with Fuel mounted at once, its reference reads started during the
    repository's very first pass. Each read with no tree yet read its own ref → commit → tree chain: 54 calls instead
    of 9, 2.1 MB instead of 381 KB, a first pass of 12.6 s instead of 4.1 s.
    - Now `treeNow()` shares the tree being read between the pass's take-over of local copies (`adoptLocal`) and the
      first file reads.
    - `liveTree()` shares its read of the moment too.
    - Only a read in progress is shared: nothing is kept after it, neither a failure nor an ageing tree.
    - A first version kept the result 2 s. The store bench caught it: after its offline test, the next tests got the
      kept "offline", 43 / 88. `FrameData.reset()` now clears these shared reads.
  - **Measured** (audit kit, first GitHub pass, Fuel, real tree of the data repository, CPU ×4, Fast 3G, 375 px; two
    runs each):
    - menu: 0.69 / 0.67 s → 0.69 / 0.67 s (unchanged);
    - Fuel's fields: 3.44 / 3.40 s → 0.84 / 0.84 s (target 1.5 s);
    - first pass: 4.1 s, 9 calls, 381 KB → unchanged;
    - Fuel's references (now drawn first, filled after) all arrive by 5.8 s, in parallel.
  - **Tests**: `frame/store/test/` 90 / 90 (uncached run); frame application bench (the airline still reaches it,
    step 8); lots 19 (21 / 21) and 21 (12 / 12); no JavaScript error.
  - **Audit kit** (`audit_kit/`, outside the repository): the per-phase counter missed reads that ended during a
    pause, because `cdp.py` stores events only during a call. The map's reads (11 calls, 7.9 MB, including
    `airspaces.json`) were then counted nowhere. The counter now drains the events until the network rests.

- **24 Oct 2026 — Lot: the phone's bottom tab bar, tabs as groups of modules, status line, fixed view** (asked by the relay
  cloud, holding the ergonomics role; the user's decision "option A" of 24 Oct, `docs/technique/V3_SPECIFICATION.md` § 7.1;
  branch `v3-cadre-barre` from `v3` 708264389):
  - **What the relay asked, what I chose.**
    - *The bar*: Préparer · Carte · CR · Vols · Réglages, icon above a one-word label, 44 px targets, ≥ 56 px plus the safe
      area, `--sog-surface` and a top hairline, selected = filled icon on a soft pill: done as asked. No hamburger on a
      phone: the button and the drawer are removed (`#fBurger`, `body.f-nav-open`, the phone rules of the four design sheets).
    - *Sticky, not `position: fixed`*: the bar is the last row of the body grid with `position: sticky; bottom: 0`. Same look
      (it sits at the window's bottom, over nothing), and nothing needs `padding-bottom` on the page nor on the fixed view:
      the view is simply above it. Only what is itself stuck at the bottom clears it through `--f-tab-space`: `.f-bar` (fuel's
      result bar: `bottom: var(--f-tab-space, 0px)` in `primitives.css`) and `.f-notes`.
    - *Tab = group*: `APP.tabs` (frame/INTEGRATION.md § 9). The module list in a tab is by id; an id that is not in
      `APP.modules` is skipped, so `atmosphere` works registered or not (the relay's later `APP.modules` entry needs no
      change here). The group's tab is selected from the module **shown** (`current`), not from the address: `#atmosphere`
      unregistered falls back to the first module as before (Fuel), Préparer selected, no error.
    - *Réglages*: the tab is a `screen` tab; it opens `#settings`, which the frame already shows over the module (same screen
      as ⚙, same toggle behaviour). While Settings is open the tab is the selected one; Help and Conflicts leave the module's
      tab selected.
    - *Rail on a screen*: unchanged (every module that has a screen, level filter, current marked). I did not mark the tab's
      group in it (optional in the brief): the sub-tabs say it better where it matters.
    - *Added by the relay mid-lot* — **group sub-tabs**: when a tab has two or more registered modules at the device's level,
      the frame draws a `.f-tabs` row (one button per module, the module's verb, current marked, 44 px) just above the module,
      phone and screen. With `atmosphere` at level 3 and the device at 2 the row is not drawn (one module only); tested with a
      stub `atmosphere` registered at runtime. Fuel's own "Préparer / Fiches" tabs stay inside Fuel (the word "Préparer"
      now appears twice on Fuel's page, in the bar and in Fuel's own tab: for the ergonomics session to look at).
    - *Status line*: only the first case ("Vol en cours › Carte", `started` not null, no age limit, unlike the live position's
      24 h: a forgotten started flight stays visible, which is what a status line is for). **The second case ("CR à écrire pour
      le vol du <date>") is skipped**: it needs My flights' logic (reports saved, site log, network sessions); the frame must not
      duplicate it. If wanted, flightlog should publish a small record (for instance `cache/flightlog/pending.json`) that the
      frame can read.
      Dismissal: kept in `sessionStorage` per departure date (`sogFrame:statusOff`), a page variable when the storage is
      unavailable. The data comes from `liveCheck`, which already reads the current flight on every change: no new read.
    - *Fixed view*: `meta.fixed` read with the level at start (`moduleFixed`), applied before the module loads (no jump) and
      again from its `meta`. `<html class="f-fixed">`, `100dvh` body, view in the grid row between header and bar (no
      `calc` of heights), no padding. Off while a frame screen is over the module (it scrolls as a page). Judgement call:
      a fixed module gets **no folded help panel nor welcome card** (they would sit above it in a view that cannot scroll).
      `modules/hello` is not touched (the brief forbids touching `modules/*`): the contract is documented in
      INTEGRATION § 9.2 and was tested by intercepting `modules/hello/module.js` with a fixed version (a flex column: a
      striped "map" and a 34 % scrolling sheet).
    - *Designs*: each of the four mock-ups got its counterpart in its own sheet (see `frame/design/DECISIONS.md`).
  - **Measured** (Chromium, 390 × 844, 375, 360; `env(safe-area-inset-bottom)` is 0 there, so the safe-area padding could not
    be seen on a device: it is a rule, not a measurement):
    - bar: **57 px** = 56 px of tabs + 1 px hairline (standard, cabinet, field, swiss, cupertino), **65 px** in `material`
      (`--f-tab-h: 64px`), 60 px in `metro` (blocks: 2 px above, a 4 px rule inside); every tab 78 × 56 px at 390, 75 at 375,
      72 at 360; the bar's bottom is the window's bottom;
    - safe-area rule: `.f-tabbar { padding-bottom: env(safe-area-inset-bottom, 0px) }` (the bar's own colour continues
      under the home indicator) and `--f-tab-space: calc(var(--f-tab-h) + 1px + env(safe-area-inset-bottom, 0px))`;
    - labels: 11 px, 10 px at 400 px and less; the longest ("Einstellungen", "Vorbereiten") fits at 360 px in the five designs
      (checked in four languages); status line 46 px (44 + border); sub-tabs 44 px;
    - fixed view at 390 × 844: header 0–57, view 57–787 (730 px), bar 787–844; `scrollHeight` = 844, the wheel does not
      move the page; at 1280 × 800: view 57–800.
  - **Checked**: five designs (plus cabinet and field for errors), day and night, 390 × 844 and 1280 × 800: five tabs on the
    phone, none on a screen (rail), one selected (filled icon, pill), targets ≥ 44 px, `#atmosphere` / `#website` / `#hello` /
    `#settings`, tap sequences (Carte → Réglages → Préparer returns to Fuel), Fuel's sticky result bar above the bar after
    scrolling to the end, no `pageerror`. **No horizontal scroll from the frame**; the page is 402–405 px wide on `#fuel` at
    390–375 px because of Fuel's own `.fu-when` row (`modules/fuel`, the "Now / +30" button): the same on the base commit
    (measured on a `git archive` of 708264389), not touched here.
  - **Not done / to see**: no iOS device (the bar's safe area and the blur of `cupertino` are untested there); `atmosphere`'s
    own commit (c1ce8886 on GitHub) was not seen; `frame/lib/test` has no test of the bar (tests were Playwright scripts
    outside the repository).
- **24 Oct 2026 — Lot: the "i" status button of the header, a one-row header, heights for modules in the dual view, a weaker
  `display` rule** (asked by the cloud relay, holding the ergonomics role, from the user's decisions of 24 Oct; branch
  `v3-cadre-info` from `v3` 58a43041d; `docs/technique/V3_SPECIFICATION.md` § 7.1, "Answers of the user, 24 Oct (afternoon)").
  - **1. The status line becomes the "i" button.**
    - Removed: the status line of the Préparer tab, `status: true` of `APP.tabs`, `paintStatus` / `hideStatus`, the
      `sessionStorage` key `sogFrame:statusOff`, the `.f-status` rules (also in the print list of `primitives.css`).
    - Added: `#fInfo` (icon `info`, already in `icons.js`), before ? and ⚙; a badge drawn by `#fInfo[data-badge]::after` (a
      `--sog-ok` dot inside the button, so the header's `overflow: hidden` cannot clip it; no extra DOM that `headIcon`
      would wipe); a pop-up that is the frame's question window (`modal()`, now with a class parameter) placed under the
      header on the right (`.f-info-modal`), not a new primitive: Escape and the document-level key handling are the
      existing ones, ✕ and a touch outside close it, a change of address closes it, and it follows the state while open.
    - **Judgement calls.** The badge counts "Vol en cours" and "CR à écrire" only; the data line and the offline line are
      always / often there and are a state, not news, so "no badge when only the data line applies" extends to the offline
      line. The data line is always listed (the pop-up is where the synchronisation state lives on a phone, where the header
      shows only a dot and a figure); with the local transport it says "on this device, nothing to synchronise" instead of
      "synchronised n min ago". Its touch goes to Settings (the synchronisation control), or `#conflicts` when there are
      conflicts. A started flight needs only `started` not null, as the user wrote (the old line also required `started.at`);
      no 24 h limit, as before. The "Flight in progress" line is listed only if the maps module is registered.
    - `ago()` now says the day unit in the language (j / d / T / d): it said "3 j" in English too (also in the header's
      sync label).
    - **The pending record** `cache/flightlog/pending.json` is read through a frame adapter (`frame-info`) that declares
      `reads: cache/flightlog/` (policy cache) and `writes: pilot/handoff.json` (policy cache, the same record and policy as
      flightlog's own hand-over): `data.cached()` first, `get` only if the file is on the device, because a `get` of an
      absent file would send a remote transport looking for it in the tree. `watch('cache/flightlog/')` redraws.
      Contract: INTEGRATION § 10.1. **Schema 2** (the relay's messages of the day, flightlog commit 1f52c19a9): each entry
      has `handoff: { family, values }`; a touch writes `pilot/handoff.json` = `{ to: 'report', from: 'flightlog', source:
      "Mes vols" in the device's language, at, fresh: true, family, values }` then opens `#report?from=flightlog`. **`to:
      'report'` is mine to add: the relay's first message said `{ fresh, values }` only, but report's `takeHandoff` ignores a
      record without it.** An entry without `handoff` (schema 1) opens `#flightlog`. The query carries only `from=flightlog`
      (the earlier brief's `date`, `dep`, `arr` in the address are dropped on the relay's later word: report ignores
      `ctx.query` and reads the hand-over).
    - A touch on a CR line that is already at the same address calls `route()` again (report takes the hand-over at its
      mount); other lines do nothing in that case. An address chosen in the pop-up is a menu choice (no "←" to the screen left),
      except `#report?from=flightlog` (an explicit passage: "← Mes vols").
  - **2. The header height bug (57 → 73 px).**
    - **Cause**: the header's back button is `#fBack.f-back`, and `frame.css` also had a generic rule `.f-back { margin: 4px 0
      var(--sog-gap) }` meant for the "←" paragraph (`<p class="f-back">`) of help and join pages. The 4 + 12 px of margin made
      the button 44 + 16 = 60 px in a row that sized itself to its tallest child: header 6 + 60 + 6 + 1 = 73 px. It showed
      every time the back button was shown: `#report` after the map, `#report?from=maps`, and also `#maps` itself when it
      is reached with a back button (`#maps?from=report`, or a passage from another module), which is the maps lot's "stays so
      on returning to `#maps`". Settings and help have no back button (they open over the module) and kept 57 px; a plain visit
      of `#maps`, the browser's back and the "←" of the header (it hides the button on arrival) give 57 px again.
    - **Fix, in depth**: (a) the help rule is scoped to `p.f-back`; (b) `.f-head > * { margin-top: 0; margin-bottom: 0 }`; (c) the
      header is `height: var(--f-head-h)` (57 px) with `flex-wrap: nowrap` and `overflow: hidden`: a row can no longer grow, whatever
      is put in it. `--f-head-h` replaces the 57, 70 and 86 of the rail and pane rules.
    - **Measured** (Playwright, 390 × 844 touch and 1280 × 800, a `git archive` of `v3` 58a43041d against this tree): **before**
      73 px at `#report` and `#report?from=maps` (back button shown), 57 px at `#maps`, at Settings and after "←" or the
      browser's back; **after** 57 px in all of these, and at 360 px, in the seven designs, also after help opened and closed.
  - **3. Heights for modules in the dual view.** `:root` gets `--f-head-h`, `--f-vh` (dvh), `--f-view-h` (context-aware: the
    plain fixed view; `.f-view.f-split` sets it to `--f-split-h`; `.f-pane` to `--f-pane-h`), `--f-split-h`, `--f-pane-h`
    (INTEGRATION § 9.2 gives the table). **The frame also applies them**: `html.f-fixed .f-view.f-split > .f-module` gets
    `--f-split-h`, and the pane's module gets `data-fixed` (set by `openPane` from `meta.fixed` after the import, before
    `mount`) and `.f-pane > .f-module[data-fixed]` is `--f-pane-h` high, a flex column. So maps can drop both of its copies
    (`100dvh − 86 px − 44 px`, `100dvh − 57 px − 32 px`) in its next lot. The pane keeps its `max-height` (now a variable,
    `--f-pane-max-h`) and its 44 px close bar. A module that is not `fixed` is untouched. Judgement call: I did not change the
    pane's vh to dvh for the sake of it, it comes with `--f-vh` (same on a screen).
  - **4. The `display` rule.** `html.f-fixed .f-view:not(.f-split):not(.f-over) > .f-module` (five classes, which forced
    `!important` on the maps tuning page) is now wrapped in `:where()`: no weight, the same layout for a module that sets no
    `display`. The two new rules (split main, pane module) are weightless too. Checked: `[data-module="maps"] { display: grid }`
    wins without `!important`; without it the root is still a flex column.
  - **Designs.** No sheet needed a change: the header is 57 px and the "i" button fits in all seven (the `.f-head button`
    rules of metro, swiss, cupertino and material give it the same look as ? and ⚙); the pop-up's rows are overridden at
    `.f-info-modal .f-info-row` (two classes) so the flat-button borders of metro and swiss do not hit them.
  - **Checked** (Playwright + Chromium, 390 × 844 touch, 360 and 1280 × 800, seven designs set through `device/design.json`;
    scripts outside the repository): the "i" button 44 × 44 and inside the window at 360 px (back button shown, page 360 px
    wide); no badge with nothing, badge with a seeded started flight (written through `FrameData`) and with a seeded
    `pending.json` of two flights; the pop-up's lines in the four languages; rows of 44 px or more (57 / 58 px for two lines),
    ✕ 44 px, the sheet inside the window; Escape and ✕ close it; touches: flight → `#maps`, CR with a `handoff` → `#report?from=flightlog`
    (report took the hand-over, the record was consumed, "← Mes vols" shown, header 57 px), CR without → `#flightlog`, data →
    `#settings`; the offline line when the browser goes offline; header 57 px in all the cases above; pane module 670 px =
    800 − 86 − 44 and pane 714 px, split main 711 px = 800 − 57 − 32, no page scroll, in standard, metro, swiss, cupertino and
    material; phone fixed view 730 px (844 − 57 − 57); weightless `display` rule; no `pageerror`. `tools/format_sources.py` run;
    syntax trees (acorn) and CSS rules (the browser) before / after identical for the four formatted files.
  - **Not done**: no real flightlog record (the lot of flightlog is parallel: the seeded record follows the contract given by the
    relay); no iOS device (the pop-up under the notch and the badge ring on the blurred cupertino header are untested there);
    the "i" pop-up is a centred-right sheet, not an anchored popover with an arrow (a veil covers the page). `modules/*` untouched:
    maps still carries its copies of the two heights and its `!important`, to drop in its next lot.
  - **Docs**: SPEC § 3.1 (button, one-row rule, heights, weightless rule), INTEGRATION § 9.1 / 9.2 / new § 10, help intro ×4
    (a bullet on the "i" button; `pilot.*.md` regenerated), CHANGELOG, `docs_bundle.js`.
- **24 Oct 2026 — orientation locked to portrait** (user: "en attendant, on verrouille l'orientation"; done by the cloud
  relay, `relais-cloud.md`). `orientation: portrait` in the manifest and `screen.orientation.lock('portrait')` tried
  at start when the application runs standalone (ignored otherwise: a Safari page cannot be locked). Not done in
  `.github/workflows/ios.yml`: that workflow still wraps the V2 site, whose landscape layouts are wanted; the plist
  key is written in SPEC § 3.6 for the V3 shell lot. To remove when the landscape layout (map at the left, block as a
  right column) is decided and built.
- **24 Oct 2026 — Lot: the three-position sheet becomes a frame primitive; maps adopts it and takes the frame's heights**
  (asked by the cloud relay, holding the ergonomics role: `docs/technique/V3_SPECIFICATION.md` § 7.1, "Shared code between maps
  and atmosphere"; branch `v3-cadre-feuille` from `v3` b03bd1883). One exception to "the frame touches no module", granted by
  the relay because the two halves must land together: `modules/maps/module.js` and its documents.
  - **What was built.** `frame/lib/sheet.js` (`createSheet`, `POSITIONS`), the `.f-sheet*` rules and `--f-sheet-*` tokens in
    `frame/design/primitives.css`, `frame/lib/test/sheet.html` (a bench on a bare page), INTEGRATION § 11 and one sentence in
    § 9.2, SPEC § 3.9 and the design SPEC's primitives table. The code is the best of the two copies: maps' (pointer capture,
    live follow, nearest position, flick above 0.8 px/ms, tap, keys, `locked`, the `onChange` / `onSettle` pair and the
    `transitionend` settle) and atmosphere's shape (`ignore`, no module state), with `AbortController` instead of
    never-removed listeners (`stop()` now detaches everything).
  - **Judgement calls.**
    - *Positions are names* (`'collapsed' | 'default' | 'expanded'`, `data-sheet` too), as the relay wrote; a rank 0, 1, 2 is
      still accepted by `set()` and `pos:` to ease a port. The CSS of a module that keyed on `data-sheet="0"` changes.
    - *The `panel` of the options is the whole sheet* (header plus content), not "the scrolling part": it is the element
      whose height changes, as in both copies. The scrolling part is a new class, `.f-sheet-body`; `.f-sheet-panel` stays
      `overflow: hidden` (a header must not scroll away). The brief's "panel `overflow: auto`" is therefore on the body.
    - *Tokens*: `--f-sheet-head` 45 px (header 44 + the hairline, the collapsed height), `-default` 38 % / 35 % from 761 px,
      `-expanded` 70 %, plus the two floors both copies had (`-default-min` 170 px, `-expanded-min` 260 px) as tokens too.
      Values are `<n>%` or `<n>px` and nothing else (the script parses them; no `calc()`), defined with `:where()` so a module
      overrides them on its root with no weight fight. The heights are parts of the root's content height; `panel` must be a
      direct child of the root (`.f-sheet > .f-sheet-panel`).
    - *The grip bar is a `::before`* of the grip (no `<span class="…-pill">` to write) and is drawn with
      `color-mix(in srgb, var(--sog-muted) 55%, transparent)`, **not** `--sog-border` as the brief said: maps' pill is that
      colour and the lot's gate is a pixel-identical Map screen; `--sog-border` (≈ 1.35 : 1 on a white surface, against ≈ 2.4 : 1 for the muted bar) would be visibly
      fainter. The hairline on top is `--sog-border`. To change the bar everywhere, change that one line.
    - *Look kept as it was*: the upward shadow stays `0 -2px 8px #0000001a` (not `--sog-shadow-up`, which is `none` in the flat
      designs and heavier in the others), so no design changes.
    - *`labels` takes a function or an object*, and sets both `title` and `aria-label` of the grip (maps wrote the position
      into `title` only; the screen reader now hears the position as well, the one visible difference).
    - *`set()` schedules `onSettle`* (debounced with the gestures' own), except the starting placement: a caller that
      resizes its map in `onSettle` no longer needs a `ResizeObserver` for a programmatic `set()`. Maps keeps its own
      observer (it also covers rotation); both feed the same timer.
    - *`locked()` refuses the pointer gestures and not the keyboard*, as maps did.
    - *Collapsed hides every child of the panel but the header* (`display: none`), which replaces maps' rule on its three
      blocks; it is generic, the sheet still never knows what is inside.
    - *The grip and ✕ rules weigh three classes*: the first run showed cupertino's `[data-design="cupertino"] :is(button, .f-btn)`
      winning over a two-class rule and turning the title blue; with the third class all seven designs are pixel-identical.
    - *Pointer capture is in a `try`*: a synthetic event (the bench) or a finished pointer throws `InvalidPointerId`.
    - *Not done*: the sheet is not in `labs/design_primitives.html` (the design agent's page; archived on 11 Nov 2026 in `_archives/2026-11-11_labs/`); no print rule for it (a
      fixed module is not printed).
  - **Maps' side** (`modules/maps/DECISIONS.md` has the full entry): the local `createSheet` and its CSS are removed; the pane
    and split height rules and the `!important` too (the frame applies `--f-view-h`, § 9.2); atmosphere is not touched.
  - **Measured** (Playwright + Chromium, the launcher on the synthetic SIA base, tiles stubbed; "before" = `git archive` of
    b03bd1883 on its own launcher): the three positions 45 / 277.4 / 511 px at 390 × 844, 45 / 260 / 520.1 px at 1280 × 800;
    screenshots before / after **identical to the pixel at 390** (4 states), at 1280 the only differences are 88 pixels of at most
    5 / 765 in the frame's header (above the module; not in the sheet), the dual-view pane and split main at 1280 are the same size
    to the tenth of a pixel and differ by 1 to 2 levels on a few anti-aliased edge pixels; seven designs at 390, sheet header
    crops identical; bench 76 / 76 at 390 and at 1280.
- **24 Oct 2026 — Lot: overlay layer and full screen for fixed modules, header slimmed on a phone, group switch by popover**
  (asked by the cloud relay, holding the ergonomics role; branch `v3-cadre-plein` from `v3` eea37db50; the user's words of
  24 Oct, 14:00 and 14:05, `docs/technique/V3_SPECIFICATION.md` § 7.1: "Ce n'était pas le deal. header, carte, carte, footer.
  Les autres infos sont mises ailleurs." / "trop d'éléments sur le header. Prévoir une exemption pour certains boutons communs.
  Prévoir un « full screen » pour supprimer le footer et/ou le header." / "maximiser l'espace alloué à la carte").
  - **1. Overlay layer** (`ctx.overlay`, INTEGRATION § 9.3). Chosen between the two shapes of the brief: the frame creates
    the layer before `mount` and hands the two column elements (`left`, `right`) plus a `button()` helper; the module may say
    which element is its map (`over(el)`). *Why a sibling of the module's root, not a child*: maps and atmosphere write
    `el.innerHTML`, which would wipe a layer put in the root; the layer therefore sits in the view (`.f-view`, or the pane
    `aside`) and is laid in pixels over the map element (a `ResizeObserver` on the root and the map, a `MutationObserver` on
    the root's children only to find a map added after `mount`; both justified in the code, geometry written only when it
    changes). *Why pixels, not CSS*: the map's height moves with the sheet, and the root's layout belongs to the module;
    covering exactly the map makes "never over the sheet" true by construction. Default map element = the root's first child
    that grows (maps' toolbar line is first today, its map `.mp-box` has `flex: 1 1 0`); `over(el)` for any other layout.
    The right column wraps to a second column on its left when the map is too low (`flex-wrap: wrap-reverse`), so no button
    can reach the sheet. `.f-ov-btn`: 44 px visible, 48 px hit (a `::after` of 2 px), `--sog-surface` at 92 %, hairline, light
    shadow; **the radius is `min(50%, --sog-radius × 22)`: round in every design but `cabinet`, `field`, `metro` and `swiss`,
    whose radius is 0 and keep square buttons** (the user said "round"; the angle-free designs are mock-ups to be decided, one
    line to change). Three-class rules, as the sheet's, so the designs' button rules do not reach them. A pane gets the layer
    without the full-screen button.
  - **2. Full screen** (INTEGRATION § 9.4). `html.f-full` (only with `f-fixed`): header, bar (phone), rail (screen) hidden; the
    variables `--f-head-h` and `--f-tab-space` fall to 0 so every height follows (`--f-view-h` = `--f-vh` less the safe areas).
    **Judgement call: on a screen the rail is hidden, not folded to icons** (the brief left the choice): all the width to the map,
    the chip and Escape bring it back; a folded rail would need a rule per design (the Material rail is 88 px with labels).
    Remembered for the page's life, also under a frame screen opened over the module (the header comes back there, as
    `f-fixed` does; closing it returns to full screen), reset at a module change. The exit chip is `position: fixed` at the
    top right of the window (the view is then the whole window; fixed is relative to the view, which is a container) so it
    stays at the corner even while maps still draws its own toolbar line above its map; the right column starts under it.
    Escape order: group popover, frame screen, full screen (never with a question window open or when a module has
    prevented the key). `frame-fullscreen` (`detail.on`) then `resize` on `window` after each change. No Fullscreen API.
    Icon `minimize` added to `icons.js`.
  - **3. Header on a phone**: name · "i" · ⚙ (and "←" in place of the name after a passage). `.f-sync`, `.f-who`, `.f-host`,
    `.f-live` and `#fHelp` are `display: none` up to 760 px (the old phone rules that shrank them, and the `.f-lbl-short` span
    and its code, are deleted: nothing showed them any more). The "i" badge: green `data-badge` = news, amber `data-attn` =
    attention (no trigram once the identity is read, pending writes, conflicts, a synchronisation error, offline), amber wins,
    **amber only on a phone** (on a screen the header keeps its sync button, the badge stays green-or-nothing as before).
    `syncState()` is the one place that classifies the state (button and data line). New lines of the pop-up: the trigram
    line (tap → Settings; before the data line), an error text in the data line (an error was a red dot only), "Position :
    <source>" (live active; **a tap toggles the device's GPS like the badge it replaces**, since the badge's button is gone),
    and "Aide de cet écran ›" last (the "?" handler is now `openHelp()`, a toggle). These last two are `data-phone`: hidden on
    a screen. Rows that need attention have an amber dot. **Not done**: the launcher badge ("Lanceur de <poste>") has no line
    (the data line already names the transport "launcher"; the host name stays in the header on a screen only).
  - **4. Group switch without a row.** `paintSubtabs` / `paintTop` and the `.f-subtabs` click handler are removed. A second tap
    on the active tab opens `.f-tabpop` (a `position: fixed` element on `body`, not inside the bar, so the bar's `a` rules
    of the five designs do not hit its rows; 44 px `button` rows, three-class rules). Closing: a touch elsewhere (pointerdown,
    capture; the tab itself toggles through its click), Escape (focus back to the tab), scroll (capture, from outside the
    popover), resize, hash change. The click on the active tab is `preventDefault`ed (a single-module tab "does nothing" and no
    longer drops `?with=` from the address) except while a frame screen is open over the module. `aria-haspopup` on the tabs of a
    group of two or more. Updated: INTEGRATION § 9.1, SPEC § 3.1.
  - **5. Sheet default 30 %** (relay's addition, "maximiser l'espace alloué à la carte"): `--f-sheet-default` is 30 % up to
    760 px (floor 170 px), 35 % from 761 px; INTEGRATION § 11 and the design SPEC table follow; the bench's assertion changed
    from 38 % to 30 % (76 / 76 at 390 and 1280). `modules/maps` and `modules/atmosphere` documents still say 38 % (not touched).
  - **6. No margin under the header**: with the sub-tabs row gone (it had a 12 px bottom margin), the module's top equals
    `--f-head-h` (57 px): measured on `maps` and `atmosphere`, at 390 and 1280 px, the view and the module have 0 padding and 0
    margin.
  - **Measured** (Playwright + Chromium, touch emulation at 390 × 844 and 1280 × 800, seven designs set through
    `device/design.json`): header children exactly `fName`, `fInfo`, `fDevice` (44 px buttons, 57 px high); badge colours (computed
    colour of `::after` = `--sog-ok` for a seeded flight, `--sog-warn` without a trigram or offline, none with a trigram and no
    flight); pop-up lines, "Aide de cet écran" last, rows at least 44 px; popover rows 44 px above the bar and inside the window,
    switching, closing by outside touch / Escape / scroll / third touch, nothing on `maps`; on `#maps` the layer = the map box, its
    right column above the sheet, the full-screen button 44 × 44; full screen at 390: header and bar `display: none`, view 844 px
    at top 0, chip 44 px at 8 / 8, `resize` heard, no page scroll, Escape and chip and button exit, reset at a module change,
    kept across Settings; at 1280: header and rail hidden, view 1280 × 800; a stub fixed module (intercepted `modules/hello`):
    5 buttons + full, 52 px pitch, `pressed`, clicks reach the module, map gestures pass through, wrap to extra columns on a
    120 px map, four languages.
  - **Not done / to see**: no iOS device (safe areas, the Cupertino blur under the popover); the exit chip covers the last
    button of maps' toolbar line until maps migrates it; `modules/*` untouched (maps and atmosphere still draw their toolbars, their
    docs still say 38 % and "sub-tabs"); the page is 402 px wide on `#fuel` at 390 because of Fuel's own `.fu-when` row (the same on
    the base commit, not the frame's).

- **24 Oct 2026 — `frame/lib/geo.js`: longitudes around the date line** (maps session, relay cloud). Atmosphere had `wrapLon`,
  `nearLon` and `unwrapLons` (commit 5f45e0b18), maps and fuel needed the same: the helper is the frame's (INTEGRATION § 12),
  same logic as atmosphere's so that the weather cache cells are the same (the bench `frame/lib/test/geo.html` compares them).
  `unwrapLons` takes `{ lat, lon }` and `[lon, lat]`; a point already continuous is returned as the same object. No in-range
  shortcut in `wrapLon` (it would change the noise of atmosphere's cells). Atmosphere switches to the helper in its next lot;
  until then its copy and this one stay identical. Users: `modules/maps` (the whole screen), `modules/fuel/winds.js`.

- **24 Oct 2026 — finishing touches asked by the Map and frame lots** (relay cloud, branch `v3-cadre-icones`).
  - **`[hidden]` on overlay buttons**: `.f-overlay button.f-ov-btn[hidden] { display: none }` in `primitives.css`; the Map's
    workaround rule is removed (its `data-mp` attribute stays: the module's other rules hang on it). INTEGRATION § 9.3.
  - **Three icons** in `frame/lib/icons.js`, same grid and stroke: `cloud`, `undo`, `move4` (`move` is the vertical double arrow
    and stays, it is in use). The Map lost `localIcon` and its SVG copies and names the three icons through `ov.button({ icon })`
    / `svg()`. Other modules: no `localIcon`; the only inline `<svg>` found in `modules/*/module.js` are Fuel's charts (data
    drawings, not icons) and the Map's own level profile; Atmosphere draws none in `module.js`. Nothing else touched.
  - **Launcher line of the "i" pop-up** (the lot of 24 Oct had left it "not done"): shown when the transport is `launcher`, text
    "Launcher: {host} · {sync state}" (the state is the one of the sync button), after the data line, opens Settings; shown at
    every width (the header's host pill still appears only for a launcher of another computer on the local network). The host
    is the launcher's own name, else the page's host name. INTEGRATION § 9.3 / § 10, SPEC § 3.1.

- **24 Oct 2026 — Landscape on a phone** (relay cloud, branch `v3-cadre-paysage`; decision `V3_SPECIFICATION.md` § 7.1 rule 7, the
  user's two iPhone shots at 844 × 390: the map 163 px high, the bottom sheet half of the view and cutting its content, the
  buttons doubling up, the "flight date" slider taking a whole line; Safari does not honour the manifest's portrait lock).
  - **Detection**: `html.f-land` when the window is wider than high, under 1024 px, **and** the screen's orientation is not
    portrait (`screen.orientation.type` when the browser gives it). The last condition is mine: on Android Chrome an
    on-screen keyboard shrinks the window of a small portrait phone (360 × 640 → 360 × 320) and a size-only test would flip it
    to landscape while the user types; the screen's own orientation does not move. The class is set by an inline script of
    `index.html` before the first paint (same expression), then kept by `frame/app.js` (`resize`, `orientationchange`), one
    write when the value changes. `frame-orientation` (`detail: { land }`) is fired on `window` after it: the sheet primitive
    listens (it re-places itself without a transition). No observer, no timer.
  - **Rail**: the bar element (`#fTabs`) stays; under `f-land` it is the grid's left column (`--f-rail-w`, 44 px) and sticky
    under the header like the 210 px rail, which is not shown. No label: `display: none` on `.f-tab-lbl` and, **at the
    source**, `aria-label` and `title` on every `<a>` written by `renderTabs` (a hidden label would leave the link nameless).
    The item rules of the bar and the four designs' bar rules left their `@media (max-width: 760px)` (the bar is displayed
    only on a phone and in landscape, so the media condition decided nothing), otherwise a 844 px landscape phone got
    neither the pill nor the design's look (it is above 760 px). The line on the rail's right is an inset shadow, not a border
    (a border made 43 px cells). The popover opens at the right of the rail, first row facing the icon (not centred: the
    group tab is the first one, centring would cover the header).
  - **`--f-tab-space` = 0 and `--f-view-h`**: `html.f-land` sets both (the view loses nothing at the bottom but the device's
    home-indicator inset); 333 px on a 390 px window. `--f-split-h` and `--f-pane-h` do not change (they exist from 980 px
    and a pane in landscape at 980–1023 px would only lose 44 px of width).
  - **The sheet is a column**: `html.f-land .f-sheet` is a flex row, the panel keeps `.f-sheet-panel` and gets a width
    (`--f-sheet-side` 40 %, floor `--f-sheet-side-min` 280 px; expanded `--f-sheet-side-max` 60 %, parts of the **root's**
    width, resolved by CSS and by `sheet.js` with the same `max()`), `height: auto` (stretched). Modules are not touched
    (maps and atmosphere were read, not edited): their root rule `[data-module=…] { display: flex; flex-direction: column }`
    has one class, the frame's has two classes and an element, and the frame's `flex-direction: row` wins; the map was
    already `flex: 1 1 0; min-height: 0`, the frame adds `min-width: 0` to the root's children. Checked: both modules, five
    designs, no error, `ResizeObserver` boxes follow, the canvas follows the map box.
  - **Two positions**: collapsed becomes default (`norm()` in `sheet.js`, so `pos`, `set()`, Home, a sheet collapsed in portrait
    and then turned all say `default`; onChange gets `default` / `expanded` only). Tap toggles default ⇄ expanded (portrait:
    default ⇄ collapsed). Horizontal drag implemented (the same code on the x axis: it was cheap and a column the user cannot
    drag feels wrong), clamped between the two widths, a flick goes to the other one. A chevron at the end of the title row
    (CSS, no text) says which way. `transitionend` listens to `width` too. The portrait rule that hides a collapsed sheet's
    content is behind `:where(html:not(.f-land))` (specificity unchanged).
  - **Overlay**: nothing in `app.js` (the layer is the map's box, which is now 333 px high); `gap: 4px` under `f-land`. Measured:
    five buttons, six (one more shown) in one column, a seventh wraps to a second column on its left (maps' Edit mode has seven:
    left as is, it is "au-delà"; 4 px padding as well would still need 340 px).
  - **Full screen in landscape**: the existing rules already hide the header and the rail (`.f-tabbar` under `html.f-fixed.f-full`
    outweighs the rail's); the view gets the four safe areas. **Exit chip removed** (relay's decision of 24 Oct, journal: it is
    redundant since the modules' toolbars left; the column's button shows `minimize`, Escape also leaves): `.f-ov-exit`, its
    `position: fixed` rules, `html.f-full .f-ov-right { padding-top: 60px }` and the `T.full.exit` comment are gone, `T.full.exit`
    stays (the button's label). Help (fr, en, de, es, intro and Pilot manual), INTEGRATION § 9.4, SPEC, the suite (B5, B6) say
    so.
  - **Safe areas** (`viewport-fit=cover` is set): under landscape the rail's column, the header's side padding, the view's right
    margin and bottom padding (and the left, top and bottom in full screen) take `env(safe-area-inset-*)`; the right one is a
    margin, not a padding, so the view's own padding (16 px, 12 px under 761 px) of a page that scrolls is kept. Tried with Chromium's
    `Emulation.setSafeAreaInsetsOverride` (left 47, right 47, bottom 21): the rail is 91 px (44 + 47), the view 753 px, the
    column 282 px; nothing overlaps. Not tried on an iPhone.
  - **Not changed**: `screen.orientation.lock('portrait')` stays for the installed app (comment updated: Safari ignores it, hence
    this lot). A window of a computer, 761–1023 px wide and wider than high, is in landscape mode too (the rule says width and
    ratio only): the 210 px rail is replaced by the 44 px one; 1024 px and wider are unchanged.
  - **Verified** (Chromium, Playwright, touch 844 × 390; the suite's case A14 for `maps` and `atmosphere` in five designs, the bench
    `frame/lib/test/sheet.html` at 390, 1280 and 844 × 390: 129 / 129): the numbers asked: header 57, rail 44 × 333 at left 0,
    five entries, map at 44 / 57, 333 high, column 320 px (40 % of 800), 480 px expanded, handle at the top, no double column,
    no page scroll, full screen (0 / 0, column 390 high, no chip), Escape, hot rotation 390 → 844 → 390 (classes, boxes, canvas),
    a collapsed sheet turned, popover at the right of the rail; portrait boxes compared with the base commit (header, view,
    module root, map, sheet, bar, layer, `--f-*`) in maps, atmosphere, fuel, report, flightlog in two designs: **identical**,
    except the right column in full screen, which no longer starts 60 px lower.

- **24 Oct 2026 — The bare handle of the sheet** (relay cloud, branch `v3-cadre-poignee`; decision `V3_SPECIFICATION.md` § 7.1
  rule 13 b: no title above a drawing; the user's iPhone shots of the weather cut, "Toujours la ligne « météo fl160 »... info
  redondante, qui prend de l'espace vertical").
  - **Request = a class, not an option**: `.f-sheet-head-bare` on `.f-sheet-head`, one line of module code
    (`head.classList.toggle('f-sheet-head-bare', isDrawing)`). Not an option of `createSheet` or `set`: the header changes with
    the content (maps: Profile · Weather bare, Layers titled), an option would be state the primitive keeps and the module must
    keep in step; a class is what the module already writes on its own header, and the CSS reads it. `createSheet`, `set`,
    `labels(pos, rank)` and the positions are unchanged. Maps and atmosphere use these names.
  - **Token** `--f-sheet-head-bare: 28px` in `primitives.css` (no weight, like the others) and in `frame/design/SPEC.md`. The
    line is 28 px, the collapsed panel 29 (the hairline). `--f-sheet-head` (45 px) stays for the titled header.
  - **Heights follow the real header**: the primitive's floor for the drag and the nearest-position choice was the token
    `--f-sheet-head` read from the root; it is now the header's **measured** box plus the panel's top border
    (`headBox()`; the token only when the header has no box). The collapsed height in CSS cannot read the DOM, so it is
    `.f-sheet[data-sheet="collapsed"] > .f-sheet-panel:has(> .f-sheet-head-bare)`. A header that changes class while collapsed
    animates to the new height and `transitionend` fires `onSettle`.
  - **The grip bar is centred in the grip area** (the room the buttons leave), not on the whole line: with the segments, ◀ ▶
    and ✕ on a 390 px phone the buttons reach about as far as the centre of the line (the bench's five buttons start at the
    middle of 360 px), so a bar centred on the line could sit under the first of them. The cost: with only a ✕ the bar is 14 px off the line's centre. Asked for "centrée en haut"; if the line
    must be exactly centred, the buttons have to be narrower than half the width.
  - **Touch zones**: `::after` of 44 px high, centred, at least 32 px wide, on `button:not(.f-sheet-grip)` in the bare header
    (weight 4 classes + element, above a design's `[data-design] :is(button, .f-btn)`), with a 4 px gap so that zones tile
    without overlapping. Centred by `top: 50%` / `transform` and not by `inset`, so that a module's border on its buttons
    (1 px loses 2 px of height with `inset`) does not shrink it. The upper 8 px are clipped by the panel's `overflow: hidden`
    (the sheet's own edge): the zone is 36 px effective on top, 44 below the 28 px line, and bites 8 px on the body. 44 px
    visible, as the overlay buttons, was not possible on a 28 px line; the user asked for 28 + zone.
  - **Landscape**: the line stays at the top of the column; the chevron (CSS `::after` of the grip) gets `margin-left: auto`
    so that, with no title to push it, it sits at the end of the grip area.
  - **When** (written in INTEGRATION § 11): over a drawing, never over a list.
  - **Bench** `frame/lib/test/sheet.html`: 129 → 177 checks, a bare sheet in portrait (28 px line, no title, five buttons of
    28 px right-aligned and in order, bar centred in the grip and clear of the buttons, zones of 44 px, collapsed 29 px, expanded
    and default unchanged, tap, drag, flick, keyboard, a chip does not drag, the drag floor is 29 px and 45 px again once the class
    is removed) and in the landscape column (28 px, at the top of the column, no title, tap, drag).
    The suite's case C1 gives the bench 30 s and it already took 27 s; the new checks would have crossed it (C1 failed on the first
    run: "never reported done"), so the waits that followed an instant `set()` were cut to 80 ms and the other fixed waits shortened
    to the transition's 200 ms plus a margin: the bench takes 24 s with 177 checks (it took 27 s with 129).
- **24 Oct 2026 — The bar and the header by rule 14** (relay cloud, branch `v3-cadre-barre`; decision
  `V3_SPECIFICATION.md` § 7.1 rule 14, user, 24 Oct, 22:15: "il n'y a plus de bouton d'aide contextuelle en header. Tu vas le
  remettre, et enlever les settings du footer. Pour y mettre soit les fiches de perfo, soit la météo. Tu gardes néanmoins le
  principe de double clic sur le menu pour mettre plus de boutons"). Amends rules 3, 4 and 10.
  - **Bar**: Préparer · Carte · CR · Vols · **Météo**. Settings leaves the bar; the user's alternative (sheets or weather)
    is Météo, and the sheets stay where they are, a view of Préparer. `APP.tabs` loses its `settings` entry and gains a
    `weather` tab (module `atmosphere`, icon `cloud`, label Météo / Weather / Wetter / Meteo). The `screen` key of a tab
    stays supported by the code (nothing uses it). `tabFor` returns no tab over Settings: the pressed button is the ⚙.
  - **Where the sheets are**: not a module. They are the second screen of the fuel module (its Quote / Sheets switch,
    `modules/fuel/module.js`), reached by `#fuel?view=sheets` (`ctx.query.view`, written 24 Oct for exactly this). So a tab
    gets an optional **`views`** list (`{ id, module, query, label, icon }`): a view has no tab, only a popover row after its
    module's. Préparer's popover is **Carburant · Fiches** (a second touch, as before: "the principle of the double touch
    stays"). The popover marks the current row **from the address**: Fuel's own Quote / Sheets switch does not write the
    address, so after using it the mark can be one row behind. Not corrected here (a module's business: fuel could write
    `?view=` with `history.replaceState`; to ask the fuel session if it matters). Atmosphere left the Préparer group (its own
    tab now), so `ctx.tab` for atmosphere is `'weather'`.
  - **Header (phone)**: name (or ←) · **?** · **⚙**; the "i" button and its pop-up are removed from `index.html`, the code and
    the CSS (`#fInfo`, `openInfo`, `infoBox`, `.f-info-*`); on a screen too (the header there is: name, pane, "Trigramme ?",
    sync dot, ?, ⚙). `#fHelp` is no longer hidden on a phone. **Help**: the "?" opens the chapter of the current screen as on a
    screen; one improvement over the screen's code: with **Settings open over a module** it asks the Settings chapter (it asked
    the module's, because the module is still `current`).
  - **Badge on ⚙** (`#fDevice[data-badge]` green everywhere, `[data-attn]` amber on a phone only, amber wins), the same rules
    as the "i": green = a flight started or a report to write, amber = no trigram, pending writes, conflicts, sync error,
    offline, the base not ready. Computed by `paintStatus()` (the old `paintInfo`, same call sites). The button's name adds
    "something to see". Removed texts: `T.info.button` and `T.info.help` (the help row is the "?").
  - **Status block at the top of Settings**: the lines of the old pop-up, same texts and same actions (the rows are built
    by the same function: `statusItems`, the old `infoItems`, minus the help row), in a card `data-card="status"` with the title
    "Status" / "État" / "Status" / "Estado". **Who draws it**: Settings is an "over" of the frame but its content is drawn by
    `frame/settings/settings.js` in one `innerHTML` and redrawn by `again()`; the state (flight, pending reports, sync, base,
    launcher, position) belongs to the frame. So the frame draws the card (`statusBlock()`, a string at the value of the moment) and
    gives it through the settings context (`ctx.status = { html, bind }`); settings places it first and calls `bind(card)`
    once the card is in the page; from then the frame rewrites it when the state changes, **one write only if the content
    changed** (a short signature in `data-sig`), and forgets it once it leaves the page (`isConnected`). No observer, no timer.
    The settings' help panel moved under the card. A card without line is hidden.
  - **Rows that led to "Settings" now lead to the card that holds the answer** (we are already on Settings, a hash that does not
    change does nothing): `go: 'card:identity'` (trigram), `card:access` (base, launcher), `card:sync,usages` (data: the first
    that is visible), scrolled under the sticky header (`scroll-margin-top` on `.f-screen [data-card]`) and its first field
    focused. `#maps`, `#conflicts`, the report hand-over and the GPS switch are as they were.
  - **The rail of a screen**: unchanged. The brief said "Réglages kept at the end of the rail", but the rail (`#fNav`, the
    modules) never had a Settings entry in this tree (on a screen the ⚙ of the header opens it); nothing was added. The
    landscape rail on a phone (`#fTabs`) has the same five entries as the bar, Météo last, and no Settings.
  - **Icon**: `frame/lib/icons.js` (design's file) gets the filled variant of `cloud`, the tab icon needs one (the same
    drawing, filled); `frame/design/SPEC.md` says so.
  - **Tests**: A2 (name · ? · ⚙), A4 (five entries ×4 languages: Météo, no Réglages), A7 (Carburant · Fiches: a view row
    opens `#fuel?view=sheets` on the Sheets screen), A8 replaced by "status block at the top of Settings" (rows, 44 px, last
    action, Escape), A9 and the journeys (badge on ⚙; rows read in the block), A11 / A12 (the "?" opens the chapter), A14 (rail: Météo),
    A15 and flightlog's check (the base row and the report row are read in the block), E5 (no "i" of the frame: at most one "i"
    on a page, and not `#fInfo`; the legend chip of Atmosphere is the one that may come).
  - **Found while testing (not fixed, not the frame's)**: changing the address of fuel while its own `mount()` is still awaiting
    (reading libraries, the shared base) lets that first mount's `show('plan')` run on the state of the second (`S` is a module
    global of `modules/fuel/module.js`): `#fuel` then `#fuel?view=sheets` within milliseconds, on the slower designs, ends on the
    Quote screen. A7 now waits for fuel's first screen before the second tap. To tell the fuel session (a `mount` that checks its
    state is still the current one after its awaits).
- **24 Oct 2026 — Relais cloud: one navigation at a time** (found by the Fuel agent, see `modules/fuel/DECISIONS.md`): two or three
  changes of address in the same task (`#fuel`, `#atmosphere`, `#fuel?view=sheets`) left one `section[data-module]` per
  navigation in `#fView`, and as many overlay layers and sheets.
  - **Cause**: `route()` emptied the view, then awaited `import()` and `mount()` and appended its section in between; nothing told
    a navigation that it had been overtaken, so every one wrote its section when its import came back (the browser fires one
    `hashchange` per change, each reading the final address).
  - **Rule**: a navigation counter (`navSeq`), a token taken by each `route()` once it is past the framework screens; after the
    `import()`, after `mount()` and in the `catch`, a stale token returns without writing (no section, help panel, pane or error
    screen). The next navigation has already called `unmount()` on the module being mounted, emptied the view and dropped the overlay
    layers, so only the live section exists. The help and settings screens (`showDoc`, `renderSettings`) also compare the token.
  - **Not done on purpose**: no queue, no timer, no observer; the last change of address wins. A module's `mount()` may still be
    awaiting when its `unmount()` is called (INTEGRATION § 2 says so); Fuel already guards its own state.
  - **Test**: A16 (three addresses in one task, then one per task, with slow cache reads): one `section[data-module]`, one overlay,
    one sheet, no `pageerror`; it fails on the previous `app.js` (three `maps` sections).
- **25 Oct 2026 — Non-fixed modules on a phone: the title in the header, the how-to card with a ✕, the "?" at the right paragraph**
  (relais cloud, branch `v3-cadre-titre`; decision `V3_SPECIFICATION.md` § 7.1 rule 16, the user's proposal after a capture of
  Carburant on an iPhone: "tu peux laisser le « comment s'en servir » avec une croix de masquage. Une fois lu, ça disparaît, c'est
  redondant avec le bouton aide contextuelle. Bien vérifier que l'aide contextuelle arrive sur le bon paragraphe. Limite le
  surligner"). Three things, one lot.
  - **Who draws the card "Comment s'en servir"**: the frame, not the module: `SogHelp.panel()` (`frame/help/help.js`), called by
    `moduleHelp()` of `frame/app.js` after the module is mounted (a folded `<details>`, the first `##` section of the chapter).
    "Première fois ?" (`SogHelp.welcome()`) is the other card, also the frame's, already with a ✕ and a state (`welcomed`). No module
    code draws either.
  - **Title in the header**: `meta.title` (a row of four texts) read by `readLevels()` with the level, and again at the route (the
    module is imported anyway). `paintName(id)` (called by `paintModule`, so by every navigation, screen and return from a screen)
    writes `#fName` only when it changes, and toggles `html.f-titled`; `frame.css` clips the module's `h1` under that class. Source
    of the value: the module's own row, no copy in the frame. Not for a fixed module, a frame screen or above 760 px (a `matchMedia`
    listener repaints at the breakpoint). The back button used to hide the name on a phone: it now hides it only when it is the
    application's name (the title stays, it is the screen's name). Alternative refused: removing the `h1` from the modules (the
    module agents' files, and a screen reader would lose the heading) or a second text in the frame.
  - **The ✕**: a button in the card's `<summary>` (44 px, "Hide" ×4); it writes `hidden.<module>` in `device/help.json` (the
    file the card already uses for `open` and the welcome card for `welcomed`; cache policy: this device only, never sent) and
    `panel()` returns nothing for that module. **Way back chosen**: "Show the first steps again" under the chapter title in the help
    (only for a module whose card is hidden), not a line in Settings: the person who looks for the card goes to the "?" (which is
    what the card says), and Settings has enough cards. It clears the flag, opens the card, puts it back at once when the module is
    still drawn under the help, and returns to the module.
  - **Anchor of the "?"**: `ctx.helpAnchor(id | () => id | null)`, stored by the frame per module (`helpAnchors`, cleared at the
    next navigation), read by `openHelp()` when "?" is pressed (so a function sees the step as it is then); the address is
    `#help?m=<id>&a=<anchor>` (`&a=`, not a second `#`: the router reads one hash). Chosen over a `meta.help` function: the module
    calls it once, the frame owns the address. `help.js` scrolls to the anchor (a `scroll-margin-top` under the sticky header, which
    the chapter's own title lacked too: "Revoir les premiers pas" was under the header) and gives its paragraph the class `f-hl`
    for 1.5 s, **only** when `m` and `a` come together (a link of the contents has `a` alone: no highlight), and once (the class
    is removed by a timer, no observer). Anchors: `<a id>` at the start of a paragraph or in a `##` title (the renderer of the
    help, `frame/lib/markdown.js`, takes it out of the title and makes it the title's id: the only change to that copy of V2's
    renderer). In the panel the same ids become `data-a` (one owner of an id in the page).
  - **Added to the chapters** (four languages, `modules/<id>/help/*.md`): Fuel `fuel-quote` (the introduction), `fuel-step-1` …
    `fuel-step-5`, `fuel-sheets` (the Sheets title); Report `report-steps`, `report-step-1` (The last flight), `report-step-2` (The
    mission), `report-step-3` (The result), `report-save`; Flights `flightlog-totals`, `-filters`, `-list`, `-detail`, `-report`, `-current`,
    `-more`. `build_help.py` checks that the four languages carry the same anchors, with the module's prefix, unique, and that the
    anchors cited in `helpAnchor(...)` exist.
  - **Tests**: A2 (title in the header of the three modules, application name on the fixed one and over Settings, `h1` clipped), A17
    (from Fuel step 3, Report step 2 and Flights: the address, the paragraph in the window with `f-hl`, the class gone within
    1.5 s, an unknown anchor and a chapter alone highlight nothing; ×4 languages), A18 (✕, still hidden after a reload, per module,
    the way back).
- **25 Oct 2026 — The sheet is rewritten from the fixed rules (V3_SPECIFICATION § 7.1 rule 19; relay cloud, branch `v3-feuille-v2`)**:
  user, 24-25 Oct: "Déplacer le volet par la poignée fait clignoter et apparaître une zone grise" / "il lui arrive de clignoter. C'est le
  signe qu'il faut totalement le reprendre, à partir des specs maintenant fixées. On repart d'une feuille vierge… Le résultat doit
  être le même qu'aujourd'hui fonctionnellement".
  - **Diagnosis, before any code** (Chromium 390 × 844 and 844 × 390, `frame/index.html#maps` with the flight of the D cases and a
    forecast, MapLibre on the runner's empty style; a `MutationObserver` on attributes, `ResizeObserver`s on the map frame, the panel,
    the body and the profile frame, setters of every canvas's `width` / `height`, a wrapper of `maplibregl.Map.prototype.resize` with
    its call stack; the drag is a mouse down on the grip, 4 slow legs of 24 moves every 40 ms, then the same in 6 fast moves every 8 ms;
    the scripts are in the session's scratchpad). **Reproduced.** Portrait, slow drag, 394 frames, 62 height changes of the panel:
    **69 `map.resize()`**, 69 resets of the MapLibre canvas (each one clears it; MapLibre draws again on the next `requestAnimationFrame`, and
    a `ResizeObserver` callback runs after layout and before paint, so the frame in between is painted with an empty canvas and the
    frame's background, the page's grey: the blink and the grey zone), 62 resets of the module's overlay canvas (redrawn at once),
    50 resets and redraws of the profile canvases, 138 toggles of the tooltips, 62 `ResizeObserver` callbacks on the map frame; 9 more
    `map.resize()` and as many resets after the release (the 200 ms height transition keeps the frame moving). Fast drag: 19 resizes for
    16 changes. Landscape column: 35 and 11. **Who calls `resize`**: of 50 calls in a 48-move drag, **48 come from MapLibre's own
    `ResizeObserver`** (`trackResize`, on by default: its stack ends in `maplibre-gl.js … ResizeObserver`), 2 from the module's `mapSize()`
    (the canvas is rarely still at the old size when the module's observer runs, MapLibre has just resized it).
  - **Conclusion: the flicker is the Carte's, not the primitive's.** The primitive wrote one height per `pointermove` (62 writes for 62
    changes; but it also read `getComputedStyle`, `clientHeight` and `getBoundingClientRect` at every move, a forced layout each time, and
    left the 200 ms CSS transition to move the frame for 12 more frames after the release): it changes the frame, it never touches a
    canvas. The Carte's glue answered every size change of its frame by resizing and redrawing everything: MapLibre's own observer
    (`map_base.startTiles`, `trackResize` default), the module's observer of the frame (`mapSize` + overlay resize and redraw), of the
    sheet (`setBottomInset`), of the body (`redrawWeather`) and of the profile frame (`drawProfile`): four observers plus MapLibre's.
    Atmosphere does not flicker for the same primitive because its map container is oversized under the sheet (`--at-full-h`): its frame
    clips it, nothing resizes while the sheet moves, and its observers return while `f-sheet-nt` is on the panel (E7 passes there).
    Measured on the new code: during the same drags 0 `map.resize()`, 0 canvas resets, 0 `ResizeObserver` reactions that act (the
    observers fire, the module's only calls `sheet.settle()`, which does nothing while the sheet moves); after the release, one
    `map.resize()` and one resize of the overlay when the position changed.
  - **`frame/lib/sheet.js` written again**, same API (`createSheet({ root, panel, head, grip, pos, ignore, labels, locked, onChange,
    onSettle }) → { pos, set, settle, stop }`), same HTML, same classes (`.f-sheet`, `-panel`, `-head`, `-grip`, `-title`, `-close`,
    `-body`, `-head-bare`, `f-sheet-nt`), same tokens (`--f-sheet-*`, `--f-rail-w` is the frame's), same landscape column. One state, the
    position; at rest the height is the style sheet's (`data-sheet`, tokens) and nothing else. **A move** (a drag, a glide) is carried by
    one custom property, `--f-sheet-live`, plus `height: var(--f-sheet-live)` (`width` in a column) written once on the panel: the
    measures (the three sizes, from the tokens; the size at the start) are taken **once, when the finger takes the sheet**, then one write
    per move and only if the rounded size changed, no read; `f-sheet-nt` is on the panel under the finger (Atmosphere's `dragging()`
    reads it). At the release the sheet **glides** by a Web Animation (200 ms `ease`, none under `prefers-reduced-motion`) from where it is
    to the size of its position, then the property and the inline height are removed (one layout write, the style sheet's height equal to
    the animation's end) and **`onSettle` is called at once**, in the frame of the last size change (before, `transitionend` + 120 ms: the
    map showed a stale frame for 120 ms). No minuteur de rattrapage, no `transitionend`: the end of the glide is the animation's. `settle()`
    (120 ms timer) stays for a size change that comes from elsewhere and does nothing while the sheet moves. `instant` places the sheet
    without a glide (`f-sheet-nt` for one frame, as before). A finger put on a gliding sheet stops it where it is. `stop()` leaves no inline
    style. The `transition: height .2s` rules of `primitives.css` are gone (the class `f-sheet-nt` has no rule now: it is a marker).
  - **Why not a transform**: tried first (the panel at the height of the expanded position, moved by `translateY`, a negative margin to keep
    the map's frame still, nothing redrawn): it does not reveal the map when the sheet goes down (the strip the frame no longer covers is
    the page's grey) and it breaks Atmosphere, whose oversized map is revealed by the frame growing. The frame must follow the sheet (it
    did, it must keep doing so: the C and D cases measure map + panel = view); what changes is that **no module redraws until `onSettle`**.
  - **Rule of the spec vs § 11**: none contradicted. § 11 said "a 200 ms height transition" and "`onSettle` 120 ms after the last change":
    both are amended in `INTEGRATION.md` (the glide is the primitive's; `onSettle` at the end of the glide, 120 ms for the rest).
  - **Contract**: unchanged for a module that follows § 11 (Atmosphere was not touched and passes E1-E7). New in the documentation, not in
    the API: what a module does while the sheet moves (§ 11 "What a module does while the sheet moves"); `onSettle` can now come
    earlier than 120 ms after the last change (it never came during a move).
  - **Bench** `frame/lib/test/sheet.html`: 177 checks before, 186 now (section "mouvement": no `onSettle` during a drag even with pauses
    longer than 120 ms, at most one style write per move, the height carried by `--f-sheet-live` only, no `onSettle` at the release, one at
    the end of the glide with the position, nothing left inline, a finger put on a gliding sheet takes it where it is).
  - **Tests**: C1 (bench), C2-C6, D20 (new, maps), E1-E7 pass; see `tests/v3/PLAN.md`.
- **28 Oct 2026 — Lot 25, after the review of the relay's frame** (points 1, 5, 6, 7 and 8 of the review, agreed by the
  coordinator):
  - **Service screens** (`APP.screens`). The laboratory's 45 lines leave `app.js` (`renderDatalab`, `LAZY.datalab`, the
    `aerodb-lab` adapter).
    - One declaration (`id`, `scripts`, `level`, `reads` / `writes`, `github`) and one generic `renderScreen()`. The
      frame checks the level and gives the context; the script registers `window.SogScreens[id]` (one line added to
      `aerodb/lab.js`).
    - `app.js` names no service outside the declaration.
  - **`unmount` during `mount`**: now a contract of INTEGRATION § 7, with what a module does about it.
  - **Status lines published by the modules** (`cache/<module>/status.json`, INTEGRATION § 10.0). Each line has a text
    ×4 ready, an address (`#module` or a frame screen, anything else dropped), `news` / `attn`, and an optional
    `handoff` that the frame writes as it is, adding `from`, `source`, `at` and `fresh`.
    - Every module may publish, not only flightlog: value at the source.
    - The frame still reads flightlog's `pending.json` (schema 2) until it switches, and ignores it as soon as
      flightlog's `status.json` exists.
    - Flightlog's switch is briefed to Features SOG by the coordinator.
  - **`ctx.titled`** and the event `frame-titled` (`{ module, titled }`), with a primitive `.f-sr` (screen readers only).
    The module draws its `h1` hidden itself. The CSS rule hiding `.f-module > h1` stays until fuel, report, flightlog and
    website switch (dated debt).
  - **Dated debts** in SPEC § 4: `ctx.launcher` (setup, lnmperf, laboratory), the `h1` rule, `pending.json`.
  - **Tests** (`t_l25`, 9 / 9):
    - `app.js` has no `AeroLab` / `renderDatalab` / `aerodb-lab`, and `'datalab'` only in its declaration;
    - `#datalab` drawn by `SogScreens` at the Full level, refused with the reason at Everyday;
    - a published line shown in French with the green badge;
    - a line whose address is `javascript:` shown without a link, a line without text dropped, the old `pending.json`
      ignored;
    - the touch opens `#report?from=flightlog`; report takes the hand-over (LFRS) and the header says "← My flights";
    - `frame-titled` `{ flightlog, true }` at 375 px, then `false` at 1280 px;
    - no JavaScript error.
    - Also checked: without `status.json`, `pending.json` still gives its "report" line. `frame/store/test/` 90 / 90;
      lot 21 bench 12 / 12. My older application bench stops at the phone's menu button, which the relay replaced with
      the tab bar: a stale bench, not a regression.
  - `tests/v3/run.py` could not run here: Playwright is not installed (the user's decision, coordinator).
- **28 Oct 2026 — Lot 26, one weather layer** (`frame/lib/weather_store.js`, `ctx.weather`; brief of the coordinator,
  V3_SPECIFICATION § 8 and § 9.8):
  - **Written anew** from the specification. Atmosphere's store (`modules/atmosphere/weather_store.js`) was the reference
    of behaviour, not code kept: same cache layout (`cache/weather/<model>/<cell>/<UTC day>.json`), same weights, same
    lifetimes. Its readers switch in their own lots (fuel by Features SOG, Atmosphere rewritten).
  - **The choice of the model by region** moves into the store (`modelFor`, fuel's three boxes, longitudes wrapped by
    `geo.js`). The model of a route is the one of its middle point, as fuel did.
  - **One planning at a time, the requests together**: the missing cells, days and variables are computed under a lock
    and marked in flight, so that two readings of the same cells make one request; the requests themselves run in
    parallel.
  - **Quota with a 10 % margin** (540 a minute, 9,000 a day): the count is this device's alone; other devices behind the
    same address count too at Open-Meteo, which the margin covers in the usual case.
  - **The Status line reads the ledger, not the store**: the frame does not load the store to draw the line; it reads
    `cache/weather/ledger.json` when it changes (`watch`) and counts the UTC day at drawing time, so that the number is
    right after midnight without a timer. The line shows only when the day has calls, so that an unused device keeps an
    empty Status block.
  - **Out of backups**: `dump` / `load` leave `cache/weather/` aside; `load(replace)` keeps this device's weather cache
    and ledger like its keys.
  - **Measure** (real Open-Meteo, LFRS → LFML, fuel's samples: 9 points, 42 variables, model Météo-France):
    - first load: before 1 request, 37.8 weighted calls, 26.4 KB transferred; after 1 request (and the run's metadata,
      not counted), 37.8, 25.8 KB. Same cost: the cells of a first flight are all new.
    - second load of the same flight: before 37.8 and 26.4 KB again (fuel's own cache keeps one route); after 0 and 0.
    - a second flight from the same field (LFRS → LFBD, 4 points): before 16.8, 12.4 KB; after 12.6, 9.4 KB (the LFRS
      cell is shared).
  - **Tests**: bench `frame/lib/test/weather_store.html`, 70 / 70 (cells and the date line, models, weights, aloft's
    shape, missing cells / days / variables only, grouping, concurrent readings, run and lifetimes, refused variable,
    the day's stop and the minute's wait, the sliding 24 h, pruning once a day, METAR / TAF with and without a launcher,
    the world index and steps, offline, GFS cells); case A25 of `tests/v3` (the bench, area A). `tests/v3/run.py` could
    not run here: Playwright is not installed (the user's decision).
- **28 Oct 2026 — `ctx.titled` across a resize; the `h1` rule removed** (report of Features SOG, through the
  coordinator):
  - Reported: from 375 to 1280 px without a reload, `html.f-titled` stayed and no `frame-titled` was sent. Not reproduced
    here: Playwright (with and without touch) and Chrome's device emulation (mobile or not) both see the media query's
    `change`, the class removed and the event `{ fuel, false }`. A safety net is added all the same: `resize` and
    `orientationchange` call the same drawing, which writes and sends the event only when the value changes.
  - The CSS rule that hid `.f-module > h1` under `html.f-titled` is removed: fuel, report, flightlog and website give their
    `h1` the class `f-sr` themselves (website keeps a visible `h1`: the frame does not title it). Dated debt closed
    (SPEC § 4).
- **28 Oct 2026 — `progress.actual` fixed; Escape taken by a module** (lot 0 of the recoded Map, through the coordinator):
  - **`progress.actual`**: the shape the frame writes is now a contract (INTEGRATION § 6): `at`, `lat`, `lon`, `altFt`,
    `gsKt`, `trackDeg`, `source`, with their units, what may be null, when it is null, and how often it is written. The names
    stay those of the code (`altFt`, `gsKt`, `trackDeg`): the unit in the name, value at the source; the brief's short
    names (`alt`, `gs`, `track`) would have meant a second shape for the same record.
  - **Escape** (INTEGRATION § 9.4): the frame now listens on `window` and ignores a key press whose `defaultPrevented` is
    true, whatever it would have closed (popover, frame screen, full screen); before, it listened on `document` from its
    start, so it saw the key before a module's own `document` listener, and only full screen looked at `defaultPrevented`.
    When it uses the key it calls `preventDefault()` too. Order: what the module opened, the popover, the frame screen,
    full screen.
    - Maps already takes the key (`esc0`, capture, `preventDefault`). Atmosphere closes its legend on Escape without
      `preventDefault`, so the same key also leaves full screen: one line for its next lot.
  - **Tests**: new case B11 (a module's `document` listener takes Escape: full screen and the Settings screen stay; the next
    Escape closes them and is marked taken); A7, A14, B5, B7, B8 and B11 pass.
- **28 Oct 2026 — `html.f-desk`, a computer** (for the Aqua design, condition of the coordinator): the frame decides
  whether the device is a computer, as it decides `f-land`; the design session does not touch that logic. Rule: wider
  than 760 px, `(pointer: fine) and (hover: hover)`, not `f-land`. Set before the first paint in `index.html`, then on
  `resize`, `orientationchange` and a change of pointer, one write when it changes, `frame-desk { desk }`. Checked in
  Playwright: 1280 with a mouse → set from the first paint; 375 and 900×600 (`f-land`) → removed, event; back to 1280 →
  set; a touch device at 1280 → never.
- **28 Oct 2026 — Weather layer: the run of the data, the precision of a cell** (fuel's return after switching to
  `ctx.weather`, through the coordinator):
  - **The run shown was not the data's**: for Météo-France the layer read the metadata of AROME HD (run every 3 h,
    surface fields only: 03:00Z), while the winds aloft and the short name "ARPEGE" are ARPEGE's (06:00Z), which fuel
    read. A "seamless" model has no metadata: the layer now reads those of the model that carries its pressure levels —
    `meteofrance_arpege_europe`, `dwd_icon`, `ncep_gfs025` (GFS: the 0.25° grid of the levels; it read `ncep_gfs013`).
    The run kept on the device now says which metadata it came from, and an hour read for another model is not served
    again. A cell kept with the old run is read once more (the run changed): one request per flight, once.
  - Consequence, written: a new AROME run (every 3 h) does not refresh a cell before the next ARPEGE run or its 6 h; the
    surface fields of a grid may lag AROME by up to 3 h. Acceptable while the readers are fuel's winds aloft.
  - **The cell's centre** (LFRS read at 47.150 instead of 47.157: about 1 kt and 5 kg on a quote) is the contract: written
    in INTEGRATION § 14.2 ("Expected precision").
  - Bench 73 / 73 (three checks added: the metadata of ARPEGE Europe and of GFS 0.25°, an hour kept for another model
    ignored).
- **28 Oct 2026 — "Open them too" leaves the code alone** (review of the Settings session, through the coordinator):
  `lan_open(every=True)` on an access already open issued a code when none was running, and so reopened a pairing closed
  after 30 wrong codes, against the rule "closed until the next New code". Now, on an open access, it only adds the
  other private addresses; the code is the business of "New code" alone. Opening the access itself (closed before) still
  issues a code: that is the gesture that starts pairing. Checked in the launcher's process with a fake server and fake
  addresses (nothing opened on the network): open → one address and a code; "Open them too" → two addresses, same code;
  no code running → none issued; pairing closed → stays closed; a fresh open with every → a code.
- **28 Oct 2026 — "Failed to register a ServiceWorker … unknown error when fetching the script"** (coordinator, launcher
  on 8774): not the launcher. The same registration fails in the desktop app's built-in browser on a bare static server
  (no Clear-Site-Data, no CSP, no nosniff; the script fetched by `fetch` answers 200 `text/javascript`), and succeeds in
  Playwright's Chromium, with the launcher's purge page included. The built-in browser does not register service workers
  for these pages: the frame works without one (no offline copy there), nothing to change.
- **28 Oct 2026 — The recoded Map's touches to the frame, reviewed** (BUGS SOG, `c6d69d031`, integrated by the
  coordinator):
  - **`DIRECT_PATHS`** (the Terrarium elevation tiles, `s3.amazonaws.com/elevation-tiles-prod/`): agreed, one path and not
    the host. Narrowed further: https and GET only, like the airline's site. The URL's path is normalised before the test
    (`..` and `%2e%2e` resolved by `URL`), so the prefix cannot be walked out of.
  - **`ctx.level`**: agreed, a getter. Written as what a screen offers, never a right: the data repository decides what is
    written.
  - **`frame/lib/current_flight.js`**: the corrections of the review are in (longitudes by `geo.js`, the same rule as
    `etaOf` for a past unstarted flight, numbers read as numbers, positions along the great circle). Its row in SPEC § 3
    and a paragraph in INTEGRATION § 6.
  - **`frame/lib/routing.js`** (moved from the Map): its row in SPEC § 3.
- **28 Oct 2026 — A store script lost on the way no longer leaves a blank page** (E1 of the Settings gate, Atmosphere at
  390 / material / fr, 1 run in 6: "Cannot read properties of undefined (reading 'detect')"):
  - Cause: not a race in `app.js`. `FD` was there but `FD.launcher` was not: `store/transport_launcher.js` had not run
    (its load lost, the runner's server or a service worker without its copy). Reproduced by aborting the file: the frame
    stopped on the first `FD.launcher.detect()`; with `transport_github.js` lost, on `FD.github.persist` ("reading
    'persist'"), before anything was drawn.
  - Fix at the source rather than a guard on each of the 21 uses: `app.js` checks its three store scripts first; a
    missing one is asked again once (`?retry=`), then `app.js` runs again from scratch. Still missing: a card in the view
    names the file and offers "Reload" (×4, the language of the device or of the browser), no JavaScript error.
  - Checked: each of the three files lost once → the frame starts, the module mounted, no error; lost for good → the
    card, no module, no error. Case A28 (A26 and A27 were taken by the Settings session).
- **28 Oct 2026 — Lot D0: the frame's services for the Data module** (contracts agreed with the coordinator the same day,
  `modules/data/INTEGRATION.md` § 1):
  - **`ctx.launcher`, declared** (`meta.launcher { routes, read }`, as `reads` / `writes`): least privilege, anything else
    refused without a call (403, `refused`). Null without a launcher, on a paired device (`lan`) and without a declaration;
    no `available()`: the null says it, and the survey is done before the first mount. `call` / `job` / `resume` / `read`,
    never an exception. The job protocol is fixed (start, `?id=` about once a second, `/cancel`, `GET` without id for the
    running one); unmount stops following only (the job goes on, `resume` finds it). 404 → « unknown route » (a launcher
    older than the module).
  - **One client** (`frame/lib/launcher.js`) for the frame too: Settings' `setup()` (`kit.js`, bound at the first drawing),
    aerodb's `.lnmperf` sheets (`AeroDB.create({ launcher })`; aerodb's benches keep their direct call when no launcher is
    given), the simulator's position, the local network's access. The debt of 28 Oct (« three pieces call the launcher
    with fetch ») is closed; only the network relay keeps its `fetch` (its answer is the relayed site's).
  - **The jobs' base in the launcher** (`tools/regen_jobs.py`): one job at a time, a fixed list of (set, verb) with
    their argument checks, cancel, the last job readable, an exception ending the job and not the launcher; 410 for an
    unknown job (404 means an unknown route for `ctx.launcher`). `regen/state` and one verb, `state/scan`; the builders'
    verbs in D2.
  - **`ctx.publish`, not `github()`**: the token and the full transport stay in the frame (the debt written this morning
    on the token's reach). One commit per group (a zone), in order, each on the head read just before, blobs one by one;
    a conflict is returned and resumed with `from` (aerodb's point: 20–60 MB in hundreds of files, never one giant
    commit). The `reference` copies of the published paths are dropped after each group. GitHub's limits written
    (INTEGRATION § 15.2).
  - **The end-of-cycle line** is computed at drawing time from `aerodb.publication()`, so it is right on the day the cycle
    changes without a timer; absent until aerodb delivers the call (never a guessed line). Amber; `#data` only on a
    workstation with a launcher at the Full level, once the module exists.
  - **The « Données » verb** waits for `modules/data/module.js` (a verb without a module would lead nowhere). Workers: no
    change, `worker-src 'self' blob:` was already in the policy.
  - **Tests**: bench `frame/lib/test/launcher.html` 32 / 32 (case A29), bench `frame/store/test/publish.html` 12 / 12
    (A30), A31 (the end-of-cycle line ×4, `publication()` simulated), I8 (the jobs' base, a static case). Against the
    real launcher: a `state/scan` job followed to its end by the client, an unknown operation refused (400), a call
    without the frame's header refused (403); Settings at the Full level reach `lan`, `lnmperf-folder`, `secrets`,
    `sync-remote` through the client, no JavaScript error.
- **29 Oct 2026 — Four touches to the frame's files reviewed; « Météo », one word** (coordinator, after 6.0.0-alpha.2):
  - Agreed as they are: the launcher opens the Pilot application (`PAGE = 'frame/'`, 482e87705); the EAD Basic secrets kept
    without any hint towards the page (`SECRET_FIELDS`, `secrets_view`, ffb026685); `proc/ead-fetch` and `proc/eaip-fetch`
    in INTEGRATION § 15.1.
  - Narrowed: `/__setup/status`, open to the paired devices of the local network, gives them only what the frame's
    detection reads (`server`, `data`, `dataGit`, `host`, `lan`, `lnm: []`): no longer the installation's absolute path
    (`root`), the data repository's address, git, LFS, the policy or navigation settings, nor the Little Navmap database
    kinds (82eeef3b5); the workstation's own page gets everything as before. The job the frame gives aerodb (`launcher.job`, daff9f1fb) is null on a paired device, like `ctx.launcher`,
    instead of calling a route refused there.
  - **« Météo »**: the weather module is « Météo » / Weather / Wetter / Meteo everywhere — the computer's rail (it said
    « Atmosphère »), the phone's bar, the group popover, the header's title (`APP.modules` label), the help (fuel's and
    the map's chapters name it so) and the roadmap. The id and the address stay `atmosphere`. « Atmosphère réelle au
    départ » (a card of fuel) and the German help's « Atmosphäre entlang des Flugs » name the physical atmosphere, not the
    module: kept. Translation fingerprints of fuel's and the map's help updated (they were in step before).
- **29 Oct 2026 — Three bugs** (lot (1) of the challenge, § 10.29):
  - **J2's amber flash**: on the local transport a write of fuel stayed « pending » about 25 ms before the queue was
    drained; `syncState` called that « pending », a state of attention, and the ⚙ turned amber for that instant (seen 1
    time in 6 at the start of J2). Rule written in SPEC § 3: the local transport is « on this device » whatever its queue
    holds; it never asks for attention.
  - **The end-of-cycle line never showed**: aerodb's `publication()` (lot D1) gives `cycles` as an object keyed by dates,
    the line read a list. It reads both now. A31 runs on the real `publication()` (a base seeded for the previous cycle,
    then the suite's own base: no line), not on a simulated one.
  - **The suite's seeded base followed no calendar**: `lib.aero_docs()` seeded the cycle `2026-10-15`, in force until
    28 Oct; since the 29th every case seeding a base would have shown the end-of-cycle line. The seed now takes the AIRAC
    cycle in force (or the next one in its last 3 days, published ahead as a workstation would), `lib.AERO_CYCLE`; the
    map's case that printed the date reads it there.
  - **`Job.log` and `Job.step` are cleaned** of secrets (`clean_error` with the context's EAD credentials), whatever the
    verb writes: no verb can put a credential in the journal by mistake (I8 checks it).
- **29 Oct 2026 — `FD.revalidate(paths)`** (lot (2) of the challenge, § 10.29; AeroDB's need: the freshness of `proc/`
  after another device installed procedures):
  - **These paths only**, now: one head and one tree for all of them (shared with any reading in flight, `treeNow`), then
    only the changed files are read. Not a sweep of a prefix: the background pass does that.
  - **What wins**: a write waiting in the queue (the device's own); a `cache` file has no repository; a `reference` gone
    from the repository is dropped (a document gone is left to the pass, which knows deletions from conflicts).
  - **Never throws**: offline stops the reading and touches nothing more (`offline: true`); a file the repository refuses
    (rights, size) is said in `errors` and its copy kept.
  - **Given to**: the data layer (`FrameData.revalidate`), every adapter (`ctx.data.revalidate`, aerodb's reader), and
    `ctx.publish`, which revalidates the published paths instead of dropping their copies (evicted only when offline).
  - **Tests**: bench `frame/store/test/revalidate.html` 14 / 14 (case A33); A30 (publication) unchanged.
- **29 Oct 2026 — Lot (3a): the jobs' base, alone** (challenge § 10.29):
  - **One file per set** (`tools/regen/<set>.py`, its agent's), loaded by the base (`load_verbs`), never registered by
    hand. Loaded when the launcher first needs the jobs, not at import, so a set file may import the base. AeroDB's
    procedure verbs stay where they are until its `tools/regen/proc.py` lands (agreed with it the same day: two verbs kept,
    `MIN_GAP` per verb, so the 30 s of EAD never fall on the eAIP).
  - **One commit path** (`commit_outputs`): the outputs' paths only, `--` paths (HEAD plus those files, never the index),
    the page's trigram as author, never « POSTE ». The frame adds the trigram to every job's start; a module never does.
  - **The state kept** in `tools/.regen_last.json` (git-ignored): a job interrupted by a stop is said so after a restart,
    and a verb's gap survives a restart (time of day, not a monotonic clock).
  - **Tests**: I8 extended (set files loaded and a failing one left aside, `_…` skipped; author kept, a bad one dropped;
    restart: last job found, gap held, a running job read back interrupted; `commit_outputs` on a real repository: outside
    paths and `..` refused, no trigram no commit, one commit with the page's author and only its path, nothing changed no
    commit), A29 extended (the trigram added to a job's start, none without it). Against the real launcher: a
    `state/scan` started with `author: 'ABC'` keeps it, the state file is written and ignored by git.
- **29 Oct 2026 — Lot (3b): the client and the addresses** (challenge § 10.29):
  - **One refusal shape** written in INTEGRATION § 15.1: `{ ok: false, status, route, message, reason?, wait? }`; A29
    checks it field by field (a 429 hands on `reason` and `wait` and nothing else of the body, a refusal without reason
    has neither).
  - **aerodb declares its launcher routes** (`declaration().launcher`, one line in `frame/aerodb/aerodb.js`, told to
    AeroDB) instead of `app.js` writing them for it.
  - **`ctx.consume(...keys)`** and the table of the address keys (INTEGRATION § 6.1): a request taken leaves the address
    in one `replaceState` (no new mount), so a reload or Back never replays it; the frame's keys stay. The example module
    (`modules/hello`) shows it; case A34 (taken once, escaped, `from` kept, not replayed after a reload). Each module that
    reads a key adds its row to the table in the same commit; fuel and the map may move to `ctx.consume` in their next lots
    (they rewrite the address by hand today).
- **29 Oct 2026 — Security review of (3a) and `revalidate`** (no blocker; four corrections, in (3b)):
  - `load_verbs`: a verb already defined is refused, never overwritten; a set never lowers a gap (the longest wins: EAD
    Basic's 30 s are part of its conditions).
  - The trigram follows the common rule `^[A-Z0-9]{2,5}$` (users.js, `secrets_view`, `flightPath`), not `^[A-Z]{3}$`, which
    silently dropped a trigram of 2, 4 or 5 signs.
  - `commit_outputs` gives git literal paths (`GIT_LITERAL_PATHSPECS=1`) and refuses `*`, `?`, `[`: « proc/* » would have
    committed all of `proc/`.
  - `revalidate`: one `try` per path (the device's storage may fail too), the error kept in `errors`: it never throws.
  - **The author given by the page is an attribution, not a proof of identity**: the launcher takes the trigram the page
    sends. Acceptable while the page is trusted (the workstation's own page; a paired device of the local network cannot
    start a job). A relay open to the Internet (§ 10.28) will need a proof: the user's key of the signed registry.
- **29 Oct 2026 — Lot (3c-1): `/__setup/status` is the detection only** (challenge § 10.29):
  - `/__setup/status` gives `{ server, data, dataGit, host, lan, lnm }`, the same shape everywhere (`lnm: []` for a paired
    device), nothing of the workstation; its special LAN filter is gone with it.
  - `/__setup/workstation` (workstation only, refused to a paired device) gives the rest: `root`, `git`, `dataRepo`,
    `lfs`, `csp`, `relaxNav` (and `data`, `dataGit`, `host`). The V2 pages that read them follow: the first launch (`lfs`),
    Settings › Installation and Maintenance (`relaxNav`), the page frame (`relaxNav` badge), `file_access.js` (`root`), the
    signed registry (`csp`). Maintenance's « is a launcher here » probe keeps `status` (it only needs a 200).
  - Checked: the two routes' keys on the real launcher; first launch, Installation and Maintenance reloaded with no
    JavaScript error, calling `workstation`.
  - The route table with each route's public (lan | poste) is lot (3c-2): a mechanical rewrite of about 42 routes, kept apart
    so that this change stays small.
- **29 Oct 2026 — « Météo GFS toujours cassée » (LFPO → EIDW): two stores, two runs** (user, through the coordinator):
  - Cause, mine: on 28 Oct (d8934680f) the frame's weather layer moved Météo-France's run to ARPEGE Europe's metadata
    (and GFS to `ncep_gfs025`), but Atmosphere's own store (`modules/atmosphere/weather_store.js`, until its recoding on
    `ctx.weather`) kept AROME HD's and `ncep_gfs013`. The two write the same files `cache/weather/<model>/<cell>/<day>.json`:
    each judged the other's files stale (« run changed »). The map, which reads through the frame in `cacheOnly`, found
    nothing; each store rewrote a file with only its own variables, so the other lost its, hence cuts and barbs that
    stopped part-way.
  - Not Open-Meteo: `meteofrance_seamless`, `icon_seamless` and `gfs_seamless` serve every variable over the Channel and
    Ireland (checked).
  - Fix: Atmosphere's store reads the same metadata as the frame (two lines in its file, the module's owner told). And the
    map read `.id` on a Promise (`ctx.weather.modelFor` is asynchronous): the model was never passed (`await` added in
    `modules/maps/weather.js`, the map's owner told).
  - Checked: LFPO → EIDW loaded in Atmosphere (real network), every cell of the route filled up to 55° N, the files carry
    ARPEGE's run, the map then draws its weather from the cache (it drew nothing before).
  - Lesson: while two stores share a cache, one rule for the run; it ends when Atmosphere reads `ctx.weather`.
- **29 Oct 2026 — The launcher's exchange carries the gesture** (coordinator's decision, data_sync): `T.exchange({ gesture })`
  — a pass of reason `manual` (the user's « Synchroniser ») sends `gesture: true` to `POST /__setup/sync`; every other
  pass (background, module, interval) does not, and the launcher then keeps `sia/base/` (the aeronautical database being
  rebuilt) on the workstation: a zone half written never leaves by itself. The build job (D5) commits its own zones.
- **29 Oct 2026 — The gesture and the author are intentions, not authorisations** (coordinator's security review of
  1c2506a41): the `gesture` flag of `POST /__setup/sync` comes from the page (a paired device can send it too); while a job
  of the Data module runs on the launcher (a build of the base included), `sia/base/` stays on the workstation whatever the
  flag (`sync_gesture`, noreg I9). Likewise the author of a commit is the trigram the page gives (`author`): it names who
  acted, it proves nothing — the signed registry (comptes signés) is what authenticates.
- **29 Oct 2026 — Lot (3c-2): one table of the launcher's routes, each with its public** (challenge § 10.29):
  - The 48 `/__setup/` routes of `tools/launch.py` were `if path == …` blocks in `do_GET` / `do_POST` and the routes open
    to a paired device a separate list in `tools/lan_access.py`: two places to keep in step. Each block became a method of
    the server, its body unchanged, declared by `@route(method, path…, public='lan' | 'poste')`; the table `ROUTES`
    dispatches and the local network's gate reads it. A mechanical rewrite (`routes_table.py` in the session's scratchpad),
    checked: the same 8 routes open to a paired device, every route answering as before (status and keys of each route,
    before / after, on a launcher).
  - With it: `data_repo_url()` drops a `user:token@` from the configured address; Maintenance says « réglage du poste »
    (not « sans lanceur ») to a paired device refused `/__setup/workstation`; `lib/geo.js` and `lib/launcher.js` join the
    frame's offline shell (`frame/sw.js`).
- **29 Oct 2026 — A job's headless page hands its output back through the launcher** (AeroDB's D5 build):
  - The base is built on the launcher by a headless browser per zone; its page must return the zone's output to the job.
    A second server of the job (ephemeral port, its own token) was the alternative: refused — one local address only, the
    launcher already serves the builder's scripts and `data/` under its CSP.
  - `POST /__setup/regen/job/put`: workstation only, the running job only, its random token (`hmac.compare_digest`), a
    zone of its arguments, bounded names and size; it writes nothing, the verb does (`job.take`, then `commit_outputs`).
    While a Data job runs, a synchronisation keeps `sia/base/` on the workstation whatever the gesture (decided the same
    day): a build and a pass never cross.
- **29 Oct 2026 — A build of the base is seen by its files' time** (coordinator's security review of 2bf0021be):
  - The guard of the gesture saw only the launcher's jobs, but today the base is built by the V2 page, which writes
    `sia/base/` through its allowed folder (File System Access), not through the launcher: a `building` flag on the
    write batches, proposed, would have stayed blind too. `data_sync.building(data)`: an uncommitted `sia/base/` file
    written less than 10 min ago (`BUILD_GAP`) means a build is under way, whoever writes; `sync_gesture` reads it with
    the running job.
  - Limit: a build paused more than 10 min between two zones is no longer seen; the half-written zone would leave on the
    « Synchroniser » gesture. When D5 moves the build to the launcher, the running-job check covers it whole.
  - With it: a pending merge that git refuses to cancel (a file brought by the merge, changed since) names the files to
    set aside; `clean_text` also replaces the real path of `data/` (a junction in the workspaces).
- **29 Oct 2026 — The flown track in `progress.actual.trail`** (the coordinator's go, roadmap of the night):
  - The frame writes it with the position it already writes (no new record, no new write): one point per NM or per
    minute, turns kept (15°), 500 points at most thinned by the least change of shape (first and last kept); a point is
    `[lat, lon, altFt, s]` — arrays, not objects, because the record is written indented (about 22 KB for an 8 h flight
    instead of about 60).
  - Reset: it lives and dies with `progress.actual` (new `started.at`: a track of an earlier start is never carried on;
    the flight stopped: gone with the position).
  - The pure rule is `frame/lib/trail.js` (noreg A35); the Map initialises its track on it (BUGS SOG).
- **29 Oct 2026 — Security review of 3073048c7 and 5e785599c** (coordinator): a https address of the data
  repository carries no credential at all — the common form is the token alone as user name (`https://ghp_…@github.com/…`):
  `REMOTE_RE` refuses any user part in https (ssh keeps `git@`), `data_repo_url()` drops it, `remote_info` hands the
  page a cleaned address; a job takes each zone's output once (a second `put` of a zone: 409) and drops what its verb did
  not take when it ends (up to 64 MB a zone would otherwise stay in memory).
- **29 Oct 2026 — The costs of `list` and `read`** (coordinator, figures from AeroDB: two `list()` were the whole
  0.46 s left of mounting Fuel + Map on a 22 MB cache):
  - `list(prefix)` loaded every copy of the cache with its text (`getAll`, twice) to keep paths: now keys only — a key
    range on the prefix for the local transport, and an index `policy` of the copies (database version 2) for the
    device's cache documents. `read` parsed the JSON at each call: the parsed value of a `reference` file is kept by
    revision (48 MB of text at most, the least recently read go first) and shared by its readers, read-only; documents are
    parsed at each read (a module may change what it read, then write it). A `reference` file absent from the repository
    is not asked again for 30 s.
  - Measured (bench of the session, a cache of 17.8 MB: zones of three countries, 120 procedure files, 40 device
    documents; Chromium, the launcher's transport): `list('sia/base/')` 69 → 0.7 ms, `list('proc/')` 71 → 0.7 ms, a zone
    of 1 MB read again 8.1 → 2.3 ms (what is left: the text read from IndexedDB), a procedure file 0.4 → 0.2 ms.
  - The tests open `sogFrame` without a version (the frame upgrades it).
- **29 Oct 2026 — The flown track and privacy** (coordinator's security review of ff51be774; the user decides
  tomorrow between keeping it so, or on the device only like `pilot/ANON`):
  - The whole track of a flight sits in the repository's history read by the group: by default tonight its points have 3
    decimals (about 100 m; relative seconds kept); « La trace de votre vol en cours est partagée avec le groupe, comme
    votre position, et reste dans l'historique du dépôt. » is said in the Status block (the current flight's row, « several
    users » use) and in the help ×4; the track never goes to an outside service without an explicit gesture.
  - A track is carried on only for the same start: `actual.trailFrom = started.at`, compared exactly (ISO texts of one
    instant in `Z` and in `+02:00` do not compare as strings).
- **29 Oct 2026 — A job's headless page claims its token once** (coordinator's security review of D5, way B): no
  exception to the same-origin check — a document navigation from `file://` to the launcher cannot be told from any
  website's. The browser opens the launcher's http address with `#job=<id>` (Sec-Fetch-Site `none`, already admitted);
  the page claims the token by `POST /__setup/regen/job/claim { job }`, once, after the verb's `job.offer(payload)`
  (what the page must also receive: zones, cycle, inputs), on the workstation only; a second claim, another job, nothing
  offered: 409. Noreg I8.
- **29 Oct 2026 — A job's route covers its cancel** (Sécurisation/Réglages found it): a route declared without a final
  `/` covers itself only, so `regen/job` did not cover `regen/job/cancel` — the cancel the client sends itself on an
  aborted signal was refused (403) and « Arrêter » cancelled nothing on the launcher (aerodb's EAD / eAIP reads too).
  The cancel is part of the jobs' protocol: `<route>/cancel` of a declared route is allowed (`allowed()` in
  `frame/lib/launcher.js`), nothing else under it (bench A29).
- **29 Oct 2026 — A module's « Publier » is the user's gesture** (Sécurisation/Réglages asked, coordinator approved):
  `data.sync({ gesture: true })` runs a `manual` pass (the header button's) and hands back the launcher's report
  (`result.exchange`: numbers and the cleaned message, never paths nor git output), so that a module never posts
  `/__setup/sync` nor writes an author (§ 15); `data.sync.gesture === true` tells a module the frame takes the gesture.
  The launcher still decides (`sync_gesture`: a build under way keeps `sia/base`).
- **29 Oct 2026 — Applications: named sets of modules, chosen by the address** (user's decision, V3 § 2; the
  coordinator agreed the mechanism):
  - `APPS = { pilot, maintenance }`, the same shape each (`modules`, `tabs`, `screens`, `links`, `name`, `launcher`);
    `APP` is the page's, from `?app=` (in the page's query, never in the fragment, which routes the modules; unknown or
    absent: `pilot`; `Object.hasOwn`, so `?app=__proto__` is Pilot). Nothing kept on the device.
  - The application lists its modules, not the module its application: order and the limit of seven in one place, a
    module may serve in two applications without knowing it, INTEGRATION unchanged for modules.
  - `links`: entries of the rail that are not modules (a frame screen `#…` or a page of the suite, same tab), with a level;
    Maintenance's: Administration (`#settings?card=admin`), Aide, the V2 maintenance page.
  - Maintenance opens everywhere, read only without a launcher (first proposed guarded by it: dropped the same evening,
    since the Données module reads without a launcher and its Administration line is meant for a phone); a link needing
    the launcher says so (`launcher: true`: the V2 page). Level Complet like the Données module.
  - The transitional entry `{ id: 'data', rail: false }` of Pilot (Sécurisation/Réglages, waiting for this lot) and its
    filter go; Réglages › Administration's line « Maintenance » opens `frame/?app=maintenance#data` in the same tab
    (`same: true` of an admin link); the L cases open Données in Maintenance (`c.open(…, app=)`).
- **29 Oct 2026 — Security review of 16734c42f, cf52ad2a2 and 127e0b721** (coordinator):
  - A shared `reference` value is deep-frozen when it is parsed (once per revision): a reader that sorted it or added a
    field would have changed it for every reader until the next revision; now it throws. Measured (Chromium): a 1.2 MB
    zone parses in 6.8 ms and freezes in 11.6 ms, a 5.6 MB one (France) 26.6 and 44.1 ms — paid once per revision.
    The full noreg runs with it.
  - `job.drop()` in a `finally` of the job's thread: a `BaseException` no longer skips it.
  - `progress.actual` (`lat`, `lon`) stays exact: only the track is rounded (about 100 m); the user's question of tomorrow
    is about both (keep them shared, or on the device only).
- **29 Oct 2026 — G1: the data repository on GitLab** (the user chose GitLab after the feasibility note; coordinator's
  order: G1 then G2):
  - `frame/store/transport_gitlab.js`, the same form as the GitHub transport, behind the same device setting: a pasted
    project address says the host (`github.com` → GitHub, any other https host → a GitLab instance and its `/api/v4`).
    No new setting, no change for the 15 places of the frame that call `FD.github`.
  - Project access tokens, one per pilot: the onboarding is « the administrator creates, the pilot pastes »; the token
    goes to the pasted instance only (header `PRIVATE-TOKEN`, never in an address, a message or the console; a
    pagination link to another host is not followed). A malicious join link could name another host: the access card
    shows the address it will use, and a token is pasted by hand — said in the security review's scope.
  - The commit is atomic (`POST /repository/commits`); concurrency is checked on the head just before, and after, the
    commit (GitLab has no « advance only from this parent » for a branch): a commit that landed on a moved branch is
    reported as a conflict, the layer pulls and its merge finds its own changes there.
  - The tree comes page by page (100), kept per head; bounding it to the declared prefixes is left for when a
    measurement asks for it.
  - The launcher registers `secrets/gitlab.json` (instance, project, token) like `ead`: the page gets « set » and the date,
    never a character (noreg I11); G2 (« Jetons des pilotes ») will use it.
  - Tested against a GitLab simulated in the page (bench A38, 21 checks); the real gitlab.com only by hand, on the
    coordinator's and the user's go.
- **29 Oct 2026 — Security review of 56ab4fd94 … 802e6856f** (coordinator, acceptable; three notes):
  - **No guard ever rests on `?app=`**: the application of a page is a presentation (rail, bar, name), chosen by anyone who
    edits the address; the protections stay in the launcher's routes (`ROUTES` and their public, the same-origin check)
    and in the modules (a module checks what it is allowed to do, whatever the application around it).
  - The frozen `reference` values throw on mutation only in strict code: the frame's scripts that read them
    (`frame/aerodb/aerodb.js`, `registry.js`, `sheets.js`, `aircraft.js`) and every module (ES modules) are strict
    already; `frame/aerodb/zones.js` (generated data) and `shared/sia_base.js` (V2) read none. A new classic script that
    reads references starts with `'use strict'`.
  - A job's thread stopped by a `BaseException` no longer leaves the job « running » for ever: its `finally` sets
    `error` and `ended` (noreg I8).
- **29 Oct 2026 — An application's level floor and welcome** (seen by Sécurisation/Réglages in `?app=maintenance#data`):
  at the device's default level, Maintenance's rail was empty (Données is level 3) while `#data` mounted it, and Pilot's
  welcome card (« Join the airline · Prepare a flight · Write a report ») showed. An application declares its floor
  (`level`: Maintenance runs at Complet whatever the level chosen for Pilot) and whether it shows Pilot's welcome
  (`welcome: false`; Maintenance's own help line later). Noreg A36.
- **29 Oct 2026 — G1, security review (blocking, fixed before any real trial)**: the access card reused the saved token
  when a new project address was pasted with the token field left empty — an old GitLab or even GitHub token would have
  left in `PRIVATE-TOKEN` for a new host (the malicious invitation link). `FD.github.resolve(cfg)` reuses the saved token
  only for the same target (provider, origin of the API, project), otherwise no token and « new host: <host> — paste the
  token for it »; `save()` refuses a setting without a token (the check is in the transport, not only in the card). The
  GitLab transport never follows a redirect (`redirect: 'error'`: Fetch drops only `Authorization` across origins, not
  `PRIVATE-TOKEN`) and takes an `api` of the form `https://<host>/api/v4` only (`clean` drops any other). Bench A38.
- **29 Oct 2026 — G2: the pilots' GitLab tokens, from Maintenance** (coordinator's order after G1):
  - A service screen of Maintenance (`#pilot-tokens`, level Complet, link with a launcher): list, create, revoke the
    project access tokens. The launcher does the calls (`GET /__setup/gitlab/tokens`, `POST …/gitlab/tokens`,
    `POST …/gitlab/tokens/revoke`, workstation only) with the administrator's token of `secrets/gitlab.json` (an https
    instance only), never handed back nor in a message; a pilot's token is returned once, at its creation, shown in the
    screen until it is drawn again, never kept.
  - The tokens are named after the trigram, scope `api` (the REST API: tree, blobs, commits; `write_repository` is for
    git over HTTP), role Developer (30): a Maintainer token could change the project's settings through the API; the
    data branch must let Developers push (the screen says where to set it). At most 365 days.
  - A service screen may now declare launcher routes (`launcher: { routes }` → `routes()`, the same reduced client as
    a module's `ctx.launcher`). Noreg A39 (the screen against a simulated context) and I12 (the launcher's functions
    against a simulated GitLab: no value in a list, the administrator's token in no refusal).
  - With G2, a consolidation (coordinator): a pasted address whose host holds « @ » or any character outside
    `[A-Za-z0-9.-]` (plus `:port`) is refused at once (empty repository, « Dépôt et jeton nécessaires ») — never a
    misleading host shown (`https://gitlab.com@attacker/x/y`). Bench A38.
- **29 Oct 2026 — G2, security review (before the real trial)**: the launcher put the owner's token in `headers=` of a
  urllib Request, which `HTTPRedirectHandler` copies to any host, even http, on a 30x. Now the token is added with
  `add_unredirected_header` and the launcher's GitLab opener follows no redirect (a 30x is an error) — the launcher's
  side of the transport's `redirect: 'error'` (noreg I12 against a local 302 to another host). With it: the launcher
  revokes only a pilot's token (a name that is a trigram), never another token of the project, whatever the page asks;
  the new token's value is wiped as soon as the screen is left (another address, the page closed), not only at the next
  drawing; the screen tells the administrator to turn off CI/CD and the unused features of the data project (scope
  `api` + Developer could start pipelines, merge requests or issues with a stolen token).
- **29 Oct 2026 — R1a: the launcher as the airline's relay** (coordinator approved the split R1a / R1b; the user chose
  GitLab for the data, the relay stays for IVAO's OpenID and the whitelisted network calls):
  - `--relay <public host>`: on 127.0.0.1 behind the NAS's reverse proxy; a relay request is told by its `Host` and its
    origin (127.0.0.1), must be https for the proxy, its client address from `X-Forwarded-For` (the proxy is the only one
    that can reach 127.0.0.1).
  - Devices: an 8-digit code per pilot's trigram, issued on the workstation, one use, 10 minutes; a long token kept by
    hash, revocable by device or pilot, one year; attempt limits as for the local network but per relay address.
  - A third public in the route table, `relay=True` (a relay route is always a local network route too): status, changes,
    batch, sync, net. The author comes from the device token; `net` loses the airline's site in relay (`frame_net(site_ok=False)`).
  - The workstation's screen: Maintenance › « Appareils du relais » (codes, list, revoke), a service screen like the
    pilots' tokens.
  - Hardening asked by the security review before the push: no local network in relay mode (`--lan` refused with
    `--relay`, `/__setup/lan` open refused: 409); the pairing page never framed, without script (X-Frame-Options DENY,
    CSP `default-src 'none'`); the proxy must append or overwrite `X-Forwarded-For` (the last address is read; a forged
    head does not lift an attempt wait).
  - Security review of 7ca73448c (one blocking point, two fixes, two decisions; nothing was exposed): fail closed when
    the proxy rewrites `Host` (a request from 127.0.0.1 with a proxy header and another host: 403; start check
    `/__relay/whoami`); `safe_next` refuses spaces and control characters (`/<tab>/host` became `//host`); the pairing
    POST needs the same origin (login CSRF). Decided by the coordinator: cookie `SameSite=Lax` (a pilot following a link
    arrives paired; writes already need the same origin and `X-SOG-Setup`); attempts older than an hour forgotten
    (rotating IPv6 addresses). Debt: bound a device's writes to its pilot's prefixes one day.
  - Second review (1e573d782): a proxy that rewrites `Host` and adds no proxy header could not be told from the
    workstation. Decided (way a): a dedicated relay port (`--relay-port`, default interface + 1) on 127.0.0.1, where
    every request is the relay's; `_relay()` is « arrived by the relay port », never deduced from `Host`; the proxy
    header guard stays on the interface's port as a belt. I13: on the relay port, without a header and with the
    workstation's `Host`, a request is the relay's (403 without https, 401 unpaired), never the workstation's; a relay
    port equal to the interface's stops the launcher at start.
  - Review of ee6044e8b (acceptable): the public host is set before the relay port listens, `_relay()` is true on that
    server whatever happens, and a relay server without its public host answers 503 (never served as the workstation).
  - Lax checked: a GET navigation from another site carries the cookie, so no GET open to the relay may change a state.
    They are `status` and `changes` (read the data's head and tree; `changes` keeps a two-second memo of the tree),
    the pages and the data files (read; the pool's indexes rebuilt before being served are derived), `/__relay/pair`
    (the form) and `/__relay/whoami`; `net` is POST only. The only write is the device's « last used » mark, at most once
    an hour. The fail-closed refusal runs first, before the other guards (pages, data files and `/__setup/` alike).
  - Tested on the workstation only: a real launcher `--relay` and requests shaped like the proxy's (noreg I13, 32 checks:
    https only, dedicated relay port, proxy request on the interface's port, start check, pairing page headers, pairing from another site or
    without origin, return path, no local network, pairing, single use, attempt limit, forged X-Forwarded-For,
    workstation routes refused, whitelist, PUT, author from the token, revocation), the screen against a simulated
    context (A40). Nothing exposed.
- **29 Oct 2026 — R1b: IVAO's OpenID through the relay** (coordinator's plan R1a then R1b):
  - The secret of the airline's IVAO application lives on the relay only (`secrets/ivao_oauth.json`, blind to the
    secrets screen like the GitLab token); the device holds the pilot's own tokens, in its keys, never in a backup.
  - Code flow with PKCE S256 and `client_secret_basic`; endpoints from the discovery document (default
    `https://api.ivao.aero/.well-known/openid-configuration`), https only, no redirect followed; state random, bound to
    the device and the callback, 10 minutes, used once, 100 pending at most.
  - The tokens go back to the frame in the fragment of a 303 (`#ivao-return?…`, never in a query string, never logged),
    taken and erased from the address at once; an error comes back as `#ivao-return?error=…`.
  - Tested against a simulated IVAO (I14: discovery, PKCE, Basic, state used once, wrong device, refresh) and the frame's
    return (A41); the real IVAO needs the airline's application, registered by the administrator.
  - The airline's IVAO application serves every paired device (and the workstation): a device that should no longer use
    it is revoked (Maintenance › « Appareils du relais »), which also closes its IVAO routes; the pilot's own IVAO
    tokens stay on the device until « Délier ».
  - The callback `/__relay/ivao/callback` is the relay's only GET that changes a state (it consumes a state and exchanges
    a code): `SameSite=Lax` is what lets IVAO's redirect carry the device's cookie; a callback sent by another site fails
    on its state (bound to the device that started the sign-in, used once).
  - Security review of R1b (acceptable, nothing blocking), three touches: « Délier » revokes the token at IVAO (the
    discovery's `revocation_endpoint`, https, client authenticated, no redirect followed) before erasing it; without a
    revocation endpoint or when it fails, a warning tells the pilot to withdraw the application's access in their IVAO
    account (said after the attempt rather than in the question: only then is it known). The return on the workstation,
    to try the sign-in without the relay: `http://127.0.0.1:<port>/__relay/ivao/callback`, to declare in the airline's
    IVAO application; IVAO's redirect is a navigation from another site, served by one narrow exception in `_refused`
    (exact path, GET, `Sec-Fetch-Dest: document` and `Sec-Fetch-Mode: navigate`, the workstation itself — neither the
    local network nor the relay — on a local host, and a state of the workstation in progress with its return address);
    nothing else is opened. Three sign-ins in progress per device, 100 in all.
  - The relay refreshes with the airline's secret for any paired device: a device that should no longer use IVAO is
    revoked on the relay, and a pilot withdraws the application's access at IVAO (the answer at IVAO's side).
- **30 Oct 2026 — The flown track stays on the device** (the user's decision, relayed by the coordinator; replaces
  « The flown track in `progress.actual.trail` » of 29 Oct):
  - The track is no longer synchronised nor published: `device/trail.json` in the frame's base (policy cache), never in
    a backup (`frame_data.js`, like the device keys), read by the modules with `ctx.live.trail()` → `{ from, trail }`.
  - The shared position is unchanged: `progress.actual` carries the position only; a track written there before is
    removed at the next write, and taken over once on the device when it belongs to the same start.
  - The Map draws the device's track when its `from` is its flight's `started.at` (`modules/maps/flight_time.js`, one
    function; noreg D61). A track already pushed stays in the repository's history (the rewrite of the data repository,
    30 Oct, is the user's).
  - The status line in the group usage says it ×4: the position is shared, the track stays on this device.
- **30 Oct 2026 — A rewritten data repository: refused, then taken up by a gesture** (the user rewrote the history of
  the data repository, raw sources purged, same tree, force-pushed; the coordinator's go):
  - Browser transports (GitHub, GitLab) need nothing: they read the head and the trees by blob, unchanged by the rewrite,
    and commit the queue on the new head.
  - The launcher's git clone: a remote branch without a common ancestor is never merged (`rewritten`, code and alert;
    message ×4 in the frame, once per launch, and in the V2 header); nothing lost.
  - The gesture (Settings › Administration › Remote repository, the workstation only): plan first, one question, then the
    pool changes committed, the old branch kept in `refs/sog/avant-reecriture-<date>`, `reset --keep` onto the last state
    common to both histories (found by identical trees), the pool files changed since carried over in one commit, then a
    normal pass. `reset --keep` rather than the proposed `--soft`: `--soft` would keep the old index, and the next commit
    (which takes the whole index) would push files outside the pool; with `--keep`, only pool files are carried, a file
    outside the pool stays in the reference, never pushed, and the folder's uncommitted files outside the pool are
    untouched.
  - No common state (a workstation that never synced after the raw sources left): refused, `data/` untouched.
  - noreg I15 on a rewritten trial repository (refusal, status, plan, trigram, take-up, next pass, remote content, old
    history never pushed back).
  - Security review of 6ba742877 (acceptable): every path of the take-up is a file name, never a pattern
    (`GIT_LITERAL_PATHSPECS`: a pool file named `[ab].json` deleted here no longer deletes `a.json` and `b.json`); names read
    with `diff -z` (an accented name is no longer quoted with escaped bytes); a file outside the pool that this computer
    had committed since the common state is copied back into `data/` as it was (bytes from the reference), never committed
    — the pilot types no git; the plan says it ×4 (I15: a pattern-like name, an accented name outside the pool).
- **30 Oct 2026 — The trial base frozen like a device's** (the coordinator, after a blocking bug of the tests: the Map
  wrote on an airspace record, `a._mb ??= …`, a `TypeError` on the device since the deep freeze of 802e6856f, unseen by
  the noreg):
  - The frozen value was memoised per revision, and only a copy with a revision was frozen; the noreg seeds its base
    without a tree, so its references were never frozen. Now a `reference` copy without a revision is deep-frozen at each
    read, without the memo (`frame/store/frame_data.js`, `valueFor`); a pending write and the other policies are unchanged.
  - Full noreg with the freeze: the Map's airspace cases (D11, D13, D14, D15, D26, D28, D29) failed on the write BUGS SOG
    fixed in 0f5891d4c (WeakMap, D64); with that fix, no other module writes on a record.
- **30 Oct 2026 — A faster noreg** (the user: « optimiser les noreg pour accélérer le delivery, quitte à paralléliser »;
  the coordinator's lot):
  - Measured before: the full pass in 926 s of wall time with 4 workers (3,164 s of cases), of which 172 s of static
    cases played one after the other in the main process **before** the first browser case.
  - The static cases now run in a thread beside the browser workers; the browser jobs are given out longest first (the
    seconds per run of the last report), so that a slow case never starts last and alone.
  - Workers by default: the physical cores less two (`os.cpu_count() // 2 - 2`, 10 here). Measured on the full pass, all
    green, no flaky failure: 3 workers 982 s, 6 workers 541 s, **10 workers 359 s** (the cases' own seconds grow with the
    load, 3,067 → 3,751 s, but the wall time keeps falling); kept: 10.
  - `--touched [BASE]`: the cases chosen by the changed files (`--changed`) plus a smoke base of twelve quick cases, one
    per area, that open their screen for real (`domains.SMOKE`): the pass before a push. The full pass runs after the
    push, in the background on the pushed head.
  - The report keeps each case's seconds and the 20 slowest (`meta.slowest`, a table in `report.md`): their fixed waits
    are the next target (a wait on a condition, never a delay).
  - The static server was already started once per pass and shared by the workers. The trial base stays seeded per case,
    in a fresh browser context: that is each case's isolation, not a cost worth sharing.
  - K51 (the build page's hostile claim answers, launched in a real headless Edge): « no zone », the last answer, once
    came after the 40 s ceiling under the full pass. The wait is now on a state (the page's first answer, an error or
    « started »), with 120 s only for a browser that never starts, and a failure names the race (seconds waited, the
    browser's exit code, the lines it wrote).

## Inventaire du 30/10 : à refondre

Read-only inventory (V3 frame, 30 Oct, for the user's challenge « supprimer les faire et défaire, le code mort, les
empilages »), frame and launcher from 802e6856f to b44119d88. Per zone: what was done then undone or replaced, what is
left doubled or dead, the target in one sentence, then an order. Nothing is changed by this section.

**1. The relay's identity** (`tools/launch.py`). 7ca73448c a relay request told by its `Host` → 1e573d782 fail closed on
proxy headers with another `Host` → ee6044e8b a dedicated port, `_relay()` = « arrived by the relay port » → b27cae045 the
host set before listening, 503 without it. Undone: the `Host` deduction. Left: three guards for one fact (the port, the
proxy-header belt on the interface's port, the 503 for a host-less relay server), `_local_host()` answering true for the
relay, `RELAY` a dict whose `port` is written in `main` while `PROXY_HEADERS` and `relay_probe` live 300 lines away.
Target: one `Relay` object made in `main` (host, port, server) that the handler asks once; the belt kept, named as such.

**2. Pairing, twice** (`lan_access.py`, `relay_access.py`, `_lan_page` / `_relay_page`, `_lan_pair` / `_relay_pair`,
`LAN_TEXT` / `RELAY_TEXT`). R1a copied the local network's pairing (codes, attempt limits, hashed tokens, cookie, page,
four-language texts) and changed the numbers (6 → 8 digits, per-workstation → per-trigram). The security fixes went in one
copy at a time (1e573d782: `safe_next` shared, but the same-origin check on the relay's pairing POST only — the local
network's pairing POST still has none: the same login CSRF, on the private network).
Target: one pairing module with two policies (local network, relay) and one page renderer; each fix lands once.

**3. IVAO's sign-in** (a9840bd19, b27cae045). The callback is handled in three places: the relay gate, the narrow
exception of `_refused`, and a special case at the top of `do_GET`; two no-redirect openers (`GITLAB_OPENER` once,
`OIDC_OPEN` building a new one per call; `relay_probe` borrows the GitLab one). `ctx.ivao.token()` has no reader yet (the
tracker read still goes through `net.fetch` without it). Target: the callback a declared route of the table (public,
relay, a `nav` guard), one `NO_REDIRECT` opener patched by the tests, `token()` documented as « for the tracker reader ».

**4. Three lists for one route** (`frame/app.js` service screens `launcher: { routes }`, `ROUTES` with `public` / `relay`,
the expected lists of I10). A new route edits three files and the case fails until all agree (I10 was edited at R1a,
R1b, b27cae045). Target: the launcher publishes its table (`GET /__setup/routes`), the frame and I10 read it; I10 keeps
only the security rule (the relay set ⊂ the local-network set ⊂ all).

**5. The data repository's take-overs** (`data_sync.py`: `adopt` / `_fresh` 28 Oct, `rewritten_plan` / `rewritten_resume`
6ba742877 → add1e78a3). Same rules written twice: commit the pool first, keep a copy before touching, never push outside
the pool, literal paths (added to the second only after the review; `adopt` still passes paths as patterns to git).
Target: one `takeover(data, base, keep)` used by both, with the literal pathspecs and `diff -z` once.

**6. The transports** (`transport_github.js` 387 lines, `transport_gitlab.js` 251, G1 a0f3854d9 → 02a096440). Same
interface, written side by side: `b64`, the auth header, the 409/422 conflict, the publication loop; the redirect refusal
(`redirect: 'error'`) was already in both (corrected at R-C6: the inventory said GitLab only). Target: a shared base
(`transport_git.js`) and two thin adapters (URLs, auth header, tree paging). **Done: R-C6, 30 Oct 2026.**

**7. The flown track** (A35 29 Oct in `progress.actual.trail` → 0bbe7ebbb on the device). Left: the one-shot takeover of a
track found in `progress.actual` (dead once no flight started before 30 Oct remains: after 6 Nov), the text key
`T.info.trailShared` that now says the opposite of its name. Target: remove the takeover after 6 Nov; rename the key.

**8. The freeze of references** (802e6856f → 94515ca99). Two paths in `valueFor` (memoised by revision, or frozen at each
read without a revision). Target: one path, memoised by revision or by the text's length and hash.

**9. Settings screens** (`pilot_tokens.js` G2, `relay_devices.js` R1a, the remote card's « hist » block 6ba742877). Same
pattern three times: a list, a value shown once and wiped on leaving, revoke after a question. `launcher.js` has grown to
eight cards' worth of actions in one `run`. Target: one small « shown once / list / revoke » helper; `launcher.js` split
by card.

**10. The noreg runner** (`tests/v3/run.py`, b44119d88). Six overlapping selectors (`--changed`, `--touched`, `--for`,
`--journey`, `--failed`, `--failed-scope`); the one-worker path kept apart from the pool; `DEFAULT_JOBS` assumes two
threads per core. Target: `--touched` and `--failed` as the two daily verbs, the others as options of one selector.

**Order proposed** (smallest risk first, each with its noreg): 7 (a date, a rename) → 3 (one opener, the callback as a
route) → 4 (the route table read by the frame and I10) → 2 (one pairing module: the next security fix lands once) → 1
(the `Relay` object, on top of 2) → 5 (one takeover) → 6 (the transports' base) → 8, 9, 10 when they are touched next.
- **30 Oct 2026 — Three gaps found by the inventory, closed** (coordinator's go; no refactoring, the rules already
  reviewed elsewhere):
  - The local network's pairing POST needs the same origin, as the relay's: `Sec-Fetch-Site: same-origin`, or `Origin`
    equal to `http://<the workstation's host>`; otherwise 403 and « Saisissez le code sur cette page » ×4.
  - Every file path sent to git is literal (`data_sync.lit()`: `GIT_LITERAL_PATHSPECS`): `adopt`, `resolve`, the
    commits of `run`, the untracking of indexes, the frame's batch in `launch.py`; never for `POOL`, `EXCLUDE`,
    `INDEXES`, which are patterns on purpose.
  - The GitHub transport follows no redirect (`redirect: 'error'`, as GitLab's): the token is never copied to another
    host; a moved repository is an error said.
  - noreg I16: the pairing POST from another site or without origin refused, its own page heard; `adopt` with a file named
    `[ab].json` keeps the workstation's newer `a.json` (it failed without the fix); no git call of `data_sync` with file
    paths outside `lit()`; both transports refuse redirects.
- **30 Oct 2026 — K49 follows its own browser profile** (a full pass of Features SOG: expected `sog-base-dzwjlcpo`, got
  `sog-base-pgzysd4j`): the case listed every `sog-base-*` of the computer's temp folder before and after the job, a folder
  shared with other passes, a real build and the job's own purge of old leftovers. It now records the profile the job makes
  (`tempfile.mkdtemp` watched for the `sog-base-` prefix during the job) and checks that this one, and only one, is gone.
  Replayed 4 times under the load of area D on 10 workers: green.
- **30 Oct 2026 — One heavy noreg pass at a time on the computer** (a browser driver crashed, « Connection closed », when two
  full passes at 10 workers ran together; a load test of mine also ended on a Playwright `MemoryError`, and hung until
  stopped):
  - A full pass (no selector, no filter), or any pass of more than 30 cases (the coordinator: an area with `--grep` is
    heavy), takes a lock, `sog-noreg-full.lock`, in the computer's temp folder rather than in
    `tests/v3/` as first asked: each session works in its own worktree, and a lock inside the repository would not be
    seen by the others. It holds the pid, the time and the folder; a second full pass refuses to start and names it (exit
    3), or waits with `--wait`. A lock older than two hours, or whose process is gone, is ignored.
  - Whether the pid lives is asked of Windows (`OpenProcess`, `GetExitCodeProcess`): there `os.kill(pid, 0)` would end
    the process instead of probing it.
  - A heavy targeted pass (a large `--touched` before a push) waits for its turn rather than refusing: a push is not
    blocked, only delayed. A pass of 30 cases or fewer stays free.
- **30 Oct 2026 — One criterion for the layout and the computer's design** (the user, widening a window: phone → Aqua →
  icon rail without texture → Aqua): the phone's landscape (`f-land`: wider than high and under 1024 px) applied to a
  computer's window too, while `f-desk` (Aqua) required a precise pointer and not `f-land` — two criteria that did not
  meet. Now `f-land` needs a pointer that is not precise (a phone or a tablet turned; a computer's window keeps its rail
  with labels), and `f-desk` is exactly the computer's layout: wider than 760 px and not `f-land`. Aqua reads only
  `f-desk`: never on the icon rail nor on the bottom bar (A42: 390, 800 × 600 and 1280 with a mouse, then a window widened
  step by step from 700 to 1300 px; red without the fix). A touch tablet in portrait above 760 px has the rail with labels
  and so Aqua when chosen.
- **30 Oct 2026 — IVAO account without an application: the button off, the place said, the assistant one tap away** (the
  user, on the workstation: the red message read « sur le relais », the button stayed on, the page left and came back with
  « Connexion à IVAO refusée (state) »):
  - `GET /__setup/ivao/oauth` (local network and relay) → `{ app, relay }`, no secret: the « Compte IVAO » card draws its
    button off when the application is missing, its title the reason, and says « sur ce poste » or « sur le relais »; on
    the workstation a link leads to Settings' assistant « Application IVAO » (`#settings?card=ivaoapp`, the Settings
    session's, which shows the return address and writes the file): the procedure lives there only.
  - A 409 at start never navigates and says the same; the launcher's refusal carries the return address and the place.
  - The return addresses are computed in one place, `ivao_redirects(port)` (`launch.py`): the start, the return, the 409
    and the Settings assistant's `ivaoRedirects` (GET `/__setup/secrets`) read it; `GET /__setup/ivao/oauth` carries no
    address, only `{ app, relay }`.
  - IVAO's own refusal (a client unknown at IVAO, a return address not declared, an access denied) of a sign-in in progress
    of this device comes back with IVAO's code (`ivao:<code>`); without such a sign-in, an `error=…` is no proof of IVAO (a
    third-party link to `/__relay/ivao/callback?error=xyz` would show a false refusal; security review of e13964b44): it is
    « state », a return that matches no sign-in in progress (expired, launcher restarted, made elsewhere), said in a
    sentence ×4, never « (state) ».
  - Found on the way, fixed by the Settings session in b98589ae4 (one condition kept, its own): on
    `#settings?card=<one card>` with a launcher, the local network card's refresh started without its card
    (`null.isConnected`, on the very address IVAO's return lands on). noreg A44 (button off, title, link, nothing leaves even forced, on with an application, a stray
    return's sentence), I14 (IVAO's refusal said as IVAO's, a stray return as « state »), I10.
- **30 Oct 2026 — Each application's identity, and a switcher on its name** (the user: « Comment passer d'une appli à
  l'autre ? », « une icône différente, le même avion mais rouge ? »; Simplification's rule):
  - One gesture in the header: the application's name is a button (`#fApp`, its icon and `#fName`) that opens the list of
    `APPS` in the tab bar's popover, pointing down from it (`.f-tabpop.f-down`, shown on every screen; the closing rules
    are the popover's). An application above the device's own level (`device/level.json`, kept apart from the floor
    `APP.level` of the application shown: `deviceLevel`) is greyed with « Au niveau Complet (Réglages) » and never opened.
    A tap replaces the page (`location.replace`, no history entry to come back to the other application) with
    `?app=<id>` and the anchor of its first module; the other keys of the query stay.
  - `APPS` carries `icon` and `tint` (a token: `var(--sog-accent)`, `var(--sog-err)`), set on the header's icon by the code
    that draws it; `tintIcon` recolours the tab's icon: the path of `assets/favicon-flight.svg` takes the tint's computed
    colour, read on that icon, drawn again with the design and written only when it changes. Pilot keeps the file.
  - The name kept the look of the name in every design (`:root .f-head button.f-app`: before the designs' header-button
    rules); on a phone, when the back button takes the name's place, the whole button goes.
  - Not done here, said: a manifest per application (to install Pilot and Maintenance apart on a phone) needs a manifest
    chosen before the page loads, its icon in the service worker's list and its own `id`; more than this lot, kept for later.
  - noreg A46 (×4 languages).
- **30 Oct 2026 — The end-of-cycle line says « rebuild », not « publication »** (the user, Simplification's decision,
  relayed by Settings): « Base aéronautique : cycle 2610 terminé, en attente de publication » next to the Data module's
  « Rien à publier » read as a contradiction; both were true (the repository has no 2611, this workstation has nothing
  built). The line now says « cycle 2610 dépassé, à reconstruire pour 2611 », the near-end form « rien de construit pour
  2612 », ×4, same link to `#data`; the Data module puts its own mark on Build (Settings).
- **30 Oct 2026 — The notes above a view's sticky bar** (Features SOG's request, from BUGS SOG's walk, anomaly 10):
  - On a phone, Fuel's result bar (`.f-bar`) lay under the notes (`.f-notes` cleared the tab bar only). A module must not
    restyle `.f-notes`, so the frame does it: `notesClear` (app.js) measures the visible `.f-bar` stuck in the lower half
    of the window and sets `--f-bar-clear` on `.f-notes`, which `frame.css` takes as `bottom: max(<usual>, var(--f-bar-clear))`.
  - Measured only while a note is shown (on each note added or removed, the bar's size by a ResizeObserver, the window's
    size and the scroll), written only when the value changes, removed with the last note: no observer of the page.
    Asked as « --f-bar-space from the bar's height »; done as the distance from the bar's top, which also holds when the
    bar does not sit right on the tab bar.
  - noreg A45 (a bar drawn as a module would, taller while the note is there, the variable gone with the note).
- **30 Oct 2026 — Launcher jobs for the aircraft set** (V3 § 10.34 A1, the Settings session's request, base/* contract):
  - `tools/regen/aircraft.py` splits the V2 updater's single pass (`AircraftDB/update_aircraft_db.py`, unchanged) into the
    four verbs: fetch runs it with the network into thrown-away copies (only its caches stay), build runs it offline on
    the workstation's base, purge removes its caches (dry first, tracked files kept), publish wraps the launcher's
    `aircraft_publish` (dry: the plan) — handed to the set through the jobs' context rather than moved out of `launch.py`.
  - Not as asked, said to Settings: the view's elements are the three steps (types, apd, simbrief), not the codes (the
    script treats the codes as one batch, its per-code lines are not a contract); build commits nothing (the workstation's
    `AircraftDB/` is not versioned), the commit is publish's.
  - `GET /__setup/regen/verbs`: the loaded « set/verb » list, for the page to grey what the launcher lacks.
  - noreg I17 against a fake updater and a trial folder (no network): fleet codes, fetch leaves the base, build offline,
    the overrides of the served data, purge dry / real with a tracked file kept, publish dry / without author / real.
- **30 Oct 2026 — Launcher jobs for the VFR set; one environment and one path rule for every job** (V3 § 10.34 A1, the
  Settings session's request; security review of d8919b0e6 folded in):
  - `tools/regen/vfr.py`: fetch downloads the cycle's VAC from the SIA's VFR atlas (the address from `proc_sia`, never the
    page's) into `data/local/vac/<cycle>/`, for the aerodromes of the workstation's SIA base of that cycle; build runs the
    existing compiler of `tools/report-vfr` on that cache and the strict check of `tools/vfr_import.py` (the V2 route's work,
    from the cache rather than a file chosen in the page) and commits `sia/vfr/` once; purge empties the cache. One real
    chart fetched by hand to check the address (LFBD, cycle 2026-10-29, 548 KB); the noreg never calls the network (I18).
  - The review's two notes, for the three sets: the job's subprocesses get `regen_jobs.child_env()` (the launcher's EAD
    credentials and tokens no longer reach a third-party script); every purge uses `regen_jobs.inside` (the rule of
    `base/purge`, now shared: `base_sources._inside` is it), `files_under` and `prune_empty`, so that a junction inside a cache
    is neither descended nor emptied (I17, I18 with a real junction).
- **30 Oct 2026 — The noreg's targeted pass runs beside one full pass** (Simplification: a `--touched` before a push waited
  behind another worktree's full pass): two locks in the temp folder, the full passes' and the heavy targeted passes';
  `heavy_slot` lets one targeted pass run beside one full pass at `BESIDE_JOBS` = 4 runs at a time (the crash came from two
  passes at 10), a full pass waits for a targeted one running above that, two full passes stay exclusive. noreg I27.
  - With it: C1 (the sheet's bench) fell once more in a full pass, green alone — its « coup de pouce » up and down measured a
    real speed from 8 ms timers that stretched to 30 under load, below the 0.8 px/ms threshold. The steps are now held at
    2 ms (an active wait, not a timer), and the end of each glide is awaited (`onSettle`) instead of 260 ms. And I26 is green
    on its own (Maps, Atmosphere and Report completed their `meta.files`): its line leaves `known_failures`.
- **30 Oct 2026 — Refactor R-C5: the two take-overs of data/ share their rules** (§ 10.33, the inventory's item 5):
  - `adopt` (a plain `data/` becoming a clone) and `rewritten_resume` (a rewritten history taken up) wrote the same rules
    twice: the author's identity, the commit of the pool files (with the `.js` check of the data format), reading a file
    at a revision. They now share `_identity`, `_commit_local` (the synchronisation's own commit, literal paths: `adopt`
    gives `gesture=True`, every pool file as before) and `_at(data, rev, path)`.
  - Not done as the inventory wrote it (« one `takeover(data, base, keep)` »): the two keep their backup differently —
    the files replaced by `adopt` copied into `data_avant_<date>/` next to `data/` (there is no repository yet to hold a
    reference), the old branch of `rewritten_resume` kept in `refs/sog/avant-reecriture-<date>` — and a single function
    would only hide that fork. The literal pathspecs and `diff -z` were already in both.
  - No behaviour change: noreg I15 (rewritten history), I16 (adopt), and `tools/data_sync.py --essai` on copies.
- **30 Oct 2026 — Refactor R-C1: one identity of the relay** (§ 10.33, the inventory's item 1):
  - The relay was a dict `RELAY` whose host and port were written in `main`, `PROXY_HEADERS` and the start check living
    300 lines away, the listening server built in `main` with its `relay` flag, and its public origin spelt out in four
    places. `class Relay` (`host`, `port`, `server`, `on`, `origin()`, `start(host, port, handler)`) holds them; `start`
    sets the host before listening, as before; the proxy-header check is a named method, `_proxy_belt()` (« the belt »),
    and stays a second net: the relay is still known by its port only (`_relay()`).
  - No behaviour change: the same 503 for a host-less relay server, the same 403 for a proxy aimed at the interface's
    port, the same pairing origin and IVAO return address. noreg I13 (the trial reads the one `Relay`), I14, I10.
  - With it, Simplification's answer on R-C4: I10 pins the relay's set (status, changes, batch, sync, net, the IVAO
    sign-in and its return) against the published table, since the rule « relay ⊂ local network ⊂ all » would not catch a
    workstation route marked `relay=True` by mistake; and the local network's own set (`lan` without the relay: the
    Little Navmap sheets and their folder, the simulator's position) is pinned the same way. A route more or less in
    either fails I10 and is added knowingly; the workstation's routes stay checked by the rule.
- **30 Oct 2026 — Refactor R-C4: one list of routes** (§ 10.33, the inventory's item 4):
  - A new launcher route edited three files (the table `ROUTES`, the screen's `launcher: { routes }`, I10's two fixed
    lists) and I10 failed until all agreed (edited at R1a, R1b, b27cae045, R-C2, R-C3). The launcher now publishes its
    table (`route_table()`, `GET /__setup/routes`, the workstation only); I10 keeps the rules (relay ⊂ local network ⊂
    all, a handler each, nothing outside the table) and checks that every declared route is published, without a copy of
    the table.
  - A screen's or a module's declaration stays: it is the list of what that screen may call (`forModule` refuses the
    rest), not a copy of the launcher's table. The frame reads the table only to say, before drawing a service screen, that
    the launcher is older than the screen (« plus ancien que cet écran », ×4) instead of a « route inconnue » at each
    gesture; a launcher without the table checks nothing (A48).
  - No behaviour change otherwise; the relay and local-network sets are those of R-C3, checked by the rule.
- **30 Oct 2026 — Refactor R-C3: IVAO's return in one place, one no-redirect opener, no `token()` without a reader**
  (§ 10.33, the inventory's item 3; Simplification's wording « ctx.ivao.token() sans lecteur retiré »):
  - The return was handled in three places (a special case of the relay's gate, the narrow exception of `_refused`, a
    special case at the top of `do_GET`). It is now a declared route of the table (`@route('GET', '/__relay/ivao/callback',
    public='lan', relay=True)`, the rule « a relay route is a local-network route » kept; the handler refuses the local
    network, as before), and `_ivao_return` is the one guard that lets IVAO's navigation through the origin check: always
    for the relay's GET of that path (the gate has checked the device), the workstation's conditions unchanged.
  - Two no-redirect openers (`GITLAB_OPENER`, and `OIDC_OPEN` building one per call; `relay_probe` borrowing GitLab's)
    became `NO_REDIRECT` / `NO_REDIRECT_OPEN`, patched by the tests; `outbound.opener`'s `open` takes the service's name
    per call (`what=`), so the console still says IVAO, GitLab or relais.
  - `ctx.ivao.token()` had no reader (the tracker read still goes through `net.fetch` without it): removed, and the
    launcher's `ivao/oauth/refresh`, its only caller, with it; they come back together with the tracker's reader.
  - No behaviour change for a user: the same returns are served and refused (I14 adds the relay's case); a POST to the
    callback through the relay is now refused (only IVAO's GET ever came).
  - With it, the security review of 36f571e40: « Ouvrir » calls `os.startfile(path, 'explore')`, the Explorer imposed
    whatever the path becomes between `isdir()` and the call.
- **30 Oct 2026 — R-C2's security review: one bucket of wrong codes per channel, expired devices purged** (Simplification,
  verdict acceptable on 4e83fc50a, two notes taken with the « Dossiers » commit): the 30 wrong codes an hour closed both
  channels, so a stranger in front of the relay could close the local network; `closed` and `wrong` are now one per
  channel (a closed channel's codes no longer open it, a code of both channels keeps the other), the per-address wait
  stays shared. An expired row (`expires` passed) is removed from `.devices.json` at the reading, so the screen never
  shows it. noreg I22.
- **30 Oct 2026 — Refactor R-C2: one pairing and one list of devices for the local network and the relay** (§ 10.33,
  the user's question « appareils du relais : différent des appareils appairés ? »; target form validated by
  Simplification before the code):
  - `tools/lan_access.py` and `tools/relay_access.py` were two copies of the same machine (code, attempts, hashed tokens,
    a list, revocation) with two files. `tools/device_access.py` is the one machine: one list `tools/.devices.json` with a
    `channel` column (the two old files taken up at the first reading, then removed: a paired device stays paired), one
    code, one counter of attempts, one `forget()`; a token opens its own channel only (cookies unchanged, one per channel).
  - One code: 8 digits for both channels. Simplification's answers: one rule, one length (the local network's 6 digits
    are the only behaviour change, said in the help ×4); a code asked on the screen needs a trigram and works on both
    channels, the row noting the channel used; the console code (`--lan`, « Nouveau code » of the access card) has none
    and works on the local network only, its row says « code de console » and « Nommer » sets a trigram afterwards.
  - Also changed in passing, said: a new code no longer lifts an address's one-minute wait (it did on the local
    network, not on the relay: the stricter rule kept); a local network device's last use is noted, as the relay's.
  - Routes: `/__setup/devices` (GET, POST a code, `/revoke`, `/name`) replace `/__setup/relay` and
    `/__setup/relay/devices[/revoke]`; `/__setup/lan` keeps opening, closing and the console code, its `forget` moved to
    `devices/revoke` (no V2 page read either route, checked). One screen, Maintenance › « Appareils » (`#devices`,
    `frame/settings/devices.js`, which replaced `relay_devices.js`); `#relay-devices` is replaced by `#devices`
    (`MOVED` in app.js); the Pilot's access card keeps the local network's view.
  - noreg I22 (the take-up, the channel binding, the console code, « Nommer », the shared counter, the revocations), A40
    (the screen's bench, the old address), I13 (the relay trial on the new routes), I16 unchanged.
- **30 Oct 2026 — The noreg runner replays a run whose browser crashed** (Simplification's rule, after Features SOG's full
  pass on 552e0889d: four « browser crashed: Target crashed », D4, K52, L15, L17, green alone):
  - `lib.worker_run`: a crash outside the case (a context or a page that cannot open) or inside it (an error naming a
    crashed target, a closed connection or browser) relaunches the worker's browser and plays the run once more; the
    run carries « replayed after a browser crash (<the crash>) »; a second crash is an error « browser crashed twice »,
    with a fresh browser for the next run. A failure of the case itself is never replayed.
  - `run.py` gives the runs out one by one (at most `limit` at a time instead of `imap_unordered`): after more than
    `CRASH_LIMIT` = 3 crashes, `LOW_JOBS` = 6 runs at a time for the rest, said in the console and at the top of
    `report.md`. noreg I21 (a fake browser and a fake `run_one`).
- **30 Oct 2026 — No path parameter in the console; every zip bounded** (security review of 37b043e68 and 622936805):
  - `outbound.where` kept `urlsplit`'s path, which keeps the `;` parameters: an EAD Basic failure would have written its
    `;jsessionid=…` (audit, line 4: never a session identifier or a ViewState in a log). Each segment is now cut at its
    first `;`.
  - The CIFP's zip was opened without a bound on its unpacked size. `regen_jobs.zip_check` sums the entries' announced
    sizes before any read (zipfile never yields more than an entry's announced size; a false one ends in a CRC error),
    2 GB at most, and refuses an entry in a folder when the reader expects a single level (the CIFP); the launcher's
    data archive goes through it too. noreg I20.
  - One redirect rule for every source (AeroDB's pending note on 38a9d39b7, frame/aerodb/DECISIONS « Pending », closed
    here): `outbound.opener` adds `SameHost` (a redirect followed to the same host only, never from https to http) unless a
    redirect handler is given (`_NoRedirect` of OpenID and GitLab, `_RelayRedirect` of `/__setup/net`, `StayOnHost` of
    EAD); `aero_fetch`, the SIA and the jobs' downloads go through it. noreg I20 (a redirect to another host refused).
- **30 Oct 2026 — One named User-Agent for every outgoing request; failures said in the console** (blocking bug of the
  user's IVAO trial, Simplification's rule):
  - « Connexion à IVAO impossible (IVAO discovery: HTTPError) », nothing in the console: `api.ivao.aero` answers 403
    (Cloudflare) to urllib's default User-Agent and 200 to any named one.
  - `tools/outbound.py`: `UA` (« SOG-launcher/<version> (+project) », the version read from `config/repository_tree`),
    `opener(*handlers, what, quiet)` (the launcher's openers: OpenID, GitLab, the relay of `/__setup/net`, the jobs'
    download, EAD) and `urlopen` (the IVAO and VATSIM APIs, the airline's pages, `aero_fetch`, the SIA). The per-call
    User-Agents (`SOG-suite`, `DEFA-suite/1.0`, `SOG-aerodb-builder`, `SOG-vfr-fetch`, `SOG-proc-fetch`) are gone; EAD
    keeps « Mozilla/5.0 (X11; Linux x86_64) » before the launcher's name, its portal not having been tried without it.
  - Each failure: one line `[sortant] échec <service> : <host>/<path> : <HTTP code or network error>`; never the query,
    a header, a body or a token. Left as they are: the loopback calls (`ours()`, the simulator's position, polled every
    second, whose failures are normal) and `AircraftDB/update_aircraft_db.py`, a script of its own run as a child, which
    sends a browser User-Agent on purpose to the sites it reads.
  - noreg I20 (a server that refuses urllib's default: discovery, GitLab, job, aero_fetch, SIA and HEAD get through with
    the named User-Agent; a failure's line without the query or the token), K57 patched on `outbound.urlopen`.
- **30 Oct 2026 — Launcher jobs for procedures per State; merge, download and environment rules for every job** (V3 § 10.34
  A1, the Settings session's request; security review of ab0258453 folded in):
  - `proc/fetch`, `build`, `purge { states }` in `tools/regen/proc.py`, beside `ead-fetch` and `eaip-fetch`: `LF` from the SIA
    eAIP (each aerodrome's page and coding tables, `proc_sia.download_aerodrome`, split from `read_aerodrome`, which now takes
    the reader and the VAC test it is given), `K` from the FAA CIFP; the download fills `data/local/` only, the build works
    offline and commits per State, the index of the cycle merged.
  - Not as asked, said to Settings: an EAD State is refused (`ead-per-aerodrome`) without a single call. EAD_BASIC.md § 1
    allows one aerodrome per explicit gesture, never a whole State, so the EAD States stay with `proc/ead-fetch`; Settings
    agreed and offers only LF and K in its panel.
  - The review's notes, for every set: `regen_jobs.merge_pending` before any write into `data/` (a commit would conclude a
    pending merge, or git would refuse it after the files were written); `regen_jobs.download` caps a response and refuses a
    redirection to another host; the base set's headless browser and its git get the reduced environment as well.
  - noreg I19 (fake eAIP and CIFP, a trial data repository, a real junction, a local server for the cap and the redirection;
    no network), K22 (the new gap), K45 (the fake browser's folder let through the reduced environment in the test only).

- **30 Oct 2026 — Refactor R-C6: the two remote transports on one base** (§ 10.33, the inventory's item 6; no behaviour
  change). `frame/store/transport_git.js` holds the call (no cache, no redirect followed, offline, refusal → error with
  its status), the publication loop and `b64`; `transport_github.js` (390 → 303 lines) and `transport_gitlab.js` (251 →
  164) keep their URLs, access header, refusal reading (GitHub: conflict only on the ref update, 409 / 422; GitLab: 400 /
  409 / 422 with a message saying the repository moved) and their way of landing a commit. The inventory was late on one
  point: `redirect: 'error'` was already in both (I16); the check now looks for it in the base, with the transports'
  only `fetch` there. Each transport returns early without `FD.git`, so the frame's « script lost on the way » path asks
  the base again before them (A28). Kept apart on purpose: the device setting (`clean`, `resolve`, `hold`) stays in
  `transport_github.js`, which both providers share, and `head` / `tree` / `commit`, whose APIs have nothing in common.

- **30 Oct 2026 — A bench no case opens fails I28, it does not go to known_failures** (Simplification, after F80). A known failure
  covers the whole case, so a new orphan would hide behind it. I28 compares the orphans with its own table (bench → owner)
  instead: a new orphan turns it red, and so does a listed bench once a case opens it, until its row goes. The test is static:
  the bench's path in a case, or its file name in a case whose file names its folder (the `_bench(c, 'x.html')` helpers).

- **31 Oct 2026 — A side pane closed before its module arrived** (BUGS SOG, found writing D86; the likely cause of F41's
  hazard). On a wide screen Fuel opens the Map beside it; `openPane` sets `pane.mod` only once the module's import is
  done, and a navigation in between (Fuel left at once, as after the choose pane's « Terminer ») ran `closePane`, which
  read `pane.mod.unmount` on `null`: a logged TypeError, a red case under load. `closePane` now unmounts only a module
  that arrived; `openPane` already saw its pane gone after the import and mounted nothing. The main view needed nothing:
  a navigation during a mount already cancels it, the last address wins (A16); A16 ran at phone width, where there is
  no pane, hence A54 at 1280 with the Map's module held on its way.

- **31 Oct 2026 — ctx.net.fetch waits for the airline 3 s at most, and never for the relief tiles** (Simplification, after
  BUGS SOG's D86 / D87 hazard; **not reproduced**: this closes an endless wait, it is not a proven cause). A call to a host
  outside the same origin, RELAY and DIRECT waited for the airline's first read (that host could be its site), with no
  bound: that read can last the whole first reading of the tree. The relief tiles (DIRECT_PATHS) waited with it. Now a
  DIRECT_PATHS host never waits (its decision does not depend on the airline); any other waits `AIRLINE_WAIT` = 3 s at
  most, then the decision is the one **without** an airline site: an unlisted host is refused (503), never allowed by
  default; the airline's site is recognised by the next calls once its read has come. A57 holds the airline's read.

- **31 Oct 2026 — No push with a FAIL line, and A15's hazard was in the case** (Simplification). No push while the
  `--touched` before it, or the cases replayed after a rebase, show a single FAIL line, known hazard or not; a chained
  command gates the push on « no `^FAIL` line », never on the summary line (80a355157 went out with A15 red that way).
  A15's hazard (P5 step 2, 1 in 4 to 6, German only) was the case's own pattern: `nicht ver`, meant for « nicht
  veröffentlicht », also matched the terrain note « Gelände nicht verfügbar … », which comes when the bench serves no
  relief tile, so the step waited for a note that was not the base's. The step now compares with the three notes of the
  base in the run's language (loading, not published, access not set), by their own texts; nothing in the frame or a
  module changed. Ten runs before: two failures; ten after (forty with the four languages): none.

- **31 Oct 2026 — The weather layer's contract with Atmosphere, settled** (Simplification). (1) `cost(request)`: what a
  request would cost, from the cache and the run already known, asking nothing; Atmosphere says « ≈ n calls » before
  « Charger ». `aloft` and `grid` now compute their request with the same functions `cost` reads (`aloftRequest`,
  `gridRequest`, `missingGroups`): one computation, so the estimate counts what the load would ask. (2) The model of a
  region and its run belong to the frame's layer: `modelFor` was already there, Fuel's `winds.js` relayed it for older
  readers and no longer does; each answer of `aloft` and `grid` carries `run`. (3) Kept as they were: one range of days per
  load (`from`), METAR and TAF with their time, the world forecast (index, step, pressure-level file) by the layer, the
  quota in Settings › Diagnostics. Fuel's behaviour is unchanged (its bench loses the three `modelFor` checks the frame's
  bench already holds).

- **31 Oct 2026 — One active entry, one entry per destination, the help of the shown application** (Simplification, the
  user's three phone captures of Maintenance). The bar marked the last module visited over the help (Données in blue under
  the pressed « ? »), and nothing over Settings; Maintenance's bar repeated the header's « ? » and ⚙. (a) `tabFor` takes the
  tab of the frame screen shown, or none — never the module underneath; the rail follows. (b) An application whose bar
  carries Help and Settings hides the header's « ? » and ⚙ where the bar is shown (`data-in-bar`, CSS), and the state badge
  goes to the Administration entry (`paintBadge`, after each redraw of the bar). (c) One manual per application:
  `build_help.py` writes `pilot.*` and `maintenance.*`, help.js reads the one of `c.app`, Pilot's tutorials stay in Pilot;
  the Help entry opens the chapter of the module the bar follows (`menuActive`: `current` is set only after the mount).
  A59 at 390 in the four languages.

- **31 Oct 2026 — Fuel units in one place** (Simplification, V3 § 10.35). No density existed in the code (only a comment in
  `frame/aerodb/aircraft.js`). `frame/lib/fuel_units.js` holds the typical densities, the fallback rule (type's sheet →
  airline → typical) and the conversions between kg, lb, L and USG, with the price brought to the kg; pure, no text, an
  unreadable input gives `null`. Densities outside 0.5–1.0 kg/L are refused, which keeps a sheet typed in g/L or lb/USG
  from being taken. Its bench is opened by A53 (I28).

- **31 Oct 2026 — « ? » and ⚙ top right in every application; the bar carries the modules only** (the user's return on
  cc6503ee0, relayed by Simplification). « One destination, one entry » made Maintenance's header differ from Pilot's:
  the user wants the help and the settings top right everywhere. So `data-in-bar` and the tab badge go, the state badge is
  on ⚙ again, and Maintenance's bar carries its modules only (Data, Aircraft); over the help or the settings no entry of
  the bar is marked (the pressed « ? » or ⚙ is the active one). One active entry and one manual per application stay.

- **31 Oct 2026 — IVAO's return reaches the frame by a page of this origin** (the user: « page opened from another site:
  refused » on the return, « it ends up passing after 2 or 3 tries »; Sécurisation: no new exception, diagnose). The
  guard's exception for the return was there; but the return answered with a 303 to `/frame/index.html#ivao-return…`, and
  a redirect chain started on ivao.aero keeps `Sec-Fetch-Site: cross-site` to its end, so the guard refused the frame's
  own page (the existing case even said so: `/frame/index.html` in a cross-site navigation is refused); a reload, of this
  origin, passed. The return now answers a small page that opens the frame by `meta refresh` (no script, no referrer, never
  cached). A return refused on its path is said in the launcher's log with its reason (navigation headers, state unknown,
  expired, of another device or return address; never the state itself), and a top-level navigation whose state does not
  match goes to the frame's error (`#ivao-return?error=state`: no token, no code exchanged) instead of the generic page.
  The refusal page links to the V3 frame (`/frame/`). The guard is not widened; the state is still consumed once, by the
  exchange only. Not reproduced against IVAO: if the first arrival is still refused, the log line says which condition.

- **31 Oct 2026 — « Offline » only when the browser says so** (the user's phone: « offline » while online since the day
  before, after switching the data repository to GitLab by hand; two identical notes stacked). The shared call of the
  remote transports turned every exception of `fetch` into `offline` (network, CORS, DNS, a redirect refused by
  `redirect: 'error'`, an unreadable address). Now `offline` only when `navigator.onLine` is false; otherwise
  `unreachable: <host>` (the host only, never the address), said « repository unreachable (host): network, filtering or
  redirect refused ». A setting the transport cannot be built from (a GitLab api without its scheme) gave an exception
  that kept the old transport; it is now a transport whose every call is « invalid repository address », a named
  configuration error whose status line leads to the Access card. A change of the data access (repository, provider,
  token) starts a pass at once, without a reload. The same note (kind and text) replaces the one shown instead of
  stacking. Only `navigator.onLine` false suspends the background loop (it already did; other errors retry at the
  normal interval). The phone's actual cause is not reproduced: the error now says which. The repository's real answer
  (the user: GitLab still failing « without the log of the error »): a refusal is « GitLab <status>: <server's message, 120
  signs> » (GitHub alike, the 401 too; never the token), said in words for the frequent cases — 404 « project not found or
  token without access (scope api, or read_repository and write_repository) », 401 « token refused or expired », 403
  « token without write access », 400 on the branch « unknown branch » — followed by « (GitLab 404) »; an exception
  without status carries its name; the last five failures (date, error) are kept in the copiable diagnostic
  (`FrameData.diagnostic().failures`). The benches that simulate « offline » now also say it through `navigator.onLine`.

- **31 Oct 2026 — The page's connect-src holds the known repository providers** (the user's phone, served by github.io:
  « unreachable: gitlab.com (TypeError) »; Réglages and Sécurisation found it). gitlab.com and framagit.org serve CORS, but
  the page's own policy blocked the call before it left: `CONNECT` had api.github.com only (framagit.org reached the
  launcher's policy through its configuration, never the static site's). `CONNECT` now holds exactly the API hosts of
  `SogConfig.PROVIDER_TABLE` — api.github.com, gitlab.com, framagit.org — exact hosts, no wildcard, cited from both files;
  the meta tags are rebuilt from it, never copied by hand (I30). A self-hosted GitLab stays blocked on the static site
  (wanted); the frame listens to `securitypolicyviolation` on `connect-src` and says « host not allowed by the page (CSP) »
  naming the host only (A64). The « no CORS » sentence first written was wrong and never pushed.

- **31 Oct 2026 — A new version is staged whole, and said until it is taken** (the user: Settings blank after an update,
  « why no message? »; then « I defer the reload during a critical operation, and the note is never offered again »).
  The service worker wrote each re-read file straight into the cache the open page read: the page kept its old `app.js`
  in memory but its next lazy loads (Settings, moved to `cards.js` / `actions.js` / `kit.js` by R-S9) got the new files
  — a blank page; and a re-read cut in the middle left a mixed cache and no notice. Now the next version is read whole
  into `sog-frame-v1-next`, dropped if a read fails, announced only once complete, and swapped in at once at the next
  page load or « Reload ». The bench loads `sw.js` with a fake `self` and network: red on the old service worker (a
  mixed cache, an open page given a v2 file), green now. The notice is a state: a Status line until the reload, the note
  offered again at calm moments (5 minutes apart at most), never an automatic reload.

- **31 Oct 2026 — « ? » and ⚙ stay right when the back button takes the name's place** (the user: « the row of icons
  moves at each selection »). On a phone, a module opened by passage of another shows « ← » in the name's place
  (`.f-app` hidden); the name carried the `margin-right: auto` that pushed « ? » and ⚙ to the right, so they jumped to
  the left on the Map, Weather and Website after a selection. The back button now takes that margin in the same case.
  A66 measures every entry of the left column, the bottom bar and the header across the Pilot modules, in the five
  designs at 390 and in all six (aqua included) at 1280; the rail and the bar did not move, the header did.
- **31 Oct 2026 — No line-ending warning in the launcher's log** (Simplification: the log full of « git add: warning: in
  the working copy of 'pilot/RBR/current_flight.json', LF will be replaced by CRLF the next time Git touches it »). The
  suite writes LF; Windows' git has `core.autocrlf=true` and warned once per file at each `git add`. The simplest single
  policy: the launcher's hardened git (`data_sync.HARDEN`) runs with `core.safecrlf=false` — the conversion is unchanged
  (the repository keeps LF, a checkout gives what the workstation's git gives), only the warning is silent. Not
  `core.autocrlf=false` (files already checked out in CRLF would show as changed) nor a `.gitattributes` in data/ (a
  change of the data repository for a log line). I31.
- **1 Nov 2026 — The administrator's GitLab token is said, tested and saved on « Jetons des pilotes »** (Simplification,
  from the user's capture « GitLab a refusé : 401 Unauthorized » and their question: which rights for the
  administrator's token?):
  - The screen says what the token must be: a personal access token of the administrator's GitLab account (Preferences ›
    Access tokens), scope `api`, with an expiry (one year at most), the account Maintainer or Owner of the project.
  - A refusal of GitLab carries its reason, named by the launcher (`gitlab_refusal`): `secret` (nothing on the
    workstation), `refused` (401), `scope` (403 `insufficient_scope`), `level` (other 403), `project` (404), `offline`;
    the screen says each by its phrase, never the bare « GitLab a refusé : … » for these.
  - « Tester le jeton de l'administrateur » (`GET /__setup/gitlab/admin`): who (`/user`), scopes and expiry
    (`/personal_access_tokens/self`, null when unreadable), role in the project (`/projects/:id` permissions, the higher
    of project and group); a token without `api`, or an account below Maintainer (40), is refused at once and said.
  - Simplification's wording sent the 401 to « Clés de la compagnie »: that card does not exist in V3, the token was a
    file placed by hand (`secrets/gitlab.json`). It is now entered on the screen itself, folded under the list (open
    when a refusal asks for it): instance, project (empty: those of data/'s https remote), token (empty: unchanged);
    `POST /__setup/gitlab/admin` saves it in `secrets/gitlab.json` and tests it; the page never reads it back, the
    field is emptied by the next drawing. Workstation only (`_lan()` refused), as the other two routes. Noreg A39, I32.
- **1 Nov 2026 — Maintenance opens on the administrator's assistant until the airline is installed** (Réglages, § 10.36,
  validated by Simplification): opened without an address, with this workstation's launcher, Maintenance lands on
  `#settings?card=assistant` (the address replaced: going back does not replay it) while the airline is not installed —
  installed is data/ a git repository with a remote (the launcher's `dataGit`, then the address of `GET sync-remote`) and
  a name in `airline/settings.json`. Installed, it opens as before. An address asked for is always served as is; without
  a launcher (the site, a paired device) nothing is said, nothing changes; the airline not read within 3 s counts as
  installed (never a landing on a guess). The assistant stays reachable by its line of the Administration card and by
  the help. Noreg A74.
- **1 Nov 2026 — The count of active pilot tokens, for the assistant's « first pilot »** (Réglages): `GET
  /__setup/gitlab/tokens/count` → `{ ok: true, active: n }` (pilot tokens — named after a trigram — active and not
  revoked), or a refusal with its reason (`secret`: no administrator's token on the workstation); never a name nor a
  value. Workstation only, as the list, which stays the Pilots' tokens screen's. Noreg I32.
- **1 Nov 2026 — The administrator's token is only valid for its instance** (Sécurisation's review of ceda4da6c, « à
  corriger »): an empty token field kept the saved token even when the instance changed, so the test sent it at once to
  the new host (`PRIVATE-TOKEN` on `/user`). Now another instance (compared in lower case, without a final « / ») with
  no token is refused (`reason: token-required`, nothing written, no call), said on the screen; another project of the
  same instance keeps the token; the instance is saved in lower case. The transport's rule, applied to the launcher.
  Noreg I32.
- **1 Nov 2026 — Pilots' tokens: the token just created alone at the top** (Simplification, from the user: « a new token
  shows up in the list as “never used”, which is frightening: we don't know it is the one just created, and the page
  speaks of everything when we only want that token »):
  - After « Créer le jeton », the screen shows one card first: « Jeton de ABC créé », the token in a read-only field with
    « Copier », « copiez-le maintenant : il ne sera plus affiché » with its expiry, what to tell the pilot (paste it in
    Settings › Data access with the project's address) and a link to the pilot's message (« Ajouter un pilote »,
    `#settings?card=admin&panel=addPilot`). Below, « Jetons existants (n) » folded, then « Créer un autre jeton »; no
    form and no administrator's block meanwhile.
  - A row starts with the trigram, then « créé le », the expiry, the state; « jamais utilisé » is a state, last; the
    token just created says « créé à l'instant » (« jamais utilisé » comes at the next drawing).
  - At opening, seven visible elements at most: the title, the introduction, the trigram, the lifetime, « Créer le
    jeton », the list folded, the administrator's block folded when the list reads (the token is set and answers); the
    branch note moves into that block. The form's heading « Nouveau jeton » is dropped (the form says it).
  - The token is still never kept: leaving the screen or drawing again (« Créer un autre jeton ») removes it. Noreg A39.
- **1 Nov 2026 — The data branch opened to Developers from Pilots' tokens** (Simplification, from the user: a pilot's token
  created by the launcher — Developer, `api` — got « Synchronisation failed: token without write access (GitLab 403) »;
  gitlab.com protects the default branch with push for Maintainers only, as Sécurisation had said):
  - The test of the administrator's token (`GET /__setup/gitlab/admin`) gives `branch: { name, protected, open }` — the
    project's default branch, `open` when a push level between 1 and Developer (30) is allowed or the branch is not
    protected. The screen reads it in the background: closed, « Branche main : push réservé aux Maintainers — les
    pilotes ne pourront pas écrire » with « Ouvrir la branche aux Developers » at the top; the same in « Tester ».
  - `POST /__setup/gitlab/admin/branch` (workstation only), after the screen's question: `PATCH protected_branches/<b>`
    with one push rule more (`access_level` 30), read again; an instance that refuses it (several rules are a paid tier
    on gitlab.com) — the protection is made again with push 30, merge level and force push kept; if the new protection is
    refused, the old one is put back (never left unprotected) and the refusal said. Already open: nothing done.
  - The first pilot token on a closed branch: the question before creating (« non » creates it anyway: it reads without
    writing); never an opening without the question.
  - The pilot's side: a GitLab 403 « not allowed to push into this branch » says « jeton sans droit d'écriture : la branche
    main du projet n'est pas ouverte aux Developers — administrateur : Jetons des pilotes › Ouvrir la branche aux
    Developers » (the device's branch); another 403 keeps the plain phrase.
  - Settings' assistant (Réglages) reads the same `branch` of `GET /__setup/gitlab/admin`. Noreg I33, A78, A39.
- **1 Nov 2026 — The data branch for the pilots: protected, Developers, no force push** (Sécurisation's review of c6f3bc38b,
  « à corriger »):
  - Force push applies to whoever may push: opening the branch to Developers kept it for the pilots' tokens when
    Maintainers had it. The opening now sets `allow_force_push: false` (in the PATCH and in the protection made again),
    the question says it, and `open` requires it off.
  - An unprotected branch is no longer `open` (a Developer could force, rewrite or delete it): the screen says « non
    protégée » and « Protéger la branche (Developers, sans poussée forcée) » posts the protection — push 30, merge 40,
    no force push. A branch with force push allowed is said too, and set the same way.
  - The fallback (DELETE then POST, the free tier) keeps its short window without protection; the restoration after a
    refused protection is now checked: refused too, the answer is `reason: unprotected` (« la branche des données n'est
    plus protégée : reposez sa protection dans GitLab, Settings › Repository › Protected branches ») and the launcher's
    log says it. The unprotect level comes back to its default (Maintainers), which the free tier does not let set
    otherwise. Noreg I33, A39.
- **1 Nov 2026 — Pilot's entries follow the pilot's sequence** (Simplification, from the user: « the weather button should
  come right after the map: we look at the weather before writing a report »): the phone bar is Préparer · Carte · Météo ·
  CR · Vols; the left column Carburant, Missions, Carte, Météo, Compte rendu, Mes vols, Site. Missions, in the Préparer
  group of the bar, moves next to Carburant in the column too (it was last). The first module stays Carburant. Help ×4
  (« The verbs »). Noreg A79, A14.
- **1 Nov 2026 — One door named « Aide » per screen** (Simplification, from the user: two « help » pages in Maintenance):
  the « ? » of the header is the door (on every screen, phone included, and contextual): it opens the manual of the
  application at the chapter of the module shown, with at its head « Toute l'aide » and the contents of this manual.
  Maintenance's « Aide » entry of the column goes. « Toute l'aide » (`#help?all=1`) is the index: the manuals of the
  applications the device opens (each at its address, `…#help`) and the tutorials (Pilot's, at Pilot's address from
  Maintenance). The Settings' group « Aide », which holds only « À propos », is Réglages'. Noreg A80, A36.
- **1 Nov 2026 — The administrator's token block says what is set** (Simplification, from the user: the block looked
  « empty » while the token worked — pilot tokens were created): `GET /__setup/gitlab/admin` returns `where: { set, at,
  instance, project }` (`gitlab_where`: the date the token was set, the instance's host, the project path; never the value),
  a refusal included. The block's title reads it at every drawing, or from the answer of a save or a test (drawn at once,
  no later read): « posé le 2026-11-01 · gitlab.com · groupe/projet · testé à 14:05 », or « aucun jeton posé ». The token
  field stays empty by design. The secrets' list (`secrets_view`) stays blind for gitlab; the instance's host and the
  project path now reach the page through this workstation-only route (they are not secret; Sécurisation reviews it).
  Noreg A39, I32.
- **1 Nov 2026 — Two reads for the Synchronisation card** (Simplification, for Réglages' summary of the synchronisation):
  `FrameData.pendingList()` gives the queue without the text (path, module, date, deletion, and the error of the last pass
  when it failed — a pass error holds the whole queue, a write refused for good goes to the conflicts); the launcher's
  `sync-status` also names the paths changed here (`changed`) and those of the commits to send (`toPush`), names only, at
  most 200 each with their totals (`data_sync.PATHS_MAX`). Noreg A53 (store bench), I35.
- **1 Nov 2026 — The suite's version, written once, said in three places** (Simplification, from the user: no « About », no
  footer, no version in Diagnostics): the launcher's status carries `version` (`git describe --tags --always`, the commit
  date; `suite_version()`, cached a minute), `tools/build_pages.py` writes the same in `version.json` for the site without
  a launcher. The frame shows it as the last line of the Status block (« SOG 6.0.0-alpha.2-25-g1a2b3c4 · <date> »), puts it
  at the head of the copyable diagnostic (`suite`), and gives it to the Settings as `ctx.version()` for their « About »
  card (Réglages: version, code repository, licence, roadmap, report link). No footer (height on a phone). The Status block
  is now always shown when a version is known. Noreg A81, I34.
- **1 Nov 2026 — A third application, Company** (Simplification, from the user: « the Missions module is the first, and for
  now only, module of the airline pilot; nothing to do in the Pilot module »): `APPS.company`, « Compagnie / Company /
  Gesellschaft / Compañía » (one word; the airline's name, read from `airline/settings.json`, as a subtitle in the switcher),
  Missions alone in its bar and column, the level of Missions, its manual (`intro-company` ×4 and the Missions chapter),
  its icon the plane tinted with a design token (`--sog-ok`) until the airline's logo (next lot). Missions leaves Pilot's
  column and the Préparer group of its bar. Navigation between applications: `APP.elsewhere` — Company hands `#fuel` to
  Pilot (« Préparer ce vol », the query kept), Pilot hands `#missions` to Company (an old address). The flight in progress
  is common. Features SOG sets Missions' `meta.apps` to `['company']`. Noreg A82 (switcher, bar, manual, handovers), N
  cases opened in Company.
- **1 Nov 2026 — The Company application's icon is the airline's logo** (Simplification, from the user: not a tinted plane
  but the logo): `airline/settings.json` names it once (`logo: "airline/logo.png"`); a file of the data repository, read
  by the data layer like any file (`FrameData.readBytes`, the transports' `readBytes`, kept by revision) — never an
  external address. The frame accepts png, webp (magic bytes) or svg (a text starting with `<svg`), 512 KB at most, and a
  file the browser decodes; it shows it by a `blob:` address (an svg in an `<img>` runs no script) in the header (28 px),
  the switcher (48 px) and the browser tab of Company, `object-fit: contain`, centred, transparent: a wide logo shrinks,
  never cropped nor deformed. None, unreadable or too big: the tinted plane, without an error. Read again with the airline
  (by revision, so a new file is redrawn). Test logos: `tests/v3/fixtures/airline/logo-dalton.png` (its sticker's shadow
  removed, the white kept) and `logo-rm.png`. The administrator will set it through the assistant (roadmap). Noreg A83.
- **2 Nov 2026 — The version carries the code repository's address** (Réglages, for the « About » card: the repository and
  the report link, Simplification): `ctx.version().web` — `release.repository.web` of `config/repository_tree`, read by the
  launcher (`suite_web`) or by `build_pages` into `version.json`; https only, else null (then the card shows neither line).
  Noreg A81, I34.
- **2 Nov 2026 — The airline's logo: png or webp only, never svg** (Sécurisation, line 156, « à corriger »; Simplification
  chose the simplest fix): a `blob:` address is of the suite's origin; an svg opened as a document (« open the image in a
  new tab », a long press, a drag to the address bar) would run its scripts there, where IndexedDB keeps the device's
  tokens — and every pilot's Developer token may push `airline/settings.json` and a file. So the frame takes png and webp
  only (the path's extension and the first bytes), never an svg, whatever its name; no rasterisation by canvas (more code
  for one more surface). A refused logo (svg, another content, more than 512 KB — `readBytes` throws `err.tooBig`, an
  undecodable file) is said once per path to the administrator (Full level, a floating note: « Logo de la compagnie : png
  ou webp, 512 Ko au plus », ×4); the pilot has the tinted plane, without a note; absent or offline without a copy: no
  note. Noreg A83 (an svg, and an svg named .png, never shown nor run).
- **5 Nov 2026 — R-F4, one writer of the route and the level** (Features SOG, lot A; told to V3 Frame): `frame/lib/current_flight.js`
  gains `routeBase`, `changesOf`, `applyChanges`, `setRoute`: a module writes only the route keys and the level it changed since its
  last read (Fuel now; the Map's `saveRoute` next, BUGS SOG). The frame keeps `progress`: its writer of `progress.actual` and
  `clearActual` (app.js) now re-read the record just before writing (they re-wrote a record read before their awaits and brought back
  an old route on a started flight). Cases F88, F16; modules/fuel/DECISIONS.md.
- **5 Nov 2026 — `FrameData.lastPushed()`: what just left, for the Synchronisation card** (SOG-0029, lot E: the card says
  « à pousser » with the name of the sheet but not what has just gone, the layer keeping nothing of the last pass):
  - **Kept by the layer, in meta `lastPushed` `{ at, list: [{ path, result }] }`**, filled by `run()` for each file of a send it
    tried: `'ok'`, or the reason the transport gave — a refused send (a 403 of the repository) names the files of the queue
    with it; a write refused for good (`e.refused`) is named `refused: <why>` and the rest goes on. `lastPushed()` returns
    `[{ path, at, result }]`, `at` the time of the pass.
  - **The last send, not the last pass**: a pass that sends nothing (empty queue, offline before the commit, no trigram, the
    local single-user transport) leaves the list, so « parti à 18 h 04 » is still true after a quiet pass; the next send
    replaces it (the last synchronisation only, never a journal). A pass offline never reached the commit: nothing was
    tried, nothing recorded (the queue is the « to push » side of the card). Never emptied by the layer (the device reset
    clears all, as for every meta).
  - Bounded: 200 files, 120 characters of reason; never the text of a file. Read without effect. Noreg A53 (store bench: two
    files named, never the content, reading without effect, a quiet pass leaves it, a refused send named with its 403, the
    same file then `ok`, an offline pass leaves it; the fake GitHub gains `deny`).
- **6 Nov 2026 — The frame's half of SOG-0013: the position writer's reading, proved** (Simplification, after the review of
  `6c18b6112`; V3 Frame): `onFix` reads the flight again after its waits and writes `progress.actual` alone on that reading
  (done in `6c18b6112`); `clearActual` did too but fell back on its earlier reading (`|| cur`) when the second reading gave
  nothing (record unreadable), writing back what it had read before the wait. It now returns: no position left to remove, nothing
  to write; the next change of the flight starts `liveCheck` again. Noreg A88 (the other writer plays in the frame's wait, the
  route and the level it wrote stay after the position; a flight ended in the wait keeps its end) and A89 (the left-over position
  goes, `progress.phase` stays; the layer answering nothing, the earlier reading is not written back); both fail on the code before
  `6c18b6112` (A89 also on the `|| cur` fallback). Left as debt: `get` then `put` are two operations (a window of one turn of the
  event loop); only an atomic `update(path, fn)` of the data layer would close it (roadmap point of 7 Nov). Not isolated by a case:
  the `flying(fresh)` guard alone (a position left on an ended flight is taken off again by the next `liveCheck`).
- **6 Nov 2026 — A position is compared with the start by instants, not as text** (SOG-0037, found while proving SOG-0013's frame
  half; Simplification; V3 Frame): `liveCheck` decided « a position older than the start is a left-over » by comparing the two
  ISO dates as strings, which only holds while both are written the same way: a start to the second (`…50Z`) sorts after a position
  of that second in milliseconds (`…50.400Z`), and `09:…+02:00` after `07:…Z`, so a good position was removed (and a stale one kept
  the other way round). It now compares `Date.parse` of both, as `flying` already does for the start (one rule for the instants of
  the flight, no helper added: `on` guarantees the start parses, an unreadable position is not a left-over). Noreg A90 (four
  scenes: the start to the second, in +02:00, a position before the start in both forms), red on 6.0.0-alpha.3. Left as debt, same
  kind and not touched: the anonymous-to-trigram migration (`newer`, app.js) and the data layer's `stampOf` (three-way merge,
  `updated_at` compared as text, « the most recent wins ») compare dates as text; it holds while the writers all use `toISOString()`;
  a change of the merge rule is a decision for Simplification.
- **6 Nov 2026 — What counts as a conflict, and one rule for the instants** (SOG-0043, Réglages: the Synchronisation card said « 8 »
  while git had no conflict in `data/` since 30 Oct; Simplification, decision 1.8 of the roadmap point; V3 Frame): the `record` merge
  counted a conflict for every file changed on both sides and kept the whole newest file, even when the two sides touched other keys or
  only `updated_at`. Now, as `tools/data_sync.py` since Réglages' e43cdcf7c: (1) **identical once parsed, `updated_at` / `updatedAt`
  aside** (key order, layout): no conflict, nothing kept (`sameData`, the text of the later one); (2) **by top-level key with the base**
  (`doc.base`, the text of the last pass): a key changed on one side only is taken from that side, a conflict is counted only when the
  same key changed on both sides to two values (the newest wins that key, the loser kept **whole**, because `restore` takes the kept text
  back as a file, with `keys` naming the keys in dispute); no deeper than the first level; the stamp is the newest one's. **Not for
  `current_flight.json`**, which stays a whole file: its plan and the sections derived from the route (`profile`, `quote`, `ofp`,
  `weather`, `progress.plannedPos`, `eta`, `fuelRemainingKg`) would come from two devices and contradict each other (Réglages' own reason
  for not merging by key in data_sync); the test is on the path (`WHOLE`), reversible in one line. Without a base (the first pass that
  takes up local copies, `adoptLocal`) the file rule stays, after rule 1. `journal` and `keyed` rules are unchanged apart from (1) and (3).
  (3) **One rule for the instants**: `instantOf` / `isNewer` / `notOlder` (`Date.parse`, 0 for a missing or unreadable date; equal
  instants: the local one wins) replace the four text comparisons of `stampOf` (record, keyed, import of a backup, taking up local
  copies) and `newer` of the anonymous-to-trigram migration (`app.js`, now `FrameData.isNewer`); `liveCheck` already compared instants
  (a8132a34d). An unreadable stamp no longer orders as text: it counts as the oldest. Noreg A53 (the store bench: five merge scenarios
  and the instants) and A91 (the migration), red on e902fe003. No atomic `update(path, fn)`: no case showed the need.
- **6 Nov 2026 — « Mark all as seen (n) » on the conflicts screen** (SOG-0043; Simplification, on the user's word: eight old conflicts on
  the workstation, only the single « Seen » existed; V3 Frame): a button above the list of `renderConflicts` (`app.js`; since SOG-0678's rule, `lib/conflicts_screen.js`), `n` = every
  unseen conflict (not only the listed ones: the same count as the status), that calls `conflictSeen` on each (no new data-layer call:
  nothing is deleted, the conflicts stay behind « Also show conflicts already seen », « Take this version back » still works on them).
  Absent when none is unseen. Help ×4 (the `intro` sources, `pilot.*` regenerated). Noreg A92 (eight conflicts → one click → 0, the
  per-conflict buttons unchanged, none left unseen: no button), red without the button.
- **6 Nov 2026 — The current airline in the data layer** (V3_SPECIFICATION § 10.38 step 1; Simplification's contract; V3 Frame):
  `FrameData.airline()`, `airlines()`, `setAirline(code)` and the event `frame-data-airline` (frame INTEGRATION). Decisions: (1) the
  choice is the device's, in the layer's meta store (`airline`), like the other local settings of the layer, never in `data/`;
  (2) `airlines()` is added to the contract because the chooser needs the list, with « personnel » last; (3) every file of
  `data/airline/` is untrusted (§ 10.36): codes `^[a-z0-9]{2,8}$`, `perso` and `default` reserved, names bounded and cleaned, twenty
  airlines at most; (4) no valid index = no index = the airline of today (`default`), also for a malformed file, so a bad
  `index.json` never empties the screen; (5) « personnel » is created empty at the first request, under
  `pilot/<trigram>/airline/perso/` (`pilot/ANON/…` without a trigram, taken up by the usual migration); (6) the event name follows the
  layer's (`frame-data-status`, `frame-data-conflict`), not `frame-airline`, which stays the frame's own event for the settings of
  today's airline; the event fires on `setAirline` only (a chooser or a reader re-reads `airline()` after a pass: the migration
  writing `index.json` is seen at the next read). No screen, no reader moved. Noreg A53 (the store bench: default without index,
  two airlines + perso, the event, the device setting, the untrusted index) and A93 (the real frame: the choice survives a reload).
- **9 Nov 2026 — The frame follows the current airline** (V3_SPECIFICATION § 10.38 step 1, second part of the frame's lot; Simplification;
  V3 Frame): `ctx.airline` is built from `FrameData.airline()` instead of `airline/settings.json` alone (`loadAirline`, `app.js`) and is
  re-read on `frame-data-airline` as well as on a change of the files; name, site, logo, relay and networks follow the choice, no reload.
  (1) `airline()` gains `root` (the airline's folder) so that the logo path is judged in one place: **the logo is taken only in the
  airline's own folder** (`logoPathOf`; a bare `logo.png` or the full path), because `settings.json` is untrusted (§ 10.36) and a settings
  file must not point the frame at another airline's file or elsewhere in the repository; png / webp by magic bytes, 512 KB, decodable,
  as before (audit 157). (2) `ctx.airline.networks`: the simple fields (text, number, boolean) of `settings.networks`, eight at most, text
  cut at 80 — the shape of the networks is Réglages' to fix; nothing richer crosses the frame. (3) `transitionFt` and the other settings
  are still not in `ctx.airline` (the maps read it and get `undefined`, as before): a reader that needs a setting reads `FrameData.airline().settings`.
  (4) The personal airline's own edits are not watched (only `airline/` is): they are seen at the next choice or reload; to settle when its
  editor exists. Noreg A94 (three airlines through a fake launcher: the first of the index, the choice of another with its name, site and
  logo, a logo in another airline's folder refused), red on 8baeb0b2d; A83 (the airline of today) unchanged and green.
- **9 Nov 2026 — The launcher's tree of `data/` read once per load, and not again when unchanged** (SOG-0063, item 1 of the survey: two
  parallel `GET /__setup/changes?since=` of 946 KB each per load, about half of the bytes of a screen, 1.0 to 2.4 s each; Simplification;
  V3 Frame): (1) `transport_launcher.js` keeps one `{ head, tree }` and one request in flight **for the whole page** (module state,
  not per transport: the data layer and the references source each had their own `last`, empty at load, and each downloaded the tree);
  (2) `head(hint)`: the layer passes the head it kept with its tree (meta `remote`) and the transport sends it as `since` when it has
  none of its own, so the launcher answers `same` without the tree; (3) `treeNow` and `pull` take the kept tree when the head is the
  kept one (`liveTree` already did). The result of a synchronisation is unchanged: a changed `data/` has another head and is read in full
  (proved by the third load of the case). The other transports (GitHub, GitLab, git) ignore the hint. Noreg A100 (a fake launcher with a
  600-file tree counts the answers: one full read on the first load; every answer `same` on the next, a few bytes against the tree's 15 KB;
  a remote change still arrives), red on d8c1029b6 (two full reads of the unchanged tree).
- **9 Nov 2026 — A57 and a frame without `airline()`** (alpha.4 full pass: A57 red since the frame reads the airline with `FrameData.airline()`;
  A95 red in Réglages' simulated frame; V3 Frame): not a defect of the 3 s bound on outgoing calls (`AIRLINE_WAIT`, still on the first
  read of the airline): A57 held the first read through the adapter `frame-airline`, which the frame no longer uses for it, so nothing was
  held and the wait never started (0.0 s measured). The case now holds `FrameData.airline` (and the adapter's `get`, for the files it still
  reads). And `loadAirline` reads the setting alone, as before § 10.38, when the `FrameData` it is given has no `airline()` (a simulated frame
  that predates it), tolerating a `get` that answers a plain value: the real data layer always has `airline()`.
- **9 Nov 2026 — Screens that do not move: `ctx.placeholder`** (SOG-0132; the user's fifth pull; Simplification; V3 Frame): the primitive is a CSS
  class (`.f-hold`, `min-height: var(--f-hold, 4rem)`, a « … » in `::before` while `aria-busy`) and `ctx.placeholder(el, height)` that sets
  them and returns `done(keep)`. Decisions: (1) the « … » is a punctuation mark, not a word, so it needs no translation in the four
  languages; (2) `done()` removes the reserved height by default (the content now defines it; the caller reserved the final height, so
  nothing moves), `keep` leaves it; (3) the rule is **22** of § 7.1 (rule 21 is the airspace filter of the vertical views); (4) the
  adoption is the modules': Réglages first (SOG-0133), the others at the ergonomics pass of 11 Nov; the frame's own blocks that fill
  late are not changed in this lot. Noreg A110: a block held at 120 px has its height, the « … » and `aria-busy` at the first render and moves
  nothing under it when its content arrives, while the same block without the reservation moves what is under it by its whole height;
  Settings at load has a cumulative layout shift under 0.1 (measured without a launcher: the slow case, a launcher waiting for the
  repository's version, is Réglages' SOG-0133). Red on 824427537 (`ctx.placeholder` absent).
- **9 Nov 2026 — The world synoptic also under `data/local/weather/world/`** (SOG-0138, the GFS synoptic: AeroDB now writes its pages in `data/local/weather/world/`,
  never synchronised, regenerable, 17 MB every six hours, served by the launcher; Simplification; V3 Frame): `weatherStore.world()` read only
  `<root>/weather/world/`. It now tries `<root>/weather/world/` then `<root>/data/local/weather/world/`, in that order and nothing else
  (`WORLD_BASES`, `worldJson`); the index is looked for in both order each time it is read (every 10 min at most), the steps first where the index
  was found, then the other (a publication can appear later); absent from both: `null`, « no publication » as before. The publication still wins
  when present, so a site's published file is never shadowed by a local one. Noreg A25 (the weather bench: first base absent → the second is read, steps
  too, kept on the device; both absent → `null` after exactly the two asks; the publication present → `data/local/` never asked), red on 7ccea997d.

- **10 Nov 2026 — a conflict entry only when a version differs, and the diff on screen** (SOG-0136, Réglages with the frame's data layer). The user, alone, saw nine entries `pilot/RBR/current_flight.json`, « Version écartée : celle d'un autre appareil », two blocks **empty**, while working in Fuel (a write every few seconds).
  Survey (Settings DECISIONS): no conflict in git, one author, the launcher and the browser write different files. In the page, an entry is made by `mergeText` when the pending text, the base (this device's last write) and the text read back from the launcher are three different **strings**: it compared bytes, so a copy of the device's **own** last write
  that came back with other line endings, another layout or another key order was a « version of another device », and an **empty** read (a file being written, a partial read) was a version too, whose `lost` was empty (`non-JSON branch: kept local, lost ''`). Now: line endings do not count (CRLF = LF), a distant text equal to the base once parsed (key order and layout aside, stamp included) is unchanged and the local edit wins,
  an empty or blank distant text is not a version (the local text stays, and an unchanged local does not take the empty one), and an entry is recorded only when the lost version says something and differs from the kept one. The screen writes `(vide)` for a blank version and shows the lines that differ. Bench cases (A53: CRLF copy, other layout and key order, empty and blank remote, different content), A111 (the screen).
  **Not proved**: which of the three it was on the user's workstation (the entries are in his browser store, unreadable here, and the two blocks were empty, which only the empty-read path explains); the git history of the file shows the bytes the page wrote unchanged (`JSON.stringify(v, null, 1) + '\n'`, LF), so line endings and layout are not what the launcher gives back today. If an entry appears again it now carries a real diff.

## 10 November 2026 — a question never exceeds the screen (SOG-0151)

- **The user's words**: « quand on télécharge puis sélectionne le fichier téléchargé, une énorme popup apparaît, plus grande que l'écran, sans pouvoir cliquer sur le bouton ». The pickup's question (Data) wrote every file found in one paragraph; the window (`.f-modal>div`) had no height limit, so on a phone the buttons were off screen and the page behind did not scroll.
- **Two guards, each with its counter-test** (case L57): (1) the frame's window is a flex column with `max-height: min(70vh, calc(100dvh - 32px))`; its text (`p`, `label`) scrolls inside, the row of buttons never moves — any module's question benefits; without the `max-height` the generic long question measures 6 513 px on an 844 px screen. (2) the pickup's question lists seven files at most, then « … et n autres » (`capLines`, `TX.pickupMore`), for the zips found and for the problems; without it the sixtieth file is written.
- Rule 13 stays the reason: the list is cut at seven, the scroll is the safety net, not the design.

## 10 November 2026 — `exchange()` passes on the cause and the step of a failed pass (SOG-0155)

`result.exchange` now carries `cause` and `step` (closed lists: the ten causes and six steps of `tools/data_sync.py`; anything else is `''`), next to `message` and `code`, for the Données panel (Data SPEC § 5.8). V3 Frame informed by the coordinator. Case L59 through the real adapter and a fake `POST /__setup/sync`.
- **10 Nov 2026 — Opening Maintenance: one call, and the list does not wait** (SOG-0164, « la latence à l'ouverture de la page de maintenance n'est pas
  corrigée »; measured by Simplification on the user's launcher: 170 resources, last answer at 2 475 ms, two `__setup/changes` in a row, 593 ms
  without a head then 703 ms with `since`; V3 Frame): (1) the launcher transport keeps the last head it was answered (`shared.seen`, « same »
  included) and gives it to every read of the same load for 3 s (`HEAD_FRESH`) instead of asking again; `commit()` forgets it; the next pass, later,
  asks again, so a change made by AeroDB in the meantime is seen at the next pass, not later than before. (2) `list(prefix)` returns the tree of the
  last pass at once and verifies the head in the background (`liveTree`, once per load); a published zone that appeared since is signalled by the
  pass as before, so a list drawn at once may miss it until then. The cost of one call (700 ms on 10 339 files) is the launcher's (AeroDB, < 50 ms
  announced); the frame now makes **one** call and nothing waits for it. Measured on a test launcher with a `data/` of 10 339 files (`--data`, 27
  zones with a `meta.json`): the calls at opening fall from two to one when the head changed (A100: `[('full'), ('same')]` → `[('full')]`), and a list
  asked while the repository answers in 1.5 s is answered in 0 ms instead of 1 514 ms (A100, red on 1cd5afe98). **What else is avoidable at the
  first paint of Maintenance › Données** (not in the frame's hands, reported): the 27 sequential `GET /data/sia/base/<zone>/<cycle>/meta.json`
  of `aerodb.published()` (aerodb.js, ~7 ms each, started only when the list is known: ~200 ms in one run of the page), the map library (`modules/maps`,
  1 MB) and the map base tiles (`tiles.openfreemap.org`, 8 requests) loaded for a block that is not the first thing seen, 29 scripts of
  `modules/data` (435 KB) loaded one by one, and the polling of `__setup/regen/job` (4 requests, up to 2 s).
- **10 Nov 2026 — « Anciennes pages (V2) », one last entry** (SOG-0166, the user's fifth pull: « je passe mon temps à cliquer dessus par erreur » on the
  Maintenance column's V2 page; Simplification; V3 Frame). **What the V3 frame linked to V2 pages on 10 Nov** (the list asked for): (1) the
  Maintenance column's entry « Page de maintenance (V2) » (`apps/settings/maintenance.html`, level Complet, launcher only), **removed**; (2) three
  buttons of the Administration card of Réglages (`frame/settings/admin_links.js`: `maintenance` → `apps/settings/maintenance.html`, `firstLaunch` →
  `apps/settings/premier_lancement.html`, `mapStudio` → `apps/cpco/map_parser.html`), **not touched** (Réglages' file; the card is an
  administration page where « V2 » is named in each title); (3) the link of the Données module to `apps/settings/premier_lancement.html`
  (`modules/data/panels.js`), not touched. Nothing else in `frame/`, `modules/` or the launcher menu links a V2 page. **Decision:** `#legacy` is a frame
  screen declared for every application (`LEGACY`), its entry always the last of the column (`li.f-legacy`: filet, `opacity .6`) and, on a phone, the last
  row of the application menu (the column is not shown there; the bottom bar carries the modules only). **The list (`frame/legacy.js`)**, by group, is
  every HTML page of `apps/` that is not the help or a per-category report form: **Carburant** `planner/flight_performance_planner`,
  `planner/performance_sheets`; **Missions** `cpco/mission_registry`, `cpco/mission_editor`, `cpco/odv_orders`, `cpco/odv_planning`, `pilot/mes_missions`,
  `pilot/aujourdhui`, `pilot/disponibilites`, `cr/mission_cr`, `cr/mission_operations_reporting`; **Maintenance** `settings/maintenance` (launcher only: a muted line
  without it), `premier_lancement`, `parametrage`, `profil`, `apparence`, `centre`, `installation`, `cr/flotte`, `cr/appareil`, `cr/equipage`; **Route**
  `planner/map_planner`, `cpco/map_parser`; **Statistiques** `landing/LandingPerformance_Dashboard_MultiCSV_i18n` (stats landing V2), `pilot/mes_vols` (stats
  vol V2); **Canadair** `cr/FIRE/fire_cr`, `cr/FIRE/fire_reporting` (the firefighting reports: my reading of « canadair », **to confirm with the user**).
  **Not in the repository, so not listed:** « rad d'origine » (`E:/DEFA/rad`, archived per SOG-0152; add the path here when it is served). The
  pages of `apps/sia/` are copies of `apps/cpco/` and are left out. Each link opens in a new tab with `noopener`. Noreg A116 (the last entry, no V2 href among
  the column's entries, the hairline, the six groups, each link `_blank`; on a phone the last menu row), red on 77185fe84.
- **10 Nov 2026 — A workstation tests the version the launcher serves** (SOG-0168, « l'utilisateur teste une vieille copie sans le savoir »: « stockholm »
  worked since 3d70ded7a and was said failing the next morning; his port serves origin/v3 byte for byte; the offline copy of the frame kept the old
  one; every fix not seen became « bug pas corrigé »; Simplification; V3 Frame). **When the copy kept the old version** (read in `frame/sw.js`): the first
  load after a fix always (cache first, the new version staged in `sog-frame-v1-next`, taken by the *next* navigation or « Reload »); two loads closer
  than the staging (100–130 files); a changed file the load did not ask for (noticed when asked); a staging cut by a busy launcher, dropped and tried
  again at the next changed file; an open page keeps its own `app.js` (wanted, 31 Oct); the question « Reload » deferred changes nothing (the next
  navigation takes the staging anyway); `skipWaiting` retains nothing. **Decision:** (1) on the loopback (`LOCAL` in `sw.js`) every navigation first
  revalidates all copies with the launcher (`syncLocal`: `If-None-Match`, replaced in place, 4 s at most), so the page is the launcher's at the first
  load, with no question and no staging (`refreshAll` is not started there); the question stays elsewhere, where it protects a flight in progress. A LAN
  device (a phone on the workstation's launcher) keeps the question: it can be in flight. Known limit: a tab left open while the files change may
  mix on a lazy load until it reloads (the same as before for a staged version). (2) The version is readable: the Status block and À propos already give
  the SHA (`git describe`) and the date; the launcher's status now also gives the commit's **time** (`version.time`, `%cI`), shown after the date, and
  **`app`, the stamp it puts on `frame/app.js`**; the page compares it with its own (`OWN_STAMP`, the `?v=` of its script) and, when both are
  known and differ, says « This page is older than the launcher: reload » (`k: 'stale'`, before the version line, `go: 'reload'`). Nothing is said
  without a stamp (an older launcher, a page served without stamps, the site). Noreg A53 (the SW bench: launcher present → the page and every copy are
  the new version at the first load, no announcement; launcher stopped → the copy holds; back → the next load takes the next version; the remote
  origin keeps its scenarios), A117 (the stale line, the time, nothing without a stamp or with the same one), red on 2f9e0cf55.
- **10 Nov 2026 — « Old version · Reload » is a cartouche, not a banner** (SOG-0168; the user: « de la place dans le header pour un bandeau aussi important
  que « version pas à jour », ou un petit label blanc sur cartouche rouge sombre », with the picture of an airway's cartouche; Simplification: the cartouche, a
  banner would push the screen, rule 22; V3 Frame): `#fStale` in the header beside the sync button (`frame/index.html`, `frame.css .f-stale`, `paintStale`
  in `app.js`): square corners, white on `--sog-err` (all the designs' values give a contrast of 5.2 or more, measured 6.5 on the standard one), 28 px
  high with a 44 px touch area (`::after`), on a phone smaller type and two lines at most (7.6 em); text « Version ancienne · Recharger » ×4, the
  full sentence in its `title` and `aria-label`. Shown when the page is older than the launcher (`OWN_STAMP` ≠ the launcher's `app`: a tap reloads) or when
  the next version is ready on a device without launcher (`update.ready`: a tap takes it); `hidden` otherwise, so nothing is reserved and the header
  keeps its height (A118 measures it on and off, and with the cartouche). With the revalidation at each navigation it should almost never be seen on a
  workstation: it is the net. The Status block line stays (A117).
- **10 Nov 2026 — The tree of data/ kept in memory: IndexedDB read a handful of times, not dozens** (SOG-0169, from BUGS SOG's CPU trace of the Map alone on the
  user's launcher: `frame_data.js:78-79` `q.onsuccess` 1 269 ms of own time, `get` 90, `list` 140, `valueOf` 83, ~1.7 s of IndexedDB reads over ~12 s, 520
  requests; V3 Frame). **Cause:** the head and tree of `data/` are one `meta` record, « remote » (10 339 entries on his repository), read from IndexedDB by
  every `list`, read, pass and check — about fifty times a load — and every IndexedDB read clones the whole object (structured clone). **Change:** the two big
  meta records (`remote`, `refs`) are kept in memory (`metaMem`), written through by `setMeta`, forgotten when another tab writes them (`BroadcastChannel`
  `sog-frame-meta`) and at `reset()`/`load()`; callers copy what they change (checked: `{ ...remote.tree }` in `applyPushed`, new objects elsewhere). **Measured**
  with a profile of every `IDBObjectStore` request on a test launcher with a `data/` of 10 339 files (Chrome, two runs each, `#maps` then Maintenance › Données):
  the Map 208 requests / 415–487 ms → 165 / 215–227 ms; Maintenance 273 / 582–917 ms → 226 / 360–428 ms; the reads of « remote »: 50 → 3 on Maintenance.
  A121 counts them in the real frame (3 000-file tree: 21 reads before, 8 at most now, 3 runs stable). **Not done, left to measure on his repository:**
  the `docs.get` + `pending.get` pair per read (82 + 82 on Maintenance, ~120 ms: a « pending is empty » shortcut would save the second, at the price of a
  cross-tab flag), the JSON parse of a cached document at every read (`valueOf`, 83 ms in the trace; a shared parsed copy would need callers that never
  mutate), and `cache/data/coverage.json`, a 121 ms write at every load of Maintenance › Données (the Données module's). The trace of 90 s idle (0 requests,
  0.3 % CPU) says nothing is polling.
- **10 Nov 2026 — One request per navigation, not 130** (SOG-0168; the user: « relecture à chaque chargement, n'est-ce pas faire et défaire ? Tu l'as mis en place
  pour optimisation, non ? »: right in part; Simplification: one fingerprint; V3 Frame). **Measured** (Chrome with the service worker active, a real launcher
  on a `data/` of 10 339 files, loopback, 163 copies in the cache, four reloads each): before SOG-0168 (copy first, revalidation in the background) 101
  service-worker requests, page answered in 3–5 ms, loaded in 34–44 ms; with the conditional revalidation of every copy at each navigation (3511460a7)
  **267 requests (147 conditional), page answered in 267–605 ms, loaded in 298–661 ms**, ten to fifteen times the load time, because the page waited for the
  147 and the copy-first mode still revalidated each file it served; now **1 request** (the fingerprint, 7–29 ms on the launcher), page answered in 10–29 ms,
  loaded in 33–121 ms (reloads 2 to 4; the first navigation after the install reads every copy once: 165 requests, 337 ms). **How:** the launcher answers
  `GET /__setup/frame-stamp` with one fingerprint of what it serves to the frame (`frame_fingerprint`, a `scandir` of `frame/` and `modules/` without
  `test/`, `(path, mtime_ns, size)` hashed, 1 s in memory: a file's date invalidates it); the service worker keeps the fingerprint of its copies
  (`__sog-frame-stamp` in the copies' cache), compares at each navigation, and on a difference reads every copy again (`syncLocal`) before answering; in the
  local mode the copy is served without the file-by-file revalidation. A mute or slow (2 s) launcher leaves the copy. A fingerprint kept only when the whole
  read succeeded. Noreg A53 (the service worker bench: equal fingerprint → one request and no file asked, the copy served; a different one → the page and
  every copy are the new version at that load; launcher stopped → the copy; back with the same fingerprint → the copy; changed → the next version), red on
  f68db9ceb. **Limit:** a file whose date and size do not change (a replaced file with the same size and date) would not show; the launcher's own stamps
  (`?v=`) have the same limit (signature date and size).
- **10 Nov 2026 — The pelican sites tool is the « Canadair et pélicandromes » group of the old pages** (SOG-0083; the user: « la page surnuméraire, comme rad,
  qui permet de positionner les pélicandromes et d'en extraire le yaml »; Simplification; V3 Frame). It replaces my reading of « canadair » (the fire reports, which
  go under **Missions**). **Origin:** the user's own tool, `Downloads/pelicandromes_osm (19).html`, entered **as it came** (13 896 bytes, dated 9 Oct 2026, git blob `7757e1b7`) as
  `apps/outils/pelicandromes/index.html` on 10 Nov 2026; linked from `#legacy` (group « Canadair et pélicandromes », one page). **What it calls**
  (read in full, nothing else leaves): `unpkg.com/maplibre-gl@5.9.0` (the stylesheet and the script), `cdn.jsdelivr.net/npm/js-yaml@4.1.0` (the script),
  `tiles.openfreemap.org/styles/liberty` (the vector style and its tiles, sprites and fonts), `server.arcgisonline.com/ArcGIS/rest/services/World_Imagery`
  (the satellite tiles); its data stays in the browser's `localStorage` (`pelicandromes-osm-v1`, `pelicandromes-basemap`) and leaves only by the YAML file the user
  downloads; 32 sites seeded in the page (aerodromes' reference points). **Known problem, a decision for the user / Sécurisation (not taken here):** the launcher's
  content policy (`script-src 'self' 'unsafe-inline'` + pdf.js and acorn, `connect-src` a fixed list) **blocks both scripts** (`unpkg.com`, `cdn.jsdelivr.net/npm/js-yaml`)
  and the satellite tiles: the page opens but the map and the YAML do not work (checked with the launcher: « violates the following Content Security Policy
  directive »). Widening a policy that is audited is a security decision; the options are the two pinned files and the Esri path for **this page only**
  (a per-page policy in the launcher), or local copies of the two libraries (the page is entered unchanged, so that is an edit of it). A116 pins the hosts the file calls and its
  presence.
- **10 Nov 2026 — The pelican sites tool: the original kept, `index.html` an adapted copy that works under the launcher** (SOG-0083; Simplification: the
  content policy is not widened on a session's decision, option (b) meanwhile; V3 Frame). `apps/outils/pelicandromes/original.html` is the user's file **as it came**
  (git blob `7757e1b7`, not linked, for the record); `index.html`, the page linked from `#legacy`, **differs in four places only**: (1) the stylesheet
  `unpkg.com/maplibre-gl@5.9.0/…/maplibre-gl.css` → `../../../modules/maps/lib/maplibre-gl.css`; (2) the scripts `unpkg.com/maplibre-gl@5.9.0` and
  `cdn.jsdelivr.net/npm/js-yaml@4.1.0` → `modules/maps/lib/maplibre-gl.js` (MapLibre 5.6.0 — the page uses `Map`, `Marker`, `NavigationControl`, `setStyle`, `jumpTo`,
  `panTo`, `addSource`, `addLayer`, which that version has) and `frame/lib/js-yaml.min.js` (js-yaml 4.1.0, the same version, `jsyaml.dump` / `load`); (3) a hidden line
  `<span id="satnote">Fond satellite indisponible sous le lanceur.</span>` beside the background choice; (4) a `securitypolicyviolation` listener that shows it when
  a request to `arcgisonline` is blocked. Nothing else; the policy is untouched. **Checked** against the real launcher: `maplibregl` and `jsyaml` are defined, the
  OpenFreeMap vector style and tiles load, choosing the satellite shows the line instead of a silent empty background. The satellite tiles stay blocked (a decision
  for the user, option (a): a per-page policy). Noreg A116 (the original keeps its four hosts; the page opened has only the tiles' two; with nothing outside reachable
  the page has `maplibregl` and `jsyaml`, lists the sites and its YAML export produces `pelicandromes_positions.yaml`; the line appears), red with the CDN version.
- **10 Nov 2026 — The cartouche in its own cell, shrinking by steps** (SOG-0168 refused by the user at 10 h 42: « le cartouche rouge est mal placé, le texte déborde largement »;
  the capture: the cartouche and the sync button on one another; Simplification; V3 Frame). **Causes found:** (1) the cartouche matched the header rule for icon-only buttons
  (`.f-head button:not(.f-sync)…`: `width: 44px; padding: 0`) so a 190 px text lived in a 44 px box and spilled over the neighbours; I measured the height and the contrast but
  not the width, and A118 did not look at the neighbours. (2) Two sizes of the same text: on a phone it had also `white-space: normal` at 7.6 em. **Change:** the cartouche is
  excluded from that rule (`:not(.f-stale)`), is a `flex: 0 0 auto` cell, always one line; `fitStale` (`app.js`) tries three steps and keeps the first where no rectangle of
  the header cuts another, the header does not overflow, the sync button and every other neighbour show all their text and the application's name is whole: the label,
  « Recharger » (`T.info.staleShort`), a 16 px square dot; the label stays in `aria-label` at every step and the sentence in the tooltip; refit at each paint of the
  sync state and on resize. No `overflow: hidden` (it would cut the 44 px touch area). **Captures** (A122 writes them): `tests/v3/shots/A122_header_390.png` (« Recharger », the
  name whole), `_768.png` and `_1280.png` (the whole label beside « Hors ligne · 11 en attente »). Noreg A122 (at 390, 768, 1280 and 250: the longest sync state, no overlap, no
  neighbour cut, the name whole, square, white, one line, the label in aria-label, a narrow header takes a shorter step), red on f68db9ceb's cartouche; A118 accepts the steps.
- **10 Nov 2026 — The Esri satellite background of the pelican sites tool: a content policy for that page only** (SOG-0083; the user, in this session: « oui pour esri »,
  after « placer un pélicandrome sans photo haute def, c'est jouer aux dés avec un tricheur »; V3 Frame). `tools/csp_policy.py` gains `PAGES = { '/apps/outils/pelicandromes/index.html':
  ['https://server.arcgisonline.com'] }` and `value(extra, meta, page='')` adds the hosts of `PAGES[page]` to `connect-src` **of that page**; `launch.py` sends
  `csp_policy(path)` when the path is in `PAGES`, `csp_policy()` otherwise. **Nothing for `script-src`** (MapLibre and js-yaml are the repository's, 6991120f5); the general
  policy is **unchanged byte for byte** (1 048 bytes, compared with the code of 6991120f5 on the same configuration), and the page's is the general one with the host added in
  `connect-src`. Images are not restricted by the policy today, so none is added. **Checked on a real launcher (Chrome):** from the tool's page a request to
  `server.arcgisonline.com/…/tile/3/2/4` answers 200 with no policy message and choosing the satellite background leaves the line « Fond satellite indisponible sous le lanceur »
  hidden (it only appears when a request is blocked, e.g. on the site); from the frame (another page) the same request is blocked (2 policy messages). **Limit:** the site without
  launcher (GitHub Pages) puts its policy in a `meta` tag per page built by `build_pages.py`, which this does not touch: there the satellite stays blocked and the line says so.
  Noreg I40 (the table is the one page; the general policy has no Esri host; the page's differs only by the host, in `connect-src`; `script-src` identical; the header uses the
  per-page value only for a path of the table), red before (no `PAGES`). One line added to the security audit (Appendix A, hosts contacted). The launcher is to be restarted.

## 10 November 2026 — relayed calls queue in the frame, « busy » is replayed (SOG-0198)

SOG-0178 bounded the launcher's relay (two per host, four in all, the next refused at once: 503, `X-SOG-Reason: busy`, `Retry-After`) so that a slow
outside service never freezes the pages; nothing on the page side read that answer. The Weather grid (several Open-Meteo calls together) was refused
and said « offline » (the user, 14:21, building the synoptic).

- **Queue on the page side** (`relayTake` in `frame/app.js`): the same bounds (`RELAY_PER_HOST` 2, `RELAY_TOTAL` 4), first come first served, a full host
  never holding back another. A caller never sees « busy ». The two bounds must change together with `NET_PER_HOST` / `NET_TOTAL` of the launcher.
- **A « busy » received anyway** (another tab, another workstation) is replayed after `Retry-After` (0.25 to 10 s, 2 s without header), three times at
  most, the slot given back while waiting; then returned as it is (503, `x-sog-reason: busy`, never « offline »).
- **The reason is returned**: `x-sog-reason` on the response (busy, timeout, reset, refused, unreachable, http-<code>); the « offline » response made by
  the frame for a 502 carries it (it lost it before); `x-sog-offline` remains the only sign of « offline ».
- Not done here: the Weather screen still words a failed call itself (`modules/atmosphere/wx.js`, `weather_store.js` `call`); it can now tell « busy »
  from « offline » by `x-sog-reason` (BUGS SOG).
- Counter-proof: noreg A129, red on the previous `ctx.net` (ten calls: more than two at once; busy not replayed; reason lost), green now.

## 10 November 2026 — review of `ctx.ask(…, { sections, note })` (SOG-0197, added by Settings)

Accepted as written, with four corrections in `askSections` (`frame/app.js`): a null or non-object section no longer throws; the texts are bounded
(title 120, line 300, note 500 characters, « … » at the cut) as the groups already were (six, 500 lines); a group that scrolls (more than seven lines)
is focusable and named by its title (a keyboard could not read the rest of the list); the doc comments of `ask` and `askSections` were swapped. Escaping
was right (`esc` on every text and on the group `id`); a question without `sections` has exactly the markup it had. Noreg A130, red before (null section).

## 10 November 2026 — a gesture that needs the launcher is never mute (SOG-0208)

The user pressed « Calculer A → B » and nothing happened; the cause was that no launcher served the page (« trouvé. pas de lanceur. »). The module
tested `ctx.launcher` and returned.

- **What the frame offered** (survey): `ctx.launcher` null in three cases (none, paired device, undeclared) with no way to tell them apart; no state, no event
  when a launcher disappears or returns; the sync button called a stopped launcher « offline ».
- **`ctx.launcherState()` + the event `frame-launcher`**: one state (`up`, `down`, `none`, `lan`), fed by the launcher client (a call that fails by the network
  marks it `down`; any answer finds it again) and by the transport's last error; a launcher that is gone is looked for every 8 s.
- **`ctx.needLauncher({ retry })`**: the module's launcher or null with the one notification (the reason, in four languages; « Retry » for `none` and
  `down` looks again and calls `retry`; not found, the reason comes back with its button). Synchronous, so the handler's flow stays as it was.
- **The header and the Status block**: when it has gone, the sync button reads « Launcher not answering » (state `offline`, before the « on this device »
  label) and the block has a line that retries. When there is no launcher at all, nothing is added to the header: on a site that is normal.
- Counter-proof: noreg A132 (stopping fake launcher, the event, the label, the note, Retry still gone / back, the watch) and A133 (none, lan), red before.

## 10 November 2026 — a forced reload no longer says « old version » (SOG-0204)

Cause: Ctrl+Shift+R bypasses the service worker, so the page is asked of the launcher as the folder (`/frame/`), which `_stamped` did not recognise as a
page (not a file): it was served as is, `app.js?v=0`; the page took « 0 » for its stamp and compared it with the launcher's (A117's rule). Normal loads came
from the service worker's copy of `index.html`, stamped. Fix at the source: `tools/launch.py` `_stamped` serves the folder's `index.html` stamped like
`index.html` (same ETag). The page keeps comparing stamps as before (a page served without any stamp by a launcher is the launcher's fault). Noreg K144, red
before (`folder: '0'`). The launcher must be restarted to take it.

## 10 November 2026 — a loop-breaker for the reloads the frame makes itself (SOG-0209, « refresh en boucle »)

The user, 15:20: « bug en cours : refresh en boucle ». Not reproduced (the ergonomist's tab, Fuel with the Map beside it: no reload in 30 s). Whatever the cause:

- **Survey: the paths of the frame that reload or redirect the page.** `location.reload()`: the cartouche (a click), the « Reload » of the Status line (a click), the
  « Reload » of a new version (`reloadNewVersion`, a click), the error box when the app's files did not load (a click). `location.assign` of another application of
  the frame (a tap). `location.replace`: the application list (a click), and **two without any gesture** in `route()`: `MOVED` (`#relay-devices` → `#devices`, a hash only)
  and `APP.elsewhere` (`#missions` of Pilot → Company, `#fuel` of Company → Pilot: a page load). Nothing else: `sw.js` posts messages and never navigates (no
  `controllerchange` handler either), the `frame-stamp` check only compares and refreshes the service worker's copies, the cartouche only shows. The two tables
  have no cycle today (Pilot → Company for `missions`, Company → Pilot for `fuel`); a cycle would loop. So **the frame has no automatic reload of its own**:
  a series seen by the user comes from a cycle in `elsewhere`, from something outside (browser, another script, a duplicated tab), or from a screen that
  remounts in a loop (a hash redirect between two modules): the last is not a reload, which the diagnostic now lists (`page.reloads.routes`, the last ten routed addresses).
- **Commits of the day**: 9ee030612 (stamp), 93601544f (cartouche), b0dde906a (relay queue) change no navigation: none calls `reload` / `replace` / `assign`.
  A relaunched launcher does not reload an open page (the stamp is read at the start and the service worker serves the copy at the next navigation); a duplicated
  tab copies `sessionStorage` (the breaker's log: at worst a series is seen one tab sooner, for ten seconds).
- **The breaker**: `selfNavigate(cause, go, { auto })` (`frame/app.js`) notes each reload or redirect in `sessionStorage` (`sog-frame-nav`, ten seconds, survives the reload).
  A reload without a gesture (`auto`: the two `route()` redirects) is refused when two were already made in ten seconds — the page stays, a notification says
  « Chain of reloads stopped: <cause> » (four languages), the cause is kept in the page diagnostic (`page.reloads.stopped`, also `window.SogFrame.reloads()`). A gesture of the user always goes
  through. Each page load is noted too (navigation type): three loads in ten seconds not made by the frame (« not the frame (reload navigation) ») are said at the third, and the
  frame refuses its own automatic reloads from then on.
- Counter-proof: noreg A134 (a cycle made on purpose by serving `app.js` with `elsewhere` Company → Pilot for `missions`: three loads, then the note and the cause), red before (it loops).

## 10 November 2026 — the data layer's write guard (SOG-0209: current_flight.json rewritten every 4 to 6 s)

The cause of « refresh en boucle » was not a page reload: two modules (Fuel and the Map beside it) answered each other on `pilot/<trigram>/current_flight.json`, each write
leaving in a synchronisation (50 commits since 14:40, `updated_at` the only difference most of the time, two profile values alternating). The reload breaker stays (small, it costs
nothing); the frame now guards the data layer, whatever the module (`frame/store/frame_data.js`):

1. **`put` of the kept content does nothing** (`sameAsKept`): compared with the queue, then the document, ignoring the top-level `updated_at` / `updatedAt` (`bareOf`, the
   rule `sameData` already used for merges), the order of keys and the layout; no entry, no event, no synchronisation; `{ force: true }` writes anyway. Consequence found by the
   bench: two checks wrote the same record with a newer stamp to prove « the newest wins »; a stamp alone is not an edit, they now change a field too.
2. **Series** (`holdSerial`): a path rewritten without a gesture (`navigator.userActivation.isActive` false) that comes back to a content already written in the window
   (`guard.revisits` 2, window 30 s) or is written `guard.plain` 15 times is held: the last value stays queued, the event and the synchronisation come once per window
   while it lasts. The ping-pong rule (not the bare frequency) is the main one: a user dragging a point writes new values, not old ones, and a gesture exempts the writes it makes.
   Said once in the diagnostic (`serialWrites`) and the console, never a notification. `FrameData.guard` is mutable (the bench shortens the window).
3. **Grouping that existed**: one queue entry per path and a 2 s delay after the last write (launcher transport, `soon`): close writes were already ONE pass; writes 4 to 6 s apart
   were one commit each. Not changed: the delay stays 2 s (a longer one delays what the user did on purpose).
- Counter-proof: bench scenarios of frame/store/test (A53): identical put nothing, ping-pong of two modules (14 writes: at most 7 events and 7 commits, one per window after the third), red before.

## 10 November 2026 — `t()` of the frame agrees with the number (no more « (s) » on screen)

Settings' `frame/lib/plural.js` (`plural`, `agree`) resolves the marks `(s) (x) (es) (en) (n) (e)` from the `{n}` before them. `t(row, vars)` of `frame/app.js` — also the `ctx.t` of every module —
now runs `agree` before replacing the `{keys}`, **only when `vars` holds a number** (a text without a number, or a numeric string, is left as it is: no mark is guessed). The module is
imported at boot (before it loads, `t` behaves as before) and kept by the service worker. `SogSettingsKit.agreeT` stays valid on top (it agrees a text first; the second pass finds no mark). Noreg A136.

## 10 November 2026 — the loop-breaker only stops a chain (regression found by Features SOG: N4, N13, N14 red)

bf27aaec3 counted every automatic redirect of `route()` (`elsewhere`, `MOVED`) in the last ten seconds: Missions → « Prepare this flight » → Fuel is a redirect Company → Pilot, and a test (or a user) doing it
three times within ten seconds had the third refused. A loop is a **chain**: each page is born of the previous redirect and redirects again at its first routing. Now a redirect is « without a gesture »
(`auto`) only when it is made at the first `route()` of a page that was born of a redirect of the frame less than 5 s before (`bootedBySelf`); a change of address made in the page is never refused. The start-up
storm detection counts loads of type `reload` only (a redirect loop is `navigate`; the harness `goto`s several times in one tab). Noreg A137 (Pilot ↔ Company four times in a row, nothing stopped),
red on bf27aaec3; A134 (the real cycle: still three loads then the note), N4, N13, N14 green again.


## 10 November 2026 — a launcher started again is found without Shift + F5 (SOG-0215)

The user: « quand le lanceur revient, il faut shift + f5, alerte cartouche rouge « application dépassée - recharger », et là ça marche enfin ». Two gaps (the first closed by 65aec52a0, his trial probably on a page older than it):
the page did not know the launcher had gone (state `down`, 8 s watch), and, when it found it again, it **kept the old survey** (`launcherHere`) — so a launcher restarted on a newer version never showed the cartouche. Now `probeLauncher`
replaces the survey when the stamp, the version, the host or `data` / `dataGit` / `lan` differ (wiring redone with `loadDevice` only when `data`, `dataGit` or `lan` changed), repaints the status and the version, and is called every
minute and at each return to the foreground (a restart between two passes). Pairing of other devices is the launcher's own state (read from it again, not kept on the page). Noreg A138, red before (the cartouche never appears).


## 10 November 2026 — the launcher's content policy survives a file replaced while it is read (SOG-0219 (2))

`csp_policy()` (`tools/launch.py`) read the dates of the files it depends on with « exists » then « getmtime » (a race) and listed the modules from `frame/app.js`: while an alignment of the folder replaced the file, a
`FileNotFoundError` fell on the request. Now `_mtime` reads once (0 when the file is not there) and the whole read is guarded: a read that fails keeps the previous policy (tried again at the next call); with no previous one, the base policy with
no added site (the strictest). Never a wider policy on a failure. Noreg K154, red before (`FileNotFoundError: config/repository_tree`). The launcher must be restarted to take it.


## 10 November 2026 — « 3 conflits aujourd'hui » (SOG-0136 refused): what they are and how they resolve

The user, 16:07: « 3 conflits ». What the frame keeps and shows:

- **Which files, when**: the conflicts screen (`#conflicts`, the sync button) lists each kept conflict with its file, its time and its side; the page diagnostic (Settings › About › Diagnostic, the JSON he pastes) now has
  **`conflictList`** — path, time, side, seen, the ten latest, never the content — beside `serialWrites` and `page.reloads` (bench A53). The frame cannot read the list from here (it lives in the user's IndexedDB): the three
  lines are in his next diagnostic.
- **Most probable cause**: the current flight rewritten every 4 to 6 s by two modules (SOG-0209, fixed by the write guard 0d78257f0 and the writers' own fix): `current_flight.json` is a *whole* file (never merged by key), so each
  crossing of two writes that both left a pass is one conflict, the newest by instant wins and the other is kept whole. To be confirmed by the paths in `conflictList`.
- **How they resolve without any loss**: nothing is lost at the time of the conflict — the winner is the newest version, the loser is kept entirely (« Reprendre » on its card puts it back as a file, and the next pass sends it). They only count
  until seen: **« Tout marquer comme vu »** (A92) clears the old ones of a device in one tap, « Vu » one by one. Once the writers no longer loop, new ones stop.


## 10 November 2026 — the airline in the header: the user's counter-proposal (SOG-0213)

The first form (airlines in the application selector, the chip always there) was put to the user as a question (« si c'est une mauvaise idée dans l'entête, dis-le »); his answer: « oui pour ta contre-proposition ». Final form: **one control, one role** —
a chip (`#fCo`, a button beside `#fApp`) with the code of the device's airline, **only when at least two airlines exist** (« Personnel » counts: so as soon as an index exists; not for the legacy `default`); a tap on it opens the list of the
airlines as radio buttons (seven at most, name and kind from `frame/lib/mission_categories.js`); a choice is `FrameData.setAirline`, the existing event updates the screens; **nothing in the application selector**. `ctx.workAirline(code)`: the module says which airline its
work is for; when it differs the chip reads `ITF ≠` and the tooltip says which is which — nothing is rewritten (SOG-0181). Space: the cartouche and the sync state come first; `fitStale` shows the chip, tries the cartouche's three steps, and hides the chip only if none fits
(measured: at 390 the sync state is not in the header, the chip sits beside « Recharger »; at 768 it sits before the long « Hors ligne · 11 en attente »). Class names `f-hco*` (`.f-co` is Settings' airline row). Noreg A139 (list, mark, seven at most, no index → no chip; captures 390 / 1280 written by the case) and A141 (cartouche + long sync state, no overlap at 390 / 768 / 1280).

## 11 November 2026 — SOG-0235: airline/index.json served older than the device's own tree

The user's device: `docs['airline/index.json']` = the revision BEFORE the commit of 10/11 11:19 (ITF alone, `at` 22:14:48Z, eleven seconds after a sync commit), `meta.remote.tree` = the new one (ITF and DEFA, read 22:15:09Z), nothing pending:
DEFA gone from the list, the assistant refusing to recreate it.

- **Cause (proved by the bench scenario, red before)**: `fetchOne` — the lazy read of a file not in the cache — reads the revision it finds in the tree known at its START, then writes `docs` with that revision when the (slow) read ends.
  A pass that ran meanwhile has already written the newer copy and the newer tree: the late write put the OLD revision back over it, with `at` = the end of the read. Nothing noticed afterwards: a pass only touches the paths that differ between two trees, and this one did not.
- **Fix 1, at the write** (`fetchOne`): after `T.read`, a copy written since the read started (`at >= startedAt`) with another revision is handed back as it is, never overwritten; a tree that moved while reading makes it read the revision of today (once). The abandoned read keeps its old rule (its own value, nothing written).
- **Fix 2, the invariant at the read** (`staleCopy`, in `read`): a document with nothing pending, of a remote transport, whose revision ≠ the tree's and whose `at` ≤ the tree's `at` (written before the tree was read) is read again — even without `wait` — and the new copy replaces it; offline, the kept copy is served. A copy written after the tree
  (a pass finishing before it stores its tree) is never judged stale. A backup restored by `load` in « replace » mode carries `restored: true` and is the device's own until its next pull.
- **Self-repair**: nothing to run on the device — its next read of `airline/index.json` finds the revision ≠ the tree and reads it again (DEFA is back); the assistant then finds it.
- **« (encore ?) »**: any lazily read document (references, logo, airline files…) could have been put back to an older revision by the same race; the invariant repairs them all at their next read.
- **The 89 conflicts**: the versions kept when two writes of a file crossed (`current_flight.json` rewritten every 4–6 s by two modules, SOG-0209, is the likeliest source; `conflictList` of the diagnostic names the paths). Nothing is lost at the time (the newest wins, the other is kept whole, « Reprendre » puts it back); the count only falls when they are seen
  (« Tout marquer comme vu »). New: the ones SEEN more than 30 days ago are dropped at the first pass of a load.
- Noreg: bench A53 (frame/store/test): the late read, the poisoned copy (healed, a pending write never judged stale), the conflicts purge.


## 11 November 2026 — challenge à rebours of the frame: two proven risks, fixed

(The five risks the file allows are listed in the report; only the two below are proven by a red case.)

- **R1 (data layer): the write guard without `navigator.userActivation`.** `holdSerial` took the gesture from `navigator.userActivation.isActive` only: a browser without the API (Safari before 16.4, old Android WebViews) always counted `act = false`, so a
  user's own A B A B (a box ticked, unticked, ticked) within 30 s became a « series » and its event and synchronisation waited up to 30 s (the Map beside Fuel lagging). Proof: bench A53, scenario « a browser without userActivation » — 3 of 10 writes announced before, 10 of 10 after.
  Fix: `gesture()` = `userActivation.isActive` when the API exists, else the last `pointerdown` / `keydown` / `touchstart` seen by the layer (5 s). No change where the API exists.- **R2 (ctx.net): an abandoned relayed call held its place.** `relayTake` ignored `init.signal`, and the relay `fetch` did not take it: a Weather grid left for another screen kept two places of its host (and up to 15 s of the launcher's four) for calls nobody waited for; the next screen's calls queued behind them or came back « busy ».
  Proof: noreg A145 — the abandoned call answered at 1.5 s (the slow launcher's end) before, at once after, one abandoned while waiting never reaches the launcher. Fix: `relayTake(host, signal)` leaves the queue on abort (null → `offline: aborted`), the relay `fetch` carries the signal (AbortError → `aborted`). The launcher finishes its own call; the next place meets « busy » and replays it as designed (SOG-0198).


## 11 November 2026 — SOG-0231: « Flotte » in Company, « Fiches » alone in Maintenance (navigation only)

The user: « 2 entrées » of Company (no fourth application). Done in the frame (`APPS` in `frame/app.js`) once Features SOG's `modules/aircraft` could open on one view (`meta.apps: ['maintenance', 'company']`, `ctx.consume('view')`, f8e769d9b):
- a module entry of an application may carry a **`query`** that opens its module on a view: the rail's link, the phone bar's target (`tabTarget`) and the bar's menu rows follow it;
- **Company** gets « Flotte » (`#aircraft?view=fleet`, the fleet of the current airline, said in the title; level 3 like the module) and its phone tab; **Maintenance** keeps « Fiches » (`#aircraft?view=sheets`), no longer « Appareils » (which also named the paired devices: « Appareils connectés », A143);
- **« Registre des missions » has no screen** (the registry is a data index, the Missions list is its derived view): nothing coded; the entry waits for the ergonomist's design;
- the intro manuals of Company and Maintenance say it (×4). Noreg A146 (the entry says « Flotte » / « Fiches », opens the module on its view alone, no entry called « Appareils »).
- Found on the way, not mine: `modules/data/follow.js:412` throws « Cannot read properties of null (reading 'ctx') » at the mount of Données in Maintenance in A146's setting (`pageerror`); reported to Settings.

## 11 November 2026 — vocabulary: « aéronef » for an aircraft (SOG-0242)

The user: « 11 aéronefs ». In French an aeroplane or a helicopter is an « aéronef »; « appareil » stays the phone, the tablet or the computer (« Appareils connectés », « sur cet appareil », « Compagnie de cet appareil »). The frame's own texts were read one occurrence at a time
(no global replace: both meanings coexist in `frame/app.js`, all of them the device's): three said « appareil » for an aircraft — the missing aircraft type (`frame/lib/external_links.js`), the V2 page of the aircraft (`frame/legacy.js`) and the introduction of Maintenance. The tutorials and the module chapters
assembled into the manuals (Fuel, Fleet, report) are their sessions' texts (Features SOG). Static case I41.

## 11 November 2026 — `labs/` archived (SOG-0152, « archiver »)

`labs/` (the primitives demo page, the availability timeline example, the first Atmosphere mock-up, old mobile test pages) moved by `git mv` to `_archives/2026-11-11_labs/`, a `DEPRECATED - 2026-11-11.md` in it. Checked: `tools/build_pages.py` publishes the tracked files minus `SKIP` — `_archives/` added; `.github/workflows/pages.yml` calls it
and lists nothing; `tools/publish_dist.py` (version archive) excludes `EXCLUS` — `_archives/` added, and the dispos package, which shipped `labs/dispos_timeline.html` as its example, reads it from the archive (its `../shared/…` script paths are rewritten by the package, not by the page).
The only live reader of `labs/` was the Administration card's « Primitives et designs » link (Settings' `admin_links.js`): removed, with its sentence in the help (×4) and in the Settings SPEC — the page cannot work from a deeper folder (`../frame/…`). The docs that cite it follow (`docs/technique`, `frame/design`, the agents' notes).
Left as history: `docs/CHANGELOG.md`, the cloud journal, the specification, and the Atmosphere module's notes (`modules/atmosphere/DECISIONS.md`, `ROADMAP.md`, a comment of `atmo.js`: BUGS SOG's files). Static case I42.

## 11 November 2026 — one floating note at a time on a phone; the welcome card once (SOG-0131, the user's answers)

- **One floating note at a time on a phone** (`notify` in `frame/app.js`): at 390 px two notes stacked covered a third of the screen (captures D173, L68, A142). Up to 760 px a single note is shown; the others wait in a queue (eight at most, the same key replaces its queued note) and the next appears when the shown one is closed or leaves;
  **an error goes in front of an information**, which takes its place back at the head of the queue. Above 760 px the notes stack as before. Notes with an action stay until the click, as before, **but never block the queue** (the ergonomist's review, 11 November): a note that arrives takes the place of the shown action note (unless it has an action too, then it waits), which comes back when no other note waits, so an information, a success or an alert asked behind it is always shown. The cap of eight drops **an information first, then a success, then an alert — never an error nor an action note** (the queue may exceed eight rather than lose one). The test bench keeps two lists: `window.__notes` (asked) and `window.__shown` (put in the page). Noreg A151 (390 and 1280, `A151_note_390_delivered.png`, `A151_action_390_delivered.png`), red before.
- **The welcome card once** (« Première fois ? Commencez par un tutoriel court », `frame/help/help.js`, placed by `moduleHelp`): it is put on the **first screen opened** and never again on the next ones nor after a reload (it was shown on every module until closed or a tutorial opened); the tutorials stay at the top of the help.
  `SogHelp.seen(ctx)` writes `device/help.json › welcomed` when the card is inserted. It is the frame's card (not a module's): Features SOG has nothing to change. Noreg A152, red before.
- **The log of the cases**: every notification is announced at its call by the window event `frame-note` (`{ text, kind, key, label }`), whether it is shown at once or waits its turn; `tests/v3/lib.py` builds its `window.__notes` from it (it used to watch the DOM, where a note that waits does not appear).
  Cases adapted to the rule, not to a fault: A62 (one note on a phone, the other waits), A65 (the note comes back once the shown one has left: 20 s on a phone), `clear_notes` of the aircraft cases (closes the shown note until the queue is empty).

## 12 November 2026 — `cacheOnly` never goes out (SOG-0092)

`forecast()` (under `grid` and `aloft`) began with `run(model)`, which asks Open-Meteo for `meta.json` when the run time is neither in memory nor in the reserve under 10 min: a `cacheOnly` call (the Map's section, the weather layer) made a network call. In `cacheOnly` it now reads `knownRun(model)` (memory, then reserve, nothing asked); an unknown run gives the blind 30 min validity of `fresh()`. Bench A25: no outgoing call with an empty reserve; a warm reserve in a new process is served without any call.

## 12 November 2026 — the launcher client hands on `running` (SOG-0245)

The Settings session needs the card « another operation is in progress » to say which one: the launcher's 409 « busy » carries `running` (AeroDB contract 8494deb47). `call` and `upload` kept only `reason` / `wait` / `expected` of a refusal, so `running` never reached the page. Their patch is applied (reviewed): `runningOf` returns a **closed set** of fields with bounded types (short words `[a-z0-9_-]`, finite numbers, `alive` among four words, `step` a 120-character text without control characters, `cancelling` strictly `true`, `args` reduced to `zones` (12 at most), `icao`, `action`), and **nothing** when the `id` is not a readable word, when `running` is not an object, or when it is an array. The page cleans it again on its side (`M.runningOf`), so this helper stays narrow. Bench A29 (+6 checks): a good `running`, hostile fields and extra keys, wrong types, text and array instead of an object, a missing or unreadable `id`, and the same through `upload`; red before.

## 12 November 2026 — SOG-0235 (DEFA missing): the display is not at fault

The ergonomist read the user's device on 12 November (read only): `airline/index.json` carries `itf` and `defa`, the settings and the fleet of DEFA exist, nothing pending, no conflict, level 4. Noreg **A155** puts exactly that state (itf « AIR INTER VA » kind `va`, defa « DEFA Virtual » kind `sog` with IVAO only and an empty fleet, perso, level 4) and reads the three places that list the airlines — the header list, Settings › Company, `FrameData.airlines()` — at both widths: **all three show the three airlines**; nothing filters DEFA out (not the kind, not the networks, not an empty fleet). The case is green before and after: it holds the chain, it does not prove a fix. Most probable story of the 11 November evening note: the device then held an `airline/index.json` older than its tree (the defect fixed by 160881cb7, healed on the next read), and the page of that moment still ran the code before the fix (the update reaches a page only at its reload). If DEFA is missing again on a device whose index carries it, the next reading is « Copier le diagnostic » on the Data screen taken **before** any reload.

## 12 November 2026 — a screen that cannot be loaded says why (SOG-0267)

The user: « la roadmap est cassée. « module roadmap impossible à charger ». c'est bien pour le user final, mais moi je ne sais pas comment t'aider à diag. » The ergonomist's reading: nothing was broken, his launcher on port 8000 was **stopped**; the page stayed displayed from its cache and a screen not yet visited could no longer load.
- **`loadFailed(box, id, e, href)`** (`frame/app.js`), used by the three loading failures: the scripts of the help, roadmap and recette screens (`showDoc`) and the import of a module. It asks the address again (`fetch`, no cache) to learn the **answer**: a network error, or the service worker's `503` + `x-sog-offline` (no copy kept and no network) both read « no answer »; any other status is given as it is.
- **The cause is said**: no answer from a page that comes from a local address (`localhost`, `127.0.0.1`, `[::1]`) or while the launcher is known stopped → « The launcher of this computer no longer answers: restart lancer.cmd. The « roadmap » screen will load by itself when it is back. » ; no answer while the device is offline → the network message ; anything else → the former message with the exact error.
- **The card is the page's** (`data-loadfail="launcher|offline|error"`, `role="alert"`), no longer a floating note that left after twelve seconds over an empty page. Behind **« Details »**: screen, requested address, answer, error, launcher state, page, network state, time (no key, no path of the user's files); **« Copy the diagnostic »** copies them; **« Retry »**.
- **It loads by itself**: every five seconds while the card is on screen and the address unchanged, and at the event `frame-launcher` (`up`), the card asks the address again and routes again when it answers. A failed module import is remembered by the browser for that address until a reload: the module is asked again under a new address (`?retry=<time>`).
- **Points 3 and 4 of the file**: (3) the status chip already says « launcher stopped » as soon as a launcher that was known stops answering (SOG-0208, `frame-launcher`, A132/A138); a page opened while the launcher was already stopped does not know one, hence the card above. (4) `help/roadmap.js`, `help/roadmap.json`, `help/recette.js`, `help/recette.json` and `help/help.js` **are** in the service worker's list (`frame/sw.js`, line 33): a worker installed since the roadmap exists keeps them; the stopped launcher met a worker or a copy older than that.
- Noreg A158 (never visited screen cut, card, details, copy, no floating note, loaded by itself; the same for a module), red before.

## 12 November 2026 — SOG-0235 on the PHONE (published site, no launcher, GitLab): what was examined, what the diagnostic now says

The user: « defa disparue sur TÉLÉPHONE, via pages.github ». The data repository does carry DEFA (the ergonomist read it: `airline/index.json`, `airline/defa/settings.json`, `airline/defa/fleet.json` tracked, on `origin/main`); the published site serves the code with 160881cb7. The phone path — GitLab provider with a project token, no launcher, background service — had never been replayed. Examined, in his order:
1. **Is the tree read in full?** The GitLab transport reads `repository/tree` 100 entries at a time by keyset pagination, following the `Link: rel="next"` (on the instance's own API only). Bench A38 now reads **a tree of 10 444 files, as large as his (10 441 on 12 November), in 105 pages** and finds `airline/defa/settings.json`, `airline/defa/fleet.json` and `airline/index.json`: nothing is cut by the frame's reading. What the real GitLab API does beyond that (a limit on the number of entries of a recursive tree, a rate limit answered with 429 in the middle of the pages) is **not provable from here**: a page that fails makes the whole read fail (the device keeps its older tree, and the failure is in the diagnostic's `failures`).
2. **What a pilot's project token sees of `airline/`**: GitLab project tokens have no path scope: a token that reads the repository reads `airline/`. Not provable here either; the diagnostic says what the device actually got.
3. **The kept index on a device that did not reload**: the defect fixed by 160881cb7 (a document older than the tree is read again) lives in the page's code: a phone whose page still ran the previous code (the update reaches a page at its reload) kept serving the old index. A155 holds the chain for the right data.
4. **A155 replayed without the launcher**: the transport bench A38 plays the GitLab provider with no launcher and a paginated tree (above); A155 plays the screens on the exact data.
- **New in the diagnostic** (« Copy the diagnostic », Settings › About, from the phone): `treeRead` (the last read of the tree: commit, pages, entries, files, time) and `airlines` — the index in the kept tree and in the kept document (revisions, pending write, **stale** = the copy is older than the tree), the codes it cites, and, for each, whether its `settings.json` and `fleet.json` are in the tree; never a content. With it a phone that loses DEFA says in one reading whether the tree lacks the files, the index lacks the code, the kept copy is older than the tree, or the tree was read in part.
- Noreg A38 (large tree), A155 (the diagnostic's airlines block).

## 12 November 2026 — SOG-0279, survey and contract: what is written, what triggers a commit, the cadence (no code yet)

The user: « on n'écrit pas 10 commits. un seul, toutes les 5 mn. ou sur demande de synchro. on n'écrit que les modifications (flotte, base, etc.). pourquoi aller écrire le FPL ? ou le statut de la page en affichage ? Ou même, les settings d'affichage ». His answer on Q-0035: **the current flight stays synchronisable, but only on a gesture (« Send this flight to my devices ») and in the grouped send; never at each touch-up again.**

**1. What is written, by whom, how often** (read in the code and in the data repository, 9 to 12 November: 527 commits, 340 of them `pilot/RBR/current_flight.json`, 335 on 10 November alone)

| document | content | writer | rhythm | today |
|---|---|---|---|---|
| `pilot/<tri>/current_flight.json` | the flight (route, level, aircraft, quote, winds, derived sections, progress): **data of the work in progress** | Fuel (`saveFlight`: 35 call sites, 300 ms debounce, merged by `FUEL_FIELDS`), Map (the real position, `quiet`, every 10 s while flying), Report (resets `started` / `progress` when the report of a flight is saved) | every touch-up of route, level, aircraft, quote, date, mission; position every 10 s | synced, one commit per quiet 2 s |
| `pilot/<tri>/fuel.json` | quote settings (`taxiMin`, `reserveMin`, `contingencyPct`, `isaDev`, `goal`, `entries`) **and display settings** (`displayAlt`, `displayDist`, `displaySpeed`, `displayUnit`, `wxRadiusNm`) | Fuel (`saveSettings`, 10 call sites, deferred) | a setting changed | synced, one commit per quiet 2 s |
| `pilot/<tri>/site_log.json`, `pilot/<tri>/hello.json` | the pilot's site log; the hello module's test record | Website, Hello | on use | synced |
| `pilot/<tri>/airline/perso/settings.json`, `fleet.json` | the pilot's personal airline | Settings › Company, Aircraft | a gesture | synced (rare) |
| `pilot/handoff.json` | the hand-over between Report and Flight log | Report, Flight log | a gesture | `cache` policy: never sent |
| `airline/<code>/…`, `airline/index.json` | the airlines and their fleets | Settings, Aircraft | a gesture | synced (rare) |
| `missions/…`, `cr/reports/…` | missions, reports | Missions, Report | a gesture | synced |
| `cache/<module>/…` (Fuel `ui.json`, `last_aircraft.json`, `last_ofp.json`, `route_alts.json`; the caches of Map, Weather, Data, Report, Flight log) | screen state, last choices, proposals | the modules | any | **`cache` policy: on the device, never sent** (already right) |
| `device/*.json` (level, design, layout, help, roadmap, recette, airline choice…) | the device's own choices | the frame | a gesture | device only (already right) |

**2. What triggers a commit and a send today**
- **Page side**: every `put` stores the write in the device's pending queue at once (IndexedDB: durable). The launcher transport is declared `quick: true`: `soon()` then runs a pass `{ reason: 'write' }` **2 seconds after the last write** (`guard.soon`), which posts the pending writes in one `__setup/batch` call.
- **Launcher side**: `__setup/batch` writes the files into `data/` **and commits them** (« RBR : n fichier(s) — paths »): **one commit per batch, i.e. one per quiet 2 seconds of typing**, hence the hundreds of commits of 10 November.
- **The exchange with the remote repository** (pull, merge, push: `__setup/sync`) is separate and slow: every 10 minutes in the background (`EVERY`), on « Synchronize » (a gesture), at start and when the network returns. It is not what multiplies the commits.
- The launcher's own jobs commit their outputs separately (« Procédures LFRS lues… »): not touched here.

**3. Contract proposed** (decided by the user: Q-0035 and his words above)
- **Three classes of document**, by path, **in the frame** (no change in the declarations of the modules: one table in `frame_data.js`):
  1. **Data** (`airline/`, `missions/`, `cr/reports/`, `pilot/<tri>/` except the two below, `sia/`…): written locally at once; sent **grouped**.
  2. **Held** (`pilot/<tri>/current_flight.json`): written locally at once (every module sees it at once: the pending copy is served first), **never sent by the automatic send**; sent by its own gesture « Send this flight to my devices » (`FrameData.sendNow(path)`) and by « Synchronize ».
  3. **Device** (`cache/…`, `device/…`, and the **display settings** moved out of `fuel.json`): never sent (the `cache` policy that exists).
- **Cadence of the grouped send**: the timer starts at the **first** pending change (no longer reset by each write) and fires **five minutes at most** later; it also fires on « Synchronize », when the page is hidden or closed (`visibilitychange` to hidden, `pagehide`: a best-effort send, the queue being durable nothing is lost if it does not leave) and at the next opening. **One commit for everything that changed.** The 2-second `soon()` goes. The pull still runs every ten minutes; a gesture still pulls and pushes at once.
- **Migration without loss**: `displayAlt`, `displayDist`, `displaySpeed`, `displayUnit` and `wxRadiusNm` move from `pilot/<tri>/fuel.json` to `cache/fuel/display.json`: at its first read the device copies the values it finds in `fuel.json` when the device document is absent; Fuel then no longer writes them to `fuel.json`; the keys already in the repository are left and disappear at the next write of `fuel.json` (which is then smaller). No value is lost, none is invented. (Fuel's side: Features SOG, one declaration and the order of reading.)
- **The held flight, three behaviours** (the user chose the gesture; the other two are one table entry each): (a) **gesture only** (chosen); (b) automatic with the grouped send, every five minutes; (c) never (device only).
- **What it costs**: the file in `data/` is up to five minutes older than the device's copy (nothing else reads `data/pilot/<tri>/current_flight.json` from the disk in the suite: no launcher job, no V2 page); a phone sees the flight only after the gesture; a crash loses nothing (the queue is on the device).
- **Order of work** (not started): (1) the table, the grouped timer and the held class in `frame_data.js`, with the test bench and a noreg case (ten writes in a minute: no commit, then one on the timer or on the gesture); (2) `sendNow` and the Fuel gesture (Features SOG); (3) the migration of the display settings (Fuel); (4) the guard of SOG-0136 (the revisions this browser pushed), still useful afterwards.
- **The launcher between the pull and the send** (SOG-0136, point 4): when the launcher commits into the local repository between the page's pull and its send (a procedures job, 14 s before in the 11 November case), `T.commit` refuses (« the branch moved »), the page pulls again and pushes again: the existing loop. It must not make a conflict on a file the launcher did not touch (the remote revision equals the base): the case will be written with the SOG-0136 lot.

## 12 November 2026 — the left bar in three steps (SOG-0274)

The user, seeing the mock-up of the Data screen: « prévoir de réduire la barre de gauche (conserver les icônes uniquement) comme premier niveau de rétrécissement. puis bascule en mode téléphone. »
- **Three steps by the width of the window**: (1) **from 1100 px**: the whole bar, icon and label (210 px, as before); (2) **761 to 1099 px**: a **rail of icons only, 56 px**: the active screen stays marked (the accent background), the label is the **tooltip** (`title`) and the **accessible name** (the text is hidden for the eyes with a clip, not removed), the separators are kept, « Old pages (V2) » is reduced to its icon; (3) **760 px and less**: the phone mode of today (the bar at the bottom).
- **Why 1100 px**: with the whole bar the content has `width − 210 − 32` px (857 px at 1099 px) and a two-column screen (the map and the card of the Data screen, two columns of about 420 px) has no more useful width; with the rail it has 1011 px. Placed on the real screens at 1099 and 1024 px (captures `A159_*_1024_*`): Pilot and Maintenance, no horizontal scroll.
- **The window wider than tall and under 1024 px** is a phone turned (`html.f-land`, SOG-0090-era rule of the landscape rail of the tabs): its own rail (the five tabs), unchanged; the new rail concerns the desktop windows of 1024 to 1099 px and the narrow tall ones (761 to 1023 px, portrait). Said so that nobody looks for the 56 px rail at 900 × 700.
- **Material keeps its own rail** (88 px, the label under the icon: its grammar already is a rail on a screen); the three steps are the other designs'. Noted: the choice is the design's, the phone mode is the same.
- **What the Data screen's session needs to know** (Settings redoes it locally): the markup of the bar entries is `<a … title="label"><svg class="f-icon">…</svg><span class="f-nav-lab">label</span></a>`; the rail sets `--f-nav-w: 56px` on `:root` between **761 and 1099 px** (`@media (min-width: 761px) and (max-width: 1099px)`) and the page grid reads `var(--f-nav-w, 210px)`; nothing else is posed on the frame. A screen of two columns should use **container** queries on its own width (`@container`) rather than window queries, so that it follows the rail by itself.
- No button to force the rail in this batch (the ergonomist: « à voir ensuite »).
- Noreg A159 (Pilot and Maintenance; 1280: 210 px with labels; 1099, 1024, 900 × 1200, 761 × 1200: 56 px, label hidden but in the tooltip and the text, icons in one column, one entry marked, V2 last with its separator; 760: phone mode; no horizontal scroll; the five designs, Material its own 88 px); captures `A159_<app>_1280_<design>_delivered.png`, `A159_<app>_1024_<design>_delivered.png`.

## 12 November 2026 — SOG-0279 (1): the grouped send, the held flight, what the chip says (the ergonomist's GO)

Done as the contract above says, in the data layer:
- **Grouped send** (`frame/store/frame_data.js`): the 2-second `soon()` (one commit per quiet moment of typing) is replaced by a timer started at the **first** change that waits and **not re-armed** by the following ones (`guard.group`, five minutes); it fires `sync({ reason: 'write' })`, which sends everything that changed in **one** commit; it goes out as soon as nothing ordinary waits any more. The page also sends it when it is **hidden or closed** (`visibilitychange`, `pagehide`: best effort, the queue is durable). Only the launcher transport (`quick`) arms it; the background pass every ten minutes is unchanged.
- **Three classes by path** (`isHeld`): data (grouped), **held** (`pilot/<tri>/current_flight.json`: written at once and served first to the modules, **never** sent by the grouped send nor by the background pass), device (`cache` policy, `device/`: never sent). A held document leaves with `FrameData.sendNow(paths)` (« Send this flight to my devices », Features SOG) and with « Synchronize » (reason `manual`).
- **`FrameData.sendPending()`**: sends everything that waits (the held flight apart) and returns when the pass is over, never an exception. **Where it is posed, before a launcher job** (point (a) of the ergonomist): the launcher client (`frame/lib/launcher.js`) takes an option `before`, called and awaited at the start of `job()`; the frame gives it `() => FD.sendPending()` when it builds the client (`launcherClient()` in `app.js`): every job of every module and screen (build, update, publish, imports, any `regen` verb) starts after what waited has left; a send that fails does not block the job (it starts with what `data/` holds). Bench A29 (+2: `before` is called first, a failing `before` does not block).
- **The status chip says it** (`syncState` in `app.js`): « 3 changes to send · in 4 min » (« in a moment » under a minute), redrawn every fifteen seconds while the timer is armed (written only when the text changes); the tooltip adds « Current flight: on this device (sent by “Send this flight”) » when a flight is held. A click is « Synchronize »: everything leaves at once, the held flight too (it is a gesture). `status()` gains `held` (the flight kept) and `nextSendAt` (the instant of the grouped send); `pending` counts what leaves with the group; `queue` rows carry `held`.
- **Noreg**: the bench of the data layer (+1 scenario: ten writes in a moment → no commit, the status says ten waiting and one held with the time, then **one** commit for the ten, the flight not in it, `sendNow` sends the flight in one more commit, `sendPending()` sends what waits at once; the five scenarios that wrote the current flight now ask for its gesture), A160 (the chip, the tooltip, no commit while the writes pile up, the click sends everything in one commit).
- **Still to do** (the contract's order): (2) `sendNow` and the Fuel gesture « Send this flight to my devices » (Features SOG), (3) the migration of the display settings out of `fuel.json`, (4) the guard of SOG-0136 (the revisions this browser pushed).

## 12 November 2026 — Company: the « Registry » entry (Features SOG)

The register screen of the missions is on origin/v3 (`#missions?view=registry`, the module reads `ctx.query`). The Company application carries an entry « Registre / Registry / Register / Registro » (`query: 'view=registry'`, the same module as « Missions ») and, on a phone, a view of the Missions tab (as « Fiches » is a view of Pilot's Prepare tab). Two entries of one module are told apart by the view of the address: only one is marked (`menuView`, `data-view`); a module with a single entry still needs no view. Noreg A161.

## 12 November 2026 — « phone turned » is a phone's HEIGHT, not only a width under 1024 px (SOG-0274, the ergonomist's decision)

The ergonomist: with `f-land` taking every window wider than high under 1024 px, the new icon rail only lived between 1024 and 1099 px for a touch window, and the user's request (« réduire la barre de gauche comme premier niveau de rétrécissement, PUIS bascule en mode téléphone ») was not served. New rule (`landNow` in `app.js`, the same in `index.html` before the first paint): `f-land` = wider than high **and** under 1024 px **and no higher than 500 px** (and no precise pointer that hovers, and a screen orientation that is not portrait, as before). So: **900 × 700 → the 56 px icon rail** and the content in full width; **844 × 390 → the phone turned** (its own rail of tabs, unchanged: A14); **760 × 900 → the phone mode** (the bottom bar). What it moves: `f-land` is read by the landscape rail of the tabs and the sheet column (`frame.css`, `design/primitives.css`), `deskNow` (`f-desk`: the computer's layout is `innerWidth > 760 && !land`, so a touch window of 761 to 1023 px that is higher than 500 px now takes the computer's layout and Aqua's texture instead of the phone's rail), and the popover of the tabs (`app.js`, the landscape branch). A mouse never had `f-land` (a computer's window keeps the left bar), unchanged. Noreg A162; A14, A42 and the landscape cases of the Map unchanged and green.

## 12 November 2026 — SOG-0277: tokens that expire (GitLab only, first batch)

The user: « on envoie un token pour les utilisateurs, et pour soi-même. penser à le renouveler. avoir une alerte ». The suite never keeps a token, so the alert rests on the DATE the provider gives, never on the token.
- **What GitLab gives** (read in its documentation, 12 Nov): `expires_at` (YYYY-MM-DD) at the creation and in the list of a project access token, and in `GET /personal_access_tokens/self` for the token that calls (what `whoami()` already reads). A token stops at 00:00 UTC of its date. A 401 is the same answer for an expired, a revoked and an unknown token: « expired » is said only when the known date is past; otherwise the wording stays « refused or expired ».
- **What GitHub gives**: a `github-authentication-token-expiration` header, absent from the `Access-Control-Expose-Headers` list of its CORS documentation (a page probably cannot read it), and no endpoint for the date. Not in this batch; the only sure way would be a date typed by the pilot, said « declared ».
- **Where the date lives** (`frame/lib/token_expiry.js`): the pilots' tokens screen reads the list from GitLab at each opening, nothing stored; the maintainer's chip keeps `{ soon, expired, nearest, at }` and the pilot's own token `{ expiresAt, at, toldOn }` in the device storage (`sogFrame:tokenExpiry`), read back with distrust (dates and bounded numbers only), never in the data repository (any pilot reads it) and never a name or a token. A refresh is due once a day at most: `whoami()` for the own token (also at « Test », at the saving of the access and at the join), `gitlab/tokens/count` of the launcher for the pilots' tokens (it already holds the administrator's token; the answer is numbers and one date).
- **What is said**: the list, « expires on … · in 12 days », amber under 30 days, red under 7 and once expired; the Status block (`token-own`, `token-pilots-soon`, `token-pilots-expired`) and, for the own token under 30 days, one floating note a day. The pilots' lines only on the workstation. Not in this batch: GitHub, the rotation (`POST …/rotate`, which has to be tried before it is offered).
- Cases: A170 (the module), A39 (the list), A171 to A174 (the Status block, the note, the far date, the 401), I32 (the launcher's counts).

## 12 November 2026 — SOG-0136 (4): the revisions this browser pushed, and what the diagnostic says (the ergonomist's GO)

Conflicts « the version of another device » on `pilot/RBR/current_flight.json` and `fuel.json` while the user is alone: the evidence (one author identity, conflicts at the hour of his own writes, the launcher and the page in the same repository) says the workstation fights with itself; the exact mechanism is not provable from outside the browser's store. Two guards and one instrument, so that it is settled and harmless whatever it is:
- **The revisions this browser pushed** (`notePushedRev` in `applyPushed`): the ten last blob revisions pushed for each path (200 paths at most), in `meta « pushed »`. At the pull, a « remote » version whose revision is **one of them is not another device** — it is this browser's own earlier version coming back: **the local write wins and no conflict entry is made** (`own`); the pass counts it (`ownSeen`: how many, the last path and time) so that nothing is hidden.
- **A real other device still makes a conflict, nothing is lost**: a revision this browser never pushed is foreign; the entry keeps the lost version whole as before and now carries **`lostRev`** (its revision) and **`origin: 'foreign'`** (`'unknown'` for the entries made before this memory).
- **The diagnostic says it** (« Copy the diagnostic »): `conflictList` rows gain `origin` and `lostRev`; `ownVersions` = `{ n, path, at }` — how many of its own earlier versions the browser has seen coming back and ignored. With the next occurrence the reading says whether the conflicts were the browser against itself (`ownVersions.n` grows, no entry) or someone else (`origin: foreign`).
- **The launcher committing between the pull and the send** (the 11 November case: a procedures job 14 s before the page's send): `T.commit` refuses (« the branch moved »), the page pulls again and pushes again; the bench plays it with an unrelated file committed in between: **no conflict on a file nobody touched**.
- Bench (the data layer, +1 scenario, 5 checks): its own earlier version coming back (no conflict, the local write leaves), the diagnostic's count, a foreign version (one conflict, the lost version whole), its revision and origin in the diagnostic, an unrelated commit between pull and send. Red before (4 of the 5), green after.

## 12 November 2026 — SOG-0279 (2): `adapter.sendNow` for the module's gesture

`FrameData.sendNow(paths)` existed in the data layer but the adapter a module receives (`ctx.data`) did not expose it, so Fuel could not put « Send this flight to my devices ». The adapter now has `sendNow(paths)`: **bounded to the module's declared writes** (a path outside them is refused with the same error as a `put`: « may not write … (not in its declared writes) »); for Fuel: `pilot/<tri>/current_flight.json`. It sends the held document(s) at once, together with whatever else waits, in one commit. Bench (+1 scenario): the flight stays on the device through a module pass, `adapter.sendNow(path)` sends it, a path outside the declared writes is refused.

## 12 November 2026 — SOG-0266: one Open-Meteo call at a time, a pause after a 429 (`frame/lib/weather_store.js`)

BUGS SOG's reading of the user's launcher log: fourteen timeouts then six HTTP 429 from the relay to Open-Meteo. Cause: the reads are grouped, but several askers leave together when a route changes (Fuel up to 24 places, the cut of the route, the Weather grid up to 48 places); `spend()` bounds the **weight** per minute and per day, never the **concurrency**, and nothing spaced the retries after a 429.
- **One call at a time** (`omCall`): every Open-Meteo request of the page (the forecasts and the run's `meta.json`) goes through one chain; the next leaves when the previous has answered or failed. A timeout is a failure of the queue like another: the next one goes after it, **not in parallel**.
- **A 429 pauses the queue** — one minute, or what the server's `Retry-After` says (ten minutes at most; `call` now rends `retryAfter` on the marked error). During the pause **no call leaves**: an asker gets at once an error **429 marked `paused`** (with `wait`, the seconds left) and no weight is spent (the check is made before `spend()`); the readers already say a 429 (« limit reached », `status === 429`) and serve their reserve — the cells already kept —, never a retry.
- Bench A25 (+5 checks): four askers at once → one call in flight, all served; a 429 → one call left; during the pause no call, `paused`, nothing spent; a minute later the queue goes on; a `Retry-After` of 120 s keeps the pause past 61 s and ends it after. Red before (four in flight, no pause).

## 12 November 2026 — SOG-0278 / SOG-0249: every V2 page is in « Old pages (V2) » (the V3 part of « V3 by default »)

The user: « on bascule en v3 par défaut. les pages v2 sont toutes accessibles de la v3. » The survey (the V2 pages tracked by git against `frame/legacy.js`, K208 compares them every time):
- **Missing before**: the **fuel performance parser** (`FuelDashboard/index.html`, the « Fuel Phase Monitor » kept at the root: SOG-0249, put in the Fuel group), the **V2 help** (`apps/aide/aide.html`, in Maintenance), the original of the pelican-site check (`apps/outils/pelicandromes/original.html`, in its group), and the **thirty pages of the fifteen mission families** of the V2 report core (`apps/cr/<FAMILY>/…_cr.html` and `…_reporting.html`; FIRE was already in Missions): a new group « Reports by mission family ».
- **Not pages**: `apps/sia/*.html` are address stubs (« Page déplacée », a redirect to `apps/cpco/`): not listed, said so in the case.
- **K208** (static): every `apps/**/*.html` page and `FuelDashboard/index.html` is listed (a stub apart) and every listed page exists; red before (the thirty family pages and the monitor missing).
- **What is not done here, and who owns it** (the file's other points): (1) the root of the published site and the page the launcher opens: the launcher already opens `/frame/`; the published root is `tools/build_pages.py --start frame/index.html` in the publication (the ergonomist's); (3) a link **back to the V3 on the V2 pages**: the V2 navigation is `shared/repository_nav.js` (BUGS SOG's shared layer, not the frame's): a one-line entry « V3 » there serves every V2 page at once; (4) README / install notes saying « V3 »: documents of the ergonomist's release. (5) Nothing is removed from V2.

## 13 November 2026 — the root of the published site sends to the V3 application (SOG-0278, Q-0039)

The user: « La racine renvoie vers /v3/ ; la V3 garde son adresse ; les pages V2 gardent les leurs et restent ouvertes depuis « Anciennes pages (V2) » ». Two facts found while preparing it: the root is the V2 home (the `index.html` of develop) and `/v3/` is the OLD menu of the v3 branch, not the application (which is `/v3/frame/`). The ergonomist's decision: the narrowest form — the root goes straight to `v3/frame/`, `/v3/` is not touched (the user can ask for it later).
- **How**: `tools/build_pages.py --root-only _site --start v3/frame/` writes only the root `index.html` (see SPEC § 3.7), refuses a start that is not a plain relative folder of the built site, erases nothing. `pages.yml` gains ONE step after the two builds (the V2 build empties its folder, so it cannot run earlier); triggers, permissions and the other steps are unchanged.
- **Effects**: the V2 pages and their deep links, `/manifest.webmanifest`, `/sw.js`, `/assets`, `/v3/…` are untouched. The root service worker is network-first with no precache and the installed V2 app starts on `apps/pilot/mes_missions.html`, never on the root: nothing to purge; Pages keeps pages about ten minutes. The installed V3 app (`/v3/frame/`) is intact.
- Noreg K231 (static: a site built in a temporary folder, only the root file changes, the V2 deep page and `/v3/` are byte for byte the same, refusals write nothing, the workflow differs by one step; red before).

## 14 November 2026 — a request limit (429) is waited, said and resumed; the tree is read at a steady pace (SOG-0337)
The user, on his phone: « gitlab 429 sur téléphone. pas de message d'erreur… on réduit donc au minimum. c'est bloquant ». The cause, read in the code: `tree()` read the WHOLE tree again whenever the head moved (10 448 files = 105 pages of 100, back to back); a 429 was recognised nowhere (the screen explained 401, 403, 404; `Retry-After` was not read); the loop threw at the first refusal and started again from page 1 at the next pass — never finished under a limit of fewer than 105 a minute — and `liveTree` swallowed the error: hence the silence. Decisions (T1): (1) **recognised** in the common base (`transport_git.js`, `caller`): a 429, or GitHub's 403 with an empty quota, is `err.rateLimited` with `retryAfter` (the `Retry-After` header, a number or a date, else the reset instant) — `null` when the page cannot read the header (CORS: GitLab exposes `Link`, not necessarily `Retry-After`). (2) **waited and resumed** (`guard`): the transport waits (`Retry-After` when readable, else 60 s doubled each time, between 5 and 300 s) and resumes the SAME call, three times at most before it raises; a response the browser cannot read in the middle of a tree already started (a 429 without a CORS header reads as « network ») is treated the same way, once pages were read. (3) **The tree read resumes** at its page for the same head (`partial`, the « next » link kept) instead of starting from zero; one read at a time per head (concurrent demands share it); and the state (guard, tree read, resume point) is **shared by all the transports of the same repository and token** — the page makes a new transport at each reading of the device's settings, and the wait of one is the wait of all. (4) **Paced**: a pause of 600 ms between two pages of the tree and 80 requests a minute at most (a sliding window) — under the 100 a minute of the free offers. (5) **Said**: the state (`status().rateLimit`: who, seconds left) shows « GitLab limite les requêtes : reprise dans {n} s » in the sync button, its tooltip and the data line of the state block, in the four languages, counting down each second while it lasts (`http429` explains a limit that outlasts the retries); the diagnostic carries the waits, the seconds, the last status, whether `Retry-After` was readable, the quota left and the pace kept, and the tree read says the page it resumed at (`resumedAt`). Noreg A38 (bench: 429 at page 4 waited and resumed, pages 1 to 3 never read again, default wait doubled, a limit that lasts keeps the partial tree and the next read resumes, a cut mid-read waited, a 401 never waited, the pause between pages, the window) and A198 (the frame: the sentence in the four languages counting down, the read resumed, the diagnostic). T2 (reading only what changed between two heads) follows.

## 14 November 2026 — the sentence of the limit is said where one is (SOG-0337, touch-up of T1)
The ergonomist, on the capture of A198 at 390: the sync button is not in the top bar of a phone, so « GitLab limite les requêtes : reprise dans n s » was on no screen one looks at, and Fuel kept saying « les commandes reviennent dans quelques secondes » while the wait is 60 s or more. Decision: while the data layer waits for a limit, the sentence is on **every screen at every width**: a **band under the header** (`#fLimit`, fixed, out of the flow so nothing moves; the warning colour; counting down each second; gone when the wait ends) and **one floating note per wait**; the module's own first-synchronisation line is not touched (Fuel's `waitFlight` can now be shorter or point to the band — Features SOG's file). Noreg A198 (the band right under the header, full width, the note, the band gone at the end).

## 14 November 2026 — T2: with a tree already known, only what changed is read (SOG-0337)
The ergonomist's decision (not « unknown fingerprints » in the core of the layer, not a per-file call): after a **comparison** of the old and the new head (`GET /repository/compare?from&to&straight=true`: the paths touched), list **without recursion the one folder of each added or modified file** (`GET /repository/tree?path=<folder>`: the blob fingerprints); deleted and renamed files are removed by their path; **the kept tree stays complete** (same as a whole read: the bench compares the two). The frame hands the transport the tree it keeps (`knownOf(remote)` at the three places that read it: first read, moment's read, `pull`); a transport that does not know it ignores the argument. **Fall back to the whole tree (paced, resumable)** when the comparison is refused (the old head is gone: rewritten history), truncated (`compare_timeout`), touches more than 100 files, when listing the folders would cost more than 12 requests (the cost of a folder: its known entries, 100 a page — a file changed in a folder of 1 500 is 16 pages, so the whole tree), or when a listing does not show a file the comparison says changed. Criterion: twenty files changed in five folders at most = eight requests at most (here: 1 + the folders). The diagnostic says it (`treeRead.incremental`, `from`, `changed`, `dirs`, `requests`). Noreg A38 (bench: modified, added, deleted, renamed give the same tree as a whole read in three requests; the five fall-backs; one file added in a tree of 1 500 = two requests) and A201 (the frame: the second synchronisation is a comparison and one folder, no recursive listing).

## 14 November 2026 — the band of the limit pushes the view down, it never covers it (SOG-0337)
On the capture of A198 the band covered the first row of buttons of the view. The band stays fixed under the header (it is still on every screen at every width), but `html.f-limited` pushes `.f-view` down by the band's height (`--f-limit-h`, set from its real height: one or two lines depending on the language and the width) and takes it back when the wait ends. Noreg A198 (the view starts below the band, the first row is not covered; the class and the variable are gone at the end).

## 14 November 2026 — the state block names the data repository (SOG-0235)
The user's computer, on the published site, was set to another repository (an old GitHub one) than his phone, and nothing said so: the block said « Échange : GitHub », and « Échange : cet appareil » for a GitLab device (no label for the transport `gitlab`). It now says **the provider and the project**: « Échange : GitHub · acme/data », « Échange : GitLab · grp/data », with the host in front for a self-hosted GitLab (`git.example.test/grp/data`) — never the token. Noreg A203 (the three forms in the four languages, no secret on the screen).

## 14 November 2026 — a module changes of view, the rail follows: `ctx.view` (SOG-0338)
The user, on his phone: « un clic sur « registre » ne met pas à jour le rail gauche. on reste sur mission ». Missions and Registre are two entries of the Company rail for ONE module (`#missions` and `#missions?view=registry`); the page's « Registre » button opened the Registry inside the module without telling the frame, so the address stayed `#missions` and the rail kept « Missions ». Decision: a module that changes of view without changing of page says it by **`ctx.view(name | '')`** (the frame: `setModuleView`): the address becomes `#module?view=name` (a `pushState`, no `hashchange`, so the module stays mounted and the browser's back button returns to the previous screen) and `renderMenu` marks the matching entry — what a click in the rail does. Without effect when that module is not the one shown. The Missions module calls it when it opens (`regopen`) and leaves (`regback`) the Registry (a two-line change in `modules/missions/module.js`, Features SOG's file). Noreg A204 (the rail marks « Registre » after the page's button and « Missions » after the way back; red before; 20 Missions › Registre cases unchanged).

## 14 November 2026 — the launcher's state files: a lock, a temporary of its own, a replacement tried again (SOG-0339)
The user's launcher log: `PermissionError: [WinError 32] The process cannot access the file because it is being used by another process` in `_lnmperf` → `_write_json` → `os.replace` on `tools/.lnmperf.json`, an exception nobody caught: the request fell. Windows refuses a replacement while another process (an antivirus, a reader) holds the file for a fraction of a second, and two requests writing the same state file shared the same `.tmp`. Decisions: `_write_json` takes **a lock per file**, writes **a temporary of its own** (pid and thread in its name), tries `os.replace` **again after 0.05, 0.2 and 0.5 s** when the refusal is « busy » (`PermissionError`, WinError 5, 32, 33), removes the temporary and raises **`OSError`** when it never works (the callers that write secrets and sites already say it); the Little Navmap folder and file routes answer a **readable 503** (« Écriture impossible (fichier occupé ?) … Réessayez dans un instant ») instead of raising; any other error is raised at once, never retried. Not diagnosed, only noted: « [sortant] échec relais : aviationweather.gov/api/data/metar : TimeoutError » (a later try, or the relay's limit?). Noreg K269 (retry then success, spaced tries, never accepted = OSError and no temporary, another error not retried, four threads on one file).

## 14 November 2026 — the frame draws at once with the last known state of the launcher (SOG-0133)
Réglages measured it: `boot()` awaited `launcher.detect()` (GET `/__setup/status`) before routing — with a launcher that answers in 2 s (a relay, a phone) nothing was drawn for 2 s whatever the screen (2.3 s to the first element when only `status` is slow, 4.1 s when every route is). Decision: the **last known answer is kept on the device** (`localStorage` `sog.launcher.seen`: the detection object, or « none », only over http) and **used at once**; the detection (`detectP`) finishes **behind** and, once the first `loadDevice()` is done, only a **difference** (another launcher, stopped, another wiring) sets `launcherHere` again and rebinds the transport (`loadDevice`, `readVersion`, `paintStatus`, `paintStale`). The code stamp the launcher serves (`app`) is **never taken from the past**: the « Old version » cartouche (SOG-0168) rests on the live detection only. A start with nothing known waits for the detection **600 ms at most**, then goes on and the detection finishes behind. Noreg A205 (a launcher answering in 2 s: first start under 1.8 s, second under 1 s, the detection still runs, the answer is kept; red before: 2 251 ms; A118, A122, A138, A141 unchanged).

## 14 November 2026 — the common rule for the points of a map (SOG-0343)
The user, on his phone: « il faut avoir de tout petits doigts pour viser les points météo déjà téléchargés. Ça génère des accès parasites… évaluer la taille d'un doigt, ou la sensibilité d'une souris. Ça peut être mis en settings ». The ergonomist's objection and counter-proposal, taken: the size of a finger is **not a preference, it is a fact the device declares** (a coarse or a fine pointer), so **one rule, not one more setting**, in `frame/lib/hit_target.js` (INTEGRATION § 17): a coarse pointer takes a point of a map in **22 px** (a 44 px target), a mouse in **8 px**; between several points in the radius the **nearest to the press** wins (the first at a tie); a press that takes **nothing** gives `null` and launches **no reading** (no more parasitic access). The module is pure (`radiusFor`, `pick`, `crowded`); the Weather screen applies it first (`modules/atmosphere/screen_map.js`, BUGS SOG's file for this card: `mapTap` took every press), any map after. Noreg A207 (22 / 8 px, the nearest, the tie, the void, bad inputs, the device's pointer by the media query).

## 14 November 2026 — a file read waits patiently for a limit and an abandon cancels it (SOG-0349)
The user, on his phone: the map around the flight ended with 0 data on gitlab.com. The survey (a)(b)(c): a file already read is kept by its fingerprint; but after the three retries of a 429 the read rejected and `read()` turned the error into **null — exactly like an absent file** (aerodb then draws no zone), and aerodb's 10 s bound called `abandon`, which only forgot the shared promise: **the request stayed in the pace queue and counted in the 80 a minute**, then the next question asked again, behind it. Decisions: (1) a file read is **patient** (`opts.patient`): a limit makes it wait (said by the band « GitLab limite les requêtes : reprise dans n s »), never return « absent », however long it lasts (the tree and the commits keep their three retries); (2) a file read is **abandonable** (`opts.signal`, an `AbortController` per read in `fetchOne`): `abandon(path)` **cancels** it — in the pace queue (it takes neither a place nor a share of the cadence) or in the wait of a 429 (the wait ends, the band goes) or in flight (`fetch` aborted; the error `aborted` is not a read error); (3) the next question after an abandon starts one clean read (the shared promise is still one per path). Not done (AeroDB's file, to be said): the 10 s bound of `aerodb.js` still cuts a queue that the 80 a minute makes longer — a bound that waits for the queue, or a priority for what is on screen. Noreg A38 (bench: the same limit without patience raises, with patience is waited to the end, an abandon during the wait ends it at once, an aborted request in the cadence queue takes no place) and A210 (the frame: the read waits, the band says so, the abandon ends the wait and nothing is asked again).

## 14 November 2026 — correction of SOG-0349: no more abandon, shared reads, « unreadable » ≠ « absent », priority to the screen
The ergonomist's decision, replacing the first fix of the same day (an abandon that cancelled): a module's bound must neither cut nor wait without end. (1) **One read per path** (already one promise): `abandon` **no longer cancels nor restarts** — it only counts that one asker stopped waiting; the read goes on, arrives later, is kept by its fingerprint and `changed` tells the screen to repaint; only a request that nobody waits for **and has not left yet** may leave the queue (it takes neither a place nor a share of the cadence). (2) A failure is **not « absent »**: the frame keeps the read **patient** (a 429 is waited and retried by the frame, the band says so) and a module that cannot block asks `read(path, { detail: true })`: after 1.5 s it gets `{ unreadable: true, why: 'limit' | 'queued' | 'offline' | 'error', retryIn? }` (« illisible, reprise dans n s »), `null` stays an absent file for whoever does not ask for the detail; `readState(path)` tells a read in flight (INTEGRATION § 4). (3) **Priority**: the guard's queue serves the highest priority first — the head and the commits (3), the files asked for (2, **the last asked first**: the screen in view), the default (1), the background tree and its comparisons (0) — and a 429 **pauses every request** (nobody hits during the pause, the pause is the host's). (4) The band of SOG-0337 serves the waits of file reads too (the pause is the guard's). AeroDB adapts to the contract in its own commit (`aerodb.js` is not touched here). Noreg A38 (bench: priority order head → last read → first read → tree; patient reads; an asker who withdraws), A210 (the frame: one request per path, `detail` says « limit, retry in n s », abandon removes and restarts nothing, the file arrives later, `watch` is told, kept).

## 14 November 2026 — a cap in bytes on every file read from the repository (Sécurisation, class of defect)
Sécurisation: no cap on a file read of `frame/store` (GitHub / GitLab transports, `FrameData.read`): any pilot can commit a huge file, and since the shared patient read (3794a0024) and the end of the 10 s bound that cut it, a phone would read it to the end, in memory. Decision: **`G.bounded(response, max)`** in the common base — the announced size (`Content-Length`) over the cap **refuses without reading anything**; otherwise the bytes are **counted while reading** (the response is a stream: over the cap the read stops and the stream is cancelled, the memory never follows) → `err.tooBig`. The cap is the **policy's** (`READ_CAP` in `frame_data.js`: a compiled base `reference` 64 MiB, a document or the device's cache 8 MiB; a read without a given cap: 64 MiB, never unbounded; the bytes of a file such as the logo: their own `max`). Over the cap a read is **unreadable** (`why: 'error'` with `detail`, `null` without), never kept; a revision already refused is not read again (`bigRevs`); in `pull`, a tracked file over its cap is skipped, it does not break the pass. Noreg A38 (a fake repository serving 300 MB as a stream: the read stops, the stream is cancelled, at most a few MB read; the announced size refuses at once; 64 MiB by default; the bytes of a file; a file under its cap read whole).

## 14 November 2026 — SOG-0358: ONE cap for the whole frame on a file read, « trop gros » is not « absent »
Sécurisation's note, taken by the ergonomist as an audit defect, completing the cap above. (1) **ONE value for the frame**: `MAX_READ = 48 MiB` (`transport_git.js`) — more than three times the largest legitimate file of today (14.5 MB: the airspaces of a zone) — **proposed by V3 Frame, to be validated by Sécurisation**; every transport applies it, **GitHub, GitLab and the launcher** (`transport_launcher.js` goes through `FD.git.bounded` too); a module can only **lower** it for its own reads (`max`: a document 8 MiB by policy, the logo its own `max`); asking for more opens nothing above 48 MiB. (2) A refusal is **`unreadable` with the reason `toobig`** (`read(path, { detail: true })` → `{ unreadable: true, why: 'toobig' }`), **never « absent »** and never kept; a revision already refused is not read again. (3) **Counter-proof (red without the guard)**: noreg A38 — a fake repository serving 300 MB as a stream: without the cap the read would go to the end (the bench would run out of memory); with it the read stops, the stream is cancelled, at most a few MB are read; the announced size refuses without reading; a module asking for 500 MiB gets 48; a file of 15 MiB passes with its margin.

## 14 November 2026 — the cap is 32 MiB; a verdict of the repository says where it comes from (SOG-0358, SOG-0357)
(1) The ergonomist decided **32 MiB, not 48** (`MAX_READ` in `transport_git.js`, `READ_CAP.reference` in `frame_data.js`, the figures of A38): the guard protects the phone (a file read weighs far more in memory: the bytes, the UTF-16 text, the parsed JSON), and a base file that approaches 16 MiB must be **cut**, not tolerated. The alert « a file passes half of the cap » is not the frame's (it would read `data/`): the base builder (AeroDB) holds it. (2) On a device **with a launcher**, a verdict whose winner is the **repository file** (an entry of the file any pilot can write, dated a few hours in the future it would mask the workstation's verdict — Sécurisation) **carries its origin: « du téléphone »** (`data-origin`; four languages): it does not pass for a verdict given on this workstation; one given here, or read from the launcher's own file, says nothing; nothing more (the signature is the debt, the 24 h bound only prevents the year 2099). Noreg A212, A38.

## 15 November 2026 — the countdown redraws only its own text; the sync state announces only a change of nature (SOG-0359)
The user, on his phone (version 0721a0c): « La page se fait refresh s'il y a un souci de synchro avec GitLab, toutes les quelques secondes. Bloque l'utilisation des pages. » ; « La page settings clignote pendant le refresh git. Toutes les secondes, pendant une 20aine de secondes. » **Survey, proved before the fix (A213 red: `['H2','UL','H2','UL',…]` replaced in 4 s)**: (a) what runs every second during a request limit is the frame's own countdown tick (`limitTick` → `FD.status()` → `paintSync` → `paintStatus`), NOT a `frame-data-status` event (0 in 4 s); (b) the state block of the Settings screen (`data-card="status"`, `statusViews`) had the countdown « reprise dans n s » in the TEXT of its line, so its signature changed each second and its whole `innerHTML` (title and list) was rewritten — the blinking; and the sync state was announced (`emitStatus`) at each start and end of a pause and each retry, which the Settings synchronisation card (`access.js`: its `dl.innerHTML` is rewritten at each event) repainted — « toutes les quelques secondes »; (c) the sentence of the limit stays in the header button and the band (their text only is written). Decisions: the number of seconds is **its own element** in the state block (`<span data-limit-n>`, written in place; the signature of the block ignores it: `bodySig`), the block is rewritten **only when its nature changes**; **`emitStatus` announces only a change of NATURE** (in progress, limited, failed, up to date, the queue: the status minus the countdown — a limit that goes on is not a new state); a field being typed in is not touched (nothing outside the number is written). Noreg A213 (30 s of limit simulated by a 9 s pause: no node of the screen replaced outside the band, no status event, the number counts down in place). Test dates: A211/A212 now use the real day (« the day's tests » depends on it).

## 16 November 2026 — the launcher asks before sending what deletes or what is massive; the answer lives in the frame (SOG-0347)
The user decided Q-0058, first option: the launcher no longer sends by itself a pass that carries a DELETION of a tracked file or more than twenty files changed by hand (the V2 pages write into data/ through the browser and rely on the automatic send, so additions and modifications stay automatic). The launcher side (`tools/data_sync.py`) stops BEFORE the commit — nothing committed, received or sent — and gives `ask` { why, deleted, changed, totals, limit, fingerprint } in the report of the pass and in `sync-status`; the fingerprint is a hash of the listed (state, path) pairs, so an answer holds only for the list the user saw (a stale answer asks again). The build's own publication (`base_publish_sync`) and the gesture-only `sia/base` are out of the question (the build's work, not a hand change). « Put back » restores from HEAD only what HEAD has and leaves every other file where it is (never deleted); it unstages the new ones so they do not leave in this pass — they may go by the NEXT pass as plain additions, as today. The discard gesture keeps the old state in `refs/sog/avant-reprise-<date>` (a `git stash create` commit: the shared stash stack is not touched) and refuses when the repository would overwrite an untracked file. The answers come from the workstation only (`decision` and `sync-discard` are ignored / refused for a paired device and the relay; a paired device receives the figures, never the paths nor the fingerprint). In the frame the question is a modal listing the files as TEXT, the focus on « Later » (a deletion sent cannot be taken back); the texts are the frame's own four languages, never the launcher's French. Security review of the same day (three changes): the « never an untracked file overwritten » test checks every PREFIX of each path the repository adds (an untracked file named `cr/a` where the repository brings `cr/a/b.json` would be replaced by a folder, and `stash create` does not keep untracked files), and a path `data_path` refuses counts as in the way; « Put back » keeps the hand changes in `refs/sog/avant-remise-<date>` before restoring; the fingerprint adds the size and `mtime_ns` of each listed file (`lstat`; absent for a deletion), in the question and in the discard plan. A prefix whose real path is not the expected one (a link, and a Windows junction, which `islink` does not see before Python 3.12) is in the way too. The fingerprint of a background pass and that of the gesture may differ when `sia/base` or `registry/` hold changes (the gesture counts them, the background pass leaves them out): the question is asked once more, then converges. At the « Synchronise » gesture, rebuilding a whole `sia/base` zone (more than twenty files) raises the question: said in the manual. Réglages › Synchronisation may offer the same gesture through `FrameData.askState / answerAsk / discardPlan / discard`.

## 15 November 2026 — a request limit that LASTS adds a clue: the token may be shared by several devices (SOG-0360)
After the SOG-0360 survey (the transport never mistakes a quota for a refused token; the GitLab counter is the TOKEN OWNER's, and a project token is carried by one robot user, so several devices with the same token very probably share one counter — a deduction, the documentation does not say it for robots), the ergonomist decided that the classification **does not change** and that nobody provokes an expired token to prove anything: what was missing for the user is the **clue**. Decisions: (1) the guard counts the waits **of a row** (`info.streak`: +1 each time a new pause begins, back to 0 at the first successful response); `waiting()` returns it; the status says `rateLimit.lasting` from **three** (`LASTING_WAITS` in `frame_data.js`); (2) when it lasts, the band `#fLimit` and the state block (a `limit-hint` row that opens Settings › Data access) add the sentence « La limite dure : ce jeton sert peut-être à plusieurs appareils — un jeton par appareil, ou un jeton renouvelé, la lève » in four languages, a **clue** (« peut-être »), never a statement; the band carries a link (44 px) to `#settings?card=access`; the first wait says nothing of it; (3) nothing is redrawn each second (SOG-0359 kept: the band is two elements written in place, the sync state announces `lasting` as a change of nature, once); (4) the band that appears, disappears or grows pushes the view: on a browser **without scroll anchoring** (Safari on a phone: the property does not exist; or the anchoring is switched off) the scroll is adjusted by the same amount (`scrollAnchoringOff`), so what is read does not slide under the finger (A232 caught a 79 px drift when the clue appeared; the same drift existed, smaller, at each wait); where the browser anchors it is not adjusted (it would count twice). Not done: the one line of the **help of the Access card** (Settings' manual, `frame/settings/help/`, owned by the Settings session) — the sentence to put there goes to them. Noreg A245 (red before: the status never said the limit lasts), A232, A38 (streak).

- **17 Nov 2026 — an open page learns that the launcher serves another frame, not only another `app.js` (SOG-0407)**: since 3511460a7 (10 Nov, SOG-0168) a station with the launcher has no « new version » note (the service worker says nothing on the loopback: the page is the launcher's at the next load), and the cartouche « Old version · Reload » compared only the fingerprint of `frame/app.js` — measured: touching `modules/fuel/module.js`, `frame/help/recette.js`, `frame/help/roadmap.json`, `frame/lib/launcher.js`, `frame/store/frame_data.js` or `frame/settings/cards.js` leaves it unchanged, so a page left open (the recette) was silent about almost every update, and « Shift + F5 » changed nothing while the worker kept its copy. Decision: the launcher already computes the fingerprint of everything it serves to the frame (`frame_fingerprint()`, the one the worker asks at each navigation); it now puts it in the page it serves (`<meta name="sog-suite">`, added to the ETag) and in the status (`suite`); the page compares the two at opening, every minute and at the return to the foreground, and shows the same cartouche (`pageOlder()`); a tap reloads, never by itself; the fingerprints of the launcher are never taken back from the past (`readLauncherSeen` blanks `suite` as `app`). Without launcher nothing changes. A249 (red before: no cartouche when `suite` changes; 390 px too); checked end to end on the real launcher with the service worker, desktop and 390 px (a file of `modules/` touched → the cartouche in under 3 s, a tap reloads, the meta is the new one).

- **17 Nov 2026 — a job of the launcher does not wait for the pass (SOG-0400)**: measured on a real launcher with a push held 40 s (hook `pre-receive`): the choice of a route on the Map shows in 22–75 ms with or without a send (the path is IndexedDB only); « Calculer » started 38 746 ms after the click, because `before` (`FD.sendPending`) awaits the pass in progress and `sync()` hands back that pass instead of starting one. What the wait protects: that a job does not read a `data/` older than the writes of the pages (grouped send, up to 5 min). The route computation protects nothing of it (it reads `sia/base`, `proc/`, `route/`, `AircraftDB/aircraft_perf.js`, built by launcher jobs; its arguments are in the body). Decision: `before` is skipped for the `READ_ONLY` jobs of `tools/regen_jobs.py` (exactly that table, A250 compares) and bounded to 4 s for the others, the frame says when the bound is reached; the timings go to the diagnostic. **Not done, on purpose**: `sendPending` joining no pass (a batch commit while the pass fetches, merges or pushes in the same `data/` — the batch writes files and runs `git commit` under `FRAME_LOCK`, the pass runs git under `SYNC_LOCK`, two locks, one repository: `index.lock` races and a file written while a merge is open); the bound makes it unnecessary. The ergonomist's retouch: the no-wait table is the launcher's `READ_ONLY` MINUS a named list of exclusions (`READ_ONLY_EXCLUDED`: `stats/output`, which may read what a page wrote — it keeps the bounded wait); `regen_jobs.py` is untouched. A250 (table, exclusions and client bench, red before), A251 (choice with the send held, under 1 s, 390 px too), A252 (« Calculer » with the send held, the post leaves in under 1 s, 390 px too).

- **17 Nov 2026 — typing is not a reload: the device watcher is a closed list, the Signaler draft is written at a bounded pace (SOG-0409)**: measured (real launcher, 200 characters in the text field): 11 DOM mutations, one write of `device/signaler.json` and — the main cause — one `loadDevice()` per character, because `own.watch('device/', …)` (app.js) reloaded the whole device (19 IndexedDB reads, menu redraw, transport and configuration again, and the same in every other tab through the channel) for ANY document written under `device/`: 3 800 reads for 200 characters; on a phone-speed CPU (×4, 390 px) 506 ms of synchronous work and a 531 ms long task. Decision: (1) the watcher reloads the device only when a document `loadDevice` reads changed (`DEVICE_DOCS`, closed list: keys, identity, usages, level, design, live, layout; the trail has its own watcher) — a draft, a flight trail or any other `device/` document no longer does; (2) Signaler (`frame/help/signaler.js`): a key press changes the memory (`st.draft`), the two counters and the Send button (written only when they change) and asks the field height to follow once per frame; the draft is written 800 ms after the last key, at the passage to the background (`visibilitychange` hidden, `pagehide`), when the screen is mounted again (before the draft is read back) and never after a send (the pending write is cancelled). Measured after: 1 read and 1 write for 200 characters, 16 ms of synchronous work at ×4 (was 506). A253 (red before; 390 px too: fewer than 20 reads, at most 3 writes, the list not redrawn, no character lost, the draft written at the departure and found again after a reload).

- **17 Nov 2026 — the launcher keeps and builds the state of `data/`, the page says where it is (SOG-0400, « état des données du lanceur »)**: the first `GET /__setup/changes` of a cold launcher read every file of `data/` (30 to 46 s for 9 000 files, `FRAME_LOCK` held) and a fresh device (no tree) stayed blind meanwhile. Decision (the ergonomist, after the user's « un écran d'attente… j'espère qu'on peut trouver mieux »): (1) the memory of the fingerprints is kept in `data/local/frame_tree.json` (the launcher alone writes it; the page never reads it; local, never served nor synchronised) and read again at the start as an unsafe input — bounded size, shape checked, any defect a cold start (`tools/tree_memo.py`, I45); (2) the tree is built by a thread (`tree_job_start`) that does not hold `FRAME_LOCK` while it reads; a batch invalidates it (`_tree_gen`); (3) `changes` answers `building` with the progress after 1.5 s; (4) the transport waits and says (`building()`), the data layer's status carries `building` and `treeKnown`, the frame shows one line in the band of the repository limit on a device that knows a tree, and the full waiting screen only when the device knows none. Measured (9 000 files): cold 33 s with progress visible from 1.5 s; warm restart 0.02 s. Debt (the ergonomist, 17 Nov, to settle later, not in this batch): while the launcher puts `data/` in order, the block of a screen that reads the repository stays EMPTY (« My flights » on the capture) — a sentence inside the block (« waiting for the data of the workstation ») is worth more than white; it needs the reads of the screens to say « building » (`read(…, { detail: true })` has `why: 'queued' | 'limit' | 'offline'…`: a `building` cause for the modules to word). Not done: the dependent blocks are not told one by one (« en attente » stays what each module already says while its read waits: the band names the cause for all); an incremental update by the writers (a batch, a pass) instead of a rescan — the rescan is cheap when the memory is warm. A254 (band and screen, four languages, 390 px), I45 (the kept file). tools/launch.py changes: the launcher must be restarted.

- **17 Nov 2026 — the « Old version · Reload » cartouche carries its own colours (SOG-0407, the user's reserve in recette: « réapparu, mais pas en blanc sur cartouche rouge »)**: the cartouche is a `button` of the header and every design rewrites the header buttons — measured on the five designs × two tones: metro and swiss a TRANSPARENT background (white text on the page), cupertino blue text on nothing, standard and material at night a pale red under white text (contrast 2.3 and 1.7), and a font of 15–16 px instead of 11.5. Decision: `html .f-head button.f-stale` carries `#b3261e` (white on it 6.5; pressed `#8c1d18`, 9.1), white text, the small label font, a selector weight (0,2,2) that wins over the design rules (`[data-design="metro"] .f-head button` 0,2,1; the `:active` ones come with `:is(:hover, :active, :focus-visible)`), the same in the five designs and both tones (a dark red stays red on a dark header); the size stays in the base rule (the « dot » tier changes it); the radius is the design's own `--sog-radius-s` (0 in cabinet, field, metro, swiss; 3 standard; 6 cupertino; 4 material) — A118 no longer asks for 0 in standard. A255 (five designs, both tones, at rest and pressed: white text, solid dark-red background, contrast computed from the real colours, the radius of the design, a small label; red before).

- **17 Nov 2026 — the page watches its own long tasks (SOG-0430)**: the freeze reported by the user was not reproduced (a real launcher with 8 600 documents, 122 conflicts, a push held 40 s, a rewrite of 3 070 files: no long task on the page; the ergonomist withdrew her hypothesis). Decision (the ergonomist, 17 Nov): the frame measures itself — `PerformanceObserver('longtask', buffered)` in `app.js` (`watchLongTasks`), the tasks of 100 ms and over kept with `at` (the start, computed from `startTime`), `ms` and `screen` (the last routed address before it, the name only); the last hundred in the `localStorage` of the device (`sog-frame-longtasks`; not `device/*`, which the frame synchronises), written after a second, at once from a second up; read back as untrusted (type, length, count). Shown in the diagnostic (`page.longTasks`) and in `window.SogFrame.longTasks()`. Nothing is rewritten by a timer or an observer of the page. The self-profile beyond one second (`Document-Policy: js-profiling`) needs a header of the launcher: separate step, Security review first, tested with an old cache (`nosniff`). A258.
- **17 Nov 2026 — a profile of the page during a task of a second or more (SOG-0430, A2; Security review)**: the long tasks (A1) say WHEN the main thread was busy, not WHAT it did. The browser's JS Self-Profiling (`new Profiler({ sampleInterval: 10, maxBufferSize: 6000 })`) needs `Document-Policy: js-profiling` on the document: `tools/launch.py` sets it on the HTML pages only (path ending `.html` or `/`, never `/data/`, never a page with its own strict policy, never a script or JSON) and puts `<meta name="sog-js-profiling">` in the page of the frame in the same answer, so that a copy from the service worker keeps both and a page without the header never constructs a profiler (the browser writes a console error for a refused one). Security review: the header lifts no cross-origin rule, the profiler describes only same-origin code (names, positions), the suite loads no cross-origin script (CSP). Conditions kept: the profile is reduced to fifteen functions (name ≤ 80, path of OUR scripts without origin/query/fragment, `(other)` for any other origin), five profiles at most, in the LOCAL diagnostic (localStorage, read back as untrusted), never sent (A259 spies on fetch, sendBeacon and XMLHttpRequest during a long task); a bounded buffer restarted at `samplebufferfull`; stopped when the page is hidden; measured overhead 1–2 % (a CPU-bound loop with and without it, six times slower: 2 %), under the 3 % set, so it runs from the page's start, not from the first task of 200 ms; off by `localStorage['sog-frame-profiler'] = 'off'` / `SogFrame.setProfiler(false)` — the switch in Settings › Diagnostic belongs to the Settings session. The service worker is unchanged (a cached response keeps its headers and the meta). A259, I50. Launcher Python: restart the launcher.

- **17 Nov 2026 — a read of the launcher does not keep its place for ever (SOG-0432 (c))**: `Jobs.start` counts the reads that RUN (`MAX_READS` = 6, SOG-0384) and nothing ended a read that hung or whose page had gone. Decision (the ergonomist): the launcher looks after its reads. A read is followed by the page's questions (`Jobs.view` sets `polled`; the client asks every second); at each start `_sweep` (under the lock) asks to stop a read nobody has asked about for `READ_ORPHAN_S` (120 s: Chrome slows the timers of a background tab to one a minute after five minutes — Security review), releases (as `release_job`) a read that ignored the stop for `READ_GRACE_S` (30 s) or is `stuck` / `gone` (`STALE_S`, 300 s), and its thread's late result is lost. Never a job that writes (`release_job`, at the page's request). A refusal carries `oldest_read` (age, signs of life) and `age` in the summary of the job that holds the place: the page can say « the oldest read has been running for n s » (not yet shown: text to add with the owner of the Data screen). A released read comes back `cancelled / released`: the client (`frame/lib/launcher.js`, `follow`) marks it `released` and `job` asks a pure read (`readOnlyJob`) again ONCE, silently — never a job that writes, never twice (bench A250, section 6). I49. Launcher Python: restart the launcher.

- **17 Nov 2026 — a reopened page finds the job the launcher is still running (SOG-0438, frame part)**: measured (SOG-0430): closing the page in the middle of a read of procedures leaves the launcher's job running; the reopened page starts the read again (or is refused « busy ») and never takes the first one's result (the files of the aerodrome are not revalidated). The frame gives the two pieces in the launcher client: `current(route)` (what runs: set, verb, simple arguments, progress; no following) and the existing `resume(route)` (follow to the end; the result carries `set`, `verb`, `args`). What stays with the modules (not frame files): at its mount the reader (aerodb `fetchProcedures`, Fuel's line) calls `current('regen/job')`; a `proc` job of a `*-fetch` verb on its aerodrome is shown as reading and awaited with `resume`, and its end is taken like the end of a read it started (revalidate `proc/manual/<ICAO>.json` and the index, drop its caches, emit); a job of another module is left alone. A job released by the launcher (SOG-0432 (c)) comes back `released` and is asked again once for a pure read.

- **17 Nov 2026 — the live position says « on the ground », the height above the ground and the true heading; one crossing service for the flight and the author's trial (SOG-0447)**: a drawer key (a zone crossed, an object in range, an arrival landed) needs what the position did not carry. `tools/sim_position.py` reads X-Plane's `y_agl`, `onground_any` and `true_psi` (a dataref the version does not know = None, the position is still given) and Little Navmap's `altitude_above_ground` / `on_ground` only when its API carries them (never a true heading: its heading is magnetic); the page carries `aglFt`, `onGround`, `headingDeg` in `live.last` and `progress.actual` — null (unknown) for a source that does not give them, never 0 and never « in flight ». The kept track gets two optional fields per point (`aglFt`, ground 1/0/null; a four-element point stays valid). The cadence is NOT changed (5 s page poll, 1 s launcher floor, 10 s write, 30 m / 50 ft): documented. `frame/lib/crossing.js` is pure: `crossed` judges the PATH between two fixes (a pass between two fixes is `through`), the ceiling follows the workshop's contract (both fixes of the segment at or under it, an absent altitude = unknown), `reach` judges the path too (height rule `auto`: the object's altitude, else the height above the ground, else unknown), `arrived` needs the ground state, `replay` catches up on the trace; inputs are the mission reader's forms, bounded, an absent datum never satisfies a key. A261 (bench), A262 (live position and track), I51 (launcher). tools/sim_position.py changes: Security review before the push; the launcher must be restarted.

- **17 Nov 2026 — `ctx.live.watch(fn)`, one subscription of the frame (SOG-0447, the ergonomist)**: « Affectation » judges its keys at each fix; one subscription of the frame is worth more than a timer per module. `watch(fn)` is called at each valid fix as the frame receives it (`onFix`: every 5 s from the simulator, before the 10 s write rule), with a frozen copy; a subscriber that throws is isolated (`console.warn`), fifty at most (a module cannot flood the frame), the module's `life` (its unmounting) unsubscribes, and the returned function does it by hand. `ctx.live.watchers()` says how many are subscribed (diagnostic, tests). A263.

- **18 Nov 2026 — `ctx.unsaved(() => bool)`: a guarded exit by the frame, one mechanism for every module (SOG-0458, the ergonomist, after SOG-0454)**: the frame had none (`ctx.ask` was asked by the module on its own actions, nothing asked when the user LEFT). Every change of address already goes through `route()` (`hashchange`), so the guard stands at the start of `route()`, before the module is unmounted: while the function a module declared says true — one form only, no flag, no `meta.leaveAsk`, no text of its own — the frame asks its question (the words of the workshop, SOG-0454: « Quitter sans enregistrer ? Les changements seront perdus. »), for any change of screen, the same module included. Refusing traverses the history back to the entry that was left (Navigation API `currententrychange` remembers it, `traverseTo` goes back; the `hashchange` that follows is let through by `restoring`), so the stack, the position and a second « Back » are those of before; accepting routes the requested address again (`route(null, true)`, no second question). One question at a time (`leaving`). The browser's warning (`beforeunload`) reads the same function. Not chosen: `replaceState` alone (a refused « Back » rewrote the entry the browser had gone to: kept only as the fallback where the Navigation API is missing), `history.go(±n)` (the direction is not known without that API), cancelling the navigation event (not cancellable for a traversal everywhere). A264.

- **18 Nov 2026 — `frame/lib/untrusted.js`: one definition of the reading guards (SOG-0468 (a), the ergonomist; the list and the rules are Security's)**: `own`, `has`, `plain`, `finite`, `bounded`, `visible`, `clean`, `idWord` were copied in ten files (drawers, view_state, model_sets, mission, crossing, flight_time, the Map's `word()`). Merged only what is word for word the same; the strictest form where two copies differed (`own`: no array, key text or number; `has` aligns on it: the old `view_state.js` copy accepted an array — to check with its owner at the migration); the tolerant `num` readings stay where they are. `visible` is re-exported by `mission.js`. The frame writes the module, the sites migrate one file at a time with their owners. A300.

- **18 Nov 2026 — `ctx.unsaved`: the guard also stands before a redirect out of the document, and the question is given to the modules (SOG-0458, « Création de missions »)**: the first version asked after the `APP.elsewhere` and moved-screen redirects, which load another document (only the browser's `beforeunload` played). The guard is now before them (`route()`, `leaveOk` lets the confirmed address through). The frame's question is `ctx.askLeave()` (the same words, `true` when the user leaves) so that a module's own « Annuler » does not copy the four texts. A301.

- **18 Nov 2026 — the merge rules of every module are registered at start (SOG-0443, « Affectation »)**: a rule `{ prefix, merge: 'keyed:<field>:<key>…' }` of `meta.writes` was registered only when the module's adapter was created (`declare`), so a pending write sent after a reload where the module is not mounted was merged by `record` (the whole array, the newest wins: a row of `missions/affectations.json` disappears). `FrameData.declareRules(writes)` registers ONLY the rules (not the reads: a module never mounted must not make the frame pull more); `readLevels` (which already reads every module's `meta` at start) calls it for all of them, and the first synchronisation waits for it (`holdRules`, 5 s at most: a module that does not load blocks nothing). A shared prefix keeps the rule of the first declarer; the longest prefix wins, an exact path is a prefix. A280.

- **18 Nov 2026 — `reloadApp(cause)`: a reload the frame makes on a gesture is never taken for a loop (SOG-0484, « Réglages »)**: the language choice of Settings reloaded by a raw `location.reload()`; the loop guard (`noteLoad`, three `reload` loads in ten seconds) counted them as foreign and said, in English, « not the frame (reload navigation) ». `reloadApp(cause)` = `selfNavigate(cause, () => location.reload())` is given to Settings (`SogSettings.render` args, beside `reload`) and to `SogFrame`. `noteLoad` marks a load as the frame's own when it finds a `self` note under five seconds old that no earlier load has taken (`of`: each note serves once, so a browser reload right after is not excused), and counts only the FOREIGN reloads; its message is `T.loopForeign`, in the language of the device. The frame's own automatic reloads keep their guard (`selfNavigate`, `auto`). A282.

- **18 Nov 2026 — after `reloadApp`, Settings open again over the module that was under them (SOG-0484 part 2, the ergonomist)**: the language of Settings reloads the page; it came back at `#settings` with no module mounted, so Escape and the button of Settings had nothing to return to. `reloadApp` now notes, just before `location.reload()` and only when a frame screen is laid over a module, `{ t, under: over.returnHash, at: location.hash }` in `sessionStorage` (`sog-frame-over`). At boot, `takeOver()` reads and removes it (each note serves once) and keeps it only if it is under 30 s old, the page is at `at`, `under` is `#<id>` with a plain query (`UNDER_RE`) naming a module of this application (`isModule`) and `at` a frame screen (`SCREENS`); then `under` is put in place (`replaceState`), routed as an ordinary route (the module mounted with its `ctx`, `ctx.unsaved` included), and `at` is opened by the path of a click (`location.hash` → `hashchange` → `route` → `openOver`), so Escape (`leaveOver` → `history.back()`) lands on the module's entry of this same document. A fresh `#settings`, a reload the frame makes for another cause (new version, redirects: `selfNavigate` without `reloadApp`), an old or invalid note: Settings alone, as before. Not chosen: keeping one entry and patching `leaveOver` (Back after a reload crosses to an entry of the previous document, a full load). A283.

- **18 Nov 2026 — the page profile of a task longer than its buffer is no longer lost (SOG-0493, SOG-0430 A2)**: the Pilot page froze for 203, 213 and 435 s on the user's workstation and the three long tasks were kept WITHOUT a profile, although the profiler ran. The sample buffer holds 6 000 samples (60 s at 10 ms); a longer task makes the browser fire `samplebufferfull` when the task is over, before the long task is reported; the handler restarted a profiler and threw the full one away, so `profileTake` read the new, empty profile and kept nothing. The full profile is now held (`held`) and read for the task that just ended: it holds the BEGINNING of the task, the part that names the loop. A284.

- **18 Nov 2026 — one great-circle distance: `gcNm` of `frame/lib/geo.js` (SOG-0468 (2), the ergonomist)**: the frame held a haversine copy in `flight_time.js`, `routing.js`, `route_model.js`, `last_flight.js`, `trail.js`, `crossing.js` and `app.js`, with three radii (3 440.065 NM, 6 371 008.8 m, 6 371 000 m) and guards that differed (one without `Math.min(1, …)`). One function now, in the shared geometry: haversine in nautical miles, R = 3 440.065 NM — the route engine's value (`tools/route_engine/geo.py` `R_NM`), the one `rhumbNm` already uses — `2 R asin(min(1, √h))`, no conversion through metres; a non-finite or absent input gives `NaN` (no exception: the readers test the result, they need not guard the call). Its contract stays narrow: `{ lat, lon }` in degrees, NM out; a copy with another contract (metres, `[lat, lon]` pairs, IVAO's `latitude` / `longitude`) keeps a one-line adapter at its call site, the function is not widened. `flight_time.js` re-exports it (`export { gcNm } from './geo.js'`): its importers do not change. The copies of other owners (AeroDB, « Création », the modules, `shared/`, `tools/`) migrate in their own lots, from this SHA. Bench: `frame/lib/test/geo.html` (case A53).

- **18 Nov 2026 — one sortable list block, `frame/lib/sortlist.js` (SOG-0498; the user, Q-0115 / Q-0116)**: a real sortable table on a computer, the list with ONE « Trier » button on a phone, the sort kept on the device (`ctx.data`, policy `cache`, `cache/sort/<id>.json`) with « Remettre l’ordre », each list its own default (a registry: the identifier, most recent on top), 44 px targets until the ergonomist decides. The block gives the header row, the bar, the gestures and the kept state; it never draws rows (the module keeps its own) and never redraws by itself (`refresh` updates its own controls in place, writing only what changes). Choices made while writing it: ties are broken by the FIRST column in its first direction, then by the original order (the Data coverage table breaks its ties by the name, its first column); « Remettre l’ordre » sits in the bar next to « Trier », not inside the panel, so a computer has it too, and it is hidden at the default order; the bar takes `dflt` and `open` and `onChange` receives `{ open }`, so a caller that redraws the whole bar keeps the panel open; the narrow layout is a container query at 700 px (`.f-sortwide` / `.f-sortnarrow`), as the mock-up; a module declares `cache/sort/` in `meta.writes`. Migrations belong to each table's owner (Data coverage table, missions registry first). Bench A311, demonstration A312 (§ 12d).

- **19 Nov 2026 — `{ kept: true }`: the question of a module that keeps a draft (SOG-0486, « Création de missions »)**: the workshop keeps a draft on the device at every change, so « Les changements seront perdus » is false there. `ctx.unsaved(fn, { kept: true })` and `ctx.askLeave({ kept: true })` give the frame's question the words « Quitter ? Vos changements restent en brouillon sur cet appareil. » / « Quitter » / « Rester » (four languages); the frame's unique question stays the one of every other module. The entry of `unsavedBy` becomes `{ fn, kept }`; `SogFrame.unsaved()` stays a boolean. A313.

- **18 Nov 2026 — copy and tell, one read of the clipboard (SOG-0468 (1), the ergonomist; `frame/lib/clipboard.js` is fuel's, Features SOG granted an append-only addition)**: three copies of the frame (the load-failure card of `app.js`, the roadmap, the recette) each had their own `writeText` then `textarea` + `execCommand` fallback, and either said « copié » even when both failed (`app.js`) or said nothing (`roadmap.js`), or had no fallback at all (`recette.js`). `copyAndTell(ctx, text, { ok, manual, box, near })` runs `copyText` (same order: clipboard, `execCommand`, shown selected) and notifies the caller's `ok` (kind `ok`) or its `manual` warning (kind `warn`); the notified text is always the caller's string, never the copied one (it can come from `data/` or the clipboard). `readClipboard()` is the block that `frame/settings/access.js` and `modules/website/module.js` both write (`read()` → `text/html`, `text/plain`, else `readText()`), returning raw strings bounded at 1 048 576 characters with a `reason` (`''`, `'too-big'`, `'denied'`, `'unavailable'`); it never parses nor inserts: the caller sanitises. Those two call sites belong to their owners and migrate in their own lots. Bench A326.

- **19 Nov 2026 — `frame/lib/text.js`: one primitive for the accent folding (SOG-0468 (2), the ergonomist: the identical pairs first)**: about seventeen definitions in fifteen V3 files, five variants. `stripMarks` is the primitive; `foldUpper`, `foldLower`, `foldAlnum`, `wordsOf` and `slug` are the five forms, each proved equal to the original expression of its file on a corpus (accents, ligatures, signs, blanks, absent values). One real difference found by the bench: `frame/aerodb/sheets.js` reads `String(s || '')` (0 and false are the empty text), the others read `String(v ?? '')`: its migration writes `foldAlnum(s || '')`. The module only: nothing migrated yet; the owners do it one file at a time. A350.

- **19 Nov 2026 — `frame/lib/fold.js`: the `<details>` fold said once and kept once (SOG-0468 (3), the ergonomist: one owner at a time, Data and Settings first, Fuel last, not the missions registry)**: about thirty hand-written builders (Fuel 23, Report 7, Data 6+6+3+3, Settings 5, …) and nine `toggle` listeners (Data's a chain of eleven `matches`). `fold()` writes the tag and keeps the caller's class and `data-` attributes (so the CSS and the cases do not move); `wireFolds(root, set, { get })` is one capturing listener, calling `set(key, open, el)` only when the value changes. The module keeps NO state: the open / closed state stays the caller's. What an opening does (read a file, start a map) stays in the caller's `set`. `esc` is private to the module (the `&#NN;` form every file uses; the many copies of `esc` are another lot, not this one). A351.

- **19 Nov 2026 — a note rises above any declared foot, `data-f-foot` (SOG-0517, the relay: a note is never on a button of the fixed foot)**: the frame only knew `.f-bar` (Fuel's result bar). The workshop of the missions has its own sticky foot (`.ms-atfoot`, also `.ms-first > .ms-actions`), so the note covered its « Annuler » at 1280 and the whole foot at 390 (capture P14c). The frame's measure now takes `.f-bar, [data-f-foot]`; the screen declares its foot (one attribute), the frame decides nothing about the screen. Not a height guessed by the frame, not a module restyling `.f-notes`. A354 (red before: « the note sits above the foot » never true).

## 22 November 2026 — the place arrows are ONE block, and they only ever move inside their own list (SOG-0482, lot 3 of the missions creation)

- **Arrows, not drag** (the mock-up `atelier_itineraire_v2.html`, point (a), Création): three simple lists — the departure route, the continuation of each drawer, the drawers among themselves — and « ↑ Plus tôt » / « ↓ Plus tard » on the selected line. `frame/lib/reorder.js`; `frame/INTEGRATION.md` § 12h; cases A364 (bench) and A365 (the three lists mounted, four languages, 390 and 1280).
- **The block draws no row and redraws nothing**, like `sortlist.js`: the module keeps its list and its lines; the block gives the pure move (`move`, `moveId`: a NEW array, the input never modified), the two arrows, ONE delegated `click` listener and the focus back (`focusAfter`).
- **No arrow crosses the boundary of its list**: the move is a swap with the neighbour, refused at the edge. A place changes list only by « Retirer de l'itinéraire » then « ＋ » under the line wanted (the module's gestures). A drawer moves WITH its continuation because the module's element contains it.
- **The arrow at an edge is GREYED, never hidden, with a title that says why**: the module's text (the limit of the drawer, the only place of a continuation…), else the block's own « Déjà en première / dernière place de sa liste ». It is a native `disabled` (the common `button:disabled` look, no new colour), as in the mock-up; a `title` is not read on a touch screen — the reason is written in the module's guidance, not carried by the title alone. Not `aria-disabled`: a greyed arrow that took the focus and did nothing would be a trap on a keyboard.
- **The focus goes back to the arrow** after the redraw (the same direction of the same line, matched by `list` AND `id`; the other direction when the element reached the edge; nothing when it is alone). Without it a keyboard user loses their place at every touch.
- **Identifiers are text** (a `data-id`): `moveId` compares `String(idOf(x))` with `String(id)`. The texts given by the module (`name`, `why`, `id`, `list`) are bounded to 200 characters, stripped of control characters and escaped.

## 23 November 2026 — the handle and the drag join the arrows block, and the page scrolls by itself at the edge (SOG-0482 lot 7b)

- **The gesture is in the block of the frame, not in the module** (Création's review, § 3): `reorder.js` gets `handleHtml`, `moveTo` / `moveIdTo`, and `bind(root, { onDrop })`. Contract proposed by Création, adjusted: `onDrop({ list, id, from, to })` (`from` added; `to` is the index of arrival once the line is taken out, never called when `to === from`); the module marks its line `data-reorder-row` (the block draws no line); the lines of ONE list are found by the handles of that list, so a continuation inside a drawer is not a drawer.
- **The arrows stay the keyboard and screen-reader gesture; the handle is the pointer's** (`aria-hidden`, out of the tab order): a drag by keyboard would duplicate the arrows and say nothing more to a screen reader.
- **The mark and the held line are attributes, not nodes** (`data-reorder-drop`, `data-reorder-dragging`, `data-reorder-active`): put on the module's own lines for the time of the gesture and taken off at its end, Esc included; nothing is added to the module's DOM, and the CSS is tokens only. An attribute is written only when its value changes.
- **6 px (`DRAG_MIN`)** before anything moves, and `touch-action: none` on the handle only: a finger that scrolls the page from the line is not a drag, the finger on the handle is.
- **Esc during the drag stops propagation** (capture): a module that closes a sheet on Esc would otherwise lose the drawer being edited at the same time.
- **The scroll at the edge is part of the lot** (the relay: at 390 the route of the test model is taller than a screen, P27 and P28 scroll; without it a drawer cannot be dragged from the top to the bottom by touch). 56 px zone, 20 px per frame at most, proportional to the approach; **bounded to the list** (it never scrolls past the list's own end: the space after it is not crossed) and it stops at release and at Esc. **The real edge is under what is stuck**: the tab row stays at the top, the bars at the bottom: the block probes the `fixed` / `sticky` elements at the top and bottom of the window and starts the zone under them; `edges()` lets a module give them when the probe is not enough.
- **Pointer events on the window, not capture**: the gesture listens on `window` for its own `pointerId` (a synthetic bench event has no active pointer to capture, a real finger is captured by the browser anyway), and `blur`, `pointercancel`, `unbind()` end it.

## 23 November 2026 — the aerodrome field takes the texts of its own mount (Création, via the relay)

- **Decision**: `createAdField` accepts `texts: { unknown: [fr, en, de, es], … }`, merged into a copy of the block's table for **that mount only**. The missions workshop says « Terrain inconnu : indiquez sa position. » (the user can still enter a position by hand), Fuel keeps « inconnu »: one block, two wordings, no second copy of the field and no edit of the common table.
- **Why per mount and not a global**: a global would change Fuel when the workshop mounts; the table `TX` stays a constant of the block, `mountTexts` builds the table of a mount from it. A line that is not a line (not four texts, a key the block does not know, an empty text once cleaned, an inherited key) is ignored: the common text stays, never a half line or a blank one.
- **Bounded and shown as text**: control characters become spaces, 200 signs at most, written with `textContent` (a `<b>` in a text stays a `<b>` on screen). Bench `ad_field_texts.html`, case A368 (red without the option: the line stays « inconnu » in the four languages).

## 23 November 2026 — the `kept` option of the question before leaving is removed (SOG-0486 withdrawn, Création's lot 7a)

- **Decision**: `ctx.unsaved(fn, { kept: true })` and `ctx.askLeave({ kept: true })` (19 Nov 2026, SOG-0486) said « Quitter ? Vos changements restent en brouillon sur cet appareil. ». Since the ergonomist's decision of 19 Nov the workshop writes its draft at once and only asks when it cannot (the function says false when everything is in the draft), so the frame never has to promise a draft. **The option, its two sentences (`T.leave.keptAsk`, `keptOk`) and its plumbing in `unsavedBy` / `leaveQuestion` are removed**; the question is always the ordinary one. A module that still passes `{ kept: … }` is ignored without error (the workshop still passes `{ kept: false }`: harmless, Création can drop it).
- **Case**: A313 now says the opposite of what it said: a module passing `{ kept: true }` to `ctx.unsaved` or `ctx.askLeave` gets the ordinary question in the four languages (red before: it showed the draft sentence).

## 23 November 2026 — a text never makes the page load an image from elsewhere (SOG-0574, Q-0143, the ergonomist)

- **Decision**: the Markdown read by the help comes from files the repository can change (manuals, files of the data repository). An image `![x](https://host/…)` in a text would make the user's page send a request to that host (the address, the time, the referrer) without any gesture. `frame/lib/markdown.js` makes an `<img>` **only for a relative address of the repository**; any other address is rendered as text: the replacement text, then the address in `<code>`, not clickable.
- **What counts as « elsewhere »** (`external`): an address with a scheme (any: `https:`, `http:`, `data:`, `javascript:`, `ftp:`, `blob:`…), or starting with two slashes or backslashes (a host without scheme), after the characters the browser ignores are removed (control characters, blanks) and whatever the case. Decided on the address as WRITTEN in the text, before the caller's `image()` resolves a relative one on its folder (`help.js` turns it into an absolute URL of the same site: that is not an external image).
- **Links are unchanged**: a link is followed by a gesture and opens in a new tab with `noopener`. The CSP (`img-src 'self' data: blob:`) is Sécurisation's commit: this is the render side, the CSP the net below it. V2's `apps/aide/markdown.js` is not touched.
- **Case A370** (red before: the render made `<img>` of every hostile address): the bench `markdown_images.html` (22 checks: relative kept, 11 hostile forms in text, none outside the site, lists and tables, links, code, without `image()`, the resource entries of the page) and the network of the page listened to: no host outside.

## 23 November 2026 — `--sog-text` does not exist (SOG-0577, found by Création)

- **Fact**: the frame's text colour token is `--sog-fg` (`design/tokens.css` and the designs); `--sog-text` is defined nowhere. Three rules of `frame.css` read it (`.f-pill`, `.f-grow`, the reason of a fold `.f-ghint[data-reason]`). A `var()` of an undefined token without a fallback makes the declaration invalid at computed-value time: the property becomes `inherit`, so in the frame the three rules showed the parent's colour, which is the right one (measured at night: all four are `#e7ebef`, the value of `--sog-fg`) — the defect was invisible there, and visible only where a copy carried a fixed fallback (`#222`).
- **Fix**: the three reads name `--sog-fg`. **Guard**: I53 (static) lists every `var(--sog-…)` read without a fallback in the frame's stylesheets that no stylesheet, script or page defines; a read with a fallback is a choice and is left alone. Red before: the three lines.

## 23 November 2026 — frame texts, lot 1: a phrase is true where it is shown (SOG-0578, the ergonomist decided the list at once)

- **Rule**: a phrase that names the screen it is shown on is false there. The two hints of the status lines (`base.sub`, `whoSub` of `app.js`) lead to their card and say so without naming Settings; the tooltip of the trigram chip (`whoTitle`, on EVERY screen, Settings included) gives the path « Réglages › Identité » (true everywhere); the read-only hint of the launcher card (`folderHint`) no longer says « dans Réglages … jamais ici » (here IS Réglages): it gives « Réglages › Fiches Little Navmap » and says « jamais dans cette carte ».
- **Kept**: « portée api » (the word GitLab's French interface shows for *scope*, not the banned verb); « Copier met tout dans le presse-papiers… » and « Pour installer la compagnie… la première à faire a le bouton coloré » (14, 13). `settings.js` `asAirline` (« votre trigramme d'administrateur est dans Réglages › Identité ») is left as it is: « Identité » is a FOLD of Settings, not a card, and the path is exact (the list proposed « la carte Identité »: not true).
- **Only French changed** where the English, German or Spanish text was already right (the diagnostic's « Kopieren nimmt sie mit dem Rest mit »: fine): the ban is on the French calque « emporter ».
- **Case A371**: no line of the status block names the screen (« Settings » in its own language), in the four languages; red before (« Touchez pour régler l'accès dans les Réglages »).

## 25 November 2026 — a failed module import is replayed once under a new address (SOG-0631)

- **Fact** (BUGS SOG, L128): « Failed to fetch dynamically imported module » once in about 190 openings of the Data module; the loader said « impossible à charger » with no new attempt.
- **Decision**: one function, `importModule(id)`, for the module of a screen and of a pane. First failure: `console.warn` (logged, never in silence), the id goes to `failedModules`, and the file is asked again once under `?retry=<time>` (the browser keeps the failure of an import for the same address until the page is reloaded). Second failure: the error goes up to the caller, which shows today's card (`loadFailed`: cause, details, « Réessayer », retry every 5 s). No new screen, no new sentence. A module that already failed in this page life is asked under a fresh address from the start (SOG-0267).
- **Not done**: the import of `readLevels` (the meta of the modules of the current application) is not replayed; a failure there only leaves the level at its default and the module's own mount imports it again with the replay.
- **Case A399**: first request aborted then served → mounted, second request with `?retry=`, warning logged, no card; every request aborted → the card with its « Réessayer ». Red before.

## 25 November 2026 — the watcher is declared in the table of the applications, never discovered by importing module.js (SOG-0630)

- **Fact**: SOG-0617's `startWatchers` imported `modules/<id>/module.js` of every module of every application to read `meta.watch`. Their static import graphs (75 to 159 files, 2 to 4 MB, by application) were loaded on every page: the Data page went from about 110 to 250 resources and L60 turned red.
- **Decision** (the ergonomist, accepted): the frame declares who has a watcher in its own table: `watch: 'watch.js'` on the module's entry of `APPS` — read with no import — and imports only that file, in every application. `meta.watch` of a module of the CURRENT application stays honoured (its meta is already imported by `readLevels`). The watcher file may export `meta` ({ reads, writes, launcher }) for the data prefixes of its ctx; otherwise the module's meta (when known), else none.
- **Measure** (browser, one page, Data of the Maintenance application, an observer of resources with an enlarged buffer): before 250 (7 foreign `module.js`), without the watcher 110, with Missions' watcher 118. The watcher must stay small outside a flight (its heavy imports dynamic: Features).
- **Offline**: the file of each watcher of the table is added to the precache of every application (`moduleFiles`); its heavy dynamic imports are kept at their first use by the service worker, like any file a page asks for.
- **Case A398**: no `module.js` of another application's module is loaded on that page, the watcher declared in the table IS loaded; red before (the old `startWatchers` loads seven foreign `module.js`).

## 28 November 2026 — no dead end when a meta.js failed at the start (SOG-0732)

- **Fact** (the limit said in T2, accepted by the ergonomist, with a condition): the browser keeps the failure of an address until the page is reloaded; `module.js` imports `./meta.js` under that address; so when `readLevels()` could not read a `meta.js`, the opening of the module fails, and the replay under `?retry=` (the card retried by itself every 5 s) fails the same way, for ever. The renewable address for `meta.js` is refused.
- **Decision**: when the frame KNOWS that the meta of a module failed at the start (`metaFailed`, filled by `readLevels` on a failed import of `meta.js` — not on any other error), and only then: `importModule()` does not replay under `?retry=`, and the card of failure shows « Recharger la page » (`reloadApp('reload: meta.js')`, noted as any reload) in place of « Réessayer », with no timer and no listener of the launcher. A failure of `module.js` alone is unchanged.
- **Debt SOG-0680** (French only): `frame/app.js`: `loadMetaDown`, `loadReload`.
- **Case**: A414.
- **`frame/app.js`**: 6 810 lines, the ceiling of I65 (the new lines were paid by shortening comments of the same file).

## 28 November 2026 — the frame reads the meta.js of the modules, a module.js only to open it: T2 (SOG-0728)

- **Fact**: after T1 (the meta in `modules/<id>/meta.js`, `module.js` re-exporting it) the frame still imported every `module.js` (`readLevels`, `moduleFiles`, `sync_summary.metaOf`). The measure of what that costs: Fuel 1 492 KB, Missions 1 598 KB, the Map 1 262 KB; 4 314 KB in 198 files for the Pilot application, read on every page for three values.
- **Done**: `readLevels()` (level, fixed, title, `FD.declareRules(meta.writes)`), `moduleFiles()` (the files kept offline: `module.js` and `meta.js` as addresses, `meta.files` / `meta.lazy` read in `meta.js`) and `sync_summary.metaOf()` (`titleOf`) import `meta.js` only; `importModule()` imports `module.js` at the opening, and the diagnostic of a module that did not load fetches it.
- **`meta.watch` is removed**: « le veilleur des missions vit dans la table APPS » (`watch: 'watch.js'` on its entry, `startWatcher(m, file)`, the only place; nobody declared `meta.watch`, the branch was dead). A395 and A396 (the example module has a watcher) give the example its line by the route of `frame/app.js`.
- **`sw.js` needs no change**: it keeps the files the page names (message `precache`) and every file of `modules/`; the page now names `meta.js` beside `module.js`.
- **Limit, said**: the browser keeps the failure of a module that did not load for that address until the page is reloaded. Before, `module.js` failed in `readLevels` and its opening retried under `?retry=` (the graph of 60 files made a failure likelier there); now a `meta.js` that failed once in `readLevels` is the one `module.js` imports, so the opening fails the same way until the reload. A single file of a few KB: the likelihood is of another order (measured: one failure in about 190 openings of a graph of 60 files, SOG-0631).
- **Cases**: A412 (static: every `meta.js` is literals and pure functions, `module.js` imports and re-exports it, the frame names `module.js` in three places only, `meta.watch` is gone), A413 (a screen that is not a module asks for the `meta.js` of the application and no `module.js`; opening one module imports its own); A395, A396 rewritten.

## 28 November 2026 — the meta of a module is its own file, T1: the move (SOG-0728)

- **Fact** (this session's list of what each `module.js` does at import, run in a page with the page APIs spied and the V8 coverage of the functions called): no `module.js` sets a listener, DOM, style, timer, request or storage by itself; what the frame needs from the import of every module of the application is its `meta` (level, fixed, title, `writes` for the merge rules, `files` and `lazy` for the offline copy, `titleOf` for the synchronisation card). The weight comes from the import graph: Fuel 1 492 KB, Missions 1 598 KB, the Map 1 262 KB; the Pilot application 4 314 KB in 198 files, read on every page to find three values.
- **Decision** (the ergonomist, via the relay): the WHOLE `meta` goes to `modules/<id>/meta.js` (level, fixed, title, files, lazy, writes, reads, launcher, net, help, `titleOf`); `module.js` imports it and re-exports it. The rule of `meta.js`: literals and PURE functions, no import, no access to `window`, `document`, storage or network. `meta.watch` is removed in T2 (the missions' watcher lives in the `APPS` table). The title is written in `meta.js` and `texts.js` takes it from there, never the reverse. No central table in the frame (refused). No merge rule of `meta.writes` needs an import (all are literals: `record`, `keyed:…`, `cache`, `reference`), so none is declared for a later import.
- **T1 (this commit, no change of behaviour)**: ten `meta.js` and one line of re-export in each `module.js`; the frame still imports `module.js`. Checked: the old block and the new one evaluated and compared (identical, `files` having `meta.js` first); `meta.js` is in `meta.files` (I26 holds and the offline copy takes it).
- **T2 (after the push of T1)**: `readLevels()`, `moduleFiles()` and `frame/settings/sync_summary.js` read only `meta.js`; `module.js` is imported at the opening of its module; `meta.watch` is removed; the static case (every module has a `meta.js` without import, `app.js` imports no `module.js` except at the opening).
- **Seen on the way**: `tools/csp_policy.py` (`app_modules()` reads `const APP = {…}`, which is now a function: it returns `[]` and `module_hosts()` adds nothing; the fixed list holds the hosts) and the cases that read the text of `module.js` for its meta (I3, I26, `missions.py` near l. 8791) go to `meta.js` in BUGS' commit after this one; the host list a reading of `meta.js` gives is identical to the one of `module.js` (six hosts, compared).

## 28 November 2026 — the content policy reads the meta of every module, and stops when it cannot (SOG-0728 T1, second part)

- **Fact** (V3 Frame, T1): `app_modules()` of `tools/csp_policy.py` read `const APP = {…}` in `frame/app.js`, which is a function since the apps table: it returned `[]`, `module_hosts()` added nothing and the policy was the fixed list alone. The hosts a module declares in `meta.net` (six: the Map's tiles and relief, Missions', Atmosphere's, Data's) are all in the fixed list, so nothing was missing; but the guard read nothing.
- **Decision** (the ergonomist, via the relay): the policy reads `modules/<id>/meta.js` for EVERY folder of `modules/` that has a `module.js` or a `meta.js` (the example `hello` included), and **fails** (`csp_policy.MetaError`, an error, not a warning) when the list of modules is empty, when a module has no `meta.js` or when no `export const meta = {…};` can be read in it. `MetaError` is an `OSError` on purpose: the launcher (SOG-0219, K154) keeps its previous policy, or the base one (the strictest), on a read that fails; the publication (`tools/build_pages.py`) and the cases stop on it.
- **Proof**: the policy produced is **identical byte for byte** to the one before the move — 2 678 bytes, for the three forms the launcher and the build send (general, meta tag, the page of `PAGES`), compared with the file of `313e04d38` run on the same tree. The hosts now read (six) add nothing: `value(hosts) == value()`.
- **Counter-proof**: I67 is red on the old `csp_policy.py` (no guard: a module without `meta.js` was skipped with a `continue`, and with no module read the hosts were `[]`) and green on the new one: a copy of `modules/` with the `meta.js` of Fuel removed, then replaced by a file with no `export const meta`, makes `module_hosts()` raise `MetaError` naming the file; an empty list of modules (an empty `modules/`, or none) raises too — that was the old state, silent. I26 reads the meta in `meta.js`, I3 adds `modules/*/meta.js` to the files whose translation rows it checks, N145 reads `net` in `meta.js`.

## 28 November 2026 — the launcher does not compress what it serves (SOG-0730)

- **Fact** (BUGS, performance pass P5): `tools/launch.py` sends the files of the suite as they are, with no `Content-Encoding` (no gzip, no brotli); a file with a `?v=<hash>` goes out `public, max-age=31536000, immutable`, any other `no-cache`. On GitHub Pages the same files go out gzipped by the host (about a third of the bytes).
- **Decision** (the ergonomist, via the relay): **NO compression in the launcher.** **Compression is the business of the R3 proxy, not of the launcher.** A launcher on the loopback has no network to save, and a compressing launcher is more code on the path of every request, to review, for no gain on the computer that runs it.

## 28 November 2026 — a deduced route marks the places whose place it deduced (SOG-0704)

## 28 November 2026 — the top safe area of the device is counted in the header (SOG-0716)

- **Fact**: the height of a view comes from the FRAME (`--f-vh` = 100dvh, `--f-view-h` = `--f-vh` − `--f-head-h`); the page asks `viewport-fit=cover`; the top safe area (`env(safe-area-inset-top)`) was counted only in the full screen of a fixed module (`html.f-fixed.f-full`); the normal header had no padding for it and `--f-head-h` was 57 px. On an iPhone whose status bar overlaps the page (the browser with its bar folded, an installed app) the header went under the bar. The measure comes from the frame, not from Fuel (Fuel only has `.fu-mpane` at `100vh`: Features').
- **Decision** (the ergonomist, via the relay): `--f-safe-top` in `:root` (env, 0 elsewhere); `--f-head-h` = 57 px + it; the header pads its top by it. One place: everything under the header follows by its variables. `apple-mobile-web-app-status-bar-style` is NOT set: with `default` the bar is opaque and the inset is 0 (the rule changes nothing there); with `black-translucent` the rule is what is needed.
- **Proof**: a browser cannot give the inset: A410 sets `--f-safe-top` by hand. Not measured on a real iPhone (nobody here): the user's next look on the phone is the check.

## 28 November 2026 — the theme of the frame: one reader, with an event (SOG-0720)

- **Fact** (BUGS, the ergonomist's decision): the frame sets `data-design` / `data-tone` on `<html>`; nobody could ask « is it dark ? ». The rule of the tone was copied three times and the Map measured a colour.
- **Decision**: `frame/lib/theme.js` (loaded at boot like `text.js` and `fold.js`, given as `SogFrame.theme`): `themeOf` (the resolved theme of the page), `resolveTone` (a set tone resolved), `onTheme` + the `frame-theme` event (fired on a change of the resolved design or tone only). « Dark » = the tone is `night`, or the tone is not set (auto) and the device is dark; the design does not change it (to be confirmed by the probe of every design in both tones, run in the noreg pass).
- **Done**: `signaler.js` (the tone noted in a report's context) and `cards.js` (the tone cards) go through it. **Next, not mine**: Atmosphere, the Map (`screen.js`, `pageDark()` of `altn_sign.js`) and the missions' `editor_map.js`.
- **`frame/app.js`**: 6 807 lines (ceiling 6 810 in I65) after the comment reflow of the previous `:recycle:` commit.


- **Decision** (the ergonomist: SOG-0621 stands against SOG-0684): ONE rule, ONE reader. When the order of the itinerary is DEDUCED, `route.deduced` lists the work places that `routeOf` inserted after the nearest turning point (the turning points keep the author's file order: not marked); a written order or a profile order has `deduced: []` — the line then goes through everything the author wrote. The Map draws the line through the places that are not marked (BUGS, `3112fcf32`); a diversion is never on the line (the Map already leaves it out). The workshop's behaviour does not change.
- **The pilot's view** (`pilotView`): `route.deduced` is filtered to the places the view keeps, like `route.order` (the secret of a closed drawer is untouched).
- **Noreg A405** (extended): see the case.

## 28 November 2026 — a report kept « non envoyé » leaves without opening Signaler (SOG-0717, after SOG-0715)
- **Fact** (SOG-0715): the report SIG-29db07ed1d was kept on the phone on 20 Nov (a write refused: `no-write`) and left on 28 Nov, when the user opened Signaler again: the flush of `st.unsent` ran only at the mount of the screen, nothing else triggered it, and the note of the gesture promised « le prochain envoi réussi ». Nothing outside the screen said that a report waited.
- **Decision** (the ergonomist, via the relay): (a) the kept reports of a pilot leave at the return of the app to the foreground and after a successful synchronisation (`flushUnsent`, called by the frame: `reportsBack` in `app.js`, one read of `device/signaler.json` first, so that no script is loaded when the device keeps none); the words of the note do not change; (b) the reason of a refused write goes to the diagnostic of the device (`writeFailure`, head « Signalement non envoyé »); (c) no new sentence for the status block yet.
- **Not done**: the reports of the workstation (the launcher's `ajouter`) keep waiting for the screen; the status-block line « 1 signalement non envoyé depuis le … » + « Ouvrir » (the ergonomist's list); a retry timer.
- **`frame/app.js` stays at 6 830 lines** (the header comment and two prose comments reflowed to make room: code lines identical).
- **Noreg A407** (foreground) and **A408** (synchronisation).

## 27 November 2026 — a comment on a report is never silent: the cause is said, the request waits (SOG-0691)

- **Fact**: the verb `signalement/commenter` is sound (run on a COPY of the real `organisation/`, 92 reports: `ok`), the page too (a probe on the real verbs: « Ajouter » writes and lists). `signaler.js` `tools().call` returned `{ offline: true }` for EVERY failure (launcher stopped, 409 busy, 429, error) and the gesture said « le lanceur ne l'a pas écrit » whatever the cause: since SOG-0410 (18 Nov), no pushed commit broke it. The likely cause for the user: the launcher off (SOG-0692 the same day) or busy with a long operation (a write is not in `PARALLEL`).
- **Decision** (the ergonomist, via the relay): a gesture is never silent (SOG-0208): `call` says `{ busy }` for a 409; the comment then says the SOG-0658 sentence and holds THE request of the sheet (`ctx.launcher.busy.later`), which restarts alone; a launcher that is gone: the frame's note (`needLauncher`, with « Réessayer »; added to the help screens' ctx in ONE line, `frame/app.js` stays at 6 830 lines) and the text kept. The sheet holds ONE launcher object (the waiter is per object).
- **Not changed**: the verb (BUGS, Security), the other gestures of the screen (`noter`, `ajouter`: the same treatment later), SOG-0692 (the launcher that disappears is noticed at the next call or the next synchronisation: not a regression, after the tag).
- **Noreg A406**, red before (a 409 then success; the launcher aborted).

## 27 November 2026 — the order of the route: one rule, with its provenance (SOG-0684)

- **Fact** (the ergonomist, P1): a regression of the reading of V3. The V2 ordered the route by `route_order`, then `vertical_profile.route` (a text or a list, tokens resolved on the places), then a deduction (the turning points in order, each work point after the nearest). V3 had three readers: the workshop (`routeParts`) read `route_order` only; `mission.js` took `profileRoute` as a text only; `missionFlight` took, without `route_order`, the order of the KEYS of the file.
- **Decision**: ONE function `routeOf(d, points, origin)` in `frame/lib/mission.js`, given by `readMission` as `route { order, from }` (`written` | `profile` | `deduced` | `''`). A `route_order` that is PRESENT is a written order, even empty or naming no place of the mission (`[ORIGIN, DESTINATION]`: a direct flight; the V2 wanted two places and deduced: the author said it; the ergonomist's rule, 27 Nov, after Creation's N52): `route = { order: [], from: 'written' }`, nothing deduced — the deduction only when `route_order` is ABSENT. A profile is taken only if EVERY token names a place (identifier or name; the « /level » of a token ignored; list or text) and at least two: otherwise the deduction, never a partial route (the V2 dropped the unknown tokens silently). The deduction is the V2's, as it was (`distNm` → `gcNm`). A round trip keeps its passages. `missionFlight` reads `route.order` (an object with no `route` falls back on `routeOrder`, never on the keys). No file is written.
- **The secret of the closed drawers is untouched** (Security's rule, SOG-0448 / SOG-0459: a place is in the pilot's view only if the visible part or an open drawer cites it): `pilotView` cites only the WRITTEN list (as before), and gives `route` filtered to the places it keeps (`from` empty when the filtered order is empty: Security's retouch, 27 Nov — a `from: 'deduced'` with no place would say that a drawer hides places) — a mission with no written order shows the pilot no place a drawer alone cites (N84, N103, N113, N260 unchanged). To show the turning points of a deduced route to the pilot is a decision of Security (which turning points belong to a drawer).
- **Next** (not mine): the workshop (Creation) and the Map read `mission.route.order`.
- **Noreg A405**, red before (no `route`).

## 26 November 2026 — « Le poste est occupé » and the request that waits: ONE function and ONE object for the suite (SOG-0658)

- **Fact** (BUGS): the launcher knows the operation that runs — a 409 `busy` carries `running`, relayed by `launcher.js` `runningOf` — but Fuel and the Weather threw it away; a pilot read « busy » with no word on what, since when, or what happens to the request. **Decision** (the ergonomist): one sentence and one pending request, said by the frame, for every module; the two classes of the launcher (`PARALLEL`: reads that never wait, and the rest) are not touched.
- **Done**: `frame/lib/busy.js` (pure: `opName`, `busyText`, `waiter`; the table of words, set and verb, from the verbs of `tools/regen_jobs.py`: the words of Data for the base, an unknown word said as the launcher names it) and `ctx.launcher.busy` (`text`, `later`, `cancel`, `pending`). The waiter: one request per screen, polled every 5 s through `GET regen/job` (free when no job runs), started alone, kept waiting when refused again, dropped by « Annuler » and by the unmount (`life`); the note is a persistent notification with an action (key per `ctx.launcher`). The client gets `ui: [notify, dismissNote, t]` from `app.js` in ONE line (`frame/app.js` stays at its ceiling of 6 830 lines).
- **French only** (the user, 26 Nov: no multiple translation, the debt is logged: SOG-0680 — `frame/lib/busy.js`: `busy`, `busyAny`, `since`, `since2`, `waiting`, `cancel`, and the words `SETS` / `VERBS`). Data keeps its own `opName` for its card (follow-up: let it take the words from the frame).
- **Case A404** (the real client over a fake launcher): the sentence (with / without time, unknown operation, unknown words), one request per screen, started alone, still waiting when refused again, « Annuler », unmount.

## 26 November 2026 — the events of a mission: a pure reader in its own file (SOG-0620, lot 1)

- **Decision** (the user said yes to the mock-up; the relay; the contract with the Creation session, 26 Nov): `frame/lib/mission_events.js` (pure: no page, no storage, no network) reads the events; `frame/lib/mission.js` lends it `passageMin`, keeps `events` / `orderOffsetMin` in `readMission` and exports `readEvents`, `plannedMin`, `eventDependents`, `eventTimes`, `hiddenEvents`. The keys, bounds and semantics are in the header of the file; `FORMAT_MISSION.md` is Creation's.
- **Choices of the reader**: one entry per entry of the file, in its order, with its index `i` (an unreadable entry keeps its place: `legacy: true`, id `@<i>`); 60 at most (the editor's EVENTS_MAX); an `EV-n` written twice is read under its rank the second time; a key out of its bounds is not read (null), never corrected; a clock time as `at` (« 14:00 ») is `legacy`. `plannedMin` of a drawer: its HOUR key from the departure (`trigger_delay_min`, point ORIGIN/DEPART) else its fallback (`fallback_delay_min`) else null — a phase with `trigger_delay_min` and NO `trigger_point` is read as `hand` by `drawersOf` (the reader of drawers is Creation's: the case writes DEPART). `eventTimes`: the real time of the reference once known (`clock: true`), else the planned time from the takeoff (`clock: false`); imposed: never follows its reference.
- **The pilot's rule** is `pilotView`'s: an event whose reference is a drawer of the mission that is not open, or an event so hidden (transitive), is not in the view; a reference to a point or an unknown reference hides nothing; a mission without drawer hides nothing.
- **Noreg A403**, red before.

## 26 November 2026 — the rule of maintainability: a ceiling per big file, recorded and only going down (SOG-0678)

- **Decision** (the ergonomist): no file of V3 code over 3 000 lines grows; the five that are over are recorded at their size of the day (`CODE_CEILING` in `tests/v3/cases/repo.py`, read there, never recomputed), the ceiling goes down with the file and never up; no NEW file of code over 1 500 lines; `texts.js` (text tables), generated bundles, `test/` pages and `maquette/` are out of the rule; V2 is frozen and out of it. An extraction is a commit of its own (`:recycle:`), the owner chooses where to cut.
- **Reading choices of the first commit** (the relay may change them): the scope is `frame/`, `modules/`, `tools/` (`.js`, `.py`, lines as `splitlines`); the ceiling may stay 100 lines above its file (`CODE_SLACK`), so that a commit that removes ten lines does not have to touch the table; the 17 files that were already between 1 500 and 3 000 lines are named (`CODE_BIG_OLD`: that is how « new » is told) and may not pass 3 000.
- **Noreg I65**, red before in three ways (a file + 1 line, a new file of 1 501 lines, a ceiling left too high).

## 24 November 2026 — the places of a drawer's key: one function (SOG-0624)

- **Fact**: `pilotView` cited, for an open drawer, `key.zoneId`, `key.point` and `key.required`: the place of a CONDITION key (`rule.point`, `rule.object`, the steps of a sequence) was never cited, so the pilot never saw it, the drawer open or not.
- **Decision** (agreed with Creation): ONE function, `keyPlaces(key)` of `frame/lib/mission.js`, written by the frame and called by `pilotView` and by the workshop's « À compléter » control (Creation: `pilotRows`, the set of objects). Shapes: zone → `zoneId`; time → `point`; arrival → `point` and `required[].id`; object → `object.id`; condition → `rule.point` and `rule.object.id`, `steps[i].point` and `steps[i].object.id` (`DRAWER_BOUNDS.steps` at most); event and hand → none; `ORIGIN` and `DESTINATION` as they are; duplicates removed; an unreadable key gives `[]`, never an error. Only an OPEN drawer cites (the secret of SOG-0459 holds); the shown zone of a closed drawer is unchanged; `d.route` stays apart.
- **Case A397** (an invented mission: a landing at a rendezvous point): the open drawer keeps the point, the closed one does not; the places of each shape of key; red before (`''` instead of `RDV-1`).

## 24 November 2026 — a module's watcher, the line of the flight, the name of the source (SOG-0617, the frame's part)

- **Fact**: the judging of the drawers of a mission lived in the sheet of Missions (`ctx.live.watch` is cut by `life` at the unmount) and Missions is `apps: ['company']`: in the pilot application, where one flies, the module does not exist. The split was agreed between Features SOG, Creation and the frame, and validated by the ergonomist: Creation owns the judge (`drawers_run.js`), Features the watcher (`watch.js`) and the line, the frame the generic mechanism.
- **Watcher** (`startWatchers`, `frame/app.js`): `meta.watch` names one file of the module's folder; imported once per page, in every application (the modules of ALL the applications, `APPS`, not only the current one), without a query (like the `module.js` of `readLevels`: a stamped `?v=0` built in a template is never rewritten by the launcher and the browser would keep a stale watcher); `start(ctx)` called with `Object.create(ctxFor(…, pageLife))` frozen: the module surface of a mounted module, `life` = the page (never aborted), plus `go(address)` (an address of a module or a screen of this application, validated like a status line's `go`; `false` otherwise) and `has(id)` (`isModule`). One judge: the module's own files import their shared code by the same specifier (`./drawers_run.js?v=0`), the frame shares nothing by itself. A failing `start` is `console.warn`ed.
- **The line of the flight**: `statusLineOf` keeps `flight: true`; `statusItems` puts those lines right after « Vol en cours › Carte », the others after (`line:<index>` unchanged).
- **`ctx.live.sourceName`**: `LIVE_NAMES[source]` — proper names, identical in the four languages — or `''`; Creation reads it instead of keeping a copy.
- **Not decided here**: where « Ouvrir » leads in the pilot application (`#fuel?focus=mission`, Features; `#missions?open=<id>` in the Company application): the frame's `go` accepts any address of a module of the current application.
- **Cases**: A395 (the watcher starts once, with the module NOT mounted, `has`, `go`, the subscription surviving a change of module) and A396 (the order of the lines, `sourceName`); red before.

## 24 November 2026 — a mission's place is read with its explicit icao (SOG-0618 a)

- **Fact**: `readMission` → `placeOf` took the code of a place only from the end of its name (`icaoOf`); `placeIcao` (the written `icao` first, then the name) served the register only. A mission whose origin is `{ name: 'Nantes', icao: 'LFRS', lat, lon }` reached Fuel with no code: « ? → ? ».
- **Decision**: `placeOf` uses `placeIcao`: the written `icao` when it is a field code (`isCode`), else the code at the end of the name, else `''`; the name and the position are read in every case.
- **Case A394** (an invented mission: explicit icao without a code in the name, explicit icao that is not a code, a place with no code): red before (`['', '']`), green after.

## 24 November 2026 — the position that dies in flight is said; the request is bounded; a write that fails is not « written » (SOG-0622)

- **Fact** (the user's flight): 2 min 30 after « Démarrer le vol » the current flight stopped being written; the last position was the one where the simulator was loaded BEFORE a change of place; X-Plane, asked directly, answered right; the launcher's logbook kept writing. Cause read in `tools/sim_position.py` and reproduced by BUGS SOG on a simulated X-Plane: ids of datarefs resolved once and kept; an old id could answer 200 with a null or another dataref's value (204 forever, or a WRONG position). Fixed at the launcher: ids resolved by name at every pass, a position returned only from a fresh read, else 204.
- **In the frame** (no signal of age to read: a position returned is always fresh): « Position perdue depuis {n} min. » after `LIVE_LOST` = 2 min without a fix once a first one came (a single timer re-armed at each valid fix: it reacts to an ABSENCE of event, there is no other way to see one); `warn`, key `live-lost`, once per episode, `dismissNote` at the next fix, stopped with the tracking. Never on « position unchanged » (a parked aircraft is legitimate).
- **The request is bounded**: `AbortSignal.timeout(LIVE_SIM_TIMEOUT = 8 s)` on `sim/position`; the next turn goes out anyway.
- **A write that fails**: `lastWrite` (the throttle) is given back when `writeFix` throws, so the next fix is tried again; the failure is said once per episode by `writeFailText` (« Trace du vol non enregistrée : {cause} »; the head is new, to be confirmed by the ergonomist).
- **Cases**: A391 (the page clock: a first fix, 204 for 2 minutes → said once, not again, a fix back, a second episode says it again; four languages), A392 (a launcher that never answers: a second request goes out, real time ≈ 14 s), A393 (a refused write: said once, no raw text, written again when it works). Red before: A392 (one request only); A391 and A393 need the new texts (no row before).

## 24 November 2026 — a note of an unknown kind is said in the console; Naviair's promise is withdrawn (the ergonomist; SOG-0615)

- **Fact**: the workshop passed `'error'` to `notify`. The frame knows `err`, `warn`, `ok`, `info`: any other kind was shown in the default style, without a sound, and left after 6 s. 25 calls of the suite did it (modules/missions 9, shared 7, apps/cpco 9); the 16 of `shared/` and `apps/` go through `AppFramework.notify` (V2, frozen, promised to replacement), which already aliases `error` → `err`.
- **Decision**: the V3 frame does NOT alias (the ergonomist). `notify` shows an unknown kind as an information and says it in the console (`console.warn`, once per kind, the kind only, never the text); the chain is corrected in the modules by their owners.
- **Cases**: A387 (the four known kinds say nothing; an unknown kind warns once, is announced and shown as `info`; red before: no warning) and the static I58 (no call of `notify` with an unknown string kind in `NOTIFY_KIND_SCOPES`, `['frame']` at first; never red at a push; the whole suite scanned by hand before the owners' lots: 25 lines).
- **Naviair** (`frame/aerodb/catalogue.js`, SOG-0615): the promise « à déposer ; lecture à venir (le lanceur ne lit rien, le lecteur local n'est pas encore livré) » is withdrawn: the suite is frozen and no reader is planned. The card says « État : non lu par la suite. » ×4; the word is fixed (not tied to the launcher's « no reader » state, which does not exist yet) and is lifted at the thaw (SOG-0614).

## 24 November 2026 — a module's change of view is the address the Back brings back (SOG-0609, found by Features, case N254)

- **Fact**: `setModuleView(id, name)` (the module's `ctx.view`) pushes `#missions?view=registry` without a `hashchange` (the module stays mounted) but did not update `lastScreen.hash`, which `consumeQuery` and the panes do. `openOver` took `returnHash = '#missions'`; when Settings was closed (Back), `route()` compared `#missions?view=registry` with it, saw another address, and unmounted then mounted the module again: the workshop was lost, at 390 as at 1280.
- **Fix**: one line after the `pushState`: `if (lastScreen?.id === id) lastScreen.hash = location.hash;`. No text of any screen changes.
- **Case A390**: a module (the example `hello`, patched to count its mounts) changes its view, a screen of the frame is opened over it, Back: the address is the view's, the element is the same, one mount; red before (two mounts).

## 24 November 2026 — the sign « Non gardé » (SOG-0607, lot B, the ergonomist; contract: `frame/maquette/non_garde.html`)

- **Signs while a work exists only in memory** (`ctx.memoryOnly(quoi, e)`; `e` = the error of the refused write, read by `isFull`): (1) the dot of the ⚙ takes the error red (`#fDevice[data-unsaved]`, every width, ahead of green / amber / the token's red; the dot keeps its three-word vocabulary: green « something applies », amber « have a look », red « open Settings now »); (2) the Status block puts one line per work FIRST, then the token lines (moved up from their old place), then the rest in today's order (green before amber); (3) beyond 760 px the header pill `#fUnsaved` « Non gardé » in the block of « Trigramme ? » (`.f-who`), both pills when both are true; on a phone it is `display: none` like « Trigramme ? » (the dot and the line carry it).
- **One red**: « token expired » and « work not kept » share the error red; the dot does not say which, the first line of the Status block does (the ergonomist refused a second sign: form or ring).
- **The line**: « Travail non gardé : {quoi}. Il sera perdu si la page se ferme. » + the cause in the block's tone (« … Touchez pour libérer de la place. » / « Cause inconnue. Touchez pour voir le détail. »); the path-bearing sentence stays the notification's. A touch: storage full → `#settings?card=offline`; unknown → the diagnostic, opened (`go: 'diag'`). The pill's touch says the full sentence (the line + the cause with its path) in a note.
- **Gone without a reload**: `memoryOnly`'s release repaints (`paintStatus`: lines, dot, pill).
- **Cases**: A385 (the order, the texts, the red of the lines, the touches, the release), A386 (the dot, the pill, « Trigramme ? » beside it, the note, the phone without a pill; captures at 390 and 1280, day and night); red before.

## 24 November 2026 — a refused write is read by its code; the cause is written once; a work held in memory only (SOG-0606 and SOG-0607, lot A, the ergonomist)

- **Fact**: « Mission non enregistrée : quota exceeded » put the browser's raw text on the screen. The frame's write path (`idb()` of `frame/store/frame_data.js`) already hands the browser's `DOMException` to the module intact (name `QuotaExceededError`), but nobody read the name, and `idb()` settled a write at the success of its REQUEST: a full disk aborts the TRANSACTION after that (`tx.onabort`), so the failure was lost in silence.
- **Rule 1 — the cause is written ONCE, by the frame**: `ctx.writeFailure(e)` returns `{ code: 'full' | 'unknown', raw, text }`; `text` is the cause in four languages (`T.causeFull`, `T.causeUnknown` of `app.js`: « le stockage de cet appareil est plein. Libérez de la place dans Réglages › Données hors ligne. », « cause inconnue. Le détail est dans le diagnostic. »). Each owner keeps its own head and composes « {tête} : {cause} » with `ctx.writeFailText(e, tête, fichier)`; no module writes the cause. The raw text of the browser is never shown to the pilot.
- **Rule 2 — the diagnostic**: `ctx.diagnostic().page.writeFailures`, in memory (emptied at reload), ten at most, `{ at, head, code, raw, file }`: the time, the head of the module that failed, the code, the raw text cut at 200 signs (an untrusted text of the browser: the display escapes it), the name of the refused file (never its content). The readable row is Settings' (`paintDiag`).
- **Rule 3 — a write is done when its transaction completes**: `idb()` settles a write on `tx.oncomplete` and rejects on `tx.onabort` (`tx.error`) as well as on the request's error.
- **Rule 4 — « work held in memory only » (SOG-0607)**: `ctx.memoryOnly(what)` (`what`: `{ fr, en, de, es }` or the four texts) declares it and returns the function that releases it (twice is harmless). The browser's `beforeunload` warning (the same handler as `ctx.unsaved`'s) is armed while at least one declaration holds, never otherwise. The frame asks NOTHING at a change of module (whoever goes to Settings to free room must see nothing) and the unmount of a module releases nothing: the module releases when a write is confirmed. The list is in `page.memoryOnly` of the diagnostic. The header sign « Non gardé » is lot B (after the mock-up).
- **The two handover points of `app.js`** (a module's published handover, the flight handed to the report): the head is « Rien n'a été transmis à « {module} » » (`T.handoffNone`, the module named as the menu writes it, from the frame's table), then the cause; the refused write returns before any navigation: the address does not change and no module is half open. « Passage non enregistré » (first version) was refused by the ergonomist.
- **Not done here**: the sentences of Missions' three points, Map's two and the ten of `shared/` (their owners, with `ctx.writeFailText`); the static case I57 covers the frame's own files only.
- **Cases**: A380 (the reader, the cause in four languages, the join, the entry of the diagnostic, ten at most), A381 (a transaction aborted with `QuotaExceededError` after its request succeeded rejects the write), A382 (the handover refused for want of room: the exact note, no raw text, the screen stays, the entry of the diagnostic; captures at 390 and 1280), A383 (declare / release / never armed / no question at a change of module / the unmount releases nothing), I57 (static); red before.

## 24 November 2026 — a floating note is born above the bars and never steals a touch (SOG-0605, the ergonomist's rule)

- **Fact** (cause of N196, measured by Creation): on a phone a fresh note sat first on the action bar of a view (`.f-notes` cleared the tab bar only), then `notesClear` lifted it in the next animation frame. A touch between the two, or a tap landing in that frame, was taken by the note: « Annuler » of the workshop opened nothing.
- **Rule 1 — a note is never born on a bar**: `showNote` calls `notesClear.now()` right after appending the note, so its place (above the tab bar by the CSS, above the highest fixed bar the frame knows by `--f-bar-clear`: `.f-bar`, a `data-f-foot`) is computed before it has a first image. At any width. A bar a module draws later is still followed by the observers (unchanged).
- **Rule 2 — what appears alone does not steal a touch**: for `NOTE_ARM_MS` = 400 ms (the ergonomist's value, a named constant of `app.js`) a note carries `data-fresh`; `frame.css` gives it `pointer-events: none`, so the touches go to what lies under it; its buttons answer after. The container `.f-notes` has `pointer-events: none` too (it covered the note's box and took the touch for itself), the notes `auto`.
- **Cases**: A378 (the rectangle of the note read at its first image, before any frame, cuts no bar — foot, `.f-bar`, tab bar — at 390 and 1280) and A379 (the point of « Annuler » read in the same task as the note's birth is « Annuler » and the question opens; a bar unknown to the frame under the note: the touch goes through in the first instant, the note answers after the grace; the constant is 400); red before.

## 23 November 2026 — the frame never decides « no launcher » because its start finished first (SOG-0603, the ergonomist's screen rule)

- **Fact** (from the cause of A197, SOG-0595): `boot()` took the state remembered on the device and drew at once. With « none » remembered (or never seen and a slow answer) the first screen was mounted while `GET /__setup/status` was still on its way; a module mounted in that window read `ctx.launcher()` as null and chose its no-launcher behaviour for good (the reports screen: the pilot's channel, no pilots block). Measured with the answer held 1.5 s: only `/__setup/status` asked, no job.
- **Rule**: (a) with no launcher remembered (never seen, or « none »), the frame waits for the ANSWER of the detection, 600 ms at most (`DETECT_WAIT_MS`); a remembered launcher still starts at once (SOG-0133, A205 unchanged). Cost for an app without a launcher: one request, answered in 0.3 ms (40 ms at worst) by a static host in local, nothing at all in https (`detect()` returns before asking), one round trip on a remote http host; the bound is reached only by a host that does not answer. (b) A launcher that answers AFTER the bound does not redraw the screen under the pilot's hands: the frame's normal notification says « Lanceur détecté : rechargez la page pour l'utiliser. » with the « Recharger » button (four languages, once: key `launcher-found`); the reload starts with the launcher remembered.
- **Cases**: A375 (the answer held 250 ms on a page that remembers « none »: the reports screen shows the pilots block; red before) and A376 (held 1.5 s: the note and its button in the four languages, no redraw by itself, the reload brings the launcher channel). The workaround of A197 (the page is given the remembered state) stays: it keeps A197 about the photo.

## 29 November 2026 — pdf.js is in the suite, no longer on a CDN (Q-0140 lot C, Sécurisation)

- **Decision** (the user, 29 Nov 2026, Q-0140, « Oui aux trois »): the DIRCAM PDF import (Maintenance, ENR 5.7) loaded pdf.js 4.10.38 from `cdn.jsdelivr.net` with no integrity check, and the policy opened `script-src` to that path. The two files of the npm package `pdfjs-dist@4.10.38` (`build/pdf.min.mjs`, `build/pdf.worker.min.mjs`) are now in `shared/vendor/pdfjs/`, checked against the SHA-512 the registry publishes before extraction (`SOURCE.txt` keeps the package, the sizes and the hashes; the licence is beside them; `.gitattributes` forbids any line-ending conversion of them). `shared/maintenance_page.js` imports them from the suite (`PDFJS()`, no network); `tools/csp_policy.py` SCRIPTS no longer names jsDelivr (connect-src keeps it: the world aerodrome base); the launcher serves `.mjs` as `text/javascript` (with `nosniff` another type would stop the module).
- **Advisories read first** (GitHub advisories of mozilla/pdf.js and the npm registry, 29 Nov): 4.10.38 is not in the range of CVE-2024-4367 (fixed in 4.2.67) nor of CVE-2026-16633 (5.6.83 and later only): the version stays as the user wrote it.
- **Case I68** (red before: script-src named jsDelivr; the files, the SHA-256, the page and the policies are checked, with the old list as counter-proof); checked in the browser under the real header: import, worker and the text of a PDF read with no console error.

## 30 November 2026 — js-yaml 4.3.2 replaces 4.1.0 (Q-0140 lot A, Q-0148, Sécurisation)

- **Decision** (the user, 30 Nov 2026, Q-0148: « 4.3.2 (corrige les quatre avis) » — his 29 Nov yes named 4.1.1, which the advisories read first showed still open): `frame/lib/js-yaml.min.js` and `shared/mission_core/vendor/js-yaml.min.js` (two identical copies; every V2 page and the V3 frame read YAML with them, the missions being written by any pilot) are now the `dist/js-yaml.min.js` of the npm package `js-yaml@4.3.2` (the 4.x line, tag `v4-legacy`), checked against the SHA-512 the registry publishes before extraction (`js-yaml.SOURCE.txt` beside the copy; `.gitattributes` forbids any line-ending conversion). Closed: GHSA-h67p-54hq-rp68, GHSA-52cp-r559-cp3m, GHSA-5p4m-2wfm-xmqj, GHSA-2883-xcg3-v3hh (CPU exhaustion by merge keys repeated or chained, and by `!!omap`).
- **What changes for a file**: the same `jsyaml.load` / `jsyaml.dump`, the same global; two default bounds, `maxDepth` 100 and `maxTotalMergeKeys` 10 000, make a hostile document fail with an error (the callers already catch a reading error). The 16 YAML files of the repository (missions, catalogue, workflows) read to the same objects with both versions; no code that imports the library changes.
- **Case I69** (red before: the 4.1.0 file loaded the three hostile documents with no error): the copies, the published SHA-256, the SOURCE note, the three refusals, a normal document and a dump unchanged, no CDN address left.

## 30 November 2026 — jsPDF 4.2.1 replaces 2.5.2 (Q-0140 lot B, Q-0149, Sécurisation)

- **Decision** (the user, 30 Nov 2026, Q-0149: « 4.2.1 (corrige les avis ; contre-épreuve et vérification du PDF du brief) » — his 29 Nov yes named « 3.x », which the advisories read first showed still open, with critical ones): `apps/cpco/jspdf.umd.min.js` (read by `apps/cpco/mission_editor.html`: brief, exercise, operation file) is now the `dist/jspdf.umd.min.js` of the npm package `jspdf@4.2.1`, checked against the SHA-512 the registry publishes before extraction (`jspdf.SOURCE.txt` and `jspdf.LICENSE` beside it; `.gitattributes` forbids any line-ending conversion). The 3.0 and 4.0 releases change nothing for a browser (the only breaking change, 4.0.0, restricts the file loading of the Node build); the calls of the editor (`text`, `setFont`, `splitTextToSize`, `addPage`, `addImage`, `rect`, `line`, `setProperties`, `save`…) are unchanged.
- **Brief checked, produced and readable**: the real editor page (launcher, real header) made the brief of the test mission with 4.2.1 — 2 pages, `%PDF`, the text read back by the pdf.js of the suite — and with 2.5.2 for comparison: the same two pages, the same text lengths (308 and 126 signs).
- **Loading**: unchanged. `mission_editor.html` (a V2 CPCO page, not mine) still loads the library by a script tag when it opens; loading it only when a brief is asked is a change to that page by its owner (four functions test `window.jspdf`).
- **Case I70** (red before: the 2.5.2 file wrote `/JS (x) >> /INJECTED (1)` and let a colour close the string of a free text annotation; with 4.2.1 both stay inside their string).

## 30 November 2026 — the Status block says that reports wait (SOG-0717, the line)

- **Decision** (the ergonomist, via the relay): « 1 signalement non envoyé depuis le {date} » / « {n} signalements non envoyés depuis le {date} », the date of the oldest; only after a FAILED send, never during the first try; « Ouvrir » leads to Signaler (the reason of the refusal is already kept there); French only (SOG-0680).
- **Done**: the list `st.unsent` of the device (`device/signaler.json`) is filled only by a failed send, so « after a failed send » is its own rule; `signaler.js` `unsentLine(c, unsent)` builds the row and gives it to the frame (`ctx.unsentRow`), at every `saveStore` and at the start of the page (`reportsBack(true)` → `flushUnsent(c, true)`: the line, no sending: the retry stays at the foreground and after a synchronisation, as in A407 / A408). `statusItems()` shows the row (`unsentRow`) after the lines of the modules. No dot on the ⚙ (not asked). `frame/app.js` at 6 810 lines (three orphan comments removed).
- **Case A416** (a device with 0, 3, 1 reports kept; captures 390 / 1280).

## 30 November 2026 — faster fixes of the simulator on the ground, asked by a module (SOG-0753)

- **Decision** (the ergonomist, the user's words: « au sol, il faut des relevés plus fréquents sur la vue carte » and « à l'arrêt, pas la peine de refresh toutes les secondes »): the frame offers `ctx.live.want({ everyMs })`; a module (the Map) ASKS, the frame DECIDES (`frame/lib/live_cadence.js`, pure): on the ground with 2 kt or more → the cadence asked (2 s); on the ground under 1 kt on two fixes in a row, in flight, unknown speed or ground state → 5 s; page not visible → 5 s; no request → 5 s. The simulator source only (the GPS and IVAO / VATSIM keep their pace; a GPS lot opens only on the user's answer to Q-0154). The written flight (10 s, 30 m, 50 ft) does not change.
- **Done**: `simTick` re-arms with `CAD?.delay(p) ?? LIVE_SIM` (`p` is the answer of the simulator; null → 5 s); `liveApi` gives `want` and `wanted`; the module is loaded at the start (`frame/sw.js` SHELL). `frame/app.js` stays at 6 810 lines (six pairs of comment lines joined). No request to a simulator in a test: the launcher of the case is a fake.
- **Not done, said**: a request made while a slow turn waits is applied at the next fix (at most 5 s), not at once — a re-arming from `want` would need a guard against two chains of turns for one gain of 5 s at the opening of the Map, which has `ctx.live.last` at once. The speed is the one the simulator gives (`gsKt`), never computed from two positions.
- **Cases** A417 (the bench `frame/lib/test/live_cadence.html`; on a fake launcher with a clock driven by half seconds: 5 s → 2 s → 2 s → 5 s for 0, 3, 0.5, 0.5 kt; no request: 5 s; page hidden: 5 s; request lifted: 5 s).

## 1 December 2026 — the chart review workbench in « Old pages (V2) » (the user, via the ergonomics relay)

- **Decision** (the user: the chart verification workshop — procedures, VFR charts — is to be in « Old pages (V2) »; the ergonomics relay, 30 Nov, kept the three answers below): AeroDB serves the workbench under the launcher route `/__setup/chart-review/`; the frame lists it, it does not carry it.
- **`path` takes a launcher route as it is**: the screen resolves every `path` with `new URL('../' + path, location.href)`, so `__setup/chart-review/` gives `/__setup/chart-review/` from `/frame/index.html`; no `route` field, no new code in the screen. `launcher: true` is the existing flag of a page that only works with the launcher of the workstation (the maintenance page already uses it).
- **Group « Route »**, with the map planner and the map studio: there is no group « Cartes » and one entry does not make one; « Missions » would file a verification tool with the reports. Second choice, if the user prefers the data-tool side: « Maintenance » (which holds the other launcher-only page).
- **Without a launcher, greyed, not hidden**: the line says « … (avec le lanceur du poste) » (the sentence of the other entries), on GitHub, on a phone and on a launcher of the network (`lan`). A hidden entry would tell a pilot on a phone that the workbench does not exist.
- **Labels** follow the file's vocabulary (short nouns, the detail in a parenthesis, « cartes » / « Karten » / « cartas »; « atelier » and « workbench » are not words of this file; « Studio » is the one of the neighbour page).
- **Cases**: A116 (the greyed line in the three applications, the link `_blank noopener` with a fake status of a launcher, the greyed line again when the status says `lan`; the frame draws with the last launcher it saw, so the case forgets it before each pass); K208 knows a listed launcher route (not a file; it must be one `tools/launch.py` serves).

## 10 December 2026 — the chart review workbench leaves « Old pages (V2) » (the ergonomist, via the relay)

- **Decision**: the chart review workbench is not an old page, so its entry is removed from `frame/legacy.js` (Route group); it now lives in Données › Procédures, on the line « Tracés relus » of AeroDB (AeroDB's lot, which leaves with this one). The decision of 1 December (above) put it in « Old pages (V2) » as the best home then; this replaces it.
- **Unchanged**: the launcher route `/__setup/chart-review/` (case K754), the flag `launcher: true` of the screen (the other entry that needs the launcher keeps it), K208 (its list of launcher routes is now empty).
- **Case**: A116 says the workbench is in none of the three states any more — no link, no greyed line, with or without a launcher (it carried the greyed line and the link before); red before. Capture at 390: `A116_390_fr_anciennes_pages_route_sans_verification_des_cartes`.
- **Manuals**: the four administrator manuals still say « Anciennes pages (V2) › Route › … »: AeroDB's lot rewrites that sentence with the new place.

## 1 December 2026 — the fine taxi track after a reload (SOG-0753, the limit it stated)

- **Fact**: the Map draws the aeroplane on the ground, and its trail between two writings of the flight, in a small SVG in memory (`modules/maps/live_view.js`); after a reload only the track the frame WROTE is left (`device/trail.json`, `ctx.live.trail()`), and `frame/lib/trail.js` took a point per NM, per minute, or a turn of 15° over 0.2 NM: a taxi of five minutes was six points, its corners none.
- **Done** (`frame/lib/trail.js`, no line of `frame/app.js`): a fix `onGround === true` makes a point as soon as the aircraft moved `TRAIL_GROUND_NM` = 0.01 NM (about 18 m) since the last point. The frame writes a fix only after 30 m and 10 s, so on the ground it is one point per write — about one every 10 to 12 s at 10 kt, every 10 s on a take-off roll or a landing roll. An unknown ground state (`onGround` absent or null) and a flight are as before: A35 is unchanged. The first fix on the ground after a flight is the first fine point (the track of the roll starts at the touchdown). A stop on the ground adds nothing (no write without 30 m): one point per minute at most, as before.
- **Rounding**: a point on the ground is rounded to **4 decimals** (about 11 m), the others keep 3. Rounded to 3 decimals (about 100 m) a taxi at 10 kt would be a staircase and the step finer than the rounding would mean nothing. The 29 Oct reason for 3 decimals (the track shared with the group, kept in the repository's history) does not hold since the decision of 30 Oct: the track stays on the device, never synchronised, never in a backup. **Decision of the ergonomist (1 Dec 2026): yes to 4 decimals for the points on the ground; the decision of 29 Oct is lifted for them because the track stays on the device.**
- **Condition of that decision (a rule, the ergonomist's)**: the day a track leaves the device — in a report, a share, any export — **it is brought back to 3 decimals at the exit**, every point, those on the ground included. Whoever writes that exit does the rounding there (the track on the device stays as written); there is none today (`device/trail.json` is never synchronised, never in a backup, never in `progress.actual`).
- **Size**: 500 points at most, as before; the thinning (offset from the neighbours' segment) removes the straight taxi points first and keeps the corners. A fine taxi of 15 minutes is about 80 points; the track of a long flight is a few KB more.
- **Case A418** (red before: the same fixes gave two points; the pure function on a taxi at 10 kt with a corner, an unknown ground state, a flight, a stop, a touchdown; then, on a fake launcher whose simulator answers a taxi north then east, the clock driven by the case, the track READ BACK AFTER A RELOAD follows the leg and the corner). The simulator of the case is fake: nothing talks to a real X-Plane.

## 2 December 2026 — the table of the workstation's state is not in a backup (SOG-0754, lot 2; case A422)

Data will keep, between two openings, a table of the state of this workstation by type of document, read from the launcher (`base/scope`, 3 to 5 s for 85 zones; keyed by the `builtAt` of each zone that `base/status` gives): `cache/data/scope.json`, policy `cache` (this device only, never synchronised, no commit; the module already declares `cache/data/`).

- **The decision**: `dump()` leaves `cache/data/scope.json` out, and a `load` drops it from a backup, as for the weather reserve (`cache/weather/`) and the keys: it is read again from the launcher of the device that holds it, so another workstation would show a state that is not its own until a new reading; and the state of one workstation's data folder is not a thing to carry in a file that goes to another. A `replace` load keeps this device's.
- **Why not the other way** (leave it in the backup): harmless in the end (the `builtAt` of the other workstation would not match, the table would be read again), but a backup should hold what the device writes, not what the launcher says.
- **What did not change**: the document is an ordinary `cache` document (`put`, `get`, `evict`; a `put` that changes nothing is not made; no size cap in the frame, the quota of the browser's IndexedDB is the limit, a few dozen KB is far under); the other `cache/data/` files (`coverage.json`, `personal.json`, `route.json`, `journal.json`) stay in a backup.
- **Case A422** (red before: the dump held the table): a table, the coverage and a weather file seeded; the dump holds the coverage and neither the table nor the weather; a `merge` and a `replace` load of a backup that carries a table and another coverage leave this device's table untouched, and the replace takes the coverage.

## 4 December 2026 — the cut of the studio keeps a large space around a short route (SOG-0800, the copy of the V2 pages; case D358)

- **The decision**: `shared/carto/vertical_profile.js` (map studio, map planner, flight and performance planner, performance sheets) looks at a space when its outline crosses the box of the route or holds it, no longer only when one of its corners lies in it. The cost is accepted on the V2 pages (the ergonomist, on the captures).
- **The cost, measured before and after on the same invented set** (12 outlines of 3,000 corners, headless Chrome on this workstation, medians of five runs, two series): on a 200 NM route that **crosses** them, **1,024 and 1,087 ms before, 1,024 and 976 ms after**: the same order, the fix adds nothing there. An outline of 3,000 corners cut by the route nearly always has a corner in its box, so the old code already tested every sample against it. On the cases it used to miss (the outlines hold the box, no corner in it): 1 to 2 ms and **no space** before, 6 ms and the twelve spaces after.
- **No optimisation lot**: reopened if a slowness is reported in the studio.

## 4 December 2026 — an unpublished ceiling is written « ? » (SOG-0801, the ergonomist; case A424)

- **The finding**: a D area whose limits are not published (`lower` and `upper` empty) was written « D 91 FLAT · SFC → SFC »: the one writer
  (`frame/lib/vlimit.js`) read an empty limit as the surface, which is right for a floor (F383) and wrong for a ceiling.
- **The decision**: `limitText(v, upper)` writes an empty **ceiling** « ? »; an empty floor stays « SFC »; a ceiling published as SFC or GND
  stays « SFC »; a text it cannot read is still rendered as it is. `pair(lo, up)` reads `up` as a ceiling. « ? » is a code, not translated.
  Only `upper === true` asks for a ceiling, so that the index a `map` passes is not taken for one.
- **Ships with** the lot of Features that makes these areas visible (SOG-0801), in the same train.

## 4 December 2026 — a procedure read in part with a track is traced and counted (SOG-0822, the ergonomist; cases A425, A426)

- **The finding**: `expandedPath` dropped every record carrying `partial` (SOG-0374, written for the UK SIDs of one point). Approaches read in part
  with a coded and positioned track (the Italian forms, the ILS axes) were neither traced by the Map nor counted in Fuel's distance.
- **The decision**: one function, `procedureUse(rec)` in `frame/lib/flight_path.js` (Features is the file's only writer since 4 Dec, the frame
  reviews; the Map and Fuel read it), says whole, traced, or dropped; `procedureUses(flight, procs)` says what the path did with each chosen
  record (a traced one with or without a dashed leg), for Fuel's three sentences. Traced: the builder of AeroDB sets the common code `point-track` in `partial.read` AND two points at least outside
  the missed approach are positioned. The codes each reader writes are not listed here: they differ from one reader to another.
- **A solid line traces only what was read**: the leg from the last point to the runway, and from the runway to the first point of a departure, is a gap
  (dashed), up to the aerodrome when no runway is chosen; so is a junction with another record without a shared point. Added by Features with the
  relay (condition A of the ergonomist; AeroDB guarantees neither): a record whose `partial.unread` holds `final-path` or `path` joins the runway
  dashed even when it carries the threshold; the threshold after an approach transition whose final is not in the path is dashed (an INA
  transition without a coded final); a point `off_track` is skipped (neither drawn nor measured: AeroDB puts `gap` on the next one). **One rule for gaps in the
  suite**: the unread leg is counted as the straight line, like the gaps of a whole record.
- **Frame's review of a444ea353** (same day; Features writes, the frame reviews; red lines in A425): (R1) the lone transition is known by its
  record (`rk_ === 'appTrans'`), never by its phase: AeroDB serves the points of an approach transition in phase `main` (`withPhases`,
  `frame/aerodb/procedures.js`: `trans` for the SID and the STAR only), so an INA of an eAIP kept a solid threshold. (R2) `procedureUses` counts
  the `gap` of a point too — a junction drawn `direct` between two records read in part carries it, and belongs to both — and a gap carried by a
  shared point belongs to the record that brought it (`gk_`), never to the whole final that replaces the point. (R3) in a traced record, a point
  without a position nor a course is not drawn; the first positioned point after it carries `gap` (rule 5: solid only between two points read
  joined by a leg read). (Minor 1) « at the runway » is the point `RWnn` or a point at its place under another name (a MAPt): with `final-path`
  unread, the leg to it is dashed; the departure the same way.
- **The flight plan files do not change**: a record read in part never enters them. The path traced and counted and the path written are two
  (`expandedPath`, `exportPath`); the writers of `fms.js` take the second by themselves. The names chosen (SID, STAR, approach) stay written, as before.
- **Accepted limit**: `tools/route_engine` is not touched: it still holds every record read in part as not usable for the connection of a route, and
  says « tracé non lu » of it. The automatic choice of procedures does not change.

## 4 December 2026 — the capacity in which a flight follows its mission (SOG-0442, a new field validated by the ergonomist; case A431)

- **The field**: `flight.missionAs`, one of `'mission'` (a pilot on the mission), `'convoyage'`, `'ferry'`; Fuel alone writes it (`CF.FUEL_FIELDS`),
  in the gesture that writes `mission`. Absent or outside the list it reads `'mission'`: written once, in `missionAsOf(f)`; no module re-reads the
  raw field.
- **It never leaves the suite**: no flight plan file, no export.

## 4 December 2026 — the live position carries the indicated airspeed (SOG-0048, the ergonomist; case A434)

- **The need**: the instrument line of a started flight (ground speed, indicated airspeed, heading, altitude) needs the indicated airspeed.
- **The field**: `iasKt` in the fix (`ctx.live.last`, `progress.actual`), knots, the same key as the launcher's answer of
  `GET /__setup/sim/position` (`tools/sim_position.py`, BUGS SOG). That X-Plane gives this dataref in knots is **not confirmed** yet: the
  user's trial in the simulator will say.
- **Unknown is null, never 0**: only a fix of source `xplane` can carry a value; Little Navmap, the GPS of the device, IVAO and VATSIM are
  written null by the frame itself, and so is an answer without the key or with something that is not a number. A 0 read from X-Plane is a
  reading and stays 0.

## 4 December 2026 — the conflicts screen leaves `app.js` (I65, SOG-0678)

- **Why**: `frame/app.js` stands at its ceiling; a lot that adds lines needs room first, and an extraction is a commit of its own.
- **What moved**: the screen `#conflicts` (its texts in four languages, the diff of two versions, the buttons) is
  `frame/lib/conflicts_screen.js`, a classic script (`window.SogConflicts`) loaded at the first opening of the screen like the Settings,
  and kept offline by the service worker. `app.js` keeps the door (`renderConflicts`): load, give the data layer, the translation, the
  escape, the device date and the notifications, and say nothing if the screen was left meanwhile.
- **Behaviour unchanged**: same page, same texts, same writes (`restore`, `conflictSeen`). Cases A92 and A111.

## 4 December 2026 — a launcher that disappears is said by the watch of the frame (SOG-0692, the first point; case A428)

- **Fact** (read again on 581493cf6): the look of the frame every minute and at the return to the foreground only FOUND a launcher; one stopped while
  nothing called it stayed « up » until a gesture of a module or a data pass (a device whose data stay local has no pass at all).
- **Decision** (the ergonomist, via the relay): that look declares « Launcher not answering » when its request fails by the NETWORK. No new text, no new
  block; **no request added** and the minute not shortened: `FD.launcher.detect(lost)` calls `lost()` on the network failure of its one request. An
  answer, even a bad one (500, 404), says the launcher is there.
- **Unchanged**: once gone, the launcher is looked for every 8 s, as for any other way of learning it (SOG-0208).
- **Left to the ergonomist**: a visible mark of a gone launcher, and the redrawing of « with / without launcher » (the user's set of icons).

## 4 December 2026 — Escape on a window of the frame closes that window only (found with SOG-0689; case A430)
- **Fact**: the window of the frame (`modal`: questions, inputs) closed on Escape without taking the key. The frame's own listener, which comes after,
  found no window any more and left the screen under it: a question over Settings closed Settings too.
- **Decision** (the ergonomist, 4 Dec: a separate commit with its own case): the window takes the key (`preventDefault`).

## 4 December 2026 — on a phone, a launcher that disappears is said in words, once (SOG-0692, the second point, the ergonomist; case A428)
- **Fact**: at 390 nothing says « Launcher not answering » in words; the synchronisation button is not in the phone header, the ⚙ only gets a dot.
- **Refused**: the header cartouche (it cut the title of the screen).
- **Decision**: at the moment the launcher is declared gone, ONE floating note with the existing words (« Lanceur injoignable »), not one per 8 s look;
  at its return « Le lanceur répond de nouveau. » (existing words) if the departure was said; the lasting state stays the dot of ⚙; a wide screen
  (761 px and more) adds nothing: its synchronisation button says it. A gesture that needs the launcher shows its own note (reason and « Retry »),
  which takes the place of the departure's: never two notes for the same launcher.

## 4 December 2026 — the detail of a failed read is read on the diagnostic and leaves by « Copy » only (SOG-0828, the ergonomist; case A435)

- **The need**: a pasted page or a saved file that cannot be read says « the detail is in the diagnostic ». That detail is the text of an
  error, which may quote what was read (a pasted page, a file that any pilot writes).
- **The rule** (the ergonomist): ten entries, 200 characters, memory only, painted by `textContent`; « Copy » takes them, otherwise the
  pilot could not pass them on; they are never attached to a report by themselves, never written to a file or to the data repository,
  and they are not in `ctx.diagnostic()`. (A first version kept them out of « Copy » too; the ergonomist changed that the same day.)
- **Done**: `ctx.readFailure(e, { head, file })`, a list of its own in `frame/app.js`; Settings reads it through `readFailures()`, paints
  the line « Failed reads » and adds `readFailures` to the copied text. The refused writes (SOG-0606) are kept as before.
- **One entry, one block** (the ergonomist, reading the capture, 5 Dec 2026): the time at the head of an entry does not separate two of
  them, since the text of an error is free (it may carry a time or line breaks). One rule, `.f-entry` in `frame.css`, for the failed
  reads and the refused writes: a block each, 6 px apart.
- **English names the block**: « The detail is in Diagnostics. », in the new sentences and in the older one of an unknown write failure
  (`causeUnknown`). German (« Diagnose ») and Spanish (« diagnóstico ») already use the word of the block's title; French is unchanged.

## 4 December 2026 — a refused « Save » says the « work not kept » sentence at once (SOG-0828; case A436)

`ctx.memoryOnly(what, e, { say: true })`: the declaration also notifies the sentence of the header pill, in error, and the release
withdraws it. Without `say`, nothing changes (the workshop and the Map hold drafts while the pilot works: no note).

## 5 December 2026 — the rank of the data's place (SOG-0828, Sécurisation; case A437)

`ctx.dataPlace` is a counter, not the setting: a module needs to know that the repository changed, not which one, and a counter
cannot leak a token. It moves in `loadDevice` when the way (launcher, repository, none), the provider, the API address, the
repository or the branch differ from the previous reading; a changed token alone does not move it.
The window event `frame-owner` is dispatched there too, after the transport is plugged, when the trigram or that rank changed: the
ergonomist asks that the numbers of a read leave the screen as soon as the change is known, and the Settings open over a module do
not unmount it.

**Known limit** (to the BACKLOG, the Relay, 5 Dec): when the launcher points its `data/` at another repository while a page is open,
the page does not see it. The launcher only says that there is a `data/`, and whether it is under git; neither value moves, so
`ctx.dataPlace` does not either, and a work not yet written would be written into the new repository. A change of the repository
setting made in the page is seen. Closing it needs the launcher to give an opaque mark of the repository behind its `data/`.

- **7 Dec 2026 — A connection the browser closed is forgotten and reopened once (SOG-0839)**: the user's Fuel screen said « Weather: not checked — could not be read (Failed to execute 'transaction' on 'IDBDatabase': The
  database connection is closing.) ». `open()` kept the connection in `dbP` and forgot it only on `versionchange` and in `reset()`: a connection the browser closed itself (event `close`) stayed in `dbP` and every
  transaction threw until the page was reloaded. Now: `onclose` forgets it like `onversionchange` (`forget(d)` only if `d` is still the connection kept, so a late event never drops a newer one); `begin()` creates every
  transaction (`idb`, `idbKeys`) and, on `InvalidStateError` at creation, forgets the dead connection and reopens ONCE, then fails with an error of ours (`store: true`, message « local store unavailable », the browser's
  exception in `cause` and a `console.warn`). Case A442: the connection closed by the page, the event `close`, and a store that cannot reopen (the browser's text is not the message; the next read works again).
  The screens that quote `e.message` (Fuel's weather line, `wxFail`) must say their own sentence for `e.store` in the four languages: Fuel's (frame/ does not write that sentence).

- **7 Dec 2026 — A test page never erases the application's database (SOG-0840, priority)**: the user wrote « relance du lanceur … mais toujours pas d'erreur. tous mes settings locaux ont sauté. je remets tout… »
  right after the error above. `FrameData.reset()` closes and ERASES `sogFrame`; the bench pages served with the application (`frame/store/test/*`, `frame/aerodb/*`, `modules/maps/test/`, `modules/missions/test/`)
  call it on the SAME database and the SAME origin (the launcher's). It is a hypothesis for his case, not a fact (nobody read his browser). Chosen, the cheapest that cannot be forgotten: (a) the page chooses its
  database before the script (`window.SOG_FRAME_DB`, a name `sogFrame-…` only, else ignored) and the broadcast channels and the synchronisation lock take the same suffix, so a bench page and the application on one
  origin do not talk to each other; all ten pages that load `frame_data.js` name `sogFrame-test`; (b) `reset()` refuses the application's database unless the caller names it, so a page that forgets (a) fails loudly
  instead of erasing; the three cases that play the application call `reset({ erase: 'sogFrame' })`; (c) NOT done: refusing to serve the test pages on the launcher — with (a) and (b) a test page on the launcher
  cannot reach `sogFrame`, and Essais' ports and the static server keep serving them unchanged. Left as it is, and told: `frame/lib/test/sw_update.html` deletes the caches `sog-frame-*` (the shell's, not data) and
  `frame/settings/test/pilot_tokens.html` removes `localStorage` `sogFrame:tokenExpiry` (the marker of a token's expiry): they belong to the same family and are for the sessions that own them. Case A443.

## 7 December 2026 — SOG-0841 (1): three reads of files of `data/` are bounded in size (case K1460; Sécurisation, relecture before code)

- **Why.** The lot 1 of SOG-0841 lets six brief reads of the launcher run beside a long job (up to `MAX_READS` = 6 at a time). Three of the files they open are files of `data/` that
  any pilot can write, and were read with `json.load` and no bound: `airline/fleet.json` (`aircraft.fleet_codes`), `sia/base/fr/<cycle>/aerodromes.json` (`vfr.base_icaos`) and the
  `_state.json` of a cache of VAC (`vfr.read_state`). Alone they were already there; six at a time they are worse. They are bounded first, in their own commit.
- **The bounds.** 1 MiB (1 048 576 bytes) for the fleet and for `_state.json` (`MAX_FLEET_BYTES`, `MAX_STATE_BYTES`); 20 000 000 bytes for the base of the French aerodromes
  (`MAX_BASE_BYTES`, the bound of `MAX_INDEX` of `tools/regen/proc.py`). `os.path.getsize` before the open; **a file at the bound is read, one byte more is not** (case K1460 tests both
  sides, each bound, on files padded with spaces so that only the size can refuse them). Failure is closed, as in `_db_codes` and `_index_of`: `[]`.
- **What the user sees if a real file is over its bound.** `fleet_codes` gives no fleet (`aircraft/status` then has no fleet type to require: its fleet check passes); `read_state` gives no « not published » aerodrome (the
  cache of the cycle reads as if every aerodrome were still to take); **`base_icaos` gives no base: `vfr/status` says « no-base »** — whoever sees « no-base » with a base of the French
  aerodromes on the workstation should look at the size of `data/sia/base/fr/<cycle>/aerodromes.json` first. The real file was not measured (no session reads the `data/` of the user);
  the bound is the one of the indexes of the procedures.
- **Not changed.** `vfr/fetch`, `vfr/build` and `aircraft/*` use the same three functions and get the same closed failure.

## 7 December 2026 — SOG-0841 (2): five reads of the launcher run beside a long job (cases K1461, K1462, L250, D372)

- **Why.** The launcher holds one job at a time; a read asked while a long job runs got a 409 « busy ». The Map asks `vfr/circuits` once per mount (a 409 left it with no circuit for the whole mount),
  Données asks `proc/status`, `vfr/status` and `aircraft/status` when it opens (a 409 left three lines unread), and a base of Little Navmap is read by `proc/lnm`. All five only read.
- **The lanes** (`tools/regen_jobs.py`). `vfr/circuits`, `vfr/status`, `aircraft/status`, `proc/status`, `proc/lnm` join `PARALLEL` (and `READ_ONLY`, so they are not journalled as « last work »).
  **Rule: a verb is PARALLEL only if it writes NOTHING, not even a cache; every verb of PARALLEL is READ_ONLY with no exception** (K1461 reads both lists by `ast`; K1462 plays the six reads through the
  jobs of the launcher on an invented tree and compares the tree — directories, sizes, times — before and after). Each verb was read line by line by Sécurisation.
- **`pdf/status` fixed on the way.** It was PARALLEL but not READ_ONLY: a read beside a job wrote `data/local/last_results.json`. It is now READ_ONLY (red before: K1462 found the journal changed).
- **The client** (`frame/lib/launcher.js`). The five reads and `pdf/status` join `LAUNCHER_READ_ONLY` (they do not wait ≤ 4 s for the send of what waits in `data/`); A250 and K1461 keep the client list equal to
  `READ_ONLY` minus its one named exclusion (`stats/output`). `modules/data/setstate.js` no longer refuses itself the read while the page runs an operation (`busyNow()` guard removed): the launcher serves it.
  That removal has no red-before case of its own: a bench could not make `busyNow()` true at the opening short of driving a build of the page (a running job given at the opening broke the opening of the screen of the bench); it is read in the diff.
- **`weather/world` stays apart.** Its `run` calls `_migrate` (moves and deletes folders) BEFORE the `status` branch, and a lane is a key (set, verb), not an action. A distinct `weather/status` verb, with `_migrate`
  moved out of the read, is a card of its own.
- **Facts to know.** `MAX_READS` is 6: Données opens with `base/status`, `base/cycle`, `pdf/status` plus the three above = six; the Map's `vfr/circuits` is then the 7th and still gets a 409 « busy » if it
  arrives in the same moment (the page keeps its closed failure: no circuit). `proc/lnm` duration was not measured: it may hold a slot up to `READ_ORPHAN_S` + `READ_GRACE_S` = 150 s (a bound only if a measurement
  on a real base of Little Navmap says it matters; not done, no session reads the base of the user).
- **Cases.** L250 and D372 play the real client against a fake launcher whose lanes are read from `tools/regen_jobs.py` (any job outside PARALLEL is refused 409 while a long job « runs »); red before verified on
  the old lanes (Données: the lines never leave « busy »; the Map: no circuit).

## 7 December 2026 — SOG-0841 (3): the compiled file read by `vfr/circuits` is bounded (case K1463; condition of Sécurisation for the commit (2))

- **Why.** `vfr/circuits` now runs beside any job, at each mount of the Map. It calls `vfr_circuits.compiled_sha(data)`, which did `json.load` on `sia/vfr/<ICAO>.json` with no bound: a file of several GB written by a pilot
  was enough to bring the launcher down.
- **The bound.** `MAX_COMPILED_BYTES` = 2 000 000 (that of `MAX_BUILT_BYTES` of `tools/regen/vfr.py`). The file is read in ONE bounded read of `MAX + 1` bytes: more than `MAX` is refused (closed failure: `None`, the
  fingerprint is « unknown »). No `getsize` first: reading `MAX + 1` leaves no window between the size and the read. K1463: a file of exactly 2 000 000 bytes is read, one byte more is not.
- **Not changed (reserve of Sécurisation, for later).** `proc/status` re-reads `_index_of` (≤ 20 MB) for every State and every cycle folder; to be memoised by folder within one call. The note on the seventh read
  (the Map's `vfr/circuits` after the six of Données) and on the 150 s of `proc/lnm` stay in the SPEC.

## 7 December 2026 — SOG-0841 (4): a trapped compiled file is set aside alone, not the whole `vfr/circuits` (case K1464; reserve of Sécurisation on the commit (2))

- **Why.** `vfr_circuits.compiled_sha` caught `(OSError, ValueError)` only. A file of `sia/vfr/` holding `[1]` (valid JSON, not an object) raised `AttributeError` at `.get`; two million `[` raised `RecursionError`.
  One trapped file made the whole verb `vfr/circuits` fail: the layer of the circuits went mute for every aerodrome.
- **The fix.** The file is read by `safe_json.read` (the one bounded reader of the data repository, SOG-0468: size checked before and during the read, never an exception, `RecursionError` included): a trapped file gives `None` (no fingerprint) and the next aerodrome is still read. K1464 plays a list, a string and a file of two million `[`, then a neighbour. *(First written with its own `except (…, AttributeError, RecursionError)`; the ratchet K469, which refuses a new own guard around a `json.load` in `tools/`, found it in the full sweep, and the reader of the repository does the same job.)*

## 7 December 2026 — SOG-0841 lot 2 (1): a job the page starts without a gesture cedes to a gesture, and resumes alone (cases K1470–K1476; Sécurisation OUI on three points, with conditions)

- **Why.** `ground/fetch` (started by the page after every read of the procedures of an aerodrome) and `base/update` of the zone `nat` (started at the opening of a screen) hold the single slot of the launcher
  with no gesture of the pilot behind them. A gesture asked meanwhile got 409 « busy » (a route computation during the NAT update; any button of Données during the ground reading). They must cede, like the world
  synoptic (SOG-0525, `Jobs._yield_auto`), without saying anything failed and without leaving a half-written file, then resume alone.
- **The mark.** The POST of `regen/job` may carry `auto: true` — read only as the boolean `true` (`a.get('auto') is True`, one place in `tools/launch.py`; « true », 1, a list are not it). It counts only for the closed list
  `AUTO_OK` = `ground/fetch` without `dry` and `base/update` of exactly `{ zones: ['nat'], personal: [], fetch: true }`, **judged on the normalised arguments** (after `check()` and the personal-use guard), never on the raw
  JSON (`regen_jobs.auto_allowed`, K1474 plays every other shape). Anywhere else it is ignored in silence: an ordinary job, never preempted. The flag makes only its own job cede; it is copied nowhere (not in `args`, not in
  a view, not in the journal). Until the page sends it (lot 2 commits (2) and (3)) nothing changes.
- **The yield** (`Jobs._yield_auto(key)`). Unchanged for the synoptic. A job started without a gesture (`auto`, or a resumed one) never makes another cede: it gets « busy » (the page takes it for « not now »).
  A route computation (`SIDE`) beside an automatic `ground/fetch` (`BACKGROUND`) still runs aside and does **not** make it cede (SOG-0206 kept; K1471). The wait for the end of the cession is 8 s, 20 s while the job writes
  (shield), then the 409 of today — never an unbounded wait.
- **What the ceded job says.** State `cancelled` with `yielded: true`, result `{ ok: false, reason: 'yielded' }` — not an error, not the stop of the pilot (« Arrêter » stays `cancelled` without `yielded`, K1472).
  No entry in `last_results.json`; `ground.fetch` does not write `reason: 'cancelled'` in `data/local/ground_state.json` (the page said « Sol non lu : <raison> » from that file: the sentence to avoid). A job that had
  finished its writes ends `done`, even if the place was asked: `cancelled` + `yielded` is never produced for finished writes.
- **The resume queue** (`Jobs.queue`, memory only, lost at a restart of the launcher). One entry per (verb, normalised arguments), at most **8** (the oldest gives up), **5** cessions per request (the sixth gives up), **15 minutes**
  on a **monotone clock** (`Jobs.clock`, simulated in the cases). `Jobs.resume_tick()` (a thread of the launcher calls it every 0.5 s while the queue is not empty; the cases call it by hand) starts the oldest ready entry when
  the slot is free, nothing is held, and a quiet window has passed since the last start or end of a job: **10 s for `ground/fetch`** (Overpass), **3 s for `base/update` nat**; and, for `ground/fetch`, never less than
  `OVERPASS_GAP_S` = 10 s after the previous Overpass request, even after repeated cessions (the 30 s floor `MIN_GAP` does not apply to a resume: this is the only rate bound). The entry restarts **through `start()`** (check,
  personal-use guard, lanes): an entry whose check fails is dropped without being started. A restart is a NEW job (`resumedFrom` = the ceded one); a duplicate start of the same request fills the queued entry.
- **What the page reads.** `view(id)` of a ceded job answers `{ state: 'cancelled', yielded: true, queued | resumedAs | gaveUp }` **even after other jobs took the place** (`Jobs.ceded`, 32 records): the client follows
  `resumedAs`, waits while `queued`, and takes `gaveUp` for « busy ». *This differs from the first design* (which polled `regen/job` without id for a job whose `resumedFrom` was the old id): the no-id read returns only the
  current or last job, so a gesture job would have hidden the resumed one. `POST regen/job/cancel` with the id of a queued origin removes **that entry only** (same id pattern as before; an unknown id: 410).
- **No half-written file** (`Job.shield()`, a context manager; K1473 at three instants). The writes of `ground/fetch` (the file, the index, the commit), of the NAT fetch (`nat_past.json` **then** `nat_tracks.json`, under
  `_NAT_LOCK`) and of the install of a zone in `base/build` are inside a shield: a cession does not cut them, it waits. Entry: one last test of the cession, `Cancelled` with nothing written if the place was already asked;
  not nestable; the exit is in a `finally`. A stop by the pilot does not refuse the entry (as before: an install that has its files finishes).
- **The helper thread** (`regen_jobs.helper_call`, `Job.wait_for`). The network read of `ground/fetch` (Overpass) and of the NAT fetch (FAA) runs in a daemon thread that the job waits for by 0.1 s steps watching the stop: a
  cession ends the job within 0.1 s, the late answer is **kept in memory 120 s for the same request** and taken back by the resume (one request in all, K1472). The thread only reads: no file, no lock (`_NAT_LOCK` is taken
  by the job, in its shield). **At most one live thread per verb** (a request for another thing waits for it; one for the same thing takes its answer): five cessions are not five requests nor five times `MAX_BYTES` in memory
  (K1476). The retry pauses of `ground/fetch` are interruptible (`Job.pause`); the tests still replace `SLEEP`.
- **No request once the place is asked** (review of Sécurisation on c886b1069d14; case K1477). A cession during the pause between two attempts of `ground/fetch` (after a 429 or a 5xx) ended the pause, and the
  loop then called the helper again: a second Overpass request left a few hundredths of a second after the refused one, the wait of 8 s / 20 s skipped. `helper_call` now refuses to START a request when the stop
  is already set (`Cancelled`, nothing sent), for every verb that uses it. Overpass is asked once in all.
- **Written reserves of Sécurisation (not blocking).** (a) The resume sets aside the 30 s floor `MIN_GAP` of `ground/fetch` for the same request; `OVERPASS_GAP_S` (10 s) counts from the START of the last job
  of the verb (`net_last`), not from the last request really sent — acceptable because the resume takes back the answer of the helper thread instead of asking again. (b) An answer kept for a request
  that gave up is freed by `helper_purge` after `HELPER_KEEP_S` (the resume loop runs until none is kept), no longer only at the next call of the verb; the late answer of a request stopped by the
  pilot (no queue entry) is still freed at the next call of the verb. (c) `cancelled()` is False inside a shield: an « Arrêter » of the pilot during the install of a zone (`finish`) or the writes of the
  ground no longer cuts them — as before the lot (an install that has its files finishes), kept on purpose.
- **Not done here.** The client (`frame/lib/launcher.js`, following `resumedAs`, bound 10 min) is the commit (2); the two call sites in `frame/aerodb/aerodb.js` (`auto: true` at `readGroundAfter` and at `natEnsure`
  without `force`) the commit (3), by AeroDB; the Sol sheet of the Map needs a « pending » state of its own for an abandoned reading (asked of the ergonomist): until then an abandoned reading says what the sheet says for
  « nothing read ».
- **Red before.** K1470–K1476 cannot run on the old launcher (`Jobs.start` has no `page_auto`, `Job` no `shield`): their red is a `TypeError`, not a behaviour; the behaviour before is the 409 that K1470's second half
  (an ordinary job) still gives.

## 7 December 2026 — SOG-0841 lot 2 (2): the client follows a ceded job to the job that resumes it (bench A29)

- **What.** `frame/lib/launcher.js` `follow()`: when the poll of a job reads `cancelled` + `yielded` (the launcher ceded it to a gesture, lot 2 (1)), the call does **not** return: it keeps its promise pending, polls the
  ceded id (the launcher answers for it even after other jobs took the slot: `queued`, then `resumedAs`), switches to the id in `resumedAs` and returns the final view of THAT job as if it were the first (the progress starts
  again). The code of the pages (`fetchGround`, `natEnsure` and their revalidation of the cache after a success) is unchanged.
- **Bounds.** `YIELD_FOLLOW_MAX_MS` = 10 minutes waiting for a resume; `gaveUp` (the launcher dropped the request), the bound, and a ceded job the launcher forgot (410) all return `{ ok: false, status: 409, reason: 'busy' }`, the
  answer both call sites already read as « not now » (ground: silent; NAT: `{ busy }`) — never a failure sentence. An abort of the caller's signal stops the following and posts the existing `cancel` with the id being
  followed: for a request still in the queue that id is the ceded one, and the launcher drops that entry only.
- **The screen sees nothing.** `onProgress` is not called with the `cancelled` state of a cession (no « cancelled », no failure), only with the progress of the resumed job.
- **Bench.** A29 plays a fake launcher that cedes: followed to the resumed job and its result (red before: the old client returned `cancelled`), no `cancelled` handed to the screen, `gaveUp` → busy, forgotten (410) → busy,
  abort → one `cancel` with the id of origin, ten minutes → busy (the clock is shifted). Red before: the 6 new assertions fail on the client of the commit (1) (the 63 others pass).

## 7 December 2026 — a strict reader shared by `tools/`: `safe_json.loads_strict` (K469 lane (b), the relay; case K1490)

- **Why.** The chart pages of the Map (`tools/aero_charts.py`, lot 2 of the Map) need a reader that refuses what `json` accepts in silence: a repeated key (the last one wins), NaN / Infinity, a number that
  overflows to an infinite float (`1e999`), a nesting deeper than the file allows. It had its own `try … except RecursionError` around `json.loads`: the ratchet K469 refuses a new own guard in `tools/`, and the
  relay decided that its list `LEGACY_JSON_GUARDS` does not grow. The strict reader goes where the bounded reader already is (SOG-0468).
- **What.** `loads_strict(raw, limit, *, depth=64, refuse_text=None)` → `(value, reason)`, never an exception. `raw` is bytes (strict UTF-8, no byte-order mark) or a text (counted in UTF-8 bytes). One distinct,
  stable code per refusal, kept as they are by the callers (the same codes as the reader of the chart pages): `too-large` (over `limit`, a bound that is not a non-negative integer, a value that is neither bytes
  nor text, memory), `bad-encoding`, `bad-json`, `duplicate-key`, `non-finite`, `too-deep` (levels under the root, the root at 0; also the nesting that would raise `RecursionError`), `bad-char` (the caller's
  predicate, true for a key or a string it refuses: control or bidi characters…). It reads, it does not validate a shape: each caller checks its own fields after.
- **Not done here.** The call in `tools/aero_charts.py` is AeroDB's (its commit on top of this one changes only the call); `read`, `load` and `loads` are unchanged.

## 9 December 2026 — the list of proposals says when it is partial (SOG-0853)

- `AeroDB.suggest` returns a `state` with its proposals (`ready`, `loading`, `incomplete`: 4775754a1) and no screen said it, so a partial list read as « this aerodrome does not exist ». The list of the aerodrome field
  (`frame/lib/suggest_list.js`, `ad_field.js`) now ends with a line that cannot be chosen: « Lecture des terrains en cours… » while zones are read, « Certaines zones n'ont pas pu être lues : liste incomplète. » when one
  failed, nothing when ready. The field had no words for these states and AeroDB has none: the two sentences are new, in the four languages, in `suggest_list.js` (`SUGGEST_STATE_TEXT`, `suggestNote`) so that the
  Map's search takes the same words.
- The line is an option made disabled (`aria-disabled`), not a button: the list stays a listbox for a screen reader, the arrows skip it, a click or a tap does nothing. Its two paddings are set by the code that creates it
  (the block cannot count on the style sheet of the screen that hosts it: Fuel, Aircraft, Missions and the Map each style their own list).
- **Asked again, bounded.** `aerodb` emits no event when its zones are read, so `createAdField` asks again each second, while the same list stays open on the same field and the same text (`list.live`), 60 times at most;
  the pending retry is replaced by a keystroke and ended by closing the list, `stop()` or the screen going (a timer that reacts to the absence of an event, justified here and protected against the write: a redraw
  only when the answer changes the list). `incomplete` is not asked again: a zone that failed will not read better a second later. After the 60 tries the line stays as the last answer drew it.
- Bench `frame/lib/test/suggest_state.html` (a made-up aerodb that returns each state), case A454; red before: the exports `SUGGEST_STATE_TEXT` and `suggestNote` did not exist.

## 9 December 2026 — the icon `overlay`: « Superposer » / « Retirer » (SOG-0850)

- The cards of the aerodrome sheet and of the flight panel put a chart over the Map and take it off. No icon of the set said it: `map` is the Map tab (drawn by the user for « open the map »), `layers` the Layers button.
  The ergonomist's sketch: two offset squares, the one behind (up, right) dotted, the one in front (down, left) solid.
- **One name, two states.** `overlay` is in the outline set (« Superposer ») and in the filled variants (« Retirer ») under the same name: `svg('overlay')` and `svg('overlay', { filled: true })`, the mechanism the tab
  icons already use, so a screen switches by the flag, not by a second name. Filled: the front square is filled with `currentColor`, the dotted line keeps its stroke (it stays dotted: `fill="none"`, width 2).
- Drawn on the 24 × 24 grid, stroke 2, round caps; the dots are a dash pattern `0 3.55` with round caps (dots of the stroke's diameter), the part of the square behind that the front one covers is not drawn. Case A455.
- **10 Dec 2026 — frame/app.js goes under its ceiling again (I65; V3 Frame)**: the file had grown to 7,086 lines for a ceiling of 6,810 (kept pages, the version line, the report seed: SOG-0874, 0876, 0878). The cut, with no change of behaviour: the surveillance of the long tasks and the profile of the page (SOG-0430, 273 lines, which only needed the list of routed addresses) went to `frame/lib/long_tasks.js` (`longTasksOf(routes)`), and the list of the files of every module to keep at installation went to `frame/lib/module_files.js`; both are in the service worker's list of kept files and loaded by the frame at startup. `window.SogFrame.longTasks / profiler / setProfiler` and the Diagnostic block read the same figures. The kept pages stay in app.js: they share the route's state (`current`, `kept`, the pane), and a cut there would have changed behaviour. `modules/keepdemo` got its three documents (case I6).

## 10 December 2026 — the watcher of the controllers online (SOG-0381 lot 2, frame side)

- **One reader, one calculation**: the frame reads the two streams (`frame/lib/atc_watch.js`, `ctx.atc.last()` / `on()`); the Map no longer reads them. The geometry is Features' only (`announceOf` in `frame/lib/airspace_entry.js`); the watcher reads, waits, remembers what was said and notifies.
- **A list too heavy is a state, not a silence** (SOG-0381 + Q-0375, 11 Dec 2026; the launcher's contract fixed by Securisation): the relay answers « too big » by a 413 with `X-SOG-Reason: toobig` and no body (`X-SOG-Cap`: its cap, 12 MiB), « big » by a 200 with the whole body and `X-SOG-Big: 1`; the watcher reads those headers with their exact values only and the cap as an integer between 1 and 64 MiB, else null (the warning then says « too large » without a figure). `ctx.atc.last().net[ivao|vatsim]` = `{ state: ok | big | tooBig | broken, bytes, cap }`; `last().ok` stays; a `tooBig` network has no item; `broken` (offline, relay absent, another error, an encoding refusal (502 `encoding`), a body that is not JSON, a parser that threw) says nothing. One note per state, network and flight (outside a flight: per opening of the suite), the network name from a closed list, never a received text; « big » is an information with the size of the body read, « too big » a warning with the cap of the launcher. The Map's line under the case « Contrôleurs en ligne » (Features) reads `net[r].state === 'tooBig'`. The size is written by ONE function of the frame (`frame/lib/size_text.js`), which the Settings kit calls: the watcher cannot wait for a Settings script.
- **When it runs** (the ergonomist): only with the layer wanted by the pilot (`device/atc.json`, so it is known with the Map not mounted and after a reload) AND the page visible AND (a flight started OR the Map mounted, which declares itself with `ctx.atc.announcer()`). Layer off: no timer, no request, no position subscription. The only timer is the next turn in 90 s, set after a read; every other wake-up is an event (the switch, the visibility, a fix, the Map arriving or leaving).
- **Who says what**: with an announcer (the Map mounted) the watcher reads for it and says nothing; the Map says its own. Without one, during a started flight, the watcher says what `announceOf` returns, once per key (`ctx.atc.told`, emptied when the flight changes), at most 4 per calculation, with a touch that opens `#maps?view=w,s,e,n`.
- **« Opened »**: the keys present in this read and absent from the previous SUCCESSFUL read of the same network (the first read opens nobody); passed to `announceOf` and emptied once it has answered.
- **A floor of 15 s between two reads** (Security): whatever wakes the watcher (the switch, the Map, the visibility, a fix), no new read before 15 s after the start of the last one (`readAt`, never reset by `want(false)`); a due read inside the floor waits for what remains of it on the same single timer. A parser that throws does not leave the read unkept (that made every wake-up read again): no controller, `ok` false, the read kept; `last()` is frozen; the memory « already said » is capped at 500 keys; a view outside ±180 / ±90 has no touch.
- **Untrusted**: the streams (parsed by `atcParse`, never kept whole), the result of `announceOf` (key ≤ 80, text ≤ 300, a view of four finite numbers or none), the fix. Background requests to `api.ivao.aero` and `data.vatsim.net`, hosts already open to the frame: Security reads.

## 10 December 2026 — the wait of a page takes no room once the module is in the view (A110, after SOG-0887)

- **The fault**: `page_wait.js` puts its title (and, after 300 ms, « Chargement… ») in the view and removes them with a `MutationObserver`, i.e. one microtask after the module's node arrives. A module that measures its blocks in `mount()` (A110, rule 22: nothing moves when a block arrives) therefore measured them 59 px lower than at the next frame: a state never painted, but a real offset all the same, and the case was red from a8d956dd1b.
- **The fix is the page's, not the case's**: `.f-wait:not(:only-child) { display: none }` in `frame.css`. The wait is out of the layout the moment anything else is in the view, not when the observer runs; the observer stays (it removes the node). No timer, no write.

## 10 December 2026 — a page that is not kept never shows an empty view (SOG-0887)

- Between the tap on a tab and the first paint of the module (import, reads) the view was empty. `route()` now calls `FramePageWait.reset(view, label, t)` where it used to call `view.replaceChildren()` (the same line: `frame/app.js` is at its ceiling): the title of the page is posed at once (visually hidden on a phone, whose header already carries it: `html.f-titled`), and the line « Chargement… » (the word of the frame: « Chargement… / Loading… / Wird geladen… / Cargando… ») only if the view still has no module after 300 ms, so a fast mount never flashes it. It goes when any other node arrives (the module, a load error, a kept page resumed). The only observer reacts to that arrival and writes nothing else. Frame screens (help, settings…) have no label and keep the plain clear. Case A488 holds the module's file and reads the title, the line 300 ms later, and the clean view once the module comes.

## 10 December 2026 — « Chargement… » never lasts forever (SOG-0892)

- **The fault** (the ergonomist, on SOG-0887: « jamais une attente sans fin »): a module is imported with nothing but `onload` / `onerror` behind it; a file that answers neither yes nor no left the title and « Chargement… » for as long as the browser waited (minutes).
- **The bound**: `FramePageWait.reset(view, label, t, giveUp)` starts a second timer, `BOUND` = 12 s, which the arrival of any node in the view (the module, the card, a kept page) cancels together with the line's. At the end `route()`'s `giveUp(id, view)` raises `navSeq` and hands the view to `loadFailed` with the error `timeout`: the EXISTING card of SOG-0267 (the cause in clear, « Réessayer », details, copy), no word changes. Raising `navSeq` is what makes a late answer harmless: `route()` already returns when its token is not the current one, so the module that finally comes mounts nothing and there is never a second screen; « Réessayer » calls `route()` again, whose import joins the request still in flight (the browser keeps one per address).
- **The probe is bounded too**: the card reads the address to say why (`fetch(href)`, 4 s through `FramePageWait.probe`, also for its 5 s retry loop); on a silent network the card would otherwise wait for that read before it appeared. The line is shown for at most about 16 s, never 'for ever'.
- **Not covered, said**: the screens of the frame itself (help, roadmap, settings, recette…) have no wait line (SOG-0887 gave them none), so their `need()` loads keep the plain empty view until the script answers; they use the same card on failure. Not in this lot.
- **app.js**: net −2 lines (the two three-line `fetch(href, { cache: 'no-store' })` of `loadFailed` become the one-line `probe`, paying for `giveUp`).
- **Case** A490 (red before: no card, the wait stays): the module file held, the bound shortened by the case through the setter of `window.FramePageWait`; the card after the bound, one card, nothing of the wait under it, « Réessayer » in the language; the file answering late shows no second screen; « Réessayer » loads the page. Four languages, 390 and 1280.

## 10 December 2026 — The screens of the frame never show an empty view (SOG-0893)

- **The fault** (the ergonomist, 10 Dec: « jamais de vue vide » for every page; the Recette is the page the user opens most on a phone): Recette, Réglages, Aide, Feuille de route and Signaler load their script on demand (`need()`); until it answered, the view (or the overlay over the module that is open) stayed empty. SOG-0887 and SOG-0892 had covered the modules only.
- **The treatment** is the same, with no new word: the title at once, « Chargement… » after 300 ms, then the bound (12 s) and the existing card of SOG-0267 with « Réessayer ». `showDoc` (help, roadmap, recette, signaler) and `renderSettings` pose it on their box, so it is the same whether the screen opens in the view (page opened on its address) or in the overlay over a mounted module (`openOver`).
- **One table of titles**: `FramePageWait.TITLES` (settings, help, roadmap, recette, signaler). The scripts of the screens read it for their own `T.title` (settings.js, help.js, roadmap.js, recette.js, signaler.js), so the title put during the wait is, by construction, the one the screen carries once mounted; the four languages are written once, in `page_wait.js`. **Help** shows the manual's own heading once mounted (« Pilote — manuel »): its wait carries the name the frame gives the screen (« Aide », the word of the header button).
- **Réglages** used to answer a failed load with a floating note and an empty view; it now uses the card, like the others (`renderSettings`).
- **app.js**: +3 lines net on the stack (two `reset` lines, one of them in `showDoc`; `giveUp` takes the id of a screen: `device` is the Réglages; the card reads the address of the screen's first script).
- **Cases** A491 (Recette), A492 (Réglages), A493 (Aide), A494 (Feuille de route), over a mounted module, and A495 (Recette opened ON its address), each in four languages at 390 and fr/de at 1280, red before: the script held; the title (the table's) at once; « Chargement… »; the bound shortened by the case; one card; the late answer shows no second screen; « Réessayer » loads the screen with the same title.

## 10 December 2026 — `frame/lib/csv.js`: one CSV reader for the modules (SOG-0521 (2), the ergonomist's order)

- **Why**: the factorisation of the readers of X-Plane files found two hand-written CSV state machines in JavaScript (`parseWindows` of `modules/stats` and `parseCSV` of the V2 landing dashboard), the 64 MB bound written three times, and a `.gz` read whole before the size check. The fuel measures to come (SOG-0888) need a reader too.
- **Where**: the frame, `frame/lib/csv.js` (several modules use it), pure, with a bench `frame/lib/test/csv.html` and the case A496. The reader of the journals (`modules/stats`) moved onto it with the agreement of its writer, on four conditions (bounds kept, phase never guessed, edge cases of the old reader replayed first, entry in the stats DECISIONS); see there.
- **Replay**: the bench holds the 25 edge cases of the old journal reader as recorded results (same result, same message) and reads the landing dashboard's `parseCSV` live from its page (V2, untouched): same on the nine shared cases, and four differences said as such (a CR-only file is one glued row there, the BOM stays in the first name, a tab file is one column, an open quote is accepted).
- **Only change of behaviour for the journals**: the separator is counted outside quotes; a small `.gz` that swells is cut at 64 MB while it decompresses.
- **Not done**: `modules/aircraft/sheets.js` and `modules/report/module.js` still read their journal with `f.text()` before `parseWindows` (no `.gz`, no size bound before the read); moving them to `readTextFile` is the next step and belongs to their writers.

## 10 December 2026 — a failed load names the file at fault (SOG-0900)

- **Cause of the report** (SIG-831df983d9): the browser's « Failed to fetch dynamically imported module » names the head module only. Fuel's `module.js` answered 200 while one of about sixty static dependencies did not; the card could say nothing more, and the retry under a new address (SOG-0631) cannot help a dependency (its address does not change).
- **Decision**: `FramePageWait.blame` reads the import graph again, at the failure only (3 s at most, one wave per level, same site), and names the first file at fault — no answer, `HTTP 500`, `served as text/html` — on a secondary line under the card's sentence (the sentence stays the card's own) and in the details (`files:`). Reading the file's text for its `import … from` lines at the head of a line is enough (formatted sources); `import(…)` and `export const x = '…'` are not followed.
- **« launcher: none »**: the start waits 600 ms for the status request and never asked again on an http page; the card of a failed load now searches the launcher again every 5 s (its answer reloads the screen). Not established: why the first request failed (a launcher busy or restarting is the only reading the code gives).

## 10 December 2026 — a synchronisation that no longer leaves shows (SOG-0911, after SOG-0902)

- **Fact** (SOG-0902, section A of the finding): with the launcher transport a pass is `ok` once the batch is written into the workstation's `data/`; the git exchange (`T.exchange`) failing, or never running, changes neither `ok`, nor `lastError`, nor the button. « Up to date, 3 min ago » and commits that had not left for days were both true.
- **Decision**: the signal is not the pass but the launcher's own count. The reading of `sync-status` that the frame already makes (`askState`: load, every minute, after a pass) feeds `FrameData.noteSyncStatus`; `status().late` is `{ waiting, behind, sendAt, pass, stale, behindStale }`. Past 24 h with something waiting the button takes the state `pending` (the same orange as a queue) with the sentence of the fact; one notification per sense per load. The 24 h is `FrameSyncLate.LATE_MS`.
- **The date of the last successful send** is the launcher's `lastPush` (asked to BUGS: `sync.json` is overwritten at each pass); without it, the pass that pushed; without either, the age is counted from the last pass, and the card says « inconnu (dernier passage : …) » rather than inventing a date.
- **`behind`** is the remote's count at the last fetch: when the launcher says the fetch failed (`fetchOk: false`) it is not said (a wrong number is worse than none).
- **The words follow the transport** (the ergonomist, same day): the card says the repository first, the device second. `FrameSyncLate.form(launcher, exchange, late)` gives `direct` (token, no launcher: one step, « to send to the repository », « Last send to the repository »), `exchange` (launcher, exchange on: « Repository: … » line, « to write to the workstation », « Last write to the workstation », button « Send everything », which does both steps: the pass sends the exchange before and after the batch), `off` (launcher, `data/` a repository with a remote, exchange NOT on: the line says sending is not enabled, with an « Enable » link; the signal lights at once because nothing will ever leave, whatever the age of the last pass; the button is « Write to the workstation ») and `none` (no remote: no line, same button). The facts behind it: the button's pass only writes into `data/` without the exchange, with no trigram it does nothing (it is then OFF, its cause said beside it), and a failed exchange used to be said nowhere: its message now shows in « Last error » (`status().exchangeError`, not a state of the signal). The failed exchange is told by its CAUSE (the launcher's code, ten of them) and its step, in the four languages (`exchangeText`; the wording is the one of Data › Publish); `status().exchangeError` is `{ cause, step }` and the launcher's raw message is neither kept nor shown (it can carry an identifier or a path of the workstation).
- **A device with no deposit** (I142, 23 Dec 2026, the ergonomist's reading of the first start): `FrameSyncLate.form(launcher, exchange, late, noDeposit)` gives a fifth form, `nodeposit` (no launcher AND no deposit: `FrameSyncLate.noDeposit(status)`: a local or absent transport, or a launcher whose `data/` is not a repository, the same reading as the « Données : sur cet appareil, rien à synchroniser » of the state screen). Nothing is sent anywhere, so the card offers no gesture (`labels().gesture` false, its texts empty: no button, no line at the bottom, no « Dernier envoi »), and the head says « Cet appareil : rien à synchroniser. » or « Sur cet appareil seulement : Vols : 1 », never « à envoyer au dépôt ». The card that draws the button and the table (`frame/settings/access.js`) passes `status` to `labels(env, late, status)` and skips what has no gesture.
- **Words and format** (the ergonomist, after reading the captures): « This device » stays before « Repository » (his request withdrawn); one date form in the card (`FrameDayText.moment`, the hour of the workstation: « 10:00Z » under « 09 h 00 » looked like two clocks); a non-breaking space between a number and its name; the notification no longer ends with « See Synchronisation. » (its button says it) and holds in three lines at 390 (case A503 measures it).
- **Not done, on purpose**: the resumption of the waiting commits (the user's gesture, no session does it); a new CSS state (the existing `pending` look is the signal).

## 10 December 2026 — the pile of floating notes holds three at most on a screen (SOG-0886)

- **Fact**: on a screen the notes stacked without limit; the eleven refusals of the X-Plane folder (case L159) covered the button « Effacer » of Data. A phone already had one note at a time with a queue (SOG-0131).
- **Decision** (the ergonomist): three shown at most on a screen, the others in the same queue and said in one chip « +n » at the end of the pile; the phone does not change (one note, no chip); the pile stays above the tab bar. `FrameNotesMore.cap()` is the only place that knows the number; `notify`, `nextNote` and the measure of `notesClear` ask it. The queue stays bounded at eight (an information, then a success, then a warning are dropped first, never an error nor a note with an action).
- **Placement** (the ergonomist, after the capture at 1280: the pile at mid-height covered the fields): on a computer (`min-width: 761px`, not `html.f-land`) the pile is at the top right under the header, 12 px from the edges, 360 px wide at most, the newest note on top (`column-reverse`) and the chip below (`order: -1`); it may cover the « × » of the double view or a round button of the Map for the time of a note, which closes by itself. On the Map (`.f-overlay .f-ov-btn` not hidden: the column of round buttons is drawn) the pile moves to the left of that column (`right: 76px`), at the same height: it covers none of the buttons (the ergonomist: more than two covered → shift). A phone, even in landscape (`f-land`), keeps the bottom and one note; in landscape the chip « +n » is on the same line as the note, at its right (`html.f-land .f-notes` is a row), never on a phone held upright (SOG-0131); the note keeps its place above the sticky bar of a view (SOG-0605).
- **Not done, on purpose**: a click on the chip (it only says); a different order of the notes on a screen.

## 10 December 2026 — `notify` option `o.tap`: a touch on the text of a note (SOG-0381)

- **Fact**: `notify` offered one action button (`o.action`), no touch on the text; Features wants a touch on the text of a note to open the Map on the space.
- **Decision**: `o.tap`, a function without argument. The text becomes a real `<button data-tap>` (accessible name = the text, Tab / Enter / Space), the note closes first, then `o.tap()` runs once, as for the action. The logic is in `frame/lib/notes_more.js` (`app.js` is at its line budget); without `o.tap` the note is built as before.

## 10 December 2026 — « aéronef » for an aircraft in the French texts of V3 (SOG-0912)

- **Decision** (the ergonomist): in French, an aeroplane or a helicopter is an « aéronef », an « appareil » is the phone, the tablet, the computer, the paired device (the user's rule of SOG-0242, which did the V2 shared files, case I86). One pass over `frame/` and `modules/` (code and manuals), French only, `apps/` (V2) not touched.
- **Case I88** (static): every line of the French texts that says « appareil » must match a device phrase of its list (« cet appareil », « autre appareil », « appairé », « Appareils connectés », « mes appareils » of the send of a flight, « l'appareil » as the place the page runs…) and none of the aircraft phrases (« base des appareils », « fiches d'appareils », « Appareils › », « Appareil : »…); comments and the other languages are not read. A new device phrase is added to the list with its reason, never an aircraft phrase.
- **Kept on purpose**: the headings read from the site of the company (`modules/website/model.js`, the table header « appareil » of its page), the name of the form field `nom_appareil`, the prompt of the mission generator (`apps/`).
- **Fact**: the card « Mes appareils » of the Settings is a V2 card (Mon profil); V3 has no card of that name.

## 11 December 2026 — `put(…, { recalc: true })`: a recalculation is written, never « to send » (SOG-0282)

- **Fact**: Fuel writes `pilot/<tri>/current_flight.json` by itself when it recalculates (profile, winds, route read again at opening, level « Auto »); every such write lit the « to send » chip and joined « Send this flight to my devices », as if the pilot had edited the flight.
- **Decision** (the ergonomist, route A; Features asked for the form): an option `recalc: true` on `put`. The pending row carries `recalc: true`; `status()` counts neither `pending` nor `held` for it and keeps it out of `queue`; `soon()` arms nothing; a pass sends it only on `reason: 'manual'` or through `sendNow`/`include`. A write without `recalc` already pending on the path keeps the hand (the row stays a modification); a recalculation over it keeps it that way. A pending recalculation never sent is dropped when a version of another device arrives (no merge, no conflict).
- **Case**: A53 (the bench of the data layer, `frame/store/test/index.html`, « recalc write »): red before (pending 1), green after.

## 11 December 2026 — the pile of notes avoids the controls of the page (N206, N93)

- **Fact**: since b10549fdb the pile sits at the top right under the header on a screen; Essais bisected N206 and N93 (the workshop of the missions at « 390 »: the toast « Fond de carte indisponible » covers `[data-do=edmapredo]` / `[data-unveil]`). The Map had its own rule (3768247ef: left of the round buttons); nothing for the other controls, and the button « Fermer le volet » of the side pane was under the pile in every double view.
- **Decision** (the relay, after Essais): one rule for every page, not one selector per toolbar. `frame/lib/notes_more.js` (`dodge`, called by `paint` at each change of the pile, on resize and scroll): the boxes of the compact controls (`button, a[href], input, select, textarea, summary, [role=tab|button]`, 240 × 96 px at most: a row that touches as a whole is not a control) under the default place; if there is one, the candidates are the default place, lower (under the bottom of a control + 8 px) and further left (against the left edge of a control + 8 px), inside the window; the one that covers the fewest controls, then the nearest to the default, is written as `--f-nt` / `--f-nr` on the box (only when the value changes); none under: the properties do not exist and the CSS decides (`top: var(--f-nt, head + 12px)`, `right: var(--f-nr, 12px)`, the Map's 76 px unchanged). Not on a phone (the pile at the bottom, its controls are elsewhere).
- **Consequence on A504**: with a side pane the pile is now under the button « Fermer le volet » (at most 64 px under the header, not 12). Case A581: red before (three injected controls covered), green after; N206 red before, green after; N93 five times green.


## 12 December 2026 — the typed lines: one block of the frame (SOG-0924, point 2)

- **Why a block, not a fifth piece.** The quote screen of Fuel writes nineteen paragraphs, each set by its own sheet and written by its own function; Settings and Data write the same kind of line by hand. The frame had the pieces — `.f-msg[data-kind]`, `.f-dl`, `fold.js`, `altn_sign.js` — and no block that assembles them (Features' reading, 12 Dec).
- **Chosen — `frame/lib/typed_lines.js`** (pure): `typedLines(lines, { t })`, `groupState(lines, { done })`, `stateBadge(state, { t })`, `typedGroup({ key, title, summary, state, lines, done, open, body, t })`. Kinds `block` | `reserve` | `fact` | `check` (the user-facing words: Bloquant, Réserves, faits without a title, Contrôles). The block SORTS (blocking, caveats, facts, checks): the order of arrival is kept inside a kind only. A reserve is `.f-msg[data-kind=warn]`, a blocking line `.f-msg[data-kind=err]`, a fact and a check have no colour (the check is muted). A line is name · value · gesture on the grid of `.f-dl` (`.f-dl[data-lines]`); without a name the text takes two columns; the gesture is a link (`href`) or a button (`act` → `data-act`) at the right end and the whole line is NOT clickable. **One rendering for a gesture** (the relay's reading of the first capture): a link or a button, it is drawn as a link (`--sog-link`, underlined, 44 px target, no frame); every rule runs from edge to edge (a line is a row of a subgrid, its rule is the row's); every line has the height of a finger (`--sog-touch`).
- **The state of a group is deduced**, never given by a screen: the worst of its lines (blocking > caveat > good); a fact and a check do not change it; a group that is not filled (`done: false`) is « not done » (a bare ring, added to `ALTN_SIGNS` as `todo`, the one table of the signs). The badge is `.f-badge[data-kind]` with the sign of `altn_sign.js` and the word, in four languages (`WORDS`; `t` chooses). The group is a `fold.js` fold; its summary is shown only when it is folded.
- **No class, no convert.** The block adds attributes (`data-lines`, `data-line`, `data-gesture`, `data-wide`, `data-summary`, `data-state`) and rules on them in `frame/design/primitives.css` (design tokens only: no hex, no size); it converts no screen. Written by the frame by the written exception of the relay for this lot (`frame/design` has no session). Fuel uses it first (Features, time 1, at identical screens), then Settings (SOG-0926) and Data when its screen is taken again. Case A584 (the bench `frame/lib/test/typed_lines.html`).

- **A line carries its key** (Features, time 1 of the quote screen, backed by the relay; 53 cases of Fuel read the 19 lines by their key, ~110 references): `key` → `data-key` and `attrs` (data-* only, never a class, never `data-line`, same filter as the gesture's) on the `<div data-line>`, so that the author of a line (many write asynchronously: the NAT, the route time, the engine, the kept file) finds it again in the DOM when the list is redrawn. Attributes only: no new class. A line absent from the list is not drawn (the cases that read `.hidden` on an empty line will read its absence: Features cites them one by one). Case A584 checks it.


## 12 December 2026 — density: « Espacement : Confortable · Compact » (SOG-0924, point 3)

- **Done under the written exception of the relay on `frame/design` (`tokens.css`, SPEC § 6, DECISIONS) and on the Display card of Settings.** Field `density` (`'compact'`; comfortable is the default and is not written: the document stays as it was) in `device/design.json` and in the mirror `sogFrame:design`, validated by `designFrom()`; `data-density` on `<html>` set by the boot line of `frame/index.html` before the first drawing and by `applyDesign()` (written only when it changes). `saveDesign` is now a function of `app.js` given to the help context too (the welcome card saves the same document).
- **Tokens only** (`frame/design/tokens.css`): `--sog-touch` 28 px (a target is never under 24 px), the gaps, the padding of a card (`--sog-pad-y` / `--sog-pad-x`, 12 / 14 px → 8 / 10 px). **Heights and margins, NEVER the size of the text** (the ergonomist, 12 Dec: the field and text tokens of the first version are gone). No pointer detection (the user chooses); from 761 px wide only, and under it the line of the setting is not drawn.
- **Where it is chosen:** the Display card of Settings (a row of two pills « Espacement : Confortable · Compact », after the tone, before the previews: the card is already titled « Affichage », so the row has another word; the ergonomist settled « Espacement », 12 Dec: Spacing / Abstand / Espaciado) and the welcome card (the same word), AFTER its note « Tous deux restent dans l'aide » (before it, « Tous deux » seemed to designate the two choices). The label « Densité » was avoided: it collides with « altitude-densité » of Fuel.
- **`app.js`:** +11 lines (6 756; the bound of this lot is 6 810); the logic is the field and one attribute, not a module.
- Case A585 (four languages, two widths); A184, A152, A415, A52 stay green.


## 12 December 2026 — the two test pages that were left writing into the application's storage no longer do (SOG-0840, the second half)

- **What was left.** The decision of 7 Dec (A443) closed the database but named two pages as left on purpose: `frame/lib/test/sw_update.html` deleted every cache `sog-frame-*` of its origin (so, on the launcher, the shell of the application) and `frame/settings/test/pilot_tokens.html` removed `localStorage` `sogFrame:tokenExpiry`. BUGS SOG asked for both (SOG-0123 review).
- **Chosen.** The bench of the service worker plays `frame/sw.js` in a fake `self` and now gives it a cache of its own: `self.SOG_FRAME_CACHE = 'sog-frame-test-v1'`. `sw.js` takes the name only when it matches `^sog-frame-test-v\d+$`; a real service worker has no such property (a page cannot set one on it), so production is unchanged. Each family cleans its own at activation: the test one only `sog-frame-test-*`, the application's everything `sog-frame-*` except the test family, so a bench played while the application activates is not wiped, and the bench never deletes `sog-frame-v1`. The expiry key of `frame/lib/token_expiry.js` follows the database the page chose (`window.SOG_FRAME_DB = 'sogFrame-test'` gives `sogFrame-test:tokenExpiry`; no choice gives `sogFrame:tokenExpiry` as before), and the bench of the tokens sets it before its scripts.
- **Not done.** `apps/settings/premier_lancement.html` writes `localStorage` of its own application page (not a test page): out of this lot. Case A582: red before (the shell cache gone, the marker removed), green after.


## 12 December 2026 — one altitude along the route, computed once (SOG-0927, lot 1): the verdict

- **The user's words** (SOG-0927): « ton rôle est aussi de tenir la cohérence du code. pas de « petits patches partout ». s'il faut un batch de refactoring pour rationaliser le code à features identiques, on le fait. »
- **What computes an altitude along the route today** (read on origin/v3 `abecc5623`, with Features):
  - **A. The fuel quote** (`modules/fuel/module.js`, `modules/fuel/model.js`): `pathSteps` and `routeSteps` read the `alt_ft` of the route points into steps `[{ nm, ft }]` scaled to the quote's distance; the performance model then counts the climb (`q.climb.nm`), the steps and the descent (`q.descent.nm`) — this is the number the fuel figure and the tile are made of. `verticalPath` (`modules/fuel/progress.js`, `profile.path`) turns that same quote into a polyline, but is written **only** when procedures are chosen and read.
  - **B. The frame** (`frame/lib/flight_path.js` `altitudeAt`): `profile.path` when it exists; otherwise ONE level, a straight climb from 0 ft over `tocNm` and a straight descent to 0 ft over `todNm`. It ignores the steps and the field altitudes. Read by Fuel (the winds of the route, the routing of the airways) and Atmosphere.
  - **C. The map** (`modules/maps/profile.js`): `pathPlan` reads `profile.path`; else, when the points carry their levels, `SiaProfile` computes ITS OWN trajectory at the rates it is given; else `fuelPlan`, one level between the two field altitudes. `planSteps` names the steps for the drawing.
- **Measured** (Features, an invented flight KJFK → LFPO, FL310 then F260 at KONAN, no procedure, 3 304 NM): the tile says « TOD 92 NM before the arrival » (3 212 NM); the cut puts TOD at 3 230 NM, on KONAN, 18 NM later (its diamond on KONAN is labelled TOD and the step has no mark); `altitudeAt` gives FL310 until the descent, so the winds after KONAN are read 5 000 ft too high.
- **Verdict: A is right**, because it is the computation that makes the fuel figure; the tile, the cut and the winds must show what the quote counted. B and C are wrong in different ways: B has no steps and starts from 0 ft; C computes a second trajectory (its own rates, its own TOD) next to the quote's. Nothing is « averaged »: B and C stop computing.
- **Chosen — ONE module, `frame/lib/vertical_path.js`** (pure, no page, no storage):
  - `verticalPlan(points, q, opts)` → `{ path: [{ nm, ft }], marks: [{ kind: 'toc' | 'step' | 'tod', nm, ft, … }] }`: the base of the quote (ground, climb to the first level, each change of level at the climb / descent gradient of the model, the descent from the last level to the ground) and the constraints of the procedures — `verticalPath` of `modules/fuel/progress.js`, MOVED here unchanged (its bench `modules/fuel/test/vertical.html` imports it from `progress.js`, which re-exports it until Features wires the callers). `points` are the flown path or, with no procedure, the points of the route (their `nm` taken from the rhumb legs when they have none). The marks are those of the BASE, not read back from the polyline, so TOC and TOD are the tile's (`q.climb.nm` from the start, `q.descent.nm` from the end), whatever the procedures draw between.
  - `stepLevels(points, distanceNm)` → `[{ nm, ft }] | null`: the one reading of the `alt_ft` of the route points (scaled to the quote's distance); it replaces `pathSteps` and `routeSteps`.
  - `verticalAt(path, nm)`: the one interpolation (it replaces the copy of `altitudeAt` and the `at` of `pathPlan`).
  - `altitudeAt` of the frame delegates: `profile.path` when valid, else the plan built from the flight (level, `profile.tocNm` / `profile.todNm`, `stepLevels` of the route), the ground at the altitude of the field when the point carries it, 0 ft when nothing says it.
- **Existing cases** (run, one by one): F23 (`modules/fuel/test/vertical.html`), F145, F200, D243, I26 (the new file is in the `files` of fuel, maps, atmosphere, report and in `frame/sw.js`), I4, I5, I65, I66, I78 — green unchanged. D38 (`frame/lib/test/current_flight.html`): two checks froze the gap — `altitudeAt : sans chemin, montée jusqu'à tocNm et descente sur todNm` and `altitudeAt : un palier (cruiseFt) gardé en croisière` — their route carries steps (`alt_ft` 9 000, 25 000, 9 000 ft) that the old `altitudeAt` ignored; they now use the same route without `alt_ft` (the steps are read by A583, new, red before / green after). The result of the fallback is rounded to the foot.
- **Correction, 12 Dec (Features, measured on this base plus his part): there are TWO « TOD » inside the quote.** The tile « TOD avant l'arrivée » is `q.todNm = endFt / sheet.tod.gradientFtPerNm + sheet.tod.bufferNm` (`modules/fuel/model.js`: 26 000 / 300 + 5 = 92 NM, the sheet's « Descente · pente / marge »); the descent that the FUEL counts is `q.descent.nm = descentTas × endFt / descentRate / 60` (250 × 26 000 / 1 500 / 60 = 72 NM; `profile.todNm`, and the `tod` mark of `verticalPlan`). The old cut (D − 74) was close to the fuel; the 18 NM gap was between the TILE and the fuel, not between the cut and the quote. The verdict stands (the computation that makes the fuel figure is the quote's descent), and the wording « the tile's TOD » above is wrong: it is the quote's DESCENT. **Answered by the user, 12 Dec 2026 (question Q-0383), in his words: « Calcul carbu. »** The rate of the sheet (descent rate, e.g. 1 500 ft/min) commands the descent, for the tile as for the fuel: the TOD becomes the quote's descent (`q.descent.nm`, 72 NM in the example), and no fuel figure changes. The slope and the margin of the sheet (`tod.gradientFtPerNm`, `tod.bufferNm`) no longer command the descent, nor the displayed TOD (they were read nowhere else: the two fields of the sheet lose their effect, which the sheet's owners and Fuel retire on their side). In `frame/` this lot leaves NO second computation of the descent: `verticalPlan` reads only `q.climb.nm` and `q.descent.nm`; the straight line of `altitudeAt` over `profile.tocNm` / `profile.todNm` (the old cut D − 74) is gone for a flight that has a quote, and `frame/lib/flight_time.js` reads `profile.todNm`, which Fuel writes from `q.descent.nm`. What stays outside the frame, for its owners: `modules/fuel/model.js` `q.todNm` (the tile's slope + margin: Features retires it in his part of the lot), the two sheet fields in `frame/aerodb/sheets.js` and `modules/aircraft/sheets_texts.js` (AeroDB, aircraft), and the V2 planner `apps/planner/flight_planner.js` (V2, not touched). The frame's part does not depend on it: TOC and TOD come from the quote (`q.climb.nm`, `q.descent.nm`), whatever the quote counts. `planSteps` stays for the trajectories `SiaProfile` computes ALONE (missions, a route without quote); `fuelPlan` and the levels given to `SiaProfile` for the flight of Fuel go. The ground: `verticalPlan` takes `depFt` / `arrFt`; Fuel gives them only when it already has the fields in hand without an asynchronous read, else 0 ft.
- **Rounding, 12 Dec (Features, bench D38: D = 279.7507 NM, climb 62, descent 78 gave 26 980 ft at the TOD node):** the nodes of `verticalPlan` were rounded to the tenth of a NM BEFORE the slope passes, so the descent bound applied on a rounded gap and the base was read at a rounded distance. The nodes keep their exact distances (the tenth is only the key that merges two nodes and the output); case A583 holds it.
- **A flight without `profile.path` has ONE plan too** (Features' request, 12 Dec): `flightVertical(f, opts)` in `frame/lib/flight_path.js` is the block that `altitudeAt` already contained (level, `tocNm` / `todNm`, `stepLevels` of the route, ground at `depFt` / `arrFt`), returned whole as `{ path, marks, levelFt, distanceNm }` (null without level or distance); `altitudeAt` reads it, and so does the Map for a flight written before the marks, instead of letting `SiaProfile` compute a trajectory at the rates of the profile. Behaviour of `altitudeAt` unchanged (D38).
- **Not in this lot** (Features, next): Fuel writes `profile.path` ALWAYS (with or without procedures) and calls `stepLevels`; the Map draws `verticalPlan` and loses `fuelPlan`, `planSteps` and the `own` branch for the flight of Fuel. Fuel's RTBA / refuelling view of the missions is not touched.


## 13 December 2026 — vertical path: the ground exact at the two ends, the defaults and the true speed once (SOG-0927, follow-up)

- **The ground of the two ends comes out exact.** `verticalPlan` rounded every altitude to ten feet, the departure and the arrival included: an airfield at 84 ft left 80 ft, under the ground of the cut (Features saw it in Atmosphere: D124 red, the wind arrow of the departure missing, worked around locally in `atmo.js`). Rule: `depFt` and `arrFt` come out to the foot, only the inside of the path is rounded to ten. Case A586 (red before: `[80, 1230]`, green after: `[84, 1234]`).
- **The Map had the same gap, read in the code (not measured on a screen):** it draws `profile.path` written by Fuel with the same function, so the end nodes of its line were up to 5 ft off the airfield; its ground comes from the elevation service, not from the path, so the cut itself was not rounded. The visible effect is the line starting a few feet off the ground; it is gone with the same change.
- **One set of defaults.** `VERTICAL_DEFAULTS = { climb: { rateFpm: 1200, tasKt: 220 }, descent: { rateFpm: 1500, tasKt: 250 } }` (frozen) is exported by `frame/lib/vertical_path.js`; `modules/fuel/model.js:423-424` (`|| 1200`, `|| 220`, `|| 1500`, `|| 250`), `modules/atmosphere/atmo.js:372-375` and `flight.js:38` copied it. This lot adds the export only: their readers move in Features' lot, in the modules.
- **One conversion from an indicated speed to a true speed**: `isaAt(ft)` → `{ tK, pHpa, sigma, aKt }` (standard atmosphere, troposphere then isothermal at 36 089 ft) and `tasFromIas(iasKt, altFt)` → kt or null. It is the conversion WITH compressibility (the impact pressure of the calibrated speed, the Mach it gives at that pressure, the speed of sound at that temperature): 250 kt at FL250 is 363 kt, at 36 089 ft 435 kt, and at sea level the indicated speed itself. **Not the same as `ve / sqrt(sigma)`** that `modules/fuel/performance_model.js` (`tasOf`) uses: that one ignores the compressibility and gives 373 kt at FL250, 3 % more. The reader who adopts `tasFromIas` changes his true speeds; whether Fuel does is Features' call.


## 13 December 2026 — the magnetic course of a leg, and the wind at the hour of passage (SOG-0928, lot 1, the frame's part)

- **ONE place for the variation and for the course of a leg: `frame/lib/mag_course.js`** (pure: no page, no storage; `aerodb` is passed by the caller, `ctx.aerodb`, never read from a global). `magVarAt(lat, lon, aerodb)` → degrees, east positive, or `null`; `legCourse(a, b, aerodb)` → `{ trueDeg, magDeg, magVar, at }`; `routeCourses(points, aerodb)` → one `legCourse` per leg, the reads of aerodb launched together. Asynchronous, as `aerodb.magVar` is (AeroDB's contract, 13 Dec: the 1° cell of the zone's grid, like `aerodb.mora`; the published variation of the airfields brought to the zone's cycle, the empty cells interpolated; NOT a model; `null` for a point with no zone on the device, a zone built before the grid, a point outside every zone).
- **The leg's variation is read at the MIDDLE of the leg** on the rhumb line (`rhumbAt(a, b, 0.5)`, the longitude brought back to [-180, 180[ before aerodb is asked): a leg of 200 NM crosses two or three cells; the middle is the one value that is neither the departure's nor the arrival's. magnetic = true − variation, brought back to [0, 360[ (due north with 4° east is 356).
- **No answer, no guess.** aerodb with no answer, an error, a value that is not a number or beyond 90° → `magVar` and `magDeg` are `null`, the true course stays; the screens write the true course alone. The three local copies fell back on the nearest aerodrome; that fallback is the thing this module removes (a wrong variation written as if it were right is worse than a missing one).
- **Names of the result:** `trueDeg` / `magDeg` (as `bestRunwayEnd` already says `trueDeg`), not the French words of the relay's note: the repository is in English and an accent in a key is a trap.
- **The three local copies** (`modules/maps/lib/aero_symbols.js` `nearestMag`, `lib/vertical_profile.js` `magVarAt`, `procs.js` `magVarOf`) are NOT the frame's files: they go through the owner of `modules/maps` and the relay. Their call sites are synchronous (drawing, the leg loop of the profile, the runway arrows): replacing them by an asynchronous read means a read BEFORE the draw. AeroDB's advice (kept): `procs.js` `magVarOf` is the PUBLISHED variation of an airfield's record (a fact), it stays on the record; the grid serves the points of a route.
- **The weather layer serves several hours** (`frame/lib/weather_store.js`, the existing reader, no second one): `aloft(samples, when, opts)` takes in `when` an instant, or an ARRAY (one instant per place, in order: the hour of passage); the request stays ONE (same cells, same variables, same weight), its days go up to the LAST passage; `profilesAt(locs, t)` takes the array too; the result adds `times` (one per place; `time` stays the first one). An instant that is missing or not a date takes now, never a hole. `cost` takes the array as well. What the quote passes to it (the hour of each point, from the planned speeds and the vertical path) is Fuel's side.

- **`magVarCache(aerodb)` for the synchronous sites** (the relay, 13 Dec: ONE cache in `frame/lib`, not a preload written by each module). AeroDB's contract: the value is CONSTANT per 1° cell (the cell holding the point, floor of latitude and longitude, not interpolated: against the published variation of 808 aerodromes of the 2026-10-29 cycle the gap is a median 0.05°, p95 0.12°, max 0.22°; between two neighbouring cells the step is 0.16° on average, 0.48° at most, under the whole degree that the Map and the courses round to), `null` without a zone or without a grid (never 0 for « unknown »; a cell at 0 is 0). So the key is `floor(lat)|floor(lon)` (longitude brought back to [-180, 180[: 180 and -180 are one cell), one question per cell, two loads of the same cell started together share it. `load(points)` and `loadLegs(route)` (the middle of each leg) read before the drawing; `at(lat, lon)` and `course(a, b)` answer at once from the cache (`course` = what `legCourse` gives, a cell not read gives the true course alone). A cell read WITHOUT an answer stays known (`has`): the drawing does not ask again at every frame; `clear()` forgets (a zone installed meanwhile). An error of aerodb is a null cell, never an exception in the drawing. Without aerodb nothing is known, nothing is asked.

## 13 December 2026 — one conversion between indicated and true speed, both ways, with the temperature deviation (SOG-0928)

- **What the relay asked.** The indicated speed to watch is drawn from the true speed of the flight plan, in the atmosphere of the flight (the temperature read at the cube); Features puts the quote and the `iasKt` of the sheets on it. So the conversion lives once, in `frame/lib/vertical_path.js`, in both directions and with the deviation from ISA.
- **`isaAt(ft, dT = 0)`**: the temperature is the standard one PLUS `dT` (°C; above the tropopause 216.65 K + `dT`), the pressure does not change (it is the pressure altitude's), so `sigma` (density ratio = p / p0 × T0 / T) and `aKt` (speed of sound, ∝ √T) follow the temperature. An absent deviation (`null`, `''`) is 0; a value that is not a number, or a temperature that would fall to zero kelvin, gives `null`.
- **`tasFromIas(iasKt, altFt, dT = 0)`**: unchanged with `dT = 0` (same numbers, case A586), compressible; in ISA + `dT` the impact pressure of the calibrated speed and the Mach it gives at that pressure do not depend on the temperature, only the speed of sound does: a warmer day gives a larger true speed for the same indicated speed.
- **`iasFromTas(tasKt, altFt, dT = 0)`**: the exact inverse (Mach = Vt ÷ speed of sound at ISA + `dT`, the impact pressure at that pressure, then the calibrated speed at sea level); `null` for the same inputs as `tasFromIas`. Round trip within 0.1 kt (measured much finer) over 9 altitudes to 40 000 ft, 5 speeds, ISA −20 / 0 / +15 / +30; at sea level in ISA the two speeds are equal.
- **Not touched**: `FlightPerfModel.tasOf` (the performance model's equivalent speed, no compressibility) stays as it is, Features' call.

- **`isaDeviation(ft, tempC)`: the only ISA of the repository** (the relay, 13 Dec). `modules/fuel/winds.js:22` (`isaC`, `15 − 0.0019812 × ft`, no tropopause) is a second ISA, wrong above 36 089 ft (at 40 000 ft it says −64.2 °C where ISA is −56.5 °C, so air at −56.5 °C reads +7.7 °C of deviation instead of 0); `modules/atmosphere/atmo.js:271` takes its `isaDev` from it. `isaDeviation(ft, tempC)` = `tempC` − the ISA temperature of `isaAt(ft)` (°C), tropopause included; the inverse of `isaAt(ft, dT)` (`isaAt(ft, isaDeviation(ft, t)).tK = t + 273.15`); `null` for an altitude or a temperature that is absent (`null`, `''`) or not a number (0 °C is a value). Features' lot removes the copy of `winds.js` and reads this.

## 13 December 2026 — a typed list titles its sections only when it has two kinds of lines (the ergonomist's rule)

- **The rule.** `typedLines` draws a section title (« Blocking », « Caveats », « Checks ») only when the list holds at least TWO kinds of lines. A list of a single kind has no title: the colour bar of `.f-msg` is enough, and a lone caveat in a table row carried a heavy capitalised « RÉSERVES » (the navigation plan, SOG-0928). Facts stay without a title, as before. So: a lone caveat, blocker or check, or several of the same kind, no title; a caveat and a fact: the caveat title stays; a blocker and a caveat: both titles; a check and a fact: the check title stays. `typedGroup` follows (it draws its lines with `typedLines`).
- **Where a title can go.** The only caller in the tree is Fuel's quote screen (`modules/fuel/plan_lines.js`, groups Vol, Route, Weather). A title goes only for a group that holds lines of a single non-fact kind (Vol with only the past-date caveat, Route with only a caveat or a check and no fact). The 77 cases that draw these groups (53 + 24, played on the grid each declares) show none: every group holds a fact (`src`, `rdist`, `rvia`…), so the caveat and check titles stay where they were. Settings and Data do not use the block yet.

## 13 December 2026 — a classic script that does not load no longer empties the page (SOG-0887, found by F427; case A597)

- **The defect.** `frame/index.html` loads classic scripts before `app.js`, and `app.js` calls their globals (`FramePageWait`, `FrameAskBody`, `FrameDayText`, `FrameSyncLate`, `FrameNotesMore`, `FrameAtcWatch`, `FrameJobsView`) without a guard. The order is right (classic scripts run in order), so `app.js` never runs ahead of them. It runs without one when ITS LOAD FAILS (offline with no copy in the service worker, a lost connection, a test server that drops a request): the browser does not replay a `<script>`. The first navigation then raised `FramePageWait is not defined` (`reset` on every navigation): an empty page, which SOG-0887 forbids. A missing `jobs_view.js` was worse: `app.js` died at parse time (`window.FrameJobsView.navLink`). Proven by case A597 (the request of `lib/page_wait.js` cut: `pageerror: FramePageWait is not defined`); the intermittent red of F427 was exactly this path (a request dropped by a test server that is not the Essais' one).
- **Replay once, never silently (the rule of `importModule`, SOG-0631).** `index.html` notes the address of every classic script that fails (a capturing `error` listener: `window.sogLostScripts`; no table of scripts to keep in step with the tags). `boot()` loads `frame/lib/classic_replay.js` only then and replays those scripts once, one after the other (`replayLost`); a second failure is told in the console. The link of `jobs_view.js` is added to the Maintenance menu in `boot()`, after the replay, when the script is there. `frame/sw.js` lists the module in the shell.
- **No second copy of any script, a guard at the call.** What is still missing after the replay is guarded where `app.js` calls it, with what the call would have given nothing to say: `waiting()` empties the view when `FramePageWait` is absent (`loadFailed` already probes inside a `try` and says « no answer »: no probe, no blame, the error card is drawn); the notes show without a limit and without the « +n » pill; `ask` writes its text without the section helper; dates fall back to the raw date; the late-synchronisation line and the controllers watch are skipped. The lazy screens read their title in `FramePageWait.TITLES` (SOG-0893): with the table absent their script fails and `loadFailed` draws its card.
- **Size.** `frame/app.js` goes from 6 760 to 6 762 lines (the guards change lines in place; the replay lives in `frame/lib/classic_replay.js`).

## 13 December 2026 — one HTML escape for the frame and the modules (SOG-0927 n° 7; case A598)

- **Three behaviours in 42 copies.** `esc` was written again in 42 files (20 of `frame/`, 22 of `modules/`, mock-ups and benches apart): 34 wrote numeric entities (`&#38; &#60; &#62; &#34; &#39;`), 7 a map of named entities (`&amp; &lt; &gt; &quot; &#39;`), and the Markdown render of the help (`frame/lib/markdown.js`) neither protected the apostrophe nor said « » for a missing value (`String(s)`: « null »). The browser reads `&#34;` and `&quot;` the same; what differs is a string compared as written, and the apostrophe, which a single-quoted attribute needs and which the Markdown render left raw.
- **Kept: the majority.** Numeric entities, the five characters, `null` and `undefined` give the empty text (a number or a boolean is written as `String()` writes it). It is the behaviour of 34 copies, and the bench of `fold.html` compares `data-fold="k&#34;1"`; the named-entity copies read the same in a page, so nothing changes on screen. The Markdown render now protects the apostrophe (its output reads back identically: the case compares what the browser reads).
- **One file, no `export`: `frame/lib/esc.js`.** There is no `export` because the classic scripts (app, help, settings) do not know how to `import`: the same shape as `FramePageWait` (a global set by a file loaded by a tag). App, help and settings are classic scripts, which cannot `import`; modules are ES modules, which cannot read a classic script's global unless it is loaded. So the file defines nothing but `globalThis.FrameEsc` (frozen, `||=`: loaded twice it stays the first). A classic script reads `window.FrameEsc` **at the call** (`const esc = s => window.FrameEsc(s)`), never at its load: a script lost and replayed by `boot()` (SOG-0887; `index.html` notes every lost script, `esc.js` included, no list to keep) is then seen, whereas a copy taken at load would stay `undefined` for the life of the page and the page would be blank again (case A597, `esc.js` cut once: red with the load-time read, green with the call-time read; Sécurisation, 13 Dec). The tag is in `frame/index.html`, first of the scripts, and in the shell list of `frame/sw.js`; the pages that load a classic script on their own carry the tag too: `apps/aide/aide.html`, the benches of Markdown, Devices and Pilot tokens). An ES module writes `import '../../frame/lib/esc.js'` (an import for its effect: it runs once) then `const esc = globalThis.FrameEsc`, so a bench or a module opened without `index.html` works.
- **Not changed.** `frame/help/maquette/` and the `maquette/` folders of the modules (mock-ups, not shipped), the helper of a bench page (`frame/lib/test/fold.html`), the XML escapes `escText` and `escAttr` of `frame/lib/fms.js` (they also remove control characters) and `escXml` of `frame/aerodb/sheets.js` (`&apos;`, for the .lnmperf): they are XML, not HTML (Sécurisation, 13 Dec); the inline escape of the two example modules (`modules/hello`, `modules/keepdemo`); `escHtml` of `modules/maps/lib/vertical_profile.js` and `copy_said.js` of `modules/fuel/` (their lots). Case A598 lists the three it leaves in `_ESC_OTHER` and `shared/kit.js` (the V2 `esc`, the owner's).
- **Two commits, then their own lots.** The first is `frame/` (20 definitions) with `esc.js` added to the `meta.files` of aircraft, atmosphere, data, fuel, maps and missions (the lib files they import now import it: I26); the second replaces the 16 copies of aircraft, atmosphere, flightlog, missions, report and website, each with its writer's word (the multiple declaration of `assign_view.js` and `reader_view.js` keeps its comma: `const esc = globalThis.FrameEsc,`). `modules/fuel/`, `modules/maps/` (Features, the table of SOG-0928) and `modules/data/` (BUGS, the dates) keep their copy until their own lot: case A598 lists them as pending, and the list only shrinks.
- **Security.** Data from `data/` and from the repository goes through `esc` into the page: the review of Sécurisation reads this lot (the rule did not weaken: the apostrophe is protected everywhere, and the one definition is the strictest).

## 13 December 2026 — the pile of notes avoids the number tiles too (SOG-0886, the ergonomist; case A600)

- **Fact.** The note of the compact spacing, at the top right of « Mes vols » at 1280, covered the third tile (« 2 sans CR »). The rule of 11 December (N206, N93) knew the compact controls only: 240 × 96 px at most, so a tile (up to 360 px wide) was never measured.
- **Rule (the existing mechanism, no exception for any note).** `dodge()` of `frame/lib/notes_more.js` now also keeps `.f-tiles > *` (the tiles of figures) out of its way: each tile is one box to avoid (never the whole grid), whatever its width. The free place is searched along the whole right edge, as low as it must be (the sixteen first candidates are gone): the limit of 64 px under the header holds only for the button « Fermer le volet » of the side pane (case A504, a screen without tiles).
- **Case.** A600: two notes on « Mes vols » (1280): no tile under the pile, the pile on the screen with a computed place; without tiles it returns to the CSS place. Red before (two tiles covered), green after; A504 and A581 stay green.
- **Limit (the ergonomist, 13 Dec).** A note never covers a control nor a head figure (a tile); it may cover one row of a list among others, since it has its cross. No rule « no content covered ». **Reopening condition:** the first report from a pilot.

## 13 December 2026 — one note, once, for the pilot who saw the welcome card before the spacing existed (SOG-0924, n° 11; case A599)

- **The gap.** The welcome card now offers the spacing (comfortable / compact), and the card is put once: a pilot who had already seen it never learns that the choice exists. The user's word of 12 December (« bien sûr, tu peux y revenir ») asks for a trace, not a second card.
- **The rule.** `device/help.json` keeps `welcomed` (the card was put) and now `densityNoted`. A card put now writes both at once (its reader meets the spacing row: no note). A device with `welcomed` and no `densityNoted` saw the card before: the next screen with a help layer, **at the computer only** (`html.f-desk`: under 761 px the row is not drawn and the setting does nothing), gets one frame note « New: compact spacing. » (four languages, `notify`, key `density-news`), once, with a gesture « Open Settings › Display » (the `action` of the notifications, the same as « Undo »; it opens `#settings?card=display`, where the spacing is chosen); with a gesture and no `ms`, the note stays until it is closed or used (the ergonomist, 13 Dec). `densityNoted` is written BEFORE the note: a write that fails gives no note, never two. A phone writes nothing (the note waits for a computer); a pilot already in compact gets the flag and no note.
- **Where.** `densityNews()` in `frame/help/help.js`, called by `moduleHelp()` of `frame/app.js` when the card is not to be put (already seen). A fixed screen (the map) has no help layer: the note comes on the next screen.

## 18 December 2026 — a job the page cancels is followed to its real end, silently (milestone alpha 7, the ergonomist; case A622)

- **The report** (Optimisation's measure, Carburant, LFPG → LIRF, 1280 px): a retouch made while the variants of the previous one still ran showed an empty list for about 5 s marked « occupé », for a job that is its own: the new head appeared at 6.7 s and 7.3 s instead of 2.0 s and 3.0 s.
- **The cause.** On `signal.aborted`, `followJob` posted `/cancel` and returned at once: `follow()` then removed the id from `ownEnds`, the head left 40 ms later, the launcher answered 409 (the engine does not read the cancellation on the instant) citing a job that was no longer the screen's own, and the page went to « waiting for a free station » (`busyEvery` 5 s). « Letting the tracking go at the cancel » — the first reading of the report — IS the defect, not the fix.
- **The decision.** After the `/cancel`, `followJob` keeps reading the job (`FIRST_POLLS_MS` then `poll`) while its state is `running`, at most `CANCEL_END_MAX_MS` = 10 s, says nothing (no note, no progress), and returns `cancelled` only then; the id stays in `ownEnds`, so the 409 is « my own operation » and the next request starts alone at the real end (SOG-0659). Another state than `running` is an end (no particular word of the answer is read); 410, a refusal, or the bound: not waited for, the 409 is refused as before with the words that already exist. A retouch says nothing to the pilot.
- **Measured** by Optimisation with their engine stop (78a866e3f8): the head refused once, sent again 125 to 140 ms after the real end of the cancelled job; the new head at 3.3 s and 4.6 s on the screen (3.8 s and 2.3 s when nothing runs), 6.7 s and 7.3 s before the two commits. The case measures it on a fake launcher whose engine stops 400 ms after the cancel (before: refused « busy »; after: starts at the end) and the stuck case (the job never ends: « cancelled » at the bound, nothing said).
- **Correction (19 Dec 2026, K1547 red on essai).** Returning `cancelled` only at the real end left the screen that cancelled with no answer for up to 10 s: « Arrêter » of Données goes through the same cancel and says « arrêt demandé » when it gets the result. `followJob` now returns `cancelled` at once and hands the silent following to `follow()` (`hold`), which releases the id from `ownEnds` only when that following has ended; the next request still waits for the real end (A622 measures both: the answer at once, the wait of the next request at the bound for a stuck job).

## 14 December 2026 — a gesture that starts a computation is one request, and never « busy » for the screen's own computation (SOG-0659, the ergonomist; case A602)

- **The report.** On « Auto » of Carburant, a second tap queued the level just asked for, and the screen said « le lanceur est occupé, voir la file »: the computation the pilot had just started was refused as somebody else's.
- **Two rules, common to every module** (`frame/lib/launcher.js` `job`, `frame/lib/busy.js` `waiter`): (1) a request identical to the one that runs or waits does not enter the queue — `job` keeps one flight per route and body (the second caller joins it: one POST, one result; a joiner's own `signal` leaves the others running; if the owner abandoned it, the joiner starts for itself), and `busy.later` ignores the same request (same `key`, by default the same label) whether it waits or is being sent again; (2) « busy » is never returned for the operation this screen started: the 409 carries `running.id`, the client knows the ids it follows (`resume` too), and the request waits for that job to end and then starts alone. A job started by another hand stays refused with its `running`, as before. A reply not yet read (two taps in the same instant) is waited for ten milliseconds at a time, five times at most.
- **Not done.** The identity is the request of THIS screen; two screens asking the same thing are not merged (the bounded `running.args` of a refusal cannot tell two levels apart: a wrong merge would give a pilot the answer to another question). The button's off state and its cause (« Calcul du niveau en cours. ») are the module's (Features, Carburant).

## 14 December 2026 — Recette: an answered question waits for US; a title is never cut mid-phrase (the ergonomist's rule; Q-0167; cases A603, K1698)

- **The fault.** 67 questions answered by the user were never taken into account by the sessions, the oldest since 1 Dec; the page showed them as « Votre réponse : … » and the generator said « 54 points à trancher, 0 sans réponse ». Nothing said that they waited for the sessions.
- **The rule (the ergonomist, with the user's word « pris en compte »).** No state is added: a question stays listed until the relay closes it (`closed`) once its fiche is dispatched; while it is listed with an answer, it is not yet taken into account. The card says « Répondu le <date>, pas encore pris en compte. » (four languages; the date in the form of the language, never ISO; without a date: « Répondu, pas encore pris en compte. »), an answer given on the screen says it at once, a question without an answer says nothing. Under the title, « Un point par carte. » stays and « L'ergonome lit vos réponses à chaque tour. » goes: in its place, only when some wait, « {m} réponses pas encore prises en compte. » (« 1 réponse pas encore prise en compte. »). The tab keeps its own count (the unanswered); the unanswered come first, the answered after, still visible until their closing. `tools/recette_build.py` prints first « recette : N réponses pas encore prises en compte ».
- **Q-0167, « le titre d'une fiche, dans l'onglet des tests ».** The page cuts nothing (no ellipsis in the CSS, the title is rendered whole); the generator cut every title at 200 signs (`fiches`, and the translations of the two lists), with no mark: 5 fiches were longer (the longest, 224), the translations of 4 more were cut exactly at 200. The general rule of the generator: a cut is always marked, never in the middle of a word, and the whole text stays readable at one gesture (the open card). The limit is now 400, and beyond it a title ends at a word with « … ». The verdict note (70 signs) follows the same rule; the card above it holds the whole title, so the note is a recall, not the only place where the title is read. No change to what the page reads.

## 14 December 2026 — the request limit is said in one place; the band never covers the navigation (the user, with a capture of Fuel; the ergonomist; case A604)

- **Fact.** « GitLab limite les requêtes : reprise dans 42 s » was said three times (the status line, an amber band of the full width under the header, a floating note), and the band, `position: fixed` over the whole width, hid the upper half of the first icon of the rail. Poster: the frame (`paintLimit` of `frame/app.js`), not Fuel. The French narrow no-break space before the colon was already written by `t()`.
- **Rules (the ergonomist).** What the status line says is never repeated by a band or a notification. No layer of the frame covers the navigation; a band that stays is drawn in the column of the content and pushes it.
- **Done.** The floating note of the limit is gone at every width. The band carries the sentence of the limit only where the header has no status line (phone: the sync button is not there, and SOG-0337 came from a phone that said nothing) — the pattern of « Lanceur injoignable » (SOG-0692). The clue of a limit that lasts (SOG-0360), which the line does not say, stays in the band at every width. The band's other states (data/ put in order, expired token) are not said by the line and stay. `.f-limit` is a grid item of the column of the content (`grid-area: main`, sticky), no longer fixed over the window.
- **Looked for the same duplicate.** « Lanceur injoignable » already notes only where the line is absent. The notes of a synchronisation (conflicts, offline) answer a gesture or say what happens to the files, which the line does not say: kept.
- **Case.** A604 (390 in four languages, 1280): band shown, the first icon of the rail or of the bottom bar is whole and takes the click; limit: no band and no note where the line is, the band alone where it is not. Red before (icon covered at 1280; a note at 390).
- **Screen readers (the ergonomist, same day).** The floating note was what announced the limit; the status line is not a live zone, and the band, one, read its countdown again every second on a phone. One polite zone (`#fSay`, `f-sr`) now says each change of state once; `#fLimit` lost `role="status"`. Case A604 extended (red before).

## 14 December 2026 — the status line says that a newer revision is waiting (case A605)

- **Why.** aerodb now serves the copy the device holds while the new revision is read (K1713): the screen may show data older than the repository for as long as a request limit lasts, so the line says it (condition set by the relay session).
- **What.** `status().newer > 0` adds « a newer revision is waiting » after whatever the line says; no count (the count would be a new state for every file read).
- **Width.** Added to the sentence of a request limit, the line was cut from 1024 px down (German already at 1024): while the addition is there the button wraps to two lines within its height. Other states are unchanged.

## 14 December 2026 — a note that answers a gesture has its own place (case A606)

- **Why.** The mock-up of Maintenance › Cartes chains verdicts with « Annuler »; on a computer the notes stack at the top right, far from the buttons. The ergonomist asked for a position of the COMMON mechanism, not a placement of that page.
- **What.** `notify(text, kind, { at: 'gesture' })`: on a computer (not a phone lying down) bottom right, above what is stuck there, left of the Map's round buttons. One at a time: the new one replaces the previous one. Shown at once: it takes no place in the top stack; on a phone it takes the place of the note shown, except an error.
- **Limit.** It does not run the search for free room of the top stack (SOG-0886): the screen that uses it keeps that corner clear.
- **Case.** A606 (390 and 1280).

## 14 December 2026 — the satellite view is one sandboxed document (case A608)

- **What.** `frame/satview/` and `tools/satview_page.py`; SPEC § 3.13. Conditions of the security session, which measured the sandbox and re-read this shape.
- **Scripts by hash, inline.** The first shape (`script-src 'self'`) could not work behind the launcher: the requests of an opaque origin are cross-site and CORP refuses them. An exception to the guard was not asked; the single document is stricter.
- **Assembled when asked**, not generated into the repository: no megabyte of MapLibre twice, no freshness to check.
- **The route is under `/__setup/`** (`public='poste'`), which keeps the local network, the relay and the relaxed navigation out; it serves code only. If it ever reads or writes `data/`, the header `X-SOG-Setup` comes back.
- **Not measured:** that the real Esri server answers an origin « null » (probe handed to the user).

## 14 December 2026 — a page with a host of its own is said by its name (case A610)

- **What.** Settings › « Hosts the page may contact » showed the address of such a page (« /__setup/satview »). The name is declared with the page (`tools/csp_policy.py` `PAGE_NAMES`, four languages), sent by the launcher (`pageNames`) and read by Settings; the path remains the fallback (older launcher, unusable name).
- **Names.** « Fond satellite de Maintenance » and « Pélicandromes, vérification GPS » (relay, 14 Dec).
- **Who.** `frame/settings` written by the frame session on the relay's order (no live owner).

## 15 December 2026 — no repository attached: « on this device », nothing « to send » (case K1750)

- **What.** Alpha.6 from an empty folder: after a performance sheet was created the chip said « 2 modifications à envoyer · dans 5 min » while data/ was no repository, so nothing could ever leave; the same pending write lit « Trigramme ? ».
- **Root, not text.** The launcher says it: `/__setup/status` `dataGit` false (known at detection: `chooseTransport` passes `repo`, the launcher transport carries `noRepo`) and `sync-status` (`repo: false`, or a repository with neither upstream nor remote: `noteSyncStatus`). `FrameData.status().noRepo` is the one fact.
- **Effects.** `stateLine` and `dataLine` treat it as the local transport (« Sur cet appareil », « Données : sur cet appareil, rien à synchroniser »: calm, no attention); `soon` arms two seconds instead of five minutes (the grouping exists for commits); `trigramServes` ignores a pending write when `noRepo`.
- **Left to the modules.** The notes « … partira à la prochaine synchronisation » (aircraft sheets, report, website, missions, hello, keepdemo, conflicts) are theirs: they read `status().noRepo` and say « enregistré sur ce poste ».
- **Case.** K1750 (390 in four languages, 1280): red before (« 2 modifications à envoyer · dans 5 min », « 2 écritures en attente »), green after; with a repository and no trigram, « Trigramme ? » is asked and the line is the sync one (the lot B rule unchanged).

## 15 December 2026 — the state of the launcher, one function (case K1751)

- **What.** `frame/lib/busy.js` `stateOf` (pure: the answer of one request → `unreachable` | `busy` | `refused` | `unreadable` | `norepo` | `ok`, with a tone) and `stateText` (the sentence, one key per state, four languages); `frame/lib/launcher.js` `ctx.launcher.state(res)` adds the one read that needs the network (`regen/list`, 1.5 s) to name the job when the launcher is busy or silent.
- **Why.** BUGS measured a new workstation: HTTP 200 in 2 ms `{ repo: false }` — it answers — and the Data screen wrote « le lanceur ne répond pas ». Only a request that got no answer says it.
- **Words.** The ergonomist's: the existing sentence for the unreachable, « Reporté : le lanceur travaille ({op}). » for the busy (16 Dec 2026, the ergonomist: ONE general word, one key, for everything that is put off — a reading, a sending, a refused start; before « Lecture reportée »), « Le lanceur a répondu, mais sa réponse n'a pas pu être lue. » for the unreadable, the existing « Le lanceur n'accepte pas cette opération. » and the paired-device sentence for the refusal (to confirm).
- **Left to the caller.** `norepo` has no sentence: the Data module draws no « Publier » button and writes its own grey line. A busy read keeps the last known state (the page shows the grey line, never the orange one).

## 15 December 2026 — the progress pill: a job of the launcher is said at one permanent place (case K1753)

- **What.** `frame/lib/jobs_pill.js` (new), `jobs_view.js` (`work`, `lineHtml`, `endSay`, the progress fields of `job()`), `launcher.js` (`busy.list()`, the `sog-job-start` event), the hooks of `app.js` (`paintSync`, `paintLimit`, the State card), `frame.css`. The mock-up of the ergonomist (BON, corrections a to e) is the visual contract.
- **One read.** The reader that already exists in `launcher.js` (the one of « Travaux du lanceur (n) ») is shared; the frame does not read the followed job on top of it. Only a visible page, only on the workstation with the launcher (never a paired device, never without launcher), 5 s at rest, 2 s while a job runs, bounded to 1.5 s, at once after a job started by a gesture of the page. **Measured by BUGS** (`listing()` in the launcher process): median 0.04 ms, maximum 0.29 ms, 5 KiB of JSON; the HTTP round trip during a build comes with their measure 2a (not in hand).
- **One watch (A428, 15 Dec 2026, found by Essais bisecting the train-18).** The permanent read must not become a second watch of the launcher. It is *quiet* (`busy.list({ quiet: true })`: a network failure does not call `setLauncherDown`, so the departure is still said by the one-minute survey of the frame, once), and it *pauses* while `launcherState() === 'down'` (it clears the pill and makes no request); the 8 s look of the frame finds the launcher again and `frame-launcher` restarts the read. Before: the pill's own failing read declared the launcher gone within 5 s and started the 8 s look, four surveys in the minute instead of one. A428 counts the surveys and the pill's reads while the launcher is gone.
- **A start by a gesture (K1754, 16 Dec 2026).** The client dispatches `sog-job-start` after a POST `regen/job` under 400; the pill reads 150 ms later. That read must be FRESH (`busy.list({ min: 0 })`): the shared reader returns the read of the last second, which cannot see a job started after it, so a start just after a loop read waited up to 5 s (found writing the case: the first run was red with the event in place). A start that arrives during a read sets `redo`: a new read follows that one. A refused start (409) dispatches nothing. K1754 is red if the event is removed.
- **One table for the colour of a sync state (K1755, 16 Dec 2026, the ergonomist).** `frame/lib/sync_kind.js`: `KIND` maps a state to a kind of the design (`ok`, `warn`, `err`, `accent`; none = neutral): error and conflicts `err`, pending and offline `warn`, `local` (no repository) neutral, `syncing` and `work` `accent`. `paintSync` sets it on the dot of `#fSync` (`dot`), `paintBadge` on the gear (`gear`: `err` only, the orange of `data-attn` stays for the rest); CSS only reads `data-kind` (the tokens `--sog-*` of the design). The band of a phone for a running job keeps its own look (it is a notice, not a sync state).
- **Rules kept from the ergonomist.** The count never goes back (the highest seen for a job). « resumed » (reprise) after a restart of the launcher or a cession to a gesture, until the count advances by one chart. The pill gives way to a conflict or a synchronisation error (data at risk first). On a phone the band shows the job only when no other message is there (rate limit, data/ being put in order, expired token, the lasting-limit hint): the existing warning wins, never two bands. No current element but when there is only one (a background or ranked job shows none). The reason (`why`) comes from the closed list, as in the card of Settings. ONE duration form, that of `jobs_view` (« 4 min », « 1 h 05 »): the mock-up showed « 4 min 12 s », which was never the form of the code.
- **End and failure.** A job seen running that leaves the list is read once (`regen/job?id=`): one notification with the count found, all steps together, (« Cartes · Lire : terminé — 2 062 cartes lues. », « arrêté — n cartes lues » after a stop). « , m non lues » is added ONLY when the job publishes its own count of failed reads (field `failed` read from the view; the name is to be confirmed by BUGS and AeroDB) — never `total − done` (ergonomist, 15 Dec 2026); not when the same sort came back in the queue (a job ceded to a gesture restarts alone). A job that ends `done` with `result.ok: false` did not succeed: no « terminée », no count, and an earlier failure line stays. The END of a job is said by the frame, once, on any page; the answer to a gesture (a refused start) is said by the module where the gesture was made (ergonomist, 17 Dec 2026). A failure is one red note: the owning module's sentence, `meta.jobFail['set/verb']` (four languages, or `{ '': […], cause: […] }` chosen by `result.cause`: whole sentences, nothing composed by the frame), else « {job} : échec. Signalez-le. »; never the exception text. Only the verbs of the CLOSED list `FAIL_SAID` (`jobs_pill.js`; today `base/charts-build`) get it: a verb enters when its module has stopped announcing that end, else two notes. A job of such a verb started by the page is read even if it ended before the list was (`sog-job-start` carries id, set, verb). A failure keeps the pill orange until the detail has been opened, then the pill returns to the state of the synchronisation; the line of the failure stays in the State block. Order of the pill (ergonomist): conflict or synchronisation error, failed job, running job, synchronisation state. Arrived by the pill, the State card shows ONE way back, « ← Retour » (to the screen of origin, same place); « ← Réglages » is not drawn. The reason and the sentence of the stop come from the list (`why`, `effect`: the background reading of the charts is `keep-fresh` and `done-stays`, BUGS ac1cda38d1). The cause `downloaded` (SOG-0941, ergonomist 17 Dec 2026) comes with a count `n`: the line is titled « Lire {n} cartes » and the cause is « des cartes viennent d'être téléchargées » (singular for one); without `n` neither is written, and the pill keeps « Cartes · Lire ». The return from the State card (« ← Retour ») brings back to the screen the pilot came from, at the same place on the page.
- **Not covered.** A paired device (out of scope: no launcher of its own). A construction in progress WITH a repository (BUGS has not measured it). The real launcher (cases play the contract of BUGS: commit `0866e8b2c8`).
- **Cases.** K1753 (four languages at 390, French at 1280); A513 follows: the State card now draws the jobs while one runs.

## 14 December 2026 — « Cartes » in the rail of Maintenance (case A607)

- **What.** A rail entry after « Travaux du lanceur », with the launcher of the computer only (never a paired device; a phone has no rail, and its bar carries modules only). It leads to `#data?view=planches`, a view of the module Données that the screen « Planches » draws.
- **Mark.** A link that names a view of a module is the only entry marked on that view; the module itself is not. One view only today: a second view of the same entry (« Relevés ») would have to be named here.
- **Where.** The entry is declared with that of the jobs (`frame/lib/jobs_view.js`, `railLinks`): `app.js` is at its size ceiling.
- **Case.** A607 (390 in four languages, 1280).
- **Superseded on 21 Dec 2026 (the ergonomist: « Cartes est une vue de la base, elle se range contre Données »).** « Cartes » is now an ENTRY OF THE MODULE (`APPS.maintenance.modules`, `query: 'view=planches'`, after Données, at every level where the view is open: c9d316d878); the link of `jobs_view.js` is removed, or the rail carried two « Cartes » (A143 red at 1280, level Full, with the launcher). A607 follows: the entry after Données, marked alone on its view, and present from a paired device too (it is a view of a module, not a gesture of the launcher).
- **16 Dec 2026 — `keepScroll` leaves a scroll made by the hand alone (K1756; Essais on L102, read by Data).** The two replays of the old scroll in the next two frames cancelled a `scrollIntoView` or a finger's momentum made since the redraw (scrollY 70, then 0, one time in ten). The replays now run only if the scroll has not moved since the previous restoring (the position is re-read after the minimum height is released, so a clamp by the browser is still put back). The synchronous restoring after the draw is unchanged, and so is the rule that a draw which leads to a wanted field does not go through `keepScroll`.
- **18 Dec 2026 — A re-reading of the copies that outlasts the page's 4 s never lets a copy through (SOG-0957; BUGS read it in the code, the Relay asked; V3 Frame).** On the user's workstation after a change of branch the Map kept the old `frame/aerodb/chart_pages.js` (its `circuits()` answer `stale` refused as `bad-shape`, no hand) until a forced reload. Cause, in `frame/sw.js`: with the launcher (`LOCAL`) the page is served from the copies (`if (LOCAL && hit) return hit`) once `localCheck` has waited 4 s for `syncLocal` (the 165 conditional GETs); on a changed branch every date changes, the launcher is slow or busy, the race is lost, the page receives a mix of old and new copies — and the fingerprint is not kept even when the re-reading ends later, so the next load reads everything again. The 10 Nov decision (SOG-0168) accepted the mix as a known limit; it was not one for a Map file that two files depend on. **Decision.** (1) The re-reading is noted *in progress* in the cache itself (the kept fingerprint is empty: it survives the stop of the service worker) and is run once at a time, whatever the page waits; it keeps the fingerprint when it ends (`ok`), even after the 4 s. (2) While it is in progress, or after one that failed (launcher busy), `serve` gives **no copy**: the file is read from the launcher (`cache: 'no-cache'`, ETag) and the copy is replaced by it on the way; the launcher mute → the copy, as before. (3) The page still waits at most 4 s (the load is not held longer). The wait itself did not change. **Open tab** (the other half of the report): a page already open keeps the JS it has loaded, nothing can change it in memory; the signal already exists (the launcher's `suite` fingerprint, SOG-0407, against the page's `<meta name="sog-suite">` → the cartouche « Old version · Reload » of the header, read at the start and at the return to the foreground); no new signal. A53 (the bench `frame/lib/test/sw_update.html`, § 5: a launcher whose read of `chart_pages.js` lasts 5 s, the page receives no `v1` file, the fingerprint is kept when it ends, the next load asks for nothing but the fingerprint; a busy launcher: the file that failed keeps its copy, the others are new, the next load reads all), red before on `chart_pages.js` served `v1` while the rest was `v5`.
- **18 Dec 2026 — « A page does not jump »: the rule is written once (`frame/SPEC.md` § 3.14), and how the notes behave today (P1; the ergonomist, relayed).** The rule: nothing already shown moves without a gesture of the pilot; the structure is known at the first drawing, the values fill in place. Fuel's « Flight » card and the Map's sheet are Features'. **The notes, as they are:** (1) on a computer (≥ 761 px, not landscape phone) the pile is at the top right under the header, `flex-direction: column-reverse` (`frame/frame.css`), so a new note is appended to `#fNotes` and drawn at the TOP: every note already shown goes down by its height + 8 px (up to three shown, the others wait behind « +n »); a note that goes away (6 s, 12 s for an error, its cross, or an error bumping an information out, `FrameNotesMore.yields`) lifts the ones below it. (2) On a phone (portrait or landscape) one note is shown at a time and the next waits: nothing shown moves, a replacement takes the same place. (3) A note with the same key replaces the shown one in place of stacking (`notify`). So the jump exists on a computer only, on arrival and on departure. **Cost of the arrival fix:** small: the pile grows downward (`column`, newest last) so an arrival moves nothing above it; it reverses the order the ergonomist chose in SOG-0886 (« the most recent on top »), moves the « +n » pill (it is after the last note today, it would stay last), and touches the cases that read the order of the notes (to be found with the notes' cases A-N206 and K-series before touching). **The departure** is not fixed by that: the notes below a note that goes away still lift; keeping the slot (a note leaves an empty place until the next arrival) is a second, larger change. Proposed: the arrival fix after alpha 7, with the order decision taken by the ergonomist first; the departure left as it is.

## 25 December 2026 — a country not built on this workstation: the code is kept, the line says so (SOG-0983, case K3241)

- **Why.** On a workstation whose base holds France only, a small real foreign airfield absent from the shipped list was answered « absent » and refused by Fuel; it could not enter the flight, against the user's rule « automatic FPL calculation, even on an empty base (automatic download of the data it needs) ».
- **Decision (the ergonomist, contestable).** « absent » is said only of a code whose country the workstation holds, or that no country can carry. A code whose country is not built is « not checked »: it keeps its place in the flight, and the flight triggers the download of the country.
- **What Frame does (piece 2, `ad_field.js` and `home_field.js`, ONE rule).** On `{ state: 'unavailable', why: 'zone-not-built' }` the code is kept and written, the field is not marked invalid, no warning, and the line reads « non vérifié : ce pays n'est pas encore sur ce poste » (en « not checked: this country is not yet on this workstation », de « nicht geprüft: dieses Land ist noch nicht auf diesem Rechner », es « sin verificar: este país aún no está en este equipo » — « equipo » as the Map already says). No promise of a download in the sentence.
- **No retry.** The other `unavailable` answers are asked again with a growing delay; this one is not (nothing to wait for but the country, and the base emits `change` when it arrives).
- **Home airfield (25 Dec 2026, the ergonomist, decision 2).** Without any base, a code the shipped list did not know was said not to exist by a rule of the field itself (« the list, once read, says alone »). That second reading is removed: the field reads the answer of `aerodb.lookup` as the common field does (on a bare station `lookup` now applies the same rule from the shipped list: a prefix a country carries is `zone-not-built`, a reserved indicator ZZZZ or AFIL, or a prefix no country carries, is `absent`, an unreadable list is `unread`). The code of a country not built is saved without adding a country (none is deduced from a prefix). Case K3242.

## 24 December 2026 — `ctx.weather.sigmet`: the SIGMET of aviationweather.gov through the weather layer (bench A25, case K3050)

- **What.** `sigmet({ cacheOnly })` in `frame/lib/weather_store.js` reads the two families of the public feed with the reader of Cartes (`frame/lib/sigmet.js`, c82cec6328) and gives them in one form
  (`{ items, at, source, cacheOnly, missing? }`, INTEGRATION § 14.1). Agreed with Features (F465/F466): the names of the families stay stable (`isigmet`, `airsigmet`).
- **Choices made here.** (1) One reserve per family, the unified form, 30 min (the raw feed is never kept). (2) A copy older than 3 h is not served after a failed read (SIG_KEEP_MAX_MS): beyond it, SIGMET issued since are unknown, and an out-of-date SIGMET served as current is worse than « not read »;
  the family is then `missing`. A copy under 3 h serves with its own `at`, and the screen says it (the ergonomist, 24 Dec 2026: YES; 3 h is a starting value, to be revised). (3) `missing` is present whenever a family has nothing, `cacheOnly` with an empty reserve included
  (`at: 0` alone could be read as « no SIGMET »). (4) An answer that is not a JSON array is a failure, never `[]`. (5) The host decision of the ergonomist (24 Dec 2026), NOT Open-Meteo's rest: at most one read per 30 min per feed, the answer kept and reused after an error too. An error of the host puts that feed at rest for 30 min, a 429 puts BOTH at rest (30 min, or its Retry-After if longer, one hour at most); no request leaves during the rest, the copy serves, and without a copy the call throws `paused` with `wait` and `status`. A gesture of the pilot in the rest never causes a request (bench A25, « 429 then a gesture at +2 min »).
- **Security conditions of 24 Dec 2026 (Sécurisation, S1–S3, the ergonomist: yes).** (S1) The rest is kept in the data store (`cache/weather/sigmet/rest.json`, `{ <family>: { until, status } }`), read once per instance at the first read: a reloaded page used to send one request per feed during a rest; a value that is over, further than one hour away or not an object is ignored. (S2) A launcher's « busy » (503, `X-SOG-Reason: busy`, Retry-After 2) is not the host: it is thrown as offline (`busy: true`), no rest and no failure counted. (S3) `families`, a list, default `['isigmet']` ALONE (the ergonomist): the condition « `airsigmet` only when the flight touches the United States » cannot be expressed by any caller today, so the caller asks for it. S4 (the bounds) is in the reader of Cartes.
- **Loaded late.** The reader is imported at the first read (`import(new URL('./sigmet.js?v=0', import.meta.url))`), so the modules that import `weather_store.js` for its pure functions do not get a new file in their `meta.files` (I26).
- **Depends on** c82cec6328 (the reader, branch `sigmet-lecteur`); not integrated without it.

## The weather count and its share (24 Dec 2026)

- **BUGS' finding, the ergonomist's rule: only an answer counts.** `spend()` used to write the weight BEFORE the call and never gave it back: a request the network refused was counted, a 400 retried without its refused variable was counted twice, the run time (`meta.json`) never. Now `spend()` ADMITS the call (the two limits, with the weights in flight added from memory) and returns `done(answered)`; the ledger is written when the provider answered, even with a refusal, and never for an offline, unreachable or paused call. The opening of Préparer on a device without network writes nothing at all (case A470 keeps its single read of the ledger). The retry of a 400 is the same call: it does not admit a second time. The run time is a call of weight 1.
- **The screens say the share, not calls.** `dayShare(spent)` (weather_store.js) is the one function: 100 % = `QUOTA.day` with its margin, over the 24 sliding hours (the quantity the limit tests, not the UTC day, so that 100 % is the moment the store refuses). The frame no longer writes 10 000. Its Status line: « Météo : {p} % du quota du jour utilisé », « moins de 1 % », « 0 % », sub-line « Prévisions Open-Meteo » (`weatherOne` gone); the line shows once the ledger holds an entry. The manual no longer cites a number of calls (intro, four languages).
- **« Quota de 24 h », not « du jour »** (the ergonomist, 24 Dec 2026, after BUGS): the quantity is the sliding 24 hours, so every screen says « quota de 24 h » (« Météo : {p} % du quota de 24 h utilisé »). `resumeAt(w)` gives the instant a refused request could leave (the first time the ledger, its entries leaving at their time + 24 h, lets it under the limit); the refusal carries it (`resumeAt`, `weight`) and `ctx.weather` exposes `share` and `resumeAt`, so Atmosphère says « Nouvelle demande possible à {u} » without computing anything.
- **Sécurisation's review of the count (24 Dec 2026).** F1: the day test was made before the minute loop, with awaits in between, so N groups of one grid could pass it on the same state; now ONE read of the ledger serves the day, the minute and the admission (`held.add`) with no await between them, at every turn of the loop (bench A25: two simultaneous requests at 8,993: the second is refused). F2: a response received is always given back to the caller: if the ledger cannot be written the call stays counted in memory; the ledger writes go one at a time (two answers at once no longer overwrite each other). F2bis: a crooked ledger entry (not a pair of finite numbers, a negative weight) is ignored, never a NaN that slips under the limit. F3: without the launcher the direct call had no delay: 20 s at most (`callTimeoutMs`), the failure has no status, so nothing is counted and the queue goes on. **The ledger is PER DEVICE while Open-Meteo's limit is per network address**: a phone and a computer of the same home add up; the share on a screen is therefore a floor of what the provider sees.

## 24 December 2026 — The field of aerodrome writes its name at the exit of the field (case K3055)

- **What.** `createAdField(...).onInput(e)`: on `input` only the list of suggestions follows (it filters what is already on the device: the exception granted by the user the same day); on `change` the name line is written (`paint`, which reads the name); `onFocusOut` closes the list AND writes the line (the screens that only listen to `input` and `focusout` get it without other wiring). No timer is added.
- **What follows.** (1) The Home airfield block (`frame/lib/home_field.js`) keeps calling `F.paint()` and its own sentence on the keystroke until the ergonomist says what becomes of « the sentence BEFORE » (at the exit of the field the sentence and the launch of the country fall together). (2) Cases of other owners wait for the name line after typing and must leave the field first: aircraft M52, flightlog, fuel, missions (the lines grep'd with `data-adline`). (3) The suggestion list's own reads (`aerodb.find`, `suggest`, `aerodromes`, `zones`) stay: local, on the device.

## 24 December 2026 — Home airfield: one gesture, at the exit of the field (case K3072)

- **Decision (the ergonomist, on the user's words of 21 Dec: « la construction de ce pays se fait dès que c'est renseigné », « sans passer par des gestes techniques complexes »).** Option (a): at the typing ONLY the local list follows (`ad_field.js`); at the exit of the field (`change`, or a choice in the list) ONE `commit()` saves the airfield, asks for its country (`reference.add`) and says what HAPPENS. No « Préparer {pays} » button, no second gesture; the « demande simplement confirmation » of 23 Dec was about the complete package (the zip).
- **The sentence says what happens, from the answer of `reference.add`** (the ergonomist's words, 24 Dec 2026, replacing mine). `started` → « Les données de {c} se téléchargent{ depuis les sites}, puis se préparent en fond, sans compte. » (replaces the promise `willBuild`, « seront téléchargées »); `already` and `launcher` keep their sentences. `busy`, `auto-limit` and `auto-refused` (the same state for the pilot) → a NEUTRAL state IN the block, not a floating note: « Un autre travail est en cours sur ce poste. Les données de {c} ne sont pas encore demandées. » with a « Réessayer » button that calls `reference.add` again and goes away as soon as the answer is no longer waiting (`add` keeps nothing in `busy`). `error` (or a throw) → ONE floating note, once (same key): « La préparation des données de {c} n'a pas démarré. » with « Réessayer », and in the block the neutral line « Les données de {c} ne sont pas encore sur ce poste. » (no cause, no path, no launcher text). The sites are asked once, at the exit, before `add`. The opening of the block says only a FACT for the saved airfield (already here, or prepared elsewhere) and starts nothing.
- **Step 2 (done, in the ONE commit with the wiring of the need, see « What a flight needs »).** The home airfield is a `need` entry (role `home`, the whole country, sources without account); `busy` is `waiting` (« …se prépareront ensuite ») and the « Réessayer » button of the block is gone: the watch asks again by itself. The note of the failed start keeps its « Réessayer ».
- **Cases.** K2303, K2311, K2313, K2324 leave the field (Tab) before they read the line or the sentence; K2311 takes a different airfield per run (the exit now SAVES: the next run would find it again); K3072 (new) plays the five answers of `reference.add` and the opening of the block.
- **Not touched.** The common block of the personal-use tick (« sous la phrase, sans rien bloquer », the ergonomist's retouch ii) is `frame/lib/personal_block.js` of Réglages; the call point comes with its file. The tutorials `docs/tutorial/installation.{en,fr}` still describe the sentence BEFORE (« will be downloaded »): Features'.

## 24 December 2026 — What a flight needs: a watch with NO timer, not wired yet (case K3053)

- **What.** `flightIcaos(f)` in `frame/lib/current_flight.js` (pure: `[route.dep, route.arr, route.altn]`) and `frame/lib/need_watch.js` (`createNeedWatch({ run, keyOf })`, pure): `feed(flight)` calls `run(flight)` once per CHANGE of the key since the last call; nothing for `example: true` (not even kept as « the last call »: the mark gone, the flight is an ordinary one); a write that does not change the key (a time, a level, a fuel, a GPS position) calls nothing; a failing `run` is swallowed.
- **The timer was taken back.** A first version waited 5 s after the last change of the list (a « rest »). The user's rule of 24 Dec 2026 — « Jamais rien pendant la frappe !!! En sortant du champ » — and the ergonomist's reading: an effect never leaves on a keystroke, and a rest delay is a way around it, not a conformity. So the watch has none: it reacts to the WRITES of the flight, and it is the writers (Fuel `onPlanInput`, the Map) that must write only at the exit of a field or at the validation; the one that writes on a key is what is corrected (Features, case first, red).
- **Not wired.** AeroDB's signature changed twice (a list of strings, then `need(flight)` deciding and `take(needs)` running, with `band` from `levelBand` and `rules`): the call is written only when AeroDB gives its SHA. `app.js` has no call today.
- **Wired (24 Dec 2026, after AeroDB's `1600d4a346`, `4f113552ed`, `5ba4cb545f`; the Relay: the answers of the ergonomist).** `radHeld` is composed by AeroDB alone (`publication().route.rad`); `rules` is the letter `route.rules`, as it is (« seule la table d'AeroDB la traduit »); `band` stays ours (`levelBand`, Features' 26a27c3538, a null band without it). **The pelican aerodromes are shipped with the app** (the user, 24 Dec 2026: « c'est une source à moi, tu peux l'inclure de base dans l'appli »): `need` never returns them and the frame reads no mission, no `pelicanOf`, no adapter `frame-need`, no `pelican` field. **The usual aerodrome is an entry of `need`** (role `home`, the whole country, the sources without an account; the ergonomist, 24 Dec 2026): `needFlightOf` gives `home` from `identity.home` (a four-character ICAO code, capitals), `need({ home })` is valid ALONE, and the watch is fed at each read of the identity too (`loadDevice` → `liveWatch` → `liveCheck` → `needFeed(cur)`): a saved usual aerodrome asks outside any flight, a new one asks again, an empty one asks nothing; the example flight keeps only that entry. **Same commit, never one without the others (the ergonomist): (a) the watch asks for the usual aerodrome as soon as it is saved, (b) the answer `busy` of the block becomes `waiting` — « Un autre travail est en cours sur ce poste. Les données de {c} se prépareront ensuite. » — (c) the « Réessayer » button of the block is gone.** `auto-limit` and `auto-refused` say the same line (to be ruled if the ergonomist prefers another); the block still asks `reference.add` at the exit for the ANSWER of its sentence, `need` skipping a country that is building. **The personal-use sentence:** after the sentence of the block, when `need({ home })` says `skipped` with `not-personal` for the zone of the country, the block shows `AeroDB.personalText().line([country], lang)` (« {pays} : usage personnel non coché. ») in ordinary ink (`[data-home-personal]`), at the exit and at the opening; never an error (`take` answers `auto-refused` for those layers until the launcher opens the door, K3047). The tick block of Réglages (`personal_block.js`) comes under it when its file exists: not called here. `manual` (a package laid by hand) says nothing here: the sentence would be false. **Not done:** `aerodb/flight_need.js` and `aerodb/personal_text.js` in the SHELL of `sw.js` (they do not exist on this base; AeroDB loads them by itself and the service worker keeps them at their first load).

## 24 December 2026 — Notes with an action on a phone: say that another waits, never move what is shown (N271, case K3070)

- **The defect (Features, N271).** At 390 `FrameNotesMore.cap()` is 1; an action note stays until the click or the cross; the next one (the mission) waits in the queue and nothing says so: the touch of the pilot lands on the button of the note already shown.
- **Decision (the ergonomist, 24 Dec).** Keep `cap() = 1` and the order of arrival; the chip « +n » on a standing phone as soon as an action note is around; information notes yield to an action note; an older action note of the SAME source yields to the new one. Conditions: nothing is lost silently (an information note that yields goes into the queue counted by « +n »: it is read again); the chip does what it does on the desktop (it takes no touch; its name says the number, no plural in brackets); nothing shown moves without a gesture (the chip sits above the note, the pile is anchored at the bottom).
- **The chip takes no touch, on the desktop and on a phone** (`.f-notes-more` has `pointer-events: none`, admitted by the ergonomist): the cross of the shown note is the only way to the next one, which appears and the chip counts down (« +2 », « +1 », then gone with the last); K3070 asserts it. Its read name has TWO forms, « 1 autre note en attente » and « {n} autres notes en attente » (en, de, es the same way), the old single string with `{n}` being gone.
- **What changed.** `yields` is REVERSED on its last line: before, a shown action note yielded to a new information note (« an action note does not block »); now a shown information note yields to a new action note, and an information note never bumps an action note. `replaceSource` and `actionAround` are new; `paint(box, n, t, live)` takes `live`. `notify` documents `o.source`; Features gives `source` to its notes (the base note: « base »; the mission note: « mission »).

## 25 December 2026 — what to restart when the launcher no longer answers: one fragment, chosen by a code (SOG-0984, cases K3243–K3252)

- **Why.** « restart lancer.cmd » is false for a suite installed by a package (no script: it starts from its menu or folder) and already wrong for macOS and Linux ZIPs (`lancer.command`, `lancer.sh`).
- **Decision (the ergonomist, contestable by the user; words of 26 Dec).** ONE mechanism, not one sentence per form in each screen: the frame holds ONE fragment « what to restart », chosen by a code of a closed list that the launcher gives while it answers (`form`: windows, deb, rpm, macos; `script`: lancer.cmd, lancer.command, lancer.sh; BUGS gives both in `GET /__setup/status`). Nothing read, or a value outside the lists: « the suite » — never `lancer.cmd` by default. No name of a menu entry (the package puts three: Pilote, Missions, Maintenance). The code is kept on the device. `screenOld` has a third sentence for an installed suite: install the up-to-date version, then start it.
- **What Frame does.** `FrameData.launcher.detect()` reads `form` and `script` from `GET /__setup/status` (the request the frame already makes; no route added) into `FrameData.launcher.relaunch` (one code), outside the object the frame remembers and compares (`sog.launcher.seen`). `detectLauncher` in `app.js` hands it to `frame/lib/relaunch.js`, which keeps it (`sogFrame:relaunch`, written only when it changes) and holds the table of fragments and the sentences (`loadDown`, `loadStopped`, `screenOld` ×3). `ctx.relaunchWhat()` gives the fragment in force, for Settings' sentences that name `lancer.cmd` (one table of words, no copy: the ergonomist). K3248 refuses a script name written in a sentence of `frame/` (Settings excepted until its second step; the transport that reads the names is another exception).
- **A stop wanted in this tab (same area, the ergonomist: « traite les deux ensemble »).** `ctx.launcherStopping(on)` / `ctx.launcherStopped()` (`frame/lib/launcher_stop.js`) and `stopped` in the `frame-launcher` detail; `launcherState()` keeps its four values (nine readers compare to `'up'` / `'down'`: a fifth value would send them to their « none » branch without a word). The six surfaces of « the launcher no longer answers » (phone note, status line, sync button, `needLauncher`'s note, 8 s watch, the load-failure card) speak with one voice in the tab that stopped the suite; the other tabs keep « not answering », true for them. The only disarming by itself is at 30 s, and then never in silence (« The suite did not stop. Try again. »). One word for the whole frame: « poste » in French.
- **Open.** `frame/settings/launcher.js` still names `lancer.cmd` in three sentences (Settings reads `ctx.relaunchWhat()` in a second step). Until BUGS gives `form` and `script`, every launcher reads « nothing » and the neutral fragment is said.

## 26 December 2026 — a frame that did not start says so (SOG-0985, cases K3254, K3255)

- **Why.** `app.js` calls some of the classic scripts of `index.html` while it loads; one of them lost (a 503, a connection lost) stopped `app.js` there: no `window.SogFrame`, an empty frame, and only the console said why. The replay of SOG-0887 (`boot()`) never ran, since `boot()` is in `app.js`.
- **What Frame does.** A small inline script after `app.js` (nothing else to load: it cannot be lost with the files it reports) waits for the page's `load`; if `window.SogFrame` is missing and `window.sogLostScripts` is not empty, it replaces `#fView` with the card of a screen that does not load: the sentence `loadMetaDown` with the name of the page, the missing files, « Reload the page » (`loadReload`). Language: `sogFrame:lang`, else the browser's, else French. K3255 keeps the two rows equal to those of `app.js` (no new words).
- **Limit.** Only a lost script is told. An `app.js` that stops for another reason (an exception of its own) still leaves the console as the only witness: another sentence would be needed, and it is not written.

## 26 December 2026 — an exception that stops the start opens the same card (SOG-0986, case K3256)

- **Decision (the ergonomist, contestable).** The limit written under SOG-0985 is lifted: an exception that stops the start of the frame opens the SAME card as a lost script, with its existing words and « Reload the page ». The exception goes only in « Details » and in « Copy the diagnostic », never in the visible sentence; it is written by `textContent`. No new word.
- **What Frame does.** `frame/index.html`: the listener that notes the lost scripts also keeps the first exception of a script (`window.sogBootErrors`, an `ErrorEvent` of the window); the inline block of SOG-0985 became the function `window.sogBootFailed(err)` (one card, the diagnostic in a `<details>`, « Copy the diagnostic » with a fallback that selects the text, the six rows equal to those of `app.js`, kept so by K3255). It is called at the `load` of the page when the frame did not start (`window.SogFrame` missing) and a script was lost or threw, and by `frame/app.js` when `boot()` is rejected (`boot().then(…, e => window.sogBootFailed?.(e))`).
- **Limit.** A start that does not stop (an error caught somewhere, a screen that fails later) keeps its own card or note; only an exception that reaches the load of the page or the rejection of `boot()` opens this one.
- **The address in the diagnostic (C1 of Sécurisation).** The diagnostic keeps the route of the address and never what follows « ? »: until `boot()` has taken the return of IVAO (`takeIvaoReturn()`, after several waits), `location.hash` is `#ivao-return?access_token=…&refresh_token=…`, and a failed start would have copied those tokens. `page:` is cut at « ? » in `frame/index.html` and in the diagnostic of `loadFailed` (`frame/app.js`); K3256 opens `#ivao-return?access_token=…` on a start that throws and finds neither token nor « ivao-return? » in the sentence, Details or the copy field.

## 29 December 2026 — the scope of the flight gives the download, wired: what starts at the start, what never repeats (cases K3259, K3074, K3078)

- **Why.** The flight asks `aerodb.reference.need(flight)` for what it still needs and `take(needs)` executes it (country by country, one job at a time). The first wiring (28 Dec) never asked at the start, on the user's word about the cost upstream (« on limite au maximum les impacts sur les serveurs upstream. Bloquant. »). That reading left a flight entered the day before without its data until it was edited again.
- **Decision (the ergonomist, 29 Dec; Security reads the bounds; contestable by the user).** The base stays: at the first reading of the flight (the start) the watch asks `need` (local, free) and `take` ONLY for what the answer still lists and was not already asked in this session. ONE new bound: a `take` that was tried and FAILED (refusal of the site, 429, source down) is not replayed at the next start for the same flight. It waits for a change of the flight (what the pilot entered: usual aerodrome, departure, arrival, alternates, letter of box 8) or for the pilot's gesture on the failure note. What goes at the start: only what an entered flight still waits for and that did not fail. What does not: a failed need; anything when a screen opens; anything on a clock; anything at a key.
- **The key is not the coordinates.** The key of the watch is only a pre-filter (the same key seen again calls nothing). The decision is what `need` ANSWERS: `take` leaves only for a need that was not already asked in the session. A page that recomputes the route when it opens (Fuel rewrites the flight) calls `need` again (local) and asks nothing as long as the answer holds nothing new. No tolerance on the points.
- **What is kept, where.** `device/need_offer.json` (one writer, `frame/lib/need_memory.js`, read as untrusted input): the flights served (one per key departure-arrival-day, twenty at most, the oldest goes out; codes and days only), the countries whose offer was refused, and the failed needs with the key of their flight (`failKeyOf`: no points, no level). It is in the IndexedDB of the frame like every `device/*.json`, so « Tout réinitialiser » deletes it with the base.
- **« Réessayer ».** Replays exactly the needs that failed in that country (the same `take`, the same slices, which are kept with the failure), nothing more: a failure never widens the perimeter, and a whole country asked again right after a refusal of the site is the worst moment to load its servers. It says what happened (it starts; the station is busy; it did not start). At the start the failure note comes back once per session with its button, so the pilot knows why nothing starts.
- **The words.** The failure note is the existing sentence of the usual aerodrome when a request did not start (`HOME_TX.notStarted`, « … n'a pas démarré. », no cause, no text of the launcher) with its `HOME_TX.retry`; the download is `HOME_TX.building`; the offer button is `FrameJobsView.VERBS.fetch`. No new word.
- **A download that STARTS and then FAILS at the publisher (429, outage, changed page).** `take` answers `started` and the job runs inside the launcher; its outcome is not in the answer of `take`. The frame reads it where the jobs already say it: the pill of the jobs (`frame/lib/jobs_pill.js`) reads the view of every job that ends (state, result, arguments: no new route of the launcher) and now says the END of a data update in an event, `sog-job-end` (`set`, `verb`, `why`, `zones` revalidated, `ok`, `name`). The veille keeps, per country, what it asked (`sentLedger`, session only); a failed end of a job it asked (`why: 'update-data'`, a country of its ledger) is kept exactly like a refusal of `take` (same document, same key, the needs flagged `job`) and not replayed at the next start. The pilot reads the sentence of the jobs, `FrameJobsView.T.endFailed` (« {job} : échec. Signalez-le. », read at its source, the name of the job as the pill says it, composed by the jobs view at the next start), never « n'a pas démarré », which would be false here; « Réessayer » replays exactly those needs. A job that ends well releases its needs. Limits: only a job ended while this page was open and reading is seen (the pill reads while the page is visible and the launcher answers); a job that ended while the page was closed or hidden for good is not, and its need restarts at the next start, which AeroDB (`auto-limit`) and the launcher bound.
- **New with this train.** The demand at the start is NEW: in v3 as it stands, nothing leaves at the start, because `reference.need` and `reference.take` of AeroDB are not in it; with this train they are, and the veille asks (`need` local; `take` only for what the answer still lists and did not fail). A job that is cancelled, or yielded to a gesture of the pilot, is not a failure (the pill says nothing for it).
- **A gesture is never refused; a job of the pilot counts.** « Réessayer » is a gesture of the pilot: it asks `take(needs, { gesture: true })`, exactly the needs that failed: the option is for AeroDB to honour (no memory of the session, no guard of the launcher for automatic requests). Until it does, `tried`, `auto-refused` and `auto-limit` can still refuse it, and the screen then says so (K3074: « n'a pas démarré », no button, for `tried`; « Un autre travail est en cours… » for the guard): never silence. EACH refusal says ITS cause (the ergonomist, 29 Dec): the busy workstation « Un autre travail est en cours… »; the ceiling of the automatic requests (`auto-limit`) `HOME_TX.limited` (« Trop de téléchargements demandés pour l’instant : réessayez plus tard. », no button while it holds, the need not kept); `tried` and `auto-refused` « n'a pas démarré » (never the sentence of another job). The line of the usual aerodrome itself (`home_field.js`, `waits`) says the SAME cause for the same code (the ergonomist, 29 Dec: « un même code de refus dit la même cause partout »): `auto-limit` → `HOME_TX.limited`, `auto-refused` → « n'a pas démarré », neither with a button nor a note (a gesture would be refused at once); only `busy` keeps « se prépareront ensuite ». K3072 writes the expected sentence per language. A data job that the pilot started by hand on a country the veille had also asked in this session, if it fails, counts as the failure of the veille: conservative (nothing restarts by itself; the pilot's gesture or another flight frees it).
- **Not told, not kept.** A `take` that throws or answers nothing (the launcher cannot be reached) is not written and says nothing: it contacted no publisher; it starts again at the next start. A need left waiting (busy, ceiling, refusal of the station, no launcher) is neither told nor kept; the limit of AeroDB bounds the rhythm.
- **Limit.** The memory of the failures holds ONE flight key: a fails, B, back to A: A is asked again (a flight that changes is a gesture, as wished).

## 24 December 2026 — the follow of a ceded job says it waits (SOG-0841 lot 2 reversed on one point; bench A29)

- **What.** `followJob` (`frame/lib/launcher.js`): when the poll reads `cancelled` + `yielded` and the job is not resumed yet, the screen that follows it receives ONE `onProgress({ state: 'waiting', yielded: true, job })`
  per cession (the id being followed). The readouts that follow are those of the resumed job (its progress from the start). The meaning (the ergonomist, 24 Dec 2026): a readout without `state: 'waiting'` is a progress readout, « in progress »; `'waiting'` is the only value the frame adds, and it sets no `state: 'running'` (the launcher's job view, passed as it is, carries its own). A job resumed at the first sight says nothing; a second cession of the resumed job says it again.
- **The rule, written first.** That readout carries **only** `state`, `yielded` and the last known `job` — never `step`, `done`, `total`, `unit` or `log` (a number we do not have is not read). Every caller ignores a `state` it does not
  know: no NaN, no bar put back to zero, no « other operation ». A `waiting` readout of a view means « ceded to a gesture and put back in the queue » (`yielded: true`), never « waits for a lock » (precision asked by BUGS, who sees no conflict: the list of jobs, one row per lock, is read by the jobs screen only). The view of a job (`GET regen/job?id=`) never carries `waiting`: the client says it.
- **Reverses** « The screen sees nothing » of 7 December 2026 (lot 2 (2)): the screen was told nothing of a cession, so a ceded read looked frozen. Everything else of that entry stands (bound of 10 minutes, `gaveUp`, 410, abort).
- **Bench.** A29: one `waiting` with exactly three keys (`job`, `state`, `yielded`), then the resumed job's progress, never `cancelled`.
- **Callers.** The cases per caller are in the next commits, with the guard each owner accepts.

## 29 December 2026 — the words of the launcher cut by AeroDB, each with ONE cause (prepared; not in the base until AeroDB's commit is)

- **The words.** `auto-refused` is said nowhere any more: `auto-running` (a job of the station runs), `auto-nothing` (nothing to take), `auto-gave-up` (the launcher gave up: two failures or two stops by the pilot), `auto-invalid` (request not admitted), `auto-limit` (the ceiling; the gesture does not lift it). They come as they are in `reference.add` `{ state }` and `reference.take` `skipped[].why`.
- **What the screen does (the ergonomist, 29 Dec; `need_say.js` « Réessayer », `home_field.js`).** `busy`/`auto-running` → « se prépareront ensuite »; `auto-nothing` → nothing (not a refusal); `auto-limit` → `HOME_TX.limited`, no button; `auto-gave-up` → « n'a pas démarré » WITH « Réessayer » in the note (the gesture `take(needs, { gesture: true })` passes the guard); `auto-invalid` → the sentence of the failure of the jobs (`FrameJobsView.T.endFailed`), no button; any other word (`tried`, an unknown word, the former `auto-refused`) → « n'a pas démarré », no button.
- **The usual aerodrome has no button for `auto-gave-up`, and needs none**: its gesture is `reference.add`, which IS already a gesture (AeroDB, 29 Dec: `launch` sends neither `auto` nor `slices` and never reads `tried`; the launcher judges only the requests that carry `auto`): a word of the launcher's own initiative cannot come out of `add`, and a « Réessayer » after a failure asks again every time. The branch for `auto-gave-up` in `home_field.js` is therefore never reached by `add`; it stays as the neutral line if it ever is. The note of the watch is another matter: `take(needs, { gesture: true })`, honoured only under a real user activation (`navigator.userActivation.isActive`, AeroDB's condition C1).

## 29 December 2026 — the cause of a failed job (the ergonomist; BUGS `tools/job_cause.py`)

- **One word from the launcher.** At the end of a job that did not succeed the launcher puts `cause` at the top of the job view (like `state` and `result`): one word of a closed list of six, `internal` (ours, or a doubt) › `unreadable` (the file received cannot be read) › `refused` (the site answers and refuses, 4xx) › `unreachable` (it does not answer: delay, refused connection, 5xx) › `offline` (OUR network is missing) › `input` (what the pilot gave cannot be taken: the module says it already); `''` when the job did not fail. Never a text, an address, a path or an HTTP number. The frame reads it only for a job that failed (`state` `error`, or `done` with `result.ok === false`) and only if it is one of the six words (`FrameJobsView.failCause`); anything else is « no cause ». The module's own word (`result.cause`, e.g. `aside-full`) is another thing and keeps choosing the module's table `meta.jobFail`.
- **One file of FRAGMENTS, the sentence is composed** (`frame/lib/job_cause_words.js`, `window.JobCauseWords`; the ergonomist, 29 Dec: « le fragment est la source, la phrase se compose »): `reason[cause]` is ONE fragment per cause, [fr, en, de, es], frozen, with no `{name}`, no final full stop and no « Signalez-le »; `row(cause)` composes the sentence « {name} : {fragment}. » (« {name}: » in en/de/es) and adds the frame's own `report` (« Signalez-le. ») for the causes in `reported` (`unreadable`, `internal`); `{name}` is the name of the job, resolved by the reader. The fragments are the words Données already had (« pas de réseau », « téléchargement refusé », « fichier illisible »); the one change is `unreachable`, « le site ne répond pas » (« le réseau ne répond pas » was mistaken for `offline`). `internal` is the sentence of before, unchanged (« {name} : échec. Signalez-le. »: `FrameJobsView.T.endFailed` IS `row('internal')`, no second copy); `input` is `null`: the frame says nothing, the module that received the gesture says it. « Réessayer » is NOT in the file: it follows the cause (none for `unreadable`: taking the same file again changes nothing and loads the site). Données reads `reason` for its network, offline and unreadable words and keeps its own line of zone (« échec, {fragment} »); the German fragments keep the case that suits both uses (after « : » and after « , »), so there is no second table.
- **The order of a note of the pill** (`sayFail`, nowhere else; the ergonomist): 1) the sentence of the module FOR THIS cause, 2) the common sentence of the cause (`offline`, `unreachable`, `refused`, `unreadable`), 3) the sentence of the module with no cause, 4) the general sentence. A module sentence that does not know the cause does not come before « le site ne répond pas »: the cause tells the pilot what to do. For `internal` or no cause there is no 2): the module first, as before. `input`: only the module, and nothing when it has no sentence. The pill has no « Réessayer » for a failed job (it never had one: the retry belongs to the screen of the verb); the note of the watch of a flight has.
- **The note of the watch of a flight** (`need_say.js` `jobFailed({ zone, name, cause })`): the same sentence, from the same file; « Réessayer » follows the cause (not for `unreadable`, not for `input`, which says nothing); the cause is kept with the failed need (`cause`, validated as the six words when read: a text that is no word is dropped) so that the next start says the same sentence. `internal` or no cause: the sentence and the button of before. The event `sog-job-end` carries `cause` (the word, `''` for a job that did not fail or a word that is not one of the six).
- **Cases**: K3075 (the order, in the pill), K3074 (per cause and per language, now and at the next start), K3051 (the event carries the cause).

## 29 December 2026 — notes: an alert in front of an action note; one gesture, one note (cases K3070, A151, A479)

- **Decision (the ergonomist, 29 Dec).** Order of the notes on a phone, for who takes the place when a NEW note arrives: error, alert (`warn`), action note, information. An alert goes in front of a shown action note of success or information, like an error; never in front of an error or of another alert; only the information waits. The action note that yields goes back to the head of the queue and is counted by « +n » (nothing is thrown). Written under the decision of 24 Dec (N271), which it completes: an information never bumps an action note, an alert now does.
- **What changed.** `yields` in `frame/lib/notes_more.js` has one line more (a `warn` against a shown action note that is not an error or an alert, and not a gesture note). `nextNote` is changed by the later decision below (the drain is another question than the take-over).
- **One gesture, one note (Settings › Access only, not a general rule of `notify`).** When « Enregistrer » finds that the repository does not answer (offline, or the server's refusal), the alert already says « Accès enregistré, mais… »: the note « Enregistré » with « Synchroniser maintenant » (key `access-saved`) is withdrawn by `dismissNote` before the alert is asked, and does not come back behind it (a synchronisation that would fail is not offered). A token that only reads is the same case (the ergonomist, 29 Dec evening: the alert says « Accès enregistré, mais… » too, and the note that offers a synchronisation is withdrawn like the other).

## 29 December 2026 (evening) — notes: the order of the queue when the shown note is closed (cases K3070, A151)

- **Decision (the ergonomist, 29 Dec).** Two questions, two rules, not mixed in the code. WHO TAKES THE PLACE when a note arrives (`yields`, `frame/lib/notes_more.js`): error, alert, action note, information. WHO LEAVES THE QUEUE when the shown note is closed (`nextNote`, `frame/app.js`): what goes wrong first, an error or an alert, in their order of arrival; then the information; the action note waits (it holds until a gesture, it would block the queue; the information goes away by itself in six seconds).
- **What changed.** One line in `nextNote`: the first note of the queue whose kind is `err` or `warn`, else the first without action, else the head. Nothing is lost, nothing moves without a gesture, the « +n » counts the same. K3070 step 7 (an information, an action note, an error, then an alert: the alert comes back before the information that arrived earlier, then the information, the action note last) and A151 (the alert waiting comes before the information that arrived earlier; the second part of the case, « an action note waits », does not change).

## 1 January 2027 — « Noir » (`black`) offered by the frame; « dark by nature » declared once, in `theme.js`

- **Decision (the ergonomist, 1 Jan, at the user's word: « style noir (pas nuit) du plus bel effet pour toute la partie missions », computers only).** The design `black` (tokens written by the design session, `frame/design/tokens.css`) is registered in the four places that list the designs: `DESIGNS` of `frame/app.js` (`desktop: true`, the four names are the design session's), the two expressions of the inline script of `frame/index.html` (the known designs; the ones reserved for the computer) and `DESIGNS` of `frame/help/signaler.js`. No new file: nothing for `sw.js`.
- **The form of « dark by nature » (mine).** The design session's line wrote `root.dataset.design === 'black'` in `themeOf`. Kept as a LIST, not an identifier in a function: `DARK_DESIGNS` (`frame/lib/theme.js`), one line, exported, read by `themeOf` (`dark: tone === 'night' || DARK_DESIGNS.includes(design)`). The tone of `black` stays `day` or `night` (its day and its night are two states, with their own accent and ink: H11); only `dark` differs, and that is what the Map, the graphs and the signs read (`pageDark()`). Case K2742 (the designs are ONE list written in five places) now keeps the sixth: every design of `DARK_DESIGNS` is a design of `DESIGNS`.
- **Why not a property of the entry of `DESIGNS`, or an attribute posed by `applyDesign`.** `themeOf` is read at the import of the module, possibly before the design document is read (the inline script of `index.html` has set `data-design` from the mirror, nothing else): an attribute posed by `applyDesign` would be missing at that moment, so the first drawing of the Map on Noir would be in dark ink on black until the next event; posing it in the inline script too would write the list a third time, and the observer, its filter and the key of the event would have to learn a new attribute. A list read where the reading is done is the one line that cannot be early.
- **Cases.** A409 (`themeOf` of `black`: day, night, auto, a dark device) and K2742 red before, green after; H11 and H12 (the design session's) green with this commit.
- **Seen on the way, not mine.** The launcher refuses a problem report whose context carries a design it does not list (`tools/regen/signalement.py`, `DESIGNS`: `bad-fields`); that list stops at `aqua`, so a report sent while « Carnet de vol » (already) or « Noir » is chosen is refused. To BUGS.

## 1 January 2027 (later) — « Tactique » replaces « Noir »: the same four places, and a kept « black » reads « tactique »

- **Decision (the user, through the ergonomist: « Tactique. », then « Noir = tactique »).** The design `tactique` (V2's navy and cyan; sheet and tokens by the design session) is registered where `black` was, and `black` leaves the lists: `DESIGNS` of `frame/app.js`, the two expressions of `frame/index.html`, `DESIGNS` of `frame/help/signaler.js`, `DARK_DESIGNS` of `frame/lib/theme.js` (the list of the entry above, now `['tactique']`). `frame.css` imports `design/tactique.css` and `sw.js` keeps it in SHELL; the Orbitron font (`shared/fonts/orbitron-latin-wght.woff2`) is NOT in SHELL: it loads on demand, only when the design is chosen.
- **A kept « black ».** « Noir » was offered for a few hours on the user's own device, so a device may keep `{ design: 'black' }` (its document and the mirror of the first paint). It is read « tactique » at the two places that read a design: `designFrom` of `app.js` (the document, then rewritten in the mirror by `applyDesign`) and the inline script of `index.html` (the first paint, from the mirror). No migration of the stored document: the next choice overwrites it. A409 reads it (the mirror says « tactique », no « black »).
- **Not done / to the others.** The launcher's list for a report (`tools/regen/signalement.py`) must list `tactique` before `signaler.js` does (K262, BUGS; asked through the relay).

## 1 January 2027 — one damaged line stops no merge of two devices' files (the relay, from Creation; K3747)

- **Found.** The rule « keyed » built the key of a line with `join('|')` over its fields, and `missions/affectations.json` is written by any pilot: one field `{"toString": 1}` made `join` throw, and the pull loop of the data layer (`frame_data.js`) has no catch around `mergeText`, so one damaged line stopped the union of the files of every path after it. The same reading by `String()` was in `stampOf` (the date of a line, used by every record and every conflict) and in the sort of `journal`.
- **Decision.** A field is read by kind, as in Missions (N441): a text, a number or a boolean; nothing (`undefined`, `null`) is empty; anything else is unreadable. A line with an unreadable key field (or that is not a record at all) has no identity: it is kept as a line of its own (its content is its key), united and removed like any other line, so it is never dropped and never mistaken for another. A date that does not read is no date. A list (`keyed`) or entries (`journal`) that is not a list: the newest file wins and the other is kept as a conflict, as for a record.
- **Not done.** No catch was added around `mergeText` in the pull loop: a throw there is a defect to see, not to hide.

## 1 January 2027 — TOC and TOD read on the constrained path (SOG-1033; amends the entry of 12 December 2026, SOG-0927)

- **What changes.** `verticalPlan` (`frame/lib/vertical_path.js`) still bends the path under the altitude constraints of the points (a SID ceiling in the climb, a STAR ceiling in the descent); its `marks` `toc` and `tod` are now read ON that path: the TOC is the first node at the first level, the TOD the last node still at the last level, their `ft` the level. Until now they were those of the unconstrained base (the quote's climb and descent distances), so the diamonds of the Map's profile, the legs of the navigation plan (`nav_plan.js`) and Atmosphère (`atmo.js`) stood beside the line (the relay, 1 Jan 2027, on the capture of K3721: TOC 62 NM, the path at FL270 only from 74.5 NM; TOD 315 NM, the path descending from 270 NM).
- **Unchanged.** Without a constraint the nodes are the base's: the same marks as before (K3735). A path that never reaches the level keeps the quote's mark: nothing invented, no error, no NaN (K3736). The level changes (`step`) and the quote's figures (time, fuel) do not change: the marks are what the screens draw. ONE computation for the quote, the Map, the profile and Atmosphère (the ergonomist's bound; K3728, K3729).
- **Shown everywhere, counted once (the ergonomist, the same day).** A mark a constraint moved carries `moved: true`; `planPoints(plan)` (same file) gives `{ tocNm, todBeforeNm, climbMoved, descentMoved }`, read by Carburant's tile « TOD avant l'arrivée » and the line TOC / TOD of its brief, so every screen shows the point of the line. The quote still counts the sheet's climb and descent (the fuel on the constrained path is SOG-1036); Carburant says it under the source of its result, only when `moved` (K3737).
- **Who.** V3 Frame agreed that Features edits `verticalPlan` and this entry only; the entry of 12 December 2026 is not rewritten.

## 1 January 2027 — pressure and pressure altitude: one pair, two layers (the ergonomist, through the relay; K3779)

- **Found.** `paFt` (the frame) and `paFt`/`hPaOf` (`modules/fuel/winds.js`, a copy) applied the formula of the troposphere at every altitude: above the tropopause 200 hPa read 31 ft too low and 150 hPa 326 ft.
- **Decision.** The frame owns the one pair (`frame/lib/weather_store.js`): the troposphere as it was (same constants, so nothing moves below 36 089 ft), then the isothermal layer with the scale of `isaAt` (`vertical_path.js`), anchored on the pressure the troposphere gives at the tropopause: no step, and `hPaOf`/`paFt` are exact inverses. `hPaOf` does not clamp (below sea level it rises above 1013.25; the caller clamps); the case compares it to `isaAt` to 0.01 %, so the two atmospheres cannot drift apart. The fuel module drops its copy and imports this pair (its own lot, with K3513: FL386 becomes FL387).

## 1 January 2027 — 150 and 100 hPa, asked only above 200 hPa (the ergonomist, variant B; K3780)

- **Decision (the ergonomist: « on limite au maximum les impacts sur les serveurs upstream. Bloquant. »).** `LEVELS` becomes the one list, 14 levels of today then 150 and 100 hPa (ICON lists neither 175 nor 125); `BASE_LEVELS` is what a flight always asks, `levelsFor(topFt)` says which list a computation needs: all of them only if `topFt` (the highest level the computation will read: flight level, compared levels, fallback level; NOT the one level typed) is above `paFt` of the last base level. Nothing is written in feet.
- **Cost (measured with `cost()`, offline).** 42 variables are 4.2 per place, 48 are 4.8 (+14 %): 12 places 50.4 → 57.6, 0.08 % of the day. Always asked, every kept cell would have been read once more (six variables weigh 1 per place, the minimum) for a flight that stays low; asked only above 200 hPa, a lower flight changes nothing and re-reads nothing, and a higher one asks only the six variables the cell lacks.
- **Refusal.** The six variables are `optional` (the mechanism of the refused variables): a 400 asks again without them (counted once), they are noted refused for the cell and the day, never asked again; the wind of today is never lost.
- **Not here.** The line of the call (`topFt` from `highestFt` of `modules/fuel/winds.js`) is in Fuel's module, and the copy of `LEVELS` of `winds.js` goes with Pre-flight's lot.
- **Offline (Pre-flight, 2 Jan 2027).** With the network down (or falling during the read: Fuel asks again in `cacheOnly`), a higher flight on kept cells that lack only the six variables would have refused the whole reserve (« something is missing ») and lost the wind aloft. In `cacheOnly`, a group whose missing variables are all 150 / 100 hPa no longer refuses: the reserve is served without them (`profilesAt` drops the levels with no value), and nothing is asked. A missing base variable still refuses.
- **Online, the addition fails (Pre-flight, 2 Jan 2027).** Fuel falls back to `cacheOnly` only for an error marked `offline`; a network refused without that mark, a 5xx, a timeout, the quota or the pause reach the reader as they are, and the whole kept forecast was lost because an ADDITION failed (K3513 at FL430). At the same level as the offline fix, in `plan()`: a group whose variables are ALL 150 / 100 hPa (`HIGH_VARS`) that fails, whatever the reason, does not fail the read — the reserve is served without them, nothing is noted refused (only a 400 does that), so the next read asks the six again (the failed call is shared for 3 s between askers of the same address, `SHARE_FAIL_MS`, then forgotten). A group with a base variable fails as before. Fuel's rule « `e.offline` only » (modules/fuel/module.js, Features' file) is unchanged.

## 2 January 2027 — a SID ceiling is of the climb, wherever it stands (SOG-1044; amends SOG-1033)

- **Defect** (the relay, measured on an invented flight of 300 NM, cruise 20 000 ft, climb 30 NM, descent 60 NM, one point of origin `sid` capped at 10 000 ft). With the ceiling at 20 NM (before the model's TOC) the path and the TOC (35) are right. With it at 40 NM the path read `0:0 30:13330 40:10000 100:10000 … 300:0`, TOC 30: the climb never resumed. `flat` (a ceiling held flat up to it) and `slope` (a ceiling reached by the descent slope) were shared at `x <= toc`, so a ceiling after the model's TOC passed for a descent, and `from` (« once the descent has begun the path does not go up again ») then forbade any climb.
- **Rule.** A point of origin `sid` with a ceiling is of the climb, whatever its distance: the nodes before it are held under it (`flat`), no descent slope starts from it (`slope`), and the climb resumes after it at the slope of the model — a node is added where the line reaches the cruise level (`x + (level − ceiling) / climb slope`). TOC and TOD are still read on the path (SOG-1033): the TOC is where the line gets to the level. A STAR, an approach (any origin other than `sid`) keeps the rule of today, and without a constraint the nodes are the base's (K3735, K3729 green).
- **Second piece (the ergonomist, through the relay; K3813).** Under a SID ceiling the line climbed in a gentle slope from the ground to the point (0:0 20:10000) while the slope of the model reaches 10 000 ft at 15 NM: the cut judges the terrain and the airspaces it crosses on that line, and the aircraft was too low on it; the comment of `verticalPlan` already promised « held level up to it ». Between two nodes the path is now the highest one the bounds allow, the lower envelope of six lines (the climb from the left node at the slope of the model, the descent that reaches the right node, the base, a ceiling held level, the slope of a descent ceiling, « no climb again »): a node is added where two of them cross. So 0:0 15:10000 20:10000 then the climb again; on the arrival a STAR ceiling is reached at the slope of the model, held level, then left at the same slope (5 000 ft at 250 NM: 250:5000 285:5000 300:0). The TOC and the TOD are not moved by it (Pre-flight reads them: modules/fuel/level_offs.js, K3803 to K3806); without a constraint the base is the lowest line: no node is added.
- **A point lifted above the bounds (Security and the relay, 2 Jan 2027; K3817).** A SID « at » or « min » above the cruise level, past the TOC (15 000 ft at 50 NM on a cruise of 10 000 ft): the floor lifts its node above what the base allows, and the line went in a gentle slope to the next node (50:15000 100:10000, to the TOD with nothing between). v3 had 50:15000 80:10000 by accident (the ceiling was read as a descent one, its knee fell where the slope of the model meets the level); since a SID ceiling is of the climb (K3807) that node was gone. Rule: toward a lower node, from a node the bounds do not allow at its own place, the path comes down at the slope of the model until it meets them (one node, found on the lower envelope), then goes on as the envelope says; a raised floor in the climb, going up, is left as it was.

## 2 January 2027 — a page not yet read again keeps the words of « Approche à vue » (the ergonomist, through the relay; K3854)

- **Defect.** The user reads « Carte à vue (VAC) · page 1 » where the page is an approach: his charts are not yet read again by the reader that knows how to say `sight`, so the page says nothing and `visualWords` gave the generic words (SOG-1043).
- **Decision.** `visualWords(kind, sight, older)`: `older` true and `sight` absent (or not one of the two words) gives the rank `approach`, for VAC and VACH; a page that says its word keeps it; with `older` false or absent, or with the two first arguments only, nothing changes, and « Carte à vue » stays for a page read again with no recognised heading. No new word, the rows are those of `VISUAL_WORD`. The callers pass what they know: the Map `page.older` (written by AeroDB), Maintenance the inverse of `sightRead`; they are not touched here.
