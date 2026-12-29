# website — decisions

Memory of the V3 website module: every choice, dated, with its reason. Chat history is never needed.

- **28 Oct 2026 — the `h1` follows `ctx.titled`** (frame lot 25, INTEGRATION § 6): while the phone's header carries
  the module's title (`ctx.titled`), the module's `h1` gets `f-sr` (screen readers only), toggled again on every
  `frame-titled` event; the listener goes at unmount. Checked on 8804 at 375 px. The frame titles fuel, report and flightlog on a phone (rule 16), not website: its `h1` stays visible.
- **23 Oct 2026 — the airline arriving after the mount** (frame lot 24, event `frame-airline`): the module reads
  `airline/settings.json` again (`read`, already fetched by the frame) and redraws its cards, unless something is being
  typed in it. Bench (fake GitHub, cleared profile, new repository): the Airline card "not set" at 0.8 s, then the
  site and its pages at 3.2 s, without reloading.
- **23 Oct 2026 — times shown in UTC** (suite rule, `frame/lib/time.js`, frame lot 22): the update dates of the kept
  log and fleet ("Kept: … updated 23/10/2026 16:57Z", `fmtDateZ`).
- **23 Oct 2026 — "Paste from the clipboard" only when it can work**: without `navigator.clipboard.read` /
  `readText` (the app served over http to a tablet, frame lot 18) the button is not shown (`canPaste()`,
  `frame/lib/clipboard.js`); the paste box stays.
- **23 Oct 2026 — design lot 2 primitives** (asked by the design session): grids, columns, table, preview and terms list moved to `f-grid`, `f-cols`, `f-scroll` / `f-table`, `f-callout`, `f-dl`, the warning to `f-warn`; title sizes left to the frame. The module's own `<style>`
  only places things now; checked at 375 px and on a screen in standard, cabinet and field, day and night (no white
  at night, square corners in cabinet and field, no target under 44 px).
- **23 Oct 2026 — role taken** by the Features SOG session (also V3 fuel, report, flightlog), at the ergonomics
  session's request: worktree `E:\DEFA-v3-website`, local branch `v3-website` from `origin/v3` (fe9820ea8). Port 8792
  was found in use; trials on 8803.
- **23 Oct 2026 — lot 1, reading** ([READING.md](READING.md)), from the V2 code that touches the site; no saved page
  was read for this lot.
- **23 Oct 2026 — settled by the ergonomics session**: the five proposals accepted — the airline setting edited in
  the module (verb "Website", computer screen; no duplicate in Settings), only my rows in `site_log.json`, the airline
  fleet with V2's merge rules, `frame/lib/website.js` owned by website, paste in lot 2 and "Read from the launcher" in
  lot 3 (the relay accepting `ctx.airline.site`, to ask the frame then).
- **23 Oct 2026 — `website_handoff.js` → `frame/lib/website.js`** (commit 32c8ee833): self-contained (its own
  minutes, between and block / flight durations), report imports it.
- **23 Oct 2026 — lot 2, the module on the frame**:
  - `model.js`: V2's log parser (`defa_log.js` record and parse, HTML / tabs / CSV / JSON), fleet parser and merge
    (`data_admin.js`, same rules as `update_fleet.py`), `formatRegistration` copied (no import from report), log key
    (date, time, callsign, registration, trigram: fields the site may correct, such as the mission, stay out of it).
  - Pasting keeps the clipboard's HTML when there is some (the textarea shows the text): table cells and the aircraft
    link (`siteId`) survive; "Paste from the clipboard" reads HTML first, text otherwise; a refusal says to paste.
  - A preview always comes before a write; the log keeps rows absent from the page (the site pages its log).
  - The Airline card is a form at 980 px and wider, a list on a phone (redrawn when the width crosses it); paths get
    a leading "/", the site loses its final "/".
  - Checked on 8803 (local transport, fictitious pages): a pasted HTML log of two rows → "1 new, 1 of other pilots
    ignored", saved with registration F-HAND and site id 7; a pasted text fleet of two aircraft → operator spelling
    fixed, H145 D3 variant, F-RBAA / F-HAND; the Airline card saved `site.example.test` with normalised paths, the log
    and fleet cards then linked to their pages, and report's "Save and record on the website" became active; 375 px
    without horizontal scroll, the Airline card read only.
- **23 Oct 2026 — lot 3, "Read through the launcher"** (on the frame's lot 7: `ctx.net` relays `airline.site`, GET
  only): one button on the log and fleet cards when the page is set; the page's HTML goes to the paste path (same
  parsers, same preview). The frame cannot say in advance whether the site is reachable (without a launcher a direct
  call fails as "offline"), so the button is shown, and the first refusal while the device is online removes it for
  the session with "paste only"; a real offline keeps it. Checked on 8803: without a launcher the button disappeared
  with the message; with a relay simulated behind `ctx.net`, one GET of `/log_vols.php`, preview "1 new, 1 unchanged",
  saved.
