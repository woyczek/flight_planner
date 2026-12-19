"""READS: supplied original HTML member texts and declarative source parameters.
WRITES: none; returns facts for data/sia/<zone>/<filename>.geojson assembly.

Banded inline-point tables reuse the IndSub leg kernel, point registry, datum
qualification and published direction interpreter. No country dispatch or I/O.
Only physical seven-cell conventional and eight-cell RNAV legs are supported.
"""
import json
import re
from aip.common import Refusal, lines_of
from aip.html_tables import Tables, cells, point_of, PointRegistry, nm, text_of
from aip.paired_cover import Metadata, datum
import eaip_annexe15 as core

MAX_MEMBER = 2000000
MAX_TOTAL = 32000000
MAX_MEMBERS = 64
MAX_ROWS = 10000
MAX_FACTS = 4096
MAX_JSON = 4000000
_ROUTE = re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?: \(((?:RNAV|RNP) [0-9]{1,2})\))?$', re.A)
_POS = re.compile(r'\b[0-9]{6}(?:\.[0-9]+)?[NS]\s+[0-9]{7}(?:\.[0-9]+)?[EW]\b', re.A)


def _members(members):
    if not isinstance(members, dict):
        raise Refusal('bad-values', 'original members required')
    routes = members.get('routes')
    routes = [routes] if isinstance(routes, str) else routes
    if not isinstance(routes, list) or not 1 <= len(routes) <= MAX_MEMBERS:
        raise Refusal('too-many-pages', 'route member bound')
    values = [members.get(k) for k in ('cover', 'gen', 'datum', 'points')] + routes
    if any(not isinstance(s, str) for s in values):
        raise Refusal('bad-values', 'original UTF-8 member texts required')
    try:
        sizes = [len(s.encode('utf-8')) for s in values]
    except UnicodeError:
        raise Refusal('bad-values', 'member is not valid UTF-8 text') from None
    if any(n > MAX_MEMBER for n in sizes):
        raise Refusal('bad-values', 'member byte bound')
    if sum(sizes) > MAX_TOTAL:
        raise Refusal('too-many-objects', 'aggregate member bound')
    return routes


def identify(members, profile):
    routes = _members(members)
    box = profile.get('layout') or {}
    parts = box.get('parts')
    if (box.get('routeLayout') != 'banded-inline' or box.get('coverStyle') != 'full-date-short-amendment'
            or not isinstance(parts, list) or not 1 <= len(parts) <= 3
            or any(p not in ('3.1', '3.2', '3.3') for p in parts) or len(set(parts)) != len(parts)):
        raise Refusal('bad-values', 'closed banded source declaration required')
    shown = ' '.join(lines_of(text_of(members['cover'])))
    owner = shown + ' ' + ' '.join(lines_of(text_of(members['gen'])))
    for key, text in (('country', shown), ('publisher', owner)):
        value = profile.get(key)
        if not isinstance(value, str) or not value or value.casefold() not in text.casefold():
            raise Refusal('not-enr', 'country or publisher not printed')
    dates = re.findall(r'Effective date\s*:\s*([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?![0-9])', shown, re.I)
    amendments = re.findall(r'\bAIP AMDT ([0-9]{1,3})/([0-9]{2})(?![0-9])', shown)
    if len(dates) != 1 or not 1 <= len(amendments) <= 4 or len(set(amendments)) != 1:
        raise Refusal('no-amendment', 'unambiguous printed cover edition required')
    issue = core.date_of(*dates[0])
    if issue is None or amendments[0][1] != issue[2:4] or int(amendments[0][0]) == 0:
        raise Refusal('no-amendment', 'printed edition dates disagree')
    own = Metadata(members['gen'])
    if own.values != [issue] or len(own.authority) != 1:
        raise Refusal('no-amendment', 'GEN edition required')
    seen = set()
    for role, page in [('points', members['points'])] + [('routes', p) for p in routes]:
        meta = Metadata(page)
        visible = text_of(page)
        if re.search(r'\bDatum\s*[:=,]?\s*(?:ED50|Pulkovo|Potsdam|local datum)\b', visible, re.I):
            raise Refusal('bad-values', 'foreign printed source datum')
        heads = [s for s in lines_of(text_of(page))[:40] if re.fullmatch(r'ENR (?:4[.]4|3[.][123])', s)]
        if meta.values != [issue] or meta.authority != own.authority:
            raise Refusal('no-amendment', 'source member edition or authority differs')
        if len(heads) != 1 or (role == 'points' and heads != ['ENR 4.4']) or (role == 'routes' and heads[0][4:] not in parts):
            raise Refusal('not-enr', 'declared source section required')
        if role == 'routes':
            seen.add(heads[0][4:])
    if seen != set(parts):
        raise Refusal('not-enr', 'declared section missing')
    datum(members, profile, issue)
    return {'latest': {'date': issue, 'amdt': amendments[0][0] + '/' + issue[:4]}, 'pages': 1 + len(routes)}


