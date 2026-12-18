# VAC/VACH source-reader contract

The normative wire and finite rules are in [AeroDB SPEC](../../frame/aerodb/SPEC.md),
“VAC/VACH drawn tracks and entry indications”. This guide separates three outputs.

| Source evidence | Returned information | Drawable flight geometry |
| --- | --- | --- |
| Curved MG/MD entry indication | Hand when read, runway when read, aircraft category, captions and original sha256/page | No shaft, curve or tip in primary features |
| Published full or partial track | At most 15 characteristic positions TOTAL, original fragments, shape status and measured approximation error | Yes, candidate geometry; geographical points only with source calibration |
| Unresolved mark, missing calibration or failed interpretation | Positioned original evidence where available, explicit unread/reason | No invented connection, hand, runway, category or geographic position |

A published long/multi-turn or closed circuit remains a track even when it
contains arrowheads. Two opposing entry branches sharing a point do not become
a circuit. VAC and VACH are different document families and retain different
original identities, even where an AD's sheets overlap.

`automatic_seed` exposes page `traceModel` records. `extract_automatic` also
exposes `vac.traceModels`, `vac.entryIndications`, and calibrated primary geometry
in `vac.charts.<VAC|VACH>.pages[].features`. Native diagnostic collections remain
source evidence, not an alternative drawing collection. A trace's `metadata`
contains aircraft scope, phase, altitude/height observations, preference,
additional indications and their source positions. Green source ink means
helicopter, purple means departure. An unspecified aircraft family is `all` with
`aircraftScope=default-all`; this is not an operating permission. A user-coloured
screenshot never supplies source ink. A dotted line alone supplies no aircraft
category or preference; an explicit matching legend or pictogram must do so.

Fifteen positions is a trace-wide bound, not a per-section allowance. Reduction
keeps endpoints and characteristic shape and reports the maximum PDF-space
error against the native samples. More source points never cause prefix
truncation. A closed source loop includes its closing position within the bound.
The 0.35-point approximation objective can remain unmet: the error and unread
flag must survive review. This is not a certified geographic accuracy estimate.

Only uniquely facing, collinear sections beneath actual positioned source text
or a recognised source pictogram may be continued. Mask, endpoints, gap, angle
and reconstruction status remain addressable. No mask, ambiguity, crossings,
contradictory styles or unsupported glyphs leave separate partial paths.

Altitude/height observations require an explicit source unit. Unknown vertical
references remain null; an unassigned number remains unassigned. Other nearby
captions remain literal evidence if their role is not understood. Notes on every
original page remain available separately and cannot silently become a
restriction attached to an arbitrary nearby track.

Readers accept original documents and parameters only. They never consult
AeroDB, thresholds in proc/, another reader product or their previous output.
Source identity is the content sha256 plus physical PDF page (1..2000). A missing
AIRAC statement stays an unknown cycle. No reference expectation repairs a
source reading. The six-condition absence proof and closed runway doubt reasons
remain required; this track model certifies no new absence or operational hand.

The owner version is defined once in each reader. Any detector, interpretation,
calibration or parameter change invalidates its cache through source hashes,
version and parameters. Invented positive/negative, position, exact-boundary and
disk-independence tests accompany changes. Actual source-panel replays and their
hashes stay under data/local and never become test fixtures or active output.


Reviewed selections obey the same contract (owner VERSION=0.3.0): selected entry
subpaths are metadata only; a different drawn subpath survives. Fifteen positions
is shared across all sections of one feature. Too many disconnected endpoints
returns drawable=false with sourceSelection and an unread reason, never a prefix.
Blind nearest-endpoint stitching is disabled: source-mask proof or an explicitly
supplied reviewed continuation is required. Review parameters and source/model
outputs have separate finite bounds, and absent source pages/vectors refuse
clearly. A shared helper change affecting both readers must advance both owner
versions. Existing feature aliases remain for existing extractors; new proofs
use sha256/page. Consumer integration remains the owner's separate review.


The automatic epoch is now 37. Its source-only calibration fallback reads spaced
LAT/LONG reference labels and positioned upright degree/minute cartouches. A
printed pair is not promoted to an ARP/threshold or a datum certificate. A source
caption is not repaired from a zero-like mark and cannot bypass physical tick,
fit, aspect or frame checks. Successful previous calibrations are kept unchanged.
The helper source identities, both component boxes and reference text spans are
retained. The exact bounds/refusals are normative in SPEC. The reviewed owner
0.3.0 retains its explicitly supplied calibration parameters and is unchanged.


The combined automatic owner is epoch 38. Metadata-only entries can now reuse a
unique positive same-original/page/kind/hand turn proof to name their runway,
by exact source fragment identity. An object ref covering another subpath is
not sufficient. Conflicts stay runwayCandidates/unread; no default runway is
chosen and a missing source hash is not a new proof. Per-aircraft indications
on one runway remain separate; this is not a global runway hand verdict.
The native entry remains non-drawable. Actual drawn circuits remain drawable.

Integration handoff: the ZIP/fingerprint must include the five previously added
model/capture/geometry/metadata/word helpers AND vac_reference_pair.py plus
vac_graticule_labels.py. AeroDB owns that integration and launcher acceptance;
epoch 36 acceptance alone does not accept epoch 38. This source lot changes
neither table and installs no output. See SPEC for exact paths and wire rules.

### Page-local reference refusal

A page above 200,000 text characters or with an unread reference-pair result
is isolated, with source identity and a closed reason in pageFailures and
quality.unreadPages. Later pages keep their physical PDF numbers. Source page
coverage remains incomplete, so no circuit absence can follow from the skipped
page. Automatic epoch 39 requires consumer-owned acceptance review.

### Independent maps within one source page

A supported multi-map page has no page-wide calibration: each disjoint original
frame gets its own fitted axes, map model and mapId/calibrationId on features.
Missing, overlapping or ambiguous frames stay unread. Native objects are never
projected with a neighbour's scale. Known secondary drawings without a readable
independent grid remain in mapPanelEvidence.unreadDrawings. Reviewed feature
selections likewise require their own explicit calibration and map bounds.
Source identity remains sha256 and physical page. See SPEC for exact limits.

Automatic epoch 40 and reviewed 0.3.1 require integration review/fingerprints;
no launcher acceptance table, ZIP manifest or active dataset is changed here.
The two-grid source family is proved on invented complete PDFs. No retained
reference original currently has two recognised graduated frames; broader
multi-map drawing families remain debt. LFSB remains outside the replay.
