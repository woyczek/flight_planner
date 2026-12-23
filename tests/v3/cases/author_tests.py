"""Area K - the test files of the author of the readers (`unittest`, taken AS THEY ARE), one case per file.

The sessions of the repository do not edit those files. A case runs one of them in an interpreter of its own and asks for at least the number of tests
that the file held when it entered, so that a file that runs nothing is not green. A test that needs an optional library skips without it (it is the file
that says so); the other tests of the file still run.

Rules covered
  * K1268 the unread altitude and speed cells of the non-serial RNP STAR rows (the author's second file on that module);
  * K1270 the non-serial RNP STAR rows (`tools/proc_rnp_star_rows.py`, nothing registers it) and the reference line of every invented page of
    `tests/fixtures/procedure_authors/`;
  * K1271 to K1277 the author's files on readers that the branch already holds (their rules are also written as cases of their own, ported test by test; these
    cases take the author's files as he wrote them, and what he adds to them later).
  * K1315 the source vector traces of a VFR chart (`tools/vfr_source_traces.py`, nothing registers it) and the reference line of its invented page.
  * K1327 the Hungarian profile of FRA points (`frame/aerodb/sources/hungarocontrol.json`) on its invented pages.
  * K1328 the RNAV pages with explicit NIL sections (`tools/aip/readers/marked_sections.py`, no profile names it); K1329 the raw cells of the points of an
    ENR 4.4 (`tools/aip/spaced_point_cells.py`, nothing registers it). K1330 the compact, symbol and spaced tables with explicit NIL sections
    (`tools/aip/readers/table_sections.py`, no profile names it).
  * K1333 to K1352 the author's files of the procedure readers of group 1 (serial coding, named RNP, RNAV/ILS segments, metric RNP, significant-point STAR,
    departure prose constraints, the datum of an appendix, the delivery contract); when taken in, nothing registered these readers (the three Italian forms with an appendix are branched since, case K1357). K1333, K1334 and K1352 hold the bounds and
    what is NOT wired.
  * K1335 and K1339 since the author’s change of 4 December 2026: their files share the policy of his delivery contract (`tests/procedure_delivery_policy.py`) and no longer ask that the planned
    registrations be absent; K29, a case of ours, still pins the list of the layouts that have a reader.
  * K1367 to K1372 the author's files of the fixes of 4 December 2026 to readers that the branch already holds and nothing calls: the unlimited limit of the two table families with NIL
    sections, the datum conflict of the point cells, the context headings of the narrative STAR, the pixels of the OCR child, the replay of the embedded-symbol child on an invented PDF.
  * K1373 and K1374 the author's files of the two fixes of the Irish reader (`tools/airnav_eaip.py`, WIRED): the route references to navaids joined from an ENR 4.1, the printed distance required.
  * K1405 the author's file of his fix to the two HTML readers of the Irish pages (`tools/aip_html_navaid_join.py`, `tools/aip_html_series.py`): an id or a class present without a value is
    absent evidence. The second one is read by the wired Irish reader.
  * K1406 the author's file of the bounds of the Irish point rows and of the three originals that the development replay of the Irish reader keeps (`tools/airnav_eaip.py`, WIRED).
  * K1408 the author’s file of the bounded coordinate values and of the redirects of the same development replay, and his file of the bounded remarks of the designated points (5 December). K1406 and K1408 first check that the reader reads through `outbound.opener` only
    and that this opener refuses to leave the host or https (`no_way_out`): without that, their files could reach the network, so they are not run.
  * K1376 and K1377 the author's files of the physical STAR grid (`tools/proc_star_route_grid.py`, `tools/proc_grid_cells.py`; nothing registers it). K1375 and K1378 the two files of the common
    coding grid, taken in once the author had invented its test page anew.
  * K1379 to K1386 the author's files of the tools delivered again (the grid child, the native grid and the RNAV transitions, the inventory of the ENR notes, the OCR coordinate blocks, the offline
    replay) and the one of the symbols of the STAR grid, which starts the grid child; nothing calls them from the suite.
  * K1387 to K1390 the author's files of the new ENR families (compact and spaced designated points, collated routes and points, restricted-route grids; keys of the table of the readers, no profile
    names them).
  * K1393 to K1397 the author's files of the AIXM fact components of 4 December 2026 (points and navaids, the shared bounded scan, distance and bearing indications, route availability and cruising
    levels, the cumulative budget of facts; nothing registers or calls them).
  * K1352 since the author’s change of 4 December 2026: his delivery contract ALLOWS the planned registrations (significant-point STAR, named serial RNP, RNAV/ILS segments, the enriched Spanish departures); it no longer says that they are absent; the case asks for its eight tests.
  * K1409 and K1410 the author’s files of the printed connecting flight plans (the syntax helper and the ENR 3.3 FRA tables, nothing registers or calls them); K1411, a case of ours, holds
    the bounds of that input, the cost of a hostile line and the imports of the two modules.
  * K1416 the author’s counterexamples of the connecting columns, K1417 those of the mixed subsections, K1418 those of the textual connecting plans (his three fixes of 5 December).
  * K1419 and K1420 the author's files of the compact designated points and of their collection with the routes (keys of the table of the readers, no profile names them); K1421 holds their
    bounds and what they may import.
  * K1412 to K1414 the author’s files of the positioned rows, of the connecting columns and of the mixed subsections (nothing registers or calls them); K1415, a case of ours, holds
    the cost of a full page and of an oversized cell, the largest input of line ends and the imports of the three modules.
  * K1402, a case of ours in this file: the production layout es-prose keeps parse_es_prose until the ergonomist says to branch.
  * K1398, a case of ours in this file: the shared AIXM scan gives a whole reading or a ValueError (red on the delivery before the author’s two fixes).
  * K1399 and K1400 the author's files of his two fixes of the AIXM components: the guards of the shared scan (namespace addresses, character data across feed boundaries, the events of the closing) and the shared encoding of the facts.
  * K1401 the author's file of the preflight of the departure prose constraints (`tools/proc_departure_constraints.py`, nothing registers it): the headers are counted before any table is built.
  * K1403 and K1404 the author's files of his fixes to the restricted-route grids (the page context is copied once per page) and to the two collating readers (their points are named apart from
    the profile).
  * K1407 the author's file of the fix to the offline replay of the grid readers: its report is written by the shared finite encoder, and the replay guards no JSON load of its own (what K469
    counts in `tools/`).
  * K1423 the author's file of the AIXM route identities and point descriptions (`tools/aip_aixm_descriptions.py`; nothing registers it and nothing calls it).
  * K1424 the author's file of the AIXM navaid systems and equipment (`tools/aip_aixm_navaid_components.py`; nothing registers it and nothing calls it).
  * K1425 the author's file of the AIXM navaid states, schedules and notes (`tools/aip_aixm_navaid_status.py`; nothing registers it and nothing calls it).
  * K1426 the author's file of the source records of the ENR 4.1 tables in seven, eight and ten columns (`tools/aip_html_navaid_records.py`; nothing registers it and nothing calls it).
  * K1427 the author's file of the control cells and sectors of an AIXM 4.5 snapshot (`tools/aip_control_volumes.py`, `tools/aip_control_xml.py`; nothing registers it and nothing calls it).
  * K1428 the author's file of the route legs of an AIXM 4.5 snapshot (`tools/aip45_routes.py`; nothing registers it and nothing calls it).
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case

AUTHOR_PAGES = ROOT / 'tests' / 'fixtures' / 'procedure_authors'

# The files of the author that the bench does NOT play (the relay and the ergonomist, 23 Dec 2026): not corrected, not moved, only left out of this runner, with the reason said by the SKIP.
EXCLUDED = {
    'test_proc_star_extracted_grid.py': 'the file writes an invented PDF into data/local/upload of the data repository of the workstation (ROOT/data) and has pdf_guard read it there: a test never writes into the data of the workstation',
}


def run(c, name, at_least):
    if name in EXCLUDED:
        return c.skip('left out of the bench: ' + EXCLUDED[name])
    r = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', name], cwd=str(ROOT), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=120)
    ran = re.search(r'^Ran (\d+) tests?', r.stderr, re.M)
    c.ge(int(ran[1]) if ran else 0, at_least, 'the tests of the file run', what=name)
    c.ok(r.returncode == 0, r.stderr[-1500:], 'OK', 'the file is green as its author wrote it', what=name)


def run_on_pdf(c, name, at_least, pdf, libraries=()):
    """A file of the author that reads an invented PDF kept in Git LFS: red, and said, when only the pointer is there; skipped without the optional libraries it cannot start without."""
    if name in EXCLUDED:
        return c.skip('left out of the bench: ' + EXCLUDED[name])
    c.eq((ROOT / pdf).read_bytes()[:40].startswith(b'version https://git-lfs'), False, 'the invented PDF itself, not its pointer (objet LFS absent)', what=pdf)
    if libraries:
        tools = str(ROOT / 'tools')
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import pdf_guard
        have = pdf_guard.versions(list(libraries))
        lacking = [n for n in libraries if pdf_guard.judge(n, have.get(n)) != 'ok']
        if lacking:
            return c.skip('optional libraries not installed: ' + ', '.join(lacking))
    run(c, name, at_least)


@case('K1270', 'Author tests, as written: the non-serial RNP STAR rows and their DMS appendix (not registered: no capability)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Non-serial RNP STAR rows and coordinate appendix » and « Intake without a second reading »; invented pages only')
def ka1(c):
    run(c, 'test_proc_rnp_star_rows.py', 21)
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import proc_readers
    folders = tuple(sorted(p.name for p in AUTHOR_PAGES.iterdir() if p.is_dir()))
    c.ok(folders, repr(folders), 'at least one folder', 'the pages of the modules that nothing registers yet', what='folders')
    c.eq(proc_readers.fixture_problems(str(AUTHOR_PAGES), readers=[{'fixtures': folders}]), [], 'every invented page has its reference line, every line its page', what='references')


@case('K1271', 'Author tests, as written: the published direction of the Irish airways and the labels of their points', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Tests »: the author’s unittest files are taken as they are, one case per file')
def ka2(c):
    run(c, 'test_airnav_directions.py', 50)


@case('K1272', 'Author tests, as written: the inline serial coding tables', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Tests »: the author’s unittest files are taken as they are, one case per file')
def ka3(c):
    run(c, 'test_proc_inline_tab.py', 15)


@case('K1273', 'Author tests, as written: the explicit coordinate tables', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Tests »: the author’s unittest files are taken as they are, one case per file')
def ka4(c):
    run(c, 'test_proc_point_table.py', 9)


@case('K1274', 'Author tests, as written: the visible reporting-point labels of a VFR chart', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Tests »: the author’s unittest files are taken as they are, one case per file')
def ka5(c):
    run(c, 'test_vfr_report_labels.py', 8)


@case('K1275', 'Author tests, as written: the OCR narrative STAR and its bounded child (the tests of the child skip without the optional OCR libraries)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Tests »: a case that needs an optional library skips without it')
def ka6(c):
    run(c, 'test_proc_narrative_star.py', 20)


@case('K1276', 'Author tests, as written: the drawn traces of a recommended circuit (the test of the child skips without PDFium)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Tests »: a case that needs an optional library skips without it')
def ka7(c):
    run(c, 'test_vfr_circuit_vectors.py', 11)


@case('K1277', 'Author tests, as written: the drawn holding symbols of a VFR chart', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Tests »: the author’s unittest files are taken as they are, one case per file')
def ka8(c):
    run(c, 'test_vfr_glyph_holds.py', 11)


@case('K1268', 'Author tests, as written: an altitude or a speed that the non-serial RNP STAR reader does not turn into a value stays unknown and is said, with its printed cell', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Non-serial RNP STAR rows and coordinate appendix », « Printed constraints »; invented pages only')
def ka9(c):
    run(c, 'test_proc_rnp_star_rows_unread.py', 10)


@case('K1315', 'Author tests, as written: the source vector traces of a VFR chart (not registered: no capability)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 quater, « Source-vector VFR traces »; § 5 octies, « Intake without a second reading »; invented geometry only')
def ka10(c):
    run(c, 'test_vfr_source_traces.py', 31)
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import proc_readers
    with tempfile.TemporaryDirectory() as tree:
        shutil.copytree(ROOT / 'tests' / 'fixtures' / 'vfr_source_traces', Path(tree) / 'vfr_source_traces')
        c.eq(proc_readers.fixture_problems(tree, readers=[{'fixtures': ('vfr_source_traces',)}]), [], 'every invented page has its reference line, every line its page', what='references')


@case('K1327', 'Author tests, as written: the Hungarian profile of FRA points through the registered family of the headed packages (five documents, the route sections published NIL)', 'K', static=True,
      tags=('airways-readers', 'author-tests'), rule='SPEC, « Headed NIL/FRA source profile (hungarocontrol) »; § 5 octies, « Tests »; invented pages only: the reading of the real edition stays the user\'s gesture')
def ka11(c):
    run(c, 'test_hungarocontrol_profile.py', 12)


@case('K1328', 'Author tests, as written: marked RNAV pages with explicit NIL supplements (no profile names the family)', 'K', static=True,
      tags=('airways-readers', 'author-tests'), rule='SPEC § 5 octies, « Marked RNAV tables with explicit NIL supplements »; invented pages only')
def ka_marked_sections(c):
    run(c, 'test_marked_sections.py', 29)


@case('K1329', 'Author tests, as written: the raw cells of the five-letter points of an ENR 4.4 (nothing registers it: no reader of points names it)', 'K', static=True,
      tags=('airways-readers', 'author-tests'), rule='SPEC § 5 octies, « Spaced point cells and referenced datum qualification »; invented pages only')
def ka_point_cells(c):
    run(c, 'test_spaced_point_cells.py', 30)


@case('K1330', 'Author tests, as written: compact, symbol and spaced RNAV tables with explicit NIL supplements (no profile names the family)', 'K', static=True,
      tags=('airways-readers', 'author-tests'), rule='SPEC § 5 octies, « Compact, symbol and spaced tables with explicit NIL supplements »; invented pages only')
def ka_table_sections(c):
    run(c, 'test_table_sections.py', 37)


@case('K1333', 'Author tests, as written: the route and leg capacities of the significant-point STAR rows', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Significant-point STAR rows »; invented pages only')
def ka_significant_star_limits(c):
    run(c, 'test_proc_significant_star_limits.py', 2)


@case('K1334', 'Author tests, as written: the input and table capacities of the departure prose constraints', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Departure prose constraints »; invented pages only')
def ka_departure_limits(c):
    run(c, 'test_proc_departure_limits.py', 2)


@case('K1335', 'Author tests, as written: the named serial RNP coding; its file allows the planned registration', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Named serial RNP coding »; invented pages only')
def ka_named_rnp(c):
    run(c, 'test_proc_named_rnp.py', 18)


@case('K1336', 'Author tests, as written: the named RNP coding with its coordinate appendix (branched for Italy)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Named RNP coding with its coordinate appendix »; invented pages only')
def ka_named_rnp_annex(c):
    run(c, 'test_proc_named_rnp_annex.py', 23)


@case('K1337', 'Author tests, as written: what the named RNP coding with an appendix refuses and leaves unread', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Named RNP coding with its coordinate appendix »; invented pages only')
def ka_named_rnp_annex_review(c):
    run(c, 'test_proc_named_rnp_annex_review.py', 4)


@case('K1338', 'Author tests, as written: what the named serial RNP coding refuses and leaves unread', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Named serial RNP coding »; invented pages only')
def ka_named_rnp_review(c):
    run(c, 'test_proc_named_rnp_review.py', 4)


@case('K1339', 'Author tests, as written: the serial RNAV/ILS segments and their uncoded final; its file allows the planned registration', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Serial RNAV/ILS segments »; invented pages only')
def ka_ils_rnav_segments(c):
    run(c, 'test_proc_ils_rnav_segments.py', 17)


@case('K1340', 'Author tests, as written: what the serial RNAV/ILS segments refuse and leave unread', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Serial RNAV/ILS segments »; invented pages only')
def ka_ils_rnav_segments_review(c):
    run(c, 'test_proc_ils_rnav_segments_review.py', 3)


@case('K1341', 'Author tests, as written: the RNAV/ILS segments with their appendix (branched for Italy)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « RNAV/ILS segments with an appendix »; invented pages only')
def ka_ils_segments_annex(c):
    run(c, 'test_proc_ils_segments_annex.py', 20)


@case('K1342', 'Author tests, as written: what the RNAV/ILS segments with an appendix refuse and leave unread', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « RNAV/ILS segments with an appendix »; invented pages only')
def ka_ils_segments_annex_review(c):
    run(c, 'test_proc_ils_segments_annex_review.py', 3)


@case('K1343', 'Author tests, as written: the inline-course RNP coding with metric TCH (branched for Italy)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Inline-course RNP coding with metric TCH »; invented pages only')
def ka_rnp_metric_rows(c):
    run(c, 'test_proc_rnp_metric_rows.py', 25)


@case('K1344', 'Author tests, as written: what the metric RNP coding refuses and leaves unread', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Inline-course RNP coding with metric TCH »; invented pages only')
def ka_rnp_metric_review(c):
    run(c, 'test_proc_rnp_metric_review.py', 3)


@case('K1345', 'Author tests, as written: the structured constraints of the non-serial RNP STAR rows', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Non-serial RNP STAR rows and coordinate appendix »; invented pages only')
def ka_rnp_star_structured(c):
    run(c, 'test_proc_rnp_star_structured.py', 12)


@case('K1346', 'Author tests, as written: the bounded serial coding helpers', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Serial coding helpers »; invented pages only')
def ka_serial_coding(c):
    run(c, 'test_proc_serial_coding.py', 5)


@case('K1347', 'Author tests, as written: a position of a same-page appendix needs a printed datum', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Same-page procedure coordinate appendices »; invented pages only')
def ka_appendix_datum(c):
    run(c, 'test_proc_appendix_datum.py', 1)


@case('K1348', 'Author tests, as written: a bare coordinates heading of a STAR appendix is no datum', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Non-serial RNP STAR rows and coordinate appendix »; invented pages only')
def ka_star_datum(c):
    run(c, 'test_proc_star_datum.py', 2)


@case('K1349', 'Author tests, as written: the significant-point STAR rows (not registered)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Significant-point STAR rows »; invented pages only')
def ka_significant_star(c):
    run(c, 'test_proc_significant_star.py', 6)


@case('K1350', 'Author tests, as written: the departure prose constraints (not wired: the Spanish reader of the suite is unchanged)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Departure prose constraints »; invented pages only')
def ka_departure_constraints(c):
    run(c, 'test_proc_departure_constraints.py', 6)


@case('K1351', 'Author tests, as written: the shape and the output bound of the departure prose constraints', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Departure prose constraints »; invented pages only')
def ka_departure_review(c):
    run(c, 'test_proc_departure_review.py', 2)


@case('K1352', 'Author tests, as written: the delivery contract of the procedure readers: reviewable through the common records; the planned registrations are allowed and the other layouts of the author refused; the Spanish reader may stay or take the planned enrichment', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Intake without a second reading » and « Who writes what »; invented pages only')
def ka_delivery_contract(c):
    run(c, 'test_procedure_delivery_contract.py', 8)


@case('K1367', 'Author tests, as written: a published UNL limit of the RNAV pages with NIL sections stays unlimited through the conversion (no profile names the family)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Marked RNAV tables with explicit NIL supplements »; the author’s unittest file is taken as it is; invented data only')
def ka_marked_unlimited(c):
    run(c, 'test_marked_sections_unlimited.py', 2)


@case('K1368', 'Author tests, as written: the unlimited bands of the compact, symbol and spaced tables with NIL sections (no profile names the family)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Compact, symbol and spaced tables with explicit NIL supplements »; the author’s unittest file is taken as it is; invented data only')
def ka_table_unlimited(c):
    run(c, 'test_table_sections_unlimited.py', 1)


@case('K1369', 'Author tests, as written: two printed datums that contradict each other refuse the point cells (nothing registers them)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Spaced point cells and referenced datum qualification »; the author’s unittest file is taken as it is; invented data only')
def ka_point_datum_conflict(c):
    run(c, 'test_spaced_point_datum_conflict.py', 1)


@case('K1370', 'Author tests, as written: at most eight headings of one context label in the narrative STAR, counted before any value is read (not wired)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Narrative STAR context bound »; the author’s unittest file is taken as it is; invented data only')
def ka_narrative_context(c):
    run(c, 'test_proc_narrative_context_bound.py', 2)


@case('K1371', 'Author tests, as written: the OCR child itself refuses a page of more than seven million rendered pixels (nothing calls it)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « OCR rendered-pixel bound »; the author’s unittest file is taken as it is; invented data only')
def ka_ocr_pixels(c):
    run(c, 'test_pdf_ocr_pixels.py', 2)


@case('K1372', 'Author tests, as written: the embedded-symbol child through the guard on an invented PDF (nothing calls it); skipped without the optional libraries', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Embedded visual-holding glyph child »; the author’s unittest file is taken as it is; invented data only')
def ka_glyph_child(c):
    run_on_pdf(c, 'test_pdf_vfr_glyphs_child.py', 2, 'tests/fixtures/vfr_glyph_child/invented-holds.pdf', ('pypdf', 'pypdfium2'))


@case('K1373', 'Author tests, as written: the route references to navaids joined from an ENR 4.1 with a referenced datum; an unread point is a barrier (the launcher does not fetch the ENR 4.1 yet)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « ENR route references to navaids without inline coordinates »; the author’s unittest file is taken as it is; invented data only')
def ka_navaid_join(c):
    run(c, 'test_airnav_navaid_join.py', 22)


@case('K1374', 'Author tests, as written: a leg without a finite positive printed distance refuses the whole conversion', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Required printed distance in the AirNav ENR leg reader »; the author’s unittest file is taken as it is; invented data only')
def ka_required_distance(c):
    run(c, 'test_airnav_required_distance.py', 8)


@case('K1405', 'Author tests, as written: an id or a class present without a value is absent evidence in the HTML navaid and series readers: no TypeError, no AttributeError', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, the paragraph on Annex-15 HTML attributes without a value; the author’s unittest file is taken as it is; invented markup only')
def ka_html_valueless(c):
    run(c, 'test_aip_html_valueless.py', 4)


def no_way_out(c):
    """Own guard before the two files that run the development replay of the Irish reader (AeroDB): they replace or wrap `outbound.opener`, and nothing leaves the machine as long as the reader reads
    through it and the shared policy refuses another host and a downgrade to http. If either stopped being true, running them could send a request out: the case is red and the file is not run."""
    import urllib.error
    import urllib.request
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import outbound
    bare = sum((ROOT / 'tools' / name).read_text(encoding='utf-8').count('urlopen(') for name in ('airnav_eaip.py', 'airnav_capture.py'))
    followed = []
    for target in ('http://www.airnav.ie/invented', 'https://elsewhere.invalid/invented'):
        try:
            outbound.SameHost().redirect_request(urllib.request.Request('https://www.airnav.ie/invented-start'), None, 302, 'Found', {}, target)
            followed.append(target)
        except urllib.error.HTTPError:
            pass
    c.eq((bare, followed), (0, []), 'the Irish reader reads through the shared opener only, and that opener refuses another host and a downgrade to http', what='no way out')
    return (bare, followed) == (0, [])


@case('K1406', 'Author tests, as written: the Irish point rows are bounded and an unfinished one refuses the page; the development replay keeps the three originals and passes the navaid page and the datum (no network)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Bounded AirNav source replay »; the author’s unittest file is taken as it is; invented data only')
def ka_airnav_source_guards(c):
    if no_way_out(c):
        run(c, 'test_airnav_source_guards.py', 6)


@case('K1408', 'Author tests, as written: a coordinate value of an Irish point row is searched over 64 characters at most; the development replay reads through the shared opener, which keeps the host and https, and its manifest keeps the address that served beside the one asked; the remarks of a point row are bounded, every one of them, and a page of repeated unclosed markers is refused at once', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Bounded AirNav source replay »; the author’s unittest file is taken as it is; invented data only, no network')
def ka_airnav_value_redirect(c):
    if no_way_out(c):
        run(c, 'test_airnav_value_redirect_guards.py', 5)
        run(c, 'test_airnav_remark_bounds.py', 5)


@case('K1376', 'Author tests, as written: the physical STAR route-description cells (not registered)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Physical STAR route-description cells »; the author’s unittest file is taken as it is; invented data only')
def ka_star_grid(c):
    run(c, 'test_proc_star_route_grid.py', 34)


@case('K1377', 'Author tests, as written: a minimum level column gives no unit of its own', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Physical STAR route-description cells »; the author’s unittest file is taken as it is; invented data only')
def ka_star_units(c):
    run(c, 'test_proc_star_grid_units.py', 5)


@case('K1379', 'Author tests, as written: the undecoded point symbols of the STAR grid, up to the real grid child on an invented PDF (that test skips without the optional libraries)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Physical STAR route-description cells »; the author’s unittest file is taken as it is; invented data only')
def ka_star_extracted(c):
    run_on_pdf(c, 'test_proc_star_extracted_grid.py', 10, 'tests/fixtures/procedure_authors/star_extracted_grid/invented.pdf')


@case('K1380', 'Author tests, as written: the grid child bounds the edges and the crossings before it looks for a table', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Ruled-grid extraction child »; the author’s unittest file is taken as it is; invented data only')
def ka_grid_limits(c):
    run(c, 'test_pdf_grid_limits.py', 4)


@case('K1381', 'Author tests, as written: the RNAV transition grids refuse a missing summary cell (not registered)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « RNAV transition physical grids »; the author’s unittest file is taken as it is; invented data only')
def ka_transition_grid(c):
    run(c, 'test_proc_transition_grid.py', 5)


@case('K1382', 'Author tests, as written: the inventory of the physical ENR notes (a development inventory)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Physical ENR note inventory »; the author’s unittest file is taken as it is; invented data only')
def ka_note_inventory(c):
    run(c, 'test_aip_html_note_inventory.py', 11)


@case('K1383', 'Author tests, as written: the two budgets of the note inventory', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Physical ENR note inventory »; the author’s unittest file is taken as it is; invented data only')
def ka_note_limits(c):
    run(c, 'test_aip_html_note_limits.py', 3)


@case('K1384', 'Author tests, as written: the OCR coordinate-label blocks (not wired)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « OCR coordinate-label blocks »; the author’s unittest file is taken as it is; invented data only')
def ka_coordinate_blocks(c):
    run(c, 'test_vfr_coordinate_blocks.py', 13)


@case('K1385', 'Author tests, as written: the coordinate words are bounded before any pairing', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « OCR coordinate-label blocks »; the author’s unittest file is taken as it is; invented data only')
def ka_coordinate_limits(c):
    run(c, 'test_vfr_coordinate_limits.py', 2)


@case('K1386', 'Author tests, as written: the offline replay of the grid readers writes only its own report', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Offline native-grid evidence replay »; the author’s unittest file is taken as it is; invented data only')
def ka_grid_replay(c):
    run(c, 'test_eaip_grid_replay.py', 7)


@case('K1387', 'Author tests, as written: the compact and spaced designated-point families (no profile names them)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Compact designated-point rows with wrapped notes »; the author’s unittest file is taken as it is; invented data only')
def ka_point_completion(c):
    run(c, 'test_point_completion.py', 41)


@case('K1388', 'Author tests, as written: the routes, the NIL sections and the designated points read together (no profile names the family)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Collated RNAV, NIL and designated-point sources »; the author’s unittest file is taken as it is; invented data only')
def ka_rnav_points(c):
    run(c, 'test_rnav_point_sections.py', 25)


@case('K1389', 'Author tests, as written: the indexed restricted-route grids and their conditions (no profile names the family)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Indexed restricted-route physical grids »; the author’s unittest file is taken as it is; invented data only')
def ka_restricted_grid(c):
    run(c, 'test_restricted_grid.py', 26)


@case('K1390', 'Author tests, as written: the ordinary and restricted routes collated without losing a condition (no profile names the family)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Collated ordinary RNAV/NIL and restricted grids »; the author’s unittest file is taken as it is; invented data only')
def ka_guarded_rnav(c):
    run(c, 'test_guarded_rnav_sections.py', 13)


@case('K1393', 'Author tests, as written: the AIXM point and navaid snapshots with an explicit CRS, date and scope (not registered)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Explicit-CRS AIXM snapshot point facts »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_points(c):
    run(c, 'test_aip_aixm_points.py', 43)


@case('K1394', 'Author tests, as written: the shared bounded AIXM scan', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Shared bounded AIXM scan »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_scan(c):
    run(c, 'test_aip_aixm_snapshot.py', 11)


@case('K1395', 'Author tests, as written: the AIXM distance and bearing indications, no point projected (not registered)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « AIXM distance and bearing indications »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_indications(c):
    run(c, 'test_aip_aixm_indications.py', 36)


@case('K1396', 'Author tests, as written: the AIXM route availability, layers and literal cruising levels (not registered)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « AIXM route availability and explicit cruising-level facts »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_route_facts(c):
    run(c, 'test_aip_aixm_route_facts.py', 45)


@case('K1423', 'Author tests, as written: the AIXM route identities and point descriptions — every designator part kept apart and no code composed, nil, missing and empty cells distinct, a unit or a code never interpreted, an unstated zone never defaulted, the lifetime kept without activation, annotations with their language, text kept whole and never an instruction, conflicting languages refused, '
      'an unknown child, a duplicated cell, a contradictory nil or an external airport reference refusing the identity that holds it and no other, duplicated identifiers poisoning every occurrence, a stamp kept on each fact and never merged, an unread route availability counted and not dropped, a point without a readable position in a declared system refused, an accuracy and a language checked (a bound of an owner or a total rejecting the owner, never the message), every bound read at its value and one beyond (a cell of 128 characters, a note of 4000, 64 notes an owner, 16 translations, 10000 notes, 16000 translations, 20000 members, four identifiers, 32 million characters, 200000 cells, the output and the retained budget), invented fixtures and no input or process (not registered, nothing calls it)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « AIXM route identities and point descriptions »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_descriptions(c):
    run(c, 'test_aip_aixm_descriptions.py', 54)
    run(c, 'test_aip_aixm_descriptions_review.py', 15)


@case('K1424', 'Author tests, as written: the AIXM navaid systems and equipment — a system and its eight classes of equipment kept apart, each with its own position (never borrowed from the other), no position given to a system or a piece of equipment by a link, a position refused when its system, axes, unit, dimension or ordinates are not those declared, nil, missing and empty cells distinct, a frequency converted only when printed with its unit and never inferred from a channel, a frequency outside the band of its type kept as printed and not given as a frequency, a position kept as printed with its marks (axes not declared, rounded), components kept with their qualifiers and their unresolved links, an airport and a runway left as links, status, annotation, authority and extension counted and not read, a stamp kept on each record with the one snapshot chosen beside baseline and delta slices that are counted, a lifetime kept without activation and its faults named as such, duplicated identifiers poisoning every occurrence (also in a class not read), '
      'a bound of an owner or of a total rejecting that owner and no other, every bound read at its value and one beyond (32 components, 10000 components, a cell of 128 characters, 20000 members, 32 million characters, 200000 cells, 32 airport links, the output and the retained budget), a large message read in windows with its cursors, invented fixtures and no input or process (not registered, nothing calls it)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « AIXM navaid systems and equipment »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_navaid_components(c):
    run(c, 'test_aip_aixm_navaid_components.py', 42)
    run(c, 'test_aip_aixm_navaid_components_review.py', 26)


@case('K1425', 'Author tests, as written: the AIXM navaid states, schedules and notes — a state and a schedule kept as printed cells once each value has passed its closed list or shape (the codes of the state, of the day, of the reference, of the events, the clock, the day and the month, the relative duration with its unit) and a value outside it refusing its owner, a missing state giving no default one, the collection named for what it is and never an availability, two equal midnights never read as all day, a solar word or a bulletin word left as written, a note kept whole with its language and never an instruction, an authority kept as an unresolved local link and an external one refused, an unknown child of a state or of a schedule refusing its owner, a stamp kept on each record, a lifetime kept without activation and its faults named as such, '
      'a bound of an owner or of a total rejecting that owner and no other, every bound read at its value and one beyond (32 states, 32 schedules, 32 authorities, 64 notes, 16 translations, 2048 states, 4096 schedules, 2048 notes, 4096 translations, 65536 cells, 20000 members, 32 million characters, the output and the retained budget), a message read in windows of at most 128 members with the identifiers of all the members checked in each, invented fixtures and no input or process (not registered, nothing calls it)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Navaid source status, schedules and annotations »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_navaid_status(c):
    run(c, 'test_aip_aixm_navaid_status.py', 35)
    run(c, 'test_aip_aixm_status_validation.py', 10)


@case('K1426', 'Author tests, as written: the source records of the ENR 4.1 tables in seven, eight and ten columns — the three layouts kept by their closed headers and never by a country, the identifier of the row and the one printed having to agree, an unknown service never guessed, compact and symbol positions giving the same printed degrees, minutes and seconds, a tail after the position kept as text and never an altitude or a permission, no datum, no decimal position, no frequency and no schedule made up, a bad position or identity rejecting its row alone and keeping its cells, '
      'conflicting occurrences all rejected and equal ones kept apart, deleted and hidden rows never current, a row before its header counted and not scoped, an unsupported header refused, every bound read at its value and one beyond (2000 rows, a cell of 4000 characters, the input, the serialised output, the fragments of a cell), nested or unclosed rows and duplicated attributes refused, invented fixtures and no input or process (not registered, nothing calls it)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Annex-15 ENR 4.1 source records »; the author’s unittest file is taken as it is; invented data only')
def ka_html_navaid_records(c):
    run(c, 'test_aip_html_navaid_records.py', 24)


@case('K1427', 'Author tests, as written: the control cells and sectors of an AIXM 4.5 snapshot — sectors, national planning zones and FRA cells chosen by their explicit source types and never by a name, an exact identity (mid, type and code) joining a boundary to its volume whatever the order of the file, a boundary instruction other than a great-circle point (frontier, rhumb line, arcs) refusing the volume and keeping every source instruction, a failed boundary leaving the other volumes read, vertical limits read in feet from an explicit reference (mean sea level, standard pressure or ground-relative height, the last marked and never mixed with the others) and the volume rejected when a value, a unit or a reference is outside the closed lists, a closed list of activity codes, several published contours of one volume kept apart in the order of the source, never joined and marked as an unqualified partition (one bad part refusing the whole volume), reversed limits and out-of-range positions rejected, a datum required, '
      'a snapshot edition with its width and zone, a wrong root, a DTD or entities and a malformed tail refusing the whole input, every bound read at its value and one beyond (1000 volumes, 2000 boundaries, 4096 and 20000 vertices, the nodes of one member refused before any tree is built (a million children), the retained source copies, the input, the serialised output, the nodes, the depth and the members of the file, namespaces and the text across chunks), source values never taken as instructions, duplicate identities kept as source occurrences and poisoning the join, invented fixtures with their references; no entry, no call, no reading of a file', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Separate AIXM 4.5 control-volume source contract »; the author’s unittest file is taken as it is; invented data only')
def ka_control_volumes(c):
    run(c, 'test_aip_control_volumes.py', 43)
    run(c, 'test_aip_control_volumes_parts.py', 7)


@case('K1428', 'Author tests, as written: the route legs of an AIXM 4.5 snapshot — the route and both endpoints joined by their exact typed identity (mid, designator or identifier, printed position) to a definition whatever the order of the file, a datum required, a printed length in NM agreeing with the endpoints within the tolerance and never replaced by a computed one, tracks and vertical limits kept as printed (a limit with no explicit reference left unknown), a direction never deduced from a level code or a reverse track and the leg marked for review, a failed leg kept as a rejected record with its source and never bridged, duplicate definitions and legs poisoning their references, '
      'windows of the reading (offset and limit over the source legs) reproducing the whole reading in order and refusing a bad window, a snapshot edition with its zone, every bound read at its value and one beyond (definitions, legs, the output, the retained source copies, a million children of an unrelated member refused before any tree), the shared bounded scan refusing a DTD, entities and a malformed tail, invented fixtures with their references; no entry, no call, no reading of a file', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Separate AIXM 4.5 route-leg source contract »; the author’s unittest file is taken as it is; invented data only')
def ka_aip45_routes(c):
    run(c, 'test_aip45_routes.py', 35)


@case('K1439', 'Author tests, as written: the exact-anchor FNT source paths of an AIXM 4.5 snapshot — the open GRC/END borders read with their full definitions and the airspace boundaries that cite them by an exact printed identity, a path of source vertex indexes from the exact start anchor to the exact end anchor in both directions and never a shortest path or a tolerance, an anchor missing or repeated in the border refusing the frontier and the whole boundary with its evidence kept, a closed chain, a rhumb line or arc, an unknown field or another datum refusing the border, nearest-vertex gaps kept as diagnostics only, every bound read at its value and one beyond (borders, vertices, boundaries, references, path indexes, distance comparisons, the output), the shared bounded scan refusing a DTD, entities and a malformed tail, invented fixtures with their references; not registered, no call, no reading of a file', 'K', static=True,
      tags=('author-tests',), rule='SPEC « Exact FNT source paths over open GRC/END borders (aip45_frontier_paths, schema 1) »; the author’s unittest file is taken as it is; invented data only (its number is provisional)')
def ka_aip45_frontier_paths(c):
    run(c, 'test_aip45_frontier_paths.py', 40)


@case('K1397', 'Author tests, as written: the cumulative budget of retained facts', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « AIXM route availability and explicit cruising-level facts »; the author’s unittest file is taken as it is; invented data only')
def ka_fact_budget(c):
    run(c, 'test_aip_fact_budget.py', 8)


@case('K1398', 'The shared AIXM scan gives a whole reading or a ValueError, never a part; an over-long namespace address is refused; the bound on the tail of a node holds wherever the 64 KiB feed boundary falls', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Shared bounded AIXM scan » (no result until the entire scan succeeds; node text and tail at most 4,000) and the refusal of Sécurisation of 4 December 2026 (D1: the events that the closing of the parser gives are not read; D2: no bound on the length of an xmlns address). Our case, not the author’s: written before his two fixes, which answer it. Red before them, seen by direct calls (Python 3.14.7, expat 2.8.2): a long comment before the members gave a reading of NO member without an error, 200,000 signs of namespace address passed, a tail of 5,000 signs across the feed boundary passed. It never reads the words of a refusal. Invented text built in memory.')
def ka_aixm_scan_whole(c):
    for folder in ('tools', 'tests'):
        if str(ROOT / folder) not in sys.path:
            sys.path.insert(0, str(ROOT / folder))
    import aip_aixm_points as P
    import aip_aixm_snapshot as S
    from aixm_snapshot_fixtures import document, feature

    def whole(text, members):
        """'refused' (a ValueError), 'whole' (every member given to the reader and counted), or what is in between."""
        seen = []
        try:
            count = S.scan(text, lambda ns, element: seen.append(1))
        except ValueError:
            return 'refused'
        return 'whole' if (count, len(seen)) == (members, members) else f'partial: {len(seen)} of {members} members consumed, {count} returned'

    c.eq(whole(document(), 1), 'whole', 'control: an ordinary message is read', what='control')
    # D1: a long token delays the last events of the parser until it is closed
    long = '<!--' + 'x' * 200000 + '-->'

    def members(n):
        return ''.join(feature(i) for i in range(n))

    for label, text, total in (('a long comment before the members', document(metadata=long, members=members(3)), 3),
                               ('a long comment before the last member', document(members=members(3) + long + feature(3)), 4),
                               ('forty members, a long comment, one more', document(members=members(40) + long + feature(40)), 41)):
        said = whole(text, total)
        c.ok(said in ('whole', 'refused'), said, 'whole or refused', 'D1: never a part of the message', what=label)
        try:
            read = P.read(text)
            held = len(read['points']) + len(read['rejected'])
        except ValueError:
            held = total
        c.eq(held, total, 'D1 through the point reader: every identity is answered, or the message is refused', what=label)
    # D2: the address of a namespace is not an attribute of the tree, it needs its own bound
    address = ' xmlns:z="' + 'z' * 100000 + '"'
    for label, text in (('on the root', document().replace('<m:AIXMBasicMessage ', '<m:AIXMBasicMessage' + address + ' ', 1)),
                        ('on the metadata', document(metadata='<a:messageMetadata' + address + '/>'))):
        c.eq(whole(text, 1), 'refused', 'D2: a namespace address of 100,000 signs is refused', what=label)

    # the tail of a node: the same bound inside the first block fed to the parser and across its end
    def tail(pad, n):
        return document(metadata='<a:messageMetadata><!--' + 'x' * pad + '--><a:note/>' + 'v' * n + '</a:messageMetadata>')

    across = 65536 - (tail(0, 0).index('<a:note/>') + len('<a:note/>')) - 10
    c.eq((whole(tail(0, 4000), 1), whole(tail(0, 4001), 1), whole(tail(across, 4000), 1)), ('whole', 'refused', 'whole'), 'controls: the bound inside the first block, and the exact bound across its end', what='tail controls')
    c.eq(whole(tail(across, 5000), 1), 'refused', 'a tail over the bound is refused across the end of a block too', what='tail across')


@case('K1399', 'Author tests, as written: the guards of the shared AIXM scan before any name is expanded, and after the parser is closed', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Shared bounded AIXM scan »; the author’s unittest file is taken as it is; invented data only')
def ka_aixm_scan_guards(c):
    run(c, 'test_aip_aixm_snapshot_security.py', 16)


@case('K1400', 'Author tests, as written: the shared finite JSON encoding of the facts, apart from the guards of the JSON readers', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « AIXM route availability and explicit cruising-level facts »; the author’s unittest file is taken as it is; invented data only')
def ka_fact_encoding(c):
    run(c, 'test_aip_fact_encoding.py', 3)


@case('K1401', 'Author tests, as written: the departure headers over the table capacity are refused before any table is built (not wired)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Departure prose constraints »; the author’s unittest file is taken as it is; invented data only')
def ka_departure_preflight(c):
    run(c, 'test_proc_departure_preflight.py', 4)


@case('K1402', 'The production Spanish departure reader is not branched: the layout es-prose keeps parse_es_prose', 'K', static=True,
      tags=('procedure-readers',), rule='The ergonomist, 4 December 2026 (through the relay): the widened delivery contract of the author (f465c2e92) ALLOWS es-prose to take proc_departure_constraints; the suite says that it has not. WHY: a family is branched on the word of the ergonomist only, after AeroDB’s count on the sets of the repository and its sentence of gain. HOW IT LIFTS: on that day this case changes in the SAME commit as the branching, and that commit quotes the decision. It judges the branching alone, not the reader of the author (his contract, K1352, stays his); it lifts no prerequisite of Spain on his side.')
def ka_spanish_not_branched(c):
    if str(ROOT / 'tools') not in sys.path:
        sys.path.insert(0, str(ROOT / 'tools'))
    import proc_it_es
    import proc_layouts as L
    legacy = proc_it_es.parse_es_prose
    listed = [e.read is legacy for e in L.LAYOUTS if e.name == 'es-prose']
    c.eq((listed, L.BY_NAME['es-prose'].read is legacy, L.PARSERS.get('es-prose') is legacy), ([True], True, True),
         'es-prose keeps parse_es_prose, in the list of the layouts and in the two tables derived from it: another reader there is a branching, and takes the word of the ergonomist (see the rule)', what='es-prose')


@case('K1403', 'Author tests, as written: the restricted-route grids copy the context of a page once, and a large invented page stays bounded (no profile names the family)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Indexed restricted-route physical grids »; the author’s unittest file is taken as it is; invented data only')
def ka_restricted_context(c):
    run(c, 'test_restricted_grid_context.py', 2)


@case('K1404', 'Author tests, as written: the two collating readers name their points apart from the profile and its source (no profile names either family)', 'K', static=True,
      tags=('author-tests',), rule='the author’s unittest file is taken as it is; it reads the source of his two readers, which K739 reads too')
def ka_point_locals(c):
    run(c, 'test_reader_point_locals.py', 1)


@case('K1375', 'Author tests, as written: the common SID and STAR coding grid and its RF evidence, on a page whose geometry the author has invented anew (nothing registers it)', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Common-route coding cells and RF evidence »; the author’s unittest file is taken as it is; invented data only')
def ka_common_coding(c):
    run(c, 'test_proc_common_coding_grid.py', 27)


@case('K1378', 'Author tests, as written: a datum printed in the table that contradicts the one of the document refuses the common coding grid', 'K', static=True,
      tags=('procedure-readers', 'author-tests'), rule='SPEC § 5 octies, « Common-route coding cells and RF evidence »; the author’s unittest file is taken as it is; invented data only')
def ka_common_datum(c):
    run(c, 'test_proc_common_grid_datum.py', 1)


@case('K1407', 'Author tests, as written: the replay of the grid readers refuses a deeply nested report before writing, and keeps no recursion guard of its own beside the common JSON reader', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Grid replay encoding and input guards »; the author’s unittest file is taken as it is; invented data only')
def ka_replay_json_guard(c):
    run(c, 'test_eaip_grid_json_guard.py', 2)


@case('K1409', 'Author tests, as written: the syntax of a printed connecting flight plan — points, airways and DCT in their printed order, no link invented, exact bounds (nothing calls the helper)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Printed connecting-flight-plan syntax »; the author’s unittest file is taken as it is; invented data only')
def ka_connecting_path(c):
    run(c, 'test_aip_connecting_path.py', 9)


@case('K1410', 'Author tests, as written: the ENR 3.3 FRA connecting tables — printed owner, headings, clauses, context, unread rows, no airway leg invented, each bound at its value and one beyond (nothing registers the reader)',
      'K', static=True, tags=('author-tests',), rule='SPEC § 5 octies, « Supplemental ENR connecting-plan tables »; the author’s unittest file is taken as it is; invented data only')
def ka_connecting_plans(c):
    run(c, 'test_aip_connecting_plans.py', 35)


@case('K1411', 'Connecting-plan reader of the author: its input is bounded (characters, pages, raw lines, length of a line), a hostile line of 400 characters repeated over eight pages is read as unread rows in a short time, '
      'a row that leaves a parenthesis open refuses the reading as fast, and the two modules import nothing that could open a file or a network', 'K', static=True, tags=('author-tests',),
      rule='the relay, 5 December 2026 (lot of the author): « Vérifie les bornes : taille d’entrée, nombre de lignes, longueur de ligne, pire cas d’une ligne »; SPEC § 5 octies, « Supplemental ENR connecting-plan tables »; invented data only')
def ka_connecting_bounds(c):
    import ast
    import time
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import aip_connecting_path as path
    import aip_connecting_plans as plans
    profile = {'country': 'MODEL STATE', 'publisher': 'MODEL AIS'}
    heading = ['ZAAA SID Final', 'Waypoint', 'ZAAA FRA Departure Connecting Point Flight Plan']

    def page(number, body):
        title = ['ENR 3.3 Other Routes', 'ENR 3.3.1 FRA Connecting routes'] if number == 1 else []
        return '\n'.join(['AIP MODEL STATE', 'MODEL AIS', 'ENR 3.3 - %d' % number, *title, *body, '03 JAN 30', 'AIRAC AMDT 003/30'])

    def read(texts):
        try:
            return '', plans.read(texts, profile)
        except ValueError as e:      # a Refusal is a ValueError: its code is compared
            return getattr(e, 'reason', type(e).__name__), None
    c.eq((plans.MAX_PAGES, plans.MAX_PAGE_CHARS, plans.MAX_CHARS, plans.MAX_LINES, plans.MAX_LINE, path.MAX_CHARS, path.MAX_ITEMS), (200, 200000, 8000000, 24000, 400, 400, 65), 'the bounds as the contract writes them', what='bounds')
    c.eq([read(['x' * 200001])[0], read(['x' * 200000] * 41)[0], read(['x'] * 201)[0]], ['too-many-pages'] * 3, 'one character too many in a page, in the whole input, or one page too many: refused', what='size')
    c.eq([read(['\n' * 24001])[0], read(['\n' * 24000])[0]], ['too-many-objects', 'not-enr'], 'one raw line too many is refused for its count; at the bound the reading goes on to the owner of the page', what='lines')
    started = time.monotonic()
    why = read(['\n' * 200000] * 40)[0]
    c.eq((why, time.monotonic() - started < 10), ('too-many-objects', True), 'the largest input made of line ends only is refused in a short time', what='largest')
    c.eq([read([page(1, heading + ['x' * n])])[0] for n in (400, 401)], ['', 'bad-values'], 'a line of 400 characters is read, one of 401 refuses the reading', what='length')
    shapes = {'parentheses opened and closed': 'ZENAA ' + '()' * 197, 'hyphens spaced apart': ('ZENAA ZENAB ZENAA' + ' -' * 200)[:399], 'short items to the end': ('ZENAA ' + 'ZA-' * 140)[:399] + 'Z',
              'words without a plan': ('ZENAA ' * 70)[:399], 'one long token': 'ZENAA ' + 'A' * 394}
    for name, line in shapes.items():
        texts = [page(n, heading + [line] * 497) for n in range(1, 9)]
        started = time.monotonic()
        why, out = read(texts)
        spent = time.monotonic() - started
        c.eq((why, out and (len(out['unread']), len(out['plans']))), ('', (3976, 0)), '3976 rows of this shape: each one is an unread row, none a plan', what=name)
        c.ok(spent < 15, '%.1f s' % spent, 'under 15 s', 'a hostile line does not cost more than its length', what=name)
    texts = [page(n, heading + ['ZENAA ' + '(' * 394] * 497) for n in range(1, 9)]
    started = time.monotonic()
    why = read(texts)[0]
    c.eq((why, time.monotonic() - started < 15), ('bad-values', True), 'since the author’s fix of 5 December a row that leaves a parenthesis open refuses the reading, in a short time', what='parentheses never closed')
    allowed = {'aip_connecting_path': {'re', 'aip_fact_encoding'}, 'aip_connecting_plans': {'re', 'unicodedata', 'aip', 'aip.common', 'aip_connecting_path', 'aip_fact_budget', 'aip_fact_encoding'}}
    for name, expected in allowed.items():
        found = set()
        for node in ast.walk(ast.parse((ROOT / 'tools' / (name + '.py')).read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                found |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                found.add(node.module)
        c.eq(sorted(found - expected), [], 'nothing beyond the pure helpers: no module that opens a file, a process or a network', what=name)


@case('K1412', 'Author tests, as written: the positioned words of one page grouped into physical rows — exact shapes, ambiguity kept and named, every bound at its value and one beyond (nothing calls the helper)', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5 octies, « Bounded positioned-word rows »; the author’s unittest file is taken as it is; invented data only')
def ka_word_rows(c):
    run(c, 'test_aip_word_rows.py', 16)


@case('K1413', 'Author tests, as written: the connecting-plan tables read from their physical columns — shared cells, retained words and rules, refusals of lost rules and unsupported headings, each bound at its value and one beyond (nothing registers the reader)',
      'K', static=True, tags=('author-tests',), rule='SPEC § 5 octies, « Physical connecting-plan columns and shared cells »; the author’s unittest file is taken as it is; invented data only')
def ka_connecting_columns(c):
    run(c, 'test_aip_connecting_columns.py', 42)


@case('K1414', 'Author tests, as written: an ENR 3.3 of a subsection published NIL followed by prose of references — the NIL never extends to the part, references kept as printed, each bound at its value and one beyond (nothing registers the reader)',
      'K', static=True, tags=('author-tests',), rule='SPEC § 5 octies, « Mixed subsection NIL and FRA-reference prose »; the author’s unittest file is taken as it is; invented data only')
def ka_mixed_sections(c):
    run(c, 'test_aip_mixed_sections.py', 28)


@case('K1415', 'Connecting columns and mixed subsections of the author: a page full of words and cells is read in a short time, one cell holding nearly every word of a page is refused for its text, '
      'the largest input of line ends is refused for its count, and the three modules import nothing that could open a file or a network', 'K', static=True, tags=('author-tests',),
      rule='the relay, 5 December 2026 (second lot of the author on the connecting tables): « bornes, et défauts constatés sur texte inventé »; SPEC § 5 octies; invented data only')
def ka_columns_bounds(c):
    import ast
    import time
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import aip_connecting_columns as columns
    import aip_mixed_sections as mixed
    import aip_word_rows as rows
    profile = {'country': 'MODEL STATE', 'publisher': 'MODEL AIS'}

    def word(text, x, y, width):
        return {'text': text, 'x0': x, 'x1': x + width, 'top': y, 'bottom': y + 4, 'font': 'F'}

    def said(words, x, y):
        out = []
        for token in words.split():
            out.append(word(token, x, y, max(2, len(token) * 2)))
            x = out[-1]['x1'] + 2
        return out

    def native(body, rules, width):
        words = []
        for i, line in enumerate(['AIP MODEL STATE', 'MODEL AIS', 'ENR 3.3 - 1', '06 JUN 2030', 'AIRAC AMDT 02/30', 'ENR 3.3 Other Routes', 'ENR 3.3.1 FRA Connecting routes']):
            words += said(line, 40, 10 + i * 8)
        words += said('ZAAA SID Final Waypoint', 50, 100) + said('ZAAA FRA Departure Connecting Point', 250, 100) + said('Flight Plan', 450, 100)
        return {'page': 1, 'width': width, 'height': 4000, 'words': words + body, 'rules': [{'x0': 40, 'x1': width - 100, 'top': y} for y in rules]}

    def text(page):
        lines = {}
        for w in sorted(page['words'], key=lambda w: (w['top'], w['x0'])):
            lines.setdefault(w['top'], []).append(w['text'])
        return '\n'.join(' '.join(v[i:i + 40]) for v in lines.values() for i in range(0, len(v), 40))      # only the tokens of the text page are compared with the positions

    def read(page):
        started = time.monotonic()
        try:
            why, out = '', columns.read([text(page)], profile, native=[page])
        except ValueError as e:      # a Refusal is a ValueError: its code is compared
            why, out = getattr(e, 'reason', type(e).__name__), None
        return why, out, time.monotonic() - started
    c.eq((columns.MAX_PAGES, columns.MAX_TABLES, columns.MAX_TABLES_PER_PAGE, columns.MAX_ROWS, columns.MAX_CELLS, columns.MAX_CONTEXT_WORDS, columns.MAX_INPUT_CHARS, columns.MAX_OUTPUT_CHARS, columns.MAX_CELL_CHARS, columns.MAX_RULES),
         (200, 1024, 8, 4096, 12288, 100000, 16000000, 16000000, 4000, 512), 'the bounds as the contract writes them', what='bounds of the columns')
    c.eq((rows.MAX_WORDS, rows.MAX_RULES, rows.MAX_ROWS, rows.MAX_TEXT, rows.MAX_INPUT_CHARS, rows.MAX_OUTPUT_CHARS), (10000, 10000, 2000, 400, 4000000, 8000000), 'the bounds as the contract writes them', what='bounds of the rows')
    c.eq((mixed.MAX_PAGES, mixed.MAX_PAGE_CHARS, mixed.MAX_CHARS, mixed.MAX_LINES, mixed.MAX_LINE, mixed.MAX_CLAUSES, mixed.MAX_CLAUSE_LINES, mixed.MAX_REFERENCES, mixed.MAX_OUTPUT_CHARS),
         (32, 200000, 2000000, 6000, 400, 128, 128, 1024, 8000000), 'the bounds as the contract writes them', what='bounds of the subsections')
    body = []
    for j in range(470):
        y = 111 + j * 7
        body += [word('ZENAA', 50, y, 10), word('ZENAB', 250, y, 10), word('DCT', 450, y, 6), word('ZENAA', 460, y, 10)] + [word('x', 480 + k * 3, y, 1) for k in range(17)]
    why, out, spent = read(native(body, [95, 110] + [110 + (j + 1) * 7 for j in range(470)], 1000))
    c.eq((why, out and tuple(out['stats'][k] for k in ('tables', 'rows', 'cells', 'unread'))), ('', (1, 470, 1410, 470)), '470 rows of three cells on one page of nearly 10000 words', what='full page')
    c.ok(spent < 15, '%.1f s' % spent, 'under 15 s', 'a page full of cells does not cost more than a few passes over its words', what='full page')
    body = [word('A', 460 + (i % 900) * 3, 111 + (i // 900) * 5, 1) for i in range(9900)]
    why, _, spent = read(native(body, [95, 110, 170], 4000))
    c.eq((why, spent < 15), ('too-many-objects', True), 'one cell of 9900 words is refused for its text, in a short time', what='one cell')
    started = time.monotonic()
    got = []
    for pages in (10, 11):
        try:
            mixed.read(['\n' * 200000] * pages, profile)
            got.append('')
        except ValueError as e:
            got.append(getattr(e, 'reason', type(e).__name__))
    c.eq((got, time.monotonic() - started < 10), (['too-many-objects', 'too-many-pages'], True), 'the largest input made of line ends only is refused for its lines, one page more for its size', what='line ends')
    allowed = {'aip_word_rows': {'math', 'unicodedata', 'aip_fact_encoding'}, 'aip_connecting_columns': {'re', 'bisect', 'collections', 'aip.common', 'aip_connecting_path', 'aip_connecting_plans', 'aip_fact_budget', 'aip_fact_encoding', 'aip_word_rows'},
               'aip_mixed_sections': {'re', 'unicodedata', 'aip', 'aip.common', 'aip_fact_budget', 'aip_fact_encoding'}}
    for name, expected in allowed.items():
        found = set()
        for node in ast.walk(ast.parse((ROOT / 'tools' / (name + '.py')).read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                found |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                found.add(node.module)
        c.eq(sorted(found - expected), [], 'nothing beyond the pure helpers: no module that opens a file, a process or a network', what=name)


@case('K1416', 'Author tests, as written: the counterexamples of the connecting columns — headings too close refused in the closed form, a margin mark or the next heading no longer hides a lost row, prose ending in « Flight Plan » kept, '
      'a full page read in time and an oversized cell refused before any label, a second heading in unsupported wording refused close to the table or far from it, a heading whose first line holds only the airport codes read, an orphan cell that opens on a condition or carries a glued note refused, prose naming an airport and its role kept, a second title refused at any physical distance without relying on « Flight Plan », a damaged label that reaches the plan column no longer hides a lost row, notes, folios and footnote numbers at the plan column kept (nothing registers the reader)', 'K', static=True, tags=('author-tests',),
      rule='SPEC § 5 octies, « Physical connecting-table boundary and cell guards »; the author’s unittest file is taken as it is; invented data only')
def ka_columns_edges(c):
    run(c, 'test_connecting_columns_edges.py', 8)
    run(c, 'test_connecting_columns_scope.py', 5)
    run(c, 'test_physical_scope_barriers.py', 5)


@case('K1417', 'Author tests, as written: the counterexamples of the mixed subsections — a new numbered title refused whatever its letters, a wrapped line beginning with a frequency, a distance, a time or a date kept as printed, '
      'a clause marker without its last stop refused as ambiguous, a malformed dotted marker refused, ambiguous new scopes refused while quantities, dates and a first list mark stay as printed, C1 controls and the Unicode line separators refused before the text is cut into lines, a number-led line refused by default whatever its number or case, the traffic terms, bare list marks, ranges, scales and duration compounds kept, decimals with a comma, units joined or in any case and ordinal dates kept, a title refused after a list mark or on the line that follows a bare marker, a title behind a dash, a bullet, a quotation mark, a bracket, an article or a word of another language refused, a marker with a comma or without its last stop refused, literal positions, heights and a Mach number kept, civil prose, sentences of a list and explicit ranges kept, a title in other quotation marks or behind a direction refused, the sentences of a list behind a bullet or a numeric, letter or Roman mark read whatever their subject (a modal and a verb after one capitalised word), the line limit of such a sentence held at 400 characters and one more refused (nothing registers the reader)', 'K', static=True, tags=('author-tests',),
      rule='SPEC § 5 octies, « Subsection headings and literal numeric prose »; the author’s unittest file is taken as it is; invented data only')
def ka_mixed_edges(c):
    run(c, 'test_mixed_section_edges.py', 5)
    run(c, 'test_mixed_scope_followup.py', 3)
    run(c, 'test_mixed_number_scopes.py', 4)
    run(c, 'test_mixed_literal_headings.py', 6)
    run(c, 'test_mixed_list_captions.py', 3)
    run(c, 'test_mixed_latest_refusals.py', 6)
    run(c, 'test_mixed_civil_ranges.py', 3)
    run(c, 'test_mixed_list_sentences.py', 3)


@case('K1418', 'Author tests, as written: the counterexamples of the textual connecting plans — a condition left open on a row refuses the page, a list mark cannot close a wrapped note, prose ending in « Flight Plan » stays context, '
      'a spaced « DCT » keeps the first point in the expression, every C1 control refused in a page and in the profile words, unsupported heading blocks refused before a row borrows the airport above, lists and wrapped word or year notes kept, a spaced « DCT » read without a label, the Unicode separators refused, an unsupported title that opens on an airport code or a role word refused at any distance, a one-label row that opens a condition refused, prose that mentions header words and list marks of several letters kept, a glued « DCT » read without a label (nothing registers the reader)', 'K', static=True, tags=('author-tests',),
      rule='SPEC § 5 octies, « Textual connecting-plan note and token boundaries »; the author’s unittest file is taken as it is; invented data only')
def ka_connecting_text_edges(c):
    run(c, 'test_connecting_text_edges.py', 7)
    run(c, 'test_connecting_text_scope.py', 7)
    run(c, 'test_connecting_scope_barriers.py', 8)


@case('K1419', 'Author tests, as written: the compact designated points of an ENR 4.4 — closed column headings, printed owner, wrapped coordinates and notes, explicit datum, contradicting positions dropped, each bound at its value and one beyond, a coordinate row with a damaged identifier refused, a declaration « Datum: » or « Geodetic Datum » other than WGS84 refused, capital words and « Datum » prose kept as source, an identifier of five capitals without readable coordinates kept in context and counted, such a count refused by the collection, « WGS 84 » read, a value other than WGS84 after « Datum » refused however it is spaced, a repeated title kept above the columns of a later page, the context of a point limited to the pages where it occurs, a whole coordinate outside a readable row refused whatever stands before it, except on a line that begins with « Note », « Remark » or « Example », a datum behind a reference word, « Reference datum » or « Coordinates (…) » refused unless WGS84, « BELOW » notes kept on their point and 900 points with 45 of them read, a datum referred elsewhere refused even with no system named, a bare « Datum: » read with the line below it, rows led by « AFTER » or « UNTIL » counted, a joined note of 16000 characters read and one character more refused, 900 points with 45 notes led by « AFTER » or « UNTIL » read under the output bound, a damaged or punctuated name beside coordinates in degrees with symbols refused raw and canonical, a datum after a comma or an equals sign other than WGS84 refused and WGS84 read as stated, the whole name with such coordinates counted and the notes led by « Note », « Remark », « Example » or « See note » kept (a key of the table of the readers, no profile names it)',
      'K', static=True, tags=('author-tests',), rule='SPEC § 5 octies, « Compact designator occurrences » and « Canonical compact point documents »; the author’s unittest file is taken as it is; invented data only')
def ka_compact_designators(c):
    run(c, 'test_compact_designators.py', 43)
    run(c, 'test_designator_scope.py', 9)
    run(c, 'test_point_row_accounting.py', 9)
    run(c, 'test_complete_coordinate_guards.py', 7)
    run(c, 'test_datum_reference_bounds.py', 6)
    run(c, 'test_designator_condition_capacity.py', 2)
    run(c, 'test_designator_symbol_coordinates.py', 6)


@case('K1420', 'Author tests, as written: the routes and the compact designated points read together — each block contiguous, evidence remapped to the collated pages, a contradiction drops the point and its legs, unqualified points refuse, each bound at its value and one beyond (a key of the table of the readers, no profile names it)',
      'K', static=True, tags=('author-tests',), rule='SPEC § 5 octies, « Indexed RNAV and point collections »; the author’s unittest file is taken as it is; invented data only')
def ka_indexed_points(c):
    run(c, 'test_indexed_point_sections.py', 28)


@case('K1421', 'Compact designated points of the author and their collection with the routes: the largest inputs are read or refused in a short time, the canonical reading never passes its output bound, thousands of altered invented pages give only readings and closed refusals, '
      'the two readers are keys of the closed table that no profile names, and the three modules import nothing that could open a file or a network', 'K', static=True, tags=('author-tests',),
      rule='the relay, 5 December 2026 (delivery of the author on the ENR points): « reprise ; bornes ; défauts sur texte inventé »; SPEC § 5 octies; invented data only')
def ka_points_bounds(c):
    import ast
    import copy
    import random
    import time
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from aip import compact_designator_cells as cells, readers, sources
    from aip.readers import compact_designators as points, indexed_point_sections as indexed
    from aip_fact_encoding import encoded
    from cases import aip_interleaved_fixtures as routes
    c.eq((cells.MAX_PAGES, cells.MAX_CHARS, cells.MAX_ROWS, cells.MAX_LINES, cells.MAX_NOTE_CHARS, cells.MAX_OUTPUT_CHARS), (200, 8000000, 10000, 30000, 16000, 8000000), 'the bounds as the contract writes them', what='bounds of the cells')
    c.eq((points.MAX_PAGES, points.MAX_OUTPUT_CHARS), (200, 16000000), 'the bounds as the contract writes them', what='bounds of the points')
    c.eq((indexed.MAX_PAGES, indexed.MAX_DOCUMENTS, indexed.MAX_DOCUMENT_CHARS, indexed.MAX_RETAINED_CHARS, indexed.MAX_CHARS, indexed.MAX_OUTPUT_CHARS, indexed.MAX_META_CHARS),
         (400, 120, 8000000, 24000000, 16000000, 16000000, 500000), 'the bounds as the contract writes them', what='bounds of the collections')
    profile = {'id': 'model', 'zone': 'xx', 'country': 'MODEL STATE', 'publisher': 'MODEL AIS', 'layout': {'bounds': [-90, 90, -180, 180], 'coordinateDatum': 'WGS84', 'datumReference': 'GEN 2.1 model point datum'}}

    def name(i):
        out = ''
        for _ in range(4):
            out = chr(65 + i % 26) + out
            i //= 26
        return 'Q' + out

    def page(body, number=1):
        title = ['ENR 4.4 NAME-CODE DESIGNATORS FOR SIGNIFICANT POINTS'] if number == 1 else []
        return '\n'.join(['AIP MODEL STATE', 'MODEL AIS', 'ENR 4.4-%d' % number] + title + ['REP COORD REF ATS RTE FRA Relevance RMK', '1 2 3 4 5'] + list(body) + ['07 MAY 31', 'AIRAC AMDT 4/31'])

    def read(module, texts, given=profile, **more):
        started = time.monotonic()
        try:
            why, out = '', module.read(texts, given, **more)
        except ValueError as e:      # a Refusal is a ValueError: its code is compared
            why, out = getattr(e, 'reason', type(e).__name__), None
        return why, out, time.monotonic() - started

    def rows(first, last):
        return [name(i) + ' 100000N 0200000E' for i in range(first, last)]
    for module, key in ((cells, 'rows'), (points, 'points')):
        why, out, spent = read(module, [page(rows(0, 5000)), page(rows(5000, 10000), 2)])
        c.eq((why, out and len(out[key]), spent < 15), ('', 10000, True), '10000 points on two pages are read in a short time', what='largest reading, ' + key)
    c.eq(read(cells, [page(rows(0, 5000)), page(rows(5000, 10001), 2)])[0], 'too-many-objects', 'one occurrence more is refused', what='10001 rows')
    long_notes = [page([x for i in range(12) for x in [name(n * 12 + i) + ' 100000N 0200000E'] + ['x' * 399] * 39], n + 1) for n in range(40)]
    for label, texts, expected in (('long notes', long_notes, 'too-many-objects'), ('line ends', ['\n' * 200000] * 40, 'too-many-objects'), ('201 pages', ['x'] * 201, 'too-many-pages'),
                                   ('one page of 200001', ['x' * 200001], 'too-many-pages'), ('lines that begin like a point', [page(['QAAAA ' + '1' * 390] * 400, n) for n in range(1, 51)], 'bad-values')):
        why, _, spent = read(cells, texts)
        c.eq((why, spent < 15), (expected, True), 'refused in the closed form, in a short time', what=label)
    texts = [page(rows(n * 40, n * 40 + 40), n + 1) for n in range(41)]
    why, out, spent = read(points, texts)
    c.eq((read(cells, texts)[0], why in ('', 'too-many-objects'), out is None or len(encoded(out)) <= 16000000, spent < 15), ('', True, True, True),
         'on 41 pages of 40 points the raw cells are read, and the canonical reading is refused or stays under its output bound', what='canonical output')

    rnd = random.Random(1421)
    tokens = ['QAAAA', 'QAAAB', '100000N', '0200000E', '230000.5S', '*ZZ', 'note', '1 2 3 4 5', 'ENR 4.4-1', '07 MAY 31', 'AMDT 4/31', 'Datum', 'WGS84', '©', '017/2031', 'MODEL', 'AIS', 'AIP', 'REP COORD REF ATS RTE FRA Relevance RMK', 'x', '-']
    strange = []
    started = time.monotonic()
    for _ in range(5000):
        lines = page(['QAAAA 100000N 0200000E']).split('\n')
        for _ in range(rnd.randrange(1, 6)):
            at, op = rnd.randrange(len(lines) + 1), rnd.random()
            new = ' '.join(rnd.choice(tokens) for _ in range(rnd.randrange(1, 4)))
            if op < .4:
                lines.insert(at, new)
            elif at < len(lines):
                if op < .7:
                    lines[at] = new
                else:
                    del lines[at]
        try:
            points.read(['\n'.join(lines)], profile)
        except ValueError as e:
            if not getattr(e, 'reason', ''):
                strange.append((type(e).__name__, lines))
        except Exception as e:
            strange.append((type(e).__name__, lines))
    c.eq((strange[:1], time.monotonic() - started < 30), ([], True), '5000 altered pages give a reading or a closed refusal', what='altered pages')

    collated = copy.deepcopy(routes.profile())
    collated['layout'].update(routeStyle='interleaved', coordinateDatum='WGS84', datumReference='GEN 2.1 model point datum')
    route = routes.page(date='07 MAY 31', amdt='4/31')
    index = '\n'.join(['AIP ' + collated['country'], collated['publisher'], 'ENR 4.4-1', 'ENR 4.4 NAME-CODE DESIGNATORS FOR SIGNIFICANT POINTS', 'REP COORD REF ATS RTE FRA Relevance RMK', '1 2 3 4 5',
                       'ABCDE 450000N 0100000E', 'FGHIJ 450100N 0100000E', '07 MAY 31', 'AIRAC AIP AMDT 4/31'])
    why, out, _ = read(indexed, [route, index], collated)
    c.eq((why, out and (len(out['points']), len(out['segments']))), ('', (2, 1)), 'one route page and one page of points are read together', what='collection')
    strange = []
    started = time.monotonic()
    for _ in range(1000):
        pages = [route, index]
        which = rnd.randrange(2)
        lines = pages[which].split('\n')
        for _ in range(rnd.randrange(1, 4)):
            at, op = rnd.randrange(len(lines)), rnd.random()
            if op < .3 and len(lines) > 1:
                del lines[at]
            elif op < .6:
                lines.insert(at, lines[rnd.randrange(len(lines))])
            elif lines[at]:
                letters = list(lines[at])
                letters[rnd.randrange(len(letters))] = rnd.choice('0123456789NSEW/@() -ZAQ.')
                lines[at] = ''.join(letters)
        pages[which] = '\n'.join(lines)
        try:
            indexed.read(pages, collated)
        except ValueError as e:
            if not getattr(e, 'reason', ''):
                strange.append((type(e).__name__, pages[which]))
        except Exception as e:
            strange.append((type(e).__name__, pages[which]))
    c.eq((strange[:1], time.monotonic() - started < 30), ([], True), '1000 altered collections give a reading or a closed refusal', what='altered collections')
    bad_profiles = (None, {}, {'layout': {}}, {'layout': {'routeStyle': []}}, {k: v for k, v in collated.items() if k != 'country'})
    c.eq([read(indexed, [route, index], p)[0] for p in bad_profiles], ['bad-values'] * 5, 'a profile of the wrong shape is refused', what='profiles of the collection')
    bad_points = (None, {}, {**profile, 'layout': []}, {**profile, 'layout': {**profile['layout'], 'bounds': [0, 10 ** 400, 0, 1]}}, {**profile, 'layout': {**profile['layout'], 'coordinateDatum': {}}})
    c.eq([read(points, [page(rows(0, 1))], p)[0] for p in bad_points], ['bad-values'] * 5, 'a profile of the wrong shape is refused', what='profiles of the points')
    natives = ('x', ['x'], [{'page': 1, 'width': 100, 'height': 100, 'words': 'x', 'rules': []}], [{'page': [], 'width': 100, 'height': 100, 'words': [], 'rules': []}])
    c.eq([read(indexed, [route, index], collated, native=n)[0] for n in natives], ['bad-values'] * 4, 'native pages of the wrong shape are refused', what='native pages')

    c.eq([(readers.TABLE.get(k), [i for i, p in sources.load().items() if p['reader'] == k]) for k in ('compact_designators', 'indexed_point_sections')],
         [(('aip.readers.compact_designators', 'v1'), []), (('aip.readers.indexed_point_sections', 'v1'), [])], 'a key of the closed table, and no source names it', what='not branched')
    allowed = {'compact_designator_cells.py': {'re', 'unicodedata', 'aip', 'aip.common', 'aip.readers.interleaved_rnav', 'aip_fact_budget', 'aip_fact_encoding'},
               'readers/compact_designators.py': {'re', 'aip', 'aip.common', 'aip.point_amendments', 'aip_fact_budget'},
              'point_amendments.py': {'re', 'aip.common', 'aip.native_columns', 'aip_fact_budget'},      # the amendments of the points of the Romanian reader: no IO, no base, no date (its header, checked here)
               'readers/indexed_point_sections.py': {'copy', 'aip', 'aip.common', 'aip.readers', 'aip.readers.rnav_point_sections', 'aip.reading_json', 'aip_fact_encoding'}}
    for rel, expected in allowed.items():
        found, calls = set(), set()
        for node in ast.walk(ast.parse((ROOT / 'tools' / 'aip' / rel).read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                found |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                found.add(node.module)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                calls.add(node.func.id)
        c.eq((sorted(found - expected), sorted(calls & {'open', 'eval', 'exec', 'compile', '__import__', 'input'})), ([], []), 'nothing beyond the pure helpers: no module that opens a file, a process or a network', what=rel)


@case('K1465', 'Author tests, as written: a collection assembled through the guarded PDF perimeter — a reserve original checked by its digest syntax, its place in the reserve (no link, no path outside), its size bound (exactly the bound and one more), the PDF magic and its full hash, then lent as one owned staged copy under local/upload that pdf_guard accepts, the original kept in the reserve and the copy removed after success and after a failure, a changed original never staged, the reserve path itself still refused by the guard; invented bytes only', 'K', static=True,
      tags=('author-tests',), rule='SPEC § 5, « A COLLECTION » (the guarded perimeter of the assembler); the author’s unittest file is taken as it is; invented data only')
def ka_collection_staging(c):
    run(c, 'test_collection_staging.py', 6)
