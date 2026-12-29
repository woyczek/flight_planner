# Qatar AWY and shared tabular SID/STAR extension

## Delivered source scope

Qatar has an author candidate declaration for the existing Annex HTML family:
35 joined route labels, 128 source-distance-confirmed segments and 193 points.
All retained segments have a published direction and two read vertical bounds.
The source-read effective date is 14 May 2026, amendment 4/2026, distinct from
its printed 16 April publication date. This is a retained historical publication,
not a claim about the currently applicable edition. The source lists 35 route
headings; 35 unread events and 22 distance rejects remain counted (57 unjoined
events). Numeric references, magnetic tracks, availability and unqualified
navigation capability remain raw/unknown. No operational route validity is claimed.

[Qatar declaration candidate](EAIP_QATAR_PROFILE_CANDIDATE.json) validates against
the current schema and has own invented source tests. Its case identifiers name
the existing family; national case allocation and registration remain owner work.
The source has nine physical columns and blank DC.coverage: explicit, bounded
published-authority and publication/effective-date rules qualify it, without
inferring the country from an address or filling blank source metadata.

## Procedure grammar and measured replay

The new country-free proc_tabular_coding_grid adapter reuses public native-grid,
coordinate, provenance/result-budget and geometry kernels. It reads a genuinely
different nine-column SID/STAR form, rather than copying a national parser or
forcing it through the old ten/eleven-column layouts. Original GEN and AD bytes
supply the qualified coordinate catalogue; no AeroDB data or previous output is read.

Twenty-four linked WSSS PDF originals were retained and captured with bounded
production children. Twenty-two coding tables are read: 11 SID and 11 STAR,
146 legs, 142 with qualified source positions. All remain doubt. Of 117 printed
TF geometry checks, 102 exceed the existing 0.25-degree / 0.2-NM tolerances.
These are reported discrepancies, not suppressed or repaired. Chart revision
dates and later retained AD/GEN dates remain distinct; no common-edition or
national completeness certificate is inferred. Missing points stay unknown.

One route is refused because the formal and coded fly-over fields disagree.
Another source has Distance without the qualifying NM unit in its coding header
and is not read. Initial VA and DF paths are retained with explicit gaps; no
runway connector or straight operational path is invented. K-prefixed speeds
retain their knots value with relation unknown; they do not silently become
maximum constraints. Formal-description altitude evidence must be complete and
match its coding point/relation/value. Some chart pages fail bounded grid
capture; those failures remain in the private proof, without relaxing limits.

The representative retained SID and STAR coding pages were rendered and visually
inspected. No APP layout or active procedure registry entry is added. The new
module is included in the distribution whitelist, so later reviewed integration
will not omit it. See SPEC for exact input/output, source identity and budgets.

## Reproducibility and integration

Originals, source manifests, raw grids, per-source facts and summaries stay under
`data/local/reader-session/coverage-large-lot/`. The public source links below
are locations; original-byte SHA-256 values are identities. The local constructed
Qatar ZIP is a replay bundle of unchanged source bytes, not a publisher package.
Production replays run twice, compare serialized result bytes and verify input
hashes. The procedure proof retains each failed page, refusal, source revision,
physical page and geometry result. No original text or workstation-specific
count is embedded in the invented unit fixtures.

All 481 targeted unit tests pass, including the new country/layout cases and
real input/cell/coordinate/page bounds. After rebase, 49 additional unit checks and two Node checks of the previously
delivered VAC/VACH assembly also pass. Fourteen retained complete AWY results
are unchanged against the preceding modules with the owner stamp version held
equal; the new owning Annex reading is 12. The comparison covers France, UK,
Malaysia, Thailand, Sri Lanka, Armenia, Georgia, Oman, Kyrgyzstan, Estonia,
Netherlands, Kazakhstan, Singapore and Hong Kong. No original file is modified.
The generic Annex audit still reports the same G1 dynamic-code failure before
and after, skipping its dependent checks; it is not reported green or bypassed.

The candidate is not registered, acquired automatically or installed into the
active base. The existing generic Annex audit remains a separate integration
review gate, as documented in the preceding lot. No noreg, Chromium or Map/VAC
runtime change is included; the VAC panel is not replayed for an unchanged reader.
LFSB remains technical debt. E:/DEFA-new is read-only throughout.

## Source locations

- [Qatar public publication list](https://www.aim.gov.qa/table_eaip.html).
- [Retained Qatar package index](https://www.aim.gov.qa/eaip/2026-04-16-AIRAC/html/index-en-GB.html).
- [CAAS public AIP portal](https://aim-sg.caas.gov.sg/aip/).
- [Retained Singapore publication index](https://aim-sg.caas.gov.sg/aim-content/uploads/aip/10-DEC-2026/AIP-2/2026-10-29-000000/html/index-en-GB.html).

Next source work prefers existing grammars and declarations. A current edition,
additional publisher or additional procedure KIND needs its own retained-source
replay and invented cases; link discovery alone is not increased reader coverage.
