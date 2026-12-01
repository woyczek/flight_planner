"""Area K - the family INDSUB_PACKAGE of the ENR readers (SOG-0743, lot B): the eAIP packages with one table PER ROUTE — the Netherlands (profile `lvnl`, reader `indsub_package`, contract `v1-package`, frame/aerodb/SPEC.md § 5 octies).

The cases of a family are in their own file. The package of these cases is INVENTED (the layout of the pages, as the user's tool observed it; names, positions and distances made up, nothing copied from an AIP). Every case reads the REAL profile `frame/aerodb/sources/lvnl.json`.

Rules covered
  * K691 the owner and the edition come from what the cover PRINTS (country, publisher, date, amendment of the same year), the two parts of the profile are the ones of the members; a name printed only in a comment, another State, an impossible date, an amendment of another year are refused.
  * K692 the nested rows are not extra events, the finer printed position owns the point (said), the vertical limits keep their column, a bad row or a published gap is a barrier (no leg inferred), what an amendment deleted is not read, a real position conflict drops the point and its legs.
  * K693 the package goes through the ordinary writer: the original archive is kept for replay, the derived set carries its hash, no PDF reader is needed, no country base is installed.
  * K694 two sets are kept at most (the one in force and the one published in advance), a set that is not yet in force says so, an older one is dropped.
"""
import datetime
import hashlib
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def pages(cover_date='26 NOV 2026', amdt='12/2026'):
    """The invented package: cover, GEN, ENR 4.4 (three points) and the merged ENR 3.2 (one route, two legs of one nautical mile at 52 N)."""
    cover = '<h2>THE NETHERLANDS</h2><h2>LVNL</h2><p>Effective date : ' + cover_date + '</p><p>AIRAC AMDT ' + amdt + '</p>'
    points = '<h2>ENR 4.4</h2><table class="ENR_4_4_table">' + ''.join('<tr><td>' + n + '</td><td>' + p + '</td><td>Z901</td><td></td></tr>' for n, p in [('AXOPA', '520000N 0040000E'), ('AXOPB', '520100.1N 0040000.0E'), ('AXOPC', '520200N 0040000E')]) + '</table>'

    def point(name, pos, rid):
        return '<tr id="' + rid + '"><td><table class="ENR_3_2_title"><tr><td>∆</td><td>' + name + '</td></tr><tr><td></td><td>' + pos + '</td></tr></table></td><td colspan="7"></td></tr>'

    def leg(name):
        cells = ['RNAV 5', '', '<table><tr><td>000°</td></tr><tr><td>180°</td></tr><tr><td>1.0 NM</td></tr></table>', 'FL 195 3500 FT AMSL Class C', '↓', '↑', '5 NM', 'NIL']
        return '<tr id="' + name + '_1_colored">' + ''.join('<td>' + x + '</td>' for x in cells) + '</tr>'
    routes = '<h2>ENR 3.2 AREA NAVIGATION ROUTES</h2><table class="ENR_3_2_table ENR_3_2_Z901_IndSubTable"><tr><td>Z901</td><td colspan="7">Total route length 2.0 NM</td></tr>'
    routes += point('AXOPA', '520000N 0040000E', 'AXOPA') + leg('AXOPA') + point('AXOPB', '520100N 0040000E', 'AXOPB') + leg('AXOPB') + point('AXOPC', '520200N 0040000E', '9_999') + '</table>'
    return {'cover': cover, 'gen': '<p>Netherlands, invented statement of the publisher.</p>', 'points': points, 'routes': routes}


def package_zip(**change):
    members = dict(pages(), **change)
    names = {'cover': 'EH-Cover Page-en-GB.html', 'gen': 'eAIP/EH-GEN 0.1-en-GB.html', 'points': 'eAIP/EH-ENR 4.4-en-GB.html', 'routes': 'eAIP/EH-Merged_ENR 3.2-en-GB.html'}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('invented/index.html', '<html>invented national package</html>')
        for role, name in names.items():
            z.writestr('invented/' + name, members[role])
    return buffer.getvalue()


def _profile():
    _tools()
    from aip import readers, sets, sources
    p = sources.load()['lvnl']
    return p, readers.load(p['reader']), sets.Rule(p)


def _convert(members, day=datetime.date(2026, 11, 29)):
    _tools()
    from aip import common
    p, reader, rule = _profile()
    return common.convert_package(reader, p, rule, members, day)


