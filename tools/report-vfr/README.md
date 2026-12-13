# Report VFR — VFR reporting points and routes from the VAC charts

A workstation tool of the suite: it reads the VAC PDFs of the French aerodromes (SIA) and compiles, for each aerodrome,
its reporting points, the sequences and routes between them, the written instructions of the charts and the state of
their analysis. The result, `vfr-compiled.json`, is imported into the data repository from the app (Settings ›
Maintenance › Aeronautical data, "Import a VFR compilation (VAC)…"), which checks it and writes `sia/vfr/`; the map
then shows the points of an aerodrome when it is hovered or pinned (modules/maps SPEC § 4 septies, frame/aerodb SPEC
§ 5 quater).

Everything it produces is **extracted from the VAC, to be checked**: never a published route; the VAC chart prevails.

## Dependency

Python 3.10 or later and **`pypdf`**, an optional dependency of this folder only. Its single bound is in `tools/requirements-optional.txt` (group `pdf`); it is installed by the script at the root of the suite, run by you
(never by the launcher): `installer_bibliotheques.cmd` on Windows, `sh installer_bibliotheques.sh` on macOS / Linux. `requirements-vfr.txt` no longer asks for anything.

Nothing in the app or the launcher imports it (the launcher and the other tools keep to the standard library); without
it, the scripts stop with a clear message.

## Use

At each new VAC cycle:

1. put the new VAC PDFs (`AD-2.<ICAO>.pdf`) in a folder and set `sourceDirectory` in `config.json`;
2. `python refresh_vfr.py --config config.json` (or `refresh.ps1`) audits a fresh source compilation against
   `data/vfr-compiled.json`; it writes only reports under `data/local/vfr-refresh/`, never the compilation, its history or its cache;
3. publish a fresh compilation separately with `compile_vfr.py --source <original-folder> --output data/vfr-compiled.json`
   and the explicit source-cycle/interpretation parameters when established. This builder reads originals, not the previous compilation;
4. in the app, Settings > Maintenance > Aeronautical data, "Import a VFR compilation (VAC)...", and choose that file.

The audit's optional `reportDirectory` must remain under the selected output directory's `local/vfr-refresh/`.
Links and Windows junctions refuse before creating directories. Missing aerodromes or unread source pages leave the
previous product untouched and produce a blocking audit report. Audit-only reports do not certify new reader facts.

`compile_vfr.py` compiles directly; `audit_vac.py` inventories the PDFs and compares two inventories; `tests_vfr.py`
checks the engine (`vfr_core.py`); `affichage-vfr.html` is a standalone viewer of a compilation.

## Files kept in git, files not kept

- Kept: the scripts, `config.json`, the manual analyses `interpretations/*.json` (the source of truth of the analyses,
  each tied to the fingerprint of the PDF it read), the notes.
- Not kept (`.gitignore`): what the scripts produce — `data/` (compilation, GeoJSON, reports, history), `cache/`, the
  other `*.json` of this folder (`audit-vac-local.json`…) — and `reviews/*.png`, crops of the VAC charts used for the
  analyses (SIA documents, not published with the code).

## Notes (in French, by the author of the analyses)

- `MODE-D-EMPLOI.md` — instructions, statuses per aerodrome, update procedure;
- `FORMAT-DONNEES.md` — data model, version 2.0;
- `README-vfr.md`, `constats-vac.md` — first notes and the findings on the local corpus;
- `reviews/ANALYSES.md` — the manual analyses of 23 October 2026 (LFBD, LFBO, LFCD, LFCH, LFMA, LFML, LFMN).

The importer accepts the formats 1.x (first prototype) and 2.x (`tools/vfr_import.py`).

## National VAC/VACH and drawn approaches (30 November 2026)

The existing `vac-workbench.html` / `vac_server.py` now also accepts retained
VAC/VACH, IAC, SID and STAR originals from the shared chart catalogue or a reader-produced
review manifest. This is the same comparator as the French VAC tool. No country
name dispatch is added. A catalogue is discovery evidence, not a route extraction.

(In the suite the workbench and its route are delivered; the builder `chart_review.py` below belongs to the tool of the user and is brought with the chart catalogue: until then the batch under `data/local/chart-review` is built from his tool.)

```powershell
python tools/report-vfr/chart_review.py --catalogue data/local/aip-replay/work/chart-review-catalogue.json --local data/local --output data/local/chart-review
python tools/report-vfr/vac_server.py --data data/local/chart-review --port 8767
```

With the suite launcher running, open
`http://127.0.0.1:<launcher-port>/__setup/chart-review/?icao=LFBD` instead.
The launcher serves the same viewer, API, originals and feedback on its own
socket for its full lifetime; no separate workbench process is needed. It reads
`data/local/chart-review/` under that launcher's chosen data folder. Start/restart
that copy with its ordinary `lancer.cmd` / `lancer.sh`; do not mix a fork's viewer
with another installation's data. The mount is workstation-only (not LAN/relay),
keeps the launcher security headers and both source/revision/token checks, loads
the reader only on demand, and renders an uncached PDF preview in a timed child
so the launcher never imports optional PDF libraries. MapLibre is served from
the suite's existing local library. The standalone command remains available:
open `http://127.0.0.1:8767/`. `--manifest <review-inputs.json>` accepts one or
more reader manifests (LFV saves them beside its local candidates). Use `--icao`
and `--limit` for a bounded review batch; omit them to process all eligible
retained charts. A missing/mismatched original fails that entry explicitly.
The builder keeps original PDF/hash and bounded native paths, never installs
`sia/vfr/` or procedures. It reuses the existing guarded PDF dependencies;
PDF raster viewing uses the workstation's optional PDFium renderer.

