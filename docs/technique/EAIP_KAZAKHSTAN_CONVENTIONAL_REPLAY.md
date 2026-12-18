# Kazakhstan conventional-source extension

This follow-up reuses the already retained publisher ZIP and existing Annex
reader. It downloads nothing and changes no VAC, procedure registry, engine,
generated index or active AeroDB dataset. LFSB remains technical debt.

| Measured original source scope | Previous delivery | This delivery | Net author-source gain |
| --- | --- | --- | --- |
| Unique point identities | 802 | 820 | 18 |
| Joined route names | 96 | 125 | 29 |
| Distinct route/a/b pairs | 1,097 | 1,215 | 118 |
| Retained segments with direction and both limits | 1,097 | 1,215 | 118 |

103 new segments belong to 28 conventional routes. Another 15 belong to one
bare-named RNAV route whose physical header establishes the existing RNAV
columns. The total is 1,189 FB and 26 F segments. Original edition remains
26 November 2026 / 012/2026. All 1,097 earlier RNAV segment identities,
coordinates/precision, distances, limits, direction/series evidence, control
remarks and incomplete fields are preserved. All 802 old point positions are
preserved. Point remarks can gain additional same-original conventional
occurrences; this is not byte identity of the complete larger product.

The ENR 3.1 HTML member actually contains both conventional and RNAV source
tables. The declaration now reads that single member, with routeLayout set to
mixed-enroute and parts to 3.1. It does NOT also read the ENR 3.2 copy, so there
is no duplicate source intake. The actual archive and every consumed original
member retain their own hashes in the private proof. No document is identified
by a filename or replaced original; the changed source binding is explicit.

The normal bounded package reader, pure Annex API and common GeoJSON converter
produce 820 points and 1,215 distinct segments. Raw minimum-flight-altitude,
changeover-point, lateral-limit, magnetic-track and controlling-unit cells are
kept in conventionalSource, not turned into permissions or geometric deductions.
The field is null on RNAV segments, as required by the converter's uniform
extra-field contract. All magnetic tracks, availability and aircraft eligibility
remain incomplete. Zero unread target rows in this measured member is not a
national completeness or operational-route-validation certificate.

## Checks and boundaries

176 invented tests pass, including 18 new mixed-layout cases and every affected
shared-family/country test. They cover positions and F/B/FB, exact output limit
and one-less refusal, exact existing member/GEN limits and one beyond, wrong
cell counts/spans, unknown headings/rows, consecutive or unfinished legs,
distance/position gaps, unsupported/unbounded/reversed altitude, whole source
GEN qualification and no-IO/no-prior-product/no-base replay. A later header in
the same physical table cannot reinterpret the earlier route.

Existing Estonian/Latvian original identities, facts and common GeoJSON remain
identical to their pre-extension implementation. Armenian candidate results
remain 41 points/35 segments with one invalid source point unread. The detached
Albanian/SMATSA/Slovenian replays retain 35/37, 162/161 and 85/21 respectively;
Slovenia keeps its three unread rows and five unknown directions. These are
preservation checks, not new gains. New output is source-author stage 1/4,
integration pending. No progress layer is regenerated.

The generic audit child still reports dynamic-code as before; static purity
findings are empty. It is not a passing audit. Source-index --check still asks
for owner regeneration. Security/intake review and the new epoch-4 fingerprint
remain required; this lot does not edit the audit hook, package ZIP list,
consumer acceptance or generated source/progress tables. No noreg or Chromium.

The VAC reference AD LFRN, LFRS, LFST, LFTW, LFPN, LFBD, LFLJ, LFLC, LFMI,
LFMD, LFLE and LFMX are NOT REPLAYED in this ENR-only lot; their last documented
source verdicts remain unchanged. LFSB is not touched or replayed.

## Procedure compatibility assessment

The existing ZIP was also inspected for cheap procedure reuse. The linked
Almaty SID sample has a twelve-column serial grid including VPA, different
waypoint-list shape and unsigned magnetic variation; it is not the supported
eleven-column serial family. The sampled linked STAR is drawing-only with an
intentionally blank second page; the sampled approach appendix lists fix
coordinates, not a compatible coded approach. Source chart dates differ from
the package edition and stay explicit. Retained orphan second-page members
cannot override what the current AD index actually links. No new procedure
reader, country declaration or procedure coverage is claimed from those samples.
Do not repeat this assessment as a supposed declaration-only gain.

Private source/proof folder: data/local/reader-session/kazakhstan-conventional-lot/.
replay-kazakhstan.py uses production capture/conversion and writes only private
candidates; verify-preservation.py reads old/current facts and writes audit
proof only. Tests and their exact patterns are in tests.json. Source/archive
hashes, the full original reading, candidate GeoJSON, preservation.json and
procedure source samples remain private. All originals stay unchanged.

Next cheap work: compare other retained national conventional tables against
this now shared grammar; then select an actual matching procedure grid and
its coordinate/datum originals. Reuse declarations/settings first, no country
parser copy. Routes/points/FRA source data remain first, SID/STAR/APP next;
ground/VAC/VACH later, spaces/PRD last. Re-read origin/v3 SPEC and fixture rules,
keep sources local-first, rebase before final delivery, no push/install.
