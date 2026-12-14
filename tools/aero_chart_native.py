"""The native calage of a chart PDF, for the per-page chart file (`tools/aero_charts.py`, lot 2 of the Map): the geographic viewports (/VP with a /Measure /GEO) of the first three pages of an original, read through
`tools/pdf_guard.py` ONLY (a bounded child process, `tools/pdf_geo_child.py`; never `proc_pdf.limited`, never pypdf in this process, never in the page).

For each original (a path the file module resolved: the author's retained copy or a catalogue original):
  1. the bytes are read once, at most 32 MB, from a real file (no link, no reparse point) and their SHA-256 must equal the name the sources gave them (`original-mismatch` otherwise: nothing is read);
  2. the bytes go to an OWNED copy under `data/local/upload/` (`aip_capture.staged_pdf`: an unpredictable name, removed after, never served, never synchronised);
  3. `pdf_guard.read_many` reads that copy (one child per PDF: the timeout is the PDF's), the answer is an UNTRUSTED input: it is revalidated here field by field (a closed shape, finite numbers, bounded arrays) before
     `ground_geo.calibration` is asked for anything, and the calage that comes out is a closed record (`origin: native`, a method, a datum, the residual of the four corners with its unit).
A page that carries no geographic viewport has no record. A page with a geographic viewport that cannot be calibrated, or with two different ones, has `None` (counted `native-invalid` by the merge): the page is kept, its
calage is not guessed. A PDF that cannot be read is `native-unreadable`; a missing or too old PDF library is `native-unavailable` once, and nothing else is read (the build goes on without a native calage).
Returns { native: { (sha256, page): record | None }, pages: { sha256: page count }, geometry: { (sha256, page): { media, crop, rotate } }, counts: [(source, code, n)] }: the arguments of
`aero_charts.build`. A native record carries the frame of its viewport (`frame: 'bl'`, `box`, `corners`) when it has one; `geometry` (the first three pages) lets the build put the author's calages in the same
frame (SOG-0843 lot 3). Standard library only."""
import hashlib
import os
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as A  # noqa: E402
import ground_geo  # noqa: E402
import safe_json  # noqa: E402

CHILD = os.path.join(TOOLS, 'pdf_geo_child.py')
TIMEOUT = 60                           # seconds for ONE PDF (the child of one PDF)
MAX_TEXT = 100_000                     # characters of the answer of one page
MAX_VIEWPORTS = 16
MAX_NUMBERS = 16
MAX_PAGES_OF = 100_000
DEADLINE = 7200                        # seconds for ALL the PDFs of one build (two hours): past it the PDFs not yet read are counted `source-too-large` and the build goes on without them
MAX_ORIGINALS = 5000                   # PDFs read in one build: one child process each; the rest is counted `source-too-large`, not read
VIEWPORT_KEYS = {'/BBox', '/Measure'}
MEASURE_KEYS = {'/Subtype', '/GCS', '/LPTS', '/GPTS', '/Bounds'}
ARRAYS = ('/LPTS', '/GPTS', '/Bounds')


def _numbers(v):
    """None, or a list of at most MAX_NUMBERS finite numbers (a boolean is not one)."""
    if v is None:
        return None
    if not isinstance(v, list) or len(v) > MAX_NUMBERS:
        raise ValueError('bad array')
    for x in v:
        if type(x) not in (int, float) or not -A.MAX_COORD <= x <= A.MAX_COORD:      # bounds only (`isfinite` of a huge integer overflows)
            raise ValueError('bad number')
    return v