The header states the loaded scope (AD/charts/pages), independently of national
coverage. Family filters distinguish approaches (IAC), SID, STAR, VAC and VACH
and show page counts, including zero when that family is absent. The left queue
lists each retained chart title/page and its remaining tasks. Filter unfinished,
completed, plan-calibration, profile-calibration or trace-review pages; use
**Next page to do** to advance across aerodromes. Selecting a family also filters
the PDF-page selectors. A recognised geographic route and a native PDF vector
are separate counters: a page with 214 vectors and zero geographic routes has
ink to inspect, not 214 flight paths.

1. Select an AD and a named chart/page. Read its review objective: initial/final/
   missed approach and holds, departure/arrival transitions, or visual circuits,
   entry/exit paths and reporting points. The queue names required tasks.
2. For a table/legend page, declare **No plan** rather than inventing one.
   Otherwise outline the **plan** by clicking two opposite corners. Place two longitude
   ticks and two latitude ticks within that area, entering their published values
   (decimal or DMS with hemisphere). This is an axis-aligned grid calibration;
   do not use it for rotated grids, schematic/non-geographic diagrams or missing
   controls. Leave such a calibration unfinished rather than invent coordinates.
3. For IAC/SID/STAR, explicitly state whether a **vertical profile** is present
   on this page. If present, outline it separately, then place two distance and
   two altitude ticks. Specify NM, ft, the distance datum (named DME, THR, DTHR,
   along-path) and ALT AMSL versus HGT. An absent profile needs no calibration.
   A DME origin is never implicitly the runway threshold. Non-overlapping
   panels are required. The geographic overlay crops to the plan only.
4. Inspect vectors in the plan (blue), profile (purple) or unassigned area (grey).
   Assign the path purpose separately from the finding: correct, aircraft
   pictogram, false, missing or displaced. For a missing path choose its area,
   then click at least two expected vertices; red is the expected reference.
   A crossing/unassigned vector is not automatically split or made into a flight
   path. The optional French style filter remains a stroke filter only.
5. **Save calibrations and findings** saves partial work for later resumption.
   Explicitly **Finish reviewing this page** after the required controls and
   path review; saving one finding never completes a page automatically.
   Export JSON for detector tuning. These actions do not install procedures or
   modify the operational VFR compilation. Four-language controls:
   `?lang=fr|en|de|es`.

Saved `feedback/<ICAO>.json` contains page-calibration drafts and findings bound
to original hash, page and detector signature. Stale evidence is refused; existing
history/revision checks remain. `pages[].plan` contains PDF bounds and four
longitude/latitude references. `pages[].profile` contains independent bounds,
NM/ft references and their distance/vertical datums. A calibrated finding includes
either degree/degree or NM/ft pairs with datums; never GPS for a vertical profile.
Difference metrics remain PDF-point sampled vertex-to-polyline distances, with
an operator-supplied expected path. The tool does not find an unknown ground
truth automatically. Omitted vectors are reported, not assumed absent.

```powershell
python tools/report-vfr/chart_feedback.py --data data/local/chart-review --out data/local/chart-review/differences.json
```

Actual local replay: 24 retained charts / 31 pages for ESGG, ESSA, ESSB, EGBB,
EGAA, EICK and LFBD, including ESGG SID/STAR and the twelve reported LFBD IACs.
This sample has no VACH chart and no recognised geographic route; the existing
French georeferenced VAC workflow remains supported. The discovered catalogue
(previously 855 review references) is inventory evidence, not completed reading.
Independent expectations and refusal cases are added to existing K616/K624;
the agreed final bank execution remains deferred.

## Automatic final-turn indications

The visual-landing reader can identify runway and MG/MD turn attributes from
a black forked final: a filled dart, its drawn shaft, supported quarter-turn
branches and a unique nearby runway/QFU label. Both indicated hands are kept
separately. Source evidence uses actual sha256 and physical page. These rows
remain check-required: they do not supply a complete circuit track, altitude
assignment, restriction interpretation or operational permission. Existing
unassigned altitude/height candidates remain separate. Unknown/missing/ambiguous
symbols never yield a default hand. Previous automatic circuit snapshots are
rebuilt once; reviewed selections keep their own cache and correction rules.

Focused invented tests: tests/test_vac_auto_circuits.py and
tests/fixtures/vac_final_turns/. The ordinary automatic_seed and
extract_automatic entry points are exercised; the calage-only PDF child keeps
its existing projection and no new AeroDB consumer is installed here.

## Absence is a proved verdict

Zero detected circuits means **to verify**. Declaring absence requires complete
map/text reading of a vector diagram, runway/base threshold agreement, supported
negative results from every sign family, a complete closed-term text search,
invented positive/negative pairs plus real family/absence references, and a VAC
cycle/reader version. These proofs are not all implemented: this version never
certifies absence. Text-only mentions are recorded as doubts. Existing positive
indications stay separate from a complete circuit or operational permission.

The maintained reference set and human reference roles are in
docs/technique/EAIP_READER_ROADMAP.md. Original PDFs and detailed replay results
stay under data/local. A human absence reference does not bypass the proof rules.
