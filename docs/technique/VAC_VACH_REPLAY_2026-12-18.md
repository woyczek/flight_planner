# VAC/VACH calibration coverage replay — 18 December 2026

Automatic epoch 38 (including the epoch-37 calibration extension) was replayed on the same retained originals, using only the
original PDFs under data/local. LFSB is explicitly excluded: it remains technical
debt and receives no new validation or completion claim in this lot.

25 originals (22 VAC + 3 VACH), 187 physical pages. There are still 420 drawn
source candidates. Calibrated candidates increase from **265 to 345 (+80)**;
75 remain in PDF coordinates only. The calibrated share of this retained panel
is 63.1% → 82.1%; this is not national, operational or active-Map coverage.
The 32 previously calibrated source pages keep exactly the same calibration and
geographical segment coordinates. All previous source candidate shapes and
runway/hand observations are preserved. Entry arrows remain metadata only.

497 invented VAC tests pass (the prior 457 plus 40 new cases); eight procedure
delivery-contract tests also pass. The new cases cover strict printed DMS pairs,
source text spans, hemispheres, no cross-prose coordinate borrowing, native
upright character proof, positioned split graticule captions, ambiguity, unread
digits, geographic bounds, exact count/work/output limits, source calibration
and no-IO determinism. No noreg, Chromium, new download, active install or caller
wiring was performed.

| AD | Kind | Pages | Calibrated before → after | Gain | Source candidates | Max PDF positions | Test/replay status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| LFRN | VAC | 7 | 14 → 14 | 0 | 14 | 15 | PASS source/model invariants and preservation; approximation warning retained |
| LFRS | VAC | 8 | 20 → 20 | 0 | 20 | 15 | PASS source/model invariants and preservation; approximation warning retained |
| LFST | VAC | 7 | 8 → 26 | 18 | 26 | 13 | PASS source/model invariants and preservation |
| LFTW | VAC | 8 | 0 → 9 | 9 | 9 | 5 | PASS source/model invariants and preservation |
| LFPN | VAC | 12 | 21 → 21 | 0 | 21 | 15 | PASS source/model invariants and preservation; approximation warning retained |
| LFBD | VAC | 8 | 20 → 20 | 0 | 20 | 5 | PASS source/model invariants and preservation |
| LFLJ | VAC | 6 | 14 → 14 | 0 | 14 | 12 | PASS source/model invariants and preservation |
| LFLC | VAC | 10 | 13 → 13 | 0 | 14 | 15 | PASS source/model invariants and preservation; source calibration still incomplete; approximation warning retained |
| LFMI | VAC | 8 | 11 → 11 | 0 | 43 | 15 | PASS source/model invariants and preservation; source calibration still incomplete; approximation warning retained |
| LFMD | VAC | 14 | 19 → 19 | 0 | 19 | 15 | PASS source/model invariants and preservation |
| LFLE | VAC | 3 | 3 → 3 | 0 | 3 | 9 | PASS source/model invariants and preservation |
| LFMX | VAC | 4 | 5 → 5 | 0 | 8 | 15 | PASS source/model invariants and preservation; source calibration still incomplete; approximation warning retained |
| LFPB | VAC | 9 | 17 → 17 | 0 | 17 | 5 | PASS source/model invariants and preservation |
| LFMN | VAC | 9 | 0 → 0 | 0 | 26 | 12 | PASS source/model invariants and preservation; source calibration still incomplete |
| LFAO | VAC | 3 | 4 → 4 | 0 | 4 | 13 | PASS source/model invariants and preservation |
| LFAI | VAC | 4 | 5 → 5 | 0 | 5 | 15 | PASS source/model invariants and preservation; approximation warning retained |
| LFAT | VAC | 5 | 7 → 7 | 0 | 7 | 4 | PASS source/model invariants and preservation |
| LFAU | VAC | 2 | 1 → 1 | 0 | 1 | 11 | PASS source/model invariants and preservation |
| LFAW | VAC | 2 | 2 → 2 | 0 | 2 | 15 | PASS source/model invariants and preservation; approximation warning retained |
| LFBA | VAC | 5 | 9 → 9 | 0 | 9 | 2 | PASS source/model invariants and preservation |
| LFML | VAC | 10 | 24 → 24 | 0 | 24 | 10 | PASS source/model invariants and preservation |
| LFMT | VAC | 11 | 25 → 25 | 0 | 25 | 10 | PASS source/model invariants and preservation |
| LFBD | VACH | 9 | 0 → 35 | 35 | 35 | 15 | PASS source/model invariants and preservation; approximation warning retained |
| LFML | VACH | 13 | 6 → 24 | 18 | 24 | 10 | PASS source/model invariants and preservation |
| LFMT | VACH | 10 | 17 → 17 | 0 | 30 | 13 | PASS source/model invariants and preservation; source calibration still incomplete |
| LFSB | VAC | — | — | — | — | — | NOT REPLAYED: technical debt retained |