def viewports_of(text):
    """The viewports of one page from the text the child wrote, revalidated: [ { '/BBox': [...], '/Measure': { ... } } ] in the form `ground_geo.calibration` reads; ValueError on anything else."""
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise ValueError('bad text')
    doc, why = safe_json.loads(text)      # the common reader: NaN, Infinity, a text nested too deep (the child bounds it; the parent does not trust that) are unreadable
    if why:
        raise ValueError('unreadable')
    if not isinstance(doc, dict) or not {'viewports'} <= set(doc) <= {'viewports', 'box'} or not isinstance(doc['viewports'], list) or len(doc['viewports']) > MAX_VIEWPORTS:
        raise ValueError('bad shape')
    out = []
    for vp in doc['viewports']:
        if not isinstance(vp, dict) or not set(vp) <= VIEWPORT_KEYS:
            raise ValueError('bad viewport')
        one = {}
        box = _numbers(vp.get('/BBox'))
        if box is not None:
            one['/BBox'] = box
        m = vp.get('/Measure')
        if m is not None:
            if not isinstance(m, dict) or not set(m) <= MEASURE_KEYS:
                raise ValueError('bad measure')
            measure = {}
            sub = m.get('/Subtype')
            if sub is not None:
                if not isinstance(sub, str) or len(sub) > 32:
                    raise ValueError('bad subtype')
                measure['/Subtype'] = sub
            gcs = m.get('/GCS')
            if gcs is not None:
                if not isinstance(gcs, dict) or not set(gcs) <= {'/Type', '/EPSG'}:
                    raise ValueError('bad gcs')
                kind, epsg = gcs.get('/Type'), gcs.get('/EPSG')
                if (kind is not None and (not isinstance(kind, str) or len(kind) > 32)) or (epsg is not None and (type(epsg) is not int or not 0 <= epsg <= 1_000_000)):
                    raise ValueError('bad gcs value')
                measure['/GCS'] = {k: v for k, v in (('/Type', kind), ('/EPSG', epsg)) if v is not None}
            for k in ARRAYS:
                n = _numbers(m.get(k))
                if n is not None:
                    measure[k] = n
            one['/Measure'] = measure
        out.append(one)
    return out


def box_of(text):
    """The geometry of one page from the text the child wrote, revalidated (SOG-0843 lot 3): { 'media': [x0, y0, x1, y1], 'crop': [x0, y0, x1, y1], 'rotate': 0 | 90 | 180 | 270 } in PDF user space,
    the CropBox cut to the MediaBox as a viewer draws it; None when the page has none or when anything is not exactly that (nine finite numbers, ordered boxes of at least one point, a /Rotate that is a whole
    multiple of 90). Never an error of the page: its calage is kept, only the frame of the drawn page is missing."""
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        return None
    doc, why = safe_json.loads(text)
    if why:
        return None
    v = doc.get('box') if isinstance(doc, dict) else None
    if not isinstance(v, list) or len(v) != 9 or any(type(x) not in (int, float) or not -A.MAX_COORD <= x <= A.MAX_COORD for x in v):
        return None
    media, crop, rotate = [float(x) for x in v[:4]], [float(x) for x in v[4:8]], v[8]
    if type(rotate) is not int or rotate % 90:
        return None
    crop = [max(media[0], crop[0]), max(media[1], crop[1]), min(media[2], crop[2]), min(media[3], crop[3])]
    if any(b[2] - b[0] < 1 or b[3] - b[1] < 1 for b in (media, crop)):
        return None
    return {'media': media, 'crop': crop, 'rotate': rotate % 360}


