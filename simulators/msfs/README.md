# Microsoft Flight Simulator (2020, 2024): position and actual fuel burn

Prototype (24 Dec 2026, ergonomics session's go on the way, 24 Dec). Nothing here is wired into the launcher yet: the changes to
files of other owners are PROPOSALS (`proposals/`), handed to the relay after the alpha 7 tag. Framing note:
`side-session-notes/…/msfs_24-12/msfs_cadrage.md`.

## What a MSFS pilot gets, and through which contract

- **Position**: the SAME contract as `GET /__setup/sim/position` (`tools/sim_position.py`): `{ lat, lon, altFt, aglFt, onGround,
  headingDeg, trackDeg, gsKt, iasKt, source, at }`, `source: 'msfs'`; an unknown field is `null`, never 0 nor « in flight ».
  `simvars.to_position(snapshot)` makes it; `tools/sim_position.py` would ask it as a third source (proposal).
- **Actual fuel burn**: the SAME journal as the FlyWithLua script `simulators/xplane/flywithlua/FuelPhaseMonitor.lua` 0.4.0 —
  same columns in the same order, `schema_version` `0.4.0`, same phases, same 1 s samples and 15 s windows. `fpm_recorder.py`
  is a faithful port of the script's logic, simulator-agnostic: it eats RAW samples in the script's own units (what the X-Plane
  datarefs give). `simvars.to_raw(snapshot)` turns a MSFS reading into such a sample. The reader of the journals
  (`modules/stats/phases.js`) does not change. File: `FuelPhaseMonitor_v0.4_MSFS_YYYY-MM.csv` (UTC month), which the name rule of
  `tools/regen/stats.py` already accepts.
- The simulator is said in the free columns, NEVER in `quality_flags` (one flag makes a window unusable, `phases.js`
  `eligibleFor`): `engine_profile` = `MSFS`, `rpm_source` / `throttle_source` = the SimVar name, `aircraft_file` = `TITLE`,
  `registration` = `ATC ID`, `aircraft_icao` = the type designator when the simulator gives one, else `UNKNOWN` (as the script).

## Layout

| File | Role |
|---|---|
| `transport.py` | The transport interface (`Transport.snapshot()`), its closed error codes, and `Unavailable` (no real transport yet). |
| `simvars.py` | The SimVars read (names and units: FROM MEMORY, TO VERIFY in the SDK documentation), `to_position`, `to_raw`. |
| `fpm_recorder.py` | Port of FuelPhaseMonitor 0.4.0: raw samples → 15 s windows → CSV rows; header, formatting, phases, files. |
| `reader.py` | One pass a second: a snapshot feeds the position cache and the recorder; `position()`, `status()`. |
| `fake_sim.py` | The fake simulator of the cases: scripted snapshots in SimVar units, a synthetic flight. Never a real simulator. |
| `__init__.py` | Makes `simulators.msfs` a package (the cases import it as such). |
| `fpm_vectors.py` | Plays a vector (raw samples) through `fpm_recorder` into a folder and returns the rows read back (cases, probes). |
| `fpm_lua_header.py` | Parses the header construction, the column tables, the version, the timings and the phases out of `FuelPhaseMonitor.lua` (case K3020). |
| `vectors/` | Common phase vectors (raw samples and hand-written expected rows) and `run_fpm.lua`, the harness that runs the REAL script on them when a Lua 5.1 interpreter is available. |
| `proposals/` | Written proposals for the owners of the launcher, the frame, the help and the screens. |

## Transport

Decided by the ergonomics session (24 Dec 2026): the way aimed at for the pilot is the SimConnect protocol over the local named pipe, in
standard-library Python, without DLL (way C: the pilot has no SDK, so no official `SimConnect.dll`). The DLL through `ctypes` (way B) is a fallback only.
Read on 24 Dec (the user's word, four sites): the pipe name is NOT in Microsoft's documentation; node-simconnect (LGPL-3.0: facts only, none of its code)
uses `\\.\pipe\Microsoft Flight Simulator\SimConnect` for 2020 and 2024, a 16-byte little-endian header (size, protocol, `0xF0000000 | type`, send id),
AddToDataDefinition 0x0C, RequestDataOnSimObject 0x0E, SubscribeToSystemEvent 0x17, period SECOND 4, the user object 0. The Open packet was NOT found
(only behind GitHub's raw view, another host): no transport can be written before it is. `transport.Unavailable` answers `transport-missing` until then.
Unverifiable without the user's real trial: the pipe of his Microsoft Store installs, the protocol version 2020 and 2024 accept, ATC MODEL's content.

## Status (closed codes, never a path, never a free text)

`reader.status()` → `{ state, cause }`: state `recording` | `waiting` | `off` | `unreachable` | `error`; cause one of
`transport.CAUSES`. The words on screen belong to the ergonomics session.

## Rules

Standard library only, Python 3.11 floor. Loopback only, no network. No binary in this folder. The cases (`tests/v3/cases/msfs.py`)
never reach a simulator: the fake transport only.

## Snapshot keys (the dict a transport returns)

Scalars: `lat`, `lon`, `alt_ft`, `agl_ft`, `on_ground`, `heading_true`, `track_true`, `gs_kt`, `ias_kt`, `tas_kt`, `pressure_alt_ft`, `vs_fpm`, `sim_time`,
`engine_count`, `gear_handle`, `flaps_pct`, `fuel_total_lb`, `title`, `atc_id`, `atc_model`, `paused`, `replay` (the last two come from the transport, not from a SimVar).
Per engine (a list, index 0 = engine 1 of SimConnect): `engine_type`, `ff_pph`, `rpm`, `throttle_pct`, `n1_pct`, `n2_pct`, `mixture_pct`, `combustion`.
An unknown value is `None`; units are those of the SimVar request (see `simvars.SIMVARS`, from memory, to verify in the SDK).

## Recorder: what is the script's, what is ours

`fpm_recorder.FpmRecorder(folder, now=time.time, prefix=...)` ports the script function by function (Lua names and line numbers in the comments).
`feed(raw)` replaces the frame callback `FPM_sample` + `read_sample`; `set_phase`, `auto_phase`, `new_flight`, `flush`, `shutdown` are the script's commands.
Differences are only: samples come from `feed`, wall time is injected, the folder is given, the file prefix is `FuelPhaseMonitor_v0.4_MSFS_`, no overlay,
no RVD_S210 profile, and `status()` gives closed codes instead of paths and texts.

## Cases and vectors

`tests/v3/cases/msfs.py` (ids K3020 to K3029, the relay's range; static): header against the Lua text, formatting, the phase vectors, the file, the position
contract, the reader status, no network / no wiring, Little Navmap linked to MSFS (lot 0, green from the start), units, a synthetic flight end to end.
`vectors/phases_basic.json`: raw sample sequences with hand-derived expected rows (the reasoning is in each `why`). `vectors/run_fpm.lua` plays the same
file through the REAL script (needs a Lua 5.1 interpreter; never run here).

## Open for the ergonomics session

MSFS has no `throttle_used_ratio`: the port keeps `used` empty, so the script's own rule sets `used_missing` and `used_partial` on every window, and
`modules/stats/phases.js` `eligibleFor` rejects any window with a quality flag. As ported, no MSFS window is eligible for the cruise statistics until the
flag rule, the reader or the column is decided (K3023 asserts what the port does today).

## Second lot (24 Dec 2026): the pipe transport, the trial script, the throttle decision

- `pipe_transport.py`: the SimConnect protocol over the local named pipe, own code, standard library only. `PipeTransport(open_stream=..., protocol=5)`:
  ONE daemon thread writes all the setup packets first and then only reads (no other thread writes, and `snapshot()` never blocks on I/O: while the setup is not written or OPEN not received it says `no-flight`; a reader still blocked after a close keeps the next session from starting, `no-flight`, and its late effects are ignored by a session generation number); `snapshot()` returns the latest assembled snapshot or raises a closed code
  (no OPEN within 5 s: `transport-refused`; QUIT or end of stream or no pipe: `sim-absent`; malformed frame: `read-failed`; connected but nothing to give
  (no data yet, data older than 3 s while not paused, no flight): `no-flight`). The core definition holds only the SimVars of the 2020 documentation
  (engines 1..4); `SIMULATION TIME` has its own definition: if the simulator refuses it, `sim_time` is None and the rest goes on (the recorder then has no
  clock and writes nothing: a fallback clock is the owner's decision).
- `fake_simconnect.py`: a fake SimConnect server on an in-memory duplex stream (it parses the client's bytes and builds its answers from the definitions it received).
- `trial_read.py`: the script the USER runs for the real trial (`python simulators\msfs\trial_read.py --minutes 15 --out <folder>`); read-only towards the
  simulator; prints closed codes and counts only (the summary carries `end=time` or `end=ctrl-c`: Ctrl+C shuts the recorder down, closes the transport and still prints it). Never run by us.
- `used` (throttle_used_ratio) does not exist in MSFS: `to_raw` fills it from the throttle lever position (decision of the ergonomics session): the ONE departure
  from the faithful port, the recorder itself does not change. `vectors/msfs_snapshots.json` holds the vectors of both cases (complete window: no flag; one throttle reading missing: the flags).
- Cases K3030 to K3039.

## Limits and conditions (Security review of c4b2b35598, 26 Dec 2026)

- **Closing a real pipe may wait.** `_drop()` closes the stream from the caller's thread while the reader thread may be blocked
  in a read on the same handle. On Windows, closing a synchronous handle with a read in progress may itself wait; the fake stream
  of the cases cannot show it. If it happens, `snapshot()` / `close()` block in the caller's thread and « snapshot() never
  blocks » does not hold on the real pipe. To be confirmed by the user's real trial (an early Ctrl+C, then the summary line).
- **One caller only.** `PipeTransport` is not made for two callers: `_stream`, `_thread` and `_refused` are read and written
  outside the lock by `snapshot()` and `close()`.
- **Condition for the launcher wiring** (the Security session reviews it): `snapshot()` and `close()` are never called by the
  HTTP server's thread nor under a launcher lock; one caller only; the local pipe is opened only after the user's gesture.
- **Next lot (not done, a new review):** the trial summary reads every `FuelPhaseMonitor_v0.4_MSFS_*.csv` of `--out`, other runs
  included: read `phase` and `aircraft_icao` with `.get()` (a file without them ends the script without a summary) and print
  `icao` only through `simvars.ICAO.fullmatch` (else `UNKNOWN`); the docstring of `PipeTransport` says « one caller only ».