- **Proposed, settled above** (lot 1):
  1. `airline/settings.json` `{ name, site, pages: { recordFlight, log, fleet, aircraft } }` edited in the module's
     settings screen (workstation), the frame exposing it as `ctx.airline`.
  2. The pasted log keeps only my trigram's rows in `pilot/<tri>/site_log.json`; the airline-wide aggregate
     (`defa_reference.js`) stays V2's for now.
  3. `airline/fleet.json` from the pasted fleet page, V2's merge rules.
  4. `website_handoff.js` moves to `frame/lib/website.js` (owner website); report imports it from there.
  5. No browser download of the site's pages (another origin); the launcher relay (`/__setup/net`) would need the site
     added to its list — not asked now: paste is enough and the daily V2 download stays on the launcher.
- **10 Nov 2026 — the mount stops when the page is left during its reads** (A66 red one run in two on origin/v3: « Cannot set
  properties of null (setting 'onAirline') »): `mount` keeps its own state object and, after each read, stops if it is no longer the
  current one (unmount set it to null, or another mount replaced it); nothing is set on an unmounted module, no listener added after
  the unmount. G11 (the Site's reads slowed, the page left three times during them); red before with the same error.
- **4 Dec 2026 — a read that fails is said by its code** (SOG-0828, the ergonomist; case A435): `read()` showed the browser's text
  (`String(e.message)`: « columns: date, duration, … », « Unexpected token … »). Four sentences by code: `columns`; any other failure
  (log, fleet); `kept`, the file already saved that cannot be read, found by `keptLog` / `keptFleet` before the merge. « Nothing
  readable » is unchanged. A saved file that is damaged no longer breaks the « kept » line of its card.
- **5 Dec 2026 — what is not written does not follow another trigram, repository or file** (SOG-0828, Sécurisation's refusal; cases
  A437, A438). Four defects of the two commits below: a preview held after a refused « Save » was written under the next trigram or
  repository, over that pilot's rows; a fleet held in memory erased the aircraft added meanwhile; the fleet merge was quadratic (an
  accepted file froze the page); a pasted JSON row could be written and then refused at every read. A preview now keeps the pasted
  rows with their trigram, their repository and their file, and is redone on the file as it is before writing (`mergeKept`, which
  also reads the result back). The sentences are the ergonomist's (5 Dec): the screen says « the read » and « the numbers », never
  « preview », « file » or « module »; the airline's typed fields, which are not a read, have their own, which names the card by its title and is said only when
  something typed was not saved (after the read's, when both wait). « Read » merges with the file as it is now, not as it was at the mount: the Settings open over the
  module without unmounting it. The union of call signs has the ceiling of a saved file: beyond it the page is refused, nothing is
  cut in silence.
  Sécurisation's second refusal, the same day (case A439): the check was made before the reread of the file only; a
  change during it let the old repository's fleet replace the new one. Every await on a file before a write or a preview is
  now followed by the same look at the trigram and the repository.
- **23 Dec 2026 — the site of the company through the launcher's verb only** (BUGS n° 8, decided by the ergonomist; decision J: the
  launcher reads only the host of the setting it reads, and writes it itself, `tools/company_site.py`; cases K2810–K2814, K2816):
  « Save the airline » kept writing `site` in the generic write, and rewrote it even when untouched (`https://x.test/` saved as
  `https://x.test`): a change of `site` that the frame's batch now refuses whole, the other fields with it. Now the generic write keeps
  the file's `site` as it is; the verb `POST /__setup/company-site { site, author, code: 'default' }` is called only when the typed site
  differs from the stored one AND from the one the card showed, with the trigram as author (none or ANON: no call). The second rule came
  from A437: after « the settings have changed », a second « Save » would have sent the site field drawn before the change, never typed. A refusal is said by `faultWords`, never as saved;
  no answer at all is not « pas de réseau » (faultWords `network`) but the launcher gone: the frame's own note, once (`sayLauncher`),
  which the frame says anyway when a call gets no answer. The function that calls the verb is named `companySite`: K2804 (BUGS) reads
  `saveAirline` as migrated, and its entry leaves `COMPANY_SITE_MIGRATION`.
  Without a trigram the sentence is faultWords' `invalid` one (what the verb would answer), whose « the detail is in the launcher's
  black window » is not true there: left to the ergonomist. `warning` → `warningWords` (Frame, 48fabb3a4d), an information note.
  Kept as they were: the module writes `airline/settings.json` (code `default`) whatever the current company (§ 10.38), and a site
  cannot be cleared (the verb takes an https address only).
