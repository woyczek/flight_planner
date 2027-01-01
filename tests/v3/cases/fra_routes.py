"""Area K - the FRA scan, check and compute tools of the workstation (`tools/fra_routes.py`; taken from the user's own commits of 1 December 2026, SOG-0770).

A tool run BY HAND (`python tools/fra_routes.py scan|check|compute …`), never by the launcher; the existing route engine remains the judge. The cases are the user's offline witnesses, kept as they were written (the same invented data and the same expected values), only moved from `tests/test_fra_routes.py` to the frame of the suite: every point, area and route is INVENTED (`ABCDE`, `TEST FRA`, `LFZZ`, `EGZZ`).

Rules covered
  * K1003 the scan tells the cycles apart (none, one, two books) and reports the cells it does not read (remarks, windows); K1004 a coordinate or a vertical band that is not one is not readable; K1005 a successful execution is not a conformance; K1006 the rows used by a FRA leg are checked beyond the display cap of the findings; K1007 `compute` checks again the exact written route and keeps the worse verdict; K1008 a route with no FRA leg and a request with no date are never a success; K1009 the book and its report are bounded and an existing report is never replaced.
  * K1010 the tool is NEVER started by the launcher: no module of the launcher, of its verbs or of the page names it.
"""
import copy
import gzip
import json
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import fra_routes
    return fra_routes


def row(number=2):
    return {'row': number, 'v': ['', '', 'ABCDE', 'N450000', 'E0100000', 'TEST FRA', 'EX', '-', '', '', 'ALL', 'FL195 / FL660', 'H24', '', '']}


def primary(verdict='conform', **changes):
    return dict(ok=True, verdict=verdict, route='ABCDE DCT FGHIJ', legs=[{'kind': 'FRA'}], **changes)


@case('K1003', 'FRA tools (1): the scan distinguishes the cycles (a missing cycle, two books of the same period) and reports the cells it does not read — a remark and a time window — without counting them as readable rows',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 534d776ed, 1 Dec 2026): `test_scan_distinguishes_cycles_and_reports_unread_cells`, invented data')
def k903(c):
    F = _tools()
    rows = [row(), row(3), row(4)]
    rows[1]['v'][14] = 'Only when sector active'
    rows[2]['v'][12] = '25:00-26:00'
    book = {'start': '2026-11-26', 'rows': rows}
    scan = F.scan([book], datetime(2026, 12, 1))
    c.eq((scan['counts']['remarks-unread'], scan['counts']['time-unread'], scan['areas'][0]['readable_rows']), (1, 1, 1), 'the unread remark and the unread window are counted, one row only is readable', what='unread cells')
    c.eq((F.scan([book], datetime(2026, 12, 24))['status'], F.scan([book, book], datetime(2026, 12, 1))['status']), ('missing-cycle', 'ambiguous-cycle'), 'no book in the period: missing cycle; two: ambiguous cycle', what='cycles')


@case('K1004', 'FRA tools (2): a coordinate with minutes out of range, a reversed vertical band, a row of the wrong shape or with no cells are not readable',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 534d776ed): `test_invalid_coordinates_and_reversed_bands_are_not_readable`, invented data')
def k904(c):
    F = _tools()
    bad = row()
    bad['v'][3] = 'N456100'
    bad['v'][11] = 'FL660 / FL195'
    c.eq((F.row_problems(bad), F.coordinate_ok('N900001', True), F.coordinate_ok('W1800000', False), F.row_problems({'row': 2, 'v': []})), (['coordinates', 'vertical-band'], False, True, ['cells-shape']),
         'minutes out of range and a reversed band are named; 90 degrees and one second is not a latitude; 180 degrees exactly is a longitude; a row with no cells is of the wrong shape', what='row problems')
    scanned = F.scan([{'start': '2026-11-26', 'rows': [{'row': []}]}], datetime(2026, 12, 1))
    c.eq(scanned['counts']['row-shape'], 1, 'a row that is not a row is counted', what='row shape')


@case('K1005', 'FRA tools (3): the success of the execution is not a conformance — a violation, a data gap, a truncated control and a result with no route are told apart',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 534d776ed): `test_execution_success_is_not_conformance`, invented data')
def k905(c):
    F = _tools()
    c.eq([F.judgement(primary('violates')), F.judgement(primary(data_gaps=['missing'])), F.judgement(primary(truncated=['issues'])), F.judgement({'ok': True}), F.judgement(primary())],
         ['violates', 'unverifiable', 'unverifiable', 'no-route', 'locally-conform'], 'violates, unverifiable (a gap, a truncated control), no route, and only a complete conform answer is locally conform', what='judgement')


