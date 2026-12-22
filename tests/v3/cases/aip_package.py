"""Area K - the family PACKAGE of the ENR readers (SOG-0741 step 0b, contract `v1-package`, frame/aerodb/SPEC.md § 5 octies): the common part that reads a national AIP package (`tools/aip/package.py`: bounded, nothing extracted, only the members that the profile names) and the MODEL reader of the family (`tools/aip/readers/model_package.py`).

This is the file of the cases of a FAMILY: the cases of a family go in their own file `tests/v3/cases/aip_<family>.py`, never in `aerodb.py` (the contract; the file is named in `CASE_FILES` of tests/v3/lib.py, the only line outside new files besides the one of the closed table of the readers). Invented packages only: no page, no name, no number of a user's file.

Rules covered
  * K742 the archive is read bounded and nothing is extracted: only the members of the profile are read, found under ONE root, an unlisted member (and a name that climbs) is never read nor written, a package that is not an archive, that holds a member twice, a member too large or a total too large is refused with a reason of the closed list.
  * K764 the local inventory of the loose chart PDFs (SOG-0746, lot E): no network, nothing interpreted, the manifest says what it does not establish, the bounds, the link.
  * K743 the model reader of the family, through `common.convert_package`: the edition, the points and the legs from the tables, the State printed on the cover, the refusals, the roles that the profile does not name, the page readers bounded.
"""
import json
import os
import sys
import tempfile
import zipfile

from lib import ROOT, case

MEMBERS = {'cover': 'eAIP/XX-GEN 0.1-en-GB.html', 'points': 'eAIP/XX-ENR 4.4-en-GB.html', 'routes': ['eAIP/XX-ENR 3.1-en-GB.html', 'eAIP/XX-ENR 3.3-en-GB.html']}
PROFILE = {'id': 'xxpkg', 'zone': 'xx', 'kind': 'enr', 'publisher': 'Model AIS', 'country': 'Xland', 'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal', 'intake': ['deposit-package'],
           'file': 'xxpkg_xx_enr_{effective}_{deposit}.geojson', 'reader': 'model_package', 'layout': {'bounds': [40, 50, 0, 20]}, 'members': MEMBERS, 'cases': ['K742', 'K743']}
COVER = '<html><body><p>MODEL AIS AIP XLAND</p><p>AMDT 05/26 EFFECTIVE 12 NOV 26</p></body></html>'
POINTS = '<table><tr><th>Name</th><th>Latitude</th><th>Longitude</th></tr><tr><td>ABCDE</td><td>450000N</td><td>0100000E</td></tr><tr><td>FGHIJ</td><td>450100N</td><td>0100000E</td></tr><tr><td>KLMNO</td><td>450200N</td><td>0100000E</td></tr></table>'
ROUTES1 = '<table><tr><td>Z1</td><td>ABCDE</td><td>FGHIJ</td><td>1.0</td><td>FL100</td><td>FL200</td></tr></table>'
ROUTES3 = '<table><tr><td>Z1</td><td>FGHIJ</td><td>KLMNO</td><td>1.0</td><td>FL100</td><td>FL200</td></tr><tr><td>Z2</td><td>ABCDE</td><td>KLMNO</td><td>9.0</td><td>FL100</td><td>FL200</td></tr></table>'


def _zip(path, files, extra=()):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
        for name, text in extra:
            z.writestr(name, text)


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def _good(root=''):
    return {root + 'eAIP/XX-GEN 0.1-en-GB.html': COVER, root + 'eAIP/XX-ENR 4.4-en-GB.html': POINTS, root + 'eAIP/XX-ENR 3.1-en-GB.html': ROUTES1, root + 'eAIP/XX-ENR 3.3-en-GB.html': ROUTES3}


