# SOG Pilote - desktop shell (Tauri 2)

This folder wraps the V3 Pilot application (`frame/index.html`) in a native window for Windows, Linux and macOS with
[Tauri 2](https://tauri.app/). The web code is **not** duplicated: `stage_web.py` builds the site as GitHub Pages serves
it and keeps only the scope of a shell (the web side of the suite: no tool, no launcher), filtered by the delivery
white list of `tools/publish_dist.py`;
Tauri embeds that folder in the executable. No data, no launcher, and no native access for the page (no command, no
plugin, no capability). How the farm builds it, and what is not covered (signing, stores, delivery):
`docs/technique/BUILD_FARM.md`.

Nothing generated is versioned: `web/`, `web.manifest.txt`, `node_modules/`, `src-tauri/icons/`, `src-tauri/target/`.

| File | Role |
| --- | --- |
| `stage_web.py` | The scope of every shell (desktop and mobile), the sparse-checkout list of a runner, the manifest, and the checks that fail on a forbidden path |
| `package.json`, `package-lock.json` | The Tauri CLI, pinned and locked |
| `src-tauri/tauri.conf.json` | Name, identifier `org.sogvirtual.flightplanner`, the window, `frontendDist: ../web`, bundle targets |
| `src-tauri/Cargo.toml`, `Cargo.lock` | The shell's crate (`tauri` only), locked |
| `src-tauri/src/main.rs` | One window on the embedded site |

## Building on GitHub Actions

`.github/workflows/desktop.yml` ("Bureau (appli)"): one job per system, unsigned bundles as artifacts. A macOS job
that no runner takes within 15 minutes is cancelled by GitHub (capacity of its macOS runners), which marks the whole
run failed: start it again (`BUILD_FARM.md`, section 4).

## Building locally

Needs Python 3, Node 22, Rust (stable) and the [system prerequisites of Tauri](https://tauri.app/start/prerequisites/).
From this folder:

```sh
npm ci
npm run stage      # builds ../ into web/ through the include list, and checks it
npm run check
npm run icons      # src-tauri/icons from ../assets/favicon-flight.svg
npm run build      # bundles under src-tauri/target/release/bundle/
```
