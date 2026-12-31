# route_engine — the route calculator of RouteSim 2 (SOG-0081)

Copied from `E:/DEFA/rad` (RouteSim 2, not versioned) so that the launcher can compute routes: `engine.py`, `fra.py`, `procedures.py`, `flight_profile.py` are the user's files **without change of substance**. The user keeps evolving the algorithm in `E:/DEFA/rad`; his diffs apply here as they are.

**What differs from RouteSim 2** (every changed line carries `SOG-0081`; `diff <RouteSim file> <this file>` shows nothing else):

- `engine.py`: relative imports (`from . import flight_profile` …); three module variables, `DATA_DIR` (the data folder: `sia/base`, `proc`; None: `<root>/data`), `RAD_FILE` (None: next to the module); `Nav.data_dir`; **`SOG-0078` (the only change of substance)**: `Nav.graph` honours the `dir` of the airways (`F`, `B`, `FB`; absent: both ways as before), `Nav` keeps `dir` on its edges, the control says « Sens interdit » for a one-way segment flown against its direction, the legs say `direction` (`sens unique`, `double sens`, `inconnue`).
- `fra.py`: `FRA_FILE` (None: next to the module); the neighbours of a request that tries several levels are made for every level FL010 to FL660 (`KEEP_LEVELS`, a superset: the selection stays made at each level) and stay for the next tweak while the work since they were made holds in `KEEP_PAIRS` (`Fra.trim` at the end of a request; released with the graph caches; K2029).
- `procedures.py`: `nav.data_dir` instead of `nav.root/'data'`; relative import.
- `flight_profile.py`: identical.

**New, not RouteSim's**:

- `rad_flight.py` (the engine's RAD evaluation by flight; a condition text is analysed once into a tree of tuples, `compiled`, kept for the next routes, at most `KEPT_SIGNS` signs of text, the least recently read forgotten first, a text over `MAX_KEPT_TEXT` analysed each time, and judged for each route by `evaluated`: the same verdicts, in the same order, K1996), `recovery.py` and `fra_recovery.py` (the plan's fallback and coverage gaps; the engine does not import them, `plan.py` does) — RouteSim of 9 Nov 16 h, copied as they are but for the relative imports (`SOG-0081`).
- `planning.py` — RouteSim 4's objectives and fuel model (copied as it is; `SOG-0081`: the RNAV metadata file is read from the data folder).
- `view.py` — the answer in the shape of the Fuel screen (`action` compute / check → `alternatives`, `segments`, `issues`); the job uses it when `action` is present (SOG-0081, 10 Nov).
- `plan.py` — `plan()` is the port of `server.plan()` (the calculation, the control and the alternatives; if the user changes `plan()` in `server.py`, the diff applies to it); `check_request` (the closed request), `bound_result` (the bounded answer), `compute` (what the job calls; its `stop`, the job's `cancelled`, is set in `engine.STOP` under the solver lock and read by `engine.halt()` at the safe points only — a generation, a graph or the judgement of a route that begins, every 128 states of a search —: a computation the pilot replaced raises `engine.Cancelled`, which is not the time guard `Interrupted`, leaves through the `finally` blocks, and route/compute answers « cancelled », never kept, K1997).
- `import_books.py`, `xlsx.py` — the import of the EUROCONTROL workbooks (RAD, FRA points) into `data/route/rad.json.gz` and `fra.json.gz`, **standard library only** (no openpyxl). Checked against RouteSim 2's `import_rad.py` and its compiled files: the two RAD workbooks and the four FRA workbooks of `E:/DEFA/rad/sources` give exactly the same books (content equal, SHA-256 included).

Not taken: `server.py` (the web server, port 8766), `web/` (the screen: Fuel does it), `config.json`, `import_rad.py`, the compiled files (they live in `data/route/`).

Jobs: `tools/regen/route.py` (`route/compute`, `route/import-rad`). Contract: `frame/aerodb/INTEGRATION.md`, « Route computation ». Cases: K101, K102, K103.

**NAT layer (SOG-0263, not RouteSim's)**: `nat_layer.py` (the tracks of the day as edges of the graph, even stale, read as untrusted input; hooked by one line in `Nav.__init__`, `nat=` on the legs in `assess`, a « Routes NAT du JJ/MM » remark) and `view.py` (`nat` on segments and alternatives). Every changed line carries `SOG-0263`. Case K237.

## Two engines (Python and the Rust core)

The engine is half Python, half Rust for a while; **Python is the reference**. `rust_core.py` is the only switch: the trial loop of
`Nav.alternate_routes` (repeated A* searches on the same graph) and the free-route graph (`fra.Fra.graph`: gates, chaining, directs to the
chosen neighbours; the core gives the edges as row numbers in Python's order, Python writes its own dictionaries) run in the Rust core (`tools/route_core`, module `route_core_native`) when
the module is compiled on the workstation, at the fixed place `tools/route_core/py/target/release/`, from the sources of the repository
(its fingerprint is checked). Otherwise, and on any failure of the module, Python computes, the cause goes to the launcher's journal and
`rust_core.status()` (engine used, cause of the last fallback as a closed code: `absent`, `sources`, `error`, `timeout`, `chosen`; the detail of an
error goes to the journal only) feeds the diagnostic. To go back to Python alone: `tools/route_core/choisir_moteur python` (the file
`tools/route_core/py/target/engine-choice`, read by `rust_core.active()` only; cause `chosen` when a module is compiled, never loaded, not a
fallback); `choisir_moteur rust` comes back, and a build removes the choice (case K2020). No compiled file
enters the repository: without a local build nothing changes. A single search (`Nav._search`) stays in Python: converting the graph costs
more than the search.

- **Build (developers):** `tools/route_core/compiler_coeur.sh` or `.cmd`, or by hand `cd tools/route_core/py && cargo build --release --locked`
  (Rust stable; `PYO3_PYTHON` names the Python if several are installed). Only the owner of the workstation builds a module; a pilot gets the
  module the build farm compiled (`tools/route_core/shipped/`: the add-on of Data for the archive, laid by the installer for an installed suite),
  first loaded in a bounded child process like `pdf_guard` (Sécurisation, 18 Dec 2026) and judged by `rust_core.shipped_verdict`. Cargo is never started by
  the launcher nor by a case. On Windows the launcher holds the module open: stop it before rebuilding. `target/` is the build folder: keep
  the checkout out of a synchronised folder (Synology Drive, OneDrive…), or exclude `target/` from the synchronisation.
- **Memory:** a graph is converted for one loop of alternate routes and dropped with it; the free-route list is converted once per list and
  kept on its `Fra` (one copy), the neighbours once for all the levels (one kept from one request to the next within `fra.KEEP_PAIRS`, released with the graph caches, like Python's).
- **Bit for bit:** a free-route list the core cannot reproduce exactly (limits or row numbers not whole numbers, hours outside ASCII) is
  left to Python, without a fallback being recorded.
- The alternate routes use the Rust core in the launcher (the module `route_engine.engine`), not in `engine.py` run on its own (`python -m`): there Python computes them.
- **Maintain both:** a rule of the free-route graph changed in `fra.py` is changed in `tools/route_core/src/fra.rs` in the same commit (case K1995);
  a rule of the search or of the alternate routes changed in `engine.py` is changed in `tools/route_core/src/core.rs`
  too, **in the same commit**; the bench (`tools/route_core/bench`, the user's flights, kept out of the repository) proves the two equal
  call by call, and case K1990 on invented data.