class SymbolTables(Tables):
    """Only the source's explicit AeroSymbol font r/p becomes a triangle."""
    def __init__(self, source):
        self.symbols = []
        super().__init__(source)

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == 'span' and 'AeroSymbol' in (dict(attrs).get('class') or '').split():
            self.symbols.append(len(self.stack))

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        self.symbols = [d for d in self.symbols if d <= len(self.stack)]

    def handle_data(self, text):
        super().handle_data('△ ' if self.symbols and text in ('r', 'p') else text)


def _values(row):
    if any(len(c['parts']) >= 2000 or len(' '.join(''.join(c['parts']).split())) > 400 for c in row['cells']):
        raise Refusal('bad-values', 'cell text exceeds capture bound')
    return cells(row)


def _point(text, bounds):
    text = text.replace('(FIR boundary)', '(FIR BDRY)')
    positions = list(_POS.finditer(text))
    if len(positions) != 1 or positions[0].end() != len(text.strip()):
        return None
    if len(re.findall(r'\([A-Z0-9]{2,6}\)', text[:positions[0].start()])) > 1:
        return None
    return point_of(text, bounds)


def _header(values):
    if (len(values) not in (6, 7) or not values[0].startswith('Route designator')
            or 'Coordinates' not in values[0] or 'Upper limits Lower limits' not in ' '.join(values)
            or 'Direction of cruising levels' not in values or 'Remarks Controlling unit' not in values[-1]):
        return None
    if len(values) == 7 and 'GeodesicDIST' in values[2] and values[4] == 'Direction of cruising levels':
        return 'rnav'
    if len(values) == 6 and 'Track MAG' in values[1] and 'DIST' in values[1] and values[4] == 'Direction of cruising levels':
        return 'conventional'
    return None


def _leg(row, values, kind, nav_spec):
    from aip.readers.indsub_package import _leg as kernel
    count = 8 if kind == 'rnav' else 7
    if (len(values) != count or any(c['attrs'].get('rowspan', '1') != '1' or c['attrs'].get('colspan', '1') != '1' for c in row['cells'])
            or values[0] or kind == 'rnav' and values[1]):
        return {'unread': 'leg-shape'}
    shift = 1 if kind == 'rnav' else 0
    box = {'trackColumn': 1 + shift, 'bandColumn': 2 + shift, 'navColumn': 6 if kind == 'rnav' else 3, 'remarksColumn': count - 1}
    direction = {'mode': 'arrows-by-series', 'columns': {'Odd': 4, 'Even': 5}}
    leg = kernel(values, box, direction)
    if not leg.get('unread'):
        leg['sourceCells'] = values
        leg['navSpec'] = nav_spec
        bearings = re.fullmatch(r'([0-9]{3}°|-) +([0-9]{3}°|-) +[0-9]{1,4}(?:[.][0-9]{1,2})? NM', values[1 + shift])
        if not bearings:
            return {'unread': 'track-distance-shape'}
        leg['magneticTracksByDirection'] = {key: int(value[:-1]) for key, value in zip(('F', 'B'), bearings.groups()) if value != '-'}
        if '-' in bearings.groups():
            leg['magTracks'] = []
            leg['incomplete'].append('track')
        leg['incomplete'].append('other-published-constraints')
    return leg