The four gains are LFST VAC +18, LFTW VAC +9, LFBD VACH +35 and LFML VACH +18.
They come from original printed reference labels and native upright graticule
captions; no source point, datum or threshold was imported from AeroDB.
A reference pair is labelled published-reference-pair, never a certified ARP or
threshold. Previously positive calibrations are never replaced by the fallback.

Remaining 75 PDF-only candidates: LFMN VAC 26, LFMI VAC 32, LFLC VAC 1,
LFMX VAC 3 and LFMT VACH 13. Unread native numeric glyphs, unsupported source
frames and insufficient read axes stay unqualified; no zero-like glyph repair,
cross-page calage copying or generic frame guess is made. Aircraft/preference,
parallel-runway, complete-circuit and absence qualification remains separate.
Source cycles remain unknown where no supported original AIRAC statement is
read. France VAC/VACH remains stage 2/4.

Private originals, full source readings, source hashes and preservation results:
`data/local/reader-session/vac-coverage-2026-12-18/{panel.json,preservation.json,delivery-summary.json}`.
`panel.py` and `panel_child.py` there reproduce the bounded automatic source replay.
The baseline is the identical-original epoch-36 replay of 17 December. Actual
source originals/values are not copied into invented tests or committed data.
The normative extension is in frame/aerodb/SPEC.md; the new helper files must
accompany epoch 37 and its consumer-owned source fingerprint review.

Metadata-only entry check: the panel has 95 entry indications, of which 67 have
a read runway and 28 remain unassigned. Eight fresh same-source turn bindings
that were previously missing from the metadata are now retained, in addition
to the native arrow bindings. The original source hand and aircraft category
stay unchanged. The baseline epoch-36 panel had 58 assigned entries; one extra
binding comes with source calibration and eight with the exact native-turn join.
Two aircraft-specific hands on one runway remain two separate indications, not
one global hand. Entry curves stay outside the drawn geometry collection.

Integration is still gated on the AeroDB-owned ZIP list and launcher acceptance:
the five epoch-36 helpers plus vac_reference_pair.py and vac_graticule_labels.py
must be distributed/fingerprinted, and epoch 38 must be reviewed/classified.
No manifest, acceptance table or active data was changed in this author lot.

### Page refusal and independent-map follow-up

Automatic epoch 40 / reviewed 0.3.1: 514 invented VAC tests and eight delivery
contract tests pass. The same 25 originals (187 physical pages, excluding LFSB)
were replayed: 420 source candidates, 345 calibrated features, 95 metadata-only
entries; all 38 previously calibrated pages and their complete features and
calibrations are unchanged against epoch 38. The per-AD rows above therefore
remain valid. No page-level refusal or model error occurred on these originals.

A fabricated complete PDF holds two disjoint maps with distinct scales. The
full automatic and reviewed APIs preserve the expected 2:1 geographical length
ratio, independent IDs and the 15-position ceiling. Missing axes, overlapping
frames, wrong-map selection and geographic-range failures do not borrow a
calibration. A fabricated two-page original proves that a text/ref-pair refusal
skips only its physical page; subsequent reporting points retain page 2.

None of the retained real originals has two supported graduated frames, so
there is no real-reference qualification for this new multi-map family yet.
Unsupported insets, drawings without their own readable grid and LFSB remain
technical debt. No operational hand or absence is qualified by these tests.
Private proof: data/local/reader-session/vac-page-panels-2026-12-18/
(panel.json, preservation.json and delivery-summary.json). No noreg, browser,
installation or push. Consumer-owned epoch/fingerprint acceptance is pending.
