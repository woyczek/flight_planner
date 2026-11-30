# SOG-0573 — choosing the application by the pilot's role: state of the signed registry (read-only)

Status: **state of what exists and of what a reopening would need, 30 November 2026, nothing coded.** Asked by the user
(Q-0141, answered 29 November: reopen the signed registry, scope « role of the pilot » only, state first); the ergonomist
decides the batches afterwards. Written by Sécurisation from `v3` at `ff440d54c`, by reading the code and
`docs/technique/COMPTES_SIGNES.md` / `APPLI_AUTONOME_SECURITE.md`; no network, no data file of the user read.

## 1. What exists

| Piece | File | Lines | State |
|---|---|---|---|
| Device keys, signed envelope, canonical JSON (ECDSA P-256, WebCrypto, non-exportable key in IndexedDB `sogKeys`) | `shared/sog_keys.js` | 514 | merged, V2 style (IIFE, `window.SogKeys`), tested by `tools/crypto_banc.html` |
| Signed user registry `utilisateurs/_registre.json` (chained versions, admin or recovery-key signature, trust on first use, never back in time, re-founding) | `shared/sog_registry.js` | 991 | merged, V2 style (`window.SogRegistry`); reads the Centre mode of `config/centre.json` |
| Roles, state and password hash taken from the accepted registry in group mode | `shared/users.js` | | V2; `ROLES = ['admin_centre', 'utilisateur']` |
| Enrolment of a device, approval, revocation, group activation | `shared/settings_panels.js` (Mon profil › Ce poste; Centre › Mode groupe) | | V2 pages |
| History of the registry versions: launcher route `/__setup/registre-historique` (git log of the file); without launcher the commits API (`shared/github_data.js`) | `tools/launch.py`, `shared/github_data.js` | | merged; **no GitLab equivalent** |
| Merge of two registries in a git conflict | `tools/data_sync.py` | | merged (the losing one kept in `utilisateurs/_conflits/`) |

Not done (COMPTES_SIGNES § 9–10): signed assignments (L5), signed pilot records. The project was closed on 21 October with
the registry working for the V2 pages and the Centre.

## 2. What the V3 frame has today

- The application is chosen by the **address**: `/frame/?app=<id>` (`frame/app.js`, table `APPS`: `pilot`, `company`,
  `maintenance`; unknown or none → `pilot`). Nothing reads a role. `cpco` (today the V2 pages) and `client` do not exist as
  applications.
- **No V3 file reads `SogRegistry`, `SogKeys` or `SuiteUsers`.** The frame has its own data layer (`frame/store/`, transports
  launcher / GitHub / GitLab) and its own settings (`frame/settings/`); the signed registry lives in V2 files that need
  `RepositoryKit`, `SuiteUsers`, `GitHubData`, `AppFramework` as `window` globals.
- The registry has **two roles only**: `admin_centre` and `utilisateur`. `shared/users.js` turns any other value into
  `utilisateur` when it reads a record (`ROLES.includes(...) ? ... : 'utilisateur'`).

## 3. What the choice « by the role » needs

1. **A role vocabulary.** Either a mapping on the two roles that exist (`utilisateur` → `pilot`, `admin_centre` → `company`),
   or new roles (`cpco`, `client`) in the registry. New roles mean changing `ROLES` and the V2 users panel **in the same lot**:
   otherwise the V2 code silently downgrades them to `utilisateur` and V2 and V3 disagree.
2. **A reader for V3**: either load the V2 IIFEs in the frame (they need the V2 globals above) or port the *verification*
   (acceptance rules, § 5 of COMPTES_SIGNES: signature, next number, chain, no going back) to an ES module of `frame/lib/`,
   fed by the frame's own data layer. The enrolment and approval screens stay in V2 settings for now.
3. **The history fetch for a version jump** on every transport: launcher route (exists), GitHub commits API (exists), GitLab
   (**missing**: a phone served from github.io that uses GitLab could not follow a registry past its next version).
4. **The first-use confirmation**: a device accepts version 1 only after the fingerprint of the signer is confirmed on that
   device (compared with one received by another channel). Until then the role is unknown. The accepted version is kept in
   IndexedDB; Safari may purge the storage of a site after 7 days without use (not the iOS app), so a browser phone may ask
   again.
5. **A safe default**: no registry, unreadable, refused version, device not yet confirmed, autonomous mode (`centre.json`,
   « usage lock, not security »: the password is written in clear) → `pilot` (the least), with the floating notification of
   the frame (never a silent choice).
6. **Offline**: the last accepted version must be enough; the choice is read from the cache, never waited for from a network.

## 4. What the signature does and does not give here

- A forged registry (a pilot giving himself `admin_centre`) is **ignored and reported** by every other browser. That is the
  whole gain.
- The application is **not an access boundary**. Every application is served to every browser (same files), `?app=` is typed
  by the user, and what a person may *do* is decided by the data access they hold (the launcher, the GitHub or GitLab token,
  the relay token), not by the application that is open. Choosing `cpco` by the role therefore **prevents nobody** from
  opening `cpco` by the address; it chooses what opens by default.
- It becomes a security matter only if the role **gates actions** (writing a mission order, an assignment, a registry
  version): then each such action must check the signed role at the moment of the action (and, for a write through a token,
  the relay or the signed assignments L5 are the real gate, not the page).
- Reading a role from the relay instead (`pilot-tokens`: the company relay knows the pilot of a token) is the other source
  that exists today; it does not need the registry but needs the relay (workstations and phones with a relay only).

## 5. Risks to carry into the batches (for the audit when code exists)

- **Downgrade by omission**: a missing or refused registry must give `pilot`, never the last role read from a stale cache
  once the cache is older than the accepted version (rollback guard of the registry: never back in time).
- **The file is written by anyone who writes `data/`** (any pilot with a token, § 4 of APPLI_AUTONOME_SECURITE): the role is
  trusted only from a version whose signature chain verifies, never from the `role` field of the user record
  `utilisateurs/<TRI>.json` (unsigned).
- **Untrusted file**: the registry JSON is read like any file of `data/`: bounds, `Object.hasOwn`, escaping (rule of the
  untrusted data files); the crypto itself is already bounded in `sog_keys.js`.
- **No new host, no new secret** (as written in Q-0141): the keys never leave the device; a V3 reader adds none.

## 6. Decisions the ergonomist needs from the user (proposed, in this order)

1. **What does the role decide?** (a) only the application that opens by default (convenience; the signed registry is more
   than needed: the relay or a setting would do) — (b) also which actions are allowed (the signed registry is then the
   source, and each action checks it).
2. **Which roles?** (a) the two that exist, mapped to applications — (b) new roles `cpco` and `client`, with the V2 change in
   the same lot.
3. **Autonomous mode** (password in `centre.json`, no signature): (a) the role is then not trusted, `pilot` only — (b) the
   Centre password gives `company`/`cpco` as today in V2.

Estimate if (1b)+(2b): about three batches (ES reader and acceptance rules with cases; role vocabulary on both sides;
the screen and the notifications), then an audit of each. If (1a): the registry is not needed for this item.
