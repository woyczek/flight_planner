# Poland: shared IndSub AWY extension

## Result and status

The existing indsub_package reader, reading 3, now reads the retained Polish
ENR 3.2 edition by the closed subsection-inline declaration. No Polish parser
copy, new active source or procedure registration was added.

| Retained source measurement | Result |
| --- | ---: |
| Published per-route HTML inventory | 137 |
| Read route tables / joined route names | 137 / 137 |
| Retained source points | 774 |
| Confirmed source-distance segments | 605 |
| Segments with explicit direction/minimum metadata | 605 |
| Segments with read lower/upper limits | 605 |
| Segments with printed RNAV/RNP specification | 605 |
| Missing route headers / conflicting source points | 0 / 0 |
| Unread events | 3 |
| Original member byte identities in the converted stamp | 142 |

These are author replay results for **AIRAC AMDT 12/2026, effective
26 November 2026**, read from GEN 0.2. They are not a claim that this is today's
latest edition, that a route is operationally valid or that the active AeroDB
base already contains the new dataset. Poland AWY/points moves to **1-I**:
author reading with integration pending. The 137/137 ratio concerns this ENR 3.2
inventory, not all Polish aviation information.

The three events are one refused ENR 4.4 position (ATSEW prints 60 latitude
seconds) and two accounting events at Q800's published discontinuity/continuation
towards Sweden. No coordinate is repaired and no foreign continuation is bridged.
ENR 3.1 is visibly NIL in the retained original, but is not falsely marked as a
new converted NIL certificate. ENR 3.3 contains mandatory FRA connecting routes
and remains a separate reader/coverage task.

## What is reused and what is read

Shared HTML parsing, grid expansion, coordinate and distance validation,
PointRegistry, date/level conversion, the existing reader key, common converter,
source schema and directional metadata contract are reused. The new helper
contains no country, publisher host, input filename or state dispatch.
Two invented countries prove the same grammar. The default Dutch source and
the Georgian banded variant retain their complete old results/refusals.

The subsection table class and printed route heading must agree. Header-owned
NM, reverse-only magnetic tracks, quoted beacon names, physical minimum-FL
subcolumns, explicit arrows, limits, navigation accuracy and RNAV/RNP heading
constraints are preserved separately. Blank or unsupported direction remains
unknown. Unread/corrupt rows are barriers. Raw source notes are kept under
routeContext, including the published high-level series definitions. Neither
their operational meaning nor availability is silently assumed.

Each source point/segment retains its actual original member hash and row
evidence. The common output is GeoJSON with readerStamp and all source hashes;
HTML has no invented PDF page. The full production Rule and convert_package
path is replayed without installing a base.

## Original acquisition and replay

All originals remain local-first under
data/local/reader-session/common-html/poland/. Existing originals were reused;
only missing linked members were fetched sequentially, with same-host redirect,
type/protection, individual/aggregate and wall limits. No implicit refresh,
cookie workaround or active-base write occurred. The route/register collection
is about 10.8 MB. The private manifest records every URL, hash, byte size and mode.

[GEN 0.2 amendment register](https://docs.pansa.pl/ais/eaipifr/AIRAC%20AMDT%2012-26_2026_11_26/eAIP/GEN%200.2-en-GB.html),
[ENR 3.2 route inventory and notes](https://docs.pansa.pl/ais/eaipifr/AIRAC%20AMDT%2012-26_2026_11_26/eAIP/ENR%203.2-en-GB.html),
[L132 original example](https://docs.pansa.pl/ais/eaipifr/AIRAC%20AMDT%2012-26_2026_11_26/eAIP/ENR%203.2.1%20L132-en-GB.html).

The replay ZIP is a local container of unmodified originals, not a publisher
download. The candidate uses three bounded member groups; it adds no host
permission. Refresh integration must rebuild/check the inventory for the selected
issue rather than silently reuse the finite list forever.

## Tests and preservation

**322 targeted Python tests pass**, including the country's own invented
positive/damaged-coordinate and distance cases. Shared tests cover both flow
directions, positions, reverse-only track, separate nav specification/accuracy,
source context, GEN fallback and contradictory datums, unavailable permissions,
duplicate tables, missing evidence and repeatability with IO forbidden.
The actual 8 MB member, 64 MB aggregate and 192-distinct-route positive boundaries are played,
with one beyond refused; cell/row/reader-result/converter-result boundaries
also have positive/one-over counterproofs.

**36 complete old results/refusals are identical** to pre-lot Git blobs, including
the retained Netherlands and Georgia originals. The final common converter is
also rechecked on France, UK and Netherlands originals. Production Polish
conversion is repeated byte-for-byte, with hashes in replay-summary.json.
No browser, Chromium or noreg runner was used. No VAC reader changed; LFSB
remains technical debt.

## SID / STAR / APP follow-up

Three directly indexed EPWA originals were retained and read through guarded
PDF children: one SID (3 pages), one STAR (4), one RNP approach (3). The source
contains coding; there is no justified claim that PDF links alone are procedures.

The current sia-code detector matches some coding pages but its parser is not
a safe reuse: SID route titles/constraints are lost, STAR's shorter columns are
not read, and the RNP grouping/constraints are incomplete. No registration or
usable procedure count is granted from that detection. The layout differs from
the existing eleven-column serial grid: sequence headings, optional fly-over/
turn columns, inline ft constraints, and no separate magnetic-variation column.
The next shared extension must handle those physical variants, same-original
coordinate annexes/GEN datum and exact route ownership, with invented tests and
an original replay. Do not copy a national parser or wire the broad detector.

Private evidence: route-collection-manifest.json, replay-summary.json,
reader-result.json, converted.geojson, preservation.json, unread-source-proof.json,
procedure-reuse-summary.json and unit-summary.json. Candidate:
EAIP_POLAND_HTML_PROFILE_CANDIDATE.json. Existing family case references are not
a claim that country cases have already been assigned by the relay.

## Integration gates

The owner still has to review/register the candidate and country cases, provide
normal refreshed acquisition, and retain source evidence/context/navigation
accuracy through base assembly. Author-side code does not change AeroDB's source
priority or install the candidate. Other national reader behavior is preserved.
