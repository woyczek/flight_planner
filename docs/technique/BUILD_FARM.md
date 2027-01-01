# Build farm: the native shells built on GitHub Actions

Status: **first step, 23 December 2026.** The farm *builds* five native shells of the V3 Pilot application and leaves
each as a workflow artifact. It publishes nothing, signs nothing and delivers nothing: no release, no tag, no store, no
TestFlight, no change to the Pages site. No user binary is shipped during the alpha.

| Target | Workflow | Runner | Stack | Artifact (kept 7 days) |
| --- | --- | --- | --- | --- |
| Android | `android.yml`, "Android (appli)" | `ubuntu-24.04` | Capacitor 6 (`mobile/`), Gradle, JDK 17 | `sog-pilote-android-debug-apk`: `sog-pilote-debug.apk` |
| iOS | `ios.yml`, "iOS (appli)" | `macos-15` | Capacitor 6 (`mobile/`), Xcode, CocoaPods | `sog-pilote-ios-simulator`: `SOG-Pilote-simulator.zip` (the `App.app` of the simulator) |
| Windows | `desktop.yml`, "Bureau (appli)" | `windows-2025` | Tauri 2 (`desktop/`), WebView2 | `sog-pilote-desktop-windows`: NSIS installer (`.exe`) and `.msi` |
| Linux | `desktop.yml` | `ubuntu-22.04` | Tauri 2, WebKitGTK 4.1 | `sog-pilote-desktop-linux`: `.deb`, `.rpm`, `.AppImage` |
| macOS | `desktop.yml` | `macos-15` | Tauri 2, WKWebView | `sog-pilote-desktop-macos`: `.dmg` and the zipped `.app`, universal (Intel and Apple Silicon) |

**What is proved, on which base of v3, and what is not** (31 December 2026). The three workflows of the
installed suite last ran, green, on 30 Dec, the stack lying on v3 `2b2b8e128a` (head `d0c9326d85`, whose files
entered v3 unchanged): `packages_linux.yml` run 52812913519, `packages_windows.yml` run 52812913647,
`packages_macos.yml` run 52812913503; sections 12 to 15 give what they played. A run on a newer base exists only
once a branch of the farm is pushed on it, and is not claimed here before. The two workflows of the compiled
module (section 11) ran green on 31 Dec on v3 `692376a071` (head `c73bebb1c2`): `route_core.yml` run 52924192202,
`release_trial.yml` run 52924192285. **The installers that lay the compiled module** (sections 11 to 13) ran on
31 Dec on that same v3, head `3964646e49`: `packages_linux.yml` run 52927328238, green, the `.deb` and the `.rpm`
built with the module, installed, the module loaded where it was laid; `packages_macos.yml` run 52927328044, green,
the `.pkg` without module; **`packages_windows.yml` run 52927328047, RED before anything was built** (a line of the
workflow called `unzip`, which the Git Bash of that image does not have; corrected in the commit after it): **the
Windows installer with the module has not been built or tried yet**; `route_core.yml` run 52927328054, the five
builds green, the macOS trial of an unsigned library played on the Intel machine; GitHub gave no Apple silicon
machine to its other job, and the run ends red for that alone. The branch that holds this text lies on v3
`692376a071` plus two commits of `tools/` that were not in v3 when it was written (`df8adf2276`, `38a2da7b06`: the
loader reads the folder an installer lays). **On that base, head `94257efba6`, the launcher's own line of the
compiled module was READ on 31 Dec** (section 11): `packages_linux.yml` run 52930416219, green, on Ubuntu and in
the Fedora container; `packages_windows.yml` run 52930416206, on the x86_64 Windows, **in a job that then ended
RED: that start left 33 files of Python bytecode in the installation folder** (section 11; the Windows installer
with the module was built there for the first time). `packages_macos.yml` run 52930416244 and `release_trial.yml`
run 52930416141, green. **On the frozen head of noon, 31 Dec (`d1521e4f2f`, which holds the remedy of that fault),
the stack of the release (head `5bba7699d2`: the farm, the release workflow of its owner, the text of the page)
ran whole and green**: `packages_linux.yml` run 52956248730, `packages_windows.yml` run 52956248778 (its x86_64 job
green for the first time), `packages_macos.yml` run 52956248807, and the trial of the whole release form,
`release_trial.yml` run 52956248724 (section 16); and again on that head moved once (`b2c1b35820`, head
`6137fe94dd`): runs 52959803826, 52959804017, 52959803822 and 52959803784, green.
**Before the tag of 6.0.0-beta.1 (1 January 2027)** the four trials ran three times, each on a frozen head
github.com already held and asked by one line of the request file (section 16), each time green: on `07aa9fb51b`
(runs 53054019103, 53054019169, 53054019109 and 53054019134: the tree carried the number for the first time, and
the three workflows of the installed suite installed, started, upgraded and removed a suite named 6.0.0-beta.1), on
`7ce0f5f4fc` (runs 53070928309, 53070928354, 53070928391 and 53070928305), and on `f34394e2a2`, the head that was
tagged: `release_trial.yml` run 53091006571, `packages_linux.yml` run 53091006572, `packages_windows.yml` run
53091006561, `packages_macos.yml` run 53091006567. Each tried a tree, not a tag. **The tag ran the release workflow
itself: `release.yml` run 53116380506, green**, its macOS job skipped (the switch is off). What no trial could play
ran there: the start by a tag, the checkout of the tag with its Git LFS images, the page created as a draft with
its 12 files, their names read again, then made public. Its files are not the trial's: the archive has the same
2087 entries and another SHA-256, as each run builds its own. Still played by no run: a rerun of the release
workflow, and an installed 6.0.0-alpha.8 upgraded to 6.0.0-beta.1.
The three workflows of the shells have NOT run on any of these bases; their last runs are older still:

- `android.yml`: last run 51825451987, 25 Dec 2026, green, on the base of that day; not run since.
- `ios.yml`: last run 51825451967, 25 Dec 2026, green, on the base of that day; not run since.
- `desktop.yml`: last complete green run 51825451981, 25 Dec 2026. Its last run, 51828385764 (same day), is
  marked failed: Linux and Windows green, the macOS job cancelled after 15 minutes because GitHub gave it no
  machine (« The job was not acquired by Runner of type hosted even after multiple attempts »); nothing was
  built for macOS in that run. Not run since.

A file of this folder being in the repository does not say its workflow is green on the commit that holds it.

The delivery archive (the zip a pilot starts with the launcher) is not built by the farm: section 10.

Since 25 December 2026 the farm also builds the **installed suite** for Linux (the launcher and the pages, put on the
computer by a `.deb` or a `.rpm`, with menu entries): `packages_linux.yml`, « Paquets Linux (suite installée) »,
artifact `sog-suite-linux-packages`. It is another thing than the Linux shell of the table: section 12.

Every artifact also holds `bundle_manifest.txt` (sha256, size and path of each file the shell carries) and
`SHA256SUMS.txt` (the packages themselves).

## 1. What a shell is

The five shells wrap **the same thing**: the web side of the suite as the delivery archive carries it, opening on the
V3 Pilot application (`frame/index.html`). It is built exactly as GitHub Pages serves it
(`tools/build_pages.py --start frame/index.html`: real `?v=` stamps, the CSP meta tag, `version.json`), then reduced by
two lists (section 2). The shells embed no Python launcher and no data.

The V3 application is not only `frame/` and `modules/`: both load scripts of the V2 tree at run time (`shared/`,
`apps/planner/flight_planner.js`, `apps/cpco/mission_guide.js`, `AircraftDB/`…) and link to the V2 pages ("Old pages").
A shell therefore carries the whole web side, V2 pages included, and not the two V3 folders alone.

- **Data** (`frame/SPEC.md`, sections 2.6 and 3.7): a shell has no launcher, so the frame's data layer works on the
  device's own cache (`local` transport) or exchanges with the private data repository through the `github` / `gitlab`
  transport, with the token the pilot enters on the device (⚙). The reference bases (SIA, aircraft) come from that
  repository too. A desktop shell therefore does today what a phone does, not what a workstation with the launcher does
  (building the bases, relaying the sites without CORS, the airline's IVAO key).
- **No native access for the page.** The desktop shell is some ten lines of Rust: one window on the embedded site, no
  Tauri command, no plugin, no capability file, no updater. The page is as confined as in a browser.
- **Origins** (the local cache, IndexedDB, belongs to the origin: changing one of these later loses the cache of the
  devices already installed): Android `https://localhost`, iOS `capacitor://localhost`, Windows
  `http://tauri.localhost`, Linux and macOS `tauri://localhost`.

## 2. What a shell carries: `desktop/stage_web.py`

One script, standard library only, used by the three workflows and by a local build.

- `stage <out>` builds the site into a temporary folder and keeps **only** the files that are on two lists at once:
  - the **scope of a shell**, `INCLUDE` in the script — the folders a browser reads: `index.html`, `version.json`,
    `manifest.webmanifest`, `sw.js`, `frame/`, `modules/`, `shared/`, `apps/`, `assets/`, `config/`, `AircraftDB/`,
    `FuelDashboard/`, `docs/`, `LICENSE.md`, `LICENSES/`; never `tools/`, the launcher or its installers, and no script
    to run (`.py`, `.sh`, `.cmd`, `.command`, `.ps1`);
  - the **closed white list of the delivery archive**, `tools/publish_dist.py` (rule of 14 December 2026): no test
    bench, no maquette, no capture, no map, no key; the project screens (roadmap, acceptance list) are absent and the
    page is told so, and the help bundle holds the carried documents only, exactly as in the archive (`trimmed`,
    `docs_bundle`).

  The delivery control then reads the result (`check_package`): a file off the list, a Git LFS pointer, a probable
  secret, the path of a workstation, or a file that a page names and the shell lacks, and nothing is written. A new
  folder of the repository reaches no package until it is on both lists. The script writes the manifest beside the
  staged folder (`desktop/web` or `mobile/www`, about 71 MB, 1 400 files). Two files written by the site builder for a
  site without launcher are carried beside the white list: `config/repository_tree.js` and `config/build.js`.

  What that gives today (1 399 files, 71 MB):

  | Carried | Files | MB | Of which Git LFS | What it is |
  | --- | ---: | ---: | ---: | --- |
  | `shared/` | 533 | 31.5 | 386 files, 19.5 MB | the V2 framework the V3 still loads, and the decor of the designs (`shared/deco/`: 343 images, 18.6 MB), textures, icons, fonts |
  | `docs/` | 107 | 13.6 | 68 files, 11.7 MB | the manuals and tutorials the in-app help shows, in four languages, with their screenshots (`docs/tutorial/img/`) |
  | `apps/` | 86 | 10.2 | none | the V2 pages ("Old pages"), of which the help bundle is 6.5 MB |
  | `modules/` | 342 | 9.9 | none | the V3 modules |
  | `frame/` | 297 | 9.6 | 49 files, 1.4 MB | the V3 frame, its designs and the images of its help |
  | the rest | 34 | 1.2 | none | `FuelDashboard/`, `assets/`, `AircraftDB/` (icons and type list), `config/`, licences, the start page |

  `docs/tutorial/` is there because the delivery list names it and the help screen (`frame/help/help.js`, the first-start
  page) shows the tutorials with their pictures. The installation tutorial of the launcher is of little use in a shell,
  but it stays: the help lists it, and leaving it out of the scope would break its pictures. A help that knows it runs
  in a shell is a later lot of the frame.

  **The rule is about publishers' data, not about the public domain.** A shell carries no data of a publisher: no AIP
  base (SIA or other), no chart, no procedure, no RAD, no cycle, no airspace, no X-Plane file; they live in the private
  data repository and reach a device through the frame's data layer. `data/` is not in `INCLUDE`, and the second lock
  below refuses it whatever the lists become. A shell does carry the reference material in the public domain or under
  an open licence that is part of the suite's code and of the delivery archive (delivery agreed on 21 December 2026):
  the airport list `frame/aerodb/airports_extract.json` (OurAirports: code, name, city, country, position of 22 000
  aerodromes), the country outlines `shared/carto/aero_zones_geo.js` (Natural Earth), the cities
  `shared/carto/villes_geonames.csv` (GeoNames), the example performance sheets `frame/aerodb/demo_sheets.json`, and
  the profiles of the publishers' sites (`frame/aerodb/sources/*.json`: addresses, no data).
- `sparse` prints the tracked files a shell carries as sparse-checkout patterns (below).
- **Second lock**: `check-dir`, `check-zip`, `check-list` fail on a forbidden path: `data/` at the root of the carried
  site (`modules/data/` is code and is allowed), a *folder* named `organisation`, `secrets`, `lab`, `proc_work`, `rad`,
  `data_avant_*`, `ead_*`, `.launcher`, `.claude`, `.github`, `_archives`, `test`, `tests`, `demo`, `maquette`,
  `captures`, anything named `pass`, `.git` or `.defa_instance`, and a path that climbs (`..`). With `--manifest`,
  `check-dir` and `check-zip` hash every file of the carried site against the manifest: a file that is not the staged
  file byte for byte, a file added, a file missing, each fails. `check-list` reads a list of names and compares names
  only.
- `check-conf` fails if the configuration of a shell would carry something beside the staged folder (`bundle.resources`,
  `externalBin`, a remote `server.url` or window) or give the page native access: a Tauri capability or permission
  file, a `plugins` key, any key of `app.security` other than `csp`, `withGlobalTauri`, a dependency other than `tauri`
  and `tauri-build` (without feature) in `Cargo.toml`, a plugin, a command handler or a program started in the Rust
  source; for Capacitor `server.allowNavigation`, `server.cleartext`, an `androidScheme` other than https, the
  `CapacitorHttp` and `CapacitorCookies` plugins; and a file that would redirect the build chain (`.cargo/`, `.npmrc`,
  `rust-toolchain`) in `desktop/` or `mobile/`. The words searched in the Rust source are a guard, not a proof.

Where the checks run: on the staged folder in every job; on the content of the APK and of the iOS `App.app`, hashed
file by file against the manifest. In a desktop shell the site is **embedded in the executable**: it is not a set of
files of the package, so the real check is `check-dir` on the folder that was embedded, hashed against the manifest
after the build. The listings of the `.deb`, of the macOS `.app` and of the Windows installers are read too, but they
see little (an executable, icons, a desktop entry); the `.rpm` and the `.AppImage` are not listed. None of these
checks covers the dependency chain: a trapped crate or npm package would change the executable, not the folder.
(The desktop shell is built from a copy of `desktop/` outside the repository: cargo lists the files of a package
through git and cannot in a sparse checkout.)

The runners never hold the whole repository. A job first checks out `desktop/`, `mobile/` and the four scripts that
build the site; then `stage_web.py sparse | git sparse-checkout add --stdin` adds exactly the carried files, whose Git
LFS objects come with them (and only those, handed over by the first job of the run: section 3), with the same line endings on every system. `stage` refuses a carried
file that the checkout does not have. The `?v=` stamps of a shell can differ from those of the Pages site (a stamp
covers files the runner does not hold); they only matter to an HTTP cache, which a shell does not have.

The farm reads four files it does not own and never changes: `tools/build_pages.py`, `tools/version_stamps.py`,
`tools/csp_policy.py` and `tools/publish_dist.py` (`listed`, `forbidden`, `trimmed`, `named_tools`, `check_package`).

## 3. Git LFS: the site's cache, read and checked, and a download only when it is asked

The images of the suite are Git LFS files, and LFS downloads are metered (the monthly quota was exhausted on
23 December 2026). A shell carries 503 of them, 476 distinct objects, 31 MB. The farm keeps no cache of its own:

- **Where the objects come from.** The site workflow (`pages.yml`, not a workflow of the farm) keeps every Git LFS
  object of `v3` in the Actions cache, under the keys `lfs-v3-…`, written on the default branch, which a run of any
  branch may read, and used again at each of its runs (every push of `v3`, and four times a day), so it does not
  expire. The first job of each workflow of the farm (`farm_lfs.yml`, called by the three) restores the newest of
  these caches, **read only**: it saves none.
- **A cache is never trusted.** It is restored first, into an empty workspace, and moved out of it before the checkout.
  Then `stage_web.py lfs-adopt` takes an object only if it is the object its pointer names (sha256 and size, read
  from git), and reads nothing else of the cache. The job hands the checked objects of the carried files, and nothing
  else, to the build jobs as an artifact kept one day (`carried-lfs-objects`).
- **The build jobs restore no cache and can download nothing.** Each takes the artifact with `lfs-adopt` again (an
  artifact is not trusted either), gives Git LFS an address that answers nothing, and checks out the carried files:
  an object that is missing fails the checkout. Cost of a run: 0 MB of LFS when the cache holds every image.
- **An image the cache lacks is downloaded by the first job when the missing objects are few** (decision of the
  ergonomist, 29 Dec 2026, on the user's words « le quota lfs : on essaie quand même, pas d'auto censure » and the
  free hand of the farm on the machines of GitHub). The bound is two constants at the head of `farm_lfs.yml`, and
  both hold for one run: at most **20 objects and 5 MiB** (`LFS_AUTO_OBJECTS`, `LFS_AUTO_BYTES`), counted from the
  pointers git holds **before any request**. Under it, the job says how many objects and bytes in a notice, asks
  for the missing objects and only those (`stage_web.py lfs-missing`), and every object is then checked like those
  of the cache (size and sha256 of its pointer). It lets the screenshots of a train through and stops a cache that
  is gone (every object of `v3`) before the first byte: above the bound the job **fails**, unless the workflow was
  started by hand with the box `lfs_download` ticked. A refusal of GitHub (the quota) fails the job with its line;
  nothing is tried again. Three cases meet this: a branch ahead of `v3` with a new image; `v3` ahead of the default
  branch (the site workflow then keeps its new cache under `v3`, and a farm branch reads only its own caches and
  those of the default branch: seen on 29 Dec 2026, four screenshots of a tutorial); the site's cache gone. Nothing
  remembers a download: each run of each workflow asks again (a push that starts three workflows downloads three
  times) until the default branch holds the image and the site workflow has run there.
- **Never a package with pointers, never an object taken on trust.** `stage_web.py check-pointers` runs after the
  checkout and fails if a carried file is still a pointer, or if a carried Git LFS file is not the file its pointer
  names: each is hashed against the `oid sha256:` read from git, because Git LFS does not hash an object it finds in
  its local store. The site builder, the delivery control, and the checks of the staged folder, of the APK and of the
  iOS app refuse a pointer too.
- **What the farm depends on, in a file it does not own**: the key prefix `lfs-v3-` and the cached path `v3/.git/lfs`
  of `pages.yml`, and the version of `actions/cache` that wrote the archive (the farm restores with the same commit
  of the same action). If one of them changes, the first job finds no cache and fails, saying so; nothing is built
  from a guess.
- **The first job is expendable, and must stay so.** Restoring a cache unpacks an archive that decides where it
  writes: the action unpacks it, and it is to be taken as honouring the absolute paths of the archive (said from
  memory by the security review of 25 December 2026, not read in the action). So everything on the machine of the
  first job is held as possibly rewritten by the cache. That is acceptable because that job can only read the
  repository (`contents: read`, `persist-credentials: false`), holds no secret and builds nothing, and because the
  machines that build check every object again and ignore the rest of the artifact. **Never add to `farm_lfs.yml` a
  secret, a write permission, a call to another workflow or a `secrets: inherit` without a new security review.**
- **What is left of the risk.** Whoever can write a cache of the default branch can push to the repository; so can
  any pinned action that runs on the default branch (`pages.yml` runs there). That is the accepted residue.

```sh
gh workflow run android.yml --ref <branch> -f lfs_download=true    # only when an image is in no cache, and the quota allows
```

Until 25 December 2026 the farm kept a cache of its own, one per branch, keyed by a hash of the pointers and paths of
the carried files: any new image, or any new branch, made it cold, and warming it downloaded every carried object. It
was first warmed on 23 December 2026 without a download, the quota being exhausted, by a one-off job since removed
(commits `865d2c8c17` to `ec37f9d497`).

## 4. Running a build

From the Actions tab: choose the workflow, "Run workflow", choose the branch. Or with the GitHub CLI:

```sh
gh workflow run android.yml --ref <branch>
gh workflow run ios.yml --ref <branch>
gh workflow run desktop.yml --ref <branch>     # three jobs: windows, linux, macos
gh run list --workflow desktop.yml --limit 3
gh run download <run-id> --name sog-pilote-desktop-linux
```

A run takes its images from the cache of the site workflow (section 3). The workflows also run on a push to a
branch of the farm when the push touches their files; a commit message holding `[skip ci]` starts none. Two
families of names, so that the farm chooses what a push builds: `claude/ferme-builds-v3-*` starts the three
workflows of the installed suite, `claude/ferme-applis-v3-*` the three of the shells (`*` does not pass a `/`;
the end of the name is the base of v3 the commits sit on, a new base takes a new name). They never run on
`v3`, `essai`, `develop`, `master` or a tag: an integration train starts no build, and once the farm's files
are in `v3` a push of `v3` starts none of them either.

A macOS job (iOS, desktop macOS) can wait for a runner: GitHub's macOS runners are short at times, and a job that none
takes within 15 minutes is cancelled ("The job was not acquired by Runner of type hosted"), which marks the run failed
though nothing was built. Start it again — "Re-run failed jobs" in the Actions tab runs the macOS job alone; a push
runs the whole workflow.

Cost: the repository is public, so GitHub-hosted runners are free. A full pass (five targets) is about 40 to 55
runner-minutes. On a private repository the same pass would be billed about 180 minutes (macOS minutes count ten times,
Windows minutes twice).

## 5. Rules the workflows keep

- Triggers: `workflow_dispatch`, and `push` on a branch of the farm's two families of names (section 4) with a
  path filter. No `pull_request`, no `pull_request_target`, no schedule.
  `farm_lfs.yml` is only called by the three others (`workflow_call`), from the same commit.
- `permissions: contents: read`; the checkout does not keep its credentials (`persist-credentials: false`). No value
  a third party controls is expanded inside a `run` script.
- No repository secret is referenced. No token, key, certificate or keystore is created, read or stored.
- Only actions published by GitHub (`actions/checkout`, `setup-python`, `setup-node`, `cache/restore`, `upload-artifact`,
  `download-artifact`), each
  pinned by commit SHA (read from the publisher with `git ls-remote`: lightweight tags, so the SHA is the commit). Rust comes from the runner's `rustup`, Java and the Android SDK from the runner image.
- Locked dependencies: `mobile/package-lock.json` and `desktop/package-lock.json` (`npm ci`), `desktop/src-tauri/Cargo.lock`
  (`cargo --locked`). Everything comes from npmjs and crates.io.
- Artifacts are kept 7 days. No binary is committed: icons, native projects and staged folders are rebuilt at each run.
- Nothing removes or bypasses the macOS quarantine, here or in any installer.

## 6. What the artifacts are, and are not

- **Android**: a *debug* APK, signed with the throw-away debug key Gradle makes on the runner. It installs on a device
  in developer mode; a later build cannot update it (another key each run: uninstall first). Not a release build: it is
  debuggable (its web view can be inspected from a computer). The backup of its storage is switched off
  (`android:allowBackup="false"`).
- **iOS**: a simulator build, unsigned. It runs in the iOS Simulator of a Mac (`xcrun simctl install booted App.app`),
  not on a phone.
- **Windows, Linux, macOS**: unsigned bundles. Windows SmartScreen warns; macOS Gatekeeper refuses an unsigned,
  un-notarised application until its user allows it in System Settings. This is expected and nothing works around it.
  "Unsigned" on macOS means no identity: the linker itself puts an ad-hoc signature on the Apple Silicon half of the
  executable (the job prints what `codesign -dv` says), which identifies nobody. **Ad-hoc does not mean signed.**
- The desktop job ends with an informative smoke step (the executable starts and is still up after 20 s); it never
  fails the job and proves nothing about the screens.

## 7. Not covered

- **Signing and notarisation**: Apple Developer membership (team, distribution certificate, provisioning profile;
  "Developer ID" and notarisation for macOS), an Android release keystore, a Windows code-signing certificate. Only the
  owner of the repository can obtain them and set them as repository secrets; a signing workflow is a separate, later
  step, reviewed on its own.
- **To close before any signing, certificate or publication** (accepted today for unsigned artifacts of 7 days, with
  no secret on the runner; security review of 23 December 2026):
  - no `cache/restore` in a job that signs: the archive of a cache decides where it writes, so a planted cache could
    write a git hook; planting one needs write access to the repository. Since 25 December 2026 no build job of the
    farm restores a cache (section 3); a job that signs must stay so, and must not take an artifact on trust either;
  - the build chain is locked for npm and cargo only: `npm ci` runs install scripts (`sharp` fetches its binary from
    its GitHub releases, outside the lock file), `rustup update stable` floats, Gradle and CocoaPods resolve without
    dependency verification (`gradle/verification-metadata.xml`, a pinned Rust version, `npm ci --ignore-scripts`
    and a committed `Podfile.lock` would close it).
- **Navigation out of the application** in the desktop shell: the page has no native access, but nothing yet stops
  the window from following a link to a remote site under the application's frame, and nothing opens an external link
  in the system browser. Restricting navigation to the application's origin and opening the rest outside is the first
  native function the shell would get: to decide with the frame.
- **Stores and delivery**: Google Play, App Store / TestFlight, Microsoft Store, releases, update channels.
- **Behaviour on a device.** The farm proves that the shells build, not that the application behaves in them. To check
  by hand, at least: the service worker (the frame registers it when the page is served over http(s), which is the case
  in the Android and Windows shells, while `frame/SPEC.md` 3.6 expects a native shell to carry the code); external links
  (the desktop shell has no "open in the system browser" yet); persistence of IndexedDB; CORS of the outgoing calls from
  each origin; the token kept in the web view's storage (`APPLI_AUTONOME_SECURITE.md`, section 4).
- **The launcher's functions** in a desktop shell (see section 1), and `tools/route_core` (the Rust route core is not
  linked into the shell).
