# RAD volume resolution and evidence

## What the engine does with a volume

The engine resolves a single Annex 2B spatial target against an exact
published `code` in the current data folders. This connects the RAD report to
volume data; it is **not a route/volume applicability judge**.
All resolved spatial targets remain unverifiable while boundary accuracy and
activation have not been qualified. There is no accepted-route or IFPS claim.

`rad_summary.volume_targets` distinguishes missing exact identifiers from found
but unqualified volumes. It records source cycle and SHA256, vertical bounds,
published `hours`, `act` and `rem`, contour size, and candidate nodes from the
actual flight profile. The natural/explicit profile choice follows the existing
RAD evaluator. Missing altitude, ground-relative vertical datums, incomplete rings and work limits are explicit.
Eight node hits at most are retained per volume. No hit does not prove that a
segment missed the volume: it may cross between its endpoints. No alias is
derived from a display name.

Published volume codes also enter candidate selection for the states of the
flown data, so a rule that names only such a volume can be retained without a
matching point or airport. This does not establish coverage of every crossed
state: the existing flown-data state scope remains. VIA/IN conditions, compound
targets and sectors are not interpreted by this lookup.

## Source-to-base repairs (parser version 33)

- The AIXM 5.1 official designator survives `AeroSources.aixm5` and `zone()`
  (sources `nats`, `enaire`, `dfs`).
- The SIA's exact type/name join keeps its identifier and also fills missing
  lower/upper limits, hours, activation indicator and notes from the AIXM Ase
  (FIR, UIR and free-route cells only; not R, D or P).
  Unknown vertical units/references remain empty. Existing metadata is preserved;
  conflicts do not create a blended volume. Conflicting duplicate source records
  prevent the join. Geometry is not edited by this join.
- The parser/catalogue version is 33. The line of gain `v33-fr-volume-limits` offers
  France the re-reading (the limits and hours of its FIR, UIR and free-route areas);
  the official identifiers have a `nogain` line, so no other country is offered one.
  An existing base is rebuilt by that gesture, never silently.

Existing fields are retained: `hours` is a list of published texts, `act` is a
string, and `rem` is normally a list of notes (legacy strings are accepted by the
diagnostic). H24 is never supplied by default. Nonempty unparsed notes or
conditional activation prevent activation qualification even with published H24.

## Limits

No input certifies the accuracy of a boundary, and the source notes, the
identifier mapping between a RAD rule and a source, and the unread RAD
expressions are never converted into permissions. Only the data-to-report
resolution is done here.

Reads are bounded per file and flight: 64 MiB per file, 128 MiB/32 source files
per lookup, 256 target lookups, 16 records per target, 1.5 million shape vertices
and one million point/vertex operations. Incomplete rings are refused as a whole;
the map reader's ability to discard a malformed ring cannot create a partial
control volume. Sectors are not silently imported into the existing map layer.
No original AIP and no private derived dataset belong to the repository: the
cases below run on invented published bases.

## Validation

- Cases K1065-K1078 (`tests/v3/cases/rad_geometry.py`): fourteen invented
  published-base cases, including the real `plan.compute` hook, profile
  selection, unparsed activity, long codes, no name aliases, duplicates,
  malformed rings and work limits.
- K897 (`tests/v3/cases/aip_source_flow.py`): the production readers keep an
  exact official designator and the unambiguous SIA join on invented AIXM.
- K350, K522 and K523 follow the version and its line of gain.
