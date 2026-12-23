# website — specification (regeneration prompt)

This document describes the V3 website module ("Website", level 2) completely enough to rebuild it without seeing its
code. Reference implementation: `modules/website/module.js` (the screen) and `modules/website/model.js` (pure); the
"record the flight" hand-off used by report is `frame/lib/website.js` (owned by this module). How the frame mounts it:
[INTEGRATION.md](INTEGRATION.md). Choices: [DECISIONS.md](DECISIONS.md). The site as V2 uses it: [READING.md](READING.md).

**As a prompt**: ask for ES modules for the frame's loader; section 6 always wins.

## 1. Purpose

Everything between the suite and the airline's website, which has no API: its flight log and its fleet brought in by
pasting their public pages, the airline setting (site address and pages), and the "record the flight" hand-off.

## 2. My flight log (`pilot/<trigram>/site_log.json`)

- Paste the website's "Log des vols" page (the clipboard's HTML first — table cells and aircraft links —, else the
  copied text with tabs, else CSV with recognised headers, else JSON); "Paste from the clipboard" reads it directly.
- Rows (V2 `defa_log.js` rule): `{ date, time, durationMin, trigram, callsign, registration (with the nationality
  dash), type, variant, dep, arr, mission, siteId }` (`siteId`: the aircraft id of the site's link, when the HTML has it).
- Only my trigram's rows are kept (no trigram: said, nothing read). Key: date, time, callsign, registration, trigram;
  a pasted row replaces the same kept row; kept rows absent from the page stay (the page shows part of the log).
- **Preview before writing**: new, changed, unchanged rows and the other pilots' rows ignored, the new rows listed;
  "Save" writes the record whole `{ schema: 1, updated_at, by: 'website', entries }` (flightlog SPEC § 3), "Cancel"
  writes nothing.

## 2 bis. One folder per airline

The airline files are those of the **current airline**, in the folder the frame gives (`ctx.airline.root`, Frame 5c9a908fd9: `airline/`
for `default`, `airline/<code>/`, `pilot/<TRI>/airline/perso/` for « Personnel »): `settings.json` and `fleet.json` there, never a fixed
path; my log stays `pilot/<TRI>/site_log.json`, per pilot. Switching airline re-reads the three cards; a read, a preview or the typed Airline
card of the other airline is dropped and said (« La compagnie a changé… », the module's words: the frame has none). « Personnel » has no
site (`tools/company_site.code_fault` refuses `perso`): its site field is off, « « Personnel » n’a pas de site de compagnie. » under it
(the module's words: the frame names « Personnel » in Settings, never its site). `meta.writes` names its files, never a folder (least
privilege): `airline/settings.json` and `airline/fleet.json` (`default`: exact paths, a star needs a segment), `airline/*/settings.json` and
`airline/*/fleet.json` (the frame's star is ONE path segment), `pilot/*/site_log.json`, `pilot/*/airline/perso/settings.json` and
`pilot/*/airline/perso/fleet.json`; the frame's guard refuses any other path. K2884, K2995.

## 3. Airline fleet (`fleet.json` of the airline's folder)

- Paste the "Flotte" page (HTML: operator headings and rows; text: an operator alone on its line, columns by tabs).
- Aircraft (V2 `data_admin.js` / `update_fleet.py` rules): `{ operator (spelling fixed), type, variant (A332 MRTT →
  A330 MRTT Phénix…), registration (F-XXXX), tacticalNumber, number, callsigns [], base, operational, location,
  locationAt }`; site headers and menus never taken for an operator.
- Merge: a page aircraft replaces the kept one with the same registration, keeping its extra callsigns and, same
  location, its location date; aircraft absent from the page are kept; a new location is dated now.
- Preview: new aircraft, aircraft on the page and how many change, kept outside the page, the new or changed ones
  listed; "Save" writes `{ schema: 1, updated_at, by, aircraft }`.

## 3 bis. Read through the launcher

- On the log and fleet cards, when the airline setting gives the page, **Read through the launcher** asks the page with
  `ctx.net` (GET only, never a login): on a workstation the launcher relays the airline's site (frame SPEC, `net`); the
  answer goes to the same parsers and the same preview as a paste; nothing is written before "Save".
- Offline (the device has no network): said, the button stays. Any other refusal — the frame's 503 marked unreachable,
  or a direct call that fails (no launcher: another origin) — removes the button for the session with "paste only";
  pasting stays the door on a phone without a launcher. Another HTTP status: said, paste the page.

## 4. Airline setting (`settings.json` of the airline's folder)

`{ schema: 1, updated_at, by, name, site, pages: { recordFlight, log, fleet, aircraft } }`: the site address without
a final "/", each page a path under the site (a leading "/" added) or a full address; `aircraft` may hold `{id}`.
Edited in the Airline card at every width (one path; one column on a phone: the frame's grid; K2990). The frame reads it and
gives it to every module as `ctx.airline` (re-read when it changes). The log and fleet cards link to their pages.

**The site is written by the launcher's verb only** (BUGS n° 8, decision J of the ergonomist, 23 Dec 2026): « Save the airline »
writes the other fields by the generic write (`ctx.data.put`), which keeps the `site` of the file exactly as it is written there (the
frame's generic batch refuses, whole, any change of `site`); then, ONLY when the pilot typed or changed the site — the field differs
from the stored site AND from the one the card showed (both normalised): a site changed elsewhere while the pilot typed another field
is not a typed one, it stays as stored and the card shows it —, it calls `POST /__setup/company-site` through `ctx.launcher` (`meta.launcher.routes: ['company-site']`) with the closed
body `{ site, author, code }` — `author` the pilot's trigram, `code` the current airline's (`ctx.airline.code`, taken at the click) — and the
launcher writes the site where it reads it and confirms its host; answer `{ ok, host, head, warning? }`. Site unchanged: no call.
**To confirm** (decision J; the coordinator with Sécurisation's OUI and its additions, 24 Dec 2026; K2991-K2994): the card reads
`GET /__setup/sites?code=<code>` (public `poste`; `meta.launcher.routes` `sites`) and keeps its `company` line only — `{ host, confirmed }`,
nothing of the rest of the view (the sites allowed on this workstation), not even in memory. A site shown whose host the launcher has
not confirmed for this code, and whose ASCII form is the field's, is « to confirm » — a state, not a wrong entry: no `aria-invalid`, the
field described by the sentence (`aria-describedby`) —, « À confirmer, vérifiez l’adresse : {site} » under it in ordinary ink (the colour of
the form's labels, not the grey of the helps) — {site} the name as the LAUNCHER will read it, with its ASCII
form when they differ (an IDN) —, and the button says « Enregistrer et confirmer le site » (`TX.saveConfirm`, cited by the frame's sentence,
compared by its case A129). In that state the click sends `company-site { site: the field exactly, author, code }`, even unchanged, and
writes no other byte when the other fields are unchanged; the label and the state follow the launcher's answer (read again), never the
typing. A site IDENTICAL to the file writes no byte (the verb rewrites the same text; Sécurisation); a Unicode site already stored is
normalised ONCE, to its `xn--` form, by the first click that sends it. Confirmed, or another host at the launcher, or no answer: decision J
(an unchanged site is not sent). A paired device (local network,
relay: `ctx.needSiteConfirm().here` false, Frame d5252ea65e) never confirms: a site shown, its field is off with the frame's sentence.

**Removing the site** (BUGS 9f018ece37; K2881): the pilot empties the field of a site shown → `site: ''` (the empty string, never null nor
left out); the launcher takes the field out of the setting and forgets the confirmed host; `host: ''` → the field stays empty, the pages
of the site are no longer read or linked, and « Site de la compagnie retiré. » is said once instead of the save. An empty field with no
site shown sends nothing. Same conditions as a new site (a launcher, a trigram).
**Why the site cannot be saved here is said BEFORE any gesture** (the ergonomist, 24 Dec 2026; K2880): one function, two causes, the
launcher first — no launcher serving the page (the words of `ctx.needLauncherText()`), then no trigram (`ctx.needTrigram()`: « Indiquez
votre trigramme : Réglages › Identité », a link to `#settings?card=identity`); the frame's words, read, never copied (Frame baa3e92d58). The site field is then off, the cause under it in ordinary ink; it follows `frame-launcher` and the trigram.
The other fields are saved as before, no call is made, no refusal is said. The field takes 2,048 characters at most (`maxlength`: no
absurd body; the module never cuts the text, the launcher validates). A refusal (an HTTP error, `ok: false`) is said by `faultWords` with the action
« L’enregistrement du site de la compagnie » (never the launcher's message); no answer is the launcher gone, said by the frame's own
note (`ctx.sayLauncher('down')`), and without a launcher `ctx.needLauncher` says why; nothing is said to be saved, the typed site stays
in its field and the next « Save » sends it again. A success is said as before; a
`warning` is said by the frame's words (`warningWords`, one information note), an unknown one not at all. The `head` given (setting as
removing) is handed to `ctx.data.adoptHead` (Frame e1a5821432): the copy of the file follows the verb's commit, so a second « Save » of
another field does not say that the settings changed and its write leaves from that head (K2891).

## 5. Record the flight (`frame/lib/website.js`)

`flightFields(mission)`, `recordPage(airline)`, `recordUrl(airline, fields)`, `copyLine(fields)`, `BOOKMARKLET`
("→ Vol"): report SPEC § 3 bis. Self-contained (its own time helpers).
- **Times sent to the site** (23 Oct 2026): the record's values go as they are, without conversion — the site's form
  convention is unchanged. A V3 report (`timeline.tz = "Z"`) therefore sends UTC times and the UTC day; an older one
  its device times (report INTEGRATION § 3 bis).

## 6. Invariants

1. Never a write to the site and never the pilot's login: the only request is a GET of a public page through
   `ctx.net` (the launcher's relay); no download by the browser on its own.
2. No address in the code: the airline setting only.
3. Nothing is written without its preview being accepted.
4. Pasted pages are data: parsed by pure functions, never executed.
5. A read that fails is said in a sentence of the module, never in the browser's text (SOG-0828): a text without the columns of a
   flight log; any other failure of the log or of the fleet; a log or a fleet **already saved** that cannot be read, which stops the
   read before any merge. Those two files are written by any pilot of the data repository: they are read bounded (an object; its list,
   50,000 entries at most, each an object; the fields the merge and the screen read are plain values, 2,000 characters at most; 100
   call signs at most); a field the merge does not read is left as it is. The detail goes to `ctx.readFailure` (the frame's
   diagnostic).
6. A « Save » the browser refuses (journal, fleet, airline) is said at once with the frame's « Travail non gardé » sentences
   (`ctx.memoryOnly`, SOG-0828): the preview, or the fields, stay in the module's memory, also when the page is left and opened again,
   until a write is confirmed or the pilot gives them up (« Cancel », or another preview).
7. What is not yet written belongs to the trigram, the data repository and the file it was prepared for (SOG-0828). As soon as
   the frame says that the trigram or the repository changed (`frame-owner`, `ctx.dataPlace`), the numbers of a read and their
   « Save » leave the screen, a held work and what was typed in the airline card are dropped, and each is said. Never a button
   left there to refuse at the touch. Before a read is written its file is read again and the merge redone from the pasted rows;
   if the numbers then differ, they are shown again, the saved log or fleet is named, and nothing is written. The airline card is
   not written over settings its fields have not seen: the first « Save » says so, a second one replaces them; changed again in
   between, it says so again. The trigram and the repository are looked at again after every such read of a file, also the
   one of « Read »: changed meanwhile, nothing is written, no numbers are shown, and no sentence follows the one that says it
   is dropped.
8. Nothing is written that would be refused at reading: the result of a merge passes the same bounds as a saved file (5), or the
   pasted page is refused before any preview. The fleet merge stays linear in the size of the two lists.