def frame_of(viewports):
    """The frame of a native calage (SOG-0843 lot 3): { frame: 'bl', box, corners } — the box of the geographic viewport in PDF user space and the longitude and latitude of its four corners
    ((x0, y0), (x1, y0), (x1, y1), (x0, y1)), from `ground_geo.position`; None when the page has not exactly one calibration (the same judgement as record_of)."""
    geo = [v for v in viewports if v.get('/Measure', {}).get('/Subtype') == '/GEO']
    if not geo:
        return None
    try:
        cal = ground_geo.calibration(geo[0])
        x0, y0, x1, y1 = (float(v) for v in cal['bbox'])
        corners = [ground_geo.position(cal, xy) for xy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    except Exception:      # noqa: BLE001  (a refusal of the calibration: no frame)
        return None
    out = {'frame': 'bl', 'box': [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], 'corners': corners}
    if (x0, y0, x1, y1) != tuple(out['box']):
        return None      # a viewport box given upside down: drawn nowhere rather than mirrored
    return out


def record_of(viewports):
    """The calage of ONE page from its viewports: (state, record). 'none': no geographic viewport; 'ok': one calibration (or several identical ones); 'invalid': a geographic viewport that cannot be
    calibrated, or two different calibrations (an inset map): the page keeps no native calage and the merge counts it."""
    geo = [v for v in viewports if v.get('/Measure', {}).get('/Subtype') == '/GEO']
    if not geo:
        return 'none', None
    found = []
    for vp in geo:
        try:
            cal = ground_geo.calibration(vp)
        except Exception:      # noqa: BLE001  (a refusal of the calibration, whatever its reason: this viewport has no calage)
            return 'invalid', None
        found.append(cal)
    first = found[0]
    if any((c['bbox'], c['origin'], c['dx'], c['dy'], c['epsg']) != (first['bbox'], first['origin'], first['dx'], first['dy'], first['epsg']) for c in found[1:]):
        return 'invalid', None
    record = {'origin': 'native', 'method': first['method'], 'datum': first['datum'], 'residual': float(first['control_residual']), 'unit': first['control_residual_unit']}
    try:
        A.check_georef(record)
    except A.Refused:
        return 'invalid', None
    return 'ok', record


def _bytes(path, sha):
    """The bytes of an original (a real file, at most 32 MB) if their SHA-256 is its name, else None."""
    st = A._lstat_file(path, A.MAX_ORIGINAL)
    if st is None:
        return None
    try:
        with open(path, 'rb') as f:
            body = f.read(A.MAX_ORIGINAL + 1)
    except OSError:
        return None
    if len(body) > A.MAX_ORIGINAL or hashlib.sha256(body).hexdigest() != sha:
        return b''
    return body


def read(data, originals, cancelled=None, versions_of=None, child=None, progress=None, deadline=None, clock=None):
    """Read the native calage of every original ({ sha256: path }, at most MAX_ORIGINALS of them); see the header for what is returned. `cancelled()` is looked at before each PDF (raises
    `aero_charts.Cancelled`); `progress(done, total)` is told before each PDF; `deadline` (seconds, DEADLINE by default) bounds the whole read; `versions_of`, `child` and `clock` are for the cases only (the child script is always one of this repository in the launcher)."""
    import aip_capture
    import pdf_guard
    native, pages, geometry, counts = {}, {}, {}, {}

    def count(code, n=1):
        counts[code] = counts.get(code, 0) + n
    clock = clock or time.monotonic
    limit = clock() + (DEADLINE if deadline is None else deadline)
    shas = sorted(originals)
    if len(shas) > MAX_ORIGINALS:
        count('source-too-large', len(shas) - MAX_ORIGINALS)
        shas = shas[:MAX_ORIGINALS]
    for i, sha in enumerate(shas):
        if cancelled is not None and cancelled():      # what was read is handed with the stop, so that the build keeps it
            raise A.Cancelled({'native': native, 'pages': pages, 'geometry': geometry, 'counts': [('native', code, n) for code, n in sorted(counts.items())]})
        if clock() > limit:      # one PDF is bounded by its own timeout; the whole read by this one
            count('source-too-large', len(shas) - i)
            break
        if progress is not None:
            progress(i, len(shas))
        body = _bytes(originals[sha], sha)
        if body is None:
            count('native-unreadable')
            continue
        if body == b'':
            count('original-mismatch')
            continue
        try:
            with aip_capture.staged_pdf(body, data) as (root, path):
                res = pdf_guard.read_many(str(root), [str(path)], pack=1, timeout=TIMEOUT, child=child or CHILD, versions_of=versions_of)[0]
        except pdf_guard.PdfError as e:
            if e.reason in ('missing', 'version', 'failed'):          # the library, or its bounds file: nothing else can be read
                count('native-unavailable')
                break
            count('native-unreadable')
            continue
        except (OSError, ValueError):
            count('native-unreadable')
            continue
        if not isinstance(res, dict) or 'error' in res or type(res.get('pages')) is not int or not 1 <= res['pages'] <= MAX_PAGES_OF or not isinstance(res.get('texts'), list):
            count('native-unreadable')
            continue
        pages[sha] = min(res['pages'], A.MAX_PAGE)
        for number, text in enumerate(res['texts'][:A.NATIVE_READ_PAGES], 1):
            try:
                viewports = viewports_of(text)
                state, record = record_of(viewports)
            except ValueError:
                state, record = 'invalid', None
            if state == 'ok':
                frame = frame_of(viewports)
                if frame is not None:
                    try:
                        record = A.check_georef({**record, **frame})
                    except A.Refused:
                        pass      # a frame out of the bounds of the file: the calage is kept, the page is not drawn
            if state != 'none':
                native[(sha, number)] = record
            g = box_of(text)
            if g is not None:
                geometry[(sha, number)] = g
    return {'native': native, 'pages': pages, 'geometry': geometry, 'counts': [('native', code, n) for code, n in sorted(counts.items())]}
