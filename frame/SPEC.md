# V3 frame — specification (regeneration prompt)

This document describes the frame of the V3 suite well enough to rebuild it without its code. It grows lot by lot;
today it covers the **data layer** (`frame/store/`) and the **application skeleton** (`frame/index.html`,
`frame/app.js`, `frame/frame.css`: navigation, module loader, synchronisation control, conflicts, device). The decisions behind it are in [DECISIONS.md](DECISIONS.md), the
way a module plugs in is in [INTEGRATION.md](INTEGRATION.md), the project brief is
`docs/technique/V3_SPECIFICATION.md`.

**As a prompt**: give this document whole and ask for plain JavaScript files (classic scripts, no build, no ES module
syntax) defining `window.FrameData` and its transports. Every rule below is a requirement; section 2.8 (invariants)
always wins.

## 1. Purpose

The frame is what every module of every V3 application stands on: data, navigation, texts, notifications, module
loading. Its heart is the data layer: **disconnected mode is the normal state**. Every device works on its own copy;
exchange happens in batches, explicitly or periodically, through a transport the device's usages select.

## 2. Data layer (`frame/store/frame_data.js`)

### 2.1 Vocabulary

- **File**: a file of the data repository, named by its path relative to the repository root
  (`disponibilites/RBR/2026-W43.json`). JSON files are parsed; any other file is text.
- **Cache**: one IndexedDB database, `sogFrame`, on the device. Four stores: `docs` (the copy of each file: text,
  `base` = the text received at the last synchronisation, `rev`, date, policy), `pending` (writes not yet sent:
  text, or null for a removal, date, author), `meta` (last known head and tree of the repository, status), `conflicts`
  (losing versions kept).
  The connection is the one the browser keeps open: when the browser closes it (event `close`: the base erased by another tab or by « Clear », storage pressure, a suspended tab) or another page changes
  its version, the page forgets it, and a transaction on a connection found closed reopens it ONCE; if it still cannot, the failure is a `store` error of ours (`e.store === true`, the browser's text in
  `e.cause` and the console, never in the message a screen quotes) (SOG-0839, case A442). The name `sogFrame` is the application's: a test page names its own, `window.SOG_FRAME_DB = 'sogFrame-test'`, set
  before `frame_data.js` (`FrameData.database` says which), and then its reads, writes, `reset()`, broadcast channels and synchronisation lock are all its own (SOG-0840, case A443).
- **Revision** (`rev`): the git blob sha of a file's text, computed locally as SHA-1 of `blob <bytes>\0<content>`, so
  it is comparable with the repository tree. A revision is compared, never interpreted.
- **Transport**: the object that talks to the outside. **Policy**: how a path prefix is read (2.4).

### 2.2 Reads and writes never touch the network

- A read answers from the device: the pending write if there is one, otherwise the cached copy.
- A write goes into the cache's queue only.
- The only read that may wait for the network is the first read of a file that was never fetched, and only if the
  caller asks for it (`wait`).

### 2.3 Synchronisation

- **When**: at start, on the synchronisation button, and in the background every 10 minutes while the device is
  online, plus when the network comes back. One pass at a time across all tabs (Web Locks, `sog-frame-sync`).
  - **Quick pass** with a transport local to the workstation (the launcher and its `data/`, `T.quick`): a write goes
    2 s after the last one, without the git exchange, which keeps its own rhythm.
  - A frequent write that does not matter much (`put(…, { quiet: true })`: the actual position of a flight every
    10 s) waits for the background pass, so that `data/` does not get a commit every 10 s.
  - **On wake**: when the page becomes visible again (phone switched back on, tab brought back) or is restored from
    the back-forward cache, the status is broadcast again, and a pass runs if a write is pending or the last success
    is older than 10 minutes.
  - **After an offline pass**: a new attempt runs after 1 minute, then the delay doubles at each failure, up to 10
    minutes. No action from the user is needed.
- **Pull**: the transport gives the repository head; if it changed since the last pass, it gives the tree (every path
  with its revision). For each path whose revision changed:
  - a path read by no mounted module is skipped;
  - a reference path is fetched again only if it is already in the cache;
  - otherwise the new text replaces the cached copy;
  - if a write is pending on that path, the pending text becomes the three-way merge of base, pending and remote
    (2.5).
  - A path gone from the tree is removed from the cache unless a write is pending on it.
- **Push**: all pending writes leave in **one commit** on top of the head just pulled, never one per write. If the
  branch moved in between (refused push), the layer pulls again and pushes again, at most three times.
- **After a push**: each sent text becomes the cached copy and its base, its revision is the locally computed git
  sha, and the queue is emptied. A write redone during the push stays queued.
- **Result**: `{ ok, pulled: [paths], pushed, conflicts, error }`. A network failure gives `error: 'offline'` and
  loses nothing.
- **Watchers**: they are called with the changed paths after each pass, after each local write, and when another tab
  writes (BroadcastChannel `sog-frame-data`).

### 2.4 Policies

- A module declares the prefixes it reads, each with a policy. The longest matching prefix wins.
- **`document`** (the default) is for the records of the pool (availability, profiles, reports, assignments). Changed
  documents are pulled at every pass.
- **`reference`** is for large, read-only files (the SIA base by zone and cycle, the aircraft base):
  - fetched at the first read only;
  - kept while their revision does not change;
  - fetched again during a pass when the tree shows a new revision;
  - never queued.
  - **Arrival signalled**: a reference that appears or changes in the repository and was never read is not fetched
    by the pass, but its path is signalled to the watchers. So a service that lists them (aerodb's published zones)
    lists again without a reload.
  - **Live tree before the first pass**: until a pass has compared the kept tree with the repository's head in this
    page, the kept tree may come from a previous session (an app resumed on a phone).
    - A read that does not find its file there, and `list`, use the tree of the moment (head read again, tree read if
      it moved), kept in memory only.
    - The kept tree stays the one of the last pull, which thus still knows what changed.
- **Diagnostic** (`FrameData.diagnostic()`, no network), for a report copied from Settings (the frame puts the suite's
  version, `suite`, at its head; INTEGRATION § 10.2):
  - the state (transport, last success, last error, pending, conflicts);
  - the timings (SOG-0400): `timing.pass` (duration and reason of the last pass), `timing.longestRead` (the longest read since the load: path, ms) and `timing.jobs` (the last ten
    jobs of the launcher: waited ms before the start, started at once or bound reached) — a report says where a wait took place;
  - the profile of the page during a task of a second or more (SOG-0430, A2): `page.profiler` = `{ state ('running' | 'idle' | 'off' | 'unavailable'), everyMs, list }`, each of the five at most `{ at, ms, screen, samples, top: [{ fn, file, line, n }] }` (the fifteen busiest functions: name ≤ 80 characters, path of OUR scripts without origin, query or fragment, « (other) » for any other origin, « (native) » for a frame without a script, line, samples); the browser's profiler (`Profiler`, enabled by `Document-Policy: js-profiling`, which the launcher sets on the HTML pages with `<meta name="sog-js-profiling">`) samples every 10 ms; kept in `localStorage['sog-frame-profiles']`, never sent; `localStorage['sog-frame-profiler'] = 'off'` or `SogFrame.setProfiler(false)` turns it off;
  - the long tasks of the page (SOG-0430): `page.longTasks` = `{ count, worstMs, list }`, the tasks of 100 ms and over that the browser reports for the main thread (PerformanceObserver `longtask`: an event, no timer), each `{ at, ms, screen, page }` (instant, duration, the screen that was open — the name only, never what follows « ? » —, `now` for this page or `before` for an earlier one), the last hundred, kept in the `localStorage` of this browser (`sog-frame-longtasks`: never written into the data, never synchronised; written a second after, at once for a task of a second or more; read as an untrusted input) and copied by « Copy the diagnostic »;
  - the kept tree (head, date, number of files, compared or not in this page);
  - the reference paths known in the tree (all, `sia/base/`, `AircraftDB/`) and those cached;
  - the last read that failed.
- **The queue, for the Synchronisation card** (`FrameData.pendingList()`, 1 Nov 2026): `[{ path, module, at, deletion,
  error }]`, never the text, the newest first; `error` is the error of the last pass when it failed (it holds the whole
  queue; a write refused for good goes to the conflicts), '' otherwise. `status()` keeps the count and the same queue.
- **What just left** (`FrameData.lastPushed()`, 5 Nov 2026, SOG-0029): `[{ path, at, result }]`, the last synchronisation that
  tried a send, file by file (`result` `'ok'` or the reason given); not a journal; INTEGRATION § on `lastPushed`.
- A module declares the prefixes it writes. Several modules may declare the same prefix: the prefix is **shared** and
  each of them writes there (for example `pilot/<trigram>/current_flight.json`, written by fuel, read and written by
  maps). The merge rule of a shared prefix is the one of the first module that declares it, so the modules sharing a
  prefix agree on it in their integration guides.
- **`cache`** (a write policy, `{ prefix, policy: 'cache' }`, or `put(path, value, { policy: 'cache' })`) is for files
  of this device only: the last SimBrief OFP, the device's own settings (`device/…`).
  - Written straight into the cache, never queued, never sent.
  - Untouched by pulls, listed with the other paths, removed locally.
  - A module keeps no IndexedDB of its own: it uses this policy.
- **Without a trigram, nothing leaves the device**:
  - `pilot/ANON/…` (what modules write when the identity has no trigram) always takes the `cache` policy, whatever
    the module declares.
  - An entry queued under it before this rule is moved into the cache at the next pass.
  - Removing such a file that the repository already holds still queues its deletion.
  - With no trigram, a pass pulls but sends nothing: neither the batch (`result.held` gives the writes kept back)
    nor the launcher's git exchange, since a commit needs an author. The writes wait on the device.
  - The launcher refuses a batch without a valid author (`[A-Z0-9]{2,5}`, never `ANON`) and any write under
    `pilot/ANON/`; a deletion there is accepted.

### 2.5 Merging a file changed on both sides

- **Trivial cases first**:
  - same text on both sides: keep it;
  - the remote equals the base: keep the local text;
  - the local text equals the base: take the remote.
- **Otherwise, the rule declared for the prefix** (the longest declared write prefix):
  - `record` (default), one record per file. Two versions that say the same thing once parsed (`updated_at` / `updatedAt`
    aside) are no conflict. With a known base the merge is by top-level key: a key changed on one side is taken from it; a key
    changed on both sides to two values is the conflict (counted once per file): the newest wins that key. Without a base (the
    first pass that takes up local copies) or for the current flight (`current_flight.json`, kept whole: its derived sections
    depend on the route): the newest `updated_at` wins the file, the local one on a tie. Dates compare as instants, not as text
    (`FrameData.isNewer`). A record without `updated_at` is dated by `updatedAt` (V2 files not yet rewritten). The loser is
    stored whole in `conflicts` (with `keys`, the keys in dispute, for a merge by key) and an event `frame-data-conflict` is
    fired. Never a blocking question.
  - `journal`, an append-only `{ entries }`: union, sorted by `at`. No loss.
  - `keyed:<field>:<key>[+<key>]`, a list of records in `<field>` identified by those keys: merged record by record
    (added on one side: kept; removed on one side and unchanged on the other: removed; changed on both sides: the
    later instant of `updated_at`, else `updatedAt`, the loser kept). Example: `keyed:profiles:id` for the performance
    sheets.
  - A function `(base, local, remote) → { value, lost }`.
- **Non-JSON text, or JSON that does not parse**: the local text wins and the remote one is kept.
- **Taking a version back**: `FrameData.restore(id)` makes a kept loser the pending write of its file again (sent at
  the next pass) and marks the conflict seen.

### 2.6 Transports

A transport is `{ id, kind }`, plus, when its kind is `remote`, four methods: `head()`, `tree(head)` → `{ path: rev }`,
`read(path, rev)` → text, and `commit(changes, message, parent, remote)` → new head.
- A network failure throws `offline`.
- A refused fast-forward throws `conflict`.
- A refusal (token, rights) throws a readable message.

The transports:

- **`local`** (a page with no launcher, no exchange ticked): no exchange. A pass applies the queue to the cache, and
  the cache is the truth.
  - **Taking up local copies.** The first successful pass with a repository (launcher or GitHub) after local passes
    takes up the copies written here (`adoptLocal`):
    - a copy absent from the repository becomes a pending write;
    - present on both sides with another value: the usual merge with no common base (records: the newest `updated_at`
      wins, the other is kept in conflicts);
    - the same value (whatever the formatting): nothing.
    - The device cache and the references are never taken up.
    - The kind of the last successful pass is kept (`meta.mode`), so this happens once.
  - **Reference source.** `reference` files (the SIA and aircraft bases) still need a source, which
    `configure({ references })` gives: a read-only transport (`head`, `tree`, `read`). The frame passes the launcher
    that serves the page, otherwise the configured GitHub repository, otherwise nothing (the public website never
    carries these bases).
  - Reference files are read from it at the first read, and `list` adds its tree's reference paths to the cache.
  - A local pass revalidates the cached references against it. A failure (offline) leaves the pass successful, with a
    `warning`.
  - Nothing is ever written to the source.
  - The background pass runs when such a source exists.
- **`github`** (`frame/store/transport_github.js`): the data repository through the GitHub git data API, with a
  fine-grained device token (contents read and write on that repository only). The token is kept like the identity, in
  `device/keys.json` (IndexedDB, policy `cache`, never synchronised), left out of backups (`frame/settings/DECISIONS.md`,
  25 Oct 2026; it was in `localStorage` `githubData:frame`, which Safari cleared).
  - `head` is a conditional request on the branch ref: a 304 costs no rate limit.
  - `tree` gets the commit, then its recursive tree.
  - `read` reads a blob (immutable).
  - `commit` makes one tree on the parent's tree (content for written files, `sha: null` for removed ones; a removal
    of a file absent from the tree is skipped), one commit, then a non-forced ref update.
  - A truncated tree is an error.
  - The API is `https://api.github.com`, or a bench's local address (`http://127.0.0.1`, `http://localhost`); any other
    `api` in a setting is ignored, by `clean` and again by the transport (said once in the console), so the pilot's token
    never goes to a host a forged « Rejoindre » link would put there (audit line 118; Settings refuses it at the source).
