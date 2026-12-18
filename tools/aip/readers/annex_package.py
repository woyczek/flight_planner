"""READS: supplied original package member texts and explicit layout parameters.
WRITES: none; returns JSON for data/sia/<zone>/<filename>.geojson assembly.

The family of the eAIP packages in the layout « Table-row-type » of the ENR 3.x: Estonia (SOG-0743, lot B).

Contract `v1-package` (frame/aerodb/SPEC.md § 5 octies): the reader is given the TEXT of the members that the profile names, by role (`cover`, `gen`, `points`, `routes`), and says what the package holds: `identify(members, profile)` the edition, `read(members, profile)` the points and the legs. The archive, its bounds, the names and the writing of the set are the common part.

The layout of an ENR 3.x page of this family: the tables have the class `ENR-table`; their rows have the class `Table-row-type-N`. A row of the type chosen by the profile (`headingRow`) and written « ROUTE (RNAV …) » opens a route; a row of type 2 is a point of the route (name and position in the same cell when `inline` is true, in the next cell otherwise); a row of type 3 between two points is the leg: the distance, the vertical limits, the true tracks printed as `123°` (when `trueTracks` is true) and the direction columns of the profile. The points of the ENR 4.4 are the rows whose first cell is an identifier. What the amendments deleted is not read; a distance that does not agree with the two positions is not a leg; a leg with no distance is a published gap, never inferred.

Everything the layout needs is in the profile (`layout.bounds`, `headingRow`, `inline`, `trueTracks`, `directionMode`, `directionLabels`, `directionColumns`). No State is named here.
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_annex_package'], 'note': 'the eAIP packages in the layout « Table-row-type » (Estonia, SOG-0743 lot B)'}
import os
import json
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import aip_directions as directions  # noqa: E402
import eaip_annexe15 as core  # noqa: E402
from aip.common import MAX_NM, Refusal  # noqa: E402
from aip.html_tables import PointRegistry, Tables, cells, cover_edition, is_id, nm, point_of  # noqa: E402

FAMILY = 'annex_package'
READING = 5
MAX_PAGES = 64
MAX_MEMBER_CHARS = 8000000
_HEADING = re.compile(r'([A-Z]{1,2}\d{1,4}[A-Z]?)\s*\((?:RNAV|RNP)[^)]*\)', re.A)
_ROW = re.compile(r'\bTable-row-type-(\d)\b', re.A)
_DISTANCE = re.compile(r'(\d{1,4}(?:\.\d{1,2})?)(?:\s*NM)?\Z', re.A)
_BAND = re.compile(r'^\s*(FL\s*\d{2,3}|\d{3,5}\s*FT(?:\s*AMSL)?|UNL)\s+(FL\s*\d{2,3}|\d{3,5}\s*FT(?:\s*AMSL)?|SFC|GND)', re.A | re.I)
_SLASH_BAND = re.compile(r'^\s*(FL\s*[0-9]{2,3}|[0-9]{3,5}\s*FT(?:\s*AMSL)?|UNL)\s*/\s*(FL\s*[0-9]{2,3}|[0-9]{3,5}\s*FT(?:\s*AMSL)?|SFC|GND)(?![A-Za-z0-9])', re.A | re.I)
_TRACK = re.compile(r'(\d{3})°', re.A)
EXTRA = ('nm', 'trueTracks', 'incomplete', 'remarks')
MAX_MIXED_JSON = 16000000
_BARE = re.compile(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]?', re.A)
_ALT_BAND = re.compile(r'^(FL *[0-9]{2,3}|[0-9]{3,5} *FT (?:ALT|AMSL)|UNL) +(FL *[0-9]{2,3}|[0-9]{3,5} *FT (?:ALT|AMSL)|SFC|GND)$', re.A | re.I)


def _layout(profile):
    """The layout of the profile, checked: a profile that does not say it is not read."""
    box = profile.get('layout') or {}
    if not isinstance(box.get('bounds'), list) or len(box['bounds']) != 4 or not isinstance(box.get('headingRow'), int):
        raise Refusal('not-enr', 'the profile does not say the layout of the tables')
    if box.get('routeLayout', 'rnav') not in ('rnav', 'mixed-enroute', 'metric-nine'):
        raise Refusal('bad-values', 'unknown Annex route layout')
    if box.get('routeLayout') == 'metric-nine' and (box.get('directionMode') != 'series-by-direction'
            or box.get('directionLabels') != ['F','B'] or box.get('directionColumns') != [6,7]):
        raise Refusal('bad-values', 'metric direction declaration differs from physical cells')
    if type(box.get('blockSeparators', False)) is not bool:
        raise Refusal('bad-values', 'unknown block separator grammar')
    if box.get('bandSeparator', 'space') not in ('space', 'slash'):
        raise Refusal('bad-values', 'unknown vertical separator grammar')
    return box


def _direction(box):
    """The layout of the direction columns for `aip_directions`, or None when the profile says none."""
    if not box.get('directionMode'):
        return None
    labels, columns = box.get('directionLabels') or [], box.get('directionColumns') or []
    if len(labels) != len(columns) or not labels:
        raise Refusal('not-enr', 'the profile gives the direction columns wrongly')
    return {'mode': box['directionMode'], 'columns': dict(zip(labels, columns))}


def identify(members, profile):
    """The edition of the package (`aip.html_tables.cover_edition`): not-enr when the country or the publisher is not printed on the cover or the parts are not the ENR 4.4 and the ENR of the profile, no-amendment when the date or the amendment is unreadable or of another year."""
    style = (profile.get('layout') or {}).get('coverStyle', 'full-year')
    if style == 'full-year-parts':
        from aip.paired_cover import full_year_parts
        return full_year_parts(members, profile)
    if style == 'gen-amendment':
        from aip.paired_cover import metadata_edition
        return metadata_edition(members, profile)
    if style != 'full-year':
        raise Refusal('bad-values', 'unknown annex cover grammar')
    return cover_edition(members, profile)


def read(members, profile):
    """{ points, segments, extra, stats } of the package; a layout of the profile that does not fit the pages (a column outside the row, an unknown direction mode) is a Refusal `not-enr`, never an error up to the server."""
    try:
        return _read(members, profile)
    except Refusal:
        raise
    except (IndexError, KeyError, TypeError, ValueError):
        raise Refusal('not-enr', 'the layout of the profile does not fit the pages of the package') from None


def _read(members, profile):
    """{ points, segments, extra, stats } of the package: the points of the ENR 4.4, then the legs of the routes, each leg joined to its two points and kept only if its printed distance agrees with them."""
    box = _layout(profile)
    bounds, direction = box['bounds'], _direction(box)
    if box.get('coverStyle') == 'gen-amendment' or box.get('bandSeparator') == 'slash' or box.get('datumRef') is not None or box.get('blockSeparators', False) or box.get('routeLayout') in ('mixed-enroute', 'metric-nine'):
        from aip.paired_cover import datum
        datum(members, profile, identify(members, profile)['latest']['date'])
    routes = members['routes'] if isinstance(members['routes'], list) else [members['routes']]
    if (not isinstance(members.get('points'), str) or not 1 <= len(routes) <= MAX_PAGES
            or any(not isinstance(page, str) or len(page) > MAX_MEMBER_CHARS for page in routes)
            or len(members['points']) > MAX_MEMBER_CHARS
            or sum(map(len, routes)) + len(members['points']) > 64 * 1024 * 1024):
        raise Refusal('bad-values', 'invalid or oversized table members')
    tables = Tables
    if box.get('blockSeparators', False):
        from aip.readers.detached_package import BlockTables
        tables = BlockTables
    registry, segments, unread, names = PointRegistry(), [], [], set()
    for table in tables(members['points'], classes=('ENR-table',)).tables:
        for row in table['rows']:
            v = cells(row)
            if row['deleted'] or len(v) < 2 or not is_id(v[0]):
                continue
            pt = point_of(v[0] + ' ' + v[1], bounds)
            if pt:
                pt['remarks'] = '; '.join(x for x in v[3:] if x)
                registry.remember(pt)
            else:
                unread.append({'point': v[0], 'reason': 'invalid-enr44-point'})
    metric = box.get('routeLayout') == 'metric-nine'
    budget = {'used': 0} if box.get('routeLayout') in ('mixed-enroute','metric-nine') else None
    for page in routes:
        for table in tables(page, classes=('ENR-table',)).tables:
            _route(table, box, direction, registry, segments, unread, names, budget)
    points, kept = registry.settle(segments)
    result = {'points': points, 'segments': kept, 'extra': EXTRA + (('verticalNotes',) if box.get('bandSeparator') == 'slash' else ()) + (('metricSource',) if metric else ('conventionalSource',) if budget is not None else ()),
            'stats': {'routes': len(names), 'unread': len(unread), 'conflicting_points': len(registry.conflicts), 'precision_reconciled': len(registry.reconciled), 'unjoined': len(unread) + len(segments) - len(kept)}}
    if budget is not None and len(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':'))) > MAX_MIXED_JSON:
        raise Refusal('too-many-objects', 'mixed Annex JSON bound')
    return result


def _route(table, box, direction, registry, segments, unread, names, budget=None):
    """The legs of ONE table, appended to `segments`; what is not read is said in `unread`."""
    route = prev = pending = None
    conventional = False
    # A bare route name alone never decides the physical leg columns.
    has_rnav_header = False
    if budget is not None:
        for header_row in table['rows']:
            if header_row['deleted']:
                continue
            header_values = cells(header_row)
            if (_ROW.search(header_row['attrs'].get('class') or '') and
                    _ROW.search(header_row['attrs'].get('class') or '')[1] == str(box['headingRow']) and
                    header_values and (_HEADING.fullmatch(header_values[0]) or _BARE.fullmatch(header_values[0]))):
                break
            has_rnav_header = has_rnav_header or _rnav_header(header_row)
    for row in table['rows']:
        if row['deleted']:
            continue
        v = cells(row)
        kind = _ROW.search(row['attrs'].get('class') or '')
        kind = int(kind[1]) if kind else None
        heading = _HEADING.fullmatch(v[0]) if v else None
        bare = _BARE.fullmatch(v[0]) if budget is not None and v else None
        if kind == box['headingRow'] and (heading or bare):
            route, prev, pending = heading[1] if heading else bare[0], None, None
            conventional = heading is None and not has_rnav_header
            names.add(route)
        elif budget is not None and kind == box['headingRow']:
            route = prev = pending = None
            conventional = False
            if v and v[0] != 'Route Designator {RNP Type}':
                unread.append({'reason': 'unread-route-heading'})
        elif kind == 2 and route:
            text = v[1] if len(v) > 1 else ''
            if not box.get('inline') and len(v) > 2:
                text += ' ' + v[2]
            pt = point_of(text, box['bounds'])
            if pt and 'FIR BDRY' in text:
                pt['remarks'] = 'FIR BDRY'
            registry.remember(pt)
            if prev and pt and pending and not pending.get('unread'):
                if prev['id'] != pt['id'] and abs(nm(prev, pt) - pending['nm']) <= max(.25, pending['nm'] * .02):
                    segment = dict(pending, route=route, a=prev, b=pt)
                    if budget is not None:
                        segment.setdefault('metricSource' if box.get('routeLayout') == 'metric-nine' else 'conventionalSource', None)
                        budget['used'] += len(json.dumps(segment, ensure_ascii=False, allow_nan=False, separators=(',', ':'))) + 1
                        if budget['used'] > MAX_MIXED_JSON:
                            raise Refusal('too-many-objects', 'mixed Annex retained segment bound')
                    segments.append(segment)
                else:
                    unread.append({'route': route, 'a': prev['id'], 'b': pt['id'], 'reason': 'unmatched-distance'})
            elif prev is not None or pt is None:
                unread.append({'route': route, 'reason': pending.get('unread', 'invalid-point-or-leg') if pending else 'invalid-point-or-leg'})
            prev, pending = pt, None
        elif kind == 3 and route and prev:
            if budget is not None and pending is not None:
                unread.append({'route': route, 'reason': 'unpaired-leg-row'})
                prev = None
            pending = _metric_leg(row, v) if box.get('routeLayout') == 'metric-nine' else _conventional_leg(row, v) if conventional else _leg(v, box, direction)
        elif budget is not None and route:
            unread.append({'route': route, 'reason': 'unread-route-row'})
            prev = pending = None
    if budget is not None and pending is not None:
        unread.append({'route': route, 'reason': 'unfinished-leg'})


def _leg(v, box, direction):
    """The facts of a leg row, or `{'unread': reason}` when its distance is not one."""
    distance = _DISTANCE.fullmatch(v[2]) if len(v) > 3 else None
    if not distance or not 0 < float(distance[1]) <= MAX_NM:
        return {'unread': 'unread-distance'}
    band = (_SLASH_BAND if box.get('bandSeparator') == 'slash' else _BAND).match(v[3])
    lo, up = (core.level_ft(band[2].upper()), core.level_ft(band[1].upper())) if band else (None, None)
    if lo is None or up is None or lo > up:
        lo, up = None, None
    tracks = [int(x) for x in _TRACK.findall(v[1])] if box.get('trueTracks') else []
    leg = {'nm': float(distance[1]), 'lower': lo, 'upper': up, 'trueTracks': [t for t in tracks if t <= 360], 'remarks': ' '.join(v[6:]),
           'incomplete': ['direction', 'availability', 'aircraft-eligibility'] + ([] if tracks else ['track']) + (['vertical-limits'] if lo is None else [])}
    if box.get('bandSeparator') == 'slash':
        leg['verticalNotes'] = v[3][band.end():].strip() if band else v[3]
        if leg['verticalNotes']:
            leg['incomplete'].append('vertical-notes')
    if direction:
        directions.apply(leg, directions.columns(v, direction))
    return leg


def _rnav_header(row):
    if row['deleted'] or not _ROW.search(row['attrs'].get('class') or '') or _ROW.search(row['attrs'].get('class') or '')[1] != '3':
        return False
    v = [''.join(s.upper().split()) for s in cells(row)]
    return (len(v) == 6 and v[0] == '(RNAV/RNPTYPE)' and v[2] == 'DIST'
            and v[3] == 'UPPERLIMITLOWERLIMIT' and v[4] == 'FLSERIES')


def _conventional_leg(row, values, distance_nm=None):
    """The ten physical cells are source facts; untyped constraints stay raw."""
    if (len(values) != 10 or len(row['cells']) != 10
            or any(c['attrs'].get('rowspan', '1') != '1' for c in row['cells'])
            or any(c['attrs'].get('colspan', '1') != ('2' if i == 0 else '1') for i,c in enumerate(row['cells']))):
        return {'unread': 'conventional-cell-shape'}
    distance = _DISTANCE.fullmatch(values[2]) if distance_nm is None else None
    miles = float(distance[1]) if distance else distance_nm
    if type(miles) not in (int,float) or not 0 < miles <= MAX_NM:
        return {'unread': 'unread-distance'}
    band = _ALT_BAND.fullmatch(values[4]);lower = upper = None
    if band:
        upper, lower = core.level_ft(band[1]), core.level_ft(band[2])
        if lower is None or upper is None or not 0 <= lower <= upper <= 100000:
            lower = upper = None
    raw = {'magneticTrack': values[1], 'changeoverPoint': values[3],
           'verticalBand': values[4], 'minimumFlightAltitude': values[5],
           'lateralLimits': values[6], 'control': values[9]}
    leg = {'nm': miles, 'lower': lower, 'upper': upper,
           'trueTracks': [], 'conventionalSource': raw, 'remarks': values[9],
           'incomplete': ['direction','track','availability','aircraft-eligibility']
               + ([] if lower is not None else ['vertical-limits'])
               + [k for k,i in (('changeover-point',3),('minimum-flight-altitude',5),('lateral-limits',6)) if values[i]]}
    directions.apply(leg, directions.columns(values, {'mode':'series-by-direction','columns':{'F':7,'B':8}}))
    return leg


def _metric_leg(row, values):
    """Nine physical cells, explicit KM and no inferred missing lateral cell."""
    if (len(values)!=9 or len(row['cells'])!=9
            or any(c['attrs'].get('rowspan','1')!='1' for c in row['cells'])
            or any(c['attrs'].get('colspan','1')!=('2' if i==0 else '1') for i,c in enumerate(row['cells']))):
        return {'unread':'metric-cell-shape'}
    distance=re.fullmatch(r'([0-9]{1,5}(?:[.][0-9]{1,2})?) KM',values[2])
    if not distance or not 0<float(distance[1])/1.852<=MAX_NM:
        return {'unread':'metric-distance-unread'}
    # Reuse the ten-cell decoder with an explicitly absent lateral field.
    raw={**row,'cells':row['cells'][:6]+[{'attrs':{}}]+row['cells'][6:]}
    mapped=values[:6]+['']+values[6:]
    leg=_conventional_leg(raw,mapped,float(distance[1])/1.852)
    if leg.get('unread'):return leg
    text=leg.pop('conventionalSource')
    leg['metricSource']={'distance':values[2],'magneticTrack':text['magneticTrack'],
        'verticalBand':text['verticalBand'],'minimumFlightAltitude':text['minimumFlightAltitude'],
        'control':text['control'],'reserved':values[3]}
    leg['incomplete']=[k for k in leg['incomplete'] if k!='changeover-point']
    if values[3]:leg['incomplete'].append('reserved-cell')
    return leg
