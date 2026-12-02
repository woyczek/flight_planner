# FRA workstation tools

This lot gives the workstation the **scan, check and calculation tools for FRA routes**. No eAIP
reader or profile is added by it. The existing route engine remains the judge.

## Commands

Run from the repository root with Python 3 (standard library only). Reports are
local files; the tool neither downloads nor installs data, changes a navigation
base, nor pushes anything. Choose a new output name for each run: an existing
file is never replaced.

```powershell
python tools/fra_routes.py scan --date 2026-12-01T10:00:00Z --out data/local/fra-scan.json
python tools/fra_routes.py compute --request data/local/fra-request.json --out data/local/fra-computed.json
python tools/fra_routes.py check --request data/local/fra-check.json --out data/local/fra-checked.json
```

`--data <folder>` selects a data repository; by default it is this checkout's
`data/`. The source files are `route/fra.json.gz` and `route/rad.json.gz`, with
the navigation bases and procedures already read by `route_engine.plan`.

Example calculation request (engine fields, no new engine contract):

```json
{
  "dep": "LFPO",
  "arr": "EIDW",
  "fl": 350,
  "date": "2026-12-01T10:00:00Z",
  "use_procedures": true
}
```

For `check`, add `"route"` containing the exact written route. `compute` takes
optional `via` points instead. Date, departure, destination and level are
mandatory. An offset date is interpreted in UTC. The tool enables and requires
FRA, disables alternatives and unverified fallback proposals, and rejects an
RNAV inability or a request that disables FRA. It calls the existing solver;
there is no parallel implementation of its search or RAD rules.

## Scan evidence

The scan selects exactly one FRA book in its 28-day period. A missing or
overlapping cycle is explicit. `ready` means **one current book**, not that all
its contents are interpreted or that any particular route is valid.

It inventories each area and reports source row numbers for invalid coordinate
components, unreadable/reversed vertical bands, unsupported roles, FLOS,
unreadable UTC windows, remarks not interpreted by the engine, deleted rows and
duplicate row numbers. Multiple positions for a point name are counted as
ambiguities, not silently merged. A readable row is not a valid connection:
entry/exit roles, actual flight level, hours, terminal applicability and path
geometry still need the route control.

The compressed input is bounded to 8 MiB, expanded JSON to 64 MiB, the collection
to 24 books and 200,000 rows. Requests are bounded to 64 KiB and use `safe_json`.
The report records the SHA-256 of the compressed FRA file and the publisher
file/cycle/digest of the selected book. Finding counts cover the complete scan;
only the first 200 detailed findings are displayed, with explicit truncation.
Every row actually used by a checked FRA leg is checked separately, including
rows beyond that display limit. Missing row provenance cannot yield conformance.
The FRA file digest is checked again after calculation; a source changed during
the run requires a new run instead of a report with mixed evidence.

## Calculation and verification

`compute` first calculates a candidate, then submits **its exact written route**
as `mode: validate`, with the same date, flight level and performance assumptions.
The second call does not receive the calculated path. The worse verdict wins;
a computed route cannot conceal a rejection by the text-route check. Both full
bounded engine results are kept as `computed` and `checked`.

`ok` from the engine means execution succeeded; it is never used as a validity
certificate. The tool distinguishes `violates`, `no-route`, `unverifiable`,
`no-fra-route` and `locally-conform`. Known errors, missing data, undecided engine
verdicts and truncated control output cannot become `locally-conform`. A route
without an actual FRA leg cannot count as a successful FRA calculation.

Exit codes: **0** for a scan with one current book or a locally conforming FRA
route; **2** for a completed scan without a unique current book or a route whose
conformance was not established; **1** for an invalid request, unreadable input
or execution error. Read `verdict`, `used_source_findings`, `checked.violations`,
`checked.unverifiable`, `checked.not_verified` and `checked.limitation` together.

These are local prechecks. The significant-point workbook does not supply all
FRA polygons, NPZ geometry, availability or all the RAD conditions that IFPS
uses. Existing engine geometry checks remain in effect where their inputs
exist; this tool does not invent the rest. `ifps_validated` is always `false`.

## RAD stopping-stage diagnostics

The workstation `check` and `compute` commands now add `rad_diagnostics` to their
report. Capture is opt-in through `route_engine.rad_diagnostics.capture()`;
ordinary solver calls retain their existing answer. The trace is recorded at
the actual exits of `rad_flight.evaluate`, not by a second interpreter.

Each undecided supported rule identifies its source sheet, row and rule id,
the stopping stage (selection, target, parts, context, schedule, utilisation or
condition), a stable code, the original source cells (one-based column numbers
and headers) and the expression being evaluated. `investigate` gives possible
next investigations, explicitly not proof that a datum is absent. A condition
failure does not yet identify every failing atom inside a compound expression.

`by_scope` separates the engine's flight-target list, unknown-space rules of
crossed States and other candidates. `flight_target_by_stage` is the useful
starting point for the next implementation lot; all candidates must not be
counted as rules applicable to this flight. A source-reader change is needed
only when the original data exists but is not extracted. Unsupported grammar
belongs to the RAD interpreter; geometry, activation and aircraft context need
their corresponding sourced inputs.

Only the latest evaluation is retained, with a signature of the flight, level,
time and legs. A trace for another evaluation is returned as unavailable rather
than attached to the wrong route. The context is restored even on exceptions.
At most 1,500 rule records are retained, cells and expressions at most 1,000
characters each; clipping and omitted records are explicit. Rules outside the
instrumented stages are counted in `undecided_without_trace`, never claimed as
explained. The trace covers the bounded `checked.rad` list, not the entire RAD.

