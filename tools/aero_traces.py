"""The traces that the author's tool read and reviewed on the VAC, kept in a side file of the per-page chart file for the Map to draw (SOG-0889 (a); the ergonomist's order of 9 Dec 2026).

the side file `traces.json` (in the charts folder of the workstation, under data/local) is derived from the author's batch (`data/local/chart-review/`: `index.json`, `base/<ICAO>.json`, `corrections/<ICAO>.json`; the shape is the one of
`tools/report-vfr/FORMAT-VAC.md`: `vac.charts.<VAC|VACH>.pages[].features[].segments[].vertices[]`, `vac.circuits[]`). It is written by `base/charts-build` after the chart file, read by
`base/charts { action: 'traces', icao }` (read only), and NEVER carries a path, a URL or a picture.

What is kept, and what never is:
  · Only the features of a chart whose status is `reviewed_selection`, of the method `reviewed_pdf_vector_selection` and of a kind in `KINDS`. The automatic candidates (`automatic_track_candidate`)
    are never taken; an unknown kind is dropped and counted.
  · The sub-paths AS PUBLISHED: never joined, closed or smoothed here. A ring that the chart does not draw is not drawn; a sub-path of one vertex is dropped and counted.
  · The hand is READ from the author's circuit rows (`vac.circuits[]`: the same chart kind and hash, the runway one of the feature's) when they give ONE hand; never deduced from the order of the points;
    two hands, or none: no hand (null). The altitude and the height likewise (one value, else null). The arrows are the ones the author placed (`directionArrows`), their position following the
    corrected points.
  · The author's corrections (`corrections/<ICAO>.json`, `points`: a vertex id, the hash of the PDF, the new `[lon, lat]`) are applied to a vertex only when the hash is the one of the chart; else
    the correction is counted `correction-stale` and not applied (the same rule as his tool).
  · A trace is bound to the hash of ITS VAC. The reader says `ok` for a chart only when pages.json lists a CURRENT page of that hash for the aerodrome; a VAC that changed has another hash: `stale`,
    and no trace of it is ever returned.
  · Bounds (an untrusted batch): 64 traces per page, 32 segments per trace, 2 000 vertices per trace, 16 arrows per trace, finite numbers, longitude +-180, latitude +-90. A trace over a bound is
    dropped whole (`trace-too-large`), never cut.
Standard library only."""
import json
import math
import os
import re
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import aero_charts as A  # noqa: E402

SCHEMA = 1
BUILDER = 'charts-traces/1'
NAME = 'traces.json'
FOLDER = A.FOLDER
KINDS = ('circuit', 'report_route', 'helicopter_route')      # the closed list of the traces that the author reviews
CHARTS = ('VAC', 'VACH')
AIRCRAFT = {'VAC': 'fixed', 'VACH': 'rotary'}
HANDS = ('MG', 'MD')
METHOD = 'reviewed_pdf_vector_selection'
MAX_TRACES = 64
MAX_SEGMENTS = 32
MAX_VERTICES = 2000
MAX_ARROWS = 16
MAX_RUNWAYS = 8
MAX_FILE = 32 * 1024 * 1024
MAX_ID = 96
MAX_CORRECTIONS = 4 * 1024 * 1024
STATES = ('ok', 'none', 'stale')
CODES = ('trace-too-large', 'trace-stale', 'trace-kind', 'trace-candidate', 'segment-short', 'correction-stale', 'arrow-unplaced', 'bad-feature', 'source-unreadable', 'source-too-large')
VERTEX = re.compile(r':p\d+:[CL]\d+:s\d+:v\d+$')
SHA = A.SHA
ICAO = A.ICAO
RUNWAY = A.RUNWAY
PLACES = 7                                  # about a centimetre: the coordinates are rounded so that the file stays small


def _num(v, low, high):
    return type(v) in (int, float) and math.isfinite(v) and low <= v <= high


def _lonlat(c):
    return isinstance(c, (list, tuple)) and len(c) == 2 and _num(c[0], -180, 180) and _num(c[1], -90, 90)