def read(members, profile):
    edition = identify(members, profile)
    from aip.readers.indsub_package import FAMILY, READING
    stamp = {'reader': FAMILY, 'version': READING, 'schema': 1, 'cycle': edition['latest']['date']}
    routes = _members(members)
    bounds = (profile.get('layout') or {}).get('bounds')
    if (not isinstance(bounds, list) or len(bounds) != 4 or any(type(x) not in (int, float) for x in bounds)
            or not -90 <= bounds[0] < bounds[1] <= 90 or not -180 <= bounds[2] < bounds[3] <= 180):
        raise Refusal('bad-values', 'coordinate envelope required')
    registry, segments, names = PointRegistry(), [], set()
    unread = rows = 0
    def tables(page):
        nonlocal rows
        for table in SymbolTables(page).tables:
            rows += len(table['rows'])
            if rows > MAX_ROWS:
                raise Refusal('too-many-objects', 'row budget')
            yield table
    def budget():
        if len(registry.points) + len(segments) > MAX_FACTS:
            raise Refusal('too-many-objects', 'retained fact bound')
    for table_index, table in enumerate(tables(members['points']), 1):
        source_rows = [(i, _values(r)) for i, r in enumerate(table['rows'], 1) if not r['deleted']]
        all_values = [v for _, v in source_rows]
        if not all_values or all_values[0] != ['Name-code designator', 'Coordinates', 'ATS route or other route', 'Remarks']:
            unread += sum(bool(any(v)) for v in all_values)
            continue
        for row_index, v in source_rows[1:]:
            if v == ['1', '2', '3', '4']:
                continue
            pt = _point(' '.join(v[:2]), bounds) if len(v) == 4 else None
            if pt:
                pt['remarks'] = v[3]
                pt.update(sourceLocation={'role': 'points', 'member': 1, 'table': table_index, 'row': row_index}, sourceReading=stamp)
                registry.remember(pt)
                budget()
            else:
                unread += 1
    for member_index, page in enumerate(routes, 1):
        for table_index, table in enumerate(tables(page), 1):
            kind = route = previous = pending = None
            nav_spec = ''
            series = False
            for row_index, row in enumerate(table['rows'], 1):
                location = {'role': 'routes', 'member': member_index, 'table': table_index, 'row': row_index}
                if row['deleted']:
                    continue
                v = _values(row)
                head = _header(v)
                if head:
                    if pending:
                        unread += 1
                    kind, route, previous, pending, series = head, None, None, None, False
                    continue
                if not kind:
                    unread += bool(any(v))
                    continue
                if route is None and v == ['Odd', 'Even']:
                    series = True
                    continue
                if route is None and v in ([str(i) for i in range(1, 7)], [str(i) for i in range(1, 8)]):
                    continue
                heading = _ROUTE.fullmatch(v[0]) if v else None
                if heading:
                    if pending:
                        unread += 1
                    route, previous, pending = (heading[1] if series else None), None, None
                    nav_spec = heading[2] or ''
                    if route:
                        names.add(route)
                    else:
                        unread += 1
                    continue
                if not route:
                    unread += bool(any(v))
                    continue
                if v and (_POS.search(v[0]) or v[0].startswith(('△', '▲'))):
                    pt = _point(v[0], bounds)
                    if pt:
                        pt.update(sourceLocation=location, sourceReading=stamp)
                    registry.remember(pt)
                    if previous and pt and pending and not pending.get('unread'):
                        if previous['id'] != pt['id'] and abs(nm(previous, pt) - pending['nm']) <= max(.25, pending['nm'] * .02):
                            segments.append(dict(pending, route=route, a=previous, b=pt, sourceReading=stamp))
                        else:
                            unread += 1
                    elif previous or pending or pt is None:
                        unread += 1
                    previous, pending = pt, None
                    budget()
                elif v and not v[0] and previous and pending is None:
                    pending = _leg(row, v, kind, nav_spec)
                    if not pending.get('unread'):
                        pending['sourceLocation'] = location
                else:
                    unread += 1
                    route = previous = pending = None
            if pending:
                unread += 1
    points, kept = registry.settle(segments)
    for segment in kept:
        segment['pointLocations'] = {key: segment[key]['sourceLocation'] for key in ('a', 'b')}
    public = {p['id']: {k: p[k] for k in ('id', 'lat', 'lon', 'remarks') if k in p} for p in points}
    for segment in kept:
        segment['a'], segment['b'] = public[segment['a']['id']], public[segment['b']['id']]
    points = list(public.values())
    result = {'points': points, 'segments': kept, 'extra': ('nm', 'magTracks', 'navSpec', 'incomplete', 'remarks', 'sourceCells', 'sourceLocation', 'sourceReading', 'pointLocations', 'magneticTracksByDirection'),
              'stats': {'routes': len(names), 'unread': unread, 'conflicting_points': len(registry.conflicts),
                        'precision_reconciled': len(registry.reconciled), 'unjoined': unread + len(segments) - len(kept)}}
    if len(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':'))) > MAX_JSON:
        raise Refusal('too-many-objects', 'retained JSON bound')
    return result
