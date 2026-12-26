# Proposals to the owners (MSFS reading)

Written 24 Dec 2026 by the MSFS reading session, after the ergonomics session's go on the way. NONE of these files is edited by
this session: each section is a proposal for its owner, handed over by the relay (after the alpha 8). Line numbers are those
of the train head 90f07a01c2 (26 Dec). Anything that touches the launcher (a DLL or a pipe opened, a file written, a thread) goes through
the Security session's review before any push.

## 1. BUGS SOG — `tools/sim_position.py`, `tools/launch.py`, `tools/publish_dist.py`

- **A third source, `msfs`**, after X-Plane and Little Navmap: `position()` (`sim_position.py:164 ff.`) takes
  `msfs_reader.position()` when X-Plane gives nothing (order: `xplane`, `msfs`, `lnm` — the direct reading before the relayed one).
  No new connection in `position()`: the MSFS reader keeps its last fix, read by its own loop.
- **The loop**: one daemon thread started by the launcher, one pass a second (`MsfsReader.tick()` over `pipe_transport.PipeTransport`), ONLY when the pilot has
  consented (a key `"msfs": true` in `tools/.sim.json`, local, never versioned — or the setting the ergonomics session chooses)
  and never with `--no-sim` (`sim_position.OFF`, SOG-0757). Without consent: no pipe opened, no DLL loaded, status `off` /
  `not-enabled`.
- **The recorder's folder**: `data/local/msfs_journals/` (local, never versioned, never published). The path is never returned
  to a page (see § 2).
- **`publish_dist.py:84`**: ship `simulators/msfs/transport.py`, `simvars.py`, `fpm_recorder.py`, `reader.py` and the real
  transport once it exists; never `fake_sim.py`, `vectors/`, `proposals/`.
- **Status for the screens**: the launcher exposes `MsfsReader.status()` → `{ state, cause }` (closed lists in
  `simulators/msfs/transport.py`) where the X-Plane recorder's state is read today (the verb `stats/monitor` of `bugs-rb-2412`,
  `modules/data/monitor.js`), e.g. `stats/monitor { sim: 'msfs' }`. Codes only.

- **Existing gap found by reading Little Navmap's API** (`github.com/albar965/littlenavmap/blob/master/web/webapi.yaml`, read 24 Dec):
  `/api/sim/info` has no `on_ground` field (so `lnm()` `:148` never gives it), and only `indicated_altitude` (`:146`), not the MSL
  altitude the contract says for `altFt`; its `heading` is not said magnetic or true. Worth a line in `frame/SPEC.md` and the help.

## 2. BUGS SOG — `tools/regen/stats.py`

- `_folder` (`:65-67`) returns ONE folder. Proposal: the listing and `read` look in the X-Plane `Output` (today's rule) AND in
  `data/local/msfs_journals/`; the MSFS names carry `_MSFS_` (`FuelPhaseMonitor_v0.4_MSFS_YYYY-MM.csv`, already accepted by
  `NAME`, `:30`), so a name designates one file. `status` gains `msfs: true|false` (the folder has journals); its `label` is NEVER
  a path for this folder (`label()` `:70-73` would give « local/msfs_journals »): a closed code, the words are the ergonomics
  session's.
- The reader of the rows (`modules/stats/phases.js`) does not change.

## 3. V3 frame — `frame/app.js`, `frame/SPEC.md`

- `app.js:5877`: accept `p?.source === 'msfs'` with `xplane` and `lnm` (today a `msfs` position would be dropped without a word).
- `app.js:5888`: the indicated airspeed kept for `msfs` too (`iasKt` is read from `AIRSPEED INDICATED`).
- `app.js:6120` `LIVE_NAMES`: `msfs: 'MSFS'` (a proper name, the same in the four languages).
- `frame/SPEC.md` § actual position (`:676-700`): the third source, the order, what MSFS gives (all fields, true heading included).

## 4. Features SOG — `modules/aircraft/sheets.js`, `sheets_texts.js`, `modules/report/module.js`

- **Defect, both simulators, before the fuel lot** (ergonomics session's condition (i)): `sheets.js:794` keeps only the windows
  whose `aircraft_icao` equals the sheet's code; a journal written with `UNKNOWN` (the script's value when the aircraft gives no
  ICAO code, `FuelPhaseMonitor.lua:74`) is dropped WITHOUT a word, and `measNone` (`sheets_texts.js:174`) then says « no usable
  level window of {icao} », a wrong cause. Proposal: count the windows left aside because their type is unknown or another one,
  and say it (words: the ergonomics session); whether the pilot may give them to the open sheet is the ergonomics session's call.
- The texts that name X-Plane only: `measOutput` « Depuis le dossier Output », `measOutputSet` « Régler le dossier d'X-Plane »,
  `measOutputEmpty` « Aucun journal FuelPhaseMonitor dans {l}. » (`sheets_texts.js:146-153`) and the same in the report
  (`report/module.js:230`): with MSFS journals they are wrong or, for `{l}`, empty (the MSFS folder has no label). Words: the
  ergonomics session.
- The report's « Mesures » (`report/module.js:1074`, `PH.flights`) does not filter on the type: nothing to change.

## 5. V3 help — `frame/help/pilot.*.md`

- Lot 0, today, without code: `pilot.fr.md:452` lists the sources of the position. Proposed addition (to be worded by the
  ergonomics session and the help): under MSFS, the position comes through Little Navmap, linked to the simulator, with its web
  server running; the badge then says « Little Navmap »; no true heading and no indicated airspeed through it. The menu names of
  Little Navmap are FROM MEMORY and must be checked on www.littlenavmap.org first.

## 6. Essais — the harness

- `tests/v3/cases/msfs.py` (ids K3020–K3039, the relay's two ranges) is not loaded until Essais registers it in the harness (`CASE_FILES`,
  `tests/v3/lib.py:96`, or `tests/v3/domains.py`): Essais' file, not touched here. The 20 cases pass locally on the rebased branch (FuelPhaseMonitor.lua is now on v3); they are
  played by Essais before the pose.

## 7. Security session — what to review before any push

- `simulators/msfs/pipe_transport.py`: opens ONE local named pipe, `\\.\pipe\Microsoft Flight Simulator\SimConnect`, with plain `open()`
  (no ctypes, no socket); writes only the setup packets (Open, data definitions, one request a second, two event subscriptions) and
  never a SetData nor an event towards the simulator; reads bounded frames (12 bytes to 1 MiB, a malformed frame closes the stream).
  K3026 checks that no other file opens the pipe or imports socket, urllib, http, ctypes, subprocess, asyncio.
- `simulators/msfs/trial_read.py`: run by the USER only, on his word (the relay, 24 Dec); prints closed codes and counts, never a path;
  `--out` refused inside the repository or in a folder named `data`; read-only towards the simulator. To be reviewed BEFORE it is
  handed to him.
- Once wired (§ 1): the launcher's thread opens the pipe only with the pilot's consent and never with `--no-sim`.