def _round(c):
    return [round(float(c[0]), PLACES), round(float(c[1]), PLACES)]


def _bearing(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, [*a, *b])
    return math.degrees(math.atan2(math.sin(lon2 - lon1) * math.cos(lat2), math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1))) % 360


class Tally:
    def __init__(self):
        self.rows = {}

    def add(self, code, n=1):
        self.rows[code] = self.rows.get(code, 0) + n

    def listing(self):
        return [{'code': c, 'count': n} for c, n in sorted(self.rows.items()) if c in CODES][:len(CODES)]


# ------------------------------------------------------------------------------------------------ the derivation
def _corrections(doc, sha, kind, tally):
    """{ vertex id: [lon, lat] }: the corrections of the author that apply to the chart of this hash; the others are counted stale (only those that name a vertex)."""
    out = {}
    for c in (doc.get('points') if isinstance(doc, dict) else None) or []:
        if not isinstance(c, dict) or not isinstance(c.get('id'), str) or c.get('chartKind', kind) != kind:      # a correction names its chart (VAC or VACH): it is only judged for that chart
            continue
        if c.get('sourceSha256') == sha and _lonlat(c.get('coordinates')):
            out[c['id']] = _round(c['coordinates'])
        elif VERTEX.search(c['id']) and c.get('sourceSha256') != sha:
            tally.add('correction-stale')
    return out


def _runways(f):
    rs = f.get('runways')
    return [r for r in rs if isinstance(r, str) and RUNWAY.fullmatch(r)][:MAX_RUNWAYS] if isinstance(rs, list) else []


def _attributes(rows, kind, sha, runways):
    """(hand, altitudeFt, heightFt) read from the circuit rows of the author for these runways: a value only when ONE value is published, else None (never a choice between two)."""
    mine = [r for r in rows if isinstance(r, dict) and r.get('chartKind') == kind and r.get('sourceSha256') in (None, sha) and r.get('runway') in runways]

    def one(key, ok):
        vals = {r.get(key) for r in mine if ok(r.get(key))}
        return next(iter(vals)) if len(vals) == 1 else None
    return one('hand', lambda v: v in HANDS), one('altitudeFt', lambda v: type(v) is int and 0 <= v <= 60000), one('heightFt', lambda v: type(v) is int and 0 <= v <= 60000)


def _trace(f, kind, sha, rows, fixes, tally):
    """One reviewed feature -> one trace, or None (counted)."""
    fid = f.get('id')
    segs = f.get('segments')
    if not isinstance(fid, str) or not 0 < len(fid) <= MAX_ID or not isinstance(segs, list):
        tally.add('bad-feature')
        return None
    if len(segs) > MAX_SEGMENTS:
        tally.add('trace-too-large')
        return None
    out, byid, total = [], {}, 0
    for s in segs:
        vs = s.get('vertices') if isinstance(s, dict) else None
        if not isinstance(vs, list):
            tally.add('bad-feature')
            return None
        pts = []
        for v in vs:
            c = fixes.get(v.get('id')) if isinstance(v, dict) and isinstance(v.get('id'), str) else None
            c = c or (v.get('coordinates') if isinstance(v, dict) else None)
            if not _lonlat(c):
                tally.add('bad-feature')
                return None
            pts.append(_round(c))
            if isinstance(v.get('id'), str):
                byid[v['id']] = pts[-1]
        total += len(pts)
        if total > MAX_VERTICES:
            tally.add('trace-too-large')
            return None
        if len(pts) < 2:
            tally.add('segment-short')
            continue
        out.append(pts)
    if not out:
        return None
    arrows = []
    for m in (f.get('directionArrows') or [])[:MAX_ARROWS + 1]:
        a, b = (byid.get(m.get('anchorVertexRef')), byid.get(m.get('fromVertexRef'))) if isinstance(m, dict) and isinstance(m.get('anchorVertexRef'), str) and isinstance(m.get('fromVertexRef'), str) else (None, None)
        off, fro = (m.get('anchorOffsetLonLat'), m.get('fromOffsetLonLat')) if isinstance(m, dict) else (None, None)
        if a is None or b is None or not _lonlat(off) or not _lonlat(fro):
            tally.add('arrow-unplaced')
            continue
        at = [a[0] + off[0], a[1] + off[1]]
        start = [b[0] + fro[0], b[1] + fro[1]]
        if not _lonlat(at) or not _lonlat(start) or at == start:
            tally.add('arrow-unplaced')
            continue
        arrows.append({'at': _round(at), 'azimuth': round(_bearing(start, at), 1)})
    if len(arrows) > MAX_ARROWS:
        tally.add('trace-too-large')
        return None
    runways = _runways(f)
    hand, alt, hgt = _attributes(rows, kind, sha, runways) if f.get('kind') == 'circuit' else (None, None, None)
    page = f.get('pdfPage')
    return {'id': fid, 'kind': f['kind'], 'aircraft': AIRCRAFT[kind], 'runways': runways, 'hand': hand, 'altitudeFt': alt, 'heightFt': hgt,
            'page': page if type(page) is int and 1 <= page <= A.MAX_PAGE else None, 'segments': out, 'arrows': arrows}