The witnesses are the cases K1011-K1017 (`tests/v3/cases/rad_diagnostics.py`, invented rules): the trace has no effect on
the evaluation, the two codes of a schedule and of a target, the duplicates, a trace never attached to another flight,
the bounds, the restored context and the scope.

## Unknown atoms inside conjunctions and exceptions

The unknown-level/equipment guard now belongs to each condition atom rather than
the entire expression. The existing three-valued AND and EXC logic can therefore
conclude when the other facts suffice: FALSE AND UNKNOWN is FALSE, TRUE AND
UNKNOWN stays UNKNOWN, and an exception whose arrival condition is false cannot
apply regardless of its unread vertical condition. No new vertical expression,
aircraft equipment, implicit connector or abbreviated airport notation is read.

Conjunctions with unconsumed sub-list markers, unhandled OR notation or unbalanced
parentheses stay undecided; an unread list must not be flattened into an AND.
Recognised numbered alternatives and exception sub-lists retain their evaluator.
The source terminology was checked against EUROCONTROL's official
[allowed keywords and expressions](https://nrp-ops.nmui.eurocontrol.int/core/resources/help/RAD/HTML/allowed-keywords-and-expressions.html):
ARR/DEP lists, EXC, and the reference location attached to a flight-level
condition remain distinct concepts. Missing space data is not manufactured.

The witnesses are the cases K1018-K1024 (`tests/v3/cases/rad_logic.py`, invented airports and points): a false conjunct
decides in either order, a true conjunct does not decide an unknown level or equipment, an exception false by its
arrival condition, numbered alternatives, what stays unread, the known level atoms, and the agreement of the check of a
whole flight with the static blocks. K371 protects the logic in the regular suite and the fixture of K520 now uses a
genuinely unknown branch (its expected verdicts and unread-rule list are unchanged).

## Published directional airway restrictions

The engine preserves `levelDirections`, `directionFloors` and `directionBands`
when loading published airway JSON. F/B refer to the source point order, not to
magnetic track. Directional bands intersect the original bounds; exclusive bounds
are moved inward by one foot. Source records with different permissions are not
collapsed. Invalid metadata closes search permissions and makes text-route checks
unverifiable. Published odd/even series take precedence over compass fallback.
Cruise plateaus inside long legs are checked too; climb alone is not a cruise
series violation. Series above FL410 remain explicitly unverifiable because the
available labels do not establish the high-level sequence.

`airway_permissions.py` handles these permissions, using the intake validator in
`directions.py`. Its absence in legacy records preserves legacy behaviour; it does
not establish that an unannotated airway has no published restrictions. The
upstream source chain must preserve the three fields and rebuild published bases.
The cases K1026-K1033 (`tests/v3/cases/airway_permissions.py`) load an invented split published base, orient both source directions,
check typed routes, preserve competing records, reject malformed metadata and
select the airway whose published series admits the requested cruising level.
They demonstrate engine behaviour, not operational validity for a real country; the reading of the rules is the number `RULES_READING` (2 with this lot: SOG-0771), said in `rad.reading`.

## Witnesses

The offline witnesses are cases of the suite on INVENTED data (`tests/v3/cases/fra_routes.py`, K1003-K1009): cycle
expiry and overlap, malformed coordinates and bands, unread cells, successful execution versus conformance,
calculation followed by a worse check verdict, missing FRA or provenance, bounded input and preservation of an
existing report. K1010 proves that the tool is only ever run by hand: no module of the launcher, of its verbs or of the
page names it. The workbook and the reports of a workstation are never part of the repository; they stay under the
ignored `data/local/` tree.

## Shared airport scope above flat RAD subparagraphs (1 December 2026)

`rad_flight.condition` now reads one explicit ARR, DEP, ARR/DEP or DEP/ARR atom
shared by sequential A./B. subparagraphs. The airport condition applies to the
disjunction of the children. Each child retains the existing atom, conjunction
and profile-level evaluators, including three-valued unknown results. This is a
bounded subset of the hierarchical paragraph convention described in
[EUROCONTROL NM Flight Planning Requirements, section on RAD paragraphs](https://www.eurocontrol.int/sites/default/files/2023-11/eurocontrol-nm-fpl-guidelines-v4-0.pdf#page=52).
Flight-level expressions retain their reference location, as specified by the
[official RAD keywords](https://nrp-ops.nmui.eurocontrol.int/core/resources/help/RAD/HTML/allowed-keywords-and-expressions.html).

This does not flatten arbitrary nested lists. The shared prefix must be one
airport atom, labels must be sequential, and all parentheses must balance.
Nested scopes, EXC or AND-THEN inside a child, semicolons and ambiguous OR
notation remain outside this form. Existing exception parsing is retained.
An unread child stays unknown unless another child or the shared airport fact
logically decides the expression. No altitude or equipment fact is invented.

Validation: cases K1057-K1064 (`tests/v3/cases/rad_logic.py`) on invented
airports and points cover shared/alternative scope, unknown leaves, profile
boundaries, numbered parents, malformed structures, NOT/ONLY violations with the
static blocks, size bounds and a whole-flight compulsory condition. K371
additionally protects the new form.


## Exact volume evidence (2 December 2026)

See [RAD volume resolution and evidence](FRA_GEOMETRY_CONTROL.md) for the source-to-base repairs, the bounded lookup of the volumes that a RAD rule names and the limits that remain. A spatial identity is resolved where it is published; the applicability of a volume stays unverifiable.