- **24 Dec 2026 — « to confirm »** (the coordinator, the ergonomist's words, Sécurisation's OUI with (d), (f), (g); cases K2991-K2994): the click
  sends the exact value of the field, read at the click (what the pilot sees in it), and the launcher confirms the host of that value; the
  sentence above shows the name the launcher read, so the pilot sees what is confirmed; a click made for something else does not confirm
  a host that is not shown so (Sécurisation, 29 Dec 2026: the earlier wording « never the field's text » said the opposite of the code). No `aria-invalid` (the ergonomist: a state, not a wrong entry): the sentence describes the field
  (`aria-describedby`) and is in ordinary ink, not `.f-muted` nor `.f-field-say`. The paired device's sentence is the frame's (`ctx.needSiteConfirm`), never the module's. Before n° 8, a click on an
  unchanged card confirms without rewriting the setting (no `updated_at`).
- **24 Dec 2026 — the Airline card is a form at every width** (the ergonomist's OUI; case K2990): one path, the frame's grid gives one column
  at 390; the list and the sentence « Se modifie sur un écran d’ordinateur » are gone (the 980 px switch of 23 Oct 2026 with them).
- **24 Dec 2026 — one folder per airline** (the coordinator; BUGS cc7376220d and 15c08f0b74, Frame 5c9a908fd9; case K2884): the files under
  `ctx.airline.root`, the verb's `code` from `ctx.airline.code` (taken at the click, with the path: an airline switched during the write never
  receives it). The stamp of what is not written yet carries the folder: a switch drops it, with the module's own words (none in the
  frame). « Personnel »: a third cause of `siteCause`, first (never a site, with or without a launcher), new words of the module (the frame
  names « Personnel » — Settings `persoNote` — but never says it has no site). `meta.writes` widened to `airline/`: the frame's guard has
  no pattern; the module writes only `settings.json` and `fleet.json` there.
- **24 Dec 2026 — `meta.writes` names files** (Sécurisation and the coordinator; Frame 2d6ee1fea7, a star for one path segment): the seven
  files the module writes, never `airline/` nor `pilot/`. The default airline's folder is `airline/` itself (frame_data.js), and a star
  needs a segment: its two files stay exact paths. Case K2995: the guard of an adapter built from the module's meta takes these files and
  refuses the index of the airlines, a logo, another file, a sub-folder, `..`, another pilot file.
- **24 Dec 2026 — the causes read the frame's words** (the coordinator; Frame baa3e92d58): `siteCause` reads `ctx.needLauncherText()` and
  `ctx.needTrigram()`; the module's two copies (of `T.need` and of `syncNeedTrigram`) are gone — one source. K2880 runs in the four languages
  and checks that the module holds none of these words.
- **24 Dec 2026 — the head of the verb is adopted** (the coordinator, condition of train n° 8; Frame e1a5821432 / K2879; case K2891): the
  spot left for it now hands `head` to `ctx.data.adoptHead`, after a setting as after a removal. Before, the copy of the store still held the
  file before the verb's commit: the next « Save » of the name said wrongly « the settings have changed ».
- **24 Dec 2026 — removing the site** (BUGS 9f018ece37, the coordinator, Sécurisation; case K2881): the field emptied (blanks only count as
  empty) where a site was shown sends `site: ''`; the answer `host: ''` says « Site de la compagnie retiré. » (the module's words, four
  languages) once, without « Compagnie enregistrée »; the card then has no reading through the launcher nor a link to the old site. An empty
  field with no site shown is not a removal.
- **24 Dec 2026 — the cause is said before the gesture** (the ergonomist on BUGS n° 8; case K2880, K2813 changed on purpose): the missing
  trigram is not a refusal of the launcher (no more faultWords for it), and the missing launcher was found only at the click
  (`ctx.needLauncher`'s note after typing an address). Now `siteCause` gives the reason, the launcher first: the site field is off and the
  reason is under it, with existing words only — those of `ctx.needLauncher` (frame/app.js `T.need`, copied: the frame does not give them
  to a module without saying them) and those of the Synchronisation card with its link (frame/settings/sync_summary.js `syncNeedTrigram`).
  `maxlength="2048"` on the field (Sécurisation's remark on 5f23dc94fc).
- **4 Dec 2026 — a refused « Save » is said** (SOG-0828, second commit, the ergonomist; case A436): `apply()` and `saveAirline()` had no
  `catch`: nothing on screen, and the « kept » line already showed what was not written. The sentences are SOG-0606's (« Travail non
  gardé »), named after the card's title; no new word. The record is replaced only after a confirmed write.
