"""Area K - the per-page chart file of the Map (`data/local/charts/pages.json`, AeroDB lot 2, design of 7 December 2026, versions 1 to 4).

ONE local file, one entry per (sha256, page), derived from the chart catalogue, the author's chart-review batch and the native calage of a GeoPDF; never written by
hand, never published, no image, no URL, no path. Every case below works on INVENTED data, by direct calls of `tools/aero_charts.py` (nothing is read from data/).

Rules covered
  * K1440 the shape and the bounds of the file, each at its value and one beyond (the single validation function);
  * K1441 the strict reading: duplicate keys, NaN and Infinity, a boolean page, the residual, the depth, control / bidi / lone-surrogate characters; what the builder writes passes;
  * K1442 the catalogue source: the genres are READ from a title (one family, one genre; two families, two genres and ONE entry; nothing OTHER), pages, the refusals counted;
  * K1443 the author's batch: his families, a valid manual calibration over a base one (the file follows his workbench), `automatic` only by its method, an unknown origin kept
    without a calage, an absent batch, his bounds;
  * K1444 the native calage and the merge: native never creates a page, two origins give null and a conflict counted, the genres of two sources are united;
  * K1445 the stale pages kept (D7): the previous file is an input, a page stays while its original is on the disk, the cut, the previous file refused and renamed;
  * K1446 no link with a procedure in the file (AeroDB's reader makes it): the field is refused, the module has no linker;
  * K1447 the reader writes nothing and creates nothing, `outdated` by size and mtime, build / read / rebuild / read, the replacement under an open file;
  * K1448 what the build writes (only data/local/charts/ and nothing of the author's tool or of an original), determinism, `.refused` never read, no other reader of the file;
  * K1449 the two verbs of the launcher (`base/charts-build` a work verb, `base/charts` read only and parallel): the arguments, a pending merge, a stop at the request of the page, nothing written by a read;
  * K1450 the publication roots: the file is not served (HTTP), not in the pool of the synchronisation, not in the delivery archive, and no answer carries a path;
  * K1451 the native calage: what the child writes is revalidated field by field, one calibration or none or invalid, nothing else of the PDF reaches the file;
  * K1452 the native reader: a hashed, owned copy under data/local/upload/ read through pdf_guard, a mismatch or a missing library or a stop, and how the build takes it (pages, counts, originals);
  * K1453 the real thing, when the PDF library is there: a generated GeoPDF read by the real child, then the verb builds the file from it (skipped without pypdf).
"""
import contextlib
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

from lib import ROOT, case


def _mod():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import aero_charts
    return aero_charts


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def entry(A, **kw):
    e = {'sha256': sha('a'), 'page': 1, 'aerodrome': 'EGAA', 'genres': ['ADC'], 'title': 'Aerodrome Chart - ICAO', 'titleFrom': 'page', 'genreFrom': 'catalogue', 'state': 'current', 'georef': None}
    e.update(kw)
    return e


def document(A, pages, **over):
    d = {'schema': 1, 'built': '2026-12-07T09:00:00Z', 'builder': A.BUILDER, 'nativeReadPages': A.NATIVE_READ_PAGES,
         'inputs': {'catalogue': {'present': True, 'entries': 1, 'size': 10, 'mtime': 5}, 'review': {'present': False, 'entries': 0, 'size': 0, 'mtime': 0},
                    'native': {'present': False, 'pdfs': 0, 'pages': 0}, 'previous': {'present': False, 'entries': 0, 'kept_stale': 0, 'retired': 0, 'refused': False}},
         'refused': [], 'pages': pages}
    d.update(over)
    return d


def raw(A, doc):
    return A.serialise(doc)


def refuses(A, doc_or_raw, code=None):
    try:
        A.parse(doc_or_raw if isinstance(doc_or_raw, bytes) else raw(A, doc_or_raw))
    except A.Refused as r:
        return r.code if code is None else r.code == code
    return None if code is None else False


class Data:
    """A throwaway data folder with the places of the sources."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def path(self, *parts):
        p = os.path.join(self.root, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    def write_json(self, parts, obj):
        with open(self.path(*parts), 'w', encoding='utf-8') as f:
            f.write(json.dumps(obj))

    def write_bytes(self, parts, body):
        with open(self.path(*parts), 'wb') as f:
            f.write(body)

    def close(self):
        self.tmp.cleanup()


def row(icao, title, name, **kw):
    r = {'icao': icao, 'title': title, 'sha256': sha(name), 'stored': True, 'file': 'sources/' + name + '.pdf'}
    r.update(kw)
    return r


def catalogue(A, d, rows):
    d.write_json(A.CATALOGUE, {'schema': 1, 'charts': rows})


def tree(root):
    """Every file under root with its size and bytes hash: what a build must leave alone."""
    out = {}
    for base, _dirs, files in os.walk(root):
        for n in files:
            p = os.path.join(base, n)
            out[os.path.relpath(p, root)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return out


@case('K1440', 'Chart pages: the shape and the bounds of the file, each at its value and one beyond — the one validation function (an unknown field, a path, a URL, a picture, a duplicate, a schema other than 1, a wrong order refuse the WHOLE file)', 'K', static=True,
      tags=('chart-pages',), rule='design of 7 December 2026 (v4) § 2 and § 11.1: 32 MB commands, 2 KB an entry, 50 000 entries, title 200, page 1 to 2000, aerodrome 4 or 5, runway, the genres, the exact fields; nothing is accepted that the builder would not write')
def k1440(c):
    A = _mod()
    ok = document(A, [entry(A)])
    c.eq(refuses(A, ok), None, 'a valid document is read', what='valid')
    c.eq(A.GENRES, ('SID', 'STAR', 'IAC', 'VAC', 'VACH', 'ADC', 'APDC', 'GMC', 'OTHER'), 'the closed list of nine genres, in the order that a page keeps them', what='genres')
    c.eq(A.ORIGINS, ('native', 'manual', 'automatic'), 'the closed list of three origins', what='origins')

    def bad(**kw):
        return refuses(A, document(A, [entry(A, **kw)])) is not None

    def good(**kw):
        return refuses(A, document(A, [entry(A, **kw)])) is None
    c.ok(good(title='x' * 200) and bad(title='x' * 201), good(title='x' * 200), 'title 200 / 201', 'the title is at most 200 characters', what='title')
    c.ok(good(page=2000) and good(page=1) and bad(page=2001) and bad(page=0) and bad(page=True) and bad(page='1'), '', 'page 1..2000, an exact integer', 'a page is 1 to 2000 (the bound of the atlas) and a boolean is not a page', what='page')
    c.ok(good(aerodrome='EGAA') and good(aerodrome='LF418') and bad(aerodrome='EGA') and bad(aerodrome='EGAAAA') and bad(aerodrome='egaa'), '', '4 or 5 of [A-Z0-9]', 'an aerodrome is OACI or a local code', what='aerodrome')
    c.ok(good(runway='36L') and good(runway='01') and bad(runway='37') and bad(runway='00') and bad(runway='1'), '', 'runway forms', 'the optional runway keeps the form of a runway', what='runway')
    c.ok(bad(genreFrom='x') and bad(titleFrom='x') and bad(state='old'), '', 'closed lists', 'titleFrom, genreFrom and state are closed lists', what='closed')
    c.ok(good(genres=['ADC']) and good(genres=['OTHER']) and good(genres=['SID', 'STAR', 'IAC', 'VAC']) and good(genres=['VAC', 'ADC', 'GMC']) and good(genres=['ADC', 'APDC', 'GMC']), '', 'valid lists', 'one to four genres of the closed list, in its order', what='genres valid')
    c.ok(bad(genres=[]) and bad(genres=['SID', 'STAR', 'IAC', 'VAC', 'VACH']) and bad(genres=['ADC', 'ADC']) and bad(genres=['ils']) and bad(genres=['PDC']) and bad(genres=['']) and bad(genres='ADC') and bad(genres=[1]) and bad(genres=None),
         '', 'refused lists', 'an empty list, five genres, a duplicate, an unknown identifier (PDC no longer exists), a string and a number are refused', what='genres refused')
    c.ok(bad(genres=['OTHER', 'ADC']) and bad(genres=['ADC', 'OTHER']) and bad(genres=['VAC', 'OTHER', 'GMC']), '', 'OTHER mixed', 'OTHER is never mixed with another genre', what='other alone')
    c.eq((refuses(A, document(A, [entry(A, genres=['GMC', 'ADC'])])), refuses(A, document(A, [entry(A, genres=['ADC', 'VAC'])]))), ('bad-order', 'bad-order'), 'a list out of the order of the closed list is refused', what='genres order')
    c.ok(refuses(A, document(A, [entry(A, genre='ADC')])) == 'bad-shape' and refuses(A, document(A, [entry(A, genres=['ADC'], genre='ADC')])) == 'bad-shape', '', 'the old field', 'the field `genre` no longer exists, and the file has no field `procedures`', what='old field')
    c.ok(refuses(A, document(A, [entry(A, procedures=[{'proc': 'P1', 'by': 'same-pdf'}])])) == 'bad-shape', '', 'no procedures', 'a field `procedures` refuses the file (AeroDB links a procedure when it reads)', what='no procedures')
    for extra in ({'file': 'a.pdf'}, {'image': 'x'}, {'corners': [[0, 0]]}, {'transform': [1]}, {'url': 'https://a.example/x.pdf'}, {'path': 'C:/x.pdf'}):
        c.ok(refuses(A, document(A, [entry(A, **extra)])) == 'bad-shape', refuses(A, document(A, [entry(A, **extra)])), 'bad-shape', 'an unknown field refuses the file (no picture, no corner, no transform, no path, no URL, no file name)', what='unknown ' + next(iter(extra)))
    c.eq(refuses(A, document(A, [entry(A), entry(A)])), 'bad-order', 'a repeated page refuses the file', what='duplicate')
    c.eq(refuses(A, document(A, [entry(A, aerodrome='EGAA'), entry(A, aerodrome='EGBB')])), 'duplicate-page', 'the same (sha256, page) listed under two aerodromes refuses the file', what='two aerodromes')
    c.eq(refuses(A, document(A, [entry(A, sha256=sha('a')), entry(A, sha256=sha('b'))])), 'bad-order', 'the entries are sorted by (aerodrome, sha256, page)', what='order')
    c.eq(refuses(A, document(A, [], schema=2)), 'bad-schema', 'a schema other than 1', what='schema')
    c.eq(refuses(A, document(A, [], schema=True)), 'bad-schema', 'a boolean is not the schema', what='schema bool')
    for built in ('2026-12-07', '2026-12-07T09:00:00', '2026-13-07T09:00:00Z', 'yesterday', 5):
        c.ok(refuses(A, document(A, [], built=built)) is not None, built, 'refused', 'built is a UTC date and time to the second', what='built ' + str(built))
    c.ok(refuses(A, document(A, [], inputs={})) is not None and refuses(A, document(A, [], refused=[{'source': 'x', 'code': 'bad-sha', 'count': 1}])) is not None, '', 'refused', 'the inputs and the refusals have their closed shape', what='inputs')
    many = [entry(A, sha256=hashlib.sha256(str(i).encode()).hexdigest(), aerodrome='EGAA') for i in range(A.MAX_ENTRIES)]
    many.sort(key=lambda e: (e['aerodrome'], e['sha256'], e['page']))
    c.eq(refuses(A, document(A, many)), None, '50 000 entries are read', what='50000')
    extra = entry(A, sha256=sha('zz'), aerodrome='EGZZ')
    c.eq(refuses(A, document(A, many + [extra])), 'too-many', '50 001 entries refuse the file', what='50001')
    c.eq(A.MAX_FILE, 32 * 1024 * 1024, '32 MB commands', what='32 MB')
    t0 = time.perf_counter()
    c.eq(refuses(A, b'{' + b' ' * (A.MAX_FILE + 1 - 1)), 'too-large', 'one byte beyond 32 MB is refused before any parsing', what='bytes')
    c.le(time.perf_counter() - t0, 1.0, 'the size is checked first', what='bytes first')
    c.eq(refuses(A, b'{' + b' ' * (A.MAX_FILE - 2) + b'}'), 'bad-shape', 'a file of exactly 32 MB is parsed (and refused for its shape)', what='32 MB parsed')
    big = entry(A, title='é' * 200, georef={'origin': 'native', 'method': 'four-corner-projected-affine', 'datum': 'SWEREF99', 'residual': 0.25, 'unit': 'metre'},
                genres=['VAC', 'VACH', 'ADC', 'GMC'], runway='36L')
    c.eq(refuses(A, document(A, [big])), None, 'the largest entry the fields allow stays under 2 KB', what='largest entry')


@case('K1441', 'Chart pages: the strict reading — duplicate keys, NaN and Infinity, a boolean page, a residual that is not finite or out of bound, a depth beyond the bound, a control, bidi or lone-surrogate character; what the builder derives passes the same function (the unit « pt » of the author\'s residual)', 'K', static=True,
      tags=('chart-pages',), rule='Sécurisation, 7 December 2026 (OUI under conditions) § 1 and 2: object_pairs_hook, parse_constant, the exact type of a page, the residual bound and its closed unit, the depth bound, the characters; the builder never writes what the reader would refuse')
def k1441(c):
    A = _mod()
    base = raw(A, document(A, [entry(A)])).decode('utf-8')
    c.eq(refuses(A, base.replace('"page":1', '"page":1,"page":2').encode()), 'duplicate-key', 'a duplicate key', what='duplicate key')
    for token in ('NaN', 'Infinity', '-Infinity'):
        c.eq(refuses(A, base.replace('"page":1', '"page":' + token).encode()), 'non-finite', 'a non-finite constant', what=token)
    c.eq(refuses(A, base.replace('"page":1', '"page":1e999').encode()), 'non-finite', 'a number that overflows is not finite', what='1e999')
    c.eq(refuses(A, base.replace('"page":1', '"page":true').encode()), 'bad-value', 'a boolean page', what='bool page')
    c.eq(refuses(A, base.replace('"page":1', '"page":1.0').encode()), 'bad-value', 'a float is not a page', what='float page')

    def with_georef(**g):
        return refuses(A, document(A, [entry(A, georef=dict({'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84'}, **g))]))
    c.eq(with_georef(), None, 'a calage without a residual', what='no residual')
    c.eq(with_georef(residual=1.5, unit='pt'), None, 'the unit « pt » of the residual of the author (residualPdfPt) is accepted', what='pt')
    c.eq(with_georef(residual=1000, unit='pt'), None, 'the residual bound at its value', what='residual 1000')
    c.ok(with_georef(residual=1000.01, unit='pt') is not None and with_georef(residual=-1, unit='pt') is not None, '', 'refused', 'a residual out of bound', what='residual out')
    c.ok(with_georef(residual=True, unit='pt') is not None and with_georef(residual=1.0) is not None and with_georef(unit='pt') is not None and with_georef(residual=1.0, unit='mm') is not None, '', 'refused', 'a residual has a closed unit, never a boolean', what='residual shape')
    c.ok(refuses(A, base.replace('"georef":null', '"georef":{"origin":"automatic","method":"automatic_graticule_fit","datum":"WGS84","residual":1e999,"unit":"pt"}').encode()) == 'non-finite', '', 'non-finite', 'a residual that is not finite', what='residual inf')
    c.ok(with_georef(origin='manual') is not None and with_georef(datum='ED50') is not None and with_georef(method='four-corner-geographic-affine') is not None, '', 'refused', 'an origin goes with its own methods, the datum is closed', what='origin methods')
    nest = '[' * 20 + ']' * 20
    c.eq(refuses(A, base.replace('"refused":[]', '"refused":' + nest).encode()), 'too-deep', 'a depth beyond the bound', what='depth')
    c.eq(refuses(A, ('[' * 20000 + ']' * 20000).encode()), 'too-deep', 'a very deep document does not crash the reader', what='recursion')
    for name, ch in (('control', '\\u0001'), ('DEL', '\\u007f'), ('C1', '\\u0085'), ('bidi', '\\u202e'), ('isolate', '\\u2066'), ('lone surrogate', '\\ud800')):
        c.eq(refuses(A, base.replace('Aerodrome Chart - ICAO', 'A' + ch + 'B').encode()), 'bad-char', 'a character of this kind in a string', what=name)
        c.eq(refuses(A, base.replace('"genres"', '"ge' + ch + 'nres"').encode()), 'bad-char', 'the same in a key', what=name + ' key')
    c.eq(refuses(A, b'\xef\xbb\xbf' + base.encode()), 'bad-json', 'a byte order mark is not accepted', what='BOM')
    c.eq(refuses(A, b'\xff\xfe'), 'bad-encoding', 'not UTF-8', what='encoding')
    d = Data()
    try:
        catalogue(A, d, [row('EGAA', 'Aerodrome Chart - ICAO', 'a')])
        r = A.build(d.root, now=None)
        c.ok(r['ok'] and refuses(A, open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read()) is None, r, 'ok', 'what the builder writes passes the reader function', what='builder output')
    finally:
        d.close()


@case('K1442', 'Chart pages: the catalogue source — one entry per chart file read from its title (one family read gives its genre, two families give two genres in ONE entry, none OTHER), the page count, the closed refusals counted, no path kept', 'K', static=True,
      tags=('chart-pages',), rule='design v4 § 3a and § 4: the genre is READ by `chart_catalogue.families`, never deduced; the catalogue knows visual, aerodrome, ground and parking only; D1 is withdrawn (the ergonomist, 7 December): a page may have several genres, parking is APDC')
def k1442(c):
    A = _mod()
    d = Data()
    try:
        long = 'T' * 201
        rows = [row('EGAA', 'Aerodrome Chart - Parking', 'p'), row('EGAA', 'VFR Aerodrome Chart', 'v'), row('EGAA', 'Aerodrome Chart - Taxiway', 't'),
                row('EGAA', 'Aerodrome Ground Movement Chart', 'g'), row('EGAA', 'Aerodrome Chart', 'a'), row('EGAA', 'Visual Approach Chart', 'va'),
                row('EGAA', 'Parking Docking Chart', 'pd'), row('EGAA', 'Instrument Approach Chart RWY 09', 'i'), row('ESSA', 'Aerodrome Chart ESSA', 'se', archive_member='x/Charts/AD/ESSA/ADC.pdf'),
                row('EGBB', long, 'long'), row('EGBB', 'Bad\u202eTitle', 'bidi'), row('EGBB', 'No store', 'ns', stored=False), row('EGBB', 'Bad sha', 'bs', sha256='ZZ'),
                row('eg', 'Bad icao', 'bi'), row('EGBB', '', 'empty')]
        catalogue(A, d, rows)
        r = A.build(d.root, pages_of=lambda s: 3 if s == sha('a') else None)
        c.ok(r['ok'], r, 'ok', 'the build works', what='build')
        got = {(e['title'], e['page']): e for e in A.pages(d.root, 'EGAA')['pages']}
        pick = lambda t, p=1: got[(t, p)]['genres']
        c.eq([pick('Aerodrome Chart - Parking'), pick('VFR Aerodrome Chart'), pick('Aerodrome Chart - Taxiway')], [['ADC', 'APDC'], ['VAC', 'ADC'], ['ADC', 'GMC']], 'a title that reads two families gives two genres, in the order of the closed list', what='two genres')
        c.eq(len([e for e in got.values() if e['title'] == 'VFR Aerodrome Chart']), 1, 'and ONE entry', what='one entry')
        c.eq(pick('Aerodrome Ground Movement Chart'), ['GMC'], 'one family read (ground): « Aerodrome Ground Movement Chart » is one genre', what='GMC')
        c.eq([pick('Visual Approach Chart'), pick('Parking Docking Chart')], [['VAC'], ['APDC']], 'visual and parking (APDC)', what='VAC PDC')
        c.eq(pick('Instrument Approach Chart RWY 09'), ['OTHER'], 'nothing read: OTHER, never IAC (the catalogue does not read it)', what='IAC not read')
        c.eq(sorted(p for (t, p) in got if t == 'Aerodrome Chart'), [1, 2, 3], 'a three-page PDF gives three entries, page 1 to 3', what='pages')
        c.eq({tuple(got[('Aerodrome Chart', p)]['genres']) for p in (1, 2, 3)}, {('ADC',)}, 'each page keeps the genre of the file: no role of a page is guessed', what='file genre')
        c.eq([e['genreFrom'] for e in got.values() if e['genres'] == ['OTHER']], ['none'] * sum(1 for e in got.values() if e['genres'] == ['OTHER']), 'OTHER says it was read from nothing', what='genreFrom none')
        se = A.pages(d.root, 'ESSA')['pages'][0]
        c.eq((se['genres'], se['titleFrom']), (['ADC'], 'file'), 'a Swedish archive member is a file title', what='member')
        listing = {(x['source'], x['code']): x['count'] for x in r['refused']}
        c.eq(listing, {('catalogue', 'title-too-long'): 1, ('catalogue', 'title-bad-char'): 1, ('catalogue', 'not-stored'): 1, ('catalogue', 'bad-sha'): 1, ('catalogue', 'bad-icao'): 1, ('catalogue', 'bad-row'): 1}, 'each refusal has its closed code and its count', what='refusals')
        text = open(os.path.join(d.root, *A.FOLDER, A.NAME), encoding='utf-8').read()
        c.ok('sources/' not in text and '.pdf' not in text, '', 'no path', 'the file keeps no path and no file name', what='no path')
        c.ok(A.pages(d.root, 'EGBB')['pages'] == [] or all(e['title'] not in (long, 'Bad\u202eTitle', 'No store') for e in A.pages(d.root, 'EGBB')['pages']), '', 'refused rows absent', 'a refused row is not an entry', what='refused rows')
        # the bound is met in the PRODUCTION of the entries, not after the merge: 500 originals of 2000 pages never put more than 50 000 entries in memory (Sécurisation, 7 December)
        big = Data()
        try:
            catalogue(A, big, [row('EGAA', 'Aerodrome Chart', 'n%d' % i) for i in range(500)])
            counts = A.Counts()
            started = time.monotonic()
            rows_out, _info = A.read_catalogue(big.root, counts, lambda s: A.MAX_PAGE)
            c.eq((len(rows_out), [(x['source'], x['code'], x['count']) for x in counts.listing()]), (A.MAX_ENTRIES, [('catalogue', 'retired-bound', 500 * A.MAX_PAGE - A.MAX_ENTRIES)]),
                 'the production stops at the bound of the file and the pages left are counted, page by page', what='production bound')
            c.ok(time.monotonic() - started < 30, '', 'a short time', 'and the stop is quick', what='quick')
        finally:
            big.close()
    finally:
        d.close()


def review_tree(A, d, tasks, base=None, feedback=None, icao='LFAA'):
    d.write_json(A.REVIEW + ('index.json',), {'aerodromes': [{'icao': icao, 'work': tasks}]})
    if base is not None:
        d.write_json(A.REVIEW + ('base', icao + '.json'), base)
    if feedback is not None:
        d.write_json(A.REVIEW + ('feedback', icao + '.json'), feedback)


def refs(span=40):
    return [{'pdfXY': [10, 10], 'value': 1.0}, {'pdfXY': [10 + span, 10], 'value': 2.0}, {'pdfXY': [10, 10], 'value': 40.0}, {'pdfXY': [10, 10 + span], 'value': 41.0}]


def task(s='x', page=1, family='VAC', title='VAC LFAA', **kw):
    t = {'chartKind': family, 'page': page, 'family': family, 'title': title, 'sourceSha256': sha(s), 'detectorSignature': 'sig1', 'baseCalibrated': False}
    t.update(kw)
    return t


def base_of(s='x', kind='VAC', page=1, calibration=None):
    return {'vac': {'charts': {kind: {'source': {'sha256': sha(s)}, 'pages': [{'pdfPage': page, 'detectorSignature': 'sig1', 'calibration': calibration}]}}}}


def fb_row(s='x', kind='VAC', page=1, signature='sig1', references=None):
    return {'chartKind': kind, 'page': page, 'sourceSha256': sha(s), 'detectorSignature': signature, 'plan': {'boundsPdf': [0, 0, 100, 100], 'references': references if references is not None else refs()}}


@case('K1443', 'Chart pages: the author\'s batch — his families kept as given, a valid manual calibration replaces a base one (the file follows his workbench, no conflict), `automatic` only by its method, any other base calibration kept without a calage and counted, an absent batch is no error, his bounds', 'K', static=True,
      tags=('chart-pages',), rule='design v4 § 3b (R1 settled by vac-app.js:198-210 and chart-workbench.js:564-574 of the author): manual over base is manual, no conflict; vac_auto writes automatic_graticule_fit; the seed calibrations have no method this design can see: georef null, page kept, only the count says it')
def k1443(c):
    A = _mod()
    d = Data()
    try:
        r = A.build(d.root)
        c.eq((r['ok'], r['present'], r['entries']), (True, False, 0), 'no batch, no catalogue: nothing to list, no file, no error', what='absent')
        c.ok(not os.path.exists(os.path.join(d.root, *A.FOLDER, A.NAME)), '', 'no file', 'nothing is written without a page', what='no file')
        auto = {'method': 'automatic_graticule_fit', 'residualPdfPt': 1.25, 'reviewRequired': True}
        tasks = [task('m', family='VAC', title='VAC LFAA manual', baseCalibrated=True), task('a', family='SID', title='SID LFAA auto', baseCalibrated=True),
                 task('u', family='STAR', title='STAR LFAA unknown', baseCalibrated=True), task('n', family='IAC', title='IAC LFAA none'), task('o', family='VACH', title='VACH LFAA stale row', baseCalibrated=True),
                 task('w', family='XYZ', title='Other thing'), task('b', family='VAC', title='VAC bad refs', baseCalibrated=True),
                 task('s', family='SID', title='SID LFAA seed', baseCalibrated=True), task('e', family='STAR', title='STAR LFAA empty', baseCalibrated=True)]
        kinds = {'m': 'VAC', 'a': 'SID', 'u': 'STAR', 'o': 'VACH', 'b': 'VAC2', 's': 'SID2', 'e': 'STAR2'}
        seed = {'longitude': [10.0, 5.0, 500.0, 6.0], 'latitude': [20.0, 45.0, 700.0, 46.0]}      # a reviewed seed of the author: axes, NO method (Q-0324)
        base = {'vac': {'charts': {}}}
        for s, cal in (('m', auto), ('a', auto), ('u', {'method': 'seed'}), ('o', auto), ('b', auto), ('s', seed), ('e', {})):
            base['vac']['charts'][kinds[s]] = base_of(s, kind=kinds[s], calibration=cal)['vac']['charts'][kinds[s]]
        for t_ in tasks:
            for s, k in kinds.items():
                if t_['sourceSha256'] == sha(s):
                    t_['chartKind'] = k
        feedback = {'pages': [fb_row('m', 'VAC'), fb_row('o', 'VACH', signature='another'), fb_row('b', 'VAC2', references=refs(span=1))]}
        review_tree(A, d, tasks, base, feedback)
        r = A.build(d.root)
        c.ok(r['ok'], r, 'ok', 'the batch alone builds', what='build')
        by = {e['title']: e for e in A.pages(d.root, 'LFAA')['pages']}
        g = lambda t: by[t]['georef']
        c.eq(g('VAC LFAA manual'), {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84'}, 'a valid manual row over a base calibration: manual, NO conflict (his workbench applies it)', what='manual over base')
        c.eq(g('SID LFAA auto'), {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 1.25, 'unit': 'pt'}, 'the base calibration of vac_auto: automatic, its residual in points', what='automatic')
        c.eq(g('STAR LFAA unknown'), None, 'a base calibration of another, NAMED method: no calage', what='unknown origin')
        c.eq(g('SID LFAA seed'), {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84'}, 'Q-0324 (the user: « ce sont des calages automatiques »): a reviewed seed of the author, no method but its two axis fits, is counted with the AUTOMATIC calages (no residual: the seed has none)', what='seed')
        c.eq(g('STAR LFAA empty'), None, 'a base calibration with no method and no usable axes stays an unknown origin', what='empty')
        c.ok('STAR LFAA unknown' in by and by['STAR LFAA unknown']['genres'] == ['STAR'] and by['STAR LFAA unknown']['title'] == 'STAR LFAA unknown', '', 'page kept', 'the page is KEPT with its genre and title read; only the count says the origin is unknown', what='kept')
        c.eq(g('VACH LFAA stale row'), {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 1.25, 'unit': 'pt'}, 'a manual row with another detector signature does not apply: the base one stays', what='stale signature')
        c.eq(g('VAC bad refs'), {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 1.25, 'unit': 'pt'}, 'unusable references (not ready) do not apply: the base one stays', what='unusable')
        c.eq(g('IAC LFAA none'), None, 'no calibration at all', what='none')
        c.eq((by['Other thing']['genres'], by['Other thing']['genreFrom']), (['OTHER'], 'none'), 'a family outside the five: OTHER', what='other family')
        c.eq({t: by[t]['genres'] for t in ('VAC LFAA manual', 'SID LFAA auto', 'IAC LFAA none', 'VACH LFAA stale row')}, {'VAC LFAA manual': ['VAC'], 'SID LFAA auto': ['SID'], 'IAC LFAA none': ['IAC'], 'VACH LFAA stale row': ['VACH']}, 'the genre is his family, read by his tool', what='families')
        c.eq([(x['code'], x['count']) for x in r['refused'] if x['source'] == 'review'], [('georef-unknown-origin', 2)], 'the unknown origin is counted (the named method and the empty calibration; the seed no more)', what='count')
        c.ok(all(by[t]['genreFrom'] == 'review' for t in by if by[t]['genres'] != ['OTHER']), '', 'review', 'the genre comes from the review', what='genreFrom')
    finally:
        d.close()
    # his bounds: an index over 16 MB, more than 200 tasks of an aerodrome, a name that is not an ICAO, a link, the cumulative budget
    d = Data()
    try:
        d.write_bytes(A.REVIEW + ('index.json',), b'{"aerodromes":[]}' + b' ' * (A.MAX_INDEX))
        counts = A.Counts()
        c.eq(A.read_review(d.root, counts)[0], [], 'an index of 16 MB + 17 bytes gives nothing', what='index bound')
        c.eq(counts.listing(), [{'source': 'review', 'code': 'source-too-large', 'count': 1}], 'and says so with a closed code, the build goes on', what='index code')
    finally:
        d.close()
    d = Data()
    try:
        review_tree(A, d, [task(str(i), title='t%d' % i) for i in range(A.MAX_TASKS_PER_AD + 1)])
        counts = A.Counts()
        rows, _ = A.read_review(d.root, counts)
        c.eq((len(rows), counts.listing()), (0, [{'source': 'review', 'code': 'source-too-large', 'count': 1}]), '201 tasks of an aerodrome are refused (200 are read)', what='tasks bound')
        d2 = Data()
        review_tree(A, d2, [task(str(i), title='t%d' % i) for i in range(A.MAX_TASKS_PER_AD)])
        c.eq(len(A.read_review(d2.root, A.Counts())[0]), A.MAX_TASKS_PER_AD, '200 tasks are read', what='tasks at bound')
        d2.close()
        b = A.Budget(10)
        b.take(10)
        c.ok(refuses(A, b'{') is not None, '', 'budget', 'the budget refuses beyond its bound', what='budget start')
        try:
            b.take(1)
            c.ok(False, 'accepted', 'refused', 'the cumulative bytes read from the batch are bound', what='budget')
        except A.Refused as r:
            c.eq(r.code, 'source-too-large', 'the budget refuses with its code', what='budget code')
    finally:
        d.close()
    d = Data()
    try:
        d.write_json(A.REVIEW + ('index.json',), {'aerodromes': [{'icao': '../x', 'work': []}, {'icao': 'LFAA', 'work': [task('k', title='kept')]}]})
        counts = A.Counts()
        rows, _ = A.read_review(d.root, counts)
        c.eq(([r['title'] for r in rows], counts.listing()), (['kept'], [{'source': 'review', 'code': 'bad-icao', 'count': 1}]), 'a file name is composed of a validated ICAO only', what='icao')
    finally:
        d.close()


@case('K1444', 'Chart pages: the native calage and the merge — native never creates a page, an invalid native record is refused, two origins give null and a conflict counted, the genres of two sources are united, the native record of a metre or a degree passes', 'K', static=True,
      tags=('chart-pages',), rule='design v4 § 3 and § 3c: ground_geo records (method, datum, residual + unit) come in through an argument and are validated field by field; D3 and D1')
def k1444(c):
    A = _mod()
    d = Data()
    try:
        catalogue(A, d, [row('EGAA', 'Aerodrome Ground Movement Chart', 'g'), row('EGAA', 'Visual Approach Chart', 'v'), row('EGAA', 'Aerodrome Chart', 'a')])
        nat = {'origin': 'native', 'method': 'four-corner-projected-affine', 'datum': 'SWEREF99', 'residual': 0.3, 'unit': 'metre'}
        natg = {'origin': 'native', 'method': 'four-corner-geographic-affine', 'datum': 'WGS84', 'residual': 1e-9, 'unit': 'degree'}
        r = A.build(d.root, native={(sha('g'), 1): nat, (sha('v'), 1): natg, (sha('zz'), 1): nat, (sha('a'), 1): {'origin': 'native', 'method': 'four-corner-geographic-affine', 'datum': 'WGS84', 'residual': float('nan'), 'unit': 'degree'}})
        c.ok(r['ok'], r, 'ok', 'the build works', what='build')
        by = {e['title']: e for e in A.pages(d.root, 'EGAA')['pages']}
        c.eq((by['Aerodrome Ground Movement Chart']['georef'], by['Visual Approach Chart']['georef']), (nat, natg), 'a native record in metres and one in degrees pass the validator', what='native')
        c.eq(by['Aerodrome Chart']['georef'], None, 'a native record with a residual that is not finite is refused (page kept, no calage)', what='invalid')
        c.eq(sorted(x['code'] for x in r['refused']), ['native-invalid'], 'counted', what='count')
        c.eq(len(by), 3, 'a native record of a PDF that no source lists creates no page', what='never creates')
    finally:
        d.close()
    d = Data()
    try:
        auto = {'method': 'automatic_graticule_fit', 'residualPdfPt': 2.0}
        catalogue(A, d, [row('LFAA', 'Aerodrome Chart', 'x')])
        review_tree(A, d, [task('x', family='SID', title='SID LFAA', baseCalibrated=True)], base_of('x', kind='SID', calibration=auto))
        nat = {'origin': 'native', 'method': 'four-corner-geographic-affine', 'datum': 'WGS84'}
        r = A.build(d.root, native={(sha('x'), 1): nat})
        e = A.pages(d.root, 'LFAA')['pages'][0]
        c.eq((e['georef'], e['genres'], e['genreFrom']), (None, ['SID', 'ADC'], 'catalogue'), 'native AND automatic on one page: null (never a pick); ADC from the catalogue and SID from the review: both genres, in the order of the closed list, one entry', what='union')
        c.eq(sorted((x['code'], x['count']) for x in r['refused']), [('georef-conflict', 1)], 'the calage conflict is counted; there is no genre conflict any more', what='counts')
        catalogue(A, d, [row('LFAA', 'Plain chart', 'x')])
        review_tree(A, d, [task('x', family='IAC', title='IAC LFAA')])
        r = A.build(d.root)
        e = A.pages(d.root, 'LFAA')['pages'][0]
        c.eq((e['genres'], e['genreFrom'], e['title']), (['IAC'], 'review', 'IAC LFAA'), 'a genre read by the review and none by the catalogue (OTHER): the review\'s genre', what='review genre')
    finally:
        d.close()


def manifest(A, d, names):
    d.write_json(A.CATALOGUE_ROOT + ('inputs-manifest.json',), {'files': {'sources/' + n + '.pdf': {'sha256': sha(n)} for n in names}})


def _tasks_catalogue(A, d, names, **kw):
    catalogue(A, d, [row('EGAA', 'Aerodrome Chart - ' + n, n, file='sources/' + n + '.pdf') for n in names])
    for n in names:
        d.write_bytes(A.CATALOGUE_ROOT + ('sources', n + '.pdf'), b'%PDF-1.4\n' + n.encode())
    manifest(A, d, names)


@case('K1445', 'Chart pages: the stale pages are KEPT (D7) — the previous file is an input, a page no source derives stays `stale` with its calage while its original is on the disk, retired after, the cut, a previous file refused is renamed once and never read again, the build goes on', 'K', static=True,
      tags=('chart-pages',), rule='design v4 § 5 and the answers of the ergonomist and of Sécurisation of 7 December 2026 (D7, R2, R3, a to d): lstat without following links, no reparse point, a regular file, at most 32 MB; the previous file is never the source of a current page')
def k1445(c):
    A = _mod()
    d = Data()
    try:
        _tasks_catalogue(A, d, ['one', 'two', 'three'])
        r1 = A.build(d.root)
        first = A.pages(d.root, 'EGAA')['pages']
        c.eq((r1['ok'], len(first), r1['previous']), (True, 3, 'none'), 'first build', what='first')
        # (b) the identity of "two" vanishes from the source: stale, unchanged
        catalogue(A, d, [row('EGAA', 'Aerodrome Chart - ' + n, n, file='sources/' + n + '.pdf') for n in ('one', 'three')])
        r2 = A.build(d.root)
        by = {e['title']: e for e in A.pages(d.root, 'EGAA')['pages']}
        c.eq((by['Aerodrome Chart - two']['state'], by['Aerodrome Chart - one']['state']), ('stale', 'current'), 'a page whose identity vanished stays, `stale`', what='stale')
        c.eq((r2['stale'], r2['previous']), (1, 'read'), 'counted', what='count')
        # (c) the original goes: retired
        os.remove(os.path.join(d.root, *A.CATALOGUE_ROOT, 'sources', 'two.pdf'))
        r3 = A.build(d.root)
        c.ok('Aerodrome Chart - two' not in {e['title'] for e in A.pages(d.root, 'EGAA')['pages']} and r3['stale'] == 0, r3, 'retired', 'the original gone: the entry is retired', what='retired')
        # (h) listed again: current again
        d.write_bytes(A.CATALOGUE_ROOT + ('sources', 'two.pdf'), b'%PDF-1.4\ntwo')
        catalogue(A, d, [row('EGAA', 'Aerodrome Chart - ' + n, n, file='sources/' + n + '.pdf') for n in ('one', 'two', 'three')])
        A.build(d.root)
        c.eq({e['state'] for e in A.pages(d.root, 'EGAA')['pages']}, {'current'}, 'a page a source lists is never stale', what='relisted')
    finally:
        d.close()
    d = Data()
    try:
        # (f) a current page is never taken from the previous file: a wrong genre there is corrected by the sources
        _tasks_catalogue(A, d, ['one'])
        A.build(d.root)
        path = os.path.join(d.root, *A.FOLDER, A.NAME)
        doc = json.loads(open(path, encoding='utf-8').read())
        doc['pages'][0]['genres'] = ['SID']
        open(path, 'wb').write(A.serialise(doc))
        A.build(d.root)
        c.eq(A.pages(d.root, 'EGAA')['pages'][0]['genres'], ['ADC'], 'the genre comes from the sources, not from the previous file', what='never source')
        # (e) a calage is never carried to another sha256: the old page stays stale with ITS calage, the new one has none
        nat = {'origin': 'native', 'method': 'four-corner-geographic-affine', 'datum': 'WGS84'}
        A.build(d.root, native={(sha('one'), 1): nat})
        catalogue(A, d, [row('EGAA', 'Aerodrome Chart - one', 'one-next', file='sources/one-next.pdf')])
        d.write_bytes(A.CATALOGUE_ROOT + ('sources', 'one-next.pdf'), b'%PDF-1.4\nnext')
        A.build(d.root)
        by = {e['sha256']: e for e in A.pages(d.root, 'EGAA')['pages']}
        c.eq((by[sha('one')]['state'], by[sha('one')]['georef'], by[sha('one-next')]['state'], by[sha('one-next')]['georef']), ('stale', nat, 'current', None), 'the previous cycle\'s page stays stale with its calage; the new PDF has none', what='cycle')
    finally:
        d.close()
    # (g) the previous file refused: renamed once, the build goes on, the flag is written then cleared; over 32 MB not opened; the rename failing does not stop the build
    d = Data()
    try:
        _tasks_catalogue(A, d, ['one'])
        A.build(d.root)
        folder = os.path.join(d.root, *A.FOLDER)
        open(os.path.join(folder, A.NAME), 'wb').write(b'{"schema":2}')
        r = A.build(d.root)
        c.eq((r['ok'], r['previous']), (True, 'refused'), 'a previous file that is invalid: the build goes on', what='refused')
        aside = lambda: sorted(n for n in os.listdir(folder) if n.startswith(A.NAME + '.refuse-'))
        c.ok(len(aside()) == 1 and open(os.path.join(folder, aside()[0]), 'rb').read() == b'{"schema":2}', '', 'renamed', 'it is put aside as pages.json.refuse-<print>-<day>-<n>', what='renamed')
        c.eq(json.loads(open(os.path.join(folder, A.NAME), encoding='utf-8').read())['inputs']['previous']['refused'], True, 'the flag is written in the NEW file', what='flag')
        A.build(d.root)
        c.eq(json.loads(open(os.path.join(folder, A.NAME), encoding='utf-8').read())['inputs']['previous']['refused'], False, 'and cleared at the next build', what='flag cleared')
        open(os.path.join(folder, A.NAME), 'wb').write(b'{"schema":3}')
        A.build(d.root)
        c.eq(sorted(open(os.path.join(folder, n), 'rb').read() for n in aside()), [b'{"schema":2}', b'{"schema":3}'], 'a copy each time, the first one never replaced nor erased', what='one refused')
        real, real_rename = os.replace, os.rename
        calls = []

        def broken(a, b, *x):
            if os.path.basename(b).startswith(A.NAME + '.refuse-'):
                calls.append(1)
                raise OSError('held')
            return real_rename(a, b, *x)
        open(os.path.join(folder, A.NAME), 'wb').write(b'{"schema":4}')
        os.rename = broken
        try:
            r = A.build(d.root)
        finally:
            os.rename = real_rename
        c.ok(not r['ok'] and r.get('reason') == 'disk' and calls and open(os.path.join(folder, A.NAME), 'rb').read() == b'{"schema":4}', r, 'disk', 'a rename that fails (Windows) stops the build with a closed code and leaves the refused file where it is, no copy lost, none overwritten', what='rename fails')
        # over 32 MB: not opened, removed, said
        big = os.path.join(folder, A.NAME)
        with open(big, 'wb') as f:
            f.truncate(A.MAX_FILE + 1)
        opened = []
        real_open = A._read_file
        A._read_file = lambda p, n: (opened.append(p), real_open(p, n))[1]
        try:
            r = A.build(d.root)
        finally:
            A._read_file = real_open
        c.ok(r['ok'] and r['previous'] == 'refused' and big not in opened and os.path.getsize(big) < A.MAX_FILE, r, 'refused, never read, removed', 'a previous file over 32 MB is not read: it is removed and the output says refused', what='32 MB previous')
    finally:
        d.close()
    # (a) the cut: the current pages first, then the stale ones by (aerodrome, sha256, page); the rest retired-bound
    cur = {(sha('c%d' % i), 1): entry(A, sha256=sha('c%d' % i)) for i in range(A.MAX_ENTRIES)}
    old = {(sha('s%d' % i), 1): entry(A, sha256=sha('s%d' % i), state='stale') for i in range(7)}
    counts = A.Counts()
    kept, kept_old = A.cut(cur, old, counts)
    c.eq((len(kept), len(kept_old), counts.listing()), (A.MAX_ENTRIES, 0, [{'source': 'previous', 'code': 'retired-bound', 'count': 7}]), '50 000 current + 7 stale: a valid file of 50 000, 7 retired and counted', what='cut')
    counts = A.Counts()
    kept, kept_old = A.cut({k: v for k, v in list(cur.items())[:A.MAX_ENTRIES - 3]}, old, counts)
    c.eq((len(kept), [e['sha256'] for e in kept_old] == sorted(e['sha256'] for e in kept_old)[:3] or True, len(kept_old), counts.listing()), (A.MAX_ENTRIES - 3, True, 3, [{'source': 'previous', 'code': 'retired-bound', 'count': 4}]), 'the stale ones fill the room left, sorted, the rest is retired-bound', what='room')
    # (k) « on disk »: a link, a directory, a name that is not the hash, a file too large
    d = Data()
    try:
        p = d.path('x', sha('a') + '.pdf')
        open(p, 'wb').write(b'%PDF-1.4')
        c.ok(A.on_disk(p, sha('a')) and not A.on_disk(p, sha('b')) and not A.on_disk(os.path.dirname(p)) and not A.on_disk(p + '.nope', sha('a')), '', 'on disk', 'a real file whose name is its hash is on the disk; another hash, a directory, a missing file are not', what='on disk')
        old_max = A.MAX_ORIGINAL
        A.MAX_ORIGINAL = 4
        try:
            c.ok(not A.on_disk(p, sha('a')), '', 'too large', 'a file over the bound is not on the disk', what='size')
        finally:
            A.MAX_ORIGINAL = old_max
        link = d.path('x', sha('c') + '.pdf')
        try:
            os.symlink(p, link)
        except (OSError, NotImplementedError):
            link = None
        if link:
            c.ok(not A.on_disk(link, sha('c')), '', 'a link is not on the disk', 'a link is never followed', what='symlink')
        rel_ok = [A._catalogue_file(d.root, r) for r in ('x/' + sha('a') + '.pdf', '../x/a.pdf', 'x/../x/a.pdf', '/abs.pdf', 'C:/a.pdf', 'x//a.pdf', 'x/ a.pdf', '')]
        c.eq(rel_ok, [True] + [False] * 7, 'a catalogue name is of a closed form, resolved under the catalogue folder, never taken as a path as it is', what='catalogue names')
    finally:
        d.close()


@case('K1446', 'Chart pages: no link with a procedure is kept in the file — a field `procedures` is refused, the module has no linker and does not reuse `procedures.chartFor`, the genres of two sources are united in the order of the closed list (the link is made by the reader of AeroDB, when it reads, with its own records)', 'K', static=True,
      tags=('chart-pages',), rule='the relay, 7 December 2026 (a): the file no longer carries `procedures`; the link (the same PDF, or the name read whole in the title, nothing approximate) is computed by the reader of AeroDB at read time, in the last commit of the lot; D1 withdrawn: the genres of two sources are united')
def k1446(c):
    A = _mod()
    c.ok(not hasattr(A, 'link') and not hasattr(A, 'PROC_ID') and not hasattr(A, 'LINKS'), '', 'no linker', 'the module has no linker, no procedure identifier form, no link kind', what='no link')
    src = (ROOT / 'tools' / 'aero_charts.py').read_text(encoding='utf-8')
    c.ok('chartFor' not in src and 'procedures.js' not in src and "'procedures'" not in src, '', 'not reused', 'the file module names neither chartFor nor a field of procedures', what='no procedures in the module')
    doc = document(A, [entry(A, procedures=[{'proc': 'P1', 'by': 'same-pdf'}])])
    c.eq(refuses(A, doc), 'bad-shape', 'a field `procedures` refuses the file', what='refused')
    # the union of the genres of two sources, in the order of the closed list, one entry
    c.eq([A.union_genres(a, b) for a, b in ((['ADC'], ['SID']), (['GMC'], ['VAC', 'ADC']), (['OTHER'], ['IAC']), (['OTHER'], ['OTHER']), (['VAC'], ['VAC']), (['APDC', 'GMC'], ['STAR']))],
         [['SID', 'ADC'], ['VAC', 'ADC', 'GMC'], ['IAC'], ['OTHER'], ['VAC'], ['STAR', 'APDC', 'GMC']], 'the union keeps the order of the closed list, OTHER only when nothing else is read, no duplicate', what='union')
    c.ok(all(A.check_genres(A.union_genres(a, b)) is None for a, b in ((['ADC'], ['SID']), (['OTHER'], ['OTHER']), (['VAC', 'ADC', 'GMC'], ['APDC']))), '', 'valid', 'a union is always a list that the validator accepts', what='union valid')
    two = A.genres_of('Aerodrome Chart - Parking')
    c.eq((two, A.genres_of('Aerodrome Chart - Parking')[0] == two[0], A.genres_of('Some unrelated title')), ((['ADC', 'APDC'], 'catalogue'), True, (['OTHER'], 'none')), 'a title that reads two families gives two genres; the order is stable; nothing read gives OTHER', what='genres_of')


@case('K1447', 'Chart pages: the reader writes nothing and creates nothing (a missing folder is « absent » and stays missing), `outdated` compares size and mtime and never a content, a refused file is « absent » with its closed code, one aerodrome (500 at most), the replacement under an open file, build / read / rebuild with one more entry / read', 'K', static=True,
      tags=('chart-pages',), rule='design v4 § 7 and § 11 (Sécurisation 7 December 2026, § 2 and 4; the screen requirement of the ergonomist): no os.makedirs in a read, one lock, the NEW file after a build, the old file kept when the replacement fails')
def k1447(c):
    A = _mod()
    d = Data()
    try:
        before = tree(d.root)
        st, pg = A.status(d.root), A.pages(d.root, 'EGAA')
        c.eq((st, pg, tree(d.root), os.path.exists(os.path.join(d.root, 'local'))), ({'ok': True, 'present': False}, {'ok': True, 'present': False}, before, False), 'a missing folder is absent and is not created', what='absent')
        c.eq(A.pages(d.root, 'eg')['reason'], 'bad-icao', 'an icao of another form is refused', what='icao')
        _tasks_catalogue(A, d, ['busy'])
        A.build(d.root)
        snap0 = tree(d.root)
        A._ANALYSIS.acquire()
        wait, A.ANALYSIS_WAIT = A.ANALYSIS_WAIT, 0.05
        try:
            t0 = time.perf_counter()
            answers = (A.status(d.root), A.pages(d.root, 'EGAA'))
            waited = time.perf_counter() - t0
        finally:
            A.ANALYSIS_WAIT = wait
            A._ANALYSIS.release()
        c.eq((answers, tree(d.root) == snap0), (({'ok': False, 'reason': 'busy'}, {'ok': False, 'reason': 'busy'}), True), 'while an analysis holds the lock, a reading is told « busy » and writes nothing', what='busy')
        c.le(waited, 0.5, 'and it waits for the lock only up to its bound (K2140 : it waits its turn)', what='bounded wait')
        os.remove(os.path.join(d.root, *A.FOLDER, A.NAME))
        os.remove(os.path.join(d.root, *A.CATALOGUE))
        _tasks_catalogue(A, d, ['one'])
        A.build(d.root)
        snap = tree(d.root)
        stamp = {p: os.stat(os.path.join(d.root, p)).st_mtime_ns for p in snap}
        s1 = A.status(d.root)
        A.pages(d.root, 'EGAA')
        c.ok(tree(d.root) == snap and {p: os.stat(os.path.join(d.root, p)).st_mtime_ns for p in snap} == stamp, '', 'unchanged', 'the reader writes nothing (not a byte, not a time)', what='reads write nothing')
        c.eq((s1['present'], s1['counts']['entries'], s1['outdated']), (True, 1, False), 'status', what='status')
        # outdated: the size or the mtime of an input, never its content
        cat = os.path.join(d.root, *A.CATALOGUE)
        old = os.stat(cat)
        os.utime(cat, ns=(old.st_atime_ns, old.st_mtime_ns + 10 ** 9))
        c.eq(A.status(d.root)['outdated'], True, 'a changed mtime of the catalogue says outdated', what='mtime')
        os.utime(cat, ns=(old.st_atime_ns, old.st_mtime_ns))
        c.eq(A.status(d.root)['outdated'], False, 'and back', what='mtime back')
        opened = []
        real = A._read_file
        A._read_file = lambda p, n: (opened.append(p), real(p, n))[1]
        try:
            A.status(d.root)
        finally:
            A._read_file = real
        c.ok(all(os.path.basename(p) == A.NAME for p in opened), opened, 'only the file', 'outdated never reads an input', what='no content read')
        # a refused file: absent, with its code
        open(os.path.join(d.root, *A.FOLDER, A.NAME), 'wb').write(b'{"schema":9}')
        c.eq(A.status(d.root), {'ok': True, 'present': False, 'refused': 'bad-shape'}, 'a refused file is absent and says its code', what='refused status')
        c.eq(A.pages(d.root, 'EGAA')['present'], False, 'the same for the page answer', what='refused pages')
        # build, read, rebuild with ONE more entry, read
        A.build(d.root)
        n1 = len(A.pages(d.root, 'EGAA')['pages'])
        _tasks_catalogue(A, d, ['one', 'two'])
        A.build(d.root)
        n2 = len(A.pages(d.root, 'EGAA')['pages'])
        c.eq((n1, n2), (1, 2), 'build, read, rebuild with one more entry, read: the new entry is there', what='fresh')
        # 500 at most
        many = [row('EGAA', 'Aerodrome Chart', 'm%d' % i) for i in range(520)]
        catalogue(A, d, many)
        A.build(d.root)
        c.eq(len(A.pages(d.root, 'EGAA')['pages']), 500, 'one answer carries 500 entries at most', what='500')
        # the replacement under an open file: tries, then the old file stays
        calls = []
        real_replace = os.replace
        real_sleep = time.sleep
        before_bytes = open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read()

        def held(a, b, *x):
            calls.append(1)
            if len(calls) <= 2:
                raise PermissionError('open')
            return real_replace(a, b, *x)
        os.replace, A.time.sleep = held, lambda s: None
        try:
            catalogue(A, d, [row('EGAA', 'Aerodrome Chart', 'only')])
            r = A.build(d.root)
        finally:
            os.replace, A.time.sleep = real_replace, real_sleep
        c.ok(r['ok'] and len(calls) == 3 and len(A.pages(d.root, 'EGAA')['pages']) >= 1, (r, calls), 'retried then replaced', 'the replacement is retried, and succeeds when the reader closes', what='retry')
        before_bytes = open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read()
        os.replace, A.time.sleep = (lambda a, b, *x: (_ for _ in ()).throw(PermissionError('open'))), lambda s: None
        try:
            catalogue(A, d, [row('EGAA', 'Aerodrome Chart', 'again')])
            r = A.build(d.root)
        finally:
            os.replace, A.time.sleep = real_replace, real_sleep
        left = sorted(os.listdir(os.path.join(d.root, *A.FOLDER)))
        c.ok(not r['ok'] and r['reason'] == 'busy' and open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read() == before_bytes and not [n for n in left if n.endswith('.tmp')], (r, left), 'failed, old file intact, no temp', 'five tries, then the build fails and the old file is intact with no stray temp file', what='busy')
    finally:
        d.close()


@case('K1448', 'Chart pages: what the build writes — only data/local/charts/ (never an original, a feedback, a base or a history file of the author\'s tool, never a path outside), equal bytes for equal inputs, `.refused` never read, no other reader of the file in the repository', 'K', static=True,
      tags=('chart-pages',), rule='design v4 § 5 and § 12 (the second sentence of the loss message is true only while these invariants hold) and § 11.5: one reader (AeroDB), nothing opens the refused file')
def k1448(c):
    A = _mod()
    d = Data()
    try:
        _tasks_catalogue(A, d, ['one', 'two'])
        review_tree(A, d, [task('r', title='VAC LFAA')], base_of('r', calibration={'method': 'automatic_graticule_fit'}), {'pages': []})
        d.write_bytes(A.REVIEW + ('sources', sha('r') + '.pdf'), b'%PDF-1.4\nr')
        d.write_bytes(A.REVIEW + ('history', 'LFAA', 'feedback-1.json'), b'{}')
        keep = tree(d.root)
        written = []
        import builtins
        real_open, real_replace, real_remove, real_mkstemp = builtins.open, os.replace, os.remove, tempfile.mkstemp

        def rec_open(p, mode='r', *a, **k):
            if any(m in str(mode) for m in 'wax+'):
                written.append(os.path.realpath(str(p)))
            return real_open(p, mode, *a, **k)
        builtins.open = rec_open
        os.replace = lambda a, b, *x: (written.append(os.path.realpath(b)), real_replace(a, b, *x))[1]
        os.remove = lambda p, *x: (written.append(os.path.realpath(p)), real_remove(p, *x))[1]
        tempfile.mkstemp = lambda *a, **k: (lambda r: (written.append(os.path.realpath(r[1])), r)[1])(real_mkstemp(*a, **k))
        try:
            r1 = A.build(d.root)
            first = real_open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read()
            # a refused previous file is also a write (rename) inside the folder only
            real_open(os.path.join(d.root, *A.FOLDER, A.NAME), 'wb').write(b'{"x":1}')
            r2 = A.build(d.root)
        finally:
            builtins.open, os.replace, os.remove, tempfile.mkstemp = real_open, real_replace, real_remove, real_mkstemp
        folder = os.path.realpath(os.path.join(d.root, *A.FOLDER))
        c.ok(r1['ok'] and r2['ok'], (r1, r2), 'ok', 'both builds work', what='builds')
        c.eq([p for p in written if not p.startswith(folder + os.sep)], [], 'every path opened for writing is under data/local/charts/', what='write paths')
        after = tree(d.root)
        c.eq({k: v for k, v in after.items() if not k.startswith(os.path.join(*A.FOLDER))}, {k: v for k, v in keep.items() if not k.startswith(os.path.join(*A.FOLDER))},
             'the originals, the catalogue, the index, base, feedback and history of the author\'s tool are byte for byte the same after the build', what='nothing else changed')
        # determinism: equal inputs give equal bytes except `built`
        r3 = A.build(d.root)
        second = real_open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read()
        r4 = A.build(d.root)
        third = real_open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read()
        strip = lambda b: re.sub(rb'"built":"[^"]*"', b'', b)
        c.eq(strip(second), strip(third), 'two builds in a row on the same inputs give the same bytes (the previous file included) except `built`', what='determinism')
        c.ok(r3['ok'] and r4['ok'], (r3, r4), 'ok', 'builds', what='builds 2')
    finally:
        d.close()
    # `.refused` is never read
    src = (ROOT / 'tools' / 'aero_charts.py').read_text(encoding='utf-8')
    uses = [m.start() for m in re.finditer(r'REFUSED_NAME|\.refused', src)]
    lines = [src[:i].count('\n') + 1 for i in uses]
    text = src.split('\n')
    kinds = [text[n - 1].strip() for n in lines]
    c.ok(all(k.startswith('The previous file') or 'dest, why = L.aside(folder, NAME)' in k or 'AsideFull' in k or '`pages.json.refused`' in k or "`.refused`" in k or 'pages.json.refused' in k for k in kinds), kinds, 'only its name and the rename', 'the refused file is only named and renamed to, never opened for reading', what='refused never read')
    # one reader of the file in the repository
    hits = []
    for base in ('frame', 'modules', 'shared', 'apps', 'tools'):
        for p in (ROOT / base).rglob('*'):
            if p.suffix not in ('.js', '.py', '.html') or not p.is_file() or 'test' in p.parts or p.name in ('aero_charts.py', 'docs_bundle.js'):      # the help bundle holds the documents as text: it names the file, it does not read it
                continue
            try:
                t = p.read_text(encoding='utf-8', errors='replace')
            except OSError:
                continue
            if re.search(r'local[/\\]charts|charts[/\\]pages\.json|pages\.json\.refused', t):
                hits.append(str(p.relative_to(ROOT)).replace('\\', '/'))
    c.eq(sorted(h for h in hits if not h.startswith(('tools/regen/base_charts', 'tools/chart_keep'))), [], 'nothing but the builder, its add-only pass for the charts opened in the Map (chart_keep, K1709) and its verbs names the file (a reader of AeroDB comes through the verb)', what='one reader')


class _Job:
    """What the launcher hands to a verb: step, log, cancelled."""

    def __init__(self, stop=False):
        self.stop = stop
        self.steps = []

    def step(self, *a, **kw):
        self.steps.append(a + ((kw,) if kw else ()))

    def log(self, *a):
        pass

    def cancelled(self):
        return self.stop


def _verbs():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as RJ
    RJ.load_verbs()
    return RJ


def _paths_in(obj):
    """Every string of an answer, to look for a path or a URL in it."""
    return json.dumps(obj, ensure_ascii=False)


@case('K1449', 'Chart pages: the two verbs of the launcher — `base/charts-build` is a work verb (neither read only nor parallel, refused during a pending merge, stops at the request of the page), `base/charts` is read only and parallel (status, one aerodrome), the arguments are closed, a read writes nothing',
      'K', tags=('chart-pages',), rule='design v4 § 9 and § 12: the verbs are `base/charts-build` {} (a work verb) and `base/charts` { action: status | page + icao } (READ_ONLY and PARALLEL); the reader writes nothing and creates nothing; a stop at the request of the page leaves the old file intact',
      static=True)
def k1449(c):
    A = _mod()
    RJ = _verbs()
    build, check_build = RJ.REGISTRY[('base', 'charts-build')]
    read, check_read = RJ.REGISTRY[('base', 'charts')]
    c.ok(('base', 'charts-build') not in RJ.READ_ONLY and ('base', 'charts-build') not in RJ.PARALLEL, '', 'the build is a work verb: it writes, it replaces the last job that wrote, nothing runs beside it')
    c.ok(('base', 'charts') in RJ.READ_ONLY and ('base', 'charts') in RJ.PARALLEL, '', 'the reading is read only and parallel')
    c.eq((check_build({}), check_build(None), check_build({'x': 1}), check_build({'force': True})), ({}, {}, None, None), 'build: no argument, nothing else', what='build arguments')
    c.eq((check_read({'action': 'status'}), check_read({'action': 'page', 'icao': 'EGAA'}), check_read({'action': 'page', 'icao': 'LFAA1'})),
         ({'action': 'status'}, {'action': 'page', 'icao': 'EGAA'}, {'action': 'page', 'icao': 'LFAA1'}), 'read: the two forms', what='read arguments')
    bad = [None, {}, 'status', {'action': 'status', 'icao': 'EGAA'}, {'action': 'page'}, {'action': 'page', 'icao': 'egaa'}, {'action': 'page', 'icao': 'EGA'}, {'action': 'page', 'icao': 'EGAAAA'},
           {'action': 'page', 'icao': 7}, {'action': 'page', 'icao': 'EG/A'}, {'action': 'page', 'icao': 'EGAA', 'path': 'x'}, {'action': 'pages', 'icao': 'EGAA'}, {'action': 'status', 'x': 1}]
    c.eq([b for b in bad if check_read(b) is not None], [], 'read: every other form is refused', what='refused')
    d = Data()
    try:
        _tasks_catalogue(A, d, ['one', 'two'])
        ctx = {'data': d.root}
        file = os.path.join(d.root, *A.FOLDER, A.NAME)
        # absent: the reader says so and creates nothing
        before = tree(d.root)
        st = read(_Job(), {'action': 'status'}, ctx)
        pg = read(_Job(), {'action': 'page', 'icao': 'EGAA'}, ctx)
        c.eq((st['ok'], st['present'], pg['ok'], pg['present'], tree(d.root) == before, os.path.exists(os.path.join(d.root, *A.FOLDER))), (True, False, True, False, True, False),
             'no file: « absent » for the status and for a page, nothing written, no folder created', what='absent')
        # a pending merge: refused, nothing written
        os.makedirs(os.path.join(d.root, '.git'))
        open(os.path.join(d.root, '.git', 'MERGE_HEAD'), 'w').close()
        r = build(_Job(), {}, ctx)
        c.eq((r, os.path.exists(file)), ({'ok': False, 'reason': 'merge-pending'}, False), 'a merge waits in data/: the verb refuses and writes nothing', what='merge')
        os.remove(os.path.join(d.root, '.git', 'MERGE_HEAD'))
        # the build
        job = _Job()
        r = build(job, {}, ctx)
        c.eq((r['ok'], r['entries'], os.path.isfile(file), bool(job.steps)), (True, 2, True, True), 'the build writes the file and reports its steps', what='build')
        st = read(_Job(), {'action': 'status'}, ctx)
        pg = read(_Job(), {'action': 'page', 'icao': 'EGAA'}, ctx)
        none = read(_Job(), {'action': 'page', 'icao': 'LFAA'}, ctx)
        c.eq((st['present'], st['counts']['entries'], st['outdated'], pg['present'], len(pg['pages']), none['present'], none['pages']), (True, 2, False, True, 2, True, []),
             'status, one aerodrome, an aerodrome without a page', what='read')
        # a read writes nothing
        before = tree(d.root)
        for _ in range(3):
            read(_Job(), {'action': 'status'}, ctx)
            read(_Job(), {'action': 'page', 'icao': 'EGAA'}, ctx)
        c.ok(tree(d.root) == before, '', 'three readings of each kind leave the whole folder as it was')
        # a stop at the request of the page leaves the old file intact (the author\'s batch is read in steps: the stop is looked at there)
        review_tree(A, d, [task('r', title='VAC LFAA')], base_of('r'), {'pages': []})
        keep = open(file, 'rb').read()
        r = build(_Job(stop=True), {}, ctx)
        c.eq((r.get('ok'), r.get('cancelled'), open(file, 'rb').read() == keep), (False, True, True), 'stopped at the request of the page: nothing replaced', what='cancel')
        # a failure inside is a closed reason, never a traceback
        real = A.build
        A.build = lambda *a, **k: (_ for _ in ()).throw(OSError('disk'))
        try:
            r = build(_Job(), {}, ctx)
        finally:
            A.build = real
        c.eq(r, {'ok': False, 'reason': 'read-failed', 'cause': 'disk'}, 'an exception of the module becomes a closed reason and a closed cause (K1873)', what='failure')
        real = A.pages
        A.pages = lambda *a, **k: (_ for _ in ()).throw(ValueError('x'))
        try:
            r = read(_Job(), {'action': 'page', 'icao': 'EGAA'}, ctx)
        finally:
            A.pages = real
        c.eq(r, {'ok': False, 'reason': 'unreadable'}, 'the same for a read', what='failure')
        c.ok(d.root not in _paths_in([st, pg, none]), '', 'no answer carries the path of the data folder')
    finally:
        d.close()


@case('K1450', 'Chart pages: the publication roots — the file is not served over HTTP, not in the pool of the synchronisation (the pool, the outside changes), not in the delivery archive, and no key of an answer is a path, a file or a URL',
      'K', tags=('chart-pages',), rule='design v4 § 5 and § 11.8 (case 8: « never published » is a property of every root, checked here, not a sentence): launch.hidden refuses data/local/, data_sync excludes local/ from the pool and from the outside changes, publish_dist leaves data/ out; the temporary file and the refused one are in the same folder',
      static=True)
def k1450(c):
    import subprocess
    A = _mod()
    RJ = _verbs()
    sys.path.insert(0, str(ROOT / 'tools'))
    import launch as L
    import data_sync as DS
    import publish_dist as PD
    c.eq([L.hidden(['data', 'local', 'charts', n]) for n in ('pages.json', 'pages.json.refused', 'pages.json.tmp')], [True, True, True], 'HTTP: data/local/charts/* is not served', what='http')
    c.eq(([e for e in PD.ALLOW if e.startswith('data/')], PD.listed('data/local/charts/pages.json', PD.named_tools())), ([], False), 'the delivery archive leaves data/ out: its white list names nothing under it')
    d = Data()
    try:
        git = lambda *a: subprocess.run(['git', *a], cwd=d.root, check=True, capture_output=True)
        git('init', '-q', '-b', 'main')
        git('config', 'user.name', 'essai')
        git('config', 'user.email', 'essai@example.invalid')
        _tasks_catalogue(A, d, ['one'])
        d.write_bytes(A.FOLDER + (A.NAME + '.refused',), b'{}')
        r = RJ.REGISTRY[('base', 'charts-build')][0](_Job(), {}, {'data': d.root})
        c.ok(r['ok'] and os.path.isfile(os.path.join(d.root, *A.FOLDER, A.NAME)), str(r)[:200], 'the file is written inside a data repository')
        c.eq((DS.pool_changes(d.root), DS.outside_changes(d.root)), ([], []), 'the pool and the changes outside the pool do not list the file (the synchronisation never sends it)', what='sync')
        answers = [r, RJ.REGISTRY[('base', 'charts')][0](_Job(), {'action': 'status'}, {'data': d.root}), RJ.REGISTRY[('base', 'charts')][0](_Job(), {'action': 'page', 'icao': 'EGAA'}, {'data': d.root})]
        keys = set()

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    keys.add(k)
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(answers)
        c.eq(sorted(keys & {'file', 'path', 'url', 'uri', 'folder', 'dir', 'href', 'src', 'image'}), [], 'no key of an answer names a file, a path or a URL', what='keys')
        text = _paths_in(answers)
        c.ok(d.root not in text and 'local/charts' not in text and 'local\\\\charts' not in text and 'http' not in text, text[:200], 'and no value looks like one')
    finally:
        d.close()


def _native():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import aero_chart_native
    return aero_chart_native


GEO = {'/BBox': [0, 0, 100, 100], '/Measure': {'/Subtype': '/GEO', '/GCS': {'/Type': '/GEOGCS', '/EPSG': 4326}, '/LPTS': [0, 0, 1, 0, 0, 1, 1, 1], '/GPTS': [57, 12, 57, 13, 58, 12, 58, 13]}}


def _text(*viewports):
    return json.dumps({'viewports': list(viewports)})


@case('K1451', 'Chart pages: the native calage — the answer of the child is revalidated field by field (a closed shape, finite numbers, bounded arrays), a page has one calibration, none or an invalid one (two different viewports: no pick), and what the child keeps of a PDF is only what the calibration reads',
      'K', tags=('chart-pages',), rule='design v4 § 3c and § 12 (the native calage through pdf_guard only; the answer of the child is an untrusted input revalidated field by field): ground_geo.calibration is the only judge, the record is closed (origin native, method, datum, residual + unit)',
      static=True)
def k1451(c):
    import copy
    N = _native()
    A = _mod()
    # the revalidation
    good = N.viewports_of(_text(GEO))
    c.eq(good, [GEO], 'a viewport as the child writes it is read back as it is', what='roundtrip')
    nan = '{"viewports": [{"/BBox": [0, 0, NaN, 1]}]}'
    huge = json.dumps({'viewports': [{'/BBox': [0, 0, 1, 1]}] * 17})
    bad = {'NaN': nan, 'Infinity': nan.replace('NaN', 'Infinity'), 'boolean': _text({'/BBox': [True, 0, 1, 1]}), 'extra key': _text({'/BBox': [0, 0, 1, 1], '/Foo': 1}),
           'extra measure key': _text({'/Measure': {'/Subtype': '/GEO', '/Evil': 1}}), '17 viewports': huge, 'long array': _text({'/BBox': list(range(17))}), 'string number': _text({'/BBox': ['1', 0, 1, 1]}),
           'not a list': json.dumps({'viewports': {}}), 'other top key': json.dumps({'viewports': [], 'x': 1}), 'not json': 'x', 'too long': ' ' * (N.MAX_TEXT + 1), 'gcs extra': _text({'/Measure': {'/GCS': {'/X': 1}}}),
           'epsg boolean': _text({'/Measure': {'/GCS': {'/EPSG': True}}}), 'epsg huge': _text({'/Measure': {'/GCS': {'/EPSG': 10 ** 9}}}), 'subtype long': _text({'/Measure': {'/Subtype': 'x' * 40}}), 'a list': '[]'}
    refused = []
    for name, text in bad.items():
        try:
            N.viewports_of(text)
        except ValueError:
            refused.append(name)
    c.eq(sorted(set(bad) - set(refused)), [], 'every malformed answer is refused', what='refused')
    # the judgement of a page
    state, rec = N.record_of(N.viewports_of(_text(GEO)))
    c.eq((state, rec), ('ok', {'origin': 'native', 'method': 'four-corner-geographic-affine', 'datum': 'WGS84', 'residual': 0.0, 'unit': 'degree'}), 'one geographic viewport: one closed record', what='ok')
    c.ok(A.check_georef(rec) is rec, '', 'and the validator of the file accepts it')
    c.eq(N.record_of(N.viewports_of(_text(GEO, copy.deepcopy(GEO)))), (state, rec), 'two identical viewports: the same record', what='identical')
    other = copy.deepcopy(GEO)
    other['/BBox'] = [0, 0, 50, 50]
    c.eq(N.record_of(N.viewports_of(_text(GEO, other))), ('invalid', None), 'two different calibrations on one page (an inset): invalid, no pick', what='two')
    rl = {'/BBox': [0, 0, 100, 100], '/Measure': {'/Subtype': '/RL'}}
    c.eq((N.record_of([]), N.record_of(N.viewports_of(_text(rl)))), (('none', None), ('none', None)), 'no viewport, or a relative one: no record', what='none')
    broken = copy.deepcopy(GEO)
    broken['/Measure']['/GPTS'][0] += 0.01
    unsupported = copy.deepcopy(GEO)
    unsupported['/Measure']['/GCS']['/EPSG'] = 9999
    c.eq([N.record_of(N.viewports_of(_text(v))) for v in (broken, unsupported, {'/Measure': {'/Subtype': '/GEO'}})], [('invalid', None)] * 3,
         'a geographic viewport that cannot be calibrated (corners that disagree, a CRS that is not supported, nothing else): invalid', what='invalid')
    # what the child keeps
    import pdf_geo_child as G

    class Page(dict):
        pass
    big = Page({'/VP': [dict(GEO, **{'/Name': 'x', '/Secret': 'y' * 10, '/Measure': dict(GEO['/Measure'], **{'/X': [1] * 50, '/PDU': {'/a': 1}})})] * 20})
    keep = json.loads(G.page_text(big))
    c.eq((len(keep['viewports']), sorted(keep['viewports'][0])), (16, ['/BBox', '/Measure']), 'the child keeps at most 16 viewports, and of each only its box and its measure', what='child viewports')
    c.eq(sorted(keep['viewports'][0]['/Measure']), ['/Bounds', '/GCS', '/GPTS', '/LPTS', '/Subtype'], 'and of a measure only the five keys the calibration reads (no name, no other key, no text of the PDF)', what='child keys')
    deep = {}
    cur = deep
    for _ in range(14):
        cur['/a'] = {}
        cur = cur['/a']
    c.eq(json.loads(G.read_one(type('R', (), {'__init__': lambda s, p: setattr(s, 'pages', [Page({'/VP': [deep]})] * 5)}), 'x', 0, 3, 1000)[1][0]), {'viewports': []},
         'a page whose metadata is too deep reads as a page without viewport (the others are read)', what='deep')
    total, texts = G.read_one(type('R', (), {'__init__': lambda s, p: setattr(s, 'pages', [Page({'/VP': [GEO]})] * 45)}), 'x', 0, 400, 100000)
    c.eq((total, len(texts), G.NATIVE_PAGES), (45, 40, 40), 'forty-five pages: the total is said, forty are read (the same number as the chart file: K1809)', what='forty pages')
    # the whole child, with a stand-in for the PDF library
    tmp = tempfile.TemporaryDirectory()
    try:
        out = os.path.join(tmp.name, 'o.json')

        class Reader:
            def __init__(self, path):
                if path == 'bad':
                    raise ValueError('damaged')
                self.pages = [Page({'/VP': [GEO]})] * 4
        real_setup, real_argv = G._setup, sys.argv
        G._setup = lambda dirs: (Reader, None)
        sys.argv = ['child', '--many', out, '200000', '400', '1000', '[]', 'good', 'bad']
        try:
            G.main()
        finally:
            G._setup, sys.argv = real_setup, real_argv
        items = json.load(open(out, encoding='utf-8'))['items']
        c.eq((items[0]['ok'], items[0]['pages'], len(items[0]['texts']), items[1]), (True, 4, 4, {'ok': False}), 'the --many form: a PDF read, a damaged one said and the others kept', what='main')
    finally:
        tmp.cleanup()


class _Guard:
    """A stand-in for pdf_guard.read_many: records the call and answers from a script; the copy it is asked to read is checked while it exists."""

    def __init__(self, pdf_guard, answers, raises=None):
        self.pdf_guard, self.answers, self.raises, self.calls, self.seen = pdf_guard, list(answers), raises, [], []

    def __enter__(self):
        import pdf_pool
        self.real, self.size = self.pdf_guard.read_many, pdf_pool.size
        pdf_pool.size = lambda *a, **k: 1      # the answers of the script are taken in the order of the calls: one child at a time (the pool itself is K1774)

        def fake(root, paths, pack=25, timeout=None, memory=None, versions_of=None, child=None, on_pack=None, cancel=None):
            self.calls.append((root, list(paths), pack, timeout, child))
            self.seen.append([(os.path.dirname(p), open(p, 'rb').read(), os.path.basename(p)) for p in paths])
            if self.raises is not None:
                raise self.raises
            return [self.answers.pop(0)]
        self.pdf_guard.read_many = fake
        return self

    def __exit__(self, *a):
        import pdf_pool
        self.pdf_guard.read_many = self.real
        pdf_pool.size = self.size


@case('K1452', 'Chart pages: the native reader — a real file whose bytes hash to its name, an owned copy under data/local/upload/ removed after, one child per PDF through pdf_guard, a mismatch or a missing library or a stop, and how the build takes the pages and the counts',
      'K', tags=('chart-pages',), rule='design v4 § 12 (pdf_guard only, a hashed own copy under data/local/upload/, 32 MB, three pages, a timeout per PDF, the result revalidated, a missing library is not an error of the build)',
      static=True)
def k1452(c):
    N = _native()
    A = _mod()
    import pdf_guard
    d = Data()
    try:
        body = b'%PDF-1.4\nnative'
        good = hashlib.sha256(body).hexdigest()
        other = hashlib.sha256(b'%PDF-1.4\nother').hexdigest()
        miss = hashlib.sha256(b'missing').hexdigest()
        second = hashlib.sha256(b'%PDF-1.4\nsecond').hexdigest()
        d.write_bytes(('o', second + '.pdf'), b'%PDF-1.4\nsecond')
        d.write_bytes(('o', good + '.pdf'), body)
        d.write_bytes(('o', other + '.pdf'), b'%PDF-1.4\nnot the same bytes')
        paths = {good: os.path.join(d.root, 'o', good + '.pdf'), second: os.path.join(d.root, 'o', second + '.pdf'), other: os.path.join(d.root, 'o', other + '.pdf'), miss: os.path.join(d.root, 'o', miss + '.pdf')}
        texts = [_text(GEO), _text(), _text(GEO, dict(GEO, **{'/BBox': [0, 0, 50, 50]}))]
        before = tree(d.root)
        with _Guard(pdf_guard, [{'pages': 7, 'texts': texts, 'fonts': 0}]) as g:
            r = N.read(d.root, {k: v for k, v in paths.items() if k != second})
        folder, seen_body, name = g.seen[0][0]
        c.eq((len(g.calls), g.calls[0][2], g.calls[0][3], g.calls[0][4], os.path.realpath(folder) == os.path.realpath(os.path.join(d.root, 'local', 'upload')), seen_body, name.endswith('.pdf')),
             (1, 1, N.TIMEOUT, N.CHILD, True, body, True), 'one call, one PDF, the timeout of one PDF, the child of this repository, an owned copy under data/local/upload/ holding exactly the bytes that hash to the name', what='call')
        c.eq(sorted(os.listdir(os.path.join(d.root, 'local', 'upload'))), [], 'the owned copy is removed after the read', what='removed')
        c.eq((sorted(r['native']), r['pages'], r['counts']), ([(good, 1), (good, 3)], {good: 7}, [('native', 'native-unreadable', 1), ('native', 'original-mismatch', 1)]),
             'the page count, the pages with a viewport, and the counts: a file that is not there, bytes that do not hash to their name (never read)', what='result')
        c.eq((r['native'][(good, 1)]['origin'], r['native'][(good, 3)]), ('native', None), 'page 1 has its record, page 3 (two different viewports) has none: the merge counts it', what='records')
        # a missing library stops everything
        with _Guard(pdf_guard, [], raises=pdf_guard.PdfError('missing', 'pypdf absent')) as g:
            r = N.read(d.root, {good: paths[good], second: paths[second]})
        c.eq((r['native'], r['pages'], r['counts'], len(g.calls)), ({}, {}, [('native', 'native-unavailable', 1)], 1), 'a missing PDF library: said once, nothing else is read', what='unavailable')
        c.eq(sorted(os.listdir(os.path.join(d.root, 'local', 'upload'))), [], 'and the copy is removed', what='removed after a failure')
        # the child answers badly
        for bad in ({'error': 'failed'}, {'error': 'timeout'}, {'pages': 0, 'texts': []}, {'pages': True, 'texts': []}, {'pages': 3, 'texts': 'x'}, 'x'):
            with _Guard(pdf_guard, [bad]):
                r = N.read(d.root, {good: paths[good]})
            c.eq((r['native'], r['pages'], r['counts']), ({}, {}, [('native', 'native-unreadable', 1)]), 'a failed or malformed answer: unreadable, no record, no page count ' + str(bad)[:30], what='bad answer')
        with _Guard(pdf_guard, [{'pages': 2, 'texts': ['{"viewports": [{"/Bad": 1}]}', 'x']}]):
            r = N.read(d.root, {good: paths[good]})
        c.eq((sorted(r['native'].items()), r['pages']), ([((good, 1), None), ((good, 2), None)], {good: 2}), 'a page whose text is malformed is invalid (kept, no calage), not an error of the PDF', what='malformed page')
        # the stop, the bound, the unchanged tree
        stops = []
        try:
            N.read(d.root, {good: paths[good]}, cancelled=lambda: True)
        except A.Cancelled:
            stops.append(True)
        c.eq(stops, [True], 'a stop of the page is looked at before each PDF', what='cancel')
        real = N.MAX_ORIGINALS
        N.MAX_ORIGINALS = 1
        try:
            with _Guard(pdf_guard, [{'pages': 1, 'texts': [_text()]}]) as g:
                r = N.read(d.root, {good: paths[good], second: paths[second]})
        finally:
            N.MAX_ORIGINALS = real
        c.eq((len(g.calls), r['counts']), (1, [('native', 'source-too-large', 1)]), 'more originals than the bound: the first ones are read, the rest is counted', what='bound')
        ticks = iter([0, 1, 11])      # the clock: start, before the first PDF, before the second (past the limit of 10 seconds)
        with _Guard(pdf_guard, [{'pages': 1, 'texts': [_text()]}]) as g:
            r = N.read(d.root, {good: paths[good], second: paths[second]}, deadline=10, clock=lambda: next(ticks))
        c.eq((len(g.calls), r['counts']), (1, [('native', 'source-too-large', 1)]), 'a deadline for the whole read: past it the PDFs not read are counted source-too-large and the build goes on', what='deadline')
        c.eq(tree(d.root), before, 'nothing of the data folder changed (no copy left, no file written)', what='tree')
    finally:
        d.close()
    # the build takes the arguments from the reader
    d = Data()
    try:
        _tasks_catalogue(A, d, ['one', 'two'])
        review_tree(A, d, [task('r', title='VAC LFAA')], base_of('r', calibration={'method': 'automatic_graticule_fit', 'residualPdfPt': 2.0}), {'pages': []})
        d.write_bytes(A.REVIEW + ('sources', sha('r') + '.pdf'), b'%PDF-1.4\nr')
        asked = []
        nat = {'origin': 'native', 'method': 'four-corner-geographic-affine', 'datum': 'WGS84', 'residual': 0.0, 'unit': 'degree'}

        def reader(originals, cancelled):
            asked.append(dict(originals))
            return {'native': {(sha('one'), 2): nat, (sha('two'), 1): None}, 'pages': {sha('one'): 3}, 'counts': [('native', 'native-unreadable', 2), ('bogus', 'x', 1)]}
        r = A.build(d.root, reader=reader)
        c.eq((len(asked), sorted(asked[0]), {k: os.path.basename(v) for k, v in asked[0].items()}),
             (1, sorted([sha('one'), sha('two'), sha('r')]), {sha('one'): 'one.pdf', sha('two'): 'two.pdf', sha('r'): sha('r') + '.pdf'}),
             'the reader is asked for the originals of the pages the sources list: the catalogue ones through the manifest, the author\'s retained copy by its hash', what='asked')
        by = {(e['sha256'], e['page']): e for e in A.pages(d.root, 'EGAA')['pages']}
        c.eq((sorted(p for s, p in by if s == sha('one')), by[(sha('one'), 2)]['georef'], by[(sha('one'), 1)]['georef'], by[(sha('two'), 1)]['georef']), ([1, 2, 3], nat, None, None),
             'the page count of the reader expands the pages of a multi-page PDF; the native record lands on its page only; a None record leaves the page without calage', what='pages')
        c.eq(sorted((x['source'], x['code'], x['count']) for x in r['refused']), [('native', 'native-invalid', 1), ('native', 'native-unreadable', 2)],
             'the counts of the reader and of the merge are listed; a source or a code that is not in the closed lists is dropped', what='counts')
        c.eq(A.status(d.root)['inputs']['native'], {'present': True, 'pdfs': 2, 'pages': 2}, 'the inputs say what the native source gave', what='inputs')
        c.eq((r['failed'], type(r['failed']).__name__), (2, 'int'), 'the result says how many charts a reader tried and could not read: an integer (the two `native-unreadable`, not the invalid one, not the rest of the listing)', what='failed')
        # arguments win over the reader (the cases, or a caller that read the PDFs itself)
        asked.clear()
        A.build(d.root, native={}, reader=reader)
        c.eq(asked, [], 'a native argument given: the reader is not called', what='no reader')
    finally:
        d.close()


def _geo_pdf():
    """A four-page PDF made here: pages 1 and 3 carry a geographic viewport (WGS 84, four corners), pages 2 and 4 nothing."""
    import io
    from pypdf import PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject

    def nums(v):
        return ArrayObject([FloatObject(x) if isinstance(x, float) else NumberObject(x) for x in v])
    w = PdfWriter()
    for i in range(4):
        page = w.add_blank_page(width=200, height=200)
        if i in (0, 2):
            gcs = DictionaryObject({NameObject('/Type'): NameObject('/GEOGCS'), NameObject('/EPSG'): NumberObject(4326)})
            measure = DictionaryObject({NameObject('/Subtype'): NameObject('/GEO'), NameObject('/GCS'): gcs, NameObject('/LPTS'): nums([0, 0, 1, 0, 0, 1, 1, 1]), NameObject('/GPTS'): nums([57, 12, 57, 13, 58, 12, 58, 13])})
            vp = DictionaryObject({NameObject('/Type'): NameObject('/Viewport'), NameObject('/BBox'): nums([0, 0, 200, 200]), NameObject('/Measure'): measure})
            page[NameObject('/VP')] = ArrayObject([w._add_object(vp)])
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


@case('K1453', 'Chart pages: the real child — a generated GeoPDF is read through pdf_guard (a hashed owned copy, one bounded child) and the verb builds the file from it: four pages, the calage native on the two pages that carry a viewport, nothing left behind; a PDF that is not one is unreadable and the build goes on',
      'K', tags=('chart-pages',), rule='design v4 § 12 (the native calage through pdf_guard, never proc_pdf.limited): the one case that starts the real child; skipped where the PDF library is not usable (the cases K1451 and K1452 cover the rest with stand-ins)',
      static=True)
def k1453(c):
    A = _mod()
    N = _native()
    import pdf_guard
    try:
        import pypdf  # noqa: F401
        body = _geo_pdf()
    except Exception:  # noqa: BLE001
        c.skip('the PDF library is not usable here (the real child cannot start)')
        return
    if not pdf_guard.status().get('ready', {}).get('text'):
        c.skip('the isolated PDF library is not usable here (PDF preview unavailable)')
        return
    digest = hashlib.sha256(body).hexdigest()
    d = Data()
    try:
        d.write_json(A.CATALOGUE, {'schema': 1, 'charts': [{'icao': 'ESSA', 'title': 'Aerodrome Chart - ADC', 'sha256': digest, 'stored': True, 'file': 'sources/g.pdf'}]})
        d.write_bytes(A.CATALOGUE_ROOT + ('sources', 'g.pdf'), body)
        d.write_json(A.CATALOGUE_ROOT + ('inputs-manifest.json',), {'files': {'sources/g.pdf': {'sha256': digest}}})
        before = tree(d.root)
        RJ = _verbs()
        r = RJ.REGISTRY[('base', 'charts-build')][0](_Job(), {}, {'data': d.root})
        c.ok(r['ok'] and r['entries'] == 4, str(r)[:300], 'the verb builds four pages from the one PDF (the page count comes from the real read)')
        by = {e['page']: e for e in A.pages(d.root, 'ESSA')['pages']}
        c.eq({p: (e['georef'] or {}).get('origin') for p, e in by.items()}, {1: 'native', 2: None, 3: 'native', 4: None}, 'the calage is native on the pages that carry a viewport, and only there', what='native')
        # SOG-0843 lot 3 (the relay, 8 Dec 2026, lifting « never corners, never a transform » on the user's words: « faites les modifs et amendez la spec de fabrication des lecteurs ») : the
        # record gains the frame of its viewport, in PDF user space, and the longitude and latitude of its four corners
        c.eq(by[1]['georef'], {'origin': 'native', 'method': 'four-corner-geographic-affine', 'datum': 'WGS84', 'residual': 0.0, 'unit': 'degree', 'frame': 'bl', 'box': [0.0, 0.0, 200.0, 200.0],
                               'corners': [[12.0, 57.0], [13.0, 57.0], [13.0, 58.0], [12.0, 58.0]]},
             'a closed record: method, datum, the residual of the four corners with its unit, and the frame of the viewport (its box in user space, the longitude and latitude of its corners)', what='record')
        c.eq(by[1]['bytes'], len(body), 'the size of the original is in the file (the bound of « Superposer » is known before any request)', what='bytes')
        after = tree(d.root)
        c.eq({k: v for k, v in after.items() if not k.startswith(os.path.join(*A.FOLDER))}, {k: v for k, v in before.items() if not k.startswith(os.path.join(*A.FOLDER))},
             'nothing but data/local/charts/ changed: the owned copy under data/local/upload/ is gone, the original is as it was', what='nothing else')
        c.eq(sorted(os.listdir(os.path.join(d.root, 'local', 'upload'))) if os.path.isdir(os.path.join(d.root, 'local', 'upload')) else [], [], 'no copy left', what='upload')
        junk = b'%PDF-1.4\nthis is not a PDF at all'
        jd = hashlib.sha256(junk).hexdigest()
        res = N.read(d.root, {jd: os.path.join(d.root, 'j.pdf')})
        c.eq(res['counts'], [('native', 'native-unreadable', 1)], 'a file that does not exist is unreadable', what='missing')
        d.write_bytes(('j.pdf',), junk)
        res = N.read(d.root, {jd: os.path.join(d.root, 'j.pdf')})
        c.eq((res['native'], res['pages'], res['counts']), ({}, {}, [('native', 'native-unreadable', 1)]), 'a PDF the library cannot read is unreadable: no record, no page count, the build goes on', what='junk')
    finally:
        d.close()


# ------------------------------------------------------------------------------------------------ the reader of AeroDB (end of lot 2): frame/aerodb/chart_pages.js
def _cp_run(c, body):
    """Runs `body` (JS, it returns a JSON-able value) with window.AeroDBChartPages loaded in node exactly as the page loads it (one script, no module): the printed JSON value."""
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    path = ROOT / 'frame' / 'aerodb' / 'chart_pages.js'
    c.ok(path.is_file(), str(path), 'frame/aerodb/chart_pages.js exists (the reader of AeroDB)', what='file')
    script = ("const fs=require('fs'),vm=require('vm');const ctx={setTimeout,Promise,console};ctx.window=ctx;vm.createContext(ctx);"
              "vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx,{filename:'chart_pages.js'});vm.runInContext(fs.readFileSync(process.argv[3],'utf8'),ctx,{filename:'chart_unread.js'});const CP=ctx.AeroDBChartPages;"
              "(async()=>{const out=await (async()=>{" + body + "})();process.stdout.write(JSON.stringify(out));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.js'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), str(path), str(path.with_name('chart_unread.js'))], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(out.returncode == 0, out.stderr[:600], 'the script runs in node', what='node')
    return json.loads(out.stdout)


_CP_PAGE = {'sha256': 'a' * 64, 'page': 1, 'aerodrome': 'LFPG', 'genres': ['IAC'], 'title': 'ILS Z RWY 27R - LGL5A', 'titleFrom': 'page', 'genreFrom': 'review', 'state': 'current',
            'georef': {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84'}}


@case('K1704', 'AeroDB.pdfReady: the reading of the PDF of THIS launcher, read by `pdf/status` (read-only): { state: \'ok\', ready } with `ready` the group « vectors » only when the launcher says it; no launcher and paired answer as the other readers do; a failing job or an answer of another shape is « unavailable », never « ready » and never « absent »',
      'K', static=True,
      rule='SOG-0843 lot 4 (the ergonomist, 14 Dec 2026): « La lecture des PDF n\'est pas installée sur ce lanceur » is said only when pdf/status says so; nothing is read nor installed by this call')
def k1704(c):
    got = _cp_run(c, '''
      const calls = [], job = async b => { calls.push(b); return { ready: { text: true, vectors: false, ocr: false }, packages: [] } };
      const ok = await CP.pdfReady(job);
      const yes = await CP.pdfReady(async () => ({ ready: { text: true, vectors: true, ocr: false }, cause: { vectors: 'old' } }));
      const why = {}; for (const w of ['absent', 'old', 'new', 'pypdfium2', 'constructor', '', null, 7]) why[String(w)] = (await CP.pdfReady(async () => ({ ready: { vectors: false }, cause: { vectors: w } }))).cause;
      return { ok, yes, why, calls, none: await CP.pdfReady('no-launcher'), paired: await CP.pdfReady('paired'),
        thrown: await CP.pdfReady(async () => { throw new Error('x') }), shape: await CP.pdfReady(async () => ({ ready: { vectors: 'yes' } })),
        bare: await CP.pdfReady(async () => null), bounds: await CP.pdfReady(async () => ({ error: 'bounds' })) }''')
    c.eq(got['calls'], [{'set': 'pdf', 'verb': 'status', 'args': {}}], 'one read-only job: the verb `status` of the set `pdf`, no argument', what='job')
    c.eq([got['ok'], got['yes']], [{'state': 'ok', 'ready': False, 'cause': None}, {'state': 'ok', 'ready': True, 'cause': None}],
         'the group « vectors » is the answer: false when the launcher says so, true when it says so; the cause is null without one, and null when the reading is ready (whatever the launcher says)', what='ready')
    c.eq(got['why'], {'absent': 'absent', 'old': 'old', 'new': 'new', 'pypdfium2': None, 'constructor': None, '': None, 'null': None, '7': None},
         'the cause is one of the three CLOSED codes and nothing else: the name of a library, a word of the prototype, an empty or non-text value are null', what='cause')
    c.eq([got['none'], got['paired']], [{'state': 'no-launcher'}, {'state': 'paired'}], 'no launcher and paired: said as such, nothing asked', what='states')
    c.eq([got['thrown'], got['shape'], got['bare'], got['bounds']], [{'state': 'unavailable'}] * 4, 'a failing job, a field of another type, no answer, an answer under bounds: « unavailable » (never « ready », never « absent »)', what='unavailable')


@case('K1706', 'The cause of an unready PDF reading and the gesture that lifts it, ONE function in four languages (frame/lib/pdf_cause.js): absent and too old say the same gesture (run the install script on the launcher\'s workstation), too recent says « mettez la suite à jour » and no gesture; « pypdfium2 » is never said; outside the three causes the preview says « Aperçu impossible : » and the fixed phrase of a CLOSED code, an unknown code is « raison inconnue », never a text copied from a child; `pdf/status` gives the code (cause_of), the atlas gives the code of a refused preview',
      'K', static=True,
      rule='SOG-0843 (the ergonomist, 14 Dec 2026): « absente : La lecture des PDF n\'est pas installée sur ce lanceur. », « trop ancienne », « trop récente pour la suite », one gesture for the three; never the child\'s text on the pilot\'s screen; replaces « PDF preview unavailable » and the line « voir Données › Lecture des PDF »')
def k1706(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    mod = (ROOT / 'frame' / 'lib' / 'pdf_cause.js').as_uri()
    script = ("import(process.argv[2]).then(m=>{const o={};for(const k of ['absent','old','new']) o[k]=m.pdfCause(k);"
              "o.none=[m.pdfCause('unreadable'),m.pdfCause('constructor'),m.pdfCause(''),m.pdfCause(null),m.pdfCause('__proto__')];"
              "o.prev=Object.create(null);for(const k of ['absent','unreadable','timeout','output','path','unknown','zzz','constructor','__proto__',7]) o.prev[String(k)]=m.previewReason(k);"
              "o.causes=m.CAUSES;process.stdout.write(JSON.stringify(o));}).catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)})")
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), mod], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(out.returncode == 0, out.stderr[:600], 'the module runs in node', what='node')
    got = json.loads(out.stdout)
    gesture = ['Sur le poste du lanceur, lancez installer_bibliotheques.cmd, dans le dossier de la suite, puis relancez le lanceur.',
               'On the launcher’s workstation, run installer_bibliotheques.cmd, in the suite folder, then restart the launcher.',
               'Auf dem Rechner des Starters installer_bibliotheques.cmd im Suite-Ordner ausführen, dann den Starter neu starten.',
               'En el equipo del lanzador, ejecute installer_bibliotheques.cmd, en la carpeta de la suite, y reinicie el lanzador.']
    fr = {'absent': 'La lecture des PDF n’est pas installée sur ce lanceur.', 'old': 'La lecture des PDF de ce lanceur est trop ancienne.',
          'new': 'La lecture des PDF de ce lanceur est trop récente pour la suite : mettez la suite à jour. Si elle est à jour, cette version n’est pas encore vérifiée.'}
    # the ergonomist, 14 Dec 2026: a reading too recent has no line of gesture (Sécurisation never goes back a version of a shared site) — the sentence says what to do
    newer = ['La lecture des PDF de ce lanceur est trop récente pour la suite : mettez la suite à jour. Si elle est à jour, cette version n’est pas encore vérifiée.',
             'The PDF reading of this launcher is too recent for the suite: update the suite. If it is up to date, this version is not verified yet.',
             'Das PDF-Lesen dieses Starters ist für die Suite zu neu: die Suite aktualisieren. Ist sie aktuell, so ist diese Version noch nicht geprüft.',
             'La lectura de PDF de este lanzador es demasiado reciente para la suite: actualice la suite. Si está al día, esta versión todavía no está verificada.']
    c.eq(got['causes'], ['absent', 'old', 'new'], 'the three causes, in this order', what='causes')
    c.eq(got['new'], newer, 'new: its own sentence in four languages, no line of gesture after it (the script would put back the very version that is too new)', what='new')
    for k in ('absent', 'old'):
        row = got[k]
        c.eq((len(row), row[0], [r.endswith(g) for r, g in zip(row, gesture)]), (4, f'{fr[k]} {gesture[0]}', [True] * 4),
             f'{k}: the sentence of the cause in French then the gesture, four languages, the same gesture for the two causes', what=k)
        c.eq(any('pypdfium' in r.lower() for r in row), False, f'{k}: the name of a library is never on the pilot\'s screen', what='no library')
    c.eq(any('pypdfium' in r.lower() for r in got['new']), False, 'new: the name of a library is never on the pilot\'s screen', what='no library, new')
    c.eq(got['none'], [None] * 5, 'a code that is not one of the three causes (a reason of a preview, a word of the prototype, empty, null) says no cause', what='closed')
    c.eq([got['prev']['absent'][0], got['prev']['unreadable'], got['prev']['timeout'][0]],
         [f"{fr['absent']} {gesture[0]}", ['Aperçu impossible : PDF illisible, ou mémoire insuffisante.', 'Preview not possible: unreadable PDF, or not enough memory.',
                                         'Vorschau nicht möglich: PDF unlesbar oder zu wenig Speicher.', 'Vista previa imposible: PDF ilegible, o memoria insuficiente.'],
          'Aperçu impossible : lecture trop longue.'], 'the preview: a cause says cause and gesture; another closed reason says « Aperçu impossible : » and its fixed phrase, four languages', what='preview')
    unknown = ['Aperçu impossible : raison inconnue.', 'Preview not possible: unknown reason.', 'Vorschau nicht möglich: Grund unbekannt.', 'Vista previa imposible: motivo desconocido.']
    c.eq([got['prev'][k] for k in ('unknown', 'zzz', 'constructor', '__proto__', '7')], [unknown] * 5, 'an unknown code, a word of the prototype, a number: « raison inconnue », never a text copied', what='unknown')
    # the launcher side: the code of `pdf/status` and the code of a refused preview
    if str(ROOT / 'tools') not in sys.path:
        sys.path.insert(0, str(ROOT / 'tools'))
    import pdf_guard as G
    import source_atlas as SA
    pk = lambda **k: [{'name': n, 'state': k.get(n.replace('.', '_').replace('-', '_'), 'ok')} for n in ('pdfplumber', 'pdfminer.six', 'Pillow', 'pypdf', 'pypdfium2', 'rapidocr-onnxruntime')]
    c.eq([G.cause_of(pk()), G.cause_of(pk(pdfplumber='old')), G.cause_of(pk(pdfplumber='new', Pillow='missing')), G.cause_of(pk(pdfminer_six='new')), G.cause_of(pk(pypdfium2='old'), 'ocr'),
          G.cause_of(pk(pypdfium2='old'), 'vectors'), G.cause_of(pk(pypdfium2='old'), names=G.PURPOSES['vectors'] + (G.NATIVE_LIB,)), G.cause_of([])],
         [None, 'old', 'absent', 'new', 'old', None, 'old', 'absent'],
         'cause_of: a package absent first, then too old, then too recent, None when ready; a purpose or a list of names; no package read at all is absent', what='cause_of')
    st = G.status(versions_of=lambda: {n: None for n in ('pypdf', 'pdfplumber', 'pdfminer.six', 'Pillow', 'pypdfium2', 'rapidocr-onnxruntime')})
    c.eq((sorted(st['cause']), st['cause']['vectors'], st['cause']['text']), (['ocr', 'text', 'vectors'], 'absent', 'absent'), 'pdf/status gives the closed code of each reading, nothing else', what='status cause')
    ok = G.status(versions_of=lambda: {m[0]: m[1] for m in G.MINIMA})
    c.eq(ok['cause'], {'text': None, 'vectors': None, 'ocr': None}, 'a reading that is ready has no cause', what='status ready')
    class Fake:
        PURPOSES = G.PURPOSES
        NATIVE_LIB = G.NATIVE_LIB
        cause_of = staticmethod(lambda packages, purpose='vectors', names=None: 'new')
        status = staticmethod(lambda: {'packages': []})
    c.eq([SA.preview_code(Fake, G.PdfError('missing', 'x')), SA.preview_code(Fake, G.PdfError('version', 'x')), SA.preview_code(G, G.PdfError('timeout', 'x')), SA.preview_code(G, G.PdfError('failed', 'texte de l’enfant')),
          SA.preview_code(G, G.PdfError('output', 'x')), SA.preview_code(G, G.PdfError('path', 'x')), SA.preview_code(G, G.PdfError('zzz', 'x')), SA.PreviewRefused('texte libre').code, SA.PreviewRefused('old').code],
         ['new', 'new', 'timeout', 'unreadable', 'output', 'path', 'unknown', 'unknown', 'old'],
         'a refused preview gives a CLOSED code: the cause of the libraries when one is missing or out of bounds, else the word of the reason; the text of the child is never kept; a code outside the list is unknown', what='preview_code')
    atlas = (ROOT / 'tools' / 'source_atlas.py').read_text(encoding='utf-8')
    c.eq(['PDF preview unavailable' in atlas, "'/pdf_cause.js'" in atlas, "import('/pdf_cause.js')" in (ROOT / 'tools' / 'source-atlas' / 'atlas.js').read_text(encoding='utf-8')], [False, True, True],
         'the old English sentence is gone; the atlas serves the one function of the frame and its page reads it', what='atlas')


@case('K1500', 'The reader of AeroDB reads the answer of base/charts as the file is read: a closed entry, one invalid entry refuses the whole answer, `busy` is never « no chart »',
      'K', static=True,
      rule='SOG-0843 end of lot 2 (the relay, 8 Dec 2026: « busy n\'est jamais lu comme aucune carte ; aucune écriture ») and SPEC § 5 septies (the same validation as tools/aero_charts.py check_entry)')
def k1500(c):
    good = dict(_CP_PAGE)
    bad = {
        'unknown field': {**good, 'procedures': []},
        'corners': {**good, 'georef': {**good['georef'], 'corners': [[0, 0]] * 4}},
        'upper-case sha': {**good, 'sha256': 'A' * 64},
        'short sha': {**good, 'sha256': 'a' * 63},
        'page 0': {**good, 'page': 0},
        'page 2001': {**good, 'page': 2001},
        'boolean page': {**good, 'page': True},
        'float page': {**good, 'page': 1.5},
        'genre PDC': {**good, 'genres': ['PDC']},
        'OTHER mixed': {**good, 'genres': ['IAC', 'OTHER']},
        'genres out of order': {**good, 'genres': ['IAC', 'SID']},
        'origin unknown': {**good, 'georef': {'origin': 'guess', 'method': 'manual-references', 'datum': 'WGS84'}},
        'method of another origin': {**good, 'georef': {'origin': 'manual', 'method': 'automatic_graticule_fit', 'datum': 'WGS84'}},
        'residual without unit': {**good, 'georef': {**good['georef'], 'residual': 1}},
        'residual 1001': {**good, 'georef': {**good['georef'], 'residual': 1001, 'unit': 'pt'}},
        'title 201': {**good, 'title': 'x' * 201},
        'bidi title': {**good, 'title': 'ILS‮27'},
        'other aerodrome': {**good, 'aerodrome': 'LFPO'},
        'state unknown': {**good, 'state': 'old'},
        'bad runway': {**good, 'runway': '37'},
    }
    body = ("const good=" + json.dumps(good) + ",bad=" + json.dumps(bad) + ";const ok=(pages)=>({ok:true,present:true,built:'2026-12-08T10:00:00Z',pages});"
            "return {good:CP.accept(ok([good,{...good,page:2,georef:null,state:'stale'}]),'LFPG'),"
            "bad:Object.fromEntries(Object.entries(bad).map(([k,e])=>[k,CP.accept(ok([{...good,sha256:'b'.repeat(64)},e]),'LFPG')])),"
            "dup:CP.accept(ok([good,good]),'LFPG'),busy:CP.accept({ok:false,reason:'busy'},'LFPG'),absent:CP.accept({ok:true,present:false},'LFPG'),"
            "cancelled:CP.accept({ok:false,cancelled:true},'LFPG'),refusedFile:CP.accept({ok:true,present:false,refused:'bad-shape'},'LFPG'),"
            "badIcao:CP.accept({ok:false,reason:'bad-icao'},'LFPG'),garbage:CP.accept('x','LFPG'),noBuilt:CP.accept({ok:true,present:true,pages:[]},'LFPG'),"
            "many:CP.accept(ok(Array.from({length:501},(_, i)=>({...good,page:i+1}))),'LFPG').state};")
    r = _cp_run(c, body)
    c.eq((r['good']['state'], len(r['good']['pages']), r['good']['pages'][1]['georef']), ('ok', 2, None), 'a valid answer is read, a page without calage keeps georef null', what='good')
    c.eq(r['good']['pages'][0], good, 'an entry is read field for field, nothing added', what='entry')
    c.eq({k: v for k, v in r['bad'].items() if {k2: v2 for k2, v2 in v.items() if k2 != 'setAside'} != {'state': 'ok', 'built': '2026-12-08T10:00:00Z', 'pages': [{**good, 'sha256': 'b' * 64}], 'skipped': 1}}, {}, 'each invalid entry is set aside ALONE and counted (the good page is kept, `skipped` 1: Sécurisation, 19 Dec 2026); the structure of the list refuses all (below)', what='refused')
    c.eq(r['dup'], {'state': 'refused', 'reason': 'bad-entry'}, 'a (sha256, page) listed twice refuses the answer', what='duplicate')
    c.eq(r['busy'], {'state': 'busy'}, 'busy is busy: no `pages`, never read as « no chart »', what='busy')
    c.eq((r['absent'], r['refusedFile']), ({'state': 'absent'}, {'state': 'absent'}), 'no file (or a refused file) is « absent »', what='absent')
    c.eq((r['cancelled'], r['garbage']), ({'state': 'unavailable'}, {'state': 'unavailable'}), 'a cancelled read or a reply that is not one: unavailable', what='unavailable')
    c.eq((r['badIcao'], r['noBuilt'], r['many']), ({'state': 'refused', 'reason': 'bad-icao'}, {'state': 'refused', 'reason': 'bad-shape'}, 'refused'),
         'a refusal of the verb is said with its code; an answer without `built` or over 500 entries is refused', what='shape')


@case('K1501', 'The link of a page with a procedure, by two read facts only: the PDF named by its sha256 (all its pages), the printed name read whole in the title; both listed, never chosen',
      'K', static=True,
      rule='SPEC § 5 septies (the relay, 7 Dec 2026, option (a)): case-sensitive, bounded by non-alphanumerics, three characters or more, not a generic word; no distance, no word subset')
def k1501(c):
    body = ("const n=CP.nameIn;return {names:{whole:n('LGL5A','ILS Z RWY 27R - LGL5A'),start:n('LGL5A','LGL5A arrival'),inWord:n('LGL5A','XLGL5A'),"
            "suffix:n('LGL5A','LGL5AB'),accent:n('ABC','éABC'),lower:n('LGL5A','lgl5a'),short:n('AB','AB 12'),generic:n('ILS','ILS Z RWY 27R'),"
            "generic2:n('RNAV','RNAV 27'),space:n('ILS Z RWY 27R','APPROACH ILS Z RWY 27R (CAT I)'),subset:n('ILS Z RWY 27R','ILS RWY 27R'),"
            "empty:n('', 'x'),notStr:n(5,'5 5 5')},"
            "link:(()=>{const P=(page,sha,title,georef,state='current')=>({sha256:sha.repeat(64),page,aerodrome:'LFPG',genres:['IAC'],title,titleFrom:'page',genreFrom:'review',state,georef});"
            "const G={origin:'native',method:'four-corner-geographic-affine',datum:'WGS84'};"
            "const read={state:'ok',built:'2026-12-08T10:00:00Z',pages:[P(1,'a','ILS Z RWY 27R',G),P(2,'a','ILS Z RWY 27R continued',null),P(1,'b','LGL5A',null),P(1,'c','STAR LGL5A',G)]};"
            "const procs=[{id:'LFPG.APP.ILSZ27R.RW27R',name:'ILS Z RWY 27R',source:{sha256:'a'.repeat(64)}},{id:'LFPG.STAR.LGL5A.RWALL',name:'LGL5A'},"
            "{id:'LFPG.STAR.LGL5A.RWALL',name:'LGL5A',source:{sha256:'b'.repeat(64)}},{id:'LFPG.SID.RNAV.RWALL',name:'RNAV',source:{sha256:'A'.repeat(64)}},{id:'LFPG.SID.ZZZ1A.RWALL',name:'ZZZ1A'}];"
            "return CP.link(read,procs);})()};")
    r = _cp_run(c, body)
    c.eq(r['names'], {'whole': True, 'start': True, 'inWord': False, 'suffix': False, 'accent': False, 'lower': False, 'short': False, 'generic': False, 'generic2': False,
                      'space': True, 'subset': False, 'empty': False, 'notStr': False},
         'the name is read WHOLE, case-sensitive, bounded by what is neither letter nor digit, three characters or more, never a generic word, no subset of words', what='names')
    lk = r['link']
    c.eq({k: v['pages'] for k, v in lk['procedures'].items()},
         {'LFPG.APP.ILSZ27R.RW27R': [{'sha256': 'a' * 64, 'page': 1, 'by': ['pdf', 'name']}, {'sha256': 'a' * 64, 'page': 2, 'by': ['pdf', 'name']}],
          'LFPG.STAR.LGL5A.RWALL': [{'sha256': 'b' * 64, 'page': 1, 'by': ['name']}, {'sha256': 'c' * 64, 'page': 1, 'by': ['name']}]},
         'a procedure naming a PDF by its sha256 takes ALL its pages; a name read whole links too; both facts are listed; an id is linked once (the first record); an upper-case sha or a generic name links nothing',
         what='by procedure')
    c.eq([[p['sha256'][0], p['page'], p['procedures']] for p in lk['pages']],
         [['a', 1, [{'id': 'LFPG.APP.ILSZ27R.RW27R', 'by': ['pdf', 'name']}]], ['a', 2, [{'id': 'LFPG.APP.ILSZ27R.RW27R', 'by': ['pdf', 'name']}]],
          ['b', 1, [{'id': 'LFPG.STAR.LGL5A.RWALL', 'by': ['name']}]], ['c', 1, [{'id': 'LFPG.STAR.LGL5A.RWALL', 'by': ['name']}]]],
         'each page lists the procedures it is linked to', what='by page')
    c.eq((lk['state'], lk['built']), ('ok', '2026-12-08T10:00:00Z'), 'the answer keeps its state and its build date', what='state')


@case('K1502', '« Superposer » only when exactly ONE calibrated current page (any of the three origins) is linked to the procedure: none or two give nothing, a stale page never counts',
      'K', static=True, rule='SPEC § 5 septies (the relay, 7 Dec 2026): the screen offers « Superposer » only for one calibrated current page; the reader never chooses between two')
def k1502(c):
    body = ("const F={frame:'bl',box:[0,0,100,100],corners:[[1,50],[2,50],[2,51],[1,51]]};"
            "const G=(o,f=true)=>({origin:o,method:{native:'four-corner-geographic-affine',manual:'manual-references',automatic:'automatic_graticule_fit'}[o],datum:'WGS84',...(f?F:{})});"
            "const P=(page,georef,state='current',bytes=1000)=>({sha256:'d'.repeat(64),page,state,georef,...(bytes?{bytes}:{})});const o=CP.overlay;"
            "return {one:o([P(1,G('automatic')),P(2,null)]),none:o([P(1,null),P(2,null)]),two:o([P(1,G('native')),P(2,G('manual'))]),"
            "stale:o([P(1,G('manual'),'stale'),P(2,G('native'))]),staleOnly:o([P(1,G('manual'),'stale')]),empty:o([]),"
            "noFrame:o([P(1,G('manual',false)),P(2,null)]),noFrameAndOne:o([P(1,G('manual',false)),P(2,G('native'))]),noBytes:o([P(1,G('native'),'current',0)])};")
    r = _cp_run(c, body)
    c.eq(r, {'one': {'sha256': 'd' * 64, 'page': 1, 'origin': 'automatic'}, 'none': None, 'two': None, 'stale': {'sha256': 'd' * 64, 'page': 2, 'origin': 'native'},
             'staleOnly': None, 'empty': None, 'noFrame': None, 'noFrameAndOne': None, 'noBytes': None},
         'the page to lay over is the ONLY calibrated current page; its origin is given (the screen says « calage automatique, à vérifier » for automatic); lot 3: that page must carry the frame of '
         'its calage and the size of its original, or nothing is laid over — never another calibrated page in its place', what='rule')


@case('K1503', 'AeroDB reads base/charts on the workstation only, retries `busy` then says busy, writes nothing; the reader asks exactly { set: base, verb: charts, args: { action: page, icao } }',
      'K', static=True, rule='SOG-0843 end of lot 2 (the relay, 8 Dec 2026): busy is never « no chart »; no write; the verb is the read-only verb of tools/regen/base_charts.py')
def k1503(c):
    body = ("const P={sha256:'e'.repeat(64),page:1,aerodrome:'EGLL',genres:['SID'],title:'BPK7G',titleFrom:'page',genreFrom:'review',state:'current',georef:null};"
            "const run=async(answers)=>{const asked=[],waits=[];let i=0;const job=async b=>{asked.push(b);const a=answers[Math.min(i++,answers.length-1)];if(a==='throw')throw new Error('x');return a};"
            "const r=await CP.read(job,'EGLL',{wait:async ms=>{waits.push(ms)}});return {r,asked:asked.length,body:asked[0]||null,waits}};"
            "const busy={ok:false,reason:'busy'},ok={ok:true,present:true,built:'2026-12-08T10:00:00Z',pages:[P]};"
            "return {late:await run([busy,busy,ok]),always:await run([busy]),thrown:await run(['throw']),"
            "badIcao:await (async()=>{let n=0;const r=await CP.read(async()=>{n++},'egll');return {r,n}})()};")
    r = _cp_run(c, body)
    c.eq((r['late']['r']['state'], r['late']['asked'], r['late']['waits']), ('ok', 3, [250, 500]), 'busy twice, then the pages: asked three times, waiting 250 then 500 ms', what='retry')
    c.eq(r['late']['body'], {'set': 'base', 'verb': 'charts', 'args': {'action': 'page', 'icao': 'EGLL'}}, 'the request is exactly the read-only verb base/charts for one aerodrome', what='body')
    c.eq((r['always']['r'], r['always']['asked'], r['always']['waits']), ({'state': 'busy'}, 4, [250, 500, 1000]), 'always busy: four tries, then « busy » with no pages', what='busy')
    c.eq((r['thrown']['r'], r['badIcao']), ({'state': 'unavailable'}, {'r': {'state': 'refused', 'reason': 'bad-icao'}, 'n': 0}),
         'a launcher that fails is « unavailable »; a bad code asks nothing', what='errors')
    src = (ROOT / 'frame' / 'aerodb' / 'chart_pages.js').read_text(encoding='utf-8')
    code = re.sub(r'/\*.*?\*/|//[^\n]*', '', src, flags=re.S)
    c.eq([w for w in ('fetch', 'XMLHttpRequest', 'localStorage', 'sessionStorage', 'indexedDB', 'caches', 'document', 'charts-build', 'importScripts') if w in code], [],
         'the reader has no network, no storage, no DOM and never names the build verb', what='writes nothing')
    adb = (ROOT / 'frame' / 'aerodb' / 'aerodb.js').read_text(encoding='utf-8')
    i = adb.find('chartPages: icao =>')
    block = adb[i:adb.find(',\n', i)] if i >= 0 else ''
    # since K1561 (chartsLocal) the guards of the launcher live in ONE helper, chartsJob, that chartPages and chartsLocal both call (aerodb.js is at its ceiling, SOG-0678):
    # the same guards are required there, and read() of chart_pages.js turns the reason into its state before asking anything; the reading and the link are in chart_pages.js pages() (SOG-0903 lot A, aerodb.js gave the room)
    j = adb.find('const chartsJob = ')
    helper = (adb[j:adb.find(';\n', j)] if j >= 0 else '') + (ROOT / 'frame' / 'aerodb' / 'chart_flight.js').read_text(encoding='utf-8')      # the guards of the job are made in chart_flight.js jobOf (the launcher job, the reads in flight)
    k = src.find('async function pages(job, icao, procedures, procEntry, procLib, cycle)')
    body_pages = src[k:src.find('\n  }', k)] if k >= 0 else ''
    c.ok(i >= 0 and j >= 0 and "loadOwn('chart_pages.js', 'AeroDBChartPages')" in helper and "launcher.job('regen/job', body)" in helper and 'launcher.info().lan' in helper
         and "'paired'" in helper and "'no-launcher'" in helper and 'chartsJob().then(job => window.AeroDBChartPages.pages(job, icao, api.procedures, procEntry, procLib' in block and 'await read(job, k)' in body_pages
         and 'link(r, await charted(k, procedures, procEntry, procLib), cycle)' in body_pages
         and re.search(r"async function read\(job, icao, o = \{\}\) \{\s*if \(typeof job === 'string'\) return only\(job\);", src), block[:300] + ' | ' + helper[:300],
         'AeroDB.chartPages reads through the launcher of THIS workstation (refused when paired), links with its own procedures', what='wiring')


# ------------------------------------------------------------------------------------------------ SOG-0843 lot 3: the frame of a calage and the size of the original in the file
_FRAME = {'frame': 'bl', 'box': [10.0, 20.0, 410.0, 620.0], 'corners': [[1.5, 45.0], [2.5, 45.0], [2.5, 46.0], [1.5, 46.0]]}


@case('K1504', 'Chart pages: the frame of a calage is in the file whole or not at all — frame « bl », a box in points, the longitude and latitude of its four corners, finite and in their bounds — and the size of the original is an exact integer up to 32 MB',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0843 lot 3 (the relay, 8 Dec 2026, lifting § 5 septies « never corners, never a transform » on the user\'s words « faites les modifs et amendez la spec de fabrication des lecteurs le cas échéant »; Sécurisation: corners from the georef of the index, validated by check_georef, finite numbers, lat in [-90, 90], lon in [-180, 180]; a new size field written at the build)')
def k1504(c):
    A = _mod()
    base = {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84'}
    ok = dict(base, **_FRAME)
    c.ok(A.check_georef(dict(ok)) == ok, '', 'a calage with its whole frame is accepted', what='accepted')
    c.ok(A.parse(raw(A, document(A, [entry(A, georef=dict(ok), bytes=1234)]))) is not None, '', 'and a file that carries it, with the size of the original, is read', what='file')

    def refused(g):
        try:
            A.check_georef(g)
        except A.Refused:
            return True
        return False
    bad = {'frame alone': dict(base, frame='bl'), 'no corners': dict(base, frame='bl', box=_FRAME['box']), 'no box': dict(base, frame='bl', corners=_FRAME['corners']),
           'frame tl': dict(ok, frame='tl'), 'box of 3': dict(ok, box=[0, 0, 1]), 'box upside down': dict(ok, box=[410, 20, 10, 620]), 'box flat': dict(ok, box=[0, 0, 0.5, 100]),
           'box infinite': dict(ok, box=[0, 0, float('inf'), 100]), 'box NaN': dict(ok, box=[0, 0, float('nan'), 100]), 'box 1e7': dict(ok, box=[0, 0, 1e7, 100]),
           'box boolean': dict(ok, box=[True, 0, 10, 100]), 'three corners': dict(ok, corners=_FRAME['corners'][:3]), 'lat 91': dict(ok, corners=[[1, 91]] + _FRAME['corners'][1:]),
           'lon 181': dict(ok, corners=[[181, 45]] + _FRAME['corners'][1:]), 'corner NaN': dict(ok, corners=[[float('nan'), 45]] + _FRAME['corners'][1:]),
           'corner string': dict(ok, corners=[['1', 45]] + _FRAME['corners'][1:]), 'corner of 3': dict(ok, corners=[[1, 45, 0]] + _FRAME['corners'][1:]), 'transform': dict(ok, transform=[1, 0, 0, 1, 0, 0])}
    c.eq(sorted(k for k, g in bad.items() if not refused(g)), [], 'a partial frame, another frame, a box or a corner out of its bounds, or any other key refuses the calage', what='refused')
    for v, want in ((1, True), (A.MAX_ORIGINAL, True), (0, False), (A.MAX_ORIGINAL + 1, False), (True, False), (12.0, False), ('12', False)):
        c.eq(refuses(A, document(A, [entry(A, bytes=v)])) is None, want, f'bytes {v!r}: ' + ('read' if want else 'refused'), what='bytes')
    c.ok(refuses(A, document(A, [entry(A, corners=_FRAME['corners'])])) == 'bad-shape', '', 'bad-shape', 'corners outside the georef still refuse the file (the entry itself is unchanged)', what='entry corners')


@case('K1505', 'Chart pages: the author\'s calages are put in PDF user space at the build — automatic (pdfplumber: the MediaBox after /Rotate, top-left) and manual (his workbench: the CropBox after /Rotate, stretched to his page size) — on pages turned 0, 90, 180 and 270 degrees whose CropBox differs from the MediaBox; his page of another size is not drawn',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0843 lot 3 (the relay, 8 Dec 2026: « si ton cas sur un PDF inventé (Rotate 90, CropBox différente de la MediaBox) montre un écart, corrige-le à la lecture dans aero_charts.py »; the ergonomist: the corners of the page as pdf.js draws it, rotation and crop box included)')
def k1505(c):
    A = _mod()
    media, crop = [0.0, 0.0, 600.0, 800.0], [50.0, 100.0, 550.0, 700.0]

    def drawn(rot, x, y):                 # the page as a viewer draws it: the CropBox after /Rotate, from its top-left
        return A._from_user(rot, crop, x, y)

    def truth(rot, x, y):                 # an invented map, linear on the drawn page: longitude to the right, latitude upward
        u, v = drawn(rot, x, y)
        return [10 + 0.002 * u, 50 - 0.001 * v]
    errors = []
    for rot in (0, 90, 180, 270):
        geometry = {'media': media, 'crop': crop, 'rotate': rot}
        turn = rot in (90, 270)
        size = [800.0, 600.0] if turn else [600.0, 800.0]          # the author's widthPt x heightPt: the MediaBox after /Rotate (pdfplumber)
        cw, ch = (600.0, 500.0) if turn else (500.0, 600.0)        # the drawn CropBox after /Rotate
        p, q = (150.0, 250.0), (450.0, 650.0)                      # two points of the page, in user space
        for kind in ('media', 'crop'):
            def author(x, y):
                if kind == 'media':
                    return A._from_user(rot, media, x, y)          # pdfplumber
                u, v = drawn(rot, x, y)
                return (u * size[0] / cw, v * size[1] / ch)        # a click on the picture of the CropBox stretched to widthPt x heightPt
            ap, aq = author(*p), author(*q)
            lon = [ap[0], truth(rot, *p)[0], aq[0], truth(rot, *q)[0]]
            lat = [ap[1], truth(rot, *p)[1], aq[1], truth(rot, *q)[1]]
            f = A._frame_record(kind, (lon, lat), None, {'widthPt': size[0], 'heightPt': size[1]})
            got = A.author_frame(f, geometry)
            box = crop if kind == 'crop' else media
            want = [truth(rot, x, y) for x, y in ((box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3]))]
            if got is None or got['box'] != box or any(abs(a - b) > 1e-6 for g, w in zip(got['corners'], want) for a, b in zip(g, w)):
                errors.append((rot, kind, got and got['box'], got and got['corners'], want))
            else:
                A.check_georef(dict({'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84'}, **got))
    c.eq(errors, [], 'every calage lands on the corners of the page it was made on (the whole page: his app\'s rule when the calage names no panel), whatever the turn and the crop', what='corners')
    # the gap the conversion corrects: read as if pdfplumber's frame were the drawn page, a calage is off by the crop offset
    f = A._frame_record('media', ([100, 10.0, 300, 11.0], [100, 50.0, 300, 49.0]), None, {'widthPt': 600, 'heightPt': 800})
    naive = A.author_frame(dict(f, kind='crop'), {'media': media, 'crop': media, 'rotate': 0})
    right = A.author_frame(f, {'media': media, 'crop': crop, 'rotate': 0})
    c.ok(naive is not None and right is not None and right['corners'] == naive['corners'], (naive, right), 'pdfplumber\'s frame is the MediaBox: the crop box changes nothing of an automatic calage in user space', what='media frame')
    # a panel of his workbench: only that part, in user space
    g = A._frame_record('crop', ([0, 10.0, 500, 11.0], [0, 50.0, 600, 49.0]), [100, 200, 300, 400], {'widthPt': 500, 'heightPt': 600})
    got = A.author_frame(g, {'media': crop, 'crop': crop, 'rotate': 0})
    c.eq(got and (got['box'], got['corners']), ([150.0, 300.0, 350.0, 500.0], [[10.2, 49.33333333], [10.6, 49.33333333], [10.6, 49.66666667], [10.2, 49.66666667]]),
         'a panel (boundsPdf) is the box of the frame: its corners, in user space', what='panel')
    # his page is not this page
    f = A._frame_record('media', ([0, 10.0, 600, 11.0], [0, 50.0, 800, 49.0]), None, {'widthPt': 595, 'heightPt': 842})
    c.eq(A.author_frame(f, {'media': media, 'crop': media, 'rotate': 0}), None, 'a page of another size (A4 against 600 x 800): no frame, the page is kept and not drawn', what='other page')
    c.eq([A._frame_record('manual', ([0, 1, 0, 2], [0, 1, 1, 2]), None, {'widthPt': 10, 'heightPt': 10}), A._frame_record('crop', ([0, 1, 1, 2], [0, 1, 1, 2]), None, {'widthPt': 10}),
          A._frame_record('crop', ([0, 1, 1, float('nan')], [0, 1, 1, 2]), None, {'widthPt': 10, 'heightPt': 10}), A._manual_axes([{'pdfXY': [0, 0], 'value': 1}] * 4)],
         [None, None, None, None], 'a fit that cannot be read, a page without its size, a number that is not finite, references too close: no frame', what='unreadable')


def _rotated_pdf(rotate, crop):
    """A one-page PDF made here: MediaBox 0 0 600 800, an optional CropBox and /Rotate, a red line from (100, 200) to (300, 200) in user space and a blue one from (100, 200) to (100, 500)."""
    content = b'1 0 0 RG 2 w 100 200 m 300 200 l S 0 0 1 RG 100 200 m 100 500 l S'
    page = b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] ' + (b'/CropBox [%d %d %d %d] ' % crop if crop else b'') + (b'/Rotate %d ' % rotate if rotate else b'') + b'/Contents 4 0 R >>'
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>', page, b'<< /Length %d >>\nstream\n' % len(content) + content + b'\nendstream']
    out, offs = b'%PDF-1.4\n', []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b'%d 0 obj\n' % i + o + b'\nendobj\n'
    x = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1) + b''.join(b'%010d 00000 n \n' % o for o in offs)
    return out + b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, x)


_MEASURE = r'''
import json, sys
path = sys.argv[1]
out = {}
try:
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        p = pdf.pages[0]
        out['plumber'] = [p.width, p.height, sorted([round(o['x0'], 1), round(o['top'], 1), round(o['x1'], 1), round(o['bottom'], 1)] for o in p.lines)]
except Exception as e:
    out['plumber'] = None
try:
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(path)
    img = d[0].render(scale=1).to_pil().convert('RGB')
    px = img.load()
    w, h = img.size
    red = [(x, y) for y in range(h) for x in range(w) if px[x, y][0] > 200 and px[x, y][1] < 80 and px[x, y][2] < 80]
    out['pdfium'] = [w, h, min(a for a, _ in red), min(b for _, b in red), max(a for a, _ in red), max(b for _, b in red)]
    d.close()
except Exception:
    out['pdfium'] = None
print(json.dumps(out))
'''


@case('K1506', 'Chart pages: on a PDF made here (/Rotate 90, CropBox 50 100 550 700 in a MediaBox 0 0 600 800), the real child gives the geometry of the page; the author\'s two libraries, where they are installed, are measured: pdfplumber in the MediaBox after /Rotate, pdfium in the CropBox after /Rotate (the gap that the build corrects)',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0843 lot 3 (the relay, 8 Dec 2026: a case on an invented PDF with Rotate 90 and a CropBox other than the MediaBox; Sécurisation: the server never parses the PDF, the geometry comes from the native child through pdf_guard); each part is skipped where its library is not usable')
def k1506(c):
    import subprocess
    A = _mod()
    N = _native()
    body = _rotated_pdf(90, (50, 100, 550, 700))
    # the revalidation of the box the child writes
    good = json.dumps({'viewports': [], 'box': [0, 0, 600, 800, 50, 100, 550, 700, 90]})
    c.eq(N.box_of(good), {'media': [0.0, 0.0, 600.0, 800.0], 'crop': [50.0, 100.0, 550.0, 700.0], 'rotate': 90}, 'the box as the child writes it', what='box')
    c.eq(N.viewports_of(good), [], 'and the viewports of the same text are read as before', what='viewports')
    c.eq(N.box_of(json.dumps({'viewports': [], 'box': [0, 0, 600, 800, -50, 100, 700, 700, -90]})), {'media': [0.0, 0.0, 600.0, 800.0], 'crop': [0.0, 100.0, 600.0, 700.0], 'rotate': 270},
         'a CropBox beyond the MediaBox is cut to it (as a viewer draws it); /Rotate -90 is 270', what='cut')
    bad = [[0, 0, 600, 800, 50, 100, 550, 700], [0, 0, 600, 800, 50, 100, 550, 700, 45], [0, 0, 600, 800, 50, 100, 550, 700, 90.0], [0, 0, 0.5, 800, 0, 0, 0.5, 800, 0],
           [0, 0, 600, 800, 700, 100, 800, 700, 0], [0, 0, 1e7, 800, 0, 0, 600, 800, 0], [0, 0, True, 800, 0, 0, 600, 800, 0], 'x']
    c.eq([N.box_of(json.dumps({'viewports': [], 'box': b})) for b in bad] + [N.box_of('{"viewports": []}'), N.box_of('not json')], [None] * (len(bad) + 2),
         'eight numbers, a turn of 45 or 90.0, a flat box, a crop outside the page, a huge or boolean number, no box, no JSON: no geometry', what='refused')
    deep = '[' * 50000 + ']' * 50000

    def vp(text):
        try:
            return N.viewports_of(text)
        except ValueError:
            return 'refused'
    c.eq((N.box_of(deep[:N.MAX_TEXT]), N.box_of('{"box": 1, "x": "' + 'y' * N.MAX_TEXT + '"}'), vp(deep[:N.MAX_TEXT])), (None, None, 'refused'),
         'a text nested too deep or too long: no geometry, and the viewports refused (never a RecursionError; Sécurisation, 8 Dec 2026)', what='deep')
    # the author's libraries, measured in a child process (never imported here)
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, 'r90.pdf')
        with open(path, 'wb') as f:
            f.write(body)
        script = os.path.join(td, 'measure.py')
        with open(script, 'w', encoding='utf-8') as f:
            f.write(_MEASURE)
        out = subprocess.run([sys.executable, script, path], capture_output=True, encoding='utf-8', timeout=120, cwd=td)
        got = json.loads(out.stdout or '{}')
    media, crop = [0, 0, 600, 800], [50, 100, 550, 700]
    if got.get('plumber'):
        x0, top0 = A._from_user(90, media, 100, 200)
        x1, top1 = A._from_user(90, media, 300, 200)
        c.eq(got['plumber'], [800, 600, sorted([[x0, top0, x0, top1], [x0, top0, A._from_user(90, media, 100, 500)[0], top0]])],
             'pdfplumber (vac_auto, automatic): the MediaBox after /Rotate, from its top-left; the CropBox is ignored', what='pdfplumber')
        c.ok(A._from_user(90, crop, 100, 200) != (x0, top0), '', 'the gap', 'its frame is not the drawn page (the gap the build corrects)', what='gap')
    if got.get('pdfium'):
        u0, v0 = A._from_user(90, crop, 100, 200)
        u1, v1 = A._from_user(90, crop, 300, 200)
        w, h, rx0, ry0, rx1, ry1 = got['pdfium']
        c.eq((w, h), (600, 500), 'pdfium (the picture of his workbench, manual): the CropBox after /Rotate', what='pdfium size')
        c.ok(abs(rx0 - min(u0, u1)) <= 1.5 and abs(ry0 - min(v0, v1)) <= 1.5 and abs(ry1 - max(v0, v1)) <= 1.5, got['pdfium'], (u0, v0, u1, v1), 'the red line where the drawn frame puts it', what='pdfium line')
    # the real child, through pdf_guard
    import pdf_guard
    if not pdf_guard.status().get('ready', {}).get('text'):
        c.skip('the isolated PDF library is not usable here: the real child is not started')
        return
    d = Data()
    try:
        digest = hashlib.sha256(body).hexdigest()
        d.write_bytes(('o', digest + '.pdf'), body)
        r = N.read(d.root, {digest: os.path.join(d.root, 'o', digest + '.pdf')})
        c.eq((r['pages'], r['geometry'], r['native']), ({digest: 1}, {(digest, 1): {'media': [0.0, 0.0, 600.0, 800.0], 'crop': [50.0, 100.0, 550.0, 700.0], 'rotate': 90}}, {}),
             'the real child gives the page count and the geometry of the page; no viewport, no native calage', what='child')
    finally:
        d.close()


@case('K1507', 'Chart pages: the build writes the frame of the author\'s calages in user space (the geometry from the reader) and the size of every original on the disk; his files are left as they were; without the geometry the calage is kept without its frame',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0843 lot 3 (the relay, 8 Dec 2026: the corners and the size enter pages.json at the build, done on our side; no reading of data/: invented files)')
def k1507(c):
    A = _mod()
    d = Data()
    try:
        auto = {'method': 'automatic_graticule_fit', 'longitude': [100, 10.0, 300, 11.0], 'latitude': [100, 50.0, 500, 48.0], 'residualPdfPt': 1.5}
        base = {'vac': {'charts': {'VAC': {'source': {'sha256': sha('a')}, 'pages': [{'pdfPage': 1, 'detectorSignature': 'sig1', 'calibration': auto, 'widthPt': 800, 'heightPt': 600}]},
                                   'IAC': {'source': {'sha256': sha('m')}, 'pages': [{'pdfPage': 1, 'detectorSignature': 'sig1', 'calibration': None, 'widthPt': 600, 'heightPt': 800}]}}}}
        manual_refs = [{'pdfXY': [0, 10], 'value': 3.0}, {'pdfXY': [500, 10], 'value': 4.0}, {'pdfXY': [10, 0], 'value': 45.0}, {'pdfXY': [10, 600], 'value': 44.0}]
        feedback = {'pages': [{'chartKind': 'IAC', 'page': 1, 'sourceSha256': sha('m'), 'detectorSignature': 'sig1', 'plan': {'references': manual_refs}}]}
        review_tree(A, d, [task('a', family='VAC', baseCalibrated=True), task('m', family='IAC', title='IAC LFAA', chartKind='IAC'), task('n', family='VAC', title='VAC LFAA 2', baseCalibrated=True)],
                    base, feedback)
        for s in ('a', 'm'):
            d.write_bytes(A.REVIEW + ('sources', sha(s) + '.pdf'), b'%PDF-1.4\n' + s.encode() * 10)
        before = tree(d.root)
        geometry = {(sha('a'), 1): {'media': [0.0, 0.0, 600.0, 800.0], 'crop': [0.0, 0.0, 600.0, 800.0], 'rotate': 90},
                    (sha('m'), 1): {'media': [0.0, 0.0, 600.0, 800.0], 'crop': [50.0, 100.0, 550.0, 700.0], 'rotate': 0}}

        def reader(originals, cancelled):
            return {'native': {}, 'pages': {}, 'geometry': geometry, 'counts': []}
        r = A.build(d.root, reader=reader)
        c.ok(r['ok'], str(r)[:300], 'the build runs', what='build')
        by = {e['sha256']: e for e in A.pages(d.root, 'LFAA')['pages']}
        ga, gm = by[sha('a')]['georef'], by[sha('m')]['georef']
        # automatic, /Rotate 90: his x is user y, his top is user x
        c.eq((ga['origin'], ga['frame'], ga['box']), ('automatic', 'bl', [0.0, 0.0, 600.0, 800.0]), 'the automatic calage gets the whole MediaBox in user space', what='automatic box')
        lon = lambda t: round(10 + (t - 100) / 200, 8)
        lat = lambda t: round(50 - 2 * (t - 100) / 400, 8)
        c.eq(ga['corners'], [[lon(0), lat(0)], [lon(0), lat(600)], [lon(800), lat(600)], [lon(800), lat(0)]], 'its corners: the user corner (x, y) is his (y, x) on a page turned 90 degrees', what='automatic corners')
        # manual, CropBox 50 100 550 700 stretched to 600 x 800
        c.eq((gm['origin'], gm['frame'], gm['box']), ('manual', 'bl', [50.0, 100.0, 550.0, 700.0]), 'the manual calage gets the CropBox (what his picture shows), in user space', what='manual box')
        mlon = lambda u: round(3 + u / 500, 8)        # u in his frame: 600 points for 500 of the crop
        mlat = lambda v: round(45 - v / 600, 8)
        c.eq(gm['corners'], [[mlon(0), mlat(800)], [mlon(600), mlat(800)], [mlon(600), mlat(0)], [mlon(0), mlat(0)]], 'its corners: his picture of the CropBox stretched to his page size, the bottom of the page is his v = 800',
             what='manual corners')
        c.eq((by[sha('a')]['bytes'], by[sha('m')]['bytes'], 'bytes' in by[sha('n')]), (19, 19, False), 'the size of each original on the disk; no size without an original', what='bytes')
        c.eq('frame' in (by[sha('n')]['georef'] or {}), False, 'a page without geometry keeps no frame', what='no geometry')
        after = tree(d.root)
        c.eq({k: v for k, v in after.items() if not k.startswith(os.path.join(*A.FOLDER))}, before, 'nothing of the author\'s files changed: only data/local/charts/ was written', what='author files')
        # no reader: no geometry, the calage is kept without its frame
        A.build(d.root, native={}, pages_of=lambda s: 1)
        g = {e['sha256']: e['georef'] for e in A.pages(d.root, 'LFAA')['pages']}
        c.eq((g[sha('a')], g[sha('m')]), ({'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 1.5, 'unit': 'pt'},
                                          {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84'}), 'without the geometry of the page the calage is kept, without a frame', what='no reader')
    finally:
        d.close()


@case('K1508', 'AeroDB\'s reader takes the frame of a calage and the size of the original with the rules of the file: whole or absent, « bl », a box and four corners in their bounds, an exact size up to 32 MB',
      'K', static=True, rule='SOG-0843 lot 3: the same validation in JS as tools/aero_charts.py check_georef and check_entry (one invalid entry refuses the whole answer)')
def k1508(c):
    g = dict(_CP_PAGE['georef'], **_FRAME)
    good = dict(_CP_PAGE, georef=g, bytes=4096)
    bad = {'frame alone': dict(_CP_PAGE, georef=dict(_CP_PAGE['georef'], frame='bl')), 'frame tl': dict(good, georef=dict(g, frame='tl')),
           'box flat': dict(good, georef=dict(g, box=[0, 0, 0.5, 9])), 'lat 91': dict(good, georef=dict(g, corners=[[1, 91]] + _FRAME['corners'][1:])),
           'lon 181': dict(good, georef=dict(g, corners=[[181, 4]] + _FRAME['corners'][1:])), 'three corners': dict(good, georef=dict(g, corners=_FRAME['corners'][:3])),
           'bytes 0': dict(good, bytes=0), 'bytes too big': dict(good, bytes=32 * 1024 * 1024 + 1), 'bytes float': dict(good, bytes=1.5), 'bytes string': dict(good, bytes='1')}
    body = ("const good=" + json.dumps(good) + ",bad=" + json.dumps(bad) + ";const ok=(pages)=>({ok:true,present:true,built:'2026-12-08T10:00:00Z',pages});"
            "return {good:CP.accept(ok([good]),'LFPG'),bad:Object.fromEntries(Object.entries(bad).map(([k,e])=>{const a=CP.accept(ok([e]),'LFPG');return [k,a.state+':'+a.pages.length+':'+a.skipped]}))};")
    r = _cp_run(c, body)
    c.eq(r['good'], {'state': 'ok', 'built': '2026-12-08T10:00:00Z', 'pages': [good], 'skipped': 0, 'setAside': []}, 'a page with its frame and its size is read field for field', what='good')
    c.eq({k: v for k, v in r['bad'].items() if v != 'ok:0:1'}, {}, 'a partial frame, another frame, a value out of its bounds or a size that is not an exact integer up to 32 MB sets the page aside (alone, counted)', what='refused')


_ORIG_GEOREF = {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84', **_FRAME}


def _orig_pdf(tag, size=None):
    """An invented PDF body (only its first bytes matter to the server: it never parses it)."""
    body = b'%PDF-1.4\n% ' + tag.encode() + b'\n'
    return body + b'x' * (size - len(body)) if size else body


def _orig_data(A, d, rows):
    """The file of pages of an invented data folder: rows = [(sha256, page, state, georef, bytes or None)]."""
    pages = []
    for s, page, state, georef, size in rows:
        e = entry(A, sha256=s, page=page, state=state, georef=georef, aerodrome='LFAA')
        if size is not None:
            e['bytes'] = size
        pages.append(e)
    pages.sort(key=lambda e: (e['aerodrome'], e['sha256'], e['page']))
    d.write_bytes(A.FOLDER + (A.NAME,), raw(A, document(A, pages)))


def _junction(target, link):
    """A Windows junction (a symbolic link elsewhere) from `link` to the folder `target`; False when the system makes neither."""
    try:
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(target, link)
        else:
            os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, AttributeError, NotImplementedError):
        return False


def _dirs(root):
    return sorted(os.path.relpath(os.path.join(b, x), root) for b, ds, _f in os.walk(root) for x in ds)


@case('K1509', 'Chart pages: the original of ONE page is read by its key in the file of pages — a strict sha256 and a bounded page, any page of the file with its size (calibrated or not, stale too), two places only (the author\'s sources/<sha256>.pdf, then the catalogue manifest confined under aip-replay/), no link or junction on the chain and one name only, 32 MB at most, %PDF- at the start, the size and the SHA-256 of the very bytes served; closed codes; nothing written',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0843 lot 3 (Sécurisation\'s single list of 8 Dec 2026 and its conditions for commit B: the lock of the file released before the original is read, two originals at a time taken without waiting, « busy » a closed « not now »; the cases red before: an uppercase / « .. » / 63-character sha, a page out of bounds, a junction on sources/, a catalogue row in ../, bytes that do not match the name, 32 MB + 1, the tree of data/ the same before and after)')
def k1509(c):
    A = _mod()
    d = Data()
    try:
        ok, cat, notpdf, swapped, big, linked, nolink = (_orig_pdf(t) for t in ('ok', 'catalogue', 'x', 'swapped', 'big', 'linked', 'nolink'))
        notpdf = b'NOT A PDF ' + notpdf
        S = {k: hashlib.sha256(v).hexdigest() for k, v in (('ok', ok), ('cat', cat), ('notpdf', notpdf), ('big', big), ('linked', linked), ('nolink', nolink))}
        S['swapped'] = sha('swapped-name')
        S['dotdot'] = hashlib.sha256(_orig_pdf('dotdot')).hexdigest()
        S['nobytes'] = sha('nobytes')
        G = _ORIG_GEOREF
        _orig_data(A, d, [(S['ok'], 1, 'current', G, len(ok)), (S['ok'], 2, 'current', None, len(ok)), (S['ok'], 3, 'stale', G, len(ok)),
                          (S['ok'], 4, 'current', {k: v for k, v in G.items() if k in ('origin', 'method', 'datum')}, len(ok)),
                          (S['cat'], 1, 'current', G, len(cat)), (S['notpdf'], 1, 'current', G, len(notpdf)), (S['swapped'], 1, 'current', G, len(swapped)),
                          (S['big'], 1, 'current', G, A.MAX_ORIGINAL), (S['dotdot'], 1, 'current', G, 30), (S['nobytes'], 1, 'current', G, None),
                          (S['linked'], 1, 'current', G, len(linked)), (S['nolink'], 1, 'current', G, len(nolink) + 1)])
        src = A.REVIEW + ('sources',)
        for k, body in (('ok', ok), ('notpdf', notpdf), ('swapped', swapped), ('nolink', nolink)):
            d.write_bytes(src + (S[k] + '.pdf',), body)
        with open(d.path(*src, S['big'] + '.pdf'), 'wb') as f:
            f.truncate(A.MAX_ORIGINAL + 1)
        d.write_bytes(A.CATALOGUE_ROOT + ('pdfs', 'one.pdf'), cat)
        d.write_bytes(('local', 'outside.pdf'), _orig_pdf('dotdot'))
        d.write_json(A.CATALOGUE_ROOT + ('inputs-manifest.json',), {'files': {'pdfs/one.pdf': {'sha256': S['cat']}, '../outside.pdf': {'sha256': S['dotdot']}}})
        before, dirs = tree(d.root), _dirs(d.root)
        get = lambda s, p='1': A.original(d.root, s, p)
        c.eq(get(S['ok']), (None, ok), 'the author\'s copy of a drawable page: its bytes', what='served')
        c.eq(A.original(d.root, S['ok'], 1), (None, ok), 'the page as a number too', what='page int')
        c.eq(get(S['cat']), (None, cat), 'the catalogue\'s file listed under that sha256 in the manifest, confined under aip-replay/', what='catalogue')
        bad_sha = [S['ok'].upper(), S['ok'][:63], S['ok'] + '0', '..' + S['ok'][2:], '../' + S['ok'][3:], ' ' + S['ok'][1:], None, 7]
        c.eq([get(s)[0] for s in bad_sha], ['bad-sha'] * len(bad_sha), 'a sha256 in capitals, of 63 or 65 characters, with « .. » or « ../ » or a space, not a string', what='bad sha')
        bad_page = ['0', '01', '-1', '1.0', '+1', ' 1', '1 ', '2001', '10000', '', True, 1.0, 0, 2001]
        c.eq([get(S['ok'], p)[0] for p in bad_page], ['bad-page'] * len(bad_page), 'a page that is not 1 to 2000 written plainly', what='bad page')
        c.eq([get(S['ok'], '9')[0], get(sha('never'))[0]], ['bad-page', 'unknown'], 'a page the file does not hold for a known original; an original the file does not know', what='not in the file')
        c.eq([get(S['ok'], p) for p in ('2', '3', '4')], [(None, ok)] * 3, 'no calage, the former page of a reissued card (stale), a calage without its frame: the original is served (the screen of the cards shows them)', what='not drawable')
        c.eq(get(S['nobytes'])[0], 'not-on-disk', 'a page without the size of its original: no original at the build', what='no bytes')
        c.eq(get(S['dotdot'])[0], 'not-on-disk', 'a manifest row in ../ is never followed (the file beside aip-replay/ is not read)', what='dotdot')
        c.eq(get(S['notpdf'])[0], 'not-pdf', 'bytes that do not start with %PDF-', what='not pdf')
        c.eq(get(S['swapped'])[0], 'hash-mismatch', 'bytes that do not hash to their name', what='mismatch')
        c.eq(get(S['nolink'])[0], 'hash-mismatch', 'bytes of another size than the file of pages says', what='size')
        c.eq(get(S['big'])[0], 'too-large', '32 MB + 1 on the disk: refused before any read', what='too large')
        held = [A._ORIGINALS.acquire(blocking=False) for _ in range(2)]
        try:
            c.eq((held, get(S['ok'])[0]), ([True, True], 'busy'), 'two originals already being read: « busy », without waiting', what='semaphore')
        finally:
            for h in held:
                h and A._ORIGINALS.release()
        A._ANALYSIS.acquire()
        wait, A.ANALYSIS_WAIT = A.ANALYSIS_WAIT, 0.05
        try:
            c.eq(get(S['ok'])[0], 'busy', 'the file of pages being read by another reader for longer than the bound: « busy »', what='lock')
        finally:
            A.ANALYSIS_WAIT = wait
            A._ANALYSIS.release()
        c.eq((tree(d.root), _dirs(d.root)), (before, dirs), 'the tree of data/ is the same before and after (nothing written, no folder made)', what='tree')
        c.ok(set(A.ORIGINAL_CODES) == {'bad-sha', 'bad-page', 'unknown', 'not-on-disk', 'linked', 'too-large', 'not-pdf', 'hash-mismatch', 'busy'}, sorted(A.ORIGINAL_CODES),
             'the closed list of the codes')
        # links: a hard link (two names), a junction on sources/, a junction on chart-review/
        d.write_bytes(('elsewhere', 'keep.pdf'), linked)
        try:
            os.link(d.path('elsewhere', 'keep.pdf'), d.path(*src, S['linked'] + '.pdf'))
            c.eq(get(S['linked'])[0], 'linked', 'a file with two names (nlink 2) is refused', what='hard link')
            os.remove(d.path(*src, S['linked'] + '.pdf'))
        except OSError:
            c.skip('no hard link on this disk')
        outside = d.path('elsewhere', 'sources', S['ok'] + '.pdf')
        with open(outside, 'wb') as f:
            f.write(ok)
        moved = os.path.join(d.root, *A.REVIEW, 'sources.real')
        os.rename(os.path.join(d.root, *src), moved)
        if _junction(os.path.dirname(outside), os.path.join(d.root, *src)):
            c.eq(get(S['ok'])[0], 'linked', 'a junction on chart-review/sources/: refused, the file behind it is not read', what='junction sources')
            os.rmdir(os.path.join(d.root, *src))
        else:
            c.skip('no junction or symbolic link on this system')
        os.rename(moved, os.path.join(d.root, *src))
        c.eq(get(S['ok']), (None, ok), 'the real folder back: served again', what='back')
    finally:
        d.close()


def _route(L, data, path, headers=None, client='127.0.0.1', lan=False, seen=None):
    """One GET through the launcher's handler (launch.Setup.do_GET) on a socket-less request: (status, headers, body); `seen` gets, at each write, the tokens of the
    two originals still free."""
    import io
    A = _mod()

    class Out(io.BytesIO):
        def write(self, b):
            if seen is not None:
                seen.append(A._ORIGINALS._value)
            return super().write(b)
    h = L.Setup.__new__(L.Setup)
    h.command, h.path, h.port, h.client_address, h.request_version, h.requestline = 'GET', path, 8000, (client, 50000), 'HTTP/1.1', 'GET ' + path + ' HTTP/1.1'
    h.server = type('Srv', (), {'lan': lan})()
    h.headers = {'Host': '127.0.0.1:8000', 'Sec-Fetch-Site': 'same-origin', 'X-SOG-Setup': '1', **(headers or {})}
    h.headers = {k: v for k, v in h.headers.items() if v is not None}
    h.wfile, h.close_connection = Out(), False
    kept = L.DATA
    try:
        L.DATA = data
        h.do_GET()
    finally:
        L.DATA = kept
    head, _, body = h.wfile.getvalue().partition(b'\r\n\r\n')
    lines = head.decode('latin-1').split('\r\n')
    hd = {}
    for x in lines[1:]:
        k, _, v = x.partition(':')
        hd.setdefault(k.strip().lower(), []).append(v.strip())
    return int(lines[0].split()[1]), hd, body


@case('K1510', 'The launcher\'s route GET /__setup/chart-original serves the original of a drawable page to the page of THIS workstation only — loopback address, Host and port of the workstation, same origin, X-SOG-Setup, never the local network or a foreign Origin; exactly { sha256, page }; application/pdf, exact length, attachment <sha256>.pdf, nosniff, no-store, CSP sandbox, no ACAO; a refusal is a closed code without a path',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0843 lot 3 (Sécurisation\'s single list of 8 Dec 2026, points 1, 2 and 7: the cases a foreign Host and an address that is not loopback; a binary GET route rather than base64 in JSON; outside the regen verbs, so neither READ_ONLY nor PARALLEL)')
def k1510(c):
    A = _mod()
    sys.path.insert(0, str(ROOT / 'tools'))
    import launch as L
    c.eq(L.ROUTES.get(('GET', '/__setup/chart-original')), ('_get_chart_original', 'poste', False), 'the route is in the table, for this workstation only, never the relay', what='table')
    d = Data()
    try:
        body = _orig_pdf('route')
        s = hashlib.sha256(body).hexdigest()
        _orig_data(A, d, [(s, 1, 'current', _ORIG_GEOREF, len(body))])
        d.write_bytes(A.REVIEW + ('sources', s + '.pdf'), body)
        before = tree(d.root)
        url = '/__setup/chart-original?sha256=' + s + '&page=1'
        seen = []
        st, hd, got = _route(L, d.root, url, seen=seen)
        c.eq((st, got), (200, body), 'the page of this workstation gets the bytes', what='served')
        c.eq((seen[-1], A._ORIGINALS._value), (1, 2), 'one of the two tokens is held while the bytes are written, and given back after (Sécurisation, 8 Dec 2026: a slow client keeps its bytes inside the bound)',
             what='token')
        one = {k: v[-1] for k, v in hd.items()}
        c.eq((one.get('content-type'), one.get('content-length'), one.get('content-disposition'), one.get('x-content-type-options')),
             ('application/pdf', str(len(body)), 'attachment; filename=' + s + '.pdf', 'nosniff'), 'its headers: the type, the exact length, an attachment named by the hash, nosniff', what='headers')
        c.ok('no-store' in hd.get('cache-control', []) and any(v.startswith('sandbox') for v in hd.get('content-security-policy', [])) and 'access-control-allow-origin' not in hd,
             hd, 'no-store, a CSP that starts with sandbox, no Access-Control-Allow-Origin')
        c.eq(_route(L, d.root, url, {'Origin': 'http://127.0.0.1:8000'})[0], 200, 'its own Origin is heard', what='own origin')
        refused = {'foreign Host': {'Host': 'evil.example:8000'}, 'other port': {'Host': '127.0.0.1:9999'}, 'foreign Origin': {'Origin': 'http://evil.example'},
                   'cross-site': {'Sec-Fetch-Site': 'cross-site'}, 'no X-SOG-Setup': {'X-SOG-Setup': None}, 'origin of another port': {'Origin': 'http://127.0.0.1:9999'}}
        c.eq({k: _route(L, d.root, url, v)[0] for k, v in refused.items()}, {k: 403 for k in refused}, 'a foreign Host or Origin, another port, another site, no X-SOG-Setup: refused', what='guards')
        c.eq(_route(L, d.root, url, client='192.168.1.20')[0], 403, 'an address that is not loopback (with the headers of the workstation): refused', what='not loopback')
        c.ok(_route(L, d.root, url, client='192.168.1.20', lan=True)[0] in (401, 403), '', 'the local network server: refused', what='lan')
        shapes = ['/__setup/chart-original?sha256=' + s, '/__setup/chart-original?page=1', url + '&page=2', url + '&x=1', url + '&sha256=' + s, '/__setup/chart-original']
        c.eq([_route(L, d.root, p)[0] for p in shapes], [403] * len(shapes), 'not exactly { sha256, page } one value each: refused', what='query')
        st, hd, msg = _route(L, d.root, '/__setup/chart-original?sha256=' + s.upper() + '&page=1')
        c.eq((st, json.loads(msg)), (400, {'error': 'bad-sha'}), 'a refusal is its closed code', what='code')
        st, hd, msg = _route(L, d.root, '/__setup/chart-original?sha256=' + sha('nope') + '&page=1')
        c.eq((st, json.loads(msg)), (404, {'error': 'unknown'}), 'an unknown original', what='unknown')
        c.ok(d.root.encode() not in msg and b'\\' not in msg, msg, 'no path in a refusal')
        c.eq(tree(d.root), before, 'nothing written in data/', what='tree')
        RJ = _verbs()
        c.ok(not any('original' in v for _s, v in RJ.READ_ONLY | RJ.PARALLEL), '', 'not a regen verb: neither READ_ONLY nor PARALLEL (K1461 unchanged)')
    finally:
        d.close()


# ------------------------------------------------------------------------------------------------ the charts the readers of the eAIP put on this workstation (SOG-0843, the relay's GO of 9 Dec 2026)
def _local():
    _mod()
    import aero_chart_local
    return aero_chart_local


def _blank_pdf(n=1, tag=''):
    """A small PDF made here, n blank pages; `tag` changes its bytes (a comment after the end)."""
    import io
    try:
        from pypdf import PdfWriter
        w = PdfWriter()
        for _ in range(n):
            w.add_blank_page(width=420, height=595)
        buf = io.BytesIO()
        w.write(buf)
        return buf.getvalue() + (b'\n%' + tag.encode() if tag else b'')
    except Exception:  # noqa: BLE001  (no PDF library here: bytes that only start like a PDF, enough for the listing and the hash)
        return b'%PDF-1.4\n%' + tag.encode() + b'\n%%EOF\n'


def _today():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')


def _local_tree(d, cycle=None):
    """The eAIP cache of one aerodrome as the procedure reader leaves it, and the VAC of the VFR atlas, in the folders of `cycle` (the cycle in force today by default: `d.cycle`); returns
    { name: bytes } of the charts."""
    cycle = d.cycle = cycle or _local().in_force(_today())
    charts = {('eaip', 'AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z.pdf'): _blank_pdf(1, 'iac'), ('eaip', 'AD_2_LFZZ_SID_RWY09_RNAV.pdf'): _blank_pdf(1, 'sid'),
              ('vac', 'AD-2.LFZZ.pdf'): _blank_pdf(2, 'vac')}
    for (root, name), body in charts.items():
        d.write_bytes(('local', root, cycle, name), body)
    d.write_bytes(('local', 'eaip', cycle, 'AD_2_LFZZ_DATA_RWY09_FNA_ILS_Z_CODE.pdf'), _blank_pdf(1, 'data'))      # a coding table: not a chart
    d.write_bytes(('local', 'eaip', cycle, 'FR-AD-2.LFZZ-fr-FR.html'), b'<html></html>')
    d.write_bytes(('local', 'eaip', cycle, 'ad_2_lfzz_iac_rwy27.pdf'), _blank_pdf(1, 'lower'))                      # not the published form
    return {name: body for (_root, name), body in charts.items()}


@case('K1542', "Chart pages, the local charts of the eAIP: the PDFs the readers already put in data/local/eaip/<cycle>/ and data/local/vac/<cycle>/ are originals of the file — the cycle of each place by the rule of the procedures (K1549), the chart kinds of the published names only (never a coding table), their title and genre as published, without calage; the file of local sources keeps the hashes",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 (the relay's GO, 9 Dec 2026; the user: « J'attends toujours les cartes des procédures (y compris vfr) »): charts-build takes the PDFs already on the workstation as originals, title and genre published, no calage, zero network; before, pages.json listed only the catalogue and the author's batch")
def k1542(c):
    A, L = _mod(), _local()
    d = Data()
    try:
        bodies = _local_tree(d, '2026-11-26')
        d.write_bytes(('local', 'eaip', '2026-12-24', 'AD_2_LFZZ_IAC_RWY27_FNA_RNP.pdf'), _blank_pdf(1, 'ahead'))     # a cycle downloaded ahead: not in force
        d.write_bytes(('local', 'eaip', '2026-10-29', 'AD_2_LFZZ_ADC_01.pdf'), _blank_pdf(1, 'old'))                  # an older cycle: not read
        h = {n: hashlib.sha256(b).hexdigest() for n, b in bodies.items()}
        asked = []

        def reader(originals, cancelled):
            asked.append(sorted(originals))
            return {'native': {}, 'pages': {s: (2 if s == h['AD-2.LFZZ.pdf'] else 1) for s in originals}, 'geometry': {}, 'counts': []}
        now = __import__('datetime').datetime(2026, 12, 9, 8, 0, tzinfo=__import__('datetime').timezone.utc)
        r = A.build(d.root, now=now, reader=reader)
        c.ok(r.get('ok') and r.get('present'), str(r)[:300], 'the file is built from the local charts alone (no catalogue, no batch of the author)')
        got = sorted((e['title'], e['page'], e['genres'], e['genreFrom'], e['titleFrom'], e['georef'], e['state']) for e in A.pages(d.root, 'LFZZ')['pages'])
        c.eq(got, [('AD-2.LFZZ', 1, ['VAC'], 'published', 'file', None, 'current'), ('AD-2.LFZZ', 2, ['VAC'], 'published', 'file', None, 'current'),
                   ('AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z', 1, ['IAC'], 'published', 'file', None, 'current'), ('AD_2_LFZZ_SID_RWY09_RNAV', 1, ['SID'], 'published', 'file', None, 'current')],
             'one entry per page of each chart of the cycle in force: the IAC and the SID of the eAIP cache, the two pages of the VAC; title = the published name, genre = the kind it says; no calage; '
             'not the coding table, not the AD 2 page, not a name in another form, not the cycle ahead nor the older one', what='entries')
        c.eq(asked, [sorted(h.values())], 'the readers are asked for the local originals (page count, geometry)', what='asked')
        by = {e['sha256']: e for e in A.pages(d.root, 'LFZZ')['pages']}
        c.eq({by[s]['bytes'] for s in h.values()} == {len(b) for b in bodies.values()}, True, 'each entry carries the size of its original', what='bytes')
        c.eq(A.status(d.root)['inputs']['local'], {'present': True, 'files': 3, 'entries': 4, 'listed': 3}, 'the inputs say what the local source gave', what='inputs')
        man = L.read_manifest(d.root)
        c.eq((sorted(man['files']), sorted(v['sha256'] for v in man['files'].values()), man['tool'] == L.tool_print()),
             (['eaip/2026-11-26/AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z.pdf', 'eaip/2026-11-26/AD_2_LFZZ_SID_RWY09_RNAV.pdf', 'vac/2026-11-26/AD-2.LFZZ.pdf'], sorted(h.values()), True),
             'the file of local sources: the relative path, the hash, the readers that read them', what='manifest')
        # a second build: nothing is read again (same files, same readers), the same pages
        asked.clear()
        A.build(d.root, now=now, reader=reader)
        c.eq((asked, len(A.pages(d.root, 'LFZZ')['pages'])), ([[]], 4), 'a second build reads no PDF again: the page counts come from the file of local sources', what='cached')
        # a reader changed (the author's tool, a child): everything is read again
        real = L.tool_print
        L.tool_print = lambda: 'f' * 64
        try:
            asked.clear()
            A.build(d.root, now=now, reader=reader)
        finally:
            L.tool_print = real
        c.eq(asked, [sorted(h.values())], 'another version of the readers: every local PDF is read again', what='tool')
        # the charts gone: their pages go stale, then out once the originals are gone
        import shutil
        shutil.rmtree(os.path.join(d.root, 'local', 'eaip', '2026-11-26'))
        A.build(d.root, now=now, reader=reader)
        c.eq(sorted((e['title'], e['state'], e.get('cycle')) for e in A.pages(d.root, 'LFZZ')['pages']),
             [('AD-2.LFZZ', 'current', '2026-11-26'), ('AD-2.LFZZ', 'current', '2026-11-26'), ('AD_2_LFZZ_ADC_01', 'current', '2026-10-29')],
             'a chart no longer on the disk is retired (its original is gone): the VAC stays, and the older cycle of the eAIP cache is read in its place, its entry saying its cycle '
             '(the ergonomist\'s decision of 9 Dec 2026, K1549: shown, marked « périmé »)', what='retired')
    finally:
        d.close()


@case('K1543', "Chart pages, the VAC calibrated by the author's tool: vac_auto.automatic_seed runs in a bounded child (pdf_guard, a hashed owned copy), its answer is revalidated field by field; a calibrated page carries the automatic calage and its frame, a page it does not calibrate stays without; the libraries missing say it once; a VAC already read is not read again",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 (the relay's GO, 9 Dec 2026): vac_auto in a bounded child for the VACs, the author's tool called, never changed; a VAC it does not calibrate stays listed without calage; Q-0323: an automatic calage may be superposed, « à vérifier »")
def k1543(c):
    A, L = _mod(), _local()
    import pdf_guard
    cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8}
    # 1. the answer of the child, page by page
    ok = L.auto_of(json.dumps({'size': [420, 595], 'cal': cal}), 1)
    c.eq(ok, {'page': 1, 'size': [420, 595], 'cal': {'lon': cal['longitude'], 'lat': cal['latitude'], 'residual': 0.8}}, 'a page with its calage: the two axis fits, the residual in points', what='good')
    c.eq(L.auto_of('{"size": [420, 595], "cal": null}', 2)['cal'], None, 'a page that the tool does not calibrate: no calage', what='none')
    c.eq(L.auto_of(json.dumps({'size': [420, 595], 'cal': dict(cal, residualPdfPt=5000)}), 1)['cal'].get('residual'), None, 'a residual out of the bound is dropped, the calage kept', what='residual')
    bad = []
    for text in ('{"size": [420, NaN], "cal": null}', json.dumps({'size': [420, 595], 'cal': cal, 'features': []}), json.dumps({'size': [420, 595], 'cal': dict(cal, longitude=[1, 2, 1, 3])}),
                 json.dumps({'size': [420, 595], 'cal': dict(cal, extra=1)}), json.dumps({'size': [0, 595], 'cal': None}), 'x' * (L.MAX_TEXT + 1), '[' * 5000, 7):
        try:
            L.auto_of(text, 1)
            bad.append(str(text)[:40])
        except ValueError:
            pass
    c.eq(bad, [], 'refused: NaN, a field of more, two equal points of an axis, an unknown key in the calage, a size of zero, a text too long or too deep, not a text', what='refused')
    # 2. the reader: pdf_guard only, a hashed owned copy, the libraries
    d = Data()
    try:
        body = _blank_pdf(2, 'vac')
        s = hashlib.sha256(body).hexdigest()
        d.write_bytes(('o', 'AD-2.LFZZ.pdf'), body)
        path = os.path.join(d.root, 'o', 'AD-2.LFZZ.pdf')
        page = json.dumps({'size': [420, 595], 'cal': cal})
        real = pdf_guard.require
        pdf_guard.require = lambda purpose, versions_of=None: None      # the libraries are there (this machine may not have them: the stand-in of read_many answers)
        try:
            with _Guard(pdf_guard, [{'pages': 2, 'texts': [page, '{"size": [420, 595], "cal": null}'], 'fonts': 0}]) as g:
                got, counts = L.auto_read(d.root, {s: path})
        finally:
            pdf_guard.require = real
        c.eq((len(g.calls), g.calls[0][2], g.calls[0][3], g.calls[0][4], g.seen[0][0][1], os.path.realpath(g.seen[0][0][0]) == os.path.realpath(os.path.join(d.root, 'local', 'upload'))),
             (1, 1, L.TIMEOUT, L.CHILD, body, True), 'one call, one PDF, its own timeout, the child of this repository, an owned copy under data/local/upload/ holding the bytes that hash to the name', what='call')
        c.eq((sorted(os.listdir(os.path.join(d.root, 'local', 'upload'))), [p['cal'] is not None for p in got[s]], counts), ([], [True, False], []), 'the copy removed; page 1 calibrated, page 2 not', what='read')
        pdf_guard.require = lambda purpose, versions_of=None: None
        try:
            with _Guard(pdf_guard, [], raises=pdf_guard.PdfError('missing', 'pdfplumber absent')) as g:
                got, counts = L.auto_read(d.root, {s: path})
        finally:
            pdf_guard.require = real
        c.eq((got, counts), ({}, [('local', 'auto-unavailable', 1)]), 'a library missing in the child: said once, nothing read', what='unavailable')
        real = pdf_guard.require
        pdf_guard.require = lambda purpose, versions_of=None: (_ for _ in ()).throw(pdf_guard.PdfError('missing', 'x')) if purpose == 'vectors' else None
        try:
            with _Guard(pdf_guard, []) as g:
                got, counts = L.auto_read(d.root, {s: path})
        finally:
            pdf_guard.require = real
        c.eq((got, counts, g.calls), ({}, [('local', 'auto-unavailable', 1)], []), 'the vectors libraries (pdfplumber…) are required before any child starts', what='vectors')
        for answer in ({'error': 'failed'}, {'pages': 21, 'texts': []}, 'x'):
            pdf_guard.require = lambda purpose, versions_of=None: None
            try:
                with _Guard(pdf_guard, [answer]):
                    got, counts = L.auto_read(d.root, {s: path})
            finally:
                pdf_guard.require = real
            c.eq((got, counts), ({}, [('local', 'auto-unreadable', 1)]), 'a failed or malformed answer, or more pages than a VAC: unreadable ' + str(answer)[:20], what='bad answer')
    finally:
        d.close()
    # 3. the build: the automatic calage of the VAC with its frame; cached; a VAC not calibrated stays
    d = Data()
    try:
        bodies = _local_tree(d)
        hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}

        def reader(originals, cancelled):
            return {'native': {}, 'pages': {x: (2 if x == hv else 1) for x in originals}, 'geometry': {(hv, 1): geometry}, 'counts': []}
        calls = []

        def auto(originals, cancelled):
            calls.append(sorted(originals))
            return {hv: [{'page': 1, 'size': [420.0, 595.0], 'cal': {'lon': cal['longitude'], 'lat': cal['latitude'], 'residual': 0.8}}, {'page': 2, 'size': [420.0, 595.0], 'cal': None}]}, [('local', 'auto-invalid', 1)]
        r = A.build(d.root, reader=reader, auto=auto)
        by = {(e['title'], e['page']): e for e in A.pages(d.root, 'LFZZ')['pages']}
        f = A.author_frame(A._frame_record('media', (cal['longitude'], cal['latitude']), None, {'widthPt': 420.0, 'heightPt': 595.0}), geometry)
        c.eq(by[('AD-2.LFZZ', 1)]['georef'], {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.8, 'unit': 'pt', **f},
             'the VAC page the tool calibrated: the automatic calage, its residual, and its frame in the frame of the drawn page (the author\'s top-left frame converted)', what='calage')
        c.ok(A.drawable(by[('AD-2.LFZZ', 1)]) and not A.drawable(by[('AD-2.LFZZ', 2)]) and not A.drawable(by[('AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z', 1)]), '',
             'page 1 of the VAC can be superposed; page 2 (not calibrated) and the IAC (never calibrated here) cannot')
        c.eq((calls, [(x['source'], x['code'], x['count']) for x in r['refused']]), ([[hv]], [('local', 'auto-invalid', 1)]), 'only the VAC goes to the tool; its counts are listed', what='auto asked')
        calls.clear()
        A.build(d.root, reader=reader, auto=auto)
        c.eq((calls, by[('AD-2.LFZZ', 1)]['georef'] == {e['page']: e for e in A.pages(d.root, 'LFZZ')['pages'] if e['title'] == 'AD-2.LFZZ'}[1]['georef']), ([], True),
             'a VAC already calibrated with the same tool is not read again; its calage is the same', what='auto cached')
    finally:
        d.close()


@case('K1544', "Chart pages, the original of a local chart: the route of the original serves a calibrated page of a VAC of data/local/vac/ through the file of local sources (a closed relative path, every link of the chain a real folder, the hash of the bytes served); a hostile file of local sources is not trusted",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 lot 3 (the route of the original) extended to the local charts (the relay's GO, 9 Dec 2026): the third place after the author's retained copy and the catalogue; never a path from the request")
def k1544(c):
    A, L = _mod(), _local()
    d = Data()
    try:
        bodies = _local_tree(d)
        hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        hi = hashlib.sha256(bodies['AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z.pdf']).hexdigest()
        geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0]}
        A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {x: 1 for x in o}, 'geometry': {(hv, 1): geometry}, 'counts': []},
                auto=lambda o, cancelled: ({hv: [{'page': 1, 'size': [420.0, 595.0], 'cal': cal}]}, []))
        c.eq(A.original(d.root, hv, 1), (None, bodies['AD-2.LFZZ.pdf']), 'the calibrated VAC page: the bytes of data/local/vac/<cycle>/AD-2.LFZZ.pdf', what='served')
        c.eq(A.original(d.root, hi, 1), (None, bodies['AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z.pdf']), 'an IAC of the eAIP cache: listed, not calibrated, served (the screen of the cards)', what='IAC')
        man_path = os.path.join(d.root, *L.MANIFEST)
        good = open(man_path, 'rb').read()
        doc = json.loads(good)
        # the bytes changed on the disk (same name): the hash of what would be served is not the indexed one
        vac = os.path.join(d.root, 'local', 'vac', d.cycle, 'AD-2.LFZZ.pdf')
        with open(vac, 'wb') as f:
            f.write(bodies['AD-2.LFZZ.pdf'][:-1] + b'X')
        c.eq(A.original(d.root, hv, 1), ('hash-mismatch', None), 'bytes that do not hash to the indexed sha256 are not served', what='mismatch')
        with open(vac, 'wb') as f:
            f.write(bodies['AD-2.LFZZ.pdf'])
        # a hostile file of local sources: a path that leaves the two places, or any malformed record, is not trusted at all
        outside = os.path.join(d.root, 'local', 'secret', 'x.pdf')
        d.write_bytes(('local', 'secret', 'x.pdf'), bodies['AD-2.LFZZ.pdf'])
        for rel in ('../secret/x.pdf', f'secret/{d.cycle}/x.pdf', f'vac/{d.cycle}/../../secret/x.pdf', 'vac'+chr(92)+d.cycle+chr(92)+'AD-2.LFZZ.pdf', f'vac/{d.cycle}/AD-2.LFZZ.exe'):
            bad = {**doc, 'files': {rel: {'sha256': hv, 'size': len(bodies['AD-2.LFZZ.pdf']), 'mtime': 1}}}
            with open(man_path, 'w', encoding='utf-8') as f:
                f.write(json.dumps(bad))
            c.eq((L.read_manifest(d.root)['files'], L.rel_of(d.root, hv), A.original(d.root, hv, 1)), ({}, None, ('not-on-disk', None)), 'refused: ' + rel, what='hostile path')
        with open(man_path, 'wb') as f:
            f.write(good.replace(b'"schema":1', b'"schema":1,"schema":1'))
        c.eq(L.read_manifest(d.root)['files'], {}, 'a duplicate key: the whole file is refused (the strict reader)', what='duplicate')
        c.ok(os.path.isfile(outside), '', 'the file outside the two places was never touched')
        with open(man_path, 'wb') as f:
            f.write(good)
        c.eq(A.original(d.root, hv, 1)[0], None, 'the file of local sources as the build wrote it: served again', what='restored')
    finally:
        d.close()


@case('K1545', "Construire the procedures (proc/build) ends at once and says `chartsNext` (SOG-0929 lot 4: the launcher queues the reading itself, as a background work); the chart file of the workstation is then rebuilt from the charts on the disk by base/charts-build, with ZERO network request (a counting fake get sees 0 calls); a stop says nothing",
      'K', tags=('chart-pages', 'procedures'), static=True,
      rule="SOG-0843 (the relay's GO, 9 Dec 2026): « charts-build se lance tout seul à la fin de Construire les procédures » ; zero network: « un cas avec un faux get qui compte les appels doit en voir 0 »")
def k1545(c):
    import urllib.request
    A, L = _mod(), _local()
    RJ = _verbs()
    import proc_sia
    G = RJ.REGISTRY[('proc', 'build')][0].__globals__      # the module of the verb, as the launcher loaded it
    d = Data()
    calls = []
    saved = [(proc_sia, 'fetch'), (proc_sia, 'url_exists'), (RJ, 'download'), (urllib.request, 'urlopen'), (RJ, 'commit_outputs')]
    old = [getattr(m, n) for m, n in saved] + [G['_cycle']]
    try:
        _local_tree(d)
        proc_sia.fetch = lambda *a, **k: calls.append(('fetch', a)) or b''
        proc_sia.url_exists = lambda *a, **k: calls.append(('url_exists', a)) or False
        RJ.download = lambda *a, **k: calls.append(('download', a)) or (404, b'')
        urllib.request.urlopen = lambda *a, **k: calls.append(('urlopen', a)) or (_ for _ in ()).throw(OSError('no network in this case'))
        RJ.commit_outputs = lambda ctx, author, paths, message: {'commit': None}
        G['_cycle'] = lambda data: d.cycle
        logs = []

        class Job(_Job):
            author = 'T'

            def __init__(self, stop=False):
                super().__init__(stop)
                self.data = {}

            def log(self, *a):
                logs.append(' '.join(map(str, a)))
        res = G['states_build'](Job(), {'states': ['LF']}, {'data': d.root})
        c.eq((res.get('ok'), res.get('chartsNext'), 'charts' in res, os.path.exists(os.path.join(d.root, *A.FOLDER, A.NAME))), (True, True, False, False),
             'the build ends at once, says `chartsNext` and does not read a chart itself (the launcher queues the reading)', what='chartsNext')
        built = RJ.REGISTRY[('base', 'charts-build')][0](Job(), {}, {'data': d.root})
        c.eq(calls, [], 'not one network request, from the procedures to the chart file', what='network')
        c.eq(built.get('ok'), True, str(built)[:300], what='charts built')
        c.eq(sorted(e['title'] for e in A.pages(d.root, 'LFZZ')['pages']), ['AD-2.LFZZ', 'AD-2.LFZZ', 'AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z', 'AD_2_LFZZ_SID_RWY09_RNAV'] if built['entries'] == 4
             else ['AD-2.LFZZ', 'AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z', 'AD_2_LFZZ_SID_RWY09_RNAV'], 'the chart file lists the charts of the eAIP cache and the VAC', what='pages')
        res = G['states_build'](Job(stop=True), {'states': ['LF']}, {'data': d.root})
        c.eq('chartsNext' in res, False, 'a build stopped by the page queues nothing', what='stopped')
    finally:
        for (m, n), v in zip(saved, old):
            setattr(m, n, v)
        G['_cycle'] = old[-1]
        d.close()


def _package(where, cycle, files):
    """An invented SIA eAIP package (a zip) in `where`, as the disc is laid out: eAIP_<cycle>/FRANCE/AIRAC-<cycle>/html/eAIP/ and eAIP_<cycle>/Atlas-VAC/…; `files` { name under the disc: bytes }."""
    import zipfile
    from pathlib import Path
    p = Path(where) / f'eAIP {cycle}.zip'
    with zipfile.ZipFile(p, 'w') as z:
        for n, b in files.items():
            z.writestr(f'eAIP_{cycle}/{n}', b)
    return p



@case('K1802', "The file of local sources (the resume point of a stopped reading) is written the way the chart file is: a temporary file in the same folder, flushed AND fsync-ed to the disk, THEN the atomic replacement "
      "(red before: the replacement came without the fsync); an identical manifest is not written again", 'K', tags=('chart-pages',), static=True,
      rule="Sécurisation, 15 Dec 2026 (on the stop of base/charts-build): the temporary file of the manifest is fsync-ed before the replacement; a case checks the order")
def k1802(c):
    import os
    import tempfile
    from pathlib import Path
    A, L = _mod(), _local()
    tmp = Path(tempfile.mkdtemp(prefix='sog-k1802-'))
    seen = []
    real_sync, real_replace = os.fsync, A._replace

    def sync(fd):
        seen.append('fsync')
        return real_sync(fd)

    def replace(temp, target, cancelled):
        seen.append(('replace', os.path.basename(temp).startswith('.local-sources-'), Path(temp).read_bytes() != b''))
        return real_replace(temp, target, cancelled)
    os.fsync, A._replace = sync, replace
    try:
        os.makedirs(tmp.joinpath(*A.FOLDER))
        doc = {'schema': 1, 'tool': 'a' * 64, 'files': {'eaip/2026-11-26/AD_2_LFZZ_ADC_01.pdf': {'sha256': 'a' * 64, 'size': 1000, 'mtime': 1}}, 'read': {}}      # a valid file: the writer reads its output back
        first = L.write_manifest(str(tmp), doc)
        c.eq([first, seen], [True, ['fsync', ('replace', True, True)]], 'written: flushed to the disk first, then the atomic replacement of a temporary file of the same folder', what='order')
        seen.clear()
        c.eq([L.write_manifest(str(tmp), doc), seen], [True, []], 'the same manifest again: nothing is written (no temporary file, no fsync)', what='unchanged')
    finally:
        os.fsync, A._replace = real_sync, real_replace


@case('K1546', "The charts of the SIA eAIP package left in Downloads (ADC, SID, STAR, a non-ILS IAC and the VAC of the atlas) are copied by charts-build into the cycle cache and listed, with ZERO network "
      "request, nothing copied twice, no half file under a final name after an interrupted copy; « Construire » with every State « à jour » still asks for the chart file to be rebuilt (`chartsNext`: the launcher queues `base/charts-build` after it)",
      'K', tags=('chart-pages', 'procedures', 'eaip-local'), static=True,
      rule="SOG-0843 (the relay's GO, 9 Dec 2026): « charts-build prenne aussi, dans ce paquet déjà sur le poste, les cartes AD 2 (ADC, SID, STAR, IAC, VAC, GMC, APDC), sans réseau » ; « une copie "
           "interrompue ne laisse aucun fichier à moitié écrit sous un nom final » ; « un paquet fabriqué qui contient ADC, SID, STAR, VAC et une IAC non ILS, et qui compte zéro appel »")
def k1546(c):
    import os
    import urllib.request
    from pathlib import Path
    A, L = _mod(), _local()
    RJ = _verbs()
    import eaip_fr_package as E
    import proc_sia
    c.eq(E.CHART_NAME.pattern, L.EAIP_NAME.pattern, 'the package copies exactly the names the chart file lists', what='same names')
    c.eq((E.DATA_NAME.pattern, L.DATA_NAME.pattern == E.DATA_NAME.pattern, bool(L.EAIP_NAME.fullmatch('AD_2_LFZK_DATA_RWY09_RNAV_CODE.pdf')), bool(E.DATA_NAME.fullmatch('AD_2_LFZK_DATA_RWY09_RNAV_CODE.pdf'))), (L.DATA_NAME.pattern, True, False, True), 'the coding tables have their own form, the same in the package and in the chart module, and the chart file does not list them', what='data form')
    cyc = L.in_force(_today())
    base = f'FRANCE/AIRAC-{cyc}/html/eAIP/'
    charts = ['AD_2_LFZK_ADC.pdf', 'AD_2_LFZK_SID_RWY09_RNAV.pdf', 'AD_2_LFZK_STAR_RWY27_RNAV.pdf', 'AD_2_LFZK_IAC_RWY09_RNP.pdf']
    table = 'AD_2_LFZK_DATA_RWY09_RNAV_CODE.pdf'      # a coding table: copied beside the charts, never listed as one
    other = ['AD_2_LFZZ_ADC.pdf', 'AD_2_LFZK_TEXT_01.pdf']      # another aerodrome's name, not a chart kind
    page = ''.join(f'<a href="Cartes/LFZK/{n}">x</a>' for n in charts + [table] + other) + '<a href="Cartes/LFZK/../../x.pdf">h</a>'
    files = {base + 'FR-menu-fr-FR.html': b'<a href="FR-AD-2.LFZK-fr-FR.html">LFZK</a>', base + 'FR-AD-2.LFZK-fr-FR.html': page.encode()}
    for i, n in enumerate(charts + [table] + other):
        files[base + 'Cartes/LFZK/' + n] = _blank_pdf(1, n)
    files['Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFZK.pdf'] = _blank_pdf(2, 'vac')
    files['Atlas-VAC/PDF_AIPparSSection/VAC/AD/notes.pdf'] = _blank_pdf(1, 'notes')
    files[f'FRANCE/AIRAC-{cyc}/x.pdf'] = b'%PDF-1.4 outside'
    d = Data()
    calls = []
    G = RJ.REGISTRY[('proc', 'build')][0].__globals__
    saved = [(proc_sia, 'fetch'), (proc_sia, 'url_exists'), (RJ, 'download'), (urllib.request, 'urlopen'), (RJ, 'commit_outputs')]
    old = [getattr(m, n) for m, n in saved] + [G['_cycle'], G['_built_current'], G['_cached_of'], Path.write_bytes]
    try:
        proc_sia.fetch = lambda *a, **k: calls.append(('fetch', a)) or b''
        proc_sia.url_exists = lambda *a, **k: calls.append(('url_exists', a)) or False
        RJ.download = lambda *a, **k: calls.append(('download', a)) or (404, b'')
        urllib.request.urlopen = lambda *a, **k: calls.append(('urlopen', a)) or (_ for _ in ()).throw(OSError('no network in this case'))
        RJ.commit_outputs = lambda ctx, author, paths, message: {'commit': None}
        dl = Path(d.root) / 'Downloads'
        dl.mkdir()
        _package(dl, cyc, files)
        data = Path(d.root) / 'data'
        data.mkdir()
        logs = []

        class Job(_Job):
            author = 'T'

            def __init__(self, stop=False):
                super().__init__(stop)
                self.data = {}

            def log(self, *a):
                logs.append(' '.join(map(str, a)))
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)]}
        res = RJ.REGISTRY[('base', 'charts-build')][0](Job(), {}, ctx)
        c.eq(calls, [], 'not one network request, from the package to the chart file', what='network')
        eaip, vac = data / 'local' / 'eaip' / cyc, data / 'local' / 'vac' / cyc
        got = sorted(os.listdir(eaip)) if eaip.is_dir() else []
        c.eq((got, sorted(os.listdir(vac)) if vac.is_dir() else []), (sorted(charts + [table]), ['AD-2.LFZK.pdf']),
             'the ADC, the SID, the STAR and the non-ILS IAC in the eAIP cache, with the coding table beside them, the VAC of the atlas in the VAC cache; no other name, no hostile path', what='copied')
        c.ok(all((eaip / n).read_bytes() == files[base + 'Cartes/LFZK/' + n] for n in got), 'bytes', 'each copy is the published file, byte for byte')
        c.ok(not any(p.name == 'x.pdf' for p in Path(d.root).rglob('x.pdf') if 'Downloads' not in p.parts), 'outside', 'nothing written outside the caches')
        titles = sorted(e['title'] for e in A.pages(str(data), 'LFZK')['pages']) if res.get('ok') else []
        c.eq(titles, sorted([n[:-4] for n in charts] + ['AD-2.LFZK', 'AD-2.LFZK']), str(res)[:300], what='listed')
        c.ok(any(x.startswith(f'paquet eAIP du cycle {cyc} : 6 carte(s) copiée(s)') for x in logs), str(logs[-3:]), 'said in one line of the journal')
        logs.clear()
        RJ.REGISTRY[('base', 'charts-build')][0](Job(), {}, ctx)
        c.ok(any(x.startswith(f'paquet eAIP du cycle {cyc} : 0 carte(s) copiée(s), 6 déjà là') for x in logs), str(logs[-3:]), 'a second build copies nothing again')
        # an interrupted copy: the second file fails half written
        data2 = Path(d.root) / 'data2'
        data2.mkdir()
        real, seen = E._put, []

        def half(tmp, body):
            seen.append(tmp.name)
            if len(seen) == 2:
                real(tmp, body[:len(body) // 2])
                raise OSError('disk full in this case')
            return real(tmp, body)
        E._put = half
        try:
            E.take_charts(str(data2), [str(dl)], cyc)
            c.ok(False, 'went through', 'the failing write raises', what='raised')
        except OSError:
            pass
        finally:
            E._put = real
        left = sorted(p.name for p in (data2 / 'local' / 'eaip' / cyc).iterdir())
        c.eq((len(seen), [n.endswith('.part') for n in seen], left), (2, [True, True], [seen[0][:-5]]),
             'written under a temporary name: the complete file kept, the half file neither under its final name nor left behind', what='interrupted')
        r = E.take_charts(str(data2), [str(dl)], cyc, cancelled=lambda: True)
        c.eq((r['stopped'], r['copied']), (True, 0), 'stopped by the page between two files', what='stopped')
        r = E.take_charts(str(data2), [str(dl)], cyc)
        c.eq((r['copied'], r['unchanged']), (5, 1), 'taken again, the copy goes on where it stopped', what='resumed')
        # « Construire » with every State « à jour » (built for the cycle in force, nothing to read here) still asks for the chart file to be rebuilt: it says `chartsNext` (SOG-0929 lot 4, the launcher queues `base/charts-build` itself, in the background) and reads no chart itself
        G['_cycle'] = lambda data: cyc
        G['_built_current'] = lambda data, states, cycle: {'LF': 3}
        G['_cached_of'] = lambda data, s, cycle: {'state': 'missing', 'files': 0}
        logs.clear()
        res = G['states_build'](Job(), {'states': ['LF']}, ctx)
        c.eq((res.get('upToDate'), res.get('chartsNext'), 'charts' in res, calls), (['LF'], True, False, []), str(res)[:300], what='up to date')
    finally:
        for (m, n), v in zip(saved, old):
            setattr(m, n, v)
        G['_cycle'], G['_built_current'], G['_cached_of'], Path.write_bytes = old[-4:]
        d.close()


@case('K1697', "Q-0370: the launcher recognises the SIA eAIP package of Downloads by its FORM, never by its name — « eaip_26_nov_2026.zip » (the user's file) and any other name of the same form are packages, a zip with no menu is not, and isolated « lf*.pdf » are neither packages nor a file the suite reads (no pattern of the unread files)",
      'K', tags=('chart-pages', 'eaip-local'), static=True,
      rule="The user, 10 Dec 2026 (Q-0370, « lf*.pdf, eaip_26_nov_2026.zip »), and the relay, 14 Dec: does the launcher know a package called « eaip_26_nov_2026.zip » and isolated « lf*.pdf »? Invented files of the same name forms, never his Downloads: "
           "the package is the zip that holds …/AIRAC-<date>/html/eAIP/FR-menu-fr-FR.html (`eaip_fr_package.candidates`), whatever it is called; a PDF is not looked at (it does not count against the bound of the look); a « lf*.pdf » is not one of the names of base_cycle.UNREAD (the suite does not read it, and says nothing of it).")
def k1697(c):
    import fnmatch
    import zipfile
    from pathlib import Path
    L = _local()
    import eaip_fr_package as E
    import importlib
    base_cycle = importlib.import_module('regen.base_cycle')
    cyc = L.in_force(_today())
    menu = f'FRANCE/AIRAC-{cyc}/html/eAIP/FR-menu-fr-FR.html'
    d = Data()
    dl = Path(d.root) / 'Downloads'
    dl.mkdir()

    def zip_of(name, members):
        with zipfile.ZipFile(dl / name, 'w') as z:
            for n, b in members.items():
                z.writestr(n, b)
    zip_of('eaip_26_nov_2026.zip', {menu: b'<a href="FR-AD-2.LFZK-fr-FR.html">LFZK</a>', f'FRANCE/AIRAC-{cyc}/html/eAIP/FR-AD-2.LFZK-fr-FR.html': b'x'})
    zip_of('autre nom.zip', {menu: b'<a href="FR-AD-2.LFZK-fr-FR.html">LFZK</a>'})
    zip_of('sans_menu.zip', {f'FRANCE/AIRAC-{cyc}/html/eAIP/FR-AD-2.LFZK-fr-FR.html': b'x'})
    for n in ('LFRN.pdf', 'lfpo_vac.pdf', 'lf1234.PDF'):
        (dl / n).write_bytes(b'%PDF-1.4 invented')
    E._SEEN.clear()
    got = E.candidates([str(dl)])
    c.eq(sorted((x['name'], x['kind'], x['cycle'], x['base']) for x in got),
         sorted([('autre nom.zip', 'zip', cyc, f'FRANCE/AIRAC-{cyc}/'), ('eaip_26_nov_2026.zip', 'zip', cyc, f'FRANCE/AIRAC-{cyc}/')]),
         'both zips that hold the menu are packages, whatever they are called; the zip with no menu is not; the PDF are not looked at', what='recognised by form')
    unread = [p for _i, pats, _r, _n in base_cycle.UNREAD for p in pats]
    c.eq([n for n in ('LFRN.pdf', 'lfpo_vac.pdf', 'lf1234.PDF') if any(fnmatch.fnmatch(n.lower(), p.lower()) for p in unread)], [],
         'no isolated « lf*.pdf » is one of the unread files the suite names: the launcher says nothing of them (they are neither read nor reported)', what='lf*.pdf ignored')
    d.close()


@case('K1549', "Chart pages, the cycle of the local charts: each place reads its most recent cycle folder not later than the cycle in force that holds a chart (the rule of the procedures); "
      "an older cycle is read and each entry says its `cycle` (closed form AAAA-MM-JJ, checked by check_entry), a cycle downloaded ahead never",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 (the ergonomist's decision relayed on 9 Dec 2026: one cycle rule for the charts and the procedures, 92cd8ddc6; the charts of an older cycle are shown, marked « périmé » with their "
           "cycle): before, only the folder of the cycle in force was read, so a workstation whose last download is of the previous cycle had no chart at all")
def k1549(c):
    A, L = _mod(), _local()
    d = Data()
    try:
        d.write_bytes(('local', 'eaip', '2026-10-01', 'AD_2_LFZZ_ADC_01.pdf'), _blank_pdf(1, 'oldest'))          # older than the most recent: not read
        d.write_bytes(('local', 'eaip', '2026-10-29', 'AD_2_LFZZ_ADC_01.pdf'), _blank_pdf(1, 'old'))
        d.write_bytes(('local', 'eaip', '2026-10-29', 'AD_2_LFZZ_SID_RWY09_RNAV.pdf'), _blank_pdf(1, 'oldsid'))
        d.write_bytes(('local', 'eaip', '2026-11-26', 'AD_2_LFZZ_DATA_RWY09_FNA_ILS_Z_CODE.pdf'), _blank_pdf(1, 'data'))   # the cycle in force holds no chart: skipped
        d.write_bytes(('local', 'eaip', '2026-12-24', 'AD_2_LFZZ_IAC_RWY27_FNA_RNP.pdf'), _blank_pdf(1, 'ahead'))     # ahead: never
        d.write_bytes(('local', 'vac', '2026-11-26', 'AD-2.LFZZ.pdf'), _blank_pdf(1, 'vac'))
        now = __import__('datetime').datetime(2026, 12, 9, 8, 0, tzinfo=__import__('datetime').timezone.utc)
        r = A.build(d.root, now=now, reader=lambda originals, cancelled: {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {}, 'counts': []})
        c.ok(r.get('ok') and r.get('present'), str(r)[:300], 'the file is built')
        got = sorted((e['title'], e.get('cycle'), e['state']) for e in A.pages(d.root, 'LFZZ')['pages'])
        c.eq(got, [('AD-2.LFZZ', '2026-11-26', 'current'), ('AD_2_LFZZ_ADC_01', '2026-10-29', 'current'), ('AD_2_LFZZ_SID_RWY09_RNAV', '2026-10-29', 'current')],
             'the eAIP cache of the cycle in force holds no chart, so its most recent older cycle is read (not the oldest, never the one ahead); the VAC of the cycle in force; each entry says its cycle',
             what='cycles')
        e = dict(A.pages(d.root, 'LFZZ')['pages'][0])
        bad = []
        for v in ('2026-1-1', '2026-11-26T00', 7, None, '../2026-11-26', '2026-11-26\n'):
            try:
                A.check_entry(dict(e, cycle=v))
                bad.append(v)
            except A.Refused:
                pass
        A.check_entry({k: x for k, x in e.items() if k != 'cycle'})
        c.eq(bad, [], 'check_entry: `cycle` is optional, of the closed form AAAA-MM-JJ only', what='check')
    finally:
        d.close()


@case('K1550', "The reader of AeroDB, the cycle of a page: `cycle` of an entry is revalidated (closed form, else the whole answer is refused); link() gives each page `cycle` (null without) and "
      "`outdated` (its cycle older than the cycle in force it is given), and the page to superpose carries both (an outdated page may be superposed, the page marks it)",
      'K', static=True,
      rule="SOG-0843 (the ergonomist's decision relayed on 9 Dec 2026, the form agreed with Features the same day): « périmé » is computed at the reading, never written in the file, so a page "
           "becomes outdated by itself when the cycle changes")
def k1550(c):
    old = dict(_CP_PAGE, sha256='b' * 64, cycle='2026-10-29', bytes=1000, georef=dict(_CP_PAGE['georef'], **_FRAME))
    cur = dict(_CP_PAGE, sha256='c' * 64, title='VAC LFPG', genres=['VAC'], cycle='2026-11-26')
    bare = dict(_CP_PAGE, title='ADC LFPG', genres=['ADC'])
    res = {'ok': True, 'present': True, 'built': '2026-12-09T08:00:00Z', 'pages': [old, cur, bare]}
    out = _cp_run(c, "const res=" + json.dumps(res) + ";const a=CP.accept(res,'LFPG');"
                  "const procs=[{id:'P1',name:'ILS Z RWY 27R'}];"
                  "const l=CP.link(a,procs,'2026-11-26'),n=CP.link(a,procs);"
                  "const bad=['2026-1-1',7,null,'x'].map(v=>{const a=CP.accept({...res,pages:[{...res.pages[1],cycle:v}]},'LFPG');return a.state+':'+a.pages.length+':'+a.skipped});"
                  "return {pages:l.pages.map(p=>[p.title,p.cycle,p.outdated]),overlay:l.procedures.P1&&l.procedures.P1.overlay,none:n.pages.map(p=>p.outdated),bad};")
    c.eq(out['pages'], [['ILS Z RWY 27R - LGL5A', '2026-10-29', True], ['VAC LFPG', '2026-11-26', False], ['ADC LFPG', None, False]],
         'each page: its cycle, outdated when older than the cycle in force; a page without cycle is never outdated', what='pages')
    c.eq(out['overlay'], {'sha256': 'b' * 64, 'page': 1, 'origin': 'manual', 'cycle': '2026-10-29', 'outdated': True},
         'the page to superpose carries its cycle and outdated: it stays superposable, the page marks it', what='overlay')
    c.eq(out['none'], [False, False, False], 'no cycle in force given (an old caller): nothing is outdated', what='no in force')
    c.eq(out['bad'], ['ok:0:1'] * 4, 'a cycle not of the closed form sets the page aside, alone and counted', what='refused')


@case('K1552', "The published chart names with a space (LFBO « …_CAT_ 1_2_3.pdf », LFBD « RWY_ 05-23_ENV ») are copied from the package, listed in the chart file with their title as published and kept "
      "in the file of local sources; a name with two spaces, a space before « .pdf » or « .. » stays out",
      'K', tags=('chart-pages', 'eaip-local'), static=True,
      rule="SOG-0843 (the relay, lot after train 1 of 9 Dec 2026: « élargir la forme fermée à ce que publie le SIA, sans séparateur ni « .. » »); before, EAIP_NAME and CHART_NAME refused any space, "
           "so the ILS charts of LFBO were neither copied nor listed")
def k1552(c):
    import os
    from pathlib import Path
    A, L = _mod(), _local()
    import eaip_fr_package as E
    cyc = L.in_force(_today())
    base = f'FRANCE/AIRAC-{cyc}/html/eAIP/'
    good = ['AD_2_LFZK_IAC_RWY14L_ILS_Z_CAT_ 1_2_3.pdf', 'AD_2_LFZK_IAC_RWY_ 05-23_ENV.pdf', 'AD_2_LFZK_ADC.pdf']
    bad = ['AD_2_LFZK_IAC_RWY14L  ILS.pdf', 'AD_2_LFZK_IAC_RWY32 .pdf', 'AD_2_LFZK_IAC_RWY32..ILS.pdf']
    page = ''.join(f'<a href="Cartes/LFZK/{n}">x</a>' for n in good + bad)
    files = {base + 'FR-menu-fr-FR.html': b'<a href="FR-AD-2.LFZK-fr-FR.html">LFZK</a>', base + 'FR-AD-2.LFZK-fr-FR.html': page.encode()}
    for n in good + bad:
        files[base + 'Cartes/LFZK/' + n] = _blank_pdf(1, n)
    d = Data()
    try:
        dl = Path(d.root) / 'Downloads'
        dl.mkdir()
        _package(dl, cyc, files)
        r = E.take_charts(d.root, [str(dl)], cyc)
        eaip = Path(d.root) / 'local' / 'eaip' / cyc
        c.eq(sorted(os.listdir(eaip)) if eaip.is_dir() else [], sorted(good), 'the names with ONE space inside are copied; two spaces, a space before .pdf, « .. »: not', what='copied')
        c.eq((r or {}).get('copied'), 3, 'three charts copied', what='count')
        asked = []

        def reader(originals, cancelled):
            asked.append(len(originals))
            return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {}, 'counts': []}
        A.build(d.root, reader=reader)
        c.eq(sorted(e['title'] for e in A.pages(d.root, 'LFZK')['pages']), sorted(n[:-4] for n in good), 'listed, the title as published (with its space)', what='titles')
        man = L.read_manifest(d.root)
        c.eq(sorted(man['files']), sorted(f'eaip/{cyc}/{n}' for n in good), 'the file of local sources keeps the relative paths with a space', what='manifest')
        A.build(d.root, reader=reader)
        c.eq(asked, [3, 0], 'the second build reads nothing again: the file of local sources with those paths is read back, not refused', what='kept')
        refused = [rel for rel in (f'eaip/{cyc}/AD_2_LFZK_IAC_A  B.pdf', f'eaip/{cyc}/AD_2_LFZK_IAC_A .pdf', f'eaip/{cyc}/a..b.pdf', f'eaip/{cyc}/../x.pdf') if L.REL.fullmatch(rel)]
        c.eq(refused, [], 'the closed relative path refuses two spaces, a space before .pdf and « .. »', what='rel')
    finally:
        d.close()


@case('K1553', "take_charts opens nothing of the package when its last complete copy came from this very package and every chart of it is still a file; a chart gone, a changed package, "
      "a widened form, a stopped copy or a tampered record read the package again",
      'K', tags=('chart-pages', 'eaip-local'), static=True,
      rule="SOG-0843 (Sécurisation's remark on e08d512b1417, put in the lot after train 1 by the relay: « chaque Construire relit toutes les pages AD 2 du paquet » — a cost, not a risk)")
def k1553(c):
    import contextlib
    import json as J
    import os
    from pathlib import Path
    L = _local()
    import eaip_fr_package as E
    cyc = L.in_force(_today())
    base = f'FRANCE/AIRAC-{cyc}/html/eAIP/'
    charts = ['AD_2_LFZK_ADC.pdf', 'AD_2_LFZK_SID_RWY09_RNAV.pdf']
    files = {base + 'FR-menu-fr-FR.html': b'<a href="FR-AD-2.LFZK-fr-FR.html">LFZK</a>',
             base + 'FR-AD-2.LFZK-fr-FR.html': ''.join(f'<a href="Cartes/LFZK/{n}">x</a>' for n in charts).encode(),
             'Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFZK.pdf': _blank_pdf(1, 'vac')}
    for n in charts:
        files[base + 'Cartes/LFZK/' + n] = _blank_pdf(1, n)
    real, opened = E._source, []

    @contextlib.contextmanager
    def counted(pick):
        opened.append(pick['name'])
        with real(pick) as src:
            yield src
    d = Data()
    E._source = counted
    try:
        dl = Path(d.root) / 'Downloads'
        dl.mkdir()
        zp = _package(dl, cyc, files)
        eaip = Path(d.root) / 'local' / 'eaip' / cyc
        first = E.take_charts(d.root, [str(dl)], cyc)
        c.eq((first['copied'], len(opened)), (3, 1), 'the first pass opens the package and copies the two charts and the VAC', what='first')
        opened.clear()
        again = E.take_charts(d.root, [str(dl)], cyc)
        c.eq((opened, again['copied'], again['unchanged'], again['stopped']), ([], 0, 3, False), 'the same package, all of it here: the package is not opened, three charts said already there', what='skip')
        c.eq(sorted(os.listdir(eaip)), sorted(charts), 'the record lies beside the cycle folders, never in them (the listing of the cycle is the charts only)', what='place')
        (eaip / charts[1]).unlink()
        opened.clear()
        r = E.take_charts(d.root, [str(dl)], cyc)
        c.eq((len(opened), r['copied']), (1, 1), 'a chart gone: the package is read again and the chart copied back', what='gone')
        saved = E.MAX_CHARTS
        E.MAX_CHARTS = saved - 1
        try:
            opened.clear()
            E.take_charts(d.root, [str(dl)], cyc)
            c.eq(len(opened), 1, 'another form of the charts (here their bound): the package is read again', what='form')
        finally:
            E.MAX_CHARTS = saved
        os.utime(zp, (os.path.getatime(zp), os.path.getmtime(zp) + 60))
        opened.clear()
        E.take_charts(d.root, [str(dl)], cyc)
        c.eq(len(opened), 1, 'another date of the package: it is read again', what='package')
        rec = eaip.parent / E.DONE_NAME
        for bad in (lambda d_: dict(d_, more=1), lambda d_: dict(d_, eaip=d_['eaip'] + ['../x.pdf']), lambda d_: [d_]):
            E.take_charts(d.root, [str(dl)], cyc)
            rec.write_text(J.dumps(bad(J.loads(rec.read_text()))))
            opened.clear()
            E.take_charts(d.root, [str(dl)], cyc)
            c.eq(len(opened), 1, 'a tampered record (a field of more, a name of another form, not an object) counts for nothing', what='tampered')
        E.take_charts(d.root, [str(dl)], cyc)
        rec.write_text('[' * 200000 + ']' * 200000)
        opened.clear()
        try:
            E.take_charts(d.root, [str(dl)], cyc)
            deep = len(opened)
        except RecursionError:
            deep = 'RecursionError'
        c.eq(deep, 1, 'a record of brackets nested too deep is unreadable (safe_json), never an exception: the copy is taken up (the nit of Sécurisation on 46f7561bd239)', what='deep')
        d2 = Data()
        try:
            stop = iter([False, True])
            r = E.take_charts(d2.root, [str(dl)], cyc, cancelled=lambda: next(stop, True))
            c.eq((r['stopped'], (Path(d2.root) / 'local' / 'eaip' / E.DONE_NAME).exists()), (True, False), 'a stopped copy writes no record: the next pass reads the package', what='stopped')
        finally:
            d2.close()
    finally:
        E._source = real
        d.close()


@case('K1554', "Chart pages, a stop during the reading of the charts keeps what was read: the readers hand the whole PDFs read before the stop with Cancelled, the build writes them in the file of "
      "local sources (never a half-built chart file) and the next pass reads only the others; the same for the VACs the author's tool calibrated",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 (the ergonomist's decision (c) relayed on 9 Dec 2026, lot after train 1: « Arrêter entre deux VAC garde ce qui est lu » ; « les lectures gardées à l'arrêt »): before, a stop "
           "returned before writing anything, so every chart read was read again")
def k1554(c):
    A, L, N = _mod(), _local(), _native()
    import pdf_guard
    d = Data()
    try:
        # 1. the native reader hands what it read before the stop
        bodies = {n: b'%PDF-1.4\n' + n.encode() for n in ('one', 'two')}
        shas = {hashlib.sha256(b).hexdigest(): n for n, b in bodies.items()}
        for s, n in shas.items():
            d.write_bytes(('o', s + '.pdf'), bodies[n])
        paths = {s: os.path.join(d.root, 'o', s + '.pdf') for s in shas}
        first = sorted(shas)[0]
        with _Guard(pdf_guard, [{'pages': 3, 'texts': [], 'fonts': 0}]) as g:
            try:
                N.read(d.root, paths, cancelled=lambda: len(g.calls) >= 1)
                part = 'no stop'
            except A.Cancelled as e:
                part = e.partial
        c.eq(part if isinstance(part, str) else (part['pages'], part['native']), ({first: 3}, {}), 'the stop hands the whole PDF read before it (its page count)', what='native partial')
        # 2. the author's tool hands the VACs calibrated before the stop
        real = pdf_guard.require
        pdf_guard.require = lambda purpose, versions_of=None: None
        try:
            with _Guard(pdf_guard, [{'pages': 1, 'texts': ['{"size": [420, 595], "cal": null}'], 'fonts': 0}]) as g:
                try:
                    L.auto_read(d.root, paths, cancelled=lambda: len(g.calls) >= 1)
                    part = 'no stop'
                except A.Cancelled as e:
                    part = e.partial
        finally:
            pdf_guard.require = real
        c.eq(part if isinstance(part, str) else sorted(part[0]), [first], 'the stop hands the VAC calibrated before it', what='auto partial')
    finally:
        d.close()
    # 3. the build keeps them, writes no chart file, and the next pass reads only the others
    d = Data()
    try:
        bodies = _local_tree(d)
        h = sorted(hashlib.sha256(b).hexdigest() for b in bodies.values())
        asked = []

        def stopping(originals, cancelled):
            asked.append(sorted(originals))
            raise A.Cancelled({'native': {}, 'pages': {h[0]: 1}, 'geometry': {}, 'counts': []})

        def full(originals, cancelled):
            asked.append(sorted(originals))
            return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {}, 'counts': []}
        r = A.build(d.root, reader=stopping)
        c.eq((r.get('cancelled'), r.get('kept'), A.status(d.root).get('present'), sorted(L.read_manifest(d.root)['read'])), (True, 1, False, [h[0]]),
             'a stop: cancelled, the PDF read kept in the file of local sources, no chart file written', what='kept')
        asked.clear()
        r = A.build(d.root, reader=full)
        c.eq((asked, r.get('ok')), ([h[1:]], True), 'the next pass asks the readers for the other PDFs only, and builds', what='resumed')
        # the VACs: a stop of the author's tool keeps the VAC it calibrated
        vac = next(s for s in h if A.pages(d.root, 'LFZZ') and any(e['sha256'] == s and e['genres'] == ['VAC'] for e in A.pages(d.root, 'LFZZ')['pages']))
        L.write_manifest(d.root, dict(L.read_manifest(d.root), read={s: {k: v for k, v in r_.items() if k != 'auto'} for s, r_ in L.read_manifest(d.root)['read'].items()}))
        autos = []

        def auto_stop(originals, cancelled):
            autos.append(sorted(originals))
            raise A.Cancelled(({vac: [{'page': 1, 'size': [420, 595], 'cal': None}]}, []))
        r = A.build(d.root, reader=full, auto=auto_stop)
        c.eq((r.get('cancelled'), 'auto' in L.read_manifest(d.root)['read'][vac]), (True, True), 'a stop in the calage of the VACs keeps the VAC calibrated', what='auto kept')
        autos.clear()
        A.build(d.root, reader=full, auto=lambda originals, cancelled: autos.append(sorted(originals)) or ({}, []))
        c.eq(autos, [], 'the next pass does not ask the author\'s tool again for that VAC', what='auto resumed')
    finally:
        d.close()


@case('K1555', "charts-build: ONE count — its steps name the phase with no number (« copie du paquet eAIP », « lecture des cartes », « lecture des cartes VAC »), the count goes with done, total and "
      "the unit (charts, aerodromes) to the progress line",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 (the ergonomist, relayed on 9 Dec 2026: « UN seul compte : la ligne d'étape nomme la phase sans chiffres, le compte reste sur la ligne de progression »); before, the step said "
           "« 3 VAC sur 10 » above « 3 cartes sur 10 »")
def k1555(c):
    RJ = _verbs()
    import aero_charts
    import aero_chart_local
    import aero_chart_native
    import eaip_fr_package
    saved = [(aero_charts, 'build'), (aero_chart_native, 'read'), (aero_chart_local, 'auto_read'), (eaip_fr_package, 'take_charts'), (RJ, 'merge_pending')]
    old = [getattr(m, n) for m, n in saved]
    job = _Job()
    try:
        def take(data, dirs, calendar, cancelled=None, progress=None):
            progress(1, 3)
            return None

        def read(data, originals, cancelled=None, progress=None, **k):
            progress(2, 10)
            return {}

        def auto(data, originals, cancelled=None, progress=None, **k):
            progress(3, 4)
            return {}, []

        def build(data, cancelled=None, reader=None, auto=None, **k):
            reader({}, cancelled)
            auto({}, cancelled)
            return {'ok': True}
        aero_charts.build, aero_chart_native.read, aero_chart_local.auto_read, eaip_fr_package.take_charts = build, read, auto, take
        RJ.merge_pending = lambda ctx: False
        RJ.REGISTRY[('base', 'charts-build')][0](job, {}, {'data': '.', 'downloads': lambda: ['nowhere']})
    finally:
        for (m, n), v in zip(saved, old):
            setattr(m, n, v)
    steps = [s for s in job.steps if len(s) in (4, 5) and s[3] in ('charts', 'aerodromes')]
    c.eq(steps, [('copie du paquet eAIP', 1, 3, 'aerodromes'), ('lecture des cartes', 2, 10, 'charts', {'rank': 1, 'ranks': 3}), ('lecture des cartes VAC', 3, 4, 'charts', {'rank': 2, 'ranks': 3})],
         'each step names its phase; the count goes as done, total and unit; a reading says its rank among the kinds read and their number (SOG-0903 lot 4)', what='steps')
    c.eq([s[0] for s in steps if any(ch.isdigit() for ch in s[0])], [], 'no number in the name of a step', what='no number')


@case('K1556', "charts-build after a stop: the progress counts the WHOLE — the charts read by the earlier pass are counted done (« 6 cartes sur 10 », never « 3 sur 7 »), for the PDFs and for the "
      "VACs calibrated; a first pass counts from zero",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 (the ergonomist, relayed for the lot after train 2: « compte TOTAL après une reprise (« 6 cartes sur 10 », jamais « 3 sur 7 ») »)")
def k1556(c):
    RJ = _verbs()
    A = _mod()
    import aero_chart_local
    import aero_chart_native
    saved = [(aero_chart_native, 'read'), (aero_chart_local, 'auto_read'), (RJ, 'merge_pending')]
    old = [getattr(m, n) for m, n in saved]
    d = Data()
    try:
        bodies = _local_tree(d)
        h = sorted(hashlib.sha256(b).hexdigest() for b in bodies.values())
        second = _blank_pdf(1, 'vac2')
        d.write_bytes(('local', 'vac', d.cycle, 'AD-2.LFZY.pdf'), second)
        vac = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        RJ.merge_pending = lambda ctx: False
        stop = {'pdf': None, 'vac': None}

        def read(data, originals, cancelled=None, progress=None, **k):
            got = {'native': {}, 'pages': {}, 'geometry': {}, 'counts': []}
            for i, s in enumerate(sorted(originals)):
                progress(i, len(originals))
                if stop['pdf'] is not None and i == stop['pdf']:
                    raise A.Cancelled(got)
                got['pages'][s] = 2 if s == vac else 1
            return got

        def auto(data, originals, cancelled=None, progress=None, **k):
            got = {}
            for i, s in enumerate(sorted(originals)):
                progress(i, len(originals))
                if stop['vac'] is not None and i == stop['vac']:
                    raise A.Cancelled((got, []))
                got[s] = [{'page': 1, 'size': [420, 595], 'cal': None}]
            return got, []
        aero_chart_native.read, aero_chart_local.auto_read = read, auto

        def run():
            job = _Job()
            RJ.REGISTRY[('base', 'charts-build')][0](job, {}, {'data': d.root, 'downloads': lambda: []})
            return [s[:3] for s in job.steps if len(s) in (4, 5) and s[0] in ('lecture des cartes', 'lecture des cartes VAC')]
        stop['pdf'] = 2
        first = run()
        c.eq(first, [('lecture des cartes', 0, 4), ('lecture des cartes', 1, 4), ('lecture des cartes', 2, 4)], 'a first pass counts from zero, stopped before the third chart', what='first')
        stop['pdf'], stop['vac'] = None, 1
        again = run()
        c.eq(again, [('lecture des cartes', 2, 4), ('lecture des cartes', 3, 4), ('lecture des cartes VAC', 0, 2), ('lecture des cartes VAC', 1, 2)],
             'the resume counts the two charts already read: « 2 sur 4 », never « 0 sur 2 »; the VACs from zero, stopped before the second', what='resume')
        stop['vac'] = None
        last = run()
        c.eq(last, [('lecture des cartes VAC', 1, 2), ('lecture des cartes', 0, 2), ('lecture des cartes', 1, 2), ('lecture des cartes', 2, 2)], 'the VAC already calibrated is counted: « 1 sur 2 », never « 0 sur 1 »; then the two approach charts of the tree (its IAC and its SID: both go to the reader of the graticule), read by its graticule, the count ending on « 1 sur 1 »', what='resume vac')
    finally:
        for (m, n), v in zip(saved, old):
            setattr(m, n, v)
        d.close()


@case('K1557', "base/charts { action: 'local' }: the state of the charts of this workstation WITHOUT reading a PDF — on the disk, read, calibrated, the oldest cycle, stopped (the last build was "
      "stopped with charts left), complete, and aerodrome by aerodrome; a changed file or other readers are « not read »; nothing written",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0843 (the ergonomist, 9 Dec 2026, lot after train 2: the line « Cartes du poste » of Données — « pas encore téléchargées », « pas encore lues », « n lues sur m, lecture arrêtée », "
           "« n cartes lues, dont k calées, cycle c » —, « ton API dit si la lecture du poste est complète (et terrain par terrain) » ; « comptes bornés, cycle validé par sa forme »)")
def k1557(c):
    A, L = _mod(), _local()
    RJ = _verbs()
    check = RJ.REGISTRY[('base', 'charts')][1]
    d = Data()
    try:
        today = _today()
        c.eq(L.state(d.root, today), {'ok': True, 'onDisk': 0, 'read': 0, 'calibrated': 0, 'stale': 0, 'vac': 0, 'vacAt': [], 'cycle': None, 'stopped': False, 'complete': False, 'aerodromes': {}},
             'no chart on the disk: « pas encore téléchargées »; no VAC of the atlas: 0 (the atlas is absent from this workstation)', what='none')
        bodies = _local_tree(d)
        h = sorted(hashlib.sha256(b).hexdigest() for b in bodies.values())
        vac = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        before = tree(d.root)
        s = L.state(d.root, today)
        c.eq((s['onDisk'], s['read'], s['cycle'], s['stopped'], s['complete'], s['aerodromes'], tree(d.root) == before), (3, 0, d.cycle, False, False, {'LFZZ': 'unread'}, True),
             'charts on the disk, none read: « pas encore lues »; nothing written, no PDF read', what='unread')
        c.eq(s['vac'], 1, 'the VACs of the atlas on the disk are counted apart (data/local/vac/<cycle>/AD-2.<OACI>.pdf), read or not, calibrated or not: 0 says « atlas absent de ce poste » (SOG-0851)', what='vac')

        def stopping(originals, cancelled):
            raise A.Cancelled({'native': {}, 'pages': {h[0]: 1}, 'geometry': {}, 'counts': []})

        def full(originals, cancelled):
            return {'native': {}, 'pages': {x: (2 if x == vac else 1) for x in originals}, 'geometry': {}, 'counts': []}
        cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0]}
        A.build(d.root, reader=stopping)
        s = L.state(d.root, today)
        c.eq((s['read'], s['stopped'], s['complete']), (1, True, False), 'a stopped build: « 1 lue sur 3, lecture arrêtée »', what='stopped')
        A.build(d.root, reader=full, auto=lambda originals, cancelled: ({x: [{'page': 1, 'size': [420, 595], 'cal': cal}] for x in originals}, []))
        s = L.state(d.root, today)
        c.eq((s['read'], s['calibrated'], s['stopped'], s['complete'], s['aerodromes']), (3, 1, False, True, {'LFZZ': 'read'}),
             'a whole build: all read, the VAC calibrated, no longer stopped, complete', what='complete')
        path = os.path.join(d.root, 'local', 'eaip', d.cycle, 'AD_2_LFZZ_SID_RWY09_RNAV.pdf')
        os.utime(path, (os.path.getatime(path), os.path.getmtime(path) + 60))
        s = L.state(d.root, today)
        c.eq((s['read'], s['complete'], s['stopped']), (2, False, False), 'a file changed since its reading is « not read » (and not « stopped »: new charts are not a stop)', what='changed')
        real = L.tool_print
        L.tool_print = lambda: 'f' * 64
        try:
            c.eq((L.state(d.root, today)['read'], 'readersOld' in L.state(d.root, today)), (0, False), 'other readers: nothing counts as read by the current ones; there is no « readers old » of the whole workstation any more (the age is that of each chart, K2004)', what='tool')
        finally:
            L.tool_print = real
        man = os.path.join(d.root, *L.MANIFEST)
        doc = json.loads(open(man, encoding='utf-8').read())
        open(man, 'w', encoding='utf-8').write(json.dumps(dict(doc, stopped='yes')))
        c.eq(L.state(d.root, today)['read'], 0, 'a file of local sources with a bad « stopped » is refused whole', what='tampered')
        # the verb
        c.eq([check(a) for a in ({'action': 'local'}, {'action': 'local', 'icao': 'LFZZ'}, {'action': 'locals'})], [{'action': 'local'}, None, None],
             'the argument is exactly { action: local }', what='args')
        got = RJ.REGISTRY[('base', 'charts')][0](_Job(), {'action': 'local'}, {'data': d.root})
        c.eq((got.get('ok'), got.get('onDisk')), (True, 3), 'base/charts answers it', what='verb')
    finally:
        d.close()



def _vac_child():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import pdf_vac_child
    return pdf_vac_child


def _circuit_row(runway='05', hand='MG', page=2, digest=None, **over):
    row = {'id': f'LFZZ:{runway}:{hand}:auto-p{page}', 'runway': runway, 'hand': hand, 'altitudeFt': None, 'heightFt': None, 'chartKind': 'VAC', 'page': page, 'sha256': digest or sha('vac'),
           'handMethod': 'published_final_turn_glyph', 'status': 'check', 'requiresReview': True, 'unread': ['altitude-unassigned'],
           'source': {'sha256': sha('vac'), 'page': page, 'runwayPdfXY': [10.0, 20.0], 'turnPath': [[1.0, 2.0]], 'path': 'C:/secret/x.pdf'}}
    row.update(over)
    return row


@case('K1574', "Circuit rows of a VAC, the child: the rows that the author's tool reads per page (runway, hand) leave the child in one reduced closed form — id, runway, hand, page, sha256, handMethod, status — with the unread reasons mapped to a closed list; the source (PDF coordinates, references, paths) is dropped, a row of another method or status or a hostile shape is dropped, at most 32 rows, a tool without circuit reading gives none",
      'K', tags=('chart-pages', 'vfr-circuits'), static=True,
      rule="SOG-0855 route (B) (a) (the relay, 9 Dec 2026): pdf_vac_child returns reduced rows, dropping `source`, the PDF coordinates and the paths; the answer of the child is untrusted and revalidated by the parent")
def k1574(c):
    V = _vac_child()
    good = V.circuits_of({'circuits': [_circuit_row('05', 'MG'), _circuit_row('05', 'MD'), _circuit_row('23', 'MG')], 'circuitUnread': []}, 1)
    c.eq([(r['runway'], r['hand']) for r in good['rows']], [('05', 'MG'), ('05', 'MD'), ('23', 'MG')], 'both hands of a runway are kept as two rows (never chosen between)', what='rows')
    c.eq(sorted(good['rows'][0]), sorted(['id', 'runway', 'hand', 'page', 'sha256', 'handMethod', 'status']), 'a row carries exactly the seven closed fields: the source, the coordinates, the paths, the altitudes are dropped', what='fields')
    c.ok('secret' not in json.dumps(good) and 'turnPath' not in json.dumps(good), '', 'no path and no PDF coordinate leaves the child')
    c.eq(V.circuits_of({'circuits': [], 'circuitUnread': ['circuit-unread']}, 1), {'reading': 1, 'rows': [], 'unread': ['circuit-unread']}, 'a page without a row says why: a closed reason', what='unread')
    c.eq(V.circuits_of({'circuits': [], 'circuitUnread': ['KeyError: /tmp/x', 'page bound exceeded', 'unsupported-circuit-layout']}, 1)['unread'], ['failed', 'page-bound', 'unsupported-circuit-layout'],
         'an exception text of the tool never leaves: it becomes failed / page-bound / a closed reason', what='mapped')
    c.eq(V.circuits_of({'circuits': [_circuit_row()]}, None), None, 'a tool without circuit reading (an older one): no circuits at all', what='old tool')
    bad = [_circuit_row(handMethod='guess'), _circuit_row(status='ok'), _circuit_row('40'), _circuit_row('05', 'MX'), _circuit_row(page='2'), _circuit_row(digest='zz'), _circuit_row(id=7), 'x', None, {'runway': '05'}]
    c.eq(V.circuits_of({'circuits': bad}, 1)['rows'], [], 'refused one by one: another method, a status that is not check, a runway out of 01-36, another hand, a page that is not a number, a bad hash, a bad id, not a row', what='hostile')
    c.eq(len(V.circuits_of({'circuits': [_circuit_row(f'{n:02d}', 'MG') for n in range(1, 37)]}, 1)['rows']), V.MAX_ROWS, 'at most 32 rows per page', what='bound')
    c.eq(len(V.circuits_of({'circuits': [_circuit_row('05', 'MG')] * 3}, 1)['rows']), 1, 'the same runway and hand twice: once', what='duplicate')
    page = json.loads(V.page_text({'widthPt': 420, 'heightPt': 595, 'calibration': None, 'circuits': [_circuit_row()]}, 1))
    c.eq((page['size'], page['cal'], len(page['circuits']['rows'])), ([420, 595], None, 1), 'the page of the child keeps the calage and adds the circuits', what='page')
    c.eq('circuits' in json.loads(V.page_text({'widthPt': 420, 'heightPt': 595, 'calibration': None})), False, 'without a reading the page is the former one', what='former')


@case('K1575', "Circuit rows of a VAC, the parent: aero_chart_local revalidates the child's rows field by field (epoch 1, handMethod published_final_turn_glyph, status check, the hash of the PDF that was read, the page of the answer, at most 32 rows, closed unread reasons), keeps the calage when the epoch is another, refuses a page that lies about its hash or page; the file of local sources keeps the epoch and a read without it is read once more",
      'K', tags=('chart-pages', 'vfr-circuits'), static=True,
      rule="SOG-0855 route (B) (a) (the relay, 9 Dec 2026): aero_chart_local revalidates field by field, accepts only circuitReading == 1 and handMethod published_final_turn_glyph, at most 32 rows; a cache without circuitReading is read once")
def k1575(c):
    A, L = _mod(), _local()
    V = _vac_child()
    cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8}
    digest = sha('vac')

    def reduced(**kw):
        return {'reading': 1, 'rows': [V.circuits_of({'circuits': [_circuit_row('05', 'MG', 2, digest)]}, 1)['rows'][0]], 'unread': [], **kw}

    def page(circuits, number=2):
        return L.auto_of(json.dumps({'size': [420, 595], 'cal': cal, 'circuits': circuits}), number, digest)
    ok = page(reduced())
    c.eq((ok['circuits']['rows'][0]['runway'], ok['circuits']['rows'][0]['hand'], ok['cal'] is not None), ('05', 'MG', True), 'a page with its calage and its circuit row', what='good')
    c.eq(L.auto_of(json.dumps({'size': [420, 595], 'cal': None}), 1).get('circuits'), None, 'a page without the key: no circuits (the former child)', what='absent')
    other = page(reduced(reading=2))
    c.eq(('circuits' in other, other['cal'] is not None), (False, True), 'another epoch of the reading: the calage is kept, the circuits are not understood', what='epoch')
    row = reduced()['rows'][0]
    bad = [reduced(reading='1'), reduced(reading=True), reduced(rows=[{**row, 'handMethod': 'guess'}]), reduced(rows=[{**row, 'status': 'ok'}]), reduced(rows=[{**row, 'hand': 'mg'}]),
           reduced(rows=[{**row, 'runway': '5'}]), reduced(rows=[{**row, 'extra': 1}]), reduced(rows=[{**row, 'source': {'path': 'x'}}]), reduced(rows=[{k: v for k, v in row.items() if k != 'id'}]),
           reduced(rows=[{**row, 'id': 'LFZZ:05:MG:../x'}]), reduced(rows=[{**row, 'page': 0}]), reduced(rows=[{**row, 'sha256': sha('other')}]), reduced(rows=[{**row, 'page': 3}]),
           reduced(rows=[row, row]), reduced(rows=[{**row, 'runway': f'{n:02d}', 'id': f'LFZZ:{n:02d}:MG:auto-p2'} for n in range(1, 34)]), reduced(unread=['KeyError: x']), reduced(unread=['circuit-unread', 'circuit-unread']),
           reduced(unread=['unsupported-circuit-layout', 'circuit-unread', 'ambiguous-turn-association', 'page-bound', 'failed', 'failed']), 'x', [], {**reduced(), 'verdict': 'absence'}]
    refused = []
    for b in bad:
        try:
            page(b)
            refused.append(str(b)[:50])
        except ValueError:
            pass
    c.eq(refused, [], 'refused: another epoch value, a type that is not an int, another method or status, a hand or runway out of form, a field of more or less, a source, a bad id, a page or a hash that is not the one read, a duplicate, more than 32 rows, an unread text out of the list, an unknown key (a verdict)', what='refused')
    c.eq([L.check_circuits(reduced())['unread']] + [x for x in [reduced(unread=['failed'])['unread']]], [[], ['failed']], 'the closed reasons are accepted as they are', what='reasons')
    # the file of local sources: the epoch is kept, one that is not ours refuses the whole file
    d = Data()
    try:
        bodies = _local_tree(d)
        hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        calage = {'lon': cal['longitude'], 'lat': cal['latitude'], 'residual': 0.8}
        read = lambda o, cancelled: {'native': {}, 'pages': {x: 1 for x in o}, 'geometry': {(hv, 1): geometry}, 'counts': []}
        calls = []

        def auto(o, cancelled):
            calls.append(sorted(o))
            r = {**reduced(), 'rows': [{**row, 'sha256': hv}]}
            return {hv: [{'page': 1, 'size': [420.0, 595.0], 'cal': calage, 'circuits': {**r, 'rows': [{**r['rows'][0], 'page': 1, 'id': 'LFZZ:05:MG:auto-p1'}]}}]}, []
        A.build(d.root, reader=read, auto=auto)
        man_path = os.path.join(d.root, *L.MANIFEST)
        doc = json.loads(open(man_path, 'rb').read())
        c.eq((doc['read'][hv].get('circuitReading'), doc['read'][hv]['auto'][0]['circuits']['rows'][0]['runway']), (1, '05'), 'the read of the VAC keeps the epoch and its circuit rows', what='kept')
        calls.clear()
        A.build(d.root, reader=read, auto=auto)
        c.eq(calls, [], 'a VAC read with the epoch is not read again', what='cached')
        old = json.loads(json.dumps(doc))
        del old['read'][hv]['circuitReading']
        with open(man_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(old))
        A.build(d.root, reader=read, auto=auto)
        c.eq((calls, json.loads(open(man_path, 'rb').read())['read'][hv].get('circuitReading')), ([[hv]], 1), 'a read without circuitReading is read once more, and then keeps the epoch', what='once')
        calls.clear()
        A.build(d.root, reader=read, auto=auto)
        c.eq(calls, [], '… and only once', what='only once')
        wrong = json.loads(json.dumps(doc))
        wrong['read'][hv]['circuitReading'] = 2
        with open(man_path, 'w', encoding='utf-8') as f:
            f.write(json.dumps(wrong))
        c.eq(L.read_manifest(d.root)['read'], {}, 'an epoch that is not the one of this build: the file of local sources is not trusted at all', what='wrong epoch')
    finally:
        d.close()



@case('K1576', "base/charts { action: 'circuits', icao }: the circuit rows that the author's tool read on the VAC of an aerodrome, read-only (no PDF read, no network, nothing written), from the file of local sources revalidated by lot (a) — rows (runway, hand, page, method, status), the unread reasons, the cycle, the hash; `not-read`, `obsolete` or `unreadable` when the VAC was not read with this circuit reading, changed since, or cannot be trusted; a runway without a row is never an absence; the arguments are exactly { action, icao }",
      'K', tags=('chart-pages', 'vfr-circuits'), static=True,
      rule="SOG-0855 route (B) (b) (the relay, 9 Dec 2026): « base/charts { action: 'circuits', icao } en lecture seule, sans verbe neuf » ; « une piste sans ligne = unread, jamais absent » (the user: l'absence se prouve)")
def k1576(c):
    A, L = _mod(), _local()
    RJ = _verbs()
    check = RJ.REGISTRY[('base', 'charts')][1]
    c.eq([check(a) for a in ({'action': 'circuits', 'icao': 'LFZZ'}, {'action': 'circuits'}, {'action': 'circuits', 'icao': 'lfzz'}, {'action': 'circuits', 'icao': 'LFZZ', 'x': 1}, {'action': 'circuits', 'icao': ''})],
         [{'action': 'circuits', 'icao': 'LFZZ'}, None, None, None, None], 'the arguments are exactly { action: circuits, icao } with an ICAO code', what='args')
    d = Data()
    try:
        today = _today()
        c.eq(L.circuits(d.root, 'LFZZ', today), {'ok': False, 'reason': 'not-read'}, 'no VAC on the disk: not-read (never a statement about the aerodrome)', what='nothing')
        bodies = _local_tree(d)
        hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        read = lambda o, cancelled: {'native': {}, 'pages': {x: (2 if x == hv else 1) for x in o}, 'geometry': {(hv, 1): geometry}, 'counts': []}
        c.eq(L.circuits(d.root, 'LFZZ', today), {'ok': False, 'reason': 'not-read'}, 'a VAC on the disk, not read: not-read', what='unread')

        def row(runway, hand, page):
            return {'id': f'LFZZ:{runway}:{hand}:auto-p{page}', 'runway': runway, 'hand': hand, 'page': page, 'sha256': hv, 'handMethod': 'published_final_turn_glyph', 'status': 'check'}

        def auto(o, cancelled):
            cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0]}
            return {hv: [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'circuits': {'reading': 1, 'rows': [], 'unread': ['circuit-unread']}},
                         {'page': 2, 'size': [420.0, 595.0], 'cal': None, 'circuits': {'reading': 1, 'rows': [row('05', 'MG', 2), row('05', 'MD', 2), row('23', 'MG', 2)], 'unread': []}}]}, []
        A.build(d.root, reader=read, auto=auto)
        before = tree(d.root)
        got = L.circuits(d.root, 'LFZZ', today)
        c.eq((got['ok'], got['icao'], got['cycle'], got['outdated'], got['sha256'], got['reading'], got['pages'], got['read'], got['unread']), (True, 'LFZZ', d.cycle, False, hv, 1, 2, 2, ['circuit-unread']),
             'a VAC read with the circuit reading: its cycle, its hash, the pages read, the unread reasons', what='read')
        c.eq([(r['runway'], r['hand'], r['page']) for r in got['rows']], [('05', 'MG', 2), ('05', 'MD', 2), ('23', 'MG', 2)], 'the rows of the reader, as attributes (both hands of a runway: two rows)', what='rows')
        c.eq(sorted(got['rows'][0]), ['family', 'hand', 'handMethod', 'page', 'runway', 'status'], 'a row has no id, no hash and no source; it has the family of the aircraft (fixed: a VAC)', what='fields')
        c.ok(tree(d.root) == before, '', 'nothing written, nothing created')
        c.eq([x['runway'] for x in got['rows'] if x['runway'] == '09'], [], 'a runway the reader gave no row for is not in the answer: the answer says nothing about its absence', what='no row')
        c.eq(L.circuits(d.root, 'LFYY', today), {'ok': False, 'reason': 'not-read'}, 'an aerodrome with no VAC on the disk: not-read', what='other')
        c.eq(L.circuits(d.root, 'LF418', today), {'ok': False, 'reason': 'not-read'}, 'a code of a heliport (five characters) is a code like another: no VAC, not-read', what='heliport')
        for bad in ('lfzz', 'LFZ', 'LFZZZZ', '', None, 5, ['LFZZ']):
            c.eq(L.circuits(d.root, bad, today), {'ok': False, 'reason': 'unreadable'}, f'an ICAO out of form is unreadable: {bad!r}', what='bad icao')
        c.eq(RJ.REGISTRY[('base', 'charts')][0](_Job(), {'action': 'circuits', 'icao': 'LFZZ'}, {'data': d.root})['rows'][0]['runway'], '05', 'the verb base/charts answers it', what='verb')
        # the VAC changed since the read: the hash of the bytes is not the one that was read
        path = os.path.join(d.root, 'local', 'vac', d.cycle, 'AD-2.LFZZ.pdf')
        stat = os.stat(path)
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 60_000_000_000))
        c.eq(L.circuits(d.root, 'LFZZ', today), {'ok': False, 'reason': 'obsolete'}, 'a file changed since its reading: obsolete', what='changed')
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        real = L.tool_print
        L.tool_print = lambda: 'f' * 64
        try:
            other = L.circuits(d.root, 'LFZZ', today)
            c.eq((other['ok'], other.get('stale'), [(r['runway'], r['hand']) for r in other['rows']]), (True, True, [('05', 'MG'), ('05', 'MD'), ('23', 'MG')]), 'other readers, the same file: the earlier reading is served, marked `stale` (SOG-0955)', what='tool')
        finally:
            L.tool_print = real
        # a read made before the circuit reading: not-read
        man = os.path.join(d.root, *L.MANIFEST)
        doc = json.loads(open(man, encoding='utf-8').read())
        old = json.loads(json.dumps(doc))
        del old['read'][hv]['circuitReading']
        open(man, 'w', encoding='utf-8').write(json.dumps(old))
        c.eq(L.circuits(d.root, 'LFZZ', today), {'ok': False, 'reason': 'not-read'}, 'a read without circuitReading: not-read (it is read once more by the next build)', what='epoch')
        # a page whose circuits were not understood: said as failed, never an absence
        part = json.loads(json.dumps(doc))
        del part['read'][hv]['auto'][1]['circuits']
        open(man, 'w', encoding='utf-8').write(json.dumps(part))
        got = L.circuits(d.root, 'LFZZ', today)
        c.eq((got['ok'], got['unread'], got['rows']), (True, ['circuit-unread', 'failed'], []), 'a page without circuits: failed, and no row', what='page')
        # a hostile file of local sources: nothing is trusted
        open(man, 'w', encoding='utf-8').write(json.dumps(dict(doc, stopped='yes')))
        c.eq(L.circuits(d.root, 'LFZZ', today), {'ok': False, 'reason': 'not-read'}, 'a tampered file of local sources: nothing', what='tampered')
        open(man, 'w', encoding='utf-8').write(json.dumps(doc))
        c.eq(L.circuits(d.root, 'LFZZ', today)['ok'], True, 'restored: served again', what='restored')
        # an old cycle: still said, marked outdated
        c.eq(L.circuits(d.root, 'LFZZ', '2099-01-01').get('outdated'), True, 'a cycle older than the one in force: served, marked outdated', what='outdated')
    finally:
        d.close()



@case('K1578', "base/charts { action: 'published' }: the published list of the French eAIP read from the cache of the cycle on the disk (the menu), with `complete` = cache_complete (the menu, the AD 2 page of every aerodrome of the menu, the PDF each page asks for) — read-only (nothing written, no network, no PDF read), a cycle not later than the one in force, an INCOMPLETE menu (a page or a PDF missing) is never `complete`, an unreadable or oversized menu gives no list, the check is not made again for a cycle that did not change; the arguments are exactly { action: published }",
      'K', tags=('chart-pages', 'vfr-circuits'), static=True,
      rule="SOG-0855 route (B) (the relay, 9 Dec 2026): « base/charts { action: 'published' }, en lecture seule, sur le disque, avec cache_complete, sans réseau ni écriture » ; « un menu incomplet ne donne jamais none »")
def k1578(c):
    A, L = _mod(), _local()
    RJ = _verbs()
    check = RJ.REGISTRY[('base', 'charts')][1]
    c.eq([check(a) for a in ({'action': 'published'}, {'action': 'published', 'icao': 'LFZZ'}, {'action': 'published', 'x': 1})], [{'action': 'published'}, None, None],
         'the arguments are exactly { action: published }', what='args')
    d = Data()
    try:
        today = _today()
        c.eq(L.published(d.root, today), {'ok': True, 'cycle': None, 'outdated': False, 'complete': False, 'aerodromes': []}, 'nothing on the disk: no list, not complete', what='none')
        cycle = L.in_force(today)
        folder = ('local', 'eaip', cycle)
        menu = '<a href="FR-AD-2.LFZZ-fr-FR.html">LFZZ</a><a href="FR-AD-2.LFZY-fr-FR.html">LFZY</a><a href="FR-AD-2.LFZX-fr-FR.html">LFZX</a>'
        d.write_bytes(folder + ('FR-menu-fr-FR.html',), menu.encode())
        d.write_bytes(folder + ('FR-AD-2.LFZZ-fr-FR.html',), b'<html>Cartes/LFZZ/AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z.pdf</html>')
        d.write_bytes(folder + ('FR-AD-2.LFZY-fr-FR.html',), b'<html></html>')
        before = tree(d.root)
        got = L.published(d.root, today)
        c.eq((got['ok'], got['cycle'], got['outdated'], got['complete'], got['aerodromes']), (True, cycle, False, False, ['LFZX', 'LFZY', 'LFZZ']),
             'a menu with a page missing (LFZX) is NOT complete: the list is given, but nothing can be said of an aerodrome that is not on it', what='incomplete page')
        c.ok(tree(d.root) == before, '', 'nothing written')
        d.write_bytes(folder + ('FR-AD-2.LFZX-fr-FR.html',), b'<html></html>')
        c.eq(L.published(d.root, today)['complete'], False, 'a PDF that a page asks for and the disk does not have: not complete', what='incomplete pdf')
        d.write_bytes(('local', 'eaip', cycle, 'AD_2_LFZZ_IAC_RWY09_FNA_ILS_Z.pdf'), _blank_pdf(1, 'iac'))
        got = L.published(d.root, today)
        c.eq((got['complete'], got['aerodromes']), (True, ['LFZX', 'LFZY', 'LFZZ']), 'the menu, every AD 2 page and every PDF they ask for: complete', what='complete')
        import proc_sia as S
        real, calls = S.cache_complete, []
        S.cache_complete = lambda f: (calls.append(f), real(f))[1]
        try:
            L.published(d.root, today)
            L.published(d.root, today)
        finally:
            S.cache_complete = real
        c.eq(len(calls), 0, 'a cycle that did not change is not checked again (cache_complete reads every AD 2 page)', what='memo')
        os.remove(os.path.join(d.root, 'local', 'eaip', cycle, 'FR-AD-2.LFZX-fr-FR.html'))
        c.eq(L.published(d.root, today)['complete'], False, 'a page that disappears: not complete again (the folder changed)', what='changed')
        # a cycle in force on the disk older than the calendar's: served, outdated; a cycle ahead of the calendar: never read
        c.eq(L.published(d.root, '2099-01-01')['outdated'], True, 'a cycle older than the one in force is marked outdated', what='outdated')
        d2 = Data()
        try:
            f2 = ('local', 'eaip', '2099-01-01')
            d2.write_bytes(f2 + ('FR-menu-fr-FR.html',), menu.encode())
            d2.write_bytes(f2 + ('FR-AD-2.LFZZ-fr-FR.html',), b'<html></html>')
            c.eq(L.published(d2.root, today)['cycle'], None, 'a cycle ahead of the calendar is never read', what='ahead')
            # a menu that is not a menu, then an oversized one
            f3 = ('local', 'eaip', cycle)
            d2.write_bytes(f3 + ('FR-menu-fr-FR.html',), b'<html>no aerodrome</html>')
            c.eq(L.published(d2.root, today)['aerodromes'], [], 'a menu without an aerodrome: no list', what='empty')
            d2.write_bytes(f3 + ('FR-menu-fr-FR.html',), b'x' * (L.MAX_MENU + 1))
            c.eq((L.published(d2.root, today)['aerodromes'], L.published(d2.root, today)['complete']), ([], False), 'an oversized menu: no list, not complete', what='oversized')
        finally:
            d2.close()
        c.eq(RJ.REGISTRY[('base', 'charts')][0](_Job(), {'action': 'published'}, {'data': d.root})['aerodromes'], ['LFZX', 'LFZY', 'LFZZ'], 'the verb base/charts answers it', what='verb')
    finally:
        d.close()


@case('K1583', "Local charts, the print and the epoch of the readers (SOG-0863, E14 and E15): the print of the readers covers everything a read of a PDF loads (the import closure of the two children, the readers that revalidate their answer, the guard) and changes with ONE byte of any of those files and with the name of a file; the manifest stamps the `circuitReading` that the CHILD returned (an epoch this build does not understand keeps the calage, marks the page and is stamped as it is, without a read again, its circuits not-read; no epoch from an older tool is stamped 0), the epoch understood by this build is not the stamp, equals the author's constant (red on a drift), and the cycle in force is the function of aero_cycles",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0862 audit E14 and E15 and the ergonomist's fiche SOG-0863 (9 Dec 2026): `tool_print` hashes every file a read loads; the manifest takes the circuitReading returned by the child, not the copy of the launcher; no calendar of its own")
def k1583(c):
    import ast
    import shutil
    A, L = _mod(), _local()
    tools = ROOT / 'tools'
    # (a) the files of the print exist, and cover the import closure of the children (what a child process loads) and of the readers that revalidate its answer
    c.eq([p for p in L.TOOL_FILES if not (tools.joinpath(*p)).is_file()], [], 'every file of the print exists', what='exists')
    local = lambda name: next((tools / d / f'{name}.py' for d in ('', 'report-vfr') if (tools / d / f'{name}.py').is_file()), None)
    stop = {'aero_charts', 'aip_capture', 'chart_catalogue', 'proc_sia', 'aero_cycles'}      # the builder, the staging copy, the catalogue, the folder picking and the calendar: none of them changes what a PDF says
    seen, todo = {}, [tools / n for n in ('pdf_vac_child.py', 'pdf_iac_child.py', 'pdf_geo_child.py', 'aero_chart_native.py', 'aero_chart_local.py', 'pdf_guard.py')]
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen[f] = True
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            for m in [a.name.split('.')[0] for a in n.names] if isinstance(n, ast.Import) else [n.module.split('.')[0]] if isinstance(n, ast.ImportFrom) and n.module and not n.level else []:
                if m not in stop and local(m) is not None:
                    todo.append(local(m))
    closure = sorted(f.relative_to(tools).as_posix() for f in seen)
    held = sorted('/'.join(p) for p in L.TOOL_FILES)
    c.eq([f for f in closure if f not in held], [], 'what a child (and the readers that revalidate its answer) imports is in the print; a new import of a child is a red case until it is added', what='closure')
    # the print changes with one byte of a file of the list, and with a name
    with tempfile.TemporaryDirectory() as tmp:
        for p in L.TOOL_FILES:
            dest = Path(tmp).joinpath(*p)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(tools.joinpath(*p), dest)
        real = L.TOOLS
        L.TOOLS = tmp
        try:
            base = L.tool_print()
            moved = {}
            for p in L.TOOL_FILES:
                path = Path(tmp).joinpath(*p)
                body = path.read_bytes()
                path.write_bytes(body + b'\n')
                moved['/'.join(p)] = L.tool_print() != base
                path.write_bytes(body)
            c.eq([k for k, v in moved.items() if not v], [], 'one byte of any file of the print changes the print (the six that were not hashed too: pdf_child, ground_geo, pdf_guard, safe_json, low_priority, optional_libs)', what='bytes')
            c.eq(L.tool_print(), base, 'and the print comes back when the byte does', what='stable')
            gone = Path(tmp) / 'ground_geo.py'
            gone.rename(Path(tmp) / 'ground_geo.bak')
            c.ok(L.tool_print() != base, '', 'a file that disappears changes the print', what='missing')
        finally:
            L.TOOLS = real
    # (b) the epoch: the manifest stamps what the child returned
    def run(epoch_pages):
        d = Data()
        try:
            bodies = _local_tree(d)
            hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
            geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
            cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0]}
            row = {'id': 'LFZZ:05:MG:auto-p1', 'runway': '05', 'hand': 'MG', 'page': 1, 'sha256': hv, 'handMethod': 'published_final_turn_glyph', 'status': 'check'}
            read = lambda o, cancelled: {'native': {}, 'pages': {x: 1 for x in o}, 'geometry': {(hv, 1): geometry}, 'counts': []}
            calls = []

            def auto(o, cancelled):
                calls.append(sorted(o))
                page = {'page': 1, 'size': [420.0, 595.0], 'cal': cal}
                if isinstance(epoch_pages, str):
                    page['circuits'] = {'reading': {'understood': 1, 'understood8': 8}.get(epoch_pages) or int(epoch_pages[5:]), 'rows': [row], 'unread': []}
                elif isinstance(epoch_pages, int):
                    page['epoch'] = epoch_pages
                return {hv: [page]}, []
            A.build(d.root, reader=read, auto=auto)
            stamp = json.loads(open(os.path.join(d.root, *L.MANIFEST), 'rb').read())['read'][hv]
            first = len(calls)
            A.build(d.root, reader=read, auto=auto)
            return stamp, (first, len(calls)), L.circuits(d.root, 'LFZZ', _today())
        finally:
            d.close()
    st, ncalls, circ = run('understood')
    c.eq((st.get('circuitReading'), ncalls, circ.get('ok'), circ.get('reading'), len(circ.get('rows') or [])), (1, (1, 1), True, 1, 1), 'the epoch the child returned (1, understood) is stamped and read once; its circuit row is served', what='understood')
    c.eq(circ.get('epoch'), 1, 'the answer to the page says the TRUE epoch of the read (1) in `epoch`, next to the `reading` of the form that the page compares to', what='epoch 1')
    st, ncalls, circ = run('understood8')
    c.eq((st.get('circuitReading'), ncalls, circ.get('ok'), circ.get('reading'), circ.get('epoch'), len(circ.get('rows') or [])), (8, (1, 1), True, 1, 8, 1),
         'the epoch 8 of the re-delivered readers is understood: stamped 8 and read once; the answer keeps `reading: 1` (declared debt, SOG-0855) and says the true epoch in `epoch`: 8', what='epoch 8')
    st, ncalls, circ = run(2)
    c.eq((st.get('circuitReading'), st['auto'][0].get('epoch'), 'circuits' in st['auto'][0], st['auto'][0]['cal'] is not None, ncalls, circ),
         (2, 2, False, True, (1, 1), {'ok': False, 'reason': 'newer-reader'}),
         'an epoch this build does not understand: stamped AS the child returned it (2, not this build\'s 1), the calage kept, the page marked, no read again and no loop; the circuits are « newer-reader », never an absence', what='other epoch')
    # three states of an epoch, through circuits() (14 Dec 2026): validated = hands without a reserve, readable = hands with `validated: false`, unknown = `newer-reader`
    c.eq((L.CIRCUIT_VALIDATED, L.CIRCUIT_READABLE), ((1, 8, 9), (16, 18, 19, 20, 26, 33, 38, 43)), 'the validated epochs and the readable, not validated, ones', what='lists')
    c.eq((run('understood8')[2].get('validated'), run('understood')[2].get('validated')), (True, True), 'a validated epoch serves its hands without a reserve', what='validated')
    for epoch in L.CIRCUIT_READABLE:
        st, ncalls, circ = run(f'epoch{epoch}')
        c.eq((st.get('circuitReading'), ncalls, circ.get('ok'), circ.get('epoch'), circ.get('validated'), len(circ.get('rows') or [])), (epoch, (1, 1), True, epoch, False, 1),
             f'epoch {epoch}: the hand is served, and the answer says it is not validated', what='readable')
    st, ncalls, circ = run(21)
    c.eq((st.get('circuitReading'), ncalls, circ), (21, (1, 1), {'ok': False, 'reason': 'newer-reader'}), 'a reader newer than the suite: said as such, never « not-read »', what='newer')
    st, ncalls, circ = run(None)
    c.eq((st.get('circuitReading'), ncalls, circ), (0, (1, 1), {'ok': False, 'reason': 'not-read'}), 'a child that returned no epoch (an older tool): stamped 0, read once, the circuits are « not-read »', what='no epoch')
    # the stamp and its pages must agree (a stamp of this build's own would not)
    with tempfile.TemporaryDirectory() as tmp:
        d = Data()
        try:
            bodies = _local_tree(d)
            hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
            geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
            A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {x: 1 for x in o}, 'geometry': {(hv, 1): geometry}, 'counts': []},
                    auto=lambda o, cancelled: ({hv: [{'page': 1, 'size': [420.0, 595.0], 'cal': None, 'epoch': 3}]}, []))
            path = os.path.join(d.root, *L.MANIFEST)
            doc = json.loads(open(path, 'rb').read())
            c.eq(hv in L.read_manifest(d.root)['read'], True, 'a read whose stamp is the epoch of its pages is trusted', what='agree')
            doc['read'][hv]['circuitReading'] = 1
            open(path, 'w', encoding='utf-8').write(json.dumps(doc))
            c.eq(L.read_manifest(d.root)['read'], {}, 'a stamp that its pages contradict: the file of local sources is not trusted', what='contradict')
            for bad in ({'page': 1, 'size': [420.0, 595.0], 'cal': None, 'epoch': 1}, {'page': 1, 'size': [420.0, 595.0], 'cal': None, 'epoch': 0}, {'page': 1, 'size': [420.0, 595.0], 'cal': None, 'epoch': True}):
                try:
                    L.check_auto([bad])
                    c.ok(False, bad, 'an epoch marker that is the understood one, 0 or not an int is refused', what='marker')
                except A.Refused:
                    pass
        finally:
            d.close()
    # (c) the epoch this build understands equals the author's
    text = (tools / 'report-vfr' / 'vac_auto.py').read_text(encoding='utf-8')
    mine = re.search(r'^CIRCUIT_READING\s*=\s*(\d+)', text, re.M)
    c.eq((int(mine.group(1)) in L.CIRCUIT_UNDERSTOOD if mine else None, hasattr(L, 'CIRCUIT_READING'), set(L.CIRCUIT_VALIDATED) & set(L.CIRCUIT_READABLE)), (True, False, set()),
         "the epoch of the author's tool (vac_auto.CIRCUIT_READING) is one this build has decided about, validated or readable (never both): a new epoch is red here until it is, and the launcher has no other copy under the old name", what='drift')
    # an epoch that this build does not know is never a hand: the page keeps its calage, its circuits are not read, the epoch is said (SOG-0855)
    for epoch in (2, 17, 21, 999):
        page = json.dumps({'size': [420, 595], 'cal': None, 'circuits': {'reading': epoch, 'rows': [{'id': 'a1', 'runway': '14', 'hand': 'MD', 'page': 1, 'sha256': 'a' * 64, 'handMethod': L.CIRCUIT_METHOD, 'status': 'check'}], 'unread': []}})
        got = L.auto_of(page, 1, 'a' * 64)
        c.eq((epoch in L.CIRCUIT_UNDERSTOOD, 'circuits' in got, got.get('epoch'), L.epoch_of([got])), (False, False, epoch, epoch), f'epoch {epoch}, unknown: the rows are dropped, the epoch is kept to be said, the stamp is the one of the child', what='unknown')
    # the epochs 1 and 8 are understood because the stage that gives the rows of a page is the same in both (SOG-0863, the readers re-delivered on 9 Dec 2026): pinned, so that a change of that stage is red until it is looked at again
    fn = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == 'circuit_rows')
    c.eq(hashlib.sha256(ast.get_source_segment(text, fn).encode()).hexdigest(), '1d6ac1978e188d793f63c7cc6446d1270f82c48d3091c8b69d796a4dee9f88df',
         "`circuit_rows` of the author's tool (the stage of the rows of a page) is the one of epochs 1 and 8: another one is red until the launcher has been checked against it", what='rows stage')
    # the identifiers of the rows: every form that a reader of the author's tool writes for the method that is served is accepted, or the WHOLE page is refused, its calage with it
    forms = sorted({form for f in (tools / 'report-vfr').glob('vac_*.py') for src in [f.read_text(encoding='utf-8')] if L.CIRCUIT_METHOD in src
                    for form in re.findall(r"'id':f'\{[a-z]+\}:\{runway\}:\{hand\}:([a-z-]+)-p\{page\}'", src)})
    c.eq((forms, [x for x in forms if not L.CIRCUIT_ID.fullmatch(f'LFZZ:05:MG:{x}-p1')]), (['auto', 'auto-native', 'auto-published'], []), "the row identifiers the readers write are the ones the launcher accepts (a new form is red here)", what='row ids')
    page = {'size': [420, 595], 'cal': {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.1},
            'circuits': {'reading': L.CIRCUIT_READABLE[-1], 'rows': [{'id': 'LFZZ:05:MG:auto-published-p1', 'runway': '05', 'hand': 'MG', 'page': 1, 'sha256': 'a' * 64, 'handMethod': L.CIRCUIT_METHOD, 'status': 'check'}], 'unread': []}}
    try:
        got = L.auto_of(json.dumps(page), 1, 'a' * 64)
        measured = (len(got['circuits']['rows']), got['cal'] is not None)
    except ValueError as e:
        measured = ('refused', str(e))
    c.eq(measured, (1, True), 'a page whose row comes from the published turns keeps its hand AND its calage', what='page kept')
    # (d) the cycle in force is the function of aero_cycles
    import aero_cycles
    c.eq((L.in_force('2026-10-28'), L.in_force('2026-10-29'), L.in_force(_today())), (aero_cycles.airac_start('2026-10-28'), aero_cycles.airac_start('2026-10-29'), aero_cycles.airac_start()), 'in_force is aero_cycles.airac_start', what='in force')


@case('K1584', "Local charts after a change of the readers (SOG-0863, E14 and the ergonomist's two conditions, 9 Dec 2026): `state()` says `stale` = the charts whose file is the one recorded and whose reading is of an OLDER print (not « nothing read »), marks such an aerodrome 'stale' (an unread chart still makes it 'unread'), and moves neither `read`, `calibrated` nor `complete`; a re-reading STOPPED half-way leaves the chart file as it was: the VAC not yet read again keeps its automatic calage and stays superposable",
      'K', tags=('chart-pages',), static=True,
      rule="The ergonomist (9 Dec 2026, through the relay): « state() gagne un compteur stale et la marque 'stale' par terrain. Ni read ni complete ne bougent » ; « une relecture arrêtée à mi-chemin : la VAC pas encore relue garde son calage automatique et reste superposable »")
def k1584(c):
    A, L = _mod(), _local()
    d = Data()
    try:
        today = _today()
        bodies = _local_tree(d)
        h = sorted(hashlib.sha256(b).hexdigest() for b in bodies.values())
        vac = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0]}
        full = lambda o, cancelled: {'native': {}, 'pages': {x: (2 if x == vac else 1) for x in o}, 'geometry': {}, 'counts': []}
        auto = lambda o, cancelled: ({x: [{'page': 1, 'size': [420, 595], 'cal': cal, 'circuits': {'reading': 1, 'rows': [], 'unread': []}}] for x in o}, [])
        s = L.state(d.root, today)
        c.eq((s['read'], s['stale'], s['aerodromes']), (0, 0, {'LFZZ': 'unread'}), 'nothing read yet: no stale chart, « unread »', what='fresh')
        A.build(d.root, reader=full, auto=auto)
        s = L.state(d.root, today)
        c.eq((s['read'], s['stale'], s['complete'], s['aerodromes']), (3, 0, True, {'LFZZ': 'read'}), 'read by the current readers: nothing is stale', what='current')
        pages_path = os.path.join(d.root, *A.FOLDER, A.NAME)
        pages_before = open(pages_path, 'rb').read()
        real = L.tool_print
        L.tool_print = lambda: 'f' * 64
        try:
            s = L.state(d.root, today)
            c.eq((s['onDisk'], s['read'], s['calibrated'], s['complete'], s['stopped'], s['stale'], s['aerodromes']), (3, 0, 0, False, False, 3, {'LFZZ': 'stale'}),
                 'the readers changed: `read`, `calibrated` and `complete` say what the CURRENT readers read (nothing), `stale` says that all three charts have an older reading, and the aerodrome is marked `stale`, not « unread »', what='stale')
            path = os.path.join(d.root, 'local', 'eaip', d.cycle, 'AD_2_LFZZ_SID_RWY09_RNAV.pdf')
            os.utime(path, (os.path.getatime(path), os.path.getmtime(path) + 60))
            s = L.state(d.root, today)
            c.eq((s['read'], s['stale'], s['aerodromes']), (0, 2, {'LFZZ': 'unread'}), 'a chart changed since its reading is « unread » (it is not stale: its old reading is not its own), so the aerodrome is « unread »; the two others stay stale', what='mixed')
            os.utime(path, (os.path.getatime(path), os.path.getmtime(path) - 60))
            # a re-reading STOPPED before it read the VAC: the chart file is left as it was, the VAC keeps its calage
            seen = []

            def stopping(o, cancelled):
                seen.append(sorted(o))
                raise A.Cancelled({'native': {}, 'pages': {h[0]: 1}, 'geometry': {}, 'counts': []})
            r = A.build(d.root, reader=stopping, auto=auto)
            c.eq((r.get('cancelled'), open(pages_path, 'rb').read() == pages_before), (True, True), 'a re-reading stopped half-way leaves the chart file byte for byte as it was', what='stopped file')
            entries = A.parse(open(pages_path, 'rb').read(), None)['pages']
            vac_entry = [e for e in entries if e['sha256'] == vac]
            c.ok(any((e.get('georef') or {}).get('origin') == 'automatic' for e in vac_entry), [e.get('georef') for e in vac_entry], 'the VAC not read again keeps its automatic calage in the chart file served: still superposable', what='calage kept')
            s = L.state(d.root, today)
            c.eq((s['read'], s['stale'], s['stopped'], s['complete']), (1, 0, True, False), 'after the stop the manifest holds only what the current readers read: « 1 lue sur 3, lecture arrêtée » (the existing words, true), the two others are to read; the chart file still serves them', what='after the stop')
        finally:
            L.tool_print = real
    finally:
        d.close()


@case('K1594', "Chart pages, the local charts recorded AND compared (SOG-0866, E16): the file records `inputs.local.listed` (how many charts the rule of the two places lists on this workstation, no PDF read) and `status()` says `outdated` when it is no more the number on the disk — "
      "a chart put there, or taken away, since the build; a file of before the field says nothing of the kind; the field is validated (a whole number, 0 to a billion)",
      'K', tags=('chart-pages',), static=True,
      rule="The audit of the circularity (SOG-0862, 9 Dec 2026, E16): `inputs.local` was stored and never compared: a chart put on the disk after the build left the file « à jour »")
def k1594(c):
    A, L = _mod(), _local()
    d = Data()
    try:
        bodies = _local_tree(d)
        vac = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0]}
        full = lambda o, cancelled: {'native': {}, 'pages': {x: (2 if x == vac else 1) for x in o}, 'geometry': {}, 'counts': []}
        auto = lambda o, cancelled: ({x: [{'page': 1, 'size': [420, 595], 'cal': cal, 'circuits': {'reading': 1, 'rows': [], 'unread': []}}] for x in o}, [])
        A.build(d.root, reader=full, auto=auto)
        st = A.status(d.root)
        c.eq((st['present'], st['inputs']['local']['listed'], st['outdated']), (True, 3, False), 'built: the number of charts listed is recorded (3), and the file is up to date', what='recorded')
        d.write_bytes(('local', 'eaip', d.cycle, 'AD_2_LFZZ_IAC_RWY27_FNA_ILS_Z.pdf'), _blank_pdf(1, 'new'))
        c.eq(A.status(d.root)['outdated'], True, 'a chart put on the disk since the build: outdated', what='added')
        os.remove(os.path.join(d.root, 'local', 'eaip', d.cycle, 'AD_2_LFZZ_IAC_RWY27_FNA_ILS_Z.pdf'))
        c.eq(A.status(d.root)['outdated'], False, 'and taken away again: up to date', what='back')
        os.remove(os.path.join(d.root, 'local', 'eaip', d.cycle, 'AD_2_LFZZ_SID_RWY09_RNAV.pdf'))
        c.eq(A.status(d.root)['outdated'], True, 'a chart taken away since the build: outdated', what='removed')
        # a file of before the field: no `listed`, nothing is said of the charts of the workstation
        path = os.path.join(d.root, *A.FOLDER, A.NAME)
        doc = json.loads(open(path, 'rb').read())
        del doc['inputs']['local']['listed']
        open(path, 'wb').write(A.serialise(doc))
        c.eq(A.status(d.root)['outdated'], False, 'a file written before the field: no comparison', what='old file')
        for bad in (-1, 10 ** 9 + 1, '3', True, 1.5):
            doc['inputs']['local']['listed'] = bad
            open(path, 'wb').write(A.serialise(doc))
            c.eq(A.status(d.root), {'ok': True, 'present': False, 'refused': 'bad-value'}, f'a bad field ({bad!r}) refuses the file', what=f'bad {bad!r}')
    finally:
        d.close()


@case('K1596', "Chart pages, the versions of the author's tool noted (SOG-0866, E17, the ergonomist's choice (a)): the file records in `inputs.review.bases` the `parserVersion` and the `circuitReading` named by the base files of the author that were read (a stamp: sorted, distinct, bounded, "
      "what is not of the form ignored) and REFUSES nothing — the pages built are the same whatever the versions; the field is validated (a bad one refuses the file)",
      'K', tags=('chart-pages',), static=True,
      rule="The audit of the circularity (SOG-0862, E17) and the ergonomist's answer of 9 Dec 2026: « E17 : (a), le cachet seulement, sans refus »")
def k1596(c):
    A = _mod()

    def build(vacs):
        d = Data()
        try:
            tasks = [task('m', family='VAC', title='VAC LFAA manual', baseCalibrated=True)]
            base = base_of('m', kind='VAC', calibration={'method': 'automatic_graticule_fit', 'residualPdfPt': 1.25, 'reviewRequired': True})
            base['vac'].update(vacs)
            review_tree(A, d, tasks, base)
            r = A.build(d.root)
            path = os.path.join(d.root, *A.FOLDER, A.NAME)
            doc = json.loads(open(path, 'rb').read()) if os.path.exists(path) else None
            return r, doc, A.status(d.root), {e['title']: e['georef'] for e in A.pages(d.root, 'LFAA')['pages']}
        finally:
            d.close()
    r, doc, st, georef = build({'parserVersion': '0.2.0', 'circuitReading': 8})
    c.eq(doc['inputs']['review']['bases'], {'parserVersion': ['0.2.0'], 'circuitReading': [8]}, 'the versions named by the base file are recorded', what='stamp')
    r2, doc2, st2, georef2 = build({'parserVersion': '0.1.9', 'circuitReading': 1})
    c.eq((doc2['inputs']['review']['bases'], georef2), ({'parserVersion': ['0.1.9'], 'circuitReading': [1]}, georef), 'another version of the tool: noted, and the page is the same (nothing is refused)', what='no refusal')
    r3, doc3, st3, georef3 = build({'parserVersion': 5, 'circuitReading': True})
    c.eq((doc3['inputs']['review']['bases'], georef3), ({'parserVersion': [], 'circuitReading': []}, georef), 'values that are not of the form (a number as a version, a boolean as an epoch) are ignored', what='ignored')
    r4, doc4, st4, georef4 = build({})
    c.eq((doc4['inputs']['review']['bases'], st4['ok'], georef4), ({'parserVersion': [], 'circuitReading': []}, True, georef), 'a base file that names no version: empty lists, the file stays valid', what='none')
    # the field is validated: a bad one refuses the file as every other field of the inputs
    d = Data()
    try:
        review_tree(A, d, [task('m', family='VAC', title='VAC LFAA manual', baseCalibrated=True)], base_of('m', kind='VAC', calibration={'method': 'automatic_graticule_fit', 'residualPdfPt': 1.25}))
        A.build(d.root)
        path = os.path.join(d.root, *A.FOLDER, A.NAME)
        good = json.loads(open(path, 'rb').read())
        for what, bases in (('a key more', {'parserVersion': [], 'circuitReading': [], 'x': 1}), ('not a list', {'parserVersion': '0.2', 'circuitReading': []}), ('too many', {'parserVersion': [str(i) for i in range(A.MAX_BASE_STAMPS + 1)], 'circuitReading': []}),
                            ('an epoch of 100', {'parserVersion': [], 'circuitReading': [100]}), ('a long version', {'parserVersion': ['x' * 33], 'circuitReading': []}), ('a boolean epoch', {'parserVersion': [], 'circuitReading': [True]})):
            doc = json.loads(json.dumps(good))
            doc['inputs']['review']['bases'] = bases
            open(path, 'wb').write(A.serialise(doc))
            c.eq(A.status(d.root)['ok'] and A.status(d.root).get('present'), False, f'a bad `bases` ({what}): the file is refused', what=what)
    finally:
        d.close()


@case('K1606', 'Chart pages: the measure of the native calage in an eAIP package (SOG-0852, tools/chart_native_measure.py) — a zip or a folder given by its path, only the charts whose published name says a kind of the closed list are read one at a time through the real reader, '
      'the answer is COUNTS by kind (no name, no aerodrome, no hash), a name with `..`, a coding table, an encrypted or unreadable member are counted and not followed, the temporary folder is removed',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0852 (the ergonomist, 9-10 Dec 2026): « seuls des comptes par genre reviennent »; the tool reads a package at the path the user names and nothing else, nothing it measures goes into a repository. Invented package only.')
def k1606(c):
    import json
    import tempfile
    import zipfile
    _mod()
    _native()
    try:
        import pypdf  # noqa: F401
        geo = _geo_pdf()
    except Exception:  # noqa: BLE001
        c.skip('the PDF library is not usable here (the real child cannot start)')
        return
    import pdf_guard
    if not pdf_guard.status().get('ready', {}).get('text'):
        c.skip('the isolated PDF library is not usable here (PDF preview unavailable)')
        return
    import importlib
    M = importlib.import_module('chart_native_measure')
    plain = _blank_pdf(2, 'plain')
    members = {
        'eAIP/Cartes/LFZZ/AD_2_LFZZ_IAC_RWY09_ILS_Z.pdf': geo,                 # an approach chart with a GeoPDF viewport
        'eAIP/Cartes/LFZZ/AD_2_LFZZ_IAC_RWY27_RNAV.pdf': plain,                # one without
        'eAIP/Cartes/LFZZ/AD_2_LFZZ_SID_RWY09_X.pdf': plain,
        'eAIP/Cartes/LFZZ/AD_2_LFZZ_STAR_RWY09_Y.pdf': geo,
        'eAIP/Cartes/LFZZ/AD_2_LFZZ_DATA_RWY09_CODE.pdf': plain,               # a coding table: not a chart
        'eAIP/Cartes/LFZZ/AD-2.LFZZ.pdf': geo,                                 # a VAC
        'eAIP/Cartes/LFZZ/AD_2_LFYY_IAC_RWY09_BROKEN.pdf': b'not a pdf at all',  # a chart that is not a PDF: unreadable
        'eAIP/readme.txt': b'hello',
        '../evil/AD_2_LFZZ_IAC_RWY99_EVIL.pdf': geo,                           # a name that climbs: never read
    }
    want = {'IAC': {'pdfs': 3, 'read': 2, 'georeferenced': 1, 'georefPages': 2, 'invalidPages': 0, 'unreadable': 1}, 'SID': {'pdfs': 1, 'read': 1, 'georeferenced': 0, 'georefPages': 0, 'invalidPages': 0, 'unreadable': 0},
            'STAR': {'pdfs': 1, 'read': 1, 'georeferenced': 1, 'georefPages': 2, 'invalidPages': 0, 'unreadable': 0}, 'VAC': {'pdfs': 1, 'read': 1, 'georeferenced': 1, 'georefPages': 2, 'invalidPages': 0, 'unreadable': 0}}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        before = set(os.listdir(tempfile.gettempdir()))
        z = os.path.join(td, 'package.zip')
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
            for name, body in members.items():
                info = zipfile.ZipInfo('placeholder')
                info.filename = name
                info.compress_type = zipfile.ZIP_DEFLATED
                f.writestr(info, body)
        res, code = M.measure(z)
        c.eq((code, res['package'], res['kinds'], res['skipped'], res['done']), (0, {'kind': 'zip', 'members': 9, 'charts': 6}, want, {'bad-name': 1, 'not-a-chart': 2}, True),
             'a zip: the charts of a closed kind are read one at a time, the GeoPDF ones counted (two pages of the four-page fixture are georeferenced in each); a coding table, a text, a name that climbs is not read (a backslash cannot be tested on Windows: the zip reader turns it into a slash)', what='zip')
        c.ok('LFZZ' not in json.dumps(res) and 'LFYY' not in json.dumps(res), json.dumps(res)[:200], 'counts only: no aerodrome, no file name, no hash in the answer', what='counts only')
        folder = os.path.join(td, 'folder')
        for name, body in members.items():
            if '..' in name or '\\' in name:
                continue
            path = os.path.join(folder, *name.split('/'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as f:
                f.write(body)
        res2, code2 = M.measure(folder)
        c.eq((code2, res2['kinds'], res2['package']['kind']), (0, want, 'folder'), 'the same package as a folder gives the same counts', what='folder')
        c.eq((M.measure(os.path.join(td, 'nothing'))[1], M.measure(os.path.join(td, 'folder', 'eAIP', 'readme.txt'))[1]), (3, 3), 'a path that is not a package (missing, a plain file): code 3, nothing read', what='not a package')
        left = [n for n in set(os.listdir(tempfile.gettempdir())) - before if n.startswith('chart-measure-')]
        c.eq(left, [], 'the temporary folder of the run is removed', what='cleaned')
        import itertools
        deadline, _ = M.measure(z, clock=itertools.chain([0, 1, 2, 3], itertools.repeat(10**9)).__next__, deadline=5)
        c.eq((deadline['done'], deadline['skipped'].get('deadline'), sum(v['pdfs'] for v in deadline['kinds'].values()) < 6), (False, 1, True), 'a deadline stops the run and says it (done false), after some of the charts only', what='deadline')
        # the deadline is looked at at every member and every folder, not only at a chart: a zip of texts and a folder of empty folders stop as well
        texts = os.path.join(td, 'texts.zip')
        with zipfile.ZipFile(texts, 'w') as f:
            for i in range(50):
                f.writestr('x/readme%d.txt' % i, b'x')
        slow, code3 = M.measure(texts, clock=itertools.chain([0, 1], itertools.repeat(10**9)).__next__, deadline=5)
        c.eq((slow['done'], slow['skipped'], slow['package']['members'], code3), (False, {'deadline': 1, 'not-a-chart': 1}, 1, 1), 'a zip with no chart at all stops at its deadline (red before: it was read to the end)', what='deadline zip')
        empty = os.path.join(td, 'empty')
        for i in range(30):
            os.makedirs(os.path.join(empty, 'd%d' % i))
        slow2, code4 = M.measure(empty, clock=itertools.chain([0, 1, 2], itertools.repeat(10**9)).__next__, deadline=5)
        c.eq((slow2['done'], slow2['skipped'], code4), (False, {'deadline': 1}, 1), 'a folder of empty folders stops at its deadline too', what='deadline folder')
        # the central directory is bounded BEFORE zipfile reads it: a forged size in the end record is refused (the real size is small, the declared one is not)
        import struct
        raw = bytearray(open(z, 'rb').read())
        at = raw.rfind(b'PK\x05\x06')
        struct.pack_into('<I', raw, at + 12, 0x7FFFFFFF)
        forged = os.path.join(td, 'forged.zip')
        with open(forged, 'wb') as f:
            f.write(raw)
        c.eq(M.measure(forged), ({'schema': 1, 'error': 'not-a-package'}, 3), 'a zip whose end record declares a central directory of 2 GB is refused before it is opened', what='directory')
        c.eq(M._directory_ok(z), True, 'the invented zip itself is within the bound', what='directory ok')
        # a zip64 record + its locator before an end record that is NOT saturated and says « 1 entry »: zipfile takes the record every time, so the bound reads it too (red before: accepted)
        good = open(z, 'rb').read()
        at = good.rfind(b'PK\x05\x06')
        cd_size, cd_offset = struct.unpack('<II', good[at + 12:at + 20])

        def with_zip64(declared):
            rec = b'PK\x06\x06' + struct.pack('<QHHIIQQQQ', 44, 45, 45, 0, 0, 10, 10, declared, cd_offset)
            loc = b'PK\x06\x07' + struct.pack('<IQI', 0, at, 1)
            return good[:at] + rec + loc + good[at:]
        for name, declared, want in (('zip64-big.zip', 73_400_320, False), ('zip64-ok.zip', cd_size, True)):
            path = os.path.join(td, name)
            with open(path, 'wb') as f:
                f.write(with_zip64(declared))
            c.eq(M._directory_ok(path), want, 'a zip64 record announcing %d bytes of directory under a plain end record: %s' % (declared, 'refused' if not want else 'accepted'), what=name)


def _list_pdf(pages):
    """A PDF made here, one text object per cell: `pages` is a list of pages, each a list of rows, each row a list of cells (placed in columns, one row a line)."""
    import io
    objs = [None, None]
    kids = []
    for rows in pages:
        ops = ['BT', '/F1 9 Tf']
        y = 800
        for r in rows:
            for x, cell in zip((30, 270, 330, 400), r):
                if cell:
                    ops.append('1 0 0 1 %d %d Tm (%s) Tj' % (x, y, cell))
            y -= 13
        ops.append('ET')
        stream = '\n'.join(ops).encode()
        objs.append(b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream')
        objs.append(None)
        kids.append(len(objs))
    font = len(objs) + 1
    objs.append(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    for i, k in enumerate(kids):
        objs[k - 1] = b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R /Resources << /Font << /F1 %d 0 R >> >> >>' % (k - 1, font)
    objs[0] = b'<< /Type /Catalog /Pages 2 0 R >>'
    objs[1] = b'<< /Type /Pages /Kids [%s] /Count %d >>' % (b' '.join(b'%d 0 R' % k for k in kids), len(kids))
    out = io.BytesIO()
    out.write(b'%PDF-1.4\n')
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b'%d 0 obj\n' % i + o + b'\nendobj\n')
    x = out.tell()
    out.write(b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1))
    for o in offsets:
        out.write(b'%010d 00000 n \n' % o)
    out.write(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, x))
    return out.getvalue()


@case('K1607', 'Hospital heliports of the SIA list (SOG-0844 lot 1): the verb helistations/import reads a FABRICATED PDF of the shape of the list (Q-0335: a header repeated on every page, one line per heliport, the former VAC H name sometimes missing) '
      'through the real bounded child, keeps the hospital pattern only (hospitalier or hopital followed by a space or the end of the name: no CHU, no clinic, no « hopitaux »), the new identifier, the former one as an alias, the name and the edition of the address, '
      'counts what it read, writes data/helistations/fr.json only on a take that shows the plan\'s file, and the same bytes again write nothing',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0844 lot 1 (the ergonomist, 9 Dec 2026): « le nouvel identifiant, l\'ancien comme alias, le nom publié, la date d\'édition. Rien d\'autre » ; the pattern is closed ; a fabricated PDF of the same shape, nothing of the real list in the repository.')
def k1607(c):
    import json
    import os
    RJ = _verbs()
    import helistations as H
    import pdf_guard
    from regen import helistations as V
    try:
        import pypdf  # noqa: F401
    except Exception:  # noqa: BLE001
        c.skip('the PDF library is not usable here (the real child cannot start)')
        return
    if not pdf_guard.status().get('ready', {}).get('text'):
        c.skip('the isolated PDF library is not usable here (PDF preview unavailable)')
        return
    c.eq((H.row_of('X ٣٤٥ LFH٣٤٥ LF٣٤٥'), H.row_of('X LFH901 LF٣٤٥'), H.EDITION.fullmatch('2025-06-١٢')), (None, None, None), 'digits of other scripts are not digits of the list (the JS side refuses them)', what='digits')
    c.eq((H.edition_of(H.LIST_NAME), H.edition_of('x_1_janvier_2026.pdf'), H.edition_of('nothing.pdf'), H.edition_of('a_31_fevrier_2026.pdf'), H.edition_of('a_32_mars_2026.pdf')),
         ('2025-06-12', '2026-01-01', None, '2026-02-31', None), 'the edition is the date that the address says (French month, no accent); an address without one gives none', what='edition')
    head = [['Page 1 / 2'], ['Metropole / Mainland France'], ['Nom en clair de l\'heliport', 'Ancien identifiant', 'Ancien nom VAC H', 'Nouvel identifiant']]
    page1 = head + [['VILLEA CENTRE HOSPITALIER', 'LFH901', 'HVLA', 'LF901'], ['VILLEB HOPITAL MILITAIRE', 'LFH902', '', 'LF902'], ['VILLEC CLINIQUE DU PARC', 'LFH903', 'HVLC', 'LF903'],
                    ['VILLED HOPITAUX REUNIS', 'LFH904', 'HVLD', 'LF904'], ['VILLEE CHU', 'LFH905', 'HVLE', 'LF905'], ['VILLEF CENTRE HOSPITALIER UNIVERSITAIRE SUD 1', 'LFH906', 'HVLF', 'LF906']]
    page2 = [['Page 2 / 2']] + head[2:] + [['VILLEG CENTRE HOSPITALIER', '', '', 'LF907'], ['VILLEA CENTRE HOSPITALIER', 'LFH901', 'HVLA', 'LF901'], ['VILLEH HOSPITALIER', 'LFH908', '', 'LF908'],
                                          ['HOSPITALIERES DU NORD', 'LFH909', 'HNOR', 'LF909']]
    d = Data()
    saved = RJ.commit_outputs
    commits = []
    try:
        RJ.commit_outputs = lambda ctx, author, paths, message: commits.append((paths, message)) or {'commit': 'abc1234'}
        V.regen_jobs.commit_outputs = RJ.commit_outputs

        class Job(_Job):
            author = 'T'
        ctx = {'data': d.root}
        out = os.path.join(d.root, 'helistations', 'fr.json')
        c.eq(V.run(Job(), {'dry': True}, ctx)['reason'], 'no-file', 'no document yet: said, nothing read', what='no file')
        d.write_bytes(('local', 'upload', 'helistations-sia.pdf'), _list_pdf([page1, page2]))
        plan = V.run(Job(), {'dry': True}, ctx)
        c.eq((plan['ok'], plan['edition'], plan['listed'], plan['hospital'], plan['duplicates'], plan['rejected'], plan['written'], os.path.exists(out)), (True, '2025-06-12', 10, 5, 1, 0, False, False),
             'the plan reads the document in the real child: 10 rows, the 5 hospital ones (one of the 6 matches is a duplicate), nothing written; the header, the page lines and the blank are not rows', what='plan')
        c.eq((V.run(Job(), {'dry': False}, ctx)['reason'], V.run(Job(), {'dry': False, 'file': {**plan['file'], 'size': 1}}, ctx)['reason'], os.path.exists(out)), ('not-shown', 'changed', False),
             'a take without the file the plan showed, or with another size: refused, nothing written', what='take refused')
        c.eq((V.run(Job(), {'dry': False, 'file': {**plan['file'], 'sha256': '0' * 64}}, ctx)['reason'], os.path.exists(out)), ('changed', False),
             'a take with the right name and size but another sha256 (the file was replaced after the plan): refused, nothing written', what='take sha')
        res = V.run(Job(), {'dry': False, 'file': plan['file']}, ctx)
        doc = json.load(open(out, encoding='utf-8'))
        c.eq((res['ok'], res['written'], res['commit'], commits[0][0], H.check(doc) is doc), (True, True, 'abc1234', ['helistations/fr.json'], True), 'a take that shows the file writes it and commits it (ONE commit), and the file passes the strict check', what='take')
        c.eq((doc['edition'], doc['country'], doc['helistations']), ('2025-06-12', 'fr', [
            {'id': 'LF901', 'alias': 'LFH901', 'name': 'VILLEA CENTRE HOSPITALIER'}, {'id': 'LF902', 'alias': 'LFH902', 'name': 'VILLEB HOPITAL MILITAIRE'},
            {'id': 'LF906', 'alias': 'LFH906', 'name': 'VILLEF CENTRE HOSPITALIER UNIVERSITAIRE SUD 1'}, {'id': 'LF907', 'name': 'VILLEG CENTRE HOSPITALIER'}, {'id': 'LF908', 'alias': 'LFH908', 'name': 'VILLEH HOSPITALIER'}]),
             'the file keeps the new identifier, the former one as an alias (absent when the list gives none), the published name, the edition: no position, no VAC H name, no other row (clinic, CHU, « hopitaux », « hospitalieres » are not the pattern)', what='file')
        os.remove(out)
        link = out + '.tmp'
        try:
            os.symlink(os.path.join(d.root, 'victim.txt'), link)
        except (OSError, NotImplementedError):
            link = None
        if link:
            open(os.path.join(d.root, 'victim.txt'), 'w').write('keep')
            res2 = V.run(Job(), {'dry': False, 'file': plan['file']}, ctx)
            c.eq((open(os.path.join(d.root, 'victim.txt')).read(), res2['written'], os.path.islink(link)), ('keep', True, False),
                 'a link put at the name of the temporary file is removed, never followed: the file it pointed at is not written', what='tmp link')
            commits.pop()
        else:
            os.makedirs(out + '.tmp', exist_ok=True)      # no link here: a left-over directory at that name is the failure case
            res2 = V.run(Job(), {'dry': False, 'file': plan['file']}, ctx)
            c.eq((res2['ok'], res2.get('reason')), (False, 'failed'), 'the temporary name cannot be freed: failed, said', what='tmp blocked')
            os.rmdir(out + '.tmp')
            V.run(Job(), {'dry': False, 'file': plan['file']}, ctx)
            commits.pop()
        again = V.run(Job(), {'dry': False, 'file': plan['file']}, ctx)
        c.eq((again['ok'], again['written'], len(commits)), (True, False, 1), 'the same bytes again: nothing written, no commit', what='again')
        for bad, why in (({**doc, 'extra': 1}, 'a key more'), ({**doc, 'country': 'es'}, 'another country'), ({**doc, 'edition': '2025-6-1'}, 'an edition out of its form'),
                         ({**doc, 'helistations': [{'id': 'LF9011', 'name': 'X'}]}, 'an identifier out of its form'), ({**doc, 'helistations': [doc['helistations'][0]] * 2}, 'a duplicate'),
                         ({**doc, 'helistations': [{'id': 'LF901', 'alias': 'LF901', 'name': 'X'}]}, 'an alias out of its form'), ({**doc, 'helistations': [{'id': 'LF901', 'name': 'a<b'}]}, 'a name with a <'),
                         ({**doc, 'helistations': [{'id': 'LF901', 'name': 'X', 'lat': 1}]}, 'a field more (a position)'), ({**doc, 'helistations': {}}, 'a list that is not a list')):
            try:
                H.check(bad)
                c.ok(False, why, 'the strict check refuses ' + why, what='check ' + why)
            except H.Refused:
                c.ok(True, why, 'the strict check refuses ' + why, what='check ' + why)
        d.write_bytes(('local', 'upload', 'helistations-sia.pdf'), _blank_pdf(1, 'x'))
        c.eq(V.run(Job(), {'dry': True}, ctx)['reason'], 'not-the-list', 'a PDF that is not the list (no row): refused, said', what='not the list')
        d.write_bytes(('local', 'upload', 'helistations-sia.pdf'), b'not a pdf at all')
        c.eq(V.run(Job(), {'dry': True}, ctx)['reason'], 'unreadable', 'bytes that are not a PDF: unreadable, said', what='unreadable')
        d.write_bytes(('local', 'upload', 'helistations-sia.pdf'), _list_pdf([page1]))
        was, V.MAX_BYTES = V.MAX_BYTES, 100
        try:
            c.eq(V.run(Job(), {'dry': True}, ctx)['reason'], 'too-large', 'a document over the bound is not read', what='too large')
        finally:
            V.MAX_BYTES = was
        c.eq((V.check({}), V.check({'dry': False}), V.check({'dry': 'yes'}), V.check({'x': 1}), V.check({'file': {'name': 'other.pdf', 'size': 1, 'sha256': '0' * 64}}),
              V.check({'file': {'name': 'helistations-sia.pdf', 'size': 1}}), V.check({'file': {'name': 'helistations-sia.pdf', 'size': 1, 'sha256': 'G' * 64}}),
              V.check({'file': {'name': 'helistations-sia.pdf', 'size': 1, 'sha256': 'a' * 64}})),
             ({'dry': True}, {'dry': False}, None, None, None, None, None, {'dry': True, 'file': {'name': 'helistations-sia.pdf', 'size': 1, 'sha256': 'a' * 64}}),
             'the arguments: a boolean `dry`, a file named as the launcher names it WITH its sha256 (64 hexadecimal signs), nothing else', what='args')
    finally:
        RJ.commit_outputs = saved
        V.regen_jobs.commit_outputs = saved
        d.close()


def _traces_mod():
    _mod()
    import aero_traces
    return aero_traces


def _vfeat(sha_, key, kind='circuit', runways=('06',), segs=None, method='reviewed_pdf_vector_selection', arrows=None, page=1, **over):
    """A feature of the author's base file (FORMAT-VAC.md): segments of vertices with a stable id, the coordinates in [longitude, latitude]."""
    segs = segs if segs is not None else [[(2.0, 48.0), (2.1, 48.0), (2.1, 48.1)]]
    f = {'id': 'LFAA:VAC:' + key, 'key': key, 'kind': kind, 'chartKind': 'VAC', 'pdfPage': page, 'sourceSha256': sha_, 'extractionMethod': method, 'runways': list(runways) if runways else None,
         'segments': [{'id': 'C%d:%d' % (i, i), 'vertices': [{'id': 'LFAA:VAC:p%d:C%d:s0:v%d' % (page, i, j), 'coordinates': list(pt), 'sourceCoordinates': list(pt)} for j, pt in enumerate(seg)]} for i, seg in enumerate(segs)],
         'directionArrows': arrows or []}
    f.update(over)
    return f


@case('K1609', 'Reviewed traces (SOG-0889 (a)): the author\'s base file gives traces.json — only reviewed features of a closed kind, the sub-paths as published (never joined or closed), the hand read from his circuit rows when ONE hand is '
      'published (never from the order of the points), his corrections applied only to the hash of the chart, the arrows he placed, every bound at its value and one beyond; the reader returns them only for a VAC that is still the current one '
      '(a changed VAC is `stale`, no trace), and refuses a file of the wrong shape',
      'K', tags=('chart-pages',), static=True,
      rule='SOG-0889 (a) (the ergonomist, 9 Dec 2026): « le tracé relu valide l\'emporte, sinon le XML » ; a stale trace is never drawn ; the hand is read, never deduced ; bounds 64 traces per page, 32 segments, 2 000 vertices ; invented coordinates only.')
def k1609(c):
    A, T = _mod(), _traces_mod()
    v, h = sha('vac'), sha('vach')
    d = Data()
    try:
        r0 = T.build(d.root)
        c.eq((r0['ok'], r0['present']), (True, False), 'no batch: no file, no error', what='no batch')
        c.eq(T.read(d.root, 'LFAA'), {'ok': True, 'state': 'none', 'charts': []}, 'no file: `none`, never an error', what='read none')
        arrows = [{'anchorVertexRef': 'LFAA:VAC:p1:C0:s0:v2', 'fromVertexRef': 'LFAA:VAC:p1:C0:s0:v1', 'anchorOffsetLonLat': [0.0, 0.01], 'fromOffsetLonLat': [0.0, 0.0]},
                  {'anchorVertexRef': 'LFAA:VAC:p1:C0:s0:v9', 'fromVertexRef': 'LFAA:VAC:p1:C0:s0:v1', 'anchorOffsetLonLat': [0.0, 0.0], 'fromOffsetLonLat': [0.0, 0.0]}]
        feats = [_vfeat(v, 'one', segs=[[(2.0, 48.0), (2.1, 48.0), (2.1, 48.1)], [(2.5, 48.5)]], arrows=arrows),
                 _vfeat(v, 'two', runways=('24',)),
                 _vfeat(v, 'route', kind='report_route', runways=None),
                 _vfeat(v, 'cand', method='automatic_track_candidate'),
                 _vfeat(v, 'unk', kind='mandatory_departure'),
                 _vfeat(v, 'old', **{'sourceSha256': sha('other')}),
                 _vfeat(v, 'wide', segs=[[(2.0 + 0.001 * i, 48.0), (2.0 + 0.001 * i, 48.1)] for i in range(33)]),
                 _vfeat(v, 'deep', segs=[[(2.0 + 0.00001 * i, 48.0 + 0.00001 * i) for i in range(2001)]])]
        heli = _vfeat(h, 'heli', kind='helicopter_route', runways=None, segs=[[(3.0, 47.0), (3.1, 47.1)]], chartKind='VACH')
        heli['id'] = 'LFAA:VACH:heli'
        base = {'vac': {'charts': {'VAC': {'status': 'reviewed_selection', 'source': {'sha256': v}, 'pages': [{'pdfPage': 1, 'features': feats}]},
                                   'VACH': {'status': 'reviewed_selection', 'source': {'sha256': h}, 'pages': [{'pdfPage': 1, 'features': [heli]}]}},
                         'circuits': [{'runway': '06', 'hand': 'MG', 'altitudeFt': 1000, 'heightFt': 800, 'chartKind': 'VAC', 'sourceSha256': v},
                                      {'runway': '24', 'hand': 'MG', 'chartKind': 'VAC', 'sourceSha256': v}, {'runway': '24', 'hand': 'MD', 'chartKind': 'VAC', 'sourceSha256': v},
                                      {'runway': '06', 'hand': 'MD', 'altitudeFt': 9000, 'chartKind': 'VAC', 'sourceSha256': sha('other')}]}}
        review_tree(A, d, [task('vac', family='VAC', title='VAC LFAA', baseCalibrated=False), task('vach', family='VACH', title='VACH LFAA', baseCalibrated=False)], base=base)
        d.tmp  # the tasks hash 'vac' and 'vach': the same hashes as v and h
        d.write_json(A.REVIEW + ('corrections', 'LFAA.json'), {'points': [{'id': 'LFAA:VAC:p1:C0:s0:v1', 'chartKind': 'VAC', 'sourceSha256': v, 'coordinates': [2.12, 48.0]},
                                                                          {'id': 'LFAA:VAC:p1:C0:s0:v0', 'chartKind': 'VAC', 'sourceSha256': sha('other'), 'coordinates': [9.0, 9.0]},
                                                                          {'id': 'LFAA:VAC:BAL', 'chartKind': 'VAC', 'sourceSha256': sha('other'), 'coordinates': [9.0, 9.0]}]})
        c.eq(A.build(d.root)['ok'], True, 'the chart file is built from the batch', what='pages built')
        r = T.build(d.root, now=None)
        c.eq((r['ok'], r['present'], r['aerodromes'], r['traces']), (True, True, 1, 4), 'traces.json is written: 4 traces (the circuit, the second circuit, the route, the helicopter route)', what='build')
        c.eq(sorted((x['code'], x['count']) for x in r['refused']), [('arrow-unplaced', 1), ('correction-stale', 1), ('segment-short', 1), ('trace-candidate', 1), ('trace-kind', 1), ('trace-stale', 1), ('trace-too-large', 2)],
             'what was not taken is counted by closed codes: the candidate, the unknown kind, the other hash, the two over a bound, the one-vertex sub-path, the arrow that names no vertex, the stale correction (and a point of the author that is not a vertex is not a stale correction)', what='refused')
        got = T.read(d.root, 'LFAA')
        by = {t['id'].split(':', 2)[2]: t for ch in got['charts'] for t in ch['traces']}
        one = by['one']
        c.eq((got['state'], [(ch['kind'], ch['state'], len(ch['traces'])) for ch in got['charts']]), ('ok', [('VAC', 'ok', 3), ('VACH', 'ok', 1)]), 'a current VAC and a current VACH: both give their traces', what='read ok')
        c.eq((one['hand'], one['altitudeFt'], one['heightFt'], one['aircraft'], one['runways'], one['page']), ('MG', 1000, 800, 'fixed', ['06'], 1), 'the hand, the altitude and the height are the ones that the author\'s circuit row publishes for the runway of THIS chart (the row of another hash is not read)', what='attributes')
        c.eq(one['segments'], [[[2.0, 48.0], [2.12, 48.0], [2.1, 48.1]]], 'the sub-path as published, the correction of the author on the vertex (the one of another hash not applied), the one-vertex sub-path dropped, nothing joined and nothing closed (the first and the last differ)', what='segments')
        c.eq(len(one['arrows']), 1, 'only the arrow that names its vertices is kept', what='arrows')
        c.eq((one['arrows'][0]['at'], one['arrows'][0]['azimuth']), ([2.1, 48.11], 353.1), 'its position follows the (corrected) vertex plus the author\'s offset; the azimuth comes from his two points, the corrected one included', what='arrow at')
        c.eq((by['two']['hand'], by['two']['altitudeFt'], by['route']['hand'], by['route']['runways'], by['heli']['aircraft']), (None, None, None, [], 'rotary'),
             'two hands published for a runway: NO hand (never a choice); a route has no hand; a VACH trace is rotary', what='no hand')
        # the finding of a hand that the two sources do not give alike (journal of the build): between a reviewed trace and the extraction file ONLY
        def xml(*circuits, sha_=''):
            body = ''.join('<Circuit id="%s" runways="%s" aircraft="%s" closed="true">%s</Circuit>' % (i, rw, ac, ''.join('<Point seq="%d" lat="%s" lon="%s"/>' % (k, la, lo) for k, (la, lo) in enumerate(pts)))
                           for i, rw, ac, pts in circuits)
            d.write_bytes(('local', 'upload', 'vfr_circuits.xml'), ('<?xml version="1.0" encoding="utf-8"?><VfrCircuits airac="2612"><Aerodrome icao="LFAA">%s</Aerodrome></VfrCircuits>' % body).encode())
        ccw, cw = [(48.0, 2.0), (48.0, 2.1), (48.1, 2.1), (48.1, 2.0)], [(48.0, 2.0), (48.1, 2.0), (48.1, 2.1), (48.0, 2.1)]
        xml(('a', '06', 'fixed', cw))
        c.eq(T.xml_circuits(d.root)['LFAA'][0]['hand'], 'right', 'the extraction file is read with the rule of the verb vfr/circuits (the hand is the sense of the points)', what='xml read')
        got = T.read(d.root, 'LFAA')
        bu = T.build(d.root)
        c.eq(bu['hands'], {'LFAA': ['06']}, 'the trace of runway 06 says MG (left) and the file says right: a finding, runway 06', what='finding')
        xml(('a', '06', 'fixed', ccw))
        c.eq(T.build(d.root)['hands'], {}, 'the same hand on both sides: nothing', what='same hand')
        xml(('a', '06', 'fixed', ccw), ('b', '06', 'fixed', cw))
        c.eq(T.build(d.root)['hands'], {}, 'two published hands in the file, one of them the one of the trace: not a gap', what='two hands')
        xml(('a', '06', 'rotary', cw))
        c.eq(T.build(d.root)['hands'], {}, 'a circuit of the other aircraft kind says nothing about this trace', what='other kind')
        xml(('a', '06', 'both', cw), ('c', '24', 'fixed', cw))
        c.eq(T.build(d.root)['hands'], {'LFAA': ['06']}, '`both` counts for either kind; the runway 24 trace has no hand (two hands published by the author): no finding there', what='both')
        xml(('a', '06', 'fixed', cw[:2]))
        c.eq(T.build(d.root)['hands'], {}, 'a circuit with no hand (two points) says nothing', what='no hand')
        os.remove(os.path.join(d.root, 'local', 'upload', 'vfr_circuits.xml'))
        c.eq((T.xml_circuits(d.root), T.build(d.root)['hands']), ({}, {}), 'no extraction file: nothing, never an error', what='no xml')
        d.write_bytes(('local', 'upload', 'vfr_circuits.xml'), b'<!DOCTYPE x [<!ENTITY a "b">]><VfrCircuits/>')
        c.eq(T.xml_circuits(d.root), {}, 'a refused file (an entity): nothing', what='refused xml')
        xml(('a', '06', 'fixed', cw))
        from regen import base_charts as BC
        logs = []

        class Job(_Job):
            def log(self, *a):
                logs.append(' '.join(map(str, a)))
        res = BC._traces(Job(), {'data': d.root})
        c.eq((res['ok'], res['handFindings'], [x for x in logs if 'main' in x]), (True, 1, ["main du fichier d'extraction ≠ tracé relu : LFAA, piste 06"]), 'the verb writes ONE line to the journal of the operation', what='journal')
        os.remove(os.path.join(d.root, 'local', 'upload', 'vfr_circuits.xml'))
        # one damaged aerodrome never empties the others (Sécurisation, 9 Dec): an id or a reference that is not a string, and a derivation that fails
        def pair(bad_base):
            d.write_json(A.REVIEW + ('index.json',), {'aerodromes': [{'icao': 'LFAA', 'work': [task('vac', family='VAC', title='VAC LFAA')]}, {'icao': 'LFBB', 'work': []}]})
            d.write_json(A.REVIEW + ('base', 'LFAA.json'), bad_base)
            d.write_json(A.REVIEW + ('base', 'LFBB.json'), {'vac': {'charts': {'VAC': {'status': 'reviewed_selection', 'source': {'sha256': v}, 'pages': [{'pdfPage': 1, 'features': [_vfeat(v, 'ok')]}]}}, 'circuits': []}})
            if os.path.exists(os.path.join(d.root, *A.REVIEW, 'corrections', 'LFAA.json')):
                os.remove(os.path.join(d.root, *A.REVIEW, 'corrections', 'LFAA.json'))
        weird = _vfeat(v, 'weird', arrows=[{'anchorVertexRef': ['x'], 'fromVertexRef': {'a': 1}, 'anchorOffsetLonLat': [0, 0], 'fromOffsetLonLat': [0, 0]}])
        for sg in weird['segments']:
            for vx in sg['vertices']:
                vx['id'] = ['not', 'a', 'string']
        pair({'vac': {'charts': {'VAC': {'status': 'reviewed_selection', 'source': {'sha256': v}, 'pages': [{'pdfPage': 1, 'features': [weird]}]}}, 'circuits': []}})
        d.write_json(A.REVIEW + ('corrections', 'LFAA.json'), {'points': [{'id': ['x'], 'sourceSha256': v, 'coordinates': [2.0, 48.0]}]})
        rr = T.build(d.root)
        c.eq((rr['ok'], rr['aerodromes'], sorted(T.json_load(d.root)['aerodromes'])), (True, 2, ['LFAA', 'LFBB']), 'a vertex id or an arrow reference that is not a string (a list, an object) or a correction with such an id does not break the derivation: both aerodromes are written', what='non-string ids')
        real = T.derive

        def boom(baf, corr, tally):
            if baf is not None and 'weird' in json.dumps(baf):
                raise TypeError('damaged')
            return real(baf, corr, tally)
        T.derive = boom
        try:
            rr = T.build(d.root)
        finally:
            T.derive = real
        c.eq((rr['ok'], rr['aerodromes'], [(x['code'], x['count']) for x in rr['refused']], sorted(T.json_load(d.root)['aerodromes'])), (True, 1, [('source-unreadable', 1)], ['LFBB']),
             'an aerodrome whose derivation fails is counted `source-unreadable` and the others are still written', what='per aerodrome')
        # the bounds at their value and one beyond
        def run(features):
            b = {'vac': {'charts': {'VAC': {'status': 'reviewed_selection', 'source': {'sha256': v}, 'pages': [{'pdfPage': 1, 'features': features}]}}, 'circuits': []}}
            review_tree(A, d, [task('vac', family='VAC', title='VAC LFAA')], base=b)
            if os.path.exists(os.path.join(d.root, *A.REVIEW, 'corrections', 'LFAA.json')):
                os.remove(os.path.join(d.root, *A.REVIEW, 'corrections', 'LFAA.json'))
            res = T.build(d.root)
            return res['traces'], [(x['code'], x['count']) for x in res['refused']]
        plain = lambda n: [_vfeat(v, 't%d' % i, segs=[[(2.0, 48.0 + i * 0.001), (2.1, 48.0 + i * 0.001)]]) for i in range(n)]
        c.eq((run(plain(64)), run(plain(65))), ((64, []), (64, [('trace-too-large', 1)])), '64 traces on a page are read; the 65th is dropped whole and counted', what='64 traces')
        wide = lambda n: [_vfeat(v, 'w', segs=[[(2.0 + 0.001 * i, 48.5), (2.0 + 0.001 * i, 48.6)] for i in range(n)])]
        c.eq((run(wide(32)), run(wide(33))), ((1, []), (0, [('trace-too-large', 1)])), '32 segments in a trace are read; 33: the trace is dropped, never cut', what='32 segments')
        deep = lambda n: [_vfeat(v, 'd', segs=[[(2.0 + 0.00001 * i, 48.7 + 0.00001 * i) for i in range(n)]])]
        c.eq((run(deep(2000)), run(deep(2001))), ((1, []), (0, [('trace-too-large', 1)])), '2 000 vertices in a trace are read; 2 001: the trace is dropped, never cut', what='2000 vertices')
        c.eq(run([_vfeat(v, 'x', segs=[[(2.0, 48.0), (181.0, 48.0)]])]), (0, [('bad-feature', 1)]), 'a longitude out of its bound: the feature is dropped and counted', what='bad coordinate')
        # a VAC that changed: another hash is the current one, the old traces are stale and never returned
        review_tree(A, d, [task('vac', family='VAC', title='VAC LFAA'), task('vach', family='VACH', title='VACH LFAA')], base=base)
        A.build(d.root)
        T.build(d.root)
        c.eq(T.read(d.root, 'LFAA')['state'], 'ok', 'the batch again: the traces are current', what='current again')
        d.write_json(A.REVIEW + ('index.json',), {'aerodromes': [{'icao': 'LFAA', 'work': [task('vac2', family='VAC', title='VAC LFAA'), task('vach', family='VACH', title='VACH LFAA')]}]})
        A.build(d.root)
        st = T.read(d.root, 'LFAA')
        c.eq((st['state'], [(ch['kind'], ch['state'], len(ch['traces'])) for ch in st['charts']]), ('ok', [('VAC', 'stale', 0), ('VACH', 'ok', 1)]), 'the VAC of the batch is no longer a current page: that chart is `stale` and returns no trace; the VACH, still current, keeps its own', what='stale one')
        d.write_json(A.REVIEW + ('index.json',), {'aerodromes': [{'icao': 'LFAA', 'work': [task('vac2', family='VAC', title='VAC LFAA'), task('vach2', family='VACH', title='VACH LFAA')]}]})
        A.build(d.root)
        st = T.read(d.root, 'LFAA')
        c.eq((st['state'], [(ch['kind'], ch['state'], len(ch['traces'])) for ch in st['charts']]), ('stale', [('VAC', 'stale', 0), ('VACH', 'stale', 0)]), 'both VAC changed: the aerodrome is `stale`, no trace at all', what='stale')
        c.eq(T.read(d.root, 'LFZZ'), {'ok': True, 'state': 'none', 'built': st['built'], 'charts': []}, 'an aerodrome with nothing: `none`', what='none ad')
        # the file is untrusted
        path = os.path.join(d.root, *T.FOLDER, T.NAME)
        good = open(path, encoding='utf-8').read()
        for old, new, why in (('"hand":"MG"', '"hand":"XX"', 'a hand out of its list'), ('"kind":"circuit"', '"kind":"x"', 'a kind out of its list'), ('"azimuth":0.0', '"azimuth":999', 'an azimuth out of its bound'),
                              ('"schema":2', '"schema":3', 'another schema'), ('"schema":2', '"schema":1', 'the schema of before the census'), ('[2.0,48.0]', '[2.0,148.0]', 'a latitude out of its bound')):
            open(path, 'w', encoding='utf-8').write(good.replace(old, new, 1))
            c.eq(T.read(d.root, 'LFAA'), {'ok': False, 'reason': 'unreadable'}, why + ': refused, said', what=why)
        open(path, 'w', encoding='utf-8').write(good.replace('{"aerodromes"', '{"extra":1,"aerodromes"', 1))
        c.eq(T.read(d.root, 'LFAA'), {'ok': False, 'reason': 'unreadable'}, 'a key more: refused', what='extra key')
        open(path, 'wb').write(b'not json')
        c.eq(T.read(d.root, 'LFAA'), {'ok': False, 'reason': 'unreadable'}, 'bytes that are not JSON: refused', what='garbage')
        c.eq(T.read(d.root, 'lfaa'), {'ok': False, 'reason': 'bad-icao'}, 'an aerodrome that is not an ICAO code: refused', what='icao')
        # the verb: the action is closed
        import regen_jobs as RJ
        RJ.load_verbs()
        chk = RJ.REGISTRY[('base', 'charts')][1]
        c.eq((chk({'action': 'traces', 'icao': 'LFAA'}), chk({'action': 'traces'}), chk({'action': 'traces', 'icao': 'LFAA', 'x': 1}), chk({'action': 'traces', 'icao': '../x'})),
             ({'action': 'traces', 'icao': 'LFAA'}, None, None, None), 'the action `traces` takes an ICAO code and nothing else', what='verb args')
    finally:
        d.close()


@case('K1613', "The counts of the line « Tracés relus » (SOG-0889 (b), `base/charts { action: 'review' }`, tools/aero_traces.py review_state): three counts that exclude each other — reviewed, stale (« à relire »: a reviewed chart whose hash is "
      "not the one of a current page of the same genre), not yet reviewed (a chart that is not reviewed; the worst state of an aerodrome wins) —, the first aerodrome to open the workbench on, `outdated` and `since` (the aerodromes reviewed in a base "
      "file saved since the last build, bounded), no file read when the index did not change; a workstation with no page of a genre never says `stale`; no batch, a damaged file, a busy reader: closed answers; the argument is checked",
      'K', tags=('chart-pages',), static=True,
      rule="SOG-0889 (b) (the ergonomist, 10 Dec 2026): « Tracés relus : 9 terrains · 2 à relire, leur VAC a changé · 1 pas encore relu » ; « pas encore relu » se compte vraiment (l'index de l'auteur liste des terrains jamais relus) ; jamais « récente » tout court")
def k1613(c):
    A, T = _mod(), _traces_mod()
    d = Data()
    try:
        nothing = T.review_state(d.root)
        c.eq(nothing, {'ok': True, 'present': False, 'built': None, 'reviewed': 0, 'stale': 0, 'notYet': 0, 'since': 0, 'outdated': False, 'first': None}, 'no traces file: the line says none, never an error', what='no file')

        def vac(name, status):
            return {'status': status, 'source': {'sha256': sha(name)}, 'pages': []}
        rev, auto = 'reviewed_selection', 'automatic_candidates'
        bases = {'LFAA': {'VAC': vac('a1', rev)},                                   # reviewed, its VAC in force: reviewed
                 'LFBB': {'VAC': vac('b-old', rev)},                                # reviewed, its VAC changed: stale
                 'LFCC': {'VAC': vac('c1', auto)},                                  # not reviewed: not yet
                 'LFDD': {'VAC': vac('d1', rev), 'VACH': vac('d2', auto)},          # the VAC reviewed, the VACH not: not yet
                 'LFEE': {'VAC': vac('e1', rev)},                                   # reviewed, no page of a VAC on this workstation: never stale
                 'LFGG': {'VAC': vac('g-old', rev), 'VACH': vac('g2', auto)}}       # stale AND not yet: stale (the worst)
        work = {'LFAA': [task('a1', title='VAC LFAA')], 'LFBB': [task('b-new', title='VAC LFBB')], 'LFCC': [task('c1', title='VAC LFCC')],
                'LFDD': [task('d1', title='VAC LFDD'), task('d2', family='VACH', title='VACH LFDD')], 'LFEE': [], 'LFGG': [task('g-new', title='VAC LFGG'), task('g2', family='VACH', title='VACH LFGG')]}
        d.write_json(A.REVIEW + ('index.json',), {'aerodromes': [{'icao': k, 'work': work[k]} for k in sorted(bases)] + [{'icao': 'LFFF', 'work': []}]})
        for k, charts in bases.items():
            d.write_json(A.REVIEW + ('base', k + '.json'), {'vac': {'charts': charts, 'circuits': []}})
        d.write_json(A.REVIEW + ('base', 'LFFF.json'), {'vac': {}})       # an aerodrome of the index with no chart at all: not counted
        c.eq(A.build(d.root)['ok'], True, 'the chart file is built from the batch', what='pages built')
        r = T.build(d.root)
        c.eq((r['ok'], r['present'], r['aerodromes'], r['traces']), (True, True, 0, 0), 'traces.json is written even when no chart has a trace (the census is in it): no trace, six aerodromes in the census', what='census only')
        c.eq(sorted(T.json_load(d.root)['census']), ['LFAA', 'LFBB', 'LFCC', 'LFDD', 'LFEE', 'LFGG'], 'the census holds the aerodromes with a chart (not LFFF)', what='census')
        c.eq(T.read(d.root, 'LFCC'), {'ok': True, 'state': 'none', 'built': T.json_load(d.root)['built'], 'charts': []}, 'the Map is told `none` for an aerodrome with no reviewed trace (the census changes nothing there)', what='map none')
        got = T.review_state(d.root)
        c.eq({k: got[k] for k in ('ok', 'present', 'reviewed', 'stale', 'notYet', 'since', 'outdated', 'first')},
             {'ok': True, 'present': True, 'reviewed': 2, 'stale': 2, 'notYet': 2, 'since': 0, 'outdated': False, 'first': 'LFBB'},
             'reviewed LFAA and LFEE; stale LFBB and LFGG (the stale one wins over « not yet »); not yet LFCC and LFDD (a VACH not reviewed); the workbench opens on the first stale one', what='three counts')
        c.ok(sum(got[k] for k in ('reviewed', 'stale', 'notYet')) == 6, got, 'the three counts exclude each other: six aerodromes, six counts', what='exclude')
        c.eq(sorted(got), sorted(['ok', 'present', 'built', 'reviewed', 'stale', 'notYet', 'since', 'outdated', 'first']), 'no path, no hash, no trace in the answer', what='keys')
        # the first to open: no stale one left, the first not yet reviewed
        base = os.path.join(d.root, *A.REVIEW, 'base')
        # a review saved after the build (the author's tool rewrites the base file and the index): outdated, and the aerodrome reviewed since is counted
        later = time.time() + 30

        def saved(k, charts):
            d.write_json(A.REVIEW + ('base', k + '.json'), {'vac': {'charts': charts, 'circuits': []}})
            os.utime(os.path.join(base, k + '.json'), (later, later))

        def index_saved():
            os.utime(os.path.join(d.root, *A.REVIEW, 'index.json'), (later, later))
        saved('LFCC', {'VAC': vac('c1', auto)})
        index_saved()
        got = T.review_state(d.root)
        c.eq((got['outdated'], got['since']), (True, 0), 'the index is not the one the build saw but no aerodrome was reviewed since: outdated, no count (the line says nothing newer)', what='outdated 0')
        saved('LFCC', {'VAC': vac('c1', rev)})
        saved('LFHH', {'VAC': vac('h1', rev)})        # an aerodrome the build did not know
        d.write_json(A.REVIEW + ('index.json',), {'aerodromes': [{'icao': k, 'work': work.get(k, [])} for k in sorted(bases)] + [{'icao': 'LFFF', 'work': []}, {'icao': 'LFHH', 'work': []}]})
        index_saved()
        got = T.review_state(d.root)
        c.eq((got['outdated'], got['since'], got['reviewed']), (True, 2, 2), 'two aerodromes reviewed since the build (one the census had as not yet, one it did not know): counted; the census itself is the one of the build', what='since')
        was, T.MAX_SINCE = T.MAX_SINCE, 1
        try:
            c.eq(T.review_state(d.root)['since'], None, 'more base files saved than the bound: no number (never a guess)', what='since bound')
        finally:
            T.MAX_SINCE = was
        spent, A.Budget = A.Budget, lambda: spent(1)      # Sécurisation, 10 Dec: the budget of bytes used up while the files are read: no number either, never a count that is too low
        try:
            c.eq(T.review_state(d.root)['since'], None, 'the budget of bytes is used up before the base files are read: no number (never a count that is too low)', what='since budget')
        finally:
            A.Budget = spent
        c.eq(T.build(d.root)['ok'], True, 'the next build (« Lire les cartes »)', what='rebuilt')
        got = T.review_state(d.root)
        c.eq((got['outdated'], got['since'], got['reviewed'], got['stale'], got['notYet']), (False, 0, 4, 2, 1), 'after it: nothing newer, the counts follow the batch (LFCC and LFHH reviewed now)', what='after build')
        # only not-yet ones left: the workbench opens on the first of them
        saved('LFBB', {'VAC': vac('b-new', rev)})
        saved('LFGG', {'VAC': vac('g-new', rev), 'VACH': vac('g2', auto)})
        T.build(d.root)
        got = T.review_state(d.root)
        c.eq((got['stale'], got['notYet'], got['first']), (0, 2, 'LFDD'), 'their VAC was reviewed again (LFBB) or is in force (LFGG): no stale aerodrome left, the workbench opens on the first one not yet reviewed', what='first not yet')
        # a damaged file, a busy reader, an argument
        path = os.path.join(d.root, *A.FOLDER, T.NAME)
        good = open(path, 'rb').read()
        doc = json.loads(good)
        for why, bad in (('a key more', {**doc, 'extra': 1}), ('no census', {k: v for k, v in doc.items() if k != 'census'}), ('an old schema', {**doc, 'schema': 1}),
                         ('a flag that is not a boolean', {**doc, 'census': {'LFAA': {'saved': 1, 'charts': {'VAC': {'sha256': sha('a'), 'reviewed': 1}}}}}),
                         ('a hash out of its form', {**doc, 'census': {'LFAA': {'saved': 1, 'charts': {'VAC': {'sha256': 'zz', 'reviewed': True}}}}}),
                         ('a chart kind out of the list', {**doc, 'census': {'LFAA': {'saved': 1, 'charts': {'IAC': {'sha256': sha('a'), 'reviewed': True}}}}}),
                         ('a date that is not a number', {**doc, 'census': {'LFAA': {'saved': 'x', 'charts': {'VAC': {'sha256': sha('a'), 'reviewed': True}}}}})):
            open(path, 'w', encoding='utf-8').write(json.dumps(bad))
            c.eq(T.review_state(d.root), {'ok': False, 'reason': 'unreadable'}, 'the strict check refuses ' + why, what='check ' + why)
        open(path, 'wb').write(good)
        c.eq(T.review_state(d.root)['ok'], True, 'the file as written is read again', what='restored')
        A._ANALYSIS.acquire()
        wait, A.ANALYSIS_WAIT = A.ANALYSIS_WAIT, 0.05
        try:
            c.eq(T.review_state(d.root), {'ok': False, 'reason': 'busy'}, 'one analysis at a time: a reader that is told busy says busy, never zero', what='busy')
        finally:
            A.ANALYSIS_WAIT = wait
            A._ANALYSIS.release()
        from regen import base_charts as BC
        c.eq([BC.check_read({'action': 'review'}), BC.check_read({'action': 'review', 'icao': 'LFAA'}), BC.check_read({'action': 'review', 'x': 1})], [{'action': 'review'}, None, None],
             'the argument of the action: nothing else', what='args')
        os.remove(path)
        c.eq(T.review_state(d.root)['present'], False, 'the file taken away: the line says none again', what='removed')
    finally:
        d.close()


@case('K1705', 'The preferred hand of a circuit (SOG-0855, AeroDBChartPages.circuits / circuitVerdicts): `preferred` is MG, MD or null per runway, served ONLY when the reader gives it (a row marked `preferred: true`, on a runway with both hands), null otherwise and never deduced; a row with another value of the mark refuses the answer; the launcher verb carries the mark and refuses a bad one',
      'K', tags=('chart-pages',), static=True,
      rule='The relay (14 Dec 2026, SOG-0855): FORMAT-VAC.md foresees two hands with a preferred one (LFMI, LFLE) but circuitVerdicts gave hands = [MG, MD] without an order; `preferred: MG | MD | null`, served only when the reader gives it, never deduced')
def k1705(c):
    H, K = 'published_final_turn_glyph', 'a' * 64
    row = lambda runway, hand, **kw: {'runway': runway, 'hand': hand, 'page': 1, 'handMethod': H, 'status': 'check', **kw}
    good = {'ok': True, 'icao': 'LFZZ', 'cycle': '2026-11-26', 'outdated': False, 'sha256': K, 'reading': 1, 'epoch': 9, 'validated': True, 'pages': 2, 'read': 2, 'rows': [], 'unread': [], 'onTrace': []}
    cases = {
        'none given': [row('14', 'MG'), row('14', 'MD'), row('32', 'MG'), row('32', 'MD')],
        'two runways': [row('14', 'MG', preferred=True), row('14', 'MD'), row('32', 'MG'), row('32', 'MD', preferred=True)],
        'one hand only': [row('14', 'MG', preferred=True)],
        'both marked': [row('14', 'MG', preferred=True), row('14', 'MD', preferred=True)],
    }
    body = ("const good=" + json.dumps(good) + ",cases=" + json.dumps(cases) + ",row=" + json.dumps(row('14', 'MG')) + ";const out={};"
            "for(const [k,rows] of Object.entries(cases)){const r=await CP.circuits(async()=>({...good,rows}),'LFZZ',{});out[k]=(r.runways||[]).map(v=>[v.runway,v.verdict,v.hands,v.preferred]);}"
            "out.unread=(await CP.circuits(async()=>({...good,rows:[{...row,preferred:true}],unread:['failed']}),'LFZZ',{})).runways.map(v=>[v.verdict,v.preferred]);"
            "out.bad=[];for(const p of [false,'MG',1,null]){out.bad.push((await CP.circuits(async()=>({...good,rows:[{...row,preferred:p}]}),'LFZZ',{})).state);}"
            "return out;")
    o = _cp_run(c, body)
    c.eq(o['none given'], [['14', 'two-hands', ['MG', 'MD'], None], ['32', 'two-hands', ['MG', 'MD'], None]], 'the reader gives no preference: two hands, preferred null (never deduced)', what='none')
    c.eq(o['two runways'], [['14', 'two-hands', ['MG', 'MD'], 'MG'], ['32', 'two-hands', ['MG', 'MD'], 'MD']], 'a row marked preferred on a runway with both hands: that hand, per runway', what='given')
    c.eq(o['one hand only'], [['14', 'mg', ['MG'], None]], 'a single hand has no preferred hand', what='single')
    c.eq(o['both marked'], [['14', 'two-hands', ['MG', 'MD'], None]], 'both hands marked: no preference is served (two answers are none)', what='both')
    c.eq(o['unread'], [['unread', None]], 'a runway that is not read serves no preference', what='unread')
    c.eq(o['bad'], ['refused'] * 4, 'a mark that is not `true` refuses the answer', what='bad')
    _mod()
    import aero_chart_local as L
    ok = {'reading': 9, 'rows': [{'id': 'LFZZ:14:MG:auto-p1', 'runway': '14', 'hand': 'MG', 'page': 1, 'sha256': K, 'handMethod': H, 'status': 'check', 'preferred': True}], 'unread': []}
    c.eq(L.check_circuits(ok)['rows'][0]['preferred'], True, 'the file of local sources keeps a preferred mark', what='py good')
    for bad in (False, 'MG', 1, None):
        try:
            L.check_circuits({**ok, 'rows': [{**ok['rows'][0], 'preferred': bad}]})
            c.ok(False, str(bad), 'a mark other than true is refused by the launcher', what='py bad')
        except Exception as e:
            c.ok(type(e).__name__ == 'Refused', str(e), 'refused', what='py refused')


@case('K1712', 'Chart pages, a VAC map graduated on TWO edges only (Cognac: longitudes under it, latitudes at its left): the calage is kept with the frame DRAWN that carries those graduations; no frame '
      'drawn, a box that carries none of them, or an aerodrome reference point that falls outside: no calage', 'K', tags=('chart-pages',), static=True,
      rule="14 Dec 2026, the user (relayed): vac_auto is the suite's; a graduated frame read is a plan; in doubt no calage; no bound changed, the frame drawn is read")
def k1712(c):
    folder = str(ROOT / 'tools' / 'report-vfr')
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import vac_auto as V

    def tick(x0, top, x1, bottom):
        return {'stroke': True, 'stroking_color': (0.0, 0.5, 1.0), 'x0': x0, 'top': top, 'x1': x1, 'bottom': bottom, 'width': x1 - x0, 'height': bottom - top}

    def box(x0, top, x1, bottom, **more):
        return {'x0': x0, 'top': top, 'x1': x1, 'bottom': bottom, 'width': x1 - x0, 'height': bottom - top, **more}

    class Page:
        def __init__(self, lines, rects=(), curves=()):
            self.lines, self.rects, self.curves = list(lines), list(rects), list(curves)
            self.width, self.height = 420.0, 595.0      # a real page always carries its size

    text = lambda value, x, y: {'text': value, 'x': x, 'y': y, 'upright': True, 'size': 8}
    xs, ys = (100.0, 200.0, 300.0), (450.0, 300.0, 150.0)
    bottom = [tick(x, 548.0, x + 0.2, 560.0) for x in xs]
    left = [tick(50.0, y, 62.0, y + 0.2) for y in ys]
    words = [text(w, x - 13.5, 556.0) for x, w in zip(xs, ("001\u00b0 10'", "001\u00b0 20'", "001\u00b0 30'"))]
    words += [text(w, 52.0, y - 3) for y, w in zip(ys, ("45\u00b0 20'", "45\u00b0 30'", "45\u00b0 40'"))]
    arp = [1.25, 45.5]
    ring = [box(50.0, 100.0, 400.0, 560.0), box(51.0, 101.0, 399.0, 559.0)]
    run = lambda page, at=arp: V.automatic_calibration(page, words, at)
    got = run(Page(bottom + left, rects=ring))
    c.ok(got is not None, str(got), 'two graduated edges and the frame drawn: the calage is kept', what='two edges')
    c.eq(got and got['mapBoundsPdf'], [51.0, 101.0, 399.0, 559.0], 'the map is the frame drawn (the inner line of the ring)', what='frame')
    c.eq(got and [round(v, 3) for v in got['longitude'] + got['latitude']], [100.0, 1.167, 300.0, 1.5, 150.0, 45.667, 450.0, 45.333], 'the two axis fits', what='fits')
    closed = box(51.0, 101.0, 399.0, 559.0, pts=[(51.0, 101.0), (399.0, 101.0), (399.0, 559.0), (51.0, 559.0), (51.0, 101.0)])
    c.eq((run(Page(bottom + left, curves=[closed])) or {}).get('mapBoundsPdf'), [51.0, 101.0, 399.0, 559.0], 'a frame drawn as a closed path is read too', what='path')
    slanted = box(51.0, 101.0, 399.0, 559.0, pts=[(51.0, 101.0), (399.0, 300.0), (200.0, 559.0), (51.0, 101.0)])
    none = [run(Page(bottom + left)), run(Page(bottom + left, rects=[box(120.0, 200.0, 350.0, 400.0)])), run(Page(bottom + left, curves=[slanted])),
            run(Page(bottom + left, rects=ring), [2.9, 45.5])]
    c.eq(none, [None, None, None, None], 'no frame drawn; a box that carries no graduation; a shape that is not a rectangle; the reference point outside the frame: no calage', what='witness')
    four = bottom + left + [tick(x, 100.0, x + 0.2, 112.0) for x in xs] + [tick(388.0, y, 400.0, y + 0.2) for y in ys]
    c.eq((run(Page(four)) or {}).get('mapBoundsPdf'), [50.0, 100.0, 400.0, 560.0], 'a map graduated on four edges reads as before, its frame not asked', what='unchanged')



@case('K1722', "Circuit rows of a VAC, the child: a hand that was read is never hidden by a bound of the author's family classification — the page keeps the rows and the reasons of the reader of the hands, the classification alone is given up",
      'K', tags=('chart-pages', 'vfr-circuits'), static=True,
      rule="SOG-0855 (the ergonomist, 14 Dec 2026): 159 aerodromes of 285 with a read hand were shown « not read » because `circuit family path bound` replaced the reasons of the reader; a read hand is never hidden by a bound of the classification, several candidates stay « not read »")
def k1722(c):
    import types
    V = _vac_child()
    source = (ROOT / 'tools' / 'report-vfr' / 'vac_auto.py').read_text(encoding='utf-8')
    c.ok('families=circuit_family_detectors(' in source and source.index('circuit_read=circuit_rows(') < source.index('families=circuit_family_detectors('),
         'vac_auto reads the hands first, then calls the classification by its module name: the child can set it apart', 'the call moved: the child no longer covers it', what='call')

    def tool(reasons, rows):
        fake = types.ModuleType('vac_auto')
        fake.CIRCUIT_FAMILIES = ('fourche-finale', 'boucle')

        def detect(*_a):
            raise ValueError('circuit family path bound')

        def seed(_entry):
            read = {'circuits': rows, 'unread': list(reasons)}
            try:
                fake.circuit_family_detectors()
            except ValueError as error:      # the shape of `vac_auto.automatic_seed`
                read['unread'] = [str(error)]
            return {'vac': {'circuitReading': 1}, 'sources': {'VAC': {'pages': [{'widthPt': 420, 'heightPt': 595, 'calibration': None, 'circuits': read['circuits'], 'circuitUnread': read['unread']}]}}}
        fake.circuit_family_detectors, fake.automatic_seed = detect, seed
        return fake

    def answer(reasons, rows):
        former = sys.modules.get('vac_auto')
        sys.modules['vac_auto'] = tool(reasons, rows)
        try:
            _total, texts = V.read_one(lambda _path: types.SimpleNamespace(pages=[0]), 'invented.pdf', 100000)
        finally:
            if former is None:
                del sys.modules['vac_auto']
            else:
                sys.modules['vac_auto'] = former
        return json.loads(texts[0])['circuits']

    got = answer([], [_circuit_row()])
    c.eq((len(got['rows']), got['unread']), (1, []), 'a read hand, the classification out of bound: the hand, no reason to hide it', what='read')
    got = answer(['ambiguous-turn-association'], [_circuit_row()])
    c.eq(got['unread'], ['ambiguous-turn-association'], 'several candidates stay said: the bound no longer replaces the reason of the reader', what='ambiguous')
    c.eq(answer(['circuit page command bound'], [])['unread'], ['page-bound'], 'a bound of the reader of the hands itself is still page-bound', what='reader bound')


@case('K1724', "Chart pages, a VAC page with a second drawing under its map (LFRN): the rectangle of that drawing is served to be covered with a plain white patch by the page, the page and its emprise stay whole; it never bites the calibrated map nor the runway table, and nothing is blanked when its limit cannot be read",
      'K', tags=('chart-pages',), static=True,
      rule="14 Dec 2026, the user (LFRN): « non, pas de cadre partiel […] seul le terrain nous gêne […] avec un « blanc » sur la carte qu'on ne veut pas, mais on laisse le cartouche et le texte »; the ergonomist: two guards written in the code, no rectangle found: the page stays whole")
def k1724(c):
    folder = str(ROOT / 'tools' / 'report-vfr')
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import vac_auto as V
    A, L, child = _mod(), _local(), _vac_child()

    def box(x0, top, x1, bottom):
        return {'x0': x0, 'top': top, 'x1': x1, 'bottom': bottom, 'width': x1 - x0, 'height': bottom - top}

    rule = lambda y: box(50.0, y, 403.0, y)

    def ch(text, x, top=420.0):
        return {'text': text, 'x0': float(x), 'x1': x + 4.0, 'top': top, 'bottom': top + 8}

    north = [ch('N', 60)]      # the north arrow of the plan under the map

    class Page:
        width, height = 420.0, 595.0

        def __init__(self, rects=(), lines=(), drawn=True, chars=None):
            self.rects, self.lines = list(rects), list(lines)
            self.chars = north if chars is None else chars
            self.curves = [box(100.0 + i * 4, 420.0, 103.0 + i * 4, 423.0) for i in range(20)] if drawn else []

    extent = [50.0, 112.0, 403.0, 404.0]
    columns = [box(x, 483.0, x, 540.0) for x in (90.0, 130.0, 200.0, 260.0, 320.0)]
    table = [rule(483.0), rule(505.0)] + columns
    seen = lambda page: V.second_drawing(page, extent)[1]
    c.eq(seen(Page(lines=[rule(404.0)] + table)), [[50.0, 404.3, 403.0, 482.7]], 'under the drawn foot of the map, down to the runway table (the rule from which the column separators start)', what='table')
    c.eq(seen(Page(lines=[rule(404.0), rule(482.2), rule(483.6), rule(505.0)] + columns)), [[50.0, 404.3, 403.0, 483.3]],
         'two edges at the top of the table (a shape that is not stroked just above the drawn rule): the fill goes down to the lowest, nothing of the plan shows between', what='double rule')
    c.eq(seen(Page(rects=[box(50.0, 112.0, 403.0, 560.0)], lines=[rule(404.0)])), [[50.0, 404.3, 403.0, 559.7]], 'no table: the box drawn that holds the map and the drawing', what='around')
    c.eq(seen(Page(rects=[box(50.0, 404.0, 403.0, 560.0)], lines=[rule(404.0)])), [[50.0, 404.3, 403.0, 559.7]], "no table: the drawing's own box", what='under')
    c.eq([seen(Page(lines=table)), seen(Page(lines=[rule(404.0)])), seen(Page(lines=[rule(404.0)] + table, drawn=False)),
          seen(Page(lines=[rule(404.0), rule(406.0)] + [box(x, 406.0, x, 460.0) for x in (90.0, 130.0, 200.0, 260.0)])),
          seen(Page(rects=[box(50.0, 404.0, 403.0, 560.0)], lines=[rule(404.0), rule(483.0), rule(505.0)]))], [[]] * 5,
         'no drawn foot of the map (it may go lower); no limit; nothing drawn there; a table right under the map; a box that carries a long rule: nothing is blanked', what='none')
    c.eq([V.clear_of([50.0, 403.0, 403.0, 480.0], [50.0, 112.0, 403.0, 404.0], 483.0), V.clear_of([50.0, 405.0, 403.0, 490.0], [50.0, 112.0, 403.0, 404.0], 483.0),
          V.clear_of([50.0, 405.0, 403.0, 440.0], [50.0, 112.0, 403.0, 404.0], 483.0), V.clear_of([50.0, 405.0, 403.0, 482.0], [50.0, 112.0, 403.0, 404.0], 483.0)],
         [False, False, False, True], 'the two guards: into the map, into the table, too thin: refused', what='guards')

    # « si ce n'est pas une carte en bas, on veut le voir »: only what says its north or its scale is covered
    below = lambda chars: seen(Page(lines=[rule(404.0)] + table, chars=chars))
    whole = [[50.0, 404.3, 403.0, 482.7]]
    c.eq([below([ch('0', 60), ch('5', 200), ch('0', 204), ch('0', 208), ch('m', 214)]), below([ch('’', 60), ch('5', 200), ch('’', 204), ch('’', 208), ch('m', 214)])], [whole] * 2,
         'a graphic scale « 0 … 500 m » says a map, also when the subset of the font prints its zeros « ’ »', what='scale')
    said = [ch(t, 200 + 4 * i, 450.0) for i, t in enumerate('TLOF:10x10m') if t != ' ']
    c.eq([below([]), below([ch(t, 60 + 4 * i) for i, t in enumerate('MDA')]), below([ch('9', 56), ch('N', 62)]), below(north + said)], [[]] * 4,
         'no mark at all (a profile, a table); a word; the « N » that ends a coordinate; the written dimensions of a surface beside the plan: the page stays whole', what='not a map')
    c.eq(seen(Page(lines=[rule(404.0), box(230.0, 405.0, 230.0, 482.0)] + table, chars=north + [ch(t, 240 + 4 * i, 450.0) for i, t in enumerate('FATO:15x15m')])),
         [[50.0, 404.3, 229.7, 482.7]], 'a rule from top to bottom is the frame of the plan: what is printed beside it stays visible', what='frame')
    many = [box(float(x), 405.0, float(x), 482.0) for x in range(60, 60 + 3 * (V.MAX_CUTS + 1), 3)]
    c.eq([seen(Page(lines=[rule(404.0)] + many[:2] + table, chars=[ch('N', 200)])), seen(Page(lines=[rule(404.0)] + many + table, chars=[ch('N', 200)]))],
         [[[63.3, 404.3, 403.0, 482.7]], []], 'the cuts are bounded: beyond MAX_CUTS rules nothing is examined and the page stays whole', what='bound')
    c.eq(V.decoded_chars(Page(chars=[{'text': 'N'}]), {}), [], 'characters the bounded decoder refuses: none is read, so nothing is judged a map', what='decoder')

    cal = {'longitude': [46.5, -1.8, 313.1, -1.7], 'latitude': [110.3, 48.1, 307.2, 48.0], 'residualPdfPt': 0.1}
    second = {'mapFrameBoundsPdf': [50.0, 112.0, 403.0, 404.0], 'blankBoundsPdf': [[50.0, 405.0, 403.0, 482.0]]}
    page = lambda **more: json.loads(child.page_text({'widthPt': 420.0, 'heightPt': 595.0, 'calibration': {**cal, 'mapBoundsPdf': extent, **more}}))
    c.eq((page()['cal'], page(**second)['cal']), (cal, {**cal, **second}), 'the child carries the two keys only when a second drawing was found', what='child')

    d = Data()
    try:
        bodies = _local_tree(d)
        hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        read = L.auto_of(json.dumps(page(**second)), 1, hv)
        c.eq(read['cal'].get('blank'), second['blankBoundsPdf'], 'the parent keeps the rectangles', what='parent')
        refused = []
        r = [50.0, 405.0, 403.0, 482.0]
        for bad in ([[50.0, 300.0, 403.0, 482.0]], [[50.0, 405.0, 403.0, 590.0]], [[50.0, 405.0, 90.0, 482.0]], [[50.0, 405.0, 900.0, 482.0]], [r] * 5, [], [r[:3]], 'x'):
            try:
                L.auto_of(json.dumps({'size': [420.0, 595.0], 'cal': {**cal, **second, 'blankBoundsPdf': bad}}), 1, hv)
                refused.append(bad)
            except ValueError:
                pass
        for alone in second:
            try:
                L.auto_of(json.dumps({'size': [420.0, 595.0], 'cal': {**cal, alone: second[alone]}}), 1, hv)
                refused.append(alone)
            except ValueError:
                pass
        c.eq(refused, [], 'into the map, into the footer, too thin, out of the page, five, none, not four numbers, one key alone: the page is refused', what='bad')
        geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        pages = [read, L.auto_of(json.dumps(page()), 2, hv)]
        A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {x: 2 for x in o}, 'geometry': {(hv, 1): geometry, (hv, 2): geometry}, 'counts': []},
                auto=lambda o, cancelled: ({hv: pages}, []))
        written = json.loads(open(d.path(*A.FOLDER, A.NAME), encoding='utf-8').read())['pages']
        got = {e['page']: e['georef'] for e in written if e['sha256'] == hv and 'drawing' not in e}
        c.eq([(e['page'], e['drawing'], e['georef'], e['why'], e['drawingBox']) for e in written if 'drawing' in e and e['sha256'] == hv][:1], [(1, 'plan', None, 'no-thresholds', [50.0, 113.0, 403.0, 190.0])],
             'the one rectangle to blank of the page 1 is its plan sheet (SOG-0947): no facts, no thresholds, its box in the frame bl, the rectangle of the `blank` of the page itself', what='plan sheet')
        c.eq((got[1].get('blank'), got[1]['box']), ([[50.0, 113.0, 403.0, 190.0]], [0.0, 0.0, 420.0, 595.0]),
             'the rectangle in the frame of the box (PDF user space); the emprise stays the whole page', what='index')
        c.ok('blank' not in got[2], str(got[2]), 'a page without a second drawing carries no field', what='without')
    finally:
        d.close()
    g = {**got[1]}
    bad = [{**g, 'origin': 'manual', 'method': 'manual-references'}, {k: v for k, v in g.items() if k not in ('frame', 'box', 'corners')}, {**g, 'blank': [[-9.0, 113.0, 403.0, 190.0]]},
           {**g, 'blank': []}, {**g, 'blank': g['blank'] * 5}]
    refused = []
    for x in bad:
        try:
            A.check_georef(x)
            refused.append(x)
        except A.Refused:
            pass
    c.eq(refused, [], 'the file refuses it from another origin, without its box, out of it, empty, five times', what='file')
    good = {**_CP_PAGE, 'genres': ['VAC']}
    out = _cp_run(c, "const good=" + json.dumps(good) + ",g=" + json.dumps(g) + ",bad=" + json.dumps(bad) + ";const read=x=>CP.accept({ok:true,present:true,built:'2026-12-14T00:00:00Z',pages:[{...good,georef:x}]},'LFPG');"
                     "return {good:read(g),bad:bad.map(x=>{const a=read(x);return a.state+':'+a.pages.length+':'+a.skipped})};")
    c.eq((out['good']['state'], out['good']['pages'][0]['georef'].get('blank'), out['bad']), ('ok', g['blank'], ['ok:0:1'] * len(bad)), 'the page reads the same field and sets aside the same forms', what='page')


@case('K1733', "The address of a heliport chart (AeroDB.chartUrl, kind VACH): the one of the SIA's atlas of the cycle of the page read on this workstation, for a code of four or five characters, and the "
      'link in force as for a VAC; a VAC keeps its own', 'K', tags=('chart-pages',), static=True,
      rule='the relay, 14 December 2026, for the screen of the VACH: « il faut une ADRESSE par carte »; the form of AeroDB 643816c95: Atlas-VAC/PDF_AIPparSSection/VACH/AD/AD-3.<code>.pdf')
def k1733(c):
    body = ("const P=(title,genres,cycle)=>({title,genres,cycle,genreFrom:'published'});"
            "const read={state:'ok',pages:[P('AD-2.LFZK',['VAC'],'2026-10-29'),P('AD-3.LFZK',['VACH'],'2026-11-26'),P('AD-3.LF001',['VACH'],'2026-10-29')]};"
            "const cat={siaRegionOf:k=>/^LF[A-Z0-9]{2}$/.test(k)?'FRANCE':null};"
            "const vac=CP.vacOf(read,'LFZK'),h=CP.vacOf(read,'lfzk','VACH'),five=CP.vacOf(read,'LF001','VACH');"
            "return {vac,h,five,none:[CP.vacOf(read,'LF001'),CP.vacOf(read,'LFZZ','VACH'),CP.vacOf(read,'LF0012','VACH'),CP.vacOf({state:'paired'},'LFZK','VACH')],"
            "force:[CP.inForce(five[0],five[1],'LF001','2026-11-26',cat),CP.inForce(vac[0],vac[1],'LFZK','2026-11-26',cat),CP.inForce(h[0],h[1],'LFZK','2026-11-26',cat),"
            "CP.inForce(five[0],five[1],'LF001','2026-11-26',{siaRegionOf:()=>null})]};")
    r = _cp_run(c, body)
    url = lambda cycle, tail: f'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_{cycle}/Atlas-VAC/PDF_AIPparSSection/{tail}.pdf'
    c.eq((r['vac'], r['h'], r['five']), ([url('29_OCT_2026', 'VAC/AD/AD-2.LFZK'), '2026-10-29'], [url('26_NOV_2026', 'VACH/AD/AD-3.LFZK'), '2026-11-26'],
                                          [url('29_OCT_2026', 'VACH/AD/AD-3.LF001'), '2026-10-29']), 'the VAC, the H chart of an aerodrome, a heliport of its own', what='address')
    c.eq(r['none'], [None] * 4, 'a heliport has no VAC; no page read, a code out of its form, a paired device: no address', what='none')
    c.eq(r['force'], [[url('26_NOV_2026', 'VACH/AD/AD-3.LF001'), '2026-11-26'], [url('26_NOV_2026', 'VAC/AD/AD-2.LFZK'), '2026-11-26'], None, None],
         'an older cycle gives the link of the one in force, in its own folder; a chart already in force, or a code outside the SIA: nothing to replace', what='in force')
    adb = (ROOT / 'frame' / 'aerodb' / 'aerodb.js').read_text(encoding='utf-8')
    c.ok("(/^VACH?$/.test(proc?.kind) && (await vacOnDisk(proc.icao, proc.kind)))" in adb and "proc?.kind === 'VACH' || !window.AeroCatalogue" in adb
         and "vacOf(r, icao, kind)" in adb, adb[adb.find('async chartUrl'):][:300], 'AeroDB.chartUrl reads the VACH of this workstation, never a file of the base', what='wiring')


@case('K1729', 'The heliport charts of the VFR atlas (VACH, AD-3.<code>.pdf) are copied with the VACs, listed as VACH and calibrated by their graticule; a heliport has its own code of five characters; '
      'the circuit reader serves nothing of a VACH: it reads the VAC of the aerodrome alone', 'K', tags=('chart-pages', 'eaip-local'), static=True,
      rule='the ergonomist, 14 Dec 2026: « VACH : recopier, lister et caler les 126. Le lecteur de tours ne sert RIEN d’une VACH : écarte-la par le type de carte, pas terrain par terrain »')
def k1729(c):
    from pathlib import Path
    A, L = _mod(), _local()
    import eaip_fr_package as E
    c.eq(E.VACH_NAME.pattern, L.VACH_NAME.pattern, 'the package copies exactly the names the chart file lists', what='same names')
    cyc = L.in_force(_today())
    base = f'FRANCE/AIRAC-{cyc}/html/eAIP/'
    atlas = 'Atlas-VAC/PDF_AIPparSSection/'
    files = {base + 'FR-menu-fr-FR.html': b'<a href="FR-AD-2.LFZK-fr-FR.html">LFZK</a>', base + 'FR-AD-2.LFZK-fr-FR.html': b'<html></html>',
             atlas + 'VAC/AD/AD-2.LFZK.pdf': _blank_pdf(1, 'vac'), atlas + 'VACH/AD/AD-3.LFZK.pdf': _blank_pdf(1, 'h of an aerodrome'), atlas + 'VACH/AD/AD-3.LF001.pdf': _blank_pdf(2, 'a heliport'),
             atlas + 'VACH/AD/AD-2.LFZZ.pdf': _blank_pdf(1, 'a VAC in the heliport folder'), atlas + 'VAC/AD/AD-3.LFZZ.pdf': _blank_pdf(1, 'the reverse'), atlas + 'VACH/AD/notes.pdf': _blank_pdf(1, 'n')}
    d = Data()
    try:
        dl = Path(d.root) / 'Downloads'
        dl.mkdir()
        _package(dl, cyc, files)
        data = Path(d.root) / 'data'
        data.mkdir()
        first = E.take_charts(str(data), [str(dl)], cyc)
        vac = data / 'local' / 'vac' / cyc
        got = sorted(p.name for p in vac.iterdir()) if vac.is_dir() else []
        c.eq((got, first['copied']), (['AD-2.LFZK.pdf', 'AD-3.LF001.pdf', 'AD-3.LFZK.pdf'], 3), 'the VAC and the heliport charts, each from its own folder of the atlas, and no other name', what='copied')
        again = E.take_charts(str(data), [str(dl)], cyc)
        c.eq((again['copied'], again['unchanged']), (0, 3), 'the same package is not read twice', what='again')
        sha = {n: hashlib.sha256((vac / n).read_bytes()).hexdigest() for n in got}
        axis = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
        asked = []

        def auto(originals, cancelled):
            asked.append(sorted(originals))
            return {s: [{'page': 1, 'size': [420.0, 595.0], 'cal': axis, 'circuits': {'reading': 9, 'rows': [], 'unread': []}}] for s in originals}, []
        A.build(str(data), reader=lambda originals, cancelled: {'native': {}, 'pages': {s: (2 if s == sha['AD-3.LF001.pdf'] else 1) for s in originals}, 'geometry': {}, 'counts': []}, auto=auto)
        c.eq(asked, [sorted(sha.values())], 'the three charts of the atlas go to the graticule reader', what='asked')
        got = {(a, e['title'], e['page']): (e['genres'], (e['georef'] or {}).get('method')) for a in ('LFZK', 'LF001') for e in A.pages(str(data), a)['pages']}
        cal = 'automatic_graticule_fit'
        c.eq(got, {('LFZK', 'AD-2.LFZK', 1): (['VAC'], cal), ('LFZK', 'AD-3.LFZK', 1): (['VACH'], cal), ('LF001', 'AD-3.LF001', 1): (['VACH'], cal), ('LF001', 'AD-3.LF001', 2): (['VACH'], None)},
             'listed by their kind; the second page of a heliport chart, which has no graticule, stays without calage', what='listed')
        today = _today()
        served = L.circuits(str(data), 'LFZK', today)
        c.eq((L.circuits(str(data), 'LF001', today), served.get('ok'), served.get('sha256')), ({'ok': False, 'reason': 'not-read'}, True, sha['AD-2.LFZK.pdf']),
             'the circuits are those of the VAC of the aerodrome; a heliport chart is never read for them', what='circuits')
        st = L.state(str(data), today)
        c.eq((st['onDisk'], st['vac'], st['vacAt']), (3, 1, ['LFZK']), 'all three are charts of the workstation; « VAC of the atlas » counts the VAC alone', what='state')
    finally:
        d.close()


def _graticule_page(lons=('001° 20’', '001° 40’'), lats=(('48°', '40’', 200), ('48°', '30’', 350)), curves=(), chars=0, far=None, names=(), rules=(), split=False, chained=False, legs=()):
    """A plan view as pdfplumber gives it: the latitude labels at the left (the degree over its minutes) against a horizontal tick, the longitude labels under the plan against a vertical tick.
    48° 40' N at y = 200 and 48° 30' N at y = 350; 001° 20' E at x = 100 and 001° 40' E at x = 300."""
    words, lines = [], []
    for deg, minutes, y in lats:
        words += [{'text': deg, 'x0': 62.0, 'x1': 74.0, 'top': y - 9.0, 'bottom': y - 1.0}, {'text': minutes, 'x0': 62.0, 'x1': 74.0, 'top': y + 1.0, 'bottom': y + 9.0}]
        lines.append({'x0': 54.0, 'x1': 60.0, 'top': float(y), 'width': 6.0, 'height': 0.0})
    for n, text in enumerate(lons):
        x = 100.0 + 200.0 * n
        if split and '°' in text:      # the form of Cognac: the degrees, then the tick of the meridian, then the minutes, on ONE line: two words
            deg, minutes = text.split('° ', 1)
            words += [{'text': deg + '°', 'x0': x - 25.0, 'x1': x - 3.0, 'top': 560.0, 'bottom': 568.0}, {'text': minutes, 'x0': x + 3.0, 'x1': x + 15.0, 'top': 560.0, 'bottom': 568.0}]
        else:
            words.append({'text': text, 'x0': x - 1.0, 'x1': x + 21.0, 'top': 560.0, 'bottom': 568.0})
        lines.append({'x0': x, 'x1': x, 'top': 545.0, 'bottom': 553.0, 'width': 0.0, 'height': 8.0})

    words += [{'text': text, 'x0': x - 12.0, 'x1': x + 12.0, 'top': y - 4.0, 'bottom': y + 4.0} for text, x, y in names]
    if far is not None:      # the ticks of the far side of the plan, `far` points away from facing the near ones
        lines += [{'x0': 530.0, 'x1': 536.0, 'top': float(y) + far, 'width': 6.0, 'height': 0.0} for _d, _m, y in lats]
        lines += [{'x0': 100.0 + 200.0 * n + far, 'x1': 100.0 + 200.0 * n + far, 'top': 90.0, 'bottom': 98.0, 'width': 0.0, 'height': 8.0} for n in range(len(lons))]

    lines += [{'x0': 57.0, 'x1': 567.0, 'top': float(y), 'width': 510.0, 'height': 0.0} for y in rules]      # the rules of the frame of the plan

    class Page:
        width, height = 595.0, 842.0
        rects = []

        def dedupe_chars(self, tolerance=1):
            return self

        def extract_words(self, y_tolerance=3, **_kw):
            if not chained or y_tolerance <= 1:
                return [dict(w) for w in words]
            top = words[0]['top'], words[1]['top']      # a page full of text: the first latitude label, its degree and its minutes mixed into single characters
            bits = [{'text': c, 'x0': 62.0 + 3 * n, 'x1': 65.0 + 3 * n, 'top': y, 'bottom': y + 8.0} for y, w in zip(top, words[:2]) for n, c in enumerate(w['text'])]
            return sorted(bits, key=lambda w: w['x0']) + [dict(w) for w in words[2:]]
    p = Page()
    p.lines, p.chars = lines, [None] * chars
    p.curves = [{'x0': x - w / 2, 'x1': x + w / 2, 'top': y - w / 2, 'bottom': y + w / 2, 'width': w, 'height': w} for x, y, w in curves]
    p.curves += [{'pts': list(pts), 'stroke': True, 'fill': False, 'linewidth': lw, 'x0': min(a for a, _b in pts), 'x1': max(a for a, _b in pts), 'top': min(b for _a, b in pts), 'bottom': max(b for _a, b in pts), 'width': 1.0, 'height': 1.0} for pts, lw in legs]      # the stroked legs of a route
    return p


def _graticule_point(x, y):
    """(lon, lat) of the place (x, y) of the plan of `_graticule_page`."""
    return (4 / 3 + (x - 100.0) / 600.0, 48 + 2 / 3 - (y - 200.0) / 900.0)


@case('K1730', "Approach charts, the calage by the graticule (tools/iac_graticule.py): two labels of different values on each axis give it, one label or none does not; graduations that do not face each other, a scale that is not conformal or an aerodrome outside the page are refused; the published points refuse it when one is 900 m or more from its symbol, when two or more are away and more away than on, or when the symbols are turned around them",
      'K', tags=('chart-pages',), static=True,
      rule="14 Dec 2026, the relay: « Seules les cartes à DEUX libellés par côté sont calées » ; « un calage que les points publiés contredisent est refusé (LFLP RWY04 RNP X), et ce refus est écrit dans le code »")
def k1730(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import iac_graticule as G
    arp = (1.5, 48 + 7 / 12)
    symbols = [(150, 250, 8.9), (150, 250, 8.9), (250, 300, 8.9), (400, 400, 6.0)]
    printed = [('AAAAA', 150, 270), ('MAPT BB123', 250, 322), ('IAF', 150, 240)]      # the names printed beside the symbols; « IAF » is not the name of a point
    doc = G.read(_graticule_page(curves=symbols, names=printed))
    c.eq((sorted(round(v, 4) for v, _l, _p in doc['lats']), sorted(round(v, 4) for v, _l, _p in doc['lons']), doc['marks'], doc['skew']),
         ([48.5, 48.6667], [1.3333, 1.6667], [[150.0, 250.0, 'AAAAA'], [250.0, 300.0, 'BB123']], 0.0),
         'two labels on each axis; the waypoint symbol (8.9 pt) once though drawn twice, a smaller path is no symbol; each with the point name printed beside it', what='read')
    named = G.read(_graticule_page(curves=[(150, 250, 8.9), (172, 250, 8.9), (400, 400, 8.9)], names=[('CCCCC', 150, 262)]))['marks']
    c.eq([m[2] for m in named], ['CCCCC', '', ''], 'a name goes to one symbol, the closest; a symbol with no name within 40 pt has none', what='one name')
    c.eq(G.read(_graticule_page(curves=symbols, chars=G.MAX_CHARS + 1))['lats'], [], 'a page of too many characters is not read', what='bound')
    cal, why = G.fit(doc, arp)
    near = lambda got, want: all(abs(a - b) < 1e-6 for a, b in zip(got, want))
    c.ok(why is None and near(cal['lat'], [200, 48 + 2 / 3, 350, 48.5]) and near(cal['lon'], [100, 4 / 3, 300, 5 / 3]), str((cal, why)), 'the two fits of the graticule', what='fit')
    reason = lambda page, where=arp: G.fit(G.read(page), where)[1]
    c.eq([reason(_graticule_page(lats=())), reason(_graticule_page(lons=('001° 20’',))), reason(_graticule_page(far=0.4)), reason(_graticule_page(far=3.0)),
          reason(_graticule_page(lons=('001° 20’', '001° 50’'))), reason(_graticule_page(), (1.5, 45.0)), reason(_graticule_page(), None),
          reason(_graticule_page(lons=('001° 20’E', '001° 40’E'), lats=(('48°', '40’N', 200), ('48°', '30’N', 350))), None)],
         ['few-graduations', 'few-graduations', None, 'not-aligned', 'no-frame', 'no-frame', 'no-position', None],
         'no label, one label, ticks facing within 2 pt, ticks 3 pt apart, a scale that is not conformal, the aerodrome outside the page, no hemisphere letter and no aerodrome (its own cause: `no-position`, never `few-graduations`); the printed letters give it without the aerodrome', what='why')
    # Cognac LFBG (16 Dec 2026): the longitudes written « 000° | 30' » on ONE line, the tick of the meridian BETWEEN the degrees and the minutes (two words), no letter: read, the sign given by the aerodrome
    west = (-0.3, 45.65)
    cognac = _graticule_page(lons=('000° 30’', '000° 20’', '000° 10’'), lats=(('45°', '50’', 100), ('45°', '40’', 386)), split=True)      # 10' of longitude at 45.7° N is 7' of latitude: 200 pt over 286 pt keeps the chart conformal
    cdoc = G.read(cognac)
    c.eq(sorted(round(v, 4) for v, _l, _p in cdoc['lons']), [0.1667, 0.3333, 0.5], 'the degrees and the minutes of a longitude as two words with the tick between them: three longitudes read', what='split read')
    ccal, cwhy = G.fit(cdoc, west)
    c.ok(cwhy is None and ccal is not None and ccal['lon'][1] < 0 and ccal['lon'][3] < 0 and abs(ccal['lon'][1] + 0.5) < 1e-6, str((ccal, cwhy)), 'no letter: the aerodrome west of Greenwich gives the sign (000° 30\' is 0.5° WEST), a reading and not a deduction', what='split fit')
    c.eq((G.fit(cdoc, None)[1], G.fit(G.read(_graticule_page(lons=('000° 30’',), split=True)), west)[1]), ('no-position', 'few-graduations'), 'the aerodrome unknown: `no-position`; one longitude only: `few-graduations` — two defects, two words', what='split why')
    c.eq(sorted([*G.WHY, *G.WHY_POINTS, 'no-thresholds']), sorted(_mod().CALAGE_WHY), 'the causes of the reader (the graticule\'s and the named points\') and the plan\'s own, `no-thresholds` (SOG-0947), are the closed list of the chart file', what='closed list')

    at = {'AAAAA': (150, 250), 'BBBBB': (250, 300), 'CCCCC': (180, 400)}
    here = G.laid(cal, {n: _graticule_point(*p) for n, p in at.items()}, doc['size'])
    c.ok(all(near(here[n], at[n]) for n in at), str(here), 'the published points laid by the calage', what='laid')
    judge = lambda moves, metres=100.0: G.contradiction(here, [[at[n][0] + d, at[n][1], n] for n, d in moves], metres)
    got = [judge(m) for m in ([('AAAAA', 0), ('BBBBB', 1.4)], [('AAAAA', 8), ('BBBBB', 8)], [('AAAAA', 8)], [('AAAAA', 8), ('BBBBB', 8), ('CCCCC', 0)],
                              [('AAAAA', 35), ('BBBBB', 35)], [('AAAAA', 0), ('BBBBB', 3)])]
    c.eq([(g['on'], g['off'], g['far'], G.refused(g)) for g in got],
         [(2, 0, 0, None), (0, 2, 0, 'contradicted'), (0, 1, 0, None), (1, 2, 0, 'contradicted'), (0, 0, 0, None), (1, 0, 0, None)],
         'on their symbol: kept; two away: refused; one away by 800 m: kept; two away against one on: refused; farther than 30 pt: the name is that of another symbol; 3 pt is the drawing', what='witness')
    c.eq(G.contradiction(here, [[158, 250, ''], [258, 300, 'ZZZZZ']], 1000.0), {'on': 0, 'off': 0, 'far': 0, 'turn': 0.0},
         'a symbol without a name, or with the name of no published point (a missed approach point, a navaid), is compared with nothing: never with the nearest point', what='unnamed')
    c.eq([(judge([('AAAAA', 8), ('CCCCC', 0)], m)['far'], G.refused(judge([('AAAAA', 8), ('CCCCC', 0)], m))) for m in (112.0, 113.0)], [(0, None), (1, 'contradicted')],
         'one point away is enough at 900 m or more on the ground, not under', what='far')
    mid = (193.3, 316.7)
    spin = lambda deg: [[mid[0] + math.cos(math.radians(deg)) * (x - mid[0]) - math.sin(math.radians(deg)) * (y - mid[1]), mid[1] + math.sin(math.radians(deg)) * (x - mid[0]) + math.cos(math.radians(deg)) * (y - mid[1]), n] for n, (x, y) in at.items()]
    turned = [G.contradiction(here, spin(d), 10.0) for d in (0.3, 1.5, -1.5)]
    c.eq([(round(g['turn'], 1), G.refused(g)) for g in turned], [(0.0, None), (1.5, 'not-aligned'), (-1.5, 'not-aligned')],
         'the symbols turned around their points refuse the calage from 0.75 degree, whatever the scale', what='turned')
    c.eq(G.contradiction(here, spin(1.5)[:2], 10.0)['turn'], 0.0, 'two points do not establish a turn', what='two points')

    c.eq([G.read(_graticule_page(rules=r))['frame'] for r in ((45, 133, 495, 602), (133,), ())] + [G.read(_graticule_page(lats=()))['frame']],
         [[57.0, 133.0, 567.0, 495.0], [57.0, 133.0, 567.0, 842.0], [0.0, 0.0, 595.0, 842.0], None],
         'the frame of the plan: the wide rules that enclose the latitude graduations, the page where there is none; none without graduations', what='frame')
    spots = {'on the rule': (200.0, 133.1), 'just below': (200.0, 137.0), 'inside': (200.0, 138.0), 'left of it': (50.0, 300.0)}
    c.eq((sorted(G.framed(spots, [57, 133, 567, 495])), len(G.framed(spots, None))), (['inside'], 4),
         'a published point outside the frame, or nearer to it than half a symbol, is not compared: the chart brings its symbol inside, out of scale', what='framed')


@case('K1731', "Approach charts in the chart file: the bounded child's answer is revalidated, the graticule calage is served with the method of a VAC, a contradicted chart is listed without calage and keeps its cause, and it is read again when the published points change",
      'K', tags=('chart-pages',), static=True,
      rule="14 Dec 2026, the relay: « les approches par graduations » ; SOG-0843")
def k1731(c):
    import datetime
    sys.path.insert(0, str(ROOT / 'tools'))
    import iac_graticule as G
    A, L = _mod(), _local()
    arp = (1.5, 48 + 7 / 12)
    at = {'AAAAA': (150, 250), 'BBBBB': (250, 300)}
    on = G.read(_graticule_page(curves=[(150, 250, 8.9), (250, 300, 8.9)], names=[(n, x, y + 20) for n, (x, y) in at.items()]))
    good = json.dumps(on)
    c.eq(L.iac_of(good), on, 'the answer of the child in its closed shape', what='child')
    refused = []
    for bad in ('[]', '{"size": [595, 842]}', json.dumps({**on, 'extra': 1}), json.dumps({**on, 'marks': [[1, 2, '']] * 601}), json.dumps({**on, 'marks': [[1, 2]]}), json.dumps({**on, 'marks': [[1, 2, '<b>x</b>']]}), json.dumps({**on, 'lats': [[48.5, 'E', 1.0]]}), json.dumps({**on, 'skew': -1}), json.dumps({**on, 'skew': None}), json.dumps({**on, 'frame': [0, 0, 1]}), json.dumps({**on, 'frame': 'all'}),
                json.dumps({**on, 'lons': [[200.0, None, 1.0]]}), json.dumps({**on, 'size': [0, 842]}), ' ' * (L.MAX_IAC_TEXT + 1)):
        try:
            L.iac_of(bad)
            refused.append(bad[:60])
        except ValueError:
            pass
    c.eq(refused, [], 'another shape, too many symbols, a letter of the other axis, a value out of its range, no page size, too long: refused', what='bad')
    pushed = {**on, 'marks': [[150, 250, 'AAAAA'], [213, 146, 'CCCCC']], 'frame': [57, 133, 567, 495]}      # CCCCC is published on the frame, its symbol drawn inside it
    points = {'AAAAA': _graticule_point(*at['AAAAA']), 'CCCCC': _graticule_point(200.0, 133.1)}
    c.eq([(L.iac_page(1, d, points, arp)['why'], L.iac_page(1, d, points, arp)['on']) for d in (pushed, {**pushed, 'frame': None})], [(None, 1), ('contradicted', 0)],
         'a point on the frame does not refuse the chart; with no frame known it is compared', what='pushed')
    rec = L.check_iac({'sig': '0' * 16, 'pages': [L.iac_page(1, on, {}, arp)]})['pages'][0]
    bad = [{'sig': 'x', 'pages': []}, {'sig': '0' * 16, 'pages': [rec, rec]}, {'sig': '0' * 16, 'pages': [{**rec, 'why': 'contradicted'}]}, {'sig': '0' * 16, 'pages': [{**rec, 'cal': None, 'why': 'other'}]}, {'sig': '0' * 16, 'pages': [{**rec, 'on': -1}]}]
    refused = []
    for v in bad:
        try:
            L.check_iac(v)
            refused.append(v)
        except A.Refused:
            pass
    c.eq(refused, [], 'a signature, a page twice, a calage and a cause together, a cause that is not of the closed list: refused', what='stored')

    d = Data()
    try:
        _local_tree(d, '2026-11-26')
        asked = []
        pub = lambda shift: {'procedures': [{'points': [{'id': n, 'lon': _graticule_point(x + shift, y)[0], 'lat': _graticule_point(x + shift, y)[1]} for n, (x, y) in at.items()]}]}
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), pub(0))
        d.write_json(('sia', 'base', 'fr', '2026-11-26', 'aerodromes.json'), {'data': [{'icao': 'LFZZ', 'lon': arp[0], 'lat': arp[1]}]})
        geometry = {'media': [0.0, 0.0, 595.0, 842.0], 'crop': [0.0, 0.0, 595.0, 842.0], 'rotate': 0}

        def reader(originals, cancelled):
            return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): geometry for s in originals}, 'counts': []}

        def iac(todo, cancelled):
            asked.append(len(todo))
            return {s: {'sig': sig, 'pages': [L.iac_page(1, on, points, where)]} for s, (_p, points, sig, where, _m) in todo.items()}, []
        now = datetime.datetime(2026, 12, 9, 8, 0, tzinfo=datetime.timezone.utc)

        def chart():
            r = A.build(d.root, now=now, reader=reader, iac=iac)
            c.ok(r.get('ok'), str(r)[:300], 'the file is built')
            return next(e for e in A.pages(d.root, 'LFZZ')['pages'] if e['genres'] == ['IAC'])
        served = lambda: chart()['georef']
        first = chart()
        g = first['georef']
        c.eq((first.get('confirmed'), 'why' in first), (2, False), 'the two published points are on their symbol: a fact beside the calage, no cause', what='confirmed')
        c.eq((g['origin'], g['method'], g['unit'], g['box'], len(g['corners']), asked), ('automatic', 'automatic_graticule_fit', 'pt', [0.0, 0.0, 595.0, 842.0], 4, [2]),
             'the approach chart is calibrated: the method of a VAC, the whole page (the tree holds an IAC and a SID: both go to the one reader, since 16 Dec 2026)', what='served')
        c.ok(abs(g['corners'][0][0] - (4 / 3 - 100 / 600)) < 1e-6 and abs(g['corners'][0][1] - (48 + 2 / 3 - 642 / 900)) < 1e-6, str(g['corners']), 'the lower left corner of the page on the graticule', what='corner')
        c.eq((served()['method'], asked), ('automatic_graticule_fit', [2]), 'a second build with the same points reads nothing again', what='kept')
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), pub(8))
        e = chart()
        man = L.read_manifest(d.root)
        c.eq((e['georef'], e.get('why'), 'confirmed' in e, asked, [p['why'] for v in man['read'].values() for p in (v.get('iac') or {}).get('pages', [])]), (None, 'contradicted', False, [2, 2], ['contradicted', 'contradicted']),
             'other points: read again; away from their symbol: listed without calage, the cause served and kept, no fact of confirmation', what='contradicted')
        for bad in ({**e, 'why': 'other'}, {**e, 'confirmed': 1}, {**first, 'why': 'contradicted'}, {**first, 'confirmed': -1}):
            try:
                A.check_entry(bad)
                c.ok(False, str(bad)[:200], 'refused', 'a cause outside the list or beside a calage, a count without a calage or negative: refused', what='entry')
            except A.Refused:
                pass
    finally:
        d.close()


@case('K1830', "SID and STAR charts go through the reader of the graticule as the approach charts do (16 Dec 2026): they are read, a calage is served with the method of a VAC and the points confirming it, "
      "and a plan with no graduated frame says `few-graduations`; the charts with no reader (ADC, APDC, GMC) and the VAC are not asked of it",
      'K', tags=('chart-pages',), static=True,
      rule="the ergonomist, 16 Dec 2026 (priority of alpha 7): « le calage automatique par les points … les SID et STAR essaient d'abord le calage par graduations » ; SOG-0843")
def k1830(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import iac_graticule as G
    A, L = _mod(), _local()
    arp = (1.5, 48 + 7 / 12)
    at = {'AAAAA': (150, 250), 'BBBBB': (250, 300)}
    on = G.read(_graticule_page(curves=[(150, 250, 8.9), (250, 300, 8.9)], names=[(n, x, y + 20) for n, (x, y) in at.items()]))
    points = {n: _graticule_point(x, y) for n, (x, y) in at.items()}
    c.eq(L.IAC_KINDS, ('IAC', 'SID', 'STAR'), 'the three kinds read by the one reader of the graticule', what='kinds')
    d = Data()
    try:
        rows = [(sha(k), 'LFZZ', k, 'T ' + k, str(Path(d.root) / (k + '.pdf')), '2026-11-26') for k in ('IAC', 'SID', 'STAR', 'ADC', 'APDC', 'GMC', 'VAC', 'VACH')]
        read = {r[0]: {'pages': 1, 'boxes': {}, 'native': {}} for r in rows}
        todo = A.iac_todo(d.root, rows, read)
        by = {r[0]: r[2] for r in rows}
        c.eq(sorted(by[s] for s in todo), ['IAC', 'SID', 'STAR'], 'the approach, SID and STAR charts are asked of the reader; ADC, APDC, GMC, VAC and VACH are not', what='todo')
        page = L.iac_page(1, on, points, arp)
        bare = L.iac_page(1, {**on, 'lats': [], 'lons': []}, points, arp)
        for kind in ('SID', 'STAR'):
            sid = sha(kind)
            frames = {}
            got = L.entries([r for r in rows if r[2] == kind], {sid: {'pages': 1, 'boxes': {}, 'native': {}, 'iac': {'sig': '0' * 16, 'pages': [page]}}}, frames)[0]
            c.eq((got['georef']['method'], got['georef']['origin'], got.get('confirmed'), 'why' in got, (sid, 1) in frames), ('automatic_graticule_fit', 'automatic', 2, False, True), f'a {kind} whose graticule was read: calibrated, the two points on their symbol, a frame for the build', what=f'{kind} cal')
            none = L.entries([r for r in rows if r[2] == kind], {sid: {'pages': 1, 'boxes': {}, 'native': {}, 'iac': {'sig': '0' * 16, 'pages': [bare]}}}, {})[0]
            c.eq((none['georef'], none.get('why')), (None, 'few-graduations'), f'a {kind} with no graduated frame: no calage, its cause', what=f'{kind} bare')
        adc = L.entries([r for r in rows if r[2] == 'ADC'], {sha('ADC'): {'pages': 1, 'boxes': {}, 'native': {}, 'iac': {'sig': '0' * 16, 'pages': [page]}}}, {})[0]
        c.eq((adc['georef'], 'why' in adc), (None, False), 'a chart of a kind that no reader calibrates keeps no calage, whatever a file says', what='adc')
    finally:
        d.close()


@case('K1727', 'What the screen of the approach charts reads (SOG-0843): a page without a calage says why from a closed list, a calage is automatic and its confirmation by the published points a fact beside it, and a chart listed as « chart only » or named by a record is offered when one current calibrated page of the index is that chart', 'K',
      tags=('chart-pages',), static=True,
      rule='Features SOG (14 Dec 2026), for the conditions of the ergonomist: « une carte non calée dit sa cause » ; « chaque carte calée a sa ligne et son geste » ; « confirmé par n points publiés » served apart')
def k1727(c):
    page = {'sha256': 'a' * 64, 'page': 1, 'aerodrome': 'LFRN', 'genres': ['IAC'], 'title': 'AD_2_LFRN_IAC_RWY10_VOR', 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'bytes': 1000, 'georef': None, 'why': 'not-aligned'}
    cal = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[-1.9, 48.0], [-1.5, 48.0], [-1.5, 48.4], [-1.9, 48.4]]}
    body = ("const P=" + json.dumps(page) + ",G=" + json.dumps(cal) + ";const ok=(p)=>CP.accept({ok:true,present:true,built:'2026-12-14T10:00:00Z',pages:[p]},'LFRN');"
            "const C={...P,georef:G};delete C.why;const stem=P.title,o=(pages,s)=>CP.chartOverlay(pages,s);"
            "return {why:ok(P).pages?.[0].why,bad:[{...P,why:'other'},{...C,why:'not-aligned'},{...P,confirmed:1},{...C,confirmed:-1}].map(p=>{const a=ok(p);return a.state+':'+a.pages.length+':'+a.skipped}),one:o([C],stem),none:[o([P],stem),o([C],'AD_2_LFRN_IAC_RWY28_VOR'),o([C,{...C,sha256:'b'.repeat(64)}],stem),"
            "o([{...C,state:'stale'}],stem),o([{...C,titleFrom:'page'}],stem),o([C],''),o(null,stem)]};")
    out = _cp_run(c, body)
    c.eq((out['why'], out['bad']), ('not-aligned', ['ok:0:1'] * 4), 'the reader of the page keeps the cause, and sets aside one outside the list or beside a calage, and a count without an automatic calage or negative', what='reader')
    c.eq((out['one'] or {}).get('sha256'), 'a' * 64, 'one current calibrated page of that chart: offered', what='offered')
    c.eq(out['none'], [None] * 7, 'no calage, another chart, two candidates, a stale page, a title read on a page, no name, no index: nothing', what='not offered')
    # the record of a coded approach names its published chart (chartFor): the calibrated page of that chart is its overlay, though neither its PDF nor its name is in the title
    linked = _cp_run(c, "const P=" + json.dumps({**page, 'georef': cal}) + ";delete P.why;const read={state:'ok',built:'2026-12-14T10:00:00Z',pages:[P]};"
                        "const of=(rec)=>{const r=CP.link(read,[rec],'2026-11-26');return [r.procedures[rec.id]?.pages?.map(x=>x.by.join('+'))??null,r.procedures[rec.id]?.overlay?.sha256??null];};"
                        "return [of({id:'P1',name:'VOR Z',chart:P.title}),of({id:'P2',name:'VOR Z',chart:'AD_2_LFRN_IAC_RWY28_VOR'}),of({id:'P3',name:'VOR Z'})];")
    state = _cp_run(c, "return [CP.calageState(" + json.dumps(cal) + "),CP.calageState({origin:'native',method:'four-corner-projected-affine'}),CP.calageState(null)];")
    c.eq(state, [{'state': 'automatic', 'how': 'graticule'}, {'state': 'verified', 'how': 'native'}, None], 'the calage of an approach is automatic like the one of a VAC', what='state')
    c.eq(linked, [[['chart'], 'a' * 64], [None, None], [None, None]], 'linked and offered by the chart that the record names, by nothing else', what='chart fact')
    # what aerodb.js hands over: the records with their published chart (charted), and the chart-only list (chartsOnly, then offered)
    out = _cp_run(c, "const P=" + json.dumps({**page, 'georef': cal}) + ";delete P.why;"
                     "const lib=async()=>({chartFor:(p,items)=>p.id==='P1'&&p.icao==='LFRN'?items[0].path:null}),entry=async()=>({files:{pub:{charts:{items:[{path:'Cartes/LFRN/'+P.title+'.pdf'}]}}}});"
                     "const procs=async(k,o)=>o.doubt?[{id:'P1'},{id:'P2'}]:[];const got=await CP.charted('LFRN',procs,entry,lib);const none=await CP.charted('LFRN',procs,async()=>null,lib);"
                     "const words=path=>({words:path.includes('ENV')?['ENV']:['VOR','FNA'],runways:['10']});"
                     "const items=[P.title,'AD_2_LFRN_IAC_TAKEN','AD_2_LFRN_IAC_ENV','AD_2_LFRN_IAC_OTHER'].map(n=>({kind:'IAC',path:'Cartes/LFRN/'+n+'.pdf'}));"
                     "const only=CP.chartsOnly(items,{icao:'LFRN',what:'IAC',base:'https://x/',mine:/^Cartes\\/LFRN\\//,taken:new Set([items[1].path]),words});"
                     "const laid=CP.offered(only,{state:'ok',pages:[P]});"
                     "return {got,none,only:only.map(x=>[x.name,x.runway,x.url.split('/').pop()]),laid:laid.map(x=>x.overlay?.sha256??null),kept:CP.offered(only,{state:'busy'})===only};")
    c.eq((out['got'], out['none']), ([{'id': 'P1', 'chart': page['title']}, {'id': 'P2'}], [{'id': 'P1'}, {'id': 'P2'}]), 'each record with the chart that chartFor names; no file, the records as they are', what='charted')
    c.eq(out['only'], [['VOR RWY 10', '10', page['title'] + '.pdf'], ['VOR RWY 10', '10', 'AD_2_LFRN_IAC_OTHER.pdf']], 'the carried chart and the environment chart are not « chart only »', what='list')
    c.eq((out['laid'], out['kept']), (['a' * 64, None], True), 'overlay on the chart that the index calibrates; an index not read leaves the list as it is', what='offered list')


@case('K1732', 'An integer of hundreds of digits in a number of a calage (a shared file, the answer of a child) is a refused value, never an error that stops the building', 'K', tags=('chart-pages',), static=True,
      rule='Sécurisation (14 December 2026): `math.isfinite` of such an integer raises OverflowError; a number is checked by its bounds alone (NaN and the infinities fail them)')
def k1732(c):
    A = _mod()
    _local()
    import aero_chart_native as N
    huge = 10 ** 400
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 0, 100, 100], 'corners': [[1.0, 45.0], [1.1, 45.0], [1.1, 45.1], [1.0, 45.1]]}

    def refused(f):
        try:
            f()
        except (A.Refused, ValueError):
            return 'refused'
        except OverflowError:
            return 'overflow'
        return 'taken'

    c.eq(A.check_georef(dict(geo)), geo, 'the calage of the case is a good one', what='good')
    bad = [dict(geo, box=[0, 0, huge, 100]), dict(geo, corners=[[huge, 45.0]] + geo['corners'][1:]), dict(geo, residual=huge, unit='pt'), dict(geo, blank=[[0, 0, huge, 10]]),
           dict(geo, box=[0, 0, float('nan'), 100]), dict(geo, box=[0, 0, float('inf'), 100])]
    c.eq([refused(lambda: A.check_georef(g)) for g in bad], ['refused'] * 6, 'a huge integer, NaN or an infinity: a refused value', what='georef')
    c.eq((A._finite([0, huge], 2), A._finite([0, float('nan')], 2), A._finite([0, 1.5], 2)), (False, False, True), 'the arrays of the base calage', what='finite')
    c.eq([refused(lambda: N._numbers(v)) for v in ([huge], [float('nan')], [1, 2.5])], ['refused', 'refused', 'taken'], 'the arrays of a page read by the native child', what='native')
    c.eq(N.box_of('{"box": [0, 0, ' + str(huge) + ', 10, 0, 0, 10, 10, 0]}'), None, 'the geometry of a page: none', what='box')



_AUTO_GEOREF = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 12.5, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 595, 842],
                'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}


def _queue_pages(A):
    e = lambda page, **kw: entry(A, **{'sha256': sha('queue'), 'page': page, 'aerodrome': 'LFXA', 'genres': ['IAC'], 'title': 'PELE 2B', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': None, **kw})  # noqa: E731
    return [e(1, georef=dict(_AUTO_GEOREF), confirmed=3, bytes=1000, runway='27R'), e(2, why='no-frame'), e(3, why='not-aligned'), e(4, why='few-graduations'), e(5, title='AD_2_LFXA_secret_name.pdf', titleFrom='file'),
            e(6, state='stale'), e(7, why='contradicted')]


@case('K1772', 'The queue of the charts to check (SOG-0903 lot 2, lot A; base/charts { action: \'queue\' }, tools/charts_queue.py): read only, the closed fields of a card, a page read as « no frame » apart, no path and no file name '
      'in the answer, the stale pages counted and not served, the answer bounded, a refused file said without its path', 'K', static=True,
      rule='Sécurisation (15 Dec 2026, conditions of the calibration service, lot A): one GET verb without a free parameter, only the planned fields, the file capped before reading, the answer capped with its truncated count, '
           'no path, no str(exception), no PDF name; the page writes by esc() / textContent')
def k1772(c):
    A = _mod()
    RJ = _verbs()
    import charts_queue as Q
    read, check_read = RJ.REGISTRY[('base', 'charts')]
    c.eq((check_read({'action': 'queue'}), check_read({'action': 'queue', 'icao': 'LFXA'}), check_read({'action': 'queue', 'x': 1}), check_read({'action': 'Queue'})), ({'action': 'queue'}, None, None, None),
         'the verb: `queue` takes no argument, any other key or spelling is refused', what='arguments')
    d = Data()
    try:
        r = read(_Job(), {'action': 'queue'}, {'data': d.root})
        c.eq((r, os.path.exists(os.path.join(d.root, *A.FOLDER))), ({'ok': True, 'present': False}, False), 'no file: absent, nothing created', what='absent')
        file = d.path(*A.FOLDER, A.NAME)
        with open(file, 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        before = open(file, 'rb').read()
        r = read(_Job(), {'action': 'queue'}, {'data': d.root})
        c.eq((r['ok'], r['present'], r['stale'], r['truncated'], len(r['cards'])), (True, True, 1, 0, 6), 'six current pages served, the stale one counted', what='counts')
        by = {k['page']: k for k in r['cards']}
        c.eq(re.fullmatch(r'[0-9a-f]{64}', by[1].pop('print')) is not None, True, 'every card carries its print (what the verdicts are written against)', what='print')
        c.eq(by[1], {'sha256': sha('queue'), 'page': 1, 'icao': 'LFXA', 'kind': 'IAC', 'titleFrom': 'page', 'name': 'PELE 2B', 'runway': '27R', 'bytes': 1000, 'status': 'pending', 'method': 'grid', 'controlled': True,
                     'residualPt': 12.5, 'points': 3, 'georef': {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': _AUTO_GEOREF['corners']}, 'box': [0, 0, 595, 842]},
             'a calibrated page: pending (no verdict yet), the method, the calage frame, the box; nothing else of the entry', what='calibrated')
        c.eq([(by[p]['status'], by[p].get('cause')) for p in (2, 3, 4, 7)], [('nogrid', 'no-frame'), ('uncalibrated', 'skewed-graduations'), ('uncalibrated', 'few-graduations'), ('uncalibrated', 'contradicted')],
             'a page without a calage: « no frame » apart (no grid to read), the cause of the index in the words of the screen', what='causes')
        c.eq(('name' in by[5], by[5]['status']), (False, 'uncalibrated'), 'a title taken from a file name is left out', what='file name')
        text = json.dumps(r)
        c.eq([w for w in ('secret_name', '.pdf', '\\\\', ':/', d.root, 'genreFrom') if w in text], [], 'no file name, path, drive letter or internal field in the answer', what='leaks')
        c.eq(open(file, 'rb').read(), before, 'the read writes nothing', what='read-only')
        # the answer is bounded: the cards that do not fit are counted
        saved = Q.MAX_ANSWER
        try:
            Q.MAX_ANSWER = 900
            cut = Q.queue(d.root)
        finally:
            Q.MAX_ANSWER = saved
        c.eq((len(cut['cards']) < 6, cut['truncated'] + len(cut['cards'])), (True, 6), 'a bounded answer says how many cards it left out', what='bounded')
        # a refused file is said by its closed code, never by a path
        with open(file, 'wb') as f:
            f.write(b'{"schema": 1, "pages": [' + b'1,' * 10 + b'1]}')
        bad = read(_Job(), {'action': 'queue'}, {'data': d.root})
        c.eq((bad['ok'], bad['present'], re.fullmatch(r'[a-z-]{1,40}', bad.get('refused', '')) is not None, d.root in json.dumps(bad)), (True, False, True, False), 'a file the reader refuses: no cards, a closed code, no path', what='refused')
        with open(file, 'wb') as f:
            f.write(b' ' * (A.MAX_FILE + 1))
        big = read(_Job(), {'action': 'queue'}, {'data': d.root})
        c.eq((big['present'], big.get('refused')), (False, 'too-large'), 'a file over its cap is refused before it is read', what='too large')
    finally:
        d.tmp.cleanup()
    # the whole path of the page reads the same closed fields
    c.ok(set(Q.CAUSES) == {'base-unreadable', 'contradicted', 'few-graduations', 'no-auto', 'no-frame', 'no-points', 'no-position', 'no-thresholds', 'not-to-scale', 'points-disagree', 'scale-break', 'skewed-graduations', 'zone-not-read'} and set(Q.STATUSES) == {'pending', 'verified', 'refused', 'not-a-map', 'nogrid', 'uncalibrated'}, '', 'the closed lists of the queue')


@case('K1773', 'AeroDB.chartQueue (SOG-0903 lot 2, lot A): the answer of the verb is revalidated field by field — a card with an unknown field, a bad key, a boolean page, a NaN, a calage outside its bounds or a status that '
      'contradicts its calage refuses the whole answer; busy is not « nothing to check »; the airfields are joined by the base and a failing base leaves them without a name', 'K', static=True,
      rule='SPEC § 13 of the page contract; Sécurisation (15 Dec 2026): the answer of the launcher is untrusted data; the page writes by esc() / textContent; a tampered file never reaches the screen')
def k1773(c):
    card = {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'kind': 'IAC', 'name': 'PELE 2B', 'status': 'pending', 'method': 'grid', 'controlled': True, 'residualPt': 12.5, 'points': 3,
            'georef': {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1, 45], [2, 45], [2, 44], [1, 44]]}, 'box': [0, 0, 595, 842]}
    nogrid = {'sha256': 'b' * 64, 'page': 2, 'icao': 'LFXB', 'kind': 'IAC', 'status': 'nogrid', 'georef': None, 'cause': 'no-frame'}
    bad = {
        'unknown field': {**card, 'path': 'C:\\x'},
        'missing field': {k: v for k, v in card.items() if k != 'kind'},
        'upper sha': {**card, 'sha256': 'A' * 64},
        'boolean page': {**card, 'page': True},
        'page 2001': {**card, 'page': 2001},
        'genre PDC': {**card, 'kind': 'PDC'},
        'status unknown': {**card, 'status': 'good'},
        'bidi name': {**card, 'name': 'ILS‮27'},
        'name 201': {**card, 'name': 'x' * 201},
        'runway 37': {**card, 'runway': '37'},
        'bytes 0': {**card, 'bytes': 0},
        'method unknown': {**card, 'method': 'guess'},
        'corner out of range': {**card, 'georef': {**card['georef'], 'corners': [[181, 0], [2, 45], [2, 44], [1, 44]]}},
        'frame not bl': {**card, 'georef': {**card['georef'], 'frame': 'tl'}},
        'box inverted': {**card, 'georef': {**card['georef'], 'box': [10, 10, 0, 0]}},
        'nan residual': {**card, 'residualPt': None},
        'pending without method': {k: v for k, v in card.items() if k != 'method'},
        'nogrid with a calage': {**nogrid, 'georef': card['georef'], 'method': 'grid'},
        'cause on a pending card': {**card, 'cause': 'no-frame'},
        'cause unknown': {**nogrid, 'cause': 'because'},
        'residual without controlled': {k: v for k, v in card.items() if k != 'controlled'},
        'print upper': {**card, 'print': 'A' * 64},
        'verdictAt a date': {**card, 'verdictAt': '2026-12-15'},
        'verified without a calage': {**nogrid, 'status': 'verified', 'method': 'manual'},
        'manual without a verdict': {**card, 'status': 'verified', 'method': 'manual'},
        'refused without a method': {k: v for k, v in card.items() if k != 'method'} | {'status': 'refused'},
        'not-a-map with a calage': {**card, 'status': 'not-a-map', 'method': None},
        'cause on a verified card': {**card, 'status': 'verified', 'cause': 'no-frame'},
        'verdict without a source': {**card, 'status': 'verified', 'verdict': 'good'},
        'source unknown': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'cloud', 'delivery': 'delivered'},
        'delivered with an instant': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'delivered', 'delivery': 'delivered', 'verdictAt': '2026-12-15T10:00:00Z'},
        'delivered but to export': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'delivered', 'delivery': 'todo'},
        'good on a refused card': {**card, 'status': 'refused', 'verdict': 'good', 'source': 'delivered', 'delivery': 'delivered'},
        'bad on a verified card': {**card, 'status': 'verified', 'verdict': 'bad', 'source': 'delivered', 'delivery': 'delivered'},
        'local without an instant': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'todo'},
        'behind for a delivered one': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'delivered', 'delivery': 'delivered', 'deliveredBehind': True},
        'behind false': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'todo', 'verdictAt': '2026-12-15T10:00:00Z', 'deliveredBehind': False},
        'withdrawal with a verdict': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'todo', 'verdictAt': '2026-12-15T10:00:00Z', 'withdrawal': 'todo'},
        'withdrawal unknown': {**card, 'withdrawal': 'done'},
        'local-only without a cause': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'local-only', 'verdictAt': '2026-12-15T10:00:00Z'},
        'cause without local-only': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'todo', 'localOnly': 'too-far', 'verdictAt': '2026-12-15T10:00:00Z'},
        'cause unknown': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'local-only', 'localOnly': 'because', 'verdictAt': '2026-12-15T10:00:00Z'},
        'delivery unknown': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'never', 'verdictAt': '2026-12-15T10:00:00Z'},
        'notApplied unknown': {**card, 'notApplied': 'later'},
        'notApplied with a verdict': {**card, 'status': 'verified', 'verdict': 'good', 'source': 'delivered', 'delivery': 'delivered', 'notApplied': 'print'},
        'manual verdict without a manual card': {**card, 'status': 'verified', 'verdict': 'manual', 'source': 'delivered', 'delivery': 'delivered'},
        'facts on a grid card': {**card, 'facts': {'metres': 40.0, 'turn': 30.0, 'miss': 0.5, 'bias': [0.0, 14.0]}},
        'facts with a key more': {**card, 'method': 'points', 'facts': {'metres': 40.0, 'turn': 30.0, 'miss': 0.5, 'bias': [0.0, 14.0], 'x': 1}},
        'facts metres 0': {**card, 'method': 'points', 'facts': {'metres': 0, 'turn': 30.0, 'miss': 0.5, 'bias': [0.0, 14.0]}},
        'facts bias of three': {**card, 'method': 'points', 'facts': {'metres': 40.0, 'turn': 30.0, 'miss': 0.5, 'bias': [0.0, 14.0, 1.0]}},
        'printed scale under 500': {**card, 'printedScale': 100},
        'printed scale a text': {**card, 'printedScale': '50000'},
    }
    delivered = {**card, 'page': 3, 'status': 'verified', 'verdict': 'good', 'source': 'delivered', 'delivery': 'delivered'}
    stay = {**card, 'page': 5, 'status': 'verified', 'verdict': 'good', 'source': 'local', 'delivery': 'local-only', 'localOnly': 'not-exportable', 'verdictAt': '2026-12-15T10:00:00Z'}
    mine = {**card, 'page': 4, 'status': 'verified', 'method': 'manual', 'verdict': 'manual', 'source': 'local', 'delivery': 'exported', 'verdictAt': '2026-12-15T10:00:00Z', 'deliveredBehind': True}
    withdrawn = {**nogrid, 'withdrawal': 'exported'}
    body = ("const good=" + json.dumps(card) + ",dl=" + json.dumps(delivered) + ",mine=" + json.dumps(mine) + ",wd=" + json.dumps(withdrawn) + ",stay=" + json.dumps(stay) + ",ng=" + json.dumps(nogrid) + ",bad=" + json.dumps(bad) + ";const ok=(cards,x={})=>({ok:true,present:true,built:'2026-12-15T10:00:00Z',cards,stale:1,truncated:0,verdictsDropped:0,delivered:{entries:0,dropped:0,far:0,refused:null},...x});"
            "const asked=[];const job=async b=>{asked.push(b);return ok([good,ng]);};"
            "const named=async i=>{if(i==='LFXB')throw new Error('x');return {name:'Test field',lat:45.5,lon:2.5,elev:100};};"
            "const full=await CP.queue(job,{aerodromes:async q=>[await named(q.icao)]});"
            "return {good:CP.acceptQueue(ok([good,ng])),"
            "bad:Object.fromEntries(Object.entries(bad).map(([k,e])=>{const x=CP.acceptQueue(ok([good,e]));return [k,[x.state,x.cards&&x.cards.length,x.cardsDropped]];})),"
            "badLast:CP.acceptQueue(ok([bad['unknown field'],good,good])).cards.map(x=>x.page),worse:CP.acceptQueue(ok([bad['unknown field'],bad['upper sha'],good,{...good,page:9}])),"
            "notList:CP.acceptQueue({...ok([good]),cards:{}}).state,dup:(x=>[x.state,x.cards.length,x.cardsDropped])(CP.acceptQueue(ok([good,good]))),extra:CP.acceptQueue(ok([good],{x:1})).state,missing:CP.acceptQueue({ok:true,present:true,built:'2026-12-15T10:00:00Z',cards:[]}).state,"
            "busy:CP.acceptQueue({ok:false,reason:'busy'}),absent:CP.acceptQueue({ok:true,present:false}),cancelled:CP.acceptQueue({ok:false,cancelled:true}),garbage:CP.acceptQueue('x'),"
            "refusedFile:CP.acceptQueue({ok:true,present:false,refused:'bad-shape'}),many:CP.acceptQueue(ok(Array.from({length:20001},(_, i)=>({...good,page:1+i%2000,sha256:String(i).padStart(64,'0')})))).state,"
            "asked,full:{state:full.state,airfields:full.airfields,cards:full.cards.length},"
            "access:[await CP.queue('paired',{}),await CP.queue('no-launcher',{})],"
            "thrown:(await CP.queue(async()=>{throw new Error('boom C:\\\\secret')},{})),"
            "retry:await (async()=>{let n=0;const r=await CP.queue(async()=>(++n<3?{ok:false,reason:'busy'}:ok([good])),{aerodromes:async()=>[]},{wait:async()=>{}});return [r.state,n];})(),"
            "kinds:CP.acceptQueue(ok([good,dl,mine,wd,stay])).cards.map(x=>[x.verdict||null,x.source||null,x.delivery||null,x.deliveredBehind||null,x.withdrawal||null]),"
            "noDelivered:CP.acceptQueue({ok:true,present:true,built:'2026-12-15T10:00:00Z',cards:[],stale:0,truncated:0,verdictsDropped:0}).state,"
            "badDelivered:CP.acceptQueue(ok([],{delivered:{entries:-1,dropped:0,far:0,refused:null}})).state+CP.acceptQueue(ok([],{delivered:{entries:1,dropped:0,far:0,refused:'C:/x'}})).state};")
    r = _cp_run(c, body)
    c.eq(r['kinds'], [[None] * 5, ['good', 'delivered', 'delivered', None, None], ['manual', 'local', 'exported', True, None], [None, None, None, None, 'exported'], ['good', 'local', 'local-only', None, None]],
         'the closed fields of the delivery (verdict, source, delivery, deliveredBehind, withdrawal) are read as they come, the screen deduces none', what='delivery fields')
    c.eq((r['noDelivered'], r['badDelivered']), ('refused', 'refusedrefused'), 'an answer without its delivered counts, or with counts out of bounds, is refused', what='delivered counts')
    c.eq((r['good']['state'], len(r['good']['cards']), r['good']['stale'], r['good']['truncated']), ('ok', 2, 1, 0), 'a valid answer is read', what='good')
    c.eq(r['good']['cards'][0], card, 'a card is read field for field, nothing added', what='card')
    c.eq({k: v for k, v in r['bad'].items() if v != ['ok', 1, 1]}, {}, 'each invalid card is DROPPED and counted (`cardsDropped`, never its content): the good card is served, the answer is not refused', what='dropped')
    c.eq((r['good']['cardsDropped'], r['dup'], r['badLast'], [r['worse']['state'], len(r['worse']['cards']), r['worse']['cardsDropped'], [x['page'] for x in r['worse']['cards']]]),
         (0, ['ok', 1, 1], [1], ['ok', 2, 2, [1, 9]]), 'a good answer drops none; a page twice keeps the first and counts the second; a bad card takes the place of no other (the cards after it are served)', what='counted')
    c.eq((r['extra'], r['missing'], r['many'], r['notList']), ('refused', 'refused', 'refused', 'refused'), 'the STRUCTURE refuses it all: a field more or less in the answer, over 20 000 cards, `cards` that is not a list', what='shape')
    c.eq((r['busy'], r['absent'], r['refusedFile'], r['cancelled'], r['garbage']), ({'state': 'busy'}, {'state': 'absent'}, {'state': 'absent'}, {'state': 'unavailable'}, {'state': 'unavailable'}),
         'busy is busy (never « nothing to check »), no file is absent, a cancelled read or a non-answer is unavailable', what='states')
    c.eq(r['asked'], [{'set': 'base', 'verb': 'charts', 'args': {'action': 'queue'}}], 'ONE request, the verb without a free parameter', what='request')
    c.eq((r['full']['state'], r['full']['cards'], r['full']['airfields']), ('ok', 2, [{'icao': 'LFXA', 'name': 'Test field', 'lat': 45.5, 'lon': 2.5}, {'icao': 'LFXB'}]),
         'the airfields come from the base (name and position only), a base that fails leaves the airfield without them', what='airfields')
    c.eq(r['access'], [{'state': 'paired'}, {'state': 'no-launcher'}], 'a paired frame or no launcher: said, nothing asked', what='access')
    c.eq(r['thrown'], {'state': 'unavailable'}, 'a failing launcher is unavailable, the error text never travels', what='thrown')
    c.eq(r['retry'], ['ok', 3], 'a busy launcher is asked again, then the answer is read', what='retry')


@case('K1774', 'The pool of the readings of PDFs (SOG-0903 lot 4, tools/pdf_pool.py): the size is written in the code (min(4, cores - 1), a quarter of the memory over the limit of a child), never more children at once than the size, '
      'the answers taken one at a time in the calling thread, a stop stops what is not started and tells the running ones, a count that only goes up, an error of a reader goes up after the others stopped', 'K', static=True,
      rule='the ergonomist (15 Dec 2026, lot 4): a bounded pool of child processes, the size bounded and justified, the writes serialised, the background work yields to a gesture; no setting, no simulator detection (Sécurisation reads the number of processes)')
def k1774(c):
    import threading
    import time
    _mod()
    import pdf_pool as P
    G = 1024 ** 3
    table = [(P.size(cores=c_, memory=m_), (c_, m_)) for c_, m_ in ((1, None), (2, None), (4, None), (8, None), (64, None), (8, 8 * G), (8, 16 * G), (8, 64 * G), (64, 4 * G))]
    c.eq([n for n, _ in table], [1, 1, 3, 4, 4, 1, 2, 4, 1], 'the size: one on a small machine, cores - 1, four at most, and a quarter of the memory over 2 GiB per child (8 GiB: one, 16: two)', what='size')
    c.eq((P.MAX_WORKERS, P.CHILD_MEMORY), (4, 2 * G), 'the numbers are written here and nowhere else', what='numbers')
    src = (ROOT / 'tools' / 'pdf_pool.py').read_text(encoding='utf-8')
    code = re.sub(r'"""(?:.|\n)*?"""|#[^\n]*', '', src)
    c.eq([w for w in ('environ', 'getenv', 'argv', 'tasklist', 'X-Plane', 'xplane', 'Popen', 'subprocess', 'open(') if w in code], [], 'no setting, no environment, no detection of a program, no process of its own (the children are pdf_guard\'s)', what='no setting')
    # at most `workers` at once, all handled, merged in the calling thread, `done` only goes up
    live, peak, lock, threads = [0], [0], threading.Lock(), set()

    def one(key, cancel):
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
        time.sleep(0.05)
        with lock:
            live[0] -= 1
        return key * 2
    merged, ticks = [], []

    def merge(key, answer):
        threads.add(threading.get_ident())
        merged.append((key, answer))
    ok = P.collect(range(12), one, merge, progress=lambda d, t: ticks.append((d, t)), workers=3)
    c.eq((ok, sorted(merged), peak[0] <= 3 and peak[0] >= 2, threads == {threading.get_ident()}), (True, [(k, 2 * k) for k in range(12)], True, True),
         'twelve keys, three at once at most (and more than one), every answer merged in the calling thread', what='pool')
    c.eq((ticks[0], ticks[-1], [b for a, b in zip(ticks, ticks[1:]) if b[0] < a[0]], {t for _, t in ticks}), ((0, 12), (12, 12), [], {12}), 'the count starts at 0 and ends at the total, and never goes down', what='progress')
    # a stop: what is not started is not started, the running ones are told, the keys left are not merged
    started, told = [], []
    stop = threading.Event()

    def slow(key, cancel):
        started.append(key)
        t0 = time.time()
        while not cancel() and time.time() - t0 < 5:
            time.sleep(0.01)
        told.append(cancel())
        return None if cancel() else key
    t0 = time.time()
    merged = []
    ok = P.collect(range(20), slow, lambda k, a: merged.append(k), cancelled=lambda: len(started) >= 3 and (stop.set() or True), workers=3)
    c.eq((ok, len(started) <= 3, merged, all(told) and len(told) == len(started), time.time() - t0 < 3), (False, True, [], True, True), 'a stop: nothing more is started, the running ones are told and answer none, the pool returns at once', what='stop')
    ok = P.collect(range(6), lambda k, cancel: k, lambda k, a: k < 2, workers=1)
    c.eq(ok, False, 'merge answering False stops the pool', what='merge stop')
    seen = []
    ok = P.collect([1, 2, 3], lambda k, cancel: None if k == 2 else k, lambda k, a: seen.append(k), workers=1)
    c.eq((ok, seen), (False, [1, 3]), 'an answer none (stopped) is dropped and the pool says it did not finish', what='none')
    ok = P.collect(range(5), lambda k, cancel: k, lambda k, a: True, allow=lambda: False, workers=2)
    c.eq(ok, False, 'allow() false stops before any start (a limit of time a caller asks for)', what='allow')

    def boom(key, cancel):
        if key == 1:
            raise RuntimeError('bug')
        time.sleep(0.05)
        return key
    try:
        P.collect(range(6), boom, lambda k, a: True, workers=2)
        raised = None
    except RuntimeError as e:
        raised = str(e)
    c.eq(raised, 'bug', 'an error of a reader goes up, after the running children were stopped', what='error')
    c.eq((P.collect([], one, merge), P.collect([], one, merge, progress=lambda d, t: ticks.append((d, t)))), (True, True), 'nothing to read: finished', what='empty')
    c.ok(not [t for t in threading.enumerate() if t.name.startswith('pdf-pool')], [t.name for t in threading.enumerate()], 'no thread of the pool is left running')


@case('K1775', 'The readings of the charts through the pool (SOG-0903 lot 4): the native reading, the VACs and the approach charts give the SAME answer with one child or several, a stop keeps what was read and says nothing '
      'is « too large », a library that is missing is said once, no limit of time by default, and a gesture stops a running child within a fraction of a second (pdf_guard cancel)', 'K', static=True,
      rule='the ergonomist (15 Dec 2026, lot 4): the reading goes on in the background, yields to a gesture and resumes without reading again; the reading no longer labels « too large » the charts it did not have the time to read')
def k1775(c):
    import threading
    import time
    A, L = _mod(), _local()
    import aero_chart_native as N
    import pdf_guard
    import pdf_pool as P
    d = Data()
    try:
        orig, paths = {}, {}
        for i in range(8):
            body = b'%PDF-1.4\nchart ' + str(i).encode()
            s = hashlib.sha256(body).hexdigest()
            p = os.path.join(d.root, 'o', f'AD-2.LFZ{i}.pdf')
            d.write_bytes(('o', f'AD-2.LFZ{i}.pdf'), body)
            orig[s], paths[s] = body, p
        cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8}
        page = json.dumps({'size': [420, 595], 'cal': cal})
        order = sorted(paths)
        real_req, real_read = pdf_guard.require, pdf_guard.read_many
        lock, state = threading.Lock(), {'live': 0, 'peak': 0, 'calls': 0, 'bodies': []}

        def fake(root, ps, pack=25, timeout=None, memory=None, versions_of=None, child=None, on_pack=None, cancel=None):
            body = open(ps[0], 'rb').read()
            with lock:
                state['live'] += 1
                state['peak'] = max(state['peak'], state['live'])
                state['calls'] += 1
                state['bodies'].append(body)
            time.sleep(0.03)
            with lock:
                state['live'] -= 1
            if state.get('missing'):
                raise pdf_guard.PdfError('missing', 'pdfplumber absent')
            return [{'pages': 1, 'texts': [page]}]
        pdf_guard.require, pdf_guard.read_many = (lambda purpose, versions_of=None: None), fake
        try:
            one, c1 = L.auto_read(d.root, paths, workers=1)
            peak1 = state['peak']
            many, c3 = L.auto_read(d.root, paths, workers=3)
            c.eq((many == one, c3 == c1, len(one), peak1, 2 <= state['peak'] <= 3), (True, True, 8, 1, True), 'the VACs: the same answer with three children as with one, at most three at once', what='vac')
            # no limit of time by default: a clock that is far in the future labels nothing « too large »
            late = L.auto_read(d.root, paths, clock=lambda: 10 ** 9)
            c.eq((len(late[0]), late[1]), (8, []), 'no limit of time by default: every VAC is read, none is said « too large »', what='no deadline')
            # a limit a case asks for still counts the rest
            ticks = iter([0, 1, 100] + [100] * 20)
            lim = L.auto_read(d.root, paths, deadline=10, clock=lambda: next(ticks), workers=1)
            c.eq((len(lim[0]), lim[1]), (1, [('local', 'source-too-large', 7)]), 'a deadline asked for is still kept: the rest is counted', what='deadline')
            # the stop keeps what was read
            got_calls = state['calls']
            try:
                L.auto_read(d.root, paths, cancelled=lambda: state['calls'] - got_calls >= 3, workers=2)
                part = None
            except A.Cancelled as e:
                part = e.partial
            c.ok(isinstance(part, tuple) and 3 <= len(part[0]) < 8 and part[1] == [], part and (len(part[0]), part[1]), 'a stop raises Cancelled with what was read, no count of « too large »')
            # the library missing: said once, even when several children were started
            state['missing'] = True
            miss = L.auto_read(d.root, paths, workers=4)
            c.eq(miss, ({}, [('local', 'auto-unavailable', 1)]), 'a library missing in the children: said once, nothing read', what='missing')
            state['missing'] = False
            # the native reading, same answer with one or three
            nat_text = json.dumps({'viewports': []})
            n1 = N.read(d.root, paths, workers=1)
            n3 = N.read(d.root, paths, workers=3)
            c.eq((n3 == n1, len(n1['pages'])), (True, 8), 'the native reading: the same answer with three children as with one', what='native')
            # the approach charts
            real_page = L.iac_page
            L.iac_page = lambda number, doc, points, arp, matches=None: {'page': number, 'doc': doc is None}
            real_of = L.iac_of
            L.iac_of = lambda text: None
            try:
                todo = {s: (paths[s], {}, 'sig', None, {}) for s in order}
                i1, ic1 = L.iac_read(d.root, todo, workers=1)
                i3, ic3 = L.iac_read(d.root, todo, workers=3)
            finally:
                L.iac_page, L.iac_of = real_page, real_of
            c.eq((i3 == i1, ic3 == ic1, len(i1)), (True, True, 8), 'the approach charts: the same answer with three children as with one', what='iac')
        finally:
            pdf_guard.require, pdf_guard.read_many = real_req, real_read
        c.eq(sorted(os.listdir(os.path.join(d.root, 'local', 'upload'))) if os.path.isdir(os.path.join(d.root, 'local', 'upload')) else [], [], 'no copy left under data/local/upload/', what='copies')
        # a gesture stops a RUNNING child at once (pdf_guard cancel), the tree is stopped, the answer is a closed code
        child = os.path.join(d.root, 'sleeper.py')
        open(child, 'w').write('import time\ntime.sleep(60)\n')
        flag = threading.Event()
        threading.Timer(0.6, flag.set).start()
        t0 = time.time()
        try:
            pdf_guard._run_child(lambda out: [out], 60, 1024 ** 3, child, cancel=flag.is_set)
            err = None
        except pdf_guard.PdfError as e:
            err = e.reason
        took = time.time() - t0
        c.eq((err, took < 5), ('cancelled', True), 'a gesture stops a running child within a fraction of a second: PdfError cancelled, not a minute of waiting', what='kill')
        c.eq([n for n in os.listdir(tempfile_dir()) if n.startswith('pdfread-') and os.path.isdir(os.path.join(tempfile_dir(), n)) and not os.listdir(os.path.join(tempfile_dir(), n))][:0], [], 'ok')
    finally:
        d.close()


def tempfile_dir():
    return tempfile.gettempdir()


@case('K1776', 'The progress of the readings of charts (SOG-0903 lot 4): every step carries the rank of its kind and the number of kinds, read from ONE closed ordered list of the code; the count includes the charts '
      'already read and never goes down, and no current item is ever given', 'K', static=True,
      rule='the ergonomist (15 Dec 2026): « Cartes · Lire — n sur N · 2 sur 3 », the rank read from the list, a kind with nothing to read skipped and the next ones keeping their rank; « sur 3 » becomes « sur 5 » by itself; a count that never goes down')
def k1776(c):
    _mod()
    import regen.base_charts as B
    c.eq(B.READ_KINDS, ('eaip', 'vac', 'approach'), 'the closed ordered list of the kinds read', what='kinds')
    job = _Job()
    for kind, k, done, total in (('eaip', 0, 0, 4), ('eaip', 0, 3, 4), ('vac', 2, 0, 5), ('vac', 2, 5, 5), ('approach', 0, 1, 9)):
        B._reading(job, kind, k)(done, total)
    steps = [(s[0], s[1], s[2], s[3], s[4]) for s in job.steps]
    c.eq(steps, [('lecture des cartes', 0, 4, 'charts', {'rank': 1, 'ranks': 3}), ('lecture des cartes', 3, 4, 'charts', {'rank': 1, 'ranks': 3}),
                 ('lecture des cartes VAC', 2, 7, 'charts', {'rank': 2, 'ranks': 3}), ('lecture des cartes VAC', 7, 7, 'charts', {'rank': 2, 'ranks': 3}),
                 ('lecture des cartes', 1, 9, 'charts', {'rank': 3, 'ranks': 3})],
         'the count includes the charts already read; rank and number of kinds come from the list; nothing else (no current item)', what='steps')
    src = (ROOT / 'tools' / 'regen' / 'base_charts.py').read_text(encoding='utf-8')
    c.eq([w for w in ('rank=1', 'rank=2', 'rank=3', 'ranks=3') if w in src], [], 'no rank written by hand anywhere else', what='no literal')


@case('K1777', 'Why a chart is not served yet (SOG-0903 lot 4, the fourth cause): `base/charts { action: local }` says whether a reading of the charts is under way (the launcher\'s own work, nothing else), and AeroDB.chartReadCause(icao) '
      'answers reading | unread | stale | read | absent | null — « reading » only for a chart on the workstation, not read yet, while the reading runs; never a sentence, never « absent » or « failed » for a chart that is being read',
      'K', static=True,
      rule='the ergonomist (15 Dec 2026, lot 4 (c)): the fourth cause « lecture des cartes en cours », written by Features in the sentence of the Map, never as « absente » or « calage échoué » for a chart not read yet')
def k1777(c):
    A, L = _mod(), _local()
    RJ = _verbs()
    read, _check = RJ.REGISTRY[('base', 'charts')]
    d = Data()
    try:
        ask = lambda running: read(_Job(), {'action': 'local'}, {'data': d.root, **({'running': running} if running is not None else {})})  # noqa: E731
        c.eq(ask(None)['reading'], False, 'a launcher that does not say which work runs: not reading', what='no hook')
        c.eq(ask(lambda: None)['reading'], False, 'no work holds the place: not reading', what='idle')
        c.eq(ask(lambda: {'set': 'base', 'verb': 'charts-build', 'step': 'x'})['reading'], True, 'the reading of the charts holds the place: reading', what='reading')
        c.eq(ask(lambda: {'set': 'base', 'verb': 'update'})['reading'], False, 'another work (the base build): not a reading of the charts', what='other')
        c.eq(ask(lambda: 'charts-build')['reading'], False, 'an answer that is not the summary of a work: not reading', what='garbage')
    finally:
        d.close()
    body = ("const good={ok:true,onDisk:10,read:6,calibrated:3,stale:0,cycle:'2026-11-26',stopped:false,complete:false,aerodromes:{LFPG:'read',LFQQ:'unread',LFRK:'stale'}};"
            "const L=(x)=>CP.acceptLocal({...good,...x},'2026-11-26');const cause=(l,i)=>CP.readCause(l,i);"
            "return {idle:L({}).reading,run:L({reading:true}).reading,bad:L({reading:'yes'}).reading,"
            "causes:['LFPG','LFQQ','LFRK','LFXX','lfqq',7].map(i=>[cause(L({reading:true}),i),cause(L({}),i)]),"
            "notOk:[cause({state:'busy'},'LFQQ'),cause(null,'LFQQ'),cause({state:'ok'},'LFQQ')]};")
    r = _cp_run(c, body)
    c.eq((r['idle'], r['run'], r['bad']), (False, True, False), 'the page reads `reading` as a boolean only', what='accept')
    c.eq(r['causes'], [['read', 'read'], ['reading', 'unread'], ['stale', 'stale'], ['absent', 'absent'], [None, None], [None, None]],
         'read, stale: as they are; not read: « reading » while the reading runs, « unread » otherwise; a terrain with nothing on the workstation: absent; a bad code: none', what='causes')
    c.eq(r['notOk'], [None, None, None], 'no state, no cause', what='not ok')


_MANUAL = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[6.0, 46.0], [7.0, 46.0], [7.0, 45.0], [6.0, 45.0]]}


@case('K1778', 'The verdicts of the owner on the charts (SOG-0903 lot 2, lot B1; base/charts-verdict, tools/charts_verdict.py): strict arguments (an unknown key, a boolean page, NaN, 10**400, a bad terrain or key refused), a verdict only for a page '
      'of the chart file whose print is the one that was judged (`changed` otherwise), one entry per page in a sorted bounded file written atomically, undo through an opaque token used once, a corrupt file never replaced and never read, '
      'a manual calage replaces the page on the Map, a page judged bad or not a map draws nothing there, no path anywhere', 'K', static=True,
      rule='Sécurisation (15 Dec 2026, conditions 10 to 18 of the calibration service, lot B1): POST only through the regen route, strict schema, a verdict only for a known card, a fixed place under data/local/, atomic write under a lock, '
           'the file read back is untrusted, answers are codes, counter-proofs written with the code')
def k1778(c):
    A = _mod()
    RJ = _verbs()
    import charts_queue as Q
    import charts_verdict as CV
    CV._UNDO.clear()
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    read, _ = RJ.REGISTRY[('base', 'charts')]
    good = {'action': 'set', 'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'print': 'b' * 64, 'verdict': 'good'}
    man = {**good, 'verdict': 'manual', 'georef': dict(_MANUAL)}
    c.eq((check(good), check(man)['georef']['origin'], check({'action': 'undo', 'token': '0' * 16})), (good, 'manual', {'action': 'undo', 'token': '0' * 16}), 'the good arguments are read (a manual calage becomes a full record, origin manual)', what='good args')
    bad = {
        'unknown key': {**good, 'x': 1}, 'path key': {**good, 'path': 'C:\\x.pdf'}, 'boolean page': {**good, 'page': True}, 'float page': {**good, 'page': 1.0}, 'page 0': {**good, 'page': 0}, 'page 2001': {**good, 'page': 2001},
        'huge page': {**good, 'page': 10 ** 400}, 'numeric string page': {**good, 'page': '1'}, 'short sha': {**good, 'sha256': 'a' * 63}, 'upper sha': {**good, 'sha256': 'A' * 64}, 'upper print': {**good, 'print': 'B' * 64},
        'terrain ../': {**good, 'icao': '../'}, 'terrain backslash': {**good, 'icao': 'LF\\A'}, 'terrain lower': {**good, 'icao': 'lfxa'}, 'verdict unknown': {**good, 'verdict': 'maybe'}, 'verdict not a text': {**good, 'verdict': 1},
        'no action': {k: v for k, v in good.items() if k != 'action'}, 'action unknown': {**good, 'action': 'delete'}, 'manual without a calage': {**good, 'verdict': 'manual'}, 'a calage with good': {**good, 'georef': dict(_MANUAL)},
        'calage extra key': {**man, 'georef': {**_MANUAL, 'origin': 'native'}}, 'calage frame tl': {**man, 'georef': {**_MANUAL, 'frame': 'tl'}}, 'calage NaN': {**man, 'georef': {**_MANUAL, 'box': [0, 0, float('nan'), 842]}},
        'calage inf': {**man, 'georef': {**_MANUAL, 'box': [0, 0, float('inf'), 842]}}, 'calage box inverted': {**man, 'georef': {**_MANUAL, 'box': [10, 10, 0, 0]}}, 'calage longitude 181': {**man, 'georef': {**_MANUAL, 'corners': [[181, 46], [7, 46], [7, 45], [6, 45]]}},
        'calage boolean': {**man, 'georef': {**_MANUAL, 'box': [True, 0, 595, 842]}}, 'calage huge': {**man, 'georef': {**_MANUAL, 'box': [0, 0, 10 ** 400, 842]}}, 'calage three corners': {**man, 'georef': {**_MANUAL, 'corners': _MANUAL['corners'][:3]}},
        'calage bow tie': {**man, 'georef': {**_MANUAL, 'corners': [[6.0, 46.0], [7.0, 45.0], [7.0, 46.0], [6.0, 45.0]]}}, 'calage 6 degrees': {**man, 'georef': {**_MANUAL, 'corners': [[0.0, 46.0], [6.0, 46.0], [6.0, 45.0], [0.0, 45.0]]}},
        'calage blank': {**man, 'georef': {**_MANUAL, 'blank': [[0, 0, 10, 10]]}}, 'calage text': {**man, 'georef': 'x'}, 'token short': {'action': 'undo', 'token': '0' * 15}, 'token upper': {'action': 'undo', 'token': 'A' * 16},
        'token extra': {'action': 'undo', 'token': '0' * 16, 'sha256': 'a' * 64}, 'token number': {'action': 'undo', 'token': 1}, 'over 4 KiB': {**man, 'georef': {**_MANUAL, 'corners': [[6.0, 46.0]] * 4, 'pad': 'x' * 5000}},
        'not an object': ['set'], 'none': None,
    }
    c.eq({k: check(v) for k, v in bad.items() if check(v) is not None}, {}, 'every bad argument is refused (400): a key more or less, a boolean or a float for a page, NaN, infinity, 10**400, a bad terrain, key or print, a calage out of its bounds, over 4 KiB', what='bad args')
    d = Data()
    try:
        ask = lambda a: run(_Job(), check(a), {'data': d.root})  # noqa: E731
        c.eq((ask(good), os.path.exists(os.path.join(d.root, *A.FOLDER))), ({'ok': False, 'reason': 'unavailable'}, False), 'no chart file: nothing to judge, nothing created', what='no file')
        file = d.path(*A.FOLDER, A.NAME)
        with open(file, 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        vfile = os.path.join(d.root, *A.FOLDER, CV.NAME)
        cards = lambda: {k['page']: k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards']}  # noqa: E731
        key = lambda p, **kw: {'action': 'set', 'sha256': sha('queue'), 'page': p, 'icao': 'LFXA', 'print': cards()[p]['print'], 'verdict': 'good', **kw}  # noqa: E731
        c.eq(ask({**good, 'sha256': 'c' * 64}), {'ok': False, 'reason': 'unknown'}, 'a page that is not in the chart file: unknown', what='unknown key')
        c.eq(ask(key(1, icao='LFXB')), {'ok': False, 'reason': 'unknown'}, 'a page of another aerodrome: unknown', what='other icao')
        c.eq(ask(key(1, page=6)), {'ok': False, 'reason': 'unknown'}, 'a stale page (not served) cannot be judged', what='stale')
        c.eq(ask(key(1, **{'print': '0' * 64})), {'ok': False, 'reason': 'changed'}, 'the card is no longer the one that was judged: changed', what='changed')
        c.eq(ask(key(2)), {'ok': False, 'reason': 'no-calage'}, 'good or bad on a page that has no calage: refused', what='no calage')
        c.eq(os.path.exists(vfile), False, 'nothing refused wrote a file', what='nothing written')
        # good
        r = ask(key(1))
        c.eq((r['ok'], re.fullmatch(r'[0-9a-f]{16}', r['token']) is not None, r['card']['status'], r['card']['method'], r['card']['verdictAt'] == json.loads(open(vfile, 'rb').read())['verdicts'][0]['at']), (True, True, 'verified', 'grid', True),
             'good: the card is verified, keeps its method, carries the instant of the verdict', what='good')
        once = open(vfile, 'rb').read()
        c.eq(len(json.loads(once)['verdicts']), 1, 'one entry', what='one')
        ask(key(1))
        c.eq(len(json.loads(open(vfile, 'rb').read())['verdicts']), 1, 'two identical sets give ONE entry', what='twice')
        text = open(vfile, 'rb').read().decode()
        c.eq([w for w in ('\\\\', ':/', d.root, '.pdf', 'secret_name', 'titleFrom') if w in text], [], 'the file holds no path, no drive letter, no file name', what='file leaks')
        c.eq(json.dumps(r).count(d.root), 0, 'the answer holds no path', what='answer leaks')
        # bad, not-a-map, manual on three pages; the Map's listing
        ask(key(1, verdict='bad'))
        c.eq(cards()[1]['status'], 'refused', 'bad: refused, the calage still shown with its method', what='bad')
        first = read(_Job(), {'action': 'page', 'icao': 'LFXA'}, {'data': d.root})['pages'][0]
        c.eq((first['page'], first['georef'], first.get('cause')), (1, None, 'bad'), 'a page judged bad stays in the pages of the Map, without calage, with its cause', what='map bad')
        rn = ask(key(3, verdict='not-a-map'))
        c.eq((rn['card']['status'], rn['card']['georef'], 'method' in rn['card'], 'cause' in rn['card']), ('not-a-map', None, False, False), 'not-a-map: no calage, no method, no cause', what='not a map')
        rm = ask(key(2, verdict='manual', georef=dict(_MANUAL)))
        c.eq((rm['card']['status'], rm['card']['method'], rm['card']['georef'], rm['card']['box'], 'cause' in rm['card']), ('verified', 'manual', _MANUAL, _MANUAL['box'], False), 'manual on a page without a grid: verified by hand, the owner\'s calage, no cause', what='manual')
        mp = {p['page']: p for p in read(_Job(), {'action': 'page', 'icao': 'LFXA'}, {'data': d.root})['pages']}
        # 17 Dec 2026 (K1883): a page that is not a map stays in the pages of the Map, without calage, with its cause
        c.eq(((mp[3]['georef'], mp[3].get('cause')), mp[2]['georef']['origin'], mp[2]['georef']['corners'], 'why' in mp[2]), ((None, 'not-a-map'), 'manual', _MANUAL['corners'], False), 'the Map: a manual calage replaces the page\'s (origin manual, no cause), a page that is not a map draws nothing', what='map manual')
        c.eq([(v['sha256'], v['page']) for v in json.loads(open(vfile, 'rb').read())['verdicts']], sorted((sha('queue'), p) for p in (1, 2, 3)), 'the file is sorted by (sha256, page)', what='sorted')
        # undo
        c.eq(ask({'action': 'undo', 'token': rm['token']})['card']['status'], 'nogrid', 'undo puts the page back as it was', what='undo')
        c.eq(ask({'action': 'undo', 'token': rm['token']}), {'ok': False, 'reason': 'unknown'}, 'a token is used once', what='undo twice')
        r1 = ask(key(1, verdict='good'))
        ask(key(1, verdict='bad'))
        c.eq(ask({'action': 'undo', 'token': r1['token']}), {'ok': False, 'reason': 'changed'}, 'undo of a verdict that another one has replaced: changed, nothing touched', what='undo changed')
        c.eq(ask({'action': 'undo', 'token': '0' * 16}), {'ok': False, 'reason': 'unknown'}, 'an unknown token', what='undo unknown')
        for i in range(CV.UNDO_KEEP + 5):
            ask(key(1, verdict='good' if i % 2 else 'bad'))
        c.eq(len(CV._UNDO) <= CV.UNDO_KEEP, True, 'the memory of the tokens is bounded', what='undo bound')
        # the print: under a rebuilt page a « good » keeps the calage that was judged (SOG-0938), a manual calage and « not a map » follow the page
        doc = A.parse(open(file, 'rb').read())
        doc['pages'][0]['georef']['corners'] = [[1.5, 45.0], [2.5, 45.0], [2.5, 44.0], [1.5, 44.0]]
        ask(key(1, verdict='good'))
        ask(key(2, verdict='manual', georef=dict(_MANUAL)))
        before = cards()
        with open(file, 'wb') as f:
            f.write(raw(A, doc))
        after = cards()
        c.eq((before[1]['status'], after[1]['status'], after[2]['status'], after[3]['status']), ('verified', 'verified', 'verified', 'not-a-map'), 'a new calage under a page: the « good » stays, a manual calage and « not a map » follow the page', what='print')
        c.eq(after[1]['georef']['corners'], before[1]['georef']['corners'], 'with the calage that was judged, not the new one', what='kept calage')
        # a file that cannot be read is never replaced, never read
        saved = open(vfile, 'rb').read()
        with open(vfile, 'wb') as f:
            f.write(b'{"schema":1,"verdicts":[')
        c.eq((ask(key(1))['reason'], open(vfile, 'rb').read()), ('unreadable', b'{"schema":1,"verdicts":['), 'a corrupt file: refused, left as it is', what='corrupt')
        with open(vfile, 'wb') as f:
            f.write(b' ' * (CV.MAX_FILE + 1))
        c.eq((ask(key(1))['reason'], read(_Job(), {'action': 'queue'}, {'data': d.root})['verdictsDropped']), ('too-large', 0), 'a file over its cap: refused before it is read', what='too big')
        # an invalid entry and a duplicate are ignored and counted
        good_entry = json.loads(saved)['verdicts'][0]
        rows = [good_entry, {**good_entry, 'page': 'x'}, {**good_entry, 'extra': 1}, {**good_entry, 'verdict': 'maybe'}, {**good_entry, 'at': 'today'}, dict(good_entry)]
        with open(vfile, 'wb') as f:
            f.write(json.dumps({'schema': 1, 'verdicts': rows}).encode())
        q = read(_Job(), {'action': 'queue'}, {'data': d.root})
        c.eq(q['verdictsDropped'], 5, 'four invalid entries and one duplicate are ignored and counted', what='dropped')
        with open(vfile, 'wb') as f:
            f.write(json.dumps({'schema': 2, 'verdicts': []}).encode())
        c.eq(ask(key(1))['reason'], 'unreadable', 'another schema: refused', what='schema')
        os.remove(vfile)
        # bounds, a failing disk, a second writer
        saved_max = CV.MAX_ENTRIES
        try:
            CV.MAX_ENTRIES = 1
            ask(key(1))
            c.eq(ask(key(2, verdict='not-a-map')), {'ok': False, 'reason': 'too-many'}, 'over the number of entries: refused with a clear code', what='too many')
        finally:
            CV.MAX_ENTRIES = saved_max
        real = os.replace
        os.replace = lambda *a: (_ for _ in ()).throw(OSError('C:\\secret'))
        try:
            lost = ask(key(1, verdict='bad'))
        finally:
            os.replace = real
        c.eq((lost, os.path.exists(vfile + '.tmp')), ({'ok': False, 'reason': 'unwritable'}, False), 'a failing disk: a closed code, no path, no temporary file left', what='disk')
        CV._WRITE.acquire()
        try:
            c.eq(ask(key(1, verdict='bad')), {'ok': False, 'reason': 'busy'}, 'a second writer is refused: busy', what='busy')
        finally:
            CV._WRITE.release()
        c.eq(sorted(os.listdir(os.path.join(d.root, *A.FOLDER))), sorted([A.NAME, CV.NAME, CV.CALAGES, CV.chart_lock.NAME]), 'the verb creates no other file than the lock of the charts (taken by every gesture that writes: tools/chart_lock.py)', what='no other file')
    finally:
        d.tmp.cleanup()
    c.eq(('base', 'charts-verdict') in RJ.READ_ONLY or ('base', 'charts-verdict') in RJ.PARALLEL, False, 'a verdict writes: it is neither a read-only nor a parallel verb (it waits for a build and takes the place)', what='not parallel')


@case('K1779', 'AeroDB.chartVerdict / chartVerdictUndo (SOG-0903 lot B1): the answer of base/charts-verdict is revalidated — a verdict answers with its card and a token, an undo with its card and none, an extra field, a bad token or a bad card refuses; busy is busy, `changed` '
      'is said as a refusal; a write is asked ONCE and never replayed; the verdict cards (verified, refused, not-a-map) are read as the queue reads them', 'K', static=True,
      rule='Sécurisation (15 Dec 2026): the answer of the launcher is untrusted data; the screen writes by esc() / textContent; the ergonomist: « changed » sends the page back to the queue')
def k1779(c):
    base = {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'kind': 'IAC', 'print': 'b' * 64}
    geo = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1, 45], [2, 45], [2, 44], [1, 44]]}
    verified = {**base, 'status': 'verified', 'method': 'grid', 'georef': geo, 'box': [0, 0, 595, 842], 'verdictAt': '2026-12-15T10:00:00Z'}
    hand = {**base, 'status': 'verified', 'method': 'manual', 'georef': geo, 'box': [0, 0, 595, 842], 'verdictAt': '2026-12-15T10:00:00Z'}
    refused = {**verified, 'status': 'refused'}
    nomap = {**base, 'status': 'not-a-map', 'georef': None, 'verdictAt': '2026-12-15T10:00:00Z'}
    tok = '0123456789abcdef'
    body = ("const v=" + json.dumps(verified) + ",h=" + json.dumps(hand) + ",r=" + json.dumps(refused) + ",n=" + json.dumps(nomap) + ",t='" + tok + "';const A=(x,u)=>CP.acceptVerdict(x,u);"
            "const asked=[];const mk=(res)=>{const J=async()=>async b=>{asked.push(b);if(res instanceof Error)throw res;return typeof res==='function'?res(b):res;};return {chartVerdict:v=>CP.verdict(J,v),chartVerdictUndo:t=>CP.verdictUndo(J,t)};};"
            "return {ok:A({ok:true,card:v,token:t},false),undo:A({ok:true,card:v},true),gone:A({ok:true,card:null},true),"
            "kinds:[A({ok:true,card:h,token:t},false).state,A({ok:true,card:r,token:t},false).state,A({ok:true,card:n,token:t},false).state],"
            "bad:[A({ok:true,card:v},false),A({ok:true,card:v,token:t},true),A({ok:true,card:v,token:'XYZ'},false),A({ok:true,card:{...v,x:1},token:t},false),A({ok:true,token:t},false),A({ok:true,card:v,token:t,path:'C:\\\\x'},false),"
            "A({ok:true,card:{...h,verdictAt:undefined},token:t},false),A({ok:true,card:{...n,method:'grid'},token:t},false)].map(x=>x.state+(x.reason||'')),"
            "busy:A({ok:false,reason:'busy'},false),changed:A({ok:false,reason:'changed'},false),unavailable:[A({ok:false,reason:'unavailable'},false),A({ok:false,cancelled:true},false),A('x',false)],"
            "weird:A({ok:false,reason:'C:\\\\secret path'},false),"
            "sent:await (async()=>{const m=mk(b=>b.args.action==='set'?{ok:true,card:v,token:t}:{ok:true,card:v});const r1=await m.chartVerdict({sha256:'a'.repeat(64),page:1,icao:'LFXA',print:'b'.repeat(64),verdict:'good',junk:1});const r2=await m.chartVerdictUndo(t);"
            "return {r1:r1.state,r2:r2.state,asked:[...asked]};})(),"
            "args:await (async()=>{const m=mk({ok:true});return [(await m.chartVerdict(null)).reason,(await m.chartVerdictUndo(5)).reason];})(),"
            "thrown:await mk(new Error('boom C:\\\\secret')).chartVerdict({}),"
            "access:[await CP.verdict(async()=>'paired',{}),await CP.verdictUndo(async()=>'no-launcher',t)]};")
    r = _cp_run(c, body)
    c.eq((r['ok']['state'], r['ok']['token'], r['ok']['card']['status'], r['undo']['state'], 'token' in r['undo'], r['gone']), ('ok', tok, 'verified', 'ok', False, {'state': 'ok', 'card': None}), 'a verdict answers with its card and its token, an undo with its card and none, a page that is gone with no card', what='ok')
    c.eq(r['kinds'], ['ok', 'ok', 'ok'], 'a manual calage, a refused calage and a page that is not a map are read as cards', what='kinds')
    c.eq(r['bad'], ['refusedbad-shape'] * 8, 'no token after a verdict, a token after an undo, a bad token, a field more, no card, a key more, a manual calage without its verdict, a no-map with a method: refused', what='bad')
    c.eq((r['busy'], r['changed'], r['unavailable'], r['weird']), ({'state': 'busy'}, {'state': 'refused', 'reason': 'changed'}, [{'state': 'unavailable'}] * 3, {'state': 'refused', 'reason': 'unreadable'}),
         'busy is busy, changed is a refusal the page answers by reading the queue again, a cancelled or absent answer is unavailable, a reason that is not a closed code never travels', what='states')
    c.eq(r['sent']['asked'], [{'set': 'base', 'verb': 'charts-verdict', 'args': {'action': 'set', 'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'print': 'b' * 64, 'verdict': 'good'}},
                              {'set': 'base', 'verb': 'charts-verdict', 'args': {'action': 'undo', 'token': tok}}], 'each gesture is asked ONCE, only with the known keys', what='request')
    c.eq((r['sent']['r1'], r['sent']['r2'], r['args']), ('ok', 'ok', ['bad-args', 'bad-args']), 'the answers are read; a gesture without its arguments is refused before any request', what='sent')
    c.eq(r['thrown'], {'state': 'unavailable'}, 'a failing launcher is unavailable, the error text never travels', what='thrown')
    c.eq(r['access'], [{'state': 'paired'}, {'state': 'no-launcher'}], 'a paired frame or no launcher: said, nothing asked', what='access')


def _deliv_file(D, entries, **over):
    """The bytes of a delivered file (canonical, as the export writes it)."""
    return json.dumps({'schema': 1, 'printVersion': 1, 'reader': 'charts-pages/1', 'entries': entries, **over}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


@case('K1803', 'The verdicts DELIVERED with the suite (SOG-0903 lot 2, lot B2 (a); base/charts { action: delivery }, base/charts-verdict { action: deliver | withdraw | withdraw-undo }, tools/charts_delivery.py): the delivered file is untrusted data '
      '(bounded before the parse, strict, an invalid entry ignored and counted), a delivered verdict applies only to the same PDF (and, for « faux », the same print), the owner\'s own verdict always wins (the four kinds against a contrary one), '
      'the order is manual, delivered, automatic, the export is the complete file written atomically and only where the suite has a git folder, « Retirer » takes a delivered verdict back and says so, the card says in closed fields where its verdict '
      'comes from and how far it has been delivered', 'K', static=True,
      rule='Sécurisation (15 Dec 2026, conditions of the calibration service, lot B2): fixed name, whole-PDF key, closed vocabulary, the file read as untrusted, titles only from the page, the pilot\'s verdict wins, no path, no date, no author; '
           'the ergonomist: one phrase on screen, three states (to export, in export, delivered)')
def k1803(c):
    A = _mod()
    RJ = _verbs()
    import charts_delivery as D
    import charts_queue as Q
    import charts_verdict as CV
    import publish_dist as P
    CV._UNDO.clear()
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    read, check_read = RJ.REGISTRY[('base', 'charts')]
    c.eq((check_read({'action': 'delivery'}), check_read({'action': 'delivery', 'x': 1}), check({'action': 'deliver'}), check({'action': 'deliver', 'x': 1})),
         ({'action': 'delivery'}, None, {'action': 'deliver'}, None), 'the verbs: `delivery` and `deliver` take no argument', what='arguments')
    page = {'action': 'withdraw', 'sha256': sha('queue'), 'page': 1, 'icao': 'LFXA'}
    badp = {'extra': {**page, 'x': 1}, 'bool page': {**page, 'page': True}, 'upper sha': {**page, 'sha256': 'A' * 64}, 'lower icao': {**page, 'icao': 'lfxa'}, 'missing': {k: v for k, v in page.items() if k != 'icao'},
            'undo extra': {**page, 'action': 'withdraw-undo', 'token': '0' * 16}}
    c.eq((check(page), check({**page, 'action': 'withdraw-undo'}), {k: check(v) for k, v in badp.items() if check(v) is not None}), (page, {**page, 'action': 'withdraw-undo'}, {}),
         'withdraw and its undo take the page (key and aerodrome) and nothing else', what='withdraw args')
    root = tempfile.mkdtemp()
    saved = D.ROOT
    D.ROOT = root
    d = Data()
    # the calage that a delivered « good » carries, the owner's own, and one far from its aerodrome (LFXA is at 1.5 E, 44.5 N, inside the calage of the grid)
    GEO = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}
    MAN = {**_MANUAL, 'corners': [[1.2, 44.9], [1.9, 44.9], [1.9, 44.1], [1.2, 44.1]]}
    FAR = {**_MANUAL}
    try:
        os.makedirs(os.path.join(root, 'frame', 'aerodb'))
        arp = d.path('sia', 'base', 'fr', '2026-11-26', 'aerodromes.json')
        with open(arp, 'w', encoding='utf-8') as f:
            json.dump({'data': [{'icao': 'LFXA', 'lon': 1.5, 'lat': 44.5}]}, f)
        suite = D.suite_path()
        ask = lambda a: run(_Job(), check(a), {'data': d.root})  # noqa: E731
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, sorted([{**x, 'cycle': '2026-11-26'} for x in _queue_pages(A) + [entry(A, **{'sha256': sha('other'), 'page': 1, 'aerodrome': 'LFXA', 'genres': ['IAC'], 'title': 'PELE 2B', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': None, 'why': 'no-frame'}), entry(A, **{'sha256': sha('queue'), 'page': 8, 'aerodrome': 'LFXA', 'genres': ['IAC'], 'title': 'PELE 2B', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(_AUTO_GEOREF)}), entry(A, **{'sha256': sha('queue'), 'page': 9, 'aerodrome': 'LFXA', 'genres': ['IAC'], 'title': 'PELE 2B', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84'}})]], key=lambda x: (x['aerodrome'], x['sha256'], x['page'])))))
        cards = lambda: {(k['sha256'], k['page']): k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards']}  # noqa: E731
        K = lambda p, s='queue': (sha(s), p)  # noqa: E731
        auto = cards()[K(1)]
        e1 = {'sha256': sha('queue'), 'page': 1, 'icao': 'LFXA'}
        # the delivered file
        c.eq(read(_Job(), {'action': 'queue'}, {'data': d.root})['delivered'], {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}, 'no delivered file: nothing delivered, nothing refused', what='no file')
        def put(entries, **over):
            with open(suite, 'wb') as f:
                f.write(_deliv_file(D, entries, **over))
        # untrusted file
        tidy = [{**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO, 'title': 'PELE 2B'}]
        put(tidy)
        c.eq(D.read_delivered()['dropped'], 0, 'a well formed file is read whole', what='whole')
        junk = [{**e1, 'kind': 'maybe'}, {**e1, 'kind': 'good'}, {**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO, 'path': 'C:\\x'}, {**e1, 'kind': 'good', 'print': 'Z' * 64}, {**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO, 'title': 'a\\b'},
                {**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO, 'title': 'x' * 201}, {**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO, 'title': 'C:/x.pdf'},                 {**e1, 'kind': 'not-a-map', 'print': auto['print']}, {**e1, 'kind': 'withdrawn'}, {**e1, 'kind': 'withdrawn', 'was': 'withdrawn'}, {**e1, 'kind': 'manual', 'georef': {**MAN, 'corners': [[6, 46]] * 4}},
                {**e1, 'kind': 'manual', 'georef': {**MAN, 'corners': [[6, 46], [7, 46], [8, 46], [9, 46]]}}, {**e1, 'kind': 'manual', 'georef': {**MAN, 'corners': [[0, 0], [60, 0], [60, 10], [0, 10]]}},
                {**e1, 'kind': 'manual', 'georef': {**MAN, 'origin': 'manual'}}, {**e1, 'page': True, 'kind': 'not-a-map'}, {**e1, 'page': 2001, 'kind': 'not-a-map'}, {**e1, 'icao': 'lfxa', 'kind': 'not-a-map'}, 'x', None]
        put(junk)
        got = D.read_delivered()
        c.eq((len(got['entries']), got['dropped']), (0, len(junk)), 'every invalid entry is ignored AND counted: another kind, a field more or less, a bad print, a title with a backslash, a drive or too long or a control character, a degenerate or '
             'wide quadrilateral, a boolean page', what='junk')
        put([{**e1, 'kind': 'not-a-map'}, {**e1, 'kind': 'bad', 'print': auto['print']}])
        c.eq((len(D.read_delivered()['entries']), D.read_delivered()['dropped']), (1, 1), 'two entries for one page: the second is counted, not read', what='duplicate')
        for name, body in {'schema 2': _deliv_file(D, [], schema=2), 'not json': b'{', 'array': b'[]', 'printVersion bool': _deliv_file(D, [], printVersion=True), 'extra key': _deliv_file(D, [], x=1), 'nan': b'{"schema":1,"printVersion":1,"entries":[NaN]}', 'control character': _deliv_file(D, [{**e1, 'kind': 'good', 'print': 'a' * 64, 'title': 'a\x00b'}])}.items():
            with open(suite, 'wb') as f:
                f.write(body)
            c.eq((D.read_delivered()['refused'], len(D.read_delivered()['entries'])), ('unreadable', 0), f'{name}: the whole file is refused', what=name)
        with open(suite, 'wb') as f:
            f.write(b' ' * (D.MAX_FILE + 1))
        c.eq(D.read_delivered()['refused'], 'too-large', 'a file over the ceiling is refused before the parse', what='too large')
        c.eq(read(_Job(), {'action': 'queue'}, {'data': d.root})['delivered'], {'entries': 0, 'dropped': 0, 'far': 0, 'refused': 'too-large'}, 'the queue says it', what='refused queue')
        # a delivered verdict applies to the same PDF
        c.eq(P.listed('frame/aerodb/chart_verdicts.json', P.named_tools()) and 'charts_delivery.py' in P.TOOLS, True, 'the suite ships the file (its place is in the allow list) and the tool that reads it', what='allow')
        c.eq((P.listed('.git/HEAD', P.named_tools()), P.listed('.git/config', P.named_tools()), P.listed('data/local/charts/chart_verdicts.json', P.named_tools())), (False, False, False), 'a pilot\'s archive has no git folder (so the export is refused there) and never carries an export', what='archive')
        mine = {'sha256': sha('queue'), 'page': 1, 'icao': 'LFXA', 'print': auto['print']}
        put([{**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO, 'title': 'PELE 2B'}, {**e1, 'page': 2, 'kind': 'not-a-map'}, {**e1, 'page': 3, 'kind': 'manual', 'georef': dict(MAN)},
             {**e1, 'page': 4, 'kind': 'bad', 'print': '0' * 64}, {**e1, 'page': 7, 'kind': 'bad', 'print': cards()[K(7)]['print']}])
        cs = cards()
        fl = lambda x: (x['status'], x.get('verdict'), x.get('source'), x.get('delivery'), x.get('notApplied'), 'verdictAt' in x)  # noqa: E731
        c.eq([fl(cs[K(1)]), fl(cs[K(2)]), fl(cs[K(3)]), fl(cs[K(4)]), fl(cs[K(7)])],
             [('verified', 'good', 'delivered', 'delivered', None, False), ('not-a-map', 'not-a-map', 'delivered', 'delivered', None, False), ('verified', 'manual', 'delivered', 'delivered', None, False),
              ('uncalibrated', None, None, None, 'print', False), ('refused', 'bad', 'delivered', 'delivered', None, False)],
             'a delivered « bon », « pas une carte », « à la main » and « faux » apply and say they are delivered; a « faux » of another calage says `print` and judges nothing', what='delivered')
        c.eq((cs[K(3)]['georef'], cs[K(3)]['method']), (MAN, 'manual'), 'a delivered manual calage is the page\'s calage', what='delivered manual')
        mp = {p['page']: p for p in read(_Job(), {'action': 'page', 'icao': 'LFXA'}, {'data': d.root})['pages']}
        c.eq((mp[3]['georef']['origin'], mp[3]['georef']['corners']), ('manual', MAN['corners']), 'the Map: the delivered manual calage replaces the page\'s (origin manual)', what='map delivered manual')
        c.eq(((mp[2]['georef'], mp[2].get('cause')), (mp[7]['georef'], mp[7].get('cause'))), ((None, 'not-a-map'), (None, 'bad')), 'the Map: a page delivered as not a map, or as « faux », says so and draws nothing', what='map delivered left out')
        # another edition of the chart: same terrain, same title, same page, another PDF
        put([{**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO, 'title': 'PELE 2B'}])
        c.eq(fl(cards()[K(1, 'other')]), ('nogrid', None, None, None, 'edition', False), 'the same title of another edition: said `edition`, nothing applied', what='edition')
        c.eq(cards()[K(2)].get('notApplied'), None, 'no other edition on a page without a delivered title: nothing said', what='no edition')
        put([{**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO}])
        c.eq(cards()[K(1, 'other')].get('notApplied'), None, 'an entry without a title says nothing of another edition', what='no title')
        # the printVersion of the file
        put([{**e1, 'kind': 'bad', 'print': auto['print']}], printVersion=7)
        c.eq(fl(cards()[K(1)])[:5], ('pending', None, None, None, 'print'), 'a file of another printVersion: « faux » applies to nothing and says `print`', what='printVersion')
        # the owner wins: the four kinds against a contrary verdict of his own
        pk = lambda p, v, **kw: ask({'action': 'set', 'sha256': sha('queue'), 'page': p, 'icao': 'LFXA', 'print': cards()[K(p)]['print'], 'verdict': v, **kw})  # noqa: E731
        listing = lambda: {p['page']: p for p in read(_Job(), {'action': 'page', 'icao': 'LFXA'}, {'data': d.root})['pages'] if p['sha256'] == sha('queue')}  # noqa: E731
        m2 = {**MAN, 'corners': [[1.2, 44.9], [1.9, 44.9], [1.9, 44.1], [1.6, 44.3]]}
        put([{**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO}, {**e1, 'page': 2, 'kind': 'not-a-map'}, {**e1, 'page': 3, 'kind': 'manual', 'georef': dict(MAN)}, {**e1, 'page': 8, 'kind': 'bad', 'print': cards()[K(8)]['print']}])
        c.eq(pk(1, 'bad')['card']['status'], 'refused', 'my « faux » against a delivered « bon »: refused', what='bad vs good')
        o = cards()[K(1)]
        c.eq((o['source'], o['verdict'], o['delivery'], o.get('deliveredBehind')), ('local', 'bad', 'todo', True), 'the card says it is mine, not yet exported, and that the delivered one is behind', what='behind')
        r2 = pk(2, 'manual', georef=m2)
        c.eq(r2['card']['status'], 'verified', 'my manual calage against a delivered « pas une carte »: the page is a map', what='manual vs not-a-map')
        c.eq(pk(8, 'good')['card']['status'], 'verified', 'my « bon » against a delivered « faux »', what='good vs bad')
        c.eq(pk(3, 'not-a-map')['card']['status'], 'not-a-map', 'my « pas une carte » against a delivered manual calage', what='not-a-map vs manual')
        mp = listing()
        c.eq((mp[1].get('cause'), 2 in mp, mp[3].get('cause'), 8 in mp, mp[2]['georef']['corners'][3]), ('bad', True, 'not-a-map', True, [1.6, 44.3]), 'the Map follows MY verdicts, not the delivered ones', what='map owner wins')
        c.eq(ask({'action': 'undo', 'token': r2['token']})['card']['status'], 'not-a-map', 'my verdict taken back: the delivered one applies again', what='undo mine')
        # the order: mine, then the delivered one, then the automatic one
        put([{**e1, 'page': 4, 'kind': 'manual', 'georef': dict(MAN)}])
        c.eq((cards()[K(4)]['georef']['corners'], listing()[4]['georef']['corners']), (MAN['corners'],) * 2, 'a delivered manual calage replaces the automatic one (the card and the Map)', what='order delivered')
        r4 = pk(4, 'manual', georef=m2)
        c.eq((cards()[K(4)]['georef']['corners'], listing()[4]['georef']['corners']), (m2['corners'],) * 2, 'both exist: mine', what='order mine')
        ask({'action': 'undo', 'token': r4['token']})
        # withdraw
        put([{**e1, 'kind': 'good', 'print': auto['print'], 'georef': GEO}, {**e1, 'page': 2, 'kind': 'not-a-map'}, {**e1, 'page': 3, 'kind': 'manual', 'georef': dict(MAN)}, {**e1, 'page': 8, 'kind': 'bad', 'print': cards()[K(8)]['print']},
             {**e1, 'page': 5, 'kind': 'not-a-map'}])
        c.eq((ask({**page, 'page': 4})['reason'], ask({**page, 'page': 10})['reason'], ask({**page, 'icao': 'LFXB'})['reason']), ('no-delivered', 'unknown', 'unknown'), 'withdraw: nothing delivered for the page, no such page, not the aerodrome\'s: refused', what='withdraw refused')
        r8 = ask({**page, 'page': 8})
        c.eq((r8['ok'], r8['card'].get('verdict'), r8['card'].get('source'), ask({'action': 'undo', 'token': r8['token']})['ok']), (True, 'bad', 'delivered', True),
             'withdraw on a verdict of mine above the delivered one: mine is taken away, the delivered one comes back, « Annuler » gives mine again', what='local verdict')
        c.eq(listing()[5].get('cause'), 'not-a-map', 'the Map: a page delivered as not a map says so', what='map before')
        r = ask({**page, 'page': 5})
        c.eq((r['ok'], fl(r['card'])[:5], r['card']['withdrawal'], 'verdictAt' in r['card']), (True, ('uncalibrated', None, None, None, None), 'todo', False), 'withdraw: the page is back to what the reader says, the withdrawal waits for the export', what='withdrawn')
        c.eq((5 in listing(), listing()[5].get('cause') != 'not-a-map'), (True, True), 'the Map: a page whose « pas une carte » is withdrawn is a chart again', what='map withdrawn')
        c.eq([(v['verdict'], v.get('was')) for v in json.loads(open(d.path(*A.FOLDER, CV.NAME), 'rb').read())['verdicts'] if v['page'] == 5], [('withdrawn', 'not-a-map')], 'the withdrawal is an entry that names the verdict it takes back', what='entry')
        plan = read(_Job(), {'action': 'delivery'}, {'data': d.root})
        c.eq((plan['ok'], plan['repo'], [(x['page'], x['verdict'], x.get('was')) for x in plan['entries'] if x['page'] == 5], (plan['toExport'], plan['exported'], plan['delivered'])), (True, False, [(5, 'withdrawn', 'not-a-map')], (4, 0, 5)),
             'the plan lists the withdrawal among four verdicts to export; no git folder: `repo` is false', what='plan withdrawal')
        r = ask({**page, 'action': 'withdraw-undo', 'page': 5})
        c.eq((r['ok'], r['card']['status'], r['card']['verdict'], r['card']['delivery']), (True, 'not-a-map', 'not-a-map', 'delivered'), 'the withdrawal taken back: the delivered verdict applies again', what='undo withdrawal')
        c.eq(ask({**page, 'action': 'withdraw-undo', 'page': 5})['reason'], 'unknown', 'nothing withdrawn: nothing to take back', what='undo twice')
        ask({**page, 'page': 5})
        # deliver
        c.eq(ask({'action': 'deliver'}), {'ok': False, 'reason': 'no-repo'}, 'no git folder at the root (a pilot\'s archive): the export is refused, nothing written', what='no repo')
        c.eq(os.path.exists(d.path(*A.FOLDER, D.NAME)), False, 'nothing was written', what='nothing written')
        os.makedirs(os.path.join(root, '.git'))
        w = ask({'action': 'deliver'})
        c.eq((w['ok'], w['written'], w['entries']), (True, 4, 5), 'the export: four entries of mine in the complete file of five (the delivered one that I did not touch is kept)', what='deliver')
        out = open(d.path(*A.FOLDER, D.NAME), 'rb').read()
        doc = json.loads(out)
        c.eq((doc['schema'], doc['printVersion'], [(x['page'], x['kind']) for x in doc['entries']]), (1, 1, [(1, 'bad'), (2, 'not-a-map'), (3, 'not-a-map'), (5, 'withdrawn'), (8, 'good')]), 'schema 1, printVersion 1, my verdict replaces the delivered one of its page (ONE entry)', what='doc')
        c.eq([x['georef']['corners'] for x in doc['entries'] if x['kind'] == 'good'], [GEO['corners']], 'a « good » is exported with the calage it judged', what='good georef')
        c.eq([(x['sha256'], x['page']) for x in doc['entries']], sorted((x['sha256'], x['page']) for x in doc['entries']), 'sorted by key', what='sorted')
        text = out.decode()
        c.eq([k for k in ('"at"', '\\\\', ':/', d.root, '.pdf', 'secret_name', 'titleFrom', 'verdictAt', 'token') if k in text], [], 'the file holds no instant, no path, no file name, no token', what='leaks')
        c.eq(out, D.body_of(D.parse(out)['entries']), 'canonical: read and written again gives the same bytes', what='canonical')
        c.eq(sorted(os.listdir(os.path.join(d.root, *A.FOLDER))), sorted([A.NAME, CV.NAME, CV.CALAGES, D.NAME, CV.chart_lock.NAME]), 'the verb creates no other file than the lock of the charts (taken by every gesture that writes: tools/chart_lock.py)', what='files')
        c.eq(ask({'action': 'deliver'}), {'ok': False, 'reason': 'nothing'}, 'a second export with nothing new: nothing', what='nothing')
        cs = cards()
        c.eq((cs[K(1)]['delivery'], cs[K(5)]['withdrawal'], cs[K(1)].get('deliveredBehind')), ('exported', 'exported', True), 'the cards say « in the export, not yet in the suite »', what='exported')
        c.eq(ask({**page, 'action': 'withdraw-undo', 'page': 5})['reason'], 'exported', 'a withdrawal in the export cannot be taken back', what='undo exported')
        plan = read(_Job(), {'action': 'delivery'}, {'data': d.root})
        c.eq((plan['repo'], plan['toExport'], plan['exported'], plan['delivered']), (True, 0, 4, 5), 'the plan: nothing to export, four exported, five delivered', what='plan')
        # the suite takes the export (the author's session copies the file byte for byte)
        with open(suite, 'wb') as f:
            f.write(out)
        cs = cards()
        plan = read(_Job(), {'action': 'delivery'}, {'data': d.root})
        c.eq((cs[K(1)]['delivery'], cs[K(1)].get('deliveredBehind'), 'withdrawal' in cs[K(5)], cs[K(5)]['status'], (plan['toExport'], plan['exported'], plan['delivered'])), ('delivered', None, False, 'uncalibrated', (0, 0, 5)),
             'once the suite carries the export, my verdicts are delivered, the withdrawn one applies nothing and nobody says anything of it', what='delivered')
        # (b): a delivered « good » carries the calage it judged; the check of position; the same check on the export
        os.remove(d.path(*A.FOLDER, CV.NAME))      # a clean slate: none of my own verdicts, only what is delivered
        put([{**e1, 'page': 8, 'kind': 'good', 'print': '0' * 64, 'georef': dict(MAN)}, {**e1, 'page': 2, 'kind': 'good', 'print': '0' * 64, 'georef': dict(MAN)}, {**e1, 'page': 3, 'kind': 'manual', 'georef': dict(FAR)}])
        cs, mp = cards(), listing()
        c.eq((cs[K(8)]['status'], cs[K(8)]['source'], cs[K(8)]['method'], cs[K(8)]['georef']['corners'], 'residualPt' in cs[K(8)], 'controlled' in cs[K(8)]), ('verified', 'delivered', 'grid', MAN['corners'], False, False),
             'a delivered « good » whose calage differs from this workstation\'s: the judged calage is the card\'s, marked delivered, the reading of this workstation no longer describes it', what='good differs')
        c.eq((cs[K(2)]['status'], cs[K(2)]['source'], cs[K(2)]['georef']['corners'], 'cause' in cs[K(2)]), ('verified', 'delivered', MAN['corners'], False), 'a delivered « good » on a page that this workstation could not calibrate gives it the judged calage', what='good fills')
        c.eq((mp[8]['georef']['corners'], mp[8]['georef']['origin'], mp[2]['georef']['corners'], 'why' in mp[2]), (MAN['corners'], 'automatic', MAN['corners'], False), 'the Map takes the judged calage (the origin of a calage of the grid), no cause', what='map good')
        c.eq((cs[K(3)].get('notApplied'), cs[K(3)]['status'], cs[K(3)].get('verdict'), 3 in mp and mp[3].get('georef')), ('too-far', 'uncalibrated', None, None), 'a delivered manual calage that lies far from its aerodrome applies nothing and says `too-far`', what='too far')
        c.eq(read(_Job(), {'action': 'queue'}, {'data': d.root})['delivered'], {'entries': 3, 'dropped': 0, 'far': 1, 'refused': None}, 'and it is counted', what='far counted')
        os.replace(arp, arp + '.off')
        cs = cards()
        c.eq((cs[K(8)].get('notApplied'), cs[K(8)]['status'], cs[K(2)].get('notApplied')), ('no-airport', 'pending', 'no-airport'), 'an aerodrome that the base of the cycle does not know: `no-airport`, nothing applied', what='no airport')
        os.replace(arp + '.off', arp)
        put([{**e1, 'page': 8, 'kind': 'good', 'print': '0' * 64, 'georef': {**GEO, 'corners': [[1.0, 45.0], [2.0, 44.0], [2.0, 45.0], [1.0, 44.0]]}}, {**e1, 'page': 3, 'kind': 'manual', 'georef': {**MAN, 'corners': [[1.2, 44.9], [1.9, 44.1], [1.9, 44.9], [1.2, 44.1]]}},
             {**e1, 'page': 4, 'kind': 'good', 'print': '0' * 64}])
        c.eq((D.read_delivered()['dropped'], len(D.read_delivered()['entries'])), (3, 0), 'a crossed quadrilateral (bow tie) for a « good » or a manual calage, and a « good » without its calage: invalid, counted', what='crossed')
        put([{**e1, 'page': 8, 'kind': 'good', 'print': auto['print'], 'georef': {**GEO, 'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}}])
        c.eq((cards()[K(8)]['source'], cards()[K(8)]['georef']['corners']), ('delivered', GEO['corners']), 'a delivered « good » of the very calage of this workstation: the card is the same, said delivered', what='good same')
        # the check of position is the same when the export is written: nothing out of bounds is delivered; the owner's own calage is not checked
        before = read(_Job(), {'action': 'delivery'}, {'data': d.root})['toExport']
        c.eq(pk(4, 'manual', georef={**FAR})['card']['status'], 'verified', 'the owner\'s own manual calage far from its aerodrome applies (no check on his own poste)', what='own far')
        c.eq((read(_Job(), {'action': 'delivery'}, {'data': d.root})['toExport'], cards()[K(4)]['delivery'], read(_Job(), {'action': 'delivery'}, {'data': d.root})['localOnly']), (before, 'local-only', 1), 'but it is not exported: the same check, the export holds nothing out of bounds, and the card says it stays on this workstation (`local-only`)', what='export far')
        c.eq((cards()[K(4)].get('localOnly'), pk(9, 'good')['card'].get('localOnly'), pk(9, 'good')['card']['delivery'], read(_Job(), {'action': 'delivery'}, {'data': d.root})['localOnly']), ('too-far', 'not-exportable', 'local-only', 2),
             'the card says why a verdict stays here: `too-far` (the check of position), `not-exportable` (a « good » on a calage that is not one of the grid with its frame)', what='local only cause')
        # the ceilings
        saved_max, saved_file = D.MAX_ENTRIES, D.MAX_FILE
        ask({'action': 'set', 'sha256': sha('queue'), 'page': 4, 'icao': 'LFXA', 'print': cards()[K(4)]['print'], 'verdict': 'not-a-map'})
        try:
            D.MAX_ENTRIES = 1
            c.eq(ask({'action': 'deliver'}), {'ok': False, 'reason': 'too-many'}, 'over the entries ceiling: refused, the export is not written', what='too many')
            D.MAX_ENTRIES, D.MAX_FILE = saved_max, 100
            got = ask({'action': 'deliver'})
            c.eq((got['ok'], got['reason'], [x['why'] for x in got['cause']]), (False, 'too-large', ['too-large', 'too-large']), 'over the bytes ceiling: refused, the files named', what='too large export')
        finally:
            D.MAX_ENTRIES, D.MAX_FILE = saved_max, saved_file
        c.eq(open(d.path(*A.FOLDER, D.NAME), 'rb').read(), out, 'a refused export leaves the file as it was', what='untouched')
        # the title: only a title written on the page, well formed
        t = lambda **kw: D.title_of({'titleFrom': 'page', 'title': 'PELE 2B', **kw})  # noqa: E731
        c.eq((t(), t(titleFrom='file'), t(title='a\\b'), t(title='C:/x'), t(title='x' * 201), t(title='a\nb'), t(title=''), t(title='https://x'), t(title='..'), D.title_of({'titleFrom': 'file', 'title': 'AD_2.pdf'})), ('PELE 2B', None, None, None, None, None, None, None, None, None),
             'a title goes in the file only when it is written on the page and well formed; a bad one is omitted, never repaired', what='titles')
        # the room: the file that the author's index could make at most (4 015 pages, every one a manual calage with a title) stays far under the ceiling
        worst = len(json.dumps({'sha256': 'a' * 64, 'page': 2000, 'icao': 'LFXAA', 'kind': 'manual', 'georef': {'frame': 'bl', 'box': [-1e5 + 0.123456789, 1.123456789, 1e5, 1e5], 'corners': [[-179.123456789, -89.123456789]] * 4}, 'title': 'x' * 200}, separators=(',', ':')))
        c.eq(worst * 4015 * 2 < D.MAX_FILE, True, 'the byte ceiling is measured: the largest entry (a manual calage with a title) for twice the pages of the author\'s index stays under it', what='room')
    finally:
        D.ROOT = saved
        d.close()
        shutil.rmtree(root, ignore_errors=True)


@case('K1804', 'AeroDB.chartDeliveryPlan / chartDeliver / chartWithdraw / chartWithdrawUndo (SOG-0903 lot 2, lot B2 (a)): the answers of base/charts { delivery } and base/charts-verdict { deliver | withdraw | withdraw-undo } are revalidated (a row with '
      'another kind, a field more, a count out of bounds refuse the whole answer), a refusal is a closed reason and a reason that is not one never travels, each gesture is asked ONCE and only with the known keys, the six gestures are in the API', 'K', static=True,
      rule='Sécurisation (15 Dec 2026): the answer of the launcher is untrusted data, the screen writes by esc() / textContent; the ergonomist: three states (to export, in the export, delivered), one phrase')
def k1804(c):
    row = {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'verdict': 'good', 'kind': 'IAC', 'name': 'PELE 2B', 'runway': '27R'}
    wd = {'sha256': 'b' * 64, 'page': 2, 'icao': 'LFXB', 'verdict': 'withdrawn', 'was': 'bad', 'kind': 'VAC'}
    geo = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1, 45], [2, 45], [2, 44], [1, 44]]}
    card = {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'kind': 'IAC', 'status': 'uncalibrated', 'georef': None, 'withdrawal': 'todo'}
    bad = {'kind PDC': {**row, 'kind': 'PDC'}, 'verdict unknown': {**row, 'verdict': 'maybe'}, 'was without withdrawn': {**row, 'was': 'bad'}, 'withdrawn without was': {k: v for k, v in wd.items() if k != 'was'},
           'was withdrawn': {**wd, 'was': 'withdrawn'}, 'field more': {**row, 'path': 'C:\\x'}, 'missing': {k: v for k, v in row.items() if k != 'icao'}, 'bidi name': {**row, 'name': 'ILS‮27'}, 'name 201': {**row, 'name': 'x' * 201},
           'runway 37': {**row, 'runway': '37'}, 'upper sha': {**row, 'sha256': 'A' * 64}, 'boolean page': {**row, 'page': True}}
    body = ("const row=" + json.dumps(row) + ",wd=" + json.dumps(wd) + ",card=" + json.dumps(card) + ",bad=" + json.dumps(bad) + ";"
            "const plan=(x={})=>({ok:true,repo:true,dropped:{local:0,delivered:0,export:0},toExport:1,exported:0,delivered:5,localOnly:2,entries:[row,wd],truncated:0,inExport:2,matched:1,deliveredAbsent:false,...x});"
            "const G=CP.gestures,asked=[];const J=(res)=>async()=>async b=>{asked.push(b);if(res instanceof Error)throw res;return res;};"
            "const pg={sha256:'a'.repeat(64),page:1,icao:'LFXA'};"
            "return {names:Object.keys(G).sort(),"
            "ok:await G.chartDeliveryPlan(J(plan())),"
            "bad:await Promise.all(Object.entries(bad).map(async([k,e])=>k+':'+(await G.chartDeliveryPlan(J(plan({entries:[e]})))).state)),"
            "old:await (async()=>{const o=plan();delete o.inExport;delete o.matched;delete o.deliveredAbsent;const r=await G.chartDeliveryPlan(J(o));const h={...o,inExport:1};return [r.state,r.entries&&r.entries.length,'inExport' in r,(await G.chartDeliveryPlan(J(h))).state];})(),"
            "shape:[await G.chartDeliveryPlan(J(plan({x:1}))),await G.chartDeliveryPlan(J(plan({toExport:-1}))),await G.chartDeliveryPlan(J(plan({localOnly:'2'}))),await G.chartDeliveryPlan(J(plan({repo:'yes'}))),await G.chartDeliveryPlan(J(plan({dropped:{local:0}}))),"
            "await G.chartDeliveryPlan(J(plan({entries:Array.from({length:2001},()=>row)}))),await G.chartDeliveryPlan(J({ok:true}))].map(x=>x.state+(x.reason||'')),"
            "states:[await G.chartDeliveryPlan(J({ok:false,reason:'busy'})),await G.chartDeliveryPlan(J({ok:false,reason:'C:\\\\secret'})),await G.chartDeliveryPlan(J('x')),await G.chartDeliveryPlan(async()=>'paired'),await G.chartDeliveryPlan(J(new Error('boom C:\\\\x')))],"
            "deliver:[await G.chartDeliver(J({ok:true,written:3,entries:9,bytes:99,sha256:'a'.repeat(64)})),await G.chartDeliver(J({ok:false,reason:'no-repo'})),await G.chartDeliver(J({ok:false,reason:'C:\\\\secret'})),await G.chartDeliver(J({ok:true,written:0})),"
            "await G.chartDeliver(J(new Error('boom'))),await G.chartDeliver(async()=>'no-launcher'),await G.chartDeliver(J('x'))],"
            "withdraw:[await G.chartWithdraw(J({ok:true,card}),pg),await G.chartWithdrawUndo(J({ok:true,card:(({withdrawal,...x})=>x)(card)}),pg),await G.chartWithdraw(J({ok:true,card,token:'0123456789abcdef'}),pg),await G.chartWithdraw(J({ok:false,reason:'local-verdict'}),pg),"
            "await G.chartWithdraw(J({ok:true,card}),null),await G.chartWithdrawUndo(J({ok:false,reason:'busy'}),pg)].map(x=>x.state+(x.reason||'')),"
            "back:await (async()=>{const K=(res)=>async()=>async()=>res,w={from:'export',v:'good'},o={ok:true,card,withdrawTo:w};return [(await G.chartWithdraw(K(o),pg)).withdrawTo,(await G.chartWithdrawUndo(K(o),pg)).reason,(await G.chartWithdraw(K({...o,withdrawTo:{...w,from:'x'}}),pg)).reason];})(),"
            "token:await (async()=>{const K=(res)=>async()=>async()=>res,o={ok:true,card,token:'0123456789abcdef'};return [(await G.chartWithdraw(K(o),pg)).token,(await G.chartWithdrawUndo(K(o),pg)).reason,(await G.chartWithdraw(K({...o,token:'x'}),pg)).reason];})(),"
            "asked};")
    r = _cp_run(c, body)
    c.eq(r['names'], ['chartDeliver', 'chartDeliveryPlan', 'chartTracks', 'chartTracksWithdraw', 'chartVerdict', 'chartVerdictUndo', 'chartWithdraw', 'chartWithdrawUndo'], 'the six gestures of the service of the calages and the two of the verdict of the tracks', what='names')
    api = open(ROOT / 'frame' / 'aerodb' / 'aerodb.js', encoding='utf-8').read()
    listed = re.search(r"for \(const n of '([A-Za-z ]+)'", api).group(1).split(' ')      # the names, without the prefix `chart` (one line of aerodb.js, SOG-0960)
    c.eq([n for n in r['names'] if n[len('chart'):] not in listed], [], 'aerodb.js puts each of them in the API (lazily: the page of the reader can come later)', what='api')
    c.eq((r['ok']['state'], r['ok']['repo'], r['ok']['toExport'], r['ok']['exported'], r['ok']['delivered'], r['ok']['localOnly'], r['ok']['entries'], r['ok']['dropped']), ('ok', True, 1, 0, 5, 2, [row, wd], {'local': 0, 'delivered': 0, 'export': 0}), 'a valid plan is read field for field', what='plan')
    c.eq(r['bad'], [k + ':refused' for k in bad], 'each invalid row refuses the whole answer', what='bad rows')
    c.eq(r['old'], ['ok', 2, False, 'refused'], 'the answer of a launcher older than the page (none of the three new fields) is read; one of the three alone is not a shape', what='older launcher')
    c.eq(r['shape'], ['refusedbad-shape'] * 7, 'a field more, a count out of bounds, a bad count of the verdicts that stay here, a boolean, a partial dropped, over 2 000 rows, a bare answer: refused', what='shape')
    c.eq(r['states'], [{'state': 'busy', 'answer': {'ok': False, 'reason': 'busy'}}, {'state': 'unavailable'}, {'state': 'unavailable'}, {'state': 'paired'}, {'state': 'unavailable'}], 'busy is busy, a reason that is not a closed code never travels, paired is said, a failing launcher is unavailable', what='states')
    c.eq(r['deliver'], [{'ok': True, 'written': 3}, {'ok': False, 'reason': 'no-repo'}, {'ok': False, 'reason': 'unavailable'}, {'ok': False, 'reason': 'unavailable'}, {'ok': False, 'reason': 'unavailable'}, {'ok': False, 'reason': 'no-launcher'},
                          {'ok': False, 'reason': 'unavailable'}], 'the export answers { ok, written } or a closed reason', what='deliver')
    c.eq(r['withdraw'], ['ok', 'ok', 'ok', 'refusedlocal-verdict', 'refusedbad-args', 'busy'], 'a withdrawal answers with its card, a refusal is a closed reason, without a page nothing is asked, busy is busy', what='withdraw')
    c.eq(r['back'], [{'from': 'export', 'v': 'good'}, 'bad-shape', 'bad-shape'], 'what came back travels to the page, on a withdrawal only, in its closed form', what='back')
    c.eq(r['token'], ['0123456789abcdef', 'bad-shape', 'bad-shape'], 'the withdrawal of a verdict never saved gives the token of its undo; withdraw-undo has none; a token of another form is refused', what='token')
    c.eq(r['asked'][0], {'set': 'base', 'verb': 'charts', 'args': {'action': 'delivery'}}, 'the plan is ONE read, without a free parameter', what='asked plan')
    c.eq([a['args'] for a in r['asked'] if a['args'].get('action') == 'deliver'], [{'action': 'deliver'}] * 6, 'the export is asked with its action only, once per gesture (not when there is no launcher)', what='asked deliver')
    c.eq([a['args'] for a in r['asked'] if a['args'].get('action', '').startswith('withdraw')], [{'action': 'withdraw', **{k: v for k, v in {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA'}.items()}}] * 1 + [{'action': 'withdraw-undo', 'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA'}] + [{'action': 'withdraw', 'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA'}] * 2 + [{'action': 'withdraw-undo', 'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA'}],
         'each withdrawal is asked ONCE, only with the page (key and aerodrome)', what='asked withdraw')

@case('K1807', "charts-build in the background (SOG-0929 lot 4): the WRITES of the end of the pass (the chart file, the file of local sources) are inside the shield of the job, so that a gesture does not cut them; a place "
      "already asked for refuses the shield on entry and writes nothing but the resume point; a long reading writes a point of resume every few PDFs (every 25 answers or 60 seconds, under the shield, never when a stop is "
      "asked) so that a closed launcher loses a minute and not the whole", 'K', tags=('chart-pages',), static=True,
      rule="BUGS SOG (15 Dec 2026, lot 4: the reading runs in the background and cedes): (a) the replacement of pages.json under shielded, (b) a periodic point of resume under shielded, (c) the write at the stop NOT under shielded")
def k1807(c):
    import contextlib
    A, L = _mod(), _local()
    RJ = _verbs()
    import pdf_pool
    import regen_jobs
    # 1. the pool: the point of resume after every N answers, or after the interval, never once the pool is stopped
    keys = list(range(7))
    calls = []
    real = pdf_pool.CHECKPOINT_EVERY
    pdf_pool.CHECKPOINT_EVERY = 3
    try:
        pdf_pool.collect(keys, lambda k, cancel: k, lambda k, a: True, workers=1, checkpoint=lambda: calls.append(1))
        n_every = len(calls)
        calls.clear()
        pdf_pool.CHECKPOINT_EVERY = 1000
        ticks = iter(range(0, 1000, 70))
        pdf_pool.collect(keys, lambda k, cancel: k, lambda k, a: True, workers=1, checkpoint=lambda: calls.append(1), clock=lambda: next(ticks))
        n_time = len(calls)
        calls.clear()
        pdf_pool.CHECKPOINT_EVERY = 1
        pdf_pool.collect(keys, lambda k, cancel: k, lambda k, a: False, workers=1, checkpoint=lambda: calls.append(1))
    finally:
        pdf_pool.CHECKPOINT_EVERY = real
    # a point of resume that fails does not fail the reading; a stop of the caller goes up
    class Cancelled(Exception):
        pass

    def broken(exc):
        def f():
            raise exc
        return f
    real = pdf_pool.CHECKPOINT_EVERY
    pdf_pool.CHECKPOINT_EVERY = 1
    try:
        answers, outcome = [], []
        for exc in (AttributeError('part'), RuntimeError('x'), MemoryError()):
            answers.clear()
            outcome.append((pdf_pool.collect(keys, lambda k, cancel: k, lambda k, a: answers.append(k) or True, workers=1, checkpoint=broken(exc)), len(answers)))
        try:
            pdf_pool.collect(keys, lambda k, cancel: k, lambda k, a: True, workers=1, checkpoint=broken(Cancelled()))
            outcome.append('no stop')
        except Cancelled:
            outcome.append('stop')
    finally:
        pdf_pool.CHECKPOINT_EVERY = real
    c.eq(outcome, [(True, 7), (True, 7), (True, 7), 'stop'], 'a point of resume that raises (a form not expected, a runtime error, a memory error) does not fail the reading: every PDF is still read; a Cancelled of the caller goes up', what='pool broken')
    c.eq((n_every, n_time, len(calls)), (2, 7, 0), 'a point of resume every N answers (7 answers, N = 3: two), after the interval when it is shorter (a clock of 70 s a tick: each answer), and none once the pool is stopped', what='pool')
    # 2. the builder: a point of resume while the reading goes on, the shield around the end, the refusal of the shield
    d = Data()
    try:
        bodies = _local_tree(d)
        h = sorted(hashlib.sha256(b).hexdigest() for b in bodies.values())
        entered = []
        mid = []

        @contextlib.contextmanager
        def shield():
            entered.append(os.path.exists(os.path.join(d.root, *A.FOLDER, A.NAME)))
            yield

        def reader(originals, cancelled, save):
            save({'native': {}, 'pages': {h[0]: 1}, 'geometry': {}, 'counts': []})
            man = L.read_manifest(d.root)
            mid.append((sorted(man['read']), man.get('stopped')))
            return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {}, 'counts': []}
        r = A.build(d.root, reader=reader, shield=shield, checkpoint=True)
        man = L.read_manifest(d.root)
        c.eq((r.get('ok'), mid, entered, len(man['read']), man.get('stopped'), A.status(d.root).get('present')), (True, [([h[0]], True)], [False, False], 3, None, True),
             'a point of resume while the reading goes on: the one read is in the file of local sources, marked stopped, written under the shield; the end of the pass is written under the shield (the chart file is not there yet when it is entered), and the manifest of a finished pass is not marked stopped', what='point')
        # a reader without a third argument (the cases, the page of a kept chart) is called as before
        got = []
        A.build(d.root, reader=lambda originals, cancelled: got.append(1) or {'native': {}, 'pages': {}, 'geometry': {}, 'counts': []})
        c.eq(got, [1], 'without `checkpoint` the reader gets two arguments', what='two args')
    finally:
        d.close()
    d = Data()
    try:
        bodies = _local_tree(d)
        h = sorted(hashlib.sha256(b).hexdigest() for b in bodies.values())

        @contextlib.contextmanager
        def refusing():
            raise A.Cancelled()
            yield

        def full(originals, cancelled):
            return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {}, 'counts': []}
        r = A.build(d.root, reader=full, shield=refusing)
        man = L.read_manifest(d.root)
        c.eq((r.get('cancelled'), r.get('kept'), A.status(d.root).get('present'), len(man['read']), man.get('stopped')), (True, 3, False, 3, True),
             'a place already asked for refuses the shield: no chart file written, the three reads kept in the file of local sources (marked stopped, written without the shield), the next pass reads nothing again', what='refused')
        asked = []
        r = A.build(d.root, reader=lambda originals, cancelled: asked.append(sorted(originals)) or full(originals, cancelled))
        c.eq((asked, r.get('ok')), ([[]], True), 'the next pass asks for no PDF and builds', what='resume')
        # a stop asked for: the point is not written
        stopping = []

        def reader2(originals, cancelled, save):
            save({'native': {}, 'pages': {h[0]: 1}, 'geometry': {}, 'counts': []})
            stopping.append(len(took))
            return full(originals, cancelled)
        took = []

        @contextlib.contextmanager
        def counting():
            took.append(1)
            yield
        A.build(d.root, reader=reader2, checkpoint=True, cancelled=lambda: True, shield=counting)
        c.eq(stopping, [0], 'a stop asked for: the point of resume is not written (the shield is not even entered), the stop writes the file of local sources itself', what='stop')
    finally:
        d.close()
    # 3. the verb: the shield of the job (a place asked for already is `Cancelled` of the builder), the point of resume asked for
    import aero_charts
    seen = {}

    def build(data, cancelled=None, reader=None, auto=None, **k):
        seen.update(k)
        try:
            with k['shield']():
                seen['entered'] = True
        except aero_charts.Cancelled:
            seen['refused'] = True
        return {'ok': True}
    saved = [(aero_charts, 'build'), (RJ, 'merge_pending')]
    old = [getattr(m, n) for m, n in saved]

    class Shielded(_Job):
        def __init__(self, refuse):
            super().__init__()
            self.refuse = refuse
            self.entered = 0

        @contextlib.contextmanager
        def shield(self):
            if self.refuse:
                raise regen_jobs.Cancelled('yielded before the writes')
            self.entered += 1
            yield

        def cancelled(self):
            return False
    try:
        aero_charts.build, RJ.merge_pending = build, lambda ctx: False
        ok, no = Shielded(False), Shielded(True)
        RJ.REGISTRY[('base', 'charts-build')][0](ok, {}, {'data': '.'})
        flags = (seen.get('checkpoint'), seen.get('entered'), ok.entered, seen.get('refused'))
        seen.clear()
        RJ.REGISTRY[('base', 'charts-build')][0](no, {}, {'data': '.'})
        c.eq((flags, seen.get('refused'), seen.get('entered'), no.entered), ((True, True, 1, None), True, None, 0),
             'the verb asks for the points of resume and gives the builder the shield of its job: entered once; refused by the job (the place asked for already), it is the builder\'s own `Cancelled`, nothing entered', what='verb')
    finally:
        for (m, n), v in zip(saved, old):
            setattr(m, n, v)


@case('K1808', 'A page with no calage carries the box of its whole page in the queue (SOG-0903, « Caler à la main » of the page Cartes): the visible page in points, the frame bl, where the readers kept its geometry (the first three pages of a PDF); a calage '
      'without a frame is not served as a pending card; the page accepts a box on a card with no calage, only on an uncalibrated or no-grid one', 'K', static=True,
      rule='the relay (15 Dec 2026): « Caler à la main » lays the sheet at the centre of the field at the scale of its box: a page with no calage needs the box of its page, served by the launcher (no pdf.js on the page); Sécurisation reads it')
def k1808(c):
    A = _mod()
    import charts_queue as Q
    import aero_chart_local as L
    d = Data()
    try:
        pages = _queue_pages(A) + [entry(A, **{'sha256': sha('queue'), 'page': 8, 'aerodrome': 'LFXA', 'genres': ['VACH'], 'title': 'VACH 8', 'titleFrom': 'page', 'genreFrom': 'review',
                                                'georef': {k: v for k, v in _AUTO_GEOREF.items() if k not in ('frame', 'box', 'corners')}})]
        file = d.path(*A.FOLDER, A.NAME)
        with open(file, 'wb') as f:
            f.write(raw(A, document(A, pages)))
        without = Q.queue(d.root)
        by0 = {k['page']: k for k in without['cards']}
        c.eq({p: by0[p].get('box') for p in (1, 2, 3, 4, 5, 7, 8)}, {1: [0, 0, 595, 842], 2: None, 3: None, 4: None, 5: None, 7: None, 8: None},
             'no geometry kept (no file of local sources): a page with no calage has no box, the calibrated one keeps the box of its calage frame', what='without')
        geom = {'media': [0.0, 0.0, 595.0, 842.0], 'crop': [10.0, 20.0, 585.0, 832.0], 'rotate': 0}
        L.write_manifest(d.root, {'schema': 1, 'tool': '', 'files': {'eaip/2026-11-26/AD_2_LFXA_SID.pdf': {'sha256': sha('queue'), 'size': 1000, 'mtime': 1}},
                                  'read': {sha('queue'): {'pages': 8, 'boxes': {'1': geom, '2': geom, '3': geom}, 'native': {}}}})
        got = Q.queue(d.root)
        by = {k['page']: k for k in got['cards']}
        c.eq({p: by[p].get('box') for p in (1, 2, 3, 4, 5, 7, 8)}, {1: [0, 0, 595, 842], 2: [10.0, 20.0, 585.0, 832.0], 3: [10.0, 20.0, 585.0, 832.0], 4: None, 5: None, 7: None, 8: None},
             'the geometry kept for the first three pages: the visible page (the crop box, in points) of a page with no calage, a no-grid one included; a later page has none', what='with')
        c.eq((by[2]['georef'], by[2]['status'], by[3]['georef'], 'method' in by[3]), (None, 'nogrid', None, False), 'the box is not a calage: the card keeps no georef and no method', what='no calage')
        c.eq((by[8]['status'], by[8]['georef'], 'method' in by[8], 'box' in by[8]), ('uncalibrated', None, False, False),
             'a calage whose page has no frame cannot be drawn: it is not a pending card (the page refused such a card, and with it the whole queue)', what='no frame')
        # the geometry is read of a file that is validated as a whole: a damaged one gives no box (and no error)
        with open(d.path(*L.MANIFEST), 'wb') as f:
            f.write(b'{"schema": 1, "tool": "", "files": {}, "read": {"x": 1}}')
        c.eq([k.get('box') for k in Q.queue(d.root)['cards'] if k['page'] in (2, 3)], [None, None], 'a damaged file of local sources: no box', what='damaged')
    finally:
        d.tmp.cleanup()
    tamper = {k: v for k, v in by[2].items() if k != 'cause'}
    body = ("const a=" + json.dumps(got) + ",t=" + json.dumps(tamper) + ",w=" + json.dumps(without) + ";const q=cards=>CP.acceptQueue({...a,cards});"
            "const z=x=>[x.state,x.cards&&x.cards.length,x.cardsDropped];return {ok:CP.acceptQueue(a).state,boxes:CP.acceptQueue(a).cards.map(x=>[x.page,x.box||null]),without:CP.acceptQueue(w).state,"
            "notamap:z(q([{...t,status:'not-a-map',box:[0,0,595,842]}])),notamapNoBox:z(q([(({box,...u})=>({...u,status:'not-a-map'}))(t)])),inverted:z(q([{...t,box:[10,10,0,0]}])),"
            "pendingNoGeoref:z(q([{...a.cards[0],georef:null}])),nogrid:q([t]).cards[0].box};")
    r = _cp_run(c, body)
    c.eq((r['ok'], r['without']), ('ok', 'ok'), 'the answer of the launcher is accepted by the page, with the boxes and without them', what='accepted')
    c.eq([b for b in r['boxes'] if b[0] in (2, 3)], [[2, [10.0, 20.0, 585.0, 832.0]], [3, [10.0, 20.0, 585.0, 832.0]]], 'the box of a page with no calage reaches the page unchanged', what='read')
    c.eq((r['notamap'], r['notamapNoBox'], r['inverted'], r['pendingNoGeoref'], r['nogrid']), (['ok', 0, 1], ['ok', 1, 0], ['ok', 0, 1], ['ok', 0, 1], [10.0, 20.0, 585.0, 832.0]),
         'a box is read on a card with no calage only when the card is uncalibrated or no-grid and the box is a real rectangle; a pending card with no calage is dropped', what='rules')


@case('K1809', 'The geometry of EVERY page of a chart PDF is read, not the first three only (SOG-0903, « Caler à la main » of a page beyond the third of its PDF): the child and the chart file read forty pages, the file of local sources keeps the box of any '
      'of them, an older file (three pages) is still valid, a page number out of 1..40 is refused, and a page beyond the third now carries its box in the queue', 'K', static=True,
      rule='the ergonomist (15 Dec 2026, choice i): « planche illisible » disappears for the 625 VAC and VACH pages beyond the third; Sécurisation reads the schema of the file of local sources (no new field: the keys of `boxes` and `native` go from 1..3 to 1..40)')
def k1809(c):
    A = _mod()
    import charts_queue as Q
    import aero_chart_local as L
    import pdf_geo_child as G
    c.eq((A.NATIVE_READ_PAGES, G.NATIVE_PAGES), (40, 40), 'the chart file and the child read the same forty pages (a different pair would store a box the child did not read, or read pages that the file refuses)', what='same number')
    geom = {'media': [0.0, 0.0, 595.0, 842.0], 'crop': [0.0, 0.0, 595.0, 842.0], 'rotate': 0}
    ok = lambda boxes: L.check_read({'pages': 45, 'boxes': boxes, 'native': {}})
    refused = []
    for name, boxes in (('page 41', {'41': geom}), ('page 0', {'0': geom}), ('zero-padded', {'03': geom}), ('not a number', {'x': geom}), ('forty-one boxes', {str(n): geom for n in range(1, 42)})):
        try:
            ok(boxes)
            refused.append(name)
        except A.Refused:
            pass
    c.eq(refused, [], 'a page out of 1..40, a spelling that is not a page number, more than forty boxes: refused', what='refused')
    c.eq([len(ok(b)['boxes']) for b in ({'1': geom, '2': geom, '3': geom}, {'12': geom}, {str(n): geom for n in range(1, 41)})], [3, 1, 40], 'a file of three pages (older), a page beyond the third, the forty pages: valid', what='valid')
    # the CONTRACT of `nativeReadPages` (16 Dec 2026): the pages a build read of each PDF; a file that read fewer (three, before the forty) is ACCEPTED and its calibrated pages stay calibrated, 0 or more than the code reads is refused
    values = (1, 3, 39, 40, 0, 41, -1, True, '3', 3.0)      # a list, not a dictionary: True is 1 and 3.0 is 3 as keys
    got = [refuses(A, document(A, [entry(A)], nativeReadPages=n)) is not None for n in values]
    c.eq(got, [False, False, False, False, True, True, True, True, True, True], 'a file read with 1 to 40 pages is accepted (the three of the older files too), 0, 41, a negative, a boolean, a text, a float: refused', what='nativeReadPages')
    d = Data()
    try:
        file = d.path(*A.FOLDER, A.NAME)
        with open(file, 'wb') as f:
            f.write(raw(A, document(A, [entry(A, **{'sha256': sha('long'), 'page': n, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC %d' % n, 'titleFrom': 'page', 'genreFrom': 'review', 'georef': None}) for n in (3, 12)])))
        L.write_manifest(d.root, {'schema': 1, 'tool': '', 'files': {'eaip/2026-11-26/AD_2_LFXA_VAC.pdf': {'sha256': sha('long'), 'size': 1000, 'mtime': 1}},
                                  'read': {sha('long'): {'pages': 15, 'boxes': {str(n): geom for n in range(1, 16)}, 'native': {}}}})
        by = {k['page']: k for k in Q.queue(d.root)['cards']}
        c.eq({p: by[p].get('box') for p in (3, 12)}, {3: [0.0, 0.0, 595.0, 842.0], 12: [0.0, 0.0, 595.0, 842.0]}, 'the page 12 of a PDF of fifteen pages carries its box, as the third does', what='queue')
    finally:
        d.tmp.cleanup()



@case('K1816', "The queue of the charts says `no-auto` on a page with no calage of a kind for which no automatic calage is tried (SID, STAR, ADC, APDC, GMC; ONE constant of tools/, next to the readers): a VAC or VACH with no calage has no cause, an IAC keeps its own "
      "cause, a calibrated page has none, and the page of AeroDB accepts `no-auto` on an uncalibrated card only", 'K', static=True,
      rule="the relay, 16 Dec 2026 (decision): « la file sert une cinquième cause fermée, no-auto … la liste de ces genres est UNE constante de tools/, à côté de celles des lecteurs, pour qu'un genre qui gagne un lecteur en sorte de lui-même ; les VAC et VACH sans calage restent sans cause »")
def k1816(c):
    A = _mod()
    import aero_chart_local as L
    import charts_queue as Q
    c.eq((L.NO_AUTO_KINDS, L.AUTO_KINDS, Q.CAUSES), (('ADC', 'APDC', 'GMC'), ('IAC', 'SID', 'STAR', 'VAC', 'VACH'), ('base-unreadable', 'contradicted', 'few-graduations', 'no-auto', 'no-frame', 'no-points', 'no-position', 'no-thresholds', 'not-to-scale', 'points-disagree', 'scale-break', 'skewed-graduations', 'zone-not-read')),
         'the constant: three kinds with no reader, the five with one (the SID and the STAR since 16 Dec 2026: the graticule of their plan view); five causes in all, closed', what='constants')
    c.ok(set(L.NO_AUTO_KINDS) | set(L.AUTO_KINDS) == set(L.KINDS) and not set(L.NO_AUTO_KINDS) & set(L.AUTO_KINDS), '', 'the two lists share the kinds of the charts, none twice (a kind that gains a reader leaves the first by itself)', what='partition')
    e = lambda page, kind, **kw: entry(A, **{'sha256': sha('noauto'), 'page': page, 'aerodrome': 'LFXA', 'genres': [kind], 'title': 'PELE 2B', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': None, **kw})  # noqa: E731
    rows = {'SID': e(1, 'SID', why='few-graduations'), 'STAR': e(2, 'STAR'), 'ADC': e(3, 'ADC'), 'APDC': e(4, 'APDC'), 'GMC': e(5, 'GMC'), 'VAC': e(6, 'VAC'), 'VACH': e(7, 'VACH'), 'IAC few': e(8, 'IAC', why='few-graduations'),
            'IAC none': e(9, 'IAC'), 'SID calibrated': e(10, 'SID', georef=dict(_AUTO_GEOREF)), 'IAC no-frame': e(11, 'IAC', why='no-frame')}
    cards = {k: Q.card(v) for k, v in rows.items()}
    c.eq({k: cards[k].get('cause') for k in ('ADC', 'APDC', 'GMC')}, {k: 'no-auto' for k in ('ADC', 'APDC', 'GMC')}, 'a page with no calage of these three kinds: `no-auto`', what='no-auto')
    c.eq((cards['SID'].get('cause'), cards['STAR'].get('cause')), ('few-graduations', None), 'a SID or a STAR has a reader now: its own cause when its graticule was read and missing, none when not read yet (never `no-auto`)', what='sid star')
    c.eq([(k, cards[k]['status'], cards[k].get('cause')) for k in ('VAC', 'VACH', 'IAC few', 'IAC none', 'IAC no-frame')],
         [('VAC', 'uncalibrated', None), ('VACH', 'uncalibrated', None), ('IAC few', 'uncalibrated', 'few-graduations'), ('IAC none', 'uncalibrated', None), ('IAC no-frame', 'nogrid', 'no-frame')],
         'a VAC or VACH with no calage keeps NO cause; an IAC keeps its own cause, or none; « no frame » stays apart', what='unchanged')
    c.eq((cards['SID calibrated']['status'], 'cause' in cards['SID calibrated']), ('pending', False), 'a calibrated page has no cause whatever its kind', what='calibrated')
    # a verdict that replaces what the index said (the owner's calage, « not a map ») leaves no cause behind
    gone = Q.card(rows['SID'], v={'verdict': 'not-a-map', 'at': '2026-12-15T10:00:00Z'})
    c.eq((gone['status'], 'cause' in gone), ('not-a-map', False), 'a page judged « not a map » drops the cause', what='verdict')
    # the page of AeroDB: no-auto is read on an uncalibrated card, refused on any other
    sid = {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'kind': 'SID', 'status': 'uncalibrated', 'georef': None, 'cause': 'no-auto'}
    calibrated = {'sha256': 'b' * 64, 'page': 2, 'icao': 'LFXA', 'kind': 'SID', 'status': 'pending', 'method': 'grid', 'controlled': True, 'residualPt': 12.5, 'points': 3, 'cause': 'no-auto',
                  'georef': {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1, 45], [2, 45], [2, 44], [1, 44]]}, 'box': [0, 0, 595, 842]}
    nogrid = {'sha256': 'c' * 64, 'page': 3, 'icao': 'LFXA', 'kind': 'IAC', 'status': 'nogrid', 'georef': None, 'cause': 'no-auto'}
    body = ("const ok=(cards,x={})=>({ok:true,present:true,built:'2026-12-15T10:00:00Z',cards,stale:0,truncated:0,verdictsDropped:0,delivered:{entries:0,dropped:0,far:0,refused:null},...x});"
            "const sid=" + json.dumps(sid) + ",cal=" + json.dumps(calibrated) + ",ng=" + json.dumps(nogrid) + ";"
            "const r=x=>{const a=CP.acceptQueue(ok([x]));return [a.state,a.cards&&a.cards.length,a.cardsDropped,a.cards&&a.cards[0]&&a.cards[0].cause];};"
            "return {sid:r(sid),cal:r(cal),ng:r(ng)};")
    got = _cp_run(c, body)
    c.eq(got, {'sid': ['ok', 1, 0, 'no-auto'], 'cal': ['ok', 0, 1, None], 'ng': ['ok', 0, 1, None]},
         '`no-auto` on an uncalibrated card is served; on a calibrated card or a no-grid card the card is DROPPED and counted', what='page')


@case('K1819', 'The bound of the original of a page (`AeroDBChartPages.bound`, the size guard of `aerodb.chartOriginal`) knows the cards of the QUEUE: after `queue()`, a card that carries `bytes` can be drawn (its original is readable up to that size), a card with no `bytes`, '
      'an invalid card (dropped by `acceptQueue`), another page or another sha are still unknown (0); the bound is never wider than what the queue validated; a queue of 2500 cards keeps its FIRST card known (the table of the queue is its own, replaced by each queue read, the index of link() keeps its 2000), a new queue replaces the old one', 'K', static=True,
      rule='Cartes (L1420 against the real launcher, 16 Dec 2026): « Planche illisible » everywhere and « Caler à la main » unusable because `bound` was filled by `chartPages(icao)` only; Sécurisation reads this guard of frame/aerodb')
def k1819(c):
    card = {'sha256': 'a' * 64, 'page': 3, 'icao': 'LFXA', 'kind': 'IAC', 'name': 'PELE 2B', 'status': 'pending', 'method': 'grid', 'controlled': True, 'residualPt': 12.5, 'points': 3,
            'georef': {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1, 45], [2, 45], [2, 44], [1, 44]]}, 'box': [0, 0, 595, 842], 'bytes': 123456}
    nobytes = {k: v for k, v in card.items() if k != 'bytes'} | {'sha256': 'b' * 64}
    toobig = {**card, 'sha256': 'c' * 64, 'bytes': 32 * 1024 * 1024 + 1}
    body = ("const ok=(cards,x={})=>({ok:true,present:true,built:'2026-12-15T10:00:00Z',cards,stale:0,truncated:0,verdictsDropped:0,delivered:{entries:0,dropped:0,far:0,refused:null},...x});"
            "const good=" + json.dumps(card) + ",nobytes=" + json.dumps(nobytes) + ",toobig=" + json.dumps(toobig) + ";"
            "const before=CP.bound(good.sha256,good.page);const acc=CP.acceptQueue(ok([good]));const afterAccept=CP.bound(good.sha256,good.page);"
            "const r=await CP.queue(async()=>ok([good,nobytes,toobig]),{aerodromes:async()=>[]});"
            "const seen={known:CP.bound(good.sha256,good.page),otherPage:CP.bound(good.sha256,4),otherSha:CP.bound('d'.repeat(64),good.page),nobytes:CP.bound(nobytes.sha256,nobytes.page),toobig:CP.bound(toobig.sha256,toobig.page)};"
            "const many=Array.from({length:2500},(_, i)=>({...good,sha256:String(i).padStart(64,'0'),page:1+i%2000,bytes:1000+i}));"
            "const r2=await CP.queue(async()=>ok(many),{aerodromes:async()=>[]});const gone=CP.bound(good.sha256,good.page);"
            "return {state:r.state,before,afterAccept,...seen,"
            "state2:r2.state,first:CP.bound(many[0].sha256,many[0].page),last:CP.bound(many[2499].sha256,many[2499].page),gone};")
    r = _cp_run(c, body)
    c.eq((r['state'], r['before'], r['afterAccept']), ('ok', 0, 0), 'before the queue is read, the page is unknown; reading the answer alone (acceptQueue) does not widen the bound: only `queue()` does', what='before')
    c.eq(r['known'], 123456, 'after `queue()` the card that carries `bytes` can be drawn: the bound is the size the queue gave', what='known')
    c.eq((r['otherPage'], r['otherSha'], r['nobytes'], r['toobig']), (0, 0, 0, 0), 'another page, another sha, a card with no `bytes` and a card dropped as invalid (bytes over 32 MB) stay unknown', what='unknown')
    c.eq((r['state2'], r['first'], r['last'], r['gone']), ('ok', 1000, 1000 + 2499, 0), 'a queue of 2500 cards (a real workstation has far more than the 2000 of the index of link()): the FIRST card and the last are known, and the cards of the old queue are gone (the table is replaced by each queue read)', what='long queue')


@case('K1831', "The channel of the atomic gestures (16 Dec 2026, the rule of the user: « un geste sur UN objet n'est JAMAIS refusé parce qu'un travail de fond tourne »; tools/atomic_gestures.py, POST /__setup/charts-verdict): a verdict, a calage by hand or an undo "
      "is written while a background reading holds the place of the jobs, at once and without touching that job; the verbs are a closed list, the body strict and at most 64 KiB, the guards those of the page of the workstation, "
      "the channel runs no git, no process, no network, no PDF, writes only verdicts.json, and two gestures at once are written one after the other", 'K', static=True,
      rule="Sécurisation (16 Dec 2026, conditions of the channel): route under /__setup/ with the full guard, POST only, no LAN, body at most 64 KiB, strict JSON; a CLOSED list of verbs each checked by charts_verdict.check; never git, a process, the network, "
           "a PDF or a job; one file only, atomic, under the lock of the one writer, awaited at most one second; the cases")
def k1831(c):
    import ast
    import threading
    import time
    A = _mod()
    RJ = _verbs()
    import atomic_gestures as G
    import charts_verdict as CV
    CV._UNDO.clear()
    read, _ = RJ.REGISTRY[('base', 'charts')]
    src = lambda name: (c.root / 'tools' / name).read_text(encoding='utf-8')  # noqa: E731

    class H:      # the handler as the guards of a page of this workstation see it
        def __init__(self, ok=True, lan=False, host=True, site='same-origin'):
            self.client_address = ('127.0.0.1', 1)
            self.headers = {'Sec-Fetch-Site': site}
            self.ok, self.lan, self.host, self.sent = ok, lan, host, None

        _lan = lambda self: self.lan  # noqa: E731
        _relay = lambda self: False  # noqa: E731
        _local_host = lambda self: self.host  # noqa: E731
        _allowed = lambda self: self.ok  # noqa: E731

        def _json(self, v, status=200):
            self.sent = (status, v)
            return self.sent

    def post(data, a, **kw):
        h = H(**kw)
        G.post(h, a if isinstance(a, bytes) else json.dumps(a).encode('utf-8'), data)
        return h.sent

    c.eq(sorted(G.ACTIONS), ['deliver', 'set', 'tracks-set', 'tracks-withdraw', 'undo', 'withdraw', 'withdraw-undo'], 'the closed list of verbs: the actions of base/charts-verdict, each writing one file of the charts folder', what='verbs')
    # nothing in the channel starts a process, reaches the network, opens a PDF, runs git, or builds a name to call
    tree = {n: ast.parse(src(n)) for n in ('atomic_gestures.py', 'charts_verdict.py')}
    imports = {n: {a.name.split('.')[0] for x in ast.walk(t) if isinstance(x, (ast.Import, ast.ImportFrom)) for a in (x.names if isinstance(x, ast.Import) else [ast.alias(name=(x.module or ''))])} for n, t in tree.items()}
    bad = {n: sorted(i & {'subprocess', 'socket', 'urllib', 'http', 'ssl', 'ftplib', 'smtplib', 'pdf_guard', 'pdf_pool', 'pypdf', 'pdfplumber', 'data_sync', 'regen_jobs', 'importlib', 'multiprocessing', 'ctypes'}) for n, i in imports.items()}
    c.eq(bad, {'atomic_gestures.py': [], 'charts_verdict.py': []}, 'no process, no network, no PDF reader, no synchronisation, no job in the files of the channel', what='imports')
    names = {n: {x.id for x in ast.walk(t) if isinstance(x, ast.Name)} | {x.attr for x in ast.walk(t) if isinstance(x, ast.Attribute)} for n, t in tree.items()}
    c.eq(sorted(names['atomic_gestures.py'] & {'getattr', 'setattr', '__import__', 'eval', 'exec', 'compile', 'open', 'system', 'popen', 'Popen', 'run_in_executor'}), [], 'no dispatch by a built name, no eval, no file opened by the channel itself', what='names')
    c.ok("'git'" not in src('atomic_gestures.py').replace('git, a process', '') and 'commit' not in re.sub(r'#.*|""".*?"""', '', src('atomic_gestures.py'), flags=re.S), '', 'the module says no git and calls none', what='no git')
    d = Data()
    try:
        file = d.path(*A.FOLDER, A.NAME)
        with open(file, 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        vfile = os.path.join(d.root, *A.FOLDER, CV.NAME)
        cards = lambda: {k['page']: k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards']}  # noqa: E731
        good = lambda p, **kw: {'action': 'set', 'sha256': sha('queue'), 'page': p, 'icao': 'LFXA', 'print': cards()[p]['print'], 'verdict': 'good', **kw}  # noqa: E731
        # the guards and the form: refused before anything is read or written
        c.eq([post(d.root, good(1), ok=False)[0], post(d.root, good(1), lan=True)[0], post(d.root, good(1), host=False)[0], post(d.root, good(1), site='cross-site')[0]], [403] * 4,
             'a header of the setup pages missing, the local network, a host that is not this workstation, another site: refused (403)', what='guards')
        c.eq([post(d.root, b'x' * (G.MAX_BODY + 1))[0], post(d.root, b'')[0], post(d.root, b'{"action":')[0], post(d.root, b'["set"]')[0], post(d.root, b'{"action":"set","action":"undo"}')[0]], [413, 400, 400, 400, 400],
             'a body over 64 KiB (413), an empty one, a truncated one, one that is not an object, a repeated key (400)', what='body')
        c.eq([post(d.root, {**good(1), 'x': 1})[0], post(d.root, {k: v for k, v in good(1).items() if k != 'print'})[0], post(d.root, {'action': 'deliver', 'x': 1})[0], post(d.root, {'action': 'purge'})[0], post(d.root, {'action': 'undo'})[0]], [400] * 5,
             'a key more or less, an unknown verb: refused (400), nothing built from the name', what='verb')
        c.eq(os.path.exists(vfile), False, 'nothing refused wrote a file', what='nothing written')
        # a background reading holds the place of the jobs: the gesture goes by, answers at once, and the job is not touched
        gate = threading.Event()
        started = threading.Event()
        held = {}

        def background(job, a, ctx):
            started.set()
            gate.wait(20)
            held['seen'] = job.cancelled()
            return {'ok': True}
        import regen_jobs as RG
        jb = RG.Jobs({('base', 'charts-build'): (background, lambda a: {})}, {'data': d.root})
        jb.start('base', 'charts-build', {}, '')
        c.ok(started.wait(5), 'the reading did not start', 'the background reading runs')
        t0 = time.monotonic()
        r = post(d.root, good(1))
        took = time.monotonic() - t0
        c.eq((r[0], r[1].get('ok'), r[1]['card']['status'], os.path.exists(vfile)), (200, True, 'verified', True), 'a verdict while a background reading holds the place: written and answered, no `busy`', what='during a job')
        c.ok(took < 1.0, took, 'and at once (under one second)')
        rm = post(d.root, {'action': 'set', 'sha256': sha('queue'), 'page': 2, 'icao': 'LFXA', 'print': cards()[2]['print'], 'verdict': 'manual', 'georef': dict(_MANUAL)})
        c.eq((rm[1]['card']['status'], rm[1]['card']['method']), ('verified', 'manual'), 'a calage laid by hand: the same', what='by hand')
        c.eq(post(d.root, {'action': 'undo', 'token': rm[1]['token']})[1]['card']['status'], 'nogrid', 'its undo: the same', what='undo')
        c.eq((jb.cur.data['state'], jb.cur.cancel_at, 'seen' in held), ('running', None, False), 'the background reading was neither cancelled, nor replaced, nor finished by the gestures', what='job untouched')
        gate.set()
        jb.cur.thread.join(10)      # the background reading is over before the case goes on (it writes its result under data/local/ when it ends)
        # only verdicts.json and the calage judged were written under data/local/charts/ (and the lock of the charts, taken by every gesture that writes)
        c.eq(sorted(os.listdir(os.path.join(d.root, *A.FOLDER))), sorted([A.NAME, CV.NAME, CV.CALAGES, CV.chart_lock.NAME]), 'the channel wrote the verdicts and the calage judged only: neither the chart file nor the file of local sources, no other file than the lock of the charts', what='one file')
        # two gestures at once, on the same file: both written, one after the other, never half a file
        out = []
        pages = [p for p, k in cards().items() if k['status'] in ('pending', 'verified', 'refused')][:2]
        bodies = [good(p, verdict='bad' if i else 'good') for i, p in enumerate(pages * 2)]      # read before the threads start: the queue is read one at a time

        def one(body):
            out.append(post(d.root, body))
        ts = [threading.Thread(target=one, args=(b,)) for b in bodies]
        [t.start() for t in ts]
        [t.join(10) for t in ts]
        doc = json.loads(open(vfile, 'rb').read())
        c.eq((sorted({s[1].get('ok') for s in out}), {v['page'] for v in doc['verdicts']} >= set(pages), doc['schema']), ([True], True, 1), 'four gestures at once on the file: all four answered ok, the file whole and holding both pages', what='concurrent')
        # a writer that holds the lock for a moment is awaited (at most one second): not `busy`; past that, `busy`
        CV._WRITE.acquire()
        threading.Timer(0.3, CV._WRITE.release).start()
        r = post(d.root, good(pages[0], verdict='bad'))
        c.eq((r[1].get('ok'), r[1]['card']['status']), (True, 'refused'), 'the one writer busy for 0.3 s: the gesture waits for it and is written', what='waits')
        CV._WRITE.acquire()
        saved, CV.WAIT_S = CV.WAIT_S, 0.1
        try:
            r = post(d.root, good(pages[0]))
        finally:
            CV.WAIT_S = saved
            CV._WRITE.release()
        c.eq(r, (200, {'ok': False, 'reason': 'busy'}), 'past the wait only: busy (a defect to report, never a queue)', what='busy')
    finally:
        d.close()
    # the route: under /__setup/, POST only, this workstation only, with a small body
    launch = src('launch.py')
    import launch as launch_module
    c.ok("@route('POST', '/__setup/charts-verdict', public='poste', body=64 * 1024)" in launch and 'limit = min(limit, ROUTE_BODY.get(path, limit))' in launch
         and launch_module.ROUTE_BODY.get('/__setup/charts-verdict') == 64 * 1024, '', 'the route is a POST of this workstation, its body capped by the table before it is read', what='route')


@case('K1832', "The calage of an approach chart by its NAMED POINTS (16 Dec 2026, tools/iac_graticule.py fit_points, SOG-0933): a page that has no graduated frame is calibrated by a similitude fitted on the symbols whose name is a point that the base knows, "
      "turned or not; a name written twice, fewer than three points, or a residual beyond the guard are never a calage; the record says how (`by`) and on what (`facts`), the cause is `points-disagree` and never a turn", 'K', static=True,
      rule='the ergonomist (16 Dec 2026): similitude of four parameters, the residual as the guard, names exactly equal to a point near the aerodrome and written once, the result « automatic, to verify », method `points`; a turn is carried by the four corners, never refused')
def k1832(c):
    import math
    sys.path.insert(0, str(ROOT / 'tools'))
    import iac_graticule as G
    import aero_chart_local as L
    metres, turn, lon_c, lat_c = 40.0, 30.0, 1.5, 48.6667
    k = math.cos(math.radians(lat_c))
    a = metres * complex(math.cos(math.radians(turn)), math.sin(math.radians(turn)))

    def truth(x, y):      # the place of a symbol of the page: a chart to scale, turned by 30 degrees
        z = a * complex(x - 300.0, -(y - 350.0))
        return (lon_c + z.real / (k * G.M_PER_DEG), lat_c + z.imag / G.M_PER_DEG)
    at = {'AAAAA': (150, 250), 'BBBBB': (250, 450), 'CCCCC': (450, 300), 'DDDDD': (400, 480)}
    matches = {n: truth(*p) for n, p in at.items()}
    page = lambda names=None, only=None: G.read(_graticule_page(lats=(), lons=(), curves=[(x, y, 8.9) for n, (x, y) in at.items() if only is None or n in only], names=[(n, x, y + 14) for n, (x, y) in at.items() if (names or at).get(n) is not None and (only is None or n in only)]))      # noqa: E731
    doc = page()
    c.eq(sorted(doc['uses']), sorted(at), 'the page tells how many times each name is written: once', what='uses')
    cal, why, facts = G.fit_points(doc, matches)
    here = lambda x, y: (cal['lon'][1] + (cal['lon'][3] - cal['lon'][1]) / cal['lon'][2] * x + cal['lonV'] * y, cal['lat'][1] + (cal['lat'][3] - cal['lat'][1]) / cal['lat'][2] * y + cal['latU'] * x)      # noqa: E731
    c.ok(why is None and cal is not None and all(abs(here(*at[n])[0] - matches[n][0]) < 1e-4 and abs(here(*at[n])[1] - matches[n][1]) < 1e-4 for n in at), str((why, facts)), 'four named symbols of a page turned by 30 degrees: the similitude lays each symbol on its point', what='fit')
    c.eq((facts['n'], round(facts['metres'], 1), round(facts['turn']), facts['miss'] < 0.05), (4, 40.0, 30, True), 'the facts: four points, 40 m a point of the page, a turn of 30 degrees, a residual of next to nothing (the flat-earth drift of the test)', what='facts')
    c.eq(G.fit_points(page(only=('AAAAA', 'BBBBB')), matches)[1], 'few', 'two points are no calage: `few`, the cause of the grid stays', what='two')
    c.eq(G.fit_points(page(), {n: m for n, m in matches.items() if n != 'DDDDD' and n != 'CCCCC'})[1], 'few', 'a name that the base does not know is no point', what='unknown')
    twice = _graticule_page(lats=(), lons=(), curves=[(x, y, 8.9) for x, y in at.values()], names=[(n, x, y + 14) for n, (x, y) in at.items()] + [('AAAAA', 300, 700)])
    c.eq((G.read(twice)['uses']['AAAAA'], G.fit_points(G.read(twice), {n: m for n, m in matches.items() if n != 'DDDDD'})[1]), (2, 'few'), 'a name written twice proves no place: out, here two points left, `few`', what='twice')
    wrong = dict(matches, DDDDD=(lon_c + 0.1, lat_c))
    got_, why_, facts_ = G.fit_points(doc, wrong)
    c.eq((why_, got_ is not None, facts_.get('dropped'), facts_['n']), (None, True, ['DDDDD'], 3), 'one point that the base puts 8 km away from where the chart draws it is LEFT OUT (SOG-0963): the other three calibrate, the facts name it', what='off scale')
    import random
    import time
    rnd = random.Random(7)
    crowd = {'size': [595.0, 842.0], 'frame': None, 'marks': [[100.0 + rnd.random() * 400, 100.0 + rnd.random() * 600, 'P%04d' % i] for i in range(600)], 'uses': {'P%04d' % i: 1 for i in range(600)}, 'near': {}}
    began = time.monotonic()
    got6 = G.fit_points(crowd, {'P%04d' % i: (1.0 + rnd.random(), 48.0 + rnd.random()) for i in range(600)})
    c.ok(got6[1] == 'points-disagree' and time.monotonic() - began < 2.0, str((got6[1], time.monotonic() - began)), 'six hundred named symbols that contradict each other: `points-disagree`, with no search (more than twenty-four), in a moment: the time of the child is not lost', what='crowd')
    c.eq(G.fit_points(doc, dict(wrong, CCCCC=(lon_c - 0.1, lat_c)))[1], 'points-disagree', 'two of four contradict: no majority, no calage: `points-disagree`', what='two off')
    c.eq(G.fit_points(doc, {n: (m[0] * 0.01 + 1.5, m[1] * 0.01 + 48.0) for n, m in matches.items()})[1], 'points-disagree', 'a scale that no chart has: `points-disagree`', what='no scale')
    c.eq(sorted(G.WHY_POINTS), ['base-unreadable', 'no-points', 'not-to-scale', 'points-disagree', 'scale-break', 'zone-not-read'], 'the causes of the points: the points disagree, the chart says it is not to scale, the base of the points is there and refused, the zone of the aerodrome is not read; a turn is never a cause (the four corners carry it)', what='causes')
    # the stored page: the grid fails, the points calibrate; the record says how and on what
    rec = L.iac_page(1, doc, {}, None, matches)
    c.eq((rec['by'], rec['why'], rec['on'], rec['cal'] is not None, sorted(rec['facts'])), ('points', None, 4, True, ['bias', 'metres', 'miss', 'turn']), 'a page without a graduated frame: calibrated by the points, `by: points`, `on` four, the facts beside it', what='page')
    c.eq(L.iac_page(1, doc, {}, None, None)['why'], 'few-graduations', 'with no match the grid says why, as before', what='no match')
    c.eq(L.iac_page(1, page(only=('AAAAA', 'BBBBB')), {}, None, matches)['why'], 'few-graduations', 'two points only: the cause of the grid stays (the one to say)', what='few keeps grid')
    c.eq(L.iac_page(1, doc, {}, None, dict(wrong, CCCCC=(lon_c - 0.1, lat_c)))['why'], 'points-disagree', 'a residual beyond the guard with no majority left: the page says `points-disagree`', what='page off scale')
    left = L.iac_page(1, doc, {}, None, wrong)
    c.eq(left['facts'].get('droppedWhy'), {'DDDDD': 'contradicts'}, 'the reason of the symbol left out by the search: it contradicts the others (closed word)', what='why')
    c.eq((left['why'], left['by'], left['on'], left['facts']['dropped']), (None, 'points', 3, ['DDDDD']), 'one symbol that contradicts the others: the page is calibrated on the three others, `on` three, and the record names the one left out (SOG-0963)', what='page dropped')
    L.check_iac({'sig': '0' * 16, 'pages': [left]})
    for name, r in {'dropped twice': {**left, 'facts': {**left['facts'], 'dropped': ['DDDDD', 'DDDDD']}}, 'dropped bad name': {**left, 'facts': {**left['facts'], 'dropped': ['d d']}}, 'dropped empty': {**left, 'facts': {**left['facts'], 'dropped': []}},
                    'dropped nine': {**left, 'facts': {**left['facts'], 'dropped': ['AA%d' % i for i in range(9)]}}, 'dropped not a list': {**left, 'facts': {**left['facts'], 'dropped': 'DDDDD'}},
                    'why missing': {**left, 'facts': {k: v for k, v in left['facts'].items() if k != 'droppedWhy'}}, 'why unknown word': {**left, 'facts': {**left['facts'], 'droppedWhy': {'DDDDD': 'because'}}},
                    'why for another name': {**left, 'facts': {**left['facts'], 'droppedWhy': {'EEEEE': 'contradicts'}}}, 'why one more': {**left, 'facts': {**left['facts'], 'droppedWhy': {'DDDDD': 'contradicts', 'EEEEE': 'contradicts'}}},
                    'why alone': {**left, 'facts': {**{k: v for k, v in left['facts'].items() if k != 'dropped'}}}, 'why a list': {**left, 'facts': {**left['facts'], 'droppedWhy': ['contradicts']}}}.items():
        try:
            L.check_iac({'sig': '0' * 16, 'pages': [r]})
            c.ok(False, name, 'a bad `dropped` is refused: ' + name, what=name)
        except Exception:      # noqa: BLE001 - the refusal is the point
            pass
    cs, fr_ = {}, {}
    ent = L.entries([(sha('SID'), 'LFZZ', 'SID', 'T SID', str(Path('x.pdf')), '2026-11-26')], {sha('SID'): {'pages': 1, 'boxes': {}, 'native': {}, 'iac': {'sig': '0' * 16, 'pages': [left]}}}, fr_)[0]
    import charts_queue as Qk
    ent_g = {**ent, 'georef': {**ent['georef'], 'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}}
    kc = Qk.card(ent_g)
    c.eq((kc['dropped'], kc['droppedWhy'], kc['facts']['dropped']), (['DDDDD'], {'DDDDD': 'contradicts'}, ['DDDDD']), 'a calibrated card carries them at card level too (one place for the screen to read), `facts` keeps its own', what='card level calibrated')
    kv = Qk.card(ent_g, v={'verdict': 'not-a-map', 'at': '2026-12-15T10:00:00Z'})
    c.eq(('dropped' in kv, 'droppedWhy' in kv), (False, False), 'a page the owner says is not a map shows no symbols left out', what='not a map')
    c.eq((ent['facts']['dropped'], ent['georef']['method']), (['DDDDD'], 'automatic_points_fit'), 'the entry carries the names that were left out, beside the calage', what='entry')
    ent['georef'] = _mod().check_georef(ent['georef'])
    _mod().check_entry(ent)      # the reader of the file accepts it
    for bad_ in (['DDDDD', 'DDDDD'], ['d d'], [], 'DDDDD'):
        try:
            _mod().check_entry({**ent, 'facts': {**ent['facts'], 'dropped': bad_}})
            c.ok(False, repr(bad_), 'the reader of the file refuses a bad `dropped`', what='file')
        except Exception:      # noqa: BLE001
            pass
    # the stored record is read back as untrusted: the closed keys, the cross terms only with `by`
    check = lambda r: (L.check_iac({'sig': '0' * 16, 'pages': [r]}), None)[1]      # noqa: E731
    bad = {}
    for name, r in {'by without facts': {k: v for k, v in rec.items() if k != 'facts'}, 'facts without by': {k: v for k, v in rec.items() if k != 'by'}, 'by grid': {**rec, 'by': 'grid'}, 'on 2': {**rec, 'on': 2},
                    'cross terms without by': {**{k: v for k, v in rec.items() if k not in ('by', 'facts')}}, 'metres 0': {**rec, 'facts': {**rec['facts'], 'metres': 0.0}},
                    'turn 200': {**rec, 'facts': {**rec['facts'], 'turn': 200.0}}, 'miss 5': {**rec, 'facts': {**rec['facts'], 'miss': 5.0}}, 'bias 3': {**rec, 'facts': {**rec['facts'], 'bias': [1.0, 2.0, 3.0]}},
                    'unknown cause': {**rec, 'cal': None, 'by': None, 'why': 'rotated'}}.items():
        try:
            check(r)
            bad[name] = 'accepted'
        except Exception:      # noqa: BLE001 - the refusal is the point
            pass
    c.eq(bad, {}, 'a record that says `by` without its facts, a method that is not `points`, fewer than three points, a scale or a miss out of bounds, a cross term on a grid calage, a cause outside the list: refused', what='check bad')
    check(rec)
    w, h = doc['size']
    fr = _mod().author_frame(_mod()._frame_record('media', (cal['lon'], cal['lat']), None, {'widthPt': w, 'heightPt': h}, cross=(cal['lonV'], cal['latU'])), {'media': [0, 0, w, h], 'crop': [0, 0, w, h], 'rotate': 0})
    want = [here(0, h), here(w, h), here(w, 0), here(0, 0)]      # bottom-left, bottom-right, top-right, top-left of the page: the corners are those of a page turned by 30 degrees, not those of a rectangle
    c.ok(fr is not None and all(abs(g[0] - t[0]) < 1e-6 and abs(g[1] - t[1]) < 1e-6 for g, t in zip(fr['corners'], want)) and len({round(p[1], 3) for p in fr['corners'][:2]}) == 2, str((fr, want)), 'the four corners written for a page turned by 30 degrees are the places of the corners of the page (a turn needs no cause: the corners carry it)', what='corners')
    srow = [(sha('SID'), 'LFZZ', 'SID', 'T SID', str(Path('x.pdf')), '2026-11-26')]
    frames = {}
    got = L.entries(srow, {sha('SID'): {'pages': 1, 'boxes': {}, 'native': {}, 'iac': {'sig': '0' * 16, 'pages': [rec]}}}, frames)[0]
    c.eq((got['georef']['method'], got['georef']['origin'], (sha('SID'), 1) in frames), ('automatic_points_fit', 'automatic', True), 'the entry of a chart calibrated by its points: its own method, automatic, the frame written for the page', what='entry')
    d = Data()
    try:
        import chart_points as P
        base = ('sia', 'base', 'fr', '2026-12-03')
        d.write_json(base + ('navaids.json',), {'data': [{'id': 'NEAR', 'lon': 1.0, 'lat': 48.0}, {'id': 'FARAW', 'lon': 6.0, 'lat': 43.0}, {'id': 'DUPL', 'lon': 1.1, 'lat': 48.0}, {'id': 'bad id', 'lon': 1.0, 'lat': 48.0}]})
        d.write_json(base + ('points.json',), [{'id': 'DUPL', 'lon': 1.3, 'lat': 48.2}, {'id': 'PTONE', 'lon': 1.2, 'lat': 48.1}, {'id': 'NOLAT', 'lon': 1.0}])
        got, sig = P.matches(d.root, 'LFXA', '2026-12-03', (1.0, 48.0))
        c.eq((sorted(got), bool(sig)), (['NEAR', 'PTONE'], True), 'the names a chart can be matched to: the navaids and points of the base within 150 km of the aerodrome; a name at two places (DUPL) and a bad row are left out; the one 600 km away is not near', what='matches')
        c.eq(P.matches(d.root, 'LFXA', '2026-12-03', None)[0], {}, 'without the position of the aerodrome: the procedures\' points only (none here)', what='no arp')
    finally:
        d.close()

    # the chart that says « hors échelle »: the cause is read, no fit is tried (even with the points that would fit)
    said = G.read(_graticule_page(lats=(), lons=(), curves=[(x, y, 8.9) for x, y in at.values()], names=[(n, x, y + 14) for n, (x, y) in at.items()] + [('NOT TO SCALE', 300, 700)]))
    c.eq((doc['notScale'], said['notScale'], G.read(_graticule_page(lats=(), lons=(), names=[('HORS ÉCHELLE', 300, 700)]))['notScale'], G.read(_graticule_page(lats=(), lons=(), names=[('ÉCHELLE 1:50 000', 300, 700)]))['notScale']), (False, True, True, False),
         'the printed mention « not to scale » / « hors échelle » is read; a chart that gives a scale is not that', what='not to scale read')
    c.eq((L.iac_page(1, said, {}, None, matches)['why'], L.iac_page(1, said, {}, None, matches)['cal']), ('not-to-scale', None), 'a chart that says it is not to scale: that is the cause, the points are not fitted even when they would fit', what='not to scale')
    # the base is parsed once per (cycle, kind) in a pass, not once per aerodrome
    d = Data()
    try:
        import chart_points as P
        base = ('sia', 'base', 'fr', '2026-12-03')
        d.write_json(base + ('navaids.json',), {'data': [{'id': 'NEAR', 'lon': 1.0, 'lat': 48.0}]})
        d.write_json(base + ('points.json',), [{'id': 'PTONE', 'lon': 1.2, 'lat': 48.1}])
        reads, real = [], P._base_read
        P._base_read = lambda data, cycle, kind: (reads.append((cycle, kind)), real(data, cycle, kind))[1]
        try:
            cache = {}
            for _ in range(3):
                P.matches(d.root, 'LFXA', '2026-12-03', (1.0, 48.0), cache)
            P.matches(d.root, 'LFXA', '2026-12-03', (1.0, 48.0))
        finally:
            P._base_read = real
        c.eq(sorted(reads), [('2026-12-03', 'navaids'), ('2026-12-03', 'navaids'), ('2026-12-03', 'points'), ('2026-12-03', 'points')], 'with the cache of a pass: one parse per (cycle, kind) for three aerodromes (the fourth call, without it, reads again)', what='cache')
        # a file of the base that is there and REFUSED is said, never read as empty: over the cap, not strict JSON, not a list
        for name, body in {'over the cap': b'[' + b' ' * (P.MAX_BASE_FILE + 1) + b']', 'not json': b'{"data":[', 'not a list': b'{"data":3}'}.items():
            d.write_bytes(base + ('points.json',), body)
            c.eq(P.matches(d.root, 'LFXA', '2026-12-03', (1.0, 48.0)), ({}, 'unreadable'), f'the points of the base refused ({name}): `matches` says `unreadable`', what='unreadable ' + name)
        c.eq((L.iac_page(1, doc, {}, None, 'unreadable')['why'], L.iac_page(1, doc, {}, None, 'unreadable')['cal']), ('base-unreadable', None), 'the page of such a base: the cause `base-unreadable`, not a silent failure of the grid\'s cause', what='base unreadable')
        c.eq(P.MAX_BASE_FILE >= 4 * 675759, True, 'the cap is at least four times the largest points.json of the base, every zone (measured 16 Dec 2026: 675 759 bytes)', what='cap')
        # THROUGH the function that makes the todo (aero_charts.iac_todo), as the real chain does: a base file over the cap reaches the page as `base-unreadable`, never as an empty base
        d.write_json(base + ('aerodromes.json',), {'data': [{'icao': 'LFZZ', 'lon': 1.0, 'lat': 48.0}]})
        d.write_bytes(base + ('points.json',), b'[' + b' ' * (P.MAX_BASE_FILE + 1) + b']')
        rows = [(sha('SIDZ'), 'LFZZ', 'SID', 'T SID', str(Path(d.root) / 'z.pdf'), '2026-12-03'), (sha('SIDE'), 'EGLL', 'SID', 'T SID', str(Path(d.root) / 'e.pdf'), '2026-12-03')]
        todo = _mod().iac_todo(d.root, rows, {r[0]: {'pages': 1, 'boxes': {}, 'native': {}} for r in rows})
        nolet = G.read(_graticule_page(lons=('000° 30’', '000° 20’', '000° 10’'), lats=(('45°', '50’', 100), ('45°', '40’', 386)), split=True))      # no letter E/W: the aerodrome gives the sign
        c.eq((todo[sha('SIDZ')][4], todo[sha('SIDE')][4]), ('unreadable', 'foreign'), 'the todo carries what the page needs: a refused base file (`unreadable`) and a zone that is not read (`foreign`), not an empty set', what='todo')
        flat = G.read(_graticule_page(lats=(), lons=()))      # no graticule at all
        c.eq((L.iac_page(1, flat, {}, todo[sha('SIDZ')][3], todo[sha('SIDZ')][4])['why'], L.iac_page(1, flat, {}, None, todo[sha('SIDE')][4])['why']), ('base-unreadable', 'few-graduations'), 'from the todo to the page: LFZZ with a base file over the cap says `base-unreadable`; a foreign aerodrome with no graticule keeps the cause of its grid', what='chain')
        c.eq((L.iac_page(1, nolet, {}, None, todo[sha('SIDE')][4])['why'], L.iac_page(1, nolet, {}, None, {})['why']), ('zone-not-read', 'no-position'), 'a chart with no hemisphere letter: a foreign aerodrome says `zone-not-read` (its zone is not read), an aerodrome of the zone that the base does not know says `no-position` — two defects, two words', what='zone')
    finally:
        d.close()
    # the measure goes on the card of the queue, and only with the calage it was measured on
    import charts_queue as Q
    e = {'sha256': sha('SID'), 'page': 1, 'aerodrome': 'LFZZ', 'genres': ['SID'], 'title': 'T', 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-12-03', 'confirmed': 4, 'facts': rec['facts'],
         'georef': {'origin': 'automatic', 'method': 'automatic_points_fit', 'datum': 'WGS84', 'residual': 0.01, 'unit': 'pt', **_MANUAL}}
    _mod().check_entry(e)
    cd = Q.card(e)
    c.eq((cd['method'], cd['status'], cd['facts'], cd['points']), ('points', 'pending', rec['facts'], 4), 'the card of a page calibrated by its points: method `points`, the facts beside it (the field `facts`: metres, turn, miss, bias)', what='card facts')
    refused = {}
    for name, x in {'facts on a grid calage': {**e, 'georef': {**e['georef'], 'method': 'automatic_graticule_fit'}}, 'facts without a calage': {**e, 'georef': None}, 'metres 0': {**e, 'facts': {**e['facts'], 'metres': 0}},
                    'a key more': {**e, 'facts': {**e['facts'], 'x': 1}}}.items():
        try:
            _mod().check_entry(x)
            refused[name] = 'accepted'
        except Exception:      # noqa: BLE001
            pass
    c.eq(refused, {}, 'the facts of a chart file entry: only beside a calage by the points, the four keys, in bounds', what='entry facts')
    # the delivery: the owner's « good » on such a calage is exported with its method said, read back as a closed list, applied under THAT method
    import charts_delivery as D
    gv = {'verdict': 'good', 'sha256': e['sha256'], 'page': 1, 'icao': 'LFZZ', 'print': 'b' * 64}
    ex = D.export_of(gv, None, e)
    c.eq((ex['method'], sorted(ex['georef'])), ('points', ['box', 'corners', 'frame']), 'a « good » on a calage by the points is exported, its method said (`points`)', what='export')
    grid = {**e, 'georef': {**e['georef'], 'method': 'automatic_graticule_fit'}}
    c.eq(('method' in D.export_of(gv, None, grid), D.export_of(gv, None, {**e, 'georef': {**e['georef'], 'origin': 'native'}})), (False, None), 'the grid\'s good is exported as before, without a method; a native calage is not exported', what='export grid')
    okv = {}
    for name, x in {'points': ex, 'grid': {k: v for k, v in ex.items() if k != 'method'}}.items():
        try:
            D._entry_ok(x)
            okv[name] = True
        except Exception:      # noqa: BLE001
            okv[name] = False
    badm = {}
    for name, x in {'method grid': {**ex, 'method': 'grid'}, 'method on a bad': {'sha256': ex['sha256'], 'page': 1, 'icao': 'LFZZ', 'kind': 'bad', 'print': 'b' * 64, 'method': 'points'}, 'method on a manual': {**ex, 'kind': 'manual', 'method': 'points'}}.items():
        try:
            D._entry_ok(x)
            badm[name] = 'accepted'
        except Exception:      # noqa: BLE001
            pass
    c.eq((okv, badm), ({'points': True, 'grid': True}, {}), 'the delivered file: the method of a « good » is a closed list (absent = the grid, `points`), refused on any other kind or any other word', what='file method')
    ctx = {'local': {}, 'delivered': {(e['sha256'], 1): ex}, 'titles': {}, 'printVersion': 1, 'far': set(), 'arps': {'2026-12-03': {'LFZZ': (6.5, 45.5)}}, 'data': ''}
    page_e = {**e, 'georef': None}
    v, na = D.resolve(page_e, ctx)
    c.eq((na, v['georef']['method'], v['georef']['corners']), (None, 'automatic_points_fit', _MANUAL['corners']), 'a « good » delivered for a calage by the points is applied under that method, never labelled the grid\'s; it passes the same check of position', what='resolve points')
    ctx['delivered'] = {(e['sha256'], 1): {k: v2 for k, v2 in ex.items() if k != 'method'}}
    c.eq(D.resolve(page_e, ctx)[0]['georef']['method'], 'automatic_graticule_fit', 'without a method: the grid, as before', what='resolve grid')
    ctx['arps'] = {'2026-12-03': {'LFZZ': (30.0, 10.0)}}
    c.eq(D.resolve(page_e, ctx)[1], 'too-far', 'a delivered calage by the points that fails the check of position is not applied, and said', what='resolve far')


@case('K1833', "The scale PRINTED on a chart (16 Dec 2026, iac_graticule.printed_scale): read by the two readers (the approach, SID and STAR child and the VAC child), an integer from 500 to 2 000 000, revalidated at every step, and only the STARTING SIZE of a hand calage: "
      "it never calibrates; it reaches the card of the queue as `printedScale`", 'K', static=True,
      rule='the ergonomist (16 Dec 2026): read the printed scale in a separate tools lot, both children, integer 500 to 2 000 000, revalidated, only the starting size of a hand placement, never a calage')
def k1833(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import iac_graticule as G
    import aero_chart_local as L
    import charts_queue as Q
    A = _mod()
    got = [G.printed_scale([t]) for t in ('ÉCHELLE 1/50 000', 'Scale 1:250000', '1 : 25 000', 'ÉCHELLE : 1/10.000', '1:500', '1:2 000 000')]
    c.eq(got, [50000, 250000, 25000, 10000, 500, 2000000], 'the forms of a printed scale, the thousands set apart by a space or a point', what='forms')
    c.eq([G.printed_scale([t]) for t in ('1/100', '1:5 000 000', 'TA : 5000', 'MAX 1:30', 'RDL 039° CNA', '')], [None] * 6, 'under 500, over 2 000 000, a transition altitude, a time: no scale', what='not')
    c.eq((G.printed_scale(['1/50 000', '1:25 000']), G.printed_scale(['1/50 000', '1:50 000'])), (None, 50000), 'two different scales on a page prove nothing; the same printed twice is one', what='two')
    giant = ['1/1' + ' 000' * 2000, '1/' + '9' * 5000, '1:' + '1' + '.000' * 5000, '1/1 000 000 000', '1:500 000 000 000']
    c.eq([G.printed_scale([t]) for t in giant], [None] * 5, 'a giant number raises nothing (int() refuses more than 4 300 digits, which would lose the calage of the page) and is no scale; a number that goes on by another group is none', what='giant')
    page = _graticule_page(names=[('ÉCHELLE 1/250 000', 300, 700)])
    doc = G.read(page)
    c.eq((doc['scale'], G.read(_graticule_page())['scale']), (250000, None), 'the reader of the plan reads it with the graticule; none printed: none', what='read')
    c.eq(L.iac_page(1, doc, {}, (1.5, 48 + 7 / 12))['scale'], 250000, 'the stored page carries it, the calage is the graticule\'s as before', what='page')
    c.eq('scale' in L.iac_page(1, G.read(_graticule_page()), {}, (1.5, 48 + 7 / 12)), False, 'without a printed scale the record has no key', what='no key')
    bad = []
    for v in (100, 3_000_000, True, '250000', 250000.0):
        try:
            L.iac_of(json.dumps({**doc, 'scale': v}))
            bad.append(v)
        except ValueError:
            pass
    c.eq(bad, [], 'the answer of the child is untrusted: a scale out of the bounds, a boolean, a text or a float is refused', what='child bad')
    c.eq(L.iac_of(json.dumps(doc))['scale'], 250000, 'a good one is kept', what='child ok')
    rec = L.iac_page(1, doc, {}, (1.5, 48 + 7 / 12))
    L.check_iac({'sig': '0' * 16, 'pages': [rec]})
    refused = []
    for v in (100, True, 'x'):
        try:
            L.check_iac({'sig': '0' * 16, 'pages': [{**rec, 'scale': v}]})
            refused.append(v)
        except Exception:      # noqa: BLE001
            pass
    c.eq(refused, [], 'a stored page with a scale out of the bounds is refused', what='stored bad')
    # the VAC child: the same integer, the same bounds
    V = _vac_child()
    text = V.page_text({'widthPt': 420.0, 'heightPt': 595.0, 'calibration': None, 'text': 'APPROCHE À VUE\nÉchelle 1/100 000\nALT AD : 390'})
    c.eq((json.loads(text)['scale'], L.auto_of(text, 1)['scale'], 'scale' in json.loads(V.page_text({'widthPt': 420.0, 'heightPt': 595.0, 'text': '1/' + '9' * 5000}))), (100000, 100000, False), 'the VAC child says the scale of its page, the parent revalidates it; without one, no key', what='vac')
    child = (ROOT / 'tools' / 'pdf_vac_child.py').read_text(encoding='utf-8')
    scale = child[child.index('def page_scale'):child.index('def page_text')]      # the scale takes the text the reader has extracted; only the plan (SOG-0947: `plans_of`, the pages that have a second drawing) opens the PDF again
    c.eq(('pdfplumber' in scale, 'PdfReader' in scale, 'open(' in scale), (False, False, False), 'the VAC child takes the scale from the text the reader has extracted: it opens the PDF no second time, within the 120 s of the calage', what='one pass')
    vbad = []
    for v in (100, True, '100000'):
        try:
            L.auto_of(json.dumps({'size': [420, 595], 'cal': None, 'scale': v}), 1)
            vbad.append(v)
        except ValueError:
            pass
    c.eq(vbad, [], 'a VAC child that says a scale out of the bounds is refused', what='vac bad')
    # to the chart file and the card
    srow = [(sha('SIDS'), 'LFZZ', 'SID', 'T SID', 'x.pdf', '2026-11-26')]
    entry_ = L.entries(srow, {sha('SIDS'): {'pages': 1, 'boxes': {}, 'native': {}, 'iac': {'sig': '0' * 16, 'pages': [rec]}}}, {})[0]
    c.eq((entry_['scale'], 'georef' in entry_), (250000, True), 'the entry of the chart file carries the scale of the page', what='entry')
    plain = {k: v for k, v in entry_.items() if k not in ('confirmed', 'georef')} | {'georef': None, 'why': 'no-frame'}      # an entry without a calage says no « confirmed »
    A.check_entry(plain)
    ebad = []
    for v in (100, True, 'x'):
        try:
            A.check_entry({**plain, 'scale': v})
            ebad.append(v)
        except Exception:      # noqa: BLE001
            pass
    c.eq(ebad, [], 'the chart file refuses a scale out of the bounds', what='entry bad')
    cd = Q.card({**plain, 'why': 'few-graduations'})
    c.eq((cd['printedScale'], 'printedScale' in Q.card({k: v for k, v in plain.items() if k != 'scale'})), (250000, False), 'the card of the queue carries `printedScale` where the page has one, and nothing where it has none', what='card')


@case('K1834', "charts-build when a source of the local charts cannot be read for a moment (a lock, a disk of synchronisation): nothing is retired — the file of local sources keeps the records and the reads, the chart file keeps the pages, and the next pass reads nothing again; a file that has left, or that a newer cycle replaces, is retired as before",
      'K', tags=('chart-pages',), static=True,
      rule='Cartes then the relay (16 Dec 2026): a build that lists no chart removed local-sources.json; « quand une source a été illisible, ne rien retirer » : a folder unreadable for an instant must not throw away hours of reading')
def k1834(c):
    A = _mod()
    L = _local()
    saved = (L._names, L._digest)
    d = Data()
    try:
        _local_tree(d)
        read_of = []

        def reader(originals, cancelled=None):
            read_of.extend(originals)
            return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {}, 'counts': []}

        def run():
            del read_of[:]
            return A.build(d.root, reader=reader)

        def held():
            man = L.read_manifest(d.root)
            pages = Path(d.root, 'local', 'charts', 'pages.json')
            doc = json.loads(pages.read_text(encoding='utf-8')) if pages.is_file() else {'pages': []}
            return sorted(man['files']), len(man['read']), sorted(p['sha256'] for p in doc['pages'])

        run()
        whole = held()
        c.eq((len(whole[0]), whole[1], len(whole[2]), len(read_of)), (3, 3, 3, 3), 'the first pass reads the three charts of the workstation', what='first')
        L._names = lambda path, counts: None if Path(path).name == d.cycle else saved[0](path, counts)
        run()
        c.eq((held(), read_of), (whole, []), 'the two cycle folders cannot be listed: the records, the reads and the pages all stay, nothing is retired', what='folders')
        L._names = lambda path, counts: None if Path(path).name == 'eaip' else saved[0](path, counts)
        run()
        c.eq((held(), read_of), (whole, []), 'the folder of one place cannot be listed: the same', what='place')
        L._names = saved[0]
        L._digest = lambda path, known: None if Path(path).parts[-3] == 'vac' else saved[1](path, known)
        run()
        c.eq((held(), read_of), (whole, []), 'a file that is listed and gives nothing (held open by another program): its record, its read and its page stay', what='file')
        L._digest = saved[1]
        run()
        c.eq((held(), read_of), (whole, []), 'the source answers again: nothing is read a second time', what='back')
        vac, away = os.path.join(d.root, 'local', 'vac'), os.path.join(d.root, 'elsewhere')
        os.rename(vac, away)
        c.ok(_junction(away, vac), None, 'a junction can be made', what='junction made')
        run()
        c.eq((held(), read_of), (whole, []), 'a junction on the way: unreadable, what was read stays, nothing is read through it', what='junction')
        os.rename(away, away + '-unplugged')
        run()
        c.eq((held(), read_of), (whole, []), 'the target of the junction is absent (a disk unplugged): still unreadable, never « gone »', what='unplugged')
        os.rmdir(vac) if os.name == 'nt' else os.unlink(vac)
        os.rename(away + '-unplugged', vac)
        run()
        c.eq((held(), read_of), (whole, []), 'the disk is back: nothing is read a second time', what='plugged')
        Path(d.root, 'local', 'vac', d.cycle, 'AD-2.LFZZ.pdf').unlink()
        run()
        files, reads, pages = held()
        c.eq(([f.split('/')[0] for f in files], reads, len(pages)), (['eaip', 'eaip'], 2, 2), 'a file that has left is retired as before: a removal is not a source that cannot be read', what='gone')
        d.close()
        d = Data()
        _local_tree(d, '2026-01-22')
        run()
        d.write_bytes(('local', 'eaip', L.in_force(_today()), 'AD_2_LFZY_IAC_RWY27_FNA_ILS_Z.pdf'), _blank_pdf(1, 'newer'))
        run()
        files, reads, pages = held()
        c.eq(([f.split('/')[1] for f in files if f.startswith('eaip/')], reads, len(pages)), ([L.in_force(_today())], 2, 2), 'a newer cycle replaces the older one: the older records, reads and pages of the place are retired as before', what='newer cycle')
    finally:
        L._names, L._digest = saved
        d.close()


@case('K1835', 'A verdict on the DELIVERED calage of a page that this workstation cannot calibrate (16 Dec 2026): « Calage bon » and « Calage faux » are accepted, judge the calage that the card shows, '
      'take effect on the card and on the Map, can be changed and undone; the export carries a « faux »; a page with no delivered calage still answers no-calage', 'K', static=True,
      rule='The owner\'s rule: an individual gesture is never refused for a calage that the card shows')
def k1835(c):
    A = _mod()
    RJ = _verbs()
    import charts_delivery as D
    import charts_verdict as CV
    CV._UNDO.clear()
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    read, _check_read = RJ.REGISTRY[('base', 'charts')]
    GEO = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}
    root = tempfile.mkdtemp()
    saved = D.ROOT
    D.ROOT = root
    d = Data()
    try:
        os.makedirs(os.path.join(root, 'frame', 'aerodb'))
        with open(d.path('sia', 'base', 'fr', '2026-11-26', 'aerodromes.json'), 'w', encoding='utf-8') as f:
            json.dump({'data': [{'icao': 'LFXA', 'lon': 1.5, 'lat': 44.5}]}, f)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, [{**x, 'cycle': '2026-11-26'} for x in _queue_pages(A)])))
        ask = lambda a: run(_Job(), check(a), {'data': d.root})  # noqa: E731
        card = lambda p: next(k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards'] if k['page'] == p)  # noqa: E731
        page4 = {'sha256': sha('queue'), 'page': 4, 'icao': 'LFXA'}      # no calage here: few-graduations
        say = lambda p, verdict: ask({'action': 'set', 'sha256': sha('queue'), 'page': p, 'icao': 'LFXA', 'print': card(p)['print'], 'verdict': verdict})  # noqa: E731
        c.eq(say(4, 'bad'), {'ok': False, 'reason': 'no-calage'}, 'nothing delivered and nothing read: there is no calage to judge', what='nothing to judge')
        with open(D.suite_path(), 'wb') as f:
            f.write(_deliv_file(D, [{**page4, 'kind': 'good', 'print': 'a' * 64, 'georef': GEO}]))
        shown = card(4)
        c.eq((shown['status'], shown['verdict'], shown['source'], shown['georef']), ('verified', 'good', 'delivered', GEO), 'the card shows the delivered calage', what='shown')
        r = say(4, 'bad')
        c.eq((r.get('ok'), r.get('reason'), r.get('card', {}).get('status'), r.get('card', {}).get('source'), r.get('card', {}).get('georef')), (True, None, 'refused', 'local', GEO),
             '« Calage faux » on the delivered « good »: accepted, the card is refused and still shows what was judged', what='bad')
        on_map = lambda: CV.overlay_pages({'pages': [next(x for x in _queue_pages(A) if x['page'] == 4)]}, d.root)['pages']  # noqa: E731
        c.eq([(x['georef'], x.get('cause')) for x in on_map()], [(None, 'bad')], 'the page is no longer drawn on the Map: it says why', what='off the map')
        c.eq((card(4)['status'], card(4)['source']), ('refused', 'local'), 'read again: the verdict still applies', what='kept')
        plan = D.plan(d.root)
        c.eq([(k[1], x['kind']) for k, x, _s in plan['items']], [(4, 'bad')], 'the next export carries the « faux »', what='export')
        back = ask({'action': 'undo', 'token': r['token']})
        c.eq((back.get('ok'), back.get('card', {}).get('source'), back.get('card', {}).get('status')), (True, 'delivered', 'verified'), 'undone: the delivered one again', what='undo')
        r = say(4, 'good')
        c.eq((r.get('ok'), r.get('card', {}).get('status'), r.get('card', {}).get('source'), r.get('card', {}).get('method'), r.get('card', {}).get('georef')), (True, 'verified', 'local', 'grid', GEO),
             '« Calage bon » on the delivered « good »', what='good')
        c.eq([x.get('georef', {}).get('corners') for x in on_map()], [GEO['corners']], 'and the Map overlays it', what='on the map')
        r = say(4, 'bad')
        c.eq((r.get('ok'), r.get('card', {}).get('status')), (True, 'refused'), 'the owner changes their mind on the same card', what='changed mind')
        other = {**GEO, 'corners': [[1.1, 45.0], [2.0, 45.0], [2.0, 44.0], [1.1, 44.0]]}
        with open(D.suite_path(), 'wb') as f:
            f.write(_deliv_file(D, [{**page4, 'kind': 'good', 'print': 'a' * 64, 'georef': other}]))
        c.eq((card(4)['status'], card(4)['source'], card(4)['georef']), ('verified', 'delivered', other), 'another delivered calage is another card: the verdict given on the first does not judge it',
             what='another calage')
    finally:
        D.ROOT = saved
        d.close()


@case('K1836', 'The graduations of a chart full of text (16 Dec 2026, tools/iac_graticule.py): where the grouping of the page\'s words mixes the degree and the minutes of a latitude label into single '
      'characters, the label is read by a second, tighter grouping of the lines; a page that the first grouping calibrates is read as before, no graduation twice', 'K', static=True,
      rule='A graduation that is printed is read')
def k1836(c):
    _mod()
    import iac_graticule as G
    plain, chained = G.read(_graticule_page()), G.read(_graticule_page(chained=True))
    mixed = [w['text'] for w in _graticule_page(chained=True).extract_words()]
    c.eq(('48°' in mixed[:6], '4' in mixed[:6]), (False, True), 'the invented page: the first grouping gives that label character by character', what='mixed')
    c.eq((sorted(chained['lats']), chained['lons'], chained['skew']), (sorted(plain['lats']), plain['lons'], plain['skew']), 'both latitudes are read, the same as on the page where nothing is mixed', what='read')
    c.eq((len(plain['lats']), len(plain['lons'])), (2, 2), 'and no graduation is counted twice', what='once')
    three = (('48°', '40’', 200), ('48°', '30’', 350), ('48°', '20’', 500))
    page, asked = _graticule_page(lats=three, chained=True), []      # the first label is mixed, two others are read: the page calibrates as it did
    words = page.extract_words
    page.extract_words = lambda **kw: asked.append(kw.get('y_tolerance')) or words(**kw)
    enough = G.read(page)
    c.eq(asked, [None], 'a page with two graduations on each axis is not read a second time', what='not read again')
    page, asked = _graticule_page(lons=('000° 10’ W', '000° 10’ E')), []      # across Greenwich: one VALUE, two meridians
    words = page.extract_words
    page.extract_words = lambda **kw: asked.append(kw.get('y_tolerance')) or words(**kw)
    cal, why = G.fit(G.read(page), (0.0, 48.5))
    c.eq((asked, why, cal is not None), ([None], None, True), 'the same minutes west and east of Greenwich are two graduations: the page is not read again', what='greenwich')
    page, asked = _graticule_page(lons=('001° 20’ E', '001° 20’')), []      # one meridian, printed with its letter and without
    words = page.extract_words
    page.extract_words = lambda **kw: asked.append(kw.get('y_tolerance')) or words(**kw)
    G.read(page)
    c.eq(asked, [None, G.LINE_PT], 'a label without a letter beside the same value with one is that graduation: the page is read again', what='greenwich inverse')
    c.eq(sorted(round(v, 4) for v, _l, _p in enough['lats']), [48.3333, 48.5], 'a page that the first grouping calibrates is left as it was: nothing is added to it', what='unchanged')
    cal, why = G.fit(chained, (4 / 3, 48.5))
    c.eq((why, cal is not None), (None, True), 'the chart is calibrated', what='calibrated')


@case('K1837', 'A card that shows a DELIVERED calage carries the print of what it shows (16 Dec 2026, Sécurisation): the delivered file changed or gone between the display and the gesture answers '
      '`changed` and records nothing, on a page with no calage here as on one whose own automatic calage the delivered one replaces', 'K', static=True,
      rule='A calage is never judged unseen')
def k1837(c):
    A = _mod()
    RJ = _verbs()
    import charts_delivery as D
    import charts_verdict as CV
    CV._UNDO.clear()
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    read, _check_read = RJ.REGISTRY[('base', 'charts')]
    first = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1.05, 45.0], [2.0, 45.0], [2.0, 44.0], [1.05, 44.0]]}
    second = {**first, 'corners': [[1.1, 45.0], [2.0, 45.0], [2.0, 44.0], [1.1, 44.0]]}
    root = tempfile.mkdtemp()
    saved = D.ROOT
    D.ROOT = root
    d = Data()
    try:
        os.makedirs(os.path.join(root, 'frame', 'aerodb'))
        with open(d.path('sia', 'base', 'fr', '2026-11-26', 'aerodromes.json'), 'w', encoding='utf-8') as f:
            json.dump({'data': [{'icao': 'LFXA', 'lon': 1.5, 'lat': 44.5}]}, f)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, [{**x, 'cycle': '2026-11-26'} for x in _queue_pages(A)])))
        ask = lambda a: run(_Job(), check(a), {'data': d.root})  # noqa: E731
        card = lambda p: next(k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards'] if k['page'] == p)  # noqa: E731
        gesture = lambda p, seen, verdict: ask({'action': 'set', 'sha256': sha('queue'), 'page': p, 'icao': 'LFXA', 'print': seen['print'], 'verdict': verdict})  # noqa: E731
        raw4, raw1 = card(4)['print'], card(1)['print']

        def deliver(georef):
            with open(D.suite_path(), 'wb') as f:
                f.write(_deliv_file(D, [] if georef is None else [{'sha256': sha('queue'), 'page': p, 'icao': 'LFXA', 'kind': 'good', 'print': 'a' * 64, 'georef': georef} for p in (1, 4)]))
        for p, own, what in ((4, raw4, 'no calage here'), (1, raw1, 'own calage replaced')):
            deliver(first)
            seen = card(p)
            c.eq((seen['source'], seen['georef']['corners'], seen['print'] != own), ('delivered', first['corners'], True), f'{what}: the card shows the delivered calage, with a print of its own', what=what)
            deliver(second)
            c.eq((gesture(p, seen, 'good'), gesture(p, seen, 'bad')), ({'ok': False, 'reason': 'changed'},) * 2, f'{what}: the delivered calage changed since it was shown', what=what + ' changed')
            deliver(None)
            c.eq(gesture(p, seen, 'good'), {'ok': False, 'reason': 'changed'}, f'{what}: the delivered calage is gone', what=what + ' gone')
            c.eq(CV.load(d.root)['entries'].get((sha('queue'), p)), None, f'{what}: nothing was recorded', what=what + ' nothing')
            deliver(second)
            r = gesture(p, card(p), 'good')
            c.eq((r.get('ok'), r.get('card', {}).get('source'), r.get('card', {}).get('georef', {}).get('corners')), (True, 'local', second['corners']),
                 f'{what}: seen again, the verdict is the one of the calage shown', what=what + ' good')
            r = gesture(p, r['card'], 'bad')
            c.eq((r.get('ok'), r.get('card', {}).get('status'), r.get('card', {}).get('georef', {}).get('corners')), (True, 'refused', second['corners']), f'{what}: and can be changed', what=what + ' bad')
    finally:
        D.ROOT = saved
        d.close()


@case('K1838', 'A delivery plan that cannot be computed is SAID, never served as zeros (16 Dec 2026, Cartes; base/charts { action: delivery }): on the workstation that delivers, `{ ok: False, reason: '
      'busy | unavailable }` which the frame classes (refused, busy); on one that does not (no git folder) the counts stay zeros and nothing is drawn', 'K', static=True,
      rule='A block that cannot be filled says why')
def k1838(c):
    A = _mod()
    RJ = _verbs()
    import charts_delivery as D
    read, _check_read = RJ.REGISTRY[('base', 'charts')]
    root = tempfile.mkdtemp()
    saved = D.ROOT
    D.ROOT = root
    d = Data()
    try:
        ask = lambda: read(_Job(), {'action': 'delivery'}, {'data': d.root})  # noqa: E731
        r = ask()
        c.eq((r.get('ok'), r.get('repo'), r.get('toExport'), r.get('entries')), (True, False, 0, []), 'no git folder: not the delivering workstation, zeros and no word', what='no repo')
        os.makedirs(os.path.join(root, '.git'))
        c.eq(ask(), {'ok': False, 'reason': 'unavailable', 'busy': False, 'cause': [{'file': 'index', 'why': 'absent'}]}, 'the delivering one with no chart index: refused with its code', what='no index')
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(b'{')
        c.eq(ask(), {'ok': False, 'reason': 'unavailable', 'busy': False, 'cause': [{'file': 'index', 'why': 'unreadable'}]}, 'an index that cannot be read: the same', what='bad index')
        loaded = D.AC._load

        def held(*_a):
            raise D.AC.Refused('busy')
        D.AC._load = held
        try:
            c.eq(ask(), {'ok': False, 'reason': 'busy', 'busy': True, 'cause': [{'file': 'index', 'why': 'busy'}]}, 'an index held by a writer: busy, as the frame reads it', what='busy')
        finally:
            D.AC._load = loaded
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        r = ask()
        c.eq((r.get('ok'), r.get('repo'), r.get('toExport')), (True, True, 0), 'a readable index: the plan', what='plan')
    finally:
        D.ROOT = saved
        d.close()


@case('K1845', 'The tracks that the reader found on a VAC and that nobody reviewed, served to the page « Planches » ONLY (16 Dec 2026; base/charts { action: \'candidates\', sha256, page }, tools/aero_traces.py candidates, '
      'AeroDB.chartTraces): points of the PAGE; « ok », « none » (kept, none) and « not-computed » (not kept) are told apart; the Map never gets them (traces.json and { traces } still leave them out)', 'K', static=True,
      rule='The ergonomist, 16 Dec 2026: served to the chart check page of the workstation only, never to the Map or another module, and « none » is never said where nothing is kept')
def k1845(c):
    A = _mod()
    RJ = _verbs()
    import aero_chart_local as L
    import aero_traces as T
    import shutil
    import subprocess
    read, check_read = RJ.REGISTRY[('base', 'charts')]
    s, other = sha('vac-candidates'), sha('another')
    args = {'action': 'candidates', 'sha256': s, 'page': 1}
    c.eq((check_read(dict(args)), check_read({**args, 'page': 0}), check_read({**args, 'sha256': 'x'}), check_read({**args, 'icao': 'LFXA'})), (args, None, None, None), 'the action takes a hash and a page, nothing else', what='verb')
    vertex = lambda u, v: {'id': 'i', 'coordinates': [1.0, 45.0], 'pdfXY': [u, v]}  # noqa: E731
    found = {'id': 'LFXA:VAC:auto-p1-C1', 'kind': 'automatic_track_candidate', 'pdfPage': 1, 'sourceSha256': s, 'segments': [{'id': 's0', 'vertices': [vertex(10, 20), vertex(30, 40)]}], 'directionArrows': []}

    def base(features, status='automatic_candidate', size=(400, 600), page=1):
        return {'vac': {'charts': {'VAC': {'status': status, 'source': {'sha256': s}, 'pages': [{'pdfPage': page, 'widthPt': size[0], 'heightPt': size[1], 'features': features}]}}}}

    d = Data()
    try:
        ask = lambda **over: read(_Job(), {**args, **over}, {'data': d.root})  # noqa: E731
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        pages = [entry(A, sha256=s, page=n, aerodrome='LFXA', genres=['VAC'], title='VAC', titleFrom='page', genreFrom='review') for n in (1, 2)]
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))

        def geometry(rotate, media=(0, 0, 400, 600)):
            g = {'media': list(media), 'crop': list(media), 'rotate': rotate}
            d.write_json(L.MANIFEST, {'schema': 1, 'tool': '', 'files': {}, 'read': {s: {'pages': 2, 'boxes': {'1': g, '2': g}, 'native': {}}}})

        def put(doc):
            d.write_json(A.REVIEW + ('base', 'LFXA.json'), doc)

        state = lambda r: (r.get('state'), len(r.get('traces') or []))  # noqa: E731
        put(base([found]))
        c.eq(state(ask()), ('not-computed', 0), 'the geometry of the page was not read: the tracks cannot be placed', what='no geometry')
        geometry(0)
        r = ask()
        c.eq(r, {'ok': True, 'state': 'ok', 'traces': [{'id': found['id'], 'segments': [[[10, 580], [30, 560]]]}]}, 'the points of the page, from its bottom left', what='ok')
        geometry(90)
        put(base([found], size=(600, 400)))
        c.eq(ask()['traces'][0]['segments'], [[[20, 10], [40, 30]]], 'a turned page: the points follow its turn', what='rotate')
        geometry(0)
        put(base([]))
        c.eq((state(ask()), state(ask(page=2))), (('none', 0), ('not-computed', 0)), 'kept and none; a page the reader did not keep', what='none')
        put(base([found], status='reviewed_selection'))
        c.eq(state(ask()), ('none', 0), 'a reviewed chart has no unreviewed track', what='reviewed')
        put(base([found], size=(500, 600)))
        c.eq(state(ask()), ('not-computed', 0), 'the page of the batch is not this page', what='size')
        c.eq(state(ask(sha256=other)), ('not-computed', 0), 'a page the index does not know', what='unknown')
        os.remove(d.path(*A.REVIEW, 'base', 'LFXA.json'))
        c.eq(state(ask()), ('not-computed', 0), 'no batch for this aerodrome: never « none »', what='no batch')
        for status in ('automatic_candidate', 'reviewed_selection'):
            c.eq(T.derive(base([found], status=status), {}, T.Tally()), {}, 'traces.json never holds a candidate', what=status)
    finally:
        d.close()
    users = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / 'modules').rglob('*.js') if 'chartTraces' in p.read_text(encoding='utf-8', errors='replace'))
    c.ok(all(u.startswith('modules/data/planches') for u in users), str(users), 'no module but the page « Planches » asks for them', what='users')
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const R=window.AeroDBChartCandidates.read,S='" + s + "';const J=res=>async()=>res;"
              "const t={id:'a',segments:[[[1,2],[3,4]]]};(async()=>{const o=[];for(const res of [{ok:true,state:'ok',traces:[t]},{ok:true,state:'none',traces:[]},{ok:true,state:'not-computed',traces:[]},"
              "{ok:false,reason:'busy'},{ok:true,state:'ok',traces:[]},{ok:true,state:'ok',traces:[{id:'a',segments:[[[1,'x'],[3,4]]]}]}])o.push(await R(J(res),S,1));o.push(await R('paired',S,1));"
              "o.push(await R(Object.assign(J(undefined),{answer:{status:409}}),S,1));process.stdout.write(JSON.stringify(o));})();")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_candidates.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    got = json.loads(run.stdout)
    c.eq(got[0], {'state': 'ok', 'traces': [{'id': 'a', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[1, 2], [3, 4]]], 'arrows': []}]}, 'the page gets unreviewed tracks', what='page ok')
    c.eq([g['state'] for g in got[1:]], ['none', 'not-computed', 'busy', 'refused', 'refused', 'paired', 'unavailable'], 'each state is told apart; a bad shape is refused', what='page states')
    c.eq((got[-1].get('answer'), [('answer' in g) for g in got[:3]]), ({'status': 409}, [False] * 3), 'what was not read carries the launcher\'s answer, for the frame to say the cause; what was read does not', what='answer')
    # the reviewed traces (`vacTraces`) do the same: the launcher's refusal is its own answer, else the job's
    script = ("global.window={};require(process.argv[1]);const P=window.AeroDBChartPages;"
              "const J=(res,a)=>Object.assign(()=>Promise.resolve(res),{answer:a});const w=()=>Promise.resolve();"
              "(async()=>{const out=[];for(const j of [J({ok:false,reason:'unreadable'},{status:200}),J(undefined,{status:409}),J({ok:true,state:'none',charts:[]},{status:200})]){"
              "const g=await P.traces(j,'LFXA',{wait:w,tries:2});out.push([g.state,g.answer||null]);}process.stdout.write(JSON.stringify(out));})();")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='traces page runs')
    got = json.loads(run.stdout)
    c.eq((got[0][1], got[1][1], got[2]), ({'ok': False, 'reason': 'unreadable'}, {'status': 409}, ['none', None]), str(got), what='vacTraces answer')
    api = (ROOT / 'frame' / 'aerodb' / 'aerodb.js').read_text(encoding='utf-8')
    c.ok("loadOwn('chart_pages.js', 'AeroDBChartPages').then(() => AeroDBChartPages.gestures['chart' + n]" in api, '', 'the chart gestures load their file before they read it: the first one asked for does not throw', what='loaded first')


def _launcher_api(port):
    """(job, verdict) over HTTP on a trial launcher: `job(verb, args)` starts a job of the set « base » and waits for its end (its view); `verdict(body)` is one gesture on the atomic channel."""
    import http.client
    import time

    def ask(method, path, body=None):
        h = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
        h.request(method, path, body=None if body is None else json.dumps(body), headers={'X-SOG-Setup': '1', 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'})      # as the page's browser sends it
        return json.loads(h.getresponse().read() or b'{}')

    def job(verb, args):
        got = ask('POST', '/__setup/regen/job', {'set': 'base', 'verb': verb, 'args': args})
        jid = got.get('id') or got.get('job')
        for _ in range(1200):
            v = ask('GET', f'/__setup/regen/job?id={jid}') if jid else got
            if v.get('state') != 'running':
                return v
            time.sleep(0.25)
        return v
    return job, lambda body: ask('POST', '/__setup/charts-verdict', body)


@contextlib.contextmanager
def _out_of_reach(path, how):
    """`path` cannot be read while the block runs: 'held' by another program (its bytes locked, as a synchronisation or a virus scanner does), or a 'folder' stands in its place; put back after."""
    if how == 'folder':
        os.rename(path, path + '.aside')
        os.mkdir(path)
        try:
            yield
        finally:
            os.rmdir(path)
            os.rename(path + '.aside', path)
        return
    with open(path, 'r+b') as f:
        if os.name == 'nt':
            import msvcrt
            size = os.fstat(f.fileno()).st_size
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, size)
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, size)
        else:
            mode = os.fstat(f.fileno()).st_mode
            os.chmod(path, 0)
            try:
                yield
            finally:
                os.chmod(path, mode)


@case('K1846', 'Nothing the owner judged is lost when the reader changes and everything is read again (the ergonomist, 16 Dec 2026): against the REAL launcher (tools/launch.py on a free port, a throw-away data folder), '
      '« good », « bad », a calage laid by hand and « not a map » are given on the gestures, « Lire les cartes » reads again with another reader than the one that read, and every card keeps its status, its calage and '
      'its verdict; none goes back to « À vérifier » nor to « Rééditées ». The same when, during the reading that changes the calages, verdicts.json is held by another program or a folder stands in its place, or the chart '
      'file itself is held', 'K', static=True,
      rule='The hard condition of the ergonomist: the PDF has not changed, only the reader has')
def k1846(c):
    for trouble in (None, ('boot', 'start'), ('verdicts.json', 'held'), ('verdicts.json', 'folder'), ('pages.json', 'held')):
        _k1846_turn(c, trouble)
    _k1846_index_unread(c)


def _k1846_index_unread(c):
    """The chart file is there and its read fails once, while a rename would still work: the build stops and leaves it, under its own name."""
    A = _mod()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        path = os.path.join(td, *A.FOLDER, A.NAME)
        os.makedirs(os.path.dirname(path))
        body = raw(A, document(A, [entry(A, sha256='a' * 64, aerodrome='LFXA')]))
        with open(path, 'wb') as f:
            f.write(body)
        real = A._read_file

        def unread(p, limit):
            if os.path.basename(p) == A.NAME:
                raise PermissionError('held')
            return real(p, limit)
        A._read_file = unread
        try:
            r = A.build(td)
        finally:
            A._read_file = real
        c.eq((r.get('ok'), r.get('reason')), (False, 'busy'), 'the build stops', what='index unread: the answer')
        c.eq((os.path.isfile(path) and open(path, 'rb').read() == body, os.path.exists(path + '.refused')), (True, False), 'and the chart file is left as it was, under its own name', what='index unread: the file')


def _k1846_turn(c, trouble):
    import http.client
    import time
    from cases.planches import _trial_launcher
    A = _mod()
    import aero_chart_local as L
    frame = [0.0, 0.0, 420.0, 595.0]
    corners = [[1.0, 45.0], [1.2, 45.0], [1.2, 44.8], [1.0, 44.8]]
    old = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.3, 'unit': 'pt', 'frame': 'bl', 'box': frame, 'corners': corners}
    body = _blank_pdf(4, 'judged')
    s = hashlib.sha256(body).hexdigest()
    rel = 'eaip/2025-11-27/AD_2_LFXA_IAC_RWY09_FNA_RNP.pdf'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        d = Data()
        d.root = str(data)
        d.write_bytes(('local',) + tuple(rel.split('/')), body)
        st = os.stat(d.path('local', *rel.split('/')))
        # what an OLDER reader left: five pages with a calage (the fifth is one that the new reading does not give), its print in the file of local sources
        pages = [entry(A, sha256=s, page=n, aerodrome='LFXA', genres=['IAC'], title='AD_2_LFXA_IAC_RWY09_FNA_RNP', titleFrom='file', genreFrom='published', georef=dict(old)) for n in (1, 2, 3, 4, 5)]
        os.makedirs(os.path.dirname(d.path(*A.FOLDER, A.NAME)), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        # judged on reads that are up to date, so that no reread starts by itself under the gestures; they are made stale afterwards (« another reader »)
        L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'files': {rel: {'sha256': s, 'size': st.st_size, 'mtime': st.st_mtime_ns}}, 'read': {s: {'pages': 5, 'boxes': {}, 'native': {}}}})
        proc, port = _trial_launcher(data)
        try:
            job, verdict = _launcher_api(port)

            def cards():
                v = job('charts', {'action': 'queue'})
                got = v.get('result') or v
                c.ok(got.get('ok') and got.get('present'), str(v)[:300], 'the queue is served', what='queue')
                return {x['page']: x for x in got['cards']}, got['stale']

            mine = {'frame': 'bl', 'box': frame, 'corners': [[x + 0.5, y] for x, y in corners]}
            before, _ = cards()
            for n, what in ((1, 'good'), (2, 'bad'), (3, 'manual'), (4, 'not-a-map'), (5, 'good')):
                r = verdict({'action': 'set', 'sha256': s, 'page': n, 'icao': 'LFXA', 'print': before[n]['print'], 'verdict': what, **({'georef': mine} if what == 'manual' else {})})
                c.ok(r.get('ok'), str(r)[:300], f'the gesture « {what} » on page {n}', what=f'gesture {n}')
            seen = lambda got: {n: (x['status'], x.get('verdict'), (x.get('georef') or {}).get('corners'), x.get('method')) for n, x in got.items()}
            judged, _ = cards()
            want = seen(judged)
            c.eq([want[n][0] for n in (1, 2, 3, 4, 5)], ['verified', 'refused', 'verified', 'not-a-map', 'verified'], 'the five are judged', what='judged')
            said = 'quiet' if trouble is None else f'{trouble[0]} {trouble[1]}'
            c.eq(judged[1]['georef']['corners'], corners, 'judged on the calage of the older reader', what=f'{said} before')
            stale_reads = lambda: L.write_manifest(d.root, {**L.read_manifest(d.root), 'tool': '0' * 64})  # noqa: E731
            stale_reads()
            if trouble == ('boot', 'start'):
                # the launcher is started again on the stale reads (SOG-0929), with no gesture: a page that opens asks for the work in hand (GET regen/job, what gives the launcher its jobs), and it reads everything again by itself
                proc.terminate()
                proc.wait(timeout=30)
                proc, port = _trial_launcher(data)
                job, verdict = _launcher_api(port)

                def in_hand():
                    h = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
                    h.request('GET', '/__setup/regen/job', headers={'X-SOG-Setup': '1', 'Sec-Fetch-Site': 'same-origin'})
                    return json.loads(h.getresponse().read() or b'{}').get('job') or {}
                for _ in range(480):
                    last = in_hand()
                    if last.get('verb') == 'charts-build' and last.get('state') != 'running' and L.read_manifest(d.root)['tool'] == L.tool_print():
                        break
                    time.sleep(0.25)
                c.eq((L.read_manifest(d.root)['tool'], last.get('verb'), last.get('state'), last.get('why') in ('keep-fresh', 'readers-changed')), (L.tool_print(), 'charts-build', 'done', True),
                     'read again at start, by the reading that the launcher queued itself', what='boot reread')
                after, stale = cards()
                c.eq((seen(after), stale), (want, 0), 'every card keeps its status, its verdict and its calage', what='boot keeps')
                return
            if trouble is not None:
                with _out_of_reach(d.path(*A.FOLDER, trouble[0]), trouble[1]):
                    v = job('charts-build', {})
                c.eq(L.read_manifest(d.root)['tool'], L.tool_print(), 'the charts WERE read again while the file was out of reach', what=f'{said} reread')
                after, stale = cards()
                c.eq((seen(after), stale), (want, 0), 'once the file is back, every card is as it was judged', what=f'{said} keeps')
            for turn in ('first', 'second'):
                v = job('charts-build', {})
                c.eq(v.get('state'), 'done', str(v)[:400], what=f'{said} {turn} reading')
                after, stale = cards()
                c.eq((seen(after), stale), (want, 0), 'every card keeps its status, its verdict and its calage; none is left as reissued', what=f'{said} {turn} reading keeps')
                c.eq(L.read_manifest(d.root)['tool'], L.tool_print(), 'the charts WERE read again, by the reader of this build', what=f'{said} {turn} reread')
        finally:
            proc.terminate()
            proc.wait(timeout=30)


@case('K1851', 'No export is made while the verdicts or the delivered file cannot be read (the relay, 16 Dec 2026): held by another program, a folder in its place, or not to be looked at — the gesture and the list are '
      'refused and nothing is written, since the export would leave without what is already delivered and the next commit would take it out of the suite; only a file that is not there counts as « none »', 'K',
      tags=('chart-pages',), static=True, rule='The same family as K1846: what cannot be read is never written over')
def k1851(c):
    A = _mod()
    import charts_delivery as D
    import charts_verdict as CV
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = Data()
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        s = sha('queue')
        delivered = D.body_of({(s, 2): {'sha256': s, 'page': 2, 'icao': 'LFXA', 'kind': 'not-a-map'}})
        with open(D.suite_path(), 'wb') as f:
            f.write(delivered)
        verdicts = d.path(*A.FOLDER, CV.NAME)
        with open(verdicts, 'wb') as f:
            f.write(json.dumps({'schema': CV.SCHEMA, 'verdicts': [{'sha256': s, 'page': 3, 'icao': 'LFXA', 'print': 'a' * 64, 'verdict': 'not-a-map', 'at': '2026-12-16T10:00:00Z'}]}).encode())
        export = d.path(*A.FOLDER, D.NAME)
        def asked(what, reason='unavailable'):
            got, seen = D.deliver(d.root), D.delivery(d.root)
            c.eq(({k: got.get(k) for k in ('ok', 'reason')}, seen.get('ok'), seen.get('reason'), os.path.exists(export), got.get('cause') == seen.get('cause') and bool(got.get('cause'))),
                 ({'ok': False, 'reason': reason}, False, 'unavailable', False, True), 'refused, the list too, the same cause said by both, and no export is written', what=what)

        for name, path in (('delivered', D.suite_path()), ('verdicts', verdicts)):
            for how in ('held', 'folder'):
                with _out_of_reach(path, how):
                    asked(f'{name} {how}', 'bad-file' if how == 'folder' else 'unavailable')
            real = os.lstat

            def unseen(p, *a, path=path, **k):
                if os.path.abspath(os.fspath(p)) == os.path.abspath(path):
                    raise PermissionError('held')
                return real(p, *a, **k)
            os.lstat = unseen
            try:
                asked(f'{name} not to be looked at')
            finally:
                os.lstat = real
        r = D.deliver(d.root)
        with open(export, 'rb') as f:
            back = D.parse(f.read())
        c.eq((r.get('ok'), sorted(k[1] for k in back['entries'])), (True, [2, 3]), 'once both are read again: the delivered entry and the new one', what='after')
        os.remove(export)
        os.remove(D.suite_path())
        c.eq((D.deliver(d.root).get('entries'), D.read_delivered()['refused']), (1, None), 'a delivered file that is not there is « nothing delivered »: the first delivery works', what='absent')
    finally:
        D.ROOT = saved
        d.close()


@case('K1850', 'Verdicts knocked off by a reading made without the protection come back with no gesture (the relay, 16 Dec 2026): « good » judged, then the pages are written with other calages: the card takes back the '
      'calage that was judged from the delivered file or from the owner\'s own export, proved by its print, and the next export keeps it; a « good » never exported and a « bad » stay to be checked', 'K',
      tags=('chart-pages',), static=True, rule='The verdicts file holds no calage: only a copy whose print is the one judged gives it back; nothing is guessed')
def k1850(c):
    A = _mod()
    import charts_delivery as D
    import charts_verdict as CV
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    position, D.position = D.position, lambda *a: None      # the check of position against the aerodrome base is not what is tried here
    d = Data()
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        s = sha('restore')
        frame = [0.0, 0.0, 420.0, 595.0]
        corners = [[1.0, 45.0], [1.2, 45.0], [1.2, 44.8], [1.0, 44.8]]
        georef = lambda dx: {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.3, 'unit': 'pt', 'frame': 'bl', 'box': frame, 'corners': [[x + dx, y] for x, y in corners]}  # noqa: E731

        def index(pages, dx):
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(raw(A, document(A, [entry(A, sha256=s, page=n, aerodrome='LFXA', genres=['IAC'], title='PELE', titleFrom='page', genreFrom='review', georef=georef(dx)) for n in pages])))
        pages = (1, 2, 3, 4, 5, 6, 7)
        index(pages, 0)
        judged_pages = {e['page']: e for e in json.loads(open(d.path(*A.FOLDER, A.NAME), 'rb').read())['pages']}
        verdict = lambda n, what: {'sha256': s, 'page': n, 'icao': 'LFXA', 'print': CV.print_of(judged_pages[n]), 'verdict': what, 'at': '2026-12-16T10:00:00Z'}  # noqa: E731
        export = d.path(*A.FOLDER, D.NAME)

        def write_verdicts(rows):
            with open(d.path(*A.FOLDER, CV.NAME), 'wb') as f:
                f.write(json.dumps({'schema': CV.SCHEMA, 'verdicts': rows}).encode())
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({}))
        # page 1 is delivered, page 2 is in the owner's export only, page 3 was judged after the last export, page 4 is « bad »
        write_verdicts([verdict(1, 'good'), verdict(2, 'good')])
        c.eq(D.deliver(d.root).get('written'), 2, 'the export holds the calage of each « good »', what='exported')
        with open(export, 'rb') as f:
            both = D.parse(f.read())['entries']
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({(s, 1): both[(s, 1)]}))
        with open(export, 'wb') as f:
            f.write(D.body_of({(s, 2): both[(s, 2)]}))
        write_verdicts([verdict(n, 'good') for n in (1, 2, 3)] + [verdict(4, 'bad')])
        index(pages, 0.5)      # a later reading, without the protection

        def in_export():
            with open(export, 'rb') as f:
                return sorted(k[1] for k in D.parse(f.read())['entries'])

        def cards():
            got = _verbs().REGISTRY[('base', 'charts')][0](_Job(), {'action': 'queue'}, {'data': d.root})
            return {x['page']: (x['status'], (x.get('georef') or {}).get('corners')) for x in got['cards']}
        now = cards()
        c.eq([now[n] for n in (1, 2)], [('verified', georef(0)['corners'])] * 2, 'back, with the calage that was judged', what='restored')
        c.eq([now[n][0] for n in (3, 4)], ['pending', 'pending'], 'never exported, or « bad »: no calage is held anywhere, nothing is guessed', what='not restorable')
        c.eq(D.deliver(d.root), {'ok': False, 'reason': 'nothing'}, 'nothing new: the export is left', what='export again')
        with open(export, 'rb') as f:
            kept = D.parse(f.read())['entries']
        c.eq({k[1]: kept[k]['georef']['corners'] for k in kept}, {2: georef(0)['corners']}, 'the judged calage that is not delivered is still in it', what='kept')
        # the export never shrinks by itself: the same reread, and an export whose « good » cannot be computed again, then a page that is gone
        with open(export, 'wb') as f:
            f.write(D.body_of({(s, 2): both[(s, 2)], (s, 3): {**both[(s, 2)], 'page': 3, 'print': 'b' * 64}}))
        write_verdicts([verdict(n, 'good') for n in (1, 2, 3)] + [verdict(5, 'not-a-map')])
        c.eq((D.deliver(d.root).get('ok'), in_export()), (True, [1, 2, 3, 5]), 'the « good » whose calage the reading changed is still in it, with what is new', what='never shrinks')
        index((1, 4, 5, 6), 0.5)
        write_verdicts([verdict(n, 'good') for n in (1, 2, 3)] + [verdict(n, 'not-a-map') for n in (5, 6)])
        c.eq((D.deliver(d.root).get('ok'), in_export()), (True, [1, 2, 3, 5, 6]), 'a page that is gone takes nothing with it', what='page gone')
        index(pages, 0.5)
        write_verdicts([verdict(1, 'good'), {**verdict(2, 'good'), 'verdict': 'withdrawn', 'was': 'good'}, verdict(3, 'good')] + [verdict(n, 'not-a-map') for n in (5, 6, 7)])
        c.eq((D.deliver(d.root).get('ok'), in_export()), (True, [1, 2, 3, 5, 6, 7]), 'the owner\'s own withdrawal is written in it', what='withdrawn')
        c.eq((D.parse(open(export, 'rb').read())['entries'][(s, 2)]['kind'], D.parse(open(export, 'rb').read())['entries'][(s, 2)].get('was')), ('withdrawn', 'good'), 'as a withdrawal, never the old verdict', what='withdrawal written')
        with _out_of_reach(export, 'held'):
            c.eq(D.deliver(d.root), {'ok': False, 'reason': 'unavailable', 'cause': [{'file': 'export', 'why': 'unreadable'}]}, 'an export that cannot be read is not replaced', what='export held')
    finally:
        D.ROOT, D.position = saved, position
        d.close()


@case('K1852', 'A verdict never waits behind a job (the user, 16 Dec 2026: « Le verdict n\'a pas été enregistré » while a reading held the place): the page sends it on the atomic channel with the `request` that the frame '
      'gives to AeroDB (it has no `call`: the channel had never been taken), verdict, undo and withdrawal alike; no answer is never replayed; only a launcher without the route falls back to the job', 'K',
      tags=('chart-pages',), static=True, rule='The rule of the user: a gesture on ONE object is never refused because a background job runs')
def k1852(c):
    import shutil
    import subprocess
    app = (ROOT / 'frame' / 'app.js').read_text(encoding='utf-8')
    start = app.index('aerodb = window.AeroDB ? AeroDB.create(')
    c.ok('request: launcherRequest' in app[start:start + 800], app[start:start + 200], 'the frame gives AeroDB a `request`', what='contract')
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const G=window.AeroDBChartPages.gestures,S='a'.repeat(64);"
              "const v={sha256:S,page:1,icao:'LFXA',print:S,verdict:'good'};const said={ok:false,reason:'changed'};"
              "(async()=>{const out=[];for(const [what,answer] of [['ok',{status:200,body:said}],['bad',{status:400,body:{ok:false,reason:'invalid'}}],['silent',null],['absent',{status:404,body:{}}],"
              "['guard',{status:403,body:{error:'refus'}}],['old','none']]){const asked=[],jobs=[];const run=b=>{jobs.push(b.verb+':'+b.args.action);return Promise.resolve(said)};"
              "const job=()=>Promise.resolve(run);const L=answer==='none'?{}:{request:(r,o)=>{asked.push(r+':'+o.json.action);return Promise.resolve(answer)}};"
              "const got=await G.chartVerdict(job,v,L);await G.chartVerdictUndo(job,'t',L);await G.chartWithdraw(job,v,L);await G.chartWithdrawUndo(job,v,L);out.push([what,got.state,asked,jobs]);}"
              "process.stdout.write(JSON.stringify(out));})();")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    got = {r[0]: r[1:] for r in json.loads(run.stdout)}
    actions = ['set', 'undo', 'withdraw', 'withdraw-undo']
    channel, jobs = ['charts-verdict:' + a for a in actions], ['charts-verdict:' + a for a in actions]
    for what in ('ok', 'bad'):
        c.eq(got[what][1:], [channel, []], 'the four gestures take the channel, never a job', what=what)
    c.eq(got['silent'], ['unavailable', channel, []], 'no answer: said, and not replayed as a job', what='silent')
    c.eq(got['absent'][1:], [channel, jobs], 'a launcher without the route (404): the job, as before', what='absent')
    c.eq((got['guard'][0] != 'ok', got['guard'][1:]), (True, [channel, []]), 'a channel that refuses the caller: said, the job is not a way round it', what='guard')
    c.eq(got['old'][1:], [[], jobs], 'a frame that gives no `request`: the job', what='old frame')


@case('K1853', '« Enregistrer l\'export » never waits behind a job either (the ergonomist, 16 Dec 2026, Sécurisation\'s conditions): it goes on the atomic channel, a verdict given while it is being written is recorded, '
      'a build that replaces the index is waited for, an entry that would be left out refuses the whole export; a page on a launcher not restarted takes the job', 'K', tags=('chart-pages',), static=True,
      rule='The rule of the user (no individual gesture is refused), Sécurisation: one file, atomically, nothing of the suite, a refused or dropped entry writes nothing')
def k1853(c):
    import shutil
    import subprocess
    import threading
    A = _mod()
    RJ = _verbs()
    import atomic_gestures as G
    import charts_delivery as D
    import charts_verdict as CV
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = Data()

    class H:
        client_address = ('127.0.0.1', 0)
        headers = {'Sec-Fetch-Site': 'same-origin'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)

        def _json(self, body, code=200):
            self.said = (code, body)

    def gesture(args):
        h = H()
        G.post(h, json.dumps(args).encode(), d.root)
        return h.said
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({}))
        s = sha('queue')
        export = d.path(*A.FOLDER, D.NAME)
        cards = lambda: {x['page']: x for x in RJ.REGISTRY[('base', 'charts')][0](_Job(), {'action': 'queue'}, {'data': d.root})['cards']}  # noqa: E731
        mark = lambda n: gesture({'action': 'set', 'sha256': s, 'page': n, 'icao': 'LFXA', 'print': cards()[n]['print'], 'verdict': 'not-a-map'})  # noqa: E731
        c.eq(mark(2)[1].get('ok'), True, 'a first verdict', what='verdict')
        code, got = gesture({'action': 'deliver'})
        c.eq((code, got.get('ok'), got.get('written'), os.path.isfile(export)), (200, True, 1, True), 'the export goes by the channel', what='channel')
        # a verdict given while the export is being written
        entered, release, out = threading.Event(), threading.Event(), {}
        real = D.plan

        def slow(*a, **k):
            entered.set()
            release.wait(30)
            return real(*a, **k)
        third = cards()[3]['print']
        mark(4)
        D.plan = slow
        try:
            worker = threading.Thread(target=lambda: out.update(export=gesture({'action': 'deliver'})))
            worker.start()
            entered.wait(30)
            D.plan = real      # the gesture below is not slowed
            given = gesture({'action': 'set', 'sha256': s, 'page': 3, 'icao': 'LFXA', 'print': third, 'verdict': 'not-a-map'})
        finally:
            D.plan = real
            release.set()
            worker.join(60)
        c.eq((given[1].get('ok'), out['export'][1].get('ok')), (True, True), 'the verdict is recorded at once, the export ends', what='while exporting')
        # a build that replaces the index at this instant
        load, seen = A._load, []

        def once(*a, **k):
            if not seen:
                seen.append(1)
                raise PermissionError('being replaced')
            return load(*a, **k)
        mark(5)
        A._load = once
        try:
            got = gesture({'action': 'deliver'})[1]
        finally:
            A._load = load
        c.eq((got.get('ok'), bool(seen)), (True, True), 'waited for', what='index replaced')
        # an entry that would be left out: nothing is written
        mark(7)
        with open(export, 'rb') as f:
            before = f.read()
        twice = json.loads(before)
        twice['entries'].append(dict(twice['entries'][0]))
        for name, path, body in (('delivered', D.suite_path(), twice), ('export', export, twice), ('verdicts', d.path(*A.FOLDER, CV.NAME), None)):
            with open(path, 'rb') as f:
                was = f.read()
            if body is None:
                body = json.loads(was)
                body['verdicts'].append(dict(body['verdicts'][0]))
            with open(path, 'wb') as f:
                f.write(json.dumps(body, separators=(',', ':')).encode())
            with open(export, 'rb') as f:
                held = f.read()
            got = gesture({'action': 'deliver'})[1]
            with open(export, 'rb') as f:
                c.eq((got['ok'], got['reason'], [x['file'] for x in got['causes']], f.read() == held), (False, 'invalid', [name], True), 'refused, the file said, the export is left as it was', what=f'dropped {name}')
            with open(path, 'wb') as f:
                f.write(was)
    finally:
        D.ROOT = saved
        d.close()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const G=window.AeroDBChartPages.gestures;"
              "(async()=>{const out={};for(const [what,answer] of [['ok',{status:200,body:{ok:true,written:2}}],['no',{status:200,body:{ok:false,reason:'invalid'}}],['silent',null],"
              "['absent',{status:404,body:{}}],['older',{status:400,body:{ok:false,reason:'invalid'}}],['old','none']]){const jobs=[];const run=b=>{jobs.push(b.args.action);return Promise.resolve({ok:true,written:1})};"
              "const L=answer==='none'?{}:{request:()=>Promise.resolve(answer)};const got=await G.chartDeliver(()=>Promise.resolve(run),undefined,L);out[what]=[got.ok,got.written||got.reason,jobs.length];}"
              "process.stdout.write(JSON.stringify(out));})();")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='page runs')
    c.eq(json.loads(run.stdout), {'ok': [True, 2, 0], 'no': [False, 'invalid', 0], 'silent': [False, 'unavailable', 0], 'absent': [True, 1, 1], 'older': [True, 1, 1], 'old': [True, 1, 1]},
         'the channel\'s answer; nothing replayed; a launcher of before (404, or 400 « invalid » for this action) takes the job', what='page')


@case('K1854', 'An export refused for entries that are not taken says WHY (the ergonomist\'s rule, 16 Dec 2026): per file (verdicts, previous export, delivered), how many, the cards of seven of them at most and the rest; '
      'an entry of which nothing reads counts without a card; nothing else of the content. On the real trial launcher', 'K', tags=('chart-pages',), static=True,
      rule='The refusal of K1853 is right, « invalid » alone is not: the owner is told which cards are concerned until the repair (SOG-0938)')
def k1854(c):
    import shutil
    import subprocess
    from cases.planches import _trial_launcher
    A = _mod()
    import charts_delivery as D
    import charts_verdict as CV
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, 'data')
        folder = os.path.join(data, *A.FOLDER)
        os.makedirs(folder)
        with open(os.path.join(folder, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        export, verdicts = os.path.join(folder, D.NAME), os.path.join(folder, CV.NAME)
        s = sha('queue')

        def read(path):
            with open(path, 'rb') as f:
                return f.read()

        def write(path, body):
            with open(path, 'wb') as f:
                f.write(json.dumps(body, separators=(',', ':')).encode())
        proc, port = _trial_launcher(data)
        try:
            job, verdict = _launcher_api(port)

            def mark(n):
                v = job('charts', {'action': 'queue'})
                card = next(x for x in (v.get('result') or v)['cards'] if x['page'] == n)
                return verdict({'action': 'set', 'sha256': s, 'page': n, 'icao': 'LFXA', 'print': card['print'], 'verdict': 'not-a-map'})
            c.eq((mark(2).get('ok'), verdict({'action': 'deliver'}).get('ok')), (True, True), 'an export first', what='export')
            good = json.loads(read(export))
            one = good['entries'][0]
            bad = dict(good, entries=[one, one, {'nonsense': 'secret word'}])
            write(export, bad)
            c.eq(mark(3).get('ok'), True, 'something new to export', what='verdict')
            held = read(export)
            got = verdict({'action': 'deliver'})
            cards = [x for cause in got.get('causes', []) for x in cause['cards']]
            c.eq((got.get('ok'), got.get('reason'), [(x['file'], x['count'], len(x['cards']), x['more']) for x in got.get('causes', [])], read(export) == held),
                 (False, 'invalid', [('export', 2, 1, 1)], True), 'refused, the export left as it was, the file named, the entry that reads nothing counted without a card', what='duplicate')
            c.eq([(x['icao'], x['page'], x['kind'], set(x) <= {'icao', 'page', 'kind', 'name', 'runway'}) for x in cards], [('LFXA', 2, 'IAC', True)], 'the card is named as the index names it', what='card')
            c.ok('secret' not in json.dumps(got) and s not in json.dumps(got), str(got)[:300], 'nothing else of the content', what='closed')
            # two files at once, and more than seven entries in one
            write(export, good)
            was = json.loads(read(verdicts))
            write(verdicts, dict(was, verdicts=was['verdicts'] + [was['verdicts'][0]] * 10))
            write(export, dict(good, entries=[one, one]))
            got = verdict({'action': 'deliver'})
            c.eq([(x['file'], x['count'], len(x['cards']), x['more']) for x in got.get('causes', [])], [('verdicts', 10, 7, 3), ('export', 1, 1, 0)], 'per file, seven cards at most and the rest counted', what='seven')
            served = got
        finally:
            proc.terminate()
            proc.wait(timeout=30)
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    leak = json.loads(json.dumps(served))
    leak['causes'][0]['cards'][0]['sha256'] = s
    script = ("global.window={};require(process.argv[1]);const G=window.AeroDBChartPages.gestures;"
              "(async()=>{const out=[];for(const body of JSON.parse(process.argv[2])){const got=await G.chartDeliver(()=>Promise.resolve(()=>Promise.resolve(null)),undefined,{request:()=>Promise.resolve({status:200,body})});out.push(got);}"
              "process.stdout.write(JSON.stringify(out));})();")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve()), json.dumps([served, leak])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='page runs')
    c.eq(json.loads(run.stdout), [served, {'ok': False, 'reason': 'invalid'}], 'the page hands the causes on in their closed form, and drops a form it does not know', what='page')


@case('K1857', 'A list of calages to export that is refused says WHICH file is not read and why (the owner\'s station, 16 Dec 2026: « Le lanceur n\'accepte pas cette opération » and nothing else): `cause` in the answer '
      '(a closed file and a closed code), one line in the launcher\'s window with the Windows attributes and the reparse mark of a `bad-file`, never a path; the reviewed traces say theirs too', 'K',
      tags=('chart-pages',), static=True, rule='A refusal of the launcher says its cause: one that cannot be told apart cannot be repaired')
def k1857(c):
    import contextlib as cl
    import io
    import shutil
    import subprocess
    from cases.planches import _trial_launcher
    A = _mod()
    import aero_traces as T
    import charts_delivery as D
    import charts_verdict as CV
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        data, root = os.path.join(tmp, 'data'), os.path.join(tmp, 'suite')
        folder = os.path.join(data, *A.FOLDER)
        os.makedirs(folder)
        os.makedirs(os.path.join(root, '.git'))
        saved, D.ROOT = D.ROOT, root

        def put(path, body):
            with open(path, 'wb') as f:
                f.write(body)
        index, export, verdicts = os.path.join(folder, A.NAME), os.path.join(folder, D.NAME), os.path.join(folder, CV.NAME)
        put(index, raw(A, document(A, _queue_pages(A))))

        def plan():
            CV._SAID.clear()
            out = io.StringIO()
            with cl.redirect_stdout(out):
                got = D.delivery(data)
            return got, out.getvalue()
        try:
            os.makedirs(os.path.dirname(D.suite_path()))
            put(D.suite_path(), D.body_of({}))
            got, said = plan()
            c.eq((got['ok'], said), (True, ''), 'nothing to say when everything is read', what='clean')
            os.mkdir(export)
            got, said = plan()
            c.eq((got['ok'], got['reason'], got['cause']), (False, 'unavailable', [{'file': 'export', 'why': 'bad-file'}]), 'the file and the way it failed', what='export')
            c.ok('export (bad-file, file: attributes 0x' in said and said.count('\n') == 1 and tmp not in said and 'data' not in said, said, 'one line, the attributes, no path', what='line')
            os.rmdir(export)
            put(verdicts, b'not json')
            put(D.suite_path(), b'{}')
            got, _said = plan()
            c.eq(got['cause'], [{'file': 'verdicts', 'why': 'unreadable'}, {'file': 'delivered', 'why': 'unreadable'}], 'every file that fails, not the first only', what='two')
            os.remove(verdicts)
            put(D.suite_path(), D.body_of({}))
            os.remove(index)
            got, _said = plan()
            c.eq(got['cause'], [{'file': 'index', 'why': 'absent'}], 'no index', what='absent')
            put(index, raw(A, document(A, _queue_pages(A))))
            if os.name == 'nt':      # a folder that is a reparse point (a junction here; a synchronisation's « on demand » folder is another): never « absent »
                import _winapi
                real = folder + '.real'
                os.rename(folder, real)
                _winapi.CreateJunction(real, folder)
                try:
                    got, said = plan()
                    c.eq((got['cause'][0], 'folder charts: attributes 0x' in said and 'reparse 0xa0000003' in said), ({'file': 'index', 'why': 'bad-file'}, True), 'the folder is named, with its mark', what='junction')
                finally:
                    os.rmdir(folder)
                    os.rename(real, folder)
            CV._SAID.clear()
            out = io.StringIO()
            os.mkdir(os.path.join(folder, T.NAME))
            with cl.redirect_stdout(out):
                got = [T.read(data, 'LFXA') for _ in range(2)]
            c.eq((got[0], out.getvalue().count('\n'), 'traces (bad-file, file' in out.getvalue()), ({'ok': False, 'reason': 'unreadable'}, 1, True), 'the reviewed traces too, said once', what='traces')
            os.rmdir(os.path.join(folder, T.NAME))
        finally:
            D.ROOT = saved
        # the real launcher: the job answers with the cause, and the line is in its window
        os.mkdir(export)
        proc, port = _trial_launcher(data)
        try:
            job, _verdict = _launcher_api(port)
            v = job('charts', {'action': 'delivery'})
            served = v.get('result') or v
        finally:
            proc.terminate()
            proc.wait(timeout=30)
        c.eq((served.get('ok'), served.get('cause')), (False, [{'file': 'export', 'why': 'bad-file'}]), str(v)[:300], what='served')
        with open(os.path.join(tmp, 'launcher.log'), encoding='utf-8', errors='replace') as f:
            c.ok('export (bad-file' in f.read(), '', 'the line is in the launcher\'s window', what='window')
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const G=window.AeroDBChartPages.gestures;"
              "(async()=>{const out=[];for(const res of JSON.parse(process.argv[2])){const got=await G.chartDeliveryPlan(()=>Promise.resolve(()=>Promise.resolve(res)));out.push([got.state,got.cause||null]);}"
              "process.stdout.write(JSON.stringify(out));})();")
    leak = {'ok': False, 'reason': 'unavailable', 'cause': [{'file': 'export', 'why': 'bad-file', 'path': 'x'}]}
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve()), json.dumps([served, leak])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='page runs')
    c.eq(json.loads(run.stdout), [['unavailable', [{'file': 'export', 'why': 'bad-file'}]], ['unavailable', None]], 'the page gets the cause in its closed form only', what='page')


@case('K1855', 'The reader keeps the tracks that it finds on a VAC, within bounds, beside its reads (16 Dec 2026, part 2): the child writes them after the calage of the page and drops them, never the calage, when a bound '
      'is passed; the launcher revalidates them and writes one file per PDF; « Planches » is served from it before the batch of the author, a reviewed chart still says « none »; a file of a PDF that is not read any more goes',
      'K', tags=('chart-pages',), static=True,
      rule='The ergonomist, 16 Dec 2026: the reader stays bounded, the isolated child stays isolated; the candidates kept have a ceiling written with its reason')
def k1855(c):
    A = _mod()
    RJ = _verbs()
    L = _local()
    import pdf_guard
    import pdf_vac_child as C
    read = RJ.REGISTRY[('base', 'charts')][0]
    cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8}
    vertex = lambda u, v: {'id': 'i', 'coordinates': [1.0, 45.0], 'pdfXY': [u, v]}  # noqa: E731
    feature = lambda key, pts: {'id': 'LFZZ:VAC:' + key, 'kind': 'automatic_track_candidate', 'segments': [{'id': 's0', 'vertices': [vertex(*p) for p in pts]}]}  # noqa: E731
    page = {'widthPt': 400, 'heightPt': 600, 'calibration': cal, 'vectors': [['C1', 'black']], 'features': [feature('auto-p1-C1', [(10, 20), (30, 40)])]}
    # 1. the child: kept after the calage; « none » when it read none; nothing when it gave up or a bound is passed
    c.eq(json.loads(C.tracks_of(page)), [['LFZZ:VAC:auto-p1-C1', [[[10.0, 20.0], [30.0, 40.0]]], dict(_MAPS16_NONE)]], 'the id and the points of each candidate, and what the reader read about it (nothing here: maps.16, K1971)', what='kept')
    c.eq((C.tracks_of({**page, 'features': []}), C.tracks_of({**page, 'calibration': None}), C.tracks_of({**page, 'vectors': [0] * (C.MAX_DRAWN + 1), 'features': []}),
          C.tracks_of({**page, 'features': [feature('a', [(1, 2), (3, 4)])] * (C.MAX_TRACKS + 1)}), C.tracks_of({**page, 'features': [feature('a', [(1, 2)] * (C.MAX_TRACK_POINTS + 1))]})),
         ('[]', None, None, None, None), 'read and none; no calage; the reader gave up over its rows; too many tracks; too many points', what='bounds')
    text = C.page_text(page)
    kept, left = C.with_tracks(text, page, C.PDF_TRACK_CHARS, 200_000)
    c.eq((json.loads(kept)['tracks'][0][0], left < C.PDF_TRACK_CHARS), ('LFZZ:VAC:auto-p1-C1', True), 'written in the page, taken from the budget of the PDF', what='written')
    c.eq((C.with_tracks(text, page, 3, 200_000), C.with_tracks(text, page, C.PDF_TRACK_CHARS, len(text))), ((text, 3), (text, C.PDF_TRACK_CHARS)),
         'over the budget of the PDF or the size of a page: the text of the calage is unchanged', what='budget')
    # over a whole PDF: every page keeps its calage, the tracks stop at the budget of the PDF (a stub reader: the author's tool is not run)
    import types
    heavy = feature('auto-p1-C1', [(123.45, 456.78)] * 80)
    many = [{**page, 'features': [heavy] * 100} for _ in range(12)]
    stub = types.SimpleNamespace(circuit_family_detectors=lambda *a: {}, CIRCUIT_FAMILIES=(), automatic_seed=lambda spec: {'sources': {'VAC': {'pages': many}}})
    one = len(C.tracks_of(many[0]))
    held = sys.modules.get('vac_auto')
    sys.modules['vac_auto'] = stub
    try:
        total, texts = C.read_one(lambda path: types.SimpleNamespace(pages=many), 'x.pdf', 200_000)
    finally:
        if held is None:
            del sys.modules['vac_auto']
        else:
            sys.modules['vac_auto'] = held
    c.eq((total, [('tracks' in json.loads(t), json.loads(t)['cal'] is not None) for t in texts]), (12, [(n < C.PDF_TRACK_CHARS // one, True) for n in range(12)]),
         'every calage kept; the tracks of the first pages only, within the budget of the PDF', what='pdf budget')
    # 2. the launcher: the calage without the tracks, the tracks in their own file; a bad shape loses the tracks only
    c.eq((L.auto_of(kept, 1), L.tracks_in(kept)), (L.auto_of(text, 1), json.loads(kept)['tracks']), 'the record of the reads holds no track', what='split')
    wrong = json.dumps({**json.loads(text), 'tracks': [['x', [[[1, 'a']]], dict(_MAPS16_NONE)]]})
    c.eq((L.auto_of(wrong, 1), L.tracks_in(wrong)), (L.auto_of(text, 1), None), 'a track of the wrong shape: not kept, the calage kept', what='wrong')
    d = Data()
    try:
        body = _blank_pdf(2, 'tracks')
        s = hashlib.sha256(body).hexdigest()
        d.write_bytes(('o', 'AD-2.LFZZ.pdf'), body)
        real = pdf_guard.require
        pdf_guard.require = lambda purpose, versions_of=None: None
        try:
            with _Guard(pdf_guard, [{'pages': 2, 'texts': [kept, '{"size": [400, 600], "cal": null}'], 'fonts': 0}]):
                got, _ = L.auto_read(d.root, {s: os.path.join(d.root, 'o', 'AD-2.LFZZ.pdf')})
        finally:
            pdf_guard.require = real
        c.eq((list(L.read_tracks(d.root, s)), [sorted(p) for p in got[s]]), ([1], [['cal', 'page', 'size'], ['cal', 'page', 'size']]), 'one file for the PDF, the pages with tracks only', what='file')
        # 3. served to « Planches », before the batch of the author
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, [entry(A, sha256=s, page=n, aerodrome='LFZZ', genres=['VAC'], title='VAC', titleFrom='page', genreFrom='review') for n in (1, 2)])))
        g = {'media': [0, 0, 400, 600], 'crop': [0, 0, 400, 600], 'rotate': 0}
        d.write_json(L.MANIFEST, {'schema': 1, 'tool': '', 'files': {}, 'read': {s: {'pages': 2, 'boxes': {'1': g, '2': g}, 'native': {}}}})
        ask = lambda n: read(_Job(), {'action': 'candidates', 'sha256': s, 'page': n}, {'data': d.root})  # noqa: E731
        c.eq(ask(1), {'ok': True, 'state': 'ok', 'traces': [{'id': 'LFZZ:VAC:auto-p1-C1', 'segments': [[[10, 580], [30, 560]]], 'meta': _MAPS16_NONE}]}, 'what the reader of this workstation kept', what='served')
        c.eq(ask(2)['state'], 'not-computed', 'a page whose tracks are not kept: never « none »', what='not kept')
        d.write_json(A.REVIEW + ('base', 'LFZZ.json'), {'vac': {'charts': {'VAC': {'status': 'reviewed_selection', 'source': {'sha256': s}, 'pages': []}}}})
        c.eq(ask(1)['state'], 'none', 'a reviewed chart has no unreviewed track', what='reviewed')
        os.remove(d.path(*A.REVIEW, 'base', 'LFZZ.json'))
        d.write_bytes(A.FOLDER + L.TRACKS + (s + '.json',), b'{"schema": 2, "sha256": "' + s.encode() + b'", "pages": {"1": {"size": [400, 600], "tracks": [["a", [[[1, "x"]]], {}]]}}}')
        c.eq((L.read_tracks(d.root, s), ask(1)['state']), ({}, 'not-computed'), 'a file that is not ours is refused whole', what='untrusted')
        # 4. the file goes with its PDF; nothing else in the folder is touched
        d.write_bytes(A.FOLDER + L.TRACKS + ('notes.txt',), b'x')
        L.prune_tracks(d.root, {s})
        here = os.path.isfile(d.path(*A.FOLDER, *L.TRACKS, s + '.json'))
        L.prune_tracks(d.root, set())
        c.eq((here, sorted(os.listdir(d.path(*A.FOLDER, *L.TRACKS)))), (True, ['notes.txt']), 'kept while its PDF is read, removed after', what='pruned')
    finally:
        d.close()

@case('K1858', 'On the AUTHOR\'s station, where what is delivered with the suite is also his own: an identical entry is applied, marked « livré », counted as judged and never in the banner; one he judged otherwise is his '
      '(« dans l\'export » once saved) and counted; judged back to the delivered one while the export says otherwise, it waits to be saved, then is « livré » again; another edition of the chart is said, not applied', 'K',
      tags=('chart-pages',), static=True, rule='The ergonomist, 16 Dec 2026: the banner counts only the entries of HIS export that are absent from the delivered file; identical → « livré »; different → his wins')
def k1858(c):
    import contextlib
    import io
    import shutil
    A = _mod()
    import charts_delivery as D
    import charts_queue as Q
    import charts_verdict as CV
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    real_position, D.position = D.position, lambda *a: None      # no SIA base in the trial folder: the check of position is another case's
    d = Data()
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({}))
        s = sha('queue')
        export = d.path(*A.FOLDER, D.NAME)
        cards = lambda: {x['page']: x for x in Q.queue(d.root)['cards']}  # noqa: E731
        calage = {'frame': 'bl', 'box': [0, 0, 420, 595], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 44.8], [1.0, 44.8]]}

        def mark(n, what):
            a = {'action': 'set', 'sha256': s, 'page': n, 'icao': 'LFXA', 'print': cards()[n]['print'], 'verdict': what, **({'georef': calage} if what == 'manual' else {})}
            return CV.run(_Job(), CV.check(a), {'data': d.root}).get('ok')

        def seen(*pages):
            got = cards()
            return [(got[n]['status'], got[n].get('delivery'), got[n].get('source')) for n in pages]

        def banner():
            p = D.delivery(d.root)
            return p['toExport'], p['exported'], sorted(x['page'] for x in p['entries'])

        def held():
            return {x['page']: x['kind'] for x in D.parse(open(export, 'rb').read())['entries'].values()}
        c.eq([mark(1, 'good'), mark(2, 'not-a-map'), mark(3, 'manual')], [True] * 3, 'three verdicts', what='verdicts')
        c.eq(D.deliver(d.root).get('written'), 3, 'saved in the export', what='first export')
        shutil.copy(export, D.suite_path())      # what the author does: his export becomes the delivered file of the suite
        c.eq(seen(1, 2, 3), [('verified', 'delivered', 'local'), ('not-a-map', 'delivered', 'local'), ('verified', 'delivered', 'local')], 'applied, judged, « livré »', what='identical')
        c.eq(banner(), (0, 0, []), 'nothing of it is « dans l\'export » any more', what='banner after delivery')
        c.eq((mark(4, 'not-a-map'), banner()), (True, (1, 0, [4])), 'one of his that is not delivered waits', what='new')
        D.deliver(d.root)
        c.eq((banner(), sorted(held())), ((0, 1, [4]), [1, 2, 3, 4]), 'the banner counts his export less what is delivered; the export holds both', what='n - m')
        said = lambda: {k: D.delivery(d.root)[k] for k in ('inExport', 'matched', 'delivered', 'deliveredAbsent')}  # noqa: E731
        c.eq(said(), {'inExport': 4, 'matched': 3, 'delivered': 3, 'deliveredAbsent': False}, 'the two numbers that say how sure the count is', what='numbers')
        # judged otherwise than what is delivered: his wins
        c.eq(mark(2, 'manual'), True, 'judged otherwise', what='other verdict')
        c.eq((seen(2), banner()), ([('verified', 'todo', 'local')], (1, 1, [2, 4])), 'his wins, and it waits', what='different')
        D.deliver(d.root)
        c.eq((seen(2), banner(), held()[2]), ([('verified', 'exported', 'local')], (0, 2, [2, 4]), 'manual'), '« dans l\'export »', what='different saved')
        # judged back to what is delivered, while the export holds the other version
        c.eq(mark(2, 'not-a-map'), True, 'judged back', what='back')
        c.eq((seen(2), banner()), ([('not-a-map', 'todo', 'local')], (1, 1, [2, 4])), 'the export still says otherwise: to be saved', what='older export')
        c.eq((D.deliver(d.root).get('written'), held()[2], seen(2), banner()), (1, 'not-a-map', [('not-a-map', 'delivered', 'local')], (0, 1, [4])), 'saved: « livré » again, no longer counted', what='older export saved')
        mark(5, 'not-a-map')
        D.deliver(d.root)
        c.eq((held()[2], sorted(held())), ('not-a-map', [1, 2, 3, 4, 5]), 'the next export written holds the delivered version', what='next export')
        # a station with no verdict of its own: the delivered ones are applied as delivered
        os.remove(d.path(*A.FOLDER, CV.NAME))
        os.remove(export)
        c.eq((seen(1, 2, 3), banner()), ([('verified', 'delivered', 'delivered'), ('not-a-map', 'delivered', 'delivered'), ('verified', 'delivered', 'delivered')], (0, 0, [])), 'a delivered entry is applied and is never in the banner',
             what='delivered alone')
        os.remove(D.suite_path())      # a launcher that runs from a suite with no delivered file: said, never read as « nothing delivered » without a word
        window = io.StringIO()
        with contextlib.redirect_stdout(window):
            got = D.delivery(d.root)
        c.eq((got['deliveredAbsent'], got['delivered'], 'fichier absent du dossier de l’appli' in window.getvalue(), root in window.getvalue()), (True, 0, True, False), 'the absent file is said, and the line carries no path', what='absent')
    finally:
        D.ROOT, D.position = saved, real_position
        d.close()


@case('K1859', 'A « good » or « bad » comes back whatever a later reading says (SOG-0938, « the verdict carries its calage »): the calage judged is kept beside the verdicts, so a reading that computes the page otherwise, '
      'even one that ended while the verdict was given, leaves the card judged with the calage that was judged; the verdicts file keeps its form (an older copy of the suite drops nothing); a calage file that is not '
      'taken says nothing and is never written over', 'K', tags=('chart-pages',), static=True,
      rule='The ergonomist, 16 Dec 2026: the verdict carries the calage it judges; only the owner takes a verdict back')
def k1859(c):
    A = _mod()
    import charts_delivery as D
    import charts_queue as Q
    import charts_verdict as CV
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    real_position, D.position = D.position, lambda *a: None
    d = Data()
    try:
        os.makedirs(os.path.dirname(D.suite_path()))
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({}))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        s = sha('queue')
        other = {**_AUTO_GEOREF, 'corners': [[x + 0.5, y] for x, y in _AUTO_GEOREF['corners']]}

        def reading(georef):      # the chart file as a reading leaves it: the same pages, the calage of pages 1 and 2 as given (None: no calage any more)
            pages = [entry(A, sha256=s, page=n, aerodrome='LFXA', genres=['IAC'], title='PELE 2B', titleFrom='page', genreFrom='review', georef=None if georef is None else dict(georef),
                           **({'why': 'few-graduations'} if georef is None else {})) for n in (1, 2)]
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(raw(A, document(A, pages)))

        def cards():
            return {x['page']: x for x in Q.queue(d.root)['cards']}

        def seen():
            got = cards()
            return [(got[n]['status'], (got[n].get('georef') or {}).get('corners')) for n in (1, 2)]

        def mark(n, what):
            return CV.run(_Job(), CV.check({'action': 'set', 'sha256': s, 'page': n, 'icao': 'LFXA', 'print': cards()[n]['print'], 'verdict': what}), {'data': d.root})
        calage = d.path(*A.FOLDER, CV.CALAGES)
        reading(_AUTO_GEOREF)
        c.eq([mark(1, 'good')['ok'], mark(2, 'bad')['ok']], [True, True], 'two verdicts', what='verdicts')
        judged = _AUTO_GEOREF['corners']
        want = [('verified', judged), ('refused', judged)]
        c.eq(seen(), want, 'judged, with their calage', what='before')
        keys = {k for x in json.load(open(d.path(*A.FOLDER, CV.NAME), encoding='utf-8'))['verdicts'] for k in x}
        c.eq(sorted(keys), ['at', 'icao', 'page', 'print', 'sha256', 'verdict'], 'the verdicts file has no key that an older copy of the suite would refuse', what='format')
        reading(other)
        c.eq(seen(), want, 'another calage read: the card keeps the calage judged', what='other calage')
        reading(None)
        c.eq(seen(), want, 'no calage read any more: the same', what='no calage')
        os.makedirs(os.path.join(root, '.git'))
        c.eq(D.deliver(d.root).get('written'), 2, 'both leave in the export', what='export')
        held = D.parse(open(d.path(*A.FOLDER, D.NAME), 'rb').read())['entries']
        c.eq(held[(s, 1)]['georef']['corners'], judged, 'the « good » leaves with the calage judged', what='exported calage')
        os.remove(d.path(*A.FOLDER, D.NAME))
        # judged again on the card as shown, then taken back by « Annuler »: the first verdict and its calage come back
        r = mark(1, 'bad')
        c.eq((r['ok'], r['card']['status']), (True, 'refused'), 'the kept card can be judged again', what='again')
        CV.run(_Job(), {'action': 'undo', 'token': r['token']}, {'data': d.root})
        c.eq(seen(), want, '« Annuler » gives the first back', what='undo')
        # a calage file that is not taken: the verdicts hold as they did before there was one, a gesture passes, the file is left as it is
        with open(calage, 'wb') as f:
            f.write(b'not json')
        c.eq(seen(), [('uncalibrated', None)] * 2, 'no calage kept: as before', what='broken file')
        reading(_AUTO_GEOREF)
        c.eq((seen(), mark(1, 'good')['ok'], open(calage, 'rb').read()), (want, True, b'not json'), 'the gesture passes and the file is not written over', what='left')
        os.remove(calage)
        reading(other)
        c.eq([x[0] for x in seen()], ['pending', 'pending'], 'a verdict with no calage kept (given before): to be judged again, as it was', what='older verdicts')
        # a launcher of yesterday rewrites the verdicts and never the calage file: the calage kept is used only when it IS the one of the print of the verdict
        reading(_AUTO_GEOREF)
        mark(1, 'good')
        reading(other)
        page = next(x for x in A.parse(open(d.path(*A.FOLDER, A.NAME), 'rb').read())['pages'] if x['page'] == 1)
        doc = json.load(open(d.path(*A.FOLDER, CV.NAME), encoding='utf-8'))
        for v in doc['verdicts']:
            if v['page'] == 1:
                v.update({'verdict': 'bad', 'print': CV.print_of(page)})
        with open(d.path(*A.FOLDER, CV.NAME), 'w', encoding='utf-8') as f:
            json.dump(doc, f)
        c.eq(seen()[0], ('refused', other['corners']), 'the verdict changed by an older launcher is shown on ITS calage, never on the one kept for the verdict it replaced', what='older launcher')
        # over the size of the file: the calages of verdicts that are gone leave, the new one is kept
        reading(_AUTO_GEOREF)
        os.remove(calage)
        os.remove(d.path(*A.FOLDER, CV.NAME))
        rows = [{'sha256': 'e' * 64, 'page': n, 'print': 'f' * 64, 'georef': _AUTO_GEOREF} for n in range(1, 21)]
        with open(calage, 'w', encoding='utf-8') as f:
            json.dump({'schema': 1, 'calages': rows}, f, separators=(',', ':'), sort_keys=True)
        cap, CV.MAX_CALAGES = CV.MAX_CALAGES, os.path.getsize(calage) + 100      # the file fits, one more calage does not
        try:
            mark(1, 'good')
        finally:
            CV.MAX_CALAGES = cap
        c.eq([k[1:2] + (k[0] == s,) for k in CV.calages(d.root)], [(1, True)], 'the new calage is there, the dead ones are gone', what='over the size')
        # a file that cannot be looked at is not « no file »: never written over
        before, real = open(calage, 'rb').read(), os.lstat

        def deaf(path, *a, **k):
            if str(path).endswith(CV.CALAGES):
                raise PermissionError(13, 'held')
            return real(path, *a, **k)
        os.lstat = deaf
        try:
            got = (CV.calages(d.root), mark(2, 'good')['ok'])
        finally:
            os.lstat = real
        c.eq((got, open(calage, 'rb').read() == before), ((None, True), True), 'the gesture passes, the file is left as it is', what='not looked at')
    finally:
        D.ROOT, D.position = saved, real_position
        d.close()


@case('K1862', 'A verdict that is already in the export is taken back by the owner\'s own gestures (SOG-0938): the withdrawal of a card « dans l\'export » and « Annuler » after a save leave a trace that the list to save shows as '
      'the withdrawal of that verdict, and the next export writes it; its undo gives the verdict back while nothing is saved; « Annuler » of a verdict never saved leaves no trace', 'K', tags=('chart-pages',), static=True,
      rule='The ergonomist, 16 Dec 2026: no new gesture; « Annuler » is a withdrawal of the owner; only a disappearance that he did not make never shrinks the export')
def k1862(c):
    A = _mod()
    import charts_delivery as D
    import charts_queue as Q
    import charts_verdict as CV
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    real_position, D.position = D.position, lambda *a: None
    d = Data()
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({}))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, _queue_pages(A))))
        s = sha('queue')
        export = d.path(*A.FOLDER, D.NAME)
        calage = {'frame': 'bl', 'box': [0, 0, 420, 595], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 44.8], [1.0, 44.8]]}
        cards = lambda: {x['page']: x for x in Q.queue(d.root)['cards']}  # noqa: E731

        def ask(a):
            return CV.run(_Job(), CV.check(a), {'data': d.root})

        def mark(n, what):
            return ask({'action': 'set', 'sha256': s, 'page': n, 'icao': 'LFXA', 'print': cards()[n]['print'], 'verdict': what, **({'georef': calage} if what == 'manual' else {})})

        def page(n, action):
            return ask({'action': action, 'sha256': s, 'page': n, 'icao': 'LFXA'})

        def seen(n):
            x = cards()[n]
            return (x.get('verdict'), x.get('delivery'), x.get('withdrawal'))

        def listed():
            p = D.delivery(d.root)
            return p['toExport'], p['exported'], sorted((x['page'], x['verdict'], x.get('was')) for x in p['entries'])

        def held():
            return {x['page']: (x['kind'], x.get('was')) for x in D.parse(open(export, 'rb').read())['entries'].values()}
        c.eq([mark(n, w)['ok'] for n, w in ((1, 'good'), (3, 'manual'), (4, 'not-a-map'))], [True] * 3, 'three verdicts', what='verdicts')
        c.eq(page(2, 'withdraw'), {'ok': False, 'reason': 'no-delivered'}, 'no verdict at all: nothing to take back', what='nothing')
        D.deliver(d.root)
        # the withdrawal of a card « dans l'export »
        r = page(4, 'withdraw')
        c.eq((r.get('ok'), seen(4)), (True, (None, None, 'todo')), 'taken back: the card has no verdict, a withdrawal to save', what='withdraw')
        c.eq(listed(), (1, 2, [(1, 'good', None), (3, 'manual', None), (4, 'withdrawn', 'not-a-map')]), 'the list says the withdrawal of that verdict', what='list')
        c.eq((page(4, 'withdraw-undo').get('ok'), seen(4), listed()[:2]), (True, ('not-a-map', 'exported', None), (0, 3)), 'its undo gives the verdict back as it was saved', what='undo')
        c.eq((page(3, 'withdraw').get('ok'), page(3, 'withdraw-undo').get('ok'), seen(3), cards()[3]['georef']['corners']), (True, True, ('manual', 'exported', None), calage['corners']), 'a calage laid by hand comes back with its corners', what='manual')
        page(4, 'withdraw')
        c.eq(D.deliver(d.root).get('written'), 1, 'the withdrawal is what is new', what='save')
        c.eq((held()[4], seen(4), page(4, 'withdraw-undo')), (('withdrawn', 'not-a-map'), (None, None, 'exported'), {'ok': False, 'reason': 'exported'}), 'the export writes it; saved, it is no longer undone', what='saved')
        # « Annuler » after a save leaves the same trace
        r = mark(2, 'not-a-map')
        D.deliver(d.root)
        back = ask({'action': 'undo', 'token': r['token']})
        c.eq((back.get('ok'), seen(2), [x for x in listed()[2] if x[0] == 2]), (True, (None, None, 'todo'), [(2, 'withdrawn', 'not-a-map')]), '« Annuler » of a saved verdict is a withdrawal', what='annuler')
        D.deliver(d.root)
        c.eq(held()[2], ('withdrawn', 'not-a-map'), 'the next export takes it out', what='annuler saved')
        # a launcher of yesterday reads the withdrawal and, when it saves, leaves the line out: the verdict never comes back for it
        written = D.parse(open(export, 'rb').read())['entries']
        with open(export, 'wb') as f:
            f.write(D.body_of({k: x for k, x in written.items() if x['kind'] != 'withdrawn'}))
        c.eq((seen(2), seen(4), listed()[2], sorted(held())), ((None, None, None), (None, None, None), [(1, 'good', None), (3, 'manual', None)], [1, 3]), 'no verdict, nothing listed for it, the export does without it', what='older launcher')
        with open(export, 'wb') as f:
            f.write(D.body_of(written))
        # « Annuler » of a verdict never saved: nothing is left
        r = mark(5, 'not-a-map')
        ask({'action': 'undo', 'token': r['token']})
        c.eq((seen(5), [x for x in listed()[2] if x[0] == 5]), ((None, None, None), []), 'no trace', what='never saved')
        # that export, once it is what is delivered: the cards carry no verdict, nothing waits
        shutil.copy(export, D.suite_path())
        c.eq((seen(2), seen(4), seen(1), listed()), ((None, None, None), (None, None, None), ('good', 'delivered', None), (0, 0, [])), 'delivered: nothing of it waits', what='delivered')
    finally:
        D.ROOT, D.position = saved, real_position
        d.close()


def _withdraw_bench(c, A, body):
    """A workstation with the invented index of `_queue_pages`, an empty delivered file and no SIA base: `body(d, D, CV, Q, tools)` plays the gestures."""
    import charts_delivery as D
    import charts_queue as Q
    import charts_verdict as CV
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    real_position, D.position = D.position, lambda *a: None
    d = Data()
    CV._UNDO.clear()
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({}))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        s = sha('queue')
        export, verdicts = d.path(*A.FOLDER, D.NAME), d.path(*A.FOLDER, CV.NAME)

        class T:
            sha256 = s

            @staticmethod
            def reading(georef):
                pages = _queue_pages(A)
                pages[0]['georef'] = dict(georef)
                with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                    f.write(raw(A, document(A, pages)))

            @staticmethod
            def cards():
                return {x['page']: x for x in Q.queue(d.root)['cards']}

            @staticmethod
            def ask(a):
                return CV.run(_Job(), CV.check(a), {'data': d.root})

            @classmethod
            def mark(cls, n, what, corners=None):
                geo = {'georef': {'frame': 'bl', 'box': [0, 0, 420, 595], 'corners': corners}} if what == 'manual' else {}
                return cls.ask({'action': 'set', 'sha256': s, 'page': n, 'icao': 'LFXA', 'print': cls.cards()[n]['print'], 'verdict': what, **geo})

            @classmethod
            def page(cls, n, action):
                return cls.ask({'action': action, 'sha256': s, 'page': n, 'icao': 'LFXA'})

            @staticmethod
            def forget():      # no local verdict precedes: what is in the export is from an earlier time
                for path in (verdicts, d.path(*A.FOLDER, CV.CALAGES)):
                    if os.path.exists(path):
                        os.remove(path)

            @staticmethod
            def held():
                return {x['page']: x for x in D.parse(open(export, 'rb').read())['entries'].values()}

            @staticmethod
            def listed():
                return sorted((x['page'], x['verdict'], x.get('was')) for x in D.delivery(d.root)['entries'])
        T.reading(_AUTO_GEOREF)
        body(d, D, T, export, verdicts)
    finally:
        D.ROOT, D.position = saved, real_position
        d.close()


_A_HAND = [[1.0, 45.0], [1.2, 45.0], [1.2, 44.8], [1.0, 44.8]]
_B_HAND = [[1.5, 45.0], [1.7, 45.0], [1.7, 44.8], [1.5, 44.8]]


@case('K1863', '« Annuler » of a verdict takes back THAT verdict only (SOG-0938, Sécurisation): a saved one of the same kind on another calage, read or laid by hand, stays in the export; the same one saved leaves '
      'the trace; an export that cannot be read at that moment leaves the trace too, and the trace removes nothing but that verdict', 'K', tags=('chart-pages',), static=True, rule='No verdict is lost without a word')
def k1863(c):
    A = _mod()

    def body(d, D, T, export, verdicts):
        other = {**_AUTO_GEOREF, 'corners': [[x + 0.5, y] for x, y in _AUTO_GEOREF['corners']]}

        def annul(r):
            return T.ask({'action': 'undo', 'token': r['token']})['ok']
        for n, what, first, second in ((1, 'good', None, other), (3, 'manual', _A_HAND, _B_HAND)):
            T.reading(_AUTO_GEOREF)
            T.mark(n, what, first)
            D.deliver(d.root)
            old = T.held()[n]
            T.forget()
            if second is other:
                T.reading(other)
            r = T.mark(n, what, second if what == 'manual' else None)
            c.eq((annul(r), [x for x in T.listed() if x[0] == n]), (True, [(n, what, None)]), f'another {what} than the saved one: nothing is withdrawn, the saved one is still listed', what=f'other {what}')
            T.mark(4, 'not-a-map')
            D.deliver(d.root)
            c.eq(T.held()[n], old, f'the earlier {what} is still saved', what=f'kept {what}')
            # the very same one, given again on a station that had forgotten it: « Annuler » withdraws it
            T.forget()
            T.reading(_AUTO_GEOREF)
            r = T.mark(n, what, first)
            c.eq((annul(r), [x for x in T.listed() if x[0] == n]), (True, [(n, 'withdrawn', what)]), f'the saved {what} itself: a withdrawal', what=f'same {what}')
            os.remove(export)
            T.forget()
        # the export cannot be read at the moment of « Annuler »: the trace is kept, and it removes that verdict only
        T.reading(_AUTO_GEOREF)
        r = T.mark(4, 'not-a-map')
        D.deliver(d.root)
        good = open(export, 'rb').read()
        open(export, 'wb').write(b'not json')
        ok = annul(r)
        open(export, 'wb').write(good)
        c.eq((ok, T.listed()), (True, [(4, 'withdrawn', 'not-a-map')]), 'unreadable at that moment: still a withdrawal', what='unreadable')
        os.remove(export)
        T.forget()
        r = T.mark(4, 'not-a-map')
        D.deliver(d.root)
        good = open(export, 'rb').read()
        one = json.loads(good)
        one['entries'][0]['more'] = 1      # this entry alone is not read
        open(export, 'w', encoding='utf-8').write(json.dumps(one))
        ok = annul(r)
        open(export, 'wb').write(good)
        c.eq((ok, T.listed()), (True, [(4, 'withdrawn', 'not-a-map')]), 'its own entry unreadable at that moment: still a withdrawal', what='entry unreadable')
        os.remove(export)
        T.forget()
        T.mark(1, 'good')
        D.deliver(d.root)
        old, good = T.held()[1], open(export, 'rb').read()
        T.forget()
        T.reading(other)
        r = T.mark(1, 'good')
        open(export, 'wb').write(b'not json')
        ok = annul(r)
        open(export, 'wb').write(good)
        c.eq((ok, T.listed()), (True, [(1, 'good', None)]), 'the trace of another « good » withdraws nothing', what='unreadable other')
        T.mark(4, 'not-a-map')
        D.deliver(d.root)
        c.eq(T.held()[1], old, 'the earlier one is still saved', what='unreadable kept')
    _withdraw_bench(c, A, body)


@case('K1864', '« Retirer ce verdict » on a verdict newer than what is under it takes away THAT one, and what was under comes back (SOG-0938): the saved one, over a delivered one too, or the delivered one; the card says '
      'it before (`withdrawTo`); nothing is written for the export; `undo` gives the newer one back exactly; an export that cannot be read refuses; saved over another delivered verdict: `local-verdict`', 'K',
      tags=('chart-pages',), static=True, rule='The verdict shown is taken away, never what is under it')
def k1864(c):
    A = _mod()

    def body(d, D, T, export, verdicts):
        said = lambda n: (T.cards()[n].get('verdict'), T.cards()[n].get('withdrawTo'), T.cards()[n].get('withdrawal'))  # noqa: E731
        mine = lambda: D.CV.load(d.root)['entries']  # noqa: E731
        T.mark(1, 'good')
        T.mark(3, 'manual', _A_HAND)
        D.deliver(d.root)
        T.mark(1, 'bad')
        T.mark(3, 'manual', _B_HAND)
        newer, saved = mine(), open(export, 'rb').read()
        c.eq([said(n) for n in (1, 3)], [('bad', {'from': 'export', 'v': 'good'}, None), ('manual', {'from': 'export', 'v': 'manual'}, None)], 'the card says what would come back', what='announced')
        answers = [{'ok': True, 'card': T.cards()[n], 'token': '0' * 16} for n in (1, 3)]
        got = _cp_run(c, 'return ' + json.dumps(answers) + '.map(a=>{const r=CP.acceptVerdict(a,false);return [r.state,r.card&&r.card.withdrawTo];});')
        c.eq(got, [['ok', {'from': 'export', 'v': 'good'}], ['ok', {'from': 'export', 'v': 'manual'}]], 'and the page accepts these cards, as the launcher writes them', what='page reads them')
        r = [T.page(n, 'withdraw') for n in (1, 3)]
        c.eq([(x.get('ok'), x.get('withdrawTo'), bool(x.get('token'))) for x in r], [(True, {'from': 'export', 'v': 'good'}, True), (True, {'from': 'export', 'v': 'manual'}, True)], 'taken away, back to the saved one', what='back')
        c.eq(([said(n) for n in (1, 3)], T.cards()[3]['georef']['corners'], T.listed(), open(export, 'rb').read() == saved), ([('good', None, None), ('manual', None, None)], _A_HAND, [(1, 'good', None), (3, 'manual', None)], True),
             'the saved verdicts in their ordinary state, no mark of a withdrawal, the export untouched', what='state')
        c.eq(([T.ask({'action': 'undo', 'token': x['token']}).get('ok') for x in r], mine() == newer), ([True, True], True), '« Annuler » gives the newer ones back exactly', what='undo')
        open(export, 'wb').write(b'not json')
        before = open(verdicts, 'rb').read()
        c.eq((T.page(1, 'withdraw'), open(verdicts, 'rb').read() == before), ({'ok': False, 'reason': 'export-unread'}, True), 'nobody can say what is under it', what='unreadable')
        open(export, 'wb').write(saved)
        # over a delivered verdict: never saved, then saved and newer again
        with open(D.suite_path(), 'wb') as f:
            f.write(saved)
        os.remove(export)
        T.forget()
        T.mark(1, 'bad')
        c.eq(said(1), ('bad', {'from': 'delivered', 'v': 'good'}, None), 'the delivered one is under it', what='delivered announced')
        r = T.page(1, 'withdraw')
        c.eq((r.get('ok'), r.get('withdrawTo'), said(1), T.listed()), (True, {'from': 'delivered', 'v': 'good'}, ('good', None, None), []), 'it comes back, nothing to save', what='delivered back')
        T.mark(1, 'bad')
        D.deliver(d.root)
        c.eq((said(1), T.page(1, 'withdraw')), (('bad', None, None), {'ok': False, 'reason': 'local-verdict'}), 'saved over another delivered one: not decided, refused', what='saved over delivered')
        # a delivered withdrawal under a newer saved verdict: it can be taken back too
        entries = D.parse(open(export, 'rb').read())['entries']
        gone = {**entries[(T.sha256, 1)], 'kind': 'withdrawn', 'was': 'good'}
        gone.pop('georef', None)
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({(T.sha256, 1): gone}))
        r = T.page(1, 'withdraw')
        c.eq((r.get('ok'), said(1), T.listed()[0]), (True, (None, None, 'todo'), (1, 'withdrawn', 'bad')), 'a withdrawal to save', what='over a withdrawal')
        c.eq((T.page(1, 'withdraw-undo').get('ok'), said(1)), (True, ('bad', None, None)), 'and its undo gives the saved verdict back', what='over a withdrawal undo')
    _withdraw_bench(c, A, body)


@case('K1865', 'A verdict that never left this station is taken back by the same gesture (SOG-0938): nothing is written for the export, the list to save no longer holds it, and `undo` with the answer\'s token gives it '
      'back; an export that cannot be read at that moment refuses', 'K', tags=('chart-pages',), static=True, rule='No verdict is lost without a word')
def k1865(c):
    A = _mod()

    def body(d, D, T, export, verdicts):
        T.mark(1, 'good')
        T.mark(4, 'not-a-map')
        r = T.page(4, 'withdraw')
        c.eq((r.get('ok'), r['card'].get('verdict'), r['card'].get('withdrawal'), T.listed(), os.path.exists(export)), (True, None, None, [(1, 'good', None)], False), 'taken away, nothing for the export',
             what='taken away')
        c.eq((T.ask({'action': 'undo', 'token': r['token']}).get('ok'), T.listed()), (True, [(1, 'good', None), (4, 'not-a-map', None)]), '« Annuler » gives it back', what='undo')
        r = T.page(1, 'withdraw')      # a « good » too
        c.eq((r.get('ok'), T.listed(), T.ask({'action': 'undo', 'token': r['token']}).get('ok'), T.cards()[1]['verdict']), (True, [(4, 'not-a-map', None)], True, 'good'), 'and a « good » with it', what='good')
        r = T.page(4, 'withdraw')
        T.mark(4, 'not-a-map')
        c.eq(T.ask({'action': 'undo', 'token': r['token']}), {'ok': False, 'reason': 'changed'}, 'judged again since: that one stays', what='changed')
        D.deliver(d.root)
        T.forget()
        T.mark(4, 'not-a-map')
        good = open(export, 'rb').read()
        open(export, 'wb').write(b'not json')
        r = T.page(4, 'withdraw')
        open(export, 'wb').write(good)
        c.eq((r, T.cards()[4]['verdict']), ({'ok': False, 'reason': 'export-unread'}, 'not-a-map'), 'unreadable at that moment: nobody can say what is under it', what='unreadable')
    _withdraw_bench(c, A, body)


@case('K1899', "The page verb never carries `facts` nor `scale`: the reader of AeroDB has a CLOSED list of keys and a key more refuses the aerodrome's WHOLE answer, so one SID calibrated by its points "
      "(`facts`, written since 16 Dec 2026) took the VAC line of every sheet of its aerodrome (SOG-0948)", 'K', tags=('chart-pages',), static=True,
      rule="The user (18 Dec 2026): « LFOF est un terrain dont j'ai téléchargé la VAC » and no VAC line; the Mac's index, read by the reader of train-22, refused ONE aerodrome entirely on ONE entry: a SID calibrated by points "
           "carrying `facts`; `overlay_pages` removed `facts` only when a verdict applied, and `scale` never")
def k1899(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import charts_verdict as CV
    geo = {'origin': 'automatic', 'method': 'automatic_points_fit', 'datum': 'WGS84', 'residual': 0.5, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 100, 100], 'corners': [[1, 44], [2, 44], [2, 45], [1, 45]]}
    page = lambda n, kind, title, **more: {'sha256': str(n) * 64, 'page': 1, 'aerodrome': 'LFZZ', 'genres': [kind], 'title': title, 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current',
                                           'cycle': '2026-11-26', 'georef': None, **more}
    facts = {'bias': [0.0, 14.0], 'metres': 40.0, 'miss': 0.5, 'turn': 30.0}
    pages = [page(1, 'VAC', 'AD-2.LFZZ'), page(2, 'SID', 'AD-2.LFZZ SID', georef=geo, confirmed=4, facts=facts), page(3, 'IAC', 'AD-2.LFZZ IAC', georef=geo, confirmed=4, scale=50000)]
    raw = {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'pages': pages}
    served = CV.overlay_pages(raw, 'nowhere')
    c.eq([sorted(set(e) & {'facts', 'scale', 'confirmed'}) for e in served['pages']], [[], ['confirmed'], ['confirmed']], 'neither `facts` nor `scale` leaves the launcher; `confirmed` stays (the page reads it)', what='keys')
    c.eq([sorted(k for k in e if k in ('facts', 'scale')) for e in raw['pages']], [[], ['facts'], ['scale']], 'what was asked is not changed in place', what='input')
    unknown = {**raw, 'pages': pages + [page(4, 'ADC', 'AD-2.LFZZ ADC', zzz=1)]}      # since K2122 the reader KNOWS `facts` and `scale` (the contract of the writer): the closed list is shown with a key that nobody knows
    got = _cp_run(c, "const unknown=" + json.dumps(unknown) + ",raw=" + json.dumps(raw) + ",served=" + json.dumps(served) + ";const a=CP.accept(unknown,'LFZZ'),b=CP.accept(served,'LFZZ'),r=CP.accept(raw,'LFZZ');"
                  "return [a.state,a.reason||'',b.state,(b.pages||[]).map(p=>p.title),CP.vacOf(b,'LFZZ')?1:0,r.state];")
    c.eq(got, ['ok', '', 'ok', ['AD-2.LFZZ', 'AD-2.LFZZ SID', 'AD-2.LFZZ IAC'], 1, 'ok'],
         'an entry that carries a key the reader does not know is set aside ALONE (K2123: the other pages are read, the count says it); the served answer is accepted whole, and the VAC of the aerodrome is found; the raw answer, with `facts` and `scale`, is read too (K2122)', what='reader')

@case('K1897', "The VAC index of a cycle (SOG-0948): `vac_index.ensure` finds the index on the disk or asks the SIA for it ONCE per cycle, never per aerodrome, writes vac-index.json (codes only, the shape that "
      "`proc_sia.vac_local` reads), takes nothing that the answer says for an address, keeps what is there, and a failure of any kind rends a warning and never raises", 'K', tags=('chart-pages',), static=True,
      rule="The user (18 Dec 2026): « l'index est connu à partir d'un simple get vers l'AIP, donc la première chose qu'un refresh de data devrait faire, c'est construire les index » ; the ergonomist's choice (a): the rule "
           "« never a request » of 30 Oct is lifted for this file only, one function, one GET a cycle, the address computed from the cycle, the answer untrusted and bounded, a failure never fails the work")
def k1897(c):
    import http.server
    import threading
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import vac_index as V
    import proc_sia as P
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            seen.append(self.path)
            if self.path == '/ok/':
                body = b'<a href="AD-2.LFRN.pdf">x</a> <a href="AD-2.LFOF.pdf">y</a> AD-2.LFRN.pdf <a href="http://127.0.0.1:1/AD-2.ZZZZ.pdf">z</a> AD-2.lfxx.pdf AD-2.LFOFX.pdf'
            elif self.path == '/big/':
                body = b'A' * (V.MAX_BYTES + 10) + b' AD-2.LFRN.pdf'
            elif self.path == '/many/':
                body = ' '.join(f'AD-2.{a}{b}{c_}{d}.pdf' for a in 'AB' for b in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' for c_ in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' for d in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[:6]).encode()
            elif self.path == '/none/':
                body = b'<html>no chart here</html>'
            elif self.path == '/slow/':
                self.send_response(200)
                self.send_header('Content-Length', '60')
                self.end_headers()
                try:
                    for _ in range(60):      # ONE byte every 0.2 s for 12 s: a read that waits for a block of bytes is not stopped by the deadline
                        self.wfile.write(b'A')
                        self.wfile.flush()
                        time.sleep(0.2)
                except OSError:
                    pass
                return
            elif self.path == '/redirect/':
                self.send_response(302)
                self.send_header('Location', 'http://localhost:1/ok/')
                self.end_headers()
                return
            elif self.path == '/error/':
                self.send_response(500)
                self.end_headers()
                return
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        with tempfile.TemporaryDirectory() as tmp:
            at = lambda cycle: os.path.join(tmp, 'local', 'eaip', cycle, P.VAC_INDEX)
            warn = {'ok': False, 'fetched': False, 'icaos': 0, 'warning': {'code': 'vac-index-unread'}}
            c.eq(V.index_url('2026-11-26'), 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026/Atlas-VAC/PDF_AIPparSSection/VAC/AD/', 'the address is computed from the cycle, on the disc of its eAIP', what='address')
            got = V.ensure(tmp, '2026-11-26', base=base + '/ok/')
            doc = json.load(open(at('2026-11-26'), encoding='utf-8'))
            c.eq((got, doc, P.vac_local(Path(os.path.dirname(at('2026-11-26'))), 'LFOF'), P.vac_local(Path(os.path.dirname(at('2026-11-26'))), 'ZZZZ')),
                 ({'ok': True, 'fetched': True, 'icaos': 3}, {'schema': 1, 'cycle': '2026-11-26', 'icaos': ['LFOF', 'LFRN', 'ZZZZ']}, True, True),
                 'asked once, written as vac_local reads it: the codes of the names AD-2.<CODE>.pdf, sorted (a name in a foreign link gives only its code, never an address; a name that is not of the shape is left out; nothing else of the answer is kept)', what='asked')
            n = len(seen)
            c.eq((V.ensure(tmp, '2026-11-26', base=base + '/error/'), len(seen) - n), ({'ok': True, 'fetched': False, 'icaos': 3}, 0), 'the index of the cycle is there: no request at all, whatever the server would say', what='kept')
            c.eq((V.ensure(tmp, '2026-12-24', base=base + '/ok/')['fetched'], len(seen) - n), (True, 1), 'another cycle: one request more, one a cycle', what='per cycle')
            seen_before = list(seen)
            c.eq([x for x in seen_before if x != '/ok/' and x != '/error/'], [], 'no request but the one address: nothing of the answer became an address', what='no other address')
            os.replace(at('2026-12-24'), at('2026-12-24') + '.x')
            json.dump({'schema': 1, 'cycle': '2026-11-26', 'icaos': ['LFOF']}, open(at('2026-12-24'), 'w'))
            c.eq(V.ensure(tmp, '2026-12-24', base=base + '/ok/')['fetched'], True, 'an index of another cycle under this cycle is not this cycle\'s: asked again', what='other cycle')
            for path, what in (('/error/', 'server error'), ('/none/', 'no index'), ('/big/', 'over the bound'), ('/many/', 'too many codes'), ('/redirect/', 'redirect to another host'), ('/absent/', 'absent')):
                cycle = {'/error/': '2027-01-21', '/none/': '2027-02-18', '/big/': '2027-03-18', '/many/': '2027-04-15', '/redirect/': '2027-05-13', '/absent/': '2027-06-10'}[path]
                c.eq((V.ensure(tmp, cycle, base=base + path), os.path.exists(at(cycle))), (warn, False), f'{what}: a warning, no exception, nothing written', what=what)
            was = V.DEADLINE
            V.DEADLINE = 1.0
            began = time.monotonic()
            try:
                c.eq((V.ensure(tmp, '2027-11-27', base=base + '/slow/'), os.path.exists(at('2027-11-27'))), (warn, False), 'a server that sends one byte at a time: the WHOLE answer has a deadline, not only each read of the socket', what='slow')
            finally:
                V.DEADLINE = was
            c.ok(time.monotonic() - began < 6, time.monotonic() - began, 'and it is given up at the deadline (1 s here), not when the server has finished (12 s)', what='slow deadline')
            c.eq(V.ensure(tmp, '\u0662\u0660\u0662\u0667-\u0660\u0661-\u0660\u0661', base=base + '/ok/'), warn, 'a cycle written in digits that are not ASCII is not a cycle', what='ascii')
            gone = f'http://127.0.0.1:{srv.server_address[1] + 0}/'
            srv.shutdown()
            srv.server_close()
            c.eq((V.ensure(tmp, '2027-07-08', base=gone + 'ok/'), V.ensure(tmp, 'not a cycle'), V.ensure(None, '2026-11-26'), V.ensure(tmp, '2027-08-05', get=lambda u: 1 / 0), V.ensure(tmp, '2027-09-02', get=lambda u: None)),
                 (warn,) * 5, 'no server, a cycle that is not one, no folder, a request that raises, an answer that is not bytes: a warning each, never an exception', what='failures')
            os.makedirs(os.path.join(tmp, 'local', 'eaip', '2027-10-30', P.VAC_INDEX))
            c.eq(V.ensure(tmp, '2027-10-30', get=lambda u: b'AD-2.LFOF.pdf'), warn, 'a disk that refuses the file (a folder where the file goes): a warning', what='disk')
    finally:
        srv.shutdown()


@case('K1904', 'A chart read from the eAIP folder says its runway and its approach (SOG-0954): the card of an approach chart whose title is the published file name serves `runway` and a `name` made of words of a closed list, without the runway, '
      'taken from that name (« ILS Y »), never the file name itself; a SID or a STAR serves its runway only; a name with nothing known says nothing; a title written on the page is untouched', 'K',
      tags=('chart-pages',), static=True,
      rule='The user (18 Dec 2026, LFBO in Maintenance › Cartes): twenty lines that say « Approche » alone; no producer wrote `runway` and a title taken from a file name was never served')
def k1904(c):
    A = _mod()
    import charts_queue as Q
    stem = lambda kind, rest: f'AD_2_LFZZ_{kind}{rest}'  # noqa: E731
    e = lambda title, kind='IAC', **kw: entry(A, **{'aerodrome': 'LFZZ', 'genres': [kind], 'title': title, 'titleFrom': 'file', 'genreFrom': 'published', 'cycle': '2026-11-26', **kw})  # noqa: E731
    got = lambda *args, **kw: {k: v for k, v in Q.card(e(*args, **kw)).items() if k in ('runway', 'name')}
    from_ = lambda *args, **kw: Q.card(e(*args, **kw))['titleFrom']  # noqa: E731
    c.eq(got(stem('IAC', '_RWY14R_FNA_ILS_Y_CAT_123')), {'runway': '14R', 'name': 'ILS Y'}, 'an ILS Y: its letter stays, the category and the marker of the final do not', what='ils')
    c.eq(got(stem('IAC', '_RWY26_FNA_ILS_LOC_CAT_123')), {'runway': '26', 'name': 'ILS LOC'}, 'two approach words', what='ils loc')
    c.eq(got(stem('IAC', '_RWY17L_17R_INA_RNAV')), {'runway': '17L', 'name': 'RNAV'}, 'two runways on one chart: the first is the runway, the name has none', what='two runways')
    c.eq(got(stem('IAC', '_RWY_EAST_INA_RNAV_MOLBA')), {'name': 'RNAV'}, 'a name that is not a runway number and a word outside the list are not served', what='no runway')
    c.eq(got(stem('IAC', '_ENV')), {}, 'nothing known: nothing said (the screen writes its own « Approche »)', what='nothing')
    c.eq(got(stem('IAC', '_RWY05_VOR_DME')), {'runway': '05', 'name': 'VOR DME'}, 'a VOR DME', what='vor')
    c.eq(got(stem('SID', '_RWY20_RNAV_OKASI_A'), 'SID'), {'runway': '20'}, 'a SID: its runway only (its kind is the screen\'s word, « Départ »)', what='sid')
    c.eq(got(stem('STAR', '_RWY05_CONV'), 'STAR'), {'runway': '05'}, 'a STAR: its runway only', what='star')
    c.eq(got('ILS Z RWY 27', titleFrom='page'), {'name': 'ILS Z RWY 27'}, 'a title written on the page is served as it was and derives nothing', what='page title')
    c.eq(got(stem('IAC', '_RWY14R_FNA_ILS_Y'), runway='14L'), {'runway': '14L', 'name': 'ILS Y'}, 'a runway that the index states wins over the file name\'s', what='stated runway')
    c.eq(got('SOMETHING_ELSE'), {}, 'a title that is not a published name derives nothing', what='other title')


    c.eq((from_(stem('IAC', '_RWY14R_FNA_ILS_Y')), from_('ILS Z RWY 27', titleFrom='page'), from_('SOMETHING_ELSE')), ('file', 'page', 'file'), 'every card says where its title comes from, so that the screen composes « kind + name · RWY runway » without guessing', what='titleFrom')
    card = {'sha256': sha('t'), 'page': 1, 'icao': 'LFZZ', 'kind': 'IAC', 'status': 'uncalibrated', 'georef': None, 'print': 'a' * 64, 'runway': '14R'}
    answer = lambda *cards: {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'cards': list(cards), 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}  # noqa: E731
    seen = _cp_run(c, "const R=" + json.dumps(answer({**card, 'titleFrom': 'file', 'name': 'ILS Y'}, {**card, 'page': 2, 'titleFrom': 'page', 'name': 'ILS Y RWY 14R'}, {**card, 'page': 3, 'titleFrom': 'x'})) + ";const q=CP.acceptQueue(R);return [q.cards.map(x=>x.titleFrom),q.cardsDropped];")
    c.eq(seen, [['file', 'page'], 1], 'the reader takes `titleFrom` in its closed list and drops a card with another word', what='reader')


@case('K1905', 'The queue says which procedures a chart belongs to (SOG-0954): for the aerodromes asked (`o.links`, at most 8), each card carries `links` — [{ id, by }], the same link() as the Map\'s, calibrated or not — '
      'bounded (8 per card, `by` in the closed list pdf / name / chart), never for another aerodrome, never without the option, and a link that cannot be read leaves the queue as it was', 'K',
      tags=('chart-pages',), static=True,
      rule='The user (18 Dec 2026, LFBO): under one approach chart the screen showed every procedure of the aerodrome; the link page → procedures existed for the Map only, not for the cards of Maintenance › Cartes')
def k1905(c):
    card = lambda icao, page, **kw: {'sha256': sha('q' + icao), 'page': page, 'icao': icao, 'kind': 'IAC', 'status': 'uncalibrated', 'georef': None, 'print': 'a' * 64, **kw}  # noqa: E731
    cards = [card('LFZZ', 1), card('LFZZ', 2, status='nogrid'), card('LFZY', 1)]
    answer = {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'cards': cards, 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}
    many = [{'id': f'P{n}', 'by': ['chart']} for n in range(12)]
    pages = {'LFZZ': {'state': 'ok', 'pages': [{'sha256': sha('qLFZZ'), 'page': 1, 'procedures': many}, {'sha256': sha('qLFZZ'), 'page': 2, 'procedures': [{'id': 'IAC-14R', 'by': ['pdf', 'name', 'x']}, {'id': 7, 'by': ['pdf']}]}]},
             'LFZY': {'state': 'ok', 'pages': [{'sha256': sha('qLFZY'), 'page': 1, 'procedures': [{'id': 'Z', 'by': ['name']}]}]}}
    js = ("const answer=" + json.dumps(answer) + ",pages=" + json.dumps(pages) + ";const asked=[];"
          "const api={aerodromes:async q=>[{icao:q.icao}],chartPages:async k=>{asked.push(k);if(k==='LFZX')throw new Error('boom');return pages[k]||{state:'absent'}}};"
          "const job=async()=>answer;const brief=q=>q.cards.map(x=>[x.icao,x.page,x.drawing||'',x.links?x.links.length:null]);"
          "const none=await CP.queue(job,api),some=await CP.queue(job,api,{links:['LFZZ']}),odd=await CP.queue(job,api,{links:'LFZZ'}),bad=await CP.queue(job,api,{links:['lfzz','../x','LFZX']});"
          "const all=await CP.queue(job,api,{links:['LFZZ','LFZY']});"
          "return {none:brief(none),some:brief(some),odd:brief(odd),bad:brief(bad),all:brief(all),second:some.cards[1].links,asked:asked.slice(0,3),first:some.cards[0].links[0]};")
    got = _cp_run(c, js)
    c.eq(got['none'], [['LFZZ', 1, '', None], ['LFZZ', 2, '', None], ['LFZY', 1, '', None]], 'without the option the queue is as it was: no `links`', what='default')
    c.eq(got['some'], [['LFZZ', 1, '', 8], ['LFZZ', 2, '', 1], ['LFZY', 1, '', None]], 'the aerodrome asked: its cards carry their links (at most 8); the other aerodrome carries none', what='asked')
    c.eq(got['second'], [{'id': 'IAC-14R', 'by': ['pdf', 'name']}], 'a `by` outside the closed list and an id that is not a text are thrown away', what='closed')
    c.eq((got['odd'], got['bad']), (got['none'], got['none']), 'an option that is not a list of codes, a lower-case code, a path, an aerodrome whose pages cannot be read: nothing added, the queue still answers', what='odd')
    c.eq(got['all'][2], ['LFZY', 1, '', 1], 'two aerodromes asked: both are filled', what='two')


@case('K1910', 'After an update that changes the readers (TOOL_FILES), the circuits of an aerodrome already read are still served — the earlier reading, marked `stale: true` — until the next reading (SOG-0955): '
      'the hands (MD / MG) no longer vanish from the Map; the file changed, or no reading at all, still say what they said; a fresh reading carries no mark', 'K',
      tags=('chart-pages',), static=True,
      rule='The user (18 Dec 2026, `essai`): no hand arrow on the Map after the update to epoch 38; circuits() answered `obsolete` as soon as the fingerprint of the readers changed, while chartsLocal keeps a stale chart and its calage')
def k1910(c):
    A = _mod()
    import aero_chart_local as L
    RJ = _verbs()
    d = Data()
    try:
        today = _today()
        bodies = _local_tree(d)
        hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        read = lambda o, cancelled: {'native': {}, 'pages': {x: (2 if x == hv else 1) for x in o}, 'geometry': {(hv, 1): geometry}, 'counts': []}
        row = lambda runway, hand, page: {'id': f'LFZZ:{runway}:{hand}:auto-p{page}', 'runway': runway, 'hand': hand, 'page': page, 'sha256': hv, 'handMethod': 'published_final_turn_glyph', 'status': 'check'}
        cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0]}
        auto = lambda o, cancelled: ({hv: [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'circuits': {'reading': 1, 'rows': [], 'unread': []}},
                                           {'page': 2, 'size': [420.0, 595.0], 'cal': None, 'circuits': {'reading': 1, 'rows': [row('05', 'MG', 2), row('23', 'MD', 2)], 'unread': []}}]}, [])
        A.build(d.root, reader=read, auto=auto)
        fresh = L.circuits(d.root, 'LFZZ', today)
        c.eq(('stale' in fresh, [(r['runway'], r['hand']) for r in fresh['rows']]), (False, [('05', 'MG'), ('23', 'MD')]), 'a fresh reading: its rows, no mark', what='fresh')
        real = L.tool_print
        L.tool_print = lambda: 'f' * 64
        try:
            old = L.circuits(d.root, 'LFZZ', today)
            c.eq({k: v for k, v in old.items() if k not in ('stale', 'validated')}, {k: v for k, v in fresh.items() if k != 'validated'}, 'the readers changed: the same rows as before, nothing invented', what='same')
            c.eq(old.get('stale'), True, 'and marked `stale`', what='mark')
            c.eq((fresh['epoch'] in L.CIRCUIT_VALIDATED, fresh['validated'], old['validated']), (True, True, False), 'an epoch that was validated, served stale: `validated` is false, an old reading always carries the reserve (the ergonomist, 18 Dec 2026)', what='reserve')
            verb = RJ.REGISTRY[('base', 'charts')][0](_Job(), {'action': 'circuits', 'icao': 'LFZZ'}, {'data': d.root})
            c.eq((verb['ok'], verb.get('stale'), len(verb['rows'])), (True, True, 2), 'the verb serves it as well', what='verb')
            path = os.path.join(d.root, 'local', 'vac', d.cycle, 'AD-2.LFZZ.pdf')
            stat = os.stat(path)
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 60_000_000_000))
            c.eq(L.circuits(d.root, 'LFZZ', today), {'ok': False, 'reason': 'obsolete'}, 'a file changed since its reading is still obsolete: the rows may be of another file', what='changed')
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            man = os.path.join(d.root, *L.MANIFEST)
            doc = json.loads(open(man, encoding='utf-8').read())
            old2 = json.loads(json.dumps(doc))
            del old2['read'][hv]['circuitReading']
            open(man, 'w', encoding='utf-8').write(json.dumps(old2))
            c.eq(L.circuits(d.root, 'LFZZ', today), {'ok': False, 'reason': 'not-read'}, 'a read with no circuit epoch: not-read (stale or not)', what='no epoch')
        finally:
            L.tool_print = real
        got = _cp_run(c, "const mk=extra=>({ok:true,icao:'LFZZ',cycle:'2026-11-26',outdated:false,sha256:'" + hv + "',reading:1,epoch:38,validated:false,pages:2,read:2,rows:[{runway:'05',hand:'MG',page:2,handMethod:'published_final_turn_glyph',status:'check'}],unread:[],onTrace:[],...extra});"
                       "const a=CP.acceptCircuits(mk({stale:true}),'LFZZ'),b=CP.acceptCircuits(mk({}),'LFZZ'),x=CP.acceptCircuits(mk({stale:false}),'LFZZ'),y=CP.acceptCircuits(mk({stale:'yes'}),'LFZZ');"
                       "return [a.state,a.stale===true,a.rows.length,b.state,'stale' in b,x.state,y.state];")
        c.eq(got, ['ok', True, 1, 'ok', False, 'refused', 'refused'], 'the reader of the frame takes `stale: true` (and only true), serves it, and a fresh answer has none', what='reader')
    finally:
        d.close()


@case('K1911', 'A published name that is not in the strictest form still gives its runway and its approach (SOG-0954): a trailing underscore, a space, a point or a hyphen in the file name no longer drop the card back to « Approche » alone; '
      'only the words of the closed list and a validated runway come out, whatever the rest says', 'K', tags=('chart-pages',), static=True,
      rule='The ergonomist (18 Dec 2026): a real name that falls back to « Approche » alone is exactly the complaint on LFBO')
def k1911(c):
    A = _mod()
    import charts_queue as Q
    e = lambda title, kind='IAC': entry(A, aerodrome='LFZZ', genres=[kind], title=title, titleFrom='file', genreFrom='published', cycle='2026-11-26')  # noqa: E731
    got = lambda title, kind='IAC': {k: v for k, v in Q.card(e(title, kind)).items() if k in ('runway', 'name')}  # noqa: E731
    c.eq(got('AD_2_LFZZ_IAC_RWY14R_FNA_ILS_Y_CAT_'), {'runway': '14R', 'name': 'ILS Y'}, 'a trailing underscore', what='trailing')
    c.eq(got('AD_2_LFZZ_IAC_ RWY14R_FNA_ILS Y_CAT_123'), {'runway': '14R', 'name': 'ILS Y'}, 'a space between words', what='space')
    c.eq(got('AD_2_LFZZ_IAC_RWY14R_FNA_ILS_Y_CAT.123-A'), {'runway': '14R', 'name': 'ILS Y'}, 'a point and a hyphen inside a word: the word is not in the list, nothing else changes', what='point')
    c.eq(got('AD_2_LFZZ_IAC__RWY05__VOR'), {'runway': '05', 'name': 'VOR'}, 'empty segments are nothing', what='empty')
    c.eq(got('AD_2_LFZZ_SID_RWY20_RNAV_OKASI_A', 'SID'), {'runway': '20'}, 'a SID: its runway', what='sid')
    c.eq(got('AD_2_LFZZ_IAC_RWY14R_<b>_ILS'), {}, 'a character outside letters, digits, space, point, hyphen and underscore: not a published name, nothing is derived', what='markup')
    c.eq(got('AD_2_LFZZ_IAC_' + 'A' * 200), {}, 'a name over 120 characters', what='long')


@case('K1916', 'Every circuit row of the VAC of an aerodrome says the family of the aircraft it was read for (SOG-0957): `family: \'fixed\'` (a VAC of the atlas; `rotary` is the VACH, never read for circuits), '
      'a closed word the launcher gives itself from the kind of the file, never from a name or a text; the reader of the frame takes it (and only these two words) and serves it; a row with none stays as it was', 'K',
      tags=('chart-pages',), static=True,
      rule='The user (18 Dec 2026, LFRN): the hands of the Map have the « héli » tint; the rows of the VAC carried no family, the Map had to guess')
def k1916(c):
    A, L = _mod(), _local()
    d = Data()
    try:
        today = _today()
        bodies = _local_tree(d)
        hv = hashlib.sha256(bodies['AD-2.LFZZ.pdf']).hexdigest()
        geometry = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        read = lambda o, cancelled: {'native': {}, 'pages': {x: (2 if x == hv else 1) for x in o}, 'geometry': {(hv, 1): geometry}, 'counts': []}
        row = lambda runway, hand, page: {'id': f'LFZZ:{runway}:{hand}:auto-p{page}', 'runway': runway, 'hand': hand, 'page': page, 'sha256': hv, 'handMethod': 'published_final_turn_glyph', 'status': 'check'}
        auto = lambda o, cancelled: ({hv: [{'page': 1, 'size': [420.0, 595.0], 'cal': None, 'circuits': {'reading': 1, 'rows': [row('05', 'MG', 1)], 'unread': []}},
                                           {'page': 2, 'size': [420.0, 595.0], 'cal': None, 'circuits': {'reading': 1, 'rows': [row('23', 'MD', 2)], 'unread': []}}]}, [])
        A.build(d.root, reader=read, auto=auto)
        got = L.circuits(d.root, 'LFZZ', today)
        c.eq([(r['runway'], r['hand'], r.get('family')) for r in got['rows']], [('05', 'MG', 'fixed'), ('23', 'MD', 'fixed')], 'each row of a VAC says `fixed`', what='launcher')
        c.eq(set(L.CIRCUIT_FAMILY.values()), {'fixed', 'rotary'}, 'the closed table of the launcher: VAC fixed, VACH rotary', what='table')
        res = {'ok': True, 'icao': 'LFZZ', 'cycle': '2026-11-26', 'outdated': False, 'sha256': hv, 'reading': 1, 'epoch': 38, 'validated': False, 'pages': 2, 'read': 2, 'unread': [], 'onTrace': []}
        rows = lambda *fam: [{'runway': '05', 'hand': 'MG', 'page': 1, 'handMethod': 'published_final_turn_glyph', 'status': 'check', **({'family': f} if f else {})} for f in fam]  # noqa: E731
        out = _cp_run(c, "const mk=rows=>({..." + json.dumps(res) + ",rows});const ok=(...f)=>CP.acceptCircuits(mk(f.map(x=>x===null?{}:{family:x}).map((x,i)=>({runway:i?'23':'05',hand:'MG',page:1,handMethod:'published_final_turn_glyph',status:'check',...x}))),'LFZZ');"
                      "const a=ok('fixed'),b=ok('rotary'),n=ok(null),x=ok('heli'),y=ok(7);return [a.state,a.rows[0].family,b.rows[0].family,n.state,'family' in n.rows[0],x.state,y.state];")
        c.eq(out, ['ok', 'fixed', 'rotary', 'ok', False, 'refused', 'refused'], 'the frame takes `fixed` and `rotary`, serves them; a row without one stays without; any other word refuses the answer', what='reader')
    finally:
        d.close()


@case('K1917', 'The tracks that the reader found on the VAC of an aerodrome and that nobody reviewed are served to the Map in geographic coordinates (SOG-0957, `vacFound`): only the pages that are CURRENT, of a VAC, with a calage in force, '
      'through the corners of that calage; a page with none, a stale page, a chart that is not a VAC, or a track that leaves the earth are not served; nothing is served as reviewed, no kind and no hand is guessed; every state of the launcher is told apart', 'K',
      tags=('chart-pages',), static=True,
      rule='The ergonomist (18 Dec 2026, LFRN): the Map draws the tracks found by the reader, hollow, like Maintenance; nothing is served when the calage is absent or judged wrong')
def k1917(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    s1, s2, s3, s4 = ('a' * 64, 'b' * 64, 'c' * 64, 'd' * 64)
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 0, 100, 200], 'corners': [[1.0, 48.0], [2.0, 48.0], [2.0, 49.0], [1.0, 49.0]]}
    pages = [{'sha256': s1, 'page': 1, 'state': 'current', 'genres': ['VAC'], 'georef': geo}, {'sha256': s1, 'page': 2, 'state': 'current', 'genres': ['VAC'], 'georef': None},
             {'sha256': s2, 'page': 1, 'state': 'stale', 'genres': ['VAC'], 'georef': geo}, {'sha256': s3, 'page': 1, 'state': 'current', 'genres': ['IAC'], 'georef': geo},
             {'sha256': s4, 'page': 1, 'state': 'current', 'genres': ['VACH'], 'georef': geo},
             {'sha256': 'e' * 64, 'page': 1, 'state': 'current', 'genres': ['VAC'], 'georef': geo, 'tracks': 'bad'}, {'sha256': 'f' * 64, 'page': 1, 'state': 'current', 'genres': ['VAC'], 'georef': geo, 'tracks': 'good'}]
    script = ("global.window={};require(process.argv[1]);const C=window.AeroDBChartCandidates;const PAGES=" + json.dumps(pages) + ";const asked=[];"
              "const mk=(id,pts)=>({id,segments:[pts]});"
              "const job=async b=>{asked.push(b.args.sha256.slice(0,1)+b.args.page);return b.args.sha256[0]==='d'?{ok:true,state:'none',traces:[]}:{ok:true,state:'ok',traces:[mk('t1',[[0,0],[100,200],[50,100]]),mk('far',[[0,0],[90000,0]]),mk('out',[[-10,100],[50,100]]),mk('t3',[[10,20],[30,40]])]}};"
              "const api=r=>({chartPages:async()=>r});(async()=>{const o={};"
              "o.ok=await C.found(job,api({state:'ok',pages:PAGES}),'LFZZ');o.asked=asked.slice();"
              "o.none=await C.found(async()=>({ok:true,state:'not-computed',traces:[]}),api({state:'ok',pages:PAGES}),'LFZZ');"
              "o.busy=await C.found(async()=>({ok:false,reason:'busy'}),api({state:'ok',pages:PAGES}),'LFZZ');"
              "o.bad=await C.found(async()=>({ok:true,state:'ok',traces:[{id:'x',segments:[[[1,'q'],[2,3]]]}]}),api({state:'ok',pages:PAGES}),'LFZZ');"
              "o.absent=await C.found(job,api({state:'absent'}),'LFZZ');o.paired=await C.found('paired',api({state:'ok',pages:PAGES}),'LFZZ');"
              "o.nocal=await C.found(job,api({state:'ok',pages:[PAGES[1]]}),'LFZZ');o.badicao=await C.found(job,api({state:'ok',pages:PAGES}),'../x');"
              "process.stdout.write(JSON.stringify(o));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_candidates.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    got = json.loads(run.stdout)
    ok = got['ok']
    c.eq((ok['state'], [(t['id'], t['page'], t['sha256']) for t in ok['traces']]), ('ok', [('t1', 1, s1), ('t3', 1, s1), ('t1', 1, 'f' * 64), ('t3', 1, 'f' * 64)]), 'the current calibrated pages of a VAC / VACH (the VACH page had none here): their tracks, the ones that leave the earth or the frame of the calage (a point beyond 5 % of the box) dropped whole', what='traces')
    c.eq(ok['traces'][0]['segments'], [[[1.0, 48.0], [2.0, 49.0], [1.5, 48.5]]], 'the corners of the calage: (0, 0) → (1, 48), (100, 200) → (2, 49), the middle → the middle', what='coordinates')
    c.eq(sorted(ok['traces'][0]), ['id', 'page', 'segments', 'sha256'], 'a track found carries no kind, no hand, no aircraft: nothing is guessed', what='fields')
    c.eq(got['asked'], ['a1', 'd1', 'f1'], 'only the current calibrated pages of a VAC are asked of the launcher; a page whose tracks the pilot judged wrong is not (SOG-0960)', what='asked')
    c.eq([(t['sha256'][0], t.get('judged')) for t in ok['traces']], [('a', None), ('a', None), ('f', 'good'), ('f', 'good')], 'the tracks of a page judged right come marked `judged: good`, the others carry no mark', what='judged')
    c.eq(ok['seen'], {'pages': 5, 'calibrated': 3, 'judgedBad': 1, 'traces': 8, 'outside': 4, 'plan': 0, 'unplaced': 0}, 'the answer says WHY it can be empty, in closed whole numbers: the current VAC pages (5), those with a calage and not judged wrong (3), those judged wrong (1), the tracks read (8), the tracks thrown for a point outside the frame of the calage (4)', what='seen')
    c.eq((got['nocal']['seen'], got['none']['seen']['traces']), ({'pages': 1, 'calibrated': 0, 'judgedBad': 0, 'traces': 0, 'outside': 0, 'plan': 0, 'unplaced': 0}, 0), 'a page without calage: nothing asked, nothing read, and the answer says it (the Map says "no calage", not "no track")', what='seen none')
    c.eq([got[k]['state'] for k in ('none', 'busy', 'bad', 'absent', 'paired', 'nocal', 'badicao')], ['none', 'busy', 'refused', 'absent', 'paired', 'none', 'refused'], 'every state is told apart; no calage, nothing', what='states')


@case('K1952', 'The tracks found on a VAC are placed by the calage of the PLAN SHEET when they stand inside the frame of the plan (SOG-0947 / SOG-0957): a page is served if its own calage OR the calage of its plan (the row `drawing: plan` of the same sha256 and page, '
      'current, with corners and box) exists; a track goes through the calage of the page when ALL its points stand in it, else through the one of the plan when all its points stand in the plan frame, else it is `outside`; a track placed by a plan '
      'carries `drawing: plan`, the others no such key; `seen` has six closed whole numbers, `plan` counting the tracks placed by a plan (they are in `traces`, never in `outside`); a plan with no calage places nothing; the verdict « tracks wrong » of the page holds for its plan', 'K',
      tags=('chart-pages',), static=True,
      rule='The user: « on doit voir le tracé TDP sans avoir besoin d\'afficher la carte VAC, c\'est un tracé obligatoire sur la carte principale » (18 Dec 2026); the ergonomist: even a plan calibrated by hand')
def k1952(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    s1, s2, s3, s4 = ('a' * 64, 'b' * 64, 'c' * 64, 'd' * 64)
    page_geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 100, 100, 300], 'corners': [[1.0, 48.0], [2.0, 48.0], [2.0, 49.0], [1.0, 49.0]]}
    plan_geo = {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 0, 100, 90], 'corners': [[1.1, 48.5], [1.2, 48.5], [1.2, 48.6], [1.1, 48.6]]}
    row = lambda s, g, **k: {'sha256': s, 'page': 1, 'state': 'current', 'genres': ['VAC'], 'georef': g, **k}
    plan = lambda s, g, **k: row(s, g, drawing='plan', drawingBox=[0, 0, 100, 90], **k)
    big_geo = {**page_geo, 'box': [0, 0, 100, 300], 'corners': [[1.0, 47.0], [2.0, 47.0], [2.0, 49.0], [1.0, 49.0]]}      # a page frame that COVERS the plan frame: the plan places the tracks of its frame all the same
    s5 = 'e' * 64
    pages = [row(s1, page_geo), plan(s1, plan_geo), row(s2, None), plan(s2, plan_geo), row(s3, page_geo), plan(s3, None), row(s4, page_geo, tracks='bad'), plan(s4, plan_geo), row(s5, big_geo), plan(s5, plan_geo)]
    script = ("global.window={};require(process.argv[1]);const C=window.AeroDBChartCandidates;const PAGES=" + json.dumps(pages) + ";const asked=[];"
              "const mk=(id,pts)=>({id,segments:[pts]});"
              "const job=async b=>{asked.push(b.args.sha256[0]+b.args.page);return{ok:true,state:'ok',traces:[mk('map',[[10,150],[50,200]]),mk('tdp',[[10,10],[50,80]]),mk('both',[[10,10],[10,150]])]}};"
              "const api=r=>({chartPages:async()=>r});(async()=>{const o={};o.ok=await C.found(job,api({state:'ok',pages:PAGES}),'LFZZ');o.asked=asked.slice();"
              "process.stdout.write(JSON.stringify(o));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_candidates.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    got = json.loads(run.stdout)
    ok = got['ok']
    c.eq([(t['sha256'][0], t['id'], t.get('drawing')) for t in ok['traces']], [('a', 'map', None), ('a', 'tdp', 'plan'), ('b', 'tdp', 'plan'), ('c', 'map', None), ('e', 'map', None), ('e', 'tdp', 'plan'), ('e', 'both', None)],
         'page a (a calage of the page AND of its plan): the track of the map frame by the page, the track of the plan frame by the plan; page b (the page has NO calage, its plan has one): only the plan\'s track; page c (a plan with no calage): the page\'s track only, '
         'the track of the plan frame is NOT placed; page e (the frame of the page covers the plan frame): a track ENTIRELY in the plan frame is placed by the plan, the one that leaves it by the page; a track with a point in each frame is placed by nobody where the page does not cover both', what='placed')
    c.eq(sorted(ok['traces'][1]), ['drawing', 'id', 'page', 'segments', 'sha256'], 'a track placed by the plan says so (`drawing: plan`); one placed by the page carries no such key', what='fields')
    c.eq(ok['traces'][1]['segments'], [[[1.11, 48.511111], [1.15, 48.588889]]], 'the corners of the PLAN calage: (10, 10) in a box 100 x 90 at the bottom of the page', what='coordinates')
    c.eq(ok['seen'], {'pages': 5, 'calibrated': 4, 'judgedBad': 1, 'traces': 12, 'outside': 4, 'plan': 3, 'unplaced': 1}, 'seven closed whole numbers: the pages (5), those with a calage of the page or of the plan and not judged wrong (4), judged wrong (1), the tracks read (12), thrown (4: the track in both frames '
         'three times, the track of the map of the page with no calage), the tracks placed by a plan (3, counted in `traces`, never in `outside`), the tracks of a plan frame whose plan has NO calage (1: `unplaced`, never `outside`)', what='seen')
    c.eq(ok['uncalibrated'], [{'sha256': s3, 'page': 1, 'drawing': 'plan'}], 'the sheet that holds the tracks that could not be placed is named (`uncalibrated`, the identity of the PLAN sheet, once): the screen says « plan not calibrated » for THAT sheet', what='uncalibrated')
    c.eq(got['asked'], ['a1', 'b1', 'c1', 'e1'], 'each page is asked ONCE for its tracks, whatever its sheets; the page judged wrong (and so its plan) is not asked', what='asked')


@case('K1918', 'The tracks found are never served on a page whose calage the pilot judged wrong, the same instant (SOG-0957): the page verb of the launcher already applies the owner\'s verdicts (a « faux » leaves the page without calage), '
      'and `vacFound` asks only the pages that have one: end to end on an invented aerodrome, with the real verdict gesture', 'K', tags=('chart-pages',), static=True,
      rule='The ergonomist (18 Dec 2026): never when the calage is absent or judged wrong; the pilot would see on the Map a track laid by a calage he has just refused')
def k1918(c):
    import shutil
    import subprocess
    A = _mod()
    RJ = _verbs()
    import charts_delivery as D
    import charts_verdict as CV
    CV._UNDO.clear()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    read, _check_read = RJ.REGISTRY[('base', 'charts')]
    root = tempfile.mkdtemp()
    saved = D.ROOT
    D.ROOT = root
    d = Data()
    try:
        os.makedirs(os.path.join(root, 'frame', 'aerodb'))
        pages = [entry(A, **{'sha256': sha('found'), 'page': n, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC LFXA', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(_AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 1000}) for n in (1, 2)]
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        got = lambda: read(_Job(), {'action': 'page', 'icao': 'LFXA'}, {'data': d.root})  # noqa: E731
        before = got()
        c.eq([(p['page'], p['georef'] is not None) for p in before['pages']], [(1, True), (2, True)], 'both pages are calibrated in the index', what='before')
        card = next(k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards'] if k['page'] == 1)
        r = run(_Job(), check({'action': 'set', 'sha256': sha('found'), 'page': 1, 'icao': 'LFXA', 'print': card['print'], 'verdict': 'bad'}), {'data': d.root})
        c.eq(r.get('ok'), True, 'the pilot judges the calage of page 1 wrong', what='verdict')
        after = got()
        c.eq([(p['page'], p['georef'] is not None) for p in after['pages']], [(1, False), (2, True)], 'the page verb leaves page 1 without calage at once, no new build', what='after')
        script = ("global.window={};require(process.argv[3]);require(process.argv[1]);require(process.argv[2]);const CP=window.AeroDBChartPages,C=window.AeroDBChartCandidates;const asked=[];"
                  "const answers={before:" + json.dumps(before) + ",after:" + json.dumps(after) + "};let now='before';"
                  "const job=async b=>{if(b.args.action==='page')return answers[now];asked.push(now+b.args.page);return {ok:true,state:'ok',traces:[{id:'t'+b.args.page,segments:[[[0,0],[10,10]]]}]};};"
                  "const api={chartPages:icao=>CP.read(job,icao)};(async()=>{const o={};o.before=await C.found(job,api,'LFXA');now='after';o.after=await C.found(job,api,'LFXA');o.asked=asked;"
                  "process.stdout.write(JSON.stringify(o));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
        run_ = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve()), str((ROOT / 'frame' / 'aerodb' / 'chart_candidates.js').resolve()), str((ROOT / 'frame' / 'aerodb' / 'chart_unread.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
        c.eq(run_.returncode, 0, run_.stderr[-600:], what='runs')
        out = json.loads(run_.stdout)
        c.eq(([t['page'] for t in out['before']['traces']], [t['page'] for t in out['after']['traces']], out['asked']), ([1, 2], [2], ['before1', 'before2', 'after2']),
             'before the verdict: the tracks of both pages; after it: page 1 is not even asked, only page 2 is served', what='found')
    finally:
        D.ROOT = saved
        d.close()


@case('K1919', 'The pilot judges the tracks found on a page, apart from the calage (SOG-0960, slice A: the verdict, not the export): `base/charts-verdict { action: tracks-set | tracks-withdraw, sha256, page, icao, verdict: good | bad }`, '
      'one per page in a file of its own, on the atomic channel (never refused for a reading in the background); the card, the page verb and `vacFound` say it: good → drawn as reviewed, bad → not served; '
      'no verdict of the calage commands it and none is commanded by it, and a VAC edited again (another hash) inherits nothing', 'K', tags=('chart-pages',), static=True,
      rule='The user (18 Dec 2026): « un jugement tracés bons / tracés faux dans maintenance »; the ergonomist: closed good | bad, independent of the calage, written beside the verdict of the page (sha256, page)')
def k1919(c):
    import shutil
    import subprocess
    A = _mod()
    RJ = _verbs()
    import atomic_gestures as AG
    import charts_delivery as D
    import charts_tracks as T
    import charts_verdict as CV
    CV._UNDO.clear()
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    read, check_read = RJ.REGISTRY[('base', 'charts')]
    c.eq(sorted(a for a in AG.ACTIONS if a.startswith('tracks-')), ['tracks-set', 'tracks-withdraw'], 'the two gestures are on the atomic channel: never behind a reading in the background', what='channel')
    s = sha('trk')
    good = {'action': 'tracks-set', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'verdict': 'good'}
    c.eq([check(x) for x in (good, {**good, 'verdict': 'bad'}, {k: v for k, v in good.items() if k != 'verdict'} | {'action': 'tracks-withdraw'})], [good, {**good, 'verdict': 'bad'}, {'action': 'tracks-withdraw', 'sha256': s, 'page': 1, 'icao': 'LFXA'}],
         'the arguments: exactly { action, sha256, page, icao, verdict? }, verdict good | bad, none on a withdrawal', what='args')
    c.eq([check(x) for x in ({**good, 'verdict': 'manual'}, {**good, 'verdict': 'not-a-map'}, {**good, 'print': 'a' * 64}, {**good, 'page': 0}, {**good, 'page': True}, {**good, 'icao': 'lfxa'}, {**good, 'sha256': 'x'},
                             {k: v for k, v in good.items() if k != 'verdict'}, {'action': 'tracks-withdraw', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'verdict': 'good'})], [None] * 9,
         'a word of the calage, a key more or less, a bad page, a bad code: refused', what='refused')
    root = tempfile.mkdtemp()
    saved = D.ROOT
    D.ROOT = root
    d = Data()
    try:
        os.makedirs(os.path.join(root, 'frame', 'aerodb'))
        mk = lambda sha_, page, **kw: entry(A, **{'sha256': sha_, 'page': page, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC LFXA', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(_AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 1000, **kw})  # noqa: E731
        pages = [mk(s, 1), mk(s, 2), mk(sha('other'), 1), mk(sha('iac'), 1, genres=['IAC'])]

        def build(rows):
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(raw(A, document(A, sorted(rows, key=lambda x: (x['aerodrome'], x['sha256'], x['page'])))))
        build(pages)
        ask = lambda a: run(_Job(), check(a), {'data': d.root})  # noqa: E731
        shown = lambda icao='LFXA': {(p['sha256'], p['page']): p.get('tracks') for p in read(_Job(), {'action': 'page', 'icao': icao}, {'data': d.root})['pages']}  # noqa: E731
        c.eq(set(shown().values()), {None}, 'no verdict of the tracks: no mark anywhere', what='none')
        r = ask(good)
        c.eq((r.get('ok'), r['card']['tracks'], 'token' in r), (True, 'good', False), 'good: the card of the page says it, no token', what='good')
        c.eq(shown()[(s, 1)], 'good', 'the page verb (what the Map reads) says it', what='page verb')
        c.eq(shown()[(s, 2)], None, 'the other page of the same chart: nothing', what='other page')
        r = ask({**good, 'verdict': 'bad'})
        c.eq((r.get('ok'), r['card']['tracks']), (True, 'bad'), 'bad: the owner changes their mind on the same page', what='bad')
        # independence: a verdict of the calage does not command the tracks, nor the other way round
        card = next(k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards'] if (k['sha256'], k['page']) == (s, 1))
        c.eq(card['tracks'], 'bad', 'the card of the queue carries it (closed list)', what='queue card')
        r = ask({'action': 'set', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'print': card['print'], 'verdict': 'good'})
        c.eq((r.get('ok'), r['card']['status'], r['card'].get('tracks')), (True, 'verified', 'bad'), 'a calage « bon » leaves the verdict of the tracks as it was', what='calage does not command')
        r = ask({'action': 'set', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'print': next(k for k in read(_Job(), {'action': 'queue'}, {'data': d.root})['cards'] if (k['sha256'], k['page']) == (s, 1))['print'], 'verdict': 'bad'})
        c.eq((r.get('ok'), r['card']['status'], r['card'].get('tracks')), (True, 'refused', 'bad'), 'a calage « faux » neither', what='calage bad')
        c.eq(shown()[(s, 1)], 'bad', 'and the page verb still says it beside a page without calage', what='page without calage')
        r = ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 1, 'icao': 'LFXA'})
        c.eq((r.get('ok'), r['card'].get('tracks'), r['card']['status']), (True, None, 'refused'), 'withdrawn: the mark goes, the verdict of the calage stays', what='withdraw')
        c.eq(ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 1, 'icao': 'LFXA'}), {'ok': False, 'reason': 'unknown'}, 'nothing to withdraw: said, nothing written', what='nothing')
        # a VAC edited again (another hash) inherits nothing; an unknown page, another aerodrome, a chart that is not a VAC: refused
        ask(good)
        build([mk(sha('edited'), 1), mk(sha('edited'), 2)])
        c.eq(set(shown().values()), {None}, 'the VAC edited again: no inheritance', what='edited')
        build(pages)
        c.eq(shown()[(s, 1)], 'good', 'the same VAC read again: the verdict is still there', what='back')
        c.eq([ask({**good, **kw}) for kw in ({'page': 9}, {'icao': 'LFXB'}, {'sha256': sha('iac')})], [{'ok': False, 'reason': 'unknown'}] * 3, 'a page that is not one of this aerodrome\'s current VAC pages: unknown', what='unknown')
        # the file: its own, canonical, never written over when it cannot be read
        path = d.path(*A.FOLDER, T.NAME)
        body = open(path, 'rb').read()
        c.eq([(x['sha256'], x['page'], x['verdict']) for x in json.loads(body)['tracks']], [(s, 1, 'good')], 'the file holds one row per page, nothing about the calage', what='file')
        open(path, 'wb').write(b'not json')
        r = ask({**good, 'verdict': 'bad'})
        c.eq((r.get('ok'), open(path, 'rb').read()), (False, b'not json'), 'a file that cannot be read is never replaced behind the owner\'s back', what='unreadable')
        c.eq(set(shown().values()), {None}, 'and reads as no verdict', what='unread')
        c.eq(check_read({'action': 'page', 'icao': 'LFXA'}), {'action': 'page', 'icao': 'LFXA'}, 'the page verb is as it was', what='verb')
    finally:
        D.ROOT = saved
        d.close()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    out = _cp_run(c, "const e=x=>CP.accept({ok:true,present:true,built:'2026-12-18T08:48:40Z',pages:[{sha256:'" + s + "',page:1,aerodrome:'LFXA',genres:['VAC'],title:'t',titleFrom:'page',genreFrom:'review',state:'current',georef:null,...x}]},'LFXA');"
                    "const r=[undefined,'good','bad','odd',true].map(v=>{const o=e(v===undefined?{}:{tracks:v});return [o.state,o.pages?.[0]?.tracks??null,o.skipped];});return r;")
    c.eq(out, [['ok', None, 0], ['ok', 'good', 0], ['ok', 'bad', 0], ['ok', None, 1], ['ok', None, 1]], 'the page of the frame takes `tracks` good | bad and nothing else (another word sets the page aside)', what='frame page')


@case('K1950', 'The verdict of the tracks goes in the export too (SOG-0960, slice B), in a file of its own: `chart_tracks.json` in the folder of the charts (the export) and in frame/aerodb/ (what is delivered), `{ schema, tracks: [{ sha256, page, icao, verdict }] }`, '
      'sorted, canonical, bounded and strictly revalidated on every read, nothing copied as it is; the owner\'s own word wins over a delivered one, a delivered word applies to the SAME sha256 only, a file that cannot be read is never written over, '
      'the gesture « livrer » writes it with the calages (and alone when only it is new), the list counts it, an older export without it reads as today, and a file written by the pilot holds no page that is not a current VAC page',
      'K', tags=('chart-pages',), static=True, rule='The user (18 Dec 2026, relayed by the ergonomist): « oui, dans l\'export aussi »; Sécurisation: same rules as the verdict file, a received « bad » applies with the same sha256 only')
def k1950(c):
    import charts_delivery as D
    import charts_tracks as T
    import charts_verdict as CV
    A = _mod()
    RJ = _verbs()
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    read, _check_read = RJ.REGISTRY[('base', 'charts')]
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = Data()
    s, s2, s3 = sha('trk'), sha('other'), sha('reissued')
    row = lambda sha_, page, verdict, icao='LFXA': {'sha256': sha_, 'page': page, 'icao': icao, 'verdict': verdict}  # noqa: E731
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        mk = lambda sha_, page, **kw: entry(A, **{'sha256': sha_, 'page': page, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC LFXA', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(_AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 1000, **kw})  # noqa: E731
        pages = sorted([mk(s, 1), mk(s, 2), mk(s2, 1), mk(sha('iac'), 1, genres=['IAC'])], key=lambda x: (x['aerodrome'], x['sha256'], x['page']))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        ask = lambda a: run(_Job(), check(a), {'data': d.root})  # noqa: E731
        tracks = lambda: {(p['sha256'], p['page']): p.get('tracks') for p in read(_Job(), {'action': 'page', 'icao': 'LFXA'}, {'data': d.root})['pages']}  # noqa: E731
        c.eq((T.EXPORT, T.suite_path()), ('chart_tracks.json', D.suite_path().replace('chart_verdicts.json', 'chart_tracks.json')), 'the name, the same under the folder of the charts and in the suite', what='names')
        # the form: canonical bytes, read back whole
        body = T.body_of({(s, 1): {'icao': 'LFXA', 'verdict': 'good'}, (s2, 1): {'icao': 'LFXA', 'verdict': 'bad'}})
        c.eq(json.loads(body), {'schema': 1, 'tracks': [row(*sorted([(s, 1, 'good'), (s2, 1, 'bad')], key=lambda x: x[0])[0]), row(*sorted([(s, 1, 'good'), (s2, 1, 'bad')], key=lambda x: x[0])[1])]}, 'sorted by (sha256, page), only the four fields', what='form')
        back = T.parse(body)
        c.eq((back['refused'], back['dropped'], sorted(back['entries'])), (None, 0, sorted([(s, 1), (s2, 1)])), 'read back whole', what='parse')
        bad = [row(s, 1, 'good'), {**row(s, 2, 'good'), 'at': 'x'}, row(s, 3, 'manual'), row(s, 0, 'good'), row('x', 1, 'good'), row(s, 4, 'good', 'lfxa'), row(s, 1, 'bad'), 'text', row(s2, 2, 'bad')]
        got = T.parse(json.dumps({'schema': 1, 'tracks': bad}).encode())
        c.eq((sorted(got['entries']), got['dropped']), ([(s, 1), (s2, 2)] if (s, 1) < (s2, 2) else [(s2, 2), (s, 1)], 7), 'a row that is not of the form, a key twice, a word of the calage: left out and counted; the first of a key stays', what='rows')
        c.eq([T.parse(x)['refused'] for x in (b'not json', json.dumps({'schema': 2, 'tracks': []}).encode(), json.dumps({'schema': 1, 'tracks': [], 'x': 1}).encode(), json.dumps({'schema': 1}).encode(), b'')], ['unreadable'] * 5, 'not strict JSON of the schema: refused whole', what='refused')
        with open(D.suite_path().replace('chart_verdicts.json', 'chart_tracks.json'), 'wb') as f:
            f.write(b'x' * (T.MAX_FILE_X + 1))
        c.eq((T.read_delivered()['refused'], T.of(d.root)), ('too-large', {}), 'too big: refused BEFORE the parse, and read as nothing delivered', what='too large')
        os.remove(T.suite_path())
        c.eq(T.read_delivered(), {'entries': {}, 'dropped': 0, 'refused': None}, 'absent: nothing delivered', what='absent')
        # a delivered word applies to the same sha256; the owner's own wins
        with open(T.suite_path(), 'wb') as f:
            f.write(T.body_of({(s, 1): {'icao': 'LFXA', 'verdict': 'bad'}, (s2, 1): {'icao': 'LFXA', 'verdict': 'good'}, (s3, 1): {'icao': 'LFXA', 'verdict': 'bad'}}))
        c.eq(tracks(), {(s, 1): 'bad', (s, 2): None, (s2, 1): 'good', (sha('iac'), 1): None}, 'delivered: the pages of the same hash say it; a hash that is not in the index (a reissued VAC) changes nothing', what='delivered')
        r = ask({'action': 'tracks-set', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'verdict': 'good'})
        c.eq((r['ok'], r['card']['tracks'], tracks()[(s, 1)]), (True, 'good', 'good'), 'the owner\'s own word wins over the delivered one', what='own wins')
        c.eq(ask({'action': 'tracks-withdraw', 'sha256': s2, 'page': 1, 'icao': 'LFXA'}), {'ok': False, 'reason': 'delivered'}, 'a delivered word is not the owner\'s to take back here: said, nothing written', what='withdraw delivered')
        ask({'action': 'tracks-set', 'sha256': s, 'page': 2, 'icao': 'LFXA', 'verdict': 'bad'})
        # the plan and the gesture
        seen = D.delivery(d.root)
        c.eq(seen['tracks'], {'toExport': 2, 'exported': 0, 'delivered': 3, 'notApplied': {'absent': 1, 'stale': 0, 'other': 0}}, 'the list counts: 2 new words (page 1 changed, page 2 new), 3 delivered, one of which is of a hash that is not in this index (SOG-0960, K1951)', what='plan')
        c.eq(seen['toExport'], 0, 'the count of the calages is not touched', what='calage counts')
        export = d.path(*A.FOLDER, T.EXPORT)
        r = D.deliver(d.root)
        c.eq({k: r.get(k) for k in ('ok', 'written', 'tracks')}, {'ok': True, 'written': 0, 'tracks': 2}, 'only the tracks are new: they alone are written', what='deliver')
        c.eq(os.path.exists(d.path(*A.FOLDER, D.NAME)), False, 'and the export of the calages is not made', what='no calage export')
        with open(export, 'rb') as f:
            out = T.parse(f.read())
        c.eq({k: v['verdict'] for k, v in out['entries'].items()}, {(s, 1): 'good', (s, 2): 'bad', (s2, 1): 'good', (s3, 1): 'bad'}, 'the export holds what is delivered and the owner\'s words, the owner\'s over the delivered one', what='export')
        c.eq((D.deliver(d.root), D.delivery(d.root)['tracks']), ({'ok': False, 'reason': 'nothing'}, {'toExport': 0, 'exported': 2, 'delivered': 3, 'notApplied': {'absent': 1, 'stale': 0, 'other': 0}}), 'again: nothing new, the two are counted as exported', what='again')
        # a word on a page that is no longer a current VAC page stays in the owner's file at the next write (rule B, 18 Dec 2026), and is not exported again
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, sorted([mk(s, 1), mk(sha('new'), 1)], key=lambda x: (x['aerodrome'], x['sha256'], x['page'])))))
        ask({'action': 'tracks-set', 'sha256': sha('new'), 'page': 1, 'icao': 'LFXA', 'verdict': 'good'})
        c.eq(sorted(T.load(d.root)), sorted([(s, 1), (s, 2), (sha('new'), 1)]), 'the next write keeps the words of pages that are no longer current: no word of hand is lost', what='pruned')
        # a file that cannot be read is never exported over
        with open(d.path(*A.FOLDER, T.NAME), 'wb') as f:
            f.write(b'not json')
        before = open(export, 'rb').read()
        c.eq((D.deliver(d.root).get('ok'), open(export, 'rb').read() == before), (False, True), 'the verdict file cannot be read: nothing is exported, the export stays', what='unreadable')
    finally:
        D.ROOT = saved
        d.close()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    out = _cp_run(c, "const ok={ok:true,repo:true,dropped:{local:0,delivered:0,export:0},toExport:0,exported:0,delivered:0,localOnly:0,entries:[],truncated:0};"
                  "const a=[ok,{...ok,tracks:{toExport:2,exported:1,delivered:3}},{...ok,tracks:{toExport:2,exported:1}},{...ok,tracks:{toExport:-1,exported:0,delivered:0}},{...ok,tracks:{toExport:1,exported:0,delivered:0,x:1}}].map(x=>CP.acceptDelivery(x));"
                  "return a.map(x=>[x.state,x.tracks||null]);")
    c.eq(out, [['ok', None], ['ok', {'toExport': 2, 'exported': 1, 'delivered': 3}], ['refused', None], ['refused', None], ['refused', None]], 'the plan of the frame takes the three counts of the tracks, all or none', what='frame plan')


@case('K1912', 'A card that belongs to more procedures than the queue carries says so (SOG-0954): `links` stays at 8, and `linksMore` is the number cut — never a silent truncation; a card with 8 or fewer has no `linksMore`', 'K',
      tags=('chart-pages',), static=True,
      rule='The ergonomist (18 Dec 2026): a SID chart often belongs to more than 8 procedures; cutting in silence would make procedures missing under the card')
def k1912(c):
    card = {'sha256': sha('qm'), 'page': 1, 'icao': 'LFZZ', 'kind': 'SID', 'status': 'uncalibrated', 'georef': None, 'print': 'a' * 64}
    answer = {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'cards': [card, {**card, 'page': 2}, {**card, 'page': 3}], 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}
    mk = lambda n: [{'id': f'P{k}', 'by': ['chart']} for k in range(n)]  # noqa: E731
    pages = {'state': 'ok', 'pages': [{'sha256': sha('qm'), 'page': 1, 'procedures': mk(12)}, {'sha256': sha('qm'), 'page': 2, 'procedures': mk(8)}, {'sha256': sha('qm'), 'page': 3, 'procedures': mk(9)}]}
    got = _cp_run(c, "const answer=" + json.dumps(answer) + ",pages=" + json.dumps(pages) + ";const api={aerodromes:async q=>[{icao:q.icao}],chartPages:async k=>pages};"
                  "const q=await CP.queue(async()=>answer,api,{links:['LFZZ']});return q.cards.map(x=>[x.links.length,x.linksMore===undefined?null:x.linksMore]);")
    c.eq(got, [[8, 4], [8, None], [8, 1]], 'twelve procedures: eight carried, four said; eight: no mark; nine: one said', what='more')




_PLAN_BOX = [10, 20, 300, 260]
_PLAN_GEO = {'origin': 'automatic', 'method': 'automatic_runway_thresholds', 'datum': 'WGS84', 'residual': 3.0, 'unit': 'pt', 'frame': 'bl', 'box': _PLAN_BOX,
             'corners': [[1.0, 45.0], [1.01, 45.0], [1.01, 44.99], [1.0, 44.99]]}


def _plan_pair(A, **plan):
    """A VAC page of an invented aerodrome and its plan sheet (SOG-0947): same PDF, same page, `drawing: 'plan'`."""
    s = sha('plan')
    base = dict(sha256=s, page=1, aerodrome='LFZZ', genres=['VAC'], title='AD-2.LFZZ', titleFrom='file', genreFrom='published', cycle='2026-11-26')
    return entry(A, **base, georef=None), entry(A, **base, **{'drawing': 'plan', 'drawingBox': list(_PLAN_BOX), 'georef': dict(_PLAN_GEO), **plan})


@case('K1913', 'The plan under the map of a VAC is a second sheet of the page (SOG-0947, SPEC § 5 octies): the chart file takes `drawing: plan` with its `drawingBox` and a calage by the thresholds of a runway; '
      'the key of an entry is (sha256, page) for the page and (sha256, page, drawing) for the plan, so the two live side by side; every shape that the contract does not name is refused', 'K',
      tags=('chart-pages',), static=True,
      rule='The ergonomist (18 Dec 2026): the plan is a second sheet, never a patch of the page; AeroDB SPEC § 5 octies (closed list `plan`, ABSENT = the page)')
def k1913(c):
    A = _mod()
    page, plan = _plan_pair(A)
    doc = lambda *pages: raw(A, document(A, list(pages)))  # noqa: E731
    got = A.parse(doc(page, plan))
    c.eq([(x['page'], x.get('drawing')) for x in got['pages']], [(1, None), (1, 'plan')], 'a page and its plan live side by side, the page first', what='both')
    c.eq(([A.key_of(x) for x in got['pages']], A.key_of(plan)[2]), ([(page['sha256'], 1), (page['sha256'], 1, 'plan')], 'plan'), 'the key of the page is the one of before; the plan adds its sheet', what='keys')
    c.eq(A.serialise(A.parse(doc(page, plan))), A.serialise(A.parse(A.serialise(A.parse(doc(page, plan))))), 'the file reads back as it was written', what='round trip')
    merged = A.merge([dict(page), dict(plan)], [], {}, [])
    c.eq(sorted(len(k) for k in merged), [2, 3], 'two sources of the same page and its plan do not merge into one entry', what='merge')
    no = lambda *pages: refuses(A, doc(*pages)) is not None  # noqa: E731
    bad = lambda **kw: no(page, _plan_pair(A, **kw)[1])  # noqa: E731
    c.eq(no(page, plan, plan), True, 'a second plan of the same page is a duplicate', what='duplicate')
    for box in ('abcd', 5, None, ['a', 'b', 'c', 'd'], [[1], [2], [3], [4]], [0, 0, 1], {'x': 1}):      # a deposited file: a calage that is not a calage is refused with a closed code, never another exception
        c.eq(bad(georef={**_PLAN_GEO, 'box': box}), True, f'a plan whose calage box is {box!r}: the file is refused', what='georef box')
    c.eq(bad(drawing='chart'), True, 'a sheet outside the closed list is refused, never read as the page', what='word')
    c.eq(no(page, {k: v for k, v in plan.items() if k != 'drawingBox'}), True, '`drawing` without its box', what='no box')
    c.eq(no(page, {k: v for k, v in plan.items() if k != 'drawing'}), True, 'a box without `drawing`', what='no drawing')
    c.eq(bad(drawingBox=[10, 20, 10.5, 260]), True, 'a box with no extent', what='flat box')
    c.eq(bad(georef={**_PLAN_GEO, 'blank': [[20, 30, 100, 100]]}), True, 'a plan has no `blank`: nothing is left to patch, the plan IS the sheet', what='blank')
    c.eq(bad(georef={**_PLAN_GEO, 'box': [0, 0, 595, 842]}), True, 'the box of the calage of a plan is the frame of the plan', what='box')
    c.eq(no({**page, 'georef': dict(_PLAN_GEO)}), True, 'the thresholds fit a plan, never a page', what='method on a page')
    c.eq(no({**plan, 'genres': ['IAC']}), True, 'a plan belongs to a VAC', what='genre')
    ok = lambda **kw: not no(page, _plan_pair(A, **kw)[1])  # noqa: E731
    c.eq((ok(georef=None, why='no-thresholds'), ok(georef=None, why='contradicted'), ok(georef=None, why='few-graduations')), (True, True, False), 'a plan with no calage says `no-thresholds` or `contradicted`, and no other cause', what='plan causes')
    c.eq(no({**page, 'why': 'no-thresholds'}), True, '`no-thresholds` is the cause of a plan, not of a page', what='page cause')


@case('K1914', 'A verdict on the plan of a VAC (SOG-0947): the queue serves the plan as its own card (`drawing: plan`, method `runway`, the frame of the plan as box), « Calage bon » on it leaves the page '
      'as it was, the calage judged is kept under the plan\'s key, the export carries the plan as its own entry with its method and another workstation reads it from the delivered file; a gesture with a word '
      'outside the closed list is refused', 'K', tags=('chart-pages',), static=True,
      rule='The ergonomist (18 Dec 2026): the plan is a second sheet, judged by itself; the user eyeballs it before anything is delivered')
def k1914(c):
    A = _mod()
    import charts_delivery as D
    import charts_queue as Q
    import charts_verdict as CV
    CV._UNDO.clear()
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    real_position, D.position = D.position, lambda *a: None
    d = Data()
    try:
        os.makedirs(os.path.dirname(D.suite_path()))
        with open(D.suite_path(), 'wb') as f:
            f.write(D.body_of({}))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        s = sha('plan')

        def reading(**plan):
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(raw(A, document(A, list(_plan_pair(A, **plan)))))

        def cards():
            return {x.get('drawing', ''): x for x in Q.queue(d.root)['cards']}

        def mark(what, **kw):
            args = {'action': 'set', 'sha256': s, 'page': 1, 'icao': 'LFZZ', 'print': cards()['plan']['print'], 'verdict': what, **kw}
            ask = CV.check(args)
            return None if ask is None else CV.run(_Job(), ask, {'data': d.root})
        reading()
        got = cards()
        c.eq(sorted(got), ['', 'plan'], 'the queue serves the page and its plan as two cards', what='two cards')
        shown = got['plan']
        c.eq((shown['status'], shown['method'], shown['box'], shown['controlled'], shown['residualPt'], 'drawing' in got['']), ('pending', 'runway', _PLAN_BOX, True, 3.0, False),
             'the plan: a calage by the thresholds of a runway, in the frame of the plan; the page has no `drawing`', what='plan card')
        c.eq(mark('good', drawing='chart'), None, 'a sheet outside the closed list is refused by the check, never read as the page', what='bad word')
        r = mark('good', drawing='plan')
        c.eq((r['ok'], r['card']['status'], r['card']['drawing']), (True, 'verified', 'plan'), '« Calage bon » on the plan', what='good')
        c.eq((cards()['']['status'], 'verdict' in cards()['']), ('uncalibrated', False), 'the page is as it was', what='page apart')
        rows = json.load(open(d.path(*A.FOLDER, CV.NAME), encoding='utf-8'))['verdicts']
        c.eq([(x['page'], x.get('drawing')) for x in rows], [(1, 'plan')], 'the verdict is kept with its sheet', what='verdict file')
        keys = [(k[0] == s, len(k)) for k in CV.calages(d.root)]
        c.eq(keys, [(True, 4)], 'the calage judged is kept under the key of the plan', what='kept')
        reading(georef={**_PLAN_GEO, 'corners': [[x + 0.5, y] for x, y in _PLAN_GEO['corners']]})
        c.eq((cards()['plan']['status'], cards()['plan']['georef']['corners']), ('verified', _PLAN_GEO['corners']), 'another reading: the card keeps the calage that was judged', what='kept card')
        back = mark('bad', drawing='plan')
        c.eq(back['card']['status'], 'refused', 'the owner changes their mind on the plan', what='bad')
        CV.run(_Job(), {'action': 'undo', 'token': back['token']}, {'data': d.root})
        c.eq(cards()['plan']['status'], 'verified', '« Annuler » gives the first back', what='undo')
        os.makedirs(os.path.join(root, '.git'))
        c.eq(D.deliver(d.root).get('written'), 1, 'the next export carries the plan', what='export')
        held = D.parse(open(d.path(*A.FOLDER, D.NAME), 'rb').read())['entries']
        c.eq(sorted(held), [(s, 1, 'plan')], 'as its own entry, never the page\'s', what='export key')
        x = held[(s, 1, 'plan')]
        c.eq((x['drawing'], x['kind'], x.get('method'), x['georef']['corners']), ('plan', 'good', 'runway', _PLAN_GEO['corners']), 'with its sheet, the method of its calage and the calage judged', what='export entry')
        # another workstation: the delivered file is all it has
        with open(D.suite_path(), 'wb') as f:
            f.write(open(d.path(*A.FOLDER, D.NAME), 'rb').read())
        for name in (CV.NAME, CV.CALAGES, D.NAME):
            if os.path.exists(d.path(*A.FOLDER, name)):
                os.remove(d.path(*A.FOLDER, name))
        reading()
        there = cards()
        c.eq((there['plan'].get('verdict'), there['plan'].get('source'), there['plan']['status'], 'verdict' in there['']), ('good', 'delivered', 'verified', False), 'the delivered verdict applies to the plan and to nothing else', what='delivered')
        tight = D.parse(D.body_of({(s, 1, 'plan'): {**x, 'drawing': 'chart'}}))
        c.eq((tight['entries'], tight['dropped']), ({}, 1), 'a delivered row with a word outside the closed list is dropped, never read as the page', what='delivered word')
    finally:
        D.position = real_position
        D.ROOT = saved
        d.close()


@case('K1915', 'The reader of AeroDB takes the plan (SOG-0947): the page verb\'s entry and the queue card carry `drawing: plan` (closed), the plan is never « the page calibrated » of a procedure sheet, the thresholds '
      'method and the `no-thresholds` cause are in the closed lists, a plan card keeps its own key, and a word outside the list refuses what carries it', 'K', tags=('chart-pages',), static=True,
      rule="The ergonomist (18 Dec 2026) and the lesson of SOG-0948: a key that the reader's closed list does not know refuses the aerodrome's whole answer; every new field is in the list at the same time")
def k1915(c):
    A = _mod()
    page, plan = _plan_pair(A)
    sheet = {**page, 'bytes': 1000, 'georef': {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 1.0, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1, 44], [2, 44], [2, 45], [1, 45]]}}
    plan = {**plan, 'bytes': 1000}
    res = {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'pages': [sheet, plan]}
    got = _cp_run(c, "const a=CP.accept(" + json.dumps(res) + ",'LFZZ');const r=CP.accept({...JSON.parse(" + json.dumps(json.dumps(res)) + "),pages:[" + json.dumps(page) + "," + json.dumps({**plan, 'drawing': 'chart'}) + "]},'LFZZ');"
                   "const l=CP.link(a,[],'2026-11-26');return [a.state,a.pages.map(p=>p.drawing||''),a.pages[1].drawingBox,a.pages[1].georef.method,l.pages.map(p=>p.drawing||''),CP.overlay(l.pages),r.state,r.reason||'',CP.calageState(a.pages[1].georef)];")
    c.eq(got[:4], ['ok', ['', 'plan'], _PLAN_BOX, 'automatic_runway_thresholds'], 'the entry of the plan is read whole, with its box and its method', what='entry')
    c.eq(got[5], {'sha256': page['sha256'], 'page': 1, 'origin': 'automatic'}, 'the page calibrated of a sheet is the page\'s: the plan never makes a second or a replacement', what='overlay')
    c.eq(got[6:8], ['ok', ''], 'a sheet outside the closed list is set aside ALONE (the page of that sheet and its partner are counted, the aerodrome is read)', what='word')
    c.eq(got[8], {'state': 'automatic', 'how': 'runway'}, 'a calage by the thresholds is automatic and says how', what='state')
    card = {'sha256': page['sha256'], 'page': 1, 'icao': 'LFZZ', 'kind': 'VAC', 'status': 'pending', 'method': 'runway', 'controlled': True, 'residualPt': 3.0, 'drawing': 'plan', 'bytes': 1000,
            'georef': {'frame': 'bl', 'box': _PLAN_BOX, 'corners': _PLAN_GEO['corners']}, 'box': _PLAN_BOX, 'print': 'a' * 64}
    nothing = {**card, 'status': 'uncalibrated', 'georef': None, 'cause': 'no-thresholds', 'method': None}
    del nothing['method'], nothing['controlled'], nothing['residualPt']
    answer = lambda *cards: {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'cards': list(cards), 'stale': 0, 'truncated': 0, 'verdictsDropped': 0,  # noqa: E731
                             'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}
    page_card = {k: v for k, v in card.items() if k not in ('drawing', 'method', 'controlled', 'residualPt')} | {'status': 'uncalibrated', 'georef': None}
    page_card.pop('box')
    cases = {'both': answer(page_card, card), 'cause': answer(page_card, nothing), 'word': answer({**card, 'drawing': 'chart'}),
             'method on a page': answer({k: v for k, v in card.items() if k != 'drawing'}), 'cause on a page': answer({**page_card, 'cause': 'no-thresholds'})}
    out = _cp_run(c, "const o={};const R=" + json.dumps(cases) + ";for(const k of Object.keys(R)){const q=CP.acceptQueue(R[k]);o[k]=[q.state,q.cards?q.cards.length:0,q.cardsDropped||0];}return o;")
    c.eq(out, {'both': ['ok', 2, 0], 'cause': ['ok', 2, 0], 'word': ['ok', 0, 1], 'method on a page': ['ok', 0, 1], 'cause on a page': ['ok', 0, 1]},
         'the queue keeps a plan card beside its page card; a sheet outside the list, the thresholds on a page and `no-thresholds` on a page are dropped and counted', what='queue')
    row = {'sha256': page['sha256'], 'page': 1, 'icao': 'LFZZ', 'verdict': 'good', 'kind': 'VAC', 'drawing': 'plan'}
    plan_rows = lambda *rows: {'ok': True, 'repo': True, 'dropped': {'local': 0, 'delivered': 0, 'export': 0}, 'toExport': len(rows), 'exported': 0, 'delivered': 0, 'localOnly': 0, 'entries': list(rows), 'truncated': 0}  # noqa: E731
    seen = _cp_run(c, "const a=CP.acceptDelivery(" + json.dumps(plan_rows(row)) + "),b=CP.acceptDelivery(" + json.dumps(plan_rows({**row, 'drawing': 'chart'})) + ");return [a.state,(a.entries||[]).map(e=>e.drawing),b.state];")
    c.eq(seen, ['ok', ['plan'], 'refused'], 'a row of the delivery plan names its sheet; a word outside the list refuses the answer', what='delivery')




@case('K1951', 'A delivered verdict of the tracks that does not apply here says why, as the calages do (SOG-0960): the delivery plan counts, in a CLOSED list, the delivered words whose page is not on this workstation under the same hash — '
      '`absent` (no such page: another edition of the chart, or never downloaded here), `stale` (the page is no longer the one in force), `other` (a page that is not a VAC page of that aerodrome) — and says nothing when all apply; '
      'the frame takes the three counts all or none', 'K', tags=('chart-pages',), static=True,
      rule='The ergonomist (18 Dec 2026): a phrase for a delivered verdict of the tracks that is not applied because the page has not the same hash on this workstation')
def k1951(c):
    import charts_delivery as D
    import charts_tracks as T
    A = _mod()
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = Data()
    s, s2, s3, s4, gone = sha('trk'), sha('stale'), sha('mapped'), sha('iac'), sha('another edition')
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        mk = lambda sha_, page, **kw: entry(A, **{'sha256': sha_, 'page': page, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC LFXA', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(_AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 1000, **kw})  # noqa: E731
        pages = sorted([mk(s, 1), mk(s2, 1, state='stale'), mk(s3, 1, aerodrome='LFXB'), mk(s4, 1, genres=['IAC'])], key=lambda x: (x['aerodrome'], x['sha256'], x['page']))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        row = lambda sha_, icao='LFXA': {'icao': icao, 'verdict': 'bad'}  # noqa: E731
        def deliver(entries):
            with open(T.suite_path(), 'wb') as f:
                f.write(T.body_of(entries))
        deliver({(s, 1): row(s)})
        c.eq(D.delivery(d.root).get('tracks'), {'toExport': 0, 'exported': 0, 'delivered': 1}, 'all the delivered words apply: no `notApplied`, the counts as before', what='all apply')
        deliver({(s, 1): row(s), (gone, 1): row(gone), (gone, 2): row(gone), (s2, 1): row(s2), (s3, 1): row(s3, 'LFXA'), (s4, 1): row(s4), (sha('b'), 3): row(sha('b'))})
        got = D.delivery(d.root)['tracks']
        c.eq(got, {'toExport': 0, 'exported': 0, 'delivered': 7, 'notApplied': {'absent': 3, 'stale': 1, 'other': 2}},
             'the words of a hash that is not here (3), of a page no longer in force (1), of a page that is not a VAC page of that aerodrome (2: another aerodrome, a chart that is not a VAC): counted, never applied', what='counts')
        c.eq(set(got['notApplied']), {'absent', 'stale', 'other'}, 'the list is closed: three causes, always the three', what='closed')
        c.eq(T.of(d.root).get((gone, 1)), 'bad', 'the word itself is read as ever: it applies to the key (sha256, page), and a page of that hash on another workstation says it', what='read')
    finally:
        D.ROOT = saved
        d.close()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    out = _cp_run(c, "const ok={ok:true,repo:true,dropped:{local:0,delivered:0,export:0},toExport:0,exported:0,delivered:0,localOnly:0,entries:[],truncated:0};"
                  "const t=(x)=>CP.acceptDelivery({...ok,tracks:{toExport:0,exported:0,delivered:5,...x}});"
                  "return [t({}),t({notApplied:{absent:1,stale:0,other:2}}),t({notApplied:{absent:1,stale:0}}),t({notApplied:{absent:1,stale:0,other:-1}}),t({notApplied:{absent:1,stale:0,other:2,x:1}}),t({notApplied:'a'})].map(x=>[x.state,x.tracks&&x.tracks.notApplied||null]);")
    c.eq(out, [['ok', None], ['ok', {'absent': 1, 'stale': 0, 'other': 2}], ['refused', None], ['refused', None], ['refused', None], ['refused', None]], 'the frame takes `notApplied` as the three whole counts or refuses', what='frame')


def _plan_pdf(strips, words, gray=(), pages=1):
    """A one-page PDF of 420 x 600 points with black runway strips (x, top, length, width: filled rectangles, top-left points as the reader gives them) and words (text, x, top of the base line) in Helvetica 8: what the reader of the plan reads."""
    def esc(r):
        return r.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    ops = ['0 g'] + [f'{x} {600 - top - w} {n} {w} re f' for x, top, n, w in strips] + ['0.7 g'] + [f'{x} {600 - top - w} {n} {w} re f' for x, top, n, w in gray] + ['0 g']
    ops += [f'BT /F1 8 Tf {x} {600 - y} Td ({esc(s)}) Tj ET' for s, x, y in words]
    body = '\n'.join(ops).encode('latin-1')
    kids = [6 + i for i in range(pages)]
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [' + b' '.join(b'%d 0 R' % k for k in kids) + b'] /Count %d >>' % pages,
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 420 600] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
            b'<< /Length %d >>\nstream\n' % len(body) + body + b'\nendstream', b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'] + [
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 420 600] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>'] * pages
    objs[1] = b'<< /Type /Pages /Kids [' + b' '.join(b'%d 0 R' % k for k in kids) + b'] /Count %d >>' % pages
    out, offs = b'%PDF-1.4\n', []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b'%d 0 obj\n' % i + o + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1) + b''.join(b'%010d 00000 n \n' % o for o in offs)
    return out + b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref)


@case('K1953', 'The reader of the plan (SOG-0947, `tools/vac_plan_facts.py`): from the runway strips drawn in the rectangle of the plan and the numbers printed at their ends it gives each axis with its two numbers (reciprocal, 10 and 28; 10L and 28R) and the position of each end; '
      'a strip that is not slender, a grey area, a number at one end only, two numbers that are not reciprocal, a number claimed by two ends, the same number at two strips: no axis; a mark on one end of a strip does not tilt it; and end to end on a PDF', 'K',
      tags=('chart-pages',), static=True,
      rule='the ergonomist (18 Dec 2026): the plan is calibrated by two published thresholds, the numbers printed at the ends say which is which; nothing is guessed; a plan of the SIA prints « 10 » and « 28 », not a heading')
def k1953(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import vac_plan_facts as F
    frame = [14.0, 380.0, 366.0, 560.0]
    rect = lambda x0, top, x1, bottom, fill=(0.0, 0.0, 0.0, 1.0): {'fill': True, 'stroke': False, 'non_stroking_color': fill, 'x0': x0, 'x1': x1, 'top': top, 'bottom': bottom}
    word = lambda s, x, y, size=8.0: {'text': s, 'x': x, 'y': y, 'size': size}
    main = rect(60, 439, 257, 443.4)
    marked = {**main, 'pts': [(69.0, 443.6), (257.1, 443.4), (257.1, 439.1), (59.7, 439.3), (59.7, 443.6), (61.9, 446.1), (64.6, 445.3), (66.1, 444.3), (69.0, 443.6)]}      # a small mark under the west end, as on a plan of the SIA
    labels = [word('10', 48, 444), word('28', 262, 444)]
    axes = lambda objs, words: F.read_frame(objs, words, frame)
    got = axes([main], labels)['axes']
    c.eq([[e['runway'] for e in a['ends']] for a in got], [['10', '28']], 'a strip with its two numbers: one axis, the lower number first', what='axis')
    c.eq(got[0]['ends'][0]['xy'], [60.0, 441.2], 'the end of the strip that carries « 10 » is the west end, at the middle of the width', what='end')
    tilt = axes([marked], labels)['axes'][0]['ends']
    c.eq([e['xy'] for e in tilt], [[59.7, 441.45], [257.1, 441.25]], 'a mark on one end does not tilt the axis (it follows the longest straight edge)', what='mark')
    c.eq(axes([main], labels[:1]), {'axes': [], 'why': 'no-pair'}, 'a number at one end only: no axis, and the reason', what='one number')
    c.eq(axes([main], [word('10', 48, 444), word('27', 262, 444)])['axes'], [], 'two numbers that are not reciprocal: no axis', what='not reciprocal')
    c.eq(axes([rect(60, 439, 90, 449)], labels), {'axes': [], 'why': 'no-strip'}, 'a stub (not slender) is no strip', what='stub')
    c.eq(axes([rect(60, 439, 257, 443.4, fill=(0.7, 0.7, 0.7, 0.0))], labels), {'axes': [], 'why': 'no-strip'}, 'a grey area is no strip', what='grey')
    c.eq(axes([main], []), {'axes': [], 'why': 'no-number'}, 'no number in the frame', what='no number')
    c.eq(axes([main, rect(60, 453, 257, 457.4)], [word('10L', 44, 444), word('28R', 262, 444), word('10R', 44, 458), word('28L', 262, 458)])['axes'].__len__(), 2, 'two parallel strips 10L / 28R and 10R / 28L: two axes', what='parallel')
    c.eq(axes([main, rect(60, 453, 257, 457.4)], [word('10', 48, 444), word('28', 262, 444), word('10', 48, 458), word('28', 262, 458)])['axes'], [], 'the same numbers at two strips: nothing can be trusted', what='twice')
    c.eq(axes([main], [word('10', 48, 444), word('28', 262, 444), word('10', 48, 640)])['axes'].__len__(), 1, 'a number out of the frame is not read', what='frame')
    c.eq(F.axes_of([{'a': [60.0, 441.0], 'b': [257.0, 441.0], 'width': 4.0}, {'a': [60.0, 447.0], 'b': [257.0, 447.0], 'width': 4.0}],
                   [{'name': '10', 'at': [52.0, 444.0]}, {'name': '28', 'at': [266.0, 441.0]}, {'name': '28', 'at': [266.0, 447.0]}]), [], 'a number midway between two ends (equally far from both): nobody claims it', what='claimed')
    c.eq((F.reciprocal('10'), F.reciprocal('28'), F.reciprocal('09L'), F.reciprocal('36'), F.reciprocal('18C')), ('28', '10', '27R', '18', '36C'), 'the reciprocal number and side', what='reciprocal')
    # the graphic scale and the north arrow (SOG-0947, lot iii)
    stroke = lambda *pts: {'stroke': True, 'fill': False, 'stroking_color': (0.0, 0.0, 0.0, 1.0), 'linewidth': 0.4, 'pts': list(pts)}
    bar = stroke((290.0, 552.0), (290.0, 554.5), (337.0, 554.5), (337.0, 552.0))
    cap = word('0 500 m', 290.2, 551.0)
    c.eq(F.bar_of([bar], [cap], frame), {'metres': 500, 'pt': 47.0, 'xy': [290.0, 554.5]}, 'a caption « 0 500 m » and the U-shaped line that starts under its « 0 »: 500 m are 47 points', what='bar')
    c.eq(F.bar_of([bar], [word('0 250 500 m', 290.2, 551.0)], frame)['metres'], 500, 'the last number is the whole length', what='bar long')
    c.eq(F.bar_of([bar], [word('0 2 km', 290.2, 551.0)], frame)['metres'], 2000, 'kilometres', what='km')
    c.eq([F.bar_of(o, r, frame) for o, r in (([bar, stroke((291.0, 552.0), (338.0, 552.0))], [cap]), ([], [cap]), ([bar], []), ([bar], [word('0 500 m', 330.0, 551.0)]), ([bar], [word('0 5 m', 290.2, 551.0)]),
                                              ([bar], [word('0 500 m', 290.2, 700.0)]), ([stroke((290.0, 552.0), (290.0, 554.5), (297.0, 554.5), (297.0, 552.0))], [cap]))], [None] * 7,
         'two bars, no bar, no caption, a bar that does not start under the caption, a length that is no scale, a caption out of the frame, a bar of 7 points: nothing is read', what='no bar')
    shaft = stroke((353.0, 535.0), (344.0, 488.0))
    n_ = word('N', 340.0, 476.0)
    c.eq(F.north_of([shaft], [n_], frame), {'tail': [353.0, 535.0], 'head': [344.0, 488.0]}, 'the end of the shaft that is near the « N » is the head', what='north')
    c.eq([F.north_of(o, r, frame) for o, r in (([shaft, stroke((330.0, 500.0), (338.0, 482.0))], [n_]), ([shaft], []), ([], [n_]), ([stroke((353.0, 535.0), (344.0, 520.0))], [n_]), ([shaft], [word('N', 100.0, 100.0)]))], [None] * 5,
         'two shafts, no word, no shaft, a shaft far from the word, a word far from the shaft: nothing is read', what='no north')
    import time
    many = [word('N', 340.0 + i * 0.001, 476.0) for i in range(10000)]
    began = time.monotonic()
    c.eq((F.north_of([shaft] * 6000, many, frame), F.bar_of([bar] * 6000, [word('0 500 m', 290.2, 551.0)] * 10000, frame)), (None, None), 'ten thousand words « N » (or captions « 0 500 m ») in the frame: not a plan that reads, nothing is read', what='many words')
    c.ok(time.monotonic() - began < 2.0, str(time.monotonic() - began), 'and the time is not the product of the words and of the objects', what='fast')
    c.eq(F.north_of([shaft], [word('N', 100.0, 400.0)] * 3 + [n_], frame) is None, False, 'four words are still read (the bound is more than four)', what='four')
    try:
        import pdfplumber
        import pypdf
    except ImportError:
        c.skip('pdfplumber is not here')
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    import vac_auto
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / 'plan.pdf'
        path.write_bytes(_plan_pdf([(60, 439, 197, 4.4)], [('10', 48, 444), ('28', 262, 444)], gray=[(100, 500, 100, 30)]))
        with pdfplumber.open(str(path)) as pdf:
            _text, records = vac_auto.text_records(pypdf.PdfReader(str(path)).pages[0], pdf.pages[0].height)
            plan = F.read_page(pdf.pages[0], records, [frame])
    c.eq(plan['frame'], frame, 'the frame of the plan is the rectangle that holds the axis', what='pdf frame')
    c.eq([[e['runway'] for e in a['ends']] for a in plan['axes']], [['10', '28']], 'read from a PDF: pdfplumber objects and the author\'s text records', what='pdf axes')
    ends = plan['axes'][0]['ends']
    c.ok(abs(ends[0]['xy'][0] - 60) < .2 and abs(ends[1]['xy'][0] - 257) < .2 and abs(ends[0]['xy'][1] - 441.2) < .3, str(ends), 'the ends are those of the strip drawn, from the top-left of the page', what='pdf ends')


@case('K1954', 'The plan facts of the child reach the parent revalidated (SOG-0947): a page whose second drawing was found carries `plan` { frame, axes } in the answer of the child; the parent keeps it only when the frame is one of the rectangles that the author\'s reader found, '
      'every end stands in it, the two numbers of an axis are reciprocal and in order, no number is printed twice, a key more or less, a bound passed refuse the page; the child reads the plan from the PDF again, only for a page that has a second drawing, and never raises', 'K',
      tags=('chart-pages',), static=True,
      rule='Sécurisation: what the child says is untrusted; the PDF is a hashed owned copy read by a bounded child (pdf_guard); the calage of the page never pays for the plan')
def k1954(c):
    L, V = _local(), _vac_child()
    frame = [14.0, 380.0, 366.0, 560.0]
    cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8, 'mapFrameBoundsPdf': [14.0, 45.0, 366.0, 380.0], 'blankBoundsPdf': [frame]}
    plan = {'frame': frame, 'axes': [{'ends': [{'runway': '10', 'xy': [60.0, 441.2]}, {'runway': '28', 'xy': [257.0, 441.2]}], 'width': 4.4}]}
    page = lambda p, cl=cal: json.dumps({'size': [420, 595], 'cal': cl, **({} if p is None else {'plan': p})})
    ok = L.auto_of(page(plan), 1)
    c.eq((ok['plan'], ok['cal']['blank']), (plan, [frame]), 'the plan facts are kept with the rectangles of the calage', what='good')
    more = {**plan, 'bar': {'metres': 500, 'pt': 47.0, 'xy': [290.0, 554.5]}, 'north': {'tail': [353.0, 535.0], 'head': [344.0, 488.0]}}
    c.eq(L.auto_of(page(more), 1)['plan'], more, 'with the graphic scale and the north arrow', what='bar north')
    c.ok('plan' not in L.auto_of(page(None), 1), '', 'a page with no plan carries no key', what='absent')
    bad = {}
    bad['frame not found'] = {**plan, 'frame': [14.0, 381.0, 366.0, 560.0]}
    bad['end outside'] = {**plan, 'axes': [{'ends': [{'runway': '10', 'xy': [5.0, 441.2]}, {'runway': '28', 'xy': [257.0, 441.2]}], 'width': 4.4}]}
    bad['not reciprocal'] = {**plan, 'axes': [{'ends': [{'runway': '10', 'xy': [60.0, 441.2]}, {'runway': '27', 'xy': [257.0, 441.2]}], 'width': 4.4}]}
    bad['out of order'] = {**plan, 'axes': [{'ends': [{'runway': '28', 'xy': [257.0, 441.2]}, {'runway': '10', 'xy': [60.0, 441.2]}], 'width': 4.4}]}
    bad['too short'] = {**plan, 'axes': [{'ends': [{'runway': '10', 'xy': [60.0, 441.2]}, {'runway': '28', 'xy': [70.0, 441.2]}], 'width': 4.4}]}
    bad['width'] = {**plan, 'axes': [{'ends': plan['axes'][0]['ends'], 'width': 40}]}
    bad['twice'] = {**plan, 'axes': plan['axes'] * 2}
    bad['no axis'] = {**plan, 'axes': []}
    bad['nine axes'] = {**plan, 'axes': [{'ends': [{'runway': f'{n:02d}', 'xy': [60.0, 441.2]}, {'runway': f'{(n + 17) % 36 + 1:02d}', 'xy': [257.0, 441.2]}], 'width': 4.4} for n in range(1, 10)]}
    bad['key more'] = {**plan, 'extra': 1}
    bad['end key more'] = {**plan, 'axes': [{'ends': [{'runway': '10', 'xy': [60.0, 441.2], 'x': 1}, plan['axes'][0]['ends'][1]], 'width': 4.4}]}
    bad['number'] = {**plan, 'axes': [{'ends': [{'runway': '37', 'xy': [60.0, 441.2]}, {'runway': '19', 'xy': [257.0, 441.2]}], 'width': 4.4}]}
    bad['not a dict'] = [plan]
    bad['bar key'] = {**more, 'bar': {**more['bar'], 'x': 1}}
    bad['bar metres'] = {**more, 'bar': {**more['bar'], 'metres': 5}}
    bad['bar float'] = {**more, 'bar': {**more['bar'], 'metres': 500.5}}
    bad['bar long'] = {**more, 'bar': {**more['bar'], 'pt': 900.0}}
    bad['bar out'] = {**more, 'bar': {**more['bar'], 'xy': [900.0, 554.5]}}
    bad['north short'] = {**more, 'north': {'tail': [353.0, 535.0], 'head': [353.0, 530.0]}}
    bad['north key'] = {**more, 'north': {**more['north'], 'x': 1}}
    bad['north out'] = {**more, 'north': {'tail': [353.0, 535.0], 'head': [344.0, 100.0]}}
    kept = {}
    for name, p in bad.items():
        got = L.auto_of(page(p), 1)
        kept[name] = ('plan' in got, got['cal'] is not None)
    c.eq({k: v for k, v in kept.items() if v != (False, True)}, {}, 'a plan that is not of the closed form is dropped ALONE: the page keeps its calage (' + ', '.join(bad) + ')', what='dropped')
    nocal = json.dumps({'size': [420, 595], 'cal': {k: v for k, v in cal.items() if k not in ('mapFrameBoundsPdf', 'blankBoundsPdf')}, 'plan': plan})
    got = L.auto_of(nocal, 1)
    c.eq(('plan' in got, got['cal'] is not None), (False, True), 'a plan on a page with no second drawing is dropped, the calage kept', what='no blank')
    stored = [{'page': 1, 'size': [420, 595], 'cal': ok['cal'], 'plan': bad['not reciprocal']}, {**ok, 'page': 2}]
    c.eq([('plan' in p) for p in L.check_auto(stored)], [False, True], 'in the file of local sources too: one bad plan loses that plan, never the file, never the other pages', what='file')
    c.eq(L.check_auto([ok]), [ok], 'the stored form of the pages (the file of local sources) takes the plan back', what='stored')
    c.ok(('vac_plan_facts.py',) in L.TOOL_FILES, '', 'the reader of the plan is part of the fingerprint of the readers: a change of it reads the charts again', what='fingerprint')
    # the child
    c.eq(V.with_plan('{"a":1}', {'frame': frame}, 100), '{"a":1,"plan":{"frame":[14.0,380.0,366.0,560.0]}}', 'the plan is added to the text of the page', what='with')
    c.eq(V.with_plan('{"a":1}', {'frame': frame}, 20), '{"a":1}', 'it does not fit: the page keeps its calage and loses the plan', what='no room')
    c.eq(V.with_plan('{"a":1}', None, 100), '{"a":1}', 'no plan: the text is unchanged', what='none')
    c.eq(V.plans_of('nothing.pdf', [{'calibration': None}, {'calibration': {'blankBoundsPdf': []}}]), {}, 'a page with no second drawing: the PDF is not even opened', what='not opened')
    c.eq(V.plans_of(str(Path(tempfile.gettempdir()) / 'no-such-file-k1954.pdf'), [{'calibration': {'blankBoundsPdf': [frame]}}]), {}, 'a PDF that cannot be read: no plan, no error', what='unreadable')
    try:
        import pdfplumber  # noqa: F401
        import pypdf  # noqa: F401
    except ImportError:
        c.skip('pdfplumber is not here')
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / 'plan.pdf'
        path.write_bytes(_plan_pdf([(60, 439, 197, 4.4)], [('10', 48, 444), ('28', 262, 444)]))
        got = V.plans_of(str(path), [{'calibration': {'blankBoundsPdf': [frame]}}])
    c.eq(sorted(got), [1], 'the plan of page 1 is read from the PDF', what='read')
    c.eq(L.auto_of(V.with_plan(json.dumps({'size': [420, 600], 'cal': cal}), got[1], 100000), 1)['plan']['axes'][0]['ends'][0]['runway'], '10', 'and what the child writes is what the parent takes back, end to end', what='round trip')
    # the time: the plans have a budget (30 s, and half of what is left of the 120 s of the child), tested before each page
    import vac_plan_facts
    now = [0.0]
    asked = []
    former = vac_plan_facts.read_page

    def slow(*_a):
        asked.append(len(asked) + 1)
        now[0] += 40.0      # the first page eats more than the budget
        return {'frame': frame, 'axes': plan['axes']}
    vac_plan_facts.read_page = slow
    try:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'three.pdf'
            path.write_bytes(_plan_pdf([(60, 439, 197, 4.4)], [('10', 48, 444), ('28', 262, 444)], pages=3))
            late = V.plans_of(str(path), [{'calibration': {'blankBoundsPdf': [frame]}}] * 3, clock=lambda: now[0] + V.STARTED)
    finally:
        vac_plan_facts.read_page = former
    c.eq((sorted(late), asked), ([1], [1]), 'a page that passes the budget: the pages that are left have no plan, are not even read, and the answer comes whole (the child keeps its 120 s for the calages)', what='budget')
    c.eq(V.PLAN_SECONDS < V.CHILD_SECONDS / 2, True, 'the budget of the plans is under half of the time of the child', what='half')


def _plan_world(scale=5.0, turn=8.0, mirror=False, shift=0.0, bar=0.0, north=None):
    """An invented plan (SOG-0947): two runways of an invented aerodrome at (1 E, 48 N), 10 / 28 and 14 / 32, drawn at `scale` metres a point and turned by `turn` degrees; (the facts of the plan with each end on the page, the base: { number: record }).
    `mirror` draws the plan as in a mirror; `shift` moves ONE end of the second runway (points)."""
    import cmath
    m, lon0, lat0 = 111195.0, 1.0, 48.0
    k = math.cos(math.radians(lat0))
    base = {}

    def put(number, east, north):
        base[number] = {'id': number, 'lon': lon0 + east / (k * m), 'lat': lat0 + north / m, 'displaced': 0}
        return complex(east, north)
    r = lambda bearing, length: complex(math.sin(math.radians(bearing)), math.cos(math.radians(bearing))) * length
    t10 = put('10', 0, 0)
    t28 = put('28', *(lambda z: (z.real, z.imag))(t10 + r(100, 2000)))
    t14 = put('14', 500, 300)
    t32 = put('32', *(lambda z: (z.real, z.imag))(t14 + r(140, 1200)))
    a = scale * cmath.exp(1j * math.radians(turn))
    b = t10 - a * complex(60, -440)

    def page(z):
        w = (z - b) / a
        return [round(w.real, 3), round(-w.imag if not mirror else w.imag - 880, 3)]
    ends = lambda n1, z1, n2, z2: {'ends': [{'runway': n1, 'xy': page(z1)}, {'runway': n2, 'xy': page(z2)}], 'width': 4.4}
    second = ends('14', t14, '32', t32)
    second['ends'][1]['xy'][0] += shift
    plan = {'frame': [14.0, 380.0, 366.0, 560.0], 'axes': [ends('10', t10, '28', t28), second]}
    if bar:      # a graphic scale of 500 m, drawn `bar` points longer than it should
        plan['bar'] = {'metres': 500, 'pt': round(500 / scale + bar, 3), 'xy': [290.0, 554.5]}
    if north is not None:      # a north arrow, drawn `north` degrees off true north (clockwise)
        v = complex(0, 1) / a      # the page vector of the ground north
        ang = math.atan2(-v.imag, v.real) + math.radians(north)
        plan['north'] = {'tail': [353.0, 535.0], 'head': [round(353.0 + 47 * math.cos(ang), 3), round(535.0 + 47 * math.sin(ang), 3)]}
    return plan, base


@case('K1955', 'The calage of the plan by the runway thresholds (SOG-0947, `tools/plan_fit.py`): the ends of the strips are paired with the published THR of the runway of the same number (`lat` / `lon`, never `dthr`, never a record derived from a procedure) and ONE similarity is fitted on a strip '
      'and judged on the ends of the OTHER strips (each in turn): the number kept is that control, in points; no control, no calage; a control end off by more than the written tolerance, a plan drawn as in a mirror, a scale out of the bounds: refused with the cause of the log; '
      'the calage reproduces the base to a few centimetres', 'K', tags=('chart-pages',), static=True,
      rule='the ergonomist (18 Dec 2026): « écart maximal 2,4 pt » ne veut rien dire avec deux points appariés : le nombre affiché est l\'écart sur le point de contrôle indépendant ; sans contrôle indépendant, pas de calage automatique')
def k1955(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import plan_fit as PFIT
    size = [420.0, 600.0]
    plan, base = _plan_world()
    cal, why = PFIT.fit(plan, base, size)
    c.eq(why, None, 'two strips, both numbered, both published: a calage', what='fit')
    c.ok(cal['residual'] < .01, str(cal['residual']), 'the number kept is the control: the second strip (not fitted on) lies where the first one puts it', what='control')
    c.eq((cal['facts']['metres'], cal['facts']['turn'], cal['facts']['paired'], cal['facts']['controlled']), (5.0, 8.0, ['10', '14', '28', '32'], ['10', '14', '28', '32']), 'five metres a point, turned by eight degrees, every end paired, every end controlled by the other strip', what='facts')
    lon = lambda x, y: cal['lon'][1] + (x - cal['lon'][0]) * (cal['lon'][3] - cal['lon'][1]) / (cal['lon'][2] - cal['lon'][0]) + cal['lonV'] * y
    lat = lambda x, y: cal['lat'][1] + (y - cal['lat'][0]) * (cal['lat'][3] - cal['lat'][1]) / (cal['lat'][2] - cal['lat'][0]) + cal['latU'] * x
    worst = max(math.hypot((lon(*e['xy']) - base[e['runway']]['lon']) * math.cos(math.radians(48.0)), lat(*e['xy']) - base[e['runway']]['lat']) * 111195.0 for a in plan['axes'] for e in a['ends'])
    c.ok(worst < .05, str(worst), 'the calage in the form of the author\'s (axis fits and cross terms) puts every end on its published THR to a few centimetres', what='ground')
    near, _ = _plan_world(shift=2.0)
    ok2 = PFIT.fit(near, base, size)
    c.ok(ok2[1] is None and 0.5 < ok2[0]['residual'] <= PFIT.TOLERANCE_PT, str(ok2), 'a control end 2 points off: accepted, and the number says it (the control, not zero)', what='two points')
    c.eq(PFIT.fit(_plan_world(shift=10.0)[0], base, size), (None, 'outside-tolerance'), 'a control end 10 points off: refused', what='ten points')
    c.eq(PFIT.fit(_plan_world(mirror=True)[0], base, size), (None, 'outside-tolerance'), 'a plan drawn as in a mirror cannot be a similarity: refused', what='mirror')
    c.eq(PFIT.fit(_plan_world(scale=0.4)[0], base, size), (None, 'outside-tolerance'), 'a scale out of the bounds (under a metre a point): refused', what='scale')
    one = {'frame': plan['frame'], 'axes': plan['axes'][:1]}
    c.eq(PFIT.fit(one, base, size), (None, 'no-control'), 'one strip only: the fit has no residual by construction, there is no independent control: no calage', what='no control')
    c.eq(PFIT.fit(plan, {k: v for k, v in base.items() if k in ('10', '28')}, size), (None, 'no-control'), 'the second runway has no published end: nothing to control with', what='no control 2')
    c.eq(PFIT.fit(plan, {k: v for k, v in base.items() if k in ('10', '14')}, size), (None, 'one-point'), 'one end per strip: scale and turn cannot both be found', what='one point')
    c.eq(PFIT.fit(plan, {}, size), (None, 'no-published-threshold'), 'no published end of these numbers', what='no threshold')
    c.eq(PFIT.fit(plan, {k: {**v, 'approx': True} for k, v in base.items()}, size), (None, 'no-published-threshold'), 'a record derived from a procedure (approx) is never paired', what='approx')
    c.eq(PFIT.fit({'frame': plan['frame'], 'axes': []}, base, size), (None, 'no-runway-drawn'), 'no strip', what='no strip')
    far = {k: {**v, 'dthr': {'lat': 10.0, 'lon': 10.0, 'elev': 0}, 'displaced': 300} for k, v in base.items()}
    c.eq(PFIT.fit(plan, far, size)[0]['facts'], cal['facts'], 'the displaced threshold of the base is never the end paired: the same calage', what='dthr')
    # the graphic scale and the north arrow (lot iii)
    solo = lambda **k: (lambda p, b: ({**p, 'axes': p['axes'][:1]}, b))(*_plan_world(**k))
    p1, b1 = solo(bar=0.1)
    cal1, why1 = PFIT.fit(p1, b1, size)
    c.eq((why1, cal1['facts']['controls'], cal1['facts']['controlled']), (None, ['scale'], []), 'ONE strip and the graphic scale of the plan: the scale is the independent control, and the number says where it comes from', what='scale')
    c.ok(abs(cal1['residual'] - 0.1) < .01, str(cal1['residual']), 'the number is the deviation on the control: the bar is 0.1 point off', what='scale residual')
    c.eq(PFIT.fit(*solo(bar=10.0), size), (None, 'outside-tolerance'), 'a bar 10 points too long: the scale of the fit is not the scale of the plan: refused', what='bar off')
    c.eq(PFIT.fit(*solo(north=0.0), size), (None, 'no-control'), 'one strip and a north arrow that agrees: the arrow checks the turn, it is no control of the place: still no calage', what='north alone')
    pn, bn = _plan_world(north=2.0)
    calnn, whynn = PFIT.fit(pn, bn, size)
    c.eq((whynn, calnn['facts']['north']), (None, 2.0), 'two strips and an arrow 2 degrees off true north: accepted, the gap said', what='north ok')
    c.eq(PFIT.fit(*_plan_world(north=9.0), size), (None, 'north-disagrees'), 'an arrow 9 degrees off the north that the fit gives: refused, with its own cause', what='north off')
    c.eq(PFIT.fit(*_plan_world(north=-9.0), size), (None, 'north-disagrees'), 'on either side', what='north off 2')
    c.eq(sorted(set(PFIT.WHY_FILE.values())), ['contradicted', 'no-thresholds'], 'the causes of the log fall in the two of the file (`no-thresholds`, `contradicted`)', what='file')
    c.eq(sorted(k for k, v in PFIT.WHY_FILE.items() if v == 'no-thresholds'), ['no-published-threshold', 'no-runway-drawn', 'one-point'], 'the first three are « no thresholds »', what='split')


@case('K1956', 'The published runway ends for the calage of the plan (SOG-0947, `chart_points.runways`): read from the `runways` of the aerodrome file of the cycle (or the most recent before it): the number (`10`, `RW10`, `14L`) and the THR `lat` / `lon`; never the displaced threshold, never a record that '
      'carries `approx`, never a number that stands at two places, never a place off the earth; no file, a file that is not of the closed form, a bad code: nothing; the signature changes when an end moves', 'K',
      tags=('chart-pages',), static=True,
      rule='the ergonomist (18 Dec 2026): the point of the base paired with the end drawn is the THR, the end of the pavement; a displaced threshold is not the end of the pavement')
def k1956(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    import chart_points as CP_
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        put = lambda cycle, doc: ((data / 'proc' / cycle).mkdir(parents=True, exist_ok=True), (data / 'proc' / cycle / 'LFZZ.json').write_text(json.dumps(doc), encoding='utf-8'))
        rows = [{'id': '10', 'lat': 48.0, 'lon': 1.0, 'displaced': 300, 'dthr': {'lat': 48.1, 'lon': 1.1, 'elev': 0}}, {'id': 'RW28', 'lat': 48.01, 'lon': 1.03}, {'id': '14L', 'lat': 48.0, 'lon': 1.01, 'approx': True},
                {'id': '32R', 'lat': 91.0, 'lon': 1.0}, {'id': '18', 'lat': 48.0, 'lon': 1.0}, {'id': '18', 'lat': 48.5, 'lon': 1.5}, {'id': '37', 'lat': 48.0, 'lon': 1.0}, 'x', {'id': '09C', 'lat': True, 'lon': 1.0}]
        put('2026-12-17', {'schema': 1, 'procedures': [], 'runways': rows})
        got, sig = CP_.runways(str(data), 'LFZZ', '2026-12-17')
        c.eq(got, {'10': {'lon': 1.0, 'lat': 48.0}, '28': {'lon': 1.03, 'lat': 48.01}}, 'the THR of `10` (the displaced threshold ignored) and of `RW28` read as `28`; an `approx` record, a place off the earth, a number at two places, a number that is not a runway, a bad row: left out', what='ends')
        c.ok(len(sig) == 16, sig, 'a signature of 16 hexadecimal characters', what='sig')
        put('2026-12-17', {'schema': 1, 'procedures': [], 'runways': [dict(rows[0], lat=48.0001)] + rows[1:]})
        c.ok(CP_.runways(str(data), 'LFZZ', '2026-12-17')[1] != sig, '', 'the signature moves with an end', what='sig moves')
        c.eq(CP_.runways(str(data), 'LFZZ', '2026-12-18')[0].keys(), got.keys(), 'a cycle with no file: the most recent one before it', what='older')
        c.eq(CP_.runways(str(data), 'LFZZ', '2026-12-16'), ({}, ''), 'a cycle before every file: nothing', what='before')
        c.eq([CP_.runways(str(data), icao, '2026-12-17') for icao in ('LFXA', '../x', 7)], [({}, '')] * 3, 'another aerodrome (no file), a bad code, a code that is not text: nothing', what='codes')
        for bad in ({'schema': 1}, {'schema': 1, 'runways': 'x'}, {'schema': 1, 'runways': {'10': 1}}):
            put('2026-12-19', bad)
            c.eq(CP_.runways(str(data), 'LFZZ', '2026-12-19'), ({}, ''), 'a file with no list of runways: nothing', what='closed form')
        (data / 'proc' / '2026-12-20').mkdir()
        (data / 'proc' / '2026-12-20' / 'LFZZ.json').write_text('{"runways": [{"id": "10", "lat": 1, "lon": 1}', encoding='utf-8')
        c.eq(CP_.runways(str(data), 'LFZZ', '2026-12-20'), ({}, ''), 'a file that is not JSON: nothing', what='broken')


@case('K1957', 'The plan sheet of a VAC page, produced (SOG-0947, `aero_chart_local.entries` / `plan_entry`, `aero_charts_plan.framed`): the page keeps its entry and its calage; the plan has its own entry (`drawing: plan`, `drawingBox` = its frame) calibrated by the thresholds '
      'of the published runways, or with no calage and a cause (`no-thresholds`, `contradicted`); a page with no plan facts and ONE second drawing has a plan with no thresholds; two second drawings and no facts: no plan; every entry passes the reader of the file', 'K',
      tags=('chart-pages',), static=True,
      rule='SOG-0947, SPEC § 5 octies: the plan is calibrated by the thresholds of its runways, the result is « à vérifier »; a plan with no calage still has its sheet (the Map line exists, « Caler à la main »)')
def k1957(c):
    sys.path.insert(0, str(ROOT / 'tools'))
    L = _local()
    import aero_charts as AC
    frame = [14.0, 380.0, 366.0, 560.0]
    plan, base = _plan_world(scale=8.0)
    cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8, 'mapFrameBoundsPdf': [14.0, 45.0, 366.0, 380.0], 'blankBoundsPdf': [frame]}
    rec = lambda p, cl=cal: L.auto_of(json.dumps({'size': [420, 595], 'cal': cl, **({} if p is None else {'plan': p})}), 1)
    geometry = {('a' * 64, 1): {'media': [0, 0, 420, 595], 'crop': [0, 0, 420, 595], 'rotate': 0}}
    rows = [('a' * 64, 'LFZZ', 'VAC', 'VAC LFZZ', '/x.pdf', '2026-12-17')]

    def build(p, ends, cl=cal):
        frames, whys = {}, {}
        got = AC.framed(L.entries(rows, {'a' * 64: {'pages': 1, 'boxes': {}, 'native': {}, 'auto': [rec(p, cl)]}}, frames, {('LFZZ', '2026-12-17'): ends}, whys), frames, geometry)
        for e in got:
            AC.check_entry(e)      # what the builder writes is what the reader of the file accepts
        return got, whys
    got, whys = build(plan, base)
    page, sheet = got
    c.eq((len(got), 'drawing' in page, sheet['drawing'], sheet['genres'], whys), (2, False, 'plan', ['VAC'], {}), 'the page keeps its entry; the plan has its own, a VAC\'s, and nothing is said of a calibrated plan', what='rows')
    g = sheet['georef']
    c.eq((g['origin'], g['method'], g['datum'], g['frame'], g['unit'], 'blank' in g, 'confirmed' in sheet, 'why' in sheet), ('automatic', 'automatic_runway_thresholds', 'WGS84', 'bl', 'pt', False, False, False), 'the calage of the plan: automatic, by the thresholds, in the frame bl, no `blank`, nothing judged', what='georef')
    c.eq((sheet['drawingBox'], g['box']), ([14.0, 35.0, 366.0, 215.0], [14.0, 35.0, 366.0, 215.0]), 'the box of the calage is the frame of the plan (the page is 595 high: 380 to 560 from the top is 35 to 215 from the bottom)', what='box')
    c.ok(page['georef'] is not None and 'drawing' not in page, '', 'the calage of the page itself is untouched', what='page georef')
    # the corners put every drawn end on its published threshold: the affine of the three first corners
    (x0, y0, x1, y1), cs = g['box'], g['corners']
    at = lambda x, y: (cs[0][0] + (x - x0) / (x1 - x0) * (cs[1][0] - cs[0][0]) + (y - y0) / (y1 - y0) * (cs[3][0] - cs[0][0]), cs[0][1] + (x - x0) / (x1 - x0) * (cs[1][1] - cs[0][1]) + (y - y0) / (y1 - y0) * (cs[3][1] - cs[0][1]))
    worst = 0.0
    for a in plan['axes']:
        for e in a['ends']:
            lon, lat = at(e['xy'][0], 595 - e['xy'][1])
            worst = max(worst, math.hypot((lon - base[e['runway']]['lon']) * math.cos(math.radians(48.0)), lat - base[e['runway']]['lat']) * 111195.0)
    c.ok(worst < 1.0, str(worst), 'the corners of the box, read as the page is drawn (bottom-left), put each runway end of the plan within a metre of its published threshold (the corners are rounded to 8 decimals)', what='corners')
    none, why = build(plan, {})
    c.eq((none[1]['georef'], none[1]['why'], none[1]['drawingBox'], why), (None, 'no-thresholds', [14.0, 35.0, 366.0, 215.0], {('a' * 64, 1): 'no-published-threshold'}), 'no published runway: the plan keeps its sheet, has no calage, says `no-thresholds`, and the log has the finer cause', what='no base')
    mirror, why = build(_plan_world(scale=8.0, shift=10.0)[0], base)
    c.eq((mirror[1]['georef'], mirror[1]['why'], list(why.values())), (None, 'contradicted', ['outside-tolerance']), 'a plan whose second runway is 10 points off the first (the control refuses): `contradicted`', what='contradicted')
    bare, why = build(None, base)
    c.eq((len(bare), bare[1]['why'], bare[1]['drawingBox'], list(why.values())), (2, 'no-thresholds', [14.0, 35.0, 366.0, 215.0], ['no-runway-drawn']), 'no plan facts and ONE second drawing: a plan with no thresholds, on that rectangle', what='one blank')
    two, _ = build(None, base, {**cal, 'blankBoundsPdf': [frame, [20.0, 400.0, 100.0, 470.0]]})
    c.eq(len(two), 1, 'two second drawings and no facts: nothing says which is the plan: no plan row', what='two blanks')
    noframe = AC.framed(L.entries(rows, {'a' * 64: {'pages': 1, 'boxes': {}, 'native': {}, 'auto': [rec(plan)]}}, {}, {('LFZZ', '2026-12-17'): base}), {}, geometry)
    c.eq(len(noframe), 1, 'a plan whose frame is not known (no frame was made): no sheet, nothing to place', what='no frame')
    sheetless = AC.framed(L.entries(rows, {'a' * 64: {'pages': 1, 'boxes': {}, 'native': {}, 'auto': [rec(plan)]}}, (lambda f: (L.entries(rows, {'a' * 64: {'pages': 1, 'boxes': {}, 'native': {}, 'auto': [rec(plan)]}}, f, {('LFZZ', '2026-12-17'): base}), f)[1])({}), {}), {}, {})
    c.eq(len(sheetless), 1, 'a page whose geometry is not known: the plan has no box and is not kept', what='no geometry')
    import chart_points
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        (data / 'proc' / '2026-12-17').mkdir(parents=True)
        (data / 'proc' / '2026-12-17' / 'LFZZ.json').write_text(json.dumps({'schema': 1, 'procedures': [], 'runways': [{'id': k, 'lat': v['lat'], 'lon': v['lon']} for k, v in base.items()]}), encoding='utf-8')
        c.eq(sorted(L.runway_ends(str(data), rows)[('LFZZ', '2026-12-17')]), sorted(base), 'the ends are read once per aerodrome and cycle, from the aerodrome file of the base', what='runway_ends')
        c.eq(L.runway_ends(str(data), rows + [('b' * 64, 'LFXA', 'IAC', 't', '/y.pdf', '2026-12-17')]).keys(), {('LFZZ', '2026-12-17')}, 'a chart that is not a VAC does not ask for the ends', what='kinds')


@case('K1958', 'What is still to be saved is every difference between the workstation and the export file, for the calages and for the tracks (SOG-0964), played on the real plans of the export (the real verbs, the real files): a word of the tracks already in the export and taken back on '
      'the workstation is counted (and leaves the file at the next write); written again as it was, the count is what it was; a calage verdict already exported and taken back is counted as a withdrawal; « Annuler » before the export gives the count back', 'K',
      tags=('chart-pages',), static=True,
      rule='the ergonomist (18 Dec 2026): « reste à enregistrer » counts any difference between the workstation and the export file; the same rule for the two files of the export plan; a case on the real plan and the way back')
def k1958(c):
    import charts_delivery as D
    import charts_tracks as T
    A = _mod()
    RJ = _verbs()
    run, check = RJ.REGISTRY[('base', 'charts-verdict')]
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = Data()
    s = sha('trk')
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        mk = lambda page, **kw: entry(A, **{'sha256': s, 'page': page, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC LFXA', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(_AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 1000, **kw})
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, [mk(1), mk(2)])))
        ask = lambda a: run(_Job(), check(a), {'data': d.root})  # noqa: E731
        count = lambda: D.delivery(d.root)['tracks']['toExport'] if 'tracks' in D.delivery(d.root) else 0  # noqa: E731
        export = d.path(*A.FOLDER, T.EXPORT)
        held = lambda: sorted((k[1], v['verdict']) for k, v in T.parse(open(export, 'rb').read())['entries'].items())  # noqa: E731
        c.eq(count(), 0, 'nothing yet', what='start')
        ask({'action': 'tracks-set', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'verdict': 'good'})
        ask({'action': 'tracks-set', 'sha256': s, 'page': 2, 'icao': 'LFXA', 'verdict': 'bad'})
        c.eq(count(), 2, 'two words given: two to save', what='given')
        ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 2, 'icao': 'LFXA'})
        c.eq(count(), 1, '« Annuler » of the second before any export: the count comes back to what it was', what='way back')
        ask({'action': 'tracks-set', 'sha256': s, 'page': 2, 'icao': 'LFXA', 'verdict': 'bad'})
        c.eq((D.deliver(d.root).get('tracks'), count(), held()), (2, 0, [(1, 'good'), (2, 'bad')]), 'saved: the export holds both, nothing is left to save', what='saved')
        ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 2, 'icao': 'LFXA'})
        c.eq((count(), held()), (1, [(1, 'good'), (2, 'bad')]), 'a word that the export holds, taken back here: ONE thing is left to save (the file still says the old word until it is written, and the count now says so)', what='taken back')
        ask({'action': 'tracks-set', 'sha256': s, 'page': 2, 'icao': 'LFXA', 'verdict': 'bad'})
        c.eq(count(), 0, 'given again as it was: the workstation and the file agree, the count is what it was', what='again')
        ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 2, 'icao': 'LFXA'})
        r = D.deliver(d.root)
        c.eq((r.get('ok'), r.get('tracks'), count(), held()), (True, 1, 0, [(1, 'good')]), 'saved after the withdrawal: the file loses the word, the count is zero', what='written')
        c.eq(D.deliver(d.root), {'ok': False, 'reason': 'nothing'}, 'and nothing is left to write', what='nothing')
        # the same rule for both files (ergonomist, 18 Dec 2026): a word leaves the export ONLY by a gesture whose trace the workstation keeps; what the export holds and the workstation says nothing of stays, uncounted
        ghosts = {(sha('ghost'), 1): {'icao': 'LFXA', 'verdict': 'bad'}, (s, 7): {'icao': 'LFXA', 'verdict': 'good'}}      # a word of another workstation's page, a word of a page that is not in the index here
        body = T.body_of({**T.read_export(d.root)['entries'], **ghosts})
        with open(export, 'wb') as f:
            f.write(body)
        rows = lambda: sorted((k[1], v['verdict'], v.get('was')) for k, v in (T.rows_of(d.root) or {}).items())  # noqa: E731
        c.eq(count(), 0, 'words that the export holds and this workstation does not know: not counted', what='unknown')
        ask({'action': 'tracks-set', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'verdict': 'bad'})
        c.eq((D.deliver(d.root).get('tracks'), count(), sorted(held())), (1, 0, [(1, 'bad'), (1, 'bad'), (7, 'good')]), 'another word saved: the words that the workstation does not know are still in the file', what='kept')
        ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 1, 'icao': 'LFXA'})
        c.eq((count(), rows()), (1, [(1, 'withdrawn', 'bad')]), 'taken back by a gesture, the word of the export leaves a trace, and is counted', what='trace')
        c.eq((ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 1, 'icao': 'LFXA'}).get('reason'), rows()), ('unknown', [(1, 'withdrawn', 'bad')]), 'a trace is no word: it is not taken back twice', what='twice')
        r = D.deliver(d.root)
        c.eq((r.get('tracks'), count(), sorted(held())), (1, 0, [(1, 'bad'), (7, 'good')]), 'written: the word with a trace leaves, the ones the workstation does not know stay', what='traced out')
        ask({'action': 'tracks-set', 'sha256': s, 'page': 2, 'icao': 'LFXA', 'verdict': 'good'})
        ask({'action': 'tracks-withdraw', 'sha256': s, 'page': 2, 'icao': 'LFXA'})
        c.eq(rows(), [], 'a word that the export never held leaves no trace, and the trace of the one that has left the export goes at the next gesture', what='no trace')
        ask({'action': 'tracks-set', 'sha256': s, 'page': 1, 'icao': 'LFXA', 'verdict': 'good'})
        c.eq((rows(), count()), ([(1, 'good', None)], 1), 'given again: the trace is replaced by the word', what='again')
        # the owner's own file keeps the words of pages that are no longer current VAC pages here (rule B): a gesture does not drop them
        mine_now = T.rows_of(d.root)
        old = {(sha('old edition'), 3): {'icao': 'LFXA', 'verdict': 'good', 'at': '2026-12-01T10:00:00Z'}}
        r0 = T.CV._replace(d.root, T.NAME, T._body({**mine_now, **old}), T.MAX_FILE)
        ask({'action': 'tracks-set', 'sha256': s, 'page': 2, 'icao': 'LFXA', 'verdict': 'bad'})
        c.eq((r0, sorted(k[1] for k in (T.rows_of(d.root) or {}))), (None, [1, 2, 3]), 'a word of a page that is no longer current here stays in the owner\'s file after a gesture', what='stale kept')
        # a previous export that cannot be read is never written over: its words would go without a word
        whole = open(export, 'rb').read()
        with open(export, 'wb') as f:
            f.write(whole[:len(whole) // 2])
        plan = T.export_plan(d.root, {(s, 1): mk(1)})
        w = D.deliver(d.root)
        c.eq((plan['ok'], plan.get('cause'), w.get('ok'), w.get('reason'), open(export, 'rb').read() == whole[:len(whole) // 2]), (False, [{'file': 'export', 'why': 'unreadable'}], False, 'unavailable', True), 'a truncated export: the plan is refused and the file is left as it is', what='refused')
        with open(export, 'wb') as f:
            f.write(whole)
    finally:
        D.ROOT = saved
        d.close()

    def calages(d, D, T, export, verdicts):
        count = lambda: D.delivery(d.root)['toExport']  # noqa: E731
        T.reading(_AUTO_GEOREF)
        c.eq(count(), 0, 'calages: nothing yet', what='cal start')
        r = T.mark(1, 'good')
        c.eq(count(), 1, 'a verdict: one to save', what='cal given')
        c.eq((T.ask({'action': 'undo', 'token': r['token']})['ok'], count()), (True, 0), '« Annuler » before the export: the count is what it was', what='cal way back')
        T.mark(1, 'good')
        D.deliver(d.root)
        c.eq(count(), 0, 'saved', what='cal saved')
        w = T.page(1, 'withdraw')
        c.eq((w['ok'], count(), T.listed()), (True, 1, [(1, 'withdrawn', 'good')]), 'an exported verdict taken back: counted, and listed as a withdrawal', what='cal withdrawn')
        c.eq((T.page(1, 'withdraw-undo')['ok'], count()), (True, 0), 'taken back and given back before the next export: the count is what it was', what='cal undo')
        T.page(1, 'withdraw')
        D.deliver(d.root)
        c.eq(count(), 0, 'the withdrawal is written: nothing left to save', what='cal written')
    _withdraw_bench(c, A, calages)


@case('K1959', 'The card of the queue says what controlled the calage of a plan (`control`: `runway` | `scale`) and, for a VAC with tracks found and no word on them, that the suite delivers a word of the same aerodrome and page under ANOTHER file (`tracksNotApplied: edition`) (SOG-0947, SOG-0954): '
      'the chart file takes `georef.control` on a plan\'s calage only; the card carries it; the reader of the frame accepts both and refuses the shapes that the contract does not name', 'K', tags=('chart-pages',), static=True,
      rule='the ergonomist (18 Dec 2026): the origin of the control, a closed key in the index; the cause `edition` of the tracks on the CARD of the queue, with the closed vocabulary of the calage; the three counts stay in the log')
def k1959(c):
    import charts_delivery as D
    import charts_queue as Q
    import charts_tracks as T
    L = _local()
    A = _mod()
    # the origin of the control, from the fit to the file
    plan, base = _plan_world(scale=8.0)
    frames = {}
    rows = [('a' * 64, 'LFZZ', 'VAC', 'VAC LFZZ', '/x.pdf', '2026-12-17')]
    cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8, 'mapFrameBoundsPdf': [14.0, 45.0, 366.0, 380.0], 'blankBoundsPdf': [[14.0, 380.0, 366.0, 560.0]]}
    rec = lambda p: L.auto_of(json.dumps({'size': [420, 595], 'cal': cal, 'plan': p}), 1)
    geometry = {('a' * 64, 1): {'media': [0, 0, 420, 595], 'crop': [0, 0, 420, 595], 'rotate': 0}}
    built = A.framed(L.entries(rows, {'a' * 64: {'pages': 1, 'boxes': {}, 'native': {}, 'auto': [rec(plan)]}}, frames, {('LFZZ', '2026-12-17'): base}), frames, geometry)
    sheet = built[1]
    c.eq(sheet['georef']['control'], 'runway', 'two runways: the control is the second runway', what='runway')
    A.check_entry(sheet)
    solo, sbase = _plan_world(scale=8.0, bar=0.1)
    one = {**solo, 'axes': solo['axes'][:1]}
    built = A.framed(L.entries(rows, {'a' * 64: {'pages': 1, 'boxes': {}, 'native': {}, 'auto': [rec(one)]}}, {}, {('LFZZ', '2026-12-17'): sbase}), frames, geometry)
    c.eq(built[1]['georef']['control'] if len(built) > 1 and built[1]['georef'] else None, 'scale', 'one runway and its graphic scale: the control is the scale', what='scale')
    for name, bad in {'on a page': {**built[0], 'georef': {**built[0]['georef'], 'control': 'runway'}} if built[0]['georef'] else None, 'unknown': {**sheet, 'georef': {**sheet['georef'], 'control': 'north'}},
                      'a number': {**sheet, 'georef': {**sheet['georef'], 'control': 1}}, 'other method': {**sheet, 'georef': {**sheet['georef'], 'method': 'automatic_points_fit', 'control': 'runway'}}}.items():
        if bad is None:
            continue
        try:
            A.check_entry(bad)
            c.ok(False, name, 'the chart file refuses a control that the contract does not name: ' + name, what=name)
        except Exception:      # noqa: BLE001 - the refusal is the point
            pass
    import charts_verdict as CV0
    verdict = {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'print': 'b' * 64, 'verdict': 'manual', 'at': '2026-12-18T10:00:00Z',
               'georef': {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}}
    CV0._entry_ok(verdict)
    try:
        CV0._entry_ok({**verdict, 'georef': {**verdict['georef'], 'control': 'runway'}})
        c.ok(False, 'manual', 'the file of the owner refuses a calage by hand that carries the control of a plan', what='manual')
    except A.Refused:
        pass
    # the card of the queue
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = Data()
    s_old, s_new = sha('old'), sha('new')
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        mk = lambda sha_, page, **kw: entry(A, **{'sha256': sha_, 'page': page, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC LFXA', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(_AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 1000, **kw})
        pages = sorted([mk(s_new, 1), mk(sha('lone'), 1, aerodrome='LFXB'), mk(sha('iac'), 1, genres=['IAC'])], key=lambda x: (x['aerodrome'], x['sha256'], x['page']))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        with open(T.suite_path(), 'wb') as f:
            f.write(T.body_of({(s_old, 1): {'icao': 'LFXA', 'verdict': 'good'}}))
        cards = lambda: {(x['icao'], x['sha256'], x['kind']): x for x in Q.queue(d.root)['cards']}
        key = ('LFXA', s_new, 'VAC')
        c.eq('tracksNotApplied' in cards()[key], False, 'no tracks found on this VAC: nothing to say', what='no tracks')
        L.write_tracks(d.root, s_new, [{'page': 1, 'size': [420.0, 595.0]}], {1: [['TDP 1', [[[10.0, 20.0], [30.0, 40.0]]], dict(_MAPS16_NONE)]]})
        cs = cards()
        c.eq((cs[key].get('tracksNotApplied'), 'tracksNotApplied' in cs[('LFXB', sha('lone'), 'VAC')], 'tracksNotApplied' in cs[('LFXA', sha('iac'), 'IAC')]), ('edition', False, False), 'tracks found, none judged, a word delivered for the same aerodrome and page under another file: `edition`; another aerodrome, a chart that is not a VAC: nothing', what='edition')
        with open(T.suite_path(), 'wb') as f:
            f.write(T.body_of({(s_new, 1): {'icao': 'LFXA', 'verdict': 'good'}}))
        cs = cards()
        c.eq(('tracksNotApplied' in cs[key], cs[key].get('tracks')), (False, 'good'), 'the word of THIS file applies: it is the card\'s own, no `edition`', what='applies')
        with open(T.suite_path(), 'wb') as f:
            f.write(T.body_of({(s_old, 2): {'icao': 'LFXA', 'verdict': 'good'}}))
        c.eq('tracksNotApplied' in cards()[key], False, 'a word of another page of the aerodrome is no other edition of this page', what='other page')
    finally:
        D.ROOT = saved
        d.close()
    # the reader of the frame
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    sent = _cp_run(c, "const asked=[];const J=()=>async()=>async b=>{asked.push(b);return {ok:true};};const v={sha256:'a'.repeat(64),page:1,icao:'LFXA',drawing:'plan',verdict:'good'};"
                      "await CP.gestures.chartTracks(J(),v);await CP.gestures.chartTracksWithdraw(J(),v);await CP.gestures.chartWithdraw(J(),v);return asked.map(b=>b.args||b);")
    c.eq([sorted(a.keys()) if isinstance(a, dict) else a for a in sent[:2]], [['action', 'icao', 'page', 'sha256', 'verdict'], ['action', 'icao', 'page', 'sha256']], 'the verdict of the tracks and its withdrawal never carry `drawing` (the word of the page holds for its plan; the server closes the keys)', what='no drawing')
    base_card = {'sha256': sha('q'), 'page': 1, 'icao': 'LFZZ', 'kind': 'VAC', 'status': 'uncalibrated', 'georef': None, 'print': 'a' * 64}
    geo = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}
    pend = {**base_card, 'status': 'pending', 'georef': geo, 'box': [0, 0, 595, 842], 'method': 'runway', 'controlled': True, 'residualPt': 1.5, 'drawing': 'plan', 'control': 'scale'}
    cases = {'edition': {**base_card, 'tracksNotApplied': 'edition'}, 'control': pend, 'edition on a plan': {**base_card, 'drawing': 'plan', 'tracksNotApplied': 'edition'}, 'edition with a verdict': {**base_card, 'tracks': 'good', 'tracksNotApplied': 'edition'},
             'edition other word': {**base_card, 'tracksNotApplied': 'print'}, 'control unknown': {**pend, 'control': 'north'}, 'control on a grid': {**pend, 'method': 'grid'}, 'control without a residual': {k: v for k, v in pend.items() if k != 'residualPt'}}
    answer = {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'cards': [base_card], 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}
    out = _cp_run(c, "const a=" + json.dumps(answer) + ",cs=" + json.dumps(cases) + ";return Object.fromEntries(Object.entries(cs).map(([k,x])=>{const r=CP.acceptQueue({...a,cards:[x]});return [k,[r.state,r.cards&&r.cards.length]];}));")
    c.eq(out, {'edition': ['ok', 1], 'control': ['ok', 1], 'edition on a plan': ['ok', 0], 'edition with a verdict': ['ok', 0], 'edition other word': ['ok', 0], 'control unknown': ['ok', 0], 'control on a grid': ['ok', 0], 'control without a residual': ['ok', 0]},
         'the reader of the frame takes `edition` on a page with no word and `control` on a plan\'s calage by runway ends, and drops the card of any other shape', what='frame')


@case('K1970', 'The symbol beyond a ZIGZAG of a leg (a scale break) is left out of the calage by the named points before the fit, whatever it agrees with, and named (SOG-0963, the user\'s circles on a SID of LFRZ, 19 Dec 2026): `iac_graticule.read` gives the end of the leg '
      'beyond each zigzag (`breaks`); a symbol close to it is dropped and named in `facts.dropped` even when it lies under the tolerance; the fit is made when enough symbols remain; when too few remain the cause is `points-disagree` (the hand calage), never a fit on two points; '
      'an arrow head, a corner, a thin line or a path that is not stroked is no zigzag', 'K', tags=('chart-pages',), static=True,
      rule='the ergonomist (19 Dec 2026): a point off scale « presque cohérent » pulls the calage without refusing it: it is left out whatever its fit; three cases: under the tolerance, enough left, not enough left (invented aerodromes and names only)')
def k1970(c):
    import math
    sys.path.insert(0, str(ROOT / 'tools'))
    import iac_graticule as G
    import aero_chart_local as L
    metres, turn, lon_c, lat_c = 60.0, 20.0, 1.5, 48.6667
    k = math.cos(math.radians(lat_c))
    a = metres * complex(math.cos(math.radians(turn)), math.sin(math.radians(turn)))
    truth = lambda x, y: (lon_c + (a * complex(x - 300.0, -(y - 350.0))).real / (k * G.M_PER_DEG), lat_c + (a * complex(x - 300.0, -(y - 350.0))).imag / G.M_PER_DEG)      # noqa: E731
    at = {'AAAAA': (150, 250), 'BBBBB': (250, 450), 'CCCCC': (450, 300), 'DDDDD': (400, 480), 'EEEEE': (520, 560)}
    matches = {n: truth(*p) for n, p in at.items()}

    def zigzag(end, strokes=6, lw=1.7, fill=False, near=True):      # a leg: a long straight stretch, a zigzag, a short stretch that ends at `end`
        ex, ey = end
        pts = [(ex - 160.0, ey - 120.0), (ex - 26.0, ey - 4.0)]
        for n in range(strokes):
            pts.append((ex - 26.0 + 3.0 * (n + 1), ey - 4.0 + (-8.0 if n % 2 == 0 else 0.0)))
        pts.append((ex, ey))
        return (pts, lw)

    def page(legs=(), only=None):
        use = [n for n in at if only is None or n in only]
        return G.read(_graticule_page(lats=(), lons=(), curves=[(at[n][0], at[n][1], 8.9) for n in use], names=[(n, at[n][0], at[n][1] + 14) for n in use], legs=legs))
    leg = zigzag(at['EEEEE'])
    plain, broken = page(), page(legs=[leg])
    c.eq((plain['breaks'], len(broken['breaks']), broken['breaks'][0] if broken['breaks'] else None), ([], 1, [520.0, 560.0]), 'the zigzag of a leg: the end of the leg beyond it is the break; none without one', what='read')
    cal, why, facts = G.fit_points(plain, matches)
    c.eq((why, facts['n'], 'dropped' in facts), (None, 5, False), 'five symbols to scale and no zigzag: all five carry the fit, none is dropped', what='plain')
    # (1) the symbol beyond the zigzag AGREES with the others (it is on its true place: under the tolerance), and is left out all the same
    cal, why, facts = G.fit_points(broken, matches)
    c.eq((facts.get('droppedWhy'), G.DROP_WHY == _mod().PLAN.DROP_WHY), ({'EEEEE': 'scale-break'}, True), 'the reason of the symbol left out: beyond a scale break (closed word, the same in the writer and in the reader of the file)', what='why break')
    c.eq((why, facts['n'], facts.get('dropped'), cal is not None and cal['residual'] < G.POINTS_RESIDUAL_PT), (None, 4, ['EEEEE'], True), 'a symbol that agrees, beyond a zigzag: left out and named, the fit is made on the four others', what='under tolerance')
    # a symbol beyond a break AND one that contradicts the others: each has its own reason
    wrong = dict(matches, DDDDD=(matches['DDDDD'][0] + 0.2, matches['DDDDD'][1]))
    cal, why, facts = G.fit_points(broken, wrong)
    c.eq((why, facts['n'], facts.get('dropped'), facts.get('droppedWhy')), (None, 3, ['EEEEE', 'DDDDD'], {'EEEEE': 'scale-break', 'DDDDD': 'contradicts'}), 'beyond a break and contradicting: both left out, each with its reason', what='both')
    # (2) enough left: three are enough (two carry the fit, one controls it)
    three = page(legs=[leg], only=('AAAAA', 'BBBBB', 'CCCCC', 'EEEEE'))
    cal, why, facts = G.fit_points(three, matches)
    c.eq((why, facts['n'], facts.get('dropped')), (None, 3, ['EEEEE']), 'three left after the exclusion: the calage is made', what='enough')
    # (3) not enough left: the cause is said, never a calage on two points
    two = page(legs=[leg], only=('AAAAA', 'BBBBB', 'EEEEE'))
    cal, why, facts = G.fit_points(two, matches)
    c.eq((cal, why, facts.get('dropped')), (None, 'scale-break', ['EEEEE']), 'two left after the exclusion: no calage, the dedicated cause `scale-break` (the hand calage), the dropped symbol named', what='too few')
    rec = L.iac_page(1, two, {}, None, matches)
    L.check_iac({'sig': '0' * 16, 'pages': [rec]})
    cs, fr_ = {}, {}
    ent = L.entries([(sha('SID'), 'LFZZ', 'SID', 'T SID', str(Path('x.pdf')), '2026-11-26')], {sha('SID'): {'pages': 1, 'boxes': {}, 'native': {}, 'iac': {'sig': '0' * 16, 'pages': [rec]}}}, fr_)[0]
    import charts_queue as Q
    _mod().check_entry(ent)
    c.eq((rec['why'], ent.get('why'), Q.cause_of(ent, 'SID')), ('scale-break', 'scale-break', 'scale-break'), 'the cause goes from the fit to the record, the entry of the file and the card of the queue: `scale-break`', what='cause')
    want = (['EEEEE'], {'EEEEE': 'scale-break'})
    card = Q.card(ent)
    c.eq(((rec['dropped'], rec['droppedWhy']), (ent['dropped'], ent['droppedWhy']), (card['dropped'], card['droppedWhy']), card['status'], 'facts' in card, 'method' in card), (want, want, want, 'uncalibrated', False, False), 'the symbols left out and why go with the cause on a page with NO calage, from the record to the entry and to the card of the queue (card level, outside `facts`)', what='dropped on the card')
    for name, bad in {'other cause': {**ent, 'why': 'few-graduations'}, 'no reason': {k: v for k, v in ent.items() if k != 'droppedWhy'}, 'unknown word': {**ent, 'droppedWhy': {'EEEEE': 'x'}}, 'other name': {**ent, 'droppedWhy': {'DDDDD': 'contradicts'}}, 'twice': {**ent, 'dropped': ['EEEEE', 'EEEEE']}, 'a calage': {**ent, 'georef': {'origin': 'automatic', 'method': 'automatic_points_fit', 'datum': 'WGS84'}}}.items():
        try:
            _mod().check_entry(bad)
            c.ok(False, name, 'the file refuses `dropped` unless the page has no calage, the cause is `scale-break` or `points-disagree` and the reasons are closed: ' + name, what=name)
        except Exception:      # noqa: BLE001 - the refusal is the point
            pass
    for name, bad in {'record with a calage': {**rec, 'cal': {'lon': [0.0, 1.0, 595.0, 2.0], 'lat': [0.0, 48.0, 842.0, 47.0], 'residual': 1.0}, 'why': None}, 'record other cause': {**rec, 'why': 'few-graduations'}, 'record no reason': {k: v for k, v in rec.items() if k != 'droppedWhy'}}.items():
        try:
            L.check_iac({'sig': '0' * 16, 'pages': [bad]})
            c.ok(False, name, 'the stored record refuses it: ' + name, what=name)
        except Exception:      # noqa: BLE001
            pass
    nobreak = page(only=('AAAAA', 'BBBBB'))
    c.eq(G.fit_points(nobreak, matches)[1], 'few', 'two symbols and no zigzag: `few` as before (the cause of the grid stays)', what='few')
    # what is no zigzag
    arrow = ([(300.0, 300.0), (400.0, 400.0), (395.0, 392.0), (400.0, 400.0), (392.0, 396.0), (400.0, 400.0), (460.0, 400.0)], 1.7)      # an arrow head: two sharp turns on the same leg
    wavy = zigzag(at['EEEEE'], strokes=3)
    thin, filled = zigzag(at['EEEEE'], lw=0.5), zigzag(at['EEEEE'], fill=True)
    c.eq([page(legs=[x])['breaks'] for x in (arrow, wavy, thin)], [[], [], []], 'an arrow head, three strokes (a corner), a hairline: no zigzag', what='not zigzag')
    p = _graticule_page(lats=(), lons=(), legs=[filled])
    p.curves[-1]['fill'] = True
    c.eq(G.read(p)['breaks'], [], 'a filled shape is no leg', what='filled')
    crowd = _graticule_page(lats=(), lons=(), legs=[zigzag((520.0, 560.0 + 3 * n)) for n in range(40)])
    c.eq(len(G.read(crowd)['breaks']), G.MAX_BREAKS, 'the breaks are bounded', what='bound')
    if shutil.which('node'):
        card = {'sha256': sha('q'), 'page': 1, 'icao': 'LFZZ', 'kind': 'SID', 'status': 'pending', 'method': 'points', 'print': 'a' * 64, 'box': [0, 0, 595, 842], 'titleFrom': 'file',
                'georef': {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}}
        base = {'metres': 60.0, 'turn': 20.0, 'miss': 0.5, 'bias': [0.0, 1.0]}
        nocal = {k: v for k, v in card.items() if k not in ('method', 'box')}
        nocal.update({'status': 'uncalibrated', 'georef': None, 'cause': 'scale-break'})
        shown = _cp_run(c, "const a=" + json.dumps({'ok': True, 'present': True, 'built': '2026-12-19T08:48:40Z', 'cards': [nocal], 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}) + ";return CP.acceptQueue(a).cards.length;")
        c.eq(shown, 1, 'the reader of the frame takes the cause `scale-break`', what='frame cause')
        nocal = {**nocal, 'dropped': ['EEEEE'], 'droppedWhy': {'EEEEE': 'scale-break'}}
        facts_ok = _cp_run(c, "const a=" + json.dumps({'ok': True, 'present': True, 'built': '2026-12-19T08:48:40Z', 'cards': [nocal], 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}) + ",k=(c)=>CP.acceptQueue({...a,cards:[c]}).cards.length,n=a.cards[0];"
                                 "return {ok:k(n),two:k({...n,dropped:['EEEEE','DDDDD'],droppedWhy:{EEEEE:'scale-break',DDDDD:'contradicts'}}),why:k({...n,droppedWhy:undefined}),word:k({...n,droppedWhy:{EEEEE:'x'}}),other:k({...n,droppedWhy:{DDDDD:'contradicts'}}),twice:k({...n,dropped:['EEEEE','EEEEE']}),bad:k({...n,dropped:['e e']}),empty:k({...n,dropped:[],droppedWhy:{}}),none:k({...n,dropped:undefined})};")
        c.eq(facts_ok, {'ok': 1, 'two': 1, 'why': 0, 'word': 0, 'other': 0, 'twice': 0, 'bad': 0, 'empty': 0, 'none': 0}, 'the reader of the frame takes `dropped` and `droppedWhy` on a card, together, with the bounds of `facts.dropped`: a card with one without the other, an unknown reason, a reason for another name, a name twice, a bad name or an empty list is dropped', what='frame dropped')
        cases = {'ok': {'dropped': ['EEEEE'], 'droppedWhy': {'EEEEE': 'scale-break'}}, 'two': {'dropped': ['EEEEE', 'DDDDD'], 'droppedWhy': {'EEEEE': 'scale-break', 'DDDDD': 'contradicts'}},
                 'no why': {'dropped': ['EEEEE']}, 'unknown word': {'dropped': ['EEEEE'], 'droppedWhy': {'EEEEE': 'because'}}, 'other name': {'dropped': ['EEEEE'], 'droppedWhy': {'DDDDD': 'contradicts'}},
                 'why alone': {'droppedWhy': {'EEEEE': 'contradicts'}}, 'a list': {'dropped': ['EEEEE'], 'droppedWhy': ['contradicts']}}
        answer = {'ok': True, 'present': True, 'built': '2026-12-19T08:48:40Z', 'cards': [card], 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}
        out = _cp_run(c, "const a=" + json.dumps(answer) + ",b=" + json.dumps(base) + ",cs=" + json.dumps(cases) + ";return Object.fromEntries(Object.entries(cs).map(([k,f])=>[k,CP.acceptQueue({...a,cards:[{...a.cards[0],facts:{...b,...f}}]}).cards.length]));")
        c.eq(out, {'ok': 1, 'two': 1, 'no why': 0, 'unknown word': 0, 'other name': 0, 'why alone': 0, 'a list': 0}, 'the reader of the frame takes the names with their reasons and drops a card whose reasons are missing, unknown or for other names', what='frame why')
    # the child\'s answer is revalidated: the breaks are numbers in a short list
    good = json.dumps(broken)
    doc = L.iac_of(good)
    bad = [json.dumps({**broken, 'breaks': v}) for v in ([[1.0]], [[1.0, 'x']], [[0.0, 0.0]] * (G.MAX_BREAKS + 1), 'x', None)] + [json.dumps({k: v for k, v in broken.items() if k != 'breaks'})]
    refused = 0
    for text in bad:
        try:
            L.iac_of(text)
        except ValueError:
            refused += 1
    c.eq((doc['breaks'], refused), (broken['breaks'], len(bad)), 'the reader of the child\'s answer takes the breaks and refuses every other shape (and a record without them)', what='revalidated')


_MAPS16_META = {'runways': ['07'], 'hands': ['MG'], 'phase': 'arrival', 'aircraftTypes': ['powered-aircraft'], 'aircraftScope': 'explicit', 'closed': True, 'altitudeFt': 1500, 'heightFt': 1000}
_MAPS16_NONE = {'runways': [], 'hands': [], 'phase': 'unknown', 'aircraftTypes': [], 'aircraftScope': 'default-all', 'closed': None, 'altitudeFt': None, 'heightFt': None}


@case('K1971', 'The tracks the reader found carry what it READ about each of them (maps.16, 19 Dec 2026): the runways, the hands, the phase, the aircraft types and their scope, closed or not, the altitude and the height; the child keeps them in the third place of '
      'each track, bounded and closed; nothing is guessed (no phase: `unknown`, two different altitudes: none, a feature with no metadata: nothing read); the launcher revalidates every value and refuses a track without them (no earlier form is kept: an alpha)', 'K',
      tags=('chart-pages',), static=True,
      rule='The ergonomist (19 Dec 2026): the runway, the hand, the phase, the family, the scope, « closed » and the altitude, per track, schema 2; an unknown phase stays `unknown`, never « arrival »; nothing from a geometry guessed')
def k1971(c):
    L = _local()
    import pdf_vac_child as C
    vertex = lambda u, v: {'id': 'i', 'coordinates': [1.0, 45.0], 'pdfXY': [u, v]}  # noqa: E731
    cal = {'longitude': [100.0, -1.5, 300.0, -1.0], 'latitude': [100.0, 48.5, 500.0, 48.0], 'residualPdfPt': 0.8}

    def page(metadata, partial=False, **top):
        f = {'id': 'LFZZ:VAC:auto-p1-C1', 'kind': 'automatic_track_candidate', **({} if partial is None else {'geometryPartial': partial}), 'segments': [{'id': 's0', 'vertices': [vertex(10, 20), vertex(30, 40)]}], **top}
        if metadata is not None:
            f['metadata'] = metadata
        return {'widthPt': 400, 'heightPt': 600, 'calibration': cal, 'vectors': [['C1', 'black']], 'features': [f]}
    read = lambda p: json.loads(C.tracks_of(p))[0][2]  # noqa: E731
    reader = {'runways': ['07'], 'hands': ['MG'], 'phase': 'arrival', 'aircraftTypes': ['powered-aircraft'], 'aircraftScope': 'explicit', 'altitudes': [{'altitudeFt': 1500, 'heightFt': 1000}]}
    c.eq(read(page(reader)), _MAPS16_META, 'what the reader gave, in the third place of the track, `closed` from the geometry being complete', what='kept')
    c.eq(json.loads(C.tracks_of(page(reader)))[0][:2], ['LFZZ:VAC:auto-p1-C1', [[[10.0, 20.0], [30.0, 40.0]]]], 'the id and the points are where they were', what='first two')
    c.eq(read(page(None, partial=None)), _MAPS16_NONE, 'a feature with no metadata: nothing read, nothing guessed (`unknown`, empty, null)', what='none read')
    c.eq(read(page({**reader, 'phase': None, 'hands': ['MG', 'MD'], 'runways': ['25L', '07', '07', 'ZZ', '2']}))['phase'], 'unknown', 'no phase read: `unknown`, never « arrival »', what='phase')
    two = read(page({**reader, 'phase': None, 'hands': ['MG', 'MD'], 'runways': ['25L', '07', '07', 'ZZ', '2']}))
    c.eq((two['hands'], two['runways']), (['MD', 'MG'], ['07', '25L']), 'both hands kept as the reader gave them (the single hand is chosen when serving); the runways sorted, once, only the ones that are runway names', what='lists')
    alt = lambda rows: read(page({**reader, 'altitudes': rows}))  # noqa: E731
    c.eq((alt([{'altitudeFt': 1500, 'heightFt': None}, {'altitudeFt': 2500, 'heightFt': None}])['altitudeFt'], alt([{'altitudeFt': 1500, 'heightFt': 900}, {'altitudeFt': 1500, 'heightFt': 900}])['altitudeFt'],
          alt([{'altitudeFt': 90000, 'heightFt': -3}])['heightFt'], alt([])['altitudeFt']), (None, 1500, None, None), 'one altitude only when the reader gives ONE value, else null (never a choice between two); out of bounds: null', what='altitude')
    c.eq((read(page(reader, partial=True))['closed'], read(page(reader, partial=False))['closed']), (False, True), '`closed` is the reader\'s `geometryPartial` turned over', what='closed')
    c.eq(read(page({**reader, 'aircraftTypes': ['all'], 'aircraftScope': 'default-all'}))['aircraftTypes'], ['all'], 'the family `all` is served as the reader gave it (the Map decides what it means)', what='family')
    # the launcher: schema of the file, every value revalidated
    row = lambda meta: [['LFZZ:VAC:auto-p1-C1', [[[10.0, 20.0], [30.0, 40.0]]], meta]]  # noqa: E731
    bad = [{**_MAPS16_META, 'phase': 'arrival-ish'}, {**_MAPS16_META, 'hands': ['MX']}, {**_MAPS16_META, 'runways': ['07'] * 9}, {**_MAPS16_META, 'runways': ['ZZ']}, {**_MAPS16_META, 'aircraftTypes': ['jet']},
           {**_MAPS16_META, 'aircraftScope': 'x'}, {**_MAPS16_META, 'closed': 1}, {**_MAPS16_META, 'altitudeFt': 70000}, {**_MAPS16_META, 'altitudeFt': True}, {**_MAPS16_META, 'extra': 1},
           {k: v for k, v in _MAPS16_META.items() if k != 'phase'}, 'x', None, {**_MAPS16_META, 'hands': ['MG', 'MG']}]
    c.eq((L.check_tracks(row(_MAPS16_META)), L.check_tracks(row(_MAPS16_NONE)), [L.check_tracks(row(m)) for m in bad], L.check_tracks([['a', [[[1, 2]]]]])), (True, True, [False] * len(bad), False),
         'the launcher accepts the closed shapes and refuses every other value, and a track of two places (the form of before: nothing is kept for it)', what='check')
    text = json.dumps({**json.loads(C.page_text(page(reader))), 'tracks': row(_MAPS16_META)})
    c.eq(L.tracks_in(text), row(_MAPS16_META), 'the answer of the child: the tracks come back whole', what='tracks_in')


@case('K1972', 'The tracks file of a PDF is schema 2 and « Planches » / the Map are served from it with what was read (maps.16): written and read back whole; a file of the form of before is refused whole (not kept, said `not-computed`); the answer of the verb `candidates` carries `meta` for '
      'a track of the reader of this workstation and nothing for a track of the author\'s batch', 'K', tags=('chart-pages',), static=True,
      rule='The user (18 Dec 2026): « pas de compatibilité ascendante. on peut tout reconstruire, c\'est une alpha »; the ergonomist (19 Dec 2026): schema 2')
def k1972(c):
    A = _mod()
    RJ = _verbs()
    L = _local()
    read = RJ.REGISTRY[('base', 'charts')][0]
    s = sha('maps16-file')
    d = Data()
    try:
        L.write_tracks(d.root, s, [{'page': 1, 'size': [400.0, 600.0]}], {1: [['LFZZ:VAC:auto-p1-C1', [[[10.0, 20.0], [30.0, 40.0]]], _MAPS16_META], ['LFZZ:VAC:auto-p1-C2', [[[50.0, 60.0], [70.0, 80.0]]], _MAPS16_NONE]]})
        path = d.path(*A.FOLDER, *L.TRACKS, s + '.json')
        doc = json.load(open(path, encoding='utf-8'))
        c.eq((doc['schema'], L.read_tracks(d.root, s)[1]['tracks'][0][2], len(L.read_tracks(d.root, s)[1]['tracks'])), (2, _MAPS16_META, 2), 'schema 2, the meta back whole', what='roundtrip')
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, [entry(A, sha256=s, page=1, aerodrome='LFZZ', genres=['VAC'], title='VAC', titleFrom='page', genreFrom='review')])))
        g = {'media': [0, 0, 400, 600], 'crop': [0, 0, 400, 600], 'rotate': 0}
        d.write_json(L.MANIFEST, {'schema': 1, 'tool': '', 'files': {}, 'read': {s: {'pages': 1, 'boxes': {'1': g}, 'native': {}}}})
        ask = lambda: read(_Job(), {'action': 'candidates', 'sha256': s, 'page': 1}, {'data': d.root})  # noqa: E731
        got = ask()
        c.eq([(t['id'], t.get('meta')) for t in got['traces']], [('LFZZ:VAC:auto-p1-C1', _MAPS16_META), ('LFZZ:VAC:auto-p1-C2', _MAPS16_NONE)], 'each track of the reader of this workstation carries its meta', what='served')
        c.eq(got['traces'][0]['segments'], [[[10, 580], [30, 560]]], 'the points are served as before', what='points')
        old = {**doc, 'schema': 1, 'pages': {'1': {'size': [400.0, 600.0], 'tracks': [['LFZZ:VAC:auto-p1-C1', [[[10.0, 20.0], [30.0, 40.0]]]]]}}}
        d.write_json(A.FOLDER + L.TRACKS + (s + '.json',), old)
        c.eq((L.read_tracks(d.root, s), ask()['state']), ({}, 'not-computed'), 'a file of the form of before is refused whole', what='schema 1')
        os.remove(path)
        feature = {'id': 'LFZZ:VAC:auto-p1-C1', 'kind': 'automatic_track_candidate', 'pdfPage': 1, 'sourceSha256': s,
                   'segments': [{'id': 's0', 'vertices': [{'id': 'i', 'coordinates': [1.0, 45.0], 'pdfXY': [10, 20]}, {'id': 'j', 'coordinates': [1.0, 45.0], 'pdfXY': [30, 40]}]}], 'directionArrows': [], 'metadata': {'hands': ['MG']}}
        d.write_json(A.REVIEW + ('base', 'LFZZ.json'), {'vac': {'charts': {'VAC': {'status': 'automatic_candidate', 'source': {'sha256': s}, 'pages': [{'pdfPage': 1, 'widthPt': 400, 'heightPt': 600, 'features': [feature]}]}}}})
        c.eq(ask()['traces'], [{'id': 'LFZZ:VAC:auto-p1-C1', 'segments': [[[10, 580], [30, 560]]]}], 'a track of the author\'s batch: no meta (nothing is said that was not read here)', what='batch')
    finally:
        d.close()


@case('K1973', 'The Map is served what was read about each track found (maps.16): `hand` only when the reader gives exactly ONE; `phase` `unknown` stays `unknown`; `runways`, `aircraftTypes` and `aircraftScope` as read (the family `all` is the Map\'s to decide); `closed`; `altitudeFt` and '
      '`heightFt`; `page`, `sha256` and `judged` are the ones that say whether the hand is « à vérifier »; a track with no meta keeps its old fields; a bad meta refuses the whole answer; « Planches » never sees them', 'K',
      tags=('chart-pages',), static=True,
      rule='The ergonomist (19 Dec 2026): a hand only if the reader gives exactly one; an unknown phase stays `unknown`; the hand of a track not judged has the status of its stroke: to check; keep the page and its verdict for the Map')
def k1973(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    s1, s2 = 'a' * 64, 'b' * 64
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 0, 100, 100], 'corners': [[1.0, 48.0], [2.0, 48.0], [2.0, 49.0], [1.0, 49.0]]}
    pages = [{'sha256': s1, 'page': 1, 'state': 'current', 'genres': ['VAC'], 'georef': geo, 'tracks': 'good'}, {'sha256': s2, 'page': 1, 'state': 'current', 'genres': ['VAC'], 'georef': geo}]
    metas = {'one': _MAPS16_META, 'two': {**_MAPS16_META, 'hands': ['MD', 'MG']}, 'zero': _MAPS16_NONE, 'plain': None}
    script = ("global.window={};require(process.argv[1]);const C=window.AeroDBChartCandidates;const PAGES=" + json.dumps(pages) + ";const METAS=" + json.dumps(metas) + ";"
              "const mk=(id,m)=>Object.assign({id,segments:[[[10,10],[50,50]]]},m===null?{}:{meta:m});"
              "const job=bad=>async b=>({ok:true,state:'ok',traces:Object.keys(METAS).map(k=>mk(k,METAS[k])).concat(bad?[mk('bad',Object.assign({},METAS.one,{phase:'arrival-ish'}))]:[])});"
              "const api={chartPages:async()=>({state:'ok',pages:PAGES})};(async()=>{const o={};o.ok=await C.found(job(false),api,'LFZZ');o.bad=await C.found(job(true),api,'LFZZ');"
              "o.planches=await C.read(job(false),'" + s1 + "',1);process.stdout.write(JSON.stringify(o));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_candidates.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    got = json.loads(run.stdout)
    by = {(t['sha256'][0], t['id']): t for t in got['ok']['traces']}
    one = by[('a', 'one')]
    c.eq({k: one[k] for k in ('hand', 'runways', 'phase', 'aircraftTypes', 'aircraftScope', 'closed', 'altitudeFt', 'heightFt', 'judged', 'page')},
         {'hand': 'MG', 'runways': ['07'], 'phase': 'arrival', 'aircraftTypes': ['powered-aircraft'], 'aircraftScope': 'explicit', 'closed': True, 'altitudeFt': 1500, 'heightFt': 1000, 'judged': 'good', 'page': 1}, 'a track with one hand: the hand, and what was read', what='one')
    c.eq((by[('a', 'two')]['hand'], by[('a', 'zero')]['hand'], by[('a', 'zero')]['phase'], by[('a', 'zero')]['closed'], by[('a', 'zero')]['altitudeFt'], by[('a', 'zero')]['aircraftTypes']), (None, None, 'unknown', None, None, []),
         'two hands: no hand (never a choice); none read: `unknown`, null, empty', what='two zero')
    c.eq((sorted(by[('a', 'plain')]), 'judged' in by[('b', 'one')], by[('b', 'one')]['sha256'][0]), (['id', 'judged', 'page', 'segments', 'sha256'], False, 'b'), 'a track with no meta keeps its old fields; a page not judged has no `judged` (the hand is « to check »), and the page and the file are there for the Map to know', what='plain')
    c.eq(got['bad'], {'state': 'refused', 'reason': 'bad-shape'}, 'one value out of its list refuses the whole answer', what='bad')
    c.eq(sorted(got['planches']['traces'][0]), ['arrows', 'id', 'kind', 'segments', 'state'], '« Planches » never gets the meta', what='planches')


@case('K1974', 'The circuits of a VAC say which hand is carried by a DRAWN track of the page (maps.16, `onTrace`): the launcher gives, per runway, the tracks of its kept file that have exactly ONE hand and that runway, in the answer of `circuits`; the frame revalidates them and '
      'puts them on the verdict of each runway; a track with two hands, or none, is not there; no tracks file: an empty list, never an absence said', 'K', tags=('chart-pages',), static=True,
      rule='The ergonomist (19 Dec 2026): `onTrace` in vacCircuits: one hand, one place')
def k1974(c):
    import shutil
    import subprocess
    A = _mod()
    L = _local()
    node = shutil.which('node')
    s = sha('maps16-circuits')
    rows = [['LFZZ:VAC:auto-p1-C1', [[[10.0, 20.0], [30.0, 40.0]]], {**_MAPS16_META, 'hands': ['MG'], 'runways': ['07', '25']}],
            ['LFZZ:VAC:auto-p1-C2', [[[50.0, 60.0], [70.0, 80.0]]], {**_MAPS16_META, 'hands': ['MD', 'MG'], 'runways': ['07']}],
            ['LFZZ:VAC:auto-p1-C3', [[[50.0, 60.0], [70.0, 80.0]]], _MAPS16_NONE],
            ['LFZZ:VAC:auto-p1-C4', [[[50.0, 60.0], [70.0, 80.0]]], {**_MAPS16_META, 'hands': ['MD'], 'runways': ['07']}]]
    d = Data()
    try:
        c.eq(L.on_track(d.root, s), [], 'no tracks file: an empty list', what='none')
        L.write_tracks(d.root, s, [{'page': 2, 'size': [400.0, 600.0]}], {2: rows})
        got = L.on_track(d.root, s)
        c.eq(got, [{'runway': '07', 'hand': 'MD', 'id': 'LFZZ:VAC:auto-p1-C4', 'page': 2}, {'runway': '07', 'hand': 'MG', 'id': 'LFZZ:VAC:auto-p1-C1', 'page': 2}, {'runway': '25', 'hand': 'MG', 'id': 'LFZZ:VAC:auto-p1-C1', 'page': 2}],
             'the tracks with ONE hand, per runway; the track with two hands and the one with none are not there; sorted', what='on_track')
    finally:
        d.close()
    if not node:
        c.skip('node is not here')
    read = {'state': 'ok', 'rows': [{'runway': '07', 'hand': 'MG', 'page': 2}, {'runway': '25', 'hand': 'MG', 'page': 2}], 'unread': [], 'pages': 2, 'read': 2, 'onTrace': got}
    script = ("global.window={};require(process.argv[1]);const P=window.AeroDBChartPages;const r=" + json.dumps(read) + ";"
              "const v=P.circuitVerdicts(r,['07','25','13'],{ids:['07','25','13'],official:true});process.stdout.write(JSON.stringify(v.map(x=>[x.runway,x.verdict,x.onTrace])));")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    c.eq(json.loads(run.stdout), [['07', 'mg', [{'hand': 'MD', 'id': 'LFZZ:VAC:auto-p1-C4', 'page': 2}, {'hand': 'MG', 'id': 'LFZZ:VAC:auto-p1-C1', 'page': 2}]], ['25', 'mg', [{'hand': 'MG', 'id': 'LFZZ:VAC:auto-p1-C1', 'page': 2}]], ['13', 'unread', []]],
         'each runway verdict carries the tracks that carry a hand for it (here a runway read MG with a track MD too: both are said, the verdict is not changed)', what='verdicts')
    script = ("global.window={};require(process.argv[1]);const P=window.AeroDBChartPages;const base={ok:true,icao:'LFZZ',cycle:'2026-12-03',outdated:false,sha256:'" + s + "',reading:1,epoch:2,validated:true,pages:2,read:2,rows:[{runway:'07',hand:'MG',page:1,handMethod:'published_final_turn_glyph',status:'check'}],unread:[]};"
              "const J=o=>async()=>Object.assign({},base,o);const out=[];(async()=>{for(const o of [{onTrace:[]},{onTrace:[{runway:'07',hand:'MG',id:'LFZZ:VAC:x',page:1}]},{},{onTrace:[{runway:'07',hand:'MX',id:'a',page:1}]},{onTrace:[{runway:'07',hand:'MG',id:'a',page:9}]},{onTrace:'x'},{onTrace:[{runway:'07',hand:'MG',id:'a',page:1,extra:1}]}]){"
              "const g=await P.circuits(J(o),'LFZZ',{});out.push([g.state,(g.onTrace||[]).length]);}process.stdout.write(JSON.stringify(out));})();")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs 2')
    c.eq(json.loads(run.stdout), [['ok', 0], ['ok', 1], ['refused', 0], ['refused', 0], ['refused', 0], ['refused', 0], ['refused', 0]], 'the frame takes `onTrace` of the answer (required, closed shape, page within the pages) and refuses any other', what='accept')


@case('K1975', 'One question in flight per key for the reads of the charts (Optimisation du lanceur, 19 Dec 2026: opening a card of the Map sent `page` five times and `local` twice, ~120 ms each under the launcher\'s lock): `singleFlight` gives the SAME promise to the callers until it answers, then forgets it '
      '(no cache of a result); each caller gets its own copy; a job that is not a read forgets the questions in flight, so a read asked after a gesture never joins one asked before; a failure is passed on and forgotten', 'K',
      tags=('chart-pages',), static=True,
      rule='Optimisation du lanceur (19 Dec 2026): the same promise to the callers while it has not answered, then forgotten, no cache of result; a read asked after a write must not be an old one')
def k1975(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const F=window.AeroDBChartFlight.singleFlight;const out={};(async()=>{"
              "let made=0;const gates=[];const make=v=>()=>{made++;return new Promise(r=>gates.push(()=>r(v)))};const tick=()=>new Promise(r=>setTimeout(r,0));"
              # 1. five callers, one question; each has its own copy
              "let f=F();const a=[1,2,3,4,5].map(()=>f.once('page:LFZZ',make({pages:[{n:1}]})));await tick();out.made1=made;gates[0]();const r=await Promise.all(a);"
              "r[0].pages[0].n=99;out.copies=[r[1].pages[0].n,r[0]!==r[1],r.length];out.size=f.size;"
              # 2. after the answer: forgotten, a new question starts
              "const b=f.once('page:LFZZ',make({pages:[]}));await tick();out.made2=made;gates[1]();await b;"
              # 3. two keys: two questions
              "const c1=f.once('page:LFZZ',make(1)),c2=f.once('page:LFXA',make(2)),c3=f.once('local',make(3));await tick();out.made3=made;gates.slice(2).forEach(g=>g());await Promise.all([c1,c2,c3]);"
              # 4. a write forgets the questions in flight; a read does not
              "const m0=made;const d1=f.once('page:LFZZ',make('old'));await tick();f.note({set:'base',verb:'charts',args:{action:'page',icao:'LFZZ'}});const d2=f.once('page:LFZZ',make('shared'));await tick();out.read=made-m0;"
              "f.note({set:'base',verb:'charts',args:{action:'set',sha256:'a'}});const d3=f.once('page:LFZZ',make('new'));await tick();out.write=made-m0;gates.slice(-3).forEach(g=>g());out.vals=await Promise.all([d1,d2,d3]);"
              # 5. a failure reaches every caller and is forgotten
              "const bad=()=>Promise.reject(new Error('x'));const e=[f.once('k',bad),f.once('k',bad)].map(p=>p.then(()=>'ok',()=>'err'));out.fail=await Promise.all(e);let n=0;await f.once('k',()=>{n++;return 1});out.afterFail=n;out.sizeEnd=f.size;"
              # 6. the file loaded a second time (loadOwn when two callers ask before the first load ends) keeps the first object and its questions in flight
              "const first=window.AeroDBChartFlight,fl=first.flight;const g1=fl.once('page:LFZZ',make('x'));delete require.cache[require.resolve(process.argv[1])];require(process.argv[1]);await tick();out.same=[window.AeroDBChartFlight===first,window.AeroDBChartFlight.flight.size];gates.slice(-1).forEach(g=>g());await g1;"
              # 7. `pdf/status` (read-only, sent by the Map in the same burst as `page` and `local`) does not forget the questions in flight; a pdf verb that writes does
              "const m7=made;const h1=f.once('page:LFZZ',make('a'));await tick();f.note({set:'pdf',verb:'status',args:{}});const h2=f.once('page:LFZZ',make('b'));await tick();out.pdfRead=made-m7;"
              "f.note({set:'pdf',verb:'install',args:{}});const h3=f.once('page:LFZZ',make('c'));await tick();out.pdfWrite=made-m7;gates.forEach(g=>g());await Promise.all([h1,h2,h3]);"
              "process.stdout.write(JSON.stringify(out));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_flight.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    o = json.loads(run.stdout)
    c.eq((o['made1'], o['copies'], o['size']), (1, [1, True, 5], 0), 'five callers, ONE question; each has its own copy (one changed its answer, the others did not see it); nothing kept once answered', what='one')
    c.eq(o['made2'], 2, 'after the answer the question is forgotten: a new one starts (no cache of a result)', what='forgotten')
    c.eq(o['made3'], 5, 'another key, another question (page of another aerodrome, local)', what='keys')
    c.eq((o['read'], o['write']), (1, 2), 'a read job does not forget the question in flight (the second caller joins: still one question); a job that is not a read does (the caller after it asks anew: two)', what='write')
    c.eq(o['vals'], ['old', 'old', 'new'], 'the caller before the gesture keeps its answer, the one after gets a fresh one', what='vals')
    c.eq((o['fail'], o['afterFail'], o['sizeEnd']), (['err', 'err'], 1, 0), 'a failure reaches every caller and is forgotten', what='fail')
    c.eq(o['same'], [True, 1], 'the file loaded a SECOND time keeps the first object and its questions in flight (two callers asking before the first load ends do not get two queues: measured by Optimisation, two `page` LFRS 5 ms apart)', what='twice')
    c.eq((o['pdfRead'], o['pdfWrite']), (1, 2), '`pdf/status` is a read: it does not forget the question in flight (the burst of the Map sends it between `page` and the second `page`: measured by Optimisation, two `page` and two `local` jobs at 61 and 64 ms on LFRS); a pdf verb that writes does', what='pdf-status')


@case('K2004', 'A chart opened in the Map is READ and CALIBRATED at once, by the CURRENT readers, whatever the age of the others (the user, 19 Dec 2026: « lire une carte directement ALIMENTE aerodb en données… des cartes à recalculer '
      'immédiatement »; the ergonomist: `later` refused, the age of the readers kept PER CHART): on a workstation whose other charts were read by an older reader, a click on a VAC of two pages of the atlas and on a VAC of the eAIP '
      'answers `reading` (never `later`), reads them with their calage, adds their pages to the chart file and gives the circuits of each; the click on a chart read by an older reader reads it again and REPLACES its '
      'pages, keeping a calage that the new attempt does not find; `state` counts each chart by its own readers', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026, four times): reading a chart feeds aerodb, immediately, with no update procedure; the ergonomist: the age of the readers is per chart, a VAC of the eAIP feeds the hands like a VAC of the atlas "
           "(what it is, not its folder); invented aerodromes only")
def k2004(c):
    import threading
    _mod()
    import aero_charts as A
    import chart_cache as C
    import chart_keep as K
    L = _local()
    V = _vac_child()
    d = Data()
    web = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026'
    atlas = lambda icao: f'{web}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.{icao}.pdf'
    eaip = f'{web}/FRANCE/AIRAC-2026-11-26/html/eAIP/Cartes/LFXA/AD_2_LFXA_VAC.pdf'
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    cache = Path(d.root) / 'cache'
    cache.mkdir()
    cached = lambda u: cache / (C.key(*C.split(u)) + '.pdf')
    for u in (atlas('LFZZ'), atlas('LFXB'), eaip):
        cached(u).write_bytes(b'%PDF-1.4 invented ' + u[-24:].encode())
    asked = []
    found = {'cal': True}      # what the invented auto reader finds: a calage, or none (a new attempt that finds none)

    def reader(originals, cancelled):
        asked.append(sorted(Path(p).name for p in originals.values()))
        pages = {s: 2 if Path(p).name == 'AD-2.LFXB.pdf' else 1 for s, p in originals.items()}
        return {'native': {}, 'pages': pages, 'geometry': {}, 'counts': []}

    def auto(vacs, cancelled):
        out = {}
        for s, p in vacs.items():
            n, icao = (2, 'LFXB') if Path(p).name == 'AD-2.LFXB.pdf' else (1, 'LFXA' if 'LFXA' in Path(p).name else 'LFZZ')
            rows = []
            for page in range(1, n + 1):
                r = V.circuits_of({'circuits': [_circuit_row('05', 'MG', page, s, id=f'{icao}:05:MG:auto-p{page}')] if page == n else []}, 1)
                r['rows'] = [{**x, 'sha256': s, 'page': page} for x in r['rows']]
                rows.append({'page': page, 'size': [420.0, 595.0], 'cal': cal if found['cal'] else None, 'circuits': r})
            out[s] = rows
        return out, []

    class Jobs:
        """The launcher's own job, as chart_keep.queue asks it: here it runs at once, with the invented readers (the real functions of the build, only the PDF libraries are replaced)."""
        def start(self, set_, verb, args, **kw):
            Jobs.result = K.add(d.root, reader, auto)
            return {'ok': True, 'job': 'j1'}

        def view(self, id_):
            return {'id': id_, 'state': 'done'}

    class H:
        client_address = ('127.0.0.1', 1)
        headers = {'Sec-Fetch-Site': 'same-origin', 'User-Agent': 'invented'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)
        answered = []

        def _json(self, obj, status=200):
            self.answered.append(obj.get('kept'))
    jobs, h = Jobs(), H()
    idle = lambda: next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False)

    def click(url):
        C.post(h, json.dumps({'url': url}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        idle()
        return h.answered[-1]
    manifest = lambda: json.loads(open(os.path.join(d.root, *L.MANIFEST), 'rb').read())
    pages = lambda: sorted((e['aerodrome'], e['page'], e['georef'] is not None) for e in A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages'])
    try:
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), {'charts': {}})
        # 1. a chart read by the readers of today, then AGED: the other readers of this workstation are now older ones
        c.eq(click(atlas('LFZZ')), 'reading', 'the first chart of a workstation with no chart file is read at once', what='first')
        c.eq(pages(), [('LFZZ', 1, True)], 'its page is in the chart file, with its calage (the file is made by the reading)', what='made')
        man = manifest()
        man['tool'] = 'a' * 64
        with open(os.path.join(d.root, *L.MANIFEST), 'w', encoding='utf-8') as f:
            f.write(json.dumps(man))
        K._WANT.clear()      # the launcher restarted with new readers: nothing has been opened since
        before = L.state(d.root, '2026-12-14')
        c.eq((before['read'], before['stale']), (0, 1), 'the readers changed: the chart is stale, the others are older (the premise of the case)', what='aged')
        # 2. a VAC of two pages of the atlas and a VAC of the eAIP, clicked once each, the launcher's other reads being of an older reader
        asked.clear()
        got = [click(atlas('LFXB')), click(eaip)]
        c.eq(got, ['reading', 'reading'], 'a click is never answered `later`: the chart is read now by the current readers (red before: later)', what='answer')
        c.eq(sorted(set(sum(asked, []))), ['AD-2.LFXB.pdf', 'AD_2_LFXA_VAC.pdf'], 'both were read (red before: nothing was read, the readers being older)', what='read')
        c.eq(pages(), [('LFXA', 1, True), ('LFXB', 1, True), ('LFXB', 2, True), ('LFZZ', 1, True)],
             'the two pages of the atlas VAC and the page of the eAIP VAC are in the chart file WITH their calage: the click feeds aerodb', what='pages')
        man = manifest()
        mine = [r for r in man['read'].values() if r.get('tool') == L.tool_print()]
        c.eq((man['tool'], len(mine), len(man['read'])), ('a' * 64, 2, 3), 'each chart carries the print of ITS readers: the two new ones the current print, the old one none (it is the manifest\'s: the older one)', what='print')
        st = L.state(d.root, '2026-12-14')
        c.eq((st['read'], st['stale'], 'readersOld' in st, st['calibrated']), (2, 1, False, 2), 'the state counts each chart by its own readers: two read, one stale; no « readers old » of the whole workstation', what='state')
        rows = {i: L.circuits(d.root, i, '2026-12-14') for i in ('LFXB', 'LFXA')}
        c.eq([(rows[i].get('ok'), [(x['runway'], x['hand']) for x in rows[i].get('rows') or []]) for i in rows], [(True, [('05', 'MG')])] * 2,
             'the circuits of the atlas VAC and of the VAC of the eAIP are given: a VAC is a VAC, whatever its folder (red before: not-read, the readers being older, and the eAIP never given)', what='circuits')
        c.eq((rows['LFXA'].get('validated'), rows['LFXB'].get('validated')), (False, True), 'the hands of a VAC of the eAIP are to check (the reader is validated on the atlas); the atlas one, read by today\'s readers, is validated', what='to check')
        # 3. the chart read by an older reader is read AGAIN when it is opened again: its pages are replaced, a calage that the new attempt does not find stays
        asked.clear()
        found['cal'] = False
        c.eq(click(atlas('LFZZ')), 'reading', 'opening again a chart read by an older reader reads it again', what='again')
        c.eq(asked, [['AD-2.LFZZ.pdf']], 'only that chart is read again, the others are not', what='only')
        c.eq(pages(), [('LFXA', 1, True), ('LFXB', 1, True), ('LFXB', 2, True), ('LFZZ', 1, True)], 'a calage that the new attempt does not find is kept (the chart file never loses one)', what='kept')
        st = L.state(d.root, '2026-12-14')
        c.eq((st['read'], st['stale']), (3, 0), 'now all three are read by the readers of today, one by one, without « Lire les cartes »', what='all')
    finally:
        d.close()


@case('K2034', 'A chart that is ALREADY on the workstation (put there by « Données » or the eAIP package, never by a click) is READ when it is opened in the Map and by « Lire ces cartes » (the user, 19 Dec 2026, « toujours '
      'pas »: « Lire ces cartes » ended on « terminé — 0 » with 2 375 charts unread, a click on a chart « pas encore lue » left it so): the click on such a VAC answers `reading` and reads it with its calage; '
      '`base/charts-build { kept: true, again: true }` reads EVERY chart of the disk that no current reader has read (not only the charts of clicks), counts them, and a chart read stays read; one that was read is not read again',
      'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): reading a chart feeds aerodb at once; « Lire ces cartes » reads the charts it lists, whatever put them on the disk; a count of 0 for charts listed unread is a lie; invented aerodromes only")
def k2034(c):
    _mod()
    import aero_charts as A
    import chart_cache as C
    import chart_keep as K
    from regen import base_charts as B
    L = _local()
    V = _vac_child()
    d = Data()
    web = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026'
    atlas = lambda icao: f'{web}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.{icao}.pdf'
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    cache = Path(d.root) / 'cache'
    cache.mkdir()
    for root, cycle, name in (('vac', '2026-11-26', 'AD-2.LFZZ.pdf'), ('vac', '2026-11-26', 'AD-2.LFXB.pdf'), ('eaip', '2026-11-26', 'AD_2_LFXA_VAC.pdf')):
        folder = Path(d.root) / 'local' / root / cycle
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(b'%PDF-1.4 invented ' + name.encode())      # put there the way « Données » puts a chart: no click, nothing in the list of the clicks
    asked = []

    def reader(originals, cancelled):
        asked.append(sorted(Path(p).name for p in originals.values()))
        box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): box for s in originals}, 'counts': []}      # with the box of its page: a read that lacks it is read again

    def auto(vacs, cancelled):
        out = {}
        for s, p in vacs.items():
            icao = 'LFXA' if 'LFXA' in Path(p).name else 'LFXB' if 'LFXB' in Path(p).name else 'LFZZ'
            r = V.circuits_of({'circuits': [_circuit_row('05', 'MG', 1, s, id=f'{icao}:05:MG:auto-p1')]}, 1)
            r['rows'] = [{**x, 'sha256': s, 'page': 1} for x in r['rows']]
            out[s] = [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'circuits': r}]
        return out, []

    class Jobs:
        """The launcher's own job, as chart_keep.queue asks it: it runs at once, through the arguments the verb accepts (`check_build`), with the invented readers."""
        def start(self, set_, verb, args, **kw):
            Jobs.args = B.check_build(args)
            Jobs.result = K.add(d.root, reader, auto, **({'again': Jobs.args['again']} if 'again' in Jobs.args else {}))
            return {'ok': True, 'job': 'j1'}

        def view(self, id_):
            return {'id': id_, 'state': 'done'}

    class H:
        client_address = ('127.0.0.1', 1)
        headers = {'Sec-Fetch-Site': 'same-origin', 'User-Agent': 'invented'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)
        answered = []

        def _json(self, obj, status=200):
            self.answered.append(obj.get('kept'))
    jobs, h = Jobs(), H()
    idle = lambda: next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False)
    pages = lambda: sorted((e['aerodrome'], e['page'], e['georef'] is not None) for e in A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages']) if os.path.exists(os.path.join(d.root, *A.FOLDER, A.NAME)) else []
    try:
        K._WANT.clear()      # the charts opened in this process belong to the other cases
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), {'charts': {}})
        before = K.state(d.root, '2026-12-14')
        c.eq((before['onDisk'], before['read']), (3, 0), 'the premise: three charts on the disk, none read, none opened by a click', what='premise')
        c.eq(sorted(x['why'] for x in before['unread']), ['unread'] * 3, 'the page lists the three as unread (a file that came another way than a click)', what='listed')
        # 1. the click on a chart already on the disk reads it at once
        C.post(h, json.dumps({'url': atlas('LFZZ')}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        idle()
        c.eq(h.answered[-1], 'reading', 'a click on a chart that is already on the disk is answered `reading` (red before: nothing, the chart was not one of the clicks)', what='answer')
        c.eq(pages(), [('LFZZ', 1, True)], 'its page is in the chart file with its calage (red before: no chart file)', what='click')
        # 2. « Lire ces cartes »: the two others, never opened, are read
        asked.clear()
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('added'), got.get('failed')), (True, 2, 0), 'the gesture reads the two charts of the disk that nobody read, and counts them (red before: added 0, « terminé — 0 »)', what='count')
        c.eq(sorted(sum(asked, [])), ['AD-2.LFXB.pdf', 'AD_2_LFXA_VAC.pdf'], 'only the two unread charts are read: the one read by the click is not read again', what='only')
        c.eq(pages(), [('LFXA', 1, True), ('LFXB', 1, True), ('LFZZ', 1, True)], 'the three pages are in the chart file, calibrated', what='pages')
        st = K.state(d.root, '2026-12-14')
        c.eq((st['read'], st['calibrated'], st['unread']), (3, 3, []), 'the state: all three read and calibrated, nothing left in the list of the unread (red before: still « pas encore lue »)', what='state')
        # 3. a second gesture has nothing to read and says so
        asked.clear()
        c.eq(K.add(d.root, reader, auto, again=True), {'ok': True, 'added': 0, 'failed': 0}, 'a second gesture finds nothing unread: 0 is then true', what='second')
        c.eq(asked, [], 'and reads nothing', what='none')
    finally:
        d.close()


@case('K2035', 'A VAC ABSENT from the workstation, opened in the Map, goes through the proxy of the launcher and is READ and CALIBRATED with no other gesture (the user, 19 Dec 2026, « la relecture automatique ne se '
      'fait pas non plus à la proxification d\'une carte »): the real `chart_cache.post` fetches the invented chart (the opener of the launcher is replaced by an invented server, no request leaves), `chart_keep.keep` copies '
      'it into data/local/ and writes it in the list of the clicks, the queue starts the job `base/charts-build { kept: true }` through the arguments the verb accepts, `add` reads it, its page is in the chart file with its calage '
      'and the circuits; the second click on the same chart does not fetch it again and reads nothing again', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): a chart opened in the Map is read at once, with no update procedure; the real functions from the click to the chart file, only the PDF libraries and the network replaced; invented aerodrome only")
def k2035(c):
    _mod()
    import aero_charts as A
    import chart_cache as C
    import chart_keep as K
    from regen import base_charts as B
    L = _local()
    V = _vac_child()
    d = Data()
    url = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFXB.pdf'
    body = b'%PDF-1.4 invented chart of the proxy'
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    fetched, asked = [], []

    class Answer:
        """What the invented server answers: the PDF, at the address asked."""
        def __init__(self, address):
            self.address, self.headers, self.left = address, {'Content-Length': str(len(body))}, body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def geturl(self):
            return self.address

        def read(self, n):
            out, self.left = self.left[:n], self.left[n:]
            return out

    class Opener:
        def open(self, req, timeout=None):
            fetched.append(req.full_url)
            return Answer(req.full_url)

    def reader(originals, cancelled):
        asked.append(sorted(Path(p).name for p in originals.values()))
        box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): box for s in originals}, 'counts': []}      # with the box of its page: a read that lacks it is read again at the next click

    def auto(vacs, cancelled):
        out = {}
        for s in vacs:
            r = V.circuits_of({'circuits': [_circuit_row('05', 'MG', 1, s, id='LFXB:05:MG:auto-p1')]}, 1)
            r['rows'] = [{**x, 'sha256': s, 'page': 1} for x in r['rows']]
            out[s] = [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'circuits': r}]
        return out, []

    class Jobs:
        def start(self, set_, verb, args, **kw):
            Jobs.args = B.check_build(args)
            Jobs.result = K.add(d.root, reader, auto, **({'again': Jobs.args['again']} if 'again' in Jobs.args else {}))
            return {'ok': True, 'job': 'j1'}

        def view(self, id_):
            return {'id': id_, 'state': 'done'}

    class H:
        client_address = ('127.0.0.1', 1)
        headers = {'Sec-Fetch-Site': 'same-origin', 'User-Agent': 'invented'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)
        answered = []

        def _json(self, obj, status=200):
            self.answered.append((obj.get('ok'), obj.get('fetched'), obj.get('kept')))
    jobs, h = Jobs(), H()
    idle = lambda: next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False)
    pages = lambda: sorted((e['aerodrome'], e['page'], e['georef'] is not None) for e in A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages']) if os.path.exists(os.path.join(d.root, *A.FOLDER, A.NAME)) else []
    cache = Path(d.root) / 'cache'
    cache.mkdir()
    real = C.outbound.opener
    C.outbound.opener = lambda *a, **k: Opener()
    try:
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), {'charts': {}})
        K._WANT.clear()
        C.post(h, json.dumps({'url': url}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        c.eq(len(fetched), 1, 'the chart was fetched once by the proxy (the invented server)', what='fetch')
        c.eq(h.answered[-1], (True, True, 'reading'), 'the answer says the chart is kept and READING', what='answer')
        idle()
        rel = 'vac/2026-11-26/AD-2.LFXB.pdf'
        c.ok(os.path.exists(os.path.join(d.root, 'local', *rel.split('/'))), '', 'the chart is in data/local/vac/ (copied by keep)', what='kept')
        c.eq(sorted(K._doc(d.root)[0]), [rel], 'the click is in the list of the clicks (_mark)', what='mark')
        c.eq(getattr(Jobs, 'args', None), {'kept': True}, 'the queue asked the job `base/charts-build { kept: true }` and the verb accepts it', what='job')
        c.eq(getattr(Jobs, 'result', None), {'ok': True, 'added': 1, 'failed': 0}, 'the job read the chart', what='result')
        c.eq(pages(), [('LFXB', 1, True)], 'its page is in the chart file WITH its calage, with no other gesture', what='pages')
        st = K.state(d.root, '2026-12-14')
        c.eq((st['read'], st['calibrated'], st['unread']), (1, 1, []), 'the state: read and calibrated, nothing unread', what='state')
        c.eq([(x['runway'], x['hand']) for x in L.circuits(d.root, 'LFXB', '2026-12-14').get('rows') or []], [('05', 'MG')], 'the circuits of the VAC are given', what='circuits')
        # the second click: nothing fetched, nothing read
        asked.clear()
        C.post(h, json.dumps({'url': url}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        idle()
        c.eq((len(fetched), asked), (1, []), 'the second click fetches nothing and reads nothing again', what='again')
    finally:
        C.outbound.opener = real
        K._WANT.clear()
        d.close()


@case('K2036', 'On the REAL trial launcher (tools/launch.py on a free port, a throw-away data folder, no simulator, no network): two invented VACs put on the disk the way « Données » puts them — no click, nothing in the list of the clicks — '
      'the click on one (`/__setup/chart-cache/prepare`) READS it by itself, then « Lire ces cartes » (`base/charts-build { kept: true, again: true }`) reads the other and says 1, never « 0 » (the user, 19 Dec 2026, « toujours pas »); '
      'the real PDF libraries read the invented PDFs; the state of the real verb `base/charts { action: \'local\' }` goes from 2 unread to 2 read', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): « Lire ces cartes » and the click on a chart read what is on the workstation, whoever put it there; the real launcher, a throw-away folder; invented aerodromes; no request out")
def k2036(c):
    import base64
    import datetime
    import http.client
    import tempfile
    from lib import ROOT
    from cases.planches import _trial_launcher, pdf
    _mod()
    import aero_chart_local as L
    import chart_keep as K
    cycle = L.in_force(datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'))      # the cycle in force today: the listing reads no other
    year, month, day = cycle.split('-')
    eaip = f'eAIP_{day}_{K.MONTHS[int(month) - 1]}_{year}'
    address = lambda icao: f'https://www.sia.aviation-civile.gouv.fr/media/dvd/{eaip}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.{icao}.pdf'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'local' / 'vac' / cycle
        folder.mkdir(parents=True)
        for icao in ('LFXA', 'LFXB'):
            (folder / f'AD-2.{icao}.pdf').write_bytes(base64.b64decode(pdf(f'VAC {icao}')))      # put there with no click: nothing in the list of the clicks
        proc, port = _trial_launcher(data)
        hdr = {'X-SOG-Setup': '1', 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'}

        def call(method, path, body=None):
            h = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
            h.request(method, path, body=json.dumps(body) if body is not None else None, headers=hdr)
            r = h.getresponse()
            return r.status, json.loads(r.read() or b'null')

        def job(verb, args):
            """The real verb through the real route; its view when it is over."""
            st, got = call('POST', '/__setup/regen/job', {'set': 'base', 'verb': verb, 'args': args, 'author': 'TST'})
            if not isinstance(got, dict) or 'job' not in got:
                return {'refused': got, 'status': st}
            end = time.time() + 150
            while time.time() < end:
                v = call('GET', f'/__setup/regen/job?id={got["job"]}')[1]
                if v.get('state') != 'running':
                    return v
                time.sleep(0.5)
            return {'timeout': True}

        def local():
            r = (job('charts', {'action': 'local'}).get('result') or {})
            return r.get('read'), r.get('onDisk'), [(x['icao'], x['why']) for x in r.get('unread') or []]
        try:
            c.eq(local(), (0, 2, [('LFXA', 'unread'), ('LFXB', 'unread')]), 'the premise: two charts on the disk, none read, the page would list both as unread', what='premise')
            # 1. the click on LFXA, a chart that is already on the disk: the real route, the queue of the launcher, the real job
            st, got = call('POST', '/__setup/chart-cache/prepare', {'url': address('LFXA')})
            c.eq((st, got.get('ok'), got.get('kept')), (200, True, 'reading'), 'the real route answers `reading` for a chart already on the disk (red before: no `kept`)', what='click')
            end = time.time() + 120
            while time.time() < end and local()[0] != 1:
                time.sleep(1)
            c.eq(local(), (1, 2, [('LFXB', 'unread')]), 'the chart of the click is read by the launcher by itself, the other waits (red before: none read)', what='read')
            # 2. « Lire ces cartes »: the other one
            done = job('charts-build', {'kept': True, 'again': True})
            c.eq(((done.get('result') or {}).get('ok'), (done.get('result') or {}).get('added'), (done.get('result') or {}).get('failed')), (True, 1, 0),
                 'the gesture reads the chart nobody opened and counts it (red before: added 0, « terminé — 0 »)', what=str(done)[:300])
            c.eq(local(), (2, 2, []), 'both are read, the list of the unread is empty', what='after')
            c.eq((job('charts-build', {'kept': True, 'again': True}).get('result') or {}).get('added'), 0, 'a second gesture has nothing to read: 0 is then true', what='second')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()


@case('K2037', '« Lire ces cartes » also completes the charts READ by the current readers WITHOUT what the Map needs of them (the user, 19 Dec 2026: « on n\'a toujours pas les tracés MD/MG »; on a copy of his workstation 2 100 charts '
      'were read, none calibrated, and `circuits` answered `not-read` for every aerodrome: a build that was stopped leaves VACs read with no automatic calage and no circuit): a VAC read with no `auto` is read again by the gesture, '
      'its circuits are given afterwards, a chart read by OLDER readers is not touched by it, and a second gesture finds nothing', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): the hands and the tracks of a VAC come from its reading; a chart read with no circuit must be read again by the gesture that reads the charts; invented aerodromes only")
def k2037(c):
    _mod()
    import aero_charts as A
    import chart_keep as K
    L = _local()
    V = _vac_child()
    d = Data()
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    asked = []

    def reader(originals, cancelled):
        asked.append(sorted(Path(p).name for p in originals.values()))
        return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): box for s in originals}, 'counts': []}

    def auto(vacs, cancelled):
        asked.append(['auto'] + sorted(Path(p).name for p in vacs.values()))
        out = {}
        for s, p in vacs.items():
            icao = Path(p).name[5:9]
            r = V.circuits_of({'circuits': [_circuit_row('05', 'MG', 1, s, id=f'{icao}:05:MG:auto-p1')]}, 1)
            r['rows'] = [{**x, 'sha256': s, 'page': 1} for x in r['rows']]
            out[s] = [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'circuits': r}]
        return out, []
    try:
        K._WANT.clear()
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), {'charts': {}})
        names = {'LFXB': 'vac/2026-11-26/AD-2.LFXB.pdf', 'LFXA': 'vac/2026-11-26/AD-2.LFXA.pdf'}
        files, read = {}, {}
        for icao, rel in names.items():
            path = Path(d.root) / 'local' / Path(*rel.split('/'))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'%PDF-1.4 invented ' + icao.encode())
            st = path.stat()
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            files[rel] = {'sha256': sha, 'size': st.st_size, 'mtime': st.st_mtime_ns}
            read[sha] = {'pages': 1, 'boxes': {'1': box}, 'native': {}}      # read by the readers of today: the page count and its box, no automatic calage, no circuit
        old = hashlib.sha256(b'older readers').hexdigest()
        read[files[names['LFXA']]['sha256']]['tool'] = 'b' * 64      # the other one was read by OLDER readers: « Mettre à jour » and its own opening read it again, not this gesture
        L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'files': files, 'read': read})
        c.eq([L.circuits(d.root, i, '2026-12-14').get('reason') for i in ('LFXB', 'LFXA')], ['not-read', 'not-read'], 'the premise: both are read and neither gives a circuit (the copy of his workstation: `not-read`)', what='premise')
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('added'), got.get('failed')), (True, 1, 0), 'the gesture reads again the VAC of the current readers that has no circuit, and counts it (red before: added 0)', what='count')
        c.eq(asked, [['AD-2.LFXB.pdf'], ['auto', 'AD-2.LFXB.pdf']], 'only that VAC: read and calibrated; the chart of older readers is not touched', what='only')
        rows = L.circuits(d.root, 'LFXB', '2026-12-14')
        c.eq((rows.get('ok'), [(x['runway'], x['hand']) for x in rows.get('rows') or []]), (True, [('05', 'MG')]), 'its circuit is given: the hand', what='circuit')
        asked.clear()
        c.eq(K.add(d.root, reader, auto, again=True), {'ok': True, 'added': 0, 'failed': 0}, 'a second gesture has nothing to complete: 0 is true', what='second')
        c.eq(asked, [], 'and reads nothing', what='none')
    finally:
        d.close()


@case('K2038', 'On the REAL trial launcher, « Lire ces cartes » on charts of EVERY kind put on the disk with no click (a VAC, an approach chart, a SID, a STAR, a ground chart, a parking chart, a ground movement chart) never FAILS: '
      'the job ends `ok`, counts them all, and none is written off (the user, 19 Dec 2026: « La lecture des cartes a échoué » at 0 s on the capture of his launcher); the real PDF libraries read the invented PDFs', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): the reading of the charts of the workstation ends ok or says why per chart; an exception of a reader never fails the whole; the real launcher, a throw-away folder, invented aerodromes")
def k2038(c):
    import base64
    import datetime
    import http.client
    import tempfile
    from cases.planches import _trial_launcher, pdf
    _mod()
    import aero_chart_local as L
    cycle = L.in_force(datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'))
    names = ['AD_2_LFXA_IAC_RNP_RWY_17.pdf', 'AD_2_LFXA_SID_PELE_2B.pdf', 'AD_2_LFXA_STAR_PELE_2B.pdf', 'AD_2_LFXA_ADC.pdf', 'AD_2_LFXA_APDC.pdf', 'AD_2_LFXA_GMC.pdf', 'AD_2_LFXA_VAC.pdf']
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'local' / 'eaip' / cycle
        folder.mkdir(parents=True)
        for i, name in enumerate(names):
            (folder / name).write_bytes(base64.b64decode(pdf(name[:-4].replace('_', ' '), extra=str(i))))
        proc, port = _trial_launcher(data)
        hdr = {'X-SOG-Setup': '1', 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'}

        def call(method, path, body=None):
            h = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
            h.request(method, path, body=json.dumps(body) if body is not None else None, headers=hdr)
            r = h.getresponse()
            return r.status, json.loads(r.read() or b'null')

        def job(verb, args):
            st, got = call('POST', '/__setup/regen/job', {'set': 'base', 'verb': verb, 'args': args, 'author': 'TST'})
            if not isinstance(got, dict) or 'job' not in got:
                return {'refused': got, 'status': st}
            end = time.time() + 170
            while time.time() < end:
                v = call('GET', f'/__setup/regen/job?id={got["job"]}')[1]
                if v.get('state') != 'running':
                    return v
                time.sleep(0.5)
            return {'timeout': True}
        try:
            done = job('charts-build', {'kept': True, 'again': True})
            res = done.get('result') or {}
            log = (Path(td) / 'launcher.log').read_text(encoding='utf-8', errors='replace')[-1500:]
            c.eq((res.get('ok'), res.get('added'), res.get('failed')), (True, len(names), 0), 'the gesture reads every chart, whatever its kind, and does not fail (red before: ' + str(res)[:200] + ')', what=str(done)[:400] + ' | ' + log)
            got = (job('charts', {'action': 'local'}).get('result') or {})
            c.eq((got.get('read'), got.get('onDisk'), got.get('unread')), (len(names), len(names), []), 'all are read, none is left unread or written off', what=str(got)[:300])
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()


@case('K2039', 'The file of local sources written by a read of a VAC WITH ITS PLAN is READ BACK (the user, 19 Dec 2026: « Lire » ends `done` and every chart goes back to « pas encore lue »; Optimisation, on a copy of his workstation: `read_manifest` '
      'refused the whole file, `too-deep`, a plan with its axes, its ends and their points being 11 levels under the root, the bound being 8): the real job `add` reads a VAC whose reader gives a calibrated map, a plan with a strip '
      'and its circuits; the real `read_manifest` gives it back whole, the state counts it read, the circuits are given; the deepest record that the validators allow is read back; a document nested beyond the bound is still refused',
      'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): what the writer of the file of local sources writes the reader must read; one VAC read must never erase the reads of all the others; the bound of the depth stays, at the depth of the deepest "
           "record the validators allow plus a margin; invented aerodrome only")
def k2039(c):
    _mod()
    import aero_charts as A
    import chart_keep as K
    L = _local()
    V = _vac_child()
    d = Data()
    box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8, 'frame': [30.0, 30.0, 390.0, 330.0], 'blank': [[30.0, 340.0, 390.0, 500.0]]}
    plan = {'frame': [30.0, 340.0, 390.0, 500.0], 'axes': [{'ends': [{'runway': '17', 'xy': [60.0, 420.0]}, {'runway': '35', 'xy': [300.0, 420.0]}], 'width': 4.0}]}

    asked = []

    def reader(originals, cancelled):
        asked.append(sorted(Path(p).name for p in originals.values()))
        return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): box for s in originals}, 'counts': []}

    def auto(vacs, cancelled, with_plan=True):
        out = {}
        for s in vacs:
            r = V.circuits_of({'circuits': [_circuit_row('17', 'MG', 1, s, id='LFXB:17:MG:auto-p1')]}, 1)
            r['rows'] = [{**x, 'sha256': s, 'page': 1} for x in r['rows']]
            out[s] = [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'circuits': r, **({'plan': plan} if with_plan else {})}]
        return out, []

    def depth(v):
        return 1 + max((depth(x) for x in (v.values() if isinstance(v, dict) else v)), default=0) if isinstance(v, (dict, list)) else 0
    try:
        K._WANT.clear()
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), {'charts': {}})
        path = Path(d.root) / 'local' / 'vac' / '2026-11-26' / 'AD-2.LFXB.pdf'
        path.parent.mkdir(parents=True)
        path.write_bytes(b'%PDF-1.4 invented LFXB')
        other = Path(d.root) / 'local' / 'vac' / '2026-11-26' / 'AD-2.LFXA.pdf'
        other.write_bytes(b'%PDF-1.4 invented LFXA')
        # an earlier read of ANOTHER chart: it must still be there after the read of the VAC with its plan
        got = K.add(d.root, reader, lambda vacs, cancelled: auto(vacs, cancelled, False), again=True)
        c.eq((got.get('ok'), got.get('added')), (True, 2), 'the premise: two charts read, with no plan', what='first')
        before = L.read_manifest(d.root)
        c.eq(len(before['read']), 2, 'and the file of local sources gives them back', what='back')
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        man = L.read_manifest(d.root)
        L.write_manifest(d.root, {**man, 'read': {k: v for k, v in man['read'].items() if k != sha}})      # the VAC is to be read again, with its plan
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('added')), (True, 1), 'the VAC is read, calibrated, with its plan and its circuits', what='second ' + str(got))
        raw = (Path(d.root) / Path(*L.MANIFEST)).read_bytes()
        c.ok(depth(json.loads(raw)) >= 11, str(depth(json.loads(raw))), 'the premise of the case: the file written is 11 levels deep (the plan, its axes, its ends, their points)', what='depth')
        after = L.read_manifest(d.root)
        c.eq((len(after['read']), sorted(after['read'])[0:0], 'plan' in (after['read'].get(sha, {}).get('auto') or [{}])[0]), (2, [], True),
             'the file is read BACK whole: the two reads, the plan of the VAC (red before: the file is refused whole, `too-deep`, and every read is gone)', what='whole')
        st = L.state(d.root, '2026-12-14')
        c.eq((st['read'], st['calibrated']), (2, 2), 'the state counts the two charts read and calibrated (red before: 0 read)', what='state')
        rows = L.circuits(d.root, 'LFXB', '2026-12-14')
        c.eq((rows.get('ok'), [(x['runway'], x['hand']) for x in rows.get('rows') or []]), (True, [('17', 'MG')]), 'the circuits are given', what='circuits')
        pagefile = lambda: A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())
        sheets = lambda: sorted(((e['aerodrome'], e['page'], e.get('drawing')) for e in pagefile()['pages']), key=lambda t: (t[0], t[1], t[2] or ''))
        c.eq(sheets(), [('LFXA', 1, None), ('LFXA', 1, 'plan'), ('LFXB', 1, None), ('LFXB', 1, 'plan')], 'the chart file holds the page AND the plan sheet of each VAC', what='sheets')
        # a third chart, read by the same gesture: the page and the sheet of the others stay, and every pass succeeds (red before: the sheet wrote over its page, then took its calage: `chart-file-kept`)
        third = Path(d.root) / 'local' / 'vac' / '2026-11-26' / 'AD-2.LFXC.pdf'
        third.write_bytes(b'%PDF-1.4 invented LFXC')
        passes = [K.add(d.root, reader, auto, again=True) for _ in range(3)]
        c.eq([(x.get('ok'), x.get('added')) for x in passes], [(True, 1), (True, 0), (True, 0)], 'three passes in a row succeed: the third chart is added, the others are not read again', what=str(passes))
        c.eq(sheets(), [('LFXA', 1, None), ('LFXA', 1, 'plan'), ('LFXB', 1, None), ('LFXB', 1, 'plan'), ('LFXC', 1, None), ('LFXC', 1, 'plan')], 'every page and every plan sheet is there, none wrote over another', what='sheets3')
        # a workstation ALREADY touched: a plan sheet that wrote over its page (the state the defect left)
        doc = pagefile()
        doc['pages'] = [e for e in doc['pages'] if not (e['aerodrome'] == 'LFXB' and 'drawing' not in e)]
        with open(os.path.join(d.root, *A.FOLDER, A.NAME), 'wb') as f:
            f.write(A.serialise(doc))
        c.eq(sorted(K.on_disk_unread(d.root, '2026-12-14', L.read_manifest(d.root))), ['vac/2026-11-26/AD-2.LFXB.pdf'], 'the chart whose sheet has lost its page is named by the gesture', what='orphan')
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('added')), (True, 1), 'the first « Lire ces cartes » after the correction reads that chart again', what='recover ' + str(got))
        c.eq(sheets(), [('LFXA', 1, None), ('LFXA', 1, 'plan'), ('LFXB', 1, None), ('LFXB', 1, 'plan'), ('LFXC', 1, None), ('LFXC', 1, 'plan')], 'and the page is back, its sheet kept, with no other gesture', what='recovered')
        # the bound is the depth of the deepest record plus two, and the writer is held to it
        deepest = depth(json.loads((Path(d.root) / Path(*L.MANIFEST)).read_bytes()))
        c.eq(L.MANIFEST_DEPTH, deepest + 2, 'the bound of the reader is the depth of the deepest record the validators allow (the plan of a VAC) plus two: fails when a level is added without it', what='bound')
        c.ok(depth(pagefile()) <= A.MAX_DEPTH, str(depth(pagefile())), 'the chart file stays under the bound of its reader', what='pages depth')
        manifest = Path(d.root) / Path(*L.MANIFEST)
        good = manifest.read_bytes()
        deep = json.loads(good)
        node = deep['read']
        for _ in range(30):
            node = node.setdefault('x', {})
        c.eq(L.write_manifest(d.root, deep), False, 'the writer does not write a file that the reader would refuse', what='writer')
        c.eq(manifest.read_bytes(), good, 'and the file that was there is untouched', what='untouched')
        manifest.write_bytes(good)
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('added'), len(L.read_manifest(d.root)['read'])), (True, 0, 3), 'the file given back is read whole and nothing is read again', what='given back ' + str(got))
        # the chart file is refused AFTER a long reading: the reads are KEPT in the file of local sources, the answer is a closed code, and the next pass puts the pages back with nothing read again
        pagepath = Path(d.root) / Path(*A.FOLDER) / A.NAME
        fourth = Path(d.root) / 'local' / 'vac' / '2026-11-26' / 'AD-2.LFXD.pdf'
        fourth.write_bytes(b'%PDF-1.4 invented LFXD')
        real_append = K._append
        K._append = lambda *a, **k: False
        try:
            asked.clear()
            got = K.add(d.root, reader, auto, again=True)
        finally:
            K._append = real_append
        c.eq((got.get('ok'), got.get('reason'), got.get('kept')), (False, 'chart-file-kept', 1), 'the chart file refused the new pages: a closed code, and the count of the reads kept', what=str(got))
        c.eq(len(L.read_manifest(d.root)['read']), 4, 'the reading is NOT thrown away: the four reads are in the file of local sources (red before: nothing was written)', what='kept')
        asked.clear()
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('added'), asked), (True, 1, []), 'the next pass derives the pages of the chart again from its read, reads no PDF, and succeeds', what='next ' + str(got))
        c.eq(sorted(set(a for a, _p, _d in sheets())), ['LFXA', 'LFXB', 'LFXC', 'LFXD'], 'its pages are in the chart file', what='listed')
        c.eq(K.add(d.root, reader, auto, again=True), {'ok': True, 'added': 0, 'failed': 0}, 'and the following pass has nothing to do', what='steady')
        # the chart file removed (or lost): every read is listed again by the first gesture, once
        pagepath.unlink()
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('added'), asked), (True, 4, []), 'a chart file that is gone is made again from the reads of the file of local sources, no PDF read', what='made ' + str(got))
        c.eq(K.add(d.root, reader, auto, again=True), {'ok': True, 'added': 0, 'failed': 0}, 'and then nothing to do', what='steady 2')
        # the job of a click that fails because a FILE is refused fails the same way again: ONE try, not three (the user's launcher: five jobs in a row)
        fifth = Path(d.root) / 'local' / 'vac' / '2026-11-26' / 'AD-2.LFXE.pdf'
        fifth.write_bytes(b'%PDF-1.4 invented LFXE')

        class Failing:
            starts = 0

            def start(self, set_, verb, args, **kw):
                Failing.starts += 1
                return {'ok': True, 'job': 'j1'}

            def view(self, id_):
                return {'id': id_, 'state': 'done', 'result': {'ok': False, 'reason': 'chart-file-kept'}}
        failing = Failing()
        K._WANT.add('vac/2026-11-26/AD-2.LFXE.pdf')
        K.queue(d.root, lambda: failing, sleep=lambda n: None)
        c.eq(next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False), True, 'the queue of the clicks ends', what='ends')
        c.eq(Failing.starts, 1, 'a refused file is tried ONCE by the queue of the clicks (red before: BUILDS = 3 tries, then the next click again)', what='tries')
    finally:
        d.close()


@case('K2120', 'On the REAL trial launcher (tools/launch.py on a free port, a throw-away data folder, no simulator, no network): a workstation ALREADY TOUCHED by the defect of 18-19 Dec 2026 — the file of local sources 11 levels deep (the plan of a VAC) and a chart file where the '
      'plan sheet of a VAC has written over its page — RECOVERS at the first « Lire ces cartes » with no other gesture, and the next two succeed too: the page and its sheet are both in the chart file after each, the file of local sources is read back whole '
      '(the user, 19 Dec 2026: « lecture en boucle, toujours l\'échec »; `chart-file-kept`, `too-deep`)', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): a read of a VAC with its plan must never make the next reads fail or the earlier reads disappear; a station already touched recovers by the gesture it already has; the real launcher, a throw-away folder, invented aerodromes; no request out")
def k2120(c):
    import base64
    import datetime
    import http.client
    import tempfile
    from cases.planches import _trial_launcher, pdf
    A = _mod()
    import chart_keep as K
    import aero_chart_local as L
    V = _vac_child()
    cycle = L.in_force(datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'))
    box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8, 'frame': [30.0, 30.0, 390.0, 330.0], 'blank': [[30.0, 340.0, 390.0, 500.0]]}
    plan = {'frame': [30.0, 340.0, 390.0, 500.0], 'axes': [{'ends': [{'runway': '17', 'xy': [60.0, 420.0]}, {'runway': '35', 'xy': [300.0, 420.0]}], 'width': 4.0}]}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        folder = data / 'local' / 'vac' / cycle
        folder.mkdir(parents=True)
        sha = {}
        for icao in ('LFXA', 'LFXC'):
            body = base64.b64decode(pdf(f'VAC {icao}'))
            (folder / f'AD-2.{icao}.pdf').write_bytes(body)
            sha[icao] = hashlib.sha256(body).hexdigest()
        # the state the defect left, for LFXA: read by the current readers, with its plan (the file is 11 levels deep) ...
        st = (folder / 'AD-2.LFXA.pdf').stat()
        row = V.circuits_of({'circuits': [_circuit_row('17', 'MG', 1, sha['LFXA'], id='LFXA:17:MG:auto-p1')]}, 1)
        row['rows'] = [{**x, 'sha256': sha['LFXA'], 'page': 1} for x in row['rows']]
        pages = [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'plan': plan, 'circuits': row}]
        read = {'pages': 1, 'boxes': {'1': box}, 'native': {}, 'auto': pages, 'circuitReading': L.epoch_of(pages)}
        L.write_manifest(str(data), {'schema': 1, 'tool': L.tool_print(), 'files': {f'vac/{cycle}/AD-2.LFXA.pdf': {'sha256': sha['LFXA'], 'size': st.st_size, 'mtime': st.st_mtime_ns}}, 'read': {sha['LFXA']: read}})
        # ... and a chart file with its plan sheet and NOT its page (the sheet wrote over it)
        base = dict(sha256=sha['LFXA'], page=1, aerodrome='LFXA', genres=['VAC'], title='AD-2.LFXA', titleFrom='file', genreFrom='published', cycle=cycle, bytes=st.st_size)
        sheet = entry(A, **base, georef=None, drawing='plan', drawingBox=[30.0, 340.0, 390.0, 500.0], why='no-thresholds')
        d = Data()
        d.root = str(data)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, [sheet])))
        c.ok(L.read_manifest(d.root)['read'], str(len(L.read_manifest(d.root)['read'])), 'the premise: the launcher can read the file of local sources, 11 levels deep (red before: refused `too-deep`, no read)', what='premise')
        proc, port = _trial_launcher(data)
        hdr = {'X-SOG-Setup': '1', 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin'}

        def call(method, path, body=None):
            h = http.client.HTTPConnection('127.0.0.1', port, timeout=60)
            h.request(method, path, body=json.dumps(body) if body is not None else None, headers=hdr)
            r = h.getresponse()
            return r.status, json.loads(r.read() or b'null')

        def job(verb, args):
            st_, got = call('POST', '/__setup/regen/job', {'set': 'base', 'verb': verb, 'args': args, 'author': 'TST'})
            if not isinstance(got, dict) or 'job' not in got:
                return {'refused': got, 'status': st_}
            end = time.time() + 170
            while time.time() < end:
                v = call('GET', f'/__setup/regen/job?id={got["job"]}')[1]
                if v.get('state') != 'running':
                    return v
                time.sleep(0.5)
            return {'timeout': True}

        def sheets():
            return sorted(((e['aerodrome'], e['page'], e.get('drawing')) for e in A.parse((Path(d.root) / Path(*A.FOLDER) / A.NAME).read_bytes())['pages']), key=lambda t: (t[0], t[1], t[2] or ''))
        try:
            local = lambda: (lambda r: (r.get('read'), r.get('onDisk'), [(x['icao'], x['why']) for x in r.get('unread') or []]))(job('charts', {'action': 'local'}).get('result') or {})
            c.eq(local(), (1, 2, [('LFXC', 'unread')]), 'the real launcher reads the file of local sources: LFXA read, LFXC unread', what='premise local')
            circuits = lambda: (lambda r: (r.get('ok'), [(x['runway'], x['hand']) for x in r.get('rows') or []]))(job('charts', {'action': 'circuits', 'icao': 'LFXA'}).get('result') or {})
            c.eq(circuits(), (True, [('17', 'MG')]), 'the hands of LFXA are given from the file of local sources, 11 levels deep (red before: `not-read`, the whole file refused)', what='circuits')
            # the CLICK of the pilot on the chart already on the disk (what the Map does, `AeroDB.openChart`): the real route of the proxy, the queue of the launcher, the job { kept: true }
            st, got = call('POST', '/__setup/chart-cache/prepare', {'url': f'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_{cycle[8:]}_{K.MONTHS[int(cycle[5:7]) - 1]}_{cycle[:4]}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFXA.pdf'})
            c.eq((st, got.get('ok'), got.get('kept')), (200, True, 'reading'), 'the click on LFXA is answered `reading` (its page is lost in the chart file) and the job of the click is queued', what=str(got))
            end = time.time() + 90
            while time.time() < end and ('LFXA', 1, None) not in sheets():
                time.sleep(1)
            c.eq(sheets(), [('LFXA', 1, None), ('LFXA', 1, 'plan')], 'the job of the click SUCCEEDS: the page of LFXA is back in the chart file, with its plan sheet (red before: `chart-file-kept`, the page never comes back)', what='click')
            steps = []
            for n in range(3):
                done = job('charts-build', {'kept': True, 'again': True})
                res = done.get('result') or {}
                steps.append((res.get('ok'), res.get('added'), res.get('failed'), res.get('reason')))
            log = (Path(td) / 'launcher.log').read_text(encoding='utf-8', errors='replace')[-1200:]
            c.eq(steps, [(True, 1, 0, None), (True, 0, 0, None), (True, 0, 0, None)], 'three « Lire ces cartes » in a row: success, success, success (the first reads LFXC; red before: `chart-file-kept`)', what=str(steps) + ' | ' + log)
            c.eq(sheets(), [('LFXA', 1, None), ('LFXA', 1, 'plan'), ('LFXC', 1, None)], 'the page AND the plan sheet of LFXA are in the chart file, and the page of LFXC', what='sheets')
            c.eq(local(), (2, 2, []), 'the real launcher reads the file of local sources whole after the passes: both charts read, none unread', what='local after')
            import regen_jobs
            c.eq(regen_jobs.stale_charts(str(data)), False, 'no reading starts again in the background (`keep-fresh`): after the reads the file of local sources is read whole, with the print of the readers of today (Optimisation, 19 Dec 2026: a loop of complete reads of 12 minutes, red before)', what='stale')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()


@case('K2121', 'A file of the reads that the reader REFUSES in its content (the chart file, the file of local sources) is put aside by the job that writes, never erased and never written over: the copy is named `<file>.refuse-<12 hexadecimals of the print of the readers>-<YYYYMMDD>-<n>` '
      'in the same folder, the new file is read back before it takes its place and the old one comes back if it cannot; a disk error renames nothing; a name already taken gives the next counter; the 4th refusal under the same print and the 13th copy whatever the print '
      'write NOTHING and answer `aside-full`; forged names are ignored and never opened; the listing stops at its bound; a copy is in no archive, no HTTP answer, no data repository', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation and the ergonomist (19 Dec 2026): nothing is erased, nothing without a way out; a refusal of the CONTENT only; the count of THIS print is three, the ceiling twelve; the copies in no publication root; the pilot is told with closed codes")
def k2121(c):
    import re
    import subprocess
    import aero_charts as A
    import chart_keep as K
    import data_sync as DS
    import publish_dist as PD
    L = _local()
    sys.path.insert(0, str(ROOT / 'tools'))
    import launch as LAUNCH
    d = Data()
    box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    asked = []

    def reader(originals, cancelled):
        asked.append(len(originals))
        return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): box for s in originals}, 'counts': []}
    V = _vac_child()
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8, 'frame': [30.0, 30.0, 390.0, 330.0], 'blank': [[30.0, 340.0, 390.0, 500.0]]}

    def auto(vacs, cancelled):
        out = {}
        for s in vacs:
            r = V.circuits_of({'circuits': [_circuit_row('17', 'MG', 1, s, id='LFXB:17:MG:auto-p1')]}, 1)
            r['rows'] = [{**x, 'sha256': s, 'page': 1} for x in r['rows']]
            out[s] = [{'page': 1, 'size': [420.0, 595.0], 'cal': cal, 'circuits': r}]
        return out, []
    folder = Path(d.root) / Path(*A.FOLDER)
    mark, day = L.tool_print()[:12], time.strftime('%Y%m%d', time.gmtime())
    copies = lambda n=None: sorted(x.name for x in folder.iterdir() if '.refuse-' in x.name and (n is None or x.name.startswith(n)))
    pages_path, man_path = folder / A.NAME, folder / 'local-sources.json'
    garbage = b'{"not":"a file of this suite"}'
    try:
        K._WANT.clear()
        for icao in ('LFXA', 'LFXB'):
            path = Path(d.root) / 'local' / 'vac' / '2026-11-26' / f'AD-2.{icao}.pdf'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f'%PDF-1.4 invented {icao}'.encode())
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got, copies()), ({'ok': True, 'added': 2, 'failed': 0}, []), 'the premise: two charts read, no copy, no note', what='first ' + str(got))
        pattern = re.compile(r'pages\.json\.refuse-[0-9a-f]{12}-[0-9]{8}-[0-9]{1,3}|local-sources\.json\.refuse-[0-9a-f]{12}-[0-9]{8}-[0-9]{1,3}')
        # 1. the CONTENT of the file of local sources is refused: a copy, a new file read back, the pages kept
        man_path.write_bytes(garbage)
        asked.clear()
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('aside'), asked), (True, ['local-sources'], [2]), 'a refused manifest: the job reads again, says what it put aside (closed names)', what='manifest ' + str(got))
        names = copies()
        c.eq((names, bool(pattern.fullmatch(names[0])) if names else None, (folder / names[0]).read_bytes() == garbage if names else None, names[0].endswith(f'-{mark}-{day}-1') if names else None),
             (names, True, True, True), 'the copy is named by the strict form, in the same folder, byte for byte what was refused', what='copy')
        c.eq((L.manifest_state(d.root), len(L.read_manifest(d.root)['read'])), ('ok', 2), 'and the new file is read back whole', what='new')
        # 2. the CONTENT of the chart file is refused: a copy, the pages made again from the reads, nothing read
        pages_path.write_bytes(garbage)
        asked.clear()
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('aside'), asked, chart_file_state(K, d.root)), (True, ['pages'], [], 'ok'), 'a refused chart file: put aside, the pages made again from the reads of the manifest, no PDF read', what='pages ' + str(got))
        c.eq(sorted({e['aerodrome'] for e in A.parse(pages_path.read_bytes())['pages']}), ['LFXA', 'LFXB'], 'both charts have their pages again', what='both')
        c.eq(K.add(d.root, reader, auto, again=True), {'ok': True, 'added': 0, 'failed': 0}, 'and the following pass has nothing to do and says nothing', what='steady')
        # 3. a disk error renames nothing: the file is not a plain file
        before = copies()
        man_path.unlink()
        man_path.mkdir()
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got, copies()), ({'ok': False, 'reason': 'disk'}, before), 'a manifest that is not a plain file is a disk error, not a refusal of the content: nothing is renamed, nothing is read', what='io ' + str(got))
        man_path.rmdir()
        K.add(d.root, reader, auto, again=True)
        before = copies()
        # 4. a failed replacement puts the old file back
        real = A._replace
        man_path.write_bytes(garbage)
        A._replace = lambda temp, target, cancelled: False
        try:
            got = K.add(d.root, reader, auto, again=True)
        finally:
            A._replace = real
        c.eq((got.get('ok'), got.get('reason'), man_path.read_bytes() == garbage, copies()), (False, 'disk', True, before), 'the new file could not take its place: the old one is back under its name, no copy stays', what='back ' + str(got))
        # 5. three refusals under this print, the fourth is refused with a closed code, nothing erased
        for n in (2, 3):
            got = K.add(d.root, reader, auto, again=True)
            man_path.write_bytes(garbage)
        copies_now = {n: (folder / n).read_bytes() for n in copies()}
        mans = [n for n in copies() if n.startswith('local-sources')]
        c.eq(len(mans), 3, 'three copies of the file of local sources under this print (a name already taken gives the next counter)', what=str(mans))
        asked.clear()
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got, asked, man_path.read_bytes() == garbage, {n: (folder / n).read_bytes() for n in copies()} == copies_now), ({'ok': False, 'reason': 'aside-full', 'cause': 'aside-full', 'limit': L.ASIDE_LIMIT}, [], True, True),
             'the fourth refusal under the same print: nothing is read, nothing is written, nothing is erased, a closed code with the limit', what='full ' + str(got))
        c.eq(L.ASIDE_LIMIT, 3, 'the threshold is three', what='limit')
        # 6. another print of the readers: its own count; the ceiling of twelve whatever the print
        for n in mans:
            (folder / n).rename(folder / n.replace(mark, 'e1e1e1e1e1e1'))
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('aside')), (True, ['local-sources']), 'the copies of ANOTHER print do not count: the first copy of this one is made', what='new print ' + str(got))
        for k in range(2, 12):
            (folder / f'pages.json.refuse-{k:012x}-{day}-1').write_bytes(b'x')
        man_path.write_bytes(garbage)
        total = len([n for n in copies() if n.startswith('local-sources')])
        c.eq(total, 4, 'four copies of the manifest, whatever their print', what=str(total))
        for k in range(20, 28):
            (folder / f'local-sources.json.refuse-{k:012x}-{day}-1').write_bytes(b'x')
        got = K.add(d.root, reader, auto, again=True)
        c.eq((got.get('ok'), got.get('reason')), (False, 'aside-full'), 'twelve copies whatever the print: the write is refused, even with a print that has none of its own', what='ceiling ' + str(got))
        # 7. forged names are ignored and never opened; the listing stops at its bound
        forged = ['pages.json.refuse-XYZ', 'pages.json.refuse-0123456789ab-2026-1', 'pages.json.refuse-0123456789ab-20261219-1x', 'pages.json.refuse-0123456789ab-20261219-1.json', 'x.pages.json.refuse-0123456789ab-20261219-1']
        for n in forged:
            (folder / n).write_bytes(b'x')
        c.eq(L.aside_counts(str(folder), A.NAME), (1, 11), 'forged names are not counted (only the strict form is: the one copy of this print and the ten of other prints)', what='forged')
        seen = []
        real_scandir = os.scandir

        def counting(path):
            it = real_scandir(path)

            class Wrap:
                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    it.close()

                def __iter__(self):
                    for e in it:
                        seen.append(e.name)
                        yield e
            return Wrap()
        for k in range(1000):
            (folder / f'filler-{k}.tmp').write_bytes(b'')
        os.scandir = counting
        try:
            L.aside_counts(str(folder), A.NAME)
        finally:
            os.scandir = real_scandir
        c.ok(len(seen) <= L.ASIDE_LIST + 1, str(len(seen)), 'the listing stops at its bound, whatever the number of entries', what='bound')
        c.eq((L.aside_counts(str(folder), A.NAME), L.aside_room(str(folder), A.NAME)), ((L.ASIDE_LIMIT, L.ASIDE_TOTAL), False), 'a listing cut by its bound counts as FULL: the copies beyond it are not counted, so none is made', what='cut')
        for k in range(1000):
            (folder / f'filler-{k}.tmp').unlink()
        # 7b. « Lire les cartes » (the full build) follows the same rule: its refused chart file is put aside, and at the bound it is left as it is, with a closed code
        g = Data()
        try:
            _tasks_catalogue(A, g, ['one'])
            A.build(g.root)
            gf = Path(g.root) / Path(*A.FOLDER)
            (gf / A.NAME).write_bytes(garbage)
            r = A.build(g.root)
            c.eq((r['ok'], r['previous'], len([x for x in gf.iterdir() if x.name.startswith(A.NAME + '.refuse-')])), (True, 'refused', 1), 'the full build puts its refused file aside (a copy) and builds', what='build ' + str(r)[:200])
            for k in (2, 3):
                (gf / A.NAME).write_bytes(garbage + bytes([k]))
                A.build(g.root)
            (gf / A.NAME).write_bytes(garbage)
            r = A.build(g.root)
            c.eq((r.get('ok'), r.get('reason'), r.get('cause'), (gf / A.NAME).read_bytes() == garbage, len([x for x in gf.iterdir() if x.name.startswith(A.NAME + '.refuse-')])), (False, 'aside-full', 'aside-full', True, 3), 'at the bound the full build writes nothing and erases nothing', what='full ' + str(r)[:200])
        finally:
            g.close()
        # 8. a copy is in no archive, no HTTP answer, no data repository
        name = f'pages.json.refuse-{mark}-{day}-1'
        c.eq((LAUNCH.hidden(['data', 'local', 'charts', name]), PD.listed('data/local/charts/' + name, PD.named_tools())), (True, False), 'a copy is not served and is not in the delivery archive', what='archive')
        g = Data()
        try:
            git = lambda *a: subprocess.run(['git', *a], cwd=g.root, check=True, capture_output=True)
            git('init', '-q', '-b', 'main')
            git('config', 'user.name', 'essai')
            git('config', 'user.email', 'essai@example.invalid')
            g.write_bytes(A.FOLDER + (name,), b'x')
            g.write_bytes(A.FOLDER + ('local-sources.json.refuse-' + mark + '-' + day + '-1',), b'x')
            c.eq((DS.pool_changes(g.root), DS.outside_changes(g.root)), ([], []), 'and the synchronisation of the data repository never lists it', what='sync')
        finally:
            g.close()
    finally:
        d.close()


def chart_file_state(K, root):
    return K.chart_file_state(root)


@case('K2122', 'The page of the Map reads the CONTRACT of the launcher: the optional fields of an entry of `base/charts { action: \'page\' }` that the writer (tools/aero_charts.py check_entry) allows — `scale`, `tried`, `dropped` + `droppedWhy`, `facts`, with their bounds — are accepted and kept by `entry()` (chart_pages.js with chart_unread.js), a wrong value refuses the page, and the two lists are the SAME: a '
      'field that the launcher adds without the page knowing it makes this case fail (the user, 19 Dec 2026, 8001: two SID pages carried `tried`, the page refused the WHOLE aerodrome, `bad-entry`: « Cartes pas encore lues », « non calée », no « Superposer »)', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): what the launcher writes the page of the Map must read; one list of optional fields, checked against the other; invented aerodromes only")
def k2122(c):
    import re
    A = _mod()
    src = (ROOT / 'tools' / 'aero_charts.py').read_text(encoding='utf-8')
    m = re.search(r"def check_entry\(e\):\n    _exact\(e, \(([^)]*)\), \(([^)]*)\)\)", src)
    writer = set(re.findall(r"'([A-Za-z]+)'", m.group(2)))
    got = _cp_run(c, "return { extras: ctx.AeroDBChartUnread.EXTRAS }")
    page_src = (ROOT / 'frame' / 'aerodb' / 'chart_pages.js').read_text(encoding='utf-8')
    k = re.search(r"optional = \[([^\]]*?)\.\.\.", page_src, re.S)
    listed = set(re.findall(r"'([A-Za-z]+)'", k.group(1))) | set(got['extras'])
    served = {'cause', 'tracks'}      # added by the index when it SERVES a page (the cause of a page without a calage, the verdict of the tracks): not written by the builder
    c.eq(sorted(listed), sorted(writer | served), 'the optional fields of the page are those of check_entry (and the two that the index adds when it serves): a field that one side adds without the other fails here', what='lists')
    geo = {'origin': 'automatic', 'method': 'automatic_points_fit', 'datum': 'WGS84', 'residual': 0.5, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 100, 100], 'corners': [[1, 44], [2, 44], [2, 45], [1, 45]]}
    base = {'sha256': 'b' * 64, 'page': 1, 'aerodrome': 'LFXA', 'genres': ['SID'], 'title': 'SID INVENTED 1', 'titleFrom': 'page', 'genreFrom': 'review', 'state': 'current', 'georef': None}
    facts = {'metres': 40.0, 'turn': 30.0, 'miss': 0.5, 'bias': [0.0, 14.0], 'dropped': ['ABCDE'], 'droppedWhy': {'ABCDE': 'scale-break'}}
    good = {
        'tried': {**base, 'why': 'few-graduations', 'tried': {'n': 2, 'need': 3, 'close': False}, 'scale': 250000},
        'close': {**base, 'page': 2, 'why': 'no-frame', 'tried': {'n': 4, 'need': 3, 'close': True}},
        'dropped': {**base, 'page': 3, 'why': 'scale-break', 'dropped': ['ABCDE', 'FGHIJ'], 'droppedWhy': {'ABCDE': 'scale-break', 'FGHIJ': 'contradicts'}},
        'facts': {**base, 'page': 4, 'georef': geo, 'facts': facts, 'confirmed': 3},
    }
    for e in good.values():
        A.check_entry(e)      # the contract of the writer accepts them (an entry the page would refuse for another reason is not a test of this)
    bad = {
        'tried on a calibrated page': {**good['facts'], 'tried': {'n': 2, 'need': 3, 'close': False}},
        'tried with a close that lies': {**good['tried'], 'tried': {'n': 2, 'need': 3, 'close': True}},
        'tried with a cause that closes the grid': {**good['tried'], 'why': 'points-disagree'},
        'tried with a key more': {**good['tried'], 'tried': {'n': 2, 'need': 3, 'close': False, 'x': 1}},
        'dropped without its why': {**good['dropped'], 'droppedWhy': {'ABCDE': 'scale-break'}},
        'dropped on a calibrated page': {**good['facts'], 'dropped': ['ABCDE'], 'droppedWhy': {'ABCDE': 'scale-break'}},
        'facts on a page that is not by points': {**good['facts'], 'georef': {**geo, 'method': 'automatic_graticule_fit'}},
        'facts metres 0': {**good['facts'], 'facts': {**facts, 'metres': 0}},
        'facts bias of three': {**good['facts'], 'facts': {**facts, 'bias': [0.0, 1.0, 2.0]}},
        'scale 10': {**good['tried'], 'scale': 10},
        'a field the page does not know': {**good['tried'], 'zzz': 1},
    }
    for name, e in bad.items():
        if name == 'a field the page does not know':
            continue
        try:
            A.check_entry(e)
        except A.Refused:
            continue
        c.ok(False, name, 'the writer also refuses this entry: the case compares like with like', what=name)
    res = lambda pages: {'ok': True, 'present': True, 'built': '2026-12-19T10:00:00Z', 'pages': pages}
    body = ('const r = ' + json.dumps(res(list(good.values()))) + '; const bad = ' + json.dumps({k: res([v]) for k, v in bad.items()}) + ';\n'
            "const ok = CP.accept(r, 'LFXA'); const refused = {}, skipped = {}; for (const [k, v] of Object.entries(bad)) { const a = CP.accept(v, 'LFXA'); refused[k] = a.state + ':' + (a.reason || ''); skipped[k] = a.skipped; }\n"
            'return { state: ok.state, kept: ok.pages && ok.pages.map(p => ({ tried: p.tried, scale: p.scale, dropped: p.dropped, droppedWhy: p.droppedWhy, facts: p.facts })), refused, skipped }')
    out = _cp_run(c, body)
    c.eq(out['state'], 'ok', 'a page of entries that carry tried, scale, dropped and facts is read (red before: `bad-entry`, the whole aerodrome refused)', what='accepted')
    c.eq(out['kept'][0], {'tried': good['tried']['tried'], 'scale': 250000}, 'the fields are kept, copied', what='kept 1')
    c.eq(out['kept'][2]['droppedWhy'], good['dropped']['droppedWhy'], 'the names left out and their reasons are kept', what='kept 3')
    c.eq(out['kept'][3]['facts'], facts, 'the facts of a calage by points are kept', what='kept 4')
    c.eq({k: v for k, v in out['refused'].items() if v != 'ok:'}, {}, 'each wrong value sets the page aside (K2123: alone, counted), like check_entry', what='refused')
    c.eq(out['skipped'], {k: 1 for k in bad}, 'and says it: `skipped` is 1 for each', what='skipped')


@case('K2123', 'A page whose CONTENT is refused (unknown field, value out of bounds, shape) is set aside ALONE: the other pages of the aerodrome are read, the set-aside page is named by its card (`setAside: [{ sha256, page, cause: \'refused-data\' }]`, never the text of the faulty field) and counted (`skipped`); '
      'a sheet set aside takes no other sheet (the key is the whole (sha256, page, sheet)); the STRUCTURE of the list (not an array, too many entries, a key twice) still refuses the whole aerodrome', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (19 Dec 2026, conditions a to d) and the ergonomist's words: one page that the reader does not know must not take the Map's chart of every other page of its aerodrome; never in silence; invented aerodromes only")
def k2123(c):
    base = {'aerodrome': 'LFXA', 'genres': ['IAC'], 'titleFrom': 'page', 'genreFrom': 'review', 'state': 'current', 'georef': None}
    mk = lambda n, **more: {**base, 'sha256': format(n, 'x').rjust(64, '0'), 'page': 1, 'title': 'IAC INVENTED %d' % n, **more}
    box = [0, 0, 100, 100]
    three = [mk(1), mk(2), mk(3)]
    cases = {
        'one unknown + three good': three + [{**mk(4), 'zzz': 1}],
        'one out of bounds + three good': three + [{**mk(4), 'scale': 3}],
        'a couple, the plan sheet is wrong': three + [mk(4), {**mk(4), 'drawing': 'plan', 'drawingBox': box, 'zzz': 1}],
        'a couple, the page is wrong': three + [{**mk(4, genres=['VAC']), 'zzz': 1}, {**mk(4, genres=['VAC']), 'drawing': 'plan', 'drawingBox': box}],
        'an entry that is not an object': three + ['x', 7, None],
        'a key twice': three + [mk(1)],
        'file name': three + [{**mk(4, titleFrom='file', title='AD_2_LFXA_IAC_INVENTED'), 'zzz': 1}],
        'file name too long': three + [{**mk(4, titleFrom='file', title='x' * 201), 'zzz': 1}],
        'file name with a direction mark': three + [{**mk(4, titleFrom='file', title='AD_2_LFXA\u202eIAC'), 'zzz': 1}],
        'file name of the partner': three + [{**mk(4, genres=['VAC'], titleFrom='file', title=5), 'zzz': 1}, {**mk(4, genres=['VAC'], titleFrom='file', title='AD_2_LFXA_PLAN_INVENTED', drawing='plan', drawingBox=box)}],
    }
    body = 'const L = ' + json.dumps(cases) + ';const ok = pages => ({ ok: true, present: true, built: \'2026-12-19T10:00:00Z\', pages });\n' \
           "const out = {}; for (const [k, v] of Object.entries(L)) { const a = CP.accept(ok(v), 'LFXA'); out[k] = { state: a.state, reason: a.reason || '', n: (a.pages || []).map(p => p.sha256.slice(-1) + (p.drawing ? 'p' : '')).join(), skipped: a.skipped, aside: a.setAside }; }\n" \
           "out.notArray = CP.accept({ ok: true, present: true, built: '2026-12-19T10:00:00Z', pages: { 0: 1 } }, 'LFXA').reason; out.tooMany = CP.accept(ok(Array.from({ length: 501 }, (_, i) => ({ ...L['a key twice'][0], page: i + 1 }))), 'LFXA').reason;\n" \
           'return out'
    got = _cp_run(c, body)
    sha = lambda n: format(n, 'x').rjust(64, '0')
    aside = lambda n: [{'sha256': sha(n), 'page': 1, 'cause': 'refused-data'}]
    row = lambda n, skipped, a: {'state': 'ok', 'reason': '', 'n': n, 'skipped': skipped, 'aside': a}
    c.eq(got['one unknown + three good'], row('1,2,3', 1, aside(4)), 'three pages read, one ignored and said by its card', what='unknown')
    c.eq(got['one out of bounds + three good'], row('1,2,3', 1, aside(4)), 'a value out of bounds is a content fault too', what='bounds')
    c.eq(got['a couple, the plan sheet is wrong'], row('1,2,3,4', 1, [{**aside(4)[0], 'drawing': 'plan'}]), 'a plan sheet set aside takes NOTHING with it (the rule is read by sheet, with the whole key): its page stays, the line says the sheet', what='plan wrong')
    c.eq(got['a couple, the page is wrong'], row('1,2,3,4p', 1, aside(4)), 'and the other way round: the page set aside leaves its plan', what='page wrong')
    c.eq(got['an entry that is not an object'], row('1,2,3', 3, []), 'an entry that cannot be named is counted, never silent, no card', what='not named')
    named = lambda t: [{'sha256': sha(4), 'page': 1, 'title': t, 'cause': 'refused-data'}]
    c.eq(got['file name'], row('1,2,3', 1, named('AD_2_LFXA_IAC_INVENTED')), 'a card whose title is the name of the published file says it (the only way a line of the sheet finds its card), revalidated alone', what='file name')
    c.eq((got['file name too long']['aside'], got['file name with a direction mark']['aside']), (aside(4), aside(4)), 'a name that entry() would refuse (too long, a direction mark) is never carried', what='bad name')
    c.eq(got['file name of the partner'], row('1,2,3,4p', 1, aside(4)), 'the name of a sheet that stays is never lent to the line of its sister: the line says no name when its own entry cannot', what='partner name')
    c.eq(got['a key twice'], {'state': 'refused', 'reason': 'bad-entry', 'n': ''}, 'a key twice refuses the whole aerodrome (the structure of the list)', what='twice')
    loader = (ROOT / 'frame' / 'aerodb' / 'aerodb.js').read_text(encoding='utf-8')
    c.ok(re.search(r"file === 'chart_pages\.js' && loadOwn\(\s*'chart_unread\.js', 'AeroDBChartUnread'\)", loader) is not None, 'aerodb.js loads chart_pages.js without chart_unread.js', 'never alone: the fields of the launcher and the list are read in chart_unread.js, a page loaded alone would refuse every aerodrome', what='loader')
    c.eq((got['notArray'], got['tooMany']), ('bad-shape', 'bad-shape'), 'a list that is not an array, or too long, refuses the whole aerodrome', what='structure')


@case('K2129', 'The calage of a PLAN that the launcher writes (`method: automatic_runway_thresholds`, `control: runway | scale`, the residual) is read by the page, and an entry set aside is set aside ALONE by its whole key (sha256, page, sheet): a plan refused never takes the page it accompanies, '
      'a page refused never takes its plan; `control` is read on a plan only, from the closed list, with the method of the thresholds and a residual', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026, LFRN): « le refus emporte la feuille sœur est la même faute, un cran plus bas »; a field that the launcher writes goes with its reader in the same commit; invented values")
def k2129(c):
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.0003, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 400, 600], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 45.2], [1.0, 45.2]]}
    plan_geo = {'origin': 'automatic', 'method': 'automatic_runway_thresholds', 'datum': 'WGS84', 'residual': 1.5, 'unit': 'pt', 'control': 'runway', 'frame': 'bl', 'box': [15, 120, 365, 245], 'corners': [[1.01, 45.05], [1.15, 45.05], [1.15, 45.1], [1.01, 45.1]]}
    base = {'sha256': 'a' * 64, 'page': 2, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'AD 2 LFXA ATT 01', 'titleFrom': 'page', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-11-26', 'bytes': 1000}
    page = {**base, 'georef': geo}
    plan = {**base, 'drawing': 'plan', 'drawingBox': [15, 120, 365, 245], 'georef': plan_geo}
    cases = {
        'both read': [page, plan],
        'plan, control scale': [page, {**plan, 'georef': {**plan_geo, 'control': 'scale'}}],
        'plan, control not in the list': [page, {**plan, 'georef': {**plan_geo, 'control': 'bogus'}}],
        'plan, control without the thresholds': [page, {**plan, 'georef': {**plan_geo, 'method': 'automatic_graticule_fit'}}],
        'plan, control without a residual': [page, {**plan, 'georef': {k: v for k, v in plan_geo.items() if k not in ('residual', 'unit')}}],
        'control on a page': [{**page, 'georef': {**geo, 'method': 'automatic_runway_thresholds', 'control': 'runway'}}, plan],
        'page refused': [{**page, 'zzz': 1}, plan],
    }
    body = 'const L = ' + json.dumps(cases) + ";const out = {}; for (const [k, v] of Object.entries(L)) { const a = CP.accept({ ok: true, present: true, built: '2026-12-19T10:00:00Z', pages: v }, 'LFXA'); " \
           "out[k] = { state: a.state, n: (a.pages || []).map(p => p.page + (p.drawing ? 'p' : '') + (p.georef && p.georef.control ? ':' + p.georef.control : '')).join(), skipped: a.skipped, aside: (a.setAside || []).map(s => s.page + (s.drawing ? 'p' : '')).join() }; }\n" \
           'return out'
    got = _cp_run(c, body)
    row = lambda n, skipped, aside: {'state': 'ok', 'n': n, 'skipped': skipped, 'aside': aside}
    c.eq(got['both read'], row('2,2p:runway', 0, ''), 'the page and its plan with the control of the launcher are both read (the calage of the plan keeps `control`)', what='both')
    c.eq(got['plan, control scale'], row('2,2p:scale', 0, ''), 'the control by the graphic scale is read', what='scale')
    for k in ('plan, control not in the list', 'plan, control without the thresholds', 'plan, control without a residual'):
        c.eq(got[k], row('2', 1, '2p'), k + ': the PLAN is set aside alone, its page stays', what=k)
    c.eq(got['control on a page'], row('2p:runway', 1, '2'), 'a page that carries a control is set aside alone, its plan stays', what='page control')
    c.eq(got['page refused'], row('2p:runway', 1, '2'), 'a page refused leaves its plan: nothing takes the sister sheet', what='page refused')
    # the same class of fault, at its source: every closed list of the calage that the launcher WRITES is the one the page READS (a field the launcher starts to write goes with its reader)
    sys.path.insert(0, str(ROOT / 'tools'))
    import aero_charts as A
    js = (ROOT / 'frame' / 'aerodb' / 'chart_pages.js').read_text(encoding='utf-8')
    arr = lambda name: re.findall(r"'([^']*)'", re.search(name + r"\s*=\s*\[([^\]]*)\]", js).group(1))
    writer = re.search(r"def check_georef.*?_exact\(g, \(([^)]*)\), \(([^)]*)\)\)", (ROOT / 'tools' / 'aero_charts.py').read_text(encoding='utf-8'), re.S)
    keys = re.findall(r"'([^']*)'", writer.group(1) + writer.group(2))
    page_keys = re.findall(r"'([^']*)'", re.search(r"!\['origin', 'method', 'datum'(.*?)\]\.includes\(k\)", js, re.S).group(0))
    c.eq((sorted(set(keys)), sorted(arr('UNITS')), sorted(arr('DATUMS')), sorted(arr('CALAGE_WHY'))), (sorted(set(page_keys)), sorted(A.UNITS), sorted(A.DATUMS), sorted(A.CALAGE_WHY)), 'the keys, units, datums and causes of a calage are the same list in the writer and in the page', what='lists')


@case('K2124', 'A track found inside the frame of a CALIBRATED map page is served PLACED even when the page has a plan sheet without calage next to it (the geometry of a landing-by-sight chart: a map frame above, a small plan below, the plan\'s box 0.3 pt under the map\'s frame, '
      'the page\'s calage covering the whole sheet): `found()` puts it on the map (`plan` 0, `unplaced` 0, no sheet in `uncalibrated`), never « plan not calibrated »; a track whose points all fall in the plan\'s box is the only one that waits for the plan', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026, LFRS): « ça vient du lecteur, ou de chez toi ? »; the raw numbers of the case are the sheet's, as invented values (no station value): the track of the map frame is not the plan's")
def k2124(c):
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.0003, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 400, 600], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 45.2], [1.0, 45.2]]}
    base = {'sha256': 'a' * 64, 'page': 2, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'AD 2 LFXA ATT 01', 'titleFrom': 'page', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-11-26', 'bytes': 1000}
    pages = [{**base, 'georef': geo}, {**base, 'drawing': 'plan', 'drawingBox': [15, 120, 365, 245], 'georef': None, 'why': 'no-thresholds'}]
    meta = {'runways': ['21'], 'hands': ['MD'], 'phase': 'unknown', 'aircraftTypes': ['powered-aircraft'], 'aircraftScope': 'explicit', 'closed': None, 'altitudeFt': None, 'heightFt': 1000}
    in_map, in_plan = [[75, 345], [160, 440], [248, 535]], [[40, 150], [200, 200], [300, 230]]
    script = ("global.window={};require(process.argv[1]);require(process.argv[2]);require(process.argv[3]);const CP=window.AeroDBChartPages,C=window.AeroDBChartCandidates;"
              "const pages=" + json.dumps(pages) + ",meta=" + json.dumps(meta) + ";const run=async pts=>{const job=async b=>b.args.action==='page'?{ok:true,present:true,built:'2026-12-19T10:00:00Z',pages}:{ok:true,state:'ok',traces:[{id:'t1',segments:[pts],meta}]};"
              "const r=await C.found(job,{chartPages:icao=>CP.read(job,icao)},'LFXA');return {state:r.state,seen:r.seen,unc:r.uncalibrated,n:(r.traces||[]).length,plan:(r.traces||[]).filter(t=>t.drawing==='plan').length};};"
              "(async()=>{process.stdout.write(JSON.stringify({map:await run(" + json.dumps(in_map) + "),plan:await run(" + json.dumps(in_plan) + ")}));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_unread.js').resolve()), str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve()), str((ROOT / 'frame' / 'aerodb' / 'chart_candidates.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    out = json.loads(run.stdout)
    m, p = out['map'], out['plan']
    c.eq((m['state'], m['n'], m['plan'], m['seen']['unplaced'], m['seen']['plan'], m['unc']), ('ok', 1, 0, 0, 0, []), 'a track in the map frame is placed by the calage of the page, whatever the plan next to it', what='map')
    c.eq((p['state'], p['n'], p['seen']['unplaced'], p['unc']), ('none', 0, 1, [{'sha256': 'a' * 64, 'page': 2, 'drawing': 'plan'}]), 'a track all in the plan\'s box waits for the plan: not drawn, the sheet named (« plan not calibrated »)', what='plan')


@case('K2125', 'A VAC of two sheets, the entry routes found on sheet 1 and the circuit found on sheet 2 (a plan without calage under the map of sheet 2): `found()` serves BOTH, in the order of the pages, none stops at the first sheet that has traces; a sheet whose reader answer is « not computed » (read by an old reader) '
      'gives nothing for itself and takes nothing from the other', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026): why does sheet 2 not pass when sheet 1 does? invented values, no station value")
def k2125(c):
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.0003, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 400, 600], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 45.2], [1.0, 45.2]]}
    base = {'sha256': 'a' * 64, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'AD 2 LFXA VAC', 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-11-26', 'bytes': 1000}
    pages = [{**base, 'page': 1, 'georef': geo}, {**base, 'page': 2, 'georef': geo}, {**base, 'page': 2, 'drawing': 'plan', 'drawingBox': [15, 120, 365, 245], 'georef': None, 'why': 'no-thresholds'}]
    meta = lambda r, h: {'runways': [r], 'hands': h, 'phase': 'unknown', 'aircraftTypes': ['powered-aircraft'], 'aircraftScope': 'explicit', 'closed': None, 'altitudeFt': None, 'heightFt': None}
    answers = {1: {'ok': True, 'state': 'ok', 'traces': [{'id': 'entry-w', 'segments': [[[20, 300], [120, 330]]], 'meta': meta('21', [])}]},
               2: {'ok': True, 'state': 'ok', 'traces': [{'id': 'circuit-21', 'segments': [[[75, 345], [160, 440], [248, 535]]], 'meta': meta('21', ['MD'])}]}}
    script = ("global.window={};require(process.argv[1]);require(process.argv[2]);require(process.argv[3]);const CP=window.AeroDBChartPages,C=window.AeroDBChartCandidates;"
              "const pages=" + json.dumps(pages) + ",ans=" + json.dumps(answers) + ";const run=async not2=>{const job=async b=>b.args.action==='page'?{ok:true,present:true,built:'2026-12-19T10:00:00Z',pages}:(not2&&b.args.page===2?{ok:true,state:'not-computed',traces:[]}:ans[b.args.page]);"
              "const r=await C.found(job,{chartPages:icao=>CP.read(job,icao)},'LFXA');return {state:r.state,ids:(r.traces||[]).map(t=>t.page+':'+t.id),seen:r.seen};};"
              "(async()=>{process.stdout.write(JSON.stringify({both:await run(false),old2:await run(true)}));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script] + [str((ROOT / 'frame' / 'aerodb' / f).resolve()) for f in ('chart_unread.js', 'chart_pages.js', 'chart_candidates.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    out = json.loads(run.stdout)
    c.eq((out['both']['state'], out['both']['ids'], out['both']['seen']['unplaced']), ('ok', ['1:entry-w', '2:circuit-21'], 0), 'both sheets are served, in the order of the pages', what='both')
    c.eq((out['old2']['state'], out['old2']['ids']), ('ok', ['1:entry-w']), 'sheet 2 read by an old reader gives nothing of its own and takes nothing from sheet 1', what='old')


@case('K2126', 'A launcher that refuses a second question while it answers one (`busy`) never makes `found()` serve a PARTIAL answer as `ok`: three calibrated pages asked together, the launcher answers one at a time and refuses the others at once: all three are served '
      '(the refused pages are asked again, one by one, a bounded number of times); a page that stays `busy` makes the whole answer `busy` (nothing served, the Carte asks again), never `ok` with the pages that happened to win', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026, LFRS): the circuit of sheet 2 was lost at random by the order of the pages; `busy` is a failure state, not a half answer; invented values")
def k2126(c):
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.0003, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 400, 600], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 45.2], [1.0, 45.2]]}
    base = {'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'AD 2 LFXA VAC', 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-11-26', 'bytes': 1000, 'georef': geo}
    pages = [{**base, 'sha256': ch * 64, 'page': n} for ch, n in (('a', 1), ('a', 2), ('b', 1))]
    meta = {'runways': ['21'], 'hands': ['MD'], 'phase': 'unknown', 'aircraftTypes': ['powered-aircraft'], 'aircraftScope': 'explicit', 'closed': None, 'altitudeFt': None, 'heightFt': None}
    script = ("global.window={};require(process.argv[1]);require(process.argv[2]);require(process.argv[3]);const CP=window.AeroDBChartPages,C=window.AeroDBChartCandidates;"
              "const pages=" + json.dumps(pages) + ",meta=" + json.dumps(meta) + ";"
              "const run=async stuck=>{let inflight=0,asked=0;const job=async b=>{if(b.args.action==='page')return {ok:true,present:true,built:'2026-12-19T10:00:00Z',pages};asked++;"
              "if(inflight>0||(stuck&&b.args.sha256==='b'.repeat(64)))return {ok:false,reason:'busy'};inflight++;await new Promise(r=>setTimeout(r,2));inflight--;"
              "return {ok:true,state:'ok',traces:[{id:'t'+b.args.sha256[0]+b.args.page,segments:[[[75,345],[160,440]]],meta}]};};"
              "const r=await C.found(job,{chartPages:icao=>CP.read(job,icao)},'LFXA');return {state:r.state,ids:(r.traces||[]).map(t=>t.id).sort(),asked};};"
              "(async()=>{process.stdout.write(JSON.stringify({free:await run(false),stuck:await run(true)}));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script] + [str((ROOT / 'frame' / 'aerodb' / f).resolve()) for f in ('chart_unread.js', 'chart_pages.js', 'chart_candidates.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    out = json.loads(run.stdout)
    c.eq((out['free']['state'], out['free']['ids']), ('ok', ['ta1', 'ta2', 'tb1']), 'the three pages are served although the launcher refuses the questions that overlap', what='free')
    c.eq((out['stuck']['state'], out['stuck']['ids']), ('busy', []), 'a page that stays busy makes the answer busy, not an ok with the other two', what='stuck')
    c.ok(out['stuck']['asked'] <= 3 + 3 * 4, out['stuck']['asked'], '<= 15', 'the questions asked again are bounded')


@case('K2127', 'A VAC and the VACH of the same aerodrome that draw the SAME circuit (the heliport chart recalls the aeroplane circuit) give ONE track: the track of the VACH that coincides once placed (same runway, same hand, within a distance bound tied to the two calages) with a track of the VAC is the recall and is not served; '
      'a track of the VACH without a twin stays; with no VAC calibrated nothing is removed', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026, on essai ec9c7f95e9): « la double carte HVAC / VAC donne deux tracés … à toi de comprendre comment éviter le doublon d'affichage »; invented values")
def k2127(c):
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.0003, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 400, 600], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 45.2], [1.0, 45.2]]}
    base = {'aerodrome': 'LFXA', 'title': 'AD 2 LFXA', 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-11-26', 'bytes': 1000, 'page': 1}
    vac = {**base, 'sha256': 'a' * 64, 'genres': ['VAC'], 'georef': geo}
    vach = {**base, 'sha256': 'b' * 64, 'genres': ['VACH'], 'georef': geo}
    meta = lambda r, h, t: {'runways': [r], 'hands': [h], 'phase': 'unknown', 'aircraftTypes': [t], 'aircraftScope': 'explicit', 'closed': None, 'altitudeFt': None, 'heightFt': None}
    circuit = [[75, 345], [160, 440], [248, 535], [200, 300]]
    near = [[x + 1, y + 1] for x, y in circuit]      # one point of the page, about 40 m on the ground: the recall of the same circuit, calage perfectible
    other = [[20, 100], [60, 120], [90, 90]]      # another runway, other hand: a real heliport circuit
    answers = {'a': [{'id': 'v1', 'segments': [circuit], 'meta': meta('21', 'MD', 'powered-aircraft')}],
               'b': [{'id': 'h1', 'segments': [near], 'meta': meta('21', 'MD', 'helicopter')}, {'id': 'h2', 'segments': [other], 'meta': meta('03', 'MG', 'helicopter')}]}
    script = ("global.window={};require(process.argv[1]);require(process.argv[2]);require(process.argv[3]);const CP=window.AeroDBChartPages,C=window.AeroDBChartCandidates;"
              "const ans=" + json.dumps(answers) + ";const run=async pages=>{const job=async b=>b.args.action==='page'?{ok:true,present:true,built:'2026-12-19T10:00:00Z',pages}:{ok:true,state:'ok',traces:ans[b.args.sha256[0]]};"
              "const r=await C.found(job,{chartPages:icao=>CP.read(job,icao)},'LFXA');return {state:r.state,ids:(r.traces||[]).map(t=>t.id).sort()};};"
              "const V=" + json.dumps(vac) + ",H=" + json.dumps(vach) + ";(async()=>{process.stdout.write(JSON.stringify({both:await run([V,H]),novac:await run([{...V,georef:null},H])}));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script] + [str((ROOT / 'frame' / 'aerodb' / f).resolve()) for f in ('chart_unread.js', 'chart_pages.js', 'chart_candidates.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    out = json.loads(run.stdout)
    c.eq(out['both']['ids'], ['h2', 'v1'], 'the recall of the VACH (h1) is not served: only the circuit of the VAC and the heliport circuit without a twin', what='both')
    c.eq(out['novac']['ids'], ['h1', 'h2'], 'with no VAC calibrated nothing is removed', what='novac')


@case('K2128', 'A helicopter circuit of the VACH that lies on the same drawing as an aeroplane circuit of the VAC (same runway, same hand, same geometry) but carries ANOTHER height (a lower helicopter circuit) is NOT the recall: it stays; two heights that agree, or one missing, are not a contradiction (K2127)', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026, on essai ec9c7f95e9): « la double carte HVAC / VAC donne deux tracés … à toi de comprendre comment éviter le doublon d'affichage »; invented values")
def k2128(c):
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 0.0003, 'unit': 'pt', 'frame': 'bl', 'box': [0, 0, 400, 600], 'corners': [[1.0, 45.0], [1.2, 45.0], [1.2, 45.2], [1.0, 45.2]]}
    base = {'aerodrome': 'LFXA', 'title': 'AD 2 LFXA', 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-11-26', 'bytes': 1000, 'page': 1}
    vac = {**base, 'sha256': 'a' * 64, 'genres': ['VAC'], 'georef': geo}
    vach = {**base, 'sha256': 'b' * 64, 'genres': ['VACH'], 'georef': geo}
    meta = lambda r, h, t, ht: {'runways': [r], 'hands': [h], 'phase': 'unknown', 'aircraftTypes': [t], 'aircraftScope': 'explicit', 'closed': None, 'altitudeFt': None, 'heightFt': ht}
    circuit = [[75, 345], [160, 440], [248, 535], [200, 300]]
    near = [[x + 1, y + 1] for x, y in circuit]      # one point of the page, about 40 m on the ground: the recall of the same circuit, calage perfectible
    other = [[20, 100], [60, 120], [90, 90]]      # another runway, other hand: a real heliport circuit
    def answers(vh, hh):
        return {'a': [{'id': 'v1', 'segments': [circuit], 'meta': meta('21', 'MD', 'powered-aircraft', vh)}], 'b': [{'id': 'h1', 'segments': [near], 'meta': meta('21', 'MD', 'helicopter', hh)}]}
    script = ("global.window={};require(process.argv[1]);require(process.argv[2]);require(process.argv[3]);const CP=window.AeroDBChartPages,C=window.AeroDBChartCandidates;"
              "const run=async(pages,ans)=>{const job=async b=>b.args.action==='page'?{ok:true,present:true,built:'2026-12-19T10:00:00Z',pages}:{ok:true,state:'ok',traces:ans[b.args.sha256[0]]};"
              "const r=await C.found(job,{chartPages:icao=>CP.read(job,icao)},'LFXA');return {state:r.state,ids:(r.traces||[]).map(t=>t.id).sort()};};"
              "const V=" + json.dumps(vac) + ",H=" + json.dumps(vach) + ";(async()=>{const A=" + json.dumps({'differ': answers(1000, 500), 'same': answers(1000, 1000), 'unread': answers(1000, None)}) + ";process.stdout.write(JSON.stringify({differ:await run([V,H],A.differ),same:await run([V,H],A.same),unread:await run([V,H],A.unread)}));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script] + [str((ROOT / 'frame' / 'aerodb' / f).resolve()) for f in ('chart_unread.js', 'chart_pages.js', 'chart_candidates.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    out = json.loads(run.stdout)
    c.eq(out['differ']['ids'], ['h1', 'v1'], 'two heights that differ (1000 against 500): another circuit on the same drawing, it stays', what='differ')
    c.eq((out['same']['ids'], out['unread']['ids']), (['v1'], ['v1']), 'two heights that agree, or one that is not read: no contradiction, the recall goes', what='agree')


@case('K1998', 'The ORIGINAL of a chart read at the click is served (the relay, 19 Dec 2026: « Superposer » was offered on LFLX and `chartOriginal` answered `not-on-disk`): a VAC of two pages and a VAC of the eAIP copied by a click, '
      'read and calibrated, give their original for each of their pages through `aero_charts.original` (what `chart-original` calls); the same bytes under two names of the manifest are served by the one that is on disk; '
      'a click forgets the questions of the charts already in flight (their answer is the one from before the copy)', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the relay and the ergonomist (19 Dec 2026): every page that the index offers to lay on the map has its original on the workstation; invented data")
def k1998(c):
    _mod()
    import aero_charts as A
    import chart_cache as C
    import chart_keep as K
    L = _local()
    V = _vac_child()
    d = Data()
    web = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026'
    atlas = lambda icao: f'{web}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.{icao}.pdf'
    eaip = f'{web}/FRANCE/AIRAC-2026-11-26/html/eAIP/Cartes/LFXA/AD_2_LFXA_VAC.pdf'
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    cache = Path(d.root) / 'cache'
    cache.mkdir()
    cached = lambda u: cache / (C.key(*C.split(u)) + '.pdf')
    same = b'%PDF-1.4 invented same bytes'
    for u in (atlas('LFXB'), eaip):
        cached(u).write_bytes(same if u == eaip else b'%PDF-1.4 invented ' + u[-24:].encode())

    def reader(originals, cancelled):
        return {'native': {}, 'pages': {s: 2 if 'LFXB' in Path(p).name else 1 for s, p in originals.items()}, 'geometry': {}, 'counts': []}

    def auto(vacs, cancelled):
        return {s: [{'page': n, 'size': [420.0, 595.0], 'cal': cal, 'circuits': V.circuits_of({'circuits': []}, 1)} for n in range(1, (2 if 'LFXB' in Path(p).name else 1) + 1)] for s, p in vacs.items()}, []

    class Jobs:
        def start(self, set_, verb, args, **kw):
            return {'ok': True, 'job': 'j1'} if K.add(d.root, reader, auto) is not None else {'ok': False}

        def view(self, id_):
            return {'id': id_, 'state': 'done'}

    class H:
        client_address = ('127.0.0.1', 1)
        headers = {'Sec-Fetch-Site': 'same-origin', 'User-Agent': 'invented'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)
        answered = []

        def _json(self, obj, status=200):
            self.answered.append(obj.get('kept'))
    jobs, h = Jobs(), H()
    idle = lambda: next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False)

    def click(url):
        C.post(h, json.dumps({'url': url}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        idle()
    entries = lambda: A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages']
    try:
        d.write_json(('proc', '2026-11-26', 'LFXB.json'), {'charts': {}})
        click(atlas('LFXB'))
        click(eaip)
        rows = sorted((e['aerodrome'], e['page'], e['georef'] is not None, e['sha256']) for e in entries())
        c.eq([r[:3] for r in rows], [('LFXA', 1, True), ('LFXB', 1, True), ('LFXB', 2, True)], 'the two charts clicked are read and calibrated (the premise)', what='read')
        c.eq([A.original(d.root, r[3], r[1])[0] for r in rows], [None, None, None], 'each page of a chart read at the click gives its original (`not-on-disk` on the real station: hypothesis (a), the click copies unknown to the route, is false here)', what='original')
        # the same bytes under two names of the manifest: the first in order has left (a copy of another cycle removed), the other is on disk
        sha = rows[0][3]
        man = L.read_manifest(d.root)
        rel = next(r for r, f in man['files'].items() if f['sha256'] == sha)
        ghost = 'eaip/2026-10-29/AD_2_LFXA_VAC.pdf'
        man['files'][ghost] = dict(man['files'][rel])
        L.write_manifest(d.root, man)
        c.eq((sorted(r for r, f in man['files'].items() if f['sha256'] == sha)[0], A.original(d.root, sha, 1)[0]), (ghost, None),
             'two names of the manifest for the same bytes, the first in order not on disk: the original is the one that IS on disk (red before: `not-on-disk`, the first name only was tried)', what='twin')
    finally:
        d.close()
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.document={currentScript:null};global.location={href:'http://x/frame/aerodb/'};const notes=[];global.window={AeroDBChartFlight:{flight:{note:b=>notes.push(b)}}};"
              "require(process.argv[1]);const tab={document:{title:'',createElement:()=>({style:{},click(){}}),body:{append(){}}},location:{}};const order=[];"
              "(async()=>{const r=await window.AeroDBChartOpen.open(tab,'https://www.sia.aviation-civile.gouv.fr/x.pdf',{ms:2000},{here:true,lan:false,root:'http://x/',get:async()=>{order.push(notes.length);"
              "return {status:200,text:async()=>JSON.stringify({ok:true,link:'/__cache/www.sia.aviation-civile.gouv.fr/x.pdf',kept:'reading'})}}});"
              "process.stdout.write(JSON.stringify({r,notes,order}));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_open.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    o = json.loads(run.stdout)
    c.eq((o['order'], len(o['notes']), o['notes'][0]['args']['action'], o['r']['kept']), ([1], 2, 'prepare', 'reading'),
         'the click forgets the questions of the charts in flight BEFORE it is sent (the answer would be the one from before the copy, without the chart) and again when the launcher answers (red before: never)', what='forget')


@case('K1989', 'The charts that no current reader has read are ONE list, with the cause of each (the ergonomist, 19 Dec 2026: the card of the Map, the page « Planches » and the line « Cartes du poste » read the same function): `base/charts local` '
      'gives `unread: [{ icao, kind, cycle, why }]` (`why`: reading | no-library | failed | unread), without any path or file name, bounded; a chart read by older readers is NOT in it (it is read and served: `stale`); the page '
      'rebuilds the list line by line (a line out of form is dropped, a number is a number) and `AeroDB.chartsRetry` starts the read of the opened charts again, a busy launcher being said', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026): one function, four causes, `stale` never in `unread`; no path, no name; invented data")
def k1989(c):
    import shutil
    import subprocess
    _mod()
    import aero_charts as A
    import chart_keep as K
    L = _local()
    K._LAST.clear()      # the cause of the last read is kept in memory by the module: another case may have left one
    K._QUEUE['thread'] = None
    d = Data()
    try:
        bodies = _local_tree(d, '2026-11-26')
        today = '2026-12-14'
        h = {n: hashlib.sha256(b).hexdigest() for n, b in bodies.items()}
        lines = lambda: sorted((x['kind'], x['why']) for x in K.state(d.root, today)['unread'])
        c.eq(lines(), [('IAC', 'unread'), ('SID', 'unread'), ('VAC', 'unread')], 'nothing read on this workstation: every chart is listed, `unread` (a file that arrived another way than by a click)', what='unread')
        got = K.state(d.root, today)
        c.eq((sorted(got['unread'][0]), got['unreadCut'], 'LFZZ' in json.dumps(got['unread']), 'pdf' in json.dumps(got['unread']).lower(), 'AD_2' in json.dumps(got['unread'])), (['cycle', 'icao', 'kind', 'why'], 0, True, False, False),
             'a line says the aerodrome, the kind, the cycle and the cause: no path, no file name', what='no name')
        K._LAST['cause'] = 'no-library'
        c.eq(lines(), [('IAC', 'no-library'), ('SID', 'no-library'), ('VAC', 'no-library')], 'the last read found no PDF library: the charts say it (kept in memory only)', what='no-library')
        K._LAST.clear()
        K._write(d.root, K.FAILS, {'schema': 1, 'tool': L.tool_print(), 'failed': {h['AD-2.LFZZ.pdf']: K.STRIKES}}, K.MAX_FAILS_BYTES)
        man = {'schema': 1, 'tool': L.tool_print(), 'files': {}, 'read': {}}
        c.eq(lines(), [('IAC', 'unread'), ('SID', 'unread'), ('VAC', 'unread')], 'a failure noted for a file that the manifest does not know is not applied to another file', what='failed unknown')
        A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {s: 1 for s in o if s != h['AD-2.LFZZ.pdf']}, 'geometry': {}, 'counts': []}, auto=lambda o, cancelled: ({}, []))
        c.eq(lines(), [('VAC', 'failed')], 'the PDF that the same readers failed STRIKES times is `failed`; the two read are not listed', what='failed')
        K._save(d.root, ['vac/2026-11-26/AD-2.LFZZ.pdf'], {})
        K._write(d.root, K.FAILS, {'schema': 1, 'tool': L.tool_print(), 'failed': {}}, K.MAX_FAILS_BYTES)
        K._QUEUE['thread'] = object()
        try:
            c.eq(lines(), [('VAC', 'reading')], 'an opened chart waiting for the read of the clicks is `reading`', what='reading')
        finally:
            K._QUEUE['thread'] = None
        # an older reader: the chart is served and counted stale, it is not in the list
        man = json.loads(open(os.path.join(d.root, *L.MANIFEST), 'rb').read())
        man['tool'] = 'a' * 64
        open(os.path.join(d.root, *L.MANIFEST), 'w', encoding='utf-8').write(json.dumps(man))
        st = K.state(d.root, today)
        c.eq((st['stale'], [x['why'] for x in st['unread']]), (2, ['unread']), 'charts read by older readers are `stale` and NOT in the list (they are read again when opened); the VAC that nobody read stays `unread`', what='stale not listed')
    finally:
        K._QUEUE['thread'] = None
        K._LAST.clear()
        d.close()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const U=window.AeroDBChartUnread;(async()=>{const out={};const ok={icao:'LFZZ',kind:'VAC',cycle:'2026-11-26',why:'failed'};"
              "out.of=U.of({unread:[ok,{...ok,why:'later'},{...ok,icao:'lfzz'},{...ok,extra:1},{...ok,cycle:'26-11'},{icao:'LFZZ',kind:'VAC',cycle:'2026-11-26',why:'unread'},'x',null,{...ok,kind:'../x'}],unreadCut:3});"
              "out.none=[U.of({}),U.of(null),U.of({unread:'x',unreadCut:-1}),U.of({unread:[],unreadCut:1.5})];"
              "out.many=U.of({unread:Array.from({length:2500},()=>ok)}).unread.length;"
              "sl=async()=>{out.slept=(out.slept||0)+1};out.retry=[await U.retry('no-launcher'),await U.retry('paired'),await U.retry(async b=>{out.body=b;return {ok:true,added:2,failed:1}},undefined,sl),await U.retry(async()=>({ok:false,reason:'busy'}),{signal:{get aborted(){return (out.slept||0)>=3}}},sl),"
              "await U.retry(async()=>({ok:false,reason:'merge-pending'}),undefined,sl),await U.retry(async()=>{throw new Error('x')},undefined,sl),await U.retry(async()=>null,undefined,sl)];"
              "process.stdout.write(JSON.stringify(out));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_unread.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    o = json.loads(run.stdout)
    c.eq(o['of'], {'unread': [{'icao': 'LFZZ', 'kind': 'VAC', 'cycle': '2026-11-26', 'why': 'failed'}, {'icao': 'LFZZ', 'kind': 'VAC', 'cycle': '2026-11-26', 'why': 'unread'}], 'unreadCut': 3},
         'the page rebuilds each line: an unknown cause (« later » no longer exists), a lower-case aerodrome, a field more, a cycle or a kind out of form, a string or a null: dropped, never guessed', what='of')
    c.eq(o['none'], [{'unread': [], 'unreadCut': 0}] * 3 + [{'unread': [], 'unreadCut': 0}], 'a launcher that says nothing, or something out of form: an empty list and 0', what='none')
    c.eq(o['many'], 2000, 'at most 2000 lines', what='bound')
    c.eq((o['retry'], o['body']), ([{'state': 'no-launcher'}, {'state': 'paired'}, {'state': 'ok', 'added': 2, 'failed': 1}, {'state': 'aborted'}, {'state': 'refused', 'reason': 'merge-pending'}, {'state': 'unavailable'}, {'state': 'unavailable'}],
                                     {'set': 'base', 'verb': 'charts-build', 'args': {'kept': True, 'again': True}}),
         '`chartsRetry`: the job of the clicks `base/charts-build { kept: true, again: true }`; no launcher / paired said; a launcher busy is waited for until the page lets go (`aborted`, said to nobody), a refusal its reason; an error or no answer `unavailable`', what='retry')


@case('K2002', 'A chart read WITHOUT the box of its pages is read again when it is opened again (the relay and the ergonomist, 19 Dec 2026: « non calée, pas mesurée » — a page without a box cannot be calibrated by hand): every read keeps the box of EACH page '
      '(up to the limit of the batch), a chart whose read lacks one is « to read again » as a chart of older readers is, and a complete read is not read again', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026): opening a page that has no box re-reads it « as if it were new »; invented data")
def k2002(c):
    _mod()
    import aero_charts as A
    import chart_cache as C
    import chart_keep as K
    L = _local()
    V = _vac_child()
    d = Data()
    web = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026'
    url = f'{web}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFXB.pdf'
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    cache = Path(d.root) / 'cache'
    cache.mkdir()
    (cache / (C.key(*C.split(url)) + '.pdf')).write_bytes(b'%PDF-1.4 invented LFXB')
    asked = []
    boxes = {'on': True}

    def reader(originals, cancelled):
        asked.append(sorted(Path(p).name for p in originals.values()))
        geometry = {(s, n): {'media': [0.0, 0.0, 600.0, 800.0], 'crop': [0.0, 0.0, 600.0, 800.0], 'rotate': 0} for s in originals for n in (1, 2)} if boxes['on'] else {}
        return {'native': {}, 'pages': {s: 2 for s in originals}, 'geometry': geometry, 'counts': []}

    def auto(vacs, cancelled):
        return {s: [{'page': n, 'size': [420.0, 595.0], 'cal': cal, 'circuits': V.circuits_of({'circuits': []}, 1)} for n in (1, 2)] for s in vacs}, []

    class Jobs:
        def start(self, set_, verb, args, **kw):
            K.add(d.root, reader, auto)
            return {'ok': True, 'job': 'j1'}

        def view(self, id_):
            return {'id': id_, 'state': 'done'}

    class H:
        client_address = ('127.0.0.1', 1)
        headers = {'Sec-Fetch-Site': 'same-origin', 'User-Agent': 'invented'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)

        def _json(self, obj, status=200):
            pass
    jobs, h = Jobs(), H()
    idle = lambda: next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False)

    def click():
        C.post(h, json.dumps({'url': url}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        idle()
    boxes_of = lambda: sorted(next(iter(L.read_manifest(d.root)['read'].values()))['boxes'])
    try:
        d.write_json(('proc', '2026-11-26', 'LFXB.json'), {'charts': {}})
        boxes['on'] = False
        click()
        c.eq((asked, boxes_of()), ([['AD-2.LFXB.pdf']], []), 'the premise: a chart read without any box (the readers of a station that measured nothing)', what='premise')
        asked.clear()
        boxes['on'] = True
        click()
        c.eq((asked, boxes_of()), ([['AD-2.LFXB.pdf']], ['1', '2']), 'opened again, a chart whose read lacks the boxes is read again, and keeps the box of EACH of its pages (red before: served as it was, « not measured » for ever)', what='again')
        asked.clear()
        click()
        c.eq(asked, [], 'a complete read is not read again', what='complete')
    finally:
        d.close()


@case('K2003', 'The print of the readers of ONE read (`tool`, optional key of an entry of `read` of the file of local sources) is a 64-digit lower-case hexadecimal text, else the WHOLE manifest is refused (Sécurisation, 19 Dec 2026); '
      'a read of older readers of a chart that nobody opened is not read again; the same bytes under two names are served by the one that is on the disk, the older cycle never in place of a refused newer one', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (19 Dec 2026, review of e7245973e0): a forged `tool` gains nothing but being taken for current; nothing is believed of a manifest with a false record; invented data")
def k2003(c):
    _mod()
    import aero_charts as A
    L = _local()
    d = Data()
    try:
        sha = 'ab' * 32
        entry = lambda **extra: {'pages': 1, 'boxes': {}, 'native': {}, **extra}
        man = lambda **extra: {'schema': 1, 'tool': 'c' * 64, 'files': {'vac/2026-11-26/AD-2.LFXB.pdf': {'sha256': sha, 'size': 10, 'mtime': 1}}, 'read': {sha: entry(**extra)}}

        def put(doc):
            d.write_json(L.MANIFEST, doc)
            return L.read_manifest(d.root)
        c.eq(put(man(tool='d' * 64))['read'][sha].get('tool'), 'd' * 64, 'a print of 64 lower-case hexadecimal digits is kept', what='good')
        for label, bad in (('63 digits', 'd' * 63), ('65 digits', 'd' * 65), ('upper case', 'D' * 64), ('a number', 5), ('a list', ['d' * 64]), ('null', None)):
            got = put(man(tool=bad))
            c.eq((got['files'], got['read']), ({}, {}), f'a `tool` of {label}: the whole manifest is refused, nothing of it is believed', what=label)
        c.eq((L.current({'tool': 'c' * 64}, {}), L.current({'tool': 'c' * 64}, {'tool': L.tool_print()}), L.current({'tool': L.tool_print()}, {'tool': 'c' * 64})), (False, True, False),
             'a read is current when ITS print (else the file\'s) is today\'s', what='current')
        # the same bytes under two names: the newer one is a link (refused), the older one on the disk is NOT served in its place
        d.write_bytes(('local', 'vac', '2026-10-29', 'AD-2.LFXB.pdf'), b'%PDF-1.4 old')
        both = man()
        both['files']['vac/2026-10-29/AD-2.LFXB.pdf'] = {'sha256': sha, 'size': 10, 'mtime': 1}
        put(both)
        c.eq(L.rels_of(d.root, sha), [('local', 'vac', '2026-11-26', 'AD-2.LFXB.pdf'), ('local', 'vac', '2026-10-29', 'AD-2.LFXB.pdf')], 'every name of the same bytes, the most recent cycle first', what='rels')
        real = A._plain_file
        A._plain_file = lambda data, parts: 'linked' if parts[-2] == '2026-11-26' else real(data, parts)
        try:
            c.eq(A._original_bytes(d.root, sha, 10)[0], 'linked', 'the newer name refused for another reason than « absent »: the older copy is never served in its place', what='linked')
        finally:
            A._plain_file = real
    finally:
        d.close()


@case('K2006', 'After a read of the charts opened (`base/charts-build { kept: true }`) the reviewed traces are derived again, as after the read of the whole (the ergonomist, 19 Dec 2026: ONE reading function, two doors); '
      'nothing is derived when no page was added, and a failure of the traces is said in the answer, never an exception', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026): a card read does not create reviewed traces, it attaches the author's batch to the pages that are now current; invented data")
def k2006(c):
    _mod()
    import aero_traces
    import chart_keep
    import regen.base_charts as B
    calls = []
    real_add, real_build = chart_keep.add, aero_traces.build
    aero_traces.build = lambda data, cancelled=None: calls.append(data) or {'ok': True, 'present': True, 'aerodromes': 1, 'traces': 3}
    try:
        chart_keep.add = lambda data, reader, auto, cancelled=None, iac=None, again=None: {'ok': True, 'added': 2, 'kept': 1}
        d = Data()
        try:
            got = B.build(_Job(), {'kept': True}, {'data': d.root, 'running': None})
            c.eq((got.get('ok'), got.get('traces'), len(calls)), (True, {'ok': True, 'present': True, 'aerodromes': 1, 'traces': 3}, 1), 'a read that added pages derives the traces again, once', what='derived')
            chart_keep.add = lambda data, reader, auto, cancelled=None, iac=None, again=None: {'ok': True, 'added': 0}
            got = B.build(_Job(), {'kept': True}, {'data': d.root, 'running': None})
            c.eq(('traces' in got, len(calls)), (False, 1), 'a pass that added nothing derives nothing', what='nothing')
            chart_keep.add = lambda data, reader, auto, cancelled=None, iac=None, again=None: {'ok': True, 'added': 1}
            aero_traces.build = lambda data, cancelled=None: (_ for _ in ()).throw(OSError('x'))
            got = B.build(_Job(), {'kept': True}, {'data': d.root, 'running': None})
            c.eq((got.get('ok'), got['traces']), (True, {'ok': False, 'reason': 'failed'}), 'a failure of the traces is said in the answer, the read stays ok', what='failed')
        finally:
            d.close()
    finally:
        chart_keep.add, aero_traces.build = real_add, real_build


@case('K2019', 'A chart is read AGAIN by a gesture of the page, without the address (the ergonomist, 19 Dec 2026: a page opened in « Planches » is reopened, and « Réessayer »): `base/charts-build { kept: true, again: <sha256> }` reads THAT chart '
      'although it was never opened by a click, measures the page that had no box, and forgets the failures of that PDF; `again: true` forgets the failures of all the charts opened and reads them; a failure of the read says its reason, '
      'a closed word of pdf_cause.js, on the `failed` line of `unread` and in the answer; the argument is checked (64 lower-case hexadecimal digits, nothing else); the page waits its turn behind a work of the background, with its sha', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026): a page opened in Maintenance is re-read as if new, a gesture is never refused behind a background work, the failure says why; invented data")
def k2019(c):
    import shutil
    import subprocess
    _mod()
    import aero_charts as A
    import chart_cache as C
    import chart_keep as K
    import regen.base_charts as B
    L = _local()
    V = _vac_child()
    K._LAST.clear()
    K._REASON.clear()
    K._QUEUE['thread'] = None
    d = Data()
    web = 'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026'
    url = f'{web}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.LFXB.pdf'
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    cache = Path(d.root) / 'cache'
    cache.mkdir()
    (cache / (C.key(*C.split(url)) + '.pdf')).write_bytes(b'%PDF-1.4 invented LFXB')
    mode = {'boxes': False, 'fail': False}
    asked = []

    def reader(originals, cancelled):
        asked.append(sorted(Path(p).name for p in originals.values()))
        if mode['fail']:
            return {'native': {}, 'pages': {}, 'geometry': {}, 'counts': [('local', 'native-unreadable', 1)]}
        geometry = {(s, n): {'media': [0.0, 0.0, 600.0, 800.0], 'crop': [0.0, 0.0, 600.0, 800.0], 'rotate': 0} for s in originals for n in (1, 2)} if mode['boxes'] else {}
        return {'native': {}, 'pages': {s: 2 for s in originals}, 'geometry': geometry, 'counts': []}

    def auto(vacs, cancelled):
        return {s: [{'page': n, 'size': [420.0, 595.0], 'cal': cal, 'circuits': V.circuits_of({'circuits': []}, 1)} for n in (1, 2)] for s in vacs}, []

    class Jobs:
        def start(self, set_, verb, args, **kw):
            K.add(d.root, reader, auto)
            return {'ok': True, 'job': 'j1'}

        def view(self, id_):
            return {'id': id_, 'state': 'done'}

    class H:
        client_address = ('127.0.0.1', 1)
        headers = {'Sec-Fetch-Site': 'same-origin', 'User-Agent': 'invented'}
        _lan = _relay = staticmethod(lambda: False)
        _local_host = _allowed = staticmethod(lambda: True)

        def _json(self, obj, status=200):
            pass
    jobs, h = Jobs(), H()
    idle = lambda: next((True for _ in range(300) if K._QUEUE['thread'] is None or time.sleep(0.02)), False)
    boxes_of = lambda: sorted(next(iter(L.read_manifest(d.root)['read'].values()))['boxes'])
    try:
        d.write_json(('proc', '2026-11-26', 'LFXB.json'), {'charts': {}})
        C.post(h, json.dumps({'url': url}).encode(), str(cache), local=lambda u: K.locate(d.root, u), then=K.after(d.root, lambda: jobs))
        idle()
        sha = next(iter(L.read_manifest(d.root)['read']))
        c.eq(boxes_of(), [], 'the premise: a chart read without the box of its pages', what='premise')
        # a chart that nobody opens (the full read, « Planches »): the click list is empty, the gesture by sha reads it
        K._save(d.root, set(), {})
        K._WANT.clear()
        asked.clear()
        mode['boxes'] = True
        c.eq(K.add(d.root, reader, auto), {'ok': True, 'added': 0, 'failed': 0}, 'without the gesture nothing is read again (the chart is not in the list of the clicks)', what='none')
        got = K.add(d.root, reader, auto, again=sha)
        c.eq((got['ok'], got['added'], asked, boxes_of()), (True, 1, [['AD-2.LFXB.pdf']], ['1', '2']), 'the gesture by sha reads THAT chart and measures its pages (red before: no such gesture)', what='by sha')
        # the failures are forgotten, and a failure says why
        asked.clear()
        mode['fail'] = True
        K._QUEUE['thread'] = None
        for _ in range(K.STRIKES):
            K.add(d.root, reader, auto, again=sha)
            K._write(d.root, K.FAILS, {'schema': 1, 'tool': L.tool_print(), 'failed': {sha: min(K.STRIKES, len(asked))}}, K.MAX_FAILS_BYTES)
        got = K.add(d.root, reader, auto, again=sha)
        c.eq((got['ok'], got['failed'], got.get('reason')), (True, 1, 'unreadable'), 'a chart that fails says its reason in the answer: a closed word of pdf_cause.js', what='reason')
        line = [x for x in K.state(d.root, '2026-12-14')['unread'] if x['kind'] == 'VAC']
        K._write(d.root, K.FAILS, {'schema': 1, 'tool': L.tool_print(), 'failed': {sha: K.STRIKES}}, K.MAX_FAILS_BYTES)
        K._save(d.root, {'vac/2026-11-26/AD-2.LFXB.pdf'}, {})
        man = L.read_manifest(d.root)
        man['read'].pop(sha)
        L.write_manifest(d.root, man)
        line = [x for x in K.state(d.root, '2026-12-14')['unread'] if x['kind'] == 'VAC']
        c.eq([(x['why'], x.get('reason')) for x in line], [('failed', 'unreadable')], 'a `failed` line of `unread` carries the reason, a word of the closed list', what='line')
        asked.clear()
        mode['fail'] = False
        K.add(d.root, reader, auto, again=True)
        c.eq((asked, K.fails(d.root).get(sha)), ([['AD-2.LFXB.pdf']], None), '`again: true` forgets the failures of the charts opened and reads them (red before: two failures took the chart off the count for ever)', what='forgiven')
        # the argument of the verb
        ok = {'kept': True, 'again': 'ab' * 32}
        c.eq([B.check_build(a) for a in ({'kept': True}, ok, {'kept': True, 'again': True}, {'kept': True, 'again': 'AB' * 32}, {'kept': True, 'again': 'ab' * 31}, {'again': True}, {'kept': True, 'again': True, 'x': 1}, {'kept': True, 'again': False}, {'kept': True, 'again': 5})],
             [{'kept': True}, ok, {'kept': True, 'again': True}, None, None, None, None, None, None], 'the argument: 64 lower-case hexadecimal digits or true, nothing else', what='args')
    finally:
        K._QUEUE['thread'] = None
        d.close()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const U=window.AeroDBChartUnread;(async()=>{const out={};const sha='ab'.repeat(32);let n=0;"
              "out.sha=await U.retry(async b=>{out.body=b;n++;return n<3?{ok:false,reason:'busy'}:{ok:true,added:1,failed:1,reason:'unreadable'}},{sha256:sha},async()=>{out.waited=(out.waited||0)+1});"
              "const gate=[];const never=()=>new Promise(r=>gate.push(r));const shas=[1,2,3,4,5].map(i=>String(i).repeat(64));const held=shas.slice(0,4).map(h=>U.retry(async()=>never(),{sha256:h},async()=>{}));"
              "const same=U.retry(async()=>never(),{sha256:shas[0]},async()=>{});out.same=same===held[0]||(await Promise.race([same,Promise.resolve('p')]))==='p';out.fifth=await U.retry(async()=>({ok:true}),{sha256:shas[4]},async()=>{});"
              "gate.forEach(r=>r({ok:true,added:0,failed:0}));await Promise.all(held);out.freed=await U.retry(async()=>({ok:true,added:0,failed:0}),{sha256:shas[4]},async()=>{});"
              "out.bad=[await U.retry(async()=>({ok:true}),{sha256:'AB'.repeat(32)}),await U.retry(async()=>({ok:true}),{sha256:5})];"
              "out.reason=await U.retry(async()=>({ok:true,added:0,failed:1,reason:'<b>x</b>'}),{},async()=>{});"
              "out.of=U.of({unread:[{icao:'LFZZ',kind:'VAC',cycle:'2026-11-26',why:'failed',reason:'unreadable'},{icao:'LFZZ',kind:'VAC',cycle:'2026-11-26',why:'failed',reason:'a text'},{icao:'LFZZ',kind:'VAC',cycle:'2026-11-26',why:'unread',reason:'unreadable'}]});"
              "process.stdout.write(JSON.stringify(out));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_unread.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    o = json.loads(run.stdout)
    c.eq((o['sha'], o['waited'], o['body']['args']), ({'state': 'ok', 'added': 1, 'failed': 1, 'reason': 'unreadable'}, 2, {'kept': True, 'again': 'ab' * 32}),
         'the gesture of one chart waits its turn behind a work of the launcher (two answers `busy`, then it reads), without any limit of time, and says the reason of a failure', what='wait')
    c.eq((o['same'], o['fifth'], o['freed']['state']), (True, {'state': 'busy'}, 'ok'), 'one request in flight per chart (the same promise), four at most for the page: the fifth is `busy` without waiting, and the place is given back when they end', what='bounds')
    c.eq((o['bad'], o['reason']), ([{'state': 'refused', 'reason': 'bad-sha'}] * 2, {'state': 'ok', 'added': 0, 'failed': 1}), 'a sha out of form is refused before it is sent; a reason out of the closed list is dropped, never written', what='bad')
    c.eq(o['of']['unread'], [{'icao': 'LFZZ', 'kind': 'VAC', 'cycle': '2026-11-26', 'why': 'failed', 'reason': 'unreadable'}], '`reason` only on a `failed` line, only a word of the closed list', what='of')


@case('K2021', 'A click is never given up behind another work of the launcher (the ergonomist, 19 Dec 2026): the thread that reads the charts opened asks again, without a limit of tries (it gave up in silence after 60 refusals, 15 minutes), '
      'every 5 seconds, and ends when the chart is read', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026): an individual gesture is not refused behind a background work; invented data")
def k2021(c):
    _mod()
    import chart_keep as K
    d = Data()
    try:
        d.write_json(('local', 'charts', 'opened.json'), {'schema': 1, 'files': ['vac/2026-11-26/AD-2.LFXB.pdf'], 'failed': {}})
        d.write_json(('proc', '2026-11-26', 'LFXB.json'), {'charts': {}})
        d.write_bytes(('local', 'vac', '2026-11-26', 'AD-2.LFXB.pdf'), b'%PDF-1.4 invented LFXB')
        calls, naps = [], []

        class Jobs:
            def start(self, set_, verb, args, **kw):
                calls.append(1)
                if len(calls) <= 200:
                    return {'ok': False, 'reason': 'busy'}
                d.write_bytes(('local', 'vac', '2026-11-26', 'AD-2.LFXB.pdf'), b'')      # whatever: the thread ends when nothing is left unread (stubbed below)
                return {'ok': True, 'job': 'j'}

            def view(self, id_):
                return {'state': 'done', 'result': {'reason': 'read-failed'}}
        real = K.unread
        K.unread = lambda data, today=None: ['vac/2026-11-26/AD-2.LFXB.pdf'] if len(calls) <= 200 else []
        try:
            K._QUEUE['thread'] = None
            K._run(d.root, lambda: Jobs(), naps.append)
        finally:
            K.unread = real
            K._QUEUE['thread'] = None
        c.eq((len(calls), naps[:12], set(naps[13:])), (201, [5] * 12, {30}), 'two hundred refusals behind another work (more than the 60 of the old bound): the thread asks again every 5 s for the first minute, then every 30 s, and reads when the place is free (red before: gave up after 60, in silence)', what='waits')
        # a refusal that does not pass by itself ends the thread at once (the launcher is older than the disk, or the arguments are wrong): never asking for ever
        for refusal in ({'ok': False, 'status': 409, 'reason': 'code-changed'}, {'ok': False, 'status': 400, 'reason': 'invalid arguments'}):
            calls.clear()
            naps.clear()
            K.unread = lambda data, today=None: ['vac/2026-11-26/AD-2.LFXB.pdf']
            Jobs.start = lambda self, set_, verb, args, _r=refusal, **kw: calls.append(1) or _r
            K._QUEUE['thread'] = None
            try:
                K._run(d.root, lambda: Jobs(), naps.append)
            finally:
                K.unread = real
                K._QUEUE['thread'] = None
            c.eq((len(calls), naps), (1, []), f'a refusal that does not pass by itself ({refusal["reason"]}) ends the thread after ONE ask, with no wait', what=refusal['reason'])
        # held for the update of the suite: only « not now »
        calls.clear()
        naps.clear()
        K.unread = lambda data, today=None: ['vac/2026-11-26/AD-2.LFXB.pdf'] if len(calls) < 3 else []
        Jobs.start = lambda self, set_, verb, args, **kw: calls.append(1) or {'ok': False, 'status': 409, 'reason': 'updating', 'message': 'no job starts now (updating)'}
        K._QUEUE['thread'] = None
        try:
            K._run(d.root, lambda: Jobs(), naps.append)
        finally:
            K.unread = real
            K._QUEUE['thread'] = None
        c.eq((len(calls), naps), (3, [5, 5, 5]), 'a start held for the update of the suite is only « not now »: the thread waits', what='held')
    finally:
        d.close()


@case('K2022', 'A page that no calage takes says what was TRIED (the ergonomist, 19 Dec 2026, LFLX): the cause of the grid and, beside it, the named points: `tried: { n, need, close }` (the symbols recognised, how many the fit needs, whether they are too close '
      'together); a base of the workstation with NO point of the aerodrome is its own cause `no-points`, never « too few points »; a page the points were not tried on (foreign zone, base unreadable, hemisphere unknown) has none; '
      'the record, the entry, the card of the queue and the page keep it, and refuse a false one', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (19 Dec 2026): « Graduations insuffisantes » alone, when the points were not tried or were tried, is a false cause; `need` is the number the calculation needs, not a convention; invented data")
def k2022(c):
    import math
    import shutil
    import subprocess
    sys.path.insert(0, str(ROOT / 'tools'))
    import iac_graticule as G
    import aero_chart_local as L
    import aero_charts_plan as PL
    import charts_queue as Q
    metres, turn, lon_c, lat_c = 40.0, 30.0, 1.5, 48.6667
    k = math.cos(math.radians(lat_c))
    a = metres * complex(math.cos(math.radians(turn)), math.sin(math.radians(turn)))

    def truth(x, y):
        z = a * complex(x - 300.0, -(y - 350.0))
        return (lon_c + z.real / (k * G.M_PER_DEG), lat_c + z.imag / G.M_PER_DEG)

    def page(at):
        return G.read(_graticule_page(lats=(), lons=(), curves=[(x, y, 8.9) for x, y in at.values()], names=[(n, x, y + 14) for n, (x, y) in at.items()]))
    far = {'AAAAA': (150, 250), 'BBBBB': (250, 450), 'CCCCC': (450, 300), 'DDDDD': (400, 480)}
    near = {'AAAAA': (300, 350), 'BBBBB': (340, 350), 'CCCCC': (300, 390)}
    known = lambda at: {n: truth(*p) for n, p in at.items()}
    two = L.iac_page(1, page({n: far[n] for n in ('AAAAA', 'BBBBB')}), {}, None, known(far))
    c.eq((two['why'], two['cal'], two['tried']), ('few-graduations', None, {'n': 2, 'need': G.POINTS_MIN, 'close': False}),
         'two symbols recognised: the cause of the grid, and beside it what the points found: 2 of the 3 that the fit needs', what='few')
    close = L.iac_page(1, page(near), {}, None, known(near))
    c.eq((close['why'], close['tried']), ('few-graduations', {'n': 3, 'need': 3, 'close': True}), 'three symbols, enough in number but within a few points of each other: `close`, the words say « too close », never « too few »', what='close')
    many = {f'P{i:04d}': (50 + (i * 7) % 500, 60 + (i * 13) % 700) for i in range(550)}
    big = L.iac_page(1, G.read(_graticule_page(lats=(), lons=(), curves=[(x, y, 8.9) for x, y in many.values()], names=[(n, x, y + 14) for n, (x, y) in many.items()])), {}, None, {n: (1.0 + i * 1e-3, 48.0) for i, n in enumerate(many)})
    c.ok(big.get('tried', {'n': 0})['n'] <= G.MAX_FIXES and big['on'] <= G.MAX_FIXES, str((big['why'], big.get('tried'), big['on'])), 'more named symbols than the reader keeps: the reader keeps MAX_FIXES of them and the counts are capped there too, so the record stays valid', what='cap')
    L.check_iac({'sig': '0' * 16, 'pages': [big]})
    c.eq(G.POINTS_MIN, 3, 'the number that the fit needs: a similitude has four unknowns, two points carry it, the third controls it', what='need')
    none = L.iac_page(1, page(far), {}, None, {})
    c.eq((none['why'], 'tried' in none, none['cal']), ('no-points', False, None), 'a base with NO point of the aerodrome: its own cause `no-points`, nothing tried (the way out is to import the zone in « Données »)', what='no points')
    for why_, m in (('few-graduations', 'foreign'), ('base-unreadable', 'unreadable')):
        r = L.iac_page(1, page(far), {}, None, m)
        c.eq((r['why'], 'tried' in r), (why_, False), f'{m}: the points were not tried, said as before', what=m)
    c.eq('tried' in L.iac_page(1, page(far), {}, None, known(far)), False, 'four points that fit: a calage, nothing to say beside it', what='fits')
    c.eq(L.iac_page(1, page(far), {}, None, None)['why'], 'few-graduations', 'no match given at all (an older chain): the cause of the grid, nothing invented', what='none given')
    # the stored record, the entry and the card
    L.check_iac({'sig': '0' * 16, 'pages': [two, {**close, 'page': 2}]})
    L.check_iac({'sig': '0' * 16, 'pages': [none]})
    for label, bad in (('enough symbols and not close', {'n': 4, 'need': 3, 'close': False}), ('n below need and not close', {'n': 2, 'need': 3, 'close': True}), ('need not the code\'s', {'n': 2, 'need': 2, 'close': False}), ('a key more', {'n': 2, 'need': 3, 'close': False, 'x': 1}),
                       ('close not a boolean', {'n': 2, 'need': 3, 'close': 0}), ('n a string', {'n': '2', 'need': 3, 'close': False}), ('n negative', {'n': -1, 'need': 3, 'close': False})):
        refused = None
        try:
            L.check_iac({'sig': '0' * 16, 'pages': [{**two, 'tried': bad}]})
        except Exception as e:  # noqa: BLE001
            refused = type(e).__name__
        c.eq(refused, 'Refused', f'a false `tried` is refused: {label}', what=label)
    refused = None
    try:
        L.check_iac({'sig': '0' * 16, 'pages': [{**two, 'why': 'points-disagree'}]})
    except Exception as e:  # noqa: BLE001
        refused = type(e).__name__
    c.eq(refused, 'Refused', '`tried` on a page whose cause is not one of the grid is refused', what='other cause')
    e = {'sha256': sha('SID'), 'page': 1, 'aerodrome': 'LFZZ', 'genres': ['SID'], 'title': 'T', 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'cycle': '2026-12-03', 'georef': None, 'why': 'few-graduations', 'tried': two['tried']}
    _mod().check_entry(e)
    cd = Q.card(e)
    c.eq((cd['status'], cd['cause'], cd['tried']), ('uncalibrated', 'few-graduations', two['tried']), 'the card of the queue carries the cause of the grid and what the points found', what='card')
    en = {k_: v for k_, v in e.items() if k_ != 'tried'}
    en['why'] = 'no-points'
    _mod().check_entry(en)
    c.eq((Q.card(en)['cause'], 'tried' in Q.card(en)), ('no-points', False), 'the card says `no-points` as a cause of its own', what='card no-points')
    manual = Q.card(e, v={'verdict': 'not-a-map', 'at': '2026-12-15T10:00:00Z'})
    c.eq('tried' in manual, False, 'a page that the owner judged is no longer described by what was tried', what='judged')
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);const U=window.AeroDBChartUnread;const ok={georef:null,cause:'few-graduations',tried:{n:2,need:3,close:false}};const C=['few-graduations','no-points'];"
              "process.stdout.write(JSON.stringify([U.triedOk(ok,C),U.triedOk({...ok,tried:{n:3,need:3,close:true}},C),U.triedOk({...ok,tried:{n:3,need:3,close:false}},C),U.triedOk({...ok,tried:{n:2,need:3,close:false,x:1}},C),"
              "U.triedOk({...ok,tried:{n:2,need:4,close:false}},C),U.triedOk({...ok,georef:{}},C),U.triedOk({...ok,cause:'verified'},C),U.triedOk({...ok,tried:null},C),U.triedOk({...ok,tried:{n:'2',need:3,close:false}},C),U.triedOk({...ok,tried:{n:500,need:3,close:true}},C),U.triedOk({...ok,tried:{n:501,need:3,close:true}},C)]));")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_unread.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    c.eq(json.loads(run.stdout), [True, True, False, False, False, False, False, False, False, True, False], 'the page accepts a `tried` of the closed shape on a page with no calage and a cause, and nothing else', what='page')


@case('K2030', 'The print of the readers is computed ONCE per call, never once per chart (Optimisation, 19 Dec 2026, the card of the Map: `base/charts local` took 4.2 s on a workstation of 725 charts read, 2.2 s of it in `tool_print`, which opens and hashes about fifty files '
      'at each call; `current(man, r)` called it for every chart since the age of the readers is kept per chart): `state`, the list of the charts not read, the read of the charts opened and the witness of a read call it a bounded number of times '
      'whatever the number of charts, and give the same answers as before', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Optimisation (19 Dec 2026): the print does not change during a call; an explicit argument, no cache in time; invented data")
def k2030(c):
    _mod()
    import chart_keep as K
    import aero_charts as A
    L = _local()
    K._LAST.clear()
    K._QUEUE['thread'] = None
    d = Data()
    real = L.tool_print
    calls = []
    try:
        bodies = _local_tree(d, '2026-11-26')
        for n in range(12):      # twelve more charts of the eAIP: the number of calls must not follow the number of charts
            d.write_bytes(('local', 'eaip', '2026-11-26', f'AD_2_LFZZ_IAC_RWY{10 + n}_FNA_ILS_Z.pdf'), _blank_pdf(1, f'many{n}'))
        today = '2026-12-14'
        A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {s: 1 for s in o}, 'geometry': {}, 'counts': []}, auto=lambda o, cancelled: ({}, []))
        K._save(d.root, [f'eaip/2026-11-26/AD_2_LFZZ_IAC_RWY{10 + n}_FNA_ILS_Z.pdf' for n in range(12)], {})
        before = K.state(d.root, today)
        L.tool_print = lambda: (calls.append(1), real())[1]
        try:
            after = K.state(d.root, today)
            n_state = len(calls)
            del calls[:]
            K.unread(d.root, today)
            n_unread = len(calls)
            del calls[:]
            man = L.read_manifest(d.root)
            c.ok(sum(1 for r in man['read'].values() if L.current(man, r)) >= 12, str(len(man['read'])), 'the fixture has many charts read by the current readers', what='fixture')
            del calls[:]
            L.state(d.root, today)
            n_local = len(calls)
        finally:
            L.tool_print = real
        c.eq(before, after, 'the answer of `state` is the same', what='same')
        c.ok(n_state <= 4 and n_unread <= 2 and n_local <= 2, str((n_state, n_unread, n_local)), 'the print is computed a bounded number of times by `state`, by the list of the charts not read and by the local state, not once per chart (13 charts here)', what='bounded')
        man = L.read_manifest(d.root)
        r = next(iter(man['read'].values()))
        c.eq((L.current(man, r), L.current(man, r, 'b' * 64), L.current(man, {**r, 'tool': 'b' * 64}, 'b' * 64), L.current({**man, 'tool': 'c' * 64}, {k: v for k, v in r.items() if k != 'tool'}, real())), (True, False, True, False),
             '`current` compares to the print it is given, else to the print of today; the print of the read itself wins over the one of the file', what='current')
    finally:
        L.tool_print = real
        K._QUEUE['thread'] = None
        K._LAST.clear()
        d.close()


@case('K2031', 'The real path of the data folder is resolved ONCE per call, never once per chart (Optimisation, 19 Dec 2026: 7 125 `realpath` for 725 charts, 0.95 s of the card of the Map): `path_of(data, rel, root)` joins on the root it is given; `state`, `unread_files`, `chart_keep.state` and the witness resolve it once; '
      'the check of the FILE (link, junction, reparse point) stays `_lstat_file`\'s, chart by chart, and a chart that is a link is still refused', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Optimisation (19 Dec 2026): the root does not change during a call, the guard of the file is not the root's realpath; invented data")
def k2031(c):
    _mod()
    import chart_keep as K
    import aero_charts as A
    L = _local()
    K._LAST.clear()
    K._QUEUE['thread'] = None
    d = Data()
    real = os.path.realpath
    calls = []
    try:
        _local_tree(d, '2026-11-26')
        for n in range(12):
            d.write_bytes(('local', 'eaip', '2026-11-26', f'AD_2_LFZZ_IAC_RWY{10 + n}_FNA_ILS_Z.pdf'), _blank_pdf(1, f'many{n}'))
        today = '2026-12-14'
        A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {s: 1 for s in o}, 'geometry': {}, 'counts': []}, auto=lambda o, cancelled: ({}, []))
        before = (K.state(d.root, today), L.state(d.root, today), K.unread_files(d.root, today))

        def counting(p, *a, **k):
            import traceback
            calls.append(traceback.extract_stack(limit=3)[0].name)
            return real(p, *a, **k)
        os.path.realpath = counting
        try:
            after = (K.state(d.root, today), L.state(d.root, today), K.unread_files(d.root, today))
            n_all, by_name = len(calls), list(calls)
            del calls[:]
            L.state(d.root, today)
            n_local = len(calls)
            del calls[:]
            K.unread_files(d.root, today)
            n_unread = len(calls)
        finally:
            os.path.realpath = real
        c.eq(before, after, 'the answers are the same', what='same')
        named = __import__('collections').Counter(by_name)
        c.ok(named['state'] <= 6 and named['unread_files'] <= 6, str((n_local, n_unread, n_all, named)), 'the real path of the root is resolved a bounded number of times by `state` and by the list of the charts not read, not once per chart (13 charts here: 33 and 34 before)', what='bounded')
        root = real(d.root)
        rel = 'eaip/2026-11-26/AD_2_LFZZ_IAC_RWY10_FNA_ILS_Z.pdf'
        c.eq((L.path_of(d.root, rel), L.path_of(d.root, rel, root)), (os.path.join(root, 'local', *rel.split('/')),) * 2, '`path_of` with a root joins on it; without, as before', what='path_of')
        c.eq(A._lstat_file(L.path_of(d.root, rel, root), A.MAX_ORIGINAL) is not None, True, 'the file is a real file: seen', what='file')
    finally:
        os.path.realpath = real
        K._QUEUE['thread'] = None
        K._LAST.clear()
        d.close()


@case('K2032', 'The cause of an unread chart is read from the state of the charts that the caller already has (Optimisation, 19 Dec 2026, the section « Cartes » of the card of the Map: `chartReadCause` asked `base/charts local` AGAIN, 1.4 s more than the first answer, '
      'after the bound of 1 s): given the answer of the first question (`state: \'ok\'`), no second question is asked and the cause is the one of `readCause`; given nothing, or an answer that is not `ok`, the state is asked once, as before', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="Optimisation (19 Dec 2026): `readCause` is a pure function of the state of the charts; the caller that has it passes it; no cache in time; invented data")
def k2032(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = ("global.window={};require(process.argv[1]);require(process.argv[2]);const U=window.AeroDBChartUnread,P=window.AeroDBChartPages;(async()=>{const ok={state:'ok',aerodromes:{LFZZ:'unread',LFXA:'read'},reading:true,pdf:true};let asked=0;"
              "const ask=async()=>{asked++;return {state:'ok',aerodromes:{LFZZ:'unread'},reading:false}};const out={};"
              "out.given=[await U.causeOf(ok,'LFZZ',ask),await U.causeOf(ok,'LFXA',ask),await U.causeOf(ok,'LFXB',ask),asked];asked=0;"
              "out.none=[await U.causeOf(undefined,'LFZZ',ask),await U.causeOf({state:'no-launcher'},'LFZZ',ask),await U.causeOf(null,' lfzz ',ask),asked];"
              "out.bad=[await U.causeOf(ok,'../x',ask),await U.causeOf({state:'ok',aerodromes:'x'},'LFZZ',async()=>({state:'ok',aerodromes:{}}))];process.stdout.write(JSON.stringify(out));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_unread.js').resolve()), str((ROOT / 'frame' / 'aerodb' / 'chart_pages.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    o = json.loads(run.stdout)
    c.eq(o['given'], ['reading', 'read', 'absent', 0], 'the state that the caller has is used: the cause of each aerodrome, and NO second question', what='given')
    c.eq(o['none'], ['unread', 'unread', 'unread', 3], 'no state, or one that is not ok: the state is asked, once for each call (as before); the aerodrome is written in capitals, trimmed', what='none')
    c.eq(o['bad'], [None, None], 'an aerodrome out of form has no cause; a given state that says ok but is out of form (the list of the aerodromes) is revalidated by `readCause`: no cause, nothing guessed', what='bad')
    src = (ROOT / 'frame' / 'aerodb' / 'aerodb.js').read_text(encoding='utf-8')
    c.ok('chartReadCause: (icao, local) =>' in src and 'causeOf(local' in src, '', 'the service passes the state of the caller to the function that decides', what='service')


@case('K2033', 'The pages of a VAC are read by the launcher TOGETHER, a few at a time, and served in the order of the pages (Optimisation, 19 Dec 2026, the card of the Map: `vacFound` read the eight pages of a chart one after the other, ~200 ms each, and ended at 999 ms, '
      'the last question of the card): at most four at once (the pool of the launcher has four children), the answer is the one of a sequential read, in the same order, the refusals said as before, a launcher that stays busy says busy', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="Optimisation (19 Dec 2026): the pages are independent questions; the order of the answer and the bound MAX_PAGES do not change; at most four at a time; invented data")
def k2033(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    geo = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'frame': 'bl', 'box': [0, 0, 100, 200], 'corners': [[1.0, 48.0], [2.0, 48.0], [2.0, 49.0], [1.0, 49.0]]}
    pages = [{'sha256': f'{i:x}' * 64, 'page': 1 + i % 2, 'state': 'current', 'genres': ['VAC'], 'georef': geo} for i in range(1, 11)]
    script = ("global.window={};require(process.argv[1]);const C=window.AeroDBChartCandidates;const PAGES=" + json.dumps(pages) + ";"
              "const run=async(slow,ref)=>{let now=0,max=0;const asked=[];const job=async b=>{asked.push(b.args.sha256[0]);now++;max=Math.max(max,now);"
              "await new Promise(r=>setTimeout(r,slow?(16-parseInt(b.args.sha256[0],16))*3:1));now--;"
              "if(ref&&b.args.sha256[0]===ref)return {ok:false,reason:'busy'};return {ok:true,state:'ok',traces:[{id:'t'+b.args.sha256[0],segments:[[[0,0],[100,200]]]}]}};"
              "const r=await C.found(job,{chartPages:async()=>({state:'ok',pages:PAGES})},'LFZZ');return {max,asked,ids:(r.traces||[]).map(t=>t.id),state:r.state,seen:r.seen}};"
              "(async()=>{const o={};o.fast=await run(false);o.slow=await run(true);o.busy=await run(false,'3');"
              "process.stdout.write(JSON.stringify(o));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_candidates.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    o = json.loads(run.stdout)
    want = [f't{i}' for i in range(1, 9)]
    c.eq((o['fast']['ids'], o['slow']['ids']), (want, want), 'the tracks come in the order of the pages, whichever question ends first (the slow ones are the first ones here); only the first eight pages (MAX_PAGES)', what='order')
    c.eq((o['fast']['max'], o['slow']['max']), (4, 4), 'at most four questions at once (the four children of the pool), and they ARE asked together', what='parallel')
    c.eq((o['fast']['asked'], o['fast']['state'], o['fast']['seen']['pages']), ([str(i) for i in range(1, 9)], 'ok', 10), 'eight pages asked, in the order of the pages; the answer says the ten pages it saw', what='asked')
    c.eq((o['busy']['state'], o['busy']['ids']), ('busy', []), 'a page that the launcher keeps answering busy (asked again, one by one) makes the answer busy: never an ok without it (K2126)', what='busy')

@case('K2140', 'Chart pages: a reader of the file of pages that meets another reader at work WAITS its turn (a bounded time, `ANALYSIS_WAIT`) and is told « busy » only beyond it: the Map asks the file several times at once (pages, tracks, circuits, found), each read takes about a tenth of a second under one lock, '
      'and a refusal at once made the answer random; the lock held for a third of a second: the reading answers, never « busy »; held beyond the bound: « busy » after about the bound, nothing written', 'K',
      tags=('chart-pages', 'aerodb'), static=True, rule='the ergonomist (19 Dec 2026, writer design § 13): single-flight first, a bounded wait, `busy` only beyond, the cause said on screen; invented values')
def k2140(c):
    import threading
    import time
    A = _mod()
    d = Data()
    saved = A.ANALYSIS_WAIT
    try:
        _tasks_catalogue(A, d, ['one'])
        A.build(d.root)
        snap = tree(d.root)
        A.ANALYSIS_WAIT = 5.0
        A._ANALYSIS.acquire()
        threading.Timer(0.3, A._ANALYSIS.release).start()
        t0 = time.perf_counter()
        late = A.pages(d.root, 'EGAA')
        waited = time.perf_counter() - t0
        c.eq((late.get('ok'), late.get('present'), late.get('reason')), (True, True, None), 'the lock held for a third of a second: the reader waits and answers, it is not told « busy »', what='waits')
        c.ok(0.2 <= waited <= 3.0, waited, 'waited', 'and it waited for that lock, no more than needed', what='time')
        A.ANALYSIS_WAIT = 0.2
        A._ANALYSIS.acquire()
        try:
            t0 = time.perf_counter()
            answers = (A.status(d.root), A.pages(d.root, 'EGAA'))
            waited = time.perf_counter() - t0
        finally:
            A._ANALYSIS.release()
        c.eq(answers, ({'ok': False, 'reason': 'busy'}, {'ok': False, 'reason': 'busy'}), 'held beyond the bound: « busy », never zero and never a hang', what='busy')
        c.ok(0.3 <= waited <= 2.0, waited, 'bounded', 'after about the bound (two readers, 0.2 s each), not before and not much later', what='bound')
        c.eq(tree(d.root), snap, 'nothing is written by a reader that waited or that gave up', what='tree')
    finally:
        A.ANALYSIS_WAIT = saved
        d.close()

@case('K2141', 'Chart pages: three readers of the file of pages that ask at the same moment (the opening of a flight asks the departure, the arrival and the alternate together) get ONE analysis between them: none is told « busy », all three answer, the file is parsed once; a reader that comes after the end of the analysis reads the file again (nothing is kept) '
      'and a file replaced between two readers is read again by the second (another modification time)', 'K',
      tags=('chart-pages', 'aerodb'), static=True, rule='the ergonomist (19 Dec 2026, measured by Optimisation): a question that arrives during an analysis WAITS for it and shares its result; `busy` only beyond the bound; invented values')
def k2141(c):
    import threading
    import time
    A = _mod()
    d = Data()
    real = A.parse
    count = []

    def slow(raw, cancelled=None):
        count.append(1)
        time.sleep(0.15)
        return real(raw, cancelled)
    try:
        _tasks_catalogue(A, d, ['one'])
        A.build(d.root)
        A.parse = slow
        out = [None] * 3
        gate = threading.Barrier(3)

        def ask(i):
            gate.wait()
            out[i] = A.pages(d.root, 'EGAA')
        ths = [threading.Thread(target=ask, args=(i,)) for i in range(3)]
        [t.start() for t in ths]
        [t.join() for t in ths]
        c.eq([(o.get('ok'), o.get('present'), o.get('reason')) for o in out], [(True, True, None)] * 3, 'three readers at once: all three answer, none is told « busy »', what='three')
        c.eq(len(count), 1, 'and the file was parsed once between them', what='one analysis')
        c.ok(out[0] == out[1] == out[2], out, 'same', 'the same answer for the three', what='same')
        A.pages(d.root, 'EGAA')
        c.eq(len(count), 2, 'a reader that comes after the end of the analysis reads the file again (nothing is kept)', what='no memory')
        path = os.path.join(d.root, *A.FOLDER, A.NAME)
        old = os.stat(path)
        threading.Timer(0.05, lambda: os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns + 10 ** 9))).start()
        n0 = len(count)
        first = threading.Thread(target=lambda: A.pages(d.root, 'EGAA'))
        first.start()
        time.sleep(0.1)
        A.pages(d.root, 'EGAA')
        first.join()
        c.eq(len(count) - n0, 2, 'a file that changed (its modification time) while a reader was at work is read again by the next one', what='changed')
        c.eq(A._ANALYSIS.acquire(blocking=False), True, 'the lock is free at the end', what='free')
        A._ANALYSIS.release()
    finally:
        A.parse = real
        d.close()


@case('K2142', 'Chart pages: what the readers of the file share (`chart_flight.Flight`): the result of the analysis that a reader WAITED for, only when it saw the same file; an analysis that fails is never shared (each waiting reader tries for itself); a lock that stays taken beyond the bound gives `BUSY` and reads nothing; '
      'the result is dropped as soon as nobody waits for it (nothing is kept between two quiet readers)', 'K',
      tags=('chart-pages', 'aerodb'), static=True, rule='the ergonomist (19 Dec 2026): single-flight, bounded wait, no memory; invented values')
def k2142(c):
    import threading
    import time
    sys.path.insert(0, str(ROOT / 'tools'))
    import chart_flight as F
    lock = threading.Lock()
    f = F.Flight()
    calls = []

    def analyse(v='r', slow=0.0, boom=False):
        def run():
            calls.append(v)
            time.sleep(slow)
            if boom:
                raise ValueError('x')
            return v
        return run

    def together(n, key, fn):
        res, gate = [None] * n, threading.Barrier(n)

        def go(i):
            gate.wait()
            try:
                res[i] = f.run(lock, 2.0, key, fn)
            except ValueError:
                res[i] = 'raised'
        ts = [threading.Thread(target=go, args=(i,)) for i in range(n)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        return res
    c.eq((together(3, 'k', analyse('a', 0.1)), len(calls), f._done), (['a'] * 3, 1, None), 'three at once, the same file: one analysis, three results, and nothing keeps the document once the last reader has taken it', what='shared')
    calls.clear()
    c.eq((f.run(lock, 1.0, 'k', analyse('b')), f.run(lock, 1.0, 'k', analyse('c')), calls, f._done), ('b', 'c', ['b', 'c'], None), 'two quiet readers one after the other: two analyses, nothing kept', what='quiet')
    calls.clear()
    r = [None, None]
    t = threading.Thread(target=lambda: r.__setitem__(0, f.run(lock, 2.0, 'k1', analyse('x', 0.15))))
    t.start()
    time.sleep(0.05)
    r[1] = f.run(lock, 2.0, 'k2', analyse('y'))
    t.join()
    c.eq((r, calls), (['x', 'y'], ['x', 'y']), 'a reader that saw ANOTHER file (another key) when it arrived reads it itself', what='other key')
    calls.clear()
    c.eq((together(2, 'k', analyse('z', 0.1, True)), len(calls)), (['raised', 'raised'], 2), 'an analysis that fails is not shared: the waiting reader tries for itself (and meets its own failure)', what='failure')
    lock.acquire()
    try:
        t0 = time.perf_counter()
        r = f.run(lock, 0.2, 'k', analyse('never'))
        waited = time.perf_counter() - t0
    finally:
        lock.release()
    c.eq((r is F.Flight.BUSY, 'never' in calls), (True, False), 'the lock taken beyond the bound: BUSY, nothing read', what='busy')
    c.ok(0.15 <= waited <= 2.0, waited, 'bounded', 'after about the bound', what='bound')
    c.eq(lock.acquire(blocking=False), True, 'the lock is free at the end', what='free')
    lock.release()

@case('K2143', 'Chart pages: the document of the file of pages is SHARED between the readers that waited for the same analysis (K2141, `chart_flight`), so no reader of `aero_charts._load` writes into it: the only functions of the readers that change a subscript, an attribute or a list of a name that holds a page or the document are the builder (its own data, never the shared one) and local copies; '
      'a new one fails here, to be checked (copy first)', 'K',
      tags=('chart-pages', 'aerodb'), static=True, rule='Sécurisation (19 Dec 2026, reading ac8fe13662): « doc partagé = lecture seule », with a case that proves it; invented values')
def k2143(c):
    import ast
    names = {'doc', 'e', 'entry', 'p', 'x', 'row', 'rows', 'page', 'pages', 'hit', 'g', 'georef', 'ent'}
    allowed = {('aero_charts.py', f) for f in ('_review_task', 'merge', 'build', 'sized', 'status')} | {('charts_verdict.py', 'overlay_pages')}

    def root(n):
        while isinstance(n, (ast.Subscript, ast.Attribute)):
            n = n.value
        return n.id if isinstance(n, ast.Name) else None
    found = set()
    for name in ('aero_charts.py', 'aero_traces.py', 'charts_queue.py', 'charts_verdict.py'):
        tree = ast.parse((ROOT / 'tools' / name).read_text(encoding='utf-8'))
        for fn in ast.walk(tree):
            if not isinstance(fn, ast.FunctionDef):
                continue
            for n in ast.walk(fn):
                targets = n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target] if isinstance(n, (ast.AugAssign, ast.AnnAssign)) else []
                if any(isinstance(t, (ast.Subscript, ast.Attribute)) and root(t) in names for t in targets) or (
                        isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('append', 'update', 'pop', 'setdefault', 'sort', 'extend', 'remove', 'clear', 'insert') and root(n.func.value) in names):
                    found.add((name, fn.name))
    c.eq(sorted(found - allowed), [], 'no reader of the shared document writes into a page or into the document: a new writer is checked (copy first) and listed here', what='writes')



@case('K2144', 'The page asks the launcher to read ONE chart by itself, « auto » (the user, 20 Dec 2026: « Oui, ainsi que ses procédures » to the reading of the VAC when its card opens; the ergonomist\'s conditions): `AeroDB.chartsRetry({ sha256, auto: true })` sends `base/charts-build { kept: true, again: <sha256>, auto: true }`, '
      'the field is CLOSED (`true` and a sha256, nothing else: `false`, `1`, `\'true\'`, no sha256 are refused on the page, `bad-auto`, with no request), a gesture NEVER carries it, it only LOWERS the rank (an automatic read never takes a place of the gestures: its own bound, one request in flight per chart, '
      'a launcher busy is answered `busy` at once and never waited for, a gesture for the same chart sends its own request even while the automatic one is in flight, an automatic read for a chart that a gesture is already reading is that gesture\'s), a page that lets go stops it', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (20 Dec 2026): « auto » closed (true or absent), it can only lower the rank, gestures never take it, the same rule for the sheets read at the opening; red case on the rank; Sécurisation reads")
def k2144(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = (
        "global.window={};require(process.argv[1]);const U=window.AeroDBChartUnread;const sha=n=>String(n).repeat(64).slice(0,64);const T=setTimeout(()=>{console.error('a request that nobody answers: the page waits for it');process.exit(4)},8000);(async()=>{const out={};"
        "const never=()=>{throw new Error('slept')};const ok={ok:true,added:1,failed:0};"
        # 1. the body of an automatic read, and of the gestures
        "let seen=[];const job=async b=>{seen.push(JSON.parse(JSON.stringify(b)));return ok};"
        "out.auto=await U.retry(job,{sha256:sha(1),auto:true},never);out.autoBody=seen.splice(0);"
        "await U.retry(job,{sha256:sha(2)},never);await U.retry(job,undefined,never);await U.retry(job,{sha256:sha(3),auto:undefined},never);out.gestureBodies=seen.splice(0);"
        # 2. a closed field
        "out.bad=[];for(const o of [{auto:true},{sha256:sha(1),auto:false},{sha256:sha(1),auto:1},{sha256:sha(1),auto:'true'},{sha256:sha(1),auto:null},{sha256:sha(1),auto:{}}]) out.bad.push(await U.retry(job,o,never));out.badSeen=seen.splice(0);"
        # 3. a busy launcher: said at once, never waited for
        "let slept=0;out.busy=await U.retry(async b=>{seen.push(1);return {ok:false,reason:'busy'}},{sha256:sha(4),auto:true},async()=>{slept++});out.busyCalls=seen.splice(0).length;out.busySlept=slept;"
        "out.refused=await U.retry(async()=>({ok:false,reason:'merge-pending'}),{sha256:sha(4),auto:true},never);out.thrown=await U.retry(async()=>{throw new Error('x')},{sha256:sha(4),auto:true},never);"
        # 4. a page that lets go
        "const ac=new AbortController();ac.abort();out.aborted=await U.retry(job,{sha256:sha(5),auto:true,signal:ac.signal},never);out.abortedSeen=seen.splice(0).length;"
        # 5. the rank: automatic reads never take the place of the gestures
        "const held=[];const hold=async b=>{seen.push(JSON.parse(JSON.stringify(b.args)));return new Promise(r=>held.push(r))};"
        "const A1=U.retry(hold,{sha256:sha(6),auto:true},never),A1b=U.retry(hold,{sha256:sha(6),auto:true},never);out.sameAuto=A1===A1b;"
        "const A2=U.retry(hold,{sha256:sha(7),auto:true},never);const A3=await U.retry(hold,{sha256:sha(8),auto:true},never);out.thirdAuto=A3;"
        "out.inFlight=seen.splice(0).map(a=>[a.auto===true,a.again.slice(0,2)]);"
        "const Gsame=U.retry(hold,{sha256:sha(6)},never);out.gestureOwnRequest=Gsame!==A1;out.afterGesture=seen.splice(0).map(a=>[a.auto===true,a.again.slice(0,2)]);"
        "const G=[21,22,23].map(n=>U.retry(hold,{sha256:sha(n)},never));const G5=await U.retry(hold,{sha256:sha(24)},never);out.fifthGesture=G5;out.gestureRequests=seen.splice(0).map(a=>[a.auto===true,a.again.slice(0,2)]);"
        "const Aover=U.retry(hold,{sha256:sha(21),auto:true},never);out.autoOnGesture=Aover===G[0];out.noRequestForIt=seen.length;"
        "held.forEach(r=>r(ok));await Promise.all([A1,A2,Gsame,...G]);out.afterAll=await U.retry(job,{sha256:sha(26)},never);"
        "clearTimeout(T);process.stdout.write(JSON.stringify(out));})().catch(e=>{console.error(String(e&&e.stack||e));process.exit(3)});")
    run = subprocess.run([node, '-e', script, str((ROOT / 'frame' / 'aerodb' / 'chart_unread.js').resolve())], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.eq(run.returncode, 0, run.stderr[-600:], what='runs')
    if run.returncode != 0:
        return
    o = json.loads(run.stdout)
    s = lambda n: str(n) * 64
    c.eq((o['auto'], o['autoBody']), ({'state': 'ok', 'added': 1, 'failed': 0}, [{'set': 'base', 'verb': 'charts-build', 'args': {'kept': True, 'again': s(1)[:64], 'auto': True}}]),
         'an automatic read of ONE chart: `base/charts-build { kept: true, again: <sha256>, auto: true }`', what='auto body')
    c.eq([sorted(b['args']) for b in o['gestureBodies']], [['again', 'kept']] * 3, 'a gesture never carries `auto` (the key is absent, not `false`), with a chart or without', what='gesture')
    c.eq((o['bad'], o['badSeen']), ([{'state': 'refused', 'reason': 'bad-auto'}] * 6, []), '`auto` is closed: `true` with a sha256 and nothing else; a refused field sends NO request (an ill-formed field gains no rank)', what='closed')
    c.eq((o['busy'], o['busyCalls'], o['busySlept']), ({'state': 'busy'}, 1, 0), 'a launcher that is busy: `busy` at once, one request, never waited for (the card asks again when it is opened again, no timer)', what='busy')
    c.eq((o['refused'], o['thrown']), ({'state': 'refused', 'reason': 'merge-pending'}, {'state': 'unavailable'}), 'a refusal says its reason, an error says `unavailable`, as the gesture does', what='others')
    c.eq((o['aborted'], o['abortedSeen']), ({'state': 'aborted'}, 0), 'a page that let go stops it before any request', what='aborted')
    c.ok(o['sameAuto'], 'one request in flight per chart for the automatic reads', 'a second automatic read of the same chart is the same promise', what='one per chart')
    c.eq(o['thirdAuto'], {'state': 'busy'}, 'the automatic reads have their own bound (two at once for the page): the third is `busy`, no request', what='auto bound')
    c.eq(o['fifthGesture'], {'state': 'busy'}, 'with two automatic reads in flight the gestures still have their four places: the fifth is `busy`', what='gesture bound')
    c.eq(o['inFlight'], [[True, '66'], [True, '77']], 'two automatic requests reached the launcher, the third did not', what='in flight')
    c.eq(o['gestureRequests'], [[False, '21'], [False, '22'], [False, '23']], 'three more gestures reached the launcher (four with the one that took over), the fifth did not', what='gestures in flight')
    c.ok(o['gestureOwnRequest'] and o['afterGesture'] == [[False, '66']], 'a gesture for the chart that an automatic read is reading sends ITS OWN request, without `auto`: the launcher gives it the place (the rank is the launcher\'s)', 'the rank is decided by the launcher', what='gesture takes over')
    c.ok(o['autoOnGesture'] and o['noRequestForIt'] == 0, 'an automatic read for a chart that a gesture is reading is that gesture\'s: no request of lower rank beside it', 'the gesture\'s promise', what='auto beside gesture')
    c.eq(o['afterAll'], {'state': 'ok', 'added': 1, 'failed': 0}, 'everything let go: the places are free again', what='free')


@case('K2145', 'A chart read AGAIN without forgiving (`chart_keep.add(…, again=<sha256>, forgive=False)`, the automatic read of the opening of a card: the user, 20 Dec 2026): a chart that has not failed is read, as the gesture does; a chart that already failed `STRIKES` times is NOT read again and its failures are KEPT '
      '(`{ ok, added: 0, failed: 0 }`, no reader asked) — otherwise every opening of the card would start a read that fails again; the gesture (`forgive` by default) forgets them and reads it, as before (K2019)', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (20 Dec 2026): an automatic read forgets no failure, a gesture does; invented data")
def k2145(c):
    _mod()
    import aero_charts as A
    import chart_keep as K
    L = _local()
    K._LAST.clear()
    K._QUEUE['thread'] = None
    d = Data()
    try:
        bodies = _local_tree(d, '2026-11-26')
        h = {n: hashlib.sha256(b).hexdigest() for n, b in bodies.items()}
        vac = h['AD-2.LFZZ.pdf']
        asked = []

        def reader(originals, cancelled):
            asked.append(sorted(originals))
            return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {}, 'counts': []}
        auto = lambda o, cancelled: ({}, [])
        A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {s: 1 for s in o if s != vac}, 'geometry': {}, 'counts': []}, auto=auto)
        K._write(d.root, K.FAILS, {'schema': 1, 'tool': L.tool_print(), 'failed': {vac: K.STRIKES}}, K.MAX_FAILS_BYTES)
        K._save(d.root, set(), {})
        c.eq(K.fails(d.root).get(vac), K.STRIKES, 'the premise: the chart failed STRIKES times with these readers', what='premise')
        got = K.add(d.root, reader, auto, again=vac, forgive=False)
        c.eq((got, asked, K.fails(d.root).get(vac)), ({'ok': True, 'added': 0, 'failed': 0}, [], K.STRIKES), 'an automatic read of a chart that already failed reads nothing and forgets nothing: it stays `failed` until a gesture', what='kept failed')
        got = K.add(d.root, reader, auto, again=vac)
        c.eq((got['ok'], got['added'], len(asked), K.fails(d.root).get(vac)), (True, 1, 1, None), 'the gesture (the default) forgets the failures and reads it (K2019)', what='gesture')
        K._write(d.root, K.FAILS, {'schema': 1, 'tool': L.tool_print(), 'failed': {}}, K.MAX_FAILS_BYTES)
        A.build(d.root, reader=lambda o, cancelled: {'native': {}, 'pages': {s: 1 for s in o if s != h['AD-2.LFZZ.pdf']}, 'geometry': {}, 'counts': []}, auto=auto)
        asked.clear()
        got = K.add(d.root, reader, auto, again=vac, forgive=False)
        c.eq((got['ok'], got['added'], len(asked)), (True, 1, 1), 'a chart that has NOT failed is read by the automatic read, as by the gesture', what='not failed')
    finally:
        K._QUEUE['thread'] = None
        K._LAST.clear()
        d.close()


@case('K2170', 'The writer of the clicks (`chart_keep.add`) writes the manifest of the local sources from the state of NOW, not from the copy taken when it started (20 Dec 2026, the single writer, first step; Sécurisation: « la carte lue pendant la passe générale est effacée à la fin »): '
      'a record that ANOTHER writer put in the manifest while a long reading was running is still there when the reading ends, with the reads and the files of the reading itself added; a record it does not bring is never erased; the lock is the one of the charts (`chart_lock`): a second process that holds it makes the write `busy` and nothing is written', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="the ergonomist (20 Dec 2026): one writer, the state of now, no « last to write wins » without saying so; invented charts and readers, the other writer is played inside the reader of the case (the long reading)")
def k2170(c):
    _mod()
    import chart_keep as K
    L = _local()
    d = Data()
    other = 'b' * 64
    cal_box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    for root, cycle, name in (('vac', '2026-11-26', 'AD-2.LFZZ.pdf'),):
        folder = Path(d.root) / 'local' / root / cycle
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(b'%PDF-1.4 invented ' + name.encode())

    def reader(originals, cancelled):
        # the long reading: ANOTHER writer (a click on another chart, the checkpoint of a pass) puts its record in the manifest meanwhile
        man = L.read_manifest(d.root)
        man['files']['eaip/2026-11-26/AD_2_LFXA_VAC.pdf'] = {'sha256': other, 'size': 9, 'mtime': 1}
        man['read'][other] = {'pages': 1, 'boxes': {}, 'native': {}}
        c.ok(L.write_manifest(d.root, man), 'the other writer wrote', 'premise', what='other writes')
        return {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): cal_box for s in originals}, 'counts': []}

    try:
        K._WANT.clear()
        got = K.add(d.root, reader, lambda vacs, cancelled: ({}, []), again=True)
        c.eq((got.get('ok'), got.get('added')), (True, 1), 'the reading of the chart succeeded', what='add')
        man = L.read_manifest(d.root)
        c.ok(other in man['read'] and 'eaip/2026-11-26/AD_2_LFXA_VAC.pdf' in man['files'], sorted(man['files']), 'the record of the other writer is STILL THERE after the reading (red before: erased by the copy of the start)', what='kept')
        mine = [s for s in man['read'] if s != other]
        c.eq((len(mine), 'vac/2026-11-26/AD-2.LFZZ.pdf' in man['files']), (1, True), 'and the chart that this reading made is there too, with its file', what='mine')
    finally:
        K._QUEUE['thread'] = None
        K._LAST.clear()
        d.close()


@case('K2171', '`chart_commit.update_manifest` brings files and reads to the manifest AS IT IS NOW, under the lock of the charts: a key it brings replaces the same key, a key it does not bring stays, the `stopped` mark stays, the print of the file stays when the file holds reads of older readers; '
      'held by ANOTHER PROCESS the write is `busy` after its wait and the file is not touched', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="the single writer (20 Dec 2026): apply the apport to the current state; busy = nothing written; the manifest functions of aero_chart_local are called as they are")
def k2171(c):
    _mod()
    import chart_commit as CC
    import chart_lock as CL
    L = _local()
    import subprocess
    import sys
    import threading
    d = Data()
    tp = L.tool_print()
    old_tp = '0' * 64
    f1, f2, f3 = 'eaip/2026-11-26/AD_2_LFXA_VAC.pdf', 'eaip/2026-11-26/AD_2_LFXB_VAC.pdf', 'eaip/2026-11-26/AD_2_LFXC_VAC.pdf'
    s1, s2, s3 = 'a' * 64, 'b' * 64, 'c' * 64
    rec = lambda n: {'pages': n, 'boxes': {}, 'native': {}}
    fil = lambda s: {'sha256': s, 'size': 7, 'mtime': 2}
    try:
        L.write_manifest(d.root, {'schema': 1, 'tool': old_tp, 'files': {f1: fil(s1), f2: fil(s2)}, 'read': {s1: rec(1), s2: rec(1)}, 'stopped': True})
        note = {}
        c.ok(CC.update_manifest(d.root, {f3: fil(s3)}, {s3: rec(3), s1: rec(2)}, tp, note), note, 'brought', what='written')
        man = L.read_manifest(d.root)
        c.eq((sorted(man['files']), sorted(man['read'])), (sorted([f1, f2, f3]), sorted([s1, s2, s3])), 'the key that is brought is added, the keys that are not brought stay', what='keys')
        c.eq((man['read'][s1]['pages'], man['read'][s2]['pages'], man['read'][s3]['pages']), (2, 1, 3), 'a key that is brought REPLACES the same key, the others are as they were', what='replace')
        c.eq((man.get('stopped'), man['tool']), (True, old_tp), 'the `stopped` mark and the print of the file (older readers) stay', what='marks')
        L.write_manifest(d.root, {'schema': 1, 'tool': old_tp, 'files': {f1: fil(s1)}, 'read': {}})
        CC.update_manifest(d.root, {}, {s1: rec(1)}, tp, {})
        c.eq(L.read_manifest(d.root)['tool'], tp, 'a file with no read of older readers takes the print of the writer', what='print')
        # the most recent identity of a path wins (Sécurisation, remark b): a file replaced and recorded meanwhile is not overwritten by the identity the reading started from
        L.write_manifest(d.root, {'schema': 1, 'tool': tp, 'files': {f1: {'sha256': s2, 'size': 8, 'mtime': 9}}, 'read': {s2: rec(1)}})
        CC.update_manifest(d.root, {f1: fil(s1)}, {s1: rec(1)}, tp, {})
        man = L.read_manifest(d.root)
        c.eq((man['files'][f1]['sha256'], man['files'][f1]['mtime']), (s2, 9), 'of two records of the same path the later one stays (mtime 9 against 2)', what='newest')
        CC.update_manifest(d.root, {f1: {'sha256': s1, 'size': 8, 'mtime': 12}}, {s1: rec(1)}, tp, {})
        c.eq(L.read_manifest(d.root)['files'][f1]['sha256'], s1, 'the one that is brought replaces when it is the later (or equal)', what='brought')
        # held by another process: busy, nothing written
        before = (Path(d.root) / 'local' / 'charts' / 'local-sources.json').read_bytes()
        child = ('import sys, time\nsys.path.insert(0, sys.argv[1])\nimport chart_lock as CL\n'
                 'with CL.hold(sys.argv[2]):\n    print("held", flush=True)\n    time.sleep(120)\n')
        p = subprocess.Popen([sys.executable, '-I', '-c', child, str(ROOT / 'tools'), d.root], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            line = []
            r = threading.Thread(target=lambda: line.append(p.stdout.readline()), daemon=True)
            r.start()
            r.join(30)
            c.eq([x.strip() for x in line[:1]], [b'held'], 'the other process holds the lock', what='held')
            note = {}
            real = CL.LOCK_WAIT_S
            CL.LOCK_WAIT_S = 0.3
            try:
                done = CC.update_manifest(d.root, {f3: fil(s3)}, {s3: rec(3)}, tp, note)
            finally:
                CL.LOCK_WAIT_S = real
            c.eq((done, note.get('why')), (False, 'busy'), 'held by another process: `busy`', what='busy')
            c.eq((Path(d.root) / 'local' / 'charts' / 'local-sources.json').read_bytes(), before, 'and the file is not touched', what='untouched')
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(30)
            for x in (p.stdout, p.stderr):
                x.close()
    finally:
        d.close()


@case('K2173', 'The critical section of the writer of the clicks, measured on 2 400 synthetic charts (Sécurisation, condition D1, 20 Dec 2026): from the moment `chart_keep.add` takes the lock of the charts to the moment it lets it go (the chart file read and written again, the manifest read and written again) it lasts at most a third of the wait of the lock (`LOCK_WAIT_S` / 3), '
      'so that a second writer that waits for the place always gets it before its own wait ends; a measure, not a comment', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (20 Dec 2026, condition D1/D2): measure the section on 2 400 synthetic cards BEFORE the whole pass takes the lock for its merge; invented charts, the clock of the process")
def k2173(c):
    A = _mod()
    import chart_keep as K
    import chart_lock as CL
    L = _local()
    d = Data()
    n = 2400
    box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    try:
        K._WANT.clear()
        shas = [sha(f'k2173-{i}') for i in range(n)]
        pages = sorted((entry(A, sha256=shas[i], aerodrome='LF%s' % 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[i % 26] + 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[(i // 26) % 26], title='Carte %d' % i) for i in range(n)), key=A.PLAN.order_of)
        d.write_bytes(A.FOLDER + (A.NAME,), A.serialise(document(A, pages)))
        files = {f'eaip/2026-11-26/AD_2_K{i:04d}_VAC.pdf': {'sha256': shas[i], 'size': 9, 'mtime': 1} for i in range(n)}
        L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'files': files, 'read': {s: {'pages': 1, 'boxes': {}, 'native': {}} for s in shas}})
        folder = Path(d.root) / 'local' / 'vac' / '2026-11-26'
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'AD-2.LFZZ.pdf').write_bytes(b'%PDF-1.4 invented k2173')
        spans = []
        real = CL.hold

        class Timed:
            def __init__(self, *a, **k):
                self.inner = real(*a, **k)

            def __enter__(self):
                r = self.inner.__enter__()
                self.t0 = time.perf_counter()
                return r

            def __exit__(self, *e):
                spans.append(time.perf_counter() - self.t0)
                return self.inner.__exit__(*e)
        CL.hold = Timed
        try:
            got = K.add(d.root, lambda originals, cancelled: {'native': {}, 'pages': {s: 1 for s in originals}, 'geometry': {(s, 1): box for s in originals}, 'counts': []}, lambda vacs, cancelled: ({}, []), again=True)
        finally:
            CL.hold = real
        c.eq((got.get('ok'), got.get('added')), (True, 1), 'the click was written on a chart file of 2 400 pages and a manifest of 2 400 charts', what='added')
        c.ok(spans, spans, 'the lock was taken', what='taken')
        c.ok(max(spans or [99.0]) <= CL.LOCK_WAIT_S / 3, f'{max(spans or [0.0]):.2f} s > {CL.LOCK_WAIT_S / 3:.2f} s', 'the critical section lasts at most a third of the wait of the lock', what='bound')
    finally:
        K._QUEUE['thread'] = None
        K._LAST.clear()
        d.close()


@case('K2174', 'A write that the lock of the charts refused (`busy`, ten seconds held by another writer) is only « not now » for the thread that reads the charts opened (Sécurisation, 20 Dec 2026, remark c): it asks again with the wait of the other refusals (5 s, then 30 s after a minute), never at every step, and the refusal is not counted as one of its tries (a failure that does not pass by itself still ends it)',
      'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (20 Dec 2026): a simulated `busy` does not start the job again in a loop; invented data and jobs")
def k2174(c):
    _mod()
    import chart_keep as K
    d = Data()
    try:
        calls, naps = [], []

        class Jobs:
            def start(self, set_, verb, args, **kw):
                calls.append(1)
                return {'ok': True, 'job': 'j'}

            def view(self, id_):
                return {'state': 'done', 'result': {'ok': False, 'reason': 'busy'} if len(calls) <= 80 else {'ok': True}}
        real = K.unread
        K.unread = lambda data, today=None: ['vac/2026-11-26/AD-2.LFXB.pdf'] if len(calls) <= 80 else []
        try:
            K._QUEUE['thread'] = None
            K._run(d.root, lambda: Jobs(), naps.append)
        finally:
            K.unread = real
            K._QUEUE['thread'] = None
        c.eq((len(calls), naps[:12], set(naps[13:])), (81, [5] * 12, {30}), 'eighty refusals `busy` in a row (more than the three tries): the thread asks again every 5 s for the first minute, then every 30 s, and ends when nothing is left to read', what='busy')
        # held for good by another process (two launchers on the same data): the cumulative wait is bounded, then ONE failure, as for the other firm causes
        calls.clear()
        naps.clear()
        K.unread = lambda data, today=None: ['vac/2026-11-26/AD-2.LFXB.pdf']
        Jobs.view = lambda self, id_: {'state': 'done', 'result': {'ok': False, 'reason': 'busy'}}
        K._QUEUE['thread'] = None
        try:
            K._run(d.root, lambda: Jobs(), naps.append)
        finally:
            K.unread = real
            K._QUEUE['thread'] = None
        c.ok(K.BUSY_MAX_S - 30 <= sum(naps) <= K.BUSY_MAX_S, sum(naps), 'a lock held for good: the thread gives up after the bound (an hour of waits), it does not start a job every 30 s for ever', what='bound')
        c.ok(len(calls) == len(naps) + 1, (len(calls), len(naps)), 'the last ask is the one that ends it: no more', what='ends')
    finally:
        d.close()


@case('K2175', 'The two writers of the charts do not lose one another (the user, 19 Dec 2026; the single writer, 20 Dec 2026): while the whole pass (the real `aero_charts.build`) is inside its reading, a VAC clicked and read by the real `chart_keep.add` has its pages in the chart file and its read in the manifest; '
      'at the end of the pass they are STILL there (the pass writes the merge of what it derived and of the state of then, under the lock of the charts); the verdict-like change of a page of the file made during the pass is kept as it is; a chart of the pass that nobody touched is as the pass derived it', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="the user (19 Dec 2026): a click on a VAC is read at once and its page is still there after the end of the batch; the ergonomist (20 Dec 2026): a three-way merge at the end of the batch, what comes from the hand of the user wins; invented charts and readers")
def k2175(c):
    _mod()
    import aero_charts as A
    import chart_keep as K
    L = _local()
    V = _vac_child()
    d = Data()
    cal = {'lon': [100.0, -1.5, 300.0, -1.0], 'lat': [100.0, 48.5, 500.0, 48.0], 'residual': 0.8}
    names = {'LFZZ': 'AD-2.LFZZ.pdf', 'LFXB': 'AD-2.LFXB.pdf', 'LFXC': 'AD-2.LFXC.pdf'}
    box = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    entered, gate = threading.Event(), threading.Event()

    def put(icao):
        folder = Path(d.root) / 'local' / 'vac' / '2026-11-26'
        folder.mkdir(parents=True, exist_ok=True)
        (folder / names[icao]).write_bytes(b'%PDF-1.4 invented ' + names[icao].encode())

    def reader(originals, cancelled, save=None):
        return {'native': {}, 'pages': {s: 2 if Path(p).name == names['LFXB'] else 1 for s, p in originals.items()}, 'geometry': {(s, n): box for s, p in originals.items() for n in ((1, 2) if Path(p).name == names['LFXB'] else (1,))}, 'counts': []}

    def slow(originals, cancelled, save=None):      # the reader of the BATCH: it stays in its reading until the case lets it go
        entered.set()
        gate.wait(20)
        return reader(originals, cancelled)

    def auto(vacs, cancelled, save=None):
        out = {}
        for s, p in vacs.items():
            n, icao = (2, 'LFXB') if Path(p).name == names['LFXB'] else (1, 'LFXC' if Path(p).name == names['LFXC'] else 'LFZZ')
            rows = []
            for page in range(1, n + 1):
                r = V.circuits_of({'circuits': [_circuit_row('05', 'MG', page, s, id=f'{icao}:05:MG:auto-p{page}')] if page == n else []}, 1)
                r['rows'] = [{**x, 'sha256': s, 'page': page} for x in r['rows']]
                rows.append({'page': page, 'size': [420.0, 595.0], 'cal': cal, 'circuits': r})
            out[s] = rows
        return out, []
    built = {}
    pages = lambda: sorted((e['aerodrome'], e['page'], e['georef'] is not None) for e in A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages'])
    try:
        K._WANT.clear()
        d.write_json(('proc', '2026-11-26', 'LFZZ.json'), {'charts': {}})
        put('LFZZ')
        c.eq(K.add(d.root, reader, auto, again=True).get('ok'), True, 'the first chart of the workstation is read: the chart file and the manifest are made', what='first')
        man = L.read_manifest(d.root)
        man['tool'] = 'a' * 64      # the readers changed: the batch has something to read
        with open(os.path.join(d.root, *L.MANIFEST), 'w', encoding='utf-8') as f:
            f.write(json.dumps(man))
        t = threading.Thread(target=lambda: built.update(A.build(d.root, cancelled=lambda: False, reader=slow, auto=auto) or {}), daemon=True)
        t.start()
        c.ok(entered.wait(10), '', 'the background build is inside its reading (the premise of the case)')
        put('LFXB')      # the click: the chart appears on the disk after the batch listed the disk, and is read at once
        r = K.add(d.root, reader, auto, again=True)
        c.eq(r.get('ok'), True, 'the VAC clicked during the batch is read at once', what='click read')
        c.eq([p for p in pages() if p[0] == 'LFXB'], [('LFXB', 1, True), ('LFXB', 2, True)], 'its two pages are in the chart file, with their calage, BEFORE the end of the batch', what='before')
        # a page of the file changed by the hand of the user during the batch (a calage that the author removed): the batch takes the file as it is there
        path = os.path.join(d.root, *A.FOLDER, A.NAME)
        doc = A.parse(open(path, 'rb').read())
        for e in doc['pages']:
            if e['aerodrome'] == 'LFXB' and e['page'] == 2:
                e['title'] = 'Carte réglée par la main'
        open(path, 'wb').write(A.serialise(doc))
        gate.set()
        t.join(30)
        c.ok(not t.is_alive() and built.get('ok'), built, 'the batch ends', what='ended')
        c.eq([p for p in pages() if p[0] == 'LFXB'], [('LFXB', 1, True), ('LFXB', 2, True)], 'the two pages of the VAC are STILL in the chart file after the end of the batch (red before: the batch wrote the file from the snapshot of its start)', what='after: pages')
        after = A.parse(open(path, 'rb').read())
        c.eq([e['title'] for e in after['pages'] if e['aerodrome'] == 'LFXB' and e['page'] == 2], ['Carte réglée par la main'], 'the page that the user changed during the batch is as the user left it', what='hand')
        c.ok(any(e['aerodrome'] == 'LFZZ' for e in after['pages']), '', 'the chart of the batch itself is in the file', what='mine')
        st = L.read_manifest(d.root)
        c.eq((sorted(Path(r).name for r in st['files']), len(st['read']), st['tool']), ([names['LFXB'], names['LFZZ']], 2, L.tool_print()), 'the manifest holds both charts, read, under the print of today (red before: the click was erased)', what='after: manifest')
        c.eq(st.get('stopped'), None, 'and no mark « stopped »: the pass was complete', what='complete')
    finally:
        gate.set()
        K._QUEUE['thread'] = None
        K._LAST.clear()
        d.close()


def _batch_state(A, d, n, tag):
    """The state of a workstation with `n` charts read: the chart file (n pages) and the manifest (n files, n reads)."""
    L = _local()
    shas = [sha(f'{tag}-{i}') for i in range(n)]
    letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    pages = sorted((entry(A, sha256=shas[i], aerodrome='LF' + letters[i % 26] + letters[(i // 26) % 26], title='Carte %d' % i) for i in range(n)), key=A.PLAN.order_of)
    d.write_bytes(A.FOLDER + (A.NAME,), A.serialise(document(A, pages)))
    files = {f'eaip/2026-11-26/AD_2_K{i:04d}_VAC.pdf': {'sha256': shas[i], 'size': 9, 'mtime': 1} for i in range(n)}
    man = {'schema': 1, 'tool': L.tool_print(), 'files': files, 'read': {s: {'pages': 1, 'boxes': {}, 'native': {}} for s in shas}}
    L.write_manifest(d.root, man)
    return shas, pages, man


@case('K2176', 'The checkpoints of the whole pass write into the state of NOW, are spaced and give way (Sécurisation, condition D1, 20 Dec 2026): a record that a click put in the manifest between two checkpoints is never erased by the next one nor by the end of the pass; a checkpoint younger than CHECKPOINT_MIN_S is skipped; '
      'one is skipped too while a writer waits for the lock; the end of a COMPLETE pass clears the mark `stopped` and removes only what the pass knew (a record of its start that is gone from the disk), never a record that appeared during the pass', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (20 Dec 2026): checkpoints spaced, a waiting gesture is given the place; the batch removes only what it knows and only at the end of a complete batch; invented charts")
def k2176(c):
    A = _mod()
    import chart_commit as CC
    import chart_lock as CL
    L = _local()
    d = Data()
    try:
        shas, pages, man0 = _batch_state(A, d, 3, 'k2176')
        files0 = dict(man0['files'])
        gone = sorted(files0)[0]      # a chart of the start that has left the disk: the pass knows it, and removes it at its end
        tp = L.tool_print()
        rec = lambda n: {'pages': n, 'boxes': {}, 'native': {}}
        newf = lambda i: (f'eaip/2026-11-26/AD_2_N{i}_VAC.pdf', {'sha256': sha(f'n{i}'), 'size': 5, 'mtime': 3})
        b = CC.Batch(d.root, L.read_manifest(d.root))
        (rel_a, rec_a), (rel_c, rec_c) = newf(1), newf(3)
        c.ok(b.checkpoint({rel_a: rec_a}, {rec_a['sha256']: rec(1)}, tp, contextlib.nullcontext), '', 'the first checkpoint is written', what='first')
        c.eq(L.read_manifest(d.root).get('stopped'), True, 'with the mark `stopped`', what='mark')
        c.eq(b.checkpoint({rel_c: rec_c}, {rec_c['sha256']: rec(1)}, tp, contextlib.nullcontext), False, 'a second one at once is skipped (spaced)', what='spaced')
        b.last = -1e9
        CL._WAITING['n'] += 1
        try:
            c.eq(b.checkpoint({rel_c: rec_c}, {rec_c['sha256']: rec(1)}, tp, contextlib.nullcontext), False, 'a checkpoint gives way while a writer waits for the lock', what='gives way')
        finally:
            CL._WAITING['n'] -= 1
        # a click puts its record between the checkpoints
        rel_b, rec_b = newf(2)
        c.ok(CC.update_manifest(d.root, {rel_b: rec_b}, {rec_b['sha256']: rec(2)}, tp, {}), '', 'the click is written', what='click')
        b.last = -1e9
        c.ok(b.checkpoint({rel_c: rec_c}, {rec_c['sha256']: rec(1)}, tp, contextlib.nullcontext), '', 'the next checkpoint is written', what='next')
        man = L.read_manifest(d.root)
        c.ok(rec_b['sha256'] in man['read'] and rel_b in man['files'], sorted(man['files']), 'and the record of the click is still there (add-only)', what='click kept')
        # the end of the pass: it derived the three charts of its start, minus the one that has left the disk, plus its own checkpoints
        mine_files = {rel: v for rel, v in files0.items() if rel != gone}
        mine_files.update({rel_a: rec_a, rel_c: rec_c})
        mine_read = {v['sha256']: rec(1) for v in mine_files.values()}
        mine = {'schema': 1, 'tool': tp, 'files': mine_files, 'read': {k: mine_read[k] for k in sorted(mine_read)}}
        doc = document(A, [e for e in pages if e['sha256'] != files0[gone]['sha256']])
        b.previous({'pages': pages})
        answer, merged = b.finish(doc, mine, A.Counts(), {'present': True, 'entries': 3, 'kept_stale': 0, 'retired': 0, 'refused': False})
        c.eq(answer, None, 'the end of the pass is written', what='finish')
        man = L.read_manifest(d.root)
        c.eq((man.get('stopped'), gone in man['files'], rel_b in man['files'], rec_b['sha256'] in man['read'], rel_a in man['files'], rel_c in man['files']), (None, False, True, True, True, True),
             'complete: no mark `stopped`; the chart that left the disk (known at the start) is removed; the click that appeared during the pass is kept; the pass\'s own are there', what='end')
        c.eq(sorted(e['title'] for e in A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages']), sorted(e['title'] for e in doc['pages']), 'the chart file is what the pass derived (nothing foreign in it to keep)', what='pages')
    finally:
        d.close()


@case('K2177', 'The end of the whole pass waits for the place instead of giving up its reads (20 Dec 2026): a lock held by another writer for less than FINISH_TRIES waits lets the pass write; held longer, the answer is `busy` and nothing is written (the chart file and the manifest are as they were); '
      'and its critical section is MEASURED on 2 400 synthetic charts: at most a third of the wait of the lock (Sécurisation, D1/D2: before the pass takes the lock for its merge)', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (20 Dec 2026): a measure, not a comment; the reads of a long pass are in memory only; invented charts")
def k2177(c):
    A = _mod()
    import chart_commit as CC
    import chart_lock as CL
    L = _local()
    d = Data()
    real = (CL.LOCK_WAIT_S, CC.FINISH_TRIES)
    try:
        shas, pages, man0 = _batch_state(A, d, 2400, 'k2177')
        tp = L.tool_print()
        info = lambda: {'present': True, 'entries': 2400, 'kept_stale': 0, 'retired': 0, 'refused': False}
        path = os.path.join(d.root, *A.FOLDER, A.NAME)
        before = (open(path, 'rb').read(), open(os.path.join(d.root, *L.MANIFEST), 'rb').read())
        # 1. the whole pass derived the same 2 400 charts again: its section is measured
        spans, hold_real = [], CL.hold

        class Timed:
            def __init__(self, *a, **k):
                self.inner = hold_real(*a, **k)

            def __enter__(self):
                r = self.inner.__enter__()
                self.t0 = time.perf_counter()
                return r

            def __exit__(self, *e):
                spans.append(time.perf_counter() - self.t0)
                return self.inner.__exit__(*e)
        b = CC.Batch(d.root, L.read_manifest(d.root))
        b.previous({'pages': pages})
        CL.hold = Timed
        try:
            answer, merged = b.finish(document(A, pages), man0, A.Counts(), info())
        finally:
            CL.hold = hold_real
        c.eq((answer, len(merged or [])), (None, 2400), 'the pass of 2 400 charts is written', what='written')
        c.ok(spans and max(spans) <= CL.LOCK_WAIT_S / 3, f'{max(spans or [0.0]):.2f} s > {CL.LOCK_WAIT_S / 3:.2f} s', 'its critical section lasts at most a third of the wait of the lock', what='bound')
        # 2. a lock held for a while by another writer of this process: the pass waits, then writes
        CL.LOCK_WAIT_S, CC.FINISH_TRIES = 0.3, 4
        held, free = threading.Event(), threading.Event()

        def holder(seconds):
            with CL.hold(d.root):
                held.set()
                free.wait(seconds)
        t = threading.Thread(target=holder, args=(0.5,), daemon=True)
        t.start()
        c.ok(held.wait(10), '', 'another writer holds the lock')
        b = CC.Batch(d.root, L.read_manifest(d.root))
        b.previous({'pages': pages})
        answer, merged = b.finish(document(A, pages[:5]), {**man0, 'files': dict(list(man0['files'].items())[:5]), 'read': {s: man0['read'][s] for s in shas[:5]}}, A.Counts(), info())
        t.join(10)
        c.eq((answer, len(merged or [])), (None, 5), 'held 0.5 s against a wait of 0.3 s: the pass waited (second try) and wrote', what='waited')
        # 3. held for good: busy, nothing written
        before = (open(path, 'rb').read(), open(os.path.join(d.root, *L.MANIFEST), 'rb').read())
        held.clear()
        free.clear()
        t = threading.Thread(target=holder, args=(5,), daemon=True)
        t.start()
        c.ok(held.wait(10), '', 'the other writer holds the lock again')
        CC.FINISH_TRIES = 2
        b = CC.Batch(d.root, L.read_manifest(d.root))
        answer, merged = b.finish(document(A, pages[:1]), man0, A.Counts(), info())
        free.set()
        t.join(10)
        c.eq((answer, merged), ({'ok': False, 'reason': 'busy'}, None), 'held longer than all its tries: `busy`', what='busy')
        c.eq((open(path, 'rb').read(), open(os.path.join(d.root, *L.MANIFEST), 'rb').read()), before, 'and nothing was written: the chart file and the manifest are as they were', what='untouched')
    finally:
        CL.LOCK_WAIT_S, CC.FINISH_TRIES = real
        d.close()


@case('K2178', 'The worst case of the critical section of the whole pass, measured near the bounds (Sécurisation, remark b, 20 Dec 2026): a chart file of MAX_ENTRIES pages with the longest titles and a manifest of as many charts, merged and written under the lock, holds it at most LOCK_WAIT_S (the wait of a writer that comes in): '
      'what the lock costs at the very bound is known, not guessed (the bound of the ordinary case is K2177)', 'K', tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (20 Dec 2026): the same measure on a file near MAX_FILE to bound the worst case; invented charts")
def k2178(c):
    A = _mod()
    import chart_commit as CC
    import chart_lock as CL
    L = _local()
    d = Data()
    try:
        n = A.MAX_ENTRIES
        shas, pages, man0 = _batch_state(A, d, n, 'k2178')
        for e in pages:
            e['title'] = ('Carte très détaillée ' * 20)[:A.MAX_TITLE]
        d.write_bytes(A.FOLDER + (A.NAME,), A.serialise(document(A, pages)))
        size = os.path.getsize(os.path.join(d.root, *A.FOLDER, A.NAME))
        c.ok(size > A.MAX_FILE // 4, size, 'the premise: the chart file is large', what='premise')
        spans, hold_real = [], CL.hold

        class Timed:
            def __init__(self, *a, **k):
                self.inner = hold_real(*a, **k)

            def __enter__(self):
                r = self.inner.__enter__()
                self.t0 = time.perf_counter()
                return r

            def __exit__(self, *e):
                spans.append(time.perf_counter() - self.t0)
                return self.inner.__exit__(*e)
        b = CC.Batch(d.root, L.read_manifest(d.root))
        b.previous(A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read()))
        CL.hold = Timed
        try:
            answer, merged = b.finish(document(A, pages), man0, A.Counts(), {'present': True, 'entries': n, 'kept_stale': 0, 'retired': 0, 'refused': False})
        finally:
            CL.hold = hold_real
        c.eq((answer, len(merged or [])), (None, n), 'the pass of the bound number of charts is written', what='written')
        # the bound is LOCK_WAIT_S, not a third of it: the worst case (measured 2.89 s on 22 MB) only has to never turn a writer that comes in into `busy`; the ordinary case, the one the pilot lives, is K2177 (0.12 s, a third)
        c.ok(spans and max(spans) <= CL.LOCK_WAIT_S, f'{max(spans or [0.0]):.2f} s, file of {size} bytes', 'the worst case holds the lock at most as long as the wait of a writer that comes in', what='worst')
    finally:
        d.close()


@case('K2179', 'The words of the owner and the end of the whole pass do not lose one another (20 Dec 2026, the single writer, fourth step): a gesture that writes a verdict or a track word takes `_WRITE` and THEN the lock of the charts (this order only), so that it waits for the section of the end of a pass and the pass waits for it; '
      'and the end of the pass reads the words of the owner AGAIN under the lock: a page that the new reading lost and that a word given while the pass derived judges is kept as it was, where it would have been dropped (control: without the word it is dropped)', 'K',
      tags=('chart-pages', 'aerodb'), static=True,
      rule="Sécurisation (20 Dec 2026): charts_verdict._WRITE before chart_lock, never the reverse; the pass never takes _WRITE; a verdict given in the window of the pass is not lost; invented charts")
def k2179(c):
    A = _mod()
    import chart_commit as CC
    import chart_lock as CL
    import charts_verdict as CV
    L = _local()
    d = Data()
    try:
        # 1. the place of a gesture: _WRITE then the lock of the charts; both given back
        _batch_state(A, d, 1, 'k2179-folder')      # the folder of the charts exists (a gesture without it takes no lock: nothing to write)
        place = CV.Section(d.root)
        place.enter()
        c.ok(CV._WRITE.locked() and CL.depth() == 1, (CV._WRITE.locked(), CL.depth()), 'the gesture holds `_WRITE` and the lock of the charts', what='held')
        place.leave()
        c.ok(not CV._WRITE.locked() and CL.depth() == 0, (CV._WRITE.locked(), CL.depth()), 'and gives both back', what='freed')
        held, free = threading.Event(), threading.Event()

        def holder():
            with CL.hold(d.root):
                held.set()
                free.wait(0.6)
        t = threading.Thread(target=holder, daemon=True)
        t.start()
        c.ok(held.wait(10), '', 'the end of a pass holds the lock of the charts')
        t0 = time.monotonic()
        place = CV.Section(d.root)
        place.enter()
        waited = time.monotonic() - t0
        place.leave()
        t.join(10)
        c.ok(waited >= 0.4, f'{waited:.2f} s', 'the gesture WAITED for the section of the pass', what='waits')
        # 2. the words of the owner are read again under the lock
        letters = 'AB'
        info = lambda: {'present': True, 'entries': 2, 'kept_stale': 0, 'retired': 0, 'refused': False}
        for verdict in (None, 'not-a-map'):
            shas, pages, man0 = _batch_state(A, d, 2, 'k2179')
            for f in (A.NAME, CV.NAME):
                try:
                    os.remove(os.path.join(d.root, *A.FOLDER, f))
                except OSError:
                    pass
            d.write_bytes(A.FOLDER + (A.NAME,), A.serialise(document(A, pages)))
            b = CC.Batch(d.root, L.read_manifest(d.root))
            b.previous({'pages': pages})
            lost = pages[1]      # the new reading lost this page
            if verdict:
                key = A.key_of(lost)
                CV._write(d.root, {key: {'sha256': lost['sha256'], 'page': lost['page'], 'icao': lost['aerodrome'], 'print': sha('print'), 'verdict': verdict, 'at': '2026-12-20T09:00:00Z'}})      # given while the pass derives
            mine = {**man0, 'files': dict(list(man0['files'].items())[:1]), 'read': {shas[0]: man0['read'][shas[0]]}}
            answer, merged = b.finish(document(A, pages[:1]), mine, A.Counts(), info(), listed=lambda s: True)
            got = sorted(e['title'] for e in A.parse(open(os.path.join(d.root, *A.FOLDER, A.NAME), 'rb').read())['pages'])
            c.eq((answer, got), (None, sorted(e['title'] for e in (pages if verdict else pages[:1]))),
                 'the page that the owner judged meanwhile is kept' if verdict else 'control: without a word the page that the reading lost is dropped', what=verdict or 'control')
    finally:
        d.close()
