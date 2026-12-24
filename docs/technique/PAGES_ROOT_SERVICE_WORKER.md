# The root of the published site and the V2 service worker: a reading, not a run

23 Dec 2026. Joined to the commit that makes the root of the published site the switch page of the presentation site
(`.github/workflows/pages.yml`, step "Site de présentation"). It replaces the "offline" point of the bench case of the
brochure → app → back walk.

**Limit, in clear: read, not played.** The network wall of the bench (`tests/v3/bench_browser.py`) blocks every service
worker (`service_workers='block'`), and the decision of the ergonome (23 Dec) is not to open it. Nothing below was executed
in a browser. No request was made to GitHub Pages.

Read: `sw.js` at the root of `develop`, commit cf7574973a (26 lines), and its registration in `shared/github_data.js:642-645`
of the same commit. Line numbers are those of that commit.

## Who has this worker

| Fact | Line |
|---|---|
| Registered only when access to the GitHub data is configured (`on()` is "a configuration exists") | `shared/github_data.js:46, 642` |
| Scope `ROOT`, the parent of `shared/`: in the published site, the root of the site | `shared/github_data.js:29, 644` |
| So it controls `/`, `/site/` and `/v3/`, except `/v3/frame/`, where the V3 worker has the narrower scope | `frame/app.js:6526-6527` (5b771fa370) |

A first visitor never has it: it takes a V2 page that ran with the data access set.

## What the worker does, line by line

| Lines | What |
|---|---|
| 6 | `SCOPE`: the address of its registration scope |
| 7 | `install` → `skipWaiting()`: a new worker never waits behind an old one |
| 8 | `activate` → `clients.claim()`: it takes the open pages at once |
| 9-11 | each `fetch`: the request and its address |
| 12-13 | left to the browser, untouched: a method other than GET, another origin, a path outside the scope, and `<scope>data/` |
| 14-15 | otherwise it answers itself, with the cache named `sog-app` |
| 17 | **the network first**: `fetch(req)` |
| 18 | an answer that is `ok` and of the same origin is copied into the cache |
| 19 | the network answer is returned, whatever its status (a 404 or a 500 is returned as it is, with no fallback) |
| 20-23 | only when `fetch` REJECTS: the copy of the same address, else the copy ignoring the query (`ignoreSearch`), else a network error |

There is no "cache first", no race with a delay, no list precached at install.

## What the root receives

- **Online**: the new page. The network is asked first (l. 17) and its answer is the one returned (l. 19).
- **Offline**: the last copy seen online under this worker: the redirect to the app if the last visit is older than the
  change, the switch page after it. `/?presentation` offline falls back on the copy of `/` (l. 22), and the script of that
  copy reads the address: an old redirect goes to the app, with the query kept. A browser that has the worker but never
  opened the root under it has no copy: a network error, not an old page.
- **A workstation that still has the old V2 worker** receives the new root at its next visit online: the network first
  (l. 17), and no old worker lingers (`skipWaiting` and `clients.claim`, l. 7-8) — with one reserve, which is not this
  worker's doing: the `fetch` of line 17 goes through the HTTP cache of the browser, and GitHub Pages serves its pages
  with a short freshness time (ten minutes from memory, **not verified**). During that time after a deployment a returning
  visitor may still get the previous root, with or without the worker.
- **The old root kept while online, by this worker**: one case only — `fetch` rejects although the user believes to be
  online (a network that drops, DNS, a firewall). The worker then serves its copy, exactly as offline.

## What would make this reading false

A change of `sw.js` or of its registration on `develop` after cf7574973a; a worker registered at the root by another file
(none found in the registration read here; the V3 worker is scoped to `frame/`).
