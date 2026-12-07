"""The native calage of a chart PDF, for the per-page chart file (`tools/aero_charts.py`, lot 2 of the Map): the geographic viewports (/VP with a /Measure /GEO) of the first three pages of an original, read through
`tools/pdf_guard.py` ONLY (a bounded child process, `tools/pdf_geo_child.py`; never `proc_pdf.limited`, never pypdf in this process, never in the page).

For each original (a path the file module resolved: the author's retained copy or a catalogue original):
  1. the bytes are read once, at most 32 MB, from a real file (no link, no reparse point) and their SHA-256 must equal the name the sources gave them (`original-mismatch` otherwise: nothing is read);
  2. the bytes go to an OWNED copy under `data/local/upload/` (`aip_capture.staged_pdf`: an unpredictable name, removed after, never served, never synchronised);
  3. `pdf_guard.read_many` reads that copy (one child per PDF: the timeout is the PDF's), the answer is an UNTRUSTED input: it is revalidated here field by field (a closed shape, finite numbers, bounded arrays) before
     `ground_geo.calibration` is asked for anything, and the calage that comes out is a closed record (`origin: native`, a method, a datum, the residual of the four corners with its unit).
A page that carries no geographic viewport has no record. A page with a geographic viewport that cannot be calibrated, or with two different ones, has `None` (counted `native-invalid` by the merge): the page is kept, its
calage is not guessed. A PDF that cannot be read is `native-unreadable`; a missing or too old PDF library is `native-unavailable` once, and nothing else is read (the build goes on without a native calage).
Returns { native: { (sha256, page): record | None }, pages: { sha256: page count }, counts: [(source, code, n)] }: the arguments of `aero_charts.build`. Standard library only."""
import hashlib
import json
import math
import os
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as A  # noqa: E402
import ground_geo  # noqa: E402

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
        if type(x) not in (int, float) or not math.isfinite(x):
            raise ValueError('bad number')
    return v


def viewports_of(text):
    """The viewports of one page from the text the child wrote, revalidated: [ { '/BBox': [...], '/Measure': { ... } } ] in the form `ground_geo.calibration` reads; ValueError on anything else."""
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise ValueError('bad text')
    doc = json.loads(text, parse_constant=lambda name: (_ for _ in ()).throw(ValueError(name)))
    if not isinstance(doc, dict) or set(doc) != {'viewports'} or not isinstance(doc['viewports'], list) or len(doc['viewports']) > MAX_VIEWPORTS:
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
    native, pages, counts = {}, {}, {}

    def count(code, n=1):
        counts[code] = counts.get(code, 0) + n
    clock = clock or time.monotonic
    limit = clock() + (DEADLINE if deadline is None else deadline)
    shas = sorted(originals)
    if len(shas) > MAX_ORIGINALS:
        count('source-too-large', len(shas) - MAX_ORIGINALS)
        shas = shas[:MAX_ORIGINALS]
    for i, sha in enumerate(shas):
        if cancelled is not None and cancelled():
            raise A.Cancelled()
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
                state, record = record_of(viewports_of(text))
            except ValueError:
                state, record = 'invalid', None
            if state != 'none':
                native[(sha, number)] = record
    return {'native': native, 'pages': pages, 'counts': [('native', code, n) for code, n in sorted(counts.items())]}