- **`gitlab`** (`frame/store/transport_gitlab.js`, 29 Oct 2026; from a page without launcher the instance must be in the
  page's `connect-src` — `tools/csp_policy.py` `CONNECT` lists gitlab.com and framagit.org, the hosts of
  `SogConfig.PROVIDER_TABLE.gitlab.hosts`, which serve CORS; a self-hosted instance is reached through the launcher or the
  relay, and a call the policy blocks is said « host not allowed by the page (CSP) », 31 Oct 2026): the data repository
  on a GitLab instance (gitlab.com,
  framagit…) through its REST API v4, with a project access token (one per pilot, named after the trigram, created by
  the administrator, revocable, with an expiry). The device's setting is GitHub's (`device/keys.json`, `FD.github`): a
  pasted project address (`https://<host>/<group>/<project>`) gives `provider: 'gitlab'` and `api: https://<host>/api/v4`,
  and `FD.github(cfg)` hands over to `FD.gitlab(cfg)`. The token goes in the `PRIVATE-TOKEN` header only, to that
  instance only (a `next` link to another host is never followed).
  - `head`: `GET …/repository/branches/<branch>`.
  - `tree`: `GET …/repository/tree?recursive=true`, 100 per page, keyset pagination (`Link: rel="next"`), kept per head;
    revisions are git blob shas, as GitHub's.
  - `read`: `GET …/repository/blobs/<sha>/raw`.
  - `commit`: one atomic `POST …/repository/commits` with `create` / `update` / `delete` actions (from the known tree; a
    deletion of an absent file is skipped), `author_name` = the device's trigram; the head read just before must be the
    parent, otherwise `err.conflict`; a commit that landed on a moved branch (`parent_ids[0]` ≠ parent) says
    `err.conflict` too (the layer pulls, its merge finds its own changes there).
  - `publish` (§ 15.2 of INTEGRATION): one commit per group, base64 for binaries.
  - `canWrite()` (9 Dec 2026, SOG-0879, for Settings' « Save »; both transports) → `true` / `false` (`null` when the server does not say): may this token write to this repository? One read of
    the repository (GitHub, `permissions.push` and the `repo` box of a classic token) or of the project (GitLab, role of 30 or more and a writing scope); same token, same host, same errors.
  - `whoami` (31 Oct 2026, for Settings' « Tester », § 10.36: a personal token, or an expiry missing or beyond a year, is warned there) → `{ bot, username,
    scopes, expiresAt }`: `bot` and `username` from `GET …/user` (true for a project or group access token, carried by a bot user); `scopes` and
    `expiresAt` from `GET …/personal_access_tokens/self` (which carries no `bot`, only `user_id`), `null` when that route answers nothing readable (a refusal of it
    alone is not an error; offline is). Same token, same instance, same errors as the other calls (bench A38).
- **The remote transports' shared base** (`frame/store/transport_git.js`, `FD.git`; refactor R-C6, 30 Oct 2026): what
  `github` and `gitlab` had written side by side, loaded before both (index.html, the service worker's list, the frame's
  list of store scripts to ask again, every bench that loads them). Each transport keeps its addresses, its access header,
  how it reads a refusal and how it lands a commit.
  - `FD.git.caller({ headers, ok, refuse })` → `call(url, opts)`: never cached, **never follows a redirect** (Fetch strips
    only `Authorization` on a cross-origin redirect, not `PRIVATE-TOKEN`: the token is never copied to another host); a
    network error is `err.offline`; a refusal is `refuse(response, JSON body, opts)` → `{ message, conflict }`, thrown
    with `err.status`. GitHub's `ok` takes a 304 (head unchanged).
  - `FD.git.publish(groups, opts, { prepare, land })`: the publication loop — one commit per group in order, `from` to
    resume, cancellation, 100 MB per file, progress, a failure said with the group's rank; `prepare(file, blob)` → the
    transport's entry (GitHub: a blob posted, GitLab: the content in base64 or text), `land(entries, removed, message)`
    → `{ commit, removed }` on the head read just before.
  - `FD.git.b64(blob)`.
  - Bench `frame/store/test/gitlab.html` (noreg A38), against a GitLab API simulated in the page; never the real one.
- **`launcher`** (`frame/store/transport_launcher.js`, workstation): the `data/` folder of the workstation is the
  repository, served by `tools/launch.py`. Every route requires the `X-SOG-Setup` header.
  - `GET /__setup/changes?since=<head>`: the head (a hash of the tree), and the tree `{ path: git blob sha }` when the
    head differs from `since`.
    - **The launcher puts `data/` in order, and says so** (17 Nov 2026, SOG-0400): the fingerprint of each file costs a read of the file (30 to 46 s measured for 9 000 files
      on a cold launcher, 25 ms when warm). The launcher keeps its memory `{ path: [size, date ns, sha] }` in **`data/local/frame_tree.json`** (the workstation's local folder: outside the tree it gives to the page,
      never served, never synchronised; it is the launcher's alone, `tools/tree_memo.py`, written whole through a temporary file) and builds the tree in a **thread** from it at its start: only the
      files whose size or date changed are read. The file is read again as an **unsafe input**: size bound before the read, version, shape and every entry checked (a path with `..`, a separator,
      a control character, a long one; a size or date that is not an integer; a fingerprint that is not 40 hex digits), any defect = a cold start, nothing half taken (I45). While the tree is not
      ready (more than 1.5 s), `changes` answers `{ building: true, done, todo, total }` instead of waiting without a word; a batch written meanwhile makes the result of the
      thread not kept (it would say the state of before). The transport waits as before (nothing is read before the tree) but knows where the launcher is (`building()`), the data layer says it in
      its status (`building`, `treeKnown`) and the frame shows it: **one line in the band under the header** (four languages) on a device that knows a
      tree — the screens that read the repository wait, the rest works — and a **full waiting screen only on a device that knows no tree at all** (`#fBuildWait`, progress bar), which goes when the
      tree is ready (A254).
    - **Read once per load, not again when unchanged** (SOG-0063, 9 Nov 2026): the tree is some 950 KB on the real `data/`. All the
      transports of a page share one reading (`shared.last`) and one request in flight; `head(hint)` sends as `since` the head the data
      layer kept with its tree at the last pass (meta `remote`), so an unchanged `data/` answers `same` and the layer keeps its tree
      (`pull`, `treeNow`, `liveTree` use it): two 946 KB downloads per load fall to one answer of a few bytes. A changed `data/` is
      still read in full. The head answered is **reused for 3 s** by every read of the same load (SOG-0164: a second call, `since=<the new
      head>`, followed the first one for nothing: 593 ms then 703 ms on 10 339 files); a later pass asks again. And `list(prefix)`
      **answers from the tree of the last pass at once** (the screen draws without waiting for the repository); its head is checked in the
      background, once per load, and what changed is signalled by the pass like any reference that appeared.
    - The tree leaves out `.git`, `local/`, conflict and pre-restore copies, regenerated indexes (`_index.json`), and
      the launcher's marker.
    - Under `sia/`, only two folders are exposed: `sia/base/` (the published aeronautical base) and `sia/vfr/` (the
      VFR reporting points taken from the VAC charts: one file per aerodrome and `index.json`). The raw SIA sources
      (eAIP, AIXM, downloads and any other folder) are never in the tree. A write to a path left out of the tree is
      refused with 400 (`FRAME_SKIP` in `tools/launch.py`).
    - A new folder under `sia/` reaches the frame only when it is added to that rule and to this list.
    - Hashes are kept by size and date, so a file is hashed again only when it changes.
  - `read` gets the served file `data/<path>`.
  - `POST /__setup/batch { parent, message, author, changes }`: the whole queue at once.
    - Refused with 409 if `data/` changed since `parent`, so the layer pulls and pushes again.
    - Refused with 400 for a path outside `data/` or excluded, or a `.js` file not in the data format
      (`tools/data_guard.py`).
    - The files are written, then one local commit in the author's name if `data/` is a git repository.
  - **Little Navmap sheets** (aerodb, `frame/aerodb/lnmperf.js`), on a workstation with a launcher:
    - `GET` / `PUT /__setup/lnmperf-folder`: the folder of `.lnmperf` files, kept in `tools/.lnmperf.json` (local,
      ignored by git). It must exist, and the data folder is refused.
    - `GET /__setup/lnmperf`: the list of `*.lnmperf` files (name, size, date, sha). `GET ?name=` reads one, and
      `PUT ?name=` writes one at once (temporary file, then replace).
    - `POST ?name=&action=retire` moves a file to `_removed/`; nothing is ever deleted.
    - Names are a single file name, never a path. A `PUT` anywhere else gets a 405. Same header and size limit as a
      `POST`.
  - `exchange()`, when the usages ask for an exchange and `data/` is a git repository: `POST /__setup/sync`, the
    workstation's git pass (commit of the pool, record-by-record merge, push). It runs at the start of a pass, to
    receive, and after a push, to send. A failure is reported as a warning and blocks nothing local.
- **To come**, same interface: web service, the PHP site.
- **Usages to transports**: single user → local; one user on several devices → github, or launcher and git; several
  users → github, or launcher and git; backend → web service. The interface shows only what the ticked usages need.

### 2.7 The data part of a module's adapter

`FrameData.adapter(declaration)` registers what the module reads and writes and returns:

| Method | Rule |
|---|---|
| `get(path, opts)` | the value (parsed JSON or text), or null |
| `read(path, { policy, wait })` | `{ value, text, rev, cached, pending, at }` or null. `kept` (policy `reference`): a copy older than the tree is returned at once, `stale: true`, the new one read behind and announced by `watch`; `cached`: the device copy or null, never a request; `awaited`: the caller serves something else meanwhile (counted in `status().newer`). `wait`: for a file never fetched, wait for the network; without it, null now and the value comes through `watch` |
| `list(prefix)` | the paths, from the last known tree plus pending writes; null if no tree was ever read (the local transport lists the cache) |
| `cached(prefix)` | the local copies under a prefix, with no network: `[{ path, rev, bytes, at, policy }]` (pending writes are counted by `status`) |
| `holdsAll(prefix)` | yes or no: the device holds every document of the folder, each at the revision of the repository tree (a queued write counts as held, a queued deletion is not asked for; no tree, a file not held or an older copy: no). « Up to date » means « at the tree of the last pass »: a repository that moved since is seen at the next pass. Measured (400 invented reports, phone CPU emulation): the first, cold `holdsAll` takes about 50 ms at 4× (3.7 KB each) and 77 ms (9 KB each), but 85 ms to 158 ms at 6× (low end, large reports); the emulation does not model a phone's disk, so these are a floor for the disk. Later calls answer from memory in under 7 ms |
| `heldDocs(prefix)` | `holdsAll` and the values in one pass: null when `holdsAll` says no, else a Map path → parsed value of every held document of the folder; the frame keeps only path → revision |
| `revalidate(paths)` | these paths only, checked against the repository now (the transport's tree, or the source of references on the local transport): a changed copy read again and announced, a vanished `reference` dropped, a pending write kept, a `cache` file untouched; `{ changed, unchanged, offline, errors? }`, never an exception; also `FrameData.revalidate`, and aerodb has it through its reader (INTEGRATION § 4) |
| `evict(path)` | removes the local copy of a `reference` file (or of all those under a prefix ending with `/`): nothing queued, nothing sent, read again on demand; other copies are never evicted; returns the count |
| `abandon(path)` | forgets the shared read of that path still in progress (nothing is cancelled on the network): the next `read` starts it again instead of waiting on the same promise; for a reader that stopped waiting (aerodb's bound, 31 Oct 2026). A late end of the abandoned read never removes the newer one, and writes nothing: it is given to whoever still waits, never put in the cache nor announced (Sécurisation, line 129) |
| `put(path, value, opts)` / `remove(path)` | queued (or written to the cache for the `cache` policy); refused outside the module's declared writes |
| `watch(prefix, fn)` | fn(paths) on changes; returns the unsubscribe function |
| `status()` / `onStatus(fn)` | `{ transport, online, syncing, lastSync, lastError, pending, conflicts }` |
| `sync()` | asks for a pass now |

The declaration has the form `{ id, reads: [prefix | { prefix, policy }], writes: [prefix | { prefix, merge | policy }] }`.

**Device backup** (`FrameData.dump()`, `FrameData.load(backup, { mode })`), the only backup when the device is
used alone:

- `dump({ references })` returns `{ name, text, counts }`: one JSON file (`sog-frame-export/1`) with the copies,
  the pending writes and the conflicts. Reference bases only with `references: true` (they can be read again from
  their source). Never a token or an access setting (they are not in this database), never the transport state, never
  the weather cache (`cache/weather/`, its ledger included: it can be read again, and its count belongs to this device;
  `load` drops it from a backup and `replace` keeps this device's), never the table of this workstation's state by type
  of document (`cache/data/scope.json`, read from the launcher by Data, SOG-0754: same rule, same reason), never the
  reason of an unavailability (`device/availability/<TRI>/<week>.json`, personal, this device only: same rule as the
  track; `load` drops it and `replace` keeps this device's).
- `archives()` (SOG-0884) returns the states kept before a replacement (`device/archive/`, the last three), newest first: `[{ path, at, counts }]`; an unreadable one is left out. Settings lists them in the Backup card.
- `load(file | text | object, { mode })`:
  - `merge` (default): nothing of this device is lost. A file absent here, or newer in the backup (`updated_at`),
    becomes a pending write (a device cache file or a reference copy is written directly). A pending write here
    always wins; a pending deletion of the backup is never taken. The device's own settings (`device/`: usages,
    identity, level) are never taken: a backup restores data, not this device's transport or identity.
  - `replace`: copies, queue and conflicts of this device are replaced by the backup's, `device/` included (never the
    GitHub access: the token is not in a backup). **A value ABSENT from the backup does not erase the device's** (SOG-0885): a
    `device/` document the backup does not have stays, and `device/identity.json` and `device/usages.json` (the trigram, the
    exchange usage) are completed field by field, the backup winning where it gives a value. The result's `device` counts what
    was kept in whole or in part.
  - Returns `{ added, updated, kept, pending, conflicts }`. A file that is not an export is refused.

### 2.8 Invariants

1. No read and no write ever waits for the network, except a first read with `wait`.
2. A write is never lost: it stays queued until a pass has sent it, whatever fails in between.
3. One pass sends one commit, whatever the number of writes.
4. A version is never overwritten without being kept: a losing version goes to `conflicts`.
5. A module writes only under its declared prefixes.
6. No key or token is ever written to a file, a backup or the repository.
7. The application's database is never erased by mistake: `FrameData.reset()` on `sogFrame` refuses unless the caller names it (`reset({ erase: 'sogFrame' })`, the cases that play the application
   itself); a test page served with the application works on its own database (SOG-0840: « tous mes settings locaux ont sauté »).

## 3. Application skeleton (`frame/index.html`, `frame/app.js`, `frame/frame.css`)

**Start** (28 Oct 2026): `index.html` loads the store (`store/frame_data.js`, `transport_github.js`,
`transport_launcher.js`), aerodb, then `app.js`, as classic scripts in that order. If one store script is missing when
`app.js` runs (lost on the network, no copy in the service worker), `app.js` asks it again once (bypassing the HTTP
cache), then puts itself back in the page and starts from scratch. Still missing: the view shows a card naming the file
with a "Reload" button (×4), never a blank page and never a JavaScript error. Test A28.

**The local transport never asks for attention** (29 Oct 2026): on a device alone (`transport: 'local'`), nothing is ever
"to send": a write waiting in the queue is drained at once into the device's copy. The data state is "on this device"
whatever the queue holds for that instant, so neither the badge of the ⚙ nor the Status block turns amber for it (it did,
for about 25 ms after each write of fuel: journey J2's intermittent failure).

### 3.1 Navigation

- **The screen of the conflicts** (`#conflicts`) is `frame/lib/conflicts_screen.js`, loaded at its first opening like the Settings and
  kept offline (4 Dec 2026, I65).

- **« Anciennes pages (V2) »** (10 Nov 2026, § 7.1 rule 23, SOG-0166): the last entry of the column of every application (a hairline above, a
  muted tint; on a phone the last row of the application menu), opening the frame screen `#legacy` (`frame/legacy.js`) that lists the V2
  pages by group, each in a new tab. No V2 page is among the V3 entries. **Full level only** (21 Dec 2026, the user: « anciennes pages est au niveau complet »): the entry (column and phone menu) AND the screen, `LEGACY.level = 3`; below it the entry is not drawn and `#legacy` says the sentence of the screens of a higher level (K2135).

- An application lists its modules, one short **verb** each, seven at most. **Applications** (29 Oct 2026,
  `V3_SPECIFICATION.md` § 2): named sets of modules of the same frame (`APPS` in `frame/app.js`: rail, bottom bar,
  service screens, name), chosen by the address of the page — `/frame/?app=maintenance`; no `app` or an unknown one:
  `pilot`; nothing is kept on the device (later: the role in the registry). The application lists its modules (order,
  seven at most); a module never knows where it is shelved.
  - **Pilot**: Carburant, Carte, Météo, Compte rendu, Mes vols, Site — the pilot's sequence (the weather is looked at
    before the report, 1 Nov 2026); no Données in its rail; `#missions` here goes to Company (`APP.elsewhere`).
  - **Company** (`?app=company`, « Compagnie » ×4, 1 Nov 2026, the user: « the Missions module is the first, and for now
    only, module of the airline pilot »): Missions alone, in the column and the bar (a one-entry bar stays shown and
    marked); **Everyday level** (`APPS.company.level = 2`, 21 Dec 2026, the ergonomist: the airline is not at the first level; greyed in the switcher with its level said under it below, K2136); its manual `company.<lang>.md` (`intro-company`, the Missions chapter); its icon the
    airline's logo (`airline/settings.json` › `logo`, a file of the data repository: png or webp, 512 KB at most — never svg,
    read by `FrameData.readBytes`, shown by a `blob:` address, fitted — contain, 28 px in the header, 48 px in the switcher,
    the browser tab too), else the plane tinted `--sog-ok`. « Préparer ce vol » (`#fuel?mission=<id>`) goes to Fuel in Pilot:
    `APP.elsewhere: { fuel: 'pilot' }` — the address of a module another application owns is replaced by the same address
    in that application (query kept; the flight in progress is common to the applications).
  - **Maintenance** (**Everyday level**, `APPS.maintenance.level = 2`, 21 Dec 2026, the user: « maintenance est au niveau 2 »; each module keeps its own `meta.level`, and a module that shows several views at several levels gives `meta.levels.views`: the menu takes the level of each ENTRY from its `view=` (`frame/lib/entry_level.js`, a view absent from the table is 3), so the Sheets (2) and Cartes (`data?view=planches`, 2) are at the Everyday level and Données (view « », 3) at the Full level, K2138, K2301; the Administration and the V2 pages stay Full): Données (`modules/data`), then links of the rail that are not modules (`APP.links`): « Jetons des
    pilotes » (`#pilot-tokens`, with a launcher, G2: GitLab project access tokens of the pilots, created, listed and
    revoked by the launcher with the administrator's token; `frame/settings/pilot_tokens.js`; that token — a personal
    access token, scope `api`, the account Maintainer or Owner — is entered, tested and saved on the screen, and each
    refusal of GitLab is said by its reason, 1 Nov 2026), Administration
    (the settings opened on their Administration card, `#settings?card=admin`), « Page de maintenance
    (V2) » (`apps/settings/maintenance.html`, until D3–D5 cover it); on the phone, its modules (Données, Appareils); the help is the
    « ? » of the header, one door (1 Nov 2026). Level Complet. Opened without an address on the launcher's workstation, it lands on the administrator's
    assistant (`#settings?card=assistant`) while the airline is not installed (data/ a git repository with a remote, and a
    name in `airline/settings.json`; 1 Nov 2026). It **opens everywhere**: without a launcher, or from a paired device of the local network, it is
    read only — what needs the launcher hides where it is (the Données module reads without it, Administration's launcher
    panels, the V2 page's link: `launcher: true` on a link).
  - From Pilot, the end-of-cycle line of the Status block opens `?app=maintenance#data` (same tab); Réglages ›
    Administration offers a line « Maintenance » (level Complet, with a launcher).
  - **Identity** (30 Oct 2026, the user, Simplification's rule): each application declares in `APPS` its name (×4), its
    icon (a name of `frame/lib/icons.js`) and its tint (a semantic token, never a colour in the code): Pilot the plane in
    `--sog-accent`, Maintenance the same plane in `--sog-err`. The header shows the icon in the tint before the name; the
    page's title is « <name> — SOG »; the browser tab's icon is the suite's plane (`assets/favicon-flight.svg`), recoloured
    in the tint for an application that asks it (`tintIcon`: Maintenance), drawn again at each change of design or tone,
    written only when it changes.
  - **Switching** (same date): the application's name in the header is a button (`#fApp`, its icon and `#fName`); a tap
    opens the list of the frame's applications in a popover under it (the tab bar's popover, pointing up): each with its
    icon and name, the current one marked; one above the device's usage level (`device/level.json`, not the floor of the
    application shown) is greyed with its level (« Niveau Complet ») and never opened. A tap on another replaces the page
    (`location.replace`) with `?app=<id>` (none for Pilot; the other keys of the query kept) and the anchor of its first
    module; the device, its settings and the repository stay (same origin). Escape, a tap beside it, a scroll, a change of
    address or of size close it. On a phone, when the back button takes the name's place, the button goes with it. Réglages ›
    Administration's « Maintenance » line stays. A manifest per application (to install both on a phone) comes later.
- On a screen (wider than 760 px), the verbs sit in a column on the left (the **rail**): every module that has a screen,
  the current one marked. On a phone (760 px or narrower) there is **no menu button and no drawer**: a **bottom tab
  bar** replaces them (below).
- **Bottom tab bar** (phone only, `APP.tabs`, five tabs at most): **Préparer · Carte · Météo · CR · Vols** (Prepare · Map ·
  Weather · Report · Flights; Vorbereiten · Karte · Wetter · Bericht · Flüge; Preparar · Mapa · Meteo · Informe · Vuelos).
  It is the user's "option A" of 24 Oct 2026 (the flight's path, in the order of a day; `docs/technique/V3_SPECIFICATION.md`
  § 7.1), whose last tab, Réglages, gave way to **Météo** by rule 14 (24 Oct, 22:15: the atmosphere screen is the richest and
  was hidden behind a second touch). **Settings is the ⚙ of the header**, which carries the state badge.
  - **Shape.** The last row of the page grid, sticky at the bottom of the window, on `--sog-surface` with a top
    hairline. Each tab is an icon above a one-word label, at least 44 px wide and high; the bar is 56 px (`--f-tab-h`)
    plus the hairline plus the device's safe area (`padding-bottom: env(safe-area-inset-bottom)`, the viewport has
    `viewport-fit=cover`). `--f-tab-space` (bar + hairline + safe area) is what anything stuck at the bottom of the
    window must clear: the sticky result bar `.f-bar` (`bottom: var(--f-tab-space, 0px)`) and the notifications. The
    view is above the bar in the grid, so nothing hides under it. The notifications also clear a view's `.f-bar` stuck at
    the bottom (30 Oct 2026; also a foot marked `data-f-foot`, SOG-0517): while a note is shown the frame sets `--f-bar-clear` on `.f-notes` (the distance from the
    bar's top to the foot of the window, plus 8 px; followed when the bar, the window or the scroll changes, removed with
    the last note), on a phone and on a computer alike.
  - **The selected tab changes form, not only colour**: its icon switches from the outline to the **filled variant**
    (`frame/lib/icons.js`: fuel, map, edit, list, cloud, settings) on a soft rounded pill (12 to 14 % of the accent mixed into
    the surface); its label takes the link colour and a heavier weight; the others are outline icons in `--sog-muted`.
  - **A tab is a group of modules or a frame screen** (`tabs`, `frame/INTEGRATION.md` § 9). The tab stays selected
    while any module of its group is shown (`#atmosphere`, a module id that is not registered, is skipped without a
    word). Touching a tab opens the last module of its group shown in this session, otherwise the first one at the
    device's level. **One active entry, always** (31 Oct 2026): over a frame screen, the tab of that screen when the bar has
    one, otherwise none (its button is the header's "?" or ⚙) — never the tab of the module underneath; the rail of a wide screen marks the same (the screen's link, or the module). A module in no tab (`website`, `hello`) selects none and stays
    reachable by its address and in the rail. A tab may also list **views** of a module of its group (`views`: Préparer lists
    the fuel module's Sheets view, `#fuel?view=sheets`): they have no tab, only a popover row.
  - **Group popover, no sub-tabs row** (24 Oct 2026, 14:05: "no group sub-tabs row above a fixed module"; rule 14 kept the
    principle "a second touch = more buttons" for every tab with several entries). When a tab has two or more rows (its
    registered modules at the device's level and their views: **Préparer lists Carburant · Fiches**), a **second touch on
    the active tab** opens a small popover above that tab (`.f-tabpop`, a pointer on the tab, 44 px rows, the group's modules
    and views with their icon and verb, the current one marked `aria-current`); a touch on a row switches (a menu choice: no
    "←"); a touch elsewhere, Escape, a scroll, a resize or a change of address closes it; a third touch on the tab closes it
    too. The tab carries `aria-haspopup` (and `aria-expanded` while open). On a tab with a single row (Carte, CR, Vols, Météo)
    the second touch does nothing: it neither reloads the view nor drops what follows `?` in the address. While a frame screen is
    open over the module, a touch on the tab is the ordinary first touch (it closes the screen). No module knows its
    siblings; a module's own tabs (Fuel's Plan / Sheets) stay inside it. On a screen the rail lists the modules as before and
    nothing else is drawn.
  - **Landscape on a phone** (24 Oct 2026, 17:45, `docs/technique/V3_SPECIFICATION.md` § 7.1 rule 7, `frame/INTEGRATION.md`
    § 9.1): `<html class="f-land">` is set by the frame when the window is wider than high, under 1024 px and no higher than 500 px (a phone's height: SOG-0274; one write when
    the value changes, on `resize` and `orientationchange`; `frame-orientation` fired after; the screen's orientation must
    not be portrait, so an on-screen keyboard does not flip a portrait phone). The bar becomes a **rail of icons at the left
    edge** (`--f-rail-w`, 44 px, full height under the header, no label: the label is the `aria-label`; the same popover on a
    second touch, opened at the right of the rail); the 210 px rail is not shown; the header stays at 57 px; `--f-tab-space`
    is 0; the view takes the rest of the width. The designs' bar rules apply to the rail at any width (they no longer wait for
    760 px: the bar is displayed only on a phone and in landscape). The safe areas of the device (notch, home indicator) are
    left free on every side.
  - **A computer** (28 Oct 2026, for the Aqua design, `frame/INTEGRATION.md` § 9.1): `<html class="f-desk">` is set by the
    frame when the window is wider than 760 px with a precise, hovering pointer (`(pointer: fine) and (hover: hover)`) and
    not `f-land`; before the first paint by `index.html`, then on `resize`, `orientationchange` and a change of pointer, one
    write when the value changes; `frame-desk` fired after. Designs only: no layout of the frame depends on it.
