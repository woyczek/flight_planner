# Georgia: shared-reader source extension

## Scope and gain

The [candidate declaration](EAIP_GEORGIA_PROFILE_CANDIDATE.json) uses the existing
`indsub_package` reader with the closed `banded-inline` layout. It adds no country
parser, live source, provider, generated table or AeroDB caller. Source edition
26 November 2026 / 04/2026 yields **50 points, 12 joined route names and 42 distinct
segments**. All retained segments have printed direction/series and readable
vertical limits. This is **stage 1/4, author-readable / integration pending**,
not installed national coverage or an operational route-validity claim.

Six source HTML originals (cover, GEN 0.1/2.1, ENR 3.1/3.2/4.4) are retained once
under `data/local/reader-session/coverage-reuse-next/`, with original-byte hashes
and official URLs in their source manifests. The deterministic local replay ZIP
is explicitly **constructed**, not a publisher package. Reopening its exact
members and the common package converter both reproduce the source facts.
Ordinary publisher-package/deposit acquisition remains unproved.

One printed leg is deliberately not joined: L125 BT–BASKA, 30.3 NM printed versus
approximately 30.94 NM from its printed coordinates, outside 2 percent / 0.25 NM.
It remains counted unread; the tolerance is not loosened. Raw minimum-altitude,
lateral-limit, navigation-accuracy and control conditions remain retained and
incomplete. No availability permission is inferred.

## Reuse and preservation

The existing IndSub leg kernel, coordinate/precision/conflict registry, GEN datum
qualification and published direction interpreter are reused. Only physical
capture and its edition grammar differ. The existing Netherlands declaration
stays on its unchanged default. Its retained whole publisher archive replays
**387 points and 240 segments**: all reader facts and common-converter GeoJSON
compare equal to the pre-lot implementation, not merely equal totals.

The shared version lives in `indsub_package.READING` (2). The new helper is
`aip/banded_route_rows.py`; distribution must include it before any caller selects
this layout. No country/host/filename dispatch or executable profile pattern is
introduced. Users and their test scopes remain derived from declarations by
`reader_reuse_usage.py`; the Georgia candidate is not miscounted as a live user.

## Verification and intake gates

- 31 new fabricated tests cover both physical layouts; forward/backward series;
  positions; exact input/row/member/output/fact bounds and one beyond; 4,096
  naturally populated retained facts; malformed/deleted/conflicting rows;
  source locations; unknown units; deterministic replay with and without prior
  outputs/base files, while all file reads are forbidden.
- The full selected shared-reader/procedure unit scope contains 228 tests.
  Final results are in private `tests.json`; no noreg or browser is run.
- A new wholly invented `tests/v3/fixtures/readers/indsub_package.json` supplies
  the generic intake checker. That checker still reports `dynamic-code` at the
  audited module import, four dependent not-run points, four held and six human
  checks. It is **not green or waived**; its guard is not changed or disabled.
- The API receives decoded text, so it supplies source role/member/table/row
  locations, never an invented PDF page or hash of normalized text. The replay
  binds leg locations to the actual original-byte hashes in `replay-proof.json`.
  Publication must bind original byte identities and record provenance for the
  whole set/points as well. This assembly work remains with the owner.

Before activation: owner reviews the modified shared reader, resolves the generic
audit, includes the helper in distribution, establishes normal source intake,
allocates country cases and binds original provenance. Candidate `cases: []`
intentionally fails the live-profile schema's minimum-case requirement; that is
the only schema error measured. It cannot be installed unchanged and does not
borrow the Netherlands K cases as proof of the new country's structure.
No active base, runtime, registry, generated source catalogue or progress is edited.

## SID/STAR/APP assessment

Official AD HTML for UGTB, UGKO and UGSB does not contain the native HTML coding
tables required by `proc_rowspan_html`. Linked sample SID and ILS-transition PDFs
were retained, read in the bounded PDF child and visually examined: the retained
pages are images, with no extractable text/fonts. Their ruled grids and column
positions need OCR capture before reader matching. The departure sheet prints
26 November 2026; the transition sheet prints 7 August 2025. Neither inherits a
new chart date from its containing eAIP edition. No new procedure capability is
claimed. Next cheapest work is faithful grid capture, not a copied country parser.

## VAC reference status for this delivery

No VAC/VACH reader is modified. These AD are **not replayed in this ENR lot**;
their latest actual source status remains in [the prior panel report](VAC_LFRD_ULM_REPLAY.md).
A preservation claim below is not substituted for a new run.

| AD | This lot |
| --- | --- |
| LFRN | Not replayed |
| LFRS | Not replayed |
| LFST | Not replayed |
| LFTW | Not replayed |
| LFPN | Not replayed |
| LFBD | Not replayed |
| LFLJ | Not replayed |
| LFLC | Not replayed |
| LFMI | Not replayed |
| LFMD | Not replayed |
| LFLE | Not replayed |
| LFMX | Not replayed |

LFRD's last source-read ULM metadata is unchanged. **LFSB stays technical debt**.
No known VAC hand, category, geometry or calibration is altered by this lot.

## Resume rules

Re-read current `origin/v3:frame/aerodb/SPEC.md` and the invented-page fixture
README before writing each iteration. Local originals first; downloads stay in
`data/local`; pure deterministic readers; fabricated tests separate from original
replays; AWY/FRA data first, then SID/STAR/APP. No base/prior-output dependency,
active installation, noreg, Chromium or push. Rebase before final delivery and
commit only at close-out; a delivered reader change is a named fix for review.
Continue Polish physical-cell/datum qualification and other exact grammar matches;
do not count another group-source declaration as new Montenegro facts.
