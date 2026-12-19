# LFRD ULM entries and retained VAC/VACH panel

## Result at the source-reader stage

The retained LFRD original now yields **17R MD and 35L MG, aircraftTypes=ultralight**.
Both are metadata-only entry signs, drawable=false. Runways 17 MD, 35 MG,
11 MG and 29 MD keep their prior observations. The new category-specific facts
are in entryIndications; they are not inserted into untyped vac.circuits.
This is not a full circuit, preferred-hand or operating-permission verdict.
The strip's authorisation/closure conditions remain outside this hand reading.

The binding uses the original's own small drawn strip, printed reciprocal
runways and QFU cells, dimension ratio, positioned headings and an explicit ULM
reservation on another page of the SAME PDF. The hand comes from each curve's
own arrow-oriented geometry. No hand is copied from the main runway and no base,
threshold or prior reader result is consulted. The source category comes from
the printed reservation, not the previously unrecognised ULM pictogram or the
strip's green fill. No general pictogram-recognition capability is claimed.

The original has seven physical PDF pages. Its source SHA-256, page-2 drawing
proofs and page-4 reservation are retained privately. Source commands, samples,
dash/width and dart positions survive as audit metadata; the two former partial
ULM tracks disappear from drawable features because they are entry signs.
Their native proof remains available; no geometry is invented or silently lost.
Unknown source cycle stays unknown; the printed sheet date is not an inferred
AIRAC cycle.

## New generic source family

vac_auxiliary_entries is country-free and pure, reading supplied originals'
text/primitives only. Its exact API, grammar and independent resource bounds
are in frame/aerodb/SPEC.md. Both native rectangle operators and equivalent
closed path rectangles work. Explicit QFUs, suffixes, Dimensions header and
unitless aspect agreement are mandatory. Repeated reservations retain all
source mentions without creating duplicate associations. Missing, foreign,
contradictory or multiply matching evidence never selects the nearest strip.

A unique vector source frame is enough for native hand facts without geographic
calage. Pages with several independent maps remain explicitly unqualified for
this new family; existing separate maps/calages continue unchanged. Other thin
dashed tracks retain their complete/partial geometry when this qualification is
absent. An explicit aircraft-class conflict keeps the sign unread instead of
transferring a hand to another category.

## Tests

**38 new invented cases; 577 VAC/delivery-contract tests pass**, without skips.
The cases cover both hands/positions, reflection, source-command/dart matching,
wrong hand/frame/schema, parallel names, missing dimensions/headings, conflicting
classes, consistent duplicate declarations and ambiguous strips. Exact ceilings
for objects, records, commands, context pages/text/reservations, 32 actual facts,
work and full JSON output are paired with refusal beyond. The subordinate native
PDF/capture bounds remain independent; structural tests supply their own fresh
invented capture and do not raise its work budget.

Complete invented PDFs exercise automatic_seed and extract_automatic, including
source context on a different physical page, a missing declaration, a helper
missing from a package, two independent maps, and byte-identical replay with
and without prior products/base-shaped files. The calibrated-frame cases supply
an explicitly fabricated frame; the source-frame case needs no geographic
calibration or base. No real extract is a test fixture. No noreg or Chromium.

A further **197 shared-reader tests pass** after the origin/v3 history rebase.
They include some delivery-contract cases already counted above; these are two
suite results, not a sum of distinct tests.

## Actual-source preservation, by AD

The same 27 originals (24 VAC and three VACH), **197 physical pages**, were read
before and after in bounded PDF children. All source-byte hashes, prior entry
indications, hand/category facts, native geometry and calages are preserved.
Only LFRD converts two source-proven partial curves into non-drawable ULM entry
metadata. Entry counts below count source records, including unqualified ones;
they are not complete or validated circuit counts. PASS means preservation.

