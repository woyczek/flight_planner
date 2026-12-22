# VAC/VACH source cotes and independent controls

## Delivered facts and limits

A compact altitude/height pair is never made from two legends. Up to 128
source-positioned observations per trace now travel through the launcher and
Map, with each own reference and aircraft category. Unknown references remain
unknown. Structured observations are not judged against a global aerodrome
elevation. The separate pure vertical audit accepts explicit source-qualified
threshold/aerodrome/terrain controls and exact bindings, preserves all evidence,
and returns consistent/conflict/unverifiable without changing a source value.

**Automatic source binding is not complete.** The original replay retains
11 cote observations as unverifiable: their reference origin, vertical datum,
rounding precision and exact control binding are not established. This is not
a certificate that the chart values are wrong or right. LFRS's actual AD 2.12
source gives THR 03 73 ft, THR 21 87 ft and DTHR 21 83 ft. The SIA original separately publishes AD elevation 90 ft; this is the primary
AD-level control, not a threshold average. Its separate
1100 (1000) and 800 (700) source captions are preserved. Do not select one
threshold, use the AD elevation for every AGL track, or combine those captions.

The retained SIA XML contains 876 Ahp, 2082 Rcp, 1549 Rdn and 13861 Obs
records. It is an original, not an AeroDB lookup. Obstacle top minus its own
height is not independent terrain evidence for checking that same pair.
Horizontal codeDatum does not establish a vertical datum.

## Original preservation panel

These are guarded full-reader comparisons against 713c6b147. All hands,
runway verdicts, calages and source geometry/metadata stay identical. The point
counts are coordinate-table observations, not circuit completeness claims.

| AD | Original replay | Reporting points before → after |
| --- | --- | --- |
| LFRN | preserved | 7 → 7 |
| LFRS | preserved, both pages | 11 → 11 |
| LFST | preserved | 12 → 12 |
| LFTW | preserved | 12 → 12 |
| LFPN | preserved | 0 → 0 |
| LFBD | preserved | 10 → 10 |
| LFLJ | preserved | 5 → 5 |
| LFLC | preserved | 7 → 7 |
| LFMI | preserved | 15 → 15 |
| LFMD | preserved | 17 → 18 |
| LFLE | preserved | 0 → 0 |
| LFMX | preserved | 0 → 0 |
| LFML VACH | preserved, both pages | 12 → 19 |
| LFSB | not replayed | technical debt |

LFML now retains the published HA/HB/HC/HD/W2/NE reporting codes, including
column-glued constraints and printed terminal arrow marks. No base position
fills a missing source coordinate.

The new display-only whole-extent page-copy guard is proved on invented
different-scale pages and category/cote counterexamples. The real LFML
replay still has 21 display traces and proves zero eligible whole-extent
copies: it does **not** close the reported partial-overlap/calage issue.
No source track is deleted, and partial overlap clipping remains unfinished.

## ENR VFR source work

Both requested Mediterranean/Channel PDF originals are retained under
data/local with byte hashes. The native prototype returns 44/16 source
fragments, no geographic geometry or installation. Its current acquisition
excludes green source objects, so helicopter-route capture is unfinished.
Printed chart revision is distinct from an unknown AIRAC cycle.
The ENR 3.2 mentions include IFR helicopter-route VFR/VMC restrictions; they
must not make every IFR airway an unrestricted VFR route. The ENR 3.3 table
and source-complete/georeferenced national VFR assembly remain outstanding.

## Verification and resumption

703 targeted Python tests pass. Standalone Node tests cover category transport,
reference endpoints, structured cotes and whole-extent copies (101 assertions).
The two production JS formatter pairs have identical Acorn syntax trees.
No browser, Chromium or noreg runner was used. This is source preservation,
not certification of complete circuit reading.

Private originals, hashes, panel-proof.json, vertical-original-proof.json and
unit-summary.json are under data/local/reader-session/vfr-enr-vach/.
The vertical evaluator has no file/base/old-output access and deterministic
invented counterproofs; exact resource ceilings and one beyond are tested.

Resume shared-reader AWY reuse with the retained Polish IndSub pages, then
SID/STAR/APP. Existing France/UK candidates remain as recorded; this cote
lot adds no country or active source. LFSB stays technical debt.
