"""The per-page chart file of the Map: `data/local/charts/pages.json` (AeroDB, lot 2; design of 7 December 2026, versions 1 to 4).

ONE local file, one entry per (sha256, page), DERIVED from what exists on the workstation (the chart catalogue, the author's chart
review, the charts the readers of the eAIP put in data/local/ (`tools/aero_chart_local.py`, zero network), the native calage of a GeoPDF) and never written by hand, never published, with no image, no URL and no path. AeroDB is
its only reader. The file says when it was built. A source that is absent is not an error: the file is built with what exists.

What is here, standard library only, nothing imported at load but `chart_catalogue.families` (the one reader of a title) and, to
follow the author's workbench, `tools/report-vfr/chart_work.py` (loaded by path, pure):
  * `parse(raw)` — THE validation function, the same for the builder (on the bytes, before the replacement) and the reader;
  * `build(data, ...)` — the builder: derives, retains the stale pages of the previous file (D7), validates its own bytes,
    replaces atomically, never writes anywhere but `data/local/charts/`;
  * `status(data)` and `pages(data, icao)` — the reader's two answers (writes nothing, never creates the folder);
Nothing here reads a PDF: the native calage and the page counts come in through arguments, or through `reader` (the verb wires `tools/aero_chart_native.py`, which goes through `pdf_guard`).
No link with a procedure is kept in the file: AeroDB's reader computes it when it reads, with its own records.
"""
import contextlib
import datetime
import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
import tempfile
import threading
import time

import chart_flight      # the readers that arrive during an analysis wait for it and take its result (K2140, K2141)
import safe_json      # the common strict reader of the untrusted JSON files (K469: no guard of its own around a json.load in tools/)
import aero_charts_plan as PLAN      # the second sheet of a VAC, the plan (SOG-0947)
from aero_charts_plan import DRAWINGS, key_of, order_of      # noqa: F401  (read from here by the verdicts, the export and the queue)

TOOLS = os.path.dirname(os.path.abspath(__file__))

SCHEMA = 1
BUILDER = 'charts-pages/1'
FOLDER = ('local', 'charts')
NAME = 'pages.json'
CATALOGUE = ('local', 'aip-replay', 'work', 'chart-catalogue.json')      # the output of tools/chart_catalogue.py (to confirm with the ergonomist)
CATALOGUE_ROOT = ('local', 'aip-replay')                                   # the folder its rows are relative to (and its inputs-manifest.json)
REVIEW = ('local', 'chart-review')                                         # the author's batch: index.json, base/, feedback/, sources/<sha256>.pdf

GENRES = ('SID', 'STAR', 'IAC', 'VAC', 'VACH', 'ADC', 'APDC', 'GMC', 'OTHER')      # the closed list, in the order that a page keeps its genres; OTHER only alone
MAX_GENRES = 4
ORIGINS = ('native', 'manual', 'automatic')
METHODS = {'native': ('four-corner-projected-affine', 'four-corner-geographic-affine'), 'manual': ('manual-references',), 'automatic': ('automatic_graticule_fit', 'automatic_points_fit', 'automatic_runway_thresholds')}
DATUMS = ('WGS84', 'SWEREF99')
FRAMES = ('bl',)                       # the frame of a calage in the file: PDF user space (SOG-0843 lot 3; the author's top-left frames are converted at the build)
MAX_COORD = 1e6                        # points: the bound of a coordinate of a box (PDF pages are at most 14 400 user units a side)
UNITS = ('metre', 'degree', 'pt')
TITLE_FROM = ('page', 'file')
GENRE_FROM = ('catalogue', 'review', 'published', 'none')      # published: the kind a published file name says (the local charts of the eAIP)
STATES = ('current', 'stale')
FAMILY_GENRE = {'visual': 'VAC', 'aerodrome': 'ADC', 'ground': 'GMC', 'parking': 'APDC'}      # chart_catalogue.families -> the closed list
REVIEW_FAMILIES = ('IAC', 'SID', 'STAR', 'VAC', 'VACH')
SOURCES = ('catalogue', 'review', 'local', 'native', 'previous')
CODES = ('not-stored', 'bad-sha', 'bad-icao', 'bad-row', 'bad-page', 'title-too-long', 'title-bad-char', 'georef-conflict', 'georef-unknown-origin',
         'native-invalid', 'native-unreadable', 'native-unavailable', 'original-mismatch', 'duplicate-page', 'source-too-large', 'source-unreadable', 'retired-bound',
         'auto-unavailable', 'auto-unreadable', 'auto-invalid', 'native-timeout', 'auto-timeout')

UNREAD_CODES = ('native-unreadable', 'auto-unreadable', 'native-timeout', 'auto-timeout')      # one count per PDF that a reader could not read (the pass goes on with the others)
MAX_FAILED = 100000
MAX_FILE = 32 * 1024 * 1024            # the bound that commands (the bound of one PDF original in the suite)
MAX_ENTRIES = 50000
MAX_ENTRY = 2048                       # one entry, serialised
MAX_TITLE = 200
MAX_PAGE = 2000
MAX_DEPTH = 8
MAX_RESIDUAL = 1000
CALAGE_WHY = ('few-graduations', 'not-aligned', 'no-frame', 'contradicted', 'no-position', 'points-disagree', 'scale-break', 'not-to-scale', 'base-unreadable', 'zone-not-read', 'no-thresholds', 'no-points', 'unreadable', 'no-base')      # why a chart has no calage (tools/iac_graticule.py WHY; `unreadable`: the automatic reader failed on the PDF the native one read)
MAX_CONFIRMED = 5000
MAX_BLANK = 4                              # rectangles of a page not to be laid on the map (`georef.blank`)
MAX_RENDERED = 500                     # entries of one aerodrome in one answer
MAX_REFUSED = 64
NATIVE_READ_PAGES = 40                 # tools/pdf_geo_child.py NATIVE_PAGES (kept equal by K1809): the native calage and the geometry are read on the first forty pages of a PDF (the longest PDF of the author has 15)
MAX_CATALOGUE = 32 * 1024 * 1024
MAX_ROWS = 50000
MAX_INDEX = 16 * 1024 * 1024
MAX_AERODROMES = 5000
MAX_TASKS_PER_AD = 200
MAX_BASE = 32 * 1024 * 1024
MAX_FEEDBACK = 4 * 1024 * 1024
MAX_REVIEW_BYTES = 256 * 1024 * 1024  # the author's batch, read in total, in one build
MAX_ORIGINAL = 32 * 1024 * 1024
REPLACE_TRIES = 5
REPLACE_PAUSE = 0.2
CHECK_EVERY = 1000

SHA = re.compile(r'[0-9a-f]{64}')
ICAO = re.compile(r'[A-Z0-9]{4,5}')
RUNWAY = re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
CYCLE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
BUILT = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
BAD = re.compile('[\x00-\x1f\x7f-\x9f‎‏‪-‮⁦-⁩\ud800-\udfff]')      # control, bidi and lone surrogate characters
REPARSE = 0x400                        # FILE_ATTRIBUTE_REPARSE_POINT (junctions included)

_ANALYSIS = threading.Lock()           # one analysis at a time around the reading of the file
ANALYSIS_WAIT = 1.5                      # seconds a reader waits for its turn: three times the longest analysis seen under load (0.2 to 0.5 s)
FLIGHT = chart_flight.Flight()
_HELD = [None]                         # the ONE document kept, ((path, sha256 of the bytes), document): memory by the fingerprint of the CONTENT, never by the size or the date of the file


class Refused(ValueError):
    """The file (or a source) is refused: a closed code, never a trace."""

    def __init__(self, code, detail=''):
        super().__init__(code)
        self.code = code
        self.detail = detail


class Cancelled(Exception):
    """The page asked to stop (job.cancelled). `partial`: what a reader had read before the stop (whole PDFs only), in the form it returns, so that the build keeps it."""

    def __init__(self, partial=None):
        super().__init__()
        self.partial = partial


# ------------------------------------------------------------------------------------------------ the validation (builder AND reader)
def _strict(raw, limit, depth=MAX_DEPTH, chars=True):
    """Bytes -> JSON value: bounded, strict (no duplicate key, no NaN/Infinity, finite numbers, depth, no control/bidi/lone-surrogate character in any string or key), read by the
    common strict reader of the untrusted files (safe_json.loads_strict, K469: no guard of its own here; its codes are this file's closed codes). Bytes only: a text is `too-large`
    as before (loads_strict would read it). `chars=False` for the INPUTS of the builder (the catalogue, the author's batch): there a title with such a character refuses that
    title only (`title-bad-char`), not the whole source."""
    if not isinstance(raw, (bytes, bytearray)):
        raise Refused('too-large')
    value, why = safe_json.loads_strict(raw, limit, depth=depth, refuse_text=BAD.search if chars else None)
    if why:
        raise Refused(why)
    return value


