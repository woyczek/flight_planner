# VAC entry identities and boundary cases

The drawn-track reader rejects contradictory runway identities for the same
native arrow across current source-capture families. Previously the first
capture silently supplied the runway. A source arrow now holds zero or one
name; two names or a repeated name refuse. Exact consistent repeats remain
accepted and deduplicate, without generating a second indication. No source
name, airport or path ID is hardcoded in the reader.

Eleven new wholly invented cases cover:

- contradictory repeated capture, including unknown/known identity;
- consistent repeated capture, duplicate names and ambiguous parallel runways;
- source entry length exactly 250 PDF points and the next value;
- exactly 128 metadata-only indications and a refused 129th;
- physical page 2000 and refused 2001;
- category-specific hand preservation without transfer to another strip;
- explicit green/helicopter versus ULM caption conflict;
- thin ULM tracks retained without a fabricated runway or qualified entry hand;
- pure repeat with unchanged inputs and IO forbidden.

The 128-case is a model-structure test built from separately captured invented
primitives. It does not relax the native PDF cap's independent work budget or
claim that every possible 128-entry page can be captured in that budget.
Three new counter-examples fail against pre-fix vac_drawn_tracks; all pass after
the fix. **539 tests pass**: 531 VAC tests and eight delivery-contract tests.
No original extract is a test fixture; no noreg or browser/Chromium was used.

## Original-source preservation

Each source is independently re-read through the existing guarded PDF child.
The comparison below is an audit of those readings, not a reader input. Source
bytes remain unchanged. Entry indications, existing hand rows, native geometry,
trace metadata/categories and calibrations match epoch 41. This proves
preservation, not complete circuit coverage or absence.

| AD | Physical pages | Hand observations | Entry indications | Compared with 41 |
| --- | ---: | ---: | ---: | --- |
| LFRD | 7 | 4 | 4 | Identical |
| LFRN | 7 | 4 | 3 | Identical |
| LFRS | 8 | 1 | 0 | Identical |
| LFST | 7 | 4 | 5 | Identical |
| LFTW | 8 | 3 | 2 | Identical |
| LFPN | 12 | 4 | 5 | Identical |
| LFBD | 8 | 4 | 4 | Identical |
| LFLJ | 6 | 1 | 0 | Identical |
| LFLC | 10 | 4 | 6 | Identical |
| LFMI | 8 | 4 | 4 | Identical |
| LFMD | 14 | 4 | 3 | Identical |
| LFLE | 3 | 4 | 4 | Identical |
| LFMX | 4 | 0 | 0 | Identical |

Private reproducible reports: data/local/reader-session/vac-entry-boundaries/
contains baseline-red.json, tests.json and original-preservation.json. Actual
reading files remain beside the previous LFRD proof, suffixed boundary42; no
active data family was written. LFRD 35 MG remains metadata-only and read.
ULM 17R/35L source binding remains unresolved. LFSB stays technical debt and was
not replayed. No new national coverage or preferred/default hand is claimed.

## Integration and next work

Automatic epoch **42**, reviewed version **0.3.3**: the shared model changes both
owners' accepted inputs. Integration must explicitly accept/fingerprint these
versions; this lot does not alter a caller gate or ZIP list. No helper is added.
The repository SPEC contains the durable rule, not this replay history.

Next: qualify the thin dashed entry/ULM pictogram and exact source runway binding
for the outstanding LFRD pair; keep complete/partial dashed tracks independent.
Then resume declaration-only AWY expansion followed by SID/STAR/APP reuse.
Read current origin/v3 SPEC and fixture rules each iteration, reuse local
originals first, keep readers source-only and deterministic, and rebase before
final-only commits/delivery. No push or active installation by the reader author.
