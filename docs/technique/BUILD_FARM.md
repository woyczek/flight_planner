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
LFS objects come with them (and only those, from the cache: section 3), with the same line endings on every system. `stage` refuses a carried
file that the checkout does not have. The `?v=` stamps of a shell can differ from those of the Pages site (a stamp
covers files the runner does not hold); they only matter to an HTTP cache, which a shell does not have.

The farm reads four files it does not own and never changes: `tools/build_pages.py`, `tools/version_stamps.py`,
`tools/csp_policy.py` and `tools/publish_dist.py` (`listed`, `forbidden`, `trimmed`, `named_tools`, `check_package`).

## 3. Git LFS: a cache, and a download only when it is asked

The images of the suite are Git LFS files, and LFS downloads are metered (the monthly quota was exhausted on
23 December 2026). A whole checkout with `lfs: true` is 902 files and 141 MB; a shell carries 503 of them, 33 MB
(476 distinct objects, 31 MB: some images are the same file at two paths). So:

- **No workflow downloads LFS objects by itself.** The checkout takes none (`lfs` is off). The job computes a key
  (`stage_web.py lfs-key`: a hash of the pointers of the carried files, the same on the three systems) and restores
  `.git/lfs/objects` from the Actions cache under that key.
- **Warm cache**: the carried files are checked out from it, and Git LFS is given an address that answers nothing, so
  not one byte can be downloaded; an object the cache lacks fails the checkout. Cost of a run: 0 MB of LFS.
- **Cold cache** (first run, a carried image changed, or the cache was evicted after 7 days without use): the job
  **fails** and says so, unless it was started by hand with the box `lfs_download` ticked. Then it downloads the objects
  of the carried files only (33 MB today), checks them, and saves the cache for every later run of the three workflows
  on that branch. A push never downloads. Start **one** job that way (Android is the cheapest), then the others.
- **Never a package with pointers, never an object taken on trust.** `stage_web.py check-pointers` runs after the
  checkout and fails if a carried file is still a pointer (cold cache, exhausted quota), or if a carried Git LFS file
  is not the file its pointer names: each is hashed against the `oid sha256:` read from git, because Git LFS does not
  hash an object it finds in its local store. The site builder, the delivery control, and the checks of the staged
  folder, of the APK and of the iOS app refuse a pointer too.
- **A cache belongs to a branch.** GitHub gives a run the caches of its own branch and of the default branch
  (`develop`), no other: the cache warmed on the farm's branch is cold on `v3`. A branch that takes the workflows needs
  its own first run with `lfs_download`, once — started **from that branch**: a cache is saved under the branch the
  run was started from, and the three workflows read no other.

```sh
gh workflow run android.yml --ref <branch> -f lfs_download=true    # once, when the cache is cold and the quota allows
```

The cache of the farm's branch was first warmed on 23 December 2026 **without a download**, the quota being exhausted:
a one-off job, since removed (commits `865d2c8c17` to `ec37f9d497`), took the objects from the iOS application built
that morning by run 51352538462, and let a file into the cache only if its sha256 and its size were those of its
pointer read from git. That is a recipe for a cold cache and an empty quota, not a part of the farm.

## 4. Running a build

From the Actions tab: choose the workflow, "Run workflow", choose the branch. Or with the GitHub CLI:

```sh
gh workflow run android.yml --ref <branch>
gh workflow run ios.yml --ref <branch>
gh workflow run desktop.yml --ref <branch>     # three jobs: windows, linux, macos
gh run list --workflow desktop.yml --limit 3
gh run download <run-id> --name sog-pilote-desktop-linux
```

A run needs a warm Git LFS cache (section 3). The workflows also run on a push to the farm's own branch when the push
touches a shell; a commit message holding `[skip ci]` starts none. They never run on `v3`,
`essai`, `develop` or a tag: an integration train does not start a macOS runner.

A macOS job (iOS, desktop macOS) can wait for a runner: GitHub's macOS runners are short at times, and a job that none
takes within 15 minutes is cancelled ("The job was not acquired by Runner of type hosted"), which marks the run failed
though nothing was built. Start it again — "Re-run failed jobs" in the Actions tab runs the macOS job alone; a push
runs the whole workflow.

Cost: the repository is public, so GitHub-hosted runners are free. A full pass (five targets) is about 40 to 55
runner-minutes. On a private repository the same pass would be billed about 180 minutes (macOS minutes count ten times,
Windows minutes twice).

## 5. Rules the workflows keep

- Triggers: `workflow_dispatch`, and `push` on the farm's branch with a path filter. No `pull_request_target`.
- `permissions: contents: read`; the checkout does not keep its credentials (`persist-credentials: false`). No value
  a third party controls is expanded inside a `run` script.
- No repository secret is referenced. No token, key, certificate or keystore is created, read or stored.
- Only actions published by GitHub (`actions/checkout`, `setup-python`, `setup-node`, `cache`, `upload-artifact`), each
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
  executable (the job prints what `codesign -dv` says), which identifies nobody.
- The desktop job ends with an informative smoke step (the executable starts and is still up after 20 s); it never
  fails the job and proves nothing about the screens.

## 7. Not covered

- **Signing and notarisation**: Apple Developer membership (team, distribution certificate, provisioning profile;
  "Developer ID" and notarisation for macOS), an Android release keystore, a Windows code-signing certificate. Only the
  owner of the repository can obtain them and set them as repository secrets; a signing workflow is a separate, later
  step, reviewed on its own.