def derive(baf, corr, tally):
    """{ 'VAC': { sha256, aircraft, traces: [...] }, 'VACH': ... } of ONE aerodrome's base file of the author; {} when nothing is drawable."""
    vac = baf.get('vac') if isinstance(baf, dict) else None
    charts = vac.get('charts') if isinstance(vac, dict) else None
    out = {}
    if not isinstance(charts, dict):
        return out
    rows = vac.get('circuits') if isinstance(vac.get('circuits'), list) else []
    for kind in CHARTS:
        ch = charts.get(kind)
        src = ch.get('source') if isinstance(ch, dict) else None
        sha = src.get('sha256') if isinstance(src, dict) else None
        if not isinstance(ch, dict) or ch.get('status') != 'reviewed_selection' or not isinstance(sha, str) or not SHA.fullmatch(sha) or not isinstance(ch.get('pages'), list):
            continue
        fixes = _corrections(corr, sha, kind, tally)
        traces = []
        for p in ch['pages']:
            n = 0
            for f in (p.get('features') if isinstance(p, dict) else None) or []:
                if not isinstance(f, dict):
                    tally.add('bad-feature')
                    continue
                if f.get('extractionMethod') != METHOD:
                    tally.add('trace-candidate')
                    continue
                if f.get('kind') not in KINDS:
                    tally.add('trace-kind')
                    continue
                if f.get('sourceSha256') != sha:
                    tally.add('trace-stale')
                    continue
                n += 1
                if n > MAX_TRACES:
                    tally.add('trace-too-large')
                    continue
                t = _trace({**f, 'pdfPage': f.get('pdfPage', p.get('pdfPage'))}, kind, sha, rows, fixes, tally)
                if t:
                    traces.append(t)
        if traces:
            out[kind] = {'sha256': sha, 'aircraft': AIRCRAFT[kind], 'traces': traces}
    return out


# ------------------------------------------------------------------------------------------------ the file (builder AND reader validate the same way)
def check_doc(doc):
    """The document, or Refused: the exact shape that `build` writes. A file of the data folder is untrusted."""
    A._exact(doc, ('schema', 'built', 'builder', 'inputs', 'refused', 'aerodromes'))
    if doc['schema'] != SCHEMA or doc['builder'] != BUILDER or not isinstance(doc['built'], str) or not A.BUILT.fullmatch(doc['built']):
        raise A.Refused('bad-value')
    if not isinstance(doc['aerodromes'], dict) or len(doc['aerodromes']) > A.MAX_AERODROMES:
        raise A.Refused('bad-shape')
    for icao, ad in doc['aerodromes'].items():
        A._text(icao, ICAO, 5)
        A._exact(ad, ('charts',))
        if not isinstance(ad['charts'], dict) or not set(ad['charts']) <= set(CHARTS):
            raise A.Refused('bad-shape')
        for kind, ch in ad['charts'].items():
            A._exact(ch, ('sha256', 'aircraft', 'traces'))
            A._text(ch['sha256'], SHA, 64)
            if ch['aircraft'] != AIRCRAFT[kind] or not isinstance(ch['traces'], list) or len(ch['traces']) > MAX_TRACES * 64:
                raise A.Refused('bad-value')
            for t in ch['traces']:
                _check_trace(t, kind)
    return doc


