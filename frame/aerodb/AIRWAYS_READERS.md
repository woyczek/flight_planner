# Airways reader plan - aerodb, 29 November 2026

Branch: `v3-aerodb-airways`, based on official `v3` at `197d4d04e`.
The workstation E:/DEFA HEAD and the relevant source/upload/reader-registry files
were checked equal to that base. Earlier `v3-ead` lots stay on their own branch;
this branch does not merge their coordinator, reports or unselected integration.

## Current method and source coverage

Aerodb owns sources. The standard workstation flow is Maintenance / Data, choose
country, confirm personal use when required, Choose the file, then the existing
source plan and base/build. PDF reading uses the bounded pdf_guard child. Python
converts source-owned facts to the same GeoJSON that shared/aero_sources.js reads;
the existing JS/headless builder writes points/airways through the normal base.
No new launcher verb, separate national batch runner, active-base replacement or
change of the module adapter contract is introduced by this lot.

The user has France, UK, Spain, Ireland, Belgium, Germany and Portugal integrated.
This is a statement of the current integration scope, not proof of their national
completeness or of the files built on this workstation. The fetched code ALSO has
LFV Sweden and Avians Iceland ENR readers wired to aerodb: reuse/verify their actual
inputs and results, rather than writing duplicate readers. This lot replayed the existing LFV reader on the held Swedish package; it did not
install a Swedish base or replay Iceland.

| Next source | Actual state | Work remaining |
|---|---|---|
| Sweden / LFV | Existing ENR4.4 and3.2 offline-package reader, source/zone/pickup/cycle wiring | Source replay now verified (351 points, 464 segments, 123 route pages, edition 2026-11-26); normal installed base still to build; ENR3.3 FRA connecting routes remain outside that reader |
| Denmark / Naviair | New owned ENR3.2 PDF reader and standard deposit/build wiring in this branch | 268 retained legs now have published directions; complete unread route blocks, shared vertical cells and availability; ENR4.4 points and ENR3.3 FRA joins remain separate |
| Italy / ENAV | New ENR3.2 PDF reader, source/zone/deposit/build/cycle wiring; 484-page actual EAD source replay | 690 points, 1,018 segments, 230 route names; 25 unresolved connections; all 1,018 retained directions are read; conditional availability remains unread; publisher edition not verified |
| Switzerland / Skyguide | New owned ENR3.2 PDF reader and normal source/deposit/build/cycle wiring; actual 90-page source replay | 153 points, 235 confirmed segments across 88 route names; 3 unresolved connections, conflicting OSKUP position; all 235 retained directions and named below-FL195 restrictions are read; availability and restricted ENR3.3 helicopter network remain unread |
| Netherlands / LVNL | Reader `lvnl` (`indsub_package`), verified on 11 Dec 2026 on the real package of AMDT 12/2026: ENR 3.2 (77 routes) and ENR 4.4 through the ordinary conversion (627 features, edition 2026-11-26; K691-K694, K1580, K1624) | ENR 3.3: no route; three air-refuelling tracks (CAROL, LENA, POLLY) and one military low-flying route, not read (the ergonomist, 11 Dec 2026: no mission goes through them). ENR 3.1 is NIL |
| Other States | Current catalogue and proc_readers registry distinguish declared/read/unread sources | Inventory each actual ENR source and add its source adapter; a built openAIP country alone has no airway layer |

After the en-route work, continue SID, STAR, approaches and named ground features
(taxiways, aprons and holding positions) through aerodb's existing readers and jobs.
Do not mark a State's procedures supported merely because its airways are readable.


## Acquisition priority - owner clarification, 29 November 2026

Prefer an officially linked COMPLETE national AIP edition (ZIP, ISO or whole PDF)
when the publisher provides one. Retain that original package locally once per
edition and read its declared effective contents; an amendment ZIP or one airport's
chart is not a complete national AIP. Otherwise use directly downloadable national
sections; EAD is the fallback for missing/inaccessible national access. Do not
assume that a direct complete-package URL exists, or invent one from a date.
The transport is separate from each country's document reader.