@case('K1006', 'FRA tools (4): every row that a FRA leg used is checked, beyond the cap of the findings displayed, and a row that is missing is named',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 534d776ed): `test_used_source_rows_are_checked_beyond_display_cap`, invented data')
def k906(c):
    F = _tools()
    rows = [row(n) for n in range(2, 205)]
    for r in rows:
        r['v'][14] = 'Unread condition'
    book = {'start': '2026-11-26', 'rows': rows}
    checked = {'legs': [{'kind': 'FRA', 'fra_rows': [203, 204]}]}
    found = F.used_source_findings([book], datetime(2026, 12, 1), checked)
    c.eq([f['row'] for f in found], [203, 204], 'the rows used (203 and 204, past the 200 findings displayed) are checked', what='used rows')
    checked['legs'][0]['fra_rows'] = [203, 999]
    c.eq(F.used_source_findings([book], datetime(2026, 12, 1), checked)[1]['codes'], ['missing-row'], 'a row that the book does not have is named', what='missing row')


@case('K1007', 'FRA tools (5): `compute` submits the EXACT written route again (mode validate) and the worse verdict wins; the request given is not changed; nothing is IFPS validated',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 534d776ed): `test_compute_rechecks_exact_written_route_and_keeps_worse_verdict`, invented data')
def k907(c):
    F = _tools()
    calls = []

    def solve(request, *_):
        calls.append(copy.deepcopy(request))
        return {'primary': primary('conform' if len(calls) == 1 else 'violates')}
    request = {'dep': 'LFZZ', 'arr': 'EGZZ', 'fl': 350, 'date': '2026-12-01T10:00:00Z'}
    result = F.run_route(request, 'data', 'rad', 'fra', calculate=True, solver=solve)
    c.eq(([r['mode'] for r in calls], calls[1]['route'], result['verdict'], result['written_route_rechecked'], result['ifps_validated'], 'mode' in request),
         (['calculate', 'validate'], 'ABCDE DCT FGHIJ', 'violates', True, False, False), 'the second call is a validation of the written route, the worse verdict (violates) wins, IFPS validation is never claimed, the caller\'s request is untouched', what='recheck')


@case('K1008', 'FRA tools (6): a route with no FRA leg is never a successful FRA calculation, and a request with no date is refused',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 534d776ed): `test_no_fra_and_no_route_are_never_success`, invented data')
def k908(c):
    F = _tools()
    request = {'dep': 'LFZZ', 'arr': 'EGZZ', 'fl': 350, 'date': '2026-12-01', 'route': 'ABCDE DCT FGHIJ'}
    answer = primary()
    answer['legs'] = [{'kind': 'AIRWAY'}]
    result = F.run_route(request, '.', 'rad', 'fra', calculate=False, solver=lambda *_: {'primary': answer})
    del request['date']
    try:
        F.run_route(request, '.', 'rad', 'fra', calculate=False)
        refused = False
    except ValueError:
        refused = True
    c.eq((result['verdict'], refused), ('no-fra-route', True), 'no FRA leg: no-fra-route; no date: ValueError', what='never success')


@case('K1009', 'FRA tools (7): the book is bounded (compressed and expanded), a report is written once and an existing report is NEVER replaced',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit 534d776ed): `test_bounded_book_and_output_preservation`, invented data')
def k909(c):
    F = _tools()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        root = Path(folder)
        (root / 'route').mkdir()
        book = root / 'route/fra.json.gz'
        with gzip.open(book, 'wt', encoding='utf-8') as stream:
            json.dump([{'start': '2026-11-26', 'rows': [row()]}], stream)
        loaded, digest = F.load_books(book)
        c.eq((len(loaded), len(digest)), (1, 64), 'one book read, its digest is a SHA-256', what='load')
        out = root / 'report.json'
        args = ['scan', '--data', str(root), '--date', '2026-12-01', '--out', str(out)]
        first_code = F.main(args)
        first = out.read_bytes()
        try:
            F.main(args)
            second = None
        except SystemExit as stop:
            second = stop.code
        c.eq((first_code, second, out.read_bytes() == first), (0, 1, True), 'the first scan writes its report, the second is refused (exit 1) and the report stays as it was', what='report kept')
        original = F.MAX_BOOK_BYTES
        try:
            F.MAX_BOOK_BYTES = 10
            try:
                F.load_books(book)
                why = None
            except ValueError as e:
                why = str(e)
        finally:
            F.MAX_BOOK_BYTES = original
        c.eq(bool(why and re.search('expanded', why)), True, 'a book that expands above the bound is refused', what='bound')


