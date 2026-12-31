# settings — specification (regeneration prompt)

The settings screen of the V3 frame: everything a device needs to know about itself. It is part of the frame, not a
module, because it sets the transport and the device token, which modules never touch. Reading of V2:
[READING.md](READING.md); decisions: [DECISIONS.md](DECISIONS.md); how the frame mounts it:
[INTEGRATION.md](INTEGRATION.md).

**As a prompt**: give this document, `frame/SPEC.md` and `frame/INTEGRATION.md`, and ask for one classic script
`frame/settings/settings.js` defining `window.SogSettings.render(view, context)`. Every rule below is a requirement.
The repository splits that script into parts of at most 60 KB loaded before it (INTEGRATION § 1: kit, launcher, access,
diagnostic, admin); the split is a matter of size, not of behaviour, and a regenerated single script is valid.

## 1. Screen

- Address `#settings` (the old `#device` shows the same screen); opened by the ⚙ button of the header, which is also where
  the state badge sits (`docs/technique/V3_SPECIFICATION.md` § 7.1 rule 14: Settings left the phone's bottom bar).
- **The screen opens on a "Status" block** (rule 14, which takes over the lines of the header's former "i" pop-up), before
  the other cards: `[data-card="status"]`, a title and one 44 px line per thing, with the dot of the ⚙ badge (green: news;
  amber: attention). Flight started › Map; report to write › Report with the hand-over of `pending.json`; trigram not set ›
  the Identity card; the aeronautical base while it is not ready › the data card; the state of the data (synchronised n min
  ago, pending writes) › the Synchronisation card (the data card when that one is hidden), or `#conflicts`; launcher › the
  data card; offline; the position and the GPS switch (phone only). **The frame draws it** (it has the state) and gives it
  through the context (`ctx.status = { html(), bind(card) }`): settings places `ctx.status.html()` first among the cards, then
  calls `ctx.status.bind(card)` once the card is in the page, and the frame rewrites it when the state changes. Settings
  neither reads that state nor draws its lines. Without `ctx.status` the block is simply absent.
- One column of short cards, phone first: no horizontal scroll at 375 px, touch targets of the frame (44 px).
- **Each card is saved on its own** (its own button, or at once for a checkbox); no global "Save".
- A wrong value is said inside its card, never in a native dialog; questions use the frame's `ask`.
- Texts are `[fr, en, de, es]` rows through the frame's `t` (French typography included); the status block's texts are the
  frame's.
- **Seven cards at most, then groups** (ergonomics session, 28 Oct 2026; `frame/settings/groups.js`):
  - **Discovery** (level 1): no groups; seven cards at most, flat, in the order of the path: Identity, Access,
    Synchronisation (when shown), Offline data, Backup (only when no exchange is ticked, see below), Level, Design, About (Usages and Access are ONE card since SOG-0926, `data-card="access"`, « Where your data lives »).
    Offline data is drawn at EVERY level (23 Dec 2026: « Libérez de la place dans Réglages › Données hors ligne » is a need of every pilot, and a note never sends a pilot to a card he cannot see); Weather key, Little Navmap sheets and Computer access are not drawn at this level (they start at Everyday).
  - **The Backup card** (SOG-0880, 10 Dec 2026): with no exchange ticked the browser holds the ONLY copy of the data, so the card
    is offered at **every level, Discovery included**, and its sentence says so (`backupHint`); with an exchange ticked the data
    are also in the repository, the card is offered at the **Full level only** (`backupHintShared`). It was the reverse. Case A483. At Discovery it has two buttons, **Export** and **Import (merge)** (a backup that cannot be taken up again is useless, and on a new device the merge is the take-over); **Replace from a file** — the only one that overwrites (the dated archive protects it) — from Everyday on.
  - **« Vider les copies du dépôt »** (ex « Repartir de zéro », « Start again from scratch », renamed 21 Dec 2026) names what stays: the waiting sends, the **profile (trigram, access)**, the settings, the
    drafts and the documents (`resetAsk0`, `resetAsk1`, `resetHint`, four languages; case A484).
  - **Everyday and Full** (SOG-0320, 13 Nov 2026; the mockup `maquette/reglages_usage.html`, validated by the user): ranged **by frequency of
    use**. ALWAYS VISIBLE, flat, after the status block: **Display** (ONE card: the Level block of `frame/lib/level_block.js` — three lines, the chosen one open with its sentence, the others folded with theirs, one round box each, the same block as the tutorial's « Régler la suite à ma main » —, then the appearance and the tone in pills; the previews behind a fold) and the device **airline** (Company; its sheet is one closed line). SOMETIMES, folded, each
    title with its frequency on the right: **Data** (the data card — usages and access —, Offline data, Little Navmap sheets; « une fois par mois »), **Synchronisation**
    (« en cas de souci »), **Device** (Backup, Weather key, Computer access, « Vider les copies du dépôt », ex « Repartir de zéro »). IN A PAGE: **Administration** (Full only) is a row (`a.f-grow`)
    that opens `#settings?card=admin` — the Administration card and the IVAO application assistant, under « ← Réglages ». ONCE, folded, at the
    bottom: **Mise en route** (Identity — with the ONE entry « Rejoindre la compagnie… » at its foot —, and « Créer / Rejoindre une compagnie », a card `onboard` taken out of the airline card, which keeps
    a line that points to it); then **About**, flat, last. Each fold is `details.f-group[data-group]`, closed by default, except a group that
    carries an attention: a warning or an error in one of its cards, or the card an amber line of the status block leads to; it is open and its
    title carries the amber dot. A group opened or closed by hand stays so when the screen is drawn again (for the page's life). A group with no
    card is not drawn. The place kept for the airline sheet (rule 22) is given back once the read is done with no airline chosen.
  - At every level, the status block (its **Data** row and the header's synchronisation chip excepted: below the Everyday level they say nothing while the device is alone, K2137, 21 Dec 2026: « la synchro n'est pas censée être au premier niveau d'affichage ») and the **cards of circumstance** (V2 settings found, configuration received,
    joining resume) come first, outside groups and outside the count; they go once dealt with.
  - A line of the status block that leads to a card opens that card's group first (listened to in the capture phase,
    before the frame brings the card under the header); so do "Diagnostics" of the Administration card, the
    `#settings?offline=1` entry, and `#settings?import=1` (which now opens the assistant of § 7).
- **A card reached by its address is shown whatever the level; the level only filters the list** (ergonomics session,
  28 Oct 2026): `#settings?card=<name>` (a `data-card` name: `offline`, `backup`, `wx`, `lan`, `lnmperf`, `admin`…) and
  `#settings?offline=1` (the joining assistant's last button) draw that card alone, at the top, under a "← Settings" link
  to `#settings` (`[data-settings-back]`); no status block, no help panel. The address stays as it is, so a redraw (after
  an action) keeps the card. An unknown name draws the ordinary list. `&panel=<name>` with `card=admin` also unfolds that
  panel of the Administration card and brings it into view (an unknown or absent panel: nothing more).
- The diagnostics are a folded block of the About card.
- **The version line of the About card** (SOG-0876, 9 Dec 2026): ONE line, not two blocks. « Version {v} of {date} », a state pastille (« up to date », « new version ready », « cannot check offline », « checking… » while it runs), the hour of the last check (« checked at 14 h 32 »: to the minute, in the way of the language, no seconds), and « Check now ». « Check now » re-reads the version (`version.json`, or the launcher's status) and asks the service worker to re-read what changed (message `check`, `frame/sw.js`: `app.js` read without cache and compared to its copy; changed, or the page having read a newer version (`force`), the whole next version is read as in § 3.6 of `frame/SPEC.md`); it is off while it runs, so two touches make one request. **Offline** is a read of the version that failed by the network (a 404 is an answer). When a version is ready (`sog-frame-update` received, or the launcher serves something other than this page) the existing gesture of the « New version » note (« Reload », its sentence, `reloadNewVersion`) takes the place of « Check now », with its words. **Level 3 only**: « Reload the application » with its line « Reads all the application's files again. Your data are not touched. » (the same `reloadNewVersion`; never « without cache » on screen). The card reads `ctx.updateState()` and `ctx.checkUpdate()` and repaints on the event `frame-update-state`. Case A477.
- **Nothing of the administrator's on the ordinary cards** (rule 18 of `docs/technique/V3_SPECIFICATION.md` § 7.1): every
  administrator page is one button of the Administration card (§ 3.11), Full level only.
  **One exception, two lines** (the ergonomist, 29 Dec 2026): « Update the suite » and « Stop the suite » are the two upkeep gestures of EVERY installed suite, so on a WORKSTATION (a launcher that serves the page, not a paired device) they are reached at every level: Discovery and Everyday draw a line « Administration » (`a.f-grow[data-upkeep]`, the name and under it the titles of the two lines — no new word; at Discovery between Display and About, at Everyday after the groups, where the Full level has its own) that opens `#settings?card=admin&only=upkeep`: the SAME Administration card filtered by the ids of its lines (`upkeep: true` in `admin_links.js`), with « ← Settings » back to the list at the same level, and nothing of the Full level in its page (no remote repository, tokens, keys, IVAO application). An unknown value of `only` draws the whole card. On a paired device or without a launcher the line is not drawn (the lines stay off with their cause when the address is typed). The Full level is as it was. Cases K2768 to K2770.

## 2. Device files (policy `cache`, never synchronised)

| File | Content |
|---|---|
| `device/identity.json` | `trigram` (2–5 letters or digits, upper case), `ivao` (digits), `vatsim` (digits), `simbrief`, `home` (the « Home airfield »: an ICAO code the aerodrome list or the base knows, written by its own block `frame/lib/home_field.js`, never by « Enregistrer » which only keeps it), `updated_at` |
| `device/level.json` | `level`: 1 (discovery), 2 (everyday, the default), 3 (full); `updated_at` |
| `device/usages.json` | `devices`, `users`, `backend` (booleans), `single` (true when none of them is ticked), `updated_at` |
| `device/settings.json` | `v2`: `taken` or `declined` once the V2 take-over was answered; `autoBase`: `false` when the pilot unticked « Tenir ma base à jour d'office » (Offline data card; per device, never synced; no key or any other value = ticked). Readers: ONE definition, `frame/lib/auto_base.js` (`autoBaseOf(doc)`, `readAutoBase(reader)`; Frame) — never a copy of the test (AeroDB: re-reads of a stale base, the FRA; Features: the notification of an old base and the « stale » line of the Route; this screen: its own stale-base signal) |
| `device/keys.json` | the device's keys, kept **like the identity** (same store, same policy, same file family): `github` (`{ repo, branch, token, api? }` or null), `avwx` (the weather key or `''`), `updated_at`. `FrameData.dump()` leaves it out and a `replace` load keeps it: a backup never carries a key. Read into memory by the frame at each `reload()` (`FrameData.github.config()` and the weather key stay synchronous), written by `FrameData.github.save/clear` and `weatherKey.save/clear`. The old `localStorage` places (`githubData:frame`, `githubData:avwx`) are taken over once, when the file does not exist yet, then erased |

After each write the frame's `reload` is called: the transport and `ctx.identity` follow at once.

## 3. Cards

0. **Join the airline, resume** (§ 7), first, while the assistant is in progress: the step reached and "Resume"; a
   configuration refused (link or file) shows its message here instead.

1. **V2 settings found** (once): shown when this origin holds V2 settings — identity in `missionReportingConfig:v1`
   (`trigram`, `ivaoId`, `vatsimId`, `simbriefUser`), access in `githubData:v1` (`repo`, `branch`, `token`) — and
   `device/settings.json` has no answer yet. It lists what it found (the token is never shown). "Take over" writes the
   identity and, if no access is set yet, copies the access to the frame's setting (`FrameData.github.save`); "No
   thanks" only records the answer. V2's own settings are left untouched.
2. **Identity**: the four fields; with "several users" ticked and no trigram, a warning says the trigram is needed.
3. **Level**: three choices, one tap each (radio buttons, saved at once): Discovery ("the essentials, to get
   started"), Everyday ("day-to-day use", the default), Full ("everything, advanced tools included"). Under each, the
   verbs of the menu at that level, computed from the modules' `meta.level` once the frame has read them. A hint
   says a hidden module stays reachable by its address. The frame's menu follows at once.
3b. **Design**: one thumbnail per set of the frame (`designs()`: id, label in four languages, textured), each a small
   block carrying that design and the current tone (`[data-design][data-tone]`, the frame's tokens), the current one
   outlined; the tone Automatic (as the system), Day, Night. One tap calls `saveDesign({ design, tone })`: the frame
   applies it and keeps `device/design.json`; settings never writes it. When the design applied is not the one chosen
   (`design()` → `{ design, tone, applied }`, `applied !== design`: Aqua is for the computer only and `designs()` leaves it
   out elsewhere), one line under the thumbnails says so: "Aqua, chosen on this device, only applies on a computer: Standard
   here. Touching a thumbnail replaces this choice." (×4, `[data-design-applied]`), and the thumbnail of the design applied
   (`applied`, else `design`) is the one marked `aria-pressed="true"`; the screen is drawn again on the frame's `frame-desk` event while the Design card is on screen. The thumbnails keep `[data-design-pick="<id>"]` (Aqua's tests H5, H6).
4. **Usages**: the top of the card of item 6 since SOG-0926 (no card of its own): one sentence first — "Alone on this device: nothing is exchanged" when no exchange is ticked (it is a
   state, not a box), otherwise how data are exchanged: through this workstation's launcher (`data/` folder, git or
   not), through the repository, **named by its provider** (« Échange par le dépôt GitLab acme/data. »; it said GitHub for a GitLab project), or "no way to exchange here: set the access below". Then three boxes:
   alone on several devices, several users, server (disabled, "to come").
5. **Backup of this device** (no exchange only), through the frame's `FrameData.dump()` and `FrameData.load()`:
   "Export (one file)" downloads the dump (`{ name, text, counts }`: copies, pending writes, conflicts; never a token;
   reference bases left out; neither the weather cache nor `cache/data/scope.json`, the state of this workstation read from its launcher) and says how many files, pending writes and bytes. "Import (merge)…" asks, then loads
   in `merge` mode: nothing of this device is lost, only what is missing here or older here is taken. "Replace from a
   file…" asks, saying that this device's copies, pending writes and conflicts will be replaced and that the current state is
   first kept in a dated archive on this device (the last three kept), then loads in `replace` mode. **The archive**
   (SOG-0875, case A472): `FrameData.load(…, { mode: 'replace' })` first writes `device/archive/<ISO date>.json`, a `cache`
   document `{ schema: 'sog-device-archive/1', at, reason: 'replace', counts, export }` whose `export` is the dump in the form of
   the export (the same file as « Export », taken back by « Import »); an archive that cannot be written (full disk) stops the
   replacement (error `{ archive: true }`, said in the notification), a device with nothing in it archives nothing, a file that
   is not a backup is refused before anything is archived. The archives are in no export and no file can plant one (`saved()`
   leaves `device/archive/` out); they survive a replacement like the keys. **A value absent from the backup does not erase the device's** (SOG-0885, case A487): a backup without identity keeps the trigram and the exchange usage of the device (and every `device/` document it lacks); an identity or usages that lack a field are completed with the device's; a backup with ANOTHER trigram replaces it, and the question says so (« The identity of the backup (XYZ) will replace that of this device (ABC) », and, when the device has a repository access recorded, « ; this device's repository access is kept »: a backup never carries it, `device/keys.json` is in none and the replacement keeps the device's, proved in A487 with a fabricated backup that holds a keys file of its own). The question writes the backup's date « 02/12/2026 » (the writing of the language, `cards.dayOf`), its main button says the gesture (« Replace »), and the start is on « Cancel » (`ask(…, { ok, focus: 'no' })`). The final note says what was replaced, where the old
   state is (« archive of <date> ») and offers « Export the archive » (the download of its `export`). **The list** (SOG-0884, case A486): the Backup card shows the archives kept (`FrameData.archives()`, the last three) under its buttons, one row each (a thin separator) — the date and hour, the number of files and, on the right, the export **symbol** (the design set's `download`, 44 px, no border, no word, so it is not mistaken for « Export (a file) »; its accessible name says which archive: « Export the state of <date and hour> »), the same file as « Export », taken back by « Import » — under the title « Archives from before a replacement (the last 3) », the word of the note; nothing when there is none; the button's path is checked (`device/archive/<name>.json`) before it is used. A file that is not a device
   backup is refused with a notification; a merge says added, updated, kept and conflicts.
6. **Where your data lives** (always; `[data-card="access"]`, `settings/where.js`; SOG-0926 — the user's « oui » on the mock-up, the ergonomist's seven points): ONE card in « Data » for what were the Usages card (« Données ») and the Access card (« Mise en route »). Without a launcher, from the top: the sentence and the three boxes (item 4); then, **when an exchange is ticked or an access is set**, the repository and the branch — **closed once the access is saved** (the lead sentence names the repository; « Change the repository » opens them, and « Save » with them; with no access they are open from the start) —, then **ONE line for the token, never its value**: « Token saved · expires on 9 January (in 28 days) » (`frame/lib/token_expiry.js`: GitLab's date read once a day, GitHub's declared by the user, optional; « date unknown »; « Token expired · since 5 December »), with « Replace the token » beside it. **Within 5 days of the due date, or expired, the field of the new token is already open** (touch the alert of « État », paste, « Save »: three gestures, no window); the line of « État » carries the same words as the card, **one form of the date everywhere** (`FrameDayText.long`, `frame/lib/day_text.js`: « 17 décembre », « 17 December », « 17. Dezember », « 17 de diciembre », the year only beyond six months) and the sentence depends on the **nature of the token** (`whoami`, § 10.36, kept with the date as `own.kind`): a project token, « ask the airline administrator for a new one »; a personal token, « renew it at GitLab » and the card shows the link « Create a token at GitLab » (the closed table of the providers: never an address typed) with its rights line; unknown, both ways; a GitHub token is always a person's. The due date is written ONCE (the old extra sentence of `tokenWarnings` is gone), the old « Provider : … » line under the field is gone (the lead sentence names it; the line under the field only says why an address is refused), and « Join the airline… » is no longer here (item 2, Identity). « Save » is drawn only while a field is open; « Test » and « Cut access » stay, as secondary gestures on one line. With **no exchange and no access** nothing is shown but one door, « Add access to a repository » (to read the published bases): it opens the whole form. A launcher: the same top, then the sentence « no token to set here » and the rest of what the launcher card said (below). Cases: A49, A61, A72, A170 (the long date and the kinds), A171, A174, A230, A240.
   **The launcher variant, and the old text of the card**: on a launcher, one sentence (no token here) and a second that says where the repository and its
   provider are, « Dépôt et fournisseur (GitHub ou GitLab) : Administration › Dépôt distant de data/ », a link to
   `#settings?card=admin&panel=remote` (user, 31 Oct 2026: the provider is no setting, and was not found); the panel's own
   sentence says the provider is read from the address. The **remote repository of `data/`** is a panel
   of the Administration card (Full level, rule of 28 Oct 2026: what is the administrator's goes behind Administration),
   `[data-card="remote"]` inside `[data-adminpanel="remote"]`, shown when `data/` is a git repository
   (`GET /__setup/sync-remote`: `repo`, `remote`, `url`, `branch`, `default`): the current address and branch (a
   branch that is not a branch name is left out), or "no remote repository: nothing leaves this workstation"; an
   address field (current address, else the configuration's default), "Check" (`POST { url }`: does it answer) and
   "Save" (`POST { url, save: true }`; another repository than the current one is confirmed in a window the launcher
   opens on the computer, as in V2's first start). Never blocking: the check's report stays in the card after a save.
   The provider of a *configuration* is chosen, never deduced (see § 5); the remote panel only *reads* a git address, which has no
   provider field: a line `[data-provider="github|gitlab|other"]` at the top of the panel (`SogConfig.providerOf(url, known)` →
   `{ provider (github | gitlab | null), web, project }`). Recognised: the public hosts of the table (github.com; gitlab.com and
   framagit.org: the only deduction admitted, a closed frozen list compared by host equality, ergonomics session 31 Oct), or a host the device's configuration gives with a provider of the table (`SogConfig.knownProviders(joined config,
   device access)`: a self-hosted GitLab is known there, same host); anything else: "provider not recognised" (a case of the panel,
   no entry in the table). The project is a link when `web` is https; GitLab adds the "Pilots' tokens" link (`#pilot-tokens`) and a
   sentence; GitHub a sentence suggesting a GitLab project (the page only proposes, the change still goes through the launcher's window).
   When `data/` is not a git repository, a door rather than a warning (state from the launcher's `state`, `absent` |
   `plain` | `repo`, else deduced): one sentence saying, in the words of the pilot (never the folder name), that the
   data of this workstation is not part of the code repository and becomes its own git repository, linked to the data repository; the address (the configuration's default), an optional username
   and password or token (never kept by the page: the secret field is emptied before the call), "Remember these
   credentials in Git, on this computer"; then **"Fetch the data"** (`data/` absent: `POST /__setup/clone { url, user,
   secret, remember }`) or **"Take this workstation's data into this repository"** (`data/` without git: `POST /__setup/adopt`, same
   body). Progress and report in the card, buttons disabled meanwhile, never blocking; on success the frame detects the
   launcher again and plugs the transport, and the card is drawn again from the new state. A launcher that does not
   know the route is told to restart up to date.
   **The launcher's Yes / No window**: taking `data/` into another address than the configured one, or saving another
   remote address than the current or configured one, opens a confirmation window on the computer, never in the page.
   Before the click, a sentence under the button says so (shown as the address is typed, debounced: the
   launcher's answer to `POST /__setup/adopt { url, dry: true }`, which does nothing and returns `needsConfirm`; the
   current remote address never asks; without an answer, compared with `default`, ignoring a final `/` or `.git`; an
   empty or invalid address announces nothing); while waiting, the card says to answer it, maybe behind other windows; after a refusal, the launcher's own
   message (already open / refused / closed / impossible), plus "look for it behind the other windows" when one was
   already open (`confirm: 'open'`, or the message). A link to the help section "A git repository for data/" stays. On the data card, "Several users" ticked with no remote shows a warning pointing to
   Administration › "Remote repository of data/" (Full level), and the state sentence says "a git repository with no remote: nothing goes elsewhere". Without an exchange the access only reads the aeronautical and aircraft bases published in
   the data repository, nothing is sent (the frame's local transport with the GitHub repository as reference source): it is reached by the door above. Repository, branch and
   token; the token field is always empty, an empty field keeps the saved token (for the same target: a new target opens the field and asks for its token). Hint, by the
   repository's owner (§ 5): a **classic** token with the `repo` box for a user's repository, a **fine-grained** token
   (this repository only, Contents read and write) for an organisation's; one year at most; never pasted in a message.
   "Save", "Test" (the branch head through the transport; offline said as such) and "Cut access" (asks, then
   the context's `cutAccess`; pending writes stay queued).
   **The token of a GitLab project says what it is** (§ 10.36 part 3, without a launcher): « Test » and « Save » ask the instance who the token is
   (`whoami`, § 7) and put what they learn in the card's message, in warning colour, never blocking: a personal token (it works for all the
   user's projects; the user alone with their own repository needs one), an expiry missing or beyond 365 days, rights beyond the transport's;
   after « Save » the warning is said once the card is drawn again. A failed reading changes nothing of the test or the save (the branch read
   already says its failures). Case A72.
   **« Save » never stays silent** (SOG-0879, 9 Dec 2026; case A479): the access is saved all the same, then the card checks it once — the branch (`head`) and
   whether the token may write (`canWrite()` of the transport: GitHub `permissions.push` of the repository and, for a classic token, the `repo` / `public_repo`
   box of `X-OAuth-Scopes`; GitLab the role on the project, Developer or more, and a writing scope, `api` or `write_repository`). A repository that does not answer
   (offline, unreachable, or the server's refusal in 160 signs) and a token that only reads are said in the card, in warning colour,
   and in a floating notification; when all works nothing is added. Limits, told: a fine-grained GitHub token read-only on an account that may write, and a
   protected branch that refuses Developers, are seen only at the first write, which says it.
7. **Synchronisation, the sync summary** (an exchange ticked, or something waiting — the card follows the state; no new screen: the
   card both apps' status block leads to is the summary; `settings/sync_summary.js`, `window.SogSyncSummary`; the user, 1 Nov 2026: « je ne
   sais pas quelles fiches appareil sont synchro et lesquelles ne le sont pas, pas plus que les missions »), kept live through `onStatus`:
   - **Head**: one line, one count per kind (« En attente : Fiches d'appareils : 3 · Missions : 0 · Vols : 1 · Flotte : 0 », « Autres »
     only when not zero). The kind is the path's prefix: `aircraft/sheets/` sheets (and their mirror `planner/flight_performance_database_merged.fpdb.json`,
     which aerodb writes with every saved sheet: counted with the sheets and named « Base des fiches (copie des fiches enregistrées) »,
     never an « Autres » line nothing explains; case A86), `missions/` missions, `pilot/<TRI>/` flights,
     `airline/fleet.json` fleet, anything else « Autres ». Then last success, network, last error, and the hint that says when the next
     try is (at start, every 10 minutes online, when the network comes back).
   - **« Tout envoyer »** (primary, the frame's `syncNow`: the gesture the card always had, with or without a launcher), and the link to the
     conflicts screen when there are some.
   - **A folded list per kind** (`details[data-kind-list]`) of what waits: its readable title, its date (the time when today), ✕ for a
     deletion, and the reason when an error holds the queue (`FD.pendingList().error`: the last run's failure holds the whole queue; a write
     refused for good goes to the conflicts instead). **Seven items visible at most in all** (one budget over the kinds, in the head's order);
     the rest is « … et n de plus » under its kind.
   - **The reads**, each once, here: without a launcher `FrameData.pendingList()` (`[{ path, module, at, deletion, error }]`, newest first, never
     the text); with a launcher also `GET /__setup/sync-status?fresh=1` (`changed`: modified here, not committed, and `toPush`: the paths of the
     commits to send, names only, 200 at most, with `changedTotal` and `toPushTotal`; read at most every 5 s, never during a synchronisation,
     at once when one ends; paths counted but not named go to « Autres »). A path in several lists is one item (the device's wait first, then
     « modifié ici », then « à envoyer »; a path in both of the last two says both).
   - **What has just left** (SOG-0029, `FrameData.lastPushed()`, V3 Frame 536ea9ec5; `div[data-pushed-box]` under the lists): one line
     « Parti à 18:04 : Fiches d'appareils : 2 · Missions : 1 (dont 1 refusé(s))» (« Parti le <date> » when it is not today) in the
     `summary` of a folded `details[data-pushed]`; unfolded, the files one by one (title by the same `titleOf`, the path otherwise), the
     refusals first with the reason the transport gave (text, 200 characters at most), seven at most, « … et n de plus ». It is the last
     send, not a journal: a pass that sent nothing leaves it, nothing is shown before the first send, and a layer without `lastPushed` says
     nothing. The card is shown when something has just left. `SogSyncSummary.pushedItems` reads the list bounded (a path once, a result
     that is not `'ok'` is a refusal, `'?'` when no result). Case A87.
   - **How long it took** (SOG-0149, `data_sync.run` timings, V3 Frame 12cad5326; `div[data-sync-timings-box]` under the head): with a launcher whose `sync-status` gives `last.timings`, two lines — « Dernière synchronisation » and « La plus longue aujourd'hui » — in seconds (one decimal under 10 s): the total, then the steps in the closed order `settle, commit, prepare, receive, untrack, push` (a step under 50 ms is not said), the number of git commands with their time, the bytes sent. The last pass is read from `sync-status`; **the longest of the day is kept on the device** (`device/sync_timings.json`, one record `{ day (UTC), at, totalMs, steps, gitCalls, gitMs, sentBytes }`) because the launcher keeps the last pass only: a longer pass of today replaces it, a shorter one does not, a record of another day is ignored. An older launcher without timings: no « last » line. Read as untrusted input (`SogSyncSummary.timingsOf`): numbers only, bounded, steps by a closed list with `Object.hasOwn`, nothing from the answer becomes text but those numbers. Case A112.
   - **The title**: `meta.titleOf(path, value)` → `[fr, en, de, es]` or null, declared by the module that owns the kind (Carburant: flights and
     the quote settings; Appareils: sheets and the fleet; Missions). Settings imports the `module.js` of the application's modules
     (`ctx.modules()`) and of `aircraft`, `fuel`, `missions` (the other applications' modules, which the frame does not list for Settings), and
     asks each. The value is the device's own copy (the pending write or the cache; never the network), read only for the items shown. Null,
     failing or absent: the path, as text.
   - **Security** (audit 157; `DECISIONS.md`, 2 Nov 2026): data/ is written by any pilot, so every text read (a title, a path, an error) goes through
     `esc`; a path is text, never a link; counts are bounded; the launcher's keys are read with `Object.hasOwn`.
   - **For the modules' mark** (« non synchronisé » on a sheet or a mission line): `SogSyncSummary.marks({ pending, status })` gives a `Map path →
     { state: 'pending' | 'changed' | 'toPush', deletion, error, flags }` from the same two reads, whoever supplies them (cases A85).
8. **Offline data**: aeronautical bases (`aerodb.status()`: published zones, zones open on this device, cycle), the
   browser storage (`navigator.storage.estimate`), then one row per published zone through `aerodb.offline`
   (`frame/aerodb/INTEGRATION.md` § 4): its name in the application's language, its state on this device (not here,
   partly here, kept offline, unknown), cycle, kept and published sizes; "Keep offline" (progress shown in the row, a
   notification with the size read or the files not read) when the zone is not complete, "Free" when it has copies and
   the frame can evict; a last row for the aircraft base (state, number of types). A hint says keeping downloads the
   whole zone, preferably on Wi-Fi. With no launcher and no access set, a warning says the device has no base and
   gives the two ways in: set the access above, or build them on a workstation with the launcher (Maintenance › Data › « Build a base »).
8b. **Weather key (TAF, avwx.rest)**, with or without a launcher, when the frame gives `weatherKey` (`has`, `save`,
   `clear`, `test(icao)`): METAR works without a key; TAF without a launcher needs a personal avwx.rest key. The frame
   keeps it in `device/keys.json` with the GitHub token (like the identity), never in a backup nor in the repository, and never
   gives it back; `ctx.net` adds it to calls to avwx.rest. The card shows whether a key is saved (never the key), a
   password field emptied on save, "Test" (`test('LFPG')`: the launcher's or provider's status and message), "Erase"
   (asks), a link to the provider's sign-up page; on a launcher, a sentence says it is not needed (the launcher
   provides the TAF).
9. **Airline API keys** (page served by a launcher only): a panel of the Administration card (Full level, rule of
   28 Oct 2026), `[data-card="keys"]` inside `[data-adminpanel="keys"]`, its title and sentence in `admin_links.js`; the IVAO API key's state (`GET /__setup/secrets`: saved with
   its last characters, given by the launcher's environment, or missing), a new key (empty: unchanged), "Save",
   "Test" (`/__setup/secrets/test?service=ivao`), "Erase" (asks). The key goes to the launcher's `secrets/` folder,
   never to the browser nor to the data.
   Below it, a second block `[data-card="ead"]`, **EAD Basic (EUROCONTROL)**: the notice "demonstration tool,
   non-operational data, for simulation use" (×4, always visible), a text saying the credentials are those of a PERSONAL account (to be created by the user on the EUROCONTROL site, not a company key), given once, never
   shown again, and what they serve (the names of the gestures are those of the TX tables of the modules, resolved by `eadNames()`: "Read the procedures of …", and in Data "Update" and "Read with the EAD"; case A421), the state ("saved on <date>" or "missing", from
   `GET /__setup/secrets` `app.ead.{user,password}` = `{ set, at }`, never a character of the values), a user name field
   and a password field (`type=password`), "Save" (both required; the fields are emptied before the call) and "Erase"
   (asks). `POST /__setup/secrets { scope: 'app', service: 'ead', values: { user, password } }` writes
   `secrets/ead.json` (`{ user, password, savedAt }`), read by `tools/regen_jobs.py` for the verb `proc/ead-fetch`; never
   synchronised (`secrets/` is outside the data repository). No "Test" button: signing in to EAD belongs to the EAD line.
   Under it, one line links to the **IVAO application assistant** (`#settings?card=ivaoapp`), a card of its own in the
   Administration group (launcher, Full level, or reached by its address; `launcher.js` `ivaoAppHtml`): the steps at
   `https://developers.ivao.aero/create` (Name, App Type = Third Party, Active = Enabled, "+ Add Redirect URL", Submit), the
   return addresses to declare (`GET /__setup/secrets` `ivaoRedirects`: this workstation's, plus the relay's when `RELAY['host']` is
   set; one "Copy" button each; an older launcher without the field gets one line saying to update it), the state
   (`app.ivao_oauth.{clientId,clientSecret}` = `{ set, at }`, blind like EAD), Client ID and Client Secret fields (the
   secret is `type=password`), "Save" (both required; fields emptied before the call;
   `POST /__setup/secrets { scope: 'app', service: 'ivao_oauth', values: { clientId, clientSecret } }` writes
   `secrets/ivao_oauth.json`), "Test" (`/__setup/secrets/test?service=ivao_oauth`: the OpenID discovery document is read again,
   no secret in the answer) and "Erase" (asks). Read once with the keys panel (a single `GET /__setup/secrets`).
9a. **Folders of this computer** (page served by a launcher, Full level; V3 § 10.34 A3, 30 Oct 2026): a panel of the
   Administration card, `[data-card="folders"]` inside `[data-adminpanel="folders"]`, its title and sentence in
   `admin_links.js`. One row per folder the launcher knows (`GET /__setup/folders` → `{ folders: [{ id, path, exists, from }] }`,
   ids `suite`, `data`, `downloads`, `lnmdb`, `lnmperf`, `xplane`): its name, its path in `<code>` (read only: no field;
   « non réglé » when empty, « absent de ce poste » when missing), where it comes from (`from`: the suite's folder, `data/` or
   `--data` at start, the system's Downloads, Little Navmap's own, Settings › Little Navmap sheets, unknown to the launcher
   for X-Plane) and « Ouvrir » for a folder present: `POST /__setup/folders/open { id }`, the id only, the launcher takes the
   path itself and opens it in this computer's file explorer. A path is changed where it says, never here.
9a-ter. **Sites the suite can contact** (« Sites que la suite peut contacter », formerly « Hôtes que la page peut contacter »; page served by a launcher, Full level; SOG-0121, 11 Dec 2026): a panel of the
   Administration card, `[data-card="hosts"]` inside `[data-adminpanel="hosts"]`, its title and sentence in `admin_links.js`, read
   only (no field), **no table of its own**: everything is read from the tables that exist, with one `GET /__setup/sites`
   (`sites_view()` → `{ fixed, config, user, modules, pages, pageNames, relay }`). The categories are the ORIGIN of each host, read as given:
   « Code de la suite » (`fixed`, csp_policy.CONNECT), « Configuration de la suite » (`config`), « Modules » (`modules`: one group
   per module, from its `meta.net`, `[data-hosts-group="modules"][data-module]`), « Pages d'outil » (`pages`: the hosts of a
   page's own policy, each page by its NAME, declared with it in `csp_policy.PAGE_NAMES` and sent as `pageNames` [fr, en, de, es]; without a usable
   name, its path; case A610), « Ajoutés par vous » (`user`). A host listed by two origins is shown under each. A host that the
   launcher's relay calls (`relay`, NET_HOSTS) carries « passe par le lanceur » (`[data-relayed]`); a relayed host that no
   other list holds is shown under « Seulement par le lanceur ». Every host of CSP_CONNECT is displayed. A launcher without the
   keys `modules`, `pages`, `relay` still draws the first, second and fifth group.
   A last group, « Lu par le lanceur » (`launcher`, 23 Dec 2026): what the LAUNCHER reads by itself, from `launcher: [{ host, what, when, bound }]` of the view (codes of closed lists, tools/launcher_sites.py; the words of `what` and `bound` are those of tools/help_sites.py, case K2877): one line per site and per reason, `[data-site]`, « what it is for · when »: « sans geste » + its bound (« au plus une fois par jour »), « à l'ouverture de la Carte » (charts) or of a field's sheet (procedures), « à votre demande »; a code the screen does not know is never drawn (case K2876). The counts of every fold say « sites », not « hôtes ».
   Form (the ergonomist, 11 Dec 2026): each origin is a closed fold `<details>` whose summary says « origin · N hôtes » (the noun
   agreed by `plural.js`), only « Ajoutés par vous » opens at once, an empty origin says « origin · aucun » (no fold); a module is
   named by its screen name (`FrameJobsView.SCREEN`, the names the frame already says), never by its identifier; one tight
   line per host, staggered under the text of the title of its fold (a child is never left of its parent; case A560 measures it), without « https:// » (the sentence « Tous en https. » says it), the launcher mark on the right of the same line,
   a long host wraps and nothing leaves the card; the lines are not buttons, so no 44 px touch row (`hit_target`: a map, not a size).
9a-bis. **Update the suite** (page served by a launcher, Full level; V3 § 10.34 A3, 30 Oct 2026): a panel of the Administration
   card, `[data-card="update"]` inside `[data-adminpanel="update"]`. A channel (`stable`: the latest version vX.Y.Z; `early`: the
   highest version, pre-releases included; `suivi`: the head of the development branch, named once in the launcher), « Vérifier »
   (`GET /__setup/update?channel=…`: fetched, then the plan, nothing changed: the installed version, the target, the number of
   changes, or the refusal in words — local changes, a checkout that is not the channel's, a step back, no version, no git,
   the repository not answering) and « Mettre à jour », on only when the plan has something to do, after a question
   (`POST /__setup/update { channel }`: the tag checked out detached, or the branch fast-forwarded). The running launcher keeps
   its code: the panel says to close its window and run `lancer.cmd` again. The data repository is never touched.
   « Mettre à jour » is refused (`reason: 'busy'`) while a job of the Data module or a synchronisation of data/ runs: the
   checkout changes `tools/` while a child process may still import a module from it (Sécurisation's review of
   4fc473e5d). The plan and its `git fetch` come first, outside any lock; then job starts are held (`Jobs.hold`: a start
   answers 409 `updating`, while the job state, « Arrêter » and the windowless page keep answering) and `SYNC_LOCK` is
   taken for the writing alone (plan again without fetch, then the checkout or the fast-forward); both are given back at
   the end (review of 2a02aedde, line 103). « Mettre à jour » sends back the target « Vérifier » showed
   (`{ channel, target: <sha> }`, 40 lowercase hex digits, 400 otherwise): a plan whose target is no longer that sha —
   after the fetch, then again without fetch just before writing — is refused (`reason: 'changed'`, with the sha found),
   nothing written; the panel then says the channel's version changed and asks to check again (review of 99b4c2a25, line
   105). Without `target`, as before. On `suivi` the branch is fast-forwarded to the commit the plan read itself
   (`rev-parse`), never to the name `origin/<branch>`, which another check's fetch could move meanwhile (line 107). The target is not verified (no
   `git verify-tag`: the tags are not signed): the same trust as the manual `git pull` it replaces, said in the help; to be
   tightened if the tags are signed one day.
9b. **Little Navmap sheets (.lnmperf)** (page served by a launcher, when `aerodb.lnmperf` exists): an empty, hidden
   `[data-card="lnmperf"]` block that settings places after the launcher keys; its content and states (folder, Little
   Navmap folders found, "Save", "Synchronise now", "Stop", last pass, sheets not written) are drawn by aerodb
   (`frame/aerodb/lnmperf.js`, `card(el, { t, notify })`), and the block is shown once aerodb has filled it. A failure
   leaves it hidden. Settings neither reads nor writes the folder or the sheets.
9c. **Computer access** (the computer that serves the page only: the frame's `lan()` is `null` elsewhere, a paired
   device included; `frame/SPEC.md` § 3.10):
   - Shows the state ("open until the launcher closes", or "closed: only this computer opens the application"), then,
     while open: the address to open on the device (the main one, the others below), its QR code (`SogQR.svg`), the
     6-digit pairing code with the minutes it has left, or "no code in progress", or "pairing closed"; "New code"
     (works once, 10 minutes; reopens pairing closed after 30 wrong codes in an hour); the paired devices, each with
     its pairing date (`c.time.fmtDateZ`, UTC) and "Forget" (asks; "Device "…" forgotten."; without an answer the state
     shown stays and the card says the launcher does not answer); the computer's other private addresses (VPN, virtual
     machines), closed, with "Open them too" (an address still closed afterwards is named in the card).
   - A warning "trusted network only" (http, unencrypted).
   - "Open to devices of the local network" / "Close access", and "Forget the devices" (asks; disabled with none
     paired). A computer with no private address says there is nothing to open.
   - The state is read again every 5 s while the card is on screen, and drawn only when it changes. A new code or a
     newly paired device thus appear by themselves.
   - The help section "The tablet next to the simulator".
10. **About**: links to the help (the Settings chapter) and to the roadmap (`#roadmap`), then the **diagnostics**,
   folded inside the card: transport, status, usages, launcher, repository (never the token), aerodb state,
   storage, network, browser; the page (`d.page`: secure context, offline use active / not yet / impossible over http
   outside the computer, the launcher's computer and whether through the local network); under them, the **switch of the page profile** (SOG-0430 A2: « Record what the page does during a freeze », on by default,
   a checkbox that sets `localStorage['sog-frame-profiler']` of this browser; disabled, with its reason, when the page is served without the launcher's permission — no `<meta name="sog-js-profiling">`); "Copy".
11. **Administration** (level Full only; absent otherwise), after About: **one button per administrator page** (§ 6), each
   with its sentence under it, 44 px high: "Map threshold tuning" (`#maps?tune=1`), "Flight zone limit" (folds a panel open under
   its button: a box "Show the edge line of the flight zone limit", saved at once, for the airline, as the key `edge` of
   `airline/map_profiles.json`; shown by default; the contract is `INTEGRATION.md` § 4), "Costs and maintenance" (folds a panel open: the airline's DEFAULT values — the
   interval of the quick inspection and of the major one in hours, the currency chosen in a list of twelve codes, the hourly cost, the fuel price with its unit (per litre or per
   kilo) on one line, the density of jet fuel and of avgas —, written in the airline's settings file as the paths of `INTEGRATION.md` § 4 bis; the fields go two by two on the frame's grid; a value is written when its field is
   left, never while one types; an empty field removes its key — no default, never a zero —; the type's sheet always comes first; a currency replaced by another says that nothing is
   converted — the sentence stays while the panel is open, redraws included, and goes when the old currency is chosen again or the panel is folded (K3505); a number is written with a comma or a point and shown in the form of the language; no name of a file on screen; SOG-0991, cases K3500 to K3504), "Add a pilot" (folds the panel of § 5 open: the one path of enrolment — the file, the link and the QR code, the administrator's steps, the
   message to send; shown on a workstation with a launcher or a device set up on a repository), on a launcher "Remote repository
   of data/" and "Airline API keys (IVAO, EAD Basic)" (panels, § 3 items 6 and 9), then the roadmap, the diagnostics
   and the benches and V2 pages of § 6. There is no separate « Export a configuration » (1 Nov 2026, the user: « deux chemins pour le QR code, le JSON et le
   lien »): « Add a pilot » is the only way to make a configuration; the pilot's single entry, "Join the airline…", is in the Access card.

Under the screen's introduction, the folded "How to use" panel of the Settings chapter (`frame/settings/help/`,
`frame/help/SPEC.md`).

12. **Administrator's assistant** (`#settings?card=assistant`; § 10.36, user, 1 Nov 2026: « il manque une page d'assistant, qui
   prend par la main l'admin »). A card reached by its address, shown alone under « ← Réglages », at any level; reached
   again from a line of the Administration card and from the help. The Maintenance application opens on it as long as the
   airline is not installed — installed = `data/` is a git repository with a remote (the launcher's status) AND
   `airline/settings.json` has a name; the landing is the frame's (V3 Frame), this card only draws. It writes nothing.
   - **At most seven steps and nothing else**: one introductory sentence, then one line per step — a state, one sentence
     saying what the step brings, one button to the existing card (never a copy of a card). The highest step « to do » has
     the primary button.
   - **States**, each read from the real state, never typed: « fait » (`data-state="done"`), « à faire » (`todo`),
     « facultatif » (`optional`, a step that may stay undone), « inconnu » (`unknown`, the state cannot be read here: no
     launcher, a reading refused).
   - **The steps**:
     1. *The data repository* — done when `data/` has a remote (sync-remote) and, for a GitLab repository, the
        administrator's token is set on the workstation (`GET /__setup/secrets`, `gitlab`); button → Administration ›
        Remote repository of data/. The data branch closed to Developers (`GET
        /__setup/gitlab/admin` → `branch.open === false`, V3 Frame c6f3bc38b): to do, said (« les jetons des pilotes ne pourront pas
        écrire »), and the button leads to the pilots' tokens screen, where it opens; the assistant writes nothing.
     2. *The airline* — done when `airline/settings.json` has a name; button → the Website module (Pilot application,
        `./#website`), where the name and the site are set; the administrator's trigram is the device identity (Settings
        › Identity), said in the sentence.
     3. *The aeronautical base* — done when aerodb publishes at least one zone (the status block's « base » line); button
        → `?app=maintenance#data` (zones, Download · Build · Publish).
     4. *The first pilot* — done when at least one project token is active (the count the frame exposes; never a value
        or a name beyond the trigram); the workstation's `GET /__setup/gitlab/tokens/count` (V3 Frame): `{ ok: true, active }` — an
        active token is « fait », none is « à faire »; a refusal or no launcher is « inconnu » with the sentence « quand un pilote arrive »
        (reason `secret`: the sentence says the administrator's token is missing, the first step's matter); button →
        Administration › Add a pilot.
     5. *The devices* — optional; done when a device is paired (the workstation's own access, `c.lan().state().devices`); the relay is
        not readable from the page (no state), so only the paired devices count; button → the workstation's access card
        (`#settings?card=lan`) when the page has one, else the devices screen (`?app=maintenance#devices`).
     6. *The airline's keys* (IVAO, EAD) — optional; done when set (`secrets`); button → Administration › Keys.
     7. *Done* — the status block (`ctx.status.html()`), nothing more.
   - Case A on an empty airline and on a filled one, at 390 and 1280.
7b. **First drawing and the data repository** (SOG-0133, 10 Nov 2026): the screen is drawn **at once**; the read of the data repository (`GET /__setup/sync-remote`: address, branch, state, history rewritten — git on the workstation) does not hold it back. `render` starts
   the read, waits for it **120 ms at most** (`REMOTE_WAIT_MS`: a fast launcher gives the screen as it was), otherwise draws with the last known state (`remoteLast()`, else `gitState = 'pending'`: no door, no remote-repository panel) and, when the answer arrives, paints
   the Access card's line « Dépôt des données : » (fixed height, one line with an ellipsis: the frame's reserve `f-hold` / `aria-busy` shows « … » (rule 22), then the address and branch, nothing moves) and draws the screen once more **if what it deduces changed**, unless an input has the focus (the typed text is not lost: the
   next drawing reads the new state). The join assistant (`join`, `config`, `card=assistant`) decides its access from that repository: it waits for it. Measured by `performance.mark` (`sog-settings-start` → `sog-settings-first`). Case A106.
8. **Company** (SOG-0039, V3_SPECIFICATION § 10.38 step 1; `access.js` part `SogSettingsParts.airline`, case A95): shown at the Full level or by
   `#settings?card=company`. The airlines of `data/airline/index.json` (`{ airlines: [{ code, name }] }`) then « Personnel » (`perso`), each
   line: name, code, networks (the booleans `networks.ivao / vatsim / offline` of its `settings.json`, closed list), fleet count (`fleet.json`
   `aircraft.length`, bounded); four elements, under the seven permitted (the logo and the missions count wait for the readers of the
   other lots). The radio calls `FrameData.setAirline(code)`; the current one (`FrameData.airline().code`) is the checked one;
   **feature-detected**: without `setAirline` every radio is grey and the card says why. « Créer une compagnie » (name ≤ 60 characters, code
   `^[a-z0-9]{2,8}$`, not `perso`, not taken, twenty airlines at most, networks) writes `airline/<code>/settings.json`, an empty `fleet.json`
   and the index (merged by code); a taken code writes nothing. Every file of `data/airline/` is untrusted (§ 10.36): codes by the rule, names
   by `esc`, at most twenty lines. The one-shot migration of today's single airline is the launcher verb `airline/migrate` (`tools/regen/airline.py`,
   case K95), called from this card (below).
   **The card is « Compagnie de cet appareil »** (SOG-0041, step A, § 10.38; case A105; the first version, a « Choisir » button and two toggle buttons per line, was refused at the recipe): a **list of radio buttons**, one line = radio, name, code and a grey line that says the
   **kind in words** (« Commerciale », « Escadrille SO », « Personnel », or « Genre à choisir »), the networks and the fleet count; three elements, no button. The choice applies at the tap (`FrameData.setAirline`) and **nothing of the list is redrawn**: `paintRows` keeps the node of
   a line whose HTML is unchanged (the HTML says nothing of the current state), `markCurrent` moves the checked radio and `data-current`; a line whose words changed (the kind) is the only one replaced. A refused choice (`false`) reads the state again.
   Under the list, the **sheet of the CHOSEN airline** (the others have none), open, nothing to unfold: the **kind** (two radio buttons, « Commerciale » / « Escadrille SO », a sentence each; `va` / `sog`; written in the airline's `settings.json`, the rest of the file kept, same adapter as the other files, `airline/` before the migration for `default`; a kind is
   chosen, never cleared) and the **mission themes** (SOG-0202 T3, § 10.48; `frame/lib/mission_themes.js`, title « Thèmes de missions (n sur 17) »): one box per theme (the acronym and the name), COMMERCIAL first, ticked from the airline's `themes.json` (`cleanThemes`, untrusted) or, without a file, from the kind (`defaultChosen`: va → COMMERCIAL, sog → the sixteen military, no kind and « Personnel » → all seventeen; the sheet says to choose the kind when there is none). Ticking or unticking writes `themes.json` `{ schema: 1, chosen: [ids in the table's order], added (the file's, kept), updated_at, by }`; the last ticked theme cannot be unticked (`themeOne`, nothing written, the box comes back). « Personnel » has nothing to set. The old `categories.json` is no longer read by Settings (the migration of its ids is Features SOG's T2). **Added themes and series** (T3b; case A142): under the list, two **folded** blocks « Ajouter un thème… » and « Ajouter une série… » (`details`, closed at first, each field with its visible label, folded again after the addition; a refusal keeps the form as typed): « Ajouter un thème » (an acronym of 2 to 8 letters or digits, a letter first, which is the id; a name of 1 to 40 characters typed in the language of the screen and copied into the four; eight at most, never an acronym already taken by a theme; **a letter** (SOG-0202, the user: « oui, avec anti recouvrement »; case A149): one A–Z letter proposed by default, `freeLetters(doc)[0]`, refused in words (`themeLetterTaken`, naming the free ones, or `themeLetterNone`) when `takenLetters(doc)` has it — the table's seventeen, M, D, X, another added family — written in `added.themes[i].letter`, the rule re-checked on the file read at the time of writing; a family added before the letters shows a free letter proposed next to its name and « Fixer la lettre », nothing written without that gesture) and « Ajouter une série » (a theme of the list, a name of 1 to 40; the value is the name without accent in the permitted form, the label the name as typed; twenty per theme, never twice in a theme); the added themes come after the table's, ticked on adding and removable (« Retirer », with their series and their place in the choice), the added series are listed under their theme with « Retirer »; every write goes through `writeThemes(env, code, edit)` (the file read and filtered, or the kind's themes; `added` kept), a refusal is said under the sheet and writes nothing; what is typed is text (no `<` `>`).
   **The list is drawn from the index alone, the details after** (SOG-0218; case A140): the lines (radio, name, code) come from `airline/index.json` at once, the grey line (kind, fleet) is an empty line of the same height until each airline's `settings.json`, `fleet.json` and `themes.json` are read (all together, never one after the other) and is then replaced in place; the current airline (`FrameData.airline()`) does not hold the list back.
   **« Rejoindre une compagnie » is an assistant of two steps and an end** (SOG-0041 B4, § 10.38 bis use case 2; case A128), built once like the creation stepper: **the page** (a field « Collez la page de la flotte » + « Lire le presse-papiers », the HTML of what is copied kept when there is some) then **what was read**, shown before anything is written: « n appareils · m opérateurs » (read on this device by the Website module's own parser, `modules/website/model.js` `parseFleet`; the page is cut at 2 MB, 2000 aircraft at most, every field reduced to bounded text), the name (the operator with most aircraft) and the code (from it) proposed and editable, the kind (« Escadrille SO » by default), the networks, the address of the site (optional, https only, kept in `settings.json` so the Website module can refresh later). « Rejoindre » checks as the creation does (an airline **already in the list is not joined again**: the message points to the paste of the Website screen) and writes `settings.json` (kind, site), `fleet.json` (the aircraft read) and the index last, never over an existing file; an interruption says what is done and offers « Reprendre ». The end: « Voler pour cette compagnie » / « Rester ici ». **The count of missions** (B4, SOG-0202; case A128): the step « ce qui a été lu » says how many missions of the registry (`missions/mission_registry.yaml`, read on this device through a read-only adapter) are already at the code typed — `MS.missionsFor(MS.readRegistry(doc), code)` of `frame/lib/mission.js`, Features SOG's rule (a named `airline`, else personal; organisations apart) — « Registre : n mission(s) déjà à ce code », or, with none, where to change a mission's airline (Missions); it follows the code as it is typed (250 ms); a registry that does not read keeps the old line (the missions are in Missions). **Not done**: « Lire par le lanceur » (the page asked by `ctx.net` from an address).
   Below the sheet, **three gestures in this order**: « Créer une compagnie » (the former « Ajouter », a fold), « Rejoindre une compagnie » (the joining assistant, step B4, below), the migration when it applies (below). Everything read is untrusted (the module filters ids, bounds and names; the names are drawn by `esc`).
   **« Créer une compagnie » is a stepper** (SOG-0041 step B1, V3_SPECIFICATION § 10.38 bis; case A125): one block on the same screen, built once (`wizardHtml`), a pane per step shown and hidden, its height never shorter from one step to the next (rule 22), the steps named in its header; the steps are **Identité** (name, code proposed from the first word of the name until it is touched, kind as two radio buttons « Commerciale » preselected, networks), **Catégories de vols** (B2: the base categories of the kind as ticked checkboxes, `wizardCatsBuild`, rebuilt only when the kind changes; a field « Ajouter une catégorie » for the airline's own, same rules as the sheet — 1 to 40 characters, id without accents, never the duplicate of a base category or of one already typed, forty at most — each with « Retirer ») and **Résumé** (« name · kind · networks · n catégories » in words); **Flotte** (B3: « Flotte · n appareils » in its title and its dot; a search over the aircraft sheets of the base, `aerodb aircraft().sheets.list()`, by type or name, eight rows at most; a type chosen then the registration typed — 2 to 10 letters, digits or dashes, once, 200 at most — added to a running list with « Retirer »; « Plus tard » at the same level while the list is empty) and the summary, which also counts the aircraft. The aircraft are written in `fleet.json` normalised by `modules/aircraft/fleet.js` (registration, type of the sheet, variant = its name). « Suivant » checks the step (name ≤ 60, code rule, not `perso`, not taken, no folder already at `airline/<code>/`, twenty airlines at most, a kind) and says the refusal in the block; « Retour » keeps every value. **Nothing is written before « Créer la compagnie »**, then in this order `settings.json` (name, networks, `kind`), `categories.json` **only when it differs from the base** (an unticked category, or an own one: the base without the unticked ones plus the group `virtuel`), the empty `fleet.json`, and **the index last** (an airline is listed only when complete); a file already there is never written again. An interruption says what is done (« les réglages, la flotte ») and what is left, and offers « Reprendre » (never a second « Créer »), which writes only what is missing. The end offers « Voler pour cette compagnie » (`FrameData.setAirline`, then `#missions`) and « Rester ici ». The words of the kind are `KIND_NAMES`.
   **Migrate** (follow-up of SOG-0039; case A102): on the launcher's computer (not a paired device), while the frame's list has `default` (the airline is still at
   the root of `data/airline/`), the card adds a block: an optional code field (`^[a-z0-9]{2,8}$`, empty = proposed from the name), « See what would be done »
   (`regen/job { set: 'airline', verb: 'migrate', args: { dry: true, code? } }`: the name, the code, the files and their size, the fleet said empty, the
   old files kept as a copy), then « Migrate to <code> » (`dry: false`, the code the plan gave). The answer is read as a closed list (code by the rule, file
   names among settings/map_profiles/fleet, sizes as integers, reason among the verb's); a plan without a valid code offers no button; no block without launcher.

## 4. Invariants

1. No token or key is ever shown again, synchronised, put in a backup (`dump()` leaves `device/keys.json` out, a `replace`
   load keeps it), exported in a pilot's configuration or put in the diagnostics. It lives in `device/keys.json` on the
   device only (§ 2).
2. "Alone on this device" is never a box that contradicts another one.
3. A device setting is never synchronised.
4. Nothing on this screen blocks: offline, every card still draws from the device.
5. A pilot's configuration never carries a token or a secret, and its import sets nothing it does not hold.

## 5. Configuring a pilot (`frame/settings/config.js`, `window.SogConfig`)

- **Schema `sog-config/1`** (JSON): `schema`, `created_at`, `by` (the exporter's trigram), `airline { name, site, pages
  { recordFlight, log, fleet, aircraft } }` (from `airline/settings.json`), `data { host, repo, branch, provider, ownerType? }`
  (`ownerType`: `User` or `Organization`, read at export from GitHub's public `users/<owner>`; the repository without its
  credentials: from the remote of `data/` on a launcher, or the device's access), `identity { trigram }`, `usages { devices: true }`, `howto { token { fr, en, de, es } }`.
- **A repository address typed in the Access card is normalised before anything is written** (bug, 31 Oct 2026:
  « framagit.org/asr/flight_planner » typed on a phone was taken for a GitHub repository and the synchronisation failed):
  `SogConfig.normalizeRepo(input, known)` reads « host/account/repo », « https://host/account/repo », « ….git »,
  « git@host:account/repo.git » and ssh:// as one canonical `https://host/path.git`; « account/repo » alone is a GitHub
  repository (a GitHub account has no dot: a first segment with a dot is a host). The provider follows `providerOf` (github.com
  → GitHub; gitlab.com, framagit.org or a GitLab the device's configuration names → GitLab); an incomplete address or an
  unknown provider is refused with its reason, nothing written. The line under the field (`[data-repo-provider]`) says the
  provider and the canonical address while typing; after saving, « Synchroniser maintenant » is the button of the « saved »
  note (never a blocking question: a modal there broke A19's flow). A GitLab host outside the table's public hosts (gitlab.com,
  framagit.org) is accepted and warned under the field (`[data-repo-warn]`): the page without a launcher reaches only the hosts
  its policy allows (`tools/csp_policy.py` CONNECT, 48fc586c2), another GitLab works through the launcher or the relay. Case A61.
- **The provider is chosen, never deduced** (`data.provider`, `github` | `gitlab`, the closed list of `SogConfig.PROVIDER_TABLE`; a
  self-hosted GitLab is `gitlab` with its own `host`). `validate` refuses a configuration without it unless the host is `github.com`
  (the legacy of the configurations exported before 48079d78f, which had no field) and any value outside the list, ×4 "unknown provider:
  github or gitlab", before anything else reads it. The export (`build`, the Administration card) always writes it and never writes
  "other": an unknown source (a remote the device's configuration does not name) is refused with the same message. This aligns Settings
  with the transport (`frame/store/transport_github.js` `clean()`), which knows two cases only: github.com is GitHub; any other
  `https://<host>/…` is a GitLab instance with API `https://<host>/api/v4`, the token going to that host only (the address protection of
  `parseRepo` is unchanged). Without a launcher, a GitLab configuration is therefore applied on the device like a GitHub one (join step 5
  tests the token against the instance's API and saves the access with `provider: gitlab`).
- **A configuration never carries an API address** (security review, line 118: a forged « Join » link would otherwise send the pilot's
  token to another host, or to a service of the pilot's workstation). The API comes from the provider alone: GitHub is
  `api.github.com`; GitLab is `https://<host>/api/v4`, recomputed from `data.host`. `validate`: for GitHub, a `data.api` other than
  `https://api.github.com` — a local address included — refuses the configuration (`field`, `data.api`, "Configuration refused:
  data.api is invalid"); for GitLab, any `data.api` is ignored; nothing is kept in either case. `build` (the export) never writes
  `api`; Join (step 5, without a launcher) passes no received `api` to the transport. A bench that needs a local API sets the device's
  access by its own path, never through a configuration. The transport keeps its own guard (`clean()`, V3 Frame). Case A56.
- **How-to of the token**, from a template per host: GitHub, an **organisation's** repository — a fine-grained token
  limited to the repository (resource owner the organisation, Contents read and write, one year), the organisation
  allowing such tokens; GitHub, a **user's** repository or an unknown owner — a **classic** token, the only kind an
  invited pilot can make for it: prefilled link `https://github.com/settings/tokens/new?scopes=repo&description=SOG%20Pilote`,
  one year, scope `repo` only, with the plain warning that it opens every repository of the account (hence an account
  dedicated to flying); GitLab /
  a GitLab instance — the pilot creates nothing and needs no account: the administrator creates a project access token
  named with the pilot's trigram, role Developer, scope `api` (`write_repository` is for git over HTTP only; the transport
  uses the REST API), 90 days advised and 365 at most, and sends it apart from the configuration link (§ 10.36, 31 Oct
  2026); the pilot pastes it once. A phone reaches gitlab.com directly since the page's policy lists it (48fc586c2); other hosts —
  ask the administrator. Each with the repository's exact address.
- **Export** (the one path, 1 Nov 2026), in the Administration card (Full level) of a workstation (launcher) or of a device set up on a repository: the
  button "Add a pilot" (below) opens a panel that asks the pilot's trigram and the address of the published app (this one when it is published
  over https, else the last one given, kept in `localStorage` `sogFrame:appUrl`), then "Prepare" (the three forms of one configuration, said as such above them):
  `sog-config-<TRI>.json` is downloaded, and the link `<app>#settings?config=<z + base64url of the deflate-raw JSON>`
  (`j` + base64url of the JSON where the browser cannot compress) is shown with "Copy the link". A local address is
  flagged: it opens only on that workstation.
- **Administrator's steps** (GitHub; the GitLab steps are those of « Add a pilot »), listed under the three forms: invite the pilot's account on the repository
  (GitHub: Write role, link to `https://github.com/<repo>/settings/access`; GitLab / framagit: Developer role, link to
  the project's members page), export, then send the link or the file, or show the **QR code** of the link
  (`frame/lib/qr.js`, below the link). The link carries the configuration without its how-to (rebuilt from the template
  at import), so the code stays small (about version 15).
- **Import** (the one entry, 1 Nov 2026): "Join the airline…" at the top of the Access card (always: there is no separate "Import a configuration…"),
  the link (`#settings?config=…`, or the QR code, which the phone's camera reads and which opens that link), and card 3 of the first-start tutorial
  (`#settings?join=1`; `#settings?import=1` opens the same screen). The assistant without a configuration (§ 7) offers, on one screen, a
  field to paste the link (the whole address, or only its `config=` value) and "Choose the file…". The file or link is read
  (256 KB at most, decompressed too) and checked: another schema, a missing trigram or an invalid field is refused with
  a message, nothing changed; only the known fields are kept. A valid one starts the assistant (§ 7).
- **Access the configuration would set**: on a launcher, `data/` already following that repository — nothing (no token
  asked); another repository — not changed, said; no `data/` or a folder without git — clone or take-over by the
  launcher (`/__setup/clone` or `adopt`, user `x-access-token` for GitHub, `oauth2` otherwise, the token as secret,
  remembered; the launcher may ask for confirmation in its window); without a launcher — the device's GitHub transport
  for a GitHub repository ("Test" first; another access already set is replaced only after a question), nothing for
  another host (said: apply it on a workstation).
- **The token a GitLab pilot pastes** is a project access token the administrator created (§ 3 « Add a pilot »: role Developer, scope `api`,
  90 days advised, 365 at most). Before it is accepted (Join, Access card) the page asks the instance who it is (`whoami`): a personal token,
  an expiry missing or beyond a year, rights beyond the transport's are said (§ 7); the token never goes in a configuration, a link or a message.
- **The how-to** of the token starts with the account sign-up (`https://github.com/signup`, or
  `https://<host>/users/sign_up`) and, for GitHub, the invitation to accept (`https://github.com/<repo>/invitations`);
  it is shown wherever the token is asked, in the device's language, falling back to French.

- **Add a pilot** (§ 10.36, the Administration card, `panel: addPilot`, `admin.js` `addPilotPanel`; shown where the export is, same
  `env.xsrc`). For a beginner administrator whose pilot has nothing: one panel from the trigram to the message. Fields: the trigram
  (2–5, A–Z0–9), the pilot's name (optional, only to greet), the language of the message (a select fr / en / de / es, the
  screen's by default) and the app address (as the export). « Préparer » draws, on the same panel: (a) **the configuration link and
  file** of the export, the same function (`makeConfig`, `SogConfig.build`; its outputs: the file, the link, « Copier le lien », the
  QR code), the provider the real repository's, never forced; (b) **the administrator's steps**. For a GitLab repository
  (`SogConfig.kind(xsrc) === 'gitlab'`): with a launcher, a link « Créer son jeton » to `#pilot-tokens?tri=<TRI>` (the
  launcher creates the project access token with the administrator's own, and the screen says when that token is missing; the screen
  fills its trigram field from the address) and, folded, « À la main, sans le lanceur »; without a launcher, the manual steps, open:
  the direct link `<project>/-/settings/access_tokens` (`SogConfig.webUrl`), the values to type (Token name = the trigram;
  Expiration date = today + 90 days, written as a date, 365 days at most, never without one; Role = Developer; Scopes = `api`,
  not `write_repository`: the transport uses the REST API), « Create project access token » then copy the token at once (GitLab shows
  it once), the data branch must let Developers push (Protected branches: « Developers + Maintainers », force push off, else 403),
  how to revoke (Settings › Access tokens › Revoke, on the trigram's line), and the token is sent apart from the message, never
  with the link. For a GitHub repository the steps are today's export steps (invite, create, send), unchanged; (c) **the message to
  send**, in the chosen language (a read-only text and « Copier »): the greeting (with the name if given), the app address, the
  configuration link, « open this link, then paste the token I send you separately ». **Never the token**, in the link or in the
  message. The panel writes nothing more than the export (no document of its own, no token handled); the message rows are read
  by the language chosen, not the screen's. Cases A67 (GitLab, no launcher), A68 (GitLab, a launcher: the link, the screen's
  trigram), A69 (GitHub).

## 6. Administration links (`frame/settings/admin_links.js`, `window.SogAdminLinks`)

- **A declared list**, depending on no module: `{ id, href | act | panel, primary, where, title, text }`, texts in four
  languages. **Every entry is drawn as one button** (rule 18): `href` a link styled as a button, `act` an action of the card,
  `panel` a button that folds open the panel of its line (`edge`, `addPilot`, `remote`, `keys`, written by the settings files;
  a line whose panel is empty is not drawn), `primary` the accent
  colour of the administrator's own pages. `where`: `app` (everywhere), `bench` (a bench or demonstration page served by the launcher: a link only on a
  workstation with a launcher, otherwise a greyed button; its sentence ends with "workstation with launcher
  only"), `v2` (a V2 page of the workstation: shown only when a launcher serves the page), `launcher` (a setting of
  this computer's launcher: shown only when a launcher serves the page).
- **Today**: "Map threshold tuning" `#maps?tune=1` (read only on a phone), "Flight zone limit" (`panel: edge`), "Export a
  configuration for a pilot" removed (1 Nov 2026), "Add a pilot" (`panel: addPilot`), "Remote repository of data/" (`panel: remote`, `where: launcher`), "Airline
  API keys (IVAO, EAD Basic)" (`panel: keys`, `where: launcher`), "Data sources" `#sources` (aerodb's Sources screen, links only; `copyLink`: under its link the absolute address of the screen built from `location`, and "Copy the link"; it replaced the data laboratory `#datalab` on 28 Oct 2026), roadmap `#roadmap`, diagnostics (`act:
  diagOpen`: opens the folded diagnostics of the About card and scrolls to it); benches (`labs/design_primitives.html` left on 11 Nov 2026: `labs/` is archived, SOG-0152)
  `frame/aerodb/bench.html`, `frame/aerodb/offline_bench.html`, `frame/store/test/`, `modules/maps/test/render.html`;
  **no V2 page any more** (SOG-0166, 10 Nov 2026: `maintenance.html`, `premier_lancement.html` and `map_parser.html` buttons removed; the « Anciennes pages (V2) » screen `#legacy` lists them; case A120).
- Paths are relative to the root of the suite; pages outside the app open in a new tab, the app's own addresses in place.
- The Settings chapter's section "Administration" writes the same addresses out.

## 7. Join the airline (`frame/settings/join.js`, `window.SogJoin`)

- **Without a configuration** (the one entry of the Access card, `#settings?join=1`, `#settings?import=1`): the assistant says to paste the link received
  or to choose the file, on one screen — a field for the link (`#settings?config=…`, the whole address, or its `config=` value: read by the same
  reader as an address, `SogConfig.unpack` then `validate`) with "Start", and "Choose the file…". A link that is nothing starts nothing and says so. The QR
  code needs nothing here: the phone's camera reads it and opens the link, which lands in the assistant. Case A73.
- **One screen per step**, "Step n of m", "← Back" / "Next →": (1) the configuration received — airline, repository,
  trigram; (2) the account — "Do you already have a GitHub account?" Yes / No; No lists creating it (sign-up link, a
  simple username, verifying the email); then the username (needed to go on); (3) the invitation — give the username to
  the administrator ("Copy my name"), accept the email invitation (`https://github.com/<repo>/invitations`), a box
  "Invitation accepted" (the access can only be checked once the token exists); GitLab / framagit: added as Developer;
  (4) the token, step by step — GitHub, user's repository: the prefilled classic-token link, one year, `repo` only, copy
  at once, and the warning on its account-wide reach (also said at step 2); organisation's repository: the fine-grained
  token page, the organisation as owner, only the repository, "Contents: Read and write"; GitLab: personal token with
  `api`; the airline's how-to folded below; a box "Token copied"; (5) paste and "Test" — 404: invitation not accepted or repository not chosen in the token; 401:
  copied wrongly or expired; 403: no right — `repo` box (classic) or Contents (fine-grained); both token forms
  accepted; offline said; checked: the access is saved (another one
  replaced only after a question); on a workstation, "Clone with the token" (launcher); (6) IVAO, VATSIM, SimBrief,
  optional, saved with the trigram; (7) "Finish and synchronise" — usages, first synchronisation, airline if the
  repository has none — then "Offline data", "Prepare a flight" and the tutorial.
- **A GitLab configuration** (`SogConfig.kind(cfg.data) === 'gitlab'`, any access: the device's `github` transport, or a launcher's `clone` / `adopt`;
  § 10.36 part 3): the steps are **1, 5, 7** (`stepsFor(access, data)`). The pilot has no GitLab account and creates nothing: the
  administrator made a project access token (« Ajouter un pilote », § 5) and sent it apart from the link. No account, no invitation, no
  token to create (the GitHub steps 2 to 4, their GitLab variants are gone), no IVAO / VATSIM / SimBrief step (the pilot fills them later in
  Settings › Identity). Step 1 is unchanged. **Step 5 « paste the token received from the administrator »**: the trigram read from the
  configuration (shown, never typed), the token field, then « Test » (the device) or « Clone with the token » (a workstation), exactly as for
  GitHub. When it succeeds the step writes what step 6 wrote of the identity — `device/identity.json`, the configuration's trigram —
  and nothing else (IVAO, VATSIM and SimBrief stay the device's). Step 7 finishes as before. **The token says what it is** before it is
  accepted, on both accesses: `FD.gitlab(…).whoami()` → `{ bot, username, scopes, expiresAt }` from the page to the instance (the CSP
  allows gitlab.com and framagit.org; on a workstation the clone itself is the launcher's). `bot !== true` (a personal token) is a QUESTION,
  « Personal token: it works for all your projects; prefer a project token asked from the administrator. Continue anyway? » — No keeps
  nothing, Yes goes on. An expiry missing or more than 365 days away, and scopes beyond `api`, `read_api`, `read_repository`,
  `write_repository`, are warning lines in the step's message, not blocking. A failed reading says what a failed test says (offline,
  401, 403, 404). The same function (`tokenWarnings`, kit.js) serves the Access card (§ 3): there a personal token is a warning, never a
  question (the user alone with their own repository needs one). Cases A70, A71, A72; the GitHub steps are those of A56.
- **Kept on the device** (`device/join.json`, cache policy): the configuration (no secret), the step, the boxes, the
  account answer and the username — never the token. A settings card offers to resume; "Give up" (asks) stops it
  without undoing anything.
- **Steps skipped**: 2 to 5 (2 to 4 for a GitLab configuration: the token is pasted) when the access is not set here — the launcher's `data/` already follows this repository
  (or another one), or a host the device cannot reach without a launcher (GitLab / framagit on a phone, said at step 1).
- No screenshots of the host's own pages: the steps give its direct links and exact labels.

## 8. Files of the screen (refactor R-S9)

Card builders stay apart from their actions; no rule changes place without the case that pins it, every text stays the same
and the order of the cards does not change. Classic scripts, loaded in order by the frame (`frame/app.js` `LAZY.settings`)
and kept by its service worker (`frame/sw.js`), each one registered in `window.SogSettingsParts`.

- `settings.js`: the screen. `render` reads the context once (`env`: identity, usages, launcher, access, preferences, the
  remote of `data/`, level, card asked by the address), routes to « Rejoindre la compagnie » when the address asks it, puts
  the cards in their order, places the page, paints the live state and hands every gesture to `actions.js`; it builds no card
  of its own.
- `where.js` (SOG-0926): the data card — the usages block (`usagesBlock`, also read by `launcher.js`), the repository, the branch and the token line (`accessHtml`), and the doors that open what is closed (`editRepo`, `editToken`).
- `cards.js`: the device's cards, one builder per card (`(env) → html`, empty when the card is not shown at that level or for
  that address): refused configuration, join to resume, V2 import, identity (with the entry « Rejoindre la compagnie… »), level, design, backup, offline data, IVAO account, weather key, Little Navmap sheets. It draws only: no listener, no write, no call to the launcher.
- `actions.js`: the gestures of the screen. The click dispatcher and the field listeners (design, tone, level, usages,
  files), the backup's export and import, a configuration file picked; it draws nothing but messages and asks `render` again.
- **`render` in pieces (lot 2)**: the configuration and Join routing (`?config=`, `?join=`, `?import=`), the placing of
  the page and the live painting of the offline zones (`paintZones`) are functions of their own in `settings.js`, called by
  `render` in the same order; the card builder of the V2 settings is `v2Import`, no longer the name of `env.v2`.
- **Shared texts (lot 2)**: one key per meaning. A row used by two files or more lives once in `kit.js` (`T`, the shared
  table `window.SogSettingsT`) and the files read it from there; `join.js`, `devices.js` and `pilot_tokens.js`, which have
  their own table, read the shared rows from the kit too. Two keys are one meaning when their rows are equal in the four
  languages (checked by a script); equal in French only, they stay apart (« Reprendre » the assistant is not « Reprendre »
  the V2 settings in English). A key of the shared table is defined in one file only: today a key defined twice is decided by
  the load order (the last file wins), so the merged row keeps the text the screen shows now. The cases that read a text
  with `tx(file, key)` follow it to its file and key.
- The other parts are unchanged by this lot: `kit.js` (helpers and shared texts), `launcher.js`, `access.js`,
  `diagnostic.js`, `admin.js`, `groups.js`, `config.js`, `join.js`, `admin_links.js`.
- `space.js` (SOG-0903 line B, case A506): the read-only line « On this workstation (launcher) » of the Offline data card, from the verb `base/space` (with a launcher only; silent otherwise); sizes are written by `SogSettingsKit.size` (binary units, no-break space), the only size function of the cards.
- `jobs.js` (SOG-0916, cases A512 and A513): the « Launcher jobs » card (group « Device », a workstation with a launcher only, never a paired device), read from `GET /__setup/regen/list` every 3 s while it is on screen, drawn only when it changes, the line `ctx.jobsRow` of the State card (« 4 running · 2 waiting », leads to `card:jobs`); the « × » (a question for a clean job, the stop at once for a late one, none for a job that cannot be cut), « Cancel all » from two jobs; `author` in every cancel; the words and the revalidation are `frame/lib/jobs_view.js`.

   **« Reprendre cette compagnie »** (SOG-0235; case A144): when the code typed at step ① has its folder (`airline/<code>/settings.json`) but the airline is missing from the list, the message says so and a button « Reprendre cette compagnie » (`companyAdopt`) puts it back in `airline/index.json` — **only the index is written** (the name read from the folder's `settings.json`, as text, 60 characters), the folder is left as it is — instead of « choisissez-en un autre ».
- **23 Dec 2026 — Offline data at every level** (the ergonomist, through the relay; Features' finding: the full-storage note of the frame and of the report says « Libérez de la place dans Réglages › Données hors ligne » while the card was not drawn at Discovery, the level of a new device): the card is drawn at every level, with all its content (the gauge of the storage, the zones with « Garder » / « Libérer », the base block); it takes its place in the flat Discovery order (after Synchronisation), which stays at seven cards at most (Synchronisation and Backup never both: the Backup card is Full-level only when an exchange is ticked). The manuals (frame/help and frame/settings/help, four languages) and case A27 follow.

## 9. Full backup of the device (design, beta 1; Q-0450) — LOT 1 BUILT (29 Dec 2026); the decisions of the ergonomist and of Sécurisation, 23 Dec 2026

**Why.** The Backup card (§ 3 item 5) saves `FrameData.dump()` only: the frame's documents. What the V2 pages keep in the browser (missions changed and not yet saved, drafts, tables, preferences) is outside it, and « Tout réinitialiser » (`frame/lib/device_reset.js`) erases it. Its « Enregistrer d'abord » therefore leaves for the V2 page Settings › Maintenance › Full backup (level Full), an exception to the levels accepted for the alpha 7 only (Q-0450). This section is the V3 backup that replaces that detour. It is THE framing (the ergonomist, 23 Dec: Frame's own framing is not a second document).

**What it takes**, by a registry written in ONE place (`frame/settings/backup_registry.js`, a plain list, no logic). Every key of the reset's `KEYS`, every database of its `DATABASES` and every prefix of its `PREFIXES` has exactly ONE class there; **the default for anything the registry does not name is « never saved »**.
- `work` (saved): the user's own work that no repository holds (drafts, missions changed in this browser, the mission registers and ledgers, the planning, the flight in progress, the lists typed by the user) and the databases that hold such work. The frame's documents (`sogFrame`) go through `FrameData.dump()` as they are, with their own rules (§ 3 item 5).
- `preference` (saved): level, design, language, view and column settings, filters, the last family.
- `derived` (never saved, rebuilt from the workstation or the network): caches, probes, counters, copies of a base of the workstation.
- `secret` and `session` (never saved): tokens, keys, `device/keys.json`, `githubData:*`, the send key, the session and the hand-over between two pages.
- `place` (never saved): what names a place on this computer (a folder, a path, a host name, a folder handle); the file says only the class of the origin, `exclusive` or `shared`.
- `unsorted` (never saved): the writer could not be read with certainty. Each one is a task, and a ceiling case counts them so the list cannot grow; none is saved by guess. **A doubt is a `secret` or a `place`, never a `work`.**
A key or a database that the reset's registry has and this one does not is a RED case (the same rule as K2314): the backup cannot forget a new key silently, nor save a new secret.

**Never in it, whatever the class**: a token, a key, a password, a path of the workstation, the workstation's `data/` (the user's; never in a browser backup, never touched by the reset), reference bases, service workers and caches. **No copy to `data/`, ever** (the ergonomist, 23 Dec). A saved value that looks like a secret is dropped and counted (see Sécurisation 6 below). For EVERY saved key the registry says whether its value can carry an identifier and which fields are stripped (`strip: ['field', …]`; the keys to read first: `missionReportingConfig:v1`, `cpcoAccess:v1`, `suiteSetup:v1`, `plannerHandoff:v1`); a key with no class is not saved, and in doubt it is a secret.

**Format**: ONE JSON file, **JSON only** — no reading of V2's YAML (`defa_local_store.yaml`: one more parser on an untrusted file), no ZIP, no encryption. The name is the one `dump()` already gives, `sog-appareil-<tri>-<date>.json`. ONE schema name, `sog-device-backup/2` (an old file `sog-frame-export/1`, with no `local` and no `databases`, is still read as its `frame` section only): `{ schema, createdAt, release, originClass, frame: <the dump>, local: { <key>: <string> }, databases: { <name>: { <store>: [rows] } }, manifest: { counts, sha256 per section } }`. The bounds (file, number and total size of the `local` keys, rows per store) are MEASURED on a dense INVENTED set of the bench, never on the user's device (the ergonomist, 23 Dec); a device over a bound says so and the file is not written.

**Gestures (LOT 1; the mock-up on the real screen, read by the ergonomist, 23 Dec).** ONE verb for ONE gesture, everywhere **« Sauvegarder »** (the same in the Backup card and in the box of « Tout réinitialiser »; it replaces « Exporter » and the earlier « Enregistrer »; « Sauvegarder cet appareil » stays the title of the card). « Importer (fusion)… » becomes **« Reprendre une sauvegarde… »** (that the take-back ADDS and overwrites nothing is said at the next step, before the user validates). The states of the card are STATES, in ORDINARY INK: no block of colour, no orange, no green. « Changes not yet saved » is the ordinary state between two automatic passes. The ONLY warning is the failure of an AUTOMATIC save: a floating note, once (« La sauvegarde automatique n'a pas pu s'écrire : le dossier n'est plus accessible. »), then the card says it in ordinary ink with its way out « Choisir un autre dossier… ». The card says: « Jamais sauvegardé. Vos missions et brouillons ne sont gardés que dans ce navigateur. » and « Aucun dossier choisi : « Sauvegarder » télécharge le fichier. »; then « Dernière sauvegarde : {date} · {n} missions, {m} brouillons. » and « {k} modifications depuis. » (or « Rien de nouveau depuis. »). The folder is on its own line (« Dossier : {name} »), the checkbox « Sauvegarder automatiquement (toutes les 5 min, s'il y a du nouveau) » on ITS own line. ONE counter: `defaLocalStore:pending`, written today by the V2 pages only, read STRICTLY like the reset's `unsavedMissions` (an integer from 1 to 1 000 000, anything else says the generic sentence, never silence) and set to `'0'` by a successful « Sauvegarder », untouched by a failure; the date and counts of the last backup are `lastBackup` in `device/settings.json`; no second counter. In the box of « Tout réinitialiser » the result of a gesture is said where it was made, with the result styles the frame ALREADY has (`.f-msg[data-kind="ok"|"warn"|"err"]`, `frame/design/primitives.css`), never a colour set by hand: « Sauvegarder d'abord » is the principal button (blue) and saves IN PLACE, without leaving the page and without a level exception; state C says « Sauvegardé à 14:32 : rien n'est perdu. » and the red button becomes « Tout réinitialiser » again; state D, a failure, says « Rien n'a été effacé. » with « Choisir un dossier… » and « Télécharger ». The detour through the V2 page of K2331 is removed; the V2 ZIP « Sauvegarde totale » is out of this lot.
**LOT 2, after**: a folder chosen ONCE by an explicit gesture (« Choisir un dossier… », File System Access API), a NEW one (not V2's), a silent automatic save only into it, only while the counter is above 0, when the page is hidden and every 5 minutes, always said on the screen (the date of the last save in the card) with a switch to turn it off, never an automatic download; the previous generation kept as `…prev.json` so that a failed write never leaves nothing; the screen says the NAME of the folder, never a path. Without the API (Safari, phones) the gesture downloads. Cases that play a download or a picker are Essais'; the builder and the parser are pure and the folder is a stub.

**Restoration**: **merge only** (a replacement is not offered for this file), through the Backup card's « Importer ». Everything is checked BEFORE anything is written, and the loaded file is UNTRUSTED (type, bounded size, closed schema):
1. the closed list of paths in `FrameData.load` is corrected by V3 Frame BEFORE this backup, as a separate commit with a red case first (the hole is today's, in « Importer »); this section relies on it;
2. the SHA-256 DETECTS a damaged file, it does not authenticate it: a file written by someone else carries a right hash;
3. the databases are in the `work` class, with a closed schema and bounds per store and per row;
4. the number of `local` keys and their total size are bounded;
5. `file.size` is read before `text()`, `JSON.parse` runs in a `try`, no `eval`, no `innerHTML`, a string is drawn as text;
6. the VALUES of the `work` keys are checked for secrets (a token shape, a private key, a URL with credentials): such a key is dropped and counted; in doubt, it is a secret;
7. a merge touches `work` and `preference` only; **the trigram is never taken** from a file; a key not in those classes of THIS build's registry is dropped and counted in the note (a file cannot plant a token, a `sogFrame:` key or a path);
8. K2533 plays trapped files (below).
A merge keeps what is newer on the device. `FrameData.load` in merge mode queues writes to the repository (R5, § 2.7 point 5): Sécurisation examines it before the build. After a restoration the page offers to reload.

**Cases** (K2530–K2538; K2539 is taken by the join lot): K2530 the registry classifies every key and database of the reset and the registry is complete (green); the button « Sauvegarder » on the card comes with its screen; K2532 no fabricated secret, path or host name reaches the file; K2533 trapped files (an unknown key, a `sogFrame:` key, a wrong hash, a newer schema, a size bomb, a token inside a `work` value, a foreign trigram) are refused or dropped and nothing is written; K2534 a round trip on a device with a draft and a pending mission gives the same state; K2535 « Sauvegarder d'abord » leaves the page and the level as they are and says state C, a refused write says state D; K2536 the bounds, MEASURED on a dense invented device (500 missions and 1 500 reports: 1,6 Mio of values; 2 000 missions: 6,4 Mio; a browser's storage stops at 5–10 Mio per origin): a value up to 8 Mio, 12 Mio together, 32 Mio for the file; over a bound NO file is written and the screen says so (the ceiling of `unsorted` is in K2530).

**Lot 1, as built (29 Dec 2026; the ergonomist validated the framing and kept every word of this section).** `backup_screen.js` (Settings; `SogSettingsParts.backup`) draws the lines of the card (`statusHtml`: « Jamais sauvegardé… », or « Dernière sauvegarde : {date} · {n} missions, {m} brouillons. » and NO counter line « depuis » (the ergonomist, 30 Dec 2026: `defaLocalStore:pending` is written by the OLD pages only, so « Rien de nouveau depuis. » read from it was false for a pilot who writes in V3; the line returns in lot 2, computed from the V3 documents, see § 9 « THE LINE « DEPUIS » »; K3395)) and runs the two gestures; `backup.js` builds, reads (`read`: the size first, then `parse`, then the plan) and takes back (`take`: the frame FIRST by `FrameData.load` in merge mode, then ONLY the keys that are missing, the plan redone at that instant, a key the storage refuses counted). « Sauvegarder » replaces « Exporter » and « Reprendre une sauvegarde… » replaces « Importer (fusion)… »; the question before a take-back says that it adds what is missing and overwrites nothing, with the two counts; the note after it says how many items were ADDED and offers « Recharger ». Refusals write nothing, not even `lastBackup`: a damaged file (`hash`), a file of a newer version (`newer`), and any other file (the existing sentence « n'est pas une sauvegarde d'appareil SOG », which also covers a file over the ceiling). The two buttons refuse each other's file by a closed cause: « Remplacer par un fichier… » given a full backup writes nothing and says « Reprendre une sauvegarde… » takes it (`kindOf`); « Reprendre une sauvegarde… » given the OLD file of the frame (`format: sog-frame-export/1`, no registry, no databases) says so in its question and takes it for its documents only, in merge mode. The numbers of the line are those of THIS browser: `lastBackup` ({ at, missions, drafts }) is in `device/settings.json` (policy `cache`, never synchronised), written only after a successful « Sauvegarder », which also sets `defaLocalStore:pending` to `'0'`. The missions are the mirror `missionRegistry:v1` (kept by the V2 index up to 2 Mio) AND, from the LOT 2 (30 Dec 2026, framed with Sécurisation before the code: C1–C6), the base `defaIndex` (class `work`): ONLY its stores `missions` ({ k, m }) and `meta` (the row of key « missions ») enter the file, by a closed schema (`cleanIndex`: `k` text ≤ 512 coherent with `m.id` — « ~… » without id; `m` a plain object ≤ 256 Kio, depth ≤ 12, no `__proto__`/`constructor`/`prototype` key at any level, `folder` a RELATIVE path ≤ 260 without `..`, drive, UNC or leading slash, no secret or place in the other values; a row out of schema is dropped and counted, never corrected); the store `reports` (the reports, « comptes rendus »: a report can exist ONLY there, Features, 30 Dec) enters the file the same way — a row `{ key, pos, family, year, missionId, mission, date, m }` whose `date`, `year`, `missionId` and `family` AGREE with the report `m` (≤ 512 Kio, same rules as a mission sheet), `pos` a whole number ≥ 0 — with the meta row « reports » (`updatedAt`, `legacyImported`; `sig`, the signatures of the sources, is DERIVED and never enters, K3426); `availability` (a copy of the reason of an unavailability, private to the device), `assignments`, `files`, `readMarks` and any unknown store or `meta` key NEVER (K3422, from the build and from a file with a right hash). WHAT THE LINE COUNTS (the ergonomist, 30 Dec): what the V3 WROTE, counted on the DOCUMENTS of the file (`frameCounts`, once per path, copies and writes that wait, never a deletion): the mission files `missions/<folder>/<ID>/mission<ID>.yaml` (not the registry, the assignments or the other files), the reports `cr/reports/…`, the drafts `cache/missions/draft_….json` — « Dernière sauvegarde : 24/12/2026 · 2 missions, 3 comptes rendus, 1 brouillon. » — then, in a sentence of its own and only when there is something, what the OLD pages held (the mirror `missionRegistry:v1`, `missionEditDraft:v1`, the base `defaIndex`): « Des anciennes pages : 5 missions, 1 brouillon. » (`lastBackup` = `{ at, docs: {missions, reports, drafts}, old: {missions|null, drafts}, seen?, big? }`; the shape of lot 1 says the date only). THE LINE « DEPUIS » (the ergonomist, 30 Dec): it compares the documents of the V3 as the frame holds them now (`FrameData.cached`, once the card is drawn: `fillSince`) to the FINGERPRINT that the backup took (`seen`: `{ path: "<instant>:<bytes>" }`, `docStamps`; none over 5 000 documents or in a backup of before): « Depuis : 1 compte rendu, 2 missions à sauvegarder. » when it sees something in these THREE kinds (a zero is never said; a document that is gone is not counted), and NO sentence otherwise — nothing seen, or no comparison possible (`sinceCounts` → null): NEVER « Rien de nouveau » nor « Aucune… » (the ergonomist, 30 Dec: the file carries other documents too — aircraft sheets, fleet, flights — that the fingerprint does not follow yet, so a « nothing » would reassure a pilot who changed them; `data-done` says the computation ended). NEXT TRAIN (the ergonomist): the fingerprint of EVERY document the file carries, « Rien de nouveau depuis. » proven for all, and « Depuis : d’autres éléments à sauvegarder. » for a change outside the three kinds (a built version is on the branch `v3-settings-since-full`); the counter `defaLocalStore:pending` is no longer read for it (K3430, K3397). The old pages hold a base that does not exist on this device: the question and the note say « des anciennes pages » — « … n’ont pas été reprises sur cet appareil : elles restent dans ce fichier. » (no « seconde fois »: it would never work); the refused write keeps its own sentence. « Les missions des anciennes pages ne sont pas dans ce fichier. » (`old.missions: null`) is never said when the missions of the V3 are in the file. A store of the old pages that is too big (50 000 rows, or what would make the file go over 32 Mio: the reports first, then the missions) is left out ALONE and said, « Les comptes rendus des anciennes pages ne sont pas dans ce fichier : ils sont trop volumineux. » / « Les missions … : elles sont trop volumineuses. » — the backup is never refused for it (K3395, K3423, K3427; K3428 proves the round trip of a V3 mission, report and draft). THE REPORTS OF THE OLD PAGES ARE CARRIED, NEVER RESTORED (the ergonomist, 30 Dec, second answer; (B) cancelled): `reports` of `defaIndex` is the store of the registry of the V2 (`MissionLedger`, old pages only), and the reports of the V3 are DOCUMENTS `cr/reports/<year>/<n°>.json` (module `report`, `writes` without policy), which `FrameData.dump()` already puts in `frame.docs`/`pending` and lot 1 takes back like any document; so the file carries the old ones as they are (nothing is lost), the take-back writes nothing into `reports`, the question says it BEFORE only when the file holds some (« Les comptes rendus des anciennes pages ne sont pas repris : gardez ce fichier, ils y restent. »), the note of the end says it again (WARNING note) and the line of the last backup does NOT count them. Should a merge ever be written, it must RECOMPUTE `key`, `pos`, `year`, `missionId`, `mission`, `family`, `date` from `m` and `sig`, take only `m` from the file, ignore or union `legacyImported` and never remove from it (Sécurisation). The take-back is ADD ONLY into the EXISTING base (K3423): `defaIndex` is opened WITHOUT a version and aborted on `upgradeneeded` (the frame never creates or upgrades it; a base without its two stores is not written; what is known BEFORE is said BEFORE (the ergonomist, 30 Dec): the question does not count those missions and adds a paragraph, « Les missions de ce fichier ne seront pas reprises sur cet appareil : gardez ce fichier, elles y restent. »; the take-back asks NO gesture of the pilot — a page of the V2 cannot be a step of a V3 screen (the ergonomist, 30 Dec) — and never creates the base: the V3 never opens it (Création de missions: only `shared/data_index.js`, loaded by the V2 pages, creates it; the missions of the V3 are data files `missions/…` in the frame base), so a pilot who never opened the V2 has nothing in it and loses nothing; the note of the end is the sentence of the refused write, one sentence for both failures, as a WARNING note), ONE readwrite transaction on `missions` and `meta` (all or nothing: a refused write leaves the missions unwritten and the rest restored, with its own WARNING note: « … cet appareil n'a pas pu les enregistrer. Le reste est repris ; vous pouvez reprendre ce fichier une seconde fois. », K3425; only a `ConstraintError` of `add` is ignored, any other error aborts the transaction), `add` never `put` (a key that is there keeps ITS content), no `delete`, no `clear`, a ceiling of 20 000 rows added by a take-back; `meta`: `order` = the existing then the new keys, `updatedAt` = the time of the take-back, NEVER the file's (C5: a far date would stop V2 from adopting a more recent copy). The question counts the missions to add with the keys. Browser case K3424. `reports` stay out until Features says whether a report can exist only in the index. Until the lot is on a device, a backup never says « 0 missions » when there are some (the ergonomist, 29 Dec): when the copy is not in the file (withheld, or removed by the index over 2 Mio and the base holds some, or in the doubt: `missionsOut`), `lastBackup.missions` is `null`, the line says « Les missions de cet appareil ne sont pas dans ce fichier. » in place of the number, and a warning note says it after « Sauvegarder » (case K3420); the manuals say the limit in one sentence. « Remplacer par un fichier… » stays, out of this lot, and is removed with the lot 1 bis (« Sauvegarder d'abord » in the box of « Tout réinitialiser », `device_reset.js`). Cases: K2530–K2534 and K2536 (the registry, the file, the traps, the round trip, the bounds; they play in node and are static), K3395 (the lines and the counter, in node), K3396 (the read and the take-back, in node), K3397 (the screen, four languages, 390 and 1280), K3420 (the missions that cannot go in the file), K3421 (the reason of an unavailability of Coordination, `device/availability/`, never in the file nor taken back). The ergonomist's retouches (30 Dec): the opening sentence of the card says « Vos données ne sont gardées que sur cet appareil », a zero is never said (no « 0 brouillon », no « 0 mission »), the question of the take-back ends with a paragraph when the file carries documents that go to the data repository at the next synchronisation (the number is a ceiling: `toRepository`), its button says « Reprendre » (not « OK »), and the counts say « éléments », not « éléments du navigateur ». A file read applies the strip of the registry (`returnUrl`, `trigram`) like the build does (Sécurisation C1, 30 Dec: K2533).

**Lot 2, the question of the take-back and the origin of the file (30 Dec 2026; the ergonomist's words).** The question's counts for the documents of the frame are those of the **rehearsal of the frame** (`FrameData.load(frame, { mode: 'merge', dry: true })`, 30 Dec 2026; `rehearse` in `backup_screen.js`): the same decisions as the real take-back, so the same counts as the note of the end — added = « à ajouter », updated = « à mettre à jour » (the file's copy is newer: replaced), kept = « gardé(s) tel(s) quel(s) » (the same text, a write already waiting here, or a copy here that is not older), conflicts = « conflit(s) passé(s) » (EN « past conflict(s) », DE « Konflikt(e) von früher », ES « conflicto(s) anterior(es) », the same word in the question and in the note of the end, because « 3 conflits » before the take-back would read as « it will create three »; the records of past conflicts that the file carries and this device does not list yet: ADDED to the list of conflicts of this device, nothing replaced, nothing queued); the line reads « 1 élément à ajouter, 2 à mettre à jour, 3 gardés tels quels, 1 conflit passé. », the zeros left out, the first count takes the word « élément », the conflicts last; nothing to add nor to update: « Rien à ajouter ni à mettre à jour : 3 gardés tels quels. ». It replaces the 30 Dec rule « compare the TEXTS, never say « plus récent » », which held while the question did not know what the take-back would do (the ergonomist, 30 Dec 2026). Nothing is written or queued; a PROBE with an empty file comes first, and a frame that does not answer `dry: true` never gets the real file (it would be taken back before the question): no count then, the total is said. « N éléments à renvoyer au dépôt… » is the EXACT number of writes the rehearsal queued (nothing when none; « Jusqu'à N » only without a rehearsal, where the total of the file is a ceiling). A no-break space follows each number of the line of counts, of that sentence and of the word of the conflicts (a number alone at the end of a line was seen in German). The question no longer reads the dump of the device (the trigram of the pilot is the identity of the page). Skipped items are counted by the rehearsal but have no word in the question. `read` returns `origin`, the trigram that the file declares (`frame.trigram`, form `[\w.-]{1,16}`), to SAY it only, never to take it back (`dropTrigram`): when both trigrams are known and differ, the question opens with « Cette sauvegarde a été faite par XYZ, pas par vous. » and « Annuler » is the filled button (`danger`). **It is a courtesy, not a check**: the file declares its own trigram and anyone can edit it by hand (the hash is recomputed), a device with no trigram does not warn either; the protection is « Annuler » and the rules of the frame on writes. « Recharger » is offered by the note of the end only when the take-back changed something here. Cases K3434 to K3437, K3439 and K3440.
