# VAC/VACH reader fixes and original reference panel

## Current correction: source cotes, automatic 47 / reviewed 0.3.7

The LFRS original, physical PDF page 2 (ATT 01), now yields **1100 (1000)** on
its fixed-wing trace and **800 (700)** on its helicopter trace. Spot elevations
95/79 do not form cotes. Repeated overprinted digits no longer create 80000 or
7700. No ULM category is supplied for LFRS. ULM belongs to other source drawings
and now survives the compact transport alongside every other supported category.

Native local text frames qualify horizontal/stacked pairs. Only a uniquely
nearer path owns a read cote; competing paths retain positioned doubt. The
separate explicit categories of two circuits prevent their later joining, and
contradictory trace-established VAC/VACH categories prevent recall suppression.
Curved entry-hand signs remain metadata, never drawable circuit geometry.

**26/26 retained original PDFs replay successfully.** Every source hash, physical
page count, native/simplified trace point, calibrated feature vertex, calibrated
placement, hand row, per-trace/per-entry category and geometry count is preserved.
Seventeen cote-observation changes remove false combinations or qualify ownership;
LFMI's shared 1500 (1400) remains positioned but unassigned on two competing paths.
Thirty-eight mask-evidence changes reflect corrected native words/indices; their
reconstructed endpoints, gap and angle remain identical. Graticule evidence word
indices can shift after duplicate removal; their positions/calibration do not.
No unknown source unit, category, datum or AIRAC cycle is filled from the base.

Checks: **626 VAC Python unit methods**, **450 procedure unit methods**, **44
category transport + 21 provenance Node assertions**, standalone Acorn AST equality,
no noreg/browser. New fixtures are wholly invented, with exact limits and one-over,
orientation/spot-elevation competition, overprints, ambiguity and two-category
source circuits. Full private originals/replays and the reproducible comparison
remain under data/local/reader-session/vac-cote-association/. Nothing is installed.

## Mandatory reference panel

All twelve rows below replayed successfully; geometry, hands and categories are
unchanged by this correction. These are retained source indications, not a claim
that every circuit is complete or operationally validated. Existing gaps follow.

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
- Q-0411: numerical order guard plus the current native typography/ownership correction supplied in both automatic channels. A reversed numeric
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