- **To close before any signing, certificate or publication** (accepted today for unsigned artifacts of 7 days, with
  no secret on the runner; security review of 23 December 2026):
  - no `cache/restore` in a job that signs (build unsigned in one job, sign in another without cache), or a cache key
    reserved to a protected branch: the archive of a cache decides where it writes, so a planted cache could write a
    git hook; planting one needs write access to the repository;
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
caches and artifacts (the warm Git LFS cache included: a cost, not a risk for what is built, every object being checked
again at each run). `pages.yml` publishes only from the branches it names. It gives no secret and no setting. Whoever can push a branch over SSH can already run a workflow
on that branch, so the right adds little; the one real addition is the manual start of the workflows of the default
branch. *Repository access* of the token should stay limited to this repository, and its expiry short.

## 11. The compiled module of the route engine: `route_core.yml`

Status: **second step, started on 23 December 2026 on its own branch, for after the tag.** The route engine has a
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
commit: the one of the manifest must be the one of the suite's `version.json`. The loader's side of this is not on
`v3` yet.

The **notice** lists the fifteen crates of the lock file with the licence their authors declare and the licence files
their packages ship (MIT or Apache-2.0 for all but two: `target-lexicon`, Apache-2.0 with the LLVM exception, and
`unicode-ident`, which adds Unicode-3.0), and names the Rust standard library.

Open, decided with the delivery and not here:

- **the build of a version happens in the release run** (`release.yml`, whose owner writes it from this recipe): the
  jobs that build read the repository and nothing else; the job that creates the release page is the only one that
  writes, and it hashes again the bytes it received in that run, requires the manifest's commit to be the commit of
  the tag, its target to be one of the three, its ten keys, and writes the key `route_core` of `version.json`. The
  artifacts of this workflow (7 days) are for trials only;
- **the toolchain is not pinned**: the jobs take the `stable` Rust of the day and write its version in the manifest.
  Two runs of different commits gave the same bytes for Linux and for macOS (25 December 2026), which is a hint, not
  a guarantee. Before a module goes to a pilot the toolchain is pinned to an exact version, a change of version being
  a reviewed commit;
- **the sites the jobs contact**, to be named to the owner when his word is asked: the download site of `rustup`
  for the toolchain and the targets, and the registry of crates.io for the fifteen crates (`static.rust-lang.org`,
  `index.crates.io` and `static.crates.io`: the default addresses of the two tools, written from memory, the log of
  a job names none of them); `github.com` for the checkout and the Python of the actions;
- **line endings**: the module's own fingerprint (FNV-1a over the bytes of the three sources) is today the one of the
  bytes it was built from. A checkout that converts line endings (Windows) has other bytes, and `rust_core.py`, which
  hashes the files it finds, refuses there a module built from the commit. The owner of the module corrects it in his
  lot: both sides will hash the text with every CRLF as LF. The farm's fingerprints are already computed that way
  (the same values, the commit having no CRLF); **a module built before that correction carries the old fingerprint:
  build again after it**;
- **the fields of `manifest.json`** are kept stable: its ten keys, and in the provenance `module.sha256`,
  `sources.sha256`, `target`, `commit`;
- **where a shipped module comes from and goes**: one package per system beside the delivery archive
  (`route-core-<version>-<system>.zip`: the module, `manifest.json`, the notice), taken by the launcher at a gesture
  of the pilot. It is put under `tools/route_core/shipped/` of a suite started from the archive, and in the folder
  of the user (`route_core` under the state folder, section 12 on the farm's branch) of a suite installed by a
  package, whose own folder is read-only. The module cannot be inside the archive, whose every entry is compared
  with the file of the tag. Nothing of this is built or delivered yet, and delivering a compiled module to a pilot
  needs the owner's word;
- **what anchors the module's SHA-256** (the manifest in the same package detects a damaged file, no more): the key
  `route_core` of the suite's `version.json`, written by the release run from the bytes built in that run (decided,
  25 December 2026). Its keys are system names — `windows-x86_64`, `linux-x86_64`, `macos-universal2` — the same as
  in the file names; the loader holds the closed table from a system name to the manifest's `target` and requires
  the line of the system it runs on. A system absent from the key has no shipped module (Python serves);
- **macOS** is built green here (run 51827675617) and loaded on a GitHub machine with an Apple processor only: its
  Intel half was never loaded and is not signed, its Apple half holds the ad hoc signature of the linker. It stays
  out of `version.json` until it has been built and loaded on a real Mac;
- **Linux**: built against the glibc of `ubuntu-22.04`; an older system would need an older base or a `manylinux`
  container;
- a signature, a pinned public key and a revocation list, before any signed delivery.

**The trial of the release path: `release_trial.yml`** (asked by the security review, 25 December 2026). The release
workflow builds the module in two jobs, then a third job downloads the artifacts **of its own run**
(`gh run download "$GITHUB_RUN_ID"`, with `actions: read`) and checks them before anything is written. None of that
can run without a tag, and a tag is not spent to find out. This second trial workflow, on the same branch, plays it
and creates nothing (no page, no tag, artifacts of one day): its job "module" is the one of `release.yml`, its steps
as written there less the two that only a tag gives; its job "control" runs the download step as written there, then
the control script of `release.yml` **cut out of a copy of that file** (`.github/farm/release_trial/release.yml`,
outside the workflows folder so that it is not a second tag workflow; its blob is checked against a SHA written in
the workflow; `.github/farm/release_trial/extract.py` cuts the script, nothing is retyped), and last checks that a
module changed by one byte is refused. What differs from a tag: the reference is a commit of the branch, the version
is a name, no Git LFS image is fetched, the control of the suite's archive is not played, no page is created. It is
the only workflow of the farm with a second permission (`actions: read`, on the one job that downloads). When
`release.yml` changes, the copy, its SHA and the job "module" change in one reviewed commit.
