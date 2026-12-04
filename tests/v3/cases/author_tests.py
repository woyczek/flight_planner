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
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case

AUTHOR_PAGES = ROOT / 'tests' / 'fixtures' / 'procedure_authors'


def run(c, name, at_least):
    r = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', name], cwd=str(ROOT), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=120)
    ran = re.search(r'^Ran (\d+) tests?', r.stderr, re.M)
    c.ge(int(ran[1]) if ran else 0, at_least, 'the tests of the file run', what=name)
    c.ok(r.returncode == 0, r.stderr[-1500:], 'OK', 'the file is green as its author wrote it', what=name)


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