- **One place for a state; no layer of the frame over the navigation** (14 Dec 2026, the user: « plus d'icônes sous la ligne d'état »; case A604):
  - What the status line (the sync button of the header) says is never repeated by a band or a floating note. A request limit of the repository is said there, with its countdown, and nowhere else.
    Where the header has no status line (phone), the band under the header is that one place. A clue the line does not carry (a limit that lasts) stays in the band, without the sentence.
  - A reference file read behind the copy the device serves (`status().newer`) is said after the state, without a count (« … · a newer revision is waiting »);
    the line then takes two lines where one would be cut.
  - A screen reader hears a change of state once, in one polite zone (`#fSay`): a limit, a limit that lasts, data/ being put in order, an expired token. The band and the sync button, which carry the countdown, are not live zones.
  - The band under the header (`#fLimit`) is in the column of the content and pushes it: it never covers the rail of the verbs, the bottom bar or the status line.
- **The status block and the badge of the ⚙** (rule 14, 24 Oct 2026, 22:15, which replaces the header's "i" button and its
  pop-up, themselves a replacement of the Préparer status line). The state of the application is read in two places only:
  - **The badge on the ⚙ of the header** (`#fDevice`; `data-badge`, `data-attn`): **green** (`--sog-ok`) when something is
    new (a flight is started, a report is to write), on every width; **amber** (`--sog-warn`) when attention is needed (no
    trigram, writes pending, conflicts, a synchronisation error, offline, the aeronautical base not ready), **phone only**
    (a screen keeps its sync dot and its trigram pastille); amber wins when both apply; no dot when neither. The data line
    and the offline line are a state, not news: they alone never turn it green. The button's name adds "something to see".
  - **The "Status" card that opens the Settings screen** (`data-card="status"`, drawn by the frame, placed first by
    `frame/settings`; `frame/INTEGRATION.md` § 10.2), 44 px lines, a chevron on a line that leads somewhere, a dot (green or
    amber) on the lines that count. The lines, in this order, each when it applies: **"Flight in progress › Map"** (the
    current flight record has `started` not null; touch → `#maps`); **"Report to write for the flight of <date> <DEP>→<ARR>"**,
    one per entry of `cache/flightlog/pending.json` (contract: INTEGRATION § 10; touch → the entry's `handoff` is written to
    `pilot/handoff.json` and `#report?from=flightlog` opens; no `handoff`: `#flightlog`); **"Trigram not set: your
    documents stay on this device"** (touch → the Identity card); the **aeronautical base** while it loads, has no access or is
    not published (touch → the Access card); **the data state**, always ("Data: synchronised 4 min ago · 2 writes pending",
    "on this device, nothing to synchronise", "synchronising…", "n conflict(s) to review", the error), under it "Transport:
    this device / launcher / GitHub" (touch → the Synchronisation card, else Usages; `#conflicts` when there are
    conflicts); **"Launcher: <host> · <state>"** on a launcher (touch → the Access card); **"Offline: working on this
    device's copy"** when `ctx.net.online()` is false; **"Weather: {p} % of the 24-hour quota used"** once the weather layer has called
    Open-Meteo (the share of the 24 sliding hours that the daily limit tests, read from `cache/weather/ledger.json`, « moins de 1 % » under one percent;
    sub-line "Open-Meteo forecasts"; INTEGRATION § 14); **"Aeronautical database: cycle 2610 out of date, to rebuild for 2611"** (and the same for the
    procedures, or "cycle 2611 ends on 25/11, nothing built for 2612" in its last 3 days), amber, from
    `aerodb.publication()` (INTEGRATION § 15.3; no line without that call); and, **on a phone only**, **"Position: <source>"** while a flight is
    started (touch toggles the device's GPS like the header's badge on a screen). The "Help for this screen" line no longer
    exists: the "?" of the header is that. The block follows the state while it is on screen. Four languages.
  - There is **no "i" button and no pop-up** any more.
