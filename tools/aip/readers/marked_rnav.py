"""RNAV tables with marked spaced DMS points and prefixed track pairs.

Page ownership, footer route and amendment are printed on every page. Files,
PDF extraction, native acquisition and installation belong to the caller.
"""

DECLARATION = {'contract': 'v1', 'cases': ['aip_marked_rnav']}
import re
from aip.common import Refusal, lines_of
from aip import pdf_tables as fields
from aip.native_columns import enrich

FAMILY = 'marked_rnav'
MAX_PAGES = 200
_HEAD = re.compile(r'ENR (3\.[123]) - ([A-Z]{1,2}[0-9]{1,4}[A-Z]?) - ([0-9]{1,3})\Z', re.A)
_AMDT = re.compile(r'(?:AIRAC )?AMDT ([0-9]{1,4})\Z', re.A)
_POS = re.compile(r'([0-9]{2}) ([0-9]{2}) ([0-9]{2}(?:\.[0-9]{1,3})?) ?([NS]) ([0-9]{3}) ([0-9]{2}) ([0-9]{2}(?:\.[0-9]{1,3})?) ?([EW])\Z', re.A)
_PAIR = re.compile(r'([0-9]{3}|-) / ([0-9]{3}|-)\Z', re.A)
_DIST = re.compile(r'[0-9]{1,4}(?:\.[0-9]{1,2})?\Z', re.A)
EXTRA = ('nm', 'trk', 'page', 'magTracks', 'dir', 'levelDirections', 'directionEvidence', 'directionFloors', 'directionBands')


def identify(texts, profile):
    """Identify printed ownership, contiguous route pages and dated amendments."""
    if not isinstance(texts, (list, tuple)) or not texts or any(not isinstance(t, str) for t in texts):
        raise Refusal('not-enr', 'no readable pages')
    if len(texts) > MAX_PAGES or any(len(t) > 200000 for t in texts):
        raise Refusal('too-many-pages', 'page bounds exceeded')
    amendments = []; seen = set(); previous = None; part = None
    for page, text in enumerate(texts, 1):
        lines = lines_of(text); ownership = ' '.join(lines[:8]).casefold()
        if 'aip' not in ownership or profile['country'].casefold() not in ownership or profile['publisher'].casefold() not in ownership:
            raise Refusal('not-enr', 'printed country or publisher differs')
        heads = [m for line in lines[-8:] if (m := _HEAD.fullmatch(line))]
        if len(heads) != 1:
            raise Refusal('not-enr', 'missing or ambiguous printed route heading')
        head = heads[0]; key = (head[2], int(head[3]))
        if key in seen or part and part != head[1]:
            raise Refusal('not-enr', 'duplicate route page or mixed part')
        if key[1] != 1 and (previous is None or key != (previous[0], previous[1] + 1)):
            raise Refusal('not-enr', 'route continuation has no adjacent predecessor')
        if key[1] == 1 and (any(route == key[0] for route, _ in seen) or head[2] not in lines[:-4]):
            raise Refusal('not-enr', 'route is repeated or absent from its table')
        dates = []; numbers = []
        for line in lines[-8:]:
            if match := fields.DATE.fullmatch(line):
                year = int(match[3]); year += 2000 if year < 100 else 0
                if day := fields.core.date_of(match[1], match[2], year):
                    dates.append(day)
            if match := _AMDT.fullmatch(line):
                numbers.append(match[1])
        if len(set(dates)) != 1 or len(set(numbers)) != 1:
            raise Refusal('no-amendment', 'page amendment or date unreadable')
        part = head[1]; previous = key; seen.add(key)
        amendments.append({'page': page, 'route': head[2], 'sequence': key[1], 'date': dates[0], 'amdt': numbers[0]})
    latest = max(amendments, key=lambda a: (a['date'], int(a['amdt'])))
    return {'part': part, 'pages': len(texts), 'amendments': amendments, 'latest': {k: latest[k] for k in ('date', 'amdt')}}