def _exact(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= set(obj) or not set(obj) <= set(required) | set(optional):
        raise Refused('bad-shape')


def _int(v, low, high):
    if type(v) is not int or not low <= v <= high:      # the exact type: a boolean is not a number
        raise Refused('bad-value')
    return v


def _text(v, pattern=None, limit=MAX_TITLE):
    if not isinstance(v, str) or len(v) > limit or (pattern is not None and not pattern.fullmatch(v)):
        raise Refused('bad-value')
    return v


def _number(v, low, high):
    if type(v) not in (int, float) or not low <= v <= high:      # bounds only: a huge integer compares, `isfinite` of it overflows; NaN fails the comparison
        raise Refused('bad-value')
    return v


def check_georef(g):
    """The calage record of an entry (the same function validates what the builder derives, what the native reader returns and what the reader reads). Its frame (SOG-0843 lot 3) comes whole or not
    at all: `frame` ('bl': PDF user space, as the page's own content is drawn, before /Rotate and the CropBox), `box` [x0, y0, x1, y1] in points (x0 < x1, y0 < y1) and `corners`, the
    [longitude, latitude] of (x0, y0), (x1, y0), (x1, y1), (x0, y1): finite numbers, the longitude in [-180, 180], the latitude in [-90, 90]."""
    if g is None:
        return None
    _exact(g, ('origin', 'method', 'datum'), ('residual', 'unit', 'frame', 'box', 'corners', 'blank', 'control'))
    if g['origin'] not in ORIGINS or g['method'] not in METHODS[g['origin']] or g['datum'] not in DATUMS:
        raise Refused('bad-value')
    if ('residual' in g) != ('unit' in g):
        raise Refused('bad-shape')
    if 'residual' in g:
        r = g['residual']
        if type(r) not in (int, float) or not 0 <= r <= MAX_RESIDUAL or g['unit'] not in UNITS:
            raise Refused('bad-value')
    group = [k in g for k in ('frame', 'box', 'corners')]
    if any(group) and not all(group):
        raise Refused('bad-shape')
    if all(group):
        box, corners = g['box'], g['corners']
        if g['frame'] not in FRAMES or not isinstance(box, list) or len(box) != 4 or not isinstance(corners, list) or len(corners) != 4:
            raise Refused('bad-value')
        for v in box:
            _number(v, -MAX_COORD, MAX_COORD)
        if not (box[2] - box[0] >= 1 and box[3] - box[1] >= 1):
            raise Refused('bad-value')
        for p in corners:
            if not isinstance(p, list) or len(p) != 2:
                raise Refused('bad-value')
            _number(p[0], -180, 180)
            _number(p[1], -90, 90)
    # `blank` (optional, automatic calage only): the rectangles of the page that must not be laid on the map (a second drawing), in the frame of `box` and inside it
    if 'blank' in g:
        if not all(group) or g['origin'] != 'automatic' or not isinstance(g['blank'], list) or not 1 <= len(g['blank']) <= MAX_BLANK:
            raise Refused('bad-value')
        box = g['box']
        for b in g['blank']:
            if not isinstance(b, list) or len(b) != 4:
                raise Refused('bad-value')
            for v in b:
                _number(v, -MAX_COORD, MAX_COORD)
            if not (b[2] - b[0] >= 1 and b[3] - b[1] >= 1 and b[0] >= box[0] - 1 and b[1] >= box[1] - 1 and b[2] <= box[2] + 1 and b[3] <= box[3] + 1):
                raise Refused('bad-value')
    return g


def drawable(e):
    """A page that « Superposer » may draw: current, calibrated, with the frame of its calage (lot 3; the verb of the image and AeroDB's reader apply the same test)."""
    g = e.get('georef')
    return e.get('state') == 'current' and isinstance(g, dict) and 'corners' in g


def check_genres(g):
    """1 to 4 identifiers of the closed list, no duplicate, in the order of the list; OTHER only alone."""
    if not isinstance(g, list) or not 1 <= len(g) <= MAX_GENRES or any(type(x) is not str or x not in GENRES for x in g):
        raise Refused('bad-value')
    if len(set(g)) != len(g) or ('OTHER' in g and len(g) > 1):
        raise Refused('bad-value')
    if g != sorted(g, key=GENRES.index):
        raise Refused('bad-order')


def union_genres(a, b):
    """The union of two lists of genres, in the order of the closed list; nothing read by either gives OTHER."""
    s = (set(a) | set(b)) - {'OTHER'}
    return [g for g in GENRES if g in s] or ['OTHER']


SIGHTS = ('landing', 'approach')      # the attribute of a VAC page (absent = not recognised, distinct from `approach`, SOG-1030) (`sight`, tools/pdf_vac_child.py SIGHT_EMITTED): a closed LABEL read from the header of the page, for the display and the nature of the tracks, never a ground to judge, calibrate, deliver or export; NOT part of the print of a page


def check_entry(e):
    _exact(e, ('sha256', 'page', 'aerodrome', 'genres', 'title', 'titleFrom', 'genreFrom', 'state', 'georef'), ('runway', 'bytes', 'cycle', 'why', 'confirmed', 'facts', 'scale', 'sight', 'drawing', 'drawingBox', 'dropped', 'droppedWhy', 'tried', 'gap', 'apart'))
    if 'sight' in e and (type(e['sight']) is not str or e['sight'] not in SIGHTS):
        raise Refused('bad-value')
    if 'gap' in e or 'apart' in e:       # how far OUR calage is from the publisher's, beside a NATIVE calage only (SOG-1039): `gap`, in points of the page, over PLAN.GAP_PT; or `apart: true`, the two frames share no area (the one or the other, never both; absent = not measured, or under the threshold)
        if 'gap' in e and 'apart' in e or 'apart' in e and e['apart'] is not True or not isinstance(e['georef'], dict) or e['georef'].get('origin') != 'native':
            raise Refused('bad-value')
        if 'gap' in e:
            _number(e['gap'], PLAN.GAP_PT, PLAN.MAX_GAP)
    if 'scale' in e:                     # the scale printed on the page: a fact, the starting size of a hand calage (500 to 2 000 000)
        _int(e['scale'], 500, 2_000_000)
    if 'why' in e and (type(e['why']) is not str or e['why'] not in CALAGE_WHY or e['georef'] is not None):
        raise Refused('bad-value')       # the closed cause, on a page without a calage only
    if 'tried' in e:      # the named points were tried and were too few, beside the cause of the grid (tools/aero_charts_plan.py check_tried)
        import iac_graticule
        if e['georef'] is not None or e.get('why') not in iac_graticule.GRID_OPEN:
            raise Refused('bad-value')
        PLAN.check_tried(e['tried'], Refused, iac_graticule.POINTS_MIN, iac_graticule.MAX_FIXES)
    if 'dropped' in e or 'droppedWhy' in e:      # the symbols left out of the fit by the named points, on a page that has no calage (the calage has them in its `facts`): the owner reads which not to take for a hand calage
        if e['georef'] is not None or e.get('why') not in ('scale-break', 'points-disagree'):
            raise Refused('bad-value')
        PLAN.check_dropped(e, Refused)
    if 'confirmed' in e:                 # « confirmed by n published points »: a fact beside an automatic calage, never a state of it
        _int(e['confirmed'], 0, MAX_CONFIRMED)
        if not isinstance(e['georef'], dict) or e['georef'].get('origin') != 'automatic':
            raise Refused('bad-value')
    if 'facts' in e:                     # what the calage by the named points measured (iac_graticule.fit_points), beside that calage only: metres of the ground for a point of the page, the turn (degrees), the largest miss and the mean offset of the words from their symbols (points)
        f = e['facts']
        if not isinstance(e['georef'], dict) or e['georef'].get('method') != 'automatic_points_fit':
            raise Refused('bad-value')
        _exact(f, ('metres', 'turn', 'miss', 'bias'), ('dropped', 'droppedWhy'))
        PLAN.check_dropped(f, Refused)
        _number(f['metres'], 3.0, 2000.0)
        _number(f['turn'], -180.0, 180.0)
        _number(f['miss'], 0, MAX_RESIDUAL)
        if not isinstance(f['bias'], list) or len(f['bias']) != 2 or not _finite(f['bias'], 2):
            raise Refused('bad-value')
    if 'cycle' in e:
        _text(e['cycle'], CYCLE, 10)                # the AIRAC cycle of the folder a local chart comes from (SOG-0843: the page marks an older one « périmé »)
    if 'bytes' in e:
        _int(e['bytes'], 1, MAX_ORIGINAL)       # the size of the original on the disk at the build (lot 3: the bound of « Superposer » is known before any request)
    _text(e['sha256'], SHA, 64)
    _int(e['page'], 1, MAX_PAGE)
    _text(e['aerodrome'], ICAO, 5)
    check_genres(e['genres'])
    if e['titleFrom'] not in TITLE_FROM or e['genreFrom'] not in GENRE_FROM or e['state'] not in STATES:
        raise Refused('bad-value')
    _text(e['title'], None, MAX_TITLE)
    if 'runway' in e:
        _text(e['runway'], RUNWAY, 3)
    check_georef(e['georef'])
    PLAN.check(e, Refused, _number, MAX_COORD)   # the second sheet of a VAC (SOG-0947): AFTER the shapes it compares (a calage that is not a dict of the form, a genre list) are validated
    if len(json.dumps(e, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8', 'strict')) > MAX_ENTRY:
        raise Refused('entry-too-large')


MAX_BASE_STAMPS = 16      # the versions of the author's tool named in `inputs.review.bases`, per kind


def _check_inputs(inp):
    _exact(inp, ('catalogue', 'review', 'native', 'previous'), ('local',))
    if 'local' in inp:
        v = inp['local']
        _exact(v, ('present', 'files', 'entries'), ('listed',))
        if type(v['present']) is not bool:
            raise Refused('bad-value')
        _int(v['files'], 0, 10 ** 9)
        _int(v['entries'], 0, 10 ** 9)
        if 'listed' in v:
            _int(v['listed'], 0, 10 ** 9)
    for k in ('catalogue', 'review'):
        v = inp[k]
        _exact(v, ('present', 'entries', 'size', 'mtime'), ('bases',) if k == 'review' else ())
        if type(v['present']) is not bool:
            raise Refused('bad-value')
        _int(v['entries'], 0, 10 ** 9)
        _int(v['size'], 0, 1 << 40)
        _int(v['mtime'], 0, 1 << 70)
        if 'bases' in v:      # SOG-0866 (E17): the versions of the author's tool that made the base files this file read (a stamp, never a refusal)
            b = v['bases']
            _exact(b, ('parserVersion', 'circuitReading'))
            for key, low, high in (('parserVersion', None, None), ('circuitReading', 0, 99)):
                if not isinstance(b[key], list) or len(b[key]) > MAX_BASE_STAMPS:
                    raise Refused('bad-shape')
                for x in b[key]:
                    if key == 'parserVersion':
                        if not isinstance(x, str) or not 0 < len(x) <= 32:
                            raise Refused('bad-value')
                    else:
                        _int(x, low, high)
    v = inp['native']
    _exact(v, ('present', 'pdfs', 'pages'))
    if type(v['present']) is not bool:
        raise Refused('bad-value')
    _int(v['pdfs'], 0, 10 ** 9)
    _int(v['pages'], 0, 10 ** 9)
    v = inp['previous']
    _exact(v, ('present', 'entries', 'kept_stale', 'retired', 'refused'))
    if type(v['present']) is not bool or type(v['refused']) is not bool:
        raise Refused('bad-value')
    for k in ('entries', 'kept_stale', 'retired'):
        _int(v[k], 0, 10 ** 9)


def parse(raw, cancelled=None):
    """THE validation function. The bytes first (32 MB commands), then the strict reading, then the shape; ONE invalid entry, a schema other than 1 or a wrong
    order refuses the whole file (`Refused`, a closed code). Used by the builder on the bytes it is about to put in place, by the reader on every read."""
    doc = _strict(raw, MAX_FILE)
    _exact(doc, ('schema', 'built', 'builder', 'nativeReadPages', 'inputs', 'refused', 'pages'))
    if type(doc['schema']) is not int or doc['schema'] != SCHEMA:
        raise Refused('bad-schema')
    _text(doc['built'], BUILT, 20)
    try:
        datetime.datetime.strptime(doc['built'], '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        raise Refused('bad-value') from None
    if doc['builder'] != BUILDER:
        raise Refused('bad-value')
    _int(doc['nativeReadPages'], 1, NATIVE_READ_PAGES)      # the pages a build read of each PDF: an older file read fewer (three before the forty) and stays valid, its pages beyond that limit are served as they are; 0 or more than the code reads is refused
    _check_inputs(doc['inputs'])
    rows = doc['refused']
    if not isinstance(rows, list) or len(rows) > MAX_REFUSED:
        raise Refused('bad-shape')
    last = None
    for r in rows:
        _exact(r, ('source', 'code', 'count'))
        if r['source'] not in SOURCES or r['code'] not in CODES:
            raise Refused('bad-value')
        _int(r['count'], 1, 10 ** 9)
        if last is not None and (r['source'], r['code']) <= last:
            raise Refused('bad-order')
        last = (r['source'], r['code'])
    pages = doc['pages']
    if not isinstance(pages, list) or len(pages) > MAX_ENTRIES:
        raise Refused('too-many')
    last = None
    for i, e in enumerate(pages):
        if cancelled is not None and i % CHECK_EVERY == 0 and cancelled():
            raise Cancelled()
        check_entry(e)
        key = order_of(e)
        if last is not None and key <= last:      # sorted and unique: a duplicate (sha256, page, drawing) is a wrong order too
            raise Refused('bad-order')
        last = key
    keys = {key_of(e) for e in pages}
    if len(keys) != len(pages):
        raise Refused('duplicate-page')
    return doc


def serialise(doc):
    """The canonical bytes: equal inputs give equal bytes (except `built`)."""
    try:
        return json.dumps(doc, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8', 'strict')
    except UnicodeEncodeError:
        raise Refused('bad-char') from None


# ------------------------------------------------------------------------------------------------ files on disk (no link followed, no folder created by a reader)
def _under(data, parts):
    return os.path.join(os.path.realpath(data), *parts)


def _lstat_file(path, limit):
    """A real file (not a link, not a Windows reparse point, junctions included) of at most `limit` bytes: its lstat, or None."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    if not stat.S_ISREG(st.st_mode) or getattr(st, 'st_file_attributes', 0) & REPARSE or st.st_size > limit:
        return None
    return st


def _real_dir(path):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISDIR(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & REPARSE


def _chain_ok(data, parts):
    """Every folder from data/ to the last part is a real folder (no link, no reparse point)."""
    cur = os.path.realpath(data)
    for p in parts:
        cur = os.path.join(cur, p)
        if os.path.lexists(cur) and not _real_dir(cur):
            return False
    return True


def _read_file(path, limit):
    with open(path, 'rb') as f:
        return f.read(limit + 1)


def on_disk(path, sha=None):
    """« The original is on the disk »: lstat WITHOUT following links, no reparse point, a regular file, at most 32 MB and, when a hash names it, a name equal to the sha256.
    Existence is enough to keep an entry; the lot that serves the page recomputes the SHA-256 of the bytes it serves."""
    st = _lstat_file(path, MAX_ORIGINAL)
    if st is None:
        return False
    return sha is None or os.path.basename(path) == sha + '.pdf'


# ------------------------------------------------------------------------------------------------ the sources
class Counts:
    """What the sources refused (closed codes, counts only)."""

    def __init__(self):
        self.rows = {}

    def add(self, source, code, n=1):
        self.rows[(source, code)] = self.rows.get((source, code), 0) + n

    def listing(self):
        return [{'source': s, 'code': c, 'count': n} for (s, c), n in sorted(self.rows.items())][:MAX_REFUSED]

    def failed(self):
        """The charts that a reader TRIED and could not read, in this pass: an integer (never a name), counted by the readers per PDF (`native-unreadable`, `auto-unreadable`)."""
        return min(MAX_FAILED, sum(n for (_s, c), n in self.rows.items() if c in UNREAD_CODES and type(n) is int))


def _chart_work():
    path = os.path.join(TOOLS, 'report-vfr', 'chart_work.py')
    spec = importlib.util.spec_from_file_location('aero_charts_chart_work', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_title(title, source, counts):
    """A published title as text, or None (refused, counted)."""
    if not isinstance(title, str) or not title.strip():
        counts.add(source, 'bad-row')
        return None
    if len(title) > MAX_TITLE:
        counts.add(source, 'title-too-long')
        return None
    if BAD.search(title):
        counts.add(source, 'title-bad-char')
        return None
    return title


def genres_of(title):
    """(genres, how): what a reader READS in a title, never a deduction. Every family read gives its genre (two families, two genres, one entry); nothing read gives OTHER."""
    import chart_catalogue
    read = {FAMILY_GENRE[k] for k in chart_catalogue.families(title) if k in FAMILY_GENRE}
    if read:
        return [g for g in GENRES if g in read], 'catalogue'
    return ['OTHER'], 'none'


def read_catalogue(data, counts, pages_of=None):
    """(rows, info): one entry per page of each stored chart file of the catalogue. `pages_of(sha256)` gives the page count (None: page 1 only). A catalogue that is absent
    or unreadable gives nothing: the file is built with what exists."""
    parts = CATALOGUE
    path = os.path.join(os.path.realpath(data), *parts)
    info = {'present': False, 'entries': 0, 'size': 0, 'mtime': 0}
    st = _lstat_file(path, 1 << 40)
    if st is None or not _chain_ok(data, parts[:-1]):
        return [], info
    info.update(present=True, size=st.st_size, mtime=st.st_mtime_ns)
    if st.st_size > MAX_CATALOGUE:
        counts.add('catalogue', 'source-too-large')
        return [], info
    try:
        doc = _strict(_read_file(path, MAX_CATALOGUE), MAX_CATALOGUE, depth=12, chars=False)
        rows = doc['charts']
        if not isinstance(rows, list):
            raise Refused('bad-shape')
    except (OSError, Refused, KeyError, TypeError):
        counts.add('catalogue', 'source-unreadable')
        return [], info
    if len(rows) > MAX_ROWS:
        counts.add('catalogue', 'source-too-large')
        return [], info
    out, seen = [], set()
    for row in sorted((r for r in rows if isinstance(r, dict)), key=lambda r: (str(r.get('icao')), str(r.get('sha256')))):
        icao, sha = row.get('icao'), row.get('sha256')
        if not isinstance(icao, str) or not ICAO.fullmatch(icao):
            counts.add('catalogue', 'bad-icao')
            continue
        if row.get('stored') is not True:
            counts.add('catalogue', 'not-stored')
            continue
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            counts.add('catalogue', 'bad-sha')
            continue
        title = read_title(row.get('title'), 'catalogue', counts)
        if title is None:
            continue
        genres, how = genres_of(title)
        total = 1
        if pages_of is not None:
            n = pages_of(sha)
            total = n if type(n) is int and 1 <= n <= MAX_PAGE else 1
        if len(out) >= MAX_ENTRIES:      # the bound is met: nothing more is PRODUCED (a PDF of 2000 pages, 5000 originals: 10 million entries before the cut); what is left is counted, page by page
            counts.add('catalogue', 'retired-bound', total)
            continue
        for page in range(1, total + 1):
            if len(out) >= MAX_ENTRIES:
                counts.add('catalogue', 'retired-bound', total - page + 1)
                break
            if (sha, page) in seen:
                counts.add('catalogue', 'duplicate-page')
                continue
            seen.add((sha, page))
            out.append({'sha256': sha, 'page': page, 'aerodrome': icao, 'genres': genres, 'title': title, 'titleFrom': 'file' if 'archive_member' in row else 'page',
                        'genreFrom': how, 'state': 'current', 'georef': None})
    info['entries'] = len(out)
    return out, info


def read_manifest(data):
    """{ sha256: relative path } from the `inputs-manifest.json` of the catalogue folder (what its files are): « the current manifest still lists this sha256 » is the test of a catalogue original
    (R2). Bounded, strict; absent or unreadable gives an empty map."""
    path = os.path.join(os.path.realpath(data), *CATALOGUE_ROOT, 'inputs-manifest.json')
    if _lstat_file(path, MAX_CATALOGUE) is None or not _chain_ok(data, CATALOGUE_ROOT):
        return {}
    try:
        files = _strict(_read_file(path, MAX_CATALOGUE), MAX_CATALOGUE, depth=12, chars=False)['files']
        out = {}
        for rel in sorted(k for k in files if isinstance(k, str)):
            sha = (files[rel] or {}).get('sha256') if isinstance(files[rel], dict) else None
            if isinstance(sha, str) and SHA.fullmatch(sha):
                out.setdefault(sha, rel)
            if len(out) >= 200000:
                break
        return out
    except (OSError, Refused, KeyError, TypeError, AttributeError):
        return {}


class Budget:
    """The bytes read in total from the author's batch in one build (a bound that is said, 256 MB)."""

    def __init__(self, limit=MAX_REVIEW_BYTES):
        self.left = limit

    def take(self, n):
        self.left -= n
        if self.left < 0:
            raise Refused('source-too-large')


def _review_file(base, sub, icao, limit, budget):
    """base/<ICAO>.json or feedback/<ICAO>.json: the name is composed of a validated ICAO only; a real file, no link; the bytes read count in the budget."""
    path = os.path.join(base, sub, icao + '.json')
    st = _lstat_file(path, limit)
    if st is None:
        return None
    budget.take(st.st_size)
    return _strict(_read_file(path, limit), limit, depth=16, chars=False)


def _stamp_base(baf, stamps):
    """E17 (SOG-0866): the versions of the author's tool named by a base file of his (`vac.parserVersion`, `vac.circuitReading`): noted, never judged; what is not of the form is ignored."""
    vac = baf.get('vac') if isinstance(baf, dict) else None
    if not isinstance(vac, dict):
        return
    pv, cr = vac.get('parserVersion'), vac.get('circuitReading')
    if isinstance(pv, str) and 0 < len(pv) <= 32:
        stamps['parserVersion'].add(pv)
    if type(cr) is int and 0 <= cr <= 99:
        stamps['circuitReading'].add(cr)


def _bases_out(stamps):
    return {k: sorted(v)[:MAX_BASE_STAMPS] for k, v in stamps.items()}


def read_review(data, counts, cancelled=None, frames=None):
    """(rows, info): the pages of the author's chart-review batch. Where the author's tool settles a question the file follows it: a VALID manual calibration (same source hash, same
    detector signature, usable references) replaces the base one; a base calibration is `automatic` when its own record says `automatic_graticule_fit` or, Q-0324, when it is a reviewed seed without a method but with usable axes; any other base calibration
    is refused as an unknown origin (Q-0324: a reviewed seed of the author, which has no method but usable axes, is counted automatic). The index carries only the boolean `baseCalibrated`: the method is read from the base file of the aerodrome.
    `frames` (a dict, given by the build): filled with { (sha256, page): the author's frame of the calage } (author_frame), what the build puts in the frame of the drawn page once it knows the
    geometry of the PDF page (SOG-0843 lot 3); the entries themselves never carry it."""
    parts = REVIEW
    base = os.path.join(os.path.realpath(data), *parts)
    index_path = os.path.join(base, 'index.json')
    info = {'present': False, 'entries': 0, 'size': 0, 'mtime': 0}
    stamps = {'parserVersion': set(), 'circuitReading': set()}      # E17: the `parserVersion` and the `circuitReading` of the author's base files that were read
    st = _lstat_file(index_path, 1 << 40)
    if st is None or not _chain_ok(data, parts):
        return [], info
    info.update(present=True, size=st.st_size, mtime=st.st_mtime_ns)
    if st.st_size > MAX_INDEX:
        counts.add('review', 'source-too-large')
        return [], info
    budget = Budget()
    try:
        budget.take(st.st_size)
        index = _strict(_read_file(index_path, MAX_INDEX), MAX_INDEX, depth=16, chars=False)
        aerodromes = index['aerodromes']
        if not isinstance(aerodromes, list):
            raise Refused('bad-shape')
    except (OSError, Refused, KeyError, TypeError):
        counts.add('review', 'source-unreadable')
        return [], info
    if len(aerodromes) > MAX_AERODROMES:
        counts.add('review', 'source-too-large')
        return [], info
    work = _chart_work()
    out, seen, tasks = [], set(), 0
    for ad in sorted((a for a in aerodromes if isinstance(a, dict)), key=lambda a: str(a.get('icao'))):
        if cancelled is not None and cancelled():
            raise Cancelled()
        icao = ad.get('icao')
        if not isinstance(icao, str) or not ICAO.fullmatch(icao):
            counts.add('review', 'bad-icao')
            continue
        try:
            fb = _review_file(base, 'feedback', icao, MAX_FEEDBACK, budget)
            listing = ad.get('work')
            baf = None
            if listing is None or any(isinstance(t, dict) and t.get('baseCalibrated') for t in listing) or (frames is not None and isinstance(fb, dict) and fb.get('pages')):
                baf = _review_file(base, 'base', icao, MAX_BASE, budget)
                _stamp_base(baf, stamps)
            if listing is None:
                if baf is None:
                    continue
                listing = work.tasks(baf, fb or {})
        except Refused as r:
            counts.add('review', 'source-too-large' if r.code == 'source-too-large' else 'source-unreadable')
            if r.code == 'source-too-large':
                break
            continue
        except (OSError, KeyError, TypeError, ValueError):
            counts.add('review', 'source-unreadable')
            continue
        if not isinstance(listing, list) or len(listing) > MAX_TASKS_PER_AD:
            counts.add('review', 'source-too-large')
            continue
        rows = {}
        if isinstance(fb, dict) and isinstance(fb.get('pages'), list):
            rows = {(r.get('chartKind'), r.get('page')): r for r in fb['pages'] if isinstance(r, dict) and type(r.get('page')) is int}
        for t in listing:
            tasks += 1
            if tasks > MAX_ENTRIES:
                counts.add('review', 'source-too-large')
                return out, {**info, 'entries': len(out), 'bases': _bases_out(stamps)}
            e = _review_task(t, icao, rows, baf, work, counts, frames)
            if e is None:
                continue
            if (e['sha256'], e['page']) in seen:
                counts.add('review', 'duplicate-page')
                continue
            seen.add((e['sha256'], e['page']))
            out.append(e)
    info['entries'] = len(out)
    info['bases'] = _bases_out(stamps)
    return out, info


def _review_task(t, icao, feedback, base, work, counts, frames=None):
    if not isinstance(t, dict):
        counts.add('review', 'bad-row')
        return None
    sha, page, kind = t.get('sourceSha256'), t.get('page'), t.get('chartKind')
    if not isinstance(sha, str) or not SHA.fullmatch(sha):
        counts.add('review', 'bad-sha')
        return None
    if type(page) is not int or not 1 <= page <= MAX_PAGE or not isinstance(kind, str):
        counts.add('review', 'bad-page')
        return None
    title = read_title(t.get('title'), 'review', counts)
    if title is None:
        return None
    family = t.get('family')
    genres = [family] if family in REVIEW_FAMILIES else ['OTHER']
    georef = None
    row = feedback.get((kind, page))
    manual = bool(row) and row.get('sourceSha256') == sha and row.get('detectorSignature') == t.get('detectorSignature') and _ready(work, row)
    if manual:
        georef = {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84'}
        if frames is not None:
            plan = row.get('plan') or {}
            f = _frame_record('crop', _manual_axes(plan.get('references')), plan.get('boundsPdf'), _base_page(base, kind, page, sha))
            if f is not None:
                frames[(sha, page)] = f
    elif t.get('baseCalibrated'):
        cal = _base_calibration(base, kind, page, sha)
        if _automatic_base(cal):
            georef = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84'}
            r = cal.get('residualPdfPt')
            if type(r) in (int, float) and 0 <= r <= MAX_RESIDUAL:
                georef.update(residual=r, unit='pt')
            if frames is not None:
                f = _frame_record('media', (cal.get('longitude'), cal.get('latitude')), cal.get('boundsPdf'), _base_page(base, kind, page, sha))
                if f is not None:
                    frames[(sha, page)] = f
        else:
            counts.add('review', 'georef-unknown-origin')        # the page is KEPT with georef null, genre and title read; only the count says it
    return {'sha256': sha, 'page': page, 'aerodrome': icao, 'genres': genres, 'title': title, 'titleFrom': 'page',
            'genreFrom': 'review' if genres != ['OTHER'] else 'none', 'state': 'current', 'georef': georef}


def _automatic_base(cal):
    """Q-0324 (the user, 7 Dec 2026: « Non : ce sont des calages automatiques »): a base calibration is counted AUTOMATIC when it says `automatic_graticule_fit` (vac_auto) or when it is a reviewed
    seed of the author (vac_parser, vac-reviews.json), which writes no method: a calibration with NO `method` and the two axis fits usable (longitude and latitude, four finite numbers each). It stays an
    unknown origin when it has no usable axes (nothing to follow) or names a method this design does not know."""
    if not isinstance(cal, dict):
        return False
    method = cal.get('method')
    return method == 'automatic_graticule_fit' or (method is None and _finite(cal.get('longitude'), 4) and _finite(cal.get('latitude'), 4))


def _ready(work, row):
    try:
        return bool(work.ready(((row.get('plan') or {}).get('references'))))
    except (TypeError, KeyError, ValueError):
        return False


def _base_page(base, kind, page, sha):
    """The record of a page in the author's base file of the aerodrome (vac.charts.<kind>.pages[], its source of the same sha256), or None."""
    try:
        chart = base['vac']['charts'][kind]
        if chart['source']['sha256'] != sha:
            return None
        for p in chart['pages']:
            if p.get('pdfPage') == page:
                return p
    except (KeyError, TypeError, AttributeError):
        return None
    return None


def _base_calibration(base, kind, page, sha):
    p = _base_page(base, kind, page, sha)
    return p.get('calibration') if isinstance(p, dict) else None


# ------------------------------------------------------------------------------------------------ the frame of a calage (SOG-0843 lot 3)
# The author's calages are two axis fits, longitude = f(x) and latitude = g(y), each [p0, v0, p1, v1] (the value v at the coordinate p), in points from the TOP-LEFT of a page of `widthPt` x `heightPt`
# (his base file). Measured on PDFs made for the cases (K1505): `vac_auto` (automatic) reads pdfplumber, whose frame is the MediaBox after /Rotate (the CropBox is ignored); his workbench (manual) takes
# the clicks on a picture rendered by pdfium, which is the CropBox after /Rotate, stretched to widthPt x heightPt. A viewer (pdf.js) draws the CropBox after /Rotate. The build puts both in PDF user
# space (frame 'bl') with the geometry of the page read by the native child, so that the page drawn and its corners can never disagree. Identical when CropBox = MediaBox and /Rotate = 0.
def _finite(v, n):
    return isinstance(v, (list, tuple)) and len(v) == n and all(type(x) in (int, float) and -MAX_COORD <= x <= MAX_COORD for x in v)


def _manual_axes(refs):
    """The two axis fits of the author's workbench from his four references (chart-workbench.js transform()): longitude from the x of the first two, latitude from the y of the last two; None when
    they do not make two fits (his own rule: 5 points apart at least, two different values)."""
    if not isinstance(refs, list) or len(refs) != 4 or not all(isinstance(r, dict) and _finite(r.get('pdfXY'), 2) and _finite([r.get('value')], 1) for r in refs):
        return None
    a, b, c, d = refs
    if abs(b['pdfXY'][0] - a['pdfXY'][0]) < 5 or abs(d['pdfXY'][1] - c['pdfXY'][1]) < 5 or a['value'] == b['value'] or c['value'] == d['value']:
        return None
    return [a['pdfXY'][0], a['value'], b['pdfXY'][0], b['value']], [c['pdfXY'][1], c['value'], d['pdfXY'][1], d['value']]


def _frame_record(kind, axes, bounds, base_page, cross=None):
    """{ kind: 'media' | 'crop', lon, lat, bounds, size } — the author's frame of one calage, all finite numbers — or None."""
    if not axes or not isinstance(base_page, dict):
        return None
    lon, lat = axes
    size = [base_page.get('widthPt'), base_page.get('heightPt')]
    if not (_finite(lon, 4) and _finite(lat, 4) and _finite(size, 2) and lon[0] != lon[2] and lat[0] != lat[2] and size[0] >= 1 and size[1] >= 1):
        return None
    if bounds is None:
        bounds = [0, 0, size[0], size[1]]            # his app: the whole page when the calage names no panel (vac-app.js)
    if not _finite(bounds, 4) or not (-1 <= bounds[0] < bounds[2] <= size[0] + 1 and -1 <= bounds[1] < bounds[3] <= size[1] + 1):
        return None
    out = {'kind': kind, 'lon': [float(x) for x in lon], 'lat': [float(x) for x in lat], 'bounds': [float(x) for x in bounds], 'size': [float(x) for x in size]}
    if cross is not None:      # a TURNED page (the calage by the named points): longitude also moves by `cross[0]` per point down the page, latitude by `cross[1]` per point along it
        if not _finite(list(cross), 2):
            return None
        out['cross'] = [float(x) for x in cross]
    return out


def _to_user(rot, box, u, v):
    """A point (u right, v down) from the top-left of `box` drawn after a clockwise /Rotate of `rot` degrees -> PDF user space."""
    x0, y0, x1, y1 = box
    return {0: (x0 + u, y1 - v), 90: (x0 + v, y0 + u), 180: (x1 - u, y0 + v), 270: (x1 - v, y1 - u)}[rot]


def _from_user(rot, box, x, y):
    x0, y0, x1, y1 = box
    return {0: (x - x0, y1 - y), 90: (y - y0, x - x0), 180: (x1 - x, y - y0), 270: (y1 - y, x1 - x)}[rot]


def author_frame(f, geometry):
    """The frame 'bl' of an author's calage on a page of known geometry ({ media, crop, rotate }, aero_chart_native.box_of): { frame, box, corners }, or None when his page is not this page (its
    size differs from the MediaBox after /Rotate by more than a point) or a fit cannot be read."""
    rot, media = geometry['rotate'], geometry['media']
    box = geometry['crop'] if f['kind'] == 'crop' else media
    turn = rot in (90, 270)

    def dims(b):
        w, h = b[2] - b[0], b[3] - b[1]
        return (h, w) if turn else (w, h)
    mw, mh = dims(media)
    sw, sh = f['size']
    if abs(sw - mw) > 1 or abs(sh - mh) > 1:
        return None
    bw, bh = dims(box)
    kx, ky = (bw / sw, bh / sh) if f['kind'] == 'crop' else (1.0, 1.0)

    def value(fit, p):
        p0, v0, p1, v1 = fit
        return v0 + (p - p0) * (v1 - v0) / (p1 - p0)
    u0, v0, u1, v1 = f['bounds']
    def user(b):      # a rectangle [u0, v0, u1, v1] of the drawn page -> [x0, y0, x1, y1] of PDF user space
        pts = [_to_user(rot, box, u * kx, v * ky) for u, v in ((b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]))]
        return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
    x0, y0, x1, y1 = user((u0, v0, u1, v1))
    corners = []
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        u, v = _from_user(rot, box, x, y)
        cu, cv = f.get('cross', (0.0, 0.0))      # a turned page: the cross terms of the similitude (longitude by the line, latitude by the column)
        corners.append([round(value(f['lon'], u / kx) + cu * (v / ky), 8), round(value(f['lat'], v / ky) + cv * (u / kx), 8)])
    out = {'frame': 'bl', 'box': [round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)], 'corners': corners}
    if f.get('blank'):
        out['blank'] = [[round(v, 4) for v in user(b)] for b in f['blank']]
    return out


def framed(rows, frames, geometry):
    """The author's rows with the frame of their calage where the geometry of the page is known; a frame that cannot be made, or that the file would refuse, leaves the calage without it (the page
    is kept, calibrated, and is not drawn)."""
    return PLAN.framed(rows, frames, geometry, author_frame, check_georef, (Refused, ZeroDivisionError, KeyError, TypeError, ValueError))


# ------------------------------------------------------------------------------------------------ merging, the stale pages, the cut
def merge(catalogue, review, native, counts, local=()):
    """{ (sha256, page): entry }: the same page from two sources merges when the facts agree; the genres of the two sources are united, two origins of a calage give null; native never creates a page.
    A local chart of the eAIP (`local`) adds its page, or its genre and its calage to the same page of another source (which keeps its title)."""
    pages = {}
    for e in catalogue:
        pages[key_of(e)] = dict(e)
    for e in review:
        key = key_of(e)
        if key not in pages:
            pages[key] = dict(e)
            continue
        a = pages[key]
        a['genres'] = union_genres(a['genres'], e['genres'])
        if a['genreFrom'] == 'none' and a['genres'] != ['OTHER']:
            a['genreFrom'] = 'review'
        a['title'], a['titleFrom'] = e['title'], e['titleFrom']
        a['georef'] = e['georef'] if a['georef'] is None else a['georef']
    for e in local:
        key = key_of(e)
        if key not in pages:
            pages[key] = dict(e)
            continue
        a = pages[key]
        a['genres'] = union_genres(a['genres'], e['genres'])
        if a['genreFrom'] == 'none' and a['genres'] != ['OTHER']:
            a['genreFrom'] = 'published'
        if 'cycle' in e and 'cycle' not in a:
            a['cycle'] = e['cycle']
        if 'scale' in e and 'scale' not in a:
            a['scale'] = e['scale']
        if 'sight' in e and 'sight' not in a:
            a['sight'] = e['sight']
        if a['georef'] is None and e['georef'] is not None and 'confirmed' in e:
            a['confirmed'] = e['confirmed']      # it goes with the calage it was measured on, never with another one
            if 'facts' in e:
                a['facts'] = e['facts']
        a['georef'] = e['georef'] if a['georef'] is None else a['georef']
        if 'why' in e:
            a['why'] = e['why']
    for key, g in sorted((native or {}).items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        if key not in pages:
            continue                                  # native calage never creates a page
        try:
            check_georef(g)
            if g is None or g['origin'] != 'native':
                raise Refused('bad-value')
        except Refused:
            counts.add('native', 'native-invalid')
            continue
        a = pages[key]
        if a['georef'] is None:
            a['georef'] = dict(g)
        elif a['georef'] != g and a['georef']['origin'] != 'manual':      # the word of a person wins (a calage laid by hand stays); else the publisher's; else ours, never a page with none (SOG-1039)
            gap, apart = PLAN.gap_of(a['georef'], g)
            a['georef'] = dict(g)
            if apart:
                a['apart'] = True      # the page says it, the calage stays laid
            elif gap is not None and gap > PLAN.GAP_PT:
                a['gap'] = round(min(gap, PLAN.MAX_GAP), 1)
    for a in pages.values():
        if a['georef'] is not None:
            a.pop('why', None)
        if not a['georef'] or a['georef']['origin'] != 'native':
            a.pop('gap', None)
            a.pop('apart', None)
        if not a['georef'] or a['georef']['origin'] != 'automatic':
            a.pop('confirmed', None)
        if 'facts' in a and (not a['georef'] or a['georef'].get('method') != 'automatic_points_fit'):
            a.pop('facts', None)
    return pages


def retain(previous, derived, original_on_disk, counts_info):
    """D7: a page of the previous file that no source derives any more stays `stale`, unchanged (its calage included), while its original is still on the disk.
    The previous file is NEVER the source of a current page. `counts_info` = the `previous` block of the inputs, filled here."""
    kept = {}
    for e in previous['pages']:
        key = key_of(e)
        if key in derived:
            continue
        if not original_on_disk(e['sha256']):
            counts_info['retired'] += 1
            continue
        s = dict(e)
        s['state'] = 'stale'
        kept[key] = s
    counts_info['kept_stale'] = len(kept)
    return kept


def cut(current, stale, counts):
    """At most MAX_ENTRIES: the current pages first, then the stale ones sorted by (aerodrome, sha256, page) up to the bound; the rest is dropped (`retired-bound`)."""
    cur = sorted(current.values(), key=order_of)
    if len(cur) > MAX_ENTRIES:
        counts.add('catalogue', 'retired-bound', len(cur) - MAX_ENTRIES)
        cur = cur[:MAX_ENTRIES]
    old = sorted(stale.values(), key=order_of)
    room = MAX_ENTRIES - len(cur)
    if len(old) > room:
        counts.add('previous', 'retired-bound', len(old) - room)
        old = old[:room]
    return cur, old


# ------------------------------------------------------------------------------------------------ the builder
def _stamp(now):
    return (now or datetime.datetime.now(datetime.timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ')


class HeldIndex(Exception):
    """The previous chart file is there and cannot be read now: nothing replaces it (what the owner judged is in it)."""


def _previous(folder, counts_info):
    """The previous file, read by THE validation function (never the source of a current page); a refused one is put aside (`aero_chart_local.aside`: a copy beside it, never erased, never written over; `AsideFull` when the copies are at their bound) and the build goes on."""
    path = os.path.join(folder, NAME)
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError:
        raise HeldIndex from None
    counts_info['present'] = True
    ok = stat.S_ISREG(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & REPARSE and st.st_size <= MAX_FILE      # getsize BEFORE any opening
    doc = None
    if ok:
        try:
            doc = parse(_read_file(path, MAX_FILE))
        except Refused:
            doc = None
        except OSError:
            raise HeldIndex from None
    if doc is not None:
        counts_info['entries'] = len(doc['pages'])
        return doc
    counts_info['refused'] = True
    try:
        if ok:      # a copy beside it (`pages.json.refuse-<print>-<day>-<n>`), never read again, never erased; under Windows a rename can fail: the build stops (`disk`), the file stays
            import aero_chart_local as L
            L.aside_or_hold(folder, NAME)
        else:
            os.remove(path)      # over 32 MB, a link, a directory...: not read at all, removed (the file only)
    except OSError:
        pass
    return None


def _replace(temp, target, cancelled):
    """os.replace fails under Windows while a read holds the file open: a few tries, then the old file stays intact. A file put in place drops the document kept of the analysis
    (the fingerprint would not serve it stale: this is the second belt, one place for every writer of the file of pages)."""
    for i in range(REPLACE_TRIES):
        try:
            os.replace(temp, target)
            forget_analysis()
            return True
        except OSError:
            if cancelled is not None and cancelled():
                raise Cancelled() from None
            time.sleep(REPLACE_PAUSE)
    return False


def iac_todo(data, rows, read):
    """{ sha256: (path, points, sig, arp, matches, kind, ends) } of the charts read for their graticule (IAC, SID, STAR, ADC: `aero_chart_local.IAC_KINDS`) of `rows` whose graticule is to be read: never read, or judged with other published points or another aerodrome position. An
    aerodrome with no published point is calibrated all the same (nothing contradicts it)."""
    import aero_chart_local as L
    import chart_points
    todo, published, bases, matched, parsed = {}, {}, {}, {}, {}      # the points per aerodrome and the SIA base per cycle are read once, not once per chart; the navaids and points of the base are PARSED once per (cycle, kind) in this pass (`parsed`)
    for s, icao, kind, _title, path, cycle in rows:
        if kind not in L.IAC_KINDS or s not in read or s in todo:
            continue
        if (icao, cycle) not in published:
            published[(icao, cycle)] = chart_points.of(data, icao, cycle)
        if cycle not in bases:
            bases[cycle] = chart_points.arps(data, cycle)
        points, psig = published[(icao, cycle)]
        arp = bases[cycle].get(icao)
        if (icao, cycle) not in matched:
            matched[(icao, cycle)] = chart_points.matches(data, icao, cycle, arp, parsed) if chart_points.zone_read(icao) else ('foreign', 'foreign')      # another State's aerodrome: its zone is not read (`zone-not-read`), the base is not even opened
        match, msig = matched[(icao, cycle)]
        if msig == chart_points.UNREADABLE:
            match = msig      # a file of the base that is there and refused: it goes to the page (`base-unreadable`), not an empty base
        blind = kind in L.NO_POINTS_KINDS      # an aerodrome chart names no waypoint: nothing to match, the named-points fit is not tried and its words (`no-points`, `tried`) are not said
        if blind and msig != chart_points.UNREADABLE:
            match, msig = None, ''
        unbuilt = not bases[cycle] and (isinstance(match, dict) or blind)      # no aerodrome position at all: the SIA base of this cycle is not built here (the pages then say `no-base`, not a cause of reading)
        if unbuilt:
            match = chart_points.Unbuilt(match or {})
        ends, esig = chart_points.runways(data, icao, cycle) if kind == 'ADC' else ({}, '')      # an ADC is judged by the runway ends that its plan draws against the published thresholds: another set of thresholds, the chart is read again
        sig = hashlib.sha256(repr((psig, arp, msig) + (('unbuilt',) if unbuilt else ()) + (('ends', esig) if kind == 'ADC' else ())).encode('utf-8')).hexdigest()[:16]      # the word only when said: a station with a base keeps its signatures
        if (read[s].get('iac') or {}).get('sig') != sig:
            todo[s] = (path, points, sig, arp, match, kind, ends)
    return todo


def build(data, now=None, cancelled=None, native=None, pages_of=None, reader=None, auto=None, already=None, iac=None, shield=None, checkpoint=False):
    """Derive, retain, validate the bytes, replace. Returns { ok, built, entries, stale, genres, georef, refused, failed, previous } or { ok: False, reason, ... }; { ok: False, cancelled: True } when the
    page stops it. Writes nothing but `data/local/charts/` (the file, its temp, `.refused`).
    `native` and `pages_of` come in through arguments (tests, or a caller that read the PDFs); `reader(originals, cancelled)` is the launcher's way to get both: it receives { sha256: path } of the originals of
    the pages the sources list and returns { native: { (sha256, page): record | None }, pages: { sha256: count }, counts: [(source, code, n)] } (`tools/aero_chart_native.py`, through `pdf_guard`).
    The local charts of the eAIP (`tools/aero_chart_local.py`) are listed and hashed here; a PDF already read with the same readers is taken from the file of local sources, the others go to `reader`;
    `auto(originals, cancelled)` gives the author's automatic calage of the VACs not yet calibrated ({ sha256: [page] }, counts).
    `iac(todo, cancelled)` gives the calage of the approach charts by their graticule ({ sha256: { sig, pages } }, counts; `iac_todo`).
    `already(phase, n)` is told, before `reader` ('charts'), before `auto` ('vacs') and before `iac` ('iacs'), how many local charts are already read by an earlier pass (a resume after a stop), so that the
    page counts the whole (« 6 cartes sur 10 », never « 3 sur 7 »).
    `shield()` (optional, SOG-0929 lot 4) is a context manager around the WRITES of the end of the pass (the chart file, the file of local sources): a gesture of the pilot does not cut them. It may raise
    `Cancelled` on entry (the place was asked for already): nothing is written then but the file of local sources, as at a stop. With `checkpoint` true, `reader`, `auto` and `iac` get a third argument, a
    function that is told what was read so far every few PDFs (tools/pdf_pool.py): the file of local sources is then written (under the shield, `stopped`), so that a launcher closed in the middle of
    a long reading loses a minute of it, not the whole; a point refused by the shield (a cession under way) is not written, the stop writes it."""
    import contextlib
    import aero_chart_local as L
    import chart_commit
    shield = shield or contextlib.nullcontext
    data = os.path.realpath(data)
    counts = Counts()
    manifest = read_manifest(data)
    frames, geometry = {}, {}
    lman, tool = L.read_manifest(data), L.tool_print()
    batch = chart_commit.Batch(data, lman)      # the state this pass started from: what it writes at its end is merged into the state of then (chart_commit)
    known = lman['read'] if lman['tool'] == tool else {}
    lrows, lfiles = L.scan(data, _stamp(now)[:10], lman, counts)
    lpaths = {r[0]: r[4] for r in lrows}
    lread = {s: known[s] for s in lpaths if s in known}
    held = L.unread(data, _stamp(now)[:10], lman, lfiles)      # recorded charts whose source could not be read in this pass: their records, their reads and their pages are not retired
    held_shas = {v['sha256'] for v in held.values()}
    held_reads = {s: known[s] for s in held_shas if s in known and s not in lpaths}
    mfiles = {**held, **lfiles}      # the file of local sources: what is read now, and what could not be
    stopped = False
    vacs = todo = {}

    def save(kind, part):
        """A point of resume: what was read so far (the partial of a stop) joined to the reads kept, written to the file of local sources with `stopped`. Best effort, never an exception."""
        cur = dict(lread)
        try:
            if kind == 'charts':
                for s in lpaths:
                    r = cur.get(s) or L.stored(s, part)
                    if r is not None:
                        cur[s] = r
            else:
                for s, v in ((part[0] if isinstance(part, tuple) and len(part) == 2 else None) or {}).items():
                    if kind == 'vacs' and s in vacs and s in cur:
                        cur[s] = {**cur[s], 'auto': v, 'circuitReading': L.epoch_of(v) or 0}
                    elif kind == 'iacs' and s in todo and s in cur:
                        cur[s] = {**cur[s], 'iac': v}
            if cancelled is not None and cancelled():
                return
            batch.checkpoint(mfiles, {**held_reads, **cur}, tool, shield)
        except (Cancelled, OSError, ValueError, KeyError, TypeError):
            return
    try:
        review, rinfo = read_review(data, counts, cancelled, frames)
        if reader is not None and native is None and pages_of is None:
            first, _info = read_catalogue(data, Counts(), None)
            want = original_paths(data, {e['sha256'] for e in first + review}, manifest)
            want.update({s: p for s, p in lpaths.items() if s not in lread and s not in want})
            if already is not None:
                already('charts', sum(1 for s in lpaths if s in lread))
            try:
                got = (reader(want, cancelled, lambda part: save('charts', part)) if checkpoint else reader(want, cancelled)) or {}
            except Cancelled as e:          # a stop between two PDFs: what was read is kept (below), the build stops after
                got, stopped = (e.partial if isinstance(e.partial, dict) else {}), True
            native, pages, geometry = dict(got.get('native') or {}), dict(got.get('pages') or {}), dict(got.get('geometry') or {})
            for s in lpaths:
                r = lread.get(s) or L.stored(s, got)
                if r is not None:
                    lread[s] = r
                    old = L.restored(s, r)
                    pages.update(old['pages'])
                    native.update(old['native'])
                    geometry.update(old['geometry'])
            pages_of = pages.get
            for source, code, n in got.get('counts', ()):
                if source in SOURCES and code in CODES:
                    counts.add(source, code, n)
            if stopped:
                raise Cancelled()
        elif pages_of is not None:
            for s in lpaths:
                n = pages_of(s)
                if s not in lread and type(n) is int and 1 <= n <= MAX_PAGE:
                    lread[s] = {'pages': n, 'boxes': {}, 'native': {}}
        vacs = {r[0]: r[4] for r in lrows if r[2] in L.GRATICULE_KINDS and r[0] in lread and ('auto' not in lread[r[0]] or 'circuitReading' not in lread[r[0]])}   # SOG-0855: a read without the circuit epoch is read once more
        if auto is not None and vacs:
            if already is not None:
                already('vacs', sum(1 for r in lrows if r[2] in L.GRATICULE_KINDS and r[0] in lread and 'auto' in lread[r[0]] and 'circuitReading' in lread[r[0]]))
            try:
                got, acounts = auto(vacs, cancelled, lambda part: save('vacs', part)) if checkpoint else auto(vacs, cancelled)
            except Cancelled as e:
                (got, acounts), stopped = (e.partial if isinstance(e.partial, tuple) and len(e.partial) == 2 else ({}, [])), True
            for s, pg in (got or {}).items():
                if s in vacs:
                    lread[s] = {**lread[s], 'auto': pg, 'circuitReading': L.epoch_of(pg) or 0}      # SOG-0863 (E15): the epoch the CHILD returned, never this build's own constant; 0 when it returned none
            for source, code, n in acounts:
                if source in SOURCES and code in CODES:
                    counts.add(source, code, n)
        if iac is not None and not stopped:
            todo = iac_todo(data, lrows, lread)
            if todo:
                if already is not None:
                    already('iacs', sum(1 for r in lrows if r[2] in L.IAC_KINDS and r[0] in lread and 'iac' in lread[r[0]]))
                try:
                    got, icounts = iac(todo, cancelled, lambda part: save('iacs', part)) if checkpoint else iac(todo, cancelled)
                except Cancelled as e:
                    (got, icounts), stopped = (e.partial if isinstance(e.partial, tuple) and len(e.partial) == 2 else ({}, [])), True
                for s, v in (got or {}).items():
                    if s in todo:
                        lread[s] = {**lread[s], 'iac': v}
                for source, code, n in icounts:
                    if source in SOURCES and code in CODES:
                        counts.add(source, code, n)
        if stopped:
            raise Cancelled()
        catalogue, cinfo = read_catalogue(data, counts, pages_of)
    except Cancelled:
        # the reads of the local charts made before the stop are kept in the file of local sources (whole PDFs only): the next pass reads only the others. The chart file itself is
        # left as it was (no half-built file).
        if lread:
            reads = {**held_reads, **lread}
            batch.manifest({'schema': 1, 'tool': tool, 'files': mfiles, 'read': {s: reads[s] for s in sorted(reads)}, 'stopped': True})
        return {'ok': False, 'cancelled': True, 'kept': len(lread), 'failed': counts.failed()}
    lframes = {}
    local = framed(L.entries(lrows, lread, lframes, L.runway_ends(data, lrows)), lframes, geometry)
    reads = {**held_reads, **lread}
    lman_out = {'schema': 1, 'tool': tool, 'files': mfiles, 'read': {s: reads[s] for s in sorted(reads)}}
    folder = os.path.join(data, *FOLDER)
    if not _chain_ok(data, FOLDER):
        return {'ok': False, 'reason': 'unsafe-folder'}
    pinfo = {'present': False, 'entries': 0, 'kept_stale': 0, 'retired': 0, 'refused': False}
    try:
        previous = _previous(folder, pinfo) if os.path.isdir(folder) else None
    except HeldIndex as e:
        batch.manifest(lman_out)      # the reads are kept; the third refusal of a file (`AsideFull`) writes and erases nothing else, and is told with a closed code
        return {'ok': False, 'reason': 'aside-full', 'cause': 'aside-full', 'limit': L.ASIDE_LIMIT} if isinstance(e, L.AsideFull) else {'ok': False, 'reason': 'disk'} if isinstance(e, L.AsideDisk) else {'ok': False, 'reason': 'busy', 'message': 'the file is held open: the previous one is kept'}
    batch.previous(previous)      # the chart file as this pass read it: what another writer changes after this is taken as it is there
    derived = merge(catalogue, framed(review, frames, geometry), native, counts, local)
    if previous:      # what the owner judged survives a new reading of the same PDF
        import charts_verdict
        charts_verdict.keep_judged(data, previous, derived, lambda s: s in lpaths or s in held_shas)
    review_sources = os.path.join(data, *REVIEW, 'sources')
    catalogue_root = os.path.join(data, *CATALOGUE_ROOT)

    def original(sha):
        if on_disk(os.path.join(review_sources, sha + '.pdf'), sha):
            return True
        rel = manifest.get(sha)
        return (isinstance(rel, str) and _catalogue_file(catalogue_root, rel)) or sha in lpaths or sha in held_shas

    stale = retain(previous, derived, original, pinfo) if previous else {}
    current, old = cut(derived, stale, counts)
    pinfo['kept_stale'] = len(old)
    pages = current + old
    pages.sort(key=order_of)
    sized(data, pages, manifest, lpaths)
    doc = {'schema': SCHEMA, 'built': _stamp(now), 'builder': BUILDER, 'nativeReadPages': NATIVE_READ_PAGES,
           'inputs': {'catalogue': {k: cinfo.get(k, 0) if k != 'present' else bool(cinfo.get('present')) for k in ('present', 'entries', 'size', 'mtime')},
                      'review': {**{k: rinfo.get(k, 0) if k != 'present' else bool(rinfo.get('present')) for k in ('present', 'entries', 'size', 'mtime')}, **({'bases': rinfo['bases']} if rinfo.get('bases') else {})},
                      'native': {'present': bool(native), 'pdfs': len({k[0] for k in (native or {})}), 'pages': len(native or {})},
                      'local': {'present': bool(lfiles), 'files': len(lfiles), 'entries': len(local), 'listed': len(L.listing(data, _stamp(now)[:10], Counts()))},
                      'previous': pinfo},
           'refused': counts.listing(), 'pages': pages}
    answer, merged = batch.finish(doc, lman_out, counts, pinfo, cancelled, shield, lambda s: s in lpaths or s in held_shas)      # under the lock of the charts: what this pass derived, merged into the state of NOW (tools/chart_commit.py)
    if answer is not None:
        return {**answer, 'kept': len(lread)} if answer.get('cancelled') else answer
    if not merged:
        return {'ok': True, 'present': False, 'entries': 0, 'previous': 'refused' if pinfo['refused'] else ('read' if previous else 'none'), 'refused': counts.listing()}
    pages = merged
    old = [e for e in pages if e.get('state') == 'stale']
    genres = {g: sum(1 for e in pages if g in e['genres']) for g in GENRES}
    georef = {o: sum(1 for e in pages if e['georef'] and e['georef']['origin'] == o) for o in ORIGINS}
    georef['none'] = sum(1 for e in pages if e['georef'] is None)
    return {'ok': True, 'present': True, 'built': doc['built'], 'entries': len(pages), 'stale': len(old), 'genres': genres, 'georef': georef,
            'refused': counts.listing(), 'failed': counts.failed(), 'previous': 'refused' if pinfo['refused'] else ('read' if previous else 'none')}


def sized(data, pages, manifest=None, local=None):
    """`bytes` of every page whose original is on the disk (the author's retained copy, else the catalogue's file): its size at the build, so that « Superposer » knows its bound before any
    request (SOG-0843 lot 3); no `bytes` without an original. lstat only: nothing is opened."""
    paths = original_paths(data, {e['sha256'] for e in pages}, manifest, local)
    for e in pages:
        st = _lstat_file(paths[e['sha256']], MAX_ORIGINAL) if e['sha256'] in paths else None
        if st is not None and st.st_size >= 1:
            e['bytes'] = st.st_size
        else:
            e.pop('bytes', None)
    return pages


def _catalogue_parts(rel):
    """The components of a relative path of the catalogue manifest (untrusted data), each of a closed form (no '..', no drive, no separator of its own), or None."""
    parts = rel.replace('\\', '/').split('/')
    if not 1 <= len(parts) <= 12 or any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,120}', p) for p in parts):
        return None
    return parts


def _catalogue_path(root, rel):
    """A catalogue original: the relative path of the manifest resolved UNDER the catalogue folder, each component of a closed form, no link on the way, existence is enough. The path, or None."""
    parts = _catalogue_parts(rel)
    if parts is None:
        return None
    cur = root
    for p in parts[:-1]:
        cur = os.path.join(cur, p)
        if not _real_dir(cur):
            return None
    path = os.path.join(cur, parts[-1])
    return path if on_disk(path) else None


def _catalogue_file(root, rel):
    return _catalogue_path(root, rel) is not None


def original_paths(data, shas, manifest=None, local=None):
    """{ sha256: path } of the originals that are on the disk: the author's retained copy `sources/<sha256>.pdf` first, then the file the current catalogue manifest lists under that sha256. The paths are for
    a reader that recomputes the hash of the bytes it reads (`tools/aero_chart_native.py`); nothing here opens a file."""
    data = os.path.realpath(data)
    manifest = read_manifest(data) if manifest is None else manifest
    review_sources = os.path.join(data, *REVIEW, 'sources')
    catalogue_root = os.path.join(data, *CATALOGUE_ROOT)
    out = {}
    for sha in sorted(shas):
        path = os.path.join(review_sources, sha + '.pdf')
        if not on_disk(path, sha):
            rel = manifest.get(sha)
            path = _catalogue_path(catalogue_root, rel) if isinstance(rel, str) else None
        if path is None and local:
            path = local.get(sha)                     # a local chart of the eAIP (aero_chart_local.scan: a real file, its hash taken at this build)
        if path is not None:
            out[sha] = path
    return out


# ------------------------------------------------------------------------------------------------ the original of one page of the file (SOG-0843 lot 3: the launcher's GET route; writes nothing)
ORIGINAL_CODES = {'bad-sha': 400, 'bad-page': 400, 'unknown': 404, 'not-on-disk': 404, 'linked': 403, 'too-large': 413, 'not-pdf': 415, 'hash-mismatch': 409, 'busy': 503}
PAGE_ARG = re.compile(r'[1-9][0-9]{0,3}')
_ORIGINALS = threading.BoundedSemaphore(2)      # two originals read at a time at most, taken without waiting (else « busy »: not now, never a failure)


def _plain_file(data, parts):
    """The lstat of data/<parts> when EVERY link of the chain from data/ is a real folder and the last a regular file with one name (no link, junction or reparse point, nlink 1) of at most
    32 MB; else a closed code: 'linked', 'too-large' or 'not-on-disk'."""
    cur, st = os.path.realpath(data), None
    for i, p in enumerate(parts):
        cur = os.path.join(cur, p)
        try:
            st = os.lstat(cur)
        except OSError:
            return 'not-on-disk'
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & REPARSE:
            return 'linked'
        if not (stat.S_ISDIR(st.st_mode) if i < len(parts) - 1 else stat.S_ISREG(st.st_mode)):
            return 'not-on-disk'
    if st.st_nlink > 1:
        return 'linked'
    return 'too-large' if st.st_size > MAX_ORIGINAL else st


def _original_bytes(data, sha, size):
    """(None, bytes) from the first of the three places that holds the original — the author's retained copy chart-review/sources/<sha256>.pdf (built from the hash), then the file the
    catalogue manifest lists under that hash (confined under aip-replay/), then the local chart of the eAIP the file of local sources names (under local/eaip/ or local/vac/) — or (code, None). The bytes are read ONCE (at most 32 MB + 1), and they are what is hashed and what is served: a file
    swapped between the lstat and the read can only give bytes that hash to the indexed sha256."""
    parts = REVIEW + ('sources', sha + '.pdf')
    st = _plain_file(data, parts)
    if st == 'not-on-disk':
        rel = read_manifest(data).get(sha)
        rel = _catalogue_parts(rel) if isinstance(rel, str) else None
        if rel is not None:
            parts = CATALOGUE_ROOT + tuple(rel)
            st = _plain_file(data, parts)
    if st == 'not-on-disk':                            # the third place: a local chart of the eAIP, named by its hash in the file of local sources (a closed relative path under data/local/eaip|vac)
        import aero_chart_local
        for local in aero_chart_local.rels_of(data, sha) or [None]:      # the same bytes under two names of the manifest (a chart that did not change between two cycles): the one that is on the disk answers
            if local is None:
                return 'not-on-disk', None
            parts = local
            st = _plain_file(data, parts)
            if st != 'not-on-disk':
                break
    if isinstance(st, str):
        return st, None
    try:
        buf = _read_file(os.path.join(os.path.realpath(data), *parts), MAX_ORIGINAL)
    except OSError:
        return 'not-on-disk', None
    if len(buf) > MAX_ORIGINAL:
        return 'too-large', None
    if not buf.startswith(b'%PDF-'):
        return 'not-pdf', None
    if len(buf) != size or hashlib.sha256(buf).hexdigest() != sha:
        return 'hash-mismatch', None
    return None, buf


@contextlib.contextmanager
def original_read(data, sha, page):
    """`with original_read(data, sha, page) as (code, body):` the original of ONE page of the file, for « Superposer » and the screen of the cards: (None, bytes) or (code, None), the code from ORIGINAL_CODES. The key
    { sha256, page } is looked up in the file of pages (never a path or a name from the request); any page the file holds with the size of its original is served (calibrated or not, the
    former page of a reissued card too: `stale`), and only when the bytes read have that size and that hash. The lock of the file is released before the original is read; the token of the two originals is held until the block ends (the
    answer written: a slow client keeps its bytes inside the bound); the server never parses the PDF."""
    code, size = _listed_original(data, sha, page)
    if code:
        yield code, None
        return
    if not _ORIGINALS.acquire(blocking=False):
        yield 'busy', None
        return
    try:
        yield _original_bytes(data, sha, size)
    finally:
        _ORIGINALS.release()


def original(data, sha, page):
    """The same as `original_read`, the token released when it returns: (None, bytes) or (code, None)."""
    with original_read(data, sha, page) as got:
        return got


def _listed_original(data, sha, page):
    """(None, the size of its original) for a page of the file, else (code, None); the lock of the file is taken and released here."""
    if type(sha) is not str or not SHA.fullmatch(sha):
        return 'bad-sha', None
    if type(page) is str and PAGE_ARG.fullmatch(page):
        page = int(page)
    if type(page) is not int or not 1 <= page <= MAX_PAGE:
        return 'bad-page', None
    try:
        doc, _st = _load(data)
    except Refused as r:
        return ('busy' if r.code == 'busy' else 'unknown'), None
    except (OSError, Cancelled):
        return 'unknown', None
    rows = [e for e in (doc or {}).get('pages', []) if e['sha256'] == sha]
    entry = next((e for e in rows if e['page'] == page), None)
    if entry is None:
        return ('bad-page' if rows else 'unknown'), None
    if 'bytes' not in entry:
        return 'not-on-disk', None
    return None, entry['bytes']


# ------------------------------------------------------------------------------------------------ the reader (writes nothing)
def forget_analysis():
    """Drops the document kept: the writer calls it under its lock when it replaces the file (the fingerprint already prevents a stale document: this is the second belt)."""
    _HELD[0] = None


def _analysed(path, cancelled):
    """The analysed document of the file at `path`, under the lock of the analysis. The bytes are always read and fingerprinted (SHA-256): the same bytes as the document kept give the
    same document without a new analysis, other bytes are analysed. ONE document is kept, with no lifetime; a file that does not pass `parse`, or an analysis that is cancelled, keeps nothing."""
    raw = _read_file(path, MAX_FILE)
    key = (path, hashlib.sha256(raw).digest())
    held = _HELD[0]

    if held is not None and held[0] == key:
        return held[1]

    _HELD[0] = None
    doc = parse(raw, cancelled)
    _HELD[0] = (key, doc)

    return doc


def _load(data, cancelled=None):
    """(doc, stat) or (None, None) when absent. A missing folder gives absent and is not created; the file is read in ONE call under the single-analysis lock and closed."""
    path = os.path.join(os.path.realpath(data), *FOLDER, NAME)
    if not _chain_ok(data, FOLDER):
        return None, None
    try:
        st = os.lstat(path)
    except OSError:
        return None, None
    if not stat.S_ISREG(st.st_mode) or getattr(st, 'st_file_attributes', 0) & REPARSE or st.st_size > MAX_FILE:
        raise Refused('too-large' if st.st_size > MAX_FILE else 'bad-file')
    doc = FLIGHT.run(_ANALYSIS, ANALYSIS_WAIT, (path, st.st_size, st.st_mtime_ns, getattr(st, 'st_ino', 0)), lambda: _analysed(path, cancelled))
    if doc is FLIGHT.BUSY:                             # one analysis at a time: a reader waits its turn (bounded), « busy » only beyond; one that waited takes the result
        raise Refused('busy')
    return doc, st


def _outdated(data, inputs):
    """size and mtime of the inputs against what the file recorded: never the content of the author's batch. E16 (SOG-0866): the charts of this workstation
    (`inputs.local`, recorded and now COMPARED): a chart put on the disk, or taken away, since the build makes the file outdated (the number of names listed by the
    rule of the two places, without reading any PDF); a file of before this field (no `listed`) says nothing of the kind."""
    listed = (inputs.get('local') or {}).get('listed')
    if listed is not None:
        import aero_chart_local as L
        if len(L.listing(os.path.realpath(data), _stamp(None)[:10], Counts())) != listed:
            return True
    for sub, key in ((CATALOGUE, 'catalogue'), (REVIEW + ('index.json',), 'review')):
        now = _lstat_file(os.path.join(os.path.realpath(data), *sub), 1 << 40)
        rec = inputs[key]
        if bool(now) != rec['present'] or (now and (now.st_size != rec['size'] or now.st_mtime_ns != rec['mtime'])):
            return True
    return False


def status(data, cancelled=None):
    try:
        doc, _st = _load(data, cancelled)
    except Cancelled:
        return {'ok': False, 'cancelled': True}
    except (Refused, OSError) as r:
        if getattr(r, 'code', None) == 'busy':
            return {'ok': False, 'reason': 'busy'}
        return {'ok': True, 'present': False, 'refused': getattr(r, 'code', 'unreadable')}
    if doc is None:
        return {'ok': True, 'present': False}
    pages = doc['pages']
    genres = {g: sum(1 for e in pages if g in e['genres']) for g in GENRES}
    georef = {o: sum(1 for e in pages if e['georef'] and e['georef']['origin'] == o) for o in ORIGINS}
    georef['none'] = sum(1 for e in pages if e['georef'] is None)
    return {'ok': True, 'present': True, 'built': doc['built'], 'counts': {'entries': len(pages), 'stale': sum(1 for e in pages if e['state'] == 'stale'), 'genres': genres, 'georef': georef},
            'inputs': doc['inputs'], 'outdated': _outdated(data, doc['inputs'])}


def reads_fewer(data):
    """True when the chart file on the disk was built reading fewer pages of each PDF than the code reads now (`nativeReadPages` below NATIVE_READ_PAGES); False when there is no file, a file that cannot be read, or one that
    reads as many. Never an exception, never a path."""
    try:
        doc, _st = _load(data)
    except (Cancelled, Refused, OSError):
        return False
    return doc is not None and doc['nativeReadPages'] < NATIVE_READ_PAGES


def pages(data, icao, cancelled=None):
    """The entries of ONE aerodrome (at most 500), re-validated on every read, never the whole file."""
    if not isinstance(icao, str) or not ICAO.fullmatch(icao):
        return {'ok': False, 'reason': 'bad-icao'}
    try:
        doc, _st = _load(data, cancelled)
    except Cancelled:
        return {'ok': False, 'cancelled': True}
    except (Refused, OSError) as r:
        if getattr(r, 'code', None) == 'busy':
            return {'ok': False, 'reason': 'busy'}
        return {'ok': True, 'present': False, 'refused': getattr(r, 'code', 'unreadable')}
    if doc is None:
        return {'ok': True, 'present': False}
    rows = [e for e in doc['pages'] if e['aerodrome'] == icao][:MAX_RENDERED]
    return {'ok': True, 'present': True, 'built': doc['built'], 'pages': rows}


if __name__ == '__main__':
    print('usage: the builder is the launcher verb base/charts-build', file=sys.stderr)
    sys.exit(2)
