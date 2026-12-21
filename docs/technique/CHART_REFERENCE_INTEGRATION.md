# Shared chart-reference detector integration

## What is connected

The existing native-sign classifier now runs in the common IAC/SID/STAR plan
child as well as automatic and reviewed VAC/VACH reading. No country-specific
copy, procedure registry or country profile is introduced. Helpers are in the
distribution and reader fingerprints; automatic epoch 44 is readable and the
reviewed reader is 0.3.4. No active data is installed or published.

Procedure-plan source signs are pointReferences metadata, never plotted teeth
or ARINC legs. Source coordinates are not supplied by an outside base. A positive
named sign on an IFR plan is proved with fabricated pages; the real IFR sample
below does not establish a new positive sign family. Unknowns remain unknown.
The closed packet/validator and inclusive budgets are specified in
frame/aerodb/SPEC.md, “Shared procedure-plan directional reference facts”.

## Tests

618 tests passed, zero failures/errors/skips: `test_vac*.py`,
`test_chart_reference_facts.py`, `test_procedure_delivery_contract.py`.
Eleven new fabricated tests cover real PDF-child calls for IAC/SID/STAR, reviewed
VAC/VACH filtering, legacy and calibration preservation, manifest/source identity,
closed malformed input, inclusive count/size boundaries, source cycle and replay
without prior products/base. No noreg or browser. Python formatting scope: zero
JS/CSS/HTML blocks. Optional PDF libraries run in bounded source children.

## Mandatory original VAC panel

All twelve mandatory AD replayed; 95 physical pages. Original hashes are
checked again after reading. Hands, categories, calibrations and retained trace
geometry are preserved against the exact origin/v3 bd57 source baseline.
This includes the preceding symbol correction; the automatic path has no new
geometry change in this integration. It is not a completeness/absence certificate.

| AD | PDF pages | Replayed | Result |
| --- | ---: | --- | --- |
| LFRN | 7 | yes | preserved |
| LFRS | 8 | yes | preserved; 8 references, 8 resolved |
| LFST | 7 | yes | preserved |
| LFTW | 8 | yes | preserved |
| LFPN | 12 | yes | preserved |
| LFBD | 8 | yes | preserved |
| LFLJ | 6 | yes | preserved; 2 references, 0 resolved |
| LFLC | 10 | yes | preserved |
| LFMI | 8 | yes | preserved |
| LFMD | 14 | yes | preserved |
| LFLE | 3 | yes | preserved |
| LFMX | 4 | yes | preserved |

LFSB stays technical debt and is not replayed.

## Original IFR preservation sample

The same before/after child compares complete graticule/mark readings while
revalidating new source facts against the actual byte hash and physical page.
The existing first two plan pages and twelve-page document limit remain.

| Original | Pages visited | Reference result | Graticule/marks |
| --- | ---: | --- | --- |
| AD_2_LFRN_IAC_RWY28_FNA_ILS_LOC.pdf | 1 | p1: read, 0 signs | unchanged |
| EK_AD_2_EKBI_SID_RNAV_09_1_en.pdf | 1 | p1: read, 0 signs | unchanged |
| LH_AD_2_LHBC_STAR_17L35R_en.pdf | 2 | p1: read, 0 signs; p2: read, 0 signs | unchanged |
| LE_AD_2_GCFV_SID_1_en.pdf | 2 | p1: unread (source-bound), 0 signs; p2: read, 0 signs | unchanged |

A source-bound result is explicitly unread, never zero-sign proof. No guessed
endpoint is substituted. Raster plans are unread for this native-vector detector.

## LFRN SID question: source and reading are different

The retained 26 November 2026 edition contains SID tables for **RWY10 and RWY28**,
not RWY11. Both originals were read, rendered and visually checked.

| Exit | RWY10 source | RWY28 source |
| --- | --- | --- |
| LABUL | 5T | 5V |
| ATNIS | 5T | 5V |
| TABIL | 5T | 5W |
| GODAN | 5R and 5S | 5W |

The exact production French functions rows_from_pdf, parse_code_table and
verify_page were replayed on these original bytes, without AeroDB inputs:

- RWY10: all five labelled groups are returned; 15/15 leg rows read.
- RWY28: only two groups are returned, one unlabelled aggregate and LABUL 5V,
  although the source prints four SID. All 17/17 leg rows being read does NOT
  prove correct procedure grouping. The old page verification still says true.

**Open, separate reader correction:** source-position/title grouping on the
RWY28 table must be qualified on fabricated pages; do not claim that all four
SID are correctly available from the current reader. This lot changes neither
the French table parser nor installed AeroDB procedures. The current contents
of a pilot workstation base are not inferred from source replay.

## Reproducible private evidence

Originals and replay scripts stay under data/local. This lot retains
`reader-session/chart-references/{ifr.py,ifr_child.py,ifr-proof.json,
vac-panel.py,vac-panel-proof.json,lfrn.py,lfrn_child.py,lfrn-sid-proof.json,tests.json}`.
Their actual-source hashes and reader-file hashes are recorded in delivery-proof.json.
No original excerpt or account data is a committed test.

After this correction, cheap shared-reader AWY coverage remains first, then
SID/STAR/APP. LFSB and unsupported sign variants remain explicit debt.
