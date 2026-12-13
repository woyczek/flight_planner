"""RNAV route pages with marked compact DMS and separate track/reverse/distance rows."""

DECLARATION = {'contract': 'v1', 'cases': ['aip_split_rnav']}
import re
from aip.common import Refusal, lines_of
from aip import pdf_tables as fields
from aip.native_columns import enrich

FAMILY = 'split_rnav'
MAX_PAGES = 200
_HEAD = re.compile(r'ENR (3\.[123]) ([A-Z]{1,2}[0-9]{1,4}[A-Z]?) - ([0-9]{1,3})\Z', re.A)
_AMDT = re.compile(r'[0-9]{3}/20[0-9]{2}\Z', re.A)
_LAT = re.compile(r'[0-9]{6}(?:\.[0-9]{1,3})?[NS]\Z', re.A)
_LON = re.compile(r'[0-9]{7}(?:\.[0-9]{1,3})?[EW]\Z', re.A)
_TRACK = re.compile(r'(?:[0-9]{3}°|-)\Z', re.A)
_DIST = re.compile(r'([0-9]{1,4}(?:\.[0-9]{1,2})?) NM\Z', re.A)
_TOTAL = re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?) Route total length: [0-9]{1,4}(?:\.[0-9]{1,2})? NM\Z', re.A)
_PARTIAL = re.compile(r'([0-9]{3}°|-) ([0-9]{3}°|-) (' + fields.LEVEL + r') (' + fields.LEVEL + r')(?: (.{0,300}))?\Z', re.A)
EXTRA = ('nm', 'trk', 'page', 'magTracks', 'dir', 'levelDirections', 'directionEvidence', 'directionFloors', 'directionBands')


def identify(texts, profile):
    """Require owned route pages with WEF dates and an amendment on each page."""
    if not isinstance(texts, (list, tuple)) or not texts or any(not isinstance(t, str) for t in texts):
        raise Refusal('not-enr', 'no readable pages')
    if len(texts) > MAX_PAGES or any(len(t) > 200000 for t in texts):
        raise Refusal('too-many-pages', 'page bounds exceeded')
    amendments = []; route = None; part = None
    for page, text in enumerate(texts, 1):
        lines = lines_of(text); top = lines[:8]; ownership = ' '.join(top).casefold()
        if 'aip' not in ownership or profile['country'].casefold() not in ownership or profile['publisher'].casefold() not in ownership:
            raise Refusal('not-enr', 'printed country or publisher differs')
        heads = [m for line in top if (m := _HEAD.fullmatch(line))]
        if len(heads) != 1 or int(heads[0][3]) != page:
            raise Refusal('not-enr', 'missing or nonconsecutive route heading')
        head = heads[0]
        if route and route != head[2] or part and part != head[1]:
            raise Refusal('not-enr', 'route or part changes inside the document')
        dates = []; numbers = []
        for line in top:
            if line.startswith('WEF '):
                match = fields.DATE.fullmatch(line[4:].partition(' AIP ')[0])
                if match:
                    year = int(match[3]); year += 2000 if year < 100 else 0
                    if day := fields.core.date_of(match[1], match[2], year):
                        dates.append(day)
            if profile['publisher'].casefold() in line.casefold():
                numbers.extend(token for token in line.split() if _AMDT.fullmatch(token))
        if len(set(dates)) != 1 or len(set(numbers)) != 1:
            raise Refusal('no-amendment', 'page WEF date or amendment unreadable')
        route = head[2]; part = head[1]
        amendments.append({'page': page, 'route': route, 'sequence': page, 'date': dates[0], 'amdt': numbers[0]})
    latest = max(amendments, key=lambda a: (a['date'], a['amdt']))
    return {'part': part, 'pages': len(texts), 'amendments': amendments, 'latest': {k: latest[k] for k in ('date', 'amdt')}}


def point(block, bounds):
    """Read a marked name followed by its latitude and longitude, as separate rows."""
    for index in range(1, min(6, len(block) - 1)):
        if _LAT.fullmatch(block[index]) and _LON.fullmatch(block[index + 1]):
            name = fields.window(block, 0, index)
            return fields.position(fields.identity(name), block[index], block[index + 1], bounds), index + 2
    return None, 0


def leg(row):
    """Require track and reverse-track cells before the leg's distance cell."""
    found = []
    for index in range(min(12, len(row) - 2)):
        if not _TRACK.fullmatch(row[index]) or not _TRACK.fullmatch(row[index + 1]):
            continue
        match = _DIST.fullmatch(row[index + 2])
        tracks = [int(value[:-1]) for value in row[index:index + 2] if value != '-']
        if not match or not tracks or any(t > 360 for t in tracks):
            continue
        distance = float(match[1])
        if not 0 < distance <= fields.MAX_NM:
            continue
        lower, upper = fields.band(row[index + 3:]) or (None, None)
        found.append({'nm': distance, 'trk': tracks[0], 'magTracks': tracks, 'lower': lower, 'upper': upper})
    return found[0] if len(found) == 1 else None


