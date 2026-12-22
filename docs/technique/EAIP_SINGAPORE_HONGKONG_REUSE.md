# Shared Annex HTML reuse: Singapore and Hong Kong

## Scope and reproducible result

Two candidate declarations reuse `annex_package`, reading version 11, from
shared-runtime commit `ec12b4bfc`. No national
parser copy, active source registration, acquisition wiring or data installation
is included. `1-I` means an author-side MVP replay, integration pending; it is
not a whole-country completeness percentage or an operational permission.

| Source / printed issue | Points | Joined route labels / source headings | Retained segments | Direction read | Both vertical limits read | Unread events / distance rejects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Singapore, 29 Oct 2026, AMDT 6/2026 | 263 | 61 / 66 | 164 | 134 | 164 | 62 / 2 |
| Hong Kong, 26 Nov 2026, AMDT 12/2026 | 143 | 38 / 39 | 130 | 20 | 23 | 29 / 0 |

Every retained segment has its own printed distance, a qualified NM unit and two
source positions agreeing within 2 percent or 0.25 NM. Source headings are not
counted as joined routes. No navigation specification was interpreted in these
replays: numeric references stay raw, with null navSpec and an incomplete flag.
Magnetic courses are not true courses. Missing direction/limits, source notes,
availability and eligibility remain explicitly unknown; these routes are not
certified flyable. Unjoined is 64 / 29 respectively and includes the unread and
distance-rejection events; these counters are events, not distinct lost routes.

Singapore uses ENR 3.1/3.2 and ENR 4.4, with GEN 0.2 amendment register and the
GEN 2.1 assertion covering the Singapore FIR. Hong Kong uses ENR 3.1/3.3 and
ENR 4.4, a visible full-date/short-year cover and the GEN 2.1 assertion covering
Hong Kong airspace. Their other ENR part was retained as source, without a new
NIL-reading claim. The printed issue is read from the content; portal container
names or a later supplement refresh do not establish another AIP edition.

## Declarations and integration gates

- [Singapore candidate](EAIP_SINGAPORE_PROFILE_CANDIDATE.json).
- [Hong Kong candidate](EAIP_HONGKONG_PROFILE_CANDIDATE.json).

Both candidates validate against the current source schema. Their `cases` fields
refer to the existing shared Annex family, not newly allocated national case
numbers. Own invented country tests are in `tests/test_choice_html_countries.py`.
The relay must allocate/bind the national v3 cases and the owner must review the
existing-family rewrite, register the declarations and qualify normal acquisition.
No host/intake code was added: the constructed ZIP is a local replay bundle of
unaltered retained original bytes, not a publisher-supplied national package.

The common generic audit still reports `dynamic-code` in G1 on both the prior
reader and this candidate, skipping its dependent checks; `--base HEAD` also
reports the expected existing-module rewrite gate. This is not a green audit or
permission to bypass review. Ordinary unit tests and original replay evidence
are reported separately.

## Evidence and preservation

Private originals, manifests, constructed archives and proofs remain under
`data/local/reader-session/awy-next-lot/`. `original-replay-summary.json` includes
source URLs, original SHA-256 values, source-read issue, two byte-identical compact
GeoJSON replays and unchanged source hashes. Physical HTML table/row ordinals
are not PDF pages. No original text or workstation-specific count is a test fixture.

All 376 targeted unit tests pass, including 27 new invented tests. The new
register tests accept exactly 1,024 rows and 512 normalized cell characters,
then refuse one over; the UTF-8 member test accepts exactly 8,000,000 bytes.
No noreg or browser was launched.

Twelve complete production result comparisons against the prior shared modules
are identical with the owner stamp version held equal on both sides (the
new reading epoch itself is intentionally 11): retained France, UK, Malaysia,
Thailand, Sri Lanka, Armenia,
Georgia, Oman and Kyrgyzstan candidates, plus active Estonia, Netherlands and
Kazakhstan declarations. These are retained-source comparisons, not a refresh
or proof that their editions are current. The VAC panel is not replayed in this
AWY lot because no VAC/VACH runtime file changes; LFSB stays technical debt.

## Procedures: inspected, not claimed read

Three linked WSSS SID/STAR/IAC originals were retained and passed through bounded
production grid capture. SID and STAR page 2 expose a nine-column coding grid;
the SID coding page was also rendered and visually inspected. Existing ten- and
eleven-column readers refuse their identity/structure. Some chart pages fail
bounded capture; limits were not relaxed. No procedure output or new procedure
coverage is claimed. Next work is a shared nine-column adapter reusing existing
value/provenance/geometry kernels, with A/FL altitude and K speed semantics,
route/runway binding and source coordinate appendix proof, before registration.

UAE and Bahrain remain source assessments, not gains: their datum scopes and/or
physical grammar do not yet match the qualified declaration contract. No datum
is inferred to turn those assessments into coverage.

## Publisher entry points

- [CAAS eAIP portal](https://aim-sg.caas.gov.sg/aip/).
- [Retained Singapore publication index](https://aim-sg.caas.gov.sg/aim-content/uploads/aip/10-DEC-2026/AIP-2/2026-10-29-000000/html/index-en-GB.html).
- [Hong Kong AIS portal](https://www.ais.gov.hk/).
- [Retained Hong Kong publication index](https://www.ais.gov.hk/eaip_20261126/2026-11-26-000000/html/index-en-US.html).

These are source locations, never document identities. Content SHA-256 is the
identity; the retained originals remain the first replay inputs.