- **The changelog** in the in-app help: `docs/CHANGELOG.md` is not on the delivery list, so a shell does not carry it
  (the help screen says so, as it does in the delivery archive).
- **Toolchain age**: Capacitor is kept on its 6.x line (6.2.4, which fixes advisory GHSA-rvm3-566m-v7fv of 6.0.0 to
  6.2.1). `npm audit` still reports advisories in build-time tools of that line (`tar`, `sharp`, `plist`), which run on
  the runner and are not part of the application; moving to the current Capacitor major clears them.

## 8. Building locally

Not needed: the runners do it. For a local build, see `mobile/README.md` and `desktop/README.md`.

## 9. Starting a run from a workstation: what the GitHub token must hold

Found on 23 December 2026: the GitHub CLI of the workstation could read the runs and could not start one —
`gh workflow run` answered `HTTP 403: Resource not accessible by personal access token`, and the response named the
missing permission in its header `X-Accepted-Github-Permissions: actions=write`. The CLI is signed in with a
**fine-grained personal access token**: it holds only the permissions ticked when it was made, whatever the role of
its owner on the repository (here administrator). Git pushes do not use it: they go through the SSH key.

What works without changing anything: a **push** of the farm's branch starts the three workflows (path filters,
section 4), and the owner can start any of them from the Actions tab.

