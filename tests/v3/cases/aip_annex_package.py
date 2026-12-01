"""Area K - the family ANNEX_PACKAGE of the ENR readers (SOG-0743, lot B): the eAIP packages in the layout « Table-row-type » of the ENR 3.x — Estonia (profile `eans`, reader `annex_package`, contract `v1-package`, frame/aerodb/SPEC.md § 5 octies).

The cases of a family are in their own file. The package of these cases is INVENTED (the layout of the pages, as the user's tool observed it; names, positions and distances made up, nothing copied from an AIP). Every case reads the REAL profile `frame/aerodb/sources/eans.json`.

Rules covered
  * K709 the true tracks are kept as TRUE tracks (never turned into magnetic ones), the direction comes from the published columns alone (`series-by-direction`: a series in the column of its direction), the distance of a leg is its own (no other number of the row is a length).
  * K710 the cover and the section stay the State's: country, publisher, date and the ENR 3.3 of the profile (not the 3.2) are printed in the members; another State, a comment, an impossible date, another section are refused.
  * K713 the package goes through the ordinary writer: recognised by the members that the profile names, the original archive kept, the derived set with its hash, no PDF reader.
"""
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


def pages():
    """The invented package: cover, GEN, ENR 4.4 (three points) and the ENR 3.3 (one route, two legs of one nautical mile at 58 N)."""
    cover = '<h1>eAIP Estonia</h1><p>EANS</p><p>Effective date : 26 NOV 2026</p><p>AIP AMDT 001/2026</p>'
    rows = [('AXOPA', '580000N 0250000E'), ('AXOPB', '580100N 0250000E'), ('AXOPC', '580200N 0250000E')]
    points = '<h2>ENR 4.4</h2><table class="ENR-table">' + ''.join('<tr><td>' + n + '</td><td>' + p + '</td><td>Z901</td><td></td></tr>' for n, p in rows) + '</table>'
    routes = '<h2>ENR 3.3</h2><table class="ENR-table"><tr class="Table-row-type-1"><td>Z901(RNAV 5)</td></tr>'
    for i, (name, pos) in enumerate(rows):
        routes += '<tr class="Table-row-type-2">' + ''.join('<td>' + v + '</td>' for v in ['▲', name, pos]) + '</tr>'
        if i < 2:
            routes += '<tr class="Table-row-type-3"><td></td><td>000° -</td><td>1.0 NM</td><td>FL195 3500 FT AMSL</td><td>Even</td><td></td><td>invented</td></tr>'
    routes += '</table>'
    return {'cover': cover, 'gen': '<p>EANS national publisher.</p>', 'points': points, 'routes': [routes]}


def package_zip(**change):
    members = dict(pages(), **change)
    names = {'cover': 'html/EE-cover-en-GB.html', 'gen': 'html/eAIP/EE-GEN-0.1-en-GB.html', 'points': 'html/eAIP/EE-ENR-4.4-en-GB.html', 'routes': 'html/eAIP/EE-ENR-3.3-en-GB.html'}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for role, name in names.items():
            value = members[role]
            z.writestr('invented/' + name, value[0] if isinstance(value, list) else value)
    return buffer.getvalue()


def _profile():
    _tools()
    from aip import readers, sets, sources
    p = sources.load()['eans']
    return p, readers.load(p['reader']), sets.Rule(p)


def _convert(members):
    import datetime
    from aip import common
    p, reader, rule = _profile()
    return common.convert_package(reader, p, rule, members, datetime.date(2026, 11, 29))


def _why(members):
    _tools()
    from aip import common
    try:
        _convert(members)
        return 'accepted'
    except common.Refusal as e:
        return e.reason