@case('K742', 'Source profiles, SOG-0741 step 0b, family PACKAGE (1): the archive is read bounded and NOTHING is extracted — only the members that the profile names are read (found under ONE root of the archive), an unlisted member and a name that climbs are never read nor written, and an archive that is not one, a member twice, a member too large or a total too large is refused with a reason of the closed list',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0741 0b (the ergonomist, 30 Nov 2026, contract v1.1): « la partie commune lit l\'archive : bornée, aucun chemin extrait, aucun membre hors de `members` » — written once (tools/aip/package.py), with aip_package.py of the user\'s tool as the specification; the reader of the family is given TEXTS by role, never a file or a name of the archive')
def k742(c):
    _tools()
    from aip import common, package
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        def make(name, files, extra=()):
            path = os.path.join(td, name)
            _zip(path, files, extra)
            return path

        def reason(path, profile=PROFILE):
            try:
                package.read_members(path, profile)
                return 'accepted'
            except common.Refusal as e:
                return e.reason
        before = set(os.listdir(td))
        good = make('good.zip', _good(), extra=[('eAIP/unlisted.html', 'x' * 100000), ('../evil.txt', 'no'), ('/abs.txt', 'no')])
        asked = []
        real = package.Package.body        # every member is read through `body` (the bytes; `text` decodes them): the one door to spy on

        def spy(self, name, limit=None):
            asked.append(name)
            return real(self, name, limit)
        package.Package.body = spy
        try:
            got = package.read_members(good, PROFILE)
        finally:
            package.Package.body = real
        c.eq((sorted(got), got['cover'] == COVER, got['points'] == POINTS, got['routes'] == [ROUTES1, ROUTES3], sorted(asked)),
             (['cover', 'points', 'routes'], True, True, True, sorted(['eAIP/XX-GEN 0.1-en-GB.html', 'eAIP/XX-ENR 4.4-en-GB.html', 'eAIP/XX-ENR 3.1-en-GB.html', 'eAIP/XX-ENR 3.3-en-GB.html'])),
             'the members of the profile are read, by role (a list for a role that names several), and ONLY them: the member that no role names, the name that climbs and the absolute name are never read', what='members')
        c.eq(set(os.listdir(td)) - before, {'good.zip'}, 'nothing is extracted: the folder holds the archive and nothing else after the reading (no file, no folder, outside the archive neither)', what='nothing written')
        c.eq(reason(make('glued.zip', {k.replace('eAIP/', 'evileAIP/'): v for k, v in _good().items()})), 'not-enr', 'a prefix that is not a folder (« evileAIP/ » glued to the names) is not a root', what='glued prefix')
        c.eq(reason(make('rooted.zip', _good('release-2026-11/'))), 'accepted', 'the members may sit under one root folder of the archive (the folder of the edition): it is found, not named by the profile', what='one root')
        two = {**_good('a/'), **_good('b/')}
        c.eq((reason(make('two.zip', two)), reason(make('none.zip', {'eAIP/other.html': 'x'})), reason(make('partial.zip', {k: v for k, v in _good().items() if 'ENR 3.3' not in k}))), ('not-enr', 'not-enr', 'not-enr'),
             'two roots that hold the members, none, or a member missing: refused (not-enr), the package is not the one of the profile', what='roots')
        bad = os.path.join(td, 'bad.zip')
        with open(bad, 'wb') as f:
            f.write(b'not an archive at all')
        dup = os.path.join(td, 'dup.zip')
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with zipfile.ZipFile(dup, 'w') as z:
                z.writestr('eAIP/XX-GEN 0.1-en-GB.html', COVER)
                z.writestr('eAIP/XX-GEN 0.1-en-GB.html', COVER)
        c.eq((reason(bad), reason(dup)), ('not-enr', 'not-enr'), 'a file that is not an archive, an archive with a member twice: refused (not-enr)', what='not an archive')
        keep = (package.MAX_MEMBER, package.MAX_TOTAL)
        try:
            package.MAX_MEMBER = 1000
            big = reason(make('big.zip', {**_good(), 'eAIP/XX-ENR 4.4-en-GB.html': POINTS + ' ' * 2000}))
            package.MAX_MEMBER, package.MAX_TOTAL = keep[0], 300
            total = reason(good)
        finally:
            package.MAX_MEMBER, package.MAX_TOTAL = keep
        c.eq((big, total), ('too-many-pages', 'too-many-pages'), 'a member above the limit, and the members above the limit together: refused (too-many-pages), before the rest is read', what='limits')
        notext = make('binary.zip', {**_good()})
        with zipfile.ZipFile(notext, 'a') as z:
            pass
        raw = os.path.join(td, 'raw.zip')
        with zipfile.ZipFile(raw, 'w') as z:
            for k, v in _good().items():
                z.writestr(k, v if 'ENR 3.1' not in k else bytes([255, 254, 0, 98, 97, 100]))
        c.eq(reason(raw), 'bad-values', 'a member that is not UTF-8 text: refused (bad-values)', what='not text')
        c.eq((reason(good, {**PROFILE, 'members': {}}), reason(good, {**PROFILE, 'members': {'cover': 'eAIP/absent.html'}})), ('not-enr', 'not-enr'), 'a profile that names no member, or a member that the package does not hold: refused', what='profile members')
    c.ok(package.MAX_BYTES <= 1536 * 1024 * 1024 and package.MAX_MEMBERS <= 200000 and package.MAX_MEMBER <= 8 * 1024 * 1024 and package.MAX_TOTAL <= 64 * 1024 * 1024, str((package.MAX_BYTES, package.MAX_MEMBERS, package.MAX_MEMBER, package.MAX_TOTAL)), 'the bounds of the common part: 1.5 GB of archive, 200 000 members, 8 MB a member, 64 MB all together')