| AD | Kind | PDF pages | Entry records before → after | Replay status |
| --- | --- | ---: | ---: | --- |
| LFRN | VAC | 7 | 3 → 3 | PASS; existing facts preserved |
| LFRS | VAC | 8 | 0 → 0 | PASS; existing facts preserved |
| LFST | VAC | 7 | 5 → 5 | PASS; existing facts preserved |
| LFTW | VAC | 8 | 2 → 2 | PASS; existing facts preserved |
| LFPN | VAC | 12 | 5 → 5 | PASS; existing facts preserved |
| LFBD | VAC | 8 | 4 → 4 | PASS; existing facts preserved |
| LFLJ | VAC | 6 | 0 → 0 | PASS; existing facts preserved |
| LFLC | VAC | 10 | 6 → 6 | PASS; existing facts preserved |
| LFMI | VAC | 8 | 4 → 4 | PASS; existing facts preserved |
| LFMD | VAC | 14 | 3 → 3 | PASS; existing facts preserved |
| LFLE | VAC | 3 | 4 → 4 | PASS; existing facts preserved |
| LFMX | VAC | 4 | 0 → 0 | PASS; existing facts preserved |
| LFPB | VAC | 9 | 0 → 0 | PASS; existing facts preserved |
| LFMN | VAC | 9 | 6 → 6 | PASS; existing facts preserved |
| LFAO | VAC | 3 | 4 → 4 | PASS; existing facts preserved |
| LFAI | VAC | 4 | 0 → 0 | PASS; existing facts preserved |
| LFAT | VAC | 5 | 2 → 2 | PASS; existing facts preserved |
| LFAU | VAC | 2 | 11 → 11 | PASS; existing facts preserved |
| LFAW | VAC | 2 | 4 → 4 | PASS; existing facts preserved |
| LFBA | VAC | 5 | 2 → 2 | PASS; existing facts preserved |
| LFML | VAC | 10 | 11 → 11 | PASS; existing facts preserved |
| LFMT | VAC | 11 | 4 → 4 | PASS; existing facts preserved |
| LFBD | VACH | 9 | 0 → 0 | PASS; existing facts preserved |
| LFML | VACH | 13 | 11 → 11 | PASS; existing facts preserved |
| LFMT | VACH | 10 | 4 → 4 | PASS; existing facts preserved |
| LFRD | VAC | 7 | 4 → 6 | PASS; two ULM entries qualified |
| LFMG | VAC | 3 | 4 → 4 | PASS; existing facts preserved |

**LFSB: NOT REPLAYED, retained technical debt.** Other known circuit/category/
calibration doubts remain; this table does not certify their completeness.

Private replay material is under data/local/reader-session/lfrd-ulm/:
panel.py/panel_child.py, source-byte and canonical-reading hashes in panel-proof.json,
compressed source-reading JSONs, tests.json and shared-reader-tests.json.
Every compressed reading's decompressed bytes match its stated reading hash.
No active source, AeroDB base or generated catalogue/progress was written.

## Concrete integration prerequisites

This author delivery does not wire an AeroDB consumer or change its epoch gate.
Before distributing/using the new source capability the owner must:

1. Add **report-vfr/vac_auxiliary_entries.py** to the report-vfr file list of
   tools/publish_dist.py and to tools/aero_chart_local.py TOOL_FILES. The latter
   also fingerprints it so a change triggers a fresh reading.
2. Review automatic epoch **43** in aero_chart_local's existing three-state
   mechanism. This report does not self-classify it as validated. Reviewed
   version **0.3.3** is unchanged: default reviewed calls do not supply auxiliary
   context and have no changed result.
3. Consume the explicit category-aware entry metadata and its source proof;
   never merge ULM hands into a generic all-aircraft runway hand or draw these
   entry curves as circuits. Preserve requiresReview/conditions unknowns.

The reader keeps the old source result with auxiliary-context-unread when its
optional helper is absent. This is a diagnostic fallback, not a successful ULM
reading or permission to omit the file from the distributed package.

## Status and next action

LFRD ULM source binding is **author-ready / integration pending**. France
VAC/VACH stays **2/4**; other country/family stages are unchanged. Remaining
new-family gaps include other reservation wording/languages, pictogram-only
classification, other strip/row shapes and cross-map table binding. They stay
unread instead of receiving relaxed source defaults. Resume AWY-first shared
reader declarations, then SID/STAR/APP reuse; LFSB stays out of that quick-win lot.

Read fresh origin/v3 SPEC and fixture rules each iteration. Local originals
first, pure deterministic readers, fabricated tests only, no noreg/browser,
no active installation or push; final-phase commits and final rebase.

origin/v3 was rewritten during this lot. The pre-rewrite branch is preserved
locally as archive/eaip-before-origin-rewrite-4ef7ae164. Nine patch-equivalent
commits and one already-integrated code change were not replayed; the ten
remaining author commits were rebased onto the new history without code conflicts.
The before-feature reader baseline is the resulting e0bce576f, epoch 42.
No old feature was counted as a new coverage gain and no history was pushed.