No public direct link to a complete Italian AIP was confirmed in this lot. ENAV's
public service page requires a connected account; its eAIP announcement describes
both the earlier whole-PDF publication and section-level consultation, not a verified
current archive link. The configured EAD library successfully listed Italy's ENR3.1,
3.2,3.3 and3.4. This is actual access evidence, not a claim that all EAD Basic files
are current. For Switzerland, skybriefing lists eAIP as a shop publication; its FAQ
specifically confirms a whole download for the VFR manual, not an unverified free
complete-eAIP archive. Continue to prefer a verified national complete package.

Sources checked:
- https://www.enav.it/en/online-services
- https://www.enav.it/en/media/news/enav-digitalizes-aeronautical-information-eaip-born
- https://www.skybriefing.com/publications
- https://www.skybriefing.com/en/faq
- EAD Basic AIP Library, Italy (LI), Civil / EN / AIP / ENR, document-name ENR_3.

## Denmark source build measured in this lot

The user's stored Naviair ENR3.2 PDF has 36 pages, latest printed amendment 007/2026,
9 July 2026. No edition date is inferred from its filename or the AIRAC in force.
The standard `base/upload.receive` path was exercised with that actual PDF, under
`data/local/naviair-replay/` (isolated output, no installed country base). It wrote
222 point facts and 248 confirmed segments belonging to 84 of 90 printed route names.
The existing AeroSources.geojson JS reader then consumed those same 222 / 248 facts.

186 segments retain unknown vertical limits; 17 block/leg refusal events remain
reported (an event is not a count of all missing segments). Source-owned individual
vertical bands survive in the private intermediate GeoJSON; the standard base
projection keeps its existing lower/upper/nm contract. Multiple bands are not widened
into an assumed usable interval. No traffic direction is inferred from cruising-level
odd/even arrows. Availability/conditional-route interpretation is not implemented.
This is partial source reading, not national completeness or flight validation.