To let the CLI start, cancel or re-run a workflow: GitHub > Settings > Developer settings > Personal access tokens >
Fine-grained tokens > the token > *Repository permissions* > **Actions: Read and write**. The value of the token does
not change, so nothing is to be done on the workstation. The permissions of such a token, as far as the farm goes
(the first two lines are what GitHub answered on 23 December; the others are GitHub's documented model, to be read
again on the token's own page):

| Repository permission | Read | Write | Needed by |
| --- | --- | --- | --- |
| Actions | list workflows, runs, logs, artifacts, caches | start (`workflow_dispatch`), cancel, re-run; delete runs, artifacts and caches; enable or disable a workflow | read: following a run; write: starting one by hand |
| Metadata | mandatory with any other permission | — | everything |
| Contents | files, commits, branches through the API or https | push over https, tags, releases | nothing here (pushes are SSH) |
| Workflows | — | change files under `.github/workflows` through the API or https | nothing here (pushes are SSH) |
| Secrets | names of the repository secrets | create or replace a secret (a value is never readable) | never for a session: the owner sets signing secrets himself |
| Variables, Environments | read | create, change | not used |
| Pages | settings and builds of the Pages site | change them, request a build | not used by the farm |
| Administration | repository settings | settings, branch protection, deletion | never for a session |

What "Actions: Read and write" adds to every tool that uses the token: starting any workflow of the repository that
has a manual trigger — `pages.yml` included, which publishes the site —, cancelling and re-running runs, deleting
caches and artifacts (the Git LFS cache of the site workflow included: a cost, not a risk for what is built, every object
being checked again at each run). `pages.yml` publishes only from the branches it names. It gives no secret and no setting. Whoever can push a branch over SSH can already run a workflow
on that branch, so the right adds little; the one real addition is the manual start of the workflows of the default
branch. *Repository access* of the token should stay limited to this repository, and its expiry short.

## 10. The delivery archive is not built here

The five shells are one of the two forms of the suite. The other is the **delivery archive**,
`xplane-web-suite-<version>.zip`: the pages, the launcher and its tools, which a pilot unzips and starts with
`lancer.*` on a computer that has Python (`docs/INSTALL.md`). It is the only form that carries the launcher.

Since 24 December 2026 the archive of a version is built on GitHub by `.github/workflows/release.yml`, at the push
of a tag, with `tools/publish_dist.py`: that workflow compares every entry of the archive with the file of the tag and
creates the release page. It is not a workflow of the farm and the farm does not change it. The farm had a trial
workflow, `archive.yml`, which built the same archive from a commit of its branch and left it as an artifact (run
51372026696, 23 December 2026); it was removed on 25 December 2026, two workflows building one archive being one too
many.

What the farm's packages still lack before any of them can be attached to a release page: the workflows run for the
farm's branch only, never for the commit of a tag; an artifact lasts 7 days and is not a release; the installers are
unsigned (section 7). Attaching a package of the farm to the release page is a lot of its own, with the owner of
`release.yml` and a security review.

## 11. The compiled module of the route engine: `route_core.yml`

Status: **laid again on `v3` on 31 December 2026** (the fourteen commits of 23 and 25 December, written on a branch
of their own; beta 1 counts the compiled module, the owner's words of 31 December). Built from the sources as they
are on v3 `692376a071`: run 52924192202 (31 December, green on the three systems; the three sources together:
SHA-256 `5788be5b…0937`, FNV-1a `578382748657cfa7`; the Linux module the same bytes in the job on `stable` and in
the job on the named toolchain; loaded by Python 3.10, 3.11, 3.12 and 3.14). The route engine has a
compiled module (`tools/route_core/py`, PyO3: `route_core_native`), loaded by `tools/route_engine/rust_core.py` when
it is there and matches the sources, Python doing the work otherwise. This workflow is the **trial** of that build,
on its own branch: it builds, checks and describes a module from a commit, and **delivers nothing**. The module of a
published version is not an artifact of this workflow: it is built by the same recipe **inside the run of the
release** (decision of 25 December 2026, security review). An artifact of another run is never a root of trust.

| System | Runner | Target | Artifact (kept 7 days) | Module |
| --- | --- | --- | --- | --- |
| Windows | `windows-2025` | `x86_64-pc-windows-msvc` | `route-core-native-windows-x86_64` | `route_core_native.dll` |
| Linux | `ubuntu-22.04` (glibc 2.35) | `x86_64-unknown-linux-gnu` | `route-core-native-linux-x86_64` | `libroute_core_native.so` |
| macOS | `macos-15` | `aarch64-apple-darwin` and `x86_64-apple-darwin`, joined by `lipo` | `route-core-native-macos-universal2` | `libroute_core_native.dylib` |

Each artifact holds the module, `manifest.json`, `route_core_native.provenance.json`, `THIRD_PARTY_LICENSES.txt` and
`SHA256SUMS.txt`.
One module per system serves every Python from 3.10 on (`abi3`); the job loads it with the Python that built it
(3.12), with Python 3.10 and with Python 3.14.

What a job does, in order (`.github/farm/route_core_artifact.py`, standard library, reads `tools/route_core/` and
changes nothing there):

1. checks out the farm's script, then the module's folder **with no line-ending conversion**, and refuses to go on
   unless every file cargo builds from is the blob of the commit, byte for byte (`sources`);
2. downloads the crates of `py/Cargo.lock` from crates.io (`cargo fetch --locked`) — the only step that uses the
   network; the runner is fresh and no cache is restored, so cargo unpacks each crate from an archive it has just
   checked against the lock file (`--locked` alone does not check again a source already unpacked in a cache);
3. builds without network: `cargo build --release --locked --offline`, the paths of the runner compiled as `/home`,
   `/cargo` and `/src` (`--remap-path-prefix`), the symbols stripped (`CARGO_PROFILE_RELEASE_STRIP`, the crate's own
   profile is not changed); on macOS the link leaves the symbols of Python to the interpreter that loads the module
   (`-undefined dynamic_lookup`, what the usual builders of Python extensions pass);
4. refuses the module if its bytes hold a folder or the name of the runner, in UTF-8 or UTF-16 (`clean`), or if
   Python does not load it or it does not name the sources of the commit (`load`);
5. writes the provenance, the manifest cut from it, and the notice.

The **provenance** file: the module (file, size, SHA-256, crate version, Python ABI), the target, `rustc --version
--verbose` and `cargo --version`, the SHA-256 of `Cargo.lock`, the commit and its date, the sources (SHA-256 of each of
the three files and of the three together, and the FNV-1a fingerprint the module itself carries), the date of the
build, how it was built, the crates and their versions, the number of the run. No host name, no account, no path of
the runner. **These SHA-256 detect a corrupted file or a mix of versions; they authenticate nothing.** The module is
not signed: a published package that carries it is an unsigned beta package, and an antivirus may hold a native module
it does not know.

**`manifest.json`** is what the launcher's loader reads of a shipped module, and the only file of the artifact it
reads (form agreed with the owner of `tools/route_engine/rust_core.py`, 25 December 2026): one line of JSON, 4 KiB at
most, ten keys and no other, each a string of 1 to 200 characters — `source` ("package"), `provenance` ("ferme"),
`sha256` (the module), `sources_sha256`, `sources_fnv1a64`, `commit` (40 digits), `target` (one of three words, the
one the loader compares on a station: `x86_64-pc-windows-msvc`, `x86_64-unknown-linux-gnu`, `universal2-apple-darwin`;
the provenance keeps the two real triples of the macOS module), `rustc` (first line of its version), `cargo`,
`date` (UTC). Each value is checked against its shape before the file is written. A shipped module is judged on this
manifest alone, no source file being read (the delivery archive carries none), and is tied to the suite by the
commit: the one of the manifest must be the one of the suite's `version.json`. The loader's side is on `v3`
(`PACKAGE_KEYS`, `SYSTEMS` and `package_expected` of `rust_core.py`, read on 31 December 2026: the same ten keys,
the same three words, both sides hashing the text with every CRLF as LF).

The **notice** lists the fifteen crates of the lock file with the licence their authors declare and the licence files
their packages ship (MIT or Apache-2.0 for all but two: `target-lexicon`, Apache-2.0 with the LLVM exception, and
`unicode-ident`, which adds Unicode-3.0), and names the Rust standard library.

Open, decided with the delivery and not here:

- **the build of a version happens in the release run** (`release.yml`, whose owner writes it from this recipe): the
  jobs that build read the repository and nothing else; the job that creates the release page is the only one that
  writes, and it hashes again the bytes it received in that run, requires the manifest's commit to be the commit of
  the tag, its target to be one of the three, its ten keys, and writes the key `route_core` of `version.json`. The
  artifacts of this workflow (7 days) are for trials only;
- **the toolchain**: the three jobs « module » of this trial take the `stable` Rust of the day and write its version
  in the manifest. Every build whose module can reach a pilot NAMES its toolchain and checks it against its two
  lines (`rustc 1.101.0 (4fe83d837 2026-12-22)`, `cargo 1.101.0 (6b5fa4792 2026-12-16)`): the jobs « release form »
  here and `farm_route_core.yml`, which builds the module an installer lays and which the release workflow and
  its trial call. A change of version is a reviewed commit of the three values, in every file that names them;
- **the sites the jobs contact**, to be named to the owner when his word is asked: the download site of `rustup`
  for the toolchain and the targets, and the registry of crates.io for the fifteen crates (`static.rust-lang.org`,
  `index.crates.io` and `static.crates.io`: the default addresses of the two tools, written from memory, the log of
  a job names none of them); `github.com` for the checkout and the Python of the actions;
- **line endings**: the module's own fingerprint (FNV-1a over the bytes of the three sources) is today the one of the
  bytes it was built from. A checkout that converts line endings (Windows) has other bytes, and `rust_core.py`, which
  hashes the files it finds, refuses there a module built from the commit. The owner of the module corrects it in his
  lot: both sides will hash the text with every CRLF as LF. The farm's fingerprints are already computed that way
  (the same values, the commit having no CRLF); **a module built before that correction carries the old fingerprint:
  build again after it**. The correction is on `v3` (`b1568775c3`, `py/build.rs`); the runs of 25 December named in
  this section were on a base without it;
- **the fields of `manifest.json`** are kept stable: its ten keys, and in the provenance `module.sha256`,
  `sources.sha256`, `target`, `commit`;
- **where a shipped module comes from and goes**: always `tools/route_core/shipped/` of the suite, and nowhere
  else. For a suite started from the archive: one package per system beside the delivery archive
  (`route-core-<version>-<system>.zip`: the module, `manifest.json`, the notice), taken by the launcher at a gesture
  of the pilot; the module cannot be inside the archive, whose every entry is compared with the file of the tag.
  For a suite installed by a package (sections 12 to 14): **the installer lays it** (the ergonomist's decision of
  31 December 2026, which amends the contract of 25 December; the security review agreed under five conditions).
  The pilot who installs with the installer of his system has nothing to do; the folder of the user is no longer
  read nor written for it, and the launcher refuses the gesture in that form. Each build of an installer makes the
  archive with `--route-core` in its own run, takes the module, `manifest.json` and `THIRD_PARTY_LICENSES.txt` of
  that same run and commit (never an earlier run, never a file put by hand), computes the SHA-256 of the module it
  lays again and fails unless it is the one of `version.json[route_core]` for that system and of the manifest; the
  three files, under fixed names, are in the list the check of the package compares (size, SHA-256), owned by
  root with mode 0644 on Linux. The loader keeps every check: installed does not mean trusted.
  **Built on 31 December 2026 for the Linux packages and the Windows installer** (« The module inside an
  installer », below); the macOS installer carries none. Delivering a compiled module to a pilot needs the
  owner's word;
- **what anchors the module's SHA-256** (the manifest in the same package detects a damaged file, no more): the key
  `route_core` of the suite's `version.json`, written by the release run from the bytes built in that run (decided,
  25 December 2026). Its keys are system names — `windows-x86_64`, `linux-x86_64`, `macos-universal2` — the same as
  in the file names; the loader holds the closed table from a system name to the manifest's `target` and requires
  the line of the system it runs on. A system absent from the key has no shipped module (Python serves);
- **macOS** is built green here (run 51827675617) and loaded on a GitHub machine with an Apple processor only: its
  Intel half was never loaded and is not signed, its Apple half holds the ad hoc signature of the linker. It stays
  out of `version.json` until it has been built and loaded on a real Mac, and **the macOS installer of beta 1
  carries no module** (confirmed on 31 December 2026: on macOS the route engine stays in Python;
  `build_macos.py` refuses an archive that holds `tools/route_core/shipped`). What macOS does with an unsigned
  library laid by an unsigned package is **tried, not supposed**: the job « macos, an unsigned library » below;
- **Linux**: built against the glibc of `ubuntu-22.04`; an older system would need an older base or a `manylinux`
  container;
- a signature, a pinned public key and a revocation list, before any signed delivery.

**The module inside an installer: `farm_route_core.yml` and `desktop/installed/shipped_module.py`** (written on
31 December 2026 from the amended contract above; first runs the same day, named in the lines below).

- `farm_route_core.yml` is the recipe above as a workflow other workflows CALL (`workflow_call`; it is never
  started alone): one job, for one of two systems (`windows-x86_64`, `linux-x86_64`), the named toolchain, the same
  checks (`sources`, `clean`, `load` under 3.12, 3.11 and 3.14), and an artifact of **one day** that holds exactly
  three files: the module, `manifest.json`, `THIRD_PARTY_LICENSES.txt`. Its one input is the name of the system,
  written by the calling workflow; the first step refuses any other word; the names of the runner, of the target
  and of the artifact are chosen among words written in the file, never the input itself. No secret, no permission
  beyond reading the repository. For Linux it also prints the newest version of the C library the module asks
  (run 52927328238: `GLIBC_2.34`, built on 2.35; the module the same bytes as in the run of the commit before,
  SHA-256 `6c0a9f55…bc0f`. The Windows module was NOT the same bytes in two runs: `6ef34cec…` then `7ec50c88…`).
- `packages_linux.yml` and `packages_windows.yml` call it as their job « module », and their build job waits for
  it: the module an installer lays is the one of **its own run and commit**. The build job downloads that artifact,
  computes the SHA-256 of the module it received, and makes the archive with
  `tools/publish_dist.py --route-core <system>=<that SHA-256>`: the archive's `version.json` then names the module.
- `shipped_module.py` (standard library; read by both builders) is the judge of the three files **before a byte is
  laid**. It refuses: a folder that does not hold exactly the three plain files; a file over its ceiling (the
  loader's own: 32 MiB for the module, 4 KiB for the manifest; 1 MiB for the notice); a manifest that is not the
  ten keys, each written once (read as strictly as the loader reads it), with `source` « package », `provenance`
  « ferme », the target word of the system, fingerprints and a commit of their shapes, and the SHA-256 of the
  module **computed there**; an archive whose `version.json` does not give that SHA-256 for that system, or whose commit is not the
  manifest's. The builder then refuses an archive that already holds `tools/route_core/shipped`, lays the three
  files under that folder of the suite (mode 0644), and records their size and SHA-256 in `stage.json`.
- **The check of the built package compares them**: in the `.deb`, the bytes read out of the package; in the
  `.rpm`, the size and the SHA-256 the package records for each file (the builder refuses a package whose file
  digests are not SHA-256), mode 0644, owned by root; in the `.msi`, every unpacked file byte for byte, as
  before, the three among them. The trials compare the installed files with the same list.
- **A package that holds compiled code is the package of a processor** (decided on 31 December 2026):
  `sog-suite_<version>_amd64.deb`, `sog-suite-<version>-1.x86_64.rpm`. A Linux on another processor takes the
  delivery archive. `sog-suite-<version>-windows.msi` keeps its name: on a Windows of another processor it
  installs, and the launcher does its route calculations in Python. **Known and not settled**: on a Windows with
  an Arm processor the installed folder then holds the manifest of another processor, and the loader will call it
  a module it does not recognise and advise to install again, which would change nothing (seen by the security
  review on 31 December 2026 and passed to the owner of the loader). **Read in run 52930416206**, on the
  `windows-11-arm` machine, whose installer carried the x86_64 module: the suite starts, computes in Python, and
  its console says « Moteur de route : Python. Le module compilé livré n’est pas reconnu : il n’est pas chargé.
  Réinstallez la suite pour le retrouver. ». **Settled in the loader since** (the frozen head of noon, 31 Dec):
  run 52956248778, same machine, same installer carrying the x86_64 module: the console says « Moteur de route :
  Python (pas de module compilé sur ce poste). Les calculs de route sont plus lents. », and no longer advises to
  install again.
- **Loaded where it was laid, on the machine of the trial**: `shipped_module.py laid <folder of the suite>
  <system>`, run by the Python of that machine as the account that starts the suite and with the network cut, judges
  the three installed files as the builder did (against the installed `version.json`), loads the module and
  requires it to name the sources of its manifest. Judged: a package that lays a module the Python of its own
  system cannot load is a fault. Played on Fedora (the `.rpm`), on Ubuntu (the `.deb`) and on the x86_64 Windows.
  Run 52927328238: loaded by Python 3.12.3 on Ubuntu 24.04 and by Python 3.14.11 in the Fedora container.
- **What the launcher says** (asked by the ergonomist: without the line read in a run, nobody says the fast engine
  works in an installer). Each start of an installed suite waits for the launcher's own line of the route engine and
  prints it; the line wanted is « Moteur de route : module compilé (Rust). ». On v3 `692376a071` the loader read
  the folder of the user in the installed form, not the folder the installer lays: run 52927328238 read, on Ubuntu
  and on Fedora, « Moteur de route : Python (pas de module compilé sur ce poste) », its diagnostic saying
  `absent`, and the trial printed « NOT PROVED » as written. Two commits that are not the farm's change it
  (`df8adf2276`: where a shipped module lives; `38a2da7b06`: the loader). **Since the farm lies on them, a start
  without that line FAILS** (the constant `ENGINE_JUDGED` of `rpm_trial.sh` and of `windows_engine_trial.ps1`,
  switched in a reviewed commit). **Read on 31 December 2026**: run 52930416219, « Moteur de route : module
  compilé (Rust). » on the console of the launcher at each start, on Ubuntu 24.04 (Python 3.12.3) and in the
  Fedora container (Python 3.14.11), its diagnostic saying `ready true`, `source "package"`, `provenance
  "ferme"`; run 52930416206, the same line on the x86_64 Windows (Windows Server 2025, Python 3.15.3, an
  administrator account). What that proves: the module the installer laid is found, judged and loaded by the
  launcher, in its bounded child first. What it does not: **no route was computed in a trial** (the diagnostic says
  `engine "python"`, the engine of the last calculation, and none was asked).
- **A fault the Windows trial found, settled since in `tools/` (its owner's commit `6582a7c339`, in the frozen
  head of noon, 31 Dec): the first load wrote in the installation folder.** Run 52956248778, same job, same
  trial, not relaxed: the line of the compiled module read, then « 2052 files expected; missing 0, changed 0, not
  of the package 0 », and the job green. What had been found: run
  52930416206, job « msi on x86_64 »: after the start, the installed folder held 33 files that are not the
  installer's, all Python bytecode (`tools/__pycache__/safe_json…`, `zip_guard…`, and 31 under
  `tools/route_engine/__pycache__/`), and the job ended red, as written. They are the modules the bounded child of
  the first load imports: the launcher itself sends its bytecode to the cache of the account, but that child is
  started with `-I`, which reads no variable of the environment, and without the option that carries the rule
  (`state_roots.child_flags` exists for that). On Windows the installation folder belongs to the account, so the
  files are written; under Linux `/opt` belongs to root and nothing is, which is why the Linux trials are green.
  The remedy was in `tools/`, which is not the farm's; the trial was never relaxed, and stayed red until it came.
- **Windows on x86_64: job « engine »** (`windows_engine_trial.ps1`, on `windows-2025`). The trial of the installer
  as a pilot stays on the only Windows 11 image, an Arm machine, which may not load an x86_64 module (what its
  launcher says is printed, not judged). The x86_64 image is a Windows Server, which refuses Windows Installer to
  a standard account (section 13); no policy is changed to pass. **So the loading is tried under the account of
  the machine, an administrator: it proves the loading and nothing about a standard account.** It installs, compares
  every installed file, cuts and reads the network, loads the module where it was laid, starts the suite once until
  the line of the route engine (150 s at most), stops it, and removes the suite. First played in run 52930416206:
  module loaded where it was laid, the network read as cut, the line read after 10 s, then the fault above.
- **Not declared: the C library.** The Linux module is built against the glibc of `ubuntu-22.04` (2.35) and asks
  `GLIBC_2.34` at most; the packages declare no such need, on purpose: on an older system the suite installs, the
  loader refuses the module and says why, and Python serves. Not tried on such a system.
- **What a delivery will ask of the release workflow** (its owner writes it; nothing here does): the installers
  attached to a version are built in the run of that version, never taken from a trial of the farm. The order is:
  the modules, then ONE archive made with `--route-core` for both systems, then the installers from that archive
  and those modules, then the job that writes the page, hashing again what it received.

**macOS, a trial and nothing else: job « macos, an unsigned library »** of `route_core.yml`
(`.github/farm/macos_unsigned_trial.sh`; asked by the ergonomist on 31 December 2026; first run 52927328054). On an
Apple silicon machine and on an Intel one, with the module the job « macos » of the same run built: it reads what
the machine says of its own guards (never changes one) and the signature of each half of the module; makes with
`pkgbuild` a package of one folder, named « trial-only », with no script, not signed, never uploaded; reads what
macOS says of it (`pkgutil --check-signature`, `spctl --assess`), **adds** to it the mark a browser puts on a
downloaded file and reads again; installs it with `installer -pkg`; reads the laid files (owner, mode, marks,
SHA-256); then asks each Python of the machine at 3.10 or above, as the ordinary account of the job, to load the
laid library, printing the signature and the entitlements of that Python. **What macOS answers is told in the
summary of the run, never judged**; only a trial that could not be played fails. Its limits: a machine of GitHub is
not the Mac of a pilot; the package is installed from a command, not by the window a double click opens; nothing
removes or works around a protection of macOS; nothing is concluded about a signed or notarised file. **Its result
is never an advice to a pilot**: a command installs without the question macOS asks a person, and no tutorial may
draw a gesture from it (security review, 31 December 2026).

What the Intel machine answered in run 52927328054 (macOS 15.8.3). **GitHub gave no Apple silicon machine to the
other job** (« The job was not acquired by Runner of type hosted even after multiple attempts », cancelled after
the wait; the run ends red for that alone): nothing is said for Apple silicon.

- **the machine is not a pilot's Mac in one more way: it says « System Integrity Protection status: disabled »**
  (assessments enabled). Whatever follows is read with that in mind;
- the module: its arm64 half carries the signature the linker writes (ad hoc); its x86_64 half is « not signed at
  all », and `codesign --verify` of the file ends with 1;
- the package: « no signature »; `spctl --assess --type install` answers « rejected, source=no usable signature »,
  before and after the mark of a download is added: the window a double click opens would not install it;
- `installer -pkg`, from a command, as an administrator: ended with 0, the three files laid, root, 0644, the same
  SHA-256 as built, and **the laid library does not carry the mark of a download**;
- the six Pythons of the image at 3.10 or above (one from Homebrew with no entitlement read, five from python.org
  whose signature allows libraries of another signer), all x86_64: **each LOADED the unsigned library**. The
  Python of Xcode (3.9.6) is under the floor of the module and was not tried.

That is one image, with a guard off, a command instead of a person, and Pythons that are not the one macOS ships:
it says the unsigned library is not refused **there**, and nothing about a pilot's Mac.

**The trial of the release path: `release_trial.yml`** (asked by the security review, 25 December 2026). The release
workflow runs on a pushed tag and ends with a page: none of it can run without a tag, and a tag is not spent to find
out. Until 31 December 2026 this trial played one part of it (the two builds of the module, then the control of the
module cut out of a copy of `release.yml`; runs 52924192285 and 52930416141, green). Since the release workflow took
its form of four floors (section 16), the trial is **the whole file**: `.github/workflows/release_trial.yml` is
WRITTEN by `.github/farm/release_trial/form.py` from a copy of `release.yml` kept outside the workflows folder
(`.github/farm/release_trial/release.yml`, so that it is not a second tag workflow), by a closed list of changes,
each an exact text found an exact number of times; a `release.yml` that moved under one of them is refused. Nothing
is retyped, and the first job of the trial writes the file again from the copy and compares, byte for byte. What the
list changes, and nothing else: the trigger (a branch of the farm; a tag is refused), the tag (a word), the called
workflows asked for a trial, the reference the controls read (the commit of the run), the archive made with
`--ref HEAD`, the Git LFS images (carried by `farm_lfs.yml`, never downloaded: the checkout « with its images » of a
version is therefore NOT tried), and the end: the last job loses its right to write and its two steps that create
the page, and stops after its control. One job has a second permission (`actions: read`), as in `release.yml`. When
`release.yml` changes, the copy and the generated file change in one reviewed commit.

**Two cases of the suite that need a compiled module: `route_core_cases.yml`** (asked by the ergonomist, 1 January
2027). K2653 and K2654 (`tests/v3/cases/route_core.py`) end with a part that needs, beside them, a module built by
the developers' script (`tools/route_core/compile_core.py`, what `compiler_coeur.cmd` and `compiler_coeur.sh`
start): the whole integrity check accepts that module and the Rust core serves with Python's answers, the same
module with one byte changed is refused (K2653), and a module built on a CRLF checkout carries the fingerprint
`rust_core` computes from the text (K2654). Where no such module is, both cases say « skip » before that part and
the runner still ends on 0. « Moteur de route (cas K2653 et K2654) » plays them whole on a machine of GitHub,
`windows-2025`, in one job:

1. the checkout of a Windows workstation: `core.autocrlf true`, the whole tree, the Git LFS files left as pointers
   (the job stops if one object was fetched), and the job stops if the three sources of the module are not in CRLF.
   K2654 compares its last part with a CRLF checkout and could not pass on an LF one: that is why the job is a
   Windows one, and a Linux job would first need a change of the case, which is not the farm's;
2. the Rust of the image, printed and not judged, then `python tools/route_core/compile_core.py --oui` as a
   developer runs it: the crates of `py/Cargo.lock` listed, `cargo build --release --locked`, the guard on the
   bytes of the module, the first load in the bounded child, the local record. The step passes only on the script's
   0, and prints the record;
3. `python tests/v3/run.py --grep K2653,K2654`: the runner of the suite is the judge, unchanged. A line « SKIP »,
   a skipped step, a failure or an error stops the job; it asks for the line « 2 case(s): pass 2, fail 0, known 0,
   skip 0 ».

The runner refuses to start without the Playwright package, before any case and whatever the cases: the job
installs that one package from PyPI at a version named in the file (`--only-binary :all:`). No browser is
downloaded and none is started (both cases are static); the runner cuts its own network before it reads a case. So
the job asks the network for GitHub, crates.io and PyPI, and nothing else. The module built here is the
developers' one, never the module of a package (the recipe above, with its named toolchain); nothing is uploaded.
The workflow starts on demand and on a push to a branch of the farm that changes its own file; the request of a
trial (section 16) does not start it.

**Its first run** (1 January 2027, run 53118237199, on the tree of the tag v6.0.0-beta.1 plus this workflow and its
two documents; green, one job, two minutes). No Git LFS object fetched; the three sources in CRLF, no line ending
in LF alone. The Rust of the image was `rustc 1.100.1 (20ddd0171 2026-11-25)` with `cargo 1.100.1`: not the named
toolchain of the packages. `compile_core.py --oui` listed the 15 crates of the lock file, built, and ended on « Le
cœur Rust est prêt »: `route_core_native.dll`, 641 536 bytes, with its local record (source « local », provenance
« poste »). pip installed `playwright 1.64.1` with `greenlet 3.5.6`, `pyee 14.0.0` and `typing-extensions 4.16.0`;
the runner said « python 3.12.10 », the Chrome of the image, and then « PASS » for K2653, « PASS » for K2654 and
« 2 case(s): pass 2, fail 0, known 0, skip 0 ». What it is: a Windows machine of GitHub, once. What it is not: a
developer's own computer, a Linux or a macOS build, or a word on the module of a package. Seen and not judged: under
Python 3.12 the import of the case files prints about thirty « SyntaxWarning: invalid escape sequence ».

## 12. The installed suite: Linux packages (`.deb`, `.rpm`)

