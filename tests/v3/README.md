# V3 non-regression suite

One command, no launcher, no data repository, no network, no token:

```
python tests/v3/run.py            # everything (same as --all)
```

The suite checks what must stay true on every screen of the Pilot application (`frame/index.html`) and in the repository,
from the plan in [PLAN.md](PLAN.md): the frame's layout and chrome, the overlay layer and full screen, the sheet, the
Maps, Atmosphere, Fuel, Flightlog and Report screens, the designs, and the repository rules. A case that fails names the
**rule** that broke, the value it **measured** and the value it **expected**, not a selector.

Commands are written `python tests/v3/run.py` (Windows); on Linux or macOS, `python3` where `python` is not Python 3.

Requirements: Python 3, the Playwright Python package (`pip install playwright`), and a Chromium. The runner takes:
- `SOG_CHROME` if set (Windows, the installed Chrome:
  `set SOG_CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe`, or in PowerShell
  `$env:SOG_CHROME = 'C:\Program Files\Google\Chrome\Application\chrome.exe'`);
- else the newest Playwright build under `/opt/pw-browsers`, `~/.cache/ms-playwright` or `%LOCALAPPDATA%\ms-playwright` (the
  build number changes with the container image);
- else, on Windows, Chrome installed under Program Files, Program Files (x86) or `%LOCALAPPDATA%\Google\Chrome`;
- else Playwright's own (`python -m playwright install chromium`).

The output is UTF-8 whatever the console (Windows included). A missing package or browser
stops the run before any worker starts, with the fix printed and exit code 2. Case I5 also
needs `jsbeautifier` and `cssbeautifier` (`pip install jsbeautifier cssbeautifier`) and is skipped, with the reason, without
them. Nothing else, and nothing is written outside `tests/v3/` (the temporary copies of I4 are removed).

## Running

