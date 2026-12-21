# VAC cartographic references and non-flight symbols

## Scope and contract

The automatic source reader distinguishes a supported native directional break
from a flown zigzag. It retains the full source drawing as non-drawable evidence
and a named-point reference. When the SAME original publishes that point's
coordinates, its source graticule may supply a two-position straight candidate.
No AeroDB, prior reader result, external point or assumed datum is an input.
Unknown position, identity, calibration or contradictory coordinates stay unknown.

The supported small thin dashed rectangle with source X marks is kept as an
unqualified cartographic symbol, outside flight candidates. Its precise meaning
is not guessed. Other rectangles, including one carrying its own arrow, keep the
ordinary reading path. Neither change certifies complete circuits or absence.

The durable grammar, exact wire fields, budgets and source requirements are in
frame/aerodb/SPEC.md, “VAC/VACH cartographic references and non-flight boxes”.
The automatic source epoch is 44 (single constant in vac_auto.py); reviewed
selection keeps its previous behaviour. New helpers are country-independent.

## Reproduction and tests

Run `python -m unittest discover -s tests -p test_vac_cartographic_symbols.py`:
30 fabricated cases, including exact bounds and immediately outside, translated/
rotated/reversed source paths, genuine flight shapes, ambiguous labels, VACH,
physical source pages, datum unknown, invalid calibration, conflicting published
coordinates, deterministic replay and independence of previous output/AeroDB.

Run the unittest discovery scope `test_vac*.py` plus
`test_procedure_delivery_contract.py`: **607 tests passed, zero failures/errors,
zero skips**. No noreg or Chromium. Python-only changes: format_sources reports
zero blocks in its JS/CSS/HTML scope; no browser formatting check is applicable.

Original source replays use pdf_guard's child (120 seconds, 768 MiB per original),
local-first immutable PDFs and before/after source readers. The baseline is
origin/v3 bd57de265. Source hashes are checked again after reading. Old hands,
categories and calibrations compare exactly; retained trace positions/metadata
are compared by source fragments, independently of generated trace IDs.
Every removed flight fragment must have a new reference/symbol proof.

Private originals and reproducible scripts/reports remain under data/local:
`reader-session/vac-symbols/{panel.py,panel_child.py,panel-proof.json,tests.json}`.
No local source paths, PDF extracts or coordinates are test fixtures in Git.

## Original results

LFRS page 1: eight supported break symbols (W2, W1, E1, E2, E3, W4, NE, W3)
become point references. All eight coordinates come from physical page 5 of that
same original; each straight link has exactly two positions and unknown datum,
with requiresReview. The page has four ordinary traces instead of twelve glyphs/
traces. Page 2 and its existing calibration status are preserved, not certified.
This lot does not solve all Nantes mains or its uncalibrated map.

LFRK page 2: the small dashed box leaves the flown-candidate collection (one to
zero); its source polygon and X marks remain non-drawable evidence. Page 1's six
traces remain. This is not a classification of runway operational status.

LFLJ page 1: two supported break symbols become explicit references with unknown
target labels/coordinates; twelve ordinary traces remain instead of fourteen.
No external point is selected to close them. Circuit completeness stays open.

## Owner integration gates and remaining work

No consumer file, active base, publish_dist list, launcher gate or tool fingerprint
is changed here. Before deployment the owner must distribute
`vac_cartographic_symbols.py` and `vac_named_references.py`, fingerprint them,
review automatic epoch 44 and transport/render pointReferences. The two-position
link remains a review candidate until datum/georeferencing qualification. It is
not a ready WGS84 GeoJSON route or an operational permission.

Missing/ambiguous labels or same-original coordinates stay unresolved. Other
editorial break shapes need their own source qualification; no nearest-point
heuristic is introduced. Existing unread hands/tracks remain debt. **LFSB stays
technical debt and is not replayed.** After this user-prioritised correction,
resume inexpensive country coverage by existing families: AWY, then SID/STAR/APP.

## Reference AD replay status

The following is a preservation/reclassification check, not a claim that every
runway, hand or circuit is complete. `preserved` means the previous source hands,
categories, calibrations and remaining trace geometry are unchanged. Existing
unknowns stay unknown. The mandatory twelve AD are identified below.

**28 originals, 203 physical PDF pages, all preservation checks passed.**

| AD | Kind | PDF pages | Reference panel | Result |
| --- | --- | ---: | --- | --- |
| LFRN | VAC | 7 | mandatory | preserved |
| LFRS | VAC | 8 | mandatory | preserved; 8 point references, 8 resolved |
| LFST | VAC | 7 | mandatory | preserved |
| LFTW | VAC | 8 | mandatory | preserved |
| LFPN | VAC | 12 | mandatory | preserved |
| LFBD | VAC | 8 | mandatory | preserved |
| LFLJ | VAC | 6 | mandatory | preserved; 2 point references, 0 resolved |
| LFLC | VAC | 10 | mandatory | preserved |
| LFMI | VAC | 8 | mandatory | preserved |
| LFMD | VAC | 14 | mandatory | preserved |
| LFLE | VAC | 3 | mandatory | preserved |
| LFMX | VAC | 4 | mandatory | preserved |
| LFPB | VAC | 9 | extended | preserved |
| LFMN | VAC | 9 | extended | preserved |
| LFAO | VAC | 3 | extended | preserved |
| LFAI | VAC | 4 | extended | preserved |
| LFAT | VAC | 5 | extended | preserved |
| LFAU | VAC | 2 | extended | preserved |
| LFAW | VAC | 2 | extended | preserved |
| LFBA | VAC | 5 | extended | preserved |
| LFML | VAC | 10 | extended | preserved |
| LFMT | VAC | 11 | extended | preserved |
| LFBD | VACH | 9 | extended | preserved |
| LFML | VACH | 13 | extended | preserved |
| LFMT | VACH | 10 | extended | preserved |
| LFRD | VAC | 7 | extended | preserved |
| LFMG | VAC | 3 | extended | preserved |
| LFRK | VAC | 6 | extended | preserved; 1 non-flight box excluded |