@case('K709', 'Source profiles, SOG-0743 lot B, Estonia (1): the TRUE tracks of the ENR 3.3 are kept as true tracks (never turned into magnetic ones, never taken from another number of the row), the direction comes from the published columns alone (`series-by-direction`: the series in the column of the direction it is for), and a leg has only the distance of its own column',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0743 (K709 of the user\'s tool): « Estonian true tracks … retain their own meanings » — two invented one-NM legs; the profile `eans` says the section (3.3), the type of the heading row, the columns of the direction')
def k709(c):
    _tools()
    members = pages()
    g, n_points, n_legs, info, _ = _convert(members)
    legs = [f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway']
    c.eq((n_points, n_legs, [x['nm'] for x in legs], [(x['a'], x['b']) for x in legs]), (3, 2, [1.0, 1.0], [('AXOPA', 'AXOPB'), ('AXOPB', 'AXOPC')]), 'three points and two legs of one nautical mile, in the order of the table', what='geometry')
    c.eq(([x['trueTracks'] for x in legs], ['magTracks' in x for x in legs], [(x['lower'], x['upper']) for x in legs]), ([[0], [0]], [False, False], [(3500, 19500)] * 2), 'the track printed 000° is a TRUE track, and the set has no magnetic one', what='tracks')
    c.eq(([x['dir'] for x in legs], [x['levelDirections'] for x in legs]), (['F', 'F'], [{'F': ['even']}] * 2), 'the word « Even » in the column of the forward direction gives the direction, and nothing else does', what='direction')
    p, reader, _ = _profile()
    nodir = reader.read({**members, 'routes': [members['routes'][0].replace('<td>Even</td>', '<td></td>')]}, p)
    c.eq([('dir' in s) for s in nodir['segments']], [False, False], 'blank direction columns give no direction: nothing is guessed (the writer says « unread-direction » and keeps the candidate)', what='no direction')
    notrack = reader.read({**members, 'routes': [members['routes'][0].replace('000° -', '-')]}, p)
    c.eq([x['trueTracks'] for x in notrack['segments']], [[], []], 'a leg that prints no track has none: the set says « track » is not read', what='no track')
    far = reader.read({**members, 'routes': [members['routes'][0].replace('1.0 NM', '4.0 NM')]}, p)
    c.eq(len(far['segments']), 0, 'a distance that does not agree with the two positions is not a leg', what='distance')


@case('K710', 'Source profiles, SOG-0743 lot B, Estonia (2): the cover and the section stay the State\'s — the country and the publisher of the profile printed on the cover, the date, the amendment, the ENR 4.4 and the ENR 3.3 (not the 3.2) in the members; another State, a cover in a comment, an impossible date, another section are refused with their reason',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0743 (K710 of the user\'s tool): « regional cover ownership and selected section stay country-specific » — shared table mechanics never substitute the country, the edition or the national route section')
def k710(c):
    members = pages()
    refused = {
        'another State': _why({**members, 'cover': members['cover'].replace('Estonia', 'Elsewhere')}),
        'another publisher': _why({**members, 'cover': members['cover'].replace('EANS', 'SOMEONE'), 'gen': '<p>Estonia.</p>'}),
        'a cover in a comment': _why({**members, 'cover': '<!--' + members['cover'] + '-->'}),
        'an impossible date': _why({**members, 'cover': members['cover'].replace('26 NOV', '31 FEB')}),
        'another year': _why({**members, 'cover': members['cover'].replace('001/2026', '001/2025')}),
        'the section of another part': _why({**members, 'routes': [members['routes'][0].replace('ENR 3.3', 'ENR 9.9')]}),
        'the 3.2 for the 3.3': _why({**members, 'routes': [members['routes'][0].replace('ENR 3.3', 'ENR 3.2')]}),
    }
    c.eq(refused, {'another State': 'not-enr', 'another publisher': 'not-enr', 'a cover in a comment': 'not-enr', 'an impossible date': 'no-amendment', 'another year': 'no-amendment', 'the section of another part': 'not-enr', 'the 3.2 for the 3.3': 'not-enr'},
         'each refusal comes with its reason of the closed list', what='refusals')
    g, *_ = _convert(members)
    c.eq((g['amendment']['date'], g['amendment']['amdt'], g['routes']), ('2026-11-26', '001/2026', ['Z901']), 'the edition printed on the cover is the one of the set', what='edition')


@case('K713', 'Source profiles, SOG-0743 lot B, Estonia (3): the complete package goes through the ORDINARY writer — recognised by the members that the profile names, the original archive kept for the replay, the derived set under `sia/zones/ee` with the hash of the package, no PDF reader, no country base installed; an archive that holds the members of two profiles is refused as ambiguous',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0743 (K713 of the user\'s tool): « EANS complete-package intake uses the ordinary private writer and retains the original ZIP » — through `_profiled_package` of tools/base_upload.py')
def k713(c):
    _tools()
    from unittest.mock import patch
    import base_upload as U
    raw = package_zip()
    with tempfile.TemporaryDirectory() as folder, patch.object(U, '_pdf_enr_texts', side_effect=AssertionError('not a PDF')):
        code, r = U.receive(io.BytesIO(raw), len(raw), 'eAIP 2026-11-26.zip', folder)
        c.eq((code, r.get('source'), r.get('zone'), r.get('points'), r.get('segments')), (200, 'eans', 'ee', 3, 2), 'the members of the profile own the package', what='intake')
        c.eq((Path(folder) / 'local' / 'upload' / r['raw']).read_bytes(), raw, 'every byte of the original package is kept for the replay', what='raw')
        g = json.loads((Path(folder) / 'sia' / 'zones' / 'ee' / r['name']).read_text(encoding='utf-8'))
        c.eq((g['packageSha256'], g['packageEditionVerified'], g['editionVerified']), (hashlib.sha256(raw).hexdigest(), True, False), 'the derived set carries the hash of the package and says that its edition is the printed one, not the one in force', what='provenance')
        c.eq((Path(folder) / 'sia' / 'base').exists(), False, 'a deposit installs no active country base', what='no base')
        blind = package_zip(routes=[pages()['routes'][0].replace('<td>Even</td>', '<td></td>')])
        code4, r4 = U.receive(io.BytesIO(blind), len(blind), 'blind.zip', folder)
        c.eq((code4, r4.get('code')), (422, 'unread-direction'), 'a package whose direction column is blank is refused by the writer as « unread-direction », never an error', what='direction')
        both = io.BytesIO()
        with zipfile.ZipFile(both, 'w') as z:      # an archive that holds the members of TWO profiles: nobody owns it alone
            for n in ('EH-Cover Page-en-GB.html', 'eAIP/EH-GEN 0.1-en-GB.html', 'eAIP/EH-ENR 4.4-en-GB.html', 'eAIP/EH-Merged_ENR 3.2-en-GB.html', 'html/EE-cover-en-GB.html', 'html/eAIP/EE-GEN-0.1-en-GB.html', 'html/eAIP/EE-ENR-4.4-en-GB.html', 'html/eAIP/EE-ENR-3.3-en-GB.html'):
                z.writestr('invented/' + n, '<p>x</p>')
        code2, r2 = U.receive(io.BytesIO(both.getvalue()), len(both.getvalue()), 'both.zip', folder)
        c.eq((code2, r2.get('code')), (422, 'ambiguous'), 'a package whose members are those of two profiles is refused, saying so: no source owns it alone', what='ambiguous')