| Command | What runs |
|---|---|
| `python tests/v3/run.py` or `--all` | every case |
| `--changed [<base>]` | the cases chosen by the files changed: `git diff --name-only <base>...HEAD` (default base `origin/v3`) plus the working tree and untracked files |
| `--touched [<base>]` | `--changed <base>` plus the smoke base (`domains.SMOKE`: twelve quick cases, one per area, that open their screen for real): **the pass before a push** |
| `--for <path> [<path>...]` | the cases chosen by these paths, by hand |
| `--grep <id or text>` | a case id (`B2`), an area letter (`B`), or text of a title or tag (3 letters or more); commas for several |
| `--journey <P1,P3>` | the guard cases and the end-to-end case (`J`) of those journeys (section "Journeys" below); added to `--changed` / `--for` when both are given |
| `--tag <tag>` | the cases carrying one of these tags (`overlay`, `sheet`, `maps`, `atmosphere`, `fuel`, `fullscreen`, `design`...) |
| `--designs a,b`, `--widths 390,1280`, `--langs fr,en` | narrow the combinations each case runs in |
| `--wait` | a full pass waits for the heavy pass already running on this computer instead of refusing to start |
| `--jobs N` | worker processes (default: 4, the user's rule of 24 Nov 2026; a wide pass names its number and goes in the evening queue; `1` runs in this process, easiest to debug) |
| (always) | a pass leaves no static server and no browser behind: it closes them by `finally` and its exit handlers (SIGTERM, Ctrl-Break), and the server and every worker watch their pass (`parent_watch.py`) and exit when it is killed the hard way; `--keep-server` leaves the server on purpose |
| `--resume [JOURNAL]` | continue the pass of the latest journal of `tests/v3/runs/` of the SAME head, tracked files and selection: what passed is kept, the rest is played (section "The journal of a pass") |
| `--failed [IDS]` | replay the failed cases of the last `report.json`, in the combinations that failed (section "Replaying a failure") |
| `--failed-scope [BASE]` | the full scope of those failures (their areas and journeys, full grid) plus the cases chosen by the files changed since BASE |
| `--list` | print, run nothing: for paths (`--for`, `--changed`) the areas and the journeys they touch, then the selected cases and how many runs each one has (no browser needed) |
| `--keep-server` | leave the static server running after the run and print its address |

The runner starts its own static server (`static_server.py`, standard library: HTTP/1.1 with keep-alive, a long listen
queue, one thread per connection, fixed file types; `python -m http.server`, one connection per file, ran Windows out of
ports during a run and lost module loads at random) on a free
port of `127.0.0.1`, at the repository root. A run that fails on a file the server did not give ("Failed to fetch
dynamically imported module", a 503 on a module file, a refused connection) is played once more, and the report says
"played twice" with the first error. A run whose **browser** falls ("Target crashed", "Connection closed", the browser
closed) is played once more in a fresh browser before it counts as an error, and the report says "replayed after a browser
crash" (twice: an error "browser crashed twice"); after more than 3 crashes in a pass, the pass gives out 6 runs at a time
for the rest and says so in the console and at the top of the report (`CRASH_LIMIT`, `LOW_JOBS`, 30 Oct 2026). The runner runs the
cases in Chromium, kills the server at the end (even on an error), and exits **0 only if no case failed outside
`cases/known_failures.py`**. It prints one line per case (`PASS`, `FAIL`, `FAIL (known: ...)`, `SKIP`, `ERROR`), the first
failing run with its measured and expected values and the rule, then a summary line, and writes `report.md` and
`report.json` (git-ignored) and, for failures and for A1, a screenshot in `shots/<id>_<design>_<width>[_<lang>][_night].png`.

### Which combinations a case runs in

Unless a case says otherwise (PLAN.md section 0): on the **phone** (390 x 844, `device_scale_factor` 2, touch, `is_mobile`
off) in the five designs `standard`, `metro`, `swiss`, `cupertino`, `material` in French, and once on the **screen**
(1280 x 800, mouse) in `standard`. A case marked `langs4=True` also runs on the phone in `standard` in `en`, `de`, `es`.
Area A also runs once in the night tone. A case result is `FAIL` if any of its runs fails; the report names the first failing
run (`390/metro/fr`) and lists the others. A case whose runs are all skipped is `SKIP`, never `PASS`.

A few cases narrow the combinations in their decorator, and say why in their file: `C1` (the frame's bench, one design),
`A10` (the night tone, `standard` only), `A13` (the Cupertino bar, `cupertino` only), `H4` (the demo pages, one design),
and the cases with `screens=False` that are about the phone's chrome only; `B6`, `B10`, `C3`, `A3` and `H4` run on the screen
only or also on it. The full run takes about 6 minutes with the default 10 workers on the 12-core workstation (287 cases,
836 runs; 16 minutes with 3). The static cases (no browser) run beside the browser workers, and the slowest
cases of the last report are given out first. `report.json` keeps each case's seconds (summed over its runs) and the
20 slowest in `meta.slowest`; `report.md` ends with their table: their fixed waits are the next to replace by a wait on
a condition.

**When to run what** (the coordinator's policy, 30 Oct 2026): before a push, the targeted pass
`python tests/v3/run.py --touched`; the full pass after the push, in the background on the pushed head, and a fix at once
if it is red.

**TWO heavy places on this computer** (decision of the ergonomist, 24 Nov 2026, with a second place since 20 Dec 2026 on the words of the user, « 2 files possibles en parallèle »; before the first decision, two passes at 10 workers each crashed
a browser driver): every pass of `run.py` that starts a browser (a full pass, a targeted one, a single case) takes one of two places, two lock files in the
computer's temp folder (`sog-heavy.lock` and `sog-heavy-2.lock`: what for, process number, process start time, worktree — nothing else, plus `exclusive` for a measure), shared by every worktree: a train and the cases of a session run together. When both places are held the next job **waits** and says every minute
WHO holds the two places (the process, what for, since when, the worktree); it gives up at its `--lock-timeout` (an argument, default 4 h; exit 3, it never runs anyway); `--no-wait` refuses at once; `--wait` is kept and is now the rule.
Three conditions of the ergonomist: **(1)** a measure of time does not share the computer — a pass or a script that gives figures of time (the perf loop) takes BOTH places with `--measure`
(`python tests/v3/heavy_lock.py --measure --label "perf loop" -- python my_measure.py`, `with heavy('perf loop', exclusive=True):`, `run.py --measure`); nobody takes a place beside it; one that ran beside another job says so: `meta.heavy.beside` of
`report.json` and `beside` of its journal line (`heavy_lock.beside()` for a script); a figure taken under load without saying so is refused. **(2)** the wait names the two holders. **(3)** two heavy jobs share neither a port nor a browser profile:
each pass asks the system for a free port (`run.py free_port`) and launches its own browser with a throw-away profile (`lib.py`, `profile_guard.isolate`); the one thing the lock keeps for itself: two jobs of the SAME worktree write the same `tests/v3/report.json`, so the second one waits even when a place is free (it says so).
`SOG_HEAVY_SLOTS=1` gives the computer one place back (the environment can only lower the number, never raise it). A pass with no browser case
(the static ones) is free. The lock is also the ONE entry point of every other script that starts a headless browser (a capture of a
mock-up or of a tutorial, a diagnostic): `python tests/v3/heavy_lock.py --label "what for" -- python my_script.py`, or
`with heavy_lock.heavy('what for'):` in Python. The lock of a **live** process is never freed, however long (past two hours the one that waits says so and waits);
only a **dead** process frees it, judged by its number AND its start time (Windows reuses numbers), said and freed; nobody stops another one's process. Cases I27 (the rules of one place) and I111 (the two places) test it.
**Transition**: the file `sog-heavy.lock` is seen ONLY by the new `run.py` and `heavy_lock.py`; an older `run.py` in another worktree still takes the former `sog-noreg-full.lock`, does not see the new lock and can run beside a heavy job. So, at the push: the tree of Essais (`E:\DEFA-essais`) goes on the pushed SHA before its next pass, and a session that starts `run.py` or a capture script from an older worktree rebases first.

**A pass never sees the profile of the machine** (`tests/v3/profile_guard.py`, case I110; 16 Dec 2026: a test launcher started with `--no-sim` read the real
Downloads folder): `run.py` moves `USERPROFILE`, `HOME`, `APPDATA`, `LOCALAPPDATA` and `XDG_*` to a throw-away folder of the temporary directory before the cases are
imported, and every process of the pass inherits it. What stays real is resolved before: the browser (`SOG_CHROME`, `PLAYWRIGHT_BROWSERS_PATH`), the train register
(`SOG_TRAIN_LEDGER_DIR`), the packages of Python's user site (a `.pth` in the throw-away user site; no `PYTHON*` variable is added); git gets a test identity (`GIT_CONFIG_GLOBAL`,
the LFS filters copied). A script that starts a launcher outside `run.py` calls `profile_guard.isolate()` itself. It is not a sandbox: a program that asks Windows
for a known folder still finds the real one.

**A new screen text is four languages** (SOG-0920, decision of 11 Dec 2026, case I97): `python tools/debt.py --check [BASE]` refuses a row of a TX block added in the diff in French only (with or without a « translation » line), and a « translation » line added to the register; documentation, tutorials and the translations of the help (`frame/help/*.md`) may still be written in French only with their line (`docs/debt.txt`, settled before each release). The texts already owed stay valid, and so do the lines of the register written before the rule (author date before 11 Dec 2026, 15 h Paris, read by `git blame`: it survives a rebase), even when they are new in the diff of a freeze. **At the freeze of a train run `python tools/debt.py --check <base of the train>` (for example `origin/v3`)**: without a BASE the guard compares the tree with `HEAD`, and after a commit that diff is empty — it judges nothing.

**The counter of the heavy jobs** (SOG-0922 follow-up, case I94): every heavy job writes ONE JSON line at its end in `organisation/heavy_journal.jsonl` of the main checkout (`SOG_HEAVY_JOURNAL` for another file; never under a `data` folder): `at`, `who` (the worktree), `session` (`SOG_SESSION`), `cwd`, `head`, `label`, `cases` (the number of cases a pass of `run.py` played, `null` for a capture), `secs` (the lock held), `waited`.

**The gate of the trains** (SOG-0922, the user, 11 Dec 2026: « figer les choses »; `tests/v3/train_gate.py`, cases I92, I93): a **wide** pass of `run.py` needs a **departure** in course.
Wide = a family (`--grep I`, `--grep K`), more than 20 cases, `--all`, `--changed`, `--touched`, `--for`, `--tag`, `--journey`, `--failed-scope`, or no selector at all; free
everywhere: a replay of 20 cases at most, `--failed`, `--list`. The first wide pass launched in a window (12-14 h, 17-19 h, 0-2 h, local time) registers the departure of its slot (a second
pass of the slot is the same departure); it stays in course until the next slot (12 h → 17 h → 0 h → 12 h). Otherwise `run.py` prints « Pas de départ en cours : prochain créneau à 17 h. Train en urgence :
sur les mots de l'utilisateur. » and exits 3. **Urgent**: `python tests/v3/train_gate.py urgent "his words, quoted"` (valid 6 h; without the words: refused). `python tests/v3/train_gate.py status` says what is in
course. The **register** (one JSON line per departure: slot, time, head, urgent, words, worktree) is outside the repository and outside the temporary folder (`%LOCALAPPDATA%\SOG	rains.jsonl`, or
`~/.local/state/sog/trains.jsonl`). **Pre-push (dormant, never installed: the user does not want it; the gate that counts is the departure, the wide pass of `run.py`)**: the code in `train_gate.py` decides, if a hook ever called it, that a push to v3 that only touches the files of `FREE_PUSH`
(today `frame/help/recette.json`) passes, any other push to v3 needs a departure in course (a push does not start one); the diff is the REAL one of the push (from the head of the remote to the pushed SHA);
when the remote has no such branch yet, when its head is not known here or when the push deletes the branch, the diff is unknown and counts as touching everything. `--no-verify` stays forbidden.

### Which cases run for which change (`--changed`, `--for`)

`domains.py` holds the adherence map of PLAN.md section M: a list of path globs in order, each giving the area letters (`B`)
or case ids (`A12`) to run; the first glob that matches a path decides for that path, and the answer for a set of paths is the
union. A path that matches nothing runs `A1` and the area `I`. Examples:

```
python tests/v3/run.py --for modules/atmosphere/module.js    # E, B, C and I
python tests/v3/run.py --for docs/x.md                      # I only
python tests/v3/run.py --for frame/lib/sheet.js             # B, C, D, E, I
python tests/v3/run.py --changed                            # what your branch touches since origin/v3
```

The first line of `report.md` says which areas ran and which paths chose them, the second which journeys they touch. A lot is
good when its selected cases pass and the known failures are the only `FAIL`s.

A helper changed in a module of cases (`tests/v3/cases/*.py`, for instance the fake launcher `_launcher` of `cases/data.py`) also runs **the cases that
use it**, from every file of cases (`tests/v3/case_readers.py`: the helpers whose syntax tree changed, the closure of the helpers that mention them, then the
cases that mention one; `--for <file>` takes every helper of the file). The first line of `report.md` says how many cases that adds and through which helpers.
A comment or a reformatting selects nothing.

A changed `level:` of an application in `frame/app.js` (`APPS.<app>.level`, or a module level inside its block) also runs **every case that opens that application**,
whatever its area (`domains.app_level_cases`, case I115, 23 Dec 2026: N89 turned red with `APPS.company.level = 2` and no file of Missions had changed): the diff of the file
since the base is read, the application is the last `APPS.<name> =` above each hunk, and the cases are those whose source says `app='<name>'` or `?app=<name>`. The first
line of `report.md` says how many cases that adds and for which applications.

## Journeys

A **journey** is a path the pilot walks through the application, in order, across modules: what the user calls a "feature".
`journeys.py` holds the six of PLAN.md section N as data (`JOURNEYS = {'P1': {'title', 'steps', 'paths', 'cases', 'e2e'}, ...}`):

| Journey | Path | End-to-end case |
|---|---|---|
| P1 Préparer un vol | Devis (aircraft, route, level) → quote → `current_flight.json` planned → Carte → Météo → Carte | `J1` (phone and screen) |
| P2 Voler | "Démarrer le vol" → `started` → gear badge green → Carte "vol en cours" → full screen → cancel the start | `J2` (phone, four languages) |
| P3 Rendre compte | Vols without a report → `pending.json` → Status block (Réglages) → handoff → `#report` prefilled → three steps → save → Vols | `J3` |
| P4 Relire ses vols | Vols: totals, filters, search, CSV export | `J4` |
| P5 Installer et synchroniser | no trigram (amber) → Réglages → design → offline and back → conflicts, help | `J5` (phone and screen) |
| P6 Carte de mission | a mission map from Carte › Couches | `J6` (SKIP until `tests/v3/fixtures/` holds a mission) |

Each entry has `paths` (the globs of the files that carry the journey, same syntax as `domains.py`), `cases` (the area cases
that already guard its screens, ranges written as in the plan: `'B1–B4'`) and `e2e`. The end-to-end cases are in
`cases/journeys.py` (area `J`): each walks the whole path in one browser, once on the phone in `standard` and French (J1 and J5
also at 1280, J2 in four languages), clicking what the pilot clicks.

**Which journeys does a change touch?** With `--changed` or `--for`, the runner maps the files to the areas (`domains.py`) **and**
to the journeys (`journeys.py`), adds the `J` case of every touched journey to the selection, and prints one line per journey
before the first case:

```
$ python tests/v3/run.py --for modules/fuel/progress.js --list
Paths: modules/fuel/progress.js
Areas: F I (+A7)
JOURNEY P1 Préparer un vol — modules/fuel/progress.js
JOURNEY P2 Voler — modules/fuel/progress.js
...
```

Read the line as: *this change can break the path P1 and the path P2; the files listed are the ones that put it there*. A file
that carries several journeys prints on several lines (`frame/app.js`: P1, P2, P3, P5). A change that maps to no journey
prints `JOURNEY none (areas only)`: the areas are the whole check. The same lines open `report.md` ("Journeys touched: ...") and
are in `report.json` (`meta.journeys`); a lot's report quotes the line, it is the answer to "which changes touch which path".
`--journey P1,P3` runs those journeys' guard cases and `J` cases without any path.

**A failure names the step**, not only the case: `P3 step 5 (#report prefilled (family, values)): report field navigation.dep:
'' (expected 'LFRS')`. The case stops at the first failed step. A step the suite cannot do (the airline website, a data
repository, IVAO / VATSIM, a language control that does not exist) is **skipped inside the case**: the case passes the steps it
did, and `report.md` and the console print `skipped step: <step>: <reason>` under it. It is never a silent pass.

**What is clicked and what is seeded** (everything goes through `lib.py`: `seed_flights(page, n, reports)`, `seed_plan(page,
started)`, `Ctx.open(flights=, reports=, airfields=)`; a change of cache schema is fixed there only): J1 types the quote by hand
(only the identity and a published base that knows LFRS, LFML, LFMT, LUGEN and NEPIX are seeded, `aero_docs(airfields=True)`);
J2 seeds the planned flight and clicks "Démarrer le vol" and the cancellation; J3 and J4 seed the website log
(`pilot/ABC/site_log.json`) and the reports (`cr/reports/...`), and flightlog itself publishes `pending.json`; J5 seeds nothing.

**Adding a file to a journey, in the same commit as the feature.** When a new screen, record or module file serves a journey, add
its glob to that journey's `paths` in `journeys.py` (and the guard case, if you wrote one, to `cases`); a file that belongs to no
journey is a question for the relay, not a silent gap. Check it with `python tests/v3/run.py --for <your file> --list`: the
journey must appear. A new journey is a new entry plus its `J` case (`cases/journeys.py`, `lib.case('J7', ...)`); the runner
reports a `cases` or `e2e` id that is not registered (`JOURNEYS TABLE ...`).

## Replaying a failure

> A failed case is replayed twice before a lot is called good. First alone, as it failed (`run.py --failed <id>`: same design, width and language), to confirm the fix on the exact failure. Then in its full scope (`run.py --failed-scope`: every area and journey the case belongs to, plus the cases chosen by the files the fix touched), to see what the fix moved around. The lot's report quotes both commands and their summary lines. A fix that passes the first and not the second is not done.

```
python tests/v3/run.py --failed B2            # 1. alone, as it failed: the combinations of B2 that failed in the last report.json
python tests/v3/run.py --failed-scope         # 2. its full scope: its areas and journeys + the cases chosen by the files the fix touched
```

- `--failed [IDS]` reads the **last `report.json`**: every `FAIL` / `ERROR` case (a known failure too, reported as known), and
  runs it **only in the combinations that failed** (`390/metro/fr`, `1280/standard/fr`, `390/standard/fr/night`...), not the full
  grid. `--failed B2,D5` limits it to those ids. No report: a clear message and exit code 2; nothing failed: nothing to replay.
  `report.md` then opens with `Replay of <date of the previous report> : B2`.
- `--failed-scope [BASE]` runs, in the **full grid**, every area (PLAN.md section M) and every journey (guard cases and `J` case)
  the failed cases belong to, **plus** what `--changed` would choose from the files the fix touched (base `origin/v3`, or BASE).
  `report.md` opens with `Scope of failures B2 D5: areas B D, journeys P1 P2, changed: <files>` and the `JOURNEY` lines follow.
- A replay keeps the failures it replays in `report.json` (`meta.failed`), so `--failed-scope` still finds them after a
  `--failed` that passed. The next normal run replaces them.
- `--list` works with both and shows the selection without running anything.
- The lot's report quotes both commands and their summary lines. A fix that passes the first and not the second is not done.

## The journal of a pass

Every run (case x width x design x language x tone) is written, the moment it ends, to `tests/v3/runs/<head>-<date>-<time>.jsonl` (ignored by git; `run_journal.py`): a head line (full SHA, print of the tracked files
that differ, selection, print of the plan), then one line per run. So a pass that is cut loses nothing, and:

- a run that FAILS or ERRORS is printed at once, `!! FAIL <id> [<width>/<design>/<language>] measured: ... | expected: ...` (cut to about 300 characters, no path of the computer); do not wait for the end of a long pass to look at a red;
- a red caused by a page error keeps its STACK (22 Dec 2026, case I114): `stacks` in the result (the first 3 errors that had one, each with its message and the first 4 frames of `error.stack`, 160 characters a frame, the address of the suite dropped so a frame names a path relative to the suite, `at f (/modules/maps/screen.js?v=ab12:381:20)`, every path of the computer `<path>`), printed under the failure in the console, in `report.md` (` - stack: a ← b ← c`) and at the end of the line printed at once (`| stack: ...`): where a `reading 'state'` of a red under load comes from;
- every 200 runs a line of progress (`1200/15000 runs · 2 FAIL · 41 min`) and a PARTIAL `report.json` / `report.md` (`meta.partial`: played of planned);
- `--resume` (same options, same head, same tracked files) plays only what is not played, plus the reds; `--jobs` may change, nothing else; a refusal says why. The report at the end is made from the kept runs and the new ones.

### Where the time goes, captures, the trace of the checks (24 Dec 2026)

- Every browser run carries `t`, its seconds per helper of `Ctx` (`lib.TIMED`: open, ready, settle, wait, tap, key, drag, shot, until, until_doc, quiet, pixels, js — each one's OWN time, a helper inside another counted once), plus `context` (the context, its routes and scripts) and `close`. `report.json` sums them per case (`t`) and per pass (`meta.time_by_helper`). The rest of `secs` is the case's own code and its direct page calls. No verdict depends on it.
- `c.shot` writes its capture in the French runs only, in every design and tone. A run in en, de or es writes nothing and gets `''` back, because captures are read in French (ESSAIS_REGLES, 26/11, point 5; the ergonomist, 24/12). Three things still write a capture in any language: `--shots all`, a case listed in `lib.SHOTS_KEPT_BY` (it uses the path it gets back), and the capture of a failure.
- `--trace-asserts` notes every check of every run, in order, as `[kind, label, expected, verdict, measured]`, in the journal and in `report.json` (`asserts`). `python tests/v3/assert_trace.py BEFORE AFTER [--ids ...]` compares two such passes, before and after a rewrite of a case. It is the proof that the case still checks the same things: same kinds, labels, expected values and verdicts, in the same order. A measured value that moved is reported but not judged.

## Reading a failure

```
FAIL                                   B2   Columns
      [390/cupertino/fr] measured: #maps "Recentrer" distance to the layer right: 12
      expected: 8 ± 1
      rule: frame/INTEGRATION 9.3; fix of 24 Oct
      failing runs: 390/cupertino/fr, 390/material/fr
      screenshot: tests/v3/shots/B2_cupertino_390.png
```

- `[390/cupertino/fr]`: the width, the design and the language of the first run that failed (`/night` for the night tone).
- `measured` / `expected`: the value read in the page and the value the plan gives; `what` it is comes first.
- `rule`: where the expectation comes from (a section of `frame/INTEGRATION.md` or of the specification, or the user's words).
- `ERROR`: the test itself raised (a selector that no longer exists, a timeout waiting for a screen): read the last lines
  printed under it, and fix the test or the screen. It counts as a failure in the exit code.
- A line `a JavaScript error` means the page raised an error from its load to the end of the case; every case checks this
  on top of its own assertion (`pageerror`, `console.error`, and a missing `.js` / `.css` / `.html` file; blocked network
  and the launcher's `/__` endpoints are not errors).
- `FAIL (known: ...)`: a failure carried on purpose (see below); it does not change the exit code.
- `SKIP`: the case cannot run here, with the reason (for instance MapLibre did not start, or `jsbeautifier` is missing).

To look at a failure, run only that case, one process, and read the screenshot:

```
python tests/v3/run.py --grep B2 --designs cupertino --widths 390 --jobs 1
```

## What the suite does for you

- **No network.** Every request to a host other than `127.0.0.1` is aborted, so a test never waits for tiles, a CDN or a
  forecast. The base map style is answered by the runner with an empty one (a background and one empty source that carries
  an attribution), so MapLibre starts, draws the route over it, and has its compact attribution control, as with tiles.
- **A test without network also cuts the launcher: `--no-sim`.** Aborting the browser's requests does not stop the launcher from
  reading online. A launcher started with `--no-sim` starts with the network cut (`tools/net_guard.py`, case I108), its jobs and git
  too. It opens only for the step the user has authorised, on a launch of its own, stopped after it: `--net <exact host>`
  (repeatable, no wildcard). Not covered: a tool run by hand, a launcher started without `--no-sim`.
- **The data of the workstation is watched, then refused (`lib.data_guard`, cases I117 and I118).** A case reads a fixture, never
  `data/` of the checkout nor the `data/` of the main checkout (found through the common git directory, which is how a worktree of
  the code reached the real data repository). An audit hook of Python sees what the process opens, lists (`os.listdir`, `os.scandir`,
  `glob`), writes, creates and removes under those folders. Two modes, `run.py --data-guard note|refuse`: **`refuse`** is the default since 30 Dec 2026 (see below), **`note`** (on request, for an inquiry)
  refuses nothing; each access is recorded (kind, path RELATIVE to `data/`, never a content or an absolute path), the run keeps its
  verdict and carries `data_touched`; `report.json` (`meta.data_guard`, and `data_touched` per case) and a last line of the pass
  list the cases to put on a fixture. **`refuse`** (once the cases read a throw-away folder) raises `PermissionError` and `run_one`
  turns the run into an ERROR « lecture hors fixture : data/… » (« écriture … » for a write), even if the case swallowed the
  exception, like the network guard. `static_server.py` answers 404 for what lies under `data/` (judged on the file the path really
  names: percent-encoding, dot segments, case, junctions). The guard judges the REAL path too (links and junctions followed, the Windows long-path prefix removed; the real folder of each parent is cached and emptied at each run, NOT inside a run: an access to `other/jl/y` before a case creates the junction `other/jl` keeps the parent unresolved for the rest of that run), so a link outside `data/` that points into it, or a `data/` that is itself a junction to another disk, is seen. `meta.data_guard` also gives `roots_found` (2 in a worktree of the code, 1 in the main checkout or where the common git directory cannot be told) and `import` (accesses made while the case modules were imported, which belong to no case). The last line of a pass says « AT LEAST N cases »: the guard sees this process only. **What it does not see:** (a) `os.stat`, `os.path.exists`, `is_dir`
  (no audit event); (b) subprocesses (`python -I`, git, a tool started by a case): the hook is per process and a child does not
  inherit it, so a tool must not be given the real data folder (survey in `organisation/ESSAIS_JOURNAL.md`); (c) the browser: it
  reads only through the static server (hence the 404); (d) `os.open`/`mmap` by a C extension that does not call the audit hooks.
  A case that reads `data/` by construction is listed in `lib.DATA_READERS` ({id: (what it reads, why)}; EMPTY since 30 Dec 2026, when the eleven cases measured by the `note` pass moved to invented data) and is left out of the
  default pass as a visible SKIP naming the file, until its owner puts it on a fixture; `--data-guard note` plays it. Any OTHER case that reads there turns red (ERROR « lecture hors fixture »).
- **A test launcher reads nothing of the user profile** (`tools/nosim_dirs.py`, case K1872). Under `--no-sim` the download
  folders are `data/local/upload` alone (no registry, no real Downloads, not the root of the suite) and the Little Navmap folders
  are empty. A case that wants fake downloads says so with `--profile <folder>` (read with `--no-sim` only): everything is taken
  under that folder (`Downloads`, `Documents`, `AppData/Roaming`).
- **Seeding without a launcher.** The frame reads its documents from the IndexedDB `sogFrame` (`frame/store/frame_data.js`)
  when no launcher answers. `lib.py` writes the needed documents there from a same-origin page before loading the application:
  `device/design.json` (the design and tone of the run, which the frame applies over the `localStorage` mirror),
  `device/identity.json` (trigram `ABC`, unless a case says `trigram=''`), `pilot/ABC/current_flight.json` (a planned
  flight LFRS - LUGEN - NEPIX - LFML at FL270, C30J; `started=True` adds a start time; `steps=True` adds a level step),
  `cache/flightlog/pending.json` (schema 2, `seed_pending`), a tiny published SIA base (`aero=True`: three airspaces
  over the route, so that an airspaces list can be opened; `airfields=True` adds the aerodromes and points of the route, so that a
  typed route resolves), and the flight log of the journeys (`flights=n, reports=k`: `pilot/ABC/site_log.json` and `k` reports). The helpers are `seed_flight(page, started=False)`, `seed_plan(page, started=False)`, `seed_flights(page, n=3, reports=2)`,
  `seed_pending(page, flights=1)`, `seed_identity(page, trigram='ABC')` and `forget(page, paths)`; a case normally calls
  `c.open('maps', flight=True)` and lets it seed.
- **Translations from the code.** The labels a case expects in the four languages are read from the module's own table
  (`lib.tx('modules/maps/module.js', 'edit', 'de')`), so the test follows the wording but still checks that the screen shows
  the language of the run.

## Writing a case

A case is a function in `cases/<area>.py`, registered with a decorator, that receives a context `c` and raises `Fail` (or lets a
helper do it) when a rule does not hold:

```python
from lib import MAP_JS, case

@case('B2', 'Columns', areas='B', tags=('overlay',), langs4=False, screens=True,
      rule='frame/INTEGRATION 9.3')
def b2(c):
    c.open('maps', flight=True)                      # seeds, loads frame/index.html#maps, waits for the screen
    for b in c.boxes('.f-ov-right > .f-ov-btn'):     # boxes: x, y, w, h, l, t, r, b, shown, text
        if b['shown']:
            c.eq(round(b['w']), 44, '44x44 button', tol=1, what='button width')
```

- Decorator options: `tags`, `langs4` (also `en`, `de`, `es`), `screens` (also once at 1280), `phone` (run at 390 in the designs),
  `designs=(...)`, `static=True` (no browser: area I), `night=False` (area A: skip the night run), `tone='night'`, `rule`.
- Context: `c.page` (a Playwright page, use it freely), `c.design`, `c.width`, `c.lang`, `c.tone`, `c.phone`; `c.open(target, flight=,
  started=, steps=, aero=, pending=, trigram=, tone=)`, `c.go(target)` (change the address inside the page), `c.tap(sel)` (touch on
  a phone, click on a screen, with Playwright's checks that the control is not covered), `c.key('Escape')`, `c.drag(sel, dy)`,
  `c.box(sel)`, `c.boxes(sel)`, `c.shown(sel)`, `c.text(sel)`, `c.attr(sel, name)`, `c.style(sel, prop)`, `c.js(expr, arg)`,
  `c.until(js, what=)` (waits for a condition, fails with a message), `c.settle()`, `c.notes()`, `c.note_log()` (every
  notification since the page opened: a toast lives only 6 s), `c.mark(sel, text)` (a control by its label, spaces collapsed).
- The launcher the device remembers (`sog.launcher.seen`): every `c.open` writes it before the application loads, by default as the detection would return it now (the fake
  launcher of the case answers `/__setup/status`: present; else none), so a case never depends on a launcher answering within 600 ms nor on the memory of the page before.
  `c.open(..., launcher=)` or `c.launcher(state)` (for the rest of the case): `'present'`, `'none'`, `'unseen'` (the frame waits for the detection: the cases that play it),
  a dict (fields of « present » replaced), `False` (the case writes the key itself). `c.slow_launcher(ms)` holds `/__setup/status` (put after the routes of the case; the
  probe of `open` is not held). A launcher that counts its requests or answers in sequence sees the probe once more: its case says `launcher=False`.
- Assertions: `c.eq(measured, expected, rule, tol=, what=)`, `c.ok(cond, measured, expected)`, `c.le`, `c.ge`, `raise Fail(measured, expected, rule)`,
  `raise Skip(reason)` when the case cannot be done here.
- Write the **measured value** in the message, not just "wrong". Expected values are the plan's (57 px, 44 px, 30 % / 170 px...)
  or, when the plan says "measure against the real box", measured from the real box (the bar's height is read, not assumed).
- A new case goes in the file of its area with a stable id, a header line in that file, and, if it guards a bug a test caught,
  a row in PLAN.md section L. Add the glob that should run it to `domains.py` if its area is not enough.
- **The airline of a test is invented.** A NEW case that needs an airline takes « Compagnie d'essai », code `tst` (badge « TST »; the
  apostrophe is meant: it exercises the escaping), never a real company's name or code. An EXISTING case is renamed only when its owner
  touches it for another reason, and then the WHOLE set of the case is renamed (folder, index, site), never half of it. A capture shown
  to the user, or that goes into the help or a manual, never shows « DEFA » (the test data of the existing cases are test data, not the
  user's, but a picture of them is read as the real thing).

## Known failures (`cases/known_failures.py`)

The table is empty today (`F4` and `F5`, fixed on 24 Oct, were removed). A case listed there is reported `FAIL (known: ...)` and does not change the exit code. When the cause is fixed the case passes and the report
says `PASS (known failure fixed: remove it from cases/known_failures.py)`; delete the line then. Any other failure is a regression
(or a bug found), not a known one.

## The network wall of the browser (`bench_browser.py`)

Every Chromium of the bench, of a script of captures and of a probe is launched by `bench_browser.launch(pw, executable_path=..., args=[...])` (or `launch_persistent(pw, user_data_dir, ...)`): a dead proxy (`127.0.0.1:9`, bypass of the loopback names only), the resolver rule (`MAP * ~NOTFOUND`, `EXCLUDE 127.0.0.1`, `EXCLUDE localhost`), the route of Playwright decided on `urlsplit` (http/https/ws/wss, host localhost / 127.0.0.1 / ::1, no user name), and `service_workers='block'`. A script outside the bench does `sys.path.insert(0, '<repo>/tests/v3'); import bench_browser as BB`. Case **I121** proves it against a counting server on an address of this machine that is not the loopback (nothing leaves the computer): a browser without the wall reaches it, the walled one never does, and the case is red for a launch outside the module. A Chromium launched in another way is not covered (only a firewall of the workstation would be).

## Files

| File | |
|---|---|
| `run.py` | the runner (selection, server, workers, report) |
| `lib.py` | case registry, `Ctx` and its helpers, seeding, the run of one combination, the workers |
| `domains.py` | the adherence map (section M) |
| `journeys.py` | the six journeys as data and their adherence (sections N and O): files, guard cases, end-to-end case |
| `assert_trace.py` | compares the checks of two passes run with `--trace-asserts`, before and after a rewrite of a case |
| `cases/frame.py`, `overlay.py`, `sheet.py`, `maps.py`, `atmosphere.py`, `fuel.py`, `flightlog.py`, `designs.py`, `repo.py` | the cases of areas A to I |
| `cases/journeys.py` | the end-to-end cases J1 to J6 (area J) |
| `cases/known_failures.py` | section J |
| `PLAN.md` | the plan: the intelligence of the suite |
| `report.md`, `report.json`, `shots/` | written by each run, ignored by git |