def _why(members):
    _tools()
    from aip import common
    try:
        _convert(members)
        return 'accepted'
    except common.Refusal as e:
        return e.reason


@case('K691', 'Source profiles, SOG-0743 lot B, the Netherlands (1): the owner and the edition of a package of the family INDSUB come from what the COVER prints — country, publisher, `Effective date`, the amendment of the same year — and the two parts of the profile are the ENR 4.4 and the ENR 3.2 of the members; a country printed only in a comment, another State, an impossible date, an amendment of another year, a member that is not the part are refused',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0743 (the backlog, lot B; the user\'s tool, K691): « ownership and edition come from the package cover and the required national sections » — the profile `lvnl` (members by role, layout) and the family `indsub_package`; invented package, no copy of an AIP')
def k691(c):
    members = pages()
    g, n_points, n_legs, info, (eff, dep) = _convert(members)
    rule_name = _profile()[2].file_name(amendment=eff, deposit=dep)
    c.eq((info['latest'], str(eff), str(dep), g['amendment']['pages'], rule_name), ({'date': '2026-11-26', 'amdt': '12/2026'}, '2026-11-26', '2026-11-29', 2, 'lvnl_nl_enr_20261126_20261129.geojson'),
         'the edition is a printed fact of the cover (26 NOV 2026, amendment 12/2026): it gives the name of the set and the day of effect, the day of the deposit is the other date', what='edition')
    refused = {
        'another State': _why({**members, 'cover': members['cover'].replace('THE NETHERLANDS', 'ELSEWHERE')}),
        'another publisher': _why({**members, 'cover': members['cover'].replace('LVNL', 'SOMEONE'), 'gen': '<p>Netherlands.</p>'}),
        'an impossible date': _why({**members, 'cover': members['cover'].replace('26 NOV', '31 FEB')}),
        'an amendment of another year': _why({**members, 'cover': members['cover'].replace('12/2026', '12/2025')}),
        'a cover in a comment': _why({**members, 'cover': '<!--' + members['cover'] + '-->'}),
        'a cover in a script': _why({**members, 'cover': '<script>' + members['cover'] + '</script>'}),
        'the points are not the ENR 4.4': _why({**members, 'points': members['points'].replace('ENR 4.4', 'ENR 4.1')}),
        'the routes are not the ENR 3.2': _why({**members, 'routes': members['routes'].replace('ENR 3.2', 'ENR 3.3')}),
        'a member missing': _why({k: v for k, v in members.items() if k != 'gen'}),
    }
    c.eq(refused, {'another State': 'not-enr', 'another publisher': 'not-enr', 'an impossible date': 'no-amendment', 'an amendment of another year': 'no-amendment', 'a cover in a comment': 'not-enr', 'a cover in a script': 'not-enr',
                   'the points are not the ENR 4.4': 'not-enr', 'the routes are not the ENR 3.2': 'not-enr', 'a member missing': 'not-enr'},
         'each refusal comes with its reason of the closed list: the archive name, a comment and a script own nothing', what='refusals')
    c.eq(_why({**members, 'cover': members['cover'].replace('26 NOV 2026', '26 JAN 2027').replace('12/2026', '12/2027')}), 'no-amendment', 'a date more than 56 days after the day of the deposit is a misread date: not taken', what='ahead')


@case('K692', 'Source profiles, SOG-0743 lot B, the Netherlands (2): the nested rows of a leg are cells and not extra events, the finer printed position owns the point (said in the set), the vertical limits keep their own column, a row with a bad coordinate or a published gap is a BARRIER (no leg inferred across it), what an amendment deleted is not read, a real difference of position drops the point and its legs',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0743 (K692 of the user\'s tool): two invented one-NM legs at 52 N; the numeric last-row id remains a point; no shortcut across a bad row or published dashes — the common checks (distance against the two positions, bounds of the State) are those of every family')
def k692(c):
    _tools()
    members = pages()
    g, n_points, n_legs, info, _ = _convert(members)
    legs = [f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway']
    c.eq((n_points, n_legs, [(x['a'], x['b']) for x in legs]), (3, 2, [('AXOPA', 'AXOPB'), ('AXOPB', 'AXOPC')]), 'the nested rows are not extra events and the numeric identifier of the last row (9_999 is the row, AXOPC the point) is not lost', what='geometry')
    ends = {f['properties']['id']: f['geometry']['coordinates'] for f in g['features'] if f['properties']['sog'] == 'point'}
    c.eq((ends['AXOPB'], g['skipped']['precision_reconciled']), ([4.0, 52.016694], 1), 'two printings of AXOPB (52°01\'00" in the route, 52°01\'00.1" in the points) are ONE point, owned by the finer one, and the reconciliation is said', what='precision')
    c.eq(([(x['lower'], x['upper']) for x in legs], [x['magTracks'] for x in legs], [x['dir'] for x in legs], [x['navSpec'] for x in legs]), ([(3500, 19500)] * 2, [[0, 180]] * 2, ['FB'] * 2, ['RNAV 5'] * 2),
         'the vertical limits, the tracks, the navigation specification and the direction (an arrow in each of the two series columns) keep their own columns', what='fields')
    p, reader, _ = _profile()

    def legs_of(**change):
        return len(reader.read({**members, **change}, p)['segments'])
    c.eq((legs_of(routes=members['routes'].replace('520100N', '526100N')), legs_of(routes=members['routes'].replace('000°', '-').replace('180°', '-').replace('1.0 NM', '-')),
          legs_of(routes=members['routes'].replace('520100N', '<span class="deleted">526100N</span><span class="added">520100N</span>')), legs_of(routes=members['routes'].replace('1.0 NM', '4.0 NM'))), (0, 0, 2, 0),
         'a position outside the box of the State, a leg that the source prints as dashes and a distance that does not agree with the positions give NO leg; text that an amendment deleted does not poison the row that stands', what='barriers')
    conflict = reader.read({**members, 'points': members['points'].replace('520100.1N', '520110.1N')}, p)
    c.eq((len(conflict['segments']), conflict['stats']['conflicting_points'], sorted(x['id'] for x in conflict['points'])), (0, 1, ['AXOPA', 'AXOPC']), 'a true difference of position is never hidden as a rounding: the point is dropped, with the legs that touch it', what='conflict')
    from aip import common
    heavy = ('<table>' + '<tr></tr>' * 60000 + '</table>') * 5      # 300 000 empty rows in five tables of one page: more than the page may hold
    try:
        reader.read({**members, 'routes': heavy}, p)
        refused_rows = 'accepted'
    except common.Refusal as e:
        refused_rows = e.reason
    try:
        reader.read(members, {**p, 'layout': {**p['layout'], 'trackColumn': 99}})
        refused_layout = 'accepted'
    except common.Refusal as e:
        refused_layout = e.reason
    c.eq((refused_rows, refused_layout), ('too-many-objects', 'not-enr'), 'a page of empty rows is refused by its TOTAL, and a layout of the profile that does not fit the rows is a refusal with a reason, not an error', what='bounds')
    dirless = reader.read({**members, 'routes': members['routes'].replace('<td>↓</td><td>↑</td>', '<td></td><td></td>')}, p)
    c.eq([('dir' in s) for s in dirless['segments']], [False, False], 'blank direction columns give no direction: the writer will say « unread-direction » and keep the candidate, nothing is guessed', what='no direction')


@case('K693', 'Source profiles, SOG-0743 lot B, the Netherlands (3): the package goes through the ORDINARY writer — recognised by the members that the profile names (not by the name of the file), the original archive kept in `local/upload` for the replay, the derived set under `sia/zones/nl` carrying the hash of the package and the edition printed on its cover, no PDF reader, no country base installed',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0743 (K693 of the user\'s tool): « LVNL package intake uses the ordinary upload writer, retains ZIP/hash and needs no PDF reader » — through `_profiled_package` of tools/base_upload.py: no « if the source is X »')
def k693(c):
    _tools()
    from unittest.mock import patch
    import base_upload as U
    raw = package_zip()
    with tempfile.TemporaryDirectory() as folder, patch.object(U, '_pdf_enr_texts', side_effect=AssertionError('not a PDF')):
        code, r = U.receive(io.BytesIO(raw), len(raw), 'EAIP_Portugal.zip', folder)
        c.eq((code, r.get('source'), r.get('zone'), r.get('points'), r.get('segments'), r.get('routes')), (200, 'lvnl', 'nl', 3, 2, ['Z901']), 'the members of the profile own the package, whatever the name of the file says (EAIP_Portugal.zip)', what='intake')
        c.eq((Path(folder) / 'local' / 'upload' / r['raw']).read_bytes(), raw, 'every byte of the original package stays available for the replay', what='raw')
        g = json.loads((Path(folder) / 'sia' / 'zones' / 'nl' / r['name']).read_text(encoding='utf-8'))
        c.eq((g['packageSha256'], g['packageEditionVerified'], g['editionVerified'], 'pdfSha256' in g), (hashlib.sha256(raw).hexdigest(), True, False, False),
             'the derived set names the original package (its hash), says that its edition is the one printed on the cover, and never that this edition is the one in force at the publisher', what='provenance')
        c.eq((Path(folder) / 'sia' / 'base').exists(), False, 'a deposit installs no active country base', what='no base')
        code2, r2 = U.receive(io.BytesIO(raw), len(raw), 'again.zip', folder)
        c.eq((code2, r2.get('name') == r['name'], len(list((Path(folder) / 'local' / 'upload').iterdir()))), (200, True, 1), 'the same package deposited twice is the same set and the same retained archive', what='twice')
        newer = package_zip(cover=pages('3 DEC 2026', '13/2026')['cover'])
        code4, r4 = U.receive(io.BytesIO(newer), len(newer), 'next.zip', folder)
        kept = sorted(p.name for p in (Path(folder) / 'local' / 'upload').iterdir())
        c.eq((code4, kept == [r4['raw']], r4['raw'] != r['raw']), (200, True, True), 'a second, different package of the same source: only the LAST archive is kept on the disk (a package weighs up to 1.5 GB), the set of the first one stays', what='last only')
        blind = package_zip(routes=pages()['routes'].replace('<td>↓</td><td>↑</td>', '<td></td><td></td>'))
        code5, r5 = U.receive(io.BytesIO(blind), len(blind), 'blind.zip', folder)
        c.eq((code5, r5.get('code')), (422, 'unread-direction'), 'a package whose direction columns are blank is refused by the writer as « unread-direction » (the candidate is kept locally), never an error: the keys of the direction are the ones of the common GeoJSON, not extra fields of the family', what='direction')
        bad = package_zip(cover=pages()['cover'].replace('THE NETHERLANDS', 'ELSEWHERE'))
        code3, r3 = U.receive(io.BytesIO(bad), len(bad), 'x.zip', folder)
        c.eq((code3, r3.get('code')), (422, 'not-enr'), 'a package of the members of the profile whose cover is of another State is refused, with the reason', what='refused')


@case('K694', 'Source profiles, SOG-0743 lot B, the Netherlands (4): the sets of a package follow the ordinary lifecycle — at most two are kept (the one in force and the one published in advance), a set that takes effect later says it is in advance, the oldest one is dropped, and the deposit of the same edition never makes it newer',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0743 (K694 of the user\'s tool): « an official edition is not freshened by retrieval and shares the ordinary personal/future gates » — the sets of the zone are kept by `_write_pdf_enr` (two at most, by day of effect), the state comes from `aip/sets.py`; dates given by the cover, the day of the deposit is a parameter')
def k694(c):
    _tools()
    import base_upload as U
    today = datetime.date(2026, 11, 30)
    with tempfile.TemporaryDirectory() as folder:
        results = []
        for date, amdt in (('29 OCT 2026', '11/2026'), ('26 NOV 2026', '12/2026'), ('24 DEC 2026', '13/2026')):
            raw = package_zip(cover=pages(date, amdt)['cover'])
            path = Path(folder) / 'in.zip'
            path.write_bytes(raw)
            info = U.recognise(str(path), 'x.zip', today=today)
            results.append((info['name'], U._write_pdf_enr(folder, info, len(raw), hashlib.sha256(raw).hexdigest(), 'lvnl')))
        kept = sorted(p.name for p in (Path(folder) / 'sia' / 'zones' / 'nl').iterdir())
        c.eq(kept, ['lvnl_nl_enr_20261126_20261130.geojson', 'lvnl_nl_enr_20261224_20261130.geojson'], 'three editions deposited, two kept: the one in force and the one in advance; the oldest is dropped', what='kept')
        c.eq([(r['effective'], r['state']) for _, r in results], [('2026-10-29', 'current'), ('2026-11-26', 'current'), ('2026-12-24', 'future')], 'each set says what it is at the day of the deposit: a set already in force stays so until a newer one takes effect (the deposit of an old edition does not date it), the one that takes effect on 24 Dec is in advance', what='states')
        c.eq(results[1][1]['kept'], ['lvnl_nl_enr_20261029_20261130.geojson', 'lvnl_nl_enr_20261126_20261130.geojson'], 'the answer of a deposit says which sets are kept after it', what='answer')
