# V3 frame — how a module plugs in

This guide is for the agent or developer of a V3 module. It says what the frame gives a module and the rules a module
follows. The frame itself is described in [SPEC.md](SPEC.md). Start from the example module, `modules/hello/module.js`
(not in the application's menu: set `localStorage['sogFrame:dev'] = '1'` on a development workstation to open it).

## 1. The rule

A module never reaches the frame, the network, the browser storage or another module directly. Everything it needs
comes through the **adapter** it receives when it is mounted. If it needs more, its agent asks the frame agent, who
extends the adapter and this guide in the same commit.

## 2. The module file

A module is one folder, `modules/<id>/`, whose entry is `module.js`, an ES module, and whose `meta` is its own file, `meta.js` (SOG-0728):

```js
// modules/availability/meta.js — literals and PURE functions only: no import, no access to window, document, storage or network
export const meta = {
  id: 'availability', apps: ['pilot'], level: 1,
  reads: ['disponibilites/', 'utilisateurs/'],
  writes: [{ prefix: 'disponibilites/', merge: 'record' }, { prefix: 'cache/availability/', policy: 'cache' }],
  files: ['meta.js', 'timeline.js', 'texts.js']
};
// modules/availability/module.js
import { meta } from './meta.js';
export { meta };
export async function mount(el, ctx) { /* draw into el with ctx */ }
export function unmount() { /* stop watchers, timers */ }
```

The frame never mounts two modules in the view; a navigation that arrives during a mount cancels it: `unmount()` is called
on a module whose `mount()` may still be awaiting, and what that `mount()` does after its awaits is not shown (the last address wins).
A module is mounted only after `MOUNT_SETTLE_MS` (one frame, 16 ms) without another change of address (SOG-0874, case A473): the changes of address of one display cycle are grouped, so a redirection made by code (a deep link that sends the user elsewhere at once) mounts one page, the last, not two. The touch shows the frame's screen at once (tab, title, fixed view); the first load of the page does not wait. A burst of human clicks (200–400 ms apart) is not grouped: it is won by modules that read `ctx.signal` and stop (SOG-0874 cause 4). A module must still stand an `unmount()` during its `mount()`.

- The frame loads it on demand and gives it `ctx` (frame/SPEC.md § 3.2): `data`, `aerodb`, `t`, `lang`, `notify`,
  `ask`, `askText`, `net`, `weather` (§ 14), `identity`, `level`, `helpAnchor`; a fixed module (§ 9.2) also gets `overlay`
  (§ 9.3).
- Its verb in the application's rail (and in its group's popover, § 9.1) is set in `frame/app.js` (`APPS.<application>.modules`,
  `APP` being the application of the page, `?app=`; frame SPEC § 3.1): one short verb, seven
  modules at most. Its place in the phone's bottom bar is set in `APP.tabs` (§ 9); a module never writes either.
- `meta.help` (true by default): the frame draws the folded "How to use" panel at the top of the module as soon as
  the module's chapter (`modules/<id>/help/<lang>.md`) is in the application's manual; `false` hides it. The card has a
  ✕ ("Hide", 44 px): once dismissed it stays hidden on the device, per module (`device/help.json`, `hidden`), and the
  module's help chapter offers "Show the first steps again". A module draws nothing for it. Writing the chapter:
  `frame/help/INTEGRATION.md`.
- `meta.title` (a row `[fr, en, de, es]`, absent by default; V3_SPECIFICATION § 7.1 rule 16): the title of a **non-fixed**
  module. On a phone (760 px and under) the header carries it in place of the application's name (`#fName`), and the page loses
  its big title row: the frame puts `html.f-titled`, which clips the module's `h1` to 1 px (it stays in the tree for screen
  readers; above 760 px nothing changes and the `h1` is shown). Draw your `h1` from the same row (`ctx.t(meta.title)`), never
  a second copy of the text. A fixed module, the frame's screens (Settings, help) and a module with no `meta.title` keep the
  application's name. Never draw a title row of your own in the page.
- `ctx.helpAnchor(anchor)` (an anchor id, a function that returns one, or `null`): the paragraph of **your chapter** that
  describes the screen or the step shown now. The "?" of the header opens `#help?m=<id>&a=<anchor>`: the manual scrolls to
  that paragraph and highlights it for 1.5 s (once, class `f-hl`); an anchor the chapter lacks falls back on the start of the
  chapter. Pass a function when the answer changes while the module lives (the step, the view), it is called when "?" is
  pressed; call it once at `mount()`. The anchors are `<a id="<module>-…"></a>` at the start of a paragraph or in a title
  of `modules/<id>/help/<lang>.md`, the same in the four languages, prefixed by the module id (`frame/help/INTEGRATION.md`
  § 1; `build_help.py` checks both and that the anchors you cite exist). Never reach the help any other way.
- `meta.fixed` (`true`, absent by default): the fixed, full-height view (§ 9).
- `meta.level` (1 to 3, 1 by default): the menu lists the module only when the device's usage level, chosen in
  Settings, is at least this one (1 discovery, 2 everyday, 3 full); a hidden module stays reachable by `#id`.
- Texts are rows `[fr, en, de, es]` passed to `ctx.t`, French first, every text translated (tooltips, statuses and
  composed sentences included). **No « (s) » on screen**: write the agreement mark after the word, the number before it
  (`'{n} conflit(s)'`) and pass the number (`ctx.t(row, { n })`): `ctx.t` resolves `(s) (x) (es) (en) (n) (e)` by `frame/lib/plural.js` (fr: 0 and 1 singular;
  en, de, es: only 1). Without a number in the variables the text is left as it is.
- No global style sheet: use the frame's tokens and classes (§ 3.2 of the SPEC).
- The frame reads `meta.js` on every page (the level, the fixed view, the title, the merge rules of `writes`, the offline files, `titleOf`) and imports `module.js` only when the module is OPENED (SOG-0728 T2). So a `meta.js` that cannot be read leaves its module at level 1, and the opening of a module whose `meta.js` failed to load fails with it until the page is reloaded: the frame knows it (`metaFailed`) and its card of failure offers « Recharger la page » (SOG-0732) in place of the replay.
- `meta.js` is the module's one source for everything below (`id`, `level`, `fixed`, `title`, `files`, `lazy`, `reads`, `writes`, `launcher`, `net`, `help`, `titleOf`): the frame reads it without opening the module, so it holds literals and PURE functions only (no import, no `window`, `document`, storage or network). A text the module also draws (its title) is written in `meta.js` and taken from there by `texts.js`, never the other way round. `meta.js` is the first entry of `files`.
- `files`: every other file the module imports (scripts, data, images), as paths relative to `module.js` — the whole chain:
  a `frame/lib/` file imported by one of the module's own files counts too (noreg I26 checks it statically, with `lazy`). The frame
  keeps them offline from the first visit, before the module is ever opened. A file left out is kept only once it has
  been loaded, so declare them all; `[]` when there is none.
- `lazy`: heavy files (a map library) that must not be preloaded: kept at their first use only.
- `jobFail`: `{ 'set/verb': [fr, en, de, es] }`, or `{ 'set/verb': { '': [...], cause: [...] } }` chosen by `result.cause` — the sentence of a job that FAILED (`error`, or `done` with `result.ok: false`). The FRAME says it, once, in red, on any page; without it, « {job}: failed. Please report it. ». Whole sentences, never an exception text. Only for the verbs of the frame's closed list (`FAIL_SAID`, `frame/lib/jobs_pill.js`; today `base/charts-build`): a module listed there no longer notifies the end of that job; it still says the refusal of its own gesture.
  The cause is `result.cause`, else `result.reason`; a row of the table may carry `{n}` (the number `result.limit` of the launcher, an integer; without a readable number the `''` row is said instead, never « {n} »). The cause `aside-full` (the readings file of this workstation refused `{n}` times in a row) adds a « Report » action to the red note (it opens the report screen); no other cause has an action.
- `jobNote`: `{ 'set/verb': { aside: [fr, en, de, es] } }` — the SUCCESS note said when a job ends `done` with `result.aside`, a list of closed names (`pages`, `local-sources`: the files of the workstation that the launcher kept aside; a name outside that list says nothing): ONCE per job, in green, the module's sentence, never a path or a file name. Same closed list of verbs as `jobFail`.
- `net`: only when a library you use calls a public host by itself (map tiles): list the hosts (`host` or
  `host/path`), https only. Your own calls still go through `ctx.net`. The page's security policy lets these hosts
  in; any other direct call is blocked.
- `launcher`: `{ routes, read }`, the launcher's routes and the prefixes of `data/` the module may use (§ 15.1).
- `publish`: the prefixes of the data repository the module may publish generated files to (§ 15.2).

## 3. Declaring what the module reads and writes

`meta.reads` and `meta.writes` become the module's data adapter (the frame calls
`FrameData.adapter({ id, reads, writes })` for it).

- **`reads`**: path prefixes in the data repository. Give a policy only when it is not `document`:
  `{ prefix: 'sia/base/', policy: 'reference' }` for large read-only files. Read-only services such as aerodb declare
  their own prefixes; a module asks them, never their files.
- **`writes`**: the prefixes the module may write, each with the merge rule for files changed on two devices at once:
  - `record`: one record per file, the newest `updated_at` wins;
  - `journal`: append-only `{ entries }`;
  - `keyed:assignments:mission+pilot`: a list merged record by record;
  - or a function.
  The rule is known from the start of the page for EVERY module, mounted or not (SOG-0443: the frame reads each module's `meta.writes` at start and registers the rules — not the reads — before the first synchronisation), so a pending write sent after a reload without the module is still merged by its rule; the longest prefix wins and an exact path is a prefix (`missions/affectations.json` beside `missions/`).
- **A pattern for one file** (24 Dec 2026, asked by the security session: least privilege, a file and not a whole folder): a declared prefix, in `reads`, `writes` or a rule, may carry a star, which stands for ONE path segment (never empty, never `.` or `..`, never a slash). A pattern that ends with a slash covers what is below; any other pattern names one whole path: `{ prefix: 'airline/*/settings.json', merge: 'record' }` is `airline/<code>/settings.json` and nothing else (not `airline/<code>/other.json`, not `airline/<code>/sub/settings.json`, not `airline/settings.json`). Only the star is special.
- **The write guard is stricter than the read** (24 Dec 2026, found by the Features agent, K2995): in `writes`, a prefix that ends with a slash is a folder; a prefix WITHOUT a final slash is that one path and nothing longer (`airline/settings.json` does not let `airline/settings.json.bak` through). Reads, merge rules and the cache policy keep the looser prefix reading.
- A write outside these prefixes throws an error. That is on purpose: it is the module's contract.
- **Shared prefix**: several modules may declare the same prefix and all write there (`pilot/<trigram>/…`, shared by
  fuel and maps). Agree on the merge rule in both integration guides: the first declaration's rule applies.
- **`policy: 'cache'`**: files of this device only, never synchronised (last OFP, device settings). Use it instead of
  any IndexedDB or localStorage of your own.
- **Dates**: a record carries `updated_at` (ISO date), which decides a conflict; `updatedAt` is read when `updated_at`
  is missing (V2 files). Dates are compared **as instants** (`Date.parse`), never as text (`…50Z`, `…50.400Z` and
  `…+02:00` are all valid and sort wrongly as strings); `FrameData.isNewer(a, b)` is the one rule (a is strictly later than
  b; equal instants: not newer, the local record wins). A record without a readable date counts as the oldest.
- **What counts as a conflict** (6 Nov 2026, SOG-0043): two versions that say the same thing once parsed, `updated_at` /
  `updatedAt` aside (key order, layout), are **no conflict**: nothing counted, nothing kept. For a `record` file with a known base
  (the version of the last pass), the merge is **by top-level key**: a key changed on one side only is taken from that side; a
  conflict is counted (once per file) only when the same key changed on both sides to two values; the newest wins that key, the
  loser is kept whole in the conflicts with `keys` naming the keys in dispute. `pilot/<tri>/current_flight.json` is the exception:
  its plan and derived sections depend on the route, so it stays a whole file (the newest wins, the loser kept).

## 4. Reading

- **The repository's provider and the page's policy** (31 Oct 2026): a device without launcher calls the repository's API
  from the page, so its host must be in the page's `connect-src` (`tools/csp_policy.py` `CONNECT`, set as a meta tag by
  `tools/build_pages.py`): api.github.com, gitlab.com and framagit.org — the hosts of `SogConfig.PROVIDER_TABLE`, one list
  cited on both sides. A self-hosted GitLab stays blocked there (a second barrier, wanted): the call never leaves, and the
  Status block says « this device cannot contact <host>: host not allowed by the page (CSP) ».
- `await data.get(path)` gives the value at once, from the device: parsed JSON, text, or null.
- `await data.read(path, { wait: true })` waits for the network only the first time a file is needed. Use it on a
  screen that cannot be shown without the file; otherwise call `get` and let `watch` bring the value.
- **A file read is shared, patient and in order** (14 Nov 2026, SOG-0349: the map around the flight ended with 0 data on gitlab.com). **One network read per path**: every asker is on the same promise. A request limit of the host (HTTP 429) **never turns a read into « absent »**: the frame waits (the band « GitLab limite les requêtes : reprise dans n s » says so) and retries by itself, however long it lasts. The file arrives later, is kept by its fingerprint and `watch` says so: **a module that stops waiting (its own bound) removes nothing and restarts nothing** — `data.abandon(path)` only says « I no longer wait »; a request nobody waits for that has not left yet may leave the queue. **The contract for a module that cannot block**: `await data.read(path, { policy: 'reference', wait: true, detail: true })` gives, besides the value or `null` (the file is absent), **`{ unreadable: true, why: 'limit' | 'queued' | 'offline' | 'toobig' | 'error', retryIn? }` (`toobig`: the file is over the cap of a read — 32 MiB for the whole frame, a module may only lower it with `max` — refused, never « absent »)** after 1.5 s when the read is held (« unreadable, retry in n s » ≠ absent): show what you have, say it, and repaint on `watch` — the frame does the retry, never the module. Without `detail`, `read` is unchanged (it waits; `null` is an absent file or a failed read). `data.readState(path)` (sync) tells a read in flight: `null` or `{ state: 'queued' | 'reading' | 'limit', retryIn? }`. **Order**: the requests wait in a queue by priority — the head and the commits first, then the files asked for (**the last asked first**: what the user looks at now), then the background tree of the repository — at 80 requests a minute at most.
- `await data.list(prefix)` gives the paths. **null** means "not known yet" (first launch offline), which is not the
  same as "empty". It reads keys only (29 Oct 2026: a key range on the prefix, an index of the copies' policies), never
  the files' texts: cheap, whatever the size of the cache.
- **A `reference` file is parsed once per revision** (29 Oct 2026): `get` / `read` of the aeronautical base, procedures or
  types give **the same value to every reader** until its revision changes, **deep-frozen** (a `sort()` or an added field
  throws a `TypeError`: copy before changing anything, `structuredClone(value)` or `[...list]`). A `reference` copy
  without a revision (a base seeded without a tree: the noreg's trial base, a restored backup) is deep-frozen too, at
  each read (30 Oct 2026): a module that writes on a record fails in the noreg, never only on a device. A `reference` file the repository does not have is not asked again for 30 s (`read` gives null at once; a
  change announced by `watch` lifts it). Documents and the device's cache are parsed at each read, as before.
- `await data.cached(prefix)` tells what is on the device, with no network: `[{ path, rev, bytes, at, policy }]`.
- `await data.heldPaths(prefix)` (30 Dec 2026, SOG-0992) tells which paths THIS device holds under a prefix — the keys of the cache plus the queued writes (a queued deletion removes the path) — with no network and no text read (cheap on a phone, unlike `cached`, which reads every text). `list` is the TREE of the repository: it also names files the device does not hold (the pass downloads only the prefixes that a mounted module declares in `reads`; a file too big, or in a prefix nobody declared, stays in the tree only). To show something only from what is already here and never make a read descend: `heldPaths(prefix)`, then `data.read(path, { cached: true })` for each (the held copy, a queued write included, even older than the tree; null for what is not held; never a repository access).
- `await data.holdsAll(prefix)` (30 Dec 2026, the ergonomist, Fuel/Fleet/My flights) answers yes or no: does this device hold EVERY document of the folder, at the revision of the repository tree? The ONE function of the frame for « show a state only from complete and current copies » — not three lines copied in each module. Nothing downloaded and no text parsed: the kept tree (that of `list`, its head checked in the background once per page load), the revisions of the copies and the queue. The revisions are read from the store by a cursor bounded to the folder, ONCE per page load (the engine reads the records of the folder; only path → revision stays, in memory), then forgotten at any write of a path under the folder (the same choke point as the kept copy of a document, other tabs included); no index and no schema change, so an older page still opens the local database. NO when no tree was ever read, when a file of the tree is not held (a reference not read, a file too big, a prefix nobody declared) or when a copy has another revision than the tree (older); a queued write counts as held, a queued deletion is no longer asked for; a folder with nothing in the tree: yes. « Held » is therefore « held at the tree revision »; the tree itself is the one of the last pass (a repository that moved since is seen at the next pass). `heldPaths`, `holdsAll` and `read(…, { cached: true })` take a LITERAL folder prefix (no `*` pattern). A module that only shows what is already held declares NO `reads` for that folder: `reads` is what the pass downloads, and these three never make anything descend (declaring `cr/` would make the next pass bring every report); the adapter guards writes, not reads, so the undeclared held-only read is the rule, not a gap.
- `await data.heldDocs(prefix)` (30 Dec 2026, the ergonomist: Fuel, Fleet, My flights read the same reports) is `holdsAll` + the values IN ONE PASS: null when `holdsAll` would say no, otherwise the Map path → parsed value of every held document under the prefix (a queued write is the held version, a new file included; a queued deletion removes the path) — what `read(…, { cached: true })` gives for each, without the n accesses. At 4× phone CPU on 400 invented reports: 39 to 68 ms for the pass against about 200 ms for 400 reads. The frame keeps only path → revision; the Map and the records are the caller's for the time of the call (two calls give two Maps). Cold, ONE pass answers « held? » and the values; warm and incomplete: null without reading. A screen that shows a state calls it after its first paint, and never declares `reads` for the folder.
  `await data.evict(path)` drops the local copy of a `reference` file (or of a prefix ending with `/`) without
  sending anything; it is read again on demand. Use `remove` only to delete a file from the repository.
- `await data.revalidate(paths)` (29 Oct 2026) checks **these paths only** against the repository now, without waiting for
  the background pass: the head and tree are read once for all of them (on the local transport, from its source of
  references); a copy whose revision changed is read again and replaced, a `reference` copy gone from the repository is
  dropped, and `watch` announces the changed paths. A write waiting in the queue wins (nothing is touched), a `cache` file
  has no repository. It never throws: `{ changed, unchanged, offline, errors? }` (`offline`: the reading stopped, what
  follows is untouched; `errors`: `[{ path, message }]` of files the repository refused to give). For the freshness of a
  few known files (a `proc/` index after another device installed procedures), not to sweep a prefix: that is the
  background pass.
- `await data.sync({ gesture: true })` (29 Oct 2026): **the user's gesture** in the module (« Publier ») — a pass of
  reason `manual`, under the same lock as the header's button, the author added by the frame; with a launcher, the
  aeronautical base (`sia/base/`) leaves too (frame/SPEC, the synchronisation's gesture rule; still kept while a build
  runs). Only on a user's click; `data.sync()` without it is a background pass of the module. The result carries the
  launcher's report, `exchange: { ok, committed, held, received, pushed, conflicts, refused, settled, message }` (numbers
  and its cleaned message: no path, no git output; absent without a launcher). A module checks the capacity with
  `data.sync.gesture === true` (an older frame: keep the button grey, never fall back to a pass without the gesture); it
  never posts `/__setup/sync` itself. The report may carry `exchange.ask` (SOG-0347): see the next item.
- **The launcher asks before sending what deletes or what is massive** (16 Nov 2026, SOG-0347, Q-0058): `exchange.ask`
  (`{ why: ['delete'|'many'], deletedTotal, changedTotal, limit, deleted, changed, stale, fingerprint }`, paths as texts, 200 at most)
  says a pass was held back; the frame shows the question itself (a modal, the focus on « Later »), at once on the report and every
  minute from `GET /__setup/sync-status`. For a page that wants to offer the same answers (Settings › Synchronisation):
  `await FrameData.askState()` (the question or `null`), `await FrameData.answerAsk('send' | 'restore', fingerprint)` →
  `{ ok, message, ask }` (`ask`: the question that remains, `stale: true` when the list changed), `await FrameData.discardPlan()` →
  `{ ok, lost, lostTotal, commits, kept, blocked, fingerprint, message }`, `await FrameData.discard(fingerprint)` → `{ ok, message }`
  (« Tout jeter et reprendre le dépôt »). Workstation only: a paired device gets the figures, never the paths nor the fingerprint,
  and no function answers for it. A page never posts `/__setup/sync` or `sync-discard` itself.
- **What the publication guard holds, before the gesture** (A1d, 24 Dec 2026, case K3370): the reading of `sync-status` that `askState()` makes also gives `FrameData.status().guarded` (`{ zone code: [source ids] }`, the zones the guard keeps on this workstation) and `FrameData.status().guardedHeld` (a number: the files held), cleaned (no text, no path; a bad zone or source is dropped; the number is clamped) and read again at each reading, so an empty answer gives `{}` and `0`. They are NOT `held` (the writes of the current flight held until its gesture, SOG-0279). The refusal of a merge because of a file the guard holds is the closed code `'guard-held'` of `exchange.code`; its sentence is the ergonomist's.
- **The send the guard stopped** (A1d, 30 Dec 2026, cases K3371 and K3372): `FrameData.status().guardPass` is `{ code, zones }` of the last pass that made an exchange when the code is `guard-held`, `guard-unpushed` or `shelf-failed` (`null` otherwise); the frame (`app.js`, `FD.onStatus`) says `guard-unpushed` in a note and `shelf-failed` through `frame/lib/fault_text.js` (`FAULT_CODES` gains `shelf-failed`), once per code and set of zones; `guard-held` says nothing. The card Synchronisation (`frame/settings/sync_summary.js`, `access.js`) shows the status line and the button of `frame/settings/sync_unsent.js` on this workstation only (a launcher with `lan` false); the words are `frame/lib/guard_words.js` (the ergonomist's, four languages). The verb of the launcher: `GET /__setup/sync-unsent` (the plan), `POST` with `{ confirm: <fingerprint of the plan shown>, author }`. After a removal the gesture calls `FrameData.forgetGuardPass()` then `askState()`: it sends nothing (the relay's decision, 30 Dec 2026; BUGS had prescribed a pass).
- Always design for the cached value first: the network may never come.

**A copy older than the tree is never served** (SOG-0235, 10–11 Nov 2026). A document with nothing pending whose revision is not the one of the repository tree this device knows — and that was written
*before* that tree was read — is read **again** (a read without `wait` waits for it too; offline, the kept copy is served rather than nothing). A read that finishes after a pass has written the document
never overwrites the pass's copy (it hands that one back) and follows a tree that moved while it read. A document restored from a backup (`load`, mode « replace ») is the device's own until its next pull.
The conflicts seen more than 30 days ago are dropped at the first pass of a load (the unseen and the recent ones stay with their lost version). `FrameData.diagnostic().conflictList` lists the ten latest.

## 5. Writing

- `await data.put(path, value)` (JSON for a `.json` path) and `await data.remove(path)` are queued, never sent at once.
  Give records an `updated_at` (ISO date): it decides the winner of a conflict.
- Never write at every keystroke a file you would not want in a commit: the queue keeps only the last value of a path,
  but a pass may start at any time.
- **A write that changes nothing is not made** (SOG-0209, 10 Nov 2026). `put` compares what you give with what is kept for the path (the
  queue first, then the document): equal but for the top-level `updated_at` / `updatedAt` (and the order of keys, the layout), it does
  **nothing**: no queue entry, no `watch` event, no synchronisation. A text file: only an identical text. So a refresh of the stamp alone is not
  an edit: change a field with it, or pass `{ force: true }` when the stamp itself must go (rare). Do not rely on an echo of your own write.
- **A recalculation is not an edit of the pilot** (SOG-0282, 11 Dec 2026). A write that a module makes by itself — a profile, winds, a route read again at
  opening, a level back to « Auto » — passes `put(path, value, { recalc: true })`. The document is written and read like any other (the Map and the
  Atmosphere see it, `watch` announces it), but it is **not « to send »**: no `pending` count, no line in the queue, no chip, no timer armed. Only a
  gesture of the pilot sends it (`sendNow`, « Synchronise »). If a write **without** `recalc` is already waiting on the same path, it keeps the hand: it
  stays « to send » (with the new content). A recalculation never sent gives way to a version coming from another device (no merge, no conflict: it is
  made again at opening). Do not pass `recalc` for what the pilot did.
- **Series of writes** (same SOG-0209): a path that is written without a recent gesture (`navigator.userActivation`) and goes back to a content
  already written in the last 30 s (twice: two modules answering each other, A B A B), or is written more than 15 times in 30 s, is *in series*.
  The last value stays in the queue, but the `watch` event and the synchronisation come **once per 30 s** while the series lasts (a window without
  a write ends it); the diagnostic says it once (`serialWrites`: path, module, count), with one `console.warn`; never a notification. Writes made by a
  gesture, and `quiet` writes, are not counted. What already grouped: one queue entry per path (a later write replaces an earlier one) and, on a
  workstation with a launcher, a 2 s delay after the last write (`soon`): writes closer than 2 s leave in ONE pass; writes 4 to 6 s apart made one
  commit each — that was the loop. **Break the cause**: a module that writes in answer to a `watch` event must test that it has something to say
  (the guard is a seat belt, not a design).

**A verb of the launcher that commits into `data/`** (BUGS n° 8, `POST /__setup/company-site`: the launcher writes the `site` of the airline where it reads it and answers `{ ok, host, head, warning? }`): the module hands the `head` it received to `ctx.data.adoptHead(head)`. The data layer **adopts** it: the tree is read again at that head, the copies without a waiting write follow (a waiting write merges as for any write that comes from elsewhere), under the lock of the passes (never at the same time as a send); without it a second « Save » finds the copy of the file old and says wrongly that the settings changed. Answer `true`; `false` and nothing changed for a head that is not 7 to 64 hexadecimal signs, without a launcher, or when the launcher does not answer. The head kept with the tree is the head the tree was READ at (the launcher may have moved on since the head the verb gave: the transport says it by `treeHead(tree)`, a pass keeps that head, never an older one; case K3051). Case K2879.

**`ctx.airline.root`**: the folder of the current airline in the data repository, as the data layer computes it (`airline/` for the default airline, `airline/<code>/`, or `pilot/<TRI>/airline/perso/` for the personal one). A module that writes a file of the airline (the `site` of `airline/settings.json` through the verb `company-site`, a logo) builds its path from it, never from a copy of the rule. Case A94.

## 6. Reacting and the rest of the context

- **Times are in UTC with the suffix Z**, through `frame/lib/time.js`: `fmtZ`, `fmtDateZ`, and `fmtZLocal` (the local
  time in brackets) only for the departure, the planned arrival and the engine start.
- **The title** (`ctx.titled`): on a phone the header shows a module's `meta.title` in place of the application's name;
  `ctx.titled` is then true. Your page's big title line is then for screen readers only: give your `h1` the class `f-sr`
  (`frame/design/primitives.css`) while `ctx.titled` is true, and follow `frame-titled` on `window` (`{ module, titled }`,
  dispatched when it changes, for instance when the window crosses 760 px). The frame no longer hides a
  module's `h1` itself (the rule went on 28 Oct 2026, once fuel, report, flightlog and website used `ctx.titled`): a module
  whose title is in the header and which does not hide its `h1` shows it twice.
- **The airline's settings** (`ctx.airline`) are read in the background at start: a module mounted before they
  arrive sees an empty object. Read `ctx.airline` when you draw, not once at `mount`, and redraw on `frame-airline`
  (on `window`) if what you show depends on it.
- **Whose work** (`ctx.identity.trigram`, `ctx.dataPlace`, the event `frame-owner`; SOG-0828): a work you prepared and have not
  written yet (a read of a pasted page, a form being typed, a write the browser refused) belongs to the trigram and to the data
  repository it was prepared for. Both change without a reload: the Settings open over a module without unmounting it.
  - `ctx.dataPlace` is a number that moves when the place of the data changes during the page's life (launcher or repository
    access; provider, API address, repository, branch). It says nothing of the place and never carries the token; a changed token
    alone does not move it.
  - `frame-owner`, on `window`: the frame emits it when the trigram or `ctx.dataPlace` differs from its previous reading, after the
    new transport is plugged; never at the first reading of a page. It carries nothing: read the two values again.
  - Keep both values with your work, compare them before writing, and on the event take off the screen what no longer holds, and say
    so. A listener put at the module's import also covers the work you keep after `unmount`; it must then not touch an unmounted
    screen. Heard today by the Website module only.
- **Dual view**: `ctx.layout.with` names the module shown beside yours (or `null`). Listen to `frame-layout` on
  `window` to follow it, and stop listening at `unmount`.
- **A render never changes the scroll, nor what is being typed.** A module that redraws (a re-read, a watched record,
  a filter) draws through `keepScroll(box, draw)` from `frame/lib/dom.js`:
  `import { keepScroll } from '../../frame/lib/dom.js'`. Give fields a `data-k` (and `data-i` in a list) so that the
  focused field is found again. Only a change of screen that the user asked for (the next step of a form) goes back to
  the top, outside `keepScroll`.
  **Trap (M54, found while fixing M48):** for two frames after the draw, `keepScroll` puts the OLD scroll position back
  (the content it recreates may shrink for an instant, and must not carry the page to the top). That undoes a scroll the
  draw itself wanted, for instance the one towards a field the address asks for (`#aircraft?sheet=…&field=…`). The rule:
  **a draw that leads to a requested field does not go through `keepScroll`**; draw it outside, then scroll to the field.
  Leave a comment at that one draw saying why it is outside, so that nobody wraps it again.
- **`ctx.placeholder(el, height)`** (9 Nov 2026, § 7.1 rule 22, SOG-0132; screens that do not move): reserves the place of a block whose
  content arrives after the first render (data repository, launcher, file). `el` keeps at least `height` (a number of pixels, or
  `'8rem'`, `'120px'`, `'30vh'`) from now on, shows a discreet « … » and `aria-busy="true"`; it returns `done(keep)`, to call when the
  content is in place: the « … » and the reserved height go (`keep`: the height stays). Give the final height, or close to it: a block
  shorter than its reserve moves what is under it, once. The class `f-hold` and the variable `--f-hold` do the same from a stylesheet or
  a template (`<div class="f-hold" style="--f-hold:6rem" aria-busy="true">`), without the call. Rule: no block is empty then filled; the
  cumulative layout shift of a screen at load stays under 0.1.
- `ctx.identity` (read only): `trigram`, `ivao`, `vatsim`, `simbrief` of this device; an empty object when not set.
  Never fail on its absence.
- `ctx.airline` (read only): `{ name, site, pages: { recordFlight, log, fleet } }` from the data repository
  (`airline/settings.json`), an empty object when not set. Never write an address of the airline in a module: take it
  from here, and hide the action when it is missing.
- **In a pane** (dual view, wide screen), your module gets `ctx.query.pane === '1'` and half the width. Draw for the
  width you are given. Never reach the other module: react to the shared records with `watch`.
