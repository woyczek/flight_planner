# Thailand: shared Annex route/point reuse

## Scope and actual original replay

Thailand routes and points are **1-I**: author-readable candidate, integration
pending. No country-specific parser or live declaration is added. The existing
Annex reader has a closed grouped-annex/scoped-short structural variant and
one small pure helper, aip/scoped_annex.py. The source declares its datum for
the Bangkok FIR; GEN and all ENR members have matching effective metadata.

The retained official edition is **26 November 2026, AIRAC AMDT 12/26**.
Fresh original-byte replay through package.read_members, annex_package and
common.convert_package returns **345 points, 570 distinct directed endpoint
segments on 132 joined routes**, from 135 route headings. Every retained segment
has published series/direction: 135 F, 397 FB and 38 B. **544** have readable
vertical limits; **26** retain a mixed feet/FL lower boundary as unknown.
The reader reports **64 unread/unjoined events**, no conflicting points and
one printed-precision reconciliation. These are not 64 missing routes, and
none is bridged. Neither national completeness nor operational validity is claimed.

Each segment retains own source-member/table/row location, raw magnetic track,
raw vertical band, published title, header availability and table remarks.
Navigation capability remains in its source title; availability/eligibility and
other constraints remain incomplete. No aircraft permission or H24 operational
availability is inferred. Unknown vertical reference stays unknown.

All original bytes and URL/hash manifests are under
`data/local/reader-session/thailand-reuse/`. `replay-thailand.py`, alongside that
folder, starts from those bytes, verifies every hash before/after, constructs an
explicitly labelled local replay ZIP, and runs production capture/conversion.
The ZIP is **not a publisher package**. A complete PDF is linked by the source
cover; no complete HTML publisher archive/intake is established by this sample.
Normal intake and byte-provenance binding remain owner work. New HTML sources
have sha256 only, never invented PDF page numbers.

## Verification and gates

- 32 new wholly invented tests cover both physical layouts, all F/B/FB positions,
  explicit source positions and a separate country-declaration scenario, no
  inferred units/datum, malformed rows, retained conditions, exact boundaries
  and repeatability with/without prior output/base and with all file IO denied.
- **260 selected invented shared-reader/procedure tests pass**, without skips;
  the scope and counts are recorded in private tests.json. No noreg or browser runs. Existing declared users and their case
  scopes are derived by reader_reuse_usage.py, not maintained as a second list.
- 34 full result/refusal comparisons are identical to the pre-lot implementation.
  They include fresh originals: Estonia 119 points/10 segments, Kazakhstan
  820/1,215, Kyrgyzstan 84/83 and Armenia 41/35, plus invented Estonian/Latvian
  flow and damaged-input scenarios. This is preservation evidence, not new gains.
- The generic intake audit is **not green**: inherited module-import dynamic-code
  is reported; dependent checks do not run. The existing-module flag also
  requires human review for this fix: six broken, four held and five human
  points. The complete result stays in audit.jsonl;
  no guard is disabled and no test green is substituted for that review.
- The candidate deliberately has cases=[]: schema validation reports exactly
  the missing country case binding. The owner must assign/record the country
  cases, review the changed shared reader and audit, include scoped_annex.py in
  distribution/fingerprints, establish normal intake and bind original bytes.
  No active source, registry, generated progress/index, AeroDB or launcher changes.

## Procedure follow-up

One official AD HTML links 186 PDF charts. This is evidence of available links,
not 186 decoded procedures. Only a SID schematic and its explicitly named first
Tabular Description were taken, each retained with its own sha256. The latter
has a raster table, native headings but no native ruled-grid table. It visibly
has twelve columns including VPA/TCH, whereas the existing serial coding family
has eleven. Its initial VA/DF legs also need their own treatment. No SID/STAR/APP
country stage is promoted. Next: faithful bounded OCR capture and comparison of
the twelve-column form, with separate original coordinate-list provenance;
no dropped column, copied country parser or cross-document guessed position.

## Mandatory VAC reference status for this extension

| AD | This lot |
| --- | --- |
| LFRN | Not replayed; no VAC code changed. |
| LFRS | Not replayed; no VAC code changed. |
| LFST | Not replayed; no VAC code changed. |
| LFTW | Not replayed; no VAC code changed. |
| LFPN | Not replayed; no VAC code changed. |
| LFBD | Not replayed; no VAC code changed. |
| LFLJ | Not replayed; no VAC code changed. |
| LFLC | Not replayed; no VAC code changed. |
| LFMI | Not replayed; no VAC code changed. |
| LFMD | Not replayed; no VAC code changed. |
| LFLE | Not replayed; no VAC code changed. |
| LFMX | Not replayed; no VAC code changed. |

The preceding three-original diagnostic remains separate source/transport
work; it is not a new reference-panel replay or a changed Map verdict.
**LFSB remains technical debt**, untouched and not replayed.
