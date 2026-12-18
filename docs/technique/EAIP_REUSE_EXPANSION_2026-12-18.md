# Shared-reader coverage expansion — 18 December 2026

The new source declaration is `frame/aerodb/sources/kazaeronavigatsia.json`.
It reuses `annex_package`, not a country parser. Its ordinary intake is
`deposit-package`: the actual publisher whole ZIP passed `aip.package` bounds
and `aip.common.convert_package` with the declared members. No fetch provider,
host permission, registry, generated progress or active base is changed here.

## Measured source perimeter

| State / source scope | Author stage | Measured result | Remaining work |
| --- | --- | --- | --- |
| Kazakhstan ENR 3.2 + 4.4, with original cover, GEN 0.1 and GEN 2.1 | 1/4, author-ready; integration pending | 802 unique point identities, 96 route names, 1,097 distinct directed-endpoint segment pairs. Every retained segment has a printed-distance/endpoints check, a read direction and both vertical limits. 1,071 are FB and 26 F. Repeated reading is identical. | Owner generated-index/catalogue intake and review; no country completeness or operational-route claim. Conventional ENR 3.1 has a different ten-cell leg row and is outside this declaration. SID/STAR/APP remain unassessed. |
| Estonia / Latvia existing Annex declarations | unchanged | Original identity, facts and common GeoJSON are identical to the pre-extension implementation; 119 points/10 segments and 87 points/135 segments respectively. | Existing source/operational debts unchanged. |
| Armenia Annex candidate | unchanged, unregistered | 41 points/35 segments; one invalid source point stays unread. | Normal publisher-package intake remains unproved. |
| Albania / SMATSA / Slovenia detached users | unchanged | Original replays retain 35/37, 162/161 and 85/21 points/segments respectively. Slovenian identity/facts/GeoJSON remain byte-identical to the previous implementation. | Existing acquisition/registration gaps and five Slovenian unknown directions remain. |
| France VAC/VACH | unchanged, 2/4 | Not replayed or modified by this expansion lot. | LFSB remains technical debt. |

The Kazakhstan original says effective 26 November 2026, amendment 012/2026.
The publisher offers the full edition: it was kept once (334,247,670 bytes)
under `data/local/packages/kazaeronavigatsia/2026-11-26/`. Existing local sources
were reused without refresh. Each consumed member has its own original-byte
sha256 in the private manifest; archive identity is distinct. HTML has no
invented physical page. This is measured author-source coverage, not a percent
of national publication, globally new fixes or active AeroDB availability.

No magnetic course is inferred: all 1,097 segments retain track incomplete.
Availability and aircraft eligibility remain incomplete, including referenced
notes. A read direction/level series never supplies flight permission. The
ENR 3.3 archive member repeats RNAV content and is deliberately not declared or
counted. No source was silently patched, coordinate repaired or gap bridged.

## Delivery evidence and integration handoff

The generic change adds one closed boolean setting, reusing the existing public
BlockTables adapter, and one complete global GEN datum assertion. Annex epoch 3
and detached epoch 4 account for the shared qualification change. No new runtime
helper or copied reader is introduced; both existing module fingerprints must
be reviewed together. Every affected declared user keeps its own tests.

158 invented author tests pass: 15 own Kazakhstan tests, six shared extension
tests, plus existing Annex/Armenia/detached/GEN/native-HTML/compact-SID and delivery
contract cases. Exact route-member (8,000,000 characters) and GEN reference
(2,000,000 UTF-8 bytes) limits pass; one beyond refuses. Both flow senses,
positions, limits, wrong source/datum/date, ellipsoid-only rejection, broken
position/distance, duplicate conflict and no-IO/no-prior-product/no-base replay
are covered. Source facts are deterministic. No noreg or browser was run.

The new profile retains existing shared-family case references K709/K710/K713;
these are not presented as Kazakhstan-specific v3 cases. Its own author proof is
`tests/test_kazaeronavigatsia_reuse.py`; integration must associate that country
proof with its suite/case policy. No v3 ID was invented or registry edited.
`build_sources_index.py --check` reports the expected generated index difference;
regeneration/catalogue/progress stays with AeroDB. No live-screen behaviour or
active dataset installation is claimed.

`check_reader` is NOT green: its static purity scan has no findings, but the
bounded child reports dynamic-code on both the untouched baseline and this
extension. Five check points consequently remain broken/not-run. The comparison
is retained without weakening the audit hook; security/intake review is still
required. Ordinary source/conversion tests are separate from that audit.

Private reproducible evidence: `data/local/reader-session/reuse-expansion-2026-12-18/`
contains replay-kazakhstan.py, kazakhstan-original-replay.json, exact originals,
member hashes, candidate facts/GeoJSON and reader-audit-comparison.json.
No original AIP extract is committed as a test fixture or redistributed.

Official publisher entry: https://www.ans.kz/en/ais/eaip ; supplied whole edition:
https://www.ans.kz/AIP/eAIP/2026-11-26-AIRAC/2026-11-26-AIRAC.zip . This page was
reached through EUROCONTROL's AIS directory. That establishes provenance, not
new host authorization or an EAD fetch-provider contract.

## Next cheap source gains

First assess the retained Kazakhstan conventional ENR 3.1 column variant within
the shared family; no second download is needed. Retain minimum-flight-altitude,
COP, lateral-limit and reference notes rather than treating them as clearance.
Then compare the retained national procedure coding tables against existing
physical families before designing another parser. Do not retry refused hosts
or open OCR work merely to increase a country count. Resume AWY/points/FRA
source data first, SID/STAR/APP next, ground/VAC/VACH later, spaces/PRD last.
LFSB stays parked. Re-read origin/v3 SPEC and fixture rules each iteration;
rebase before delivery, commit only at final close-out, no push/install.