def _check_trace(t, kind):
    A._exact(t, ('id', 'kind', 'aircraft', 'runways', 'hand', 'altitudeFt', 'heightFt', 'page', 'segments', 'arrows'))
    A._text(t['id'], None, MAX_ID)
    if not t['id'] or t['kind'] not in KINDS or t['aircraft'] != AIRCRAFT[kind] or t['hand'] not in (None, *HANDS):
        raise A.Refused('bad-value')
    if not isinstance(t['runways'], list) or len(t['runways']) > MAX_RUNWAYS:
        raise A.Refused('bad-shape')
    for r in t['runways']:
        A._text(r, RUNWAY, 3)
    for key in ('altitudeFt', 'heightFt'):
        if t[key] is not None:
            A._int(t[key], 0, 60000)
    if t['page'] is not None:
        A._int(t['page'], 1, A.MAX_PAGE)
    if not isinstance(t['segments'], list) or not 1 <= len(t['segments']) <= MAX_SEGMENTS or not isinstance(t['arrows'], list) or len(t['arrows']) > MAX_ARROWS:
        raise A.Refused('bad-shape')
    total = 0
    for s in t['segments']:
        if not isinstance(s, list) or len(s) < 2:
            raise A.Refused('bad-shape')
        total += len(s)
        if total > MAX_VERTICES:
            raise A.Refused('bad-shape')
        if not all(_lonlat(c) for c in s):
            raise A.Refused('bad-value')
    for a in t['arrows']:
        A._exact(a, ('at', 'azimuth'))
        if not _lonlat(a['at']) or not _num(a['azimuth'], 0, 360):
            raise A.Refused('bad-value')


