# Joint VAC/VACH reporting-point compilation

The shared compilation now consumes both retained originals of an aerodrome,
preserves their independent byte/page identities, and rebuilds when a VACH
arrives after an existing VAC-only result in the same acquisition cycle.
AeroDB serves these facts unchanged. The production Map selector preserves
distinct published identifiers even when their positions are close.

This delivery is confined to the Codex worktree. E:/DEFA-new was read only.
No data or server was installed there, and no push was made.

## Original replay

41 retained originals across 26 four-letter aerodrome identifiers pass source
extraction and publication-plan validation: 182 candidate points, including
32 additional codes on eight aerodromes compared with the same VAC originals
alone. This is measured retained-source coverage, not national completeness.
The numeric local heliport identifiers require a separate AeroDB identifier
contract; they are not silently represented as four-letter aerodromes.
Unread coordinate rows remain retained and counted. No source was refreshed.

| Aerodrome | Additional VACH point codes |
| --- | --- |
| LFBD | H, H1, H3 |
| LFML | HA, HB, HC, HD, NE, W2 |
| LFMN | HE, HS, HY, HZ, PE, PS, PX |
| LFMT | H1, HB, HD, HE, HL, HP |
| LFPG | NE, NW, SE, SW |
| LFPN | NH |
| LFPO | OH, PARC, SILIC |
| LFRS | HE, HW |

LFML was rebuilt in the Codex data repository through guarded source-text
reading, compile_corpus, vfr_import.plan and vfr_import.write. Its 19 points
pass the real AeroDB vfrRoutes API and the Map reportPoints selector, including
HA, HB, HC, HD, NE and W2. The source VAC sha256 is
47fe411dfb3cef78c6f54408da392f9b63edcac3342d9575882bef10a1c620ba; VACH is
fd4a966566d4fb2dc03ec273ad64348ea3614d45b4ff3624db3ad85f9496a081.

The production PDF child and parent validator also rebuild both LFML originals:
two calibrated pages each, with 21 VAC and 22 VACH raw drawn candidates retained.
These counts are not counts of complete traffic patterns. The unchanged
existing Map recall/classification still applies after calibration. No browser
render or active-server deployment is claimed.

## Reference panel preservation

Compared with the preceding committed reader on the same original bytes:

| AD | Calibrations | Previously read hands | Drawn candidates before / after |
| --- | --- | --- | --- |
| LFRN | preserved | preserved | 14 / 14 |
| LFRS | preserved | preserved | 10 / 10 |
| LFST | preserved | preserved | 22 / 22 |
| LFTW | preserved | preserved | 7 / 7 |
| LFPN | preserved | preserved | 21 / 21 |
| LFBD | preserved | preserved | 18 / 18 |
| LFLJ | preserved | preserved | 9 / 9 |
| LFLC | preserved | preserved | 13 / 13 |
| LFMI | preserved | preserved | 41 / 41 |
| LFMD | preserved | preserved | 19 / 19 |
| LFLE | preserved | preserved | 3 / 3 |
| LFMX | preserved | preserved | 8 / 8 |
| LFBI | preserved | preserved | 4 / 4 |
| LFMV | preserved | preserved | 7 / 7 |

Preservation does not close the existing incomplete-hand/category debts. LFSB
remains technical debt; its coordinate-row compilation is not circuit validation.

## LFRD page-one calibration

The source font explicitly maps StandardEncoding slot 39 to MT176 (degree).
PDFMiner exposes that slot as quoteright; the previous native decoder left it
unchanged, losing the longitude captions. The narrowly qualified font recovery
restores three positioned captions and page-one automatic graticule calibration.
The production PDF child and parent calage validator accept it; page two is
preserved. No ordinary apostrophe is interpreted as a degree. Epoch 54 is
understood for review, not operationally validated.

## Verification and next coverage work

678 invented VAC unit tests, 19 joint-compilation/arrival tests and 322 shared
AWY/procedure tests pass, plus Node tests through the actual AeroDB API and
Map selector. Formatting preserves the Map module's Acorn syntax tree.
No noreg or Chromium was used. Source/panel reports stay private under
data/local/reader-session/vach-compile/.

AWY resumes with the existing shared IndSub Polish candidate: 137 route
tables, 605 segments and 774 points replayed deterministically. See
[Poland shared-reader qualification](EAIP_POLAND_HTML_REUSE.md). Its intake
registration remains with AeroDB. Next: compatible AWY declarations, then
shared SID/STAR/APP coding layouts; no procedure-country gain is claimed here.