@case('K1010', 'FRA tools (8): `tools/fra_routes.py` is a tool run BY HAND — no module of the launcher, of its verbs (`tools/regen/`), of the page or of the other tools names it, and it is no verb of the launcher',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the relay, 1 Dec 2026): « tools/fra_routes.py lit un dossier de données ; c\'est un outil lancé à la main, JAMAIS par le lanceur : un cas statique le prouve, comme K769 »')
def k910(c):
    tools = ROOT / 'tools'
    named = []
    for path in sorted(tools.rglob('*.py')):
        if path.name == 'fra_routes.py' or '__pycache__' in path.parts or 'report-vfr' in path.parts:
            continue
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if re.search(r'\bfra_routes\b', text):
            named.append(str(path.relative_to(ROOT)).replace(chr(92), '/'))
    pages = [str(p.relative_to(ROOT)).replace(chr(92), '/') for folder in ('frame', 'modules', 'shared', 'apps') for p in (ROOT / folder).rglob('*.js') if p.name != 'docs_bundle.js' and 'fra_routes' in p.read_text(encoding='utf-8', errors='replace')]
    _tools()
    import regen_jobs
    failed = [] if regen_jobs.REGISTRY else regen_jobs.load_verbs()
    verbs = sorted(f'{a}/{b}' for a, b in regen_jobs.REGISTRY if 'fra_routes' in f'{a}{b}')
    c.eq((named, pages, verbs, failed), ([], [], [], []), 'no tool, no verb and no page names `fra_routes`: the launcher never starts it (a tool of the workstation, started by hand)', what='by hand only')


@case('K3740', "FRA points, a time window written twice (winter, then summer in brackets: « 22:30 - 04:00 (21:30 - 03:00) ») is judged by the season of the instant: the summer window in summer, the winter window in winter, closed within 24 hours of a clock change (the two windows then disagree and the season is not decided); a single window and H24 are judged as before. Red before: the line is closed at EVERY hour.",
      'K', tags=('fra', 'route-engine'), static=True,
      rule="the relay, 1 Jan 2027 (a false verdict today: « un verdict faux aujourd'hui, donc une vraie correction »; the winter/summer windows of the published FRA books, judged by `rad_flight.window_active`, the evaluator the RAD already uses). Invented instants. The same rule is written in the Rust core (`fra.rs`) in the same commit as the Python: its parity case comes with that commit.")
def k3740(c):
    import datetime as dt
    _tools()
    from route_engine import clock as route_clock, fra
    line = '22:30 - 04:00 (21:30 - 03:00)'
    at = lambda y, mo, d, h, mi=0: dt.datetime(y, mo, d, h, mi)  # noqa: E731
    got = [fra.time_ok(line, t) for t in (at(2026, 7, 1, 22), at(2026, 7, 1, 3, 30), at(2026, 12, 1, 22), at(2026, 12, 1, 23), at(2026, 12, 1, 3, 30), at(2026, 7, 2, 2, 59), at(2026, 7, 2, 3))]
    c.eq(got, [True, False, False, True, True, True, False],
         'in summer the window in brackets decides (22:00 open, 03:30 closed: the winter window would say open; 02:59 open, 03:00 closed, the end excluded), in winter the first window (22:00 closed, 23:00 open, 03:30 open)', what='season')
    c.eq([fra.time_ok(line, t) for t in (at(2026, 10, 25, 3), at(2026, 3, 29, 3), at(2026, 10, 24, 23), at(2026, 3, 30, 0))], [False, False, True, True],
         'within 24 hours of a clock change (the last Sunday of March and of October, 01:00 UTC): where the two windows DISAGREE (03:00: the winter one is open, the summer one closed) the season is not decided and the line is closed, never open; where they AGREE (23:00 and 00:00 are inside both) the verdict holds', what='clock change')
    c.eq([fra.time_ok('H24', at(2026, 7, 1, 22)), fra.time_ok('10:00 - 12:00', at(2026, 7, 1, 11)), fra.time_ok('10:00 - 12:00', at(2026, 7, 1, 12)), fra.time_ok('garbage (21:30 - 03:00', at(2026, 7, 1, 22))],
         [True, True, False, False], 'H24 and a single window are judged as before; a text that is not read is closed', what='unchanged')
    with route_clock.record() as h:
        opened = fra.time_ok(line, at(2026, 7, 1, 22))
    c.eq((opened, h.slack, h.unknown), (True, dt.timedelta(minutes=30), None),
         'the verdict keeps until the nearest border of the two windows (the winter window opens 30 minutes later): a slack of 30 minutes, and the answer stays KNOWN (no unknown horizon)', what='slack')