def partial(row):
    """Keep a printed track pair and limits split from their distance by a page break."""
    if len(row) != 1:
        return None
    match = _PARTIAL.fullmatch(row[0])
    if not match:
        return None
    tracks = [int(t[:-1]) for t in match.groups()[:2] if t != '-']
    upper, lower = (fields.core.level_ft(v) for v in match.groups()[2:4])
    if not tracks or any(t > 360 for t in tracks) or lower is None or upper is None or lower > upper:
        return None
    return {'trk': tracks[0], 'magTracks': tracks, 'lower': lower, 'upper': upper, 'needs_distance': True}


def continuation_body(lines, stop, header):
    """Take only the short row fragment below one exact repeated table header."""
    heads = [i for i, line in enumerate(lines[:stop]) if line == header]
    return lines[heads[0] + 1:stop] if len(heads) == 1 else None


def continued(pending, body):
    """Complete a partial leg only with one printed distance and harmless class cells."""
    if body is None or not 1 <= len(body) <= 4:
        return None
    distances = [m for line in body if (m := _DIST.fullmatch(line))]
    if len(distances) != 1 or any(not _DIST.fullmatch(line) and not re.fullmatch(r'Class [A-G]', line, re.A) for line in body):
        return None
    distance = float(distances[0][1])
    if not 0 < distance <= fields.MAX_NM:
        return None
    return {key: value for key, value in dict(pending, nm=distance).items() if key != 'needs_distance'}


def read(texts, profile, *, native=None):
    """Read marked rows without bridging gaps or inventing tracks from VOR bearings."""
    info = identify(texts, profile); layout = profile.get('layout') or {}; bounds = layout.get('bounds'); markers = layout.get('pointMarkers')
    if not isinstance(bounds, list) or len(bounds) != 4 or any(type(n) is not int for n in bounds) or not -90 <= bounds[0] < bounds[1] <= 90 or not -180 <= bounds[2] < bounds[3] <= 180:
        raise Refusal('bad-values', 'invalid coordinate bounds')
    if not isinstance(markers, list) or not 1 <= len(markers) <= 4 or any(type(n) is not int or not 1 <= n <= 100000 for n in markers):
        raise Refusal('bad-values', 'invalid reporting-marker vocabulary')
    if type(layout.get('atomicCollection', False)) is not bool or layout.get('tableHeader') is not None and (not isinstance(layout['tableHeader'], str) or len(layout['tableHeader']) > 80):
        raise Refusal('bad-values', 'invalid collection or table-header declaration')
    if info['part'] not in layout.get('parts', ['3.2']):
        raise Refusal('not-routes', 'the printed part does not give routes')
    route = info['amendments'][0]['route']; first = lines_of(texts[0])
    declarations = [m for line in first if (m := _TOTAL.fullmatch(line))]
    if len(declarations) != 1 or declarations[0][1] != route:
        raise Refusal('not-enr', 'route table identity absent or differs from heading')
    marks = {chr(n) for n in markers}; points = {}; conflicts = set(); segments = []; unjoined = 0; empty_pages = 0; unread_pages = 0; previous = None; pending = None
    for text, meta in zip(texts, info['amendments']):
        lines = lines_of(text); starts = [i for i, line in enumerate(lines) if line[0] in marks]
        if pending and pending.get('needs_distance'):
            pending = continued(pending, continuation_body(lines, starts[0], layout.get('tableHeader'))) if starts and meta['page'] == pending['page'] + 1 else None
        if not starts:
            body = continuation_body(lines, len(lines), layout.get('tableHeader'))
            if len(lines) <= 4 or body is not None and all(line in ('PERM', 'END') for line in body):
                empty_pages += 1
            else:
                unread_pages += 1; unjoined += 1; previous = pending = None
        for number, start in enumerate(starts):
            stop = starts[number + 1] if number + 1 < len(starts) else len(lines)
            block = [lines[start][1:].strip(), *lines[start + 1:stop]]; block = [v for v in block if v]
            here, consumed = point(block, bounds); fields.remember(points, conflicts, here)
            if previous is not None and pending is not None and fields.valid_leg(previous, here, pending):
                segments.append(dict(pending, route=route, a=previous, b=here, _endPage=meta['page']))
            elif previous is not None or here is None:
                unjoined += 1
            previous = here; pending = leg(block[consumed:]) or (partial(block[consumed:]) if number + 1 == len(starts) else None)
            if pending:
                pending['page'] = meta['page']
    got = fields.finish(points, conflicts, segments, unjoined)
    known = enrich(got['segments'], native, layout, texts)
    got['extra'] = EXTRA; got['stats'].update(direction_read=known, direction_unknown=len(got['segments']) - known,
        metadata_only_pages=empty_pages, unread_pages=unread_pages, requires_collection=int(bool(layout.get('atomicCollection'))))
    for segment in got['segments']:
        for key in EXTRA:
            segment.setdefault(key, None)
    return got