def build(data, now=None, cancelled=None):
    """Derive from the author's batch and replace the side file traces.json (the charts folder of the workstation). { ok, present, aerodromes, traces, refused } or { ok: False, reason }; no batch: no file (an old one is removed)."""
    data = os.path.realpath(data)
    tally = Tally()
    base = os.path.join(data, *A.REVIEW)
    index_path = os.path.join(base, 'index.json')
    st = A._lstat_file(index_path, 1 << 40)
    folder = os.path.join(data, *FOLDER)
    target = os.path.join(folder, NAME)
    if st is None or not A._chain_ok(data, A.REVIEW) or not A._chain_ok(data, FOLDER):
        _remove(target)
        return {'ok': True, 'present': False, 'aerodromes': 0, 'traces': 0, 'refused': []}
    budget = A.Budget()
    try:
        if st.st_size > A.MAX_INDEX:
            raise A.Refused('source-too-large')
        budget.take(st.st_size)
        index = A._strict(A._read_file(index_path, A.MAX_INDEX), A.MAX_INDEX, depth=16, chars=False)
        ads = index['aerodromes']
        if not isinstance(ads, list) or len(ads) > A.MAX_AERODROMES:
            raise A.Refused('source-too-large')
    except (OSError, A.Refused, KeyError, TypeError):
        tally.add('source-unreadable')
        return {'ok': False, 'reason': 'source-unreadable', 'refused': tally.listing()}
    out = {}
    for ad in sorted((a for a in ads if isinstance(a, dict) and isinstance(a.get('icao'), str) and ICAO.fullmatch(a['icao'])), key=lambda a: a['icao']):
        if cancelled is not None and cancelled():
            return {'ok': False, 'cancelled': True}
        icao = ad['icao']
        try:
            baf = A._review_file(base, 'base', icao, A.MAX_BASE, budget)
            corr = A._review_file(base, 'corrections', icao, MAX_CORRECTIONS, budget)
        except A.Refused as r:
            tally.add('source-too-large' if r.code == 'source-too-large' else 'source-unreadable')
            if r.code == 'source-too-large':
                break
            continue
        except (OSError, KeyError, TypeError, ValueError):
            tally.add('source-unreadable')
            continue
        try:
            charts = derive(baf, corr, tally) if baf is not None else {}
        except (TypeError, KeyError, ValueError, AttributeError, IndexError):      # one damaged file of the author never empties the other aerodromes
            tally.add('source-unreadable')
            continue
        if charts:
            out[icao] = {'charts': charts}
    traces = sum(len(c['traces']) for a in out.values() for c in a['charts'].values())
    if not out:
        _remove(target)
        return {'ok': True, 'present': False, 'aerodromes': 0, 'traces': 0, 'refused': tally.listing()}
    doc = {'schema': SCHEMA, 'built': A._stamp(now), 'builder': BUILDER, 'inputs': {'review': {'size': st.st_size, 'mtime': st.st_mtime_ns}}, 'refused': tally.listing(), 'aerodromes': out}
    try:
        raw = A.serialise(doc)
        if len(raw) > MAX_FILE:
            return {'ok': False, 'reason': 'too-large', 'refused': tally.listing()}
        check_doc(A._strict(raw, MAX_FILE, depth=12))      # the builder never writes what the reader would refuse
    except A.Refused as r:
        return {'ok': False, 'reason': 'invalid-output', 'code': r.code}
    try:
        if A._lstat_file(target, MAX_FILE) is not None and A._read_file(target, MAX_FILE) == raw:
            return {'ok': True, 'present': True, 'aerodromes': len(out), 'traces': traces, 'refused': tally.listing(), 'same': True, 'hands': hand_findings(out, xml_circuits(data))}
    except OSError:
        pass
    os.makedirs(folder, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.traces-', suffix='.tmp', dir=folder)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        if not A._replace(temp, target, cancelled):
            return {'ok': False, 'reason': 'busy'}
    except A.Cancelled:
        return {'ok': False, 'cancelled': True}
    finally:
        try:
            os.remove(temp)
        except OSError:
            pass
    return {'ok': True, 'present': True, 'aerodromes': len(out), 'traces': traces, 'refused': tally.listing(), 'hands': hand_findings(out, xml_circuits(data))}


def json_load(data):
    """The file as written (for the cases and the tools): the validated document, or None."""
    try:
        return check_doc(A._strict(A._read_file(os.path.join(os.path.realpath(data), *FOLDER, NAME), MAX_FILE), MAX_FILE, depth=12))
    except (OSError, A.Refused):
        return None


def _remove(target):
    try:
        if A._lstat_file(target, MAX_FILE) is not None:
            os.remove(target)
    except OSError:
        pass


# ------------------------------------------------------------------------------------------------ the finding of a hand that the two sources do not give alike
MAX_XML = 8 * 1024 * 1024
HAND_WORD = {'MG': 'left', 'MD': 'right'}      # the XML file says left / right (the sense of the points); the author's rows say MG / MD


def xml_circuits(data):
    """{ ICAO: [circuit] } of the extraction file `data/local/upload/vfr_circuits.xml` (the same bounded, strict read as the verb vfr/circuits: a real file, at most its bound, never a link); {} when there is none or it is refused.
    The circuits of an aerodrome whose VAC changed since the file was read (`obsolete`) are already left out by the parser."""
    import vfr_circuits
    path = os.path.join(os.path.realpath(data), 'local', 'upload', 'vfr_circuits.xml')
    st = A._lstat_file(path, min(MAX_XML, vfr_circuits.MAX_BYTES))
    if st is None or not A._chain_ok(data, ('local', 'upload')):
        return {}
    try:
        res, _warn = vfr_circuits.parse_bytes(A._read_file(path, vfr_circuits.MAX_BYTES), vfr_circuits.compiled_sha(os.path.realpath(data)))
    except (OSError, vfr_circuits.Refused):
        return {}
    return {icao: v['circuits'] for icao, v in res['aerodromes'].items() if v.get('circuits')}


def hand_findings(aerodromes, xml):
    """{ ICAO: [runway] }: the runways where the hands that the reviewed circuit traces give (MG / MD, read from the author's rows) and the hands that the circuits of the extraction file give, for the same aircraft kind (the
    file's `both` counts for either), have NOTHING in common. Two published hands on a runway (two traces, or two circuits) are not a gap: a finding needs both sides to give a hand and the sets to be disjoint. Between these two
    sources ONLY, once per aerodrome and runway."""
    out = {}
    for icao, ad in aerodromes.items():
        relu = {}
        for ch in ad['charts'].values():
            for t in ch['traces']:
                if t['kind'] == 'circuit' and t['hand'] in HAND_WORD:
                    for r in t['runways']:
                        relu.setdefault((r, t['aircraft']), set()).add(HAND_WORD[t['hand']])
        for (r, aircraft), hands in relu.items():
            seen = {c['hand'] for c in xml.get(icao, []) if c.get('hand') in ('left', 'right') and r in (c.get('runways') or []) and c.get('aircraft') in (aircraft, 'both')}
            if seen and not hands & seen and r not in out.setdefault(icao, []):
                out[icao].append(r)
    return {k: sorted(v) for k, v in out.items() if v}


# ------------------------------------------------------------------------------------------------ the read (read only)
def read(data, icao, cancelled=None):
    """The traces of ONE aerodrome, for the Map: { ok: True, state: 'ok' | 'none' | 'stale', built, charts: [{ kind, aircraft, sha256, state: 'ok' | 'stale', traces }] } or { ok: False, reason }.
    `ok`: at least one chart of a current VAC (a current page of pages.json of that hash) with traces; `stale`: traces exist but only for a VAC that is no longer the one in force (never returned);
    `none`: no file, or nothing for this aerodrome. A chart that is `stale` carries no trace."""
    if not isinstance(icao, str) or not ICAO.fullmatch(icao):
        return {'ok': False, 'reason': 'bad-icao'}
    path = os.path.join(os.path.realpath(data), *FOLDER, NAME)
    if not A._chain_ok(data, FOLDER):
        return {'ok': False, 'reason': 'unreadable'}
    st = A._lstat_file(path, MAX_FILE)
    if st is None:
        try:
            os.lstat(path)
        except OSError:
            return {'ok': True, 'state': 'none', 'charts': []}
        return {'ok': False, 'reason': 'unreadable'}
    try:
        doc = check_doc(A._strict(A._read_file(path, MAX_FILE), MAX_FILE, depth=12))
    except (OSError, A.Refused):
        return {'ok': False, 'reason': 'unreadable'}
    ad = doc['aerodromes'].get(icao)
    if ad is None:
        return {'ok': True, 'state': 'none', 'built': doc['built'], 'charts': []}
    pg = A.pages(data, icao, cancelled)
    if pg.get('cancelled') or pg.get('reason') == 'busy':
        return {'ok': False, 'reason': 'busy'}
    current = {e['sha256'] for e in pg.get('pages', []) if e.get('state') == 'current'} if pg.get('present') else set()
    charts = [{'kind': k, 'aircraft': c['aircraft'], 'sha256': c['sha256'], 'state': 'ok' if c['sha256'] in current else 'stale', 'traces': c['traces'] if c['sha256'] in current else []}
              for k, c in sorted(ad['charts'].items())]
    return {'ok': True, 'state': 'ok' if any(c['state'] == 'ok' for c in charts) else 'stale', 'built': doc['built'], 'charts': charts}


if __name__ == '__main__':
    print('usage: the builder is the launcher verb base/charts-build', file=sys.stderr)
    sys.exit(2)