- `ctx.live` (read): the actual position during a started flight, from the device's GPS or the pilot's IVAO / VATSIM
  session: `status`, `source`, `last` `{ at, lat, lon, altFt, aglFt, onGround, headingDeg, gsKt, iasKt, trackDeg, source }`, `trail()` (the device's flown
  track, below), and (SOG-0447) `watch(fn)`: `fn(fix)` is called at each valid fix as the frame receives it (every 5 s from the simulator, 2 s on the ground when a module asks: `want`, below; a frozen copy, never a value that another subscriber can change),
  it returns the function that unsubscribes, a subscriber that throws is isolated, fifty at most, and the unmounting of the module unsubscribes by itself — one subscription of the frame instead of a timer per module. Two limits to know: a subscriber that is `async` and whose promise rejects is not caught (an unhandled rejection, no effect on the frame — catch inside); and a subscription made outside a module's `life` (the global `SogFrame.live.watch`) stays until the function it returned is called — a caller that forgets it keeps its slot among the fifty. A module that wants the GPS
  (SOG-0753) `want({ everyMs = 2000 })` asks for faster fixes of the SIMULATOR — the Map, which draws a marker on the ground: it returns the function that lifts the request (also lifted by the unmounting of the module, like `watch`); `everyMs` is bounded to 1–5 s, several requests: the smallest wins; `wanted()` says the cadence asked now (0: none). The frame DECIDES when it applies (`frame/lib/live_cadence.js`): on the ground (`onGround === true`) with a ground speed of 2 kt or more on a fix → the cadence asked, whatever the speed afterwards (from 1 to 2 kt the previous state stays); on the ground under 1 kt on TWO fixes in a row → 5 s; in flight, `onGround` or `gsKt` unknown, no fix → 5 s (the unknown is never « on the ground and moving »); the page not visible → 5 s; no request → 5 s, as before. Only the simulator source: the GPS of the device and IVAO / VATSIM keep their pace. The written flight does not change (10 s, 30 m, 50 ft). A module that asks also subscribes with `watch` and draws only what moved (the Map: 2 m or 3°). The request is read at each turn, so a request made while a slow turn waits is applied at the next fix (at most 5 s).
  A module that wants the GPS
  offers a button that calls `ctx.live.enable()` (the permission needs a gesture). The frame writes
  `progress.actual` in the current flight; read it there with `watch`, never write it. Its shape is fixed (28 Oct 2026):

  | Field | Type, unit | |
  | --- | --- | --- |
  | `at` | ISO text (UTC) | when the frame received the position |
  | `lat`, `lon` | degrees (WGS 84), `lon` in [-180, 180[ | never null; a position at 0°, 0° is never written |
  | `altFt` | feet (integer) or null | altitude above sea level as the source gives it (GPS: converted from metres) |
  | `gsKt` | knots (integer) or null | ground speed |
  | `iasKt` | knots (integer) or null | (SOG-0048) the indicated airspeed (the unit of the X-Plane dataref is still to be confirmed in the simulator) — X-Plane only; Little Navmap, GPS, IVAO and VATSIM: null; unknown is null, never 0 (a 0 read from X-Plane stays 0) |
  | `trackDeg` | degrees (integer, 0–359) or null | the source's heading or track (GPS: course over ground) |
  | `aglFt` | feet (integer) or null | (SOG-0447) the height above the ground — X-Plane (`y_agl`) and, when its API carries it, Little Navmap; GPS, IVAO and VATSIM: null |
  | `onGround` | `true` \| `false` \| null | (SOG-0447) on the ground — X-Plane (`onground_any`), Little Navmap when its API carries a boolean, IVAO's own flag; otherwise null |
  | `headingDeg` | degrees (integer, 0–359) or null | (SOG-0447) the TRUE heading — X-Plane only (`true_psi`); Little Navmap's heading is magnetic, so null here |
  | `source` | `'xplane'` \| `'lnm'` \| `'gps'` \| `'ivao'` \| `'vatsim'` | where it comes from |

  - **The flown track** (`trail`, `frame/lib/trail.js`, `next(trail, fix, startedAt)`): a point is added when the aircraft
    moved 1 NM since the last point, or 60 s passed, or the track turned 15° or more (over 0.2 NM: a turn keeps its
    corner); **on the ground** (a fix with `onGround === true`, never an unknown state; SOG-0753) a point per write of the frame
    as soon as the aircraft moved 0.01 NM (about 18 m), so a taxi and its corners are in the track after a reload; at most 500 points — beyond, the inner point whose removal changes the track least (offset from its
    neighbours' segment) goes, never the first nor the last. **It stays on the device** (the user's decision, 30 Oct
    2026): `device/trail.json` in the frame's base, never synchronised, never in a backup, never in `progress.actual`
    (the shared flight carries the position only; a track written there before 30 Oct is removed at the next write).
    `ctx.live.trail()` gives `{ from, trail }` or null: `trail` is an array of `[lat, lon, altFt | null, s]` (degrees
    with 3 decimals, about 100 m — 4 decimals, about 11 m, for a point on the ground, **which a track brings back to 3 decimals the day it leaves the device** (report, share, export: the rule of the 1 Dec 2026, DECISIONS); feet; `s` whole seconds since `started.at`; oldest first), `from` the `started.at` it
    belongs to — a track of another `started.at` is never carried on (compared exactly; new start: a new track). It
    grows with the position (at most once every 10 s, about 22 KB for 8 h). The Map draws it when `from` is its flight's
    `started.at`; a module reads it, never writes it.

  - Written at most once every 10 s, and only when the aircraft moved (30 m or 50 ft), with the shared merge of
    `frame/lib/current_flight.js` (`progressKeys: ['actual']`, `by: 'frame'`).
  - `progress.actual` is `null` (or absent) when there is no position: no started flight, the flight stopped (report
    written, departure cancelled, more than 24 h), or a position older than `started.at`. A reader treats a position whose
    `at` is old as old (show its age), never as current.
  - A new field may be added; none of these changes meaning or unit without a dated note here.
- `ctx.query`: what follows `?` in the address, as an object (`#report?from=flightlog` → `{ from: 'flightlog' }`).
  Another module or page opens yours with it; take a request with `ctx.consume` (§ 6.1).
- `ctx.net.fetch(url, init)` for any outgoing call (SimBrief, IVAO, VATSIM, the DEFA website). It never throws:
  - offline, it answers at once with a 503 carrying `x-sog-offline`;
  - with a launcher, SimBrief, IVAO, VATSIM and aviationweather.gov (METAR) are relayed by it, keys and CORS
    included, with the same signature;
  - without one, SimBrief and IVAO are called directly; aviationweather.gov (METAR / TAF) sends no CORS header, so it
    answers a 503 marked `x-sog-unreachable` at once;
  - weather without a launcher: the METAR from `metar.vatsim.net` (raw text, no key), the TAF from `avwx.rest`
    (decoded JSON). For avwx, never pass a key: the frame adds the device's own, and answers 503 without one (the
    table by site is in SPEC § 3.2);
  - the airline's website (`ctx.airline.site`, https) is read the same way, GET only: never send anything to it
    (any other method gets a 503); without a launcher, a direct read works only if the site allows it (CORS);
    with a launcher, the frame puts the airline's `code` (`ctx.airline.code`; absent = `default`) in the body of the relay, for this host only — never for another —
    and the relay passes the site only for a host confirmed on this workstation by a gesture (« Save the airline », module Website). Not confirmed: **403,
    `X-SOG-Reason: unconfirmed`**, body `{"error": …, "reason": "unconfirmed"}`; the frame then says, once, in the language of the page, that the website is to be confirmed
    (note `site-unconfirmed` with a button « Open Airline website »; never the text of the launcher) and still returns the response as it is, so that your screen may say its own. The sentence is
    written once (`frame/lib/need_words.js`) and offered by `ctx.needSiteConfirm()` → `{ text, here }`: « The airline's website is to be confirmed on this workstation: check its address,
    then “Save and confirm the website” (Website › Airline website). », or, when `here` is false (a paired device or a device of the local network, where the gesture is refused), « …to be
    confirmed: do it on the computer (Website › Airline website). ». The Settings and the module of the website read it there, never copy it; the button it quotes is the one of the module of the website;
  - one path of a shared host is called directly, https and GET only: the Terrarium elevation tiles
    (`s3.amazonaws.com/elevation-tiles-prod/`, the Map's relief and contours); the rest of that host gets the 503;
  - any other outside site gets a 503 carrying `x-sog-unreachable`;
  - **relayed calls are queued by the frame** (SOG-0198, 10 Nov 2026): the launcher serves two relayed calls at once per
    host and four in all (`tools/launch.py` `NET_PER_HOST`, `NET_TOTAL`) and refuses the next at once. The frame keeps the
    same bounds on its side (`RELAY_PER_HOST`, `RELAY_TOTAL`): the calls beyond them **wait their turn**, in order of
    arrival. Fire as many calls as you need, in `Promise.all` if you like (the Weather grid does): none is refused for
    being "busy". A "busy" still received (another tab, another workstation) is replayed after its `Retry-After`
    (0.25 to 10 s, 2 s by default), three times at most, then returned as it is. A queued call is not timed by the
    launcher (its 15 s start when the launcher takes it);
  - **the launcher's reason reaches you** in the response header `x-sog-reason`: `busy` (503, only after the replays),
    `timeout`, `reset`, `refused`, `unreachable` (these four come with `x-sog-offline`: the network, or the site, did not
    answer), `http-<code>` (the site answered an error: its status and body are returned as they are). **`x-sog-offline`
    is the only sign of "offline"**: a 503 `busy` or a 404 is not offline, so do not word it as such (the Weather screen
    said "offline" for a call the launcher had refused). An aborted call (`init.signal`) while it waits answers `offline`
    with the reason `aborted`.
  Never call `fetch` directly. Only string bodies are relayed.
  - **abandon a call with `init.signal`** (SOG-0198, challenge of the frame): an aborted call answers at once `offline` with the reason `aborted`, whether it was queued or in flight; it gives its place back (the launcher finishes its own call).
- `ctx.level` (read, 28 Oct 2026): the device's usage level, 1 Everyday, 2 Advanced, 3 Full (a getter: the value of the
  moment, after a change in Settings too). It shapes what a screen offers (the Map keeps "Save for the airline" for the
  Full level); it is not a right: what the data repository refuses stays refused whatever the level.
- **The gestures of the sheet do not depend on the gap** (24 Dec 2026, case K3059): a slow drag goes to the NEAREST of the three heights (the mid-point of the gap decides), a flick (above 0.8 px/ms) goes ONE step whatever the distance, a touch on the grip toggles default <-> collapsed and never reaches the expanded one. The case measures the heights, so it holds when a module changes the expanded one (the Map: default + the notes box, 285 px instead of half the view, 365 px). Events of a mouse are coalesced by frame: a flick is played as 40 px every 16 ms, long.
- **Nothing while typing** (24 Dec 2026, the user's rule, cases K3055, K3056): a field never acts on a keystroke — no request, no write, no computation, no message, no display move; the effect leaves at the exit of the field or at the validation, and a rest delay is not a conformity. Two exceptions, a closed list: the local autocomplete (a list that filters what is already on the device) and the draft of a LONG text, saved on the device one second after the last key, nothing shown, no network. That second is `FrameTyping.DRAFT_REST_MS` (`frame/lib/typing.js`, a classic script loaded by the frame page like `FrameEsc`; a module reads `globalThis.FrameTyping` after `import '.../frame/lib/typing.js'`): no module declares another delay. The field of aerodrome (`ad_field.js`) reads the name and writes its line at the exit of the field.
- **What a flight needs** (24 Dec 2026, case K3053): `flightIcaos(f)` of `frame/lib/current_flight.js` gives `[route.dep, route.arr, route.altn]` (capitals, four letters, no duplicate); `frame/lib/need_watch.js` is a pure watch with NO timer (the user's rule of 24 Dec: « jamais rien pendant la frappe »; a rest delay is not a conformity): `feed(flight)` runs once per change of what the flight asks, nothing for the example flight (`example: true`) nor for a write that does not change it (a GPS position). The writers of the flight (Fuel, the Map) write at the exit of a field. **Wired (24 Dec 2026, cases K3071, K3072; against AeroDB's `1600d4a346`, `4f113552ed`, `5ba4cb545f`, `aerodb-need-a7`).** `frame/app.js` gives every read of the current flight AND of the identity to the watch (`needFeed(cur)` in `liveCheck`, with `identity.home`); `frame/lib/need_flight.js` composes the vol of `need` — `{ home?, dep, arr, altn, route: { points }, rules, band, fl?, date, example }` — and `runNeed` calls `await aerodb.reference.need(vol)` (it DECIDES, never rejects) then `await aerodb.reference.take(needs)` (it EXECUTES, one job at a time) ONCE per change of the key (usual aerodrome, departure, arrival, alternates, points, the letter, level or ceiling, the DAY the pilot said; never the position, the hour of the day, the fuel, nor the fallback day). `fl` is the level the pilot CHOSE in hundreds of feet (an integer, from `level.ft`, never the ceiling of the sheet; absent without a level), `date` the day of the flight in UTC (the real departure, else the planned time, else today: the cycle of the RAD changes with it; case K3357). The lines of `need` with no country and no aerodrome (`fra-rad`, `nat`) are NOT kept in the session's memory of what was asked (their `needId` is the same for every flight): each flight read asks them again, `take` keeps its own memory by facts and `natEnsure` its bounds (case K3358). `home` is the usual aerodrome of the setting (Réglages › Identité), a four-character ICAO code in capitals: `need({ home })` is valid ALONE, without a flight, and asks for its whole country with the sources without an account; the example flight keeps only it. `rules` is the letter `route.rules` of box 8 as Carburant writes it (capital; a word is passed as written), translated by AeroDB's `layersOf` only; `band` is `levelBand` (`frame/lib/current_flight.js`, Features) of `level.ft`, else of `profile.ceilingFt`. The pelican aerodromes are shipped with the app: never asked, no mission is read. Nothing is called without BOTH `need` and `take`, and a missing `levelBand` gives a null band. The block of the usual aerodrome (`frame/lib/home_field.js`) says « se prépareront ensuite » for a busy station (no button: the watch asks again) and, when `need({ home })` says `not-personal` for its country, the common sentence of `AeroDB.personalText()`. 30 Dec 2026 (case K3376): the flight also carries `type`, the code of its aircraft (`aircraft.type`, 2 to 4 signs A-Z 0-9, capitals, absent otherwise), in `needFlightOf` and in the key of the watch; the frame does not classify it (AeroDB `layersOf` reads the category).
- **The scope of the flight gives the download, as wired** (28-29 Dec 2026, cases K3259, K3074, K3078; decisions in DECISIONS.md « 29 December 2026 »): `frame/lib/need_kit.js` assembles four files, loaded at the first reading of the flight: the watch (`need_flight.js`, `need_watch.js`), what it says (`need_say.js`), the memory of the device (`need_memory.js`) and the offer of a country (`need_offer.js`). (1) WHEN: the watch calls `need` (local, free) at the first reading (the start) and each time the flight changes (the key is a pre-filter: usual aerodrome, departure, arrival, alternates, route points as they are, letter, level; never the position, never a clock, never a key press, never when a screen opens), and `take` ONLY for the needs of the answer that were not already asked in this session and did not fail for this flight; requests never overlap (one chain). A page that recomputes the route (Fuel) asks `need` again and nothing else. (2) A download that FAILED (`skipped[i].why === 'failed'`) is written in `device/need_offer.json` (`failed: { key (failKeyOf: usual aerodrome, departure, arrival, alternates, letter), needs: [{ zone?, layer, icao? }] }`) and NOT replayed at the next start for the same flight; another key (the flight changes) frees it; the failure note comes back once per session with « Réessayer », which replays exactly those needs (the same `take`, nothing more); a need left waiting (busy, ceiling, refusal: never started) is not recorded and starts again. A download that STARTS and then fails at the publisher: the pill of the jobs says the end of a data update in the event `sog-job-end` (`set`, `verb`, `why`, `zones`, `ok`, `name`: read from the job view it already reads), the veille keeps what it asked per country (`sentLedger`) and records the failed end like a refusal (needs flagged `job`), with the sentence of the jobs `FrameJobsView.T.endFailed` and the same « Réessayer ». The cause of that failure is the word the launcher puts at the top of the job view (`cause`, one of six), carried by the event and kept with the failed need: the sentence comes from `frame/lib/job_cause_words.js` (`FrameJobsView.failSay`), « Réessayer » follows the cause (not for `unreadable`; `input` says nothing here), and the pill's `sayFail` orders module-for-this-cause › common › module-without-cause › general (cases K3075, K3074). (3) What starts (`taken.started`) says `HOME_TX.building` (read at its source) with the name of the country (`aerodb.zoneNames(zone)`), one floating note per country; a failure says `HOME_TX.notStarted` with `HOME_TX.retry`; `busy`, `auto-limit`, `auto-refused`, `launcher`, `tried`, `already` say nothing and refuse nothing. (4) The offer: the frame keeps the list of the flights SERVED (a flight per key departure-arrival-day, 20 at most, the oldest goes out; codes and days only; the same document, one writer); `reference.offer(list)` is asked when the list changes; the sentence is `aerodb.offerText().line(name, lang)` (none: no note); the button is `FrameJobsView.VERBS.fetch`; the yes is `reference.take([icao])`; the cross (`notify` option `onCross`) is a refusal kept in the same document. **The band** (`levelBand` of `current_flight.js`) feeds `fra-rad` and the low-band VFR ground.
- **One writer of the route and the level** (`frame/lib/current_flight.js`, R-F4, 5 Nov 2026): `routeBase(rec)` (the route and level
  of a record as read), `changesOf(base, mine)` → `{ route, removed, level? }` or null, `applyChanges(stored, ch)` (pure), `setRoute(data,
  path, ch, { by })` (re-reads, applies, writes): a module that writes the current flight's route or level writes only what it changed
  since its last read. Fuel uses it; the Map's route gestures are to (BUGS SOG). The frame writes `progress` only.
- **The FL195 cut, one value** (`frame/lib/current_flight.js`, 24 Dec 2026; case K3339): `UPPER_BAND_FT` (19500 ft) and `levelBand(ft)` → `'high'` at or
  above it, `'low'` for a level read below it (a finite number > 0), `null` without a level. Fuel's level parity, the Map's airways and IFR route profile,
  and AeroDB's `flightNeeds` (its « fra-rad » share) read it; the scripts that cannot import it keep one copy each, proved equal by K3339.
- **The missions read as they are** (`frame/lib/mission.js`, 31 Oct 2026, modules/missions SPEC § 2, § 4): `readMission(doc)` (a
  `mission<ID>.yaml` already read by js-yaml; only `mission.id` and `mission.type` required; points from turning points, rendezvous,
  zones by their centre, target; the aircraft from `aircraft`, else from `teams`), `readRegistry(doc)` (`missions/mission_registry.yaml`),
  `icaoOf(name)`, `levelFt(text)`, `missionFlight(mission, assignment)` → `{ route: { dep, arr, points }, aircraft, levelFt, speedKt,
  mission }`. Pure; bench `frame/lib/test/mission.html` (N1).
- **Copy and tell, read the clipboard** (`frame/lib/clipboard.js`, SOG-0468 (1)): `copyAndTell(ctx, text, { ok, manual, box, near })` copies (as `copyText`) and notifies YOUR `ok` (copied) or `manual` warning (shown selected), never the copied text; `readClipboard()` → `{ html, text, reason }`, raw untrusted strings bounded at 1 048 576 characters (`'too-big'`, `'denied'`, `'unavailable'`): sanitise before use. Bench A326.
- **The flight in time** (`frame/lib/flight_time.js` since 29 Oct 2026, re-exported by `current_flight.js` during the transition; 28 Oct 2026, with the recoded Map): `etaOf(flight, now)` →
  `[{ id, at }]` and `plannedPositionAt(flight, now)` → `{ lat, lon, legIndex, nmFromDep, phase }`, derived from
  `started.at` / `planned_at`, `quote.taxiMin` and `quote.legs` (else the profile and `quote.minutes`); with
  `isStarted`, `refTime`, `legTimes`, `TAXI_MIN`. Every reader (the Map, Flights, a status line) uses them: never
  recompute an ETA, never read one from `progress`. Rules in `modules/maps/SPEC.md` § 13; bench
  `frame/lib/test/current_flight.html`.
- **The flight plan for the simulators** (`frame/lib/fms.js`, 29 Oct 2026, § 10.28): pure writers `toFmsV3` / `toFms1100` (X-Plane `.fms`),
  `toPln` (MSFS 2020 / 2024), `fileName`, `exportOf(kind, flight, path, opts)` → `{ name, text, type }`, `airacOf`, `lla`; input: the
  current flight, `expandedPath(flight, procs)` and `opts { procs, names, kinds, now }`; no DOM, no network. Fuel's step Departure
  offers the three downloads; the direct send into X-Plane's `Output/FMS plans/` will be a launcher verb. Bench `frame/lib/test/fms.html` (F60).
  A record read in part never enters a file (SOG-0822, below): when a chosen record of `opts.procs` is traced (`'traced'`), the writers
  rebuild the path with `exportPath(flight, opts.procs)` instead of the one given; the names chosen stay written (the simulator unrolls them).
- **The use of a procedure record** (`frame/lib/flight_path.js`, SOG-0822, 4 Dec 2026; written by Features, reviewed by the frame):
  `procedureUse(rec)` → `'whole'` (a record without `partial`) | `'traced'` (read in part, `partial.read` carries `TRACK_CODE` =
  `'point-track'` and two points at least outside the missed approach and not `off_track` are positioned, checked at reading) |
  `'dropped'` (no record, or read in part without a track). `procedureUses(flight, procs)` → `{ [record id]: use }`, what the PATH did with
  each chosen record: `'traced'` split into `'traced'` (no dashed leg) and `'gap'` (at least one: a leg of the record, its junction, its
  join to the runway), `'dropped'` for a record out of the path; Fuel's sentences read it, never `rec.partial`. Written here only: the Map and Fuel call it (through
  `current_flight.js`), a module never decides from `rec.partial` whether a procedure is traced or counted. `expandedPath` traces and counts
  `'whole'` and `'traced'`; of a `'traced'` record, the leg to the runway (both ends; up to the aerodrome when no runway is chosen; also when
  the record carries the threshold but `partial.unread` holds `final-path` or `path`) and a junction with another record without a shared
  point carry `gap`: dashed, counted as the straight line, like any gap. A point `off_track` (AeroDB: computed from a rounded distance) is
  neither drawn nor measured. The threshold after an approach transition whose final is out of the path carries `gap` too (the transition
  known by its record, whatever the phase of its points). In a traced record, a point without a position nor a course is skipped and the next
  positioned point carries `gap`; a point at the threshold's place under another name (a MAPt) counts as the runway. `exportPath(flight, procs)` is
  the path of the whole records alone. The wording of a record read in part belongs to the module that shows it. Cases A425, A426.
- **The procedure rules** (`frame/lib/procedures.js`, 29 Oct 2026, § 10.29 c): pure functions on aerodb's procedure records, shared by
  Fuel's lists and the Map's choose mode — `servesRwy`, `sameRwy`, `nameOf`, `conflictsOf` and `orderProcedures` (the ⚠ marks and the
  order of the lists, as data), `transitionsOf`, `appChoices`, `runwayChoices`; no state, no text. Bench `frame/lib/test/procedures.html`
  (F32). Callers import them from here (the re-export in `flight_path.js` was removed by refactoring R-F2, 30 Oct 2026).
  Refactoring R-F2b: one rule of reasons (private `reasonsOf`) behind `compatible` (the filter: no reason) and `conflictsOf` (the ⚠
  marks: its `rwy` reasons, and its `starApp` reason for a STAR without a chosen runway; same signature and data); one name renderer,
  `displayName(rec, { key, id, finals })` (a transition by its transition, else the id's fifth field, else its name; a final by
  `labelOf` among `finals`; else `nameOf`), used by `summaryOf` and by Fuel's names.
  Since § 10.30 (30 Oct 2026): `runwayOf(proc)` (the single runway a procedure serves, else null) and `firstServing(list, rwy)` (the
  first of the group that serves the runway: « Choisir OKRIX5B »).
  § 10.31 (30 Oct 2026): `pointsOf(proc)`, `exitOf(proc)` (a SID's last named point), `entryOf(proc)` (a STAR's first), and
  `compatible(list, { …, route })` — `route`, the typed route's point ids: a SID fits when its exit is on it, a STAR when its entry
  is (the Map's « vers votre route » axis; an empty route filters nothing). Refactoring R-F4a (30 Oct 2026): `route_model.js`
  (owner: fuel), `routeModel(text, { dep, arr, known, chain, base })` → `{ points, unresolved, tokens, badAirways }`, the route
  read from its text on the base the caller passes (`ctx.aerodb`'s `coords`, `airways`, `state`), and `AIRWAY_WORD`; Fuel's
  `routePoints` moved there unchanged; bench `frame/lib/test/route_model.html` (F69). Since 6 Nov 2026 (SOG-0033, SOG-0034) an
  aerodrome (a four-letter code `coords` gives as `kind: 'aerodrome'`) at the head of the text that is not `dep`, at its end that is not
  `arr`, or `dep` / `arr` repeated inside, is dropped from `points` and `tokens`: a terrain is never a point of the route. R-F4b: `procedures.js`
  `endsOf(procs, points, { dep, arr })` → `{ exit, entry }` (`{ id, lat, lon, origin }` or null), the ends of the chosen procedures
  for the route text and Auto, null when a point of the procedure is already on the route; `flight_path.js` `routingChain` removed.
  R-F4c: `textFromPoints` writes through `textFromTokens({ dct: true })`, one ICAO form for the Map's edit and Fuel's field. In `route_text.js`: `textFromTokens(tokens, { dct })`
  (ICAO form), `withProcedures(text, o)` (the procedures written into the text) and `proceduresOfText(text, o)` (read back), with
  `provenance(words, prev)` for Auto; bench `frame/lib/test/route_text.html` (F69).
  Fourth reading of § 10.30 (30 Oct 2026, LFPO): `isAppTransition(rec)` (an APP record named « INA … », or with a transition and
  points that never reach a runway threshold « RWnn »: an initial approach segment, never a row); `appChoices` lists only the finals
  (refactoring R-F2: one notion of an approach transition — an initial approach segment, or a record with a transition named like
  a final without one, as the CIFP codes them; every other record is a final, those without a transition first)
  and its `transitionsOf(id)` adds the segments of the final's name and those no final names that serve its runway (the SIA's
  segments are common to ILS, RNP, LOC…), sorted by IAF; `labelOf(app, list)` (« ILS 06 », « RNP 06 »: type and runway, the SIA
  letter when two finals would read the same, then the first point); `transitionLabelOf(rec)` (« via ODILO 1A »). In
  `flight_path.js`, `chainOf` joins an approach transition to its final at their first common point, wherever it is in the final,
  else marks the final's first point `join: 'direct'` (dashed, § 10.20); the STAR → approach join is unchanged.
  Second reading of § 10.30 (30 Oct 2026): `familyOf(name)` (« ABLI4L » → `{ family: 'ABLI4', suffix: 'L' }`, a form only),
  `siblingsOf(list, proc)` (the records of its family when at least two suffixes exist, else `[]`: never a guess on a lone name),
  `familiesOf(list)` (the rows `{ name, recs, runways }`, families grouped), `compatible(list, { rwy, sid, star, app }, byId)` (what
  fits the OTHER families of the choice, in any order: runway → SID / STAR serving it and approaches to it; STAR → its runways and the
  approaches it joins; approach → its runways and the STARs joining it; a value may be a record, an id or an array — a family chosen
  before its runway —; absent, null or unknown filters nothing) and `summaryOf(side, { byId, wind, via })` (the three lines of a
  side's choice, `{ rwy, proc, app }`: undefined not chosen, null « Aucune » (the caller's word), else « 28L · ↑ 12 kt · ← 6 kt »,
  « ABLI4L via ABLIN », « ILS28L via PIZSA »): the Map's pane and Fuel's side title print the same text. Bench F32.
- **The aerodrome's name** (`frame/lib/adnames.js`, 30 Oct 2026, § 10.27): `adLabel(rec)`, `adTitle(rec, code)` → « LFPO
  Paris-Orly », `adLine(rec, code)` → « LFPO — Paris-Orly », from an aerodb record (`coords`, `aerodromes`, `find`). One text rule
  for Fuel and the Map's pin; the base carries no city today, the rule adds it only when a record has one. Bench F71.
- **The aerodrome field and the suggestion list** (`frame/lib/ad_field.js`, `frame/lib/suggest_list.js`, 18 Nov 2026, SOG-0465; writer:
  Features SOG): `createAdField({ ctx, body, gone, keys, value?, idPrefix?, points?, near?, texts? })` — the completion of an aerodrome code
  (with `points: true`, SOG-0480, also the base's navaids, network points and reporting points, homonyms by distance to `near()`, the
  choice keeping its position: `positionOf(key)`) (aerodb through
  `ctx.aerodb` only) and its name under the field (`adnames.js`); `createSuggestList(o)` — the list under any field. Out of Fuel, which
  keeps wrappers; the mission workshop uses the field. Benches F267, F268.
  **The state line** (9 Dec 2026, SOG-0853): `aerodb.suggest` returns, with its proposals, `state` — `'ready'`, `'loading'` (zones are still being read) or `'incomplete'` (a zone failed). `createSuggestList({ …, t })`
  with the screen's translator draws, for `show(input, hits, state)`, a last line that cannot be chosen (`role="option" aria-disabled`, `data-note`, no code: no key and no click picks it; alone when there is no proposal):
  `loading` « Lecture des terrains en cours… », `incomplete` « Certaines zones n'ont pas pu être lues : liste incomplète. », `ready` or no field nothing. The sentences (four languages) are `SUGGEST_STATE_TEXT` and
  `suggestNote(state, tr)`, exported, for the lists that are not this one (the Map's search). `createAdField` asks again each second (60 times at most) while a `loading` list stays open on the same field and text,
  because aerodb emits no event; closing the list, typing, `stop()` or the screen going ends it. Bench `suggest_state.html`, case A454.
  **`texts`** (23 Nov 2026, asked by the missions creation): `{ unknown: [fr, en, de, es], … }` — lines of text (the keys of the block's own table: `unknown`, `listLabel`, `navaid`, `point`, `vrp`) that replace the block's lines **for THIS mount only** (the workshop says « Terrain inconnu : indiquez sa position. », Fuel keeps « inconnu »); the shared table is never touched, a mount without the option keeps the common text before, during and after; a key that is not one of the block's, a line that is not exactly four texts, or a text that is empty once cleaned is ignored (the common text stays); each text loses its control characters and is cut at 200 signs; it is shown as text (never HTML). `api.texts` is the table of that mount. Bench `frame/lib/test/ad_field_texts.html` (A368).
  `isIcao(v)` (four signs A-Z0-9) and `isIcaoAlpha(v)` (four letters: a real ICAO indicator) are exported too, named rules instead of patterns written inline (SOG-0468 (2)).
  **A country not built on this workstation** (25 Dec 2026, SOG-0983, the ergonomist): when `aerodb.lookup` answers `{ state: 'unavailable', why: 'zone-not-built' }` (`WHY_UNBUILT`, exported by `ad_field.js`; AeroDB's `lookup` also gives `prefix`, `zone`, `name`, `zones`, which the field does not read), the code is KEPT — `known(code)` is true, the
  field is never marked (`aria-invalid` is the screen's, and the screen keeps the code) and no warning is raised — and the line under the field says « non vérifié : ce pays n'est pas encore sur ce poste » (`TX.unbuilt`, four languages, no promise
  of a download: the download is said where it is done). The line carries `data-state="unavailable"` and `data-why="unbuilt"`; `unbuiltCountry(code)` is the same fact for a screen. No retry loop: the base emits `change` when the
  country arrives and the line is redone. `absent` (a code no country can carry, ZZZZ) stays « unknown » and refused; any other `unavailable` keeps its sentence and its retry. The home airfield (`home_field.js`) reads the SAME answer, with no
  rule of its own (it used to say « does not exist » for a code the shipped list does not know when no base answered): the code is saved, nothing marked, no country added (none is deduced from a code). On a bare station
  `lookup` applies the same rule from the shipped list (AeroDB). Bench `ad_unbuilt.html`, cases K3241, K3240 (Fuel), K3242 (the home airfield on a bare station).
  `isCode(v)` is also exported as a pure function (four signs or a helipad's list code `[A-Z]{2}[0-9]{3}`), for modules without a screen; a proposal may carry `text`, shown in the line instead of its value (a point's value is the internal key `CODE@lat,lon`, its line shows `CODE`).
- **« fermé » follows a closed aerodrome** (24 Dec 2026, rule K2894 of the ergonomist: wherever the flight names a closed aerodrome, it says so): when the base says a code is closed (`ctx.aerodb.natureOf(record) === 'ferme'`, the word from `ctx.aerodb.natureWord('ferme')`, one table: nothing is copied into the frame), the line under the field reads `LFXX — Name · fermé` (`data-nature="ferme"` on the line, only then) and the proposal of the list reads `Name (fermé)`; any other nature (ULM, glider…) says nothing, a base without these two functions (older, simulated) leaves the line as it was. The name alone of each `[data-adtext]` reads `Name · fermé` too (with `data-nature`), no exception: the screen that places it checks its layout. The place given by `aerodb.coords` must carry the record's `nature` (AeroDB); a proposal carries the `nature` that `aerodb.suggest` puts on it.
- **The callsign field** (`frame/lib/callsign_field.js`, 18 Nov 2026, SOG-0488; writer: Features SOG, V3 Frame's agreement): `createCallsignField({ ctx, body, gone, owns(el), typeOf(el)?, idPrefix? })` → `{ onInput, onKey, onFocusOut, onPointerDown, onClick, texts, isPicking, stop }`.
  From two characters, seven callsigns at most from `ctx.aerodb.aircraft().search` (sheets, the company's fleet, reference), those that start with the text first, « CALLSIGN — TYPE · REGISTRATION ».
  The pick writes the callsign, and the type into `typeOf(el)` with an `input` event when ONE type is known for it (two types: nothing guessed; the same type already there: nothing rewritten).
  The screen gives one `[data-cssug]` list element and puts each field in a `<label>`. For the mission workshop and the assignment form; Mes appareils keeps its own field. Bench F274.
- **The wind on a runway** (`frame/lib/wind.js`, 30 Oct 2026, § 10.30): `components(runwayTrueHeading, windDirTrue, windKt)` →
  `{ head, cross, side }` (knots rounded, `head` negative for a tail wind, `side` 'L' | 'R' or null) or null when a value is missing
  (a VRB wind has no direction: nothing invented); `label(c)` → « ↓ 12 kt · ← 6 kt » (arrows: where the wind blows, the runway drawn
  upward as on final — ↓ head, ↑ tail, ← from the right, → from the left; a zero component left out, « 0 kt » when both are), the one
  text of the Map's pane and Fuel's runway list; `severity(c, { tail, crossWarn, cross })` → 'ok' | 'warn' | 'alert' (head wind ok;
  tail warn up to 5 kt, alert above; crosswind ok up to 10, warn up to 20 or the sheet's `maxCrosswindKt`, alert above; the worse of
  the two; `LIMITS` holds the defaults), the colour of the label on the design's semantic tokens (§ 10.30, third reading). Since the refactoring R-F1 (§ 10.33): `runwayAxis(rw,
  { list, magVar })` (a runway's true bearing, ONE rule for Fuel and the Map: `true`, else threshold → opposite threshold from `list`,
  else QFU + variation, else number × 10 + variation), `oppositeRunway(id)`, `bestRunwayEnd(bearing, magVar, dir, kt)` (the end of an
  aerodrome's axis most into the wind, for Fuel's weather card). Fuel's `weather.js runwayWind` is gone; the Map's `runwayBearing`
  is to be replaced by `runwayAxis` (BUGS SOG). Pure, shared by the Map's pane and Fuel's runway list. Bench
  `frame/lib/test/wind.html` (F62).
- Offline is normal. The application starts offline once visited, and your module's files (entry point and
  `meta.files`) are kept from the first visit: draw from `ctx.data` first, and treat a 503 from `ctx.net` as "not now", not as an error.
- `ctx.readFailure(e, { head, file })` (SOG-0828): the detail of a read that failed (a pasted page, a saved file that cannot be read).
  The frame keeps it in memory, ten at most, the raw text cut at 200 characters, and paints it on Settings › About › Diagnostics, line
  « Failed reads ». « Copy » takes it (the pilot can pass it on). **It goes nowhere by itself**: never attached to a report, never in a
  file or in the data repository, and it is not in `ctx.diagnostic()` (the text of such an error may quote what was read). Say your own
  sentence to the pilot; nothing is returned.
- `ctx.writeFailure(e)` and `ctx.writeFailText(e, head, file)` (SOG-0606): the cause of a write the browser refused, read by its code. `writeFailure` returns `{ code: 'full' | 'unknown', raw, text }` (`full` = `QuotaExceededError`, or the legacy code 22 / 1014); `text` is the CAUSE, written once by the frame in four languages (« le stockage de cet appareil est plein. Libérez de la place dans Réglages › Données hors ligne. » / « cause inconnue. Le détail est dans le diagnostic. »). **A module never writes the cause**: it keeps its own head and says `ctx.writeFailText(e, 'Mission non enregistrée', path)` = « {head} : {cause} » (`file`: the name of the refused file, for the diagnostic only). `raw` is the browser's text: it is NEVER put in a note or a screen — the frame keeps it, with the head, the time, the code and the file name, in the diagnostic (`page.writeFailures`, ten at most, in memory). The error reaches you intact from `ctx.data.put(…)`; do not wrap it in a new `Error(text)` (the code would be lost).
- **the `watch` of the table: a watcher that runs outside the module's screen** (SOG-0617, SOG-0630, SOG-0728): a module declares it by `watch: 'watch.js'` on ITS ENTRY of the table of the applications (`APPS` of `frame/app.js`: the frame reads it with no import — it never imports the `module.js` of a module to look for a watcher; ask the frame to add the line). It is the ONLY place: `meta.watch` was removed (SOG-0728). The watch file is one file of the module's folder, importing its shared code with the same specifiers as the module itself; keep its heavy imports DYNAMIC: it is loaded on every page. The file may export `meta` ({ reads, writes, launcher }) for the data prefixes of its ctx. The frame imports it ONCE per page, in ALL applications (also where the module is not part of the application), and calls `export function start(ctx)` / `export async function start(ctx)`. `ctx` is the module's ctx with the life of the PAGE (`ctx.live.watch`, `ctx.data.watch`… are never cut by an unmount) plus `ctx.go(address)` (`'#module?query'` of a module or a screen of THIS application; `false` otherwise, nothing moves) and `ctx.has(id)` (is this module in this application?). A `start` that throws or rejects is said in the console and disturbs nothing. Nothing is drawn by a watcher: it speaks through `ctx.notify`, `ctx.dismissNote` and its status file.
- **The line of the flight in the Status block** (SOG-0617): a line of `cache/<module>/status.json` with `flight: true` is ranged right after « Vol en cours › Carte »; the `go` is an address (`#fuel?focus=mission`) valid in the current application, else the line is shown without a way.
- `ctx.atc` (SOG-0381 lot 2): the layer « Contrôleurs en ligne » and its one reader. `want(on)` / `wanted()` (the pilot's switch, kept on the device); `last()` → `{ at, items, ok: { ivao, vatsim }, net: { ivao, vatsim } } | null` (items as `atcParse` gives them; `net[r]` = `{ state: 'ok' | 'big' | 'tooBig' | 'broken', bytes, cap }`: a `tooBig` network has no item and `cap` is its launcher's limit in bytes, `bytes` the size of a body read; the watcher says `big` and `tooBig` itself, the Map writes no note for them); `on(cb)` → release (called after each read); `announcer()` → release (the module draws the layer and says its own entries: the frame then reads for it and stays silent); `told.has(key)` / `told.add(key)` (what was already said, shared with the frame's watcher, emptied when the flight changes). The release functions are also called when the module's life ends. A module no longer fetches the streams itself.
- `ctx.live.sourceName` (SOG-0617): the proper name of the source of the position (`'X-Plane'`, `'Little Navmap'`, `'GPS'`, `'IVAO'`, `'VATSIM'`), `''` without one; the same in the four languages.
- `ctx.memoryOnly(what, e)` (SOG-0607): declares « a work held in memory only » (a draft that could not be written) and returns the function that releases it. `what`: `{ fr, en, de, es }` (or the four texts), the name of the work (« route de la carte », « brouillon de la mission »); `e`: the error of the refused write (the frame reads the cause from it: it decides where the line of the Status block leads — Offline data if the storage is full, the diagnostic otherwise). A third argument `{ say: true }` (SOG-0828), for a write the pilot has just asked for by a gesture: the frame also says its own sentence at once (« Travail non gardé : {what}. Il sera perdu si la page se ferme. » then the cause, the note of the header pill), and withdraws it at the release; call `ctx.writeFailure(e, …)` too, so that « the detail is in the diagnostic » holds. While a declaration holds the frame shows it: the ⚙'s dot in the error red, a line « Travail non gardé : {what}. Il sera perdu si la page se ferme. » first in the Status block, and beyond 760 px the header pill « Non gardé »; all go, without a reload, when you release. While at least one declaration holds, the browser's own warning (`beforeunload`) is armed on closing and reloading; with none it never is. The frame asks nothing at a change of module and the unmount of a module does not release: release when a write is CONFIRMED (calling the function twice is harmless).
- `ctx.ask(text, { ok, cancel, danger, focus, sections, note })` (the ergonomist's rule, 23 Dec 2026): a question that DESTROYS or OVERWRITES (the « ok » gesture loses something) passes `danger: true`: the FILLED button is « no » (the one that loses nothing), « ok » is an outline, the start is on « no », Escape and a tap outside the box answer « no ». `focus: 'no'` alone only moves the start (old form, kept; prefer `danger`). The buttons and their wiring are in `frame/lib/ask_body.js`.
- **A note with an action on a phone** (N271, 24 Dec 2026, case K3070): `notify(text, kind, { action, source? })`. One note at a time stays on a standing phone (`cap() = 1`, SOG-0131); the order is the order of arrival. An INFORMATION note yields to a note with an ACTION (it goes back to the head of the queue, counted, read again: never thrown; an error and a gesture note are not moved), and an information note never takes the place of an action note. `source` (optional: « base », « mission »…): an older action note of the SAME source (shown or waiting) gives way to the new one. The chip « +n » appears on a standing phone as soon as an action note is around (shown or waiting; information notes alone: no chip, A504); it sits above the note in the pile anchored at the bottom, so it moves neither the shown note nor its button, and it takes no touch.
- `ctx.dismissNote(key)` (SOG-0600): removes the floating note of that `key` (the `key` given to `notify(text, kind, { key })`), shown or waiting in a phone's queue; nothing if it is gone. A module uses it to withdraw a note that no longer holds (« no real position » when the position arrives). `ctx.notify(text, kind)` (on a phone, up to 760 px, **one note at a time**: the others wait, an `err` goes in front of an information, a note with an action never blocks the queue; SOG-0131; every call is announced by the window event `frame-note`), `ctx.ask(text, { ok, cancel, sections, note })` (titled groups of lines, SPEC § ctx), `ctx.askText(text, { value })`: the frame's notifications and question
  windows.
- The header's application name is the frame's (a button that switches application, SPEC § 3.1): a module never writes
  into `#fApp`, `#fAppIco` or `#fName`; on a phone its `meta.title` takes the name's place by itself (rule 16). The notes rise above your sticky result bar by themselves when it has the class `.f-bar` — or the attribute `data-f-foot` for a foot that is not a `.f-bar` (the missions workshop's `.ms-atfoot`, SOG-0517; A354) — and sits in the
  lower half of the window: never restyle `.f-notes` from a module, and never put a button where a note rises.

- `data.watch(prefix, paths => …)`: called after a synchronisation, after a write in this tab or in another tab. Re-read
  what you show; do not assume who changed it.
- `data.onStatus(s => …)`: synchronisation state, for a module that shows it (the frame's own control usually does).
- Conflicts are handled by the frame: the loser is kept and the frame signals it. A module does not ask the user.

### 6.1 Addresses between modules (`ctx.query`, `ctx.consume`)

Modules ask each other things only through the address (no event between modules): the asking one sets `location.hash`
(`location.replace` when the request must not stay in the history), the frame mounts the named module with `ctx.query`.

- **The choose pane's model** (`frame/lib/pane_model.js`, 30 Oct 2026, refactor R-M1 of § 10.33; the Map's `choose.js` renders it):
  `paneModel(input, state)` → `{ choice, groups, subs, rows, summary, focus, frame, empty }`, pure (no DOM, no translation: every
  text is a code the module writes); `input` `{ side, icao, records, runways, ad, at, cur, route, wind }` read once, `state`
  `{ sel, pend, open: { focus, last, more }, hl }` the pane's only state; the gestures as pure reducers `panePick`, `paneFold`,
  `paneGoto`, `paneHl`; the one way back `paneReturn(side, state)` (`#fuel?focus=…&rwy=…&star=…&app=…&apptrans=…`). It reads
  `procedures.js` and `wind.js`. Bench `frame/lib/test/pane_model.html` (D82).
- **`ctx.consume(...keys)`** (29 Oct 2026) gives the values of those keys from `ctx.query` and removes them from the address in
  one write (`history.replaceState`: no `hashchange`, the module is not mounted again). A consumed request is therefore
  replayed neither by a reload nor by Back. `with`, `from` and `pane` belong to the frame and are never removed; in a pane
  the address is not the module's own: nothing is rewritten. Consume a request as soon as you have applied it; a key you
  only read for drawing (`view`) stays.
- **The keys in use** (one row per key; a new key is added here by the module that reads it, in the same commit):

| Address | Who sets it | Who reads it | Rule |
| --- | --- | --- | --- |
| `#<module>?with=<module>` | the frame (dual view) | the frame | the pane beside; kept in `device/layout.json` |
| `#<module>?from=<module>` | the asking module | the frame | the header's « ← <module> »; never consumed by a module |
| `#help?m=<module>&a=<anchor>` | the frame (« ? ») | the help screen | the chapter and the paragraph |
| `#fuel?view=sheets` | the frame (popover) | fuel | a view, not a request: not consumed |
| `#fuel?mission=<id>` | missions (« Préparer ce vol ») | fuel | the flight of the mission (modules/missions SPEC § 4): read once the current flight is known, a started flight refused, a route replaced only after the question; consumed |
| `#fuel?focus=route\|dep\|arr` | the map (« Modifier la route », « Changer ») | fuel | the step or the field to show; consumed |
| `#maps?choose=arr\|dep&icao=<OACI>` | fuel (« Sur la carte ») | the map | the choice mode (§ 10.23 of the coordination); consumed |
| `#fuel?focus=dep\|arr&rwy=…&sid=…&star=…&app=…&apptrans=…` | the map (the choice mode comes back by `location.replace` with every key of the side in one trip, § 10.30: lower case, id or `none` = « Aucune », a missing key = family untouched, no SID / STAR transition) | fuel | the proposal, checked against the flight's aerodrome and applied as a choice made in Fuel, one write and one change line; consumed together with `focus` |
| `#report?from=flightlog\|fuel\|maps` | flightlog, fuel, the map, the Status block | the frame, report | with `pilot/handoff.json` (the hand-over) |
| `#maps?mission=<id>&map=<file>` | flightlog, links | the map | a mission's map |
| `#maps?tune=1` | Settings › Administration | the map | the tuning page |
| `#settings?join=…`, `?config=…`, `?card=…`, `?import=…`, `?offline=…` | invitations, links, the frame | Settings | Settings' own keys |
| `#flightlog?debrief=<key>` | report, mission tracking (SOG-0921) | flightlog | the debriefing of that flight (the key of « Mes vols »: date | callsign | registration | departure time HH:MM, as written in the report or the log; the older form without the time is still read, the first flight that matches); consumed; an unknown key shows the list (SOG-0894 L2) |
| `#hello?note=…` | a link (example) | the example module | shows `ctx.consume` |

### 6.2 The pelican sites (`ctx.aerodb.pelicandromes`, SOG-0521)

A module that needs the pelican sites (Missions' workshop, the map) asks the frame: `await ctx.aerodb.pelicandromes({ country?: 'fr', near?: { lat, lon, radius_nm? }, limit? })`. **It never reads `data/pelicandromes/<country>.json` itself** (the file is published by the job `pelican/import`; it is an untrusted input and AeroDB is the one reader). The answer is frozen: `{ ok: true, country, datum: 'WGS84', note, total, count, rejected, sites: [{ name, icao, category, lat, lon, cap, status, country, distanceNm? }] }` (`cap`: the orientation of the berthing, an integer from 0 to 359, `null` when unknown), or `{ ok: false, reason }` with `reason` one of `country` (not two lower-case letters), `near`, `absent` (not published, not read: the next call reads again), `too-large`, `invalid`. `lat` / `lon` are the **loading positions**, checked by hand: show the `note` wherever they are shown, never use them for real navigation; set the texts with `textContent`. The contract, the bounds and the reading guards are in `frame/aerodb/INTEGRATION.md` (« The pelican sites: `pelicandromes()` »); case K398.

### 6.3 Kept pages (`meta.keepAlive`, `suspend()`, `resume()`, `ctx.signal`; SOG-0874 cause 4)

A page that costs a lot to build (Préparer, the Carte) need not be built again each time the user comes back to it. A module may ask the frame to **keep** its page:

```js
// meta.js
export const meta = { id: 'fuel', /* … */ keepAlive: true };
// module.js
export function suspend() { /* stop everything this page runs by itself */ }
export async function resume(ctx, { query, changed, away }) { /* re-read the CURRENT values and put them in place */ }
```

What the frame does:

- **Leaving** (another module is shown): instead of `unmount()` and emptying the view, the page is *suspended*: taken out of the view whole (nodes, folds, fields, drafts), `suspend()` is called, the frame holds the notices of the module's data adapter (`ctx.data.watch`, `ctx.data.onStatus`) and of `ctx.live.watch`. A page is kept only if it was mounted to the end (a page still mounting when left is aborted, as before) and if the module exports both `suspend` and `resume`.
- **Returning**: the page is put back at once (no import, no `mount()`), the held notices are delivered in one go (the changed paths of each watcher, merged; the last missed live fix), then `resume(ctx, { query, changed, away })` is called with a fresh `ctx` (for `ctx.consume` and `ctx.query` of this address), the list of the paths changed meanwhile and the milliseconds spent away. `resume()` re-reads the CURRENT flight and values and changes them **in place**: it does not redraw the page. The frame restores the scroll.
- **A suspended page does nothing.** What the frame can hold, it holds (the data notices, the live fixes). What the module started itself (timers, intervals, window or document listeners, a `ctx.live.want`, requests in flight, a watcher on a map or a socket) is what `suspend()` stops, and `resume()` restarts. A page that does something while hidden breaks the rule (case A475 measures that nothing is written into the hidden page).
- **Dropped for good** (the module's `unmount()` is then called): when more than `KEEP_MAX` pages are kept (2 on a phone of 760 px or less, 3 elsewhere; the one left longest ago goes first), when the settings that the page was built with change (identity, language, level, company: the same signature that remounts the current module), when the new version is loaded.
- **The question before leaving** (`ctx.unsaved`) is not asked when the page is kept: nothing is lost by leaving it. The browser's warning at closing the tab still counts it.
- **The pane** (a kept module shown beside another, the Carte pane of Préparer at 1200 px): suspended and resumed the same way when the page changes; closed by the gesture (×, the toggle) it is unmounted for good.
- **`ctx.signal`** (every module, kept or not): the signal of the life of this mount, aborted at `unmount()` or when the mount is left before its end, never by a suspension. A module passes it to its requests and checks `signal.aborted` after each `await` of `mount()`: an abandoned mount launches nothing more. A request that must stop at a suspension takes its own `AbortController`, which `suspend()` aborts.

What a module does with it: `modules/keepdemo/` is the smallest example (dev workstation only, case A475, pane case A476). Memory: a kept page costs what it holds: measured on the bench, Préparer ≈ 5 MB of JS heap and ≈ 550 DOM nodes, the Carte ≈ 5 MB and ≈ 130 nodes **plus its WebGL context and tiles outside the JS heap** (not measurable here): the Carte should release its map in `suspend()` (or not ask to be kept) on a phone.

**Three things the frame does for a kept page (SOG-0874, 10 Dec 2026; cases A480, A481, A482; found by Features plugging Préparer and the Carte on kept pages).**
- A kept **fixed view keeps its overlay layer** (`ctx.overlay`, § 9.3): the `.f-overlay` with its buttons stays with the suspended page (same nodes, same observers) and is given back at the resume, whose `ctx.overlay` is the same layer — never a second one. It is dropped only when the page is dropped for good.
- **The pane beside a page is never one of the kept nodes**: it is suspended or unmounted by `closePane`, and mounted again by the address (`?with=`) at the return.
- The **« How to use » card** (the help chapter's way back, `data-help`) is drawn again at a resume when the pilot put it back meanwhile, once.

### 6.4 Report a problem filled in by a screen (`ctx.reportProblem(seed)`, SOG-0878)

A screen that sees something wrong (the fold of the warnings of Préparer saying one thing while the quote says another; the Carte in its third state) can open the Signaler screen with a draft already written:

```js
ctx.reportProblem({ kind: 'bug', title: 'Warning contradicts the quote', text: 'The fold says « enough fuel » while the quote says the opposite.', airfield: 'LFRN', screen: 'fuel' });
```

- `text` is required (a call without text does nothing and returns `false`); `kind` (`bug`, `regression`, `ergonomics`, `performance`, `request`), `title`, `airfield` (an ICAO code of four letters) and `screen` (one of the screens Signaler knows; by default the module that calls) are optional. The call returns `true` when the screen opens.
- **The text never goes through the address.** The frame keeps the seed in memory (bounded, taken **once**, valid one minute) and opens `#signaler?draft=1`: the address only says « open the draft ». The Signaler screen takes the seed, cleans it (the same cleaning as a typed text: hidden characters, bounds of 80 and 5000 signs) and puts it into its **fields as values** (never as HTML): the pilot **reads it and changes it**, it is saved as a draft like a typing, and **nothing leaves without the pilot's « Send »**. The origin screen is the one named (or the module that called) and shows on the « Noted » line; the airfield is the first line of the text (« Airfield: LFRN »), so that the pilot sees it, keeps it or removes it, and the report format does not change.
- A draft already begun is kept: the proposed text is added below it (and a floating notification says so); the kind and the title of the pilot stay.
- **A caller never puts a token or a local path in `text`** (nor in `title`): the pilot reads the text, but he can send it without thinking about it. Put what the pilot needs to describe the problem (the screen, the state, the figures shown), never a key, a token, a file path of the device or a link carrying one.
- Case A478.

## 7. What a module must not do

- No `fetch` at all (use `ctx.net`), no `localStorage` or IndexedDB of its own (use the `cache` policy), no token
  handling, no global style sheet.
- No reading of `sia/base/` or `AircraftDB/`: use `adapter.aerodb` (frame/aerodb/INTEGRATION.md).
- **`ctx.unsaved(() => bool)` — a guarded exit** (SOG-0458): a module that holds work not yet saved gives the frame ONE function, and the frame asks it at the moment the user leaves: `ctx.unsaved(() => form.isDirty())` (no flag beside it; one that throws counts as « nothing changed »; `ctx.unsaved(null)` takes the declaration back). While it answers true, EVERY change of screen asks the frame's question — the menu of the suite, « Back » and « Forward » of the browser, another module's link, and a change of address inside the same module (`#missions` → `#missions?atelier=…`, which is a remount): « Quitter sans enregistrer ? Les changements seront perdus. » — « Quitter sans enregistrer » / « Rester » (four languages, the words of the missions workshop, SOG-0454; one text, the frame's: a module does not give its own). A module that navigates itself after saving, or after its own question, makes the function answer false first: no second question. Stay: the history goes back to the entry that was left (Navigation API `traverseTo`: the same entries, the same position, so a second « Back » asks again and « Forward » leads nowhere else); the module stays mounted and intact, it is not mounted again. Leave: the requested address is routed as usual. The browser's warning when the tab is closed or the page reloaded (`beforeunload`, the browser's own text) is armed only while the function answers true. The screens laid over a module (help, roadmap, settings) do not unmount it: no question. The declaration falls with the unmounting (`life`): nothing to disarm. Limit: a browser without the Navigation API puts the address back by `replaceState`, which rewrites the entry it had gone to (one entry fewer in the history; nothing else). An address that LEAVES the document (a module of another application, `APP.elsewhere`; a moved screen) asks the same question BEFORE the redirect (A301, found by « Création »). **`ctx.askLeave()`** gives a module the same question — the same words — as a promise of `true` when the user leaves: a module's own « Annuler » uses it instead of copying the texts (and makes its function answer false before it navigates, so the question is asked once). A module that keeps a DRAFT on the device (nothing is lost by leaving) passes `{ kept: true }` — `ctx.unsaved(fn, { kept: true })` and `ctx.askLeave({ kept: true })` — and the question says so: « Quitter ? Vos changements restent en brouillon sur cet appareil. » — « Quitter » / « Rester » (four languages; SOG-0486, A313). `SogFrame.unsaved()` says whether a module has declared changes (diagnostic, tests). A264, A301.
- **A screen that stays open on a document: `heldDoc` (`frame/lib/held_doc.js`, 30 Dec 2026, the ergonomist: « no fix of one module », the rule of EVERY form that stays open — the report, the mission workshop, the aircraft sheet).** Without it, a form open on a document does not know that the data layer changed the file under it (a synchronisation that pulled or merged it, a resolved conflict, another tab): it keeps showing the losing version, and « Save » writes it over the winner without a question. The rule, with its words once in the tool (four languages, no document name): (1) `const doc = heldDoc(ctx, path, { apply, dirty, text })`, `await doc.ready` — it keeps the version READ (value, text, date); (2) the document changes elsewhere (`ctx.data.watch`): a form NOT modified and with no field in focus is reloaded through `apply(value)` and says « Changed on another device: the latest version is shown. » (an ordinary note); a field in focus waits for its exit (nothing while typing); a MODIFIED form (`dirty()`) is not touched: a warning note « … while you were typing. » with « Reload », which goes through the frame question (« Your input will be lost. », « Cancel » in front); (3) saving goes through `doc.save(next)`, a CONDITIONAL write (`ctx.data.put(path, value, { expect })`: the kept copy must still be the one that was read — its `updated_at`, or `{ text }` for a text document without a date such as a YAML file) and, when refused, the frame question « Changed on another device since it was opened. Saving replaces the other version; it stays available (conflicts). » — « Save my version » / « Cancel » (« Cancel » in front); « Save my version » (`save(next, { override: true })` skips the question when the module already asked it) writes AND files the replaced version in the conflicts (`put(..., { expect, override: true })`, one transaction: readable and restorable on the conflicts screen as « Set aside: another device's version »). A JSON whose date did not change gets a fresh `updated_at`. `save(next, { override: true })` is for AFTER the question only (the module already asked the user): `override` always writes and files the version it replaces in the conflicts, so a module calling it for an ordinary save would flood the conflicts and the synchronisation button; `print` walks the whole text: read it when the draft is written, not on every keystroke. A document DELETED elsewhere asks its own question (« Deleted on another device since you opened it. Saving creates it again. », four languages in the tool) and « Save my version » really writes it, nothing filed; another version with the SAME data and another date (updated_at aside) asks nothing and the save goes through; a resumed draft keeps the print of the version it started on (`print` stays `since` until reloaded or saved), so leaving and coming back warns again. A document deleted elsewhere while the form is untouched calls `apply(null)` and says nothing (no « latest version is shown »: the module says its own « no longer exists »); while the form is being edited, the warning reads « Deleted on another device while you were typing. Saving creates it again. » (once, no « Reload »: nothing to reload, the user saves — which recreates it — or leaves by the form's exits). The pending write names the module of the adapter that wrote it (`ctx.data.put` stamps `module` from the adapter id: the queue list shows « missions », « report »…; heldDoc passes nothing more). A DRAFT taken up (a form left with an edit, then reopened): store `doc.print` (a short fingerprint of the held version) in the draft and give it back as `heldDoc(..., { since })`: if the document no longer has that fingerprint the warning « … while you were typing. » shows at once and `save()` asks the replacement question (« Save my version » files the version that arrived); without `since` nothing changes. `doc.stop()` at `unmount()`. A data layer that ignores `expect` (a bench) writes as before: no protection, nothing else. Limits: `expect` compares the copy of THIS device (queue, then cache), not the remote repository: it protects against what has already arrived here; what is not pulled yet is settled at the merge, as before. Bench: `frame/store/test/index.html` (case A53).
- No native dialog (`alert`, `confirm`, `prompt`).
- **No assumption that `mount()` finishes before `unmount()`.** The frame runs one navigation at a time (`navSeq`): a
  new address during your `mount()` calls your `unmount()` at once, and your `mount()` then goes on with a section that
  is no longer on the page.
  - So `unmount()` must work at any point of `mount()`: stop timers and watches you have started, and set a flag.
  - After each `await` of `mount()`, stop if that flag is set (or `el.isConnected` is false), and write nothing more.
  - The frame itself writes nothing for a mount it has given up.
- No call to the launcher with `fetch`: declare `meta.launcher` and use `ctx.launcher` (§ 15.1). The debt noted on
  28 Oct 2026 (Settings' `setup()`, `frame/aerodb/lnmperf.js`) was closed the same day by lot D0.

## 8. Trying a module

Add the module to `APP.modules` in `frame/app.js` and open `frame/index.html` (served by the launcher, or by
`python frame/store/test/fake_github.py`, which serves the whole repository on port 8790). With no usage ticked on the
device screen (⚙), everything works on the device and nothing is sent. To try synchronisation, run
`python frame/store/test/fake_github.py` (standard library) and point the github transport at
`http://127.0.0.1:8790/api`, as `frame/store/test/index.html` does.

## 9. Tabs (the phone's bottom bar) and the fixed view

### 9.1 `APP.tabs`

On a phone (760 px or narrower) the frame draws a bottom tab bar instead of a menu; on a screen the left rail lists every
module as before. The bar is declared by the frame, in `frame/app.js`, next to `APP.modules`. **A module never writes
it**; it reads at most `ctx.tab`.

```js
APP.tabs = [
  { id: 'prepare',   label: ['Préparer', 'Prepare', 'Vorbereiten', 'Preparar'], icon: 'fuel', modules: ['fuel'],
    views: [{ id: 'sheets', module: 'fuel', query: 'view=sheets', label: ['Fiches', 'Sheets', 'Datenblätter', 'Fichas'], icon: 'file' }] },
  { id: 'maps',      label: ['Carte', 'Map', 'Karte', 'Mapa'],                  icon: 'map',  modules: ['maps'] },
  { id: 'report',    label: ['CR', 'Report', 'Bericht', 'Informe'],             icon: 'edit', modules: ['report'] },
  { id: 'flightlog', label: ['Vols', 'Flights', 'Flüge', 'Vuelos'],             icon: 'list', modules: ['flightlog'] },
  { id: 'weather',   label: ['Météo', 'Weather', 'Wetter', 'Meteo'],            icon: 'cloud', modules: ['atmosphere'] }
];
```

**Settings is not in the bar** (§ 7.1 rule 14, 24 Oct 2026, 22:15): it is the ⚙ of the header, which also carries the
state badge (§ 10). The bar is Préparer · Carte · Météo · CR · Vols. The `screen` key (a tab that opens a frame screen)
stays supported by the code but no tab uses it today.

- **`id`**: the tab. **`label`**: one word, four languages. **`icon`**: a name of `frame/lib/icons.js` that has a filled
  variant (`svg(name, { filled: true })`; today fuel, map, edit, list, cloud, settings).
- **`modules`** (a group) or **`screen`** (a frame screen, `settings`): a tab is one or the other.
- **`views`** (optional, with `modules`): views of a module of the group, each `{ id, module, query, label, icon }`
  (`query` is the address's query: `view=sheets` gives `#fuel?view=sheets`). A view has **no tab of its own**, only a row
  in the group popover, after its module's row. This is how the performance sheets are reached from Préparer: they are a view of
  the fuel module (its Quote / Sheets switch), not a module.
- **A tab is a group of modules.** It stays selected while any module of its group is shown. Touched, it opens the last
  module of the group shown in this session, otherwise the first one visible at the device's level.
- **A module id that is not registered in `APP.modules` is skipped without a word** (`atmosphere` until its module is
  added; a tab whose modules are all absent or hidden by the level disappears from the bar). The code works with the
  module registered or not.
- **A module in no tab** (`website`, `hello`) selects no tab and stays reachable by its address (`#website`) and in the
  rail on a screen.
- **Group popover (no row of sub-tabs)**: when the group has two or more rows (modules registered at the device's level, and
  their `views`), a **second touch on its active tab** opens a small popover above the tab (`.f-tabpop`; one 44 px row per
  module or view, its icon and the verb of `APP.modules[].label` or of the view, the current one `aria-current="page"`; a
  view row carries `data-view`). Préparer thus lists **Carburant · Fiches**. A touch on a row switches (`#fuel`,
  `#fuel?view=sheets`); a touch elsewhere, Escape, a scroll, a resize or a change of address closes it. The current row is
  read from the address (a module that changes view by a button of its own without writing it in the address, as Fuel's
  Quote / Sheets switch, is not followed). The tab has `aria-haspopup` (and `aria-expanded` while open). On a tab with a
  single row (Carte, CR, Vols, Météo) the second touch does nothing. **There is no
  row of sub-tabs above a module** (it used to take 56 px and a margin above a fixed module's map, 24 Oct 2026): a module
  must not draw a row of its own to reach its siblings; its internal tabs (Fuel's Plan / Sheets) stay its own. Nothing
  about it reaches a module: `ctx.tab` is all it knows. On a screen the rail lists the modules.
- **`ctx.tab`**: the id of the tab that groups the module (`'prepare'` for fuel, `'weather'` for atmosphere), `null` if none. For a
  module that wants to know its group; it never opens or changes a tab.
- **Landscape on a phone (`html.f-land`)**: when the window is wider than high, under 1024 px **and no higher than 500 px** (a phone turned: SOG-0274, 12 Nov 2026; a touch window of 900 × 700 is no longer one and has the 56 px icon rail of the left bar; a small
  tablet turned in landscape is not either; Safari does not honour the manifest's portrait lock), **without a precise pointer that hovers** (a computer's
  window wider than high keeps the computer's rail, 30 Oct 2026), the frame sets `<html class="f-land">` (and
  removes it, one write when the value changes, on `resize` / `orientationchange`; `frame-orientation` is fired on
  `window` after, `detail: { land }`). The bottom bar then becomes a **rail of icons at the left edge**: `--f-rail-w`
  (44 px) wide, full height under the header, the same five entries, **no label** (each `<a>` carries the label as
  `aria-label` and `title`), the same popover on a second touch, opened **to the right of the rail** (first row facing the
  icon, the caret at the left). The header stays (57 px); `--f-tab-space` is `0` and the view takes `100vw − --f-rail-w` at
  the right of the rail; the 210 px rail of a screen is not shown. The device's safe areas (notch at the left or right,
  home indicator) are left free. A module does nothing for it: it never reads the class, it measures its box.
- **A computer (`html.f-desk`)** (28 Oct 2026; one criterion since 30 Oct): exactly when the layout is the computer's, the
  rail with labels: the window is wider than 760 px and it is not a phone in landscape (`f-land`). The layout and the
  computer's design (Aqua) follow this one class: never on the icon rail nor on the bottom bar. Set before the first
  paint (`index.html`), then on `resize`, `orientationchange` and when the pointer changes (a mouse plugged into a
  tablet), one write when the value changes; `frame-desk` is fired on `window` after, `detail: { desk }`. It is for the
  designs and the frame's dress only (a design kept for computers, Aqua); a module never reads it either.

### 9.2 `meta.fixed`: the fixed, full-height view

A module that is a map plus a sheet (maps) declares `fixed: true` in `meta`. The frame then puts `class="f-fixed"` on
`<html>` while the module is shown (and takes it off for another module or a frame screen opened over it):

- the page does not scroll: `html, body { height: 100%; overflow: hidden }`, the body is `100dvh` high, a grid
  `header / view / bar`; the header stays at the top, the view takes all the rest, between the header and the bar (phone)
  or down to the bottom of the window (screen), **with no padding** (the module draws its own margins);
- the module's root (`section.f-module`, the `el` of `mount`) is `height: 100%; min-height: 0; display: flex;
  flex-direction: column`, so a map can take `flex: 1 1 0; min-height: 0` and a sheet a fixed height with
  `overflow: auto` under it. **This rule has no weight** (`:where()`): a module that wants another layout sets its own
  `display` on its root (`[data-module="maps"] { display: grid }`) and wins with no `!important`; a module that sets
  none keeps the column;
- no folded help panel and no welcome card below it (the "?" of the header opens the module's chapter, on a phone as on a
  screen, so a fixed module needs no help button of its own);
- **nothing between the header and the module**: no sub-tabs row, no padding, no margin; the module's top is exactly
  `--f-head-h` (the module draws its own margins);
- nothing else changes: `fixed` absent is today's page.

What the module writes (its own sheet, scoped to `[data-module="<id>"]`):

```css
[data-module="demo"] .map   { flex: 1 1 0; min-height: 0; }          /* the map takes what the sheet leaves */
[data-module="demo"] .sheet { flex: none; height: 34%; overflow: auto; } /* the data block scrolls inside */
```

`modules/hello` is not changed (it stays the plain example); to try `fixed`, copy it to a scratch module whose `meta` has
`fixed: true`, or intercept `modules/hello/module.js` as the frame agent's test did (`frame/DECISIONS.md`, 24 Oct 2026).

**Heights the frame gives** (CSS variables of `:root` in `frame/frame.css`; a module never copies their numbers):

| Variable | What it is | Value |
| --- | --- | --- |
| `--f-safe-top` | the top safe area of the device (the status bar of a phone, `env(safe-area-inset-top)`; 0 elsewhere), counted in the header (SOG-0716) | `0px` |
| `--f-head-h` | the header, one row at every width and state, plus `--f-safe-top` | `57px` + `--f-safe-top` |
| `--f-vh` | the window's height | `100dvh` (`100vh` where `dvh` is unknown) |
| `--f-view-h` | the height a fixed module may fill | `--f-vh` − `--f-head-h` (− `--f-tab-space`, the bar, on a phone) |
| `--f-split-h` | the main module of a dual view (`#maps?with=fuel`) | `--f-vh` − `--f-head-h` − 2 × 16 px (the view's margins) |
| `--f-pane-h` | the module in the pane (`#fuel?with=maps`) | the pane (`--f-vh` − `--f-head-h` − 29 px) − its 44 px close bar |

`--f-view-h` is **context-aware**: on `.f-view.f-split` it equals `--f-split-h`, inside `.f-pane` it equals `--f-pane-h`.
`height: var(--f-view-h)` is therefore right in the plain fixed view, in the split main and in the pane.

- **The frame already applies them to a module that declares `meta.fixed`**: in the split main (`html.f-fixed .f-view.f-split >
  .f-module`) the root is `--f-split-h` high; in the pane the frame marks the module's root `data-fixed` and
  `.f-pane > .f-module[data-fixed]` makes it `--f-pane-h` high (a flex column, like the plain fixed view). So the pane
  and split cases need no height of the module's own: a module that copied `100dvh − 86 px − 44 px` or `100dvh − 57 px − 32 px`
  can drop both. Its own `height` or `display` still wins (the rules have no weight).
- A module that is not `fixed` gets nothing: its pane has the natural height of its content (the pane scrolls beyond
  `--f-pane-max-h`).
- **A fixed module may import the sheet primitive** (`import { createSheet } from '../../frame/lib/sheet.js'`, § 11): the
  three-position block under the map, with its heights from `--f-sheet-*` as parts of the module's root, so it follows
  `--f-view-h` in the plain view, the split main and the pane with nothing of its own.
- The header is exactly `--f-head-h` in every state, so these numbers hold after Settings, help or a module's "←".
- **Landscape on a phone (`html.f-land`)**: nothing to change in a module. The window is wider than high, so `--f-view-h`
  is `--f-vh` − `--f-head-h` (`--f-tab-space` is `0`: the bar became a left rail, § 9.1), i.e. 333 px on a 390 px high
  window, and the view starts at `--f-rail-w`; `--f-split-h` and `--f-pane-h` are unchanged (split view and pane exist from
  980 px only). A module that uses the sheet primitive (§ 11) gets a **row**: its map (the child that grows) at the left, the
  sheet as a column at the right, both at the height of the view.

### 9.3 Overlay layer (`ctx.overlay`): the buttons over the map

The only controls allowed between the header and the data block of a fixed module are **buttons laid over its map**
(user, 24 Oct 2026, 14:00 and 14:05; `docs/technique/V3_SPECIFICATION.md` § 7.1). No toolbar line, no info line, no
row of tabs above the map. The frame gives every fixed module a layer for them; the module puts its buttons in it and
draws nothing of its own for placement.

```js
// in mount(el, ctx) of a module with meta.fixed
const ov = ctx.overlay;                       // null for a module that is not fixed
ov.button({ icon: 'edit',   label: ctx.t(TX.edit),    onClick: toggleEdit, pressed: false });    // right column (default)
ov.button({ icon: 'target', label: ctx.t(TX.recentre), onClick: recentre });
ov.button({ icon: 'layers', label: ctx.t(TX.layers),  onClick: openLayers, side: 'left' });       // left column
ov.right.append(myOwnElement);                // anything else: a chip, a select (give it .f-ov-btn to get the look)
ov.over(mapEl);                               // optional: the element to cover (see below)
```

**What the module provides**: for each control, an `icon` (a name of `frame/lib/icons.js`) and a `label` (four languages,
through `ctx.t`): the label becomes the button's `title` **and** `aria-label` (icon only, no visible text), `onClick`,
and `pressed` when it is a toggle (written as `aria-pressed`; the module keeps it up to date with
`btn.setAttribute('aria-pressed', …)` and swaps the icon with `btn.innerHTML = svg(name)` or text with
`btn.title` / `aria-label`). `button()` returns the `<button class="f-ov-btn">`. A module that already draws its own button
adds the class `f-ov-btn` to it and appends it to `ov.left` or `ov.right`.

**What the frame does**:

- `ctx.overlay` = `{ left, right, button(opts), over(el), refresh(), full }`: `left` and `right` are the two column elements
  (flex columns, 8 px gaps, 8 px from the edges). The layer (`.f-overlay`) is a sibling of the module's root in the view,
  not a child: a module that rewrites `el.innerHTML` never wipes it. It is removed with the module.
- **Placement**: the layer is laid, in pixels, exactly over the module's map area: by default the first child of its root
  that grows (`flex-grow > 0`, at least 40 px high), otherwise the first visible one; `ov.over(el)` names the element
  instead. It follows that element's size (the sheet moving, the window resizing, the full screen) and the root's children
  (a map added after `mount`); it is hidden while no element qualifies. **The layer is the map's size, so a column never
  overlaps the sheet**; if the right column is taller than a low map it wraps to a second column on its left.
- **`.f-ov-btn`** (`frame/design/primitives.css`): 44 px visible round button (a square in a design with `--sog-radius: 0`),
  the hit area reaches 48 px (the 2 px around it), `--sog-surface` at 92 %, a hairline, a light shadow, `aria-pressed="true"`
  tinted with the accent; the icon is 22 px. Its rules weigh three classes: the designs' button rules do not reach it.
  The layer lets map gestures through; only the buttons take touches.
- **`hidden` is respected**: `.f-overlay button.f-ov-btn[hidden] { display: none }` (`primitives.css`) weighs more than the
  button's `display: inline-flex`, so a module shows and hides a button with `btn.hidden = …`, no rule of its own. Icons a
  module may need beyond the menu's: `cloud`, `undo`, `move4` (four directions; `move` is the vertical double arrow) in `frame/lib/icons.js`.
  **`overlay`** (9 Dec 2026, SOG-0850): two offset squares, the one behind dotted — `svg('overlay')` for « Superposer » (outline), `svg('overlay', { filled: true })` for « Retirer » (the front square filled, the dots kept); one name, the filled-variant mechanism of `fuel`, `map`… Case A455.
- **Full-screen button**: the frame appends it itself to the **right** column of every fixed module (not in a pane), and
  keeps it the last one visually (`order`) and in the keyboard order (`button()` inserts before it): § 9.4. A module neither
  draws nor handles it. `ov.full` is `true` while the page is in full screen.
- A module in a **pane** gets the layer too (a pane is a fixed module in a smaller place), without the full-screen button.

What a module keeps: what the buttons do, their icons and labels in four languages, where its map element is (`over`) when
it is not the first growing child, and what its controls become in a very low map (nothing: the frame wraps them).

**Landscape on a phone (`html.f-land`)**: the layer is still exactly the map's box, which is now the whole height of the view
(333 px on a 390 px high window) at the left of the sheet's column. The two columns stay on the map (left: Layers; right: the
module's buttons, the full-screen button last) and **do not double up at this height**: the gap between buttons goes from 8
to 4 px before the column wraps, so **six** 44 px buttons fit in 333 px and a seventh wraps to a second column (Edit mode of
maps shows seven). Nothing to write in a module.

**Moving a module over** (maps, atmosphere; each in its own lot): the toolbar line, the information line and the title row
of the data block leave the column; Edit, Recentre, the mode and Load become `ov.button()`s (right), Layers goes `side: 'left'`,
the flight selector goes inside the Layers panel, the flight summary becomes the sheet's grip text, the Profile · Weather
choice two small icon chips at the right of the grip row (V3_SPECIFICATION § 7.1). A module that still draws a toolbar line
keeps working: the layer then covers its map and the frame's button sits at the right of the map.

### 9.4 Full screen (`html.f-full`)

The full-screen button of § 9.3 toggles `<html class="f-fixed f-full">`:

- **Phone**: the header and the bottom bar are hidden; the view takes the whole window. **Screen**: the header is hidden and
  **so is the rail** (judgement call: not folded to icons, so the map takes all the width); the view takes the whole window.
- **Heights**: `--f-head-h` and `--f-tab-space` are `0px`, so `--f-view-h` = `--f-vh` (less the device's safe areas, which
  the view leaves free: `env(safe-area-inset-top / bottom)`). A module whose root is `height: 100%` or `var(--f-view-h)` follows
  with nothing of its own.
- **Leaving**: the full-screen button itself (now showing `minimize`, label "Quitter le plein écran" / "Exit full screen" /
  "Vollbild beenden" / "Salir de pantalla completa", `aria-pressed="true"`); Escape (see **Escape** below). **There is no exit chip** (removed on 24 Oct
  2026: it duplicated the column's button since the modules' toolbars left, `frame/DECISIONS.md`); the right column
  starts at the top of the map.
- **Memory**: for the page's life (also while a frame screen is opened over the module, where the header comes back, and
  on closing it the module is full screen again); reset at a module change. Not the browser's Fullscreen API (absent from
  Safari on iPhone): the page itself fills the window.
- **What a module must do**: nothing but follow the size. After every change the frame fires `frame-fullscreen`
  (`detail: { on }`) and then a plain **`resize` event on `window`** (next animation frame), so a map calls `map.resize()` as
  it already does on a window resize; a `ResizeObserver` on the map box works as well. Pointer events, the sheet and the
  overlay buttons keep working; the page never scrolls.
- **Landscape on a phone (`html.f-land`)**: full screen hides the header **and the rail**; **the sheet's column stays** (full
  height, at the right) and the map takes everything else, from `0 / 0` (less the safe areas). Same button, same Escape, same
  `frame-fullscreen` and `resize`.
- **Escape** closes one thing at a time, the innermost first: **what the module opened** (a drawing's legend, a card, an
  editor), then the group's popover, then the frame screen opened over the module, then full screen.
  - A module that closes something on Escape calls `event.preventDefault()`: the frame then ignores that key press. The
    module listens on its own element or on `document`; the frame listens on `window`, so it always comes after.
  - When the frame uses the key itself, it calls `preventDefault()` too.
  - A question window of the frame (`ask`) keeps Escape for itself (it answers "no").

## 10. What the frame reads from modules' caches

The frame never calls a module; it only reads **cache records** a module publishes (policy `cache`: this device only,
never synchronised), through the data layer, as it reads the current flight. A module that publishes one declares the
prefix in its `meta.writes` with `policy: 'cache'`.

The lines of the **status block** (§ 10.2) and the badge of the ⚙ come from these records, from the sync state and from
`ctx.aerodb.state()`. The "i" button and its pop-up of 24 Oct 2026 (afternoon) no longer exist (rule 14).

### 10.0 `cache/<module>/status.json`: status lines a module publishes, ready to show

Any module may publish the lines it wants in the status block (and on the ⚙ badge). It writes them ready: the frame checks
them and shows them, and never knows a module's own formats. This replaces what the frame deduced from flightlog's
record (§ 10.1).

```json
{ "schema": 1, "updated_at": "2026-10-28T09:00:00Z",
  "lines": [ {
    "text": ["CR à écrire pour le vol du 23/10/2026 LFRS→LFML", "Report to write for the flight of 23/10/2026 LFRS→LFML",
             "Bericht für den Flug vom 23.10.2026 LFRS→LFML schreiben", "Informe por escribir del vuelo del 23/10/2026 LFRS→LFML"],
    "go": "#report?from=flightlog",
    "news": true,
    "handoff": { "to": "report", "family": "AIRBORNE", "values": { "navigation.dep": "LFRS" } } } ] }
```

- `text`: a row of the four languages (fr, en, de, es; one text is accepted), already formatted (dates included). A line
  without text is ignored.
- `go`: `#<module or frame screen>[?query]`, opened by a touch. Any other value (another site, `javascript:`…) is dropped,
  and the line is then shown without a link.
- `news: true`: a green badge on the ⚙ (something new). `attn: true`: an amber badge on a phone (asks for attention).
- `handoff` (optional): the hand-over the touch writes to `pilot/handoff.json` as it is. The frame adds only `from` (the
  publishing module), `source` (its label in the device's language), `at` and `fresh: true`. `to` must be a module of the
  application. Without `go`, the touch opens `#<to>?from=<module>`.
- At most 50 lines in all. The frame reads the file only from the device (never the network), and redraws when it
  changes (`watch` on `cache/`).
- The module rewrites the whole file when its lines change, and an empty `lines` when nothing is left.
- As soon as flightlog publishes its `status.json`, the frame ignores `pending.json` (§ 10.1). That reading is a debt,
  removed once flightlog has switched.

### 10.1 `cache/flightlog/pending.json` (written by flightlog, read for the status block) — replaced by § 10.0

```json
{ "schema": 2, "updated_at": "2026-10-24T10:00:00Z",
  "flights": [ {
    "date": "2026-10-23", "dep": "LFRS", "arr": "LFML", "registration": "F-ZBMC", "source": "website",
    "handoff": { "family": "AIRBORNE",
      "values": { "metadata.date": "2026-10-23", "aircraft.0.callsign": "…", "aircraft.0.type": "…",
        "aircraft.0.registration": "F-ZBMC", "navigation.dep": "LFRS", "navigation.arr": "LFML" } } } ] }
```

- One entry per flight **a report is still to be written for** (flightlog's own logic: reports saved, website log, network
  sessions; the frame does not duplicate it). `source`: `website`, `ivao` or `vatsim`. Absent file, no `flights` or an empty
  list: no line, no badge.
- Required per entry: `date` (`YYYY-MM-DD`, UTC), `dep`, `arr`. `registration` and `source` are informative. Entries
  without a valid date, `dep` or `arr` are ignored; at most 50 are read.
- **`handoff`** (schema 2) is what flightlog would hand to report for that flight: `{ family, values }` (`values`: mission
  paths as in `modules/flightlog/SPEC.md` § 5). A schema 1 entry has none.
- **What a touch on the line does.** With a `handoff`, the frame writes `pilot/handoff.json` (policy `cache`, the same
  record and policy as flightlog's own hand-over) through its data adapter:
  `{ to: 'report', from: 'flightlog', source: <"My flights" in the device's language>, at: <ISO now>, fresh: true, family,
  values }`, then opens `#report?from=flightlog` (report takes the hand-over at its mount, as for flightlog's own
  "Write the report", and the header shows "← My flights"). Without `handoff`, it opens `#flightlog`. `to: 'report'` is
  required by report (`takeHandoff`), whatever the brief of the day says.
- The frame redraws the badge and the status block when the record changes (`watch` on `cache/flightlog/`).
- The writer republishes the whole file when its list changes (`updated_at`); an empty `flights` when nothing is left.

### 10.2 The status block (top of Settings) and the badge of the ⚙

Rule 14 of § 7.1 replaced the header's "i" button and its pop-up. The same lines are now the **"Status" card that opens
the Settings screen**, and the badge sits on the **⚙ of the header** (`#fDevice`). The header of a phone is the name (or
"←"), "?" (`#fHelp`: the help chapter of the current screen, the Settings chapter when Settings are open) and ⚙; on a
screen `#fSync` and the rest stay as they were, without the "i".

- **Who draws it**: the frame, which has the state (`statusBlock()` in `frame/app.js`); `frame/settings/settings.js` places
  the card first (`ctx.status.html()`), then hands it back (`ctx.status.bind(card)`), after which the frame rewrites it
  when the state changes (one write, only if the content changed: a short signature in `data-sig`) until the card leaves the
  page. A module never draws it and has no part in it.
- **Lines** (`li[data-k]`, a `button.f-status-row[data-go]` when the line leads somewhere), in this order, each only when it
  applies: `flight` (flight started › Map, green), `report` (one per flight to report, "Report to write for the flight of
  <date> <dep>→<arr>", green; the touch writes `pilot/handoff.json` and opens `#report?from=flightlog`, or `#flightlog`
  without `handoff`), `who` (trigram not set, amber; leads to the Identity card), `base` (the three states of the
  aeronautical base, see below; leads to the Access card), `data` (synchronised n min ago · pending writes, or conflicts
  `#conflicts`, error, "on this device, nothing to synchronise"; amber for pending / offline / conflicts / error; leads to
  the Synchronisation card, else Usages), `launcher` (launcher host · sync state; Access card), `offline` (amber), `live` (the
  real position and the GPS switch, **phone only**: a screen keeps its header button), and last `version` (« SOG <git describe>
  · <commit date> », the suite's version, neither news nor attention, leading to the « About » card; 1 Nov 2026). The "Help for this screen" line is gone:
  the "?" of the header is that.
- **The suite's version** is written once: by the launcher (`GET /__setup/status` → `version: { version, date }`, `git
  describe --tags --always` and the commit date of the extracted suite, read again at most once a minute) or, on the site
  without a launcher, by `tools/build_pages.py` (`version.json` at the site's root, same form). The frame reads the
  launcher's, else `version.json`; neither (a working copy served flat), no line. It is the last line of this block, the
  head of the copyable diagnostic (`suite`), and the Settings' « About » card reads it as `ctx.version()` (`{ version, date,
  web }` or null; `web`: the public address of the code repository, `config/repository_tree` › `release.repository.web`,
  https only, or null — the card draws the repository and the report link from it). No footer.
- **Badge** (`#fDevice[data-badge]` green: something new, flight started or report to write, on every width;
  `[data-attn]` amber, **phone only**: trigram, pending writes, conflicts, sync error, offline, base; amber wins). The
  button's `title` / `aria-label` add "something to see" while either shows. The data line and "offline" are a state, not a
  news item: they never turn the badge green. The rules are those of the old "i".
- **Base line** (read from `ctx.aerodb.state()`, not from a module's record): once the base has been asked for, one line says
  its state when it is not ready: "Aeronautical database loading…" (no button) or
  "Aeronautical database not published in the data repository". With no access set (no launcher, no repository: the state `noaccess`) there
  is no line: absent is not failed, and the screen that needs the base says it is missing, once (the ergonomist, 15 Dec 2026). It follows aerodb's `state` event (a read starts or ends,
  the access changes); nothing is polled.

## 11. Sheet primitive (`frame/lib/sheet.js`)

A fixed module (§ 9.2) that is a map plus a block under it (maps, atmosphere) gets the block from the frame: **the
three-position sheet**. It is collapsed (its header line only), default or expanded; its header line is the handle. The
frame owns the code (`frame/lib/sheet.js`, pure of module state, no text of its own) and the look (`frame/design/primitives.css`,
neutral: `--sog-surface`, a hairline on top, a grip bar). The sheet **never knows what it contains**: the module draws the
title, the toggles, the ✕ and the content, and passes the texts.

```js
import { createSheet } from '../../frame/lib/sheet.js';

const sheet = createSheet({
  root, panel, head, grip,          // the four elements (below)
  pos: 'default',                   // 'collapsed' | 'default' | 'expanded' (a rank 0, 1, 2 is accepted too)
  ignore: '[data-close], .my-seg',  // what, inside `head`, must not drag or tap
  labels: (pos, i) => `${t('Height')} (${t(NAMES[i])})`,
  locked: () => editing,            // true: the pointer gestures are refused
  onChange: pos => keep = pos,
  onSettle: pos => map.resize()     // once the size has stopped (never while the sheet moves)
});
// -> { pos, set(pos, instant), settle(), stop() }
```

### The HTML the module provides

```html
<section class="f-module f-sheet" data-module="demo">            <!-- root: the module's root, a flex column -->
  <div class="map"></div>                                       <!-- flex: 1 1 0; min-height: 0 -->
  <div class="f-sheet-panel">                                   <!-- panel: sized by the primitive; direct child of root -->
    <div class="f-sheet-head">                                  <!-- head: the 44 px line, the drag handle -->
      <button type="button" class="f-sheet-grip"><b class="f-sheet-title">Title</b></button>
      <button type="button" class="f-sheet-close" data-close aria-label="Close">✕</button>   <!-- optional -->
    </div>
    <div class="f-sheet-body"> … the content … </div>           <!-- scrolls inside; the page never does -->
  </div>
</section>
```

- `root` carries the class `f-sheet` (the module adds it to the element it was given, `el.classList.add('f-sheet')`). The
  primitive writes `data-sheet="collapsed|default|expanded"` on it and reads the `--f-sheet-*` tokens from it. Its height is
  what the percentages are parts of (its content height, padding taken out): in a fixed view it is `--f-view-h` (§ 9.2),
  so the sheet needs no height of its own in the plain view, the split main or the pane.
- `panel` (`.f-sheet-panel`) is a **direct child** of `root` (`.f-sheet > .f-sheet-panel`): the element whose height the
  primitive sets. It is a flex column with `overflow: hidden`; the header is its first child, whatever else follows it.
- `head` (`.f-sheet-head`, 44 px; 28 px with the bare handle, below) receives the drag (pointer events on it only, `touch-action: none` there: the map keeps all
  its gestures). `grip` (`.f-sheet-grip`) is the handle button inside it: it takes all the width the header's other controls
  leave, shows the grip bar (a `::before`, nothing to draw) and holds the title (`.f-sheet-title`: one line, ellipsed).
  The grip is a `<button>`; a `<div>` works too (the primitive gives it `role="button"` and `tabindex="0"` and handles
  Enter and Space itself).
- `.f-sheet-close` is the 44 × 44 ✕ of a content; anything else in the header (a Profile · Weather toggle) is the module's own
  and goes in `ignore`. Hide a control with `hidden` (`.f-sheet-head [hidden]` is `display: none`).
- `.f-sheet-body` is the scrolling area (`flex: 1 1 0; min-height: 0; overflow: auto; overscroll-behavior: contain`). A module
  that draws something else (a chart that sizes itself) gives it its own `overflow`; a rule of two classes or more wins.
- **Collapsed**, every child of the panel but the header is `display: none` (neither seen nor reached by the keyboard).
- **There is more below** (the sheet is cut by its height): while the content of a `.f-sheet-body` goes past what is shown, the zone
  has **no bottom edge and no rounded bottom corners** (an open box reads « it goes on »; only the colour of the bottom hairline turns
  transparent, nothing changes in height), and a fade of `--f-sheet-hint` (**one line height** of the zone's text: `1lh`, not a number)
  at the bottom of the zone, transparent at the top and solid `--f-sheet-fade` (the sheet's background: `--sog-surface`, so it follows
  the design, day and night) on the last row of pixels, says so: a started line is wiped whole, not sliced. No handle, no chip, no room
  taken, no touch. At the end of the travel the edge and its corners come back and the fade is gone; likewise when everything fits and
  when the sheet is folded. The rule is the primitive's (`.f-sheet .f-sheet-body[data-sheet-more]`, three classes: it wins over the frame a
  module draws on its zone, with no change in the module). The primitive writes `data-sheet-more` (and the zone's bottom padding, `--f-sheet-pad-b`,
  that the sticky fade subtracts so as to reach the edge) only when the value changes; it measures at a scroll, when the zone or its direct
  children change size, when a block is added to or removed from the zone, and at the end of a movement, never during a drag. A zone a
  module draws with its own `overflow` keeps the hint if it scrolls (`overflow-y: auto | scroll`).

### Options and what the primitive does

| Option | Meaning |
| --- | --- |
| `root`, `panel`, `head`, `grip` | the four elements above |
| `pos` | the starting position; **the module keeps the position between two mounts** (`onChange` gives it, `pos` takes it back): the primitive keeps no state of its own |
| `ignore` | selector of what, inside `head`, does not drag or tap (a toggle, the ✕) |
| `labels` | the grip's text by position, `(pos, rank) => string` or `{ collapsed, default, expanded }`; it becomes the grip's `title` and `aria-label`. Without it the grip keeps its own. The texts are the caller's (four languages) |
| `locked` | `() => true` refuses the pointer gestures (drag, tap), for instance in an Edit mode that moves things on the map; the keyboard stays |
| `onChange(pos)` | at every step: a `set()`, the end of a drag, a tap, a key (and once at the start with `pos`) |
| `onSettle(pos)` | **once the size has stopped, never while the sheet moves**: right at the end of the glide that follows a drag, a tap or a key (same frame as the last height change), 120 ms after a change without glide (`set(pos, true)`, a rotation) or after `settle()`. The map resizes and re-frames there, the drawings are redrawn there. Not called for the starting placement |

- **Gestures.** A pointer down on the header (button 0, not on an `ignore`d control, not `locked`) captures the pointer. Past
  6 px of travel it is a drag: the panel follows the finger live, between the collapsed and the expanded size, **by one CSS
  variable**: the primitive measures once (at the start of the drag), then writes `--f-sheet-live` (and, once, `height:
  var(--f-sheet-live)` / `width: …` in a column) on the panel, **one write per move and only if the size changed**, no read.
  The class `f-sheet-nt` is on the panel under the finger: a module that draws must not draw then (Atmosphere tests it). Released,
  the sheet **glides** (a 200 ms animation, none under `prefers-reduced-motion`) to the nearest position, or to the next one in
  the direction of a **flick** (faster than 0.8 px/ms), the variable and the inline height are removed (the height is then the
  style sheet's, written once) and `onSettle` is called at once. A **tap** on the grip collapses the sheet, or brings it back to
  default from collapsed or expanded: **a tap never expands.** A finger put down on a gliding sheet stops it where it is.
- **Keyboard** (on the grip): Enter and Space toggle like a tap, Up / Down go one position, Home collapses, End expands.
  The arrows do not scroll the page.
- **ARIA**: `aria-expanded` (false only when collapsed) and `aria-label` from `labels`; `role="button"` and `tabindex` when
  the grip is not a `<button>`. Written only when they change.
- **`set(pos, instant)`**: moves the sheet (a name or a rank), with the glide; `instant` places it without (the content is about
  to be measured; the height is up to date when it returns; the class `f-sheet-nt` stays for one frame). **`settle()`** starts
  the 120 ms: call it when the view's size changed by other means (a `ResizeObserver` on the map box, the root); it does nothing
  while the sheet moves (the end of the move calls `onSettle`), so a size observer may call it on every notification. **`stop()`** removes the listeners and the timer
  (call it from `unmount`). `pos` is the current position name.

### The CSS it gets (`frame/design/primitives.css`)

Tokens, defined on `.f-sheet` with **no weight** (`:where`): the module overrides them on its root (`[data-module="demo"] {
--f-sheet-default: 50% }`) with no `!important`. Each value is `<n>%` (a part of the root's height) or `<n>px`; the script
reads nothing else (no `calc()`).

| Token | Default | |
| --- | --- | --- |
| `--f-sheet-head` | `45px` | the collapsed height: the header (44 px, `--sog-touch`) and the hairline |
| `--f-sheet-head-bare` | `28px` | the bare handle's line (below); collapsed, the panel is this and the hairline (29 px) |
| `--f-sheet-default` | `30%` (`35%` from 761 px) | the default height |
| `--f-sheet-default-min` | `170px` | its floor |
| `--f-sheet-expanded` | `70%` | the expanded height |
| `--f-sheet-expanded-min` | `260px` | its floor |
| `--f-sheet-side` | `40%` | landscape on a phone (`html.f-land`): the column's default width, a part of the root's width |
| `--f-sheet-side-min` | `280px` | its floor |
| `--f-sheet-side-max` | `60%` | the expanded column's width (with the same floor) |

- Heights: collapsed `--f-sheet-head`; default `max(--f-sheet-default, --f-sheet-default-min)`; expanded
  `max(--f-sheet-expanded, --f-sheet-expanded-min)`. No CSS transition on the height: the glide (200 ms, none under
  `prefers-reduced-motion` nor for `instant`) is the primitive's, and a rule of a module that sets the panel's height is
  overridden for the length of the move by the inline height.
- Look: `--sog-surface`, a 1 px `--sog-border` top line, `--sog-radius` top corners, a soft upward shadow, the grip bar
  36 × 4 px (`--sog-muted` at 55 %), a header at 44 px with the title at `.92em`. Nothing is hard-coded to a design.
- The grip and the ✕ are buttons: their rules weigh three classes so that the designs' button rules (`[data-design] :is(button,
  .f-btn)`) do not reach them.

### The bare handle (`.f-sheet-head-bare`): a drawing needs no title

When the sheet shows **a drawing that describes itself** (the vertical profile, the weather cut: its axes and legend say what
it is), a title line above it only repeats and takes vertical space (V3_SPECIFICATION § 7.1 rule 13 b). The module asks for
the **bare handle** with one class on the header, from the code that builds or changes the header:

```js
head.classList.toggle('f-sheet-head-bare', content === 'drawing');   // true for a drawing; false for a list or a form
```

No option on `createSheet` and no call to the primitive: the class is the whole request, and it can change at any time (the
header changes with the content). What it does (`frame/design/primitives.css`):

- **One line of `--f-sheet-head-bare` (28 px)** instead of 44: the grip bar at the top, **no title** (`.f-sheet-title` is
  `display: none`; the grip's `aria-label` and tooltip still come from `labels`), and the header's buttons (the segments or
  chips, ◀ ▶, `.f-sheet-close`) **on the same line at the right**. The grip takes the space they leave, so the bar is centred in
  it and never touches a button.
- **Buttons**: 28 px high on screen (`button:not(.f-sheet-grip)` inside the bare header gets `height: 28px`, `min-height: 0`,
  `min-width: 28px`, which outweighs a design's 44 px button rule), and a **touch zone of 44 px** by an `::after` centred on
  the button (at least 32 px wide), as `.f-ov-btn` does. The header's 4 px gap keeps neighbouring zones side by side. The top of
  the zone is clipped by the sheet's edge; its bottom bites 8 px into the body, so keep nothing that must be tapped in the first
  8 px of the body. A module's own button rule must not set a height (`!important` apart, the frame's wins by weight).
- **Same gestures**: drag, tap (default ⇄ collapsed), flick, keyboard, `ignore`, `locked`; nothing changes in `createSheet`
  nor in `labels(pos, rank)` and the positions.
- **Heights follow the real header.** Collapsed, the panel is `--f-sheet-head-bare` + the 1 px hairline = 29 px (the CSS
  rule `.f-sheet[data-sheet="collapsed"] > .f-sheet-panel:has(> .f-sheet-head-bare)`); the primitive **measures** the header
  (its box plus the panel's top border) for the drag's floor and the nearest-position choice, so a drag down stops at the line
  that is actually there, bare or not. Default and expanded heights are the panel's and do not change: the body gains the 16 px.
- **Landscape** (`html.f-land`): the bare line stays at the **top of the column**, 28 px, no title, buttons at the right;
  the chevron that shows the way to widen moves to the end of the grip area, next to the buttons.

**When**: above a drawing (cut, profile, chart), where the drawing and its axes say what is shown. **Never above a list**
(layers, details, flight, aerodrome contents): a list needs its title, and a title stays for any content that does not
describe itself. A module that mixes both (maps: Profile · Weather bare, Layers titled) toggles the class when the content
changes; if the map must re-frame, call `sheet.settle()` (a change of position is followed by `onSettle` by itself). Test bench: `frame/lib/test/sheet.html` (the "nue" and "paysage nue" checks).

### Landscape on a phone (`html.f-land`): the sheet is a column

Under `<html class="f-land">` (§ 9.1: wider than high and under 1024 px) the sheet is no longer under the map: the root
becomes a **row**, the map (the child that grows) takes the width the sheet leaves, **full height**, and the panel is a
**column at the right**, as high as the view, its header line (the grip) at the top as the column's title row, the body
scrolling inside. **Two positions**: `default` (`--f-sheet-side`, 40 % of the root's width, never under
`--f-sheet-side-min`, 280 px) and `expanded` (`--f-sheet-side-max`, 60 %); there is **no collapsed position** (a
`set('collapsed')`, the Home key, a sheet that was collapsed in portrait when the phone turns: all give `default`). The
module changes nothing: `onChange` and `onSettle` give the same names (`default`, `expanded`), `labels(pos, rank)` the same
ranks, `pos` and `set()` the same. It measures its boxes at `onSettle`, as it does in portrait.

- **Tap** on the grip toggles `default` ⇄ `expanded` (in portrait it toggles `default` ⇄ `collapsed`, never expanding); a
  chevron at the end of the title row shows the way (to the left: widen). A **horizontal drag** is accepted (the column follows
  the finger between the two widths, snaps to the nearest, a flick goes to the next); it is not required. Keyboard on the
  grip: Left or Up = `expanded`, Right or Down = `default`, End = `expanded`, Home = `default`, Enter / Space toggle.
- **Turning the phone**: the frame fires `frame-orientation` on `window` after setting or removing `f-land`; the primitive
  listens and places the sheet again in its new form without a transition (`onChange` is called with the position it has now).
- **Tokens** (on `.f-sheet`, `:where`, a module overrides them on its root): `--f-sheet-side: 40%`, `--f-sheet-side-min:
  280px`, `--f-sheet-side-max: 60%` (parts of the root's width, or px, like the others). The other tokens are not read in
  landscape. The panel gets a 1 px line at its left (no top line, a shadow to the left); the drag and the glide are on `width`.
- **For maps and atmosphere** (read-only here, they ask for nothing): the root, the map and the panel keep their own rules; the
  frame's `html.f-land .f-sheet` rules (a flex row, `min-width: 0` on the children, the panel's width and `height: auto`) weigh
  more than the `[data-module]` rules of a module that sets `display: flex; flex-direction: column` on its root, so those
  rules need no change. What a module must not do: give its map or its panel a fixed height or a `%` height of its own (use
  `flex`), or assume the sheet is under the map (read the rect of the map and of the panel).

### What a module does while the sheet moves (V3_SPECIFICATION § 7.1 rule 19)

While a finger holds the sheet and while it glides, **the module redraws nothing**: the map's frame (the child that grows)
changes size under the sheet, and its canvases keep their bitmap (clipped when it shrinks; when it grows the frame shows its own
background, so give it the colour of the map, not the page's grey: Maps sets `--mp-base` from the style). The primitive
tells the module twice: the class `f-sheet-nt` on the panel under the finger, and `onSettle` once the size has stopped. The
module therefore (1) resizes its map (`map_base.mapSize`, **MapLibre is created with `trackResize: false`**: it no longer
resizes itself on every size change of its frame, and every resize of a canvas clears it) and redraws **in `onSettle`**
and nowhere during the move; (2) has **at most one `ResizeObserver`** for the sizes that change without the sheet (the root, a
rotation, full screen), and that observer only calls `sheet.settle()`; (3) gives a canvas that is not redrawn the size of its
bitmap (`style.width/height` in px), never `100 %` of a frame that moves. Tests: D20 (Maps), E7 (Atmosphere), the bench
`frame/lib/test/sheet.html` (section "mouvement").

### What a module still owns

The content and the header's texts (title, toggles, ✕ shown or hidden), the position kept between mounts, what follows a size
change (`onSettle`), and the lock. The first user is `modules/maps` (the data sheet: profile, weather cross-section,
airspaces, aerodrome content, behind `openData`, `modules/maps/INTEGRATION.md` § 6).

### Moving from a module's own copy

A module's former copy of maps' sheet block (atmosphere had one until 24 Oct 2026; both now import the primitive) maps one to one: `data` → `panel`; the `--<prefix>-head`,
`-p1`, `-p2`, `-m1`, `-m2` tokens → `--f-sheet-head` (44 + 1 px), `-default` / `-default-min`, `-expanded` / `-expanded-min` (the
frame's defaults are those numbers: delete the module's tokens); `title(pos)` (the grip's tooltip) → `labels(pos, rank)`; `skip` →
`ignore`; `prefix` and the `<prefix>-nt` class → `f-sheet-nt` (the primitive's); `data-sheet="0|1|2"` → `"collapsed|default|expanded"`;
the grip bar element → nothing (a `::before`); positions are names, not 0, 1, 2; the starting position is the caller's
(`pos`, with `onChange` to keep it); the initial `set(pos, true)` and `gestures()` calls disappear (done by `createSheet`).

## 12. Shared geometry (`frame/lib/geo.js`)

Longitudes around the date line (the antimeridian, ±180°). A flight from Siberia to Alaska (UHMA 177.7° E → PAOM 165.4° W)
goes from 177.7° to −165.4°; for an interpolation, a bounding box or a drawing it goes from 177.7° to 194.6°. Three pure
functions, no state, no text:

```js
import { wrapLon, nearLon, unwrapLons } from '../../frame/lib/geo.js';
```

| Function | Does |
| --- | --- |
| `wrapLon(lon)` | the longitude in `[-180, 180[` (195 → −165; 180 → −180) |
| `nearLon(lon, ref)` | the copy of `lon` (± whole turns) within 180° of `ref`: a datum at −170° drawn on a map centred on 190°, or compared with a point at 185° |
| `rhumbAt(a, b, f)` | the point at the fraction `f` (0 to 1) of the distance from `a` to `b` along the **rhumb line** (constant heading: the straight line of the Mercator map; `{ lat, lon }`, the route unwrapped): a new `{ lat, lon }`, latitude linear in `f`, longitude following the Mercator ordinate, continuous with those of `a` and `b` (outside `[-180, 180[` past the date line: wrap it at the door). **The one path for everything along a direct leg** (SOG-0243: « un direct se fait au compas »): the line, the distance marks, the places where the wind is read (`modules/fuel/winds.js samples`), the barbs, the profile's samples, the place at a distance (`atmo.js posAt`). The great circle is only the dotted comparison. A copy lives in `modules/maps/render.js` (a classic script) that `frame/lib/test/geo.html` compares |
| `rhumbNm(a, b)`, `rhumbCourse(a, b)` | the distance (NM) of the rhumb line from `a` to `b` and its constant true course (degrees, 0 to 360) |
| `gcNm(a, b)` | the **great-circle** distance (NM) from `a` to `b` (`{ lat, lon }`): haversine, R = 3 440.065 NM (6 371 000.4 m, `tools/route_engine/geo.py` `R_NM`), no detour through metres, `h` clamped to 1, past ±180° without unwrapping; a non-finite or absent input gives `NaN`, never an exception. The ONE such function of the frame (SOG-0468): `frame/lib/flight_time.js` re-exports it; a reader that wants metres or `[lat, lon]` pairs adapts at its call site |
| `unwrapLons(points)` | a route with continuous longitudes: each point takes the copy nearest the previous one. Accepts `{ lat, lon }` (other fields kept) and `[lon, lat]` pairs; a point already continuous is returned as is (same object), so an ordinary route is unchanged |

The rule for a module: **unwrap the route first** (`unwrapLons`), before any distance, interpolation, bounding box or
drawing; **wrap at the door** (`wrapLon`) every longitude it hands to a service, a cache or a store (Open-Meteo, aerodb, the
weather store's cells, a file written for another module): none of them ever sees a value outside `[-180, 180[`; **compare
modulo 360** (`nearLon`) a longitude that comes from elsewhere (a tap on the map, an airspace polygon, an aerodrome) with a
route that may run past 180°. MapLibre accepts longitudes outside `[-180, 180]` (centre, bounds, `project`), with world
copies on. Distances by the haversine formula are already periodic and need nothing. The poles are out of scope.

`modules/atmosphere/atmo.js` has the same three functions (its own copy, kept identical so that the weather cache cells are the same);
the module switches to this helper in its next lot. Bench: `frame/lib/test/geo.html`. A module that loads it from another
folder lists it in its `meta.files` (`'../../frame/lib/geo.js?v=0'`).

## 12b. The crossing service (`frame/lib/crossing.js`, SOG-0447)

A pure module (no screen, DOM, clock, storage or network; it never throws) that judges what a drawer key asks of the live position — a zone crossed, an object in range, an arrival landed. **The same file judges the flight
(« Affectation », `modules/missions/drawers.js`) and the author's trial (« Création »)**: neither rewrites the geometry. Every input is untrusted (a mission file, a position source) and read bounded; an absent datum is
UNKNOWN (`null` / `'unknown'`) and **never satisfies a key** — except when another datum already makes the answer a certain false.

**Forms** (those of the mission reader, `frame/lib/mission.js`; the units are converted ONCE there: kilometres → metres for a zone radius, nautical miles for a range or an arrival radius, feet for altitudes, ceilings
and heights): a **fix** `{ at | t, lat, lon, altFt, aglFt, onGround, headingDeg, trackDeg, gsKt, source }` (§ 6, `ctx.live.last`); a **zone** `{ shape: { circle: { lat, lon, radiusM } } | { polygon: [[lat, lon]…] }, ceilingFt | null }`
(3 to 100 vertices, 1 m to 500 km, ceiling 0 to 60 000 ft above sea level); an **object** `{ lat, lon, rangeNm, heightFt | null, altitudeFt | null }`; an **arrival** `{ at: { lat, lon }, radiusNm, speedMaxKt | null, onGround }`.

| Call | Gives |
| --- | --- |
| `fixOf(raw)`, `shapeOf(raw)` | the fix / the shape read bounded; null when unreadable (a value out of its bounds is never brought back into them: that would be another zone) |
| `crossed(prev, next, zone, { alt: 'msl' \| 'agl' })` | `{ state, touched, at, altFt, reason? }` — the PATH between two fixes against the zone. `state`: `outside`, `entered`, `inside`, `left`, `through` (both fixes outside but the path crosses the zone), `unknown`; `touched`: PRESENCE — true for entered, inside, left, through; false for outside; null for unknown; `crossing`: a CROSSING — true for entered and through only (the aircraft entered the zone during the path), false for the other states, null for unknown (the caller picks the word its key wants: a take-off inside the zone is `inside`, touched, not a crossing); the function has no state — the same inputs give the same answer on two devices, so a second device can judge again a segment of a notebook (pass the two fixes as the frame gave them, at full precision, through `fixOf`); `at`: the instant (ms) of the first contact, interpolated on the segment. The ceiling is the workshop's contract: BOTH fixes of the segment must be at or under it (`reason: 'ceiling'` above); an absent altitude with a ceiling asked: `unknown`. `prev` may be null: the point alone |
| `reach(prev, next, object, { heightOf: 'auto' \| 'target' \| 'agl' })` | `{ ok, distNm, heightFt, at }` — the closest point of the PATH to the object (at 350 kt, 5 s are 0.5 NM: the points alone would miss a pass at 0.3 NM); `ok` true / false / null. Height rule (`auto`, the default): against the object's altitude when known, else the fix's height above the ground (a ground object), else unknown; the vertical values are interpolated at the closest point |
| `arrived(fix, arrival)` | `{ ok, distNm, gsKt, onGround }` — in the radius, at or under the maximum speed (if asked) and, if the arrival must be landed, ON THE GROUND (`onGround` null: unknown, never landed by default) |
| `replay(trail, kind, key, { startMs, alt, heightOf })` | the catch-up: replays the kept trace (§ 6, `ctx.live.trail()`) with the same calls; `kind`: `zone`, `object`, `arrival`; `{ found: true \| false \| null, at, state, index, points }`. The trace keeps one point per nautical mile (a coarser path than the fixes) and its old points have no height above the ground or ground state: those keys come back `null` |

**Reading another pilot's position** (a `progress.actual` read from a file of data/) goes through `fixOf` — never the raw value (Security review, 17 Nov 2026): a file is an untrusted input.

Geometry: a local plane (equirectangular) around the zone or the object, true to ± 1 % up to 500 km; a side of a contour is a straight line of that plane; the date line is handled. Not in this service (other lots, or the caller's): X-Plane's
traffic table, the holds (hover, landing held), the opening notification, and what stays with the caller — « Affectation » in flight, « Création » in the trial: the arrival's `required` points and `escortMinSec`, an object's `confirm` (in range AND on the pilot's word), a zone's `actor` (the target crosses, not the pilot) and a moving object (`motion`: the caller gives the object's position at the instant of the fix). The keys of the mission reader can be passed as they are: the service reads only the fields it names (a zone: `shape`, `ceilingFt`; an object: `lat`, `lon`, `rangeNm`, `heightFt`, `altitudeFt`; an arrival: `at`, `radiusNm`, `speedMaxKt`, `onGround`), `altitudeFt` null being « not written », which the `auto` height rule reads as a ground object.

## 12c. Reading guards (`frame/lib/untrusted.js`, SOG-0468 (a))

What comes from a file, a launcher answer or a pilot is an object of `JSON.parse` and is never trusted. ONE definition of the small guards that ten files copied (pure: no page, no state, no network, never an exception):

| Function | Gives |
|---|---|
| `own(o, k)` | the value of the key `k` (text or number) of the object ITSELF — a plain object, not an array, not null — else `undefined`: `__proto__`, `constructor` and `toString` never answer with what the prototype carries (a `__proto__` set by `JSON.parse` is the value set) |
| `has(o, k)` | true when `k` is such an own key (same rules; unlike the old `view_state.js` copy it refuses an array) |
| `plain(v)` | `v` when it is a non-null object and not an array, else `null` |
| `finite(v)` | `v` when it is a finite number (`typeof 'number'`: not `'5'`, not `null`, not `true`), else `null` |
| `bounded(v, lo, hi)` | `v` when it is a finite number in `[lo, hi]` (bounds included), else `null` |
| `visible(v)`, `clean(v)`, `idWord(v)` | the text without its invisible format characters (bidi marks, zero-width, byte-order mark; the joiners and the narrow no-break space are kept); with the blanks folded and trimmed; a written identifier (text or number) cleaned and upper-cased, `''` otherwise |

Not here, on purpose: the TOLERANT readings (a number written `'5'`, `''` or `null` read as absent or converted: `num` of `mission.js`, `fuel_units.js`, `pane_model.js`, `fuel/model.js`…) keep their own semantics at their owners, under another name. `mission.js` re-exports `visible` (its documented API does not change). The sites that still copy these guards move one file at a time, with their owners (the static case of Security lists the ones that remain). Bench `frame/lib/test/untrusted.html` (A300); the rules are Security's (K470).

## 12d. Sortable lists and tables (`frame/lib/sortlist.js`, SOG-0498)

ONE block for every sortable table or list of the suite (the user, 18 Nov 2026, Q-0115 / Q-0116; mock-up `frame/help/maquette/tri_registre.html`): a real sortable table on a computer, a list with ONE « Trier » button on a phone, the sort **kept on the device** with « Remettre l’ordre », a default order per list (for a registry: the identifier, the most recent on top). A pure ES module (nothing at import time, no storage, no network), no dependency on any module; it imports `untrusted.js` only.

**How a module plugs in: it keeps its own rows; the block never draws rows.** The module sorts its rows with `sortRows`, draws its own `<tr>` (or `<details>`, or list items) and its row actions (« ⋯ », the sheet), and pages (« N autres ») AFTER the sort. The block gives the header row, the phone bar, the gestures and the kept state.

```js
import { sortRows, defaultState, headHtml, barHtml, refresh, bind, loadState, saveState } from '../../frame/lib/sortlist.js';
const COLS = [
  { key: 'id', label: ['Identifiant', 'Identifier', 'Kennung', 'Identificador'], type: 'text', get: m => m.id },
  { key: 'dur', label: ['Durée', 'Duration', 'Dauer', 'Duración'], type: 'duration', get: m => m.minutes, align: 'num' }
];
const DFLT = defaultState(COLS, { key: 'id', dir: 'desc' });
S.sort = await loadState(ctx, 'registry', COLS, DFLT);
// draw: barHtml(COLS, S.sort, { lang, id: 'registry', dflt: DFLT }) above the list,
//       <table class="f-table"><thead>${headHtml(COLS, S.sort, { lang, actions: true })}</thead><tbody>…your rows of sortRows(rows, COLS, S.sort, lang)…</tbody></table>
const unbind = bind(root, { cols: COLS, dflt: DFLT, getState: () => S.sort,
  setState: s => { S.sort = s; saveState(ctx, 'registry', s); },
  onChange: s => { refresh(root, COLS, s, { lang, dflt: DFLT }); redrawRowsOnly(); } });   // keepScroll around the rows
```

| Export | Gives |
|---|---|
| column | `{ key, label: [fr, en, de, es], type: 'text' \| 'number' \| 'date' \| 'duration', get(row), first?: 'asc' \| 'desc', emptyLast?: true, align?: 'num' }`; `first` by default: text ascending, number / date / duration descending (as the Data coverage table); `align: 'num'` puts `f-num` on the header |
| `sortRows(rows, cols, state, lang)` | a NEW array, the input untouched. Text: `Intl.Collator(lang, { numeric: true, sensitivity: 'base' })`, one per language (« M-10 » after « M-9 », accents and case ignored); number: numeric, also `'1 234,5'` and the minus U+2212 (number columns only); duration: numeric (a number or a numeric text); date: a `Date`, milliseconds or an ISO text by `Date.parse`. **Empty — null, undefined, `''`, NaN, a text of blanks, a value unreadable for the type, a `get` that throws — is ALWAYS last, in both directions.** Ties: the first column in its first direction, then the original order (explicit index). An unknown state: the default state |
| `nextSort(state, key, cols)` | the same column reverses; another starts in its `first` direction; an unknown key keeps the state |
| `defaultState(cols, { key, dir })` | the list's default; an unknown key → the first column, an unknown direction → the column's `first` |
| `stateOf(stored, cols, dflt)` | a stored state read as **untrusted** (`own` / `plain`): `key` an own key naming a column, `dir` `'asc'` \| `'desc'`; else `dflt` (`defaultState(cols)` without it) |
| `headHtml(cols, state, { lang, actions })` | the `<tr>` of `<th scope="col" aria-sort="ascending\|descending\|none" data-col>` each holding `<button type="button" data-sort class="f-sortbtn">`; `actions`: one more `<th>` (its name for screen readers) for the caller's row-action column. Labels and keys escaped |
| `barHtml(cols, state, { lang, id, dflt, open })` | the bar: « Trier : Durée ▼ » (`aria-expanded`, `aria-controls`), shown in a pane of 700 px or less, and its hidden panel (`role="group"`: a radio per column, « Croissant / Décroissant » with `aria-pressed`); « Remettre l’ordre » in the bar at both widths, hidden at the default order. `id` names the panel and the radios |
| `refresh(root, cols, state, { lang, dflt })` | the header and the bar of `root` follow the state IN PLACE (aria-sort, label, arrow, radio, aria-pressed, reset); writes only what changes; the panel stays open |
| `bind(root, { cols, getState, setState, onChange, dflt })` | delegated gestures: a header, « Trier » (opens / closes the panel), a radio (its column in its first direction), a direction, « Remettre l’ordre » (→ `dflt`), Escape in the panel; a gesture that changes the state calls `setState(next)` then `onChange(next, { open })`; the block never redraws. Returns `unbind()` (an `AbortController`) |
| `loadState(ctx, id, cols, dflt)` / `saveState(ctx, id, state)` | the kept state through `ctx.data`, policy `'cache'`, path `cache/sort/<id>.json`, `id` `^[a-z][a-z0-9-]{0,40}$`; read through `stateOf`; written only when it changes (`saveState` → `true` when written); never throws |
| `TEXTS` | the block's own words (Trier, Trier par, Croissant, Décroissant, Remettre l’ordre, Actions) in four languages, chosen by `lang` |

**The module declares** `{ prefix: 'cache/sort/', policy: 'cache' }` in `meta.writes` (a write outside the declared prefixes throws, § 3) and `'../../frame/lib/sortlist.js'`, `'../../frame/lib/untrusted.js'` in `meta.files` (I26). **CSS** (`frame/design/primitives.css`, tokens only): `.f-sortbtn` (44 px, flat in every design), the arrows ▲ ▼ and a dim ↕ from `[aria-sort]`, the bar and its panel; in a container of 700 px or less `.f-sortwide` (the caller's table wrapper) is hidden and `.f-sortnarrow` (the caller's list) shown — the view and each module are containers. Bench `frame/lib/test/sortlist.html` (A311), demonstration `frame/lib/test/sortlist_demo.html` (A312). Migrations (the Data coverage table, the missions registry, then the others) are done by each table's owner.

## 12e. Text folding (`frame/lib/text.js`, SOG-0468 (2))

About fifteen files copied their own accent folding, in five variants of one idea (strip the combining marks, then a case, then a filter). One primitive and the five forms, each giving EXACTLY what the copy it replaces gave (bench `frame/lib/test/text.html`, A350):

| Function | Gives |
|---|---|
| `stripMarks(v)` | the text without its combining marks (NFD, U+0300–U+036F removed); case and blanks untouched |
| `foldUpper(v)` | `stripMarks`, upper case, trimmed (AeroDB, registry, countries, website) |
| `foldLower(v)` | `stripMarks`, lower case, trimmed (the aerodrome field) |
| `foldAlnum(v)` | `stripMarks`, upper case, only A–Z and 0–9 (aircraft type keys, sheets; `sheets.js` writes `foldAlnum(s \|\| '')`: 0 and false are the empty text there) |
| `wordsOf(v)` | `stripMarks`, lower case, every other run of signs becomes one space (search words) |
| `slug(v, max = 40)` | `stripMarks`, lower case, hyphens, cut at `max` (a readable identifier) |

A null or absent value is the empty text; nothing throws on a text, a number or an absent value. **For the classic scripts of the frame** (the parts of Settings draw synchronously and cannot `await` an import): the frame loads `text.js` with its start, before the first screen, and gives it as `window.SogFrame.text` (frozen; `null` only if the load failed); `lib/text.js` is in the service worker's shell (A352). A module (ES) imports the file itself. What stays with a module: a folding of its own (`report/model.js` also drops the dots and folds the blanks, `fuel/fpl.js` keeps spaces), built on `stripMarks`. The files that still carry a copy migrate ONE AT A TIME, with their owners (the classic scripts of `frame/aerodb` reach the module by `import()` or a `window` export: their owner decides).

## 12f. The fold (`frame/lib/fold.js`, SOG-0468 (3))

About thirty `<details><summary>` were written by hand (Data, Settings, Fuel, Report) and nine listeners on `toggle` each ran their own chain of `matches(...)`. One builder says the fold, one listener keeps it; the module keeps nothing: the open / closed state stays the caller's (a variable of the screen, a key of `ctx.data`), given to `fold()` at each drawing and received back from `wireFolds()`.

| Function | Gives |
|---|---|
| `fold({ cls, attrs, key, open, title, head, sumCls, sumAttrs, body })` | the HTML text of the fold. `cls`: the class of `<details>` (the one the CSS and the cases already know); `attrs`: more attributes `{ 'data-pack-theme': id }` (value escaped; false or absent: not written; true: the name alone; a name that is not `[a-z][a-z0-9-]*` is dropped); `key`: `data-fold`, what `wireFolds` gives back (no key: the fold is not kept); `open`: the `open` attribute; `title`: TEXT (escaped); `head`: the content of `<summary>` as already safe HTML (title, badge, chevron), before `title`; `sumCls`, `sumAttrs`: of `<summary>`; `body`: already safe HTML |
| `wireFolds(root, set, { get })` | ONE capturing `toggle` listener on `root`; for each connected `<details data-fold>` that changes, `set(key, open, el)`; with `get(key)`, `set` is called only when the value changes; returns `off()` |
| `foldOf(root, key)` / `openFold(root, key)` | the fold of that key or null; opens it when closed (a link that leads to a card opens its fold first) |

**For the classic scripts of the frame** (Settings builds its groups synchronously): the frame loads `fold.js` with its start, before the first screen, and gives it as `window.SogFrame.fold` (frozen, `null` only if the load failed: a failure of the frame, no fallback copy); `lib/fold.js` is in the service worker's shell (A353). A module (ES) imports the file itself.

Migrating a builder changes nothing of what it draws: the bench proves `fold()` equal to the original text of four builders (Data cycle, packs, recette, tokens); a migrating file keeps its class and its own `data-` attribute (`attrs`), and gains `data-fold` only when it passes a key. What stays with the caller: what an opening does (read a file, start a map), in its `set`. Owners migrate one at a time: Data and Settings first, Fuel last; the missions registry is NOT migrated (it becomes a table, SOG-0498).

## 12f2. The CSV reader (`frame/lib/csv.js`, SOG-0521 (2))

ONE reader of text files with columns for the modules (the journals of the Fuel Phase Monitor today; the fuel measures to come). Pure JavaScript, the text is untrusted input: bounded, a clean error at the first overrun. A module that reads a CSV calls it and only checks its own schema; it does not write its own quote / line-break / cell machine.

| Function | Gives |
|---|---|
| `parseCsv(text, { maxText, maxRows, maxCols, delimiters, delimiter })` | `{ records, delimiter }`: the records (arrays of strings, the header is the first one, blank rows dropped). The separator is detected on the first line, outside quotes, among `delimiters` (comma, tab, semicolon; the most frequent wins, the comma on a tie); `delimiter` forces it. BOM removed; LF, CR LF or CR alone; `""` in a quoted cell; a line break in quotes stays in the cell. Bounds: `maxText` 64 MB, `maxRows` 500 000, `maxCols` 200 (the first line). Throws an `Error` whose `.code` is `too-large`, `too-long`, `too-many-columns`, `unclosed-quote` or `empty`. |
| `readTextFile(file, { max })` | the text of a chosen `File`; `max` bytes (64 MB) for the file AND for the decompressed text of a `.gz` (`DecompressionStream`), measured while it decompresses; throws `too-large`, `gzip-unsupported` or `not-a-file`. |
| `LIMITS` | `{ maxText, maxRows, maxCols }`, the default bounds. |

Used by `modules/stats/phases.js` (`parseWindows`) and `journals.js` (`journalText`). The V2 landing dashboard keeps its own `parseCSV` (archived page, not touched); the bench reads it live to show where the two differ (a CR-only file, a BOM, a tab file, an open quote).

## 12g. Precision landings (`frame/lib/precision.js`, SOG-0516)

SOG-0507 put the tiers of a precision landing (excellent ≤ 0.05 NM, parfait ≤ 0.1, réussi ≤ 0.2, partiel ≤ 0.5) in `modules/missions/drawers.js`. The mission report must pre-fill `results.precisionLandings` with the landings OF THE PILOT, and a module never imports another module: the pure judgement lives here, owned by Assignment. Pure at import (no page, no storage, no network); it imports only `crossing.js` and `untrusted.js`; no `window.SogFrame.*` (a module imports it itself).

| Export | Gives |
|---|---|
| `PRECISION`, `TIERS`, `tierOf(distNm)` | the tiers, bounds included; `tierOf` is `''` beyond 0.5 NM and for a non-finite, negative or non-number distance. MOVED from `drawers.js`, which re-exports them |
| `TIER_TEXT` | the four words of the tiers in `[fr, en, de, es]` (`drawers_view.js` reads them here) |
| `landTier(rule, fix)` | `{ tier, distNm }`: the distance of the fix to the target of the landing rule (`arrived().distNm` of `crossing.js`, no new formula) and its tier; `{ tier: '', distNm: null }` for an unreadable rule, a landing on an airfield (`rule.point` ORIGIN or DESTINATION), an unreadable fix or beyond 0.5 NM |
| `precisionLandings(drawers, book)` | `[{ id, tier, distNm, at }]` in the order of `at`: one row per landing finding of the RAW logbook `pilot/<TRI>/missions/<ID>.json` (the `landing` finding of a drawer whose key is an off-airfield landing, and each `landing` proof of a `sequence` finding, paired with the rule of the step of the same rank); at most 12 drawers and 10 proofs |

**The rule: recomputed, never read.** The logbook and all it carries are untrusted (written by any pilot). It is read bounded (`own`, `plain`), never throws on an absent or wrongly typed value, and the tier written in it (`tier`, `distNm`) is ignored: the tier is recomputed by `landTier` from the fix `to` on the rule of the mission. A row without a recomputed tier is omitted. Every module that imports it lists `'../../frame/lib/precision.js'` (and `crossing.js`, `untrusted.js`) in its `meta.files` (case I26); no line in `sw.js`: no screen of the shell imports it. The bench `frame/lib/test/precision.html` (`window.__precisionBench`, case A360) proves the tiers equal to those before the move on a corpus of bounds, then `landTier` and `precisionLandings` on hostile input.

## 12h. Place arrows (`frame/lib/reorder.js`, SOG-0482)

ONE block for every list whose order the user changes with « ↑ Plus tôt » / « ↓ Plus tard » (Création, lot 3; mock-up `modules/missions/maquette/atelier_itineraire_v2.html`, point (a): the departure route, the continuation of each drawer, the drawers among themselves — three simple lists, arrows first, no drag). **The block draws no row, keeps nothing and redraws nothing**: the module keeps its list, draws its own lines, and the block gives it the pure move, the two arrows, ONE delegated listener and the focus back after the redraw. Pure at import: no page, no storage, no network.

The rules of the mock-up, which the block enforces:

- **No arrow ever crosses the boundary of its list**: a place does not change list by moving (to change list: « Retirer de l'itinéraire », then « ＋ » under the line you want — the module's gestures, not the block's).
- **An arrow at the edge of its list is GREYED, never hidden**, with a `title` that says why (the module's text, e.g. « La limite du tiroir 1 : retirez de l'itinéraire, puis ＋ sous la ligne voulue »; without one, the block's own « Déjà en première / dernière place de sa liste »). An element alone in its list: both arrows greyed.
- **A line that does not move has no arrows**: Départ and Arrivée — the module does not call `arrowsHtml` for them.
- **A drawer moves WITH its continuation**: the module's element of the drawers list contains its continuation (the block moves elements, it never copies them).

```js
import { moveId, arrowsHtml, bind, focusAfter } from '../../frame/lib/reorder.js';
// draw: one line per element of the list, then the arrows of THAT line
`<li>${name} ${arrowsHtml({ lang, list: 'route', id: x.id, n: items.length, i, name: x.name, why: { down: 'La limite du tiroir 1 : …' } })}</li>`
const unbind = bind(root, { onMove: m => {            // m = { list: 'route', id, dir: 'up' | 'down' }
  const r = moveId(S[m.list], m.id, m.dir);            // { items, from, to } or null (the edge): nothing to do
  if (!r) return;
  S[m.list] = r.items; save(); draw();                 // the module's own record and redraw (keepScroll around it)
  focusAfter(root, m);                                 // the focus goes back to the same arrow of the same line, or to the other one at the edge
} });
```

| Export | Gives |
|---|---|
| `move(list, i, dir)` | a NEW array with element `i` one place earlier (`'up'`) or later (`'down'`), or `null` when refused (edge, unreadable index or direction, not a list); the input is never modified |
| `moveId(items, id, dir, idOf)` | `{ items, from, to }`, the same gesture by identifier (`idOf(x)` → identifier, `x => x?.id` by default; compared as text, a `data-id` is text); `null`: unknown identifier or edge |
| `canMove(n, i)` | `{ up, down }` open for element `i` of a list of `n` (none when `i` is not an index of the list) |
| `arrowsHtml({ lang, list, id, n, i, name, why })` | `<span class="f-reorder" role="group">` with two `<button type="button" class="f-reorder-btn" data-reorder="up\|down" data-list data-id>`; a closed arrow is `disabled` with its `title` (`why.up` / `why.down`, bounded to 200 characters, or the block's own); `name` (the element's name) is the `aria-label` of the group and of each arrow for a screen reader; every text is escaped |
| `bind(root, { onMove })` | ONE `click` listener on `root`: an open arrow calls `onMove({ list, id, dir })`; a greyed arrow or an unknown direction calls nothing; returns `unbind()` (an `AbortController`) |
| `focusAfter(root, { list, id, dir })` | after the redraw: the focus on the same-direction arrow of the moved element (matched by `list` AND `id`, so the same identifier in two lists is safe), or on the other one when that one closed (the element reached the edge); returns the focused button or `null` (alone in its list: nothing open) |
| `TEXTS`, `DIRS` | the block's words in four languages (the two arrows, the group name, the `aria-label`s, the two edge titles); `['up', 'down']`, frozen |

### The handle and the drag (SOG-0482 lot 7b)

The same block also gives the pointer gesture, for a long list: a **handle** on each line, dragged with the mouse, a finger or a pen. **The keyboard and the screen readers keep the arrows** (no drag by keyboard); the handle is `aria-hidden` and out of the tab order. Same discipline as the arrows: the block draws no row and keeps nothing; the module redraws from `onDrop`.

```js
import { moveIdTo, handleHtml, bind, focusAfter } from '../../frame/lib/reorder.js';
// draw: the module's line carries data-reorder-row (the line of a drawer CONTAINS its continuation), the handle is the module's to place
`<li data-reorder-row>${handleHtml({ lang, list: 'drawers', id: x.id, name: x.name })} … ${arrowsHtml({ … })}</li>`
bind(root, {
  onMove: …,                                            // the arrows, as above
  onDrop: m => {                                        // m = { list, id, from, to }: `to` is the index of arrival in the list AFTER the line is taken out; never called when to === from
    const r = moveIdTo(S[m.list], m.id, m.to);          // { items, from, to } or null
    if (!r) return;
    S[m.list] = r.items; save(); draw();
    focusAfter(root, { ...m, dir: m.to < m.from ? 'up' : 'down' });
  },
});
```

| Export | Gives |
|---|---|
| `handleHtml({ lang, list, id, name })` | `<span class="f-reorder-handle" data-reorder-handle data-list data-id aria-hidden="true" title>`: the title says « Glisser pour changer la place : {name} » (four languages, escaped, bounded); the zone is 44 px, `touch-action: none` (a finger held on it does not scroll the page), six dots drawn in CSS |
| `moveTo(list, from, to)`, `moveIdTo(items, id, to, idOf)` | the drag's move: a NEW array / `{ items, from, to }`; `null` for the same place, an unreadable index, an unknown identifier |
| `bind(root, { onMove, onDrop, edges })` | with `onDrop`: the drag of any handle under `root`. `edges()` (optional) gives `{ top, bottom }`, the px the page hides under a sticky header and a bottom bar, when the block's own probe is not enough |
| `dragPlan(rects, from, y)`, `slotAt`, `pastThreshold`, `scrollStep`, `limitStep`, `DRAG_MIN`, `SCROLL_ZONE`, `SCROLL_MAX` | the pure calculations of the gesture (bench A364): the insertion case, the 6 px threshold, the step of the automatic scroll and its bound |

The rules of the gesture:

- **The lines of ONE list are found by their handles**: the block takes the handles with the same `data-list` under `root`, and the `data-reorder-row` line of each. A continuation nested inside a drawer's line is never mistaken for a drawer. A list whose lines are not all marked, or that is not found, is not dragged (nothing is dropped, nothing is left on the page).
- **Never out of its list**: the insertion case is counted among the lines of that list only, wherever the pointer is; far below the page, the line lands last **of its list**.
- **Nothing moves under 6 px** (`DRAG_MIN`): a tap, or the start of a scroll, is not a drag. Past it: the line held carries `data-reorder-dragging` (faded), the neighbour of the insertion carries `data-reorder-drop="before|after"` (a bar of the accent), `root` carries `data-reorder-active` (no text selection). Dropping where it started draws no mark and calls nothing.
- **Esc, `pointercancel`, a window that loses the focus, `unbind()`**: the gesture is cancelled, the attributes are taken off, nothing is dropped; the Esc does not reach the module while a drag is on (it would close a drawer or a sheet).
- **One pointer only**: another finger or a right click is ignored.
- **The page scrolls by itself at the edge.** The finger within 56 px (`SCROLL_ZONE`) of the edge of the scrolling zone scrolls it, up to 20 px per frame at the edge (proportional to the approach, full beyond); it is **bounded to the list** (no scroll up once the first line is fully visible, none down once the last one is, never past what is left of the list) and stops at release and at Esc. The scrolling zone is the nearest scrolling ancestor of the line, else the page; **the real edges are under what is stuck**: the block probes the elements `fixed` or `sticky` at the very top and bottom of the window (the tab row, the head, a bar) and starts the edge under them; the module can give `edges()` instead.
- **CSS** (`primitives.css`): `.f-reorder-handle`, `[data-reorder-dragging]`, `[data-reorder-drop]`, `[data-reorder-active]`, tokens only (`--sog-touch`, `--sog-muted`, `--sog-accent`).

Bench A364 (the pure calculations and the gesture with synthetic pointer events, the scroll in a scrolling box), demonstration `reorder_demo.html` (`?tall=1` adds a list of 30 lines, `?bars=1` a head and a bar stuck at the top and the bottom), cases A366 (the gesture, a finger at 390 / the mouse at 1280, four languages) and A367 (the automatic scroll under the stuck bars).

**The module declares** `'../../frame/lib/reorder.js'` in `meta.files` (I26). **CSS** (`frame/design/primitives.css`, tokens only): `.f-reorder` (a flex row, `--sog-gap-s`), `.f-reorder-btn` (equal width, `--sog-touch` = 44 px high); the greyed look is the common `button:disabled`. The module's own « ＋ » button sits in the same row if it wants (the mock-up's `.mv` bar); the block does not draw it. Bench `frame/lib/test/reorder.html` (A364), demonstration `frame/lib/test/reorder_demo.html` — the three lists of the mock-up (A365). The module's own cases (the Itinéraire list, the drawers' order in the file) are Création's.

## 12i. The course of a leg, true and magnetic (`frame/lib/mag_course.js`, SOG-0928)

| Function | Gives |
|---|---|
| `magVarAt(lat, lon, aerodb)` | the magnetic variation (degrees, east positive) read from `aerodb.magVar`, or `null` (no point, no aerodb, an error, a value that is not a number within ±90) — asynchronous; never the nearest aerodrome |
| `legCourse(a, b, aerodb)` | `{ trueDeg, magDeg, magVar, at }`: the constant true course of the rhumb line a → b, the variation read at the MIDDLE of the leg (`at`), magnetic = true − variation in [0, 360[; all `null` for a leg of length zero or an end without position; `magDeg` and `magVar` `null` when aerodb has no answer |
| `routeCourses(points, aerodb)` | one `legCourse` per leg of the route, in order |
| `magVarCache(aerodb)` | for a drawing that cannot wait: `load(points)` / `loadLegs(route)` (asynchronous, one question per 1° cell, key `floor(lat)\|floor(lon)`), then `at(lat, lon)` (degrees or `null`), `has(lat, lon)`, `course(a, b)` (what `legCourse` gives, at once) and `clear()`; a cell read without an answer stays known |

## 12j. The HTML escape (`frame/lib/esc.js`, SOG-0927 n° 7)

One definition, `FrameEsc(v)`: `& < > " '` become `&#38; &#60; &#62; &#34; &#39;`, `null` and `undefined` the empty text, a number or a boolean what `String()` writes. **A module never writes its own.** The file has no `export` (a classic script cannot `import`); it sets `globalThis.FrameEsc`.

```js
import '../../frame/lib/esc.js';        // for its effect: sets FrameEsc, once
const esc = globalThis.FrameEsc;
```

**The module declares** `'../../frame/lib/esc.js'` in `meta.files` (I26). A classic script of the frame reads `window.FrameEsc` **at the call** (`const esc = s => window.FrameEsc(s)`, never a copy taken at load: a replayed script must be seen; the tag is in `frame/index.html`); a page that loads a classic script on its own (a bench, `apps/aide/aide.html`) adds `<script src="…/frame/lib/esc.js">` before it. A text for an attribute is escaped by it whatever the quotes of the attribute; a text from the data repository goes through it too (never a copy that forgets the apostrophe). Case A598.

## 12k. The cause of a PDF reading that is not ready (`frame/lib/pdf_cause.js`, SOG-0843)

Pure (no DOM, no network, no storage), one function for the Map and the source atlas, four languages. `pdfCause(code)` → `[fr, en, de, es]` for a code of `CAUSES` (`'absent' | 'old' | 'new'`, the values the launcher gives in `pdf/status` `cause`): the cause and the same gesture (« run `installer_bibliotheques.cmd` on the launcher's workstation »), one sentence; `null` for any other code, and the line is then not said. `previewReason(code)` → the same rows for the three causes, otherwise « Aperçu impossible : » and the fixed sentence of a closed code (`unreadable`, `timeout`, `output`, `path`), `unknown` for a code that is not in the list. The launcher never gives a text, only a code; the name of a library is never said to the pilot.

**A module that imports it declares** `'../../frame/lib/pdf_cause.js'` in `meta.files` (I26; the Map does). The source atlas serves the same file on `/pdf_cause.js` (`tools/source_atlas.py`), a fixed path.

## 12l. The state, the cause and the gesture of a chart kept on this computer (`frame/lib/kept_charts.js`, SOG-0843, cases K2060 K2061 K2062)

Pure (no DOM, no network, no storage), one file for every screen that says « charts kept on this computer, not read yet »: Maintenance › Cartes, the line « Cartes du poste » of Data and the airfield sheet of the Map. Four languages, `[fr, en, de, es]` rows like the frame's texts. **The launcher never gives a text, only a code from a closed list**; every sentence is written in this file, and a code that is not in the list gives `null` or « raison inconnue », never a copied text.

- `keptState(entry, o)` → `null | { state, line, cause, gesture }` for ONE chart. `entry` is a line of `AeroDB.chartsLocal().unread` (`{ why: 'reading' | 'no-library' | 'failed' | 'unread', icao, kind, reason? }`; `reason` is a closed key of `pdf_cause.js`, via `reasonWords`) or `{ uncal: <code> }` for a chart that was read with no calage. `o = { pdf: 'absent' | 'old' | 'new' | null }` is `pdfReady().cause`. `line` is a row with `{s}` left to the caller (the airfield and the kind, in the caller's words); `cause` is a row or `null`; `gesture` is `{ code: 'read' | 'retry' | 'calibrate', label: row }` or `null` (a reading in progress lifts itself; a missing library says its own gesture). A malformed entry gives `null`, never an exception.
- `reasonWords(code)` knows two more closed reasons: `chart-file-kept` and `manifest-refused` give ONE sentence (« refused file of the readings of this computer, nothing was erased »); `NO_RETRY` lists them: `keptState` gives `gesture: null` for a card kept for one of them (no « Retry »: a new attempt does not lift it). `refused-data` (AeroDB: a chart page set aside because its content is refused): the short reason « refused data » (« VAC LFXA: reading failed, data refused. ») and a long sentence (`reasonLong`, the `cause` second line of the card, « Reading data refused by the suite. »); « Retry » stays offered (a new reading replaces the pages). `disk` (the launcher could not write on the workstation's disk) is a third closed reason, short: « cannot write on this computer » (the card: « VAC LFXA: reading failed, cannot write on this computer. »); « Retry » STAYS offered (the obstacle may be passing). Its long sentence is the module's `jobFail` (`disk`): one source per sentence.
- `no-library` does not copy the sentence: it is `pdfCause(o.pdf)` of `pdf_cause.js` (§ 12k), the missing library when the code is outside `absent | old | new`; the name of a library is never said. `failed` says the reason with `reasonWords(code)` (the closed `REASON` keys of `pdf_cause.js`, « raison inconnue » for any other).
- `keptList(local, o)` → `{ items: [{ icao, kind, cycle, why, state }], cut, reading }` and `keptCount(local)`: the lines of `unread` with their state, and THE count every screen writes (the lines that are well formed plus those the answer cut: `unreadCut`). An absent or malformed answer is empty.
- `uncalCause(code, lang)` / `uncalWhy(code, lang)`: the cause of a chart read with no calage, as a clause (« la grille n'a pas assez de graduations lisibles ») or a fragment (« graduations insuffisantes »); `null` outside the list; `lang` absent gives the row. The Map's words and Maintenance's are the same table (case L1418).

**A module that imports it declares** `'../../frame/lib/kept_charts.js'` AND `'../../frame/lib/pdf_cause.js'` in `meta.files` (I26; Data does). The caller draws; it never builds a cause sentence of its own. Adding a cause is one row here, in four languages, with its case.

## 12m. A fault of the launcher, said by the screen (`frame/lib/fault_text.js`, alpha 7, case K2328)

The launcher gives the **code**, the screen has the **words**. `tools/launch.py` keeps a closed list (`FAULTS`: `denied`, `missing`, `network`, `invalid`, `failed`, `reserved`, in this order; `reserved` = an identifier the launcher keeps for itself, ANON: HTTP 400 on `/__setup/devices` and `/__setup/devices/name`) with a constant English sentence made for its own console; that sentence is never drawn, in any language, and neither is the text of an exception.

`faultWords(code, action, opts?)` → a row `[fr, en, de, es]` (the same rank as `t(row)`; ES module, no DOM). `code` is a code of `FAULT_CODES` or the launcher's reply `{ code, message }` (only the code is read); anything else (unknown, absent, a reply without a code) says « erreur du lanceur » like `failed`, never a copied text. `frame/lib/launcher.js` `phraseOf` follows the same rule: a refused reply that carries a `code`, in the list or not (a launcher newer than the screen), gives no text at all, only « HTTP n » (case K2878); a reply without a code (an older launcher) keeps its bounded text. `opts` is a site name or `{ site, paired }`. `action` is what the calling screen was doing, **one noun phrase with a capital** (« L’enregistrement de la clé »), as a row (a plain string serves the four languages). `denied` → « {action} : accès refusé à un fichier de ce poste. » · `missing` → « {action} : un fichier ou un dossier manque. » · `network` → « {action} : pas de réseau. », or « {site} ne répond pas. » when the screen names the site · `invalid` → « {action} n’a pas abouti : une valeur saisie n’est pas acceptée. Vérifiez la saisie. » (a refusal is not a breakdown: the cause, then the way out; no « erreur du lanceur », no black window) · `reserved` → « {action} n’a pas abouti : un identifiant saisi est réservé. Choisissez-en un autre. » (the screen that knows which field marks it and says so itself, case K3386) · `failed` → « {action} n’a pas abouti : erreur du lanceur. Le détail est dans la fenêtre noire du lanceur. » (the word of the installation tutorial; with `{ paired: true }`, on a device linked to a launcher, which has no window: « … Le détail est sur le poste du lanceur. ») The name of the action and of the site is put as it is (no replacement pattern).

**A refusal with no code of the list** (an exception, the output of git: a path of the workstation in the making) is never drawn, even shortened: `SogSettingsKit.refusalLine(c, t, reply, act, cause)` says « {action} n’a pas abouti : {cause}. » when the reply carries a cause that `T.exchCause` (sync_summary.js) knows, else « {action} n’a pas abouti. Le détail est dans la fenêtre noire du lanceur. » (« sur le poste du lanceur » on a paired device); a code of the list goes first through `faultWords`. Case K2878 plays an 800-sign text with a path and keeps a closed table of the sites that still read `.message`, which only shrinks. The failure of « Récupérer » (clone) and of « Reprendre » (adopt) of `data/` says the CLOSED `reason` of the launcher (`access`, `not-found`, `not-empty`, `no-git`, `url`: one constant sentence each, in four languages), an unknown or missing `reason` the sentence with the detail in the black window; their `message` and the log of git are never read, on a failure nor on a success (the success is a sentence of the screen: the message of the launcher carries the name of the remote branch, an untrusted text); `not-empty` quotes the exact label of the take-up button and the card is redrawn so that this gesture is offered.

**Every screen that shows a fault of the launcher passes through it**; in Settings `SogSettingsKit.faultLine(c, t, reply, action)` does it (the action is a key of its `ACTS`; `null` when the reply carries no code of the list, the screen keeps its own text), and `frame/lib/launcher.js` `call()` passes the `code` of a refused reply on (case K2329); a launcher answer that carries a message but no `code` is a fault of the launcher's side (it must say its code, next to the message kept for its console). A module that imports it declares `'../../frame/lib/fault_text.js'` in `meta.files` (I26). The sources of the screens carry none of the launcher's English sentences (K2328 reads them from `tools/launch.py` and `tools/regen/route.py`).

## 12n. Reset this device (`frame/lib/device_reset.js`, `device_reset_view.js`, alpha 7, cases K2314 to K2317, K2331)

The registry of what the suite writes (keys, databases, caches, service worker) and the order of the gesture are in `device_reset.js`; the window is in `device_reset_view.js`.

- **« exclusive » origin** (`originClass`): the gesture then clears the WHOLE origin (every key, every database, every cache, every service worker of it). That supposes that the address and the port are the suite and nothing else. Behind a proxy or a NAS that serves other applications on the same origin, it would clear their storage too: a network the person does not control is « shared » (only what the suite wrote, from the registry), and the private-network test of `originClass` is the one place that decides it. Whoever puts the suite behind such a proxy on a private address must know it.
- **Unsaved missions** (`unsavedMissions`, case K2331): `defaLocalStore:pending` (`shared/browser_store.js`) counts the changes of missions since the last backup, and the browser may hold the ONLY copy (SOG-0880). The confirmation NAMES the loss (the count and the drafts) and gives the way out (« Enregistrer d'abord » opens Settings › Maintenance › Full backup, the existing gesture; it resets nothing); it is not a refusal, because the button exists to erase everything. The count is read strictly (an integer from 1 to 1 000 000; a key that is present but unreadable says the generic sentence; 0 or absent says nothing). « Réinitialiser quand même » never has the focus at the opening and acts only on a real gesture.
- **Databases held open by another window** (`blocked`): the view does not close the connections of the other windows (`missionCore`, `sia-map-parser`, `FlightPerfCache` do not close on `versionchange`); the profile and the settings are already cleared when a database proves held, and the sentence says so.

## 13. Service screens (`APP.screens`)

A service screen is not a module. It is a screen of the frame, opened over the current module like Settings and the
roadmap, whose drawing belongs to a service. The frame knows only its declaration, and its code names no service.

```js
screens: [{ id: 'sources', scripts: ['aerodb/airac.js?v=0', 'aerodb/catalogue.js?v=0', 'aerodb/sources.js?v=0'], level: 3 }]
```

- `scripts` (relative to `frame/`) load in order the first time the screen opens. The script registers itself:
  `window.SogScreens[id] = { screen(view, ctx) }`.
- `level`: below it, the frame shows "This screen is not offered at this usage level" and loads nothing more.
- `reads` / `writes` declare the screen's data adapter, as a module's `meta`.
- **The current airline** (6 Nov 2026, V3_SPECIFICATION § 10.38 step 1; the frame's lot, the chooser and the migration are Réglages',
  the readers Features SOG's):
  - `await FrameData.airline()` → `{ code, name, settings, fleet }`: the current airline of the device. `settings` and `fleet` are
    the parsed files as read (`settings` an object, `{}` when absent; `fleet` an object or `null`): **untrusted input** (§ 10.36),
    to escape by whoever displays them; `name` is cleaned (80 characters at most, no control character).
  - `await FrameData.airlines()` → `[{ code, name }]`: the known airlines for a chooser — those of `data/airline/index.json`
    (`{ airlines: [{ code, name }] }`, written by the migration), then **« personnel »** (`perso`) always last. Codes are
    `^[a-z0-9]{2,8}$` (others, repeated ones, `perso` and `default` dropped), twenty airlines at most; an index with no valid entry
    is no index.
  - `await FrameData.setAirline(code)` → `true`, or `false` (unknown code, nothing changed). A change of airline fires the window
    event **`frame-data-airline`** (`detail: { code, name }`), once; the same choice again fires nothing. The choice is a setting
    of the device (meta `airline`, like the design): never synchronised, never in the repository.
  - Where it reads: `data/airline/<code>/settings.json` and `fleet.json`; « personnel » reads
    `pilot/<trigram>/airline/perso/settings.json` and `fleet.json` (synchronised with the rest of `pilot/`), **created empty at the
    first request** (`{ schema, code: 'perso', name: 'Personnel' }` and `{ schema, aircraft: [] }`). **Without `index.json`**
    (before the migration) the airline of today: `data/airline/settings.json` and `fleet.json`, code **`default`**, so nothing
    changes on screen. No choice made yet (or a choice no longer known): the first airline of the index.
  - `airline()` also returns **`root`**, the airline's folder (`airline/` for `default`, `airline/<code>/`, or the personal folder):
    a file an airline names (its logo) is taken from there and nowhere else.
  - **`ctx.airline` follows the current airline** (since the frame's second lot, 9 Nov 2026): it is built from `FrameData.airline()` —
    `{ code, name, site, logo, pages, networks }` (`networks`: the simple fields of `settings.networks`, text / number / boolean, eight at
    most) — and the `frame-airline` event fires when it changes, including when the choice changes (`frame-data-airline`): the
    header, the switcher's subtitle, the site relay and the logo follow, with no reload. The logo stays a png / webp checked by its first
    bytes, 512 KB at most (audit 157), and is **taken in the airline's own folder only** (`logo.png` or the full path `airline/<code>/logo.png`;
    another folder is refused like any bad logo: the tinted plane, said once to the administrator). Without an index, the airline of
    today as before.
  - Not in this lot: the chooser and the migration (Réglages), the readers (Compagnie, Missions, report, Fuel, Statistiques).
- `FrameData.lastPushed()` (5 Nov 2026, SOG-0029; the Synchronisation card): `[{ path, at, result }]` — what the last
  synchronisation **that tried a send** took, file by file: `at` the time of that pass (ISO), `result` `'ok'` or the reason the
  transport gave (`403 …`, `refused: …`, an error text, 120 characters at most). The last send only, never a journal: a pass that
  sends nothing (empty queue, offline before the commit, no trigram, local transport) leaves it as it was; the next send
  replaces it. Kept on the device (meta `lastPushed`), never emptied by the layer, `[]` before the first send; 200 files at
  most. Read without effect (no pass launched, nothing written); never the text of a file.
- `FrameData.readBytes(path, { max })` (1 Nov 2026, the airline's logo): the bytes of a file of the data repository
  (`ArrayBuffer`) or null — its revision in the known tree, read by the transport's `readBytes` (GitHub, GitLab: the raw
  blob; the launcher: `data/<path>`), kept on the device by revision (meta `bytes:<path>`), the kept copy offline; larger
  than `max` (512 KB by default): an error `err.tooBig`, nothing kept. Never decoded nor trusted there: the caller checks the type.
- An application may declare `elsewhere: { <module id>: <application id> }` (1 Nov 2026): the address of that module, opened
  in this application, is replaced by the same address in the other one (`#fuel?mission=<id>` from Company opens Fuel in
  Pilot; `#missions` in Pilot opens Company). A module writes its usual address; the frame hands it over.
- `launcher: { routes: [...] }` (29 Oct 2026) gives `routes()`: the launcher client reduced to those routes, as a
  module's `ctx.launcher` (`call`, `job`…), or null without a launcher on this workstation (or from a paired device). The
  Pilots' tokens screen declares `gitlab/tokens`, `gitlab/tokens/revoke`, `gitlab/admin/branch` (the data branch opened
  to Developers, 1 Nov 2026) and `gitlab/admin` (the administrator's token
  tested and saved, 1 Nov 2026). Before drawing, the frame checks them against
  the launcher's published table (`GET /__setup/routes`, read once per detected launcher, R-C4): one missing and the screen
  says « Le lanceur de ce poste est plus ancien que cet écran » instead of drawing; a launcher without the table, nothing
  checked (noreg A48).
- `github: true` gives `github()` (the device's GitHub transport: `head` / `tree` / `commit`, **the token never leaves the
  transport**, or null) and `githubInfo()` (`{ repo, branch }` or null). Without it, neither exists.
- The context: `{ t, lang, notify, ask, data, aerodb, level(), launcher() }` and the GitHub pair above.
- One navigation at a time: a screen left while its scripts load draws nothing.
- Today one: aerodb's Sources screen (`#sources`, Full level, reached from the Administration card; `frame/aerodb/SPEC.md`
  § 5 sexies): links only, no data adapter, no GitHub transport. It replaced the data laboratory (`#datalab`) on 28 October 2026.
- A module still never calls `fetch`; see the debt in § 7 (`ctx.launcher`).

## 14. The weather layer (`ctx.weather`, `frame/lib/weather_store.js`)

One weather store for the device, shared by every module: one cache, one count of the calls to Open-Meteo, one choice of
model by region. A module never calls Open-Meteo, aviationweather.gov, metar.vatsim.net or avwx.rest itself any more: it
asks `ctx.weather`, which answers from the cache first and calls out only for what is missing.

Readers (later lots, not this one): fuel's `winds.js` / `aloftFetch` → `ctx.weather.aloft` (Features SOG); Atmosphere,
rewritten on `ctx.weather.grid` and `ctx.weather.world`. Until they switch, `modules/atmosphere/weather_store.js` and
fuel's own request stay (dated debt, SPEC § 4).

### 14.1 The calls (all asynchronous; the store loads at the first one)

| Call | Gives |
| --- | --- |
| `aloft(samples, when, opts)` | winds and temperatures by pressure level at the points of a route: `{ model: { id, name, short }, run, time, profiles: [{ lat, lon, time, levels: [{ hPa, ft, tC, dir, kt }] }], weight, requests, cells }`, one profile per point in order (the shape fuel's `winds.profiles` gave). `samples`: `[{ lat, lon }]`, 24 at most (fuel's `samples(points, 50, 24)`); `when`: seconds, ms, ISO text or Date (the profile is at the nearest hour), OR an array of them, one per place (the hour of passage of each place, SOG-0928: still ONE request, the days go up to the last passage; `time` is the first place's, `times` gives all); the model is the one of the middle point; `opts.topFt` (ft, pressure altitude): the HIGHEST level the computation will read (flight level, the levels a decision compares, the fallback level): above the last level of the base list (200 hPa, by `paFt`) the request also asks 150 and 100 hPa (48 variables instead of 42), otherwise it is exactly the request of before and no kept cell is read again; a model that does not list them is asked again without them (they are `optional`), the wind is never lost |
| `grid(places, when, vars, opts)` | hourly forecasts of a set of places (Atmosphere's grid): `{ locs, model, run, weight, requests, cells }`, `locs` in Open-Meteo's shape (`{ latitude, longitude, elevation, hourly: { time, <var>: [...] } }`, one per place, at its cell's centre). More than 400 places: refused (error with `tooMany`), never cut silently |
| `cost(request)` | what a request would cost, asking nothing (31 Oct 2026, Atmosphere's « ≈ n calls » before « Charger »): `request` is `{ kind: 'aloft', samples, when, model? }` or `{ kind: 'grid', places, when, vars, model?, days?, from? }`, read exactly as `aloft` and `grid` read theirs (one computation for both); `{ model, weight, requests, cells, cached }` — the weighted calls of what the cache lacks, from the cache and the run already known only (never Open-Meteo, not even its metadata). An estimate: a newer run or a variable the model refuses changes the count at the load. `null` without a place |
| `metar(ids, opts)`, `taf(ids, opts)` | `{ items: { ICAO: aviationweather.gov's JSON form }, source: 'launcher' \| 'direct' \| 'cache', noTaf, offline }`; kept 30 min per aerodrome. With a launcher: aviationweather.gov, by 40. Without: metar.vatsim.net (raw, decoded by `frame/lib/metar.js`) and avwx.rest with the device's weather key (added by the frame's `net`, never seen by a module); no key → `noTaf: true` |
| `sigmet({ cacheOnly, families, auto })` | the SIGMET and AIRMET of aviationweather.gov, the two families of its public feed (`isigmet`: the world by FIR; `airsigmet`: the United States) in ONE form (`frame/lib/sigmet.js`): `{ items, at, source: 'aviationweather.gov', cacheOnly, missing?, skipped? }` — `skipped`, only when above 0: the elements the reader dropped (unreadable, or hours no date can show: K3711), kept with the copy of the family and added over the families; a caller that shows a total of read SIGMET adds it to its count (the head of a map then keeps the total only when its counts agree); `items` the SIGMET of the families asked for (`families`, a list; **the default is `['isigmet']` ALONE**, the decision of the ergonomist, 24 Dec 2026: `airsigmet`, the United States, is read only when the caller asks for it explicitly; a name that is not a family is ignored, nothing known gives the default) (`kind` is the family and its name stays stable: a module translates it), `at` the time (ms) of the OLDEST family served, `missing` the families asked for that gave nothing (not read, no copy kept), absent when all are there. **A partial read never passes for « no SIGMET »**: `items: []` without `missing` means the feed was read and was empty (`204` included). One reserve per family (`cache/weather/sigmet/<family>.json`, the unified form, never the raw feed), kept 30 min; read only when a module asks, through the launcher's relay (the site sends no CORS), ONE request at a time per family — **for every page of the workstation** (31 Dec 2026, SOG-1003, K3669: one lock between pages, Web Locks, held for the time of a reading; the page that waits reads the kept copy again once it holds the lock and asks nothing when it is fresh; the families of one reading still leave together; without the API each page reads for itself) —, at most one read per 30 min per feed, the answer kept and reused AFTER an error too (the host decision of the ergonomist, 24 Dec 2026): an error of the host (an HTTP code, an unreadable feed, or, the form the application really produces, a failure the launcher's relay marks offline AFTER the send (503, `X-SOG-Offline`, `X-SOG-Reason`: `timeout`, `reset` or `refused`) — a site that no longer answers; a bare exception of the network, which the application does not produce, is treated the same) puts THAT feed at rest for 30 min, a 429 puts BOTH at rest (30 min, or its Retry-After if longer, one hour at most); during the rest no request leaves, the kept copy serves, and without a copy the call throws `paused` (+ `wait` in seconds, + `status`: « the site asks to wait »); offline without those reasons, unreachable and `busy` put nothing at rest, **the attempt is stamped BEFORE the request** (`cache/weather/sigmet/tried.json`, merged; a page closed on the way loses the write of the answer, not the time; an attempt that did not reach the host gives its time back) and **`auto: true`** (the automatic reading, never a gesture of the pilot) waits 30 min after the last attempt — a gesture always goes out —, and **the rest is kept** (`cache/weather/sigmet/rest.json`, read again at EVERY read of a family and merged without ever shortening a rest already known: the refusal of one page holds for the others, a reloaded page sends nothing during it; a rest further than one hour away is ignored); **a « busy » of the launcher's relay is not the host** (503 with `X-SOG-Reason: busy`): it is thrown as offline (`offline`, `busy`, `reason: 'busy'`), no rest and no failure counted, the kept copy serves, and the next gesture tries again. A read that fails (or a rest) serves the copy kept when it is under 3 h old (`at` says how old: the screen says it), else the family is `missing` (3 h is a starting value: beyond it, SIGMET issued since are unknown). Throws only when no family gave anything (`unreachable` without a launcher, like `taf`; `offline`; `status`; `paused` with `wait`; `badFeed` for an answer that is not a JSON array or that exceeds the reader's bounds — more than 2000 items, 24 rings per item, 400 points per ring or 200000 points in all, S4: such a feed is an unreadable feed, at rest and never kept) and never carries a word of the feed. `cacheOnly`: the reserve only, nothing asked; with nothing kept: `items: []`, `at: 0`, `missing` the families asked for, no throw (24 Dec 2026, Features' F465/F466, bench A25, case K3050) |
| `world(k, { alt, fresh })` | the published synoptic world forecast (Atmosphere): without `k`, its index (or null); with `k`, step `k` (or its pressure-level file with `alt`). Read from the same origin: `<suite root>/weather/world/` (the publication), **else `<suite root>/data/weather/world/`** (what AeroDB writes in `data/`, git-ignored, outside the launcher's tree, served by the launcher; SOG-0138), in that order and nothing else; the steps are looked for first where the index was found; absent from both, `null` (no publication); kept in `cache/weather/world/`; the index is fresh for 6 h, retried at most every 10 min; `fresh: true` reads the index again at once, past the 6 h and the 10 min (after the launcher built a publication, SOG-0138) |
| `modelFor(lat, lon)` | the model of a region belongs to this layer (Fuel and Atmosphere import it from `frame/lib/weather_store.js`; Fuel's `winds.js` no longer relays it, 31 Oct 2026); `{ id, name, short }`: Météo-France (lat 38–55, lon −10…16), else ICON (lat 30–72, lon −30…45), else GFS |
| `run(model)` | the model's last run (Unix seconds) or null; read from Open-Meteo's static metadata, kept 10 min, counted 1 when the provider answers (24 Dec 2026). A "seamless" model has no metadata of its own: the run is the one of the model that carries its pressure levels and gives its short name — `meteofrance_arpege_europe` for Météo-France ("ARPEGE"; not AROME HD, run every 3 h, surface only), `dwd_icon` for ICON, `ncep_gfs025` for GFS. The run shown with `aloft` is therefore the one of the winds and temperatures aloft |
| `spentToday()` | the weighted calls of the UTC day on this device |
| `share()` | the share of the 24-hour quota used: `{ pct, kind }` (`dayShare(spent())`, see Quota) |
| `shareOf(w)` | the same rule as `share` for ANY weight (the cost of a request, a total): `{ pct, kind }` = `dayShare(w)`, the part of the WHOLE 24-hour quota that weight would use (not of what is left), read from no ledger; a screen shows it from 1 % (`kind` `part`), says nothing below (`under`, `zero`) |
| `resumeAt(w)` | the exact instant (ms, no rounding) a request of weight `w` could leave: the first moment the ledger, its entries leaving at their time + 24 h, lets `spent + w ≤ the limit`; `null` when nothing is to wait for or never (`w` alone over the limit). The refusal `quota` carries it: `{ quota: true, spent, weight, resumeAt }`. The screen says it, it does not compute it |

`opts` of `aloft` and `grid`: `model` (an Open-Meteo `models` id, to force one), `cacheOnly` (nothing is asked, not even the run time of the model: the one already known, else the blind 30 min validity; null when
something is missing — draw at once from the device, then ask), `stale()` (true when the answer is no longer wanted: a
wait for the minute limit stops), `onWait(seconds)` (said to the pilot while waiting); `grid` also takes `days` and
`from` (ms, the first day when it is past — a flight dated before today, read from its departure's day, 92 days back
at most; Atmosphere, 30 Oct 2026). Without `from` the days start today, as before.

Errors carry a mark, for the module to say why in its own words: `offline`, `unreachable`, `status` (HTTP), `quota`
(the day's limit is reached), `stale`, `tooMany`, `incomplete`, `paused` (a 429 put the reader at rest; `wait` seconds), `badFeed`.

### 14.2 The cache

- `cache/weather/<model>/<cell>/<UTC day>.json`, policy `cache`: never synchronised, never in a device backup
  (`FrameData.dump` / `load` leave `cache/weather/` aside, the ledger included).
- A cell is a square at the model's resolution, 0.1° at least (GFS 0.25°), named by its centre (`47.15_-1.65`).
- **Expected precision**: Open-Meteo is asked at the centre of the cell, not at the point itself, so that every reader
  shares the same answer. A point moves by up to half a cell: 0.05° (about 3 NM in latitude, less in longitude) at 0.1°,
  0.125° with GFS. LFRS (47.157° N) is read at 47.150°. On a route quote this gives about 1 kt of wind and a few kg of
  fuel against a request at the exact points (fuel, 28 Oct 2026): the contract, not a fault.
  Longitudes are wrapped by `frame/lib/geo.js`: a point at 179.96° E and one at 180.04° W share a cell.
- A file holds the hours of one UTC day, variable by variable, for one run: `{ schema: 1, model, cell, size, lat, lon,
  elevation, day, times, vars, refused, run, at }`. Variables asked later are merged into it; a new run replaces it whole.
- Fresh for 6 h when the run is known and unchanged; 30 min when it is not known.
- Past days are removed once a day (mark `cache/weather/pruned.json`), METAR and TAF older than a day too.
- A variable a model refuses (400; cloud cover by level, optional surface fields) is asked again without it, and noted
  `refused` for that day and cell: never asked again.

### 14.3 The calls to Open-Meteo

- Only what is missing is asked: the cells, the days and the variables absent from the cache. Cells missing the same days
  and the same variables go in one request (`start_date`, `end_date`, one `latitude` / `longitude` list).
- Two readings of the same cells at the same time wait for each other: one request.
- Nothing is ever asked outside the flight's grid (the points a module gives); the world map is the published file.
- **Quota.** `cache/weather/ledger.json`: `[time ms, weight]` over a sliding 24 h, at Open-Meteo's weight (one place with
  up to 10 variables = one call, pro rata beyond: 9 places × 42 variables = 37.8). The store waits before 540 a minute and
  stops before 9,000 a day (Open-Meteo's 600 and 10,000 less a 10 % margin; error `quota`).
- **What counts** (24 Dec 2026, BUGS' finding, the ergonomist's rule): ONLY a call the provider answered, even with a refusal (400, 429). A call the network refuses (offline, unreachable, the pause before departure) writes nothing: the call is admitted in memory, its weight enters the two limits while it flies, and the ledger is written when the answer comes (`done(true)`). A 400 retried without the refused variable counts once (the first call). The run time (`meta.json`) is a call of weight 1.
- **`dayShare(spent)`** (exported by `weather_store.js`, read by the frame AND by Atmosphère; the screens never write 9,000 or 10,000): → `{ pct, kind }` over the 24 sliding hours that the limit tests; 100 % = the daily limit with its margin; `kind` is `zero`, `under` (below 1 %) or `part` (`pct` the rounded integer, 100 at most); no text.
- The share is a line of the Status block: "Weather: {p} % of the 24-hour quota used" (« moins de 1 % » under one percent, « 0 % » at zero; sub-line "Open-Meteo forecasts"), shown once the ledger holds an entry.

### 14.4 What does not change

- Without a trigram nothing changes: the cache is local to the device anyway, nothing of it is ever pushed or exchanged.
- `ctx.net` stays for every other call; the weather hosts stay reachable through it for the modules not yet switched.

## 15. The workstation's launcher, publication, end of cycle (lot D0, 28 Oct 2026)

Services for the **Data** module (`modules/data/`), open to any module that declares them. The frame keeps the launcher,
the token and the repository; a module gets capabilities, never the transport.

### 15.1 `ctx.launcher` — the launcher of this workstation

Declared in `meta`, like `reads` / `writes`:

```js
launcher: { routes: ['regen/', 'vfr-import'], read: ['sia/', 'proc/', 'local/'] }
```

- `routes`: the launcher's routes the module may call (`/__setup/<route>`); a route ending in `/` covers what is under it.
  `read`: the prefixes of `data/` it may read as a stream.
- `ctx.launcher` is **null** when no launcher serves the page, on a paired device of the local network (`lan`: every
  `/__setup/regen/*` route is refused there) and without a declaration. Test it before drawing a launcher button.
- Anything not declared is refused at once, without a call: `{ ok: false, status: 403, refused: true, route }`. A route or a
  path that would leave its place (`..`, an absolute path, an encoded or backslashed one) is refused the same way.
- Nothing throws. The calls:

| Call | Gives |
| --- | --- |
| `info()` | `{ host, data, dataGit, lan }` (a copy of the frame's survey) |
| `state(res)` | **the state of the launcher** (15 Dec 2026, case K1751): `await ctx.launcher.state(res)`, `res` being what `ctx.launcher.call()` returned for ONE request (the body as it is, `{ ok: false, status, … }`, or `{ ok: false, offline: true }`: no answer; the cadre's `request()` result `{ status, body }` is read the same way), gives `{ kind, tone, text, running? }` — `kind` `unreachable` (tone `warn`, orange: the ONLY state that says « ne répond pas »), `busy` (tone `grey`: « Reporté : le lanceur travaille (Base · Télécharger). »; the job is read on `regen/list`, 1.5 s at most, when the answer is missing or does not name it), `unreadable` (`warn`), `refused` (`warn`: HTTP ≥ 400 or `ok: false`), `norepo` (200 with `repo: false`: **no sentence**, the module writes its own line) and `ok` (no sentence). One sentence per state, four languages; never write « le lanceur ne répond pas » by hand. |
| `busy` | « Le lanceur est pris » (SOG-0658, reworded SOG-0916 b): `busy.text(refusal, { waits })` → « Le lanceur est pris : Base · Télécharger (fr, gb), depuis 2 min. » from the `running` of a 409 refusal, in the four languages: the name is the one of the panel « Launcher jobs » (one name per job everywhere), « depuis » is a DURATION formatted by the frame (never a time, « plus de 24 h » beyond a day), and « Votre demande partira dès qu'il aura fini. » is added ONLY with `{ waits: true }` — pass it when your caller starts its request again by itself (`busy.later`, `waitFree`): there is no real queue, a refusal stays a refusal. `busy.link()` → `{ label: « Travaux du lanceur (n) », href: '#settings?card=jobs' }` (n = running + waiting, read in the background from `regen/list`) or **`null`** when the launcher gives no list (older launcher, paired device): draw nothing then. Put the link on every « … en cours » / « pris » line you write; `busy.later(label, run, { key })` holds THE request of the screen (one per screen, a new one replaces the old one; **the same request** — same `key`, by default the same label — as the one that waits or is being sent again changes nothing: no second note, no replacement, SOG-0659): « En attente : {label} » with « Annuler », it starts alone when the station is free (a new refusal keeps it waiting) and is dropped by « Annuler » or by the unmount; `busy.cancel()`, `busy.pending()` (the label or null). Use it where a refusal `res.running` / `res.reason === 'busy'` used to be dropped. |
| `call(route, body?)` | GET without a body, POST with one (JSON). The route's JSON, or a refusal (below); a 404 says `message: 'unknown route'` (a launcher older than the module: « relancez-le à jour ») |
| `job(route, body, { onProgress, signal })` | starts a long job and follows it to its end: `{ ok, state, result, … }`. Two common rules for every gesture that starts a computation (SOG-0659, case A602): **an identical request** (same route, same body) to the one this screen has running is not sent again — it joins it (one POST, one shared result; if the one who started it abandons it by its `signal`, the joiner starts for itself); **« busy » is never returned for the operation this screen itself started** — the 409 carries `running.id`, and when that is a job this screen follows (`resume` counts), `job` waits for its end and the request starts alone, so the screen has no refusal to dress up. A job started by another hand (another screen, another device, the panel) is still refused with `reason: 'busy'` and its `running`, as before. **A job the page cancels (its `signal`) is followed to its real end, silently** (18 Dec 2026, case A622): after the `/cancel`, `job` keeps reading the job (the close polls, then `poll`) while its state is `running`, for at most `CANCEL_END_MAX_MS` (10 s), and returns `{ ok: false, cancelled: true }` AT ONCE (the screen that cancelled says « arrêt demandé » on the spot; the following goes on apart, silently, until the real end or the bound); nothing is said to the pilot (no note, no progress), and the id stays among the screen's own operations until that end, so the 409 that cites the job still running reads « my own operation » and the next request starts alone at the real end. Any state other than `running` is an end; a job the launcher no longer knows (410) or refuses, or one that outlasts the bound, is not waited for (then the 409 is refused as above, with the words that already exist). **A job ceded to a gesture of the pilot** (`cancelled` + `yielded`, SOG-0841 lot 2) is followed to the job that resumes it, and the screen is told once per cession, by `onProgress({ state: 'waiting', yielded: true, job })` (24 Dec 2026, case A29): that readout carries **only** `state`, `yielded` and the last known `job` — never `step`, `done`, `total`, `unit` or `log` — and the readouts that follow are those of the resumed job (its progress from the start; the cession readout is the only one the frame adds, `state: 'waiting'`: a readout without it is a progress readout, « in progress » — the frame sets no `state: 'running'`). **Rule for every caller: ignore a `state` you do not know** (no NaN, no bar put back to zero, no « other operation »); a `waiting` readout of a view means « ceded to a gesture of the pilot and put back in the queue » (`yielded: true`), never « waits for a lock »; the view of a job (`GET regen/job?id=`) never carries `waiting` — the client says it (the list of jobs uses the word for what waits for a lock: another readout, read only by the jobs screen). The button that started the computation stays off while it runs: that is the screen's own rule, with its cause written |
| `resume(route, { onProgress, signal })` | follows the job running on that route (a reloaded page), or gives the last one's end; null without a job |
| `current(route)` | (SOG-0438) the job running on that route WITHOUT following it: `{ id, set, verb, args, step, done, total, unit, started }` (arguments: simple values only, 20 keys at most), or null without a running job — a reopened page learns what the launcher is still doing (« reading EGGW ») before it calls `resume` to await the end and take the result |
| `read(path, { signal, onBytes })` | `{ ok, stream (ReadableStream), size }` of `data/<path>`, same origin; `onBytes(n)` as it reads |
| `upload(route, file, { name, source, onProgress(loaded, total), signal })` | sends a `Blob` / `File` (up to several GB: it leaves the disk, not the memory) as the body of a POST (`application/octet-stream`, header `X-SOG-Setup`) to a **declared** route, with progress and cancel (XMLHttpRequest: `fetch` has no upload progress). `name`: a hint of the file name (`X-SOG-Name`, URL-encoded, controls removed, 200 characters). `source`: the identifier of the source whose line started the drop (`X-SOG-Source`, `[a-z0-9_-]{2,24}`, anything else sends no header; SOG-0861): the launcher uses it only to choose its refusal (`code: 'form-not-taken'`, `takes`). The refusal of an upload gives `takes` back: a closed list of three words at most, each one of `'pdf'`, `'package'`, `'pages'` (the forms of file the launcher takes for that country); anything else is dropped. Gives `{ ok: true, status, body }` (the launcher's JSON), a refusal in the shape of a call's (`{ ok: false, status, route, message, reason?, wait? }`; 403 and no sending for an undeclared route), `{ ok: false, offline: true }` (network cut: the frame marks the launcher as gone), `{ ok: false, aborted: true }` (signal). Never throws (SOG-0199) |

**A refusal has one shape**: `{ ok: false, status, route, message, reason?, wait? }`. `status` is the launcher's HTTP status
(403 for a route or a path not declared, then also `refused: true`, without any call); `reason` (a short code, 40
characters at most), `wait` (seconds) and `expected` (a closed list of short words, 10 at most, 20 characters each, `[a-z0-9_-]`: the source ids AeroDB expects, on a 422 `unrecognised`; `call` and `upload` alike) come only from a launcher that gives them (429 `'too-soon'`: wait before starting
that verb again), and `running` (SOG-0245; a 409 « busy »: the operation in progress, a **closed set** `{ id, set, verb, args { zones ≤ 12, icao, action }, started, step (120 characters, control characters out), done, total, unit, seen, silent, alive ∈ alive|quiet|stuck|gone|'', cancelling (strictly true) }`, words `[a-z0-9_-]`, finite numbers; nothing without a readable `id`; `call` and `upload` alike); nothing else of the launcher's answer is handed on. Without an answer: `{ ok: false, offline: true,
route }` (or `aborted: true` when your `signal` stopped it).

**Declaring a job's route declares its cancel** (29 Oct 2026): `routes: ['regen/job']` also allows `regen/job/cancel`, the cancel being part of the jobs' protocol (the client sends it itself when the signal aborts); nothing else under it. **aerodb declares its routes too**: `AeroDB.declaration().launcher = { routes: ['regen/job'] }`, next to its reads; the frame
builds aerodb's job from it, as it builds `ctx.launcher` from a module's `meta.launcher`.

**The job protocol is fixed**: `POST <route>` with the body → `{ job: id }`; `GET <route>?id=…` about once a second →
`{ id, state: 'running' | 'done' | 'error' | 'cancelled', step, done, total, unit, log (200 lines), result }`;
`POST <route>/cancel { id }` when `signal` aborts (→ `{ ok: false, cancelled: true }`); `GET <route>` without id → `{ job }`,
the running or the last one. **At unmount** the frame stops following (→ `{ ok: false, detached: true }`): the job goes on
in the launcher; `resume` finds it again.

**The launcher's side** (`tools/launch.py`, `tools/regen_jobs.py`; this workstation only, refused to a paired device):

- `GET /__setup/regen/state`: for this workstation, the local outputs (`sia/base/`, `proc/`, `sia/vfr/`, `AircraftDB/`,
  `sia/mora.csv`: files, bytes, newest, cycle folders), `local/` (never published), the source caches under `sia/<source>/`,
  the commits not pushed that touch the outputs, `pypdf` importable, free space, EAD credentials present (yes / no, never
  a value).
- **The jobs' base and the sets' verbs** (29 Oct 2026): `tools/regen_jobs.py` is the base (one job at a time, the state of
  the workstation, cleaning, gaps, the commit); each set's verbs live in `tools/regen/<set>.py`, owned by its agent (`proc.py`:
  AeroDB), which exports `VERBS = { (set, verb): (fn, check) }` and, if it wants, `MIN_GAP = { (set, verb): seconds }`. The
  launcher loads them (`regen_jobs.load_verbs()`, files in name order, `_…` skipped) when it first needs the jobs; a failing
  file is left aside and named in the launcher's window, the launcher goes on. A verb already defined (by the base or another
  set) is never overwritten: the second file is refused; a set never lowers a gap (the longest `MIN_GAP` wins). A verb is `fn(job, args, ctx)`: `job.step(text,
  done, total, unit)`, `job.log(line)` (both cleaned of secrets by the base, whatever the verb writes), `job.cancelled()`,
  `job.author` (the trigram of the page, the common rule `^[A-Z0-9]{2,5}$`, '' without it); `ctx = { data, secrets, git_cmd,
  git_env }`.
- **One commit for every verb**: `regen_jobs.commit_outputs(ctx, author, paths, message)` → `{ commit: SHA | None, warning }`:
  `git add` and `git commit -- <paths>` of those paths only (relative to `data/`, under the outputs `sia/base/`, `proc/`,
  `sia/vfr/`, `AircraftDB/`, `sia/mora.csv`; any other refused, as `..`, `:`, `*`, `?`, `[`; git reads them as literal paths,
  `GIT_LITERAL_PATHSPECS=1`), the page's trigram as author (no trigram: no commit; never a workstation author), no push. Nothing changed, no repository, git failing: `commit: None` and the reason.
- **A job does not wait for the send** (17 Nov 2026, SOG-0400): before a job the frame sends what waits in `data/` (`before`, SOG-0279) so the job does not read a copy
  five minutes old. A job that only READS what the launcher built — the `READ_ONLY` table of `tools/regen_jobs.py` minus a named list of exclusions (`READ_ONLY_EXCLUDED` = `stats/output`, which may read what a page wrote): `base/status|coverage|cycle|last`, `aircraft/registry`,
  `route/compute`, `route/levels`, `route/fra-points`, `ground/state`, `proc/lnm`, `signalement/lister|detail`; the bench A250 compares the table, the exclusions and the launcher's list — starts at once; any other waits at most `BEFORE_MAX_MS`
  (4 s), then starts with what `data/` holds and the frame says so (notification « the send of your data is slow »). `onWait` gives `{ set, verb, ms, skipped, late }` to the
  frame, which keeps the last ten in the diagnostic (`timing.jobs`). Measured before: « Calculer » started 38 746 ms after the click behind a send of 40 s.
- **The author**: the frame adds the device's trigram to the body of a job's start (`author`, from `ctx.launcher.job` and
  aerodb's job alike); a module never writes it.
- **Kept across a restart** (`tools/.regen_last.json`, never in the repository): the last job and the last start of each
  verb. A job still running when the launcher stopped is read back as `state: 'interrupted'` (`resume` gives it, the page
  says it); a verb's gap (`MIN_GAP`) holds across a restart.
- **A job's headless page** (29 Oct 2026, for the base build of D5): the verb opens its page on the launcher's http
  address with `#job=<id>` only (no token on a command line nor in an address), after `job.offer(payload)`; the page
  claims the token **once** with `POST /__setup/regen/job/claim { job }` (workstation only) and receives `{ ok, job,
  token, …payload }` — 409 if not the running job, nothing offered, or already claimed (`job.token` is never in `view()`,
  the last job's file or a log); the page hands each zone's output back with `POST /__setup/regen/job/put { job, token, zone, files: {
  "<name>.json": "<text>" } }` (workstation only): 409 not the running job, 403 wrong token, 400 a zone outside the job's
  `args.zone` / `args.zones` or a name outside `[a-z0-9_.-]{1,64}.json`, 413 over 64 MB in all (`regen_jobs.PUT_MAX`).
  The route writes nothing: the verb receives the texts by `job.take(zone, timeout)` (`None` on timeout or cancel), writes
  them itself and commits by `commit_outputs`.
  The verb `base/build` (lot D5, `tools/regen/base.py`; args `{ zones, personal? }`, `zones` as a dict at the root of the view, SPEC and INTEGRATION of `frame/aerodb/`) is the first user.
  The verbs `base/fetch`, `base/purge` and `base/pickup` (30 Oct 2026, `tools/regen/base_sources.py`; args `{ zones, personal? }`, `{ zones, what?, dry? }` and `{ zones, dry? }`; SPEC and INTEGRATION of `frame/aerodb/`): the raw sources of a zone, downloaded by `tools/aero_fetch.py` (no commit; `outside_sync` counts the tracked files it modified) and purged (never `sia/base/`, `proc/` or a file tracked by git).
- `POST /__setup/regen/job { set, verb, args, author }`, `GET …/job[?id=]`, `POST …/job/cancel { id }`: one job at a time in a thread;
  `set` and `verb` from a fixed list (`regen_jobs.REGISTRY`), each with its check of `args`; nothing from the page is a path,
  an address or a command. 400: unknown operation or bad arguments; 409: a job is running; 410: no such job; 429 `{ reason:
  'too-soon', wait }`: the verb has a minimal gap between two starts (`regen_jobs.MIN_GAP`: 30 s for `proc/ead-fetch`, `proc/fetch`, `vfr/fetch`, `aircraft/fetch`), the client
  hands `reason` and `wait` on. An error escaping a verb is cleaned (`regen_jobs.clean_error`: the workstation's EAD credentials,
  tokens, session identifiers, `user:password@` and token parameters of an address) before the job's log and its result. Lot D0 has one
  verb, `state/scan` (the state as a job, with its progress); the builders' verbs come with them (lot D2). `proc/ead-fetch` (args `{ icao }`: one
  four-character code, nothing else) reads one aerodrome in EAD Basic and installs it under `proc/manual/`; `proc/eaip-fetch` (same args, the code must
  start with `LF`) does the same from the SIA eAIP of the cycle in force, without credentials, the address being computed by the launcher (aerodb's
  `fetchProcedures` picks the verb by the aerodrome's State; the frame gives aerodb `launcher.job`, built on this client with `regen/job` declared).
  `GET /__setup/update?channel=stable|early|suivi` → the plan `{ ok, channel, current: { head, branch, version, dirty }, target, commits,
  reason?, message, channels, devBranch }` (fetched, nothing changed) and `POST /__setup/update { channel }` → `{ …plan, done, current }`
  (the tag checked out detached or the development branch fast-forwarded; workstation only, 30 Oct 2026; « Mise à jour de la suite »,
  frame/settings SPEC 9a-bis; `tools/suite_update.py`). `GET /__setup/folders` → `{ folders: [{ id, path, exists, from }] }` and `POST /__setup/folders/open { id }` (workstation only, 30 Oct
  2026; the Administration card's « Dossiers du poste », frame/settings SPEC 9a): the folders the launcher knows, opened by id.
  **The jobs of the launcher** (SOG-0916, 11 Dec 2026; `tools/jobs_view.py`, `tools/lock_watch.py`; workstation only: a paired device and the relay are refused, like `regen/job`): `GET /__setup/regen/list` →
  **The progress pill** (15 Dec 2026; `frame/lib/jobs_pill.js`, `jobs_view.js` `work` / `lineHtml` / `endSay`): nothing to call — the frame reads `regen/list` once (`busy.list({ min })`, the reader of « Travaux du lanceur (n) », bounded to 1.5 s; one answer for all) and says what runs in the header pill. A module that starts a job through `ctx.launcher.job('regen/job', …)` is read at once (`sog-job-start`). **A gesture whose page says its own result** (SOG-1002, 31 Dec 2026: « LFTH : 11 procédures lues sur 5 pages. » then, from the follow-up of the works, « … : terminé — 5. ») passes `{ announced: true }` as the third argument of `ctx.launcher.job(route, body, opts)`: the event of the start carries it, the pill says nothing at the end of a job that succeeded (a closed flag, the boolean `true` only; never a list of names). A failure is still said (the pill stays orange until its detail is opened), announced or not. An end count is never written without its unit: a job that sends a bare `done` (no unit of the closed list) ends « finished. » alone. Each entry of the list carries `done`, `total`, `step`, `step_code`, `unit`, `background` and, when the job gives them, `rank` and `ranks` (1 ≤ rank ≤ ranks ≤ 20); the reading of the charts (the verb `charts-build`; the launcher no longer sets `phase: 'charts'` since SOG-0929 lot 4, which is still accepted) is named « Cartes · Lire » and says the WORD of its step code (`step_code`: `package`, `pages`, `eaip`, `vac`, `procedures`, the closed list `jobs_view.STEP`, four languages; the French text `step` that comes beside it is never said, and a missing code — an older launcher — or one out of the list says no word, the count stays), ONE count for all the kinds and « étape rank sur ranks »; no current element is shown but for a job that is neither background nor ranked.
  **Questions to the launcher stay silent** (19 Dec 2026, the ergonomist): an entry of the list that carries `read: true` (the launcher says it: the verbs of `regen_jobs.PARALLEL`, pure readings that write nothing; the frame copies no list) is not said « running » in the pill and says nothing when it ends well; one that FAILS is said as before (the pill stays orange until its detail is opened; the screen that asked says the cause). The end sentence of a real job says a count only if the job returned one (`done` or `total` above 0): otherwise « {job}: finished. », never « finished — 0 ». Case K2079. Without the field the behaviour is the old one.
  **A question is answered in the POST** (19 Dec 2026, Optimisation + the ergonomist; `frame/lib/launcher.js`, case K2130): for a verb of `READ_ONLY_JOBS` (`readOnlyJob`, the only list) the body of the request carries `answer: true`; if the launcher answers `{ ok, job, view }` with the FINAL view of that job (the form of `GET regen/job?id`, state done / error / cancelled, the same id, strictly: a view with no id is not believed), the client reads it as the first poll (same code, same `onProgress` and cut notes) and does not poll; without a usable `view` (absent, still running, another job's, not an object) the polls start as before, `FIRST_POLLS_MS` included. The launcher side is written by Optimisation (`answer` strict boolean, only for `PARALLEL` keys).
  `{ ok, at, held, place, side, reads: [job], max_reads, queue: [entry], locks: [lock] }`. There is NO real queue: a job too many is still refused 409 `busy`; `queue` is the requests that two verbs started
  without a gesture (`ground/fetch`, `base/update` of the zone nat) left to a gesture and that wait to be started again. A **job** is the « busy » summary (`id, set, verb, args { zones?, icao?, action?, level?, levels? }`
  — never a path, a token, an address; `level` is the flight level of a route computation, an integer 10 to 660, never the aerodromes — `age, step, done, total, unit, alive, silent, cancelling`) plus `author` (trigram),
  `screen` and `why` (closed codes, sent in the body of `POST regen/job`; a value out of the list is ignored, the field stays `''`), `auto` and its class of stop: `stop` (`clean` | `late` | `forbidden`), `effect`
  and `also` (what a cut leaves: `nothing-undone`, `taken-stays`, `done-stays`, `zone-not-installed`, `runs-to-end`, `stops-between-levels`, `attempt-consumed`), `cause` (only forbidden: `sync`, `commit`, `report`,
  `zone-install`, `rad-write`, `no-stop`, `unproven`). A verb whose clean stop is not proven in its code is `forbidden` / `unproven`. A **lock** is `{ kind: 'sync' | 'aero-fetch' | 'aircraft-pass', state: 'running' |
  'waiting', age, stop, effect, also, cause }` (a second synchronisation that waits is `waiting`; `sync` rows add `author`, `screen`, `paired`: « from a paired device », never a device name; `aircraft-pass` adds
  `queued`, a number). **Cancel**: `POST regen/job/cancel` `{ id }` as before; `{ id, via: 'list', author? }`: a forbidden job is refused (409 `forbidden`, its `cause`), otherwise `{ ok, job, stop, effect, also }`;
  `{ all: true, author? }`: `{ ok, cut: [id], asked: [id], kept: [{ id|kind, set?, verb?, state?, cause }] }` — the clean ones are cut (reads and the queue included), the late ones are ASKED to stop, the forbidden
  ones stay and are named. The view of a cut job (`GET regen/job?id=`) says who cut it: `cut_by` (`pilot`, `yield` a gesture took its place, `release` a page gave its place back, `guard` the launcher stopped it itself),
  `cut_why` (`guard` only: `silent`, `cancel-ignored`, `orphan`), `cut_silent` (seconds without a sign of life), `cut_author` (the trigram of the page that cut or gave back).
  `GET /__setup/regen/verbs` → `{ verbs: ['aircraft/build', 'base/fetch', …] }` (workstation only, 30 Oct 2026): the « set/verb » of every
  loaded job, so that a page greys at once what this launcher does not know. **Set `aircraft`** (`tools/regen/aircraft.py`, V3 § 10.34 A1):
  `aircraft/fetch` and `aircraft/build` `{ codes }` (ICAO designators; empty: the types of `airline/fleet.json`), the steps `types`
  (Doc 8643), `apd` (EUROCONTROL), `simbrief` in the view's `steps: { <step>: { state, error? } }`, result `{ ok, codes, steps, failed:
  [{ item, error }], reason? }` — fetch fills the workstation's caches only (`AircraftDB/aircraft_http_cache.json`,
  `AircraftDB/icao_doc8643_cache/`), the script writing into thrown-away copies; build rewrites `AircraftDB/aircraft_db.js` and
  `aircraft_perf.js` of the workstation without network (types and SimBrief `--no-network`; APD reads its HTTP cache), not versioned:
  no commit; `aircraft/purge { dry }` the caches only, never a tracked file nor the base (`kept-tracked`); `aircraft/publish { dry }` dry
  the plan `{ remove, copy }`, then the launcher's `aircraft_publish` (written into `AircraftDB/` of the data repository, a commit in
  the author's name, a synchronisation pass); a real publish needs a trigram (`no-author`). MIN_GAP 30 s for `aircraft/fetch`.
  **State verbs** (SOG-0119, 13 Nov 2026; read-only, no network, nothing written, no subprocess): `proc/status { states }`, `vfr/status { cycle? }` and `aircraft/status {}`, the base's `base/status` for the other sets. `proc/status` → `{ ok, cycle, states: { <prefix>: { state: 'up-to-date' | 'stale' | 'missing' | 'n/a', cached: { state, files }, built: { cycle, aerodromes } | null, held: { aerodromes, cycle, older } | null, reasons: [{ code }] } }, counts }` (codes `older-than-cycle` { cycle }, `held-older` { count, cycle }, `reader-changed` { count, expected } `base-came` { count, expected } and `base-changed` { count, expected } (SOG-0862, fragility 7: for the eAIP, entries whose print `baseSig` of the positions read (points and navaids of the base of the cycle, nothing else) differs from that of the base on the disk now, only when the cache of the State is there and the base has a readable point; an entry without a print says nothing; a build clears it) (SOG-0864: a State built for the cycle in force is `stale` when entries of its index carry no stamp or an older version of the reader — a fix rebuilds —, or, for the eAIP, were built WITHOUT the SIA base of the cycle that is on the disk now), `not-fetched`, `not-built`, `ead-per-aerodrome`, `no-source`; SOG-0428: `held` = the aerodromes READ BY HAND of the State (`data/proc/manual/index.json`: count, newest cycle, those of a past cycle); a State built whole for the cycle in force, or with only hand-read aerodromes all of the cycle in force, is `up-to-date` — nothing is expected of the user —, with hand-read ones of a past cycle `stale` (`held-older`), with neither `missing` (`not-built` when downloaded, `not-fetched` otherwise); the « procedures » row of `base/cycle` `datasets` is derived from the same records); `vfr/status` → `{ ok, cycle, state, reasons, cached: { have, expected, remaining }, built: { total, atCycle, older, unknown } }` (codes `partial` { have, expected }, `older-than-cycle` { count }, `unknown-cycle` { count }, `no-base`, `not-fetched`, `not-built`); `aircraft/status` → `{ ok, state, reasons, files: { db, perf }, cached, fleet: { codes, inDb, missing }, published: 'same' | 'differs' | 'absent' }` (codes `no-db`, `fleet-types-missing` { count }). « Up to date » is always what the workstation PUBLISHED for the cycle in force, never what it merely downloaded.
  **Set `vfr`** (`tools/regen/vfr.py`, V3 § 10.34 A1), one element, the AIRAC cycle (`AAAA-MM-JJ`, the one in force by default) in the
  view's `cycles: { <cycle>: { state, done, total, error? } }`: `vfr/fetch { cycle, icaos? }` the cycle's VAC charts (the SIA eAIP's VFR
  atlas, the address computed by the launcher, `proc_sia.vac_url`) into `data/local/vac/<cycle>/` (never versioned); the aerodromes are the
  workstation's SIA base for that cycle (`sia/base/fr/<cycle>/aerodromes.json`, LF… codes) or the list given; a chart already cached is
  not asked again, a missing one (404) is no failure, none at all is `not-published`, no base `no-base`; result `{ ok, cycle, fetched,
  unchanged, notPublished, failed, reason? }`, MIN_GAP 30 s. `vfr/build { cycle }` compiles that cache (tools/report-vfr `vfr_core`),
  checks it strictly (`vfr_import.plan`), writes `sia/vfr/` and commits it once in the author's name (`regen_jobs.commit_outputs`):
  `no-pypdf`, `no-cache`, a compilation error (`failed`) or a refused plan (`invalid`) write nothing; result `{ ok, cycle, summary,
  commit, warning?, failed, reason? }`. `vfr/purge { cycle?, dry }` the cache (charts and their extracted text) of a cycle or of all.
  **Set `proc` per State** (`tools/regen/proc.py`, V3 § 10.34 A1, 30 Oct 2026), beside the two one-aerodrome verbs; args `{ states }`,
  State prefixes (`LF`, `K`; one or two capitals, sorted, no duplicate), the cycle in force (`proc_ead.lib_cycle`), the view's
  `states: { <State>: { state, done, total, error? } }`. `proc/fetch { states }` fills the workstation's cache, never versioned:
  `LF` reads the SIA eAIP's menu of the cycle, then each aerodrome's page and its coding tables (not the charts) into
  `data/local/eaip/<cycle>/` (`proc_sia.download_aerodrome`; a file already there is not asked again; one aerodrome failing goes
  on to the next); `K` the FAA's CIFP of the cycle (`CIFP_yymmdd.zip`) into `data/local/cifp/<cycle>/`. A State read by EAD Basic
  is refused without any call, `ead-per-aerodrome` (EAD_BASIC.md § 1: one aerodrome per explicit gesture, `proc/ead-fetch`); a
  prefix with no source is `no-source`. Result `{ ok, cycle, fetched, unchanged, failed: [{ state, error }], reason? }`
  (`partial`, `failed`, `cancelled`), MIN_GAP 30 s. `proc/build { states }` works offline on that cache: `K` by `proc_cifp`, `LF` by
  `proc_sia.read_aerodrome` reading the cached files only (`no-cache` otherwise); it writes `proc/<cycle>/<ICAO>.json`, merges
  `proc/<cycle>/index.json` (the other States' entries kept) and commits once per State in the author's name; result `{ ok, cycle,
  built: { <State>: n }, commits: { <State>: sha }, failed, noBase?: { <State>: { cycle, unplaced, aerodromes } } (SOG-0864: the State was built without the SIA base of that cycle: how many en-route points stay to place, in how many aerodromes; also one line of the journal and a warning in each file), indexReset?: { <State>: cycle } (SOG-0866, A2: the `index.json` of that cycle was unreadable: kept aside as `<data>/local/proc-refused/<cycle>.index.json.refused` (never in the versioned `proc/<cycle>/`), rebuilt with the States of this build; one line of the journal), kept?: { <State>: { count, aerodromes: [first 20 ICAO], sources: [kinds, 8 at most] } } (SOG-0866, A4: the files of those aerodromes come from another source (`manual`, `cifp`, `dfs`…) and the eAIP did NOT replace them — Q-0357: because their cycle is later than the eAIP's, the same, or not a readable date; one journal line each for the first 20), replaced?: { <State>: { count, aerodromes: [first 20 ICAO] } } (Q-0357: the eAIP of this cycle took the place of a file of another source whose latest `source.cycle` was EARLIER; the old file is set aside, never destroyed, in `<data>/local/proc-replaced/<cycle>/<ICAO>.json` (`<ICAO>-2.json`, `-3.json`… for a later one of the same aerodrome and cycle: never overwritten; a link is never followed); one journal line each for the first 20), noVac?: { <State>: { cycle, aerodromes } } (SOG-0909, ii: the State wrote aerodromes and NONE carries a `charts.vac` — the build is without the network and puts the VAC only when the atlas of the cycle is on this workstation (`proc_sia.vac_local`); one journal line, and the page says « Aucune VAC posée : atlas du cycle absent de ce poste. »), reason? }`. `proc/purge { states, dry }` (dry by default) the cache of
  those States only, never `proc/` nor a tracked file; result `{ ok, dry, removed: { files, bytes }, warnings: [{ code, count }] }`.
  **Every job** runs its subprocesses with a reduced environment (`regen_jobs.child_env`: PATH, the system and temp folders, the
  user's folders, a proxy; never the launcher's credentials; `git_child_env` for git, the base set's headless browser and its git
  included), and **every purge** checks each path against its real place just before removing it (`regen_jobs.inside`,
  `files_under`, `prune_empty`: a link or a Windows junction to elsewhere is refused, `unsafe-path`). **Nothing is written into
  `data/` while a merge is pending there** (`regen_jobs.merge_pending`, an interrupted synchronisation): `base/build`,
  `vfr/build`, `proc/build` and a real `aircraft/publish` return `merge-pending`, the one-aerodrome verbs `failed` with its message
  (aerodb's reasons unchanged). **Every download** of a job goes through `regen_jobs.download`: read by pieces and stopped at a cap
  (200 MB, 50 MB for a VAC chart; `TooLarge`), a redirection followed only to the same host (and never from https to http).
  **Every outgoing request of the launcher** (`tools/outbound.py`, 30 Oct 2026: the IVAO discovery, its token and revocation,
  the IVAO and VATSIM APIs, GitLab, the relayed sites of `/__setup/net`, the airline's pages, the jobs' downloads, `aero_fetch`,
  the SIA eAIP, EAD Basic) carries one named User-Agent, `SOG-launcher/<version> (+https://framagit.org/asr/flight_planner)`
  (EAD keeps a browser prefix before it); urllib's default `Python-urllib/3.x` is refused by Cloudflare in front of
  `api.ivao.aero` (403). Each failure writes one console line, `[sortant] échec <service> : <host>/<path> : HTTP 403` (or
  the network error's kind), never the address's parameters (each path segment is cut at its first `;`: EAD Basic's
  `;jsessionid=…`), a header, a body or a token; a 404 / 410 that a job reads as an absence (a VAC chart not published) is
  not written. The messages carry the code: « IVAO discovery: HTTP 403 ». **Every zip the launcher reads** (the FAA's CIFP,
  the data archive of a first start) is checked before any read (`regen_jobs.zip_check`): the sum of its entries' unpacked
  sizes at most 2 GB (`MAX_UNZIP`, `TooLarge`), the CIFP's entries at its root only. A redirect is followed to the same
  host only, never from https to http (`outbound.SameHost`, the default of every opener that brings no rule of its own).
  `GET /__setup/status` (the detection only, the same shape everywhere; the workstation's own settings are `GET
  /__setup/workstation`, workstation only) also carries `lnm`: the sorted list of Little Navmap database kinds present on the workstation (the
  `little_navmap_<kind>.sqlite` files of its `little_navmap_db` folder; names only, `[]` when absent); `FrameData.launcher.detect()` hands it on in
  `info()`, aerodb uses it as a hint when a State has no coding tables.
- **IVAO's sign-in** (29 Oct 2026, R1b): `ctx.ivao` in the settings context — `status()` → `{ connected, expires_at,
  scope }`, `connect()` (goes to IVAO, back on `#settings?card=ivao`), `disconnect()` → `{ revoked }` (revoked at IVAO by the
  launcher when it can). No `token()` while nothing reads IVAO's tracker for the pilot (R-C3, 30 Oct 2026): the module
  that will read it brings back `token()` and the launcher's renewal (`ivao/oauth/refresh`) together. The routes
  `ivao/oauth/start`, `ivao/oauth/revoke` and the return `GET /__relay/ivao/callback` (one declared route) are open to the
  local network and to the relay (I10).
- **The relay's routes** (29 Oct 2026, R1a): `@route(…, public='lan', relay=True)` opens a route to a pilot's device
  through the airline's relay too (frame SPEC § 3.11); today status, changes, batch, sync, net (noreg I10, I13).
- **The route table** (29 Oct 2026, lot 3c-2): every `/__setup/` route of `tools/launch.py` is a method of the server
  declared where it is written, `@route(method, path…, public='lan' | 'poste')`, gathered in one table `ROUTES` (method,
  path) → (handler, public); `do_GET` / `do_POST` dispatch by it. `public='lan'`: also open to a paired device of the local
  network (the Pilot app's routes: `status`, `changes`, `sim/position`, `lnmperf`, `lnmperf-folder`, `batch`, `sync`,
  `net`); `'poste'` (the default): this workstation only. The local network's gate reads the table — there is no second
  list any more (the old `tools/lan_access.py` lost its `ROUTES`; the devices of both channels: `tools/device_access.py`). A new route is declared with its public, in one place.
  **One list** (refactor R-C4, 30 Oct 2026): the launcher publishes that table (`route_table()`, `GET /__setup/routes` →
  `{ routes: [{ method, path, public, relay }] }`, the workstation only); the frame reads it for its service screens (§ 13),
  and noreg I10 checks its rules instead of a copy of it: a relay route is a local-network route, a local-network route a
  route of the table; each route has its handler; nothing is written outside the table; every route the frame calls and
  every route a screen or a module declares (`launcher: { routes }`) is published. A new route therefore edits one file.
- The frame itself uses the same client for its own calls (Settings' `setup()`, aerodb's `.lnmperf` sheets, the
  simulator's position, the local network's access): no piece of the frame calls the launcher with `fetch` any more,
  except the network relay (`/__setup/net`, whose answer is the relayed site's, not JSON).

**A gesture that needs the launcher is never mute** (SOG-0208, 10 Nov 2026: « le bouton Calculer A → B n'a aucun effet ? … pas de lanceur »).
A button that goes through the launcher must not test `ctx.launcher` and silently return. Three things in `ctx`:

- `ctx.launcherState()`: `'up'` (a launcher serves the page), `'down'` (it answered, it does not any more: stopped,
  restarted), `'none'` (none serves this page: a site, a file opened by hand, a launcher started after the page) or `'lan'`
  (a paired device: its routes are refused). The window event `frame-launcher` (`detail.state`) says it when it changes
  (`down`, then `up` again; `none` → `up` when `Retry` finds one). The window event `frame-identity` (no detail; read `ctx.identity()`) says that the identity of the device changed (the usual aerodrome, the trigram, a network id): once per change, never at the first read nor when another device document changes; a block that draws part of the identity redraws on it (case K3073). The frame learns it from what it already does: a call of
  the launcher client that fails by the network, the data transport's last error, and its own look every minute and at the
  return to the foreground **when that request fails by the network** (SOG-0692, 4 Dec 2026, case A428: no request added, the
  minute not shortened; an answer, even a bad one, says the launcher is there); a launcher that is gone is looked for every
  8 s, and a call that answers finds it again. On a phone (760 px and less), where the header has only the dot of ⚙, each
  departure is also said by one note « Launcher not answering » and the return by « The launcher is answering again. »;
  `ctx.needLauncher`'s own note (reason and « Retry ») takes the departure's place. **A launcher started again is taken as it is** (SOG-0215): its survey (version stamp, `data`, `dataGit`, `lan`) replaces the page's, so the
  « Old version · Reload » cartouche appears by itself when it serves a newer version; one restarted between two passes is seen at the next return to the foreground and every minute. Never Shift + F5.
- **What to restart, and a stop wanted in this tab** (SOG-0984, 25-26 Dec 2026, cases K3243–K3252). The sentences of the frame that tell the user to start the suite again
  (`loadDown`, `screenOld`, the notes of `ctx.needLauncher` and of the load-failure card when the stop was wanted) never write a script name: they take `{quoi}` from `ctx.relaunchWhat()`
  (the same in every screen, Settings included), one fragment in the language of the app, chosen by a code of a closed list that the launcher gives in `GET /__setup/status` while it
  answers: `form` (`windows`, `deb`, `rpm`, `macos`: a suite installed by a package, started from its menu or folder; `null` for a ZIP) and `script` (`lancer.cmd`, `lancer.command`,
  `lancer.sh`: the script of the root of a ZIP). The transport (`FrameData.launcher.relaunch`) reduces them to ONE code (`form` wins); the fragments are « the suite from the Start menu »
  (windows), « … from the applications menu » (deb, rpm), « … from the Applications folder » (macos), the script name as it is (ZIP), and « the suite » for anything else or nothing read
  (never a script name by default). The code is kept on the device (`localStorage` `sogFrame:relaunch`, a value of the closed list) because it serves exactly when the launcher does not
  answer; a launcher that answers replaces it, even by nothing. `screenOld` has three sentences: a named script (`relancez-le à jour ({quoi})`), nothing read (no parenthesis), and an
  installed suite (« install the up-to-date version, then start {quoi} again »: restarting does not update it). **A stop wanted in this tab**: Settings › Stop the suite calls
  `ctx.launcherStopping(true)` **before** sending the order (and `ctx.launcherStopping(false)` if the order is refused); the launcher that then stops answering is « stopped » in this tab
  only (`ctx.launcherStopped()`; `frame-launcher` carries `detail.stopped`): no « not answering » note on a phone, no status line, no 8 s watch (the minute check still finds the suite started
  again by hand), the sync button says « Suite stopped », the screens that load and `ctx.needLauncher` say that the suite is stopped and what to restart, without « Retry ». `ctx.launcherState()`
  stays `'down'` (four values, read by the modules). The arming falls when the launcher answers again, when disarmed by hand, and after 30 s: if the launcher still answers then (the order was
  accepted but nothing stopped), a floating note says « The suite did not stop. Try again. » — never in silence; a reload erases it. Other tabs keep « not answering », which is true for them.
- `ctx.needLauncher({ retry })`, **synchronous**: gives the module's `ctx.launcher` when it can be used (state `up`, `meta.launcher`
  declared); otherwise **null, after one notification, the same for every module**, in the four languages, that says why:
  « the launcher of the workstation does not answer: start it again, then retry » (`down`), « no launcher serves this page: open
  the suite through your computer's launcher » (`none`), « this function is offered only on the computer that runs the
  launcher » (`lan`, no button). `none` and `down` carry a **Retry** button: it looks for the launcher again; found, it says so and
  calls your `retry()` (the gesture again); not found, it says why again, with its button. A missing declaration is
  logged and said as a developer's message (`undeclared`).
- **The same reasons as text, to say them BEFORE the gesture** (Features' request, 23 Dec 2026; `frame/lib/need_words.js`): `ctx.needLauncherText()` returns the sentence of
  the reason (`none`, `down`, `lan`, `undeclared`: the very row `ctx.needLauncher` posts) or `''` when the launcher can serve; `ctx.needTrigram()` returns `{ text, href }` — « Enter
  your trigram: Settings › Identity » and its link `#settings?card=identity` — or `null` once the trigram is set. Neither posts a note nor does the gesture: a module
  shows the sentence beside its button, **never copies it**. The trigram sentence is written once, in `need_words.js`; the Settings (`SogSyncSummary.needTrigram`) read it there.
- `ctx.sayLauncher('down', { retry })` → `true`: for a module whose own call just failed (`unavailable`, or threw) while the frame still believes the launcher `up`, so that `ctx.needLauncher` would say nothing. It says the same note (« the launcher of the workstation does not answer… », with **Retry**), **once**: one key, never a second note beside « launcher gone » (SOG-0692) nor one per call when several overlays fail together; the `retry` of every caller is kept and **each is called once** when Retry finds the launcher again (the card is placed again with no other gesture); not found, the note stays. Only `'down'` is accepted (any other code: `false`, nothing said, one console warning). Case K2075.
- Use it as the first line of the handler: `const L = ctx.needLauncher({ retry: compute }); if (!L) return;`, then `L.call(…)` or
  `L.job(…)`. A call that fails with `{ offline: true }` after that is the launcher gone in the middle: the state is already `down` (header,
  status block) and the next press says why.

What the user sees when it has gone: the sync button reads « Launcher not answering » (not « Offline »), and the Status block
has a line « The workstation's launcher is not answering any more » (a tap retries). Features SOG applies it to « Calculer A → B » and
« Contrôler ».

### 15.1b The page does not reload in a loop (SOG-0209)

The frame notes every reload or redirect it makes (`sessionStorage`, ten seconds). A redirect that is **a link of a chain** — made at the first routing of a page that was
itself born of a redirect of the frame (under 5 s) — and that would be the third in ten seconds is refused (an address change made in the page, a button, is never a link: « Prepare this
flight » three times in a row is not a loop): the
page stays and says « Chain of reloads stopped: <cause> »; the cause is in the page diagnostic (`page.reloads`) and `window.SogFrame.reloads()`. A module never reloads the page
(`location.reload` / `location.replace` of the page are the frame's: use `ctx.consume`, `location.hash`); an `elsewhere` table of an application (`APPS`) must have no cycle.
A reload asked by a gesture (the language of Settings) goes through `reloadApp(cause)` (given to Settings, and `SogFrame.reloadApp`): it is noted as the frame's own, never
counted as a loop (SOG-0484), and when Settings are laid over a module the page comes back with that module mounted and Settings over it, on the same card, so Escape returns to it
(a note in `sessionStorage`, under 30 s, used once; A283).

### 15.5 The airline in the header (SOG-0213)

A **chip** beside the application's name (« Pilote [ITF] ») says the device's airline: its code; the whole name and the kind in the tooltip and the accessible name. It is shown **only when at least two airlines exist**
(« Personnel » counts) and this one has a code (nothing for `default`: a single airline without an index). A tap on the chip opens the airlines as **radio buttons** (seven at most, « Personnel » always the last; name and kind):
a choice calls `FrameData.setAirline(code)`, closes the list and stays on the screen — the modules follow `frame-airline` (on `window`) as before. **Nothing is added to the application selector.** The chip yields, as a last resort,
to the « Old version » cartouche and the sync state (it disappears only when even the cartouche's smallest step does not fit). The words of the kind come from `frame/lib/mission_categories.js` (`airlineText`), the single source.

- `ctx.workAirline(code)`: tell the frame which airline the **work you show** is for (a report, a prepared flight: the code the object keeps, SOG-0181); `''` / `null`: none. When it differs from the device's airline the
  chip carries a mark (`ITF ≠`) and the tooltip says « this flight or report is for X; the device's airline is Y »: changing the airline never rewrites a report or a prepared flight — they keep theirs. Valid while your module is the one shown.

### 15.2 `ctx.publish` — generated files to the data repository, without a launcher

For outputs too big for the data layer's batch (records, 5,000 changes, a copy kept on the device): 20–60 MB, hundreds of
files. Declared in `meta`:

```js
publish: ['sia/base/', 'proc/', 'sia/vfr/', 'AircraftDB/', 'sia/mora.csv']
```

```js
const r = await ctx.publish([
  { name: 'fr', files: [{ path: 'sia/base/fr/2026-10-29/airports.json', text }], removed: [...], message: 'Base fr 2611' },
  { name: 'gb', files: [{ path: 'sia/base/gb/2026-10-29/x.bin', blob }] } ], { onProgress, signal, from: 0 });
```

- **One commit per group, in order** (a zone, a cycle of `proc/`…), each on the head read just before; files sent one by
  one as blobs (text in UTF-8, a `Blob` in base64); the branch advanced **without force**.
- `onProgress({ group, index, groups, files, total, bytes })` after each file.
- Result: `{ ok: true, groups: [{ name, commit, files, removed, bytes }] }`, or `{ ok: false, at, group, groups (those
  done), conflict | offline | cancelled | tooBig | status, message }`. **A conflict** (someone pushed meanwhile) **is
  returned, never overwritten**: call again with `from: at` (the groups done are not redone). A removal of a file absent
  from the repository is dropped, not refused.
- Refused before any call, with `refused`: `'declaration'` (no `meta.publish`), `'path'` (a path outside it, with `path`),
  `'trigram'` (none on the device), `'access'` (no GitHub access on this device). The commit message ends with the
  trigram.
- After the groups, their paths are revalidated (`data.revalidate`): the device reads the published versions at once
  (offline: its copies are dropped and read again on demand).
- **GitHub's limits**: a blob is 100 MB at most (larger: `tooBig`, nothing sent for that group); a tree read is
  truncated beyond about 7 MB (`ctx.publish` never reads the whole tree: it builds on `base_tree`); the API counts its
  calls (one per file, plus four per group): split by zone, not by file.
- The token never leaves the frame's transport; a module never gets `github()`.
- With a launcher, publish through its route (`regen/publish`, lot D2: git on the workstation), not `ctx.publish`.

### 15.3 The end-of-cycle line of the Status block

The frame computes it at drawing time, on every device, from `aerodb.publication()` (`{ base: { <zone>: { cycles,
inForce } }, proc: { cycles, inForce }, … }`; `cycles` is an object keyed by start dates `YYYY-MM-DD`, its contract in
`frame/aerodb/SPEC.md` « For the Données module »; a list of dates is accepted too):

- the newest published cycle of the base (or of `proc/`) is older than the AIRAC cycle in force: « Base aéronautique :
  cycle 2610 dépassé, à reconstruire pour 2611 » (×4);
- or the cycle in force ends within 3 days and nothing is published for the next one: « … : le cycle 2611 se termine le
  25/11, rien de construit pour 2612 ».
- « Build », never « publish » (30 Oct 2026, the user and Simplification): the line said « waiting for publication »
  while the Data module's Publish said « Nothing to publish » — both true, the repository lacks the new cycle and this
  workstation has nothing built to send; the first step is to build.
- Amber (attention). It leads to `#data` only on a workstation with a launcher, at the Full level, once the Data module
  exists; elsewhere nothing to press. Without `aerodb.publication()`, no line (never a guessed one).
- The Data module's own lines (a job running, publications to send) go through its `cache/data/status.json` (§ 10.0).

### 15.4 Workers

The page's policy allows Workers from the suite's own files (`worker-src 'self' blob:`, `tools/csp_policy.py`, the same in
the launcher's and the built pages' policy). A module's Worker script is listed in its `meta.files` (kept offline like the
rest). No outside host is added for it.

## 16. Fuel units (`frame/lib/fuel_units.js`)

A pure ES module, no state, no call, no text (31 Oct 2026, V3 § 10.35 fuel cost): the one place for the density rule and
the conversions between the report's four units. Readers: Settings (the fields' hints), Aircraft and Fuel, aerodb.

```js
import { FUEL_DENSITY, density, toKg, fromKg, pricePerKg } from '../../frame/lib/fuel_units.js';
```

| Export | Gives |
| --- | --- |
| `FUEL_DENSITY` | frozen `{ jet: 0.80, avgas: 0.72 }`, kg/L |
| `density(kind, { sheet, airline })` | kg/L: the type's sheet (`fuelDensityKgPerL`), else the airline's (`airline/settings.json` `fuel.density[kind]`), else `FUEL_DENSITY[kind]`; a value outside 0.5–1.0 or unreadable is skipped; an unknown kind with neither: `null` |
| `lbFromKg`, `kgFromLb`, `lFromUsg`, `usgFromL` | mass and volume (1 kg = 2.20462262185 lb, 1 USG = 3.785411784 L) |
| `kgFromL(l, d)`, `lFromKg(kg, d)` | mass ↔ volume by the density `d` |
| `toKg(value, unit, d)`, `fromKg(kg, unit, d)` | a quantity of one of `UNITS` (`kg`, `lb`, `L`, `USG`) to kg and back |
| `pricePerKg({ value, per }, d)` | the price of one unit `per` brought to the kg (per L ÷ d, per USG ÷ (d × 3.785…), per lb × 2.2046…) |

An unreadable input (missing number, negative price, density outside 0.5–1.0, unknown unit) gives `null`, never an invented
number. A number is a number or a text that writes one, never a boolean nor an array (`+true` is 1, `+[5]` is 5); a kind
is one of the object's own keys, never a name of the prototype (`constructor`, `toString`, `__proto__`; audit line 137). Bench: `frame/lib/test/fuel_units.html` (A53).

## 17. The target of a point on a map (`frame/lib/hit_target.js`, SOG-0343)

The size of a finger is not a setting, it is a fact the device declares (a coarse or a fine pointer): ONE rule for every map. A pure ES module, no state, no text.

```js
import { RADIUS, radiusFor, pick, crowded } from '../../frame/lib/hit_target.js';
const hit = pick(points /* [{ x, y, … }] already drawn, in px like the press */, e.offsetX, e.offsetY, radiusFor(e.pointerType));
if (!hit) return;           // a press that takes nothing reads NOTHING (no access, no fetch)
open(hit.item);             // the nearest point of the radius
```

| Rule | Value |
| --- | --- |
| radius on a coarse pointer (a finger, a pen) | **22 px** (a 44 px target) |
| radius with a mouse | **8 px** |
| two points in the radius | the **nearest** to the press wins; at a tie, the first of the list |
| a press that takes nothing | `null`: the caller launches **no** reading |

`radiusFor(pointerType)`: `'touch'` / `'pen'` → 22, `'mouse'` → 8, unknown → the `(pointer: coarse)` media query. `pick(points, x, y, radius, at)` → `{ item, d, i }` or `null` (`at(item)` gives `{ x, y }` when the items are not already points). `crowded(points, radius, at)` lists the points closer to one another than the radius. Readers: Weather (`modules/atmosphere/screen_map.js`, first), then any map that lets one press a point.


## 18. The opacity slider (`frame/lib/opacity_slider.js`, 16 Dec 2026)

One slider, « Planche ──●── 55 % », for the chart laid on a map: Maintenance › Cartes (`modules/data/planches_map.js`) and the chip of a laid chart on the Carte call the SAME component. The label and the name for the screen reader are parameters (« Planche » on Maintenance, no label on the Carte); the start value is the exported constant `START_OPACITY` (55 %).

```js
import { opacitySlider, START_OPACITY } from '../../frame/lib/opacity_slider.js';
const op = opacitySlider(host, { label: '', name: 'Opacity of the chart', lang: () => ctx.lang(), className: 'my-place', onChange: v => paint(v) });
op.value(); // 0.1 … 1       op.set(.8)       op.refresh() // after a change of language
```

| Rule | Value |
| --- | --- |
| range, step | 10 % to 100 %, 5 % (never under 10 %: a chart that cannot be seen cannot be set) |
| text | by `textContent` only; the value is written in the language of the screen, with a narrow no-break space before « % » |
| place and background | the caller's (`className`); the component brings only its flex line and the hidden rule |
| `onChange` | on each gesture, never at mount |
