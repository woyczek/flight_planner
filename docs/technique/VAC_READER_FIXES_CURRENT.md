# VAC/VACH reader fixes and original reference panel

## Scope and proof

Q-0410 adds closed aircraftBasis trace/heading/none from the reader through
the PDF child, retained-file validator and page, retaining old shapes and types.
Q-0411 keeps an unreconciled altitude/height pair as positioned raw evidence,
without two read cotes or any base/ground repair. Automatic epochs 45/46 and
reviewed versions 0.3.5/0.3.6 are separate fixes; source circuit_rows is unchanged.
Both automatic epochs remain readable for review, not validated.

Twenty-six retained original PDFs are replayed before/after. All source hashes,
source pages, point geometry, reconstruction/trace counts, legacy hand rows and
aircraftTypes/aircraftScope are identical. New provenance and doubtful pair
metadata are the intended changes. The twelve mandatory aerodromes follow.
Calibrated is a source-position count, not operational validation/completeness.

| AD | Physical pages read | Drawn traces / calibrated | Source hands read |
| --- | ---: | ---: | --- |
| LFRN | 7 | 14 / 14 | 10 MD; 14 MD; 28 MD; 32 MG |
| LFRS | 8 | 12 / 12 | 21 MD |
| LFST | 7 | 26 / 26 | 05 MD/MG; 23 MD/MG |
| LFTW | 8 | 9 / 9 | 18 MD/MG; 36 MG |
| LFPN | 12 | 21 / 21 | 07L MD; 07R MD; 25L MG; 25R MG |
| LFBD | 8 | 20 / 20 | 05 MG; 11 MG; 23 MG; 29 MG |
| LFLJ | 6 | 12 / 12 | 22 MD |
| LFLC | 10 | 14 / 13 | 01 MD; 08 MG; 19 MG; 26 MD |
| LFMI | 8 | 43 / 11 | 15 MD/MG; 33 MD/MG |
| LFMD | 14 | 19 / 19 | 04 MD; 17 MG; 22 MG; 35 MD |
| LFLE | 3 | 3 / 3 | 14 MD/MG; 32 MD/MG |
| LFMX | 4 | 8 / 5 | none read |

All twelve readings succeeded; no absence certificate or sole/preferred hand
is produced from this table. Source AIRAC cycles remain unknown where the
original did not establish them; the reader never borrows the workstation clock.

## Recipe status

- Q-0385: classify-once fix already present in 08052934fa; four workload unit
  cases are green. No duplicate fix.
- Q-0388: VAC callers already guarded by 500cab3621 and OCR completed by
  ed10e0c88. No duplicate opening/version path added.
- Q-0389: refreshed, not closed wholesale. LFLE 14/32 and LFMI 15/33 now
  retain BOTH hands. LFLE 14 MG has glider evidence; other category/preference
  bindings remain partial. LFMI 15 MD has powered-aircraft evidence; its other
  hand and preferred status stay unqualified. LFRN 10, LFPN 07R, LFLC 01/08/26
  and LFMD 04/17/22 are now present. LFRN 14L/32R and LFLC 08L/26R suffixes,
  LFRS 03 and LFMX hand binding still need source qualification. Never relabel
  a generic strip or supply an expected hand by aerodrome name.
- Q-0410: provenance fix supplied; heading-only evidence is distinguishable
  without changing aircraftTypes or colours. Legacy records without provenance
  are served with basis none, not guessed from aircraftScope.
- Q-0411: order fix supplied in both automatic channels. A reversed numeric
  pair is unqualified, not declared impossible globally: below-sea-level sites
  exist. Raw source text/location remains, and no number is swapped/clamped.

LFPB and LFMN were replayed as additional references. LFRD and all three
retained VACH originals (LFBD/LFML/LFMT) were replayed too. LFSB remains
technical debt and is not included in this replay. LFRS VACH was not locally
available under the retained-source convention; this is not concealed as a
successful VACH-specific replay. The order fix is exercised on its available
VAC and on invented VACH pairs.

## Checks and reproducibility

611 VAC unit tests, including six provenance and six pair methods, pass.
Twenty-one standalone Node assertions exercise the real page API/transport
without a browser. The formatted JS has the same Acorn AST before/after
formatting. No noreg or Chromium ran.

Private proof: data/local/reader-session/vac-fixes-current/comparison.json,
before/panel.json and panel.json, with full per-original reader JSON alongside.
A replay reads only original PDFs; these comparisons are audit tools writing
only private evidence, never feeding a reader or writing an AeroDB product.

No active data, operational permission, base crosscheck or complete circuit
coverage is implied. France VAC remains stage 2/4.
