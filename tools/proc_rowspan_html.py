"""Pure rowspanned HTML SID/STAR/RNP coding and same-document point tables.
READS: supplied original UTF-8 HTML bytes and the requested SID/STAR/IAC kind.
WRITES: none; returns JSON facts for proc/<cycle>/<ICAO>.json assembly.
No IO, network, clock, base, previous output, publisher or country dispatch.
"""
import hashlib
import re
from datetime import date
from proc_html_cells import capture, lattice, clean
from proc_native_grid import coordinate, geometry_check
from proc_reader_contract import Result

READER = {'name': 'proc_rowspan_html', 'version': 1, 'schema': 1}
MAX_ROUTES = 128
MAX_LEGS = 256
MAX_OUTPUT = 8000000
EMPTY = ('', '-', '–', '—')
ID = re.compile(r'[A-Z][A-Z0-9]{1,6}')
RUNWAY = r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?'
PREFIX = r'(?:[0-9]{1,2}[.]){1,5}[0-9]{1,2} '
ENROUTE = re.compile(PREFIX + r'(RNAV|RNP) (SID|STAR) ([A-Z]{4}) RWY (' + RUNWAY + r') - Coding')
APPROACH = re.compile(PREFIX + r'([A-Z]{4}) (RNP(?: [A-Z])?|ILS(?: or LOC)?) RWY (' + RUNWAY + r') - Coding')
HEAD = ('PROCID', 'NAVIGATIONSPECIFICATION', 'P/T', 'WPTNAME', 'FLYOVER', 'COURSE°T', 'COURSE°MAG', 'DISTANCENM', 'TURNDIRECTION', 'ALTITUDE', 'SPEEDLIMIT')


def flat(value):
    return ''.join(value.upper().split()).replace('FLY-OVER', 'FLYOVER')


def source_cell(table, value, sha256):
    r, c = value['owner']
    return {'sha256': sha256, 'table': table['table'], 'row': r + 1, 'column': c + 1,
            'line': value['cell']['at'][0], 'offset': value['cell']['at'][1], 'text': value['cell']['text']}


def title(value):
    m = ENROUTE.fullmatch(value)
    if m:
        return {'kind': m[2], 'icao': m[3], 'runways': [m[4]], 'name': None}
    m = APPROACH.fullmatch(value)
    if m:
        return {'kind': 'IAC', 'icao': m[1], 'runways': [m[3]], 'name': m[2] + ' RWY ' + m[3]}
    return None


def number(value, lower, upper):
    if not re.fullmatch(r'[0-9]{1,5}(?:[.][0-9]{1,3})?', value) or not lower <= float(value) <= upper:
        raise ValueError('HTML numeric cell')
    return float(value)


def level(value, feet):
    m = re.fullmatch(r'([+-]?)(FL)?([0-9]{1,5})', value)
    if not m or not m[2] and not feet:
        raise ValueError('HTML altitude unit unread')
    n = int(m[3]) * (100 if m[2] else 1)
    if not 0 <= n <= 66000:
        raise ValueError('HTML altitude bound')
    return {'type': {'+': 'min', '-': 'max', '': 'at'}[m[1]], 'ft': n}


def speed_value(value, known_unit):
    if not known_unit:
        raise ValueError('HTML speed unit unread')
    return number(value, 30, 600)


