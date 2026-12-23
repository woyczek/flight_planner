# SOG Pilote - mobile shells (Capacitor): Android and iOS

This folder wraps the V3 Pilot application (`frame/index.html`) in a native shell with
[Capacitor](https://capacitorjs.com/). The web code is **not** duplicated: `../desktop/stage_web.py` builds the site as
GitHub Pages serves it (`tools/build_pages.py`: tracked files, `?v=` stamps) and keeps only the scope of a shell (the
web side of the suite: no tool, no launcher), filtered by the delivery white list of `tools/publish_dist.py`, in `www/`. The app runs without a launcher; data is
read and written from the private data repository by the frame's data layer, `github` transport (token entered on the
device screen, ⚙). Outgoing calls of modules go directly to the sites that allow it (SimBrief, IVAO); there is no
launcher to relay the others. How the farm builds the shells, and what is not covered (signing, stores, delivery):
`docs/technique/BUILD_FARM.md`.

To check on a device: the service worker (the frame registers it over http(s), which is the case on Android,
`https://localhost`, and not on iOS, `capacitor://localhost`), CORS of the IVAO API from each origin, and that the web
view keeps the IndexedDB data (`frame/DECISIONS.md`).

Nothing generated is versioned: `node_modules/`, `www/`, `android/` and `ios/` (the native projects) and `assets/`
(icon sources) are ignored and rebuilt on demand, locally or by the workflows.

| File | Role |
| --- | --- |
| `package.json`, `package-lock.json` | Capacitor CLI, core, Android and iOS platforms and asset generator, pinned to exact versions and locked |
| `capacitor.config.json` | App id `org.sogvirtual.flightplanner`, name "SOG Pilote", web folder `www` |
| `make_icon.js` | The 1024 x 1024 icon source, drawn from `../assets/favicon-flight.svg` |

## Building on GitHub Actions

- `.github/workflows/android.yml` ("Android (appli)"): a debug APK, artifact `sog-pilote-android-debug-apk`.
- `.github/workflows/ios.yml` ("iOS (appli)"): an unsigned simulator build, artifact `sog-pilote-ios-simulator`. The
  workflow reads no secret and sends nothing to TestFlight; a signed build is a later step of its own. A macOS job
  that no runner takes within 15 minutes is cancelled by GitHub (capacity): start it again (`BUILD_FARM.md`, section 4).

## Building locally

Common part (Node 22, Python 3), from the `mobile/` folder:

```sh
npm ci
npm run build                                       # stages the application into www/ and checks it
npm run icon                                        # assets/logo.png and assets/icon-only.png
```

Android (JDK 17, Android SDK):

```sh
npx cap add android                                 # generates android/ (first time only)
npx capacitor-assets generate --android --iconBackgroundColor '#101317' --iconBackgroundColorDark '#101317' \
  --splashBackgroundColor '#f5f6f8' --splashBackgroundColorDark '#101317'
npx cap sync android                                # copies www/ into the app
cd android && ./gradlew assembleDebug               # app/build/outputs/apk/debug/app-debug.apk
```

iOS (a Mac with Xcode and CocoaPods):

```sh
npx cap add ios                                     # generates ios/ (first time only)
npx capacitor-assets generate --ios --iconBackgroundColor '#101317' --iconBackgroundColorDark '#101317' \
  --splashBackgroundColor '#f5f6f8' --splashBackgroundColorDark '#101317'
npx cap sync ios
npx cap open ios                                    # opens Xcode: choose a simulator or a device, Run
```

The workflows also lock the orientation to portrait (Android; iPhone, the iPad keeps every orientation), as
`frame/SPEC.md` section 3.6 asks. After a change in the web code, run `npm run build` then `npx cap sync <platform>`.
To run on a physical iPhone, select your team under Signing & Capabilities in Xcode.