- **Fixed, full-height view** (`meta.fixed: true`, a module's choice, for a map plus a sheet). The frame puts
  `class="f-fixed"` on `<html>`: no page scroll (`html, body { height: 100%; overflow: hidden }`, the body `100dvh`), the
  header stays at the top, the view takes the grid row between the header and the bar (phone) or the bottom of the window
  (screen), without padding; the module's root `section.f-module` is `height: 100%; min-height: 0; display: flex;
  flex-direction: column`. A fixed module gets no folded help panel (no room; the "?" of the
  header opens its chapter, on a phone as on a screen). A frame screen opened over it (Settings, help,
  conflicts) scrolls as a page. Without `fixed`, nothing changes. **Nothing sits between the header and the module**: no
  sub-tabs row, no padding, no margin (the module's top is `--f-head-h`, measured at 57 px in `maps` and `atmosphere`, 390 and
  1280 px).
  - **Overlay layer** (24 Oct 2026, `frame/INTEGRATION.md` § 9.3): the only controls allowed between the header and the
    module's data block are buttons drawn *over the map*, in a layer the frame gives every fixed module (`ctx.overlay`): a
    left column and a right column of round 44 px buttons (`.f-ov-btn`, 48 px hit area), laid on the module's map area (the
    child of its root that grows) and never on the sheet. Where a column is too long for a low map it wraps to a second
    column on its left. In landscape on a phone the gap between buttons is 4 px (six buttons fit a 333 px map before the column
    wraps).
  - **Full screen** (24 Oct 2026, § 9.4): the frame appends a button to the right column of every fixed module (not in a
    pane) that toggles `<html class="f-full">`: the header and the bar (phone) or the rail (landscape phone), the header and
    the rail (screen) are hidden and the view takes the whole window (`--f-view-h` = `--f-vh`, less the device's safe
    areas); **no exit chip** (removed 24 Oct: the column's button, which then shows "minimize", and Escape leave); it is
    remembered while the page lives (also under a frame screen opened over the module) and reset at a module change; the
    window gets a `resize` event after each change. **Judgement call: on a screen the rail is hidden too** (not folded to
    icons), so the map gets all the width. In landscape on a phone the sheet's column stays and the map takes the rest.
  - **Heights given to modules** (`frame/frame.css`, `:root`): `--f-head-h`, `--f-vh`, `--f-view-h`, `--f-split-h`,
    `--f-pane-h` (INTEGRATION § 9.2). In a dual view the frame itself gives a fixed module its height: the split main
    (`html.f-fixed .f-view.f-split > .f-module`) `--f-split-h`, the module of the pane (`.f-pane > .f-module[data-fixed]`)
    `--f-pane-h`.
  - **Low specificity**: the fixed layout of the module root (`display: flex` column, `height: 100%`) is under `:where()`,
    so any rule of the module (`[data-module="x"] { display: grid }`) outweighs it with no `!important`.
- The address `#<module>` is enough to come back to a screen. What follows a `?` is given to the module as
  `ctx.query`, an object: `#report?from=flightlog` opens report with `{ from: 'flightlog' }`.
- **Usage level**: the device's level (`device/level.json`, 1 to 3, 2 by default, chosen in Settings only) filters
  the menu: a module is listed when its `meta.level` (1 by default) is at most the device's level. A hidden module
  stays reachable by its address. The frame reads each module's `meta.level` once at start.
- **Header on a phone** (760 px or narrower, rule 14, 24 Oct 2026; the name is the module's title for a non-fixed module, rule 16 below): **name · "?" · ⚙ and nothing else**, never wider than
  the window (no menu button; the "←" back button takes the name's place after a passage). a bug icon (`#fSignal`: the report screen; hidden only for an exact final version, `signalWanted()`; SOG-0335) before "?" (`#fHelp`) which opens the help
  chapter of the current screen (the Settings chapter when Settings are open), ⚙ (`#fDevice`) the Settings screen and carries the
  state badge, **in every application** (31 Oct 2026, the user: consistency between applications first). An
  application's bar carries its modules only (Maintenance: Data, and Aircraft at the level that opens it; never Help or
  Administration); a one-entry bar stays shown and marked. The synchronisation dot, the trigram pastille, the position and the launcher badges are not drawn: their state
  is the colour of the ⚙ badge and the lines of the Settings status block (above). Above 760 px the header keeps all of them,
  as before, without an "i".
  - **One row, always**: the header is exactly `--f-head-h` (57 px = 6 + 44 + 6 + the 1 px rule) high, at every width and in
    every state, in the five designs (`height: var(--f-head-h)`, no wrapping, children with no vertical margin). The "back"
    button used to make it 73 px: it shares the class `f-back` with the help's "←" paragraph, whose 4 px + 12 px margin
    added 16 px (DECISIONS, 24 Oct 2026); that rule is now `p.f-back`.
  - The page grid's columns are `minmax(0, 1fr)`, so content never widens the page.
  - The header hides its overflow. The back button shows its arrow only.
  - Each button is a 44 px target that shrinks only when the header is crowded; the page stays at 375 px.
- **Non-fixed modules on a phone** (rule 16, 25 Oct 2026, user's proposal): three rules.
  - **The module's title is the header's name.** A module that is not fixed and declares `meta.title` shows it in `#fName` under
    760 px, in place of the application's name; `<html class="f-titled">` then clips the module's own `h1` to 1 px (it stays for
    screen readers), so the page starts at its content. Fixed modules, the frame's screens (Settings, help) and every width above
    760 px keep the application's name and the visible `h1`. The name follows the viewport (a media-query listener, no timer). When
    the "←" back button is shown, the name is hidden as before, except the module's title, which stays (it is the screen's name).
  - **The "How to use" card has a ✕** (44 px, "Hide" ×4); dismissed, it stays hidden on the device, per module
    (`device/help.json`, `hidden: { <id>: true }`, cache policy), and comes back from the module's chapter in the help
    ("Show the first steps again", under the chapter title, shown only for a dismissed module; it clears the flag, unfolds the
    card and returns to the module). (The "Première fois ?" welcome card is gone since 21 Dec 2026: the first start is the tutorial, frame/help/SPEC.md § 6a.)
  - **The "?" lands on the right paragraph.** `ctx.helpAnchor` (`frame/INTEGRATION.md` § 2) gives the anchor of the current
    screen or step; the address is `#help?m=<module>&a=<anchor>` (a link of the contents is `#help?a=…`: no highlight, the
    highlight is the mark of a contextual arrival). The paragraph is scrolled under the sticky header and highlighted 1.5 s
    (class `f-hl`, accent at 20 %, fades out), once. Fuel: Quote (`fuel-quote`, the whole quote on a wide module), steps
    `fuel-step-1` … `fuel-step-5` (the step shown), Sheets (`fuel-sheets`); Report: `report-step-1` … `report-step-3`
    (`report-steps` on a wide module); Flights: `flightlog-list`, `flightlog-detail` (a line unfolded), `flightlog-current`
    (a flight started). Test A17; A18 for the card; A2 for the header.
- **Times**: every time the application shows is in UTC with the suffix Z (`frame/lib/time.js`). The device's local
  time is added in brackets only next to the departure, the planned arrival and the engine start.
- The frame has three screens of its own: `#help` (`frame/help/SPEC.md`; the header's ? opens it at the current
  module's chapter), `#conflicts` and `#settings` (`#device`, its former name, opens it too;
  `frame/settings/SPEC.md`); and the service screens declared in `APP.screens` (INTEGRATION § 13), drawn by a service and
  loaded on demand: today `#sources` (aerodb's data sources, Full level, links only, `frame/aerodb/SPEC.md` § 5 sexies), which
  replaced the data laboratory `#datalab` on 28 Oct 2026.
- **Start**: the frame mounts the first module as soon as the shell, the device's settings and the transport are
  there. It never waits for a first synchronisation or for the airline's settings.
  - Over a repository's first pass, reading the airline's settings costs the whole ref → commit → tree chain (2.8 s
    at Fast 3G). The frame reads them in the background, and `ctx.airline` always gives the latest.
  - When they arrive or change, `frame-airline` is dispatched on `window`.
  - The relay waits for that first reading only for a host it does not otherwise know (it may be the airline's site).
  - The launcher is looked for only over http: a launcher never serves https, so GitHub Pages saves a round trip.
- **Loaded on demand**: the scripts of Settings (`settings/admin_links`, `config`, `join`, `lib/qr`,
  `settings/settings`), of the help (`lib/markdown`, `help/help`) and of the roadmap (`help/roadmap`) are not in
  `index.html`. The frame injects them, in order, the first time their screen opens (`need`).
  - A screen left while its scripts load draws nothing: the address is checked after loading.
  - A module's help (its folded panel) loads after the module has mounted, never before.
  - `ctx.help.open()` opens the panel already drawn; `ctx.help.link()` is an address.
  - So the menu and the first module never wait for them. The service worker keeps them like the frame's other
    files, so they open offline.
- **The frame's screens** (help, roadmap, settings, conflicts) opened from a module show in the module's area, over
  it. The module stays mounted, only hidden, with its pane.
  - The rail (screen) or the bar (phone) stays in place, with the current module still marked; over Settings, no tab of
    the bar is selected (the ⚙ is the pressed button).
  - Their header buttons are toggles: "?" for help and roadmap, "⚙" for settings, the sync button for conflicts. Each
    is pressed while its screen is open (background tinted with the accent, accent border).
  - A second click on the same button, Escape (unless a dialog is open) or the browser's back closes the screen. The
    module comes back exactly as it was: same address with its query, same step, same scroll. Exception: if what a
    module reads when it mounts changed meanwhile (identity, usages, level, language, transport: a change made in the
    settings), the module is mounted again with it.
  - Closing uses `history.back()` when only one frame screen was opened, otherwise it puts the module's address back
    (`replaceState`).
  - The "←" back link is not shown: this is not a passage between modules.
  - The dual view belongs to modules only: on a frame screen the "Map" toggle is neither shown nor active, and the
    screen takes the whole area. An open Map pane comes back with the module.
  - Choosing a module in the rail or a tab from a frame screen closes it and opens that module.
  - A frame screen opened directly by its address, with no module behind, shows alone as before.
- **Back to the origin module**: a module opened by a passage from another shows "← <origin module>" in the header.
  - A passage is either an explicit `?from=<module>` (`#report?from=flightlog`), or an address set by the previous
    module (the Map's "Edit the route" → Fuel, "Write the report" of My flights through `pilot/handoff.json`).
  - It is not a passage when the user chose the menu, used the back button itself, or came back to an entry of the
    history already seen (back or forward of the browser).
  - The button goes back with `history.back()` when the origin is the previous page of this session, otherwise to the
    origin's address.
  - It disappears at the next change of module. On a phone it takes the place of the application's name. With the
    dual view it is not needed, but it stays.
- **Dual view** (tablet and wide screen, from 980 px): the frame may mount a second module beside the current one.
  - The current module is on the left, a pane on the right, sticky under the header.
  - A module offers a pane through `APP.modules[].pane`: Fuel and Report offer the Map.
  - The header button is a toggle: the pane's icon and its verb ("Map"), 44 px high, never clipped.
    - Pressed while the pane is open: the background tinted with the accent (15 %), an accent border, the page's text.
      Contrast is at least 4.5:1 in the three designs, by day and by night.
    - It shows only above 980 px, decided at once (`matchMedia`, no transition): never half drawn while the window is
      resized.
  - The pane has its own "×", which closes it like the toggle.
  - **Opening by itself**: from 1200 px, a module that offers a pane (Fuel, Report) opens it the first time. Between
    980 and 1200 px it opens only on demand. When the user opens or closes it, the choice is kept for that module, and
    a closed pane stays closed at every width.
  - The address carries it (`#fuel?with=maps`): opening or closing updates the address without remounting the module
    (`history.replaceState`).
  - The open pane is kept per module in `device/layout.json` (`{ panes: { fuel: 'maps' } }`, cache policy).
  - Each pane is an ordinary `mount()` with its own `ctx`; the pane gets `ctx.query = { pane: '1' }`. The two never
    call each other: they are linked only by the records they share, through `watch` (fuel writes
    `pilot/<trigram>/current_flight.json`, the map redraws).
  - The pane is unmounted when the module changes, and when the window gets narrower than 980 px (it comes back when
    it widens). On a phone nothing changes.
- **How the navigation is cut** (29 Dec 2026, the ergonomist: the six cases K3340–K3345 first, then one move at a time, none changing a
  behaviour): `route()` in `frame/app.js` ORCHESTRATES four blocks — the kept pages (`frame/lib/kept_pages.js`, class `KeptPages`: the memory
  of the pages kept, nothing else), the side pane (`frame/lib/side_pane.js`, class `SidePane`: the pane open and `device/layout.json`), the frame screens over a module (`frame/lib/frame_screens.js`, class `FrameScreens`: the screen open, its closing; it never starts the route: `close()` says whether the module is to be mounted afresh and the route does it), the menu, the tabs and the lists under a button (`frame/lib/frame_menu.js`, class `FrameMenu`: what the menu has drawn, the last module of each tab, the list open; a choice puts the address and says `markViaMenu()`); the exit question (`frame/lib/exit_guard.js`, class `ExitGuard`: the declarations « unsaved changes », the question, the address put back on a refusal; it never starts the route: `ask()` says whether the pilot leaves) sits beside them. None of the four calls another or goes
  up to the route, except to READ the navigation token (`navSeq`); what they need from the frame they are given at construction. No cycle. The
  declaration « unsaved changes » stays with the exit question, not with the kept pages: `KeptPages` and `SidePane` are given `forget(key)`.
- Touch targets are at least 44 px high. There is no horizontal scroll at 375 px.

### 3.2 Module loader and context

- A module is `modules/<id>/module.js`, an ES module loaded on demand with `import()` (never a synchronous script).
- It exports:
  - `meta`: `{ id, title, apps, level, reads, writes, files, lazy, net, fixed }`; `id` must match its folder; `fixed: true` asks for
    the fixed, full-height view (§ 3.1); `title` (four texts) is the title a non-fixed module puts in the phone's header (§ 3.1,
    rule 16);
    - `files` lists the other files the module imports, as paths relative to `module.js`, so that they are kept
      offline from the installation (§ 3.6);
    - `lazy` lists heavy files (a map library, about 1 MB) kept by the service worker at their first use, never
      preloaded; a file in both lists is lazy;
    - `net` lists the public hosts a library of the module calls by itself (MapLibre fetches its own tiles:
      `tiles.openfreemap.org`, `tiles.versatiles.org`, `s3.amazonaws.com/elevation-tiles-prod`), `host` or
      `host/path`. This is the one exception to "every outgoing call goes through `ctx.net`": such calls never go
      through `ctx.net` nor the launcher, https only, GET by nature (tiles). The launcher's header and the
      `build_pages.py` meta tag add them to the page's `connect-src` (`tools/csp_policy.py`, read from the meta of the
      application's modules); a local or numeric address is ignored. Images are not restricted by the policy, so
      nothing is added to `img-src`;
  - `mount(el, ctx)`;
  - `unmount()`.
- Before mounting a module, the frame unmounts the previous one and empties its element.
- The context `ctx` is everything the module may use:

| Field | What it is |
|---|---|
| `data` | the module's part of the data layer (2.7), limited to the prefixes of its `meta` |
| `aerodb` | the aeronautical service, one instance for all modules (`frame/aerodb/INTEGRATION.md`); its data adapter is declared by aerodb itself (`AeroDB.declaration()`: SIA base, aircraft base, references, airline, planner, the aircraft registry and its sheets) |
| `t(row, vars)`, `lang()` | texts as `[fr, en, de, es]` rows, `{name}` filled in, French typography; the language of the application |
| `notify(text, kind, o)` | floating notification (`info`, `ok`, `warn`, `err`), closed by itself or by its ✕; shown above a sticky `.f-bar` of the view. `o`: `key`, `action { label, run }`, `ms`, `tap`; `at: 'gesture'` for a note that ANSWERS A GESTURE (« Annuler » of a verdict): at the bottom right on a computer, out of the top stack (in the bottom stack on a phone), one at a time, shown at once. That bottom place does not search for free room as the top stack does: the screen that asks for it keeps its bottom-right corner clear |
| `ask(text)`, `askText(text, { value })` | the frame's own question windows (never a native dialog); promise of true / false, of the text or null. **A question never exceeds the screen** (SOG-0151): the window is at most 70 vh high (`min(70vh, 100dvh - 32px)`), its text scrolls inside it, the buttons stay in view; a module still cuts a list at seven lines (« … et n autres ») rather than rely on the scroll. **`ask(text, { ok, cancel, sections, note })`** (SOG-0197): `sections` = `[{ id, title, lines: [text] }]` (six at most, 500 lines each) draws titled groups, one line per element, **seven lines visible per group and the rest scrolls inside the group** (`.f-ask-lines`), `note` a grey sentence; texts only, escaped, never HTML, and bounded (title 120, line 300, note 500 characters; a null section is skipped); a group of more than seven lines is focusable (`tabindex=0`, named by its title) so that a keyboard can scroll it |
| `net.fetch(url, init)`, `net.online()` | outgoing calls through the frame, never an exception: offline or on a network failure, an immediate 503 marked `x-sog-offline`; same origin: direct; SimBrief, IVAO, VATSIM, aviationweather.gov (METAR / TAF): relayed by the launcher when the page is served by one (`POST /__setup/net`), otherwise direct for the sites that allow it (SimBrief, IVAO; aviationweather.gov sends no CORS header, so without a launcher it gets the 503); the airline's website (`airline.site`, https): the same, GET only (any other method: 503); any other site: 503 marked `x-sog-unreachable` |
| `placeholder(el, height)` | reserves the place of a block whose content arrives later (§ 7.1 rule 22): the height from the first render, a discreet « … », `aria-busy`; returns `done(keep)`; the class `f-hold` and `--f-hold` do it from a stylesheet (`frame/design/primitives.css`) |
| `identity` | read only: the identity record of the device (`trigram`, `ivao`, `vatsim`, `simbrief`), an empty object when there is none |
| `airline` | read only: `{ name, site, pages: { recordFlight, log, fleet } }` from `airline/settings.json` of the data repository (a document, pulled ahead and followed with `watch`; text fields only), an empty object when there is none; no address is written in the code |
| `launcher` | the workstation's launcher, reduced to what `meta.launcher` declares (`{ routes, read }`): `info`, `call`, `job`, `resume`, `read`; null without a launcher, on a paired device and without a declaration (INTEGRATION § 15.1) |
| `publish(groups, opts)` | generated files committed to the data repository through the device's GitHub access, one commit per group, paths under `meta.publish`, a conflict returned (INTEGRATION § 15.2) |
| `weather` | the device's weather layer (INTEGRATION § 14): `aloft`, `grid`, `metar`, `taf`, `world`, `modelFor`, `run`, `spentToday`, all asynchronous; one cache `cache/weather/`, one count of the calls to Open-Meteo |
| `level` | read only (getter): the device's usage level, 1–3; what a screen offers, not a right (INTEGRATION § 6) |
| `consume(...keys)` | the values of those keys of `query`, removed from the address in one write (no new mount); the frame's keys (`with`, `from`, `pane`) stay (INTEGRATION § 6.1) |
| `signal` | the signal of the life of this mount (aborted at `unmount()` and when the mount is left before its end, never by a suspension): requests take it, `mount()` checks it after each `await` (SOG-0874; INTEGRATION § 6.3) |
| `query` | read only: the part of the address after `?`, as an object (empty when there is none) |
| `live` | the actual position during a started flight (on a device of the local network, the computer's simulator, never the device's GPS): `{ status ('off', 'waiting', 'tracking'), source ('xplane', 'lnm', 'gps', 'ivao', 'vatsim', ''), last ({ at, lat, lon, altFt, gsKt, iasKt, trackDeg, source }), gps, enable(), disable() }` (below) |
| `help` | `open(subject)` opens the module's folded "How to use" panel at that paragraph; `link(id)` gives `#help?m=<id>` (`frame/help/SPEC.md`) |
| `helpAnchor(anchor)` | the anchor of the paragraph of the module's chapter that describes the screen or step shown (an id, a function returning one, or `null`); the header's "?" opens `#help?m=<id>&a=<anchor>` and the manual highlights that paragraph once (rule 16) |
| `airline` (event) | `frame-airline` on `window` when the airline's settings arrive (read in the background at start) or change; `ctx.airline` then gives them |
| `dataPlace` | read only (getter): the rank of the data's place during the page's life, a number that moves when the way (launcher, repository, none), the repository's provider, API address, name or branch changes. It says nothing of the place and never carries the token; a changed token alone does not move it (SOG-0828) |
| `owner` (event) | `frame-owner` on `window`. **Emitted by** the frame (`loadDevice`, `frame/app.js`), **when** the device's trigram or `ctx.dataPlace` differs from the previous reading, once the new data transport is plugged; never at the first reading of a page. **It carries nothing** (no `detail`): the listener reads `ctx.identity.trigram` and `ctx.dataPlace`. **Heard by** the Website module, which drops what it has not written, on screen or held after a refused write, also while the Settings cover it or after it was left (INTEGRATION § 6) |
| `tab` | the id of the bottom-bar tab (`APP.tabs`) that groups this module (`'prepare'` for fuel), `null` if it has none (§ 3.1) |
| `overlay` | a fixed module only (`meta.fixed`), `null` otherwise: the overlay layer over its map, `{ left, right, button({ icon, label, onClick, pressed, side }), over(el), refresh(), full }`; the frame adds the full-screen button to `right` (not in a pane) and fires `frame-fullscreen` then `resize` on `window` when it changes (§ 3.1, `frame/INTEGRATION.md` § 9.3, § 9.4) |
| `layout` | the dual view: `{ with }`, the module shown beside this one (the pane for the current module, and the other way round), or `null`. The frame dispatches `frame-layout` on `window`, with `{ main, pane }`, each time the pane opens or closes (Fuel hides "Show the map" while Maps is beside it) |

**Kept pages (SOG-0874, cause 4).** `route()` does not unmount a module that declares `meta.keepAlive` and exports `suspend()` and `resume()`: its page, mounted to the end, is suspended (taken out of the view whole, the notices of its data adapter and of `ctx.live.watch` held by the frame, `suspend()` called) and resumed when it is shown again (put back at once, the held notices delivered, `resume(ctx, { query, changed, away })` re-reads the current values in place). At most `KEEP_MAX` pages (2 on a phone, 3 elsewhere); a change of `mountSig` (identity, language, level, company) drops them; the question before leaving does not concern a kept page; the pane of a kept module is kept the same way (`closePane(true)`). The data adapter carries a non-enumerable `hold(on)` for the frame. Contract and limits: INTEGRATION § 6.3; cases A475, A476; the address changes of one display cycle are grouped by `MOUNT_SETTLE_MS` (16 ms, case A473).

- **Actual position during a flight** (`ctx.live`, a frame service):
  - **When**: it runs while `pilot/<trigram>/current_flight.json` has `started` (set back to null when fuel cancels the
    flight or report saves the report), whatever module is open. It never runs for a flight started more than 24 h
    ago: a forgotten flight does not keep the GPS on.
  - **Sources, in order**:
    0. **This computer's flight simulator**, when a launcher serves the page: `GET /__setup/sim/position` every 5 s.
       - The launcher (`tools/sim_position.py`) asks X-Plane 12's web API (port 8086), then Little Navmap's web
         API (port 8965, `/api/sim/info`). It answers `{ lat, lon, altFt, aglFt, onGround, headingDeg, trackDeg, gsKt,
         source: 'xplane' | 'lnm', at }` (SOG-0447: `aglFt` the height above the ground in feet, `onGround`, `headingDeg` the TRUE heading; each is null — UNKNOWN, never 0 nor « in flight » — when the source does not give it: X-Plane gives
         the three (`y_agl`, `onground_any`, `true_psi`), Little Navmap the height and the ground state only when its API carries them and never the true heading; SOG-0048: `iasKt`, the indicated airspeed in knots, X-Plane only, null when unknown; that the X-Plane dataref is in knots is still to be confirmed in the simulator), or 204 when no simulator gives a position. **Cadence (not
         changed)**: the page asks every 5 s (`LIVE_SIM`; 2 s on the ground, in movement, page visible, when a module asks: `ctx.live.want`, SOG-0753, `frame/lib/live_cadence.js`), the launcher answers at most once a second, `ctx.live.last` follows each fix, and `progress.actual` is written at most every 10 s (`LIVE_WRITE`), only when the
         aircraft moved more than 30 m or changed altitude by 50 ft or more.
       - The two ports can be changed in `tools/.sim.json` (`{ "xplane": 8086, "lnm": 8965 }`, local, never
         versioned). The host is always the local machine, and the launcher makes at most one pass a second.
       - The page's request is bounded (SOG-0622): given up after 8 s (`LIVE_SIM_TIMEOUT`), and the next turn goes out anyway, so a request that never answers does not stop the tracking. **A position that stops arriving is said**: with a first fix received and none for 2 minutes (`LIVE_LOST`), the frame says « Position perdue depuis {n} min. » (a warning, key `live-lost`) on every screen, once per episode, and withdraws it when a fix comes back; the launcher returns a position only from a read made with fresh ids (else 204), so « no fix » tells the truth and a parked aircraft that answers is never « lost ». A fix that cannot be WRITTEN (a full disk) is said once per episode (« Trace du vol non enregistrée : {cause} »), `lastWrite` is given back and the next fix is tried again.
       - X-Plane: the datarefs' ids are resolved by name at every pass, never kept (a stale id could answer 200 with a frozen value after a change of place or a reload of the flight: SOG-0622). Altitude comes from
         `elevation` (MSL), and track from `hpath`, or `true_psi` below 1 m/s. No flight loaded, or a position at
         0° / 0°, means no position.
       - Little Navmap: `indicated_altitude`, `ground_speed`, and the magnetic `heading` as track (it gives no track).
       - The badge shows "X-Plane" or "Little Navmap". While the simulator has given a position in the last 15 s, the
         GPS and the network wait. At start, the simulator is asked first, before the GPS.
    1. **The device's GPS** (`watchPosition`, plus a reading every 10 s): position, altitude, track, ground speed.
       - Permission is asked only by a gesture: the header badge, or `ctx.live.enable()`; never at start.
       - The choice is kept on the device (`device/live.json`); once the browser grants it, the GPS resumes by itself.
    2. **The network**, when the GPS has given nothing for 30 s: the pilot's online session, IVAO (public `whazzup`,
       VID of the identity), then VATSIM (data feed, CID).
       - Every 15 s through the launcher's relay, every 60 s in a direct call (0.7 to 1.7 MB a call on a phone).
       - A position at 0° / 0° (a pilot still connecting) is ignored.
    3. Nothing.
  - **Offline**: the GPS only.
  - **Writing**: only `progress.actual = { at, lat, lon, altFt, aglFt, onGround, headingDeg, gsKt, iasKt, trackDeg, source }` in the current flight (the
    record, `by: 'frame'`), never fuel's or maps' fields.
    - **Cleared** (`actual: null`) when the service stops, whatever stopped it: report saved, departure cancelled, flight
      older than 24 h, here or on another device.
    - Cleared too at a new departure when it is older than `started.at`.
    - So a new flight never shows the previous one's position. Maps also ignores an `actual.at` older than
      `started.at`. It goes through the shared `merge` of
    `frame/lib/current_flight.js`, on the record re-read just before.
    - This is the form maps reads: `at` is ISO, `source` is `xplane`, `lnm`, `gps`, `ivao` or `vatsim`, and `trackDeg` / `gsKt` / `iasKt` may be
      null (SOG-0048: `iasKt`, the indicated airspeed, comes from X-Plane only: null from Little Navmap, the GPS and the network, and when X-Plane or the launcher does not give it — never 0 by default; a 0 read from X-Plane stays 0).
    - The flown track is never in it (the user's decision, 30 Oct 2026): it stays on the device (`device/trail.json`,
      never synchronised, never in a backup) and the modules read it with `ctx.live.trail()` (INTEGRATION § 6); the
      map draws it, and greys a position older than 2 minutes.
    - At most once every 10 s, and only when the position moved (30 m, or 50 ft of altitude). A position that comes
      too early is written at the end of the delay.
    - No synchronisation is forced: the local queue and the usual pass carry it.
  - **Badge**: during a flight, a header badge shows the source ("GPS", "IVAO", "VATSIM", "—" while waiting), the time
    of the last position in its tooltip, and switches the device's GPS on or off (pressed while on).
- **Outgoing calls (`ctx.net`), by site.** The launcher's relay comes first when the page is served by one.

| Site | With a launcher | Without a launcher | Key |
|---|---|---|---|
| SimBrief, IVAO | relayed (IVAO: the launcher's API key) | direct | — |
| VATSIM `data.vatsim.net` (data feed) | relayed | direct (CORS `*`) | — |
| VATSIM (`api`, `my`) | relayed | 503 `x-sog-unreachable` | — |
| aviationweather.gov (METAR / TAF, decoded JSON) | relayed | 503 (no CORS header) | — |
| metar.vatsim.net (METAR, raw text, several airports `id=A,B`) | relayed | direct | — |
| api.open-meteo.com (forecasts: winds and temperatures by pressure level, JSON) | relayed | direct | — |
| avwx.rest (TAF and METAR, decoded JSON) | direct | direct | the device's own, added by the frame (`Authorization: BEARER …`); without one, 503 `x-sog-unreachable` |
| the airline's website (`airline.site`) | relayed, GET only | direct, GET only | — |
| any other site | 503 `x-sog-unreachable` | 503 | — |

- **The weather key** (avwx.rest, for the TAF without a launcher):
  - It is entered on the device in Settings › Weather key and kept with the GitHub token in `device/keys.json` (IndexedDB,
    policy `cache`, like the identity; it was in `localStorage` `githubData:avwx`). `FrameData.dump()` leaves that file
    out, a backup never carries it, and it is never in the repository.
  - The frame adds it to the call itself; no page or module ever reads it back.
  - The settings screen gets `weatherKey { has(), save(key), clear(), test(icao) → { ok, status, message } }`.
- A module loads no global style sheet. It uses the frame's tokens (`--sog-*`) and primitives (classes `f-…`): the
  list, the designs (standard, cabinet, field), day / night and print are in `frame/design/SPEC.md`, the module's
  rules in `frame/design/INTEGRATION.md`.
- Day / night follows the system, and Settings may force either.
- `modules/hello/` is the example module, for developers only. It shows a shared prefix, a cache file, `watch` and
  the texts. It is not part of the Pilot application (no menu entry, no cached copy, no help). On a development
  workstation, `localStorage['sogFrame:dev'] = '1'` adds it to the menu as "Example", and it is kept for offline
  use like the other modules.

### 3.3 Synchronisation control

- The header button shows one state at a time, in this order:
  - in progress;
  - n conflicts;
  - on this device (local transport, nothing pending);
  - offline, with the number of pending writes;
  - synchronisation error;
  - n pending;
  - up to date, n minutes ago.
- Its tooltip gives the transport, the last success, the pending count and the last error, then the pending writes:
  path, module that wrote it, time (five at most). `FrameData.status().queue` gives the same list
  (`[{ path, module, at, deletion }]`, newest first) to the settings screen's synchronisation card.
- On a phone (760 px or narrower), it shows only its dot and a short state: "✓" up to date, the number of pending
  writes, "⟳" in progress, "✕" offline or error, "! n" conflicts, nothing for "on this device".
  - The whole label stays in the tooltip and in the button's accessible name, and the details are in Settings.
  - So the header never makes the page wider than the window, in any of the four languages.
- A click synchronises and says what happened: received and sent counts, conflicts, offline, error. When there are
  conflicts, a click opens the conflicts screen instead.
- With the local transport, a write is applied to the cache at once.
- The button is written only when its state changes. It refreshes every 30 s, and when the network comes or goes.

### 3.4 Conflicts screen (`#conflicts`)

- Each unseen conflict shows the file and its date, the version set aside (this device's or another device's) and the
  version kept.
- Two actions: "Take this version back" (`FrameData.restore`) and "Seen".
- **Each entry shows what differs** (10 Nov 2026, SOG-0136): under the two blocks, « What differs (− set aside, + kept) » lists the lines that differ (longest common subsequence, 400 lines a side, 80 said), « (both versions say the same thing) » when only the line endings differ, and a blank version is written
  « (empty) » — never a blank block. **An entry exists only if a version differs** (`mergeText`): a text that comes back with other line endings, other layout or key order, or equal to this device's last write (the base) is no conflict; an empty remote text is not a version (a file being written, a partial read): the local text stays, nothing is recorded.
- **"Mark all as seen (n)"** (6 Nov 2026, SOG-0043): above the list, `n` = the unseen conflicts (the count of the sync button and of
  the Synchronisation card); one click calls `FrameData.conflictSeen` on each of them and the count falls to zero at once; absent
  when `n` = 0 (even with the seen ones shown). For the old conflicts a device keeps; the two actions of each conflict are unchanged.
- **A write refused for good** (`side: 'refused'`): the transport refused that file itself, not the batch's timing
  (the launcher: a path or file type it never accepts, answered 400 with that `path`).
  - The data layer takes the write out of the queue, so the next writes leave and the button no longer shows a
    permanent error.
  - The screen says "Write refused: <path> — take it back or set it aside", with the transport's reason and what was
    to be written (a deletion says so).
  - "Take this version back" queues it again (after, for instance, setting the trigram); "Seen" sets it aside.
- **Conflicts found outside a pass** (a file of the workstation, such as a Little Navmap `.lnmperf` sheet read by
  aerodb): `FrameData.noteConflict({ path, kept, lost, side })` keeps the losing version in the same form.
  - `path` is the record in the data repository (`aircraft/sheets/<id>.json`), so "Take this version back" makes the
    lost version the pending write of that record.
  - It is counted on the sync button and announced (`frame-data-conflict`), like the conflicts of a pass.
- Conflicts already seen can be shown too.
- Never a blocking question.

### 3.5 Device: usages, identity, transport

- The device's settings are cache files, never synchronised:
  - `device/usages.json`: `single`, `devices`, `users`, `backend`;
  - `device/identity.json`: `trigram`, `ivao`, `vatsim`, `simbrief`.
  - The settings screen (`frame/settings/`) writes them, with `device/settings.json` for its own answers.
  - They cannot live in the shared repository: they decide how the repository is reached.
- **No trigram yet**:
  - The trigram is asked only when it **serves** (15 Dec 2026, one predicate, `trigramServes()` in `frame/app.js`): a remote
    repository (GitHub or GitLab) is set, a write waits to be sent, or a document is filed under `pilot/ANON/`. A device
    that has none of these (the online site on a first visit, a workstation with its launcher and no remote repository)
    asks nothing: no pill, no notification, no dot on the gear; "Trigram not set" stays a calm line of the Status block,
    one tap from the field.
  - When it serves: a header button "Trigram?" opens the Identity card of Settings (`#settings?card=identity`, where the "Trigram not set" line of the Status block also leads), with
    the tooltip of that line (the sentence of the Status block wins if the two ever differ). It is a state to tell, hidden at no level. No notification any more (21 Dec 2026: the
    first-start tutorial asks for the trigram; `localStorage` `sogFrame:trigramAsked` is no longer written).
  - Once the trigram is set (on loading the device, and after each successful pass, which may have read a
    `pilot/ANON/` already in the repository), every document of `pilot/ANON/` moves to `pilot/<TRI>/`:
    - absent there: copied;
    - present on both sides: the newer `updated_at` wins and the other is kept in the conflicts (`side: 'anon'`);
      identical: nothing;
    - then the `pilot/ANON/` document is removed, which sends its deletion when the repository held it;
    - a notification says how many were taken over.
- **Transport**:
  - **On a page served by a launcher** (`__setup/status`), its `data/` is the device's storage. The transport is the
    launcher whatever the usages: reads and writes go to `data/`, one local commit per batch.
    - The git exchange (`/__setup/sync` before and after a pass) happens only if "several devices" or "several users"
      is ticked and `data/` is a git repository.
    - So V2 and V3 see the same files on that workstation.
  - Without a launcher:
    - no exchange ticked → local ("alone on this device");
    - otherwise GitHub when a repository and a device token are set;
    - otherwise local, with a warning that nothing can be exchanged.
  - Changing the settings switches the transport at once.
- The GitHub token is entered on the settings screen, kept in `device/keys.json`, and never shown again; "Cut
  access" erases it (`FrameData.github.clear`).
- **Cut access** keeps the copies and the pending writes; the transport switches at once, in the other tabs too.

### 3.6 Installable and offline application (`frame/sw.js`, `frame/manifest.webmanifest`)

- **Service worker**: registered by the frame for its own folder (scope `frame/`) when the page is served over http(s);
  a native shell already carries the code. It keeps the application files only: the frame (`frame/…`), the modules
  (`modules/…`, tests excluded) and the icon.
- **Not kept**: data (`data/…`, the GitHub API) go through the data layer and its own cache; the launcher's routes
  (`/__setup/…`) and the V2 pages go to the network.
- **A new version, never mixed** (31 Oct 2026): a changed file makes the service worker read the next version **whole**
  into a separate cache (`sog-frame-v1-next`), never into the one open pages read; a read cut in the middle is dropped
  and tried again later; complete, the pages are told (« sog-frame-update ») and it replaces the old one at once at the
  next page load or at « Reload ». An open page never gets a file of another version than its own (bench
  `frame/lib/test/sw_update.html`, A53). Known limit: with two tabs open, the one that reloads takes the new version for
  both, and the other may still mix until its own reload.
- **« Check now »** (SOG-0876): the page sends the worker `{ type: 'check', force }` on a port; the worker reads `frame/app.js` without cache and compares it to its copy, and reads the whole next version when it changed or when `force` (the page has read a `version.json` newer than the one it started with) and the next version is not already complete; it answers `{ ok, ready }` (`ok`: the network answered). On a workstation with the launcher nothing is staged (the next load applies the new version by itself, below). Settings › About shows the result (`frame/settings/SPEC.md`).
- **On a workstation with the launcher** (page served by the loopback: `localhost`, `127.0.0.1`, `[::1]`; 10 Nov 2026, SOG-0168): no question, and
  no second load. At each page load the service worker makes **one request**: the launcher's fingerprint of everything it serves to the frame
  (`GET /__setup/frame-stamp`: path, date and size of every file of `frame/` and `modules/` without `test/` and of the icon, hashed, kept 1 s in
  memory). Equal to the one of its copies: it serves the copy and asks for **nothing else**, not even the file-by-file revalidation of the copy-first mode.
  Different: it asks again for every copy (conditional: `If-None-Match`, a 304 carries no body), replaces the ones that changed in place, drops the
  ones the launcher no longer serves, then keeps the new fingerprint (the page waits 4 s at most; **a re-reading that goes past that keeps going on its own and keeps the fingerprint when it ends, and until then the page reads the launcher, never a copy** — SOG-0957: a slow or busy launcher, a changed branch where every date changes; a read that failed keeps no fingerprint: another try at the next load, the page still reading the launcher meanwhile). A
  launcher that does not answer in 2 s leaves the copy. The page loaded is the one the launcher serves now, at the first load after a fix. The note « Reload »
  stays on every other device (phone, GitHub Pages), where it protects a flight in progress. The page says when it is older than the launcher:
  the launcher's status gives the stamp it puts on `frame/app.js` today (`app`), the page its own (the `?v=` of its script); different, a line
  « This page is older than the launcher: reload » in the Status block, a tap reloads (A117); the launcher serves the folder of a page (`/frame/`, the address of a forced reload) with the same stamps as `index.html` (K144, SOG-0204: before, `app.js?v=0` made the page say it was old after Ctrl+Shift+R); a launcher that stops is a line of the Status block and the sync button's label (« Launcher not answering », A132, SOG-0208: `ctx.launcherState`, `ctx.needLauncher`, INTEGRATION § 15.1; the frame's look every minute and at the return to the foreground says it too, A428, SOG-0692; on a phone, where the header has only the dot of ⚙, one note « Launcher not answering » at each departure and « The launcher is answering again. » at its return, nothing more on a wide screen); the version line gives the commit's time too (`version.time`).
  The same fact is a **cartouche in the header** beside the sync button (`#fStale`: white on a dark red of its own, `#b3261e`, contrast 6.5, pressed `#8c1d18` 9.1 — the same in the five designs and both tones, with a selector weight that wins over the designs' rules for the header buttons (SOG-0407) —, the radius of the design (`--sog-radius-s`: square where the design is square),
  « Old version · Reload ×4 »), shown only when the page is older than the launcher or, on a device without launcher, when the next version is ready (a
  tap reloads, or takes it); `hidden` otherwise: nothing reserved, the header keeps its height (not a banner: it would push the screen, § 7.1 rule 22; A118).
  It is **a cell of the header of its own**, never on a neighbour (10 Nov, the user's refusal: « le cartouche rouge est mal placé, le texte déborde »): one line, square,
  white on the dark red, and when the room is short `fitStale` shrinks it by steps — « Version ancienne · Recharger », « Recharger », a square dot — the first step
  where no rectangle of the header cuts another, no neighbour's text is cut (the application's name included) and the header does not overflow; the whole label stays in
  `aria-label`, the sentence in the tooltip (A122: a long sync state, 390, 768, 1280, 250).
- **An open page learns that the launcher serves another frame** (17 Nov 2026, SOG-0407; the user: « plus de bouton pas à jour, rafraîchir », he tested old pages without knowing):
  the comparison of `frame/app.js`'s fingerprint alone saw nothing when a module, `recette.js`, `roadmap.json` or the data layer changed. The launcher puts the
  fingerprint of **everything it serves to the frame** (the one of `GET /__setup/frame-stamp`, `frame/` and `modules/`) in the page it serves (`<meta name="sog-suite">`
  in `frame/index.html`, so a copy kept by the service worker keeps the fingerprint of its own version) and says it in `GET /__setup/status` (`suite`); the page
  compares its own with the launcher's at opening, every minute and when it comes back to the foreground (the probe of SOG-0215), and the same cartouche (`pageOlder()`
  in `frame/app.js`, phone included) and the same Status line appear as soon as either fingerprint (app.js or the whole frame) differs. Never a reload by itself: a tap
  reloads, and what is written stays in the local queue. Without launcher (GitHub Pages, a phone paired through the network): unchanged, the service worker's note.
  A249 (red before: no cartouche when the status' `suite` changes).
- **The new version said until it is taken**: the note says the flight in progress and the pending writes are kept; set
  aside (✕), it comes back at the next calm moment — a module change, the app back to the front — at most every 5
  minutes; the Status block carries « New version available · Reload » (badge of the ⚙) meanwhile. Never an automatic
  reload (A65).
- **Serving**:
  - A file is served from its copy at once and checked again in the background.
  - A copy is keyed by its path without the `?v=` stamp, so it is one copy whatever the stamp.
  - The page (`frame/`) is kept as `frame/index.html` and checked again at that same address. The launcher stamps
    `index.html` but not the folder address, so comparing the two would always find a change.
  - Without a copy, the file comes from the network and is kept. Offline with no copy: a 503 marked
    `x-sog-offline`.
- **Installation**: the frame's files are kept. The page then sends every file of every module of its application
  (message `precache`): each entry point and the files its `meta.files` declares (paths relative to `module.js`). So
  every module opens offline after the first visit, even one never opened. A file a module imports without declaring
  it is kept the first time it is loaded; a module that fails to load sends its entry point only.
- **Help**: only in the application's language at installation. The page adds to `precache` the files that
  `SogHelp.files(lang)` gives: the manual `pilot.<lang>.md`, and each tutorial in that language, plus English when the
  language is neither French nor English. Another language, and the tutorials' captures, are kept the first time
  they are read.
- **New version**:
  - when a background check finds a changed file, all copies are fetched again, so the new version arrives whole;
  - then the open pages receive `sog-frame-update` and the frame shows "A new version of the app is ready" with a
    "Reload" button.
  - "Reload": if a service worker is waiting, the page asks it to take over (`skip-waiting`) and waits for
    `controllerchange`. Otherwise it asks the active worker to fetch every copy again without the browser cache
    (`refresh`, answered on a message port). Then it reloads. It waits 8 s at most, then reloads anyway.
  - A launcher clears its site's browser cache at its first page (`Clear-Site-Data`), so after a launcher restart the
    new version is simply served.
- **No storage for copies** (private browsing, quota, failure): the service worker installs anyway and lets requests
  through to the network. The application works, without offline.
- **Manifest**: name "SOG — Pilote", start and scope `./`, standalone display, colours, SVG icon.
- **Orientation**: locked to portrait for now (`orientation: portrait` in the manifest, `screen.orientation.lock`
  attempted when the application runs installed; a browser page cannot be locked and the call's failure is ignored).
  The Capacitor shell of the V3 frame, when it is built, sets `UISupportedInterfaceOrientations` to portrait on iPhone
  (iPad keeps every orientation) and `screenOrientation="portrait"` on Android. The landscape layout is to decide
  (`docs/technique/V3_SPECIFICATION.md` § 7.1); the lock goes when it exists.
- **Offline start**: on the data already cached, the frame, the module and the synchronisation control are drawn with
  no error. The transport falls back as § 3.5 says. When the network comes back, the launcher is looked for again
  and the transport follows.

### 3.7 Publication (GitHub Pages) and the iOS shell

- **One site for two branches**: a repository has one Pages site, and each deployment replaces it whole.
  `.github/workflows/pages.yml` (the same file on develop and on v3) runs on a push to either branch, checks out both,
  and builds each with its own `tools/build_pages.py`:
  - V2 (develop) at the root of the site;
  - V3 (v3) under `/v3/`: the Pilot application is `/v3/frame/`, and its service worker's scope stays `/v3/frame/`.
- **Start page** (`tools/build_pages.py --start frame/index.html`): the root `index.html` of the built site becomes a
  redirect to that path, query and anchor kept; the path must be part of the site. It is for the Capacitor shell,
  which opens `index.html` at the root.
- **Root of the site** (`tools/build_pages.py --root-only _site --start v3/frame/`, SOG-0278 / Q-0039): the root of
  the published site sends to the V3 application. The mode writes ONLY `_site/index.html` (a redirect: meta refresh, a
  visible fallback link, the page's own script that keeps the query and the anchor, a relative address, the CSP meta),
  erases and builds nothing; `pages.yml` runs it as one step after the two builds (the V2 build empties its folder).
  The V2 pages (`apps/…`, their deep links), the manifests, the service worker, `/v3/` (the old menu of the v3 branch)
  and `/v3/frame/` keep their addresses; the V2 home itself is no longer served (the V2 pages stay open from « Old pages
  (V2) », K208). Case K231.
- **Capacitor shell** (`mobile/`): name "SOG Pilote", same app id, opening on the Pilot application. It runs without a
  launcher and without a service worker (no http(s) origin); data go through the `github` transport.
  `.github/workflows/ios.yml` is paused and unchanged: when it resumes, it needs `--start frame/index.html` and the v3
  branch.

### 3.8 Registry bridge (launcher side, `tools/report_bridge.py`)

V3 reports (`cr/reports/<year>/<CR number>.json`, `sog-report/1`, `modules/report/SPEC.md` § 4) are replayed into the
V2 registry `cr/missions.yaml`, so that V2 and CPCO see them. Never the other way.

- **When**: at every batch the launcher receives (`/__setup/batch`, the registry joins the batch's commit) and at every
  exchange (`/__setup/sync`: before the pass, so the registry leaves with it; after, when files were received, the
  registry leaves at the next pass). Without a launcher, the registry is updated at the next pass of a workstation
  that has one.
- **How**: the V2 entry is the record without `schema`, `updated_at` and `by`; its identity is V2's key
  `family|metadata.missionId|metadata.date`. An absent key is added at the end; a present one is replaced when the
  record brings a different value (keys that V2 added alone, its defaults, do not count). Nothing is ever removed.
- Only the replaced or added entries are rewritten, in V2's exact format (`M.toYaml`: every string double-quoted,
  indent 2); the rest of the file keeps its text. `updatedAt` becomes the newest `updated_at` replayed, at least the
  old value plus 1 ms, so two workstations replaying the same records write the same file.
- The text is read back and checked before it is written; an unreadable registry is never rewritten (the reason is
  shown in the launcher's console).

### 3.9 Shared pure code (`frame/lib/`)

A module never imports from another module. Code that two modules need goes to `frame/lib/<name>.js`. It is owned by
one module (or the frame), which alone changes it; the others import it as it is. Such code is pure functions (no
page, no storage, calls through the `ctx.net` or reader they are given), or, for `dom.js`, rendering helpers that
touch only the element they are given.

| File | Owner | Used by | What it does |
|---|---|---|---|
| `frame/lib/last_flight.js` | report | report, flightlog | "my last flight" on IVAO and VATSIM (the V2 launcher's route in JavaScript): the flights of the last 7 days, then one flight's details |
| `frame/lib/js-yaml.min.js` | flightlog | flightlog | js-yaml 4.3.2, a copy of V2's vendored library, to read V2's YAML registry |
| `frame/lib/external_links.js` | fuel | fuel | "Open in" links (SimBrief, SkyVector, Navigraph, ChartFox): the pure part of V2's `shared/external_links.js`, translation passed as a parameter |
| `frame/lib/current_flight.js` | fuel (merge), frame (the flight in time, written by the Map's recoding, reviewed 28 Oct 2026) | fuel, report, maps, the frame | `merge(stored, mine, { fields, progressKeys, by })`: each author of the current flight (`pilot/<trigram>/current_flight.json`) re-reads it and replaces only its own fields; `progress.actual` belongs to the frame (its position service writes it with `progressKeys: ['actual'], by: 'frame'`). The flight in time: `isStarted`, `refTime`, `legTimes`, `etaOf(f, now)`, `plannedPositionAt(f, now)`, `TAXI_MIN` (derived from `started.at` / `planned_at` and `quote`; longitudes by `geo.js`, positions along the great circle; INTEGRATION § 6, `modules/maps/SPEC.md` § 13). `flight.missionAs` (SOG-0442, a field of Fuel's, written in the gesture that writes `mission`): the capacity in which the flight follows its mission, a closed list `MISSION_AS` = `'mission'` \| `'convoyage'` \| `'ferry'`, read by `missionAsOf(f)` (absent or outside the list: `'mission'`); it never leaves the suite (no flight plan file, no export); case A431. Bench `frame/lib/test/current_flight.html` |
| `frame/lib/clipboard.js` | fuel | fuel, report, website, settings | `copyText(text, { box, near })` → `'clipboard'` \| `'exec'` \| `'shown'`, and `canPaste()`: copies also over http (a paired tablet has no `navigator.clipboard`), falling back to `execCommand` and then to a selected field shown next to the button |
| `frame/lib/fold.js` | (every module; none migrated yet) | data, settings, fuel, report | the `<details>` fold, pure: `fold({ cls, attrs, key, open, title, head, sumCls, sumAttrs, body })` (the tag; the caller's class and `data-` attributes kept), `wireFolds(root, set, { get })` (one capturing `toggle` listener: `set(key, open, el)` only when the value changes; returns `off`), `foldOf`, `openFold`; keeps no state (INTEGRATION § 12f) |
| `frame/lib/csv.js` | stats (SOG-0521 (2)) | stats (journals of the Fuel Phase Monitor), aircraft and report (through `parseWindows`); fuel measures to come | the common reader of text files with columns, pure: `parseCsv(text, { maxText, maxRows, maxCols, delimiters, delimiter })` → `{ records, delimiter }` (separator detected on the first line outside quotes, BOM removed, LF / CR LF / CR, doubled quotes, line break in quotes, blank rows dropped; bounds 64 MB, 500 000 rows, 200 columns; `Error.code` 'too-large', 'too-long', 'too-many-columns', 'unclosed-quote', 'empty'), `readTextFile(file, { max })` (a chosen file; `.gz` decompressed in the page and cut at `max` WHILE it decompresses), `LIMITS`; bench `frame/lib/test/csv.html` (A496) |
| `frame/lib/precision.js` | affectation | missions, report | the pure judgement of a precision landing (SOG-0507, SOG-0516): `PRECISION`, `TIERS`, `tierOf(distNm)` (the four tiers, bounds included), `TIER_TEXT` (their words in four languages), `landTier(rule, fix)` → `{ tier, distNm }` (the tier is always RECOMPUTED from the fix on the mission's rule) and `precisionLandings(drawers, book)` → `[{ id, tier, distNm, at }]` (the landings of a raw, untrusted logbook, bounded: 12 drawers, 10 proofs, never throws) |
| `frame/lib/time.js` | frame | the frame, fuel, maps, report | the application's times: all in UTC with the suffix Z. `fmtZ(iso)` → "16:30Z"; `fmtZLocal(iso)` → "16:30Z (18:30)", the device's local time in brackets, only next to the departure, the planned arrival and the engine start; `fmtDateZ(iso, lang)` → "23/10/2026 16:30Z", the UTC date in the language's writing. The frame uses it for its own times (sync button, conflicts, position badge) and gives it to Settings (`time`) |
| `frame/lib/dom.js` | frame | any module (fuel, report, flightlog first) | `keepScroll(box, draw, { focus })`: draws without moving the scroll and without losing the field being typed in. It keeps the scroll position of every scrolling container above `box` (the page included) and holds `box`'s height during the draw. It puts the positions back after the draw and on the next two frames, the two frame replays only if the scroll has not moved since the previous restoring (a scroll made by the hand in between stays). It finds the focused field again (by `data-k` / `data-i`, or by `id`) and restores its value, its focus (`preventScroll`) and its selection. It replaces the three copies made in fuel, report and flightlog |
| `frame/lib/opacity_slider.js` | maps (Maintenance › Cartes, `modules/data/planches_map.js`) | data, maps (the chip of a laid chart) | `opacitySlider(host, { label, name, lang, value, className, onChange })` → `{ el, value(), set(part), refresh() }`: the common opacity slider « Planche ──●── 55 % »; label optional, `name` (screen reader) required, `START_OPACITY` = 55 %, 10 % to 100 % by 5 %; its flex line and `[hidden]` rule are in `frame/design/primitives.css`, the place and the background are the caller's (`className`). |
| `frame/lib/day_text.js` | frame | the frame | a date `AAAA-MM-JJ` said as the language writes it, never ISO on screen (SOG-0875): `FrameDayText(v, t)` → `02/12/2026` (fr, en, es), `02.12.2026` (de); the language is the one of the caller's `t` (`t(['fr','en','de','es'])`); a value of another shape comes back as it is. `FrameDayText.time(v, t)`: an instant (Date, milliseconds or ISO text) at the device's hour, or a wall hour `10:00` (the commit time of the version) as it is, to the minute: `05 h 57` in French (two digits), `05:57` elsewhere, `''` if unreadable — `FrameDayText.moment(v, t, { short })`: a date followed by an hour with the word of the language (`10/11/2026 à 09 h 40`, `at`, `um`, `a las`; `v`: an instant or `{ date, time }`; `short`: no year; `relative: true, now`: « aujourd'hui à 12 h 10 » for an instant of the day of `now`, the short date otherwise — `frame/lib/time.js` `fmtMoment` is a thin caller of it); `FrameDayText.date(v, t, { short })`: the day of an instant — the one writing of the hour of the Settings screens (check of the version, test of a token, archives, date line of a report); the Z hours of the aviation data (`frame/lib/time.js`) stay as they are. Used by Réglages (the version date of « À propos », the lists of devices and tokens, the IVAO expiry, the sentences of the token expiry). A classic script loaded before `app.js` (in the offline list of `sw.js`) |
| `frame/lib/atc_watch.js` | frame | the frame (`ctx.atc`), maps | the ONE reader of the IVAO and VATSIM streams (SOG-0381 lot 2): read every 90 s (floor 15 s) only with the layer lit by the pilot (`device/atc.json`), the page visible and a flight started or the Map mounted; layer off, no timer, no request. `FrameAtcWatch.of(life)` → `{ want, wanted, last, on, announcer, told }`; during a started flight without the Map it says what `announceOf` returns, once per key, with a touch that opens the Map on the view |
| `frame/lib/size_text.js` | frame | the Settings kit (`size`), the watcher of the controllers | THE function that writes a size, one for the whole frame: binary units (o, Kio, Mio, Gio ; B, KiB, MiB, GiB), a no-break space between the number and the unit, one decimal above the Kio; `FrameSizeText.size(n, t, lang)`, the language from `t` when not given. |
| `frame/lib/jobs_view.js` | frame | Settings (`settings/jobs.js`) | « Launcher jobs » (SOG-0916): also the entries the rail of Maintenance gets at boot (`railLinks`: the jobs, then « Cartes » → `#data?view=planches`, both with the launcher of the computer only); `accept` revalidates the list of the launcher (closed codes, short words, bounded numbers), `view` says it in lines of text in four languages (what — how long; who, from where · why; a third line for an anomaly or an explanation), `cutSay` tells a page whose job was cut who cut it; pure, classic script `window.FrameJobsView`, loaded with Settings. |
| `frame/lib/jobs_pill.js` | frame | `frame/app.js` (pill, band, State card), `frame/lib/launcher.js` (`busy.list()`) | The progress pill (15 Dec 2026, mock-up BON of the ergonomist): a job of the launcher that runs is said at ONE permanent place — the header pill (`data-state="work"`, a thin thread at its foot; a phone: the `#fLimit` band, which gives way to any warning already there) — with its count (« Procédures · Construire — 117 sur 141 », the charts: « Cartes VAC · 120 sur 420 (2 sur 3) », the kind being the word of the `step_code` of the entry, never its text, « resumed » until the count moves, « · + n » for more, the duration and a thread with no measure when the launcher gives no total, never a time left). ONE read: the existing reader of the launcher (`regen/list`), only a visible page and only on the workstation with the launcher, 5 s at rest, 2 s while a job runs, bounded to 1.5 s, at once after a job started by a gesture (`sog-job-start`). The count never goes back. The end of a job (one read of `regen/job?id=`, no follow) is ONE notification with the count found; a failure keeps the pill orange until the detail is opened; the State card draws the jobs (the same drawing as the card of Settings, with « Stop »). Classic script `window.FrameJobsPill`. |
| `frame/lib/sync_kind.js` | frame | `frame/app.js` (`paintSync`, `paintBadge`) | The colour of a synchronisation state (16 Dec 2026, the ergonomist): ONE table state → kind of the design (`KIND`), read by the pill of the header and by the dot of the gear; `dot(btn, state)`, `gear(btn, state)`, `set(el, kind)` write only when the value changes. `window.FrameSyncKind`. |
| `frame/lib/airspace_entry.js` | Features SOG (SOG-0381; reviewed by the frame and Securisation) | maps (the perimeter band, the « Dans » / « Bientôt » lines and notes), the frame's watcher (`atc_watch.js`) | the ONE entry calculation for online controllers, pure: `atcParse` (closed fields only, never throws), `perimeterFor(P, c)` (AeroDB's perimeter), `entryOf`, `announceOf({ fix, items, opened, perimeter, read, t })` → the announcements (`'open'`, `'soon'`) |
| `frame/lib/notes_more.js` | frame | the frame | the pile of floating notes holds three at most on a screen (SOG-0886): `FrameNotesMore.cap()` is how many are shown at once (one on a phone, three on a screen), `paint(box, n, t)` the chip « +n » at the end of the pile for the n notes that wait (never on a phone), `tap(n, o, drop)` the text of a note as a button when `notify` gets `o.tap` (SOG-0381); `notify` keeps the queue |
| `frame/lib/profiler_wait.js` | frame | `frame/app.js` (`SogFrame.profiler()`, `__frame.profiler()`: the answer while `long_tasks.js` is not loaded; SOG-0430) | The state of the page profile before the long-tasks module is loaded — `{ state: 'idle', everyMs: 0, list: [] }`, frozen, never `undefined`; moved out of `frame/app.js` (29 Dec 2026, I65) |
| `frame/lib/kept_pages.js` | frame | `frame/app.js` (the pages kept in memory, `ctx` of the page suspended; § 3.1) | The memory of the pages a module asks to keep (`meta.keepAlive`; INTEGRATION § 6.2): suspend, release the notices held, throw the oldest away beyond the bound; moved out of `frame/app.js` (29 Dec 2026), the same code, what the frame knows given at construction |
| `frame/lib/side_pane.js` | frame | `frame/app.js` (the double view; § 3.1) | The side pane of a module (`#fuel?with=maps`, `device/layout.json`): open, close, suspend through the kept pages, the header button, the toggle; moved out of `frame/app.js` (29 Dec 2026), the same code, what the frame knows given at construction (the current module and the frame screen in READ only) |
| `frame/lib/frame_screens.js` | frame | `frame/app.js` (the screens of the frame over a module: help, roadmap, Settings, conflicts; § 3.1) | The frame screen open over a module (the module stays mounted, hidden) and its closing (Escape, the button, the browser back; the module comes back at its scroll, or is mounted afresh when the settings changed meanwhile); moved out of `frame/app.js` (29 Dec 2026), the same code; it never starts the route, `close()` says whether the module is to be mounted afresh |
| `frame/lib/exit_guard.js` | frame | `frame/app.js` (`ctx.unsaved`, `ctx.askLeave`, the route; § 3.1) | The guarded exit (SOG-0458): what a module declares as unsaved, the question of the frame before it is unmounted, the address put back when the pilot stays; moved out of `frame/app.js` (29 Dec 2026), the same code; it never starts the route, `ask()` says whether the pilot leaves |
| `frame/lib/frame_menu.js` | frame | `frame/app.js` (the left bar, the tab bar of a phone, the lists under a button; § 3.1) | The menu of the verbs, the tab bar and the lists that open under a button (the second tap on a tab, the application switcher, the list of airlines); moved out of `frame/app.js` (29 Dec 2026), the same code, what the frame knows given at construction (the live values read on use) |
| `frame/lib/overlay.js` | frame | `frame/app.js` (`ctx.overlay`) | The layer of a fixed module (columns of buttons, the full-screen button; INTEGRATION § 9.3), moved out of `frame/app.js` (26 Dec 2026, the size ceiling I65): the same code, what the frame knows (the icon, the translation, its texts, the set of mounted layers, the full-screen switch) given as parameters |
| `frame/lib/form_factor.js` | frame | `frame/app.js` | The form of the window: `f-land` (a phone turned) and `f-desk` (the computer layout) on `<html>`, kept up to date on resize, orientation and pointer change; moved out of `frame/app.js` (26 Dec 2026, the size ceiling I65): the same code, started by `FrameFormFactor.start()` |
| `frame/lib/notes_clear.js` | frame | `frame/app.js` | The notes above the sticky bar of a view (`--f-bar-clear` on `.f-notes`): the measure, followed only while a note is shown; moved out of `frame/app.js` (26 Dec 2026, the size ceiling I65): the same code, what the frame knows (`$`, the queue of waiting notes, `t`) given as parameters |
| `frame/lib/limit_band.js` | frame | `frame/app.js` | The band under the header (the wait for data/ to be put in order, the expired token, the request limit of the repository) and its spoken announcement; moved out of `frame/app.js` (28 Dec 2026, the size ceiling I65): the same code, what the frame knows (`$`, `t`, `T`, `JP`, the token-expiry reader) given as parameters |
| `frame/lib/relay_queue.js` | frame | `frame/app.js` | The queue of the outgoing calls relayed by the launcher (two at once per host, four in all, in order of arrival; a « busy » answer replayed after its `Retry-After`) and the immediate « offline » answer (`offline`, `relayTake`, `busyDelay`, `BUSY_RETRIES`); moved out of `frame/app.js` (28 Dec 2026, the size ceiling I65): the same code, no parameter |
| `frame/lib/sync_ask.js` | frame | `frame/app.js` | The question the launcher asks before sending what deletes (SOG-0347) and « Throw everything away and take the repository again »; moved out of `frame/app.js` (28 Dec 2026, the size ceiling I65): the same code, what the frame knows (`FD`, `notify`, `t`, `T`, `esc`, `modal`, `ask`, `askSections`, `errText`) given as parameters |
| `frame/lib/stale_tag.js` | frame | `frame/app.js` | The header tag « Old version · Reload » (SOG-0168) and its fit to the header; moved out of `frame/app.js` (28 Dec 2026, the size ceiling I65): the same code, what the frame knows (`$`, `t`, `T`, `pageOlder`, the state of the next version) given as parameters |
| `frame/lib/load_failed.js` | frame | `frame/app.js` | The card of a screen that does not load (SOG-0267, SOG-0985: the cause, the diagnostic to copy, « Retry », the retry of its own); moved out of `frame/app.js` (28 Dec 2026, the size ceiling I65): the same code, what the frame knows given as parameters (`launcherHere()` and `reloadApp(cause)` are readers) |
| `frame/lib/publish_files.js` | frame | `frame/app.js` (`ctx.publish`) | The publication of generated files by the device's GitHub access (INTEGRATION § 15.2), moved out of `frame/app.js` (25 Dec 2026, the size ceiling I65): the same code, what the frame knows (the data layer, the data path of a file, the trigram) given as parameters |
| `frame/lib/launcher_note.js` | frame | `frame/app.js` (`sayLauncher`) | The note « the launcher does not answer » and the gestures waiting for the launcher: ONE note (key `launcher-need`) with « Retry »; Retry looks for the launcher again and, found, calls the `retry` of `ctx.needLauncher` (the last) and of every `ctx.sayLauncher('down', { retry })` (each once). Case K2075 |
| `frame/lib/launcher_stop.js` | frame | `frame/app.js` (`ctx.launcherStopping`, `ctx.launcherStopped`) | A stop wanted in this tab (SOG-0984, Settings › Stop the suite): armed BEFORE the order; the launcher that then stops answering is « stopped » in this tab only (no « not answering » note, no status line, no 8 s watch; the sync button, the load-failure card and `ctx.needLauncher` say the suite is stopped); disarmed when the launcher answers, when asked, after 30 s (with a note: « The suite did not stop »), at a reload. Cases K3249–K3252 |
| `frame/lib/relaunch.js` | frame | `frame/app.js` (`relaunch`, `ctx.relaunchWhat`) | What to restart when the launcher no longer answers (SOG-0984): the codes of closed lists that the launcher gives in `GET /__setup/status` (`form`: windows, deb, rpm, macos; `script`: lancer.cmd, lancer.command, lancer.sh) while it answers, kept on the device (`sogFrame:relaunch`); ONE table of fragments and the sentences of the load-failure card and the screen older than the launcher take `{quoi}` from it; nothing read: « the suite ». Cases K3243–K3248 |
| `frame/satview/` (`parent.js`, `view.js`, `view.css`, `protocol.js`) | frame | the screen « Relevés » | the satellite view, § 3.13 |
| `frame/lib/sync_late.js` | frame | the frame | a synchronisation that no longer leaves shows (SOG-0911): `FrameSyncLate.of(j, now)` reads the launcher's `sync-status` (`ahead` + `changedTotal` waiting, `behind` not taken in unless `fetchOk` is false, `lastPush` the last successful send, else `last` when it pushed) into `{ waiting, behind, sendAt, pass, remote, exchange, off, stale, behindStale }` (stale: a remote and past 24 h with something waiting, at once when the exchange is not on); `form(launcher, exchange, late, noDeposit)` is `direct | exchange | off | none | nodeposit` (`noDeposit(status)`: no deposit anywhere, no gesture), the words of the Synchronisation card follow it; `line` is the sentence of the global signal, `row` the line « Repository: last successful send on … · n changes waiting » of the Synchronisation card (« sending is not enabled on this workstation · n changes never sent » without the exchange); one notification per sense and per load, on `FrameData.onStatus`. `FrameData.noteSyncStatus(j)` is fed by `askState` and by the card; `status().late` carries the result; `syncState` lights the signal (state `pending`). A classic script loaded before `app.js` |
| `frame/lib/ask_body.js` | frame | the frame | the body of a question of the frame (`ctx.ask`, the synchronisation question; moved out of `app.js` for the I65 ceiling): `FrameAskBody.paragraphs(text, esc)` (one `<p>` per text; `text` is a text or a list of texts) and `FrameAskBody.sections(o, esc)` (the titled groups `o.sections` and the grey note `o.note`, only escaped texts, never HTML). A classic script loaded before `app.js` (in the offline list of `sw.js`) |
| `frame/lib/page_wait.js` | frame | the frame | the wait of a page that is not kept (SOG-0887): `FramePageWait.reset(view, label, t)` clears the view and poses the page's title at once, then the line « Chargement… » (`LINE`) only if the view still has no module after `DELAY` (300 ms); gone when any other node arrives in the view; **the wait has a bound** (SOG-0892): `reset(view, label, t, giveUp)` calls `giveUp()` after `BOUND` (12 s) if no other node has arrived, and `probe(href)` is the bounded read (4 s) the error card makes of the address; **the screens of the frame wait too** (SOG-0893): `reset(view, 'recette' | 'settings' | 'help' | 'roadmap' | 'signaler', t, giveUp)` takes the title from `TITLES`, the table the screens' own scripts read for their title (`showDoc` and `renderSettings` pose it, in the view or in the overlay over a mounted module). `FramePageWait.blame(href, t)` (SOG-0900): at a load failure only, reads the static imports of the head module again (same site, 3 s at most) and returns the first file that does not answer, answers an error or answers other than a script, for the secondary line (`data-dep`, under the sentence) and the details of the card. A classic script loaded before `app.js` (in the offline list of `sw.js`) |
| `frame/lib/icons.js` | design | frame, any module | the line icon set (V2's 53 icons plus `menu` and `wand-sparkles`), `svg(name)` |
| `frame/lib/markdown.js` | help | the frame's help screen | the Markdown rendering of the help (taken from V2, 23 Oct 2026; since 12 Dec 2026 the V2 help page `apps/aide/aide.html` reads this file, there is no second copy); a classic script loaded with the frame |
| `frame/lib/metar.js` | fuel | fuel | the raw METAR decoder to the JSON form of aviationweather.gov, and the conversion of avwx's METAR / TAF to that form (weather without a launcher); since 29 Dec 2026 also the trend (`trend`: TEMPO, BECMG, NOSIG with FM / TL / AT) and the RVR (`rvr`) of a raw METAR, in THREE states (absent = not read, `[]` = read and none, NOSIG = said), one reader of groups shared by the message and its trends, and `trendOf(x)` / `rvrOf(x)` for an object stored as received |
| `frame/lib/launcher.js` | frame | the frame (Settings, aerodb's `.lnmperf`, the simulator, the local network), any module through `ctx.launcher` | the one client of the launcher's routes: `launcherClient({ root, info })` → `{ request, forModule(decl, { life }) }`; the fixed job protocol; `routeOf`, `dataPathOf` (INTEGRATION § 15.1); bench `frame/lib/test/launcher.html` |
| `frame/lib/weather_store.js` | frame | the frame (`ctx.weather`); fuel and atmosphere through it | the weather layer: one cache by model, cell and UTC day, Open-Meteo only for what is missing, the weighted count and its limits, METAR / TAF, the published world forecast (INTEGRATION § 14); bench `frame/lib/test/weather_store.html` |
| `frame/lib/routing.js` | frame (moved from `modules/maps/lib/` on 28 Oct 2026) | fuel (Auto button), maps | airway path finding on the published base, pure: `airwayGraph`, `shortest`, `leg`, `expand`, `joiningAirway(segments, a, b)` (§ 10.31: the airway joining a and b along its own nodes, levels ignored, with its floor and ceiling — to say why a leg stays direct), `along(segments, name, a, b)` (§ 10.31: a typed « A VOIE B » followed only along the airway's own nodes between A and B, in the given segments of the leg's corridor), `corridor(chain)`, `route(aerodb, a, b, opts)`, `tokensOf` / `textOf`, `nm`, `RoutingError`, `DEFAULTS` (V2's rules: a segment open within 100 ft of its limits, both ways, 8 nearest nodes within 60 NM, direct when the detour is over 40 %; no SID / STAR, no one-way, not across the date line); bench `frame/lib/test/routing.html` |
| `frame/lib/adnames.js` | fuel (30 Oct 2026, from `modules/fuel/adnames.js`) | fuel, maps | the aerodrome name next to its code, pure, one text rule (§ 10.27): `adLabel(rec)` (« Paris-Orly »; the city in brackets when a record carries one the name lacks; '' without a name or when the name is the code), `adTitle(rec, code)` (« LFPO Paris-Orly », the Map's pin and Fuel's side titles), `adLine(rec, code)` (« LFPO — Paris-Orly », the fixed line under Fuel's fields); bench `frame/lib/test/adnames.html` (F71) |
| `frame/lib/route_text.js` | fuel | fuel, maps | the route text, pure: `tokenize`, `provenance(words, prev)` (§ 10.31: which words a previous « Auto » wrote, by longest common subsequence against `route.auto.seq`), `textFromTokens` (normalised "DEP PT1 UN869 PT2/F280 … ARR"), `textFromPoints` (the text rebuilt from edited points, airways kept between two unchanged neighbouring points), `icaoCoord` |
| `frame/lib/route_legend.js` | fuel | fuel, maps | the common legend of the routes (SOG-0134): `NATURES` (awy, dct, fra, sid, star, app, fault: words ×4, stroke `dash`, `tint`), `natureOf(via, layer)`, `viaOf(via, layer)` (what route_alts.json carries), `labelOf`, `legendHtml(lang, ids?, { hint })`; pure; written by Features SOG only, the Map draws with it |
| `frame/lib/ead_reasons.js` | BUGS SOG (SOG-0825; reviewed by the frame) | data (the block of an EAD source, the line under the update button, the plan and the result of the update), fuel | what the page says when the one door to the EAD refuses, and the end of a suspension: `TX` (`why`: `host-refused`, `connection-refused-recently`, `credentials-refused`; `until`: the dated sentence, ×4), `reasonText(code, t)` ('' for a code unknown here), `untilParts(until, lang)` and `suspendedText(until, t, lang)` (`until`: Unix seconds, untrusted: only a finite positive number writes; day and hour of the same instant, UTC with « Z », through `time.js`); pure |
| `frame/lib/chart_notes.js` | Features SOG (SOG-0821; reviewed by the frame) | fuel (the source line of the chosen approach), maps (the arrival line of the aerodrome card) | what the published chart of an approach prints and no datum replaces (AeroDB's `chart_data`, SOG-0818): `TX` (the head « à lire sur la carte publiée : {l} » and a word per fact, ×4), `FACTS` (`radar_condition_printed`, `operating_conditions_printed`, in order), `chartNote(rec, t)` (one segment, the head once then the true facts; '' without one; only `true` says a fact); pure |
| `frame/lib/vlimit.js` | maps (Features SOG, SOG-0785; reviewed by the frame) | maps (with the axis of the route profile, `lib/vertical_profile.js`, also drawn in Missions through `lib/profile_embed.js`), fuel (its reasons, SOG-0779) | the ONE screen writer of a vertical limit: `UNREAD` (« ? », the mark of a level not read, written once: an empty ceiling, an airway's level not read beside a read one, SOG-0815); `joined(lo, up)` (two limits ALREADY written, joined as a pair is: « FL065 → ? »; the separator is written only there, SOG-0815); `limitText(v, upper)` (a limit of the base → « FL100 », « 2000 ft ASFC », « 2000 ft AMSL », « 600 m AMSL », « SFC », « UNL »; an EMPTY limit → « SFC » for a floor and « ? » for a ceiling, `upper === true`: not published is not the surface (SOG-0801, case A424); the reference always written, the published unit kept, no thousands separator; a text not read to its END as it is, 40 signs at most, never with a supposed reference), `pair(lo, up)` (« SFC → 2000 ft ASFC », `up` read as a ceiling, so « SFC → ? »; never the bar « \| »), `boundText({ kind, value }, upper)` (a bound read by the route engine; `kind: ft` written « 11000 ft », without reference: the engine knows none). The screen is corrected, never the base. A classic script without dependency: it sets `window.SogVlimit` (the Map's `LIBS`, its test pages by a tag); an ES module reads it after `import` of the file |
| `frame/lib/geo.js` | maps, atmosphere (its own copy until its next lot) | maps, fuel (`winds.js`), atmosphere | longitudes around the date line, pure: `wrapLon(lon)` ([-180, 180[), `nearLon(lon, ref)` (the copy within 180° of `ref`), `unwrapLons(points)` (a route on continuous longitudes: `{ lat, lon }` or `[lon, lat]`, the same object back for a point already continuous). A module unrolls its route first, wraps what it sends to a service or a cache, compares modulo 360. Bench `frame/lib/test/geo.html`. Contract: INTEGRATION § 12 |
| `frame/lib/sheet.js` | frame | maps, atmosphere (any fixed module) | the three-position sheet under a map (collapsed / default / expanded): `createSheet({ root, panel, head, grip, pos, ignore, labels, locked, onChange, onSettle })` → `{ pos, set(pos, instant), settle(), stop() }`. The header line is the drag handle (pointer capture, live follow by one CSS variable written once per move, a 200 ms glide to the nearest position, flick above 0.8 px/ms to the next one, a tap collapses or restores and never expands; **while the sheet moves a module redraws nothing and `onSettle` is called once, when the size has stopped**: V3 spec § 7.1 rule 19), the keyboard and the ARIA of the grip are done; heights are the frame tokens `--f-sheet-*` read from the root, the look is `.f-sheet*` in `primitives.css`. **Under `html.f-land` (landscape on a phone) the sheet is a column at the right of the map**, as high as the view, two positions (`default` 40 % of the root's width, 280 px at least; `expanded` 60 %; tokens `--f-sheet-side`, `-side-min`, `-side-max`), no collapsed position, a tap toggles the two, a horizontal drag is accepted; `onChange` / `onSettle` give the same names, `frame-orientation` makes it re-place itself. It writes no text (the caller passes `labels`) and keeps no state (the caller keeps the position). Contract: INTEGRATION § 11 |
| `frame/lib/website.js` | website | report, website | the flight's fields for the airline website, the `#defa=` address, the line to copy, the "→ Vol" bookmark (moved from `modules/report/website_handoff.js`) |

### 3.10 Devices of the local network (`tools/device_access.py`, `tools/launch.py`)

A pilot flies on the computer (the launcher, X-Plane) and wants the Pilot application on a tablet or a phone. The
launcher can serve that device over the local network, so the device works as the computer does: the computer's
`data/` (launcher transport), the simulator's position, and the launcher's network relay.

- **Opening**: only on an explicit choice, until the launcher stops.
  - Either `lancer.cmd --lan` (`launch.py --lan`), or the computer's own Settings, through `POST /__setup/lan
    { open: true | false }` (settings context: `lan()`, below).
  - The launcher then also listens on the computer's **private IPv4 address of the default route** (10/8,
    172.16/12, 192.168/16), on the same port. Its other private addresses (VPN, WSL, Hyper-V, Docker) are opened
    only on request (`{ open: true, all: true }`, "Open them too" in Settings); on an access already open this adds
    the addresses and leaves the code as it is: it never issues one, nor reopens a pairing closed by wrong codes (only
    "New code" does, 28 Oct 2026). It never listens on `0.0.0.0`, so
    no public interface is opened, and the port never clashes with 127.0.0.1.
  - The console shows the address of the Pilot application (`http://<ip>:<port>/frame/`) and the pairing code.
- **Every request from the local network**:
  - It must come from a private address (or loopback) and name the exact host (`<ip>:<port>`). A domain name that
    points here ("DNS rebinding") is refused with 403.
  - It must carry the pairing cookie. Without it, a page request gets the pairing page (401), anything else a 401,
    files of `data/` included. Over http outside the computer the browser sends no `Sec-Fetch-Site`, so the strict
    cookie is what keeps other websites out.
  - Then only the Pilot application's launcher routes are open: `GET status, changes, sim/position, lnmperf,
    lnmperf-folder`, and `POST batch, sync, net`. They still need `X-SOG-Setup`. Everything else (keys, clone,
    adopt, imports, maintenance, relax, `/__setup/lan`) answers 403 "reserved to the computer". A `PUT` is never
    open.
- **Pairing** (`/__lan/pair`, a form without script, in the browser's language):
  - The **console code** (8 digits since 30 Oct 2026, one rule for both channels, § 3.12; 6 before) is shown in the
    console and in the computer's Settings, without a trigram, for the local network only. It works **once** and lasts
    **10 minutes**: after a pairing, or past that time, there is no code until the computer asks for a new one
    (`POST /__setup/lan { code: true }`, "New code"). Opening the access issues the first. A code asked for a pilot's
    trigram on Maintenance › « Appareils » works here too.
  - Once the code is right, the device gets a long random token as a cookie (`sog_lan_<port>`, so two launchers on
    one computer keep their devices apart; `HttpOnly`, `SameSite=Strict`, one year), then goes back to the page it
    asked for (a path of this server only).
  - Only the token's SHA-256 is kept, in the one list `tools/.devices.json` (channel `lan`; local, git-ignored), so a device pairs **once**: it stays
    paired when access is closed and reopened, or the launcher restarted, as long as the computer keeps its address.
  - 5 wrong codes from one address: a one-minute wait (429). 30 wrong codes in an hour, all addresses together:
    pairing **closes** (403) until the computer asks for a new code.
  - A device is forgotten on its own ("Forget" next to it), or all those of the local network ("Forget the devices"),
    through the one revocation `POST /__setup/devices/revoke { id | channel: 'lan' }` (§ 3.12). A forgotten device must
    enter a code again.
- **`GET /__setup/lan`** (computer only): `{ on, urls (opened, the main first), available (every private address),
  code, expires (s), closed, devices (count), paired ([{ id, channel, trigram, label, at, last, expires }]: the local
  network's rows of the one list, a short name from the browser, never the hash), host }`.
- **A paired device is a trusted member**, as the computer itself for the Pilot application's data: it reads and
  writes all of `data/` (records, `utilisateurs/`, `airline/settings.json`…) through the batch, and triggers the git
  exchange. Pair only your own devices.
- **Writes** (every page, the computer's included; `frame_batch`, `data_file()` in `tools/launch.py`):
  - A path is taken as it is, never normalised. A path with `\`, `:`, a control character, an empty, `.` or `..`
    component, a component ending with a dot or a space, a Windows device name (`CON`, `NUL`, `COM1`…), a hidden
    component or an excluded folder is refused (400). Then the real path (links, junctions) must stay under `data/`.
  - The first folder of a path must be one of a closed list, spelt exactly (Windows reads `Local` as `local`): `pilot`, `planner`,
    `missions`, `cr`, `airline`, `aircraft`, `registry`, `references`, `proc`, `proc-seen`, `AircraftDB`, `pelicandromes`, `hydro`,
    `helistations`, `scoop`, `utilisateurs`, `disponibilites`, `atc`, `odv`, `config`, `route`, `lab` (`BATCH_ROOTS` in
    `tools/launch.py`), or `sia/base` / `sia/vfr`; a path needs two components at least and none of the form `~<digit>`
    (a Windows short name: `GIT~1` is `.git`). The same rule holds for a deletion. A prefix outside the list is refused (400),
    and the frame files that change under the conflicts as `refused` (a prefix a module declares in `meta.writes` must be in
    the list: a case of the launcher checks that every declared prefix is accepted).
  - Only data files may be written: `.json`, `.yaml`, `.yml`, `.md`, `.txt`, `.csv`, `.geojson`, `.fms`, and `.js` in
    the data format (`tools/data_guard.py`). A page, a vector image or an XML, which the browser would run from the
    same origin as `/__setup/`, is refused. A deletion may name any data file.
  - At most 5,000 changes a batch. A request body from the local network is 16 MB at most (413).
  - The tree of `data/` follows neither links nor junctions. A device of the local network gets the tree computed
    less than 2 s ago again (a batch clears it).
- **Relay** (`POST /__setup/net`, every page): https only, to the application's hosts or the airline's site. The
  address really reached must be public, checked before TLS and at every hop (a name that points to 192.168.x or
  127.0.0.1 is refused, 403). A redirect is followed only to such a host over https, and the IVAO key never follows
  to another host; otherwise the redirect is given back to the page as it is.
  **Size** (SOG-0381): a relayed answer is never given back cut. Up to 8 MiB it passes as it is; from 8 MiB to the hard cap of
  12 MiB it is given back whole with `X-SOG-Big: 1`; past the cap the relay answers **413**, `X-SOG-Reason: toobig`,
  `X-SOG-Cap: 12582912` (the cap in bytes: the page says the figure of the launcher) and **no body**, never `X-SOG-Offline`.
  The cap is counted twice, on the bytes read and on the bytes after decompression: the launcher asks for gzip (alone: no field
  of the page sets it), decompresses by pieces under the same cap, and refuses with 502 `X-SOG-Reason: encoding` any other
  encoding, an unfinished stream, bytes after its end or a second member. The size of each answer (host, status, bytes read,
  bytes decompressed, duration; never the address) goes to the launcher's console. The error path follows the same cap and decompression, but an error answer keeps its real status (`X-SOG-Reason: http-<code>`, empty body when its body is too big or badly encoded): 413 and 502 are for the answers that had to succeed.
- **`GET /__setup/status`** is the detection only, the same shape everywhere (29 Oct 2026): `{ server, data, dataGit, host
  (the computer's name), lan (the request came from the local network), lnm (Little Navmap database kinds; [] for a paired
  device) }`. `FrameData.launcher.detect()` returns it. The workstation's own settings (installation path, git, the data
  repository's address, Git LFS, the policy, the relaxed navigation) are **`GET /__setup/workstation`**, refused to a paired
  device; the V2 pages read it (first launch, Settings › Installation and Maintenance, the page frame, the signed
  registry).
- **The page on the device** is not a secure context (http, not localhost), so:
  - there is **no service worker**, so no offline use. The application works without it, and the Diagnostic says so
    (`page: { secure, offline, launcher }`);
  - there is no `crypto.subtle`, so the data layer computes git blob hashes with its own SHA-1;
  - the device's GPS is not offered: the badge says why. The simulator's position comes from the computer;
  - the clipboard (`navigator.clipboard`) is missing, so modules' "Copy" buttons must cope with its absence.
- **Header badge**: "Launcher on <computer>" while the page comes from another device of the local network (muted,
  truncated when narrow). Its tooltip says the data, simulator and relay are the computer's, and that offline use
  is not available.
- **Settings context** (computer only; `null` on a paired device): `lan()` returns `{ state(), open(), close(),
  newCode(), forget(id?) }`, each resolving to the `GET /__setup/lan` state (`forget` revokes through `devices/revoke`).
  The card "Computer access" (code, addresses, QR code through `SogQR`, open / close, the local network's devices with
  their trigram or « code de console », forget) belongs to `frame/settings/`; every device of both channels is on
  Maintenance › « Appareils » (§ 3.12).

### 3.11 The airline's relay (`tools/device_access.py`, `tools/launch.py --relay`; lot R1a, 29 Oct 2026)

The launcher can serve the Pilot application to the pilots' devices through the airline's relay: on the NAS (Container
Manager), behind its reverse proxy (https, Let's Encrypt), the launcher listening on 127.0.0.1 only (`launch.py --relay
<public host> [--relay-port <port>]`). **Coded and tested on the workstation only: no exposure before the full security review and the user's
explicit go** (R3).

- **The relay has its own port**: `--relay` opens a second listener on 127.0.0.1 (`--relay-port`, by default the
  interface's port + 1; the launcher refuses to start when it equals the interface's port, is out of range or is busy);
  every request that arrives there is the relay's, whatever its `Host` and headers, and the
  workstation's interface stays alone on its own port. **The proxy targets the relay port and keeps the `Host`
  header.** A relay request must say `X-Forwarded-Proto: https`; the client's address is the last of `X-Forwarded-For`, read from 127.0.0.1 only: **the
  proxy must append the client's address to `X-Forwarded-For` or overwrite the header** (the NAS's reverse proxy and
  nginx's `$proxy_add_x_forwarded_for` append), so that an address forged by the client at its head is never the one
  read (without the header, all clients share the proxy's address, and the attempt limits with it).
- The relay and the local network never go together: `--relay` with `--lan` stops the launcher at start, and the
  workstation cannot open the local network while relaying (409). The pairing page is never framed (`X-Frame-Options:
  DENY`, CSP `default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'`), without
  script.
- A device pairs once with an 8-digit code the administrator asks for, on the workstation, for the pilot's trigram
  (one use, 10 minutes): Maintenance › « Appareils » (`#devices`; the old `#relay-devices` leads there). It gets a long token (cookie
  `sog_relay`, HttpOnly, Secure, SameSite=Lax so that a pilot following a link arrives paired; one year), of which only
  the hash is kept (`tools/.devices.json`, channel `relay`), with the trigram; revocable by device or by pilot. The code is accepted from
  the pairing page only (`Sec-Fetch-Site: same-origin`, or `Origin` the public host): another site cannot pair the
  pilot's browser with its own code. 5 wrong codes from an address: one minute (attempts older than an hour forgotten);
  30 in an hour: pairing closed until the next code. The return after pairing is a path of this server (no `//`, `\`,
  space or control character, no `/__`).
- One identity (refactor R-C1, 30 Oct 2026): `tools/launch.py`'s `Relay` holds the public host, the port and the server
  that listens there, set together by `RELAY.start()` before any listening; a request is the relay's when it came by
  that server (`_relay()`), never from its `Host`. Belt and braces (`_proxy_belt()`): in relay mode, a request on the interface's port from 127.0.0.1 that carries a proxy header
  (`X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host`, `Forwarded`, `X-Real-IP`) is refused (403), never taken
  for the workstation's (a proxy aimed at the wrong port). At start, the launcher asks
  `https://<public host>/__relay/whoami` through the proxy and says in its console whether it came back by the relay
  port.
- A paired device reaches the pages and the data files, and only the `/__setup/` routes declared `relay=True` (status,
  changes, batch, sync, net), with GET / HEAD / POST; everything else is « réservé au poste ». The author of a batch or a
  sync is the device's trigram, never the page's; `net` stays on its whitelist (SimBrief, IVAO, VATSIM, METAR,
  Open-Meteo), without the airline's site (no host chosen by the page). A failed synchronisation gives the device a
  generic message (the detail in the console).
- **IVAO's OpenID through the relay** (R1b): a pilot links a device to their IVAO account from Settings › « Compte
  IVAO » (any level when asked by `#settings?card=ivao`, from level 2 otherwise; a launcher is needed, the relay or the
  workstation). The launcher keeps the application's secret (`secrets/ivao_oauth.json`: `clientId`, `clientSecret`,
  optional `discovery`; never shown, never logged) and runs the code flow with PKCE S256 and `client_secret_basic`, the
  endpoints taken from IVAO's discovery document (https only, no redirect followed). `POST /__setup/ivao/oauth/start`
  gives the authorisation address with a random state bound to the device and to the callback (10 minutes, used once);
  IVAO comes back to `/__relay/ivao/callback`, which exchanges the code and sends the device to
  `/frame/index.html#ivao-return?…` (`Referrer-Policy: no-referrer`); the frame keeps the tokens with the device keys
  (`device/keys.json`, never in a backup) and replaces the address at once, on start or on the same document.
  Nothing renews them yet: the renewal (`ivao/oauth/refresh`, the secret staying on the relay) comes back with the
  reader of IVAO's tracker that needs it (removed with `ctx.ivao.token()`, R-C3). « Délier » asks
  `POST /__setup/ivao/oauth/revoke` to revoke the token at IVAO (the discovery's `revocation_endpoint`, https,
  client authenticated) before erasing it, and tells the pilot to withdraw the access in their IVAO account when there is
  no revocation or it fails. Three sign-ins in progress per device at most (100 in all). On the workstation without
  relay, IVAO comes back to `http://127.0.0.1:<port>/__relay/ivao/callback` (to declare in the airline's IVAO
  application). The return is **one declared route** of the launcher's table (`GET /__relay/ivao/callback`, public
  `lan`, relay; refused to a device of the local network, which never has a sign-in in progress), and that navigation
  from IVAO's site passes the origin check by one narrow guard (`_ivao_return`): through the relay, this exact path in
  GET (the device's gate has checked its pairing; the state is checked at the return); on the workstation, this exact
  path, GET, `Sec-Fetch-Dest: document` and `Sec-Fetch-Mode: navigate`, a local host and a state of the workstation in
  progress; nothing else opened (refactor R-C3, 30 Oct 2026: before, three places — the relay's gate, this guard and a
  special case of `do_GET`). The launcher's calls that must never follow a redirect (IVAO's OpenID, GitLab's API with the
  administrator's token, the relay's start check) share one opener, `NO_REDIRECT_OPEN`, the service named in the
  console by each call. `ctx.ivao` gives the screens `status()`, `connect()` and `disconnect()`.
  The callback is a GET that changes a state: under `SameSite=Lax` IVAO's redirect carries the device's cookie (with
  `Strict` it would not, and the callback would be refused), and a callback forged by another site fails, its state
  being bound to another device or to none.
- To come: the invitations by link (R2), the deployment and the security review (R3). Debt: one day, bound a device's
  writes to its pilot's prefixes (`pilot/<TRI>/`, their reports, their availabilities).

### 3.12 One pairing, one list for both channels (refactor R-C2, 30 Oct 2026)

The local network (§ 3.10) and the relay (§ 3.11) pair devices the same way, in one module (`tools/device_access.py`,
which replaced `lan_access.py` and `relay_access.py`):

- **One list**, `tools/.devices.json` (`{ schema: 1, devices: [{ id, hash, channel: 'lan' | 'relay', trigram, label, at,
  last, expires }] }`, local, git-ignored). At its first reading the two old files (`.lan.json`, `.relay.json`) are taken
  up — a paired device stays paired, a local network device keeps its id (the start of its hash), without trigram — then
  removed. A token opens **its own channel only**: a local network cookie is worth nothing on the relay, and back.
- **One code**: 8 digits, one use, 10 minutes. Asked on Maintenance › « Appareils » for a pilot's trigram (required), it
  works on **both** channels, and the device's row notes the channel it came by. The console code of the local network
  (§ 3.10) has no trigram and works on the local network only; its row says « code de console », and « Nommer » sets a
  trigram on it afterwards (`POST /__setup/devices/name { id, trigram }`, a row without trigram only). The relay never
  pairs without a trigram (it signs the device's writes with it).
- **The same limits**: 5 wrong codes from an address, a minute; 30 in an hour **on a channel**, all addresses, pairing
  closed on that channel until the next code asked on the computer for it — one bucket per channel, so that someone in
  front of the relay cannot close the local network (security review of R-C2). A new code reopens its channels but never
  lifts an address's wait. An expired device (one year) is removed from the list at the reading, never shown.
- **One revocation**: `POST /__setup/devices/revoke { id | trigram | channel | all: true }` → `{ ok, removed }`.
- **Routes** (computer only): `GET /__setup/devices` → `{ devices: [{ id, channel, trigram, label, at, last, expires }]
  (never a hash), pending: [{ trigram, channels, expires_in }] (never a code), lan: <GET /__setup/lan>, relay: { on, host }
  }`; `POST /__setup/devices { trigram }` → `{ ok, code, trigram, expires_in }`; `/revoke`; `/name`. `/__setup/lan` keeps
  opening and closing the local network and its console code; the cookies stay one per channel (`sog_lan_<port>` Strict,
  `sog_relay` Secure Lax).
- **Screens**: one, Maintenance › « Appareils » (`#devices`, `frame/settings/devices.js`): both channels' state, the
  list (device, channel, trigram or « code de console » with « Nommer », paired on, last use, expiry, Revoke), « Revoke
  all their devices » per pilot, « Demander un code » for a trigram. The Pilot's card « Accès du poste » shows the local
  network's view only (open / close, its code, its devices, forget). The old addresses lead there (`#relay-devices` →
  `#devices`, replaced in the history).
- The only behaviour change: the local network's code went from 6 to 8 digits (one rule, one length).

### 3.13 Satellite view (`frame/satview/`, `tools/satview_page.py`; 14 Dec 2026)

World_Imagery tiles under marks the user moves (pélicandromes, hydrosurfaces, scooping axes, a chart sheet laid on the imagery). The imagery comes from a third
host: it is shown in a **document of its own**, never in the page of the suite, whose policy does not change.

- **The document** is assembled when asked from a closed list of files of the repository (style sheets, MapLibre, `protocol.js`, `view.js`; line ends LF; a source that
  could close its element is refused) and served at `/__setup/satview` by the launcher, to this workstation only (never a device of the local network, never the relay).
  Its policy, in its header: `sandbox allow-scripts; default-src 'none'; script-src` one SHA-256 per script (neither `'self'` nor `'unsafe-inline'`);
  `style-src 'unsafe-inline'; connect-src` and `img-src` the World_Imagery path (`img-src` also `data: blob:`); `worker-src blob:; base-uri 'none';
  form-action 'none'; frame-ancestors 'self'`; `Referrer-Policy: no-referrer`; `no-store`.
  Inline scripts, because a sandboxed frame cannot load a script of the suite: its requests are cross-site and `Cross-Origin-Resource-Policy: same-origin` refuses them
  (measured). No exception was made to either.
- **The frame** is `sandbox="allow-scripts"`, never `allow-same-origin`: opaque origin, no storage, no access to the page or to the launcher.
- **One port**, given at the first load only and accepted from the parent only; a second load removes the frame.
- **Messages**, a closed list rebuilt field by field on both sides (`protocol.js`: an unknown type, an extra key, a number out of bounds or an unknown id gives nothing).
  To the view: `theme`, `view`, `items` (marks and axes, bounded), `sheet` (an `ImageBitmap` of side ≤ 8192 and four corners), `opacity`. From the view:
  `ready`, `marker`, `axis`, `sheet`, `tiles-failed`; only ids the suite sent as movable. Nothing is written without a button of the screen.
- **In a screen**: `mount(host, { title, night, on })` of `frame/satview/parent.js`; texts, buttons and writes are the screen's. `zoom` is MapLibre's.
- **MapLibre in an opaque origin** drops the messages of its worker (the page says the origin of its address, the worker « null »): `view.js` wraps `Worker` before any
  map is made, here only; without it no GeoJSON ever shows, with no error (case A608 keeps it through an upgrade of MapLibre).
- No glyph nor sprite address is allowed: labels are DOM text. A sheet is laid with a canvas source (no `blob:` in `connect-src`).
- **In the launcher**: `GET /__setup/satview` (`public='poste'`: the gates of the local network and of the relay refuse it; loopback, the launcher's own Host, a page of the
  suite, no parameter). The host is listed for that address in `tools/csp_policy.py` `PAGES`, so Settings shows it; the other documents keep the policy of the suite.
- **To come**: « Ajuster la planche » (the screen « Planches » writes it; `view.js` moves one corner alone until then).

### 3.14 A page does not jump (the ergonomist, 18 Dec 2026, relayed as « P1, le saut de mise en page »)

**Rule, for every module:** nothing already shown moves without a gesture of the pilot.

- At the first drawing a page knows its **structure**: which blocks exist, read from the kept flight or the kept state of the
  module. Only the **values** arrive late, and they fill **in place**: a block is drawn with its place held (its final size, or
  the size of its placeholder), never created above or between blocks the pilot already sees.
- A block that is not known to exist at the first drawing is added **below** what is shown, or in a place that was held for it;
  never above what the pilot is reading or touching.
- A late arrival that changes the height of a block (a line that appears, a text that wraps) does not push the controls the
  pilot has under the finger: the module holds the height (`min-height`) or writes the late text where a line was already
  reserved.
- What the pilot does (opens a fold, taps a step, adds a line) may move the page: that is the gesture.

How a module follows it is written in its own SPEC. The floating notes of the frame (`AppFramework.notify`) are the frame's own
case: how a new note enters today and what it moves is in `frame/DECISIONS.md` (18 Dec 2026).

### 3.x The size of a file of code: lines of code, a ceiling per file (case I65)

**The rule.** A file of V3 code (`frame/`, `modules/`, `tools/`: `.js` and `.py`; not the text tables `texts.js`, the generated bundles, `test/`, `maquette/`) is
measured in **lines of code**: a line that holds at least one character that is neither blank nor comment (a Python docstring is a comment; a line of a template
literal is code). The thresholds are the same as before: the five files over 3 000 lines of code have a ceiling of their own, recorded in
`tests/v3/cases/repo.py` (`CODE_CEILING`, counted on 20 Dec 2026) that only goes down; the 17 files between 1 500 and 3 000 (`CODE_BIG_OLD`) may not pass 3 000; no
other file passes 1 500.

**Why.** The user, 20 Dec 2026: a limit in lines is a bad limit; clear code is aired code, not dense code in few lines; the code must be readable by a human
(« beautifier, pas obfuscifier »). Counting every line pushed to squeeze: blank lines between functions and comments that say why were the first to go. Counting
code only makes airing and explaining free, and squeezing gains nothing. The ceiling says « this file does too many things », not « too many lines ».

**How a file gets back under its ceiling.** By taking a **named block** out of it — one responsibility, with its name, in a neighbouring file — in a commit of its
own that moves and changes no behaviour (readable as a move, the cases green before and after; Security reads it when `tools/` or the launcher is touched). Never by
packing the code or the comments. The file must win room, not end at ceiling − 1. A ceiling is lowered in the same commit as its file (more than 100 lines of code
above the file is red) and never raised.

## 4. To come in the frame

Usage levels, a language choice, designs taken from V2, the backend transports.

**Debts, dated**:
- 28 Oct 2026: the frame still reads flightlog's `pending.json` (schema 2) until flightlog publishes its
  `status.json` (INTEGRATION § 10.0).
- 28 Oct 2026: fuel's own request for the winds aloft (`aloftFetch`, `cache/fuel/aloft.json`) and Atmosphere's store
  (`modules/atmosphere/weather_store.js`) stay until their readers' lots move them onto `ctx.weather` (INTEGRATION § 14);
  their calls are not in the weather line's count until then.