@case('K743', 'Source profiles, SOG-0741 step 0b, family PACKAGE (2): the MODEL reader of the family through `common.convert_package` — the edition and the State from the cover, the points and the legs from the tables (a leg only with its two points and a printed distance that agrees), the refusals of the closed list, a role that the profile does not name, and page readers that never run a pattern on a page (a table of 100 000 rows, a page of 8 MB of tags, are read in bounded time)',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0741 0b (contract v1.1): the reader of the family package is given the texts of the members BY ROLE and exposes identify(members, profile) and read(members, profile) (FAMILY, MAX_MEMBER_CHARS); the common part gives the dates, the bounds, the GeoJSON, the refusals; this is the MODEL case of the family: invented package, one case for ownership, one for the legs, one for the bounds and the refusals')
def k743(c):
    import datetime
    import time
    _tools()
    from aip import common, package, readers, schema, sets
    sch = json.loads((ROOT / 'frame' / 'aerodb' / 'sources' / 'schema.json').read_text(encoding='utf-8'))
    c.eq(schema.errors(PROFILE, sch), [], 'the profile of the invented package is valid against the schema (a deposit-package, members by role, a layout with bounds)', what='profile')
    r = readers.load('model_package')
    rule = sets.Rule(PROFILE)
    members = {'cover': COVER, 'points': POINTS, 'routes': [ROUTES1, ROUTES3]}
    deposit = datetime.date(2026, 11, 20)
    g, n_points, n_legs, info, (eff, dep) = common.convert_package(r, PROFILE, rule, members, deposit)
    legs = [f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway']
    c.eq((n_points, n_legs, sorted((x['route'], x['a'], x['b'], x['nm'], x['lower'], x['upper']) for x in legs), str(eff), str(dep), rule.file_name(effective=eff, deposit=dep), info['latest']),
         (3, 2, [('Z1', 'ABCDE', 'FGHIJ', 1.0, 10000, 20000), ('Z1', 'FGHIJ', 'KLMNO', 1.0, 10000, 20000)], '2026-11-12', '2026-11-20', 'xxpkg_xx_enr_20261112_20261120.geojson', {'date': '2026-11-12', 'amdt': '05/2026'}),
         'three points and two legs from the tables of three members; the leg of 9.0 NM that the geodesic distance (1.0 NM) disagrees with is dropped, never kept; the dates and the name come from the profile and the cover', what='convert')

    def refused(m=members, profile=PROFILE, when=deposit):
        try:
            common.convert_package(r, profile, rule, m, when)
            return 'accepted'
        except common.Refusal as e:
            return e.reason
    c.eq({'other State': refused({**members, 'cover': COVER.replace('XLAND', 'YLAND')}), 'no date': refused({**members, 'cover': COVER.replace('AMDT 05/26 EFFECTIVE 12 NOV 26', 'AMDT')}), 'no cover': refused({k: v for k, v in members.items() if k != 'cover'}),
          'a role of nobody': refused({**members, 'secret': 'x'}), 'no member': refused({}), 'no leg': refused({**members, 'routes': []}), 'outside the window': refused({**members, 'points': POINTS.replace('450', '350')}), 'future date': refused(members, when=datetime.date(2026, 8, 1))},
         {'other State': 'not-enr', 'no date': 'no-amendment', 'no cover': 'not-enr', 'a role of nobody': 'not-enr', 'no member': 'not-enr', 'no leg': 'no-routes', 'outside the window': 'no-routes', 'future date': 'no-amendment'},
         'the State printed on the cover, the date, the cover itself, a role that the profile does not name, no member, no leg, points outside the window of the layout, a date too far after the deposit: each refused with its reason of the closed list', what='refusals')
    c.ok(refused({**members, 'points': 'x' * (r.MAX_MEMBER_CHARS * 20)}) == 'too-many-pages', 'sizes', 'members that are too large together are refused (too-many-pages) before anything is read')
    rows = '<table>' + '<tr><td>Z1</td><td>ABCDE</td><td>FGHIJ</td><td>1.0</td><td>FL100</td><td>FL200</td></tr>' * 150000 + '</table>'
    tags = '<p>' * 2000000 + 'x'
    # the limit is on the CPU time of this process (time.process_time), not on the wall clock: a machine that runs other sessions at the same time
    # stretches the wall clock of a bounded reader (10.9 s once, 11 to 22 s under a heavy load), not its CPU time (6.5 s idle, 8.7 s under load);
    # 30 s of CPU keeps a margin of four, and a pattern that runs away on the page is counted in minutes; both times are written in the message
    started, wall0 = time.process_time(), time.monotonic()
    many, text = package.rows_of(rows), package.text_of(tags)
    took, wall = time.process_time() - started, time.monotonic() - wall0
    c.ok(len(many) <= package.MAX_ROWS and took < 30 and len(text) <= package.MAX_MEMBER * 2, f'{len(many)} rows, {took:.1f} s CPU, {wall:.1f} s wall', 'a table of 150 000 rows is read for at most 100 000, a page of 2 000 000 tags in a few seconds: the page readers are the standard parser, bounded, no pattern runs on a page')
    c.eq(package.rows_of('<table><tr><td>A<script>evil()</script></td><td><!-- hidden -->B</td></tr></table>'), [['A', 'B']], 'script, style and comments are never a cell', what='no script')


@case('K764', 'SOG-0746 lot E (the tools of the workstation, 1): `tools/aip_local_inventory.py` lists and hashes the loose chart PDFs kept under `data/local` — by the aerodrome code that their NAME carries, for the authorities asked — WITHOUT network, without interpreting anything (`read: false`, `fullAip: false`, `sourceOwnershipVerified: false`), skipping and saying what is a link, too large, outside `local/` or not a PDF, and refusing an authority or a list outside the bounds',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0746 (the backlog, lot E; K714 of the user\'s tool): « inventaire local des cartes retenues, sans réseau » — invented tree of invented files (a PDF header and a few bytes); the manifest is written whole or not at all, a link is never written through')
def k764(c):
    import io
    import contextlib
    import socket
    from pathlib import Path
    from unittest.mock import patch
    _tools()
    import aip_local_inventory as INV
    with tempfile.TemporaryDirectory() as td:
        data = Path(td)
        local = data / 'local'
        for rel, body in (('upload/EGLL_chart_1.pdf', b'%PDF-1.4 invented one'), ('other/copy of EGLL.pdf', b'%PDF-1.4 invented one'), ('upload/EGKK-chart.pdf', b'%PDF-1.4 invented two'), ('upload/EIDW_sid.pdf', b'not a pdf at all'),
                          ('upload/LFPG_chart.pdf', b'%PDF-1.4 other authority'), ('upload/notes.txt', b'EGLL'), ('upload/XEGLLX.pdf', b'%PDF-1.4 letters around the code')):
            (local / rel).parent.mkdir(parents=True, exist_ok=True)
            (local / rel).write_bytes(body)
        (data / 'outside.pdf').write_bytes(b'%PDF-1.4 EGLL outside')
        with patch.object(socket, 'socket', side_effect=AssertionError('no network')):
            report = INV.scan(data, ('EG', 'EI'), ('EGLL', 'EGSS'))
        c.eq(({k: v for k, v in report['airports'].items()}, report['missingRequired'], [(x['file'], x['airportClaim']) for x in report['files']], report['skipped']),
             ({'EGKK': {'copies': 1, 'distinctOriginals': 1}, 'EGLL': {'copies': 2, 'distinctOriginals': 1}}, ['EGSS'],
              [('local/other/copy of EGLL.pdf', 'EGLL'), ('local/upload/EGKK-chart.pdf', 'EGKK'), ('local/upload/EGLL_chart_1.pdf', 'EGLL')], [{'file': 'local/upload/EIDW_sid.pdf', 'reason': 'not-pdf'}]),
             'the aerodrome of each file comes from its name alone; two copies of the same bytes are two copies of ONE original; letters around the code, another authority, a file outside `local/` and a file that is not a PDF are not claims; what is not a PDF is said', what='scan')
        c.eq((report['read'], report['fullAip'], report['sourceOwnershipVerified'], len(report['files'][0]['sha256'])), (False, False, False, 64), 'the manifest says what it does NOT establish: nothing was read as a PDF, it is not a full AIP, the owner is not verified', what='says')
        with patch.object(INV, 'MAX_PDF_BYTES', 10):
            small = INV.scan(data, ('EG',))
        c.eq((len(small['files']), sorted(x['reason'] for x in small['skipped'])), (0, ['path-or-size'] * 3), 'a file over the bound is skipped and said, never hashed', what='size')
        bad = []
        for authorities, required in ((('E',), ()), (('EG', 'eg'), ()), (tuple('A%s' % chr(65 + i) for i in range(13)), ()), (('EG',), ('LFPG',)), (('EG',), tuple('EG%s%s' % (chr(65 + i // 26), chr(65 + i % 26)) for i in range(41)))):
            try:
                INV.scan(data, authorities, required)
                bad.append((authorities, required))
            except ValueError:
                pass
        c.eq(bad, [], 'an authority that is not two capitals, more than twelve, an airport of another authority, more than forty airports: refused', what='bounds')
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), patch.object(socket, 'socket', side_effect=AssertionError('no network')):
            code = INV.main(['--data', str(data), '--authorities', 'EG', 'EI', '--required', 'EGLL'])
        manifest = data / 'local' / 'aip_inventory' / 'EG-EI.json'
        said = json.loads(out.getvalue())
        c.eq((code, said['ok'], said['read'], said['fullAip'], json.loads(manifest.read_text(encoding='utf-8'))['airports'], [p.name for p in manifest.parent.iterdir()]), (0, True, False, False, {'EGKK': {'copies': 1, 'distinctOriginals': 1}, 'EGLL': {'copies': 2, 'distinctOriginals': 1}}, ['EG-EI.json']),
             'the command line writes the manifest, whole, and leaves nothing else in the folder', what='main')
        with contextlib.redirect_stdout(io.StringIO()) as nothing:
            none = INV.main(['--data', str(data / 'absent')])
        c.eq(none, 1, 'a data folder with no retained `local/` is an error said in one line, not a trace', what='no folder')
        try:
            target = data / 'local' / 'aip_inventory' / 'link.json'
            target.symlink_to(data / 'outside.pdf')
            linked = True
        except (OSError, NotImplementedError):
            linked = False      # this workstation cannot make a link: the case of the link is not played here
        if linked:
            try:
                INV.write(target, {'x': 1})
                wrote = True
            except ValueError:
                wrote = False
            c.eq((wrote, (data / 'outside.pdf').read_bytes()), (False, b'%PDF-1.4 EGLL outside'), 'a manifest is never written through a link', what='link')


@case('K1430', 'SOG-0831 (the readers of an HTML page, one endless tag): a page of 8 MB that is ONE opening or closing tag without an end — closed or not, with a value in quotes at each sign, with a quote never closed, with a quoted « > » before it — is refused at once (a comment that is never closed too; also when 4 MB of comment, declaration, processing instruction, marked section or script come first) and with a few MB by the tables of the packages, the two page readers of the family, the tables of the page of Iceland and the two readers of the runway section of an aerodrome page (France, United Kingdom), where the expression of the parser took 2.4 GB; a tag of 4 096 signs is still read wherever the blocks end, and a page read in blocks of any size is the page read at once',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0831 (Sécurisation, 6 Dec 2026, measured on origin/v3 1b47c8163): « une page jusqu\'à 8 Mo à balise ouvrante interminable monte le lanceur à 2,4 Go » — `aip.package.feed_bounded` gives the page to the parser in blocks and refuses a tag still unfinished after 4 096 signs; invented pages made of a few signs repeated, measured by tracemalloc (it counts the memory of the expression of the parser: 176 MB for 1 MB of page before the fix)')
def k1430(c):
    import time
    import tracemalloc
    _tools()
    import avians_eaip
    import proc_sia
    import uk_package
    from aip import package
    from aip.common import Refusal
    from aip.html_tables import Tables, cell_text
    size = 8 * 1024 * 1024
    forms = {
        'an opening tag that does not end': '<a' + ' a' * (size // 2),
        'the same, closed at the end': '<a' + ' a' * (size // 2 - 1) + '>',
        'a value in quotes at each sign': '<a' + ' a=""' * (size // 5) + '>',
        'a quote that is never closed': '<a b="' + 'a ' * (size // 2),
        'a quoted « > » before it': '<a b=">" ' + 'a ' * (size // 2),
        'commas': '<a ' + ',' * size,
        'an end tag': '</a' + ' a' * (size // 2 - 1) + '>',
        'a lone « < » at the end of the first block, then the endless tag, and no « > » in the page': 'x' * 8191 + '<' + '<a' + ' a' * (size // 4),
        'a script with « <!-- », its end, the endless tag, and « --> » at the end': '<script><!--' + 'x' * 100000 + '</script>' + '<a' + ' a' * (size // 2 - 100000) + '-->',
        'a comment of « - » that is never closed': '<!--' + '-' * size,
        'a comment of « --! » that is never closed': '<!--' + '--!' * (size // 3),
    }
    for name, first in {'a comment of 4 MB': '<!--' + 'x' * (size // 2) + '-->', 'a declaration of 4 MB': '<!DOCTYPE ' + 'x' * (size // 2) + '>', 'a processing instruction of 4 MB': '<?' + 'x' * (size // 2) + '?>',
                        'a marked section of 4 MB': '<![CDATA[' + 'x' * (size // 2) + ']]>', 'a script of 4 MB': '<script>' + 'x' * (size // 2) + '</script>'}.items():
        forms[name + ', then the endless tag'] = first + '<a' + ' a' * (size // 4)

    def outcome(call, page):
        try:
            call(page)
            return 'read'
        except Refusal as e:
            return e.reason
        except ValueError:
            return 'value-error'
    readers = {'tables': Tables, 'text': package.text_of, 'rows': package.rows_of, 'Iceland': avians_eaip.tables, 'France runways': lambda page: proc_sia.ad212_runways(page, 'LFPO'), 'UK runways': lambda page: uk_package.runways(page, 'EGLL')}
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    tracemalloc.reset_peak()
    seen, slowest = {}, 0
    for name, page in forms.items():
        for who, call in readers.items():
            t0 = time.monotonic()
            seen[(name, who)] = outcome(call, page)
            slowest = max(slowest, time.monotonic() - t0)
    peak = (tracemalloc.get_traced_memory()[1] - base) / 1e6
    tracemalloc.stop()
    c.eq(seen, {(name, who): ('value-error' if who == 'Iceland' else 'bad-values') for name in forms for who in readers}, 'a page of 8 MB that is one tag without an end is refused by each reader (`bad-values`; a ValueError for the page of Iceland, which turns every refusal into one), whatever the signs inside the tag', what='refused')
    c.le(slowest, 1, 'each refusal takes well under a second (it took 3 s for 8 MB)', what='seconds')
    c.le(peak, 100, 'and no more than a few MB of memory: the expression of the parser never works on more than 4 096 signs and a block (it took 2.4 GB for 8 MB)', what='peak MB')
    row = '<tr><td class="c" style="x:y">' + 'word &amp; word ' * 25 + '</td><td>520100N 0040000E<br>x</td></tr>'
    big = '<table class="ENR-table">' + row * (size // len(row)) + '</table>'
    tracemalloc.start()
    t0 = time.monotonic()
    rows = Tables(big, classes=('ENR-table',)).tables[0]['rows']
    took = time.monotonic() - t0
    peak = tracemalloc.get_traced_memory()[1] / 1e6
    tracemalloc.stop()
    c.eq((len(rows), cell_text(rows[0]['cells'][0])[:30], cell_text(rows[-1]['cells'][1])), (size // len(row), ('word & word ' * 3)[:30], '520100N 0040000E x'), 'a normal page of 8 MB is read as before: every row, the text of its cells', what='normal page')
    c.le(took, 15, 'in the time that it took (under a second without the counter of memory)', what='seconds')
    c.le(peak, 400, 'and in the memory that it took (about 70 MB)', what='peak MB')

    def tag(signs):
        return '<td ' + 'a ' * ((signs - 12) // 2) + 'class="x">'
    reads = {}
    for signs in (4096, 3000):
        for lead in range(0, 2 * package.BLOCK, 1171):
            page = 'x' * lead + '<table><tr>' + tag(signs) + 'A</td></tr></table>'
            reads[(signs, lead)] = [cell_text(x) for x in Tables(page).tables[0]['rows'][0]['cells']]
    c.eq({k: v for k, v in reads.items() if v != ['A']}, {}, 'a tag of 4 096 signs or less is read wherever the blocks end (it is never kept unfinished beyond 4 096 signs)', what='4096')
    long = {}
    for lead in range(0, 2 * package.BLOCK, 1171):
        long[lead] = outcome(Tables, 'x' * lead + '<table><tr>' + tag(4096 + package.BLOCK + 1000) + 'A</td></tr></table>')
    c.eq(set(long.values()), {'bad-values'}, 'a tag of more than 4 096 signs and a block is refused wherever the blocks end', what='long tag')
    mixed = ('<html><head><script>var a=1<b;if(a>2){x="<a href=\'y\'>"}</script><style>td>p{color:red}</style></head><body><!-- <table><tr><td>hidden</td></tr></table> -->'
             '<table class="ENR-table"><tr id="r1"><td>A&amp;B &nbsp;&#160;&lt;x&gt; 520100N 0040000E<br>line<br/>two</td><td class="deleted">gone</td><td><table><tr><td>inner</td></tr></table>tail &amp</td></tr>'
             '<tr><td colspan="2">x &notit; y &eacute;</td></tr></table></body></html>') * 40

    def shape(page):
        return [[(r['attrs'], r['deleted'], [(x['attrs'], ''.join(x['parts'])) for x in r['cells']]) for r in t['rows']] for t in Tables(page).tables], package.text_of(page), package.rows_of(page)
    kept = package.BLOCK
    try:
        package.BLOCK = 10 ** 9
        once = shape(mixed)
        by = {}
        for block in (7, 64, 1000, 4097, 8192, 50000):
            package.BLOCK = block
            by[block] = shape(mixed) == once
    finally:
        package.BLOCK = kept
    script = '<script><!--' + 'x' * 100000 + '</script>'
    c.eq({who: outcome(call, script) for who, call in readers.items()}, {who: 'read' for who in readers}, 'a script that opens with « <!-- » and is not closed by « //--> » is read by each reader: in a script the end is « </script », and « <!-- » is text', what='script')
    started = time.monotonic()
    slow = {name: outcome(Tables, page) for name, page in {'a script of « </ »': '<script>' + '</' * (size // 2), 'a script of « < »': '<script>' + '<' * size, 'a comment of « - » that is closed': '<!--' + '-' * size + '-->', 'a declaration that is never closed': '<!DOCTYPE ' + 'x ' * (size // 2)}.items()}
    c.eq((slow, time.monotonic() - started < 2), ({'a script of « </ »': 'read', 'a script of « < »': 'read', 'a comment of « - » that is closed': 'read', 'a declaration that is never closed': 'read'}, True), 'what the parser reads in one pass stays so, and in linear time: 8 MB of script, of closed comment or of declaration never closed are read in well under 2 s (the parser looked again at each block: 1 to 3 s for each; a comment never closed is the only one refused)', what='linear')
    c.eq(by, {block: True for block in (7, 64, 1000, 4097, 8192, 50000)}, 'a page read in blocks of any size gives the tables, the rows and the text of the page read at once (script, style and comments, entities, nested tables)', what='blocks')