Source reference: Naviair AIP Denmark ENR3.2 (the user's downloaded PDF); official
publisher entry: https://aim.naviair.dk/en . The raw PDF and extraction evidence stay
under local for replay and are not committed. The accepted upload keeps a SHA256-named
PDF under data/local/upload and a private derived source under data/sia/zones/dk.
The amendment/deposit cycle, expiry, future-set isolation and personal-use gate follow
the existing Belgian PDF-source method. A filename beginning EK does not distinguish
Denmark from the Faroe Islands: every page must say AIP DENMARK / NAVIAIR.

## How to use in V3

1. Integrate this topic branch in the official suite by its normal review process.
2. Open Maintenance, Data, Denmark, and confirm the existing personal-use checkbox.
3. Choose the Denmark AIP ENR3.2 PDF with Choose the file. Recognition reads its
   contents; its filename does not choose its country or part. Other ENR parts,
   Faroese/Greenland pages and invalid/mixed pages are refused with a reason.
4. An accepted in-force set follows the existing country-build path. Without the
   checkbox it stays unread; a future set waits until its effective date.
5. Read source/build coverage. A successful read can still have unknown limits,
   direction or availability. This lot has not installed or published a country base.

## Suite bank and final validation

K716-K720 are registered in the ordinary V3 bank, the path selectors and P1. They use
invented Danish-layout text (invented names, route and coordinates), not a copy of
copyrighted AIP content. Expected facts and counterexamples are independent:

| Case | Expected outcome |
|---|---|
| K716 | Printed country/part and each page amendment own the source; Faroese, Greenland and invalid-date pages refuse |
| K717 | Invented northbound 1 NM leg: two exact endpoints, 3500–19500ft and track 000; missing/invalid/misaligned legs refuse; multiple bands keep unknown aggregate limits; no direction from level arrows |
| K718 | Actual upload with a bounded PDF seam: misleading filename accepted by content, one extraction, raw bytes/hash retained locally, one private Danish derivative |
| K719 | Source belongs to dk, personal-use box required, amendment/deposit dating and exactly one in-force set; future sets are not merged |
| K720 | Atomic writer refuses path traversal and nonfinite JSON before publishing a derivative |

List without executing:

```powershell
python -B -X utf8 tests/v3/run.py --tag airways-readers --list
```

At the final non-regression phase, run the same command with `--jobs 1` in place of
`--list`, record candidate SHA and actual report summary, then apply the suite's
isolated failure/failed-scope and P1/integration process. Include existing shared
source/upload/cycle and Data-module cases affected by the normal path selectors.
The user defers non-regression: these cases were not run in this lot. Source replay,
JS source consumption and syntax/format checks do not mark the bank green.

## Previous branch work still waiting for reconciliation

The official v3 deliberately integrated selected parts differently. Keep its method.
`342089c8c` (UK stand variants, qualifiers/native-cache identity) and `bd95d4f0c`
(Irish INS tables: 251 source points with 18 unassured Dublin positions) are preserved
on v3-ead; those parser functions are absent from the fetched official reader. Port
wanted behaviour selectively through aerodb, not by merging the old branch wholesale.
Paper-map calibration, named ground geometry/routing, VFR stroke/path detection,
remaining national procedure families and final non-regression are still pending.
Older report counts are historical source candidates, not current installed coverage.


The existing LFV reader was also replayed on the held AIP_OFFLINE (1).zip:
351 points, 464 segments, 123 route pages, edition 2026-11-26. Its isolated GeoJSON
and report are under data/local/lfv-replay. No duplicate Swedish parser was written.

## Italy source lot and replay, 29 November 2026

No complete national package URL was verified, so the existing EAD library was used
for exactly three Italian documents: LI_ENR_3_1_en.pdf (42,540 bytes, two NIL pages),
LI_ENR_3_2_en.pdf (9,272,135 bytes, 484 pages), LI_ENR_3_3_en.pdf (38,110 bytes, two
NIL pages). Unchanged originals, SHA256 and the acquisition manifest are retained
under `data/local/ead/enr/LI/`; selected copies remain in `data/local/upload/`.
The source script is `tools/enav_enr.py`, called by the shared intake in
`tools/base_upload.py`; native PDF libraries stay in pdf_guard's child.

The actual standard upload under isolated `data/local/enav-replay/` returned HTTP200,
source enav / zone it, 690 point facts, 1,018 confirmed segments, all 230 route names.
It retains 25 unresolved connections (23 missing/ambiguous point or leg events,
two inconsistent track/distance events). The largest printed amendment is A10/26,
1 October 2026; individual unchanged pages have older dates. These dates and the
EAD retrieval do NOT verify the publisher's latest complete edition. The private
derived source says `editionVerified: false`; its source card asks the user to check
the edition. The existing Belgian amendment/deposit lifecycle is reused unchanged;
its cycle is the suite's deposit lifecycle, not proof of an official edition.

The ENAV general notes specify that a row belongs to the following point and
omitted numeric cells inherit. Contiguous same-route numbered pages can therefore
carry a leading leg from the previous page's last point. Missing/blank/mixed pages,
invalid points and inconsistent geometry break the connection. A partial invalid
band clears inheritance. Width and MNM FL/cruising-level arrows are never vertical
limits or traffic direction. Explicit direction notes and CDR/availability prose
are retained as local evidence and remain unprocessed; no national operational
routing/completeness claim is made. SID/STAR/approaches/ground features are later work.

### App and CLI

In V3 use Maintenance > Data > Italy, the existing personal-use checkbox and
Choose the file. Select the complete ENR3.2 PDF; a national download or an EAD copy
uses the same content reader. The accepted in-force set follows the normal build
chain; a future set sleeps until its printed date. The upload retains the original
as `local/upload/enav-it-<sha256>.pdf` and writes the private source under
`sia/zones/it/enav_it_enr_<amendment>_<deposit>.geojson`.

From the repository root, replay the SAME intake without a launcher:

```powershell
python -B -X utf8 tools/base_upload.py --file data/local/upload/LI_ENR_3_2_en.pdf --data data/local/enav-replay
```

The required `--data` destination is deliberate: this example is isolated and does
not install an active base. JSON reports ok/http/source/zone/points/segments/raw/hash,
or a refusal code. Exit0 means the source was accepted; exit1 means refusal/failure.
To deposit in the actual suite use `--data data`, then rebuild Italy in the V3 Data
screen; CLI upload alone does not build or publish a base. This entry point also
replays the other formats recognised by the same existing upload function.

The complete Italian section is extracted in 201/200/83 page slices, each at most
40 seconds, with a 120-second global extraction budget and 600-page country limit.
pdf_guard's 400-page per-call cap stays unchanged. An incomplete/changing page count
refuses the whole intake, rather than silently installing the first 201 pages.

K721-K725 extend the same bank/tag/P1 and path selectors. They contain INVENTED
Italian-layout facts, no source text/PDF: identity/NIL and amendment, exact two
one-NM legs including a leading continuation, wrapped beacon id, limits/inheritance,
invalid-point/page-gap barriers, full 484-page bounded upload, hash retention,
incomplete-slice refusal, source/personal/future gates and actual writer boundaries.
Use the existing `--tag airways-readers --list` to list all ten cases. At the final
non-regression phase execute that tag, the changed-path selectors, then the suite's
P1/integration process on the candidate SHA. Registration/listing and production
source replay do not execute or validate those bank cases.

## Switzerland lot, 29 November 2026

The official skybriefing publication page and FAQ were checked again. No public
complete AIP download link was verified; the eAIP is a shop publication, whereas
the FAQ specifically offers a complete VFR-manual download. The configured EAD
library therefore supplied LS_ENR_3_1_en.pdf (52,141 bytes, 2 NIL pages),
LS_ENR_3_2_en.pdf (455,598 bytes, 90 pages), and LS_ENR_3_3_en.pdf (180,619 bytes,
18 pages). Unchanged originals, hashes, acquisition time, public row metadata and
sanitised logs remain in `data/local/ead/enr/LS/acquisition.json` and its folder.

The stdlib `tools/skyguide_enr.py` reader and actual standard upload/CLI replay in
isolated `data/local/skyguide-replay/` produce 153 point facts and 235 confirmed
segments across all 88 printed route names. Three connections remain unjoined:
two distances disagree with the endpoints of OSKUP on one page, and one additional
connection is removed because OSKUP has conflicting printed coordinates on another
page (48 10 07 N versus 47 10 07 N). The reader never chooses a last-wins position.
Every page is checked for the Swiss country, part, consecutive printed page number
and dated amendment. The latest printed amendment is 010/2026, 1 October 2026;
retrieval does not prove the publisher's current edition (`editionVerified:false`).
The existing amendment/deposit lifecycle and personal/future-set gates apply.

The native text has both inline and wrapped reporting symbols/beacon names, plus
compact FL660FL245 cells. Every reporting symbol remains an event even with an
unreadable coordinate, so a failed row cannot disappear into a shortcut. Distances
are checked against consecutive coordinates, allowing the precision printed in the
PDF (an integer NM has half-NM rounding). Vertical floor/ceiling are distinct from
MEA and MOCA, retained separately in the private source. All235 accepted source
bands are read; the generic base projection keeps its existing floor/ceiling/NM
contract. MAG track values stay in printed order as private magTracks; a single
printed track is not relabelled as a guaranteed forward track. Extracted Forwards,
odd/even labels and arrows are not interpreted as traffic permissions. Direction,
CDR/HX/availability and authorised-use conditions remain unprocessed. These are
source facts and partial reading, not national operational flight validation.

ENR3.3 is the Low Flight Network for rotary-wing aircraft, RNP0.3, subject to
specific state authorisation and provider access procedures. It is retained as a
separate later task and explicitly refused by this general RNAV source. Do not
silently merge its KQ/KY routes into general aeroplane routing.

### App intake and CLI replay

In V3, Maintenance > Data > Switzerland, confirm personal use and Choose the file
with the complete ENR3.2 PDF. It is recognised by contents, not its name. Accepted
current sets follow the existing build chain, future sets wait; original bytes
remain `local/upload/skyguide-ch-<sha256>.pdf` and the private derivative is
`sia/zones/ch/skyguide_ch_enr_<amendment8>_<deposit8>.geojson`. CLI with --data data
deposits in the real suite; rebuilding is still the normal Data-screen operation.
The measured replay above does not install an active base or publish data.

The new Swiss source makes ten licensed cycle sources plus X-Plane. The former
hardcoded ten personal ids would reject the complete selection. Existing build,
fetch, pickup, status, update and cycle validators now share the bounded
registry-derived aero_cycles.MAX_PERSONAL; unknown-id/shape/path validation stays
in place. K43/K53 retain their excess-input check at the current cap plus one.

### Bank additions and final non-regression

| Case | Independent expected result |
|---|---|
| K684 | Every page owns country, sequential page number and amendment; NIL and restricted LFN cannot become general RNAV routes |
| K685 | Two invented one-NM legs at46N with a wrapped beacon; exact coordinates, separate floor/ceiling/MEA/MOCA, packed FL cells, explicit FIR/UIR marker; no direction inferred |
| K686 | Invalid wrapped point, inconsistent distance or conflicting id creates no shortcut; integer NM rounding respects the printed precision |
| K687 | Actual upload via bounded PDF seam chooses country by contents, retains raw/hash and refuses a short extraction without a derivative |
| K688 | Standard source attribution, personal-use/future-set isolation; all licensed sources plus X-Plane fit every ordinary verb, excess input still refuses |

The cases contain invented layouts/facts, never copied raw AIP pages. They extend
the same airways-readers tag, first-match path selectors and P1; 16 cases now list
under that tag. The user defers non-regression. Run only --list during these lots;
at the final phase execute the tag, changed-file scopes (including shared intake,
cycles, source mirrors and personal argument validators), P1 and the suite's
integration process on the candidate SHA. Source replay, syntax/format and browser
loading checks do not mark the bank green. Commit no raw PDF or source transcript.

Next work: complete direction/availability handling in the added RNAV readers,
reconcile remaining UK/Irish procedure/ground behaviour from the earlier branch,
then continue national ENR source coverage beyond these countries. Swiss LFN needs
its own helicopter/authorisation model before it can enter routing. SID, STAR,
approaches, taxiway/apron/holding geometry and VFR path reading remain later lots.

Official references rechecked:
- https://www.skybriefing.com/publications
- https://www.skybriefing.com/en/faq

The source migration also removes the duplicate legacy Naviair candidate entry,
keeping its original11-file acquisition inventory on the active Danish RNAV source.
K141 now checks a single Naviair identity and the active state while retaining
the original link, filename, four-language licence and acquisition-step checks.
This does not add a Faroese/Greenland reader or extend Denmark beyond ENR3.2.

## ENR direction prerequisite — Denmark, Italy, Switzerland (SOG-0742 lot A, 30 November 2026)

The direction of each airway is READ from the published columns of the ENR 3.2 and written as `dir` (`F`, `B` or `FB`), with the per-direction cruising series (`levelDirections`), floors (`directionFloors`) and named bands (`directionBands`) kept in the data. Each reader gives its layout (`DIRECTION_LAYOUT`: arrows by series for Naviair, minimum by direction for ENAV, series by direction for Skyguide); the shared readers are `tools/aip_directions.py` (columns, explicit groups, named level limits, audit) and `tools/aip_pdf_directions.py` (the positioned words of the native PDF, decoded by the bounded child `tools/pdf_words_child.py`; the original is kept by content hash under `data/local/` by `tools/aip_capture.py`).

An edition whose direction is incomplete is NOT installed: `base_upload._write_pdf_enr` refuses it with `unread-direction` (the previous edition stays; nothing of the refused deposit is kept — the copy that the deposit laid down is erased and no candidate is written, SOG-0766 —; the last refusal is noted for the card: `data/local/refusals/<source>.json`). The route ENGINE does not read the series, floors and bands yet: `tools/route_engine/directions.py` only validates the metadata (`valid_metadata`); the control in the graph is a lot of its own, measured on the reference flights, in a module apart from `engine.py`.

Cases: K716–K720 (Denmark), K721–K725 (Italy), K684–K688 (Switzerland), K736 (the three profiles of `frame/aerodb/sources/` against the schema, the tables and the readers).
