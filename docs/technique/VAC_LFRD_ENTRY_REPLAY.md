# LFRD source entry indications

## Reproduced defect and correction

The retained AD 2 LFRD VAC of 11 June 2026 has seven physical PDF pages.
The reader detected the MG curve for runway 35 but could not associate its arrow
with the displaced reciprocal printed designators. The bounded reciprocal
source-label grammar now admits 45 PDF points, with the same axis/ambiguity
checks and independent immediate-caption limit. Actual replay recovers **35 MG**.
The other read source hands remain **17 MD, 11 MG and 29 MD**. The four curved
entry signs are metadata, drawable=false, without added track vertices.

## ULM remains an explicit unresolved source family

The original also contains two thinner dashed entry curves and aircraft
pictograms. Their native pattern is retained, but they are not yet qualified as
metadata-only signs associated with runways 17R/35L. The source text reserves
that strip for authorised ULM; this is not enough to assign a curve or copy a
hand from runway 17/35. The current reader does **not** deliver qualified ULM
hands for that pair. Do not describe this part as fixed or use a default hand.

Next executable action: qualify the thin dashed arrow/curve and its published
runway/category binding from supplied originals, with invented positive/negative
and source-position cases. Keep ordinary dashed full/partial tracks drawable;
never remove them merely because they carry an arrow. No airport-specific path
IDs or base/product input may select the category. Return unknown when the
printed suffix/category association cannot be proved. LFSB stays separate debt.

## Tests and source replay

Six new invented tests cover the inclusive 45-point bound and next value,
missing/damaged/duplicate/outside-map labels, both source hands as metadata
without drawn entry geometry, and pure replay. **528 tests passed** (520 VAC and eight delivery-contract cases), including
the updated reviewed version; the final result is recorded in the private
tests.json. No noreg or Chromium. Actual source bytes and private
before/after readings are retained in data/local/reader-session/lfrd-entry-fix/.
No output of a reader or AeroDB base was used as reader input. The before/after
comparison is an audit of two independent readings of the same original.

All twelve mandatory reference AD were replayed before and after the grammar
change. Every existing hand observation, native fragment commands/positions
and calibration was preserved. This is a preservation check, not certification
of complete circuit reading or absence.

| AD | Read hand rows before | After | Existing hands / geometry / calage |
| --- | ---: | ---: | --- |
| LFRN | 4 | 4 | Preserved |
| LFRS | 1 | 1 | Preserved |
| LFST | 4 | 4 | Preserved |
| LFTW | 3 | 3 | Preserved |
| LFPN | 4 | 4 | Preserved |
| LFBD | 4 | 4 | Preserved |
| LFLJ | 1 | 1 | Preserved |
| LFLC | 4 | 4 | Preserved |
| LFMI | 4 | 4 | Preserved |
| LFMD | 4 | 4 | Preserved |
| LFLE | 4 | 4 | Preserved |
| LFMX | 0 | 0 | Preserved |

Automatic reader epoch **41**, reviewed reader **0.3.2**. The existing shared
helper changes both result identities. AeroDB owns launcher-version acceptance,
its fingerprint and active installation; no consumer gate was relaxed here.
The file set is unchanged, so there is no new helper to add to the ZIP list.
