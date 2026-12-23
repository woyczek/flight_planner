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
- `sparse` prints the tracked files a shell carries as sparse-checkout patterns (below).
- **Second lock**: `check-dir`, `check-zip`, `check-list` fail on a forbidden path: `data/` at the root of the carried
  site (`modules/data/` is code and is allowed), a *folder* named `organisation`, `secrets`, `lab`, `proc_work`, `rad`,
  `data_avant_*`, `ead_*`, `.launcher`, `.claude`, `.github`, `_archives`, `test`, `tests`, `demo`, `maquette`,
  `captures`, and anything named `pass`, `.git` or `.defa_instance`. With `--manifest`, a file of the package that the staged folder does not have fails too.
- `check-conf` fails if the configuration of a shell would carry something beside the staged folder (`bundle.resources`,
  `externalBin`, a remote `server.url`) or give the page native access (a Tauri capability, `withGlobalTauri`).

Where the checks run: on the staged folder in every job; on the content of the APK and of the iOS `App.app`, compared
file by file with the manifest; on the listing of the `.deb`, of the macOS `.app` and of the Windows installers. In a
desktop shell the site is embedded in the executable, so the staged folder is the thing that is checked there.

The runners never hold the whole repository. A job first checks out `desktop/`, `mobile/` and the four scripts that
build the site; then `stage_web.py sparse | git sparse-checkout add --stdin` adds exactly the carried files, whose Git
LFS objects come with them (and only those), with the same line endings on every system. `stage` refuses a carried
file that the checkout does not have. The `?v=` stamps of a shell can differ from those of the Pages site (a stamp
covers files the runner does not hold); they only matter to an HTTP cache, which a shell does not have.

The farm reads four files it does not own and never changes: `tools/build_pages.py`, `tools/version_stamps.py`,
`tools/csp_policy.py` and `tools/publish_dist.py` (`listed`, `forbidden`, `trimmed`, `named_tools`, `check_package`).

## 3. Running a build

From the Actions tab: choose the workflow, "Run workflow", choose the branch. Or with the GitHub CLI:

```sh
gh workflow run android.yml --ref <branch>
gh workflow run ios.yml --ref <branch>
gh workflow run desktop.yml --ref <branch>     # three jobs: windows, linux, macos
gh run list --workflow desktop.yml --limit 3
gh run download <run-id> --name sog-pilote-desktop-linux
```

The workflows also run on a push to the farm's own branch when the push touches a shell. They never run on `v3`,
`essai`, `develop` or a tag: an integration train does not start a macOS runner.

Cost: the repository is public, so GitHub-hosted runners are free. A full pass (five targets) is about 40 to 55
runner-minutes. On a private repository the same pass would be billed about 180 minutes (macOS minutes count ten times,
Windows minutes twice).

## 4. Rules the workflows keep

- Triggers: `workflow_dispatch`, and `push` on the farm's branch with a path filter. No `pull_request_target`.
- `permissions: contents: read`; the checkout does not keep its credentials (`persist-credentials: false`).
- No repository secret is referenced. No token, key, certificate or keystore is created, read or stored.
- Only actions published by GitHub (`actions/checkout`, `setup-python`, `setup-node`, `upload-artifact`), each pinned by
  commit SHA. Rust comes from the runner's `rustup`, Java and the Android SDK from the runner image.
- Locked dependencies: `mobile/package-lock.json` and `desktop/package-lock.json` (`npm ci`), `desktop/src-tauri/Cargo.lock`
  (`cargo --locked`). Everything comes from npmjs and crates.io.
- Artifacts are kept 7 days. No binary is committed: icons, native projects and staged folders are rebuilt at each run.
- Nothing removes or bypasses the macOS quarantine, here or in any installer.

## 5. What the artifacts are, and are not

- **Android**: a *debug* APK, signed with the throw-away debug key Gradle makes on the runner. It installs on a device
  in developer mode; a later build cannot update it (another key each run: uninstall first). Not a release build.
- **iOS**: a simulator build, unsigned. It runs in the iOS Simulator of a Mac (`xcrun simctl install booted App.app`),
  not on a phone.
- **Windows, Linux, macOS**: unsigned bundles. Windows SmartScreen warns; macOS Gatekeeper refuses an unsigned,
  un-notarised application until its user allows it in System Settings. This is expected and nothing works around it.
- The desktop job ends with an informative smoke step (the executable starts and is still up after 20 s); it never
  fails the job and proves nothing about the screens.

## 6. Not covered

- **Signing and notarisation**: Apple Developer membership (team, distribution certificate, provisioning profile;
  "Developer ID" and notarisation for macOS), an Android release keystore, a Windows code-signing certificate. Only the
  owner of the repository can obtain them and set them as repository secrets; a signing workflow is a separate, later
  step, reviewed on its own.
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

## 7. Building locally

Not needed: the runners do it. For a local build, see `mobile/README.md` and `desktop/README.md`.