def point(block, bounds):
    """Read a name and one spaced DMS pair without crossing a reporting marker."""
    for index, line in enumerate(block[:6]):
        match = _POS.fullmatch(line)
        if not match:
            continue
        name = fields.window(block, 0, index); ident = fields.identity(name); parts = match.groups()
        return fields.position(ident, ''.join(parts[:4]), ''.join(parts[4:]), bounds), index + 1
    return None, 0


def limits(row):
    """Read the printed upper and lower cells, ignoring non-level remark lines."""
    values = []
    for line in row:
        candidate = line.removeprefix('H24').strip()
        if not re.fullmatch(fields.LEVEL, candidate, re.A):
            continue
        value = fields.core.level_ft(candidate)
        if value is not None:
            values.append(value)
    return (values[1], values[0]) if len(values) == 2 and values[1] <= values[0] else (None, None)


def read(texts, profile, *, native=None):
    """Read only consecutive marked endpoints and their own checked track/distance."""
    info = identify(texts, profile); layout = profile.get('layout') or {}
    bounds = layout.get('bounds'); markers = layout.get('pointMarkers'); prefix = layout.get('trackPrefix', '(RNAV)')
    if not isinstance(bounds, list) or len(bounds) != 4 or any(type(n) is not int for n in bounds) or not -90 <= bounds[0] < bounds[1] <= 90 or not -180 <= bounds[2] < bounds[3] <= 180:
        raise Refusal('bad-values', 'invalid coordinate bounds')
    if not isinstance(markers, list) or not 1 <= len(markers) <= 4 or any(type(n) is not int or not 1 <= n <= 100000 for n in markers) or not isinstance(prefix, str) or len(prefix) > 40:
        raise Refusal('bad-values', 'invalid point or track vocabulary')
    if info['part'] not in layout.get('parts', ['3.2']):
        raise Refusal('not-routes', 'the printed part does not give routes')
    marks = {chr(n) for n in markers}; points = {}; conflicts = set(); segments = []; unjoined = 0; previous = None; pending = None
    for text, meta in zip(texts, info['amendments']):
        if meta['sequence'] == 1:
            previous = pending = None
        lines = lines_of(text); starts = [i for i, line in enumerate(lines) if line[0] in marks]
        for number, start in enumerate(starts):
            stop = starts[number + 1] if number + 1 < len(starts) else len(lines)
            block = [lines[start][1:].strip(), *lines[start + 1:stop]]; block = [v for v in block if v]
            here, consumed = point(block, bounds); fields.remember(points, conflicts, here)
            if previous is not None and pending is not None and here is not None and fields.valid_leg(previous, here, pending):
                segments.append(dict(pending, route=meta['route'], a=previous, b=here, _endPage=meta['page']))
            elif previous is not None or here is None:
                unjoined += 1
            previous = here; pending = None; row = block[consumed:]
            if len(row) < 2 or not row[0].startswith(prefix + ' '):
                continue
            match = _PAIR.fullmatch(row[0][len(prefix) + 1:])
            if not match or not _DIST.fullmatch(row[1]):
                continue
            tracks = [int(t) for t in match.groups() if t != '-']; distance = float(row[1])
            if not tracks or any(t > 360 for t in tracks) or not 0 < distance <= fields.MAX_NM:
                continue
            lower, upper = limits(row[2:])
            pending = {'nm': distance, 'trk': tracks[0], 'magTracks': tracks, 'lower': lower, 'upper': upper, 'page': meta['page']}
    got = fields.finish(points, conflicts, segments, unjoined)
    known = enrich(got['segments'], native, layout, texts)
    got['extra'] = EXTRA; got['stats'].update(direction_read=known, direction_unknown=len(got['segments']) - known)
    for segment in got['segments']:
        for key in EXTRA:
            segment.setdefault(key, None)
    return got