The third form of the suite, after the shells and the delivery archive: **the launcher, installed**. A package puts
the delivery archive on the computer and adds menu entries; the pages open in the web browser, served by the
launcher, exactly as with the archive. Ordered on 25 December 2026 (the owner: « deb ET rpm, j'insiste »), Linux
first; milestone: beta 1. **Nothing is delivered: the packages are workflow artifacts of 7 days, unsigned.**

`.github/workflows/packages_linux.yml` builds them with `desktop/installed/build_linux.py` (standard library), from
the list `desktop/installed/layout.json`.

**What a package holds.**

| Where | What | From |
|---|---|---|
| `/opt/sog-suite/` | the delivery archive, entry for entry | `tools/publish_dist.py --ref HEAD`, run in the job; its closed white list decides, nothing is added to it |
| `/opt/sog-suite/installed.txt` | the marker: one word, `deb` or `rpm` | written by the builder; never in the archive (the builder refuses an archive that holds it) |
| `/opt/sog-suite/tools/route_core/shipped/` | the compiled module of the route engine: `libroute_core_native.so`, `manifest.json`, `THIRD_PARTY_LICENSES.txt` | the job « module » of the same run (section 11, « The module inside an installer »); never in the archive |
| `/usr/bin/sog-suite` | the command: one line, `exec /bin/sh /opt/sog-suite/lancer.sh "$@"` | `desktop/installed/sog-suite.sh` |
| `/usr/share/applications/sog-suite-<id>.desktop` | one menu entry per line of `layout.json`, names and comments in four languages | the builder |
| `/usr/share/icons/hicolor/scalable/apps/sog-suite.svg` | the icon | `assets/favicon-flight.svg` of the archive |
| `/usr/share/doc/sog-suite/copyright` | the licence text | `LICENSE.md` of the archive |

The archive is built in the job as an intermediate file, by the same script and the same list as a release; it is
not left as an artifact (section 10: one workflow builds the archive of a version, and it is not this one).

**The packages are the ones of a processor** since 31 December 2026, because they lay a compiled module:
`sog-suite_<version>_amd64.deb` and `sog-suite-<version>-1.x86_64.rpm` (they were `_all` and `noarch`). A Linux on
another processor takes the delivery archive. Run 52927328238 (31 Dec 2026, version 6.0.0-alpha.8):
`sog-suite_6.0.0~alpha.8_amd64.deb`, 46 783 648 bytes, and `sog-suite-6.0.0~alpha.8-1.x86_64.rpm`, 52 196 941
bytes, 2 052 files each; installed by `apt` on Ubuntu 24.04 and by `dnf` in the Fedora container, started,
upgraded and removed as before.

**Who the package says it comes from.** The publisher of the suite, « ASR – Aeronautics Software Resources »:
the name of the `Maintainer` of the `.deb` and the `Vendor` of the `.rpm` (no packager). The address of the
`Maintainer` is an `example.invalid` one: no address of the publisher is known to the farm, and none is made up.
That the file was built by the farm and is not signed stays in the description.
The name is written once, in `desktop/installed/build_linux.py` (`PUBLISHER`); the Windows builder reads it there,
and a macOS package would too the day it has such a field. Built with that name: run 52523578901.

**What a package does not hold, and does not do.**

- **No script of the package manager** (no `preinst`, `postinst`, `prerm`, `postrm`, no `%pre`, `%post`, trigger):
  nothing of ours runs as root at installation or removal. Files are put, owned by root, and taken away. The menu
  and the icon are picked up by the triggers of the desktop's own packages.
- **No data, no secret, no Python.** The second lock of the shells (`stage_web.forbidden`) is applied to every
  carried path, a Git LFS pointer in place of a file is refused, and so is anything that is not a plain file.
  **One compiled file**: the module of the route engine, not signed, which the package manager neither strips nor
  rewrites (the check of the built package compares its SHA-256 with the one staged).
- **No state.** Everything under `/opt/sog-suite` is read-only for the pilot. Data, settings, keys and caches go to
  the home folder of each user (`sog-suite` under the data and cache folders of the desktop standard): that is a
  change of the launcher, which reads the marker to know it runs from a package. **Until the launcher has it, an
  installed suite cannot keep anything and must not be given to anyone**: the packages prove the packaging, no more.
  Removing a package never removes what a user keeps.
- **No signature.** Neither package is signed, and the farm has no key. A package manager will say so.

**Python: refused by the package, not at the first start.** The floor and the ceiling are read in the archive's own
`tools/python_floor.py` (`MIN_PYTHON`, `MAX_PYTHON`), never copied here. The `.deb` depends on
`python3 (>= 3.11) | python3.11 | … | python3.14`, the `.rpm` on the same alternatives as one rich dependency
(`python3 >= 3.11 or python3.11 or … or python311 …`, the last names being those of openSUSE, written from memory):
a system whose `python3` is older but which offers a newer Python as a package gets it installed with the suite (the
launcher looks for `python3.12`, `python3.11`, `python3.14`, `python3.13`, then `python3`); a system that offers
none is refused by its package manager, whose message names Python. The way to install is therefore the package
manager (`apt install ./<file>.deb`, `dnf install ./<file>.rpm`), which refuses before putting any file; `dpkg -i`
alone unpacks the files first and leaves the package **not configured** (nothing runs: there is no script), to be
removed with `dpkg --purge`. The tutorial must give the `apt` and `dnf` commands. A sentence of our own at that moment would need
a script run as root before installation, and would not even be reached by `apt` or `dnf`, which refuse first: there
is none. Both packages also depend on `git` and recommend `git-lfs`, `xdg-utils` and `python3-pip`; each recommends
the window module of Python under the name of its family (below).

**pip is recommended, not required** (30 Dec 2026; the owner's word of 23 Dec: on Linux the dependencies make it
smooth, « deb AND rpm »). The suite starts without pip; only the script of the optional libraries (§ 15) needs it,
which is what a recommendation means, and `apt` and `dnf` both install what a package recommends unless the
pilot told them not to. A requirement would add nothing for him, and would mix a second unmet dependency into
the refusal under the Python floor, which must name Python. `python3-pip` is the pip of the system's `python3`:
a suite that takes another Python of the system (`python3.12` beside an older `python3`) gets none from it.

**The window module of Python (tkinter) is recommended too, under two names** (31 Dec 2026, asked by the
ergonomist). The launcher opens its window « choose a folder » with tkinter; without the module that button is
off with its cause and the field beside it still works: a recommendation, like pip, not a requirement. The
module has one name where `apt` installs and another where `dnf` does, so `layout.json` holds the shared list
(`recommends`) and one list per format (`recommends_deb`: `python3-tk`; `recommends_rpm`: `python3-tkinter`);
the builder writes and checks, in each package, the shared names then the ones of its format, and refuses a
name written twice. The proof is the one of pip: on Ubuntu `python3-tk` is taken away first, in Fedora the image
is read first, and after the installation by the command of the tutorial the job fails unless `import tkinter`
answers for the system's `python3` and the package of that name is installed; the package that owns the file of
the module is read and printed. Imported only: no window is opened on a machine of the farm, so **that the
window opens on a screen is not proved by any job**. The same limit as pip: it is the tkinter of the system's
`python3`, and a suite that takes another Python gets none from it. On Windows and macOS no installer brings
Python, so nothing is added there: `image_python.sh` now says, for each Python it finds on an image, whether it
has the module (read, not judged).

**The launcher on a system without Python, with no terminal** (31 Dec 2026, asked by the ergonomist). When it
finds no Python, `lancer.sh` asks whether it may install one with the package manager of the system; its rule is
that nothing is installed without an answer really typed in a terminal. Every trial machine has Python, so that
question was never reached. The image of Fedora has none: in a container of its own, thrown away, with no
network, the phase `nopython` of `rpm_trial.sh` lays the files of the package without its dependencies (`rpm -i
--nodeps`; the refusal of the package manager is another trial), then plays the command of the menu entries
three times as an ordinary account, never from a terminal: with nothing to read, with a « o » coming from a pipe,
with an empty line coming from a pipe. Judged: the launcher ends with a code that is not 0, within 60 s; no
Python appears; the list of the packages is the same after each play. What it says is printed and not judged:
the sentences are its owner's. **Not played, and not provable by a job: the question itself**, which needs a
terminal and a hand, and what a « yes » typed there installs. The container has no network, so an installation
could not have succeeded there anyway: what the trial shows is that none is attempted (the list of the packages
and the lines said), not that one would fail.

First run 53006545517 (31 Dec 2026, head `eecf6d4065`): **red by a fault of the trial itself**, not of the
launcher. The first play (nothing to read) ended with code 1 after two lines, « Python 3 est introuvable. » and
« Rien n’est installé. Installez Python 3.11 à 3.14 vous-même … », then the trial compared the two lists of
packages with `cmp`, which the image of Fedora does not have: the missing tool was read as a change. The two
other plays did not run. The comparison is now made with `comm`, of coreutils, as elsewhere in the script.

Run 53008291516 (head `9194f75bd8`), green, the three plays read. With nothing to read, with a « o » coming from
a pipe and with an empty line coming from a pipe, the launcher said the same two lines, « Python 3 est
introuvable. » and « Rien n’est installé. Installez Python 3.11 à 3.14 vous-même … », asked nothing, and ended
with code 1; after each play no Python had appeared and the list of the packages was the same. Since then the
comparison stands alone in its line (in this phase and in the trial of the upgrade): that shell has no
`pipefail`, and a `comm` that failed at the head of a pipe would have given no line, read as « nothing changed »
(Sécurisation's remark). Run 53009485947 (head `1eb8b6900b`), green: the three plays as before, and in the trial
of the upgrade, `.rpm` and `.deb`, « not the same as before: 0 » after the upgrade and after the older package
was asked.

Played on 31 Dec 2026, head `824964de85`: `packages_linux.yml` run 52962573516, `packages_windows.yml` run
52962573443, `packages_macos.yml` run 52962573436, green. **The two names are the right ones.** Ubuntu 24.04: the
image has no `python3-tk` and no tkinter for `/usr/bin/python3`; after `apt install ./<file>.deb`, `import
tkinter` answers (Python 3.12.3, Tk 8.6) and the file of the module belongs to `python3-tk` (3.12.3-0ubuntu1).
Fedora 44: no `python3` in the image; after `dnf install`, `import tkinter` answers (Python 3.14.11, Tk 9.0) and
the file belongs to `python3-tkinter`. **What the recommendation weighs**, against run 52959803826 of the same
day, before it: on the image of GitHub apt adds 6 packages where it added 3 (`python3-tk`, `blt`,
`tk8.6-blt2.5`; 95.3 MB on the disk against 92.8); on a bare Ubuntu, with the recommended packages, 283 packages
against 277 (216 MB to take against 214, 912 MB on the disk against 903); in the bare Fedora, dnf would install
118 packages against 97, 272 MiB against 251 (Tcl, Tk, the X11 and font libraries a system with a desktop
already has). Without the recommended packages nothing changes on either. After `apt remove` of the suite
`python3-tk` stays installed, and the simulated `apt autoremove` does not propose it on that image (it proposes
`python3-pip` and `python3-wheel`, as before). **What the Pythons of the other images have, read**: on Windows
all of them have tkinter (`py -3` 3.15.3, and the `python` of each machine: 3.12.10 on x86_64, 3.13.17 on Arm);
on macOS `python3.12` (the one taken, 3.12.10), `python3.11` and `python3.13` have it, and `python3.14` and
`python3` (both 3.14.7) do not: **a pilot's Mac may have a Python without the module**, and the button is then
off with its cause.

Played on 30 Dec 2026, run 52741490530, green. Fedora 44: no `python3` and no pip in the image; after `dnf
install` of the package, pip 26.0.1 (`python3-pip`, listed by dnf under « Installing weak dependencies »), and
the Python the suite takes has it. Ubuntu 24.04: `python3-pip` taken away, no pip left for `/usr/bin/python3`;
after `apt install ./<file>.deb`, pip 24.0 again. On that image apt added two packages to the suite,
`python3-pip` and `build-essential` (what `python3-pip` itself recommends there; a new Ubuntu, which has less,
will be given more). The sites apt named, by root, before any start of the suite: `azure.archive.ubuntu.com`
and `packages.microsoft.com`, the sources the image of GitHub is set up with; told, not a closed list.

**The weight of that choice is measured, not supposed** (asked by the ergonomist, 30 Dec 2026: `python3-pip`
itself recommends compilers on Ubuntu, and the owner decides between smoothness and weight; decided since, see
below). Nothing is
installed for it. Ubuntu: a job of its own, `weight`, makes the smallest Ubuntu 24.04 in a folder with
`debootstrap`, from the archive the image of the machine already asks (no image of a container, no other
registry), and asks `apt install ./<file>.deb` there twice, answered no: with the recommended packages and with
`--no-install-recommends`; it prints the number of packages, what apt would download and the disk space it
announces, and which names of compilers are among them. Fedora: the trial asks `dnf install` twice in its bare
container, answered no, with and without the weak dependencies, and prints the number of packages and the sum
of dnf's own column of sizes. Both systems are barer than a pilot's: the numbers are the most the package can
bring, an upper bound.

Played on 30 Dec 2026, run 52744116466, green; the suite itself is in every number (one package: its `.deb`
is 46 MB, and dnf counts it 80 MiB once installed).

| Bare system | Packages | To download | Once installed |
|---|---|---|---|
| Ubuntu 24.04 (90 packages before), with the recommended packages | 277 | 214 MB | 901 MB |
| the same, `python3-pip` refused (as if the package did not recommend it) | 186 | 127 MB | 610 MB |
| Ubuntu 24.04, `--no-install-recommends` | 38 | 24.9 MB | 194 MB |
| the same, `python3-pip` asked alone | 44 | 29.9 MB | 207 MB |
| Fedora 44, with the weak dependencies | 97 | 45 MiB | 249 MiB |
| Fedora 44, without them | 80 | 32 MiB | 211 MiB |

On Ubuntu the first line is not the weight of `python3-pip` alone: with the recommended packages apt takes
what EVERY new package recommends in turn (those of `git` and of Python too). The second and fourth lines
(run 52745496467) separate its part. **With the settings of a new Ubuntu, recommending `python3-pip` weighs,
on a bare system, 91 packages, 87 MB to download and 291 MB once installed**, the compilers among them
(`build-essential`, `gcc`, `g++`, `make`, `dpkg-dev`, `python3-dev`, read in apt's list of new packages; with
`python3-pip` refused only `cpp` is left of them). pip alone, without what it recommends, is 6 packages, 5 MB
and 13 MB. The image of GitHub as it is (1213 packages, pip and `gcc` already there) says nothing of that
weight: apt would install one package, the suite, 83.9 MB once installed, with or without the recommended
packages; with `python3-pip` taken away first (the trial of the `.deb`, same run, `python3-wheel` gone too by
the fault told below) apt adds three small packages, 1.4 MB to download and 7 MB, the compilers being there.
A pilot's Ubuntu with a desktop is between that image and the bare system: not measured. The names of
compilers printed by run 52744116466 were read in the whole answer of apt, the lists of what it only suggests
included: not a fact, corrected since. On Fedora no compiler is among
the 97 packages (read in dnf's table of run 52741490530, where ten are « weak dependencies », `python3-pip`,
`git-lfs` and `xdg-utils` among them); 17 packages and 38 MiB separate the two lines. `debootstrap` runs with
`--force-check-gpg` (Sécurisation): the archive is read over http, an unchecked start must stop. Every question
to apt carries `--download-only` beside `--assume-no` (Sécurisation): where apt has nothing to add to what is
asked, as on the image of GitHub, it asks no question and would install; with the option dpkg is never run.
The site apt named in the trial of the `.deb` was another mirror of Ubuntu in that run
(`us-west-2.ec2.archive.ubuntu.com`): the image picks it, the workflow does not.

**Decided** (the user's word, 30 Dec 2026, carried by the ergonomist: « oui, recommandé »):
`python3-pip` stays in `Recommends` of the `.deb`, as in the `.rpm`, at the measured price of at most 91
packages, 87 MB to download and 291 MB once installed on a bare Ubuntu; nothing changes in the package, and
that word delivers none.

**Without the recommended packages** (`apt install --no-install-recommends`, or a `dnf` set not to install
weak dependencies) a pilot has no pip. Read in `tools/install_libs.py`, not played: the script of the optional
libraries does not look for pip before it runs it; `python -m pip` then fails with Python's own line, in
English (« No module named pip »), and the script adds that the installation of the group failed and to read
the lines above. No sentence names pip as what is missing, nor how to get it. Told to the ergonomist, for
the owner of the script. And `dnf remove` of the suite takes `python3-pip` away with it when nothing else
asked for it (seen in the run): the tool of the system removes the dependencies it brought.

**Three menu entries, one installed suite.** « SOG Pilote », « SOG Compagnie » and « SOG Maintenance » start the
same command with a different page; the launcher answers « already running » to the second one and opens its page
in the same suite. The rule (ergonomics session, 26 December 2026, which the owner may contest): one entry per
application of the frame, named « SOG » then the NAME THE SCREEN GIVES THE APPLICATION, in each language (the
table `APPS` of `frame/app.js`), never a translation written for the package: « Missions » is a module of
« Compagnie », not its name. The entries are a list in `layout.json`; the builder reads the table in the archive
it packs and refuses to build when an entry is missing, opens another application, or bears a name the screen
does not give (a table it cannot read as written today stops it too: nothing is guessed). `Name=` is the English
name, `Name[fr]`, `Name[de]` and `Name[es]` the three others.
Two things are open:

- the launcher builds its address as `<page>?t=…`, so a page that already has a query (`frame/?app=company`) loses
  it and opens the Pilot application: the two entries that pass `--page` need a change of the launcher;
- the entries open a **terminal** (`"terminal": true`), where the launcher writes what it does and where closing
  the window stops it, as with the archive. Without a terminal the launcher would run unseen until the session
  ends, with nothing on screen to stop it: that needs a way to stop the suite from the page first.

**What a run proves.** The two packages are read again after they are built (`build_linux.py check`): the fields,
the dependencies, that the control part holds no script, that every file and folder is a staged one, plain, owned by
root, and that the `.rpm` names no machine (its build host is a fixed word). Then the `.deb` is installed on the
machine of the job (Ubuntu 24.04), the command is run as far as the launcher's help, the package is removed and
nothing of it is left; and on Ubuntu 22.04, whose Python is under the floor, `dpkg -i` must leave it unpacked and
not configured, with a reason that names Python, unless that machine already has a newer Python.

**The `.deb`, started without network** (job `deb`, Ubuntu 24.04). The rule: the launcher never reaches its sites
from a machine of GitHub; that would be a trial on the real network, which the owner has not given. So the job
installs the `.deb` again, with the line of the tutorial and the network of the machine (`apt install
./<file>.deb`, by root; the suite is not started there). The image carries pip and a new Ubuntu does not, so
`python3-pip` is taken away first and the job fails unless the installation brought it back; every site `apt`
named is printed. Then the version of the base, the marker `deb`, owners and modes, `dpkg --verify`, which
compares digests. The job makes an ordinary account for the trial, in no group but its own, and copies the script of
the trial out of its workspace, in a folder of root. The suite is then started **only** inside a new, empty
network (`unshare --net`): root, inside it, brings the loopback interface up and becomes that account for good
(`setpriv`: no group kept, the environment of the machine dropped, no privilege to get back). Before it starts
anything, the script **reads** the network it sees (`/proc/net/dev`: the loopback alone; `/proc/net/route`: no
route) and stops if it is anything else; no connection is tried to prove it. If the empty network cannot be made,
the step fails: there is no second try with the network of the machine, no other container, no other site. The
start is the one of the `.rpm` (`rpm_trial.sh start deb`), with the same proofs; the files of the package are read
again by the job, as root, after it; then the removal, and none of the package's paths may be left (the state of
the account stays, as on a pilot's computer).

**The removal is the one of a pilot: `apt remove`** (ergonomist, 30 Dec 2026; `dpkg -r` until run 52744116466).
The job reads in apt's own list what it takes away, and fails unless it is the package and nothing else; it
prints the state of `python3`, `git`, `git-lfs`, `xdg-utils`, `python3-pip` and `build-essential` after it;
then it SIMULATES `apt autoremove` (`apt-get -s`, by the ordinary account of the job, never by root), and tells
which packages apt would take that it would not have taken before the suite (the same simulation is run
before the installation, and the two lists compared). Nothing is downloaded for it. The limit: on the image
of GitHub `python3` and `git` are there before the suite, so the run reads the fate of what the installation
brought there (`python3-pip` and what it recommends), not the fate of a Python the suite would have brought.

Run 52745496467, **red on this job, by a fault of the trial**. Read before the fault: `apt remove sog-suite`
took away the package and nothing else (83.9 MB freed); `python3`, `git`, `git-lfs`, `xdg-utils`,
`python3-pip` and `build-essential` were still installed after it. The fault: `apt autoremove` was « asked and
answered no » with `--assume-no`, and on the image of GitHub apt asked nothing and REMOVED: three packages
before the suite (`python3-wheel` among them, which the installation then brought back), two after it (7 MB;
their names were not printed). The guard that counts the installed packages stopped the job. Nothing of the
kind happened in the job `weight` (`--download-only`, guard read) nor in the bare system, which is not set
that way.

Run 52748121451, green, the simulation in place. The cause is read: the image of GitHub sets
`APT::Get::Assume-Yes "true"`, so apt asks nothing there. `apt remove sog-suite` takes away the package and
nothing else; `python3`, `git`, `git-lfs`, `xdg-utils`, `python3-pip` and `build-essential` stay installed.
`apt autoremove` would then take four packages: `python3-pip`, `python3-wheel` and two libraries of the image
(`liblldb-16t64`, `liblldb-17t64`); three of them it would already have taken before the suite, the trial
having removed `python3-pip` first. **What it would take because of the suite is `python3-pip`, alone**;
`build-essential`, which came with it, is not proposed on this image (why is not read). So, on Ubuntu, what
the installation brought stays after `apt remove` until the pilot asks `apt autoremove`. On Fedora the removal
is read:
`dnf remove` of the suite takes away, as « unused dependencies », everything the installation had brought to
the bare container, `python3` and `git` included (97 packages, run 52741490530).

**The `.rpm` and a container of Fedora.** No machine of the farm has `dnf`, so the job `rpm` takes an image of
Fedora and runs `desktop/installed/rpm_trial.sh` in a container of it. **Two values in the workflow say how far the
job goes**; each is changed by a commit of its own, read by the security review before it is pushed, and no input
of a manual run changes either:

| Value | The job |
|---|---|
| `FEDORA_DIGEST` empty | asks the registry the digest of the tag, says the value to write, and stops: nothing is downloaded, nothing started |
| `FEDORA_DIGEST` written | asks first every address the pull will ask (below); pulls the image by its digest; reads it in a container **without network**: the system, the package manager, a Python or none, the addresses its package manager would ask, and what the package still asks of it (`rpm --test`, which puts no file) |
| `FEDORA_INSTALL: 'true'` | installs for real, in three parts |

1. **as root, network on**: `dnf install -y ./<file>.rpm`, the command of the tutorial, with nothing added (the
   package is not signed: what `dnf` says of it is in the log). Then the installed package is read: its marker says
   `rpm`, it has no script and no trigger, `rpm -V` finds every file as packed, all owned by root and writable by
   root alone; the packages `dnf` added with it are listed;
2. **as an ordinary account, network cut**: the job disconnects the container from its network first, so nothing
   the launcher starts (data, Git LFS, weather) can leave the machine. The command of the menu entries shows the
   launcher's help, then starts the suite once (`sog-suite --no-browser`); the trial asks the launcher's own
   question (`config/repository_tree` on 127.0.0.1) until it answers, reads the first two pages, stops it, and
   prints what the launcher wrote on its console, in the account's home folder (names only) and under
   `/opt/sog-suite`. The step **fails** when: the installed package does not carry the version of the base
   (`config/repository_tree`, block `release`, read by the job); `installed.txt` is not a file of the package
   saying `rpm`; the account is root or in another group than its own; the network read in `/proc/net` is not
   the loopback alone, in which case nothing is started; the launcher does not say the form `rpm` (`form` of
   `GET /__setup/status`, printed with `script`: `null`, the zip form, and a missing field both fail); a line of the
   console carries « error », « Permission denied » or « Traceback » (the line « Dossier : » is printed); the launcher
   made no folder of state for the account (`~/.local/share/sog-suite`, `tools/state_roots.py`); a path written in
   the home folder is out of the two folders of the state (that one and `~/.cache/sog-suite`); a file of the
   package changed or anything was written under `/opt/sog-suite`. A red point here is a fault of the suite, given
   to its owner with the line of the log: the script never works around it;
3. **as root, network still cut**: `dnf remove -y sog-suite`. None of the package's paths may be left; the
   packages that came with it and stay, and every other path the system gained, are listed.

**The sites, and the owner's words.** On 25 December 2026 the owner allowed, for this job and on a machine of
GitHub only: one image of Fedora from `registry.fedoraproject.org`; then, asked with both names,
`cdn.registry.fedoraproject.org`, the delivery host the layers of the image come from, and
`dl.fedoraproject.org`, Fedora's own server, for the dependencies of the `.rpm`. On 26 December 2026 he added
`kojipkgs.fedoraproject.org`, for the dependencies too: the first run that installed (51853197692) stopped on its
own guard because the log of `dnf` named that host, 296 times, beside the 216 mentions of the server the trial
writes. The next run that installed (51953465415) printed those lines: dated the day before the run, naming the
packages of the base image. They are the log **the image already carried**, written when it was built; the lines
of the run itself named `dl.fedoraproject.org` alone, with as many package files as dependencies. The guard then
read the two parts apart (below), and run 51956308094 counted them: 296 mentions of that host before the
installation began, none since. So `kojipkgs.fedoraproject.org` **is not in the closed list** of the guard, which
holds `dl.fedoraproject.org` alone: the owner's word on it was a ceiling and has not been used. If `dnf` is one
day sent there, or anywhere else, the job stops and says it, and the question goes back to the owner with that
fact. Nothing on a workstation, no other registry, no list of mirrors, no token.

- **The digest of the tag** is one request to the registry itself, which follows no redirection (an answer that
  sends elsewhere is printed and fails the step): the registry is then the only site contacted. The digest is
  what the registry answers on the day it is read, and nobody cross-checks it; the pin makes every later run start
  the same image.
- **The route of the image** (`desktop/installed/image_route.sh`): the name of the delivery host was written from
  memory, and the owner's word does not cover a host he has not seen. So before the pull, the manifest of the
  image, the manifest of the machine's platform and every blob they name are asked one request at a time, none
  followed blindly (a blob as the pull asks it, by GET, for its first byte only: nothing is kept). The registry must answer itself or send
  to that one host, which must then answer itself; anything else stops the job and prints the host that was named,
  and nothing is asked there. This proves the answers given to these requests a moment before the pull; the
  container tool then asks the same addresses by itself, and nothing constrains it. A manifest is also checked
  against its digest, byte for byte.
- **The dependencies.** The repository files of the image, which would ask a list of mirrors and pick one anywhere,
  are put aside: the trial writes two fixed addresses on Fedora's server (the release and its updates), signatures
  checked with the key the image carries. Before `dnf install`, the index of each of the two repositories
  (`repodata/repomd.xml`) is asked by its headers, no redirection followed (`desktop/installed/repo_route.sh`, on
  the addresses the trial itself says): the server must answer itself, or the job stops and prints what it was
  sent to. That is **not** the proof of where each package then comes from: `dnf` asks for them by itself and
  follows what it is answered. The log of `dnf` is **cut in two**: the script takes the size of each log file
  right before `dnf install` (a size it measures, never a date or a line read in the log), and what follows that
  size is what this run made `dnf` write; a file with no size taken, or shorter than it, is read whole as written
  by this run, and a last line left unfinished is read again with what follows it. The part **before** (the
  history of the image) is told with its counts and never judged. In the part **since**, the trial reads every
  address « scheme://authority », of any scheme, the authority taken whole, and fails if one is out of a closed
  list of one host, compared exactly, case included: `https://dl.fedoraproject.org` (a
  port, a « user@ », an address in brackets, a capital letter or another scheme is out of the list, on purpose;
  `file://` with an empty authority, a file of the container itself such as the key of the image, is the one
  other entry). For each address it prints the number of mentions, the number of lines that name a package file
  there, the number of different package files, and a few of those lines (control characters removed before
  anything is read, lines printed after fixed words and cut: the log is not trusted). Then one line per site of
  the list, copied in the summary of the job: « contacted in this run: YES » with the count since the cut, or
  « NO TRACE », which is what a log can say and not the proof that the site was not contacted. If `dnf` were sent to a
  third site during the installation, **that site would be contacted before the job stops**: the guard speaks
  afterwards. That guard runs **after** the downloads and proves, at
  best, what `dnf` **wrote**: never a redirection its server answered with unless the log writes it, and a line
  with a package file is not the proof of a download. When the log names no address at all, the run says
  « NOT CHECKED » in a warning and proves nothing on that point.

The container gets no variable of the job, no token, no new privilege, and two read-only folders: the packages and
`desktop/installed/`.

**The upgrade** (asked by the ergonomist, 29 December 2026: the same proof as for Windows, section 13; the Linux
tutorial says « do steps 2 and 3 again » and « not tried yet »). It is tried **in the two jobs above**, between the
start and the removal, not in jobs of their own: the image of Fedora is not pulled twice and Fedora's server is
not asked twice, and nothing here needs a network.

- The job `deb and rpm` stages the same archive a second time (`build_linux.py stage-next`) with **one** file
  changed: `version.json` says the number that follows its own (`following`, the one rule the Windows builder reads
  too). Its two packages are named `trial-only-…`, their description begins with « TRIAL ONLY, not a version of the
  suite », `check` refuses a package whose name or description does not agree with what it is, and their artifact
  is kept **one day**. No version of the suite has that number; nobody is given these files.
- After the first start, the pilot writes a file of his own in the folder of what the suite keeps
  (`rpm_trial.sh witness`). Then root, in a process that sees **no network** (the script reads it first, as for a
  start, and upgrades nothing otherwise), runs `rpm_trial.sh upgrade`: the list of the two folders of the state is
  taken (each path with its kind, each file with its size, the time of its last writing and its SHA-256; a link is
  noted with its target, never followed); the following package is installed over the installed one with the
  line of the tutorial (`apt install -y <file>`; `dnf install -y --cacheonly <file>`); then the script reads: **one**
  package, at the following version; every file as the package holds it (`dpkg --verify`, `rpm -V`); `version.json`
  of the installed suite says that version; owners and modes; the file of the pilot says what he wrote and the list
  of the state is the same, line for line.
- **The older package over the following one.** A package carries no script (a rule of this lot), so **it cannot
  refuse an older one itself, as the Windows installer does**: only the tool of the system can, and neither
  refuses: each names the downgrade and asks. Both are given the line of the tutorial without `-y`, and the answer
  « n » (for `apt`, the setting by which the image of a machine may answer yes to every question is switched off
  for that line): the tool must name the downgrade and stop, with one package, whole, at the following version, and
  nothing of the pilot changed. A pilot who answers yes there, or who adds `-y` to the line of `dnf`, goes back to
  the older version.
- Root reads the state of the pilot only when no folder that leads to it is a link and **no program of his account
  still runs** (the processes this one sees, by their owner; a name is printed for each one found): otherwise
  nothing is read and nothing is upgraded.
- The suite that is installed then is started once more by the pilot, with the proofs of the first start, and
  removed as before.

**Run 52535565581** (commit `6b9560442c`, green on five jobs; the first play). `.deb`, Ubuntu 24.04: `apt install
-y` put `6.0.0~alpha.9` over `6.0.0~alpha.8` (« 1 upgraded », ended with 0); one package, `dpkg --verify` empty,
`version.json` agrees, the file of the pilot and the 233 lines of his state unchanged. Asked for the older package,
`apt` wrote « The following packages will be DOWNGRADED », asked « Do you want to continue? [Y/n] », and on « n »
wrote « Abort. » and ended with 1: nothing changed. `.rpm`, Fedora 44, `dnf5` 5.4.10: `dnf install -y --cacheonly`
upgraded (« Upgrading », « replacing », ended with 0); one package, `rpm -V` empty, the 220 lines of the state
unchanged. Asked for the older package **with `-y`** (told, not judged, at that run), `dnf` wrote « Downgrading »
and **went back to `6.0.0~alpha.8`**, ended with 0; the state of the pilot was unchanged there too. So in that run
the suite started after the upgrade was, for the `.rpm`, the older one again; for the `.deb`, the following one
(its launcher says the version of `config/repository_tree`, the same in both packages: the start does not tell
them apart; the version of the package and `version.json` do). Since then `dnf` is asked as `apt` is, without `-y`
and answered « n », and judged.

**Run 52538595337** (commit `e871fb16d7`, green on five jobs). Both forms: no program of the account of the pilot
was running when root read his state (0 process). `.deb`: as above. `.rpm`: asked for the older package without
`-y`, `dnf` wrote « Downgrading », asked « Is this ok [y/N]: », and on « n » wrote « Operation aborted by the
user. » and ended with 1; the following version stayed installed, `rpm -V` empty, the file of the pilot and the 220
lines of his state unchanged; the suite started after it was the following one. In the container that second
start answered on port 8001, ten seconds after the first on 8000, with no program of the pilot left running: the
launcher simply took the next port (told, not explained further). On Windows, run 52538595289 (green on four
jobs) played the steps `start` and `remove` listing and counting the state with the walk that never enters a link.

What this does not prove: an upgrade between two real versions whose files differ by more than one; an upgrade by
`dpkg -i`, `rpm -U` or a software centre; a system where the newer package asks for a dependency the older one did
not (the network is cut: `dnf` and `apt` could not fetch it); what a tool does when a pilot answers yes (only said
by the run of `dnf -y`); any other system than Ubuntu 24.04 and Fedora 44.

**What it does not prove.** While `FEDORA_INSTALL` is not `'true'`, the `.rpm` is **not installed** anywhere.
Once it is, it is installed on **one** system, Fedora, by `dnf`: not on openSUSE (`zypper`), not on a Red Hat
family system, whose images come from sites the farm does not contact; and a user of Fedora gets the dependencies
from a mirror of the list, not from the server the trial names. A menu entry is never
clicked: no job has a desktop, and no page is opened in a browser. The `.deb` is started on one system, Ubuntu
24.04, and a start in an empty network says nothing of what the launcher does when it reaches its sites.

**Windows and macOS** have an installer each, sections 13 and 14: the same archive, the same three entries, the
same rule for what the suite keeps, and no Python carried.

## 13. The installed suite: Windows installer (`.msi`)

`.github/workflows/packages_windows.yml` builds `sog-suite-<version>-windows.msi` from the commit and leaves it as a
workflow artifact for 7 days. A trial: nothing is published, signed or given to anyone.

**What it is.** A Windows Installer package made of **tables and one cabinet**, written by
`desktop/installed/build_windows.py` (the tables, as text) and `desktop/installed/msi_pack.ps1` (the Windows
Installer object of the machine turns them into the package), with `makecab.exe` for the cabinet. **No tool is
installed or downloaded to build it**: everything is in Windows. The package carries no code of ours: no custom
action, no registry value, no service, no environment variable, no file association; the closed list of its 26
tables is in `build_windows.py` (`TABLES`). One of them, `Signature`, is empty: the search of a Python reads values
of the registry, never a file, and Windows stops an installation whose package searches without that table.

- **One account, no administrator right.** The files go to `%LOCALAPPDATA%\Programs\SOG Suite`; the package
  refuses an installation for the whole machine. Windows lists it for that account only (Settings, Apps).
- **What it holds**: the delivery archive, entry for entry (`tools/publish_dist.py`, its closed white list, the
  second lock of `stage_web.py`), the marker `installed.txt` with the word `windows`, and, since 31 December
  2026, the compiled module of the route engine under `tools\route_core\shipped` (`route_core_native.dll`,
  `manifest.json`, `THIRD_PARTY_LICENSES.txt`: the job « module » of the same run; section 11, « The module
  inside an installer »). It is the one compiled file of the package, for an x86_64 processor, **not signed**: an
  antivirus may hold a library it does not know. No data, no secret, **no Python**. No run has built the
  installer with the module yet.
- **Three Start menu entries** (SOG Pilote, SOG Compagnie, SOG Maintenance, the lines of `layout.json`), each
  starting the one `lancer.cmd` of the installed folder with its page. They keep the launcher's window: closing it
  stops the suite.
- **It guides the pilot.** One window before anything is copied: what is installed and where, where the suite
  keeps its state, whether Windows has a Python 3.11 to 3.14 registered (read in the registry by the package's own
  search tables, nothing is run), what the first start will ask when there is none (`lancer.cmd` asks before it
  installs Python with `winget`, or the pilot takes it from python.org), and that the installer is not signed. One
  window at the end: the three entries, how to stop, how to remove. Four languages: English, with a transform for
  French, German and Spanish inside the package, picked by Windows from the language of the account. The words
  are in `desktop/installed/installer_texts.json`.
- **What the suite keeps** (data, settings, keys) is in `%LOCALAPPDATA%\sog-suite`, written by the launcher, never
  by the installer; the removal does not touch it. The removal takes away the installed files, the three entries,
  and the compiled copies Python may have left beside its scripts (`__pycache__\*.pyc`), so that nothing of the
  installation folder is left.
- **Versions.** Windows compares three numbers: `x.y.z-alpha.n` becomes `x.y.(z × 10000 + n)`, beta adds 1000, rc
  2000, the final version 9000. A newer package replaces an older one; an older one refuses to install over a newer.
  Both are played by the job `upgrade` (below).

**The check of the build** (`build_windows.py check`, job `msi`): the built package is opened again; its tables
must be the closed list and equal, cell for cell, to what the build wrote; its only stream is the cabinet and its
only storages the three language transforms, which must name the three entries as `layout.json` does; then
`msiexec /a` unpacks it in a scratch folder (nothing is installed) and every file is compared, byte for byte, with
the staged one.

**The Python of the jobs** is the one the image of the machine carries: none is installed and no action sets one
up, so the jobs `msi` and `trial` contact no site beyond the repository and the artifacts of the run. Each job says
the version it found (`desktop/installed/image_python.sh`) and fails, before anything is built or installed, when
it is under 3.11, the floor of the suite; in the trial, the one judged first is the one `lancer.cmd` takes (`py -3`,
then `python`). An image without such a Python gives a red run that says so, not a download.

**The trial** (`desktop/installed/windows_trial.ps1`, job `trial`, on a machine of the run, thrown away with it)
is played **as a pilot**: the account of a machine of GitHub is an administrator, and the installer is for one
account without that right. The trial makes a standard account of its own (`sogpilot`, member of Users only; its
name and its folder are read absent first; its password is 32 random bytes, set again at each step, kept in the
process only, never printed, never written), and every program of the suite and of Windows Installer is started
under it (`desktop/installed/windows_as_pilot.ps1`, which builds the environment of that account again: what
Windows keeps for the machine and for the account, and the folders Windows gives it). The script itself stays the
account of the machine: it makes the account, cuts the network and reads what the pilot got. At the end the
programs of the account are stopped by its number and the account is taken away.
`msiexec /i` without a question; what Windows registered, judged on **what the Windows Installer holds** (the
ergonomist's order, 29 Dec 2026): installed for the pilot (state 5), « installed for another account » for the
account of the machine (state 2), the product not kept under the number of the machine (`S-1-5-18`), no
`Assignment` other than 0 in the log of `msiexec`, and a line of the list of applications that carries the name
and the version of the build and, when it is on the side of the machine, `WindowsInstaller = 1`; the installed
files against the list of the build; the three entries and what they start. Then **every network adapter of the
machine is switched off**, the tables of Windows are read (no adapter up, no address and no route out of the
loopback: read, never tried; if anything is left, nothing is started), the help of the launcher is asked through
`lancer.cmd`, and the suite is started once: it must answer on `127.0.0.1`, say the form `windows`, keep its state
in the account's folder and write nothing in the installation folder. The adapters are switched on again in every
case.
Before the removal, **a second standard account** (`sogneighbour`; the computer of a family) is made for that step
only, under the same rules as the first (name and folder read absent first, member of Users only, a random
password nobody reads, programs stopped by number, taken away even when the step fails). It reads the folder of
the trial and writes in one folder of its own only: it can change nothing of what the pilot starts. Under it: what the
Windows Installer answers (2 is expected), what it reads of the line of the list of applications on the side of
the machine (printed, not judged), and `msiexec /x`, which must end with 1605 and leave every installed file as
it was, the suite still installed for the pilot.
Then `msiexec /x` as the pilot: no file, no entry, no line in Windows' list (the pilot's or the machine's) may be
left, and the state must stay.
A green trial means « an installation of one account, proved by the Windows Installer and by a second account »;
it does not mean that everything below is explained.
First green run: 52519496206 (29 Dec 2026, `windows-11-arm`), and 52521732760 with the second account reading the
folder of the trial only. The second account got state 2, its `msiexec /x`
ended with 1605, the 1940 files were as before and the suite was still installed for the pilot; then the pilot
removed it, and nothing was left on his side or on the side of the machine.

**The trial of the upgrade** (job `upgrade`, a machine of its own, the same account rules; asked by the ergonomist
on 29 Dec 2026, the Windows tutorial saying « the new installer replaces the older version » without a proof).
No second version of the suite exists at a commit, so the job `msi` builds a second package FOR THIS TRIAL ONLY:
`build_windows.py stage-next` stages the same archive under the number that follows its own (`alpha.n` gives
`alpha.(n+1)`; a final version gives the next `y`), and rewrites the one file of the archive that says its version
(`version.json`), so that the two packages differ by one file. That package is named « trial-only- », goes in an
artifact of its own (« trial-only-next-number-not-a-version ») and **is no version of the suite**: nothing is ever
delivered from it. Then, as the pilot:

1. the package of the commit is installed and the suite started once (steps `install` and `start`, as in the job
   `trial`): the account has a real state;
2. step `upgrade`: the pilot writes a file of his own in the folder of what the suite keeps, and every path of that
   folder is noted (size, time, sha256); the following package is installed over the older one (`msiexec /i`,
   silent). Then must hold: **one** line of the suite in the list of the applications (the two lists on the side of
   the machine and the pilot's own), with the following version; the Windows Installer answers 5 for the following
   product and -1 for the older one; the installed files are the ones of the list of the following package; the
   three entries start the installed `lancer.cmd`; the file of the pilot says what he wrote and no path of the state
   changed;
3. same step, the reverse: the installer of the commit is started over the following version. `msiexec` must end
   with 1603 and its log must carry the sentence of the package (`cond_newer` of `installer_texts.json`, « A more
   recent version of SOG Suite is already installed for this account. Nothing is changed. »), in the language Windows
   chose for the account; the refusal is then asked in each other language of the package by its number
   (`TRANSFORMS=:1036`…) and must end the same way with the sentence of that language; everything of point 2 is
   read again and must be the same;
4. the upgraded suite is started once on the state the older one left (step `start`, with the list of the following
   package), then removed (step `remove`, the second account included).

First run: 52528654821 (29 Dec 2026, on `87c509c9bb`), green. `6.0.0-alpha.9` (for Windows 6.0.9) over
`6.0.0-alpha.8` (6.0.8): `msiexec` ended with 0, its log names the older product (`OLDERFOUND`) and removes it
(`RemoveExistingProducts`); one line of the suite, version 6.0.9; states 5 and -1; 1940 files, none missing, changed
or foreign; the three entries; the file of the pilot and the 119 paths of the state as before. The older installer:
1603, the sentence in English (the language Windows chose for the account), then in French, German and Spanish
when asked by number (printed only at that run, judged since); nothing changed. The upgraded suite answered on the
state the older one left, its console without a fault; the second account was refused its removal with 1605; the
removal left the 119 paths of the state. What this does not prove: the windows of the installer (the trial is
silent: the sentence is read in the log of `msiexec`, not on a screen), an upgrade between two real versions whose
files differ by more than one, and a Windows on an Intel or AMD machine.

**What Windows shows when the installer is opened: job « screen »** (`windows_screen.ps1`, 31 December 2026, asked
by the ergonomist: the release page names a button of Windows only if a machine showed it). On the Windows 11
image, the installer of the run is copied into the downloads folder of the account, given the mark a browser
writes on a file it took (the stream `Zone.Identifier`, zone 3; the mark is added, never removed) and opened as a
double-click opens it, by a program of its own. At three moments the job lists every window that appeared, with
the words and the buttons a screen reader gets from it, and keeps a picture of the screen (artifact
`sog-suite-windows-screen`, seven days). **It never answers a window and sends no key**; it stops the programs
it started and fails if the suite is installed at the end. It also prints the settings of Windows that decide
what is shown, and changes none. Limits, all of them: the account is the account of the machine, an
administrator; the image is GitHub's, in English; the reading is made once. It does not prove what a pilot's
Windows shows, it is never an advice to him, and no tutorial may use it to teach a way round a protection.

First played in run 53004041306 (31 December 2026, head `81e95d5a98`), green. The job has a desktop: Windows 11
Enterprise, build 26200, Arm, in English, an interactive session, a screen of 1024 x 768, the account an
administrator. Windows reads the file as `NotSigned`. Nothing about the file appeared at 8 s nor at 20 s; at
45 s one window had: **« Open File - Security Warning »**, saying « The publisher could not be verified. Are you
sure you want to run this software? », Publisher « Unknown Publisher », Type « Windows Installer Package », two
buttons, « Run » and « Cancel », a box « Always ask before opening this file », and the sentence « This file does
not have a valid digital signature that verifies its publisher. You should only run software from publishers you
trust. ». Nothing was answered; the suite was not installed. **What that reading is worth**: it is the warning
the shell gives for a marked file with no valid signature, on that machine. No window of the reputation filter
of Windows (« Windows protected your PC ») appeared in those 45 s; whether one comes on a pilot's Windows 11
Home, before this window or after its « Run », **is not known**: none of the settings read was set on the image,
the file was opened by the shell from a program and not from the file explorer, and what follows an answer was
not read. The words are the English ones. The four pictures of the screen had the same size to the byte, with
that window open at the last: the screen of the machine shows something else (a window « Microsoft account » of
the first start of Windows was there before the opening), so **the pictures of that run prove nothing; the
words do**. Since then the job also asks each new window for its own picture and prints the first signs of the
SHA-256 of every picture, so that two identical pictures are seen in the log. Played in run 53006545550 (head
`eecf6d4065`), green: the same window at 45 s, with the same words, gave its own picture (480 x 351, drawn by the
window); the four pictures of the screen have the same SHA-256, before the opening and after: the screen of that
machine does not show the window.

Three things follow the remarks on that commit: the artifact of the following package is kept one day, not seven
(it only goes from a job to another); that package says « TRIAL ONLY, not a version of the suite » in its own
summary, which the check of the build reads back; and the walk of the state never enters a link (a junction is
noted as a link, not read). Run 52531923363, green, played those three and judged the three forced languages. One
more since, from the remark on that reading: the folder of the state **itself** is tested before anything is read in
it, and the upgrade stops if it is a link (run 52535565664, green: no run has met such a link, the stop itself was
never played on a machine). The steps `start` and `remove` now list and count the state with that same walk, which
never enters a link, where they used a recursive listing that follows a junction (run 52538595289, green).

**What it does not prove, and what waits.**

- **The Python of the Windows package is not in it.** The recipe that builds it (`tools/pkg_build.py` and its
  neighbours) reads a lock file, `tools/python_package.lock`, that only the owner can make, and that is not in the
  repository; and nothing yet makes `lancer.cmd` use that Python. The farm writes no second recipe: until then the
  installer carries no Python and says so.
- **Compiled copies in the installation folder: none since 29 Dec 2026.** The folder belongs to the pilot, and the
  Python of the machine wrote `__pycache__` there at the first start, which the trial reported as a fault on
  purpose. The launcher now sends them to the cache of the account (`sog-suite\Cache\bytecode`): run 52505828721
  reads the installation folder unchanged after the help and after the start. The trial keeps the check.
- **Where Windows lists the suite: known, not explained.** Under the standard account of the trial (Windows 11,
  runs 52505828721 and 52508348205) the Windows Installer holds an installation of one account, but the line of
  the list of applications is written under `HKLM\Software\WOW6432Node\…\Uninstall` (with
  `WindowsInstaller = 1`), not in the pilot's own part of the registry. The trial says it at every run under the
  fixed words « known, not explained » and prints what the key holds. Two things are not known: **why** the line
  is on the side of the machine, and **what « Installed apps » shows to another account** of the station (no
  program of the trial reads that screen). What is read: another standard account can read the whole line with
  `reg.exe` (run 52519496206), and cannot remove the suite. Nothing is written about what another account sees on
  its screen, in a tutorial or elsewhere, until it is read. No fix of the package is written.
  **Read, not played** (29 Dec 2026, on the owner's word for that one site: fourteen pages of Microsoft's
  documentation of Windows Installer, learn.microsoft.com; a reading proves nothing a run has not shown, and the
  words « known, not explained » of the trial change only when a run shows it):
  - *why on the side of the machine*: **not found**. « Windows Installer Properties for the Uninstall Registry
    Key » names one place for that key, under `HKEY_LOCAL_MACHINE`, without saying for which kind of
    installation; « Installation Context » and « Single Package Authoring » say what an installation for one
    account sends to the registry of that account (the entries of the package's own tables), and do not name
    that key; « RegisterProduct Action » and « PublishProduct Action » name no place. No page read says that an
    installation for one account writes this line on the side of the machine, nor that it is expected, and none
    names `WOW6432Node`;
  - *what another account is shown*: « Configuring Add/Remove Programs with Windows Installer » and
    « Installation Context » say that an application installed for one account appears in Add/Remove Programs
    for that account only, and not for the other accounts. That is the list of the Control Panel; the screen
    « Installed apps » of Windows 11 is named by no page read, and whether another account can remove the
    product is not said. It does not explain the line the trial reads on the side of the machine;
  - *leaving `InstallSource` out*: **not found**. The first page above is the only one that names the value,
    and gives it as the `SourceDir` property, « the directory that contains the installation package » by
    default (« SourceDir property »). « Property Reference », « SOURCELIST property » and « Source Resiliency »
    describe adding sources, never leaving that one out or empty; the `ARP…` properties read
    (« ARPINSTALLLOCATION property », « ARPSYSTEMCOMPONENT property ») change another value or what the list
    displays.
- **The folder the `.msi` was opened from can be read by every account of the station.** Windows Installer itself
  writes it in that line (`InstallSource`); at a pilot's, that is his folder of downloads, the name of his account
  included. A fact of Windows Installer, not of the package (which writes no registry value); no public property
  of a package is known to us to leave it out, and none was found on the pages read (above). The tutorial has to
  say it.
- **A shortcut is read by the account it belongs to.** Its target is kept as a file of the account's folder of
  local applications; read by another account, Windows answers with the path in that other account's folder. The
  trial therefore reads the three entries as the pilot.
- The package is built on a Windows Server (`windows-2025`) and tried on the image `windows-11-arm`: Windows 11,
  the Windows of a pilot, on an **Arm** machine (the only Windows 11 image of GitHub). A Windows Server forbids
  Windows Installer to a standard account: under the account of the trial, `msiexec` ended with 1625 there (run
  52503078324). No policy of a machine is ever changed to pass; a 1625 is said as it is and proves nothing. A
  Windows 11 on an Intel or AMD machine is not tried.
  The environment of the pilot's programs is built by the trial, not by a session opened at a screen.
- No sentence of the installer names a menu of Windows that no run read: the last window said « Settings of
  Windows, Apps »; it now says that Windows keeps the suite in its list of applications under its name, which is
  what the trial reads (the line of the registry). Where a pilot finds that list on his screen is not written.
- The windows of the installer are never clicked (the trial is silent), and the choice of the language by Windows
  is not proved (the job `upgrade` reads the sentence of a refusal in each language asked by its number: that
  proves the texts the package carries, not which one Windows picks for a pilot). The package is not signed: Windows says « unknown publisher » to a pilot who opens it.
  The name it carries as its manufacturer, « ASR – Aeronautics Software Resources », is what the list of the
  applications shows in its column of publishers; it proves nothing, and « built by the build farm of the
  project, not signed » stays in the comments of that line. Nothing else follows that name: neither the code
  Windows knows an older version by, nor the installation folder. The trial compares the publisher of the line
  with the name the build wrote, sign for sign, in the registry itself (the build hands the name in its list of
  files): `reg.exe`, asked by the second account, printed the dash of the name as a plain hyphen (run
  52523578943), which is the code page of a console and not what Windows keeps. First compared on a machine in
  run 52525455811: « the publisher on that line is the name the build wrote, sign for sign (36 signs): True ».
- Switching the adapters off cuts the machine from GitHub for the time of the start; a run that loses its machine
  there fails without a verdict.

## 14. The installed suite: macOS installer (`.pkg`)

`.github/workflows/packages_macos.yml` builds `sog-suite-<version>-macos.pkg` from the commit and leaves it as a
workflow artifact for 7 days. A trial: nothing is published or given to anyone. The package is **not signed and not
notarised**, and **nothing in the farm removes, reads or works around the quarantine of macOS**.

**What it is.** A package built by `desktop/installed/build_macos.py` with `pkgbuild` and `productbuild`, the
tools macOS itself carries: **no tool is installed or downloaded**. It has **no script**: no preinstall, no
postinstall, no script of its own pages.

- **Where**: `/Applications/SOG Suite`, owned by root (the installer asks an administrator's password, as for any
  package). The folder `suite` is the delivery archive, entry for entry, and the marker `installed.txt` with the
  word `macos`. No data, no secret, **no Python**, and **no compiled module** (the Linux packages and the Windows
  installer lay one; on macOS the route engine stays in Python: section 11).
- **Three applications** beside it (SOG Pilot, SOG Company, SOG Maintenance; the Finder shows their French, German
  or Spanish name). Each one is a folder written by the build: a description and two scripts of two lines. Opening
  it opens a window of Terminal that runs `lancer.command` of the folder `suite` with the page of that entry;
  closing the window stops the suite.
- **It guides the pilot**, in four languages: a first page (what is installed, where the suite keeps its state,
  that the package is not signed and what macOS will ask), a page « Python » (python.org's own installer, or
  Homebrew for who has it; the launcher asks before it installs anything), a last page (the three applications,
  how to remove).
- **What the suite keeps** is in the pilot's own account (`~/Library/Application Support/sog-suite`, its cache in
  `~/Library/Caches/sog-suite`), written by the launcher, never by the installer.
- **Removing** is the pilot's gesture, in two parts, and the last page tells both (the ergonomist's decision,
  30 Dec 2026: the trial played the second one and the page did not say it): the folder `SOG Suite` to the Trash,
  then, for the receipt macOS keeps of the package, `sudo pkgutil --forget org.sogvirtual.sog-suite` in Terminal.
  macOS has no removal for a package, and a package without a script cannot offer a button: that line in a
  Terminal is the one place where an installer of the suite asks a pilot for a console. A pilot who skips it keeps
  the receipt; what a receipt left behind does to a later installation is **not tried**.
  **Open point** (the ergonomist, 30 Dec 2026): that line is kept for now, because it is what the trial played
  and the package is given to no one, but it is not delivered to a pilot as it is. Before any delivery for macOS
  the trial installs the package again over a receipt left in place; if that passes, the command leaves the page,
  which then says only that macOS keeps a receipt of the installation, without effect. Not written, not played.
- **No sentence of the installer names a menu of macOS.** The first page said that macOS « asks you to allow it
  yourself in System Settings (Privacy & Security) »: written from memory, read on no screen, taken away. It now
  says only that the installer is not signed. What macOS shows a pilot who opens the file is not written anywhere
  in the package.

**The check of the build** (`build_macos.py check`, job `pkg`): the built package is expanded with `pkgutil`; it
must hold the description, the pages and one part, with no folder of scripts and no word of a script in either
description; the pages must be the ones the build writes; every unpacked file is compared, byte for byte, with the
staged one, with its right to run; every path is owned by root.

**The Python of the jobs**, for their own scripts, is the one the image of the Mac carries, as in section 13: no
action sets one up. `image_python.sh` looks for `python3.12`, `python3.11`, `python3.14`, `python3.13` and `python3`,
in the launcher's order, says each one found, takes the first at 3.11 or newer and fails, before anything is built
or installed, when there is none.

**The trial** (`desktop/installed/macos_trial.sh`, job `trial`, on a Mac of the run): `installer -pkg`; what macOS
registered; the installed files against the list of the build; nothing an account other than root can write; the
three applications and what they start. Then an **ordinary account** is made for the trial, with an empty folder
of its own; **every network service of the machine is switched off** and its tables are read (no IPv4 address and
no IPv4 route out of the loopback, no IPv6 address but link-local ones: read, never tried; if anything is left,
nothing is started); the help of the launcher is asked through `lancer.command`, and the suite is started once by
that account: it must answer on `127.0.0.1`, say the form `macos`, and write nothing in the account out of its
two folders, nothing in `/Applications/SOG Suite`. The services are switched on again in every case. Then the
folder is taken away and the state must stay.

**What it does not prove.**

- **Gatekeeper.** The file a pilot takes with a browser carries the quarantine of macOS; the one the trial installs
  comes from the run and carries none. What macOS says to that pilot, and that the three applications open after
  it, is **not proved by any job**; it needs a Mac and a hand.
- The applications are never opened (no window of Terminal on a machine of the farm): the trial starts what the
  entry « SOG Pilot » starts. The pages of the installer are never shown.
- The removal is played with `sudo rm -rf` on the folder, not with the Trash of the Finder; then the trial reads
  that macOS still knows the package, runs the line of the last page, and reads that it no longer does. Played
  on 30 Dec 2026, run 52731220980, green: « the folder taken away, macOS still keeps the receipt of the package
  org.sogvirtual.sog-suite », then `Forgot package 'org.sogvirtual.sog-suite' on '/'.` and « macOS knows no such
  package any more »; the 129 paths of the state of the account stay. The folder is root's (checked at the
  installation): that an administrator is needed is a fact of the run; the window in which macOS asks for the
  password is read by no job.
- The Python of the trial is the one the image of the machine carries, given by a `PATH` written in the script
  (the folders of Homebrew and of python.org). This document said « Homebrew's »: that was a guess. Run
  52583188860 shows the launcher taking `python3.12` (3.12.10) at `/usr/local/bin`, and the bytecode it writes
  names its standard library under `/Library/Frameworks/Python.framework/Versions/3.12`. Which tool put it there
  is not read by the trial; a Mac with one Python only, whichever, is not tried.
- When the launcher does not answer in 60 s, the trial prints where its program stands before stopping it (its
  listening sockets, and the top of its threads as `sample` reads them for two seconds), then waits one more
  minute to tell a slow start from one that never ends. Nothing of that changes the verdict. First seen on
  29 Dec 2026 (run 52503078364, Intel, network off): the console stops after the line of the aircraft base, before
  « Suite servie sur ». The cause was in the launcher (the standard HTTP server of Python asks the name of the
  machine when it binds) and its fix is on `v3` (`f933c4faff`). **First green trial: run 52583188860**, 29 Dec
  2026, on the base `31f9b1c7d4` that carries the fix, same image, network off and read: the launcher answers
  less than two seconds after it is started (its console writes « Suite servie sur » within the second), says the
  form `macos` and the script `lancer.command`, writes nothing out of its two folders, and the installation is
  the listed files, byte for byte. The 60 s were never lengthened. One run on one image: a slow start on another
  Mac would still be printed as above.
- The network read is weaker than on Linux: macOS keeps inner interfaces with link-local IPv6 addresses and their
  routes, which are printed and not judged. And switching the services off cuts the machine from GitHub for the
  time of the start; a run that loses its machine there fails without a verdict.
- One system: the image `macos-15-intel` of GitHub, an **Intel** machine (x86_64; the run prints the version,
  `sw_vers`, and the trial the architecture, `uname -m`). It was `macos-15`, then `macos-26`, both Apple silicon:
  on 29 Dec 2026 GitHub gave no such machine to three jobs out of six (its own notice: capacity of the macOS arm64
  runners). The package holds no compiled code, so the image changes nothing in it. An Apple silicon Mac is not
  tried: the package was built twice on one, never installed on one.

## 15. The optional libraries on an installed suite

The suite reads PDF charts with a few Python libraries it does not carry. A pilot installs them himself with the
script of the suite (`installer_bibliotheques.sh`, `.command`, `.cmd`; `tools/install_libs.py`): pip, prebuilt
wheels only, from PyPI. On an installed suite the question is where they go: the installation folder belongs to
the package (root's on Linux, checked byte for byte by every trial here) and must not receive them.

**Status: played once, green** (30 Dec 2026, on `f761236127`, base `ce99b14ac6` of `v3`): Linux run
52737982309, Windows 52737982395, macOS 52737982291. One run on one image of each system; what it read is
written below as a fact of that run.

**What the trial needs of the launcher, on `v3` since 30 Dec 2026.** Two commits of the owner of the launcher:
`e63400a770` (the folder of the launcher is computed in `tools/state_home.py`) then `1f048cb954` (on an
installed suite, the folder of the libraries is in the state of the account,
`<state>/launcher/pylibs/py<number>`). This branch takes them with its base (`ce99b14ac6`) and carries nothing of
its own under `tools/`; their owner says, from reading, that the two are the whole fix. Before them the question
below failed on a Python that is managed by another tool: the folder announced was in the installed suite.

**Asked on every form** (`desktop/installed/libs_asked.py`, one file for the four systems; the steps are in
`rpm_trial.sh`, `macos_trial.sh`, `windows_trial.ps1`). The script of the installed suite is started by the pilot
with `--dry-run --lang en`: it prints its Python and the pip command, and runs nothing; the network is cut. The
run then prints, and judges:

- the Python the suite takes, and three facts that Python says of itself **as the pilot**: whether it is marked
  « managed by another tool » (a file `EXTERNALLY-MANAGED` next to its standard library, PEP 668: what the script
  itself reads), whether it has pip (`-P -m pip --version`), and its folder of libraries for the account;
- the command: `-m pip install` of that same Python, `--only-binary :all:`, `--index-url https://pypi.org/simple`;
- where the libraries would go. With a managed Python: `--target`, exactly `<state>/launcher/pylibs/py<number>`.
  Otherwise: `--user`, and that folder of the account must be out of the installation folder; the run then says
  « the `--target` case is NOT played on this system »;
- that asking changed nothing: the installation folder is compared again (Windows and macOS: against the list of
  the build; Linux: no path of `/opt/sog-suite` is newer than the question, and in the job `deb` the digests of
  step 6 below).

Which system is which is **read by the run**, not supposed. Read on 30 Dec 2026:

| system of the run | Python the script takes | mark | pip | where the libraries would go |
|---|---|---|---|---|
| Ubuntu 24.04 (`deb`) | `/usr/bin/python3.12`, 3.12.3 | yes | present | `--target`, `~/.local/share/sog-suite/launcher/pylibs/py312` |
| Fedora 44 (`rpm`) | `/usr/bin/python3.14`, 3.14.11 | no | **ABSENT** | `--user`, `~/.local/lib/python3.14/site-packages` |
| Windows 11 Arm | the `python.exe` of `py -3`, 3.15.3 | no | present | `--user`, the account's `AppData\Roaming\Python` |
| macOS 15 Intel | `/usr/local/bin/python3.12`, 3.12.10 | no | present | `--user`, `~/Library/Python/3.12` |

So **Ubuntu is the only system of the farm that plays `--target`**; the three others say « the `--target` case
is NOT played on this system ». On each, asking changed nothing in the installation folder. On Fedora the
package of that run did not bring pip: a fault of the package, not a line for a tutorial (the ergonomist, on the
owner's word). Both packages now recommend `python3-pip` (§ 12), and each trial starts from a system without pip
and fails unless the installation brought it: played in run 52741490530, green, and the question on Fedora now
says « pip for that Python: present ». On Windows the image gives 3.15.3 to
`py -3`, above the range the suite names: the launcher says so on its console and starts, and the script does
not offer the OCR group there; that is the behaviour the administrator's manual describes.

**Installed for good in the job `deb` only** (Ubuntu 24.04, the one system known to play `--target`). Decided by
the ergonomist on 29 Dec 2026, on the owner's word of the same day (« the farm has a free hand on the servers of
GitHub »: what a job of the farm contacts from a machine of GitHub is decided between the farm, the security
review and him; the launcher itself still never contacts a site from there). The step:

1. lists the installed suite: every path, the sha256 of every file;
2. sets **a guard before pip runs**: `pypi.org` and `files.pythonhosted.org` (the closed table
   `tools/net_hosts.py` › `PYTHON_LIBS`) are each resolved once and written in `/etc/hosts`; the account of the
   pilot may open port 443 of those **two addresses** and no other address or port (no IPv6: `iptables` and
   `ip6tables`, rules by owner). Two addresses, not two names: they belong to a shared delivery network, and
   another site served from the same address would pass on port 443 (remark of the security review). The guard is
   proved first: the pilot asks port 80 of the first address and must be refused, and the counter of refusals
   must move. In the run: `pypi.org` at 151.101.64.223, `files.pythonhosted.org` at 151.101.0.223; one packet
   refused by the proof, none while the script ran;
3. runs the script as the pilot, with the network of the machine for this step alone: the question first, then
   for good, « y » to the PDF group and « n » to what follows (the OCR group);
4. judges: the new paths are in the folder announced (`--target`) and nothing is written in the home of the
   pilot out of the state of the account, but the cache pip keeps for the account (`~/.cache/pip`, counted and
   told); the folder holds the five libraries of the group (`pypdf`, `pdfplumber`, `Pillow`, `pdfminer.six`,
   `pypdfium2`) and, of anything else, only what they are known to bring (`charset-normalizer`, `cryptography`,
   `cffi`, `pycparser`: written from memory, and exactly what pip brought in the run; a name out of that list
   fails the step, so a new dependency of one of the five turns the job red until it is read and added); the
   reader of the launcher (`tools/pdf_guard.py`, run from the installed suite) says the group ready;
5. reads the guard again: one packet refused to the account while the script ran fails the step;
6. compares the installed suite with its list of step 1, and asks `dpkg --verify`: byte for byte, or the step
   fails;
7. starts the suite once more **in an empty network** and asks the running launcher what its page asks (the
   read-only verb `pdf/status`, `POST /__setup/regen/job` with `answer: true`, then by the number of the question
   when the answer is not in the request). Judged: the group `pdf` says `ready: true`. That is the line by which
   the launcher says it finds the libraries.

**Limits.**

- One system installs for good; the three others only say where they would install.
- The libraries are installed on the suite as the trial of the upgrade left it: the package under the following
  number (the same files but `version.json`).
- The guard pins one address a name; a site that answers from another address during the step is refused, and the
  step fails without a verdict on the libraries. Names are read in `/etc/hosts`; a question to the resolver of
  the machine that would not leave as a packet of the pilot's account is not seen by the rules, and is not tried
  (no packet of his was refused in the run).
- The OCR group is refused, never installed.
- **Open point: `--user` is never played for good.** It is to be played on Fedora (a Python without the mark)
  once a run has shown pip brought by the package: the same guard, the same verdicts, the folder of the account
  in place of the state.
- Nothing is kept: the libraries are in the home of an account of the machine of the run, which GitHub destroys.

## 16. The builds of the installers, as workflows another workflow calls

**Status: written and first run on 31 December 2026, as TRIALS (`trial` set, on a branch, head `7fa874144b`):
`packages_linux.yml` run 52932595892, green, ten jobs; `packages_macos.yml` run 52932595877, green;
`packages_windows.yml` run 52932595953, the installer built and its trials played, red by the one job of the fault
of section 11 (bytecode left in the installation folder), which is a trial and not the build. Not proved: the path
without `trial` (a tag, the reference of the run), which no run can take before the release workflow is written
on these files.** Decided by the ergonomist the same day, with the author of the release workflow: the run of a version has four
floors, **modules → archive (once) → installers → page**. The farm gives the first and the third as workflows that
are *called* (`workflow_call`), each with a written interface; the release workflow (`release.yml`, whose only
writer is not the farm) makes the archive and the page. The farm's own trials call the same workflows, so what a
version would run is what a push of the farm has run.

| Called workflow | Inputs | Takes from its run | Leaves (kept one day) |
| --- | --- | --- | --- |
| `farm_route_core.yml` | `system`, `tag`, `trial` | nothing | `route-core-<system>`: the module, `manifest.json`, `THIRD_PARTY_LICENSES.txt`, flat |
| `farm_installer_windows.yml` | `version`, `tag`, `trial`, `trial_files` | `delivery-archive`, `route-core-windows-x86_64` | `installer-windows`: `sog-suite-<version>-windows.msi` |
| `farm_installer_linux.yml` | `version`, `tag`, `trial`, `trial_files` | `delivery-archive`, `route-core-linux-x86_64` | `installer-linux-deb`: `sog-suite_<version>_amd64.deb`; `installer-linux-rpm`: `sog-suite-<version>-1.x86_64.rpm` |
| `farm_installer_macos.yml` | `version`, `tag`, `trial`, `trial_files` | `delivery-archive` | `installer-macos`: `sog-suite-<version>-macos.pkg`, no compiled module |

In every name `<version>` is the version asked, written as asked (`6.0.0-alpha.8`), and each build checks the
file it leaves has exactly that name. The two Linux packages declare `6.0.0~alpha.8` **inside** (the `~` orders a
pre-release before its version for `apt` and `dnf`), and until 31 December 2026 their files carried that `~`
too (run 52927328238: `sog-suite_6.0.0~alpha.8_amd64.deb`). The name of the file is now written once, by the
builder, without it: a `~` is not kept everywhere a file is published or downloaded (from memory, not tried:
the page of a version on GitHub rewrites it), and a file renamed after its build is a name nobody checked. A
package manager reads the version in the package, never in the name of its file; the commands of the tutorials
name the file by a pattern (`sog-suite_*.deb`, `sog-suite-*.rpm`) and do not change. One file in each artifact
of an installer; the build fails otherwise.

**What an input is.** A word to **compare**, never a path, a name of a file or an argument of a tool. `system` is
one of two words. `version` has the shape `x.y.z` or `x.y.z-alpha.n` (`beta`, `rc`). Without `trial`, `tag` must be
`v` and that version, and must be the reference the run runs on (`GITHUB_REF_TYPE` is `tag`, `GITHUB_REF_NAME` is
that tag): a called workflow builds the tag of its run and no other. With `trial`, `tag` must be empty and the run
must be on a branch. The first step of each workflow judges that before anything is fetched. What is built is always
the commit of the run. A word is judged **whole**: the first writing of these steps judged it line by line (a
`grep`), so a value holding a second line passed if one of its lines had the shape; found on 31 December 2026 by
playing the four first steps on a workstation with such values, before any run of a version, and rewritten (64
plays: every refusal refuses, the three right forms pass).

**No archive is made in a build of an installer.** The artifact `delivery-archive` of the run must hold exactly one
`xplane-web-suite-<version>.zip` and its `.sha256`; anything else in it is told and never read.
`desktop/installed/delivered.py` judges it before a builder opens it: its SHA-256, computed there, against its
`.sha256`; one top folder of its own name; a `version.json` that says `<version>-g<commit>`; that version the one
asked; that commit the commit of the run. Then the builder judges the module as before
(`desktop/installed/shipped_module.py`, section 11): the SHA-256 of the module it lays, computed there, against
`version.json` of the archive and against the manifest. A build therefore fails, and leaves nothing, on an archive
or a module of another run, another commit or another version.

**The builds try nothing.** They build and read the installer again. Every installation, start, upgrade and
container is a job of the farm's own workflows (`packages_linux.yml`, `packages_windows.yml`,
`packages_macos.yml`), outside the called path: a machine of a trial that GitHub does not give never holds a
version. Two things only the farm's own trials need stay in the called files behind a second word, `trial_files`
(refused without `trial`), and are skipped in the run of a version and in the trial of the whole form, whose last
job accepts no other artifact than those of a version: the list of the files the installer puts with their sums (`sog-suite-linux-packages`,
`sog-suite-windows-installer`, `sog-suite-macos-installer`, kept seven days) and the same suite under the following
number for the trial of the upgrade (`trial-only-next-number-not-a-version`, one day). The `.deb` installed on the
image it was built on is now a job of its own (« here »).

**The archive of a trial: `farm_trial_archive.yml`.** Called by the three workflows of the farm and never by the
run of a version; it refuses a tag. It makes the delivery archive once per run, on Linux, as the run of a version
would: `tools/publish_dist.py` with `--route-core` for the two systems, the SHA-256 of each module computed on the
bytes of the run. So each trial builds both modules, the macOS one included, whose installer lays none: its archive
is then the one a version would have. Git LFS: the images come from `farm_lfs.yml` in the same run (section 3), and
**`farm_lfs.yml` is not in the called path**: an installer built from the archive reads no image.

**What the called workflows ask of the network.** GitHub itself (the checkout, the actions, the artifacts). The
module also asks the site of the Rust toolchain and the registry of crates (section 11). The three installers ask
nothing else: no Python is installed (the one of the image, `image_python.sh`), and `makecab` and the Windows
Installer, `pkgbuild` and `productbuild`, `dpkg-deb` and `rpmbuild` are in the images. If an image drops `rpmbuild`,
the Linux build **fails**; it is not fetched.

**Pinned actions.** The called workflows use the commits the release workflow runs: `actions/checkout` v4.4.0
(`11d5960a…`), `actions/setup-python` v7.1.0 (`6d4fd22b…`, the module only), `actions/upload-artifact` v7.0.2,
`actions/download-artifact` v8.0.2. Until 1 January 2027 `setup-python` was v5.6.0 (`a26af69b…`), and 6.0.0-beta.1
was built with it. Both v4.4.0 and v5.6.0 were written for Node.js 20; GitHub ran them under Node.js 24 and said so
on each job that used them (« Node.js 20 is deprecated… being forced to run on Node.js 24 »). The release workflow
moved `setup-python` first (its owner's commit), then, in one commit, the called workflow of the module, the job
« release form » of `route_core.yml`, the copy and the generated trial: v7.1.0 is the commit the job « module » of
`route_core.yml` already ran on the three systems, without that warning. **`checkout` stays at v4.4.0, on purpose**
(the ergonomist, 1 January 2027): it is the only form a real tag has proved with `lfs: true`, and a run of a
version that fails leaves a tag that is not moved. The called workflows keep the same commit as the release
workflow, so their jobs still carry the warning for that one action. What moving it would change under the hood,
read in the logs of the farm's own jobs, which run v7.0.1: v4.4.0 writes the token of the checkout in `.git/config`
for the time of the step; v7.0.1 writes it in a file of its own under the runner's temporary folder, named by four
`includeIf` entries of `.git/config`, and removes both at the end of the step when `persist-credentials: false` is
asked, as everywhere in the farm. Also left under the warning: `actions/cache/restore` v4.3.0 in `farm_lfs.yml`,
which reads the cache `pages.yml` writes with the same version.

**What the first runs showed** (version 6.0.0-alpha.8). One archive per run, made on Linux, 52.7 MB, its
`version.json` naming the two modules of that run; each build judged it (`delivered.py`: its sum, its version, the
commit of the run) and left one file under the name asked: `sog-suite_6.0.0-alpha.8_amd64.deb`, 46 784 496 bytes;
`sog-suite-6.0.0-alpha.8-1.x86_64.rpm`, 52 197 782; `sog-suite-6.0.0-alpha.8-windows.msi`, 48 324 608, built on
Windows from the archive made on Linux; `sog-suite-6.0.0-alpha.8-macos.pkg`, 51 903 920. The archive script also
leaves a list of its files beside the archive (`.zip.files.txt`): told, not read. The trials then ran on these
files as before, the launcher's line of the compiled module read again on Ubuntu, Fedora and the x86_64 Windows.
The three runs each built their own modules and archive: the Linux module had the same bytes in the three, the
Windows module three different ones, so three different archives.

**Limits.** The whole form (the four floors in one run, with the page job reading every artifact again) is tried
by `release_trial.yml` (section 11), written from the release workflow of its owner, on a branch, without a tag or
a page: **run 52935915651, 31 December 2026, head `9e7fe0f0c2`, green**, on the release workflow of git blob
`23bfeaa883`. The copy has since followed its owner's file (blob `29d2c924ea`: the macOS lines of the page text,
two more refusals of the last control); the closed list of `form.py` held without a change, and that copy ran in
turn: **run 52937965459, head `9481df4437`, green**, the same ten jobs (one skipped). The page text of that head is still the
older one (no macOS line, no installer named). The copy then followed one more change of its owner (blob
`480f37770b`: one sentence less in the text under « Integrity »), `form.py` again unchanged. **The whole stack then
ran together: run 52956248724, 31 December 2026, head `5bba7699d2` on the frozen head of noon, green**, the same
ten jobs (the macOS call skipped), with the release workflow itself at that blob in the same tree (the copy and the file are one blob)
and the new text of the page: the control kept the three names of installers above « Integrity », removed the four
macOS lines (switch off), found no `-macos.pkg`, and listed twelve files. One thing of that text is the trial's
own: its links name the trial word `v6.0.0-alpha.8`, an older tag, where a version names its own. The frozen head
moved once more that day (`b2c1b35820`: two corrections and the help bundle, nothing of the farm), and the same
seventeen commits ran again on it, head `6137fe94dd`: run 52959803784, green, the same ten jobs and the same
twelve files; beside it `packages_linux.yml` run 52959803826, `packages_windows.yml` run 52959804017 and
`packages_macos.yml` run 52959803822, green.
What the first run showed, and the second again:
the generated file is what `form.py` writes (job « same »); the called module workflow runs as a matrix of two;
the archive job passed its two controls on an archive made once (52 726 610 bytes); the Windows and Linux builds,
called with no tag and no extra file, left one file each under the name asked; the macOS call, switched off, was
skipped, and the last job STARTED all the same (its condition written result by result holds); `gh run download`
without a name gave one folder per artifact name, eight of them (the seven of a version and the images carried
by the farm, moved out before the control); the last control accepted the seven, computed every sum again and
listed the twelve files a page would be given. Nothing was created. Even green, it leaves unproved what
only a tag gives: the comparison of the tag with the reference of the run in the four called workflows (played on
a workstation only), the checkout with its Git LFS images, the creation of the page and the names GitHub keeps for
its files, and what a run started again in the day downloads. A called workflow reads the files of the commit of the run: the tag decides which
builders build it.

**On the published v3** (`dd63c0c595`, 31 December 2026), the whole stack with the window module of section 12, head
`55355fe678`: `release_trial.yml` run 52971448209, green, the same ten jobs and the same twelve files, the `.deb` and
the `.rpm` of the release form carrying the new recommendation; beside it `packages_linux.yml` run 52971448299,
`packages_windows.yml` run 52971448239 and `packages_macos.yml` run 52971448192, green.

**Asking for a trial of a head github.com already holds: `.github/farm/trial_head.txt`** (31 December 2026). The
workflows of the farm start on a branch of its family when a file of their lists changes. A branch name laid on
a commit the repository already holds brings no new commit, so no file changes and **nothing starts**: seen that
day, the frozen head `711d55e67c`, already public under another branch, pushed as it was under
`claude/ferme-builds-v3-711d`, started no run (the three pushes before it all carried new commits). No run is
started by hand. So the farm keeps one file whose only line is the full SHA of the head a trial is asked for,
listed in the paths of `packages_linux.yml`, `packages_windows.yml`, `packages_macos.yml` and of the trial of the
release form (by `form.py`): a commit that changes that line and nothing else, pushed on a branch of the family,
starts the four on that tree. The first job of the trial of the release form reads it: a commit that changes only
that file must lie on the head it names, or the job fails; it then says which tree the run tries. **The limit, to
be said with any result**: the tree tried is the head PLUS that one line, under a commit of its own. The file is
outside the delivery archive (`.github/` is not on its list), so the archive and the installers hold the same
files; but the commit they name (the file `version.json`, the number of a trial package) is the commit of the
request, not the head. `site.yml`, which is not the farm's, is not started by it.

**The trial word is now `v6.0.0-beta.1`** (31 December 2026). Every trial so far ran under `v6.0.0-alpha.8`, and
every version built so far was an « alpha »: the builders read « beta » and « rc » (the third number of the
`.msi`, which carries the pre-release for Windows: alpha `n`, beta `1000 + n`, rc `2000 + n`; the `~beta.1` the
two Linux packages declare inside; the names of the files), but no run had ever asked them for one. The next
version is the first « beta », so the trial of the release form is written again under that word (`form.py`
unchanged, the word is its argument): the archive, the three installers and the names the last job counts are
then the ones a tag `v6.0.0-beta.1` would ask for. The three `packages_*.yml` keep the version the archive script
gives when none is asked. It stays a word: no tag of that name exists, and the links of the page text name it
before it does.

**First run under that word, and the first request of one line: run 53038431546** (31 December 2026, head
`60cd52dbc9`: the head `faaf551bb6` of the branch `essai`, the word, the line), **red, and rightly**. The first job
said « this run tries the tree of a3ebe34072…, plus the one line that asks for it »: the request file works on
GitHub. The archive job made `xplane-web-suite-6.0.0-beta.1.zip` (2 087 entries), then its second control
refused it, « not-in-tag-list (34) »: the archive script of that head delivers the images a design's style
sheet names, by a rule (`design_images`), and the control of `release.yml` still computed the expected list
without that rule. A tag on that head would have failed the same way. The four jobs after it were skipped, so
**no installer was built under « beta » in that run**: only the archive and the two module files carried the
word. Beside it, on the same head, `packages_linux.yml` run 53038431478, `packages_windows.yml` run 53038431541
and `packages_macos.yml` run 53038431532, green (their archive is made by the script alone, with those images).
The owner of `release.yml` corrected the control (`787599a90d`, blob `94324faafa`: the expected list is the one
the script delivers, the images of the designs included, each still compared with the tag); the copy follows it,
`form.py` unchanged, its closed list found as before.

**Run 53041563382 at that blob, green** (31 December 2026, head `381f471e0b`: the head `342e70956c` of `essai`,
the correction of the control, the copy, the line of the request), ten jobs, the macOS call skipped. The second
control accepted the archive, `xplane-web-suite-6.0.0-beta.1.zip`, 54 168 080 bytes, 2 087 entries (the 34 it
refused before are now compared with the tag like the rest). **The three installers were built under « beta »
for the first time**: `sog-suite-6.0.0-beta.1-windows.msi`, 49 709 056 bytes, the version Windows compares
6.0.1001 (alpha.8 gave 6.0.8); `sog-suite_6.0.0-beta.1_amd64.deb`, 48 377 300 bytes, and
`sog-suite-6.0.0-beta.1-1.x86_64.rpm`, 53 632 903 bytes, both declaring `6.0.0~beta.1` inside. The last job
listed twelve files, and the links of its text name `v6.0.0-beta.1`. Beside it, green: `packages_linux.yml` run
53041563373, `packages_windows.yml` run 53041563401, `packages_macos.yml` run 53041563395. **What that does not
show**: under « beta » the installers are built and read again, not installed nor started (the installation, the
start, the upgrade and the removal are played by the three other runs, under the version the archive script
gives alone, alpha.8); the upgrade of an installed alpha.8 to beta.1 is not played; and what only a tag gives
stays as written above.
