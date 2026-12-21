# LFRN SID grouping: source-title overprints

## Source result

The retained 26 November 2026 edition publishes RWY10/RWY28, not RWY11.
The RWY28 PDF paints each complete title 46 times at identical positions and
also paints partial letter runs. Ordinary text joining concatenated those copies
and lost the first three procedure separators. The correction belongs to the
common source PDF text adapter; no airport, exit-name or file switch is added.

Same-original native words prove the four headings before any leg is grouped.
The unchanged French parser and build_aerodrome then return nine SID records:

| Runway | SID | Exit |
| --- | --- | --- |
| 10 | GODAN 5R | GODAN |
| 10 | GODAN 5S | GODAN |
| 10 | TABIL 5T | TABIL |
| 10 | ATNIS 5T | ATNIS |
| 10 | LABUL 5T | LABUL |
| 28 | GODAN 5W | GODAN |
| 28 | TABIL 5W | TABIL |
| 28 | ATNIS 5V | ATNIS |
| 28 | LABUL 5V | LABUL |

RWY10: 15/15 source leg rows, five groups, unchanged complete table result.
RWY28: 17/17 source leg rows, four labelled groups instead of two. Grouping and
exit/runway association are verified; this is not operational route clearance
or a claim that all endpoint positions/constraints in the AIP are complete.

## Tests and preservation

13 new wholly fabricated tests cover duplicate/split source titles, exact source
positions, no nearest-heading choice, ambiguous/absent/displaced native proof,
adjacent values, source constraints, non-overprinted pages, repeated replay and
presence/absence of old products/base. Fragment, word, title, character, native
character-before-dedup and work limits have exact-bound and next/refusal cases.
All **448 procedure tests pass**, zero errors/failures/skips; no noreg/browser.

Twenty-two originals are compared on physical page 1 against exact committed
proc_pdf code at 25f66ef833609ee40cc3b23e3a47e01eedf5d3c6. Every actual byte hash is
checked before/after. Only LFRN RWY28 changes; the other 21 row lists are identical.

| Source page | Result |
| --- | --- |
| AD_2_LFRN_DATA_SID_RWY10_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFRN_DATA_SID_RWY28_RNAV_CODE_01.pdf | four proved headings restored |
| AD_2_LFRS_DATA_SID_RWY03_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFRS_DATA_SID_RWY21_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFBD_DATA_SID_RWY05_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFBD_DATA_SID_RWY23_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFML_DATA_SID_RWY13_RNAV_NORD_CODE_01.pdf | unchanged |
| AD_2_LFML_DATA_SID_RWY13_RNAV_SUD_EST_CODE_01.pdf | unchanged |
| AD_2_LFST_DATA_SID_RWY05_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFST_DATA_SID_RWY23_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFLC_DATA_SID_RWY08_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFLC_DATA_SID_RWY26_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFMN_DATA_SID_RWY04L-04R_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFMN_DATA_SID_RWY04L-04R_RNAV_CODE_02.pdf | unchanged |
| AD_2_LFPO_DATA_SID_RWY06-07_RNAV_POGO_LFPG_CODE_01.pdf | unchanged |
| AD_2_LFPO_DATA_SID_RWY06_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFPG_DATA_SID_RWY08L-08R_POGO_LFPO_RNAV_CODE_01.pdf | unchanged |
| AD_2_LFPG_DATA_SID_RWY08L-08R_RNAV_CODE_01.pdf | unchanged |
| EK_AD_2_EKBI_SID_RNAV_09_1_en.pdf | unchanged |
| LH_AD_2_LHBC_STAR_17L35R_en.pdf | unchanged |
| LE_AD_2_GCFV_SID_1_en.pdf | unchanged |
| BG_AD_2_BGBW_SID_RWY_24_en.pdf | unchanged |

## Contract, distribution and replay

The durable rule/bounds are in frame/aerodb/SPEC.md, “Exact overprinted procedure
titles in source PDF text”. proc_pdf_titles is a pure subordinate, version 1.
The result-producing French stamp is proc_sia.READER=3; the helper is in the
distribution list. No procedure register, source profile, active dataset or
AeroDB product is written. Optional native-word decoding is lazy and source-only.

Private reproducible scripts and original proof are under data/local:
reader-session/chart-references/{sid-preserve.py,sid-preserve-child.py,
sid-preservation.json,lfrn.py,lfrn_child.py,lfrn-sid-proof.json,sid-tests.json}.
The originals stay under the existing aip-replay/work/fr-2026-11-26/raw/LFRN.
Test PDFs/values are invented, never extracts of these originals.

## VAC reference-panel status

No VAC reader changes here. LFRN, LFRS, LFST, LFTW, LFPN, LFBD, LFLJ, LFLC,
LFMI, LFMD, LFLE and LFMX VAC are **not replayed in this procedure-only fix**.
Their latest twelve-original replay remains the preceding chart-reference lot.
The SID samples of some same aerodromes above are not VAC replays. LFSB remains
technical debt. Resume cheap AWY country coverage, then SID/STAR/APP.
