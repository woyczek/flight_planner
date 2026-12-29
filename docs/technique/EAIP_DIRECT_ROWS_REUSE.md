# Shared direct point/outbound-leg HTML rows

The existing Annex package family now has a closed `tableStyle: direct-rows`
variant under published-columns. It reuses source identity/GEN datum checks,
bounded HTML capture, physical span expansion, the point registry, published
arrow interpretation and distance agreement. The new helper is structural:
no country, host or filename branch. Its distribution entry is included.

## Author coverage and outstanding work

| Retained publication | Confirmed segments | Joined routes | Points | Direction / both limits / navSpec |
| --- | ---: | ---: | ---: | --- |
| Mongolia, effective 24 December 2026, AMDT 9/2026, ENR 3.1/3.2/4.4 | 238 | 49 | 133 | 238 / 238 / 87 |
| Bahrain, effective 26 November 2026, AMDT 3/2026, ENR 3.2/4.4 | 132 | 29 | 119 | 132 / 123 / 132 |

Declarations: [Mongolia](EAIP_MONGOLIA_PROFILE_CANDIDATE.json) and
[Bahrain](EAIP_BAHRAIN_PROFILE_CANDIDATE.json). Both remain **1-I**, author MVP
reading with integration pending. The candidates are outside the live catalogue;
existing family K references are not allocated national cases. No active source,
procedure registry, generated progress table or base is changed.

For Mongolia there are no unread events, distance rejects or conflicting points
in these retained en-route inputs. This says nothing about operational conditions:
raw control, availability, lateral and accuracy material remains evidence with
explicit incomplete scope. Empty navigation requirements stay unknown. It is not
a certificate of all-AIP or operational national coverage.

For Bahrain, 30 source route headings produce 29 joined routes. **68 distance
checks fail** the existing 2 percent/0.25 NM concordance; two other unread events
remain counted. Those legs are rejected, with no shortcut through missing points.
Nine retained segments have unknown limits. Bare-foot vertical references remain
unknown even when a numeric foot value is read. Review the saved source-pair
checks before any refinement; no tolerance was relaxed to increase coverage.

## Source identity and datum

Original locations are [Mongolia ENR 3.1](https://ais.mn/files/aip/eAIP/valid/html/eAIP/ZM-ENR-3.1-en-MN.html),
[ENR 3.2](https://ais.mn/files/aip/eAIP/valid/html/eAIP/ZM-ENR-3.2-en-MN.html),
[GEN 2.1](https://ais.mn/files/aip/eAIP/valid/html/eAIP/ZM-GEN-2.1-en-MN.html),
and [Bahrain's official edition list](https://aim.mtt.gov.bh/eaip),
[ENR 3.2](https://aim.mtt.gov.bh/eAIP/2026-11-26-AIRAC/html/eAIP/OB-ENR-3.2-en-BH.html),
[GEN 2.1](https://aim.mtt.gov.bh/eAIP/2026-11-26-AIRAC/html/eAIP/OB-GEN-2.1-en-BH.html).
The locations, including the mutable valid alias, are attributes. Each retained
original is identified by its raw-byte SHA-256. Cover/GEN metadata, never a path
or clock, establishes the issue. Original member hashes are bound by the normal
common converter and retained in readerStamp/source evidence; HTML has no
invented PDF page. Constructed ZIPs are explicitly author replay bundles of
unchanged source bytes, not publisher-distributed packages.

Bahrain's metadata prints a joint coverage label. The declaration's bounded
sourceCoverage must match that exact label in every supplied role; its declared
country is still required visibly in the publication. This does not rename a
volume, manufacture an alias or infer a national boundary. The published GEN
WGS84 clause explicitly retains indicated International 1909 exceptions. The
closed conditional datum grammar keeps that qualification, does not transform
coordinates, and rejects affected point rows or unsupported overrides. Every
retained conditional-datum leg carries its exception flag. Unread/asterisk forms
do not acquire a guessed position.

## Reuse and boundary proof

The same helper reads nine-column RNAV NM/KM and eight-column conventional KM
rows. Units come from the complete literal heading; a following peer table can
reuse that heading only within the same member, with its source table recorded.
Unknown peers clear the heading scope. Route identity, points, limits and
permissions never inherit across a route boundary. Coordinates and distance
must belong to their own row. Limits and arrows may share explicit source cells;
spans involving deleted rows or an unqualified endpoint stay unknown. Exact
published deletion styles are applied; unknown styles and duplicate attributes
refuse. All raw cell/owner/header/remark evidence remains attached to kept legs.

The invented suite exercises both declarations, both structures, four coordinate
quadrants and opposite bearings, source units and source-only hashes, datum
exceptions, header reuse/isolation, broken/deleted rows and deterministic replay
with and without preceding output or base-shaped files. Separate processes with
different hash seeds produce identical full serialization. Boundary pairs admit
64 members, 20000 points, 100000 rows, 100000 cells, 64 cells/row, 24 attributes,
16000000 developed characters and the exact result limit, then refuse just beyond.
Shared HTML/JSON limits remain in force; a bound refuses rather than returns a
successful prefix. Text normalization is cached by source cell and deleted-span
qualification uses prefix counts, not a scan of the span for every expanded row.

All 551 focused Python tests pass. Seventeen previous complete source conversions
are unchanged against pre-lot 20162c9d with the owner stamp held equal. New
production conversions run twice byte-identically and verify unchanged original
hashes. The separate distance instrumentation is diagnostic only and its result
is checked equal to the unmodified production reader. No noreg or browser runs.
The inherited Annex G1 dynamic-code finding and dependent not-run points remain
an explicit integration guard; existing-module and human review are not waived.

Proofs: data/local/reader-session/direct-awy-lot/ holds production-summary,
per-source facts/GeoJSON, original hashes, distance diagnostics, preservation,
unit and procedure assessments. Raw originals remain local-first in
coverage-reuse-bh/bahrain, mongolia and mongolia-procedures. Nothing is installed.

## SID/STAR/APP assessment after AWY

Three linked ZMCK originals were retained: SID data tabulation, STAR conversion
table and RNP approach tabulation. Guarded text extraction and render inspection
show kilometre distances, metre altitudes and km/h speeds, with inline positions.
The STAR sample has an ellipsis and a single titled branch without a complete
repeated header. Native grid capture returns no table; the existing named-RNP,
metric-TCH RNP and significant-STAR detectors do not recognise the supplied text.
No coding prefix, presumed feet/knots or fabricated grid is returned as a read.
SID/STAR/APP therefore receive no new reading stage in this lot. The next step is
source-bound physical capture and qualification of a shared metric layout, not a
national copy or a unit relabelling of an unrelated reader.

VAC runtime is unchanged. The mandatory panel LFRN, LFRS, LFST, LFTW, LFPN, LFBD,
LFLJ, LFLC, LFMI, LFMD, LFLE and LFMX is **not replayed in this AWY-only lot**;
its preceding detailed results remain in VAC_READER_FIXES_CURRENT.md. No new VAC
success is claimed. LFSB stays technical debt; E:/DEFA-new remains read-only.