def _cycle(metadata):
    values = [m['content'] for m in metadata if m['name'] == 'EM.effectiveDateStart']
    if len(values) > 1:
        raise ValueError('HTML duplicate effective date')
    if not values:
        return None
    if not isinstance(values[0], str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', values[0]):
        raise ValueError('HTML invalid effective date')
    return date.fromisoformat(values[0]).isoformat()


def _coordinates(raw, sha256, cycle, result, reference):
    records, pool, bad = [], {}, set()
    references = {}
    for paragraph in raw['paragraphs']:
        s = paragraph['text']
        if (re.match(r'^Datum\b', s, re.I) and s not in ('Datum: WGS84', 'Datum: WGS-84')
                or re.search(r'\bDatum\b', s, re.I) and re.search(r'\b(?:ED50|Pulkovo|Potsdam|local datum)\b', s, re.I)):
            raise ValueError('HTML unsupported printed datum')
        matched = re.fullmatch(r'A separate list of co-ordinates in WGS-?84 for all waypoints used (?:for RNAV SID / STAR in|in) [A-Za-z -]{1,80} TMA is provided in the paragraphs ([0-9]{1,2}(?:[.][0-9]{1,2}){1,5}) and ([0-9]{1,2}(?:[.][0-9]{1,2}){1,5}) below[.]', s)
        if matched:
            for section in matched.groups():
                references.setdefault(section, []).append({'sha256': sha256, 'line': paragraph['at'][0], 'offset': paragraph['at'][1], 'text': s})
    for table in raw['tables']:
        # This source family decorates two physical content cells with empty
        # margins, sometimes an extra empty trailing cell or a blank colspan row.
        # Never shift data across nonempty cells or repair a content rowspan.
        content = []
        for ri, row in enumerate(table['rows']):
            col, used = 0, []
            for cell in row:
                if cell['text']:
                    used.append({'owner': [ri, col], 'cell': cell})
                col += cell['colspan']
            if used:
                content.append((ri, used))
        if not content or tuple(flat(v['cell']['text']) for v in content[0][1]) not in (('WPTNAME', 'COORDINATES'), ('WPTNAME', 'COORDINATES(WGS84)')):
            continue
        header = content[0][1]
        if any(v['cell']['rowspan'] != 1 or v['cell']['colspan'] != 1 for v in header):
            result.warn('coordinate-grid-unread: ' + str(table['table']))
            for _, row in content[1:]:
                bad.add(row[0]['cell']['text'])
            continue
        section = table['heading'].split(' ', 1)[0]
        datum = 'WGS84' if flat(header[1]['cell']['text']) == 'COORDINATES(WGS84)' or section in references or reference['datum'] else None
        for _, row in content[1:]:
            ident = row[0]['cell']['text']
            rec = {'id': ident, 'position': None, 'datum': datum, 'cycle': cycle,
                   'source': [source_cell(table, v, sha256) for v in row], 'datumEvidence': references.get(section, []) + reference['datum']}
            try:
                if not ID.fullmatch(ident) or len(row) != 2 or any(v['cell']['colspan'] != 1 or v['cell']['rowspan'] != 1 for v in row):
                    raise ValueError('HTML coordinate row')
                rec['position'] = coordinate(row[1]['cell']['text'])
                if ident in pool and (pool[ident]['position']['lat'], pool[ident]['position']['lon']) != (rec['position']['lat'], rec['position']['lon']):
                    bad.add(ident)
                if ident not in pool or pool[ident]['datum'] is None and datum == 'WGS84':
                    pool[ident] = rec
            except ValueError:
                bad.add(ident)
                result.warn('coordinate-unread: ' + ident)
            records.append(rec)
    return records, pool, bad


def _heading(grid):
    values = [flat(v['cell']['text']) for v in grid[0]]
    if len(values) == 12:
        if values[4] != 'TYPE':
            raise ValueError('HTML coding header')
        values.pop(4)
    if len(values) != 11:
        raise ValueError('HTML coding header')
    feet = values[-2] in ('ALTITUDE(FT)', 'ALTITUDEFT')
    if feet:
        values[-2] = 'ALTITUDE'
    knots = values[-1] in ('MAXIASKT', 'SPEEDLIMIT(KT)')
    if knots:
        values[-1] = 'SPEEDLIMIT'
    if tuple(values) != HEAD or any(v['cell']['rowspan'] != 1 or v['cell']['colspan'] != 1 for v in grid[0]):
        raise ValueError('HTML coding header')
    return len(grid[0]) == 12, feet, knots


def _reference(body, raw, cycle):
    empty = {'datum': [], 'feet': [], 'knots': [], 'sources': []}
    if body is None:
        return empty
    reference = capture(body)
    if cycle is None or _cycle(reference['metadata']) != cycle:
        raise ValueError('HTML reference cycle mismatch')
    def publisher(doc):
        values = [m['content'] for m in doc['metadata'] if m['name'] == 'DC.publisher']
        if len(values) != 1 or not values[0]:
            raise ValueError('HTML reference publisher unknown')
        return values[0]
    if publisher(reference) != publisher(raw):
        raise ValueError('HTML reference publisher mismatch')
    if not any(re.search(r'\bGEN 2[.]1\b', h['text']) for h in reference['headings']):
        raise ValueError('HTML reference not GEN 2.1')
    sha = hashlib.sha256(body).hexdigest()
    empty['sources'].append({'sha256': sha, 'cycle': cycle})
    for paragraph in reference['paragraphs']:
        text = paragraph['text']
        if (re.match(r'^Datum\b', text, re.I) and text not in ('Datum: WGS84', 'Datum: WGS-84')
                or re.search(r'\b(?:ED50|Pulkovo|Potsdam|local datum)\b', text, re.I)):
            raise ValueError('HTML unsupported reference datum')
        if text in ('Datum: WGS84', 'Datum: WGS-84') or text == ('All geographical coordinates indicating latitude and longitude published in AIP and aeronautical charts are expressed in terms of the World Geodetic System-1984 (WGS-84) geodetic reference datum.'):
            empty['datum'].append({'sha256': sha, 'line': paragraph['at'][0], 'offset': paragraph['at'][1], 'text': text})
    for table in reference['tables']:
        for ri, row in enumerate(table['rows']):
            if len(row) != 2 or any(c['rowspan'] != 1 or c['colspan'] != 1 for c in row):
                continue
            pair = tuple(c['text'] for c in row)
            key = {('Altitudes, elevations and heights', 'Feet (ft)'): 'feet',
                   ('Horizontal speed including wind speed', 'Knots (kt)'): 'knots'}.get(pair)
            if key:
                empty[key].extend(source_cell(table, {'owner': [ri, ci], 'cell': cell}, sha) for ci, cell in enumerate(row))
    return empty


def read(body, *, kind, reference=None):
    if kind not in ('SID', 'STAR', 'IAC'):
        raise ValueError('HTML requested kind')
    raw = capture(body)
    sha256 = hashlib.sha256(body).hexdigest()
    cycle = _cycle(raw['metadata'])
    result = Result(kind, MAX_OUTPUT)
    result.value['source'] = {'sha256': sha256, 'cycle': cycle, 'reader': dict(READER), 'coordinateRows': [], 'unreadTables': []}
    ref = _reference(reference, raw, cycle)
    result.value['source']['references'] = ref['sources']
    result.value['source']['referenceEvidence'] = {k: ref[k] for k in ('datum', 'feet', 'knots')}
    records, points, bad_points = _coordinates(raw, sha256, cycle, result, ref)
    result.value['source']['coordinateRows'] = records
    groups = []
    for table in raw['tables']:
        first = table['rows'][0] if table['rows'] else []
        candidate = bool(first and flat(first[0]['text']) == 'PROCID')
        meta = title(table['heading'])
        if not candidate or meta and meta['kind'] != kind:
            result.value['source']['unreadTables'].append({'table': table['table'], 'reason': 'outside-requested-coding', 'heading': table['heading']})
            continue
        try:
            if meta is None:
                raise ValueError('HTML coding title')
            grid = lattice(table)
            typed, feet, knots = _heading(grid)
            if typed != (meta['kind'] == 'IAC'):
                raise ValueError('HTML kind/header mismatch')
            feet, knots = feet or bool(ref['feet']), knots or bool(ref['knots'])
        except ValueError as exc:
            result.value['source']['unreadTables'].append({'table': table['table'], 'reason': 'coding-grid-unread', 'heading': table['heading']})
            result.warn('coding-grid-unread: ' + str(table['table']) + ': ' + str(exc))
            if meta and meta['name']:
                result.refuse(meta['name'])
            continue
        row = 1
        while row < len(grid):
            data = grid[row]
            if all(not v['cell']['text'] for v in data):
                row += 1
                continue
            owner = data[0]['owner']
            cell = data[0]['cell']
            end = row + cell['rowspan']
            name = cell['text']
            name_pattern = r'[A-Z][A-Z0-9]{1,6}(?: [A-Z])?' if typed else r'[A-Z][A-Z0-9]{1,6} [1-9][A-Z]'
            if owner != [row, 0] or cell['colspan'] != 1 or not re.fullmatch(name_pattern, name):
                result.warn('orphan-coding-rows: ' + str(table['table']) + ':' + str(row + 1))
                result.value['source']['unreadTables'].append({'table': table['table'], 'row': row + 1, 'reason': 'orphan-coding-rows', 'heading': table['heading']})
                row += 1
                continue
            if len(groups) >= MAX_ROUTES:
                raise ValueError('HTML route bound')
            if end - row > MAX_LEGS:
                raise ValueError('HTML leg bound')
            groups.append((table, grid, row, end, name, meta, typed, feet, knots))
            row = end
    keys = [(g[5]['icao'], g[5]['runways'][0], g[5]['name'], g[4]) for g in groups]
    result.sync()
    for gi, (table, grid, start, end, proc, meta, typed, feet, knots) in enumerate(groups):
        name = meta['name'] or proc
        transition = proc if typed else None
        refused_name = name + (':' + proc if typed else '')
        if keys.count(keys[gi]) > 1:
            result.refuse(refused_name)
            result.warn(refused_name + ': duplicate-route')
            continue
        legs, missing, invalid = [], {'prose-applicability'}, False
        for ri in range(start, end):
            row = grid[ri]
            cells = [source_cell(table, v, sha256) for v in row]
            values = [v['cell']['text'] for v in row]
            type_value = values.pop(4) if typed else None
            _, nav, term, ident, fly, true, mag, distance, turn, altitude, speed = values
            # Only procedure/navspec may merge vertically; data columns must remain row-local.
            if (any(v['cell']['colspan'] != 1 or ci > 1 and v['owner'][0] != ri for ci, v in enumerate(row))
                    or not start <= row[1]['owner'][0] < end
                    or row[1]['owner'][0] + row[1]['cell']['rowspan'] > end):
                invalid = True
                break
            if term not in ('IF', 'TF', 'CF', 'DF', 'CA') or ident not in EMPTY and not ID.fullmatch(ident) or term != 'CA' and ident in EMPTY:
                invalid = True
                break
            leg = {'id': None if ident in EMPTY else ident, 'leg': term, 'lat': None, 'lon': None, 'alt': None, 'kt': None,
                   'crs': None, 'true': None, 'nm': None, 'over': None, 'turn': None,
                   'navigationSpecification': None, 'waypointType': type_value, 'sourceCells': cells, 'coordinateEvidence': None}
            def field(value, parser, key):
                if value in EMPTY:
                    return
                try:
                    leg[key] = parser(value)
                except ValueError:
                    missing.add('cells')
                    result.warn(refused_name + ': unread-' + key + ':' + str(ri + 1))
            field(true, lambda v: number(v, 0, 360), 'true')
            field(mag, lambda v: number(v, 0, 360), 'crs')
            field(distance, lambda v: number(v, .001, 500), 'nm')
            field(altitude, lambda v: level(v, feet), 'alt')
            field(speed, lambda v: speed_value(v, knots), 'kt')
            if nav in ('RNAV 1', 'RNP 1', 'RNP 0.3', 'RNP APCH'):
                leg['navigationSpecification'] = nav
            else:
                missing.add('navigation-specification')
            if fly in ('Y', 'N'):
                leg['over'] = fly == 'Y'
            elif fly not in EMPTY:
                missing.add('cells')
            if turn in ('Left', 'Right'):
                leg['turn'] = 'L' if turn == 'Left' else 'R'
            elif turn not in EMPTY:
                missing.add('cells')
            if type_value is not None and type_value not in ('IF/IAF', 'IAF', 'IF', 'FAF', 'FAP', 'MAPt', 'MATF', 'MAHF'):
                missing.add('waypoint-type')
            point = points.get(ident)
            if point and ident not in bad_points:
                leg['coordinateEvidence'] = point
                if point['datum'] == 'WGS84':
                    leg['lat'], leg['lon'] = point['position']['lat'], point['position']['lon']
                else:
                    missing.add('coordinate-datum')
            if leg['lat'] is None:
                missing.add('positions')
            if term == 'IF' and any(v not in EMPTY for v in (true, mag, distance)):
                invalid = True
                break
            if term in ('TF', 'CF') and any(leg[k] is None for k in ('true', 'crs', 'nm')):
                missing.add('cells')
            if term in ('CA', 'DF'):
                missing.add('path-geometry')
            legs.append(leg)
        if invalid or not legs:
            result.refuse(refused_name)
            result.warn(refused_name + ': coding-row-unread')
            continue
        geometry = geometry_check(legs)
        result.append('tables', {'title': table['heading'], 'name': name, 'kind': kind, 'icao': meta['icao'], 'runways': meta['runways'],
            'transition': transition, 'legs': legs, 'status': 'doubt', 'doubt': 'geometry' if geometry['failed'] else 'unread',
            'reader': dict(READER), 'source': {'sha256': sha256, 'cycle': cycle, 'table': table['table']},
            'partial': {'read': ['coded-legs', 'source-cells', 'coordinate-observations'], 'unread': sorted(missing)},
            'chart_data': {'geometry': geometry, 'coordinateDatum': 'WGS84' if all(l['lat'] is not None for l in legs) else None}})
    if not groups:
        result.warn('coding-tables-unread')
    return result.finish()
